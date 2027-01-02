using System.Collections;
using System.Reflection;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The mod's vehicles and parts as the tests use them: every fit there is to try, and what a definition is made of.
/// </summary>
static class Fleet
{
    public static readonly VehicleDefinition[] Vehicles = Catalogue.Vehicles;
    public static readonly ComponentDefinition[] Parts = Catalogue.Parts;

    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    public const float KmH = 1 / 0.36f;

    /// <summary>
    /// The mod's folder as it is installed.
    /// </summary>
    public static readonly string ModFolder = Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "../../../../../mod"));

    public static TheoryData<string> Ids => [.. Vehicles.Select(v => v.Id)];

    public static VehicleDefinition Vehicle(string id) => Vehicles.Single(v => v.Id == id);

    public static VehicleDefinition Stock(string id) => Vehicle(id).Stocked;

    /// <summary>
    /// The vehicle as template <paramref name="name"/> fits it.
    /// </summary>
    public static VehicleDefinition Fitted(this VehicleDefinition vehicle, string name) => vehicle.WithInstalled(vehicle.Template(name)!);

    /// <summary>
    /// The parts with turret mounts (a pedestal, a gun deck, a weapon arm).
    /// </summary>
    public static ComponentDefinition[] GunKits => [.. Parts.Where(c => c.Slots.Any(s => s.Kind == Components.Turret))];

    public static ComponentDefinition[] Guns => [.. Parts.Where(c => c.Kind == Components.Turret)];

    /// <summary>
    /// The vehicle as it comes, and with each part in each of its slots and with each slot empty, the others as they come.
    /// </summary>
    public static IEnumerable<(string What, VehicleDefinition Made)> Fits(VehicleDefinition vehicle)
    {
        var stock = vehicle.Slots.Where(s => s.Stock is not null).ToDictionary(s => s.Id, s => s.Stock!);
        yield return ($"{vehicle.Id} empty", vehicle.WithInstalled(new Dictionary<string, ComponentDefinition>()));
        foreach (var slot in vehicle.Slots)
            foreach (var part in Parts.Where(slot.Takes).Append(null))
            {
                var installed = new Dictionary<string, ComponentDefinition>(stock);
                installed.Remove(slot.Id);
                if (part is not null) installed[slot.Id] = part;
                yield return ($"{vehicle.Id} with {part?.Id ?? "nothing"} in {slot.Id}", vehicle.WithInstalled(installed));
            }
    }

    /// <summary>
    /// The mod's files (meshes, particle scripts, pictures) <paramref name="roots"/> name that are not in its folder: the game draws a mesh it
    /// doesn't have as nothing.
    /// </summary>
    public static IEnumerable<string> MissingFiles(IEnumerable<object> roots) =>
        roots.SelectMany(Strings).Select(s => Path.GetFileName(s.Text)).Where(f => f.StartsWith("madbeep_", StringComparison.Ordinal) && Path.HasExtension(f))
            .Distinct().Where(f => !s_files.Contains(f));

    static readonly HashSet<string> s_files = [.. Directory.EnumerateFiles(ModFolder, "*", SearchOption.AllDirectories).Select(f => Path.GetFileName(f)!)];

    /// <summary>
    /// Every text in <paramref name="root"/> and in whatever it holds, with the type and the name of the member it is in.
    /// </summary>
    public static IEnumerable<(string Type, string Member, string Text)> Strings(object root)
    {
        var seen = new HashSet<object>(ReferenceEqualityComparer.Instance);
        var left = new Stack<object>([root]);
        while (left.TryPop(out var item))
        {
            var type = item.GetType();
            if (!type.IsValueType && !seen.Add(item)) continue;
            if (item is IEnumerable items)
            {
                foreach (object? one in items)
                    if (one is string text) yield return (type.Name, "", text);
                    else if (one is not null && Holds(one.GetType())) left.Push(one);
                continue;
            }

            foreach (var (field, name) in s_fields.GetOrAdd(type, FieldsOf))
            {
                object? value = field.GetValue(item);
                if (value is string text) yield return (type.Name, name, text);
                else if (value is not null && Holds(value.GetType())) left.Push(value);
            }
        }
    }

    static readonly System.Collections.Concurrent.ConcurrentDictionary<Type, (FieldInfo, string)[]> s_fields = new();

    static (FieldInfo, string)[] FieldsOf(Type type)
    {
        var fields = new List<(FieldInfo, string)>();
        for (var t = type; t is not null; t = t.BaseType)
            fields.AddRange(t.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly)
                .Where(f => f.FieldType == typeof(string) || Holds(f.FieldType)).Select(f => (f, f.Name.TrimStart('<').Split('>')[0])));
        return [.. fields];
    }

    static bool Holds(Type type) => !type.IsPrimitive && !type.IsEnum && !typeof(Delegate).IsAssignableFrom(type)
        && !typeof(MemberInfo).IsAssignableFrom(type) && type.Namespace is not "System.Numerics";
}
