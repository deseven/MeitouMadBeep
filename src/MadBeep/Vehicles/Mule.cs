using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Mule: a hauler built like a house on a truck's frame, 7.8 m long (its physics box 24 by 10 by 78, the cab and the engine's stall
    /// boxes of their own over it); four wheels of 0.5 m radius 4.3 m apart, the rear ones driven (or all four), the front ones steering. The
    /// engine stands under a lean-to of bent sheets, open on the left, behind a crooked cooler; the cab of posts, planks and lapped plates
    /// seats three behind a slit and a shutter (held in) and has a 5 by 5 inventory, its crew's household is roped onto its roof, and behind
    /// it a bare frame takes a body (art/build_mule.py makes its meshes). It runs over the characters it hits (past the impacts' heavy mass).
    /// A 3140 kg chassis that needs an engine, springs and tyres (<see cref="MuleSlots"/>: its stock V6 diesel, stock suspension and medium
    /// all-terrain tires make it 4.3 t, 110 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Mule(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 78),
        Mass = 3140,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2500,
        // The engine's weight ahead of the cab, the frame low.
        CentreOfMass = new Vector3(0, -1, 6),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A boxy medium truck's air drag (about 5.8 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6 diesel.
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_mule_body.mesh")],
        Wheels = MuleWheels(),
        // The stock springs' differentials (the lifted axles' are lower), the rods as thick for the wheels as the Puma's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The cab and the engine's stall over the main box.
        Boxes = [new BodyBox(new Vector3(0, 12, 10), new Vector3(21, 16, 16)), new BodyBox(new Vector3(0, 9, 27), new Vector3(15, 8, 18))],
        // The bench's cushions' tops at y 8.5, their middles at z 9.5: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. In the cab, so
        // held in.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, 4, 8)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 4, 8)) { Clip = Poses.Sit, Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(6, 4, 8)) { Clip = Poses.Sit, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // One lamp over the stall's left front corner, clear of the cooler, and the lantern on its pole on the bumper's right end
        // (art/build_mule.py).
        Lights = [new VehicleLight(new Vector3(7, 16, 36.8f), new Vector3(0, -0.15f, 1)) { Draw = LampDraw }, Lantern(new Vector3(-9.4f, 11.6f, 41))],
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The stovepipe up the cab's back left corner, out behind from under its hat (art/build_mule.py).
        Exhausts = [new ExhaustPipe(new Vector3(9.4f, 24.2f, 0), new Vector3(0, 1, -0.4f))],
        // Over the engine, under its roof.
        WreckFire = new Vector3(0, 11.3f, 27),
        WreckFireSize = 18,
        Slots = MuleSlots(),
    };

    /// <summary>
    /// The Mule's slots: its engine (the medium bay: any of them stands as it is on its bearers under the stall's roof), its suspension (the
    /// off-road one on its lifted axles, the body 15 cm higher) and its tyres (twins behind), all three needed, a place for an AWD kit
    /// (without one only the rear wheels are driven), and the frame behind the cab
    /// (each body with its own floor, its top at y 5.5 from z 0.6 to -38.8; art/mule_bodies.py): a covered bed (four stacking grids of 20 by
    /// 20), a passenger box (ten seats facing ahead in five rows either side of an aisle, held in), a gun platform (three crossbow turrets
    /// down its middle on tiers stepping up toward the back, each gunner on a stump ahead of theirs behind a wall of thick planks, held in),
    /// or a fuel tank (lying along the frame between posts and poles, for others, who refuel from it), all heavy (the tank once full): the
    /// truck's springs are set for its chassis with a body on; and armour up to plates (art/mule_armour.py).
    /// </summary>
    static SlotDefinition[] MuleSlots()
    {
        // The passengers' cushions' middles: the first row's toes just clear the box's front.
        float[] rows = [-6, -13, -20, -27, -34];
        // The tiers' floors and their gunners' cushions' middles (the turrets' feet 3.5 behind and 8.3 over the gunners' feet, as the Puma's).
        (float Floor, float Z)[] gunners = [(5.5f, -3.6f), (8, -16.6f), (10.5f, -29.6f)];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left", "Row 5 right", "Row 5 left"];
        string[] gunnerNames = ["Front gunner", "Middle gunner", "Rear gunner"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                // Low between the frame's rails, its manifolds clear over them.
                Mount = new Vector3(0, 2.4f, 26.5f), Point = OnTop("mule", 0, 27), Box = Beside("mule", 1, 30),
                Fit = (d, _) => Voiced(d, 2, 2000),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("mule", 0, 20), Box = Beside("mule", 1, 18.8f) },
            // Saddle tanks on the frame's sides behind the cab.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-9, -1, -3), OnTop("mule", -9, -3), Beside("mule", -1, -3)),
                ("Left tank", new Vector3(9, -1, -3), OnTop("mule", 9, -3), Beside("mule", 1, -3.4f))),
            Sprung(new SlotDefinition("suspension") { Point = OnTop("mule", -6.8f, 25), Box = Beside("mule", -1, 25) },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.5f, 1.3f)], MuleRest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_mule_axles.mesh" : "madbeep_mule_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(8.9f, -3, -18), Point = OnTop("mule", 8.9f, -18), Box = Beside("mule", 1, -18), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 4), Point = OnTop("mule", 0, 9), Box = Beside("mule", 1, 7.7f), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            new SlotDefinition("body")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 20, Point = OnTop("mule", 0, -19), Box = Beside("mule", -1, -19),
                Adapt = Fitted(
                    (Components.CoveredBed, [new("madbeep_mule_cargo.mesh")], null),
                    (Components.MuleTanker, [new("madbeep_mule_tanker.mesh")], null),
                    // The cushions' tops at y 10, 4.5 over the floor.
                    (Components.PassengerBox, [new("madbeep_mule_bus.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-7.4f, 5.5f, z - 1.5f)) { Clip = Poses.SitTucked, Name = rowNames[2 * i], Side = -1 },
                            new SeatDefinition(new Vector3(7.4f, 5.5f, z - 1.5f)) { Clip = Poses.SitTucked, Name = rowNames[2 * i + 1], Side = 1 },
                        }),
                    ]),
                    (Components.GunPlatform, [new("madbeep_mule_turrets.mesh")],
                    [
                        .. gunners.Select((g, i) =>
                            Manning(new SeatDefinition(new Vector3(0, g.Floor, g.Z - 1.5f)) { Name = gunnerNames[i] }, new Vector3(0, g.Floor + 8.3f, g.Z - 5), 0)),
                    ])),
            },
            Armoured("mule", OnTop("mule", 0, 14), Beside("mule", -1, 14), 250, 600) with
            {
                // The plates' skirts outside the rear wheels: the balloon tires' twins stand out past them.
                AdaptBeside = (kit, installed) => kit.Id == Components.ArmourPlates.Id && installed.GetValueOrDefault("tyres")?.Id != Components.MediumBalloonTyres.Id
                    ? kit with { Parts = [.. kit.Parts ?? [], new VehiclePart("madbeep_mule_armour_skirts.mesh")] }
                    : kit,
            },
        ];
    }

    /// <summary>
    /// Where the Mule's hubs rest under its stock axles.
    /// </summary>
    const float MuleRest = -3;

    /// <summary>
    /// The Mule's wheels resting at (+-10, -3, 25) and, twins on one hub 0.61 m wide (drawn with the twin models), (+-8.9, -3, -18) under the drawn axles (its suspension's slot sets their
    /// mounts over that by their travel), radius 5: the rear ones driven (an AWD kit drives all), the front ones steering, the
    /// left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2.5).
    /// </summary>
    static WheelDefinition[] MuleWheels()
    {
        const float x = 10, rearX = 8.9f, front = 25, rear = -18, radius = 5, travel = 2.5f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = MuleRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.1f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.1f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Mule's templates: a V8 diesel for the upgraded fit, the V10 diesel fully tuned for the top one; and a body each with what carries
    /// it: the covered bed and the passenger box on the V10 diesel with a twin turbo (the box's passengers under armor plates), the gun
    /// platform with a double-barrel harpoon and two mkII's on the V10 diesel with a generator for them, under armor plates on off-road
    /// tires, and the fuel tank on the V8 diesel set up to save fuel.
    /// </summary>
    static VehicleTemplate[] MuleTemplates(VehicleDefinition mule) =>
    [
        Template(mule, Upgraded, MuleUpgraded(mule)),
        Template(mule, Max, MuleMax(mule)),
        Template(mule, "cargo", [.. MuleUpgraded(mule), .. MuleHauler(mule), ("body", Components.CoveredBed)]),
        Template(mule, "transport", [.. MuleUpgraded(mule), .. MuleHauler(mule), ("armour", Components.ArmourPlates), ("body", Components.PassengerBox)]),
        Template(mule, "attack",
        [
            .. MuleMax(mule), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("body", Components.GunPlatform),
            .. Armed("body", Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret, Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(8) },
        Template(mule, "tanker",
        [
            .. MuleUpgraded(mule), .. Engine("engine", Components.V8Diesel, EngineUpgrades.MediumInjection, EngineUpgrades.MediumFuelInjection),
            ("body", Components.MuleTanker),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> MuleUpgraded(VehicleDefinition mule) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(mule, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// What a loaded body wants: the V10 diesel with a twin turbo, and the long-range tanks.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> MuleHauler(VehicleDefinition mule) =>
        [.. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumInjection), .. Tanks(mule, true)];

    static IEnumerable<(string, ComponentDefinition?)> MuleMax(VehicleDefinition mule) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(mule, true), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
    ];
}
