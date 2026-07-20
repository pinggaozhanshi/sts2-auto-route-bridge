namespace Sts2AutoBattleBridge;

public sealed record QueuedAction(
    string Type,
    string? CardInstanceId,
    string? TargetId,
    string? PotionId,
    long Sequence);
