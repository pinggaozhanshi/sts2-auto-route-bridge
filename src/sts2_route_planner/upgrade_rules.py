"""Card upgrade ("smith") priority rules for Slay the Spire 2.

Pure, data-driven classifier: given one card payload from the Spire Codex API
(decompiled sts2.dll data, canonical ``upgrade`` var deltas), decide how
valuable its campfire upgrade is. The output feeds ``data/cards_db.json``,
which ``CardLibrary`` loads at runtime and ``AdaptiveRoutePlanner`` uses to
score rest-site smithing.

Priority model: rules_v1 (relative upgrade magnitude) + manual OVERRIDES.
The override table is the designated hook for community knowledge (tier
lists, 敲位图): when a community source disagrees with the rules, add an
entry there instead of editing the rules.
"""
from __future__ import annotations

import re
from typing import Any

# Score consumed by the route planner: rest-site smith value scales with the
# best available upgrade in the deck (see route_planner._node_value).
PRIORITY_SCORES: dict[str, float] = {
    "S": 8.0,
    "A": 5.0,
    "B": 2.0,
    "C": 0.5,
    "?": 1.0,
    "-": 0.0,
    "": 0.0,
}

NON_PLAYABLE_COLORS = {"curse", "status", "token", "quest", "event"}

DEBUFF_KEYS = {"vulnerable": "易伤", "weak": "虚弱", "poison": "中毒", "doom": "死灵"}
SCALING_KEYS = {"strength": "力量", "dexterity": "敏捷", "focus": "集中"}

# Manual overrides, applied before the automatic rules. This is where
# community consensus (tier lists / 敲位图) gets merged in. Value:
# (priority, reason).
OVERRIDES: dict[str, tuple[str, str]] = {
    "WRAITH_FORM": ("S", "无形 2→3 层,生存质变(社区共识最强敲位之一)"),
    "BASH": ("A", "易伤 2→3 回合,初始卡里收益最高的敲位之一"),
    "CHARGE": ("A", "产物变为升级版随从牌"),
    "HIDDEN_GEM": ("A", "赋予 Replay 关键词"),
}

_TAG_RE = re.compile(r"\[/?[a-z_]+[^\]]*\]")


def clean_text(text: str | None) -> str:
    return _TAG_RE.sub("", text or "").strip()


def _parse_delta(value: Any) -> int | None:
    """'+2' -> 2 ; '-1' -> -1 ; absolute ints (e.g. cost overrides) -> None."""
    if isinstance(value, str) and value.startswith(("+", "-")):
        return int(value)
    return None


def _base_amount(card: dict[str, Any], key: str) -> float | None:
    for var_key, var_value in (card.get("vars") or {}).items():
        if var_key.lower() == key and isinstance(var_value, (int, float)):
            return var_value
    for power in card.get("powers_applied") or []:
        if (power.get("power_key") or "").lower() == key:
            return power.get("amount")
    return None


def classify_card(card: dict[str, Any]) -> tuple[str, list[str]]:
    """Classify one Spire Codex card payload -> (priority, reasons)."""
    if card.get("color") in NON_PLAYABLE_COLORS:
        return "-", ["不可敲(诅咒/状态/代币/任务/事件)"]
    override = OVERRIDES.get(card.get("id", ""))
    if override:
        return override[0], [override[1]]

    upgrade = card.get("upgrade") or {}
    if not upgrade:
        return "-", ["无升级数据"]

    base_desc = clean_text(card.get("description"))
    up_desc = clean_text(card.get("upgrade_description"))
    reasons: list[str] = []
    level: int | None = None  # 3=S 2=A 1=B 0=C

    def bump(lv: int, reason: str) -> None:
        nonlocal level
        reasons.append(reason)
        if level is None or lv > level:
            level = lv

    # --- S: upgrade changes what the card *is* ---
    if "cost" in upgrade:
        old, new = card.get("cost"), upgrade["cost"]
        if isinstance(old, int) and old > 0 and isinstance(new, int) and new < old:
            bump(3, f"费用 {old}→{new}")
    if upgrade.get("remove_exhaust"):
        bump(3, "移除消耗(Exhaust)")
    if upgrade.get("remove_ethereal"):
        bump(3, "移除虚无(Ethereal)")
    if upgrade.get("add_innate"):
        bump(3, "获得固有(Innate)")
    if upgrade.get("add_retain"):
        bump(3, "获得保留(Retain)")
    if "Ethereal" in base_desc and up_desc and "Ethereal" not in up_desc:
        bump(3, "移除虚无(Ethereal)")
    if "X+1" in up_desc:
        bump(3, "X 效果 +1")
    if "ALL" in up_desc and "ALL" not in base_desc and "Upgrade" in up_desc:
        bump(3, "升级对象变为全部")
    if "energy" in upgrade:
        delta = _parse_delta(upgrade["energy"])
        if delta and delta > 0:
            bump(3, f"能量 +{delta}")

    # --- A: large, build-relevant improvement ---
    if "cards" in upgrade:
        delta = _parse_delta(upgrade["cards"])
        if delta and delta > 0:
            what = "抽牌" if "Draw" in base_desc else "产出牌"
            bump(2, f"{what} +{delta}")
    if "repeat" in upgrade:
        delta = _parse_delta(upgrade["repeat"])
        if delta and delta > 0:
            bump(2, f"重复次数 +{delta}")
    if "damage" in upgrade:
        delta = _parse_delta(upgrade["damage"])
        base = card.get("damage") or _base_amount(card, "damage")
        if delta and base:
            rel = delta / base
            bump(2 if rel >= 0.40 else 1 if rel >= 0.15 else 0,
                 f"伤害 +{delta}({base}→{base + delta},+{rel:.0%})")
        elif delta:
            bump(1, f"伤害 +{delta}")
    if "block" in upgrade:
        delta = _parse_delta(upgrade["block"])
        base = card.get("block") or _base_amount(card, "block")
        if delta and base:
            rel = delta / base
            bump(2 if rel >= 0.33 else 1 if rel >= 0.15 else 0,
                 f"格挡 +{delta}({base}→{base + delta},+{rel:.0%})")
        elif delta:
            bump(1, f"格挡 +{delta}")
    for key, cn in DEBUFF_KEYS.items():
        if key in upgrade:
            delta = _parse_delta(upgrade[key])
            base = _base_amount(card, key)
            if delta and base is not None:
                bump(2 if (delta >= 2 or base <= 2) else 1, f"{cn} {base}→{base + delta}")
            elif delta:
                bump(1, f"{cn} +{delta}")
    for key, cn in SCALING_KEYS.items():
        if key in upgrade:
            delta = _parse_delta(upgrade[key])
            if delta and delta > 0:
                bump(2, f"{cn} +{delta}(成长属性)")
    for key, cn in (("summon", "召唤"), ("forge", "锻造"), ("stars", "星辰"), ("ostydamage", "Osty 伤害"),
                    ("extradamage", "额外伤害"), ("calculationbase", "成长基数"), ("increase", "成长值"),
                    ("strengthloss", "力量削减"), ("shivs", "小刀"), ("starsperturn", "每回合星辰"),
                    ("starnextturnpower", "下回合星辰")):
        if key in upgrade:
            delta = _parse_delta(upgrade[key])
            if delta and delta > 0:
                bump(1, f"{cn} +{delta}")
    for key, cn in (("skills", "技能额外打出"), ("attacks", "攻击额外打出")):
        if key in upgrade:
            delta = _parse_delta(upgrade[key])
            if delta and delta > 0:
                bump(2, f"{cn} +{delta}")

    # Generic *power vars: power-strength changes.
    handled = {"cost", "cards", "repeat", "damage", "block", "energy", "description_changed",
               "remove_exhaust", "remove_ethereal", "add_innate", "add_retain",
               "summon", "forge", "stars", "ostydamage", "extradamage", "calculationbase",
               "increase", "strengthloss", "shivs", "starsperturn", "starnextturnpower",
               "skills", "attacks"} | set(DEBUFF_KEYS) | set(SCALING_KEYS)
    for key, raw in upgrade.items():
        if key in handled or not key.endswith("power"):
            continue
        delta = _parse_delta(raw)
        if delta is None:
            continue
        base = _base_amount(card, key)
        stem = key[:-5]
        if delta < 0:
            bump(2, "副作用降低")
            continue
        if any(s in stem for s in ("focus", "strength", "dexterity")):
            bump(2, f"{stem} +{delta}(成长属性)")
        elif stem == "buffer":
            bump(2, f"免伤次数 +{delta}")
        elif base:
            rel = delta / base
            bump(2 if rel >= 1.0 else 1, f"{stem} +{delta}({base}→{base + delta},+{rel:.0%})")
        else:
            bump(1, f"{stem} +{delta}")

    # Text-pattern upgrades: produce upgraded output / double triggers.
    if re.search(r"\bUpgraded\b|\+", up_desc) and ("random" in up_desc or "Shiv" in up_desc or "Minion" in up_desc
                                                   or "Giant Rock" in up_desc or "Soul" in up_desc):
        if "Upgraded" in up_desc or re.search(r"(Shiv|Strike|Rock|Soul|Sacrifice)s?\+", up_desc):
            bump(2, "产出升级为升级版")
    if up_desc.startswith("Upgrade"):
        bump(2, "打出前先升级目标牌")
    if base_desc.startswith("At the start") and not up_desc.startswith("At the start"):
        bump(2, "打出立即生效一次")
    if "twice" in up_desc and "twice" not in base_desc:
        bump(2, "触发次数翻倍")

    # Fallback: any unrecognized +N var, graded by relative magnitude.
    for key, raw in upgrade.items():
        if key in handled or key.endswith("power"):
            continue
        delta = _parse_delta(raw)
        if delta is None or delta <= 0:
            continue
        base = _base_amount(card, key)
        if base:
            rel = delta / base
            bump(2 if rel >= 1.0 else 1 if rel >= 0.25 else 0,
                 f"{key} +{delta}({base}→{base + delta},+{rel:.0%})")
        else:
            bump(1, f"{key} +{delta}")

    if level is None:
        if upgrade.get("description_changed"):
            return "?", ["升级仅改变文本(需人工确认)"]
        return "C", ["升级提升微小"]
    return {3: "S", 2: "A", 1: "B", 0: "C"}[level], reasons


_TAG_RULES: tuple[tuple[str, str], ...] = (
    ("damage", "damage"), ("block", "block"), ("draw", "draw"), ("energy", "energy"),
    ("channel", "orb"), ("orb", "orb"), ("poison", "poison"), ("shiv", "shiv"),
    ("stance", "stance"), ("exhaust", "exhaust"), ("upgrade", "upgrade"),
    ("vulnerable", "vulnerable"), ("weak", "weak"), ("strength", "strength"),
    ("dexterity", "dexterity"), ("focus", "focus"), ("minion", "minion"),
    ("star", "stars"), ("soul", "soul"), ("doom", "doom"),
)


def derive_tags(card: dict[str, Any]) -> list[str]:
    """Coarse keyword tags from the English description, for prompt context."""
    text = clean_text(card.get("description")).lower()
    tags = [tag for needle, tag in _TAG_RULES if needle in text]
    return sorted(set(tags))


def build_card_entry(card: dict[str, Any], tier_community: str = "") -> dict[str, Any]:
    """Build one cards_db.json entry from a Spire Codex payload."""
    priority, reasons = classify_card(card)
    upgrade = card.get("upgrade") or {}
    return {
        "name": card.get("name", card.get("id", "")),
        "character": card.get("color", "unknown"),
        "type": str(card.get("type", "unknown")).lower(),
        "rarity": card.get("rarity", ""),
        "cost": "X" if card.get("is_x_cost") else card.get("cost"),
        "cost_upgraded": upgrade.get("cost"),
        "text": clean_text(card.get("description")),
        "text_upgraded": clean_text(card.get("upgrade_description")),
        "upgrade_vars": upgrade,
        "upgrade_priority": priority,
        "upgrade_score": PRIORITY_SCORES.get(priority, 0.0),
        "upgrade_reason": ";".join(reasons),
        "tier_community": tier_community,
        "tags": derive_tags(card),
    }
