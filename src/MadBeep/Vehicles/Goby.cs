using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Goby: a 5.5 m flat-bottomed plank skiff patched with steel, a fast scout (its physics box 18 by 6 by 55), floating 15 cm deep. A
    /// bench for two behind a console on the driver's side, a 5 by 5 inventory without stacking, a lantern on a post and a grapnel's winch on
    /// its foredeck, a scrap engine clamped on its transom; the space ahead of the console takes a bay's kit (art/build_goby.py makes its meshes). A
    /// 326 kg hull that needs an engine and a screw (<see cref="GobySlots"/>: its stock twin 2-stroke and screw make it 395 kg, 16 kW,
    /// about 30 km/h; a second engine fits beside the first); without either it only floats.
    /// </summary>
    static VehicleDefinition Goby(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(18, 6, 55),
        Mass = 326,
        // Two aboard with their gear: a light hull sinks fast under more, and its floor (y 0) has to stay over the water.
        DesignLoad = 300,
        Health = 350,
        CentreOfMass = new Vector3(0, -1.5f, -3),
        Power = VehiclePower.Engine(0),
        // A light skiff: the twin 2-stroke pushes it to about 30 km/h, over the hump toward planing (its mass, length and form give it).
        Hull = new WaterHull
        {
            Draft = 1.5f, SideDrag = 25, TurnRate = 0.9f,
            Form = new HullForm { Deadrise = 0.05f, Entrance = 0.3f, BowRise = 0.5f, Transom = 1 },
            // A grapnel on a rope from a hand winch on the foredeck, stowed in a roller on the bow's port side (art/build_goby.py): its rope
            // reaches a bed some 24 m under the water: a short line kept it from anchoring even close to a coast.
            Anchors = BoatAnchor(1, 250, new AnchorPlace(new Vector3(2.4f, 5.69f, 28.7f))
            {
                Stowed = new Vector3(2.4f, 5.89f, 26.8f), StowedRotation = new Quaternion(-0.6691f, 0, 0, 0.7431f),
            }),
        },
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 5,
        // The outboard motor swings whole on its clamp with the helm (art/build_goby.py's MOTOR), its screw with it (GobySlots).
        Parts = [new VehiclePart("madbeep_goby_body.mesh"), Rudder("madbeep_goby_motor.mesh", GobyMotor, GobySwing)],
        // The bench's cushion's top at y 4.5, its middle at z -12: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.6f, 0, -13.5f)) { Clip = Poses.SitTucked, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.6f, 0, -13.5f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern on the bow post (art/build_goby.py), lighting the water ahead.
        Lights = [Lantern(new Vector3(0, 7, 25.6f))],
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The pipe over the engine, up and back (art/build_goby.py).
        Exhausts = [new ExhaustPipe(new Vector3(2.4f, 11.6f, -30.6f), new Vector3(0, 1, -1))],
        // The engine on the transom.
        WreckFire = new Vector3(0, 8.8f, -29),
        WreckFireSize = 8,
        Slots = GobySlots(),
    };

    /// <summary>
    /// The outboard motor's swivel and its screw's hub (art/build_goby.py's MOTOR and SCREW), and how fast its helmsman swings it (degrees a
    /// second).
    /// </summary>
    static readonly Vector3 GobyMotor = new(0, 4, -28.3f), GobyScrew = new(0, -4.4f, -31.3f);
    const float GobySwing = 90;

    /// <summary>
    /// The Goby's slots: two engines' places on its transom (the light bay, as the Rat's; it needs the first, and the engine drawn
    /// there is part of the hull's mesh), its screw, and the space ahead of the console (art/build_goby.py): a second bench (its
    /// cushion's middle at z 8), crates on the floor and the foredeck, or a crossbow turret with its gunner on the floor behind it; and scrap armour.
    /// </summary>
    static SlotDefinition[] GobySlots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.TwoStrokeTwin,
            Mount = new Vector3(0, 6, -29), Point = OnTop("goby", -4, -27), Box = Beside("goby", -1, -21.8f), Draws = false,
            Fit = (d, _) => Voiced(d, 0, 1200),
        },
        Components.EngineBay("engine2", "Second engine", EngineTier.Light) with
        {
            Mount = new Vector3(4, 6, -29), Point = OnTop("goby", 4, -27), Box = Beside("goby", 1, -21.8f), Draws = false,
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The screw's hub on the motor's gearcase (art/build_goby.py's SCREW), the item drawn there turning and swung with the motor.
            Mount = GobyScrew, Point = OnTop("goby", 0, -30), Box = Beside("goby", -1, -30.1f),
            Adapt = Screwed(1.3f, 0, Helm(GobyMotor - GobyScrew, GobySwing)),
        },
        new SlotDefinition("foredeck")
        {
            Name = "Bay", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("goby", 0, 10), Box = Beside("goby", -1, 10.1f),
            Refuses = Only(Components.GobyBench, Components.GobyTrunk, Components.GobyTurret),
            Adapt = Fitted(
                (Components.GobyBench, [new("madbeep_goby_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-3.6f, 0, 6.1f)) { Clip = Poses.SitTucked, Name = "Front right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(3.6f, 0, 6.1f)) { Clip = Poses.SitTucked, Name = "Front left", Side = 1, Secured = false },
                ]),
                (Components.GobyTrunk, [new("madbeep_goby_cargo.mesh")], null),
                // No mount of its own yet: the turret stands over the floor ahead of the console, its gunner behind it.
                (Components.GobyTurret, [], [Gunner("Gunner", new Vector3(0, 8.3f, 4.5f), 0, 0, s => s with { Secured = false })])),
        },
        // Under the bench, either side; one comes stocked, a skiff's half day.
        .. Tanked(EngineTier.Light, 1, (new Vector3(-5, 1, -18), OnTop("goby", -5, -18), Beside("goby", -1, -13.4f)),
            (new Vector3(5, 1, -18), OnTop("goby", 5, -18), Beside("goby", 1, -13.4f))),
        Armoured("goby", OnTop("goby", 0, -10), Beside("goby", 1, -5), 40),
    ];

    /// <summary>
    /// The Goby's templates: a four for the upgraded fit, two sixes fully tuned on the fast propeller for the top one; its bench and
    /// crates on the upgraded fit, and a gunboat: a harpoon mkII on the turret mount, the six fully tuned (its generator powers the
    /// harpoon) on the fast propeller, under the scrap plates.
    /// </summary>
    static VehicleTemplate[] GobyTemplates(VehicleDefinition goby) =>
    [
        Template(goby, Upgraded, GobyUpgraded(goby)),
        Template(goby, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), .. Engine("engine2", Components.Six, FullTune(EngineTier.Light)),
            ("screw", Components.FastScrew), .. Tanks(goby, true), ("armour", Components.ScrapPlates),
        ]),
        Template(goby, "transport", [.. GobyUpgraded(goby), ("foredeck", Components.GobyBench)]),
        Template(goby, "cargo", [.. GobyUpgraded(goby), .. Tanks(goby, true), ("foredeck", Components.GobyTrunk)]),
        Template(goby, "attack",
        [
            .. GobyUpgraded(goby), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew),
            ("foredeck", Components.GobyTurret), .. Armed("foredeck", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(2) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> GobyUpgraded(VehicleDefinition goby) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(goby, false), ("armour", Components.ScrapPlates)];
}
