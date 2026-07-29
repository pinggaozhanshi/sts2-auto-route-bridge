import pytest

from sts2_route_planner.card_library import CardLibrary
from sts2_route_planner.route_collectors import route_state_from_bridge
from sts2_route_planner.route_engine import AdaptiveRouteEngine, DryRunRouteExecutor
from sts2_route_planner.route_models import MapCoord, RouteNode
from sts2_route_planner.route_planner import AdaptiveRoutePlanner

from pathlib import Path


CARDS_DB = Path(__file__).resolve().parent.parent / "data" / "cards_db.json"


def _state(hp: int) -> dict:
    return {
        "act": 1, "ascension": 0, "floor": 1,
        "resources": {"hp": hp, "max_hp": 80, "gold": 120, "potion_count": 0},
        "nodes": [
            {"col": 0, "row": 0, "type": "elite", "travelable": True, "children": [{"col": 0, "row": 1}]},
            {"col": 2, "row": 0, "type": "rest_site", "travelable": True, "children": [{"col": 2, "row": 1}]},
            {"col": 0, "row": 1, "type": "elite", "children": [{"col": 1, "row": 2}]},
            {"col": 2, "row": 1, "type": "monster", "children": [{"col": 1, "row": 2}]},
            {"col": 1, "row": 2, "type": "boss", "children": []},
        ],
    }


def test_low_hp_route_uses_rest_site() -> None:
    plan = AdaptiveRoutePlanner().plan(route_state_from_bridge(_state(22)))
    assert plan.next_coord.key == "2,0"


def test_virtual_current_coord_falls_back_to_travelable() -> None:
    # Regression: the game reports a virtual act-entrance coord (row 0) that is
    # not a real map point; planning must fall back to the travelable starts.
    payload = _state(22)
    payload["current"] = {"col": 3, "row": 0}
    plan = AdaptiveRoutePlanner().plan(route_state_from_bridge(payload))
    assert plan.next_coord.key == "2,0"


def test_route_engine_replans_when_state_changes() -> None:
    states = [route_state_from_bridge(_state(70)), route_state_from_bridge(_state(22))]
    class Collector:
        def collect(self):
            return states.pop(0) if len(states) > 1 else states[0]
    executor = DryRunRouteExecutor()
    plan = AdaptiveRouteEngine(Collector(), AdaptiveRoutePlanner(), executor).run_once()
    assert plan.next_coord.key == "2,0"
    assert executor.last_plan is plan


def test_strong_deck_with_potions_can_take_elite_route() -> None:
    payload = _state(75)
    payload["resources"].update(
        potion_count=2,
        deck_score=1.5,
        relic_count=4,
        upgraded_cards=4,
    )
    plan = AdaptiveRoutePlanner().plan(route_state_from_bridge(payload))
    assert plan.next_coord.key == "0,0"


def test_each_rest_site_consumes_one_smith_target() -> None:
    payload = {
        "act": 1, "ascension": 0, "floor": 1,
        "resources": {
            "hp": 80, "max_hp": 80, "deck_size": 1, "upgraded_cards": 0,
            "unupgraded_card_ids": ["ECHO_FORM"],
        },
        "nodes": [
            {"col": 0, "row": 0, "type": "rest_site", "travelable": True, "children": [{"col": 0, "row": 1}]},
            {"col": 0, "row": 1, "type": "rest_site", "children": [{"col": 0, "row": 2}]},
            {"col": 0, "row": 2, "type": "rest_site", "children": [{"col": 0, "row": 3}]},
            {"col": 0, "row": 3, "type": "boss", "children": []},
        ],
    }
    planner = AdaptiveRoutePlanner(card_library=CardLibrary.from_json(CARDS_DB))
    state = route_state_from_bridge(payload)
    scored = planner._score_path(state, [MapCoord(0, row) for row in range(4)])
    # First rest site uses Echo Form's S-tier upgrade. The other two cannot
    # claim it again and only receive the no-action baseline value.
    assert scored.power_gain == pytest.approx(9.0)


def test_elite_potion_relief_is_consumed() -> None:
    planner = AdaptiveRoutePlanner()
    elite = RouteNode(MapCoord(0, 0), "elite")
    first = planner._node_value(elite, 80, 80, 0, 2, 1.0, 1.0, 0, 0.0)
    second = planner._node_value(elite, 80, 80, 0, 0, 1.0, 1.0, 0, 0.0)
    assert first.potions_spent == 2
    assert second.potions_spent == 0
    assert second.loss - first.loss == pytest.approx(4.0)


def test_max_rest_route_never_prefers_lethal_path_when_safe_path_exists() -> None:
    payload = {
        "act": 3, "ascension": 0, "floor": 1,
        "resources": {"hp": 30, "max_hp": 80},
        "nodes": [
            {"col": 0, "row": 0, "type": "elite", "travelable": True, "children": [{"col": 0, "row": 1}]},
            {"col": 0, "row": 1, "type": "rest_site", "children": [{"col": 0, "row": 2}]},
            {"col": 0, "row": 2, "type": "elite", "children": [{"col": 0, "row": 3}]},
            {"col": 0, "row": 3, "type": "rest_site", "children": [{"col": 0, "row": 4}]},
            {"col": 0, "row": 4, "type": "boss", "children": []},
            {"col": 1, "row": 0, "type": "rest_site", "travelable": True, "children": [{"col": 1, "row": 1}]},
            {"col": 1, "row": 1, "type": "treasure", "children": [{"col": 1, "row": 2}]},
            {"col": 1, "row": 2, "type": "boss", "children": []},
        ],
    }
    plan = AdaptiveRoutePlanner().plan(route_state_from_bridge(payload))
    assert plan.max_rest_path[0].key == "1,0"
    assert plan.max_rest_survival_margin > 0
