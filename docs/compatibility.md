# Compatibility and release policy

## Tested build

- Game version: `0.111.0`
- Mod version: `0.10.2`
- Platform: Windows x64
- Runtime: .NET 10 and the GodotSharp assemblies shipped with the game
- Dependencies: none

清单声明 `min_game_version: 0.109.0`。安装脚本会读取游戏的 `release_info.json`：低于最低版本时停止安装，高于已测试版本时给出警告。

模组使用 Harmony 和少量私有地图字段。游戏更新后优先检查 `godot.log`、地图开关、彩色路径以及 `GET http://127.0.0.1:17320/health`。

## Multiplayer

清单设置 `affects_gameplay: false`。地图覆盖层和按钮只存在于本地 UI，其他玩家无需安装。按钮以右侧图例为父节点并监听图例尺寸变化，避免多人布局变化导致偏移。

本地接口只绑定 `127.0.0.1`，多人局会拒绝选点请求。除非未来开始修改同步数据或多人动作，否则不要将 `affects_gameplay` 改为 `true`。

## Graceful degradation

- 地图图例尚未创建时，短暂延迟后重试初始化按钮。
- 原版路径表尚未完成时，在限定时间内重试绘制。
- 某一段路径不存在时只跳过该段，原版地图保持可用。
- 本地接口启动失败不会影响路线规划与显示。

## Release contents

发布内容只包含：

- `Sts2AutoRouteBridge.json`
- `Sts2AutoRouteBridge.dll`
