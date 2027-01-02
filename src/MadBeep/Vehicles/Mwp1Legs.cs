using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The legs the MWP1 stands on, by the set in its legs' slot: how each bends, where its hips are and what frame it brings.
/// </summary>
static class Mwp1Legs
{
    /// <summary>
    /// The stock legs' form, two under the pelvis: what stands in the legs' slot bends and draws them its own way or replaces them.
    /// The step times and the speeds it runs at are left to the framework, which takes them from the legs' size: set by hand they
    /// were twice as quick as a walker of this size steps.
    /// </summary>
    static WalkerDefinition Walker()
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
    /// The MWP1 on the legs in its slot: the stock ones as they are, the reverse-joint ones bent backward with their own thighs
    /// and shins, a set of four with its frame.
    /// </summary>
    internal static VehicleDefinition OnLegs(VehicleDefinition d, ComponentDefinition legs)
    {
        var made = Shaped(d, legs);
        return made with { Walker = Components.Tuned(legs, made.Walker!) };
    }

    static VehicleDefinition Shaped(VehicleDefinition d, ComponentDefinition legs)
    {
        var walker = Walker();
        if (legs.Id == Components.SpiderLegs.Id)
            return OnFrame(d, "madbeep_mwp1_frame_spider.mesh", walker with { Legs = SpiderLegs(), Stand = 0.75f, StepHeight = 7 });
        if (legs.Id == Components.QuadLegs.Id)
            return OnFrame(d, "madbeep_mwp1_frame_quad.mesh", walker with { Legs = QuadLegs(), Stand = 0.85f, StepHeight = 7 });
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
    static VehicleDefinition OnFrame(VehicleDefinition d, string frame, WalkerDefinition walker) => d with
    {
        Walker = walker,
        Parts = [.. d.Parts, new VehiclePart(frame) { Offset = new Vector3(0, -16, -1) }],
    };

    /// <summary>
    /// The spider legs on the MWP1 (art/vehicles/mwp1/build.py has these numbers): three pairs of hips under the turrets of a
    /// cradle under the torso, each foot 2.6 m out from its hip (the end pairs' diagonally, the middle pair's straight out), the knee
    /// bent up and out about level with the hip and a long shin steeply down to a round clawed foot. They step as two tripods: the
    /// fore and hind legs of a side with the middle one of the other.
    /// </summary>
    static LegDefinition[] SpiderLegs()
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
    /// The quadruped legs on the MWP1 (art/vehicles/mwp1/build.py has these numbers): hips on the axles at the ends of a spine
    /// that reaches out ahead of the torso and behind it, the hind pair set wider than the fore one, so their feet pass each other.
    /// The fore knees bend forward, the hind ones backward; both legs of a side step together, a pace: trotting, a hind foot's step ended where the fore foot of its side stood.
    /// </summary>
    static LegDefinition[] QuadLegs()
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
}
