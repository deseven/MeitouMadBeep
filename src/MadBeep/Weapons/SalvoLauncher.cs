using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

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
