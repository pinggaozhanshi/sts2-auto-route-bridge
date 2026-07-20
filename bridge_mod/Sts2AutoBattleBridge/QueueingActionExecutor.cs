namespace Sts2AutoBattleBridge;

public sealed class QueueingActionExecutor : IActionExecutor
{
    private readonly IGameActionQueue _queue;

    public QueueingActionExecutor(IGameActionQueue queue)
    {
        _queue = queue;
    }

    public string ExecuteActionJson(string actionJson)
    {
        var action = BridgeJson.Deserialize<ActionRequest>(actionJson);
        var validation = Validate(action);
        if (validation is not null)
        {
            return validation;
        }

        _queue.Enqueue(action!);
        return BridgeJson.Serialize(new BridgeResult(true, "queued", _queue.Count));
    }

    public string ExecuteActionBatchJson(string actionBatchJson)
    {
        var batch = BridgeJson.Deserialize<ActionBatchRequest>(actionBatchJson);
        if (batch is null)
        {
            return BridgeJson.Serialize(new BridgeResult(false, "invalid action batch json"));
        }

        foreach (var action in batch.Actions)
        {
            var validation = Validate(action);
            if (validation is not null)
            {
                return validation;
            }
        }

        foreach (var action in batch.Actions)
        {
            _queue.Enqueue(action);
        }

        return BridgeJson.Serialize(new BridgeResult(true, "queued", _queue.Count));
    }

    private static string? Validate(ActionRequest? action)
    {
        if (action is null)
        {
            return BridgeJson.Serialize(new BridgeResult(false, "invalid action json"));
        }

        if (action.Type is not ("play_card" or "use_potion" or "end_turn" or "wait"))
        {
            return BridgeJson.Serialize(new BridgeResult(false, "unknown action type: " + action.Type));
        }

        if (action.Type == "play_card" && string.IsNullOrWhiteSpace(action.CardInstanceId))
        {
            return BridgeJson.Serialize(new BridgeResult(false, "play_card requires card_instance_id"));
        }

        if (action.Type == "use_potion" && string.IsNullOrWhiteSpace(action.PotionId))
        {
            return BridgeJson.Serialize(new BridgeResult(false, "use_potion requires potion_id"));
        }

        return null;
    }
}
