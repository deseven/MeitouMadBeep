using System.Globalization;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What an engine upgrade does, as shares of its engine's own power and weight (added up over everything fitted to it, not compounded):
/// <paramref name="Power"/> and <paramref name="Weight"/>; whether it is a boost (forced induction, which an intercooler makes
/// stronger), whether an engine takes only one, the vehicle's health it leaves (an overbored block cracks sooner), whether it is the
/// intercooler, how many times the engine's own generator's output it adds, the share of the engine's burn it adds beyond what its
/// power does (<see cref="EngineUpgrades.Tuned"/>), and the item's weight (kg) and value at the light tier.
/// </summary>
sealed record UpgradeEffect(float Power, float Weight, bool Boost = false, bool Unique = true, float Health = 1, bool Cooler = false, float Kg = 5,
    int Value = 1000, float Generates = 0, float Burn = 0);

/// <summary>
/// The engines' upgrades: items fitted into an engine's own slots (the framework's <see cref="ComponentDefinition.Slots"/>), each in
/// the three tiers' sizes, a tier's fitting its tier's engines only. They are not shown on the vehicle, only as items of their own.
/// Taking the engine out puts them on the ground beside the vehicle; another engine of the tier dropped in its place keeps them.
/// </summary>
static class EngineUpgrades
{
    public const string Supercharger = "supercharger", Injection = "injection", Generator = "generator", Overbore = "overbore",
        Intercooler = "intercooler", Turbo = "turbo", TwinTurbo = "twinturbo", FuelInjection = "fuelinjection", LeanBurn = "leanburn";

    /// <summary>
    /// How much stronger an intercooler makes every boost on its engine (its gain times this).
    /// </summary>
    const float Cooled = 1.5f;

    /// <summary>
    /// What each upgrade does: real ones give roughly this (a Roots blower driven off the crank costs power and weight, a turbo
    /// less of either, a twin turbo on a big block more).
    /// </summary>
    static readonly Dictionary<string, UpgradeEffect> Effects = new()
    {
        // Driven off the crank, it takes power of its own: a tenth more burn than its gain.
        [Supercharger] = new(0.15f, 0.20f, Boost: true, Kg: 12, Value: 1500, Burn: 0.10f),
        [Injection] = new(0.10f, 0, Kg: 3, Value: 1000),
        [Generator] = new(0, 0.10f, Unique: false, Kg: 10, Value: 600, Generates: 1),
        [Overbore] = new(0.15f, -0.05f, Health: 0.9f, Kg: 4, Value: 1200),
        [Intercooler] = new(0, 0.05f, Cooler: true, Kg: 6, Value: 900),
        [Turbo] = new(0.20f, 0.10f, Boost: true, Kg: 8, Value: 1800),
        [TwinTurbo] = new(0.25f, 0.10f, Boost: true, Kg: 7, Value: 1500),
        [FuelInjection] = new(0, 0, Kg: 3, Value: 1100, Burn: -0.12f),
        // A tenth less power, and a quarter less burn in all.
        [LeanBurn] = new(-0.10f, 0, Kg: 4, Value: 800, Burn: -0.15f),
    };

    /// <summary>
    /// What each does, as its item's description says.
    /// </summary>
    static readonly Dictionary<string, string> UpgradeTexts = new()
    {
        [Supercharger] = "A blower driven off the crank that forces more air in: more power, but it is heavy. An engine takes one.",
        [Injection] = "Reworked injection or carburettors that meter the fuel better: more power for nothing. An engine takes one.",
        [Generator] = "A second dynamo run off the engine: it makes as much electricity again as the engine's own. An engine takes several. What they make takes engine power.",
        [Overbore] = "Cylinders bored out with bigger pistons: more power and a lighter block, but the vehicle has less health. An engine takes one.",
        [Intercooler] = "Cools what a turbo or a supercharger forces in: each of them gives half again as much. An engine takes one.",
        [Turbo] = "A turbine in the exhaust that forces more air in: more power for little weight. An engine takes one.",
        [TwinTurbo] = "A turbine for each bank: more power for little weight. An engine takes one.",
        [FuelInjection] = "Injection set up to waste nothing: the same power on less fuel. An engine takes one.",
        [LeanBurn] = "Jets and timing set for a lean mixture: much less fuel, a little less power. An engine takes one.",
    };

    /// <summary>
    /// How the tiers scale an upgrade's item weight and value.
    /// </summary>
    static float Scale(EngineTier tier) => tier switch { EngineTier.Light => 1, EngineTier.Medium => 3, _ => 8 };

    static float Price(EngineTier tier) => tier switch { EngineTier.Light => 1, EngineTier.Medium => 2.5f, _ => 6 };

    public static readonly ComponentDefinition
        LightSupercharger = Upgrade(EngineTier.Light, Supercharger, "Light supercharger"),
        LightInjection = Upgrade(EngineTier.Light, Injection, "Light performance injection"),
        LightGenerator = Upgrade(EngineTier.Light, Generator, "Light auxiliary generator"),
        LightOverbore = Upgrade(EngineTier.Light, Overbore, "Light overbore kit"),
        LightIntercooler = Upgrade(EngineTier.Light, Intercooler, "Light intercooler"),
        LightTurbo = Upgrade(EngineTier.Light, Turbo, "Light turbo"),
        MediumSupercharger = Upgrade(EngineTier.Medium, Supercharger, "Medium supercharger"),
        MediumInjection = Upgrade(EngineTier.Medium, Injection, "Medium performance injection"),
        MediumGenerator = Upgrade(EngineTier.Medium, Generator, "Medium auxiliary generator"),
        MediumOverbore = Upgrade(EngineTier.Medium, Overbore, "Medium overbore kit"),
        MediumIntercooler = Upgrade(EngineTier.Medium, Intercooler, "Medium intercooler"),
        MediumTwinTurbo = Upgrade(EngineTier.Medium, TwinTurbo, "Medium twin turbo"),
        HeavySupercharger = Upgrade(EngineTier.Heavy, Supercharger, "Heavy supercharger"),
        HeavyInjection = Upgrade(EngineTier.Heavy, Injection, "Heavy performance injection"),
        HeavyGenerator = Upgrade(EngineTier.Heavy, Generator, "Heavy auxiliary generator"),
        HeavyOverbore = Upgrade(EngineTier.Heavy, Overbore, "Heavy overbore kit"),
        HeavyIntercooler = Upgrade(EngineTier.Heavy, Intercooler, "Heavy intercooler"),
        HeavyTwinTurbo = Upgrade(EngineTier.Heavy, TwinTurbo, "Heavy twin turbo"),
        LightFuelInjection = Upgrade(EngineTier.Light, FuelInjection, "Light fuel injection"),
        MediumFuelInjection = Upgrade(EngineTier.Medium, FuelInjection, "Medium fuel injection"),
        HeavyFuelInjection = Upgrade(EngineTier.Heavy, FuelInjection, "Heavy fuel injection"),
        LightLeanBurn = Upgrade(EngineTier.Light, LeanBurn, "Light lean-burn kit"),
        MediumLeanBurn = Upgrade(EngineTier.Medium, LeanBurn, "Medium lean-burn kit"),
        HeavyLeanBurn = Upgrade(EngineTier.Heavy, LeanBurn, "Heavy lean-burn kit");

    public static ComponentDefinition[] All =>
    [
        LightSupercharger, LightInjection, LightGenerator, LightOverbore, LightIntercooler, LightTurbo,
        MediumSupercharger, MediumInjection, MediumGenerator, MediumOverbore, MediumIntercooler, MediumTwinTurbo,
        HeavySupercharger, HeavyInjection, HeavyGenerator, HeavyOverbore, HeavyIntercooler, HeavyTwinTurbo,
        LightFuelInjection, MediumFuelInjection, HeavyFuelInjection, LightLeanBurn, MediumLeanBurn, HeavyLeanBurn,
    ];

    /// <summary>
    /// The upgrade <paramref name="kind"/> of <paramref name="tier"/>: its id is <c>madbeep-upgrade-&lt;kind&gt;-&lt;tier&gt;</c>.
    /// </summary>
    static ComponentDefinition Upgrade(EngineTier tier, string kind, string name)
    {
        var e = Effects[kind];
        int side = tier switch { EngineTier.Light => 2, EngineTier.Medium => 4, _ => 6 };
        return new($"madbeep-upgrade-{kind}-{tier.ToString().ToLowerInvariant()}")
        {
            Name = name, Description = UpgradeTexts[kind], Kind = Components.EngineUpgrade, Width = side, Height = side,
            Weight = e.Kg * Scale(tier), Value = (int)(e.Value * Price(tier)), Mesh = $"madbeep_upgrade_{kind}_{tier.ToString().ToLowerInvariant()}.mesh",
            Apply = e.Health == 1 ? null : d => d with { Health = d.Health * e.Health },
            Details = [.. Details(e)],
        };
    }

    static IEnumerable<ComponentDetail> Details(UpgradeEffect e)
    {
        if (e.Power != 0) yield return new("Engine power", Change(e.Power));
        if (e.Weight != 0) yield return new("Engine weight", Change(e.Weight));
        if (e.Generates != 0) yield return new("Generator output", Change(e.Generates));
        if (Burned(e) != 0) yield return new("Fuel consumption", Change(Burned(e)));
        if (e.Cooler) yield return new("Boosts", Change(Cooled - 1));
        if (e.Health != 1) yield return new("Vehicle health", Change(e.Health - 1));
    }

    static string Change(float share) =>
        (share > 0 ? "+" : "") + MathF.Round(share * 100).ToString("0", CultureInfo.InvariantCulture) + "%";

    /// <summary>
    /// What <paramref name="component"/> is as an upgrade (null: none).
    /// </summary>
    static UpgradeEffect? Of(ComponentDefinition component) =>
        component.Kind == Components.EngineUpgrade && component.Id.Split('-') is [_, _, var kind, _] ? Effects.GetValueOrDefault(kind) : null;

    static string? KindOf(ComponentDefinition component) => component.Id.Split('-') is [_, "upgrade", var kind, _] ? kind : null;

    /// <summary>
    /// The share of its engine's burn <paramref name="e"/> adds (without an intercooler): as much as the power it adds, and what it
    /// burns beyond that (<see cref="UpgradeEffect.Burn"/>).
    /// </summary>
    static float Burned(UpgradeEffect e) => e.Power + e.Burn;

    /// <summary>
    /// An engine as its upgrades make it (the engines' <see cref="ComponentDefinition.Tune"/>): their power and weight added up as
    /// shares of its own, the boosts' half again with an intercooler, each generator's output added to its own generator's, and with any boost its sound whines and is louder.
    /// Its burn follows its power: each upgrade adds the share of the engine's burn that it adds of its power (a boost's half again
    /// with an intercooler, as its power) and its own share beyond that (the supercharger's tenth, the fuel injection's and the
    /// lean-burn kit's savings), added up as the rest.
    /// </summary>
    public static ComponentDefinition Tuned(ComponentDefinition engine, IReadOnlyList<ComponentDefinition> fitted)
    {
        UpgradeEffect[] effects = [.. fitted.Select(Of).OfType<UpgradeEffect>()];
        if (effects.Length == 0) return engine;

        float cooled = effects.Any(e => e.Cooler) ? Cooled : 1;
        float power = 1 + effects.Sum(e => e.Boost ? e.Power * cooled : e.Power), weight = 1 + effects.Sum(e => e.Weight);
        float burn = MathF.Max(0, power + effects.Sum(e => e.Burn));
        int boosts = effects.Count(e => e.Boost);
        return engine with
        {
            Watts = engine.Watts * power,
            Weight = engine.Weight * weight,
            Burn = engine.Burn * burn,
            Generates = engine.Generates * (1 + effects.Sum(e => e.Generates)),
            Sound = engine.Sound is { } sound && boosts > 0 ? sound with { Turbo = true, VolumeDb = sound.VolumeDb + boosts } : engine.Sound,
        };
    }

    /// <summary>
    /// Why an engine does not take <paramref name="upgrade"/> beside <paramref name="others"/> (the engines'
    /// <see cref="ComponentDefinition.Refuses"/>): a second of a kind it takes only one of.
    /// </summary>
    public static string? Refuses(ComponentDefinition upgrade, IReadOnlyList<ComponentDefinition> others) =>
        Of(upgrade) is { Unique: true } && others.Any(o => KindOf(o) == KindOf(upgrade)) ? OnlyOne : null;

    /// <summary>
    /// Why an engine refuses a second upgrade of a kind.
    /// </summary>
    const string OnlyOne = "The engine already has one of these.";
}
