using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Crayfish
{
    public static VehicleEntry Entry => new(CrayfishId, "Crayfish", Top, Chassis, Templates)
    {
        Own = new("Crayfish: components",
            Components.CrayfishCrewCabin, Components.CrayfishDeckCargo, Components.CrayfishTripleGunDeck, Components.CrayfishDeckBenches,
            Components.CrayfishTwinGunDeck),
    };

    // A wide gap: "Thrusters" makes the widest boxes, up to 241 in Russian.
    static readonly TopView Top = new(60, 233, 480, 50);

    /// <summary>
    /// The Crayfish: a 22 m ship of the armourers' works (its physics box 58 by 27 by 224), floating 1.7 m deep: broader, deeper and half as heavy again as the
    /// Dogfish, and as many decks to fill. Built like a crayfish, a head and a tail of laced boards bent down to the water, the tail's fan over the
    /// screw (art/vehicles/crayfish/build.py makes its meshes). A fighter, or a trader and a boarding vessel, by what its two bays take.
    /// The helmet forward of the middle seats the helmsman and a post on the port side behind its slit, the starboard post in a hatch in its roof; the round
    /// fighting top on it holds two lookouts in the open. A 5 by 5 inventory without stacking; a searchlight on the fighting top, a lamp over the
    /// head and one over the after deck; navigation lights; two funnels on the engine's casing. A 107 t hull (112 t, what its lines displace at its draft,
    /// with its stock fit, its full tanks and its design load) that needs an engine and a screw (<see cref="Slots"/>).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(58, 27, 224),
        Mass = 107180,
        // Its crew, their gear and some stores.
        DesignLoad = 2000,
        Health = 6000,
        CentreOfMass = new Vector3(0, -6, 0),
        Power = VehiclePower.Engine(0),
        // As long as the Dogfish and half as heavy again: the same diesel drives it slower, and it takes longer to turn.
        Hull = new WaterHull
        {
            Draft = 17, SideDrag = 32, TurnRate = 0.25f, Class = HullClass.Medium, ScrewDiameter = 13,
            // Its sheer as drawn (art/vehicles/crayfish/build.py): the after deck's level, then the fore deck's.
            Form = new HullForm
            {
                Deadrise = 0.15f, Entrance = 0.4f, BowRise = 0.2f, Transom = 0.7f,
                Sheer = [new(42, 13), new(45, 17), new(112, 17)],
            },
            // Its anchor on the port bow, under the cathead's roller, hauled by the windlass on the fore deck (art/vehicles/crayfish/build.py's HAWSE).
            Anchors = ShipAnchors(false, 1, 350, new AnchorPlace(new Vector3(25.3f, 18.6f, 86))
            {
                Stowed = new Vector3(25.4f, 17.2f, 86), StowedRotation = new Quaternion(0, -0.7071f, 0, 0.7071f),
            }) with { SinkSpeed = 12, LetGoSpread = 1 },
        },
        Braking = 1,
        // The rudder behind the screw turns on its stock (art/vehicles/crayfish/build.py's RUDDER), slowly.
        Parts = [new VehiclePart("madbeep_crayfish_body.mesh"), Rudder("madbeep_crayfish_rudder.mesh", new Vector3(0, -4, -103.6f), 10)],
        // The helmet, the fighting top, the engine's casing with its funnels, the raised fore deck, the head and the tail.
        Boxes =
        [
            new BodyBox(new Vector3(0, 24.7f, 17.5f), new Vector3(42, 22.4f, 46)),
            new BodyBox(new Vector3(0, 41, 12.5f), new Vector3(28, 9, 28)),
            new BodyBox(new Vector3(0, 17.8f, -15.8f), new Vector3(52, 8.6f, 22)),
            new BodyBox(new Vector3(-9.8f, 30.5f, -16), new Vector3(8, 17, 8)),
            new BodyBox(new Vector3(9.8f, 30.5f, -16), new Vector3(8, 17, 8)),
            new BodyBox(new Vector3(0, 15.2f, 70), new Vector3(46, 3.6f, 52)),
            new BodyBox(new Vector3(0, 17, 103), new Vector3(34, 14, 16)),
            new BodyBox(new Vector3(0, 14.5f, -98), new Vector3(36, 12, 22)),
        ],
        // In the helmet (its floor at y 16) the helmsman at the wheel, close behind the slit, and a post at its port end. In the open, until heavy plating
        // closes round them: the starboard post on a high seat, head and shoulders out of the helmet's hatch, and a lookout on each side of the fighting
        // top (y 37.4), turned outward (art/vehicles/crayfish/build.py's HELM, POST_PORT, POST_STBD and WATCH).
        Seats =
        [
            new SeatDefinition(new Vector3(0, 16, 30.4f)) { Clip = Poses.Drive, Name = "Helmsman", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(-12.2f, 25f, 29.2f)) { Clip = Poses.SitTucked, Name = "Bridge stbd", Side = -1, Yaw = -32 * MathF.PI / 180, Secured = false },
            new SeatDefinition(new Vector3(10.8f, 16, 27)) { Clip = Poses.SitTucked, Name = "Bridge port", Side = 1, Yaw = 38 * MathF.PI / 180 },
            new SeatDefinition(new Vector3(-5.6f, 37.4f, 13.1f)) { Clip = Poses.SitTucked, Name = "Lookout stbd", Side = -1, Yaw = -38 * MathF.PI / 180, Secured = false },
            new SeatDefinition(new Vector3(5.6f, 37.4f, 13.1f)) { Clip = Poses.SitTucked, Name = "Lookout port", Side = 1, Yaw = 38 * MathF.PI / 180, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The searchlight on the fighting top, reaching far ahead; a lamp over the head, one over the after deck (art/vehicles/crayfish/build.py).
        Lights =
        [
            new VehicleLight(new Vector3(0, 48.6f, 27.1f), new Vector3(0, -0.2f, 1)) { Radius = 700, Inner = 12 * MathF.PI / 180, Outer = 40 * MathF.PI / 180, Draw = 4 * LampDraw },
            new VehicleLight(new Vector3(-8, 28.4f, 97.2f), new Vector3(0, -0.1f, 1)) { Draw = LampDraw },
            new VehicleLight(new Vector3(-10.4f, 25, -27.4f), new Vector3(0, -0.5f, -1)) { Draw = LampDraw },
        ],
        // A sidelight on each rail before the helmet, the masthead light behind the fighting top, the stern light over the tail's fan
        // (art/vehicles/crayfish/build.py). At 22 m one masthead light is all it carries.
        NavigationLights = ShipLights(new Vector3(24, 29, 46), new Vector3(-9.6f, 54, -1), new Vector3(0, 21.8f, -101)),
        // A heavy ship's horn: one low note, heard far.
        Horn = new HornDefinition { Pitch = 115, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The two funnels' mouths, raked aft (art/vehicles/crayfish/build.py's FUNNEL).
        Exhausts = Pair(9.8f, 38.7f, -17, new Vector3(0, 1, -0.12f), 5),
        // The engine's casing.
        WreckFire = new Vector3(0, 24, -16),
        WreckFireSize = 30,
        Slots = Slots(),
    };

    /// <summary>
    /// The Crayfish's slots: its engine (the heavy bay, hidden in its casing) and its screw, both needed; its main deck aft (its top at
    /// y 13; art/vehicles/crayfish/kits.py): a crew cabin (ten seats in five rows either side of an aisle, held in), cargo under a derrick,
    /// or three gunners' tubs, one each side facing out and one facing astern, all 6 over the deck so that a gun swings clear of the rails and the
    /// plates on them; and its fore deck (its top at y 17): a bench of three along each side, facing inboard, or two gunners' tubs facing
    /// ahead, the front one high enough to fire over the head, the rear one on a bandstand 4 higher; armour; and side thrusters, which a new one goes without.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // The decks; on them the floors of the gunners' tubs.
        const float aft = 13, fore = 17, tubs = aft + 6, bow = fore + 4, bandstand = fore + 8;
        float[] cabinRows = [-36.6f, -46, -55.6f, -65.2f, -74.8f], benchPlaces = [76.5f, 67, 57.5f];
        string[] cabinNames =
        [
            "Cabin 1 stbd", "Cabin 1 port", "Cabin 2 stbd", "Cabin 2 port", "Cabin 3 stbd", "Cabin 3 port",
            "Cabin 4 stbd", "Cabin 4 port", "Cabin 5 stbd", "Cabin 5 port",
        ];
        string[] benchNames = ["Bench 1 stbd", "Bench 1 port", "Bench 2 stbd", "Bench 2 port", "Bench 3 stbd", "Bench 3 port"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = new Vector3(0, 16, -18), Point = Top.At(0, -14), Box = Top.Beside(-1, -7.7f), Draws = false,
                Fit = (d, _) => Voiced(d, 5, 3000),
            },
            new SlotDefinition("screw")
            {
                Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
                // The screw's hub on the shaft's end (art/vehicles/crayfish/build.py's SCREW), the item drawn there turning.
                Mount = new Vector3(0, -6.9f, -97.5f), Point = Top.At(0, -100), Box = Top.Beside(1, -100.1f), Adapt = Screwed(4.4f),
            },
            new SlotDefinition("aft")
            {
                Name = "Aft bay", Kind = Components.Deck, Width = 12, Height = 20, Point = Top.At(0, -60), Box = Top.Beside(-1, -65.2f),
                Adapt = Fitted(
                    (Components.CrayfishCrewCabin, [new("madbeep_crayfish_aft_cabin.mesh")],
                    [
                        .. cabinRows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-7, aft, z)) { Clip = i == 0 ? Poses.SitTucked : Poses.Sit, Name = cabinNames[2 * i], Side = -1 },
                            new SeatDefinition(new Vector3(7, aft, z)) { Clip = i == 0 ? Poses.SitTucked : Poses.Sit, Name = cabinNames[2 * i + 1], Side = 1 },
                        }),
                    ]),
                    (Components.CrayfishDeckCargo, [new("madbeep_crayfish_aft_cargo.mesh")], null),
                    (Components.CrayfishTripleGunDeck, [new("madbeep_crayfish_aft_turrets.mesh")],
                    [
                        Gunner("Stbd gunner", new Vector3(-11, tubs + 8.3f, -50), tubs, -MathF.PI / 2, seat => seat with { Yaw = -MathF.PI / 2 }),
                        Gunner("Port gunner", new Vector3(11, tubs + 8.3f, -50), tubs, MathF.PI / 2, seat => seat with { Yaw = MathF.PI / 2 }),
                        Gunner("Stern gunner", new Vector3(0, tubs + 8.3f, -71), tubs, MathF.PI, seat => seat with { Yaw = MathF.PI }),
                    ])),
            },
            new SlotDefinition("fore")
            {
                Name = "Fore bay", Kind = Components.Deck, Width = 12, Height = 12, Point = Top.At(0, 68), Box = Top.Beside(-1, 68),
                Adapt = Fitted(
                    (Components.CrayfishDeckBenches, [new("madbeep_crayfish_fore_seats.mesh")],
                    [
                        .. benchPlaces.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-9.4f, fore, z)) { Clip = Poses.Sit, Name = benchNames[2 * i], Side = -1, Yaw = MathF.PI / 2, Secured = false },
                            new SeatDefinition(new Vector3(9.4f, fore, z)) { Clip = Poses.Sit, Name = benchNames[2 * i + 1], Side = 1, Yaw = -MathF.PI / 2, Secured = false },
                        }),
                    ]),
                    (Components.CrayfishTwinGunDeck, [new("madbeep_crayfish_fore_turrets.mesh")],
                    [
                        Gunner("Bandstand gunner", new Vector3(0, bandstand + 8.3f, 57.5f), bandstand, 0),
                        Gunner("Bow gunner", new Vector3(0, bow + 8.3f, 79.5f), bow, 0),
                    ])),
            },
            // In the hull either side of the engine room's after end.
            .. Tanked(EngineTier.Heavy, ("Stbd tank", new Vector3(-12, -4, -35), Top.At(-12, -35), Top.Beside(-1, -36.4f)),
                ("Port tank", new Vector3(12, -4, -35), Top.At(12, -35), Top.Beside(1, -36.4f))),
            // Heavy plating stands round the starboard post's hatch and the fighting top up to the shoulders of who sits there.
            Armoured("crayfish", Top.At(0, 20), Top.Beside(1, 20.1f), 3000, 7500, 15000) with
            {
                Fit = (d, kit) => kit.Id == Components.HeavyPlating.Id
                    ? d with { Seats = [.. d.Seats.Select(s => s.Name is "Bridge stbd" or "Lookout stbd" or "Lookout port" ? s with { Secured = true } : s)] }
                    : d,
            },
            Thrustered(Components.ThrusterSize.Medium, new Vector3(0, -4, 88), Top.At(0, 88), Top.Beside(1, 88.2f), false),
        ];
    }

    /// <summary>
    /// The Crayfish's templates: a V16 diesel for the upgraded fit, the V20 diesel fully tuned on the fast propeller with high-performance
    /// side thrusters for the top one; and its decks for a role, each under armor plates: the crew cabin with the deck benches, the deck cargo with them on the
    /// long-range tanks, both gun decks armed (three harpoon mkII's and two double-barrel ones on the V20 diesel with a generator), and
    /// balanced: the deck cargo aft and the twin gun deck forward (two double-barrel harpoons its V16 powers).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition crayfish) =>
    [
        Template(crayfish, Upgraded, UpgradedFit(crayfish)),
        Template(crayfish, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), ("screw", Components.LargeFastScrew), .. Tanks(crayfish, true),
            ("armour", Components.HeavyPlating), ("thrusters", Components.MediumHighPerformanceThrusters),
        ]),
        Template(crayfish, "transport", [.. UpgradedFit(crayfish), ("armour", Components.ArmourPlates), ("aft", Components.CrayfishCrewCabin), ("fore", Components.CrayfishDeckBenches)]),
        Template(crayfish, "cargo",
            [.. UpgradedFit(crayfish), .. Tanks(crayfish, true), ("armour", Components.ArmourPlates), ("aft", Components.CrayfishDeckCargo), ("fore", Components.CrayfishDeckBenches)]),
        Template(crayfish, "attack",
        [
            .. UpgradedFit(crayfish), .. Tanks(crayfish, true), ("armour", Components.ArmourPlates),
            .. Engine("engine", Components.V20Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection, EngineUpgrades.HeavyGenerator),
            ("aft", Components.CrayfishTripleGunDeck), .. Armed("aft", Components.HarpoonTurretMk2, Components.HarpoonTurretMk2, Components.HarpoonTurretMk2),
            ("fore", Components.CrayfishTwinGunDeck), .. Armed("fore", Components.DoubleHarpoonTurret, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(14) },
        Template(crayfish, "balanced",
        [
            .. UpgradedFit(crayfish), .. Tanks(crayfish, true), ("armour", Components.ArmourPlates), ("aft", Components.CrayfishDeckCargo),
            ("fore", Components.CrayfishTwinGunDeck), .. Armed("fore", Components.DoubleHarpoonTurret, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition crayfish) =>
        [.. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Tanks(crayfish, false), ("armour", Components.ScrapPlates)];
}
