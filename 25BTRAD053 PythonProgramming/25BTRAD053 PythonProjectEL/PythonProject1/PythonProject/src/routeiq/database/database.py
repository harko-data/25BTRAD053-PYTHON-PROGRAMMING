"""SQLite Database Management Layer for RouteIQ.

Provides thread-safe persistence with parameterized queries and explicit connection lifecycle management.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

from config.settings import config
from src.routeiq.core.exceptions import StorageError
from src.routeiq.core.models import TripRecord
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


class DatabaseManager:
    """Manages SQLite storage for historical commute records."""

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path if db_path is not None else config.DATABASE_PATH
        # Ensure parent directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _get_connection(self) -> sqlite3.Connection:
        """Create and return a configured SQLite connection."""
        try:
            conn = sqlite3.connect(str(self.db_path), timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode = WAL;")
            conn.execute("PRAGMA synchronous = NORMAL;")
            return conn
        except sqlite3.Error as e:
            raise StorageError(f"Failed to connect to SQLite database at '{self.db_path}': {e}")

    def _initialize_schema(self) -> None:
        """Create tables and performance indices if they do not exist."""
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS trips (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            origin TEXT NOT NULL,
            destination TEXT NOT NULL,
            mode TEXT NOT NULL,
            distance_km REAL,
            estimated_duration_min REAL NOT NULL,
            actual_duration_min REAL,
            cost_inr REAL NOT NULL,
            carbon_kg REAL,
            provider TEXT DEFAULT 'Manual / Local',
            is_traffic_aware INTEGER DEFAULT 0
        );
        """
        create_indices_sql = [
            "CREATE INDEX IF NOT EXISTS idx_trips_timestamp ON trips(timestamp);",
            "CREATE INDEX IF NOT EXISTS idx_trips_mode ON trips(mode);",
        ]

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(create_table_sql)
            for idx_sql in create_indices_sql:
                cursor.execute(idx_sql)
            conn.commit()
        finally:
            conn.close()

    def add_trip(self, trip: TripRecord) -> int:
        """Insert a single trip record into the database."""
        insert_sql = """
        INSERT INTO trips (
            timestamp, origin, destination, mode, distance_km,
            estimated_duration_min, actual_duration_min, cost_inr,
            carbon_kg, provider, is_traffic_aware
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """
        params = (
            trip.timestamp,
            trip.origin,
            trip.destination,
            trip.mode,
            trip.distance_km,
            trip.estimated_duration_min,
            trip.actual_duration_min,
            trip.cost_inr,
            trip.carbon_kg,
            trip.provider,
            1 if trip.is_traffic_aware else 0,
        )

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(insert_sql, params)
            conn.commit()
            trip_id = cursor.lastrowid
            trip.id = trip_id
            return trip_id
        except sqlite3.Error as e:
            raise StorageError(f"Database insertion failed: {e}")
        finally:
            conn.close()

    def get_all_trips(self) -> List[TripRecord]:
        """Fetch all stored trips ordered by timestamp descending."""
        query = "SELECT * FROM trips ORDER BY timestamp DESC, id DESC;"
        trips: List[TripRecord] = []

        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query)
            for row in cursor.fetchall():
                trips.append(
                    TripRecord(
                        id=row["id"],
                        timestamp=row["timestamp"],
                        origin=row["origin"],
                        destination=row["destination"],
                        mode=row["mode"],
                        distance_km=row["distance_km"],
                        estimated_duration_min=float(row["estimated_duration_min"]),
                        actual_duration_min=row["actual_duration_min"],
                        cost_inr=float(row["cost_inr"]),
                        carbon_kg=row["carbon_kg"],
                        provider=row["provider"] or "Manual / Local",
                        is_traffic_aware=bool(row["is_traffic_aware"]),
                    )
                )
        except sqlite3.Error as e:
            raise StorageError(f"Database query failed: {e}")
        finally:
            conn.close()

        return trips

    def trip_exists(self, timestamp: str, origin: str, destination: str, mode: str) -> bool:
        """Check for existing trip to prevent duplicate migration."""
        query = """
        SELECT 1 FROM trips
        WHERE timestamp = ? AND origin = ? AND destination = ? AND mode = ?
        LIMIT 1;
        """
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(query, (timestamp, origin, destination, mode))
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def get_trip_count(self) -> int:
        """Return total row count."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM trips;")
            row = cursor.fetchone()
            return row[0] if row else 0
        finally:
            conn.close()
