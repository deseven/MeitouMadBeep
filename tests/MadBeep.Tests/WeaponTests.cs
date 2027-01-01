using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The mod's own weapons as the owner asked for them: the heavy machine gun's figures, the Gatling gun on every mount and the MWP1's arm,
/// the rocket launcher on the MWP1's back only, each weapon's ammunition an item the ammo store of whatever carries it takes, and who loads one
/// from what it carries.
/// </summary>
public class WeaponTests
{
    static readonly VehicleDefinition[] s_vehicles = MadBeepMod.Catalogue.Value.Vehicles;
    static readonly ComponentDefinition[] s_components = MadBeepMod.Catalogue.Value.Components;

    static GunDefinition Gun(ComponentDefinition c) => Assert.IsType<GunWeapon>(c.Weapon!.Behaviour).Gun;

    static SalvoDefinition Launcher => Assert.IsType<SalvoLauncher>(Components.RocketLauncher.Behaviour).Launcher;

    /// <summary>
    /// The harpoon mkII's pierce at most (the game's strongest harpoon a shot) and the best plate's pierce defence a piece.
    /// </summary>
    const float HarpoonMax = 112, BestPlate = 90;

    /// <summary>
    /// The machine gun: two shots a second, each above any harpoon and still through the best plate; on target at high skill (its own
    /// spread small, the gunner's unsteadiness gone at 100) and wild at none; further than the Gatling gun.
    /// </summary>
    [Fact]
    public void TheMachineGunHitsHardAndTrue()
    {
        var gun = Gun(Components.MachineGun);
        Assert.Equal(0.5f, gun.Interval);
        Assert.True(gun.DamageMin > BestPlate && gun.DamageMax > HarpoonMax);
        Assert.True(gun.Spread <= 0.4f && gun.Unsteady(100) == 0);
        Assert.True(gun.Unsteady(0) >= 5);
        Assert.True(gun.Range > Gun(Components.GatlingGun).Range);
    }

    /// <summary>
    /// The Gatling gun: twenty shots a second once spun up (over a second from rest, longer to run down), its barrels turning a sixth a shot
    /// and its sound one loop; a spread wide whoever works it; a rifle round through no armour and leather but stopped by plate; electricity
    /// for its drive.
    /// </summary>
    [Fact]
    public void TheGatlingSpinsUpAndSprays()
    {
        var gun = Gun(Components.GatlingGun);
        var weapon = Components.GatlingGun.Weapon!;
        Assert.Equal(20, 1 / gun.Interval, 0.01f);
        Assert.True(gun.SpinUp is >= 1 and <= 1.5f && gun.SpinDown > gun.SpinUp);
        Assert.True(gun.Spread is >= 2 and <= 3);
        Assert.True(gun.DamageMin > 35 && gun.DamageMax < BestPlate && gun.DamageMax < Gun(Components.MachineGun).DamageMin);
        Assert.Single(weapon.Spinning);
        Assert.Equal(MathF.Tau / 6 / gun.Interval, weapon.SpinRate, 0.01f);
        Assert.NotNull(weapon.SpinSound);
        Assert.True(weapon.FlashGap > gun.Interval && weapon.Draw > 0);
        Assert.Equal(Components.MachineGun.Weapon!.Carriage!.Fixed, weapon.Carriage!.Fixed);
    }

    /// <summary>
    /// The Gatling gun goes where the machine gun goes: any turret mount and the MWP1's arm, which still refuses the game's turrets; the
    /// rocket launcher goes on the MWP1's back and nowhere else, and the arm not there.
    /// </summary>
    [Fact]
    public void TheGatlingFitsEveryMountAndTheLauncherOnlyTheBack()
    {
        var gatling = Components.GatlingGun;
        Assert.Equal((Components.MachineGun.Kind, Components.MachineGun.Width, Components.MachineGun.Height), (gatling.Kind, gatling.Width, gatling.Height));
        Assert.All(s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret)), kit => Assert.All(kit.Slots, s => Assert.True(s.Takes(gatling), kit.Id)));
        Assert.All(s_components.Where(c => c.Weapon is { Building: not null }), turret => Assert.All(Components.Mwp1Arm.Slots, s => Assert.False(s.Takes(turret))));

        var mwp1 = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id).Stocked;
        string[] pods = ["left", "right", "back"];
        Assert.Equal([false, false, true], pods.Select(p => mwp1.Slots.Single(s => s.Id == p).Takes(Components.Mwp1Launcher)));
        Assert.Equal([true, true, false], pods.Select(p => mwp1.Slots.Single(s => s.Id == p).Takes(Components.Mwp1Arm)));
        foreach (var vehicle in s_vehicles.Where(v => v.Id != MadBeepMod.Mwp1Id))
            Assert.All(vehicle.Slots, s => Assert.False(s.Takes(Components.Mwp1Launcher), vehicle.Id));
    }

    /// <summary>
    /// Every station of <paramref name="vehicle"/> as it comes and with each part its slots take.
    /// </summary>
    static IEnumerable<(string Fit, VehicleDefinition Fitted, WeaponStation Station)> Stations(VehicleDefinition vehicle)
    {
        var fits = vehicle.Stocked.Slots.SelectMany(slot => s_components.Where(slot.Takes).Select(c => (Fit: $"{vehicle.Id} {slot.Id} {c.Id}", Fitted: vehicle.Stocked.With(slot.Id, c))));
        return fits.Prepend((Fit: vehicle.Id, Fitted: vehicle.Stocked)).SelectMany(f => f.Fitted.Stations.Select(s => (f.Fit, f.Fitted, s)));
    }

    /// <summary>
    /// A gunner who sits at the gun loads it with the rounds it carries first; what a driver or pilot fires from its seat (the MWP1's arms
    /// and its rocket launcher) has the ammo store alone.
    /// </summary>
    [Fact]
    public void AGunnerAtTheGunLoadsItAndADriverDoesNot()
    {
        var stations = s_vehicles.SelectMany(Stations).ToList();
        foreach (var (fit, fitted, station) in stations)
        {
            Assert.Equal(!station.Definition.Operator.IsDriver, Loads(fitted, station));
            if (station.Definition.Operator.IsDriver) continue;

            float away = Vector3.Distance(station.Definition.Position, fitted.Seats[station.Seat].Position);
            Assert.True(away < 25, $"{fit} {station.Id}: its gunner sits {away} units from the gun");
        }

        string[] remote = [.. stations.Where(s => !Loads(s.Fitted, s.Station)).Select(s => $"{s.Fitted.Id} {s.Station.Id}").Distinct().Order()];
        Assert.Equal([$"{MadBeepMod.Mwp1Id} back/launcher", $"{MadBeepMod.Mwp1Id} left/arm", $"{MadBeepMod.Mwp1Id} right/arm"], remote);

        static bool Loads(VehicleDefinition fitted, WeaponStation station) =>
            station.Definition.Operator.IsDriver ? fitted.Seats.Any(s => s.Driver && s.LoadsWeapons) : fitted.Seats[station.Seat].LoadsWeapons;
    }

    /// <summary>
    /// The launcher on the back: one station the pilot works, its one launcher with the owner's figures (twenty tubes, 2 s a tube, 30 to
    /// 150 m, six hostiles at least), its carriage turning all round and tilting past the rocket's launch, twenty mouths at the tubes'
    /// fronts, each followed in the ripple by the one diagonally opposite it, the stock warhead; it brings a box of its own and room for a
    /// full reload and a spare crate of rockets, and its sweep stays within a metre of its turntable, which stands behind the torso, a
    /// little over the roof's rear.
    /// </summary>
    [Fact]
    public void TheLauncherRipplesTwentyRocketsIntoACrowd()
    {
        var launcher = Launcher;
        Assert.Equal((20, 2f, 1500f, 300f, 6), (launcher.Tubes, launcher.ReloadSeconds, launcher.Range, launcher.MinRange, launcher.MinTargets));
        Assert.Same(ShellDefinition.Warhead, launcher.Shell.Blast);
        Assert.Equal(20, launcher.Mouths.Count);
        Assert.Equal(20, launcher.Mouths.Distinct().Count());
        for (int i = 0; i < 20; i += 2)
            Assert.Equal(Vector2.Zero, new Vector2(launcher.Mouths[i].X + launcher.Mouths[i + 1].X, launcher.Mouths[i].Y + launcher.Mouths[i + 1].Y));
        Assert.Equal([Components.RocketCrateId], Components.RocketLauncher.Ammo);
        Assert.Equal([launcher.Shell], Components.RocketLauncher.Shells);
        var carriage = Components.RocketLauncher.Carriage!;
        Assert.True(carriage.Left >= MathF.PI && carriage.Right >= MathF.PI && carriage.Up > launcher.Shell.Elevation);

        var mwp1 = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id);
        var stock = mwp1.Stocked;
        var fitted = stock.With("back", Components.Mwp1Launcher);
        Assert.Null(fitted.Problem());
        var station = Assert.Single(fitted.Stations, s => s.Weapons.Count > 0);
        Assert.Equal("back/launcher", station.Id);
        Assert.Equal(-1, station.Seat);
        Assert.Same(Components.RocketLauncher, Assert.Single(station.Weapons).Weapon);
        Assert.Equal(stock.Boxes.Count, fitted.Boxes.Count);
        Assert.Null(fitted.Inventory);
        Assert.Equal(new AmmoStoreDefinition(8, 12), fitted.AmmoGrid);
        Assert.True(CatalogueTests.Packs(fitted.AmmoGrid!, Enumerable.Repeat((8, 4), launcher.Tubes / Components.CrateRockets + 1)), "a reload and a spare crate");
        Assert.True(fitted.Mass - stock.Mass > 400, "heavier than the cargo box it replaces");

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
    /// The tube box as art/mwp1_launcher.py draws it, in its own space (origin at the trunnions, +z along the tubes): its stubs across, its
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

        var mwp1 = s_vehicles.Single(v => v.Id == MadBeepMod.Mwp1Id);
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

    /// <summary>
    /// Every weapon of the mod's takes its ammunition only as items of the mod's own, the game's turrets the game's bolts, and each fits the ammo
    /// store of the part that carries the weapon: the guns' cans and crates and the bolts the smallest mount's, the rockets' crate the launcher's.
    /// </summary>
    [Fact]
    public void EachWeaponsAmmunitionFitsItsStore()
    {
        var items = Components.AmmoItems.ToDictionary(a => a.Id);
        Assert.Equal([Components.CanId, Components.CrateId], Components.MachineGun.Weapon!.Ammo);
        Assert.Equal([Components.GatlingCanId, Components.GatlingCrateId], Components.GatlingGun.Weapon!.Ammo);
        Assert.Equal(Components.GatlingGun.Weapon.Ammo, Gun(Components.GatlingGun).Ammo);

        foreach (var kit in s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret)))
            foreach (var id in Components.MachineGun.Weapon.Ammo.Concat(Components.GatlingGun.Weapon.Ammo))
                Assert.True(CatalogueTests.Packs(kit.AmmoStore!, [(items[id].Width, items[id].Height)]), $"{kit.Id} {id}");
        Assert.True(CatalogueTests.Packs(Components.Mwp1Launcher.AmmoStore!, Enumerable.Repeat((8, 4), 3)));
        Assert.Equal(Components.CrateRockets, items[Components.RocketCrateId].Rounds);

        // The game's turrets fire the game's bolts, one grade each: regulars from the crossbows, heavies from the harpoon guns.
        Assert.All(new[] { Components.MountedCrossbow, Components.MountedCrossbowMk2 }, t => Assert.Equal([TurretWeapon.RegularBolts], t.Weapon!.Ammo));
        Assert.All(new[] { Components.HarpoonTurret, Components.HarpoonTurretMk2, Components.DoubleHarpoonTurret, Components.MultiHarpoonTurret },
            t => Assert.Equal([TurretWeapon.HeavyBolts], t.Weapon!.Ammo));
        foreach (var kit in s_components.Where(c => c.Slots.Any(s => s.Kind == Components.Turret)))
            foreach (var bolts in Components.GameBolts)
                Assert.True(CatalogueTests.Packs(kit.AmmoStore!, [(bolts.Width, bolts.Height)]), $"{kit.Id} {bolts.Id}");
        Assert.All(Components.AmmoItems, a => Assert.Equal(a.Name, Components.AmmoTexts(a.Id, "name", t => t)));
        Assert.All(Components.AmmoItems, a => Assert.Equal(a.Text, Components.AmmoTexts(a.Id, "description", t => t)));
    }

    /// <summary>
    /// Ammunition is priced by weight at one rate, so a smaller round costs less and a rocket more; a can and a crate of one round cost
    /// the same a round.
    /// </summary>
    [Fact]
    public void AmmunitionIsPricedByWeight()
    {
        var items = Components.AmmoItems.ToDictionary(a => a.Id);
        float Each(string id) => items[id].Value / (float)items[id].Rounds;
        Assert.Equal(Each(Components.GatlingCanId), Each(Components.GatlingCrateId));
        Assert.True(Each(Components.GatlingCrateId) < Each(Components.CrateId));
        Assert.True(Each(Components.RocketCrateId) > 50 * Each(Components.CrateId));
        Assert.All(Components.AmmoItems, a => Assert.True(a.Kg / a.Rounds < (a.Id == Components.RocketCrateId ? 10 : 0.2f), a.Id));
    }

    /// <summary>
    /// The Puma's Gatling truck: the Gatling gun on its pedestal, its gunner working it with the V8's electricity.
    /// </summary>
    [Fact]
    public void ThePumaCarriesAGatlingGun()
    {
        var puma = s_vehicles.Single(v => v.Id == MadBeepMod.PumaId);
        var armed = puma.WithInstalled(puma.Template("gatling")!);
        Assert.Null(armed.Problem());
        var station = Assert.Single(armed.Stations, s => s.Weapons.Count > 0);
        Assert.Equal("Gunner", armed.Seats[station.Seat].Name);
        Assert.Same(Components.GatlingGun.Weapon, Assert.Single(station.Weapons).Weapon);
        Assert.True(armed.Power.Generates >= station.Draw);
    }
}
