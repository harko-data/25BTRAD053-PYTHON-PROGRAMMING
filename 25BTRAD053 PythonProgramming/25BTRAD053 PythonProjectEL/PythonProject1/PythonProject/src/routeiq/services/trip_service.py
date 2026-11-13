"""Trip Service coordinating commute validation, logging, persistence, and analytics."""

from __future__ import annotations

from typing import List, Optional

from config.settings import config
from src.routeiq.analytics.commute_analytics import AnalyticsSummary, CommuteAnalyticsService
from src.routeiq.core.models import TripRecord
from src.routeiq.database.database import DatabaseManager
from src.routeiq.database.migration import MigrationService
from src.routeiq.database.repository import CSVRepository
from src.routeiq.utils.validators import (
    validate_numeric_metric,
    validate_origin_destination,
    validate_transport_mode,
)


class TripService:
    """Application service for trip logging and historical statistics."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        csv_repo: Optional[CSVRepository] = None,
    ):
        self.db = db_manager if db_manager is not None else DatabaseManager()
        self.csv = csv_repo if csv_repo is not None else CSVRepository()

    def record_commute(
        self,
        origin: str,
        destination: str,
        mode: str,
        duration_minutes: float | str,
        cost_inr: float | str,
        distance_km: Optional[float | str] = None,
        provider: str = "User Logged",
    ) -> TripRecord:
        """Validate, persist, and return a new trip record."""
        validate_origin_destination(origin, destination)
        valid_mode = validate_transport_mode(mode)
        dur = validate_numeric_metric(duration_minutes, "Travel duration", allow_zero=False)
        cost = validate_numeric_metric(cost_inr, "Travel cost", allow_zero=True)

        dist_val: Optional[float] = None
        if distance_km not in (None, ""):
            dist_val = validate_numeric_metric(distance_km, "Distance", allow_zero=False)

        # Calculate estimated carbon emissions if distance is known
        carbon_val: Optional[float] = None
        if dist_val is not None:
            factor = config.EMISSION_FACTORS.get(valid_mode, 0.12)
            carbon_val = round(dist_val * factor, 2)

        trip = TripRecord(
            origin=origin.strip(),
            destination=destination.strip(),
            mode=valid_mode,
            estimated_duration_min=dur,
            actual_duration_min=dur,
            cost_inr=cost,
            distance_km=dist_val,
            carbon_kg=carbon_val,
            provider=provider,
        )

        self.db.add_trip(trip)
        self.csv.append_trip(trip)
        return trip

    def get_all_trips(self) -> List[TripRecord]:
        """Retrieve all trips ordered by timestamp descending."""
        return self.db.get_all_trips()

    def get_analytics_summary(self) -> AnalyticsSummary:
        """Compute complete analytics dashboard summary."""
        trips = self.get_all_trips()
        return CommuteAnalyticsService.compute_summary(trips)

    def run_startup_migration(self) -> int:
        """Run safe one-time migration of historical CSV records into SQLite."""
        return MigrationService.migrate_csv_to_sqlite(db_manager=self.db)
