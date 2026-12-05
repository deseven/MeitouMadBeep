using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Goby: a 5.5 m flat-bottomed plank skiff patched with steel, a fast scout (its physics box 18 by 6 by 55), floating 15 cm deep. A
    /// bench for two behind a console on the driver's side, a 5 by 5 inventory without stacking, a lantern on a post on its foredeck, a scrap
    /// engine clamped on its transom; the space ahead of the console takes one of its attachments (art/build_goby.py makes its meshes). A
    /// 350 kg hull; its engine and screw are picked (<see cref="VehicleParts.Goby"/>: the scrap twin makes it 395 kg, 15 kW, 30 km/h).
    /// </summary>
    static VehicleDefinition Goby(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(18, 6, 55),
        Mass = 350,
        // Two aboard with their gear: a light hull sinks fast under more, and its floor (y 0) has to stay over the water.
        DesignLoad = 300,
        Health = 350,
        CentreOfMass = new Vector3(0, -1.5f, -3),
        Power = VehiclePower.Engine(15000),
        TopSpeed = 30 / 0.36f,
        // A planing skiff: the scrap twin just reaches its 30 km/h cap.
        Hull = new WaterHull { Draft = 1.5f, Drag = 2.2f, SideDrag = 25, TurnRate = 0.9f },
        // Its screw astern.
        Braking = 30,
        Parts = [new VehiclePart("madbeep_goby_body.mesh")],
        // The bench's cushion's top at y 4.5, its middle at z -12: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.6f, 0, -13.5f)) { Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.6f, 0, -13.5f)) { Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern on the bow post (art/build_goby.py), lighting the water ahead.
        Lights = [Lantern(new Vector3(0, 7, 25.6f))],
        EngineSound = new EngineSoundDefinition(1400, 6500) { Kind = EngineKind.TwoStrokeTwin, Reach = 1200 },
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The pipe over the engine, up and back (art/build_goby.py).
        Exhausts = [new ExhaustPipe(new Vector3(2.4f, 11.6f, -30.6f), new Vector3(0, 1, -1))],
        // The engine on the transom.
        WreckFire = new Vector3(0, 8.8f, -29),
        WreckFireSize = 8,
        Attachments = GobyAttachments(),
        Options = VehicleParts.Goby(),
    };

    /// <summary>
    /// What the Goby takes ahead of its console (art/build_goby.py): a second bench (its cushion's middle at z 8), or crates on the floor and
    /// the foredeck (a 20 by 20 inventory, stacking).
    /// </summary>
    static AttachmentDefinition[] GobyAttachments() =>
    [
        new AttachmentDefinition("seats")
        {
            Name = "2 seats",
            Mass = 2 * SeatMass,
            Parts = [new VehiclePart("madbeep_goby_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-3.6f, 0, 6.5f)) { Name = "Front right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.6f, 0, 6.5f)) { Name = "Front left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("cargo")
        {
            Name = "Cargo boxes",
            Mass = 60,
            Parts = [new VehiclePart("madbeep_goby_cargo.mesh")],
            Inventory = new InventoryDefinition(20, 20),
        },
    ];
}

static partial class VehicleParts
{
    /// <summary>
    /// The Goby's: a scrap two-stroke twin, an inline-four or a turbo four off a car; a stock, fast or tug screw.
    /// </summary>
    public static OptionSlot[] Goby() =>
    [
        Slot("engine", "Engine",
            Engine("twin", "Scrap twin", 15, 30, 45, 1400, 6500, EngineKind.TwoStrokeTwin),
            Engine("four", "Inline-four", 25, 37, 70, 800, 6000, EngineKind.Inline4),
            Engine("turbo", "Turbo four", 40, 45, 90, 850, 6800, EngineKind.Inline4, turbo: true, louder: 2)),
        Screws(),
    ];
}
