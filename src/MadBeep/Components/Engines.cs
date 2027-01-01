using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The engines' three tiers: an engine of a tier fits every engine bay of its tier or a bigger one (a buggy's engine drives a skiff, a
/// helicopter's a barge, if hardly), and has slots of its own for its tier's upgrades (<see cref="EngineUpgrades"/>). The figures
/// are of the old engines they were salvaged from, early to mid twentieth century, and only power and weight make a difference;
/// within a tier a diesel weighs more and gives more. Their names stay untranslated.
/// </summary>
public enum EngineTier
{
    Light,
    Medium,
    Heavy,
}

static partial class Components
{
    /// <summary>
    /// The names of an engine's upgrade slots, as many as the heavy tier has (before the engines, which are made with them).
    /// </summary>
    static readonly string[] UpgradeSlotNames = ["Upgrade 1", "Upgrade 2", "Upgrade 3", "Upgrade 4"];

    /// <summary>
    /// The light tier, 6 by 4 cells with two upgrade slots of 2 by 2: a moped's and a motorcycle's two-strokes and twins, a work
    /// boat's one-cylinder diesel, a small car's four, and the light aero engines (far more power for their weight, which is what
    /// lifts a small helicopter).
    /// </summary>
    public static readonly ComponentDefinition
        RattlerSingle = Light("rattler", "Rattler single", 11, 35, 2400, 9000, EngineKind.TwoStrokeTwin, 900),
        TwoStrokeTwin = Light("twin2", "Twin 2-stroke", 16, 48, 2200, 9500, EngineKind.TwoStrokeTwin, 1600, twoStroke: true),
        FlatTwin = Light("flattwin", "Flat twin", 14, 55, 800, 5600, EngineKind.ParallelTwin, 2000),
        ThumperSingle = Light("thumper", "Thumper single", 15, 150, 450, 1900, EngineKind.Diesel, 1100),
        InlineFour = Light("four", "Inline-four", 30, 110, 750, 6000, EngineKind.Inline4, 1800),
        FlatFour = Light("flat4", "Flat-four", 67.1f, 90, 900, 2700, EngineKind.Inline4, 6500),
        Six = Light("six", "Six", 95, 125, 900, 2900, EngineKind.Inline6, 8000);

    /// <summary>
    /// The medium tier, 8 by 6 cells with three upgrade slots of 4 by 4: a pickup's and a truck's petrol V's, and the diesels of
    /// trucks, half-tracks and landing craft.
    /// </summary>
    public static readonly ComponentDefinition
        V6 = Medium("v6", "V6", 80, 200, 700, 5000, EngineKind.V6, 3500),
        V8 = Medium("v8", "V8", 130, 270, 650, 5200, EngineKind.V8, 8000, louder: 2),
        V10 = Medium("v10", "V10", 165, 330, 700, 5500, EngineKind.V10, 12000, louder: 2),
        V6Diesel = Medium("v6d", "V6 diesel", 110, 420, 600, 2600, EngineKind.DieselV6, 5000),
        V8Diesel = Medium("v8d", "V8 diesel", 160, 560, 650, 2800, EngineKind.DieselV8, 8500, louder: 2),
        V10Diesel = Medium("v10d", "V10 diesel", 210, 700, 550, 2400, EngineKind.DieselV10, 12500, louder: 3);

    /// <summary>
    /// The heavy tier, 12 by 8 cells with four upgrade slots of 6 by 6: the petrol V's of fighters and bombers, light enough to fly
    /// (the V12 has the most power for its weight, which is what limits a helicopter's lift), and the tanks', locomotives' and ships'
    /// diesels.
    /// </summary>
    public static readonly ComponentDefinition
        V12 = Heavy("v12", "V12", 660, 600, 600, 2800, EngineKind.V12, 20000),
        V16 = Heavy("v16", "V16", 850, 780, 600, 2700, EngineKind.V12, 28000, louder: 2),
        V20 = Heavy("v20", "V20", 1050, 980, 550, 2600, EngineKind.V12, 36000, louder: 3),
        V12Diesel = Heavy("v12d", "V12 diesel", 700, 1500, 500, 2000, EngineKind.DieselV12, 18000),
        V16Diesel = Heavy("v16d", "V16 diesel", 900, 2000, 450, 1800, EngineKind.DieselV12, 26000, louder: 2),
        V20Diesel = Heavy("v20d", "V20 diesel", 1150, 2600, 400, 1600, EngineKind.DieselV12, 34000, louder: 3);

    static ComponentDefinition[] Engines =>
    [
        RattlerSingle, TwoStrokeTwin, FlatTwin, ThumperSingle, InlineFour, FlatFour, Six,
        V6, V8, V10, V6Diesel, V8Diesel, V10Diesel,
        V12, V16, V20, V12Diesel, V16Diesel, V20Diesel,
    ];

    /// <summary>
    /// An engine's footprint by tier (also its bay's), its upgrade slots' side and how many it has.
    /// </summary>
    public static (int Width, int Height) EngineSize(EngineTier tier) => tier switch
    {
        EngineTier.Light => (6, 4),
        EngineTier.Medium => (8, 6),
        _ => (12, 8),
    };

    static int UpgradeSide(EngineTier tier) => tier switch { EngineTier.Light => 2, EngineTier.Medium => 4, _ => 6 };

    static int UpgradeSlots(EngineTier tier) => tier switch { EngineTier.Light => 2, EngineTier.Medium => 3, _ => 4 };

    /// <summary>
    /// The tier of <paramref name="engine"/> (by its footprint).
    /// </summary>
    public static EngineTier TierOf(ComponentDefinition engine) =>
        Enum.GetValues<EngineTier>().First(t => EngineSize(t) == (engine.Width, engine.Height));

    /// <summary>
    /// A vehicle's engine bay of <paramref name="tier"/>: it takes the engines of that tier and of the smaller ones.
    /// </summary>
    public static SlotDefinition EngineBay(string id, string name, EngineTier tier)
    {
        var (width, height) = EngineSize(tier);
        return new SlotDefinition(id)
        {
            Name = name, Kind = Engine, Width = width, Height = height,
            Smaller = [.. Enum.GetValues<EngineTier>().Where(t => t < tier).Select(EngineSize)],
        };
    }

    static ComponentDefinition Light(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, float louder = 0,
        bool twoStroke = false) =>
        Motored(id, name, EngineTier.Light, kw, kg, idle, top, kind, value, louder, twoStroke);

    static ComponentDefinition Medium(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, float louder = 0) =>
        Motored(id, name, EngineTier.Medium, kw, kg, idle, top, kind, value, louder);

    static ComponentDefinition Heavy(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, float louder = 0) =>
        Motored(id, name, EngineTier.Heavy, kw, kg, idle, top, kind, value, louder);

    /// <summary>
    /// The electricity the generator an engine of <paramref name="kw"/> kW comes with makes at the most, in the game's units (whole
    /// ones, as its buildings'): by the root of its power, so that a buggy's single lights its lamps (2), a truck's V8 runs a harpoon
    /// gun beside them (7) and a barge's V20 several (22), still well under the game's small generator building (40).
    /// </summary>
    public static float Generated(float kw) => MathF.Floor(GeneratedAtOneKw * MathF.Sqrt(kw));

    const float GeneratedAtOneKw = 0.7f;

    /// <summary>
    /// The litres an engine of <paramref name="kw"/> kW burns an hour at full power (the framework's <see cref="ComponentDefinition.Burn"/>:
    /// an hour of the km/h shown, not of the game's clock), to a tenth: its power times what an engine of its kind burned a kWh at full power
    /// in the period, whatever its size: a petrol engine 0.5 l (about 0.6 lb/hp·h, a car's or a truck's at full throttle and an aero engine's
    /// at take-off alike), a two-stroke 0.7, a diesel (its <paramref name="kind"/>) 0.3 (a tank's or a truck's, about 0.4 lb/hp·h): the
    /// Rattler 5.5, a V6 40, the V12 diesel 210. A driver under an order runs it at full throttle where a real one would cruise, so a
    /// vehicle burns about twice what a real one did on the same way, on purpose. No chassis sets a fuel use of its own: the framework
    /// already burns by the load.
    /// </summary>
    public static float Burned(float kw, EngineKind kind, bool twoStroke = false) =>
        MathF.Round(kw * (twoStroke ? TwoStrokeBurn : kind.ToString().StartsWith("Diesel", StringComparison.Ordinal) ? DieselBurn : PetrolBurn), 1);

    const float PetrolBurn = 0.5f, DieselBurn = 0.3f, TwoStrokeBurn = 0.7f;

    /// <summary>
    /// An engine of <paramref name="kw"/> kW and <paramref name="kg"/> kg, idling at <paramref name="idle"/> rpm and running up to
    /// <paramref name="top"/>, <paramref name="louder"/> dB over what its vehicle makes of an engine's sound (how loud and how far a
    /// chassis carries it is the chassis'), with its tier's upgrade slots and what they make of it (<see cref="EngineUpgrades.Tuned"/>).
    /// </summary>
    static ComponentDefinition Motored(string id, string name, EngineTier tier, float kw, float kg, float idle, float top, EngineKind kind, int value,
        float louder, bool twoStroke = false)
    {
        var (width, height) = EngineSize(tier);
        int side = UpgradeSide(tier);
        return new($"madbeep-engine-{id}")
        {
            Name = name, Kind = Engine, Width = width, Height = height, Weight = kg, Value = value, Mesh = $"madbeep_engine_{id}.mesh", Watts = kw * 1000,
            Generates = Generated(kw),
            Burn = Burned(kw, kind, twoStroke),
            Sound = new EngineSoundDefinition(idle, top) { Kind = kind, VolumeDb = louder },
            Slots = [.. UpgradeSlotNames.Take(UpgradeSlots(tier)).Select((n, i) => new SlotDefinition($"upgrade-{i + 1}")
            {
                Name = n, Kind = EngineUpgrade, Width = side, Height = side,
            })],
            Tune = EngineUpgrades.Tuned,
            Refuses = EngineUpgrades.Refuses,
            Details = [Detail("Upgrade slots", UpgradeSlots(tier).ToString(System.Globalization.CultureInfo.InvariantCulture))],
        };
    }
}
