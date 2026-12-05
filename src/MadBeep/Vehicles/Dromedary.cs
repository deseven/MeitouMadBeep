using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Dromedary, a land barge: a 10 by 30 m flat-bed hull (its physics box 100 by 20 by 300), a 37 t chassis on five pairs of 1.3 m wheels,
    /// all driven, the front two pairs steering; slow to get going and to stop; its engine, drive, suspension and
    /// tyres are picked
    /// (<see cref="VehicleParts.Dromedary"/>). A fenced deck at y 10 with a fenced pocket over each wheel, the driver's cabin at the
    /// front in the middle (a body box of its own) and a 9.2 by 13.8 m ramp across the whole stern, stowed under the deck: it slides out and tilts to the ground (about 15
    /// degrees on flat ground, the hull kneeling) behind a gate that closes the stern while it is stowed
    /// (art/build_dromedary.py makes the meshes). Twelve turret nodes: one in each wheel's pocket near its outer edge facing out, and one either side
    /// of the cabin facing ahead, so the barrels reach past the fence. It runs over
    /// whoever it closes on (40 t: past the impacts' heavy mass, nobody stops it).
    /// </summary>
    static VehicleDefinition Dromedary(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(100, 20, 300),
        Mass = 37000,
        // A crew and some cargo; a full deck sits it lower.
        DesignLoad = 2000,
        Health = 4000,
        CentreOfMass = new Vector3(0, -8, 0),
        // Slow to stop for its 40 t, yet enough to hold it on the slopes it climbs (the brakes hold against gravity only up to their force).
        Braking = 40,
        Impacts = Impacts,
        MaxSteer = 0.35f,
        Parts = [new VehiclePart("madbeep_dromedary_body.mesh")],
        Wheels = DromedaryWheels(),
        // As thick for its 2.6 m wheels as the cars' for theirs.
        Drivetrain = Drivetrain with { Height = -12.5f, Radius = 1 },
        Boxes = [new BodyBox(new Vector3(0, 24, 128), new Vector3(30, 28, 36))],
        // A 13.8 m plate stowed under the deck (its hinge 0.8 under the planks), sliding out of the stern and tilting to the ground: kneeling
        // 35 cm (within the stock suspension's travel), on flat ground it lands at about 15 degrees; at most 26 degrees over a dip. The gate
        // closes the stern while it is stowed, as high as the bulwark.
        Ramp = new RampDefinition(new Vector3(0, 9.2f, -150), 92, 138)
        {
            Slides = true, Lowered = 0.45f, Kneel = 3.5f, Seconds = 9, Mesh = "madbeep_dromedary_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "madbeep_dromedary_gate.mesh" },
        },
        Deck = new DeckDefinition(new Vector2(-46, -146), new Vector2(46, 146), 10) { Pockets = DromedaryPockets() },
        Mounts = DromedaryMounts(),
        // A 40 t hull's big diesel: louder, heard 300 m off.
        EngineSound = new EngineSoundDefinition(650, 2200) { Kind = EngineKind.Diesel, VolumeDb = 6, Reach = 3000 },
        // A ship's horn: one low, brassy note, heard far.
        Horn = new HornDefinition { Pitch = 110, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The two stacks at the cabin's back corners, their tops turned back (art/build_dromedary.py).
        Exhausts = Pair(18.5f, 58.5f, 111.6f, new Vector3(0, 2.5f, -1.4f), 2.5f),
        // The lamps on the ram beam's brackets at the bow, their glass at z 153.6 (art/build_dromedary.py).
        Lights = HeadLights(40, 3.5f, 154),
        // Over the wheelhouse roof's back between the stacks.
        WreckFire = new Vector3(0, 42, 116),
        WreckFireSize = 40,
        Options = VehicleParts.Dromedary(),
        // The driver's chair in the cabin, its door at the back; the clip puts the hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, 10, 130)) { Name = "Driver", Driver = true, Side = -1, Exit = new Vector3(0, 10, 100) }],
    };

    static readonly float[] DromedaryAxles = [120, 60, 0, -60, -120];

    /// <summary>
    /// A pocket over each of the barge's wheels: from the deck's side out to x 64, the axle's z +-17 (mirrored on the left).
    /// </summary>
    static DeckArea[] DromedaryPockets() =>
    [
        .. DromedaryAxles.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(46, z - 17), new Vector2(64, z + 17)),
            new DeckArea(new Vector2(-64, z - 17), new Vector2(-46, z + 17)),
        }),
    ];

    /// <summary>
    /// The Dromedary's turret nodes: over each wheel at x +-60 (near the pocket's edge) facing out, and either side of the cabin facing ahead.
    /// </summary>
    static VehicleMount[] DromedaryMounts() =>
    [
        .. DromedaryAxles.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(60, 10, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-60, 10, z), -MathF.PI / 2),
        }),
        new VehicleMount(new Vector3(31, 10, 141), 0),
        new VehicleMount(new Vector3(-31, 10, 141), 0),
    ];

    /// <summary>
    /// The Dromedary's ten wheels, five pairs at z 0, +-60 and +-120 (the front two pairs steer, all are driven), the left ones mirrored; a long
    /// travel resting at its middle, so they droop 0.7 m into a dip and keep the long hull on its wheels over uneven ground.
    /// </summary>
    static WheelDefinition[] DromedaryWheels()
    {
        const float x = 56, y = -10, radius = 13;
        var wheels = new List<WheelDefinition>();
        foreach (float z in new[] { 120f, 60f, 0f, -60f, -120f })
        {
            var wheel = new WheelDefinition(new Vector3(x, y, z), radius)
            {
                Travel = 14, Rest = 0.5f, Width = 10, Steers = z > 30, Driven = true, Mesh = "madbeep_dromedary_wheel.mesh",
            };
            wheels.Add(wheel);
            wheels.Add(wheel with { Mount = new Vector3(-x, y, z), Mirrored = true });
        }

        return [.. wheels];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Dromedary's: a pump diesel, a twin diesel or a ship's diesel (a 40 t hull's: a heavy truck's power, not the old test value); all five
    /// axles driven (10x10 only); stock or
    /// heavy-duty suspension; stock or balloon tyres.
    /// </summary>
    public static OptionSlot[] Dromedary() =>
    [
        Slot("engine", "Engine",
            Engine("pump", "Pump diesel", 250, 25, 2000, 650, 2200, EngineKind.Diesel),
            Engine("twin", "Twin diesel", 400, 32, 3000, 600, 2100, EngineKind.Diesel, part: "madbeep_dromedary_engine_twin.mesh"),
            Engine("ship", "Ship diesel", 600, 40, 4500, 400, 1400, EngineKind.Diesel, louder: 3, part: "madbeep_dromedary_engine_ship.mesh")),
        // Truck wheel formulas (wheels x driven wheels): all five axles (fewer could not move its mass).
        Slot("drive", "Drive", Drive("10x10", "10x10", _ => true)),
        Slot("suspension", "Suspension",
            Suspension("stock", "Stock", 0.6f),
            Suspension("heavy", "Heavy-duty", 1)),
        Slot("tyres", "Tires",
            Tyres("stock", "Stock"),
            Tyres("balloon", "Balloon tyres", Balloon, kg: 600, steer: 0.85f, mesh: "madbeep_dromedary_wheel_balloon.mesh")),
    ];
}
