using System.Globalization;
using System.Numerics;
using Meitou.Modding;
using VehicleFramework;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The test vehicles: the Rat (a two-seat buggy with an engine and an attachment bay), the Geep (a one-seat scout), the Puma (a muscle
/// pickup with an attachment bed), the Mule (a medium truck whose frame takes an attachment), the Cart (pedalled by its
/// driver's strength), the Kayak, the Dromedary (the land barge) and the Pelican (the landing craft); the <c>mb-spawn</c> console command that
/// puts an empty one at the middle of the camera's view and <c>mb-recover</c> that moves the selected one there.
/// </summary>
public sealed class MadBeepMod : IMod
{
    /// <summary>
    /// The vehicles' ids: the Rat, the Cart, the Kayak, the Dromedary, the Pelican, the Geep, the Puma and the Mule.
    /// </summary>
    public const string RatId = "meitou-rat", CartId = "meitou-cart", KayakId = "meitou-kayak", DromedaryId = "meitou-dromedary",
        PelicanId = "meitou-pelican", GeepId = "meitou-geep", PumaId = "meitou-puma", MuleId = "meitou-mule";

    /// <summary>
    /// The vehicles by the name <c>mb-spawn</c> takes (any case).
    /// </summary>
    static readonly Dictionary<string, string> Names = new(StringComparer.OrdinalIgnoreCase)
    {
        ["rat"] = RatId, ["geep"] = GeepId, ["puma"] = PumaId, ["mule"] = MuleId, ["cart"] = CartId, ["kayak"] = KayakId, ["dromedary"] = DromedaryId, ["pelican"] = PelicanId,
    };

    /// <summary>
    /// The vehicle framework (set in <see cref="Initialize"/>).
    /// </summary>
    VehicleFrameworkMod? _vehicles;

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
    /// Registers the vehicles and the console command.
    /// </summary>
    public void Initialize(ModContext c)
    {
        var vehicles = c.Dependency<VehicleFrameworkMod>(VehicleFrameworkMod.Id)
            ?? throw new InvalidOperationException("The vehicle framework (VehicleFramework) is not loaded.");
        _vehicles = vehicles;
        vehicles.AddVehicle(Rat(RatId, "Rat"));
        vehicles.AddVehicle(Geep(GeepId, "Geep"));
        vehicles.AddVehicle(Puma(PumaId, "Puma"));
        vehicles.AddVehicle(Mule(MuleId, "Mule"));
        vehicles.AddVehicle(Cart(CartId, "Cart", VehiclePower.Manual(0.9f)) with { TopSpeed = 90, Mass = 120, DesignLoad = OneRider });
        vehicles.AddVehicle(Kayak(KayakId, "Kayak"));
        vehicles.AddVehicle(Dromedary(DromedaryId, "Dromedary"));
        vehicles.AddVehicle(Pelican(PelicanId, "Pelican"));
        c.AddConsoleCommand("mb-spawn", "mb-spawn <rat|geep|puma|mule|cart|kayak|dromedary|pelican>",
            "put an empty vehicle at the middle of the camera's view, with its stock parts: the Rat (buggy), the Geep (scout), the Puma "
            + "(muscle pickup), the Mule (truck), the Cart (its "
            + "driver's strength), the Kayak (on the nearest water), the Dromedary (land barge) or the Pelican (landing craft, on the nearest "
            + "water)", Spawn);
        c.AddConsoleCommand("mb-recover", "mb-recover [vehicle]",
            "move the selected vehicle (or vehicle [vehicle], its number in vehicles) upright to the nearest level spot round the middle of the "
            + "camera's view (a boat to the nearest water); its riders stay seated", Recover);
    }

    /// <summary>
    /// The Rat: a 4.4 m buggy frame (its physics box 18 by 6 by 44) under a roll cage, a short bonnet, four wheels of 0.4 m radius 3.2 m
    /// apart, the rear ones driven (VehicleParts' 4x4 drives all), the front ones steering, two headlamps on the bonnet, two bucket seats side by side (the driver's on its -x side) and behind them an empty bay for one of its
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
        Wheels = Wheels("meitou_rat_wheel.mesh", z: 16),
        Drivetrain = Drivetrain with { Height = -3.9f },
        Impacts = Impacts,
        // The sitting clip puts the hips 1.5 ahead of and 4.5 above the feet: the hips on the low cushion (its top at y 0, its middle at z
        // 3.9), the head under the roof bars; the legs, bent as the clip has them, reach below the floor pan.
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
        Options = VehicleParts.Geep(),
    };

    /// <summary>
    /// The Puma: a muscle car's front on a pickup's back, cobbled from scrap, 4.7 m long (its physics box 19 by 8 by 48); its rear wheels of
    /// 0.36 m radius driven, the front ones steering, 2.8 m apart. A bonnet with a scoop, two round headlamps in the grille's ends, a two-seat
    /// cab and a pickup bed behind it that takes one of its attachments; a 5 by 5 inventory of its own (art/build_puma.py makes its meshes). It
    /// hits the characters it runs into. A 1150 kg chassis; its engine, suspension and tyres are picked (<see cref="VehicleParts.Puma"/>: the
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
        Attachments = PumaAttachments(),
        Options = VehicleParts.Puma(),
    };

    /// <summary>
    /// What the Puma's bed takes (its floor at y -0.4, z -1.55 to -21.35; art/build_puma.py): four seats in two rows (their cushions' tops at y
    /// 2, their middles at z -6.35 and -14.95), cargo racks (a 20 by 20 inventory, stacking), or two crossbow turrets on pedestals down its middle,
    /// the rear one higher to fire over the front one, each gunner on a stool in front of theirs.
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
        new AttachmentDefinition("turrets")
        {
            Name = "2 turrets",
            Mass = 2 * TurretMass,
            Parts = [new VehiclePart("meitou_puma_turrets.mesh")],
            // The turrets' feet on the pedestals' rings; the gunners' stools' tops at y 1.
            Seats =
            [
                new SeatDefinition(new Vector3(0, -3.5f, -5.65f))
                {
                    Name = "Front gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 4.8f, -9.15f), 0),
                },
                new SeatDefinition(new Vector3(0, -3.5f, -14.25f))
                {
                    Name = "Rear gunner", Secured = false, Turret = new TurretSeat(CrossbowTurret, new Vector3(0, 6.8f, -18.35f), 0),
                },
            ],
        },
    ];

    /// <summary>
    /// The Puma's four wheels resting at (+-8.2, -3, 15.25) and (+-8.2, -3, -12.75) under the drawn axles (their mounts (1 - Rest) of the 2-unit travel above), radius
    /// 3.6: the rear ones driven, the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] PumaWheels()
    {
        const float x = 8.2f, front = 15.25f, rear = -12.75f, radius = 3.6f, travel = 2;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Mesh = "meitou_puma_wheel.mesh" };
        float y = -3 + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(x, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-x, y, rear), Driven = true, Mirrored = true },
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
    /// The Mule's four wheels resting at (+-9.4, -3, 25) and (+-9.4, -3, -18) under the drawn axles (their mounts (1 - Rest) of the 2.5-unit
    /// travel above), radius 5: the rear ones driven (VehicleParts' AWD drives all), the front ones steering, the left ones mirrored.
    /// </summary>
    static WheelDefinition[] MuleWheels()
    {
        const float x = 9.4f, front = 25, rear = -18, radius = 5, travel = 2.5f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Mesh = "meitou_mule_wheel.mesh" };
        float y = -3 + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(x, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-x, y, rear), Driven = true, Mirrored = true },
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
    static ExhaustPipe[] Pair(float x, float y, float z, Vector3 direction) =>
    [
        new ExhaustPipe(new Vector3(-x, y, z), direction with { X = -direction.X }),
        new ExhaustPipe(new Vector3(x, y, z), direction),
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
    /// The kayak: 0.7 by 0.4 by 4 m, floating 15 cm deep, paddled by its rider's strength, who sits on its floor (art/build_kayak.py).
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
        Parts = [new VehiclePart("meitou_kayak.mesh")],
        Seats = [new SeatDefinition(new Vector3(0, -1.2f, -3.5f)) { Name = "Paddler", Driver = true, Clip = "sitting idle" }],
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
        Exhausts = Pair(18.5f, 58.5f, 111.6f, new Vector3(0, 2.5f, -1.4f)),
        // The cabin roof's back between the stacks, over the engine.
        WreckFire = new Vector3(0, 38.2f, 116),
        Options = VehicleParts.Dromedary(),
        // The driver's chair in the cabin, its door at the back; the clip puts the hips 4.5 above and 1.5 ahead of the feet.
        Seats = [new SeatDefinition(new Vector3(0, 10, 130)) { Name = "Driver", Driver = true, Side = -1, Exit = new Vector3(0, 10, 100) }],
    };

    /// <summary>
    /// The Pelican, a landing craft after the D-day LCVP: a 4.4 by 13 m flat-bottomed hull (its physics box 44 by 14 by 130), 12 t, floating
    /// 0.9 m deep; its engine is picked (<see cref="VehicleParts.Pelican"/>: the Tidewater V8, 150 kW, makes it 12 t and about 4.5 m/s); a well deck at y 7 between high sides, the coxswain's armoured station across the stern (a body box) and a 3 by
    /// 2.2 m bow ramp, lowered at the shore or in the water (to 1 m under it, for swimmers); it runs onto the beach and stops there
    /// (art/build_pelican.py makes the meshes).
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
        Hull = new WaterHull { Draft = 9, Drag = 150, SideDrag = 30, TurnRate = 0.35f, Beaches = true },
        Parts = [new VehiclePart("meitou_pelican_body.mesh")],
        Boxes = [new BodyBox(new Vector3(0, 17, -55), new Vector3(40, 20, 16))],
        // The coxswain's station roof, over the engine in the stern.
        WreckFire = new Vector3(0, 27.2f, -58),
        Ramp = new RampDefinition(new Vector3(0, 7, 65), 30, 22) { Lowered = 0.35f, AtFront = true, Mesh = "meitou_pelican_ramp.mesh" },
        Deck = new DeckDefinition(new Vector2(-19, -62), new Vector2(19, 62), 7),
        EngineSound = new EngineSoundDefinition(650, 2800) { Kind = EngineKind.Diesel, VolumeDb = 4, Reach = 2500 },
        // A boat's horn: two low notes a fifth apart.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.5f, Harmonics = 14, VolumeDb = 4, Reach = 3500 },
        Options = VehicleParts.Pelican(),
        // The coxswain stands in the station's hatch (the clip's hips 4.5 above the feet); he steps out onto the well deck in front of it.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 7, -56)) { Name = "Coxswain", Driver = true, Side = -1, Exit = new Vector3(0, 7, -38) },
        ],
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
                Travel = 14, Rest = 0.5f, Steers = z > 30, Driven = true, Mesh = "meitou_dromedary_wheel.mesh",
            };
            wheels.Add(wheel);
            wheels.Add(wheel with { Mount = new Vector3(-x, y, z), Mirrored = true });
        }

        return [.. wheels];
    }

    /// <summary>
    /// The pedal cart: the same frame drawn as a box with a seat block.
    /// </summary>
    static VehicleDefinition Cart(string id, string name, VehiclePower power) => Frame(id, name, power) with
    {
        Parts = [new VehiclePart("meitou_cart_body.mesh"), new VehiclePart("meitou_cart_seat.mesh") { Offset = new Vector3(0, 3, -4) }],
        Wheels = Wheels("meitou_cart_wheel.mesh"),
        Drivetrain = Drivetrain,
        Seats = [new SeatDefinition(new Vector3(0, 3, -5.5f)) { Name = "Driver", Driver = true, Secured = false }],
    };

    /// <summary>
    /// The shared frame: its box, mass and centre of mass.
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
    /// Four wheels of <paramref name="mesh"/> at <paramref name="z"/> ahead of and behind the middle: the front ones steer, the rear ones are
    /// driven (all four with <paramref name="allDriven"/>), the left ones mirrored.
    /// </summary>
    static WheelDefinition[] Wheels(string mesh, bool allDriven = false, float z = 12)
    {
        const float x = 10, y = -3, radius = 4;
        return
        [
            new WheelDefinition(new Vector3(x, y, z), radius) { Steers = true, Driven = allDriven, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, z), radius) { Steers = true, Driven = allDriven, Mesh = mesh, Mirrored = true },
            new WheelDefinition(new Vector3(x, y, -z), radius) { Driven = true, Mesh = mesh },
            new WheelDefinition(new Vector3(-x, y, -z), radius) { Driven = true, Mesh = mesh, Mirrored = true },
        ];
    }

    /// <summary>
    /// <c>mb-spawn &lt;name&gt;</c>: an empty vehicle of that name at the camera's target (a boat on the nearest water), facing north; a missing
    /// or unknown name throws (the console's error line).
    /// </summary>
    static string Spawn(ConsoleCommandContext c)
    {
        if (c.Arguments.Count != 1 || !Names.TryGetValue(c.Arguments[0], out var id))
            throw new ArgumentException("usage: mb-spawn <" + string.Join('|', Names.Keys) + ">");

        c.Enqueue(new SpawnVehicle(id, c.Target, 0) { Tick = c.Tick });
        return $"{id} at {Where(c.Target)}";
    }

    /// <summary>
    /// <c>mb-recover [vehicle]</c>: the selected vehicle (or the numbered one) moved upright to the nearest level spot round the camera's target,
    /// a boat to the nearest water (<see cref="RecoverVehicle.At"/>); with none selected or no such vehicle it throws.
    /// </summary>
    string Recover(ConsoleCommandContext c)
    {
        var target = c.Arguments.Count switch
        {
            0 => _vehicles?.SelectedVehicle ?? throw new ArgumentException("no vehicle selected: select one, or give its number (vehicles)"),
            1 when int.TryParse(c.Arguments[0], NumberStyles.Integer, CultureInfo.InvariantCulture, out int n) => new VehicleId(n),
            _ => throw new ArgumentException("usage: mb-recover [vehicle]"),
        };
        if (c.Snapshot.Vehicles.FirstOrDefault(v => v.Id == target) is not { } vehicle)
            throw new ArgumentException($"no vehicle {target.Value}");

        c.Enqueue(new RecoverVehicle(target) { At = c.Target, Tick = c.Tick });
        return $"{vehicle.Definition.Name} ({target.Value}) to {Where(c.Target)}";
    }

    /// <summary>
    /// A point's X and Z as the console shows them.
    /// </summary>
    static string Where(Vector3 p) =>
        p.X.ToString("0", CultureInfo.InvariantCulture) + ", " + p.Z.ToString("0", CultureInfo.InvariantCulture);
}
