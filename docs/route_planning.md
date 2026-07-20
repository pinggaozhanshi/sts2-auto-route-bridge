# Adaptive route planning

The route module reads the in-memory `RunState.Map` graph through the game mod. It does not use OCR. Every `MapPoint` is exported with its coordinate, type, children, visited state, and current travelability.

The in-game mod also contains a native route planner and overlay. Whenever the map opens it automatically recognizes the full graph and redraws route lines:

- green segments: the adaptive recommended route;
- red segments: the route with the most rest sites; among routes tied on rest sites, the one with the most question marks;
- blue segments: connections shared by both routes.

The overlay does not add text labels to map icons. Colored overlays duplicate the game's native path TextureRects from `NMapScreen._paths`, so their dashes, rotation, jitter, spacing, and map scrolling remain pixel-aligned with the original paths.
The map screen also has a local `路线: 开/关` button below the right-side map legend. It starts disabled, and turning it off clears the route layer immediately; turning it back on redraws the current plan. The button has separate hover and pressed states. Route lines are thin curved strokes with transparent gaps around visible node icons, so recommended paths do not cover the map symbols.

No Python process is required for automatic map annotations. The Python route command remains available for diagnostics, JSON output, and external automation.

The overlay is multiplayer-local: it reads the shared map plus the local player's resources, creates only local UI controls, sends no annotation data over the network, and never submits multiplayer map votes. The manifest declares `affects_gameplay: false`, so other players do not need the mod.

## Decision objective

The planner first rejects routes whose estimated HP at the worst point of the path (not just at the end) crosses the configured death buffer — a route that would kill the player mid-way is infeasible even if a later rest site would heal back up. The red comparison route uses a strict priority of rest-site count, then question-mark count; normal survivability and route score only break exact ties. Among survivable paths it balances:

- expected HP loss from hallway fights, elites, unknown rooms, and the boss;
- long-term power from cards, relics, upgrades, shops, and elite rewards, discounted by a time horizon so that early gains (which compound over the rest of the act) outrank identical gains right before the boss;
- current HP, potions, gold, deck size, upgrades, relic count, act, and ascension;
- future flexibility, measured as the number of distinct escape branches (children leaving the path), capped;
- node order, so rest-before-elite and elite-between-rest patterns score differently.

Rest sites are evaluated greedily per path: heal when HP is below `rest_hp_threshold` and the heal (`rest_heal_ratio` of max HP) is meaningful, otherwise smith, with the upgrade value scaled by how many unupgraded cards remain and by the time horizon.

Path enumeration counts all paths with a DP over the map DAG first. Maps under `max_paths` (all normal maps) get a complete, deterministic enumeration; only pathological maps fall back to a per-depth beam search, and final scoring still re-evaluates every candidate exactly.

The engine collects state a second time immediately before selecting a node. If HP, gold, potions, deck, relics, floor, current coordinate, or map generation changed, it discards the old result and replans.

## Commands

Mock planning:

```powershell
python -m sts2_auto_battle.route_cli --config config.example.toml --mock --dry-run
```

Install the in-game bridge:

```powershell
.\scripts\install_game_mod.ps1
```

Read and print a live plan without moving:

```powershell
sts2-auto-route --config config.toml --dry-run
```

Continuously replan and select legal nodes in a single-player run:

```powershell
sts2-auto-route --config config.toml --loop
```

Automatic selection is deliberately rejected in multiplayer. The bridge binds only to `127.0.0.1`, validates that the coordinate exists and is directly reachable, and submits the movement through the game's action synchronizer on the Godot main thread.

## Research basis

- Mega Crit's current game assembly XML documents `IRunState.Map`, `CurrentMapCoord`, `ActMap`, `MapPoint`, and `MoveToMapCoordAction` in the installed v0.109.0 build.
- The official Steam update notes confirm the integrated mod loader and Workshop support.
- Community route guidance consistently values elite rewards, rest/elite ordering, shops with enough gold, and retaining pivot points. Exact weights remain configurable because character, deck, ascension, and balance patches change the correct tradeoff.
