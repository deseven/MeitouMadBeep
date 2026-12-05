using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Firefly: a utility helicopter cobbled from scrap on the lines of the single-rotor troop carrier of the 1960s, 13 m from its
    /// nose to its fin under a two-bladed rotor of 6.7 m radius whose hub stands at (0, 20, -4), a small rotor at the top of its fin
    /// (art/build_firefly.py makes its meshes). Its physics box is the cabin's (24 by 18 by 60, its floor's top at y -8); the tail boom,
    /// the fin and the rotor's sweep are boxes of their own, so one walks under the boom. Two seats in front (the pilot's on the right,
    /// -x) and a bench of three across the cabin's back, all held in; no glass and no doors. It stands on two skids: four legs without
    /// wheels at the skids' ends. A 5 by 5 inventory without stacking, a lamp under its nose, and three attachment points
    /// (<see cref="FireflyPoints"/>). An 1850 kg airframe of 1100 health; its engine, rotor and frame are picked
    /// (<see cref="VehicleParts.Firefly"/>: the scrap V12 makes it 2450 kg, 660 kW, 140 km/h, lifting 3760 kg at most: with every
    /// attachment and three aboard it barely leaves the ground).
    /// </summary>
    static VehicleDefinition Firefly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 1850,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 1100,
        // Under the mast, between the skids' ends, so it stands level.
        CentreOfMass = new Vector3(0, -2, -4),
        Power = VehiclePower.Engine(660000),
        TopSpeed = 140 / 0.36f,
        // A blunt open cabin's drag: it leans about 9 degrees at its stock top speed.
        Drag = 0.3f,
        Parts = [new VehiclePart("madbeep_firefly_body.mesh")],
        Wheels = FireflySkids(),
        Boxes =
        [
            // The tail boom and the fin.
            new BodyBox(new Vector3(0, 5, -62), new Vector3(5, 6, 62)),
            new BodyBox(new Vector3(0, 15, -94), new Vector3(1.5f, 20, 12)),
            // The skids, solid from 0.6 over their undersides (their legs carry it till then): a hard landing strikes them, not
            // the cabin 6 above them with the skids through the ground.
            new BodyBox(new Vector3(13.5f, -13.4f, -4), new Vector3(1.5f, 2, 42)),
            new BodyBox(new Vector3(-13.5f, -13.4f, -4), new Vector3(1.5f, 2, 42)),
            // Last: the long blades' option replaces it (VehicleParts.Blades).
            FireflySweep(FireflyRotor),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, -8, 12.5f)) { Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(6, -8, 12.5f)) { Name = "Co-pilot", Side = 1 },
            new SeatDefinition(new Vector3(-7, -8, -9.5f)) { Name = "Bench right", Side = -1 },
            new SeatDefinition(new Vector3(0, -8, -9.5f)) { Name = "Bench middle", Side = -1 },
            new SeatDefinition(new Vector3(7, -8, -9.5f)) { Name = "Bench left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp under the nose, looking ahead and down (art/build_firefly.py).
        Lights = [new VehicleLight(new Vector3(0, -10.6f, 25.6f), new Vector3(0, -0.35f, 1)) { Radius = 500 }],
        Flight = new FlightDefinition
        {
            RotorRadius = FireflyRotor,
            Hub = FireflyHub,
            // Heavier than the Fly and a real airframe: slower to turn and to run its rotor up, and steady in the air (the Fly's 0).
            TurnRate = 0.9f,
            SpoolSeconds = 5,
            Gusts = 10,
            Steadiness = 0.5f,
            // On skids, a firm touch: 1.2 m/s (the Fly's wheels and thin frame keep the framework's 0.6).
            TouchRate = 12,
            // On skids 60 cm tall: it stands in 40 cm of water, its floor dry.
            Wade = 4,
            Rotors =
            [
                new RotorDefinition("madbeep_firefly_rotor.mesh", FireflyHub, Vector3.UnitY) { Rpm = 324, Blades = 2 },
                new RotorDefinition("madbeep_firefly_tailrotor.mesh", new Vector3(2.8f, 22, -99.5f), Vector3.UnitX) { Rpm = 1650, Blades = 2 },
            ],
            // Two broad blades: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 2, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Skids and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        EngineSound = new EngineSoundDefinition(600, 2800) { Kind = EngineKind.V12, VolumeDb = 3, Reach = 2500 },
        Horn = null,
        // One pipe a bank, their ends behind the engine, back, out and up a little (art/build_firefly.py).
        Exhausts = Pair(4.6f, 11.4f, -33, new Vector3(0.25f, 0.35f, -1)),
        // On the engine's air box (art/build_firefly.py).
        WreckFire = new Vector3(0, 13.5f, -18),
        WreckFireSize = 16,
        Points = FireflyPoints(),
        Options = VehicleParts.Firefly(),
    };

    internal static readonly Vector3 FireflyHub = new(0, 20, -4);

    internal const float FireflyRotor = 67;

    /// <summary>
    /// The Firefly's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox FireflySweep(float radius) =>
        new(FireflyHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Firefly's skids: four short, stiff legs without wheels at the skids' ends (+-13.5, z 14 and -22), the skids' undersides 15
    /// under its origin (the skids themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] FireflySkids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -13.5f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(13.5f, 14), Leg(-13.5f, 14), Leg(13.5f, -22), Leg(-13.5f, -22)];
    }

    /// <summary>
    /// What the Firefly takes, each point one or none (art/build_firefly.py): at each of the cabin's open sides a crossbow turret on a
    /// pylon outside it (on a deck level with the cabin's floor), facing out, its gunner on a stool at the cabin's edge (not held in); in the cargo bay, the cabin's middle,
    /// lashed cargo (a 15 by 15 inventory, stacking, in place of its own). All heavy for what lifts them: 200 kg a gun with its pylon,
    /// plate and ammunition, 450 kg the bay's racks.
    /// </summary>
    static AttachmentPoint[] FireflyPoints()
    {
        static AttachmentDefinition[] Gun(int side, string mesh) =>
        [
            new AttachmentDefinition("turret")
            {
                Name = "Turret",
                Mass = 200,
                Parts = [new VehiclePart(mesh)],
                Seats =
                [
                    new SeatDefinition(new Vector3(side * 9, -8, 1.5f))
                    {
                        Name = side > 0 ? "Left gunner" : "Right gunner", Side = side, Secured = false,
                        Turret = new TurretSeat(CrossbowTurret, new Vector3(side * 19, -8, 3), side * MathF.PI / 2),
                    },
                ],
            },
        ];

        return
        [
            new AttachmentPoint("left") { Name = "Left side", Attachments = Gun(1, "madbeep_firefly_turret_left.mesh") },
            new AttachmentPoint("right") { Name = "Right side", Attachments = Gun(-1, "madbeep_firefly_turret_right.mesh") },
            new AttachmentPoint("bay")
            {
                Name = "Cargo bay",
                Attachments =
                [
                    new AttachmentDefinition("cargo")
                    {
                        Name = "Cargo",
                        Mass = 450,
                        Parts = [new VehiclePart("madbeep_firefly_cargo.mesh")],
                        Inventory = new InventoryDefinition(15, 15),
                    },
                ],
            },
        ];
    }
}

static partial class VehicleParts
{
    /// <summary>
    /// The Firefly's: a scrap V12, the V12 with a blower or with two (as much power as the troop carriers it copies had, 660 to
    /// 1000 kW; more lifts more and climbs faster, and each has its top speed); its scrap blades or long ones (a larger disc lifts
    /// more with the same power; heavier, a little slower, a wider sweep); its bare skin or armour plates (heavier, takes more before
    /// it breaks).
    /// </summary>
    public static OptionSlot[] Firefly() =>
    [
        Slot("engine", "Engine",
            Engine("v12", "Scrap V12", 660, 140, 600, 600, 2800, EngineKind.V12),
            Engine("blown", "Blown V12", 820, 160, 680, 600, 3000, EngineKind.V12, turbo: true, louder: 2),
            Engine("twin", "Twin-blown V12", 1000, 180, 760, 650, 3200, EngineKind.V12, turbo: true, louder: 3)),
        Slot("rotor", "Rotor",
            new VehicleOption("stock") { Name = "Scrap blades" },
            Blades("long", "Long blades", 73, "madbeep_firefly_rotor_long.mesh", kg: 60, speed: 0.96f, MadBeepMod.FireflySweep)),
        Slot("frame", "Frame",
            new VehicleOption("stock") { Name = "Bare skin" },
            new VehicleOption("armour")
            {
                Name = "Armour plates",
                Apply = d => d with
                {
                    Mass = d.Mass + 320,
                    Health = d.Health * 1.5f,
                    Crashes = d.Crashes with { BreakSpeed = d.Crashes.BreakSpeed + 2 },
                    Parts = [.. d.Parts, new VehiclePart("madbeep_firefly_armour.mesh")],
                },
            }),
    ];
}
