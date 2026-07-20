from __future__ import annotations

import argparse
from pathlib import Path

from .ai_client import AIPlanner
from .card_library import CardLibrary
from .collectors import BridgeStateCollector, MockStateCollector, ScreenStateCollector
from .config import load_config
from .engine import AutoBattleEngine
from .executors import BridgeActionExecutor, DryRunExecutor, ScreenActionExecutor
from .heuristic_planner import HeuristicPlanner
from .hybrid_planner import HybridPlanner
from .latency import benchmark_bridge, benchmark_planner
from .simulator_planner import SimulatorPlanner


def main() -> None:
    parser = argparse.ArgumentParser(description="Slay the Spire 2 auto-battle assistant")
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--cards", default="data/cards.example.json")
    parser.add_argument("--mock-state", default="data/mock_combat.json")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    parser.add_argument("--bench-latency", action="store_true")
    parser.add_argument("--bench-planner", action="store_true")
    parser.add_argument("--bench-iterations", type=int, default=50)
    parser.add_argument("--max-iterations", type=int)
    parser.add_argument("--planner", choices=["ai", "heuristic", "simulator", "hybrid"])
    parser.add_argument("--collector", choices=["bridge", "screen", "mock"])
    args = parser.parse_args()

    config = load_config(args.config)
    card_library = CardLibrary.from_json(args.cards) if Path(args.cards).exists() else None
    collector = _build_collector(config, args.collector, args.mock_state)
    if args.bench_latency:
        result = benchmark_bridge(config.bridge.base_url, config.bridge.timeout_seconds, args.bench_iterations)
        print(result)
        return
    if args.doctor:
        _run_doctor(collector)
        return
    planner = _build_planner(config, args.planner)
    if args.bench_planner:
        state = collector.collect()
        result = benchmark_planner(planner, state, card_library, args.bench_iterations)
        print(result)
        return
    executor = DryRunExecutor() if args.dry_run or config.runtime.dry_run else _build_executor(config)
    engine = AutoBattleEngine(
        collector=collector,
        planner=planner,
        executor=executor,
        card_library=card_library,
        max_actions_per_turn=config.runtime.max_actions_per_turn,
        loop_sleep_seconds=config.runtime.loop_sleep_seconds,
    )
    if args.loop:
        engine.run_loop(max_iterations=args.max_iterations)
    else:
        engine.run_once()


def _build_collector(config, override: str | None, mock_state_path: str):
    collector_name = override or config.runtime.collector
    if collector_name == "bridge":
        return BridgeStateCollector(config.bridge.base_url, config.bridge.timeout_seconds)
    if collector_name == "screen":
        return ScreenStateCollector(config.screen.monitor_index)
    if collector_name == "mock":
        return MockStateCollector(mock_state_path)
    raise ValueError(f"Unknown collector: {collector_name}")


def _build_planner(config, override: str | None):
    planner_name = override or config.runtime.planner
    if planner_name == "ai":
        return AIPlanner(
            base_url=config.ai.base_url,
            api_key=config.ai.api_key,
            model=config.ai.model,
            timeout_seconds=config.ai.timeout_seconds,
        )
    if planner_name == "heuristic":
        return HeuristicPlanner()
    if planner_name == "simulator":
        return SimulatorPlanner(
            max_nodes=config.runtime.simulator_max_nodes,
            max_time_seconds=config.runtime.simulator_max_time_seconds,
        )
    if planner_name == "hybrid":
        return HybridPlanner(
            simulator=SimulatorPlanner(
                max_nodes=config.runtime.simulator_max_nodes,
                max_time_seconds=config.runtime.simulator_max_time_seconds,
            ),
            ai=AIPlanner(
                base_url=config.ai.base_url,
                api_key=config.ai.api_key,
                model=config.ai.model,
                timeout_seconds=min(config.ai.timeout_seconds, config.ai.low_latency_budget_seconds),
            ),
            ai_budget_seconds=config.ai.low_latency_budget_seconds,
        )
    raise ValueError(f"Unknown planner: {planner_name}")


def _build_executor(config):
    if config.runtime.executor == "bridge":
        return BridgeActionExecutor(config.bridge.base_url, config.bridge.timeout_seconds)
    if config.runtime.executor == "screen":
        return ScreenActionExecutor()
    raise ValueError(f"Unknown executor: {config.runtime.executor}")


def _run_doctor(collector) -> None:
    if hasattr(collector, "health"):
        health = collector.health()
        print(f"bridge health: {health}")
    state = collector.collect()
    print(
        "combat state: "
        f"turn={state.turn}, player={state.player.name}, hp={state.player.hp}/{state.player.max_hp}, "
        f"hand={len(state.hand)}, enemies={len(state.enemies)}"
    )


if __name__ == "__main__":
    main()
