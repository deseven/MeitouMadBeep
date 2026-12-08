using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The catalogue as the framework will take it: every vehicle can be built with whatever its slots take, the stock vehicles keep
/// the top speeds their chassis' constants were fitted for, and the Firefly lifts what it is meant to.
/// </summary>
public class CatalogueTests
{
    static readonly VehicleDefinition[] s_vehicles = MadBeepMod.Catalogue.Value.Vehicles;
    static readonly ComponentDefinition[] s_components = MadBeepMod.Catalogue.Value.Components;

    /// <summary>
    /// World units per second in a km/h.
    /// </summary>
    const float KmH = 1 / 0.36f;

    /// <summary>
    /// The stock top speeds the chassis are tuned to, as the game shows them (whole km/h, the rest cut off); the Cart, the Rickshaw
    /// and the Kayak go by muscle.
    /// </summary>
    static readonly Dictionary<string, int> s_stockSpeeds = new()
    {
        [MadBeepMod.RatId] = 71, [MadBeepMod.FoxhoundId] = 90, [MadBeepMod.GeepId] = 85, [MadBeepMod.PumaId] = 70, [MadBeepMod.MuleId] = 65,
        [MadBeepMod.HogId] = 40, [MadBeepMod.DromedaryId] = 25, [MadBeepMod.GobyId] = 30, [MadBeepMod.CodId] = 16, [MadBeepMod.PelicanId] = 14,
        [MadBeepMod.DogfishId] = 23, [MadBeepMod.DugongId] = 10, [MadBeepMod.FlyId] = 80, [MadBeepMod.FireflyId] = 140, [MadBeepMod.CicadaId] = 30,
    };

    /// <summary>
    /// A rider with armour, weapons and a pack (kg).
    /// </summary>
    const float Rider = 140;

    public static TheoryData<string> Vehicles => [.. s_vehicles.Select(v => v.Id)];

    [Fact]
    public void EveryComponentIsSoundHasAnIdOfItsOwnAndASlotThatTakesIt()
    {
        Assert.Equal(s_components.Length, s_components.Select(c => c.Id).Distinct().Count());
        foreach (var c in s_components)
        {
            Assert.Null(c.Problem());
            Assert.True(s_vehicles.Any(v => v.Slots.Any(s => s.Takes(c))), $"no slot takes {c.Id}");
        }
    }

    /// <summary>
    /// The picker's shared groups, each named after the slots its parts go into (the engines' after the bays' sizes); every other
    /// part is in its vehicle's own group.
    /// </summary>
    static readonly Dictionary<string, string[]> s_sharedGroups = new()
    {
        ["Light engines"] = ["Engine", "Second engine"], ["Medium engines"] = ["Engine", "Second engine"],
        ["Heavy engines"] = ["Engine", "Second engine"], ["Wheels"] = ["Wheels"], ["Suspension"] = ["Suspension"],
        ["Optional upgrades"] = ["Drive"], ["Propellers"] = ["Propeller"], ["Armor"] = ["Armor"],
    };

    /// <summary>
    /// A vehicle's own part carries its name, is in its group and is taken by it alone; a shared part names no vehicle and is in a
    /// shared group, which its slots are named after.
    /// </summary>
    [Fact]
    public void PartsAreNamedAndGroupedAfterTheirVehiclesOrTheirSlots()
    {
        string[] names = [.. s_vehicles.Select(v => v.Name)];
        foreach (var c in s_components)
        {
            string[] takers = [.. s_vehicles.Where(v => v.Slots.Any(s => s.Takes(c))).Select(v => v.Name)];
            string[] named = [.. names.Where(n => c.Name.Split(' ').Contains(n))];
            string group = Components.Group(c);
            if (Components.Owner(c) is { } owner)
            {
                Assert.Equal([owner], takers);
                Assert.Equal([owner], named);
                Assert.Equal(owner + " components", group);
            }
            else
            {
                Assert.True(named.Length == 0, $"the shared {c.Name} names a vehicle");
                Assert.True(s_sharedGroups.ContainsKey(group), $"{c.Name} is in {group}");
                foreach (var slot in s_vehicles.SelectMany(v => v.Slots).Where(s => s.Takes(c)))
                    Assert.True(s_sharedGroups[group].Contains(slot.Name), $"{c.Name} ({group}) goes into the slot {slot.Name}");
            }
        }
    }

    /// <summary>
    /// The light vehicles take scrap plates only, heavy plating goes on the Hog and the Firefly alone, and whatever takes a heavier
    /// tier takes the lighter ones; the stock vehicles go without.
    /// </summary>
    [Fact]
    public void ArmourComesInTiersByTheVehiclesWeight()
    {
        string[] light = [MadBeepMod.RatId, MadBeepMod.GeepId, MadBeepMod.FlyId, MadBeepMod.FoxhoundId, MadBeepMod.GobyId];
        string[] heavy = [MadBeepMod.HogId, MadBeepMod.FireflyId];
        ComponentDefinition[] tiers = [Components.ScrapPlates, Components.ArmourPlates, Components.HeavyPlating];
        foreach (var v in s_vehicles)
        {
            var slot = v.Slots.SingleOrDefault(s => s.Kind == Components.Armour);
            if (slot is null) continue;

            int top = heavy.Contains(v.Id) ? 3 : light.Contains(v.Id) ? 1 : 2;
            for (int i = 0; i < tiers.Length; i++) Assert.True(slot.Takes(tiers[i]) == i < top, $"{v.Id} and {tiers[i].Id}");
            Assert.Null(slot.Stock);
        }

        Assert.All((string[])[.. light, .. heavy], id => Assert.Contains(s_vehicles.Single(v => v.Id == id).Slots, s => s.Kind == Components.Armour));
    }

    /// <summary>
    /// The lifted suspension is not for the Rat, the Geep and the Mule; an AWD kit only goes where not every wheel is driven already.
    /// </summary>
    [Fact]
    public void SuspensionsAndTheAwdKitGoWhereTheyMeanSomething()
    {
        string[] unlifted = [MadBeepMod.RatId, MadBeepMod.GeepId, MadBeepMod.MuleId];
        foreach (var v in s_vehicles)
        {
            if (v.Slots.SingleOrDefault(s => s.Takes(Components.StockSprings)) is { } springs)
            {
                Assert.True(springs.Takes(Components.OffRoadSprings), v.Id);
                Assert.True(springs.Takes(Components.LongSprings) != unlifted.Contains(v.Id), v.Id);
            }

            bool awd = v.Slots.Any(s => s.Takes(Components.TransferCase));
            Assert.True(!awd || v.Stocked.Wheels.Any(w => !w.Driven), $"{v.Id} takes an AWD kit with every wheel driven");
        }
    }

    [Theory]
    [MemberData(nameof(Vehicles))]
    public void AVehicleIsSoundStockEmptyAndWithEveryComponentItsSlotsTake(string id)
    {
        var vehicle = s_vehicles.Single(v => v.Id == id);
        Assert.Null(vehicle.Problem());

        var stock = vehicle.Slots.Where(s => s.Stock is not null).ToDictionary(s => s.Id, s => s.Stock!);
        Assert.Null(vehicle.WithInstalled(new Dictionary<string, ComponentDefinition>()).Problem());
        foreach (var slot in vehicle.Slots)
        {
            Assert.True(s_components.Any(slot.Takes), $"nothing fits {id}'s slot {slot.Id}");
            foreach (var component in s_components.Where(slot.Takes).Append(null))
            {
                var installed = new Dictionary<string, ComponentDefinition>(stock);
                installed.Remove(slot.Id);
                if (component is not null) installed[slot.Id] = component;

                var made = vehicle.WithInstalled(installed);
                string what = $"{id} with {component?.Id ?? "nothing"} in {slot.Id}";
                Assert.True(made.Problem() is null, $"{what}: {made.Problem()}");
                Assert.True(float.IsFinite(made.TopSpeed) && made.TopSpeed >= 0, $"{what}: a top speed of {made.TopSpeed}");
            }
        }
    }

    /// <summary>
    /// Track units take more power than the Geep's stock four makes: it does not move on them, as the Puma on its V6 does.
    /// </summary>
    [Fact]
    public void TrackUnitsNeedAnEngineThatTurnsThem()
    {
        VehicleDefinition Tracked(string id) => s_vehicles.Single(v => v.Id == id).Stocked.With("tyres", Components.TrackUnits);

        Assert.True(Tracked(MadBeepMod.GeepId).Powerless);
        Assert.False(Tracked(MadBeepMod.PumaId).Powerless);
    }

    /// <summary>
    /// A sidecar's box is the rig's whether it stands on its wheels or lies without them.
    /// </summary>
    [Fact]
    public void TheFoxhoundsSidecarKeepsItsBoxWithoutTyresOrForks()
    {
        var rig = s_vehicles.Single(v => v.Id == MadBeepMod.FoxhoundId).Stocked.With("sidecar", Components.PassengerSidecar);
        foreach (string slot in (string[])["tyres", "suspension"])
        {
            var lying = rig.With(slot, null);
            Assert.Null(lying.Problem());
            Assert.Empty(lying.Wheels);
            Assert.Equal(rig.Boxes, lying.Boxes);
            Assert.Equal(rig.MassSize, lying.MassSize);
        }
    }

    [Fact]
    public void EveryStockVehicleShowsTheTopSpeedItIsTunedFor()
    {
        foreach (var (id, target) in s_stockSpeeds)
        {
            float speed = s_vehicles.Single(v => v.Id == id).Stocked.TopSpeed / KmH;
            Assert.True((int)speed == target, $"{id}: {speed:0.000} km/h stock, tuned to show {target}");
        }

        Assert.Equal(s_vehicles.Count(v => v.Power.Source == PowerSource.Engine), s_stockSpeeds.Count);
    }

    /// <summary>
    /// The stock Firefly is a transport: it lifts its five seats filled. Its full kit (both door guns, the cargo and armour
    /// plates) is more than the stock engine moves, and flies on a blown one.
    /// </summary>
    [Fact]
    public void TheStockFireflyLiftsItsCrewAndItsFullKitNeedsABlownEngine()
    {
        var stock = s_vehicles.Single(v => v.Id == MadBeepMod.FireflyId).Stocked;
        Assert.Equal(5, stock.Seats.Count);
        Assert.True(stock.Flight!.TakesOff(stock.Power.Watts, stock.Mass + stock.Seats.Count * Rider));

        var kitted = stock.With("left", Components.DoorGun).With("right", Components.DoorGun).With("bay", Components.LashedCargo).With("armour", Components.ArmourPlates);
        Assert.True(kitted.Powerless);
        foreach (var engine in (ComponentDefinition[])[Components.BlownV12, Components.TwinBlownV12])
        {
            var blown = kitted.With("engine", engine);
            Assert.False(blown.Powerless, engine.Id);
            Assert.True(blown.Flight!.TakesOff(blown.Power.Watts, blown.Mass + Rider), engine.Id);
        }
    }
}
