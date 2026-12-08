using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The components the vehicles share (the framework's): real items, each of a kind and a footprint, fitting every vehicle that has a
/// slot of that kind and size. A component says what it is and what it does to any vehicle; a vehicle's own file gives it its slots
/// and says what a component looks like on it and where its seats are. The files beside this one hold them by kind.
/// </summary>
static partial class Components
{
    /// <summary>
    /// The kinds of slot.
    /// </summary>
    public const string Engine = "engine", Tyres = "tyres", Suspension = "suspension", Drive = "drive", Gear = "gear",
        Propeller = "propeller", Rotor = "rotor", Armour = "armour", Frame = "frame", Cover = "cover", Gas = "gas", Steering = "steering",
        Bay = "bay", Sidecar = "sidecar", Carriage = "carriage", Body = "body", Deck = "deck", Pylon = "pylon", Hold = "hold";

    /// <summary>
    /// Where the debug menu's item picker lists the components: one category (the mod's name, not translated), and in it groups
    /// named after the slots they serve, so that a slot's name in a vehicle's window leads to its parts. A component's group is its
    /// kind's (<see cref="KindGroups"/>), an engine's its bay's (<see cref="EngineGroups"/>, by footprint).
    /// </summary>
    public const string PickerCategory = "MadBeep";

    static readonly Dictionary<string, string> KindGroups = new()
    {
        [Tyres] = "Wheels", [Gear] = "Wheels", [Suspension] = "Suspension", [Drive] = "Drive", [Propeller] = "Propellers",
        [Rotor] = "Rotors", [Armour] = "Armor", [Frame] = "Armor", [Sidecar] = "Sides", [Pylon] = "Sides", [Bay] = "Bays",
        [Carriage] = "Bays", [Body] = "Bays", [Deck] = "Bays", [Hold] = "Bays", [Cover] = "Other parts", [Gas] = "Other parts",
        [Steering] = "Other parts",
    };

    static readonly Dictionary<(int Width, int Height), string> EngineGroups = new()
    {
        [(4, 4)] = "Light engines", [(6, 4)] = "Light engines", [(8, 6)] = "Medium engines", [(10, 8)] = "Medium engines",
        [(12, 8)] = "Heavy engines", [(12, 20)] = "Heavy engines",
    };

    /// <summary>
    /// The picker's group <paramref name="component"/> is listed in (not translated).
    /// </summary>
    public static string Group(ComponentDefinition component) =>
        component.Kind == Engine ? EngineGroups[(component.Width, component.Height)] : KindGroups[component.Kind];

    /// <summary>
    /// The game's meshes the components lie on the ground as (and are drawn in their icons from) until they have meshes of their own.
    /// </summary>
    const string Motor = "Item_Motor.mesh", Cogs = "Item_Cogs.mesh", Hydraulics = "Item_Hydralic.mesh", Plating = "Item_Armor_Plating.mesh",
        Bars = "Item_Steel_Bars.mesh", Cloth = "Item_Fabric.mesh", Materials = "Item_Building_Materials.mesh", Chest = "chest.mesh";

    /// <summary>
    /// Every shared component.
    /// </summary>
    public static ComponentDefinition[] All => [.. Engines, .. Running, .. Fittings, .. Attachments];
}
