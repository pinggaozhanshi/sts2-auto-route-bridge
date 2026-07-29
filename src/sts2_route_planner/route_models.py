from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


NodeType = Literal[
    "unknown", "shop", "treasure", "rest_site", "monster", "elite",
    "boss", "ancient", "unassigned",
]


@dataclass(slots=True, frozen=True)
class MapCoord:
    col: int
    row: int

    @property
    def key(self) -> str:
        return f"{self.col},{self.row}"


@dataclass(slots=True)
class RouteNode:
    coord: MapCoord
    node_type: NodeType
    children: list[MapCoord] = field(default_factory=list)
    visited: bool = False
    travelable: bool = False
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class RunResources:
    hp: int
    max_hp: int
    gold: int = 0
    potion_count: int = 0
    potion_slots: int = 0
    deck_size: int = 0
    upgraded_cards: int = 0
    relic_count: int = 0
    character: str = "unknown"
    deck_score: float = 0.0
    # Card ids (Codex ids or names) of deck cards that are not yet upgraded.
    # When present, rest-site smithing is scored from the card database
    # (upgrade_priority) instead of the raw unupgraded count.
    unupgraded_card_ids: list[str] = field(default_factory=list)

    @property
    def hp_ratio(self) -> float:
        return self.hp / max(1, self.max_hp)


@dataclass(slots=True)
class RouteState:
    act: int
    ascension: int
    floor: int
    current: MapCoord | None
    nodes: dict[str, RouteNode]
    resources: RunResources
    map_generation: int = 0
    seed: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    def node(self, coord: MapCoord) -> RouteNode:
        return self.nodes[coord.key]

    @property
    def available_next(self) -> list[RouteNode]:
        # Defensive: a current coord that is not a real map point (e.g. the
        # act-entrance virtual coord some bridges report) falls back to the
        # travelable set instead of raising KeyError.
        if self.current is None or self.current.key not in self.nodes:
            return [node for node in self.nodes.values() if node.travelable]
        return [self.node(coord) for coord in self.node(self.current).children if self.node(coord).travelable]


@dataclass(slots=True)
class RoutePlan:
    next_coord: MapCoord
    path: list[MapCoord]
    score: float
    survival_margin: float
    expected_hp_loss: float
    rationale: str
    alternatives: list[dict[str, Any]] = field(default_factory=list)
    state_fingerprint: str = ""
    max_rest_path: list[MapCoord] = field(default_factory=list)
    max_rest_survival_margin: float = 0.0
