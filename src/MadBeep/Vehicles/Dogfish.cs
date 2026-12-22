using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The Dogfish: a 22 m steel corvette on the lines of the wartime escort ones, much smaller (its physics box 50 by 24 by 220), floating
    /// 1.4 m deep: a fighter, or a trader and a boarding vessel, by what its two decks take (the main deck aft, the forecastle).
    /// The bridge at the forecastle's break seats the helmsman and two more on a bench, a lookout sits on each wing; a 5 by 5 inventory
    /// without stacking; a searchlight on the bridge's roof and a lamp either side of the bow; navigation lights (a sidelight on each wing,
    /// masthead and stern lights); a raked funnel (art/build_dogfish.py makes its meshes). A 66.4 t hull (74 t, what its lines displace at
    /// its draft, with its stock fit, its full tanks and its design load) that needs an engine and a screw (<see cref="DogfishSlots"/>: its stock V12
    /// diesel, screw and tanks make it 68.8 t, 700 kW, about 21 km/h).
    /// </summary>
    static VehicleDefinition Dogfish(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(50, 24, 220),
        Mass = 66440,
        // Its crew, their gear and some stores.
        DesignLoad = 2000,
        Health = 3500,
        CentreOfMass = new Vector3(0, -6, 0),
        Power = VehiclePower.Engine(0),
        // A fine hull for its size: the V12 diesel drives it at about 21 km/h, about its hull speed.
        Hull = new WaterHull
        {
            Draft = 14, SideDrag = 30, TurnRate = 0.3f, Class = HullClass.Medium, ScrewDiameter = 12,
            // Its sheer as drawn (art/build_dogfish.py): the main deck's level aft, the forecastle's break and its rise to the stem.
            Form = new HullForm
            {
                Deadrise = 0.2f, Entrance = 0.45f, BowRise = 0.15f, Transom = 0.6f,
                Sheer = [new(38, 12), new(40, 15.5f), new(42, 19), new(59, 19.25f), new(76, 20), new(93, 21.25f), new(110, 23)],
            },
            // Its anchor in the forecastle's port bulwark, flat against the side (art/build_dogfish.py).
            Anchors = ShipAnchors(false, 1, 350, new AnchorPlace(new Vector3(7.07f, 18.97f, 99.15f))
            {
                Stowed = new Vector3(7.45f, 17.53f, 99.37f), StowedRotation = new Quaternion(-0.036f, -0.8394f, -0.0232f, 0.5418f),
            }) with { SinkSpeed = 12, LetGoSpread = 1 },
        },
        Braking = 1,
        // The rudder behind the screw turns on its stock (art/build_dogfish.py's RUDDER), its gear an escort's, quick for a ship.
        Parts = [new VehiclePart("madbeep_dogfish_body.mesh"), Rudder("madbeep_dogfish_rudder.mesh", new Vector3(0, -3.6f, -104.6f), 12)],
        // The bridge on the forecastle's level, and the casing with the funnel behind it.
        Boxes =
        [
            new BodyBox(new Vector3(0, 25.5f, 24), new Vector3(28, 27, 32)),
            new BodyBox(new Vector3(0, 22, -8), new Vector3(20, 20, 28)),
        ],
        // All on the forecastle's level (y 18.6), their seats' tops 4.5 over it: the helmsman's chair (its middle at z 29.5), the bench at
        // the bridge's back (z 13.5) and a lookout's chair on each wing (z 28.5); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 18.6f, 28)) { Clip = Poses.SitTucked, Name = "Helmsman", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(-7, 18.6f, 12)) { Clip = Poses.Sit, Name = "Bridge stbd", Side = -1 },
            new SeatDefinition(new Vector3(7, 18.6f, 12)) { Clip = Poses.Sit, Name = "Bridge port", Side = 1 },
            new SeatDefinition(new Vector3(-19.5f, 18.6f, 27)) { Clip = Poses.Sit, Name = "Lookout stbd", Side = -1 },
            new SeatDefinition(new Vector3(19.5f, 18.6f, 27)) { Clip = Poses.Sit, Name = "Lookout port", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The searchlight on the bridge's roof, reaching far ahead, and the lamps either side of the bow (art/build_dogfish.py).
        Lights =
        [
            new VehicleLight(new Vector3(0, 40.7f, 38.6f), new Vector3(0, -0.2f, 1)) { Radius = 700, Inner = 12 * MathF.PI / 180, Outer = 40 * MathF.PI / 180, Draw = 4 * LampDraw },
            .. HeadLights(5, 25.2f, 99.2f),
        ],
        // A sidelight on each wing's fore outer rail post, the masthead light on the mast over the yard, the stern light on the stern rail
        // (art/build_dogfish.py). At 22 m one masthead light is all it carries.
        NavigationLights = ShipLights(new Vector3(24.2f, 28.6f, 37.6f), new Vector3(0, 64, 14.1f), new Vector3(0, 22, -108.8f)),
        // A warship's horn: one low note, heard far.
        Horn = new HornDefinition { Pitch = 130, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The funnel's top, up and a little back (art/build_dogfish.py): a ship's thick smoke.
        Exhausts = [new ExhaustPipe(new Vector3(0, 45.5f, -11.6f), new Vector3(0, 1, -0.2f)) { Scale = 6 }],
        // The casing's skylight over the engine.
        WreckFire = new Vector3(0, 22.6f, -18),
        WreckFireSize = 28,
        Slots = DogfishSlots(),
    };

    /// <summary>
    /// The Dogfish's slots: its engine (the heavy bay, under the casing) and its screw, both needed; its main deck aft (its top at
    /// y 11.5; art/build_dogfish.py): a crew cabin (ten seats in five rows either side of an aisle, held in), cargo under a derrick,
    /// or three crossbow turrets in gun tubs (one each side facing out, one at the stern facing astern); and its forecastle (its top
    /// at y 18.6): two benches of three facing ahead (their middles at z 56 and 66), or two crossbow turrets in gun tubs facing
    /// ahead, the rear one on a bandstand 5 higher to fire over the front one; armour up to plates; and side thrusters, which a new one goes without.
    /// </summary>
    static SlotDefinition[] DogfishSlots()
    {
        const float aft = 11.5f, fore = 18.6f, bandstand = fore + 5;
        float[] cabinRows = [-36.8f, -46, -56, -66, -76], benchRows = [56, 66], across = [-6, 0, 6];
        string[] cabinNames =
        [
            "Cabin 1 stbd", "Cabin 1 port", "Cabin 2 stbd", "Cabin 2 port", "Cabin 3 stbd", "Cabin 3 port",
            "Cabin 4 stbd", "Cabin 4 port", "Cabin 5 stbd", "Cabin 5 port",
        ];
        string[] benchNames = ["Bench 1 stbd", "Bench 1 middle", "Bench 1 port", "Bench 2 stbd", "Bench 2 middle", "Bench 2 port"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = new Vector3(0, 16, -18), Point = OnTop("dogfish", 0, -14), Box = Beside("dogfish", -1, -7.7f), Draws = false,
                Fit = (d, _) => Voiced(d, 5, 3000),
            },
            new SlotDefinition("screw")
            {
                Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
                // The screw's hub on the shaft's end (art/build_dogfish.py's SCREW), the item drawn there turning.
                Mount = new Vector3(0, -9.4f, -101), Point = OnTop("dogfish", 0, -100), Box = Beside("dogfish", 1, -100.1f), Adapt = Screwed(3.6f),
            },
            new SlotDefinition("aft")
            {
                Name = "Aft bay", Kind = Components.Deck, Width = 12, Height = 20, Point = OnTop("dogfish", 0, -60), Box = Beside("dogfish", -1, -65.2f),
                Adapt = Fitted(
                    (Components.CrewCabin, [new("madbeep_dogfish_aft_cabin.mesh")],
                    [
                        .. cabinRows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-7, aft, z - 1.2f)) { Clip = i == 0 ? Poses.SitTucked : Poses.Sit, Name = cabinNames[2 * i], Side = -1 },
                            new SeatDefinition(new Vector3(7, aft, z - 1.2f)) { Clip = i == 0 ? Poses.SitTucked : Poses.Sit, Name = cabinNames[2 * i + 1], Side = 1 },
                        }),
                    ]),
                    (Components.DeckCargo, [new("madbeep_dogfish_aft_cargo.mesh")], null),
                    (Components.TripleGunDeck, [new("madbeep_dogfish_aft_turrets.mesh")],
                    [
                        Gunner("Stbd gunner", new Vector3(-14, aft + 8.3f, -52), aft, -MathF.PI / 2),
                        Gunner("Port gunner", new Vector3(14, aft + 8.3f, -52), aft, MathF.PI / 2),
                        Gunner("Stern gunner", new Vector3(0, aft + 8.3f, -90), aft, MathF.PI),
                    ])),
            },
            new SlotDefinition("fore")
            {
                Name = "Fore bay", Kind = Components.Deck, Width = 12, Height = 12, Point = OnTop("dogfish", 0, 68), Box = Beside("dogfish", -1, 68),
                Adapt = Fitted(
                    (Components.DeckBenches, [new("madbeep_dogfish_fore_seats.mesh")],
                    [
                        .. benchRows.SelectMany((z, r) => across.Select((x, i) =>
                            new SeatDefinition(new Vector3(x, fore, z - 1.5f)) { Clip = Poses.Sit, Name = benchNames[r * across.Length + i], Side = x > 0 ? 1 : -1, Secured = false })),
                    ]),
                    (Components.TwinGunDeck, [new("madbeep_dogfish_fore_turrets.mesh")],
                    [
                        Gunner("Bandstand gunner", new Vector3(0, bandstand + 8.3f, 62), bandstand, 0),
                        Gunner("Bow gunner", new Vector3(0, fore + 8.3f, 86), fore, 0),
                    ])),
            },
            // In the hull either side of the engine room's after end.
            .. Tanked(EngineTier.Heavy, ("Stbd tank", new Vector3(-12, -4, -35), OnTop("dogfish", -12, -35), Beside("dogfish", -1, -36.4f)),
                ("Port tank", new Vector3(12, -4, -35), OnTop("dogfish", 12, -35), Beside("dogfish", 1, -36.4f))),
            Armoured("dogfish", OnTop("dogfish", 0, 20), Beside("dogfish", 1, 20.1f), 2000, 5000),
            Thrustered(Components.ThrusterSize.Medium, new Vector3(0, -4, 88), OnTop("dogfish", 0, 88), Beside("dogfish", 1, 88.2f), false),
        ];
    }

    /// <summary>
    /// The Dogfish's templates: a V16 diesel for the upgraded fit, the V20 diesel fully tuned on the fast propeller with high-performance
    /// side thrusters for the top one; and its decks for a role, each under armor plates: the crew cabin with the deck benches, the deck cargo with them on the
    /// long-range tanks, both gun decks armed (three harpoon mkII's and two double-barrel ones on the V20 diesel with a generator), and
    /// balanced: the deck cargo aft and the twin gun deck forward (two double-barrel harpoons its V16 powers).
    /// </summary>
    static VehicleTemplate[] DogfishTemplates(VehicleDefinition dogfish) =>
    [
        Template(dogfish, Upgraded, DogfishUpgraded(dogfish)),
        Template(dogfish, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), ("screw", Components.LargeFastScrew), .. Tanks(dogfish, true),
            ("armour", Components.ArmourPlates), ("thrusters", Components.MediumHighPerformanceThrusters),
        ]),
        Template(dogfish, "transport", [.. DogfishUpgraded(dogfish), ("armour", Components.ArmourPlates), ("aft", Components.CrewCabin), ("fore", Components.DeckBenches)]),
        Template(dogfish, "cargo",
            [.. DogfishUpgraded(dogfish), .. Tanks(dogfish, true), ("armour", Components.ArmourPlates), ("aft", Components.DeckCargo), ("fore", Components.DeckBenches)]),
        Template(dogfish, "attack",
        [
            .. DogfishUpgraded(dogfish), .. Tanks(dogfish, true), ("armour", Components.ArmourPlates),
            .. Engine("engine", Components.V20Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection, EngineUpgrades.HeavyGenerator),
            ("aft", Components.TripleGunDeck), .. Armed("aft", Components.HarpoonTurretMk2, Components.HarpoonTurretMk2, Components.HarpoonTurretMk2),
            ("fore", Components.TwinGunDeck), .. Armed("fore", Components.DoubleHarpoonTurret, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(14) },
        Template(dogfish, "balanced",
        [
            .. DogfishUpgraded(dogfish), .. Tanks(dogfish, true), ("armour", Components.ArmourPlates), ("aft", Components.DeckCargo),
            ("fore", Components.TwinGunDeck), .. Armed("fore", Components.DoubleHarpoonTurret, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> DogfishUpgraded(VehicleDefinition dogfish) =>
        [.. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Tanks(dogfish, false), ("armour", Components.ScrapPlates)];
}
