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
        Propeller = "propeller", Thrusters = "thrusters", Rotor = "rotor", Armour = "armour", Cover = "cover", Gas = "gas",
        Steering = "steering", Bay = "bay", Sidecar = "sidecar", Carriage = "carriage", Body = "body", Deck = "deck", Pylon = "pylon",
        Hold = "hold", EngineUpgrade = "engine-upgrade", GearboxKind = "gearbox", Legs = "legs", Pod = "pod", Turret = "turret", TankKind = "tank",
        MotorKind = "motor", BatteryKind = "battery", WaterKind = "water", CarbonKind = "carbon";

    /// <summary>
    /// Where the debug menu's item picker lists the components: one category (the mod's name, not translated), and in it groups
    /// named "{what}: {type}", or "{what}" alone where it has no types. The parts many vehicles share are in groups by what they are
    /// (<see cref="KindGroups"/>, named after the slots they go into; the engines and what else comes in their tiers by tier, <see cref="TierGroups"/>);
    /// a part only one vehicle takes is in that vehicle's own group (<see cref="OwnParts"/>).
    /// </summary>
    public const string PickerCategory = "MadBeep";

    static readonly Dictionary<string, string> KindGroups = new()
    {
        [Tyres] = "Wheels", [Suspension] = "Suspension", [Drive] = "Optional upgrades", [Propeller] = "Propellers", [Armour] = "Armor",
        [Thrusters] = "Thrusters", [Turret] = "Weapons", [Rotor] = "Rotors", [Gear] = "Tracks",
    };

    static readonly Dictionary<(string Kind, EngineTier Tier), string> TierGroups = new()
    {
        [(Engine, EngineTier.Light)] = "Engines: light", [(Engine, EngineTier.Medium)] = "Engines: medium", [(Engine, EngineTier.Heavy)] = "Engines: heavy",
        [(EngineUpgrade, EngineTier.Light)] = "Engine components: light", [(EngineUpgrade, EngineTier.Medium)] = "Engine components: medium",
        [(EngineUpgrade, EngineTier.Heavy)] = "Engine components: heavy",
        [(GearboxKind, EngineTier.Light)] = "Gearboxes: light", [(GearboxKind, EngineTier.Medium)] = "Gearboxes: medium",
        [(GearboxKind, EngineTier.Heavy)] = "Gearboxes: heavy",
        [(TankKind, EngineTier.Light)] = "Fuel tanks: light", [(TankKind, EngineTier.Medium)] = "Fuel tanks: medium",
        [(TankKind, EngineTier.Heavy)] = "Fuel tanks: heavy",
        [(MotorKind, EngineTier.Light)] = "Motors: light", [(MotorKind, EngineTier.Medium)] = "Motors: medium", [(MotorKind, EngineTier.Heavy)] = "Motors: heavy",
        [(BatteryKind, EngineTier.Light)] = "Batteries: light", [(BatteryKind, EngineTier.Medium)] = "Batteries: medium",
        [(BatteryKind, EngineTier.Heavy)] = "Batteries: heavy",
        [(WaterKind, EngineTier.Light)] = "Water tanks: light", [(WaterKind, EngineTier.Medium)] = "Water tanks: medium",
        [(WaterKind, EngineTier.Heavy)] = "Water tanks: heavy",
        [(CarbonKind, EngineTier.Light)] = "Carbon bunkers: light", [(CarbonKind, EngineTier.Medium)] = "Carbon bunkers: medium",
        [(CarbonKind, EngineTier.Heavy)] = "Carbon bunkers: heavy",
    };

    /// <summary>
    /// The picker's group <paramref name="component"/> is listed in (not translated).
    /// </summary>
    public static string Group(ComponentDefinition component) =>
        Catalogue.Owner(component)?.Own is { } own ? own.Group
        : component.Kind == Engine ? TierGroups[(Engine, TierOf(component))]
        : component.Kind == EngineUpgrade ? TierGroups[(EngineUpgrade, UpgradeTier(component))]
        : component.Kind == GearboxKind ? TierGroups[(GearboxKind, GearboxTier(component))]
        : component.Kind is TankKind or MotorKind or BatteryKind or WaterKind or CarbonKind ? TierGroups[(component.Kind, TankTier(component))]
        : KindGroups[component.Kind];

    /// <summary>
    /// The engine tier an upgrade is for (by the side of its footprint).
    /// </summary>
    public static EngineTier UpgradeTier(ComponentDefinition upgrade) => Enum.GetValues<EngineTier>().First(t => UpgradeSide(t) == upgrade.Width);

    /// <summary>
    /// The game's meshes the components lie on the ground as (and are drawn in their icons from) until they have meshes of their own.
    /// </summary>
    const string Plating = "Item_Armor_Plating.mesh",
        Bars = "Item_Steel_Bars.mesh", Cloth = "Item_Fabric.mesh", Materials = "Item_Building_Materials.mesh", Chest = "chest.mesh";

    /// <summary>
    /// Every shared component.
    /// </summary>
    public static ComponentDefinition[] All => field ??=
        [
            .. new[]
            {
                Engines, EngineUpgrades.All, Gearboxes, Tanks, Motors, Batteries, SteamStores, TyreSets, Running, Mwp1Legs,
                Fittings, Attachments, Turrets, Launchers,
            }.SelectMany(c => c).Select(c => c with { Description = Description(c) }),
        ];

    /// <summary>
    /// A row of a part's tooltip: <paramref name="label"/> is translated, <paramref name="value"/> shown as given.
    /// Work a value out of the number the part's <c>Apply</c> uses, don't type it in again.
    /// </summary>
    static ComponentDetail Detail(string label, string value = "", float watts = 0) => new(label, value, watts);

    /// <summary>
    /// A factor as the change it makes, in whole percent ("+20%", "-15%").
    /// </summary>
    static string Change(float factor) =>
        (MathF.Round((factor - 1) * 100) is var percent && percent > 0 ? "+" : "") + percent.ToString("0", System.Globalization.CultureInfo.InvariantCulture) + "%";

    /// <summary>
    /// The rows a factor gives: none when it changes nothing.
    /// </summary>
    static IEnumerable<ComponentDetail> Changed(string label, float factor) => MathF.Abs(factor - 1) < 0.005f ? [] : [Detail(label, Change(factor))];
}
