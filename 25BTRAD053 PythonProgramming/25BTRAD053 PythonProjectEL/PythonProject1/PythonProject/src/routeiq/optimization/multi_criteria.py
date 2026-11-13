"""Multi-Criteria Pareto & Min-Max Normalized Route Optimization Engine."""

from __future__ import annotations

from typing import List, Optional

from src.routeiq.core.models import ComparisonResult, RouteOption


class MultiCriteriaOptimizer:
    """Evaluates and compares commute options across multiple objective criteria."""

    def pick_best(
        self,
        options: List[RouteOption],
        priority: str = "Fastest",
    ) -> Optional[RouteOption]:
        """Select single best option according to the given priority."""
        if not options:
            return None

        pri = priority.strip().lower()

        if "cheap" in pri:
            return min(options, key=lambda x: (x.total_cost_inr, x.total_duration_minutes))
        elif "eco" in pri or "green" in pri or "carbon" in pri:
            return min(options, key=lambda x: (x.total_carbon_kg, x.total_duration_minutes))
        elif "balance" in pri:
            comp = self.compare_all(options)
            return comp.balanced
        else:  # Fastest
            return min(options, key=lambda x: (x.total_duration_minutes, x.total_cost_inr))

    def compare_all(self, options: List[RouteOption]) -> ComparisonResult:
        """Run parallel multi-criteria evaluations across all available routes."""
        if not options:
            return ComparisonResult(
                fastest=None, cheapest=None, greenest=None, balanced=None, all_options=[]
            )

        fastest = min(options, key=lambda x: (x.total_duration_minutes, x.total_cost_inr))
        cheapest = min(options, key=lambda x: (x.total_cost_inr, x.total_duration_minutes))
        greenest = min(options, key=lambda x: (x.total_carbon_kg, x.total_duration_minutes))

        # Balanced scoring using Min-Max Normalization
        times = [o.total_duration_minutes for o in options]
        costs = [o.total_cost_inr for o in options]
        carbons = [o.total_carbon_kg for o in options]

        min_t, max_t = min(times), max(times)
        min_c, max_c = min(costs), max(costs)
        min_e, max_e = min(carbons), max(carbons)

        def normalize(val: float, min_v: float, max_v: float) -> float:
            if max_v - min_v < 1e-5:
                return 0.0
            return (val - min_v) / (max_v - min_v)

        def balanced_score(opt: RouteOption) -> float:
            norm_t = normalize(opt.total_duration_minutes, min_t, max_t)
            norm_c = normalize(opt.total_cost_inr, min_c, max_c)
            norm_e = normalize(opt.total_carbon_kg, min_e, max_e)
            # Weights: 45% Time, 35% Cost, 20% Environmental Impact
            return (0.45 * norm_t) + (0.35 * norm_c) + (0.20 * norm_e)

        balanced = min(options, key=balanced_score)

        for opt in options:
            matches = []
            if opt is fastest:
                matches.append("Fastest")
            if opt is cheapest:
                matches.append("Cheapest")
            if opt is greenest:
                matches.append("Greenest")
            if opt is balanced:
                matches.append("Balanced")
            opt.priority_match = ", ".join(matches)

        return ComparisonResult(
            fastest=fastest,
            cheapest=cheapest,
            greenest=greenest,
            balanced=balanced,
            all_options=options,
        )
