using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Nodder
{
    public static VehicleEntry Entry => new(NodderId, "Keg", Top, Chassis, Templates)
    {
        Own = new("Keg: components", Components.NodderBenches, Components.NodderRacks, Components.NodderGunTub),
    };

    static readonly TopView Top = new(27, 60, 480);

    /// <summary>
    /// The Keg (nodder in every id, mesh and name in the code: saves keep them): the drillers' field car, which takes their men, tools and spares out to the
    /// wells, 5.6 m long (its physics box 20 by 8 by 54): two deep lattice girders, two riders in the open between them behind the front axle, a breast of plate
    /// before their legs and a bent pipe to hold on to; behind them on the right the boiler, an upright tank with a fire in its foot, its chimney after it
    /// and the steam engine beside it (<see cref="SteamEngineModel"/>); behind that a flat tank for its water, low between the girders on the left, and on the right
    /// an open bunker for its carbon; and behind a headboard a free bed that takes a bay's kit. Its wheels of 0.36 m radius are 3.7 m apart, the rear ones
    /// twins, driven (or all of them), the front ones steering; a 5 by 5 inventory of its own (art/vehicles/nodder/build.py makes its meshes). It hits the characters it
    /// runs into. A 2156 kg chassis with its boiler and its engine of 60 kW in it, which go no faster than 50 km/h; it needs springs and tyres
    /// (<see cref="Slots"/>: with the stock ones and its stores full it weighs 2650 kg).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => Steamed(new(id)
    {
        Name = name,
        Size = new Vector3(20, 8, 54),
        Mass = 2156,
        DesignLoad = OneRider,
        Health = 1300,
        // The boiler and the engine in the middle, the riders ahead of them, carbon, water and the bed behind; the girders and the tanks low, the boiler high.
        CentreOfMass = new Vector3(0, -2, 2),
        // An open frame's air drag, its breast, riders, boiler and headboard (about 2 m²).
        Drag = 0.12f,
        Resistance = 0.12f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_nodder_body.mesh"), .. SteamEngine(new Vector3(0.2f, 0.35f, -2.1f))],
        // The boiler from the main box up, the headboard, and the chimney to its mouth (no thing for the fallen to lie on): overturned, it lies on them.
        Boxes =
        [
            new BodyBox(new Vector3(-7.6f, 7.2f, 3.2f), new Vector3(7.8f, 7.2f, 7.8f)), new BodyBox(new Vector3(0, 6.2f, -8.9f), new Vector3(16, 4.4f, 1.2f)),
            new BodyBox(new Vector3(-9.4f, 9.5f, -4.9f), new Vector3(2, 11.8f, 2)) { Carries = false },
        ],
        Wheels = Wheels(),
        // The stock springs' axles (the lifted ones are lower).
        Drivetrain = Drivetrain with { Height = -3 },
        // The cushions' tops at y -1.4, the grating under the feet at -3.4: the knees between the front wheels, the heads in the open.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.05f, -5.9f, 11.6f)) { Clip = Poses.DriveLow, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.05f, -5.9f, 11.6f)) { Clip = Poses.SitLow, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Let into the breast.
        Lights = HeadLights(5.05f, 1.75f, 26.2f),
        // A car's twin horn (the framework's).
        Horn = new HornDefinition(),
        // Over the heads on the bed (art/vehicles/nodder/steam.py).
        Exhausts = Chimney(new Vector3(-9.4f, 15.3f, -4.9f), new Vector3(0, 1, -0.1f), 1.5f),
        // The fire in the boiler's foot.
        WreckFire = new Vector3(-7, 2, 3.2f),
        WreckFireSize = 16,
        Slots = Slots(),
    }, kw: 60, kmh: 50, dynamo: 8, heat: 164, size: 1.5f, reach: 1500);

    /// <summary>
    /// The Keg's slots: its water tank and its carbon bunker (the medium size), its suspension (the off-road springs set the body 10 cm higher, the long ones 18)
    /// and its tyres (twins behind), both needed, a place for an AWD kit (without one only the rear wheels are driven), and its bed (its floor at y 0.9, z -9.4
    /// to -26.4; art/vehicles/nodder/kits.py): two benches for four who look ahead, a cargo basket, or a gun on a stand, its foot 1.7 m over the ground; and armour, scrap
    /// or plates.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        return
        [
            // Before the headboard, each filled from beside the car: the water's mouth over the left girder, the coal on the boiler's side.
            Components.WaterBay("water", "Water tank", EngineTier.Medium) with
            {
                Mount = new Vector3(2.95f, -2.1f, -8.35f), Point = Top.At(3.75f, -6.95f), Box = Top.Beside(1, -3.4f),
            },
            Components.CarbonBay("carbon", "Carbon bunker", EngineTier.Medium) with
            {
                Mount = new Vector3(-3.6f, 1.5f, -6.9f), Point = Top.At(-3.8f, -6.9f), Box = Top.Beside(-1, -5.75f),
            },
            // Each on axles of its own, which hang as much lower as it sets the body higher, their springs more bent and on longer shackles.
            Sprung(new SlotDefinition("suspension") { Point = Top.At(-4.9f, 21.6f), Box = Top.Beside(-1, 21.6f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], Rest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_nodder_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_nodder_axles_long.mesh")]
                    : [new("madbeep_nodder_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(9.4f, -3, -15.1f), Point = Top.At(9.4f, -15.1f), Box = Top.Beside(1, -15.1f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = Top.At(0, 12), Box = Top.Beside(1, 12), Draws = false,
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, -17), Box = Top.Beside(-1, -17),
                Adapt = Fitted(
                    (Components.NodderBenches, [new("madbeep_nodder_seats.mesh")],
                    [
                        new SeatDefinition(new Vector3(-3.2f, 0.9f, -17.3f)) { Clip = Poses.SitTucked, Name = "Bed front right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, 0.9f, -17.3f)) { Clip = Poses.SitTucked, Name = "Bed front left", Side = 1, Secured = false },
                        new SeatDefinition(new Vector3(-3.2f, 0.9f, -24.7f)) { Clip = Poses.SitTucked, Name = "Bed rear right", Side = -1, Secured = false },
                        new SeatDefinition(new Vector3(3.2f, 0.9f, -24.7f)) { Clip = Poses.SitTucked, Name = "Bed rear left", Side = 1, Secured = false },
                    ]),
                    (Components.NodderRacks, [new("madbeep_nodder_cargo.mesh")], null),
                    // As low as the lowest barrel, the machine gun's on its post (8.5 over the foot), passes over the chimney's cage (17.8), and so over all else. The
                    // gunner sits low beside the stand, its wheel in both hands.
                    (Components.NodderGunTub, [new("madbeep_nodder_turret.mesh")],
                    [
                        Manning(new SeatDefinition(new Vector3(3.2f, -1.6f, -24)) { Clip = Poses.DriveLow, Name = "Gunner", Side = 1, Secured = false }, new Vector3(-2.4f, 10, -22), 0),
                    ])),
            },
            // The plates make a closed cabin of the riders' place, with an opening under a flap for each and a solid box of its own. What they hang before the tyres
            // has no room beside balloon tyres.
            Armoured("nodder", Top.At(-5.95f, 12), Top.Beside(-1, 12), 160, 400) with
            {
                Fit = (d, kit) => kit.Id != Components.ArmourPlates.Id ? d : d with
                {
                    Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Passenger" ? s with { Secured = true } : s)],
                    Boxes = [.. d.Boxes, new BodyBox(new Vector3(0, 6.95f, 14.95f), new Vector3(14, 5.9f, 10.9f))],
                    Parts = d.Wheels.Any(w => w.Radius > 4) ? d.Parts : [.. d.Parts, new VehiclePart("madbeep_nodder_armour_skirts.mesh")],
                },
            },
        ];
    }

    /// <summary>
    /// Where the Keg's hubs rest under its stock axles.
    /// </summary>
    const float Rest = -3;

    /// <summary>
    /// The Keg's wheels resting at (+-10, -3, 21.6) and, twins on one hub (drawn with the twin models), (+-9.4, -3, -15.1) outside its frame, under the drawn axles
    /// (its suspension's slot sets their mounts over that by their travel), radius 3.6: the rear ones driven (an AWD kit drives
    /// all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float across = 10, twins = 9.4f, front = 21.6f, rear = -15.1f, radius = 3.6f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = Rest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(across, y, front), Steers = true },
            wheel with { Mount = new Vector3(-across, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(twins, y, rear), Driven = true, Width = 4.5f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-twins, y, rear), Driven = true, Mirrored = true, Width = 4.5f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Keg's templates: larger stores, lifted, with all wheels driven and scrap on it for the upgraded fit, which the benches, the racks and the lighter two
    /// of the gun trucks are built on; the largest stores on the longest springs and off-road tires under plates for the top one (its engine is what it is); and an
    /// off-road one that climbs, the same running gear without the plates' weight. The gun trucks: a double-barrel harpoon under plates; a heavy machine gun,
    /// spawned with a crate and four cans of its rounds; and a Gatling gun with as much of its own.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition nodder) =>
    [
        Template(nodder, Upgraded, UpgradedFit(nodder)),
        Template(nodder, Max,
        [
            .. Tanks(nodder, true), ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ArmourPlates),
        ]),
        Template(nodder, "transport", [.. UpgradedFit(nodder), ("bed", Components.NodderBenches)]),
        Template(nodder, "cargo", [.. UpgradedFit(nodder), .. Tanks(nodder, true), ("bed", Components.NodderRacks)]),
        Template(nodder, "attack",
        [
            .. UpgradedFit(nodder), ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.NodderGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(nodder, "machinegun", [.. UpgradedFit(nodder), ("bed", Components.NodderGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 1, [Ammunition.CanId] = 4 } },
        Template(nodder, "gatling", [.. UpgradedFit(nodder), ("bed", Components.NodderGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Ammunition.GatlingCrateId] = 1, [Ammunition.GatlingCanId] = 4 } },
        Template(nodder, "off-road", [.. UpgradedFit(nodder), ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres)]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition nodder) =>
    [
        .. Tanks(nodder, false), ("suspension", Components.OffRoadSprings), ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase),
        ("armour", Components.ScrapPlates),
    ];
}
