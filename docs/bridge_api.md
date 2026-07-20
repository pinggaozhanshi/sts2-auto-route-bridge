# STS2 Auto Battle Bridge API

游戏内 mod 推荐暴露一个只监听 `127.0.0.1` 的 HTTP bridge。自动战斗程序通过这个 bridge 获取完整战斗状态，并提交已校验的动作。

## GET /state/combat

返回当前战斗快照。字段名应尽量稳定，未知字段可放在对象中保留，Python 端会存入 `raw`。

```json
{
  "turn": 1,
  "seed": "run-seed",
  "player": {
    "id": "player",
    "name": "Ironclad",
    "hp": 72,
    "max_hp": 80,
    "block": 0,
    "energy": 3,
    "max_energy": 3,
    "powers": {"strength": 1},
    "relics": ["Burning Blood"],
    "potions": []
  },
  "enemies": [
    {
      "id": "enemy_0",
      "name": "Jaw Worm",
      "hp": 40,
      "max_hp": 40,
      "block": 0,
      "intent": "attack",
      "intent_damage": 12,
      "powers": {}
    }
  ],
  "hand": [
    {
      "instance_id": "hand_0",
      "card_id": "Strike_R",
      "name": "Strike",
      "cost_for_turn": 1,
      "upgraded": false,
      "playable": true
    }
  ],
  "draw_pile": [],
  "discard_pile": [],
  "exhaust_pile": [],
  "deck": []
}
```

## GET /health

返回 bridge 健康状态：

```json
{
  "ok": true,
  "service": "sts2-auto-battle-bridge",
  "version": "0.1.0"
}
```

## POST /actions/execute

每次只执行一个动作，方便 bridge 在游戏内等待动画和状态变化。

打牌：

```json
{
  "type": "play_card",
  "card_instance_id": "hand_0",
  "target_id": "enemy_0",
  "potion_id": null
}
```

结束回合：

```json
{
  "type": "end_turn",
  "card_instance_id": null,
  "target_id": null,
  "potion_id": null
}
```

建议返回：

```json
{
  "ok": true,
  "message": "queued"
}
```

## POST /actions/execute-batch

低延迟推荐路径。一次提交本回合动作序列，避免每张牌一次 HTTP 往返：

```json
{
  "actions": [
    {
      "type": "play_card",
      "card_instance_id": "hand_0",
      "target_id": "enemy_0",
      "potion_id": null
    },
    {
      "type": "end_turn",
      "card_instance_id": null,
      "target_id": null,
      "potion_id": null
    }
  ]
}
```

bridge 内部仍应逐个校验和入队动作，任何一步失败都返回 `ok: false`。

批量动作必须按顺序执行。若前一个动作会抽牌，后续动作可以引用刚抽入手牌的 `card_instance_id`，bridge 应在执行到该动作时再解析当前手牌，而不是在收到批量请求时一次性解析全部对象。

## 延迟目标

- `/state/combat`：本地读取建议控制在 5-30 ms。
- `/actions/execute`：只负责入队动作，不等待完整动画结束。
- Python 端默认使用 `/actions/execute-batch` 一次提交动作序列。
- bridge 端只负责校验并入队动作，不等待完整动画结束。

## 安全建议

- 只监听 localhost。
- 不暴露任意文件读写、shell、反射执行接口。
- bridge mod 内部继续做合法性校验，Python 端的校验只能防 AI 误输出，不能当安全边界。
