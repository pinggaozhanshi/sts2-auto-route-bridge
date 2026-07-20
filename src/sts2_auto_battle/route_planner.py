from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .route_collectors import state_fingerprint
from .route_models import MapCoord, RouteNode, RoutePlan, RouteState
from .upgrade_rules import PRIORITY_SCORES

if TYPE_CHECKING:
    from .card_library import CardLibrary


@dataclass(slots=True)
class RoutePolicy:
    max_paths: int = 10000
    beam_width: int = 64
    death_buffer: float = 6.0
    loss_weight: float = 1.35
    flexibility_weight: float = 1.8
    max_flexibility_branches: float = 6.0
    elite_reward: float = 15.0
    upgrade_reward: float = 8.0
    relic_reward: float = 10.0
    rest_heal_ratio: float = 0.30
    rest_hp_threshold: float = 0.65
    min_useful_heal: float = 8.0
    low_hp_ratio: float = 0.25
    low_hp_penalty_weight: float = 2.5


@dataclass(slots=True)
class _PathScore:
    path: list[MapCoord]
    score: float
    hp_loss: float
    survival_margin: float
    power_gain: float
    flexibility: float


@dataclass(slots=True)
class _Cursor:
    """Running simulation state used by the beam-search fallback."""

    path: list[MapCoord]
    node: RouteNode
    hp: float
    gold: float
    strength: float
    loss: float
    gain: float


class AdaptiveRoutePlanner:
    """Enumerates legal paths and re-scores them from the latest run resources.

    The scoring model mirrors bridge_mod/.../InGameRoutePlanner.cs — keep the two
    implementations in sync. Model notes:

    - Survival is judged by the minimum HP over the whole path, not the final HP,
      so routes that would kill the player mid-way are correctly rejected even if
      a later rest site would heal back up.
    - Compounding gains (cards, relics, upgrades, elite rewards) are discounted by
      a time horizon: a gain on the first floor pays off for the rest of the act,
      the same gain right before the boss is worth almost nothing this act.
    - Rest sites choose greedily between healing and smithing based on current HP
      and the best remaining upgrade: with a CardLibrary attached and
      ``unupgraded_card_ids`` populated, smith value scales with the real
      upgrade priority (S/A/B/C from data/cards_db.json); otherwise it falls
      back to the unupgraded-count heuristic.
    - Flexibility counts distinct escape branches (children leaving the path),
      capped, instead of the old arbitrary depth-divided formula.
    - Path enumeration counts all paths via DP first; only when the total exceeds
      ``policy.max_paths`` does it fall back to a per-depth beam search, so normal
      maps always get a complete, deterministic enumeration.
    """

    def __init__(self, policy: RoutePolicy | None = None, card_library: "CardLibrary | None" = None) -> None:
        self.policy = policy or RoutePolicy()
        # Optional card database: when RunResources.unupgraded_card_ids is
        # populated, rest-site smithing is valued by the best real upgrade
        # available (upgrade_priority) instead of the raw unupgraded count.
        self.card_library = card_library

    def _best_upgrade_score(self, state: RouteState) -> float:
        if self.card_library is None:
            return 0.0
        return self.card_library.best_upgrade_score(state.resources.unupgraded_card_ids)

    def plan(self, state: RouteState) -> RoutePlan:
        paths = self._enumerate_paths(state)
        if not paths:
            raise ValueError("No legal route from the current map position")
        scored = sorted((self._score_path(state, path) for path in paths), key=self._sort_key, reverse=True)
        best = scored[0]
        next_coord = best.path[0]
        return RoutePlan(
            next_coord=next_coord,
            path=best.path,
            score=round(best.score, 3),
            survival_margin=round(best.survival_margin, 3),
            expected_hp_loss=round(best.hp_loss, 3),
            rationale=self._rationale(state, best),
            alternatives=[self._alternative(item) for item in scored[1:4]],
            state_fingerprint=state_fingerprint(state),
        )

    @staticmethod
    def _sort_key(item: _PathScore) -> tuple:
        # Feasible routes first, then score, then margin; the path key keeps the
        # ordering fully deterministic across runs and across the C#/Python ports.
        return (
            item.survival_margin > 0,
            item.score,
            item.survival_margin,
            tuple(coord.key for coord in item.path),
        )

    def _enumerate_paths(self, state: RouteState) -> list[list[MapCoord]]:
        starts = state.available_next
        memo: dict[str, int] = {}
        total = sum(self._count_paths(state, node, memo) for node in starts)
        if total <= self.policy.max_paths:
            return self._enumerate_all(state, starts)
        return self._beam_enumerate(state, starts)

    def _count_paths(self, state: RouteState, node: RouteNode, memo: dict[str, int]) -> int:
        if node.coord.key in memo:
            return memo[node.coord.key]
        children = self._children(state, node)
        count = 1 if node.node_type == "boss" or not children else sum(
            self._count_paths(state, child, memo) for child in children
        )
        memo[node.coord.key] = count
        return count

    @staticmethod
    def _children(state: RouteState, node: RouteNode) -> list[RouteNode]:
        return [child for coord in node.children if (child := state.nodes.get(coord.key)) is not None]

    def _enumerate_all(self, state: RouteState, starts: list[RouteNode]) -> list[list[MapCoord]]:
        paths: list[list[MapCoord]] = []
        stack = [([node.coord], node) for node in starts]
        while stack:
            path, node = stack.pop()
            children = [child for child in self._children(state, node) if child.coord not in path]
            if node.node_type == "boss" or not children:
                paths.append(path)
                continue
            stack.extend((path + [child.coord], child) for child in children)
        return paths

    def _beam_enumerate(self, state: RouteState, starts: list[RouteNode]) -> list[list[MapCoord]]:
        """Safety valve for pathological maps: keeps only the best ``beam_width``
        prefixes per depth, ordered by the running (undiscounted) score. Final
        scoring still recomputes every candidate exactly in ``_score_path``."""
        frontier = [self._seed_cursor(state, node) for node in starts]
        results: list[list[MapCoord]] = []
        while frontier:
            following: list[_Cursor] = []
            for cursor in frontier:
                children = [child for child in self._children(state, cursor.node) if child.coord not in cursor.path]
                if cursor.node.node_type == "boss" or not children:
                    results.append(cursor.path)
                    continue
                following.extend(self._advance(state, cursor, child) for child in children)
            following.sort(key=lambda cursor: cursor.gain - cursor.loss * self.policy.loss_weight, reverse=True)
            frontier = following[: self.policy.beam_width]
        return results

    def _seed_cursor(self, state: RouteState, node: RouteNode) -> _Cursor:
        hp = float(state.resources.hp)
        strength = max(0.55, self._deck_strength(state))
        loss, gain, gold_delta = self._node_value(state, node, hp, strength, float(state.resources.gold), 0, 1.0)
        return _Cursor([node.coord], node, hp - loss, float(state.resources.gold) + gold_delta, strength + gain * 0.045, loss, gain)

    def _advance(self, state: RouteState, cursor: _Cursor, node: RouteNode) -> _Cursor:
        index = len(cursor.path)
        loss, gain, gold_delta = self._node_value(state, node, cursor.hp, cursor.strength, cursor.gold, index, 1.0)
        return _Cursor(
            cursor.path + [node.coord],
            node,
            cursor.hp - loss,
            cursor.gold + gold_delta,
            cursor.strength + gain * 0.045,
            cursor.loss + loss,
            cursor.gain + gain,
        )

    def _score_path(self, state: RouteState, path: list[MapCoord]) -> _PathScore:
        hp = float(state.resources.hp)
        gold = float(state.resources.gold)
        strength = max(0.55, self._deck_strength(state))
        unupgraded = max(0, state.resources.deck_size - state.resources.upgraded_cards)
        best_upgrade = self._best_upgrade_score(state)
        total = len(path)
        on_path = set(path)
        escapes: set[MapCoord] = set()
        expected_loss = 0.0
        power_gain = 0.0
        min_hp = hp
        for index, coord in enumerate(path):
            node = state.node(coord)
            # Compounding gains are worth more the more act remains after them.
            horizon = (total - index) / total
            loss, gain, gold_delta = self._node_value(
                state, node, hp, strength, gold, index, horizon, unupgraded, best_upgrade,
            )
            expected_loss += loss
            hp -= loss
            power_gain += gain
            gold += gold_delta
            strength += gain * 0.045
            min_hp = min(min_hp, hp)
            escapes.update(child for child in node.children if child not in on_path)
        margin = min_hp - self.policy.death_buffer
        survival_penalty = max(0.0, -margin) * 1000.0
        low_hp_penalty = max(0.0, state.resources.max_hp * self.policy.low_hp_ratio - min_hp) * self.policy.low_hp_penalty_weight
        flexibility = min(len(escapes), self.policy.max_flexibility_branches)
        score = power_gain + flexibility * self.policy.flexibility_weight - expected_loss * self.policy.loss_weight - low_hp_penalty - survival_penalty
        return _PathScore(path, score, expected_loss, margin, power_gain, flexibility)

    def _deck_strength(self, state: RouteState) -> float:
        resources = state.resources
        return (
            1.0 + resources.deck_score + resources.relic_count * 0.12
            + resources.upgraded_cards * 0.06 + resources.potion_count * 0.10
            - max(0, resources.deck_size - 15) * 0.018
        )

    @staticmethod
    def _risk_scale(state: RouteState, depth: int, strength: float) -> float:
        act_scale = 1.0 + (state.act - 1) * 0.32 + state.ascension * 0.018
        late_scale = 1.0 + min(depth, 12) * 0.025
        return act_scale * late_scale / max(0.55, strength)

    def _node_value(
        self, state: RouteState, node: RouteNode, hp: float, strength: float,
        gold: float, depth: int, horizon: float, unupgraded: int = 0,
        best_upgrade: float = 0.0,
    ) -> tuple[float, float, float]:
        risk_scale = self._risk_scale(state, depth, strength)
        if node.node_type == "monster":
            return 5.5 * risk_scale, 3.6 * horizon, 18.0
        if node.node_type == "elite":
            potion_relief = min(state.resources.potion_count, 2) * 2.0
            return max(2.0, 15.0 * risk_scale - potion_relief), self.policy.elite_reward * horizon, 30.0
        if node.node_type == "rest_site":
            missing = max(0.0, state.resources.max_hp - hp)
            heal = min(missing, state.resources.max_hp * self.policy.rest_heal_ratio)
            if hp / max(1, state.resources.max_hp) < self.policy.rest_hp_threshold and heal > self.policy.min_useful_heal:
                return -heal, 1.0, 0.0
            if best_upgrade > 0.0:
                # Card database available: value smithing by the best real
                # upgrade in the deck (S-tier = full upgrade_reward).
                smith = self.policy.upgrade_reward * min(1.0, best_upgrade / PRIORITY_SCORES["S"]) * horizon
            else:
                smith = self.policy.upgrade_reward * min(1.0, unupgraded / 5.0) * horizon
            return 0.0, max(0.5, smith), 0.0
        if node.node_type == "shop":
            spendable = gold >= 75
            return 0.0, min(12.0, gold / 22.0) * horizon if spendable else 0.5, -min(gold, 180.0) if spendable else 0.0
        if node.node_type == "treasure":
            return 0.0, self.policy.relic_reward * horizon, 0.0
        if node.node_type == "unknown":
            # Expected value includes possible combat and event HP costs; lower HP makes uncertainty less attractive.
            caution = 1.35 if hp / max(1, state.resources.max_hp) < 0.40 else 1.0
            return 2.8 * risk_scale * caution, 4.5 * horizon, 8.0
        if node.node_type == "boss":
            return 22.0 * risk_scale, 25.0 * horizon, 0.0
        return 0.0, 0.0, 0.0

    @staticmethod
    def _alternative(item: _PathScore) -> dict:
        return {
            "next": {"col": item.path[0].col, "row": item.path[0].row},
            "score": round(item.score, 3),
            "survival_margin": round(item.survival_margin, 3),
        }

    @staticmethod
    def _rationale(state: RouteState, item: _PathScore) -> str:
        types = [state.node(coord).node_type for coord in item.path]
        return (
            f"adaptive route: expected_hp_loss={item.hp_loss:.1f}, "
            f"survival_margin={item.survival_margin:.1f}, elites={types.count('elite')}, "
            f"rests={types.count('rest_site')}, shops={types.count('shop')}, flexibility={item.flexibility:.1f}"
        )
