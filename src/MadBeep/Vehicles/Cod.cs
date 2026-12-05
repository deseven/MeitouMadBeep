using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Cod: a 9 m plank sampan, a common workhorse (its physics box 24 by 8 by 90), floating 35 cm deep. The helmsman sits on the stern
    /// deck's edge by the tiller of a scrap engine on a pivot (a long shaft over the transom), two more on a thwart under an arched straw-mat
    /// canopy; a 10 by 10 inventory without stacking, a lantern on a bamboo pole at the bow; the floor between the canopy and the bow deck
    /// takes one of its attachments (art/build_cod.py makes its meshes). A 1500 kg hull; its engine and screw are picked
    /// (<see cref="VehicleParts.Cod"/>: the thumper single makes it 1650 kg, 20 kW, 16 km/h).
    /// </summary>
    static VehicleDefinition Cod(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(24, 8, 90),
        Mass = 1500,
        // Its crew and a load of goods: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 800,
        Health = 900,
        CentreOfMass = new Vector3(0, -2, -3),
        Power = VehiclePower.Engine(20000),
        TopSpeed = 16 / 0.36f,
        Hull = new WaterHull { Draft = 3.5f, Drag = 18, SideDrag = 30, TurnRate = 0.55f },
        Braking = 14,
        Parts = [new VehiclePart("madbeep_cod_body.mesh")],
        // Everyone's feet on the floor (y 0.6), the seats' tops 4.5 over it: the stern deck's edge (its middle at z -29.5) and the thwart
        // under the canopy (z -12); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 0.6f, -31)) { Name = "Helmsman", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(-4.5f, 0.6f, -13.5f)) { Name = "Thwart right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.5f, 0.6f, -13.5f)) { Name = "Thwart left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The lantern on the bow pole (art/build_cod.py).
        Lights = [Lantern(new Vector3(0, 13.4f, 43.2f))],
        EngineSound = new EngineSoundDefinition(450, 1900) { Kind = EngineKind.Diesel, Reach = 1500 },
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        // The pipe over the engine on the stern deck, up and back (art/build_cod.py).
        Exhausts = [new ExhaustPipe(new Vector3(3.2f, 18.4f, -41.8f), new Vector3(0, 1, -1))],
        // The engine's head.
        WreckFire = new Vector3(0, 14.8f, -40),
        WreckFireSize = 12,
        Attachments = CodAttachments(),
        Options = VehicleParts.Cod(),
    };

    /// <summary>
    /// What the Cod takes between its canopy and its bow deck (art/build_cod.py): two thwarts for four (their middles at z 15 and 23), cargo
    /// under a net (a 30 by 30 inventory, stacking), or a crossbow turret on a pedestal with its gunner on a stool ahead of it.
    /// </summary>
    static AttachmentDefinition[] CodAttachments() =>
    [
        new AttachmentDefinition("seats")
        {
            Name = "4 seats",
            Mass = 4 * SeatMass,
            Parts = [new VehiclePart("madbeep_cod_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-4, 0.6f, 13.5f)) { Name = "Row 1 right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(4, 0.6f, 13.5f)) { Name = "Row 1 left", Side = 1, Secured = false },
                new SeatDefinition(new Vector3(-4, 0.6f, 21.5f)) { Name = "Row 2 right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(4, 0.6f, 21.5f)) { Name = "Row 2 left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("cargo")
        {
            Name = "Cargo",
            Mass = 150,
            Parts = [new VehiclePart("madbeep_cod_cargo.mesh")],
            Inventory = new InventoryDefinition(30, 30),
        },
        new AttachmentDefinition("turret")
        {
            Name = "Turret",
            Mass = TurretMass + 40,
            Parts = [new VehiclePart("madbeep_cod_turret.mesh")],
            // The turret's foot on the pedestal's ring, 3.5 behind and 8.3 over the gunner's feet (as the Puma's); the stool's middle at z 21.5.
            Seats =
            [
                new SeatDefinition(new Vector3(0, 0.6f, 20))
                {
                    Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 8.9f, 16.5f), 0),
                },
            ],
        },
    ];
}

static partial class VehicleParts
{
    /// <summary>
    /// The Cod's: a one-cylinder thumper, a scrap diesel or a truck's diesel; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Cod() =>
    [
        Slot("engine", "Engine",
            Engine("thumper", "Thumper single", 20, 16, 150, 450, 1900, EngineKind.Diesel),
            Engine("diesel", "Scrap diesel", 35, 20, 220, 600, 2400, EngineKind.Diesel),
            Engine("truck", "Truck diesel", 60, 24, 320, 600, 2600, EngineKind.Diesel, louder: 2)),
        Screws(),
    ];
}
