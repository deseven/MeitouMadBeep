using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Deadhead
{
    public static VehicleEntry Entry => new(DeadheadId, "Deadhead", Top, Chassis, Templates)
    {
        Own = new("Deadhead: components", Components.DeadheadBenches, Components.DeadheadRacks, Components.DeadheadGunTub),
    };

    static readonly TopView Top = new(26, 55, 455);

    /// <summary>
    /// The Deadhead: the head of an ancient machine, closed over its driver and passenger and carried on two girders, 5.2 m long (its physics box
    /// 21 by 8 by 50, the dome over the riders a box of its own); its rear wheels of 0.41 m radius driven (or the front ones, or all four), the front
    /// ones steering, 2.9 m apart. The batteries it runs on stand in the head's waist between the front wheels, in view through the tear over them;
    /// a lamp sits in a barrel on each cheek of the nose, and the plank bed behind takes a bay's kit; a 5 by 5 inventory of its own
    /// (art/vehicles/deadhead/build.py makes its meshes). It hits the characters it runs into. A 1420 kg chassis that needs a motor, springs and tyres, and a
    /// battery to go anywhere (<see cref="Slots"/>: the stock ones make it 1785 kg, 40 kW, 90 km/h): the shell is as thick as a hand, so it
    /// is hard to break and slow off the mark.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(21, 8, 50),
        Mass = 1420,
        DesignLoad = OneRider,
        Health = 1300,
        // The batteries up front and the girders below, under a shell that is heavy itself.
        CentreOfMass = new Vector3(0, -3, 2),
        Power = OnBatteries,
        // The air drag of a blunt, closed head (about 2 m²).
        Drag = 0.12f,
        Resistance = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_deadhead_body.mesh")],
        Wheels = Wheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = Rest },
        // The dome over the main box.
        Boxes = [new BodyBox(new Vector3(0, 7.2f, 2.4f), new Vector3(15.5f, 6.4f, 10.4f))],
        // The cushions' tops at y -1.4, the floor at -3.4 (low, the heads under the dome); the backrests' fronts at z 1.2. Closed in by the shell,
        // the driver's door and the passenger's hatch, so protected.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.8f, -5.9f, 1.6f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(3.8f, -5.9f, 1.6f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // In the barrels on the nose's cheeks (art/vehicles/deadhead/shell.py's LAMP, just ahead of the glass).
        Lights = HeadLights(5.25f, -0.35f, 25.7f),
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // The tear over the batteries.
        WreckFire = new Vector3(-1, 3, 17),
        WreckFireSize = 15,
        Slots = Slots(),
    };

    /// <summary>
    /// The Deadhead's slots: a motor for each axle (the light size: a larger one has no room under the batteries), its batteries (a medium one standing
    /// as it is between the girders, under the tear, and a place for a light one behind the cab), its suspension (the off-road and the lifted ones on
    /// its lifted axles, the body 10 and 18 cm higher) and its tyres; one of the motors, suspension and tyres needed; and its bed (planks at y -0.4,
    /// z -2.3 to -21.35): four seats back to back, racks under half a shell, or a gun on a stand over the rear axle; and armour up to plates, which
    /// wall the bed in but don't close it over its riders: their seats stay open.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        Springing[] springs = [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)];
        return
        [
            // The rear one at its differential's nose, the front one in line with the axle, under the batteries.
            .. AxleMotors(EngineTier.Light, Rest, springs, radius: 3.95f, reach: 1500, louder: 0,
                rear: (-10.1f, Top.At(0, -10.1f), Top.Beside(1, -5.5f), "madbeep_deadhead_motor_rear.mesh"),
                front: (15.8f, Top.At(0, 14.6f), Top.Beside(1, 10.5f), "madbeep_deadhead_motor_front.mesh")),
            // Over the front motor, as far ahead as leaves room for its cable behind.
            Components.BatteryBay("battery", "Front battery", EngineTier.Medium) with
            {
                Stock = Components.MediumBattery, Mount = new Vector3(0, -2.2f, 17.3f), Point = Top.At(0, 20), Box = Top.Beside(1, 19.5f),
                Adapt = battery => Held("deadhead", battery, EngineTier.Medium),
            },
            // Under the bed, behind the cab, turned to fit between the girder and the planks' edge.
            Components.BatteryBay("battery2", "Left battery", EngineTier.Light) with
            {
                Mount = new Vector3(7, -4.8f, -5.7f), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2),
                Point = Top.At(7, -5), Box = Top.Beside(1, 2), Adapt = battery => Held("deadhead", battery, EngineTier.Light, "second"),
            },
            // The lifted suspension on the off-road one's axles, set 8 cm lower under longer springs.
            Covered(Sprung(new SlotDefinition("suspension") { Point = Top.At(-5.3f, 15.2f), Box = Top.Beside(-1, 15.7f) }, springs, Rest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_deadhead_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_deadhead_axles_lifted.mesh") { Offset = new Vector3(0, -0.8f, 0) }]
                    : [new("madbeep_deadhead_axles_lifted.mesh")]), springs, "madbeep_deadhead_cover_rear.mesh", "madbeep_deadhead_cover_front.mesh"),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(9.5f, Rest, -13.5f), Point = Top.At(-9.5f, -13.5f), Box = Top.Beside(-1, -13.5f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, -13), Box = Top.Beside(1, -13),
                Adapt = Fitted(
                    // Back to back in the middle of the bed, the feet on its planks: two look ahead, two behind.
                    (Components.DeadheadBenches, [new("madbeep_deadhead_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.35f, -2.9f, -11.2f)) { Clip = Poses.SitLowTucked, Name = "Bed front right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.35f, -2.9f, -11.2f)) { Clip = Poses.SitLowTucked, Name = "Bed front left", Side = 1, Secured = false },
                        new SeatDefinition(new Vector3(-3.35f, -2.9f, -13.3f)) { Clip = Poses.SitLowTucked, Yaw = MathF.PI, Name = "Bed rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.35f, -2.9f, -13.3f)) { Clip = Poses.SitLowTucked, Yaw = MathF.PI, Name = "Bed rear left", Side = 1, Secured = false },
                    ]),
                    (Components.DeadheadRacks, [new("madbeep_deadhead_cargo.mesh")], null),
                    // The gun's foot as high as its barrel needs to swing over the hoops (y 12); the gunner sits below it, the feet on the bed.
                    (Components.DeadheadGunTub, [new("madbeep_deadhead_turret.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(0, -0.4f, -9.4f)) { Name = "Gunner", Secured = false }, new Vector3(0, 9.6f, -13.5f), 0),
                    ])),
            },
            Armoured("deadhead", Top.At(0, 1), Top.Beside(-1, 1), 160, 380),
        ];
    }

    /// <summary>
    /// Where the Deadhead's hubs rest under its stock axles.
    /// </summary>
    const float Rest = -4.6f;

    /// <summary>
    /// The Deadhead's four wheels resting at (+-9.5, -4.6, 15.8), out beside the head's waist, and (+-9.5, -4.6, -13.5) beside the bed (its
    /// suspension's slot sets their mounts over that by their travel), radius 3.95 without a tyre's own: the front ones steer, each pair is driven by
    /// its axle's motor (<see cref="AxleMotors"/>), the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float x = 9.5f, front = 15.8f, rear = -13.5f, radius = 3.95f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.7f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = Rest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(x, y, rear) },
            wheel with { Mount = new Vector3(-x, y, rear), Mirrored = true },
        ];
    }

    /// <summary>
    /// The Deadhead's templates: a motor at the front too, a dense battery, off-road springs and scrap plates for the upgraded fit; the strongest motors,
    /// lifted, under armor plates with a dense battery behind the cab as well for the top one; the benches on the upgraded fit, the racks with the second
    /// battery; an off-road fit, lifted, which climbs on the strongest motors with no more battery than it comes with; and three gun trucks, whose
    /// electricity comes out of the batteries: a double-barrel harpoon behind armor plates with the strongest motors; the heavy machine gun on the
    /// upgraded fit, its ammo store full (a crate and four cans: 1400 rounds); and the Gatling gun on the same fit, with a crate and four cans of its
    /// rounds (5000: over 4 minutes of fire).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition deadhead) =>
    [
        Template(deadhead, Upgraded, UpgradedFit(deadhead)),
        Template(deadhead, Max,
        [
            .. Motors(deadhead, Components.LightMotor3), .. Dense(deadhead, every: true), ("suspension", Components.LongSprings),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
        ]),
        Template(deadhead, "transport", [.. UpgradedFit(deadhead), ("bed", Components.DeadheadBenches)]),
        Template(deadhead, "cargo", [.. UpgradedFit(deadhead), .. Dense(deadhead, every: true), ("bed", Components.DeadheadRacks)]),
        Template(deadhead, "attack",
        [
            .. UpgradedFit(deadhead), .. Motors(deadhead, Components.LightMotor3), ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.DeadheadGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(deadhead, "machinegun", [.. UpgradedFit(deadhead), ("bed", Components.DeadheadGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 1, [Ammunition.CanId] = 4 } },
        Template(deadhead, "gatling", [.. UpgradedFit(deadhead), ("bed", Components.DeadheadGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.GatlingCrateId] = 1, [Ammunition.GatlingCanId] = 4 } },
        Template(deadhead, "off-road",
        [
            .. Motors(deadhead, Components.LightMotor3), ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition deadhead) =>
    [
        .. Motors(deadhead, Components.LightMotor2), .. Dense(deadhead), ("suspension", Components.OffRoadSprings), ("tyres", Components.AllTerrainTyres),
        ("armour", Components.ScrapPlates),
    ];
}
