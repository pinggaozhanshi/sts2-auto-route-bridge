from __future__ import annotations

from .models import BattleAction, BattleDecision, CombatState


class HeuristicPlanner:
    """Tiny local fallback planner for smoke tests before the AI API is configured."""

    def plan(self, state: CombatState, card_library=None) -> BattleDecision:
        energy = state.player.energy
        actions: list[BattleAction] = []
        alive_enemies = [enemy for enemy in state.enemies if enemy.hp > 0]
        target_id = alive_enemies[0].combatant_id if alive_enemies else None

        incoming_damage = sum(enemy.intent_damage or 0 for enemy in state.enemies if enemy.hp > 0)
        current_block = state.player.block

        for card in state.hand:
            if not card.playable:
                continue
            cost = card.cost_for_turn if card.cost_for_turn is not None else 0
            if cost > energy:
                continue
            lower_name = card.name.lower()
            if incoming_damage > current_block and ("defend" in lower_name or "block" in lower_name):
                actions.append(BattleAction(type="play_card", card_instance_id=card.instance_id))
                current_block += 5
                energy -= cost
                continue

        for card in state.hand:
            if not card.playable or any(action.card_instance_id == card.instance_id for action in actions):
                continue
            cost = card.cost_for_turn if card.cost_for_turn is not None else 0
            if cost > energy:
                continue
            lower_name = card.name.lower()
            if target_id and ("strike" in lower_name or "attack" in lower_name):
                actions.append(
                    BattleAction(
                        type="play_card",
                        card_instance_id=card.instance_id,
                        target_id=target_id,
                    )
                )
                energy -= cost

        actions.append(BattleAction(type="end_turn"))
        return BattleDecision(
            goal="minimize_hp_loss",
            reasoning_summary="Local fallback chose affordable attacks, then ended turn.",
            actions=actions,
            raw={
                "goal": "minimize_hp_loss",
                "reasoning_summary": "Local fallback chose affordable attacks, then ended turn.",
                "actions": [
                    {
                        "type": action.type,
                        "card_instance_id": action.card_instance_id,
                        "target_id": action.target_id,
                        "potion_id": action.potion_id,
                    }
                    for action in actions
                ],
            },
        )
