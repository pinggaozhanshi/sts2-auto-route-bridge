from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


CardType = Literal["attack", "skill", "power", "status", "curse", "unknown"]
ActionType = Literal["play_card", "use_potion", "end_turn", "wait"]


@dataclass(slots=True)
class CardDefinition:
    card_id: str
    name: str
    character: str = "unknown"
    type: CardType = "unknown"
    cost: int | str | None = None
    text: str = ""
    tags: list[str] = field(default_factory=list)
    rarity: str = ""
    cost_upgraded: int | None = None
    upgrade_priority: str = ""
    upgrade_score: float = 0.0
    upgrade_reason: str = ""
    tier_community: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class CardInstance:
    instance_id: str
    card_id: str
    name: str
    zone: Literal["hand", "draw_pile", "discard_pile", "exhaust_pile", "deck"]
    cost_for_turn: int | None = None
    upgraded: bool = False
    playable: bool = True
    position: int | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Combatant:
    combatant_id: str
    name: str
    hp: int
    max_hp: int
    block: int = 0
    intent: str | None = None
    intent_damage: int | None = None
    powers: dict[str, int] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PlayerState(Combatant):
    energy: int = 0
    max_energy: int = 0
    relics: list[str] = field(default_factory=list)
    potions: list[str] = field(default_factory=list)


@dataclass(slots=True)
class CombatState:
    turn: int
    player: PlayerState
    enemies: list[Combatant]
    hand: list[CardInstance]
    draw_pile: list[CardInstance] = field(default_factory=list)
    discard_pile: list[CardInstance] = field(default_factory=list)
    exhaust_pile: list[CardInstance] = field(default_factory=list)
    deck: list[CardInstance] = field(default_factory=list)
    seed: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def is_combat_over(self) -> bool:
        return self.player.hp <= 0 or all(enemy.hp <= 0 for enemy in self.enemies)


@dataclass(slots=True)
class BattleAction:
    type: ActionType
    card_instance_id: str | None = None
    target_id: str | None = None
    potion_id: str | None = None
    note: str | None = None


@dataclass(slots=True)
class BattleDecision:
    goal: str
    actions: list[BattleAction]
    reasoning_summary: str = ""
    raw: dict[str, Any] = field(default_factory=dict)
