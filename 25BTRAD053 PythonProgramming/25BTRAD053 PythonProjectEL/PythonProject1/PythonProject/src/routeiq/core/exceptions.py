"""Custom domain exception hierarchy for RouteIQ."""


class RouteIQError(Exception):
    """Base exception for all RouteIQ application errors."""

    def __init__(self, message: str, details: str = ""):
        super().__init__(message)
        self.message = message
        self.details = details

    def __str__(self) -> str:
        if self.details:
            return f"{self.message} ({self.details})"
        return self.message


class APIAuthenticationError(RouteIQError):
    """Raised when Google API returns 401 Unauthorized or invalid API key."""


class APIQuotaExceededError(RouteIQError):
    """Raised when Google Maps API quotas or rate limits are reached."""


class GeocodingError(RouteIQError):
    """Raised when an address cannot be resolved to geographic coordinates."""


class RouteNotFoundError(RouteIQError):
    """Raised when no viable connection or route path exists between locations."""


class StorageError(RouteIQError):
    """Raised when database or CSV read/write operations fail."""


class ValidationError(RouteIQError):
    """Raised when user input fails domain validation rules."""
