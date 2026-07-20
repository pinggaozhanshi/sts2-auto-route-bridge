namespace Sts2AutoBattleBridge;

public interface IRunStateProvider
{
    string GetRunStateJson();
}

public interface IMapNodeExecutor
{
    string SelectMapNodeJson(string requestJson);
}

