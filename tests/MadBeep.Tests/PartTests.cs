using System.Reflection;
using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The shared parts: none is forgotten in a list, each is named, described and listed where a player looks for it, and goes where its tier says.
/// </summary>
public class PartTests
{
    /// <summary>
    /// The lists of parts and of vehicles are kept by hand: a part left out of its file's list would only be missing from the game, and a vehicle
    /// left out of the catalogue too.
    /// </summary>
    [Fact]
    public void EveryPartAndEveryVehicleThatIsDeclaredIsListed()
    {
        static IEnumerable<T> Declared<T>(params Type[] types) => types.SelectMany(t => t.GetFields(BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic))
            .Where(f => f.FieldType == typeof(T)).Select(f => (T)f.GetValue(null)!);

        Assert.Equal([], Declared<ComponentDefinition>(typeof(Components), typeof(EngineUpgrades)).Select(c => c.Id).Except(Fleet.Parts.Select(c => c.Id)));
        Assert.Equal([], Declared<string>(typeof(MadBeepMod)).Where(id => id.StartsWith("madbeep-", StringComparison.Ordinal)).Except(Fleet.Vehicles.Select(v => v.Id)));
    }

    /// <summary>
    /// The framework finds nothing wrong with any part, and some slot takes it.
    /// </summary>
    [Fact]
    public void EveryPartIsSoundAndHasASlotThatTakesIt()
    {
        SlotDefinition[] slots = [.. Fleet.Vehicles.SelectMany(v => v.Slots), .. Fleet.Parts.SelectMany(c => c.Slots)];
        foreach (var part in Fleet.Parts)
        {
            Assert.True(part.Problem() is null, $"{part.Id}: {part.Problem()}");
            Assert.True(slots.Any(s => s.Takes(part)), $"no slot takes {part.Id}");
        }
    }

    /// <summary>
    /// A vehicle's own part carries its name, is in its group of the item picker and is taken by it alone; a shared part names no vehicle and is in
    /// a group of its kind's.
    /// </summary>
    [Fact]
    public void APartIsNamedAndGroupedAfterItsVehicleOrAfterNone()
    {
        string[] names = [.. Fleet.Vehicles.Select(v => v.Name)];
        foreach (var part in Fleet.Parts)
        {
            string[] named = [.. names.Where(n => part.Name.Split(' ').Contains(n))];
            string group = Components.Group(part);
            if (Catalogue.Owner(part) is not { } owner)
            {
                Assert.True(named.Length == 0, $"the shared {part.Name} names a vehicle");
                Assert.DoesNotContain(names, n => group.Split(' ', ':').Contains(n));
                continue;
            }

            Assert.Equal([owner.Name], named);
            Assert.Equal([owner.Name], Fleet.Vehicles.Where(v => v.Slots.Any(s => s.Takes(part))).Select(v => v.Name));
            Assert.Equal(owner.Name + ": components", group);
        }
    }

    /// <summary>
    /// Every part's item says what it is for, in a tooltip's few lines.
    /// </summary>
    [Fact]
    public void EveryPartHasAShortDescription() => Assert.All(Fleet.Parts, c => Assert.InRange(c.Description.Length, 20, 110));

    /// <summary>
    /// No storage grid is bigger than 20 by 20, which fills the screen: a big storage is several grids.
    /// </summary>
    [Fact]
    public void AStorageIsGridsOfAtMostTwentyByTwenty() =>
        Assert.All(Fleet.Parts.Select(c => (c.Id, c.Inventory)).Concat(Fleet.Vehicles.Select(v => (v.Id, v.Inventory))),
            s => Assert.True(s.Inventory is null or { Width: <= 20, Height: <= 20 }, s.Id));

    /// <summary>
    /// A bay for an engine, a tank or a battery takes its tier's and the smaller tiers' (the Biter's is too short for the longest engines); one for a
    /// gearbox or a motor, and an engine's places for upgrades, their own tier's only.
    /// </summary>
    [Fact]
    public void ABayTakesItsTierAndTheSmallerOnes()
    {
        string[] own = [Components.GearboxKind, Components.MotorKind];
        foreach (var vehicle in Fleet.Vehicles)
            foreach (var bay in vehicle.Slots)
            {
                if (Tier(bay.Kind) is not { } tier) continue;
                var parts = Fleet.Parts.Where(p => p.Kind == bay.Kind).ToLookup(p => bay.Takes(p), p => tier(p));
                var biggest = parts[true].Max();
                Assert.True(!own.Contains(bay.Kind) || parts[true].All(t => t == biggest), $"{vehicle.Id}'s {bay.Id} takes smaller ones");
                Assert.True(vehicle.Id == MadBeepMod.BiterId && bay.Kind == Components.Engine
                    || parts[false].All(t => own.Contains(bay.Kind) ? t != biggest : t > biggest), $"{vehicle.Id}'s {bay.Id} refuses what is no bigger than others it takes");
            }

        var upgrades = Fleet.Parts.Where(p => p.Kind == Components.EngineUpgrade).ToArray();
        foreach (var engine in Fleet.Parts.Where(p => p.Kind == Components.Engine))
            foreach (var place in engine.Slots)
                Assert.All(upgrades, u => Assert.Equal(Components.UpgradeTier(u) == Components.TierOf(engine), place.Takes(u)));
    }

    static Func<ComponentDefinition, EngineTier>? Tier(string kind) => kind switch
    {
        Components.Engine => Components.TierOf,
        Components.GearboxKind => Components.GearboxTier,
        Components.TankKind or Components.MotorKind or Components.BatteryKind or Components.WaterKind or Components.CarbonKind => Components.TankTier,
        _ => null,
    };

    /// <summary>
    /// An AWD kit goes only where it does something: some wheel isn't driven without it, and a shaft drives the others (each of an electric
    /// vehicle's axles has a motor).
    /// </summary>
    [Fact]
    public void AnAwdKitGoesOnlyWhereItDrivesMoreWheels() =>
        Assert.All(Fleet.Vehicles.Where(v => v.Slots.Any(s => s.Takes(Components.TransferCase))),
            v => Assert.True(v.Stocked.Wheels.Any(w => !w.Driven) && v.Power.Electric is null, v.Id));

    /// <summary>
    /// An engine's upgrades do what they say: fuel injection saves fuel at the same power, a lean burn more of it for some power, a boost costs fuel
    /// for more power, and a generator adds the engine's own electricity again. An engine takes only one of most kinds.
    /// </summary>
    [Fact]
    public void AnEnginesUpgradesDoWhatTheySay()
    {
        foreach (var engine in Fleet.Parts.Where(c => c.Kind == Components.Engine))
        {
            ComponentDefinition Upgrade(string kind) => Fleet.Parts.Single(c => c.Kind == Components.EngineUpgrade && EngineUpgrades.KindOf(c) == kind && engine.Slots[0].Takes(c));
            ComponentDefinition With(params string[] kinds) => engine.Tune!(engine, [.. kinds.Select(Upgrade)]);
            var (injected, lean) = (With(EngineUpgrades.FuelInjection), With(EngineUpgrades.LeanBurn));
            Assert.True(injected.Burn < engine.Burn && injected.Watts == engine.Watts, engine.Id);
            Assert.True(lean.Burn < injected.Burn && lean.Watts < engine.Watts, engine.Id);
            Assert.All(new[] { engine.Slots.Count == 2 ? EngineUpgrades.Turbo : EngineUpgrades.TwinTurbo, EngineUpgrades.Supercharger },
                boost => Assert.True(With(boost) is var b && b.Burn > engine.Burn && b.Watts > engine.Watts, $"{engine.Id} with {boost}"));
            Assert.Equal(3 * engine.Generates, With(EngineUpgrades.Generator, EngineUpgrades.Generator).Generates);
            Assert.NotNull(engine.Refuses!(Upgrade(EngineUpgrades.LeanBurn), [Upgrade(EngineUpgrades.LeanBurn)]));
        }
    }

    /// <summary>
    /// Ids that don't go with their name or their family's and would look like mistakes, but saves have them: the Keg's old name, the single box of
    /// rounds there was before the cans, and the side thrusters' from when they came in one size.
    /// </summary>
    [Fact]
    public void IdsOfOlderSavesStay() => Assert.Equal(["madbeep-nodder", "madbeep-ammo-hmg", "madbeep-thrusters", "madbeep-thrusters-hp"],
        [MadBeepMod.NodderId, Ammunition.CrateId, Components.LargeThrusters.Id, Components.LargeHighPerformanceThrusters.Id]);
}
