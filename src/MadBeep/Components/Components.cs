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
        Hold = "hold", EngineUpgrade = "engine-upgrade", GearboxKind = "gearbox", Legs = "legs", Pod = "pod", Turret = "turret", TankKind = "tank";

    /// <summary>
    /// Where the debug menu's item picker lists the components: one category (the mod's name, not translated), and in it groups
    /// named "{what}: {type}", or "{what}" alone where it has no types. The parts many vehicles share are in groups by what they are
    /// (<see cref="KindGroups"/>, named after the slots they go into; the engines and their upgrades by tier, <see cref="TierGroups"/>);
    /// a part only one vehicle takes is in that vehicle's own group (<see cref="VehicleGroups"/>).
    /// </summary>
    public const string PickerCategory = "MadBeep";

    static readonly Dictionary<string, string> KindGroups = new()
    {
        [Tyres] = "Wheels", [Suspension] = "Suspension", [Drive] = "Optional upgrades", [Propeller] = "Propellers", [Armour] = "Armor",
        [Thrusters] = "Thrusters", [Turret] = "Weapons",
    };

    /// <summary>
    /// The group the weapons' ammunition is listed in (<see cref="AddAmmoPicker"/>).
    /// </summary>
    const string AmmoGroupName = "Ammo";

    static readonly Dictionary<(string Kind, EngineTier Tier), string> TierGroups = new()
    {
        [(Engine, EngineTier.Light)] = "Engines: light", [(Engine, EngineTier.Medium)] = "Engines: medium", [(Engine, EngineTier.Heavy)] = "Engines: heavy",
        [(EngineUpgrade, EngineTier.Light)] = "Engine components: light", [(EngineUpgrade, EngineTier.Medium)] = "Engine components: medium",
        [(EngineUpgrade, EngineTier.Heavy)] = "Engine components: heavy",
        [(GearboxKind, EngineTier.Light)] = "Gearboxes: light", [(GearboxKind, EngineTier.Medium)] = "Gearboxes: medium",
        [(GearboxKind, EngineTier.Heavy)] = "Gearboxes: heavy",
        [(TankKind, EngineTier.Light)] = "Fuel tanks: light", [(TankKind, EngineTier.Medium)] = "Fuel tanks: medium",
        [(TankKind, EngineTier.Heavy)] = "Fuel tanks: heavy",
    };

    /// <summary>
    /// The vehicles' own parts, each group named after its vehicle.
    /// </summary>
    static readonly Dictionary<string, string> VehicleGroups = new()
    {
        ["Rat"] = "Rat: components", ["Geep"] = "Geep: components", ["Puma"] = "Puma: components", ["Mule"] = "Mule: components",
        ["Hog"] = "Hog: components", ["Foxhound"] = "Foxhound: components", ["Rickshaw"] = "Rickshaw: components", ["Goby"] = "Goby: components",
        ["Cod"] = "Cod: components", ["Dogfish"] = "Dogfish: components", ["Fly"] = "Fly: components", ["Firefly"] = "Firefly: components",
        ["Cicada"] = "Cicada: components", ["MWP1"] = "MWP1: components",
    };

    static Dictionary<string, string> Owners => field ??= new(
    [
        .. Own("Rat", RatBench, RatTrunk, RatTurret),
        .. Own("Geep", Hardtop),
        .. Own("Puma", PumaBenches, PumaRacks, PumaGunTub),
        .. Own("Mule", CoveredBed, PassengerBox, GunPlatform, MuleTanker),
        .. Own("Hog", HalfTrackBogies, FullTrack, TroopCabin, GunDeck),
        .. Own("Foxhound", BikeAllTerrainTyres, BikeOffRoadTyres, BikePaddleTyres, StockForks, OffRoadForks, LongForks, PassengerSidecar, GunSidecar, CargoSidecar),
        .. Own("Rickshaw", PassengerSeat, CargoBox),
        .. Own("Goby", GobyBench, GobyTrunk, GobyTurret),
        .. Own("Cod", CodBenches, CodRacks, CodGunTub),
        .. Own("Dogfish", CrewCabin, DeckCargo, TripleGunDeck, DeckBenches, TwinGunDeck),
        .. Own("Fly", ScrapBlades, LongBlades),
        .. Own("Firefly", BroadScrapBlades, BroadLongBlades, DoorGun, LashedCargo),
        .. Own("Cicada", SideCells, TailFins),
        .. Own("MWP1", ForwardLegs, ReverseLegs, SpiderLegs, QuadLegs, Mwp1CargoPod, Mwp1Arm, Mwp1Launcher),
    ]);

    static IEnumerable<KeyValuePair<string, string>> Own(string vehicle, params ComponentDefinition[] parts) =>
        parts.Select(p => KeyValuePair.Create(p.Id, VehicleGroups[vehicle]));

    /// <summary>
    /// The vehicle whose own part <paramref name="component"/> is (its name, as the vehicle is called in English), or null for a shared one.
    /// </summary>
    public static string? Owner(ComponentDefinition component) =>
        Owners.TryGetValue(component.Id, out var group) ? VehicleGroups.First(g => g.Value == group).Key : null;

    /// <summary>
    /// The picker's group <paramref name="component"/> is listed in (not translated).
    /// </summary>
    public static string Group(ComponentDefinition component) =>
        Owners.TryGetValue(component.Id, out var own) ? own
        : component.Kind == Engine ? TierGroups[(Engine, TierOf(component))]
        : component.Kind == EngineUpgrade ? TierGroups[(EngineUpgrade, UpgradeTier(component))]
        : component.Kind == GearboxKind ? TierGroups[(GearboxKind, GearboxTier(component))]
        : component.Kind == TankKind ? TierGroups[(TankKind, TankTier(component))]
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
    public static ComponentDefinition[] All =>
        [.. new[] { Engines, EngineUpgrades.All, Gearboxes, Tanks, Running, Fittings, Attachments, Turrets, Launchers }.SelectMany(c => c).Select(c => c with { Description = Description(c) })];

    /// <summary>
    /// What the shared parts do, as their items' descriptions say (the vehicles that take one are in its tooltip: the framework's).
    /// </summary>
    static (ComponentDefinition Part, string Text)[] Descriptions => field ??=
    [
        (ScrapPlates, "Salvaged plates welded over the worst gaps: 20% more health."),
        (ArmourPlates, "Bolted steel panels over the vital parts: 50% more health, and it takes a harder crash."),
        (HeavyPlating, "Thick slabs over nearly everything: twice the health, and it takes a much harder crash. Only vehicles built for it carry it."),
        (StockSprings, "The suspension a vehicle comes with."),
        (OffRoadSprings, "Longer travel for rough ground: the vehicle rides higher and keeps its wheels down."),
        (LongSprings, "The longest travel and the highest ride, for the roughest ground. Only the bigger vehicles take it."),
        (TransferCase, "A transfer case and shafts that drive every wheel: a better hold on loose ground and slopes."),
        .. Typed(AllTerrainTread, AllTerrainText), .. Typed(OffRoadTread, OffRoadTyresText),
        .. Typed(PaddleTread, PaddleText), .. Typed(BalloonTread, BalloonText), .. Typed(TrackTread, TracksText),
        (LightGearbox, StandardText), (MediumGearbox, StandardText), (HeavyGearbox, StandardText),
        (LightLowGearbox, LowText), (MediumLowGearbox, LowText), (HeavyLowGearbox, LowText),
        (LightOverdriveGearbox, OverdriveText), (MediumOverdriveGearbox, OverdriveText), (HeavyOverdriveGearbox, OverdriveText),
        (LightTank, StockTankText), (MediumTank, StockTankText), (HeavyTank, StockTankText),
        (LightEnlargedTank, EnlargedTankText), (MediumEnlargedTank, EnlargedTankText), (HeavyEnlargedTank, EnlargedTankText),
        (LightLongRangeTank, LongRangeTankText), (MediumLongRangeTank, LongRangeTankText), (HeavyLongRangeTank, LongRangeTankText),
        (MuleTanker, "A tank on the bed that carries 4,000 l of fuel: workers draw from it to refuel other vehicles and pour spare fuel back into it."),
        (StockScrew, "A plain propeller."),
        (LargeStockScrew, "A plain propeller."),
        (FastScrew, "A smaller propeller of coarse pitch: it pulls less from rest but keeps pushing at speed, so it is faster only with power to spare; the boat turns slower."),
        (LargeFastScrew, "A smaller propeller of coarse pitch: it pulls less from rest but keeps pushing at speed, so it is faster only with power to spare; the boat turns slower."),
        (TugScrew, "A big propeller of fine pitch: it pulls hard from rest and the boat turns faster, but its push runs out early, so a fast boat is slower on it."),
        (LargeTugScrew, "A big propeller of fine pitch: it pulls hard from rest and the boat turns faster, but its push runs out early, so a fast boat is slower on it."),
        (MediumThrusters, ThrustersText), (LargeThrusters, ThrustersText),
        (MediumHighPerformanceThrusters, HighPerformanceThrustersText), (LargeHighPerformanceThrusters, HighPerformanceThrustersText),
        (MountedCrossbow, "A heavy crossbow on a swivel. It needs no electricity."),
        (MountedCrossbowMk2, "A stronger crossbow on a swivel that shoots farther. It needs no electricity."),
        (HarpoonTurret, "A harpoon gun, easy to handle and quick to reload. It needs electricity."),
        (HarpoonTurretMk2, "A harpoon gun with more power. It needs more electricity."),
        (DoubleHarpoonTurret, "Two barrels for two shots, each a little weaker. It needs electricity."),
        (MultiHarpoonTurret, "Six barrels fired one after another, at a shorter range. It needs a lot of electricity."),
        (MachineGun, "A heavy machine gun: two shots a second for as long as it has rounds, never stopping to reload. Each shot uses a 12.7mm round from the vehicle's ammo store, a can's before a crate's. It needs no electricity."),
        (GatlingGun, "A Gatling gun: six barrels an electric drive spins, twenty shots a second once they are up to speed, which takes a moment. Its rifle rounds go through little armor and spray wide: poor against one man, murderous against a crowd. Each shot uses a 7.62mm round from the vehicle's ammo store. It needs electricity."),
        (Mwp1Launcher, "A turntable on the back with a box of twenty rocket tubes, worked by the pilot: it lobs its rockets into crowds 30 to 150 m off, all twenty in a ripple, and only at three enemies or more with no friends near them. Then it reloads a tube every 2 seconds from the 80mm rockets in the vehicle's ammo store. It needs a little electricity."),
    ];

    const string AllTerrainText = "The tires a vehicle comes with: a mild block tread, fair on roads and on loose ground alike.",
        OffRoadTyresText = "Deep lugs: far better on sand and ash, worse on roads, slower and turning wider.",
        PaddleText = "Tall paddles that scoop through sand like nothing else, but slip on hard floors.",
        BalloonText = "Fat low-pressure tires that ride over shallow water, ash and soft sand, but are slow and sluggish on hard ground.",
        TracksText = "Track units in place of the wheels: they hold on any ground, but they are slow, hard to turn and take part of the engine's power.";

    /// <summary>
    /// Every set of tyres of a type, each with its description.
    /// </summary>
    static IEnumerable<(ComponentDefinition Part, string Text)> Typed(Tread tread, string text) =>
        Running.Where(c => SetOf(c)?.Tread == tread).Select(c => (c, text));

    const string StandardText = "The gearbox a vehicle comes with: a fair pull and a top speed over what its stock engine makes.",
        LowText = "Low gears: a hard pull from rest and up hills, so a weak engine moves a heavy load, but a low top speed.",
        OverdriveText = "Tall gears for a high top speed, but a weak pull: it wants a strong engine, and on a weak one the vehicle does not move.";

    const string ThrustersText = "Tunnel thrusters across the bow and the stern, driven off the engines: the ship moves sideways and turns on the spot. Without them it cannot move sideways.",
        HighPerformanceThrustersText = "Bigger motors on the same tunnels, driven harder off the engines: half as much push again, so the ship moves sideways and turns on the spot faster.";

    const string StockTankText = "The fuel tank a vehicle comes with: a plain welded drum.",
        EnlargedTankText = "A longer tank strapped in place: more fuel for some more weight.",
        LongRangeTankText = "A twin saddle tank for long trips: the most fuel, and the heaviest. Full tanks make a vehicle slower.";

    /// <summary>
    /// A row of a part's tooltip: <paramref name="label"/> is translated, <paramref name="value"/> shown as given.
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

    static string Description(ComponentDefinition part) => Descriptions.FirstOrDefault(d => d.Part.Id == part.Id).Text ?? part.Description;
}
