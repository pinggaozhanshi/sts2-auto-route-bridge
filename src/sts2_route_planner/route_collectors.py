from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .http_client import JsonHttpClient
from .route_models import MapCoord, RouteNode, RouteState, RunResources


class BridgeRouteCollector:
    def __init__(self, base_url: str, timeout_seconds: float = 0.25) -> None:
        self._client = JsonHttpClient(base_url.rstrip("/"), timeout_seconds)

    def collect(self) -> RouteState:
        return route_state_from_bridge(self._client.get_json("/state/run"))


class MockRouteCollector:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def collect(self) -> RouteState:
        return route_state_from_bridge(json.loads(self.path.read_text(encoding="utf-8")))


def route_state_from_bridge(payload: dict) -> RouteState:
    resource_payload = payload.get("resources", {})
    resources = RunResources(
        hp=int(resource_payload.get("hp", 0)),
        max_hp=int(resource_payload.get("max_hp", 1)),
        gold=int(resource_payload.get("gold", 0)),
        potion_count=int(resource_payload.get("potion_count", 0)),
        potion_slots=int(resource_payload.get("potion_slots", 0)),
        deck_size=int(resource_payload.get("deck_size", 0)),
        upgraded_cards=int(resource_payload.get("upgraded_cards", 0)),
        relic_count=int(resource_payload.get("relic_count", 0)),
        character=str(resource_payload.get("character", "unknown")),
        deck_score=float(resource_payload.get("deck_score", 0.0)),
        unupgraded_card_ids=[str(card_id) for card_id in resource_payload.get("unupgraded_card_ids", [])],
    )
    nodes: dict[str, RouteNode] = {}
    for item in payload.get("nodes", []):
        coord = MapCoord(int(item["col"]), int(item["row"]))
        nodes[coord.key] = RouteNode(
            coord=coord,
            node_type=_normalize_type(str(item.get("type", "unknown"))),
            children=[MapCoord(int(child["col"]), int(child["row"])) for child in item.get("children", [])],
            visited=bool(item.get("visited", False)),
            travelable=bool(item.get("travelable", False)),
            metadata=dict(item.get("metadata", {})),
        )
    current_payload = payload.get("current")
    current = None if current_payload is None else MapCoord(int(current_payload["col"]), int(current_payload["row"]))
    return RouteState(
        act=int(payload.get("act", 1)),
        ascension=int(payload.get("ascension", 0)),
        floor=int(payload.get("floor", 0)),
        current=current,
        nodes=nodes,
        resources=resources,
        map_generation=int(payload.get("map_generation", 0)),
        seed=payload.get("seed"),
        raw=payload,
    )


def state_fingerprint(state: RouteState) -> str:
    material = {
        "act": state.act,
        "floor": state.floor,
        "current": state.current.key if state.current else None,
        "hp": state.resources.hp,
        "gold": state.resources.gold,
        "potions": state.resources.potion_count,
        "deck_size": state.resources.deck_size,
        "upgrades": state.resources.upgraded_cards,
        "relics": state.resources.relic_count,
        "deck_score": state.resources.deck_score,
        "generation": state.map_generation,
    }
    return hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest()[:16]


def _normalize_type(value: str) -> str:
    normalized = value.strip().lower().replace("restsite", "rest_site").replace("rest site", "rest_site")
    allowed = {"unknown", "shop", "treasure", "rest_site", "monster", "elite", "boss", "ancient", "unassigned"}
    return normalized if normalized in allowed else "unknown"
