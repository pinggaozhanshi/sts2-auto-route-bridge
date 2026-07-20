from __future__ import annotations

from .models import CardInstance, Combatant, PlayerState


def power_value(combatant: Combatant, *names: str) -> int:
    normalized = {_normalize_power_name(key): value for key, value in combatant.powers.items()}
    for name in names:
        value = normalized.get(_normalize_power_name(name))
        if value is not None:
            return int(value)
    return 0


def calculate_attack_damage(
    base_damage: int,
    hits: int,
    attacker: Combatant,
    defender: Combatant,
) -> int:
    strength = power_value(attacker, "strength")
    per_hit = max(0, base_damage + strength)
    if power_value(attacker, "weak") > 0:
        per_hit = int(per_hit * 0.75)
    if power_value(defender, "vulnerable") > 0:
        per_hit = int(per_hit * 1.5)
    return per_hit * max(1, hits)


def calculate_card_block(base_block: int, card: CardInstance, player: PlayerState) -> int:
    if base_block <= 0:
        return 0
    block = base_block + power_value(player, "dexterity", "dex")
    block = max(0, block)
    if power_value(player, "frail") > 0:
        block = int(block * 0.75)
    return block


def calculate_enemy_intent_damage(enemy: Combatant, player: PlayerState) -> int:
    raw = enemy.intent_damage or 0
    if raw <= 0:
        return 0
    if enemy.raw.get("intent_damage_is_final") is True:
        return raw

    hits = _intent_hits(enemy)
    if hits <= 1:
        return calculate_attack_damage(raw, 1, enemy, player)

    base_per_hit = max(0, raw // hits)
    return calculate_attack_damage(base_per_hit, hits, enemy, player)


def _intent_hits(enemy: Combatant) -> int:
    for key in ("intent_hits", "hits", "intent_count", "attack_count"):
        value = enemy.raw.get(key)
        if value is not None:
            return max(1, int(value))
    return 1


def _normalize_power_name(name: str) -> str:
    return name.lower().replace(" ", "_").replace("-", "_")
