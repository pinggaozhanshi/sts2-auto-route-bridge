from __future__ import annotations

import time

from .ai_client import AIPlanner
from .card_library import CardLibrary
from .collectors import StateCollector
from .executors import ActionExecutor
from .validation import validate_decision


class AutoBattleEngine:
    def __init__(
        self,
        collector: StateCollector,
        planner: AIPlanner,
        executor: ActionExecutor,
        card_library: CardLibrary | None = None,
        max_actions_per_turn: int = 20,
        loop_sleep_seconds: float = 0.2,
    ) -> None:
        self.collector = collector
        self.planner = planner
        self.executor = executor
        self.card_library = card_library
        self.max_actions_per_turn = max_actions_per_turn
        self.loop_sleep_seconds = loop_sleep_seconds

    def run_once(self) -> None:
        state = self.collector.collect()
        if state.is_combat_over:
            return
        decision = self.planner.plan(state, self.card_library)
        if len(decision.actions) > self.max_actions_per_turn:
            raise ValueError(f"AI returned too many actions: {len(decision.actions)}")
        validate_decision(decision, state)
        self.executor.execute(decision)

    def run_loop(self, max_iterations: int | None = None) -> None:
        iterations = 0
        while max_iterations is None or iterations < max_iterations:
            state = self.collector.collect()
            if state.is_combat_over:
                return
            decision = self.planner.plan(state, self.card_library)
            if len(decision.actions) > self.max_actions_per_turn:
                raise ValueError(f"AI returned too many actions: {len(decision.actions)}")
            validate_decision(decision, state)
            self.executor.execute(decision)
            iterations += 1
            time.sleep(self.loop_sleep_seconds)
