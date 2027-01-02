using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The rocket launcher on the MWP1's back as its model is built: where its tubes are, how far it sweeps, and that it goes down into its frame under
/// the hatch without touching either. What it does with its rockets: <see cref="SalvoLauncherTests"/>.
/// </summary>
public class RocketLauncherTests
{
    static SalvoDefinition Launcher => Assert.IsType<SalvoLauncher>(Components.RocketLauncher.Behaviour).Launcher;

    /// <summary>
    /// Twenty tubes that fire into six hostiles at least (the owner's decision), a mouth for each, each followed in the ripple by the one
    /// diagonally opposite it. The pilot works it, it can be tilted past its rockets' launch, and its store holds a full reload and a spare crate. Its
    /// sweep stays within a metre of its turntable, which stands behind the torso, a little over the roof's rear.
    /// </summary>
    [Fact]
    public void TheLauncherHasATubeForEachRocketAndRoomToSweep()
    {
        var launcher = Launcher;
        Assert.Equal((20, 6), (launcher.Tubes, launcher.MinTargets));
        Assert.Equal(launcher.Tubes, launcher.Mouths.Distinct().Count());
        Assert.All(launcher.Mouths.Chunk(2), pair => Assert.Equal((0, 0), (pair[0].X + pair[1].X, pair[0].Y + pair[1].Y)));
        var carriage = Components.RocketLauncher.Carriage!;
        Assert.True(carriage.Up > launcher.Shell.Elevation);

        var mwp1 = Fleet.Vehicle(MadBeepMod.Mwp1Id);
        var fitted = mwp1.Stocked.With("back", Components.Mwp1Launcher);
        var station = Assert.Single(fitted.Stations, s => s.Weapons.Count > 0);
        Assert.True(station.Definition.Operator.IsDriver);
        Assert.True(WeaponTests.Packs(fitted.AmmoGrid!, Enumerable.Repeat((8, 4), launcher.Tubes / Ammunition.CrateRockets + 1)), "a reload and a spare crate");

        // Its reach round the turntable at every tilt: the mouths and the box's back corners, 0.3 m behind the trunnions.
        var turntable = station.Definition.Position - mwp1.Slots.Single(s => s.Id == "back").Mount;
        float reach = 0;
        for (float tilt = 0; tilt <= carriage.Up; tilt += 0.05f)
            foreach (var p in launcher.Mouths.Append(new Vector3(3.1f, TubeBox.High.Y, TubeBox.Low.Z)).Append(new Vector3(3.1f, TubeBox.Low.Y, TubeBox.Low.Z)))
            {
                float along = p.Z * MathF.Cos(tilt) - p.Y * MathF.Sin(tilt);
                reach = MathF.Max(reach, new Vector2(p.X, along).Length());
            }

        Assert.True(reach <= 10, $"reach {reach}");
        Assert.True(turntable.Z is <= -7 and >= -9 && turntable.Y + carriage.Elbow.Y < 15, $"{turntable}");
    }

    /// <summary>
    /// The tube box as art/vehicles/mwp1/launcher.py draws it, in its own space (origin at the trunnions, +z along the tubes): its stubs across, its
    /// bands under it, the sight on its top and the toothed quarter on its left stub, its back 0.3 m behind the trunnions and the tubes'
    /// fronts; the turntable's lowest point under its middle (the lift's table) and the top of what stands on it under the box (the disc;
    /// the loader, behind the box's back at level, stands lower than the box's bottom).
    /// </summary>
    static readonly (Vector3 Low, Vector3 High) TubeBox = (new(-3.45f, -2.3f, -3.25f), new(3.65f, 2.75f, 9.1f));
    const float TableBottom = -0.4f, TurntableTop = 0.6f, LoaderTop = 2.3f;

    /// <summary>
    /// A hatch leaf as it lies shut on the deck from the middle of the opening out to its hinge's axis (its knuckle is round about it), in
    /// the station's space (the left one, over +x; the right one is its mirror), the deck's opening (half its width) and the frame's floor
    /// plate.
    /// </summary>
    static readonly (Vector3 Low, Vector3 High) Leaf = (new(0.01f, -0.09f, -4.8f), new(6, 0.5f, 4.8f));
    const float Opening = 4.6f, FloorPlate = 0.6f;

    static IEnumerable<Vector3> Corners((Vector3 Low, Vector3 High) b)
    {
        for (int i = 0; i < 8; i++)
            yield return new Vector3((i & 1) == 0 ? b.Low.X : b.High.X, (i & 2) == 0 ? b.Low.Y : b.High.Y, (i & 4) == 0 ? b.Low.Z : b.High.Z);
    }

    /// <summary>
    /// The launcher puts itself away to reload and while it has nothing to shoot at, as the owner asked: in a few seconds, a full cycle from
    /// the last rocket to the next salvo of under a minute (4 s down, 40 s of loading, 4 s up). On its way the box's back clears the
    /// turntable at every tilt up to straight up, and at level the loader behind it. Put away (straight up ahead, sunk its depth, as <see cref="LauncherStow"/> draws it) the
    /// tube box and the turntable lie wholly inside the frame's box, over its floor, and under the deck the hatch shuts on; the hatch's two
    /// leaves are mirrors hinged at the deck's edges outside the opening.
    /// </summary>
    [Fact]
    public void TheLauncherGoesDownIntoItsFrame()
    {
        var launcher = Launcher;
        Assert.InRange(launcher.StowSeconds, 3, 5);
        Assert.InRange(2 * launcher.StowSeconds + launcher.Tubes * launcher.ReloadSeconds, 40, 50);
        var stow = Assert.IsType<LauncherStow>(Components.RocketLauncher.Pose);
        Assert.Equal(2, stow.Doors.Count);
        var (left, right) = (stow.Doors[0], stow.Doors[1]);
        Assert.Equal(left.Hinge with { X = -left.Hinge.X }, right.Hinge);
        Assert.Equal(-left.Axis, right.Axis);
        Assert.Equal(left.Open, right.Open);
        Assert.True(left.Hinge.X > Opening && left.Hinge.Y > 0, $"{left.Hinge}");

        var mwp1 = Fleet.Vehicle(MadBeepMod.Mwp1Id);
        var station = Assert.Single(mwp1.Stocked.With("back", Components.Mwp1Launcher).Stations, s => s.Weapons.Count > 0);
        var carriage = Components.RocketLauncher.Carriage!;
        var turntable = station.Definition.Position - mwp1.Slots.Single(s => s.Id == "back").Mount;
        for (float tilt = 0; tilt <= MathF.PI / 2 + 0.01f; tilt += 0.02f)
        {
            float low = Corners(TubeBox).Min(p => Vector3.Transform(p, WeaponAiming.Riding(carriage, 0, tilt)).Y);
            Assert.True(low > TurntableTop + 0.1f, $"the box's back down to {low} at {tilt}");
        }

        Assert.True(carriage.Elbow.Y + TubeBox.Low.Y > LoaderTop, "the box's bottom over the loader at level");
        var sunk = Matrix4x4.CreateTranslation(0, -stow.Depth, 0);
        var stowed = Corners(TubeBox).Select(p => Vector3.Transform(p, WeaponAiming.Riding(carriage, 0, MathF.PI / 2) * sunk))
            .Append(Vector3.Transform(new Vector3(0, TableBottom, 0), WeaponAiming.Turned(carriage, 0, MathF.PI / 2) * sunk)).ToList();
        var (centre, size) = Components.LauncherBox;
        foreach (var p in stowed)
        {
            // The pod's frame on the back: u out (toward -z), v up, w along (x).
            var pod = new Vector3(-(turntable.Z + p.Z), turntable.Y + p.Y, p.X);
            Assert.True(Vector3.Abs(pod - centre) is var d && d.X < size.X / 2 && d.Y < size.Y / 2 && d.Z < size.Z / 2, $"{p} out of the frame");
            Assert.True(pod.Y > centre.Y - size.Y / 2 + FloorPlate, $"{p} in the floor");
        }

        Assert.True(stowed.Max(p => p.Y) < 0, $"top {stowed.Max(p => p.Y)} over the deck");
        Assert.True(stowed.Max(p => p.Y) < Leaf.Low.Y - 0.2f);
    }

    /// <summary>
    /// The open hatch's leaves hang down beside the frame, never over the deck, out of the tube box's way at any turn and any tilt it aims
    /// at, and outside the frame's box by no more than their thickness.
    /// </summary>
    [Fact]
    public void TheOpenHatchKeepsOutOfTheLaunchersWay()
    {
        var stow = (LauncherStow)Components.RocketLauncher.Pose!;
        var carriage = Components.RocketLauncher.Carriage!;
        float lowest = float.MaxValue;
        for (float yaw = 0; yaw < MathF.Tau; yaw += 0.1f)
            for (float tilt = carriage.Down; tilt <= carriage.Up; tilt += 0.05f)
                lowest = MathF.Min(lowest, Corners(TubeBox).Min(p => Vector3.Transform(p, WeaponAiming.Riding(carriage, yaw, tilt)).Y));

        foreach (var (door, side) in stow.Doors.Zip(new[] { 1, -1 }))
        {
            var swing = Matrix4x4.CreateTranslation(-door.Hinge) * Matrix4x4.CreateFromAxisAngle(Vector3.Normalize(door.Axis), door.Open)
                * Matrix4x4.CreateTranslation(door.Hinge);
            var open = Corners(Leaf).Select(p => Vector3.Transform(p with { X = side * p.X }, swing)).ToList();
            Assert.True(open.Max(p => p.Y) <= Leaf.High.Y && open.Max(p => p.Y) < lowest, $"open leaf up to {open.Max(p => p.Y)}, the tube box down to {lowest}");
            Assert.True(open.Min(p => side * p.X) > Components.LauncherBox.Size.Z / 2 && open.Max(p => side * p.X) < Components.LauncherBox.Size.Z / 2 + 1,
                $"open leaf across {open.Min(p => p.X)}..{open.Max(p => p.X)}");
        }
    }
}
