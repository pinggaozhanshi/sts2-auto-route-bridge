# Combat Mechanics Notes

本文件记录本地算法目前采用的战斗机制。STS2 机制仍可能变动，bridge 接入真实运行时后应优先以游戏内最终字段为准。

## 已纳入算法

- Strength：攻击每段伤害先加力量。
- Weak：攻击伤害乘 `0.75`，向下取整。
- Vulnerable：受到攻击伤害乘 `1.5`，向下取整。
- Dexterity：从卡牌获得格挡时加敏捷。
- Frail：从卡牌获得格挡乘 `0.75`，向下取整。
- Multi-hit：支持 `hits` 字段和简单文本解析，每段单独吃力量/虚弱/易伤。
- Enemy kill prevention：若击杀正在攻击的敌人，其意图伤害不会计入本回合掉血。
- Card order effects：支持先施加 Vulnerable/Weak，或先获得 Strength/Dexterity，再让后续牌受益。
- AoE：支持 `targets = "all_enemies"`，对所有存活敌人分别计算伤害、格挡和击杀。
- Enemy Block：敌人格挡会抵消有效伤害，并影响击杀判断。
- Self Damage：自伤牌会计入本回合 HP 损失，只有能减少更多敌方伤害时才更可能被选择。
- Draw/Energy：支持用 `draw` 和 `energy_gain` 字段做轻量搜索，允许打出已知抽牌堆顶的后续牌。

## Bridge 字段建议

敌人意图：

```json
{
  "intent_damage": 18,
  "intent_hits": 2,
  "intent_damage_is_final": true
}
```

如果 `intent_damage_is_final = true`，Python 不会再次套力量/虚弱/易伤，避免重复计算 UI 已经显示过的最终意图。

卡牌库建议字段：

```json
{
  "damage": 6,
  "hits": 1,
  "block": 5,
  "targets": "all_enemies",
  "self_damage": 2,
  "draw": 3,
  "energy_gain": 2,
  "debuffs": {"vulnerable": 2, "weak": 1},
  "power_delta": {"strength": 2, "dexterity": 1}
}
```

## 暂未完整模拟

- 遗物：Pen Nib、Paper Phrog、Paper Krane、Odd Mushroom、Calipers、Barricade 等。
- 特殊伤害：毒、荆棘、生命流失、HP loss、Pressure Points。
- 特殊格挡：Barricade、Blur、Calipers、Plated Armor、Metallicize。
- 抽牌/弃牌/消耗/生成牌造成的后续回合收益。
- X 费牌、随机目标、AoE、目标限制、不可打出条件。
- 敌人行动后的状态变化和多回合完整仿真。

## 资料来源

- [Spire Codex: STS2 Combat Mechanics](https://spire-codex.com/mechanics/combat-mechanics)
- [Slay the Spire Wiki: Block](https://slaythespire.wiki.gg/wiki/Block)
- [Slay the Spire Wiki: Vulnerable](https://slaythespire.wiki.gg/wiki/Vulnerable)
- [Slay the Spire Wiki: Strength](https://slaythespire.wiki.gg/wiki/Strength)
- [Slay the Spire Wiki: Weak](https://slaythespire.wiki.gg/wiki/Weak)
- [Fandom: Frail](https://slay-the-spire.fandom.com/wiki/Frail)
