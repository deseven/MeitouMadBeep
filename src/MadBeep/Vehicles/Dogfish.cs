using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Dogfish
{
    public static VehicleEntry Entry => new(DogfishId, "Dogfish", Top, Chassis, Templates)
    {
        Own = new("Dogfish: components",
            Components.CrewCabin, Components.DeckCargo, Components.TripleGunDeck, Components.DeckBenches, Components.TwinGunDeck),
    };

    // A wide gap: "Thrusters" makes the widest boxes, up to 241 in Russian.
    static readonly TopView Top = new(62, 235, 480, 50);

    /// <summary>The two doors of the Dogfish's gate, standing open.</summary>
    const string Doors = "madbeep_dogfish_doors.mesh";

    /// <summary>
    /// The Dogfish: the barge yard's gunboat, the old river barge made small, 22 m long (its physics box 50 by 24 by 220) and floating 1.4 m
    /// deep: a fighter, or a trader and a boarding vessel, by what the two bays on its raised decks take (aft, fore). One riveted tub, both its
    /// ends a step higher than its low waist; across the waist the gate, from rail to rail: a house between two plated towers, the helm in it
    /// behind a slit, a way through it to port, and out of the towers two poles with a bar between their tops. Four round tubs half over the
    /// rails at the waist's corners seat the lookouts; a 5 by 5 inventory without stacking; a searchlight under the bar and a lamp on each pole;
    /// navigation lights; two funnels at the stern's corners (art/vehicles/dogfish/build.py makes its meshes). A 69.2 t hull (74 t, what its lines
    /// displace at its draft, with its stock fit, its full tanks and its design load) that needs an engine and a screw
    /// (<see cref="Slots"/>: its stock V12 diesel, screw and tanks make it 72 t, 700 kW, about 21 km/h).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(50, 24, 220),
        Mass = 69180,
        // Its crew, their gear and some stores.
        DesignLoad = 2000,
        Health = 3500,
        CentreOfMass = new Vector3(0, -6, 0),
        Power = VehiclePower.Engine(0),
        // Its form is still a finer hull's than the drawn barge: the V12 diesel drives it at about 21 km/h, about its hull speed.
        Hull = new WaterHull
        {
            Draft = 14, SideDrag = 30, TurnRate = 0.3f, Class = HullClass.Medium, ScrewDiameter = 12,
            // Its rail as drawn (art/vehicles/dogfish/build.py): low amidships, a step up to the raised decks fore and aft.
            Form = new HullForm
            {
                Deadrise = 0.2f, Entrance = 0.45f, BowRise = 0.15f, Transom = 0.6f,
                Sheer = [new(-110, 20.6f), new(-38, 18.8f), new(-32, 14.9f), new(-26, 11), new(44, 11.5f), new(50, 15.6f), new(56, 19.7f), new(110, 22.4f)],
            },
            // Its anchor under the bow's rail to port, flat against the strake (art/vehicles/dogfish/build.py).
            Anchors = ShipAnchors(false, 1, 350, new AnchorPlace(new Vector3(21.2f, 18, 90.03f))
            {
                Stowed = new Vector3(21.76f, 16.4f, 90.05f), StowedRotation = new Quaternion(0, 0.698f, 0, 0.7161f),
            }) with { SinkSpeed = 12, LetGoSpread = 1 },
        },
        Braking = 1,
        // The rudder behind the screw turns on its stock (art/vehicles/dogfish/build.py's RUDDER), its gear quick for a ship.
        Parts = [new VehiclePart("madbeep_dogfish_body.mesh"), Rudder("madbeep_dogfish_rudder.mesh", new Vector3(0, -3.6f, -104.6f), 12), new VehiclePart(Doors)],
        // The gate's house and its towers, the raised decks, and the lookouts' tubs, which stand out over the rails.
        Boxes =
        [
            new BodyBox(new Vector3(0, 17.5f, 7.5f), new Vector3(25.2f, 22, 19)),
            .. new[] { -1, 1 }.Select(side => new BodyBox(new Vector3(side * 16.7f, 18.5f, 11), new Vector3(7.4f, 24, 10))),
            new BodyBox(new Vector3(0, 13.2f, 81), new Vector3(42, 2.6f, 58)),
            new BodyBox(new Vector3(0, 13.2f, -72), new Vector3(42, 2.6f, 76)),
            .. new[] { (-1, 44), (1, 44), (-1, -26), (1, -26) }.Select(t => new BodyBox(new Vector3(t.Item1 * 22.4f, 9.5f, t.Item2), new Vector3(13.5f, 11, 13.5f))),
        ],
        // The helmsman in the gate's house, to starboard of the way through it, looking out by its slit; the four lookouts in the open tubs at the
        // waist's corners, each looking to its own corner of the vessel.
        Seats =
        [
            new SeatDefinition(new Vector3(-4.4f, 11, 5)) { Clip = Poses.Drive, Name = "Helmsman", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(-20.93f, 7.6f, -23.71f)) { Clip = Poses.SitTucked, Name = "Aft lookout stbd", Side = -1, Yaw = -148 * MathF.PI / 180, Secured = false },
            new SeatDefinition(new Vector3(20.93f, 7.6f, -23.71f)) { Clip = Poses.SitTucked, Name = "Aft lookout port", Side = 1, Yaw = 148 * MathF.PI / 180, Secured = false },
            new SeatDefinition(new Vector3(-20.04f, 7.6f, 41.71f)) { Clip = Poses.SitTucked, Name = "Lookout stbd", Side = -1, Yaw = -32 * MathF.PI / 180, Secured = false },
            new SeatDefinition(new Vector3(20.04f, 7.6f, 41.71f)) { Clip = Poses.SitTucked, Name = "Lookout port", Side = 1, Yaw = 32 * MathF.PI / 180, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The searchlight under the gate's bar, reaching far ahead, and a lamp on each of its poles, over the bow (art/vehicles/dogfish/build.py).
        Lights =
        [
            new VehicleLight(new Vector3(0, 53.3f, 15.6f), new Vector3(0, -0.2f, 1)) { Radius = 700, Inner = 12 * MathF.PI / 180, Outer = 40 * MathF.PI / 180, Draw = 4 * LampDraw },
            .. HeadLights(16.7f, 38, 16.1f),
        ],
        // A sidelight out of each of the gate's towers, over the lookouts' heads, the masthead light on its bar, the stern light on the stern's
        // rail (art/vehicles/dogfish/build.py). At 22 m one masthead light is all it carries.
        NavigationLights = ShipLights(new Vector3(21.6f, 28.4f, 11.6f), new Vector3(0, 59.9f, 13.2f), new Vector3(0, 24, -111.4f)),
        // A ship's horn: one low note, heard far.
        Horn = new HornDefinition { Pitch = 130, Interval = 1, Harmonics = 16, VolumeDb = 6, Reach = 4000 },
        // The two funnels' mouths, up, back and a little out (art/vehicles/dogfish/build.py): a ship's thick smoke.
        Exhausts =
        [
            new ExhaustPipe(new Vector3(-17.7f, 41.3f, -106.9f), new Vector3(-0.23f, 0.71f, -0.67f)) { Scale = 4 },
            new ExhaustPipe(new Vector3(17.7f, 41.3f, -106.9f), new Vector3(0.23f, 0.71f, -0.67f)) { Scale = 4 },
        ],
        // The engine's skylight behind the gate.
        WreckFire = new Vector3(-2.7f, 9, -17.8f),
        WreckFireSize = 28,
        Slots = Slots(),
    };

    /// <summary>
    /// The Dogfish's slots: its engine (the heavy bay, below under the skylight behind the gate) and its screw, both needed; two bays on its raised
    /// decks, whose kits stand on the planks as art/vehicles/dogfish/kits.py draws them. The after deck takes any: a crew cabin (ten seats in five rows
    /// either side of an aisle, behind walls), cargo in a hold's coaming, three gunners' stands (one a side facing out, one at the stern facing
    /// astern), or one of the foredeck's: two benches of three, or two gunners' stands one behind the other, the inner one a bandstand 5 higher
    /// that fires over the other. Armour up to plates, which shut the gate, close the lookouts' tubs and shield the gunners; and side
    /// thrusters, which a new one goes without.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // The raised decks' planks; on them the floors of the gunners' stands (a step up) and of the bandstand, and the benches' platform.
        const float deck = 14.5f, stand = deck + 2.1f, bandstand = deck + 7.1f, platform = deck + 0.9f;
        // How far aft of their place on the foredeck the benches stand on the after one, over its forward grating.
        const float aftBenches = -129.9f;
        float[] cabinRows = [-50.6f, -59.9f, -69.2f, -78.5f, -87.8f], benchRows = [62.5f, 72.5f], across = [-6, 0, 6];
        string[] cabinNames =
        [
            "Cabin 1 stbd", "Cabin 1 port", "Cabin 2 stbd", "Cabin 2 port", "Cabin 3 stbd", "Cabin 3 port",
            "Cabin 4 stbd", "Cabin 4 port", "Cabin 5 stbd", "Cabin 5 port",
        ];
        string[] benchNames = ["Bench 1 stbd", "Bench 1 middle", "Bench 1 port", "Bench 2 stbd", "Bench 2 middle", "Bench 2 port"];
        string[] aftBenchNames =
        [
            "Aft bench 1 stbd", "Aft bench 1 middle", "Aft bench 1 port", "Aft bench 2 stbd", "Aft bench 2 middle", "Aft bench 2 port",
        ];
        Seated[] Benches(string[] names, float along) =>
        [
            .. benchRows.SelectMany((z, r) => across.Select((x, i) =>
                new SeatDefinition(new Vector3(x, platform, along + z)) { Clip = Poses.Sit, Name = names[r * across.Length + i], Side = x > 0 ? 1 : -1, Secured = false })),
        ];
        // A gunner faces along the gun, behind a rail and a wind cloth: open until the armour's plates shield the stands.
        static Func<SeatDefinition, SeatDefinition> Facing(float yaw, int side = -1) => seat => seat with { Yaw = yaw, Side = side, Secured = false };
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = new Vector3(0, 3, -15), Point = Top.At(0, -14), Box = Top.Beside(1, -9.8f), Draws = false,
                Fit = (d, _) => Voiced(d, 5, 3000),
            },
            new SlotDefinition("screw")
            {
                Name = "Propeller", Kind = Components.Propeller, Width = 8, Height = 8, Required = true, Stock = Components.LargeStockScrew,
                // The screw's hub on the shaft's end (art/vehicles/dogfish/build.py's SCREW), the item drawn there turning.
                Mount = new Vector3(0, -9.4f, -101), Point = Top.At(0, -100), Box = Top.Beside(1, -100), Adapt = Screwed(3.6f),
            },
            new SlotDefinition("aft")
            {
                Name = "Aft bay", Kind = Components.Deck, Width = 12, Height = 20, Smaller = [(12, 12)], Point = Top.At(0, -67), Box = Top.Beside(-1, -67),
                Adapt = Fitted(
                    (Components.CrewCabin, [new("madbeep_dogfish_aft_cabin.mesh")],
                    [
                        .. cabinRows.SelectMany((z, i) => new[]
                        {
                            new SeatDefinition(new Vector3(-7, deck, z)) { Clip = Poses.SitTucked, Name = cabinNames[2 * i], Side = -1 },
                            new SeatDefinition(new Vector3(7, deck, z)) { Clip = Poses.SitTucked, Name = cabinNames[2 * i + 1], Side = 1 },
                        }),
                    ]),
                    (Components.DeckCargo, [new("madbeep_dogfish_aft_cargo.mesh")], null),
                    (Components.TripleGunDeck, [new("madbeep_dogfish_aft_turrets.mesh")],
                    [
                        Gunner("Stbd gunner", new Vector3(-11, stand + 8.3f, -59.5f), stand, -MathF.PI / 2, Facing(-MathF.PI / 2)),
                        Gunner("Port gunner", new Vector3(11, stand + 8.3f, -59.5f), stand, MathF.PI / 2, Facing(MathF.PI / 2, 1)),
                        Gunner("Stern gunner", new Vector3(0, stand + 8.3f, -89.5f), stand, MathF.PI, Facing(MathF.PI)),
                    ]),
                    (Components.DeckBenches, [new("madbeep_dogfish_fore_seats.mesh") { Offset = new Vector3(0, 0, aftBenches) }], Benches(aftBenchNames, aftBenches)),
                    // The foredeck's stands turned half round about the vessel's middle: they face astern.
                    (Components.TwinGunDeck, [new("madbeep_dogfish_fore_turrets.mesh") { Rotation = new Quaternion(0, 1, 0, 0) }],
                    [
                        Gunner("Bandstand gunner", new Vector3(0, bandstand + 8.3f, -66), bandstand, MathF.PI, Facing(MathF.PI)),
                        Gunner("Stern gunner", new Vector3(0, stand + 8.3f, -89), stand, MathF.PI, Facing(MathF.PI)),
                    ])),
                AdaptBeside = Shielded,
            },
            new SlotDefinition("fore")
            {
                Name = "Fore bay", Kind = Components.Deck, Width = 12, Height = 12, Point = Top.At(0, 77), Box = Top.Beside(1, 77),
                Adapt = Fitted(
                    (Components.DeckBenches, [new("madbeep_dogfish_fore_seats.mesh")], Benches(benchNames, 0)),
                    (Components.TwinGunDeck, [new("madbeep_dogfish_fore_turrets.mesh")],
                    [
                        Gunner("Bandstand gunner", new Vector3(0, bandstand + 8.3f, 66), bandstand, 0, Facing(0)),
                        Gunner("Bow gunner", new Vector3(0, stand + 8.3f, 89), stand, 0, Facing(0)),
                    ])),
                AdaptBeside = Shielded,
            },
            // In the hull either side of the engine room, under the raised deck.
            .. Tanked(EngineTier.Heavy, ("Stbd tank", new Vector3(-12, -4, -35), Top.At(-12, -35), Top.Beside(-1, -35)),
                ("Port tank", new Vector3(12, -4, -35), Top.At(12, -35), Top.Beside(1, -39.2f))),
            Armoured("dogfish", Top.At(0, 20), Top.Beside(1, 20), 2000, 5000) with
            {
                // The plates shut the gate, its doors drawn with them, and close the four lookouts' tubs, the seats after the helmsman's.
                Fit = (d, kit) => kit.Id != Components.ArmourPlates.Id ? d : d with
                {
                    Parts = [.. d.Parts.Where(p => p.Mesh != Doors)],
                    Seats = [.. d.Seats.Select((s, i) => i is >= 1 and <= 4 ? s with { Secured = true } : s)],
                },
            },
            Thrustered(Components.ThrusterSize.Medium, new Vector3(0, -3.4f, 74), Top.At(0, 88), Top.Beside(-1, 88), false) with
            {
                // The tunnels as drawn (art/vehicles/dogfish/build.py's TUNNELS), short of the raked ends.
                Fit = (d, _) => d.Hull is { Thrusters: { } tunnels } hull
                    ? d with { Hull = hull with { Thrusters = tunnels with { Bow = new Vector3(0, -3.4f, 74), Stern = new Vector3(0, -3.4f, -74) } } }
                    : d,
            },
        ];
    }

    /// <summary>
    /// A deck's kit beside the armour <paramref name="installed"/>: with plates its gunners stand behind shields bolted to their stands
    /// (art/vehicles/dogfish/kits.py's shields), out of reach.
    /// </summary>
    static ComponentDefinition Shielded(ComponentDefinition kit, IReadOnlyDictionary<string, ComponentDefinition> installed) =>
        kit is { Weapons.Count: > 0, Parts: [var stands, ..] } && installed.GetValueOrDefault("armour")?.Id == Components.ArmourPlates.Id
            ? kit with
            {
                Parts = [stands, stands with { Mesh = $"madbeep_dogfish_{(kit.Id == Components.TripleGunDeck.Id ? "aft" : "fore")}_shields.mesh" }],
                Seats = [.. kit.Seats.Select(s => s with { Secured = true })],
            }
            : kit;

    /// <summary>
    /// The Dogfish's templates: a V16 diesel for the upgraded fit, the V20 diesel fully tuned on the fast propeller with high-performance
    /// side thrusters for the top one; and its decks for a role, each under armor plates: the crew cabin with the deck benches, the deck cargo with them on the
    /// long-range tanks, both gun decks armed (three harpoon mkII's and two double-barrel ones on the V20 diesel with a generator), and
    /// balanced: the deck cargo aft and the twin gun deck forward (two double-barrel harpoons its V16 powers).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition dogfish) =>
    [
        Template(dogfish, Upgraded, UpgradedFit(dogfish)),
        Template(dogfish, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), ("screw", Components.LargeFastScrew), .. Tanks(dogfish, true),
            ("armour", Components.ArmourPlates), ("thrusters", Components.MediumHighPerformanceThrusters),
        ]),
        Template(dogfish, "transport", [.. UpgradedFit(dogfish), ("armour", Components.ArmourPlates), ("aft", Components.CrewCabin), ("fore", Components.DeckBenches)]),
        Template(dogfish, "cargo",
            [.. UpgradedFit(dogfish), .. Tanks(dogfish, true), ("armour", Components.ArmourPlates), ("aft", Components.DeckCargo), ("fore", Components.DeckBenches)]),
        Template(dogfish, "attack",
        [
            .. UpgradedFit(dogfish), .. Tanks(dogfish, true), ("armour", Components.ArmourPlates),
            .. Engine("engine", Components.V20Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection, EngineUpgrades.HeavyGenerator),
            ("aft", Components.TripleGunDeck), .. Armed("aft", Components.HarpoonTurretMk2, Components.HarpoonTurretMk2, Components.HarpoonTurretMk2),
            ("fore", Components.TwinGunDeck), .. Armed("fore", Components.DoubleHarpoonTurret, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(14) },
        Template(dogfish, "balanced",
        [
            .. UpgradedFit(dogfish), .. Tanks(dogfish, true), ("armour", Components.ArmourPlates), ("aft", Components.DeckCargo),
            ("fore", Components.TwinGunDeck), .. Armed("fore", Components.DoubleHarpoonTurret, Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(6) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition dogfish) =>
        [.. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Tanks(dogfish, false), ("armour", Components.ScrapPlates)];
}
