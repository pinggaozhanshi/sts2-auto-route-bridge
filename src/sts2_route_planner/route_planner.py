from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from .route_collectors import state_fingerprint
from .route_models import MapCoord, RouteNode, RoutePlan, RouteState
from .upgrade_rules import PRIORITY_SCORES

if TYPE_CHECKING:
    from .card_library import CardLibrary


@dataclass(slots=True)
class RoutePolicy:
    max_paths: int = 10_000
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


@dataclass(slots=True, frozen=True)
class _NodeOutcome:
    loss: float
    gain: float
    gold_delta: float
    potions_spent: int = 0
    smith_used: bool = False


@dataclass(slots=True)
class _Cursor:
    path: list[MapCoord]
    node: RouteNode
    hp: float
    gold: float
    strength: float
    potions: int
    smiths_used: int
    loss: float
    gain: float
    rest_count: int
    unknown_count: int

class AdaptiveRoutePlanner:
    """Scores complete map paths from the latest run state.

    The game-mod C# planner mirrors this model. Resources consumed on a path are
    stateful: potion relief cannot be reused by later elites, and every campfire
    smith consumes one remaining upgrade target.
    """

    def __init__(self, policy: RoutePolicy | None = None, card_library: "CardLibrary | None" = None) -> None:
        self.policy = policy or RoutePolicy()
        self.card_library = card_library

    def _upgrade_scores(self, state: RouteState) -> list[float]:
        if self.card_library is None:
            return []
        return self.card_library.upgrade_scores_for(state.resources.unupgraded_card_ids)

    def plan(self, state: RouteState) -> RoutePlan:
        paths = self._enumerate_paths(state)
        if not paths:
            raise ValueError("No legal route from the current map position")
        scored = sorted((self._score_path(state, path) for path in paths), key=self._green_sort_key)
        best = scored[0]

        # The comparison route is useful only when it remains realistically
        # reachable. Preserve the requested rest-site/question-mark priority,
        # but never pick a lethal route while a survivable one exists.
        red_pool = [item for item in scored if item.survival_margin > 0] or scored
        max_rest = sorted(red_pool, key=lambda item: self._red_sort_key(state, item))[0]

        alternatives: list[dict] = []
        seen_starts = {best.path[0]}
        for item in scored[1:]:
            if item.path[0] in seen_starts:
                continue
            seen_starts.add(item.path[0])
            alternatives.append(self._alternative(item))
            if len(alternatives) == 3:
                break

        return RoutePlan(
            next_coord=best.path[0],
            path=best.path,
            score=round(best.score, 3),
            survival_margin=round(best.survival_margin, 3),
            expected_hp_loss=round(best.hp_loss, 3),
            rationale=self._rationale(state, best),
            alternatives=alternatives,
            state_fingerprint=state_fingerprint(state),
            max_rest_path=max_rest.path,
            max_rest_survival_margin=round(max_rest.survival_margin, 3),
        )

    @staticmethod
    def _path_key(item: _PathScore) -> tuple[str, ...]:
        return tuple(coord.key for coord in item.path)

    def _green_sort_key(self, item: _PathScore) -> tuple:
        return (
            not (item.survival_margin > 0),
            -item.score,
            -item.survival_margin,
            self._path_key(item),
        )

    def _red_sort_key(self, state: RouteState, item: _PathScore) -> tuple:
        node_types = [state.node(coord).node_type for coord in item.path]
        return (
            -node_types.count("rest_site"),
            -node_types.count("unknown"),
            -item.score,
            -item.survival_margin,
            self._path_key(item),
        )

    def _enumerate_paths(self, state: RouteState) -> list[list[MapCoord]]:
        starts = state.available_next
        memo: dict[str, int] = {}
        total = sum(self._count_paths(state, node, memo) for node in starts)
        if total <= self.policy.max_paths:
            return self._enumerate_all(state, starts)

        # Preserve candidates for both objectives when the full map is too
        # large to enumerate. A green-only beam can otherwise discard the
        # maximum-campfire route before the red comparison is calculated.
        green = self._beam_enumerate(state, starts, "green")
        red = self._beam_enumerate(state, starts, "rest")
        unique = {tuple(coord.key for coord in path): path for path in green + red}
        return list(unique.values())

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

    def _beam_enumerate(
        self,
        state: RouteState,
        starts: list[RouteNode],
        objective: Literal["green", "rest"],
    ) -> list[list[MapCoord]]:
        scores = self._upgrade_scores(state)
        frontier = [self._seed_cursor(state, node, scores) for node in starts]
        results: list[list[MapCoord]] = []
        while frontier:
            following: list[_Cursor] = []
            for cursor in frontier:
                children = [child for child in self._children(state, cursor.node) if child.coord not in cursor.path]
                if cursor.node.node_type == "boss" or not children:
                    results.append(cursor.path)
                    continue
                following.extend(self._advance(state, cursor, child, scores) for child in children)
            if objective == "green":
                following.sort(key=lambda cursor: (
                    -(cursor.gain - cursor.loss * self.policy.loss_weight),
                    tuple(coord.key for coord in cursor.path),
                ))
            else:
                following.sort(key=lambda cursor: (
                    -cursor.rest_count,
                    -cursor.unknown_count,
                    -(cursor.gain - cursor.loss * self.policy.loss_weight),
                    tuple(coord.key for coord in cursor.path),
                ))
            frontier = following[: self.policy.beam_width]
        return results

    def _seed_cursor(self, state: RouteState, node: RouteNode, scores: list[float]) -> _Cursor:
        hp = float(state.resources.hp)
        strength = max(0.55, self._deck_strength(state))
        outcome = self._node_outcome(state, node, hp, strength, float(state.resources.gold), state.resources.potion_count, 0, scores, 0, 1.0)
        return _Cursor(
            [node.coord], node, hp - outcome.loss, float(state.resources.gold) + outcome.gold_delta,
            strength + outcome.gain * 0.045, state.resources.potion_count - outcome.potions_spent,
            int(outcome.smith_used), outcome.loss, outcome.gain,
            int(node.node_type == "rest_site"), int(node.node_type == "unknown"),
        )

    def _advance(self, state: RouteState, cursor: _Cursor, node: RouteNode, scores: list[float]) -> _Cursor:
        outcome = self._node_outcome(
            state, node, cursor.hp, cursor.strength, cursor.gold, cursor.potions,
            cursor.smiths_used, scores, len(cursor.path), 1.0,
        )
        return _Cursor(
            cursor.path + [node.coord], node, cursor.hp - outcome.loss, cursor.gold + outcome.gold_delta,
            cursor.strength + outcome.gain * 0.045, cursor.potions - outcome.potions_spent,
            cursor.smiths_used + int(outcome.smith_used), cursor.loss + outcome.loss,
            cursor.gain + outcome.gain, cursor.rest_count + int(node.node_type == "rest_site"),
            cursor.unknown_count + int(node.node_type == "unknown"),
        )

    def _score_path(self, state: RouteState, path: list[MapCoord]) -> _PathScore:
        hp = float(state.resources.hp)
        gold = float(state.resources.gold)
        strength = max(0.55, self._deck_strength(state))
        potions = state.resources.potion_count
        scores = self._upgrade_scores(state)
        smiths_used = 0
        total = len(path)
        on_path = set(path)
        escapes: set[MapCoord] = set()
        expected_loss = 0.0
        power_gain = 0.0
        min_hp = hp
        for index, coord in enumerate(path):
            node = state.node(coord)
            horizon = (total - index) / total
            outcome = self._node_outcome(state, node, hp, strength, gold, potions, smiths_used, scores, index, horizon)
            expected_loss += outcome.loss
            hp -= outcome.loss
            power_gain += outcome.gain
            gold += outcome.gold_delta
            strength += outcome.gain * 0.045
            potions -= outcome.potions_spent
            smiths_used += int(outcome.smith_used)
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

    def _node_outcome(
        self,
        state: RouteState,
        node: RouteNode,
        hp: float,
        strength: float,
        gold: float,
        potions: int,
        smiths_used: int,
        upgrade_scores: list[float],
        depth: int,
        horizon: float,
    ) -> _NodeOutcome:
        risk = self._risk_scale(state, depth, strength)
        remaining_upgrades = max(0, state.resources.deck_size - state.resources.upgraded_cards)
        best_upgrade = upgrade_scores[smiths_used] if smiths_used < len(upgrade_scores) else 0.0
        fallback_upgrades = max(0, remaining_upgrades - max(len(upgrade_scores), smiths_used))
        return self._node_value(node, hp, state.resources.max_hp, gold, potions, risk, horizon, fallback_upgrades, best_upgrade)

    def _node_value(
        self,
        node: RouteNode,
        hp: float,
        max_hp: int,
        gold: float,
        potions: int,
        risk: float,
        horizon: float,
        fallback_upgrades: int,
        best_upgrade: float,
    ) -> _NodeOutcome:
        if node.node_type == "monster":
            return _NodeOutcome(5.5 * risk, 3.6 * horizon, 18.0)
        if node.node_type == "elite":
            spent = min(potions, 2)
            return _NodeOutcome(max(2.0, 15.0 * risk - spent * 2.0), self.policy.elite_reward * horizon, 30.0, spent)
        if node.node_type == "rest_site":
            missing = max(0.0, max_hp - hp)
            heal = min(missing, max_hp * self.policy.rest_heal_ratio)
            if hp / max(1, max_hp) < self.policy.rest_hp_threshold and heal > self.policy.min_useful_heal:
                return _NodeOutcome(-heal, 1.0, 0.0)
            if best_upgrade > 0.0:
                smith = self.policy.upgrade_reward * min(1.0, best_upgrade / PRIORITY_SCORES["S"]) * horizon
                return _NodeOutcome(0.0, max(0.5, smith), 0.0, smith_used=True)
            if fallback_upgrades > 0:
                smith = self.policy.upgrade_reward * min(1.0, fallback_upgrades / 5.0) * horizon
                return _NodeOutcome(0.0, max(0.5, smith), 0.0, smith_used=True)
            return _NodeOutcome(0.0, 0.5, 0.0)
        if node.node_type == "shop":
            spendable = gold >= 75
            return _NodeOutcome(0.0, min(12.0, gold / 22.0) * horizon if spendable else 0.5, -min(gold, 180.0) if spendable else 0.0)
        if node.node_type == "treasure":
            return _NodeOutcome(0.0, self.policy.relic_reward * horizon, 0.0)
        if node.node_type == "unknown":
            caution = 1.35 if hp / max(1, max_hp) < 0.40 else 1.0
            return _NodeOutcome(2.8 * risk * caution, 4.5 * horizon, 8.0)
        if node.node_type == "boss":
            return _NodeOutcome(22.0 * risk, 0.0, 0.0)
        return _NodeOutcome(0.0, 0.0, 0.0)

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
