using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Firefly: a transport that hangs between two ringed rotors, 10.6 m long and 10 m wide: a riveted barrel of large plates between equal
    /// hoops, a beam across its back and level at each end of the beam a ring 3.9 m across (their middles <see cref="FireflyRing"/>, their
    /// undersides 2 m over the ground, so one walks under them), the engine under a hood on the beam's middle driving both rotors through it
    /// (art/build_firefly.py makes its meshes). Its physics box is the barrel's (24 by 18 by 60, its floor's top at y -8); the bow, the tail
    /// with its two fins, the hood and the rings are boxes of their own. The pilot sits alone in the bow behind a gallery of ribs, two riders
    /// side by side behind the front doorways, two behind the rear ones, all held in by the barrel; one climbs in through a doorway ahead of
    /// each leg, over the step there. It stands on four feet: legs without wheels. A 5 by 5 inventory without stacking and a lamp in the
    /// collar at its bow. A 1470 kg airframe of 1100 health that needs an engine and rotors (<see cref="FireflySlots"/>: its stock V12, Firefly
    /// rotor blades and two medium tanks make it 2290 kg, 2420 kg with full tanks, 660 kW, 132 km/h, taking off with 3760 kg at most: its five
    /// seats filled as it comes; both door guns with the cargo net, or heavy plating, are more than it lifts with its crew and need a twin
    /// turbo on the engine, and all of them together the intercooler and the supercharger as well). What it lifts is worked out for one rotor
    /// of <see cref="FireflyRotor"/> at <see cref="FireflyHub"/>, whatever is drawn.
    /// </summary>
    static VehicleDefinition Firefly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 1470,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 1100,
        // Between the rings and between the feet, so it stands level.
        CentreOfMass = new Vector3(0, -2, -4),
        Power = VehiclePower.Engine(0),
        // The rotor's own drag along its way, under its cabin's: what hovering leaves of the V12's power meets the larger, 132 km/h with
        // its crew.
        Resistance = 0.2407f,
        // The drag of a blunt cabin with open doorways: it leans about 8 degrees at its stock top speed.
        Drag = 0.3f,
        Parts = [new VehiclePart("madbeep_firefly_body.mesh")],
        Wheels = FireflySkids(),
        Boxes =
        [
            // The bow, the engine's hood, the tail and the fins at the ends of its bar.
            new BodyBox(new Vector3(0, -1.5f, 38), new Vector3(20, 17, 16)),
            new BodyBox(new Vector3(0, 15, -4), new Vector3(15, 13, 28)),
            new BodyBox(new Vector3(0, 4, -39), new Vector3(11, 11, 18)),
            new BodyBox(new Vector3(14, 14, -47), new Vector3(4, 27, 11)),
            new BodyBox(new Vector3(-14, 14, -47), new Vector3(4, 27, 11)),
            .. FireflyRingBoxes(1), .. FireflyRingBoxes(-1),
            // The feet's pads, solid from 0.6 over their undersides (their legs carry it till then): a hard landing strikes them, not
            // the barrel over them with the feet through the ground.
            new BodyBox(new Vector3(13.5f, -13.4f, 14), new Vector3(5, 2, 5)), new BodyBox(new Vector3(-13.5f, -13.4f, 14), new Vector3(5, 2, 5)),
            new BodyBox(new Vector3(13.5f, -13.4f, -22), new Vector3(5, 2, 5)), new BodyBox(new Vector3(-13.5f, -13.4f, -22), new Vector3(5, 2, 5)),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. The pilot's hands are on the
        // two levers, one a ring.
        Seats =
        [
            new SeatDefinition(new Vector3(0, -8, 33.5f)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(3.3f, -8, 4)) { Clip = Poses.Sit, Name = "Co-pilot", Side = 1 },
            new SeatDefinition(new Vector3(-3.3f, -8, 4)) { Clip = Poses.Sit, Name = "Bench right", Side = -1 },
            new SeatDefinition(new Vector3(-3.4f, -8, -27)) { Clip = Poses.Sit, Name = "Bench middle", Side = -1 },
            new SeatDefinition(new Vector3(3.4f, -8, -27)) { Clip = Poses.Sit, Name = "Bench left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp in the bow's collar, looking ahead and down (art/build_firefly.py).
        Lights = [new VehicleLight(new Vector3(0, -3.9f, 52), new Vector3(0, -0.35f, 1)) { Radius = 500, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            RotorRadius = FireflyRotor,
            Hub = FireflyHub,
            // Heavier than the Fly and a real airframe: slower to turn and to run its rotor up, and steady in the air (the Fly's 0).
            TurnRate = 0.9f,
            SpoolSeconds = 5,
            Gusts = 10,
            Steadiness = 0.5f,
            // On stiff feet, a firm touch: 1.2 m/s (the Fly's wheels and thin frame keep the framework's 0.6).
            TouchRate = 12,
            // On feet 60 cm tall: it stands in 40 cm of water, its floor dry.
            Wade = 4,
            // Both rotors are the rotor slot's component (FireflySlots): without one the rings are empty.
            // Five broad blades in a deep ring: a throb rather than a beat, heard far.
            Sound = new RotorSoundDefinition { Blades = 5, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Stiff feet and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // One pipe a bank, up and back out of the hood's tail (art/build_firefly.py).
        Exhausts = Pair(3.4f, 20.6f, -23.4f, new Vector3(0, 0.87f, -0.5f)),
        // Out of the engine's hood (art/build_firefly.py).
        WreckFire = new Vector3(0, 20, -4),
        WreckFireSize = 16,
        Slots = FireflySlots(),
    };

    internal static readonly Vector3 FireflyHub = new(0, 20, -4);

    internal const float FireflyRotor = 67;

    /// <summary>
    /// The middle of the rotor in the Firefly's ring on <paramref name="side"/> (1 the left, +x): its hub, in the plane its blades turn in.
    /// </summary>
    internal static Vector3 FireflyRing(int side) => new(side * 30.5f, 10.4f, -4);

    /// <summary>
    /// A Firefly's ring as four solid boxes round its opening (19.7 from its axis outside, 14.8 inside, y 4.6 to 16.6).
    /// </summary>
    static BodyBox[] FireflyRingBoxes(int side)
    {
        const float middle = 17.2f, thick = 5, length = 21, y = 10.6f, height = 12;
        var at = FireflyRing(side) with { Y = y };
        return
        [
            new BodyBox(at + new Vector3(0, 0, middle), new Vector3(length, height, thick)),
            new BodyBox(at - new Vector3(0, 0, middle), new Vector3(length, height, thick)),
            new BodyBox(at + new Vector3(middle, 0, 0), new Vector3(thick, height, length)),
            new BodyBox(at - new Vector3(middle, 0, 0), new Vector3(thick, height, length)),
        ];
    }

    /// <summary>
    /// The disc of the rotor in the ring on <paramref name="side"/> as a solid box (the square inside its circle, a hand thick): what its
    /// blades strike.
    /// </summary>
    static BodyBox FireflyDisc(int side) => new(FireflyRing(side), new Vector3(18, 1.2f, 18)) { Carries = false };

    /// <summary>
    /// The Firefly's feet: four short, stiff legs without wheels (+-13.5, z 14 and -22), their pads' undersides 15 under its origin (the
    /// feet themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] FireflySkids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -13.5f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(13.5f, 14), Leg(-13.5f, 14), Leg(13.5f, -22), Leg(-13.5f, -22)];
    }

    /// <summary>
    /// The Firefly's slots (art/build_firefly.py): its engine (the heavy bay under the hood on its back, out of sight whatever is in it: 660 kW,
    /// and some 1150 kW with every boost; more lifts more and climbs faster) and its rotors, both needed, the pair drawn turning against each
    /// other in the rings with their discs as solid boxes (the last of the boxes); armour of every tier; in each front doorway a pylon for a
    /// door gun, facing out (the ring hangs too low over the rear ones), its gunner on a seat in the doorway with the feet on a board outside:
    /// not held in, except by the guard that armor plates or heavy plating put round them; and the cargo bay: crates in the closed bay under
    /// the engine and a netted load on the roof ahead of the hood and behind it, in balance about the rotors. All heavy for what lifts them.
    /// </summary>
    static SlotDefinition[] FireflySlots()
    {
        static SlotDefinition Pylon(string id, string name, int side, string mesh, string gunner) => new(id)
        {
            Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = OnTop("firefly", side * 14, 24.2f), Box = Beside("firefly", side, 36.5f),
            Adapt = Fitted((Components.DoorGun, [new(mesh)],
            [
                Manning(new SeatDefinition(new Vector3(side * 7.2f, -7.4f, 20)) { Clip = Poses.Drive, Name = gunner, Side = side, Yaw = side * MathF.PI / 2, Secured = false },
                    new Vector3(side * 21, -0.8f, 20), side * MathF.PI / 2),
            ])),
        };

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12,
                Mount = new Vector3(0, 10, -4), Point = OnTop("firefly", 0, 5), Box = Beside("firefly", -1, 22.6f), Draws = false,
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = FireflyHub, Point = OnTop("firefly", 30.5f, -4), Box = Beside("firefly", 1, 22.6f), Draws = false,
                Fit = (d, blades) => d.Flight is not { } flight ? d : d with
                {
                    Boxes = [.. d.Boxes, FireflyDisc(1), FireflyDisc(-1)],
                    Flight = flight with
                    {
                        Rotors =
                        [
                            new RotorDefinition(RotorOf("firefly", blades), FireflyRing(1), Vector3.UnitY) { Rpm = 324, Blades = 5 },
                            new RotorDefinition(RotorOf("firefly", blades, "_right"), FireflyRing(-1), -Vector3.UnitY) { Rpm = 324, Blades = 5 },
                        ],
                    },
                },
            },
            Armoured("firefly", OnTop("firefly", 0, 41.5f), Beside("firefly", 1, 50.3f), 150, 350, 850) with
            {
                AdaptBeside = (kit, installed) => kit with { Parts = [.. kit.Parts ?? [], .. FireflyDoorway(kit, installed, "left"), .. FireflyDoorway(kit, installed, "right")] },
                Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id
                    ? d
                    : d with { Seats = [.. d.Seats.Select(s => s.Name is "Left gunner" or "Right gunner" ? s with { Secured = true } : s)] },
            },
            // The two drums along the barrel's sides, under the rings.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-11.8f, -8.2f, -4), OnTop("firefly", -11.8f, -8.5f), Beside("firefly", -1, -32.5f)),
                ("Left tank", new Vector3(11.8f, -8.2f, -4), OnTop("firefly", 11.8f, -8.5f), Beside("firefly", 1, -32.5f))),
            Pylon("left", "Left side", 1, "madbeep_firefly_turret_left.mesh", "Left gunner"),
            Pylon("right", "Right side", -1, "madbeep_firefly_turret_right.mesh", "Right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = OnTop("firefly", 0, -28), Box = Beside("firefly", -1, -50.3f),
                Adapt = Fitted((Components.LashedCargo, [new("madbeep_firefly_cargo.mesh"), new("madbeep_firefly_cargo_aft.mesh")], null)),
            },
        ];
    }

    /// <summary>
    /// What a set of armour has in the front doorway on <paramref name="side"/> (a pylon slot's id): its own door, or where a gunner sits there a
    /// guard round them, which scrap plates have none of.
    /// </summary>
    static VehiclePart[] FireflyDoorway(ComponentDefinition kit, IReadOnlyDictionary<string, ComponentDefinition> installed, string side)
    {
        string stage = kit.Id == Components.ScrapPlates.Id ? "scrap" : kit.Id == Components.ArmourPlates.Id ? "plates" : "heavy";
        return !installed.ContainsKey(side) ? [new($"madbeep_firefly_armour_{stage}_{side}.mesh")]
            : stage == "scrap" ? [] : [new($"madbeep_firefly_armour_guard_{side}.mesh")];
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
