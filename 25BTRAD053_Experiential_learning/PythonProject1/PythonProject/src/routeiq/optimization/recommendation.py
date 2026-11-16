"""Commute Recommendation and Rationale Engine."""

from __future__ import annotations

from src.routeiq.core.models import ComparisonResult


class RecommendationEngine:
    """Translates numerical route comparisons into actionable commute explanations."""

    @staticmethod
    def generate_explanation(
        comparison: ComparisonResult,
        user_priority: str = "Balanced",
    ) -> str:
        """Produce an analytical summary highlighting trade-offs between speed, cost, and sustainability."""
        if not comparison.all_options:
            return "No viable route options available to evaluate."

        fastest = comparison.fastest
        cheapest = comparison.cheapest
        greenest = comparison.greenest
        balanced = comparison.balanced

        lines = []
        pri_clean = user_priority.lower()

        if "fast" in pri_clean and fastest:
            selected = fastest
            lines.append(f"⚡ FASTEST ROUTE: via {selected.primary_mode}")
            lines.append(f"⏱️ Duration: {selected.total_duration_minutes} mins | 💰 Cost: ₹{selected.total_cost_inr}")
            if cheapest and selected != cheapest:
                extra_cost = round(selected.total_cost_inr - cheapest.total_cost_inr, 2)
                time_saved = round(cheapest.total_duration_minutes - selected.total_duration_minutes, 1)
                lines.append(f"💡 Trade-off: You pay ₹{extra_cost} more to save {time_saved} mins compared to the cheapest option.")

        elif "cheap" in pri_clean and cheapest:
            selected = cheapest
            lines.append(f"💰 CHEAPEST ROUTE: via {selected.primary_mode}")
            lines.append(f"💰 Cost: ₹{selected.total_cost_inr} | ⏱️ Duration: {selected.total_duration_minutes} mins")
            if fastest and selected != fastest:
                money_saved = round(fastest.total_cost_inr - selected.total_cost_inr, 2)
                extra_time = round(selected.total_duration_minutes - fastest.total_duration_minutes, 1)
                lines.append(f"💡 Trade-off: You save ₹{money_saved} with {extra_time} mins additional transit time.")

        elif ("eco" in pri_clean or "green" in pri_clean) and greenest:
            selected = greenest
            lines.append(f"🌱 GREENEST ROUTE: via {selected.primary_mode}")
            lines.append(f"🌍 Carbon Emissions: {selected.total_carbon_kg} kg CO₂ | ⏱️ Duration: {selected.total_duration_minutes} mins")
            if fastest and selected != fastest:
                saved_co2 = round(fastest.total_carbon_kg - selected.total_carbon_kg, 2)
                lines.append(f"💡 Environmental Impact: Cuts {saved_co2} kg CO₂ emissions compared to the fastest transit option.")

        else:
            selected = balanced or fastest
            lines.append(f"⚖️ BALANCED RECOMMENDATION: via {selected.primary_mode}")
            lines.append(f"⏱️ Duration: {selected.total_duration_minutes} mins | 💰 Cost: ₹{selected.total_cost_inr} | 🌱 Carbon: {selected.total_carbon_kg} kg CO₂")
            if fastest and cheapest and selected != fastest:
                savings = round(fastest.total_cost_inr - selected.total_cost_inr, 2)
                time_diff = round(selected.total_duration_minutes - fastest.total_duration_minutes, 1)
                lines.append(f"💡 Rationale: Balances budget and speed — saves ₹{savings} with only {time_diff} mins added over the fastest route.")

        if selected and selected.is_traffic_aware:
            delay = selected.traffic_delay_minutes
            if delay > 0:
                lines.append(f"🚦 Traffic Note: Active road congestion adds approximately +{delay} mins to this commute.")
            else:
                lines.append("🚦 Traffic Note: Departure falls in a rush-hour window; road segments account for peak delays.")

        return "\n".join(lines)
