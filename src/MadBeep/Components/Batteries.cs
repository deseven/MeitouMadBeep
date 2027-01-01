using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The batteries of the electric vehicles (the framework's <see cref="ComponentDefinition.Battery"/>), in the engines' three tiers and three types each:
/// the standard one, a dense one that holds half as much again, and one that charges three times as fast. A bay is of one tier and takes the smaller
/// ones too; how many a vehicle has, of which tier and how many come stocked is its chassis'. They are drained together and can't be filled by hand:
/// they charge where the vehicle stands in reach of power. All are made of the same cases (<c>madbeep_battery_case_&lt;type&gt;.mesh</c>): one is a
/// light battery, three a medium, six a heavy one.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A battery's charge (kWh), the most it charges with (units of electricity, 1 for an hour of 3600 s being 1 kWh) and its weight (kg) by tier, and
    /// its value at the light tier. The standard ones give 200 Wh a kilogram and charge in 8 of the game's hours (109 s each), where there is the power
    /// for it.
    /// </summary>
    static readonly Dictionary<string, (float[] Kwh, float[] Rate, float[] Kg, int Value)> BatteryFigures = new()
    {
        [StandardBattery] = ([15, 45, 90], [62, 186, 371], [75, 225, 450], 1500),
        [DenseBattery] = ([22.5f, 67.5f, 135], [62, 186, 371], [95, 280, 560], 3000),
        [FastBattery] = ([15, 45, 90], [186, 557, 1113], [90, 270, 540], 2600),
    };

    public static readonly ComponentDefinition
        LightBattery = Battery(EngineTier.Light, StandardBattery, "Light battery"),
        LightDenseBattery = Battery(EngineTier.Light, DenseBattery, "Dense light battery"),
        LightFastBattery = Battery(EngineTier.Light, FastBattery, "Fast-charging light battery"),
        MediumBattery = Battery(EngineTier.Medium, StandardBattery, "Medium battery"),
        MediumDenseBattery = Battery(EngineTier.Medium, DenseBattery, "Dense medium battery"),
        MediumFastBattery = Battery(EngineTier.Medium, FastBattery, "Fast-charging medium battery"),
        HeavyBattery = Battery(EngineTier.Heavy, StandardBattery, "Heavy battery"),
        HeavyDenseBattery = Battery(EngineTier.Heavy, DenseBattery, "Dense heavy battery"),
        HeavyFastBattery = Battery(EngineTier.Heavy, FastBattery, "Fast-charging heavy battery");

    const string StandardBattery = "standard", DenseBattery = "dense", FastBattery = "fast";

    static ComponentDefinition[] Batteries =>
    [
        LightBattery, LightDenseBattery, LightFastBattery, MediumBattery, MediumDenseBattery, MediumFastBattery,
        HeavyBattery, HeavyDenseBattery, HeavyFastBattery,
    ];

    /// <summary>
    /// A vehicle's battery bay of <paramref name="tier"/>, taking the smaller ones too.
    /// </summary>
    public static SlotDefinition BatteryBay(string id, string name, EngineTier tier) => StoreBay(id, name, BatteryKind, tier);

    /// <summary>
    /// The dense battery as big as <paramref name="bay"/> is.
    /// </summary>
    public static ComponentDefinition DenseBatteryFor(SlotDefinition bay) =>
        new[] { LightDenseBattery, MediumDenseBattery, HeavyDenseBattery }.First(b => (b.Width, b.Height) == (bay.Width, bay.Height));

    static ComponentDefinition Battery(EngineTier tier, string type, string name)
    {
        var (kwh, rate, kg, value) = BatteryFigures[type];
        var (width, height) = TankSize(tier);
        string t = tier.ToString().ToLowerInvariant();
        return new($"madbeep-battery-{type}-{t}")
        {
            Name = name, Kind = BatteryKind, Width = width, Height = height, Weight = kg[(int)tier], Value = (int)(value * TierPrice(tier)),
            Mesh = $"madbeep_battery_{type}_{t}.mesh", Battery = kwh[(int)tier], ChargeRate = rate[(int)tier],
        };
    }
}
