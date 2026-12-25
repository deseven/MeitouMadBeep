using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The tracks' middles across, the road wheels' and the front wheels' mounts' height (their hubs at rest on the stock suspension at
    /// y -6 and -4.5, the ground at -9) and a road wheel's radius with its belt's link under it.
    /// </summary>
    const float HogTrackX = 10.5f, HogRoadY = -4.92f, HogFrontY = -3.42f, HogSole = 3;
    /// <summary>
    /// The half-track's bogie wheels: smaller ones of 0.2 m radius, their hubs at rest at y -6.4.
    /// </summary>
    const float HogBogieY = -5.32f, HogBogieSole = 2.6f;

    /// <summary>
    /// The Hog: an assault half-track cobbled from scrap on the lines of the 1930s ones, 6.2 m long and as wide as the Mule (its physics
    /// box 24 by 10 by 62, the cab and the bonnet boxes of their own over it): two steering wheels of 0.45 m radius ahead and a track
    /// unit a side under the bed, each on two sprung bogies (two wheels on the ground a side, its belt drawn over them), which drive it.
    /// A covered three-seat cab (held in) with a 5 by 5 inventory without stacking, and behind it a flat bed that takes a body
    /// (art/build_hog.py makes its meshes). Heavier, tougher and slower than the trucks, and it runs over the characters it
    /// hits. A 3340 kg chassis that needs an engine, running gear and springs (<see cref="HogSlots"/>: its stock V6 diesel,
    /// Hog half-track and stock suspension make it 5.3 t, 110 kW, 45 km/h; the full track takes the front wheels off and steers by
    /// its sides' drive), and takes armour.
    /// </summary>
    static VehicleDefinition Hog(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(24, 10, 62),
        Mass = 3340,
        // Its crew and an attachment's riders.
        DesignLoad = 700,
        Health = 3500,
        // Where the wheels carry it level: a third on the front axle, the rest on the tracks (the engine ahead, the tracks and the bed behind).
        CentreOfMass = new Vector3(0, -1.5f, -2.7f),
        Power = VehiclePower.Engine(0),
        MaxSteer = 0.5f,
        // A half-track's air drag, open at the back (about 5.8 m², the Mule's): its low-range gearbox holds it to 45 km/h on the V6 diesel.
        Drag = 0.35f,
        Resistance = 0.35f,
        Impacts = Impacts,
        Ground = Components.Tracked,
        Parts = [new VehiclePart("madbeep_hog_body.mesh")],
        Wheels = HogHalfTrack(),
        // The cab and the bonnet over the main box.
        Boxes = [new BodyBox(new Vector3(0, 12.75f, 6), new Vector3(22, 15.5f, 16)), new BodyBox(new Vector3(0, 8, 22.5f), new Vector3(13, 6, 17))],
        // The bench's cushions' tops at y 6.5, their middles at z 5: the sitting clip's hips 4.5 above and 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(-7, 2, 5.1f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(0, 2, 5.1f)) { Clip = Poses.Sit, Name = "Middle", Side = 1 },
            new SeatDefinition(new Vector3(7, 2, 5.1f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The headlamps on their brackets by the grille, their glass at z 30.5 (art/build_hog.py).
        Lights = HeadLights(8, 6, 31),
        // Lower and rougher than the Mule's: one flat blast.
        Horn = new HornDefinition { Pitch = 150, Interval = 1.19f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
        // Over the cab's roof, so the smoke clears it.
        Exhausts = [HogStack(-1, 22.5f)],
        // The bonnet's top over the engine.
        WreckFire = new Vector3(0, 11.3f, 22),
        WreckFireSize = 18,
        Slots = HogSlots(),
    };

    /// <summary>
    /// An exhaust stack's tip ahead of the cowl (art/build_hog.py), up and a little back: <paramref name="side"/> -1 the driver's.
    /// </summary>
    internal static ExhaustPipe HogStack(float side, float top) => new(new Vector3(side * 7.5f, top, 15.2f), new Vector3(0, 1, -0.3f));

    /// <summary>
    /// The Hog's slots: its engine (the medium bay; the V8s and the V10s show through its bonnet with a second stack), its
    /// running gear (the bogies under the wheels the chassis has, or the full track's own), its suspension (after the running
    /// gear: it scales that one's wheels), all three needed; armour of every tier; and its bed (its floor's top at y 2 from z -2.5 to -30.5;
    /// art/build_hog.py): a troop cabin (six seats on two benches along its sides facing inward, held in under its roof) or a gun
    /// deck (an open bench for three with its back to the cab, facing the turrets, and two crossbow turrets at its back corners
    /// facing out, each gunner on a stool outboard of theirs in a shielded tub).
    /// </summary>
    static SlotDefinition[] HogSlots()
    {
        var engine = new Vector3(0, 6, 22);
        const float floor = 2;
        float[] rows = [-8, -16, -24];
        string[] cabinNames = ["Cabin 1 right", "Cabin 1 left", "Cabin 2 right", "Cabin 2 left", "Cabin 3 right", "Cabin 3 left"];
        string[] benchNames = ["Bench right", "Bench middle", "Bench left"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Medium) with
            {
                Required = true, Stock = Components.V6Diesel,
                Mount = engine, Point = OnTop("hog", 0, 26), Box = Beside("hog", 1, 27.4f),
                Adapt = Shown(engine, (Components.V8, "madbeep_hog_engine_v8.mesh"), (Components.V8Diesel, "madbeep_hog_engine_v8.mesh"),
                    (Components.V10, "madbeep_hog_engine_v10.mesh"), (Components.V10Diesel, "madbeep_hog_engine_v10.mesh")),
                Fit = (d, fitted) => Voiced(d, 3, 2200) with
                {
                    Exhausts = fitted.Id == Components.V8.Id || fitted.Id == Components.V8Diesel.Id ? [HogStack(-1, 23.5f), HogStack(1, 23.5f)]
                        : fitted.Id == Components.V10.Id || fitted.Id == Components.V10Diesel.Id ? [HogStack(-1, 24.5f), HogStack(1, 24.5f)]
                        : d.Exhausts,
                },
            },
            Components.GearboxBay(EngineTier.Medium, Components.MediumLowGearbox) with { Point = OnTop("hog", 0, 17), Box = Beside("hog", 1, 17) },
            // Either side behind the cab.
            .. Tanked(EngineTier.Medium, ("Right tank", new Vector3(-8, 0, -3), OnTop("hog", -8, -3), Beside("hog", -1, -3)),
                ("Left tank", new Vector3(8, 0, -3), OnTop("hog", 8, -3), Beside("hog", 1, -3))),
            new SlotDefinition("gear")
            {
                Name = "Wheels", Kind = Components.Gear, Width = 12, Height = 20, Required = true, Stock = Components.HalfTrackBogies,
                Point = OnTop("hog", 11, -15), Box = Beside("hog", 1, -14.9f), Empty = SlotDefinition.NoWheels,
                Fit = (d, gear) => gear.Id == Components.FullTrack.Id ? d with { Wheels = HogFullTrack() } : d,
            },
            Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, HogFrontY, 23), Point = OnTop("hog", -7.4f, 23), Box = Beside("hog", -1, 22.9f), Draws = false },
                [new(Components.StockSprings, 200), new(Components.OffRoadSprings, 280, Frequency: 1.3f), new(Components.LongSprings, 360, Frequency: 1.1f)]),
            Armoured("hog", OnTop("hog", 0, 6), Beside("hog", -1, 6.1f), 150, 350, 850),
            new SlotDefinition("bed")
            {
                Name = "Bed", Kind = Components.Body, Width = 12, Height = 16, Point = OnTop("hog", 0, -17), Box = Beside("hog", -1, -17),
                Adapt = Fitted(
                    // The riders' hips 7.5 off the middle, their backs to the walls.
                    (Components.TroopCabin, [new("madbeep_hog_cabin.mesh")],
                    [
                        .. rows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-9, floor, z)) { Clip = Poses.Sit, Name = cabinNames[2 * i], Side = -1, Yaw = MathF.PI / 2 },
                            new SeatDefinition(new Vector3(9, floor, z)) { Clip = Poses.Sit, Name = cabinNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2 },
                        }),
                    ]),
                    (Components.GunDeck, [new("madbeep_hog_guns.mesh")],
                    [
                        // Facing back: the hips at z -6, 1.5 behind the feet's point.
                        .. new[] { -7f, 0, 7 }.Select((x, i) => new SeatDefinition(new Vector3(x, floor, -4.5f))
                        {
                            Clip = Poses.Sit, Name = benchNames[i], Side = x < 0 ? -1 : 1, Secured = false, Yaw = MathF.PI,
                        }),
                        Gunner("Right gunner", new Vector3(-4.5f, floor + 8.3f, -25.5f), floor, -MathF.PI / 2, s => s with { Yaw = -MathF.PI / 2, Side = -1 }),
                        Gunner("Left gunner", new Vector3(4.5f, floor + 8.3f, -25.5f), floor, MathF.PI / 2, s => s with { Yaw = MathF.PI / 2, Side = 1 }),
                    ])),
            },
        ];
    }

    /// <summary>
    /// A wheel under a Hog's belt at mount height <paramref name="y"/>, its hub <paramref name="sole"/> over the ground (the drawn
    /// wheel's radius and a link 6 cm thick), 0.4 m wide, not drawn itself (its belt draws it).
    /// </summary>
    static WheelDefinition HogRoadWheel(float x, float z, float y = HogRoadY, float sole = HogSole) =>
        new(new Vector3(x, y, z), sole) { Travel = 3, Width = 4, Driven = true };

    /// <summary>
    /// A Hog's belt, drawn from the first of the wheels it rides (<paramref name="rides"/>, the vehicle's wheels' indices, front to
    /// back): round a sprocket ahead at (<paramref name="sprocket"/>: z, y in the vehicle's space) and an idler behind at z <paramref name="idler"/>, y
    /// -5.2, both fixed to the body, and under a wheel of <paramref name="radius"/> drawn with <paramref name="road"/>
    /// <paramref name="spread"/> ahead of and behind each wheel it rides (0: one on it), whose mounts are at <paramref name="mountY"/>.
    /// </summary>
    static TrackDefinition HogBelt(int[] rides, float[] zs, Vector2 sprocket, float idler, float spread, int links, string road, float radius,
        float mountY)
    {
        Vector2 Fixed(float z, float y) => new(z - zs[0], y - mountY);
        float[] offsets = spread > 0 ? [spread, -spread] : [0];
        return new TrackDefinition("madbeep_hog_link.mesh")
        {
            Links = links,
            Wheels =
            [
                new TrackWheel(Fixed(sprocket.X, sprocket.Y), 3) { Mesh = "madbeep_hog_sprocket.mesh" },
                .. rides.SelectMany(k => offsets.Select(o => new TrackWheel(new Vector2(o, 0), radius) { Mesh = road, Rides = k })),
                new TrackWheel(Fixed(idler, -5.2f), 2.8f) { Mesh = "madbeep_hog_idler.mesh" },
            ],
        };
    }

    /// <summary>
    /// The stock running gear: the front wheels resting at (+-10.5, -4.5, 23), steering, not driven and holding less than the tracks;
    /// under each track two bogies at z -11 and -20 (a wheel on the ground each, two bogie wheels 0.44 m apart drawn on it), its
    /// sprocket ahead at z -3.5.
    /// </summary>
    static WheelDefinition[] HogHalfTrack()
    {
        float[] bogies = [-11, -20];
        var front = new WheelDefinition(new Vector3(HogTrackX, HogFrontY, 23), 4.5f)
        {
            Travel = 3, Width = 3, Steers = true, Grip = 0.75f, Mesh = "madbeep_hog_wheel.mesh",
        };
        TrackDefinition Belt(int first) =>
            HogBelt([first, first + 2], bogies, new Vector2(-3.5f, -5.2f), -28, 2.2f, 46, "madbeep_hog_bogiewheel.mesh", 2, HogBogieY);
        WheelDefinition Bogie(float x, float z) => HogRoadWheel(x, z, HogBogieY, HogBogieSole);
        return
        [
            front,
            front with { Mount = front.Mount with { X = -HogTrackX }, Mirrored = true },
            Bogie(HogTrackX, bogies[0]) with { Track = Belt(2) },
            Bogie(-HogTrackX, bogies[0]) with { Track = Belt(3) },
            Bogie(HogTrackX, bogies[1]),
            Bogie(-HogTrackX, bogies[1]),
        ];
    }

    /// <summary>
    /// The full track: five road wheels a side from z 17 to -23 (about the centre of mass), each on the ground, under one belt from a
    /// sprocket at z 26.5 to the idler. The first and the last stand no further apart than about twice the gauge: a much longer
    /// sole turns badly.
    /// </summary>
    internal static WheelDefinition[] HogFullTrack()
    {
        float[] zs = [17, 7, -3, -13, -23];
        TrackDefinition Belt(int first) => HogBelt([.. zs.Select((_, i) => first + 2 * i)], zs, new Vector2(26.5f, -4.6f), -28.6f, 0, 90,
            "madbeep_hog_roadwheel.mesh", 2.4f, HogRoadY);
        return
        [
            .. zs.SelectMany((z, i) => new[]
            {
                HogRoadWheel(HogTrackX, z) with { Track = i == 0 ? Belt(0) : null },
                HogRoadWheel(-HogTrackX, z) with { Track = i == 0 ? Belt(1) : null },
            }),
        ];
    }

    /// <summary>
    /// The Hog's templates, each on the standard gearbox: a V8 diesel for the upgraded fit, the V10 diesel fully tuned under heavy plating for the top one; the troop
    /// cabin under armor plates on the V10 diesel with a twin turbo; the assault fit: the gun deck with two multi-barrel harpoons under heavy
    /// plating, the V10 diesel with a twin turbo and two generators for their electricity; and the full track on the top fit.
    /// </summary>
    static VehicleTemplate[] HogTemplates(VehicleDefinition hog) =>
    [
        Template(hog, Upgraded, HogUpgraded(hog)),
        Template(hog, Max, HogMax(hog)),
        Template(hog, "transport",
        [
            .. HogUpgraded(hog), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumIntercooler, EngineUpgrades.MediumInjection),
            .. Tanks(hog, true), ("bed", Components.TroopCabin), ("armour", Components.ArmourPlates),
        ]),
        Template(hog, "attack",
        [
            .. HogMax(hog), .. Engine("engine", Components.V10Diesel, EngineUpgrades.MediumTwinTurbo, EngineUpgrades.MediumGenerator, EngineUpgrades.MediumGenerator),
            ("bed", Components.GunDeck), .. Armed("bed", Components.MultiHarpoonTurret, Components.MultiHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
        Template(hog, "tracked", [.. HogMax(hog), ("gear", Components.FullTrack)]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> HogUpgraded(VehicleDefinition hog) =>
    [
        .. Engine("engine", Components.V8Diesel, LightTune(EngineTier.Medium)), .. Tanks(hog, false), ("suspension", Components.OffRoadSprings),
        ("armour", Components.ScrapPlates), ("gearbox", Components.MediumGearbox),
    ];

    static IEnumerable<(string, ComponentDefinition?)> HogMax(VehicleDefinition hog) =>
    [
        .. Engine("engine", Components.V10Diesel, FullTune(EngineTier.Medium)), .. Tanks(hog, true), ("suspension", Components.LongSprings),
        ("armour", Components.HeavyPlating), ("gearbox", Components.MediumGearbox),
    ];
}
