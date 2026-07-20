using System.Collections.Concurrent;
using System.Threading;

namespace Sts2AutoBattleBridge;

public sealed class InMemoryGameActionQueue : IGameActionQueue
{
    private readonly ConcurrentQueue<QueuedAction> _queue = new();
    private long _sequence;

    public int Count => _queue.Count;

    public long Enqueue(ActionRequest action)
    {
        var sequence = Interlocked.Increment(ref _sequence);
        _queue.Enqueue(new QueuedAction(
            action.Type,
            action.CardInstanceId,
            action.TargetId,
            action.PotionId,
            sequence));
        return sequence;
    }

    public IReadOnlyList<QueuedAction> Drain()
    {
        var actions = new List<QueuedAction>();
        while (_queue.TryDequeue(out var action))
        {
            actions.Add(action);
        }

        return actions;
    }
}
