using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Skull: a utility helicopter made of the head of an ancient satellite, 13 m from the lamp in its mouth to the end of its tail
    /// under a three-bladed rotor of 6.7 m radius whose hub stands at (0, 20, -4), a small rotor in what is left of the ring at the end of
    /// its spine (art/build_skull.py makes its meshes). Its physics box is the bulb's (24 by 18 by 60, its floor's top at y -8); the spine,
    /// the ring, the wing stubs, the feet and the rotor's sweep are boxes of their own, so one walks under the spine. The pilot's seat in
    /// the middle of the head and the co-pilot's behind it on the left (+x) are shut in by the sockets' bars; the bench of three across
    /// the cabin's back is out in the open until armour shuts the cabin's sides. It stands on four stumps, legs without wheels. A 5 by 5
    /// inventory without stacking and a lamp in its mouth. A light airframe (1300 kg, 900 health) that needs an engine and a rotor
    /// (<see cref="SkullSlots"/>): the stock V12, blades and two medium tanks make it 2250 kg with full tanks, 660 kW, 138 km/h. It takes
    /// off with 3760 kg at most: a full cabin under armor plates, the cargo net, or both door guns with their crew. Guns, net and plates
    /// together need a twin turbo, under heavy plating an intercooler as well.
    /// </summary>
    static VehicleDefinition Skull(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 1300,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 900,
        // Under the mast, between the feet, so it stands level.
        CentreOfMass = new Vector3(0, -2, -4),
        Power = VehiclePower.Engine(0),
        // The rotor's own drag along its way, under its cabin's: what hovering leaves of the V12's power meets the larger, 138 km/h with
        // its crew.
        Resistance = 0.2407f,
        // A round but open cabin's drag: it leans about 9 degrees at its stock top speed.
        Drag = 0.3f,
        Parts = [new VehiclePart("madbeep_skull_body.mesh")],
        Wheels = SkullLegs(),
        Boxes =
        [
            // The spine, rising in two steps, and the ring at its end, its lower corners cut off: it hangs 17 over the ground, so the
            // nose may rise 14 degrees in a landing before the tail strikes.
            new BodyBox(new Vector3(0, 4.3f, -39.5f), new Vector3(11, 10.5f, 20)),
            new BodyBox(new Vector3(0, 9.4f, -61), new Vector3(7.5f, 9.5f, 23)),
            new BodyBox(new Vector3(0.4f, 12.6f, -84), new Vector3(4.4f, 12, 20)),
            new BodyBox(new Vector3(0.4f, 8, -84), new Vector3(4.4f, 12, 9)),
            // The feet, solid from 0.6 over their undersides (the legs carry it till then): a hard landing strikes them, not
            // the bulb 5 above them with the feet through the ground.
            .. SkullFeet().Select(f => new BodyBox(new Vector3(f.X, -13.4f, f.Z), new Vector3(5, 2, 5))),
            // The wing stubs under the open sides.
            new BodyBox(new Vector3(17.5f, -9.9f, 2), new Vector3(12, 3.1f, 15)),
            new BodyBox(new Vector3(-17.5f, -9.9f, 2), new Vector3(12, 3.1f, 15)),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, -8, 16.5f)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(4.9f, -8, 10.6f)) { Clip = Poses.Sit, Name = "Co-pilot", Side = 1 },
            // Between two open sides, until armour shuts them (SkullSlots).
            new SeatDefinition(new Vector3(-6.6f, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(0, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench middle", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(6.6f, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp behind the mouth's bars, looking ahead and down (art/build_skull.py).
        Lights = [new VehicleLight(new Vector3(0, -3, 34.6f), new Vector3(0, -0.35f, 1)) { Radius = 500, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            RotorRadius = SkullRotor,
            Hub = SkullHub,
            // Heavier than the Fly and a real airframe: slower to turn and to run its rotor up, and steady in the air (the Fly's 0).
            TurnRate = 0.9f,
            SpoolSeconds = 5,
            Gusts = 10,
            Steadiness = 0.5f,
            // On stumps, a firm touch: 1.2 m/s (the Fly's wheels and thin frame keep the framework's 0.6).
            TouchRate = 12,
            // On stumps 60 cm tall: it stands in 40 cm of water, its floor dry.
            Wade = 4,
            // The lifting rotor is a component (SkullSlots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_skull_tailrotor.mesh", new Vector3(1.7f, 12.6f, -84), Vector3.UnitX) { Rpm = 1500, Blades = 4 }],
            // Three broad blades turning slowly: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = SkullRpm, VolumeDb = 3, Reach = 3500 },
        },
        // Stumps and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // One pipe a bank, led into the lobe beside it: the lobes' mouths, out, up and back (art/build_skull.py).
        Exhausts = Pair(14.7f, 13.6f, -20.4f, new Vector3(0.56f, 0.5f, -0.66f)),
        // On the hatch over the engine (art/build_skull.py).
        WreckFire = new Vector3(0, 9.5f, -20),
        WreckFireSize = 16,
        Slots = SkullSlots(),
    };

    internal static readonly Vector3 SkullHub = new(0, 20, -4);

    internal const float SkullRotor = 67;

    const float SkullRpm = 170;

    /// <summary>
    /// The Skull's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox SkullSweep(float radius) =>
        new(SkullHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The middles of the Skull's feet, 15 under its origin at their undersides (y is the legs' mounts').
    /// </summary>
    static Vector3[] SkullFeet() => [new(13.5f, -13.5f, 14), new(-13.5f, -13.5f, 14), new(13.5f, -13.5f, -22), new(-13.5f, -13.5f, -22)];

    /// <summary>
    /// The Skull's stumps: four short, stiff legs without wheels (the stumps themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] SkullLegs() => [.. SkullFeet().Select(f => new WheelDefinition(f, 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f })];

    /// <summary>
    /// The Skull's slots: its engine (the heavy bay: 660 kW from its V12, some 1120 kW with every boost; more lifts more and climbs
    /// faster) and its rotor, both needed, the rotor drawn turning on its hub with its sweep as a solid box (the last of the boxes); armour
    /// of every tier, with what hangs or shuts in the open sides (<see cref="SkullShut"/>); at each open side a pylon for a door gun
    /// on the wing stub before it, facing out, its gunner on a stool at the cabin's edge (not held in); and the cargo bay, the cabin's
    /// middle. All heavy for what lifts them.
    /// </summary>
    static SlotDefinition[] SkullSlots()
    {
        static SlotDefinition Pylon(string id, string name, int side, string mesh, string gunner) => new(id)
        {
            Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = OnTop("skull", side * 12, 3), Box = Beside("skull", side, side > 0 ? -8.9f : -9.4f),
            // The gun's foot on its stand's top, far enough out that the harpoons' grips, 10 behind their pivot, come before the gunner, and
            // straight up the longest barrel ends 9 under the blades.
            Adapt = Fitted((Components.SkullDoorGun, [new(mesh)],
            [
                Manning(new SeatDefinition(new Vector3(side * 9, -8, 1.5f)) { Name = gunner, Side = side, Secured = false },
                    new Vector3(side * 21.3f, -4, 3), side * MathF.PI / 2),
            ])),
            Fit = (d, _) => SkullBench(d, false),
        };

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12,
                Mount = new Vector3(0, -5.5f, -20.5f), Point = OnTop("skull", 0, -26), Box = Beside("skull", 1, -34.3f), Draws = false,
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = SkullHub, Point = OnTop("skull", SkullHub.X, SkullHub.Z - 6), Box = Beside("skull", -1, -34.8f), Draws = false,
                Fit = (d, blades) => d.Flight is not { } flight ? d : d with
                {
                    Boxes = [.. d.Boxes, SkullSweep(flight.RotorRadius)],
                    Flight = flight with { Rotors = [new RotorDefinition(RotorOf("skull", blades), SkullHub, Vector3.UnitY) { Rpm = SkullRpm, Blades = 3 }, .. flight.Rotors] },
                },
            },
            Armoured("skull", OnTop("skull", 0, 24), Beside("skull", 1, 41.8f), 150, 350, 850) with
            {
                AdaptBeside = SkullShut,
                Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id ? d : SkullBench(d, true),
            },
            // Under the cabin's floor, beneath the front seats.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-7, -11, 14), OnTop("skull", -7, 14), Beside("skull", -1, 41.3f)),
                ("Left tank", new Vector3(7, -11, 14), OnTop("skull", 7, 14), Beside("skull", 1, 16.4f))),
            Pylon("left", "Left side", 1, "madbeep_skull_turret_left.mesh", "Left gunner"),
            Pylon("right", "Right side", -1, "madbeep_skull_turret_right.mesh", "Right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = OnTop("skull", 0, 6), Box = Beside("skull", -1, 15.9f),
                Adapt = Fitted((Components.SkullCargoNet, [new("madbeep_skull_cargo.mesh")], null)),
            },
        ];
    }

    /// <summary>
    /// The Skull's <paramref name="armour"/> with what closes the cabin's open sides, a mesh each (<c>_left</c>, <c>_right</c>): only where no
    /// door gun is fitted, whose gunner sits in the opening.
    /// </summary>
    static ComponentDefinition SkullShut(ComponentDefinition armour, IReadOnlyDictionary<string, ComponentDefinition> kept) => armour.Parts is not [{ } body] ? armour : armour with
    {
        Parts = [body, .. new[] { "left", "right" }.Where(side => !kept.ContainsKey(side)).Select(side => new VehiclePart(body.Mesh.Replace(".mesh", $"_{side}.mesh")))],
    };

    /// <summary>
    /// The Skull's bench <paramref name="shut"/> in by armour on both sides, or out in the open: a door gun leaves its side open.
    /// </summary>
    static VehicleDefinition SkullBench(VehicleDefinition d, bool shut) =>
        d with { Seats = [.. d.Seats.Select(s => s.Name.StartsWith("Bench") ? s with { Secured = shut } : s)] };

    /// <summary>
    /// The Skull's templates: its V12 with a twin turbo for the upgraded fit; fully tuned on the long blades under heavy plating for the
    /// top one; the cargo net on the V12 with a cooled twin turbo; and a gunship: a harpoon mkII in each door for their range (its
    /// generator powers both), under armor plates, on the V12 with a cooled twin turbo and the long blades for the lift.
    /// </summary>
    static VehicleTemplate[] SkullTemplates(VehicleDefinition skull) =>
    [
        Template(skull, Upgraded, SkullUpgraded(skull)),
        Template(skull, Max,
        [
            .. Engine("engine", Components.V12, FullTune(EngineTier.Heavy)), ("rotor", Components.BroadLongBlades), .. Tanks(skull, true),
            ("armour", Components.HeavyPlating),
        ]),
        Template(skull, "cargo", [.. SkullUpgraded(skull), .. SkullLifter, ("bay", Components.SkullCargoNet)]),
        Template(skull, "attack",
        [
            .. SkullUpgraded(skull), .. SkullLifter, ("rotor", Components.BroadLongBlades), ("armour", Components.ArmourPlates),
            ("left", Components.SkullDoorGun), .. Armed("left", Components.HarpoonTurretMk2), ("right", Components.SkullDoorGun), .. Armed("right", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> SkullUpgraded(VehicleDefinition skull) =>
    [
        .. Engine("engine", Components.V12, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection), .. Tanks(skull, false),
        ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// The V12 with a cooled twin turbo: what lifts a load.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> SkullLifter =>
        Engine("engine", Components.V12, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection);
}
