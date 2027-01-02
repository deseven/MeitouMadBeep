using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// A launcher of shells in salvoes (<see cref="SalvoLauncher"/>), as data: a magazine of <see cref="Tubes"/>, each loaded with one of
/// <see cref="Ammo"/> from the vehicle's ammo store every <see cref="ReloadSeconds"/>; once full (or with what it has once the store is empty) it
/// fires all its loaded tubes in a ripple, one every <see cref="SalvoInterval"/> in the tubes' order, every shell solved for the aim point and
/// launched off it by an error of its own (<see cref="Error"/>), so the salvo spreads the more the further it goes (<see cref="Spread"/>). Its
/// carriage is lofted (the framework's <see cref="WeaponFacts.Elevation"/>, the shell's elevation) and it takes no target nearer than
/// <see cref="MinRange"/>. It fires only into a crowd: at least <see cref="MinTargets"/> hostiles within the burst's reach and the salvo's
/// spread of the aim point that no building shelters from where its shells would burst (on a roof over the point, if one is in their way),
/// and none of the operator's own side within the same, sheltered or not (the framework's <see cref="StationTick.Crowd(Vector3, float, float)"/>).
/// </summary>
/// <param name="Shell">What it launches.</param>
sealed record SalvoDefinition(ShellDefinition Shell)
{
    /// <summary>
    /// How many shells a salvo holds, the seconds between two launches of one (the default four ticks: ten leave over 1.2 s; one under a tick
    /// sends several in a tick, in order), and the seconds one tube takes to load.
    /// </summary>
    public int Tubes { get; init; } = 10;
    public float SalvoInterval { get; init; } = 4f / 30;
    public float ReloadSeconds { get; init; } = 2;
    /// <summary>
    /// A shell's launch error at most (<see cref="Error"/>): its speed's share, and its bearing's and elevation's angles (radians). Over a level
    /// range a speed's share moves the landing along by about twice that share of the range and a bearing's angle across by the range times it,
    /// while the elevation near 45 degrees barely moves it: at the defaults half the shells land within 4.5% of the range of the aim point, nine
    /// tenths within 6% and all within 6.5% (1.3, 1.8 and 2 m at 30 m; 4, 5.4 and 5.9 m at 90 m; 6.7, 9 and 9.8 m at 150 m).
    /// </summary>
    public float SpeedSpread { get; init; } = 0.032f;
    public float BearingSpread { get; init; } = 0.064f;
    public float ElevationSpread { get; init; } = 0.02f;
    /// <summary>
    /// The furthest and the nearest it shoots at (units; the nearest measured level from its station).
    /// </summary>
    public float Range { get; init; } = 1500;
    public float MinRange { get; init; } = 300;
    /// <summary>
    /// The fewest hostiles within what a salvo covers round the aim point (the burst's reach and the salvo's <see cref="Spread"/> at that
    /// range: a few metres near, some ten at its furthest) that it fires a salvo at (a lone target is no reason to empty it).
    /// </summary>
    public int MinTargets { get; init; } = 3;
    /// <summary>
    /// How far off its bearing its station may be and still launch (degrees), and how fast it lets its carriage turn (radians a second; null:
    /// the carriage's own).
    /// </summary>
    public float Tolerance { get; init; } = 5;
    public float? TurnRate { get; init; }
    /// <summary>
    /// Whether it aims where its target will be when the shells land (its velocity times the flight), or where it stands.
    /// </summary>
    public bool Lead { get; init; } = true;
    /// <summary>
    /// The items a tube loads, one charge a shell (their records' ids, in the order it takes them): its weapon's
    /// <see cref="WeaponDefinition.Ammo"/>. None: it loads for nothing.
    /// </summary>
    public IReadOnlyList<string> Ammo { get; init; } = [];
    /// <summary>
    /// Where each tube's shell leaves, in the weapon's own space, in firing order (none: all from its <see cref="WeaponDefinition.Muzzle"/>).
    /// </summary>
    public IReadOnlyList<Vector3> Mouths { get; init; } = [];
    /// <summary>
    /// The seconds it takes to put itself away or to come out again (0: it never does, and loads where it stands). One that does is away
    /// whenever it has tubes to load or, for <see cref="StowIdle"/> seconds, its station has had no target and no hostile has stood within
    /// its range and a fifth more, loads only while it is away and launches only once it is all the way out; a salvo left unfinished for
    /// that long is over. How far it is away (0 out to 1 away) is its <see cref="WeaponLook.Pose"/>: how that looks is its weapon's
    /// <see cref="WeaponDefinition.Pose"/>.
    /// </summary>
    public float StowSeconds { get; init; }
    public float StowIdle { get; init; } = 3;

    /// <summary>
    /// What is wrong with its own numbers (null: nothing). Its shell's are the framework's to check, when the weapon is registered.
    /// </summary>
    public string? Problem()
    {
        if (Shell is null) return "A launcher needs its shell.";
        if (Tubes < 1 || !(SalvoInterval > 0) || !(ReloadSeconds > 0) || !(Range > 0) || !(MinRange >= 0) || MinRange >= Range || MinTargets < 1)
            return "A launcher needs tubes, a salvo interval, a reload time, a range over its least range and at least one target.";
        if (SpeedSpread is not (>= 0 and < 0.5f) || BearingSpread is not (>= 0 and < 0.5f) || ElevationSpread is not (>= 0 and < 0.5f))
            return "A launcher's spreads are 0 to under 0.5.";

        return StowSeconds >= 0 && StowIdle >= 0 ? null : "A launcher's stow times cannot be negative.";
    }

    /// <summary>
    /// Where a shell launched now from <paramref name="muzzle"/> finds what stands at <paramref name="position"/> and moves at
    /// <paramref name="velocity"/> (level; <see cref="Lead"/>): the flight to where it will be is not the flight to where it is, so it is
    /// worked out twice round.
    /// </summary>
    public Vector3 Led(Vector3 muzzle, Vector3 position, Vector3 velocity)
    {
        var point = position;
        if (!Lead) return point;

        for (int pass = 0; pass < 2; pass++)
        {
            if (Shell.FlightSeconds(muzzle, point) is not { } seconds) break;

            point = position + (velocity with { Y = 0 }) * seconds;
        }

        return point;
    }

    /// <summary>
    /// A shell's launch error from three rolls (0 to 1): its speed and bearing off evenly over an ellipse of <see cref="SpeedSpread"/> by
    /// <see cref="BearingSpread"/> (the first two rolls), its elevation evenly within <see cref="ElevationSpread"/> either way (the third).
    /// </summary>
    public LaunchError Error(float radius, float turn, float elevation)
    {
        float r = MathF.Sqrt(Math.Clamp(radius, 0, 1)), a = turn * MathF.Tau;
        return new LaunchError(SpeedSpread * r * MathF.Cos(a), BearingSpread * r * MathF.Sin(a), ElevationSpread * (2 * elevation - 1));
    }

    /// <summary>
    /// How far from the aim point its shells land at most at <paramref name="range"/> (units, level): the range times the larger of twice the
    /// speed's spread and the bearing's (<see cref="Error"/>), and a tenth more for what the level reckoning leaves out (the height between the
    /// launch and the point, the elevation's error).
    /// </summary>
    public float Spread(float range) => range * MathF.Max(2 * SpeedSpread, BearingSpread) * SpreadMargin;

    /// <summary>
    /// What <see cref="Spread"/> adds for what the level reckoning leaves out.
    /// </summary>
    const float SpreadMargin = 1.1f;
}
