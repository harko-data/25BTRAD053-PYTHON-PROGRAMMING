"""Routing optimizer interface bridging routing and optimization layers."""

from __future__ import annotations

from typing import List, Optional

from src.routeiq.core.models import ComparisonResult, RouteOption
from src.routeiq.optimization.multi_criteria import MultiCriteriaOptimizer
from src.routeiq.routing.offline_router import OfflineRouter


class RouteOptimizer:
    """Routing optimizer maintaining backward compatibility."""

    def __init__(self, router: Optional[OfflineRouter] = None):
        self.router = router if router is not None else OfflineRouter()
        self.optimizer = MultiCriteriaOptimizer()

    def pick_best(
        self,
        options: List[RouteOption],
        priority: str = "Fastest",
    ) -> Optional[RouteOption]:
        return self.optimizer.pick_best(options, priority)

    def compare_all(self, options: List[RouteOption]) -> ComparisonResult:
        return self.optimizer.compare_all(options)
