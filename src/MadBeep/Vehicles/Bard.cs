using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Bard
{
    public static VehicleEntry Entry => new(BardId, "Bard", Top, Chassis, Templates)
    {
        Own = new("Bard: components", Components.BardBenches, Components.BardRacks, Components.BardGunTub),
    };

    static readonly TopView Top = new(23, 51, 480);

    /// <summary>
    /// The Bard: a car made to be armoured like a war beast, from the armourers' standard parts, 5 m long (its physics box 19 by 8 by 48);
    /// its rear wheels of 0.39 m radius driven (or all four), the front ones steering, 2.9 m apart. Everything hangs on two forged rails
    /// that run from the tail to over the front wheels: two riders side by side in the open behind a low breast, the engine at their backs
    /// under a ribbed shell, then a low bed that takes a bay's kit; a 5 by 5 inventory of its own (art/vehicles/bard/build.py makes its meshes). It
    /// hits the characters it runs into. A 1525 kg chassis that needs an engine, springs and tyres (<see cref="Slots"/>: its stock V6,
    /// springs and all-terrain tyres make it 2 t, 80 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(19, 8, 48),
        // The rails alone are 5 m of iron as thick as a thigh each.
        Mass = 1525,
        DesignLoad = OneRider,
        Health = 1400,
        // The engine and the riders ahead of the middle, the heavy rails high over the axles.
        CentreOfMass = new Vector3(0, -2.3f, 1.5f),
        Power = VehiclePower.Engine(0),
        // An open car's air drag behind a blunt breast (about 2.3 m²), its heavy axles' on top: it still runs to its gearbox's redline.
        Drag = 0.14f,
        Resistance = 0.16f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_bard_body.mesh")],
        Wheels = Wheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = Rest },
        // The cushions' tops at y 1.3, the floor at y -0.75, the rails at the elbows: open to everything until plates close the riders in.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.6f, -3.2f, 11)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.6f, -3.2f, 11)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Under the breast, their glass at z 23.5 (art/vehicles/bard/build.py's LAMP).
        Lights = HeadLights(4.3f, -1.65f, 23.9f),
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // The stack on the left rail, behind the engine, low enough for the bed's gun to swing over it (art/vehicles/bard/build.py's STACK).
        Exhausts = [new ExhaustPipe(new Vector3(7.85f, 10.9f, -3.85f), new Vector3(0, 0.98f, -0.2f))],
        // Out of the shell over the engine.
        WreckFire = new Vector3(0, 8.5f, 2),
        WreckFireSize = 15,
        Slots = Slots(),
    };

    /// <summary>
    /// The Bard's slots: its engine (the medium bay under the shell, any engine as it is, with a pipe of its own to the stack), its
    /// suspension (the off-road and the lifted ones on its lifted axles, the body 10 and 18 cm higher) and its tyres, all three needed; a
    /// place for an AWD kit (without one only the rear wheels are driven); its bed (its floor at y 0, z -3.5 to -21.9): two benches back to
    /// back for four, cargo racks, or a gun on a pedestal over the rear axle, its gunner on a seat hung on the post; and armour up to plates.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6, Mount = EngineFoot, Point = Top.At(0, 2.9f), Box = Top.Beside(1, 3),
                Adapt = engine => engine.Mesh is { } mesh
                    ? engine with { Parts = [new VehiclePart(mesh), new VehiclePart(mesh.Replace("_engine_", "_bard_pipes_")) { Offset = -EngineFoot }] }
                    : engine,
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = Top.At(0, 6.5f), Box = Top.Beside(-1, 7) },
            // The drum slung under the left rail.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(7.5f, -1.75f, -5.25f), Top.At(7.5f, -5.25f), Top.Beside(1, -5.5f))),
            // The lifted suspension on the off-road one's axles, set 8 cm lower under longer springs.
            Sprung(new SlotDefinition("suspension") { Point = Top.At(-4.9f, 15.2f), Box = Top.Beside(-1, 15.2f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], Rest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_bard_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_bard_axles_lifted.mesh") { Offset = new Vector3(0, -0.8f, 0) }]
                    : [new("madbeep_bard_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(8.9f, -3, -13.25f), Point = Top.At(8.9f, -13.3f), Box = Top.Beside(1, -13.3f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = Top.At(0, 14), Box = Top.Beside(1, 14), Draws = false,
                // Its front shaft tilts from the joint under the engine to the front axle, wherever the suspension listed before holds that.
                Fit = (d, _) => d with
                {
                    Parts =
                    [
                        .. d.Parts, new VehiclePart("madbeep_bard_awd.mesh"),
                        new VehiclePart("madbeep_bard_awd_shaft.mesh")
                        {
                            Offset = Knee,
                            Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitX, MathF.Atan2(Knee.Y - (d.Drivetrain!.Height!.Value - 0.4f), 9)),
                        },
                    ],
                },
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, -12), Box = Top.Beside(-1, -12),
                Adapt = Fitted(
                    // Back to back in the bed's middle, the cushions' tops at y 2.05: the front pair's feet reach the board before the engine, the
                    // rear pair's the one over the tail.
                    (Components.BardBenches, [new("madbeep_bard_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.2f, -2.45f, -12)) { Clip = Poses.SitLowTucked, Name = "Bed front right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, -2.45f, -12)) { Clip = Poses.SitLowTucked, Name = "Bed front left", Side = 1, Secured = false },
                        new SeatDefinition(new Vector3(-3.2f, -2.45f, -15.7f)) { Clip = Poses.SitLowTucked, Name = "Bed rear right", Yaw = MathF.PI, Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, -2.45f, -15.7f)) { Clip = Poses.SitLowTucked, Name = "Bed rear left", Yaw = MathF.PI, Side = 1, Secured = false },
                    ]),
                    (Components.BardRacks, [new("madbeep_bard_cargo.mesh")], null),
                    (Components.BardGunTub, [new("madbeep_bard_turret.mesh")], [Gunner("Gunner", new Vector3(0, 8.3f, -13.4f), 0, 0, s => s with { Secured = false })])),
            },
            // Plates close the riders in: guards at their shoulders, a screen on the dash.
            Armoured("bard", Top.At(-9, 1), Top.Beside(-1, 0.5f), 160, 400) with
            {
                Fit = (d, kit) => kit.Id == Components.ArmourPlates.Id
                    ? d with { Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Passenger" ? s with { Secured = true } : s)] }
                    : d,
            },
        ];
    }

    /// <summary>
    /// Where the Bard's engines stand: the middle of their foot, on the two bearers under its frame.
    /// </summary>
    static readonly Vector3 EngineFoot = new(0, -3, 2.9f);

    /// <summary>
    /// The joint under the Bard's engine from which an AWD kit's shaft runs 9 units ahead to the front axle (art/vehicles/bard/build.py's KNEE).
    /// </summary>
    static readonly Vector3 Knee = new(0, -4.5f, 5.8f);

    /// <summary>
    /// Where the Bard's hubs rest under its stock axles.
    /// </summary>
    const float Rest = -3;

    /// <summary>
    /// The Bard's four wheels resting under the rails at (+-9.5, -3, 16) and (+-8.9, -3, -13.25) on the drawn axles
    /// (its suspension's slot sets their mounts over that by their travel), radius 3.9: the rear ones driven (an AWD kit drives
    /// all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float frontX = 9.5f, rearX = 8.9f, front = 16, rear = -13.25f, radius = 3.9f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.8f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = Rest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(frontX, y, front), Steers = true },
            wheel with { Mount = new Vector3(-frontX, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Bard's templates: a V8 on off-road springs behind scrap plates for the upgraded fit, the V10 fully tuned under armor plates for the
    /// top one; the upgraded fit with benches (transport) and with racks and the long-range tank (cargo); three gun trucks: a double-barrel
    /// harpoon between armor plates, the V10 with a twin turbo and a generator for its electricity, and on the upgraded fit the heavy
    /// machine gun or the Gatling gun, each spawned with a crate and four cans of its rounds; and an off-road fit (a V8 diesel on low gears,
    /// lifted).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition bard) =>
    [
        Template(bard, Upgraded, UpgradedFit(bard)),
        Template(bard, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(bard, true), ("suspension", Components.LongSprings),
            ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
        ]),
        Template(bard, "transport", [.. UpgradedFit(bard), ("bed", Components.BardBenches)]),
        Template(bard, "cargo", [.. UpgradedFit(bard), .. Tanks(bard, true), ("bed", Components.BardRacks)]),
        Template(bard, "attack",
        [
            .. UpgradedFit(bard), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.BardGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(bard, "machinegun", [.. UpgradedFit(bard), ("bed", Components.BardGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 1, [Ammunition.CanId] = 4 } },
        Template(bard, "gatling", [.. UpgradedFit(bard), ("bed", Components.BardGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.GatlingCrateId] = 1, [Ammunition.GatlingCanId] = 4 } },
        Template(bard, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(bard, false),
            ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition bard) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(bard, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
