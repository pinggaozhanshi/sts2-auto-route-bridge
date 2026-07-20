using System.Reflection;

var assemblyPath = args.FirstOrDefault(value => value.EndsWith(".dll", StringComparison.OrdinalIgnoreCase));
var assembly = assemblyPath is null ? Assembly.Load("sts2") : Assembly.LoadFrom(Path.GetFullPath(assemblyPath));
args = args.Where(value => !value.EndsWith(".dll", StringComparison.OrdinalIgnoreCase)).ToArray();
if (assemblyPath is not null && args.Length == 0)
{
    foreach (var exportedType in assembly.GetExportedTypes())
    {
        var attributes = string.Join(", ", exportedType.GetCustomAttributesData().Select(attribute => attribute.AttributeType.FullName));
        Console.WriteLine($"TYPE {exportedType.FullName} ATTRS [{attributes}]");
        foreach (var method in exportedType.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance | BindingFlags.DeclaredOnly))
        {
            var methodAttributes = string.Join(", ", method.GetCustomAttributesData().Select(attribute => attribute.AttributeType.FullName));
            if (methodAttributes.Length > 0)
                Console.WriteLine($"  METHOD {method} ATTRS [{methodAttributes}]");
        }
    }
    return;
}
var requested = args.Length == 0
    ? new[]
    {
        "MegaCrit.Sts2.Core.Map.ActMap",
        "MegaCrit.Sts2.Core.Map.MapPoint",
        "MegaCrit.Sts2.Core.Map.MapCoord",
        "MegaCrit.Sts2.Core.Map.MapPointType",
        "MegaCrit.Sts2.Core.Runs.RunState",
        "MegaCrit.Sts2.Core.Nodes.NRun",
        "MegaCrit.Sts2.Core.Nodes.Screens.Map.NMapScreen",
        "MegaCrit.Sts2.Core.Nodes.Screens.Map.NMapPoint",
        "MegaCrit.Sts2.Core.GameActions.VoteForMapCoordAction",
        "MegaCrit.Sts2.Core.GameActions.MoveToMapCoordAction",
        "MegaCrit.Sts2.Core.GameActions.GameAction",
        "MegaCrit.Sts2.Core.GameActions.ActionQueueSet"
    }
    : args;

foreach (var typeName in requested)
{
    var type = assembly.GetType(typeName);
    Console.WriteLine($"\n=== {typeName} ===");
    if (type is null)
    {
        Console.WriteLine("NOT FOUND");
        continue;
    }

    foreach (var constructor in type.GetConstructors(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance))
        Console.WriteLine($"CTOR {constructor}");
    foreach (var property in type.GetProperties(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance))
        Console.WriteLine($"PROP {property.PropertyType.FullName} {property.Name} get={property.GetMethod?.IsPublic} set={property.SetMethod?.IsPublic}");
    foreach (var field in type.GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance))
        Console.WriteLine($"FIELD {field.FieldType.FullName} {field.Name} public={field.IsPublic}");
    foreach (var method in type.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance | BindingFlags.DeclaredOnly))
        Console.WriteLine($"METHOD {method}");
}
