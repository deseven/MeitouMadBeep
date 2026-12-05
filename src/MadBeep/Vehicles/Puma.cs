using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Puma: a muscle car's front on a pickup's back, cobbled from scrap, 4.7 m long (its physics box 19 by 8 by 48); its rear wheels of
    /// 0.36 m radius driven (or all four), the front ones steering, 2.8 m apart. A bonnet with a scoop, two round headlamps in the grille's ends, a two-seat
    /// cab and a pickup bed behind it that takes one of its attachments; a 5 by 5 inventory of its own (art/build_puma.py makes its meshes). It
    /// hits the characters it runs into. A 1150 kg chassis; its engine, drive, suspension and tyres are picked (<see cref="VehicleParts.Puma"/>: the
    /// scrap V6 makes it 1320 kg, 70 kW, 70 km/h).
    /// </summary>
    static VehicleDefinition Puma(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(19, 8, 48),
        Mass = 1150,
        DesignLoad = OneRider,
        Health = 900,
        // The engine's weight up front.
        CentreOfMass = new Vector3(0, -2.5f, 2),
        Power = VehiclePower.Engine(70000),
        TopSpeed = 70 / 0.36f,
        // A closed pickup's drag, more than the Geep's open body: the turbo V8 reaches its 100 km/h cap with little to spare.
        Drag = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_puma_body.mesh")],
        Wheels = PumaWheels(),
        // The stock suspension's differentials (VehicleParts.Puma: the lifted one's are lower).
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushions' tops at y -1.7 (low, the heads under the roof; the legs reach below the floor), their middles at z 2.85: the
        // sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.8f, -6.2f, 1.35f)) { Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(3.8f, -6.2f, 1.35f)) { Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5),
        // The headlamps in the grille's ends, their glass at z 22.8 (art/build_puma.py).
        Lights = HeadLights(6.9f, 0.9f, 23.25f),
        EngineSound = new EngineSoundDefinition(700, 5000) { Kind = EngineKind.V6, Reach = 1500 },
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // One pipe a bank, out under the rear bumper (art/build_puma.py).
        Exhausts = Pair(5.4f, -3.6f, -23.15f, new Vector3(0, 0.1f, -1)),
        // The bonnet's scoop over the engine (art/build_puma.py, 3.25 ahead in the vehicle's space).
        WreckFire = new Vector3(0, 5.3f, 15.5f),
        WreckFireSize = 15,
        Attachments = PumaAttachments(),
        Options = VehicleParts.Puma(),
    };

    /// <summary>
    /// What the Puma's bed takes (its floor at y -0.4, z -1.55 to -21.35; art/build_puma.py): four seats in two rows (their cushions' tops at y
    /// 2, their middles at z -6.35 and -14.95), cargo racks (a 20 by 20 inventory, stacking), or a crossbow turret on a pedestal over the rear axle,
    /// tall enough to fire over the cab, its gunner on a stool in front of it.
    /// </summary>
    static AttachmentDefinition[] PumaAttachments() =>
    [
        new AttachmentDefinition("seats")
        {
            Name = "4 seats",
            Mass = 4 * SeatMass,
            Parts = [new VehiclePart("madbeep_puma_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-3.2f, -2.5f, -7.85f)) { Name = "Bed front right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.2f, -2.5f, -7.85f)) { Name = "Bed front left", Side = 1, Secured = false },
                new SeatDefinition(new Vector3(-3.2f, -2.5f, -16.45f)) { Name = "Bed rear right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.2f, -2.5f, -16.45f)) { Name = "Bed rear left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("cargo")
        {
            Name = "Cargo racks",
            Mass = 100,
            Parts = [new VehiclePart("madbeep_puma_cargo.mesh")],
            Inventory = new InventoryDefinition(20, 20),
        },
        new AttachmentDefinition("turret")
        {
            Name = "Turret",
            Mass = TurretMass,
            Parts = [new VehiclePart("madbeep_puma_turret.mesh")],
            // The turret's foot on the pedestal's ring; the gunner's stool's top at y 1.
            Seats =
            [
                new SeatDefinition(new Vector3(0, -3.5f, -8.65f))
                {
                    Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 6.8f, -12.75f), 0),
                },
            ],
        },
    ];

    /// <summary>
    /// The Puma's four wheels resting at (+-7.8, -3, 15.25) and, wider under the bed's flares, (+-8.7, -3, -12.75) under the drawn axles (their mounts (1 - Rest) of the 2-unit travel above), radius
    /// 3.6: the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] PumaWheels()
    {
        const float frontX = 7.8f, rearX = 8.7f, front = 15.25f, rear = -12.75f, radius = 3.6f, travel = 2;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = "madbeep_puma_wheel.mesh" };
        float y = -3 + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(frontX, y, front), Steers = true },
            wheel with { Mount = new Vector3(-frontX, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true },
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Puma's: a scrap V6, the big-block V8 or the V8 with a turbo (poor scrap engines: 70 to 110 kW); rear-wheel drive or 4x4; stock or lifted suspension (the
    /// body 10 cm higher on longer, softer travel, with its own axles' mesh); stock street tyres, off-road ones (their own knobby mesh) or tracks.
    /// </summary>
    public static OptionSlot[] Puma() =>
    [
        Slot("engine", "Engine",
            Engine("v6", "Scrap V6", 70, 70, 170, 700, 5000, EngineKind.V6),
            Engine("v8", "Big-block V8", 90, 85, 250, 650, 5200, EngineKind.V8, louder: 2, part: "madbeep_puma_v8.mesh"),
            Engine("v8turbo", "Turbo V8", 110, 100, 285, 700, 5500, EngineKind.V8, turbo: true, louder: 3, part: "madbeep_puma_v8turbo.mesh")),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Ride("stock", "Stock", 1, 0, "madbeep_puma_axles.mesh"),
            Ride("lifted", "Lifted", 1.5f, 1, "madbeep_puma_axles_lifted.mesh", frequency: 1.2f)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 60, steer: 0.85f, mesh: "madbeep_puma_wheel_offroad.mesh"),
            // The same units as the Geep's, a little wider than its tyres; the body stands 0.16 m higher on them.
            Tracks(0.2f)),
    ];
}
