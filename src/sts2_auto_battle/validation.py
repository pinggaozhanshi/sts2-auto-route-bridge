from __future__ import annotations

from .models import BattleDecision, CombatState


def validate_decision(decision: BattleDecision, state: CombatState) -> None:
    hand_ids = {card.instance_id for card in state.hand + state.draw_pile}
    target_ids = {enemy.combatant_id for enemy in state.enemies if enemy.hp > 0}
    target_ids.add(state.player.combatant_id)
    potion_ids = set(state.player.potions)

    for action in decision.actions:
        if action.type == "play_card" and action.card_instance_id not in hand_ids:
            raise ValueError(f"Planner tried to play a card not in hand: {action.card_instance_id}")
        if action.type == "play_card" and action.target_id and action.target_id not in target_ids:
            raise ValueError(f"Planner selected an invalid target: {action.target_id}")
        if action.type == "use_potion" and action.potion_id not in potion_ids:
            raise ValueError(f"Planner tried to use a missing potion: {action.potion_id}")
