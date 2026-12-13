using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

public sealed partial class MadBeepMod
{
    /// <summary>
    /// The MWP1: a two-legged walker of about 20 t welded from scrap, 7.2 m tall (art/build_mwp1.py makes its meshes and has
    /// these numbers). A wide torso (its physics box 36 by 24 by 30) with a nose cockpit for its one pilot, held in; a pelvis under it with
    /// the hips, and two legs of 4.8 m on splayed feet 1.1 by 2 m, which are a component (<see cref="Mwp1Slots"/>): the stock ones bend
    /// forward at the knee, and it takes sets of four legs as well. It walks on the framework's legs at the
    /// pace of its size, running from 17 km/h and fully at 33; its engine sets its top speed (64 km/h stock, under the 69 its run allows),
    /// it turns on the spot, and it falls over when shoved too hard, on steep or broken ground or by stepping off an edge, after which only
    /// Recover stands it up.
    /// A pod hangs on each shoulder and on its back (a turret pod or a cargo box, <see cref="Mwp1Pod"/>): its cargo is in the boxes it carries,
    /// none without. No gearbox: its legs are its gears. An 11.7 t chassis: its stock V12 diesel, legs, cargo box on its back and fuel tank make it 19.6 t, 20 t with the tank full.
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
            Seats = [new SeatDefinition(new Vector3(0, -4, 7)) { Clip = Poses.Sit, Name = "Pilot", Driver = true }],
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
    /// A pod slot of the MWP1 at <paramref name="place"/> (<paramref name="id"/> names its meshes, art/build_mwp1.py), taking a turret pod
    /// or a cargo box; empty, it shows the bare joint. The turret pod's three gunners sit inside it facing out, held in, each manning a
    /// turret on its roof (<paramref name="gunners"/>: the one on the cupola by the body, at the +w corner, at the -w corner). A cargo
    /// box's grids are added to those the other boxes already give (the framework takes one component's storage only). Each pod brings
    /// a box of its own.
    /// </summary>
    static SlotDefinition Mwp1Pod(string id, Mwp1PodPlace place, string[] gunners, Vector2 point, Vector2 box)
    {
        (float U, float V, float W, float Turn)[] turrets = [(3.9f, 12, 0, 0), (8.3f, 7.2f, 6.6f, MathF.PI / 4), (8.3f, 7.2f, -6.6f, -MathF.PI / 4)];
        float[] seats = [0, 6, -6];
        Vector3 Sized(Vector3 size) => Vector3.Abs(place.At(size.X, size.Y, size.Z));
        return new SlotDefinition(id)
        {
            Kind = Components.Pod, Width = 10, Height = 10, Mount = place.Mount, Point = point, Box = box,
            Adapt = pod => Fitted(
                (Components.Mwp1TurretPod, [new($"madbeep_mwp1_turrets_{id}.mesh")],
                [
                    .. turrets.Select((t, i) => new SeatDefinition(place.At(5.5f, -8, seats[i]))
                    {
                        Name = gunners[i], Yaw = place.Yaw(0), Side = place.At(1, 0, seats[i]).X < 0 ? -1 : 1,
                        Turret = Mount(place.At(t.U, t.V, t.W), place.Yaw(t.Turn)),
                    }),
                ]),
                (Components.Mwp1CargoPod, [new($"madbeep_mwp1_cargo_{id}.mesh")], null))(pod) with { Inventory = null },
            Fit = (d, pod) =>
            {
                bool cargo = pod.Id == Components.Mwp1CargoPod.Id;
                var made = d with
                {
                    Boxes =
                    [
                        .. d.Boxes,
                        new BodyBox(place.Mount + place.At(cargo ? 5.4f : 5.6f, cargo ? -0.2f : 1, 0), Sized(cargo ? new(9.8f, 14.2f, 19) : new(10, 19, 19))),
                    ],
                };
                return cargo && Components.Mwp1CargoPod.Inventory is { } grid
                    ? made with { Inventory = d.Inventory is { } held && held with { Count = grid.Count } == grid ? held with { Count = held.Count + grid.Count } : grid }
                    : made;
            },
        };
    }

    /// <summary>
    /// Where the rows of boxes over and under the MWP1's picture stand (columns from its middle): moved toward the tank's box beside it
    /// on the left, so that the rows and that column fit the doll's room together.
    /// </summary>
    const float Mwp1Rows = -0.34f;

    /// <summary>
    /// The MWP1's slots: its engine (the heavy bay, laid across low in the back of the torso, where the longest heavy engine stays inside
    /// the body) and its legs, both needed; a pod on each shoulder and on the back, and armour of every tier. The legs are drawn by
    /// the framework between the hips and the feet, not at the slot's mount (the middle between the hips): the reverse-joint ones bend
    /// backward at the knee and have their own thighs and shins (art/build_mwp1.py), the many-legged sets replace the legs
    /// altogether (<see cref="Mwp1OnFrame"/>). With the slot empty it is no walker: a cabin lying on its pelvis.
    /// </summary>
    static SlotDefinition[] Mwp1Slots()
    {
        var engine = new Vector3(0, -9.5f, -7);
        string[] leftGunnerNames = ["Left top gunner", "Left front gunner", "Left rear gunner"];
        string[] rightGunnerNames = ["Right top gunner", "Right front gunner", "Right rear gunner"];
        string[] backGunnerNames = ["Back top gunner", "Back left gunner", "Back right gunner"];
        return
        [
            Components.EngineBay("engine", "Engine", EngineTier.Heavy) with
            {
                Required = true, Stock = Components.V12Diesel,
                Mount = engine, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.PI / 2),
                Point = OnTop("mwp1", 0, -7), Box = Under("mwp1", Mwp1Rows - 1),
                Fit = (d, _) => Voiced(d, 4, 2500),
            },
            // In the torso beside the engine.
            .. Tanked(EngineTier.Heavy, (new Vector3(-9, -2, -8), OnTop("mwp1", -8, -8), Beside("mwp1", -1, -8))),
            new SlotDefinition("legs")
            {
                Name = "Legs", Kind = Components.Legs, Width = 12, Height = 14, Required = true, Stock = Components.ForwardLegs, Draws = false,
                Mount = new Vector3(0, -16, -1), Point = OnTop("mwp1", 11, -1), Box = Under("mwp1", Mwp1Rows + 1),
                Fit = Mwp1OnLegs,
            },
            Mwp1Pod("left", new(new Vector3(19, 4, -1), Vector3.UnitX, Vector3.UnitZ), leftGunnerNames, OnTop("mwp1", 17.5f, -1), Over("mwp1", Mwp1Rows + 1))
                with { Name = "Left side" },
            Mwp1Pod("right", new(new Vector3(-19, 4, -1), -Vector3.UnitX, Vector3.UnitZ), rightGunnerNames, OnTop("mwp1", -17.5f, -1), Over("mwp1", Mwp1Rows - 1))
                with { Name = "Right side" },
            Mwp1Pod("back", new(new Vector3(0, 4, -15.5f), -Vector3.UnitZ, Vector3.UnitX), backGunnerNames, OnTop("mwp1", 0, -15.5f), Under("mwp1", Mwp1Rows))
                with { Name = "Back", Stock = Components.Mwp1CargoPod },
            Armoured("mwp1", OnTop("mwp1", 0, 8), Over("mwp1", Mwp1Rows), 600, 1500, 3500),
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
    /// top one; and a fit per role: cargo (three cargo boxes on the quadruped legs, the long-range tank, armor plates), assault (three turret
    /// pods of harpoon mkII's and double-barrel ones on the spider legs under heavy plating, the V20 diesel with a twin turbo and two
    /// generators for them), balanced (a turret pod of the same mix and two cargo boxes on its stock legs under armor plates, the V16 diesel
    /// with a twin turbo) and scout (nothing on it, its back's cargo box off too, on the reverse-joint legs: every heavy engine reaches
    /// their pace on the flat, so a tuned V16 diesel for power to spare on slopes and fuel injection with the long-range tank for its range).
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
            .. Engine("engine", Components.V20Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyIntercooler, EngineUpgrades.HeavyGenerator, EngineUpgrades.HeavyGenerator),
            .. Tanks(mwp1, true), ("legs", Components.SpiderLegs), ("armour", Components.HeavyPlating),
            ("left", Components.Mwp1TurretPod), .. Armed("left", Mwp1Guns),
            ("right", Components.Mwp1TurretPod), .. Armed("right", Mwp1Guns),
            ("back", Components.Mwp1TurretPod), .. Armed("back", Mwp1Guns),
        ]),
        Template(mwp1, "balanced",
        [
            .. Mwp1Upgraded(mwp1), .. Engine("engine", Components.V16Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection),
            .. Tanks(mwp1, true), ("armour", Components.ArmourPlates),
            ("left", Components.Mwp1TurretPod), .. Armed("left", Mwp1Guns), ("right", Components.Mwp1CargoPod),
        ]),
        Template(mwp1, "scout",
        [
            .. Engine("engine", Components.V16Diesel, EngineUpgrades.HeavyTwinTurbo, EngineUpgrades.HeavyInjection, EngineUpgrades.HeavyFuelInjection),
            .. Tanks(mwp1, true), ("legs", Components.ReverseLegs), ("back", null),
        ]),
    ];

    /// <summary>
    /// A turret pod's guns: two harpoon mkII's for range and a double-barrel one between them.
    /// </summary>
    static readonly ComponentDefinition[] Mwp1Guns = [Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret, Components.HarpoonTurretMk2];

    static IEnumerable<(string, ComponentDefinition?)> Mwp1Upgraded(VehicleDefinition mwp1) =>
        [.. Engine("engine", Components.V16Diesel, LightTune(EngineTier.Heavy)), .. Tanks(mwp1, false), ("armour", Components.ScrapPlates)];
}
