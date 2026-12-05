using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Geep: a one-seat scout cobbled from scrap on the lines of the quarter-ton field car, a stubby 2.4 m body round a full-size cockpit
    /// (its physics box 15 by 6 by 24), four wheels of 0.3 m radius 1.52 m apart, all driven, the front ones steering. Its seat is on the
    /// centreline behind the cowl, open unless the closed cabin is picked; two headlamps in its grille; behind it the load bed, a 10 by 10
    /// inventory without stacking; no attachments (art/build_geep.py makes its meshes). It hits the characters it runs into. A 490 kg
    /// chassis; its engine, suspension, tyres, cabin and armour are picked (<see cref="VehicleParts.Geep"/>: the rebored inline-four makes
    /// it 600 kg, 37.3 kW, 100 km/h).
    /// </summary>
    static VehicleDefinition Geep(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(15, 6, 24),
        Mass = 490,
        DesignLoad = OneRider,
        Health = 400,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = VehiclePower.Engine(37300),
        // An open body's drag (about 1 m² at 0.8): the rebored inline-four reaches 100 km/h on dirt with power to spare.
        Drag = 0.1f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_geep_body.mesh")],
        Wheels = GeepWheels(),
        Drivetrain = Drivetrain with { Height = -3 },
        // An open seat until the closed cabin is picked. The cushion's top at y 0, its middle at z -3: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, -4.5f, -4.5f)) { Name = "Driver", Driver = true, Side = -1, Secured = false }],
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The headlamps in the grille's upper corners, their glass at z 10.5 (art/build_geep.py).
        Lights = HeadLights(3.65f, 2.5f, 11),
        EngineSound = new EngineSoundDefinition(800, 6800) { Kind = EngineKind.Inline4, Reach = 1000 },
        // A scout's thin, high beep.
        Horn = new HornDefinition { Pitch = 640, Interval = 1.2f, Harmonics = 5 },
        // The tailpipe under the back on the right, back, out and up a little (art/build_geep.py).
        Exhausts = [new ExhaustPipe(new Vector3(4.8f, -3, -11.2f), new Vector3(0.3f, 0.4f, -1.7f))],
        // On the bonnet over the engine (art/build_geep.py).
        WreckFire = new Vector3(0, 4, 7.2f),
        WreckFireSize = 11,
        Options = VehicleParts.Geep(),
    };

    /// <summary>
    /// The Geep's four wheels at (+-6.3, -3, +-7.6), radius 3: all driven, the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] GeepWheels()
    {
        const float x = 6.3f, y = -3, z = 7.6f, radius = 3;
        const string mesh = "madbeep_geep_wheel.mesh";
        return
        [
            new WheelDefinition(new Vector3(x, y, z), radius) { Steers = true, Driven = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, z), radius) { Steers = true, Driven = true, Mesh = mesh, Mirrored = true },
            new WheelDefinition(new Vector3(x, y, -z), radius) { Driven = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, -z), radius) { Driven = true, Mesh = mesh, Mirrored = true },
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Geep's: a scrap inline-four, the rebored one it was built with, a turbo, or a V6 far too big for it (made for the monster tyres
    /// and the tracks); always 4x4; stock or off-road suspension; stock, off-road or monster tyres, or tracks; an open or a closed cabin; with
    /// or without armour.
    /// </summary>
    public static OptionSlot[] Geep() =>
    [
        Slot("engine", "Engine",
            Engine("scrap", "Scrap inline-four", 28, 85, 95, 750, 6000, EngineKind.Inline4),
            Engine("rebored", "Rebored inline-four", 37.3f, 100, 110, 800, 6800, EngineKind.Inline4),
            Engine("turbo", "Turbo inline-four", 50, 115, 125, 850, 7000, EngineKind.Inline4, turbo: true, part: "madbeep_geep_turbo.mesh"),
            // A truck's V6 tuned up, in a car a sixth of that truck's mass.
            Engine("v6", "Swapped V6", 110, 140, 185, 700, 6000, EngineKind.V6, louder: 3, part: "madbeep_geep_v6.mesh", exhausts: GeepPipes)),
        Slot("drive", "Drive", Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 40, steer: 0.85f, mesh: "madbeep_geep_wheel_offroad.mesh"),
            GeepMonster(),
            GeepTracks()),
        Slot("cabin", "Cabin",
            new VehicleOption("open") { Name = "Open", Apply = d => d with { Parts = [.. d.Parts, new VehiclePart("madbeep_geep_screen.mesh")] } },
            // A roof on the windshield's frame and the roll hoop, a back wall: its seat holds its driver in (and out of an attacker's reach).
            new VehicleOption("closed")
            {
                Name = "Closed",
                Apply = d => d with
                {
                    Mass = d.Mass + 45,
                    Parts = [.. d.Parts, new VehiclePart("madbeep_geep_cabin.mesh")],
                    Seats = [.. d.Seats.Select(s => s with { Secured = true })],
                },
            }),
        Slot("armour", "Armor",
            new VehicleOption("none") { Name = "None" },
            // About 0.15 m² of 6 mm plate a square metre covered: a grille guard, two entry plates and a shield behind the seat.
            new VehicleOption("plates")
            {
                Name = "Scrap plates",
                Apply = d => d with { Mass = d.Mass + 130, Health = d.Health + 250, Parts = [.. d.Parts, new VehiclePart("madbeep_geep_armour.mesh")] },
            }),
    ];

    /// <summary>
    /// The V6's six pipes, three a side straight out of the bonnet's sides over the fenders (art/build_geep.py), each a small outlet.
    /// </summary>
    static readonly ExhaustPipe[] GeepPipes =
    [
        .. new[] { 5.7f, 7, 8.3f }.SelectMany(z => new[] { -1, 1 }.Select(side =>
            new ExhaustPipe(new Vector3(side * 6.5f, 3.25f, z), new Vector3(side * 1.6f, 0.5f, -0.3f)) { Scale = 0.6f })),
    ];

    /// <summary>
    /// Mud tyres: paddle lugs that dig into anything loose and hold on it far better than the off-road ones, at the price of rolling harder
    /// everywhere and squirming on hard floors.
    /// </summary>
    static readonly GroundResponse Mud = new(
    [
        new(0.07f, 0.88f),   // Sand
        new(0.06f, 0.9f),    // Grass
        new(0.04f, 0.85f),   // Concrete
        new(0.04f, 0.78f),   // Wood
        new(0.035f, 0.7f),   // Metal
        new(0.14f, 0.5f),    // Water
        new(0.07f, 0.9f),    // Mud
        new(0.07f, 0.78f),   // Snow (ash)
        new(0.05f, 0.95f),   // Dirt
    ]);

    /// <summary>
    /// Tracks: a long sole with grousers holds on every ground as nothing on wheels does, and costs the most to turn.
    /// </summary>
    static readonly GroundResponse Tracked = new(
    [
        new(0.09f, 1.05f),   // Sand
        new(0.08f, 1.1f),    // Grass
        new(0.06f, 1.0f),    // Concrete
        new(0.06f, 0.9f),    // Wood
        new(0.05f, 0.8f),    // Metal
        new(0.14f, 0.6f),    // Water
        new(0.09f, 1.1f),    // Mud
        new(0.09f, 0.95f),   // Snow (ash)
        new(0.07f, 1.15f),   // Dirt
    ]);

    /// <summary>
    /// The monster tyres: mud tyres of twice the stock radius (0.6 m) and 0.4 m wide, too big for the arches, so on longer axles outside the
    /// fenders (2.04 m apart instead of 1.26 m); the car stands 0.3 m higher on them. 45 kg more a corner with their wheels and the axles'
    /// extensions, a top speed a quarter lower (the gearing is the stock tyres'), and less steering lock.
    /// </summary>
    static VehicleOption GeepMonster() =>
        Tyres("monster", "Monster", Mud, kg: 180, steer: 0.75f, mesh: "madbeep_geep_wheel_monster.mesh").Then(d => d with
        {
            TopSpeed = d.TopSpeed * 0.75f,
            Wheels = [.. d.Wheels.Select(w => w with { Radius = 6, Width = 4, Mount = w.Mount with { X = MathF.Sign(w.Mount.X) * 10.2f } })],
            Drivetrain = d.Drivetrain is { } axles ? axles with { Radius = 0.5f } : null,
        });

    /// <summary>
    /// What the four track units' running gear takes of the engine's power before any reaches the ground (kW): more than the scrap
    /// inline-four makes, which can't turn them at all.
    /// </summary>
    const float TrackLoss = 30;

    /// <summary>
    /// The tracks: a triangular track unit on each hub in the wheel's place (art/build_geep.py: the sprocket on the hub, an idler low at
    /// each end, a belt of 22 links 0.3 m wide), its sole 0.52 m under the hub, so the car stands 0.22 m higher; the front units steer as
    /// the wheels did. 60 kg more a corner, a top speed less than half the engine's, <see cref="TrackLoss"/> of its power lost in them.
    /// On the ground each is a wheel of that radius: only drawn as a track.
    /// </summary>
    static VehicleOption GeepTracks()
    {
        var track = new TrackDefinition("madbeep_geep_track_link.mesh")
        {
            Wheels =
            [
                new TrackWheel(new Vector2(0, 0), 2) { Mesh = "madbeep_geep_track_sprocket.mesh" },
                new TrackWheel(new Vector2(4.6f, -3.5f), 1.1f) { Mesh = "madbeep_geep_track_idler.mesh" },
                new TrackWheel(new Vector2(-4.6f, -3.5f), 1.1f) { Mesh = "madbeep_geep_track_idler.mesh" },
            ],
            Links = 22,
            Lift = 0.2f,
        };
        return Tyres("tracks", "Tracks", Tracked, kg: 240, steer: 0.8f, mesh: "madbeep_geep_track_frame.mesh").Then(d => d with
        {
            TopSpeed = d.TopSpeed * 0.45f,
            Power = d.Power with { Watts = MathF.Max(1, d.Power.Watts - TrackLoss * 1000) },
            Wheels = [.. d.Wheels.Select(w => w with { Radius = 5.2f, Width = 3, Mount = w.Mount with { X = MathF.Sign(w.Mount.X) * 6.7f }, Track = track })],
        });
    }
}
