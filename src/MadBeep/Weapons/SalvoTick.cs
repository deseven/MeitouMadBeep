using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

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
