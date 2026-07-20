from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any


class MockBridgeState:
    def __init__(self, state_path: str | Path) -> None:
        self.state_path = Path(state_path)
        self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
        self.actions: list[dict[str, Any]] = []

    def record_action(self, action: dict[str, Any]) -> dict[str, Any]:
        action_type = action.get("type")
        if action_type not in {"play_card", "use_potion", "end_turn", "wait"}:
            return {"ok": False, "message": f"unknown action type: {action_type}"}
        if action_type == "play_card" and not action.get("card_instance_id"):
            return {"ok": False, "message": "play_card requires card_instance_id"}
        if action_type == "use_potion" and not action.get("potion_id"):
            return {"ok": False, "message": "use_potion requires potion_id"}

        self.actions.append(action)
        if action_type == "play_card":
            self._remove_card_from_hand(action.get("card_instance_id"))
        return {"ok": True, "message": "queued", "action_count": len(self.actions)}

    def record_action_batch(self, actions: list[dict[str, Any]]) -> dict[str, Any]:
        for action in actions:
            result = self.record_action(action)
            if result.get("ok") is False:
                return result
        return {"ok": True, "message": "queued", "action_count": len(self.actions)}

    def select_map_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        requested = (int(payload.get("col", -1)), int(payload.get("row", -1)))
        matches = [node for node in self.state.get("nodes", []) if (node.get("col"), node.get("row")) == requested]
        if not matches or not matches[0].get("travelable", False):
            return {"ok": False, "message": "map node is not currently reachable"}
        self.actions.append({"type": "select_map_node", "col": requested[0], "row": requested[1]})
        return {"ok": True, "message": "selected", "action_count": len(self.actions)}

    def _remove_card_from_hand(self, card_instance_id: str | None) -> None:
        if not card_instance_id:
            return
        hand = self.state.get("hand", [])
        self.state["hand"] = [card for card in hand if card.get("instance_id") != card_instance_id]


def make_handler(state: MockBridgeState):
    class MockBridgeHandler(BaseHTTPRequestHandler):
        server_version = "STS2MockBridge/0.1"

        def do_GET(self) -> None:
            if self.path == "/health":
                self._write_json({"ok": True, "service": "sts2-mock-bridge", "version": "0.1.0"})
                return
            if self.path == "/state/combat":
                self._write_json(state.state)
                return
            if self.path == "/state/run":
                self._write_json(state.state)
                return
            if self.path == "/debug/actions":
                self._write_json({"actions": state.actions})
                return
            self.send_error(404, "Not Found")

        def do_POST(self) -> None:
            if self.path not in {"/actions/execute", "/actions/execute-batch", "/actions/select-map-node"}:
                self.send_error(404, "Not Found")
                return
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
            if self.path == "/actions/select-map-node":
                self._write_json(state.select_map_node(payload))
            elif self.path == "/actions/execute-batch":
                self._write_json(state.record_action_batch(payload.get("actions", [])))
            else:
                self._write_json(state.record_action(payload))

        def log_message(self, format: str, *args) -> None:
            return

        def _write_json(self, payload: dict[str, Any]) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    return MockBridgeHandler


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a local mock STS2 bridge")
    parser.add_argument("--state", default="data/mock_combat.json")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=17320)
    args = parser.parse_args()

    bridge_state = MockBridgeState(args.state)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(bridge_state))
    print(f"Mock bridge listening on http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
