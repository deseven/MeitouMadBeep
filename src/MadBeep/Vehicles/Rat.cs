using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Rat: a 4.4 m buggy frame (its physics box 18 by 6 by 44) under a roll cage, a short bonnet, four wheels 3.2 m
    /// apart (a narrow front pair of 0.33 m radius, a wider rear one of 0.42 m on fat tyres), the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, two headlamps on the bonnet, two bucket seats side by side (the driver's on its -x side) and behind them an empty bay for one of its
    /// attachments, a 5 by 5 inventory of its own (art/build_rat.py makes its meshes); it hits the characters it runs into. A 765 kg chassis;
    /// its engine, suspension and tyres are picked (<see cref="VehicleParts.Rat"/>: the twin 2-stroke makes it 820 kg, 16.1 kW).
    /// </summary>
    static VehicleDefinition Rat(string id, string name) => Frame(id, name, VehiclePower.Engine(16100)) with
    {
        Size = new Vector3(18, 6, 44),
        Mass = 765,
        DesignLoad = OneRider,
        // A car's air drag for its frame: flat out about 90 km/h on dirt with the twin 2-stroke.
        Drag = 0.051f,
        Parts = [new VehiclePart("madbeep_rat_body.mesh")],
        Wheels = RatWheels(),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the feet: the hips on the low cushion (its top at y 0, its middle at z
        // 3.9), the head under the roof bars; the legs, bent as the clip has them, reach into the foot wells sunk in the floor.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.4f, -4.5f, 2.4f)) { Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.4f, -4.5f, 2.4f)) { Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5),
        // The bucket headlamps on stalks on the bonnet, their glass at z 17 (art/build_rat.py).
        Lights = HeadLights(5, 2.6f, 17.5f),
        EngineSound = new EngineSoundDefinition(2200, 9500) { Kind = EngineKind.TwoStrokeTwin, Reach = 1200 },
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // The twin's expansion chambers along the sides, their stingers' ends behind the engine, up and back (art/build_rat.py).
        Exhausts = Pair(7, 6.6f, -23.4f, new Vector3(0, 1.4f, -1)),
        // The top of the engine's head behind the bay (art/build_rat.py, stretched back).
        WreckFire = new Vector3(0, 5.2f, -17),
        WreckFireSize = 12,
        Attachments = RatAttachments(),
        Options = VehicleParts.Rat(),
    };

    /// <summary>
    /// What the Rat's bay takes (its floor at y -2, z -1.5 to -14.4): a trunk (the game's chest across it, a 20 by 20 inventory without
    /// stacking), a second row of two seats (their cushions' middles at z -8; -x is the vehicle's right), or the crossbow turret on an armoured
    /// housing over the engine with its gunner's seat in the bay.
    /// </summary>
    static AttachmentDefinition[] RatAttachments() =>
    [
        new AttachmentDefinition("trunk")
        {
            Name = "Trunk",
            Mass = 30,
            Parts = [new VehiclePart("chest.mesh") { Offset = new Vector3(0, -1.7f, -8), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2) }],
            Inventory = new InventoryDefinition(20, 20) { Stacks = false },
        },
        new AttachmentDefinition("seats")
        {
            Name = "2 seats",
            Mass = 2 * SeatMass,
            Parts = [new VehiclePart("madbeep_rat_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-3.4f, -4.5f, -9.5f)) { Name = "Rear right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.4f, -4.5f, -9.5f)) { Name = "Rear left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("turret")
        {
            Name = "Turret",
            Mass = TurretMass,
            Parts = [new VehiclePart("madbeep_rat_gunmount.mesh")],
            // The turret's foot on the housing's top (y 8.2), its stem below the foot buried in it as in a wall, facing ahead.
            Seats =
            [
                new SeatDefinition(new Vector3(0, -4.5f, -9.5f))
                {
                    Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 8.2f, -17.2f), 0),
                },
            ],
        },
    ];

    /// <summary>
    /// The Rat's four wheels, 3.2 m apart, the ground 7 under its origin at rest: a narrow front pair of radius 3.3 at x +-7.6 that steers,
    /// a wider rear pair of radius 4.2 on fat tyres at x +-9.4, driven (VehicleParts' 4x4 drives all), with their own mesh; the left ones
    /// mirrored (art/build_rat.py).
    /// </summary>
    static WheelDefinition[] RatWheels()
    {
        // The mounts a radius over the same line, so the frame sits level on wheels of two sizes.
        const float frontX = 7.6f, rearX = 9.4f, z = 16, ground = -7;
        var front = new WheelDefinition(Vector3.Zero, 3.3f) { Width = 2.4f, Steers = true, Mesh = "madbeep_rat_wheel.mesh" };
        var rear = new WheelDefinition(Vector3.Zero, 4.2f) { Width = 3.4f, Driven = true, Mesh = "madbeep_rat_wheel_rear.mesh" };
        return
        [
            front with { Mount = new Vector3(frontX, ground + front.Radius, z) },
            front with { Mount = new Vector3(-frontX, ground + front.Radius, z), Mirrored = true },
            rear with { Mount = new Vector3(rearX, ground + rear.Radius, -z) },
            rear with { Mount = new Vector3(-rearX, ground + rear.Radius, -z), Mirrored = true },
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Rat's: a 2-stroke single, the twin it was built with, or the twin with a blower; rear-wheel drive or 4x4; three suspensions; stock tyres or sand paddles.
    /// </summary>
    public static OptionSlot[] Rat() =>
    [
        Slot("engine", "Engine",
            Engine("single", "Rattler single", 11, 75, 35, 2400, 10000, EngineKind.TwoStrokeTwin, part: "madbeep_rat_engine_single.mesh"),
            Engine("twin", "Twin 2-stroke", 16.1f, 90, 55, 2200, 9500, EngineKind.TwoStrokeTwin, part: "madbeep_rat_engine_twin.mesh"),
            Engine("blower", "Blower twin", 24, 105, 75, 2500, 10500, EngineKind.TwoStrokeTwin, turbo: true, part: "madbeep_rat_engine_blower.mesh")),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1),
            Suspension("long", "Long-travel", 1.4f, frequency: 1.2f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Sand paddles", OffRoad, kg: 40, steer: 0.85f, mesh: "madbeep_rat_wheel_paddle.mesh", rear: "madbeep_rat_wheel_rear_paddle.mesh")),
    ];
}
