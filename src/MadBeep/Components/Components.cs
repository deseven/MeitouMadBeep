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
    /// a part only one vehicle takes is in that vehicle's own group (<see cref="VehicleGroups"/>).
    /// </summary>
    public const string PickerCategory = "MadBeep";

    static readonly Dictionary<string, string> KindGroups = new()
    {
        [Tyres] = "Wheels", [Suspension] = "Suspension", [Drive] = "Optional upgrades", [Propeller] = "Propellers", [Armour] = "Armor",
        [Thrusters] = "Thrusters", [Turret] = "Weapons", [Rotor] = "Rotors", [Gear] = "Tracks",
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
        [(MotorKind, EngineTier.Light)] = "Motors: light", [(MotorKind, EngineTier.Medium)] = "Motors: medium", [(MotorKind, EngineTier.Heavy)] = "Motors: heavy",
        [(BatteryKind, EngineTier.Light)] = "Batteries: light", [(BatteryKind, EngineTier.Medium)] = "Batteries: medium",
        [(BatteryKind, EngineTier.Heavy)] = "Batteries: heavy",
        [(WaterKind, EngineTier.Light)] = "Water tanks: light", [(WaterKind, EngineTier.Medium)] = "Water tanks: medium",
        [(WaterKind, EngineTier.Heavy)] = "Water tanks: heavy",
        [(CarbonKind, EngineTier.Light)] = "Carbon bunkers: light", [(CarbonKind, EngineTier.Medium)] = "Carbon bunkers: medium",
        [(CarbonKind, EngineTier.Heavy)] = "Carbon bunkers: heavy",
    };

    /// <summary>
    /// The vehicles' own parts, each group named after its vehicle.
    /// </summary>
    static readonly Dictionary<string, string> VehicleGroups = new()
    {
        ["Rat"] = "Rat: components", ["Geep"] = "Geep: components", ["Puma"] = "Puma: components", ["Mule"] = "Mule: components",
        ["Hog"] = "Hog: components", ["Foxhound"] = "Foxhound: components", ["Rickshaw"] = "Rickshaw: components", ["Goby"] = "Goby: components",
        ["Cod"] = "Cod: components", ["Dogfish"] = "Dogfish: components", ["Firefly"] = "Firefly: components",
        ["Cicada"] = "Cicada: components", ["MWP1"] = "MWP1: components",
        ["Halo"] = "Halo: components",
        ["Knot"] = "Knot: components",
        ["Deadhead"] = "Deadhead: components",
        ["Keg"] = "Keg: components",
        ["Biter"] = "Biter: components",
        ["Bard"] = "Bard: components",
        ["Blade"] = "Blade: components",
        ["Brick"] = "Brick: components",
        ["Loris"] = "Loris: components",
        ["Ox"] = "Ox: components",
        ["Pangolin"] = "Pangolin: components",
        ["Bear"] = "Bear: components",
        ["Furnace"] = "Furnace: components",
        ["Scabbard"] = "Scabbard: components",
        ["Crayfish"] = "Crayfish: components",
        ["Doc"] = "Doc: components",
        ["Strider"] = "Strider: components",
        ["Shell"] = "Shell: components",
        ["Heron"] = "Heron: components",
        ["Crab"] = "Crab: components",
        ["Tar"] = "Tar: components",
        ["Skull"] = "Skull: components",
        ["Shrimp"] = "Shrimp: components",
        ["Derrick"] = "Derrick: components",
        ["Beam"] = "Beam: components",
    };

    static Dictionary<string, string> Owners => field ??= new(
    [
        .. Own("Rat", RatBench, RatTrunk, RatTurret),
        .. Own("Geep", Hardtop),
        .. Own("Puma", PumaBenches, PumaRacks, PumaGunTub),
        .. Own("Mule", CoveredBed, PassengerBox, GunPlatform, MuleTanker),
        .. Own("Hog", HalfTrackBogies, TroopCabin, GunDeck),
        .. Own("Foxhound", PassengerSidecar, GunSidecar, CargoSidecar),
        .. Own("Rickshaw", PassengerSeat, CargoBox),
        .. Own("Goby", GobyBench, GobyTrunk, GobyTurret),
        .. Own("Cod", CodBenches, CodRacks, CodGunTub),
        .. Own("Dogfish", CrewCabin, DeckCargo, TripleGunDeck, DeckBenches, TwinGunDeck),
        .. Own("Firefly", DoorGun, LashedCargo),
        .. Own("Cicada", SideCells, TailFins),
        .. Own("Halo", HaloBench, HaloTrunk, HaloTurret),
        .. Own("Knot", KnotBench, KnotTrunk, KnotTurret),
        .. Own("Deadhead", DeadheadBenches, DeadheadRacks, DeadheadGunTub),
        .. Own("Keg", NodderBenches, NodderRacks, NodderGunTub),
        .. Own("Biter", BiterBenches, BiterRacks, BiterGunDeck),
        .. Own("Bard", BardBenches, BardRacks, BardGunTub),
        .. Own("Blade", BladeBench, BladeTrunk, BladeTurret),
        .. Own("Brick", BrickBed, BrickBox, BrickGuns),
        .. Own("Loris", LorisBed, LorisBenches, LorisGuns, LorisTanker, LorisFrontGun),
        .. Own("Ox", OxCover, OxBenches, OxGuns),
        .. Own("Pangolin", PangolinTroopCabin, PangolinGunDeck),
        .. Own("Bear", BearHold, BearTroopCabin, BearGunDeck),
        .. Own("Furnace", FurnaceRacks, FurnaceBenches, FurnaceGunDeck),
        .. Own("Scabbard", ScabbardSidecar, ScabbardGunSidecar, ScabbardCargoSidecar),
        .. Own("Crayfish", CrayfishCrewCabin, CrayfishDeckCargo, CrayfishTripleGunDeck, CrayfishDeckBenches, CrayfishTwinGunDeck),
        .. Own("Doc", DocBenches, DocCrates, DocGunTub),
        .. Own("Strider", StriderBench, StriderNet),
        .. Own("Shell", ShellBench, ShellTrunk, ShellTurret),
        .. Own("Heron", HeronBenches, HeronRacks, HeronGunTub),
        .. Own("Crab", CrabBenches, CrabRacks, CrabGunTub, CrabRoofTub, CrabRoofRack),
        .. Own("Tar", TarBenches, TarRacks),
        .. Own("Skull", SkullDoorGun, SkullCargoNet),
        .. Own("Shrimp", ShrimpDoorGun, ShrimpCargoNet),
        .. Own("Derrick", DerrickDoorGun, DerrickCargoNet),
        .. Own("Beam", BeamDoorGun, BeamCargoNet),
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
    public static ComponentDefinition[] All =>
        [
            .. new[]
            {
                Engines, EngineUpgrades.All, Gearboxes, Tanks, Motors, Batteries, SteamStores, Running, Fittings, Attachments, Turrets, Launchers,
            }.SelectMany(c => c).Select(c => c with { Description = Description(c) }),
        ];

    /// <summary>
    /// What the parts are good for and what they cost, as their items' descriptions say: a short sentence or two, without what the
    /// tooltip lists under it (the framework's figures, ammunition and fits, the part's own <see cref="ComponentDefinition.Details"/>).
    /// </summary>
    static (ComponentDefinition Part, string Text)[] Descriptions => field ??=
    [
        (ScrapPlates, "Salvaged plates welded over the worst gaps: a little protection for little weight."),
        (ArmourPlates, "Bolted steel panels over the vital parts: solid protection, at over twice the weight of scrap."),
        (HeavyPlating, "Thick slabs over nearly everything: the best protection there is, and a great deal of weight."),
        (StockSprings, PlainSpringsText),
        (OffRoadSprings, "Longer springs that keep the wheels on rough ground. The vehicle rides higher on them."),
        (LongSprings, "The longest springs and the highest ride, for the roughest ground. The heaviest too."),
        (TransferCase, "A transfer case and extra shafts: a better pull on loose ground and up slopes, for a little weight."),
        .. Typed(AllTerrainTread, AllTerrainText), .. Typed(OffRoadTread, OffRoadTyresText),
        .. Typed(PaddleTread, PaddleText), .. Typed(BalloonTread, BalloonText), .. Typed(TrackTread, TracksText),
        (LightGearbox, StandardText), (MediumGearbox, StandardText), (HeavyGearbox, StandardText),
        (LightLowGearbox, LowText), (MediumLowGearbox, LowText), (HeavyLowGearbox, LowText),
        (LightOverdriveGearbox, OverdriveText), (MediumOverdriveGearbox, OverdriveText), (HeavyOverdriveGearbox, OverdriveText),
        (LightTank, StockTankText), (MediumTank, StockTankText), (HeavyTank, StockTankText),
        (LightEnlargedTank, EnlargedTankText), (MediumEnlargedTank, EnlargedTankText), (HeavyEnlargedTank, EnlargedTankText),
        (LightLongRangeTank, LongRangeTankText), (MediumLongRangeTank, LongRangeTankText), (HeavyLongRangeTank, LongRangeTankText),
        (LightMotor1, Motor1Text), (MediumMotor1, Motor1Text), (HeavyMotor1, Motor1Text),
        (LightMotor2, Motor2Text), (MediumMotor2, Motor2Text), (HeavyMotor2, Motor2Text),
        (LightMotor3, Motor3Text), (MediumMotor3, Motor3Text), (HeavyMotor3, Motor3Text),
        (LightBattery, StandardBatteryText), (MediumBattery, StandardBatteryText), (HeavyBattery, StandardBatteryText),
        (LightDenseBattery, DenseBatteryText), (MediumDenseBattery, DenseBatteryText), (HeavyDenseBattery, DenseBatteryText),
        (LightFastBattery, FastBatteryText), (MediumFastBattery, FastBatteryText), (HeavyFastBattery, FastBatteryText),
        (LightWaterTank, StockWaterText), (MediumWaterTank, StockWaterText), (HeavyWaterTank, StockWaterText),
        (LightEnlargedWaterTank, EnlargedWaterText), (MediumEnlargedWaterTank, EnlargedWaterText), (HeavyEnlargedWaterTank, EnlargedWaterText),
        (LightLongRangeWaterTank, LongRangeWaterText), (MediumLongRangeWaterTank, LongRangeWaterText), (HeavyLongRangeWaterTank, LongRangeWaterText),
        (LightBunker, StockBunkerText), (MediumBunker, StockBunkerText), (HeavyBunker, StockBunkerText),
        (LightEnlargedBunker, EnlargedBunkerText), (MediumEnlargedBunker, EnlargedBunkerText), (HeavyEnlargedBunker, EnlargedBunkerText),
        (LightLongRangeBunker, LongRangeBunkerText), (MediumLongRangeBunker, LongRangeBunkerText), (HeavyLongRangeBunker, LongRangeBunkerText),
        (MuleTanker, "A fuel truck's tank: workers refuel other vehicles from it. The Mule's own engine doesn't use it."),
        (StockScrew, StockScrewText),
        (LargeStockScrew, StockScrewText),
        (FastScrew, FastScrewText),
        (LargeFastScrew, FastScrewText),
        (TugScrew, TugScrewText),
        (LargeTugScrew, TugScrewText),
        (MediumThrusters, ThrustersText), (LargeThrusters, ThrustersText),
        (MediumHighPerformanceThrusters, HighPerformanceThrustersText), (LargeHighPerformanceThrusters, HighPerformanceThrustersText),
        (MountedCrossbow, "A heavy crossbow on a swivel: short reach and slow to reload, but it needs no electricity."),
        (MountedCrossbowMk2, "A stronger crossbow that shoots farther and reloads faster. It needs no electricity."),
        (HarpoonTurret, "An accurate harpoon gun with a long reach, quick to reload."),
        (HarpoonTurretMk2, "The same harpoon gun with a harder hit, for more electricity."),
        (DoubleHarpoonTurret, "Two shots before each reload, but a much shorter reach than the single harpoon guns."),
        (MultiHarpoonTurret, "Six weak shots before a long reload, wild and at short range: for crowds up close."),
        (MachineGun, "Steady long-range fire that wounds through the best armor. No reloading and no electricity."),
        (GatlingGun, "Twenty shots a second, sprayed wide: murder on a crowd, poor against armor or a lone target."),
        (Mwp1Launcher, "Lobs twenty rockets into a crowd of six or more 30 to 150 m off, if no friends are near."),
        (RattlerSingle, "A moped's motor: the lightest and weakest engine there is. Enough for a scout buggy."),
        (TwoStrokeTwin, "A motorcycle's two-stroke: light and lively, but it drinks more than a four-stroke of its size."),
        (FlatTwin, "An old motorcycle's flat twin: little power, but it is light and easy on fuel."),
        (ThumperSingle, "A work boat's one-cylinder diesel: heavy for its power, but no engine burns less."),
        (InlineFour, "A small car's engine: about twice a twin's power, for about twice the weight."),
        (FlatFour, "A light aircraft's engine: over twice the small car's power, and lighter too."),
        (Six, "A bigger light aircraft's engine: the strongest that fits a light bay."),
        (V6, "A pickup's gasoline engine: the weakest of the medium ones, but the lightest and cheapest."),
        (V8, "A truck's gasoline engine: strong for its weight, loud and thirsty."),
        (V10, "The strongest gasoline engine for a medium bay, and the thirstiest."),
        (V6Diesel, "A truck's diesel: stronger than the gasoline V6 and easier on fuel, but twice as heavy."),
        (V8Diesel, "A big truck's diesel: nearly the gasoline V10's power on far less fuel, but a lot heavier."),
        (V10Diesel, "A landing craft's diesel: the most power a medium bay takes, and the most weight."),
        (V12, "A fighter plane's engine: the most power for its weight there is, and a huge thirst."),
        (V16, "A bomber's engine: nearly a third more power than the V12, and as much more weight and thirst."),
        (V20, "The biggest aircraft engine: only the V20 diesel is stronger, and nothing burns more fuel."),
        (V12Diesel, "A tank's diesel: a little stronger than the gasoline V12 on far less fuel, but over twice the weight."),
        (V16Diesel, "A locomotive's diesel: great power on modest fuel, for vehicles that can carry two tons of engine."),
        (V20Diesel, "A ship's diesel: the strongest engine there is, and the heaviest."),
        (RatBench, OpenSeatsText), (GobyBench, OpenSeatsText), (PumaBenches, OpenSeatsText), (CodBenches, OpenSeatsText), (DeckBenches, OpenSeatsText),
        (PassengerBox, WalledSeatsText), (TroopCabin, WalledSeatsText), (CrewCabin, WalledSeatsText),
        (RatTrunk, CargoText), (GobyTrunk, CargoText), (PumaRacks, CargoText), (CodRacks, CargoText), (LashedCargo, CargoText),
        (CoveredBed, BigCargoText), (DeckCargo, BigCargoText),
        (RatTurret, MountText), (GobyTurret, MountText), (PumaGunTub, MountText), (CodGunTub, MountText), (DoorGun, MountText),
        (GunPlatform, ArmoredMountsText), (TripleGunDeck, MountsText), (TwinGunDeck, MountsText),
        (GunDeck, "Two armored gunners' places with turret mounts, and an open bench. The turrets are fitted separately."),
        (HaloBench, OpenSeatsText), (KnotBench, OpenSeatsText), (BladeBench, OpenSeatsText), (StriderBench, OpenSeatsText),
        (ShellBench, OpenSeatsText), (DeadheadBenches, OpenSeatsText), (NodderBenches, OpenSeatsText), (BardBenches, OpenSeatsText),
        (DocBenches, OpenSeatsText), (HeronBenches, OpenSeatsText), (TarBenches, OpenSeatsText), (BiterBenches, OpenSeatsText),
        (LorisBenches, OpenSeatsText), (OxBenches, OpenSeatsText), (FurnaceBenches, OpenSeatsText), (CrayfishDeckBenches, OpenSeatsText),
        (HaloTrunk, CargoText), (KnotTrunk, CargoText), (BladeTrunk, CargoText), (ShellTrunk, CargoText),
        (StriderNet, "A second net as big as the first, lashed down ahead of the nest: with it the boat carries twice as much."),
        (DeadheadRacks, CargoText), (NodderRacks, CargoText), (BardRacks, CargoText), (DocCrates, CargoText), (HeronRacks, CargoText),
        (CrabRacks, CargoText), (TarRacks, CargoText), (CrabRoofRack, CargoText), (BiterRacks, CargoText), (SkullCargoNet, CargoText),
        (ShrimpCargoNet, CargoText), (DerrickCargoNet, CargoText), (BeamCargoNet, CargoText),
        (HaloTurret, MountText), (KnotTurret, MountText), (BladeTurret, MountText), (ShellTurret, MountText), (DeadheadGunTub, MountText),
        (NodderGunTub, MountText), (LorisFrontGun, MountText), (BardGunTub, MountText), (DocGunTub, MountText), (HeronGunTub, MountText), (SkullDoorGun, MountText),
        (ShrimpDoorGun, MountText), (DerrickDoorGun, MountText), (BeamDoorGun, MountText),
        (CrabBenches, WalledSeatsText), (BrickBox, WalledSeatsText), (PangolinTroopCabin, WalledSeatsText), (BearTroopCabin, WalledSeatsText),
        (CrayfishCrewCabin, WalledSeatsText),
        (CrabGunTub, ArmoredMountText), (CrabRoofTub, ArmoredMountText),
        (BiterGunDeck, ArmoredMountsText), (BrickGuns, ArmoredMountsText), (OxGuns, ArmoredMountsText), (PangolinGunDeck, ArmoredMountsText),
        (BearGunDeck, ArmoredMountsText), (CrayfishTripleGunDeck, ArmoredMountsText), (CrayfishTwinGunDeck, ArmoredMountsText),
        (ScabbardSidecar, "A passenger's tub on a wheel of its own, for either side of the motorcycle."),
        (ScabbardGunSidecar, "An armored tub on a wheel of its own, with a turret mount, for either side of the motorcycle."),
        (ScabbardCargoSidecar, "A cargo box on a wheel of its own, for either side of the motorcycle."),
        (BrickBed, BigCargoText), (LorisBed, BigCargoText), (OxCover, BigCargoText), (BearHold, BigCargoText), (FurnaceRacks, BigCargoText),
        (CrayfishDeckCargo, BigCargoText),
        (LorisGuns, MountsText), (FurnaceGunDeck, ArmoredMountsText),
        (LorisTanker, "A fuel truck's tank: workers refuel other vehicles from it. The truck's own engine doesn't use it."),
        (PassengerSidecar, "A passenger's tub on a third wheel: the motorcycle no longer has to balance."),
        (GunSidecar, "An armored tub on a third wheel, with a turret mount for a gunner. The turret is fitted separately."),
        (CargoSidecar, "A cargo box on a third wheel: the motorcycle no longer has to balance."),
        (PassengerSeat, "A seat for one passenger, pulled along by the others."),
        (CargoBox, "A box for cargo in place of the passenger's seat."),
        (Mwp1CargoPod, "A cargo box for a shoulder or the back, in place of a weapon."),
        (Mwp1Arm, "An arm for a shoulder that holds two guns and is aimed by the pilot. The guns are fitted separately."),
        (Hardtop, "A roof and a back wall that keep attackers away from the driver."),
        (SideCells, "Extra gas along the bag: it lifts more, but flies and turns slower."),
        (TailFins, "Fins and a bigger steering propeller: the airship turns much faster."),
        (ScrapBlades, ShortBladesText), (BroadScrapBlades, ShortBladesText), (LongBlades, LongBladesText), (BroadLongBlades, LongBladesText),
        (HalfTrackBogies, "Tracks behind steered front wheels: lighter and faster than the full track."),
        (FullTrack, "Tracks from end to end: the best grip and climb, but heavier and slower than the half-track."),
        (StockForks, PlainSpringsText),
        (OffRoadForks, "Longer forks that keep the wheels on rough ground."),
        (LongForks, "The longest forks and the softest springs, for the roughest ground."),
        (ForwardLegs, "Plain legs: steady under blows, but slow."),
        (ReverseLegs, "Legs that bend back like a bird's: faster than the plain ones, but easier to knock over."),
        (SpiderLegs, "Six splayed legs: the hardest to knock over and the best on slopes, but the slowest."),
        (QuadLegs, "Four legs: the fastest set, and steadier than two on slopes and under blows, for more weight."),
    ];

    const string AllTerrainText = "A mild block tread: rolls easiest on dirt and roads, but struggles in sand and ash.",
        OffRoadTyresText = "Deep lugs that bite into sand and ash. They are heavier and roll harder on dirt and roads.",
        PaddleText = "Tall paddles that scoop through sand like nothing else, but slip on any firm ground.",
        BalloonText = "Fat soft tires that float over sand, ash and shallow water. Heavy, and they slip on hard ground.",
        TracksText = "Track units in place of the wheels: they grip everywhere, but a weak engine can't turn them.";

    /// <summary>
    /// Every set of tyres of a type, each with its description.
    /// </summary>
    static IEnumerable<(ComponentDefinition Part, string Text)> Typed(Tread tread, string text) =>
        Running.Where(c => SetOf(c)?.Tread == tread).Select(c => (c, text));

    const string StandardText = "Balanced gears: a fair pull from rest and a fair top speed.",
        LowText = "Low gears: even a weak engine pulls a heavy load uphill, but the top speed is low.",
        OverdriveText = "Tall gears for speed, with a weak pull: behind a weak engine the vehicle may not move at all.";

    const string StockScrewText = "An all-round propeller: a fair pull from rest and a fair top speed.",
        FastScrewText = "Small and steep: a weak pull from rest, but with power to spare the boat goes faster.",
        TugScrewText = "Big and shallow: a hard pull from rest for heavy loads, but it runs out of push at speed.";

    const string ThrustersText = "Tunnel thrusters at the bow and stern for docking in tight water. They run off the engines.",
        HighPerformanceThrustersText = "Bigger motors in the same tunnels: a harder push sideways, for more weight.";

    const string StockTankText = "A plain welded drum: the smallest tank, and the lightest.",
        EnlargedTankText = "A longer tank strapped in place: more fuel for some more weight.",
        LongRangeTankText = "Twin saddle tanks for long trips: the most fuel, and the most weight to haul.";

    const string Motor1Text = "An old open motor, its windings bare to the dust: the weakest of its size, but light and cheap.",
        Motor2Text = "A closed motor with cooling fins: clearly stronger than the mkI, for a little more weight.",
        Motor3Text = "Cooled by a blower of its own: the strongest of its size, and the quickest to empty a battery.";

    const string StandardBatteryText = "Old cells in steel cases, cheap and plain. With enough power at hand they charge in eight hours.",
        DenseBatteryText = "Better cells, packed tightly: half as much charge again, but it takes half as long again to fill.",
        FastBatteryText = "Plates that take a charge three times as fast, where the place has the power. A little heavier.";

    const string StockWaterText = "A plain riveted tank for a boiler's water: the smallest, and the lightest.",
        EnlargedWaterText = "A strapped barrel for a boiler's water: a third more than the plain tank, for some more weight.",
        LongRangeWaterText = "A wide saddle tank for a boiler: the most water, and the most weight to haul.";

    const string StockBunkerText = "A plain hopper for a boiler's carbon: the smallest, and the lightest.",
        EnlargedBunkerText = "A big wooden box for a boiler's carbon: a third more than the hopper, for some more weight.",
        LongRangeBunkerText = "Two bins of carbon side by side for a boiler: for the longest trips, and the most weight to haul.";

    const string PlainSpringsText = "Plain springs: light, but with little travel for rough ground.",
        ShortBladesText = "Short blades: light and easy to keep clear of things, but they lift less.",
        LongBladesText = "Long blades: they lift more with the same engine, but weigh more and need more room.";

    const string OpenSeatsText = "Seats in the open: light and simple, but raiders can reach whoever sits there.",
        WalledSeatsText = "Seats behind walls: attackers can't reach whoever rides inside.",
        CargoText = "Room for cargo: far more than the vehicle holds without it.",
        BigCargoText = "A great deal of room for cargo: enough to move a whole camp.",
        MountText = "A gunner's place with a turret mount. The turret itself is fitted separately.",
        ArmoredMountsText = "Armored gunners' places, each with a turret mount. The turrets are fitted separately.",
        ArmoredMountText = "An armored gunner's place with a turret mount. The turret itself is fitted separately.",
        MountsText = "Gunners' places in the open, each with a turret mount. The turrets are fitted separately.";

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

    static string Description(ComponentDefinition part) => Descriptions.FirstOrDefault(d => d.Part.Id == part.Id).Text ?? part.Description;
}
