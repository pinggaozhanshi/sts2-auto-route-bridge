from __future__ import annotations

import json
from pathlib import Path
from typing import Protocol

from .http_client import JsonHttpClient
from .models import CardInstance, Combatant, CombatState, PlayerState


class StateCollector(Protocol):
    def collect(self) -> CombatState:
        """Return a complete snapshot of the current combat state."""


class BridgeStateCollector:
    """Collects state from an in-game mod bridge exposed on localhost."""

    def __init__(self, base_url: str, timeout_seconds: float = 0.25) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self._client = JsonHttpClient(self.base_url, timeout_seconds)

    def collect(self) -> CombatState:
        payload = self._get_json("/state/combat")
        return combat_state_from_bridge(payload)

    def health(self) -> dict:
        return self._get_json("/health")

    def _get_json(self, path: str) -> dict:
        return self._client.get_json(path)


class ScreenStateCollector:
    """Screenshot/OCR fallback.

    The public method is in place so the rest of the system can run unchanged.
    The next implementation step is to add:
    - mss screen capture
    - fixed-region detectors for hand/enemies/player bars
    - OCR or template matching for names, costs, HP and intents
    """

    def __init__(self, monitor_index: int = 1) -> None:
        self.monitor_index = monitor_index

    def collect(self) -> CombatState:
        raise NotImplementedError(
            "Screen collection is scaffolded but not trained yet. Use BridgeStateCollector first."
        )


class MockStateCollector:
    """Loads a combat snapshot from disk for local pipeline tests."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def collect(self) -> CombatState:
        return combat_state_from_bridge(json.loads(self.path.read_text(encoding="utf-8")))


def combat_state_from_bridge(payload: dict) -> CombatState:
    player_payload = payload["player"]
    player = PlayerState(
        combatant_id=str(player_payload.get("id", "player")),
        name=str(player_payload.get("name", "Player")),
        hp=int(player_payload.get("hp", 0)),
        max_hp=int(player_payload.get("max_hp", 0)),
        block=int(player_payload.get("block", 0)),
        powers=dict(player_payload.get("powers", {})),
        energy=int(player_payload.get("energy", 0)),
        max_energy=int(player_payload.get("max_energy", 0)),
        relics=list(player_payload.get("relics", [])),
        potions=list(player_payload.get("potions", [])),
        raw=player_payload,
    )
    return CombatState(
        turn=int(payload.get("turn", 1)),
        player=player,
        enemies=[_combatant_from_payload(enemy, f"enemy_{i}") for i, enemy in enumerate(payload.get("enemies", []))],
        hand=[_card_from_payload(card, "hand", i) for i, card in enumerate(payload.get("hand", []))],
        draw_pile=[_card_from_payload(card, "draw_pile", i) for i, card in enumerate(payload.get("draw_pile", []))],
        discard_pile=[_card_from_payload(card, "discard_pile", i) for i, card in enumerate(payload.get("discard_pile", []))],
        exhaust_pile=[_card_from_payload(card, "exhaust_pile", i) for i, card in enumerate(payload.get("exhaust_pile", []))],
        deck=[_card_from_payload(card, "deck", i) for i, card in enumerate(payload.get("deck", []))],
        seed=payload.get("seed"),
        raw=payload,
    )


def _combatant_from_payload(payload: dict, default_id: str) -> Combatant:
    return Combatant(
        combatant_id=str(payload.get("id", default_id)),
        name=str(payload.get("name", default_id)),
        hp=int(payload.get("hp", 0)),
        max_hp=int(payload.get("max_hp", 0)),
        block=int(payload.get("block", 0)),
        intent=payload.get("intent"),
        intent_damage=payload.get("intent_damage"),
        powers=dict(payload.get("powers", {})),
        raw=payload,
    )


def _card_from_payload(payload: dict, zone: str, position: int) -> CardInstance:
    card_id = str(payload.get("card_id", payload.get("id", "unknown")))
    return CardInstance(
        instance_id=str(payload.get("instance_id", f"{zone}_{position}")),
        card_id=card_id,
        name=str(payload.get("name", card_id)),
        zone=zone,
        cost_for_turn=payload.get("cost_for_turn", payload.get("cost")),
        upgraded=bool(payload.get("upgraded", False)),
        playable=bool(payload.get("playable", True)),
        position=position,
        raw=payload,
    )
