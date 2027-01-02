using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// What only the boats and ships have: a second screw, anchors, side thrusters.
/// </summary>
public class BoatTests
{
    /// <summary>
    /// The Cetus' second screw pushes beside the first at its own place, the first's mirror, as large and pitched as its component makes
    /// it, and two make it faster than one; alone it is the only screw, at its own place. The turn asked is the two screws' on average.
    /// </summary>
    [Fact]
    public void TheCetusSecondScrewPushesBesideTheFirst()
    {
        var stock = Fleet.Stock(MadBeepMod.CetusId);
        var one = stock.With("screw2", null);
        Assert.Empty(one.Hull!.MoreScrews);
        var second = Assert.Single(stock.Hull!.MoreScrews);
        Assert.Equal(stock.Hull.Screw!.Value * new Vector3(-1, 1, 1), second.Position);
        Assert.Equal(one.Hull.Screw, stock.Hull.Screw);
        Assert.Equal(HullScrew.Diameter(one), second.Diameter, 3);
        Assert.Equal(one.Hull.ScrewPitch, second.Pitch);
        Assert.True(stock.TopSpeed > one.TopSpeed);

        var mixed = stock.With("screw2", Components.LargeFastScrew);
        var fast = stock.With("screw", Components.LargeFastScrew).With("screw2", null);
        Assert.Equal(fast.Hull!.ScrewPitch, mixed.Hull!.MoreScrews.Single().Pitch);
        Assert.Equal(HullScrew.Diameter(fast), mixed.Hull.MoreScrews.Single().Diameter, 3);
        Assert.Equal((one.Hull.TurnRate + fast.Hull.TurnRate) / 2, mixed.Hull.TurnRate, 5);

        var alone = stock.With("screw", null).With("screw2", Components.LargeFastScrew).Hull!;
        Assert.Empty(alone.MoreScrews);
        Assert.Equal(fast.Hull.ScrewPitch, alone.ScrewPitch);
        Assert.Equal(second.Position, alone.Screw);
    }

    /// <summary>
    /// Every boat with an engine carries anchors, the paddled kayak none. Each hawse stands over the water at the design draft and outside the
    /// body's boxes.
    /// </summary>
    [Fact]
    public void EveryBoatButTheKayakCarriesAnchors()
    {
        foreach (var v in Fleet.Vehicles)
        {
            var gear = v.Stocked.Hull?.Anchors;
            Assert.True(gear is not null == (v.Medium == VehicleMedium.Water && v.Power.Source == PowerSource.Engine), $"{v.Id} and its anchors");
            foreach (var hawse in gear?.Places.Select(p => p.Hawse) ?? [])
            {
                float water = v.Hull!.Draft - v.Size.Y / 2;
                Assert.True(hawse.Y > water, $"{v.Id}'s hawse at y {hawse.Y} is under the water at {water}");
                Assert.All(v.Boxes, b => Assert.False(Vector3.Abs(hawse - b.Centre) is var d && d.X < b.Size.X / 2 && d.Y < b.Size.Y / 2
                    && d.Z < b.Size.Z / 2, $"{v.Id}'s hawse is inside a body box"));
            }
        }
    }

    /// <summary>
    /// A ship's side thrusters take a share of its engines' power as they are fitted: a stronger, tuned or second engine strengthens them, the
    /// high-performance set has half as much again, and without a set the hull has none.
    /// </summary>
    [Fact]
    public void SideThrustersFollowTheEnginesFitted()
    {
        static float Watts(VehicleDefinition d) => d.Hull!.Thrusters!.Watts;
        foreach (var vehicle in Fleet.Vehicles)
            foreach (var slot in vehicle.Slots.Where(s => s.Kind == Components.Thrusters))
            {
                Assert.Null(vehicle.Stocked.With(slot.Id, null).Hull!.Thrusters);
                foreach (var (standard, strong) in new[]
                {
                    (Components.MediumThrusters, Components.MediumHighPerformanceThrusters), (Components.LargeThrusters, Components.LargeHighPerformanceThrusters),
                }.Where(set => slot.Takes(set.Item1)))
                {
                    var fitted = vehicle.Stocked.With(slot.Id, standard);
                    var tuned = fitted.With("engine", Components.V20Diesel).With(SlotDefinition.FittedId("engine", Components.V20Diesel.Slots[0].Id), EngineUpgrades.HeavyTwinTurbo);
                    Assert.True(Watts(tuned) > Watts(fitted) && Watts(fitted) > 0, vehicle.Id);
                    Assert.Equal(Watts(fitted) / fitted.Power.Watts, Watts(tuned) / tuned.Power.Watts, 4);
                    Assert.Equal(1.5f * Watts(tuned), Watts(tuned.With(slot.Id, strong)), 0);
                }
            }

        var dugong = Fleet.Stock(MadBeepMod.DugongId);
        Assert.Equal(2 * Watts(dugong), Watts(dugong.With("engine2", dugong.Installed["engine"])), 0);
    }
}
