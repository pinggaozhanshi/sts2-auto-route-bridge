from __future__ import annotations

import time
from dataclasses import dataclass

from .card_library import CardLibrary
from .decision_scoring import DecisionScore, score_decision
from .effect_estimator import (
    estimate_card_block,
    estimate_card_damage,
    estimate_card_debuffs,
    estimate_card_draw,
    estimate_card_energy_gain,
    estimate_card_power_delta,
    estimate_card_self_damage,
    estimate_card_targets_all_enemies,
)
from .models import BattleAction, BattleDecision, CardInstance, CombatState


@dataclass(slots=True)
class SequenceScore:
    actions: list[BattleAction]
    hp_loss: int
    damage: int
    block: int
    energy_used: int
    enemies_remaining_hp: int = 0
    self_damage: int = 0


class SimulatorPlanner:
    """Searches legal card orders and minimizes estimated HP loss for this turn."""

    def __init__(self, max_nodes: int = 20_000, max_time_seconds: float = 0.02) -> None:
        self.max_nodes = max_nodes
        self.max_time_seconds = max_time_seconds

    def plan(self, state: CombatState, card_library: CardLibrary | None = None) -> BattleDecision:
        enemies = [enemy for enemy in state.enemies if enemy.hp > 0]
        incoming_damage = sum(enemy.intent_damage or 0 for enemy in enemies)
        best = SequenceScore(
            actions=[],
            hp_loss=max(0, incoming_damage - state.player.block),
            damage=0,
            block=0,
            energy_used=0,
            enemies_remaining_hp=sum(enemy.hp for enemy in enemies),
            self_damage=0,
        )
        started_at = time.perf_counter()
        deadline = started_at + self.max_time_seconds
        nodes_visited = 0
        truncated = False

        def search(
            remaining_cards: list[CardInstance],
            energy_left: int,
            actions: list[BattleAction],
            damage: int,
            block: int,
            energy_used: int,
        ) -> None:
            nonlocal best, nodes_visited, truncated
            nodes_visited += 1
            if nodes_visited > self.max_nodes or time.perf_counter() > deadline:
                truncated = True
                return

            partial_decision = BattleDecision(goal="score", actions=actions)
            score = score_decision(partial_decision, state, card_library)
            candidate = SequenceScore(
                actions=list(actions),
                hp_loss=score.hp_loss,
                damage=score.damage,
                block=score.block,
                energy_used=score.energy_used,
                enemies_remaining_hp=score.enemies_remaining_hp,
                self_damage=score.self_damage,
            )
            if _is_better(candidate, best):
                best = candidate

            for index, card in enumerate(remaining_cards):
                if not card.playable:
                    continue
                cost = card.cost_for_turn if card.cost_for_turn is not None else 0
                if cost > energy_left:
                    continue

                card_damage = estimate_card_damage(card, card_library)
                card_block = estimate_card_block(card, card_library)
                card_debuffs = estimate_card_debuffs(card, card_library)
                card_power_delta = estimate_card_power_delta(card, card_library)
                card_self_damage = estimate_card_self_damage(card, card_library)
                card_draw = estimate_card_draw(card, card_library)
                card_energy_gain = estimate_card_energy_gain(card, card_library)
                if (
                    card_damage <= 0
                    and card_block <= 0
                    and not card_debuffs
                    and not card_power_delta
                    and card_self_damage <= 0
                    and card_draw <= 0
                    and card_energy_gain <= 0
                ):
                    continue

                if estimate_card_targets_all_enemies(card, card_library):
                    target_ids = ["all_enemies"]
                else:
                    target_ids = [enemy.combatant_id for enemy in enemies] if card_damage > 0 or card_debuffs else [None]
                for action_target in target_ids:
                    next_action = BattleAction(
                        type="play_card",
                        card_instance_id=card.instance_id,
                        target_id=action_target,
                    )
                    search(
                        _remaining_after_play(remaining_cards, index, state.draw_pile, card_draw),
                        energy_left - cost + card_energy_gain,
                        actions + [next_action],
                        damage + card_damage,
                        block + card_block,
                        energy_used + cost,
                    )

        search(state.hand, state.player.energy, [], 0, 0, 0)
        actions = best.actions + [BattleAction(type="end_turn")]
        return BattleDecision(
            goal="minimize_hp_loss",
            reasoning_summary=(
                f"Simulator estimated hp_loss={best.hp_loss}, damage={best.damage}, "
                f"block={best.block}, energy_used={best.energy_used}."
            ),
            actions=actions,
            raw={
                "goal": "minimize_hp_loss",
                "reasoning_summary": (
                    f"Simulator estimated hp_loss={best.hp_loss}, damage={best.damage}, "
                    f"block={best.block}, energy_used={best.energy_used}."
                ),
                "actions": [
                    {
                        "type": action.type,
                        "card_instance_id": action.card_instance_id,
                        "target_id": action.target_id,
                        "potion_id": action.potion_id,
                    }
                    for action in actions
                ],
                "score": {
                    "hp_loss": best.hp_loss,
                    "damage": best.damage,
                    "block": best.block,
                    "energy_used": best.energy_used,
                    "enemies_remaining_hp": best.enemies_remaining_hp,
                    "self_damage": best.self_damage,
                },
                "search": {
                    "nodes_visited": nodes_visited,
                    "truncated": truncated,
                    "max_nodes": self.max_nodes,
                    "max_time_seconds": self.max_time_seconds,
                },
            },
        )


def _is_better(candidate: SequenceScore, best: SequenceScore) -> bool:
    candidate_score = DecisionScore(
        candidate.hp_loss,
        candidate.damage,
        candidate.block,
        candidate.energy_used,
        candidate.enemies_remaining_hp,
        candidate.self_damage,
    )
    best_score = DecisionScore(
        best.hp_loss,
        best.damage,
        best.block,
        best.energy_used,
        best.enemies_remaining_hp,
        best.self_damage,
    )
    return candidate_score.sort_key() < best_score.sort_key()


def _remaining_after_play(
    remaining_cards: list[CardInstance],
    played_index: int,
    draw_pile: list[CardInstance],
    draw_count: int,
) -> list[CardInstance]:
    next_remaining = remaining_cards[:played_index] + remaining_cards[played_index + 1 :]
    already_available = {card.instance_id for card in next_remaining}
    for card in draw_pile[:draw_count]:
        if card.instance_id not in already_available:
            next_remaining.append(card)
            already_available.add(card.instance_id)
    return next_remaining
