from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path


@dataclass(slots=True)
class BridgeConfig:
    base_url: str = "http://127.0.0.1:17320"
    timeout_seconds: float = 0.25


@dataclass(slots=True)
class RuntimeConfig:
    loop_sleep_seconds: float = 0.2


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
    runtime: RuntimeConfig
    route: RouteConfig


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path)
    raw = tomllib.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    return AppConfig(
        bridge=BridgeConfig(**raw.get("bridge", {})),
        runtime=RuntimeConfig(**raw.get("runtime", {})),
        route=RouteConfig(**raw.get("route", {})),
    )
