import sys

sys.path.insert(0, "src")

from sts2_auto_battle.card_library import CardLibrary
from sts2_auto_battle.collectors import MockStateCollector
from sts2_auto_battle.models import CardInstance, CombatState, Combatant, PlayerState
from sts2_auto_battle.simulator_planner import SimulatorPlanner


def test_simulator_prefers_block_when_it_reduces_hp_loss():
    state = MockStateCollector("data/mock_combat.json").collect()
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 7
    assert any(action.card_instance_id == "hand_1" for action in decision.actions)


def test_simulator_treats_lethal_as_zero_hp_loss():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.enemies[0].hp = 6
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 0
    assert any(action.card_instance_id == "hand_0" for action in decision.actions)


def test_simulator_targets_attacking_enemy_when_lethal_prevents_damage():
    state = CombatState(
        turn=1,
        player=PlayerState(
            combatant_id="player",
            name="Ironclad",
            hp=70,
            max_hp=80,
            energy=1,
            max_energy=3,
        ),
        enemies=[
            Combatant(
                combatant_id="enemy_attacker",
                name="Attacker",
                hp=6,
                max_hp=20,
                intent="attack",
                intent_damage=20,
            ),
            Combatant(
                combatant_id="enemy_idle",
                name="Idle",
                hp=30,
                max_hp=30,
                intent="buff",
                intent_damage=0,
            ),
        ],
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
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 0
    assert decision.actions[0].target_id == "enemy_attacker"


def test_simulator_returns_best_so_far_when_search_budget_is_exhausted():
    state = MockStateCollector("data/mock_combat.json").collect()
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner(max_nodes=1, max_time_seconds=1).plan(state, cards)

    assert decision.raw["search"]["truncated"] is True
    assert decision.actions[-1].type == "end_turn"


def test_simulator_can_apply_vulnerable_before_attack():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.player.energy = 3
    state.enemies[0].hp = 16
    state.enemies[0].intent_damage = 10
    state.hand = [
        CardInstance(
            instance_id="hand_0",
            card_id="Strike_R",
            name="Strike",
            zone="hand",
            cost_for_turn=1,
        ),
        CardInstance(
            instance_id="hand_1",
            card_id="Bash_R",
            name="Bash",
            zone="hand",
            cost_for_turn=2,
        ),
    ]
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 0
    assert [action.card_instance_id for action in decision.actions if action.card_instance_id] == ["hand_1", "hand_0"]


def test_simulator_can_gain_strength_before_attack():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.player.energy = 2
    state.enemies[0].hp = 8
    state.enemies[0].intent_damage = 10
    state.hand = [
        CardInstance(
            instance_id="hand_0",
            card_id="Strike_R",
            name="Strike",
            zone="hand",
            cost_for_turn=1,
        ),
        CardInstance(
            instance_id="hand_1",
            card_id="Inflame_R",
            name="Inflame",
            zone="hand",
            cost_for_turn=1,
        ),
    ]
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 0
    assert [action.card_instance_id for action in decision.actions if action.card_instance_id] == ["hand_1", "hand_0"]


def test_simulator_uses_aoe_when_it_prevents_multiple_attacks():
    state = CombatState(
        turn=1,
        player=PlayerState(
            combatant_id="player",
            name="Ironclad",
            hp=70,
            max_hp=80,
            energy=1,
            max_energy=3,
        ),
        enemies=[
            Combatant("enemy_0", "Louse A", hp=8, max_hp=8, intent="attack", intent_damage=6),
            Combatant("enemy_1", "Louse B", hp=8, max_hp=8, intent="attack", intent_damage=6),
        ],
        hand=[
            CardInstance(
                instance_id="hand_0",
                card_id="Cleave_R",
                name="Cleave",
                zone="hand",
                cost_for_turn=1,
            )
        ],
    )
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 0
    assert decision.actions[0].target_id == "all_enemies"


def test_simulator_avoids_self_damage_when_it_does_not_reduce_hp_loss():
    state = MockStateCollector("data/mock_combat.json").collect()
    state.player.energy = 1
    state.enemies[0].intent_damage = 0
    state.hand = [
        CardInstance(
            instance_id="hand_0",
            card_id="Hemokinesis_R",
            name="Hemokinesis",
            zone="hand",
            cost_for_turn=1,
        )
    ]
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert [action.type for action in decision.actions] == ["end_turn"]


def test_simulator_can_use_draw_and_energy_when_it_reduces_hp_loss():
    state = CombatState(
        turn=1,
        player=PlayerState(
            combatant_id="player",
            name="Ironclad",
            hp=70,
            max_hp=80,
            energy=0,
            max_energy=3,
        ),
        enemies=[
            Combatant(
                combatant_id="enemy_0",
                name="Attacker",
                hp=6,
                max_hp=8,
                intent="attack",
                intent_damage=8,
            )
        ],
        hand=[
            CardInstance(
                instance_id="hand_0",
                card_id="Offering_R",
                name="Offering",
                zone="hand",
                cost_for_turn=0,
            )
        ],
        draw_pile=[
            CardInstance(
                instance_id="draw_0",
                card_id="Strike_R",
                name="Strike",
                zone="draw_pile",
                cost_for_turn=1,
            )
        ],
    )
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = SimulatorPlanner().plan(state, cards)

    assert decision.raw["score"]["hp_loss"] == 6
    assert [action.card_instance_id for action in decision.actions if action.card_instance_id] == ["hand_0", "draw_0"]
