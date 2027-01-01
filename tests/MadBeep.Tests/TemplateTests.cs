using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The templates: every vehicle with an engine has the common line, every template works as fitted (it moves, has what it runs on and its turrets
/// have their electricity), the upgraded fit is no slower than stock (but for the Well's), and a fit for a fight is armoured and armed.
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
            if (d.Power.Electric is not null)
            {
                // Its lamps and turrets live off its batteries.
                Assert.True(d.BatteryCapacity > 0, $"{vehicle.Name}:{name} has no battery");
                continue;
            }

            if (d.Power.Steam is not null) Assert.True(d.WaterCapacity > 0 && d.CarbonCapacity > 0, $"{vehicle.Name}:{name} has nothing to make steam of");
            float draw = d.Lights.Sum(l => l.Draw) + d.Stations.Sum(s => s.Draw);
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
                Assert.Contains(d.Stations, s => s.Weapons.Count > 0);
                Assert.DoesNotContain(d.AllSlots, s => s.Kind == Components.Turret && !d.Installed.ContainsKey(s.Id));
            }
    }

    /// <summary>
    /// The Well's engine stays what it is and lifts whatever it carries: the carbon for its longer way slows it.
    /// </summary>
    [Fact]
    public void EveryVehicleWithAnEngineHasTheCommonLineAndItsUpgradedFitIsNoSlowerThanStock()
    {
        foreach (var vehicle in s_vehicles.Where(v => v.Power.Source == PowerSource.Engine))
        {
            Assert.Contains(MadBeepMod.Upgraded, vehicle.TemplateNames);
            Assert.Contains(MadBeepMod.Max, vehicle.TemplateNames);
            Assert.True(vehicle.Id == MadBeepMod.WellId || vehicle.WithInstalled(vehicle.Template(MadBeepMod.Upgraded)!).TopSpeed >= vehicle.Stocked.TopSpeed, $"{vehicle.Name} upgraded is slower than stock");
        }

        Assert.Equal([VehicleTemplate.Stock], s_vehicles.Single(v => v.Id == MadBeepMod.KayakId).TemplateNames);
    }
}
