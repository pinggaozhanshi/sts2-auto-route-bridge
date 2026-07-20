import sys

sys.path.insert(0, "src")

from sts2_auto_battle.ai_client import parse_decision
from sts2_auto_battle.models import CardInstance, CombatState, Combatant, PlayerState


def test_parse_decision_accepts_legal_card_play():
    state = CombatState(
        turn=1,
        player=PlayerState(
            combatant_id="player",
            name="Ironclad",
            hp=80,
            max_hp=80,
            energy=3,
            max_energy=3,
        ),
        enemies=[Combatant(combatant_id="enemy_0", name="Jaw Worm", hp=40, max_hp=40)],
        hand=[
            CardInstance(
                instance_id="hand_0",
                card_id="Strike_R",
                name="Strike",
                zone="hand",
                cost_for_turn=1,
            )
        ],
    )

    decision = parse_decision(
        '{"goal":"minimize_hp_loss","reasoning_summary":"attack","actions":[{"type":"play_card","card_instance_id":"hand_0","target_id":"enemy_0"},{"type":"end_turn"}]}',
        state,
    )

    assert decision.actions[0].card_instance_id == "hand_0"


def test_parse_decision_rejects_missing_card():
    state = CombatState(
        turn=1,
        player=PlayerState(combatant_id="player", name="Ironclad", hp=80, max_hp=80),
        enemies=[],
        hand=[],
    )

    try:
        parse_decision(
            '{"goal":"minimize_hp_loss","actions":[{"type":"play_card","card_instance_id":"missing"}]}',
            state,
        )
    except ValueError as exc:
        assert "not in hand" in str(exc)
    else:
        raise AssertionError("Expected missing card to be rejected")
