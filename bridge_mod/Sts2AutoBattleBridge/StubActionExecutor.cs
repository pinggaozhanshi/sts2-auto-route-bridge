namespace Sts2AutoBattleBridge;

public sealed class StubActionExecutor : IActionExecutor
{
    private int _actionCount;

    public string ExecuteActionJson(string actionJson)
    {
        var action = BridgeJson.Deserialize<ActionRequest>(actionJson);
        return ExecuteAction(action);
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
            var resultJson = ExecuteAction(action);
            var result = BridgeJson.Deserialize<BridgeResult>(resultJson);
            if (result?.Ok != true)
            {
                return resultJson;
            }
        }

        return BridgeJson.Serialize(new BridgeResult(true, "stub batch accepted", _actionCount));
    }

    private string ExecuteAction(ActionRequest? action)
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

        _actionCount++;
        return BridgeJson.Serialize(new BridgeResult(true, "stub accepted", _actionCount));
    }
}
