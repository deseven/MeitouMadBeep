using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Fly
{
    public static VehicleEntry Entry => new(FlyId, "Fly", Top, Chassis, Templates);

    // The boxes stand on the picture, in the free corners beside the rotors.
    static readonly TopView Top = new(83, 121, 480, -75);

    /// <summary>
    /// The Fly: a one-seat scout helicopter that is little more than a chest of ribs: five hoops hung from one pale spine round the pilot and the
    /// engine, open between them, a pan for a floor, decked over the pilot's feet, and the spine running on as a slim boom that curls round the
    /// tail rotor (art/vehicles/fly/build.py makes its meshes). 7.8 m long (its physics box 16 by 16 by 78, and its rotor's sweep as a thin box) under a
    /// three-bladed rotor of 4.6 m radius whose hub stands at (0, 14, 13), on a mast between the pilot and the engine. It stands on four
    /// small iron wheels: two on one sprung axle under the mast, one at the nose and one under the boom. Light and fragile: a 236 kg frame of
    /// 250 health that a hard knock breaks, and its pilot is not held in. It needs an engine and a rotor (<see cref="Slots"/>), and takes
    /// scrap plates. No inventory.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(16, 16, 78),
        Mass = 236,
        DesignLoad = OneRider,
        Health = 250,
        // Where its four wheels carry alike, so it stands level.
        CentreOfMass = new Vector3(0, -2, 8.75f),
        Power = VehiclePower.Engine(0),
        // Near its model's, Sikorsky's VS-300: what resisted that machine's way (its lattice's, its pilot's and its rotor's drag, some 1.9 m2)
        // held it at 80 km/h with 522 kg, 67 kW and a 9.1 m rotor; the Fly, 40 kg lighter with slimmer ribs and tail (1.7 m2), is faster.
        Resistance = 0.102f,
        Drag = 0.102f,
        Parts = [new VehiclePart("madbeep_fly_body.mesh")],
        Wheels = Wheels(),
        // The cushion's top at y -3, its middle at z 23: the sitting clip's hips 4.5 above and 1.5 ahead of the feet; the hands on
        // the yoke's grips (art/vehicles/fly/build.py puts them where the driving clip holds a wheel).
        Seats = [new SeatDefinition(new Vector3(0, -7.5f, 21.5f)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1, Secured = false }],
        Flight = new FlightDefinition
        {
            RotorRadius = Rotor,
            Hub = Hub,
            // A scout: light at both ends, it turns faster than the framework's own 1.2.
            TurnRate = 1.5f,
            // The lifting rotor is a component (Slots): without one only the tail rotor is there.
            Rotors = [new RotorDefinition("madbeep_fly_tailrotor.mesh", new Vector3(1.5f, 4.65f, -31.5f), Vector3.UnitX) { Rpm = 1300, Blades = 4 }],
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = 260 },
        },
        // No frame to take a knock: a hard landing counts in full, a 6 m/s blow past the harmless breaks it, and its pilot feels it all.
        Crashes = new CrashDefinition { VerticalShare = 1, BreakSpeed = 6, RiderFullG = 15, RiderBlunt = 120 },
        Horn = null,
        // The engines' own stubs, low on both sides under their heads.
        Exhausts = Pair(3.8f, -6.4f, 6.8f, new Vector3(0.35f, -0.4f, -1)),
        // On the engine.
        WreckFire = new Vector3(0, -3, 7),
        WreckFireSize = 8,
        Slots = Slots(),
    };

    /// <summary>
    /// The Fly's slots: its engine (the light bay: only the aero engines lift it), shown as it is on its two bearers behind the mast
    /// (<see cref="OnBearers"/>), and its rotor, both needed, the rotor drawn turning on its hub with its sweep as a solid box (the last
    /// of the boxes); a bottle of fuel on either flank (<see cref="Bottle"/>), and scrap armour: a shield on the deck that the pilot looks
    /// over, so that the seat stays an open one, and a sheet on either side of the engine.
    /// </summary>
    static SlotDefinition[] Slots() =>
    [
        Components.EngineBay("engine", "Engine", EngineTier.Light) with
        {
            Required = true, Stock = Components.FlatFour,
            Mount = new Vector3(0, -6.25f, 7.7f), Point = Top.At(0, 7.7f), Box = Top.Beside(1, -22.8f), Adapt = OnBearers,
            Fit = (d, _) => Voiced(d, 0, 1500),
        },
        new SlotDefinition("rotor")
        {
            Name = "Rotor", Kind = Components.Rotor, Width = 8, Height = 2, Required = true, Stock = Components.ScrapBlades,
            Mount = Hub, Point = Top.At(Hub.X, Hub.Z + 5), Box = Top.Beside(-1, 28.5f), Draws = false,
            Fit = (d, blades) => d.Flight is not { } flight ? d : d with
            {
                Boxes = [.. d.Boxes, Sweep(flight.RotorRadius)],
                Flight = flight with { Rotors = [new RotorDefinition(RotorOf("fly", blades), Hub, Vector3.UnitY) { Rpm = 260, Blades = 3 }, .. flight.Rotors] },
            },
        },
        // On either flank between two ribs; the right one comes stocked, for some 50 km.
        .. Tanked(EngineTier.Light, 1, ("Right tank", new Vector3(-8.15f, 1.4f, 8.72f), Top.At(-8.15f, 8.72f), Top.Beside(-1, 10)),
            ("Left tank", new Vector3(8.15f, 1.4f, 8.72f), Top.At(8.15f, 8.72f), Top.Beside(1, 8.7f))).Select(Bottle),
        Armoured("fly", Top.At(3, 28.5f), Top.Beside(1, 28.5f), 30),
    ];

    /// <summary>
    /// An engine as it lies on the Fly's bearers (their tops at the slot's mount): its own model, moved along them so that its front end meets
    /// the gear case under the mast, whatever its length; the flat engines sunk between the bearers, whose undersides hang lower in the middle.
    /// </summary>
    static ComponentDefinition OnBearers(ComponentDefinition engine) => engine with
    {
        Parts = engine.Mesh is not { } mesh ? null : [new VehiclePart(mesh) { Offset = EngineOffsets.GetValueOrDefault(engine.Id) }],
    };

    static readonly Dictionary<string, Vector3> EngineOffsets = new()
    {
        [Components.RattlerSingle.Id] = new(0, 0, 0.94f), [Components.TwoStrokeTwin.Id] = new(0, 0, 1.1f), [Components.FlatTwin.Id] = new(0, 0, 1.1f),
        [Components.ThumperSingle.Id] = new(0, 0, -1.77f), [Components.InlineFour.Id] = new(0, 0, -0.41f), [Components.FlatFour.Id] = new(0, -0.6f, 0),
        [Components.Six.Id] = new(0, -0.6f, -0.82f),
    };

    /// <summary>
    /// A Fly's tank bay drawn: a bottle strapped to two ribs, square to them as they lean, the bigger ones longer and fatter. Its mesh is alike
    /// to both ends and has its clasps towards -x, so the right one is the left one turned about.
    /// </summary>
    static SlotDefinition Bottle(SlotDefinition bay)
    {
        var lean = Quaternion.CreateFromAxisAngle(Vector3.UnitX, -MathF.Atan(Rake));
        return bay with
        {
            Draws = true, Rotation = bay.Mount.X > 0 ? lean : lean * Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI),
            Adapt = tank => tank with
            {
                Parts = [new VehiclePart(tank.Id == Components.LightLongRangeTank.Id ? "madbeep_fly_tank_longrange.mesh"
                    : tank.Id == Components.LightEnlargedTank.Id ? "madbeep_fly_tank_enlarged.mesh" : "madbeep_fly_tank.mesh")],
            },
        };
    }

    /// <summary>
    /// How far the ribs lean at the bottles: ahead by this much for each unit down (art/vehicles/fly/build.py's SWEEP).
    /// </summary>
    const float Rake = 0.284f;

    internal static readonly Vector3 Hub = new(0, 14, 13);

    internal const float Rotor = 45.7f;

    /// <summary>
    /// The Fly's rotor's sweep as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    internal static BodyBox Sweep(float radius) =>
        new(Hub, new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Fly's wheels: the main ones of radius 2.4 at (+-10.5, -7.6, 12), the nose and the tail one of radius 1.9 at (0, -8.1, 34) and
    /// (0, -8.1, -23); short, stiff, well damped legs (it stands on them 11.2 under its origin).
    /// </summary>
    static WheelDefinition[] Wheels()
    {
        const string main = "madbeep_fly_wheel.mesh", small = "madbeep_fly_wheel_small.mesh";
        static WheelDefinition Leg(float x, float y, float z, float radius, string mesh) =>
            new(new Vector3(x, y, z), radius) { Travel = 2, Frequency = 2.5f, Damping = 0.6f, Mesh = mesh, Mirrored = x < 0 };

        return [Leg(10.5f, -7.6f, 12, 2.4f, main), Leg(-10.5f, -7.6f, 12, 2.4f, main), Leg(0, -8.1f, 34, 1.9f, small), Leg(0, -8.1f, -23, 1.9f, small)];
    }

    /// <summary>
    /// The Fly's templates, all fully tuned: its flat-four with a bigger bottle for the upgraded fit, the same with the biggest one on either flank
    /// for the scout, and the six on the long blades with both bottles and the scrap plates for the top one.
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition fly)
    {
        (string, ComponentDefinition?)[] tuned = [.. Engine("engine", Components.FlatFour, FullTune(EngineTier.Light))],
            bottles = [("tank", Components.LightLongRangeTank), ("tank2", Components.LightLongRangeTank)];
        return
        [
            Template(fly, Upgraded, [.. tuned, .. Tanks(fly, false)]),
            Template(fly, "scout", [.. tuned, .. bottles]),
            Template(fly, Max,
                [.. Engine("engine", Components.Six, FullTune(EngineTier.Light)), ("rotor", Components.LongBlades), .. bottles, ("armour", Components.ScrapPlates)]),
        ];
    }
}
