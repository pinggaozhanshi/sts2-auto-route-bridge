from __future__ import annotations

import time
from typing import Protocol

from .http_client import JsonHttpClient
from .route_collectors import state_fingerprint
from .route_models import RoutePlan, RouteState
from .route_planner import AdaptiveRoutePlanner


class RouteCollector(Protocol):
    def collect(self) -> RouteState: ...


class RouteExecutor(Protocol):
    def select(self, plan: RoutePlan) -> dict: ...


class BridgeRouteExecutor:
    def __init__(self, base_url: str, timeout_seconds: float = 0.25) -> None:
        self._client = JsonHttpClient(base_url.rstrip("/"), timeout_seconds)

    def select(self, plan: RoutePlan) -> dict:
        return self._client.post_json("/actions/select-map-node", {
            "col": plan.next_coord.col,
            "row": plan.next_coord.row,
            "state_fingerprint": plan.state_fingerprint,
        })


class DryRunRouteExecutor:
    def __init__(self) -> None:
        self.last_plan: RoutePlan | None = None

    def select(self, plan: RoutePlan) -> dict:
        self.last_plan = plan
        return {"ok": True, "dry_run": True}


class AdaptiveRouteEngine:
    def __init__(self, collector: RouteCollector, planner: AdaptiveRoutePlanner, executor: RouteExecutor) -> None:
        self.collector = collector
        self.planner = planner
        self.executor = executor

    def run_once(self) -> RoutePlan:
        state = self.collector.collect()
        plan = self.planner.plan(state)
        # Re-read immediately before acting so rewards, HP, or map changes cannot make a stale plan execute.
        fresh = self.collector.collect()
        if state_fingerprint(fresh) != plan.state_fingerprint:
            plan = self.planner.plan(fresh)
        result = self.executor.select(plan)
        if not result.get("ok", False):
            raise RuntimeError(str(result.get("message", "route selection rejected")))
        return plan

    def run_loop(self, interval_seconds: float = 0.25, max_iterations: int | None = None) -> None:
        last_fingerprint = ""
        iterations = 0
        while max_iterations is None or iterations < max_iterations:
            state = self.collector.collect()
            fingerprint = state_fingerprint(state)
            if state.available_next and fingerprint != last_fingerprint:
                plan = self.planner.plan(state)
                result = self.executor.select(plan)
                if not result.get("ok", False):
                    raise RuntimeError(str(result.get("message", "route selection rejected")))
                last_fingerprint = fingerprint
            iterations += 1
            time.sleep(interval_seconds)
