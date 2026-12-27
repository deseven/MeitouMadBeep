using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Bones: a 2.2 m motorcycle hunters build on a beast's skeleton (its physics box 6 by 7 by 20), the lightest thing on wheels. The
    /// backbone is its frame, from the horned skull with the one headlamp to a raised tail; ribs and two long boughs hold the engine under it
    /// (art/build_bones.py makes its meshes). Two wheels of 0.34 m radius 1.44 m apart, the rear one driven by a shaft, the front one steering
    /// in a fork that turns with it, a saddle for its rider and nothing else: no inventory, nothing beside it. It stands on two wheels only
    /// while it is ridden or left on its stand (the framework's balance): it leans into its turns, and struck or thrown off its line it goes
    /// down with its rider and lies there until somebody takes the saddle. The chassis needs an engine, forks and tyres
    /// (<see cref="BonesSlots"/>).
    /// </summary>
    static VehicleDefinition Bones(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(6, 7, 20),
        // Bone, poles and hide weigh little: with the stock parts 170 kg.
        Mass = 37,
        DesignLoad = OneRider,
        // Bone and hide break sooner than iron.
        Health = 180,
        CentreOfMass = new Vector3(0, -1.5f, -0.5f),
        Power = VehiclePower.Engine(0),
        // A rider's air drag on a bare frame (about 0.6 m²): flat out it runs to its gearbox's redline, 100 km/h on the flat twin.
        Drag = 0.036f,
        Resistance = 0.036f,
        // Its largest lean has to stay over the one a driver corners at (0.5 g, about 27 degrees): don't lower the default.
        Balance = new BalanceDefinition(),
        Impacts = Impacts,
        Parts =
        [
            new VehiclePart("madbeep_bones_body.mesh"),
            // The fork, the front mudguard, the headlamp and the bars turn with the front wheel. What goes down with the wheels comes with the forks (BonesForks).
            new VehiclePart("madbeep_bones_fork.mesh") { Motion = BonesSteer },
        ],
        Wheels = BonesWheels(),
        // The riding pose's hips over the pelt, its hands on the grips and its feet on the pegs (art/build_bones.py, GRIP and PEG); far enough
        // back that the shins clear a flat engine's cylinders. Mounted from the left.
        Seats = [new SeatDefinition(new Vector3(0, -3.03f, -2.66f)) { Clip = Poses.Handlebars, Name = "Rider", Driver = true, Side = 1, Secured = false }],
        // The headlamp in the skull's forehead, just before its guard (art/build_bones.py, LAMP).
        Lights = [new VehicleLight(new Vector3(0, 5.2f, 8.05f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A motorcycle's small horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The mouth of the one long pipe, low on the right (art/build_bones.py, EXHAUST_END).
        Exhausts = [BonesExhaust(-1)],
        // Over the crankcase, under the tank.
        WreckFire = new Vector3(0, 0, 1),
        WreckFireSize = 7,
        Slots = BonesSlots(),
    };

    /// <summary>
    /// The Bones's axles along its length.
    /// </summary>
    const float BonesFront = 7.4f, BonesRear = -7;

    /// <summary>
    /// The Bones's two wheels in line, radius 3.4, the ground 6.5 under its origin with the stock suspension at rest: the front one
    /// steers, the rear one is driven. Their travel is the off-road forks' (the stock ones have 0.6 of it).
    /// </summary>
    static WheelDefinition[] BonesWheels()
    {
        const float radius = 3.4f, travel = 2.5f, rest = 0.4f, ground = -6.5f;
        // The mount over the axle's place at rest by what the stock travel drops it.
        var wheel = new WheelDefinition(new Vector3(0, ground + radius + (1 - rest) * travel * 0.6f, 0), radius)
        {
            Width = 1.3f, Travel = travel, Rest = rest, Frequency = 2, Damping = 0.5f, Mesh = StockTyre, MeshSize = Vector2.One,
        };
        return
        [
            wheel with { Mount = wheel.Mount with { Z = BonesFront }, Steers = true },
            wheel with { Mount = wheel.Mount with { Z = BonesRear }, Driven = true },
        ];
    }

    /// <summary>
    /// How the fork and what it carries turn with the front wheel: about the steering head's raked line (art/build_bones.py:
    /// through y 0.85, z 5.84 and y 3.75, z 5.07), which passes half a unit behind the axle.
    /// </summary>
    static readonly PartMotion BonesSteer = new(PartInput.Steer)
    {
        Pivot = new Vector3(0, 2.3f, 5.455f), Axis = Vector3.Normalize(new Vector3(0, 2.9f, -0.77f)), Turn = 0.6f,
    };

    /// <summary>
    /// The Bones's exhaust: a single flared mouth behind the hub, on the right (<paramref name="side"/> -1) or on the left (1).
    /// </summary>
    static ExhaustPipe BonesExhaust(int side) => new(new Vector3(side * 2.95f, -4.1f, -9), Vector3.Normalize(new Vector3(0, 0.1f, -1))) { Scale = 0.7f };

    /// <summary>
    /// The forks as the Bones has them: the forelegs' shanks slide out of their hide sleeves, the hind legs' shins swing about the knees
    /// (art/build_bones.py, KNEE).
    /// </summary>
    static ComponentDefinition BonesForks(ComponentDefinition forks) => Components.OnForks(forks, "bones", BonesSteer, new Vector3(0, -3.45f, -3.4f), 3.6f);

    /// <summary>
    /// The top of the two cross poles the Bones's engines stand on.
    /// </summary>
    static readonly Vector3 BonesBearers = new(0, -4.4f, 0);

    /// <summary>
    /// How large each engine is drawn between the ribs, how far up and ahead of <see cref="BonesBearers"/>, whether it is turned about, and the
    /// mesh of what joins it to the frame, its exhaust and its drive (art/build_bones.py, ENGINES). The flat twin is what the frame was built
    /// round; the others are drawn smaller than they lie on the ground, by as much as the backbone over them, the front wheel in its turns and
    /// the rider's shins ask for. The flat aircraft engines lie on blocks, over the rider's toes, with the propeller's flange to the gearbox.
    /// </summary>
    static readonly (ComponentDefinition Engine, float Size, float Up, float Ahead, bool Turned, string Fitting)[] BonesEngines =
    [
        (Components.FlatTwin, 1, 0, 1.4f, false, "madbeep_bones_fitting_flattwin.mesh"),
        (Components.RattlerSingle, 0.7f, 0, 1.5f, false, "madbeep_bones_fitting_rattler.mesh"),
        (Components.TwoStrokeTwin, 0.63f, 0, 1.5f, false, "madbeep_bones_fitting_twin2.mesh"),
        (Components.ThumperSingle, 0.62f, 0, 0.35f, false, "madbeep_bones_fitting_thumper.mesh"),
        (Components.InlineFour, 0.8f, 0, 0.75f, false, "madbeep_bones_fitting_four.mesh"),
        (Components.FlatFour, 0.7f, 0.75f, 0.87f, true, "madbeep_bones_fitting_flat4.mesh"),
        (Components.Six, 0.6f, 0.98f, 0.75f, true, "madbeep_bones_fitting_six.mesh"),
    ];

    static ComponentDefinition BonesEngine(ComponentDefinition engine)
    {
        var (_, size, up, ahead, turned, fitting) = BonesEngines.First(e => e.Engine.Id == engine.Id);
        return engine with
        {
            Parts =
            [
                new VehiclePart(engine.Mesh!)
                {
                    Offset = new Vector3(0, up, ahead), Scale = size, Rotation = turned ? Quaternion.CreateFromAxisAngle(Vector3.UnitY, float.Pi) : Quaternion.Identity,
                },
                new VehiclePart(fitting) { Offset = -BonesBearers },
            ],
        };
    }

    /// <summary>
    /// The Bones's slots: its engine (the light bay, <see cref="BonesEngines"/>), its forks and its tyres, all three needed, its tank and the
    /// scrap armour.
    /// </summary>
    static SlotDefinition[] BonesSlots()
    {
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.FlatTwin,
                Mount = BonesBearers, Point = OnTop("bones", 3, 1.2f), Box = Beside("bones", 1, 1),
                Adapt = BonesEngine,
                // The thumper's own pipe comes out on the left.
                Fit = (d, engine) => Voiced(d, 0, 1100) with { Exhausts = engine.Id == Components.ThumperSingle.Id ? [BonesExhaust(1)] : d.Exhausts },
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("bones", 1.5f, -3), Box = Beside("bones", 1, -3) },
            // The hide under the neck.
            .. Tanked(EngineTier.Light, ("Fuel tank", new Vector3(0, 2.5f, 2.5f), OnTop("bones", 0.5f, 2.5f), Beside("bones", -1, 2.5f))),
            new SlotDefinition("suspension")
            {
                Name = "Suspension", Kind = Components.Suspension, Width = 4, Height = 3, Required = true, Stock = Components.StockForks,
                Point = OnTop("bones", 0, 8), Box = Beside("bones", -1, 8), Empty = SlotDefinition.NoWheels,
                Adapt = BonesForks,
            },
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 4, Height = 2, Required = true, Stock = Components.BikeAllTerrainTyres,
                Mount = new Vector3(0, -3, BonesRear), Point = OnTop("bones", 0, -8), Box = Beside("bones", -1, -8), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            // A hide laced between two ribs before each leg; the shoulder blades beside the front wheel are lashed to the fork's shanks: they turn and
            // go down with them, and there are none without a fork.
            Armoured("bones", OnTop("bones", 3.3f, 3.3f), Beside("bones", 1, 4), 25) with
            {
                AdaptBeside = (kit, installed) => kit.Parts is { Count: > 0 } parts && installed.GetValueOrDefault("suspension") is { } forks
                    ? kit with { Parts = [.. parts, BonesForks(forks).Parts![0] with { Mesh = "madbeep_bones_armour_scrap_fork.mesh" }] }
                    : kit,
            },
        ];
    }

    /// <summary>
    /// The Bones's templates: the four for the upgraded fit (its off-road tires' drag wants the power), the aero flat-four on an
    /// overdrive box, under the scrap plates, for the top one.
    /// </summary>
    static VehicleTemplate[] BonesTemplates(VehicleDefinition bones) =>
    [
        Template(bones, Upgraded, BonesUpgraded(bones)),
        Template(bones, Max,
        [
            .. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(bones, true),
            ("suspension", Components.LongForks), ("tyres", Components.BikeOffRoadTyres), ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> BonesUpgraded(VehicleDefinition bones) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(bones, false), ("suspension", Components.OffRoadForks),
        ("tyres", Components.BikeOffRoadTyres),
    ];
}
