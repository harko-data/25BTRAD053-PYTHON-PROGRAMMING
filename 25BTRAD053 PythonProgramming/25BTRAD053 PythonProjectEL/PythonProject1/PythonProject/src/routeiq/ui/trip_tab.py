"""Trip logging and manual entry tab component."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import TYPE_CHECKING, Dict

if TYPE_CHECKING:
    from src.routeiq.ui.app import TravelApp


class TripTab:
    """Manages Tab 2: Log a Trip UI elements and actions."""

    def __init__(self, parent_notebook: ttk.Notebook, app: TravelApp):
        self.app = app
        self.tab = ttk.Frame(parent_notebook, padding=14)
        parent_notebook.add(self.tab, text="Log a Trip")
        self.log_vars: Dict[str, tk.StringVar] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        fields = [
            ("Starting Point (Origin)", "origin"),
            ("Destination", "dest"),
            ("Transport Mode Used", "mode"),
            ("Travel Duration (Minutes)", "time"),
            ("Out-of-Pocket Fare Cost (INR)", "cost"),
            ("Distance Travelled in km (Optional)", "distance"),
        ]

        for i, (label, key) in enumerate(fields):
            ttk.Label(self.tab, text=label + ":", font=("Segoe UI", 10)).grid(
                row=i, column=0, sticky="w", pady=6
            )
            var = tk.StringVar()
            entry = ttk.Entry(self.tab, textvariable=var, width=32)
            entry.grid(row=i, column=1, padx=12, pady=6, sticky="w")
            self.log_vars[key] = var

        modes = [
            "Metro_Train",
            "Public_Bus",
            "Auto_Rickshaw",
            "Premium_Cab",
            "Walking",
            "E-Shuttle",
            "Two_Wheeler",
            "Driving",
        ]
        self.mode_combo = ttk.Combobox(
            self.tab, textvariable=self.log_vars["mode"], values=modes, width=30
        )
        self.mode_combo.grid(row=2, column=1, padx=12, pady=6, sticky="w")

        btn_save = ttk.Button(self.tab, text="💾 Save Trip to Database", command=self.save_trip)
        btn_save.grid(row=len(fields), column=0, columnspan=2, pady=16)

    def save_trip(self) -> None:
        """Validate input and record commute via TripService."""
        v = {k: var.get().strip() for k, var in self.log_vars.items()}
        try:
            self.app.trip_service.record_commute(
                origin=v["origin"],
                destination=v["dest"],
                mode=v["mode"],
                duration_minutes=v["time"],
                cost_inr=v["cost"],
                distance_km=v.get("distance") or None,
            )
            messagebox.showinfo("Saved", "✅ Commute successfully recorded in SQLite database and CSV.")
            for var in self.log_vars.values():
                var.set("")
        except Exception as e:
            messagebox.showerror("Validation / Storage Error", str(e))
