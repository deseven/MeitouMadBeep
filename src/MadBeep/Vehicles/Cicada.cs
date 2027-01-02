using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Cicada
{
    public static VehicleEntry Entry => new(CicadaId, "Cicada", Top, Chassis, Templates)
    {
        Own = new("Cicada: components", Components.SideCells, Components.TailFins),
    };

    static readonly TopView Top = new(98, 524, 480);

    /// <summary>
    /// The Cicada, an airship whose deck clings to it as its namesake does to a branch: a 50 m bag of sailcloth in a net of straps (a body box of its
    /// own, and the 25 m its pilot keeps clear all round), a long pole hung in those, and under that, on six thin jointed legs, a 5 by 16 m deck of
    /// planks on pierced ribs (its physics box 50 by 6 by 160, its deck at y 3), 4 m under the bag, standing on two runners. The thin shell of a
    /// capsule, a hide laced over the quarter it has lost, is its cabin at the bow (three body boxes; three chairs: the pilot's, the co-pilot's and
    /// the navigator's, the last two for show); a 3 by 2.2 m ramp closes the stern; there is a slatted pocket with a turret node at each of the
    /// deck's four corners, ropes round it all. Its gas lifts 6.5 t whatever its engine does: 4.1 t of it is the ship with its stock engine and tanks
    /// (a 3.5 t chassis, the V6 diesel and two medium tanks) and their 130 kg of fuel, so it takes a deck of people and four turrets, and climbs
    /// slower the more it carries (1 m/s with a ton and a half to spare). A propeller in a hoop under the bag's stern pushes it, forward and back,
    /// and a smaller one across under its bow turns it: each runs only while it is needed, and it makes no way sideways. Slow (30 km/h with the stock
    /// engine), level and steady; broken it sinks to the ground, and only destroyed it falls (art/vehicles/cicada/build.py makes the meshes). Its engines, gas
    /// cells, armour and steering are its slots' (<see cref="Slots"/>): every one of them comes out of what its deck carries.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(50, 6, 160),
        Mass = 3530,
        // A deck of people with their gear and a turret or two.
        DesignLoad = 1500,
        Health = 1500,
        CentreOfMass = new Vector3(0, -1, 0),
        Power = VehiclePower.Engine(0),
        // The bag's drag: its propeller's push on the V6 diesel meets it at 30 km/h.
        Drag = 5.89f,
        Parts = [new VehiclePart("madbeep_cicada_body.mesh")],
        Wheels = Skids(),
        Boxes =
        [
            // The cabin: its capsule, drawn in to the nose (three boxes inside its curve), the first one across the whole deck, so that nobody
            // squeezes past it onto the bow, where the floor narrows.
            new BodyBox(new Vector3(0, 12, 54), new Vector3(44, 18, 8)),
            new BodyBox(new Vector3(0, 12.5f, 64.5f), new Vector3(36, 19, 13)),
            new BodyBox(new Vector3(0, 9.5f, 76), new Vector3(24, 13, 10)),
            // The bag (the box inside its round), nothing to lie on.
            new BodyBox(Bag, new Vector3(64, 64, 440)) { Carries = false },
        ],
        Ramp = new RampDefinition(new Vector3(0, 3, -80), 30, 22) { Lowered = 0.35f, Mesh = "madbeep_cicada_ramp.mesh" },
        Deck = new DeckDefinition(new Vector2(-23, -78), new Vector2(23, 78), 3) { Pockets = Pockets() },
        Mounts = Mounts(),
        // The pilot's chair behind its wheel and the capsule's window, the co-pilot's and the navigator's behind it, either side of the doorway in its
        // boarded end (art/vehicles/cicada/gondola.py).
        Seats =
        [
            new SeatDefinition(new Vector3(0, 3, 66)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1, Exit = new Vector3(0, 3, 44) },
            new SeatDefinition(new Vector3(-13, 3, 55)) { Clip = Poses.SitTucked, Name = "Co-pilot", Side = -1, Exit = new Vector3(-8, 3, 44) },
            new SeatDefinition(new Vector3(13, 3, 55)) { Clip = Poses.Sit, Name = "Navigator", Side = 1, Exit = new Vector3(8, 3, 44) },
        ],
        // The cabin's lockers.
        Inventory = new InventoryDefinition(10, 8),
        // The lamp on its stalk off the bow, looking ahead and down (art/vehicles/cicada/gondola.py).
        Lights = [new VehicleLight(new Vector3(13, 5.4f, 85.4f), new Vector3(0, -0.35f, 1)) { Radius = 600, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            Gas = new GasLift(6500) { Spare = 1500, Radius = 250, PropellerRadius = 14, LeakSink = 35 },
            // The middle of the bag's underside.
            Hub = new Vector3(0, 43, 0),
            MaxClimb = 10,
            SinkRate = 30,
            DescentRate = 30,
            TouchRate = 5,
            // A 50 m bag turned by one small propeller.
            TurnRate = 0.25f,
            SpoolSeconds = 4,
            Wade = 4,
            // A 16 m deck stands level: ground that differs by more than 0.7 m under it is no spot.
            SpotSlope = 0.04f,
            // The air moves it little and does not tip it.
            Gusts = 4,
            Wander = 3,
            Steadiness = 0.85f,
            Rotors =
            [
                new RotorDefinition("madbeep_cicada_propeller.mesh", Propeller, Vector3.UnitZ) { Rpm = 420, Blades = 3, Drive = RotorDrive.Thrust },
                new RotorDefinition("madbeep_cicada_thruster.mesh", Thruster, Vector3.UnitX) { Rpm = 640, Blades = 3, Drive = RotorDrive.Turn },
            ],
        },
        // A light frame on runners, set down gently or at the pace its leaking gas lets it (3.5 m/s): that it stands.
        Crashes = new CrashDefinition { VerticalShare = 0.6f, BreakSpeed = 8, RiderFullG = 18 },
        // An air horn: one long low note.
        Horn = new HornDefinition { Pitch = 180, Interval = 1, Harmonics = 12, VolumeDb = 4, Reach = 3500 },
        // The right engine's pipe, out past the propeller's hoop, down and back (art/vehicles/cicada/gondola.py).
        Exhausts = [new ExhaustPipe(new Vector3(-15.6f, 17.4f, -175.4f), new Vector3(-0.6f, -0.5f, -0.7f)) { Scale = 1.5f }],
        // The bag's middle: the gas burns.
        WreckFire = Bag,
        WreckFireSize = 60,
        Slots = Slots(),
    };

    /// <summary>
    /// The Cicada's slots: two engines' places side by side under the bag's stern (the medium bay; it needs the first), each engine drawn as it is and
    /// turning the propeller's one shaft by a chain of its own; a gas cell strapped along each flank of the bag; armour inside the deck's rails, round
    /// its pockets and over the cabin; and its steering (without a component, the bow propeller it has; tail fins come with a five-bladed one).
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // Bare on the two beams under the bag's stern, their cranks level with the propeller's shaft.
        var engine = new Vector3(-8.8f, 18.3f, -166);
        return
        [
            Components.EngineBay("engine", "Right engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel, Mount = engine, Point = Top.At(-9, -166), Box = Top.Beside(-1, -183),
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            Components.EngineBay("engine2", "Left engine", EngineTier.Medium) with
            {
                Mount = engine with { X = -engine.X }, Point = Top.At(9, -166), Box = Top.Beside(1, -183),
            },
            new SlotDefinition("gas")
            {
                Name = "Gas cells", Kind = Components.Gas, Width = 12, Height = 20, Point = Top.At(-36, 60), Box = Top.Beside(-1, 60),
                Adapt = Fitted((Components.SideCells, [new("madbeep_cicada_cells.mesh")], null)),
            },
            // Slung under the pole ahead of the engines.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-4.4f, 33.2f, -139), Top.At(-9, -140), Top.Beside(-1, -117)),
                ("Left tank", new Vector3(4.4f, 33.2f, -139), Top.At(9, -140), Top.Beside(1, -117))),
            Armoured("cicada", Top.At(0, 10), Top.Beside(1, 10), 150, 350),
            new SlotDefinition("steering")
            {
                Name = "Steering", Kind = Components.Steering, Width = 8, Height = 8, Point = Top.At(0, 195), Box = Top.Beside(-1, 195),
                Adapt = Fitted((Components.TailFins, [new("madbeep_cicada_fins.mesh")], null)),
                Fit = (d, _) => d.Flight is not { } flight ? d : d with
                {
                    Flight = flight with
                    {
                        Rotors = [.. flight.Rotors.Select(r => r.Drive == RotorDrive.Turn ? r with { Mesh = "madbeep_cicada_thruster_big.mesh", Blades = 5 } : r)],
                    },
                },
            },
        ];
    }

    /// <summary>
    /// The middle of the Cicada's bag, and the hubs of its propellers: the stern one that pushes it and the bow one that turns it.
    /// </summary>
    internal static readonly Vector3 Bag = new(0, 88, 0), Propeller = new(0, 21, -190), Thruster = new(0, 27, 195);

    /// <summary>
    /// The Cicada's runners: four short, stiff legs without wheels toward their ends (+-20, z 58 and -66), the runners' undersides 4.5 under its
    /// origin (the runners themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] Skids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -3, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(20, 58), Leg(-20, 58), Leg(20, -66), Leg(-20, -66)];
    }

    /// <summary>
    /// Where the Cicada's pockets lie along its deck: behind the cabin and at the stern (their middles' z; each 20 long, out to x 39).
    /// </summary>
    static readonly float[] PocketsAt = [38, -66];

    static DeckArea[] Pockets() =>
    [
        .. PocketsAt.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(23, z - 10), new Vector2(39, z + 10)),
            new DeckArea(new Vector2(-39, z - 10), new Vector2(-23, z + 10)),
        }),
    ];

    /// <summary>
    /// The Cicada's turret nodes: one in each pocket near its outer edge, facing out.
    /// </summary>
    static VehicleMount[] Mounts() =>
    [
        .. PocketsAt.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(34, 3, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-34, 3, z), -MathF.PI / 2),
        }),
    ];

    /// <summary>
    /// The Cicada's templates: a V8 diesel and the tail fins for the upgraded fit; two V10 diesels fully tuned, the side cells and the fins
    /// for the top one. Its gas lifts a fixed mass: what these weigh comes out of what its deck carries.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition cicada) =>
    [
        Template(cicada, Upgraded,
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(cicada, false), ("steering", Components.TailFins),
            ("armour", Components.ScrapPlates),
        ]),
        Template(cicada, Max,
        [
            .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Engine("engine2", Components.V10Diesel, FullTune(EngineTier.Medium)),
            .. Tanks(cicada, true), ("gas", Components.SideCells), ("steering", Components.TailFins), ("armour", Components.ArmourPlates),
        ]),
    ];
}
