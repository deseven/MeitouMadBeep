using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

static class Beam
{
    public static VehicleEntry Entry => new(BeamId, "Beam", Top, Chassis, Templates)
    {
        Own = new("Beam: components", Components.BeamDoorGun, Components.BeamCargoNet),
    };

    // The boxes stand on the picture, in the free corners beside the rotors.
    static readonly TopView Top = new(181, 135, 320, -69);

    /// <summary>
    /// The Beam of the engine-builders, a gantry that flies: two frames of thick cut plate side by side on two sledge runners, their arms reaching
    /// 5.6 m to either side, and everything hung in them (art/vehicles/beam/build.py makes its meshes): between their legs a riveted boiler, 7 m long, with
    /// the crew in it; in the saddle of either arm an engine on two bearers (<see cref="Hung"/>), turning a rotor of its own on the arm's end
    /// through a flywheel and a shaft (<see cref="TwinHub"/>); the two turn against each other, so there is no tail rotor. Under the arms, ahead and
    /// behind, hang its four gun pylons (<see cref="Gun"/>) and between the frames its cargo nets. Its physics box is the boiler's; its fore
    /// end, the tail, the rudder, the legs, the arms and the rotors' discs are boxes of their own, so one walks under the arms. Two seats behind the
    /// visor (the pilot's on the right, -x) and a bench of three behind the hinder pair of doors, all protected. It stands on the runners: four legs
    /// without wheels at their ends.
    /// </summary>
    static VehicleDefinition Chassis(string id, string name) => new(id)
    {
        Name = name,
        Medium = VehicleMedium.Air,
        Size = new Vector3(28, 20, 64),
        // Frames, boiler, runners and gearing of thick plate and castings: 5.6 t with its stock engines, blades and a full tank.
        Mass = 1890,
        // A crew of five with their gear.
        DesignLoad = 500,
        Health = 3000,
        // Between the two rotors and between the runners' ends, so it stands level; the engines on the arms draw it up.
        CentreOfMass = new Vector3(0, 0, -4),
        Power = VehiclePower.Engine(0),
        // Two plate walls eleven metres wide stand across its way, one half in the other's wake, and between them a blunt boiler, two engines, four
        // legs: some 33 square metres of drag. The rotors' own comes on top.
        Drag = 2,
        Resistance = 2.1f,
        Parts = [new VehiclePart("madbeep_beam_body.mesh"), Shaft(1), Shaft(-1)],
        Wheels = Skids(),
        Boxes =
        [
            // The boiler's bolted end, the boom and its rudder.
            new BodyBox(new Vector3(0, -0.8f, 34.5f), new Vector3(26, 21, 5)),
            new BodyBox(new Vector3(0, 13.2f, -35), new Vector3(15, 5.5f, 41)),
            new BodyBox(new Vector3(0, 28, -56), new Vector3(3, 19, 19)),
            // The frames' legs and arms, the engines in the saddle, the gear pots in the arms' ends and their cones.
            new BodyBox(new Vector3(20.2f, -3.5f, 6), new Vector3(6, 19, 4.6f)), new BodyBox(new Vector3(-20.2f, -3.5f, 6), new Vector3(6, 19, 4.6f)),
            new BodyBox(new Vector3(20.2f, -3.5f, -14), new Vector3(6, 19, 4.6f)), new BodyBox(new Vector3(-20.2f, -3.5f, -14), new Vector3(6, 19, 4.6f)),
            new BodyBox(new Vector3(0, 12, -4), new Vector3(114, 11, 25)),
            new BodyBox(new Vector3(0, 20.5f, -4), new Vector3(66, 7, 14)),
            new BodyBox(new Vector3(47, 4, -4), new Vector3(14, 5, 14)), new BodyBox(new Vector3(-47, 4, -4), new Vector3(14, 5, 14)),
            new BodyBox(new Vector3(47, 23.5f, -4), new Vector3(13, 10, 13)), new BodyBox(new Vector3(-47, 23.5f, -4), new Vector3(13, 10, 13)),
            // The runners, solid from 0.6 over their undersides (their legs carry it till then): a hard landing strikes them, not
            // the boiler 4 above them with the runners through the ground.
            new BodyBox(new Vector3(20.2f, -14.7f, -4), new Vector3(5, 2.4f, 58)),
            new BodyBox(new Vector3(-20.2f, -14.7f, -4), new Vector3(5, 2.4f, 58)),
        ],
        // The cushions' tops 4.5 over the floor: the sitting clip's hips 4.5 above and 1.5 ahead of the feet. The pilots' eyes are at the visor.
        Seats =
        [
            new SeatDefinition(new Vector3(-6, -8, 18)) { Clip = Poses.Drive, Name = "Pilot", Driver = true, Side = -1 },
            new SeatDefinition(new Vector3(6, -8, 18)) { Clip = Poses.Sit, Name = "Co-pilot", Side = 1 },
            new SeatDefinition(new Vector3(-7, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench right", Side = -1 },
            new SeatDefinition(new Vector3(0, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench middle", Side = -1 },
            new SeatDefinition(new Vector3(7, -8, -9.5f)) { Clip = Poses.Sit, Name = "Bench left", Side = 1 },
        ],
        Inventory = new InventoryDefinition(5, 5) { Stacks = false },
        // The searchlight on the roof, looking ahead and down (art/vehicles/beam/build.py).
        Lights = [new VehicleLight(new Vector3(-6, 13.8f, 19.7f), new Vector3(0, -0.3f, 1)) { Radius = 500, Draw = 2 * LampDraw }],
        Flight = new FlightDefinition
        {
            Hub = Hub,
            // No tail rotor: the two turn against each other, so what one loses there (the framework's 0.62) lifts.
            Efficiency = 0.7f,
            // An engine of a ton and a half on either arm: it comes round slowly, its rotors are long in running up, and a gust hardly moves it.
            TurnRate = 0.6f,
            SpoolSeconds = 7,
            Gusts = 7,
            Steadiness = 0.6f,
            // On runners as long as the hull, a firm touch: 1.2 m/s.
            TouchRate = 12,
            // The boiler hangs 40 cm over the ground: it stands in that much water, its floor dry.
            Wade = 4,
            // Three broad blades each: a slow, heavy beat heard far.
            Sound = new RotorSoundDefinition { Blades = 3, Rpm = 324, VolumeDb = 3, Reach = 3500 },
        },
        // Thick plate and castings: it breaks no sooner than a ground vehicle, but its runners don't give, so a hard landing counts for most.
        Crashes = new CrashDefinition { VerticalShare = 0.8f, BreakSpeed = 10, RiderFullG = 18, RiderBlunt = 100 },
        Horn = null,
        // Each engine's one pipe, beside its shaft.
        Exhausts = [new ExhaustPipe(new Vector3(33.6f, 28, -12.4f), new Vector3(0, 0.74f, -0.67f)), new ExhaustPipe(new Vector3(-33.6f, 28, -12.4f), new Vector3(0, 0.74f, -0.67f))],
        // Between the two engines.
        WreckFire = new Vector3(0, 20, -4),
        WreckFireSize = 22,
        Slots = Slots(),
    };

    internal static readonly Vector3 Hub = new(0, 32.5f, -4);

    /// <summary>
    /// The hub of the Beam's rotor on <paramref name="side"/> (1 the left, +x), on its cone at the arm's end.
    /// </summary>
    internal static Vector3 TwinHub(int side) => new(side * 47, 32.5f, -4);

    /// <summary>
    /// The radius of each of the two rotors with <paramref name="blades"/>.
    /// </summary>
    static float TwinRadius(ComponentDefinition blades) => blades.Id == Components.BroadLongBlades.Id ? 45.5f : 43;

    /// <summary>
    /// The flywheel and the shaft of the engine on <paramref name="side"/>, turning with it; they turn against each other as the rotors do.
    /// </summary>
    static VehiclePart Shaft(int side)
    {
        var at = new Vector3(side * 30, 19.7f, -4);
        return new("madbeep_beam_shaft.mesh")
        {
            Offset = at, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, side > 0 ? 0 : MathF.PI),
            Motion = new PartMotion(PartInput.Engine) { Pivot = at, Axis = Vector3.UnitX, Turn = side * MathF.Tau, Blades = 5 },
        };
    }

    /// <summary>
    /// The middle of the cradle on <paramref name="side"/>, on its bearers' tops.
    /// </summary>
    static Vector3 Cradle(int side) => new(side * 11, 18.4f, -4);

    /// <summary>
    /// How an engine lies in the Beam's cradle, along the arm: how far its middle is from the hull's, how high its feet are over its underside (it
    /// hangs by them between the two bearers, a small one stands on them) and whether its nose drives, as the aero engines' geared one does (the
    /// others drive from the tail). The shaft begins at 18.4 from the middle; an engine too long for that takes in as much of it as it needs, up to
    /// the flywheel at 30. The bearers are 3.7 apart and the frames 15.4 between their flanges: the largest is 13.1 wide and 26.8 long.
    /// </summary>
    static readonly Dictionary<string, (float At, float Feet, bool Nose)> Hung = new()
    {
        [Components.V12.Id] = (10.9f, 2.25f, true), [Components.V16.Id] = (12.5f, 2.25f, true), [Components.V20.Id] = (14, 2.25f, true),
        [Components.V12Diesel.Id] = (10.6f, 2.9f, false), [Components.V16Diesel.Id] = (13.3f, 3.37f, false), [Components.V20Diesel.Id] = (16.3f, 3.76f, false),
        [Components.V6.Id] = (15.1f, 1.8f, false), [Components.V8.Id] = (14.5f, 1.8f, false), [Components.V10.Id] = (14, 1.8f, false),
        [Components.V6Diesel.Id] = (14.7f, 2.4f, false), [Components.V8Diesel.Id] = (14, 2.4f, false), [Components.V10Diesel.Id] = (13.4f, 2.4f, false),
        [Components.RattlerSingle.Id] = (15.3f, 0, false), [Components.TwoStrokeTwin.Id] = (15.3f, 0, false), [Components.FlatTwin.Id] = (13.9f, 0, false),
        [Components.ThumperSingle.Id] = (13, 0, false), [Components.InlineFour.Id] = (15, 0, false), [Components.FlatFour.Id] = (15.3f, 0, true), [Components.Six.Id] = (14.5f, 0, true),
    };

    /// <summary>
    /// <paramref name="engine"/> as it is drawn in the cradle on <paramref name="side"/>.
    /// </summary>
    static ComponentDefinition Cradled(ComponentDefinition engine, int side)
    {
        if (engine.Mesh is not { } mesh || !Hung.TryGetValue(engine.Id, out var hung)) return engine;

        var turn = Quaternion.CreateFromAxisAngle(Vector3.UnitY, (hung.Nose ? side : -side) * MathF.PI / 2);
        return engine with { Parts = [new VehiclePart(mesh) { Offset = new Vector3(side * hung.At - Cradle(side).X, -hung.Feet, 0), Rotation = turn }] };
    }

    /// <summary>
    /// Where the foot of the gun on a pylon stands: outside, under the arm on <paramref name="side"/>, far enough ahead of the frames (or behind them,
    /// <paramref name="end"/> -1) that the longest gun turns all round free of the arm, the legs and the boiler.
    /// </summary>
    static Vector3 Gun(int side, int end) => new(side * 40, -0.7f, end > 0 ? 20.8f : -28.8f);

    /// <summary>
    /// What stands at the pylon on <paramref name="side"/>, ahead or behind (<paramref name="end"/>), of <paramref name="what"/>: modelled for the front
    /// ones; the rear ones are the other side's, half a turn about the frames' middle.
    /// </summary>
    static VehiclePart Stand(string what, int side, int end) => new($"madbeep_beam_{what}_{(side == end ? "left" : "right")}.mesh")
    {
        Offset = new Vector3(0, 0, end > 0 ? 0 : -8), Rotation = end > 0 ? Quaternion.Identity : Turned,
    };

    /// <summary>
    /// Half a turn: what is made for one arm on the other, moved 8 back (the frames' middle is 4 behind the vehicle's).
    /// </summary>
    static readonly Quaternion Turned = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI);

    /// <summary>
    /// <paramref name="stand"/> behind the <paramref name="armour"/> that is fitted: armor plates put a tub round its gunner's shins and sides, heavy
    /// plating a box with a roof, open only to the gun. Either holds them in.
    /// </summary>
    static ComponentDefinition Guarded(ComponentDefinition stand, int side, int end, ComponentDefinition? armour)
    {
        string? guard = armour?.Id == Components.ArmourPlates.Id ? "turret_plates" : armour?.Id == Components.HeavyPlating.Id ? "turret_heavy" : null;
        return guard is null ? stand : stand with
        {
            Parts = [.. stand.Parts ?? [], Stand(guard, side, end)], Seats = [.. stand.Seats.Select(s => s with { Secured = true })],
        };
    }

    /// <summary>
    /// The sweep of the rotor on <paramref name="side"/> as a solid box (the square inside its circle, a hand thick): what its blades strike.
    /// </summary>
    static BodyBox Sweep(int side, float radius) => new(TwinHub(side), new Vector3(radius * 1.4f, 1.2f, radius * 1.4f)) { Carries = false };

    /// <summary>
    /// The Beam's runners: four short, stiff legs without wheels toward the runners' ends (+-20.2, z 18 and -26), the runners' undersides 16.5
    /// under its origin (the runners themselves are in the body's mesh).
    /// </summary>
    static WheelDefinition[] Skids()
    {
        static WheelDefinition Leg(float x, float z) => new(new Vector3(x, -15, z), 0.6f) { Travel = 1.5f, Frequency = 3, Damping = 0.7f };

        return [Leg(20.2f, 18), Leg(-20.2f, 18), Leg(20.2f, -26), Leg(-20.2f, -26)];
    }

    /// <summary>
    /// The Beam's slots: its two engines, both needed, each lying in its cradle (<see cref="Cradled"/>) and turning its own rotor; the rotors, a
    /// pair turning against each other on their cones (the right one's mesh is the blades' with <c>_right</c>) with their sweeps as solid boxes (the
    /// last of the boxes); armour of every tier; the tank in the stern; four pylons under the arms, ahead of them and behind, each for a gun facing
    /// out with its gunner outside on a seat behind it, held in only behind plates (<see cref="Guarded"/>); and the cargo, in nets under the arms.
    /// </summary>
    static SlotDefinition[] Slots()
    {
        static SlotDefinition Pylon(string id, string name, int side, int end, float box, string gunner)
        {
            var (foot, yaw) = (Gun(side, end), side * MathF.PI / 2);
            // On a seat behind the gun, facing along it: 12 off, so that the longest one's grips pass before the chest whichever way it turns.
            var seat = new SeatDefinition(foot - new Vector3(side * 12, 7.6f, 0)) { Name = gunner, Yaw = yaw, Side = side, Secured = false };
            return new(id)
            {
                Name = name, Kind = Components.Pylon, Width = 6, Height = 8, Point = Top.At(foot.X, foot.Z), Box = Top.Beside(side, box),
                Adapt = Fitted((Components.BeamDoorGun, [Stand("turret", side, end)], [Manning(seat, foot, yaw)])),
                AdaptBeside = (stand, kept) => Guarded(stand, side, end, kept.GetValueOrDefault("armour")),
            };
        }

        return
        [
            Components.EngineBay("engine", "Right engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = Cradle(-1), Point = Top.At(-14, -4), Box = Top.Beside(-1, 5),
                Adapt = engine => Cradled(engine, -1),
                Fit = (d, _) => Voiced(d, 3, 2500),
            },
            Components.EngineBay("engine2", "Left engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = Cradle(1), Point = Top.At(14, -4), Box = Top.Beside(1, 12.5f),
                Adapt = engine => Cradled(engine, 1),
            },
            new SlotDefinition("rotor")
            {
                Name = "Rotor", Kind = Components.Rotor, Width = 12, Height = 2, Required = true, Stock = Components.BroadScrapBlades,
                Mount = Hub, Point = Top.At(47, -4), Box = Top.Beside(1, -13), Draws = false,
                Fit = (d, blades) =>
                {
                    if (d.Flight is not { } flight) return d;

                    // It keeps clear of everything as far as its two rotors reach to a side, more than the one rotor the blades are rated for;
                    // that larger disc must lift no more, so the efficiency goes down by as much.
                    float radius = TwinRadius(blades), reach = TwinHub(1).X + radius;
                    return d with
                    {
                        Boxes = [.. d.Boxes, Sweep(1, radius), Sweep(-1, radius)],
                        Flight = flight with
                        {
                            RotorRadius = reach, Efficiency = flight.Efficiency * flight.RotorRadius / reach,
                            Rotors =
                            [
                                new RotorDefinition(RotorOf("beam", blades), TwinHub(1), Vector3.UnitY) { Rpm = 324, Blades = 3 },
                                new RotorDefinition(RotorOf("beam", blades, "_right"), TwinHub(-1), -Vector3.UnitY) { Rpm = 324, Blades = 3 },
                            ],
                        },
                    };
                },
            },
            Armoured("beam", Top.At(0, 24), Top.Beside(-1, 56), 300, 700, 1600),
            // The boiler's stern: two engines this thirsty empty a truck's tanks within half an hour.
            .. Tanked(EngineTier.Heavy, ("Fuel tank", new Vector3(0, -2, -24), Top.At(0, -24), Top.Beside(1, -73))),
            Pylon("left", "Front left", 1, 1, 38, "Front left gunner"),
            Pylon("right", "Front right", -1, 1, 30.5f, "Front right gunner"),
            Pylon("left-aft", "Rear left", 1, -1, -38.5f, "Rear left gunner"),
            Pylon("right-aft", "Rear right", -1, -1, -46, "Rear right gunner"),
            new SlotDefinition("bay")
            {
                Name = "Cargo bay", Kind = Components.Hold, Width = 8, Height = 8, Point = Top.At(-35, -9), Box = Top.Beside(-1, -20.5f),
                // A net under either arm: the right one is the left one, half a turn about the frames' middle.
                Adapt = Fitted((Components.BeamCargoNet,
                    [new("madbeep_beam_cargo.mesh"), new("madbeep_beam_cargo.mesh") { Offset = new Vector3(0, 0, -8), Rotation = Turned }], null)),
            },
        ];
    }

    /// <summary>
    /// The Beam's templates: its two V12 diesels with better injection for the upgraded fit; for the top one two V20 diesels fully tuned on the
    /// long blades, under the heavy plating it takes them to lift; the cargo nets on the V12 diesels with a cooled twin turbo; and a gunship: a
    /// heavy machine gun at every pylon behind scrap plates, on those engines and the long blades, which lift all nine aboard, the rounds and a full
    /// tank (the stock one: a larger one is more than they carry).
    /// </summary>
    static VehicleTemplate[] Templates(VehicleDefinition beam) =>
    [
        Template(beam, Upgraded, [.. Engines(Components.V12Diesel, LightTune(EngineTier.Heavy)), .. TanksAndPlates(beam)]),
        Template(beam, Max,
        [
            .. Engines(Components.V20Diesel, FullTune(EngineTier.Heavy)), ("rotor", Components.BroadLongBlades), .. Tanks(beam, true),
            ("armour", Components.HeavyPlating),
        ]),
        Template(beam, "cargo", [.. Lifter, .. TanksAndPlates(beam), ("bay", Components.BeamCargoNet)]),
        Template(beam, "attack",
        [
            .. Lifter, ("armour", Components.ScrapPlates), ("rotor", Components.BroadLongBlades),
            .. new[] { "left", "right", "left-aft", "right-aft" }.SelectMany(slot =>
                Armed(slot, Components.MachineGun).Prepend((slot, Components.BeamDoorGun))),
        ]) with { Cargo = new Dictionary<string, int> { [Ammunition.CrateId] = 2, [Ammunition.CanId] = 8 } },
    ];

    static IEnumerable<(string, ComponentDefinition?)> TanksAndPlates(VehicleDefinition beam) => [.. Tanks(beam, false), ("armour", Components.ScrapPlates)];

    /// <summary>
    /// <paramref name="engine"/> with <paramref name="upgrades"/> in both cradles.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> Engines(ComponentDefinition engine, params ComponentDefinition[] upgrades) =>
        [.. Engine("engine", engine, upgrades), .. Engine("engine2", engine, upgrades)];

    /// <summary>
    /// The V12 diesels with a cooled twin turbo: what lifts a load.
    /// </summary>
    static IEnumerable<(string, ComponentDefinition?)> Lifter =>
        Engines(Components.V12Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection);
}
