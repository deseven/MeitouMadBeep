using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The mod's launcher (<see cref="SalvoLauncher"/>) through its own tick (<see cref="ISalvoTick"/>, here <see cref="Field"/>: people on flat
/// ground, a store of shells and a record of what was launched): it fires only into a crowd with none of its own side in what the salvo
/// covers, ripples its salvo in the tubes' order, reloads tube by tube from the store, keeps to its ranges, puts itself away to load and
/// with nothing about, and claims only a crowd for its station. Its numbers' own maths (<see cref="SalvoDefinition"/>) as properties: the
/// lead, the launch error and the salvo's footprint at range.
/// </summary>
public class SalvoLauncherTests
{
    const float Tick = 1f / 30;
    const string Rockets = "test-rockets";

    static readonly ShellDefinition Rocket = new("test-rocket");
    static readonly SalvoDefinition Salvoes = new(Rocket) { Tubes = 3, SalvoInterval = 0.5f, ReloadSeconds = 0.5f, Ammo = [Rockets] };
    static readonly SalvoDefinition Stowing = Salvoes with { StowSeconds = 1, StowIdle = 1 };

    sealed record Person(Vector3 Position, bool Friend = false)
    {
        public Vector3 Velocity { get; init; }
    }

    sealed record Shot(int Tick, Vector3 Point, Vector3? From, LaunchError Error);

    /// <summary>
    /// A launcher's world for the tests: its muzzle 2 m over flat ground at the origin, the people round it (hostile unless a friend), the
    /// shells in its store, and what it launched. It bears on whatever its station aims at.
    /// </summary>
    sealed class Field(SalvoDefinition definition) : ISalvoTick
    {
        readonly float[] _memory = new float[SalvoLauncher.Numbers];

        public SalvoLauncher Weapon { get; } = (SalvoLauncher)SalvoLauncher.Of(definition).Behaviour;
        public List<Person> People { get; } = [];
        public List<Shot> Launched { get; } = [];
        public int Store { get; set; }
        public int Target { get; set; } = -1;
        public int Ticks { get; private set; }
        public float Xp { get; private set; }
        /// <summary>
        /// A roof this high over all the ground: shells burst on it and whoever stands under it is sheltered.
        /// </summary>
        public float? Roof { get; set; }

        public Span<float> Memory => _memory;
        public float Seconds => Tick;
        public bool Bears => Target >= 0;
        public Vector3 Muzzle => new(0, 20, 0);
        public float Loaded => _memory[SalvoLauncher.Loaded];
        public float Away => _memory[SalvoLauncher.Away];

        /// <summary>
        /// A hostile at (<paramref name="x"/>, <paramref name="z"/>); the first is the station's target.
        /// </summary>
        public Field Hostile(float x, float z)
        {
            People.Add(new Person(new Vector3(x, 0, z)));
            if (Target < 0) Target = 0;
            return this;
        }

        /// <summary>
        /// Three hostiles abreast at <paramref name="z"/>, 2 m apart: a crowd within a burst's reach of the middle one, the target.
        /// </summary>
        public Field Crowd(float z) => Hostile(0, z).Hostile(-20, z).Hostile(20, z);

        public Field Friend(float x, float z)
        {
            People.Add(new Person(new Vector3(x, 0, z), Friend: true));
            return this;
        }

        public Field Load(int shells)
        {
            Store = shells;
            return this;
        }

        public Field Run(int ticks)
        {
            for (int i = 0; i < ticks; i++)
            {
                Weapon.Work(this);
                Ticks++;
            }

            return this;
        }

        public Field RunSeconds(float seconds) => Run((int)MathF.Round(seconds / Tick));

        public Vector3 ToWorld(Vector3 local) => Muzzle + local;

        public (Vector3 Position, Vector3 Velocity) Of(int target) => (People[target].Position, People[target].Velocity);

        public float Ground(float x, float z) => 0;

        public Vector3 Landing(ShellDefinition shell, Vector3 from, Vector3 point) => Roof is { } roof ? point with { Y = roof } : point;

        public (int Hostiles, int Friends) Crowd(Vector3 point, Vector3 burst, float reach, float friendReach, int enough)
        {
            int hostiles = 0, friends = 0;
            foreach (var p in People)
            {
                float d = Vector3.Distance(p.Position, point);
                if (p.Friend) friends += d <= friendReach ? 1 : 0;
                else if (d <= reach && hostiles < enough && !(Roof is { } roof && burst.Y >= roof)) hostiles++;
            }

            return (hostiles, friends);
        }

        public int Ammo() => Store;

        public bool TakeAmmo()
        {
            if (Store <= 0) return false;

            Store--;
            return true;
        }

        public void ReloadXp() => Xp += Seconds;

        public float Roll(int which) => (Launched.Count * 3 + which + 1) * 0.618034f % 1;

        public bool Launch(ShellDefinition shell, Vector3 point, Vector3? from, LaunchError error)
        {
            Assert.Same(Weapon.Launcher.Shell, shell);
            Launched.Add(new Shot(Ticks, point, from, error));
            return true;
        }
    }

    [Fact]
    public void ALoneTargetIsNotFiredOnButTheTubesLoadOneEveryReloadTime()
    {
        var field = new Field(Salvoes).Hostile(0, 800).Load(10);

        field.Run(14);
        Assert.Equal(0, field.Loaded);
        field.Run(19);
        Assert.Equal(2, field.Loaded);
        Assert.Equal(8, field.Store);

        field.RunSeconds(4);
        Assert.Equal(Salvoes.Tubes, field.Loaded);
        Assert.Equal(10 - Salvoes.Tubes, field.Store);
        Assert.Empty(field.Launched);
        Assert.Equal(Salvoes.Tubes * Salvoes.ReloadSeconds, field.Xp, 0.1f);
    }

    [Fact]
    public void AStowingLauncherLoadsOnlyAwayAndLaunchesOnlyOut()
    {
        var field = new Field(Stowing).Crowd(800).Load(10);

        int salvoes = 0;
        bool wasOut = false;
        for (int tick = 0; tick < 600; tick++)
        {
            float loaded = field.Loaded;
            int shots = field.Launched.Count;
            field.Run(1);
            if (tick == 0) Assert.Equal(1, field.Away);
            if (field.Loaded > loaded) Assert.Equal(1, field.Away);
            if (field.Launched.Count > shots)
            {
                Assert.Equal(0, field.Away);
                if (!wasOut) salvoes++;
                wasOut = true;
            }
            else if (field.Away >= 1) wasOut = false;
        }

        Assert.True(salvoes >= 2, $"{salvoes} salvoes in 20 s");
    }

    [Fact]
    public void AStowingLauncherComesOutForATargetAndStaysAwayWithNone()
    {
        var near = new Field(Stowing).Hostile(0, 800).Load(10).RunSeconds(6);
        Assert.Equal(Stowing.Tubes, near.Loaded);
        Assert.Equal(0, near.Away);
        Assert.Empty(near.Launched);

        var far = new Field(Stowing).Hostile(0, 30000).Load(10);
        far.Target = -1;
        far.RunSeconds(6);
        Assert.Equal(Stowing.Tubes, far.Loaded);
        Assert.Equal(1, far.Away);
    }

    /// <summary>
    /// With no target of its station's, a hostile within its range and a fifth more still brings it out.
    /// </summary>
    [Theory]
    [InlineData(1700, true)]
    [InlineData(1900, false)]
    public void AStowingLauncherComesOutForAHostileNearIt(float z, bool comesOut)
    {
        var field = new Field(Stowing).Hostile(0, z).Load(10);
        field.Target = -1;

        field.RunSeconds(6);

        Assert.Equal(comesOut ? 0 : 1, field.Away);
    }

    [Fact]
    public void AStowingLauncherGoesAwayOnceNothingHasBeenAboutForAWhile()
    {
        var field = new Field(Stowing).Hostile(0, 800).Load(10).RunSeconds(6);
        field.People.Clear();
        field.Target = -1;

        field.RunSeconds(Stowing.StowIdle * 0.5f);
        Assert.Equal(0, field.Away);

        field.RunSeconds(Stowing.StowIdle * 0.5f + Stowing.StowSeconds + 0.2f);
        Assert.Equal(1, field.Away);
        Assert.Equal(Stowing.Tubes, field.Loaded);
    }

    [Theory]
    [InlineData(1000, true)]
    [InlineData(350, false)]
    public void ALooseCrowdIsOneWhereTheSalvoSpreadsOverIt(float z, bool fires)
    {
        var field = new Field(Salvoes).Hostile(0, z).Hostile(-60, z).Hostile(60, z).Load(10);

        field.RunSeconds(5);

        Assert.Equal(fires, field.Launched.Count > 0);
    }

    [Theory]
    [InlineData(200)]
    [InlineData(250)]
    [InlineData(1700)]
    public void ACrowdNearerThanItsLeastRangeOrBeyondItsRangeIsNotFiredOn(float z)
    {
        var field = new Field(Salvoes).Crowd(z).Load(10);

        field.RunSeconds(5);

        Assert.Empty(field.Launched);
        Assert.Equal(Salvoes.Tubes, field.Loaded);
    }

    /// <summary>
    /// The ranges are measured to where the shells would find the target, not to where it stands.
    /// </summary>
    [Fact]
    public void ATargetRunningInUnderTheLeastRangeIsNotFiredOn()
    {
        var alone = Salvoes with { MinTargets = 1 };
        var standing = new Field(alone).Hostile(0, 330).Load(10).RunSeconds(5);
        var running = new Field(alone).Load(10);
        running.People.Add(new Person(new Vector3(0, 0, 330)) { Velocity = new Vector3(0, 0, -60) });
        running.Target = 0;
        running.RunSeconds(5);

        Assert.NotEmpty(standing.Launched);
        Assert.Empty(running.Launched);
    }

    [Fact]
    public void ACrowdGetsAFullSalvoRippledAtItsInterval()
    {
        var field = new Field(Salvoes).Crowd(800).Load(10).Run(150);

        int[] launched = [.. field.Launched.Select(s => s.Tick)];
        Assert.Equal(Salvoes.Tubes, launched.Count(t => t < launched[0] + 60));
        for (int k = 1; k < Salvoes.Tubes; k++) Assert.InRange(launched[k] - launched[k - 1], 14, 16);
        Assert.InRange(launched[0], Salvoes.Tubes * 15 - 1, Salvoes.Tubes * 15 + 15);
        // At the target on the ground, from the muzzle where it names no mouths.
        Assert.All(field.Launched, s => Assert.Equal((new Vector3(0, 0, 800), null), (s.Point, s.From)));
    }

    [Theory]
    [InlineData(4f / 30, 1)]
    [InlineData(1f / 60, 2)]
    public void ATenTubeSalvoLeavesOnePerIntervalInTheTubesOrder(float interval, int perTick)
    {
        Vector3[] mouths = [.. Enumerable.Range(0, 10).Select(i => new Vector3(i * 2 - 9, 0, 0))];
        var field = new Field(Salvoes with { Tubes = 10, SalvoInterval = interval, Mouths = mouths }).Crowd(800).Load(20);
        for (int tick = 0; tick < 600 && field.Launched.Count < 10; tick++) field.Run(1);

        int[] ticks = [.. field.Launched.Select(s => s.Tick)];
        Assert.Equal(10, ticks.Length);
        int every = (int)MathF.Round(interval * 30);
        Assert.All(ticks.GroupBy(t => t), g => Assert.InRange(g.Count(), perTick - 1, perTick + 1));
        if (every >= 1) Assert.All(ticks.Skip(1).Zip(ticks, (b, a) => b - a), gap => Assert.InRange(gap, every - 1, every + 1));
        else Assert.InRange(ticks[^1] - ticks[0], 10 / perTick - 2, 10 / perTick);
        Assert.Equal(mouths.Select(field.ToWorld), field.Launched.Select(s => s.From!.Value));
    }

    [Fact]
    public void NoTwoShellsOfASalvoShareAPath()
    {
        var launcher = Salvoes with { Tubes = 10 };
        var field = new Field(launcher).Crowd(800).Load(20).RunSeconds(15);

        Assert.Equal(10, field.Launched.Count);
        Assert.Equal(10, field.Launched.Select(s => s.Error).Distinct().Count());
        Assert.All(field.Launched, s => Assert.True(
            MathF.Abs(s.Error.Speed) <= launcher.SpeedSpread && MathF.Abs(s.Error.Bearing) <= launcher.BearingSpread
            && MathF.Abs(s.Error.Elevation) <= launcher.ElevationSpread, $"{s.Error}"));
    }

    [Theory]
    [InlineData(350, true)]
    [InlineData(1400, false)]
    public void AFriendBesideTheAimIsSafeNearButNotFar(float z, bool fires)
    {
        var field = new Field(Salvoes).Crowd(z).Friend(60, z).Load(10);

        field.RunSeconds(5);

        Assert.Equal(fires, field.Launched.Count > 0);
    }

    [Fact]
    public void AFriendInTheBurstKeepsTheSalvoBack()
    {
        var field = new Field(Salvoes).Crowd(800).Friend(0, 840).Load(10);

        field.RunSeconds(5);

        Assert.Equal(Salvoes.Tubes, field.Loaded);
        Assert.Empty(field.Launched);
    }

    /// <summary>
    /// Once opened, a salvo is held for a friend who comes into it and goes on when he is gone, also at what is left of the crowd.
    /// </summary>
    [Fact]
    public void ASalvoUnderWayWaitsForAFriendAndGoesOnAtAThinnedCrowd()
    {
        var field = new Field(Salvoes with { Tubes = 10 }).Crowd(800).Load(20);
        for (int tick = 0; tick < 900 && field.Launched.Count < 3; tick++) field.Run(1);
        Assert.Equal(3, field.Launched.Count);

        field.Friend(0, 810);
        field.RunSeconds(3);
        Assert.Equal(3, field.Launched.Count);

        field.People.RemoveRange(1, field.People.Count - 1);
        field.RunSeconds(8);
        Assert.Equal(10, field.Launched.Count);
    }

    [Fact]
    public void ACrowdUnderARoofIsNoTarget()
    {
        var field = new Field(Salvoes) { Roof = 50 }.Crowd(800).Load(10);

        field.RunSeconds(5);

        Assert.Empty(field.Launched);
        Assert.False(field.Weapon.Takes(field, 0));
    }

    [Fact]
    public void WithTheStoreEmptyItFiresWhatItHasAndThenStops()
    {
        var field = new Field(Salvoes).Crowd(800).Load(2);

        field.RunSeconds(6);

        Assert.Equal(2, field.Launched.Count);
        Assert.Equal(0, field.Loaded);
        Assert.Equal(0, field.Store);
        Assert.False(field.Weapon.Facts(field).Ready);
    }

    /// <summary>
    /// What its operator's shared choice of target asks it: a lone hostile is left to the station's guns.
    /// </summary>
    [Fact]
    public void ItClaimsOnlyACrowdItMayShootAt()
    {
        var crowd = new Field(Salvoes).Crowd(800).Load(10);
        crowd.Target = -1;
        Assert.All(Enumerable.Range(0, 3), who => Assert.True(crowd.Weapon.Takes(crowd, who)));

        var lone = new Field(Salvoes).Hostile(0, 800).Load(10);
        Assert.False(lone.Weapon.Takes(lone, 0));

        var empty = new Field(Salvoes).Crowd(800);
        Assert.False(empty.Weapon.Takes(empty, 0));
        var free = new Field(Salvoes with { Ammo = [] }).Crowd(800);
        Assert.True(free.Weapon.Takes(free, 0));

        var friendly = new Field(Salvoes).Crowd(800).Friend(0, 840).Load(10);
        Assert.False(friendly.Weapon.Takes(friendly, 0));
        var close = new Field(Salvoes).Crowd(200).Load(10);
        Assert.False(close.Weapon.Takes(close, 0));
    }

    /// <summary>
    /// With nobody at it a stowing launcher gives its salvo up and goes away; one that does not stow stays as it is.
    /// </summary>
    [Fact]
    public void LeftAloneAStowingLauncherGoesAway()
    {
        var field = new Field(Stowing with { Tubes = 10 }).Crowd(800).Load(20);
        for (int tick = 0; tick < 900 && field.Launched.Count < 2; tick++) field.Run(1);
        Assert.Equal(0, field.Away);

        field.Weapon.Unworked(field.Memory, 0.5f);
        Assert.Equal(0.5f, field.Away, 0.001f);
        field.Weapon.Unworked(field.Memory, 2);
        Assert.Equal(1, field.Away);
        int launched = field.Launched.Count;
        field.Run(5);
        Assert.Equal(launched, field.Launched.Count);

        var plain = new Field(Salvoes).Crowd(800).Load(10).Run(50);
        float[] before = [.. plain.Memory];
        plain.Weapon.Unworked(plain.Memory, 2);
        Assert.Equal(before, plain.Memory.ToArray());

        float[] unmade = new float[SalvoLauncher.Numbers];
        field.Weapon.Unworked(unmade, 2);
        Assert.All(unmade, n => Assert.Equal(0, n));
    }

    /// <summary>
    /// What the framework is told of it: its numbers' count, ammunition and shell, a lofted carriage with its ranges, and for the display
    /// how far it is away, how many tubes are loaded and whether it is loading more (not in a salvo). Its numbers' places are what saves made with the framework's launcher keep.
    /// </summary>
    [Fact]
    public void TheFrameworkGetsItsFactsItsLookAndItsNumbers()
    {
        var weapon = SalvoLauncher.Of(Stowing);
        Assert.Equal((SalvoLauncher.Numbers, 1), (weapon.Memory, weapon.Shells.Count));
        Assert.Same(Rocket, weapon.Shells[0]);
        Assert.Equal(Stowing.Ammo, weapon.Ammo);
        Assert.Equal((0, 1, 2, 3, 4, 5, 6, 7), (SalvoLauncher.Loaded, SalvoLauncher.ReloadLeft, SalvoLauncher.Salvo, SalvoLauncher.Wait,
            SalvoLauncher.Made, SalvoLauncher.Away, SalvoLauncher.Idle, SalvoLauncher.Numbers));

        var field = new Field(Stowing).Hostile(0, 800).Load(10);
        var facts = field.Weapon.Facts(field);
        Assert.Equal((Stowing.Range, Stowing.MinRange, Rocket.Elevation, Stowing.Tolerance, true),
            (facts.Range, facts.MinRange, facts.Elevation, facts.Tolerance, facts.Ready));

        field.Run(40);
        var look = field.Weapon.Look(field.Memory);
        Assert.Equal((field.Away, (int)field.Loaded, false), (look.Pose, look.Loads, look.Firing));
        Assert.True(look.Loads > 0);
        Assert.True(look.Loading);
        field.Memory[SalvoLauncher.Loaded] = Stowing.Tubes;
        Assert.False(field.Weapon.Look(field.Memory).Loading);
        (field.Memory[SalvoLauncher.Loaded], field.Memory[SalvoLauncher.Salvo]) = (1, 1);
        Assert.False(field.Weapon.Look(field.Memory).Loading);
        Assert.Equal(default, field.Weapon.Look(new float[SalvoLauncher.Numbers - 1]));
    }

    [Fact]
    public void ALauncherWithNumbersThatMakeNoSenseIsRefused()
    {
        SalvoDefinition[] wrong =
        [
            Salvoes with { Tubes = 0 }, Salvoes with { SalvoInterval = 0 }, Salvoes with { ReloadSeconds = 0 }, Salvoes with { MinRange = Salvoes.Range },
            Salvoes with { MinTargets = 0 }, Salvoes with { BearingSpread = 0.5f }, Salvoes with { SpeedSpread = -0.1f }, Salvoes with { StowSeconds = -1 },
            Salvoes with { StowIdle = float.NaN }, new SalvoDefinition(null!),
        ];

        Assert.Null(Salvoes.Problem());
        Assert.Null(Stowing.Problem());
        Assert.All(wrong, w => Assert.Throws<ArgumentException>(() => SalvoLauncher.Of(w)));
    }

    [Theory]
    [InlineData(60, 0)]
    [InlineData(0, -80)]
    [InlineData(-40, 50)]
    public void ASalvoIsAimedWhereItsTargetWillBeWhenItLands(float vx, float vz)
    {
        var muzzle = new Vector3(0, 60, 0);
        var stands = new Vector3(100, 0, 800);
        var velocity = new Vector3(vx, 3, vz);
        var point = Salvoes.Led(muzzle, stands, velocity);
        float seconds = Rocket.FlightSeconds(muzzle, point)!.Value;

        Assert.Equal(stands.Y, point.Y);
        Assert.True(Vector3.Distance(point, stands + new Vector3(vx, 0, vz) * seconds) < 0.05f * new Vector2(vx, vz).Length() * seconds);
        Assert.Equal(stands, (Salvoes with { Lead = false }).Led(muzzle, stands, velocity));
    }

    /// <summary>
    /// How far from a point <paramref name="range"/> away on flat ground many shells of <paramref name="launcher"/> land, launched from 2 m
    /// up each with an error of its own, in order: a shell flies its launch velocity under its gravity.
    /// </summary>
    static float[] Misses(SalvoDefinition launcher, float range)
    {
        const int Count = 2000;
        var random = new Random(7);
        var from = new Vector3(0, 20, 0);
        var to = new Vector3(range * 0.6f, 0, range * 0.8f);
        float g = launcher.Shell.Gravity;
        var misses = new float[Count];
        for (int i = 0; i < Count; i++)
        {
            var v = launcher.Shell.Velocity(from, to, launcher.Error(random.NextSingle(), random.NextSingle(), random.NextSingle()))!.Value;
            float seconds = (v.Y + MathF.Sqrt(v.Y * v.Y + 2 * g * from.Y)) / g;
            misses[i] = Vector3.Distance(new Vector3(from.X + v.X * seconds, 0, from.Z + v.Z * seconds), to);
        }

        Array.Sort(misses);
        return misses;
    }

    [Fact]
    public void ASalvoIsDenseAt30MetresWideAt150AndNeverPastItsSpread()
    {
        var launcher = new SalvoDefinition(Rocket);
        float[] ranges = [300, 900, 1500];
        var misses = ranges.Select(r => Misses(launcher, r)).ToArray();
        float Most(int k) => misses[k][misses[k].Length * 9 / 10];
        float Half(int k) => misses[k][misses[k].Length / 2];

        Assert.InRange(Most(0), 15, 21);
        Assert.InRange(Most(2), 80, 100);
        for (int k = 0; k < ranges.Length; k++)
        {
            Assert.True(misses[k][^1] <= launcher.Spread(ranges[k]), $"{misses[k][^1]} past {launcher.Spread(ranges[k])} at {ranges[k]}");
            if (k > 0) Assert.True(Most(k) > Most(k - 1) && Half(k) > Half(k - 1));
        }

        Assert.True(launcher.Spread(1500) > launcher.Spread(300));
        // With no spread every shell lands on its point.
        Assert.True(Misses(launcher with { SpeedSpread = 0, BearingSpread = 0, ElevationSpread = 0 }, 900)[^1] < 1);
    }
}
