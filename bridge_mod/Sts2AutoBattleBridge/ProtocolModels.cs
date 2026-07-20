using System.Text.Json;
using System.Text.Json.Serialization;

namespace Sts2AutoBattleBridge;

public static class BridgeJson
{
    public static readonly JsonSerializerOptions Options = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
        DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
        WriteIndented = false
    };

    public static string Serialize<T>(T value)
    {
        return JsonSerializer.Serialize(value, Options);
    }

    public static T? Deserialize<T>(string json)
    {
        return JsonSerializer.Deserialize<T>(json, Options);
    }
}

public sealed record ActionRequest(
    string Type,
    string? CardInstanceId = null,
    string? TargetId = null,
    string? PotionId = null);

public sealed record ActionBatchRequest(
    IReadOnlyList<ActionRequest> Actions);

public sealed record BridgeResult(
    bool Ok,
    string Message,
    int? ActionCount = null);

public sealed record HealthResult(
    bool Ok,
    string Service,
    string Version);

public sealed record MapNodeRequest(
    int Col,
    int Row,
    string? StateFingerprint = null);
