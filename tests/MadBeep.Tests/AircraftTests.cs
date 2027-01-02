using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// What the aircraft lift whose lift the owner settled.
/// </summary>
public class AircraftTests
{
    /// <summary>
    /// A rider with armour, weapons and a pack (kg).
    /// </summary>
    const float Rider = 140;

    /// <summary>
    /// The Firefly is a transport: stock it lifts its five seats filled, but not both door guns with the cargo under armour plates, which need the
    /// strongest motors. With heavy plating in the plates' place those don't lift it either, not even on the long blades, unless the batteries at its
    /// sides stay behind. Each of its templates takes off with all its seats filled.
    /// </summary>
    [Fact]
    public void TheStockFireflyLiftsItsCrewAndItsFullKitNeedsTheStrongestMotors()
    {
        var vehicle = Fleet.Vehicle(MadBeepMod.FireflyId);
        var stock = vehicle.Stocked;
        Assert.Equal(5, stock.Seats.Count);

        var kitted = stock.With("left", Components.DoorGun).With("right", Components.DoorGun).With("bay", Components.LashedCargo).With("armour", Components.ArmourPlates);
        Assert.True(kitted.Powerless);
        var strongest = kitted.With("motor-left", Components.HeavyMotor3).With("motor-right", Components.HeavyMotor3);
        Assert.False(strongest.Powerless);
        Assert.True(strongest.Flight!.TakesOff(strongest.Power.Watts, strongest.Mass + Rider));

        var heavy = strongest.With("armour", Components.HeavyPlating).With("rotor", Components.BroadLongBlades);
        Assert.True(heavy.Powerless);
        Assert.False(heavy.With("battery2", null).With("battery3", null).Powerless);

        Assert.All(vehicle.TemplateNames.Where(n => n != VehicleTemplate.Bare), name =>
        {
            var d = vehicle.Fitted(name);
            Assert.True(d.Flight!.TakesOff(d.Power.Watts, d.Mass + d.Seats.Count * Rider), name);
        });
    }

    /// <summary>
    /// The Well's engine lifts it, as it comes and with each of its templates, with its tank and its bunker full and a laden pilot: with a twentieth more
    /// than it weighs, and up at a meter a second or faster.
    /// </summary>
    [Fact]
    public void TheWellFliesOnSteamWithItsStoresFullAndALadenPilot()
    {
        var vehicle = Fleet.Vehicle(MadBeepMod.WellId);
        Assert.All(vehicle.TemplateNames.Where(n => n != VehicleTemplate.Bare), name =>
        {
            var d = vehicle.Fitted(name);
            float watts = d.Power.Watts, mass = d.Mass + d.FuelMass + Rider;
            Assert.True(d.Flight!.Lifts(watts) >= 1.05f * mass * 98.1f && d.Flight.Climb(watts, mass) >= 10, $"{name}: {mass} kg, {d.Flight.Climb(watts, mass) / 10:0.00} m/s up");
        });
    }
}
