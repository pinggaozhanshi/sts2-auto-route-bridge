# Local route API

游戏模组在 `127.0.0.1:17320` 提供可选的本地 JSON 接口。游戏内路线显示不依赖此接口。

## Endpoints

### `GET /health`

返回服务名称和版本。

### `GET /state/run`

返回当前地图节点、连接、可选节点、生命、金币、药水、牌组规模、升级数量和遗物数量。没有进行中的局时返回 `{ "ok": false }`。

### `POST /actions/select-map-node`

请求体：

```json
{
  "col": 2,
  "row": 4,
  "state_fingerprint": "optional"
}
```

仅单人游戏可用。模组会验证坐标存在且与当前位置直接相连，再在 Godot 主线程提交移动；多人游戏始终拒绝此请求。

其他路径返回 HTTP 404。服务只监听回环地址，不接受局域网或公网连接。
