using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The fuel tanks of the vehicles with an engine (the framework's <see cref="ComponentDefinition.Fuel"/>): three sizes (light, medium,
/// heavy, by the engine tiers' names) of three types each, the stock tank, an enlarged one and a long-range one, each holding more and
/// weighing more than the one before. A tank bay is of one size and takes the smaller sizes too; how many a vehicle has, of which
/// size and how many come stocked is its chassis'. The sizes hold what real vehicles of their kind ran on for their hours at the engines'
/// full burn (<see cref="Burned"/>): a light car's or a motorcycle's 60 l (a jeep carried 57), a truck's or a helicopter's 250, a land
/// barge's, a walker's or a small ship's 2,000. A tank isn't drawn on the vehicle: its mesh is the loose item's, and the blast that destroys the vehicle throws it.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A tank's litres and weight (kg) by size (light, medium, heavy), and its value at the light size: the enlarged one holds about a
    /// third more than the stock one, the long-range one half again.
    /// </summary>
    static readonly Dictionary<string, (float[] Litres, float[] Kg, int Value)> TankFigures = new()
    {
        [StockTank] = ([60, 250, 2000], [13, 46, 280], 300),
        [EnlargedTank] = ([80, 325, 2600], [19, 70, 430], 700),
        [LongRangeTank] = ([90, 375, 3000], [25, 92, 580], 1200),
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
    /// A tank's footprint by size (also its bay's).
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
    /// The names of a vehicle's tank bays, in their order (the first is the required one).
    /// </summary>
    static readonly string[] TankBayNames = ["Fuel tank", "Fuel tank 2"];

    /// <summary>
    /// A vehicle's tank bays: <paramref name="count"/> of <paramref name="size"/>, taking the smaller sizes too, the first required, the
    /// first <paramref name="stocked"/> (all by default) with their size's stock tank, the rest empty. A tank isn't drawn on the vehicle. The caller gives each its mount and places.
    /// </summary>
    public static SlotDefinition[] TankBays(EngineTier size, int count, int? stocked = null) =>
    [
        .. TankBayNames.Take(count).Select((name, i) =>
        {
            var (width, height) = TankSize(size);
            return new SlotDefinition(i == 0 ? "tank" : $"tank{i + 1}")
            {
                Name = name, Kind = TankKind, Width = width, Height = height, Required = i == 0,
                Stock = i < (stocked ?? count) ? StockTankOf(size) : null, Draws = false,
                Smaller = [.. Enum.GetValues<EngineTier>().Where(t => t < size).Select(TankSize)],
            };
        }),
    ];

    /// <summary>
    /// The stock tank of <paramref name="size"/>.
    /// </summary>
    public static ComponentDefinition StockTankOf(EngineTier size) => size switch
    {
        EngineTier.Light => LightTank,
        EngineTier.Medium => MediumTank,
        _ => HeavyTank,
    };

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
