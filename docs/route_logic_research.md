# 杀戮尖塔 2 选路逻辑调研与 Python 实现设计

> 调研日期:2026-07-20。用途:为 `sts2_auto_battle` 的 Python 端设计新一代选路逻辑(`route_planner` 重写),并反向同步给游戏内 C# 规划器。

---

## 1. 调研来源

| 来源 | 类型 | 关键内容 |
|---|---|---|
| [jiegec/STS2RouteSuggest](https://github.com/jiegec/STS2RouteSuggest/) ([Nexus](https://www.nexusmods.com/slaythespire2/mods/54)) | STS2 已实现 mod(权威参考实现) | 双路线评分、专家邻接加分、配置化权重 |
| [STS2Guides Pathing Guide](https://sts2guides.com/en/guides/pathing.html)(2026-05 更新) | STS2 攻略 | 分幕优先级、角色差异、分支选择规则 |
| [sts2front Act 1 Pathing](https://sts2front.com/tips/act-1-pathing/) | STS2 攻略 | 2 代早期:灵活性优于固定公式 |
| [games.gg STS2 Beginner Guide](https://games.gg/slay-the-spire-2/guides/slay-the-spire-2-beginners-guide-win-your-first-runs/) | STS2 攻略 | 先看 Boss、篝火在精英前、每幕 ≥2 精英 |
| [oboe.com A20 Macro Pathing](https://oboe.com/learn/slay-the-spire-ascension-20-mastery-rgvy3n/macro-pathing-strategies-6cpqdr) | STS1 高进阶策略 | 动态选路(pivot)、商店数学、问号价值分幕表 |
| 百度贴吧 [选路优先级](https://tieba.baidu.com/p/6043288346)、[精英vs篝火](https://tieba.baidu.com/p/8152997375)、豆瓣 [A20 攻略](https://m.douban.com/group/topic/273509401/)、gamersky [晋升思路](https://www.gamersky.com/handbook/201802/1016811.shtml) | STS1 中文社区共识 | 一层数值化配方、"战损评估→选路"方法论 |

---

## 2. 社区共识:选路的核心原则

### 2.1 元原则(所有来源一致)

1. **先看全图再决策("Look Back"规则)**:进一幕先看到 Boss,规划整条路线,不要逐格贪心。Boss 身份影响整幕构筑方向。
2. **选路是卡组状态的函数,不是固定公式**:"先评估自己卡组——打精英多少战损、打小怪多少战损、缺不缺敲位/删位/血量——再在保证不死的前提下期望最大化。"(贴吧)2 代机制更多,刚性公式更容易翻车(sts2front)。
3. **动态重规划(dynamic pathing / pivot)**:每场战斗/事件后重估。拿到 Bottled Flame 类遗物→精英路线变香;被打到 10 血→三篝火路线变生命线(oboe.com)。我们的 fingerprint 重规划机制与此一致,应保留。
4. **灵活性本身有价值**:优先"可选篝火或问号的下一步",避免被锁死在无篝火的连续战斗链里;分支相似时选篝火多的(STS2Guides)。

### 2.2 节点价值共识

| 节点 | 共识 | 数值/规则 |
|---|---|---|
| 小怪 | 一层的立身之本(发卡/金/药),之后幕变为"避战对象" | 一层 7-9 场(贴吧/gamersky);卡组弱时任何幕都需要 |
| 精英 | 单位收益最高(遗物=最强资源),但战损大 | 一层 1-2 个为甜点区,≤3;每幕 ≥2(games.gg);"不打精英连删牌的钱都凑不到"(贴吧) |
| 篝火 | **默认升级不休息**;"只有小卡组没牌可敲且血线健康才可放弃篝火"(贴吧) | 休息回 30% 上限;低于 30% 血且精英在眼前才休息(STS2Guides);升级是最稳定的战力来源 |
| 商店 | 有钱才有价值,否则浪费一层 | 目标 200+ 金(STS2Guides)/250-300 金狙击稀有遗物(oboe);删牌 ≈ 篝火量级(贴吧);**Boss 前有商店是加分项**(STS2Guides:买药+删牌) |
| 问号 | 分幕价值表:一层高、二层中高、三层中低(oboe);二层有收益巨大的事件(幽灵议会/图书馆) | 一层少碰(掉血事件多)、二层可多走;低血时风险厌恶 |
| 宝箱 | 纯白拿,永远正收益 | 每幕至少 1 个(dazepuzzle) |
| Boss | 终点;把"Boss 战"当作路线末尾的一次大成本 | 低血进 Boss 前,休息优先于升级(games.gg) |

### 2.3 顺序模式(邻接效应,比单点价值更重要)

来自 STS2Guides 黄金法则 + RouteSuggest 专家模式:

- **篝火 → 精英**:最重要模式。升级关键牌再打精英,远比打完再回血值钱。RouteSuggest 有 `rest_before_elite_bonus` 和隔一格的 `rest_two_before_elite_bonus`。
- **精英 → 篝火**:打完后回血兜底(`elite_before_rest_bonus`)。
- **宝箱 → 精英**:白拿遗物提升下一战胜率(`treasure_before_elite_bonus`)。
- **商店 → Boss**:Boss 前商店清空金币买药/删牌(RouteSuggest 用 `0/1/2 shops to boss` 计数加分)。
- **一层前 3-4 场小怪 → 篝火 → 精英**(贴吧配方):战损曲线的最优开局。

### 2.4 分幕策略(用于 act 相关参数)

- **一幕**:打地基。3-4 小怪 → 敲 → 1-2 精英;多打怪少问号; Burning Blood 类回血角色可更凶。
- **二幕**:最难。小怪池(hard pool)比一幕精英还痛,精英量力而行(≤2,看状态);问号价值最高;为"能连打三幕双 Boss 的卡组"铺路(oboe)。
- **三幕**:收尾。问号价值下降;商店/删牌/药水位次上升;围绕已知 Boss 补短板。
- **高进阶(A15+)**:事件变差(A15)、敌人强化(A17)、战损全面上调 → 风险系数应随 ascension 放大。

### 2.5 角色修正(2 代五角色,STS2Guides)

| 角色 | 修正 |
|---|---|
| Ironclad | 战斗回血 → 精英阈值更低,可 3 小怪后打精英 |
| Silent | 起手伤害最弱 → 首个精英前需 ~4 场小怪;商店补攻击牌优先级高 |
| Defect | 升级收益最大(Zap+/Dualcast+ 0 费)→ 篝火权重上调 |
| Necrobinder | 起步慢 → 首精英前 3-4 小怪;二幕怕 AoE → 二幕精英降权 |
| Regent | 稳定灵活 → 可比 Silent/Necrobinder 更早精英;二幕商店权重上调 |

---

## 3. 现有实现盘点与差距分析

### 3.1 RouteSuggest(社区参考实现)

纯静态权重 + 可配置邻接加分,双路线(安全/激进)输出:

- 基础分:每房型一个整数权重(安全线:精英 -2/-3、小怪 -1;激进线:精英 +2/+3、小怪/问号 +1/+2)。
- 专家模式:5 种邻接模式加分 + Boss 前商店计数加分,默认全 0。
- 算法:枚举全路径按总分排序,金/红双色高亮,重合边标金。

**局限**:不读玩家状态(HP/金币/卡组/药水都不参与评分);权重无生理学含义,全靠用户手调;无生存约束。

### 3.2 我们 v0.5 的实现(上一轮已优化)

状态感知模拟:逐节点模拟 HP/金币/战力,全程最低血判生存、收益时间折价、篝火休息/锻造贪心、逃生分支灵活性、DP 计数 + beam 兜底。

**与社区共识对照的差距(新逻辑要补的)**:

1. **无邻接模式**——"篝火→精英"这种最重要的模式没有显式加分,只能靠模拟间接体现(模拟里篝火后战力确实涨了,但升级牌价值没建模)。
2. **无分幕/角色参数**——小怪/问号/商店价值按幕变化、五角色修正都没有。
3. **战力模型太粗**——`1 + 遗物*0.12 + ...` 线性拍脑袋,不区分"缺伤害"还是"缺防御";升级牌对后续战损的减伤没进模型。
4. **无多目标输出**——只给单一"最优";RouteSuggest 的双路线(安全/激进)更符合人的决策习惯,且我们 overlay 已有"最多篝火"第二条线的先例。
5. **Boss 前商店、每幕宝箱计数等结构性目标缺失**。
6. **参数无出处**——默认值缺乏社区数值锚点。

---

## 4. 新选路逻辑设计(Python 实现)

### 4.1 总体框架:分层字典序目标

```
第 0 层(硬约束): 全程最低 HP > death_buffer         —— 不可行直接淘汰
第 1 层(主目标): 最大化 期望战力终值 = Σ 折价收益 − λ·期望战损 − 低血惩罚
第 2 层(平局项): 灵活性(逃生分支数) → 路径坐标字典序
```

保留 v0.5 已验证的机制:全程最低血、时间折价、DP 全枚举 + beam 兜底、fingerprint 重规划。**新增**以下内容。

### 4.2 状态特征(输入)

在现有 `RunResources` 基础上扩展(bridge 需要补导出的字段标注 ★):

```python
@dataclass(slots=True)
class RouteContext:
    act: int                  # 1-based
    ascension: int
    character: str            # "ironclad" | "silent" | "defect" | "necrobinder" | "regent"
    hp: int; max_hp: int
    gold: int
    potion_count: int; potion_slots: int
    deck_size: int; upgraded_cards: int
    relic_count: int
    deck_score: float         # 外部卡牌库评分,没有则 0
    # 新增(均可先给默认/近似值,缺失时自动退化):
    boss_id: str | None       # ★ 幕末 Boss,用于针对性提示(第一版可只进 rationale)
    floor: int                # 当前层,用于判断"距 Boss 还有多远"
```

### 4.3 战力模型(deck_strength 2.0)

```
strength = 1.0
         + deck_score                        # 有卡牌库时的直接评分
         + 0.06 * upgraded_cards
         + 0.12 * relic_count
         + 0.10 * potion_count
         - 0.018 * max(0, deck_size - 15)
         + character_bonus(character, act)   # 新增:角色修正(§2.5)
         * combat_heal_factor(character)     # 新增:战士类战斗回血降低战损系数
```

每场战斗后 `strength += gain * 0.045`(保留)。**升级牌的减伤效应显式建模**:篝火锻造后立即 `strength += upgrade_strength_boost`(见 §4.5),这样"篝火→精英"在模拟里自然产生价值,邻接加分只作为残差修正。

### 4.4 节点期望值表(默认值,带出处)

`risk = act_scale(act, ascension) * depth_fatigue(depth) / max(0.55, strength)`

| 节点 | 期望战损 | 期望收益(未折价) | 依据 |
|---|---|---|---|
| monster | `5.5 * risk` | 卡 3.6 + 金 18 | v0.5 锚点;一层应再 ×0.8(贴吧:一层小怪是养分),二幕 ×1.2(hard pool 更痛,oboe) |
| elite | `max(2, 15*risk − 2*min(potions,2))` | 遗物 15 + 金 30 | v0.5;角色修正乘子:战士 ×0.85 / 猎人一层 ×1.2(STS2Guides) |
| rest_site | 0 | 休息:`0.30*max_hp` 回血;锻造:`upgrade_reward * min(1, unupgraded/5)` + `strength += 0.25`(新增) | 休息 30% 官方机制;锻造战力提升显式建模 |
| shop | 0 | 金<阈值:0.5;≥阈值:`min(12, gold/22)`;**Boss 前最后一个商店 +shop_before_boss_bonus** | 阈值:默认 200(STS2Guides),目标 250-300 可配(oboe) |
| treasure | 0 | 10 | v0.5/RouteSuggest 一致 |
| unknown | `2.8 * risk * caution(hp)` | `unknown_gain(act)`:一幕 4.5 / 二幕 6.0 / 三幕 3.0 | 分幕价值表(oboe) |
| boss | `22 * risk` | 25(≈0 折价,幕末) | v0.5 |

### 4.5 邻接模式加分(专家模式,默认小数值)

对每条路径扫描相邻对,叠加一次性加分(在模拟评分之外,作为模型残差):

```python
adjacency_bonuses = {
    ("rest_site", "elite"): 2.0,            # 黄金法则:最强模式
    ("rest_site", "*", "elite"): 1.0,       # 隔一格
    ("elite", "rest_site"): 1.0,
    ("treasure", "elite"): 1.0,
}
shop_before_boss_bonus = 2.0   # Boss 前恰好 1 个商店;0 个 -1.0;≥2 个 +0.5
first_elite_min_fights = {"ironclad": 2.5, "silent": 3.5, "defect": 2.5,
                          "necrobinder": 3.5, "regent": 2.5}   # 一层首精英前小怪数约束:
# 一层路径中第一个精英前的 monster 数 < 该值 → 每差 1 场 -2 分(软约束)
```

### 4.6 多目标输出:安全线 + 激进线

向 RouteSuggest 看齐,输出两条路线(overlay 可以画双色,我们已有"最多篝火线"先例,替换之):

```python
@dataclass(slots=True)
class DualRoutePlan:
    recommended: RoutePlan     # 主目标最优(现在的算法)
    aggressive: RoutePlan      # λ(战损权重) ×0.6、elite_reward ×1.3 重评的最优
    shared_edges: list[tuple[MapCoord, MapCoord]]
```

aggressive 线不改枚举,只对已枚举路径用第二组参数重评分,O(n) 开销。

### 4.7 篝火决策 2.0

替换 v0.5 的单一阈值贪心,按优先级:

```
if hp_ratio < 0.30 and 下一战是精英或Boss:   休息      # 保命(STS2Guides)
elif hp_ratio < 0.45:                        休息
elif unupgraded == 0 或 path 剩余战斗 == 0:    休息(若掉血>15%)否则路过价值 0.5
elif character == "defect":                  锻造(权重 ×1.3)
else:                                        锻造
```

### 4.8 算法(不变,复述契约)

1. DP 数路径 ≤ `max_paths` → 全枚举;否则逐层 beam(top-`beam_width` 前缀)。
2. 每条路径:逐节点模拟(hp/gold/strength/最低血) + 邻接扫描 + 结构加分(Boss 前商店、宝箱计数)。
3. 双参数组评分 → 字典序排序(可行 → 分 → 余量 → 坐标) → 输出 DualRoutePlan。

---

## 5. Python 模块落地计划

| 文件 | 改动 |
|---|---|
| `route_models.py` | 新增 `RouteContext`(或扩展 `RunResources`)、`DualRoutePlan` |
| `route_planner.py` | 新 `AdaptiveRoutePlannerV2`:`params.py` 外置参数表;`score_path()` 拆成 `simulate()` + `adjacency()` + `structural()` 三个纯函数便于单测 |
| `route_params.py`(新) | 全部常数集中为 dataclass,字段带注释和出处链接;`RouteParams.for_character(name)` 工厂方法做角色修正 |
| `route_collectors.py` | 解析 boss_id / character(bridge 已导出 character;boss_id 需 C# 侧补) |
| `route_engine.py` | `run_once()` 返回 DualRoutePlan;fingerprint 逻辑不变 |
| `config.py` / `config.example.toml` | `[route]` 增加 `aggression_lambda`、`shop_gold_threshold`、`adjacency` 开关等 |
| `tests/test_route_planner.py` | 新增:邻接模式(篝火→精英 优先于裸精英)、一层配方(3 小怪前不打精英)、双路线输出一致性、二幕问号升权、角色修正 |
| C# `InGameRoutePlanner.cs` | Python 验证参数后回移(保持镜像);overlay 改用 recommended/aggressive 双色 |

**实施顺序**:① route_params + 单点模拟改造 → ② 邻接/结构加分 → ③ 双路线输出 → ④ 角色/分幕参数 → ⑤ C# 回移。每步都有可跑的测试,不一次性推翻。

**参数校准方法**:用 `data/mock_route.json` + 手工构造的典型地图(一层开局图、二幕分支图)做快照测试;参数默认值先按本文 §4.4,上线后按 `logs/` 里真实 run 的选择回放调参。

---

## 6. 待验证假设(2 代特有,需实测)

- 2 代二幕 hard pool 战损系数(暂用 ×1.2,待真实数据校准)
- Necrobinder/Regent 的节奏参数(社区共识还在早期,STS2Guides 为 launch-week 建议)
- 2 代问号事件池分幕质量(暂沿用 1 代表)
- Alternate Acts(2 代替代幕)是否改变节点分布 → bridge 侧确认 map_generation/act 语义
