using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The drawn steam engine through a whole turn: its rods keep hold of the crank and of the crossheads, and what runs in a straight line does.
/// </summary>
public class SteamEngineTests
{
    [Theory]
    [InlineData(1, 0)]
    [InlineData(0.8f, 0)]
    [InlineData(0.6f, 90)]
    public void ItsRodsHoldTheCrankAndTheCrossheadsThroughAWholeTurn(float size, float degrees)
    {
        var shaft = new Vector3(1, 4, -6);
        var turned = Quaternion.CreateFromAxisAngle(Vector3.UnitY, float.DegreesToRadians(degrees));
        var parts = (degrees == 0 ? SteamEngineModel.SteamEngine(shaft, size) : SteamEngineModel.SteamEngine(shaft, size, turned)).ToArray();
        VehiclePart[] Of(string name) => [.. parts.Where(p => p.Mesh == $"madbeep_steam_{name}.mesh")];
        var crank = Of("crank").Single();
        float slip = 0.12f * size;

        // Where a point lies beside the line that a cylinder's rods move on.
        Vector2 Across(Vector3 point)
        {
            var own = Vector3.Transform(point - shaft, Quaternion.Inverse(turned)) + shaft;
            return new(own.X, own.Y);
        }

        for (float turn = 0; turn < 1; turn += 1f / 64)
        {
            // Where a point on a part drawn at rest is now; and the crank's own point that was there.
            Vector3 Now(VehiclePart part, Vector3 on) => Moved(part, part.Offset + Vector3.Transform(on * size, part.Rotation), turn);
            foreach (var (rod, slide) in Of("rod").Zip(Of("slide")))
            {
                Assert.True(Vector3.Distance(Now(rod, default), Moved(crank, rod.Offset, turn)) < 0.001f, $"a rod is off its crank at {turn}");
                Assert.True(Vector3.Distance(Now(rod, new Vector3(0, 0, 4)), Now(slide, default)) < slip, $"a rod is off its crosshead at {turn}");
                Assert.True(Vector2.Distance(Across(Now(slide, default)), Across(slide.Offset)) < 0.001f, $"a crosshead leaves its line at {turn}");
            }

            foreach (var valve in Of("valve"))
            {
                Assert.True(Vector3.Distance(Now(valve, default), Moved(crank, valve.Offset, turn)) < 0.001f, $"a valve's rod is off its eccentric at {turn}");
                Assert.True(Vector2.Distance(Across(Now(valve, Spindle)), Across(valve.Offset) with { Y = shaft.Y + 1.1f * size }) < slip, $"a valve's spindle leaves its line at {turn}");
            }
        }
    }

    /// <summary>
    /// The far end of a valve's rod, where its spindle begins (art/parts/steam/steamkit.py).
    /// </summary>
    static readonly Vector3 Spindle = new(0, 1.1f, MathF.Sqrt(4.7f * 4.7f - 1.1f * 1.1f));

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
