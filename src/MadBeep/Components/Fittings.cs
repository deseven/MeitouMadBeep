using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What else a vehicle is fitted with: a boat's screws, a ship's side thrusters, a helicopter's rotors, armour, a cover, and an
/// airship's gas cells and tail fins.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A small boat's screws, 4 by 4 cells: the stock one, pitched for 72 km/h; a fast one, a fifth smaller and pitched for 162 km/h
    /// (less pull from rest, it keeps pushing at speed; turning slower); a tug's, two fifths larger and pitched for 43 km/h (it pulls
    /// hard and runs out early; turning a third faster, heavier).
    /// </summary>
    public static readonly ComponentDefinition
        StockScrew = Screw("stock", "Small stock propeller", 4, 8, 300, pitch: 200),
        FastScrew = Screw("fast", "Small fast propeller", 4, 6, 800, size: 0.8f, pitch: 450, turn: 0.85f),
        TugScrew = Screw("tug", "Small tug propeller", 4, 20, 800, size: 1.4f, pitch: 120, turn: 1.3f);

    /// <summary>
    /// A ship's screws, 8 by 8 cells: the same three, pitched for 50, 108 and 32 km/h.
    /// </summary>
    public static readonly ComponentDefinition
        LargeStockScrew = Screw("large-stock", "Large stock propeller", 8, 300, 2500, pitch: 140),
        LargeFastScrew = Screw("large-fast", "Large fast propeller", 8, 250, 5000, size: 0.8f, pitch: 300, turn: 0.85f),
        LargeTugScrew = Screw("large-tug", "Large tug propeller", 8, 600, 5000, size: 1.4f, pitch: 90, turn: 1.3f);

    /// <summary>
    /// A ship's side thrusters: a tunnel across the hull at the bow and another at the stern (the framework's default places, where the hulls'
    /// scripts model the tunnels' mouths, THRUSTER_*: other places need both changed), each with a screw
    /// driven hydraulically off the engines while they run, drawing no electricity: they push the hull sideways (it strafes) and turn it on
    /// the spot. In two sizes, as the screws are, each in two versions, the high-performance one with half as much power again, heavier and
    /// dearer: medium ones (6 by 4 cells) for a fast ship, their power a small share of its engines' (<see cref="MediumThrusterShare"/>),
    /// and large ones (8 by 6) for a big slow hull, a much larger share (<see cref="LargeThrusterShare"/>); a large slot takes the medium
    /// ones too. The large ones keep the ids the one catalogue had before the sizes, so a saved ship keeps its set at its new strength. Not
    /// drawn on the vehicle, each its own mesh as an item.
    /// </summary>
    public static readonly ComponentDefinition
        MediumThrusters = Thruster("-medium", "Medium side thrusters", ThrusterSize.Medium, 800, 6000, MediumThrusterShare),
        MediumHighPerformanceThrusters = Thruster("-medium-hp", "High-performance medium side thrusters", ThrusterSize.Medium, 1200, 12000, 1.5f * MediumThrusterShare),
        LargeThrusters = Thruster("", "Large side thrusters", ThrusterSize.Large, 1600, 15000, LargeThrusterShare),
        LargeHighPerformanceThrusters = Thruster("-hp", "High-performance large side thrusters", ThrusterSize.Large, 2400, 30000, 1.5f * LargeThrusterShare);

    /// <summary>
    /// The standard thrusters' power as a share of the engines' as fitted (every engine with its upgrades). A real ship's thrusters go
    /// with its hull (the length and draft they push sideways), not with its engines: a fast ship's are a small share of its power, a slow
    /// barge's a large one. With their stock engines, on calm water: the medium ones give the Dogfish 105 kW (it slides at 1.1 m/s), the
    /// large ones the Dugong 360 kW (1.3 m/s) and the Cetus 920 kW (1.0 m/s; two tunnels of 460 kW, as a real ship of 90 m has, against
    /// the medium ones' 0.6 m/s that left it barely moving sideways). Both big hulls turn on the spot as fast as their helms ask with
    /// either size: the larger share is the margin that holds the heading in wind and waves.
    /// </summary>
    const float MediumThrusterShare = 0.15f, LargeThrusterShare = 0.4f;

    /// <summary>
    /// The thrusters' sizes; a slot of one takes the smaller too.
    /// </summary>
    public enum ThrusterSize { Medium, Large }

    /// <summary>
    /// The thrusters' footprint by size (also their slot's).
    /// </summary>
    public static (int Width, int Height) ThrusterFootprint(ThrusterSize size) => size == ThrusterSize.Medium ? (6, 4) : (8, 6);

    /// <summary>
    /// The standard thrusters of <paramref name="size"/>.
    /// </summary>
    public static ComponentDefinition StandardThrusters(ThrusterSize size) => size == ThrusterSize.Medium ? MediumThrusters : LargeThrusters;

    /// <summary>
    /// A ship's side thrusters' slot of <paramref name="size"/>, taking the smaller size too; never needed, <paramref name="stocked"/> a new
    /// one has the standard set of its size. The caller gives it its mount and places.
    /// </summary>
    public static SlotDefinition ThrusterBay(ThrusterSize size, bool stocked)
    {
        var (width, height) = ThrusterFootprint(size);
        return new SlotDefinition("thrusters")
        {
            Name = "Thrusters", Kind = Thrusters, Width = width, Height = height, Stock = stocked ? StandardThrusters(size) : null, Draws = false,
            Smaller = [.. Enum.GetValues<ThrusterSize>().Where(s => s < size).Select(ThrusterFootprint)],
        };
    }

    /// <summary>
    /// The thrusters' power on <paramref name="d"/> (watts): <paramref name="share"/> of its engines' power as fitted. A component's
    /// <see cref="ComponentDefinition.Apply"/> runs after every component's power is added, so an engine changed or tuned changes it too.
    /// </summary>
    public static float ThrusterPower(VehicleDefinition d, float share) => d.Power.Source == PowerSource.Engine ? share * d.Power.Watts : 0;

    static ComponentDefinition Thruster(string suffix, string name, ThrusterSize size, float kg, int value, float share)
    {
        var (width, height) = ThrusterFootprint(size);
        return new($"madbeep-thrusters{suffix}")
        {
            Name = name, Kind = Thrusters, Width = width, Height = height, Weight = kg, Value = value, Mesh = $"madbeep_thruster{suffix.Replace('-', '_')}.mesh",
            Details = [Detail("Moves sideways"), Detail("Turns on the spot"), Detail("Share of engine power", $"{share * 100:0.#}%")],
            Apply = d => d.Hull is not { } hull ? d : d with { Hull = hull with { Thrusters = new HullThrusters(ThrusterPower(d, share)) } },
        };
    }

    /// <summary>
    /// A light helicopter's rotor blades, 8 by 2 cells, and a heavy one's, 12 by 2: a larger disc lifts more with the same power, so it
    /// climbs faster and carries more; heavier and with a wider sweep to keep clear. How many blades and rotors a set makes and what they
    /// look like is each helicopter's (its rotor slot's); the items look like the Fly's and the Firefly's.
    /// </summary>
    public static readonly ComponentDefinition
        ScrapBlades = Blades("scrap", "Light rotor blades", 8, 45.7f, 35, 1500, "madbeep_fly_rotor.mesh"),
        LongBlades = Blades("long", "Light long rotor blades", 8, 48, 60, 3000, "madbeep_fly_rotor_long.mesh"),
        BroadScrapBlades = Blades("broad-scrap", "Heavy rotor blades", 12, 67, 180, 6000, "madbeep_firefly_rotor.mesh"),
        BroadLongBlades = Blades("broad-long", "Heavy long rotor blades", 12, 73, 240, 10000, "madbeep_firefly_rotor_long.mesh");

    /// <summary>
    /// Armour in three tiers, each a share more of the vehicle's health and a crash harder before it breaks the vehicle: a scrap
    /// plates kit (5 by 5 cells) most vehicles take, an armor plates kit (6 by 6) all but the light ones take, and heavy plating
    /// (8 by 8) for the vehicles built for it; a bigger slot takes the smaller kits too. The weight given is the item's: what it
    /// weighs covering a vehicle and what it looks like there are that vehicle's (its armour slot's, <see cref="MadBeepMod"/>'s
    /// <c>Armoured</c>); its own mesh is the kit as an item, the same for every vehicle.
    /// </summary>
    public static readonly ComponentDefinition
        ScrapPlates = Plates("scrap", "Scrap plates kit", 5, 80, 0.2f, 2000, 0),
        ArmourPlates = Plates("plates", "Armor plates kit", 6, 200, 0.5f, 5000, 1),
        HeavyPlating = Plates("heavy", "Heavy plating kit", 8, 450, 1, 12000, 2);

    /// <summary>
    /// A hardtop for an open car, 6 by 6 cells: a roof and a back wall (that its seat then holds its driver in, out of an
    /// attacker's reach, is the chassis' to say).
    /// </summary>
    public static readonly ComponentDefinition Hardtop = new("madbeep-cover-hardtop")
    {
        Name = "Geep hardtop", Kind = Cover, Width = 6, Height = 6, Weight = 45, Value = 600, Mesh = Plating,
        Details = [Detail("Driver out of reach")],
    };

    /// <summary>
    /// A gas cell lashed along each flank of an airship's bag, 12 by 20 cells: a ton and a half more lift, and more for the air to
    /// hold, so it is slower and slower to turn.
    /// </summary>
    public static readonly ComponentDefinition SideCells = new("madbeep-gas-cells")
    {
        Name = "Cicada gas cells", Kind = Gas, Width = 12, Height = 20, Weight = 250, Value = 6000, Mesh = Cloth,
        Details = [Detail("Lift", $"+{CellsLift:0} kg"), Detail("Air drag", Change(CellsDrag)), Detail("Turning", Change(CellsTurn))],
        Apply = d => d.Flight is not { Gas: { } gas } flight ? d : d with
        {
            Drag = d.Drag * CellsDrag,
            Flight = flight with { TurnRate = flight.TurnRate * CellsTurn, Gas = gas with { Lift = gas.Lift + CellsLift } },
        },
    };

    /// <summary>
    /// Tail fins with a bigger steering propeller for an airship, 8 by 8 cells: it turns much faster.
    /// </summary>
    public static readonly ComponentDefinition TailFins = new("madbeep-steering-fins")
    {
        Name = "Cicada tail fins", Kind = Steering, Width = 8, Height = 8, Weight = 150, Value = 2500, Mesh = Plating,
        Details = [Detail("Turning", Change(FinsTurn))],
        Apply = d => d.Flight is not { } flight ? d : d with { Flight = flight with { TurnRate = flight.TurnRate * FinsTurn } },
    };

    const float CellsLift = 1500, CellsDrag = 1.2f, CellsTurn = 0.85f, FinsTurn = 1.6f;

    static ComponentDefinition[] Fittings =>
    [
        StockScrew, FastScrew, TugScrew, LargeStockScrew, LargeFastScrew, LargeTugScrew, MediumThrusters, MediumHighPerformanceThrusters,
        LargeThrusters, LargeHighPerformanceThrusters,
        ScrapBlades, LongBlades, BroadScrapBlades, BroadLongBlades, ScrapPlates, ArmourPlates, HeavyPlating, Hardtop, SideCells, TailFins,
    ];

    /// <summary>
    /// A screw <paramref name="size"/> times the hull's own in diameter, pitched for <paramref name="pitch"/> units a second (its push runs
    /// out there, <see cref="WaterHull.ScrewPitch"/>), the hull's turn rate times <paramref name="turn"/>. It changes the screw, never the
    /// hull's drag.
    /// </summary>
    static ComponentDefinition Screw(string id, string name, int cells, float kg, int value, float pitch, float size = 1, float turn = 1) =>
        new($"madbeep-propeller-{id}")
        {
            Name = name, Kind = Propeller, Width = cells, Height = cells, Weight = kg, Value = value,
            Mesh = $"madbeep_propeller_{id.Replace('-', '_')}.mesh",
            Details = [.. Changed("Screw diameter", size), Detail("Pitched for", $"{pitch * 0.36f:0} km/h"), .. Changed("Turning", turn)],
            Apply = d => d.Hull is not { } hull ? d
                : d with { Hull = hull with { ScrewDiameter = HullScrew.Diameter(d) * size, ScrewPitch = pitch, TurnRate = hull.TurnRate * turn } },
        };

    /// <summary>
    /// A lifting rotor of <paramref name="radius"/>, its own mesh the one it is drawn turning with; the chassis' resistance times
    /// <paramref name="resistance"/>.
    /// </summary>
    static ComponentDefinition Blades(string id, string name, int width, float radius, float kg, int value, string mesh) =>
        new($"madbeep-rotor-{id}")
        {
            Name = name, Kind = Rotor, Width = width, Height = 2, Weight = kg, Value = value, Mesh = mesh,
            Details = [Detail("Rotor diameter", $"{2 * radius / 10:0.0} m")],
            Apply = d => d.Flight is not { } flight ? d : d with { Flight = flight with { RotorRadius = radius } },
        };

    /// <summary>
    /// Armour of <paramref name="size"/> cells a side: <paramref name="share"/> more of the vehicle's health, and a crash
    /// <paramref name="harder"/> m/s harder before it breaks the vehicle.
    /// </summary>
    static ComponentDefinition Plates(string id, string name, int size, float kg, float share, int value, float harder) => new($"madbeep-armour-{id}")
    {
        Name = name, Kind = Armour, Armour = true, Width = size, Height = size, Weight = kg, Value = value, Mesh = $"madbeep_armour_{id}.mesh",
        Details = [Detail("Health", Change(1 + share)), .. harder > 0 ? [Detail("Crash tolerance", $"+{harder * 3.6f:0} km/h")] : Array.Empty<ComponentDetail>()],
        Apply = d => d with { Health = d.Health * (1 + share), Crashes = d.Crashes with { BreakSpeed = d.Crashes.BreakSpeed + harder } },
    };
}
