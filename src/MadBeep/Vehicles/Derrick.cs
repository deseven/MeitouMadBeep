using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Derrick of the drillers, the plain helicopter: one tapering lattice mast, 12 m long, that lies on its side and flies (art/build_derrick.py
    /// makes its meshes). Its foot is the front: on a floor of grating between the two lower legs sit the two pilots (the driver on the right, -x)
    /// before the wide frame of the mouth; a step higher behind them the hold, floored and free, with a bench of three across its back. All five
    /// sit in the open: what flies at them hits them, and they are thrown out in a crash. The rotor of 6.7 m radius turns on the lid of the header
    /// tank over the bench (<see cref="DerrickHub"/>); behind it the engine stands in the open lattice on two bearers, then the cable drum, and at the
    /// thin end the crown with its sheaves and the small rotor in a square frame. Its physics box (24 by 18 by 60) is the front half with both decks
    /// and the engine; the thin half, the tank, the drum, the flank tanks and the rotor's sweep are boxes of their own, so one walks under the
    /// tail. It stands on the pipes under its two flank tanks: four legs without wheels at their ends. A 5 by 5 inventory without stacking and
    /// a lamp on its front rail. A 1470 kg airframe of 1250 health that needs an engine and a rotor (<see cref="DerrickSlots"/>).
    /// </summary>
    static VehicleDefinition Derrick(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 1470,
        // A crew of five with their gear.
        DesignLoad = 500,
        // Iron made to stand under a drill's pull.
        Health = 1250,
        // Under the rotor, between the skids' ends, so it stands level.
        CentreOfMass = new Vector3(0, -2, DerrickHub.Z),
        Power = VehiclePower.Engine(0),
        // The rotor's own drag along its way, under its frame's: what hovering leaves of the V12's power meets the larger.
        Resistance = 0.2407f,
        // Every bar and both decks stand in the wind: it leans about 8 degrees at its stock top speed.
        Drag = 0.33f,
        Parts =
        [
            new VehiclePart("madbeep_derrick_body.mesh"),
            new VehiclePart("madbeep_derrick_fan.mesh")
            {
                Offset = DerrickFan, Motion = new PartMotion(PartInput.Engine) { Pivot = DerrickFan, Axis = Vector3.UnitZ, Turn = MathF.Tau * 1.5f, Blades = 6 },
            },
        ],
        Wheels = DerrickSkids(),
        Boxes =
        [
            // The pilots' floor ahead of the physics box with its two foot plates, the rail over it.
            new BodyBox(new Vector3(0, -7.5f, 32), new Vector3(24, 5, 6)),
            // The mouth's frame with the upper legs' ends, and those legs as far as the engine's bay ends.
            new BodyBox(new Vector3(0, 11.5f, 11.5f), new Vector3(23, 5, 5)),
            new BodyBox(new Vector3(8, 12, -17), new Vector3(3, 5, 52)),
            new BodyBox(new Vector3(-8, 12, -17), new Vector3(3, 5, 52)),
            // The header tank on them, the rotor's bearing on its lid.
            new BodyBox(new Vector3(0, 16.5f, DerrickHub.Z), new Vector3(15, 6, 15)),
            new BodyBox(new Vector3(0, 20.5f, DerrickHub.Z), new Vector3(5, 3, 5)),
            // The mast behind the physics box, in three steps up to its thin end, the cable drum in its back, the tail rotor's frame.
            new BodyBox(new Vector3(0, 8, -40), new Vector3(14, 14, 20)),
            new BodyBox(new Vector3(0, 10, -61), new Vector3(11, 11, 22)),
            new BodyBox(new Vector3(0, 12, -80), new Vector3(8, 8, 16)),
            new BodyBox(new Vector3(0, 16.5f, -51), new Vector3(11, 7, 8)),
            new BodyBox(new Vector3(1.2f, 12.4f, -97.2f), new Vector3(3.4f, 18.2f, 18.2f)),
            // The flank tanks down to 0.8 over the skids' undersides (their legs carry it till then): a hard landing strikes them, not
            // the mast above them with the skids through the ground.
            new BodyBox(new Vector3(12.2f, -10.6f, -8.6f), new Vector3(7.2f, 9.2f, 44)),
            new BodyBox(new Vector3(-12.2f, -10.6f, -8.6f), new Vector3(7.2f, 9.2f, 44)),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. The hold's floor is 2.6 higher
        // than the pilots': the bench looks over their heads.
        Seats =
        [
            new SeatDefinition(new Vector3(-4.9f, -6, 20)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.9f, -6, 20)) { Clip = Poses.Sit, Name = "Co-pilot", Side = 1, Secured = false },
            new SeatDefinition(new Vector3(-5.3f, -3.4f, -5.5f)) { Clip = Poses.Sit, Name = "Bench right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(0, -3.4f, -5.5f)) { Clip = Poses.Sit, Name = "Bench middle", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(5.3f, -3.4f, -5.5f)) { Clip = Poses.Sit, Name = "Bench left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp on the front rail, looking ahead and down (art/build_derrick.py).
        Lights = [new VehicleLight(new Vector3(5.6f, -1.7f, 34.6f), new Vector3(0, -0.35f, 1)) { Radius = 500, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            RotorRadius = DerrickRotor,
            Hub = DerrickHub,
            // Heavier than the Fly and a real airframe: slower to turn and to run its rotor up, and steady in the air (the Fly's 0).
            TurnRate = 0.9f,
            SpoolSeconds = 5,
            Gusts = 10,
            Steadiness = 0.5f,
            // On skids, a firm touch: 1.2 m/s (the Fly's wheels and thin frame keep the framework's 0.6).
            TouchRate = 12,
            // Its lower floor lies a metre over the ground: it stands in 40 cm of water, dry.
            Wade = 4,
            // The lifting rotor is a component (DerrickSlots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_derrick_tailrotor.mesh", new Vector3(2.3f, 12.4f, -97.2f), Vector3.UnitX) { Rpm = 1650, Blades = 4 }],
            // Four broad blades: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 4, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Skids and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // On the engine in its bay (art/build_derrick.py).
        WreckFire = new Vector3(0, 4, -27),
        WreckFireSize = 16,
        Slots = DerrickSlots(),
    };

    internal static readonly Vector3 DerrickHub = new(0, 22.6f, -10.5f);

    /// <summary>
    /// The hub of the fan before the Derrick's radiator, which turns with the engine.
    /// </summary>
    static readonly Vector3 DerrickFan = new(0, 10.2f, -41.4f);

    internal const float DerrickRotor = 67;

    /// <summary>
    /// Where an engine stands on the Derrick's two bearers.
    /// </summary>
    static readonly Vector3 DerrickEngine = new(0, 1.2f, -26.5f);

    /// <summary>
    /// The way the Derrick's engines blow: aft, out of a row of stubs along their sides, or up and in between the mast's upper legs.
    /// </summary>
    static readonly Vector3 DerrickAft = new(0, 0.3f, -1), DerrickOut = new(0.7f, 0.1f, -0.7f), DerrickIn = new(-0.7f, 0.8f, -0.2f);

    /// <summary>
    /// Where each engine's own pipes end (its own space, art/enginekit.py's outlets), since all of it shows in the open lattice: the big petrol engines
    /// smoke at two of each side's stubs, the big diesels where their manifolds turn up, the two longest right under the mast's upper legs.
    /// </summary>
    static readonly Dictionary<string, ExhaustPipe[]> DerrickPipes = new()
    {
        [Components.RattlerSingle.Id] = [new(new(0.7f, 0.75f, -2.6f), DerrickAft)],
        [Components.TwoStrokeTwin.Id] = Pair(1.92f, 0.75f, -2.6f, DerrickAft),
        [Components.FlatTwin.Id] = Pair(2.6f, 0.45f, -2.6f, DerrickAft),
        [Components.ThumperSingle.Id] = [new(new(2, 6.55f, 3.2f), Vector3.UnitY)],
        [Components.InlineFour.Id] = [new(new(-1.5f, 0.5f, -2.95f), DerrickAft)],
        [Components.FlatFour.Id] = Pair(3.7f, 0.75f, -0.9f, DerrickAft),
        [Components.Six.Id] = Pair(3.7f, 0.75f, -0.9f, DerrickAft),
        [Components.V6.Id] = Pair(3.4f, 1.93f, -2.53f, DerrickAft),
        [Components.V8.Id] = Pair(3.4f, 1.93f, -3.05f, DerrickAft),
        [Components.V10.Id] = Pair(3.4f, 1.93f, -3.58f, DerrickAft),
        [Components.V6Diesel.Id] = Pair(4.02f, 2.87f, -2.9f, DerrickAft),
        [Components.V8Diesel.Id] = Pair(4.02f, 2.87f, -3.55f, DerrickAft),
        [Components.V10Diesel.Id] = Pair(4.02f, 2.87f, -4.2f, DerrickAft),
        [Components.V12.Id] = [.. Pair(3.63f, 5.08f, -2.9f, DerrickOut, 0.7f), .. Pair(3.63f, 5.08f, 1.8f, DerrickOut, 0.7f)],
        [Components.V16.Id] = [.. Pair(3.63f, 5.08f, -4.4f, DerrickOut, 0.7f), .. Pair(3.63f, 5.08f, 3.35f, DerrickOut, 0.7f)],
        [Components.V20.Id] = [.. Pair(3.63f, 5.08f, -5.95f, DerrickOut, 0.7f), .. Pair(3.63f, 5.08f, 4.9f, DerrickOut, 0.7f)],
        [Components.V12Diesel.Id] = Pair(4.5f, 8.8f, -7.1f, Vector3.UnitY),
        [Components.V16Diesel.Id] = Pair(5.04f, 9.86f, -9.84f, DerrickIn),
        [Components.V20Diesel.Id] = Pair(5.49f, 10.74f, -12.83f, DerrickIn),
    };

    static VehicleDefinition DerrickSmoking(VehicleDefinition derrick, ComponentDefinition engine) =>
        DerrickPipes.TryGetValue(engine.Id, out var pipes)
            ? derrick with { Exhausts = [.. pipes.Select(p => p with { Position = DerrickEngine + p.Position })] }
            : derrick;

    /// <summary>
    /// The Derrick's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox DerrickSweep(float radius) =>
        new(DerrickHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Derrick's skids: four short, stiff legs without wheels at the ends of the pipes under the flank tanks (+-12.2, z 10 and -31), the pipes'
    /// undersides 16 under its origin (they are in the body's mesh).
    /// </summary>
    static WheelDefinition[] DerrickSkids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -14.5f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(12.2f, 10), Leg(-12.2f, 10), Leg(12.2f, -31), Leg(-12.2f, -31)];
    }

    /// <summary>
    /// The Derrick's slots (art/build_derrick.py, what is fitted: art/derrick_fits.py): its engine (the heavy bay in the open lattice, on two bearers
    /// round the shaft of rotor and tail, long and high enough for the V20 diesel; more power lifts more and climbs faster) and its rotor, both
    /// needed, the rotor drawn turning on its hub with its sweep as a solid box (the last of the boxes); armour of two stages, of which the
    /// second shuts the pilots and the bench in; on each side of the hold a pylon for a door gun; and the cargo bay between the bench and the pilots.
    /// </summary>
    static SlotDefinition[] DerrickSlots()
    {
        // The gun on a boom beside the hold, its gunner on a floor of grating over the flank tank, 1.2 m behind it: both clear of the mast's legs, and
        // the longest barrel reaches neither the pilots nor, pointed as high as it goes, the blades (half a metre over its muzzle).
        static SlotDefinition Pylon(string id, string name, int side, string gunner) => new(id)
        {
            Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = OnTop("derrick", side * 10.5f, 7), Box = Beside("derrick", side, 13),
            Adapt = Fitted((Components.DerrickDoorGun, [new(side > 0 ? "madbeep_derrick_turret_left.mesh" : "madbeep_derrick_turret_right.mesh")],
            [
                Manning(new SeatDefinition(new Vector3(side * 12.6f, -3.4f, 5.6f)) { Name = gunner, Yaw = side * MathF.PI / 2, Side = side, Secured = false },
                    new Vector3(side * 24.6f, 4.2f, 5.6f), side * MathF.PI / 2),
            ])),
        };

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12,
                Mount = DerrickEngine, Point = OnTop("derrick", DerrickEngine.X, DerrickEngine.Z), Box = Beside("derrick", 1, -42.5f),
                Fit = (d, engine) => Voiced(DerrickSmoking(d, engine), 3, 2500),
            },
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = DerrickHub, Point = OnTop("derrick", DerrickHub.X, DerrickHub.Z), Box = Beside("derrick", -1, -42.5f), Draws = false,
                Fit = (d, blades) => d.Flight is not { } flight ? d : d with
                {
                    Boxes = [.. d.Boxes, DerrickSweep(flight.RotorRadius)],
                    Flight = flight with { Rotors = [new RotorDefinition(RotorOf("derrick", blades), DerrickHub, Vector3.UnitY) { Rpm = 324, Blades = 4 }, .. flight.Rotors] },
                },
            },
            Armoured("derrick", OnTop("derrick", 0, 24), Beside("derrick", 1, 40.7f), 150, 350) with
            {
                // The scraps hang on its rails and keep nobody in; the plates close the pilots' place and the hold, the gunners stay outside.
                Fit = (d, kit) => kit.Id == Components.ArmourPlates.Id ? d with { Seats = [.. d.Seats.Select(s => s.LoadsWeapons ? s : s with { Secured = true })] } : d,
            },
            // Along both flanks, on the skids.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-12.2f, -10.2f, -8.6f), OnTop("derrick", -12.2f, -8.6f), Beside("derrick", -1, -14.8f)),
                ("Left tank", new Vector3(12.2f, -10.2f, -8.6f), OnTop("derrick", 12.2f, -8.6f), Beside("derrick", 1, -14.8f))),
            Pylon("left", "Left side", 1, "Left gunner"),
            Pylon("right", "Right side", -1, "Right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = OnTop("derrick", 0, 9.8f), Box = Beside("derrick", -1, 40.7f),
                Adapt = Fitted((Components.DerrickCargoNet, [new("madbeep_derrick_cargo.mesh")], null)),
            },
        ];
    }

    /// <summary>
    /// The Derrick's templates: its V12 with a twin turbo for the upgraded fit; fully tuned on the long blades behind armor plates for the top one;
    /// the cargo net on the V12 with a cooled twin turbo; and a gunship: a harpoon mkII on each side for their range (its generator powers both),
    /// behind armor plates, on the V12 with a cooled twin turbo and the long blades for the lift.
    /// </summary>
    static VehicleTemplate[] DerrickTemplates(VehicleDefinition derrick) =>
    [
        Template(derrick, Upgraded, DerrickUpgraded(derrick)),
        Template(derrick, Max,
        [
            .. Engine("engine", Components.V12, FullTune(EngineTier.Heavy)), ("rotor", Components.BroadLongBlades), .. Tanks(derrick, true),
            ("armour", Components.ArmourPlates),
        ]),
        Template(derrick, "cargo", [.. DerrickUpgraded(derrick), .. DerrickLifter, ("bay", Components.DerrickCargoNet)]),
        Template(derrick, "attack",
        [
            .. DerrickUpgraded(derrick), .. DerrickLifter, ("rotor", Components.BroadLongBlades), ("armour", Components.ArmourPlates),
            ("left", Components.DerrickDoorGun), .. Armed("left", Components.HarpoonTurretMk2), ("right", Components.DerrickDoorGun), .. Armed("right", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> DerrickUpgraded(VehicleDefinition derrick) =>
    [
        .. Engine("engine", Components.V12, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection), .. Tanks(derrick, false),
        ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// The V12 with a cooled twin turbo: what lifts a load.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> DerrickLifter =>
        Engine("engine", Components.V12, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection);
}
