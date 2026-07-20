from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class BridgeConfig:
    base_url: str = "http://127.0.0.1:17320"
    timeout_seconds: float = 0.25


@dataclass(slots=True)
class AIConfig:
    base_url: str = "https://api.openai.com/v1"
    api_key_env: str = "STS2_AI_API_KEY"
    model: str = "gpt-4.1-mini"
    timeout_seconds: float = 30.0
    low_latency_budget_seconds: float = 0.8

    @property
    def api_key(self) -> str:
        return os.environ.get(self.api_key_env, "")


@dataclass(slots=True)
class RuntimeConfig:
    collector: str = "bridge"
    executor: str = "bridge"
    planner: str = "ai"
    max_actions_per_turn: int = 20
    loop_sleep_seconds: float = 0.2
    simulator_max_nodes: int = 20_000
    simulator_max_time_seconds: float = 0.02
    dry_run: bool = True


@dataclass(slots=True)
class ScreenConfig:
    monitor_index: int = 1


@dataclass(slots=True)
class RouteConfig:
    max_paths: int = 10_000
    death_buffer: float = 6.0
    loss_weight: float = 1.35
    flexibility_weight: float = 1.8
    elite_reward: float = 15.0
    upgrade_reward: float = 8.0
    relic_reward: float = 10.0
    rest_heal_ratio: float = 0.30
    rest_hp_threshold: float = 0.65


@dataclass(slots=True)
class AppConfig:
    bridge: BridgeConfig
    ai: AIConfig
    runtime: RuntimeConfig
    screen: ScreenConfig
    route: RouteConfig


def load_config(path: str | Path) -> AppConfig:
    raw = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return AppConfig(
        bridge=BridgeConfig(**raw.get("bridge", {})),
        ai=AIConfig(**raw.get("ai", {})),
        runtime=RuntimeConfig(**raw.get("runtime", {})),
        screen=ScreenConfig(**raw.get("screen", {})),
        route=RouteConfig(**raw.get("route", {})),
    )
