using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Furnace
{
    public static VehicleEntry Entry => new(FurnaceId, "Furnace", Top, Chassis, Templates)
    {
        Own = new("Furnace: components", Components.FurnaceRacks, Components.FurnaceBenches, Components.FurnaceGunDeck),
    };

    static readonly TopView Top = new(30, 80, 480);

    /// <summary>
    /// The Furnace: a road locomotive, 6.2 m long and as wide as the Mule (its physics box 24 by 10 by 62, the barrel and the crew boxes of
    /// their own over it): one enormous lying boiler with a round door for a face, on two girders and six wheels, the front ones steering, the four
    /// behind driven. The boiler's back is cut open from above, and the crew of three sits there side by side under a sheet roof, in the open, with a
    /// 5 by 5 inventory without stacking; behind them a low flat bed takes a body (art/vehicles/furnace/build.py makes its meshes). Heavier, tougher and slower
    /// than the trucks, and it runs over the characters it hits. A 7090 kg chassis with its boiler and its engine of 160 kW in it, which go no faster
    /// than 40 km/h and take 5 minutes to get up steam; it needs wheels and springs (<see cref="Slots"/>: with the stock ones and its stores full
    /// it weighs 8.8 t).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => Steamed(new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 62),
        Mass = 7090,
        // Its crew and an attachment's riders.
        DesignLoad = 700,
        Health = 4000,
        // Where six equal springs carry it level: the middle of its axles.
        CentreOfMass = new Vector3(0, -1.5f, -2.7f),
        MaxSteer = 0.5f,
        // A blunt boiler's air drag, the crew's roof over it (about 5.8 m², the Mule's).
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Parts =
        [
            new VehiclePart("madbeep_furnace_body.mesh"),
            // The engine hangs on the right girder; its crankshaft, a longer one without the engine's own flywheel, goes on across the vehicle to the left.
            .. SteamEngine(new Vector3(-8.9f, -3.25f, 7), 0.85f).Select(p => p.Mesh == "madbeep_steam_crank.mesh" ? p with { Mesh = "madbeep_furnace_crank.mesh" } : p),
            // There a chain turns the flywheel with it, turn for turn.
            new VehiclePart("madbeep_furnace_flywheel.mesh")
            {
                Motion = new PartMotion(PartInput.Engine) { Pivot = new Vector3(11.55f, 5.4f, 1.9f), Axis = Vector3.UnitX, Turn = MathF.Tau },
            },
        ],
        Wheels = Wheels(),
        Drivetrain = Drivetrain with { Height = -4, Radius = 0.6f },
        // The barrel over the main box, the crew over the barrel's back; the funnel and the roof stop nothing.
        Boxes = [new BodyBox(new Vector3(0, 12, 14), new Vector3(21, 14, 36)), new BodyBox(new Vector3(0, 16, 1.5f), new Vector3(18, 10, 11))],
        // Side by side on a bench in the barrel's open back (its floor at y 9), the ladder up to it on the right.
        Seats =
        [
            new SeatDefinition(new Vector3(-5.8f, 9, -1.6f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(0, 9, -1.6f)) { Clip = Poses.Sit, Name = "Middle", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(5.8f, 9, -1.6f)) { Clip = Poses.Sit, Name = "Passenger", Side = -1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Searchlights on the front beam's ends (art/vehicles/furnace/build.py).
        Lights = HeadLights(9.3f, 4.7f, 34.9f),
        // Lower and rougher than the Mule's: one flat blast.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.19f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
        // The funnel, its mouth as high as the crew's roof (art/vehicles/furnace/build.py).
        Exhausts = Chimney(new Vector3(6.1f, 26.7f, 20.6f), new Vector3(0.07f, 1, -0.2f), 2),
        // On the barrel before the crew.
        WreckFire = new Vector3(0, 17, 14),
        WreckFireSize = 18,
        Slots = Slots(),
    }, kw: 160, kmh: 40, dynamo: 24, heat: 327, size: 2.6f, reach: 2200, louder: 3);

    /// <summary>
    /// The Furnace's slots: two water tanks and two carbon bunkers, a heavy one of each beside the crew and a medium one under the bed's tail; its
    /// running gear and its suspension, both needed; a place for an AWD kit (without one the front wheels only roll); armour of every
    /// tier; and its bed (its floor's top at y 4, over the wheels' highest, from z -4.7 to -30.5; art/vehicles/furnace/build.py): racks, open benches for six
    /// along its sides facing inward, or a deck with two guns, each gunner facing out over the rim of an iron tub (held in), the right one ahead of
    /// the left one to keep the guns apart.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        const float floor = 4;
        float[] rows = [-9, -17, -25];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left"];
        return
        [
            // The feed tank on the left and, hung from the tail beam, what more it takes to get as far as the others.
            Components.WaterBay("water", "Water tank", EngineTier.Heavy) with
            {
                Mount = new Vector3(9.6f, 0.2f, 11.2f), Point = Top.At(11.5f, 11.2f), Box = Top.Beside(1, 8),
            },
            Components.WaterBay("water2", "Rear tank", EngineTier.Medium) with
            {
                Mount = new Vector3(8.7f, -1.7f, -31.3f), Point = Top.At(8.7f, -32.5f), Box = Top.Beside(1, -32),
            },
            // The coal box at the driver's side, and a reserve between the girders' ends, open behind the tail beam.
            Components.CarbonBay("carbon", "Carbon bunker", EngineTier.Heavy) with
            {
                Mount = new Vector3(-11.5f, 4.5f, -0.4f), Point = Top.At(-11.8f, -0.4f), Box = Top.Beside(-1, -7),
            },
            Components.CarbonBay("carbon2", "Rear bunker", EngineTier.Medium) with
            {
                Mount = new Vector3(0, -1.5f, -30.5f), Point = Top.At(-1.8f, -32.8f), Box = Top.Beside(-1, -32),
            },
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(10.5f, -4, -18), Point = Top.At(11.5f, -21), Box = Top.Beside(1, -21), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 4), Point = Top.At(0, 10), Box = Top.Beside(-1, 13), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -4, 21), Point = Top.At(-7.3f, 22), Box = Top.Beside(-1, 23), Draws = false },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, Frequency: 1.3f), new(Components.LongSprings, 360, Frequency: 1.1f)]),
            Armoured("furnace", Top.At(3, 29), Top.Beside(1, 29), 200, 450, 1000) with
            {
                // Plates and heavy plating close the crew in up to the roof, all round, with a door over the ladder; scrap leaves it in the open.
                Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id
                    ? d
                    : d with { Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Middle" or "Passenger" ? s with { Secured = true } : s)] },
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 16, Point = Top.At(0, -17), Box = Top.Beside(-1, -17),
                Adapt = Fitted(
                    (Components.FurnaceRacks, [new("madbeep_furnace_racks.mesh")], null),
                    (Components.FurnaceBenches, [new("madbeep_furnace_benches.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-9, floor, z)) { Clip = Poses.Sit, Name = rowNames[2 * i], Side = -1, Yaw = MathF.PI / 2, Secured = false },
                            new SeatDefinition(new Vector3(9, floor, z)) { Clip = Poses.Sit, Name = rowNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2, Secured = false },
                        }),
                    ]),
                    (Components.FurnaceGunDeck, [new("madbeep_furnace_guns.mesh")],
                    [
                        Gunner("Right gunner", new Vector3(-2, floor + 8.3f, -15), floor, -MathF.PI / 2, s => s with { Yaw = -MathF.PI / 2, Side = -1 }),
                        Gunner("Left gunner", new Vector3(2, floor + 8.3f, -24.3f), floor, MathF.PI / 2, s => s with { Yaw = MathF.PI / 2, Side = 1 }),
                    ])),
            },
        ];
    }

    /// <summary>
    /// The Furnace's six wheels, radius 5: the front ones steering, the four behind driven (an AWD kit drives all), the left ones mirrored.
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const float x = 10.5f, y = -2.4f, front = 22, radius = 5, travel = 3 / 0.6f;
        var wheel = new WheelDefinition(new Vector3(x, y, front), radius) { Travel = travel, Width = 3.5f, Mesh = StockTyre, MeshSize = Vector2.One };
        return
        [
            wheel with { Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            .. new[] { -9f, -21 }.SelectMany(z => new[]
            {
                wheel with { Mount = new Vector3(x, y, z), Driven = true },
                wheel with { Mount = new Vector3(-x, y, z), Driven = true, Mirrored = true },
            }),
        ];
    }

    /// <summary>
    /// The Furnace's templates: larger stores, off-road springs, all wheels driven and scrap on it for the upgraded fit; the largest stores, the longest
    /// springs and off-road tires under heavy plating for the top one (its engine is what it is); the benches under armor plates with the largest stores; and
    /// the assault fit: the gun deck with two multi-barrel harpoons on the top fit.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition furnace) =>
    [
        Template(furnace, Upgraded, UpgradedFit(furnace)),
        Template(furnace, Max, MaxFit(furnace)),
        Template(furnace, "transport",
            [.. UpgradedFit(furnace), .. Tanks(furnace, true), ("bed", Components.FurnaceBenches), ("armour", Components.ArmourPlates)]),
        Template(furnace, "attack",
            [.. MaxFit(furnace), ("bed", Components.FurnaceGunDeck), .. Armed("bed", Components.MultiHarpoonTurret, Components.MultiHarpoonTurret)]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition furnace) =>
    [
        .. Tanks(furnace, false), ("suspension", Components.OffRoadSprings), ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase),
        ("armour", Components.ScrapPlates),
    ];

    static IEnumerable<(string, ComponentDefinition?)> MaxFit(VehicleDefinition furnace) =>
    [
        .. Tanks(furnace, true), ("suspension", Components.LongSprings), ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase),
        ("armour", Components.HeavyPlating),
    ];
}
