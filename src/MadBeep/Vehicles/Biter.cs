using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Biter: a town's gate taken apart and driven away, 6.4 m long (its physics box 25 by 9 by 62, the cab and the bed's tall leaf boxes
    /// of their own over it); four wheels of 0.47 m radius 3.5 m apart, the rear ones driven (or all four), the front ones steering. The gate's
    /// frame is the front wall of a closed cab for two (held in), ahead of it the engine stands open in a cradle between two heavy rails that end
    /// in a ram, and the gate's walkway behind is the load bed that takes a kit of its own; a 5 by 5 inventory (art/build_biter.py makes its
    /// meshes, with biter_bed.py and biter_armour.py). A 3646 kg chassis that needs an engine, springs and tyres (<see cref="BiterSlots"/>: its
    /// stock V6, springs and all-terrain tyres make it 4.5 t, 80 kW, 84 km/h).
    /// </summary>
    static VehicleDefinition Biter(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(25, 9, 62),
        Mass = 3646,
        // Its crew and what they carry; a full bed sits it lower.
        DesignLoad = 400,
        Health = 2400,
        // The rails, the ram and the engine low; the gate over them.
        CentreOfMass = new Vector3(0, -1.8f, 2),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // The gate stands square in the wind (about 3.7 m²): 84 km/h on the V6, and on anything stronger its gearbox's redline, 85.
        Drag = 0.22f,
        Resistance = 0.22f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_biter_body.mesh")],
        Wheels = BiterWheels(),
        // The stock springs' differentials (the lifted axles' are lower), the rods as thick as a truck's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The cab, and the leaf along the bed's left side.
        Boxes = [new BodyBox(new Vector3(0, 8.4f, 1), new Vector3(21.5f, 7.8f, 13.6f)), new BodyBox(new Vector3(12, 8, -17.6f), new Vector3(1.6f, 7.4f, 19.4f))],
        // The cushions' tops at y 0.4 (low, the eyes at the slits' height, 9.25, the soles on the floor at -1.86), their middles at z -0.7: the
        // sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the closed cab, so held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-4.7f, -4.1f, -2.2f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(4.7f, -4.1f, -2.2f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The one caged lamp, on an arm out of the gate's right post (art/build_biter.py).
        Lights = [new VehicleLight(new Vector3(-12.35f, 7.7f, 9.2f), new Vector3(0, -0.12f, 1)) { Draw = LampDraw }],
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // A fat pipe a side, out of the plate knees that hold the gate to the rails, over the front wheels' backs: every engine blows into
        // them behind the plates (art/build_biter.py).
        Exhausts = Pair(10.3f, 5.35f, 10.35f, new Vector3(0.85f, 0.35f, -0.1f), 0.9f),
        // Over the open engine.
        WreckFire = new Vector3(0, 5.5f, 15),
        WreckFireSize = 18,
        Slots = BiterSlots(),
    };

    /// <summary>
    /// The Biter's slots: its engine (a heavy bay too short for the longest ones; each stands as it is on the cradle's two baulks), its
    /// suspension (the off-road and the lifted ones on its lifted axles, the body 10 and 18 cm higher) and its tyres, all three needed, a place
    /// for an AWD kit (without one only the rear wheels are driven), and its bed (its floor at y 0.5, z -5.9 to -29; art/biter_bed.py): six
    /// open seats along its sides, two cages for cargo, or a deck over the rear wheels' boxes with two guns side by side, which fire over the
    /// cab, the gate's head beam and the leaf, each gunner on a stool in front of theirs; and armour up to heavy plating, which grows out to
    /// 15.3 either side, round the widest tyres (art/biter_armour.py).
    /// </summary>
    static SlotDefinition[] BiterSlots()
    {
        var engine = new Vector3(0, -1.2f, 14);
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Refuses = Not(Components.V16, Components.V20, Components.V16Diesel, Components.V20Diesel),
                Required = true, Stock = Components.V6,
                Mount = engine, Point = OnTop("biter", 0, 16), Box = Beside("biter", 1, 17),
                // The V12s fill the cradle from the gate to the cooler. The others stand at the gate, and a duct brings them the cooler's air.
                Adapt = fitted => fitted with
                {
                    Parts = fitted.Mesh is not { } mesh ? []
                        : fitted.Id == Components.V12.Id || fitted.Id == Components.V12Diesel.Id ? [new VehiclePart(mesh) { Offset = new Vector3(0, 0, 2.2f) }]
                        : [new VehiclePart(mesh), new VehiclePart("madbeep_biter_airbox.mesh") { Offset = -engine }],
                },
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("biter", 0, 5.5f), Box = Beside("biter", -1, 9) },
            // The drum under the bed's left front corner.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(10.35f, -3.55f, -9), OnTop("biter", 10.3f, -9), Beside("biter", 1, -9))),
            // The lifted suspension on the off-road one's axles, set 8 cm lower under longer springs.
            Sprung(new SlotDefinition("suspension") { Point = OnTop("biter", -5.8f, 18), Box = Beside("biter", -1, 20) },
                [new(Components.StockSprings, 180), new(Components.OffRoadSprings, 250, 1), new(Components.LongSprings, 320, 1.8f, 1.2f)], BiterRest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_biter_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_biter_axles_lifted.mesh") { Offset = new Vector3(0, -0.8f, 0) }]
                    : [new("madbeep_biter_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(10.6f, -3, -17), Point = OnTop("biter", 10.6f, -17), Box = Beside("biter", 1, -20), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = OnTop("biter", 3.5f, 8), Box = Beside("biter", 1, 5), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 12, Height = 10, Point = OnTop("biter", 0, -17), Box = Beside("biter", -1, -15),
                Adapt = Fitted(
                    (Components.BiterBenches, [new("madbeep_biter_seats.mesh")],
                    [
                        // Along the sides on the wheels' boxes, facing in: three rows ahead of each other have no room for their legs.
                        .. new[] { -9.9f, -15.7f, -21.5f }.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-8.7f, 0.5f, z)) { Clip = Poses.Sit, Name = rowNames[2 * i], Side = -1, Yaw = MathF.PI / 2, Secured = false },
                            new SeatDefinition(new Vector3(8.7f, 0.5f, z)) { Clip = Poses.Sit, Name = rowNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2, Secured = false },
                        }),
                    ]),
                    (Components.BiterRacks, [new("madbeep_biter_cargo.mesh")], null),
                    // Side by side, so that both fire ahead, as far apart as the crossbows are wide; their feet so high that a harpoon (its barrel 2.4 over
                    // them) passes over the gate's posts (their caps at y 14.7). The gunners sit behind the cab, the leaf and the deck's own walls: held in.
                    (Components.BiterGunDeck, [new("madbeep_biter_turret.mesh")],
                        [
                            Gunner("Right gunner", new Vector3(-6.7f, 12.5f, -16.5f), 4.2f, 0, s => s with { Side = -1 }),
                            Gunner("Left gunner", new Vector3(6.7f, 12.5f, -16.5f), 4.2f, 0, s => s with { Side = 1 }),
                        ])),
            },
            Armoured("biter", OnTop("biter", -9.5f, -2), Beside("biter", -1, 0), 200, 450, 1000),
        ];
    }

    /// <summary>
    /// Where the Biter's hubs rest under its stock axles.
    /// </summary>
    const float BiterRest = -3;

    /// <summary>
    /// The Biter's four wheels resting at (+-10.6, -3, 18) and (+-10.6, -3, -17) under the drawn axles (its suspension's slot sets their
    /// mounts over that by their travel), radius 4.7: the rear ones driven (an AWD kit drives all), the front ones steering, the left ones
    /// mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2.4).
    /// </summary>
    static WheelDefinition[] BiterWheels()
    {
        const float x = 10.6f, front = 18, rear = -17, radius = 4.7f, travel = 2.4f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = BiterRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(x, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-x, y, rear), Driven = true, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Biter's templates: a V8 on off-road springs behind scrap for the upgraded fit, the V10 fully tuned, lifted and behind the shut gate for
    /// the top one; its pews and its cages on the upgraded fit; an off-road fit (a V8 diesel on low gears, lifted). Three gun trucks with both
    /// mounts armed, spawned with the deck's ammo store full: a double-barrel harpoon and a single one behind plates, their electricity from a V10
    /// with a twin turbo and a generator; and on the upgraded fit two heavy machine guns, or one beside a Gatling gun, whose drive's electricity
    /// is the V8's own.
    /// </summary>
    static VehicleTemplate[] BiterTemplates(VehicleDefinition biter) =>
    [
        Template(biter, Upgraded, BiterUpgraded(biter)),
        Template(biter, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(biter, true), ("suspension", Components.LongSprings),
            ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.HeavyPlating),
        ]),
        Template(biter, "transport", [.. BiterUpgraded(biter), ("bed", Components.BiterBenches)]),
        Template(biter, "cargo", [.. BiterUpgraded(biter), .. Tanks(biter, true), ("bed", Components.BiterRacks)]),
        Template(biter, "attack",
        [
            .. BiterUpgraded(biter), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.MediumOffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.BiterGunDeck), .. Armed("bed", Components.DoubleHarpoonTurret, Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(6) },
        Template(biter, "machinegun", [.. BiterUpgraded(biter), ("bed", Components.BiterGunDeck), .. Armed("bed", Components.MachineGun, Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Components.CrateId] = 2, [Components.CanId] = 4 } },
        Template(biter, "gatling", [.. BiterUpgraded(biter), ("bed", Components.BiterGunDeck), .. Armed("bed", Components.GatlingGun, Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Components.GatlingCrateId] = 1, [Components.GatlingCanId] = 2, [Components.CrateId] = 1, [Components.CanId] = 2 } },
        Template(biter, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(biter, false),
            ("suspension", Components.LongSprings), ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> BiterUpgraded(VehicleDefinition biter) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(biter, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
