"""Input validation and sanitization utilities for RouteIQ."""

from __future__ import annotations

from typing import List, Optional

from src.routeiq.core.constants import TransportMode
from src.routeiq.core.exceptions import ValidationError


def validate_origin_destination(origin: str, destination: str) -> None:
    """Validate that origin and destination are present and non-identical."""
    org_clean = origin.strip()
    dst_clean = destination.strip()

    if not org_clean:
        raise ValidationError("Origin cannot be empty.")
    if not dst_clean:
        raise ValidationError("Destination cannot be empty.")
    if org_clean.lower() == dst_clean.lower():
        raise ValidationError("Origin and destination cannot be identical.")


def validate_departure_hour(hour_val: int | str) -> int:
    """Validate that departure hour is an integer between 0 and 23."""
    try:
        hour = int(hour_val)
        if not 0 <= hour <= 23:
            raise ValueError
        return hour
    except (ValueError, TypeError):
        raise ValidationError(f"Departure hour must be an integer between 0 and 23 (received: {hour_val}).")


def validate_numeric_metric(
    value: float | int | str,
    field_name: str,
    allow_zero: bool = True,
) -> float:
    """Validate that a numeric value is non-negative and properly formatted."""
    try:
        val = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"{field_name} must be a valid number.")

    if allow_zero and val < 0:
        raise ValidationError(f"{field_name} cannot be negative.")
    elif not allow_zero and val <= 0:
        raise ValidationError(f"{field_name} must be greater than zero.")

    return val


def validate_transport_mode(mode_str: str) -> str:
    """Validate transport mode against known modes."""
    clean = mode_str.strip()
    if not clean:
        raise ValidationError("Transport mode cannot be empty.")
    mode = TransportMode.from_string(clean)
    return mode.value


def validate_address(address: str) -> str:
    """Validate user-entered street address string."""
    clean = address.strip()
    if not clean or len(clean) < 2:
        raise ValidationError("Address must contain at least 2 characters.")
    return clean


def validate_hub_location(hub: str, available_hubs: List[str]) -> str:
    """Validate hub name against configured local graph locations."""
    clean = hub.strip()
    if clean not in available_hubs:
        raise ValidationError(f"Hub '{hub}' is not part of the active offline transit network.")
    return clean
