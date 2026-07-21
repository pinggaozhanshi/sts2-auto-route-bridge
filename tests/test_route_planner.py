from sts2_route_planner.route_collectors import route_state_from_bridge
from sts2_route_planner.route_engine import AdaptiveRouteEngine, DryRunRouteExecutor
from sts2_route_planner.route_planner import AdaptiveRoutePlanner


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
