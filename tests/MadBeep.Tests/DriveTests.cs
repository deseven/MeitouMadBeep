using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The vehicles that burn no fuel, on steam or on batteries: a motor drives what it should whatever is fitted beside it, and the engine keeps its sound.
/// </summary>
public class DriveTests
{
    static readonly VehicleDefinition[] s_vehicles = [.. Fleet.Vehicles.Where(v => v.Power is { Steam: not null } or { Electric: not null })];

    /// <summary>
    /// Everything <paramref name="slot"/> takes, and nothing at all.
    /// </summary>
    static ComponentDefinition?[] Choices(VehicleDefinition vehicle, string slot) =>
        [.. Fleet.Parts.Where(vehicle.Slots.Single(s => s.Id == slot).Takes), null];

    static VehicleDefinition Made(VehicleDefinition vehicle, params (string Slot, ComponentDefinition? Part)[] changes)
    {
        var fit = vehicle.Slots.Where(s => s.Stock is not null).ToDictionary(s => s.Id, s => s.Stock!);
        foreach (var (slot, part) in changes)
        {
            fit.Remove(slot);
            if (part is not null) fit[slot] = part;
        }
        return vehicle.WithInstalled(fit);
    }

    /// <summary>
    /// A motor drives the wheels of its own axle, each with its half, on any suspension and any wheels, and one of them, whichever it is, moves the vehicle
    /// on any of them.
    /// </summary>
    [Theory]
    [InlineData(MadBeepMod.BladeId)]
    [InlineData(MadBeepMod.DeadheadId)]
    [InlineData(MadBeepMod.OxId)]
    public void AMotorDrivesItsAxleOnAnySuspensionAndWheels(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        foreach (var rear in Choices(vehicle, "motor-rear"))
            foreach (var front in Choices(vehicle, "motor-front"))
                foreach (var springs in Choices(vehicle, "suspension").OfType<ComponentDefinition>())
                    foreach (var tyres in Choices(vehicle, "tyres").OfType<ComponentDefinition>())
                    {
                        var d = Made(vehicle, ("motor-rear", rear), ("motor-front", front), ("suspension", springs), ("tyres", tyres));
                        string what = $"{id} with {rear?.Id}, {front?.Id}, {springs.Id} and {tyres.Id}";
                        Assert.True(d.Problem() is null, $"{what}: {d.Problem()}");
                        Assert.Equal(4, d.Wheels.Count);
                        Assert.All(d.Wheels, w =>
                        {
                            var motor = w.Steers ? front : rear;
                            Assert.True(w.Driven == motor is not null && w.Watts == (motor?.Watts ?? 0) / 2, $"{what}: a wheel has {w.Watts} W");
                        });
                        Assert.Equal((rear?.Watts ?? 0) + (front?.Watts ?? 0), d.Power.Watts);
                        Assert.Equal(rear is not null || front is not null, d.Operable);
                        Assert.False(d.Powerless, $"{what} does not move");
                    }
    }

    /// <summary>
    /// Any batteries go beside any others and any motors, and their charge, their rate and the motors' power add up; of the Firefly's two motors the
    /// stronger gives no more than the weaker, since both rotors have to lift alike.
    /// </summary>
    [Theory]
    [InlineData(MadBeepMod.BladeId)]
    [InlineData(MadBeepMod.DeadheadId)]
    [InlineData(MadBeepMod.OxId)]
    [InlineData(MadBeepMod.FireflyId)]
    public void AnyBatteriesGoWithAnyMotors(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        string[] Bays(string kind) => [.. vehicle.Slots.Where(s => s.Kind == kind).Select(s => s.Id)];
        string[] motors = Bays(Components.MotorKind), batteries = Bays(Components.BatteryKind);
        foreach (var fit in Combinations(vehicle, motors).SelectMany(m => Combinations(vehicle, batteries).Select(b => m.Concat(b).ToArray())))
        {
            var d = Made(vehicle, fit);
            string what = $"{id} with {string.Join(", ", fit.Select(f => f.Part?.Id ?? "nothing"))}";
            Assert.True(d.Problem() is null, $"{what}: {d.Problem()}");
            ComponentDefinition[] parts = [.. fit.Select(f => f.Part).OfType<ComponentDefinition>()];
            ComponentDefinition[] driving = [.. parts.Where(p => p.Watts > 0)], holding = [.. parts.Where(p => p.Battery > 0)];
            Assert.Equal(id == MadBeepMod.FireflyId && driving.Length > 0 ? driving.Length * driving.Min(m => m.Watts) : driving.Sum(m => m.Watts), d.Power.Watts);
            Assert.Equal((holding.Sum(b => b.Battery), holding.Sum(b => b.ChargeRate)), (d.BatteryCapacity, d.ChargeRate));
            Assert.Equal(id == MadBeepMod.FireflyId ? driving.Length == 2 : driving.Length > 0, d.Operable);
        }
    }

    static IEnumerable<(string Slot, ComponentDefinition? Part)[]> Combinations(VehicleDefinition vehicle, string[] slots) => slots.Length == 0
        ? [[]]
        : Choices(vehicle, slots[0]).SelectMany(part => Combinations(vehicle, slots[1..]).Select(rest => ((string, ComponentDefinition?)[])[(slots[0], part), .. rest]));

    /// <summary>
    /// What is fitted beside the engine leaves its sound the same one: with another voice it would start anew. A second motor is heard, as another.
    /// </summary>
    [Fact]
    public void TheEngineSoundsTheSameWhateverElseIsFitted()
    {
        foreach (var v in s_vehicles)
        {
            Assert.NotNull(v.Stocked.EngineSound!.Voice);
            Assert.Equal(v.Stocked.EngineSound, Made(v, ("armour", Components.ScrapPlates)).EngineSound);
        }

        var ox = s_vehicles.Single(v => v.Id == MadBeepMod.OxId);
        Assert.NotEqual(ox.Stocked.EngineSound!.Voice, Made(ox, ("motor-front", Components.MediumMotor2)).EngineSound!.Voice);
    }
}
