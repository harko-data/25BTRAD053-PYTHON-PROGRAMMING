"""Commute analytics calculation engine for historical trip records."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.routeiq.core.models import TripRecord


@dataclass
class AnalyticsSummary:
    """Encapsulates all computed commute performance metrics."""

    total_trips: int = 0
    total_spend_inr: float = 0.0
    total_time_min: float = 0.0
    total_distance_km: float = 0.0
    total_carbon_kg: float = 0.0
    average_duration_min: float = 0.0
    average_cost_inr: float = 0.0
    popular_mode: str = "None"
    mode_counts: Dict[str, int] = field(default_factory=dict)
    fastest_trip: Optional[TripRecord] = None
    cheapest_trip: Optional[TripRecord] = None
    monthly_spend: Dict[str, float] = field(default_factory=dict)
    time_saved_min: float = 0.0


class CommuteAnalyticsService:
    """Calculates KPI statistics and trends from stored trip records."""

    @staticmethod
    def compute_summary(trips: List[TripRecord]) -> AnalyticsSummary:
        """Process list of TripRecord instances and compute complete KPIs."""
        if not trips:
            return AnalyticsSummary()

        total_trips = len(trips)
        total_spend = sum(t.cost_inr for t in trips)
        total_time = sum(t.effective_duration for t in trips)

        known_distances = [t.distance_km for t in trips if t.distance_km is not None and t.distance_km > 0]
        total_distance = sum(known_distances) if known_distances else 0.0

        known_carbons = [t.carbon_kg for t in trips if t.carbon_kg is not None and t.carbon_kg >= 0]
        total_carbon = sum(known_carbons) if known_carbons else 0.0

        avg_duration = total_time / total_trips if total_trips > 0 else 0.0
        avg_cost = total_spend / total_trips if total_trips > 0 else 0.0

        mode_counter = Counter(t.mode for t in trips)
        popular_mode = mode_counter.most_common(1)[0][0] if mode_counter else "None"

        fastest_trip = min(trips, key=lambda t: t.effective_duration) if trips else None
        cheapest_trip = min(trips, key=lambda t: t.cost_inr) if trips else None

        monthly_spend: Dict[str, float] = defaultdict(float)
        for t in trips:
            try:
                month_key = t.timestamp[:7]
                monthly_spend[month_key] += t.cost_inr
            except Exception:
                pass

        time_saved = 0.0
        corridor_groups = defaultdict(list)
        for t in trips:
            key = (t.origin.lower(), t.destination.lower())
            corridor_groups[key].append(t)

        for _, group in corridor_groups.items():
            if len(group) > 1:
                max_dur = max(t.effective_duration for t in group)
                for t in group:
                    time_saved += max(0.0, max_dur - t.effective_duration)

        return AnalyticsSummary(
            total_trips=total_trips,
            total_spend_inr=round(total_spend, 2),
            total_time_min=round(total_time, 1),
            total_distance_km=round(total_distance, 2),
            total_carbon_kg=round(total_carbon, 2),
            average_duration_min=round(avg_duration, 1),
            average_cost_inr=round(avg_cost, 2),
            popular_mode=popular_mode,
            mode_counts=dict(mode_counter),
            fastest_trip=fastest_trip,
            cheapest_trip=cheapest_trip,
            monthly_spend=dict(sorted(monthly_spend.items())),
            time_saved_min=round(time_saved, 1),
        )
