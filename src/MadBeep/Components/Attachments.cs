using System.Numerics;
using VehicleFramework.Vehicles;
using VehicleFramework;

namespace MadBeep;

/// <summary>
/// What goes into a vehicle's bay, on its frame or its deck: seats, storage and turret mounts. The item says what it is (its weight, how
/// many seats and mounts, its storage); where its seats and turrets are on a vehicle, what they are called and what it looks like
/// there are that vehicle's slot's. The seats given here are only places round the mount for a slot that says nothing.
/// </summary>
static partial class Components
{
    // Before the kits below, which are made with them (the fields of the type are set in this order).
    static readonly string[] MountNames = ["Turret mount 1", "Turret mount 2", "Turret mount 3"];

    // Storage: a vehicle's own is a 5 by 5 glovebox where every item takes a cell; a storage component replaces it with what its body
    // would really hold, in grids of at most 20 by 20 (a bigger one fills the screen), several where it holds more.

    /// <summary>
    /// The Rat's bay behind its seats and the Goby's ahead of its console, 8 by 6 cells: a bench, a trunk or a turret, each the
    /// vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        RatBench = Kit(Bay, "bench", "Rat bench seat", 8, 6, 40, 400, Materials, seats: 2),
        RatTrunk = Kit(Bay, "trunk", "Rat trunk", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        RatTurret = Kit(Bay, "turret", "Rat turret mount", 8, 6, 50, 2500, Bars, turrets: 1),
        GobyBench = Kit(Bay, "goby-bench", "Goby bench seat", 8, 6, 40, 400, Materials, seats: 2),
        GobyTrunk = Kit(Bay, "goby-trunk", "Goby cargo crates", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(15, 15) { Stacks = false }),
        GobyTurret = Kit(Bay, "goby-turret", "Goby turret mount", 8, 6, 50, 2500, Bars, turrets: 1);

    /// <summary>
    /// The Puma's bed and the Cod's bow, 10 by 8 cells: benches, cargo racks or a gun tub, each the vehicle's own.
    /// </summary>
    public static readonly ComponentDefinition
        PumaBenches = Kit(Bay, "benches", "Puma bench seats", 10, 8, 80, 800, Materials, seats: 4),
        PumaRacks = Kit(Bay, "racks", "Puma cargo racks", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20)),
        PumaGunTub = Kit(Bay, "guntub", "Puma gun pedestal", 10, 8, 90, 3000, Plating, turrets: 1),
        CodBenches = Kit(Bay, "cod-benches", "Cod thwarts", 10, 8, 80, 800, Materials, seats: 4),
        CodRacks = Kit(Bay, "cod-racks", "Cod cargo net", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20)),
        CodGunTub = Kit(Bay, "cod-guntub", "Cod gun pedestal", 10, 8, 90, 3000, Plating, turrets: 1);

    /// <summary>
    /// A motorcycle's sidecars, 8 by 6 cells, each on a chassis with a third wheel: a tub for a passenger, an armoured tub with a
    /// turret, or a box.
    /// </summary>
    public static readonly ComponentDefinition
        PassengerSidecar = Kit(Sidecar, "tub", "Foxhound sidecar", 8, 6, 90, 1200, Materials, seats: 1),
        GunSidecar = Kit(Sidecar, "gun", "Foxhound gun sidecar", 8, 6, 200, 3500, Plating, turrets: 1),
        CargoSidecar = Kit(Sidecar, "cargo", "Foxhound cargo sidecar", 8, 6, 100, 1300, Chest, storage: new InventoryDefinition(8, 8));

    /// <summary>
    /// What a rickshaw carries, 8 by 8 cells.
    /// </summary>
    public static readonly ComponentDefinition
        PassengerSeat = Kit(Carriage, "seat", "Rickshaw passenger seat", 8, 8, 25, 300, Materials, seats: 1),
        CargoBox = Kit(Carriage, "cargo", "Rickshaw cargo box", 8, 8, 40, 400, Chest, storage: new InventoryDefinition(12, 12));

    /// <summary>
    /// A truck's bodies, 12 by 20 cells. The covered bed's storage is four grids; the fuel tank carries 2,000 l of fuel as cargo, giving and
    /// taking fuel and any number of workers at it: the tanker the others are refuelled from, filled with spare fuel.
    /// </summary>
    public static readonly ComponentDefinition
        CoveredBed = Kit(Body, "bed", "Mule covered bed", 12, 20, 1200, 3000, Materials, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        PassengerBox = Kit(Body, "bus", "Mule passenger box", 12, 20, 1400, 4000, Materials, seats: 10, held: true),
        GunPlatform = Kit(Body, "guns", "Mule gun platform", 12, 20, 2200, 9000, Plating, turrets: 3, held: true),
        MuleTanker = Kit(Body, "tanker", "Mule fuel tank", 12, 20, 300, 3500, "madbeep_mule_tanker_item.mesh") with
        {
            FuelCargo = TankerLitres, FuelShared = true, FuelGives = true,
        };

    /// <summary>
    /// The litres the Mule's fuel tank carries.
    /// </summary>
    const float TankerLitres = 2000;

    /// <summary>
    /// A half-track's bodies, 12 by 16 cells.
    /// </summary>
    public static readonly ComponentDefinition
        TroopCabin = Kit(Body, "troops", "Hog troop cabin", 12, 16, 900, 3500, Materials, seats: 6, held: true),
        GunDeck = Kit(Body, "gundeck", "Hog gun deck", 12, 16, 660, 6500, Plating, seats: 3, turrets: 2);

    /// <summary>
    /// A ship's main deck, 12 by 20 cells.
    /// </summary>
    public static readonly ComponentDefinition
        CrewCabin = Kit(Deck, "cabin", "Dogfish crew cabin", 12, 20, 2500, 8000, Materials, seats: 10, held: true),
        DeckCargo = Kit(Deck, "cargo", "Dogfish deck cargo", 12, 20, 1500, 4000, Chest, storage: new InventoryDefinition(20, 20) { Count = 4 }),
        TripleGunDeck = Kit(Deck, "guns3", "Dogfish triple gun deck", 12, 20, 1200, 10000, Plating, turrets: 3, held: true);

    /// <summary>
    /// A ship's forecastle, 12 by 12 cells.
    /// </summary>
    public static readonly ComponentDefinition
        DeckBenches = Kit(Deck, "benches", "Dogfish deck benches", 12, 12, 150, 1000, Materials, seats: 6),
        TwinGunDeck = Kit(Deck, "guns2", "Dogfish twin gun deck", 12, 12, 900, 7000, Plating, turrets: 2, held: true);

    /// <summary>
    /// A helicopter's door gun on its pylon with its plate and ammunition, 6 by 8 cells (one item for either side), and the racks
    /// of its cargo bay, 8 by 8 cells.
    /// </summary>
    public static readonly ComponentDefinition
        DoorGun = Kit(Pylon, "gun", "Firefly door gun", 6, 8, 200, 3000, Bars, turrets: 1),
        LashedCargo = Kit(Hold, "cargo", "Firefly cargo net", 8, 8, 450, 1200, Chest, storage: new InventoryDefinition(15, 15));

    /// <summary>
    /// What hangs on a walker's shoulder or back, 10 by 10 cells: a closed turret pod, its three gunners inside, or a cargo box.
    /// </summary>
    public static readonly ComponentDefinition
        Mwp1TurretPod = Kit(Pod, "turrets", "MWP1 turret pod", 10, 10, 1400, 9000, "madbeep_mwp1_turrets.mesh", turrets: 3, held: true),
        Mwp1CargoPod = Kit(Pod, "cargo", "MWP1 cargo box", 10, 10, 300, 1500, "madbeep_mwp1_cargo.mesh", storage: new InventoryDefinition(20, 20) { Count = 2 });

    static ComponentDefinition[] Attachments =>
    [
        RatBench, RatTrunk, RatTurret, GobyBench, GobyTrunk, GobyTurret, PumaBenches, PumaRacks, PumaGunTub, CodBenches, CodRacks, CodGunTub,
        PassengerSidecar, GunSidecar, CargoSidecar, PassengerSeat, CargoBox,
        CoveredBed, PassengerBox, GunPlatform, MuleTanker, TroopCabin, GunDeck, CrewCabin, DeckCargo, TripleGunDeck, DeckBenches, TwinGunDeck, DoorGun,
        LashedCargo, Mwp1TurretPod, Mwp1CargoPod,
    ];

    /// <summary>
    /// An attachment of <paramref name="kind"/> with <paramref name="seats"/> seats and then <paramref name="turrets"/> turret
    /// mounts (its own slots, empty until a turret is installed) with their gunners' seats (<paramref name="held"/>: their riders
    /// held in), in two files back from the mount.
    /// </summary>
    static ComponentDefinition Kit(string kind, string id, string name, int width, int height, float kg, int value, string mesh, int seats = 0,
        int turrets = 0, bool held = false, InventoryDefinition? storage = null) => new($"madbeep-{kind}-{id}")
    {
        Name = name, Kind = kind, Width = width, Height = height, Weight = kg, Value = value, Mesh = mesh, Inventory = storage,
        Details = held ? [Detail("Riders out of reach")] : [],
        Slots = Mounts(turrets),
        Seats =
        [
            .. Enumerable.Range(0, seats + turrets).Select(i =>
            {
                var at = new Vector3(i % 2 == 0 ? -4 : 4, 0, -8 * (i / 2));
                var seat = new SeatDefinition(at)
                {
                    Secured = held, Side = at.X < 0 ? -1 : 1,
                    Turret = i < seats ? null : TurretSeat.Mount(MountId(i - seats), at + new Vector3(0, 8.3f, -3.5f), 0),
                };
                return i < seats ? seat with { Clip = Poses.Sit } : seat;
            }),
        ],
    };
}
