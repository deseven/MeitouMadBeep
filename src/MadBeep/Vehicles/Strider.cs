using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Strider
{
    public static VehicleEntry Entry => new(StriderId, "Strider", Top, Chassis, Templates)
    {
        Own = new("Strider: components", Components.StriderBench, Components.StriderNet),
    };

    static readonly TopView Top = new(25, 61, 480);

    /// <summary>
    /// The Strider: the hives' load carrier on the water (its physics box 22 by 6 by 56, floating 3 deep: the water is at y 0). A nest of drawn
    /// skin for two hangs over the water in the knees of four legs, each on a tarred float of its own; behind it a net full of goods, its own
    /// 20 by 20 storage, then the motor in the open; ahead of it an empty floor of boughs that takes a bay's kit (art/vehicles/strider/build.py makes its
    /// meshes). Heavy and slow for its size: a 723 kg hull that needs an engine and a screw (<see cref="Slots"/>: its stock twin 2-stroke,
    /// screw and tank make it 800 kg, 16 kW, about 18 km/h); without either it only floats.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(22, 6, 56),
        Mass = 723,
        // Two aboard and a full net: under that it lies as deep as its floats are painted, the net's bottom (y 1.9) still over the water.
        DesignLoad = 500,
        Health = 450,
        // Over the middle of what the four floats displace (Form), so that it lies level; high, as all of it stands on legs.
        CentreOfMass = new Vector3(0, 1.5f, -0.9f),
        Power = VehiclePower.Engine(0),
        Hull = new WaterHull
        {
            // Slow to turn: four floats, set far apart fore and aft.
            Draft = 3, SideDrag = 30, TurnRate = 0.7f,
            Form = Form(),
            // A grapnel on a rope, hung upright from the branch of the right front knee (art/vehicles/strider/build.py's GRAPNEL): its rope reaches a
            // bed some 24 m under the water: with a short line it couldn't anchor even close to a coast.
            Anchors = BoatAnchor(1, 250, new AnchorPlace(new Vector3(-6.6f, 9.4f, 24.6f))
            {
                Stowed = new Vector3(-6.6f, 9.9f, 24.6f), StowedRotation = Quaternion.Identity,
            }),
        },
        // The physics box is the floats and the water between them: over it the nest, the net with the motor behind it, and the floor ahead.
        Boxes =
        [
            new BodyBox(new Vector3(0, 8.4f, 5.7f), new Vector3(18, 8.8f, 18.5f)), new BodyBox(new Vector3(0, 7.8f, -15.8f), new Vector3(14, 9, 24)),
            new BodyBox(new Vector3(0, 4.6f, 21.4f), new Vector3(12, 3, 12.4f)),
        ],
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 5,
        // The leg behind the motor swings with the helm (art/vehicles/strider/build.py's MOTOR), its screw with it (Slots); the motor stands still.
        Parts = [new VehiclePart("madbeep_strider_body.mesh"), Rudder("madbeep_strider_motor.mesh", Motor, Swing)],
        // The two sit low, on the nest's floor at y 6.6: the low clips' cushions 4.5 above the point, their feet's floor 2.5.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.3f, 4.1f, 1.7f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.3f, 4.1f, 1.7f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        // The net behind the nest: what it is built for, more than any other small boat holds.
        Inventory = new InventoryDefinition(20, 20),
        // The lantern on the branch of the left front knee (art/vehicles/strider/build.py's LANTERN), lighting the water ahead.
        Lights = [Lantern(new Vector3(8.7f, 14.3f, 22))],
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The crooked chimney behind the motor, up and back (art/vehicles/strider/build.py's STACK).
        Exhausts = [new ExhaustPipe(new Vector3(5.2f, 12.4f, -25.4f), new Vector3(0.1f, 1, -0.3f))],
        // The motor behind the net.
        WreckFire = new Vector3(0, 10.5f, -20),
        WreckFireSize = 8,
        Slots = Slots(),
    };

    /// <summary>
    /// The swivel of the leg behind the motor and its screw's hub (art/vehicles/strider/build.py's MOTOR and SCREW), and how fast its helmsman swings it
    /// (degrees a second).
    /// </summary>
    static readonly Vector3 Motor = new(0, 8, -26.9f), Screw = new(0, -2.4f, -28.5f);
    const float Swing = 90;

    /// <summary>
    /// What the water feels: the four floats as they are drawn (art/vehicles/strider/build.py's FLOATS), each a closed spindle of six-sided rings, and
    /// between them nothing, so a wave passes under the nest; over them the nest itself, dry until the boat is far down.
    /// </summary>
    static HullForm Form()
    {
        List<Vector3> corners = [];
        List<int> triangles = [];

        void Spindle(Vector3 middle, Vector3 half)
        {
            const int Sides = 6;
            ReadOnlySpan<float> stations = [-1, -0.8f, -0.4f, 0, 0.4f, 0.8f, 1];
            int first = corners.Count;
            foreach (float at in stations)
            {
                // Blunt at its ends: a last ring of a fifth of its girth instead of a point.
                float girth = MathF.Max(MathF.Sqrt(1 - at * at), 0.2f);
                for (int i = 0; i < Sides; i++)
                {
                    var (sin, cos) = MathF.SinCos((i + 0.5f) * MathF.Tau / Sides);
                    corners.Add(middle + half * new Vector3(girth * cos, girth * sin, at));
                }
            }

            for (int ring = 0; ring < stations.Length - 1; ring++)
                for (int i = 0; i < Sides; i++)
                {
                    int a = first + ring * Sides + i, b = first + ring * Sides + (i + 1) % Sides;
                    triangles.AddRange([a, b, b + Sides, a, b + Sides, a + Sides]);
                }

            int last = first + (stations.Length - 1) * Sides;
            for (int i = 1; i < Sides - 1; i++) triangles.AddRange([first, first + i + 1, first + i, last, last + i, last + i + 1]);
        }

        foreach (float side in (ReadOnlySpan<float>)[1, -1])
        {
            Spindle(new Vector3(side * 7.7f, -0.2f, 17.4f), new Vector3(2.8f, 2.8f, 10));
            Spindle(new Vector3(side * 7.6f, -0.1f, -16.7f), new Vector3(3, 2.9f, 11));
        }

        Spindle(new Vector3(0, 9, 5.7f), new Vector3(9, 5, 9.5f));

        // Pointed noses, but two pairs of them, one behind the other: blunter for the drag than one slim hull.
        return new HullForm { Deadrise = 0.1f, Entrance = 0.2f, BowRise = 0.4f, Transom = 0.4f, Vertices = corners, Triangles = triangles };
    }

    /// <summary>
    /// The Strider's slots: an engine's place on the two bearers behind the net (the light bay, as the Rat's; it needs one, and it stands there as
    /// it is), its screw, and the floor of boughs ahead of the nest (art/vehicles/strider/build.py's BAY): a bench for two, or one more net; and scrap
    /// armour, single screens and hides with gaps between them, behind which nobody counts as protected.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.TwoStrokeTwin,
            Mount = new Vector3(0, 7.85f, -20), Point = Top.At(0, -20), Box = Top.Beside(1, -22.3f),
            Fit = (d, _) => Voiced(d, 0, 1200),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The screw's hub on the leg's foot (art/vehicles/strider/build.py's SCREW), the item drawn there turning and swung with the leg.
            Mount = Screw, Point = Top.At(0, -28.5f), Box = Top.Beside(-1, -27.4f),
            Adapt = Screwed(1.3f, 0, Helm(Motor - Screw, Swing)),
        },
        new SlotDefinition("foredeck")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, 21), Box = Top.Beside(-1, 21),
            Adapt = Fitted(
                (Components.StriderBench, [new("madbeep_strider_seats.mesh")],
                [
                    // Low as the nest's, across the floor (at y 6.1), so that the driver sees past them (art/vehicles/strider/build.py's BENCH).
                    new SeatDefinition(new Vector3(4.75f, 3.6f, 19.3f)) { Clip = Poses.SitLow, Name = "Bench rear", Side = -1, Yaw = -MathF.PI / 2, Secured = false },
                    new SeatDefinition(new Vector3(4.75f, 3.6f, 24.7f)) { Clip = Poses.SitLow, Name = "Bench front", Side = -1, Yaw = -MathF.PI / 2, Secured = false },
                ]),
                (Components.StriderNet, [new("madbeep_strider_cargo.mesh")], null)),
        },
        // On the poles either side of the motor; the stock one is the jar that stands there on the right (art/vehicles/strider/build.py's JAR).
        .. Tanked(EngineTier.Light, 1, ("Right tank", new Vector3(-5.7f, 10.3f, -16.9f), Top.At(-5.7f, -16.9f), Top.Beside(-1, -17.3f)),
            ("Left tank", new Vector3(5.7f, 10.3f, -16.9f), Top.At(5.7f, -16.9f), Top.Beside(1, -14.6f))),
        Armoured("strider", Top.At(4.2f, 14), Top.Beside(1, 14), 45),
    ];

    /// <summary>
    /// The Strider's templates: a four for the upgraded fit, a six fully tuned on the fast propeller for the top one, both under its scrap; on
    /// the upgraded fit the bench for two more, or the second net with a second tank beside the motor for the long way.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition strider) =>
    [
        Template(strider, Upgraded, UpgradedFit(strider)),
        Template(strider, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(strider, true), ("armour", Components.ScrapPlates),
        ]),
        Template(strider, "transport", [.. UpgradedFit(strider), ("foredeck", Components.StriderBench)]),
        Template(strider, "cargo", [.. UpgradedFit(strider), .. Tanks(strider, true), ("foredeck", Components.StriderNet)]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition strider) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(strider, false), ("armour", Components.ScrapPlates)];
}
