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
    /// wheels at the skids' ends. A 5 by 5 inventory without stacking and a lamp under its nose. A 1178 kg airframe of 1100 health
    /// that needs an engine and a rotor (<see cref="FireflySlots"/>: its stock V12, Firefly rotor blades and two medium tanks make it 2050 kg, 2450 kg with full tanks (the
    /// weight of its fuel beyond the 200 l it first carried came out of the airframe, which keeps its lifts),
    /// 660 kW, 130 km/h, taking off with 3760 kg at most: its five seats filled as it comes; both door guns with its cargo, or heavy
    /// plating, are more than it lifts with its crew: the first needs a twin turbo on the engine, the second the intercooler and the
    /// supercharger as well).
    /// </summary>
    static VehicleDefinition Firefly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 1178,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 1100,
        // Under the mast, between the skids' ends, so it stands level.
        CentreOfMass = new Vector3(0, -2, -4),
        Power = VehiclePower.Engine(0),
        // The rotor's own drag along its way, under its cabin's: what hovering leaves of the V12's power meets the larger, 130 km/h with
        // its crew.
        Resistance = 0.2407f,
        // A blunt open cabin's drag: it leans about 8 degrees at its stock top speed.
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
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, -8, 12.5f)) { Clip = Poses.Sit, Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(6, -8, 12.5f)) { Clip = Poses.Sit, Name = "Co-pilot", Side = 1 },
            new SeatDefinition(new Vector3(-7, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench right", Side = -1 },
            new SeatDefinition(new Vector3(0, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench middle", Side = -1 },
            new SeatDefinition(new Vector3(7, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp under the nose, looking ahead and down (art/build_firefly.py).
        Lights = [new VehicleLight(new Vector3(0, -10.6f, 25.6f), new Vector3(0, -0.35f, 1)) { Radius = 500, Draw = 2 * LampDraw }],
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
            // The lifting rotor is a component (FireflySlots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_firefly_tailrotor.mesh", new Vector3(2.8f, 22, -99.5f), Vector3.UnitX) { Rpm = 1650, Blades = 2 }],
            // Two broad blades: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 2, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Skids and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // One pipe a bank, their ends behind the engine, back, out and up a little (art/build_firefly.py).
        Exhausts = Pair(4.6f, 11.4f, -33, new Vector3(0.25f, 0.35f, -1)),
        // On the engine's air box (art/build_firefly.py).
        WreckFire = new Vector3(0, 13.5f, -18),
        WreckFireSize = 16,
        Slots = FireflySlots(),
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
    /// The Firefly's slots (art/build_firefly.py): its engine (the heavy bay: as much power as the troop carriers it copies had,
    /// 660 kW, and some 1150 kW with every boost; more lifts more and climbs faster) and its rotor, both needed, the rotor drawn turning on its hub with its
    /// sweep as a solid box (the last of the boxes); armour of every tier; at each of the cabin's open sides a pylon for a door gun outside it (on
    /// a deck level with the cabin's floor), facing out, its gunner on a stool at the cabin's edge (not held in); and the cargo bay,
    /// the cabin's middle. All heavy for what lifts them.
    /// </summary>
    static SlotDefinition[] FireflySlots()
    {
        static SlotDefinition Pylon(string id, string name, int side, string mesh, string gunner) => new(id)
        {
            Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = OnTop("firefly", side * 12, 3), Box = Beside("firefly", side, side > 0 ? -6.3f : -17),
            Adapt = Fitted((Components.DoorGun, [new(mesh)],
            [
                Manning(new SeatDefinition(new Vector3(side * 9, -8, 1.5f)) { Name = gunner, Side = side, Secured = false },
                    new Vector3(side * 19, -8, 3), side * MathF.PI / 2),
            ])),
        };

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12,
                Mount = new Vector3(0, 10, -18), Point = OnTop("firefly", 0, -26), Box = Beside("firefly", -1, -43.9f), Draws = false,
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = FireflyHub, Point = OnTop("firefly", FireflyHub.X, FireflyHub.Z - 6), Box = Beside("firefly", 1, -33.1f), Draws = false,
                Fit = (d, blades) => d.Flight is not { } flight || blades.Mesh is not { } mesh ? d : d with
                {
                    Boxes = [.. d.Boxes, FireflySweep(flight.RotorRadius)],
                    Flight = flight with { Rotors = [new RotorDefinition(mesh, FireflyHub, Vector3.UnitY) { Rpm = 324, Blades = 2 }, .. flight.Rotors] },
                },
            },
            Armoured("firefly", OnTop("firefly", 0, 24), Beside("firefly", 1, 47.5f), 150, 350, 850),
            // Under the cabin's floor, beneath the front seats.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-7, -11, 14), OnTop("firefly", -7, 14), Beside("firefly", -1, 39.4f)),
                ("Left tank", new Vector3(7, -11, 14), OnTop("firefly", 7, 14), Beside("firefly", 1, 20.6f))),
            Pylon("left", "Left side", 1, "madbeep_firefly_turret_left.mesh", "Left gunner"),
            Pylon("right", "Right side", -1, "madbeep_firefly_turret_right.mesh", "Right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = OnTop("firefly", 0, 6), Box = Beside("firefly", -1, 9.9f),
                Adapt = Fitted((Components.LashedCargo, [new("madbeep_firefly_cargo.mesh")], null)),
            },
        ];
    }

    /// <summary>
    /// The Firefly's templates: its V12 with a twin turbo for the upgraded fit; fully tuned on the long blades under heavy plating for the
    /// top one; the cargo net on the V12 with a cooled twin turbo; and a gunship: a harpoon mkII in each door for their range (its
    /// generator powers both), under armor plates, on the V12 with a cooled twin turbo and the long blades for the lift.
    /// </summary>
    static VehicleTemplate[] FireflyTemplates(VehicleDefinition firefly) =>
    [
        Template(firefly, Upgraded, FireflyUpgraded(firefly)),
        Template(firefly, Max,
        [
            .. Engine("engine", Components.V12, FullTune(EngineTier.Heavy)), ("rotor", Components.BroadLongBlades), .. Tanks(firefly, true),
            ("armour", Components.HeavyPlating),
        ]),
        Template(firefly, "cargo", [.. FireflyUpgraded(firefly), .. FireflyLifter, ("bay", Components.LashedCargo)]),
        Template(firefly, "attack",
        [
            .. FireflyUpgraded(firefly), .. FireflyLifter, ("rotor", Components.BroadLongBlades), ("armour", Components.ArmourPlates),
            ("left", Components.DoorGun), .. Armed("left", Components.HarpoonTurretMk2), ("right", Components.DoorGun), .. Armed("right", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> FireflyUpgraded(VehicleDefinition firefly) =>
    [
        .. Engine("engine", Components.V12, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection), .. Tanks(firefly, false),
        ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// The V12 with a cooled twin turbo: what lifts a load.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> FireflyLifter =>
        Engine("engine", Components.V12, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection);
}
