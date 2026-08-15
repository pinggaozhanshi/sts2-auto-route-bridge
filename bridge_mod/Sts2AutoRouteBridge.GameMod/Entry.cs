using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Modding;

namespace Sts2AutoRouteBridge;

[ModInitializer(nameof(Init))]
public static class Entry
{
    public static void Init()
    {
        var harmony = new Harmony("local.sts2-auto-route-overlay");
        try
        {
            // RouteBridgeNode is created by GameBootstrapPatch and owned by
            // NGame. Starting a detached second node here would bind the same
            // localhost port twice when the game scene becomes ready.
            harmony.CreateClassProcessor(typeof(GameBootstrapPatch)).Patch();
            harmony.CreateClassProcessor(typeof(MapRouteOverlayPatch)).Patch();
            harmony.CreateClassProcessor(typeof(MapRouteOverlayMapChangedPatch)).Patch();
            harmony.CreateClassProcessor(typeof(MapRouteOverlayClosedPatch)).Patch();
            GD.Print("[Sts2AutoRouteBridge] initialized for game mod loader");
        }
        catch (Exception ex)
        {
            GD.PrintErr($"[Sts2AutoRouteBridge] initialization failed: {ex}");
        }
    }
}
