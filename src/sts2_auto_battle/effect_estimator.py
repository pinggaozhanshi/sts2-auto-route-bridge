from __future__ import annotations

import re

from .card_library import CardLibrary
from .models import CardInstance


def estimate_card_damage(card: CardInstance, card_library: CardLibrary | None) -> int:
    definition = card_library.get(card.card_id) if card_library else None
    if definition and "damage" in definition.raw:
        return int(definition.raw["damage"])
    text = definition.text if definition else card.raw.get("text", "")
    match = re.search(r"deal\s+(\d+)\s+damage", text, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    if "strike" in card.name.lower():
        return 6
    return 0


def estimate_card_hits(card: CardInstance, card_library: CardLibrary | None) -> int:
    definition = card_library.get(card.card_id) if card_library else None
    if definition and "hits" in definition.raw:
        return max(1, int(definition.raw["hits"]))
    text = definition.text if definition else card.raw.get("text", "")
    match = re.search(r"deal\s+\d+\s+damage\s+(\d+)\s+times", text, flags=re.IGNORECASE)
    if match:
        return max(1, int(match.group(1)))
    match = re.search(r"deal\s+\d+\s+x\s*(\d+)\s+damage", text, flags=re.IGNORECASE)
    if match:
        return max(1, int(match.group(1)))
    return 1


def estimate_card_targets_all_enemies(card: CardInstance, card_library: CardLibrary | None) -> bool:
    definition = card_library.get(card.card_id) if card_library else None
    payload = definition.raw if definition else card.raw
    if "targets" in payload:
        return payload["targets"] in {"all_enemies", "aoe"}
    text = definition.text if definition else card.raw.get("text", "")
    return "all enemies" in text.lower()


def estimate_card_self_damage(card: CardInstance, card_library: CardLibrary | None) -> int:
    definition = card_library.get(card.card_id) if card_library else None
    payload = definition.raw if definition else card.raw
    if "self_damage" in payload:
        return max(0, int(payload["self_damage"]))
    text = definition.text if definition else card.raw.get("text", "")
    match = re.search(r"lose\s+(\d+)\s+hp", text, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 0


def estimate_card_draw(card: CardInstance, card_library: CardLibrary | None) -> int:
    definition = card_library.get(card.card_id) if card_library else None
    payload = definition.raw if definition else card.raw
    if "draw" in payload:
        return max(0, int(payload["draw"]))
    text = definition.text if definition else card.raw.get("text", "")
    match = re.search(r"draw\s+(\d+)\s+cards?", text, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 0


def estimate_card_energy_gain(card: CardInstance, card_library: CardLibrary | None) -> int:
    definition = card_library.get(card.card_id) if card_library else None
    payload = definition.raw if definition else card.raw
    if "energy_gain" in payload:
        return int(payload["energy_gain"])
    text = definition.text if definition else card.raw.get("text", "")
    match = re.search(r"gain\s+(\d+)\s+energy", text, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    return 0


def estimate_card_block(card: CardInstance, card_library: CardLibrary | None) -> int:
    definition = card_library.get(card.card_id) if card_library else None
    if definition and "block" in definition.raw:
        return int(definition.raw["block"])
    text = definition.text if definition else card.raw.get("text", "")
    match = re.search(r"gain\s+(\d+)\s+block", text, flags=re.IGNORECASE)
    if match:
        return int(match.group(1))
    if "defend" in card.name.lower():
        return 5
    return 0


def estimate_card_power_delta(card: CardInstance, card_library: CardLibrary | None) -> dict[str, int]:
    definition = card_library.get(card.card_id) if card_library else None
    payload = definition.raw if definition else card.raw
    power_delta = payload.get("power_delta")
    if isinstance(power_delta, dict):
        return {str(key): int(value) for key, value in power_delta.items()}

    text = definition.text if definition else card.raw.get("text", "")
    result: dict[str, int] = {}
    for power in ("strength", "dexterity"):
        match = re.search(rf"gain\s+(\d+)\s+{power}", text, flags=re.IGNORECASE)
        if match:
            result[power] = int(match.group(1))
    return result


def estimate_card_debuffs(card: CardInstance, card_library: CardLibrary | None) -> dict[str, int]:
    definition = card_library.get(card.card_id) if card_library else None
    payload = definition.raw if definition else card.raw
    debuffs = payload.get("debuffs")
    if isinstance(debuffs, dict):
        return {str(key): int(value) for key, value in debuffs.items()}

    text = definition.text if definition else card.raw.get("text", "")
    result: dict[str, int] = {}
    for debuff in ("weak", "vulnerable", "frail"):
        match = re.search(rf"apply\s+(\d+)\s+{debuff}", text, flags=re.IGNORECASE)
        if match:
            result[debuff] = int(match.group(1))
    return result
