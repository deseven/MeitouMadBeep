using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Puma
{
    public static VehicleEntry Entry => new(PumaId, "Puma", Top, Chassis, Templates)
    {
        Own = new("Puma: components", Components.PumaBenches, Components.PumaRacks, Components.PumaGunTub),
    };

    static readonly TopView Top = new(22, 50, 480);

    /// <summary>
    /// The Puma: a small pickup a smith made after one that had worn out, of heavy plates bolted to angle iron, 4.7 m long (its physics box 19 by 8
    /// by 48); its rear wheels of 0.36 m radius driven (or all four), the front ones steering, 2.8 m apart. The engine under a closed bonnet
    /// with a grate for its heat, two deep headlamps in the grille's ends, a two-seat cab, and behind it a bed of boards that takes a bay's kit; a 5
    /// by 5 inventory of its own (art/vehicles/puma/build.py makes its meshes). It hits the characters it runs into. A 905 kg chassis that needs
    /// an engine, springs and tyres (<see cref="Slots"/>: its stock V6, springs and all-terrain tyres make it 1315 kg, 80 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(19, 8, 48),
        Mass = 905,
        DesignLoad = OneRider,
        Health = 900,
        // The engine's weight up front.
        CentreOfMass = new Vector3(0, -2.5f, 2),
        Power = VehiclePower.Engine(0),
        // A small boxy pickup's air drag (about 2 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6.
        Drag = 0.12f,
        Resistance = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_puma_body.mesh")],
        Wheels = Wheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushions' tops at y -1.7 (low, the heads under the roof; the feet in wells below the floor), their middles at z 2.85: the
        // sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.8f, -6.2f, 1.35f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(3.8f, -6.2f, 1.35f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The headlamps in the grille's ends, their glass at z 22.8 (art/vehicles/puma/form.py).
        Lights = HeadLights(6.9f, 0.9f, 23.25f),
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // One pipe a bank, out under the tail beam (art/vehicles/puma/form.py).
        Exhausts = Pair(5.4f, -3.6f, -23.15f, new Vector3(0, 0.1f, -1)),
        // Over the grate in the bonnet (art/vehicles/puma/skin.py, 3.25 ahead in the vehicle's space).
        WreckFire = new Vector3(0, 5.3f, 15.5f),
        WreckFireSize = 15,
        Slots = Slots(),
    };

    /// <summary>
    /// The Puma's slots: its engine (the medium bay; whichever it is, nothing of it shows under the closed bonnet), its suspension (the off-road and
    /// the lifted ones set the body 10 and 18 cm higher, each drawn with the axles where its wheels rest) and its tyres, all three needed, a
    /// place for an AWD kit (without one only the rear wheels are driven), and its bed (its floor at y -0.4, z -1.55 to -21.35;
    /// art/vehicles/puma/kits.py): four seats on two benches (their cushions' tops at y 1.6, their middles at z -7.15 and -16.35), cargo racks as high as
    /// the roof, or a pedestal over the rear axle, tall enough for any gun to fire over the cab, its gunner on a seat in front of it; and armour
    /// up to plates (art/vehicles/puma/armour.py).
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // The legs of whoever rides in the bed are drawn up: the headboard or the bench before them is close.
        static SeatDefinition Riding(float x, float z, int side = -1) => new(new Vector3(x, -2.9f, z)) { Clip = Poses.SitLowTucked, Side = side, Secured = false };
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6, Mount = new Vector3(0, 2, 15.5f), Point = Top.At(0, 16), Box = Top.Beside(1, 15.2f), Draws = false,
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = Top.At(0, 9), Box = Top.Beside(-1, 9) },
            // Under the bed, behind the cab.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(4, -3, -5), Top.At(4, -5), Top.Beside(1, -5))),
            Sprung(new SlotDefinition("suspension") { Point = Top.At(-4.9f, 15.2f), Box = Top.Beside(-1, 15.2f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], Rest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_puma_axles.mesh" : kit.Id == Components.LongSprings.Id ? "madbeep_puma_axles_long.mesh" : "madbeep_puma_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(8.7f, -3, -12.75f), Point = Top.At(8.7f, -12.8f), Box = Top.Beside(1, -12), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = Top.At(0, 3), Box = Top.Beside(1, 4.2f), Draws = false,
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, -12), Box = Top.Beside(-1, -12),
                Adapt = Fitted(
                    (Components.PumaBenches, [new("madbeep_puma_seats.mesh")],
                    [
                        Riding(-3.35f, -8.65f) with { Name = "Bed front right" }, Riding(3.35f, -8.65f, 1) with { Name = "Bed front left" },
                        Riding(-3.35f, -17.85f) with { Name = "Bed rear right" }, Riding(3.35f, -17.85f, 1) with { Name = "Bed rear left" },
                    ]),
                    (Components.PumaRacks, [new("madbeep_puma_cargo.mesh")], null),
                    // The gun's foot on the pedestal's top plate.
                    (Components.PumaGunTub, [new("madbeep_puma_turret.mesh")],
                    [
                        Manning(Riding(0, -8.65f) with { Name = "Gunner" }, new Vector3(0, 6.8f, -12.75f), 0),
                    ])),
            },
            Armoured("puma", Top.At(0, 1), Top.Beside(-1, 1), 150, 350) with
            {
                // What hangs over the rear wheels: the balloon tyres stand out past it.
                AdaptBeside = (kit, installed) => installed.GetValueOrDefault("tyres")?.Id == Components.BalloonTyres.Id
                    ? kit
                    : kit with { Parts = [.. kit.Parts ?? [], new VehiclePart(kit.Id == Components.ScrapPlates.Id ? "madbeep_puma_skirts_scrap.mesh" : "madbeep_puma_skirts_plates.mesh")] },
            },
        ];
    }

    /// <summary>
    /// Where the Puma's hubs rest under its stock axles.
    /// </summary>
    const float Rest = -3;

    /// <summary>
    /// The Puma's four wheels as they rest on its stock axles: inside the wings at (+-7.8, -3, 15.25) and wider, under the guards on the bed's sides,
    /// at (+-8.7, -3, -12.75) (its suspension's slot sets their mounts over that by their travel), radius 3.6: the rear ones driven (an AWD kit
    /// drives all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float frontX = 7.8f, rearX = 8.7f, front = 15.25f, rear = -12.75f, radius = 3.6f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = StockTyre, MeshSize = Vector2.One };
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
    /// The Puma's templates: a V8 for the upgraded fit, the V10 fully tuned on track units for the top one; its benches and racks on the
    /// upgraded fit, an off-road fit (a V8 diesel on low gears, lifted), and two gun trucks: a double-barrel harpoon on the pedestal over armor
    /// plates, the V10 with a twin turbo and a generator for the harpoon's electricity, on off-road tires; and the heavy machine gun on the
    /// pedestal of the upgraded fit with scrap plates, needing no electricity but rounds: it is spawned with the pedestal's ammo store full, a
    /// crate and four cans (1400 rounds); and the Gatling gun on the same fit, its drive's electricity the V8's own, spawned with a crate
    /// and four cans of its rounds (5000: over 4 minutes of fire).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition puma) =>
    [
        Template(puma, Upgraded, UpgradedFit(puma)),
        Template(puma, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(puma, true), ("suspension", Components.LongSprings),
            ("tyres", Components.TrackUnits), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
        ]),
        Template(puma, "transport", [.. UpgradedFit(puma), ("bed", Components.PumaBenches)]),
        Template(puma, "cargo", [.. UpgradedFit(puma), .. Tanks(puma, true), ("bed", Components.PumaRacks)]),
        Template(puma, "attack",
        [
            .. UpgradedFit(puma), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.PumaGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(puma, "machinegun", [.. UpgradedFit(puma), ("bed", Components.PumaGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 1, [Ammunition.CanId] = 4 } },
        Template(puma, "gatling", [.. UpgradedFit(puma), ("bed", Components.PumaGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.GatlingCrateId] = 1, [Ammunition.GatlingCanId] = 4 } },
        Template(puma, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(puma, false),
            ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition puma) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(puma, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
