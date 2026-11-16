"""CSV Repository for file-based commute record storage."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Optional

from config.settings import config
from src.routeiq.core.exceptions import StorageError
from src.routeiq.core.models import TripRecord
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


class CSVRepository:
    """Manages CSV persistence for commute records with strict UTF-8 handling."""

    def __init__(self, csv_path: Optional[Path] = None):
        self.csv_path = csv_path if csv_path is not None else config.CSV_PATH
        # Ensure parent directory exists
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_header()

    def _ensure_header(self) -> None:
        """Create CSV file with standard headers if it does not already exist."""
        if not self.csv_path.exists():
            try:
                with open(self.csv_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Timestamp", "Origin", "Destination", "Mode", "Duration_Mins", "Cost_INR"])
            except OSError as e:
                raise StorageError(f"Failed to initialize CSV at '{self.csv_path}': {e}")

    def append_trip(self, trip: TripRecord) -> None:
        """Append a trip record to the CSV file."""
        try:
            with open(self.csv_path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(trip.to_csv_row())
        except OSError as e:
            raise StorageError(f"Failed to append trip to CSV '{self.csv_path}': {e}")

    def read_all_trips(self) -> List[TripRecord]:
        """Read all valid records from the CSV file gracefully handling errors."""
        trips: List[TripRecord] = []
        if not self.csv_path.exists():
            return trips

        try:
            with open(self.csv_path, "r", encoding="utf-8", errors="replace") as f:
                reader = csv.DictReader(f)
                for row_idx, row in enumerate(reader, start=2):
                    try:
                        timestamp = row.get("Timestamp", "").strip()
                        origin = row.get("Origin", "").strip()
                        destination = row.get("Destination", "").strip()
                        mode = row.get("Mode", "").strip()
                        duration = float(row.get("Duration_Mins", 0.0))
                        cost = float(row.get("Cost_INR", 0.0))

                        if not (origin and destination and mode):
                            continue

                        trip = TripRecord(
                            origin=origin,
                            destination=destination,
                            mode=mode,
                            estimated_duration_min=duration,
                            actual_duration_min=duration,
                            cost_inr=cost,
                            timestamp=timestamp,
                            distance_km=None,
                            carbon_kg=None,
                            provider="CSV History",
                        )
                        trips.append(trip)
                    except (ValueError, KeyError) as parse_err:
                        logger.warning(f"Skipping malformed row {row_idx} in CSV: {parse_err}")
                        continue
        except OSError as e:
            raise StorageError(f"Failed to read CSV at '{self.csv_path}': {e}")

        return trips
