using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Loris: the drillers' hauler, 8.5 m long and 3.6 m high (its physics box 24 by 10 by 78, the pair and the engine's bay boxes of their own
    /// over it); four wheels of 0.5 m radius on axles 5.1 m apart (long: steady, and wide in its turns), the rear ones twins and driven (or all
    /// four), the front ones steering. On a frame of bolted I-beams stand side by side a tall pale tank (left) and a tin winch house on lattice
    /// legs (right); at their feet the crew of three sits in the open under a tin awning, with a 5 by 5 inventory; ahead of them an A-frame
    /// stands astride the engine, its hook's cable running back over the awning to the drum in the winch house; behind the pair the bare frame
    /// that takes a body (art/build_loris.py makes its meshes, art/loris_fittings.py those of its bodies and armour). It runs over the
    /// characters it hits (past the impacts' heavy mass). A 3520 kg chassis that needs an engine, springs and tyres (<see cref="LorisSlots"/>:
    /// its stock V6 diesel, stock suspension and medium all-terrain tires make it 4.7 t, 110 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Loris(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 78),
        Mass = 3520,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2700,
        // The frame low; between where it lies bare, the engine's weight ahead, and with a body on, since what a vehicle carries doesn't move it: any
        // further ahead, the driven rear wheels of the long frame have too little on them to start uphill at full lock.
        CentreOfMass = new Vector3(0, -1, 2.5f),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A boxy medium truck's air drag (about 5.8 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6 diesel.
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_loris_body.mesh")],
        Wheels = LorisWheels(),
        // The stock springs' differentials (the lifted axles' are lower), the rods as thick for the wheels as the Puma's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The pair, and the engine between the A-frame's feet back to the crew's screen, over the main box, neither higher than any truck's cab: what
        // stands over them (the winch house's top, the A-frame) is a look, so that the Loris passes wherever a truck does.
        Boxes = [new BodyBox(new Vector3(0, 12, 7.1f), new Vector3(24.4f, 18, 11.8f)), new BodyBox(new Vector3(0, 7.5f, 32.5f), new Vector3(17, 9, 13))],
        // Low seats on the floor before the pair, in the open: the floor is 2.5 over the seats' points, their cushions 4.5 (art/build_loris.py has the
        // same points).
        Seats =
        [
            new SeatDefinition(new Vector3(-6.1f, 1.5f, 15.5f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(0, 1.5f, 15.5f)) { Clip = Poses.SitLow, Name = "Middle", Side = 1, Secured = false },
            new SeatDefinition(new Vector3(6.1f, 1.5f, 15.5f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The one lamp, on an arm out of the A-frame's left leg, just ahead of its cage and dipped more than a low one (art/build_loris.py).
        Lights = [new VehicleLight(new Vector3(9, 7.5f, 41.6f), new Vector3(0, -0.15f, 1)) { Draw = LampDraw }],
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The flare's mouth in its cage, over the winch house's back corner (art/build_loris.py).
        Exhausts = [new ExhaustPipe(new Vector3(-11, 24.6f, 1.4f), new Vector3(0, 1, -0.4f))],
        // The engine's top between the A-frame's legs.
        WreckFire = new Vector3(0, 6, 33.5f),
        WreckFireSize = 18,
        Slots = LorisSlots(),
    };

    /// <summary>
    /// The Loris's slots: its engine (the medium bay, any of them drawn as it is on two bearers between the A-frame's legs, its smoke led under the
    /// frame to the flare), its gearbox, a fuel tank on either side of the pair (the lying one between the winch house's legs, and the tall one),
    /// its suspension (the off-road one on its lifted axles, the body 15 cm higher) and its tyres (twins behind); engine, suspension and tyres all
    /// needed; a place for an AWD kit (without one only the rear wheels are driven); the frame behind the pair for a body, each on a skid with a
    /// floor of its own: a cargo deck, benches (eight riders back to back, looking out over the sides, in the open), a gun platform (one gun on a
    /// stand behind the pair, over which it shoots, the other low at the tail, facing back, each gunner on a stool before theirs, in the open) or a fuel
    /// tank (it carries fuel for others, who refuel from it), all heavy (the tank once full): the springs are set for the chassis with a body
    /// on; and armour up to plates, which close the crew in.
    /// </summary>
    static SlotDefinition[] LorisSlots()
    {
        var engine = new Vector3(0, -1.2f, 33.5f);
        // The bodies' floor, the riders along the two benches, the floor of the high gun's stand (art/loris_fittings.py has the same).
        const float floor = 5.5f, stand = 11;
        float[] rows = [-5.9f, -12.2f, -19, -25.3f];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                Mount = engine, Point = OnTop("loris", 0, 33.5f), Box = Beside("loris", 1, 34.2f),
                Fit = (d, _) => Voiced(d, 2, 2000),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("loris", 0, 23.6f), Box = Beside("loris", 1, 22.9f) },
            // The lying tank between the winch house's legs, and the tall one.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-8.95f, 6.9f, 7.15f), OnTop("loris", -8.95f, 7.15f), Beside("loris", -1, 4.7f)),
                ("Left tank", new Vector3(6.35f, 12, 7), OnTop("loris", 6.35f, 7), Beside("loris", 1, 11.2f))),
            Sprung(new SlotDefinition("suspension") { Point = OnTop("loris", -6.8f, 26.5f), Box = Beside("loris", -1, 27.4f) },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.5f, 1.3f)], LorisRest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_loris_axles.mesh" : "madbeep_loris_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(9, -3, -24.5f), Point = OnTop("loris", 9, -24.5f), Box = Beside("loris", 1, -24.5f), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 4), Point = OnTop("loris", 0, 4), Box = Beside("loris", 1, -0.2f), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            new SlotDefinition("body")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 20, Point = OnTop("loris", 0, -19), Box = Beside("loris", -1, -19),
                Adapt = Fitted(
                    (Components.LorisBed, [new("madbeep_loris_cargo.mesh")], null),
                    (Components.LorisTanker, [new("madbeep_loris_tanker.mesh")], null),
                    // Back to back, looking out over the sides.
                    (Components.LorisBenches, [new("madbeep_loris_seats.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-3.9f, floor, z)) { Clip = Poses.SitTucked, Name = rowNames[2 * i], Side = -1, Yaw = -MathF.PI / 2, Secured = false },
                            new SeatDefinition(new Vector3(3.9f, floor, z)) { Clip = Poses.SitTucked, Name = rowNames[2 * i + 1], Side = 1, Yaw = MathF.PI / 2, Secured = false },
                        }),
                    ]),
                    // The front gun shoots over the pair and swings over the other one, which covers the rear.
                    (Components.LorisGuns, [new("madbeep_loris_turrets.mesh")],
                    [
                        Gunner("Front gunner", new Vector3(0, stand + 8.3f, -12), stand, 0, s => s with { Secured = false }),
                        Gunner("Rear gunner", new Vector3(0, floor + 8.3f, -29.2f), floor, MathF.PI, s => s with { Yaw = MathF.PI, Secured = false }),
                    ])),
            },
            Armoured("loris", OnTop("loris", 0, 14.5f), Beside("loris", -1, 16), 250, 600) with
            {
                // The plates stand round the crew from the dash up to the awning, with doors and slits; the scrap leaves them in the open.
                Fit = (d, kit) => kit.Id == Components.ArmourPlates.Id
                    ? d with { Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Middle" or "Passenger" ? s with { Secured = true } : s)] }
                    : d,
            },
        ];
    }

    /// <summary>
    /// Where the Loris's hubs rest under its stock axles.
    /// </summary>
    const float LorisRest = -3;

    /// <summary>
    /// The Loris's wheels resting at (+-10.2, -3, 26.5) and, twins on one hub 0.61 m wide (drawn with the twin models), (+-9, -3, -24.5) under the
    /// drawn axles (its suspension's slot sets their mounts over that by their travel), radius 5: the rear ones driven (an AWD kit drives all),
    /// the front ones steering, the left ones mirrored. The front axle can't go further ahead: turned, its widest tyres just clear the A-frame's
    /// feet. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2.5).
    /// </summary>
    static WheelDefinition[] LorisWheels()
    {
        const float x = 10.2f, rearX = 9, front = 26.5f, rear = -24.5f, radius = 5, travel = 2.5f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = LorisRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.1f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.1f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Loris's templates: a V8 diesel for the upgraded fit, the V10 diesel fully tuned for the top one; and a body each with what carries
    /// it: the cargo bed and the benches on the V10 diesel with a twin turbo (the benches with armor plates), the gun platform with a mkII and a
    /// double-barrel harpoon on the V10 diesel with a generator for them, with armor plates and off-road tires, and the fuel tank on the V8
    /// diesel set up to save fuel.
    /// </summary>
    static VehicleTemplate[] LorisTemplates(VehicleDefinition loris) =>
    [
        Template(loris, Upgraded, LorisUpgraded(loris)),
        Template(loris, Max, LorisMax(loris)),
        Template(loris, "cargo", [.. LorisUpgraded(loris), .. LorisHauler(loris), ("body", Components.LorisBed)]),
        Template(loris, "transport", [.. LorisUpgraded(loris), .. LorisHauler(loris), ("armour", Components.ArmourPlates), ("body", Components.LorisBenches)]),
        Template(loris, "attack",
        [
            .. LorisMax(loris), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("body", Components.LorisGuns),
            .. Armed("body", Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
        Template(loris, "tanker",
        [
            .. LorisUpgraded(loris), .. Engine("engine", Components.V8Diesel, EngineUpgrades.MediumInjection, EngineUpgrades.MediumFuelInjection),
            ("body", Components.LorisTanker),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> LorisUpgraded(VehicleDefinition loris) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(loris, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// What a loaded body wants: the V10 diesel with a twin turbo, and the long-range tanks.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> LorisHauler(VehicleDefinition loris) =>
        [.. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumInjection), .. Tanks(loris, true)];

    static IEnumerable<(string, ComponentDefinition?)> LorisMax(VehicleDefinition loris) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(loris, true), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
    ];
}
