from __future__ import annotations

import statistics
import time

from .card_library import CardLibrary
from .collectors import BridgeStateCollector


def benchmark_bridge(base_url: str, timeout_seconds: float, iterations: int = 50) -> dict:
    collector = BridgeStateCollector(base_url, timeout_seconds)
    health_ms = _measure(lambda: collector.health(), iterations)
    state_ms = _measure(lambda: collector.collect(), iterations)
    return {
        "iterations": iterations,
        "health_ms_avg": round(statistics.mean(health_ms), 3),
        "health_ms_p95": round(_p95(health_ms), 3),
        "state_ms_avg": round(statistics.mean(state_ms), 3),
        "state_ms_p95": round(_p95(state_ms), 3),
    }


def benchmark_planner(planner, state, card_library: CardLibrary | None, iterations: int = 100) -> dict:
    timings = _measure(lambda: planner.plan(state, card_library), iterations)
    return {
        "iterations": iterations,
        "planner_ms_avg": round(statistics.mean(timings), 3),
        "planner_ms_p95": round(_p95(timings), 3),
        "planner_ms_max": round(max(timings), 3),
    }


def _measure(fn, iterations: int) -> list[float]:
    timings: list[float] = []
    for _ in range(iterations):
        start = time.perf_counter()
        fn()
        timings.append((time.perf_counter() - start) * 1000)
    return timings


def _p95(values: list[float]) -> float:
    if len(values) < 2:
        return values[0]
    return statistics.quantiles(values, n=20)[18]
