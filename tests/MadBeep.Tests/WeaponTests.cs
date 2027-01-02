using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The guns in the mounts of whatever carries them, and the room there is for their ammunition.
/// </summary>
public class WeaponTests
{
    /// <summary>
    /// Every mount of every vehicle takes every gun (the MWP1's arm the mod's own only, which its pilot works), and a gunner of that part sits at it,
    /// near enough to load it from what it carries. A gun on the pintle fires over the head of a gunner who sits close under it
    /// (<see cref="Components.OnPosts"/>): its trunnions are 16 or more over the seat's point. Without a gun a mount is an ordinary seat.
    /// </summary>
    [Fact]
    public void EveryMountTakesEveryGunAndItsGunnerWorksIt()
    {
        foreach (var vehicle in Fleet.Vehicles)
            foreach (var slot in vehicle.Slots)
                foreach (var kit in Fleet.GunKits.Where(slot.Takes))
                {
                    var bare = vehicle.Stocked.With(slot.Id, kit);
                    Assert.All(bare.Stations, s => Assert.Empty(s.Weapons));
                    bool arm = kit.Id == Components.Mwp1Arm.Id;
                    foreach (var gun in Fleet.Guns)
                    {
                        string what = $"{gun.Id} in {vehicle.Id}'s {kit.Id}";
                        bool taken = !arm || gun.Weapon!.Building is null;
                        Assert.True(kit.Slots.All(s => s.Takes(gun) == taken), what);
                        if (taken) Works(kit.Slots.Aggregate(bare, (d, mount) => d.With(SlotDefinition.FittedId(slot.Id, mount.Id), gun)), slot.Id, kit, gun, arm, what);
                    }
                }
    }

    static void Works(VehicleDefinition armed, string slot, ComponentDefinition kit, ComponentDefinition gun, bool pilots, string what)
    {
        Assert.True(armed.Problem() is null, $"{what}: {armed.Problem()}");
        var stations = armed.Stations.Where(s => s.Weapons.Count > 0).ToArray();
        Assert.Equal(kit.Slots.Count, stations.Sum(s => s.Weapons.Count));
        var (first, count) = armed.SeatsOf(slot);
        foreach (var station in stations)
        {
            Assert.All(station.Weapons, w => Assert.Same(gun.Weapon, w.Weapon));
            Assert.Equal(pilots, station.Definition.Operator.IsDriver);
            if (pilots) continue;

            Assert.True(station.Seat >= first && station.Seat < first + count, $"{what}: seat {station.Seat} works it");
            var seat = armed.Seats[station.Seat];
            Assert.True(seat.LoadsWeapons && Vector3.Distance(station.Definition.Position, seat.Position) < 25, $"{what}: its gunner can't load it");
            if (station.Carriage is not { } carriage) continue;

            var over = station.Definition.Position + carriage.Elbow - seat.Position;
            Assert.True(new Vector2(over.X, over.Z).Length() >= 6 || over.Y >= 16, $"{what} stands {over} from its gunner's seat");
        }
    }

    /// <summary>
    /// A part with a weapon or mounts has room in its ammo store for a piece of whatever its weapons may fire, each an item of the mod's or the
    /// game's bolts.
    /// </summary>
    [Fact]
    public void AStoreTakesWhateverItsWeaponsFire()
    {
        foreach (var part in Fleet.Parts.Where(c => c.Weapons.Count > 0))
        {
            var weapons = part.Weapons.SelectMany(s => s.Places).Select(p => p.Weapon).OfType<WeaponDefinition>()
                .Concat(Fleet.Guns.Where(g => part.Slots.Any(s => s.Takes(g))).Select(g => g.Weapon!)).ToArray();
            Assert.NotEmpty(weapons);
            foreach (string id in weapons.SelectMany(w => w.Ammo).Distinct())
                Assert.True(Packs(part.AmmoStore!, [Cells[id]]), $"{part.Id} has no room for {id}");
        }
    }

    /// <summary>
    /// The cells each piece of ammunition takes, by its record's id.
    /// </summary>
    internal static Dictionary<string, (int Width, int Height)> Cells { get; } = Ammunition.Items.Select(a => (a.Id, a.Width, a.Height))
        .Concat(Ammunition.GameBolts.Select(b => (b.Id, b.Width, b.Height))).ToDictionary(a => a.Id, a => (a.Width, a.Height));

    /// <summary>
    /// Whether <paramref name="pieces"/> (cells across and down) all go into <paramref name="grid"/> one after another, each into the first
    /// free cells row by row from the top, left to right.
    /// </summary>
    internal static bool Packs(AmmoStoreDefinition grid, IEnumerable<(int Width, int Height)> pieces)
    {
        var taken = new bool[grid.Width, grid.Height];
        bool Free(int x, int y, int w, int h)
        {
            for (int i = x; i < x + w; i++)
                for (int j = y; j < y + h; j++)
                    if (taken[i, j]) return false;
            return true;
        }

        foreach (var (w, h) in pieces)
        {
            var spot = Enumerable.Range(0, grid.Height - h + 1).SelectMany(y => Enumerable.Range(0, grid.Width - w + 1).Select(x => (x, y)))
                .Where(p => Free(p.x, p.y, w, h)).Select(p => ((int x, int y)?)p).FirstOrDefault();
            if (spot is not { } at) return false;

            for (int i = at.x; i < at.x + w; i++)
                for (int j = at.y; j < at.y + h; j++)
                    taken[i, j] = true;
        }

        return true;
    }
}
