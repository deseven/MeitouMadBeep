using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The fuel tanks of the vehicles with an engine (the framework's <see cref="ComponentDefinition.Fuel"/>): three sizes (light, medium,
/// heavy, by the engine tiers' names) of three types each, the stock tank, an enlarged one and a long-range one, each holding more and
/// weighing more than the one before. A tank bay is of one size and takes the smaller sizes too; how many a vehicle has, of which
/// size and how many come stocked is its chassis'. The sizes hold what one tank of the period's real vehicles did: the light one a
/// motorcycle's (13 to 24 l), the medium one a truck's (68 to 114), the heavy one a tank's or a landing craft's (450 to 760: a T-34, an
/// LCVP). At full power (<see cref="Burned"/>) the stock ones take a ground vehicle 130 to 410 km, the MWP1 100, a boat 55 to 270, the
/// airship 150 and a helicopter 50 to 85. A tank isn't drawn on the vehicle: its mesh is the loose item's, and the blast that destroys the vehicle throws it.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A tank's litres and weight (kg) by size (light, medium, heavy), and its value at the light size: the enlarged one holds about a
    /// third more than the stock one, the long-range one half again.
    /// </summary>
    static readonly Dictionary<string, (float[] Litres, float[] Kg, int Value)> TankFigures = new()
    {
        [StockTank] = ([20, 80, 500], [5, 20, 110], 300),
        [EnlargedTank] = ([27, 105, 650], [8, 31, 170], 700),
        [LongRangeTank] = ([30, 120, 750], [11, 40, 230], 1200),
    };

    public static readonly ComponentDefinition
        LightTank = Tank(EngineTier.Light, StockTank, "Light fuel tank"),
        LightEnlargedTank = Tank(EngineTier.Light, EnlargedTank, "Enlarged light fuel tank"),
        LightLongRangeTank = Tank(EngineTier.Light, LongRangeTank, "Long-range light fuel tank"),
        MediumTank = Tank(EngineTier.Medium, StockTank, "Medium fuel tank"),
        MediumEnlargedTank = Tank(EngineTier.Medium, EnlargedTank, "Enlarged medium fuel tank"),
        MediumLongRangeTank = Tank(EngineTier.Medium, LongRangeTank, "Long-range medium fuel tank"),
        HeavyTank = Tank(EngineTier.Heavy, StockTank, "Heavy fuel tank"),
        HeavyEnlargedTank = Tank(EngineTier.Heavy, EnlargedTank, "Enlarged heavy fuel tank"),
        HeavyLongRangeTank = Tank(EngineTier.Heavy, LongRangeTank, "Long-range heavy fuel tank");

    const string StockTank = "stock", EnlargedTank = "enlarged", LongRangeTank = "longrange";

    static ComponentDefinition[] Tanks =>
    [
        LightTank, LightEnlargedTank, LightLongRangeTank, MediumTank, MediumEnlargedTank, MediumLongRangeTank,
        HeavyTank, HeavyEnlargedTank, HeavyLongRangeTank,
    ];

    /// <summary>
    /// A tank's footprint by size (also its bay's), and that of a motor, a battery, a water tank and a bunker of the same tier.
    /// </summary>
    public static (int Width, int Height) TankSize(EngineTier size) => size switch
    {
        EngineTier.Light => (4, 3),
        EngineTier.Medium => (6, 4),
        _ => (8, 6),
    };

    public static EngineTier TankTier(ComponentDefinition tank) =>
        Enum.GetValues<EngineTier>().First(t => TankSize(t) == (tank.Width, tank.Height));

    /// <summary>
    /// A vehicle's tank bays: <paramref name="count"/> of <paramref name="size"/>, taking the smaller sizes too, the first required, the
    /// first <paramref name="stocked"/> (all by default) with their size's stock tank, the rest empty. A tank isn't drawn on the vehicle.
    /// The caller gives each its name, mount and places.
    /// </summary>
    public static SlotDefinition[] TankBays(EngineTier size, int count, int? stocked = null) =>
    [
        .. Enumerable.Range(0, count).Select(i => StoreBay(i == 0 ? "tank" : $"tank{i + 1}", "", TankKind, size) with
        {
            Required = i == 0, Stock = i < (stocked ?? count) ? StockTankOf(size) : null, Draws = false,
        }),
    ];

    /// <summary>
    /// A bay of <paramref name="tier"/> for a store of <paramref name="kind"/> (fuel, water, carbon, charge: all have the tanks' footprints), taking
    /// the smaller tiers' too.
    /// </summary>
    static SlotDefinition StoreBay(string id, string name, string kind, EngineTier tier)
    {
        var (width, height) = TankSize(tier);
        return new SlotDefinition(id)
        {
            Name = name, Kind = kind, Width = width, Height = height, Smaller = [.. Enum.GetValues<EngineTier>().Where(t => t < tier).Select(TankSize)],
        };
    }

    /// <summary>
    /// The stock tank of <paramref name="size"/>.
    /// </summary>
    public static ComponentDefinition StockTankOf(EngineTier size) => size switch
    {
        EngineTier.Light => LightTank,
        EngineTier.Medium => MediumTank,
        _ => HeavyTank,
    };

    /// <summary>
    /// The enlarged one of a stock tank's size in its place, or the long-range one (<paramref name="longRange"/>): of a fuel tank, a water tank or a
    /// bunker.
    /// </summary>
    public static ComponentDefinition Larger(ComponentDefinition stock, bool longRange)
    {
        string id = stock.Id.Replace($"-{StockTank}-", $"-{(longRange ? LongRangeTank : EnlargedTank)}-", StringComparison.Ordinal);
        return Tanks.Concat(SteamStores).First(t => t.Id == id);
    }

    static ComponentDefinition Tank(EngineTier size, string type, string name)
    {
        var (litres, kg, value) = TankFigures[type];
        var (width, height) = TankSize(size);
        string s = size.ToString().ToLowerInvariant();
        return new($"madbeep-tank-{type}-{s}")
        {
            Name = name, Kind = TankKind, Width = width, Height = height, Weight = kg[(int)size], Value = (int)(value * TierPrice(size)),
            Mesh = $"madbeep_tank_{type}_{s}.mesh", Fuel = litres[(int)size],
        };
    }
}
