"""Geocoding Service for resolving street addresses to geographic coordinates."""

from __future__ import annotations

from typing import Dict, Optional, Tuple

import requests

from config.settings import config
from src.routeiq.core.constants import DEFAULT_HUB_COORDINATES
from src.routeiq.core.exceptions import APIAuthenticationError, GeocodingError
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


class GeocodingService:
    """Resolves human-readable addresses to (latitude, longitude) pairs."""

    def __init__(self, api_key: Optional[str] = None, timeout: int = 6):
        self.api_key = api_key if api_key is not None else config.GOOGLE_GEOCODING_API_KEY
        self.timeout = timeout

    def geocode(self, address: str) -> Tuple[float, float, str]:
        """Convert address text into (lat, lng, formatted_address).

        Raises GeocodingError or APIAuthenticationError upon failure.
        """
        address_clean = address.strip()
        if not address_clean:
            raise GeocodingError("Address cannot be empty.")

        # Check local offline cache first with space/underscore normalization
        norm_key = address_clean.lower().replace("-", " ").replace("_", " ").strip()
        for known, coords in DEFAULT_HUB_COORDINATES.items():
            norm_known = known.lower().replace("-", " ").replace("_", " ").strip()
            if norm_known in norm_key or norm_key in norm_known:
                return coords[0], coords[1], address_clean.replace("_", " ").title()

        # If live Google API key is configured, use Google Geocoding API
        if self.api_key and len(self.api_key) > 10 and not self.api_key.startswith("YOUR_"):
            return self._geocode_google(address_clean)

        # Fallback to OpenStreetMap Nominatim for offline / key-less address resolution
        return self._geocode_nominatim(address_clean)

    def _geocode_google(self, address: str) -> Tuple[float, float, str]:
        params = {"address": address, "key": self.api_key}
        try:
            resp = requests.get(
                config.GOOGLE_GEOCODE_API_URL,
                params=params,
                timeout=self.timeout,
            )
            data = resp.json()
        except requests.RequestException as e:
            raise GeocodingError(f"Network error during geocoding: {e}")

        status = data.get("status")
        if status == "OK" and data.get("results"):
            res = data["results"][0]
            loc = res["geometry"]["location"]
            fmt_addr = res.get("formatted_address", address)
            return float(loc["lat"]), float(loc["lng"]), fmt_addr
        elif status in ("REQUEST_DENIED", "INVALID_REQUEST"):
            err_msg = data.get("error_message", "Google Geocoding API request denied.")
            raise APIAuthenticationError("Google Geocoding Authentication Failed", details=err_msg)
        elif status == "ZERO_RESULTS":
            raise GeocodingError(f"Address not found: '{address}'. Please verify the location.")
        else:
            raise GeocodingError(f"Geocoding failed with status '{status}' for '{address}'.")

    def _geocode_nominatim(self, address: str) -> Tuple[float, float, str]:
        """Public Nominatim fallback for live address testing without an API key."""
        url = "https://nominatim.openstreetmap.org/search"
        headers = {"User-Agent": "RouteIQ-CommuteOptimizer/2.1"}
        params = {"q": address, "format": "json", "limit": 1}
        try:
            resp = requests.get(url, params=params, headers=headers, timeout=self.timeout)
            if resp.status_code == 200:
                results = resp.json()
                if results:
                    lat = float(results[0]["lat"])
                    lon = float(results[0]["lon"])
                    display_name = results[0].get("display_name", address)
                    return lat, lon, display_name
        except Exception:
            pass

        raise GeocodingError(
            f"Could not locate '{address}'. In Offline Mode, please choose from the hub list or provide a known city location."
        )
