using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Loris: a long plain truck, 8.6 m long and 3.4 m high (its physics box 24 by 10 by 78, a box of its own over it for the cab with the
    /// boiler); four wheels of 0.5 m radius on axles 5.1 m apart (long: steady, and wide in its turns), the rear ones twins and driven (or all
    /// four), the front ones steering. A flat deck over the front axle, for the crew's gear or a gun; a cab of sheet and angle iron for three,
    /// open above the elbows, with a 5 by 5 inventory; right behind it, on a platform across the frame, the upright boiler between its feed water
    /// and its firewood; from there back the bare frame that takes a body, the steam engine between its rails (art/build_loris.py makes its
    /// meshes, art/loris_bow.py what stands on the deck, art/loris_fittings.py its bodies and armour). Until the mod has steam engines a motor
    /// of today drives it, out of sight, and smokes through the boiler's chimney. It runs over the characters it hits (past the impacts' heavy
    /// mass). A 3520 kg chassis that needs an engine, springs and tyres (<see cref="LorisSlots"/>: its stock V6 diesel, stock suspension and
    /// medium all-terrain tires make it 4.7 t, 110 kW, 85 km/h).
    /// </summary>
    static VehicleDefinition Loris(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 78),
        Mass = 3520,
        // Its crew and some gear; a full bed sits it lower.
        DesignLoad = 600,
        Health = 2700,
        // The frame and the firebox low; between where it lies bare, the boiler and the cab ahead, and with a body on, since what a vehicle carries
        // doesn't move it: any further ahead, the driven rear wheels of the long frame have too little on them to start uphill at full lock.
        CentreOfMass = new Vector3(0, -1, 2.5f),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A boxy medium truck's air drag (about 5.8 m²): flat out it runs to its gearbox's redline, 85 km/h on the V6 diesel.
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        // The steam engine between the rails, its cylinders toward the boiler (art/build_loris.py leaves it the room and lays its pipes).
        Parts = [new VehiclePart("madbeep_loris_body.mesh"), .. SteamEngine(new Vector3(-0.75f, 0.2f, -9.7f), 0.88f)],
        Wheels = LorisWheels(),
        // The stock springs' differentials (the lifted axles' are lower), the rods as thick for the wheels as the Puma's.
        Drivetrain = Drivetrain with { Height = -3, Radius = 0.45f },
        // The cab with the boiler behind it over the main box, which the front deck closes; the chimney is a look, so that the Loris passes wherever a
        // truck does.
        Boxes = [new BodyBox(new Vector3(0, 12.5f, 12.1f), new Vector3(24, 15.5f, 22))],
        // Side by side on the cab's bench, open above the elbows until armour plates close it (art/build_loris.py has the same points).
        Seats =
        [
            new SeatDefinition(new Vector3(-5.8f, 4, 16)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(0, 4, 16)) { Clip = Poses.Sit, Name = "Middle", Side = 1, Secured = false },
            new SeatDefinition(new Vector3(5.8f, 4, 16)) { Clip = Poses.Sit, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // In the front deck's corners (art/build_loris.py).
        Lights = HeadLights(10.75f, 4.6f, 40.2f),
        // A truck's air horn: two low, brassy notes a major third apart, heard far.
        Horn = new HornDefinition { Pitch = 180, Interval = 1.26f, Harmonics = 14, VolumeDb = 4, Reach = 2500 },
        // The boiler's chimney, under its cap (art/build_loris.py): every engine's smoke leaves through it.
        Exhausts = [new ExhaustPipe(new Vector3(0, 24.7f, 7.2f), new Vector3(0, 1, -0.3f))],
        // The boiler.
        WreckFire = new Vector3(0, 11, 7.2f),
        WreckFireSize = 18,
        Slots = LorisSlots(),
    };

    /// <summary>
    /// The Loris's slots: its engine (the medium bay, any of them out of sight), its gearbox, a fuel tank on either side of the platform, its
    /// suspension (the off-road one on its lifted axles, the body 15 cm higher) and its tyres (twins behind); engine, suspension and tyres all
    /// needed; a place for an AWD kit (without one only the rear wheels are driven); the frame behind the boiler for a body, each with a floor of
    /// its own: a cargo deck, benches (eight riders back to back, looking out over the sides, in the open), a gun platform (one gun on the roof of
    /// an ammunition store, from where it shoots over the boiler, the other low at the tail, facing back, each gunner on a stool before theirs, in
    /// the open) or a fuel tank (it carries fuel for others, who refuel from it), all heavy (the tank once full): the springs are set for the
    /// chassis with a body on; armour up to plates, which close the crew in; and the deck before the cab for a gun that turns full circle, its
    /// gunner beside it in a well between the rails (behind a breastwork once the plates are on), low enough for the driver to see over them.
    /// </summary>
    static SlotDefinition[] LorisSlots()
    {
        // The bodies' floor, the riders along the two benches (art/loris_fittings.py has the same). The front gunner's floor is as high as it takes to
        // see and aim over the chimney's cap.
        const float floor = 5.5f, stand = 12.5f;
        float[] rows = [-5.9f, -12.2f, -19, -25.3f];
        string[] rowNames = ["Row 1 right", "Row 1 left", "Row 2 right", "Row 2 left", "Row 3 right", "Row 3 left", "Row 4 right", "Row 4 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                // The steam engine is all that shows, whatever is fitted.
                Mount = new Vector3(0, 0.5f, -6), Draws = false, Point = OnTop("loris", 0, -6), Box = Beside("loris", -1, -6),
                Fit = (d, _) => Voiced(d, 2, 2000),
            },
            Components.GearboxBay(EngineTier.Medium, Components.StockGearbox(EngineTier.Medium)) with { Point = OnTop("loris", 0, 17), Box = Beside("loris", 1, 15.87f) },
            // The box for the feed water beside the boiler, and the tank under the firewood.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-8.9f, 7.3f, 7.5f), OnTop("loris", -8.9f, 7.5f), Beside("loris", -1, 5.83f)),
                ("Left tank", new Vector3(8.9f, -1.3f, 5), OnTop("loris", 8.9f, 5), Beside("loris", 1, 4.37f))),
            Sprung(new SlotDefinition("suspension") { Point = OnTop("loris", -6.8f, 26.5f), Box = Beside("loris", -1, 28.83f) },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.5f, 1.3f)], LorisRest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_loris_axles.mesh" : "madbeep_loris_axles_lifted.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(9, -3, -24.5f), Point = OnTop("loris", 9, -24.5f), Box = Beside("loris", 1, -24.5f), Draws = false, Empty = SlotDefinition.NoWheels,
                Fit = (d, tyres) => Shod(d, tyres, twin: w => !w.Steers),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 22), Point = OnTop("loris", 0, 26.5f), Box = Beside("loris", 1, 27.37f), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            new SlotDefinition("body")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 20, Point = OnTop("loris", 0, -19), Box = Beside("loris", -1, -19),
                Adapt = Fitted(
                    (Components.LorisBed, [new("madbeep_loris_cargo.mesh")], null),
                    (Components.LorisTanker, [new("madbeep_loris_tanker.mesh")], null),
                    // Back to back, looking out over the sides.
                    (Components.LorisBenches, [new("madbeep_loris_seats.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-3.9f, floor, z)) { Clip = Poses.SitTucked, Name = rowNames[2 * i], Side = -1, Yaw = -MathF.PI / 2, Secured = false },
                            new SeatDefinition(new Vector3(3.9f, floor, z)) { Clip = Poses.SitTucked, Name = rowNames[2 * i + 1], Side = 1, Yaw = MathF.PI / 2, Secured = false },
                        }),
                    ]),
                    // The front gun shoots over the boiler and swings over the other one, which covers the rear.
                    (Components.LorisGuns, [new("madbeep_loris_turrets.mesh")],
                    [
                        Gunner("Front gunner", new Vector3(0, stand + 8.3f, -12), stand, 0, s => s with { Secured = false }),
                        Gunner("Rear gunner", new Vector3(0, floor + 8.3f, -29.2f), floor, MathF.PI, s => s with { Yaw = MathF.PI, Secured = false }),
                    ])),
            },
            Armoured("loris", OnTop("loris", -6, 18), Beside("loris", -1, 17.33f), 250, 600) with
            {
                // The plates close the cab up to its roof, with slits at the crew's eyes; the scrap leaves them in the open.
                Fit = (d, kit) => kit.Id == Components.ArmourPlates.Id
                    ? d with { Seats = [.. d.Seats.Select(s => s.Name is "Driver" or "Middle" or "Passenger" ? s with { Secured = true } : s)] }
                    : d,
            },
            // The last of the slots, so that its gunner comes after every other seat.
            new SlotDefinition("front")
            {
                Name = "Front bay", Kind = Components.Bay, Width = 8, Height = 6, Point = OnTop("loris", 0, 38), Box = Beside("loris", 1, 38.87f),
                // The gun stands as far ahead as it takes to swing its barrel past the cab (art/loris_bow.py has the same points).
                Adapt = Fitted((Components.LorisFrontGun, [new("madbeep_loris_frontgun.mesh")],
                [
                    Manning(new SeatDefinition(new Vector3(-0.2f, -2.7f, 28.2f)) { Clip = Poses.DriveLow, Name = "Bow gunner", Side = -1, Secured = false }, new Vector3(3.9f, 6.2f, 36.45f), 0),
                ])),
                AdaptBeside = LorisBow,
                // What the crew keeps there, and one more of the stock tires, lying flat.
                Empty = d => d with
                {
                    Parts = [.. d.Parts, new VehiclePart("madbeep_loris_foredeck.mesh"), new VehiclePart("madbeep_tyre_allterrain_item.mesh")
                    {
                        Offset = new Vector3(6.5f, 7.9f, 31), Scale = 1.25f, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitZ, MathF.PI / 2),
                    }],
                },
            },
        ];
    }

    /// <summary>
    /// The bow gun's place beside what else is fitted. Armor plates stand before its gunner and on both sides, up to their chest: they are held. A gun
    /// on the pintle goes on the post, or its barrel would turn through the gunner's head: they sit too far from the mount for
    /// <see cref="Components.OnPosts"/> to raise it.
    /// </summary>
    static ComponentDefinition LorisBow(ComponentDefinition kit, IReadOnlyDictionary<string, ComponentDefinition> installed)
    {
        if (installed.GetValueOrDefault("armour")?.Id == Components.ArmourPlates.Id) kit = kit with { Seats = [.. kit.Seats.Select(s => s with { Secured = true })] };
        return installed.GetValueOrDefault(SlotDefinition.FittedId("front", Components.MountId(0)))?.Weapon is not { Building: null, Carriage: not null } ? kit : kit with
        {
            Parts = [.. kit.Parts ?? [], new VehiclePart("madbeep_mg_post.mesh") { Offset = kit.Weapons[0].Position }],
            Weapons = [.. kit.Weapons.Select(w => w with { Position = w.Position + new Vector3(0, 5, 0) })],
        };
    }

    /// <summary>
    /// Where the Loris's hubs rest under its stock axles.
    /// </summary>
    const float LorisRest = -3;

    /// <summary>
    /// The Loris's wheels resting at (+-10.2, -3, 26.5) and, twins on one hub 0.61 m wide (drawn with the twin models), (+-9, -3, -24.5) under the
    /// drawn axles (its suspension's slot sets their mounts over that by their travel), radius 5: the rear ones driven (an AWD kit drives all),
    /// the front ones steering, the left ones mirrored. Turned hard over with their springs pressed flat, the widest tyres just clear the mudguards
    /// and the cab's floor. Their travel is the off-road springs' (the stock ones have 0.6 of it: 2.5).
    /// </summary>
    static WheelDefinition[] LorisWheels()
    {
        const float x = 10.2f, rearX = 9, front = 26.5f, rear = -24.5f, radius = 5, travel = 2.5f / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 3.2f, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = LorisRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(rearX, y, rear), Driven = true, Width = 6.1f, Mesh = Twin(StockTyre) },
            wheel with { Mount = new Vector3(-rearX, y, rear), Driven = true, Mirrored = true, Width = 6.1f, Mesh = Twin(StockTyre) },
        ];
    }

    /// <summary>
    /// The Loris's templates: a V8 diesel for the upgraded fit, the V10 diesel fully tuned for the top one; and a body each with what carries
    /// it: the cargo bed and the benches on the V10 diesel with a twin turbo (the benches with armor plates), the gun platform with a mkII and a
    /// double-barrel harpoon and one more mkII at the bow on the V10 diesel with a generator for them, with armor plates and off-road tires, and
    /// the fuel tank on the V8 diesel set up to save fuel.
    /// </summary>
    static VehicleTemplate[] LorisTemplates(VehicleDefinition loris) =>
    [
        Template(loris, Upgraded, LorisUpgraded(loris)),
        Template(loris, Max, LorisMax(loris)),
        Template(loris, "cargo", [.. LorisUpgraded(loris), .. LorisHauler(loris), ("body", Components.LorisBed)]),
        Template(loris, "transport", [.. LorisUpgraded(loris), .. LorisHauler(loris), ("armour", Components.ArmourPlates), ("body", Components.LorisBenches)]),
        Template(loris, "attack",
        [
            .. LorisMax(loris), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumGenerator),
            ("body", Components.LorisGuns), .. Armed("body", Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret),
            ("front", Components.LorisFrontGun), .. Armed("front", Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(10) },
        Template(loris, "tanker",
        [
            .. LorisUpgraded(loris), .. Engine("engine", Components.V8Diesel, EngineUpgrades.MediumInjection, EngineUpgrades.MediumFuelInjection),
            ("body", Components.LorisTanker),
        ]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> LorisUpgraded(VehicleDefinition loris) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(loris, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates),
    ];

    /// <summary>
    /// What a loaded body wants: the V10 diesel with a twin turbo, and the long-range tanks.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> LorisHauler(VehicleDefinition loris) =>
        [.. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumInjection), .. Tanks(loris, true)];

    static IEnumerable<(string, ComponentDefinition?)> LorisMax(VehicleDefinition loris) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(loris, true), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.ArmourPlates),
    ];
}
