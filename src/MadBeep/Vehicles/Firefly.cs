using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Firefly: a transport that hangs between two ringed rotors, 10.6 m long and 10 m wide: a riveted barrel of large plates between equal
    /// hoops, a beam across its back and level at each end of the beam a ring 3.9 m across (their middles <see cref="FireflyRing"/>, their
    /// undersides 2 m over the ground, so one walks under them), an electric motor upright in a ribbed case over each rotor and the batteries
    /// under a hood on the beam's middle and in a box along either side (art/build_firefly.py makes its meshes). Its physics box is the barrel's
    /// (24 by 18 by 60, its floor's top at y -8); the bow, the tail with its two fins, the hood and the rings are boxes of their own. The pilot
    /// sits alone in the bow behind a gallery of ribs, two riders side by side behind the front doorways, two behind the rear ones, all held in
    /// by the barrel; one climbs in through a doorway ahead of each leg, over the step there. It stands on four feet: legs without wheels. A 5 by
    /// 5 inventory without stacking and a lamp in the collar at its bow. A 1470 kg airframe of 1100 health that needs both motors and its rotors
    /// (<see cref="FireflySlots"/>: as it comes 2910 kg, 800 kW, 136 km/h, 27 km on a charge, taking off with 4280 kg at most: its five seats
    /// filled and 870 kg more. With the cargo net and both door guns, or under heavy plating, it only just lifts its crew; the net, the guns and
    /// armor plates together need the strongest motors). What it lifts is worked out for one rotor of <see cref="FireflyRotor"/> at
    /// <see cref="FireflyHub"/>, whatever is drawn.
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
        Power = OnBatteries,
        // The rotor's own drag along its way, under its cabin's: what hovering leaves of the motors' power meets the larger, 136 km/h with
        // its crew.
        Resistance = 0.2407f,
        // The drag of a blunt cabin with open doorways: it leans about 7 degrees at its stock top speed.
        Drag = 0.3f,
        Parts = [new VehiclePart("madbeep_firefly_body.mesh")],
        Wheels = FireflySkids(),
        Boxes =
        [
            // The bow, the hood on its back, the tail and the fins at the ends of its bar.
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
            Sound = new RotorSoundDefinition { Blades = 5, Rpm = FireflyRpm, VolumeDb = 3, Reach = 3500 },
        },
        // Stiff feet and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // Out of the batteries' hood (art/build_firefly.py).
        WreckFire = new Vector3(0, 20, -4),
        WreckFireSize = 16,
        Slots = FireflySlots(),
    };

    internal static readonly Vector3 FireflyHub = new(0, 20, -4);

    internal const float FireflyRotor = 67;

    /// <summary>
    /// Its rotors' turns a minute.
    /// </summary>
    const float FireflyRpm = 324;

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
    /// The Firefly's slots (art/build_firefly.py): a motor for each rotor, out of sight in the case over it, and the rotors, all needed, the
    /// pair drawn turning against each other in the rings with their discs as solid boxes (the last of the boxes): more power lifts more and
    /// climbs faster, and since both rotors have to pull alike, of two unequal motors the stronger gives no more than the weaker; the batteries,
    /// a heavy one under the hood and a medium one in each box, out of sight too; armour of every tier; in each front doorway a pylon for a
    /// door gun, facing out (the ring hangs too low over the rear ones), its gunner on a seat in the doorway with the feet on a board outside:
    /// not held in, except by the guard that armor plates or heavy plating put round them; and the cargo bay: crates in the closed bay under
    /// the hood and a netted load on the roof ahead of the hood and behind it, in balance about the rotors. All heavy for what lifts them.
    /// </summary>
    static SlotDefinition[] FireflySlots()
    {
        static SlotDefinition Pylon(string id, string name, int side, string mesh, string gunner) => new(id)
        {
            Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = OnTop("firefly", side * 14, 24.2f), Box = Beside("firefly", side, 25),
            Adapt = Fitted((Components.DoorGun, [new(mesh)],
            [
                Manning(new SeatDefinition(new Vector3(side * 7.2f, -7.4f, 20)) { Clip = Poses.Drive, Name = gunner, Side = side, Yaw = side * MathF.PI / 2, Secured = false },
                    new Vector3(side * 21, -0.8f, 20), side * MathF.PI / 2),
            ])),
        };

        // A rotor's motor, upright in the case over it.
        static SlotDefinition Motor(SlotDefinition bay, int side) => bay with
        {
            Required = true, Stock = Components.StockMotor(EngineTier.Heavy), Draws = false,
            Mount = FireflyRing(side) with { Y = 12.3f }, Point = OnTop("firefly", side * 30.5f, -4), Box = Beside("firefly", side, -9),
            AdaptBeside = (motor, installed) =>
            {
                var both = installed.Values.Where(c => c.Kind == Components.MotorKind).ToArray();
                return motor with
                {
                    Watts = both.Min(c => c.Watts),
                    Sound = MotorSound(EngineTier.Heavy, both.Length, RotorMotorTurns, FireflyRpm * RotorMotorTurns, reach: 2500, louder: 3),
                };
            },
        };

        return
        [
            Motor(Components.MotorBay("motor-left", "Left motor", EngineTier.Heavy), 1),
            Motor(Components.MotorBay("motor-right", "Right motor", EngineTier.Heavy), -1),
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = FireflyHub, Point = OnTop("firefly", 23, 3.5f), Box = Beside("firefly", 1, 8), Draws = false,
                Fit = (d, blades) => d.Flight is not { } flight ? d : d with
                {
                    Boxes = [.. d.Boxes, FireflyDisc(1), FireflyDisc(-1)],
                    Flight = flight with
                    {
                        Rotors =
                        [
                            new RotorDefinition(RotorOf("firefly", blades), FireflyRing(1), Vector3.UnitY) { Rpm = FireflyRpm, Blades = 5 },
                            new RotorDefinition(RotorOf("firefly", blades, "_right"), FireflyRing(-1), -Vector3.UnitY) { Rpm = FireflyRpm, Blades = 5 },
                        ],
                    },
                },
            },
            Armoured("firefly", OnTop("firefly", 0, 41.5f), Beside("firefly", 1, 42), 150, 350, 850) with
            {
                AdaptBeside = (kit, installed) => kit with { Parts = [.. kit.Parts ?? [], .. FireflyDoorway(kit, installed, "left"), .. FireflyDoorway(kit, installed, "right")] },
                Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id
                    ? d
                    : d with { Seats = [.. d.Seats.Select(s => s.Name is "Left gunner" or "Right gunner" ? s with { Secured = true } : s)] },
            },
            // Under the hood, and in the two boxes along the barrel's sides under the rings.
            Components.BatteryBay("battery", "Middle battery", EngineTier.Heavy) with
            {
                Stock = Components.HeavyBattery, Draws = false,
                Mount = new Vector3(0, 10, -4), Point = OnTop("firefly", 0, -3.5f), Box = Beside("firefly", -1, 8),
            },
            Components.BatteryBay("battery2", "Right battery", EngineTier.Medium) with
            {
                Stock = Components.MediumBattery, Draws = false,
                Mount = new Vector3(-12.25f, -10, -4), Point = OnTop("firefly", -11.8f, -8.5f), Box = Beside("firefly", -1, -26),
            },
            Components.BatteryBay("battery3", "Left battery", EngineTier.Medium) with
            {
                Stock = Components.MediumBattery, Draws = false,
                Mount = new Vector3(12.25f, -10, -4), Point = OnTop("firefly", 11.8f, -8.5f), Box = Beside("firefly", 1, -26),
            },
            Pylon("left", "Left side", 1, "madbeep_firefly_turret_left.mesh", "Left gunner"),
            Pylon("right", "Right side", -1, "madbeep_firefly_turret_right.mesh", "Right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = OnTop("firefly", 0, -28), Box = Beside("firefly", -1, -43),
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
    /// The Firefly's templates, all on the strongest motors: it has to lift whatever it carries. Dense batteries and scrap plates for the
    /// upgraded fit, the long blades and heavy plating with them for the top one; the cargo net under the long blades; and a gunship: a harpoon
    /// mkII in each door for their range, under armor plates, with the long blades for the lift. The last two keep the stock batteries: dense ones
    /// weigh as much more as two people with their gear.
    /// </summary>
    static VehicleTemplate[] FireflyTemplates(VehicleDefinition firefly)
    {
        (string, ComponentDefinition?)[] motors = [.. Motors(firefly, Components.HeavyMotor3)], lifter = [.. motors, ("rotor", Components.BroadLongBlades)];
        return
        [
            Template(firefly, Upgraded, [.. motors, .. Dense(firefly), ("armour", Components.ScrapPlates)]),
            Template(firefly, Max, [.. lifter, .. Dense(firefly), ("armour", Components.HeavyPlating)]),
            Template(firefly, "cargo", [.. lifter, ("armour", Components.ScrapPlates), ("bay", Components.LashedCargo)]),
            Template(firefly, "attack",
            [
                .. lifter, ("armour", Components.ArmourPlates),
                ("left", Components.DoorGun), .. Armed("left", Components.HarpoonTurretMk2), ("right", Components.DoorGun), .. Armed("right", Components.HarpoonTurretMk2),
            ]) with { Cargo = Heavies(4) },
        ];
    }
}
