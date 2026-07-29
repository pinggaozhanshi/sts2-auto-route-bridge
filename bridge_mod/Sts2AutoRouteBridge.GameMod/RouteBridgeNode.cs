using System.Reflection;
using Godot;
using MegaCrit.Sts2.Core.GameActions;
using MegaCrit.Sts2.Core.Map;
using MegaCrit.Sts2.Core.Multiplayer.Game;
using MegaCrit.Sts2.Core.Runs;

namespace Sts2AutoRouteBridge;

public sealed partial class RouteBridgeNode : Node, IRunStateProvider, IMapNodeExecutor
{
    private RouteBridgeServer? _server;
    private string _cachedRunJson = BridgeJson.Serialize(new BridgeResult(false, "no active run"));

    public override void _Ready()
    {
        ProcessMode = ProcessModeEnum.Always;
        StartServer();
    }

    public void StartServer()
    {
        if (_server is not null)
            return;
        _server = new RouteBridgeServer(this, this);
        _server.Start();
    }

    public override void _ExitTree()
    {
        _server?.Stop();
    }

    public string GetRunStateJson()
    {
        RefreshRunCache();
        return Volatile.Read(ref _cachedRunJson);
    }

    public string SelectMapNodeJson(string requestJson)
    {
        var request = BridgeJson.Deserialize<MapNodeRequest>(requestJson);
        if (request is null)
            return BridgeJson.Serialize(new BridgeResult(false, "invalid map request"));
        var completion = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
        Callable.From(() =>
        {
            try { completion.TrySetResult(ExecuteSelection(request)); }
            catch (Exception ex) { completion.TrySetResult(BridgeJson.Serialize(new BridgeResult(false, ex.Message))); }
        }).CallDeferred();
        return completion.Task.Wait(TimeSpan.FromSeconds(1))
            ? completion.Task.Result
            : BridgeJson.Serialize(new BridgeResult(false, "main-thread map command timed out"));
    }

    private static RunState? CurrentState()
    {
        var manager = RunManager.Instance;
        return manager is null || !manager.IsInProgress ? null : manager.DebugOnlyGetState();
    }

    private void RefreshRunCache()
    {
        var state = CurrentState();
        if (state is null)
        {
            Volatile.Write(ref _cachedRunJson, BridgeJson.Serialize(new BridgeResult(false, "no active run")));
            return;
        }
        var localNetId = RunManager.Instance?.NetService?.NetId;
        var player = localNetId is not null
            ? state.Players.FirstOrDefault(candidate => candidate.NetId == localNetId.Value)
            : null;
        player ??= state.Players.FirstOrDefault();
        if (player is null)
            return;
        var map = state.Map;
        var current = state.CurrentMapCoord;
        var currentPoint = state.CurrentMapPoint;
        // At the act entrance the game reports a virtual coord (e.g. row 0)
        // that is not a real map point — treat that as "not yet on the map"
        // so the start nodes become travelable and current serializes as null.
        var atStart = current is null || currentPoint is null;
        var legal = current is not null && currentPoint is not null ? currentPoint.Children : map.startMapPoints;
        var visited = state.VisitedMapCoords.ToHashSet();
        var nodes = map.GetAllMapPoints().Select(point => new
        {
            col = point.coord.col,
            row = point.coord.row,
            type = point.PointType.ToString(),
            visited = visited.Contains(point.coord),
            travelable = legal.Contains(point),
            children = point.Children.Select(child => new { col = child.coord.col, row = child.coord.row }),
            metadata = new { quests = point.Quests.Select(quest => quest.Id.ToString()).ToArray() }
        }).ToArray();
        var creature = player.Creature;
        var payload = new
        {
            act = state.CurrentActIndex + 1,
            ascension = state.AscensionLevel,
            floor = state.ActFloor,
            current = atStart ? null : new { col = current!.Value.col, row = current!.Value.row },
            map_generation = RunManager.Instance?.MapSelectionSynchronizer?.MapGenerationCount ?? 0,
            resources = new
            {
                hp = ReadNumber(creature, "CurrentHp", "Hp"),
                max_hp = ReadNumber(creature, "MaxHp"),
                gold = player.Gold,
                potion_count = player.Potions.Count(),
                potion_slots = player.PotionSlots.Count,
                deck_size = ReadCollectionCount(player.Deck),
                upgraded_cards = ReadUpgradedCount(player.Deck),
                unupgraded_card_ids = ReadUnupgradedCardIds(player.Deck),
                relic_count = player.Relics.Count,
                character = player.Character.Id.ToString(),
                deck_score = 0.0
            },
            nodes
        };
        Volatile.Write(ref _cachedRunJson, BridgeJson.Serialize(payload));
    }

    private static string ExecuteSelection(MapNodeRequest request)
    {
        var manager = RunManager.Instance;
        var state = CurrentState();
        if (manager is null || state is null)
            return BridgeJson.Serialize(new BridgeResult(false, "no active run"));
        if (!manager.IsSingleplayerOrFakeMultiplayer)
            return BridgeJson.Serialize(new BridgeResult(false, "automatic routing is disabled in multiplayer"));
        var destination = new MapCoord(request.Col, request.Row);
        if (!state.Map.HasPoint(destination))
            return BridgeJson.Serialize(new BridgeResult(false, "map node does not exist"));
        var point = state.Map.GetPoint(destination);
        if (point is null)
            return BridgeJson.Serialize(new BridgeResult(false, "map node does not exist"));
        var currentPoint = state.CurrentMapPoint;
        // Same virtual-coord case as RefreshRunCache: no real current point
        // means the player is at the act entrance and may pick a start node.
        var legal = currentPoint is null
            ? state.Map.startMapPoints.Contains(point)
            : currentPoint.Children.Contains(point);
        if (!legal)
            return BridgeJson.Serialize(new BridgeResult(false, "map node is not currently reachable"));
        manager.ActionQueueSynchronizer.RequestEnqueue(new MoveToMapCoordAction(state.Players[0], destination));
        return BridgeJson.Serialize(new BridgeResult(true, $"selected {destination}"));
    }

    private static int ReadNumber(object? source, params string[] names)
    {
        if (source is null) return 0;
        foreach (var name in names)
        {
            var value = source.GetType().GetProperty(name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(source);
            if (value is not null) return Convert.ToInt32(value);
        }
        return 0;
    }

    private static int ReadCollectionCount(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source) as System.Collections.ICollection;
        return cards?.Count ?? 0;
    }

    private static int ReadUpgradedCount(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source) as System.Collections.IEnumerable;
        if (cards is null) return 0;
        return cards.Cast<object>().Count(card => ReadNumber(card, "UpgradeLevel", "Upgrades") > 0);
    }

    private static string[] ReadUnupgradedCardIds(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source) as System.Collections.IEnumerable;
        if (cards is null) return [];
        var ids = new List<string>();
        foreach (var card in cards.Cast<object>())
        {
            if (ReadNumber(card, "UpgradeLevel", "Upgrades") > 0)
                continue;
            var id = ReadText(card, "Id") ?? ReadText(card, "Name");
            if (!string.IsNullOrEmpty(id))
                ids.Add(id);
        }
        return ids.ToArray();
    }

    private static string? ReadText(object source, params string[] names)
    {
        foreach (var name in names)
        {
            var value = source.GetType().GetProperty(name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(source);
            if (value is not null)
                return value.ToString();
        }
        return null;
    }
}
