using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Ox: a short, high hauler, 7.4 m long (its physics box 24 by 10 by 74, the pod and the engine's shell boxes of their own over it), on four
    /// wheels of 0.5 m radius only 3.2 m apart, so that it turns short and pitches more. Its cab is a pod sawn off one of the ancients' rings, laid
    /// across the frame over the front axle, a bench of three in it. Ahead of the axle the engine stands in the open under a ribbed shell, and a
    /// length of gear rack on two arms is the bumper; behind the pod lies a plank bed that hauls as it is until a body takes its place
    /// (art/build_ox.py makes its meshes). It runs over the characters it hits (past the impacts' heavy mass). A 3420 kg chassis that needs an
    /// engine, springs and tyres (<see cref="OxSlots"/>: its stock V6 diesel, stock suspension and medium all-terrain tires make it 4.6 t, 110 kW,
    /// 85 km/h).
    /// </summary>
    static VehicleDefinition Ox(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 74),
        // A cast pod for a cab, a forged shell and a solid bumper ahead.
        Mass = 3420,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2700,
        // The engine hangs ahead of the front axle and the pod stands over it: six tenths of the empty truck's weight are on the front wheels.
        CentreOfMass = new Vector3(0, -1, 3),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A blunt, high truck's air drag (about 5.8 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6 diesel.
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_ox_body.mesh")],
        Wheels = OxWheels(),
        // The stock springs' differentials (the lifted axles' are lower), the rods as thick for the wheels as the Puma's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The pod and the shell over the main box.
        Boxes = [new BodyBox(new Vector3(0, 13.6f, 10.2f), new Vector3(24, 17.2f, 17.6f)), new BodyBox(new Vector3(0, 8.6f, 26.4f), new Vector3(16, 7.2f, 13.4f))],
        // The bench's cushions' tops 4.5 over the pod's floor, their middles 1.5 ahead of the seats' points. Barred in behind the pod's walls: protected.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, 6.7f, 6.7f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 6.7f, 6.7f)) { Clip = Poses.Sit, Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(6, 6.7f, 6.7f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Its one lamp, on the rack's left end.
        Lights = [new VehicleLight(new Vector3(8.6f, 3.9f, 37.4f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The stack's mouth behind the pod's left end.
        Exhausts = [new ExhaustPipe(new Vector3(10.6f, 21.4f, -0.2f), new Vector3(0, 1, -0.3f))],
        // Out of the shell's flanks.
        WreckFire = new Vector3(0, 9, 24.6f),
        WreckFireSize = 18,
        Slots = OxSlots(),
    };

    /// <summary>
    /// The Ox's slots: its engine (the medium bay between the frame's rails, in the open under the ribbed shell, so each engine shows as it is), its
    /// suspension (the off-road one on its lifted axles, the body 15 cm higher) and its tyres (twins behind), all three needed, a place
    /// for an AWD kit (without one only the rear wheels are driven), and the bed behind the pod (its floor's top at y 5.5 from z -1.6 to -36): empty,
    /// it is a plank bed between stakes with a chest and a spare wheel, two stacking grids of 20 by 20; or it takes a covered bed (four such
    /// grids), benches (eight seats along its sides facing each other, in the open) or a gun platform (two nests one behind the other, the rear one
    /// higher, the gunners held in), all heavy: the truck's springs are set for its chassis with a body on; and armour up to plates.
    /// </summary>
    static SlotDefinition[] OxSlots()
    {
        float[] places = [-7.2f, -14.6f, -22.4f, -29.8f];
        string[] placeNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                // On the two bearers between the rails; no Adapt: its own model stands there.
                Mount = new Vector3(0, 0.9f, 24.6f), Point = OnTop("ox", 0, 24.6f), Box = Beside("ox", 1, 30.5f),
                Fit = (d, _) => Voiced(d, 2, 2000),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("ox", 0, 18), Box = Beside("ox", 1, 19.7f) },
            // On the frame's sides between the wheels.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-8.7f, -1.1f, -4.4f), OnTop("ox", -8.7f, -4.4f), Beside("ox", -1, -3)),
                ("Left tank", new Vector3(8.7f, -1, -1.4f), OnTop("ox", 8.7f, -1.4f), Beside("ox", 1, -3))),
            Sprung(new SlotDefinition("suspension") { Point = OnTop("ox", -6.8f, 16), Box = Beside("ox", -1, 25.1f) },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.5f, 1.3f)], OxRest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_ox_axles.mesh" : "madbeep_ox_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(8.9f, -3, -16), Point = OnTop("ox", 8.9f, -16), Box = Beside("ox", 1, -17.9f), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 0.5f), Point = OnTop("ox", 0, 0.5f), Box = Beside("ox", 1, 8.6f), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            new SlotDefinition("body")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 20, Point = OnTop("ox", 0, -19), Box = Beside("ox", -1, -19),
                // Its own stakes, sides and chest, a spare wheel leaning on the chest: every body takes their place.
                Empty = d => d with
                {
                    Parts = [.. d.Parts, new VehiclePart("madbeep_ox_bed.mesh"), new VehiclePart("madbeep_tyre_allterrain_item.mesh")
                    {
                        Offset = new Vector3(-4.2f, 10.3f, -11.9f), Scale = 1.2f,
                        Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitX, 0.07f) * Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2),
                    }],
                    Inventory = new InventoryDefinition(20, 20) { Count = 2 },
                },
                Adapt = Fitted(
                    (Components.OxCover, [new("madbeep_ox_cargo.mesh")], null),
                    // Along the bed's sides, facing each other, in the open.
                    (Components.OxBenches, [new("madbeep_ox_seats.mesh")],
                    [
                        .. places.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-9.9f, 5.5f, z)) { Clip = Poses.SitTucked, Name = placeNames[2 * i], Side = -1, Yaw = MathF.PI / 2, Secured = false },
                            new SeatDefinition(new Vector3(9.9f, 5.5f, z)) { Clip = Poses.SitTucked, Name = placeNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2, Secured = false },
                        }),
                    ]),
                    // The front gun's muzzle turns clear of the pod, the rear gun over the front one's tail.
                    (Components.OxGuns, [new("madbeep_ox_turrets.mesh")],
                        [Gunner("Front gunner", new Vector3(0, 13.8f, -13.3f), 5.5f, 0), Gunner("Rear gunner", new Vector3(0, 18.8f, -34.7f), 10.5f, 0)])),
            },
            Armoured("ox", OnTop("ox", 0, 14), Beside("ox", -1, 14), 250, 600),
        ];
    }

    /// <summary>
    /// Where the Ox's hubs rest under its stock axles.
    /// </summary>
    const float OxRest = -3;

    /// <summary>
    /// The Ox's wheels resting at (+-10, -3, 16) under the pod and, twins on one hub 0.61 m wide (drawn with the twin models), at (+-8.9, -3, -16),
    /// radius 5: the rear ones driven (an AWD kit drives all), the front ones steering, the left ones mirrored. Their travel is the off-road
    /// springs' (the stock ones have 0.6 of it: 2.5).
    /// </summary>
    static WheelDefinition[] OxWheels()
    {
        const float x = 10, rearX = 8.9f, front = 16, rear = -16, radius = 5, travel = 2.5f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = OxRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.1f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.1f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Ox's templates: a V8 diesel for the upgraded fit, the V10 diesel fully tuned for the top one; and a body each with what carries it: the
    /// covered bed and the benches on the V10 diesel with a twin turbo (the benches with armor plates), the gun platform with a mkII and a
    /// double-barrel harpoon on the V10 diesel with a generator for them, under armor plates on off-road tires.
    /// </summary>
    static VehicleTemplate[] OxTemplates(VehicleDefinition ox) =>
    [
        Template(ox, Upgraded, OxUpgraded(ox)),
        Template(ox, Max, OxMax(ox)),
        Template(ox, "cargo", [.. OxUpgraded(ox), .. OxHauler(ox), ("body", Components.OxCover)]),
        Template(ox, "transport", [.. OxUpgraded(ox), .. OxHauler(ox), ("armour", Components.ArmourPlates), ("body", Components.OxBenches)]),
        Template(ox, "attack",
        [
            .. OxMax(ox), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("body", Components.OxGuns),
            .. Armed("body", Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> OxUpgraded(VehicleDefinition ox) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(ox, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// What a loaded body wants: the V10 diesel with a twin turbo, and the long-range tanks.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> OxHauler(VehicleDefinition ox) =>
        [.. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumInjection), .. Tanks(ox, true)];

    static IEnumerable<(string, ComponentDefinition?)> OxMax(VehicleDefinition ox) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(ox, true), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
    ];
}
