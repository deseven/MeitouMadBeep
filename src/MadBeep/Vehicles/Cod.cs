using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Cod
{
    public static VehicleEntry Entry => new(CodId, "Cod", Top, Chassis, Templates)
    {
        Own = new("Cod: components", Components.CodBenches, Components.CodRacks, Components.CodGunTub),
    };

    static readonly TopView Top = new(28, 136, 480);

    /// <summary>
    /// The Cod: a 9 m plank sampan, a common workhorse patched with what wrecks gave (its physics box 24 by 8 by 90), floating 35 cm deep. The
    /// helmsman sits on the stern deck's edge with the tiller of a long-tail in their hands (a light engine on a post, a long shaft over the
    /// transom), two more on a thwart under a hide over a wreck's hoops; a 5 by 5 inventory without stacking, a lantern under the stem's hook
    /// and a grapnel's geared winch at the bow; the floor between the shelter and the bow deck takes a bay's kit (art/vehicles/cod/build.py makes its
    /// meshes). A 1467 kg hull that needs an engine and a screw (<see cref="Slots"/>: its stock thumper single and screw and tank make it
    /// 1709 kg, 15 kW, about 15 km/h).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(24, 8, 90),
        Mass = 1467,
        // Its crew and a load of goods: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 800,
        Health = 900,
        CentreOfMass = new Vector3(0, -2, -3),
        Power = VehiclePower.Engine(0),
        // A full, heavy hull: the thumper single pushes it to about 15 km/h, a little past its hull speed.
        Hull = new WaterHull
        {
            Draft = 3.5f, SideDrag = 30, TurnRate = 0.55f,
            Form = new HullForm { Deadrise = 0.1f, Entrance = 0.35f, BowRise = 0.5f, Transom = 0.8f },
            // A grapnel on a rope from a geared winch on the bow deck, stowed in a roller on the bow's port side (art/vehicles/cod/build.py): its
            // rope reaches a river's or a shore's bed some 29 m under the water.
            Anchors = BoatAnchor(1.4f, 300, new AnchorPlace(new Vector3(3, 11.62f, 45.85f))
            {
                Stowed = new Vector3(3, 11.93f, 42.9f), StowedRotation = new Quaternion(-0.6691f, 0, 0, 0.7431f),
            }),
        },
        Braking = 3,
        // The long-tail swings whole on its post with the helm (art/vehicles/cod/build.py's PIVOT), its engine and its screw with it (Slots).
        Parts = [new VehiclePart("madbeep_cod_body.mesh"), Rudder("madbeep_cod_tail.mesh", Pivot, Swing, Tail)],
        // Everyone's feet on the floor (y 0.6), the seats' tops 4.5 over it: the stern deck's edge (its middle at z -29.5) and the thwart
        // under the hide (z -12); the sitting clip's hips are 1.5 ahead of the feet.
        Seats =
        [
            new SeatDefinition(new Vector3(0, 0.6f, -31)) { Clip = Poses.Drive, Name = "Helmsman", Driver = true, Side = 1, Secured = false },
            new SeatDefinition(new Vector3(-4.5f, 0.6f, -13.5f)) { Clip = Poses.Sit, Name = "Thwart right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.5f, 0.6f, -13.5f)) { Clip = Poses.Sit, Name = "Thwart left", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lantern under the stem's hook (art/vehicles/cod/build.py).
        Lights = [Lantern(new Vector3(0, 13.2f, 43))],
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        // The engine's middle.
        WreckFire = Pivot + new Vector3(0, 3, 0),
        WreckFireSize = 12,
        Slots = Slots(),
    };

    /// <summary>
    /// The top of the long-tail's bed over its post and its screw's hub (art/vehicles/cod/build.py's PIVOT and SCREW), how far its shaft dips aft
    /// (SHAFT_RAKE), how fast its helmsman swings it (degrees a second) and the share of the rudder's angle it swings by (its TAIL_SHARE:
    /// no more than lets its tiller pass the helmsman hard over).
    /// </summary>
    static readonly Vector3 Pivot = new(0, 8.95f, -40), Screw = new(0, -3.12f, -64.16f);
    const float Rake = 35.58f * MathF.PI / 180, Swing = 60, Tail = 0.35f;

    /// <summary>
    /// How each light engine stands on the long-tail's bed: how far along it from the bay's mount, so that its driving end meets the gearbox behind
    /// it (art/vehicles/cod/build.py's GEARBOX); whether it is turned round for that (the aero engines drive from their front, the propeller's flange);
    /// where along the bed the lugs on its case need bearers, for one without feet; and its exhausts' ends in its own space (art/parts/engines/enginekit.py's
    /// outlets).
    /// </summary>
    static readonly Dictionary<string, (float Along, bool Turned, float? Bearers, Vector3[] Exhausts)> Engines = new()
    {
        [Components.RattlerSingle.Id] = (-0.6f, false, null, [new(0.7f, 0.75f, -2.6f)]),
        [Components.TwoStrokeTwin.Id] = (-0.6f, false, null, [new(-1.92f, 0.75f, -2.6f), new(1.92f, 0.75f, -2.6f)]),
        [Components.FlatTwin.Id] = (0.85f, false, null, [new(-2.6f, 0.45f, -2.6f), new(2.6f, 0.45f, -2.6f)]),
        [Components.ThumperSingle.Id] = (0, false, null, [new(2, 6.55f, 3.2f)]),
        [Components.InlineFour.Id] = (-0.25f, false, null, [new(-1.5f, 0.5f, -2.95f)]),
        [Components.FlatFour.Id] = (-0.55f, true, 1.96f, [new(-3.7f, 0.75f, -1.3f), new(3.7f, 0.75f, -0.5f)]),
        [Components.Six.Id] = (0.28f, true, 3.6f, [new(-3.7f, 0.75f, -1.3f), new(3.7f, 0.75f, -0.5f)]),
    };

    /// <summary>
    /// <paramref name="engine"/> on the long-tail's bed as it is, swung with it (the bay's mount is the pivot).
    /// </summary>
    static ComponentDefinition OnBed(ComponentDefinition engine) =>
        engine.Mesh is { } mesh && Engines.TryGetValue(engine.Id, out var stand)
            ? engine with
            {
                Parts =
                [
                    new VehiclePart(mesh)
                    {
                        Offset = new Vector3(0, 0, stand.Along), Rotation = Turn(stand.Turned), Motion = Helm(Vector3.Zero, Swing, Tail),
                    },
                    .. stand.Bearers is { } bearers
                        ? [new VehiclePart("madbeep_cod_bearers.mesh") { Offset = new Vector3(0, 0, bearers), Motion = Helm(Vector3.Zero, Swing, Tail) }]
                        : Array.Empty<VehiclePart>(),
                ],
            }
            : engine;

    static Quaternion Turn(bool turned) => turned ? Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI) : Quaternion.Identity;

    /// <summary>
    /// The Cod smoking where <paramref name="engine"/>'s own exhausts end on the bed: the hot-bulb single's stack straight up, the others' stubs low
    /// and aft.
    /// </summary>
    static VehicleDefinition Smoking(VehicleDefinition cod, ComponentDefinition engine) =>
        Engines.TryGetValue(engine.Id, out var stand)
            ? cod with
            {
                Exhausts = [.. stand.Exhausts.Select(end => new ExhaustPipe(Pivot + new Vector3(0, 0, stand.Along) + Vector3.Transform(end, Turn(stand.Turned)),
                    end.Y > 3 ? Vector3.UnitY : new Vector3(0, 0.3f, -1)))],
            }
            : cod;

    /// <summary>
    /// The Cod's slots: its engine (the light bay, open: every engine shows as it is on the long-tail's bed) and its screw, both needed,
    /// and the floor between its shelter and its bow deck (art/vehicles/cod/build.py): two thwarts for four (their middles at z 15 and 23), cargo
    /// under a net, or any gun on a pedestal with its gunner on a stool ahead of it; and armour up to plates.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.ThumperSingle,
            Mount = Pivot, Point = Top.At(0, -38), Box = Top.Beside(-1, -36),
            Adapt = OnBed, Fit = (d, engine) => Voiced(Smoking(d, engine), 0, 1500),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The screw's hub on the long shaft's end, dipping as it does (art/vehicles/cod/build.py's SCREW and SHAFT_RAKE), the item drawn there
            // turning and swung with the long-tail.
            Mount = Screw, Point = Top.At(0, -63), Box = Top.Beside(-1, -58),
            Adapt = Screwed(1.5f, 0, Helm(Pivot - Screw, Swing, Tail), Rake),
        },
        new SlotDefinition("bow")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, 19), Box = Top.Beside(-1, 19),
            Adapt = Fitted(
                (Components.CodBenches, [new("madbeep_cod_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-4, 0.6f, 13.5f)) { Clip = Poses.Sit, Name = "Row 1 right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(4, 0.6f, 13.5f)) { Clip = Poses.Sit, Name = "Row 1 left", Side = 1, Secured = false },
                    new SeatDefinition(new Vector3(-4, 0.6f, 21.5f)) { Clip = Poses.SitTucked, Name = "Row 2 right", Side = -1, Secured = false },
                    new SeatDefinition(new Vector3(4, 0.6f, 21.5f)) { Clip = Poses.SitTucked, Name = "Row 2 left", Side = 1, Secured = false },
                ]),
                (Components.CodRacks, [new("madbeep_cod_cargo.mesh")], null),
                // The gun's foot on the pedestal's head, 3.5 behind and 8.3 over the gunner's feet, as far ahead as every gun needs
                // to turn clear of the shelter's bare hoop.
                (Components.CodGunTub, [new("madbeep_cod_turret.mesh")],
                [
                    Manning(new SeatDefinition(new Vector3(0, 0.6f, 23.4f)) { Name = "Gunner", Secured = false }, new Vector3(0, 8.9f, 19.9f), 0),
                ])),
        },
        // Slung outside the left quarter (art/vehicles/cod/build.py's TANK).
        .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(10.05f, 3.5f, -35.4f), Top.At(10.05f, -35.4f), Top.Beside(1, -36))),
        Armoured("cod", Top.At(0, -15), Top.Beside(1, -15), 120, 250) with
        {
            // The armor plates' screens and breastwork close the shelter round its thwart; the helmsman and the bay stay open.
            Fit = (d, kit) => kit.Id == Components.ArmourPlates.Id
                ? d with { Seats = [.. d.Seats.Select(s => s.Name is "Thwart right" or "Thwart left" ? s with { Secured = true } : s)] }
                : d,
        },
    ];

    /// <summary>
    /// The Cod's templates: a four for the upgraded fit, the six fully tuned on the fast propeller for the top one; its thwarts and cargo
    /// net on the upgraded fit (the net with the long-range tank and the tug propeller, which turns a laden hull better), and a gunboat: a
    /// double-barrel harpoon on the pedestal, the six fully tuned (its generator powers the harpoon), under armor plates.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition cod) =>
    [
        Template(cod, Upgraded, UpgradedFit(cod)),
        Template(cod, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(cod, true),
            ("armour", Components.ArmourPlates),
        ]),
        Template(cod, "transport", [.. UpgradedFit(cod), ("bow", Components.CodBenches)]),
        Template(cod, "cargo", [.. UpgradedFit(cod), .. Tanks(cod, true), ("screw", Components.TugScrew), ("bow", Components.CodRacks)]),
        Template(cod, "attack",
        [
            .. UpgradedFit(cod), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("armour", Components.ArmourPlates),
            ("bow", Components.CodGunTub), .. Armed("bow", Components.DoubleHarpoonTurret),
        ]) with { Cargo = Heavies(4) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition cod) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(cod, false), ("armour", Components.ScrapPlates)];
}
