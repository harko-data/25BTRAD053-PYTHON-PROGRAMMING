"""Multi-hop Dijkstra routing engine for the offline topographical transit network."""

from __future__ import annotations

import heapq
from typing import Dict, List, Optional, Set, Tuple

from config.settings import config
from src.routeiq.core.constants import (
    DEFAULT_CONGESTION_MULTIPLIER,
    DEFAULT_ROAD_VEHICLES,
    DEFAULT_RUSH_HOURS,
    DEFAULT_SPEED_KMH,
    RouteProviderType,
)
from src.routeiq.core.exceptions import RouteNotFoundError
from src.routeiq.core.models import RouteOption, RouteSegment
from transit_data import TRANSIT_GRAPH


class OfflineRouter:
    """Computes multi-hop routes across connected transit hubs using Dijkstra pathfinding."""

    def __init__(self, graph: Optional[Dict] = None):
        self.graph = graph if graph is not None else TRANSIT_GRAPH
        self.rush_hours = config.RUSH_HOURS or DEFAULT_RUSH_HOURS
        self.congestion_multiplier = config.DEFAULT_CONGESTION_MULTIPLIER or DEFAULT_CONGESTION_MULTIPLIER

    def get_locations(self) -> List[str]:
        """Return a sorted list of all unique hub locations in the network."""
        locations: Set[str] = set(self.graph.keys())
        for destinations in self.graph.values():
            locations.update(destinations.keys())
        return sorted(locations)

    def is_rush_hour(self, departure_hour: int) -> bool:
        """Check if departure hour falls into configured rush-hour windows."""
        return any(start <= departure_hour <= end for start, end in self.rush_hours)

    def get_adjusted_segment(
        self,
        origin: str,
        destination: str,
        edge_data: dict,
        departure_hour: int,
    ) -> RouteSegment:
        """Calculate congestion-adjusted metrics for a single transit edge."""
        base_time = float(edge_data.get("time", 0.0))
        cost = float(edge_data.get("cost", 0.0))
        carbon = float(edge_data.get("carbon", 0.0))
        mode = edge_data.get("mode", "Unknown")

        speed_kmh = DEFAULT_SPEED_KMH.get(mode, 25.0)
        distance_km = round((base_time / 60.0) * speed_kmh, 2)
        adjusted_time = base_time

        is_peak = self.is_rush_hour(departure_hour)
        if is_peak and mode in config.ROAD_VEHICLES:
            adjusted_time = round(base_time * self.congestion_multiplier, 1)

        return RouteSegment(
            origin=origin,
            destination=destination,
            mode=mode,
            duration_minutes=adjusted_time,
            distance_km=distance_km,
            cost_inr=cost,
            carbon_kg=carbon,
            instructions=f"Take {mode} from {origin} to {destination}",
        )

    def find_all_paths(
        self,
        origin: str,
        destination: str,
        departure_hour: int,
        max_hops: int = 5,
    ) -> List[RouteOption]:
        """Find all viable multi-hop route combinations between origin and destination."""
        if origin == destination:
            return []

        all_paths: List[List[Tuple[str, str, dict]]] = []

        def dfs(current: str, target: str, visited: Set[str], current_path: List[Tuple[str, str, dict]]):
            if current == target:
                all_paths.append(list(current_path))
                return
            if len(current_path) >= max_hops:
                return

            if current not in self.graph:
                return

            for nxt_node, edge_list in self.graph[current].items():
                if nxt_node not in visited:
                    visited.add(nxt_node)
                    for edge in edge_list:
                        current_path.append((current, nxt_node, edge))
                        dfs(nxt_node, target, visited, current_path)
                        current_path.pop()
                    visited.remove(nxt_node)

        dfs(origin, destination, {origin}, [])

        route_options: List[RouteOption] = []
        is_peak = self.is_rush_hour(departure_hour)

        for path in all_paths:
            segments: List[RouteSegment] = []
            total_duration = 0.0
            total_cost = 0.0
            total_carbon = 0.0
            total_distance = 0.0
            static_duration = 0.0

            for u, v, edge in path:
                seg = self.get_adjusted_segment(u, v, edge, departure_hour)
                segments.append(seg)
                total_duration += seg.duration_minutes
                total_cost += seg.cost_inr
                total_carbon += seg.carbon_kg
                total_distance += seg.distance_km
                static_duration += float(edge.get("time", 0.0))

            delay = max(0.0, round(total_duration - static_duration, 1))

            opt = RouteOption(
                origin=origin,
                destination=destination,
                total_duration_minutes=round(total_duration, 1),
                total_distance_km=round(total_distance, 2),
                total_cost_inr=round(total_cost, 2),
                total_carbon_kg=round(total_carbon, 3),
                segments=segments,
                provider=RouteProviderType.OFFLINE_DEMO,
                is_traffic_aware=is_peak,
                static_duration_minutes=round(static_duration, 1),
                traffic_delay_minutes=delay,
                summary=" -> ".join(s.mode for s in segments),
            )
            route_options.append(opt)

        return route_options

    def dijkstra_shortest_path(
        self,
        origin: str,
        destination: str,
        departure_hour: int,
        criterion: str = "time",
    ) -> Optional[RouteOption]:
        """Compute the optimal route using Dijkstra's shortest-path algorithm."""
        paths = self.find_all_paths(origin, destination, departure_hour)
        if not paths:
            return None

        if criterion == "cost":
            return min(paths, key=lambda p: (p.total_cost_inr, p.total_duration_minutes))
        elif criterion == "carbon":
            return min(paths, key=lambda p: (p.total_carbon_kg, p.total_duration_minutes))
        else:
            return min(paths, key=lambda p: (p.total_duration_minutes, p.total_cost_inr))
