using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The templates: every vehicle with an engine has the common line, every template works as fitted (it moves, has what it runs on, its turrets have
/// their electricity and their rounds), and a fit for a fight is armoured and armed.
/// </summary>
public class TemplateTests
{
    [Theory]
    [MemberData(nameof(Fleet.Ids), MemberType = typeof(Fleet))]
    public void EveryTemplateMovesAndHasWhatItRunsOn(string id)
    {
        var vehicle = Fleet.Vehicle(id);
        foreach (string name in vehicle.TemplateNames.Where(n => n != VehicleTemplate.Bare))
        {
            var d = vehicle.Fitted(name);
            string what = $"{vehicle.Name}:{name}";
            Assert.True(d.Operable && !d.Powerless, $"{what} does not move as fitted");
            if (d.Power.Source != PowerSource.Engine) continue;

            Assert.True(d.Power.Electric is not null ? d.BatteryCapacity > 0
                : d.Power.Steam is not null ? d.WaterCapacity > 0 && d.CarbonCapacity > 0
                : d.FuelCapacity > 0, $"{what} has nothing to run on");
            // An electric vehicle's lamps and turrets live off its batteries.
            float draw = d.Lights.Sum(l => l.Draw) + d.Stations.Sum(s => s.Draw);
            Assert.True(d.Power.Electric is not null || draw <= d.Power.Generates, $"{what} draws {draw} of {d.Power.Generates}");
        }
    }

    /// <summary>
    /// A template is spawned with ammunition for each of its weapons and with nothing else, and all of it fits its ammo store as the framework puts
    /// it there: the items by their record ids in ordinal order, each into the first free cells row by row (the engine's auto-add).
    /// </summary>
    [Fact]
    public void ATemplatesWeaponsHaveTheirRoundsAndTheyFitItsStore()
    {
        foreach (var vehicle in Fleet.Vehicles)
            foreach (var template in vehicle.Templates)
            {
                var d = vehicle.Fitted(template.Name);
                string what = $"{vehicle.Id}:{template.Name}";
                var weapons = d.Stations.SelectMany(s => s.Weapons).Select(w => w.Weapon).ToArray();
                Assert.All(weapons, w => Assert.True(w.Ammo.Any(template.Cargo.ContainsKey), $"{what} has a weapon without rounds"));
                Assert.All(template.Cargo.Keys, id => Assert.True(weapons.Any(w => w.Ammo.Contains(id)), $"{what} carries {id}, which nothing on it fires"));
                if (template.Cargo.Count > 0)
                    Assert.True(WeaponTests.Packs(d.AmmoGrid!, template.Cargo.OrderBy(c => c.Key, StringComparer.Ordinal).SelectMany(c => Enumerable.Repeat(WeaponTests.Cells[c.Key], c.Value))), what);
            }
    }

    /// <summary>
    /// A fit for a fight is armoured where the vehicle takes armour, and a gun is in every gunner's mount it has.
    /// </summary>
    [Fact]
    public void EveryAttackFitIsArmouredAndArmedAtEveryMount()
    {
        string[] fights = ["attack", "assault"];
        foreach (var vehicle in Fleet.Vehicles)
            foreach (string name in vehicle.TemplateNames.Where(fights.Contains))
            {
                var d = vehicle.Fitted(name);
                if (vehicle.Slots.Any(s => s.Kind == Components.Armour))
                    Assert.True(d.Installed.Values.Any(c => c.Kind == Components.Armour), $"{vehicle.Name}:{name} has no armour");
                Assert.Contains(d.Stations, s => s.Weapons.Count > 0);
                Assert.DoesNotContain(d.AllSlots, s => s.Kind == Components.Turret && !d.Installed.ContainsKey(s.Id));
            }
    }

    /// <summary>
    /// Every vehicle with an engine has the common line, and its upgraded fit is no slower than stock. But for the Well, whose engine stays what it is:
    /// the carbon for its longer way slows it.
    /// </summary>
    [Fact]
    public void EveryVehicleWithAnEngineHasTheCommonLine()
    {
        foreach (var vehicle in Fleet.Vehicles.Where(v => v.Power.Source == PowerSource.Engine))
        {
            Assert.Contains(MadBeepMod.Max, vehicle.TemplateNames);
            Assert.True(vehicle.Fitted(MadBeepMod.Upgraded).TopSpeed >= vehicle.Stocked.TopSpeed || vehicle.Id == MadBeepMod.WellId, $"{vehicle.Name} upgraded is slower than stock");
        }
    }
}
