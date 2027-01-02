using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Bear
{
    public static VehicleEntry Entry => new(BearId, "Bear", Top, Chassis, Templates)
    {
        Own = new("Bear: components", Components.BearHold, Components.BearTroopCabin, Components.BearGunDeck),
    };

    static readonly TopView Top = new(34, 80, 480);

    /// <summary>
    /// The tracks (art/vehicles/bear/build.py): their middles across; the road wheels' mounts' height (their hubs at rest on the stock suspension at y -5.5,
    /// the ground at -9), a road wheel's drawn radius, and its radius with its belt's link under it.
    /// </summary>
    const float TrackX = 11.9f, RoadY = -4.42f, RoadRadius = 2.9f, Sole = 3.5f;

    /// <summary>
    /// The Bear, the barge yard's crawler: a small landing barge set down between two tracks as long as itself, 6.9 m long and 3.1 m wide
    /// over the shelves above them (its physics box 30 by 10 by 64, the strongbox and the bow boxes of their own). A crew of three sits low
    /// in the tub under a lid (held in), looking out through a band across its front and a port at each side, with a 5 by 5 inventory
    /// without stacking; behind them the engine room, hidden, and an open hold that takes a body (art/vehicles/bear/build.py makes its meshes). The
    /// slowest and toughest on wheels or tracks but the Dromedary, and it runs over the characters it hits. It turns by its tracks' drive. A
    /// chassis that needs an engine, running gear and springs (<see cref="Slots"/>), and takes armour.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(30, 10, 64),
        // A tub of 6 to 8 mm plate and a lid of the same, its tracks' frames bolted to it: 8 t with its stock parts.
        Mass = 5490,
        // Its crew and an attachment's riders.
        DesignLoad = 700,
        Health = 5000,
        // Over the middle of the road wheels, so that it stands level: the crew ahead, the engine between them and the hold.
        CentreOfMass = new Vector3(0, -1.5f, -2),
        Power = VehiclePower.Engine(0),
        // A blunt tub's air drag (about 6 m²). What its long dry-pinned belts lose going round is ten times that at speed: they hold it to
        // about 35 km/h on the V6 diesel, before its low-range gearbox does.
        Drag = 0.37f,
        Resistance = 3.7f,
        Impacts = Impacts,
        Ground = Components.Tracked,
        Parts = [new VehiclePart("madbeep_bear_body.mesh")],
        Wheels = FullTrack(),
        // The strongbox up to its shield's edge over the main box, the bow ahead of the tracks.
        Boxes = [new BodyBox(new Vector3(0, 10.1f, 10.6f), new Vector3(25, 10.2f, 33)), new BodyBox(new Vector3(0, 3.5f, 33.6f), new Vector3(18, 6, 3.4f))],
        // On the tub's floor at y -2.6, the middle one set back a little for the elbows: their eyes half a metre behind the band.
        Seats =
        [
            new SeatDefinition(new Vector3(-5.7f, -2.6f, 18.6f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, -2.6f, 17.2f)) { Clip = Poses.Sit, Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(5.7f, -2.6f, 18.6f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // Over the shield's corners.
        Lights = HeadLights(8, 17.2f, 27.2f),
        // Lower and rougher than the Mule's: one flat blast.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.19f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
        // The funnel's mouth over the engine room, bent back.
        Exhausts = [new(new Vector3(-6.2f, 23.3f, 0.2f), new Vector3(0, 0.83f, -0.56f))],
        // The lid over the engine.
        WreckFire = new Vector3(-2, 14.8f, 3),
        WreckFireSize = 18,
        Slots = Slots(),
    };

    /// <summary>
    /// The Bear's slots: its engine (the medium bay, under the lid behind the crew: never seen, every engine blows through the one funnel), its
    /// running gear (the full track, the only one it takes: its frames are the slot's, its wheels and belts the chassis'), its suspension, all
    /// three needed; armour of every tier; and its hold (its floor's top at y 2 from z -3.6 to -32, its rail at y 6.5; art/vehicles/bear/build.py): a
    /// cargo hold, a troop cabin (eight seats on two benches along its sides facing inward, held in under its roof) or a gun deck on the
    /// hold's rail for two gunners back to back, one looking ahead over the lid, one astern, held in behind a parapet as high as the lid.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        const float floor = 2, deck = 6.5f, middle = -19.25f;
        float[] rows = [-8.4f, -14.9f, -21.4f, -27.9f];
        string[] cabinNames = ["Cabin 1 right", "Cabin 1 left", "Cabin 2 right", "Cabin 2 left", "Cabin 3 right", "Cabin 3 left", "Cabin 4 right", "Cabin 4 left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                Mount = new Vector3(-2, -2, 4), Point = Top.At(-2, 5), Box = Top.Beside(1, 5), Draws = false,
                Fit = (d, _) => Voiced(d, 3, 2200),
            },
            // Under the foredeck, between the sprockets.
            Components.GearboxBay(EngineTier.Medium, Components.MediumLowGearbox) with { Point = Top.At(0, 29), Box = Top.Beside(1, 29) },
            // Either side of the engine, filled through the caps on the shelves.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-8, 0, -3), Top.At(-13.4f, -5.6f), Top.Beside(-1, -5.6f)),
                ("Left tank", new Vector3(8, 0, -3), Top.At(13.4f, -5.6f), Top.Beside(1, -5.3f))),
            new SlotDefinition("gear")
            {
                Name = "Wheels", Kind = Components.Gear, Width = 12, Height = 20, Required = true, Stock = Components.FullTrack,
                Point = Top.At(11.9f, -15.3f), Box = Top.Beside(1, -15.3f), Empty = SlotDefinition.NoWheels,
                Adapt = Fitted((Components.FullTrack, [new("madbeep_bear_fulltrack.mesh")], null)),
            },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, RoadY, 17), Point = Top.At(-7.4f, 19), Box = Top.Beside(-1, 20.5f), Draws = false },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, Frequency: 1.3f), new(Components.LongSprings, 360, Frequency: 1.1f)]),
            Armoured("bear", Top.At(-10, 12), Top.Beside(-1, 10.5f), 250, 550, 1300),
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 16, Point = Top.At(0, -17), Box = Top.Beside(-1, -17),
                Adapt = Fitted(
                    (Components.BearHold, [new("madbeep_bear_hold.mesh")], null),
                    // Their backs to the walls, their feet to the middle; the front pair just behind the lid's rear edge.
                    (Components.BearTroopCabin, [new("madbeep_bear_cabin.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-9.6f, floor, z)) { Clip = Poses.Sit, Name = cabinNames[2 * i], Side = -1, Yaw = MathF.PI / 2 },
                            new SeatDefinition(new Vector3(9.6f, floor, z)) { Clip = Poses.Sit, Name = cabinNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2 },
                        }),
                    ]),
                    // The mounts beside each other on the deck's middle bulkhead, so high that the guns swing over the lid, the front one on
                    // the left, where the funnel isn't before it. With the gunners back to back neither gun crosses the other at rest.
                    (Components.BearGunDeck, [new("madbeep_bear_guns.mesh")],
                    [
                        Gunner("Front gunner", new Vector3(5, deck + 8.3f, middle), deck, 0, s => s with { Side = 1 }),
                        Gunner("Rear gunner", new Vector3(-5, deck + 8.3f, middle), deck, MathF.PI, s => s with { Yaw = MathF.PI, Side = -1 }),
                    ])),
            },
        ];
    }

    /// <summary>
    /// The full track: five road wheels a side from z 19 to -23, each on the ground and driven, not drawn themselves: their belt draws them,
    /// 0.5 m wide. The first and the last stand less than twice the gauge apart: a much longer sole turns badly.
    /// </summary>
    internal static WheelDefinition[] FullTrack()
    {
        float[] zs = [19, 8.5f, -2, -12.5f, -23];
        return
        [
            .. zs.SelectMany((z, i) => new[] { 1, -1 }.Select((side, k) => new WheelDefinition(new Vector3(side * TrackX, RoadY, z), Sole)
            {
                Travel = 3, Width = 5, Driven = true, Track = i == 0 ? Belt(k, zs) : null,
            })),
        ];
    }

    /// <summary>
    /// A side's belt, drawn from the first of its road wheels (<paramref name="first"/>, the vehicle's wheel; every second one from there on is that
    /// side's): round a sprocket ahead, under the road wheels, round an idler behind and back over two rollers, all but the road wheels fixed to
    /// the body. So many links that one is as long as the sprocket's teeth stand apart (art/vehicles/bear/build.py puts the teeth between them).
    /// </summary>
    static TrackDefinition Belt(int first, float[] zs)
    {
        TrackWheel Fixed(float z, float y, float radius, string mesh) => new(new Vector2(z - zs[0], y - RoadY), radius) { Mesh = mesh };
        return new TrackDefinition("madbeep_bear_link.mesh")
        {
            Links = 56,
            Wheels =
            [
                Fixed(28.2f, -3, 3.5f, "madbeep_bear_sprocket.mesh"),
                .. zs.Select((_, i) => new TrackWheel(Vector2.Zero, RoadRadius) { Mesh = "madbeep_bear_roadwheel.mesh", Rides = first + 2 * i }),
                Fixed(-29.47f, -3.4f, 3.2f, "madbeep_bear_idler.mesh"),
                Fixed(-11.5f, -0.75f, 1, "madbeep_bear_roller.mesh"),
                Fixed(8.5f, -0.45f, 1, "madbeep_bear_roller.mesh"),
            ],
        };
    }

    /// <summary>
    /// The Bear's templates, all on its low-range gearbox: its belts leave a faster one little to do, and it needs the pull to turn. The V8
    /// diesel for the upgraded fit, the V10 diesel fully tuned under heavy plating for the top one; the troop cabin under armor plates on the
    /// same engine; the assault fit: the gun deck with two multi-barrel harpoons under heavy plating, the V10 diesel with a twin turbo and
    /// two generators for their electricity.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition bear) =>
    [
        Template(bear, Upgraded, UpgradedFit(bear)),
        Template(bear, Max, MaxFit(bear)),
        Template(bear, "transport",
        [
            .. UpgradedFit(bear), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumInjection),
            .. Tanks(bear, true), ("bed", Components.BearTroopCabin), ("armour", Components.ArmourPlates),
        ]),
        Template(bear, "attack",
        [
            .. MaxFit(bear), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumGenerator, EngineUpgrades.MediumGenerator),
            ("bed", Components.BearGunDeck), .. Armed("bed", Components.MultiHarpoonTurret, Components.MultiHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition bear) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(bear, false), ("suspension", Components.OffRoadSprings),
        ("armour", Components.ScrapPlates),
    ];

    static IEnumerable<(string, ComponentDefinition?)> MaxFit(VehicleDefinition bear) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(bear, true), ("suspension", Components.LongSprings),
        ("armour", Components.HeavyPlating),
    ];
}
