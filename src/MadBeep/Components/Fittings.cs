using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What else a vehicle is fitted with: a boat's screws, a helicopter's rotors, armour, a frame's bracing, a cover, and an airship's
/// gas cells and tail fins.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A small boat's screws, 4 by 4 cells: the stock one; a fast one of coarse pitch (a fifth less drag at speed, turning slower);
    /// a tug's big slow one (turning a third faster, slower, heavier).
    /// </summary>
    public static readonly ComponentDefinition
        StockScrew = Screw("stock", "Stock screw", 4, 8, 300),
        FastScrew = Screw("fast", "Fast screw", 4, 6, 800, drag: 0.8f, turn: 0.85f),
        TugScrew = Screw("tug", "Tug screw", 4, 20, 800, drag: 1.37f, turn: 1.3f);

    /// <summary>
    /// A ship's screws, 8 by 8 cells: the same three.
    /// </summary>
    public static readonly ComponentDefinition
        LargeStockScrew = Screw("large-stock", "Large stock screw", 8, 300, 2500),
        LargeFastScrew = Screw("large-fast", "Large fast screw", 8, 250, 5000, drag: 0.8f, turn: 0.85f),
        LargeTugScrew = Screw("large-tug", "Large tug screw", 8, 600, 5000, drag: 1.37f, turn: 1.3f);

    /// <summary>
    /// A light helicopter's three blades, 8 by 2 cells, and a utility helicopter's two broad ones, 12 by 2: a larger disc lifts
    /// more with the same power, so it climbs faster and carries more; heavier, a wider sweep to keep clear, and what the longer
    /// blades take at speed is more than the hovering they save, so it is a little slower on its stock engine.
    /// </summary>
    public static readonly ComponentDefinition
        ScrapBlades = Blades("scrap", "Fly rotor blades", 8, 42, 35, 1500, "madbeep_fly_rotor.mesh"),
        LongBlades = Blades("long", "Fly long blades", 8, 48, 60, 3000, "madbeep_fly_rotor_long.mesh", resistance: 1.36f),
        BroadScrapBlades = Blades("broad-scrap", "Firefly rotor blades", 12, 67, 180, 6000, "madbeep_firefly_rotor.mesh"),
        BroadLongBlades = Blades("broad-long", "Firefly long blades", 12, 73, 240, 10000, "madbeep_firefly_rotor_long.mesh", resistance: 1.25f);

    /// <summary>
    /// Armour: scrap plates for a scout car, 6 by 6 cells (about 0.15 m² of 6 mm plate a square metre covered); for a bigger body,
    /// 10 by 10 cells, plates over about a third of it or heavy plating over all of it, which also let it take a harder knock
    /// before it breaks.
    /// </summary>
    public static readonly ComponentDefinition
        ScrapPlates = Plates("scrap", "Geep scrap plates", 6, 130, 250, 2000, 0),
        ArmourPlates = Plates("plates", "Armor plates", 10, 350, 700, 5000, 2),
        HeavyPlating = Plates("heavy", "Heavy plating", 10, 850, 1600, 12000, 2);

    /// <summary>
    /// Bracing for a light airframe, 4 by 6 cells: heavier, and the frame takes more before it breaks.
    /// </summary>
    public static readonly ComponentDefinition Bracing = new("madbeep-frame-bracing")
    {
        Name = "Fly frame bracing", Kind = Frame, Width = 4, Height = 6, Weight = 45, Value = 1000, Mesh = Bars,
        Apply = d => d with { Health = d.Health + 150, Crashes = d.Crashes with { BreakSpeed = d.Crashes.BreakSpeed + 2 } },
    };

    /// <summary>
    /// A hardtop for an open car, 6 by 6 cells: a roof and a back wall (that its seat then holds its driver in, out of an
    /// attacker's reach, is the chassis' to say).
    /// </summary>
    public static readonly ComponentDefinition Hardtop = new("madbeep-cover-hardtop")
    {
        Name = "Geep hardtop", Kind = Cover, Width = 6, Height = 6, Weight = 45, Value = 600, Mesh = Plating,
    };

    /// <summary>
    /// A gas cell lashed along each flank of an airship's bag, 12 by 20 cells: a ton and a half more lift, and more for the air to
    /// hold, so it is slower and slower to turn.
    /// </summary>
    public static readonly ComponentDefinition SideCells = new("madbeep-gas-cells")
    {
        Name = "Cicada gas cells", Kind = Gas, Width = 12, Height = 20, Weight = 250, Value = 6000, Mesh = Cloth,
        Apply = d => d.Flight is not { Gas: { } gas } flight ? d : d with
        {
            Drag = d.Drag * 1.2f,
            Flight = flight with { TurnRate = flight.TurnRate * 0.85f, Gas = gas with { Lift = gas.Lift + 1500 } },
        },
    };

    /// <summary>
    /// Tail fins with a bigger steering propeller for an airship, 8 by 8 cells: it turns much faster.
    /// </summary>
    public static readonly ComponentDefinition TailFins = new("madbeep-steering-fins")
    {
        Name = "Cicada tail fins", Kind = Steering, Width = 8, Height = 8, Weight = 150, Value = 2500, Mesh = Plating,
        Apply = d => d.Flight is not { } flight ? d : d with { Flight = flight with { TurnRate = flight.TurnRate * 1.6f } },
    };

    static ComponentDefinition[] Fittings =>
    [
        StockScrew, FastScrew, TugScrew, LargeStockScrew, LargeFastScrew, LargeTugScrew, ScrapBlades, LongBlades, BroadScrapBlades,
        BroadLongBlades, ScrapPlates, ArmourPlates, HeavyPlating, Bracing, Hardtop, SideCells, TailFins,
    ];

    /// <summary>
    /// A screw: the hull's drag times <paramref name="drag"/> (so its speed, which is its power against that drag) and its turn rate
    /// times <paramref name="turn"/>.
    /// </summary>
    static ComponentDefinition Screw(string id, string name, int size, float kg, int value, float drag = 1, float turn = 1) => new($"madbeep-propeller-{id}")
    {
        Name = name, Kind = Propeller, Width = size, Height = size, Weight = kg, Value = value, Mesh = Cogs,
        Apply = d => d.Hull is not { } hull ? d : d with { Hull = hull with { Drag = hull.Drag * drag, TurnRate = hull.TurnRate * turn } },
    };

    /// <summary>
    /// A lifting rotor of <paramref name="radius"/>, its own mesh the one it is drawn turning with; the chassis' resistance times
    /// <paramref name="resistance"/>.
    /// </summary>
    static ComponentDefinition Blades(string id, string name, int width, float radius, float kg, int value, string mesh, float resistance = 1) =>
        new($"madbeep-rotor-{id}")
        {
            Name = name, Kind = Rotor, Width = width, Height = 2, Weight = kg, Value = value, Mesh = mesh,
            Apply = d => d.Flight is not { } flight ? d : d with { Resistance = d.Resistance * resistance, Flight = flight with { RotorRadius = radius } },
        };

    /// <summary>
    /// Armour of <paramref name="size"/> cells a side: <paramref name="health"/> more health, and a crash <paramref name="harder"/>
    /// m/s harder before it breaks the vehicle.
    /// </summary>
    static ComponentDefinition Plates(string id, string name, int size, float kg, float health, int value, float harder) => new($"madbeep-armour-{id}")
    {
        Name = name, Kind = Armour, Width = size, Height = size, Weight = kg, Value = value, Mesh = Plating,
        Apply = d => d with { Health = d.Health + health, Crashes = d.Crashes with { BreakSpeed = d.Crashes.BreakSpeed + harder } },
    };
}
