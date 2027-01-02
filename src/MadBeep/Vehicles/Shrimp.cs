using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Shrimp
{
    public static VehicleEntry Entry => new(ShrimpId, "Shrimp", Top, Chassis, Templates)
    {
        Own = new("Shrimp: components", Components.ShrimpDoorGun, Components.ShrimpCargoNet),
    };

    // Its slots lie so close together that the lines need the length to spread.
    static readonly TopView Top = new(36, 215, 480, 70);

    /// <summary>
    /// The Shrimp: an armoured transport helicopter from an armourers' works, one arched back of lapping belts 13 m from its visor to the fan
    /// at its tail's end, under a two-bladed rotor of 6.7 m radius whose hub stands at <see cref="Hub"/>, a small rotor on the left
    /// before the fan (art/vehicles/shrimp/build.py makes its meshes). Its physics box is the cabin's (24 by 18 by 60, its floor's top at y -8); the
    /// back's crest, the tail, its skid, the fan and the rotor's sweep are boxes of their own, so its sides stay open to walk up to. Two seats
    /// behind the visor (the pilot's on the right, -x) and a bench of three across the cabin's back, open to both sides until armour shuts the
    /// doorways. It stands on two runners: four legs without wheels where the frame's legs meet them. A 5 by 5 inventory without stacking and
    /// a lamp at the right of the plates before the pilots. A 2250 kg airframe of 1800 health that needs an engine and a rotor
    /// (<see cref="Slots"/>: its stock V16, heavy rotor blades and two medium tanks make it 3380 kg with full tanks, 850 kW, 119 km/h).
    /// With a crew of five it climbs 3 m/s; it takes off with 4450 kg at most, which heavy plating and a pilot leave it 100 kg of.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 2252,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 1800,
        // Under the mast, between the runners' legs, so it stands level.
        CentreOfMass = new Vector3(0, -2, -4),
        Power = VehiclePower.Engine(0),
        // The rotor's own drag along its way, under its cabin's: what hovering leaves of the engine's power meets the larger.
        Resistance = 0.2407f,
        // The drag of a blunt front, an open cabin and the belts' edges: it leans about 5 degrees at its stock top speed.
        Drag = 0.34f,
        Parts = [new VehiclePart("madbeep_shrimp_body.mesh")],
        Wheels = Runners(),
        Boxes =
        [
            // The crest of the back with the engine under its lid.
            new BodyBox(new Vector3(0, 13, 0), new Vector3(19, 8, 36)),
            // The tail in three pieces, its thick root, where it dips and where it turns up again, and the fan at its end.
            new BodyBox(new Vector3(0, 5.8f, -37), new Vector3(15, 12, 18)),
            new BodyBox(new Vector3(0, 3.6f, -56), new Vector3(9, 8.5f, 20)),
            new BodyBox(new Vector3(0, 7.2f, -76), new Vector3(5, 8, 20)),
            // The skid under it, which strikes the ground before the tail rotor does.
            new BodyBox(new Vector3(0, 0.9f, -79), new Vector3(1.8f, 2.4f, 14)),
            new BodyBox(new Vector3(0, 20, -94), new Vector3(1.5f, 19, 16)),
            // The runners, solid from 0.6 over their undersides (their legs carry it till then): a hard landing strikes them, not
            // the floor 5 above them with the runners through the ground.
            new BodyBox(new Vector3(13.9f, -13.4f, -5), new Vector3(3, 2, 50)),
            new BodyBox(new Vector3(-13.9f, -13.4f, -5), new Vector3(3, 2, 50)),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. The pilots sit behind plates and
        // the visor; the bench between two open doorways.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, -8, 12.5f)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(6, -8, 12.5f)) { Clip = Poses.Drive, Name = "Co-pilot", Side = 1 },
            new SeatDefinition(new Vector3(-7, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(0, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench middle", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(7, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp on the right end of the plates before the pilots, looking ahead and down (art/vehicles/shrimp/build.py).
        Lights = [new VehicleLight(new Vector3(-13.6f, -1.4f, 23.7f), new Vector3(0, -0.35f, 1)) { Radius = 500, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            RotorRadius = Rotor,
            Hub = Hub,
            // A heavy airframe's: slow to turn and to run its rotor up, and steady in the air (the Fly's 0).
            TurnRate = 0.8f,
            SpoolSeconds = 6,
            Gusts = 10,
            Steadiness = 0.5f,
            // On runners, a firm touch: 1.2 m/s (the Fly's wheels and thin frame keep the framework's 0.6).
            TouchRate = 12,
            // On runners 60 cm tall: it stands in 40 cm of water, its floor dry.
            Wade = 4,
            // The lifting rotor is a component (Slots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_shrimp_tailrotor.mesh", new Vector3(4.7f, 13.6f, -88), Vector3.UnitX) { Rpm = 1650, Blades = 2 }],
            // Two broad blades: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 2, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Runners and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // One pipe a bank, up over the shoulders and back either side of the mast's guard plate (art/vehicles/shrimp/build.py).
        Exhausts = Pair(9.9f, 18.2f, -2.6f, new Vector3(0.3f, 0.16f, -0.94f)),
        // Under the engine's lid (art/vehicles/shrimp/build.py).
        WreckFire = new Vector3(0, 15, 10),
        WreckFireSize = 16,
        Slots = Slots(),
    };

    internal static readonly Vector3 Hub = new(0, 22.5f, -4);

    internal const float Rotor = 67;

    /// <summary>
    /// The Shrimp's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox Sweep(float radius) =>
        new(Hub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Shrimp's runners: four short, stiff legs without wheels where the frame's legs stand on them (+-13.9, z 12 and -20), the runners'
    /// undersides 15 under its origin (the runners themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] Runners()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -13.5f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(13.9f, 12), Leg(-13.9f, 12), Leg(13.9f, -20), Leg(-13.9f, -20)];
    }

    /// <summary>
    /// The Shrimp's slots (art/vehicles/shrimp/fits.py makes what they draw): its engine under the lid (the heavy bay; the stock V16 is what lifts its
    /// armour) and its rotor, both needed, the rotor drawn turning on its hub with its sweep as a solid box (the last of the boxes); armour of
    /// every tier, hung in the doorways and on the back; at each doorway a pylon for a gun on an outrigger, its gunner outside on a low seat,
    /// the feet on a board (its foot stands as far out as the tail of a harpoon gun or a crossbow, 10 long, needs to clear the belts however it
    /// turns); two tanks; and the cargo bay between the bench and the pilots.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        static SlotDefinition Pylon(string id, string name, int side, string mesh, string gunner) => new(id)
        {
            Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = Top.At(side * 14, -1), Box = Top.Beside(side, side > 0 ? 20.6f : -17),
            Adapt = Fitted((Components.ShrimpDoorGun, [new(mesh)],
            [
                Manning(new SeatDefinition(new Vector3(side * 14.9f, -10.5f, 1.4f)) { Clip = Poses.DriveLow, Yaw = side * MathF.PI / 2, Name = gunner, Side = side, Secured = false },
                    new Vector3(side * 26, -1, 1.4f), side * MathF.PI / 2),
            ])),
        };

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V16,
                Mount = new Vector3(0, 9.5f, 8), Point = Top.At(0, 10), Box = Top.Beside(-1, 39.4f), Draws = false,
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = Hub, Point = Top.At(Hub.X, Hub.Z), Box = Top.Beside(1, -6.3f), Draws = false,
                Fit = (d, blades) => d.Flight is not { } flight ? d : d with
                {
                    Boxes = [.. d.Boxes, Sweep(flight.RotorRadius)],
                    Flight = flight with { Rotors = [new RotorDefinition(RotorOf("shrimp", blades), Hub, Vector3.UnitY) { Rpm = 324, Blades = 2 }, .. flight.Rotors] },
                },
            },
            Armoured("shrimp", Top.At(0, 24), Top.Beside(1, 47.5f), 150, 350, 850) with
            {
                // What hangs in and over each doorway is a mesh of its own, which a gunner there takes off.
                AdaptBeside = (kit, installed) => kit with
                {
                    Parts = [.. kit.Parts ?? [], .. new[] { "left", "right" }.Where(side => !installed.ContainsKey(side))
                        .Select(side => new VehiclePart(kit.Parts![0].Mesh.Replace(".mesh", $"_{side}.mesh")))],
                },
                // Shut on both sides, plates and heavy plating protect the bench too.
                Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id || d.Seats.Any(s => s.LoadsWeapons)
                    ? d
                    : d with { Seats = [.. d.Seats.Select(s => s with { Secured = true })] },
            },
            // The two halves of the cask across the frame behind the cabin.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-4.8f, -6.4f, -20.4f), Top.At(-4.8f, -20.4f), Top.Beside(-1, -43.9f)),
                ("Left tank", new Vector3(4.8f, -6.4f, -20.4f), Top.At(4.8f, -20.4f), Top.Beside(1, -33.1f))),
            Pylon("left", "Left side", 1, "madbeep_shrimp_turret_left.mesh", "Left gunner"),
            Pylon("right", "Right side", -1, "madbeep_shrimp_turret_right.mesh", "Right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = Top.At(-4, 3), Box = Top.Beside(-1, 9.9f),
                Adapt = Fitted((Components.ShrimpCargoNet, [new("madbeep_shrimp_cargo.mesh")], null)),
            },
        ];
    }

    /// <summary>
    /// The Shrimp's templates: its V16 with a twin turbo and scrap plates for the upgraded fit; fully tuned on the long blades under heavy
    /// plating for the top one; the cargo net on the V16 with a cooled twin turbo; and a gunship: a harpoon mkII in each doorway for their
    /// range (its generator powers both), under armor plates, on the same engine and the long blades for the lift.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition shrimp) =>
    [
        Template(shrimp, Upgraded, UpgradedFit(shrimp)),
        Template(shrimp, Max,
        [
            .. Engine("engine", Components.V16, FullTune(EngineTier.Heavy)), ("rotor", Components.BroadLongBlades), .. Tanks(shrimp, true),
            ("armour", Components.HeavyPlating),
        ]),
        Template(shrimp, "cargo", [.. UpgradedFit(shrimp), .. Lifter, ("bay", Components.ShrimpCargoNet)]),
        Template(shrimp, "attack",
        [
            .. UpgradedFit(shrimp), .. Lifter, ("rotor", Components.BroadLongBlades), ("armour", Components.ArmourPlates),
            ("left", Components.ShrimpDoorGun), .. Armed("left", Components.HarpoonTurretMk2), ("right", Components.ShrimpDoorGun), .. Armed("right", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition shrimp) =>
    [
        .. Engine("engine", Components.V16, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection), .. Tanks(shrimp, false),
        ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// The V16 with a cooled twin turbo: what lifts a load.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> Lifter =>
        Engine("engine", Components.V16, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection);
}
