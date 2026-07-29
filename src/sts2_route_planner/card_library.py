from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class CardDefinition:
    card_id: str
    name: str
    character: str = "unknown"
    type: str = "unknown"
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


class CardLibrary:
    """Card upgrade values used when scoring rest-site smithing."""

    def __init__(self, cards: dict[str, CardDefinition]) -> None:
        self._cards = cards
        self._by_name = {card.name.lower(): card for card in cards.values()}

    @classmethod
    def from_json(cls, path: str | Path) -> "CardLibrary":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("cards"), dict):
            data = data["cards"]
        cards = {
            card_id: _definition_from_payload(card_id, payload)
            for card_id, payload in data.items()
        }
        return cls(cards)

    def __len__(self) -> int:
        return len(self._cards)

    def get(self, card_id: str) -> CardDefinition | None:
        card = self._cards.get(card_id)
        if card is None:
            normalized = card_id.replace(" ", "_").replace("-", "_").upper()
            card = self._cards.get(normalized)
            if card is None and "." in normalized:
                card = self._cards.get(normalized.rsplit(".", 1)[-1])
        return card or self._by_name.get(card_id.lower())

    def upgrade_score_of(self, card_id: str) -> float:
        card = self.get(card_id)
        return card.upgrade_score if card else 0.0

    def best_upgrade_score(self, card_ids: list[str]) -> float:
        return max((self.upgrade_score_of(card_id) for card_id in card_ids), default=0.0)

    def upgrade_scores_for(self, card_ids: list[str]) -> list[float]:
        """Returns one smith value per remaining card, strongest first."""
        return sorted(
            (score for card_id in card_ids if (score := self.upgrade_score_of(card_id)) > 0.0),
            reverse=True,
        )


def _definition_from_payload(card_id: str, payload: dict[str, Any]) -> CardDefinition:
    return CardDefinition(
        card_id=card_id,
        name=str(payload.get("name", card_id)),
        character=str(payload.get("character", "unknown")),
        type=str(payload.get("type", "unknown")),
        cost=payload.get("cost"),
        text=str(payload.get("text", "")),
        tags=list(payload.get("tags", [])),
        rarity=str(payload.get("rarity", "")),
        cost_upgraded=payload.get("cost_upgraded"),
        upgrade_priority=str(payload.get("upgrade_priority", "")),
        upgrade_score=float(payload.get("upgrade_score", 0.0)),
        upgrade_reason=str(payload.get("upgrade_reason", "")),
        tier_community=str(payload.get("tier_community", "")),
        raw=payload,
    )
