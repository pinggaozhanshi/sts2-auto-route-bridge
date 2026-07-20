namespace Sts2AutoBattleBridge;

public interface IGameActionQueue
{
    int Count { get; }

    long Enqueue(ActionRequest action);

    IReadOnlyList<QueuedAction> Drain();
}
