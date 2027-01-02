using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Dugong
{
    public static VehicleEntry Entry => new(DugongId, "Dugong", Top, Chassis, Templates);

    // A wide gap: "Thrusters" makes the widest boxes, up to 241 in Russian.
    static readonly TopView Top = new(151, 421, 440, 50);

    /// <summary>
    /// The Dugong, the Cetus' smaller sister: a riveted steel barge after the game's barge wrecks, 14 by 40 m (its physics box 140 by 32 by
    /// 400), floating 1.6 m deep, a raised rim round a flat well deck for people and vehicles, a 1 m higher aft deck reached by a slope either
    /// side carrying a plain two-storey wheelhouse (a captain who steers, a navigator and a lookout), a short mast amidships with the masthead
    /// light and two floodlights, ten turret mounts on the decks. A 9 by 14 m ramp across the square bow is stowed under the deck behind a gate:
    /// it slides out and tilts down to the shore the barge has run onto, or to 1 m under the water at anchor (art/vehicles/dugong/build.py makes the
    /// meshes). Four tanks built into the bottom of the hull, port and starboard amidships and aft, between the ramp's stowage and the
    /// engine room: 45,000 l, some 3,000 km on its stock engine at full power; no tank or armour slots. Its hull displaces
    /// 701.1 t at its draft, with its stock V16 diesel (<see cref="Slots"/>: 900 kW), its screw, its side thrusters, its fuel and its
    /// design load.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(140, 32, 400),
        // The displacement at the draft without the stock engine, screw and thrusters (3,900 kg), the fuel (36,000) and the design load.
        Mass = 653200,
        // A crew and a few vehicles; a full deck sits it deeper.
        DesignLoad = 8000,
        Health = 7000,
        CentreOfMass = new Vector3(0, -8, 0),
        Power = VehiclePower.Engine(0),
        FuelCapacity = Litres(HullTanks),
        BuiltInTanks = HullTanks,
        FuelShared = true,
        // A blunt box pushed through the water: its stock V16 diesel makes about 18 km/h, both bays filled about 22, under its hull
        // speed.
        Hull = new WaterHull
        {
            Draft = 16, SideDrag = 30, TurnRate = 0.15f, Beaches = true, Class = HullClass.Carrier, ScrewDiameter = 20,
            // The rim is its reserve of buoyancy, 1 m over the well deck and the aft deck.
            Form = new HullForm { Deadrise = 0, Entrance = 0, BowRise = 0.3f, Transom = 1, Sheer = [new(-200, 36), new(-130, 36), new(-70, 26), new(200, 26)] },
            // An anchor either side of the bow in its hawse pipe, its flukes against the side (art/vehicles/dugong/build.py).
            Anchors = ShipAnchors(true, 1, 450,
                new AnchorPlace(new Vector3(69, 8.45f, 184))
                {
                    Stowed = new Vector3(62.35f, 17.94f, 184), StowedRotation = new Quaternion(-0.2126f, 0.6744f, 0.2126f, 0.6744f),
                },
                new AnchorPlace(new Vector3(-69, 8.45f, 184))
                {
                    Stowed = new Vector3(-62.35f, 17.94f, 184), StowedRotation = new Quaternion(-0.2126f, -0.6744f, -0.2126f, 0.6744f),
                }) with { SinkSpeed = 14, HaulSpeed = 15 },
        },
        // Engine off it drifts on for a long way.
        Braking = 0.5f,
        // The rudder behind the screw turns on its stock (art/vehicles/dugong/build.py's RUDDER), its gear a barge's, slow.
        Parts = [new VehiclePart("madbeep_dugong_body.mesh"), Rudder("madbeep_dugong_rudder.mesh", new Vector3(0, -10, -196.9f), 6)],
        // The wheelhouse on the aft deck and the mast's foot amidships.
        Boxes = [new BodyBox(new Vector3(0, 46, -172), new Vector3(60, 40, 44)), new BodyBox(new Vector3(0, 30, 0), new Vector3(24, 28, 10))],
        // A 14 m plate stowed under the deck (its hinge 0.8 under it), sliding out of the bow and tilting down: about 13 degrees to a bed
        // level with its bottom. The gate closes the bow while it is stowed, about as high as the rim.
        Ramp = new RampDefinition(new Vector3(0, 15.2f, 200), 90, 140)
        {
            Side = RampSide.Front, Slides = true, Lowered = 0.45f, Seconds = 10, Mesh = "madbeep_dugong_ramp.mesh",
            Gate = new RampGate(11.8f) { Sink = 16, Mesh = "madbeep_dugong_gate.mesh" },
        },
        // The well deck from the bow to the aft deck's front; the aft deck over the stern; a slope up to it along either side, between the
        // rim and a rail (art/vehicles/dugong/build.py).
        Deck = new DeckDefinition(new Vector2(-66, -130), new Vector2(66, 200), 16)
        {
            Levels =
            [
                new DeckLevel(new Vector2(-66, -196), new Vector2(66, -130), 26, 26),
                new DeckLevel(new Vector2(36, -130), new Vector2(66, -70), 26, 16),
                new DeckLevel(new Vector2(-66, -130), new Vector2(-36, -70), 26, 16),
            ],
        },
        Mounts = Mounts(),
        // A big ship's horn: one very low note, heard far.
        Horn = new HornDefinition { Pitch = 85, Interval = 1, Harmonics = 18, VolumeDb = 7, Reach = 5000 },
        // The stacks up the wheelhouse's back corners, up and back (art/vehicles/dugong/build.py): a ship's thick smoke.
        Exhausts = Pair(26, 84, -195.2f, new Vector3(0, 1, -0.3f), 4),
        // The engine room under the aft deck.
        WreckFire = new Vector3(0, 27, -170),
        WreckFireSize = 45,
        // Two floodlights under the mast's yard lighting the deck fore and aft, and a lamp on each of the bow's corners lighting the ramp.
        Lights =
        [
            new VehicleLight(new Vector3(0, 112, 3.5f), new Vector3(0, -0.8f, 1)) { Radius = 500, Draw = LampDraw },
            new VehicleLight(new Vector3(0, 112, -3.5f), new Vector3(0, -0.8f, -1)) { Radius = 500, Draw = LampDraw },
            new VehicleLight(new Vector3(52, 31, 199.5f), new Vector3(-0.3f, -0.5f, 1)) { Draw = LampDraw },
            new VehicleLight(new Vector3(-52, 31, 199.5f), new Vector3(0.3f, -0.5f, 1)) { Draw = LampDraw },
        ],
        // A sidelight on a bracket at each fore corner of the bridge, the masthead light on the mast's yard, the stern light on the rim
        // (art/vehicles/dugong/build.py).
        NavigationLights = ShipLights(new Vector3(32, 54, -152), new Vector3(0, 118, 0), new Vector3(0, 38.5f, -199.4f)),
        // The bridge, its floor at y 46: the captain at the wheel, a little behind him the navigator at the chart table to starboard (-x) and
        // the lookout to port; they get out onto the aft deck before the wheelhouse. Only the captain is needed to steer.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 46, -160)) { Clip = Poses.Drive, Name = "Captain", Driver = true, Exit = new Vector3(0, 26, -140) },
            new SeatDefinition(new Vector3(-14, 46, -166)) { Clip = Poses.Sit, Name = "Navigator", Exit = new Vector3(-14, 26, -140) },
            new SeatDefinition(new Vector3(14, 46, -166)) { Clip = Poses.Sit, Name = "Lookout", Exit = new Vector3(14, 26, -140) },
        ],
        Slots = Slots(),
    };

    /// <summary>
    /// The Dugong's four built-in tanks, low in the hull at the bilges, a pair amidships behind the ramp's stowage and a pair aft beside
    /// the engine room (12,500 and 10,000 l each).
    /// </summary>
    static BuiltInTank[] HullTanks => BuiltIn(45000,
        (TankStation.Midship, new BuiltInTank("Midship port", 0, new Vector3(45, -8, -20))),
        (TankStation.Midship, new BuiltInTank("Midship stbd", 0, new Vector3(-45, -8, -20))),
        (TankStation.Aft, new BuiltInTank("Aft port", 0, new Vector3(45, -8, -100))),
        (TankStation.Aft, new BuiltInTank("Aft stbd", 0, new Vector3(-45, -8, -100))));

    /// <summary>
    /// The Dugong's slots: two engines' places in the engine room under the aft deck, starboard (-x) and port (the heavy bay; it needs the
    /// starboard one, and a new one has one V16 diesel there, the port one left for an upgrade), its screw and its side thrusters (a new
    /// one has them).
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Stbd engine", EngineTier.Heavy) with
        {
            Required = true, Stock = Components.V16Diesel,
            Mount = new Vector3(-20, 10, -168), Point = Top.At(-20, -168), Box = Top.Beside(-1, -130.1f), Draws = false,
            Fit = (d, _) => Voiced(d, 7, 3500),
        },
        Components.EngineBay("engine2", "Port engine", EngineTier.Heavy) with
        {
            Mount = new Vector3(20, 10, -168), Point = Top.At(20, -168), Box = Top.Beside(1, -130.1f), Draws = false,
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
            // The screw's hub on the shaft's end (art/vehicles/dugong/build.py's SCREW), the item drawn there turning.
            Mount = new Vector3(0, -11.5f, -191), Point = Top.At(0, -191), Box = Top.Beside(1, -187.5f), Adapt = Screwed(5),
        },
        Thrustered(Components.ThrusterSize.Large, new Vector3(0, -4, 170), Top.At(0, 170), Top.Beside(-1, 170.3f), true),
    ];

    /// <summary>
    /// The Dugong's turret nodes: one at each of the bow's corners beside the ramp facing ahead, three down each side of the well deck facing
    /// out, one at each of the aft deck's back corners facing out astern.
    /// </summary>
    static VehicleMount[] Mounts() =>
    [
        new VehicleMount(new Vector3(58, 16, 175), 0),
        new VehicleMount(new Vector3(-58, 16, 175), 0),
        .. new float[] { 100, 20, -60 }.SelectMany(z => new[]
        {
            new VehicleMount(new Vector3(60, 16, z), MathF.PI / 2),
            new VehicleMount(new Vector3(-60, 16, z), -MathF.PI / 2),
        }),
        new VehicleMount(new Vector3(50, 26, -185), 3 * MathF.PI / 4),
        new VehicleMount(new Vector3(-50, 26, -185), -3 * MathF.PI / 4),
    ];

    /// <summary>
    /// The Dugong's templates: both bays filled with V16 diesels lightly tuned for the upgraded fit, two V20 diesels fully tuned on the
    /// fast propeller with high-performance side thrusters for the top one.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition dugong) =>
    [
        Template(dugong, Upgraded,
        [
            .. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Engine("engine2", Components.V16Diesel, LightTune(EngineTier.Heavy)),
        ]),
        Template(dugong, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Engine("engine2", Components.V20Diesel, FullTune(EngineTier.Heavy)),
            ("screw", Components.LargeFastScrew), ("thrusters", Components.LargeHighPerformanceThrusters),
        ]),
    ];
}
