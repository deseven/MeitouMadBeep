using Meitou.Modding;
using System.Numerics;
using VehicleFramework.Vehicles;
using VehicleFramework;

namespace MadBeep;

/// <summary>
/// The test vehicles: the Rat (a two-seat buggy with an engine and an attachment bay), the Geep (a one-seat scout), the Puma (a muscle
/// pickup with an attachment bed), the Mule (a medium truck whose frame takes an attachment), the Hog (an assault half-track that can
/// be put on full tracks), the Foxhound (a motorcycle that takes a sidecar), the Cart (a hand cart, pushed
/// by whoever walks behind its bar), the Rickshaw (a carriage pulled by up to four), the Kayak, the Dromedary (the land barge), the Pelican (the landing craft), the Goby (a fast skiff), the Cod (a
/// sampan with an attachment bay), the Dogfish (a corvette with two attachment points), the Dugong (a carrier barge), the Fly (a
/// one-seat helicopter), the Firefly (a utility helicopter with three attachment points) and the Cicada (an airship with an open deck). The framework's <c>vehicle-spawn</c> and
/// <c>vehicle-recover</c> spawn and move them.
/// </summary>
public sealed partial class MadBeepMod : IMod
{
    public const string RatId = "madbeep-rat", CartId = "madbeep-cart", KayakId = "madbeep-kayak", DromedaryId = "madbeep-dromedary",
        PelicanId = "madbeep-pelican", GeepId = "madbeep-geep", PumaId = "madbeep-puma", MuleId = "madbeep-mule", GobyId = "madbeep-goby",
        CodId = "madbeep-cod", DogfishId = "madbeep-dogfish", DugongId = "madbeep-dugong", FlyId = "madbeep-fly",
        FireflyId = "madbeep-firefly", RickshawId = "madbeep-rickshaw", CicadaId = "madbeep-cicada", HogId = "madbeep-hog",
        FoxhoundId = "madbeep-foxhound";

    /// <summary>
    /// The Mounted Crossbow mkII (the game's BUILDING; it needs no power).
    /// </summary>
    const string CrossbowTurret = "2887-gamedata.base";

    /// <summary>
    /// How the Rat and the Geep hit characters: for 1000 kg at 10 m/s, 120 blunt and 15 cut (the frame's scrap edges), over two body parts;
    /// the Rat's 820 kg at 15 m/s gives about the same.
    /// </summary>
    static readonly CharacterImpacts Impacts = new() { Blunt = 120, Cut = 15 };

    /// <summary>
    /// An attachment's seat, and a turret with its gunner's seat (kg).
    /// </summary>
    const float SeatMass = 20, TurretMass = 50;

    /// <summary>
    /// The rolling resistance a hand-pulled vehicle's wheels are capped at on any ground (big narrow wheels roll easier than a car's).
    /// </summary>
    const float MaxRolling = 0.07f;

    /// <summary>
    /// The load the cars' springs and brakes are set for (kg): a driver with their gear.
    /// </summary>
    const float OneRider = 100;

    /// <summary>
    /// The ground vehicles' drive axles: black rods 5 cm thick from the differentials' middles to the wheels (art/make_assets.py); each
    /// vehicle sets their height to its differentials' (the driveshaft and differentials are in its body or suspension mesh).
    /// </summary>
    static readonly DrivetrainDefinition Drivetrain = new("madbeep_drivetrain_rod.mesh");

    public void Initialize(ModContext c)
    {
        c.AddTranslations("MadBeep");
        var vehicles = c.Dependency<VehicleFrameworkMod>(VehicleFrameworkMod.Id)
            ?? throw new InvalidOperationException("Meitou Vehicle Framework (VehicleFramework) is not loaded.");
        Add(Rat(RatId, "Rat"));
        Add(Geep(GeepId, "Geep"));
        Add(Puma(PumaId, "Puma"));
        Add(Mule(MuleId, "Mule"));
        Add(Hog(HogId, "Hog"));
        Add(Foxhound(FoxhoundId, "Foxhound"));
        Add(Cart(CartId, "Cart"));
        Add(Rickshaw(RickshawId, "Rickshaw"));
        Add(Kayak(KayakId, "Kayak"));
        Add(Dromedary(DromedaryId, "Dromedary"));
        Add(Pelican(PelicanId, "Pelican"));
        Add(Goby(GobyId, "Goby"));
        Add(Cod(CodId, "Cod"));
        Add(Dogfish(DogfishId, "Dogfish"));
        Add(Dugong(DugongId, "Dugong"));
        Add(Fly(FlyId, "Fly"));
        Add(Firefly(FireflyId, "Firefly"));
        Add(Cicada(CicadaId, "Cicada"));

        void Add(VehicleDefinition definition) => vehicles.AddVehicle(definition with { Translate = c.Tr });
    }

    /// <summary>
    /// A pair of headlamps at (+-<paramref name="x"/>, <paramref name="y"/>, <paramref name="z"/>), dipped a little ahead (the framework's
    /// default headlamp).
    /// </summary>
    static VehicleLight[] HeadLights(float x, float y, float z) =>
    [
        new VehicleLight(new Vector3(-x, y, z), new Vector3(0, -0.1f, 1)),
        new VehicleLight(new Vector3(x, y, z), new Vector3(0, -0.1f, 1)),
    ];

    /// <summary>
    /// A pair of exhaust outlets at (+-<paramref name="x"/>, <paramref name="y"/>, <paramref name="z"/>), pointing <paramref name="direction"/>
    /// (mirrored across).
    /// </summary>
    static ExhaustPipe[] Pair(float x, float y, float z, Vector3 direction, float scale = 1) =>
    [
        new ExhaustPipe(new Vector3(-x, y, z), direction with { X = -direction.X }) { Scale = scale },
        new ExhaustPipe(new Vector3(x, y, z), direction) { Scale = scale },
    ];

    /// <summary>
    /// A turret seat on a deck at <paramref name="floor"/>: its gunner's feet 8.3 under the turret's foot <paramref name="foot"/> and 3.5
    /// ahead of it the way it faces (<paramref name="yaw"/>: 0 ahead, pi/2 toward +x), as the Puma's.
    /// </summary>
    static SeatDefinition Gunner(string name, Vector3 foot, float floor, float yaw) =>
        new(new Vector3(foot.X + 3.5f * MathF.Sin(yaw), floor, foot.Z + 3.5f * MathF.Cos(yaw)))
        {
            Name = name, Turret = new TurretSeat(CrossbowTurret, foot, yaw),
        };

    /// <summary>
    /// A boat's lantern at <paramref name="at"/>: a warm, soft lamp lighting the water ahead and round the bow, not a headlamp's beam.
    /// </summary>
    static VehicleLight Lantern(Vector3 at) => new(at + new Vector3(0, 0, 1.2f), new Vector3(0, -0.35f, 1))
    {
        Brightness = 0.7f, Radius = 300, Inner = 40 * MathF.PI / 180, Outer = 110 * MathF.PI / 180,
    };

    static VehicleDefinition Frame(string id, string name, VehiclePower power) => new(id)
    {
        Name = name,
        Size = new Vector3(18, 6, 34),
        Mass = 700,
        Health = 500,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = power,
    };
}

/// <summary>
/// The parts a player picks in a vehicle's info window (the framework's option slots): engines, drives, suspensions, tyres, cabins, armour and a boat's screws, the stock one first
/// (what a new vehicle has). An engine sets the power, the top speed, the engine sound's rpm and adds its mass; a drive picks the powered
/// wheels (the engine's power shared over them); a suspension scales the wheels' travel
/// (the definitions' wheels have the off-road travel); tyres replace the ground response, add their mass and cut the steering lock.
/// </summary>
static partial class VehicleParts
{
    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    const float KmH = 1 / 0.36f;

    /// <summary>
    /// Off-road tyres: deep tread for loose ground (sand and ash hold far better, and they sink in less), a little less grip on roads.
    /// </summary>
    static readonly GroundResponse OffRoad = new(
    [
        new(0.06f, 0.75f),   // Sand
        new(0.05f, 0.8f),    // Grass
        new(0.025f, 0.9f),   // Concrete
        new(0.03f, 0.8f),    // Wood
        new(0.025f, 0.75f),  // Metal
        new(0.15f, 0.45f),   // Water
        new(0.06f, 0.75f),   // Mud
        new(0.06f, 0.65f),   // Snow (ash)
        new(0.04f, 0.85f),   // Dirt
    ]);

    /// <summary>
    /// Balloon tyres: low-pressure flotation tyres for a heavy hull, riding over sand and ash rather than through them.
    /// </summary>
    static readonly GroundResponse Balloon = new(
    [
        new(0.08f, 0.7f),    // Sand
        new(0.06f, 0.75f),   // Grass
        new(0.03f, 0.9f),    // Concrete
        new(0.03f, 0.8f),    // Wood
        new(0.025f, 0.75f),  // Metal
        new(0.12f, 0.45f),   // Water
        new(0.08f, 0.7f),    // Mud
        new(0.08f, 0.6f),    // Snow (ash)
        new(0.05f, 0.8f),    // Dirt
    ]);

    /// <summary>
    /// Tracks: a long sole with grousers holds on every ground as nothing on wheels does, and costs the most to turn.
    /// </summary>
    internal static readonly GroundResponse Tracked = new(
    [
        new(0.09f, 1.05f),   // Sand
        new(0.08f, 1.1f),    // Grass
        new(0.06f, 1.0f),    // Concrete
        new(0.06f, 0.9f),    // Wood
        new(0.05f, 0.8f),    // Metal
        new(0.14f, 0.6f),    // Water
        new(0.09f, 1.1f),    // Mud
        new(0.09f, 0.95f),   // Snow (ash)
        new(0.07f, 1.15f),   // Dirt
    ]);

    /// <summary>
    /// What four track units' running gear takes of the engine's power before any reaches the ground (kW): an engine that makes no more
    /// can't turn them at all.
    /// </summary>
    const float TrackLoss = 30;

    /// <summary>
    /// Tracks in the tyres' slot (after the engine's, whose power they take from): a triangular track unit on each hub in the wheel's place
    /// (art/build_geep.py makes its meshes for every car that takes it: the sprocket on the hub, an idler low at each end, a belt of 22 links
    /// 0.3 m wide), its sole 0.52 m under the hub; the units of steering wheels steer. Each stands <paramref name="outset"/> further out
    /// than the wheel did. 60 kg more a corner, a top speed less than half the engine's, <see cref="TrackLoss"/> of its power lost in them.
    /// On the ground each is a wheel of that radius: only drawn as a track.
    /// </summary>
    static VehicleOption Tracks(float outset)
    {
        var track = new TrackDefinition("madbeep_track_link.mesh")
        {
            Wheels =
            [
                new TrackWheel(new Vector2(0, 0), 2) { Mesh = "madbeep_track_sprocket.mesh" },
                new TrackWheel(new Vector2(4.6f, -3.5f), 1.1f) { Mesh = "madbeep_track_idler.mesh" },
                new TrackWheel(new Vector2(-4.6f, -3.5f), 1.1f) { Mesh = "madbeep_track_idler.mesh" },
            ],
            Links = 22,
            Lift = 0.2f,
        };
        return Tyres("tracks", "Tracks", Tracked, kg: 240, steer: 0.8f, mesh: "madbeep_track_frame.mesh").Then(d => d with
        {
            TopSpeed = d.TopSpeed * 0.45f,
            Power = d.Power with { Watts = MathF.Max(1, d.Power.Watts - TrackLoss * 1000) },
            Wheels =
            [
                .. d.Wheels.Select(w => w with
                {
                    Radius = 5.2f, Width = 3, Mount = w.Mount with { X = w.Mount.X + MathF.Sign(w.Mount.X) * outset }, Track = track,
                }),
            ],
        });
    }

    /// <summary>
    /// A boat's screws, after its engine (they scale what the engine set): the stock one; a fast one of coarse pitch (a tenth more top
    /// speed, a fifth less drag at it, turning slower); a tug's big slow one (turning a third faster, a tenth less top speed, heavier by
    /// <paramref name="kg"/>).
    /// </summary>
    static OptionSlot Screws(float kg = 15) => Slot("screw", "Propeller",
        Screw("stock", "Stock"),
        Screw("fast", "Fast screw", speed: 1.1f, drag: 0.8f, turn: 0.85f),
        Screw("tug", "Tug screw", speed: 0.9f, turn: 1.3f, kg: kg));

    /// <summary>
    /// A screw: the top speed times <paramref name="speed"/>, the hull's drag times <paramref name="drag"/> and its turn rate times
    /// <paramref name="turn"/>, <paramref name="kg"/> kg more.
    /// </summary>
    static VehicleOption Screw(string id, string name, float speed = 1, float drag = 1, float turn = 1, float kg = 0) => new(id)
    {
        Name = name,
        Apply = d => d with
        {
            TopSpeed = d.TopSpeed * speed,
            Mass = d.Mass + kg,
            Hull = d.Hull is { } hull ? hull with { Drag = hull.Drag * drag, TurnRate = hull.TurnRate * turn } : null,
        },
    };

    /// <summary>
    /// A lifting rotor of <paramref name="radius"/> drawn with <paramref name="mesh"/>: <paramref name="kg"/> kg more, the top speed
    /// times <paramref name="speed"/>, and its sweep's solid box (<paramref name="sweep"/>, the last of the definition's boxes) as wide.
    /// </summary>
    static VehicleOption Blades(string id, string name, float radius, string mesh, float kg, float speed, Func<float, BodyBox> sweep) => new(id)
    {
        Name = name,
        Apply = d => d.Flight is not { } flight ? d : d with
        {
            Mass = d.Mass + kg,
            TopSpeed = d.TopSpeed * speed,
            Boxes = [.. d.Boxes.SkipLast(1), sweep(radius)],
            Flight = flight with
            {
                RotorRadius = radius,
                Rotors = [.. flight.Rotors.Select((r, i) => i == 0 ? r with { Mesh = mesh } : r)],
            },
        },
    };

    static OptionSlot Slot(string id, string name, params VehicleOption[] choices) => new(id) { Name = name, Choices = choices };

    /// <summary>
    /// <paramref name="option"/> with <paramref name="more"/> done to the definition after what it does itself.
    /// </summary>
    static VehicleOption Then(this VehicleOption option, Func<VehicleDefinition, VehicleDefinition> more) =>
        option with { Apply = d => more(option.Apply is { } apply ? apply(d) : d) };

    /// <summary>
    /// An engine of <paramref name="kw"/> kW for a top speed of <paramref name="kmh"/> km/h, weighing <paramref name="kg"/> kg on top of the
    /// chassis, idling at <paramref name="idle"/> rpm and running up to <paramref name="top"/>, sounding like <paramref name="kind"/>, with a
    /// turbocharger's whistle or not, <paramref name="louder"/> dB louder than the vehicle's own engine sound; <paramref name="part"/> is
    /// the mesh of what shows of it on the body (null: nothing more than the body has) and <paramref name="exhausts"/> its own outlets
    /// (null: the vehicle's).
    /// </summary>
    static VehicleOption Engine(string id, string name, float kw, float kmh, float kg, float idle, float top, EngineKind kind,
        bool turbo = false, float louder = 0, string? part = null, ExhaustPipe[]? exhausts = null) => new(id)
    {
        Name = name,
        Apply = d => d with
        {
            Parts = part is null ? d.Parts : [.. d.Parts, new VehiclePart(part)],
            Exhausts = exhausts ?? d.Exhausts,
            Power = VehiclePower.Engine(kw * 1000),
            TopSpeed = kmh * KmH,
            Mass = d.Mass + kg,
            EngineSound = d.EngineSound is { } sound
                ? sound with { IdleRpm = idle, MaxRpm = top, Kind = kind, Turbo = turbo, VolumeDb = sound.VolumeDb + louder }
                : new EngineSoundDefinition(idle, top) { Kind = kind, Turbo = turbo, VolumeDb = louder },
        },
    };

    static bool Rear(WheelDefinition wheel) => wheel.Mount.Z < 0;

    static VehicleOption Drive(string id, string name, Func<WheelDefinition, bool> driven) => new(id)
    {
        Name = name,
        Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Driven = driven(w) })] },
    };

    /// <summary>
    /// A suspension: the wheels' travel times <paramref name="travel"/>, and their spring's natural frequency set when given (softer for a
    /// longer travel).
    /// </summary>
    static VehicleOption Suspension(string id, string name, float travel, float? frequency = null) => new(id)
    {
        Name = name,
        Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Travel = w.Travel * travel, Frequency = frequency ?? w.Frequency })] },
    };

    /// <summary>
    /// A suspension drawn with its own axles' mesh <paramref name="part"/>: the wheels' travel times <paramref name="travel"/> and their rest
    /// position <paramref name="lift"/> units lower than the definition's (the body rides that much higher; a wheel rests (1 - Rest) of its
    /// travel below its mount, so the mount moves with the travel to keep the wheels under the drawn axles; the drive axles start as much
    /// lower, from the mesh's differentials), the spring's frequency set when given.
    /// </summary>
    static VehicleOption Ride(string id, string name, float travel, float lift, string part, float? frequency = null) => new(id)
    {
        Name = name,
        Apply = d => d with
        {
            Parts = [.. d.Parts, new VehiclePart(part)],
            Wheels = [.. d.Wheels.Select(w => w with
            {
                Mount = w.Mount with { Y = w.Mount.Y - lift + (1 - w.Rest) * w.Travel * (travel - 1) },
                Travel = w.Travel * travel,
                Frequency = frequency ?? w.Frequency,
            })],
            Drivetrain = d.Drivetrain is { } axles ? axles with { Height = (axles.Height ?? -d.Size.Y / 2) - lift } : null,
        },
    };

    /// <summary>
    /// Tyres: their ground response (null: the vehicle's own), <paramref name="kg"/> kg more for the set, the steering lock times
    /// <paramref name="steer"/> (heavier, wider tyres turn less far), and their own wheel mesh when given (<paramref name="rear"/> the one
    /// of the wheels that do not steer, when they are drawn differently: a truck's twins).
    /// </summary>
    static VehicleOption Tyres(string id, string name, GroundResponse? ground = null, float kg = 0, float steer = 1, string? mesh = null,
        string? rear = null) =>
        new(id)
        {
            Name = name,
            Apply = d => d with
            {
                Ground = ground ?? d.Ground, Mass = d.Mass + kg, MaxSteer = d.MaxSteer * steer,
                Wheels = mesh is null ? d.Wheels : [.. d.Wheels.Select(w => w with { Mesh = w.Steers ? mesh : rear ?? mesh })],
            },
        };
}
