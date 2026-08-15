using System.Reflection;
using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Map;
using MegaCrit.Sts2.Core.Nodes.Screens.Map;
using MegaCrit.Sts2.Core.Runs;

namespace Sts2AutoRouteBridge;

[HarmonyPatch(typeof(NMapScreen), nameof(NMapScreen.Open))]
internal static class MapRouteOverlayPatch
{
    [HarmonyPostfix]
    private static void Postfix(NMapScreen __instance)
    {
        MapRouteOverlay.ScheduleApply(__instance);
    }
}

[HarmonyPatch(typeof(NMapScreen), nameof(NMapScreen.SetMap))]
internal static class MapRouteOverlayMapChangedPatch
{
    [HarmonyPostfix]
    private static void Postfix(NMapScreen __instance)
    {
        MapRouteOverlay.ScheduleApply(__instance);
    }
}

[HarmonyPatch(typeof(NMapScreen), nameof(NMapScreen.Close))]
internal static class MapRouteOverlayClosedPatch
{
    [HarmonyPostfix]
    private static void Postfix(NMapScreen __instance)
    {
        MapRouteOverlay.CancelPendingAndClear(__instance);
    }
}

internal static class MapRouteOverlay
{
    private const string OverlayNamePrefix = "Sts2AutoRouteOverlay_";
    private const string ToggleButtonName = "Sts2AutoRouteToggle";
    private const float ToggleButtonWidth = 156.0f;
    private const float ToggleButtonHeight = 42.0f;
    private const float ToggleButtonGap = 14.0f;
    private const int MaxApplyAttempts = 40;
    private const double RetryDelaySeconds = 0.10;
    private static bool _enabled;
    private static int _applyGeneration;
    private static readonly List<WeakReference<TextureRect>> ActiveOverlays = [];

    private static readonly FieldInfo? PathsContainerField = typeof(NMapScreen)
        .GetField("_pathsContainer", BindingFlags.Instance | BindingFlags.NonPublic);
    private static readonly FieldInfo? MapLegendField = typeof(NMapScreen)
        .GetField("_mapLegend", BindingFlags.Instance | BindingFlags.NonPublic);
    private static readonly FieldInfo? PathsField = typeof(NMapScreen)
        .GetField("_paths", BindingFlags.Instance | BindingFlags.NonPublic);

    // Bright cores plus a near-black outline remain legible over both the map
    // art and the original pale dashed paths.
    private static readonly Color RecommendedColor = new("39ff88");
    private static readonly Color MaxRestColor = new("ff4d5f");
    private static readonly Color SharedColor = new("41b9ff");
    private static readonly Color OutlineColor = new(0.01f, 0.015f, 0.025f, 0.96f);
    private static readonly Vector2[] OutlineOffsets =
    [
        new(-1.15f, 0.0f), new(1.15f, 0.0f),
        new(0.0f, -1.15f), new(0.0f, 1.15f),
        new(-0.8f, -0.8f), new(-0.8f, 0.8f),
        new(0.8f, -0.8f), new(0.8f, 0.8f),
    ];

    public static void ScheduleApply(NMapScreen screen)
    {
        var generation = ++_applyGeneration;
        ScheduleAttempt(screen, generation, 0);
    }

    public static void CancelPendingAndClear(NMapScreen screen)
    {
        _applyGeneration++;
        if (GodotObject.IsInstanceValid(screen))
            Clear(screen);
    }

    private static void ScheduleAttempt(NMapScreen screen, int generation, int attempt)
    {
        if (generation != _applyGeneration || !GodotObject.IsInstanceValid(screen))
            return;

        Callable.From(() =>
        {
            if (generation != _applyGeneration
                || !GodotObject.IsInstanceValid(screen)
                || !screen.IsInsideTree())
                return;

            if (Apply(screen))
                return;

            if (attempt >= MaxApplyAttempts)
            {
                GD.PrintErr("[Sts2AutoRouteBridge] map paths did not become ready before overlay retry timed out");
                return;
            }

            var timer = screen.GetTree()?.CreateTimer(RetryDelaySeconds);
            if (timer is not null)
                timer.Timeout += () => ScheduleAttempt(screen, generation, attempt + 1);
        }).CallDeferred();
    }

    private static bool Apply(NMapScreen screen)
    {
        if (!screen.IsOpen)
            return true;
        var pathsContainer = PathsContainerField?.GetValue(screen) as Control;
        var legend = MapLegendField?.GetValue(screen) as Control;
        if (pathsContainer is null || legend is null || !legend.IsInsideTree())
            return false;

        EnsureToggleButton(screen, legend);
        Clear(screen);
        return !_enabled || DrawRoutes(screen);
    }

    private static bool DrawRoutes(NMapScreen screen)
    {
        var manager = RunManager.Instance;
        if (manager is null || !manager.IsInProgress)
            return true;
        var state = manager.DebugOnlyGetState();
        if (state is null)
            return true;
        var plan = InGameRoutePlanner.Plan(state);
        if (plan is null)
            return true;

        var recommended = BuildSegments(state, plan.Path);
        var maxRest = BuildSegments(state, plan.MaxRestPath);
        var allSegments = recommended.Values.Concat(maxRest.Values)
            .GroupBy(segment => segment.Key)
            .Select(group => group.First())
            .ToArray();
        if (allSegments.Length == 0)
            return true;

        var overlayCount = 0;
        var complete = true;
        foreach (var segment in allSegments)
        {
            var inRecommended = recommended.ContainsKey(segment.Key);
            var inMaxRest = maxRest.ContainsKey(segment.Key);
            var color = inRecommended && inMaxRest
                ? SharedColor
                : inRecommended ? RecommendedColor : MaxRestColor;
            var sourceCount = AddNativePathOverlay(screen, segment, color);
            overlayCount += sourceCount;
            complete &= sourceCount > 0;
        }

        if (overlayCount > 0)
        {
            GD.Print(
                $"[Sts2AutoRouteBridge] drew {overlayCount} native path overlays " +
                $"recommended={recommended.Count} maxRest={maxRest.Count} " +
                $"shared={recommended.Keys.Intersect(maxRest.Keys).Count()}");
        }

        // NMapScreen builds _paths after Open in some layouts. Returning false
        // keeps the short retry window alive until native path nodes exist.
        return complete && overlayCount > 0;
    }

    private static Dictionary<string, RouteSegment> BuildSegments(
        RunState state, IReadOnlyList<MapPoint> path)
    {
        var points = new List<MapPoint>();
        var origin = state.CurrentMapPoint ?? state.Map.StartingMapPoint;
        if (origin is not null && (path.Count == 0 || origin != path[0]))
            points.Add(origin);
        points.AddRange(path);

        var result = new Dictionary<string, RouteSegment>();
        for (var index = 0; index + 1 < points.Count; index++)
        {
            var segment = new RouteSegment(points[index], points[index + 1]);
            result[segment.Key] = segment;
        }
        return result;
    }

    private static void EnsureToggleButton(NMapScreen screen, Control legend)
    {
        var button = legend.GetNodeOrNull<Button>(ToggleButtonName);
        if (button is null)
        {
            button = new Button
            {
                Name = ToggleButtonName,
                CustomMinimumSize = new Vector2(ToggleButtonWidth, ToggleButtonHeight),
                Size = new Vector2(ToggleButtonWidth, ToggleButtonHeight),
                ZIndex = 200,
                MouseFilter = Control.MouseFilterEnum.Stop,
                FocusMode = Control.FocusModeEnum.None,
                TooltipText = "\u5207\u6362\u8def\u7ebf\u89c4\u5212\u663e\u793a",
            };
            ConfigureToggleButtonStyle(button);
            legend.AddChild(button);
            PositionToggleButton(legend, button);
            legend.Resized += () =>
            {
                if (GodotObject.IsInstanceValid(button))
                    PositionToggleButton(legend, button);
            };
            button.Pressed += () =>
            {
                _enabled = !_enabled;
                UpdateToggleButton(button);
                PlayToggleButtonFeedback(button);
                CancelPendingAndClear(screen);
                if (_enabled)
                    ScheduleApply(screen);
            };
        }

        PositionToggleButton(legend, button);
        UpdateToggleButton(button);
    }

    private static void UpdateToggleButton(Button button)
    {
        button.Text = _enabled ? "\u8def\u7ebf: \u5f00" : "\u8def\u7ebf: \u5173";
        button.Modulate = Colors.White;
        button.SelfModulate = _enabled
            ? new Color(1.0f, 1.0f, 1.0f, 1.0f)
            : new Color(0.88f, 0.88f, 0.88f, 0.78f);
        button.TooltipText = _enabled
            ? "\u5173\u95ed\u8def\u7ebf\u89c4\u5212"
            : "\u6253\u5f00\u8def\u7ebf\u89c4\u5212";
    }

    private static void PositionToggleButton(Control legend, Button button)
    {
        var x = Math.Max(0.0f, legend.Size.X - ToggleButtonWidth);
        button.Position = new Vector2(x, legend.Size.Y + ToggleButtonGap);
        button.Size = new Vector2(ToggleButtonWidth, ToggleButtonHeight);
        button.Visible = legend.Size.X > 1.0f && legend.Size.Y > 1.0f;
    }

    private static void ConfigureToggleButtonStyle(Button button)
    {
        var gameFont = ResourceLoader.Load<Font>("res://themes/kreon_regular_shared.tres");
        if (gameFont is not null)
            button.AddThemeFontOverride("font", gameFont);

        button.AddThemeStyleboxOverride("normal", CreateButtonStyle(
            new Color("142536"), new Color("b89a62"), 0.96f, 2));
        button.AddThemeStyleboxOverride("hover", CreateButtonStyle(
            new Color("243c52"), new Color("f0cf8b"), 1.0f, 2));
        button.AddThemeStyleboxOverride("pressed", CreateButtonStyle(
            new Color("0b1724"), new Color("fff1c5"), 1.0f, 3));
        button.AddThemeStyleboxOverride("focus", CreateButtonStyle(
            new Color("1c3246"), new Color("f0cf8b"), 1.0f, 2));
        button.AddThemeColorOverride("font_color", new Color("f6e8c8"));
        button.AddThemeColorOverride("font_hover_color", new Color("fff8e8"));
        button.AddThemeColorOverride("font_pressed_color", new Color("fff1c5"));
        button.AddThemeColorOverride("font_focus_color", new Color("fff8e8"));
        button.AddThemeColorOverride("font_outline_color", new Color(0.02f, 0.025f, 0.03f, 0.92f));
        button.AddThemeFontSizeOverride("font_size", 18);
        button.AddThemeConstantOverride("outline_size", 4);
        button.AddThemeConstantOverride("shadow_offset_x", 1);
        button.AddThemeConstantOverride("shadow_offset_y", 2);
        button.AddThemeConstantOverride("shadow_outline_size", 2);
    }

    private static StyleBoxFlat CreateButtonStyle(
        Color background,
        Color border,
        float alpha,
        int borderWidth)
    {
        return new StyleBoxFlat
        {
            BgColor = new Color(background, alpha),
            BorderColor = border,
            BorderWidthLeft = borderWidth,
            BorderWidthTop = borderWidth,
            BorderWidthRight = borderWidth,
            BorderWidthBottom = borderWidth,
            CornerRadiusTopLeft = 2,
            CornerRadiusTopRight = 2,
            CornerRadiusBottomLeft = 2,
            CornerRadiusBottomRight = 2,
            ContentMarginLeft = 14.0f,
            ContentMarginRight = 14.0f,
            ContentMarginTop = 7.0f,
            ContentMarginBottom = 7.0f,
        };
    }

    private static void PlayToggleButtonFeedback(Button button)
    {
        button.PivotOffset = button.Size * 0.5f;
        button.Scale = new Vector2(0.96f, 0.96f);
        button.CreateTween()
            .SetTrans(Tween.TransitionType.Quad)
            .SetEase(Tween.EaseType.Out)
            .TweenProperty(button, "scale", Vector2.One, 0.12f);
    }

    private static int AddNativePathOverlay(
        NMapScreen screen,
        RouteSegment segment,
        Color color)
    {
        var sourcePaths = FindNativePaths(screen, segment);
        var count = 0;
        foreach (var source in sourcePaths)
        {
            if (!GodotObject.IsInstanceValid(source))
                continue;

            if (source.Texture is null || source.Size.X < 1.0f || source.Size.Y < 1.0f)
                continue;

            // Parenting to the original dashed TextureRect makes every map
            // transform, animation and multiplayer layout adjustment automatic.
            // Offset copies form a narrow outline without filling the native
            // transparent gaps that keep node icons unobscured.
            for (var index = 0; index < OutlineOffsets.Length; index++)
            {
                AddPathTexture(
                    source, $"{OverlayNamePrefix}{segment.Key}_outline_{index}",
                    OutlineColor, OutlineOffsets[index], 0);
            }
            AddPathTexture(
                source, $"{OverlayNamePrefix}{segment.Key}_core", color,
                Vector2.Zero, 1);
            count++;
        }
        return count;
    }

    private static void AddPathTexture(
        TextureRect source,
        string name,
        Color color,
        Vector2 offset,
        int zIndex)
    {
        var overlay = new TextureRect
        {
            Name = name,
            Texture = source.Texture,
            ExpandMode = source.ExpandMode,
            StretchMode = source.StretchMode,
            FlipH = source.FlipH,
            FlipV = source.FlipV,
            TextureFilter = source.TextureFilter,
            TextureRepeat = source.TextureRepeat,
            MouseFilter = Control.MouseFilterEnum.Ignore,
            ZIndex = zIndex,
            ZAsRelative = true,
            SelfModulate = color,
        };
        source.AddChild(overlay);
        overlay.Position = offset;
        overlay.Size = source.Size;
        overlay.PivotOffset = Vector2.Zero;
        ActiveOverlays.Add(new WeakReference<TextureRect>(overlay));
    }

    private static IReadOnlyList<TextureRect> FindNativePaths(
        NMapScreen screen,
        RouteSegment segment)
    {
        var pathDictionary = PathsField?.GetValue(screen) as System.Collections.IDictionary;
        if (pathDictionary is null)
            return [];

        var forward = (segment.From.coord, segment.To.coord);
        var reverse = (segment.To.coord, segment.From.coord);
        var rawPaths = pathDictionary.Contains(forward)
            ? pathDictionary[forward]
            : pathDictionary.Contains(reverse) ? pathDictionary[reverse] : null;
        if (rawPaths is not System.Collections.IEnumerable paths)
            return [];

        return paths.OfType<TextureRect>().ToArray();
    }

    private static void Clear(Node root)
    {
        foreach (var reference in ActiveOverlays.ToArray())
        {
            if (reference.TryGetTarget(out var overlay)
                && GodotObject.IsInstanceValid(overlay))
            {
                HideAndQueueFree(overlay);
            }
        }
        ActiveOverlays.Clear();
        ClearNamedOverlays(root);
    }

    private static void ClearNamedOverlays(Node root)
    {
        foreach (var child in root.GetChildren().OfType<Node>().ToArray())
        {
            if (child.Name.ToString().StartsWith(OverlayNamePrefix, StringComparison.Ordinal))
                HideAndQueueFree(child);
            else
                ClearNamedOverlays(child);
        }
    }

    private static void HideAndQueueFree(Node node)
    {
        if (node is CanvasItem canvasItem)
            canvasItem.Visible = false;
        if (!node.IsQueuedForDeletion())
            node.QueueFree();
    }

    private sealed record RouteSegment(MapPoint From, MapPoint To)
    {
        public string Key => $"{From.coord.col},{From.coord.row}>{To.coord.col},{To.coord.row}";
    }
}
