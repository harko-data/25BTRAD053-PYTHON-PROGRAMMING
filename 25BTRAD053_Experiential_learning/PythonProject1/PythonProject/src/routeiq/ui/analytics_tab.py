"""Commute statistics and Matplotlib analytics dashboard tab component."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import TYPE_CHECKING, Dict, Optional

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.routeiq.analytics.visualization import ChartVisualizer

if TYPE_CHECKING:
    from src.routeiq.ui.app import TravelApp


class AnalyticsTab:
    """Manages Tab 3: Analytics Dashboard KPI cards, Matplotlib charts, and trip ledger."""

    def __init__(self, parent_notebook: ttk.Notebook, app: TravelApp):
        self.app = app
        self.tab = ttk.Frame(parent_notebook, padding=12)
        parent_notebook.add(self.tab, text="Analytics Dashboard")
        self.kpi_labels: Dict[str, ttk.Label] = {}
        self.chart_canvas: Optional[FigureCanvasTkAgg] = None
        self._build_ui()

    def _build_ui(self) -> None:
        # Top KPI Summary Cards
        kpi_frame = ttk.Frame(self.tab)
        kpi_frame.pack(fill="x", pady=(0, 10))

        kpis = [
            ("total_trips", "Total Commutes"),
            ("total_spend", "Cash Spent"),
            ("avg_duration", "Avg Duration"),
            ("popular_mode", "Top Mode"),
            ("total_carbon", "Carbon Footprint"),
            ("time_saved", "Time Saved"),
        ]

        for i, (key, title) in enumerate(kpis):
            card = ttk.LabelFrame(kpi_frame, text=title, padding=6)
            card.grid(row=0, column=i, padx=4, sticky="nsew")
            kpi_frame.columnconfigure(i, weight=1)
            lbl = ttk.Label(card, text="-", font=("Segoe UI", 12, "bold"))
            lbl.pack()
            self.kpi_labels[key] = lbl

        # Embedded Matplotlib Chart Canvas
        self.chart_frame = ttk.Frame(self.tab)
        self.chart_frame.pack(fill="both", expand=True, pady=4)

        # History Treeview Ledger
        lbl_hist = ttk.Label(self.tab, text="Recent Trip History Ledger:", font=("Segoe UI", 9, "bold"))
        lbl_hist.pack(anchor="w", pady=(6, 2))

        cols = ("timestamp", "origin", "destination", "mode", "duration", "cost", "distance", "carbon")
        self.history = ttk.Treeview(self.tab, columns=cols, show="headings", height=6)
        hdr_titles = [
            "Date & Time",
            "Origin",
            "Destination",
            "Mode",
            "Duration (min)",
            "Cost (₹)",
            "Distance (km)",
            "CO₂ (kg)",
        ]
        col_widths = [140, 110, 110, 95, 85, 75, 80, 75]
        for c, h, w in zip(cols, hdr_titles, col_widths):
            self.history.heading(c, text=h)
            self.history.column(c, anchor="center", width=w)
        self.history.pack(fill="x")

    def refresh(self) -> None:
        """Fetch summary statistics and re-render dashboard cards and charts."""
        summary = self.app.trip_service.get_analytics_summary()
        trips = self.app.trip_service.get_all_trips()

        self.kpi_labels["total_trips"].config(text=str(summary.total_trips))
        self.kpi_labels["total_spend"].config(text=f"₹{int(summary.total_spend_inr)}")
        self.kpi_labels["avg_duration"].config(text=f"{summary.average_duration_min} min")
        self.kpi_labels["popular_mode"].config(text=summary.popular_mode)
        self.kpi_labels["total_carbon"].config(text=f"{summary.total_carbon_kg} kg")
        self.kpi_labels["time_saved"].config(text=f"{summary.time_saved_min} min")

        self.history.delete(*self.history.get_children())
        for t in trips[:50]:
            dist_str = f"{t.distance_km} km" if t.distance_km is not None else "-"
            carb_str = f"{t.carbon_kg} kg" if t.carbon_kg is not None else "-"
            self.history.insert(
                "",
                "end",
                values=(
                    t.timestamp,
                    t.origin,
                    t.destination,
                    t.mode,
                    t.effective_duration,
                    f"₹{t.cost_inr}",
                    dist_str,
                    carb_str,
                ),
            )

        fig = ChartVisualizer.create_analytics_figure(summary)
        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()

        self.chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_frame)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True)
