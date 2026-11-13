"""Main RouteIQ Desktop Application Window and Controller."""

from __future__ import annotations

import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, List, Optional

from config.settings import config
from src.routeiq.core.exceptions import (
    APIAuthenticationError,
    GeocodingError,
    RouteNotFoundError,
    ValidationError,
)
from src.routeiq.core.models import RouteOption
from src.routeiq.maps.map_view import InteractiveMapView
from src.routeiq.optimization.multi_criteria import MultiCriteriaOptimizer
from src.routeiq.optimization.recommendation import RecommendationEngine
from src.routeiq.routing.offline_router import OfflineRouter
from src.routeiq.routing.route_provider import LiveRouteProvider, OfflineRouteProvider
from src.routeiq.services.trip_service import TripService
from src.routeiq.ui.analytics_tab import AnalyticsTab
from src.routeiq.ui.route_tab import RouteTab
from src.routeiq.ui.trip_tab import TripTab
from src.routeiq.utils.logging_config import get_logger
from src.routeiq.utils.validators import validate_departure_hour, validate_origin_destination

logger = get_logger(__name__)


class TravelApp(tk.Tk):
    """Main RouteIQ Desktop Application Window."""

    def __init__(self):
        super().__init__()
        self.title("RouteIQ — Intelligent Commute & Route Optimization System")
        self.geometry("860x680")
        self.minsize(780, 580)

        # Core services & engines
        self.offline_router = OfflineRouter()
        self.offline_provider = OfflineRouteProvider(self.offline_router)
        self.live_provider = LiveRouteProvider()
        self.optimizer = MultiCriteriaOptimizer()
        self.trip_service = TripService()

        # Thread-safe communication queue
        self.task_queue: queue.Queue = queue.Queue()
        self.is_calculating = False
        self.latest_options: List[RouteOption] = []
        self.selected_route: Optional[RouteOption] = None

        # Build top header banner
        self._build_header()

        # Build tab container
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        # Instantiate modular tab components
        self.route_tab = RouteTab(self.notebook, self)
        self.trip_tab = TripTab(self.notebook, self)
        self.analytics_tab = AnalyticsTab(self.notebook, self)

        # Bind notebook change for auto-refresh
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_change)

        # Start periodic queue polling on main UI thread
        self.after(50, self.process_queue)

    def _build_header(self) -> None:
        """Top banner with application title and live API connection status badge."""
        hdr_frame = ttk.Frame(self, padding=(14, 8, 14, 4))
        hdr_frame.pack(fill="x")

        title_lbl = ttk.Label(
            hdr_frame,
            text="🚌 RouteIQ: Intelligent Commute Optimizer",
            font=("Segoe UI", 13, "bold"),
        )
        title_lbl.pack(side="left")

        is_live = config.is_live_api_configured
        status_text = "🟢 Live Google Maps Connected" if is_live else "🟠 Offline / Demo Mode"
        status_color = "#15803d" if is_live else "#c2410c"

        self.status_lbl = tk.Label(
            hdr_frame,
            text=status_text,
            fg=status_color,
            font=("Segoe UI", 9, "bold"),
            relief="groove",
            padx=8,
            pady=2,
        )
        self.status_lbl.pack(side="right")

    def find_route(self) -> None:
        """Validate input and launch background worker for route calculation."""
        if self.is_calculating:
            return

        try:
            hour = validate_departure_hour(self.route_tab.hour_var.get())
        except ValidationError as val_err:
            messagebox.showerror("Invalid Input", str(val_err))
            return

        origin = self.route_tab.origin_var.get().strip()
        dest = self.route_tab.dest_var.get().strip()

        try:
            validate_origin_destination(origin, dest)
        except ValidationError as val_err:
            messagebox.showwarning("Location Validation", str(val_err))
            return

        mode_choice = self.route_tab.mode_choice_var.get()
        priority = self.route_tab.priority_var.get()

        # Update UI state
        self.is_calculating = True
        self.route_tab.btn_find.config(state="disabled", text="⏳ Calculating...")
        self.route_tab.btn_map.config(state="disabled")
        self.route_tab.route_table.delete(*self.route_tab.route_table.get_children())
        self.route_tab.route_result.delete("1.0", "end")
        self.route_tab.route_result.insert("1.0", "⏳ Searching and calculating optimal multi-modal routes...")

        # Execute in background daemon thread
        threading.Thread(
            target=self._worker_calculate_route,
            args=(origin, dest, hour, mode_choice, priority),
            daemon=True,
        ).start()

    def _worker_calculate_route(
        self, origin: str, dest: str, hour: int, mode_choice: str, priority: str
    ) -> None:
        """Background calculation worker executing routing and multi-criteria optimization."""
        try:
            if mode_choice == "live":
                options = self.live_provider.get_routes(origin, dest, hour)
            else:
                options = self.offline_provider.get_routes(origin, dest, hour)

            comparison = self.optimizer.compare_all(options)
            explanation = RecommendationEngine.generate_explanation(comparison, user_priority=priority)

            self.task_queue.put(("SUCCESS", (options, comparison, explanation)))
        except APIAuthenticationError as auth_err:
            self.task_queue.put(("API_AUTH_ERROR", str(auth_err)))
        except GeocodingError as geo_err:
            self.task_queue.put(("GEO_ERROR", str(geo_err)))
        except RouteNotFoundError as not_found:
            self.task_queue.put(("NOT_FOUND", str(not_found)))
        except Exception as e:
            logger.exception("Unexpected error during route calculation")
            self.task_queue.put(("ERROR", str(e)))

    def process_queue(self) -> None:
        """Safely poll background worker results and update Tkinter widgets on the main thread."""
        try:
            while True:
                msg_type, payload = self.task_queue.get_nowait()
                self._handle_worker_result(msg_type, payload)
        except queue.Empty:
            pass
        finally:
            self.after(50, self.process_queue)

    def _handle_worker_result(self, msg_type: str, payload: Any) -> None:
        """Update UI based on background calculation results."""
        self.is_calculating = False
        self.route_tab.btn_find.config(state="normal", text="🔍 Calculate Best Routes")

        if msg_type == "SUCCESS":
            options, comparison, explanation = payload
            self.latest_options = options
            self.selected_route = comparison.balanced or (options[0] if options else None)

            for opt in options:
                is_selected = opt is self.selected_route
                tag = ("best",) if is_selected else ()
                self.route_tab.route_table.insert(
                    "",
                    "end",
                    tags=tag,
                    values=(
                        opt.primary_mode,
                        opt.total_duration_minutes,
                        opt.total_distance_km,
                        opt.total_cost_inr,
                        opt.total_carbon_kg,
                        opt.priority_match or "Viable Option",
                    ),
                )

            self.route_tab.route_result.delete("1.0", "end")
            self.route_tab.route_result.insert("1.0", explanation)
            self.route_tab.btn_map.config(state="normal")

        elif msg_type == "API_AUTH_ERROR":
            self.route_tab.route_result.delete("1.0", "end")
            self.route_tab.route_result.insert(
                "1.0", f"❌ API Authentication Error:\n{payload}\n\nFalling back to Offline Mode is available."
            )
            res = messagebox.askyesno(
                "Google API Error",
                f"{payload}\n\nWould you like to switch to Offline Hub Mode instead?",
            )
            if res:
                self.route_tab.mode_choice_var.set("offline")
                self.route_tab.on_routing_mode_change()
                self.find_route()

        elif msg_type == "GEO_ERROR":
            self.route_tab.route_result.delete("1.0", "end")
            self.route_tab.route_result.insert("1.0", f"❌ Location Error:\n{payload}")
            messagebox.showwarning("Address Resolution Failed", payload)

        elif msg_type == "NOT_FOUND":
            self.route_tab.route_result.delete("1.0", "end")
            self.route_tab.route_result.insert("1.0", f"❌ {payload}")
            messagebox.showinfo("No Route Found", payload)

        elif msg_type == "ERROR":
            self.route_tab.route_result.delete("1.0", "end")
            self.route_tab.route_result.insert("1.0", f"❌ Calculation failed: {payload}")
            messagebox.showerror("Error", f"Failed to compute route: {payload}")

    def on_table_row_select(self, event) -> None:
        """Handle user selecting a row in the route comparison table."""
        selected_items = self.route_tab.route_table.selection()
        if not selected_items:
            return
        idx = self.route_tab.route_table.index(selected_items[0])
        if 0 <= idx < len(self.latest_options):
            self.selected_route = self.latest_options[idx]
            self.route_tab.btn_map.config(state="normal")

    def open_interactive_map(self) -> None:
        """Display chosen route on interactive WebView2 map."""
        if not self.selected_route:
            messagebox.showinfo("No Route Selected", "Please calculate and select a route first.")
            return

        InteractiveMapView.display_route_map(self.selected_route, all_routes=self.latest_options)

    def _on_tab_change(self, event) -> None:
        """Refresh analytics dashboard when navigated to."""
        selected_text = self.notebook.tab(self.notebook.select(), "text")
        if "Analytics Dashboard" in selected_text:
            self.analytics_tab.refresh()
