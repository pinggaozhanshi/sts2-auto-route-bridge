namespace Sts2AutoBattleBridge;

public sealed class StubCombatStateProvider : ICombatStateProvider
{
    public string GetCombatStateJson()
    {
        return """
        {
          "turn": 1,
          "seed": "bridge-stub",
          "player": {
            "id": "player",
            "name": "Player",
            "hp": 80,
            "max_hp": 80,
            "block": 0,
            "energy": 3,
            "max_energy": 3,
            "powers": {},
            "relics": [],
            "potions": []
          },
          "enemies": [],
          "hand": [],
          "draw_pile": [],
          "discard_pile": [],
          "exhaust_pile": [],
          "deck": []
        }
        """;
    }
}
