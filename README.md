# STS2 Auto Battle

《杀戮尖塔 2》自动战斗助手框架。目标是在一场战斗内，根据当前手牌、牌库、敌人、友方、能量、遗物和状态，选择让本次战斗生命损失尽量低的动作序列。

## 当前结论

截至 2026-05-01，STS2 mod 生态还在早期，但已经能看到几条路线：

- 游戏支持把 `.dll` / `.pck` 放入游戏目录下的 `mods` 文件夹加载，也可使用 Godot Universal Mod Manager。
- 社区已有 BetterSpire2、ModConfig、BaseLib 类框架/工具。
- Nexus 上已有 STS2 Modding Assistant MCP，说明通过桥接 mod 读取运行时状态、部署测试 mod 是可行方向。
- SpireWiki 提供卡牌、遗物、怪物等数据入口，后续可做离线卡牌库同步器。

因此本项目先采用“采集后端可插拔”的架构：

1. `BridgeStateCollector`：优先方案。由游戏内 mod 暴露本地 HTTP JSON，低延迟读取完整状态。
2. `ScreenStateCollector`：备用方案。截图、OCR、模板匹配获取 UI 信息，适合还没写 bridge mod 时过渡。
3. `CardLibrary`：本地 JSON 卡牌库，后续可接 SpireWiki/反编译资源同步。
4. `AIPlanner`：调用外置 AI API，要求返回结构化 JSON 决策。
5. `ActionExecutor`：把决策转成 bridge 命令或鼠标键盘操作。

Bridge JSON 协议见 `docs/bridge_api.md`。

游戏内 HTTP bridge 的 C# 骨架见 `bridge_mod/Sts2AutoBattleBridge`。

低延迟路线说明见 `docs/low_latency_strategy.md`。

战斗机制和算法覆盖范围见 `docs/combat_mechanics_notes.md`。

## 快速开始

Windows 配置 Python 到 PATH 的详细步骤见 `docs/windows_python_path.md`。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy config.example.toml config.toml
```

配置环境变量：

```powershell
$env:STS2_AI_API_KEY="你的 API Key"
```

试运行一次决策循环：

```powershell
sts2-auto-battle --config config.toml --dry-run
```

没有接入游戏 bridge 或 AI Key 时，可以先跑 mock 状态和本地规则规划器：

```powershell
sts2-auto-battle --config config.toml --collector mock --planner heuristic --dry-run
```

本回合最小掉血搜索规划器：

```powershell
sts2-auto-battle --config config.toml --collector mock --planner simulator --dry-run
```

低延迟混合规划器会先用本地 simulator 保底，只在 AI 很快返回时采用更优决策：

```powershell
sts2-auto-battle --config config.toml --collector mock --planner hybrid --dry-run
```

也可以启动一个本地 mock bridge，用来验证真实 HTTP bridge 路径：

```powershell
sts2-mock-bridge --state data/mock_combat.json
```

另开一个 PowerShell：

```powershell
sts2-auto-battle --config config.toml --planner heuristic
```

检查 bridge 是否在线、状态字段是否能解析：

```powershell
sts2-auto-battle --config config.toml --doctor
```

测量本地 bridge 延迟：

```powershell
sts2-auto-battle --config config.toml --bench-latency --bench-iterations 100
```

测量规划器延迟：

```powershell
sts2-auto-battle --config config.toml --collector mock --planner simulator --bench-planner --bench-iterations 1000
```

连续运行直到战斗结束：

```powershell
sts2-auto-battle --config config.toml --planner heuristic --loop
```

## 外置 AI 返回格式

AI 必须返回 JSON：

```json
{
  "goal": "minimize_hp_loss",
  "reasoning_summary": "简短说明",
  "actions": [
    {"type": "play_card", "card_instance_id": "hand_0", "target_id": "enemy_0"},
    {"type": "end_turn"}
  ]
}
```

## 资料来源

- STS2 mods 安装说明：https://sts2mods.com/how-to-install-mods-for-slay-the-spire-2/
- STS2 Modding Assistant MCP：https://www.nexusmods.com/slaythespire2/mods/345?tab=docs
- BetterSpire2：https://www.nexusmods.com/slaythespire2/mods/2
- SpireWiki：https://spirewiki.com/
