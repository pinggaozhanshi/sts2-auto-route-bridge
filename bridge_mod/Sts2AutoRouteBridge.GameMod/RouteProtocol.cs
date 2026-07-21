using System.Text.Json;
using System.Text.Json.Serialization;

namespace Sts2AutoRouteBridge;

public static class BridgeJson
{
    public static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        WriteIndented = false,
    };

    public static string Serialize<T>(T value) => JsonSerializer.Serialize(value, Options);

    public static T? Deserialize<T>(string json) => JsonSerializer.Deserialize<T>(json, Options);
}

public sealed record BridgeResult(bool Ok, string Message);

public sealed record HealthResult(bool Ok, string Service, string Version);

public sealed record MapNodeRequest(int Col, int Row, string? StateFingerprint = null);

public interface IRunStateProvider
{
    string GetRunStateJson();
}

public interface IMapNodeExecutor
{
    string SelectMapNodeJson(string requestJson);
}
