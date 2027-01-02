using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Goby
{
    public static VehicleEntry Entry => new(GobyId, "Goby", Top, Chassis, Templates)
    {
        Own = new("Goby: components", Components.GobyBench, Components.GobyTrunk, Components.GobyTurret),
    };

    static readonly TopView Top = new(20, 68, 480);

    /// <summary>
    /// The Goby: a 5.5 m flat-bottomed skiff of riveted iron, a fast scout (its physics box 18 by 6 by 55), floating 20 cm deep. A
    /// bench for two behind a console on the driver's side, a 5 by 5 inventory without stacking, a lantern on a bent pipe and a grapnel's winch on
    /// its foredeck, an outboard on its transom; the space ahead of the console takes a bay's kit (art/vehicles/goby/build.py makes its meshes). A
    /// 560 kg hull that needs an engine and a screw (<see cref="Slots"/>: its stock twin 2-stroke and screw make it 621 kg, 16 kW,
    /// about 27 km/h); without either it only floats.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(18, 6, 55),
        Mass = 560,
        // Two aboard with their gear: with that its floor (y 0) lies 10 cm over the water, and still 5 over it with a full bay besides.
        DesignLoad = 300,
        Health = 500,
        CentreOfMass = new Vector3(0, -1.5f, -3),
        Power = VehiclePower.Engine(0),
        // The twin 2-stroke pushes it to about 27 km/h, over the hump toward planing (its mass, length and form give it).
        Hull = new WaterHull
        {
            Draft = 2, SideDrag = 25, TurnRate = 0.9f,
            Form = new HullForm { Deadrise = 0.05f, Entrance = 0.3f, BowRise = 0.5f, Transom = 1 },
            // A grapnel on a rope from a hand winch on the foredeck, stowed in a roller on the bow's port side (art/vehicles/goby/build.py): its rope
            // reaches a bed some 24 m under the water: a short line kept it from anchoring even close to a coast.
            Anchors = BoatAnchor(1, 250, new AnchorPlace(new Vector3(2.4f, 5.69f, 28.7f))
            {
                Stowed = new Vector3(2.4f, 5.89f, 26.8f), StowedRotation = new Quaternion(-0.6691f, 0, 0, 0.7431f),
            }),
        },
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 5,
        // The outboard swings whole on its bracket with the helm (art/vehicles/goby/boat.py's MOTOR), its engine and its screw with it (Slots).
        Parts = [new VehiclePart("madbeep_goby_body.mesh"), Rudder("madbeep_goby_motor.mesh", Motor, Swing)],
        // The bench's cushion's top at y 4.5, its middle at z -12: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.6f, 0, -13.5f)) { Clip = Poses.SitTucked, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.6f, 0, -13.5f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern on the foredeck's bent pipe (art/vehicles/goby/boat.py's LAMP), lighting the water ahead.
        Lights = [Lantern(new Vector3(0, 7, 25.6f))],
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The engine on the outboard's bed.
        WreckFire = new Vector3(0, 8.8f, -29),
        WreckFireSize = 8,
        Slots = Slots(),
    };

    /// <summary>
    /// The outboard's swivel, the top of its bed over that and its screw's hub (art/vehicles/goby/boat.py's MOTOR, BED and SCREW), and how fast its
    /// helmsman swings it (degrees a second).
    /// </summary>
    static readonly Vector3 Motor = new(0, 4, -28.3f), Bed = Motor with { Y = 5.1f }, Screw = new(0, -4.4f, -31.3f);
    const float Swing = 90;

    /// <summary>
    /// How each light engine stands on the outboard's bed: how far along it from the bay's mount, so that its driving end meets the drive case
    /// behind it (art/vehicles/goby/boat.py's CASE); whether it is turned round for that (the aero engines drive from their front, the propeller's
    /// flange); what one without feet stands on and where along the bed: bearers under the lugs on an aero engine's case, the four's cradle; and
    /// its exhausts' ends in its own space (art/parts/engines/enginekit.py's outlets).
    /// </summary>
    static readonly Dictionary<string, (float Along, bool Turned, (string Mesh, float Along)? Bearers, Vector3[] Exhausts)> Engines = new()
    {
        [Components.RattlerSingle.Id] = (-0.15f, false, null, [new(0.7f, 0.75f, -2.6f)]),
        [Components.TwoStrokeTwin.Id] = (-0.15f, false, null, [new(-1.92f, 0.75f, -2.6f), new(1.92f, 0.75f, -2.6f)]),
        [Components.FlatTwin.Id] = (1.3f, false, null, [new(-2.6f, 0.45f, -2.6f), new(2.6f, 0.45f, -2.6f)]),
        [Components.ThumperSingle.Id] = (0.45f, false, null, [new(2, 6.55f, 3.2f)]),
        [Components.InlineFour.Id] = (0.2f, false, ("madbeep_goby_cradle.mesh", 0.2f), [new(-1.5f, 0.5f, -2.95f)]),
        [Components.FlatFour.Id] = (-0.1f, true, ("madbeep_goby_bearers.mesh", 2.41f), [new(-3.7f, 0.75f, -1.3f), new(3.7f, 0.75f, -0.5f)]),
        [Components.Six.Id] = (0.73f, true, ("madbeep_goby_bearers.mesh", 4.05f), [new(-3.7f, 0.75f, -1.3f), new(3.7f, 0.75f, -0.5f)]),
    };

    /// <summary>
    /// <paramref name="engine"/> on the outboard's bed as it is, swung with it (the bay's mount is over the swivel).
    /// </summary>
    static ComponentDefinition OnBed(ComponentDefinition engine) =>
        engine.Mesh is { } mesh && Engines.TryGetValue(engine.Id, out var stand)
            ? engine with
            {
                Parts =
                [
                    new VehiclePart(mesh) { Offset = new Vector3(0, 0, stand.Along), Rotation = Turn(stand.Turned), Motion = Helm(Vector3.Zero, Swing) },
                    .. stand.Bearers is { } bearers
                        ? [new VehiclePart(bearers.Mesh) { Offset = new Vector3(0, 0, bearers.Along), Motion = Helm(Vector3.Zero, Swing) }]
                        : Array.Empty<VehiclePart>(),
                ],
            }
            : engine;

    static Quaternion Turn(bool turned) => turned ? Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI) : Quaternion.Identity;

    /// <summary>
    /// The Goby smoking where <paramref name="engine"/>'s own exhausts end on the bed: the hot-bulb single's stack straight up, the others' stubs
    /// low and aft.
    /// </summary>
    static VehicleDefinition Smoking(VehicleDefinition goby, ComponentDefinition engine) =>
        Engines.TryGetValue(engine.Id, out var stand)
            ? goby with
            {
                Exhausts = [.. stand.Exhausts.Select(end => new ExhaustPipe(Bed + new Vector3(0, 0, stand.Along) + Vector3.Transform(end, Turn(stand.Turned)),
                    end.Y > 3 ? Vector3.UnitY : new Vector3(0, 0.3f, -1)))],
            }
            : goby;

    /// <summary>
    /// The Goby's slots: an engine's place on its transom (the light bay, open: every engine shows as it is on the outboard's bed; it needs
    /// one), its screw, and the space ahead of the console (art/vehicles/goby/build.py): a second bench (its cushion's middle at z 7.6), a case, a chest,
    /// a drum and sacks lashed down on the floor, or a gun's mount with its gunner's seat ahead of its column; and scrap armour.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.TwoStrokeTwin,
            Mount = Bed, Point = Top.At(0, -27), Box = Top.Beside(-1, -21.7f),
            Adapt = OnBed, Fit = (d, engine) => Voiced(Smoking(d, engine), 0, 1200),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The screw's hub on the outboard's gearcase (art/vehicles/goby/boat.py's SCREW), the item drawn there turning and swung with it.
            Mount = Screw, Point = Top.At(0, -30), Box = Top.Beside(-1, -30.1f),
            Adapt = Screwed(1.3f, 0, Helm(Motor - Screw, Swing)),
        },
        new SlotDefinition("foredeck")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, 10), Box = Top.Beside(-1, 10.1f),
            Refuses = Only(Components.GobyBench, Components.GobyTrunk, Components.GobyTurret),
            Adapt = Fitted(
                (Components.GobyBench, [new("madbeep_goby_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-3.6f, 0, 6.1f)) { Clip = Poses.SitTucked, Name = "Front right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(3.6f, 0, 6.1f)) { Clip = Poses.SitTucked, Name = "Front left", Side = 1, Secured = false },
                ]),
                (Components.GobyTrunk, [new("madbeep_goby_cargo.mesh")], null),
                // The gunner sits on the mount's own seat ahead of its column, under the gun (art/vehicles/goby/kits.py's GUN and GUNNER_Z).
                (Components.GobyTurret, [new("madbeep_goby_turret.mesh")],
                [
                    Manning(new SeatDefinition(new Vector3(0, 0, 6.4f)) { Clip = Poses.SitTucked, Name = "Gunner", Secured = false }, new Vector3(0, 9.2f, 2.6f), 0),
                ])),
        },
        // Under the boards behind the bench, either side (the drum over the right one only feeds the engine); one comes stocked, for some 48 km.
        .. Tanked(EngineTier.Light, 1, ("Right tank", new Vector3(-5, 1, -18), Top.At(-5, -18), Top.Beside(-1, -13.3f)),
            ("Left tank", new Vector3(5, 1, -18), Top.At(5, -18), Top.Beside(1, -13.4f))),
        Armoured("goby", Top.At(0, -10), Top.Beside(1, -5), 40),
    ];

    /// <summary>
    /// The Goby's templates: a four for the upgraded fit, a six fully tuned on the fast propeller for the top one; its bench and
    /// crates on the upgraded fit, and a gunboat: a harpoon mkII on the turret mount, the six fully tuned (its generator powers the
    /// harpoon) on the fast propeller, under the scrap plates.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition goby) =>
    [
        Template(goby, Upgraded, UpgradedFit(goby)),
        Template(goby, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(goby, true), ("armour", Components.ScrapPlates),
        ]),
        Template(goby, "transport", [.. UpgradedFit(goby), ("foredeck", Components.GobyBench)]),
        Template(goby, "cargo", [.. UpgradedFit(goby), .. Tanks(goby, true), ("foredeck", Components.GobyTrunk)]),
        Template(goby, "attack",
        [
            .. UpgradedFit(goby), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew),
            ("foredeck", Components.GobyTurret), .. Armed("foredeck", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(2) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition goby) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(goby, false), ("armour", Components.ScrapPlates)];
}
