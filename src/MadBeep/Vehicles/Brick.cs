using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Brick: a hauler made of a town's old gate, 7.8 m long (its physics box 24 by 10 by 78, the cab and the lid boxes of their own over it),
    /// heavier and sturdier than the Mule and slower; four wheels of 0.55 m radius 4.4 m apart, the rear ones driven (or all four), the front
    /// ones steering. A portcullis in its own posts for a front, the engine in the open behind it under a curved lid, a closed cab of timbers
    /// between the gate's four posts (three riders on a bench, held in, who look out through slits) with a 5 by 5 inventory, and behind it a bare
    /// frame that takes a body (art/build_brick.py makes its meshes). It runs over the characters it hits (past the impacts' heavy mass). It needs
    /// an engine, springs and tyres (<see cref="BrickSlots"/>).
    /// </summary>
    static VehicleDefinition Brick(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 78),
        Mass = 4820,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 3600,
        // The engine's weight ahead of the cab, the frame low.
        CentreOfMass = new Vector3(0, -1, 6),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // An upright front of about 6.5 m²: the stock diesel is out of breath at 76 km/h, a stronger engine runs to the gearbox's redline (85).
        Drag = 0.5f,
        Resistance = 0.5f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_brick_body.mesh")],
        Wheels = BrickWheels(),
        // At the stock springs' differentials (the lifted axles' hang lower).
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The cab and the lid over the main box.
        Boxes = [new BodyBox(new Vector3(0, 12.2f, 10.2f), new Vector3(22.6f, 16.4f, 16.4f)), new BodyBox(new Vector3(0, 9.4f, 28.2f), new Vector3(16.6f, 8.8f, 19.6f))],
        // The bench's cushions' tops at y 8.5, their middles at z 9.5: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so
        // held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, 4, 8)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 4, 8)) { Clip = Poses.Sit, Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(6, 4, 8)) { Clip = Poses.Sit, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The one lamp at the front beam's right end, beside the portcullis (art/build_brick.py).
        Lights = [new VehicleLight(new Vector3(-10.9f, 5.3f, 39.8f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The pipe out to the left between the tank and the rear wheel (art/build_brick.py).
        Exhausts = [new ExhaustPipe(new Vector3(12.3f, -2.05f, -10), new Vector3(1, -0.25f, -0.3f))],
        // The engine under its lid.
        WreckFire = new Vector3(0, 10, 27),
        WreckFireSize = 18,
        Slots = BrickSlots(),
    };

    /// <summary>
    /// The Brick's slots: its engine (the medium bay, open on both sides under the lid: any engine it takes stands there as it is), its suspension
    /// (the off-road one on its lifted axles, the body 15 cm higher) and its tyres (twins behind), all three needed, a place for an AWD kit
    /// (without one only the rear wheels are driven), the frame behind the cab, and three stages of armor (art/brick_armour.py). The frame takes a
    /// body (art/brick_bodies.py; its floor at y 5.5 from z 0.6 to -38.8): a covered bed (four stacking grids of 20 by 20), a passenger box
    /// (four rows of two on either side of an aisle, facing ahead, held in) or a gun platform (three turrets down its middle on tiers stepping
    /// up toward the back, each gunner on a stool ahead of theirs, behind its walls and so held in).
    /// </summary>
    static SlotDefinition[] BrickSlots()
    {
        float[] rows = [-6.1f, -14.1f, -22.1f, -30.1f];
        // The tiers' floors and the middles of their stools; a turret's foot stands 3.5 behind its gunner's feet and 8.3 over them, clear of the walls.
        (float Floor, float Z)[] gunners = [(5.5f, -3.6f), (8, -16.6f), (10.5f, -29.6f)];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left"];
        string[] gunnerNames = ["Front gunner", "Middle gunner", "Rear gunner"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                // On its two bearers between the girders, the lid a hand over the tallest one's intake (art/build_brick.py).
                Mount = new Vector3(0, 2.6f, 26.4f), Point = OnTop("brick", 0, 27), Box = Beside("brick", 1, 29.9f),
                Fit = (d, _) => Voiced(d, 2, 2000),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("brick", 0, 20), Box = Beside("brick", 1, 18.7f) },
            // Saddle tanks on the frame's sides behind the cab.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-8.5f, -0.5f, -4.3f), OnTop("brick", -8.5f, -4.3f), Beside("brick", -1, -4.3f)),
                ("Left tank", new Vector3(8.8f, -0.7f, -4.8f), OnTop("brick", 8.8f, -4.8f), Beside("brick", 1, -4.8f))),
            Sprung(new SlotDefinition("suspension") { Point = OnTop("brick", -6.8f, 26), Box = Beside("brick", -1, 26) },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.5f, 1.3f)], BrickRest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_brick_axles.mesh" : "madbeep_brick_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(9, -3, -18), Point = OnTop("brick", 9, -18), Box = Beside("brick", 1, -18), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 4), Point = OnTop("brick", 0, 9), Box = Beside("brick", 1, 7.4f), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            new SlotDefinition("body")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 20, Point = OnTop("brick", 0, -19), Box = Beside("brick", -1, -19),
                // The winch, the spare wheel and the ramps the bare frame carries where a body would stand (only a look).
                Empty = d => d with { Parts = [.. d.Parts, new VehiclePart("madbeep_brick_deck.mesh")] },
                Adapt = Fitted(
                    (Components.BrickBed, [new("madbeep_brick_cargo.mesh")], null),
                    // The cushions' tops at y 10, 4.5 over the floor.
                    (Components.BrickBox, [new("madbeep_brick_bus.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-7.4f, 5.5f, z - 1.5f)) { Clip = Poses.SitTucked, Name = rowNames[2 * i], Side = -1 },
                            new SeatDefinition(new Vector3(7.4f, 5.5f, z - 1.5f)) { Clip = Poses.SitTucked, Name = rowNames[2 * i + 1], Side = 1 },
                        }),
                    ]),
                    (Components.BrickGuns, [new("madbeep_brick_turrets.mesh")],
                    [
                        .. gunners.Select((g, i) =>
                            Manning(new SeatDefinition(new Vector3(0, g.Floor, g.Z - 1.5f)) { Name = gunnerNames[i] }, new Vector3(0, g.Floor + 8.3f, g.Z - 5), 0)),
                    ])),
            },
            Armoured("brick", OnTop("brick", 0, 14), Beside("brick", -1, 14), 300, 700, 1600),
        ];
    }

    /// <summary>
    /// Where the Brick's hubs rest under its stock axles.
    /// </summary>
    const float BrickRest = -3;

    /// <summary>
    /// The Brick's wheels resting at (+-10, -3, 26) and, twins on one hub 0.64 m wide (drawn with the twin models), (+-9, -3, -18) under the drawn
    /// axles (its suspension's slot sets their mounts over that by their travel), radius 5.5: the rear ones driven (an AWD kit drives all), the
    /// front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2.5).
    /// </summary>
    static WheelDefinition[] BrickWheels()
    {
        const float x = 10, rearX = 9, front = 26, rear = -18, radius = 5.5f, travel = 2.5f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.7f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = BrickRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.4f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.4f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Brick's templates: a V8 diesel, all wheels driven and scrap on the cab for the upgraded fit, the V10 diesel fully tuned behind heavy
    /// plating for the top one; and a body each with what carries it: the covered bed and the passenger box on the V10 diesel with a twin turbo
    /// (the box with armor plates on the cab), the gun platform with a double-barrel harpoon between two mkII's, shut in heavy plating, a
    /// generator on its V10 diesel for the turrets.
    /// </summary>
    static VehicleTemplate[] BrickTemplates(VehicleDefinition brick) =>
    [
        Template(brick, Upgraded, BrickUpgraded(brick)),
        Template(brick, Max, BrickMax(brick)),
        Template(brick, "cargo", [.. BrickUpgraded(brick), .. BrickHauler(brick), ("body", Components.BrickBed)]),
        Template(brick, "transport", [.. BrickUpgraded(brick), .. BrickHauler(brick), ("armour", Components.ArmourPlates), ("body", Components.BrickBox)]),
        Template(brick, "attack",
        [
            .. BrickMax(brick), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("body", Components.BrickGuns),
            .. Armed("body", Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret, Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(8) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> BrickUpgraded(VehicleDefinition brick) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(brick, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// What a loaded body wants: the V10 diesel with a twin turbo, and the long-range tanks.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> BrickHauler(VehicleDefinition brick) =>
        [.. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumInjection), .. Tanks(brick, true)];

    static IEnumerable<(string, ComponentDefinition?)> BrickMax(VehicleDefinition brick) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(brick, true), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.HeavyPlating),
    ];
}
