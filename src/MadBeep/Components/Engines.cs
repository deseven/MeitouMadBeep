using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The engines, in six bays by size: each fits every vehicle with an engine bay of its size, so a buggy's engine drives a skiff and
/// a helicopter's a scout car. Their names are invented and stay untranslated. Within a bay each step up is more power for more
/// weight and money; a blown or turbocharged one is an item of its own.
/// </summary>
static partial class Components
{
    /// <summary>
    /// The light bay, 4 by 4 cells: two-strokes and flat twins, a buggy's, a motorcycle's or a skiff's.
    /// </summary>
    public static readonly ComponentDefinition
        RattlerSingle = Light("rattler", "Rattler single", 11, 35, 2400, 10000, EngineKind.TwoStrokeTwin, 1000),
        FlatTwin500 = Light("flat500", "Flat twin 500", 13, 45, 900, 5800, EngineKind.ParallelTwin, 1200),
        TwoStrokeTwin = Light("twin2", "Twin 2-stroke", 16, 50, 2200, 9500, EngineKind.TwoStrokeTwin, 1800),
        FlatTwin750 = Light("flat750", "Flat twin 750", 19, 60, 800, 5600, EngineKind.ParallelTwin, 2000),
        BlowerTwin = Light("blower", "Blower twin", 24, 75, 2500, 10500, EngineKind.TwoStrokeTwin, 3200, turbo: true),
        Blown750 = Light("blown750", "Blown 750", 28, 75, 900, 6200, EngineKind.ParallelTwin, 5000, turbo: true, louder: 2);

    /// <summary>
    /// The fours' bay, 6 by 4 cells: a work boat's one-cylinder diesel, a car's inline-fours, and the light aero engines (a flat four
    /// and two sixes: far more power for their weight, which is what lifts a small helicopter).
    /// </summary>
    public static readonly ComponentDefinition
        ThumperSingle = Four("thumper", "Thumper single", 20, 150, 450, 1900, EngineKind.Diesel, 1200),
        ScrapFour = Four("four", "Scrap inline-four", 28, 95, 750, 6000, EngineKind.Inline4, 1500),
        ReboredFour = Four("rebored", "Rebored inline-four", 37, 110, 800, 6800, EngineKind.Inline4, 2400),
        TurboFour = Four("turbo4", "Turbo inline-four", 50, 125, 850, 7000, EngineKind.Inline4, 4000, turbo: true),
        FlatFour = Four("flat4", "Scrap flat-four", 70, 90, 900, 2700, EngineKind.Inline4, 6500),
        SalvagedSix = Four("six", "Salvaged six", 95, 120, 900, 2900, EngineKind.Inline6, 8000),
        BlownSix = Four("blownsix", "Blown six", 125, 150, 950, 3100, EngineKind.Inline6, 12000, turbo: true);

    /// <summary>
    /// The V-blocks' bay, 8 by 6 cells: a pickup's and a truck's petrol engines.
    /// </summary>
    public static readonly ComponentDefinition
        ScrapV6 = VBlock("v6", "Scrap V6", 70, 170, 700, 5000, EngineKind.V6, 3500),
        TruckV6 = VBlock("truckv6", "Truck V6", 110, 260, 650, 4200, EngineKind.V6, 5500),
        BigBlockV8 = VBlock("v8", "Big-block V8", 150, 300, 650, 5200, EngineKind.V8, 9000, louder: 2),
        TurboV8 = VBlock("v8turbo", "Turbo V8", 190, 340, 700, 5500, EngineKind.V8, 14000, turbo: true, louder: 3);

    /// <summary>
    /// The heavy diesels' bay, 10 by 8 cells: a half-track's, a landing craft's or an airship's.
    /// </summary>
    public static readonly ComponentDefinition
        V6Diesel = HeavyDiesel("v6d", "V6 diesel", 120, 500, 600, 2600, EngineKind.DieselV6, 5000),
        TidewaterV8 = HeavyDiesel("tidewater", "Tidewater V8", 170, 700, 650, 2800, EngineKind.DieselV8, 8000, louder: 2),
        V10Diesel = HeavyDiesel("v10d", "V10 diesel", 230, 900, 550, 2400, EngineKind.DieselV10, 12000, louder: 3);

    /// <summary>
    /// The V12s' bay, 12 by 8 cells: a tank's diesel for a ship, and the petrol ones light enough to fly.
    /// </summary>
    public static readonly ComponentDefinition
        TankV12 = Twelve("tankv12", "Tank V12 diesel", 300, 1000, 500, 2000, EngineKind.DieselV12, 10000),
        ScrapV12 = Twelve("v12", "Scrap V12", 660, 600, 600, 2800, EngineKind.V12, 20000),
        BlownV12 = Twelve("v12blown", "Blown V12", 820, 680, 600, 3000, EngineKind.V12, 26000, turbo: true, louder: 2),
        TwinBlownV12 = Twelve("v12twin", "Twin-blown V12", 1000, 760, 650, 3200, EngineKind.V12, 32000, turbo: true, louder: 3);

    /// <summary>
    /// The ships' bay, 12 by 20 cells: the big slow diesels of a barge, on land or water.
    /// </summary>
    public static readonly ComponentDefinition
        PumpDiesel = Ship("pump", "Pump diesel", 250, 2000, 650, 2200, 9000),
        MarineDiesel = Ship("marine", "Marine diesel", 400, 3200, 450, 1700, 14000),
        ShipDiesel = Ship("ship", "Ship diesel", 600, 5000, 350, 1300, 22000, louder: 3),
        BlownShipDiesel = Ship("shipblown", "Blown ship diesel", 800, 5600, 380, 1400, 30000, turbo: true, louder: 3);

    static ComponentDefinition[] Engines =>
    [
        RattlerSingle, FlatTwin500, TwoStrokeTwin, FlatTwin750, BlowerTwin, Blown750,
        ThumperSingle, ScrapFour, ReboredFour, TurboFour, FlatFour, SalvagedSix, BlownSix,
        ScrapV6, TruckV6, BigBlockV8, TurboV8,
        V6Diesel, TidewaterV8, V10Diesel,
        TankV12, ScrapV12, BlownV12, TwinBlownV12,
        PumpDiesel, MarineDiesel, ShipDiesel, BlownShipDiesel,
    ];

    static ComponentDefinition Light(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, bool turbo = false, float louder = 0) =>
        Motored(id, name, 4, 4, kw, kg, idle, top, kind, value, turbo, louder);

    static ComponentDefinition Four(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, bool turbo = false) =>
        Motored(id, name, 6, 4, kw, kg, idle, top, kind, value, turbo, 0);

    static ComponentDefinition VBlock(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, bool turbo = false, float louder = 0) =>
        Motored(id, name, 8, 6, kw, kg, idle, top, kind, value, turbo, louder);

    static ComponentDefinition HeavyDiesel(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, float louder = 0) =>
        Motored(id, name, 10, 8, kw, kg, idle, top, kind, value, false, louder);

    static ComponentDefinition Twelve(string id, string name, float kw, float kg, float idle, float top, EngineKind kind, int value, bool turbo = false, float louder = 0) =>
        Motored(id, name, 12, 8, kw, kg, idle, top, kind, value, turbo, louder);

    static ComponentDefinition Ship(string id, string name, float kw, float kg, float idle, float top, int value, bool turbo = false, float louder = 0) =>
        Motored(id, name, 12, 20, kw, kg, idle, top, EngineKind.Diesel, value, turbo, louder);

    /// <summary>
    /// An engine of <paramref name="kw"/> kW and <paramref name="kg"/> kg, idling at <paramref name="idle"/> rpm and running up to
    /// <paramref name="top"/>, <paramref name="louder"/> dB over what its vehicle makes of an engine's sound (how loud and how far a
    /// chassis carries it is the chassis').
    /// </summary>
    static ComponentDefinition Motored(string id, string name, int width, int height, float kw, float kg, float idle, float top, EngineKind kind,
        int value, bool turbo, float louder) => new($"madbeep-engine-{id}")
    {
        Name = name, Kind = Engine, Width = width, Height = height, Weight = kg, Value = value, Mesh = Motor, Watts = kw * 1000,
        Sound = new EngineSoundDefinition(idle, top) { Kind = kind, Turbo = turbo, VolumeDb = louder },
    };
}
