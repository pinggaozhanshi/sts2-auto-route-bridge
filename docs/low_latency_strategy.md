# Low Latency Strategy

本项目优先低延迟，不把截图/OCR作为主路径。

## 优先级

1. 游戏进程内 bridge 直接读取运行时对象。
2. 本地 `127.0.0.1` HTTP keep-alive 通信。
3. 批量动作 `/actions/execute-batch`，一回合动作序列一次提交。
4. Python 侧本地 simulator 先给出快速候选；AI 只做可选深度思考，不阻塞基础出牌。
5. 截图/OCR仅作为 bridge 不可用时的兜底方案。

## 延迟目标

- 状态读取：目标 5-30 ms。
- 本地 simulator：常规手牌目标 1-10 ms。
- 动作提交：一回合一次 HTTP POST。
- AI API：默认不进入低延迟关键路径，可用于回合开始前的深度规划或离线策略优化。

## 当前实现

- `JsonHttpClient`：复用 HTTP connection，减少 localhost 握手开销。
- `BridgeStateCollector`：读取 `/state/combat`。
- `BridgeActionExecutor`：默认走 `/actions/execute-batch`。
- `SimulatorPlanner`：默认低延迟规划器，本地枚举本回合出牌序列。
- `HybridPlanner`：先用 simulator 保底，AI 只在 `low_latency_budget_seconds` 内返回时参与比较。
- `sts2-auto-battle --bench-latency`：测量 bridge 健康检查和状态读取延迟。

## Planner 选择

推荐默认：

```toml
[runtime]
planner = "simulator"
simulator_max_nodes = 20000
simulator_max_time_seconds = 0.02
```

想让 AI 参与但不阻塞：

```toml
[runtime]
planner = "hybrid"

[ai]
low_latency_budget_seconds = 0.8
```

不推荐把 `planner = "ai"` 作为实战默认值，因为外部 API 的网络延迟和失败会直接卡住出牌。

## 后续优化

- 如果 HTTP 仍不够快，可加 Named Pipe 后端。
- 如果 STS2 mod API 支持帧回调，可改成 bridge 维护最新快照，Python 读取时无需重新遍历对象。
- 对 AI 使用异步预取：当前回合用 simulator 保底，AI 结果只在超时前返回时参与决策。
