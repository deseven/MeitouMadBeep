using VehicleFramework.Vehicles;

namespace MadBeep.Tests;

/// <summary>
/// The vehicles that burn no fuel, on steam or on batteries: what their bays take and come with, and that a motor drives what it should whatever is
/// fitted beside it.
/// </summary>
public class DriveTests
{
    static readonly VehicleDefinition[] s_vehicles = [.. MadBeepMod.Catalogue.Value.Vehicles.Where(v => v.Power is { Steam: not null } or { Electric: not null })];
    static readonly ComponentDefinition[] s_components = MadBeepMod.Catalogue.Value.Components;

    static readonly string[] s_kinds = [Components.MotorKind, Components.BatteryKind, Components.WaterKind, Components.CarbonKind];

    /// <summary>
    /// The bays each has for what it runs on, with the tier of each and whether a new vehicle comes with one of its parts.
    /// </summary>
    static readonly Dictionary<string, (string Slot, EngineTier Tier, bool Stocked)[]> s_bays = new()
    {
        [MadBeepMod.KnotId] = [("water", EngineTier.Light, true), ("carbon", EngineTier.Light, true)],
        [MadBeepMod.NodderId] = [("water", EngineTier.Medium, true), ("carbon", EngineTier.Medium, true)],
        [MadBeepMod.LorisId] = [("water", EngineTier.Heavy, true), ("carbon", EngineTier.Heavy, true)],
        [MadBeepMod.FurnaceId] =
        [
            ("water", EngineTier.Heavy, true), ("water2", EngineTier.Medium, true), ("carbon", EngineTier.Heavy, true), ("carbon2", EngineTier.Medium, true),
        ],
        [MadBeepMod.WellId] = [("water", EngineTier.Light, true), ("carbon", EngineTier.Light, true)],
        [MadBeepMod.BladeId] =
        [
            ("motor-rear", EngineTier.Light, true), ("motor-front", EngineTier.Light, false), ("battery", EngineTier.Medium, true), ("battery2", EngineTier.Light, false),
        ],
        [MadBeepMod.DeadheadId] =
        [
            ("motor-rear", EngineTier.Light, true), ("motor-front", EngineTier.Light, false), ("battery", EngineTier.Medium, true), ("battery2", EngineTier.Light, false),
        ],
        [MadBeepMod.OxId] =
        [
            ("motor-rear", EngineTier.Medium, true), ("motor-front", EngineTier.Medium, false), ("battery", EngineTier.Heavy, true), ("battery2", EngineTier.Medium, false),
            ("battery3", EngineTier.Light, false),
        ],
        [MadBeepMod.FireflyId] =
        [
            ("motor-left", EngineTier.Heavy, true), ("motor-right", EngineTier.Heavy, true), ("battery", EngineTier.Heavy, true), ("battery2", EngineTier.Medium, true),
            ("battery3", EngineTier.Medium, true),
        ],
    };

    /// <summary>
    /// A bay takes its kind's parts of its tier and the smaller ones, a motor's its own tier's only, and comes with the plain one of its tier or empty.
    /// Nothing takes an engine, a gearbox or a tank (one saved with those comes back stock), and an AWD kit only what a shaft drives.
    /// </summary>
    [Fact]
    public void EachHasTheBaysItRunsOnAndNoneForAnEnginesParts()
    {
        Assert.Equal(s_bays.Keys.Order(), s_vehicles.Select(v => v.Id).Order());
        foreach (var v in s_vehicles)
        {
            SlotDefinition[] bays = [.. v.Slots.Where(s => s_kinds.Contains(s.Kind))];
            Assert.Equal(s_bays[v.Id].Select(b => b.Slot), bays.Select(b => b.Id));
            foreach (var (bay, (_, tier, stocked)) in bays.Zip(s_bays[v.Id]))
            {
                bool smaller = bay.Kind != Components.MotorKind;
                foreach (var c in s_components)
                    Assert.True(bay.Takes(c) == (c.Kind == bay.Kind && (Components.TankTier(c) == tier || smaller && Components.TankTier(c) < tier)), $"{v.Id}'s {bay.Id} and {c.Id}");
                Assert.Equal(stocked, bay.Stock is not null);
                if (bay.Stock is { } stock) Assert.Equal(tier, Components.TankTier(stock));
            }

            Assert.DoesNotContain(v.Slots, s => s.Kind is Components.Engine or Components.GearboxKind or Components.TankKind);
            Assert.Equal(v.Power.Steam is not null && v.Wheels.Any(w => w.Driven), v.Slots.Any(s => s.Kind == Components.Drive));
            Assert.False(v.Stocked.Fuelled, v.Id);
        }
    }

    /// <summary>
    /// Everything <paramref name="slot"/> takes, and nothing at all.
    /// </summary>
    static ComponentDefinition?[] Choices(VehicleDefinition vehicle, string slot) =>
        [.. s_components.Where(vehicle.Slots.Single(s => s.Id == slot).Takes), null];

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
        string[] bays = [.. s_bays[id].Select(b => b.Slot)], motors = [.. bays.Where(b => b.StartsWith("motor", StringComparison.Ordinal))], batteries = [.. bays.Except(motors)];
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
    /// Of each tier the types hold more, or give more, the more they weigh, and a bigger tier more than a smaller one of the same type; a fast-charging
    /// battery holds what a plain one does and takes more at once.
    /// </summary>
    [Fact]
    public void WhatHoldsOrGivesMoreWeighsMore()
    {
        (string Kind, string[] Types, Func<ComponentDefinition, float> Gives)[] ladders =
        [
            (Components.MotorKind, ["mk1", "mk2", "mk3"], c => c.Watts), (Components.BatteryKind, ["standard", "dense"], c => c.Battery),
            (Components.BatteryKind, ["standard", "fast"], c => c.ChargeRate), (Components.WaterKind, ["stock", "enlarged", "longrange"], c => c.Water),
            (Components.CarbonKind, ["stock", "enlarged", "longrange"], c => c.Carbon),
        ];
        string[] tiers = ["light", "medium", "heavy"];
        foreach (var (kind, types, gives) in ladders)
        {
            ComponentDefinition Part(int type, int tier) => s_components.Single(c => c.Id == $"madbeep-{kind}-{types[type]}-{tiers[tier]}");
            bool More(ComponentDefinition a, ComponentDefinition b) => gives(a) > gives(b) && a.Weight > b.Weight && a.Value > b.Value;
            for (int tier = 0; tier < 3; tier++)
                for (int type = 0; type < types.Length; type++)
                {
                    Assert.True(type == 0 || More(Part(type, tier), Part(type - 1, tier)), Part(type, tier).Id);
                    Assert.True(tier == 0 || More(Part(type, tier), Part(type, tier - 1)), Part(type, tier).Id);
                }
        }

        Assert.All(s_components.Where(c => c.Id.Contains("battery-fast")), c => Assert.Equal(s_components.Single(p => p.Id == c.Id.Replace("fast", "standard")).Battery, c.Battery));
    }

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
