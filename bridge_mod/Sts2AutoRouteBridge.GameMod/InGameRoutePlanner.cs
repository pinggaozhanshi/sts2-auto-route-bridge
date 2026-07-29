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
/// Native route planner. It evaluates whole map paths rather than individual
/// next nodes, carrying HP, gold, potion supply and smith targets through the
/// simulation. Keep this aligned with src/sts2_route_planner/route_planner.py.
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

        // At an act entrance CurrentMapCoord may be virtual while
        // CurrentMapPoint is null. The real playable starts are then the map's
        // start points, matching the bridge and Python collector behavior.
        var currentPoint = state.CurrentMapPoint;
        var starts = currentPoint is null
            ? state.Map.startMapPoints.ToArray()
            : currentPoint.Children.ToArray();
        if (starts.Length == 0)
            return null;

        var hp = ReadNumber(player.Creature, "CurrentHp", "Hp");
        var maxHp = Math.Max(1, ReadNumber(player.Creature, "MaxHp"));
        var deckSize = ReadCollectionCount(player.Deck);
        var upgraded = ReadUpgradedCount(player.Deck);
        var unupgraded = Math.Max(0, deckSize - upgraded);
        var upgradeScores = ReadUpgradeScores(player.Deck);
        var potions = player.Potions.Count();
        var strength = 1.0 + player.Relics.Count * 0.12 + potions * 0.10
            + upgraded * 0.06 - Math.Max(0, deckSize - 15) * 0.018;

        var paths = EnumeratePaths(
            starts, state, hp, maxHp, player.Gold, potions, strength,
            unupgraded, upgradeScores);
        var scored = paths
            .Select(path => ScorePath(
                state, path, hp, maxHp, player.Gold, potions, strength,
                unupgraded, upgradeScores))
            .OrderByDescending(item => item.SurvivalMargin > 0)
            .ThenByDescending(item => item.Score)
            .ThenByDescending(item => item.SurvivalMargin)
            .ThenBy(item => PathKey(item.Path))
            .ToArray();
        if (scored.Length == 0)
            return null;

        var best = scored[0];
        // Preserve the requested campfire/question-mark priority, but do not
        // present a lethal comparison route when a survivable one exists.
        var redPool = scored.Where(item => item.SurvivalMargin > 0).ToArray();
        if (redPool.Length == 0)
            redPool = scored;
        var maxRest = redPool
            .OrderByDescending(item => CountNodes(item.Path, MapPointType.RestSite))
            .ThenByDescending(item => CountNodes(item.Path, MapPointType.Unknown))
            .ThenByDescending(item => item.Score)
            .ThenByDescending(item => item.SurvivalMargin)
            .ThenBy(item => PathKey(item.Path))
            .First();
        var alternatives = scored.Skip(1)
            .Select(item => item.Path[0])
            .Where(point => point != best.Path[0])
            .Distinct()
            .Take(2)
            .ToArray();
        return new InGameRoutePlan(
            best.Path, maxRest.Path, alternatives, best.Score, best.HpLoss,
            best.SurvivalMargin);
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
        double gold, int potions, double strength, int unupgraded,
        IReadOnlyList<double> upgradeScores)
    {
        var memo = new Dictionary<MapPoint, long>();
        var total = starts.Sum(start => CountPaths(start, memo));
        if (total <= MaxPaths)
            return EnumerateAll(starts);

        // A normal-score beam alone can discard the route that maximizes rest
        // sites. Keep candidates for both displayed objectives on huge maps.
        var candidates = BeamEnumerate(
            starts, state, hp, maxHp, gold, potions, strength, unupgraded,
            upgradeScores, BeamObjective.Green);
        candidates.AddRange(BeamEnumerate(
            starts, state, hp, maxHp, gold, potions, strength, unupgraded,
            upgradeScores, BeamObjective.Rest));
        return candidates.GroupBy(PathKey).Select(group => group.First()).ToList();
    }

    private static long CountPaths(MapPoint node, Dictionary<MapPoint, long> memo)
    {
        if (memo.TryGetValue(node, out var cached))
            return cached;
        var count = node.PointType == MapPointType.Boss || node.Children.Count == 0
            ? 1L
            : node.Children.Sum(child => CountPaths(child, memo));
        memo[node] = count;
        return count;
    }

    private static List<List<MapPoint>> EnumerateAll(IReadOnlyList<MapPoint> starts)
    {
        var result = new List<List<MapPoint>>();
        var stack = new Stack<List<MapPoint>>(
            starts.Select(point => new List<MapPoint> { point }));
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
                stack.Push(new List<MapPoint>(path) { child });
        }
        return result;
    }

    private static List<List<MapPoint>> BeamEnumerate(
        IReadOnlyList<MapPoint> starts, RunState state, double hp, int maxHp,
        double gold, int potions, double strength, int unupgraded,
        IReadOnlyList<double> upgradeScores, BeamObjective objective)
    {
        var frontier = starts.Select(start => Advance(
            null, start, state, hp, maxHp, gold, potions, strength, unupgraded,
            upgradeScores)).ToList();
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
                {
                    next.Add(Advance(
                        cursor, child, state, cursor.Hp, maxHp, cursor.Gold,
                        cursor.Potions, cursor.Strength, unupgraded, upgradeScores));
                }
            }
            frontier = objective == BeamObjective.Green
                ? next.OrderByDescending(cursor => cursor.PrefixScore)
                    .ThenBy(cursor => PathKey(cursor.Path)).Take(BeamWidth).ToList()
                : next.OrderByDescending(cursor => cursor.RestCount)
                    .ThenByDescending(cursor => cursor.UnknownCount)
                    .ThenByDescending(cursor => cursor.PrefixScore)
                    .ThenBy(cursor => PathKey(cursor.Path)).Take(BeamWidth).ToList();
        }
        return results;
    }

    private static PathCursor Advance(
        PathCursor? previous, MapPoint node, RunState state, double hp, int maxHp,
        double gold, int potions, double strength, int unupgraded,
        IReadOnlyList<double> upgradeScores)
    {
        var index = previous?.Path.Count ?? 0;
        var smithsUsed = previous?.SmithsUsed ?? 0;
        var outcome = PointValue(
            node.PointType, hp, maxHp, gold, potions,
            RiskScale(state, index, strength), 1.0,
            RemainingFallbackUpgrades(unupgraded, upgradeScores.Count, smithsUsed),
            UpgradeScoreAt(upgradeScores, smithsUsed));
        var path = previous is null
            ? new List<MapPoint> { node }
            : new List<MapPoint>(previous.Path) { node };
        return new PathCursor(
            path, hp - outcome.Loss, gold + outcome.GoldDelta,
            Math.Max(0.55, strength) + outcome.Gain * 0.045,
            potions - outcome.PotionsSpent, smithsUsed + (outcome.ConsumesSmith ? 1 : 0),
            (previous?.Loss ?? 0.0) + outcome.Loss,
            (previous?.Gain ?? 0.0) + outcome.Gain,
            (previous?.RestCount ?? 0) + (node.PointType == MapPointType.RestSite ? 1 : 0),
            (previous?.UnknownCount ?? 0) + (node.PointType == MapPointType.Unknown ? 1 : 0));
    }

    private sealed class PathCursor(
        List<MapPoint> path, double hp, double gold, double strength, int potions,
        int smithsUsed, double loss, double gain, int restCount, int unknownCount)
    {
        public List<MapPoint> Path { get; } = path;
        public double Hp { get; } = hp;
        public double Gold { get; } = gold;
        public double Strength { get; } = strength;
        public int Potions { get; } = potions;
        public int SmithsUsed { get; } = smithsUsed;
        public double Loss { get; } = loss;
        public double Gain { get; } = gain;
        public int RestCount { get; } = restCount;
        public int UnknownCount { get; } = unknownCount;
        public double PrefixScore => Gain - Loss * LossWeight;
    }

    private static ScoredPath ScorePath(
        RunState state, List<MapPoint> path, double startingHp, int maxHp,
        double startingGold, int startingPotions, double startingStrength,
        int unupgraded, IReadOnlyList<double> upgradeScores)
    {
        var hp = startingHp;
        var gold = startingGold;
        var strength = Math.Max(0.55, startingStrength);
        var potions = startingPotions;
        var smithsUsed = 0;
        var minHp = hp;
        var lossTotal = 0.0;
        var gainTotal = 0.0;
        var onPath = new HashSet<MapPoint>(path);
        var escapeBranches = new HashSet<MapPoint>();
        for (var index = 0; index < path.Count; index++)
        {
            var point = path[index];
            var horizon = (double)(path.Count - index) / path.Count;
            var outcome = PointValue(
                point.PointType, hp, maxHp, gold, potions,
                RiskScale(state, index, strength), horizon,
                RemainingFallbackUpgrades(unupgraded, upgradeScores.Count, smithsUsed),
                UpgradeScoreAt(upgradeScores, smithsUsed));
            lossTotal += outcome.Loss;
            hp -= outcome.Loss;
            gainTotal += outcome.Gain;
            gold += outcome.GoldDelta;
            strength += outcome.Gain * 0.045;
            potions -= outcome.PotionsSpent;
            if (outcome.ConsumesSmith)
                smithsUsed++;
            minHp = Math.Min(minHp, hp);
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
        var score = gainTotal + flexibility * FlexibilityWeight
            - lossTotal * LossWeight - lowHpPenalty - survivalPenalty;
        return new ScoredPath(path, score, lossTotal, margin);
    }

    private static double RiskScale(RunState state, int depth, double strength)
    {
        var actScale = 1.0 + state.CurrentActIndex * 0.32 + state.AscensionLevel * 0.018;
        var lateScale = 1.0 + Math.Min(depth, 12) * 0.025;
        return actScale * lateScale / Math.Max(0.55, strength);
    }

    private static PointOutcome PointValue(
        MapPointType type, double hp, int maxHp, double gold, int potions,
        double risk, double horizon, int fallbackUpgrades, double bestUpgrade)
    {
        if (type == MapPointType.Monster)
            return new PointOutcome(5.5 * risk, 3.6 * horizon, 18);
        if (type == MapPointType.Elite)
        {
            var spent = Math.Min(potions, 2);
            return new PointOutcome(
                Math.Max(2, 15 * risk - spent * 2), EliteReward * horizon,
                30, spent);
        }
        if (type == MapPointType.RestSite)
        {
            var missing = Math.Max(0, maxHp - hp);
            var heal = Math.Min(missing, maxHp * RestHealRatio);
            if (hp / Math.Max(1, maxHp) < RestHpThreshold && heal > MinUsefulHeal)
                return new PointOutcome(-heal, 1.0, 0);
            if (bestUpgrade > 0)
            {
                var smith = UpgradeReward * Math.Min(1.0, bestUpgrade / CardUpgradeScores.Max) * horizon;
                return new PointOutcome(0, Math.Max(0.5, smith), 0, 0, true);
            }
            if (fallbackUpgrades > 0)
            {
                var smith = UpgradeReward * Math.Min(1.0, fallbackUpgrades / 5.0) * horizon;
                return new PointOutcome(0, Math.Max(0.5, smith), 0, 0, true);
            }
            return new PointOutcome(0, 0.5, 0);
        }
        if (type == MapPointType.Shop)
        {
            var spendable = gold >= 75;
            return new PointOutcome(
                0, spendable ? Math.Min(12, gold / 22) * horizon : 0.5,
                spendable ? -Math.Min(gold, 180) : 0);
        }
        if (type == MapPointType.Treasure)
            return new PointOutcome(0, RelicReward * horizon, 0);
        if (type == MapPointType.Unknown)
        {
            var caution = hp / Math.Max(1, maxHp) < 0.40 ? 1.35 : 1.0;
            return new PointOutcome(2.8 * risk * caution, 4.5 * horizon, 8);
        }
        if (type == MapPointType.Boss)
            return new PointOutcome(22 * risk, 0, 0);
        return new PointOutcome(0, 0, 0);
    }

    private static int RemainingFallbackUpgrades(
        int unupgraded, int knownScores, int smithsUsed)
    {
        return Math.Max(0, unupgraded - Math.Max(knownScores, smithsUsed));
    }

    private static double UpgradeScoreAt(IReadOnlyList<double> scores, int smithsUsed)
    {
        return smithsUsed < scores.Count ? scores[smithsUsed] : 0.0;
    }

    private static int ReadNumber(object? source, params string[] names)
    {
        if (source is null)
            return 0;
        foreach (var name in names)
        {
            var value = source.GetType().GetProperty(
                name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(source);
            if (value is not null)
                return Convert.ToInt32(value);
        }
        return 0;
    }

    private static int ReadCollectionCount(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source)
            as System.Collections.ICollection;
        return cards?.Count ?? 0;
    }

    private static int ReadUpgradedCount(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source)
            as System.Collections.IEnumerable;
        return cards?.Cast<object>().Count(card =>
            ReadNumber(card, "UpgradeLevel", "Upgrades") > 0) ?? 0;
    }

    private static List<double> ReadUpgradeScores(object source)
    {
        var cards = source.GetType().GetProperty("Cards")?.GetValue(source)
            as System.Collections.IEnumerable;
        if (cards is null)
            return [];
        return cards.Cast<object>()
            .Where(card => ReadNumber(card, "UpgradeLevel", "Upgrades") == 0)
            .Select(card => CardUpgradeScores.Lookup(
                ReadText(card, "Id") ?? ReadText(card, "Name")))
            .Where(score => score > 0)
            .OrderByDescending(score => score)
            .ToList();
    }

    private static string? ReadText(object source, params string[] names)
    {
        foreach (var name in names)
        {
            var value = source.GetType().GetProperty(
                name, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(source);
            if (value is not null)
                return value.ToString();
        }
        return null;
    }

    private enum BeamObjective
    {
        Green,
        Rest,
    }

    private sealed record PointOutcome(
        double Loss,
        double Gain,
        double GoldDelta,
        int PotionsSpent = 0,
        bool ConsumesSmith = false);

    private sealed record ScoredPath(
        List<MapPoint> Path,
        double Score,
        double HpLoss,
        double SurvivalMargin);
}
