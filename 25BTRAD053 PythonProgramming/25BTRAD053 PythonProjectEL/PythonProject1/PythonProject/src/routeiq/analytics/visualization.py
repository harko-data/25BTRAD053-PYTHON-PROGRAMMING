"""Matplotlib figure visualization for commute analytics."""

from __future__ import annotations

import matplotlib

# Set non-interactive Agg backend to ensure thread-safe headless execution
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

from src.routeiq.analytics.commute_analytics import AnalyticsSummary


class ChartVisualizer:
    """Renders professional Matplotlib charts formatted for desktop Tkinter embedding."""

    @staticmethod
    def create_analytics_figure(summary: AnalyticsSummary) -> Figure:
        """Generate a dual-plot Matplotlib Figure formatted for Tkinter embedding."""
        fig = Figure(figsize=(7.5, 3.2), dpi=100)
        fig.patch.set_facecolor("#f8fafc")

        if summary.total_trips == 0:
            ax = fig.add_subplot(111)
            ax.set_facecolor("#f8fafc")
            ax.text(
                0.5, 0.5, "No commute records logged yet.\nLog trips to view analytics visualizations.",
                horizontalalignment="center", verticalalignment="center",
                fontsize=11, color="#64748b"
            )
            ax.axis("off")
            return fig

        # Left Subplot: Mode Share (Donut Chart)
        ax1 = fig.add_subplot(121)
        ax1.set_facecolor("#f8fafc")

        modes = list(summary.mode_counts.keys())
        counts = list(summary.mode_counts.values())
        colors = ["#3b82f6", "#10b981", "#f59e0b", "#8b5cf6", "#ef4444", "#06b6d4"]

        wedges, texts, autotexts = ax1.pie(
            counts,
            labels=modes,
            autopct="%1.0f%%",
            startangle=140,
            colors=colors[: len(modes)],
            wedgeprops=dict(width=0.45, edgecolor="white", linewidth=2),
            textprops=dict(fontsize=8, color="#1e293b"),
        )
        for at in autotexts:
            at.set_fontsize(7)
            at.set_weight("bold")
        ax1.set_title("Transport Mode Share", fontsize=10, weight="bold", color="#1e293b", pad=8)

        # Right Subplot: Monthly Spend Trends (Bar Chart)
        ax2 = fig.add_subplot(122)
        ax2.set_facecolor("#f8fafc")

        if summary.monthly_spend:
            months = list(summary.monthly_spend.keys())
            spends = list(summary.monthly_spend.values())
            bars = ax2.bar(months, spends, color="#2563eb", width=0.45, edgecolor="#1d4ed8", alpha=0.85)
            ax2.set_ylabel("Total Spend (₹)", fontsize=8, color="#475569")
            ax2.set_title("Monthly Expenditure Trends", fontsize=10, weight="bold", color="#1e293b", pad=8)
            ax2.tick_params(axis="both", which="major", labelsize=8)
            for bar in bars:
                height = bar.get_height()
                ax2.annotate(
                    f"₹{int(height)}",
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 2),
                    textcoords="offset points",
                    ha="center", va="bottom", fontsize=7, weight="bold", color="#1e293b"
                )
        else:
            ax2.text(0.5, 0.5, "Insufficient monthly data", ha="center", va="center", color="#64748b", fontsize=8)
            ax2.axis("off")

        fig.tight_layout()
        return fig
