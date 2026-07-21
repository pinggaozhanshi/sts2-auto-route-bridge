using System.Reflection;
using MegaCrit.Sts2.Core.Map;
using MegaCrit.Sts2.Core.Runs;

namespace Sts2AutoRouteBridge;

internal sealed record InGameRoutePlan(
    IReadOnlyList<MapPoint> Path,
    IReadOnlyList<MapPoint> MaxRestPath,
    IReadOnlyList<MapPoint> AlternativeStarts,
    double Score,
    double ExpectedHpLoss,
    double SurvivalMargin);

/// <summary>
/// Native in-game route planner. The scoring model mirrors
/// src/sts2_route_planner/route_planner.py; keep the two implementations in sync.
///
/// Model notes:
/// - Survival is judged by the minimum HP over the whole path, not the final HP,
///   so routes that would kill the player mid-way are correctly rejected even if
///   a later rest site would heal back up.
/// - Compounding gains (cards, relics, upgrades, elite rewards) are discounted by
///   a time horizon: a gain on the first floor pays off for the rest of the act,
///   the same gain right before the boss is worth almost nothing this act.
/// - Rest sites choose greedily between healing and smithing based on current HP
///   and the best remaining upgrade: smith value scales with the real upgrade
///   priority from the generated card database (CardUpgradeScores.g.cs,
///   S/A/B/C), falling back to the unupgraded-count heuristic for unknown cards.
/// - Flexibility counts distinct escape branches (children leaving the path),
///   capped, instead of the old arbitrary depth-divided formula.
/// - Path enumeration counts all paths via DP first; only when the total exceeds
///   the cap does it fall back to a per-depth beam search, so normal maps always
///   get a complete, deterministic enumeration.
/// </summary>
internal static class InGameRoutePlanner
{
    private const int MaxPaths = 10_000;
    private const int BeamWidth = 64;
    private const double DeathBuffer = 6.0;
    private const double LossWeight = 1.35;
    private const double FlexibilityWeight = 1.8;
    private const double MaxFlexibilityBranches = 6.0;
    private const double EliteReward = 15.0;
    private const double UpgradeReward = 8.0;
    private const double RelicReward = 10.0;
    private const double RestHealRatio = 0.30;
    private const double RestHpThreshold = 0.65;
    private const double MinUsefulHeal = 8.0;
    private const double LowHpRatio = 0.25;
    private const double LowHpPenaltyWeight = 2.5;

    public static InGameRoutePlan? Plan(RunState state)
    {
        var manager = RunManager.Instance;
        var localNetId = manager?.NetService?.NetId;
        var player = localNetId is not null
            ? state.Players.FirstOrDefault(candidate => candidate.NetId == localNetId.Value)
            : null;
        player ??= state.Players.FirstOrDefault();
        if (player is null)
            return null;
        var starts = state.CurrentMapCoord is null
            ? state.Map.startMapPoints.ToArray()
            : state.CurrentMapPoint?.Children.ToArray() ?? [];
        if (starts.Length == 0)
            return null;

        var hp = ReadNumber(player.Creature, "CurrentHp", "Hp");
        var maxHp = Math.Max(1, ReadNumber(player.Creature, "MaxHp"));
        var deckSize = ReadCollectionCount(player.Deck);
        var upgraded = ReadUpgradedCount(player.Deck);
        var unupgraded = Math.Max(0, deckSize - upgraded);
        var bestUpgrade = ReadBestUpgradeScore(player.Deck);
        var potions = player.Potions.Count();
        var strength = 1.0 + player.Relics.Count * 0.12 + potions * 0.10
            + upgraded * 0.06
            - Math.Max(0, deckSize - 15) * 0.018;

        var paths = EnumeratePaths(starts, state, hp, maxHp, player.Gold, potions, strength, unupgraded, bestUpgrade);
        var scored = paths
            .Select(path => ScorePath(state, path, hp, maxHp, player.Gold, potions, strength, unupgraded, bestUpgrade))
            .OrderByDescending(item => item.SurvivalMargin > 0)
            .ThenByDescending(item => item.Score)
            .ThenByDescending(item => item.SurvivalMargin)
            .ThenBy(item => PathKey(item.Path))
            .ToArray();
        if (scored.Length == 0)
            return null;
        var best = scored[0];
        // The red comparison route is intentionally lexicographic:
        // maximize campfires first, then maximize question marks among those
        // routes. Survival and the normal route score only break exact ties.
        var maxRest = scored
            .OrderByDescending(item => CountNodes(item.Path, MapPointType.RestSite))
            .ThenByDescending(item => CountNodes(item.Path, MapPointType.Unknown))
            .ThenByDescending(item => item.SurvivalMargin > 0)
            .ThenByDescending(item => item.Score)
            .ThenBy(item => PathKey(item.Path))
            .First();
        var alternatives = scored.Skip(1)
            .Select(item => item.Path[0])
            .Where(point => point != best.Path[0])
            .Distinct()
            .Take(2)
            .ToArray();
        return new InGameRoutePlan(best.Path, maxRest.Path, alternatives, best.Score, best.HpLoss, best.SurvivalMargin);
    }

    private static int CountNodes(IReadOnlyList<MapPoint> path, MapPointType type)
    {
        return path.Count(point => point.PointType == type);
    }

    private static string PathKey(IReadOnlyList<MapPoint> path)
    {
        return string.Join(";", path.Select(point => $"{point.coord.col},{point.coord.row}"));
    }

    private static List<List<MapPoint>> EnumeratePaths(
        IReadOnlyList<MapPoint> starts, RunState state, double hp, int maxHp,
        double gold, int potions, double strength, int unupgraded, double bestUpgrade)
    {
        var memo = new Dictionary<MapPoint, long>();
        long total = 0;
        foreach (var start in starts)
            total += CountPaths(start, memo);
        return total <= MaxPaths
            ? EnumerateAll(starts)
            : BeamEnumerate(starts, state, hp, maxHp, gold, potions, strength, unupgraded, bestUpgrade);
    }

    private static long CountPaths(MapPoint node, Dictionary<MapPoint, long> memo)
    {
        if (memo.TryGetValue(node, out var cached))
            return cached;
        var children = node.Children;
        var count = node.PointType == MapPointType.Boss || children.Count == 0
            ? 1L
            : children.Sum(child => CountPaths(child, memo));
        memo[node] = count;
        return count;
    }

    private static List<List<MapPoint>> EnumerateAll(IReadOnlyList<MapPoint> starts)
    {
        var result = new List<List<MapPoint>>();
        var stack = new Stack<List<MapPoint>>(starts.Select(point => new List<MapPoint> { point }));
        while (stack.Count > 0)
        {
            var path = stack.Pop();
            var node = path[^1];
            var children = node.Children.Where(child => !path.Contains(child)).ToArray();
            if (node.PointType == MapPointType.Boss || children.Length == 0)
            {
                result.Add(path);
                continue;
            }
            foreach (var child in children)
            {
                var next = new List<MapPoint>(path) { child };
                stack.Push(next);
            }
        }
        return result;
    }

    /// <summary>
    /// Safety valve for pathological maps: keeps only the best BeamWidth prefixes
    /// per depth, ordered by the running (undiscounted) score. Final scoring still
    /// recomputes every candidate exactly in <see cref="ScorePath"/>.
    /// </summary>
    private static List<List<MapPoint>> BeamEnumerate(
        IReadOnlyList<MapPoint> starts, RunState state, double hp, int maxHp,
        double gold, int potions, double strength, int unupgraded, double bestUpgrade)
    {
        var frontier = starts
            .Select(start => Advance(null, start, state, hp, maxHp, gold, potions, strength, unupgraded, bestUpgrade))
            .ToList();
        var results = new List<List<MapPoint>>();
        while (frontier.Count > 0)
        {
            var next = new List<PathCursor>();
            foreach (var cursor in frontier)
            {
                var node = cursor.Path[^1];
                var children = node.Children.Where(child => !cursor.Path.Contains(child)).ToArray();
                if (node.PointType == MapPointType.Boss || children.Length == 0)
                {
                    results.Add(cursor.Path);
                    continue;
                }
                foreach (var child in children)
                    next.Add(Advance(cursor, child, state, cursor.Hp, maxHp, cursor.Gold, potions, cursor.Strength, unupgraded, bestUpgrade));
            }
            frontier = next
                .OrderByDescending(cursor => cursor.PrefixScore)
                .Take(BeamWidth)
                .ToList();
        }
        return results;
    }

    private static PathCursor Advance(
        PathCursor? previous, MapPoint node, RunState state, double hp, int maxHp,
        double gold, int potions, double strength, int unupgraded, double bestUpgrade)
    {
        var index = previous?.Path.Count ?? 0;
        var actScale = 1.0 + state.CurrentActIndex * 0.32 + state.AscensionLevel * 0.018;
        var riskScale = actScale * (1.0 + Math.Min(index, 12) * 0.025) / Math.Max(0.55, strength);
        var (loss, gain, goldDelta) = PointValue(node.PointType, hp, maxHp, gold, potions, riskScale, 1.0, unupgraded, bestUpgrade);
        var path = previous is null ? new List<MapPoint> { node } : new List<MapPoint>(previous.Path) { node };
        return new PathCursor(
            path,
            hp - loss,
            gold + goldDelta,
            Math.Max(0.55, strength) + gain * 0.045,
            (previous?.Loss ?? 0.0) + loss,
            (previous?.Gain ?? 0.0) + gain);
    }

    private sealed class PathCursor(
        List<MapPoint> path, double hp, double gold, double strength, double loss, double gain)
    {
        public List<MapPoint> Path { get; } = path;
        public double Hp { get; } = hp;
        public double Gold { get; } = gold;
        public double Strength { get; } = strength;
        public double Loss { get; } = loss;
        public double Gain { get; } = gain;
        public double PrefixScore => Gain - Loss * LossWeight;
    }

    private static ScoredPath ScorePath(
        RunState state, List<MapPoint> path, double startingHp, int maxHp,
        double startingGold, int potions, double startingStrength, int unupgraded, double bestUpgrade)
    {
        var count = path.Count;
        var hp = startingHp;
        var gold = startingGold;
        var strength = Math.Max(0.55, startingStrength);
        var minHp = hp;
        var lossTotal = 0.0;
        var gainTotal = 0.0;
        var onPath = new HashSet<MapPoint>(path);
        var escapeBranches = new HashSet<MapPoint>();
        for (var index = 0; index < count; index++)
        {
            var point = path[index];
            // Compounding gains are worth more the more act remains after them.
            var horizon = (double)(count - index) / count;
            var actScale = 1.0 + state.CurrentActIndex * 0.32 + state.AscensionLevel * 0.018;
            var riskScale = actScale * (1.0 + Math.Min(index, 12) * 0.025) / strength;
            var (loss, gain, goldDelta) = PointValue(point.PointType, hp, maxHp, gold, potions, riskScale, horizon, unupgraded, bestUpgrade);
            lossTotal += loss;
            hp -= loss;
            gainTotal += gain;
            gold += goldDelta;
            strength += gain * 0.045;
            if (hp < minHp)
                minHp = hp;
            foreach (var child in point.Children)
            {
                if (!onPath.Contains(child))
                    escapeBranches.Add(child);
            }
        }
        var margin = minHp - DeathBuffer;
        var survivalPenalty = Math.Max(0, -margin) * 1000.0;
        var lowHpPenalty = Math.Max(0, maxHp * LowHpRatio - minHp) * LowHpPenaltyWeight;
        var flexibility = Math.Min(escapeBranches.Count, MaxFlexibilityBranches);
        var score = gainTotal + flexibility * FlexibilityWeight - lossTotal * LossWeight - lowHpPenalty - survivalPenalty;
        return new ScoredPath(path, score, lossTotal, margin);
    }

    private static (double Loss, double Gain, double GoldDelta) PointValue(
        MapPointType type, double hp, int maxHp, double gold, int potions,
        double risk, double horizon, int unupgraded, double bestUpgrade)
    {
        if (type == MapPointType.Monster) return (5.5 * risk, 3.6 * horizon, 18);
        if (type == MapPointType.Elite) return (Math.Max(2, 15 * risk - Math.Min(potions, 2) * 2), EliteReward * horizon, 30);
        if (type == MapPointType.RestSite)
        {
            var missing = Math.Max(0, maxHp - hp);
            var heal = Math.Min(missing, maxHp * RestHealRatio);
            if (hp / Math.Max(1, maxHp) < RestHpThreshold && heal > MinUsefulHeal)
                return (-heal, 1.0, 0);
            // Card database (CardUpgradeScores.g.cs): value smithing by the best
            // real upgrade in the deck; fall back to the count heuristic.
            var smithValue = bestUpgrade > 0
                ? UpgradeReward * Math.Min(1.0, bestUpgrade / CardUpgradeScores.Max) * horizon
                : UpgradeReward * Math.Min(1.0, unupgraded / 5.0) * horizon;
            return (0, Math.Max(0.5, smithValue), 0);
        }
        if (type == MapPointType.Shop)
            return (0, gold >= 75 ? Math.Min(12, gold / 22) * horizon : 0.5, gold >= 75 ? -Math.Min(gold, 180) : 0);
        if (type == MapPointType.Treasure) return (0, RelicReward * horizon, 0);
        if (type == MapPointType.Unknown)
        {
            var caution = hp / Math.Max(1, maxHp) < 0.40 ? 1.35 : 1.0;
            return (2.8 * risk * caution, 4.5 * horizon, 8);
        }
        if (type == MapPointType.Boss) return (22 * risk, 25 * horizon, 0);
        return (0, 0, 0);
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

    /// <summary>Best campfire-smith value among unupgraded deck cards, looked up
    /// in the generated card database (CardUpgradeScores.g.cs); 0 when every
    /// unupgraded card is unknown or not worth smithing.</summary>
    private static double ReadBestUpgradeScore(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source) as System.Collections.IEnumerable;
        if (cards is null) return 0.0;
        var best = 0.0;
        foreach (var card in cards.Cast<object>())
        {
            if (ReadNumber(card, "UpgradeLevel", "Upgrades") > 0)
                continue;
            var id = ReadText(card, "Id") ?? ReadText(card, "Name");
            best = Math.Max(best, CardUpgradeScores.Lookup(id));
        }
        return best;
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

    private sealed record ScoredPath(List<MapPoint> Path, double Score, double HpLoss, double SurvivalMargin);
}
