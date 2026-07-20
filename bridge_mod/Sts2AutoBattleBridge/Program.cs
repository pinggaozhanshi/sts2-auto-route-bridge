namespace Sts2AutoBattleBridge;

public static class Program
{
    public static void Main()
    {
        var server = new BridgeServer(new StubCombatStateProvider(), new StubActionExecutor());
        server.Start();
        Console.WriteLine("STS2 Auto Battle bridge listening on http://127.0.0.1:17320/");
        Console.WriteLine("Press Enter to stop.");
        Console.ReadLine();
        server.Stop();
    }
}
