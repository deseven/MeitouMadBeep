using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Cicada, an airship on the lines of the first rigid ones: a 5 by 16 m open platform (its physics box 50 by 6 by 160, its deck
    /// at y 3) hung 4 m under a 50 m gas bag of patched canvas over a scrap frame (a body box of its own, and the 25 m its pilot keeps
    /// clear all round), standing on two skids. Its belly is faired and its bow round under the pilot's cabin (three body
    /// boxes; three chairs: the pilot's, the co-pilot's and the navigator's, the last two for show); a 3 by 2.2 m ramp closes the stern; a fenced
    /// pocket with a turret node at each of the deck's four corners. Its gas lifts 6.5 t whatever its engine does: 4 t of it is the
    /// ship with its stock engine and tanks (a 3.5 t chassis, the V6 diesel and two medium tanks) and 160 kg more its fuel, so it takes a deck of people and four turrets, and climbs slower
    /// the more it carries (1 m/s with a ton and a half to spare). A propeller in a ring under the bag's stern pushes it, forward and back, and a smaller one across
    /// under its bow turns it: each runs only while it is needed, and it makes no way sideways. Slow (30 km/h with the stock engine),
    /// level and steady; broken it sinks to the ground, and only destroyed it falls (art/build_cicada.py makes the meshes). Its
    /// engines, gas cells, armour and steering are its slots' (<see cref="CicadaSlots"/>): every one of them comes out of what its
    /// deck carries.
    /// </summary>
    static VehicleDefinition Cicada(string id, string name) => new(id)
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
        // Its gas holds it up: the engine only pushes it along.
        FuelUse = 0.8f,
        // The bag's drag: its propeller's push on the V6 diesel meets it at 30 km/h.
        Drag = 5.89f,
        Parts = [new VehiclePart("madbeep_cicada_body.mesh")],
        Wheels = CicadaSkids(),
        Boxes =
        [
            // The cabin: full width behind, round at the bow (three boxes inside its curve).
            new BodyBox(new Vector3(0, 14, 57), new Vector3(46, 22, 10)),
            new BodyBox(new Vector3(0, 14, 67), new Vector3(38, 22, 10)),
            new BodyBox(new Vector3(0, 14, 76), new Vector3(24, 22, 8)),
            // The bag (the box inside its round), nothing to lie on.
            new BodyBox(CicadaBag, new Vector3(64, 64, 440)) { Carries = false },
        ],
        Ramp = new RampDefinition(new Vector3(0, 3, -80), 30, 22) { Lowered = 0.35f, Mesh = "madbeep_cicada_ramp.mesh" },
        Deck = new DeckDefinition(new Vector2(-23, -78), new Vector2(23, 78), 3) { Pockets = CicadaPockets() },
        Mounts = CicadaMounts(),
        // The pilot's chair in the cabin behind its wheel, the co-pilot's and the navigator's behind it either side of the door in
        // the cabin's back (art/build_cicada.py).
        Seats =
        [
            new SeatDefinition(new Vector3(0, 3, 66)) { Clip = Poses.Sit, Name = "Pilot", Driver = true, Side = -1, Exit = new Vector3(0, 3, 44) },
            new SeatDefinition(new Vector3(-13, 3, 55)) { Clip = Poses.SitTucked, Name = "Co-pilot", Side = -1, Exit = new Vector3(-8, 3, 44) },
            new SeatDefinition(new Vector3(13, 3, 55)) { Clip = Poses.Sit, Name = "Navigator", Side = 1, Exit = new Vector3(8, 3, 44) },
        ],
        // The cabin's lockers.
        Inventory = new InventoryDefinition(10, 8),
        // The lamp on the cabin's front under its windows, looking ahead and down (art/build_cicada.py).
        Lights = [new VehicleLight(new Vector3(0, 6, 81.6f), new Vector3(0, -0.35f, 1)) { Radius = 600, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            Gas = new GasLift(6500) { Spare = 1500, Radius = 250, PropellerRadius = 14, LeakSink = 35 },
            // The middle of the bag's underside.
            Hub = new Vector3(0, 43, 0),
            CruiseHeight = 250,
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
                new RotorDefinition("madbeep_cicada_propeller.mesh", CicadaPropeller, Vector3.UnitZ) { Rpm = 420, Blades = 3, Drive = RotorDrive.Thrust },
                new RotorDefinition("madbeep_cicada_thruster.mesh", CicadaThruster, Vector3.UnitX) { Rpm = 640, Blades = 3, Drive = RotorDrive.Turn },
            ],
        },
        // A light frame on skids, set down gently or at the pace its leaking gas lets it (3.5 m/s): that it stands.
        Crashes = new CrashDefinition { VerticalShare = 0.6f, BreakSpeed = 8, RiderFullG = 18 },
        // An air horn: one long low note.
        Horn = new HornDefinition { Pitch = 180, Interval = 1, Harmonics = 12, VolumeDb = 4, Reach = 3500 },
        // The engine pod's pipe ahead of the stern propeller, down and back (art/build_cicada.py).
        Exhausts = [new ExhaustPipe(new Vector3(5.5f, 26, -172), new Vector3(0.4f, -0.5f, -1)) { Scale = 1.5f }],
        // The bag's middle: the gas burns.
        WreckFire = CicadaBag,
        WreckFireSize = 60,
        Slots = CicadaSlots(),
    };

    /// <summary>
    /// The Cicada's slots: two engines' places in the pod under the bag's stern (the medium bay; it needs the first; a
    /// bigger engine shows its radiator and air box on the pod, two a second block either side as well); a gas cell lashed along
    /// each flank of the bag; armour on the platform and the cabin; and its steering (without a component, the bow propeller it
    /// has; tail fins come with a five-bladed one).
    /// </summary>
    static SlotDefinition[] CicadaSlots()
    {
        var pod = new Vector3(0, 21, -164);
        const string truck = "madbeep_cicada_engine_big.mesh", twin = "madbeep_cicada_engine_second.mesh";
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                Mount = pod, Point = OnTop("cicada", -9, -160), Box = Beside("cicada", -1, -172.5f),
                Adapt = Shown(pod, (Components.V8, truck), (Components.V10, truck), (Components.V8Diesel, truck), (Components.V10Diesel, truck)),
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            Components.EngineBay("engine2", "Second engine", EngineTier.Medium) with
            {
                Mount = pod, Point = OnTop("cicada", 9, -160), Box = Beside("cicada", 1, -172.5f), Draws = false,
                // The twin's mesh has the single one's parts in it.
                Fit = (d, _) => d with { Parts = [.. d.Parts.Where(p => p.Mesh != truck), new VehiclePart(twin)] },
            },
            new SlotDefinition("gas")
            {
                Name = "Gas cells", Kind = Components.Gas, Width = 12, Height = 20, Point = OnTop("cicada", -36, 60), Box = Beside("cicada", -1, 58.9f),
                Adapt = Fitted((Components.SideCells, [new("madbeep_cicada_cells.mesh")], null)),
            },
            // In the engine pod's frame ahead of the engines.
            .. Tanked(EngineTier.Medium, (new Vector3(-9, 21, -140), OnTop("cicada", -9, -140), Beside("cicada", -1, -100)),
                (new Vector3(9, 21, -140), OnTop("cicada", 9, -140), Beside("cicada", 1, -100))),
            Armoured("cicada", OnTop("cicada", 0, 10), Beside("cicada", -1, -13.9f), 150, 350),
            new SlotDefinition("steering")
            {
                Name = "Tail", Kind = Components.Steering, Width = 8, Height = 8, Point = OnTop("cicada", 0, 195), Box = Beside("cicada", 1, 182.5f),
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
    internal static readonly Vector3 CicadaBag = new(0, 88, 0), CicadaPropeller = new(0, 21, -190), CicadaThruster = new(0, 27, 195);

    /// <summary>
    /// The Cicada's skids: four short, stiff legs without wheels toward the skids' ends (+-20, z 58 and -66), the skids' undersides 4.5 under its
    /// origin (the skids themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] CicadaSkids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -3, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(20, 58), Leg(-20, 58), Leg(20, -66), Leg(-20, -66)];
    }

    /// <summary>
    /// Where the Cicada's pockets lie along its deck: behind the cabin and at the stern (their middles' z; each 20 long, out to x 39).
    /// </summary>
    static readonly float[] CicadaPocketsAt = [38, -66];

    static DeckArea[] CicadaPockets() =>
    [
        .. CicadaPocketsAt.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(23, z - 10), new Vector2(39, z + 10)),
            new DeckArea(new Vector2(-39, z - 10), new Vector2(-23, z + 10)),
        }),
    ];

    /// <summary>
    /// The Cicada's turret nodes: one in each pocket near its outer edge, facing out.
    /// </summary>
    static VehicleMount[] CicadaMounts() =>
    [
        .. CicadaPocketsAt.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(34, 3, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-34, 3, z), -MathF.PI / 2),
        }),
    ];

    /// <summary>
    /// The Cicada's templates: a V8 diesel and the tail fins for the upgraded fit; two V10 diesels fully tuned, the side cells and the fins
    /// for the top one. Its gas lifts a fixed mass: what these weigh comes out of what its deck carries.
    /// </summary>
    static VehicleTemplate[] CicadaTemplates(VehicleDefinition cicada) =>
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
