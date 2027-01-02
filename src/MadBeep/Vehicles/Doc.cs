using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Doc
{
    public static VehicleEntry Entry => new(DocId, "Doc", Top, Chassis, Templates)
    {
        Own = new("Doc: components", Components.DocBenches, Components.DocCrates, Components.DocGunTub),
    };

    static readonly TopView Top = new(24, 72, 480);

    /// <summary>
    /// The Doc: a plank dock on two old bodies, a white tank and a rusty length of ribs, with open water between them (its physics box 22 by
    /// 8.7 by 55): a small workboat, heavy and tough for its size and slow, floating 26 cm deep. Two on a bench behind a windbreak, the
    /// helmsman at a wheel, a 5 by 5 inventory without stacking, a lamp, a grapnel on the ribbed body's nose, the motor on its bracket between
    /// the tails; the clear deck ahead takes a bay's kit (art/vehicles/doc/build.py makes its meshes). An 823 kg hull that needs an engine and a screw
    /// (<see cref="Slots"/>: with the stock twin 2-stroke, screw and tank it is 900 kg, 16 kW, about 22 km/h); without either it only floats.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Water,
        Size = new Vector3(22, 8.7f, 55),
        Mass = 823,
        // Two aboard and a bay's kit with its people.
        DesignLoad = 400,
        Health = 700,
        // Over the middle of what its two bodies displace (Form), which are alike in that: it lies level.
        CentreOfMass = new Vector3(0, -1, -1.4f),
        Power = VehiclePower.Engine(0),
        Hull = new WaterHull
        {
            // Two long bodies set wide apart: steady and dead straight on its course, slow to turn.
            Draft = 2.6f, SideDrag = 32, TurnRate = 0.6f,
            Form = Form(),
            // A grapnel on a rope from the hand winch on the forward timber, stowed in a roller on the ribbed body's wedge (art/vehicles/doc/build.py):
            // its rope reaches a bed some 24 m under the water: a short line kept it from anchoring even close to a coast.
            Anchors = BoatAnchor(1, 250, new AnchorPlace(new Vector3(-7.55f, 3.77f, 25.55f))
            {
                Stowed = new Vector3(-7.55f, 4.03f, 23.5f), StowedRotation = new Quaternion(-0.6626f, 0, 0, 0.749f),
            }),
        },
        // The least it brakes with, engine off (it drifts down); under power its screw astern does more.
        Braking = 5,
        // The motor's bed and leg swing on their bracket with the helm (art/vehicles/doc/base.py's MOTOR), engine and screw with them (Slots).
        Parts = [new VehiclePart("madbeep_doc_body.mesh"), Rudder("madbeep_doc_motor.mesh", Motor, Swing)],
        // Side by side on the bench, in the open: the windbreak keeps off spray and no more.
        Seats =
        [
            new SeatDefinition(new Vector3(-3.1f, Deck, -13.5f)) { Clip = Poses.Drive, Name = "Driver", Driver = true, Side = -1, Secured = false },
            new SeatDefinition(new Vector3(3.1f, Deck, -13.5f)) { Clip = Poses.Sit, Name = "Passenger", Side = 1, Secured = false },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The lamp at the windbreak's outer corner (art/vehicles/doc/base.py's LAMP).
        Lights = [Lantern(new Vector3(-5.75f, 15.7f, -2.9f))],
        // A small boat's thin horn.
        Horn = new HornDefinition { Pitch = 500, Interval = 1.2f, Harmonics = 5 },
        // The silencer's tail under the motor's bed (art/vehicles/doc/base.py's EXHAUST_END).
        Exhausts = [new ExhaustPipe(new Vector3(-1.5f, 4.9f, -34.2f), new Vector3(0, 1, -1))],
        WreckFire = new Vector3(0, 8.5f, -28.2f),
        WreckFireSize = 8,
        Slots = Slots(),
    };

    /// <summary>
    /// The motor's swivel, the engine's place on its bed and the screw's hub (art/vehicles/doc/base.py's MOTOR, ENGINE and SCREW), and how fast the
    /// wheel swings it (degrees a second).
    /// </summary>
    static readonly Vector3 Motor = new(0, 4.5f, -24.9f), Engine = new(0, 5.5f, -28.2f), Screw = new(0, -5.1f, -30.8f);
    const float Swing = 60;

    /// <summary>
    /// The deck's top (art/vehicles/doc/base.py's FLOOR) and the floor of the gun's pulpit (art/vehicles/doc/fits.py's PULPIT).
    /// </summary>
    const float Deck = 4.35f, Pulpit = 5.6f;

    /// <summary>
    /// How far the benches' riders are turned to the middle (3 degrees), so that two abreast have their feet between the bulwarks.
    /// </summary>
    const float ToeIn = 0.052f;

    /// <summary>
    /// What the water feels: the two bodies as they are drawn, each a closed run of eight-sided rings (art/vehicles/doc/base.py's TANK, and STAGE with
    /// its wedge), and between them nothing, so a wave passes under the deck. At the draught both displace the same.
    /// </summary>
    static HullForm Form()
    {
        List<Vector3> corners = [];
        List<int> triangles = [];

        // Rings (z, half width, bottom, top) round x, their corners on a rounded section (square 2: an ellipse, more: boxier).
        void Body(float x, float square, params (float Z, float Half, float Low, float High)[] rings)
        {
            int first = corners.Count;
            foreach (var (z, half, low, high) in rings)
                for (int i = 0; i < 8; i++)
                {
                    var (sin, cos) = MathF.SinCos((i + 0.5f) * MathF.PI / 4);
                    corners.Add(new Vector3(x + half * Rounded(cos), (low + high) / 2 + (high - low) / 2 * Rounded(sin), z));
                }

            for (int ring = 0; ring < rings.Length - 1; ring++)
                for (int i = 0; i < 8; i++)
                {
                    int a = first + ring * 8 + i, b = first + ring * 8 + (i + 1) % 8;
                    triangles.AddRange([a, b, b + 8, a, b + 8, a + 8]);
                }

            int last = first + (rings.Length - 1) * 8;
            for (int i = 1; i < 7; i++) triangles.AddRange([first, first + i + 1, first + i, last, last + i, last + i + 1]);

            float Rounded(float share) => MathF.CopySign(MathF.Pow(MathF.Abs(share), 2 / square), share);
        }

        Body(7.1f, 2, Round(-27, 1.73f), Round(-25.4f, 1.73f), Round(-22.8f, 3.62f), Round(-16, 3.62f), Round(-9, 3.62f), Round(-2, 3.62f), Round(5, 3.62f),
            Round(12, 3.62f), Round(19, 3.62f), Round(23, 3.52f), Round(25.2f, 2.57f), Round(26.3f, 1.05f));
        Body(-7.55f, 3, (-27.6f, 2, -3.6f, 1), Ribbed(-26.6f), Ribbed(-20), Ribbed(-13), Ribbed(-6), Ribbed(1), Ribbed(8), Ribbed(14), Ribbed(19.4f),
            (22.4f, 1.35f, -3.1f, 1.9f), (24.8f, 0.3f, -1.4f, 2.2f));

        // With a mesh of its own the entrance says only how well it runs: slender bodies, but with bands, ribs and lashings round them.
        return new HullForm { Entrance = 0.3f, Vertices = corners, Triangles = triangles };

        static (float, float, float, float) Round(float z, float radius) => (z, radius, -0.9f - radius, -0.9f + radius);
        static (float, float, float, float) Ribbed(float z) => (z, 2.92f, -4.42f, 1.8f);
    }

    /// <summary>
    /// The Doc's slots: an engine's place on the motor's bed (the light bay, as the Rat's; it needs one, and it stands there as it is and swings
    /// with the leg), its screw, and the clear deck ahead of the crew (art/vehicles/doc/fits.py): two benches, a lashed load, or a pulpit over the bow
    /// with a gun's pedestal; and two stages of armour, loose pieces of shell or plates fitted round the crew and the deck, which leave every
    /// seat open above.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.TwoStrokeTwin,
            Mount = Engine, Point = Top.At(0, -28.2f), Box = Top.Beside(1, -28.2f),
            Adapt = engine => engine.Mesh is { } mesh ? engine with { Parts = [new VehiclePart(mesh) { Motion = Helm(Motor - Engine, Swing) }] } : engine,
            Fit = (d, _) => Voiced(d, 0, 1200),
        },
        new SlotDefinition("screw")
        {
            Name = "Propeller", Kind = Components.Propeller, Width = 4, Height = 4, Required = true, Stock = Components.StockScrew,
            // The item drawn on the leg's gearcase, turning and swung with the motor.
            Mount = Screw, Point = Top.At(0, -30.8f), Box = Top.Beside(-1, -30.8f),
            Adapt = Screwed(1.3f, 0, Helm(Motor - Screw, Swing)),
        },
        new SlotDefinition("foredeck")
        {
            Name = "Front bay", Kind = Components.Bay, Width = 10, Height = 8, Point = Top.At(0, 5), Box = Top.Beside(1, 5),
            Adapt = Fitted(
                (Components.DocBenches, [new("madbeep_doc_seats.mesh")],
                [
                    new SeatDefinition(new Vector3(-3, Deck, 5.2f)) { Clip = Poses.SitTucked, Name = "Row 1 right", Side = -1, Yaw = ToeIn, Secured = false },
                    new SeatDefinition(new Vector3(3, Deck, 5.2f)) { Clip = Poses.SitTucked, Name = "Row 1 left", Side = 1, Yaw = -ToeIn, Secured = false },
                    new SeatDefinition(new Vector3(-3, Deck, -1.8f)) { Clip = Poses.SitTucked, Name = "Row 2 right", Side = -1, Yaw = ToeIn, Secured = false },
                    new SeatDefinition(new Vector3(3, Deck, -1.8f)) { Clip = Poses.SitTucked, Name = "Row 2 left", Side = 1, Yaw = -ToeIn, Secured = false },
                ]),
                (Components.DocCrates, [new("madbeep_doc_cargo.mesh")], null),
                // On a pulpit over the forward timber, so that no gun, turned all round, reaches the lamp or the windbreak.
                (Components.DocGunTub, [new("madbeep_doc_turret.mesh")],
                    [Gunner("Gunner", new Vector3(0.6f, Pulpit + 8.3f, 10.1f), Pulpit, 0, s => s with { Secured = false })])),
        },
        // Behind the bench, either side; one comes stocked, for some 40 km.
        .. Tanked(EngineTier.Light, 1, ("Right tank", new Vector3(-2.8f, 6.3f, -16.3f), Top.At(-2.8f, -16.3f), Top.Beside(-1, -16.3f)),
            ("Left tank", new Vector3(1.6f, 5.8f, -16.4f), Top.At(1.6f, -16.4f), Top.Beside(1, -17.7f))),
        Armoured("doc", Top.At(0, -10), Top.Beside(1, -8.7f), 60, 160),
    ];

    /// <summary>
    /// The Doc's templates: a four behind loose pieces of shell for the upgraded fit, a six fully tuned on the fast propeller behind plates for
    /// the top one; the benches and the crates on the upgraded fit, and a gunboat: a harpoon mkII on the pulpit, on the top fit's engine
    /// (its generator powers the harpoon), propeller and plates.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition doc) =>
    [
        Template(doc, Upgraded, UpgradedFit(doc)),
        Template(doc, Max,
        [
            .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew), .. Tanks(doc, true), ("armour", Components.ArmourPlates),
        ]),
        Template(doc, "transport", [.. UpgradedFit(doc), ("foredeck", Components.DocBenches)]),
        Template(doc, "cargo", [.. UpgradedFit(doc), .. Tanks(doc, true), ("foredeck", Components.DocCrates)]),
        Template(doc, "attack",
        [
            .. UpgradedFit(doc), .. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("screw", Components.FastScrew),
            ("foredeck", Components.DocGunTub), .. Armed("foredeck", Components.HarpoonTurretMk2), ("armour", Components.ArmourPlates),
        ]) with { Cargo = Heavies(2) },
    ];

    static IEnumerable<(string, ComponentDefinition?)> UpgradedFit(VehicleDefinition doc) =>
        [.. Engine("engine", Components.InlineFour, LightTune(EngineTier.Light)), .. Tanks(doc, false), ("armour", Components.ScrapPlates)];
}
