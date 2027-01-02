using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// Every vehicle and every component of the mod, made once (on first use): the data phase makes the components' records of them, and the mod's
/// initialization registers them.
/// </summary>
static class Catalogue
{
    /// <summary>
    /// The vehicles, in the order they are registered. Everything else about one is in its own file.
    /// </summary>
    public static readonly VehicleEntry[] Entries =
    [
        Rat.Entry, Geep.Entry, Puma.Entry, Mule.Entry, Hog.Entry, Foxhound.Entry, Cart.Entry, Rickshaw.Entry, Kayak.Entry, Dromedary.Entry,
        Pelican.Entry, Goby.Entry, Cod.Entry, Dogfish.Entry, Dugong.Entry, Cetus.Entry, Fly.Entry, Firefly.Entry, Cicada.Entry, Mwp1.Entry,
        Halo.Entry, Knot.Entry, Deadhead.Entry, Nodder.Entry, Biter.Entry, Bard.Entry, Blade.Entry, Brick.Entry, Loris.Entry, Ox.Entry,
        Pangolin.Entry, Bear.Entry, Furnace.Entry, Bones.Entry, Scabbard.Entry, Crayfish.Entry, Doc.Entry, Strider.Entry, Shell.Entry,
        Heron.Entry, Crab.Entry, Tar.Entry, Well.Entry, Kite.Entry, Skull.Entry, Shrimp.Entry, Derrick.Entry, Beam.Entry,
    ];

    /// <summary>
    /// The vehicles as the framework takes them.
    /// </summary>
    public static VehicleDefinition[] Vehicles => s_vehicles.Value;

    static readonly Lazy<VehicleDefinition[]> s_vehicles = new(() => [.. Entries.Select(e => e.Made())]);

    /// <summary>
    /// The components as the framework takes them.
    /// </summary>
    public static ComponentDefinition[] Parts => Components.All;

    static readonly Dictionary<string, VehicleEntry> Owners = Entries.SelectMany(e => e.Own?.Parts.Select(p => (p.Id, e)) ?? []).ToDictionary();

    /// <summary>
    /// The one vehicle <paramref name="component"/> is for, or null: a shared one.
    /// </summary>
    public static VehicleEntry? Owner(ComponentDefinition component) => Owners.GetValueOrDefault(component.Id);
}
