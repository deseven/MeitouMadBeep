using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The tanks that are not ordinary parts: the ones built into a chassis and the trucks' tankers.
/// </summary>
public class FuelTests
{
    /// <summary>
    /// The tanks built into a chassis hold its fuel between them, under names of their own, in pairs that mirror each other, inside its box and
    /// under its middle.
    /// </summary>
    [Fact]
    public void BuiltInTanksLieInTheirHullInPairs()
    {
        var built = Fleet.Vehicles.Where(v => v.BuiltInTanks.Count > 0).ToArray();
        Assert.Equal([MadBeepMod.CetusId, MadBeepMod.DromedaryId, MadBeepMod.DugongId], built.Select(v => v.Id).Order(StringComparer.Ordinal));
        foreach (var v in built)
        {
            Assert.Equal(v.FuelCapacity, v.BuiltInTanks.Sum(t => t.Capacity));
            Assert.Equal(v.BuiltInTanks.Count, v.BuiltInTanks.Select(t => t.Name).Distinct().Count());
            Assert.All(v.BuiltInTanks, t => Assert.True(Vector3.Abs(t.Position) is var p && p.X < v.Size.X / 2 && p.Y < v.Size.Y / 2 && p.Z < v.Size.Z / 2
                && t.Position.Y < 0, $"{v.Id} {t.Name}"));
            Assert.All(v.BuiltInTanks.Chunk(2), pair => Assert.Equal((pair[0].Position with { X = -pair[0].Position.X }, pair[0].Capacity), (pair[1].Position, pair[1].Capacity)));
        }
    }

    /// <summary>
    /// A truck's tanker carries fuel as cargo, which its own engine leaves alone until told otherwise, and leaves the truck its own tanks and its
    /// cab's storage. Several workers at once fill and draw from it and from built-in tanks, and from no other tank (the owner's decision).
    /// </summary>
    [Fact]
    public void ATankersFuelIsCargo()
    {
        ComponentDefinition[] tankers = [Components.MuleTanker, Components.LorisTanker];
        foreach (var (truck, tanker) in Fleet.Vehicles.SelectMany(v => tankers.Where(t => v.Slots.Any(s => s.Id == "body" && s.Takes(t))).Select(t => (v.Stocked, t))))
        {
            var loaded = truck.With("body", tanker);
            Assert.Equal((truck.FuelCapacity, truck.Bare.Inventory), (loaded.FuelCapacity, loaded.Inventory));
            Assert.Contains(loaded.FuelSlots, s => s.Slot == "body" && s.Cargo == tanker.FuelCargo && s.Default == new FuelTap(Use: false, Gives: true, Takes: true));
            Assert.Equal((false, true), (loaded.FuelShared, loaded.FuelCargoShared));
        }

        Assert.Equal(tankers.Select(t => t.Id), Fleet.Parts.Where(c => c.FuelCargo > 0 || c.FuelShared).Select(c => c.Id));
        Assert.All(Fleet.Vehicles, v => Assert.Equal((v.BuiltInTanks.Count > 0, false), (v.Stocked.FuelShared, v.Stocked.FuelCargoShared)));
    }
}
