using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Ox
{
    public static VehicleEntry Entry => new(OxId, "Ox", Top, Chassis, Templates)
    {
        Own = new("Ox: components", Components.OxCover, Components.OxBenches, Components.OxGuns),
    };

    static readonly TopView Top = new(32, 81, 480);

    /// <summary>
    /// The Ox: a short, high hauler, 7.4 m long (its physics box 24 by 10 by 74, the pod and the batteries' shell boxes of their own over it), on four
    /// wheels of 0.5 m radius only 3.2 m apart, so that it turns short and pitches more. Its cab is a pod sawn off one of the ancients' rings, laid
    /// across the frame over the front axle, a bench of three in it. Ahead of the axle the batteries it runs on stand in the open under a ribbed shell,
    /// and a length of gear rack on two arms is the bumper; behind the pod lies a plank bed that hauls as it is until a body takes its place
    /// (art/vehicles/ox/build.py makes its meshes). It runs over the characters it hits (past the impacts' heavy mass). A 3420 kg chassis that needs a motor,
    /// springs and tyres, and a battery to go anywhere (<see cref="Slots"/>: the stock ones on medium all-terrain tires make it 4.5 t, 80 kW,
    /// 75 km/h).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 74),
        // A cast pod for a cab, a forged shell and a solid bumper ahead.
        Mass = 3420,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2700,
        // The batteries hang ahead of the front axle and the pod stands over it: six tenths of the empty truck's weight are on the front wheels.
        CentreOfMass = new Vector3(0, -1, 3),
        Power = OnBatteries,
        MaxSteer = 0.5f,
        // A blunt, high truck's air drag (about 5.8 m²).
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_ox_body.mesh")],
        Wheels = Wheels(),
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
        // On brackets off the rack (art/vehicles/ox/salvage.py).
        Lights = HeadLights(8.6f, 3.9f, 37.4f),
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // Out of the shell's flanks.
        WreckFire = new Vector3(0, 9, 24.6f),
        WreckFireSize = 18,
        Slots = Slots(),
    };

    /// <summary>
    /// The Ox's slots: a motor for each axle (the medium size, between the frame's rails), its batteries (a heavy one in the open under the ribbed
    /// shell, and trays for a medium one and a light one on the frame's sides between the wheels), its suspension (the off-road one on its lifted axles,
    /// the body 15 cm higher) and its tyres (twins behind); one of the motors, suspension and tyres needed; and the bed behind the pod (its floor's top
    /// at y 5.5 from z -1.6 to -36): empty, it is a plank bed between stakes with a chest and a spare wheel, two stacking grids of 20 by 20; or it takes
    /// a covered bed (four such grids), benches (eight seats along its sides facing each other, in the open) or a gun platform (two nests one behind the
    /// other, the rear one higher, the gunners held in), all heavy: the truck's springs are set for its chassis with a body on; and armour up to plates.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        float[] places = [-7.2f, -14.6f, -22.4f, -29.8f];
        string[] placeNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left"];
        Springing[] springs = [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.5f, 1.3f)];
        return
        [
            // Each ahead of its axle's differential, hung on the axle.
            .. AxleMotors(EngineTier.Medium, Rest, springs, radius: 5, reach: 2000, louder: 2,
                rear: (-12.05f, Top.At(0, -12.05f), Top.Beside(1, -4), "madbeep_ox_motor.mesh"),
                front: (19.95f, Top.At(0, 19.95f), Top.Beside(1, 19.7f), "madbeep_ox_motor.mesh")),
            // On a tray between the rails.
            Components.BatteryBay("battery", "Front battery", EngineTier.Heavy) with
            {
                Stock = Components.HeavyBattery, Mount = new Vector3(0, 1.75f, 24.15f), Point = Top.At(0, 26), Box = Top.Beside(1, 30.5f),
                Adapt = battery => Held("ox", battery, EngineTier.Heavy),
            },
            // On trays off the frame's sides between the wheels.
            Components.BatteryBay("battery2", "Right battery", EngineTier.Medium) with
            {
                Mount = new Vector3(-8.7f, -2.6f, -4.4f), Point = Top.At(-8.7f, -4.4f), Box = Top.Beside(-1, -3),
                Adapt = battery => Held("ox", battery, EngineTier.Medium),
            },
            Components.BatteryBay("battery3", "Left battery", EngineTier.Light) with
            {
                Mount = new Vector3(8.7f, -2.3f, -1.4f), Point = Top.At(8.7f, -1.4f), Box = Top.Beside(1, 8),
                Adapt = battery => Held("ox", battery, EngineTier.Light),
            },
            Sprung(new SlotDefinition("suspension") { Point = Top.At(-6.8f, 16), Box = Top.Beside(-1, 25.1f) }, springs, Rest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_ox_axles.mesh" : "madbeep_ox_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(8.9f, -3, -16), Point = Top.At(8.9f, -16), Box = Top.Beside(1, -17.9f), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("body")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 20, Point = Top.At(0, -19), Box = Top.Beside(-1, -19),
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
            Armoured("ox", Top.At(0, 14), Top.Beside(-1, 14), 250, 600),
        ];
    }

    /// <summary>
    /// Where the Ox's hubs rest under its stock axles.
    /// </summary>
    const float Rest = -3;

    /// <summary>
    /// The Ox's wheels resting at (+-10, -3, 16) under the pod and, twins on one hub 0.61 m wide (drawn with the twin models), at (+-8.9, -3, -16),
    /// radius 5: the front ones steer, each pair is driven by its axle's motor (<see cref="AxleMotors"/>), the left ones mirrored. Their travel is the
    /// off-road springs' (the stock ones have 0.6 of it: 2.5).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float x = 10, rearX = 8.9f, front = 16, rear = -16, radius = 5, travel = 2.5f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = Rest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Width = 6.1f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Mirrored = true, Width = 6.1f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Ox's templates: a motor at the front too, a dense battery, the lifted axles and scrap on it for the upgraded fit; the strongest motors, a dense
    /// battery in every bay, off-road tires and armor plates for the top one; and a body each with what carries it: the covered bed and the benches with the
    /// strongest motors and every bay filled (the benches with armor plates), and the gun platform on the top fit, a harpoon mkII and a double-barrel one on
    /// the batteries' electricity.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition ox) =>
    [
        Template(ox, Upgraded, UpgradedFit(ox)),
        Template(ox, Max, MaxFit(ox)),
        Template(ox, "cargo", [.. UpgradedFit(ox), .. Hauler(ox), ("body", Components.OxCover)]),
        Template(ox, "transport", [.. UpgradedFit(ox), .. Hauler(ox), ("armour", Components.ArmourPlates), ("body", Components.OxBenches)]),
        Template(ox, "attack", [.. MaxFit(ox), ("body", Components.OxGuns), .. Armed("body", Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret)])
            with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition ox) =>
    [
        .. Motors(ox, Components.MediumMotor2), .. Dense(ox), ("suspension", Components.OffRoadSprings), ("tyres", Components.MediumAllTerrainTyres),
        ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// What a loaded body wants: the strongest motors, and a dense battery in every bay.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> Hauler(VehicleDefinition ox) => [.. Motors(ox, Components.MediumMotor3), .. Dense(ox, every: true)];

    static IEnumerable<(string, ComponentDefinition?)> MaxFit(VehicleDefinition ox) =>
        [.. Hauler(ox), ("suspension", Components.OffRoadSprings), ("tyres", Components.MediumOffRoadTyres), ("armour", Components.ArmourPlates)];
}
