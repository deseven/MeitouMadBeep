using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What goes into a vehicle's bay, on its frame or its deck: seats, storage and turrets. The item says what it is (its weight, how
/// many seats and turrets, its storage); where its seats and turrets are on a vehicle, what they are called and what it looks like
/// there are that vehicle's slot's. The seats given here are only places round the mount for a slot that says nothing.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A small bay, 8 by 6 cells (a buggy's, a skiff's foredeck).
    /// </summary>
    public static readonly ComponentDefinition
        BenchSeat = Kit(Bay, "bench", "Small bench seat", 8, 6, 40, 400, Materials, seats: 2),
        Trunk = Kit(Bay, "trunk", "Small trunk", 8, 6, 40, 500, Chest, storage: new InventoryDefinition(20, 20) { Stacks = false }),
        TurretMount = Kit(Bay, "turret", "Small turret mount", 8, 6, 50, 2500, Bars, turrets: 1);

    /// <summary>
    /// A pickup's bed or a work boat's bow, 10 by 8 cells.
    /// </summary>
    public static readonly ComponentDefinition
        BenchSeats = Kit(Bay, "benches", "Bench seats", 10, 8, 80, 800, Materials, seats: 4),
        CargoRacks = Kit(Bay, "racks", "Cargo racks", 10, 8, 100, 900, Bars, storage: new InventoryDefinition(20, 20)),
        GunTub = Kit(Bay, "guntub", "Gun tub", 10, 8, 90, 3000, Plating, turrets: 1);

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
        CargoBox = Kit(Carriage, "cargo", "Rickshaw cargo box", 8, 8, 40, 400, Chest, storage: new InventoryDefinition(35, 35));

    /// <summary>
    /// A truck's bodies, 12 by 20 cells.
    /// </summary>
    public static readonly ComponentDefinition
        CoveredBed = Kit(Body, "bed", "Mule covered bed", 12, 20, 1200, 3000, Materials, storage: new InventoryDefinition(45, 45)),
        PassengerBox = Kit(Body, "bus", "Mule passenger box", 12, 20, 1400, 4000, Materials, seats: 10, held: true),
        GunPlatform = Kit(Body, "guns", "Mule gun platform", 12, 20, 2200, 9000, Plating, turrets: 3, held: true);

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
        DeckCargo = Kit(Deck, "cargo", "Dogfish deck cargo", 12, 20, 1500, 4000, Chest, storage: new InventoryDefinition(30, 30)),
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

    static ComponentDefinition[] Attachments =>
    [
        BenchSeat, Trunk, TurretMount, BenchSeats, CargoRacks, GunTub, PassengerSidecar, GunSidecar, CargoSidecar, PassengerSeat, CargoBox,
        CoveredBed, PassengerBox, GunPlatform, TroopCabin, GunDeck, CrewCabin, DeckCargo, TripleGunDeck, DeckBenches, TwinGunDeck, DoorGun,
        LashedCargo,
    ];

    /// <summary>
    /// An attachment of <paramref name="kind"/> with <paramref name="seats"/> seats and then <paramref name="turrets"/> crossbow
    /// turrets with their gunners' seats (<paramref name="held"/>: their riders held in), in two files back from the mount.
    /// </summary>
    static ComponentDefinition Kit(string kind, string id, string name, int width, int height, float kg, int value, string mesh, int seats = 0,
        int turrets = 0, bool held = false, InventoryDefinition? storage = null) => new($"madbeep-{kind}-{id}")
    {
        Name = name, Kind = kind, Width = width, Height = height, Weight = kg, Value = value, Mesh = mesh, Inventory = storage,
        Seats =
        [
            .. Enumerable.Range(0, seats + turrets).Select(i =>
            {
                var at = new Vector3(i % 2 == 0 ? -4 : 4, 0, -8 * (i / 2));
                return new SeatDefinition(at)
                {
                    Secured = held, Side = at.X < 0 ? -1 : 1,
                    Turret = i < seats ? null : new TurretSeat(MadBeepMod.CrossbowTurret, at + new Vector3(0, 8.3f, -3.5f), 0),
                };
            }),
        ],
    };
}
