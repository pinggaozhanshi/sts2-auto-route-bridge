# STS2 Auto Route Bridge

《杀戮尖塔 2》游戏内路线规划模组。模组直接读取当前地图、角色资源和牌组升级空间，在原版虚线路径上显示两种路线：

- 绿色：综合生命安全、成长收益和后续分支的推荐路线。
- 红色：火堆最多的路线；火堆数量相同时，优先问号最多的路线。
- 蓝色：两条路线重合的路段。

路线开关位于地图右侧图例下方，初始默认关闭。按钮作为图例的子控件，会跟随多人地图布局、分辨率和 UI 缩放变化。彩色路线直接附着到原版虚线节点，不遮挡地图图标，也不依赖截图或 OCR。

## 多人兼容

路线和按钮仅在本地显示，不向其他玩家同步，也不会修改存档或地图模型。其他玩家无需安装本模组。外部选点接口在多人游戏中会拒绝执行，避免替玩家提交地图选择。

## 安装

Steam 创意工坊：

https://steamcommunity.com/sharedfiles/filedetails/?id=3768599578

手动安装时，将以下两个文件放入游戏目录的 `mods/Sts2AutoRouteBridge`：

- `Sts2AutoRouteBridge.dll`
- `Sts2AutoRouteBridge.json`

本机可直接构建并安装：

```powershell
.\scripts\install_game_mod.ps1
```

## 开发

要求：Windows x64、.NET 10 SDK，以及已安装的 Steam 版《杀戮尖塔 2》。游戏模组源码位于 `bridge_mod/Sts2AutoRouteBridge.GameMod`。

构建发布包：

```powershell
.\scripts\package_release.ps1
```

Python 路线规划器是可选的诊断工具：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
sts2-auto-route --config config.example.toml --mock --dry-run
```

## 文档

- [路线算法](docs/route_planning.md)
- [本地路线接口](docs/route_bridge_api.md)
- [兼容性策略](docs/compatibility.md)
- [发布流程](docs/publishing.md)
- [卡牌升级优先级](docs/card_upgrade_priorities.md)
