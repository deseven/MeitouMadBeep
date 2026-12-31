using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Keg (nodder in every id, mesh and name in the code: saves keep them): the drillers' field car, which takes their men, tools and spares out to the
    /// wells, 5.6 m long (its physics box 20 by 8 by 54): two deep lattice girders, two riders in the open between them behind the front axle, a breast of plate
    /// before their legs and a bent pipe to hold on to; behind them on the right the boiler, an upright tank with an oil fire in its foot, its chimney after it
    /// and the steam engine beside it, and behind a headboard a free bed that takes a bay's kit. Its wheels of 0.36 m radius are 3.7 m apart, the rear ones
    /// twins, driven (or all of them), the front ones steering; a 5 by 5 inventory of its own (art/build_nodder.py makes its meshes). It is built for steam:
    /// until the mod has steam engines a motor of today goes into its bay unseen and smokes through the boiler's chimney. It hits the characters it runs into. A
    /// 1626 kg chassis that needs an engine, springs and tyres (<see cref="NodderSlots"/>: its stock V6, springs and all-terrain tyres make it 2100 kg, 80 kW,
    /// 85 km/h).
    /// </summary>
    static VehicleDefinition Nodder(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(20, 8, 54),
        Mass = 1626,
        DesignLoad = OneRider,
        Health = 1300,
        // The boiler and the engine in the middle, the riders ahead of them, fuel, water and the bed behind; the girders and the tanks low, the boiler high.
        CentreOfMass = new Vector3(0, -2, 2),
        Power = VehiclePower.Engine(0),
        // An open frame's air drag, its breast, riders, boiler and headboard (about 2 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6.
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
        Wheels = NodderWheels(),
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
        // The boiler's chimney, over the heads on the bed (art/nodder_steam.py): every engine's smoke leaves through it.
        Exhausts = [new ExhaustPipe(new Vector3(-9.4f, 15.3f, -4.9f), new Vector3(0, 1, -0.1f)) { Scale = 1.5f }],
        // The fire in the boiler's foot.
        WreckFire = new Vector3(-7, 2, 3.2f),
        WreckFireSize = 16,
        Slots = NodderSlots(),
    };

    /// <summary>
    /// The Keg's slots: its engine (the medium bay, any of them out of sight), its suspension (the off-road springs set the body 10 cm higher, the long ones 18) and
    /// its tyres (twins behind), all three needed, a place for an AWD kit (without one only the rear wheels are driven), and its bed (its floor at y 0.9, z -9.4 to
    /// -26.4; art/nodder_kits.py): two benches for four who look ahead, a cargo basket, or a gun on a stand, its foot 1.7 m over the ground; and armour, scrap
    /// or plates.
    /// </summary>
    static SlotDefinition[] NodderSlots()
    {
        return
        [
            // The steam engine is all that shows, whatever is fitted.
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6,
                Mount = new Vector3(0.2f, 0.4f, 5), Point = OnTop("nodder", 0.2f, 4.5f), Box = Beside("nodder", 1, 4.1f), Draws = false,
                Fit = (d, _) => Voiced(d, 0, 1500),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("nodder", 0.2f, -2.1f), Box = Beside("nodder", 1, -3.4f) },
            // The right one of the two flat tanks between the girders, its filler before the headboard (the left one holds the water).
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(-2.95f, -2.1f, -8.35f), OnTop("nodder", -3.75f, -6.95f), Beside("nodder", -1, -5.75f))),
            // Each on axles of its own, which hang as much lower as it sets the body higher, their springs more bent and on longer shackles.
            Sprung(new SlotDefinition("suspension") { Point = OnTop("nodder", -4.9f, 21.6f), Box = Beside("nodder", -1, 21.6f) },
                [new(Components.StockSprings, 40), new(Components.OffRoadSprings, 55, 1), new(Components.LongSprings, 70, 1.8f, 1.2f)], NodderRest,
                kit => kit.Id == Components.StockSprings.Id ? [new("madbeep_nodder_axles.mesh")]
                    : kit.Id == Components.LongSprings.Id ? [new("madbeep_nodder_axles_long.mesh")]
                    : [new("madbeep_nodder_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 6, Height = 6, Required = true, Stock = Components.AllTerrainTyres,
                Mount = new Vector3(9.4f, -3, -15.1f), Point = OnTop("nodder", 9.4f, -15.1f), Box = Beside("nodder", 1, -15.1f), Draws = false, Empty = SlotDefinition.NoWheels,
                Refuses = Not(Components.TrackUnits),
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 2), Point = OnTop("nodder", 0, 12), Box = Beside("nodder", 1, 12), Draws = false,
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Bay, Width = 10, Height = 8, Point = OnTop("nodder", 0, -17), Box = Beside("nodder", -1, -17),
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
            Armoured("nodder", OnTop("nodder", -5.95f, 12), Beside("nodder", -1, 12), 160, 400) with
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
    const float NodderRest = -3;

    /// <summary>
    /// The Keg's wheels resting at (+-10, -3, 21.6) and, twins on one hub (drawn with the twin models), (+-9.4, -3, -15.1) outside its frame, under the drawn axles
    /// (its suspension's slot sets their mounts over that by their travel), radius 3.6: the rear ones driven (an AWD kit drives
    /// all), the front ones steering, the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2).
    /// </summary>
    static WheelDefinition[] NodderWheels()
    {
        const float across = 10, twins = 9.4f, front = 21.6f, rear = -15.1f, radius = 3.6f, travel = 2 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 2.6f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = NodderRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(across, y, front), Steers = true },
            wheel with { Mount = new Vector3(-across, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(twins, y, rear), Driven = true, Width = 4.5f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-twins, y, rear), Driven = true, Mirrored = true, Width = 4.5f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Keg's templates: the upgraded fit on a V8, lifted, with all wheels driven and scrap on it, which the benches, the racks and the lighter two of the
    /// gun trucks are built on; the top one, a V10 with everything there is for it under plates; and an off-road one that climbs, a V8 diesel on low gears and
    /// the longest springs. The gun trucks: a double-barrel harpoon under plates, on the V10 with twin turbos and the generator its electricity comes from;
    /// a heavy machine gun, spawned with a crate and four cans of its rounds; and a Gatling gun, whose drive takes no more than the V8 gives, with as much of
    /// its own.
    /// </summary>
    static VehicleTemplate[] NodderTemplates(VehicleDefinition nodder) =>
    [
        Template(nodder, Upgraded, NodderUpgraded(nodder)),
        Template(nodder, Max,
        [
            .. Engine("engine", Components.V10, FullTune(EngineTier.Medium)), .. Tanks(nodder, true), ("suspension", Components.LongSprings),
            ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
        ]),
        Template(nodder, "transport", [.. NodderUpgraded(nodder), ("bed", Components.NodderBenches)]),
        Template(nodder, "cargo", [.. NodderUpgraded(nodder), .. Tanks(nodder, true), ("bed", Components.NodderRacks)]),
        Template(nodder, "attack",
        [
            .. NodderUpgraded(nodder), .. Engine("engine", Components.V10, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("tyres", Components.OffRoadTyres), ("armour", Components.ArmourPlates),
            ("bed", Components.NodderGunTub), .. Armed("bed", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
        Template(nodder, "machinegun", [.. NodderUpgraded(nodder), ("bed", Components.NodderGunTub), .. Armed("bed", Components.MachineGun)])
            with { Cargo = new Dictionary<string, int> { [Components.CrateId] = 1, [Components.CanId] = 4 } },
        Template(nodder, "gatling", [.. NodderUpgraded(nodder), ("bed", Components.NodderGunTub), .. Armed("bed", Components.GatlingGun)])
            with { Cargo = new Dictionary<string, int> { [Components.GatlingCrateId] = 1, [Components.GatlingCanId] = 4 } },
        Template(nodder, "off-road",
        [
            .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), ("gearbox", Components.MediumLowGearbox), .. Tanks(nodder, false),
            ("suspension", Components.LongSprings), ("tyres", Components.OffRoadTyres), ("drive", Components.TransferCase),
            ("armour", Components.ScrapPlates),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> NodderUpgraded(VehicleDefinition nodder) =>
    [
        .. Engine("engine", Components.V8, LightTune(EngineTier.Medium)), .. Tanks(nodder, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.AllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];
}
