using System.Numerics;
using Meitou.Modding;
using VehicleFramework;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The test vehicles: the Rat (a two-seat buggy with an engine and an attachment bay), the Geep (a one-seat scout), the Puma (a muscle
/// pickup with an attachment bed), the Mule (a medium truck whose frame takes an attachment), the Cart (a hand cart, pushed
/// by whoever walks behind its bar), the Rickshaw (a carriage pulled by up to four), the Kayak, the Dromedary (the land barge), the Pelican (the landing craft), the Goby (a fast skiff), the Cod (a
/// sampan with an attachment bay), the Dogfish (a corvette with two attachment points), the Dugong (a carrier barge), the Fly (a
/// one-seat helicopter) and the Firefly (a utility helicopter with three attachment points). The framework's <c>vehicle-spawn</c> and
/// <c>vehicle-recover</c> spawn and move them.
/// </summary>
public sealed class MadBeepMod : IMod
{
    /// <summary>
    /// The vehicles' ids: the Rat, the Cart, the Kayak, the Dromedary, the Pelican, the Geep, the Puma, the Mule, the Goby, the Cod and the
    /// Dogfish and the Dugong.
    /// </summary>
    public const string RatId = "meitou-rat", CartId = "meitou-cart", KayakId = "meitou-kayak", DromedaryId = "meitou-dromedary",
        PelicanId = "meitou-pelican", GeepId = "meitou-geep", PumaId = "meitou-puma", MuleId = "meitou-mule", GobyId = "meitou-goby",
        CodId = "meitou-cod", DogfishId = "meitou-dogfish", DugongId = "meitou-dugong", FlyId = "meitou-fly",
        FireflyId = "meitou-firefly", RickshawId = "meitou-rickshaw";

    /// <summary>
    /// The Mounted Crossbow mkII (the game's BUILDING; it needs no power), the Rat's turret.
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
    /// The load the cars' springs and brakes are set for (kg): a driver with their gear.
    /// </summary>
    const float OneRider = 100;

    /// <summary>
    /// The ground vehicles' drive axles: black rods 5 cm thick from the differentials' middles to the wheels (art/make_assets.py); each
    /// vehicle sets their height to its differentials' (the driveshaft and differentials are in its body or suspension mesh).
    /// </summary>
    static readonly DrivetrainDefinition Drivetrain = new("meitou_drivetrain_rod.mesh");

    /// <summary>
    /// Registers the vehicles.
    /// </summary>
    public void Initialize(ModContext c)
    {
        var vehicles = c.Dependency<VehicleFrameworkMod>(VehicleFrameworkMod.Id)
            ?? throw new InvalidOperationException("The vehicle framework (VehicleFramework) is not loaded.");
        vehicles.AddVehicle(Rat(RatId, "Rat"));
        vehicles.AddVehicle(Geep(GeepId, "Geep"));
        vehicles.AddVehicle(Puma(PumaId, "Puma"));
        vehicles.AddVehicle(Mule(MuleId, "Mule"));
        vehicles.AddVehicle(Cart(CartId, "Cart"));
        vehicles.AddVehicle(Rickshaw(RickshawId, "Rickshaw"));
        vehicles.AddVehicle(Kayak(KayakId, "Kayak"));
        vehicles.AddVehicle(Dromedary(DromedaryId, "Dromedary"));
        vehicles.AddVehicle(Pelican(PelicanId, "Pelican"));
        vehicles.AddVehicle(Goby(GobyId, "Goby"));
        vehicles.AddVehicle(Cod(CodId, "Cod"));
        vehicles.AddVehicle(Dogfish(DogfishId, "Dogfish"));
        vehicles.AddVehicle(Dugong(DugongId, "Dugong"));
        vehicles.AddVehicle(Fly(FlyId, "Fly"));
        vehicles.AddVehicle(Firefly(FireflyId, "Firefly"));
    }

    /// <summary>
    /// The Fly: a one-seat helicopter cobbled from scrap on the lines of the first practical one, an open tube lattice 7.8 m long (its
    /// physics box 16 by 16 by 78, and its rotor's sweep as a thin box) under a three-bladed rotor of 4.2 m radius whose hub stands at
    /// (0, 14, 13), a small rotor at the end of its tail boom; the pilot sits in the open at the front, the engine behind under the mast.
    /// It stands on four small wheels: two main ones beside the engine, one at the nose and one under the boom (art/build_fly.py makes its
    /// meshes). Light and fragile: a 330 kg frame of 250 health that a hard knock breaks, and its pilot is not held in. Its engine, rotor
    /// and frame are picked (<see cref="VehicleParts.Fly"/>: the scrap flat-four makes it 420 kg, 70 kW, 80 km/h, climbing about 2 m/s
    /// with its pilot). No inventory, no attachments.
    /// </summary>
    static VehicleDefinition Fly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 330,
        DesignLoad = OneRider,
        Health = 250,
        // Where its four wheels carry alike, so it stands level.
        CentreOfMass = new Vector3(0, -2, 8.75f),
        Power = VehiclePower.Engine(70000),
        TopSpeed = 80 / 0.36f,
        // An open lattice's drag: it leans about 10 degrees at its stock top speed.
        Drag = 0.18f,
        Parts = [new VehiclePart("meitou_fly_body.mesh")],
        Wheels = FlyWheels(),
        Boxes = [FlySweep(FlyRotor)],
        // The cushion's top at y -3, its middle at z 23: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, -7.5f, 21.5f)) { Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = FlyRotor,
            Hub = FlyHub,
            Rotors =
            [
                new RotorDefinition("meitou_fly_rotor.mesh", FlyHub, Vector3.UnitY) { Rpm = 260, Blades = 3 },
                new RotorDefinition("meitou_fly_tailrotor.mesh", new Vector3(2, 9, -36), Vector3.UnitX) { Rpm = 1300, Blades = 2 },
            ],
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = 260 },
        },
        // No frame to take a knock: a hard landing counts in full, a 6 m/s blow past the harmless breaks it, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 6, RiderFullG = 15, RiderBlunt = 120 },
        EngineSound = new EngineSoundDefinition(900, 2700) { Kind = EngineKind.Inline4, Reach = 1500 },
        Horn = null,
        // The pipe's end beside the engine, back, out and up a little (art/build_fly.py).
        Exhausts = [new ExhaustPipe(new Vector3(3.5f, 1, 0), new Vector3(1, 0.3f, -1))],
        // On the engine's air filter (art/build_fly.py).
        WreckFire = new Vector3(0, -1.2f, 5),
        WreckFireSize = 8,
        Options = VehicleParts.Fly(),
    };

    /// <summary>
    /// The Fly's rotor hub and its stock blades' radius.
    /// </summary>
    internal static readonly Vector3 FlyHub = new(0, 14, 13);
    internal const float FlyRotor = 42;

    /// <summary>
    /// The Fly's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox FlySweep(float radius) =>
        new(FlyHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Fly's wheels: the main ones of radius 2 at (+-11, -8, 11), the nose and the tail one of radius 1.2 at (0, -8.8, 35) and
    /// (0, -8.8, -22); short, stiff, well damped legs (it stands on them 11.2 under its origin).
    /// </summary>
    static WheelDefinition[] FlyWheels()
    {
        const string main = "meitou_fly_wheel.mesh", small = "meitou_fly_wheel_small.mesh";
        static WheelDefinition Leg(float x, float y, float z, float radius, string mesh) =>
            new(new Vector3(x, y, z), radius) { Travel = 2, Frequency = 2.5f, Damping = 0.6f, Mesh = mesh, Mirrored = x < 0 };

        return [Leg(11, -8, 11, 2, main), Leg(-11, -8, 11, 2, main), Leg(0, -8.8f, 35, 1.2f, small), Leg(0, -8.8f, -22, 1.2f, small)];
    }

    /// <summary>
    /// The Firefly: a utility helicopter cobbled from scrap on the lines of the single-rotor troop carrier of the 1960s, 13 m from its
    /// nose to its fin under a two-bladed rotor of 6.7 m radius whose hub stands at (0, 20, -4), a small rotor at the top of its fin
    /// (art/build_firefly.py makes its meshes). Its physics box is the cabin's (24 by 18 by 60, its floor's top at y -8); the tail boom,
    /// the fin and the rotor's sweep are boxes of their own, so one walks under the boom. Two seats in front (the pilot's on the right,
    /// -x) and a bench of three across the cabin's back, all held in; no glass and no doors. It stands on two skids: four legs without
    /// wheels at the skids' ends. A 5 by 5 inventory without stacking, a lamp under its nose, and three attachment points
    /// (<see cref="FireflyPoints"/>). An 1850 kg airframe of 1100 health; its engine, rotor and frame are picked
    /// (<see cref="VehicleParts.Firefly"/>: the scrap V12 makes it 2450 kg, 660 kW, 140 km/h, lifting 3760 kg at most: with every
    /// attachment and three aboard it barely leaves the ground).
    /// </summary>
    static VehicleDefinition Firefly(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(24, 18, 60),
        Mass = 1850,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 1100,
        // Under the mast, between the skids' ends, so it stands level.
        CentreOfMass = new Vector3(0, -2, -4),
        Power = VehiclePower.Engine(660000),
        TopSpeed = 140 / 0.36f,
        // A blunt open cabin's drag: it leans about 9 degrees at its stock top speed.
        Drag = 0.3f,
        Parts = [new VehiclePart("meitou_firefly_body.mesh")],
        Wheels = FireflySkids(),
        Boxes =
        [
            // The tail boom and the fin.
            new BodyBox(new Vector3(0, 5, -62), new Vector3(5, 6, 62)),
            new BodyBox(new Vector3(0, 15, -94), new Vector3(1.5f, 20, 12)),
            // The skids, solid from 0.6 over their undersides (their legs carry it till then): a hard landing strikes them, not
            // the cabin 6 above them with the skids through the ground.
            new BodyBox(new Vector3(13.5f, -13.4f, -4), new Vector3(1.5f, 2, 42)),
            new BodyBox(new Vector3(-13.5f, -13.4f, -4), new Vector3(1.5f, 2, 42)),
            // Last: the long blades' option replaces it (VehicleParts.Blades).
            FireflySweep(FireflyRotor),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, -8, 12.5f)) { Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(6, -8, 12.5f)) { Name = "Co-pilot", Side = 1 },
            new SeatDefinition(new Vector3(-7, -8, -9.5f)) { Name = "Bench right", Side = -1 },
            new SeatDefinition(new Vector3(0, -8, -9.5f)) { Name = "Bench middle", Side = -1 },
            new SeatDefinition(new Vector3(7, -8, -9.5f)) { Name = "Bench left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp under the nose, looking ahead and down (art/build_firefly.py).
        Lights = [new VehicleLight(new Vector3(0, -10.6f, 25.6f), new Vector3(0, -0.35f, 1)) { Radius = 500 }],
        Flight = new FlightDefinition
        {
            RotorRadius = FireflyRotor,
            Hub = FireflyHub,
            // Heavier than the Fly and a real airframe: slower to turn and to run its rotor up, and steady in the air (the Fly's 0).
            TurnRate = 0.9f,
            SpoolSeconds = 5,
            Gusts = 10,
            Steadiness = 0.5f,
            // On skids, a firm touch: 1.2 m/s (the Fly's wheels and thin frame keep the framework's 0.6).
            TouchRate = 12,
            // On skids 60 cm tall: it stands in 40 cm of water, its floor dry.
            Wade = 4,
            Rotors =
            [
                new RotorDefinition("meitou_firefly_rotor.mesh", FireflyHub, Vector3.UnitY) { Rpm = 324, Blades = 2 },
                new RotorDefinition("meitou_firefly_tailrotor.mesh", new Vector3(2.8f, 22, -99.5f), Vector3.UnitX) { Rpm = 1650, Blades = 2 },
            ],
            // Two broad blades: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 2, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Skids and a real frame under it: sturdier than the Fly, a hard landing still counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 8, RiderFullG = 18, RiderBlunt = 100 },
        EngineSound = new EngineSoundDefinition(600, 2800) { Kind = EngineKind.V12, VolumeDb = 3, Reach = 2500 },
        Horn = null,
        // One pipe a bank, their ends behind the engine, back, out and up a little (art/build_firefly.py).
        Exhausts = Pair(4.6f, 11.4f, -33, new Vector3(0.25f, 0.35f, -1)),
        // On the engine's air box (art/build_firefly.py).
        WreckFire = new Vector3(0, 13.5f, -18),
        WreckFireSize = 16,
        Points = FireflyPoints(),
        Options = VehicleParts.Firefly(),
    };

    /// <summary>
    /// The Firefly's rotor hub and its stock blades' radius.
    /// </summary>
    internal static readonly Vector3 FireflyHub = new(0, 20, -4);
    internal const float FireflyRotor = 67;

    /// <summary>
    /// The Firefly's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox FireflySweep(float radius) =>
        new(FireflyHub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Firefly's skids: four short, stiff legs without wheels at the skids' ends (+-13.5, z 14 and -22), the skids' undersides 15
    /// under its origin (the skids themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] FireflySkids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -13.5f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(13.5f, 14), Leg(-13.5f, 14), Leg(13.5f, -22), Leg(-13.5f, -22)];
    }

    /// <summary>
    /// What the Firefly takes, each point one or none (art/build_firefly.py): at each of the cabin's open sides a crossbow turret on a
    /// pylon outside it (on a deck level with the cabin's floor), facing out, its gunner on a stool at the cabin's edge (not held in); in the cargo bay, the cabin's middle,
    /// lashed cargo (a 15 by 15 inventory, stacking, in place of its own). All heavy for what lifts them: 200 kg a gun with its pylon,
    /// plate and ammunition, 450 kg the bay's racks.
    /// </summary>
    static AttachmentPoint[] FireflyPoints()
    {
        static AttachmentDefinition[] Gun(int side, string mesh) =>
        [
            new AttachmentDefinition("turret")
            {
                Name = "Turret",
                Mass = 200,
                Parts = [new VehiclePart(mesh)],
                Seats =
                [
                    new SeatDefinition(new Vector3(side * 9, -8, 1.5f))
                    {
                        Name = side > 0 ? "Left gunner" : "Right gunner", Side = side, Secured = false,
                        Turret = new TurretSeat(CrossbowTurret, new Vector3(side * 19, -8, 3), side * MathF.PI / 2),
                    },
                ],
            },
        ];

        return
        [
            new AttachmentPoint("left") { Name = "Left side", Attachments = Gun(1, "meitou_firefly_turret_left.mesh") },
            new AttachmentPoint("right") { Name = "Right side", Attachments = Gun(-1, "meitou_firefly_turret_right.mesh") },
            new AttachmentPoint("bay")
            {
                Name = "Cargo bay",
                Attachments =
                [
                    new AttachmentDefinition("cargo")
                    {
                        Name = "Cargo",
                        Mass = 450,
                        Parts = [new VehiclePart("meitou_firefly_cargo.mesh")],
                        Inventory = new InventoryDefinition(15, 15),
                    },
                ],
            },
        ];
    }

    /// <summary>
    /// The Rat: a 4.4 m buggy frame (its physics box 18 by 6 by 44) under a roll cage, a short bonnet, four wheels 3.2 m
    /// apart (a narrow front pair of 0.33 m radius, a wider rear one of 0.42 m on fat tyres), the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, two headlamps on the bonnet, two bucket seats side by side (the driver's on its -x side) and behind them an empty bay for one of its
    /// attachments, a 5 by 5 inventory of its own (art/build_rat.py makes its meshes); it hits the characters it runs into. A 765 kg chassis;
    /// its engine, suspension and tyres are picked (<see cref="VehicleParts.Rat"/>: the twin 2-stroke makes it 820 kg, 16.1 kW).
    /// </summary>
    static VehicleDefinition Rat(string id, string name) => Frame(id, name, VehiclePower.Engine(16100)) with
    {
        Size = new Vector3(18, 6, 44),
        Mass = 765,
        DesignLoad = OneRider,
        // A car's air drag for its frame: flat out about 90 km/h on dirt with the twin 2-stroke.
        Drag = 0.051f,
        Parts = [new VehiclePart("meitou_rat_body.mesh")],
        Wheels = RatWheels(),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the feet: the hips on the low cushion (its top at y 0, its middle at z
        // 3.9), the head under the roof bars; the legs, bent as the clip has them, reach into the foot wells sunk in the floor.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.4f, -4.5f, 2.4f)) { Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.4f, -4.5f, 2.4f)) { Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5),
        // The bucket headlamps on stalks on the bonnet, their glass at z 17 (art/build_rat.py).
        Lights = HeadLights(5, 2.6f, 17.5f),
        EngineSound = new EngineSoundDefinition(2200, 9500) { Kind = EngineKind.TwoStrokeTwin, Reach = 1200 },
        // A small car's horn, a little under the Geep's.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.25f, Harmonics = 6 },
        // The twin's expansion chambers along the sides, their stingers' ends behind the engine, up and back (art/build_rat.py).
        Exhausts = Pair(7, 6.6f, -23.4f, new Vector3(0, 1.4f, -1)),
        // The top of the engine's head behind the bay (art/build_rat.py, stretched back).
        WreckFire = new Vector3(0, 5.2f, -17),
        WreckFireSize = 12,
        Attachments = RatAttachments(),
        Options = VehicleParts.Rat(),
    };

    /// <summary>
    /// What the Rat's bay takes (its floor at y -2, z -1.5 to -14.4): a trunk (the game's chest across it, a 20 by 20 inventory without
    /// stacking), a second row of two seats (their cushions' middles at z -8; -x is the vehicle's right), or the crossbow turret on an armoured
    /// housing over the engine with its gunner's seat in the bay.
    /// </summary>
    static AttachmentDefinition[] RatAttachments() =>
    [
        new AttachmentDefinition("trunk")
        {
            Name = "Trunk",
            Mass = 30,
            Parts = [new VehiclePart("chest.mesh") { Offset = new Vector3(0, -1.7f, -8), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2) }],
            Inventory = new InventoryDefinition(20, 20) { Stacks = false },
        },
        new AttachmentDefinition("seats")
        {
            Name = "2 seats",
            Mass = 2 * SeatMass,
            Parts = [new VehiclePart("meitou_rat_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-3.4f, -4.5f, -9.5f)) { Name = "Rear right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.4f, -4.5f, -9.5f)) { Name = "Rear left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("turret")
        {
            Name = "Turret",
            Mass = TurretMass,
            Parts = [new VehiclePart("meitou_rat_gunmount.mesh")],
            // The turret's foot on the housing's top (y 8.2), its stem below the foot buried in it as in a wall, facing ahead.
            Seats =
            [
                new SeatDefinition(new Vector3(0, -4.5f, -9.5f))
                {
                    Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 8.2f, -17.2f), 0),
                },
            ],
        },
    ];

    /// <summary>
    /// The Geep: a one-seat scout cobbled from scrap on the lines of the quarter-ton field car, a stubby 2.4 m body round a full-size cockpit
    /// (its physics box 15 by 6 by 24), four wheels of 0.3 m radius 1.52 m apart, the rear ones driven (or all four), the front ones steering. Its seat is on the
    /// centreline behind the bare cowl (no windshield), two headlamps in its grille; behind it the load bed, a 10 by 10 inventory without stacking; no attachments (art/build_geep.py makes its meshes). It hits
    /// the characters it runs into. A 490 kg chassis; its engine, suspension and tyres are picked (<see cref="VehicleParts.Geep"/>: the rebored
    /// inline-four makes it 600 kg, 37.3 kW, 100 km/h).
    /// </summary>
    static VehicleDefinition Geep(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(15, 6, 24),
        Mass = 490,
        DesignLoad = OneRider,
        Health = 400,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = VehiclePower.Engine(37300),
        // An open body's drag (about 1 m² at 0.8): the rebored inline-four reaches 100 km/h on dirt with power to spare.
        Drag = 0.1f,
        Impacts = Impacts,
        Parts = [new VehiclePart("meitou_geep_body.mesh")],
        Wheels = GeepWheels(),
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushion's top at y 0, its middle at z -3: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, -4.5f, -4.5f)) { Name = "Driver", Driver = true, Side = -1, Secured = false }],
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The headlamps in the grille's upper corners, their glass at z 10.5 (art/build_geep.py).
        Lights = HeadLights(3.65f, 2.5f, 11),
        EngineSound = new EngineSoundDefinition(800, 6800) { Kind = EngineKind.Inline4, Reach = 1000 },
        // A scout's thin, high beep.
        Horn = new HornDefinition { Pitch = 640, Interval = 1.2f, Harmonics = 5 },
        // The tailpipe under the back on the right, back, out and up a little (art/build_geep.py).
        Exhausts = [new ExhaustPipe(new Vector3(4.8f, -3, -11.2f), new Vector3(0.3f, 0.4f, -1.7f))],
        // On the bonnet over the engine (art/build_geep.py).
        WreckFire = new Vector3(0, 4, 7.2f),
        WreckFireSize = 11,
        Options = VehicleParts.Geep(),
    };

    /// <summary>
    /// The Puma: a muscle car's front on a pickup's back, cobbled from scrap, 4.7 m long (its physics box 19 by 8 by 48); its rear wheels of
    /// 0.36 m radius driven (or all four), the front ones steering, 2.8 m apart. A bonnet with a scoop, two round headlamps in the grille's ends, a two-seat
    /// cab and a pickup bed behind it that takes one of its attachments; a 5 by 5 inventory of its own (art/build_puma.py makes its meshes). It
    /// hits the characters it runs into. A 1150 kg chassis; its engine, drive, suspension and tyres are picked (<see cref="VehicleParts.Puma"/>: the
    /// scrap V6 makes it 1320 kg, 70 kW, 70 km/h).
    /// </summary>
    static VehicleDefinition Puma(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(19, 8, 48),
        Mass = 1150,
        DesignLoad = OneRider,
        Health = 900,
        // The engine's weight up front.
        CentreOfMass = new Vector3(0, -2.5f, 2),
        Power = VehiclePower.Engine(70000),
        TopSpeed = 70 / 0.36f,
        // A closed pickup's drag, more than the Geep's open body: the turbo V8 reaches its 100 km/h cap with little to spare.
        Drag = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("meitou_puma_body.mesh")],
        Wheels = PumaWheels(),
        // The stock suspension's differentials (VehicleParts.Puma: the lifted one's are lower).
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushions' tops at y -1.7 (low, the heads under the roof; the legs reach below the floor), their middles at z 2.85: the
        // sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.8f, -6.2f, 1.35f)) { Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(3.8f, -6.2f, 1.35f)) { Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5),
        // The headlamps in the grille's ends, their glass at z 22.8 (art/build_puma.py).
        Lights = HeadLights(6.9f, 0.9f, 23.25f),
        EngineSound = new EngineSoundDefinition(700, 5000) { Kind = EngineKind.V6, Reach = 1500 },
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // One pipe a bank, out under the rear bumper (art/build_puma.py).
        Exhausts = Pair(5.4f, -3.6f, -23.15f, new Vector3(0, 0.1f, -1)),
        // The bonnet's scoop over the engine (art/build_puma.py, 3.25 ahead in the vehicle's space).
        WreckFire = new Vector3(0, 5.3f, 15.5f),
        WreckFireSize = 15,
        Attachments = PumaAttachments(),
        Options = VehicleParts.Puma(),
    };

    /// <summary>
    /// What the Puma's bed takes (its floor at y -0.4, z -1.55 to -21.35; art/build_puma.py): four seats in two rows (their cushions' tops at y
    /// 2, their middles at z -6.35 and -14.95), cargo racks (a 20 by 20 inventory, stacking), or a crossbow turret on a pedestal over the rear axle,
    /// tall enough to fire over the cab, its gunner on a stool in front of it.
    /// </summary>
    static AttachmentDefinition[] PumaAttachments() =>
    [
        new AttachmentDefinition("seats")
        {
            Name = "4 seats",
            Mass = 4 * SeatMass,
            Parts = [new VehiclePart("meitou_puma_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-3.2f, -2.5f, -7.85f)) { Name = "Bed front right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.2f, -2.5f, -7.85f)) { Name = "Bed front left", Side = 1, Secured = false },
                new SeatDefinition(new Vector3(-3.2f, -2.5f, -16.45f)) { Name = "Bed rear right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.2f, -2.5f, -16.45f)) { Name = "Bed rear left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("cargo")
        {
            Name = "Cargo racks",
            Mass = 100,
            Parts = [new VehiclePart("meitou_puma_cargo.mesh")],
            Inventory = new InventoryDefinition(20, 20),
        },
        new AttachmentDefinition("turret")
        {
            Name = "Turret",
            Mass = TurretMass,
            Parts = [new VehiclePart("meitou_puma_turret.mesh")],
            // The turret's foot on the pedestal's ring; the gunner's stool's top at y 1.
            Seats =
            [
                new SeatDefinition(new Vector3(0, -3.5f, -8.65f))
                {
                    Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 6.8f, -12.75f), 0),
                },
            ],
        },
    ];

    /// <summary>
    /// The Puma's four wheels resting at (+-7.8, -3, 15.25) and, wider under the bed's flares, (+-8.7, -3, -12.75) under the drawn axles (their mounts (1 - Rest) of the 2-unit travel above), radius
    /// 3.6: the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] PumaWheels()
    {
        const float frontX = 7.8f, rearX = 8.7f, front = 15.25f, rear = -12.75f, radius = 3.6f, travel = 2;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = "meitou_puma_wheel.mesh" };
        float y = -3 + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(frontX, y, front), Steers = true },
            wheel with { Mount = new Vector3(-frontX, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Mule: a bonneted medium truck cobbled from scrap on the lines of the 1950s ones, 7.8 m long (its physics box 24 by 10 by 78, the cab
    /// and the bonnet boxes of their own over it); four wheels of 0.5 m radius 4.3 m apart, the rear ones driven (or all four), the front ones
    /// steering. A tall bonnet between round fenders, a headlamp on a bracket either side of the grille, a three-seat cab (the bench's riders
    /// held in) with a 5 by 5 inventory, and behind it a bare frame that takes one of its attachments (art/build_mule.py makes its meshes). It
    /// runs over the characters it hits (past the impacts' heavy mass). A 3800 kg chassis; its engine, drive, suspension and tyres are picked
    /// (<see cref="VehicleParts.Mule"/>: the scrap V6 makes it 4.2 t, 110 kW, 65 km/h).
    /// </summary>
    static VehicleDefinition Mule(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 78),
        Mass = 3800,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2500,
        // The engine's weight under the bonnet, the frame low.
        CentreOfMass = new Vector3(0, -1, 6),
        Power = VehiclePower.Engine(110000),
        TopSpeed = 65 / 0.36f,
        MaxSteer = 0.5f,
        // A truck's frontal area, about three times the Puma's: the turbo V8 reaches its 85 km/h cap on dirt with the gun platform on.
        Drag = 0.35f,
        Impacts = Impacts,
        Parts = [new VehiclePart("meitou_mule_body.mesh")],
        Wheels = MuleWheels(),
        // The stock suspension's differentials (VehicleParts.Mule: the off-road one's are lower), the rods as thick for the wheels as the Puma's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The cab and the bonnet over the main box.
        Boxes = [new BodyBox(new Vector3(0, 12, 10), new Vector3(21, 16, 16)), new BodyBox(new Vector3(0, 8, 27.5f), new Vector3(12.4f, 6, 19))],
        // The bench's cushions' tops at y 8.5, their middles at z 6: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so
        // held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, 4, 4.5f)) { Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 4, 4.5f)) { Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(6, 4, 4.5f)) { Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5),
        // The headlamps on their brackets by the grille, their glass at z 35.6 (art/build_mule.py).
        Lights = HeadLights(8.9f, 6, 36.1f),
        EngineSound = new EngineSoundDefinition(600, 3400) { Kind = EngineKind.V6, VolumeDb = 2, Reach = 2000 },
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The pipe out under the right side behind the tool box, back, out and down (art/build_mule.py).
        Exhausts = [new ExhaustPipe(new Vector3(9.6f, -1.6f, -12.2f), new Vector3(0.3f, -0.3f, -1))],
        // The bonnet's top over the engine.
        WreckFire = new Vector3(0, 11.3f, 27),
        WreckFireSize = 18,
        Attachments = MuleAttachments(),
        Options = VehicleParts.Mule(),
    };

    /// <summary>
    /// What the Mule's frame takes behind the cab (each with its own floor, its top at y 5.5 from z 0.6 to -38.8; art/build_mule.py): a covered
    /// bed (a 45 by 45 inventory, stacking), a passenger box (ten seats facing ahead in five rows either side of an aisle, held in), or a gun
    /// platform (three crossbow turrets down its middle on tiers stepping up toward the back, each gunner on a stool in front of theirs behind
    /// armour, held in). All heavy: the truck's springs are set for its chassis with an attachment on.
    /// </summary>
    static AttachmentDefinition[] MuleAttachments()
    {
        float[] rows = [-4.6f, -11.6f, -18.6f, -25.6f, -32.6f];
        // The tiers' floors and their gunners' cushions' middles (the turrets' feet 3.5 behind and 8.3 over the gunners' feet, as the Puma's).
        (float Floor, float Z)[] gunners = [(5.5f, -3.6f), (8, -16.6f), (10.5f, -29.6f)];
        string[] places = ["Front", "Middle", "Rear"];
        return
        [
            new AttachmentDefinition("cargo")
            {
                Name = "Covered bed",
                Mass = 1200,
                Parts = [new VehiclePart("meitou_mule_cargo.mesh")],
                Inventory = new InventoryDefinition(45, 45),
            },
            new AttachmentDefinition("bus")
            {
                Name = "Passenger box",
                Mass = 1400,
                Parts = [new VehiclePart("meitou_mule_bus.mesh")],
                // The cushions' tops at y 9.5, 4 over the floor.
                Seats =
                [
                    .. rows.SelectMany((z, i) => new[]
                    {
                        new SeatDefinition(new Vector3(-7.4f, 5, z - 1.5f)) { Name = $"Row {i + 1} right", Side = -1 },
                        new SeatDefinition(new Vector3(7.4f, 5, z - 1.5f)) { Name = $"Row {i + 1} left", Side = 1 },
                    }),
                ],
            },
            new AttachmentDefinition("turrets")
            {
                Name = "Gun platform",
                Mass = 2200,
                Parts = [new VehiclePart("meitou_mule_turrets.mesh")],
                Seats =
                [
                    .. gunners.Select((g, i) => new SeatDefinition(new Vector3(0, g.Floor, g.Z - 1.5f))
                    {
                        Name = places[i] + " gunner",
                        Turret = new TurretSeat(CrossbowTurret, new Vector3(0, g.Floor + 8.3f, g.Z - 5), 0),
                    }),
                ],
            },
        ];
    }

    /// <summary>
    /// The Mule's wheels resting at (+-10, -3, 25) and, twins on one hub drawn as one wheel 0.61 m wide, (+-8.9, -3, -18) under the drawn axles (their mounts (1 - Rest) of the 2.5-unit
    /// travel above), radius 5: the rear ones driven (VehicleParts' AWD drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] MuleWheels()
    {
        const float x = 10, rearX = 8.9f, front = 25, rear = -18, radius = 5, travel = 2.5f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = "meitou_mule_wheel.mesh" };
        float y = -3 + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.1f, Mesh = "meitou_mule_wheel_twin.mesh" },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.1f, Mesh = "meitou_mule_wheel_twin.mesh" },
        ];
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
    /// The Geep's four wheels at (+-6.3, -3, +-7.6), radius 3: the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] GeepWheels()
    {
        const float x = 6.3f, y = -3, z = 7.6f, radius = 3;
        const string mesh = "meitou_geep_wheel.mesh";
        return
        [
            new WheelDefinition(new Vector3(x, y, z), radius) { Steers = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, z), radius) { Steers = true, Mesh = mesh, Mirrored = true },
            new WheelDefinition(new Vector3(x, y, -z), radius) { Driven = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, -z), radius) { Driven = true, Mesh = mesh, Mirrored = true },
        ];
    }

    /// <summary>
    /// The kayak: 0.7 by 0.4 by 4 m, floating 15 cm deep, paddled by its rider's strength, who sits on its floor in the cockpit: the seat's
    /// point is ahead of the cockpit's middle, as the clip's body sits behind it (art/build_kayak.py).
    /// </summary>
    static VehicleDefinition Kayak(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(7, 4, 40),
        Mass = 60,
        DesignLoad = OneRider,
        Health = 150,
        CentreOfMass = new Vector3(0, -1, 0),
        Power = VehiclePower.Manual(0.85f),
        TopSpeed = 50,
        Hull = new WaterHull { Draft = 1.5f, Drag = 2, SideDrag = 40, TurnRate = 0.7f },
        // Back-paddling.
        Braking = 10,
        Parts = [new VehiclePart("meitou_kayak.mesh")],
        Seats = [new SeatDefinition(new Vector3(0, -0.9f, 1)) { Name = "Paddler", Driver = true, Clip = "sitting idle" }],
    };

    /// <summary>
    /// The Dromedary, a land barge: a 10 by 30 m flat-bed hull (its physics box 100 by 20 by 300), a 37 t chassis on five pairs of 1.3 m wheels,
    /// all driven, the front two pairs steering; slow to get going and to stop; its engine, drive, suspension and
    /// tyres are picked
    /// (<see cref="VehicleParts.Dromedary"/>). A fenced deck at y 10 with a fenced pocket over each wheel, the driver's cabin at the
    /// front in the middle (a body box of its own) and a 9.2 by 13.8 m ramp across the whole stern, stowed under the deck: it slides out and tilts to the ground (about 15
    /// degrees on flat ground, the hull kneeling) behind a gate that closes the stern while it is stowed
    /// (art/build_dromedary.py makes the meshes). Twelve turret nodes: one in each wheel's pocket near its outer edge facing out, and one either side
    /// of the cabin facing ahead, so the barrels reach past the fence. It runs over
    /// whoever it closes on (40 t: past the impacts' heavy mass, nobody stops it).
    /// </summary>
    static VehicleDefinition Dromedary(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(100, 20, 300),
        Mass = 37000,
        // A crew and some cargo; a full deck sits it lower.
        DesignLoad = 2000,
        Health = 4000,
        CentreOfMass = new Vector3(0, -8, 0),
        // Slow to stop for its 40 t, yet enough to hold it on the slopes it climbs (the brakes hold against gravity only up to their force).
        Braking = 40,
        Impacts = Impacts,
        MaxSteer = 0.35f,
        Parts = [new VehiclePart("meitou_dromedary_body.mesh")],
        Wheels = DromedaryWheels(),
        // As thick for its 2.6 m wheels as the cars' for theirs.
        Drivetrain = Drivetrain with { Height = -12.5f, Radius = 1 },
        Boxes = [new BodyBox(new Vector3(0, 24, 128), new Vector3(30, 28, 36))],
        // A 13.8 m plate stowed under the deck (its hinge 0.8 under the planks), sliding out of the stern and tilting to the ground: kneeling
        // 35 cm (within the stock suspension's travel), on flat ground it lands at about 15 degrees; at most 26 degrees over a dip. The gate
        // closes the stern while it is stowed, as high as the bulwark.
        Ramp = new RampDefinition(new Vector3(0, 9.2f, -150), 92, 138)
        {
            Slides = true, Lowered = 0.45f, Kneel = 3.5f, Seconds = 9, Mesh = "meitou_dromedary_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "meitou_dromedary_gate.mesh" },
        },
        Deck = new DeckDefinition(new Vector2(-46, -146), new Vector2(46, 146), 10) { Pockets = DromedaryPockets() },
        Mounts = DromedaryMounts(),
        // A 40 t hull's big diesel: louder, heard 300 m off.
        EngineSound = new EngineSoundDefinition(650, 2200) { Kind = EngineKind.Diesel, VolumeDb = 6, Reach = 3000 },
        // A ship's horn: one low, brassy note, heard far.
        Horn = new HornDefinition { Pitch = 110, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The two stacks at the cabin's back corners, their tops turned back (art/build_dromedary.py).
        Exhausts = Pair(18.5f, 58.5f, 111.6f, new Vector3(0, 2.5f, -1.4f), 2.5f),
        // The lamps on the ram beam's brackets at the bow, their glass at z 153.6 (art/build_dromedary.py).
        Lights = HeadLights(40, 3.5f, 154),
        // Over the wheelhouse roof's back between the stacks.
        WreckFire = new Vector3(0, 42, 116),
        WreckFireSize = 40,
        Options = VehicleParts.Dromedary(),
        // The driver's chair in the cabin, its door at the back; the clip puts the hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, 10, 130)) { Name = "Driver", Driver = true, Side = -1, Exit = new Vector3(0, 10, 100) }],
    };

    /// <summary>
    /// The Pelican, a landing craft after the D-day LCVP: a 4.4 by 13 m flat-bottomed hull (its physics box 44 by 14 by 130), 12 t, floating
    /// 0.9 m deep; its engine and screw are picked (<see cref="VehicleParts.Pelican"/>: the Tidewater V8, 150 kW, makes it 12 t and about
    /// 4.5 m/s); a well deck at y 7 between high sides, the coxswain's open armoured station across the stern under an awning (a body box),
    /// a lamp on each bow post and a 3 by 2.2 m bow ramp, lowered at the shore or in the water (to 1 m under it, for swimmers); it runs onto
    /// the beach and stops there (art/build_pelican.py makes the meshes).
    /// </summary>
    static VehicleDefinition Pelican(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(44, 14, 130),
        Mass = 10900,
        // The coxswain and a few aboard; a full well deck sits it deeper.
        DesignLoad = 600,
        Health = 2000,
        CentreOfMass = new Vector3(0, -4, 0),
        Hull = new WaterHull { Draft = 9, Drag = 150, SideDrag = 30, TurnRate = 0.35f, Beaches = true, Class = HullClass.Carrier },
        // Its screw astern.
        Braking = 12,
        Parts = [new VehiclePart("meitou_pelican_body.mesh")],
        Boxes = [new BodyBox(new Vector3(0, 17, -55), new Vector3(40, 20, 16))],
        // The engine's hatch in the station.
        WreckFire = new Vector3(13, 16, -55),
        WreckFireSize = 20,
        // The lamps on the bow posts either side of the ramp (art/build_pelican.py).
        Lights = HeadLights(20.5f, 29, 65),
        // The stack at the station's right back corner, up and back (art/build_pelican.py).
        Exhausts = [new ExhaustPipe(new Vector3(16, 38, -62.4f), new Vector3(0, 1, -0.6f)) { Scale = 2 }],
        Ramp = new RampDefinition(new Vector3(0, 7, 65), 30, 22) { Lowered = 0.35f, AtFront = true, Mesh = "meitou_pelican_ramp.mesh" },
        Deck = new DeckDefinition(new Vector2(-19, -62), new Vector2(19, 62), 7),
        EngineSound = new EngineSoundDefinition(650, 2800) { Kind = EngineKind.Diesel, VolumeDb = 4, Reach = 2500 },
        // A boat's horn: two low notes a fifth apart.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.5f, Harmonics = 14, VolumeDb = 4, Reach = 3500 },
        Options = VehicleParts.Pelican(),
        // The coxswain's seat in the station behind its wheel (its cushion's top at y 11.5, its middle at z -54.5); he steps out onto the
        // well deck in front of it.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 7, -56)) { Name = "Coxswain", Driver = true, Side = -1, Exit = new Vector3(0, 7, -38) },
        ],
    };

    /// <summary>
    /// The Goby: a 5.5 m flat-bottomed plank skiff patched with steel, a fast scout (its physics box 18 by 6 by 55), floating 15 cm deep. A
    /// bench for two behind a console on the driver's side, a 5 by 5 inventory without stacking, a lantern on a post on its foredeck, a scrap
    /// engine clamped on its transom; the space ahead of the console takes one of its attachments (art/build_goby.py makes its meshes). A
    /// 350 kg hull; its engine and screw are picked (<see cref="VehicleParts.Goby"/>: the scrap twin makes it 395 kg, 15 kW, 30 km/h).
    /// </summary>
    static VehicleDefinition Goby(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(18, 6, 55),
        Mass = 350,
        // Two aboard with their gear: a light hull sinks fast under more, and its floor (y 0) has to stay over the water.
        DesignLoad = 300,
        Health = 350,
        CentreOfMass = new Vector3(0, -1.5f, -3),
        Power = VehiclePower.Engine(15000),
        TopSpeed = 30 / 0.36f,
        // A planing skiff: the scrap twin just reaches its 30 km/h cap.
        Hull = new WaterHull { Draft = 1.5f, Drag = 2.2f, SideDrag = 25, TurnRate = 0.9f },
        // Its screw astern.
        Braking = 30,
        Parts = [new VehiclePart("meitou_goby_body.mesh")],
        // The bench's cushion's top at y 4.5, its middle at z -12: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.6f, 0, -13.5f)) { Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.6f, 0, -13.5f)) { Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern on the bow post (art/build_goby.py), lighting the water ahead.
        Lights = [Lantern(new Vector3(0, 7, 25.6f))],
        EngineSound = new EngineSoundDefinition(1400, 6500) { Kind = EngineKind.TwoStrokeTwin, Reach = 1200 },
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 560, Interval = 1.2f, Harmonics = 5 },
        // The pipe over the engine, up and back (art/build_goby.py).
        Exhausts = [new ExhaustPipe(new Vector3(2.4f, 11.6f, -30.6f), new Vector3(0, 1, -1))],
        // The engine on the transom.
        WreckFire = new Vector3(0, 8.8f, -29),
        WreckFireSize = 8,
        Attachments = GobyAttachments(),
        Options = VehicleParts.Goby(),
    };

    /// <summary>
    /// What the Goby takes ahead of its console (art/build_goby.py): a second bench (its cushion's middle at z 8), or crates on the floor and
    /// the foredeck (a 20 by 20 inventory, stacking).
    /// </summary>
    static AttachmentDefinition[] GobyAttachments() =>
    [
        new AttachmentDefinition("seats")
        {
            Name = "2 seats",
            Mass = 2 * SeatMass,
            Parts = [new VehiclePart("meitou_goby_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-3.6f, 0, 6.5f)) { Name = "Front right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(3.6f, 0, 6.5f)) { Name = "Front left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("cargo")
        {
            Name = "Cargo boxes",
            Mass = 60,
            Parts = [new VehiclePart("meitou_goby_cargo.mesh")],
            Inventory = new InventoryDefinition(20, 20),
        },
    ];

    /// <summary>
    /// The Cod: a 9 m plank sampan, a common workhorse (its physics box 24 by 8 by 90), floating 35 cm deep. The helmsman sits on the stern
    /// deck's edge by the tiller of a scrap engine on a pivot (a long shaft over the transom), two more on a thwart under an arched straw-mat
    /// canopy; a 10 by 10 inventory without stacking, a lantern on a bamboo pole at the bow; the floor between the canopy and the bow deck
    /// takes one of its attachments (art/build_cod.py makes its meshes). A 1500 kg hull; its engine and screw are picked
    /// (<see cref="VehicleParts.Cod"/>: the thumper single makes it 1650 kg, 20 kW, 16 km/h).
    /// </summary>
    static VehicleDefinition Cod(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(24, 8, 90),
        Mass = 1500,
        // Its crew and a load of goods: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 800,
        Health = 900,
        CentreOfMass = new Vector3(0, -2, -3),
        Power = VehiclePower.Engine(20000),
        TopSpeed = 16 / 0.36f,
        Hull = new WaterHull { Draft = 3.5f, Drag = 18, SideDrag = 30, TurnRate = 0.55f },
        Braking = 14,
        Parts = [new VehiclePart("meitou_cod_body.mesh")],
        // Everyone's feet on the floor (y 0.6), the seats' tops 4.5 over it: the stern deck's edge (its middle at z -29.5) and the thwart
        // under the canopy (z -12); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 0.6f, -31)) { Name = "Helmsman", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(-4.5f, 0.6f, -13.5f)) { Name = "Thwart right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.5f, 0.6f, -13.5f)) { Name = "Thwart left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The lantern on the bow pole (art/build_cod.py).
        Lights = [Lantern(new Vector3(0, 13.4f, 43.2f))],
        EngineSound = new EngineSoundDefinition(450, 1900) { Kind = EngineKind.Diesel, Reach = 1500 },
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        // The pipe over the engine on the stern deck, up and back (art/build_cod.py).
        Exhausts = [new ExhaustPipe(new Vector3(3.2f, 18.4f, -41.8f), new Vector3(0, 1, -1))],
        // The engine's head.
        WreckFire = new Vector3(0, 14.8f, -40),
        WreckFireSize = 12,
        Attachments = CodAttachments(),
        Options = VehicleParts.Cod(),
    };

    /// <summary>
    /// What the Cod takes between its canopy and its bow deck (art/build_cod.py): two thwarts for four (their middles at z 15 and 23), cargo
    /// under a net (a 30 by 30 inventory, stacking), or a crossbow turret on a pedestal with its gunner on a stool ahead of it.
    /// </summary>
    static AttachmentDefinition[] CodAttachments() =>
    [
        new AttachmentDefinition("seats")
        {
            Name = "4 seats",
            Mass = 4 * SeatMass,
            Parts = [new VehiclePart("meitou_cod_seats.mesh")],
            Seats =
            [
                new SeatDefinition(new Vector3(-4, 0.6f, 13.5f)) { Name = "Row 1 right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(4, 0.6f, 13.5f)) { Name = "Row 1 left", Side = 1, Secured = false },
                new SeatDefinition(new Vector3(-4, 0.6f, 21.5f)) { Name = "Row 2 right", Side = -1, Secured = false },
                new SeatDefinition(new Vector3(4, 0.6f, 21.5f)) { Name = "Row 2 left", Side = 1, Secured = false },
            ],
        },
        new AttachmentDefinition("cargo")
        {
            Name = "Cargo",
            Mass = 150,
            Parts = [new VehiclePart("meitou_cod_cargo.mesh")],
            Inventory = new InventoryDefinition(30, 30),
        },
        new AttachmentDefinition("turret")
        {
            Name = "Turret",
            Mass = TurretMass + 40,
            Parts = [new VehiclePart("meitou_cod_turret.mesh")],
            // The turret's foot on the pedestal's ring, 3.5 behind and 8.3 over the gunner's feet (as the Puma's); the stool's middle at z 21.5.
            Seats =
            [
                new SeatDefinition(new Vector3(0, 0.6f, 20))
                {
                    Name = "Gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 8.9f, 16.5f), 0),
                },
            ],
        },
    ];

    /// <summary>
    /// The Dogfish: a 22 m steel corvette on the lines of the wartime escort ones, much smaller (its physics box 50 by 24 by 220), floating
    /// 1.4 m deep: a fighter, or a trader and a boarding vessel, by what its two attachment points take (the main deck aft, the forecastle).
    /// The bridge at the forecastle's break seats the helmsman and two more on a bench, a lookout sits on each wing; a 10 by 10 inventory
    /// without stacking; a searchlight on the bridge's roof and a lamp either side of the bow; a raked funnel (art/build_dogfish.py makes its
    /// meshes). A 35 t hull; its engine and screw are picked (<see cref="VehicleParts.Dogfish"/>: the marine diesel makes it 37.5 t, 300 kW,
    /// 23 km/h).
    /// </summary>
    static VehicleDefinition Dogfish(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(50, 24, 220),
        Mass = 35000,
        // Its crew, their gear and some stores.
        DesignLoad = 2000,
        Health = 3500,
        CentreOfMass = new Vector3(0, -6, 0),
        Power = VehiclePower.Engine(300000),
        TopSpeed = 23 / 0.36f,
        Hull = new WaterHull { Draft = 14, Drag = 100, SideDrag = 30, TurnRate = 0.3f, Class = HullClass.Medium },
        Braking = 8,
        Parts = [new VehiclePart("meitou_dogfish_body.mesh")],
        // The bridge on the forecastle's level, and the casing with the funnel behind it.
        Boxes =
        [
            new BodyBox(new Vector3(0, 25.5f, 24), new Vector3(28, 27, 32)),
            new BodyBox(new Vector3(0, 22, -8), new Vector3(20, 20, 28)),
        ],
        // All on the forecastle's level (y 18.6), their seats' tops 4.5 over it: the helmsman's chair (its middle at z 29.5), the bench at
        // the bridge's back (z 13.5) and a lookout's chair on each wing (z 28.5); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 18.6f, 28)) { Name = "Helmsman", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(-7, 18.6f, 12)) { Name = "Bridge right", Side = -1 },
            new SeatDefinition(new Vector3(7, 18.6f, 12)) { Name = "Bridge left", Side = 1 },
            new SeatDefinition(new Vector3(-19.5f, 18.6f, 27)) { Name = "Lookout right", Side = -1 },
            new SeatDefinition(new Vector3(19.5f, 18.6f, 27)) { Name = "Lookout left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The searchlight on the bridge's roof, reaching far ahead, and the lamps either side of the bow (art/build_dogfish.py).
        Lights =
        [
            new VehicleLight(new Vector3(0, 40.7f, 38.6f), new Vector3(0, -0.2f, 1)) { Radius = 700, Inner = 12 * MathF.PI / 180, Outer = 40 * MathF.PI / 180 },
            .. HeadLights(5, 25.2f, 99.2f),
        ],
        EngineSound = new EngineSoundDefinition(450, 1700) { Kind = EngineKind.Diesel, VolumeDb = 5, Reach = 3000 },
        // A warship's horn: one low note, heard far.
        Horn = new HornDefinition { Pitch = 130, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The funnel's top, up and a little back (art/build_dogfish.py): a ship's thick smoke.
        Exhausts = [new ExhaustPipe(new Vector3(0, 45.5f, -11.6f), new Vector3(0, 1, -0.2f)) { Scale = 6 }],
        // The casing's skylight over the engine.
        WreckFire = new Vector3(0, 22.6f, -18),
        WreckFireSize = 28,
        Points =
        [
            new AttachmentPoint("aft") { Name = "Aft deck", Attachments = DogfishAft() },
            new AttachmentPoint("fore") { Name = "Forecastle", Attachments = DogfishFore() },
        ],
        Options = VehicleParts.Dogfish(),
    };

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
    /// What the Dogfish's main deck takes aft (its top at y 11.5; art/build_dogfish.py): a crew cabin (ten seats in five rows either side of
    /// an aisle, held in), cargo under a derrick (a 30 by 30 inventory, stacking), or three crossbow turrets in gun tubs (one each side facing
    /// out, one at the stern facing astern).
    /// </summary>
    static AttachmentDefinition[] DogfishAft()
    {
        float[] rows = [-36, -46, -56, -66, -76];
        const float deck = 11.5f;
        return
        [
            new AttachmentDefinition("cabin")
            {
                Name = "Crew cabin",
                Mass = 2500,
                Parts = [new VehiclePart("meitou_dogfish_aft_cabin.mesh")],
                Seats =
                [
                    .. rows.SelectMany((z, i) => new[]
                    {
                        new SeatDefinition(new Vector3(-7, deck, z - 1.5f)) { Name = $"Cabin {i + 1} right", Side = -1 },
                        new SeatDefinition(new Vector3(7, deck, z - 1.5f)) { Name = $"Cabin {i + 1} left", Side = 1 },
                    }),
                ],
            },
            new AttachmentDefinition("cargo")
            {
                Name = "Cargo",
                Mass = 1500,
                Parts = [new VehiclePart("meitou_dogfish_aft_cargo.mesh")],
                Inventory = new InventoryDefinition(30, 30),
            },
            new AttachmentDefinition("turrets")
            {
                Name = "3 turrets",
                Mass = 1200,
                Parts = [new VehiclePart("meitou_dogfish_aft_turrets.mesh")],
                Seats =
                [
                    Gunner("Right gunner", new Vector3(-14, deck + 8.3f, -52), deck, -MathF.PI / 2),
                    Gunner("Left gunner", new Vector3(14, deck + 8.3f, -52), deck, MathF.PI / 2),
                    Gunner("Stern gunner", new Vector3(0, deck + 8.3f, -90), deck, MathF.PI),
                ],
            },
        ];
    }

    /// <summary>
    /// What the Dogfish's forecastle takes (its top at y 18.6; art/build_dogfish.py): two benches of three facing ahead (their middles at z
    /// 56 and 66), or two crossbow turrets in gun tubs facing ahead, the rear one on a bandstand 5 higher to fire over the front one.
    /// </summary>
    static AttachmentDefinition[] DogfishFore()
    {
        const float deck = 18.6f, bandstand = deck + 5;
        float[] rows = [56, 66], across = [-6, 0, 6];
        string[] places = ["right", "middle", "left"];
        return
        [
            new AttachmentDefinition("seats")
            {
                Name = "6 seats",
                Mass = 150,
                Parts = [new VehiclePart("meitou_dogfish_fore_seats.mesh")],
                Seats =
                [
                    .. rows.SelectMany((z, r) => across.Select((x, i) =>
                        new SeatDefinition(new Vector3(x, deck, z - 1.5f)) { Name = $"Bench {r + 1} {places[i]}", Side = x > 0 ? 1 : -1, Secured = false })),
                ],
            },
            new AttachmentDefinition("turrets")
            {
                Name = "2 turrets",
                Mass = 900,
                Parts = [new VehiclePart("meitou_dogfish_fore_turrets.mesh")],
                Seats =
                [
                    Gunner("Bandstand gunner", new Vector3(0, bandstand + 8.3f, 62), bandstand, 0),
                    Gunner("Bow gunner", new Vector3(0, deck + 8.3f, 86), deck, 0),
                ],
            },
        ];
    }

    /// <summary>
    /// The Dugong, a carrier barge loosely after the first aircraft carriers: a 12 by 40 m steel pontoon (its physics box 120 by 32 by 400),
    /// floating 1.6 m deep, with a plank deck at y 16 carried over it on a lattice; slow. Five fenced gun pockets hang off each side of the
    /// deck, a turret node in each facing out and one at each bow corner facing ahead; the helmsman sits alone in the wheelhouse on a tall
    /// tower at the stern (a body box), a stack up each of its back corners. A 9 by 14 m ramp across the bow is stowed under the deck behind
    /// a gate: it slides out and tilts down to the shore the barge has run onto, or to 1 m under the water afloat
    /// (art/build_dugong.py makes the meshes). No lamps yet. A 120 t hull; its engine and screw are picked
    /// (<see cref="VehicleParts.Dugong"/>: the twin diesels make it 126 t, 400 kW, 10 km/h).
    /// </summary>
    static VehicleDefinition Dugong(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(120, 32, 400),
        Mass = 120000,
        // A crew and a few vehicles; a full deck sits it deeper.
        DesignLoad = 8000,
        Health = 6000,
        CentreOfMass = new Vector3(0, -10, 0),
        Power = VehiclePower.Engine(400000),
        TopSpeed = 10 / 0.36f,
        Hull = new WaterHull { Draft = 16, Drag = 1600, SideDrag = 30, TurnRate = 0.15f, Beaches = true, Class = HullClass.Carrier },
        // Its screws astern: slow to stop.
        Braking = 5,
        Parts = [new VehiclePart("meitou_dugong_body.mesh")],
        Boxes = [new BodyBox(new Vector3(0, 38, -185), new Vector3(30, 44, 26))],
        // A 14 m plate stowed under the planks (its hinge 0.8 under them), sliding out of the bow and tilting down: about 13 degrees to a bed
        // level with its bottom. The gate closes the bow while it is stowed, as high as the rails.
        Ramp = new RampDefinition(new Vector3(0, 15.2f, 200), 90, 140)
        {
            Slides = true, AtFront = true, Lowered = 0.45f, Seconds = 10, Mesh = "meitou_dugong_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "meitou_dugong_gate.mesh" },
        },
        Deck = new DeckDefinition(new Vector2(-54, -196), new Vector2(54, 196), 16) { Pockets = DugongPockets() },
        Mounts = DugongMounts(),
        EngineSound = new EngineSoundDefinition(380, 1300) { Kind = EngineKind.Diesel, VolumeDb = 7, Reach = 3500 },
        // A big ship's horn: one very low note, heard far.
        Horn = new HornDefinition { Pitch = 85, Interval = 1, Harmonics = 18, VolumeDb = 7, Reach = 5000 },
        // The stacks up the tower's back corners, up and back (art/build_dugong.py): a ship's thick smoke.
        Exhausts = Pair(12, 72, -198.6f, new Vector3(0, 1, -0.3f), 4),
        // The engine's house under the tower, at the deck's stern edge.
        WreckFire = new Vector3(0, 17, -168),
        WreckFireSize = 45,
        Options = VehicleParts.Dugong(),
        // The helmsman's chair in the wheelhouse (its floor at y 40, the chair's middle at z -183.5); he gets out onto the deck before the
        // tower's door.
        Seats = [new SeatDefinition(new Vector3(0, 40, -185)) { Name = "Helmsman", Driver = true, Side = -1, Exit = new Vector3(0, 16, -160) }],
    };

    /// <summary>
    /// The Dugong's gun pockets along z (units).
    /// </summary>
    static readonly float[] DugongPocketZ = [-150, -90, -30, 30, 90];

    /// <summary>
    /// A pocket off each side of the Dugong's deck at each of <see cref="DugongPocketZ"/>: from the deck's side out to x 70, 15 either way.
    /// </summary>
    static DeckArea[] DugongPockets() =>
    [
        .. DugongPocketZ.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(54, z - 15), new Vector2(70, z + 15)),
            new DeckArea(new Vector2(-70, z - 15), new Vector2(-54, z + 15)),
        }),
    ];

    /// <summary>
    /// The Dugong's turret nodes: one in each pocket at x +-64 facing out, and one at each bow corner beside the ramp facing ahead.
    /// </summary>
    static VehicleMount[] DugongMounts() =>
    [
        .. DugongPocketZ.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(64, 16, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-64, 16, z), -MathF.PI / 2),
        }),
        new VehicleMount(new Vector3(50, 16, 188), 0),
        new VehicleMount(new Vector3(-50, 16, 188), 0),
    ];

    /// <summary>
    /// A boat's lantern at <paramref name="at"/>: a warm, soft lamp lighting the water ahead and round the bow, not a headlamp's beam.
    /// </summary>
    static VehicleLight Lantern(Vector3 at) => new(at + new Vector3(0, 0, 1.2f), new Vector3(0, -0.35f, 1))
    {
        Brightness = 0.7f, Radius = 300, Inner = 40 * MathF.PI / 180, Outer = 110 * MathF.PI / 180,
    };

    /// <summary>
    /// The Dromedary's axles along z (units).
    /// </summary>
    static readonly float[] DromedaryAxles = [120, 60, 0, -60, -120];

    /// <summary>
    /// A pocket over each of the barge's wheels: from the deck's side out to x 64, the axle's z +-17 (mirrored on the left).
    /// </summary>
    static DeckArea[] DromedaryPockets() =>
    [
        .. DromedaryAxles.SelectMany(z => new[]
        {
            new DeckArea(new Vector2(46, z - 17), new Vector2(64, z + 17)),
            new DeckArea(new Vector2(-64, z - 17), new Vector2(-46, z + 17)),
        }),
    ];

    /// <summary>
    /// The Dromedary's turret nodes: over each wheel at x +-60 (near the pocket's edge) facing out, and either side of the cabin facing ahead.
    /// </summary>
    static VehicleMount[] DromedaryMounts() =>
    [
        .. DromedaryAxles.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(60, 10, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-60, 10, z), -MathF.PI / 2),
        }),
        new VehicleMount(new Vector3(31, 10, 141), 0),
        new VehicleMount(new Vector3(-31, 10, 141), 0),
    ];

    /// <summary>
    /// The Dromedary's ten wheels, five pairs at z 0, +-60 and +-120 (the front two pairs steer, all are driven), the left ones mirrored; a long
    /// travel resting at its middle, so they droop 0.7 m into a dip and keep the long hull on its wheels over uneven ground.
    /// </summary>
    static WheelDefinition[] DromedaryWheels()
    {
        const float x = 56, y = -10, radius = 13;
        var wheels = new List<WheelDefinition>();
        foreach (float z in new[] { 120f, 60f, 0f, -60f, -120f })
        {
            var wheel = new WheelDefinition(new Vector3(x, y, z), radius)
            {
                Travel = 14, Rest = 0.5f, Width = 10, Steers = z > 30, Driven = true, Mesh = "meitou_dromedary_wheel.mesh",
            };
            wheels.Add(wheel);
            wheels.Add(wheel with { Mount = new Vector3(-x, y, z), Mirrored = true });
        }

        return [.. wheels];
    }

    /// <summary>
    /// The Cart: a hand cart 0.9 m wide and 1.6 m long, pushed by its bar (art/build_cart.py makes the meshes and has these numbers). It
    /// drives as any ground vehicle does, on its pusher's strength: two big wheels under its back (driven: where the push goes), two
    /// casters under its nose that steer it, a turning circle of about 1.8 m. Its only seat is a walking one (the framework's): the pusher
    /// walks 36 cm behind the bar. Big narrow wheels roll easier over sand than a car's. A 20 by 20 inventory, stacking.
    /// </summary>
    static VehicleDefinition Cart(string id, string name)
    {
        const float ground = -5, radius = 3.5f, wheelX = 5.3f, axleZ = -2, caster = 1.4f, casterX = 2.6f, casterZ = 6.5f;
        // The wheels' centres stand this far under their mounts at rest (the travel past its rest share).
        const float travel = 1.5f, drop = travel * 0.6f;
        const string wheel = "meitou_cart_wheel.mesh", small = "meitou_cart_caster.mesh";
        var big = new WheelDefinition(new Vector3(wheelX, ground + radius + drop, axleZ), radius)
        {
            Travel = travel, Frequency = 3, Damping = 0.5f, Driven = true, Mesh = wheel,
        };
        var front = new WheelDefinition(new Vector3(casterX, ground + caster + drop, casterZ), caster)
        {
            Travel = travel, Frequency = 3, Damping = 0.5f, Steers = true, Mesh = small,
        };
        var rolling = GroundResponse.Default;
        return new(id)
        {
            Name = name,
            Size = new Vector3(9, 8, 16),
            Mass = 45,
            DesignLoad = 60,
            Health = 200,
            CentreOfMass = new Vector3(0, -2.5f, 0),
            Power = VehiclePower.Manual(2),
            // Past any runner's: its pusher's legs set its pace (the framework's walking seats).
            TopSpeed = 150,
            MaxSteer = 0.45f,
            Braking = 30,
            Ground = new GroundResponse(
            [
                .. Enum.GetValues<Meitou.Data.World.GroundType>().Take(GroundResponse.Count)
                    .Select(type => rolling[type] with { Rolling = MathF.Min(rolling[type].Rolling, 0.07f) }),
            ]),
            Parts = [new VehiclePart("meitou_cart_body.mesh")],
            Wheels =
            [
                front, front with { Mount = front.Mount with { X = -casterX }, Mirrored = true },
                big, big with { Mount = big.Mount with { X = -wheelX }, Mirrored = true },
            ],
            Seats = [new SeatDefinition(new Vector3(0, ground, -13 - 3.6f)) { Name = "Push", Driver = true, Walks = true }],
            Inventory = new InventoryDefinition(20, 20),
            Horn = null,
        };
    }

    /// <summary>
    /// The Rickshaw: a carriage on two tall wheels pulled by a team of up to four, 1.5 m wide and 5 m long with its pulling frame
    /// (art/build_rickshaw.py makes the meshes and has these numbers). Four walking seats (the framework's) in two lanes of two between
    /// the frame's poles, behind its front and its middle bar (nobody behind the one by the footboard), any of them
    /// driving it where it is told: they are its engine, each adding its strength's work, and it goes no faster than the slowest of them runs. Twice a
    /// pedaller's work each, as the Cart's pusher: four of strength 100 make 3.2 kW (4.3 hp), under a third of the weakest car
    /// engine's 11 kW, on a fifth of its mass; four of strength 40 make 1.6 kW, one alone 0.4. It rides on its
    /// two wheels (driven: where the pull goes) and, at the front, on its team: two wheels that are not drawn stand for them and steer
    /// it (a turning circle of about 6.8 m). One attachment, never none: the Seat (a cushioned bench under a hood for one, not held in)
    /// or the Cargo (a 35 by 35 inventory, stacking). A paper lantern by its footboard.
    /// </summary>
    static VehicleDefinition Rickshaw(string id, string name)
    {
        const float ground = -8, radius = 5.5f, wheelX = 7.4f, axleZ = -18, lane = 3.1f, floor = -1.6f;
        const float travel = 1.5f, drop = travel * 0.6f;
        float[] rows = [19, 7];
        string[] rowNames = ["front", "back"];
        var big = new WheelDefinition(new Vector3(wheelX, ground + radius + drop, axleZ), radius)
        {
            Travel = travel, Frequency = 3, Damping = 0.5f, Driven = true, Mesh = "meitou_rickshaw_wheel.mesh",
        };
        // The team at the front, as two wheels under its first row: they carry the frame and turn it.
        var team = new WheelDefinition(new Vector3(lane, ground + 3 + drop, rows[0]), 3) { Travel = travel, Frequency = 3, Damping = 0.5f, Steers = true };
        var rolling = GroundResponse.Default;
        return new(id)
        {
            Name = name,
            Size = new Vector3(15, 12, 50),
            Mass = 110,
            DesignLoad = 120,
            Health = 350,
            CentreOfMass = new Vector3(0, -4, -13),
            Power = VehiclePower.Manual(2),
            // Past any runner's: its team's legs set its pace.
            TopSpeed = 150,
            MaxSteer = 0.5f,
            Braking = 30,
            Ground = new GroundResponse(
            [
                .. Enum.GetValues<Meitou.Data.World.GroundType>().Take(GroundResponse.Count)
                    .Select(type => rolling[type] with { Rolling = MathF.Min(rolling[type].Rolling, 0.07f) }),
            ]),
            Parts = [new VehiclePart("meitou_rickshaw_body.mesh")],
            Wheels =
            [
                team, team with { Mount = team.Mount with { X = -lane } },
                big, big with { Mount = big.Mount with { X = -wheelX }, Mirrored = true },
            ],
            Seats =
            [
                .. rows.SelectMany((z, row) => new[]
                {
                    new SeatDefinition(new Vector3(-lane, ground, z)) { Name = $"Pull: {rowNames[row]} left", Walks = true, Driver = row == 0 },
                    new SeatDefinition(new Vector3(lane, ground, z)) { Name = $"Pull: {rowNames[row]} right", Walks = true, Side = 1 },
                }),
            ],
            Points =
            [
                new AttachmentPoint("carriage")
                {
                    Name = "Carriage",
                    Required = true,
                    Attachments =
                    [
                        new AttachmentDefinition("seat")
                        {
                            Name = "Seat",
                            Mass = 25,
                            Parts = [new VehiclePart("meitou_rickshaw_seat.mesh")],
                            Seats = [new SeatDefinition(new Vector3(0, floor, -21)) { Name = "Passenger", Secured = false }],
                        },
                        new AttachmentDefinition("cargo")
                        {
                            Name = "Cargo",
                            Mass = 40,
                            Parts = [new VehiclePart("meitou_rickshaw_cargo.mesh")],
                            Inventory = new InventoryDefinition(35, 35),
                        },
                    ],
                },
            ],
            Lights = [Lantern(new Vector3(-5.6f, 6.8f, -11.1f))],
            Horn = null,
        };
    }

    /// <summary>
    /// The Rat's frame: its box, mass and centre of mass.
    /// </summary>
    static VehicleDefinition Frame(string id, string name, VehiclePower power) => new(id)
    {
        Name = name,
        Size = new Vector3(18, 6, 34),
        Mass = 700,
        Health = 500,
        CentreOfMass = new Vector3(0, -2, 0),
        Power = power,
    };

    /// <summary>
    /// The Rat's four wheels, 3.2 m apart, the ground 7 under its origin at rest: a narrow front pair of radius 3.3 at x +-7.6 that steers,
    /// a wider rear pair of radius 4.2 on fat tyres at x +-9.4, driven (VehicleParts' 4x4 drives all), with their own mesh; the left ones
    /// mirrored (art/build_rat.py).
    /// </summary>
    static WheelDefinition[] RatWheels()
    {
        // The mounts a radius over the same line, so the frame sits level on wheels of two sizes.
        const float frontX = 7.6f, rearX = 9.4f, z = 16, ground = -7;
        var front = new WheelDefinition(Vector3.Zero, 3.3f) { Width = 2.4f, Steers = true, Mesh = "meitou_rat_wheel.mesh" };
        var rear = new WheelDefinition(Vector3.Zero, 4.2f) { Width = 3.4f, Driven = true, Mesh = "meitou_rat_wheel_rear.mesh" };
        return
        [
            front with { Mount = new Vector3(frontX, ground + front.Radius, z) },
            front with { Mount = new Vector3(-frontX, ground + front.Radius, z), Mirrored = true },
            rear with { Mount = new Vector3(rearX, ground + rear.Radius, -z) },
            rear with { Mount = new Vector3(-rearX, ground + rear.Radius, -z), Mirrored = true },
        ];
    }
}
