using System.Numerics;
using VehicleFramework.Vehicles;
using VehicleFramework;

namespace MadBeep;

/// <summary>
/// What goes into a vehicle's bay, on its frame or its deck: seats, storage and turret mounts. The item says what it is (its weight, how
/// many seats and mounts, its storage); where its seats and turrets are on a vehicle, what they are called and what it looks like
/// there are that vehicle's slot's. The seats given here are only places round the mount for a slot that says nothing. A turret mount is
/// a slot of the kit's own (<see cref="Mounts"/>) and a station of its own (<see cref="Mount"/>), worked by its gunner's seat. Whatever has
/// mounts brings room to the vehicle's ammo store (the framework's <see cref="ComponentDefinition.AmmoStore"/>), where its guns take their
/// rounds from once their gunners carry none: room for a crate of rounds (4 by 4) at least, more where it has more guns or more room (<see cref="AmmoFor"/>).
/// </summary>
static partial class Components
{
    // Before the kits below, which are made with them (the fields of the type are set in this order).
    static readonly string[] OneMountNames = ["Turret mount"];
    static readonly string[] PlatformMountNames = ["Front mount", "Middle mount", "Rear mount"];
    static readonly string[] GunDeckMountNames = ["Right mount", "Left mount"];
    static readonly string[] DeckMountNames = ["Front mount", "Rear mount"];
    static readonly string[] AftDeckMountNames = ["Stbd mount", "Port mount", "Stern mount"];
    static readonly string[] ForeDeckMountNames = ["Bandstand mount", "Bow mount"];
    static readonly string[] BandstandMountNames = ["Bandstand mount", "Turret mount"];

    /// <summary>
    /// The ammo store a kit with <paramref name="turrets"/> mounts brings (none without): a crate's room (4 by 4) for one, a crate and four
    /// cans (8 by 4) for one on a truck's bed or a boat's bow (<paramref name="roomy"/>), two crates and four cans (8 by 6) for two, four
    /// crates (8 by 8) for three. A crate of 1000 rounds lasts a gun some 8 minutes of fire.
    /// </summary>
    static AmmoStoreDefinition? AmmoFor(int turrets, bool roomy = false) => turrets switch
    {
        0 => null,
        1 => roomy ? new AmmoStoreDefinition(8, 4) : new AmmoStoreDefinition(4, 4),
        2 => new AmmoStoreDefinition(8, 6),
        _ => new AmmoStoreDefinition(8, 8),
    };

    // Storage: a vehicle's own is a 5 by 5 glovebox where every item takes a cell; a storage component replaces it with what its body
    // would really hold, in grids of at most 20 by 20 (a bigger one fills the screen), several where it holds more.

    /// <summary>
    /// The Rat's bay behind its seats and the Goby's ahead of its console, 8 by 6 cells: a bench, a trunk or a turret, each the
    /// vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        RatBench = Kit(Bay, "bench", "Rat bench seat", 8, 6, 40, 400, Materials, seats: 2),
        RatTrunk = Kit(Bay, "trunk", "Rat trunk", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        RatTurret = Kit(Bay, "turret", "Rat turret mount", 8, 6, 50, 2500, Bars, mounts: OneMountNames),
        GobyBench = Kit(Bay, "goby-bench", "Goby bench seat", 8, 6, 40, 400, Materials, seats: 2),
        GobyTrunk = Kit(Bay, "goby-trunk", "Goby cargo crates", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        GobyTurret = Kit(Bay, "goby-turret", "Goby turret mount", 8, 6, 50, 2500, Bars, mounts: OneMountNames);

    /// <summary>
    /// The Puma's bed and the Cod's bow, 10 by 8 cells: benches, cargo racks or a gun tub, each the vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        PumaBenches = Kit(Bay, "benches", "Puma bench seats", 10, 8, 80, 800, Materials, seats: 4),
        PumaRacks = Kit(Bay, "racks", "Puma cargo racks", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20)),
        PumaGunTub = Kit(Bay, "guntub", "Puma gun pedestal", 10, 8, 90, 3000, Plating, mounts: OneMountNames, roomy: true),
        CodBenches = Kit(Bay, "cod-benches", "Cod thwarts", 10, 8, 80, 800, Materials, seats: 4),
        CodRacks = Kit(Bay, "cod-racks", "Cod cargo net", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20)),
        CodGunTub = Kit(Bay, "cod-guntub", "Cod gun pedestal", 10, 8, 90, 3000, Plating, mounts: OneMountNames, roomy: true);

    /// <summary>
    /// A motorcycle's sidecars, 8 by 6 cells, each on a chassis with a third wheel: a tub for a passenger, an armoured tub with a
    /// turret, or a box.
    /// </summary>
    public static readonly ComponentDefinition
        PassengerSidecar = Kit(Sidecar, "tub", "Foxhound sidecar", 8, 6, 90, 1200, Materials, seats: 1),
        GunSidecar = Kit(Sidecar, "gun", "Foxhound gun sidecar", 8, 6, 200, 3500, Plating, mounts: OneMountNames),
        CargoSidecar = Kit(Sidecar, "cargo", "Foxhound cargo sidecar", 8, 6, 100, 1300, Chest, storage: new InventoryDefinition(8, 8));

    /// <summary>
    /// What a rickshaw carries, 8 by 8 cells.
    /// </summary>
    public static readonly ComponentDefinition
        PassengerSeat = Kit(Carriage, "seat", "Rickshaw passenger seat", 8, 8, 25, 300, Materials, seats: 1),
        CargoBox = Kit(Carriage, "cargo", "Rickshaw cargo box", 8, 8, 40, 400, Chest, storage: new InventoryDefinition(12, 12));

    /// <summary>
    /// A truck's bodies, 12 by 20 cells. The covered bed's storage is four grids; the fuel tank carries fuel as cargo, giving and taking it and
    /// any number of workers at it: the tanker the others are refuelled from, filled with spare fuel.
    /// </summary>
    public static readonly ComponentDefinition
        CoveredBed = Kit(Body, "bed", "Mule covered bed", 12, 20, 1200, 3000, Materials, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        PassengerBox = Kit(Body, "bus", "Mule passenger box", 12, 20, 1400, 4000, Materials, seats: 10, held: true),
        GunPlatform = Kit(Body, "guns", "Mule gun platform", 12, 20, 2200, 9000, Plating, mounts: PlatformMountNames, held: true),
        MuleTanker = Kit(Body, "tanker", "Mule fuel tank", 12, 20, 480, 3500, "madbeep_mule_tanker_item.mesh") with
        {
            FuelCargo = TankerLitres, FuelShared = true, FuelGives = true,
        };

    /// <summary>
    /// The litres the Mule's fuel tank carries: what the vessel holds as modelled (art/mule_bodies.py: 1.76 by 1.16 m oval, 3.68 m
    /// long, 5,865 l outside), less its shell and some 4% left free for the fuel to expand.
    /// </summary>
    const float TankerLitres = 5600;

    /// <summary>
    /// A half-track's bodies, 12 by 16 cells.
    /// </summary>
    public static readonly ComponentDefinition
        TroopCabin = Kit(Body, "troops", "Hog troop cabin", 12, 16, 900, 3500, Materials, seats: 6, held: true),
        GunDeck = Kit(Body, "gundeck", "Hog gun deck", 12, 16, 660, 6500, Plating, seats: 3, mounts: GunDeckMountNames);

    /// <summary>
    /// For the Dogfish's after deck, 12 by 20 cells.
    /// </summary>
    public static readonly ComponentDefinition
        CrewCabin = Kit(Deck, "cabin", "Dogfish crew cabin", 12, 20, 2500, 8000, Materials, seats: 10, held: true),
        DeckCargo = Kit(Deck, "cargo", "Dogfish deck cargo", 12, 20, 1500, 4000, Chest, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        TripleGunDeck = Kit(Deck, "guns3", "Dogfish triple gun deck", 12, 20, 1200, 10000, Plating, mounts: AftDeckMountNames);

    /// <summary>
    /// For either of the Dogfish's raised decks, 12 by 12 cells.
    /// </summary>
    public static readonly ComponentDefinition
        DeckBenches = Kit(Deck, "benches", "Dogfish deck benches", 12, 12, 150, 1000, Materials, seats: 6),
        TwinGunDeck = Kit(Deck, "guns2", "Dogfish twin gun deck", 12, 12, 900, 7000, Plating, mounts: BandstandMountNames);

    /// <summary>
    /// A helicopter's door gun on its post, with its gunner's seat, foot board and ammunition, 6 by 8 cells (one item for either side), and
    /// the crates and nets of its cargo bay, 8 by 8 cells.
    /// </summary>
    public static readonly ComponentDefinition
        DoorGun = Kit(Pylon, "gun", "Firefly door gun", 6, 8, 200, 3000, Bars, mounts: OneMountNames),
        LashedCargo = Kit(Hold, "cargo", "Firefly cargo net", 8, 8, 450, 1200, Chest, storage: new InventoryDefinition(15, 15));

    /// <summary>
    /// A small car's or skiff's bay, 8 by 6 cells, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        HaloBench = Kit(Bay, "halo-bench", "Halo bench seat", 8, 6, 40, 400, Materials, seats: 2),
        HaloTrunk = Kit(Bay, "halo-trunk", "Halo trunk", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        HaloTurret = Kit(Bay, "halo-turret", "Halo turret mount", 8, 6, 60, 2500, Bars, mounts: OneMountNames),
        KnotBench = Kit(Bay, "knot-bench", "Knot bench seat", 8, 6, 40, 400, Materials, seats: 2),
        KnotTrunk = Kit(Bay, "knot-trunk", "Knot trunk", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        KnotTurret = Kit(Bay, "knot-turret", "Knot turret mount", 8, 6, 60, 2500, Bars, mounts: OneMountNames),
        BladeBench = Kit(Bay, "blade-bench", "Blade bench seat", 8, 6, 40, 500, Materials, seats: 2),
        BladeTrunk = Kit(Bay, "blade-trunk", "Blade trunk", 8, 6, 40, 600, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        BladeTurret = Kit(Bay, "blade-turret", "Blade turret mount", 8, 6, 60, 2500, Bars, mounts: OneMountNames),
        StriderBench = Kit(Bay, "strider-bench", "Strider bench seat", 8, 6, 30, 400, Materials, seats: 2),
        StriderNet = Kit(Bay, "strider-net", "Strider cargo net", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(20, 20) { Count = 2 }),
        ShellBench = Kit(Bay, "shell-bench", "Shell bench seat", 8, 6, 30, 400, Materials, seats: 2),
        ShellTrunk = Kit(Bay, "shell-trunk", "Shell cargo crates", 8, 6, 30, 500, Chest, storage: new InventoryDefinition(12, 12) { Stacks = false }),
        ShellTurret = Kit(Bay, "shell-turret", "Shell turret mount", 8, 6, 40, 2500, Bars, mounts: OneMountNames);

    /// <summary>
    /// A car's bed or a boat's bow, 10 by 8 cells, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        DeadheadBenches = Kit(Bay, "deadhead-benches", "Deadhead bench seats", 10, 8, 110, 800, Materials, seats: 4),
        DeadheadRacks = Kit(Bay, "deadhead-racks", "Deadhead cargo racks", 10, 8, 130, 900, Bars, storage: new InventoryDefinition(20, 20)),
        DeadheadGunTub = Kit(Bay, "deadhead-guntub", "Deadhead gun pedestal", 10, 8, 130, 3000, Plating, mounts: OneMountNames, roomy: true),
        NodderBenches = Kit(Bay, "nodder-benches", "Keg bench seats", 10, 8, 90, 800, Materials, seats: 4),
        NodderRacks = Kit(Bay, "nodder-racks", "Keg cargo racks", 10, 8, 110, 900, Bars, storage: new InventoryDefinition(20, 20)),
        NodderGunTub = Kit(Bay, "nodder-guntub", "Keg gun pedestal", 10, 8, 120, 3000, Plating, mounts: OneMountNames, roomy: true),
        BardBenches = Kit(Bay, "bard-benches", "Bard bench seats", 10, 8, 90, 900, Materials, seats: 4),
        BardRacks = Kit(Bay, "bard-racks", "Bard cargo racks", 10, 8, 110, 1000, Bars, storage: new InventoryDefinition(20, 20)),
        BardGunTub = Kit(Bay, "bard-guntub", "Bard gun pedestal", 10, 8, 110, 3200, Plating, mounts: OneMountNames, roomy: true),
        DocBenches = Kit(Bay, "doc-benches", "Doc bench seats", 10, 8, 80, 800, Materials, seats: 4),
        DocCrates = Kit(Bay, "doc-crates", "Doc cargo crates", 10, 8, 90, 900, Chest, storage: new InventoryDefinition(20, 20)),
        DocGunTub = Kit(Bay, "doc-guntub", "Doc gun pedestal", 10, 8, 90, 3000, Plating, mounts: OneMountNames, roomy: true),
        HeronBenches = Kit(Bay, "heron-benches", "Heron thwarts", 10, 8, 80, 800, Materials, seats: 4),
        HeronRacks = Kit(Bay, "heron-racks", "Heron cargo net", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20)),
        HeronGunTub = Kit(Bay, "heron-guntub", "Heron gun pedestal", 10, 8, 90, 3000, Plating, mounts: OneMountNames, roomy: true),
        CrabBenches = Kit(Bay, "crab-benches", "Crab bench seats", 10, 8, 160, 1200, Materials, seats: 4),
        CrabRacks = Kit(Bay, "crab-racks", "Crab cargo racks", 10, 8, 120, 1000, Bars, storage: new InventoryDefinition(20, 20)),
        CrabGunTub = Kit(Bay, "crab-guntub", "Crab bow gun tub", 10, 8, 220, 4000, Plating, mounts: OneMountNames, held: true, roomy: true),
        TarBenches = Kit(Bay, "tar-benches", "Tar thwarts", 10, 8, 70, 700, Materials, seats: 4),
        TarRacks = Kit(Bay, "tar-racks", "Tar cargo net", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20));

    /// <summary>
    /// The Crab's roof, 8 by 6 cells, and the Biter's bed, 12 by 10, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        CrabRoofTub = Kit(Bay, "crab-rooftub", "Crab roof gun tub", 8, 6, 180, 3500, Plating, mounts: OneMountNames, held: true),
        CrabRoofRack = Kit(Bay, "crab-roofrack", "Crab roof rack", 8, 6, 50, 500, Bars, storage: new InventoryDefinition(12, 12)),
        BiterBenches = Kit(Bay, "biter-benches", "Biter bench seats", 12, 10, 200, 1500, Materials, seats: 6),
        BiterRacks = Kit(Bay, "biter-racks", "Biter cargo racks", 12, 10, 260, 1600, Bars, storage: new InventoryDefinition(20, 20) { Count = 2 }),
        BiterGunDeck = Kit(Bay, "biter-gundeck", "Biter gun deck", 12, 10, 420, 6000, Plating, mounts: GunDeckMountNames, held: true);

    /// <summary>
    /// The Scabbard's sidecars, 8 by 6 cells, one item for either side, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        ScabbardSidecar = Kit(Sidecar, "scabbard-tub", "Scabbard sidecar", 8, 6, 110, 1400, Materials, seats: 1),
        ScabbardGunSidecar = Kit(Sidecar, "scabbard-gun", "Scabbard gun sidecar", 8, 6, 220, 3800, Plating, mounts: OneMountNames),
        ScabbardCargoSidecar = Kit(Sidecar, "scabbard-cargo", "Scabbard cargo sidecar", 8, 6, 120, 1500, Chest, storage: new InventoryDefinition(10, 10));

    /// <summary>
    /// The other trucks' bodies, 12 by 20 cells, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        BrickBed = Kit(Body, "brick-bed", "Brick covered bed", 12, 20, 1500, 3500, Materials, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        BrickBox = Kit(Body, "brick-box", "Brick passenger box", 12, 20, 1800, 5000, Materials, seats: 8, held: true),
        BrickGuns = Kit(Body, "brick-guns", "Brick gun platform", 12, 20, 2400, 9500, Plating, mounts: PlatformMountNames, held: true),
        LorisBed = Kit(Body, "loris-bed", "Loris cargo deck", 12, 20, 900, 3000, Materials, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        LorisBenches = Kit(Body, "loris-benches", "Loris bench seats", 12, 20, 500, 2000, Materials, seats: 8),
        LorisGuns = Kit(Body, "loris-guns", "Loris gun platform", 12, 20, 1300, 7000, Plating, mounts: DeckMountNames, roomy: true),
        LorisTanker = Kit(Body, "loris-tanker", "Loris fuel tank", 12, 20, 460, 3500, "madbeep_loris_tanker_item.mesh") with { FuelCargo = LorisTankerLitres, FuelShared = true, FuelGives = true },
        OxCover = Kit(Body, "ox-cover", "Ox covered bed", 12, 20, 700, 2600, Materials, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        OxBenches = Kit(Body, "ox-benches", "Ox bench seats", 12, 20, 400, 1800, Materials, seats: 8),
        OxGuns = Kit(Body, "ox-guns", "Ox gun platform", 12, 20, 1600, 8000, Plating, mounts: DeckMountNames, held: true);

    /// <summary>
    /// A gun and its gunner before the Loris' cab, 8 by 6 cells.
    /// </summary>
    public static readonly ComponentDefinition
        LorisFrontGun = Kit(Bay, "loris-frontgun", "Loris front turret mount", 8, 6, 120, 3000, Plating, mounts: OneMountNames);

    /// <summary>
    /// The other heavy vehicles' bodies, 12 by 16 cells, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        PangolinTroopCabin = Kit(Body, "pangolin-troops", "Pangolin troop cabin", 12, 16, 1100, 4000, Materials, seats: 6, held: true),
        PangolinGunDeck = Kit(Body, "pangolin-guns", "Pangolin gun deck", 12, 16, 1300, 9000, Plating, mounts: ["Right mount", "Left mount", "Rear mount"], held: true),
        BearHold = Kit(Body, "bear-hold", "Bear cargo hold", 12, 16, 700, 3000, Chest, storage: new InventoryDefinition(20, 20) { Count = 3 }),
        BearTroopCabin = Kit(Body, "bear-troops", "Bear troop cabin", 12, 16, 1200, 4500, Materials, seats: 8, held: true),
        BearGunDeck = Kit(Body, "bear-guns", "Bear gun deck", 12, 16, 1000, 7500, Plating, mounts: DeckMountNames, held: true),
        FurnaceRacks = Kit(Body, "furnace-racks", "Furnace cargo racks", 12, 16, 500, 2500, Bars, storage: new InventoryDefinition(20, 20) { Count = 2 }),
        FurnaceBenches = Kit(Body, "furnace-benches", "Furnace bench seats", 12, 16, 400, 2000, Materials, seats: 6),
        FurnaceGunDeck = Kit(Body, "furnace-guns", "Furnace gun deck", 12, 16, 900, 7000, Plating, mounts: GunDeckMountNames, held: true);

    /// <summary>
    /// The Crayfish's main deck, 12 by 20 cells, and its forecastle, 12 by 12, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        CrayfishCrewCabin = Kit(Deck, "crayfish-cabin", "Crayfish crew cabin", 12, 20, 3500, 9000, Materials, seats: 10, held: true),
        CrayfishDeckCargo = Kit(Deck, "crayfish-cargo", "Crayfish deck cargo", 12, 20, 1800, 4500, Chest, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        CrayfishTripleGunDeck = Kit(Deck, "crayfish-guns3", "Crayfish triple gun deck", 12, 20, 2000, 12000, Plating, mounts: AftDeckMountNames, held: true),
        CrayfishDeckBenches = Kit(Deck, "crayfish-benches", "Crayfish deck benches", 12, 12, 200, 1200, Materials, seats: 6),
        CrayfishTwinGunDeck = Kit(Deck, "crayfish-guns2", "Crayfish twin gun deck", 12, 12, 1400, 8000, Plating, mounts: ForeDeckMountNames, held: true);

    /// <summary>
    /// The other helicopters' door guns, 6 by 8 cells (one item for either side), and cargo bays, 8 by 8, each its vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        SkullDoorGun = Kit(Pylon, "skull-gun", "Skull door gun", 6, 8, 200, 3000, Bars, mounts: OneMountNames),
        SkullCargoNet = Kit(Hold, "skull-cargo", "Skull cargo net", 8, 8, 450, 1200, Chest, storage: new InventoryDefinition(15, 15)),
        ShrimpDoorGun = Kit(Pylon, "shrimp-gun", "Shrimp door gun", 6, 8, 240, 3500, Bars, mounts: OneMountNames),
        ShrimpCargoNet = Kit(Hold, "shrimp-cargo", "Shrimp cargo net", 8, 8, 450, 1200, Chest, storage: new InventoryDefinition(15, 15)),
        DerrickDoorGun = Kit(Pylon, "derrick-gun", "Derrick door gun", 6, 8, 200, 3000, Bars, mounts: OneMountNames),
        DerrickCargoNet = Kit(Hold, "derrick-cargo", "Derrick cargo net", 8, 8, 450, 1200, Chest, storage: new InventoryDefinition(15, 15)),
        BeamDoorGun = Kit(Pylon, "beam-gun", "Beam side gun", 6, 8, 220, 3200, Bars, mounts: OneMountNames),
        BeamCargoNet = Kit(Hold, "beam-cargo", "Beam cargo net", 8, 8, 600, 1600, Chest, storage: new InventoryDefinition(20, 20));

    /// <summary>
    /// The litres the Loris' fuel tank carries: about what its vessel holds as modelled (art/loris_fittings.py), less some 4% left free.
    /// </summary>
    const float LorisTankerLitres = 4500;

    /// <summary>
    /// What hangs on a walker's shoulder or back, 10 by 10 cells: a cargo box, or on a shoulder a weapon arm (<see cref="Mwp1Arm"/>).
    /// </summary>
    public static readonly ComponentDefinition
        Mwp1CargoPod = Kit(Pod, "cargo", "MWP1 cargo box", 10, 10, 300, 1500, "madbeep_mwp1_cargo.mesh", storage: new InventoryDefinition(20, 20) { Count = 2 });

    static readonly string[] ArmGunNames = ["Inner gun", "Outer gun"];

    const string ArmRefusesText = "A turret needs a mount of its own: only a gun fits on the arm.";

    /// <summary>
    /// The MWP1 arm's shoulder (its hinge's middle, the hinge along the body) from its slot's mount, its upper arm's length from there to
    /// the elbow as the stock legs hold it, and how far under the elbow the pod's trunnions stand (units): before the arm, which is made of
    /// them.
    /// </summary>
    internal static readonly Vector3 Mwp1ArmShoulder = new(4.5f, 8, 3);
    internal const float Mwp1ArmLength = 15, Mwp1ArmTrunnion = 9;

    /// <summary>
    /// The MWP1's weapon arm (art/build_mwp1.py's ARM_* has these numbers), as it hangs on the left shoulder (the slot mirrors it on the
    /// right and holds it out as far as the legs fitted ask, <see cref="Mwp1ArmHeld"/>). A bulky armoured shoulder on the torso's upper flank
    /// with a hinge along the body, a thick upper arm from it down to the elbow that does not move as it aims (held out as the legs ask),
    /// and at the elbow a plain turret (the framework's carriage; the owner's decision: no arm kinematics in the framework): the forearm
    /// turns under the elbow on its ring and tilts in a yoke's
    /// trunnions under it, a level gun pod 0.97 m wide, 1.1 m tall and 2.6 m long out beside them, carried near its back, with its two
    /// guns side by side in its front, their barrels out through it, and their magazine along its outer side: its own two slots, each taking
    /// a gun (not one of the game's turrets, which stand only on a mount of their own). The pilot aims it (the driver's station) and its
    /// guns take their rounds from the vehicle's ammo store, to which the arm brings four crates' room (8 by 8, the most of any part); with
    /// no gun in it, it does nothing. It points from 75 degrees down to 60 up, 85 out to its own side and 28 across the front (the two arms'
    /// arcs overlap ahead), never behind it, as far as the legs let it. Its limits keep it clear of the torso, its armour, the other pods
    /// and the legs standing and stepping, and the pod of its own upper arm and elbow (Mwp1ArmTests). It turns and tilts at 1.2 rad/s: brisk, but
    /// seen to swing from one target to the next (at 2 it looked instant). Weighed as
    /// 1.2 t: the pod's welded plate round its guns and ammunition, the armoured upper arm and the shoulder.
    /// </summary>
    public static readonly ComponentDefinition Mwp1Arm = Kit(Pod, "arm", "MWP1 weapon arm", 10, 10, 1200, 6000, "madbeep_mwp1_arm.mesh") with
    {
        AmmoStore = new AmmoStoreDefinition(8, 8),
        Slots =
        [
            .. ArmGunNames.Select((name, i) => new SlotDefinition(MountId(i))
            {
                Name = name, Kind = Turret, Width = TurretWidth, Height = TurretHeight,
                Refuses = gun => gun.Weapon is { Building: not null } ? ArmRefusesText : null,
            }),
        ],
        Weapons =
        [
            new WeaponStationDefinition("arm", Vector3.Zero, 0)
            {
                Operator = WeaponOperator.Driver,
                Carriage = new CarriageDefinition
                {
                    Pivot = Mwp1ArmShoulder - new Vector3(0, Mwp1ArmLength, 0), Elbow = new Vector3(0, -Mwp1ArmTrunnion, 0),
                    Left = 28 * MathF.PI / 180, Right = 85 * MathF.PI / 180, Down = 75 * MathF.PI / 180, Up = 60 * MathF.PI / 180, TurnRate = 1.2f,
                    Turning = [new VehiclePart("madbeep_mwp1_yoke_left.mesh")],
                    Tilting = [new VehiclePart("madbeep_mwp1_forearm_left.mesh")],
                },
                // The guns side by side in the pod's front half, their trunnions 1.3 m ahead of the pod's: the receivers inside, the
                // barrels out through its front.
                Places = [new WeaponPlace(new Vector3(7.3f, 0, 13)) { Slot = MountId(0) }, new WeaponPlace(new Vector3(12, 0, 13)) { Slot = MountId(1) }],
            },
        ],
    };

    static ComponentDefinition[] Attachments =>
    [
        RatBench, RatTrunk, RatTurret, GobyBench, GobyTrunk, GobyTurret, PumaBenches, PumaRacks, PumaGunTub, CodBenches, CodRacks, CodGunTub,
        PassengerSidecar, GunSidecar, CargoSidecar, PassengerSeat, CargoBox,
        CoveredBed, PassengerBox, GunPlatform, MuleTanker, TroopCabin, GunDeck, CrewCabin, DeckCargo, TripleGunDeck, DeckBenches, TwinGunDeck, DoorGun,
        LashedCargo, Mwp1CargoPod, Mwp1Arm,
        HaloBench, HaloTrunk, HaloTurret,
        KnotBench, KnotTrunk, KnotTurret,
        DeadheadBenches, DeadheadRacks, DeadheadGunTub,
        NodderBenches, NodderRacks, NodderGunTub,
        BiterBenches, BiterRacks, BiterGunDeck,
        BardBenches, BardRacks, BardGunTub,
        BladeBench, BladeTrunk, BladeTurret,
        BrickBed, BrickBox, BrickGuns,
        LorisBed, LorisBenches, LorisGuns, LorisTanker, LorisFrontGun,
        OxCover, OxBenches, OxGuns,
        PangolinTroopCabin, PangolinGunDeck,
        BearHold, BearTroopCabin, BearGunDeck,
        FurnaceRacks, FurnaceBenches, FurnaceGunDeck,
        ScabbardSidecar, ScabbardGunSidecar, ScabbardCargoSidecar,
        CrayfishCrewCabin, CrayfishDeckCargo, CrayfishTripleGunDeck, CrayfishDeckBenches, CrayfishTwinGunDeck,
        DocBenches, DocCrates, DocGunTub,
        StriderBench, StriderNet,
        ShellBench, ShellTrunk, ShellTurret,
        HeronBenches, HeronRacks, HeronGunTub,
        CrabBenches, CrabRacks, CrabGunTub, CrabRoofTub, CrabRoofRack,
        TarBenches, TarRacks,
        SkullDoorGun, SkullCargoNet,
        ShrimpDoorGun, ShrimpCargoNet,
        DerrickDoorGun, DerrickCargoNet,
        BeamDoorGun, BeamCargoNet,
    ];

    /// <summary>
    /// An attachment of <paramref name="kind"/> with <paramref name="seats"/> seats and then a turret mount for each
    /// name in <paramref name="mounts"/> (its own slots, empty until a turret is installed) with their gunners' seats (at the guns, loading
    /// them by hand; <paramref name="held"/>: their riders held in), in two files back from the mount, and their ammo store (<see cref="AmmoFor"/>, <paramref name="roomy"/>).
    /// </summary>
    static ComponentDefinition Kit(string kind, string id, string name, int width, int height, float kg, int value, string mesh, int seats = 0,
        string[]? mounts = null, bool held = false, InventoryDefinition? storage = null, bool roomy = false) => new($"madbeep-{kind}-{id}")
    {
        Name = name, Kind = kind, Width = width, Height = height, Weight = kg, Value = value, Mesh = mesh, Inventory = storage,
        AmmoStore = AmmoFor(mounts?.Length ?? 0, roomy),
        Details = held ? [Detail("Riders out of reach")] : [],
        Slots = Mounts(mounts ?? []),
        Seats =
        [
            .. Enumerable.Range(0, seats + (mounts?.Length ?? 0)).Select(i =>
            {
                var seat = new SeatDefinition(KitSeat(i)) { Secured = held, Side = KitSeat(i).X < 0 ? -1 : 1 };
                return i < seats ? seat with { Clip = Poses.Sit } : seat with { LoadsWeapons = true };
            }),
        ],
        Weapons = [.. Enumerable.Range(0, mounts?.Length ?? 0).Select(k => Mount(k, KitSeat(seats + k) + new Vector3(0, 8.3f, -3.5f), 0, seats + k))],
    };

    static Vector3 KitSeat(int i) => new(i % 2 == 0 ? -4 : 4, 0, -8 * (i / 2));
}
