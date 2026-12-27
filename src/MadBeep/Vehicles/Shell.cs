using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Shell: half a great turtle's shell turned on its back, long and narrow, a fast scout (its physics box 16 by 6 by 58), floating
    /// 12 cm deep. Two sit low on a hide slung between poles, open to everything, the driver with a beast's jaw for a yoke; a 5 by 5 inventory
    /// without stacking, a lantern on a rib over the bow and a grapnel hung on the lip; the engine as it is on two poles over the open stern, its
    /// screw under it; the empty shell ahead of the riders takes a bay's kit (art/build_shell.py makes its meshes). A 223 kg hull that needs an
    /// engine and a screw (<see cref="ShellSlots"/>: its stock twin 2-stroke, screw and tank make it 300 kg, 16 kW, about 40 km/h); without
    /// either it only floats.
    /// </summary>
    static VehicleDefinition Shell(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(16, 6, 58),
        Mass = 223,
        // Two aboard with their gear: a light hull sinks fast under more, and the shell's inside (y -0.5) has to stay over the water.
        DesignLoad = 300,
        Health = 250,
        CentreOfMass = new Vector3(0, -1.6f, -3.5f),
        Power = VehiclePower.Engine(0),
        // The lightest hull there is with the finest bow: it planes on its twin 2-stroke. Its form is the shell's: a round bottom, a bow that
        // narrows from amidships and rises clear of the water, the lip's line for its sheer.
        Hull = new WaterHull
        {
            Draft = 1.25f, SideDrag = 25, TurnRate = 0.9f,
            Form = new HullForm
            {
                Deadrise = 0.2f, Entrance = 0.45f, BowRise = 0.6f, Transom = 0.85f,
                Sheer = [new(-24, 4), new(-12, 5), new(0, 4), new(14, 4.9f), new(23, 6.4f), new(29, 8.1f)],
            },
            // A grapnel on a coil of rope, hung over the bow's lip on the port side (art/build_shell.py). Its rope reaches a bed some 24 m
            // under the water: a coast can be that deep close in.
            Anchors = BoatAnchor(1, 250, new AnchorPlace(new Vector3(3.10f, 7.46f, 26.25f))
            {
                Stowed = new Vector3(3.10f, 8.11f, 24.45f), StowedRotation = new Quaternion(-0.5736f, 0, 0, 0.8192f),
            }),
        },
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 5,
        // What carries the engine swings with the helm (art/build_shell.py's MOTOR), the engine and the screw with it (ShellSlots).
        Parts = [new VehiclePart("madbeep_shell_body.mesh"), Rudder("madbeep_shell_motor.mesh", ShellMotor, ShellSwing)],
        // On the hide: its lowest line at y 2, the floor poles' tops at y 0, so the low pose, whose floor is 2.5 over its point.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.3f, -2.5f, -13)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.3f, -2.5f, -13)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern on the bow's rib (art/build_shell.py), lighting the water ahead.
        Lights = [Lantern(new Vector3(-4.88f, 7.57f, 29.09f))],
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // Where the pipes of the twins and the flat engines end, low behind them.
        Exhausts = Pair(2.1f, 5.1f, -31, new Vector3(0.1f, 0.2f, -1), 0.7f),
        // The engine over the stern.
        WreckFire = new Vector3(0, 6, -28),
        WreckFireSize = 8,
        Slots = ShellSlots(),
    };

    /// <summary>
    /// The swivel of what carries the engine, the screw's hub and the top of the bearers the engine stands on (art/build_shell.py's MOTOR, SCREW and
    /// MOUNT), and how fast its helmsman swings it (degrees a second).
    /// </summary>
    static readonly Vector3 ShellMotor = new(0, 3.2f, -28.4f), ShellScrew = new(0, -4.4f, -31), ShellEngine = new(0, 4.42f, -28.1f);
    const float ShellSwing = 90;

    /// <summary>
    /// The Shell's slots: an engine's place over its stern (the light bay, as the Rat's; it needs one, drawn as it is and swung with the
    /// helm), its screw, the space ahead of the riders for a second bench, crates or a gun on three boughs with its gunner's stool ahead of it,
    /// two tanks, and scrap armour: the beast's scales beside the riders and on a hide over the bow. art/shell_kits.py makes what they draw,
    /// but for the engine and the screw.
    /// </summary>
    static SlotDefinition[] ShellSlots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.TwoStrokeTwin,
            Mount = ShellEngine, Point = OnTop("shell", 0, -28), Box = Beside("shell", 1, -28),
            Adapt = engine => engine.Mesh is { } mesh
                ? engine with { Parts = [new VehiclePart(mesh) { Motion = Helm(ShellMotor - ShellEngine, ShellSwing) }] }
                : engine,
            Fit = (d, _) => Voiced(d, 0, 1200),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The screw's hub on the gearcase at the post's foot (art/build_shell.py's SCREW), the item drawn there turning and swung with the motor.
            Mount = ShellScrew, Point = OnTop("shell", 0, -31), Box = Beside("shell", -1, -31),
            Adapt = Screwed(1.3f, 0, Helm(ShellMotor - ShellScrew, ShellSwing)),
        },
        new SlotDefinition("foredeck")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("shell", 0, 6), Box = Beside("shell", -1, 6),
            Adapt = Fitted(
                (Components.ShellBench, [new("madbeep_shell_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-2.95f, -2.5f, 1.7f)) { Clip = Poses.SitLow, Name = "Front right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(2.95f, -2.5f, 1.7f)) { Clip = Poses.SitLow, Name = "Front left", Side = 1, Secured = false },
                ]),
                (Components.ShellTrunk, [new("madbeep_shell_cargo.mesh")], null),
                (Components.ShellTurret, [new("madbeep_shell_turret.mesh")], [Gunner("Gunner", new Vector3(0, 8.3f, 4.5f), 0, 0, s => s with { Secured = false })])),
        },
        // Kegs behind the bench, either side of the motor's poles; one comes stocked, for some 70 km.
        .. Tanked(EngineTier.Light, 1, ("Right tank", new Vector3(-4.75f, 1.35f, -18.7f), OnTop("shell", -4.75f, -18.7f), Beside("shell", -1, -18.7f)),
            ("Left tank", new Vector3(4.75f, 1.35f, -18.7f), OnTop("shell", 4.75f, -18.7f), Beside("shell", 1, -18.7f))).Select(ShellKeg),
        Armoured("shell", OnTop("shell", 0, -8), Beside("shell", 1, -8), 30),
    ];

    /// <summary>
    /// A tank bay of the Shell drawn: a keg on the floor's poles, larger for the larger tanks. The left one brings its hose; the right one's, which a
    /// Shell always has, is part of the body.
    /// </summary>
    static SlotDefinition ShellKeg(SlotDefinition bay) => bay with
    {
        Draws = true,
        Adapt = tank =>
        {
            float size = MathF.Cbrt(tank.Fuel / Components.LightTank.Fuel);
            VehiclePart keg = new("madbeep_shell_tank.mesh") { Scale = size, Offset = new Vector3(0, (size - 1) * 1.4f, 0) };
            return tank with
            {
                Parts = bay.Mount.X < 0 ? [keg]
                    : [keg with { Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI) }, new VehiclePart("madbeep_shell_hose.mesh") { Offset = -bay.Mount }],
            };
        },
    };

    /// <summary>
    /// The Shell's templates: a four for the upgraded fit, a six fully tuned on the fast propeller for the top one; its bench and
    /// crates on the upgraded fit, and a gunboat: a harpoon mkII on the turret mount, the six fully tuned (its generator powers the
    /// harpoon) on the fast propeller, under the scrap plates.
    /// </summary>
    static VehicleTemplate[] ShellTemplates(VehicleDefinition shell) =>
    [
        Template(shell, Upgraded, ShellUpgraded(shell)),
        Template(shell, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(shell, true), ("armour", Components.ScrapPlates),
        ]),
        Template(shell, "transport", [.. ShellUpgraded(shell), ("foredeck", Components.ShellBench)]),
        Template(shell, "cargo", [.. ShellUpgraded(shell), .. Tanks(shell, true), ("foredeck", Components.ShellTrunk)]),
        Template(shell, "attack",
        [
            .. ShellUpgraded(shell), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew),
            ("foredeck", Components.ShellTurret), .. Armed("foredeck", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(2) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> ShellUpgraded(VehicleDefinition shell) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(shell, false), ("armour", Components.ScrapPlates)];
}
