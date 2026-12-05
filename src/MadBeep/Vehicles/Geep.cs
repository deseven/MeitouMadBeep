using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Geep: a one-seat scout cobbled from scrap on the lines of the quarter-ton field car, a stubby 2.4 m body round a full-size cockpit
    /// (its physics box 15 by 6 by 24), four wheels of 0.3 m radius 1.52 m apart, the rear ones driven (or all four), the front ones steering. Its seat is on the
    /// centreline behind the bare cowl (no windshield), two headlamps in its grille; behind it the load bed, a 10 by 10 inventory without stacking; no attachments (art/build_geep.py makes its meshes). It hits
    /// the characters it runs into. A 490 kg chassis; its engine, suspension and tyres are picked (<see cref="VehicleParts.Geep"/>: the rebored
    /// inline-four makes it 600 kg, 37.3 kW, 100 km/h).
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
        // The cushion's top at y 0, its middle at z -3: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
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
    /// The Geep's four wheels at (+-6.3, -3, +-7.6), radius 3: the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] GeepWheels()
    {
        const float x = 6.3f, y = -3, z = 7.6f, radius = 3;
        const string mesh = "madbeep_geep_wheel.mesh";
        return
        [
            new WheelDefinition(new Vector3(x, y, z), radius) { Steers = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, z), radius) { Steers = true, Mesh = mesh, Mirrored = true },
            new WheelDefinition(new Vector3(x, y, -z), radius) { Driven = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, -z), radius) { Driven = true, Mesh = mesh, Mirrored = true },
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Geep's: a scrap inline-four, the rebored one it was built with, or a turbo; rear-wheel drive or 4x4; stock or off-road suspension and tyres.
    /// </summary>
    public static OptionSlot[] Geep() =>
    [
        Slot("engine", "Engine",
            Engine("scrap", "Scrap inline-four", 28, 85, 95, 750, 6000, EngineKind.Inline4),
            Engine("rebored", "Rebored inline-four", 37.3f, 100, 110, 800, 6800, EngineKind.Inline4),
            Engine("turbo", "Turbo inline-four", 50, 115, 125, 850, 7000, EngineKind.Inline4, turbo: true, part: "madbeep_geep_turbo.mesh")),
        Slot("drive", "Drive", Drive("rwd", "RWD", Rear), Drive("4x4", "4x4", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("offroad", "Off-road", 1)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("offroad", "Off-road", OffRoad, kg: 40, steer: 0.85f, mesh: "madbeep_geep_wheel_offroad.mesh")),
    ];
}
