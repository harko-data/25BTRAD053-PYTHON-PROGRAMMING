"""Domain data models for RouteIQ routes, segments, comparisons, and trips."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from src.routeiq.core.constants import RouteProviderType


@dataclass
class RouteSegment:
    """Represents an individual leg or hop in a commute path."""

    origin: str
    destination: str
    mode: str
    duration_minutes: float
    distance_km: float
    cost_inr: float
    carbon_kg: float
    polyline: str = ""
    instructions: str = ""

    def to_dict(self) -> dict:
        return {
            "origin": self.origin,
            "destination": self.destination,
            "mode": self.mode,
            "duration": round(self.duration_minutes, 1),
            "distance_km": round(self.distance_km, 2),
            "cost": round(self.cost_inr, 2),
            "carbon": round(self.carbon_kg, 3),
            "instructions": self.instructions,
        }


@dataclass
class RouteOption:
    """Represents a complete journey from start to final destination."""

    origin: str
    destination: str
    total_duration_minutes: float
    total_distance_km: float
    total_cost_inr: float
    total_carbon_kg: float
    segments: List[RouteSegment] = field(default_factory=list)
    provider: RouteProviderType = RouteProviderType.OFFLINE_DEMO
    is_traffic_aware: bool = False
    static_duration_minutes: float = 0.0
    traffic_delay_minutes: float = 0.0
    summary: str = ""
    priority_match: str = ""
    raw_geometry: List[Tuple[float, float]] = field(default_factory=list)

    @property
    def primary_mode(self) -> str:
        """Return the dominant transport mode or combined chain of modes."""
        if not self.segments:
            return "Mixed"
        if len(self.segments) == 1:
            return self.segments[0].mode
        return " + ".join(s.mode for s in self.segments)

    def to_table_dict(self) -> dict:
        """Format for UI Treeview row insertion."""
        return {
            "mode": self.primary_mode,
            "time": round(self.total_duration_minutes, 1),
            "distance": round(self.total_distance_km, 2),
            "cost": round(self.total_cost_inr, 2),
            "carbon": round(self.total_carbon_kg, 2),
            "provider": self.provider.value,
        }


@dataclass
class ComparisonResult:
    """Encapsulates the four distinct optimization perspectives and reasoning."""

    fastest: Optional[RouteOption]
    cheapest: Optional[RouteOption]
    greenest: Optional[RouteOption]
    balanced: Optional[RouteOption]
    all_options: List[RouteOption]
    explanation: str = ""


@dataclass
class TripRecord:
    """Represents a logged commute journey in persistent storage."""

    origin: str
    destination: str
    mode: str
    estimated_duration_min: float
    cost_inr: float
    id: Optional[int] = None
    timestamp: str = ""
    distance_km: Optional[float] = None
    actual_duration_min: Optional[float] = None
    carbon_kg: Optional[float] = None
    provider: str = "Manual / Local"
    is_traffic_aware: bool = False

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def effective_duration(self) -> float:
        """Return actual duration if entered by user, else estimated duration."""
        if self.actual_duration_min is not None and self.actual_duration_min > 0:
            return self.actual_duration_min
        return self.estimated_duration_min

    def to_csv_row(self) -> list:
        """Format for CSV backward compatibility."""
        return [
            self.timestamp,
            self.origin,
            self.destination,
            self.mode,
            round(self.effective_duration, 1),
            round(self.cost_inr, 2),
        ]
