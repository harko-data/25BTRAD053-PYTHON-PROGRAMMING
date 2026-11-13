"""Route calculation and comparison tab component."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from src.routeiq.ui.app import TravelApp


class RouteTab:
    """Manages Tab 1: Find Best Route UI elements and state."""

    def __init__(self, parent_notebook: ttk.Notebook, app: TravelApp):
        self.app = app
        self.tab = ttk.Frame(parent_notebook, padding=12)
        parent_notebook.add(self.tab, text="Find Best Route")
        self._build_ui()

    def _build_ui(self) -> None:
        locations = self.app.offline_router.get_locations()

        # Mode Selection
        mode_frame = ttk.LabelFrame(self.tab, text="Routing Mode & Provider", padding=6)
        mode_frame.pack(fill="x", pady=(0, 8))

        self.mode_choice_var = tk.StringVar(value="offline")
        rb_offline = ttk.Radiobutton(
            mode_frame,
            text="Offline Hub Network (Multi-Hop Dijkstra)",
            variable=self.mode_choice_var,
            value="offline",
            command=self.on_routing_mode_change,
        )
        rb_offline.pack(side="left", padx=10)

        rb_live = ttk.Radiobutton(
            mode_frame,
            text="Live Google Maps (Traffic-Aware ETA & Addresses)",
            variable=self.mode_choice_var,
            value="live",
            command=self.on_routing_mode_change,
        )
        rb_live.pack(side="left", padx=10)

        # Form Inputs
        form = ttk.Frame(self.tab)
        form.pack(fill="x", pady=4)

        ttk.Label(form, text="Origin:").grid(row=0, column=0, sticky="w", pady=4)
        self.origin_var = tk.StringVar(value="Hostel_Block")
        self.origin_combo = ttk.Combobox(
            form, textvariable=self.origin_var, values=locations, width=24
        )
        self.origin_combo.grid(row=0, column=1, padx=8, pady=4, sticky="w")

        ttk.Label(form, text="Destination:").grid(row=0, column=2, sticky="w", pady=4)
        self.dest_var = tk.StringVar(value="City_Center")
        self.dest_combo = ttk.Combobox(
            form, textvariable=self.dest_var, values=locations, width=24
        )
        self.dest_combo.grid(row=0, column=3, padx=8, pady=4, sticky="w")

        ttk.Label(form, text="Departure hour (0-23):").grid(row=1, column=0, sticky="w", pady=4)
        self.hour_var = tk.IntVar(value=9)
        self.hour_spin = ttk.Spinbox(form, from_=0, to=23, textvariable=self.hour_var, width=6)
        self.hour_spin.grid(row=1, column=1, sticky="w", padx=8, pady=4)

        ttk.Label(form, text="Priority Focus:").grid(row=1, column=2, sticky="w", pady=4)
        self.priority_var = tk.StringVar(value="Balanced")
        self.priority_combo = ttk.Combobox(
            form,
            textvariable=self.priority_var,
            values=["Balanced", "Fastest", "Cheapest", "Eco-Friendly"],
            state="readonly",
            width=24,
        )
        self.priority_combo.grid(row=1, column=3, padx=8, pady=4, sticky="w")

        # Action Buttons
        btn_frame = ttk.Frame(self.tab)
        btn_frame.pack(fill="x", pady=8)

        self.btn_find = ttk.Button(
            btn_frame, text="🔍 Calculate Best Routes", command=self.app.find_route
        )
        self.btn_find.pack(side="left", padx=(0, 8))

        self.btn_map = ttk.Button(
            btn_frame,
            text="🗺️ View Interactive Map",
            command=self.app.open_interactive_map,
            state="disabled",
        )
        self.btn_map.pack(side="left")

        # Route Comparison Table
        cols = ("mode", "time", "distance", "cost", "carbon", "priority")
        self.route_table = ttk.Treeview(self.tab, columns=cols, show="headings", height=6)
        titles = [
            "Transport Mode",
            "Duration (min)",
            "Distance (km)",
            "Fare (₹)",
            "CO₂ (kg)",
            "Optimization Win",
        ]
        widths = [190, 95, 90, 80, 80, 160]
        for col, title, width in zip(cols, titles, widths):
            self.route_table.heading(col, text=title)
            self.route_table.column(col, anchor="center", width=width)

        self.route_table.tag_configure("best", background="#dcfce7", font=("Segoe UI", 9, "bold"))
        self.route_table.pack(fill="x", pady=6)
        self.route_table.bind("<<TreeviewSelect>>", self.app.on_table_row_select)

        # Recommendation & Reasoning Box
        box_frame = ttk.LabelFrame(self.tab, text="Route Rationale & Trade-Offs", padding=8)
        box_frame.pack(fill="both", expand=True, pady=(4, 0))

        self.route_result = tk.Text(
            box_frame, height=5, font=("Segoe UI", 10), wrap="word", relief="flat", bg="#f8fafc"
        )
        self.route_result.pack(fill="both", expand=True)

    def on_routing_mode_change(self) -> None:
        """Toggle input field suggestions based on offline vs live mode."""
        mode = self.mode_choice_var.get()
        if mode == "offline":
            locs = self.app.offline_router.get_locations()
            self.origin_combo.config(values=locs, state="readonly")
            self.dest_combo.config(values=locs, state="readonly")
            if self.origin_var.get() not in locs:
                self.origin_var.set("Hostel_Block")
            if self.dest_var.get() not in locs:
                self.dest_var.set("City_Center")
        else:
            self.origin_combo.config(
                values=["Connaught Place, New Delhi", "Cyber Hub, Gurugram", "Aerocity, Delhi", "Hostel_Block"],
                state="normal",
            )
            self.dest_combo.config(
                values=["India Gate, New Delhi", "Cyber Hub, Gurugram", "City_Center", "Campus_Gate"],
                state="normal",
            )
