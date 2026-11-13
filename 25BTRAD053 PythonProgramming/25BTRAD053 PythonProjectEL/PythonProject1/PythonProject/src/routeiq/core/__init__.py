"""Core domain models, constants, and exceptions."""

from src.routeiq.core.constants import (
    CongestionLevel,
    OptimizationPriority,
    RouteProviderType,
    TransportMode,
)
from src.routeiq.core.exceptions import (
    APIAuthenticationError,
    APIQuotaExceededError,
    GeocodingError,
    RouteIQError,
    RouteNotFoundError,
    StorageError,
    ValidationError,
)
from src.routeiq.core.models import (
    ComparisonResult,
    RouteOption,
    RouteSegment,
    TripRecord,
)

__all__ = [
    "TransportMode",
    "OptimizationPriority",
    "RouteProviderType",
    "CongestionLevel",
    "RouteSegment",
    "RouteOption",
    "ComparisonResult",
    "TripRecord",
    "RouteIQError",
    "APIAuthenticationError",
    "APIQuotaExceededError",
    "GeocodingError",
    "RouteNotFoundError",
    "StorageError",
    "ValidationError",
]
