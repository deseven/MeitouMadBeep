using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The electric motors of the vehicles that run on batteries (the framework's <see cref="VehiclePower.Electric"/>), in the engines' three tiers and
/// three marks each, every one stronger than the last for more weight and far more money. A slot takes its own tier's only: a ground vehicle has one
/// for each axle, a helicopter one for each rotor, and what the motor turns there is the slot's to say. A motor has no upgrades, no gearbox and no
/// generator: it pulls its hardest from rest, and the lamps and turrets live off the batteries.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A motor's power at what it turns (kW) and its weight (kg) by tier, and its value at the light tier. The light and medium ones give about 1 kW a
    /// kilogram, as an electric car's do for as long as it likes; the heavy ones, made for rotors, over twice that, as an aircraft's: with less a
    /// helicopter on batteries wouldn't leave the ground.
    /// </summary>
    static readonly Dictionary<string, (float[] Kw, float[] Kg, int Value)> MotorFigures = new()
    {
        [Mk1] = ([25, 50, 330], [30, 65, 150], 900),
        [Mk2] = ([40, 80, 400], [40, 90, 180], 1800),
        [Mk3] = ([60, 120, 480], [55, 130, 215], 3600),
    };

    public static readonly ComponentDefinition
        LightMotor1 = Motor(EngineTier.Light, Mk1, "Light motor mkI"),
        LightMotor2 = Motor(EngineTier.Light, Mk2, "Light motor mkII"),
        LightMotor3 = Motor(EngineTier.Light, Mk3, "Light motor mkIII"),
        MediumMotor1 = Motor(EngineTier.Medium, Mk1, "Medium motor mkI"),
        MediumMotor2 = Motor(EngineTier.Medium, Mk2, "Medium motor mkII"),
        MediumMotor3 = Motor(EngineTier.Medium, Mk3, "Medium motor mkIII"),
        HeavyMotor1 = Motor(EngineTier.Heavy, Mk1, "Heavy motor mkI"),
        HeavyMotor2 = Motor(EngineTier.Heavy, Mk2, "Heavy motor mkII"),
        HeavyMotor3 = Motor(EngineTier.Heavy, Mk3, "Heavy motor mkIII");

    const string Mk1 = "mk1", Mk2 = "mk2", Mk3 = "mk3";

    static ComponentDefinition[] Motors =>
    [
        LightMotor1, LightMotor2, LightMotor3, MediumMotor1, MediumMotor2, MediumMotor3, HeavyMotor1, HeavyMotor2, HeavyMotor3,
    ];

    /// <summary>
    /// A vehicle's motor slot of <paramref name="tier"/>: it takes that tier's motors only, since a smaller one's shaft doesn't meet what it is to turn.
    /// </summary>
    public static SlotDefinition MotorBay(string id, string name, EngineTier tier)
    {
        var (width, height) = TankSize(tier);
        return new SlotDefinition(id) { Name = name, Kind = MotorKind, Width = width, Height = height };
    }

    /// <summary>
    /// The stock motor of <paramref name="tier"/>.
    /// </summary>
    public static ComponentDefinition StockMotor(EngineTier tier) => tier switch
    {
        EngineTier.Light => LightMotor2,
        EngineTier.Medium => MediumMotor2,
        _ => HeavyMotor2,
    };

    /// <summary>
    /// How tall a motor of <paramref name="tier"/> stands (units; its origin is under its middle): its shaft runs across at half of that, so a slot's
    /// mount is as much under the axle.
    /// </summary>
    public static float MotorHeight(EngineTier tier) => tier switch { EngineTier.Light => 3, EngineTier.Medium => 4.5f, _ => 7 };

    /// <summary>
    /// A wheel motor's one gear: how fast it goes at the most (km/h, with the revs the motor takes) by tier. A heavy one turns a rotor.
    /// </summary>
    public static float? MotorKmh(EngineTier tier) => tier switch { EngineTier.Light => 110, EngineTier.Medium => 80, _ => null };

    /// <summary>
    /// The speed (m/s) under which a wheel motor pulls no harder: it has its full pull from rest, where a gearbox's first gear has it at 3 and a
    /// low-range one's at 1.5.
    /// </summary>
    const float MotorPull = 2;

    static ComponentDefinition Motor(EngineTier tier, string mark, string name)
    {
        var (kw, kg, value) = MotorFigures[mark];
        var (width, height) = TankSize(tier);
        string t = tier.ToString().ToLowerInvariant();
        return new($"madbeep-motor-{mark}-{t}")
        {
            Name = name, Kind = MotorKind, Width = width, Height = height, Weight = kg[(int)tier], Value = (int)(value * TierPrice(tier)),
            Mesh = $"madbeep_motor_{mark}_{t}.mesh", Watts = kw[(int)tier] * 1000,
            Gearing = MotorKmh(tier) is { } kmh ? new Gearing { TopSpeed = Redline(kmh), PullSpeed = MotorPull * 10, Gears = 1 } : null,
        };
    }
}
