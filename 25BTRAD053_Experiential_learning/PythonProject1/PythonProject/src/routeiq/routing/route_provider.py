"""Unified Route Provider Interface.

Coordinates Live Google Maps Routing and Offline Multi-Hop Graph Pathfinding.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from src.routeiq.core.exceptions import (
    APIAuthenticationError,
    GeocodingError,
    RouteNotFoundError,
    ValidationError,
)
from src.routeiq.core.models import RouteOption
from src.routeiq.routing.geocoding import GeocodingService
from src.routeiq.routing.google_routes import GoogleRoutesService
from src.routeiq.routing.offline_router import OfflineRouter
from src.routeiq.utils.logging_config import get_logger
from src.routeiq.utils.validators import validate_origin_destination

logger = get_logger(__name__)


class BaseRouteProvider(ABC):
    """Abstract interface for commute route providers."""

    @abstractmethod
    def get_routes(
        self,
        origin: str,
        destination: str,
        departure_hour: int,
    ) -> List[RouteOption]:
        """Retrieve viable route options between origin and destination."""
        pass


class OfflineRouteProvider(BaseRouteProvider):
    """Local topographical multi-hop routing provider."""

    def __init__(self, router: Optional[OfflineRouter] = None):
        self.router = router if router is not None else OfflineRouter()

    def get_routes(
        self,
        origin: str,
        destination: str,
        departure_hour: int,
    ) -> List[RouteOption]:
        validate_origin_destination(origin, destination)

        routes = self.router.find_all_paths(origin, destination, departure_hour)
        if not routes:
            raise RouteNotFoundError(
                f"No connected route found between '{origin}' and '{destination}' in the hub network."
            )
        return routes


class LiveRouteProvider(BaseRouteProvider):
    """Google Maps Routes API provider for real-world street addresses."""

    def __init__(
        self,
        routes_service: Optional[GoogleRoutesService] = None,
        geocoding_service: Optional[GeocodingService] = None,
    ):
        self.routes = routes_service if routes_service is not None else GoogleRoutesService()
        self.geocoder = geocoding_service if geocoding_service is not None else GeocodingService()

    def get_routes(
        self,
        origin: str,
        destination: str,
        departure_hour: int,
    ) -> List[RouteOption]:
        validate_origin_destination(origin, destination)

        # Geocode origin and destination
        lat1, lng1, addr1 = self.geocoder.geocode(origin)
        lat2, lng2, addr2 = self.geocoder.geocode(destination)

        # Retrieve driving routes with live traffic awareness
        driving_routes = self.routes.compute_routes(
            origin_coords=(lat1, lng1),
            dest_coords=(lat2, lng2),
            origin_name=addr1,
            dest_name=addr2,
            travel_mode="DRIVE",
            traffic_aware=True,
        )

        all_options = list(driving_routes)

        # Attempt to compute alternative two-wheeler or transit routes
        try:
            two_wheeler_routes = self.routes.compute_routes(
                origin_coords=(lat1, lng1),
                dest_coords=(lat2, lng2),
                origin_name=addr1,
                dest_name=addr2,
                travel_mode="TWO_WHEELER",
                traffic_aware=False,
            )
            all_options.extend(two_wheeler_routes)
        except Exception:
            pass

        return all_options
