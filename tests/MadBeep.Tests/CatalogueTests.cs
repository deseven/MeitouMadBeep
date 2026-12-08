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
            Assert.True(s_vehicles.Any(v => v.Slots.Any(s => s.Fits(c))), $"no slot takes {c.Id}");
        }
    }

    /// <summary>
    /// The picker's groups, named after the slots they serve; the slots whose name differs from their group's.
    /// </summary>
    static readonly string[] s_groups =
        ["Light engines", "Medium engines", "Heavy engines", "Wheels", "Suspension", "Drive", "Propellers", "Rotors", "Armor", "Sides", "Bays", "Other parts"];

    static readonly Dictionary<string, string[]> s_slotGroups = new()
    {
        ["Engine"] = ["Light engines", "Medium engines", "Heavy engines"], ["Second engine"] = ["Light engines", "Medium engines", "Heavy engines"],
        ["Left side"] = ["Sides"], ["Right side"] = ["Sides"], ["Aft bay"] = ["Bays"], ["Fore bay"] = ["Bays"], ["Cargo bay"] = ["Bays"],
        ["Roof"] = ["Other parts"], ["Gas cells"] = ["Other parts"], ["Tail"] = ["Other parts"],
    };

    /// <summary>
    /// A part only one vehicle takes carries its name, a shared one none; every part is in one of the picker's groups, and a slot's
    /// name leads to its group.
    /// </summary>
    [Fact]
    public void PartsAreNamedAndGroupedAfterTheirVehiclesAndSlots()
    {
        foreach (var c in s_components)
        {
            string[] takers = [.. s_vehicles.Where(v => v.Slots.Any(s => s.Fits(c))).Select(v => v.Name)];
            string[] named = [.. s_vehicles.Select(v => v.Name).Where(n => c.Name.Split(' ').Contains(n))];
            Assert.True(takers.Length == 1 ? named.SequenceEqual(takers) : named.Length == 0, $"{c.Name} names [{string.Join(", ", named)}], taken by [{string.Join(", ", takers)}]");
            Assert.Contains(Components.Group(c), s_groups);
        }

        foreach (var slot in s_vehicles.SelectMany(v => v.Slots))
        {
            string[] groups = s_slotGroups.TryGetValue(slot.Name, out var g) ? g : [slot.Name, slot.Name + "s"];
            Assert.True(s_components.Where(slot.Fits).All(c => groups.Contains(Components.Group(c))), $"the slot {slot.Name} has parts outside [{string.Join(", ", groups)}]");
            Assert.True(groups.Any(s_groups.Contains), $"no group for the slot {slot.Name}");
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
            Assert.True(s_components.Any(slot.Fits), $"nothing fits {id}'s slot {slot.Id}");
            foreach (var component in s_components.Where(slot.Fits).Append(null))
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
    /// Track units take more power than the Rat's stock single makes: it does not move on them, as the Puma on its V6 does.
    /// </summary>
    [Fact]
    public void TrackUnitsNeedAnEngineThatTurnsThem()
    {
        VehicleDefinition Tracked(string id) => s_vehicles.Single(v => v.Id == id).Stocked.With("tyres", Components.TrackUnits);

        Assert.True(Tracked(MadBeepMod.RatId).Powerless);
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
