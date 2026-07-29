from __future__ import annotations

import argparse
import json

from .config import load_config
from .route_collectors import BridgeRouteCollector, MockRouteCollector
from .route_engine import AdaptiveRouteEngine, BridgeRouteExecutor, DryRunRouteExecutor
from .route_planner import AdaptiveRoutePlanner, RoutePolicy


def main() -> None:
    parser = argparse.ArgumentParser(description="Slay the Spire 2 adaptive route planner")
    parser.add_argument("--config", default="config.toml")
    parser.add_argument("--mock-state", default="data/mock_route.json")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--loop", action="store_true")
    parser.add_argument("--max-iterations", type=int)
    args = parser.parse_args()

    config = load_config(args.config)
    collector = MockRouteCollector(args.mock_state) if args.mock else BridgeRouteCollector(
        config.bridge.base_url, config.bridge.timeout_seconds
    )
    executor = DryRunRouteExecutor() if args.dry_run or args.mock else BridgeRouteExecutor(
        config.bridge.base_url, max(1.2, config.bridge.timeout_seconds)
    )
    engine = AdaptiveRouteEngine(collector, AdaptiveRoutePlanner(RoutePolicy(
        max_paths=config.route.max_paths,
        death_buffer=config.route.death_buffer,
        loss_weight=config.route.loss_weight,
        flexibility_weight=config.route.flexibility_weight,
        elite_reward=config.route.elite_reward,
        upgrade_reward=config.route.upgrade_reward,
        relic_reward=config.route.relic_reward,
        rest_heal_ratio=config.route.rest_heal_ratio,
        rest_hp_threshold=config.route.rest_hp_threshold,
    )), executor)
    if args.loop:
        engine.run_loop(config.runtime.loop_sleep_seconds, args.max_iterations)
        return
    plan = engine.run_once()
    print(json.dumps({
        "next": {"col": plan.next_coord.col, "row": plan.next_coord.row},
        "path": [{"col": coord.col, "row": coord.row} for coord in plan.path],
        "max_rest_path": [{"col": coord.col, "row": coord.row} for coord in plan.max_rest_path],
        "max_rest_survival_margin": plan.max_rest_survival_margin,
        "score": plan.score,
        "survival_margin": plan.survival_margin,
        "expected_hp_loss": plan.expected_hp_loss,
        "rationale": plan.rationale,
        "alternatives": plan.alternatives,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
