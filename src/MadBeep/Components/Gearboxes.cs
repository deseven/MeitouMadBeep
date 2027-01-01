using System.Globalization;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The gearboxes of the ground vehicles with an engine: the framework's <see cref="Gearing"/>, no simulated gears. Each caps the
/// vehicle's top speed (its "Max speed": the engine's power may hold it under that) and sets how hard it pulls from rest and up a
/// slope (its first gear's pull speed: the lower, the harder). Of each tier a standard box (the stock one), a low-range box (slow,
/// pulling hard: a weak engine moves a heavy load) and an overdrive box (fast, pulling weakly: it
/// wants a strong engine). A gearbox bay takes its own tier's only. Most stock vehicles already run at their standard box's top speed, on
/// purpose: a stronger engine pulls and climbs better there, and is faster only on an overdrive box.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A gearbox's figures: its top speed (km/h) and pull speed (m/s) by tier, its gears, and its weight (kg) and value at the light
    /// tier.
    /// </summary>
    static readonly Dictionary<string, (float[] Kmh, float Pull, int Gears, float Kg, int Value)> GearboxFigures = new()
    {
        [Standard] = ([100, 85, 45], 3, 4, 30, 600),
        [LowRange] = ([55, 45, 25], 1.5f, 6, 40, 900),
        [Overdrive] = ([160, 130, 70], 5, 5, 35, 1100),
    };

    public static readonly ComponentDefinition
        LightGearbox = Gearbox(EngineTier.Light, Standard, "Light gearbox"),
        LightLowGearbox = Gearbox(EngineTier.Light, LowRange, "Light low-range gearbox"),
        LightOverdriveGearbox = Gearbox(EngineTier.Light, Overdrive, "Light overdrive gearbox"),
        MediumGearbox = Gearbox(EngineTier.Medium, Standard, "Medium gearbox"),
        MediumLowGearbox = Gearbox(EngineTier.Medium, LowRange, "Medium low-range gearbox"),
        MediumOverdriveGearbox = Gearbox(EngineTier.Medium, Overdrive, "Medium overdrive gearbox"),
        HeavyGearbox = Gearbox(EngineTier.Heavy, Standard, "Heavy gearbox"),
        HeavyLowGearbox = Gearbox(EngineTier.Heavy, LowRange, "Heavy low-range gearbox"),
        HeavyOverdriveGearbox = Gearbox(EngineTier.Heavy, Overdrive, "Heavy overdrive gearbox");

    const string Standard = "standard", LowRange = "low", Overdrive = "overdrive";

    static ComponentDefinition[] Gearboxes =>
    [
        LightGearbox, LightLowGearbox, LightOverdriveGearbox, MediumGearbox, MediumLowGearbox, MediumOverdriveGearbox,
        HeavyGearbox, HeavyLowGearbox, HeavyOverdriveGearbox,
    ];

    /// <summary>
    /// A gearbox's footprint by tier (also its bay's).
    /// </summary>
    public static (int Width, int Height) GearboxSize(EngineTier tier) => tier switch
    {
        EngineTier.Light => (3, 2),
        EngineTier.Medium => (4, 3),
        _ => (6, 4),
    };

    public static EngineTier GearboxTier(ComponentDefinition gearbox) =>
        Enum.GetValues<EngineTier>().First(t => GearboxSize(t) == (gearbox.Width, gearbox.Height));

    /// <summary>
    /// A vehicle's gearbox bay of <paramref name="tier"/>, required: it takes that tier's gearboxes only. A gearbox isn't drawn on the
    /// vehicle (its mesh is the loose item's).
    /// </summary>
    public static SlotDefinition GearboxBay(EngineTier tier, ComponentDefinition stock)
    {
        var (width, height) = GearboxSize(tier);
        return new SlotDefinition("gearbox")
        {
            Name = "Gearbox", Kind = GearboxKind, Width = width, Height = height, Required = true, Stock = stock, Draws = false,
        };
    }

    /// <summary>
    /// The stock gearbox of <paramref name="tier"/>.
    /// </summary>
    public static ComponentDefinition StockGearbox(EngineTier tier) => tier switch
    {
        EngineTier.Light => LightGearbox,
        EngineTier.Medium => MediumGearbox,
        _ => HeavyGearbox,
    };

    static ComponentDefinition Gearbox(EngineTier tier, string kind, string name)
    {
        var (kmh, pull, gears, kg, value) = GearboxFigures[kind];
        var (width, height) = GearboxSize(tier);
        string t = tier.ToString().ToLowerInvariant();
        return new($"madbeep-gearbox-{kind}-{t}")
        {
            Name = name, Kind = GearboxKind, Width = width, Height = height, Weight = kg * TierScale(tier), Value = (int)(value * TierPrice(tier)),
            Mesh = $"madbeep_gearbox_{kind}_{t}.mesh",
            Gearing = new Gearing { TopSpeed = Redline(kmh[(int)tier]), PullSpeed = pull * 10, Gears = gears },
            Details = [Detail("Gears", gears.ToString(CultureInfo.InvariantCulture))],
        };
    }

    /// <summary>
    /// A gearing's top speed of <paramref name="kmh"/> (units a second): a hair over, as the game cuts the speed it shows.
    /// </summary>
    public static float Redline(float kmh) => kmh / KmhPerUnit * 1.0002f;

    /// <summary>
    /// km/h in a unit a second (10 units a metre).
    /// </summary>
    const float KmhPerUnit = 0.36f;

    static float TierScale(EngineTier tier) => tier switch { EngineTier.Light => 1, EngineTier.Medium => 3, _ => 10 };

    static float TierPrice(EngineTier tier) => tier switch { EngineTier.Light => 1, EngineTier.Medium => 2.5f, _ => 6 };
}
