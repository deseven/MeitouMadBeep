using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The templates: every vehicle with an engine has the common line, every template works as fitted (it moves and its turrets have their
/// electricity), the upgraded fit is no slower than stock, and a fit for a fight is armoured and armed.
/// </summary>
public class TemplateTests
{
    static readonly VehicleDefinition[] s_vehicles = MadBeepMod.Catalogue.Value.Vehicles;

    public static TheoryData<string> Vehicles => [.. s_vehicles.Select(v => v.Id)];

    [Theory]
    [MemberData(nameof(Vehicles))]
    public void EveryTemplateIsSoundMovesAndPowersItsTurrets(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        Assert.Null(vehicle.Problem());
        foreach (string name in vehicle.TemplateNames.Where(n => n != VehicleTemplate.Bare))
        {
            var d = vehicle.WithInstalled(vehicle.Template(name)!);
            Assert.True(d.Operable && !d.Powerless, $"{vehicle.Name}:{name} does not move as fitted");
            float draw = d.Lights.Sum(l => l.Draw) + d.Seats.Sum(s => s.Turret?.Draw ?? 0);
            Assert.True(draw <= d.Power.Generates, $"{vehicle.Name}:{name} draws {draw} of {d.Power.Generates}");
        }
    }

    /// <summary>
    /// A fit for a fight is armoured where the vehicle takes armour, and a gun is in every gunner's mount it has.
    /// </summary>
    [Fact]
    public void EveryAttackFitIsArmouredAndArmedAtEveryMount()
    {
        string[] fights = ["attack", "assault"];
        foreach (var vehicle in s_vehicles)
            foreach (string name in vehicle.TemplateNames.Where(fights.Contains))
            {
                var d = vehicle.WithInstalled(vehicle.Template(name)!);
                if (vehicle.Slots.Any(s => s.Kind == Components.Armour))
                    Assert.True(d.Installed.Values.Any(c => c.Kind == Components.Armour), $"{vehicle.Name}:{name} has no armour");
                Assert.Contains(d.Seats, s => s.Turret is not null);
                Assert.DoesNotContain(d.AllSlots, s => s.Kind == Components.Turret && !d.Installed.ContainsKey(s.Id));
            }
    }

    [Fact]
    public void EveryVehicleWithAnEngineHasTheCommonLineAndItsUpgradedFitIsNoSlowerThanStock()
    {
        foreach (var vehicle in s_vehicles.Where(v => v.Slots.Any(s => s.Kind == Components.Engine)))
        {
            Assert.Contains(MadBeepMod.Upgraded, vehicle.TemplateNames);
            Assert.Contains(MadBeepMod.Max, vehicle.TemplateNames);
            Assert.True(vehicle.WithInstalled(vehicle.Template(MadBeepMod.Upgraded)!).TopSpeed >= vehicle.Stocked.TopSpeed, $"{vehicle.Name} upgraded is slower than stock");
        }

        Assert.Equal([VehicleTemplate.Stock], s_vehicles.Single(v => v.Id == MadBeepMod.KayakId).TemplateNames);
    }
}
