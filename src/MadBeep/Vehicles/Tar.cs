using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Tar
{
    public static VehicleEntry Entry => new(TarId, "Tar", Top, Chassis, Templates)
    {
        Own = new("Tar: components", Components.TarBenches, Components.TarRacks),
    };

    static readonly TopView Top = new(30, 138, 480);

    /// <summary>
    /// The Tar: a 9.4 m cargo boat of the hives, broad and slow (its physics box 28 by 9 by 94), floating 40 cm deep: a tarred skin drawn over ribs
    /// and laced to a stem. Its open hold takes two loads, one behind the other; two sit behind them under a hood of hide, and the helmsman on the
    /// stern's raised floor before the motor, the tiller round their side. Its own stores, four times what other boats hold, stand along the ribs and
    /// hang at the stern. A grapnel hangs from a yard across the bow, a lantern from its horn (art/vehicles/tar/build.py makes its meshes). A 1955 kg hull that
    /// needs an engine and a screw (<see cref="Slots"/>: its stock thumper single, screw and tank make it 2.2 t).
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(28, 9, 94),
        Mass = 1955,
        // Its crew and two loads: the floor (y 0.6) stays over the water with a full boat.
        DesignLoad = 1500,
        Health = 1000,
        CentreOfMass = new Vector3(0, -2.2f, -2),
        Power = VehiclePower.Engine(0),
        // A tub of a hull: full to its ends, so it carries much and is slow with any engine.
        Hull = new WaterHull
        {
            Draft = 4, SideDrag = 30, TurnRate = 0.5f,
            Form = new HullForm { Deadrise = 0.05f, Entrance = 0.4f, BowRise = 0.5f, Transom = 0.75f },
            // A grapnel hanging straight down by its rope from the yard on the bow's right side (art/vehicles/tar/build.py's GRAPNEL): its rope reaches a
            // river's or a shore's bed some 29 m under the water.
            Anchors = BoatAnchor(1.4f, 300, new AnchorPlace(new Vector3(-11.5f, 7.8f, 27.6f)) { Stowed = new Vector3(-11.5f, 8, 27.6f) }),
        },
        Braking = 3,
        // The motor swings whole on its stump with the helm: the cradle with its shaft and tiller (art/vehicles/tar/build.py's PIVOT), the engine and the
        // screw with it (Slots).
        Parts = [new VehiclePart("madbeep_tar_body.mesh"), Rudder("madbeep_tar_tail.mesh", Pivot, Swing, Tail)],
        // The helmsman on the stern's raised floor, looking over the two under the hood (art/vehicles/tar/build.py's HELM and THWART_Z).
        Seats =
        [
            new SeatDefinition(new Vector3(0, 3.2f, -34.2f)) { Clip = Poses.Drive, Name = "Helmsman", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(-4.5f, 0.6f, -20.6f)) { Clip = Poses.Sit, Name = "Thwart right", Side = -1, Secured = false },
            new SeatDefinition(new Vector3(4.5f, 0.6f, -20.6f)) { Clip = Poses.Sit, Name = "Thwart left", Side = 1, Secured = false },
        ],
        // The jars and bundles along its ribs, at its stern and in the net outside it.
        Inventory = new InventoryDefinition(10, 10) { Stacks = false },
        // The lantern under the end of the bow horn's bough (art/vehicles/tar/build.py's LAMP).
        Lights = [Lantern(new Vector3(-0.9f, 17.4f, 45.7f))],
        // A work boat's horn: one low note.
        Horn = new HornDefinition { Pitch = 260, Interval = 1, Harmonics = 10, Reach = 2000 },
        Exhausts = Pipes(Components.ThumperSingle),
        // The engine's head.
        WreckFire = new Vector3(0, 14.8f, -42),
        WreckFireSize = 12,
        Slots = Slots(),
    };

    /// <summary>
    /// The pin the motor's cradle turns on, the middle of an engine's underside on it and the screw's hub (art/vehicles/tar/build.py's PIVOT, MOTOR and
    /// SCREW), how fast the helmsman swings them (degrees a second) and the share of the rudder's angle they swing by: 12 degrees each way at the
    /// most, as far as the tiller's grip stays before its helmsman's hands.
    /// </summary>
    static readonly Vector3 Pivot = new(0, 8.4f, -44), Motor = new(0, 10.7f, -42.5f), Screw = new(0, -3.1f, -66);
    const float Swing = 40, Tail = 0.34f;

    /// <summary>Where the pipes of each light engine end as it stands on the cradle, and which way they blow.</summary>
    static ExhaustPipe[] Pipes(ComponentDefinition engine)
    {
        Vector3 at = Motor, aft = new(0, 0.3f, -1), aside = new(1, 0.25f, -0.6f);
        return engine.Id == Components.ThumperSingle.Id ? [new ExhaustPipe(at + new Vector3(2, 6.6f, 3.2f), new Vector3(0, 1, -0.75f))]
            : engine.Id == Components.RattlerSingle.Id ? [new ExhaustPipe(at + new Vector3(0.7f, 0.8f, -2.7f), aft)]
            : engine.Id == Components.InlineFour.Id ? [new ExhaustPipe(at + new Vector3(-1.5f, 0.6f, -3), aft)]
            : engine.Id == Components.TwoStrokeTwin.Id ? Pair(1.9f, at.Y + 0.8f, at.Z - 2.7f, aft)
            : engine.Id == Components.FlatTwin.Id ? Pair(2.6f, at.Y + 0.5f, at.Z - 2.7f, aft)
            : Pair(3.8f, at.Y + 0.8f, at.Z - 0.9f, aside);
    }

    /// <summary>The names of the seats on the thwarts of the bay ahead and of the one behind it, the hind row of each first.</summary>
    static readonly string[] FrontNames = ["Row 2 right", "Row 2 left", "Row 1 right", "Row 1 left"];
    static readonly string[] RearNames = ["Row 4 right", "Row 4 left", "Row 3 right", "Row 3 left"];

    /// <summary>
    /// The Tar's slots: its engine (the light bay) and its screw, both needed and both swung by the helm; two bays, one behind the other in the hold,
    /// each for two thwarts with four on them or for cargo under a net; and scrap armour.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        // Empty, some of the boat's own stores stand along the ribs of a bay. load: the middle of its net, clear of the feet behind it.
        static SlotDefinition Bay(string id, string name, float z, float load, string[] seats)
        {
            SeatDefinition Seat(int i, float x, float dz, string clip) =>
                new(new Vector3(x, 0.6f, z + dz)) { Clip = clip, Name = seats[i], Side = MathF.Sign(x), Secured = false };
            return new SlotDefinition(id)
            {
                Name = name, Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, z), Box = Top.Beside(-1, z),
                Adapt = Fitted(
                    (Components.TarBenches, [new VehiclePart("madbeep_tar_seats.mesh") { Offset = new Vector3(0, 0, z) }],
                        [Seat(0, -4, -5.5f, Poses.Sit), Seat(1, 4, -5.5f, Poses.Sit), Seat(2, -4, 2.5f, Poses.SitTucked), Seat(3, 4, 2.5f, Poses.SitTucked)]),
                    (Components.TarRacks, [new VehiclePart("madbeep_tar_cargo.mesh") { Offset = new Vector3(0, 0, load) }], null)),
                Empty = d => d with { Parts = [.. d.Parts, new VehiclePart($"madbeep_tar_stores_{id}.mesh")] },
            };
        }

        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Light) with
            {
                Required = true, Stock = Components.ThumperSingle,
                // Any light engine stands as it is on the cradle's two boughs and swings with it.
                Mount = Motor, Point = Top.At(0, -42), Box = Top.Beside(1, -42),
                Adapt = engine => engine with { Parts = [new VehiclePart(engine.Mesh!) { Motion = Helm(Pivot - Motor, Swing, Tail) }] },
                Fit = (d, engine) => Voiced(d, 0, 1500) with { Exhausts = Pipes(engine) },
            },
            new SlotDefinition("screw")
            {
                Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
                // The screw's hub on the long shaft's end, dipping as it does (art/vehicles/tar/build.py's SCREW), the item drawn there
                // turning and swung with the long-tail.
                Mount = Screw, Point = Top.At(0, -65), Box = Top.Beside(1, -62),
                Adapt = Screwed(1.5f, 0, Helm(Pivot - Screw, Swing, Tail), 37.6f * MathF.PI / 180),
            },
            Bay("bow", "Front bay", 12.5f, 13, FrontNames),
            Bay("waist", "Rear bay", -7.2f, -4.6f, RearNames),
            // Under the stern's floor, its filler in the skin behind it.
            .. Tanked(EngineTier.Medium, ("Fuel tank", new Vector3(-4, 1.6f, -35), Top.At(-4, -35), Top.Beside(-1, -35))),
            Armoured("tar", Top.At(12, -1), Top.Beside(1, -1), 120),
        ];
    }

    /// <summary>
    /// The Tar's templates: a four for the upgraded fit, the six fully tuned on the fast propeller for the top one; and on the upgraded fit thwarts for
    /// eight, or two nets of cargo with the long-range tank and the tug propeller, which turns a laden hull better.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition tar) =>
    [
        Template(tar, Upgraded, UpgradedFit(tar)),
        Template(tar, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(tar, true),
            ("armour", Components.ScrapPlates),
        ]),
        Template(tar, "transport", [.. UpgradedFit(tar), ("bow", Components.TarBenches), ("waist", Components.TarBenches)]),
        Template(tar, "cargo", [.. UpgradedFit(tar), .. Tanks(tar, true), ("screw", Components.TugScrew), ("bow", Components.TarRacks), ("waist", Components.TarRacks)]),
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition tar) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(tar, false), ("armour", Components.ScrapPlates)];
}
