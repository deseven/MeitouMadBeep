using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What a ground vehicle runs on: sets of tyres (one item is the whole set) in three sizes, suspensions, the AWD kit, and the
/// Foxhound's and the Hog's own running gear. A set of tyres brings its ground response, its steering lock and what it costs in
/// speed; a suspension scales the travel a chassis gives its wheels (which is the off-road one's). Wheel meshes, radii and places,
/// the axles' meshes, the lift, the springs' stiffness and what a suspension weighs there are each chassis' own (its slot's).
/// </summary>
static partial class Components
{
    /// <summary>
    /// What a set of track units' running gear takes of the engine's power before any reaches the ground (kW): an engine that
    /// makes no more can't turn them at all.
    /// </summary>
    const float TrackLoss = 30;

    /// <summary>
    /// Off-road tyres: deep tread for loose ground (sand and ash hold far better, and they sink in less), a little less grip on roads.
    /// </summary>
    internal static readonly GroundResponse OffRoad = new(
    [
        new(0.06f, 0.75f),   // Sand
        new(0.05f, 0.8f),    // Grass
        new(0.025f, 0.9f),   // Concrete
        new(0.03f, 0.8f),    // Wood
        new(0.025f, 0.75f),  // Metal
        new(0.15f, 0.45f),   // Water
        new(0.06f, 0.75f),   // Mud
        new(0.06f, 0.65f),   // Snow (ash)
        new(0.04f, 0.85f),   // Dirt
    ]);

    /// <summary>
    /// Mud tyres: paddle lugs that dig into anything loose and hold on it far better than the off-road ones, at the price of rolling harder
    /// everywhere and squirming on hard floors.
    /// </summary>
    static readonly GroundResponse Mud = new(
    [
        new(0.07f, 0.88f),   // Sand
        new(0.06f, 0.9f),    // Grass
        new(0.04f, 0.85f),   // Concrete
        new(0.04f, 0.78f),   // Wood
        new(0.035f, 0.7f),   // Metal
        new(0.14f, 0.5f),    // Water
        new(0.07f, 0.9f),    // Mud
        new(0.07f, 0.78f),   // Snow (ash)
        new(0.05f, 0.95f),   // Dirt
    ]);

    /// <summary>
    /// Balloon tyres: low-pressure flotation tyres for a heavy hull, riding over sand and ash rather than through them.
    /// </summary>
    static readonly GroundResponse Balloon = new(
    [
        new(0.08f, 0.7f),    // Sand
        new(0.06f, 0.75f),   // Grass
        new(0.03f, 0.9f),    // Concrete
        new(0.03f, 0.8f),    // Wood
        new(0.025f, 0.75f),  // Metal
        new(0.12f, 0.45f),   // Water
        new(0.08f, 0.7f),    // Mud
        new(0.08f, 0.6f),    // Snow (ash)
        new(0.05f, 0.8f),    // Dirt
    ]);

    /// <summary>
    /// Tracks: a long sole with grousers holds on every ground as nothing on wheels does, and costs the most to turn.
    /// </summary>
    internal static readonly GroundResponse Tracked = new(
    [
        new(0.09f, 1.05f),   // Sand
        new(0.08f, 1.1f),    // Grass
        new(0.06f, 1.0f),    // Concrete
        new(0.06f, 0.9f),    // Wood
        new(0.05f, 0.8f),    // Metal
        new(0.14f, 0.6f),    // Water
        new(0.09f, 1.1f),    // Mud
        new(0.09f, 0.95f),   // Snow (ash)
        new(0.07f, 1.15f),   // Dirt
    ]);

    /// <summary>
    /// The Foxhound's pair, 4 by 2 cells.
    /// </summary>
    public static readonly ComponentDefinition
        BikeRoadTyres = Set("bike-road", "Foxhound road tires", 4, 2, 12, 300, "madbeep_foxhound_wheel.mesh"),
        KnobbyTyres = Set("bike-knobby", "Foxhound knobby tires", 4, 2, 18, 600, "madbeep_foxhound_wheel_knobby.mesh", OffRoad);

    /// <summary>
    /// Small wheels, a light car's four, 6 by 6 cells: road tyres; off-road ones; monster tyres of 0.6 m radius, which roll hard
    /// and are geared for the stock ones; balloon tyres of 0.4 m that ride over sand and ash; and a tracks kit, track units in the
    /// wheels' places, their soles 0.52 m under the hubs, which hold on anything, cost the most to turn and take
    /// <see cref="TrackLoss"/> of the engine's power. How each sits on a chassis is that chassis' (its tyres slot's).
    /// </summary>
    public static readonly ComponentDefinition
        RoadTyres = Set("road", "Small road tires", 6, 6, 60, 600, "madbeep_rat_wheel.mesh"),
        OffRoadTyres = Set("offroad", "Small off-road tires", 6, 6, 100, 1200, "madbeep_geep_wheel_offroad.mesh", OffRoad, steer: 0.85f),
        MonsterTyres = Set("monster", "Small monster tires", 6, 6, 240, 2500, "madbeep_geep_wheel_monster.mesh", Mud, steer: 0.75f, resistance: 2.2f),
        SmallBalloonTyres = Set("balloon-small", "Small balloon tires", 6, 6, 140, 2000, "madbeep_geep_wheel_balloon.mesh", Balloon, steer: 0.85f, resistance: 1.3f),
        TrackUnits = Set("tracks", "Tracks kit", 6, 6, 300, 5000, "madbeep_track_frame.mesh", Tracked, steer: 0.8f, resistance: 6, loss: TrackLoss);

    /// <summary>
    /// Medium wheels, a truck's six (twins behind), 8 by 8 cells.
    /// </summary>
    public static readonly ComponentDefinition
        TruckTyres = Set("truck", "Medium road tires", 8, 8, 300, 1500, "madbeep_mule_wheel.mesh"),
        OffRoadTruckTyres = Set("truck-offroad", "Medium off-road tires", 8, 8, 500, 3000, "madbeep_mule_wheel_offroad.mesh", OffRoad, steer: 0.85f);

    /// <summary>
    /// Large wheels, a land barge's ten, 12 by 12 cells: the balloon ones ride over sand and ash rather than through them.
    /// </summary>
    public static readonly ComponentDefinition
        BargeTyres = Set("barge", "Large road tires", 12, 12, 2500, 6000, "madbeep_dromedary_wheel.mesh"),
        OffRoadBargeTyres = Set("barge-offroad", "Large off-road tires", 12, 12, 2900, 8000, "madbeep_dromedary_wheel_offroad.mesh", OffRoad, steer: 0.9f),
        BalloonTyres = Set("balloon", "Large balloon tires", 12, 12, 3100, 10000, "madbeep_dromedary_wheel_balloon.mesh", Balloon, steer: 0.85f);

    /// <summary>
    /// The Foxhound's forks and rear springs, 4 by 3 cells.
    /// </summary>
    public static readonly ComponentDefinition
        StockForks = Springs("forks-stock", "Foxhound stock forks", 4, 3, 15, 300, 0.6f),
        OffRoadForks = Springs("forks-offroad", "Foxhound off-road forks", 4, 3, 20, 700, 1),
        LongForks = Springs("forks-long", "Foxhound long-travel forks", 4, 3, 25, 1200, 1.4f, 1.6f);

    /// <summary>
    /// The ground vehicles' suspensions, 8 by 5 cells: the stock one, the off-road one and the lifted one, each a step more
    /// travel. What one weighs on a chassis, how high it sets the body and how stiff its springs are is that chassis' (its
    /// suspension slot's, <see cref="MadBeepMod"/>'s <c>Sprung</c>).
    /// </summary>
    public static readonly ComponentDefinition
        StockSprings = Springs("stock", "Stock suspension", 8, 5, 60, 400, 0.6f),
        OffRoadSprings = Springs("offroad", "Off-road suspension", 8, 5, 90, 1500, 1),
        LongSprings = Springs("lifted", "Lifted suspension", 8, 5, 120, 3000, 1.4f);

    /// <summary>
    /// An AWD kit, 6 by 4 cells: a transfer case and the shafts that drive every wheel (without one, the wheels the chassis drives).
    /// </summary>
    public static readonly ComponentDefinition TransferCase = new("madbeep-drive-transfer")
    {
        Name = "AWD kit", Kind = Drive, Width = 6, Height = 4, Weight = 45, Value = 1500, Mesh = Cogs,
        Details = [Detail("All wheels driven")],
        Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Driven = true })] },
    };

    /// <summary>
    /// A half-track's running gear, 12 by 20 cells: bogies under the bed behind steering front wheels, or a full track, which steers
    /// by its sides' drive and turns on the spot, holds and climbs with its whole length, and is heavier and slower for it (the long
    /// belts' drag, and a gearing that leaves the engine enough to turn it): a side-grade on purpose. The wheels and the belts
    /// of each are the chassis'.
    /// </summary>
    public static readonly ComponentDefinition
        HalfTrackBogies = new("madbeep-gear-halftrack")
        {
            Name = "Hog half-track", Kind = Gear, Width = 12, Height = 20, Weight = 1200, Value = 6000, Mesh = "madbeep_hog_halftrack.mesh",
        },
        FullTrack = new("madbeep-gear-fulltrack")
        {
            Name = "Hog full track", Kind = Gear, Width = 12, Height = 20, Weight = 1600, Value = 9000, Mesh = "madbeep_hog_fulltrack.mesh",
            Details = [Detail("Turns on the spot"), Detail("Rolling resistance", Change(FullTrackResistance))],
            Apply = d => d with { Skid = new SkidSteering { TurnRate = 0.7f }, Resistance = d.Resistance * FullTrackResistance },
        };

    const float FullTrackResistance = 1.8f;

    static ComponentDefinition[] Running =>
    [
        BikeRoadTyres, KnobbyTyres, RoadTyres, OffRoadTyres, MonsterTyres, SmallBalloonTyres, TrackUnits, TruckTyres, OffRoadTruckTyres,
        BargeTyres, OffRoadBargeTyres, BalloonTyres, StockForks, OffRoadForks, LongForks, StockSprings, OffRoadSprings, LongSprings,
        TransferCase, HalfTrackBogies, FullTrack,
    ];

    /// <summary>
    /// A set of tyres: its ground response (null: the vehicle's own), the steering lock times <paramref name="steer"/> (heavier, wider
    /// tyres turn less far), the chassis' resistance times <paramref name="resistance"/> (what it costs in top speed) and
    /// <paramref name="loss"/> kW of the engine's power taken by its running gear.
    /// </summary>
    static ComponentDefinition Set(string id, string name, int width, int height, float kg, int value, string mesh, GroundResponse? ground = null,
        float steer = 1, float resistance = 1, float loss = 0) => new($"madbeep-tyres-{id}")
    {
        Name = name, Kind = Tyres, Width = width, Height = height, Weight = kg, Value = value, Mesh = mesh,
        Details =
        [
            .. Changed("Steering lock", steer), .. Changed("Rolling resistance", resistance),
            .. loss > 0 ? [Detail("Engine power cost", watts: loss * 1000)] : Array.Empty<ComponentDetail>(),
        ],
        Apply = d => d with
        {
            Ground = ground ?? d.Ground,
            MaxSteer = d.MaxSteer * steer,
            Resistance = d.Resistance * resistance,
            Power = loss > 0 && d.Power.Source == PowerSource.Engine ? d.Power with { Watts = MathF.Max(1, d.Power.Watts - loss * 1000) } : d.Power,
        },
    };

    /// <summary>
    /// A suspension: the wheels' travel times <paramref name="travel"/>, and their springs' natural frequency set when given (softer
    /// for a longer travel).
    /// </summary>
    static ComponentDefinition Springs(string id, string name, int width, int height, float kg, int value, float travel, float? frequency = null) =>
        new($"madbeep-suspension-{id}")
        {
            Name = name, Kind = Suspension, Width = width, Height = height, Weight = kg, Value = value, Mesh = Hydraulics,
            // Against the stock one's.
            Details = [.. Changed("Wheel travel", travel / 0.6f)],
            Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Travel = w.Travel * travel, Frequency = frequency ?? w.Frequency })] },
        };
}
