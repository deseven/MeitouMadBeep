using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Blade: a long low drop with thin walls, nose down, that the Ancients poured in one piece, 4.5 m long; small wheels of 0.32 m radius
    /// far out on slim axles, the hind ones driven (or all four), the front ones steering, 3.1 m apart. In its back are a hollow for two riders,
    /// a bay with the old winding round today's engine, and a ring whose deck of boards takes a small bay's kit; between riders and engine lies a
    /// thick round arm with a tall blade standing on each end, one of them broken; a 5 by 5 inventory of its own (art/build_blade.py makes its
    /// meshes). It hits the characters it runs into. The lightest carrier: a 590 kg chassis that needs an engine, springs and tyres
    /// (<see cref="BladeSlots"/>).
    /// </summary>
    static VehicleDefinition Blade(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(20, 8, 45),
        Mass = 590,
        DesignLoad = OneRider,
        Health = 600,
        // The riders over the middle, the engine behind it, both low in the casting.
        CentreOfMass = new Vector3(0, -2.6f, 0.5f),
        Power = VehiclePower.Engine(0),
        // Low and light, but open, and the blades stand in the wind: the stock V6 makes 105 km/h, only the tuned engines its gearbox's 130.
        Drag = 0.26f,
        Resistance = 0.10f,
        Impacts = Impacts,
        // The arm; the blades have none, they would catch on everything.
        Boxes = [new BodyBox(new Vector3(0, 6.2f, 2.6f), new Vector3(19.6f, 3, 3))],
        Parts = [new VehiclePart("madbeep_blade_body.mesh")],
        Wheels = BladeWheels(),
        // The stock springs' differentials (the lifted axles' are lower).
        Drivetrain = Drivetrain with { Height = BladeRest },
        // Two seats of slats side by side on the hollow's floor (y -3.1, where the feet are), their backs lashed to the arm; the rim at the elbows.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.05f, -5.6f, 4.8f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.05f, -5.6f, 4.8f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The one lamp, clamped to the arm beside the left blade (art/build_blade.py), as strong as two headlamps.
        Lights = [new VehicleLight(new Vector3(8.95f, 9.35f, 4.4f), new Vector3(0, -0.10f, 1)) { Draw = 2 * LampDraw }],
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // Out through the right window of the engine's bay and back along the flank (art/build_blade.py).
        Exhausts = [new ExhaustPipe(new Vector3(-8.9f, 1.5f, -10.5f), new Vector3(-0.1f, 0.3f, -1))],
        WreckFire = new Vector3(0, 4, -3.2f),
        WreckFireSize = 15,
        Slots = BladeSlots(),
    };

    /// <summary>
    /// The Blade's slots: its engine, standing as it is in the open bay behind the arm between the old winding's loops (the V10 diesel just fits
    /// its 9.9), its gearbox (an overdrive one: it is light and low), its suspension (the off-road and the lifted ones on its lifted axles, the
    /// body 10 and 18 cm higher) and its tyres, all needed, a place for an AWD kit (without one only the rear wheels are driven), and its bed, a
    /// small bay on the boards of the tail's ring (y 0.75, z -9.7 to -20, 10.8 wide; art/build_blade.py): a bench for two, a trunk or a turret;
    /// and scrap armour, more its walls don't carry.
    /// </summary>
    static SlotDefinition[] BladeSlots()
    {
        // The boards' top; the bench's riders have their feet on it, and so has the gunner.
        const float deck = 0.75f;
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6,
                Mount = new Vector3(0, -2, -3.4f), Point = OnTop("blade", 0, -3.4f), Box = Beside("blade", -1, -3.4f),
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.MediumOverdriveGearbox) with { Point = OnTop("blade", 0, 0), Box = Beside("blade", 1, 1.8f) },
            // In the flank behind the left end of the arm, its filler on the bay's rim.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(6.9f, 1, -3.4f), OnTop("blade", 6.9f, -3.4f), Beside("blade", 1, -5.2f))),
            // The lifted suspension on the off-road one's axles, set 8 cm lower under longer springs.
            Sprung(new SlotDefinition("suspension") { Point = OnTop("blade", -6, 16.9f), Box = Beside("blade", -1, 17.4f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], BladeRest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_blade_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_blade_axles_lifted.mesh") { Offset = new Vector3(0, -0.8f, 0) }]
                    : [new("madbeep_blade_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(10, -3, -13.8f), Point = OnTop("blade", 10, -13.8f), Box = Beside("blade", 1, -13.8f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 5), Point = OnTop("blade", 4, 16.9f), Box = Beside("blade", 1, 16.9f), Draws = false,
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("blade", 0, -14.9f), Box = Beside("blade", -1, -14.9f),
                Adapt = Fitted(
                    (Components.BladeBench, [new("madbeep_blade_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.1f, deck - 2.5f, -18.1f)) { Clip = Poses.SitLowTucked, Name = "Rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.1f, deck - 2.5f, -18.1f)) { Clip = Poses.SitLowTucked, Name = "Rear left", Side = 1, Secured = false },
                    ]),
                    (Components.BladeTrunk, [new("madbeep_blade_cargo.mesh")], null),
                    // On its column behind the radiator, where even the longest barrel turns 6 short of the blades. The mod's guns have them in
                    // their line of fire, 30 degrees to either side of straight ahead; the game's tall turrets shoot over them.
                    (Components.BladeTurret, [new("madbeep_blade_turret.mesh")],
                        [Gunner("Gunner", new Vector3(0, deck + 8.3f, -18), deck, 0, s => s with { Secured = false })])),
            },
            Armoured("blade", OnTop("blade", -7.3f, 9), Beside("blade", -1, 9.6f), 110),
        ];
    }

    /// <summary>
    /// Where the Blade's hubs rest under its stock axles.
    /// </summary>
    const float BladeRest = -3;

    /// <summary>
    /// The Blade's four wheels resting at (+-10.4, -3, 16.9), under the neck and clear of it when they steer, and at (+-10, -3, -13.8) under the tail's
    /// ring, both on the drawn axles (its suspension's slot sets their mounts over that by their travel), small and narrow: radius 3.2. The rear ones
    /// driven (an AWD kit drives all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have
    /// 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] BladeWheels()
    {
        const float frontX = 10.4f, rearX = 10, front = 16.9f, rear = -13.8f, radius = 3.2f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = BladeRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(frontX, y, front), Steers = true },
            wheel with { Mount = new Vector3(-frontX, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Blade's templates: a V8, off-road springs and all four wheels driven for the upgraded fit, the V10 fully tuned on long springs and
    /// off-road tires for the top one; the bench or the trunk on the upgraded fit; and three gun cars: a double-barrel harpoon with the V10, a
    /// twin turbo and a generator for the harpoon's electricity, and the machine gun and the Gatling gun on the upgraded fit, each spawned with
    /// a crate of its rounds; and an off-road fit, a V8 diesel on low gears, lifted.
    /// </summary>
    static VehicleTemplate[] BladeTemplates(VehicleDefinition blade) =>
    [
        Template(blade, Upgraded, BladeUpgraded(blade)),
        Template(blade, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(blade, true), ("suspension", Components.LongSprings),
            ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
        ]),
        Template(blade, "transport", [.. BladeUpgraded(blade), ("bed", Components.BladeBench)]),
        Template(blade, "cargo", [.. BladeUpgraded(blade), .. Tanks(blade, true), ("bed", Components.BladeTrunk)]),
        Template(blade, "attack",
        [
            .. BladeUpgraded(blade), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ScrapPlates),
            ("bed", Components.BladeTurret), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(2) },
        Template(blade, "machinegun", [.. BladeUpgraded(blade), ("bed", Components.BladeTurret), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Components.CrateId] = 1 } },
        Template(blade, "gatling", [.. BladeUpgraded(blade), ("bed", Components.BladeTurret), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Components.GatlingCrateId] = 1 } },
        Template(blade, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(blade, false),
            ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> BladeUpgraded(VehicleDefinition blade) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(blade, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
