namespace Sts2AutoBattleBridge;

public interface IActionExecutor
{
    string ExecuteActionJson(string actionJson);

    string ExecuteActionBatchJson(string actionBatchJson);
}
