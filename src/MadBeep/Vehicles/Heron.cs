using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Heron
{
    public static VehicleEntry Entry => new(HeronId, "Heron", Top, Chassis, Templates)
    {
        Own = new("Heron: components", Components.HeronBenches, Components.HeronRacks, Components.HeronGunTub),
    };

    static readonly TopView Top = new(31, 141, 480);

    /// <summary>
    /// The Heron: the swamp fishers' own boat, long and low (its physics box 22 by 8 by 96), hewn strakes lapped and pegged, floating 35 cm
    /// deep; a wading bird's skull on its crooked stem holds the one lantern in its beak. The helmsman sits on the stern deck's edge by the
    /// tiller of the long-tail, a bare engine on a cradle on a post, its shaft out through the forked stern timber; two more on a thwart, all
    /// under one roof of hides, rolled up on the left; the net and the catch dry on a rack along the right side. The floor between the roof and
    /// the bow deck takes a bay's kit (art/vehicles/heron/build.py makes its meshes). It needs an engine and a screw (<see cref="Slots"/>).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(22, 8, 96),
        // Hewn strakes on grown ribs, a hide roof: 1500 kg with its stock parts.
        Mass = 1258,
        // Its crew and a load of goods: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 800,
        Health = 750,
        CentreOfMass = new Vector3(0, -2, -3),
        Power = VehiclePower.Engine(0),
        // A slender hull, four and a half times as long as it is wide: its bow drawn in over a third of its length and swept up, its bottom nearly
        // flat amidships, its strakes closing again on a stern timber two thirds as wide as the boat.
        Hull = new WaterHull
        {
            Draft = 3.5f, SideDrag = 30, TurnRate = 0.55f,
            Form = new HullForm
            {
                Deadrise = 0.1f, Entrance = 0.36f, BowRise = 0.55f, Transom = 0.65f,
                Sheer = [new(-48, 8.4f), new(-20, 5.8f), new(0, 5.2f), new(25, 6.8f), new(40, 10.2f), new(48, 12.2f)],
            },
            // A grapnel on a rope from a log windlass on the bow deck, stowed with its tines hooked over the left rail (art/vehicles/heron/build.py): its
            // rope reaches a river's or a shore's bed some 29 m under the water.
            Anchors = BoatAnchor(1.4f, 300, new AnchorPlace(new Vector3(6.66f, 10.54f, 36.6f))
            {
                Stowed = new Vector3(3.1f, 11.1f, 36.6f), StowedRotation = new Quaternion(0, 0, 0.6494f, 0.7604f),
            }),
        },
        Braking = 3,
        // The long-tail swings whole on its post with the helm (art/vehicles/heron/build.py's PIVOT), its engine and its screw with it (Slots).
        Parts = [new VehiclePart("madbeep_heron_body.mesh"), Rudder("madbeep_heron_tail.mesh", Pivot, Swing, Tail)],
        // Everyone's feet on the floor (y 0.6), the seats' tops 4.5 over it: the stern deck's edge left of the tiller (its middle at z -30) and
        // the thwart (z -12), both under the roof; the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(4.2f, 0.6f, -31.5f)) { Clip = Poses.Sit, Name = "Helmsman", Driver = true, Side = 1, Secured = false },
            new SeatDefinition(new Vector3(-4.5f, 0.6f, -13.5f)) { Clip = Poses.Sit, Name = "Thwart right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.5f, 0.6f, -13.5f)) { Clip = Poses.Sit, Name = "Thwart left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern hung from the skull's beak (art/vehicles/heron/build.py).
        Lights = [Lantern(new Vector3(0, 11.3f, 58.5f))],
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        // The engine's head.
        WreckFire = new Vector3(0, 13, -41),
        WreckFireSize = 12,
        Slots = Slots(),
    };

    /// <summary>
    /// The long-tail's post, where its engine stands on it and its screw's hub (art/vehicles/heron/build.py's PIVOT, ENGINE and SCREW), how fast its
    /// helmsman swings it (degrees a second) and the share of the rudder's angle it swings by: 21 degrees each way, as far as the shaft has room
    /// between the stern fork's arms and the tiller in front of the helmsman.
    /// </summary>
    static readonly Vector3 Pivot = new(0, 7.2f, -41), Engine = new(0, 8.3f, -41), Screw = new(0, -3.12f, -66.76f);
    const float Swing = 60, Tail = 0.6f;

    /// <summary>
    /// How what stands on the cradle, the engine slot's mount, swings with the long-tail.
    /// </summary>
    static readonly PartMotion Cradle = Helm(Pivot - Engine, Swing, Tail);

    /// <summary>
    /// The light engines on the long-tail's cradle: how far ahead of its middle each stands for its shaft's end to meet the drive's coupling
    /// (the aero engines drive from their front, so they stand turned round), where the bearers for one without feet stand, at its lugs
    /// (madbeep_heron_bearers.mesh), and where its own exhausts end, in its mesh's space.
    /// </summary>
    static readonly Dictionary<string, (float Along, bool Turned, float? Bearers, Vector3[] Exhausts)> Engines = new()
    {
        [Components.RattlerSingle.Id] = (0, false, null, [new(0.7f, 0.75f, -2.6f)]),
        [Components.TwoStrokeTwin.Id] = (0, false, null, [new(-1.92f, 0.75f, -2.6f), new(1.92f, 0.75f, -2.6f)]),
        [Components.FlatTwin.Id] = (0.35f, false, null, [new(-2.6f, 0.45f, -2.6f), new(2.6f, 0.45f, -2.6f)]),
        [Components.ThumperSingle.Id] = (0, false, null, [new(2, 6.55f, 3.2f)]),
        [Components.InlineFour.Id] = (0, false, null, [new(-1.5f, 0.5f, -2.95f)]),
        [Components.FlatFour.Id] = (0, true, 2.5f, [new(-3.7f, 0.75f, -1.3f), new(3.7f, 0.75f, -0.5f)]),
        [Components.Six.Id] = (0, true, 3.33f, [new(-3.7f, 0.75f, -1.3f), new(3.7f, 0.75f, -0.5f)]),
    };

    static Quaternion Turn(bool turned) => turned ? Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI) : Quaternion.Identity;

    /// <summary>
    /// <paramref name="engine"/> bare on the long-tail's cradle, swung with it.
    /// </summary>
    static ComponentDefinition OnCradle(ComponentDefinition engine) =>
        engine.Mesh is { } mesh && Engines.TryGetValue(engine.Id, out var stand)
            ? engine with
            {
                Parts =
                [
                    new VehiclePart(mesh) { Offset = new Vector3(0, 0, stand.Along), Rotation = Turn(stand.Turned), Motion = Cradle },
                    .. stand.Bearers is { } lugs
                        ? [new VehiclePart("madbeep_heron_bearers.mesh") { Offset = new Vector3(0, 0, lugs), Motion = Cradle }]
                        : Array.Empty<VehiclePart>(),
                ],
            }
            : engine;

    /// <summary>
    /// The Heron smoking where <paramref name="engine"/>'s own exhausts end: the thumper single's stack straight up, the others' stubs low and aft.
    /// </summary>
    static VehicleDefinition Smoking(VehicleDefinition heron, ComponentDefinition engine) =>
        Engines.TryGetValue(engine.Id, out var stand)
            ? heron with
            {
                Exhausts = [.. stand.Exhausts.Select(end => new ExhaustPipe(
                    Engine + new Vector3(0, 0, stand.Along) + Vector3.Transform(end, Turn(stand.Turned)),
                    end.Y > 3 ? Vector3.UnitY : new Vector3(0, 0.3f, -1)))],
            }
            : heron;

    /// <summary>
    /// The Heron's slots: its engine (the light bay, the engine itself bare on the long-tail's cradle) and its screw, both needed,
    /// and the floor between its roof and its bow deck (art/vehicles/heron/build.py): two thwarts for four (their middles at z 15 and 23),
    /// goods under a net, or any gun on a forked trunk, its gunner on a thwart behind it; and armour up to plates.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.ThumperSingle,
            Mount = Engine, Point = Top.At(0, -41), Box = Top.Beside(1, -41),
            Adapt = OnCradle, Fit = (d, engine) => Voiced(Smoking(d, engine), 0, 1500),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The screw's hub on the long shaft's end, dipping as it does (art/vehicles/heron/build.py's SCREW and SHAFT_RAKE), the item drawn there
            // turning and swung with the long-tail.
            Mount = Screw, Point = Top.At(0, -52), Box = Top.Beside(-1, -50),
            Adapt = Screwed(1.5f, 0, Helm(Pivot - Screw, Swing, Tail), 35.69f * MathF.PI / 180),
        },
        new SlotDefinition("bow")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, 19), Box = Top.Beside(-1, 19),
            Adapt = Fitted(
                (Components.HeronBenches, [new("madbeep_heron_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-4, 0.6f, 13.5f)) { Clip = Poses.Sit, Name = "Row 1 right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(4, 0.6f, 13.5f)) { Clip = Poses.Sit, Name = "Row 1 left", Side = 1, Secured = false },
                    new SeatDefinition(new Vector3(-4, 0.6f, 21.5f)) { Clip = Poses.SitTucked, Name = "Row 2 right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(4, 0.6f, 21.5f)) { Clip = Poses.SitTucked, Name = "Row 2 left", Side = 1, Secured = false },
                ]),
                (Components.HeronRacks, [new("madbeep_heron_cargo.mesh")], null),
                // The gun's foot on the post's plate, as far ahead as the machine gun needs to turn clear of the roof's edge; its gunner on a thwart
                // behind it (its middle at z 17), to the left of the gun: they sit out of its barrel's way but where it points back over them.
                (Components.HeronGunTub, [new("madbeep_heron_turret.mesh")],
                [
                    Manning(new SeatDefinition(new Vector3(4.9f, 0.6f, 15.5f)) { Clip = Poses.Sit, Name = "Gunner", Side = 1, Secured = false },
                        new Vector3(0, 8.9f, 21.5f), 0),
                ])),
        },
        // Under the stern deck, its filler on the deck to the right of the helmsman.
        .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(-5.6f, 2, -33.4f), Top.At(-5.6f, -33.4f), Top.Beside(-1, -28.1f))),
        // Plates wall in everyone under the roof; their breastworks along the bay and the gun itself cover its gunner, but not the four on the
        // thwarts there.
        Armoured("heron", Top.At(0, -15), Top.Beside(1, -15), 120, 250) with
        {
            Fit = (d, kit) => kit.Id == Components.ArmourPlates.Id
                ? d with
                {
                    Seats = [.. d.Seats.Select(s =>
                        s.Name is "Helmsman" or "Thwart right" or "Thwart left" or "Gunner" ? s with { Secured = true } : s)],
                }
                : d,
        },
    ];

    /// <summary>
    /// The Heron's templates: a four for the upgraded fit, the six fully tuned on the fast propeller for the top one; its thwarts and cargo
    /// net on the upgraded fit (the net with the long-range tank and the tug propeller, which turns a laden hull better), and a gunboat: a
    /// double-barrel harpoon on the pedestal, the six fully tuned (its generator powers the harpoon), under armor plates.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition heron) =>
    [
        Template(heron, Upgraded, UpgradedFit(heron)),
        Template(heron, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(heron, true),
            ("armour", Components.ArmourPlates),
        ]),
        Template(heron, "transport", [.. UpgradedFit(heron), ("bow", Components.HeronBenches)]),
        Template(heron, "cargo", [.. UpgradedFit(heron), .. Tanks(heron, true), ("screw", Components.TugScrew), ("bow", Components.HeronRacks)]),
        Template(heron, "attack",
        [
            .. UpgradedFit(heron), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("armour", Components.ArmourPlates),
            ("bow", Components.HeronGunTub), .. Armed("bow", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition heron) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(heron, false), ("armour", Components.ScrapPlates)];
}
