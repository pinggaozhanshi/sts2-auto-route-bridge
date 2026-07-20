import sys

sys.path.insert(0, "src")

from sts2_auto_battle.card_library import CardLibrary
from sts2_auto_battle.combat_math import calculate_card_block, calculate_enemy_intent_damage
from sts2_auto_battle.collectors import MockStateCollector
from sts2_auto_battle.decision_scoring import score_decision
from sts2_auto_battle.models import BattleAction, BattleDecision, CardInstance, Combatant, PlayerState


def test_strength_and_vulnerable_modify_player_attack_damage():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.player.powers["strength"] = 2
    state.enemies[0].powers["vulnerable"] = 1
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = BattleDecision(
        goal="test",
        actions=[BattleAction(type="play_card", card_instance_id="hand_0", target_id="enemy_0")],
    )

    assert score_decision(decision, state, cards).damage == 12


def test_weak_rounds_attack_damage_down():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.player.powers["weak"] = 1
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = BattleDecision(
        goal="test",
        actions=[BattleAction(type="play_card", card_instance_id="hand_0", target_id="enemy_0")],
    )

    assert score_decision(decision, state, cards).damage == 4


def test_dexterity_and_frail_modify_card_block():
    player = PlayerState(
        combatant_id="player",
        name="Player",
        hp=50,
        max_hp=80,
        powers={"dexterity": 2, "frail": 1},
    )
    card = CardInstance(instance_id="hand_0", card_id="Defend_R", name="Defend", zone="hand")

    assert calculate_card_block(5, card, player) == 5


def test_enemy_strength_and_player_vulnerable_modify_incoming_damage():
    player = PlayerState(
        combatant_id="player",
        name="Player",
        hp=50,
        max_hp=80,
        powers={"vulnerable": 1},
    )
    enemy = Combatant(
        combatant_id="enemy_0",
        name="Enemy",
        hp=20,
        max_hp=20,
        intent_damage=10,
        powers={"strength": 2},
    )

    assert calculate_enemy_intent_damage(enemy, player) == 18


def test_final_intent_damage_is_not_modified_again():
    player = PlayerState(
        combatant_id="player",
        name="Player",
        hp=50,
        max_hp=80,
        powers={"vulnerable": 1},
    )
    enemy = Combatant(
        combatant_id="enemy_0",
        name="Enemy",
        hp=20,
        max_hp=20,
        intent_damage=18,
        powers={"strength": 2},
        raw={"intent_damage_is_final": True},
    )

    assert calculate_enemy_intent_damage(enemy, player) == 18


def test_enemy_block_reduces_effective_damage_for_kill_check():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.enemies[0].hp = 6
    state.enemies[0].block = 3
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = BattleDecision(
        goal="test",
        actions=[BattleAction(type="play_card", card_instance_id="hand_0", target_id="enemy_0")],
    )

    score = score_decision(decision, state, cards)
    assert score.damage == 3
    assert score.hp_loss == 12
