from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import asdict
from typing import Any

from .card_library import CardLibrary
from .models import BattleAction, BattleDecision, CombatState
from .validation import validate_decision


SYSTEM_PROMPT = """You are an expert Slay the Spire 2 combat planner.
Choose legal actions that minimize player HP loss for this combat, not just this turn.
Return only valid JSON with keys: goal, reasoning_summary, actions.
Each action is one of:
- {"type":"play_card","card_instance_id":"...","target_id":"..."}
- {"type":"use_potion","potion_id":"...","target_id":"..."}
- {"type":"end_turn"}
Never include markdown."""


class AIPlanner:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_seconds = timeout_seconds

    def plan(self, state: CombatState, card_library: CardLibrary | None = None) -> BattleDecision:
        prompt_payload = build_prompt_payload(state, card_library)
        response_text = self._chat_completion(prompt_payload)
        return parse_decision(response_text, state)

    def _chat_completion(self, prompt_payload: dict[str, Any]) -> str:
        if not self.api_key:
            raise RuntimeError("AI API key is missing. Set the configured api_key_env environment variable.")
        body = {
            "model": self.model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(prompt_payload, ensure_ascii=False)},
            ],
        }
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"AI API request failed: {exc.code} {detail}") from exc
        return data["choices"][0]["message"]["content"]


def build_prompt_payload(state: CombatState, card_library: CardLibrary | None) -> dict[str, Any]:
    relevant_card_ids = [card.card_id for card in state.hand + state.draw_pile + state.discard_pile + state.deck]
    return {
        "objective": "minimize_total_player_hp_loss_in_this_combat",
        "state": asdict(state),
        "known_cards": card_library.as_prompt_context(relevant_card_ids) if card_library else [],
        "constraints": [
            "Only play cards from hand.",
            "Do not target dead or missing enemies.",
            "End with end_turn unless lethal is already achieved.",
        ],
    }


def parse_decision(text: str, state: CombatState) -> BattleDecision:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"AI returned non-JSON decision: {text[:500]}") from exc

    actions = [_action_from_payload(action) for action in payload.get("actions", [])]
    decision = BattleDecision(
        goal=str(payload.get("goal", "minimize_hp_loss")),
        reasoning_summary=str(payload.get("reasoning_summary", "")),
        actions=actions,
        raw=payload,
    )
    validate_decision(decision, state)
    return decision


def _action_from_payload(payload: dict[str, Any]) -> BattleAction:
    return BattleAction(
        type=payload.get("type", "wait"),
        card_instance_id=payload.get("card_instance_id"),
        target_id=payload.get("target_id"),
        potion_id=payload.get("potion_id"),
        note=payload.get("note"),
    )
