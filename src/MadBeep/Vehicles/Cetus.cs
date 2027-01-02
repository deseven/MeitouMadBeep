using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Cetus
{
    public static VehicleEntry Entry => new(CetusId, "Cetus", Top, Chassis, Templates);

    // A wide gap: "Thrusters" makes the widest boxes, up to 241 in Russian. The picture leaves some height under it for the boxes of the crowded stern.
    static readonly TopView Top = new(297, 949, 430, 50);

    /// <summary>
    /// The Cetus, a 90 m riveted steel barge after the game's barge wrecks, whole and working: 28 by 90.6 m (its physics box 280 by 55 by
    /// 906), floating 3.2 m deep. A raised rim round a flat well deck amidships for people and vehicles, a raised fore deck rising a little
    /// toward the bow and an aft deck, each reached by a slope either side; a mast structure amidships with two poles, a yard and shrouds
    /// (the masthead light and two floodlights); the bridge house on the aft deck with its two stacks (a captain who steers and four more at
    /// their posts); fifteen turret mounts round the rim. A 15 by 16 m ramp either side amidships is stowed under the deck behind a gate that sinks into
    /// the hull's side: it slides out, telescoping, and tilts down to the shore or the water, each side on its own (art/vehicles/cetus/build.py makes
    /// the meshes). Six tanks built into the bottom of the hull, port and starboard forward, amidships (under the ramps' stowage) and aft
    /// (ahead of the engine room): 117,000 l, some 2,600 km on its stock engines at full power; no tank or armour slots; four engine
    /// places and two screws. Its hull displaces 6,246.9 t at its draft, with its two stock V20 diesels (<see cref="Slots"/>: 2300 kW),
    /// its two screws, its side thrusters, its fuel and its design load.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(280, 55, 906),
        // The displacement at the draft without the stock engines, screws and thrusters (7,400 kg), the fuel (93,600) and the design load.
        Mass = 6045900,
        // A crew and a deck of vehicles and buildings.
        DesignLoad = 100000,
        Health = 25000,
        CentreOfMass = new Vector3(0, -8, 0),
        Power = VehiclePower.Engine(0),
        FuelCapacity = Litres(HullTanks),
        BuiltInTanks = HullTanks,
        FuelShared = true,
        // A long box pushed slowly through the water: two V20 diesels on two screws make about 15 km/h, four about 19.
        Hull = new WaterHull
        {
            Draft = 32, SideDrag = 35, TurnRate = 0.06f, TurnLengths = 1.5f, Beaches = false, Class = HullClass.Carrier, ScrewDiameter = Screw,
            Screw = Screw1,
            // The rim is its reserve of buoyancy, 1.2 m over the well deck and the aft deck, the fore deck rising toward the bow.
            Form = new HullForm
            {
                Deadrise = 0, Entrance = 0, BowRise = 0, Transom = 1,
                Sheer = [new(-453, 40), new(-262, 40), new(-187, 27.5f), new(125, 27.5f), new(200, 40), new(430, 52), new(453, 52)],
            },
            // An anchor either side of the bow's face in its hawse pipe (art/vehicles/cetus/build.py).
            Anchors = ShipAnchors(true, 1.4f, 800,
                new AnchorPlace(new Vector3(62, 28.87f, 453))
                {
                    Stowed = new Vector3(62, 42.12f, 443.72f), StowedRotation = new Quaternion(-0.3007f, 0, 0, 0.9537f),
                },
                new AnchorPlace(new Vector3(-62, 28.87f, 453))
                {
                    Stowed = new Vector3(-62, 42.12f, 443.72f), StowedRotation = new Quaternion(-0.3007f, 0, 0, 0.9537f),
                }) with { SinkSpeed = 15, HaulSpeed = 12, LetGoSpread = 4 },
        },
        Braking = 0.3f,
        // The body in four meshes, each culled on its own; a rudder behind each screw turning on its stock (art/vehicles/cetus/build.py's RUDDER_*),
        // both one mesh, their gear a big ship's, slow.
        Parts =
        [
            new VehiclePart("madbeep_cetus_hull.mesh"), new VehiclePart("madbeep_cetus_deck.mesh"),
            new VehiclePart("madbeep_cetus_house.mesh"), new VehiclePart("madbeep_cetus_mast.mesh"),
            Rudder("madbeep_cetus_rudder.mesh", new Vector3(50, -6, -444.5f), 3), Rudder("madbeep_cetus_rudder.mesh", new Vector3(-50, -6, -444.5f), 3),
        ],
        // The mast structure's pedestal amidships, the bridge house with its stacks on the aft deck, the windlass at the bow. The decks are
        // rectangles and the hull's corners round (art/vehicles/cetus/build.py's BOW_R and STERN_R): the rest fills what lies outside the rim there.
        Boxes =
        [
            new BodyBox(new Vector3(0, 44, 0), new Vector3(50, 33, 12)),
            new BodyBox(new Vector3(0, 67, -320), new Vector3(100, 54, 70)),
            new BodyBox(new Vector3(0, 56.5f, 437), new Vector3(40, 9, 10)),
            .. new[] { 1, -1 }.SelectMany(side => new[]
            {
                new BodyBox(new Vector3(side * 132, 58, 439.5f), new Vector3(8, 12, 19)),
                new BodyBox(new Vector3(side * 122.75f, 58, 445.5f), new Vector3(10.5f, 12, 7)),
                new BodyBox(new Vector3(side * 133.25f, 46, -443), new Vector3(5.5f, 12, 12)),
                new BodyBox(new Vector3(side * 127.75f, 46, -446.85f), new Vector3(5.5f, 12, 4.3f)),
            }),
        ],
        // A 16 m plate each side stowed under the deck (its hinge 1 m under it): it slides out and tilts down about 20 degrees, its inner
        // section telescoping out of the outer one. The gate closes the side's opening while it is stowed, as high as the rim.
        Ramps = [Ramp(RampSide.Port, "Port ramp"), Ramp(RampSide.Starboard, "Starboard ramp")],
        // The well deck between the decks; the fore deck rising 1.2 m toward the bow, level at the bow itself; the aft deck; a slope up to each
        // either side, between the rim and a rail (art/vehicles/cetus/build.py).
        Deck = new DeckDefinition(new Vector2(-136, -262), new Vector2(136, 200), 27.5f)
        {
            Levels =
            [
                new DeckLevel(new Vector2(-136, 200), new Vector2(136, 430), 40, 52),
                new DeckLevel(new Vector2(-136, 430), new Vector2(136, 449), 52, 52),
                new DeckLevel(new Vector2(-136, -449), new Vector2(136, -262), 40, 40),
                new DeckLevel(new Vector2(76, 125), new Vector2(136, 200), 27.5f, 40),
                new DeckLevel(new Vector2(-136, 125), new Vector2(-76, 200), 27.5f, 40),
                new DeckLevel(new Vector2(76, -262), new Vector2(136, -187), 40, 27.5f),
                new DeckLevel(new Vector2(-136, -262), new Vector2(-76, -187), 40, 27.5f),
            ],
        },
        Mounts = Mounts(),
        // A ship's horn as big as they come: one very low note, heard far.
        Horn = new HornDefinition { Pitch = 70, Interval = 1, Harmonics = 20, VolumeDb = 8, Reach = 6000 },
        // The stacks behind the bridge house (art/vehicles/cetus/build.py): a ship's thick smoke.
        Exhausts = Pair(30, 115, -350, new Vector3(0, 1, -0.2f), 6),
        // The engine room under the aft deck.
        WreckFire = new Vector3(0, 41, -380),
        WreckFireSize = 60,
        // Two floodlights under the mast's yard lighting the deck fore and aft, the searchlight on the bridge's roof ahead, and a lamp on a
        // post beside each ramp lighting it.
        Lights =
        [
            new VehicleLight(new Vector3(0, 168, 3), new Vector3(0, -0.8f, 1)) { Radius = 700, Draw = LampDraw },
            new VehicleLight(new Vector3(0, 168, -3), new Vector3(0, -0.8f, -1)) { Radius = 700, Draw = LampDraw },
            new VehicleLight(new Vector3(0, 97, -290), new Vector3(0, -0.15f, 1))
            {
                Brightness = 1, Radius = 1200, Inner = 8 * MathF.PI / 180, Outer = 20 * MathF.PI / 180, Draw = 4,
            },
            new VehicleLight(new Vector3(128, 50, 82), new Vector3(1, -0.5f, -0.4f)) { Draw = LampDraw },
            new VehicleLight(new Vector3(-128, 50, 82), new Vector3(-1, -0.5f, -0.4f)) { Draw = LampDraw },
        ],
        // A sidelight on a shelf at each fore corner of the bridge house, the masthead light over the mast's yard, a second masthead light on
        // the after mast over the bridge house (a ship this long carries two), the stern light on the stern's face under the rim, where the
        // stern gun shoots over it (art/vehicles/cetus/build.py).
        NavigationLights =
        [
            .. ShipLights(new Vector3(51, 78, -290), new Vector3(0, 177, 1), new Vector3(0, 46.2f, -454.4f)),
            NavigationLight.Masthead(new Vector3(0, 225, -318 + 1.2f)),
        ],
        // The bridge, its floor at y 66: the captain at the wheel in the middle, the first mate at the telegraph and the navigator at the
        // chart table beside him, the lookout and the signalman at the house's windows to either side; they get out onto the aft deck
        // before the house. Only the captain is needed to steer.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 66, -298)) { Clip = Poses.Drive, Name = "Captain", Driver = true, Exit = new Vector3(0, 40, -275) },
            new SeatDefinition(new Vector3(-16, 66, -298)) { Clip = Poses.Sit, Name = "First mate", Exit = new Vector3(-16, 40, -275) },
            new SeatDefinition(new Vector3(16, 66, -298)) { Clip = Poses.Sit, Name = "Navigator", Exit = new Vector3(16, 40, -275) },
            new SeatDefinition(new Vector3(-32, 66, -298)) { Clip = Poses.Sit, Name = "Lookout", Exit = new Vector3(-32, 40, -275) },
            new SeatDefinition(new Vector3(32, 66, -298)) { Clip = Poses.Sit, Name = "Signalman", Exit = new Vector3(32, 40, -275) },
        ],
        Slots = Slots(),
    };

    /// <summary>
    /// The Cetus' six built-in tanks, low in the hull at the bilges, a pair each forward, amidships under the ramps' stowage and aft ahead of
    /// the engine room (14,500, 24,500 and 19,500 l each).
    /// </summary>
    static BuiltInTank[] HullTanks => BuiltIn(117000,
        (TankStation.Forward, new BuiltInTank("Forward port", 0, new Vector3(80, -20, 280))),
        (TankStation.Forward, new BuiltInTank("Forward stbd", 0, new Vector3(-80, -20, 280))),
        (TankStation.Midship, new BuiltInTank("Midship port", 0, new Vector3(80, -20, 0))),
        (TankStation.Midship, new BuiltInTank("Midship stbd", 0, new Vector3(-80, -20, 0))),
        (TankStation.Aft, new BuiltInTank("Aft port", 0, new Vector3(80, -20, -200))),
        (TankStation.Aft, new BuiltInTank("Aft stbd", 0, new Vector3(-80, -20, -200))));

    /// <summary>
    /// The Cetus' own screw diameter, and so the hull's turn rate a screw's own turn is a share of.
    /// </summary>
    const float Screw = 25, Turn = 0.06f;

    /// <summary>
    /// Where its two screws push: the "screw" and "screw2" slots' mounts.
    /// </summary>
    static readonly Vector3 Screw1 = new(50, -17, -432), Screw2 = new(-50, -17, -432);

    /// <summary>
    /// One of the Cetus' side ramps (<paramref name="side"/> port or starboard), hinged at the deck's edge amidships under the deck.
    /// </summary>
    static RampDefinition Ramp(RampSide side, string name) =>
        new(new Vector3(side == RampSide.Port ? 137 : -137, 26.5f, 0), 150, 160)
        {
            Side = side, Name = name, Slides = true, Lowered = 0.35f, Seconds = 20, Mesh = "madbeep_cetus_ramp_outer.mesh",
            Extension = new RampExtension("madbeep_cetus_ramp_inner.mesh", 88) { Drop = 1.8f },
            Gate = new RampGate(13) { Thickness = 1.8f, Sink = 14, Mesh = "madbeep_cetus_gate.mesh" },
        };

    /// <summary>
    /// The Cetus' slots: four engines' places in the engine room under the aft deck, a pair forward and a pair aft, port (+x) and
    /// starboard (the heavy bay; it needs the forward port one, and a new one has two V20 diesels in the forward pair, the aft pair left for
    /// an upgrade), its two screws, port and starboard (it needs the port one, and a new one has both) and its side thrusters (a new one
    /// has them).
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Fwd port engine", EngineTier.Heavy) with
        {
            Required = true, Stock = Components.V20Diesel,
            Mount = new Vector3(30, 0, -360), Point = Top.At(30, -360), Box = Top.Beside(1, -243), Draws = false,
            Fit = (d, _) => Voiced(d, 8, 5000),
        },
        Components.EngineBay("engine2", "Fwd stbd engine", EngineTier.Heavy) with
        {
            Stock = Components.V20Diesel,
            Mount = new Vector3(-30, 0, -360), Point = Top.At(-30, -360), Box = Top.Beside(-1, -243), Draws = false,
        },
        Components.EngineBay("engine3", "Aft port engine", EngineTier.Heavy) with
        {
            Mount = new Vector3(30, 0, -400), Point = Top.At(30, -400), Box = Top.Beside(1, -384), Draws = false,
        },
        Components.EngineBay("engine4", "Aft stbd engine", EngineTier.Heavy) with
        {
            Mount = new Vector3(-30, 0, -400), Point = Top.At(-30, -400), Box = Top.Beside(-1, -384), Draws = false,
        },
        new SlotDefinition("screw")
        {
            Name = "Port propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
            // The screws' hubs on their shafts' ends (art/vehicles/cetus/build.py's SCREW_*), the items drawn there turning.
            Mount = Screw1, Point = Top.At(50, -432), Box = Top.Beside(1, -519), Adapt = Screwed(11),
        },
        new SlotDefinition("screw2")
        {
            Name = "Stbd propeller", Kind = Components.Propeller, Width = 8, Height = 8, Stock = Components.LargeStockScrew,
            Mount = Screw2, Point = Top.At(-50, -432), Box = Top.Beside(-1, -519),
            Adapt = screw => screw with { Apply = null },
            // The hull's second screw, or its only one without the first (SecondScrew).
            AdaptBeside = (screw, installed) => Screwed(11, installed.ContainsKey("screw") ? 1 : 0)(screw),
            Fit = SecondScrew,
        },
        Thrustered(Components.ThrusterSize.Large, new Vector3(0, -12, 400), Top.At(0, 400), Top.Beside(-1, 399), true),
    ];

    /// <summary>
    /// The second screw beside the first (the "screw2" slot's <see cref="SlotDefinition.Fit"/>): the component made of it on the bare hull
    /// gives its diameter and pitch, and it pushes at its own place, the first's mirror (the framework shares the power between them); the
    /// turn the helmsman asks is the two screws' on average. Without the first it is the only one, at its own place.
    /// </summary>
    static VehicleDefinition SecondScrew(VehicleDefinition d, ComponentDefinition screw)
    {
        if (d.Hull is not { } hull || Components.All.FirstOrDefault(c => c.Id == screw.Id)?.Apply is not { } apply) return d;
        var alone = apply(d with { Hull = hull with { ScrewDiameter = Screw, TurnRate = Turn } }).Hull!;
        if (hull.ScrewPitch is null) return d with { Hull = alone with { Screw = Screw2 } };
        var second = new ScrewDefinition(Screw2, HullScrew.Diameter(d with { Hull = alone })) { Pitch = alone.ScrewPitch };
        return d with { Hull = hull with { MoreScrews = [.. hull.MoreScrews, second], TurnRate = (hull.TurnRate + alone.TurnRate) / 2 } };
    }

    /// <summary>
    /// The Cetus' turret nodes, all 0.5 m inside the hull's side: the game's guns then stand with their muzzles 0.25 to 0.5 m out past the rim
    /// and shoot down over the side, with nobody on deck before them. On the well deck two beside each ramp facing out; on the fore deck one
    /// either side facing out, one on each corner and two at the bow facing ahead, either side of the windlass and its chains; on the aft deck
    /// one either side facing out, one on each corner and one at the stern facing astern.
    /// </summary>
    static VehicleMount[] Mounts() =>
    [
        new VehicleMount(new Vector3(134, 27.5f, 100), MathF.PI / 2),
        new VehicleMount(new Vector3(134, 27.5f, -100), MathF.PI / 2),
        new VehicleMount(new Vector3(-134, 27.5f, 100), -MathF.PI / 2),
        new VehicleMount(new Vector3(-134, 27.5f, -100), -MathF.PI / 2),
        new VehicleMount(new Vector3(134, 44.7f, 290), MathF.PI / 2),
        new VehicleMount(new Vector3(-134, 44.7f, 290), -MathF.PI / 2),
        new VehicleMount(new Vector3(123.7f, 52, 437.7f), MathF.PI / 4),
        new VehicleMount(new Vector3(-123.7f, 52, 437.7f), -MathF.PI / 4),
        new VehicleMount(new Vector3(82, 52, 448), 0),
        new VehicleMount(new Vector3(-82, 52, 448), 0),
        new VehicleMount(new Vector3(134, 40, -300), MathF.PI / 2),
        new VehicleMount(new Vector3(-134, 40, -300), -MathF.PI / 2),
        new VehicleMount(new Vector3(126.7f, 40, -440.7f), 3 * MathF.PI / 4),
        new VehicleMount(new Vector3(-126.7f, 40, -440.7f), -3 * MathF.PI / 4),
        new VehicleMount(new Vector3(0, 40, -448), MathF.PI),
    ];

    /// <summary>
    /// The Cetus' templates: all four bays filled with V20 diesels lightly tuned for the upgraded fit, and fully tuned on two fast
    /// propellers with high-performance side thrusters for the top one.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition cetus) =>
    [
        Template(cetus, Upgraded,
        [
            .. Engine("engine", Components.V20Diesel, LightTune(EngineTier.Heavy)), .. Engine("engine2", Components.V20Diesel, LightTune(EngineTier.Heavy)),
            .. Engine("engine3", Components.V20Diesel, LightTune(EngineTier.Heavy)), .. Engine("engine4", Components.V20Diesel, LightTune(EngineTier.Heavy)),
        ]),
        Template(cetus, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Engine("engine2", Components.V20Diesel, FullTune(EngineTier.Heavy)),
            .. Engine("engine3", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Engine("engine4", Components.V20Diesel, FullTune(EngineTier.Heavy)),
            ("screw", Components.LargeFastScrew), ("screw2", Components.LargeFastScrew), ("thrusters", Components.LargeHighPerformanceThrusters),
        ]),
    ];
}
