using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Kite
{
    public static VehicleEntry Entry => new(KiteId, "Kite", Top, Chassis, Templates);

    // The boxes stand on the picture, in the free corners beside the rotors.
    static readonly TopView Top = new(77, 88, 480, -75);

    /// <summary>
    /// The Kite: a one-seat helicopter that nomads tied together of peeled poles, cloth, hide and rope, 7.8 m long (its physics box 16 by 16 by
    /// 78, and its rotor's sweep as a thin box) under a rotor of three narrow sails whose hub stands at (0, 15, 13), a small rotor at the end
    /// of its backbone. The pilot hangs in a hide at the front, in the open; the engine stands behind in a sling between two rails, whole and
    /// in sight, and the fuel hangs beside it in skins. A sail 2.4 m across is stretched over the engine and one stands at the tail: they are
    /// drawn only. It stands on two runners (art/vehicles/kite/build.py makes its meshes). The lightest thing that flies: a hard knock breaks it, and
    /// its cloth and its open frame hold it back. It needs an engine and a rotor (<see cref="Slots"/>). No inventory.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 155,
        DesignLoad = OneRider,
        Health = 120,
        // Between its runners' ends, so it stands level.
        CentreOfMass = new Vector3(0, -2, 8.75f),
        Power = VehiclePower.Engine(0),
        // Some 4.6 m2 of drag: a third of its sails, its poles and ropes and a pilot sitting in the wind.
        Resistance = 0.277f,
        Drag = 0.277f,
        Parts = [new VehiclePart("madbeep_kite_body.mesh")],
        Wheels = Runners(),
        // In the hide, the soles on the bar before it, the hands on the stick's horns where the driving clip has a wheel (art/vehicles/kite/build.py).
        Seats = [new SeatDefinition(new Vector3(0, -7, 21)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = Rotor,
            Hub = Hub,
            // Blades of cloth on a pole: they flutter and leak, and lift less for their power than hewn or beaten ones.
            Efficiency = 0.5f,
            // The lifting rotor is a component (Slots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_kite_tailrotor.mesh", new Vector3(3.1f, 2.7f, -37), Vector3.UnitX) { Rpm = 1300, Blades = 4 }],
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = 260 },
        },
        // No frame to take a knock: a hard landing counts in full, a 6 m/s blow past the harmless breaks it, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 6, RiderFullG = 15, RiderBlunt = 120 },
        Horn = null,
        // At the flat aero engines' own short pipes, down behind the cylinders.
        Exhausts = Pair(3.7f, -4.4f, 3.6f, new Vector3(0.25f, -0.5f, -1)),
        // On the engine's case.
        WreckFire = new Vector3(0, -1.5f, 5),
        WreckFireSize = 8,
        Slots = Slots(),
    };

    /// <summary>
    /// The Kite's slots: its engine (the light bay: only the aero engines lift it), drawn as it is on the sling's boards, and its rotor, both
    /// needed, the rotor drawn turning on its hub with its sweep as a solid box (the last of the boxes); two fuel skins, one of them stocked.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.FlatFour,
            Mount = new Vector3(0, -5.2f, 5), Point = Top.At(3, 3), Box = Top.Beside(1, -14),
            Adapt = engine => engine with { Parts = EngineOnBoards(engine) },
            Fit = (d, _) => Voiced(d, 0, 1500),
        },
        new SlotDefinition("rotor")
        {
            Name = "Rotor", Kind = Components.Rotor, Width = 8, Height = 2, Required = true, Stock = Components.ScrapBlades,
            Mount = Hub, Point = Top.At(0, -14), Box = Top.Beside(-1, -14), Draws = false,
            Fit = (d, blades) => d.Flight is not { } flight ? d : d with
            {
                Boxes = [.. d.Boxes, Sweep(flight.RotorRadius)],
                Flight = flight with { Rotors = [new RotorDefinition(RotorOf("kite", blades), Hub, Vector3.UnitY) { Rpm = 260, Blades = 3 }, .. flight.Rotors] },
            },
        },
        // Over either rail beside the engine; the right one comes stocked, for some 35 km.
        .. Tanked(EngineTier.Light, 1,
            ("Right tank", new Vector3(-5.72f, -4.75f, 9.8f), Top.At(-7, 9.8f), Top.Beside(-1, 9.8f)),
            ("Left tank", new Vector3(5.72f, -4.75f, 9.8f), Top.At(7, 9.8f), Top.Beside(1, 9.8f))).Select(Skin),
    ];

    /// <summary>
    /// What the Kite's engine bay draws: the engine's own model on the boards (its underside on them), one that is long ahead moved back to
    /// where the drive's boot takes its shaft; a flat aero engine, whose sump hangs under its case, stands on a block before and behind it.
    /// </summary>
    static VehiclePart[] EngineOnBoards(ComponentDefinition engine)
    {
        static VehiclePart Block(float z) => new("madbeep_kite_chock.mesh") { Offset = new Vector3(0, 0, z) };

        VehiclePart shown = new(engine.Mesh!);
        return engine.Id == Components.FlatFour.Id ? [shown, Block(1.95f), Block(-2.15f)]
            : engine.Id == Components.Six.Id ? [shown, Block(2.75f), Block(-2.95f)]
            : engine.Id == Components.ThumperSingle.Id ? [shown with { Offset = new Vector3(0, 0, -1.1f) }]
            : engine.Id == Components.InlineFour.Id ? [shown with { Offset = new Vector3(0, 0, -0.85f) }]
            : [shown with { Offset = new Vector3(0, 0, 0.5f) }];
    }

    /// <summary>
    /// A tank bay of the Kite: the tank fitted shows as a full skin on its rail, larger for the larger tanks; an empty bay has a limp one. Both are
    /// modelled for the right rail and turned about for the left.
    /// </summary>
    static SlotDefinition Skin(SlotDefinition bay)
    {
        VehiclePart Skin(string mesh) => new(mesh) { Rotation = bay.Mount.X < 0 ? Quaternion.Identity : Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI) };

        return bay with
        {
            Draws = true,
            Adapt = tank => tank with { Parts = [Skin("madbeep_kite_skin.mesh") with { Scale = MathF.Cbrt(tank.Fuel / Components.LightTank.Fuel) }] },
            Empty = d => d with { Parts = [.. d.Parts, Skin("madbeep_kite_skin_empty.mesh") with { Offset = bay.Mount }] },
        };
    }

    internal static readonly Vector3 Hub = new(0, 15, 13);

    internal const float Rotor = 45.7f;

    /// <summary>
    /// The Kite's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox Sweep(float radius) =>
        new(Hub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Kite's runners: four short, stiff legs without wheels where the runners lie flat (+-9.6, z 26 and -8.5, evenly round the centre of
    /// mass), the runners' undersides 11.2 under its origin (the runners themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] Runners()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -9.7f, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(9.6f, 26), Leg(-9.6f, 26), Leg(9.6f, -8.5f), Leg(-9.6f, -8.5f)];
    }

    /// <summary>
    /// The Kite's templates: its flat-four tuned for the upgraded fit, the six fully tuned on the long blades for the top one, both with fuel in
    /// either skin (a new one has only the right one filled, so the left bay is named).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition kite) =>
    [
        Template(kite, Upgraded,
            [.. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light)), .. Tanks(kite, false), ("tank2", Components.LightEnlargedTank)]),
        Template(kite, Max,
            [.. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("rotor", Components.LongBlades), .. Tanks(kite, true),
                ("tank2", Components.LightLongRangeTank)]),
    ];
}
