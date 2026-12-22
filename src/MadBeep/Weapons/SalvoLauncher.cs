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

/// <summary>
/// What a <see cref="SalvoLauncher"/> sees and does in one tick: everything it decides by and acts through. In the game it is the
/// framework's weapon tick (<see cref="SalvoTick"/>, which only forwards); the tests give it one of their own, so all the launcher decides
/// is tested without a world.
/// </summary>
interface ISalvoTick
{
    /// <summary>
    /// The launcher's own numbers (<see cref="SalvoLauncher.Numbers"/> of them).
    /// </summary>
    Span<float> Memory { get; }
    /// <summary>
    /// The seconds this tick lasts.
    /// </summary>
    float Seconds { get; }
    /// <summary>
    /// The slot of the character its station aims at (-1: none), and whether the launcher bears on it.
    /// </summary>
    int Target { get; }
    bool Bears { get; }
    /// <summary>
    /// Where its shells leave by default, in the world.
    /// </summary>
    Vector3 Muzzle { get; }

    /// <summary>
    /// A point of the weapon's own space (a tube's mouth) in the world.
    /// </summary>
    Vector3 ToWorld(Vector3 local);

    /// <summary>
    /// Where the character in slot <paramref name="target"/> stands and how it moves.
    /// </summary>
    (Vector3 Position, Vector3 Velocity) Of(int target);

    /// <summary>
    /// The ground's height at a point.
    /// </summary>
    float Ground(float x, float z);

    /// <summary>
    /// Where <paramref name="shell"/> launched from <paramref name="from"/> at <paramref name="point"/> bursts: the point, or a roof over it.
    /// </summary>
    Vector3 Landing(ShellDefinition shell, Vector3 from, Vector3 point);

    /// <summary>
    /// Who stands round <paramref name="point"/>: the hostiles within <paramref name="reach"/> unsheltered from <paramref name="burst"/>,
    /// counted up to <paramref name="enough"/>, and the operator's own side within <paramref name="friendReach"/> (the framework's
    /// <see cref="StationTick.Crowd(Vector3, Vector3, float, float, int)"/>).
    /// </summary>
    (int Hostiles, int Friends) Crowd(Vector3 point, Vector3 burst, float reach, float friendReach, int enough);

    /// <summary>
    /// How many shells the ammo store holds for it, and one taken from it (false: none there).
    /// </summary>
    int Ammo();
    bool TakeAmmo();

    /// <summary>
    /// The operator's XP for this tick of reloading.
    /// </summary>
    void ReloadXp();

    /// <summary>
    /// A number from 0 to 1 of the launcher's own, another for every shell launched and every <paramref name="which"/>.
    /// </summary>
    float Roll(int which);

    /// <summary>
    /// Launches <paramref name="shell"/> from <paramref name="from"/> (null: the muzzle) at <paramref name="point"/>, off by
    /// <paramref name="error"/>. False when nothing was launched.
    /// </summary>
    bool Launch(ShellDefinition shell, Vector3 point, Vector3? from, LaunchError error);
}

/// <summary>
/// The framework's weapon tick as a launcher's (<see cref="ISalvoTick"/>): it forwards and decides nothing, being the one part of the
/// launcher the tests do not reach. A struct, so a tick allocates nothing.
/// </summary>
readonly struct SalvoTick(WeaponTick tick) : ISalvoTick
{
    public Span<float> Memory => tick.Memory;
    public float Seconds => tick.Seconds;
    public int Target => tick.Target;
    public bool Bears => tick.Bears;
    public Vector3 Muzzle => tick.Muzzle;

    public Vector3 ToWorld(Vector3 local) => tick.ToWorld(local);

    public (Vector3 Position, Vector3 Velocity) Of(int target)
    {
        var hot = tick.World.Characters.Previous[target];
        return (hot.Position, hot.Velocity);
    }

    public float Ground(float x, float z) => tick.World.Walkability.GroundHeight(x, z);

    public Vector3 Landing(ShellDefinition shell, Vector3 from, Vector3 point) => tick.Station.Landing(shell, from, point);

    public (int Hostiles, int Friends) Crowd(Vector3 point, Vector3 burst, float reach, float friendReach, int enough) =>
        tick.Station.Crowd(point, burst, reach, friendReach, enough);

    public int Ammo() => tick.Ammo();

    public bool TakeAmmo() => tick.TakeAmmo();

    public void ReloadXp() => tick.ReloadXp();

    public float Roll(int which) => tick.Roll(which);

    public bool Launch(ShellDefinition shell, Vector3 point, Vector3? from, LaunchError error) => tick.Launch(shell, point, from, error);
}

/// <summary>
/// The mod's launcher (<see cref="SalvoDefinition"/>), a weapon of its own for the framework (<see cref="IVehicleWeapon"/>): salvoes of
/// shells into crowds, reloaded tube by tube from the ammo store, put away to load and while it has nothing to shoot at if it stows. How it
/// behaves belongs in this mod, not in the framework (the owner's decision). All it decides is written against <see cref="ISalvoTick"/>,
/// so that the tests reach it.
/// </summary>
sealed class SalvoLauncher(SalvoDefinition launcher) : IVehicleWeapon
{
    /// <summary>
    /// Its numbers: the tubes loaded, the seconds until the next tube is loaded, whether a salvo is under way, the seconds to its next launch,
    /// whether it was set up, how far it is put away (0 out to 1 away) and the seconds its station has had no target. Their places are what
    /// a save keeps (the same as the framework's launcher this one took over from): don't move them.
    /// </summary>
    internal const int Loaded = 0, ReloadLeft = 1, Salvo = 2, Wait = 3, Made = 4, Away = 5, Idle = 6, Numbers = 7;

    /// <summary>
    /// The weapon of <paramref name="launcher"/>: give it its look, its lofted carriage and its sound with <c>with</c>.
    /// </summary>
    public static WeaponDefinition Of(SalvoDefinition launcher)
    {
        if (launcher.Problem() is { } problem) throw new ArgumentException(problem, nameof(launcher));

        return new WeaponDefinition(new SalvoLauncher(launcher)) { Memory = Numbers, Ammo = launcher.Ammo, Shells = [launcher.Shell] };
    }

    public SalvoDefinition Launcher { get; } = launcher;

    /// <summary>
    /// Its shell's speed taken for the station's lead when it turns: the bearing barely moves with it, and the shells' own aim leads by their flight.
    /// </summary>
    const float BearingSpeed = 1e5f;

    /// <summary>
    /// A hostile within its range times this brings it out.
    /// </summary>
    const float ComesOutAt = 1.2f;

    public WeaponFacts Facts(WeaponTick tick) => Facts(new SalvoTick(tick));

    public void Work(WeaponTick tick) => Work(new SalvoTick(tick));

    public bool Takes(WeaponTick tick, int target) => Takes(new SalvoTick(tick), target);

    public WeaponFacts Facts<T>(T tick) where T : ISalvoTick => new(Launcher.Range, BearingSpeed)
    {
        Ready = Fed(tick),
        TurnRate = Launcher.TurnRate,
        Tolerance = Launcher.Tolerance,
        Elevation = Launcher.Shell.Elevation,
        MinRange = Launcher.MinRange,
    };

    public void Work<T>(T tick) where T : ISalvoTick
    {
        var m = tick.Memory;
        if (m[Made] == 0) (m[Made], m[ReloadLeft], m[Away]) = (1, Launcher.ReloadSeconds, Launcher.StowSeconds > 0 ? 1 : 0);

        Stow(tick, m);
        Reload(tick, m);
        if (m[Salvo] == 0 && m[Away] <= 0 && Full(tick, m) && tick.Bears && Aim(tick) is { } point && Clear(tick, point, opening: true)) (m[Salvo], m[Wait]) = (1, 0);
        if (m[Salvo] != 0) Ripple(tick, m);
    }

    public void Unworked(Span<float> memory, float seconds)
    {
        if (memory.Length < Numbers || memory[Made] == 0 || !(Launcher.StowSeconds > 0)) return;

        (memory[Salvo], memory[Idle]) = (0, Launcher.StowIdle);
        memory[Away] = MathF.Min(1, memory[Away] + seconds / Launcher.StowSeconds);
    }

    public WeaponLook Look(ReadOnlySpan<float> memory) =>
        memory.Length < Numbers ? default : new WeaponLook(0, 0)
        {
            Pose = memory[Away], Loads = (int)memory[Loaded], Loading = memory[Salvo] == 0 && memory[Loaded] < Launcher.Tubes,
        };

    /// <summary>
    /// Whether it would fire a salvo at the character in slot <paramref name="target"/>: it has a shell, and that one stands in a crowd it
    /// may shoot at (<see cref="Clear"/>). What keeps it from claiming a lone target its station's guns could have.
    /// </summary>
    public bool Takes<T>(T tick, int target) where T : ISalvoTick =>
        Fed(tick) && Clear(tick, Grounded(tick, Led(tick, target)), opening: true);

    /// <summary>
    /// Puts it away or brings it out (<see cref="SalvoDefinition.StowSeconds"/>): away to load, with nothing to load or launch, and after
    /// its station has had no target for a while, which also ends a salvo left unfinished.
    /// </summary>
    void Stow<T>(T tick, Span<float> m) where T : ISalvoTick
    {
        if (!(Launcher.StowSeconds > 0)) return;

        m[Idle] = Near(tick) ? 0 : MathF.Min(Launcher.StowIdle, m[Idle] + tick.Seconds);
        bool idle = m[Idle] >= Launcher.StowIdle;
        if (idle && m[Salvo] != 0) (m[Salvo], m[ReloadLeft]) = (0, Launcher.ReloadSeconds);

        bool loads = m[Loaded] < Launcher.Tubes && (Launcher.Ammo.Count == 0 || tick.Ammo() > 0);
        bool away = m[Salvo] == 0 && (idle || loads || m[Loaded] <= 0);
        m[Away] = Math.Clamp(m[Away] + (away ? 1 : -1) * tick.Seconds / Launcher.StowSeconds, 0, 1);
    }

    /// <summary>
    /// Whether there is something to be out for: its station has a target, or a hostile stands within its range and a fifth more.
    /// </summary>
    bool Near<T>(T tick) where T : ISalvoTick =>
        tick.Target >= 0 || tick.Crowd(tick.Muzzle, tick.Muzzle, Launcher.Range * ComesOutAt, 0, int.MaxValue).Hostiles > 0;

    /// <summary>
    /// Whether it has a shell loaded or one in the store.
    /// </summary>
    bool Fed<T>(T tick) where T : ISalvoTick => tick.Memory[Loaded] > 0 || Launcher.Ammo.Count == 0 || tick.Ammo() > 0;

    /// <summary>
    /// Whether it fires: every tube loaded, or what it has once the store is empty.
    /// </summary>
    bool Full<T>(T tick, Span<float> m) where T : ISalvoTick =>
        m[Loaded] >= Launcher.Tubes || m[Loaded] > 0 && Launcher.Ammo.Count > 0 && tick.Ammo() == 0;

    /// <summary>
    /// Between salvoes a tube is loaded every reload time, taking a round from the store; with none there it waits as long again.
    /// </summary>
    void Reload<T>(T tick, Span<float> m) where T : ISalvoTick
    {
        if (m[Salvo] != 0 || m[Loaded] >= Launcher.Tubes || Launcher.StowSeconds > 0 && m[Away] < 1) return;

        tick.ReloadXp();
        m[ReloadLeft] -= tick.Seconds;
        if (m[ReloadLeft] > 0) return;

        m[ReloadLeft] = Launcher.ReloadSeconds;
        if (Launcher.Ammo.Count == 0 || tick.TakeAmmo()) m[Loaded]++;
    }

    /// <summary>
    /// The salvo under way: a shell every salvo interval while it bears, no friend stands at the aim and the shell gets there; over once the
    /// tubes are empty.
    /// </summary>
    void Ripple<T>(T tick, Span<float> m) where T : ISalvoTick
    {
        m[Wait] -= tick.Seconds;
        while (m[Wait] <= 0 && m[Loaded] > 0)
        {
            if (!tick.Bears || Aim(tick) is not { } point || !Clear(tick, point, opening: false) || !Launch(tick, m, point)) break;

            m[Loaded]--;
            m[Wait] += Launcher.SalvoInterval;
        }

        m[Wait] = MathF.Max(0, m[Wait]);
        if (m[Loaded] <= 0) (m[Salvo], m[ReloadLeft]) = (0, Launcher.ReloadSeconds);
    }

    /// <summary>
    /// One shell from the next tube's mouth at <paramref name="point"/>, off by an error of its own (<see cref="SalvoDefinition.Error"/>).
    /// </summary>
    bool Launch<T>(T tick, Span<float> m, Vector3 point) where T : ISalvoTick
    {
        var error = Launcher.Error(tick.Roll(0), tick.Roll(1), tick.Roll(2));
        int tube = Math.Max(0, Launcher.Tubes - (int)m[Loaded]);
        Vector3? from = Launcher.Mouths.Count > 0 ? tick.ToWorld(Launcher.Mouths[tube % Launcher.Mouths.Count]) : null;
        return tick.Launch(Launcher.Shell, point, from, error);
    }

    /// <summary>
    /// Where the salvo goes: the station's target where its shells would find it (null: no target).
    /// </summary>
    Vector3? Aim<T>(T tick) where T : ISalvoTick => tick.Target < 0 ? null : Grounded(tick, Led(tick, tick.Target));

    /// <summary>
    /// Where the character in <paramref name="target"/> will stand when a shell launched now lands there (<see cref="SalvoDefinition.Lead"/>).
    /// </summary>
    Vector3 Led<T>(T tick, int target) where T : ISalvoTick
    {
        var (position, velocity) = tick.Of(target);
        return Launcher.Led(tick.Muzzle, position, velocity);
    }

    /// <summary>
    /// <paramref name="point"/> put on the ground.
    /// </summary>
    static Vector3 Grounded<T>(T tick, Vector3 point) where T : ISalvoTick => point with { Y = tick.Ground(point.X, point.Z) };

    /// <summary>
    /// Whether a salvo may go to <paramref name="point"/>: it lies within the launcher's ranges (where the target will be, which need not be
    /// where it is: one running in under the least range by the time the shells land is not shot at), none of the operator's own side
    /// stands within the burst's reach and the salvo's spread at its range (<see cref="SalvoDefinition.Spread"/>), and, as it
    /// <paramref name="opening"/>, at least the launcher's fewest targets within the same, unsheltered from where its shells would burst:
    /// a crowd under a roof is no target.
    /// </summary>
    bool Clear<T>(T tick, Vector3 point, bool opening) where T : ISalvoTick
    {
        var shell = Launcher.Shell;
        float reach = shell.Blast.Reach;
        var burst = tick.Landing(shell, tick.Muzzle, point);
        float range = new Vector2(point.X - tick.Muzzle.X, point.Z - tick.Muzzle.Z).Length();
        if (range < Launcher.MinRange || range > Launcher.Range) return false;

        float covered = reach + Launcher.Spread(range);
        var (hostiles, friends) = tick.Crowd(point, burst, covered, covered, opening ? Launcher.MinTargets : 0);
        return friends == 0 && (!opening || hostiles >= Launcher.MinTargets);
    }
}
