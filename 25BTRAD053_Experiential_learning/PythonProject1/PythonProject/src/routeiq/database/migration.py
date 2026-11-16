"""Historical commute data migration utility between CSV and SQLite."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from config.settings import config
from src.routeiq.database.database import DatabaseManager
from src.routeiq.database.repository import CSVRepository
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


class MigrationService:
    """Migrates historical records from CSV to SQLite without duplication or data fabrication."""

    @staticmethod
    def migrate_csv_to_sqlite(
        csv_path: Optional[Path] = None,
        db_manager: Optional[DatabaseManager] = None,
    ) -> int:
        """Safely import historical CSV records into SQLite without duplication.

        Never fabricates distance or carbon emissions for historical records.
        """
        path = csv_path if csv_path is not None else config.CSV_PATH
        db = db_manager if db_manager is not None else DatabaseManager()

        # If data/commute_history.csv doesn't exist, check root commute_history.csv
        if not path.exists():
            root_csv = config.BASE_DIR / "commute_history.csv"
            if root_csv.exists():
                path = root_csv
            else:
                return 0

        repo = CSVRepository(path)
        records = repo.read_all_trips()
        migrated_count = 0

        for record in records:
            if not db.trip_exists(
                timestamp=record.timestamp,
                origin=record.origin,
                destination=record.destination,
                mode=record.mode,
            ):
                db.add_trip(record)
                migrated_count += 1

        if migrated_count > 0:
            logger.info(f"Successfully migrated {migrated_count} records from CSV to SQLite.")
        return migrated_count
