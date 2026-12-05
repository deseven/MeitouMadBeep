using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Mule: a bonneted medium truck cobbled from scrap on the lines of the 1950s ones, 7.8 m long (its physics box 24 by 10 by 78, the cab
    /// and the bonnet boxes of their own over it); four wheels of 0.5 m radius 4.3 m apart, the rear ones driven (or all four), the front ones
    /// steering. A tall bonnet between round fenders, a headlamp on a bracket either side of the grille, a three-seat cab (the bench's riders
    /// held in) with a 5 by 5 inventory, and behind it a bare frame that takes one of its attachments (art/build_mule.py makes its meshes). It
    /// runs over the characters it hits (past the impacts' heavy mass). A 3800 kg chassis; its engine, drive, suspension and tyres are picked
    /// (<see cref="VehicleParts.Mule"/>: the scrap V6 makes it 4.2 t, 110 kW, 65 km/h).
    /// </summary>
    static VehicleDefinition Mule(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 78),
        Mass = 3800,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2500,
        // The engine's weight under the bonnet, the frame low.
        CentreOfMass = new Vector3(0, -1, 6),
        Power = VehiclePower.Engine(110000),
        TopSpeed = 65 / 0.36f,
        MaxSteer = 0.5f,
        // A truck's frontal area, about three times the Puma's: the turbo V8 reaches its 85 km/h cap on dirt with the gun platform on.
        Drag = 0.35f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_mule_body.mesh")],
        Wheels = MuleWheels(),
        // The stock suspension's differentials (VehicleParts.Mule: the off-road one's are lower), the rods as thick for the wheels as the Puma's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The cab and the bonnet over the main box.
        Boxes = [new BodyBox(new Vector3(0, 12, 10), new Vector3(21, 16, 16)), new BodyBox(new Vector3(0, 8, 27.5f), new Vector3(12.4f, 6, 19))],
        // The bench's cushions' tops at y 8.5, their middles at z 6: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so
        // held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, 4, 4.5f)) { Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 4, 4.5f)) { Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(6, 4, 4.5f)) { Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5),
        // The headlamps on their brackets by the grille, their glass at z 35.6 (art/build_mule.py).
        Lights = HeadLights(8.9f, 6, 36.1f),
        EngineSound = new EngineSoundDefinition(600, 3400) { Kind = EngineKind.V6, VolumeDb = 2, Reach = 2000 },
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The pipe out under the right side behind the tool box, back, out and down (art/build_mule.py).
        Exhausts = [new ExhaustPipe(new Vector3(9.6f, -1.6f, -12.2f), new Vector3(0.3f, -0.3f, -1))],
        // The bonnet's top over the engine.
        WreckFire = new Vector3(0, 11.3f, 27),
        WreckFireSize = 18,
        Attachments = MuleAttachments(),
        Options = VehicleParts.Mule(),
    };

    /// <summary>
    /// What the Mule's frame takes behind the cab (each with its own floor, its top at y 5.5 from z 0.6 to -38.8; art/build_mule.py): a covered
    /// bed (a 45 by 45 inventory, stacking), a passenger box (ten seats facing ahead in five rows either side of an aisle, held in), or a gun
    /// platform (three crossbow turrets down its middle on tiers stepping up toward the back, each gunner on a stool in front of theirs behind
    /// armour, held in). All heavy: the truck's springs are set for its chassis with an attachment on.
    /// </summary>
    static AttachmentDefinition[] MuleAttachments()
    {
        float[] rows = [-4.6f, -11.6f, -18.6f, -25.6f, -32.6f];
        // The tiers' floors and their gunners' cushions' middles (the turrets' feet 3.5 behind and 8.3 over the gunners' feet, as the Puma's).
        (float Floor, float Z)[] gunners = [(5.5f, -3.6f), (8, -16.6f), (10.5f, -29.6f)];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left", "Row 5 right", "Row 5 left"];
        string[] gunnerNames = ["Front gunner", "Middle gunner", "Rear gunner"];
        return
        [
            new AttachmentDefinition("cargo")
            {
                Name = "Covered bed",
                Mass = 1200,
                Parts = [new VehiclePart("madbeep_mule_cargo.mesh")],
                Inventory = new InventoryDefinition(45, 45),
            },
            new AttachmentDefinition("bus")
            {
                Name = "Passenger box",
                Mass = 1400,
                Parts = [new VehiclePart("madbeep_mule_bus.mesh")],
                // The cushions' tops at y 9.5, 4 over the floor.
                Seats =
                [
                    .. rows.SelectMany((z, i) => new[]
                    {
                        new SeatDefinition(new Vector3(-7.4f, 5, z - 1.5f)) { Name = rowNames[2 * i], Side = -1 },
                        new SeatDefinition(new Vector3(7.4f, 5, z - 1.5f)) { Name = rowNames[2 * i + 1], Side = 1 },
                    }),
                ],
            },
            new AttachmentDefinition("turrets")
            {
                Name = "Gun platform",
                Mass = 2200,
                Parts = [new VehiclePart("madbeep_mule_turrets.mesh")],
                Seats =
                [
                    .. gunners.Select((g, i) => new SeatDefinition(new Vector3(0, g.Floor, g.Z - 1.5f))
                    {
                        Name = gunnerNames[i],
                        Turret = new TurretSeat(CrossbowTurret, new Vector3(0, g.Floor + 8.3f, g.Z - 5), 0),
                    }),
                ],
            },
        ];
    }

    /// <summary>
    /// The Mule's wheels resting at (+-10, -3, 25) and, twins on one hub drawn as one wheel 0.61 m wide, (+-8.9, -3, -18) under the drawn axles (their mounts (1 - Rest) of the 2.5-unit
    /// travel above), radius 5: the rear ones driven (VehicleParts' AWD drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] MuleWheels()
    {
        const float x = 10, rearX = 8.9f, front = 25, rear = -18, radius = 5, travel = 2.5f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = "madbeep_mule_wheel.mesh" };
        float y = -3 + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.1f, Mesh = "madbeep_mule_wheel_twin.mesh" },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.1f, Mesh = "madbeep_mule_wheel_twin.mesh" },
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Mule's V8s breathe out of a stack up the cab's back right corner (art/build_mule.py), up and back.
    /// </summary>
    static readonly ExhaustPipe[] MuleStack = [new(new System.Numerics.Vector3(9.4f, 24, 0.8f), new System.Numerics.Vector3(0, 1, -0.4f))];

    /// <summary>
    /// The Mule's: a scrap V6, a big-block V8 or a turbo V8 (a medium truck's power for its 4 to 7 t); rear-wheel drive or all four; stock or
    /// off-road suspension (the body 15 cm higher on longer, softer travel, with its own axles' mesh); stock truck tyres or off-road ones (their
    /// own knobby mesh).
    /// </summary>
    public static OptionSlot[] Mule() =>
    [
        Slot("engine", "Engine",
            Engine("v6", "Scrap V6", 110, 65, 400, 600, 3400, EngineKind.V6),
            Engine("v8", "Big-block V8", 150, 75, 550, 550, 3200, EngineKind.V8, louder: 2, part: "madbeep_mule_v8.mesh", exhausts: MuleStack),
            Engine("v8turbo", "Turbo V8", 190, 85, 620, 600, 3400, EngineKind.V8, turbo: true, louder: 3, part: "madbeep_mule_v8turbo.mesh", exhausts: MuleStack)),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("awd", "AWD", _ => true)),
        Slot("suspension", "Suspension",
            Ride("stock", "Stock", 1, 0, "madbeep_mule_axles.mesh"),
            Ride("offroad", "Off-road", 1.5f, 1.5f, "madbeep_mule_axles_lifted.mesh", frequency: 1.2f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 200, steer: 0.85f, mesh: "madbeep_mule_wheel_offroad.mesh", rear: "madbeep_mule_wheel_twin_offroad.mesh")),
    ];
}
