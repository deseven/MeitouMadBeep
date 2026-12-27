using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Pangolin: an assault carrier hewn and beaten by hand, 6.2 m long on four big wheels 3.9 m apart (its physics box 24 by 10 by 62, the riders'
    /// hump and the bonnet over it as boxes of their own): the front pair steers, the rear one drives. One hunched back of boards under iron bows, plated with
    /// scales, over the engine and three riders side by side (held in, with a 5 by 5 inventory without stacking), and behind it a low platform for a troop
    /// cabin or three guns (art/build_pangolin.py makes its meshes). Heavier, tougher and slower than the trucks, and it runs over the characters it hits. A
    /// 4800 kg chassis that needs an engine, springs and tires (<see cref="PangolinSlots"/>), and takes armour of every tier: the heavy one is its whole hide.
    /// </summary>
    static VehicleDefinition Pangolin(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 62),
        Mass = 4800,
        // Its crew and an attachment's riders.
        DesignLoad = 700,
        Health = 4500,
        // The engine and the riders ahead of the middle, the bed and its beam behind it.
        CentreOfMass = new Vector3(0, -1.5f, -2.7f),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A blunt front, rough with scales (about 5.8 m²), and forged hubs and shafts that take more the faster they turn: the low-range gearbox holds it to
        // 45 km/h, and the best engine brings so heavy a thing to under 70.
        Drag = 0.5f,
        Resistance = 3.3f,
        Impacts = Impacts,
        Parts = [new VehiclePart("madbeep_pangolin_body.mesh")],
        Wheels = PangolinWheels(),
        // The hump over the riders and the bonnet over the engine, over the main box.
        Boxes = [new BodyBox(new Vector3(0, 10.4f, 7), new Vector3(26, 10.8f, 19.8f)), new BodyBox(new Vector3(0, 7, 22), new Vector3(24, 4, 10.2f))],
        // The riders sit low between the axles, where the frame drops: the floor at y -2, the hides on the bench at y 2.5.
        Seats =
        [
            new SeatDefinition(new Vector3(-6.3f, -2, 5.1f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, -2, 5.1f)) { Clip = Poses.Sit, Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(6.3f, -2, 5.1f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // A lantern on a crook at the ram's right end, one big lamp in the left end of the look-out over the bonnet (art/build_pangolin.py).
        Lights =
        [
            new VehicleLight(new Vector3(-13.7f, 1.9f, 33.6f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw },
            new VehicleLight(new Vector3(9.9f, 10.3f, 18), new Vector3(0, -0.12f, 1)) { Draw = LampDraw },
        ],
        // Lower and rougher than the Mule's: one flat blast.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.19f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
        // The chimney through the back of the hump, over the riders' roof.
        Exhausts = [new ExhaustPipe(new Vector3(0, 20.6f, -4.6f), new Vector3(0, 1, -0.3f))],
        // The bonnet's top over the engine.
        WreckFire = new Vector3(0, 10, 22),
        WreckFireSize = 18,
        Slots = PangolinSlots(),
    };

    /// <summary>
    /// The Pangolin's slots: its engine (the medium bay, hidden under the bonnet), its suspension, which draws the axles, and its wheels, all needed; armour of
    /// every tier; and its bed (its floor's top at y 2 from z -5 to -30.5, 16 wide between the haunches; art/pangolin_beds.py): a troop cabin (the back goes on
    /// over the bed: six seats in three rows facing ahead, held in under its roof) or a gun deck (two guns side by side on a stand right behind the hump, high
    /// enough to fire over it, and one behind them on the bed facing back, their gunners on stools behind plates, held in).
    /// </summary>
    static SlotDefinition[] PangolinSlots()
    {
        var engine = new Vector3(0, 6, 22);
        const float floor = 2, stand = 7.7f;
        float[] rows = [-14.4f, -22.1f, -29.8f];
        string[] cabinNames = ["Cabin 1 right", "Cabin 1 left", "Cabin 2 right", "Cabin 2 left", "Cabin 3 right", "Cabin 3 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                Mount = engine, Point = OnTop("pangolin", 0, 26), Box = Beside("pangolin", 1, 26.5f),
                // Whichever it is, it stays under the bonnet's scales.
                Draws = false, Fit = (d, _) => Voiced(d, 3, 2200),
            },
            Components.GearboxBay(EngineTier.Medium, Components.MediumLowGearbox) with { Point = OnTop("pangolin", 0, 17), Box = Beside("pangolin", 1, 16.5f) },
            // The drums under the bed, behind the riders.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-10.5f, -3, -6), OnTop("pangolin", -10.5f, -6), Beside("pangolin", -1, -6)),
                ("Left tank", new Vector3(10.5f, -3, -6), OnTop("pangolin", 10.5f, -6), Beside("pangolin", 1, -6))),
            // Each set with its axles where the wheels rest on it (art/build_pangolin.py).
            Sprung(new SlotDefinition("suspension") { Point = OnTop("pangolin", -7.4f, 23), Box = Beside("pangolin", -1, 23) },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, 1.2f, 1.3f), new(Components.LongSprings, 360, 2.4f, 1.1f)], PangolinRest,
                kit => [new(kit.Id == Components.StockSprings.Id ? "madbeep_pangolin_axles.mesh"
                    : kit.Id == Components.OffRoadSprings.Id ? "madbeep_pangolin_axles_offroad.mesh" : "madbeep_pangolin_axles_long.mesh")]),
            new SlotDefinition("tyres")
            {
                Name = "Wheels", Kind = Components.Tyres, Width = 8, Height = 8, Required = true, Stock = Components.MediumAllTerrainTyres,
                Mount = new Vector3(10.5f, -4, -18), Point = OnTop("pangolin", 10.5f, -18), Box = Beside("pangolin", 1, -18), Draws = false, Empty = SlotDefinition.NoWheels,
                // A front one of the balloon tires' size, turned to its lock and pushed up, would come through the bonnet's eaves.
                Refuses = Not(Components.MediumBalloonTyres),
                Fit = (d, tyres) => Shod(d, tyres),
            },
            new SlotDefinition("drive")
            {
                Name = "AWD", Kind = Components.Drive, Width = 6, Height = 4, Mount = new Vector3(0, -3, 4), Point = OnTop("pangolin", 0, 9), Box = Beside("pangolin", -1, 9), Draws = false,
                // A truck's heavier transfer case and shafts.
                Adapt = kit => kit with { Weight = 90 },
            },
            Armoured("pangolin", OnTop("pangolin", 0, 6), Beside("pangolin", 1, 6), 200, 450, 1100),
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 16, Point = OnTop("pangolin", 0, -17), Box = Beside("pangolin", -1, -17),
                Adapt = Fitted(
                    // On low benches, the floor 2.5 over the seat's point: the roof is no higher over the bed than that.
                    (Components.PangolinTroopCabin, [new("madbeep_pangolin_cabin.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-5, floor - 2.5f, z)) { Clip = Poses.SitLowTucked, Name = cabinNames[2 * i], Side = -1 },
                            new SeatDefinition(new Vector3(5, floor - 2.5f, z)) { Clip = Poses.SitLowTucked, Name = cabinNames[2 * i + 1], Side = 1 },
                        }),
                    ]),
                    (Components.PangolinGunDeck, [new("madbeep_pangolin_guns.mesh")],
                    [
                        Gunner("Right gunner", new Vector3(-7.6f, stand + 8.3f, -14), stand, 0, s => s with { Side = -1 }),
                        Gunner("Left gunner", new Vector3(7.6f, stand + 8.3f, -14), stand, 0, s => s with { Side = 1 }),
                        Gunner("Rear gunner", new Vector3(0, floor + 8.3f, -22.6f), floor, MathF.PI, s => s with { Yaw = MathF.PI }),
                    ])),
            },
        ];
    }

    /// <summary>
    /// Where the Pangolin's hubs rest on its stock springs, in the middle of its drawn axles.
    /// </summary>
    const float PangolinRest = -3.7f;

    /// <summary>
    /// The Pangolin's four wheels, radius 5.5, as big as its haunches and the bonnet leave room for: the front ones steering, the rear ones driven (an AWD kit
    /// drives all), the left ones mirrored. Their travel is the off-road springs' (the stock ones have 0.6 of it: 3).
    /// </summary>
    static WheelDefinition[] PangolinWheels()
    {
        const float x = 10.5f, front = 21, rear = -18, radius = 5.5f, travel = 3 / 0.6f;
        var wheel = new WheelDefinition(Vector3.Zero, radius) { Travel = travel, Width = 4, Mesh = StockTyre, MeshSize = Vector2.One };
        float y = PangolinRest + (1 - wheel.Rest) * travel;
        return
        [
            wheel with { Mount = new Vector3(x, y, front), Steers = true },
            wheel with { Mount = new Vector3(-x, y, front), Steers = true, Mirrored = true },
            wheel with { Mount = new Vector3(x, y, rear), Driven = true },
            wheel with { Mount = new Vector3(-x, y, rear), Driven = true, Mirrored = true },
        ];
    }

    /// <summary>
    /// The Pangolin's templates, each on the standard gearbox: a V8 diesel for the upgraded fit, the V10 diesel fully tuned under heavy plating for the top one;
    /// the troop cabin under armor plates on the V10 diesel with a twin turbo; the assault fit under heavy plating: the gun deck with two multi-barrel harpoons
    /// firing ahead and a harpoon turret behind, the V10 diesel with a twin turbo and two generators for their electricity.
    /// </summary>
    static VehicleTemplate[] PangolinTemplates(VehicleDefinition pangolin) =>
    [
        Template(pangolin, Upgraded, PangolinUpgraded(pangolin)),
        Template(pangolin, Max, PangolinMax(pangolin)),
        Template(pangolin, "transport",
        [
            .. PangolinUpgraded(pangolin), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumInjection),
            .. Tanks(pangolin, true), ("bed", Components.PangolinTroopCabin), ("armour", Components.ArmourPlates),
        ]),
        Template(pangolin, "attack",
        [
            .. PangolinMax(pangolin), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumGenerator, EngineUpgrades.MediumGenerator),
            ("bed", Components.PangolinGunDeck), .. Armed("bed", Components.MultiHarpoonTurret, Components.MultiHarpoonTurret, Components.HarpoonTurretMk2),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> PangolinUpgraded(VehicleDefinition pangolin) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(pangolin, false), ("suspension", Components.OffRoadSprings),
        ("tyres", Components.MediumAllTerrainTyres), ("drive", Components.TransferCase), ("armour", Components.ScrapPlates), ("gearbox", Components.MediumGearbox),
    ];

    static IEnumerable<(string, ComponentDefinition?)> PangolinMax(VehicleDefinition pangolin) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(pangolin, true), ("suspension", Components.LongSprings),
        ("tyres", Components.MediumOffRoadTyres), ("drive", Components.TransferCase), ("armour", Components.HeavyPlating), ("gearbox", Components.MediumGearbox),
    ];
}
