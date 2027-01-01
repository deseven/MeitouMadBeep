using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The MWP1's weapon arm in every pose it can take (a turret at its elbow, <see cref="WeaponAiming"/>), held out as each set of legs has
/// it (<see cref="Components.Mwp1ArmHeld"/>): its gun pod with the guns' barrels and its yoke stay clear of the torso with its armour and
/// its stacks, of a pod on the back as tall as a launcher, of the other pods and the other arm, of every set of legs standing and stepping,
/// and of its own shoulder, upper arm and elbow, on both shoulders; its upper arm and elbow, which do not move, clear the legs too. Each set
/// holds the arm out no further and lets it point down no less than that takes. The parts are boxes standing for art/build_mwp1.py's
/// meshes (ARM_*, MadBeepMod.Mwp1ArmShoulderBox, Mwp1UpperArmHalf, Mwp1ArmElbowHousing, Mwp1ArmYoke and Mwp1ArmPod), the torso and the
/// legs' frames boxes over its shapes, each leg capsules from its hip through its knee to its ankle as the framework stands it, a ball for
/// its foot.
/// </summary>
public class Mwp1ArmTests
{
    /// <summary>
    /// How far apart they keep at least (units): a margin over the stand-ins.
    /// </summary>
    const float Clearance = 0.5f;
    /// <summary>
    /// The poses' step (degrees), the spacing of the points on the arm's boxes (units), how much less a set's raise or how much deeper
    /// its downward limit must fail (degrees), and how far off what is reported (units: what lies further counts as that far).
    /// </summary>
    const float StepDegrees = 2.5f, Spacing = 1.2f, RaiseStep = 5, DownStep = 2.5f, Far = 6;

    static readonly VehicleDefinition s_mwp1 = MadBeepMod.Catalogue.Value.Vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id);

    /// <summary>
    /// Each gun's barrel out of the pod's front (the gun's jacket, barrel and muzzle brake round its place's axis, to the muzzle), from its place.
    /// </summary>
    static readonly (Vector3 Low, Vector3 High) Barrel = (new(-0.55f, -0.55f, 7), new(0.55f, 0.55f, 12.9f));

    /// <summary>
    /// The torso, its armour, nose and stacks as boxes (art/mwp1_torso.py and mwp1_armour.py, the heaviest tier, the cut front corners in
    /// steps), and a pod on the back as tall as a launcher over the roof's rear (2 m wide, 1.5 m deep and tall).
    /// </summary>
    static readonly (Vector3 Low, Vector3 High)[] Body =
    [
        (new(-18.6f, -12, -15), new(18.6f, 12, 8)), (new(-16.6f, -12, 8), new(16.6f, 11.5f, 11)), (new(-13, -11, 11), new(13, 10, 15)),
        (new(-18.6f, -9, 8), new(18.6f, 12, 9.2f)), (new(-18.2f, -9, 9.2f), new(18.2f, 12, 10.5f)), (new(-16.9f, -9, 10.5f), new(16.9f, 11.5f, 11.9f)),
        (new(-15.5f, -9, 11.9f), new(15.5f, 11, 13.2f)), (new(-14.2f, -9, 13.2f), new(14.2f, 10.5f, 14.4f)),
        (new(-7.5f, -9, 10), new(7.5f, 9, 19.5f)), (new(-8.5f, 9, -14.5f), new(8.5f, 21, -10)),
        (new(-10, 12, -16), new(10, 27, -1)),
    ];

    /// <summary>
    /// The frames the sets of four and six legs bring under the torso, as boxes over them.
    /// </summary>
    static readonly Dictionary<string, (Vector3 Low, Vector3 High)> Frames = new()
    {
        [Components.SpiderLegs.Id] = (new(-18.4f, -16, -19.5f), new(18.4f, -9.4f, 17.5f)),
        [Components.QuadLegs.Id] = (new(-12.6f, -20, -23), new(12.6f, -9.5f, 21.5f)),
    };

    const float ThighRadius = 4.8f, ShinRadius = 5.5f, FootRadius = 6.5f, KneeCap = 4;

    static IEnumerable<ComponentDefinition> LegSetsFitted() => MadBeepMod.Catalogue.Value.Components.Where(c => c.Kind == Components.Legs);

    public static TheoryData<string> LegSets() => [.. LegSetsFitted().Select(c => c.Id)];

    [Fact]
    public void EverySetOfLegsSaysHowItHoldsTheArms() =>
        Assert.All(LegSetsFitted(), legs => Assert.True(Components.Mwp1ArmHeld.ContainsKey(legs.Id), $"{legs.Id} says nothing of the arms"));

    [Theory]
    [MemberData(nameof(LegSets))]
    public void TheArmsClearTheBodyThePodsAndTheLegsInEveryPoseAsTheLegsHoldThem(string legs)
    {
        var (d, limbs) = Fitted(legs);
        var stations = d.Stations.Where(s => s.Definition.Id == "arm").ToArray();
        Assert.Equal(2, stations.Length);
        var held = Components.Mwp1ArmHeld[legs];

        foreach (var station in stations)
        {
            var (worst, pose) = Worst(d, legs, station, limbs);
            Assert.True(worst >= Clearance, $"{station.Id} on {legs}: {worst:0.00} units clear at {pose}");
            float side = MathF.Sign(station.Definition.Position.X);
            Assert.Equal(held.Down * MathF.PI / 180, station.Carriage!.Down, 4);
            Assert.Equal(MadBeepMod.Mwp1ArmElbow(held) with { X = side * MadBeepMod.Mwp1ArmElbow(held).X }, station.Carriage.Pivot);
        }
    }

    [Theory]
    [MemberData(nameof(LegSets))]
    public void EachSetHoldsTheArmsOutNoFurtherAndDownNoLessThanItsLegsTake(string legs)
    {
        var (d, limbs) = Fitted(legs);
        var station = d.Stations.First(s => s.Definition.Id == "arm");
        var held = Components.Mwp1ArmHeld[legs];

        if (held.Raise >= RaiseStep)
            Assert.True(Worst(d, legs, Held(station, held with { Raise = held.Raise - RaiseStep }), limbs).Worst < Clearance,
                $"{legs} would clear the arms held {held.Raise - RaiseStep} degrees out");

        if (held.Down < 75)
            Assert.True(Worst(d, legs, Held(station, held with { Down = held.Down + DownStep }), limbs).Worst < Clearance,
                $"{legs} would clear the arms pointing {held.Down + DownStep} degrees down");
    }

    /// <summary>
    /// The assault fit on <paramref name="legs"/>, and its legs standing and stepping.
    /// </summary>
    static (VehicleDefinition, List<(Vector3, Vector3, float)>) Fitted(string legs)
    {
        var d = s_mwp1.WithInstalled(s_mwp1.Template("assault")!).With("legs", MadBeepMod.Catalogue.Value.Components.Single(c => c.Id == legs));
        Assert.Null(d.Problem());
        return (d, Limbs(d.Walker!, moving: true));
    }

    /// <summary>
    /// <paramref name="station"/> (a left or right arm's) held as <paramref name="held"/> has it (as MadBeepMod.Mwp1Armed makes it).
    /// </summary>
    static WeaponStation Held(WeaponStation station, ArmHold held)
    {
        const float degrees = MathF.PI / 180;
        var carriage = station.Carriage!;
        float side = MathF.Sign(carriage.Pivot.X);
        var elbow = MadBeepMod.Mwp1ArmElbow(held);
        var made = carriage with
        {
            Pivot = elbow with { X = side * elbow.X }, Down = held.Down * degrees,
            Left = (side > 0 ? held.In : held.Out) * degrees, Right = (side > 0 ? held.Out : held.In) * degrees,
        };
        return station with { Definition = station.Definition with { Carriage = made } };
    }

    /// <summary>
    /// The arm's parts that do not move, in the station's frame: its shoulder, its upper arm (a box along its line, turned out as it is
    /// held) and its elbow's housing; and the upper arm's own frame.
    /// </summary>
    static (Vector3[] Shoulder, Vector3[] Upper, Matrix4x4 UpperFrame, Vector3[] Elbow) Still(WeaponStation station)
    {
        var carriage = station.Carriage!;
        float side = MathF.Sign(carriage.Pivot.X);
        var shoulder = Components.Mwp1ArmShoulder with { X = side * Components.Mwp1ArmShoulder.X };
        var line = carriage.Pivot - shoulder;
        float raise = MathF.Atan2(MathF.Abs(line.X), -line.Y);
        var half = MadBeepMod.Mwp1UpperArmHalf;
        var upper = Points((new(-half.X, -(line.Length() - MadBeepMod.Mwp1ArmElbowHousing.X), -half.Y), new(half.X, 0, half.Y)), 1);
        var frame = Matrix4x4.CreateRotationZ(side * raise) * Matrix4x4.CreateTranslation(shoulder);
        var housing = MadBeepMod.Mwp1ArmElbowHousing;
        var elbow = Points((new(-housing.X, housing.Y, -housing.X), new(housing.X, housing.Z, housing.X)), 1).Select(p => p + carriage.Pivot).ToArray();
        return (Points(MadBeepMod.Mwp1ArmShoulderBox, side), [.. upper.Select(p => Vector3.Transform(p, frame))], frame, elbow);
    }

    /// <summary>
    /// Points over the gun pod and its barrels (by the station's places), in its frame; and over the yoke, in the turning frame.
    /// </summary>
    static (Vector3[] Pod, Vector3[] Yoke) Moving(WeaponStation station, float side)
    {
        var pod = Points(MadBeepMod.Mwp1ArmPod, side).ToList();
        foreach (var place in station.Definition.Places)
            pod.AddRange(Points((place.Position + Barrel.Low, place.Position + Barrel.High), 1));
        return ([.. pod], Points(MadBeepMod.Mwp1ArmYoke, side));
    }

    /// <summary>
    /// The least clearance of <paramref name="station"/>'s arm over every pose, and that pose: its moving parts from everything round it
    /// and from its own still parts, its still parts from the legs.
    /// </summary>
    static (float Worst, string Pose) Worst(VehicleDefinition d, string legs, WeaponStation station, List<(Vector3, Vector3, float)> limbs)
    {
        var carriage = station.Carriage!;
        float side = MathF.Sign(station.Definition.Position.X);
        var frame = WeaponAiming.Station(station.Definition);
        var (pod, yoke) = Moving(station, side);
        var still = Still(station);
        var own = OwnBoxes(station, still);
        var boxes = Obstacles(d, legs, side);
        var frames = Frames.TryGetValue(legs, out var f) ? new List<(Vector3, Vector3)> { f } : [];
        (float, string) worst = (MathF.Min(Clear(still.Upper, frame, side, frames, limbs), Clear(still.Elbow, frame, side, frames, limbs)), "still");
        foreach (float yaw in Range(-carriage.Left, carriage.Right))
            foreach (float pitch in Range(-carriage.Down, carriage.Up))
            {
                var riding = WeaponAiming.Riding(carriage, yaw, pitch);
                var turned = WeaponAiming.Turned(carriage, yaw, pitch);
                float clear = MathF.Min(Clear(pod, riding * frame, side, boxes, limbs), Clear(yoke, turned * frame, side, boxes, limbs));
                clear = MathF.Min(clear, MathF.Min(Own(pod, riding, own, still, carriage.Pivot), Own(yoke, turned, [own[0]], still)));
                if (clear < worst.Item1) worst = (clear, $"turn {yaw * 180 / MathF.PI:0.0}, tilt {pitch * 180 / MathF.PI:0.0}");
            }

        return worst;
    }

    /// <summary>
    /// The arm's shoulder as a box in the station's frame.
    /// </summary>
    static List<(Vector3 Low, Vector3 High)> OwnBoxes(WeaponStation station, (Vector3[] Shoulder, Vector3[] Upper, Matrix4x4 UpperFrame, Vector3[] Elbow) still) =>
        [(still.Shoulder.Aggregate(Vector3.Min), still.Shoulder.Aggregate(Vector3.Max))];

    /// <summary>
    /// How far <paramref name="points"/> in <paramref name="frame"/> keep from the arm's own still parts: <paramref name="boxes"/>, the
    /// upper arm in its frame and, with <paramref name="elbow"/> (the turret's pivot), the elbow's round housing about it.
    /// </summary>
    static float Own(Vector3[] points, Matrix4x4 frame, List<(Vector3 Low, Vector3 High)> boxes, (Vector3[] Shoulder, Vector3[] Upper, Matrix4x4 UpperFrame, Vector3[] Elbow) still,
        Vector3? elbow = null)
    {
        var housing = MadBeepMod.Mwp1ArmElbowHousing;
        Matrix4x4.Invert(still.UpperFrame, out var back);
        var upper = (still.Upper.Select(p => Vector3.Transform(p, back)).Aggregate(Vector3.Min), still.Upper.Select(p => Vector3.Transform(p, back)).Aggregate(Vector3.Max));
        float least = Far;
        foreach (var p in points.Select(p => Vector3.Transform(p, frame)))
        {
            least = MathF.Min(least, FromBox(Vector3.Transform(p, back), upper.Item1, upper.Item2));
            foreach (var (low, high) in boxes) least = MathF.Min(least, FromBox(p, low, high));
            if (elbow is { } e)
            {
                var d = p - e;
                float round = MathF.Sqrt(d.X * d.X + d.Z * d.Z) - housing.X, upright = MathF.Max(housing.Y - d.Y, d.Y - housing.Z);
                least = MathF.Min(least, round > 0 && upright > 0 ? MathF.Sqrt(round * round + upright * upright) : MathF.Max(round, upright));
            }
        }

        return least;
    }

    /// <summary>
    /// A box of the left arm's mirrored to <paramref name="side"/>.
    /// </summary>
    static (Vector3, Vector3) Mirrored((Vector3 Low, Vector3 High) box, float side) =>
        (Vector3.Min(box.Low with { X = side * box.Low.X }, box.High with { X = side * box.High.X }),
         Vector3.Max(box.Low with { X = side * box.Low.X }, box.High with { X = side * box.High.X }));

    static IEnumerable<float> Range(float from, float to)
    {
        float step = StepDegrees * MathF.PI / 180;
        for (float a = from; a < to; a += step) yield return a;
        yield return to;
    }

    /// <summary>
    /// How far <paramref name="points"/> in <paramref name="frame"/> keep from the boxes and the legs and from the middle of the body
    /// (where the other arm, its mirror, would be met), at most <see cref="Far"/>.
    /// </summary>
    static float Clear(Vector3[] points, Matrix4x4 frame, float side, List<(Vector3 Low, Vector3 High)> boxes, List<(Vector3 A, Vector3 B, float R)> limbs)
    {
        var at = points.Select(p => Vector3.Transform(p, frame)).ToArray();
        Vector3 low = at[0], high = at[0];
        foreach (var p in at) (low, high) = (Vector3.Min(low, p), Vector3.Max(high, p));

        float least = MathF.Min(Far, side > 0 ? low.X : -high.X);
        foreach (var (a, b, r) in limbs)
        {
            if (Outside(Vector3.Min(a, b) - new Vector3(r + Far), Vector3.Max(a, b) + new Vector3(r + Far), low, high)) continue;

            foreach (var p in at) least = MathF.Min(least, FromSegment(p, a, b) - r);
        }

        foreach (var (bl, bh) in boxes)
        {
            if (Outside(bl - new Vector3(Far), bh + new Vector3(Far), low, high)) continue;

            foreach (var p in at) least = MathF.Min(least, FromBox(p, bl, bh));
        }

        return least;
    }

    static bool Outside(Vector3 lowA, Vector3 highA, Vector3 lowB, Vector3 highB) =>
        lowA.X > highB.X || lowB.X > highA.X || lowA.Y > highB.Y || lowB.Y > highA.Y || lowA.Z > highB.Z || lowB.Z > highA.Z;

    /// <summary>
    /// How far <paramref name="p"/> is outside a box (negative: how deep inside).
    /// </summary>
    static float FromBox(Vector3 p, Vector3 low, Vector3 high)
    {
        var outside = Vector3.Max(Vector3.Max(low - p, p - high), Vector3.Zero);
        if (outside != Vector3.Zero) return outside.Length();

        var inside = Vector3.Min(p - low, high - p);
        return -MathF.Min(inside.X, MathF.Min(inside.Y, inside.Z));
    }

    static float FromSegment(Vector3 p, Vector3 a, Vector3 b)
    {
        var ab = b - a;
        float t = ab.LengthSquared() > 0 ? Math.Clamp(Vector3.Dot(p - a, ab) / ab.LengthSquared(), 0, 1) : 0;
        return Vector3.Distance(p, a + t * ab);
    }

    /// <summary>
    /// Points over the faces of a box of the left arm's, mirrored to <paramref name="side"/>.
    /// </summary>
    static Vector3[] Points((Vector3 Low, Vector3 High) box, float side)
    {
        var points = new List<Vector3>();
        var (low, high) = box;
        var size = high - low;
        int nx = (int)MathF.Ceiling(size.X / Spacing), ny = (int)MathF.Ceiling(size.Y / Spacing), nz = (int)MathF.Ceiling(size.Z / Spacing);
        for (int i = 0; i <= nx; i++)
            for (int j = 0; j <= ny; j++)
                for (int k = 0; k <= nz; k++)
                {
                    if (i != 0 && i != nx && j != 0 && j != ny && k != 0 && k != nz) continue;

                    var p = low + size * new Vector3((float)i / nx, (float)j / ny, (float)k / nz);
                    points.Add(p with { X = side * p.X });
                }

        return [.. points];
    }

    /// <summary>
    /// What the arm on <paramref name="side"/> must keep clear of: the body, the other pods (the definition's boxes on the other side and
    /// behind) and the legs' frame.
    /// </summary>
    static List<(Vector3, Vector3)> Obstacles(VehicleDefinition d, string legs, float side)
    {
        var boxes = Body.ToList();
        foreach (var box in d.Boxes.Where(b => b.Centre.X * side < 19))
            boxes.Add((box.Centre - box.Size / 2, box.Centre + box.Size / 2));
        if (Frames.TryGetValue(legs, out var frame)) boxes.Add(frame);

        return boxes;
    }

    /// <summary>
    /// The framework's figures for a walker's steps (WalkerDefinition and WalkerDynamics, internal there): gravity, how much lower its body
    /// goes running fully, the shares of its stride a step puts a foot ahead of its hip and leaves it behind (walking, running), the share
    /// of the room along its line and round the body a foot uses, how far apart soles are kept, and the Froude numbers its run starts and
    /// is full at.
    /// </summary>
    const float Gravity = 98.1f, RunCrouch = 0.06f, WalkShare = 0.8f, RunAhead = 0.7f, RunBehind = 0.95f, AlongShare = 0.8f, FootClear = 1.2f,
        RunFroude = 0.5f, FullFroude = 2;

    /// <summary>
    /// Each leg as the framework stands it (its hip over its ankle at its stand, out by its splay, the knee bent its way) and, moving, as
    /// it steps: walking and running as fully as its pace lets it (lower, its foot lifted higher), its foot anywhere from as far behind
    /// its place as a step leaves it to as far ahead as one puts it, as high as a step lifts it and as far round the body as its room
    /// lets it turn on the spot. Each pose's thigh, its shin carried on past the knee for its cap, and its foot.
    /// </summary>
    static List<(Vector3, Vector3, float)> Limbs(WalkerDefinition walker, bool moving)
    {
        var limbs = new List<(Vector3, Vector3, float)>();
        float hips = walker.Legs.Average(l => Rise(l, walker.Stand) + l.Ankle);
        float start = walker.RunFrom ?? MathF.Sqrt(RunFroude * Gravity * hips), full = walker.RunFull ?? MathF.Sqrt(FullFroude * Gravity * hips);
        float t = Math.Clamp((walker.Pace - start) / (full - start), 0, 1), most = t * t * (3 - 2 * t);
        foreach (var leg in walker.Legs)
        {
            var (along, round) = Room(walker, leg);
            var poses = new List<(float Stand, float Off, float Lift, float Round)> { (walker.Stand, 0, 0, 0) };
            if (moving)
                foreach (float run in (float[])[0, most])
                {
                    float stand = walker.Stand - RunCrouch * run, stride = Stride(leg, stand), lift = walker.StepHeight + walker.RunLift * run * (leg.Thigh + leg.Shin);
                    float ahead = MathF.Min(stride * float.Lerp(WalkShare, RunAhead, run), along), behind = MathF.Min(stride * float.Lerp(WalkShare, RunBehind, run), along);
                    for (int i = 0; i <= 6; i++)
                        foreach (float lifted in (float[])[0, lift / 2, lift])
                            foreach (float turn in (float[])[-round, 0, round])
                                poses.Add((stand, float.Lerp(-behind, ahead, i / 6f), lifted, turn));
                }

            foreach (var (stand, off, lifted, turn) in poses)
            {
                var place = Vector3.Transform(new Vector3(leg.Hip.X + leg.Splay.X, 0, leg.Hip.Z + leg.Splay.Y), Matrix4x4.CreateRotationY(turn));
                var ankle = new Vector3(place.X, leg.Hip.Y - Rise(leg, stand) + lifted, place.Z + off);
                var knee = Knee(leg, ankle);
                limbs.Add((leg.Hip, knee, ThighRadius));
                limbs.Add((knee + Vector3.Normalize(knee - ankle) * KneeCap, ankle, ShinRadius));
                limbs.Add((ankle, ankle, FootRadius));
            }
        }

        return limbs;
    }

    /// <summary>
    /// The knee of <paramref name="leg"/> with its ankle at <paramref name="ankle"/>, bent its way.
    /// </summary>
    static Vector3 Knee(LegDefinition leg, Vector3 ankle)
    {
        float reach = MathF.Min(Vector3.Distance(leg.Hip, ankle), leg.Thigh + leg.Shin - 1e-3f);
        var down = Vector3.Normalize(ankle - leg.Hip);
        var front = leg.Knee == KneeBend.Outward ? Vector3.UnitY : Vector3.UnitZ;
        var bend = Vector3.Normalize(front - down * Vector3.Dot(front, down));
        float cos = Math.Clamp((leg.Thigh * leg.Thigh + reach * reach - leg.Shin * leg.Shin) / (2 * leg.Thigh * reach), -1, 1);
        return leg.Hip + down * (leg.Thigh * cos) + bend * (leg.Thigh * MathF.Sqrt(1 - cos * cos) * (leg.Knee == KneeBend.Backward ? -1 : 1));
    }

    /// <summary>
    /// How high a hip stands over its ankle with the leg stretched to <paramref name="stand"/> of its length, and how far ahead or behind its
    /// place its foot may stand (the framework's Rise and Stride).
    /// </summary>
    static float Rise(LegDefinition leg, float stand)
    {
        float reach = stand * (leg.Thigh + leg.Shin);
        return MathF.Sqrt(MathF.Max(0, reach * reach - leg.Splay.LengthSquared()));
    }

    static float Stride(LegDefinition leg, float stand)
    {
        float reach = leg.Thigh + leg.Shin, rise = Rise(leg, stand);
        return MathF.Max(0, MathF.Sqrt(MathF.Max(0, reach * reach - rise * rise - leg.Splay.X * leg.Splay.X)) - MathF.Abs(leg.Splay.Y));
    }

    /// <summary>
    /// The room the other legs leave the foot of <paramref name="leg"/> (the framework's Room): how far ahead or behind its place it may
    /// stand before the feet of another group in its line, and how far round the body's middle (radians) before the foot next to it.
    /// </summary>
    static (float Along, float Round) Room(WalkerDefinition walker, LegDefinition leg)
    {
        static Vector2 Stood(LegDefinition l) => new(l.Hip.X + l.Splay.X, l.Hip.Z + l.Splay.Y);
        var place = Stood(leg);
        float along = float.MaxValue, round = MathF.PI;
        foreach (var other in walker.Legs.Where(l => l != leg))
        {
            var theirs = Stood(other);
            float wide = FootClear * (leg.Sole.X + other.Sole.X) / 2, far = FootClear * (leg.Sole.Y + other.Sole.Y) / 2;
            if (other.Group != leg.Group && MathF.Abs(theirs.X - place.X) < wide && theirs.Y != place.Y)
                along = MathF.Min(along, AlongShare * MathF.Max(0, (MathF.Abs(theirs.Y - place.Y) - far) / 2));

            float radius = MathF.Min(place.Length(), theirs.Length());
            if (radius < 1) continue;

            var way = Vector2.Normalize(theirs - place);
            float clear = MathF.Abs(way.X) * wide + MathF.Abs(way.Y) * far;
            float between = MathF.Abs(MathF.IEEERemainder(MathF.Atan2(theirs.X, theirs.Y) - MathF.Atan2(place.X, place.Y), MathF.Tau));
            round = MathF.Min(round, MathF.Max(0, (between - clear / radius) / 2));
        }

        return (along, round);
    }
}
