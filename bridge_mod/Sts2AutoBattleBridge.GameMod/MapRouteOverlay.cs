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
        Callable.From(() => MapRouteOverlay.Apply(__instance)).CallDeferred();
    }
}

internal static class MapRouteOverlay
{
    private const string RouteLayerName = "Sts2AutoRouteLines";
    private const string ToggleButtonName = "Sts2AutoRouteToggle";
    private const float ToggleButtonWidth = 156.0f;
    private const float ToggleButtonHeight = 42.0f;
    private const float ToggleButtonGap = 14.0f;
    private static bool _enabled;

    private static readonly FieldInfo? PathsContainerField = typeof(NMapScreen)
        .GetField("_pathsContainer", BindingFlags.Instance | BindingFlags.NonPublic);
    private static readonly FieldInfo? MapLegendField = typeof(NMapScreen)
        .GetField("_mapLegend", BindingFlags.Instance | BindingFlags.NonPublic);
    private static readonly FieldInfo? PathsField = typeof(NMapScreen)
        .GetField("_paths", BindingFlags.Instance | BindingFlags.NonPublic);

    private static readonly Color RecommendedColor = new("35d07f");
    private static readonly Color MaxRestColor = new("ef5b64");
    private static readonly Color SharedColor = new("4a8dff");

    public static void Apply(NMapScreen screen)
    {
        var pathsContainer = PathsContainerField?.GetValue(screen) as Control;
        if (pathsContainer is null)
            return;

        EnsureToggleButton(screen, pathsContainer);
        Clear(pathsContainer);
        if (!_enabled)
            return;

        DrawRoutes(screen, pathsContainer);
    }

    private static void DrawRoutes(NMapScreen screen, Control pathsContainer)
    {
        var manager = RunManager.Instance;
        if (manager is null || !manager.IsInProgress)
            return;
        var state = manager.DebugOnlyGetState();
        if (state is null)
            return;
        var plan = InGameRoutePlanner.Plan(state);
        if (plan is null)
            return;

        var recommended = BuildSegments(state, plan.Path);
        var maxRest = BuildSegments(state, plan.MaxRestPath);
        var allSegments = recommended.Values.Concat(maxRest.Values)
            .GroupBy(segment => segment.Key)
            .Select(group => group.First())
            .ToArray();
        if (allSegments.Length == 0)
            return;

        var routeLayer = new Node2D
        {
            Name = RouteLayerName,
            ZIndex = 30,
            ZAsRelative = true,
        };
        pathsContainer.AddChild(routeLayer);

        foreach (var segment in allSegments)
        {
            var inRecommended = recommended.ContainsKey(segment.Key);
            var inMaxRest = maxRest.ContainsKey(segment.Key);
            var color = inRecommended && inMaxRest
                ? SharedColor
                : inRecommended ? RecommendedColor : MaxRestColor;
            AddNativePathOverlay(screen, routeLayer, segment, color);
        }

        GD.Print(
            $"[Sts2AutoRouteBridge] drew route lines recommended={recommended.Count} " +
            $"maxRest={maxRest.Count} shared={recommended.Keys.Intersect(maxRest.Keys).Count()}");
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

    private static void EnsureToggleButton(NMapScreen screen, Control pathsContainer)
    {
        var button = screen.GetNodeOrNull<Button>(ToggleButtonName);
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
                TooltipText = "切换路线规划显示",
            };
            ConfigureToggleButtonStyle(button);
            screen.AddChild(button);
            button.Pressed += () =>
            {
                _enabled = !_enabled;
                UpdateToggleButton(button);
                PlayToggleButtonFeedback(button);
                Clear(pathsContainer);
                if (_enabled)
                    DrawRoutes(screen, pathsContainer);
            };
        }

        PositionToggleButton(screen, button);
        UpdateToggleButton(button);
    }

    private static void UpdateToggleButton(Button button)
    {
        button.Text = _enabled ? "\u8def\u7ebf: \u5f00" : "\u8def\u7ebf: \u5173";
        button.Modulate = Colors.White;
        button.SelfModulate = _enabled
            ? new Color(1.0f, 1.0f, 1.0f, 1.0f)
            : new Color(0.88f, 0.88f, 0.88f, 0.78f);
        button.TooltipText = _enabled ? "关闭路线规划" : "打开路线规划";
    }

    private static void PositionToggleButton(NMapScreen screen, Button button)
    {
        var legend = MapLegendField?.GetValue(screen) as Control;
        if (legend is null || !legend.IsInsideTree())
        {
            GD.Print("[Sts2AutoRouteBridge] map legend was not ready; keeping toggle button hidden");
            button.Visible = false;
            return;
        }

        var legendRect = legend.GetGlobalRect();
        if (legendRect.Size.X <= 1.0f || legendRect.Size.Y <= 1.0f)
        {
            button.Visible = false;
            return;
        }

        var globalPosition = new Vector2(
            legendRect.Position.X + legendRect.Size.X - ToggleButtonWidth,
            legendRect.Position.Y + legendRect.Size.Y + ToggleButtonGap);
        var inverse = screen.GetGlobalTransformWithCanvas().AffineInverse();
        button.Position = inverse * globalPosition;
        button.Size = new Vector2(ToggleButtonWidth, ToggleButtonHeight);
        button.Visible = true;
    }

    private static void ConfigureToggleButtonStyle(Button button)
    {
        var gameFont = ResourceLoader.Load<Font>(
            "res://themes/kreon_regular_shared.tres");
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

    private static void AddNativePathOverlay(
        NMapScreen screen,
        Node2D layer,
        RouteSegment segment,
        Color color)
    {
        var sourcePaths = FindNativePaths(screen, segment);
        if (sourcePaths.Count == 0)
        {
            GD.Print(
                $"[Sts2AutoRouteBridge] native map path not found for {segment.Key}; " +
                "skipping overlay segment");
            return;
        }

        foreach (var source in sourcePaths)
        {
            var overlay = source.Duplicate() as TextureRect;
            if (overlay is null)
                continue;

            overlay.Name = $"RouteOverlay_{segment.Key}";
            overlay.MouseFilter = Control.MouseFilterEnum.Ignore;
            overlay.ZIndex = 1;
            overlay.Modulate = color;
            layer.AddChild(overlay);
            // The source TextureRect already contains the game's exact dashed
            // geometry, jitter, rotation, and spacing. Reusing its global
            // transform keeps the overlay pixel-aligned with the native path.
            // _paths entries are direct children of _pathsContainer, while the
            // overlay layer is a zero-offset child of that same container.
            overlay.Position = source.Position;
            overlay.Size = source.Size;
            overlay.Rotation = source.Rotation;
            overlay.Scale = source.Scale;
            overlay.PivotOffset = source.PivotOffset;
        }
    }

    private static IReadOnlyList<TextureRect> FindNativePaths(
        NMapScreen screen,
        RouteSegment segment)
    {
        var pathDictionary = PathsField?.GetValue(screen) as System.Collections.IDictionary;
        if (pathDictionary is null)
            return [];

        var key = (segment.From.coord, segment.To.coord);
        if (!pathDictionary.Contains(key))
            return [];
        if (pathDictionary[key] is not System.Collections.IEnumerable rawPaths)
            return [];

        return rawPaths.OfType<TextureRect>().ToArray();
    }

    private static void Clear(Node pathsContainer)
    {
        foreach (var child in pathsContainer.GetChildren().OfType<Node>().Where(node => node.Name == RouteLayerName).ToArray())
            child.QueueFree();
    }

    private sealed record RouteSegment(MapPoint From, MapPoint To)
    {
        public string Key => $"{From.coord.col},{From.coord.row}>{To.coord.col},{To.coord.row}";
    }

}
