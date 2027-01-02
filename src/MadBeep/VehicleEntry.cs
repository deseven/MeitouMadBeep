using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What a vehicle's file gives the <see cref="Catalogue"/>: all the mod has to know of it. A new vehicle is such a file under <c>Vehicles/</c>, its id in
/// <see cref="MadBeepMod"/> and a place in the catalogue's list.
/// </summary>
/// <param name="Id">Its content id.</param>
/// <param name="Name">Its name in English.</param>
/// <param name="Top">Its picture from above.</param>
/// <param name="Chassis">Makes its definition of its id and its name: the chassis and its slots.</param>
/// <param name="Templates">Makes its own templates of its definition (null: it has none, as a vehicle without slots).</param>
sealed record VehicleEntry(string Id, string Name, TopView Top, Func<string, string, VehicleDefinition> Chassis, Func<VehicleDefinition, VehicleTemplate[]>? Templates)
{
    /// <summary>
    /// The components that are for this vehicle alone (null: it has none): every other vehicle's slots refuse them.
    /// </summary>
    public OwnParts? Own { get; init; }

    /// <summary>
    /// The slope a ground vehicle with an engine must pull up from rest on dirt to move at all (degrees, the framework's
    /// <see cref="VehicleDefinition.LeastClimb"/>): its power through its gearbox's first gear against its weight with the crew. The
    /// route planners take slopes up to it freely, so a vehicle that moves gets up what they send it over, mostly. Under it a light
    /// engine in a heavy chassis, or a weak one on an overdrive gearbox, does not move at all.
    /// </summary>
    const float LeastGroundClimb = 15;

    /// <summary>
    /// The prefix of every vehicle's id; what follows it names the vehicle's files.
    /// </summary>
    const string IdPrefix = "madbeep-";

    /// <summary>
    /// The definition with all that is the same for every vehicle. Its picture is a path in the mod's folder.
    /// </summary>
    public VehicleDefinition Made()
    {
        var made = Chassis(Id, Name);
        made = made with
        {
            Picture = $"pictures/madbeep_{Id[IdPrefix.Length..]}_top.png",
            PictureSize = Top.Height,
            LeastClimb = made.Medium == VehicleMedium.Ground && made.Power.Source == PowerSource.Engine ? LeastGroundClimb : made.LeastClimb,
            Slots = [.. made.Slots.Select(Guarded)],
        };
        return Templates is null ? made : made with { Templates = Templates(made) };
    }

    /// <summary>
    /// <paramref name="slot"/> refusing the parts that are another vehicle's own, beside what it refuses itself, and keeping the guns in its mounts off
    /// their gunners' heads (<see cref="Components.OnPosts"/>), after what it makes of a component itself.
    /// </summary>
    SlotDefinition Guarded(SlotDefinition slot) => slot with
    {
        Refuses = part => Catalogue.Owner(part) is { } owner && owner.Id != Id ? Refused : slot.Refuses?.Invoke(part),
        AdaptBeside = (kit, installed) => Components.OnPosts(slot.Id, slot.AdaptBeside?.Invoke(kit, installed) ?? kit, installed),
    };
}

/// <summary>
/// A vehicle's own components.
/// </summary>
/// <param name="Group">The item picker's group they are listed in (English, translated there), named after the vehicle.</param>
/// <param name="Parts">The components.</param>
sealed record OwnParts(string Group, params ComponentDefinition[] Parts);
