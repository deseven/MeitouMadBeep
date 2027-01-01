using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What the steam vehicles carry for their boilers: water tanks and carbon bunkers (the framework's <see cref="ComponentDefinition.Water"/> and
/// <see cref="ComponentDefinition.Carbon"/>), each in the engines' three tiers and the fuel tanks' three types: the stock one, an enlarged one and a
/// long-range one, every one holding more and weighing more than the one before. A bay is of one tier and takes the smaller ones too. On a vehicle
/// they are not drawn: its own tank and bunker are part of its body, and what is fitted only says how much they hold.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A water tank's litres and weight (kg) by tier, and its value at the light tier. The enlarged one holds a third more than the stock one, the
    /// long-range one half as much again, as the fuel tanks.
    /// </summary>
    static readonly Dictionary<string, (float[] Litres, float[] Kg, int Value)> WaterFigures = new()
    {
        [StockTank] = ([100, 200, 400], [20, 40, 80], 200),
        [EnlargedTank] = ([135, 265, 530], [30, 60, 120], 500),
        [LongRangeTank] = ([150, 300, 600], [40, 80, 160], 900),
    };

    /// <summary>
    /// A bunker's kilograms of carbon and its own weight (kg) by tier, and its value at the light tier: of the same tier and type it lasts about twice as
    /// far as the water, which is easier to come by.
    /// </summary>
    static readonly Dictionary<string, (float[] Kilograms, float[] Kg, int Value)> CarbonFigures = new()
    {
        [StockTank] = ([60, 120, 240], [15, 30, 60], 150),
        [EnlargedTank] = ([80, 160, 320], [22, 45, 90], 400),
        [LongRangeTank] = ([90, 180, 360], [30, 60, 120], 700),
    };

    public static readonly ComponentDefinition
        LightWaterTank = WaterTank(EngineTier.Light, StockTank, "Light water tank"),
        LightEnlargedWaterTank = WaterTank(EngineTier.Light, EnlargedTank, "Enlarged light water tank"),
        LightLongRangeWaterTank = WaterTank(EngineTier.Light, LongRangeTank, "Long-range light water tank"),
        MediumWaterTank = WaterTank(EngineTier.Medium, StockTank, "Medium water tank"),
        MediumEnlargedWaterTank = WaterTank(EngineTier.Medium, EnlargedTank, "Enlarged medium water tank"),
        MediumLongRangeWaterTank = WaterTank(EngineTier.Medium, LongRangeTank, "Long-range medium water tank"),
        HeavyWaterTank = WaterTank(EngineTier.Heavy, StockTank, "Heavy water tank"),
        HeavyEnlargedWaterTank = WaterTank(EngineTier.Heavy, EnlargedTank, "Enlarged heavy water tank"),
        HeavyLongRangeWaterTank = WaterTank(EngineTier.Heavy, LongRangeTank, "Long-range heavy water tank");

    public static readonly ComponentDefinition
        LightBunker = Bunker(EngineTier.Light, StockTank, "Light carbon bunker"),
        LightEnlargedBunker = Bunker(EngineTier.Light, EnlargedTank, "Enlarged light carbon bunker"),
        LightLongRangeBunker = Bunker(EngineTier.Light, LongRangeTank, "Long-range light carbon bunker"),
        MediumBunker = Bunker(EngineTier.Medium, StockTank, "Medium carbon bunker"),
        MediumEnlargedBunker = Bunker(EngineTier.Medium, EnlargedTank, "Enlarged medium carbon bunker"),
        MediumLongRangeBunker = Bunker(EngineTier.Medium, LongRangeTank, "Long-range medium carbon bunker"),
        HeavyBunker = Bunker(EngineTier.Heavy, StockTank, "Heavy carbon bunker"),
        HeavyEnlargedBunker = Bunker(EngineTier.Heavy, EnlargedTank, "Enlarged heavy carbon bunker"),
        HeavyLongRangeBunker = Bunker(EngineTier.Heavy, LongRangeTank, "Long-range heavy carbon bunker");

    static ComponentDefinition[] SteamStores =>
    [
        LightWaterTank, LightEnlargedWaterTank, LightLongRangeWaterTank, MediumWaterTank, MediumEnlargedWaterTank, MediumLongRangeWaterTank,
        HeavyWaterTank, HeavyEnlargedWaterTank, HeavyLongRangeWaterTank,
        LightBunker, LightEnlargedBunker, LightLongRangeBunker, MediumBunker, MediumEnlargedBunker, MediumLongRangeBunker,
        HeavyBunker, HeavyEnlargedBunker, HeavyLongRangeBunker,
    ];

    /// <summary>
    /// A steam vehicle's place for its water tank, or for its carbon bunker, of <paramref name="tier"/> with that tier's stock one in it. Neither is
    /// needed to move the vehicle: the boiler only runs dry.
    /// </summary>
    public static SlotDefinition WaterBay(string id, string name, EngineTier tier) =>
        StoreBay(id, name, WaterKind, tier) with { Stock = StockWaterTank(tier), Draws = false };

    public static SlotDefinition CarbonBay(string id, string name, EngineTier tier) =>
        StoreBay(id, name, CarbonKind, tier) with { Stock = StockBunker(tier), Draws = false };

    /// <summary>
    /// The stock water tank and the stock bunker of <paramref name="tier"/>.
    /// </summary>
    public static ComponentDefinition StockWaterTank(EngineTier tier) => tier switch
    {
        EngineTier.Light => LightWaterTank,
        EngineTier.Medium => MediumWaterTank,
        _ => HeavyWaterTank,
    };

    public static ComponentDefinition StockBunker(EngineTier tier) => tier switch
    {
        EngineTier.Light => LightBunker,
        EngineTier.Medium => MediumBunker,
        _ => HeavyBunker,
    };

    static ComponentDefinition WaterTank(EngineTier tier, string type, string name)
    {
        var (litres, kg, value) = WaterFigures[type];
        return Store(WaterKind, tier, type, name, kg, value) with { Water = litres[(int)tier] };
    }

    static ComponentDefinition Bunker(EngineTier tier, string type, string name)
    {
        var (kilograms, kg, value) = CarbonFigures[type];
        return Store(CarbonKind, tier, type, name, kg, value) with { Carbon = kilograms[(int)tier] };
    }

    static ComponentDefinition Store(string kind, EngineTier tier, string type, string name, float[] kg, int value)
    {
        var (width, height) = TankSize(tier);
        string t = tier.ToString().ToLowerInvariant();
        return new($"madbeep-{kind}-{type}-{t}")
        {
            Name = name, Kind = kind, Width = width, Height = height, Weight = kg[(int)tier], Value = (int)(value * TierPrice(tier)),
            Mesh = $"madbeep_{kind}_{type}_{t}.mesh",
        };
    }
}
