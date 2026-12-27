using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Scabbard: the armourers' heavy motorcycle, 2.8 m long and low, on two fat wheels of 0.35 m radius 1.82 m apart. One long flat bar
    /// in bone lacquer, straight and then swept up behind like a blade in its scabbard, is its backbone: the engine stands under it in a
    /// cradle, whichever it is, the tank and the saddle lie on it, the fork turns in its front end. The rear wheel is driven by a shaft, the
    /// front one steers. No inventory of its own. It stands on two wheels only while it is ridden or left on its stand (the framework's
    /// balance): it leans into its turns, and struck or thrown off its line it goes down with its rider and lies there until somebody takes
    /// the saddle. Either side takes a sidecar, or both do (<see cref="ScabbardSide"/>), and then it stands by itself
    /// (art/build_scabbard.py makes its meshes).
    /// </summary>
    static VehicleDefinition Scabbard(string id, string name) => new(id)
    {
        Name = name,
        // The wheels reach 1.5 further ahead and as much behind.
        Size = new Vector3(6, 7, 22),
        // 300 kg with its stock parts (133 kg).
        Mass = 167,
        DesignLoad = OneRider,
        Health = 400,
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
            new VehiclePart("madbeep_scabbard_body.mesh"),
            // The fork, the headlamp and the bars turn about the raked pin, the front guard as the wheel under it does.
            new VehiclePart("madbeep_scabbard_fork.mesh") { Motion = ScabbardSteer },
            new VehiclePart("madbeep_scabbard_guard.mesh") { Motion = ScabbardGuardSteer },
        ],
        Wheels = ScabbardWheels(),
        // In the bar's hollow, the hips 4.5 over the seat's point: the pose lays the palms on GRIP and the soles on PEG of
        // art/scabbard_kit.py, which move with it. Mounted from the left.
        Seats = [new SeatDefinition(new Vector3(0, -2.2f, -3.9f)) { Clip = Poses.Handlebars, Name = "Rider", Driver = true, Side = 1, Secured = false }],
        // The headlamp on the fork (art/scabbard_kit.py, LAMP).
        Lights = [new VehicleLight(new Vector3(0, 4.4f, 10.4f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A motorcycle's small horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The two low silencers' mouths before the rear axle (art/scabbard_kit.py, PIPE_END).
        Exhausts = Pair(2.35f, -4.4f, -7.2f, new Vector3(0, 0.1f, -1), 0.7f),
        // On the engine, before the rider's knees.
        WreckFire = new Vector3(0, 0, 2),
        WreckFireSize = 7,
        Slots = ScabbardSlots(),
    };

    /// <summary>
    /// The Scabbard's axles along its length, and how far out and back a sidecar's wheel stands.
    /// </summary>
    const float ScabbardFront = 9.35f, ScabbardRear = -8.8f, ScabbardSidecarX = 11.2f, ScabbardSidecarZ = -8.3f;

    /// <summary>
    /// The Scabbard's two wheels in line, radius 3.5 and fat, the ground 6.5 under its origin with the stock suspension at rest: the front one
    /// steers, the rear one is driven. Their travel is the off-road forks' (the stock ones have 0.6 of it).
    /// </summary>
    static WheelDefinition[] ScabbardWheels()
    {
        const float radius = 3.5f, travel = 2.5f, rest = 0.4f, ground = -6.5f;
        // The mount over the axle's place at rest by what the stock travel drops it.
        var wheel = new WheelDefinition(new Vector3(0, ground + radius + (1 - rest) * travel * 0.6f, 0), radius)
        {
            Width = 2.2f, Travel = travel, Rest = rest, Frequency = 2, Damping = 0.5f, Mesh = StockTyre, MeshSize = Vector2.One,
        };
        return
        [
            wheel with { Mount = wheel.Mount with { Z = ScabbardFront }, Steers = true },
            wheel with { Mount = wheel.Mount with { Z = ScabbardRear }, Driven = true },
        ];
    }

    /// <summary>
    /// How the fork and what it carries turn with the front wheel: about the pin through the bar's front end, raked by 18.7 degrees
    /// (art/scabbard_kit.py, steer), which passes 0.3 behind the axle.
    /// </summary>
    static readonly PartMotion ScabbardSteer = new(PartInput.Steer)
    {
        Pivot = new Vector3(0, 2.3f, 7.259f), Axis = Vector3.Normalize(new Vector3(0, 1, -0.338f)), Turn = 0.6f,
    };

    /// <summary>
    /// How what covers the front wheel turns: upright about the wheel's own middle, as the tyre is drawn.
    /// </summary>
    static readonly PartMotion ScabbardGuardSteer = new(PartInput.Steer) { Pivot = new Vector3(0, -3, ScabbardFront), Turn = ScabbardSteer.Turn };

    /// <summary>
    /// Where each engine of the light bay stands on the cradle's two bearers, as it is: how far aside and ahead of the slot's mount, turned
    /// round or not, at which size. The flat ones are low enough to lie before the rider's feet; the tall ones have to leave the bar, the
    /// feet and the turned front wheel free, which the thumper and the six do only a little smaller. The thumper's tail lies where the
    /// others have their gearbox.
    /// </summary>
    static ComponentDefinition ScabbardEngine(ComponentDefinition engine, Vector3 mount)
    {
        bool longest = engine.Id == Components.ThumperSingle.Id;
        var (x, z, turned, scale) = engine.Id switch
        {
            _ when engine.Id == Components.FlatTwin.Id => (0f, 1.4f, false, 1f),
            _ when engine.Id == Components.FlatFour.Id => (0, 0.4f, false, 1),
            _ when engine.Id == Components.Six.Id => (0, 0.6f, false, 0.82f),
            _ when longest => (0.2f, -1, true, 0.8f),
            _ when engine.Id == Components.RattlerSingle.Id => (0, 0, true, 0.97f),
            _ => (0, 0, true, 1),
        };
        var stood = new VehiclePart(engine.Mesh!)
        {
            Offset = new Vector3(x, 0, z), Scale = scale, Rotation = turned ? Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI) : Quaternion.Identity,
        };
        return engine with { Parts = longest ? [stood] : [stood, new VehiclePart("madbeep_scabbard_gears.mesh") { Offset = -mount }] };
    }

    /// <summary>
    /// The Scabbard's slots: its engine, its forks and its tyres, all three needed, its armour, and a sidecar for either side.
    /// </summary>
    static SlotDefinition[] ScabbardSlots()
    {
        // The top of the cradle's bearers (art/scabbard_kit.py, BASE).
        var engine = new Vector3(0, -5.1f, 1);
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.FlatTwin,
                Mount = engine, Point = OnTop("scabbard", -2, 2.5f), Box = Beside("scabbard", -1, 3),
                Adapt = kit => ScabbardEngine(kit, engine),
                Fit = (d, _) => Voiced(d, 0, 1100),
            },
            Components.GearboxBay(EngineTier.Light, Components.StockGearbox(EngineTier.Light)) with { Point = OnTop("scabbard", 0.6f, -2.9f), Box = Beside("scabbard", 1, -5.5f) },
            // Over the bar, before the saddle.
            .. Tanked(EngineTier.Light, ("Fuel tank", new Vector3(0, 2, 0.3f), OnTop("scabbard", 0, 0.3f), Beside("scabbard", 1, 2.5f))),
            new SlotDefinition("suspension")
            {
                Name = "Suspension", Kind = Components.Suspension, Width = 4, Height = 3, Required = true, Stock = Components.StockForks,
                Point = OnTop("scabbard", 0, 8.6f), Box = Beside("scabbard", 1, 8.6f), Empty = SlotDefinition.NoWheels,
                // The swing arm's pivot (art/build_scabbard.py, PIVOT) and its length to the axle.
                Adapt = kit => Components.OnForks(kit, "scabbard", ScabbardSteer, new Vector3(0, -2.75f, -3.9f), 4.9f),
            },
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 4, Height = 2, Required = true, Stock = Components.BikeAllTerrainTyres,
                Mount = new Vector3(0, -3, ScabbardRear), Point = OnTop("scabbard", 0, -8.8f), Box = Beside("scabbard", -1, -8.8f), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            ScabbardSide("sidecar", "Sidecar", -1),
            ScabbardSide("sidecar-left", "Left sidecar", 1),
            // What the armour has over the front wheel turns with it.
            Armoured("scabbard", OnTop("scabbard", 0, 11.2f), Beside("scabbard", -1, 11.2f), 30, 70) is var armour ? armour with
            {
                Adapt = kit => armour.Adapt!(kit) is { Parts: { Count: > 0 } parts } fitted
                    ? fitted with { Parts = [.. parts, new VehiclePart(parts[0].Mesh.Replace(".mesh", "_fork.mesh")) { Motion = ScabbardGuardSteer }] }
                    : kit,
            } : null!,
        ];
    }

    /// <summary>
    /// The slot of the sidecar on <paramref name="side"/> (-1 the right, 1 the left; the left one's meshes are the right one's mirrored, <c>_left</c>): one
    /// chassis with a tub for a passenger, one for a gunner or a chest, and an axle that goes down with the wheels. Nobody in one is protected.
    /// </summary>
    static SlotDefinition ScabbardSide(string id, string name, int side)
    {
        string end = side > 0 ? "_left.mesh" : ".mesh";
        var chassis = new VehiclePart("madbeep_scabbard_sidecar" + end);
        var exit = new Vector3(side * 18, -6, -2);
        return new SlotDefinition(id)
        {
            Name = name, Kind = Components.Sidecar, Width = 8, Height = 6, Point = OnTop("scabbard", side * 2.5f, -2), Box = Beside("scabbard", side, -1.5f),
            AdaptBeside = (kit, installed) => kit with
            {
                Parts = [.. kit.Parts ?? [], new VehiclePart("madbeep_scabbard_axle" + end) { Offset = new Vector3(0, -Components.ForkDrop(installed.GetValueOrDefault("suspension")), 0) }],
            },
            Adapt = Fitted(
                // The low pose on the tub's cushion, its soles 2.6 over the seat's point on the floor, its shins under the nose.
                (Components.ScabbardSidecar, [chassis, new("madbeep_scabbard_tub" + end)],
                    [new SeatDefinition(new Vector3(side * 6.9f, -7, -6)) { Clip = Poses.SitLow, Name = side > 0 ? "Left passenger" : "Right passenger", Side = side, Secured = false, Exit = exit }]),
                // As deep in the tub, the legs drawn in behind the shield, for a machine gun's barrel to pass over the head; the gun's post stands in the
                // outer corner behind, for it to pass the rider's shoulder too.
                (Components.ScabbardGunSidecar, [chassis, new("madbeep_scabbard_gun" + end)],
                    [Manning(new SeatDefinition(new Vector3(side * 6.9f, -7, -4.8f)) { Clip = Poses.SitLowTucked, Name = side > 0 ? "Left gunner" : "Right gunner", Side = side, Secured = false, Exit = exit },
                        new Vector3(side * 8.6f, 5.8f, -7.3f), 0)]),
                (Components.ScabbardCargoSidecar, [chassis, new("madbeep_scabbard_cargo" + end)], null)),
            Fit = (d, _) => ScabbardRig(d, side),
        };
    }

    /// <summary>
    /// The Scabbard with a sidecar on <paramref name="side"/> (after the other one's, if it has both): no longer balanced by its rider but standing on
    /// three wheels, or four, the sidecar's a little ahead of the rear one and driven with it (which keeps the drive from pulling it round), its
    /// box beside the frame and the centre of mass moved toward it and down (between the two it is back in the middle). A wider body drags
    /// more. Without its tyres or forks (no wheels) it is the same body lying on its frame and the sidecar's box.
    /// </summary>
    static VehicleDefinition ScabbardRig(VehicleDefinition d, int side)
    {
        bool second = d.Balance is null;
        return d with
        {
            Balance = null,
            // Its mass over the whole rig's width: with the motorcycle's narrow one its own tyres throw it about.
            MassSize = new Vector3(second ? 25 : 16, 7, 22),
            CentreOfMass = new Vector3(second ? 0 : side * 3, -2.3f, -1.5f),
            Drag = d.Drag * (second ? 1.35f : 1.6f),
            Boxes = [.. d.Boxes, new BodyBox(new Vector3(side * 7, -2.6f, -1.6f), new Vector3(6, 4.4f, 12.5f))],
            Wheels = d.Wheels.Count < 2 ? d.Wheels :
            [
                d.Wheels[0],
                d.Wheels[1] with { Share = 1.6f },
                .. d.Wheels.Skip(2),
                d.Wheels[1] with { Share = 1, Mount = d.Wheels[1].Mount with { X = side * ScabbardSidecarX, Z = ScabbardSidecarZ }, Mirrored = side > 0 },
            ],
        };
    }

    /// <summary>
    /// The Scabbard's templates: the common line (the four for the upgraded fit, as the off-road tires' drag wants its power), then on the upgraded fit a pair of
    /// each sidecar: two passengers, two chests, or two guns, which are crossbows mkII (no electricity) on the four fully tuned for their weight.
    /// </summary>
    static VehicleTemplate[] ScabbardTemplates(VehicleDefinition scabbard) =>
    [
        Template(scabbard, Upgraded, ScabbardUpgraded(scabbard)),
        Template(scabbard, Max,
        [
            .. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light)), ("gearbox", Components.LightOverdriveGearbox), .. Tanks(scabbard, true),
            ("suspension", Components.LongForks), ("tyres", Components.BikeOffRoadTyres), ("armour", Components.ArmourPlates),
        ]),
        Template(scabbard, "sidecar", [.. ScabbardUpgraded(scabbard), ("sidecar", Components.ScabbardSidecar), ("sidecar-left", Components.ScabbardSidecar)]),
        Template(scabbard, "cargo", [.. ScabbardUpgraded(scabbard), ("sidecar", Components.ScabbardCargoSidecar), ("sidecar-left", Components.ScabbardCargoSidecar)]),
        Template(scabbard, "attack",
        [
            .. ScabbardUpgraded(scabbard), .. Engine("engine", Components.InlineFour, FullTune(EngineTier.Light)), ("armour", Components.ArmourPlates),
            ("sidecar", Components.ScabbardGunSidecar), .. Armed("sidecar", Components.MountedCrossbowMk2),
            ("sidecar-left", Components.ScabbardGunSidecar), .. Armed("sidecar-left", Components.MountedCrossbowMk2),
        ]) with { Cargo = Regulars(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> ScabbardUpgraded(VehicleDefinition scabbard) =>
    [
        .. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(scabbard, false), ("suspension", Components.OffRoadForks),
        ("tyres", Components.BikeOffRoadTyres), ("armour", Components.ScrapPlates),
    ];
}
