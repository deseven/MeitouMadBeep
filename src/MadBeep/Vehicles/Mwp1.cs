using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The MWP1: a two-legged walker of about 20 t a yard built of ship and mill plate, 7.2 m tall (art/build_mwp1.py makes its meshes and has
    /// these numbers). A wide torso (its physics box 36 by 24 by 30) with a nose cockpit for its one pilot, held in; a pelvis under it with
    /// the hips, and two legs of 4.8 m on splayed feet 1.1 by 2 m, which are a component (<see cref="Mwp1Slots"/>): the stock ones bend
    /// forward at the knee, and it takes sets of six and four legs as well. It walks on the framework's legs, as fast as the set fitted
    /// goes (40 km/h on the stock one, Components.LegsPace); its engine decides how soon it gets there under its load.
    /// It turns on the spot, and it falls over when shoved too hard, on steep or broken ground or by stepping off an edge, after which it gets up
    /// by itself (<see cref="WalkerDefinition.RiseSeconds"/>) where the ground lets it.
    /// A pod hangs on each shoulder and on its back (a cargo box, or on a shoulder a weapon arm its pilot aims, <see cref="Mwp1Pod"/>): its
    /// cargo is in the boxes it carries, none without. No gearbox on purpose: its legs are its gears, and its combustion engine is a
    /// stand-in. An 11.7 t chassis: its stock V12 diesel, legs, cargo box on its back and fuel tank make it 19.6 t, 20 t with the tank full.
    /// </summary>
    static VehicleDefinition Mwp1(string id, string name)
    {
        return new(id)
        {
            Name = name,
            Size = new Vector3(36, 24, 30),
            Mass = 11690,
            DesignLoad = 100,
            Health = 6000,
            // The legs' weight under the torso.
            CentreOfMass = new Vector3(0, -6, 0),
            MassSize = new Vector3(36, 50, 30),
            Power = VehiclePower.Engine(0),
            Drag = 0.6f,
            Resistance = 4.7f,
            Braking = 60,
            Impacts = new CharacterImpacts { Blunt = 160, Cut = 10 },
            Parts = [new VehiclePart("madbeep_mwp1_body.mesh")],
            // No legs of its own: what stands in the legs' slot makes it a walker, and without that it lies on its pelvis.
            // The pelvis under the torso, the hips' housings at its sides.
            Boxes = [new BodyBox(new Vector3(0, -15, -1), new Vector3(24, 8, 14))],
            Seats = [new SeatDefinition(new Vector3(0, -9.5f, 7)) { Clip = Poses.Sit, Name = "Pilot", Driver = true }],
            Lights = HeadLights(9.2f, 3, 15.5f),
            Horn = new HornDefinition { Pitch = 120, Interval = 1.3f, Harmonics = 16, VolumeDb = 4, Reach = 2500 },
            Exhausts = [Mwp1Stack(-1), Mwp1Stack(1)],
            WreckFire = new Vector3(0, 2, -9),
            WreckFireSize = 16,
            Slots = Mwp1Slots(),
        };
    }

    /// <summary>
    /// The stock legs' form, two under the pelvis: what stands in the legs' slot bends and draws them its own way or replaces them.
    /// The step times and the speeds it runs at are left to the framework, which takes them from the legs' size: set by hand they
    /// were twice as quick as a walker of this size steps.
    /// </summary>
    static WalkerDefinition Mwp1Walker()
    {
        const float hipX = 11, hipY = -16, hipZ = -1;
        var leg = new LegDefinition(new Vector3(hipX, hipY, hipZ))
        {
            Thigh = 24, Shin = 26, Ankle = 4, Sole = new Vector2(11, 20), SoleAhead = 3,
            ThighMesh = "madbeep_mwp1_thigh.mesh", ShinMesh = "madbeep_mwp1_shin.mesh", FootMesh = "madbeep_mwp1_foot.mesh",
        };
        return new WalkerDefinition
        {
            Legs = [leg with { Group = 0 }, leg with { Hip = leg.Hip with { X = -hipX }, Group = 1 }],
            Stand = 0.87f,
            StepHeight = 8,
            AnkleTilt = 40 * MathF.PI / 180,
        };
    }

    /// <summary>
    /// An exhaust stack's tip over the back of the roof (art/build_mwp1.py's STACK_X, STACK_TIP), up and a little back.
    /// </summary>
    static ExhaustPipe Mwp1Stack(float side) => new(new Vector3(side * 7, 20, -12.7f), new Vector3(0, 1, -0.2f));

    /// <summary>
    /// Where a pod hangs on the MWP1 (art/build_mwp1.py's POD_MOUNTS): its mount (the outer face of its joint) and the pod's own frame
    /// there, <paramref name="Out"/> from the body and <paramref name="Along"/> it (ahead on the shoulders, toward +x on the back), so that
    /// one pod is mirrored on the right and turned on the back.
    /// </summary>
    readonly record struct Mwp1PodPlace(Vector3 Mount, Vector3 Out, Vector3 Along)
    {
        /// <summary>
        /// A point of the pod (u out, v up, w along) in the mount's space.
        /// </summary>
        public Vector3 At(float u, float v, float w) => Out * u + Vector3.UnitY * v + Along * w;

        /// <summary>
        /// A way of the pod (<paramref name="turn"/> radians from out toward +w) as a yaw of the vehicle's.
        /// </summary>
        public float Yaw(float turn)
        {
            var way = At(MathF.Cos(turn), 0, MathF.Sin(turn));
            return MathF.Atan2(way.X, way.Z);
        }
    }

    /// <summary>
    /// A pod slot of the MWP1 at <paramref name="place"/> (<paramref name="id"/> names its meshes, art/build_mwp1.py), taking a cargo box
    /// and, on a shoulder (<paramref name="arm"/>: the station's name there), a weapon arm, on the back a rocket launcher
    /// (<see cref="Components.Mwp1Launcher"/>, drawn as it is); empty, the joint's cap is held shut by a bar across it. A cargo box's
    /// grids are added to those the other boxes already give (the framework takes one component's storage only). Each brings a box of its
    /// own, the cargo box's, or the arm its two as it stands at rest, held as the legs installed beside it ask (<see cref="Mwp1Armed"/>): its
    /// shoulder with the upper arm out to the elbow, and its gun pod with the yoke under the elbow.
    /// </summary>
    static SlotDefinition Mwp1Pod(string id, Mwp1PodPlace place, string? arm, Vector2 point, Vector2 box)
    {
        Vector3 Sized(Vector3 size) => Vector3.Abs(place.At(size.X, size.Y, size.Z));
        return new SlotDefinition(id)
        {
            Kind = Components.Pod, Width = 10, Height = 10, Mount = place.Mount, Point = point, Box = box,
            Refuses = arm is null ? Not(Components.Mwp1Arm) : Not(Components.Mwp1Launcher),
            Empty = d => d with
            {
                Parts =
                [
                    .. d.Parts,
                    new VehiclePart("madbeep_mwp1_joint_cover.mesh")
                    {
                        Offset = place.Mount, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.Atan2(-place.Out.Z, place.Out.X)),
                    },
                ],
            },
            Adapt = pod => arm is not null && pod.Id == Components.Mwp1Arm.Id
                ? pod
                : Fitted((Components.Mwp1CargoPod, [new($"madbeep_mwp1_cargo_{id}.mesh")], null))(pod) with { Inventory = null },
            AdaptBeside = arm is null ? null : (pod, installed) => pod.Id == Components.Mwp1Arm.Id
                ? Mwp1Armed(pod, id, place, arm, Mwp1ArmHeld(installed.GetValueOrDefault("legs")),
                    p => installed.ContainsKey(SlotDefinition.FittedId(id, p.Slot!)))
                : pod,
            Fit = (d, pod) =>
            {
                bool cargo = pod.Id == Components.Mwp1CargoPod.Id;
                BodyBox Box(Vector3 centre, Vector3 size) => new(place.Mount + place.At(centre.X, centre.Y, centre.Z), Sized(size));
                var made = d with
                {
                    Boxes =
                    [
                        .. d.Boxes,
                        .. cargo
                            ? [Box(new(5.4f, -0.2f, 0), new(9.8f, 14.2f, 19))]
                            : pod.Id == Components.Mwp1Launcher.Id ? [Box(Components.LauncherBox.Centre, Components.LauncherBox.Size)]
                            : (BodyBox[])[.. Mwp1ArmBoxes(pod).Select(b => Box((b.Low + b.High) / 2, b.High - b.Low))],
                    ],
                };
                return cargo && Components.Mwp1CargoPod.Inventory is { } grid
                    ? made with { Inventory = d.Inventory is { } held && held with { Count = grid.Count } == grid ? held with { Count = held.Count + grid.Count } : grid }
                    : made;
            },
        };
    }

    /// <summary>
    /// How the legs in the legs' slot hold the weapon arms (<see cref="Components.Mwp1ArmHeld"/>; with no legs, as the stock ones).
    /// </summary>
    static ArmHold Mwp1ArmHeld(ComponentDefinition? legs) =>
        Components.Mwp1ArmHeld.GetValueOrDefault((legs ?? Components.ForwardLegs).Id, Components.Mwp1ArmHeld[Components.ForwardLegs.Id]);

    /// <summary>
    /// The weapon arm on a shoulder (<see cref="Components.Mwp1Arm"/>, made for the left one) as the legs hold it (<paramref name="held"/>):
    /// its shoulder with the upper arm raised out from hanging straight down by that angle and as long as they have it, both fixed (the
    /// upper arm's mesh, one a length, turned out to it), the elbow at its end and the turret there (its pivot the elbow), pointing as far
    /// as they let it. On the right everything mirrored across, so that both turn out to their own side and across the front alike. A port
    /// with no gun in it (<paramref name="gun"/>) is plugged.
    /// </summary>
    static ComponentDefinition Mwp1Armed(ComponentDefinition arm, string id, Mwp1PodPlace place, string name, ArmHold held, Func<WeaponPlace, bool> gun)
    {
        float side = place.Out.X, raise = held.Raise * MathF.PI / 180;
        Vector3 Across(Vector3 v) => v with { X = side * v.X };
        const float degrees = MathF.PI / 180;
        var station = arm.Weapons[0];
        var carriage = station.Carriage!;
        var elbow = Mwp1ArmElbow(held);
        float outward = MathF.Min(carriage.Right, held.Out * degrees), inward = MathF.Min(carriage.Left, held.In * degrees);
        return arm with
        {
            Parts =
            [
                new VehiclePart($"madbeep_mwp1_arm_{id}.mesh"),
                new VehiclePart(Mwp1UpperArm(held.Length)) { Offset = Across(Components.Mwp1ArmShoulder), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitZ, side * raise) },
                new VehiclePart("madbeep_mwp1_elbow.mesh") { Offset = Across(elbow) },
            ],
            Weapons =
            [
                station with
                {
                    Name = name,
                    Carriage = carriage with
                    {
                        Pivot = Across(elbow), Down = MathF.Min(carriage.Down, held.Down * degrees),
                        Left = side > 0 ? inward : outward, Right = side > 0 ? outward : inward,
                        Turning = [new VehiclePart($"madbeep_mwp1_yoke_{id}.mesh")],
                        Tilting =
                        [
                            new VehiclePart($"madbeep_mwp1_forearm_{id}.mesh"),
                            .. station.Places.Where(p => !gun(p)).Select(p => new VehiclePart("madbeep_mwp1_port_cover.mesh") { Offset = Across(p.Position) }),
                        ],
                    },
                    Places = [.. station.Places.Select(p => p with { Position = Across(p.Position) })],
                },
            ],
        };
    }

    /// <summary>
    /// The elbow of the left arm held as <paramref name="held"/> has it, from the slot's mount.
    /// </summary>
    internal static Vector3 Mwp1ArmElbow(ArmHold held)
    {
        float raise = held.Raise * MathF.PI / 180;
        return Components.Mwp1ArmShoulder + new Vector3(MathF.Sin(raise), -MathF.Cos(raise), 0) * held.Length;
    }

    /// <summary>
    /// The upper arm from the shoulder down to the elbow, <paramref name="length"/> units long: a mesh for each length the legs hold the
    /// arm at (art/build_mwp1.py's ARM_HOLDS).
    /// </summary>
    internal static string Mwp1UpperArm(float length) => $"madbeep_mwp1_upperarm_{(int)MathF.Round(length)}.mesh";

    /// <summary>
    /// The weapon arm's boxes as it stands at rest, in its slot's frame (out, up, along; art/build_mwp1.py's ARM_*): its shoulder with the
    /// upper arm out to the elbow, and its gun pod with the yoke under the elbow.
    /// </summary>
    static (Vector3 Low, Vector3 High)[] Mwp1ArmBoxes(ComponentDefinition arm)
    {
        var carriage = arm.Weapons[0].Carriage!;
        var shoulder = Components.Mwp1ArmShoulder;
        var elbow = carriage.Pivot with { X = MathF.Abs(carriage.Pivot.X) };
        var reach = new Vector3(Mwp1UpperArmHalf.X, Mwp1UpperArmHalf.X, Mwp1UpperArmHalf.Y);
        var trunnion = elbow + carriage.Elbow;
        return
        [
            (Vector3.Min(Mwp1ArmShoulderBox.Low, Vector3.Min(shoulder, elbow) - reach), Vector3.Max(Mwp1ArmShoulderBox.High, Vector3.Max(shoulder, elbow) + reach)),
            (Vector3.Min(trunnion + Mwp1ArmPod.Low, elbow + Mwp1ArmYoke.Low), Vector3.Max(trunnion + Mwp1ArmPod.High, elbow + Mwp1ArmYoke.High)),
        ];
    }

    /// <summary>
    /// The weapon arm's parts as boxes (art/build_mwp1.py's ARM_*; Mwp1ArmTests checks the arm with them): the shoulder in its slot's
    /// frame (out, up, along), the upper arm's half thickness across and along the body, the elbow's housing round its axis (its radius,
    /// how far down and up from the elbow), the yoke turning under it from the elbow (out, up, ahead), and the gun pod from its trunnions.
    /// </summary>
    internal static readonly (Vector3 Low, Vector3 High) Mwp1ArmShoulderBox = (new(-0.5f, 0, -5), new(9, 12, 10)),
        Mwp1ArmYoke = (new(-3.4f, -12, -3.4f), new(4.3f, -4, 3.4f)),
        Mwp1ArmPod = (new(4.8f, -5.5f, -6), new(14.5f, 5.5f, 20));

    internal static readonly Vector2 Mwp1UpperArmHalf = new(3, 3);

    internal static readonly Vector3 Mwp1ArmElbowHousing = new(3.6f, -4, 3);

    /// <summary>
    /// The MWP1's slots: its engine (the heavy bay, laid across low in the back of the torso, where the longest heavy engine stays inside
    /// the body) and its legs, both needed; a pod on each shoulder and on the back, and armour of every tier, over its legs too
    /// (<see cref="Mwp1Plated"/>). The legs are drawn by the framework between the hips and the feet, not at the slot's mount (the middle
    /// between the hips): the reverse-joint ones bend backward at the knee and have their own thighs and shins (art/build_mwp1.py), the
    /// many-legged sets replace the legs altogether (<see cref="Mwp1OnFrame"/>). With the slot empty it is no walker: a cabin lying on its
    /// pelvis.
    /// </summary>
    static SlotDefinition[] Mwp1Slots()
    {
        var engine = new Vector3(0, -9.5f, -7);
        string[] armNames = ["Left arm", "Right arm"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = engine, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2),
                Point = OnTop("mwp1", 0, -7), Box = Beside("mwp1", 1, -12.7f),
                Fit = (d, _) => Voiced(d, 4, 2500),
            },
            // In the torso beside the engine.
            .. Tanked(EngineTier.Heavy, ("Fuel tank", new Vector3(-9, -2, -8), OnTop("mwp1", -8, -8), Beside("mwp1", -1, -7.9f))),
            new SlotDefinition("legs")
            {
                Name = "Legs", Kind = Components.Legs, Width = 12, Height = 14, Required = true, Stock = Components.ForwardLegs, Draws = false,
                Mount = new Vector3(0, -16, -1), Point = OnTop("mwp1", 11, -1), Box = Beside("mwp1", 1, 6.5f),
                Fit = Mwp1OnLegs,
            },
            Mwp1Pod("left", new(new Vector3(19, 4, -1), Vector3.UnitX, Vector3.UnitZ), armNames[0], OnTop("mwp1", 17.5f, -1), Beside("mwp1", 1, -3.1f))
                with { Name = "Left shoulder" },
            Mwp1Pod("right", new(new Vector3(-19, 4, -1), -Vector3.UnitX, Vector3.UnitZ), armNames[1], OnTop("mwp1", -17.5f, -1), Beside("mwp1", -1, 1.7f))
                with { Name = "Right shoulder" },
            Mwp1Pod("back", new(new Vector3(0, 4, -15.5f), -Vector3.UnitZ, Vector3.UnitX), null, OnTop("mwp1", 0, -15.5f), Beside("mwp1", -1, -17.5f))
                with { Name = "Back", Stock = Components.Mwp1CargoPod },
            Armoured("mwp1", OnTop("mwp1", 0, 8), Beside("mwp1", -1, 11.2f), 600, 1500, 3500) with { Fit = Mwp1Plated },
        ];
    }

    /// <summary>
    /// The MWP1 on the legs in its slot: the stock ones as they are, the reverse-joint ones bent backward with their own thighs
    /// and shins, a set of four with its frame.
    /// </summary>
    static VehicleDefinition Mwp1OnLegs(VehicleDefinition d, ComponentDefinition legs)
    {
        var made = Mwp1Shaped(d, legs);
        return made with { Walker = Components.Tuned(legs, made.Walker!) };
    }

    static VehicleDefinition Mwp1Shaped(VehicleDefinition d, ComponentDefinition legs)
    {
        var walker = Mwp1Walker();
        if (legs.Id == Components.SpiderLegs.Id)
            return Mwp1OnFrame(d, "madbeep_mwp1_frame_spider.mesh", walker with { Legs = Mwp1SpiderLegs(), Stand = 0.75f, StepHeight = 7 });
        if (legs.Id == Components.QuadLegs.Id)
            return Mwp1OnFrame(d, "madbeep_mwp1_frame_quad.mesh", walker with { Legs = Mwp1QuadLegs(), Stand = 0.85f, StepHeight = 7 });
        if (legs.Id != Components.ReverseLegs.Id) return d with { Walker = walker };

        return d with
        {
            Walker = walker with
            {
                Legs =
                [
                    .. walker.Legs.Select(l => l with
                    {
                        Knee = KneeBend.Backward, ThighMesh = "madbeep_mwp1_thigh_reverse.mesh", ShinMesh = "madbeep_mwp1_shin_reverse.mesh",
                    }),
                ],
            },
        };
    }

    /// <summary>
    /// The MWP1 on a set of legs with a frame of its own (four or six): the set's frame under the torso (its mesh's origin at the legs' slot's mount), which
    /// carries the hips and covers the two-legged sets' hip housings, and its legs for the chassis' own.
    /// </summary>
    static VehicleDefinition Mwp1OnFrame(VehicleDefinition d, string frame, WalkerDefinition walker) => d with
    {
        Walker = walker,
        Parts = [.. d.Parts, new VehiclePart(frame) { Offset = new Vector3(0, -16, -1) }],
    };

    /// <summary>
    /// The MWP1 under <paramref name="kit"/>, whose plates cover the rams in its legs and in their frame too: in the place of each bare thigh, shin and frame
    /// the one of that stage (art/mwp1_guards.py; the scrap leaves the shins bare). The legs' slot comes before the armour's: what it fitted is on by then.
    /// </summary>
    static VehicleDefinition Mwp1Plated(VehicleDefinition d, ComponentDefinition kit)
    {
        string stage = kit.Id == Components.ScrapPlates.Id ? "scrap" : kit.Id == Components.ArmourPlates.Id ? "plates" : "heavy";
        string Under(string mesh) => mesh.Replace(".mesh", $"_{stage}.mesh");
        return d with
        {
            Walker = d.Walker is { } walker
                ? walker with { Legs = [.. walker.Legs.Select(l => l with { ThighMesh = Under(l.ThighMesh!), ShinMesh = stage == "scrap" ? l.ShinMesh : Under(l.ShinMesh!) })] }
                : null,
            Parts = [.. d.Parts.Select(p => p.Mesh.StartsWith("madbeep_mwp1_frame_") ? p with { Mesh = Under(p.Mesh) } : p)],
        };
    }

    /// <summary>
    /// The spider legs on the MWP1 (art/build_mwp1.py has these numbers): three pairs of hips under the turrets of a
    /// cradle under the torso, each foot 2.6 m out from its hip (the end pairs' diagonally, the middle pair's straight out), the knee
    /// bent up and out about level with the hip and a long shin steeply down to a round clawed foot. They step as two tripods: the
    /// fore and hind legs of a side with the middle one of the other.
    /// </summary>
    static LegDefinition[] Mwp1SpiderLegs()
    {
        var leg = new LegDefinition(default)
        {
            Thigh = 20, Shin = 34, Ankle = 3, Sole = new Vector2(9, 9), SoleAhead = 0, Knee = KneeBend.Outward,
            ThighMesh = "madbeep_mwp1_thigh_spider.mesh", ShinMesh = "madbeep_mwp1_shin_spider.mesh",
            FootMesh = "madbeep_mwp1_foot_spider.mesh",
        };
        LegDefinition At(int group, float side, float end)
        {
            var splay = end == 0 ? new Vector2(side * MathF.Sqrt(20 * 20 + 16 * 16), 0) : new Vector2(side * 20, end * 16);
            return leg with { Hip = new Vector3(side * 14, -15, -1 + end * 14), Splay = splay, Toes = MathF.Atan2(splay.X, splay.Y), Group = group };
        }

        return [At(0, 1, -1), At(1, 1, 0), At(0, 1, 1), At(1, -1, -1), At(0, -1, 0), At(1, -1, 1)];
    }

    /// <summary>
    /// The quadruped legs on the MWP1 (art/build_mwp1.py has these numbers): hips on the axles at the ends of a spine
    /// that reaches out ahead of the torso and behind it, the hind pair set wider than the fore one, so their feet pass each other.
    /// The fore knees bend forward, the hind ones backward; both legs of a side step together, a pace: trotting, a hind foot's step ended where the fore foot of its side stood.
    /// </summary>
    static LegDefinition[] Mwp1QuadLegs()
    {
        var fore = new LegDefinition(new Vector3(9, -15, 17))
        {
            Thigh = 22, Shin = 24, Ankle = 4, Sole = new Vector2(9, 12), SoleAhead = 2,
            ThighMesh = "madbeep_mwp1_thigh_quad.mesh", ShinMesh = "madbeep_mwp1_shin_quad.mesh", FootMesh = "madbeep_mwp1_foot_quad.mesh",
        };
        var hind = fore with
        {
            Hip = new Vector3(12, -15, -19), Knee = KneeBend.Backward,
            ThighMesh = "madbeep_mwp1_thigh_quad_hind.mesh", ShinMesh = "madbeep_mwp1_shin_quad_hind.mesh",
        };
        LegDefinition Right(LegDefinition leg) => leg with { Hip = leg.Hip with { X = -leg.Hip.X } };
        return [fore with { Group = 0 }, Right(hind) with { Group = 1 }, Right(fore) with { Group = 1 }, hind with { Group = 0 }];
    }

    /// <summary>
    /// The MWP1's templates: a V16 diesel for the upgraded fit, the V20 diesel fully tuned on the quadruped legs under heavy plating for the
    /// top one; and a fit per role: cargo (three cargo boxes on the quadruped legs, the long-range tank, armor plates), assault (a weapon arm
    /// on each shoulder with a machine gun inside and a Gatling gun outside, by the arm's magazine, and the rocket launcher on its back, on
    /// the spider legs under heavy plating, the V20 diesel with a twin turbo, an intercooler and injection), balanced (one such arm and a
    /// second cargo box on its stock legs under armor plates, the V16 diesel with a twin turbo) and scout (nothing on it, its back's cargo
    /// box off too, on the reverse-joint legs: every heavy engine reaches their pace on the flat, so a tuned V16 diesel for power to spare on
    /// slopes and fuel injection with the long-range tank for its range). The rounds and rockets are no component: each arm and the
    /// launcher bring room for them in the ammo store, and the fits with them are spawned with what their guns use, as much as fits
    /// (<see cref="Mwp1AssaultLoad"/>, <see cref="Mwp1BalancedLoad"/>); any other is loaded by hand.
    /// </summary>
    static VehicleTemplate[] Mwp1Templates(VehicleDefinition mwp1) =>
    [
        Template(mwp1, Upgraded, Mwp1Upgraded(mwp1)),
        Template(mwp1, Max,
        [
            .. Engine("engine", Components.V20Diesel, FullTune(EngineTier.Heavy)), .. Tanks(mwp1, true), ("legs", Components.QuadLegs),
            ("armour", Components.HeavyPlating),
        ]),
        Template(mwp1, "cargo",
        [
            .. Mwp1Upgraded(mwp1), .. Tanks(mwp1, true), ("legs", Components.QuadLegs), ("armour", Components.ArmourPlates),
            ("left", Components.Mwp1CargoPod), ("right", Components.Mwp1CargoPod), ("back", Components.Mwp1CargoPod),
        ]),
        Template(mwp1, "assault",
        [
            .. Engine("engine", Components.V20Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyInjection),
            .. Tanks(mwp1, true), ("legs", Components.SpiderLegs), ("armour", Components.HeavyPlating),
            ("left", Components.Mwp1Arm), .. Armed("left", Mwp1Guns), ("right", Components.Mwp1Arm), .. Armed("right", Mwp1Guns),
            ("back", Components.Mwp1Launcher),
        ]) with { Cargo = Mwp1AssaultLoad },
        Template(mwp1, "balanced",
        [
            .. Mwp1Upgraded(mwp1), .. Engine("engine", Components.V16Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection),
            .. Tanks(mwp1, true), ("armour", Components.ArmourPlates),
            ("left", Components.Mwp1Arm), .. Armed("left", Mwp1Guns), ("right", Components.Mwp1CargoPod),
        ]) with { Cargo = Mwp1BalancedLoad },
        Template(mwp1, "scout",
        [
            .. Engine("engine", Components.V16Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection, EngineUpgrades.HeavyFuelInjection),
            .. Tanks(mwp1, true), ("legs", Components.ReverseLegs), ("back", null),
        ]),
    ];

    /// <summary>
    /// A weapon arm's guns: the machine gun inside, the Gatling gun outside, nearer the arm's magazine.
    /// </summary>
    static readonly ComponentDefinition[] Mwp1Guns = [Components.MachineGun, Components.GatlingGun];

    /// <summary>
    /// What the assault fit is spawned with, filling its ammo store (two arms' and the launcher's, 8 by 28) but two rows: two crates of
    /// 12.7 mm (2000 rounds: over 8 minutes of fire for its two machine guns), two crates and four cans of 7.62 mm (8000 rounds: over
    /// 3 minutes for its two Gatling guns) and four crates of rockets (two salvoes, beside the tubes it loads first).
    /// </summary>
    static readonly Dictionary<string, int> Mwp1AssaultLoad = new()
    {
        [Components.CrateId] = 2, [Components.GatlingCrateId] = 2, [Components.GatlingCanId] = 4, [Components.RocketCrateId] = 4,
    };

    /// <summary>
    /// What the balanced fit is spawned with in its one arm's ammo store (8 by 8): a crate of 12.7 mm (over 8 minutes of fire for its machine
    /// gun), a crate and four cans of 7.62 mm (5000 rounds: over 4 minutes for its Gatling gun).
    /// </summary>
    static readonly Dictionary<string, int> Mwp1BalancedLoad = new()
    {
        [Components.CrateId] = 1, [Components.GatlingCrateId] = 1, [Components.GatlingCanId] = 4,
    };

    static IEnumerable<(string, ComponentDefinition?)> Mwp1Upgraded(VehicleDefinition mwp1) =>
        [.. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Tanks(mwp1, false), ("armour", Components.ScrapPlates)];
}
