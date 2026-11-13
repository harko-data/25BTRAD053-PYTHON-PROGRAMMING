"""Google Maps Routes API Client.

Integrates with Google Routes API v2 (computeRoutes) using strict key segregation,
sensible timeouts, and structured error handling.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import requests

from config.settings import config
from src.routeiq.core.constants import RouteProviderType
from src.routeiq.core.exceptions import (
    APIAuthenticationError,
    APIQuotaExceededError,
    RouteNotFoundError,
    RouteIQError,
)
from src.routeiq.core.models import RouteOption, RouteSegment
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


def decode_polyline(encoded: str) -> List[Tuple[float, float]]:
    """Decode a Google encoded polyline string into [(lat, lng), ...] coordinates."""
    coordinates: List[Tuple[float, float]] = []
    index = 0
    lat = 0
    lng = 0
    length = len(encoded)

    while index < length:
        shift = 0
        result = 0
        while True:
            byte = ord(encoded[index]) - 63
            index += 1
            result |= (byte & 0x1F) << shift
            shift += 5
            if not byte >= 0x20:
                break
        delta_lat = ~(result >> 1) if (result & 1) else (result >> 1)
        lat += delta_lat

        shift = 0
        result = 0
        while True:
            byte = ord(encoded[index]) - 63
            index += 1
            result |= (byte & 0x1F) << shift
            shift += 5
            if not byte >= 0x20:
                break
        delta_lng = ~(result >> 1) if (result & 1) else (result >> 1)
        lng += delta_lng

        coordinates.append((lat / 1e5, lng / 1e5))

    return coordinates


class GoogleRoutesService:
    """Interacts securely with Google Routes API v2."""

    def __init__(self, api_key: Optional[str] = None, timeout: int = 6):
        self.api_key = api_key if api_key is not None else config.GOOGLE_ROUTES_API_KEY
        self.timeout = timeout

    def compute_routes(
        self,
        origin_coords: Tuple[float, float],
        dest_coords: Tuple[float, float],
        origin_name: str,
        dest_name: str,
        travel_mode: str = "DRIVE",
        traffic_aware: bool = True,
    ) -> List[RouteOption]:
        """Query Google Routes API v2 and return parsed RouteOption instances."""
        if not self.api_key or self.api_key.startswith("YOUR_"):
            raise APIAuthenticationError(
                "Google Routes API key is not configured.",
                details="Set GOOGLE_ROUTES_API_KEY in your .env file to enable Live Routes.",
            )

        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "routes.duration,routes.distanceMeters,routes.polyline.encodedPolyline,"
                "routes.description,routes.staticDuration,routes.legs"
            ),
        }

        routing_preference = "TRAFFIC_AWARE" if (travel_mode == "DRIVE" and traffic_aware) else None

        body: Dict[str, Any] = {
            "origin": {
                "location": {
                    "latLng": {
                        "latitude": origin_coords[0],
                        "longitude": origin_coords[1],
                    }
                }
            },
            "destination": {
                "location": {
                    "latLng": {
                        "latitude": dest_coords[0],
                        "longitude": dest_coords[1],
                    }
                }
            },
            "travelMode": travel_mode,
            "computeAlternativeRoutes": True,
        }

        if routing_preference:
            body["routingPreference"] = routing_preference

        try:
            response = requests.post(
                config.GOOGLE_ROUTES_API_URL,
                headers=headers,
                json=body,
                timeout=self.timeout,
            )
        except requests.Timeout:
            raise RouteIQError("Connection timed out while contacting Google Routes API.")
        except requests.RequestException as e:
            raise RouteIQError(f"Network error communicating with Google Routes API: {e}")

        if response.status_code in (401, 403):
            try:
                err_body = response.json().get("error", {})
                msg = err_body.get("message", "Invalid API key or unauthorized request.")
            except Exception:
                msg = response.text
            raise APIAuthenticationError("Google Maps Authentication Failed", details=msg)

        if response.status_code == 429:
            raise APIQuotaExceededError("Google Maps API quota exceeded or rate limit reached.")

        if response.status_code != 200:
            raise RouteIQError(f"Google Routes API returned error status {response.status_code}: {response.text}")

        data = response.json()
        raw_routes = data.get("routes", [])
        if not raw_routes:
            raise RouteNotFoundError(f"No viable driving routes found between '{origin_name}' and '{dest_name}'.")

        route_options: List[RouteOption] = []
        mode_label = {
            "DRIVE": "Driving",
            "TRANSIT": "Metro_Train",
            "TWO_WHEELER": "Two_Wheeler",
            "WALK": "Walking",
        }.get(travel_mode, travel_mode.title())

        for idx, route in enumerate(raw_routes):
            dist_meters = float(route.get("distanceMeters", 0.0))
            distance_km = round(dist_meters / 1000.0, 2)

            duration_str = route.get("duration", "0s")
            duration_sec = float(duration_str.rstrip("s"))
            duration_min = round(duration_sec / 60.0, 1)

            static_duration_min = duration_min
            if "staticDuration" in route:
                s_sec = float(route["staticDuration"].rstrip("s"))
                static_duration_min = round(s_sec / 60.0, 1)

            delay_min = max(0.0, round(duration_min - static_duration_min, 1))

            encoded_poly = route.get("polyline", {}).get("encodedPolyline", "")
            geometry = decode_polyline(encoded_poly) if encoded_poly else []

            # Calculate estimated fare & carbon emissions
            base_fare, per_km = config.FARE_RATES.get(mode_label, (30.0, 12.0))
            cost_inr = round(base_fare + (distance_km * per_km), 2)

            emission_factor = config.EMISSION_FACTORS.get(mode_label, 0.16)
            carbon_kg = round(distance_km * emission_factor, 2)

            segment = RouteSegment(
                origin=origin_name,
                destination=dest_name,
                mode=mode_label,
                duration_minutes=duration_min,
                distance_km=distance_km,
                cost_inr=cost_inr,
                carbon_kg=carbon_kg,
                polyline=encoded_poly,
                instructions=route.get("description", f"Navigate from {origin_name} to {dest_name}"),
            )

            summary = route.get("description") or f"Via {mode_label}"
            if idx > 0:
                summary += f" (Alt #{idx})"

            route_opt = RouteOption(
                origin=origin_name,
                destination=dest_name,
                total_duration_minutes=duration_min,
                total_distance_km=distance_km,
                total_cost_inr=cost_inr,
                total_carbon_kg=carbon_kg,
                segments=[segment],
                provider=RouteProviderType.LIVE_GOOGLE,
                is_traffic_aware=traffic_aware and delay_min > 0,
                static_duration_minutes=static_duration_min,
                traffic_delay_minutes=delay_min,
                summary=summary,
                raw_geometry=geometry,
            )
            route_options.append(route_opt)

        return route_options
