# Sts2AutoBattleBridge

这是游戏内 bridge mod 的 C# 骨架。目标是在 STS2 进程内暴露本地 HTTP 接口：

- `GET /state/combat`
- `POST /actions/execute`

当前文件只实现通用 HTTP 层和接口定义，不直接引用 STS2 内部类。后续接入游戏时，需要根据反编译结果或社区 mod API 实现：

- `GameStateProvider.GetCombatStateJson()`
- 在游戏主线程帧回调中调用 `IGameActionQueue.Drain()`，逐个执行 `QueuedAction`

推荐部署方式仍是 STS2 当前社区常见的 `mods` 目录加载 `.dll` / `.pck`。如果使用 GUMM，则把这个 C# DLL 作为 bridge 逻辑的一部分，由 Godot/GUMM 入口启动 `BridgeServer`。

HTTP 线程只校验动作并入队，不直接操作游戏对象。真实 mod 应在游戏主线程 drain 队列，避免跨线程触碰 Godot/游戏运行时对象。

## Build

当前项目按本机环境使用 .NET 10 SDK：

```powershell
dotnet build bridge_mod\Sts2AutoBattleBridge\Sts2AutoBattleBridge.csproj --configfile NuGet.Config
```

构建产物：

```text
bridge_mod\Sts2AutoBattleBridge\bin\Debug\net10.0\Sts2AutoBattleBridge.dll
```

本地调试 HTTP bridge：

```powershell
dotnet run --project bridge_mod\Sts2AutoBattleBridge.Host\Sts2AutoBattleBridge.Host.csproj --configfile NuGet.Config
```

另开一个 PowerShell：

```powershell
sts2-auto-battle --config config.toml --doctor
```
