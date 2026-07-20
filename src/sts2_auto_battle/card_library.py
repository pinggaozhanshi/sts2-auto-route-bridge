from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import CardDefinition


class CardLibrary:
    """Local card database used to enrich live combat state before planning.

    Loads either the legacy flat mapping (``data/cards.example.json``) or the
    generated database (``data/cards_db.json``, an object with ``_meta`` and a
    ``cards`` mapping produced by ``tools/build_card_db.py``). Lookups accept
    the canonical Codex id (``"ZAP"``), any case variant, or the English card
    name (``"Zap"``).
    """

    def __init__(self, cards: dict[str, CardDefinition]) -> None:
        self._cards = cards
        self._by_name = {card.name.lower(): card for card in cards.values()}

    @classmethod
    def from_json(cls, path: str | Path) -> "CardLibrary":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("cards"), dict):
            data = data["cards"]
        cards: dict[str, CardDefinition] = {}
        for card_id, payload in data.items():
            cards[card_id] = _definition_from_payload(card_id, payload)
        return cls(cards)

    def __len__(self) -> int:
        return len(self._cards)

    def get(self, card_id: str) -> CardDefinition | None:
        # Accepts Codex ids ("ZAP"), game ids in any casing or dot-prefixed
        # form ("CardId.ZAP"), human ids ("Echo Form"), or English names.
        card = self._cards.get(card_id)
        if card is None:
            normalized = card_id.replace(" ", "_").replace("-", "_").upper()
            card = self._cards.get(normalized)
            if card is None and "." in normalized:
                card = self._cards.get(normalized.rsplit(".", 1)[-1])
        if card is None:
            card = self._by_name.get(card_id.lower())
        return card

    def upgrade_score_of(self, card_id: str) -> float:
        card = self.get(card_id)
        return card.upgrade_score if card else 0.0

    def best_upgrade_score(self, card_ids: list[str]) -> float:
        """Highest upgrade value among the given (unupgraded) cards; 0 if none
        is upgradable or known. Drives rest-site smith scoring."""
        return max((self.upgrade_score_of(card_id) for card_id in card_ids), default=0.0)

    def as_prompt_context(self, card_ids: list[str]) -> list[dict[str, Any]]:
        seen: set[str] = set()
        result: list[dict[str, Any]] = []
        for card_id in card_ids:
            if card_id in seen:
                continue
            seen.add(card_id)
            card = self.get(card_id)
            if card is None:
                continue
            result.append(
                {
                    "id": card.card_id,
                    "name": card.name,
                    "type": card.type,
                    "cost": card.cost,
                    "text": card.text,
                    "tags": card.tags,
                }
            )
        return result


def _definition_from_payload(card_id: str, payload: dict[str, Any]) -> CardDefinition:
    return CardDefinition(
        card_id=card_id,
        name=str(payload.get("name", card_id)),
        character=str(payload.get("character", "unknown")),
        type=payload.get("type", "unknown"),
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
