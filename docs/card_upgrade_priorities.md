# 杀戮尖塔 2 全卡牌敲位(升级)优先级数据库 v1

> 卡牌总数:577 · 游戏版本:0.109.x · 生成:`python tools/build_card_db.py`
> 机读数据库:`data/cards_db.json`(本文件由同一脚本生成,请勿手改)。
> 人工修正:编辑 `src/sts2_route_planner/upgrade_rules.py` 的 `OVERRIDES` 后重跑脚本。

## 1. 数据来源

| 来源 | 内容 | 可信度 |
|---|---|---|
| [Spire Codex API](https://spire-codex.com) | 完整卡牌定义:`cost` / `vars` / `upgrade`(升级变量增量)/ `upgrade_description`,反编译 sts2.dll 解析,随补丁更新 | **权威** |
| [SpireWiki](https://spirewiki.com/cards) | 社区 tier 评级 | 参考,并入 `tier_community` 列 |

## 2. 敲位分级规则(rules_v1)

| 级别 | 含义 | 判定规则 |
|---|---|---|
| **S 必敲** | 改变卡牌定位 | 降费;移除 Exhaust/Ethereal;获得 Innate/Retain;能量 +N;X 效果 +1;升级对象变全部 |
| **A 推荐敲** | 显著提升 | 抽牌/产出 +1;重复/额外打出 +1;伤害/格挡增幅 ≥40%/33%;debuff +1(基础 ≤2)或 +2;力敏集 +1;能力翻倍;副作用降低 |
| **B 可敲** | 有提升不紧急 | 伤害/格挡增幅 15~40%;能力增幅 25~100%;次级资源 +N |
| **C 不敲** | 提升微小 | 增幅 <15% 或仅数值微调 |
| **? 待确认** | 数据不足 | 需人工核对 |
| **- 不可敲** | 诅咒/状态/代币/任务/事件 | 无法篝火升级 |

⚠️ 分级反映**升级幅度**而非卡牌强度;决策时与卡牌自身强度(tier)相乘。

## 3. 统计总览

| 敲位 | 数量 |
|---|---|
| S 必敲 | 123 |
| A 推荐敲 | 202 |
| B 可敲 | 178 |
| C 不敲 | 0 |
| ? 待确认 | 0 |
| - 不可敲 | 74 |

| 角色 | S | A | B | C | - |
|---|---|---|---|---|---|
| 铁甲战士 Ironclad | 20 | 42 | 25 | 0 | 0 |
| 静默猎手 Silent | 19 | 45 | 24 | 0 | 0 |
| 故障机器人 Defect | 26 | 41 | 21 | 0 | 0 |
| 死灵缚者 Necrobinder | 21 | 21 | 46 | 0 | 0 |
| 执政官 Regent | 16 | 29 | 43 | 0 | 0 |
| 无色 Colorless | 21 | 24 | 19 | 0 | 0 |

## 4. 人工修正表(OVERRIDES)

| 卡牌 | 修正为 | 理由 |
|---|---|---|
| WRAITH_FORM | S | 无形 2→3 层,生存质变(社区共识最强敲位之一) |
| BASH | A | 易伤 2→3 回合,初始卡里收益最高的敲位之一 |
| CHARGE | A | 产物变为升级版随从牌 |
| HIDDEN_GEM | A | 赋予 Replay 关键词 |

## 5. 分角色卡牌敲位表

列说明:**升级变化** = 自动归因的升级内容;**Tier** = SpireWiki 社区强度评级(空 = 未评级)。

### 铁甲战士 Ironclad

| 卡牌 | 稀有度 | 类型 | 费用 | 敲位 | 升级变化 | 升级后效果 | Tier |
|---|---|---|---|---|---|---|---|
| Bash | Basic | attack | 2 | **A** | 易伤 2→3 回合,初始卡里收益最高的敲位之一 | Deal 10 damage.<br>Apply 3 Vulnerable. | D |
| Defend | Basic | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block. | D |
| Strike | Basic | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage. | D |
| Armaments | Common | skill | 1 | **S** | 升级对象变为全部 | Gain 5 Block.<br>Upgrade ALL cards in your Hand. | A |
| Bloodletting | Common | skill | 0 | **S** | 能量 +1 | Lose 3 HP.<br>Gain . | S |
| Body Slam | Common | attack | 1→0 | **S** | 费用 1→0 | (同基础) | S |
| Havoc | Common | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Breakthrough | Common | attack | 1 | **A** | 伤害 +4(9→13,+44%) | Lose 1 HP.<br>Deal 13 damage to ALL enemies. | A |
| Iron Wave | Common | attack | 1 | **A** | 伤害 +2(5→7,+40%);格挡 +2(5→7,+40%) | Gain 7 Block.<br>Deal 7 damage. | D |
| Molten Fist | Common | attack | 1 | **A** | 伤害 +4(10→14,+40%) | Deal 14 damage.<br>Double the enemy's Vulnerable. |  |
| Pommel Strike | Common | attack | 1 | **A** | 抽牌 +1;伤害 +1(9→10,+11%) | Deal 10 damage.<br>Draw 2 cards. | S |
| Setup Strike | Common | attack | 1 | **A** | 伤害 +2(7→9,+29%);力量 +1(成长属性) | Deal 9 damage.<br>Gain 3 Strength this turn. |  |
| Shrug It Off | Common | skill | 1 | **A** | 格挡 +3(8→11,+38%) | Gain 11 Block.<br>Draw 1 card. | S |
| Sword Boomerang | Common | attack | 1 | **A** | 重复次数 +1 | Deal 3 damage to a random enemy 4 times. |  |
| Thunderclap | Common | attack | 1 | **A** | 伤害 +3(4→7,+75%) | Deal 7 damage and apply 1 Vulnerable to ALL enemies. | C |
| Twin Strike | Common | attack | 1 | **A** | 伤害 +2(5→7,+40%) | Deal 7 damage twice. | B |
| Anger | Common | attack | 0 | **B** | 伤害 +2(6→8,+33%) | Deal 8 damage.<br>Add a copy of this card into your Discard Pile. | B |
| Blood Wall | Common | skill | 2 | **B** | 格挡 +4(16→20,+25%) | Lose 2 HP.<br>Gain 20 Block. |  |
| Cinder | Common | attack | 2 | **B** | 伤害 +6(18→24,+33%) | Deal 24 damage.<br>Exhaust 1 card at random. |  |
| Headbutt | Common | attack | 1 | **B** | 伤害 +3(9→12,+33%) | Deal 12 damage.<br>Put a card from your Discard Pile on top of your Draw Pile. | S |
| Perfected Strike | Common | attack | 2 | **B** | 额外伤害 +1 | Deal 6 damage.<br>Deals 3 additional damage for ALL your cards containing “Strike”. |  |
| Tremble | Common | skill | 1 | **B** | 易伤 3→4 | Apply 4 Vulnerable. |  |
| True Grit | Common | skill | 1 | **B** | 格挡 +2(7→9,+29%) | Gain 9 Block.<br>Exhaust 1 card. | C |
| Demonic Shield | Uncommon | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Drum of Battle | Uncommon | skill | 1 | **S** | 能量 +1 | Draw 2 cards.<br>When this card is Exhausted, gain . |  |
| Expect a Fight | Uncommon | skill | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Forgotten Ritual | Uncommon | skill | 1 | **S** | 能量 +1 | If you Exhausted a card this turn, gain . |  |
| Infernal Blade | Uncommon | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Juggling | Uncommon | power | 1 | **S** | 获得固有(Innate) | (同基础) |  |
| Stampede | Uncommon | power | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Battle Trance | Uncommon | skill | 0 | **A** | 抽牌 +1 | Draw 4 cards.<br>You cannot draw additional cards this turn. | A |
| Burning Pact | Uncommon | skill | 1 | **A** | 抽牌 +1 | Exhaust 1 card.<br>Draw 3 cards. | S |
| Colossus | Uncommon | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block.<br>You receive 50% less damage from Vulnerable enemies this turn. | A |
| Dominate | Uncommon | skill | 1 | **A** | vulnerable +1(1→2,+100%) | Apply 2 Vulnerable.<br>Gain 1 Strength for each Vulnerable on the enemy. |  |
| Evil Eye | Uncommon | skill | 1 | **A** | 格挡 +3(8→11,+38%) | Gain 11 Block.<br>Gain another 11 Block if you have Exhausted a card this turn. |  |
| Fight Me! | Uncommon | attack | 2 | **A** | 伤害 +1(5→6,+20%);力量 +1(成长属性) | Deal 6 damage twice.<br>Gain 4 Strength.<br>The enemy gains 1 Strength. |  |
| Flame Barrier | Uncommon | skill | 2 | **A** | 格挡 +4(12→16,+33%);damageback +2(4→6,+50%) | Gain 16 Block.<br>Whenever you are attacked this turn, deal 6 damage back. |  |
| Inflame | Uncommon | power | 1 | **A** | strength +1(成长属性) | Gain 3 Strength. | A |
| Pillage | Uncommon | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage.<br>Draw cards until you draw a non-Attack card. |  |
| Rupture | Uncommon | power | 1 | **A** | 力量 +1(成长属性) | Whenever you lose HP on your turn, gain 2 Strength. |  |
| Second Wind | Uncommon | skill | 1 | **A** | 格挡 +2(5→7,+40%) | Exhaust all non-Attack cards in your Hand. Gain 7 Block for each card Exhausted. |  |
| Spite | Uncommon | attack | 0 | **A** | 重复次数 +1 | Deal 5 damage.<br>If you lost HP this turn,<br>hits 3 times. |  |
| Taunt | Uncommon | skill | 1 | **A** | 格挡 +1(7→8,+14%);易伤 1→2 | Gain 8 Block.<br>Apply 2 Vulnerable. | A |
| Unrelenting | Uncommon | attack | 2 | **A** | 伤害 +6(14→20,+43%) | Deal 20 damage.<br>The next Attack you play costs 0 . |  |
| Uppercut | Uncommon | attack | 2 | **A** |  +1(1→2,+100%) | Deal 13 damage.<br>Apply 2 Weak.<br>Apply 2 Vulnerable. | A |
| Vicious | Uncommon | power | 1 | **A** | 产出牌 +1 | Whenever you apply Vulnerable, draw 2 cards. |  |
| Whirlwind | Uncommon | attack | X | **A** | 伤害 +3(5→8,+60%) | Deal 8 damage to ALL enemies X times. | A |
| Ashen Strike | Uncommon | attack | 1 | **B** | 额外伤害 +1 | Deal 6 damage.<br>Deals 4 additional damage for each card in your Exhaust Pile. |  |
| Bludgeon | Uncommon | attack | 3 | **B** | 伤害 +10(32→42,+31%) | Deal 42 damage. | D |
| Bully | Uncommon | attack | 0 | **B** | 额外伤害 +1 | Deal 4 damage.<br>Deals 3 additional damage for each Vulnerable on the enemy. |  |
| Dismantle | Uncommon | attack | 1 | **B** | 伤害 +2(8→10,+25%) | Deal 10 damage.<br>If the enemy is Vulnerable, hits twice. |  |
| Feel No Pain | Uncommon | power | 1 | **B** |  +1(3→4,+33%) | Whenever a card is Exhausted, gain 4 Block. | S |
| Hemokinesis | Uncommon | attack | 1 | **B** | 伤害 +5(15→20,+33%) | Lose 2 HP.<br>Deal 20 damage. |  |
| Howl from Beyond | Uncommon | attack | 3 | **B** | 伤害 +5(16→21,+31%) | Deal 21 damage to ALL enemies.<br>At the end of your turn, if this is in your Exhaust Pile, play it. |  |
| Inferno | Uncommon | power | 1 | **B** | inferno +3(6→9,+50%) | At the start of your turn, lose 1 HP.<br>Whenever you lose HP on your turn, deal 9 damage to ALL enemies. |  |
| Rage | Uncommon | skill | 0 | **B** |  +2(3→5,+67%) | Whenever you play an Attack this turn, gain 5 Block. |  |
| Rampage | Uncommon | attack | 1 | **B** | 成长值 +4 | Deal 9 damage.<br>Increase this card's damage by 9 this combat. | C |
| Stomp | Uncommon | attack | 3 | **B** | 伤害 +3(12→15,+25%) | Deal 15 damage to ALL enemies.<br>Costs 1 less  for each Attack played this turn. |  |
| Stone Armor | Uncommon | power | 1 | **B** | plating +2(4→6,+50%) | Gain 6 Plating. |  |
| Aggression | Rare | power | 1 | **S** | 获得固有(Innate);打出立即生效一次 | (同基础) |  |
| Barricade | Rare | power | 3→2 | **S** | 费用 3→2 | (同基础) | S |
| Cascade | Rare | skill | X | **S** | X 效果 +1 | Play the top X+1 cards of your Draw Pile. |  |
| Dark Embrace | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) | S |
| Hellraiser | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) | A |
| Pyre | Rare | power | 2 | **S** | 能量 +1 | Gain  at the start of each turn. |  |
| Tank | Rare | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Unmovable | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Brand | Rare | skill | 0 | **A** | 力量 +1(成长属性) | Lose 1 HP.<br>Exhaust 1 card.<br>Gain 2 Strength. |  |
| Conflagration | Rare | attack | 1 | **A** | 重复次数 +1 | Deal 2 damage to ALL enemies 5 times. |  |
| Cruelty | Rare | power | 1 | **A** | cruelty +25(25→50,+100%) | Vulnerable enemies take an additional 50% damage. |  |
| Demon Form | Rare | power | 3 | **A** | strength +1(成长属性) | At the start of your turn, gain 3 Strength. | S |
| Fiend Fire | Rare | attack | 2 | **A** | 伤害 +3(7→10,+43%) | Exhaust your Hand.<br>Deal 10 damage for each card Exhausted. | A |
| Impervious | Rare | skill | 2 | **A** | 格挡 +10(30→40,+33%) | Gain 40 Block. | S |
| Offering | Rare | skill | 0 | **A** | 抽牌 +2 | Lose 6 HP.<br>Gain .<br>Draw 5 cards. | S |
| One-Two Punch | Rare | skill | 1 | **A** | 攻击额外打出 +1 | This turn, your next 2 Attacks are played an extra time. |  |
| Primal Force | Rare | skill | 0 | **A** | 产出升级为升级版 | Transform all Attacks in your Hand into Giant Rock+. |  |
| Stoke | Rare | skill | 1 | **A** | 产出升级为升级版 | Exhaust your Hand.<br>Add 1 random Upgraded card into your Hand for each card Exhausted. |  |
| Tear Asunder | Rare | attack | 2 | **A** | 伤害 +2(5→7,+40%) | Deal 7 damage.<br>Hits an additional time for each time you lost HP this combat. |  |
| Thrash | Rare | attack | 1 | **A** | 伤害 +2(4→6,+50%) | Deal 6 damage twice.<br>Exhaust a random Attack in your Hand and add its damage to this card. |  |
| Crimson Mantle | Rare | power | 1 | **B** | crimsonmantle +2(8→10,+25%) | At the start of your turn, lose 1 HP and gain 10 Block. |  |
| Feed | Rare | attack | 1 | **B** | 伤害 +2(10→12,+20%);maxhp +1(3→4,+33%) | Deal 12 damage.<br>If Fatal, raise your Max HP by 4. |  |
| Juggernaut | Rare | power | 2 | **B** | juggernaut +2(6→8,+33%) | Whenever you gain Block, deal 8 damage to a random enemy. | A |
| Mangle | Rare | attack | 3 | **B** | 伤害 +5(15→20,+33%);力量削减 +5 | Deal 20 damage.<br>Enemy loses 15 Strength this turn. |  |
| Not Yet | Rare | skill | 2 | **B** | heal +3(10→13,+30%) | Heal 13 HP. |  |
| Pact's End | Rare | attack | 0 | **B** | 伤害 +6(17→23,+35%) | If you have 3 or more cards in your Exhaust Pile,<br>deal 23 damage to ALL enemies. |  |
| Corruption | Ancient | power | 3→2 | **S** | 费用 3→2 | (同基础) | S |
| Break | Ancient | attack | 1 | **A** | 伤害 +10(20→30,+50%);易伤 5→7 | Deal 30 damage.<br>Apply 7 Vulnerable. |  |

### 静默猎手 Silent

| 卡牌 | 稀有度 | 类型 | 费用 | 敲位 | 升级变化 | 升级后效果 | Tier |
|---|---|---|---|---|---|---|---|
| Defend | Basic | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block. |  |
| Neutralize | Basic | attack | 0 | **A** | 伤害 +1(3→4,+33%);虚弱 1→2 | Deal 4 damage.<br>Apply 2 Weak. | C |
| Strike | Basic | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage. |  |
| Survivor | Basic | skill | 1 | **A** | 格挡 +3(8→11,+38%) | Gain 11 Block.<br>Discard 1 card. | C |
| Anticipate | Common | skill | 0 | **A** | 敏捷 +1(成长属性) | Gain 3 Dexterity this turn. | A |
| Backflip | Common | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block.<br>Draw 2 cards. | S |
| Blade Dance | Common | skill | 1 | **A** | 产出牌 +1 | Add 4 Shivs into your Hand. | A |
| Cloak and Dagger | Common | skill | 1 | **A** | 产出牌 +1 | Gain 6 Block.<br>Add 2 Shivs into your Hand. | C |
| Dagger Spray | Common | attack | 1 | **A** | 伤害 +2(4→6,+50%) | Deal 6 damage to ALL enemies twice. | D |
| Deadly Poison | Common | skill | 1 | **A** | 中毒 5→7 | Apply 7 Poison. | B |
| Deflect | Common | skill | 0 | **A** | 格挡 +3(4→7,+75%) | Gain 7 Block. |  |
| Dodge and Roll | Common | skill | 1 | **A** | 格挡 +2(4→6,+50%) | Gain 6 Block.<br>Next turn, gain 6 Block. |  |
| Leading Strike | Common | attack | 1 | **A** | 伤害 +3(3→6,+100%) | Deal 6 damage.<br>Add 2 Shivs into your Hand. |  |
| Prepared | Common | skill | 0 | **A** | 抽牌 +1 | Draw 2 cards.<br>Discard 2 cards. |  |
| Ricochet | Common | attack | 2 | **A** | 重复次数 +1 | Deal 3 damage to a random enemy 5 times. |  |
| Slice | Common | attack | 0 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage. |  |
| Snakebite | Common | skill | 2 | **A** | 中毒 7→10 | Apply 10 Poison. |  |
| Sucker Punch | Common | attack | 1 | **A** | 伤害 +2(8→10,+25%);虚弱 1→2 | Deal 10 damage.<br>Apply 2 Weak. | B |
| Untouchable | Common | skill | 2 | **A** | 格挡 +3(6→9,+50%) | Gain 9 Block. |  |
| Dagger Throw | Common | attack | 1 | **B** | 伤害 +3(9→12,+33%) | Deal 12 damage.<br>Draw 1 card.<br>Discard 1 card. | A |
| Flick-Flack | Common | attack | 1 | **B** | 伤害 +2(6→8,+33%) | Deal 8 damage to ALL enemies. | A |
| Piercing Wail | Common | skill | 1 | **B** | 力量削减 +2 | ALL enemies lose 8 Strength this turn. | S |
| Poisoned Stab | Common | attack | 1 | **B** | 伤害 +2(6→8,+33%);中毒 3→4 | Deal 8 damage.<br>Apply 4 Poison. | C |
| Predator | Common | attack | 2 | **B** | 伤害 +5(15→20,+33%) | Deal 20 damage.<br>Next turn, draw 2 cards. | A |
| Calculated Gamble | Uncommon | skill | 0 | **S** | 获得保留(Retain) | (同基础) | B |
| Flanking | Uncommon | skill | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Infinite Blades | Uncommon | power | 1 | **S** | 获得固有(Innate);打出立即生效一次 | (同基础) |  |
| Mirage | Uncommon | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Scare | Uncommon | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Speedster | Uncommon | power | 2 | **S** | 获得固有(Innate) | (同基础) |  |
| Tactician | Uncommon | skill | 3 | **S** | 能量 +1 | Gain . |  |
| Acrobatics | Uncommon | skill | 1 | **A** | 抽牌 +1 | Draw 4 cards.<br>Discard 1 card. | A |
| Blur | Uncommon | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block.<br>Block is not removed at the start of your next turn. |  |
| Bouncing Flask | Uncommon | skill | 2 | **A** | 重复次数 +1 | Apply 3 Poison to a random enemy 4 times. | B |
| Bubble Bubble | Uncommon | skill | 1 | **A** | 中毒 9→12 | If the enemy has Poison, apply 12 Poison. |  |
| Escape Plan | Uncommon | skill | 0 | **A** | 格挡 +2(3→5,+67%) | Draw 1 card.<br>If you draw a Skill, gain 5 Block. | C |
| Expertise | Uncommon | skill | 1 | **A** | 抽牌 +1 | Draw cards until you have 7 in your Hand. |  |
| Flechettes | Uncommon | attack | 1 | **A** | 伤害 +2(5→7,+40%) | Deal 7 damage for each Skill in your Hand. |  |
| Footwork | Uncommon | power | 1 | **A** | 敏捷 +1(成长属性) | Gain 3 Dexterity. | S |
| Hand Trick | Uncommon | skill | 1 | **A** | 格挡 +3(7→10,+43%) | Gain 10 Block.<br>Add Sly to a Skill in your Hand this turn. |  |
| Haze | Uncommon | skill | 3 | **A** | 中毒 4→6 | Apply 6 Poison to ALL enemies. |  |
| Hidden Daggers | Uncommon | skill | 0 | **A** | 产出升级为升级版 | Discard 2 cards.<br>Add 2 Shivs+ into your Hand. | S |
| Leg Sweep | Uncommon | skill | 2 | **A** | 格挡 +3(11→14,+27%);虚弱 2→3 | Apply 3 Weak.<br>Gain 14 Block. |  |
| Pounce | Uncommon | attack | 2 | **A** | 伤害 +6(14→20,+43%) | Deal 20 damage.<br>The next Skill you play costs 0 . |  |
| Reflex | Uncommon | skill | 3 | **A** | 抽牌 +1 | Draw 3 cards. | A |
| Up My Sleeve | Uncommon | skill | 2 | **A** | 产出牌 +1 | Add 4 Shivs into your Hand.<br>Reduce this card's cost by 1. |  |
| Well-Laid Plans | Uncommon | power | 1 | **A** | retainamount +1(1→2,+100%) | At the end of your turn, Retain up to 2 cards. | S |
| Accuracy | Uncommon | power | 1 | **B** | accuracy +2(4→6,+50%) | Shivs deal 6 additional damage. | A |
| Backstab | Uncommon | attack | 0 | **B** | 伤害 +4(11→15,+36%) | Deal 15 damage. |  |
| Dash | Uncommon | attack | 2 | **B** | 伤害 +3(10→13,+30%);格挡 +3(10→13,+30%) | Gain 13 Block.<br>Deal 13 damage. |  |
| Expose | Uncommon | skill | 0 | **B** |  +1(2→3,+50%) | Remove all Artifact and Block from the enemy.<br>Apply 3 Vulnerable. |  |
| Finisher | Uncommon | attack | 1 | **B** | 伤害 +2(6→8,+33%) | Deal 8 damage for each Attack already played this turn. |  |
| Memento Mori | Uncommon | attack | 1 | **B** | 额外伤害 +1;成长基数 +2 | Deal 9 damage.<br>Deals 5 additional damage for each card discarded this turn. |  |
| Noxious Fumes | Uncommon | power | 1 | **B** | poisonperturn +1(2→3,+50%) | At the start of your turn, apply 3 Poison to ALL enemies. | S |
| Outbreak | Uncommon | power | 1 | **B** | outbreak +4(11→15,+36%) | Every 3 times you apply Poison, deal 15 damage to ALL enemies. |  |
| Phantom Blades | Uncommon | power | 1 | **B** | phantomblades +3(9→12,+33%) | Shivs gain Retain.<br>The first Shiv you play each turn deals 12 additional damage. |  |
| Pinpoint | Uncommon | attack | 3 | **B** | 伤害 +4(15→19,+27%) | Deal 19 damage.<br>Costs 1 less  for each Skill played this turn. |  |
| Precise Cut | Uncommon | attack | 0 | **B** | 成长基数 +3 | (同基础) |  |
| Skewer | Uncommon | attack | X | **B** | 伤害 +3(8→11,+38%) | Deal 11 damage X times. |  |
| Strangle | Uncommon | attack | 1 | **B** | 伤害 +2(8→10,+25%);strangle +1(2→3,+50%) | Deal 10 damage.<br>Whenever you play a card this turn, the enemy loses 3 HP. |  |
| Adrenaline | Rare | skill | 0 | **S** | 能量 +1 | Gain .<br>Draw 2 cards. | S |
| Afterimage | Rare | power | 1 | **S** | 获得固有(Innate) | (同基础) | S |
| Bullet Time | Rare | skill | 3→2 | **S** | 费用 3→2 | (同基础) | B |
| Malaise | Rare | skill | X | **S** | X 效果 +1 | Enemy loses X+1 Strength. Apply X+1 Weak. | S |
| Master Planner | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) | S |
| Murder | Rare | attack | 3→2 | **S** | 费用 3→2 | (同基础) |  |
| Nightmare | Rare | skill | 3→2 | **S** | 费用 3→2 | (同基础) | S |
| Shadow Step | Rare | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Shadowmeld | Rare | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Tools of the Trade | Rare | power | 1→0 | **S** | 费用 1→0;打出立即生效一次 | (同基础) | S |
| Tracking | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) | S |
| Accelerant | Rare | power | 1 | **A** | accelerant +1(1→2,+100%) | Poison is triggered 2 additional times. | S |
| Assassinate | Rare | attack | 0 | **A** | 伤害 +3(10→13,+30%);易伤 1→2 | Deal 13 damage.<br>Apply 2 Vulnerable. |  |
| Blade of Ink | Rare | skill | 1 | **A** | 产出牌 +1 | Add 3 Inky Shivs into your Hand. |  |
| Burst | Rare | skill | 1 | **A** | 技能额外打出 +1 | This turn, your next 2 Skills are played an extra time. | S |
| Envenom | Rare | power | 2 | **A** | envenom +1(1→2,+100%) | Whenever an Attack deals unblocked damage, apply 2 Poison. | A |
| Knife Trap | Rare | skill | 2 | **A** | 打出前先升级目标牌 | Upgrade and play every Shiv in your Exhaust Pile on the enemy. |  |
| Sneaky | Rare | power | 2 | **A** | sneaky +1(1→2,+100%) | Whenever another player attacks an enemy, gain 2 Block. |  |
| Storm of Steel | Rare | skill | 1 | **A** | 产出升级为升级版 | Discard your Hand.<br>Add 1 Shiv+ into your Hand for each card discarded. |  |
| The Hunt | Rare | attack | 1 | **A** | 伤害 +5(10→15,+50%) | Deal 15 damage.<br>If Fatal, gain an additional card reward. |  |
| Abrasive | Rare | power | 3 | **B** | thorns +2(4→6,+50%) | Gain 1 Dexterity.<br>Gain 6 Thorns. |  |
| Corrosive Wave | Rare | skill | 1 | **B** | corrosivewave +1(2→3,+50%) | Whenever you draw a card this turn, apply 3 Poison to ALL enemies. | A |
| Echoing Slash | Rare | attack | 1 | **B** | 伤害 +3(10→13,+30%) | Deal 13 damage to ALL enemies.<br>Repeat this effect for each enemy killed. |  |
| Fan of Knives | Rare | power | 2 | **B** | 小刀 +1 | Shivs now hit ALL enemies.<br>Add 5 Shivs into your Hand. |  |
| Grand Finale | Rare | attack | 0 | **B** | 伤害 +15(60→75,+25%) | Can only be played if there are no cards in your Draw Pile. Deal 75 damage to ALL enemies. |  |
| Serpent Form | Rare | power | 3 | **B** | serpentform +2(4→6,+50%) | Whenever you play a card, deal 6 damage to a random enemy. |  |
| Wraith Form | Ancient | power | 3 | **S** | 无形 2→3 层,生存质变(社区共识最强敲位之一) | Gain 3 Intangible.<br>At the start of your turn, lose 1 Dexterity. | S |
| Suppress | Ancient | attack | 0 | **A** | 伤害 +6(11→17,+55%);虚弱 3→5 | Deal 17 damage.<br>Apply 5 Weak. | S |

### 故障机器人 Defect

| 卡牌 | 稀有度 | 类型 | 费用 | 敲位 | 升级变化 | 升级后效果 | Tier |
|---|---|---|---|---|---|---|---|
| Dualcast | Basic | skill | 1→0 | **S** | 费用 1→0 | (同基础) | D |
| Zap | Basic | skill | 1→0 | **S** | 费用 1→0 | (同基础) | D |
| Defend | Basic | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block. | D |
| Strike | Basic | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage. | D |
| Hologram | Common | skill | 1 | **S** | 移除消耗(Exhaust);格挡 +2(3→5,+67%) | Gain 5 Block.<br>Put a card from your Discard Pile into your Hand. |  |
| Hotfix | Common | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| TURBO | Common | skill | 0 | **S** | 能量 +1 | Gain .<br>Add a Void into your Discard Pile. |  |
| Ball Lightning | Common | attack | 1 | **A** | 伤害 +3(7→10,+43%) | Deal 10 damage.<br>Channel 1 Lightning. | B |
| Barrage | Common | attack | 1 | **A** | 伤害 +2(5→7,+40%) | Deal 7 damage for each Channeled Orb. | A |
| Beam Cell | Common | attack | 0 | **A** | 伤害 +1(3→4,+33%);易伤 1→2 | Deal 4 damage.<br>Apply 2 Vulnerable. | C |
| Boost Away | Common | skill | 0 | **A** | 格挡 +3(6→9,+50%) | Gain 9 Block.<br>Add a Dazed into your Discard Pile. |  |
| Charge Battery | Common | skill | 1 | **A** | 格挡 +3(7→10,+43%) | Gain 10 Block.<br>Next turn, gain . |  |
| Cold Snap | Common | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage.<br>Channel 1 Frost. | B |
| Compile Driver | Common | attack | 1 | **A** | 伤害 +3(7→10,+43%) | Deal 10 damage.<br>Draw 1 card for each unique Orb you have. |  |
| Coolheaded | Common | skill | 1 | **A** | 抽牌 +1 | Channel 1 Frost.<br>Draw 2 cards. |  |
| Focused Strike | Common | attack | 1 | **A** | 伤害 +2(9→11,+22%);focus +1(成长属性) | Deal 11 damage.<br>Gain 2 Focus this turn. |  |
| Go for the Eyes | Common | attack | 0 | **A** | 伤害 +1(3→4,+33%);虚弱 1→2 | Deal 4 damage.<br>If the enemy intends to attack, apply 2 Weak. |  |
| Leap | Common | skill | 1 | **A** | 格挡 +3(9→12,+33%) | Gain 12 Block. | C |
| Lightning Rod | Common | skill | 1 | **A** | 格挡 +3(4→7,+75%) | Gain 7 Block.<br>At the start of the next 2 turns, Channel 1 Lightning. |  |
| Sweeping Beam | Common | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage to ALL enemies.<br>Draw 1 card. |  |
| Claw | Common | attack | 0 | **B** | 伤害 +1(3→4,+33%);成长值 +1 | Deal 4 damage.<br>Increase the damage of ALL Claw cards by 3 this combat. | A |
| Gunk Up | Common | attack | 1 | **B** | 伤害 +1(4→5,+25%) | Deal 5 damage 3 times.<br>Add a Slimed into your Discard Pile. |  |
| Momentum Strike | Common | attack | 1 | **B** | 伤害 +3(10→13,+30%) | Deal 13 damage.<br>Reduce this card's cost to 0 . |  |
| Uproar | Common | attack | 2 | **B** | 伤害 +2(6→8,+33%) | Deal 8 damage twice.<br>Play a random Attack from your Draw Pile. |  |
| Chill | Uncommon | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Double Energy | Uncommon | skill | 1→0 | **S** | 费用 1→0 | (同基础) | B |
| Energy Surge | Uncommon | skill | 1 | **S** | 能量 +1 | ALL players gain . |  |
| Feral | Uncommon | power | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Fusion | Uncommon | skill | 1 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Scavenge | Uncommon | skill | 1 | **S** | 能量 +1 | Exhaust a card.<br>Next turn, gain . |  |
| Subroutine | Uncommon | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Synchronize | Uncommon | skill | 1 | **S** | 移除消耗(Exhaust) | (同基础) | B |
| Tempest | Uncommon | skill | X | **S** | X 效果 +1 | Channel X+1 Lightning. |  |
| White Noise | Uncommon | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Bulk Up | Uncommon | power | 2 | **A** | 力量 +1(成长属性);敏捷 +1(成长属性) | Lose 1 Orb Slot.<br>Gain 3 Strength.<br>Gain 3 Dexterity. |  |
| Capacitor | Uncommon | power | 1 | **A** | 重复次数 +1 | Gain 3 Orb Slots. |  |
| Chaos | Uncommon | skill | 1 | **A** | 重复次数 +1 | Channel 2 random Orbs. |  |
| Darkness | Uncommon | skill | 1 | **A** | 触发次数翻倍 | Channel 1 Dark.<br>Trigger the passive ability of all Dark Orbs twice. |  |
| Glacier | Uncommon | skill | 2 | **A** | 格挡 +3(6→9,+50%) | Gain 9 Block.<br>Channel 2 Frost. | S |
| Glasswork | Uncommon | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block.<br>Channel 1 Glass. |  |
| Loop | Uncommon | power | 1 | **A** | loop +1(1→2,+100%) | At the start of your turn, trigger the passive ability of your rightmost Orb 2 times. |  |
| Null | Uncommon | attack | 2 | **A** | 伤害 +3(10→13,+30%);虚弱 2→3 | Deal 13 damage.<br>Apply 3 Weak.<br>Channel 1 Dark. |  |
| Overclock | Uncommon | skill | 0 | **A** | 抽牌 +1 | Draw 3 cards.<br>Add a Burn into your Discard Pile. |  |
| Rocket Punch | Uncommon | attack | 2 | **A** | 抽牌 +1;伤害 +1(13→14,+8%) | Deal 14 damage.<br>Draw 2 cards.<br>Whenever you create a Status, reduce this card's cost to 0  until played. |  |
| Scrape | Uncommon | attack | 1 | **A** | 抽牌 +1;伤害 +3(7→10,+43%) | Deal 10 damage.<br>Draw 5 cards.<br>Discard all cards drawn this way that do not cost 0 . |  |
| Shadow Shield | Uncommon | skill | 2 | **A** | 格挡 +4(11→15,+36%) | Gain 15 Block.<br>Channel 1 Dark. |  |
| Skim | Uncommon | skill | 1 | **A** | 抽牌 +1 | Draw 4 cards. |  |
| Storm | Uncommon | power | 1 | **A** | storm +1(1→2,+100%) | Whenever you play a Power, Channel 2 Lightning. | A |
| Synthesis | Uncommon | attack | 2 | **A** | 伤害 +6(14→20,+43%) | Deal 20 damage.<br>The next Power you play costs 0 . |  |
| Tesla Coil | Uncommon | attack | 0 | **A** | 伤害 +1(3→4,+33%);触发次数翻倍 | Deal 4 damage.<br>Trigger all Lightning against the enemy twice. |  |
| Boot Sequence | Uncommon | skill | 0 | **B** | 格挡 +3(10→13,+30%) | Gain 13 Block. |  |
| Compact | Uncommon | skill | 1 | **B** | 格挡 +1(6→7,+17%) | Gain 7 Block.<br>Transform all Status cards in your Hand into Fuel+. |  |
| FTL | Uncommon | attack | 0 | **B** | 伤害 +1(5→6,+20%);playmax +1(3→4,+33%) | Deal 6 damage.<br>If you have played fewer than 4 cards this turn, draw 1 card. |  |
| Fight Through | Uncommon | skill | 1 | **B** | 格挡 +4(13→17,+31%) | Gain 17 Block.<br>Add 2 Wounds into your Discard Pile. |  |
| Hailstorm | Uncommon | power | 1 | **B** | hailstorm +2(6→8,+33%) | At the end of your turn, if you have Frost, deal 8 damage to ALL enemies. |  |
| Iteration | Uncommon | power | 1 | **B** | iteration +1(2→3,+50%) | The first time you draw a Status each turn, draw 3 cards. |  |
| Refract | Uncommon | attack | 3 | **B** | 伤害 +3(9→12,+33%) | Deal 12 damage twice.<br>Channel 2 Glass. |  |
| Smokestack | Uncommon | power | 1 | **B** | smokestack +2(5→7,+40%) | Whenever you create a Status, deal 7 damage to ALL enemies. |  |
| Sunder | Uncommon | attack | 3 | **B** | 伤害 +8(24→32,+33%) | Deal 32 damage.<br>If this kills an enemy, gain . | B |
| Thunder | Uncommon | power | 1 | **B** | thunder +2(6→8,+33%) | Whenever you Evoke Lightning, deal 8 damage to each enemy hit. |  |
| Creative AI | Rare | power | 3→2 | **S** | 费用 3→2;打出立即生效一次 | (同基础) | S |
| Echo Form | Rare | power | 3 | **S** | 移除虚无(Ethereal) | (同基础) |  |
| Ignition | Rare | skill | 1 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Machine Learning | Rare | power | 1 | **S** | 获得固有(Innate);打出立即生效一次 | (同基础) | S |
| Multi-Cast | Rare | skill | X | **S** | X 效果 +1 | Evoke your rightmost Orb X+1 times. |  |
| Rainbow | Rare | skill | 2 | **S** | 移除消耗(Exhaust) | (同基础) | A |
| Signal Boost | Rare | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Supercritical | Rare | skill | 0 | **S** | 能量 +2 | Gain . |  |
| Trash to Treasure | Rare | power | 1 | **S** | 获得固有(Innate) | (同基础) |  |
| Voltaic | Rare | skill | 3 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| All for One | Rare | attack | 2 | **A** | 伤害 +4(10→14,+40%) | Deal 14 damage.<br>Put ALL 0 cards from your Discard Pile into your Hand. |  |
| Buffer | Rare | power | 2 | **A** | 免伤次数 +1 | Prevent the next 2 times you would lose HP. | S |
| Consuming Shadow | Rare | power | 2 | **A** | 重复次数 +1 | Channel 3 Dark.<br>At the end of your turn, Evoke your leftmost Orb. |  |
| Defragment | Rare | power | 1 | **A** | focus +1(成长属性) | Gain 2 Focus. | S |
| Helix Drill | Rare | attack | 0 | **A** | 伤害 +2(3→5,+67%) | Deal 5 damage for each  previously spent this turn. |  |
| Modded | Rare | skill | 0 | **A** | 抽牌 +1 | Gain 1 Orb Slot.<br>Draw 2 cards. Increase this card's cost by 1. |  |
| Reboot | Rare | skill | 0 | **A** | 抽牌 +2 | Shuffle ALL your cards into your Draw Pile.<br>Draw 6 cards. |  |
| Shatter | Rare | attack | 1 | **A** | 伤害 +4(7→11,+57%) | Deal 11 damage to ALL enemies.<br>Evoke all of your Orbs twice. |  |
| Spinner | Rare | power | 1 | **A** | 打出立即生效一次 | Channel 1 Glass.<br>At the start of your turn, Channel 1 Glass. |  |
| Adaptive Strike | Rare | attack | 2 | **B** | 伤害 +5(18→23,+28%) | Deal 23 damage.<br>Add a 0 copy of this card into your Discard Pile. | C |
| Coolant | Rare | power | 1 | **B** | coolant +1(2→3,+50%) | At the start of your turn, gain 3 Block for each unique Orb you have. |  |
| Flak Cannon | Rare | attack | 2 | **B** | 伤害 +3(8→11,+38%) | Exhaust ALL your Status cards.<br>Deal 11 damage to a random enemy for each card Exhausted. |  |
| Genetic Algorithm | Rare | skill | 1 | **B** | 成长值 +1 | Gain 1 Block.<br>Permanently increase this card's Block by 4. | A |
| Hyperbeam | Rare | attack | 2 | **B** | 伤害 +8(28→36,+29%) | Deal 36 damage to ALL enemies.<br>Lose 3 Focus. | A |
| Ice Lance | Rare | attack | 3 | **B** | 伤害 +5(19→24,+26%) | Deal 24 damage.<br>Channel 3 Frost. |  |
| Meteor Strike | Rare | attack | 5 | **B** | 伤害 +6(24→30,+25%) | Deal 30 damage.<br>Channel 3 Plasma. |  |
| Quadcast | Ancient | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Biased Cognition | Ancient | power | 1 | **A** | focus +1(成长属性) | Gain 5 Focus.<br>At the start of your turn, lose 1 Focus. |  |

### 死灵缚者 Necrobinder

| 卡牌 | 稀有度 | 类型 | 费用 | 敲位 | 升级变化 | 升级后效果 | Tier |
|---|---|---|---|---|---|---|---|
| Defend | Basic | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block. | D |
| Strike | Basic | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage. | D |
| Bodyguard | Basic | skill | 1 | **B** | 召唤 +2 | Summon 7. |  |
| Unleash | Basic | attack | 1 | **B** | 成长基数 +3 | (同基础) | A |
| Graveblast | Common | attack | 1 | **S** | 移除消耗(Exhaust);伤害 +2(4→6,+50%) | Deal 6 damage.<br>Put a card from your Discard Pile into your Hand. | A |
| Invoke | Common | skill | 1 | **S** | 能量 +1;召唤 +1 | Next turn, Summon 3 and gain . |  |
| Wisp | Common | skill | 0 | **S** | 获得保留(Retain) | (同基础) | C |
| Defy | Common | skill | 1 | **A** | 格挡 +3(6→9,+50%) | Gain 9 Block.<br>Apply 1 Weak. |  |
| Drain Power | Common | attack | 1 | **A** | 产出牌 +1;伤害 +2(10→12,+20%) | Deal 12 damage.<br>Upgrade 3 random cards in your Discard Pile. | C |
| Fear | Common | attack | 1 | **A** | 伤害 +1(7→8,+14%);易伤 1→2 | Deal 8 damage.<br>Apply 2 Vulnerable. | C |
| Grave Warden | Common | skill | 1 | **A** | 格挡 +3(8→11,+38%) | Gain 11 Block.<br>Add a Soul into your Draw Pile. | B |
| Negative Pulse | Common | skill | 1 | **A** | 格挡 +1(5→6,+20%);死灵 7→11 | Gain 6 Block.<br>Apply 11 Doom to ALL enemies. | A |
| Reave | Common | attack | 1 | **A** | 伤害 +2(9→11,+22%);产出升级为升级版 | Deal 11 damage.<br>Add a Soul+ into your Draw Pile. |  |
| Scourge | Common | skill | 1 | **A** | 抽牌 +1;死灵 13→16 | Apply 16 Doom.<br>Draw 2 cards. | A |
| Afterlife | Common | skill | 1 | **B** | 召唤 +3 | Summon 9. |  |
| Blight Strike | Common | attack | 1 | **B** | 伤害 +2(8→10,+25%) | Deal 10 damage.<br>Apply Doom equal to damage dealt. | A |
| Defile | Common | attack | 1 | **B** | 伤害 +4(13→17,+31%) | Deal 17 damage. | B |
| Flatten | Common | attack | 2 | **B** | Osty 伤害 +4 | Osty deals 16 damage.<br>This card costs 0  if Osty has attacked this turn. |  |
| Poke | Common | attack | 0 | **B** | Osty 伤害 +3 | Osty deals 9 damage. |  |
| Pull Aggro | Common | skill | 2 | **B** | 格挡 +2(7→9,+29%);召唤 +1 | Summon 5.<br>Gain 9 Block. | B |
| Reap | Common | attack | 3 | **B** | 伤害 +6(27→33,+22%) | Deal 33 damage. | B |
| Sculpting Strike | Common | attack | 1 | **B** | 伤害 +3(9→12,+33%) | Deal 12 damage.<br>Add Ethereal to a card in your Hand. | B |
| Snap | Common | attack | 1 | **B** | Osty 伤害 +3 | Osty deals 10 damage.<br>Add Retain to a card in your Hand. |  |
| Sow | Common | attack | 1 | **B** | 伤害 +3(8→11,+38%) | Deal 11 damage to ALL enemies. |  |
| Borrowed Time | Uncommon | skill | 1 | **S** | 能量 +2 | Gain .<br>Cards cost an additional  this turn. |  |
| Delay | Uncommon | skill | 2 | **S** | 能量 +1;格挡 +2(11→13,+18%) | Gain 13 Block.<br>Next turn,<br>gain . |  |
| Dredge | Uncommon | skill | 1 | **S** | 获得保留(Retain) | (同基础) |  |
| Pagestorm | Uncommon | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Bone Shards | Uncommon | attack | 1 | **A** | 格挡 +3(9→12,+33%);Osty 伤害 +3 | If Osty is alive, he deals 12 damage to ALL enemies and you gain 12 Block.<br>Osty dies. | D |
| Capture Spirit | Uncommon | skill | 1 | **A** | 抽牌 +1;伤害 +1(3→4,+33%) | Enemy loses 4 HP.<br>Add 4 Souls into your Draw Pile. |  |
| Deathbringer | Uncommon | skill | 2 | **A** | 死灵 21→26 | Apply 26 Doom and 1 Weak to ALL enemies. | A |
| Dirge | Uncommon | skill | X | **A** | 召唤 +1;产出升级为升级版 | Summon 4 X times.<br>Add X Souls+ into your Draw Pile. |  |
| Friendship | Uncommon | power | 1 | **A** | 副作用降低 | Lose 1 Strength.<br>Gain  at the start of each turn. | A |
| High Five | Uncommon | attack | 2 | **A** | 易伤 2→3;Osty 伤害 +2 | Osty deals 13 damage<br>and applies 3 Vulnerable<br>to ALL enemies. |  |
| Parse | Uncommon | skill | 1 | **A** | 抽牌 +1 | Draw 4 cards. |  |
| Pull from Below | Uncommon | attack | 1 | **A** | 伤害 +2(5→7,+40%) | Deal 7 damage for each Ethereal card played this combat. |  |
| Shroud | Uncommon | power | 1 | **A** | 格挡 +1(2→3,+50%) | Whenever you apply Doom, gain 3 Block. |  |
| Bury | Uncommon | attack | 4 | **B** | 伤害 +11(52→63,+21%) | Deal 63 damage. |  |
| Calcify | Uncommon | power | 1 | **B** | calcify +2(4→6,+50%) | Osty's attacks deal 6 additional damage. |  |
| Cleanse | Uncommon | skill | 1 | **B** | 召唤 +2 | Summon 5.<br>Exhaust 1 card from your Draw Pile. |  |
| Countdown | Uncommon | power | 1 | **B** | countdown +3(6→9,+50%) | At the start of your turn, apply 9 Doom to a random enemy. | S |
| Danse Macabre | Uncommon | power | 1 | **B** | dansemacabre +2(4→6,+50%) | Whenever you play a card that costs  or more, gain 6 Block. |  |
| Death March | Uncommon | attack | 1 | **B** | 额外伤害 +2;成长基数 +1 | Deal 8 damage.<br>Deals 6 additional damage for each card drawn during your turn. |  |
| Death's Door | Uncommon | skill | 1 | **B** | 格挡 +1(6→7,+17%) | Gain 7 Block.<br>If you applied Doom this turn, gain Block 2 additional times. | S |
| Debilitate | Uncommon | attack | 1 | **B** | 伤害 +2(10→12,+20%);debilitate +1(2→3,+50%) | Deal 12 damage.<br>Vulnerable and Weak are twice as effective against the enemy for the next 3 turns. |  |
| Enfeebling Touch | Uncommon | skill | 1 | **B** | 力量削减 +3 | Enemy loses 11 Strength this turn. | A |
| Fetch | Uncommon | attack | 0 | **B** | Osty 伤害 +3 | Osty deals 6 damage.<br>If this is the first time this card has been played this turn, draw 1 card. |  |
| Haunt | Uncommon | power | 1 | **B** | hploss +2(6→8,+33%) | Whenever you play a Soul, a random enemy loses 8 HP. |  |
| Legion of Bone | Uncommon | skill | 2 | **B** | 召唤 +2 | ALL players Summon 8. |  |
| Lethality | Uncommon | power | 1 | **B** | lethality +25(50→75,+50%) | The first Attack each turn deals 75% additional damage. |  |
| Melancholy | Uncommon | skill | 3 | **B** | 格挡 +4(13→17,+31%) | Gain 17 Block.<br>Reduce this card's cost by  whenever ANYONE dies. |  |
| No Escape | Uncommon | skill | 1 | **B** | 成长基数 +5 | Apply 15 Doom, plus an additional 5 Doom for every 10 Doom already on this enemy. | A |
| Putrefy | Uncommon | skill | 1 | **B** |  +1(2→3,+50%) | Apply 3 Weak.<br>Apply 3 Vulnerable. | A |
| Rattle | Uncommon | attack | 1 | **B** | Osty 伤害 +2 | Osty deals 9 damage.<br>Hits an additional time for each other time he has attacked this turn. |  |
| Right Hand Hand | Uncommon | attack | 0 | **B** | Osty 伤害 +2 | Osty deals 6 damage.<br>Whenever you play a card that costs  or more, return this to your Hand from the Discard Pile. |  |
| Severance | Uncommon | attack | 2 | **B** | 伤害 +5(13→18,+38%) | Deal 18 damage.<br>Add a Soul into your Draw Pile, Hand, and Discard Pile. | A |
| Sic 'Em | Uncommon | attack | 1 | **B** | Osty 伤害 +1;sicem +1(3→4,+33%) | Osty deals 6 damage.<br>Whenever Osty hits this enemy this turn, Summon 4. | B |
| Sleight of Flesh | Uncommon | power | 2 | **B** | sleightofflesh +4(9→13,+44%) | Whenever you apply a debuff to an enemy, they take 13 damage. |  |
| Spur | Uncommon | skill | 1 | **B** | 召唤 +2;heal +2(5→7,+40%) | Summon 5.<br>Osty heals 7 HP. |  |
| Veilpiercer | Uncommon | attack | 1 | **B** | 伤害 +3(10→13,+30%) | Deal 13 damage.<br>The next Ethereal card you play costs 0 . | A |
| Banshee's Cry | Rare | attack | 9→7 | **S** | 费用 9→7 | (同基础) | A |
| Call of the Void | Rare | power | 1 | **S** | 获得固有(Innate);打出立即生效一次 | (同基础) |  |
| Demesne | Rare | power | 3→2 | **S** | 费用 3→2;打出立即生效一次 | (同基础) |  |
| Eidolon | Rare | skill | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Misery | Rare | attack | 0 | **S** | 获得保留(Retain);伤害 +2(7→9,+29%) | Deal 9 damage.<br>Apply any debuffs on the enemy to ALL other enemies. | A |
| Neurosurge | Rare | power | 0 | **S** | 能量 +1 | Gain .<br>Draw 2 cards.<br>At the start of your turn, apply 3 Doom to yourself. | S |
| Reaper Form | Rare | power | 3 | **S** | 获得保留(Retain) | (同基础) |  |
| Sacrifice | Rare | skill | 1→0 | **S** | 费用 1→0 | (同基础) | A |
| Seance | Rare | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Sentry Mode | Rare | power | 2→1 | **S** | 费用 2→1;打出立即生效一次 | (同基础) |  |
| Time's Up | Rare | attack | 2 | **S** | 获得保留(Retain) | (同基础) | S |
| Transfigure | Rare | skill | 1 | **S** | 移除消耗(Exhaust) | (同基础) | S |
| Devour Life | Rare | power | 1 | **A** | devourlife +1(1→2,+100%) | Whenever you play a Soul, Summon 2. |  |
| End of Days | Rare | skill | 3 | **A** | 死灵 29→37 | Apply 37 Doom to ALL enemies.<br>Kill enemies with at least as much Doom as HP. |  |
| Glimpse Beyond | Rare | skill | 1 | **A** | 抽牌 +1 | ALL players add 4 Souls into their Draw Pile. |  |
| Eradicate | Rare | attack | X | **B** | 伤害 +3(11→14,+27%) | Deal 14 damage X times. |  |
| Hang | Rare | attack | 1 | **B** | 伤害 +3(10→13,+30%) | Deal 13 damage.<br>Double the damage ALL Hang cards deal to this enemy. |  |
| Necro Mastery | Rare | power | 2 | **B** | 召唤 +3 | Summon 8.<br>Whenever Osty loses HP,<br>ALL enemies lose that much HP as well. |  |
| Oblivion | Rare | skill | 0 | **B** | 死灵 3→4 | Whenever you play a card this turn, apply 4 Doom to the enemy. | A |
| Reanimate | Rare | skill | 3 | **B** | 召唤 +5 | Summon 25. |  |
| Shared Fate | Rare | skill | 0 | **B** | enemystrengthloss +1(2→3,+50%) | Lose 2 Strength.<br>Enemy loses 3 Strength. |  |
| Soul Storm | Rare | attack | 1 | **B** | 额外伤害 +1 | Deal 9 damage.<br>Deals 3 additional damage for each Soul in your Exhaust Pile. |  |
| Spirit of Ash | Rare | power | 1 | **B** | blockonexhaust +1(4→5,+25%) | Whenever you play an Ethereal card, gain 5 Block. |  |
| Squeeze | Rare | attack | 3 | **B** | 额外伤害 +1;成长基数 +5 | Osty deals 25 damage.<br>Deals 6 additional damage for ALL your other Osty Attacks. |  |
| The Scythe | Rare | attack | 2 | **B** | 成长值 +1 | Deal 13 damage.<br>Permanently increase this card's damage by 5. |  |
| Undeath | Rare | skill | 0 | **B** | 格挡 +2(7→9,+29%) | Gain 9 Block.<br>Add a copy of this card into your Discard Pile. |  |
| Forbidden Grimoire | Ancient | power | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Protector | Ancient | attack | 1→0 | **S** | 费用 1→0;成长基数 +5 | (同基础) | A |

### 执政官 Regent

| 卡牌 | 稀有度 | 类型 | 费用 | 敲位 | 升级变化 | 升级后效果 | Tier |
|---|---|---|---|---|---|---|---|
| Defend | Basic | skill | 1 | **A** | 格挡 +3(5→8,+60%) | Gain 8 Block. |  |
| Falling Star | Basic | attack | 0 | **A** | 伤害 +4(8→12,+50%) | Deal 12 damage.<br>Apply 1 Weak.<br>Apply 1 Vulnerable. |  |
| Strike | Basic | attack | 1 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage. |  |
| Venerate | Basic | skill | 1 | **B** | 星辰 +1 | Gain . |  |
| Know Thy Place | Common | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) | B |
| BEGONE! | Common | skill | 1 | **A** | 产出升级为升级版 | Choose a card in your Hand to Transform into Minion Strike+. | A |
| Celestial Might | Common | attack | 2 | **A** | 重复次数 +1 | Deal 6 damage 4 times. | C |
| Cloak of Stars | Common | skill | 0 | **A** | 格挡 +3(7→10,+43%) | Gain 10 Block. | B |
| Cosmic Indifference | Common | skill | 1 | **A** | 格挡 +3(6→9,+50%) | Gain 9 Block.<br>Put a card from your Discard Pile on top of your Draw Pile. |  |
| Gather Light | Common | skill | 1 | **A** | 格挡 +3(8→11,+38%) | Gain 11 Block.<br>Gain . | B |
| Guiding Star | Common | attack | 1 | **A** | 抽牌 +1;伤害 +1(12→13,+8%) | Deal 13 damage.<br>Draw 3 cards. | A |
| Photon Cut | Common | attack | 1 | **A** | 抽牌 +1;伤害 +3(10→13,+30%) | Deal 13 damage.<br>Draw 2 cards.<br>Put 1 card from your Hand on top of your Draw Pile. | B |
| Astral Pulse | Common | attack | 0 | **B** | 伤害 +2(6→8,+33%) | Deal 8 damage to ALL enemies twice. | B |
| Collision Course | Common | attack | 0 | **B** | 伤害 +4(11→15,+36%) | Deal 15 damage.<br>Add a Debris into your Hand. | C |
| Crescent Spear | Common | attack | 1 | **B** | 额外伤害 +1 | Deal 8 damage.<br>Deals 3 additional damage for ALL your cards that have a  cost. | D |
| Crush Under | Common | attack | 1 | **B** | 伤害 +1(7→8,+14%);力量削减 +1 | Deal 8 damage to ALL enemies. All enemies lose 2 Strength this turn. | B |
| Glitterstream | Common | skill | 2 | **B** | 格挡 +2(11→13,+18%);blocknextturn +2(5→7,+40%) | Gain 13 Block.<br>Next turn, gain 7 Block. | B |
| Glow | Common | skill | 1 | **B** | 星辰 +1 | Gain .<br>Draw 1 card.<br>Next turn, draw 1 card. | S |
| Hidden Cache | Common | skill | 1 | **B** | 下回合星辰 +1 | Gain .<br>Next turn, gain . | B |
| Patter | Common | skill | 1 | **B** | 格挡 +2(8→10,+25%);vigor +1(2→3,+50%) | Gain 10 Block.<br>Gain 3 Vigor. | C |
| Refine Blade | Common | skill | 1 | **B** | 锻造 +4 | Forge 13.<br>Next turn, gain . | D |
| Solar Strike | Common | attack | 1 | **B** | 伤害 +1(9→10,+11%);星辰 +1 | Deal 10 damage.<br>Gain . | B |
| Spoils of Battle | Common | skill | 1 | **B** | 锻造 +3 | Forge 8.<br>Draw 2 cards. | D |
| Wrought in War | Common | attack | 1 | **B** | 伤害 +2(7→9,+29%);锻造 +2 | Deal 9 damage.<br>Forge 9. | C |
| Alignment | Uncommon | skill | 0 | **S** | 能量 +1 | Gain . | C |
| Hegemony | Uncommon | attack | 2 | **S** | 能量 +1;伤害 +3(15→18,+20%) | Deal 18 damage.<br>Next turn, gain . | B |
| Monologue | Uncommon | skill | 0 | **S** | 获得保留(Retain) | (同基础) | D |
| Orbit | Uncommon | power | 2→1 | **S** | 费用 2→1 | (同基础) | C |
| Royal Gamble | Uncommon | skill | 0 | **S** | 获得保留(Retain) | (同基础) | A |
| Spectrum Shift | Uncommon | power | 2→1 | **S** | 费用 2→1;打出立即生效一次 | (同基础) | C |
| CHARGE!! | Uncommon | skill | 1 | **A** | 产物变为升级版随从牌 | Choose 2 cards in your Draw Pile to Transform into<br>Minion Dive Bombs+. | A |
| Glimmer | Uncommon | skill | 1 | **A** | 抽牌 +1 | Draw 4 cards.<br>Put 1 card from your Hand on top of your Draw Pile. | B |
| Largesse | Uncommon | skill | 0 | **A** | 产出升级为升级版 | Another player adds 1 random Upgraded Colorless card to their Hand. |  |
| Manifest Authority | Uncommon | skill | 1 | **A** | 格挡 +1(7→8,+14%);产出升级为升级版 | Gain 8 Block.<br>Add 1 random Upgraded Colorless card into your Hand. | C |
| Pale Blue Dot | Uncommon | power | 1 | **A** | 产出牌 +1 | If you play 5 or more cards in a turn, draw 2 cards at the start of your next turn. | D |
| Particle Wall | Uncommon | skill | 0 | **A** | 格挡 +3(9→12,+33%) | Gain 12 Block.<br>Return this card to your Hand. | A |
| Pillar of Creation | Uncommon | power | 1 | **A** | 格挡 +1(3→4,+33%) | Whenever you create a card, gain 4 Block. | C |
| Prophesize | Uncommon | skill | 2 | **A** | 抽牌 +3 | Draw 9 cards. | D |
| Quasar | Uncommon | skill | 0 | **A** | 产出升级为升级版 | Choose 1 of 3 random Upgraded Colorless cards to add into your Hand. | D |
| Reflect | Uncommon | skill | 1 | **A** | 格挡 +5(15→20,+33%) | Gain 20 Block.<br>Blocked attack damage is reflected to your attacker this turn. | S |
| Resonance | Uncommon | skill | 1 | **A** | strength +1(成长属性) | Gain 2 Strength. ALL enemies lose 1 Strength. | C |
| Stardust | Uncommon | attack | 0 | **A** | 伤害 +2(5→7,+40%) | Deal 7 damage to a random enemy X times. | D |
| Black Hole | Uncommon | power | 1 | **B** | blackhole +1(3→4,+33%) | Whenever you spend or gain , deal 4 damage to ALL enemies. | C |
| Bulwark | Uncommon | skill | 2 | **B** | 格挡 +3(12→15,+25%);锻造 +3 | Gain 15 Block.<br>Forge 13. | B |
| Child of the Stars | Uncommon | power | 1 | **B** | blockforstars +1(2→3,+50%) | Whenever you spend , gain 3 Block for each  spent. | S |
| Conqueror | Uncommon | skill | 1 | **B** | 锻造 +2 | Forge 5.<br>Sovereign Blade deals double damage to the enemy this turn. | D |
| Convergence | Uncommon | skill | 1 | **B** | 星辰 +1 | Next turn,<br>gain  and .<br>Retain your Hand this turn. | S |
| Devastate | Uncommon | attack | 1 | **B** | 伤害 +10(30→40,+33%) | Deal 40 damage. | C |
| Furnace | Uncommon | power | 1 | **B** | 锻造 +2 | At the start of your turn, Forge 7. | C |
| Gamma Blast | Uncommon | attack | 0 | **B** | 伤害 +5(13→18,+38%) | Deal 18 damage.<br>Apply 2 Weak.<br>Apply 2 Vulnerable. | A |
| Kingly Kick | Uncommon | attack | 4 | **B** | 伤害 +8(27→35,+30%) | Deal 35 damage.<br>Whenever you draw this card, reduce its cost by 1. | C |
| Kingly Punch | Uncommon | attack | 1 | **B** | 伤害 +2(8→10,+25%);成长值 +2 | Deal 10 damage.<br>Whenever you draw this card, increase its damage by 6 this combat. | D |
| Knockout Blow | Uncommon | attack | 3 | **B** | 伤害 +8(30→38,+27%) | Deal 38 damage.<br>If this kills an enemy, gain . | B |
| Lunar Blast | Uncommon | attack | 0 | **B** | 伤害 +1(4→5,+25%) | Deal 5 damage for each Skill already played this turn. | C |
| Parry | Uncommon | power | 1 | **B** | parry +4(10→14,+40%) | Sovereign Blade now gains 14 Block. | C |
| Radiate | Uncommon | attack | 0 | **B** | 伤害 +1(3→4,+33%) | Deal 4 damage to ALL enemies for each  gained this turn. | B |
| Shining Strike | Uncommon | attack | 1 | **B** | 伤害 +3(8→11,+38%) | Deal 11 damage.<br>Gain .<br>Put this card on top of your Draw Pile. | A |
| Summon Forth | Uncommon | skill | 1 | **B** | 锻造 +3 | Put Sovereign Blade into your Hand from anywhere.<br>Forge 11. | C |
| Supermassive | Uncommon | attack | 1 | **B** | 额外伤害 +1 | Deal 5 damage.<br>Deals 4 additional damage for each card you created this combat. | C |
| Terraforming | Uncommon | skill | 1 | **B** | vigor +2(6→8,+33%) | Gain 8 Vigor. | D |
| Arsenal | Rare | power | 1 | **S** | 获得固有(Innate) | (同基础) | D |
| Big Bang | Rare | skill | 0 | **S** | 获得固有(Innate) | (同基础) | S |
| Hammer Time | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Monarch's Gaze | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) |  |
| Seven Stars | Rare | attack | 2→1 | **S** | 费用 2→1 | (同基础) | B |
| Sword Sage | Rare | power | 2→1 | **S** | 费用 2→1 | (同基础) | D |
| Tyranny | Rare | power | 1 | **S** | 获得固有(Innate);打出立即生效一次 | (同基础) | D |
| Void Form | Rare | power | 3 | **S** | 移除虚无(Ethereal) | (同基础) | S |
| Beat into Shape | Rare | attack | 1 | **A** | 伤害 +2(5→7,+40%);成长基数 +2;calculationextra +2(5→7,+40%) | Deal 7 damage.<br>Forge X.<br>Forges an additional 7 for every other time you've hit the enemy this turn. | D |
| Bundle of Joy | Rare | skill | 1 | **A** | 产出牌 +1 | Add 4 random Colorless cards into your Hand. | D |
| Decisions, Decisions | Rare | skill | 0 | **A** | 抽牌 +2 | Draw 5 cards.<br>Choose a Skill in your Hand and play it 3 times. | C |
| Foregone Conclusion | Rare | skill | 1 | **A** | 抽牌 +1 | Next turn, put 3 cards from your Draw Pile into your Hand. | S |
| GUARDS!!! | Rare | skill | 2 | **A** | 产出升级为升级版 | Transform any number of cards in your Hand into Minion Sacrifice+. | S |
| Make It So | Rare | attack | 0 | **A** | 伤害 +3(6→9,+50%) | Deal 9 damage.<br>Every 3 Skills you play in a turn, put this into your Hand. | C |
| Bombardment | Rare | attack | 3 | **B** | 伤害 +6(18→24,+33%) | Deal 24 damage.<br>At the start of your turn, if this is in your Exhaust Pile, play it. | A |
| Comet | Rare | attack | 0 | **B** | 伤害 +11(33→44,+33%) | Deal 44 damage.<br>Apply 3 Weak.<br>Apply 3 Vulnerable. | S |
| Crash Landing | Rare | attack | 1 | **B** | 伤害 +5(21→26,+24%) | Deal 26 damage to ALL enemies.<br>Fill your Hand with Debris. | D |
| Dying Star | Rare | attack | 1 | **B** | 伤害 +2(9→11,+22%);力量削减 +2 | Deal 11 damage to ALL enemies. ALL enemies lose 11 Strength this turn. | C |
| Genesis | Rare | power | 2 | **B** | 每回合星辰 +1 | At the start of your turn, gain . | A |
| Heavenly Drill | Rare | attack | X | **B** | 伤害 +2(8→10,+25%) | Deal 10 damage X times.<br>Double X if it's 4 or more. | D |
| Heirloom Hammer | Rare | attack | 2 | **B** | 伤害 +5(20→25,+25%) | Deal 25 damage.<br>Choose a Colorless card in your Hand. Add a copy of that card into your Hand. | D |
| I Am Invincible | Rare | skill | 1 | **B** | 格挡 +3(10→13,+30%) | Gain 13 Block.<br>At the end of your turn, if this is on top of your Draw Pile, play it. | C |
| Neutron Aegis | Rare | power | 1 | **B** | plating +3(8→11,+38%) | Gain 11 Plating. | C |
| Royalties | Rare | power | 1 | **B** | gold +10(30→40,+33%) | At the end of combat, gain 40 Gold. | A |
| Seeking Edge | Rare | power | 1 | **B** | 锻造 +4 | Forge 11.<br>Sovereign Blade now deals damage to ALL enemies. |  |
| The Smith | Rare | skill | 1 | **B** | 锻造 +10 | Forge 40. | D |
| The Sealed Throne | Ancient | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Meteor Shower | Ancient | attack | 0 | **A** | 伤害 +7(14→21,+50%) | Deal 21 damage to ALL enemies.<br>Apply 2 Weak and Vulnerable to ALL enemies. |  |

### 无色 Colorless

| 卡牌 | 稀有度 | 类型 | 费用 | 敲位 | 升级变化 | 升级后效果 | Tier |
|---|---|---|---|---|---|---|---|
| Automation | Uncommon | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Believe in You | Uncommon | skill | 0 | **S** | 能量 +1 | Another player gains . |  |
| Discovery | Uncommon | skill | 1 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Mind Blast | Uncommon | attack | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Production | Uncommon | skill | 0 | **S** | 能量 +1 | Gain . |  |
| Prolong | Uncommon | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Restlessness | Uncommon | skill | 0 | **S** | 能量 +1;产出牌 +1 | If your Hand is empty, draw 3 cards and gain . |  |
| Stratagem | Uncommon | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Thinking Ahead | Uncommon | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Catastrophe | Uncommon | skill | 2 | **A** | 抽牌 +1 | Play 3 random cards from your Draw Pile. |  |
| Coordinate | Uncommon | skill | 1 | **A** | 力量 +3(成长属性) | Give another player 8 Strength this turn. |  |
| Finesse | Uncommon | skill | 0 | **A** | 格挡 +3(4→7,+75%) | Gain 7 Block.<br>Draw 1 card. |  |
| Flash of Steel | Uncommon | attack | 0 | **A** | 伤害 +3(5→8,+60%) | Deal 8 damage.<br>Draw 1 card. |  |
| Huddle Up | Uncommon | skill | 1 | **A** | 产出牌 +1 | ALL players draw 3 cards. |  |
| Impatience | Uncommon | skill | 0 | **A** | 产出牌 +1 | If you have no Attacks in your Hand, draw 3 cards. |  |
| Intercept | Uncommon | skill | 1 | **A** | 格挡 +4(9→13,+44%) | Gain 13 Block.<br>Redirect all incoming attacks that would be dealt to another player this turn to you. |  |
| Jack of All Trades | Uncommon | skill | 0 | **A** | 产出牌 +1 | Add 2 random Colorless cards into your Hand. |  |
| Lift | Uncommon | skill | 1 | **A** | 格挡 +5(11→16,+45%) | Give another player 16 Block. |  |
| Panic Button | Uncommon | skill | 0 | **A** | 格挡 +10(30→40,+33%) | Gain 40 Block.<br>You cannot gain Block from cards for 2 turns. |  |
| Prowess | Uncommon | power | 1 | **A** | 力量 +1(成长属性);敏捷 +1(成长属性) | Gain 2 Strength.<br>Gain 2 Dexterity. |  |
| Purity | Uncommon | skill | 0 | **A** | 产出牌 +2 | Exhaust up to 5 cards in your Hand. |  |
| Splash | Uncommon | skill | 1 | **A** | 产出升级为升级版 | Choose 1 of 3 random Upgraded Attacks from another character to add into your Hand. It's free to play this turn. |  |
| Ultimate Defend | Uncommon | skill | 1 | **A** | 格挡 +4(11→15,+36%) | Gain 15 Block. |  |
| Ultimate Strike | Uncommon | attack | 1 | **A** | 伤害 +6(14→20,+43%) | Deal 20 damage. |  |
| Volley | Uncommon | attack | X | **A** | 伤害 +4(10→14,+40%) | Deal 14 damage to a random enemy X times. |  |
| Dark Shackles | Uncommon | skill | 0 | **B** | 力量削减 +6 | Enemy loses 15 Strength this turn. |  |
| Dramatic Entrance | Uncommon | attack | 0 | **B** | 伤害 +4(11→15,+36%) | Deal 15 damage to ALL enemies. |  |
| Equilibrium | Uncommon | skill | 2 | **B** | 格挡 +3(13→16,+23%) | Gain 16 Block.<br>Retain your Hand this turn. |  |
| Fasten | Uncommon | power | 1 | **B** | extrablock +2(4→6,+50%) | Gain an additional 6 Block from Defend cards. |  |
| Fisticuffs | Uncommon | attack | 1 | **B** | 伤害 +2(7→9,+29%) | Deal 9 damage.<br>Gain Block equal to damage dealt. |  |
| Gang Up | Uncommon | attack | 1 | **B** | 额外伤害 +2 | Deal 5 damage.<br>Deals 7 additional damage for each time another player has attacked the enemy this turn. |  |
| Omnislice | Uncommon | attack | 0 | **B** | 伤害 +3(8→11,+38%) | Deal 11 damage.<br>Damage ALL other enemies equal to the damage dealt. |  |
| Panache | Uncommon | power | 0 | **B** | panachedamage +4(10→14,+40%) | Every time you play 5 cards in a single turn, deal 14 damage to ALL enemies. |  |
| Prep Time | Uncommon | power | 1 | **B** | preptime +2(4→6,+50%) | At the start of your turn, gain 6 Vigor. |  |
| Seeker Strike | Uncommon | attack | 1 | **B** | 伤害 +3(9→12,+33%) | Deal 12 damage.<br>Choose 1 of 3 cards in your Draw Pile to add into your Hand. |  |
| Shockwave | Uncommon | skill | 2 | **B** |  +2(3→5,+67%) | Apply 5 Weak and Vulnerable to ALL enemies. |  |
| Tag Team | Uncommon | attack | 2 | **B** | 伤害 +4(11→15,+36%) | Deal 15 damage.<br>The next Attack another player plays on the enemy is played an extra time. |  |
| The Bomb | Uncommon | skill | 2 | **B** | bombdamage +10(40→50,+25%) | At the end of 3 turns, deal 50 damage to ALL enemies. |  |
| Thrumming Hatchet | Uncommon | attack | 1 | **B** | 伤害 +3(11→14,+27%) | Deal 14 damage.<br>At the start of your next turn, return this to your Hand. |  |
| Alchemize | Rare | skill | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Anointed | Rare | skill | 1 | **S** | 获得保留(Retain) | (同基础) |  |
| Beacon of Hope | Rare | power | 1 | **S** | 获得固有(Innate) | (同基础) |  |
| Calamity | Rare | power | 3→2 | **S** | 费用 3→2 | (同基础) |  |
| Entropy | Rare | power | 1 | **S** | 获得固有(Innate);打出立即生效一次 | (同基础) |  |
| Gold Axe | Rare | attack | 1 | **S** | 获得保留(Retain) | (同基础) |  |
| Mayhem | Rare | power | 2→1 | **S** | 费用 2→1;打出立即生效一次 | (同基础) |  |
| Mimic | Rare | skill | 1 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Nostalgia | Rare | power | 1→0 | **S** | 费用 1→0 | (同基础) |  |
| Scrawl | Rare | skill | 1 | **S** | 获得保留(Retain) | (同基础) |  |
| Secret Technique | Rare | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Secret Weapon | Rare | skill | 0 | **S** | 移除消耗(Exhaust) | (同基础) |  |
| Beat Down | Rare | skill | 3 | **A** | 产出牌 +1 | Play 4 random Attacks from your Discard Pile. |  |
| Hidden Gem | Rare | skill | 1 | **A** | 赋予 Replay 关键词 | A random card without Replay in your Draw Pile gains Replay 3. |  |
| Jackpot | Rare | attack | 3 | **A** | 伤害 +5(25→30,+20%);产出升级为升级版 | Deal 30 damage.<br>Add 3 random Upgraded 0 cards into your Hand. |  |
| Knockdown | Rare | attack | 3 | **A** | 伤害 +4(10→14,+40%);knockdown +1(2→3,+50%) | Deal 14 damage.<br>The enemy takes triple damage from other players this turn. |  |
| Master of Strategy | Rare | skill | 0 | **A** | 抽牌 +1 | Draw 4 cards. |  |
| Rally | Rare | skill | 2 | **A** | 格挡 +5(12→17,+42%) | ALL players gain 17 Block. |  |
| Rolling Boulder | Rare | power | 3 | **A** | rollingboulder +5(5→10,+100%) | At the start of your turn, deal 10 damage to ALL enemies and increase this damage by 5. |  |
| The Gambit | Rare | skill | 0 | **A** | 格挡 +25(50→75,+50%) | Gain 75 Block.<br>If you take unblocked attack damage this combat, die. |  |
| Bolas | Rare | attack | 0 | **B** | 伤害 +1(3→4,+33%) | Deal 4 damage.<br>At the start of your next turn, return this to your Hand. |  |
| Eternal Armor | Rare | power | 3 | **B** | plating +3(9→12,+33%) | Gain 12 Plating. |  |
| Hand of Greed | Rare | attack | 2 | **B** | 伤害 +5(20→25,+25%);gold +5(20→25,+25%) | Deal 25 damage.<br>If Fatal, gain 25 Gold. |  |
| Rend | Rare | attack | 2 | **B** | 额外伤害 +3;成长基数 +3 | Deal 15 damage.<br>Deals 8 additional damage for each unique debuff on the enemy. |  |
| Salvo | Rare | attack | 1 | **B** | 伤害 +4(12→16,+33%) | Deal 16 damage.<br>Retain your Hand this turn. |  |

