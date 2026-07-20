from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError

from .ai_client import AIPlanner
from .card_library import CardLibrary
from .decision_scoring import choose_better, score_decision
from .models import BattleDecision, CombatState
from .simulator_planner import SimulatorPlanner
from .validation import validate_decision


class HybridPlanner:
    """Low-latency planner: simulator is authoritative fallback, AI is opportunistic."""

    def __init__(self, simulator: SimulatorPlanner, ai: AIPlanner, ai_budget_seconds: float = 0.8) -> None:
        self.simulator = simulator
        self.ai = ai
        self.ai_budget_seconds = ai_budget_seconds

    def plan(self, state: CombatState, card_library: CardLibrary | None = None) -> BattleDecision:
        simulator_decision = self.simulator.plan(state, card_library)
        validate_decision(simulator_decision, state)
        best = (simulator_decision, score_decision(simulator_decision, state, card_library))

        if not self.ai.api_key or self.ai_budget_seconds <= 0:
            return _with_source(best[0], "simulator", "AI skipped: missing API key or zero budget.")

        executor = ThreadPoolExecutor(max_workers=1)
        future = executor.submit(self.ai.plan, state, card_library)
        try:
            ai_decision = future.result(timeout=self.ai_budget_seconds)
        except TimeoutError:
            future.cancel()
            executor.shutdown(wait=False, cancel_futures=True)
            return _with_source(best[0], "simulator", f"AI timed out after {self.ai_budget_seconds:.3f}s.")
        except Exception as exc:
            executor.shutdown(wait=False, cancel_futures=True)
            return _with_source(best[0], "simulator", f"AI failed: {exc}")
        finally:
            if future.done():
                executor.shutdown(wait=False, cancel_futures=True)

        validate_decision(ai_decision, state)
        ai_score = score_decision(ai_decision, state, card_library)
        chosen, chosen_score = choose_better(best, (ai_decision, ai_score))
        source = "ai" if chosen is ai_decision else "simulator"
        return _with_source(
            chosen,
            source,
            (
                f"simulator_score={best[1].sort_key()}, "
                f"ai_score={ai_score.sort_key()}, chosen_score={chosen_score.sort_key()}"
            ),
        )


def _with_source(decision: BattleDecision, source: str, note: str) -> BattleDecision:
    decision.raw["planner_source"] = source
    decision.raw["planner_note"] = note
    decision.reasoning_summary = f"{decision.reasoning_summary} [{source}: {note}]"
    return decision
