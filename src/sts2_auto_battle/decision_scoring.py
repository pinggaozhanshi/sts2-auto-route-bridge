from __future__ import annotations

from dataclasses import replace
from dataclasses import dataclass

from .card_library import CardLibrary
from .combat_math import calculate_attack_damage, calculate_card_block, calculate_enemy_intent_damage
from .effect_estimator import (
    estimate_card_block,
    estimate_card_damage,
    estimate_card_debuffs,
    estimate_card_hits,
    estimate_card_power_delta,
    estimate_card_self_damage,
    estimate_card_targets_all_enemies,
)
from .models import BattleDecision, CombatState, Combatant, PlayerState


@dataclass(frozen=True, slots=True)
class DecisionScore:
    hp_loss: int
    damage: int
    block: int
    energy_used: int
    enemies_remaining_hp: int = 0
    self_damage: int = 0

    def sort_key(self) -> tuple[int, int, int, int, int, int]:
        return (self.hp_loss, self.enemies_remaining_hp, -self.damage, -self.block, self.self_damage, self.energy_used)


def score_decision(
    decision: BattleDecision,
    state: CombatState,
    card_library: CardLibrary | None,
) -> DecisionScore:
    card_by_id = {
        card.instance_id: card
        for card in state.hand + state.draw_pile
    }
    player = _copy_player(state.player)
    enemies = [_copy_combatant(enemy) for enemy in state.enemies if enemy.hp > 0]
    enemy_by_id = {enemy.combatant_id: enemy for enemy in enemies}
    damage_by_enemy: dict[str, int] = {}

    damage = 0
    block = 0
    energy_used = 0
    self_damage = 0
    for action in decision.actions:
        if action.type != "play_card" or not action.card_instance_id:
            continue
        card = card_by_id.get(action.card_instance_id)
        if card is None:
            continue
        card_damage = 0
        targets = _action_targets(action.target_id, enemy_by_id, card, card_library)
        for target in targets:
            target_damage = calculate_attack_damage(
                base_damage=estimate_card_damage(card, card_library),
                hits=estimate_card_hits(card, card_library),
                attacker=player,
                defender=target,
            )
            effective_damage = _apply_block(target_damage, target)
            card_damage += effective_damage
            if effective_damage > 0:
                damage_by_enemy[target.combatant_id] = damage_by_enemy.get(target.combatant_id, 0) + effective_damage
        damage += card_damage
        block += calculate_card_block(estimate_card_block(card, card_library), card, player)
        energy_used += card.cost_for_turn if card.cost_for_turn is not None else 0
        self_damage += estimate_card_self_damage(card, card_library)
        _apply_power_delta(player, estimate_card_power_delta(card, card_library))
        for target in targets:
            _apply_power_delta(target, estimate_card_debuffs(card, card_library))

    remaining_incoming_damage = sum(
        calculate_enemy_intent_damage(enemy, player)
        for enemy in enemies
        if damage_by_enemy.get(enemy.combatant_id, 0) < enemy.hp
    )
    enemies_remaining_hp = sum(
        max(0, enemy.hp - damage_by_enemy.get(enemy.combatant_id, 0))
        for enemy in enemies
    )
    hp_loss = max(0, remaining_incoming_damage - state.player.block - block) + self_damage
    return DecisionScore(
        hp_loss=hp_loss,
        damage=damage,
        block=block,
        energy_used=energy_used,
        enemies_remaining_hp=enemies_remaining_hp,
        self_damage=self_damage,
    )


def choose_better(
    current: tuple[BattleDecision, DecisionScore],
    candidate: tuple[BattleDecision, DecisionScore],
) -> tuple[BattleDecision, DecisionScore]:
    return candidate if candidate[1].sort_key() < current[1].sort_key() else current


def _copy_player(player: PlayerState) -> PlayerState:
    return replace(player, powers=dict(player.powers), relics=list(player.relics), potions=list(player.potions))


def _copy_combatant(combatant: Combatant) -> Combatant:
    return replace(combatant, powers=dict(combatant.powers), raw=dict(combatant.raw))


def _apply_power_delta(combatant: Combatant, deltas: dict[str, int]) -> None:
    for name, amount in deltas.items():
        normalized = name.lower().replace(" ", "_").replace("-", "_")
        combatant.powers[normalized] = combatant.powers.get(normalized, 0) + amount


def _action_targets(
    target_id: str | None,
    enemy_by_id: dict[str, Combatant],
    card,
    card_library: CardLibrary | None,
) -> list[Combatant]:
    if target_id == "all_enemies" or estimate_card_targets_all_enemies(card, card_library):
        return list(enemy_by_id.values())
    target = enemy_by_id.get(target_id or "")
    return [target] if target is not None else []


def _apply_block(damage: int, defender: Combatant) -> int:
    effective_damage = max(0, damage - defender.block)
    defender.block = max(0, defender.block - damage)
    return effective_damage
