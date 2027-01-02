using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Blade
{
    public static VehicleEntry Entry => new(BladeId, "Blade", Top, Chassis, Templates)
    {
        Own = new("Blade: components", Components.BladeBench, Components.BladeTrunk, Components.BladeTurret),
    };

    static readonly TopView Top = new(25, 49, 425);

    /// <summary>
    /// The Blade: a long low drop with thin walls, nose down, that the Ancients poured in one piece, 4.5 m long; small wheels of 0.32 m radius
    /// far out on slim axles, the hind ones driven (or the front ones, or all four), the front ones steering, 3.1 m apart. In its back are a hollow
    /// for two riders, a bay with the old machine's winding round the batteries it runs on, and a ring whose deck of boards takes a small bay's kit;
    /// between riders and batteries lies a thick round arm; a 5 by 5 inventory of its own (art/vehicles/blade/build.py makes its meshes). It hits the
    /// characters it runs into. The lightest carrier: a 590 kg chassis that needs a motor, springs and tyres, and a battery to go anywhere
    /// (<see cref="Slots"/>: the stock ones make it 955 kg, 40 kW, 81 km/h).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(20, 8, 45),
        Mass = 590,
        DesignLoad = OneRider,
        Health = 600,
        // The riders over the middle, the batteries behind it, both low in the casting.
        CentreOfMass = new Vector3(0, -2.6f, 0.5f),
        Power = OnBatteries,
        // Low and light, but open, and the arm lies across the wind: one motor of 40 kW makes 81 km/h, two 105, the strongest two the 110 of their
        // gearing.
        Drag = 0.26f,
        Resistance = 0.10f,
        Impacts = Impacts,
        // The arm.
        Boxes = [new BodyBox(new Vector3(0, 6.2f, 2.6f), new Vector3(19.6f, 3, 3))],
        Parts = [new VehiclePart("madbeep_blade_body.mesh")],
        Wheels = Wheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = Rest },
        // Two seats of slats side by side on the hollow's floor (y -3.1, where the feet are), their backs lashed to the arm; the rim at the elbows.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.05f, -5.6f, 4.8f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.05f, -5.6f, 4.8f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Clamped to the arm's ends (art/vehicles/blade/build.py).
        Lights = HeadLights(8.95f, 9.35f, 4.4f),
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // The batteries' bay.
        WreckFire = new Vector3(0, 4, -3.2f),
        WreckFireSize = 15,
        Slots = Slots(),
    };

    /// <summary>
    /// The Blade's slots: a motor for each axle (the light size: no larger one fits under it), its batteries (on a tray in the open bay behind the
    /// arm, between the old winding's loops: a medium one and, beside it, a light one), its suspension (the off-road and the lifted ones on its
    /// lifted axles, the body 10 and 18 cm higher) and its tyres; one of the motors, suspension and tyres needed; and its bed, a small bay on the
    /// boards of the tail's ring (y 0.75, z -9.7 to -20, 10.8 wide; art/vehicles/blade/build.py): a bench for two, a trunk or a turret; and scrap armour,
    /// more its walls don't carry.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // The boards' top; the bench's riders have their feet on it, and so has the gunner.
        const float deck = 0.75f;
        Springing[] springs = [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)];
        return
        [
            // The rear one hung on its axle ahead of the differential, the front one in the middle of its axle, in the nose's arch.
            .. AxleMotors(EngineTier.Light, Rest, springs, radius: 3.2f, reach: 1500, louder: 0,
                rear: (-10.85f, Top.At(0, -10.85f), Top.Beside(1, -6), "madbeep_blade_motor_rear.mesh"),
                front: (16.9f, Top.At(0, 16.9f), Top.Beside(1, 16.9f), "madbeep_blade_motor_front.mesh")),
            Components.BatteryBay("battery", "Right battery", EngineTier.Medium) with
            {
                Stock = Components.MediumBattery, Mount = new Vector3(-1.7f, -2, -3.4f), Point = Top.At(-1.7f, -3.4f), Box = Top.Beside(-1, -3.4f),
                Adapt = battery => Held("blade", battery, EngineTier.Medium),
            },
            // A quarter turned, its length along the bay.
            Components.BatteryBay("battery2", "Left battery", EngineTier.Light) with
            {
                Mount = new Vector3(2.6f, -2, -1.2f), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2), Point = Top.At(2.6f, -1.2f),
                Box = Top.Beside(1, 2), Adapt = battery => Held("blade", battery, EngineTier.Light, "second"),
            },
            // The lifted suspension on the off-road one's axles, set 8 cm lower under longer springs.
            Covered(Sprung(new SlotDefinition("suspension") { Point = Top.At(-6, 16.9f), Box = Top.Beside(-1, 17.4f) }, springs, Rest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_blade_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_blade_axles_lifted.mesh") { Offset = new Vector3(0, -0.8f, 0) }]
                    : [new("madbeep_blade_axles_lifted.mesh")]), springs, "madbeep_blade_cover_rear.mesh", "madbeep_blade_cover_front.mesh"),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(10, -3, -13.8f), Point = Top.At(10, -13.8f), Box = Top.Beside(1, -13.8f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 8, Height = 6, Point = Top.At(0, -14.9f), Box = Top.Beside(-1, -14.9f),
                Adapt = Fitted(
                    (Components.BladeBench, [new("madbeep_blade_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.1f, deck - 2.5f, -18.1f)) { Clip = Poses.SitLowTucked, Name = "Rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.1f, deck - 2.5f, -18.1f)) { Clip = Poses.SitLowTucked, Name = "Rear left", Side = 1, Secured = false },
                    ]),
                    (Components.BladeTrunk, [new("madbeep_blade_cargo.mesh")], null),
                    // On its column so far back on the boards that even the longest barrel turns short of the arm.
                    (Components.BladeTurret, [new("madbeep_blade_turret.mesh")],
                        [Gunner("Gunner", new Vector3(0, deck + 8.3f, -18), deck, 0, s => s with { Secured = false })])),
            },
            Armoured("blade", Top.At(-7.3f, 9), Top.Beside(-1, 9.6f), 110),
        ];
    }

    /// <summary>
    /// Where the Blade's hubs rest under its stock axles.
    /// </summary>
    const float Rest = -3;

    /// <summary>
    /// The Blade's four wheels resting at (+-10.4, -3, 16.9), under the neck and clear of it when they steer, and at (+-10, -3, -13.8) under the tail's
    /// ring, both on the drawn axles (its suspension's slot sets their mounts over that by their travel), small and narrow: radius 3.2. The front ones
    /// steer, each pair is driven by its axle's motor (<see cref="AxleMotors"/>), the left ones mirrored. Their travel is the off-road springs' (the
    /// stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float frontX = 10.4f, rearX = 10, front = 16.9f, rear = -13.8f, radius = 3.2f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = Rest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(frontX, y, front), Steers = true },
            wheel with { Mount = new Vector3(-frontX, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Mirrored = true },
        ];
    }

    /// <summary>
    /// The Blade's templates: a motor at the front too, a dense battery and off-road springs for the upgraded fit, the strongest motors on long springs and
    /// off-road tires and a dense battery in the flank as well for the top one; the bench on the upgraded fit, the trunk with the second battery; and three
    /// gun cars, whose electricity comes out of the batteries: a double-barrel harpoon with the strongest motors, and the machine gun and the Gatling gun on
    /// the upgraded fit, each spawned with a crate of its rounds; and an off-road fit, lifted, which climbs on the strongest motors with no more battery than it
    /// comes with.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition blade) =>
    [
        Template(blade, Upgraded, UpgradedFit(blade)),
        Template(blade, Max,
        [
            .. Motors(blade, Components.LightMotor3), .. Dense(blade, every: true), ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres),
            ("armour", Components.ScrapPlates),
        ]),
        Template(blade, "transport", [.. UpgradedFit(blade), ("bed", Components.BladeBench)]),
        Template(blade, "cargo", [.. UpgradedFit(blade), .. Dense(blade, every: true), ("bed", Components.BladeTrunk)]),
        Template(blade, "attack",
        [
            .. UpgradedFit(blade), .. Motors(blade, Components.LightMotor3), ("tyres", Components.OffRoadTyres),
            ("bed", Components.BladeTurret), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(2) },
        Template(blade, "machinegun", [.. UpgradedFit(blade), ("bed", Components.BladeTurret), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 1 } },
        Template(blade, "gatling", [.. UpgradedFit(blade), ("bed", Components.BladeTurret), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.GatlingCrateId] = 1 } },
        Template(blade, "off-road",
        [
            .. Motors(blade, Components.LightMotor3), ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition blade) =>
    [
        .. Motors(blade, Components.LightMotor2), .. Dense(blade), ("suspension", Components.OffRoadSprings), ("tyres", Components.AllTerrainTyres),
        ("armour", Components.ScrapPlates),
    ];
}
