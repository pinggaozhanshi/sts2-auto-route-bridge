import sys

sys.path.insert(0, "src")

from sts2_auto_battle.card_library import CardLibrary
from sts2_auto_battle.collectors import MockStateCollector
from sts2_auto_battle.hybrid_planner import HybridPlanner
from sts2_auto_battle.models import BattleAction, BattleDecision
from sts2_auto_battle.simulator_planner import SimulatorPlanner


class MissingKeyAi:
    api_key = ""

    def plan(self, state, card_library=None):
        raise AssertionError("AI should not be called without an API key")


class FastBetterAi:
    api_key = "test"

    def plan(self, state, card_library=None):
        return BattleDecision(
            goal="minimize_hp_loss",
            reasoning_summary="lethal",
            actions=[
                BattleAction(type="play_card", card_instance_id="hand_0", target_id="enemy_0"),
                BattleAction(type="end_turn"),
            ],
            raw={"goal": "minimize_hp_loss", "actions": []},
        )


class ConservativeSimulator:
    def plan(self, state, card_library=None):
        return BattleDecision(
            goal="minimize_hp_loss",
            reasoning_summary="too cautious",
            actions=[BattleAction(type="end_turn")],
            raw={"goal": "minimize_hp_loss", "actions": []},
        )


def test_hybrid_uses_simulator_without_api_key():
    state = MockStateCollector("data/mock_combat.json").collect()
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = HybridPlanner(SimulatorPlanner(), MissingKeyAi(), ai_budget_seconds=0.01).plan(state, cards)

    assert decision.raw["planner_source"] == "simulator"
    assert any(action.card_instance_id == "hand_1" for action in decision.actions)


def test_hybrid_can_choose_fast_better_ai_decision():
    state = MockStateCollector("data/mock_combat.json").collect()
    cards = CardLibrary.from_json("data/cards.example.json")

    decision = HybridPlanner(ConservativeSimulator(), FastBetterAi(), ai_budget_seconds=0.1).plan(state, cards)

    assert decision.raw["planner_source"] == "ai"
    assert [action.card_instance_id for action in decision.actions if action.card_instance_id] == ["hand_0"]
