using Sts2AutoBattleBridge;

var queue = new InMemoryGameActionQueue();
var server = new BridgeServer(new StubCombatStateProvider(), new QueueingActionExecutor(queue));
server.Start();
Console.WriteLine("STS2 Auto Battle bridge host listening on http://127.0.0.1:17320/");
Console.WriteLine("Press Enter to stop.");
Console.ReadLine();
server.Stop();
