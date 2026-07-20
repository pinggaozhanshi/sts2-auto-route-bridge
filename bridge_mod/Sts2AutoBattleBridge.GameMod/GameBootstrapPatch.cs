using Godot;
using HarmonyLib;
using MegaCrit.Sts2.Core.Nodes;

namespace Sts2AutoRouteBridge;

[HarmonyPatch(typeof(NGame), nameof(NGame._Ready))]
internal static class GameBootstrapPatch
{
    [HarmonyPostfix]
    private static void Postfix(NGame __instance)
    {
        EnsureAttached(__instance);
    }

    internal static void EnsureAttached(NGame game)
    {
        if (game.GetNodeOrNull<RouteBridgeNode>("Sts2AutoRouteBridge") is not null)
            return;
        var node = new RouteBridgeNode { Name = "Sts2AutoRouteBridge" };
        game.AddChild(node);
    }
}
