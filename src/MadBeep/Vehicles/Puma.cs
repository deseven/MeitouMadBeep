using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Puma: a muscle car's front on a pickup's back, cobbled from scrap, 4.7 m long (its physics box 19 by 8 by 48); its rear wheels of
    /// 0.36 m radius driven (or all four), the front ones steering, 2.8 m apart. A bonnet with a scoop, two round headlamps in the grille's ends, a two-seat
    /// cab and a pickup bed behind it that takes a bay's kit; a 5 by 5 inventory of its own (art/build_puma.py makes its meshes). It
    /// hits the characters it runs into. A 905 kg chassis that needs an engine, springs and tyres (<see cref="PumaSlots"/>: its stock
    /// V6, springs and all-terrain tyres make it 1315 kg, 80 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Puma(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(19, 8, 48),
        Mass = 905,
        DesignLoad = OneRider,
        Health = 900,
        // The engine's weight up front.
        CentreOfMass = new Vector3(0, -2.5f, 2),
        Power = VehiclePower.Engine(0),
        // A boxy armoured pickup's air drag (about 2 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6.
        Drag = 0.12f,
        Resistance = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_puma_body.mesh")],
        Wheels = PumaWheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushions' tops at y -1.7 (low, the heads under the roof; the legs reach below the floor), their middles at z 2.85: the
        // sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.8f, -6.2f, 1.35f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(3.8f, -6.2f, 1.35f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The headlamps in the grille's ends, their glass at z 22.8 (art/build_puma.py).
        Lights = HeadLights(6.9f, 0.9f, 23.25f),
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // One pipe a bank, out under the rear bumper (art/build_puma.py).
        Exhausts = Pair(5.4f, -3.6f, -23.15f, new Vector3(0, 0.1f, -1)),
        // The bonnet's scoop over the engine (art/build_puma.py, 3.25 ahead in the vehicle's space).
        WreckFire = new Vector3(0, 5.3f, 15.5f),
        WreckFireSize = 15,
        Slots = PumaSlots(),
    };

    /// <summary>
    /// The Puma's slots: its engine (the medium bay; the V8 and the V10 show an air cleaner through its scoop, the diesels a pre-cleaner), its suspension (the off-road and the
    /// lifted ones on its lifted axles, the body 10 and 18 cm higher) and its tyres, all three needed, a place for an AWD kit
    /// (without one only the rear wheels are driven), and its bed (its floor at y -0.4, z -1.55 to -21.35; art/build_puma.py): four
    /// seats in two rows (their cushions' tops at y 2, their middles at z -6.35 and -14.95), cargo racks, or a crossbow turret on a
    /// pedestal over the rear axle, tall enough to fire over the cab, its gunner on a stool in front of it; and armour up to plates.
    /// </summary>
    static SlotDefinition[] PumaSlots()
    {
        var engine = new Vector3(0, 2, 15.5f);
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6,
                Mount = engine, Point = OnTop("puma", 0, 16), Box = Beside("puma", 1, 15.2f),
                Adapt = Shown(engine, (Components.V8, "madbeep_puma_engine_v8.mesh"), (Components.V10, "madbeep_puma_engine_v8.mesh"),
                    (Components.V6Diesel, "madbeep_puma_engine_diesel.mesh"), (Components.V8Diesel, "madbeep_puma_engine_diesel.mesh"),
                    (Components.V10Diesel, "madbeep_puma_engine_diesel.mesh")),
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("puma", 0, 9), Box = Beside("puma", -1, 9) },
            // Under the bed, behind the cab.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(4, -3, -5), OnTop("puma", 4, -5), Beside("puma", 1, -5))),
            // The lifted suspension on the off-road one's axles, set 8 cm lower under longer springs.
            Sprung(new SlotDefinition("suspension") { Point = OnTop("puma", -4.9f, 15.2f), Box = Beside("puma", -1, 15.2f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], PumaRest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_puma_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_puma_axles_lifted.mesh") { Offset = new Vector3(0, -0.8f, 0) }]
                    : [new("madbeep_puma_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(8.7f, -3, -12.75f), Point = OnTop("puma", 8.7f, -12.8f), Box = Beside("puma", 1, -12), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = OnTop("puma", 0, 3), Box = Beside("puma", 1, 4.2f), Draws = false,
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = OnTop("puma", 0, -12), Box = Beside("puma", -1, -12),
                Refuses = Only(Components.PumaBenches, Components.PumaRacks, Components.PumaGunTub),
                Adapt = Fitted(
                    (Components.PumaBenches, [new("madbeep_puma_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.2f, -2.5f, -8.65f)) { Clip = Poses.SitLowTucked, Name = "Bed front right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, -2.5f, -8.65f)) { Clip = Poses.SitLowTucked, Name = "Bed front left", Side = 1, Secured = false },
                        new SeatDefinition(new Vector3(-3.2f, -2.5f, -17.85f)) { Clip = Poses.SitLowTucked, Name = "Bed rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, -2.5f, -17.85f)) { Clip = Poses.SitLowTucked, Name = "Bed rear left", Side = 1, Secured = false },
                    ]),
                    (Components.PumaRacks, [new("madbeep_puma_cargo.mesh")], null),
                    // The turret's foot on the pedestal's ring; the gunner's stool's top at y 1.
                    (Components.PumaGunTub, [new("madbeep_puma_turret.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(0, -3.5f, -8.65f)) { Name = "Gunner", Secured = false }, new Vector3(0, 6.8f, -12.75f), 0),
                    ])),
            },
            Armoured("puma", OnTop("puma", 0, 1), Beside("puma", -1, 1), 150, 350),
        ];
    }

    /// <summary>
    /// Where the Puma's hubs rest under its stock axles.
    /// </summary>
    const float PumaRest = -3;

    /// <summary>
    /// The Puma's four wheels resting at (+-7.8, -3, 15.25) and, wider under the bed's flares, (+-8.7, -3, -12.75) under the drawn axles
    /// (its suspension's slot sets their mounts over that by their travel), radius 3.6: the rear ones driven (an AWD kit drives
    /// all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] PumaWheels()
    {
        const float frontX = 7.8f, rearX = 8.7f, front = 15.25f, rear = -12.75f, radius = 3.6f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = PumaRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(frontX, y, front), Steers = true },
            wheel with { Mount = new Vector3(-frontX, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Puma's templates: a V8 for the upgraded fit, the V10 fully tuned on track units for the top one; its benches and racks on the
    /// upgraded fit, an off-road fit (a V8 diesel on low gears, lifted), and two gun trucks: a double-barrel harpoon on the pedestal over armor
    /// plates, the V10 with a twin turbo and a generator for the harpoon's electricity, on off-road tires; and the heavy machine gun on the
    /// pedestal of the upgraded fit with scrap plates, needing no electricity but rounds: it is spawned with the pedestal's ammo store full, a
    /// crate and four cans (1400 rounds); and the Gatling gun on the same fit, its drive's electricity the V8's own, spawned with a crate
    /// and four cans of its rounds (5000: over 4 minutes of fire).
    /// </summary>
    static VehicleTemplate[] PumaTemplates(VehicleDefinition puma) =>
    [
        Template(puma, Upgraded, PumaUpgraded(puma)),
        Template(puma, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(puma, true), ("suspension", Components.LongSprings),
            ("tyres", Components.TrackUnits), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
        ]),
        Template(puma, "transport", [.. PumaUpgraded(puma), ("bed", Components.PumaBenches)]),
        Template(puma, "cargo", [.. PumaUpgraded(puma), .. Tanks(puma, true), ("bed", Components.PumaRacks)]),
        Template(puma, "attack",
        [
            .. PumaUpgraded(puma), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.PumaGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(puma, "machinegun", [.. PumaUpgraded(puma), ("bed", Components.PumaGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Components.CrateId] = 1, [Components.CanId] = 4 } },
        Template(puma, "gatling", [.. PumaUpgraded(puma), ("bed", Components.PumaGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Components.GatlingCrateId] = 1, [Components.GatlingCanId] = 4 } },
        Template(puma, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(puma, false),
            ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> PumaUpgraded(VehicleDefinition puma) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(puma, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
