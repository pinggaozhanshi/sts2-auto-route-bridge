from __future__ import annotations

import json
import time
from typing import Protocol

from .http_client import JsonHttpClient
from .models import BattleAction, BattleDecision


class ActionExecutor(Protocol):
    def execute(self, decision: BattleDecision) -> None:
        """Execute a validated battle decision."""


class BridgeActionExecutor:
    """Sends actions to the same in-game bridge used for state collection."""

    def __init__(self, base_url: str, timeout_seconds: float = 0.5, batch_actions: bool = True) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.batch_actions = batch_actions
        self._client = JsonHttpClient(self.base_url, timeout_seconds)

    def execute(self, decision: BattleDecision) -> None:
        if self.batch_actions:
            result = self._post_json("/actions/execute-batch", {"actions": [_action_payload(action) for action in decision.actions]})
            if result.get("ok") is False:
                raise RuntimeError(f"Bridge rejected action batch: {result.get('message', result)}")
            return

        for action in decision.actions:
            result = self._post_json("/actions/execute", _action_payload(action))
            if result.get("ok") is False:
                raise RuntimeError(f"Bridge rejected action {action.type}: {result.get('message', result)}")
            time.sleep(0.05)

    def _post_json(self, path: str, payload: dict) -> dict:
        return self._client.post_json(path, payload)


class DryRunExecutor:
    def execute(self, decision: BattleDecision) -> None:
        print(json.dumps(decision.raw, ensure_ascii=False, indent=2))


class ScreenActionExecutor:
    """Mouse/keyboard fallback to be implemented after UI regions are calibrated."""

    def execute(self, decision: BattleDecision) -> None:
        raise NotImplementedError("Screen action execution needs calibrated hand/target coordinates.")


def _action_payload(action: BattleAction) -> dict:
    return {
        "type": action.type,
        "card_instance_id": action.card_instance_id,
        "target_id": action.target_id,
        "potion_id": action.potion_id,
    }
