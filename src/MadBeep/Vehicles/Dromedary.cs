using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Dromedary, a land barge made out of a Dugong: the same hull (its physics box 140 by 32 by 400), decks, wheelhouse, engine room and
    /// tanks, on ten 4 m wheels and driven stern first. So the raised deck with the wheelhouse is its front, the bridge turned to look ahead (a
    /// driver, a navigator and a lookout), and the ramp is at the back. The wheels, all driven, the front two pairs steering, stand in arches cut
    /// into the hull's sides, on frames welded across under it, with plate guards over them; a ram beam carries the headlamps before two
    /// radiators. The screw, the rudder, the thrusters and the anchors are gone, the mast is cut short and stands on the wheelhouse's roof, and
    /// the navigation lights still shine, port on the left, for fun (owner's decision). Fourteen turret nodes at the rim, no pockets for them
    /// (owner's decision). art/build_dromedary.py makes the meshes. Its two stock V16 diesels (<see cref="DromedarySlots"/>: 1,800 kW) move its
    /// 150 t with full tanks and its design load at its low-range gearbox's 25 km/h. It runs over whoever it closes on: nobody stops it.
    /// </summary>
    static VehicleDefinition Dromedary(string id, string name) => new(id)
    {
        Name = name,
        Size = new Vector3(140, 32, 400),
        // The Dugong's hull without the ballast that sets it down to its draft, and the frames: about 12 kW a tonne with the stock engines, what
        // it takes to get up the slopes on the way of so long a vehicle at more than a crawl.
        Mass = 93000,
        FuelCapacity = Litres(DromedaryTanks),
        BuiltInTanks = DromedaryTanks,
        FuelShared = true,
        // A crew and a few vehicles; a full deck sits it lower.
        DesignLoad = 8000,
        Health = 7000,
        CentreOfMass = new Vector3(0, -8, 0),
        // Slow to stop, yet enough to hold it on the slopes it climbs (the brakes hold against gravity only up to their force).
        Braking = 40,
        Impacts = Impacts,
        Power = VehiclePower.Engine(0),
        // A blunt box's air drag (about 95 m²: 15.6 m wide over the wheel guards, 11 m tall with the wheelhouse).
        Drag = 5.6f,
        Resistance = 5.6f,
        // As far as the arches let the wheels turn (art/build_dromedary.py's WELL_X, FRAME_X): so long a vehicle needs it to get about.
        MaxSteer = 0.5f,
        Parts = [new VehiclePart("madbeep_dromedary_body.mesh")],
        Wheels = DromedaryWheels(),
        // The drive shaft under the flat bottom (art/build_dromedary.py's SHAFT_Y), as thick for its wheels as the cars' for theirs.
        Drivetrain = Drivetrain with { Height = -19, Radius = 2 },
        Boxes =
        [
            // The wheelhouse, the ram beam.
            new BodyBox(new Vector3(0, 46, 172), new Vector3(60, 40, 44)),
            new BodyBox(new Vector3(0, -4.6f, 204.5f), new Vector3(116, 8, 5.8f)),
            // The wheel guards, which stand out of the hull's sides: the shelf along either side, its ends down before the first and behind the
            // last wheel, where they keep rocks and walls off it.
            .. new[] { 1, -1 }.SelectMany(side => new[]
            {
                new BodyBox(new Vector3(side * 73.5f, 13.4f, 0), new Vector3(9, 2.4f, 338)),
                new BodyBox(new Vector3(side * 73.5f, 3.1f, 167.2f), new Vector3(9, 18.2f, 2.4f)),
                new BodyBox(new Vector3(side * 73.5f, 3.1f, -167.2f), new Vector3(9, 18.2f, 2.4f)),
            }),
        ],
        // The Dugong's plate with 3.5 m welded on for the higher deck, stowed under it: sliding out of the back and tilting to the ground, the
        // vehicle kneeling half a metre (within the stock suspension's travel), at about 16 degrees on flat ground; at most 26 over a dip. The
        // Dugong's gate closes the back while it is stowed.
        Ramp = new RampDefinition(new Vector3(0, 15.2f, -200), 90, 175)
        {
            Slides = true, Lowered = 0.45f, Kneel = 5, Seconds = 12, Mesh = "madbeep_dromedary_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "madbeep_dugong_gate.mesh" },
        },
        // The Dugong's decks turned round: the long deck from the ramp to the raised one's edge, the raised deck at the front, a slope up to it
        // along either side.
        Deck = new DeckDefinition(new Vector2(-66, -200), new Vector2(66, 130), 16)
        {
            Levels =
            [
                new DeckLevel(new Vector2(-66, 130), new Vector2(66, 196), 26, 26),
                new DeckLevel(new Vector2(36, 70), new Vector2(66, 130), 16, 26),
                new DeckLevel(new Vector2(-66, 70), new Vector2(-36, 130), 16, 26),
            ],
        },
        Mounts = DromedaryMounts(),
        // The Dugong's horn.
        Horn = new HornDefinition { Pitch = 85, Interval = 1, Harmonics = 18, VolumeDb = 7, Reach = 5000 },
        // The stacks up the wheelhouse's back corners, up and back (art/build_dromedary.py).
        Exhausts = Pair(26, 84, 148.8f, new Vector3(0, 1, -0.3f), 4),
        // The engine room under the raised deck.
        WreckFire = new Vector3(0, 27, 170),
        WreckFireSize = 45,
        // The headlamps on the ram beam, two floodlights under the mast's yard lighting the way ahead and the deck, and a lamp on each of the
        // back opening's posts lighting the ramp.
        Lights =
        [
            .. HeadLights(50, 3.6f, 208.4f),
            new VehicleLight(new Vector3(0, 85.6f, 163.5f), new Vector3(0, -0.8f, 1)) { Radius = 500, Draw = LampDraw },
            new VehicleLight(new Vector3(0, 85.6f, 156.5f), new Vector3(0, -0.8f, -1)) { Radius = 500, Draw = LampDraw },
            new VehicleLight(new Vector3(46.5f, 31, -200.1f), new Vector3(-0.3f, -0.5f, -1)) { Draw = LampDraw },
            new VehicleLight(new Vector3(-46.5f, 31, -200.1f), new Vector3(0.3f, -0.5f, -1)) { Draw = LampDraw },
        ],
        // A sidelight on a bracket at each fore corner of the bridge, the masthead light on the yard, the stern light on the back left corner of
        // the rim (art/build_dromedary.py).
        NavigationLights = ShipLights(new Vector3(32, 54, 192), new Vector3(0, 92, 160), new Vector3(64.4f, 31, -195.4f)),
        // The Dugong's bridge, its floor at y 46: the driver at the wheel, a little behind the navigator at the chart table to the right (-x) and
        // the lookout to the left; they get out onto the raised deck behind the wheelhouse. Only the driver is needed.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 46, 184)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Exit = new Vector3(0, 26, 140) },
            new SeatDefinition(new Vector3(-14, 46, 178)) { Clip = Poses.Sit, Name = "Navigator", Exit = new Vector3(-14, 26, 140) },
            new SeatDefinition(new Vector3(14, 46, 178)) { Clip = Poses.Sit, Name = "Lookout", Exit = new Vector3(14, 26, 140) },
        ],
        Slots = DromedarySlots(),
    };

    /// <summary>
    /// The Dugong's four built-in tanks, low in the hull: the pair beside the engine room, at the front now, and the bigger pair behind it
    /// (10,000 and 12,500 l each).
    /// </summary>
    static BuiltInTank[] DromedaryTanks => BuiltIn(45000,
        (TankStation.Aft, new BuiltInTank("Front left", 0, new Vector3(45, -8, 100))),
        (TankStation.Aft, new BuiltInTank("Front right", 0, new Vector3(-45, -8, 100))),
        (TankStation.Midship, new BuiltInTank("Rear left", 0, new Vector3(45, -8, 20))),
        (TankStation.Midship, new BuiltInTank("Rear right", 0, new Vector3(-45, -8, 20))));

    /// <summary>
    /// The Dromedary's slots: the Dugong's two engine places in the engine room under the raised deck, left (needed) and right, a V16 diesel in
    /// each of a new one (one alone moves it, at a crawl uphill); its gearbox, its suspension and its ten wheels, all needed; and armour up to
    /// plates.
    /// </summary>
    static SlotDefinition[] DromedarySlots() =>
    [
        Components.EngineBay("engine", "Left engine", EngineTier.Heavy) with
        {
            Required = true, Stock = Components.V16Diesel,
            Mount = new Vector3(20, 10, 168), Point = OnTop("dromedary", 20, 168), Box = Beside("dromedary", 1, 168), Draws = false,
            Fit = (d, _) => Voiced(d, 7, 3500),
        },
        Components.EngineBay("engine2", "Right engine", EngineTier.Heavy) with
        {
            Stock = Components.V16Diesel,
            Mount = new Vector3(-20, 10, 168), Point = OnTop("dromedary", -20, 168), Box = Beside("dromedary", -1, 168), Draws = false,
        },
        Components.GearboxBay(EngineTier.Heavy, Components.HeavyLowGearbox) with { Point = OnTop("dromedary", 0, 124), Box = Beside("dromedary", -1, 100) },
        Sprung(new SlotDefinition("suspension") { Mount = new Vector3(0, -19, 0), Point = OnTop("dromedary", -53, 0), Box = Beside("dromedary", -1, 0), Draws = false },
            [new(Components.StockSprings, 4000), new(Components.OffRoadSprings, 5000), new(Components.LongSprings, 6500)]),
        new SlotDefinition("tyres")
        {
            Name = "Wheels", Kind = Components.Tyres, Width = 12, Height = 12, Required = true, Stock = Components.LargeAllTerrainTyres,
            Mount = new Vector3(67, -18, -70), Point = OnTop("dromedary", 73, -70), Box = Beside("dromedary", 1, -70), Draws = false, Empty = SlotDefinition.NoWheels,
            Fit = (d, tyres) => Shod(d, tyres),
        },
        Armoured("dromedary", OnTop("dromedary", -74, -105), Beside("dromedary", -1, -105), 4000, 10000),
    ];

    /// <summary>
    /// The Dromedary's turret nodes, close to the rim (art/build_dromedary.py's MOUNTS: a gun's barrel reaches over it, its foot clears it):
    /// down each side four on the long deck and one beside the wheelhouse facing out, one at each front corner facing out ahead and one at either
    /// side of the ramp facing back.
    /// </summary>
    static VehicleMount[] DromedaryMounts()
    {
        static VehicleMount[] Down(int side) =>
        [
            .. new float[] { 45, -15, -72, -127 }.Select(z => new VehicleMount(new Vector3(side * 62, 16, z), side * MathF.PI / 2)),
            new VehicleMount(new Vector3(side * 62, 26, 163), side * MathF.PI / 2),
            new VehicleMount(new Vector3(side * 58.2f, 26, 189.2f), side * MathF.PI / 4),
            new VehicleMount(new Vector3(side * 55, 16, -193), MathF.PI),
        ];
        return [.. Down(1), .. Down(-1)];
    }

    /// <summary>
    /// The Dromedary's ten wheels, five pairs 7 m apart in the hull's arches, the right ones mirrored. On the stock suspension they rest with
    /// their hubs at y -18.4, the hull 2.2 m over the ground, and rise and droop half a metre, which keeps the long hull on its wheels over uneven
    /// ground; the arches have room for every kind of tyre at the top of its travel (art/build_dromedary.py's ARCH).
    /// </summary>
    static WheelDefinition[] DromedaryWheels()
    {
        const float x = 67, y = -13, radius = 20;
        var wheels = new List<WheelDefinition>();
        foreach (float z in new[] { 140f, 70f, 0f, -70f, -140f })
        {
            var wheel = new WheelDefinition(new Vector3(x, y, z), radius)
            {
                Travel = 18, Rest = 0.5f, Width = 14, Steers = z > 30, Driven = true, Mesh = StockTyre, MeshSize = Vector2.One,
            };
            wheels.Add(wheel);
            wheels.Add(wheel with { Mount = new Vector3(-x, y, z), Mirrored = true });
        }

        return [.. wheels];
    }

    /// <summary>
    /// The Dromedary's templates, both on the standard gearbox: its V16 diesels lightly tuned for the upgraded fit, two V20 diesels fully tuned
    /// for the top one.
    /// </summary>
    static VehicleTemplate[] DromedaryTemplates(VehicleDefinition dromedary) =>
    [
        Template(dromedary, Upgraded,
        [
            .. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Engine("engine2", Components.V16Diesel, LightTune(EngineTier.Heavy)),
            ("suspension", Components.OffRoadSprings), ("tyres", Components.LargeAllTerrainTyres), ("armour", Components.ScrapPlates), ("gearbox", Components.HeavyGearbox),
        ]),
        Template(dromedary, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Engine("engine2", Components.V20Diesel, FullTune(EngineTier.Heavy)),
            ("suspension", Components.LongSprings), ("tyres", Components.LargeOffRoadTyres), ("armour", Components.ArmourPlates), ("gearbox", Components.HeavyGearbox),
        ]),
    ];
}
