# Compatibility and Release Policy

## Tested build

- Game branch: local Steam installation reported by `release_info.json`
- Tested game version: `0.109.0`
- Mod version: `0.9.0`
- Platform: Windows x64
- Runtime: .NET 10 / GodotSharp shipped with the game
- Dependencies: none

The manifest declares `min_game_version: 0.109.0`. The installer reads the
game's own `release_info.json` before building. Older versions are rejected;
newer versions produce a warning and require a log check after launch.

Slay the Spire 2 has frequent main and beta branch changes. This mod uses
Harmony patches and a small number of private game fields, so a game update
can require a rebuild even when the public manifest still loads. The first
things to check after an update are `godot.log`, the map overlay, and
`GET http://127.0.0.1:17320/health`.

## Multiplayer

The manifest sets `affects_gameplay` to `false` because this mod only creates
local UI and reads the map. The route overlay is local to the player. The HTTP
bridge binds only to `127.0.0.1`, and automatic map-node selection is rejected
when the run is multiplayer. Other players do not need this mod for the
overlay to load.

Do not change `affects_gameplay` to `true` unless the mod begins changing
serialized game models or multiplayer actions. The community modding guide
warns that an incorrect value can cause multiplayer desync or unnecessary
mod-mismatch errors.

## Graceful degradation

- If the map legend field is unavailable, the toggle button stays hidden.
- If the native map path table is unavailable, no colored overlay is drawn;
  the game's original map remains usable.
- If the bridge cannot start, map rendering is still independent of the HTTP
  bridge and the game can continue without route automation.
- The map executor validates that a target node exists and is directly
  reachable before enqueueing a move.

## Release contents

A distributable mod is one folder containing only:

- `Sts2AutoRouteBridge.json`
- `Sts2AutoRouteBridge.dll`

The repository source, build output, `.dotnet_cli_home`, Python caches, and
Workshop uploader records must not be included in the Workshop content.
