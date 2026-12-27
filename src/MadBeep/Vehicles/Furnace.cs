using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Furnace: a road locomotive, 6.2 m long and as wide as the Mule (its physics box 24 by 10 by 62, the barrel and the crew boxes of
    /// their own over it): one enormous lying boiler with a round door for a face, on two girders and six wheels, the front ones steering, the four
    /// behind driven. The boiler's back is cut open from above, and the crew of three sits there side by side under a sheet roof, in the open, with a
    /// 5 by 5 inventory without stacking; behind them a low flat bed takes a body (art/build_furnace.py makes its meshes). It is built for steam:
    /// until the mod has steam engines a motor of today runs out of sight in the boiler and smokes through the funnel. Heavier, tougher and slower
    /// than the trucks, and it runs over the characters it hits.
    /// </summary>
    static VehicleDefinition Furnace(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 62),
        Mass = 5800,
        // Its crew and an attachment's riders.
        DesignLoad = 700,
        Health = 4000,
        // Where six equal springs carry it level: the middle of its axles.
        CentreOfMass = new Vector3(0, -1.5f, -2.7f),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A blunt boiler's air drag, the crew's roof over it (about 5.8 m², the Mule's): its low-range gearbox holds it to its speed, not the air.
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Parts =
        [
            new VehiclePart("madbeep_furnace_body.mesh"),
            // The flywheel on the left, geared down so that the eye can follow it at full revolutions; alike every sixth of a turn (its six holes).
            new VehiclePart("madbeep_furnace_flywheel.mesh")
            {
                Motion = new PartMotion(PartInput.Engine) { Pivot = new Vector3(11.55f, 5.4f, 1.9f), Axis = Vector3.UnitX, Turn = MathF.Tau / 14, Blades = 6 },
            },
        ],
        Wheels = FurnaceWheels(),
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
        // One searchlight on the front beam's right end (art/build_furnace.py).
        Lights = [new VehicleLight(new Vector3(-9.3f, 4.7f, 34.9f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw }],
        // Lower and rougher than the Mule's: one flat blast.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.19f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
        // The funnel's mouth, as high as the crew's roof (art/build_furnace.py): every engine's smoke leaves through it.
        Exhausts = [new ExhaustPipe(new Vector3(6.1f, 26.7f, 20.6f), new Vector3(0.07f, 1, -0.2f)) { Scale = 2 }],
        // On the barrel before the crew.
        WreckFire = new Vector3(0, 17, 14),
        WreckFireSize = 18,
        Slots = FurnaceSlots(),
    };

    /// <summary>
    /// The Furnace's slots: its engine (the medium bay), its running gear and its suspension, all three needed; armour of every tier; and its bed (its
    /// floor's top at y 4, over the wheels' highest, from z -4.7 to -30.5; art/build_furnace.py): racks, open benches for six along its sides
    /// facing inward, or a deck with two guns, each gunner facing out over the rim of an iron tub (held in), the right one ahead of the left one to
    /// keep the guns apart.
    /// </summary>
    static SlotDefinition[] FurnaceSlots()
    {
        const float floor = 4;
        float[] rows = [-9, -17, -25];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                // No motor of today shows: this one is a steam engine to look at. A steam engine's own machine will stand where the big pipe from the
                // boiler comes down on the right of the frame, now a turbine's casing in the body's mesh, its middle at (-10.7, -0.7, 9.4).
                Mount = new Vector3(0, 6, 12), Draws = false, Point = OnTop("furnace", 2, 17), Box = Beside("furnace", 1, 18),
                Fit = (d, _) => Voiced(d, 3, 2200),
            },
            Components.GearboxBay(EngineTier.Medium, Components.MediumLowGearbox) with { Point = OnTop("furnace", 0, 3), Box = Beside("furnace", -1, 3) },
            // The feed tank on the left, the coal box's lower half on the right.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-11.5f, 4.5f, -0.4f), OnTop("furnace", -11.8f, -0.4f), Beside("furnace", -1, -7)),
                ("Left tank", new Vector3(9.6f, 0.2f, 11.2f), OnTop("furnace", 11.5f, 11.2f), Beside("furnace", 1, 8))),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(10.5f, -4, -18), Point = OnTop("furnace", 11.5f, -21), Box = Beside("furnace", 1, -21), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 4), Point = OnTop("furnace", 0, 10), Box = Beside("furnace", -1, 13), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -4, 21), Point = OnTop("furnace", -7.3f, 22), Box = Beside("furnace", -1, 23), Draws = false },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, Frequency: 1.3f), new(Components.LongSprings, 360, Frequency: 1.1f)]),
            Armoured("furnace", OnTop("furnace", 3, 29), Beside("furnace", 1, 29), 200, 450, 1000) with
            {
                // Plates and heavy plating close the crew in up to the roof, all round, with a door over the ladder; scrap leaves it in the open.
                Fit = (d, kit) => kit.Id == Components.ScrapPlates.Id
                    ? d
                    : d with { Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Middle" or "Passenger" ? s with { Secured = true } : s)] },
            },
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 16, Point = OnTop("furnace", 0, -17), Box = Beside("furnace", -1, -17),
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
    static WheelDefinition[] FurnaceWheels()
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
    /// The Furnace's templates, each on the standard gearbox: a V8 diesel for the upgraded fit, the V10 diesel fully tuned under heavy plating for the
    /// top one; the benches under armor plates on the V10 diesel with a twin turbo; the assault fit: the gun deck with two multi-barrel harpoons under
    /// heavy plating, the V10 diesel with a twin turbo and two generators for their electricity.
    /// </summary>
    static VehicleTemplate[] FurnaceTemplates(VehicleDefinition furnace) =>
    [
        Template(furnace, Upgraded, FurnaceUpgraded(furnace)),
        Template(furnace, Max, FurnaceMax(furnace)),
        Template(furnace, "transport",
        [
            .. FurnaceUpgraded(furnace), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumInjection),
            .. Tanks(furnace, true), ("bed", Components.FurnaceBenches), ("armour", Components.ArmourPlates),
        ]),
        Template(furnace, "attack",
        [
            .. FurnaceMax(furnace), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumGenerator, EngineUpgrades.MediumGenerator),
            ("bed", Components.FurnaceGunDeck), .. Armed("bed", Components.MultiHarpoonTurret, Components.MultiHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> FurnaceUpgraded(VehicleDefinition furnace) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(furnace, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates), ("gearbox", Components.MediumGearbox),
    ];

    static IEnumerable<(string, ComponentDefinition?)> FurnaceMax(VehicleDefinition furnace) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(furnace, true), ("suspension", Components.LongSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.HeavyPlating), ("gearbox", Components.MediumGearbox),
    ];
}
