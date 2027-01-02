using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The steam engine as it is drawn on the vehicles with a boiler.
/// </summary>
static class SteamEngineModel
{
    /// <summary>
    /// The steam engine of the vehicles with a boiler, the same on each: an open twin with the middle of its crankshaft at <paramref name="shaft"/>, its
    /// cylinders ahead and its flywheel on the left, its measures as in art/parts/steam/steamkit.py. It stands as it is drawn there and turns with the crank
    /// (<see cref="CrankTurns"/>), forward and back with the wheels, in step with the beats heard and the steam from the chimney.
    /// </summary>
    /// <remarks>
    /// A part's motions are turns at a steady rate, one after the other, so the rest is made of them. A crosshead's straight line: two circles of half the
    /// crank's throw, turning against each other. A rod's rocking: a whole turn about its own length and one back about an axis a little off it, twice,
    /// so that what they do sideways cancels. Both are the first term of the real motion, and miss it by less than a centimeter.
    /// </remarks>
    public static IEnumerable<VehiclePart> SteamEngine(Vector3 shaft, float size = 1)
    {
        const float side = 1.6f, crank = 0.9f, rod = 4, valveSide = 0.68f, eccentric = 0.32f, valveRod = 4.7f, valveHeight = 1.1f;

        VehiclePart Part(string name, Vector3 at, params ReadOnlySpan<(Vector3 Pivot, Vector3 Axis, float Way)> turns) =>
            new($"madbeep_steam_{name}.mesh") { Offset = at, Scale = size, Motion = Turns(turns) };

        // A rod from the shaft's crank (drawn turned by phase from the top, forward) to what runs along the line at that height over the shaft.
        VehiclePart Rod(string name, float x, float arm, float phase, float length, float height)
        {
            var axis = shaft + new Vector3(x * size, 0, 0);
            var pin = axis + Forward(phase) * (arm * size);
            float level = MathF.Asin(height / length), rocks = arm / (length * MathF.Cos(level)) / 2;
            var off = new Vector3(-rocks * MathF.Sin(phase), rocks * MathF.Cos(phase), 0);
            return Part(name, pin,
                (pin, Vector3.UnitZ, -1), (pin, Vector3.UnitZ + off, 1), (pin, Vector3.UnitZ, 1), (pin, Vector3.UnitZ + off with { X = -off.X }, -1),
                (pin, Vector3.UnitX, -1), (axis, Vector3.UnitX, 1)) with
            {
                Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitX, level - MathF.Asin((height - arm * MathF.Cos(phase)) / length)),
            };
        }

        yield return Part("engine", shaft);
        yield return Part("crank", shaft, (shaft, Vector3.UnitX, 1));
        foreach (int way in (int[])[-1, 1])
        {
            float phase = float.DegreesToRadians(way < 0 ? 30 : 120);
            yield return Rod("rod", way * side, crank, phase, rod, 0);
            Vector3 half = Forward(phase) * (crank / 2 * size), mirrored = half with { Y = -half.Y };
            yield return Part("slide", shaft + new Vector3(way * side, 0, crank * MathF.Sin(phase) + rod - crank * crank / (4 * rod)) * size,
                (shaft + half, Vector3.UnitX, -1), (shaft, Vector3.UnitX, 1), (shaft + mirrored, Vector3.UnitX, 1), (shaft, Vector3.UnitX, -1));
            yield return Rod("valve", way * valveSide, eccentric, phase + float.DegreesToRadians(100), valveRod, valveHeight);
        }

        static Vector3 Forward(float phase) => new(0, MathF.Cos(phase), MathF.Sin(phase));

        static PartMotion? Turns(ReadOnlySpan<(Vector3 Pivot, Vector3 Axis, float Way)> turns) => turns.IsEmpty
            ? null
            : new PartMotion(PartInput.Engine) { Pivot = turns[0].Pivot, Axis = turns[0].Axis, Turn = turns[0].Way * MathF.Tau, Then = Turns(turns[1..]) };
    }

    /// <summary>
    /// The same engine <paramref name="turned"/> about the middle of its crankshaft, where its cylinders lie another way than ahead.
    /// </summary>
    public static IEnumerable<VehiclePart> SteamEngine(Vector3 shaft, float size, Quaternion turned)
    {
        return SteamEngine(shaft, size).Select(p => p with { Offset = About(p.Offset), Rotation = turned * p.Rotation, Motion = Around(p.Motion) });

        Vector3 About(Vector3 point) => shaft + Vector3.Transform(point - shaft, turned);

        PartMotion? Around(PartMotion? motion) => motion is null
            ? null
            : motion with { Pivot = About(motion.Pivot), Axis = Vector3.Transform(motion.Axis, turned), Then = Around(motion.Then) };
    }
}
