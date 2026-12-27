using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Foxhound: a plain 2.2 m motorcycle (its physics box 6 by 7 by 20). One forged bar is its backbone, an old bottle strapped on that
    /// its tank, and under it any light engine stands in an open cradle; two wheels of 0.34 m radius 1.44 m apart, the rear one on a swing
    /// arm, driven by a shaft, the front one steering in a fork that turns with it, one headlamp, a sprung saddle for its rider and nothing
    /// else: no inventory. It stands on two wheels only while it is ridden or left on its stand (the framework's balance): it leans into its turns,
    /// and struck or thrown off its line it goes down with its rider and lies there until somebody takes the saddle. Its right side (-x)
    /// takes a sidecar, which makes it a three-wheeler that stands by itself (art/build_foxhound.py makes its meshes). A 75 kg chassis that
    /// needs an engine, forks and tyres (<see cref="FoxhoundSlots"/>: its stock flat twin, forks and all-terrain tyres make it 208 kg,
    /// 14 kW, 100 km/h: the quickest thing on wheels for its power).
    /// </summary>
    static VehicleDefinition Foxhound(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(6, 7, 20),
        Mass = 75,
        DesignLoad = OneRider,
        Health = 220,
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
            new VehiclePart("madbeep_foxhound_body.mesh"),
            // The fork, the headlamp and the bars turn with the front wheel; the fork's legs and the swing arm come with the suspension slot.
            new VehiclePart("madbeep_foxhound_fork.mesh") { Motion = FoxhoundSteer },
        ],
        Wheels = FoxhoundWheels(),
        // The saddle's top at y 1.7, its middle at z -2.5: the riding pose's hips at y 3.3, z -2.7, its hands on the grips and feet on the
        // steps (art/build_poses.py, FOXHOUND_SEAT). Mounted from the left, away from the sidecar.
        Seats = [new SeatDefinition(new Vector3(0, -3.03f, -1.96f)) { Clip = Poses.Handlebars, Name = "Rider", Driver = true, Side = 1, Secured = false }],
        // The headlamp on the fork, ahead of the mouth of its cup at z 8.1 (art/foxhound_bike.py, LAMP).
        Lights = [new VehicleLight(new Vector3(0, 3.4f, 8.4f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A motorcycle's small horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The one thick pipe on the left, behind the rear axle (art/foxhound_bike.py, PIPE_END): the right side is the sidecar's.
        Exhausts = [new ExhaustPipe(new Vector3(2.4f, -3.5f, -9.9f), new Vector3(0, 0.15f, -1))],
        // Over the crankcase, under the tank.
        WreckFire = new Vector3(0, 0, 1),
        WreckFireSize = 7,
        Slots = FoxhoundSlots(),
    };

    /// <summary>
    /// The Foxhound's axles along its length, and its sidecar wheel's place (-x is its right).
    /// </summary>
    const float FoxhoundFront = 7.4f, FoxhoundRear = -7, SidecarX = -11, SidecarZ = -4.5f;

    /// <summary>
    /// The Foxhound's two wheels in line, radius 3.4, the ground 6.5 under its origin with the stock suspension at rest: the front one
    /// steers, the rear one is driven. Their travel is the off-road forks' (the stock ones have 0.6 of it).
    /// </summary>
    static WheelDefinition[] FoxhoundWheels()
    {
        const float radius = 3.4f, travel = 2.5f, rest = 0.4f, ground = -6.5f;
        // The mount over the axle's place at rest by what the stock travel drops it.
        var wheel = new WheelDefinition(new Vector3(0, ground + radius + (1 - rest) * travel * 0.6f, 0), radius)
        {
            Width = 1.3f, Travel = travel, Rest = rest, Frequency = 2, Damping = 0.5f, Mesh = StockTyre, MeshSize = Vector2.One,
        };
        return
        [
            wheel with { Mount = wheel.Mount with { Z = FoxhoundFront }, Steers = true },
            wheel with { Mount = wheel.Mount with { Z = FoxhoundRear }, Driven = true },
        ];
    }

    /// <summary>
    /// How the fork and what it carries turn with the front wheel: raked as the steering head is (art/foxhound_bike.py), but about the line
    /// through the wheel's middle, half a unit ahead of the head's. The wheel is drawn turning about its own middle: so it stays between the legs.
    /// </summary>
    static readonly PartMotion FoxhoundSteer = new(PartInput.Steer)
    {
        Pivot = new Vector3(0, -3.1f, FoxhoundFront), Axis = Vector3.Normalize(new Vector3(0, 2.9f, -0.77f)), Turn = 0.6f,
    };

    /// <summary>
    /// The Foxhound's <paramref name="forks"/>: the fork's legs with the mudguard, and the swing arm on its pins behind the seat tubes
    /// (art/foxhound_bike.py, ARM_PIN).
    /// </summary>
    static ComponentDefinition FoxhoundForks(ComponentDefinition forks) => Components.OnForks(forks, "foxhound", FoxhoundSteer, new Vector3(0, -3.76f, -3.55f), 3.45f);

    /// <summary>
    /// Where the engines stand in the frame: the middle of the bearers' top (art/foxhound_bike.py).
    /// </summary>
    static readonly Vector3 FoxhoundBearers = new(0, -4.4f, 1.6f);

    /// <summary>
    /// How large each engine is drawn in the frame and how far off <see cref="FoxhoundBearers"/> (up, ahead); art/foxhound_bike.py's ENGINES has
    /// the same figures. The flat twin stands there in its full size. The others are drawn smaller than they lie on the ground, by as much as
    /// the backbone over them, the front wheel in its turns and the rider's shins ask for.
    /// </summary>
    static readonly (ComponentDefinition Engine, float Size, float Up, float Ahead)[] FoxhoundEngines =
    [
        (Components.FlatTwin, 1, 0, 0),
        (Components.RattlerSingle, 0.66f, 0, 0.1f),
        (Components.TwoStrokeTwin, 0.69f, 0, 0.1f),
        (Components.InlineFour, 0.74f, 0, -0.5f),
        (Components.ThumperSingle, 0.66f, 0, -1.2f),
        (Components.FlatFour, 0.7f, 1.1f, 0.1f),
        (Components.Six, 0.56f, 1.05f, -0.15f),
    ];

    /// <summary>
    /// An engine in the Foxhound's frame: its own model, with the links, the pipes and the shaft that join it to the machine.
    /// </summary>
    static ComponentDefinition FoxhoundEngine(ComponentDefinition engine)
    {
        var (_, size, up, ahead) = FoxhoundEngines.First(e => e.Engine.Id == engine.Id);
        return engine with
        {
            Parts =
            [
                new VehiclePart(engine.Mesh!) { Offset = new Vector3(0, up, ahead), Scale = size },
                new VehiclePart(engine.Mesh!.Replace("engine", "foxhound_pipe")) { Offset = -FoxhoundBearers },
            ],
        };
    }

    /// <summary>
    /// The Foxhound's slots: its engine (the light bay, <see cref="FoxhoundEngines"/>), its forks and its tyres, all three needed, and its
    /// right side, which takes a sidecar, each on the same chassis with a third wheel (<see cref="Sidecar"/>): a plank tub for a passenger;
    /// one under old plate with a gun's post behind its gunner; or a box under a lashed hide. Their riders get out to the right of the
    /// sidecar's wheel. Nobody on it is protected, whatever it carries.
    /// </summary>
    static SlotDefinition[] FoxhoundSlots()
    {
        var chassis = new VehiclePart("madbeep_foxhound_sidecar.mesh");
        var exit = new Vector3(SidecarX - 7, -6, -2);
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.FlatTwin,
                Mount = FoxhoundBearers, Point = OnTop("foxhound", 0, 1), Box = Beside("foxhound", 1, 1),
                Adapt = FoxhoundEngine,
                Fit = (d, _) => Voiced(d, 0, 1100),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("foxhound", 1.5f, -3), Box = Beside("foxhound", 1, -3) },
            // On the frame between the saddle and the steering head.
            .. Tanked(EngineTier.Light, ("Fuel tank", new Vector3(0, 2.5f, 2.5f), OnTop("foxhound", 0.5f, 2.5f), Beside("foxhound", -1, 2.5f))),
            new SlotDefinition("suspension")
            {
                Name = "Suspension", Kind = Components.Suspension, Width = 4, Height = 3, Required = true, Stock = Components.StockForks,
                Point = OnTop("foxhound", 0, 8), Box = Beside("foxhound", -1, 8), Empty = SlotDefinition.NoWheels, Adapt = FoxhoundForks,
            },
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 4, Height = 2, Required = true, Stock = Components.BikeAllTerrainTyres,
                Mount = new Vector3(0, -3, FoxhoundRear), Point = OnTop("foxhound", 0, -8), Box = Beside("foxhound", -1, -8), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("sidecar")
            {
                Name = "Sidecar", Kind = Components.Sidecar, Width = 8, Height = 6, Point = OnTop("foxhound", -2.5f, -2), Box = Beside("foxhound", -1, -1.6f),
                Adapt = Fitted(
                    // On the tub's cushion (its top at y -0.9), the feet on boards at y -2.9 under the hide.
                    (Components.PassengerSidecar, [chassis, new("madbeep_foxhound_tub.mesh")],
                        [new SeatDefinition(new Vector3(-7, -5.4f, -6)) { Clip = Poses.SitLow, Name = "Passenger", Side = -1, Secured = false, Exit = exit }]),
                    // The gunner sits lower, the feet on the tub's floor (y -3.4): the head's top at y 8.5 stays under the machine guns' barrels
                    // all round, their trunnions 3.5 over the mount's foot behind the seat. The game's turrets stand on that foot on their own legs.
                    (Components.GunSidecar, [chassis, new("madbeep_foxhound_gun.mesh")],
                        [Manning(new SeatDefinition(new Vector3(-7, -5.9f, -3.4f)) { Clip = Poses.SitLowTucked, Name = "Gunner", Side = -1, Secured = false, Exit = exit },
                            new Vector3(-7, 5.8f, -6.9f), 0)]),
                    (Components.CargoSidecar, [chassis, new("madbeep_foxhound_cargo.mesh")], null)),
                // The leg its wheel stands on slides straight down out of the chassis with the wheel.
                AdaptBeside = (kit, installed) => kit with
                {
                    Parts =
                    [
                        .. kit.Parts ?? [],
                        new VehiclePart("madbeep_foxhound_axle.mesh") { Offset = new Vector3(0, -Components.ForkDrop(installed.GetValueOrDefault("suspension")), 0) },
                    ],
                },
                Fit = (d, _) => Sidecar(d),
            },
            // The scrap armour's plate over the front wheel is bolted to the mudguard: it goes wherever the fork's legs are.
            Armoured("foxhound", OnTop("foxhound", 0, 4), Beside("foxhound", 1, 4), 25) with
            {
                AdaptBeside = (kit, installed) => kit.Parts is { Count: > 0 } parts && installed.GetValueOrDefault("suspension") is { } forks
                    ? kit with { Parts = [.. parts, FoxhoundForks(forks).Parts![0] with { Mesh = "madbeep_foxhound_armour_scrap_fork.mesh" }] }
                    : kit,
            },
        ];
    }

    /// <summary>
    /// The Foxhound with a sidecar: no longer balanced by its rider but standing on three wheels, the third beside and a little ahead
    /// of the rear one and driven with it (which keeps the drive from pulling it round), its box on the right
    /// and the centre of mass moved toward it and down. The weight is shared as it stands: most on the rear wheel, the least on
    /// the sidecar's. A wider body drags more. Without its tyres or forks (no wheels) it is the same body lying on its frame and
    /// the sidecar's box.
    /// </summary>
    static VehicleDefinition Sidecar(VehicleDefinition d) => d with
    {
        Balance = null,
        // Its mass over the whole rig's width, from the bike's left side to the sidecar's wheel: with the motorcycle's narrow one its own
        // tyres throw it about.
        MassSize = new Vector3(16, 7, 20),
        CentreOfMass = new Vector3(-3, -2.3f, -1.5f),
        Drag = d.Drag * 1.6f,
        Boxes = [.. d.Boxes, new BodyBox(new Vector3(-8, -1.4f, -1), new Vector3(8, 4.4f, 18))],
        Wheels = d.Wheels.Count < 2 ? d.Wheels :
        [
            d.Wheels[0],
            d.Wheels[1] with { Share = 1.6f },
            d.Wheels[1] with { Mount = d.Wheels[1].Mount with { X = SidecarX, Z = SidecarZ } },
        ],
    };

    /// <summary>
    /// The Foxhound's templates: the four for the upgraded fit (its off-road tires' drag wants the power), the aero flat-four on an
    /// overdrive box for the top one; its passenger and cargo sidecars on the upgraded fit, and the gun sidecar with a crossbow mkII (no
    /// electricity) on the four fully tuned for its weight, under the scrap plates.
    /// </summary>
    static VehicleTemplate[] FoxhoundTemplates(VehicleDefinition foxhound) =>
    [
        Template(foxhound, Upgraded, FoxhoundUpgraded(foxhound)),
        Template(foxhound, Max,
        [
            .. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(foxhound, true),
            ("suspension", Components.LongForks), ("tyres", Components.BikeOffRoadTyres), ("armour", Components.ScrapPlates),
        ]),
        Template(foxhound, "sidecar", [.. FoxhoundUpgraded(foxhound), ("sidecar", Components.PassengerSidecar)]),
        Template(foxhound, "cargo", [.. FoxhoundUpgraded(foxhound), ("sidecar", Components.CargoSidecar)]),
        Template(foxhound, "attack",
        [
            .. FoxhoundUpgraded(foxhound), .. Engine("engine", Components.InlineFour, FullTune(EngineTier.Light)), ("armour", Components.ScrapPlates),
            ("sidecar", Components.GunSidecar), .. Armed("sidecar", Components.MountedCrossbowMk2),
        ]) with { Cargo = Regulars(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> FoxhoundUpgraded(VehicleDefinition foxhound) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(foxhound, false), ("suspension", Components.OffRoadForks),
        ("tyres", Components.BikeOffRoadTyres),
    ];
}
