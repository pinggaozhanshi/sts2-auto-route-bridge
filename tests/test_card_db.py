import json
from pathlib import Path

from sts2_auto_battle.card_library import CardLibrary
from sts2_auto_battle.route_collectors import route_state_from_bridge
from sts2_auto_battle.route_planner import AdaptiveRoutePlanner
from sts2_auto_battle.upgrade_rules import OVERRIDES, PRIORITY_SCORES, build_card_entry, classify_card

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CARDS_DB = PROJECT_ROOT / "data" / "cards_db.json"
EXAMPLE_DB = PROJECT_ROOT / "data" / "cards.example.json"


def _codex_card(**overrides):
    card = {
        "id": "TEST_CARD",
        "name": "Test Card",
        "color": "defect",
        "rarity": "Common",
        "type": "Skill",
        "cost": 1,
        "description": "Do a thing.",
        "upgrade_description": "Do a thing.",
        "vars": {},
        "upgrade": {},
    }
    card.update(overrides)
    return card


def test_classify_cost_reduction_is_s() -> None:
    priority, reasons = classify_card(_codex_card(id="ZAP", cost=1, upgrade={"cost": 0}))
    assert priority == "S"
    assert "费用" in reasons[0]


def test_classify_remove_ethereal_is_s() -> None:
    priority, _ = classify_card(_codex_card(id="ECHO_FORM", cost=3, upgrade={"remove_ethereal": 1}))
    assert priority == "S"


def test_classify_small_damage_bump_is_b() -> None:
    priority, _ = classify_card(
        _codex_card(type="Attack", damage=12, vars={"damage": 12}, upgrade={"damage": "+3"})
    )
    assert priority == "B"


def test_classify_unplayable_is_dash() -> None:
    priority, _ = classify_card(_codex_card(color="curse"))
    assert priority == "-"


def test_overrides_take_precedence() -> None:
    for card_id, (expected, _reason) in OVERRIDES.items():
        priority, _ = classify_card(_codex_card(id=card_id))
        assert priority == expected


def test_cards_db_artifact_is_complete() -> None:
    db = json.loads(CARDS_DB.read_text(encoding="utf-8"))
    assert db["_meta"]["schema_version"] == 1
    cards = db["cards"]
    assert len(cards) >= 550  # 577 at data_version 0.109.x; guard against truncation
    zap = cards["ZAP"]
    assert zap["upgrade_priority"] == "S"
    assert zap["cost_upgraded"] == 0
    assert cards["ECHO_FORM"]["upgrade_priority"] == "S"
    for entry in cards.values():
        assert entry["upgrade_priority"] in PRIORITY_SCORES
        assert entry["upgrade_score"] == PRIORITY_SCORES[entry["upgrade_priority"]]


def test_card_library_loads_generated_db() -> None:
    library = CardLibrary.from_json(CARDS_DB)
    assert len(library) >= 550
    assert library.get("ZAP").upgrade_score == PRIORITY_SCORES["S"]
    assert library.get("zap").card_id == "ZAP"          # case-insensitive id
    assert library.get("Zap").card_id == "ZAP"          # name lookup
    assert library.best_upgrade_score(["ZAP", "DEFEND_DEFECT"]) == PRIORITY_SCORES["S"]
    assert library.best_upgrade_score([]) == 0.0


def test_card_library_still_loads_example_json() -> None:
    library = CardLibrary.from_json(EXAMPLE_DB)
    strike = library.get("Strike_R")
    assert strike is not None
    assert strike.name == "Strike"
    assert strike.upgrade_score == 0.0


def _smith_state(unupgraded_card_ids: list[str]) -> dict:
    return {
        "act": 1, "ascension": 0, "floor": 1,
        "resources": {
            "hp": 70, "max_hp": 80, "gold": 40, "potion_count": 0,
            "deck_size": 5, "upgraded_cards": 4,
            "unupgraded_card_ids": unupgraded_card_ids,
        },
        "nodes": [
            {"col": 0, "row": 0, "type": "elite", "travelable": True, "children": [{"col": 0, "row": 1}]},
            {"col": 2, "row": 0, "type": "rest_site", "travelable": True, "children": [{"col": 2, "row": 1}]},
            {"col": 0, "row": 1, "type": "elite", "children": [{"col": 1, "row": 2}]},
            {"col": 2, "row": 1, "type": "monster", "children": [{"col": 1, "row": 2}]},
            {"col": 1, "row": 2, "type": "boss", "children": []},
        ],
    }


def test_smith_value_uses_real_upgrade_priority() -> None:
    library = CardLibrary.from_json(CARDS_DB)
    planner = AdaptiveRoutePlanner(card_library=library)
    s_tier = planner.plan(route_state_from_bridge(_smith_state(["ECHO_FORM"])))
    c_tier = planner.plan(route_state_from_bridge(_smith_state(["STRIKE_DEFECT"])))
    # An S-tier smith target must be worth strictly more than a C-tier one.
    assert s_tier.score > c_tier.score
    # And a deck holding an S-tier upgrade makes the rest-site route attractive
    # at high HP where the fallback heuristic would value smithing at 1/5.
    assert s_tier.next_coord.key == "2,0"


def test_planner_without_library_falls_back_to_count_heuristic() -> None:
    planner = AdaptiveRoutePlanner()
    plan = planner.plan(route_state_from_bridge(_smith_state(["ECHO_FORM"])))
    # No library: unupgraded_card_ids is ignored, count heuristic applies.
    assert plan.next_coord.key in {"0,0", "2,0"}
