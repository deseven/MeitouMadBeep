using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The drawn steam engine through a whole turn: its rods keep hold of the crank and of the crossheads, and what runs in a straight line does.
/// </summary>
public class SteamEngineTests
{
    [Theory]
    [InlineData(1)]
    [InlineData(0.8f)]
    public void ItsRodsHoldTheCrankAndTheCrossheadsThroughAWholeTurn(float size)
    {
        var parts = MadBeepMod.SteamEngine(new Vector3(1, 4, -6), size).ToArray();
        VehiclePart[] Of(string name) => [.. parts.Where(p => p.Mesh == $"madbeep_steam_{name}.mesh")];
        var crank = Of("crank").Single();
        float slip = 0.12f * size;
        for (float turned = 0; turned < 14; turned += 0.25f)
        {
            // Where a point on a part drawn at rest is now; and the crank's own point that was there.
            Vector3 Now(VehiclePart part, Vector3 on) => Moved(part, part.Offset + Vector3.Transform(on * size, part.Rotation), turned);
            foreach (var (rod, slide) in Of("rod").Zip(Of("slide")))
            {
                Assert.True(Vector3.Distance(Now(rod, default), Moved(crank, rod.Offset, turned)) < 0.001f, $"a rod is off its crank at {turned}");
                Assert.True(Vector3.Distance(Now(rod, new Vector3(0, 0, 4)), Now(slide, default)) < slip, $"a rod is off its crosshead at {turned}");
                Assert.True(Vector2.Distance(Across(Now(slide, default)), Across(slide.Offset)) < 0.001f, $"a crosshead leaves its line at {turned}");
            }

            foreach (var valve in Of("valve"))
            {
                Assert.True(Vector3.Distance(Now(valve, default), Moved(crank, valve.Offset, turned)) < 0.001f, $"a valve's rod is off its eccentric at {turned}");
                Assert.True(Vector2.Distance(Across(Now(valve, Spindle)), Across(new Vector3(valve.Offset.X, 4 + 1.1f * size, 0))) < slip, $"a valve's spindle leaves its line at {turned}");
            }
        }
    }

    /// <summary>
    /// The far end of a valve's rod, where its spindle begins (art/steamkit.py).
    /// </summary>
    static readonly Vector3 Spindle = new(0, 1.1f, MathF.Sqrt(4.7f * 4.7f - 1.1f * 1.1f));

    static Vector2 Across(Vector3 point) => new(point.X, point.Y);

    /// <summary>
    /// Where the part's motions, one after the other, have taken the point after so many of the engine's turns.
    /// </summary>
    static Vector3 Moved(VehiclePart part, Vector3 point, float turned)
    {
        for (var motion = part.Motion; motion is not null; motion = motion.Then)
            point = motion.Pivot + Vector3.Transform(point - motion.Pivot, Quaternion.CreateFromAxisAngle(Vector3.Normalize(motion.Axis), motion.Turn * turned));
        return point;
    }
}
