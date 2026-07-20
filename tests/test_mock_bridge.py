import json
import sys
import threading
from http.server import ThreadingHTTPServer

sys.path.insert(0, "src")

from sts2_auto_battle.collectors import BridgeStateCollector
from sts2_auto_battle.executors import BridgeActionExecutor
from sts2_auto_battle.heuristic_planner import HeuristicPlanner
from sts2_auto_battle.models import BattleAction, BattleDecision
from sts2_auto_battle.mock_bridge import MockBridgeState, make_handler


def test_mock_bridge_round_trip():
    bridge_state = MockBridgeState("data/mock_combat.json")
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(bridge_state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        collector = BridgeStateCollector(base_url, timeout_seconds=1)
        health = collector.health()
        state = collector.collect()
        decision = HeuristicPlanner().plan(state)
        BridgeActionExecutor(base_url, timeout_seconds=1).execute(decision)

        assert health["ok"] is True
        assert bridge_state.actions[0]["type"] == "play_card"
        assert bridge_state.actions[-1]["type"] == "end_turn"
        assert json.dumps(bridge_state.state)
    finally:
        server.shutdown()
        thread.join(timeout=2)


def test_bridge_executor_raises_on_rejected_action():
    bridge_state = MockBridgeState("data/mock_combat.json")
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(bridge_state))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        base_url = f"http://127.0.0.1:{server.server_port}"
        bad_decision = BattleDecision(
            goal="test",
            actions=[BattleAction(type="use_potion", potion_id=None)],
            raw={},
        )
        try:
            BridgeActionExecutor(base_url, timeout_seconds=1).execute(bad_decision)
        except RuntimeError as exc:
            assert "requires potion_id" in str(exc)
        else:
            raise AssertionError("Expected rejected action to raise")
    finally:
        server.shutdown()
        thread.join(timeout=2)
