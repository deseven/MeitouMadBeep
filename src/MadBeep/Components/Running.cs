using Meitou.Data.World;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What a ground vehicle runs on: sets of tyres (one item is the whole set) of six types in three sizes and the Foxhound's pairs,
/// suspensions, the AWD kit, and the Foxhound's and the Hog's own running gear. A set of tyres brings its ground response, its
/// steering lock and its drag at speed; a suspension scales the travel a chassis gives its wheels (which is the off-road one's).
/// Every type shares one model, drawn at each vehicle's size (<see cref="MadBeepMod"/>'s <c>Shod</c>); the axles' meshes, the
/// lift, the springs' stiffness and what a suspension weighs there are each chassis' own (its slot's).
/// </summary>
static partial class Components
{
    /// <summary>
    /// A type of tyre: its ground response, its drag at speed (times the chassis' <c>Resistance</c>: the one thing it changes of the
    /// top speed, every type rolling on dirt as road tyres do), its steering lock, its weight and price against road tyres of its
    /// size, its wheel's radius and width against the vehicle's road wheel and its model (null: a track unit). Each is tuned
    /// against road tyres, which are the stock ones.
    /// </summary>
    internal sealed record Tread(string Id, GroundResponse Ground, float Drag, float Steer, float Weight, float Price, float Grow,
        float Widen, string? Mesh);

    /// <summary>
    /// A size of set: its footprint and what road tyres of it weigh and cost.
    /// </summary>
    internal sealed record TyreSize(string Id, int Width, int Height, float Weight, int Price);

    internal static readonly TyreSize SmallSet = new("small", 6, 6, 60, 600),
        MediumSet = new("medium", 8, 8, 300, 1500),
        LargeSet = new("large", 12, 12, 2500, 6000),
        BikeSet = new("bike", 4, 2, 12, 300);

    /// <summary>
    /// What the track units' running gear takes of the engine's power (kW: an engine that makes no more can't turn them). They come
    /// in the small size only, for the Geep and the Puma.
    /// </summary>
    const float TrackLoss = 30;

    /// <summary>
    /// All-terrain tyres: a mild block tread, a little better on all loose ground and a little worse on roads.
    /// </summary>
    static readonly GroundResponse AllTerrain = new(
    [
        new(0.13f, 0.67f),   // Sand
        new(0.055f, 0.85f),  // Grass
        new(0.018f, 0.95f),  // Concrete
        new(0.022f, 0.81f),  // Wood
        new(0.018f, 0.76f),  // Metal
        new(0.14f, 0.44f),   // Water
        new(0.07f, 0.75f),   // Mud
        new(0.07f, 0.58f),   // Snow (ash)
        new(0.04f, 0.88f),   // Dirt
    ]);

    /// <summary>
    /// Off-road tyres: deep lugs for loose ground (sand and ash hold far better, and they sink in less), less grip on roads.
    /// </summary>
    static readonly GroundResponse OffRoad = new(
    [
        new(0.10f, 0.78f),   // Sand
        new(0.05f, 0.86f),   // Grass
        new(0.022f, 0.88f),  // Concrete
        new(0.026f, 0.75f),  // Wood
        new(0.022f, 0.7f),   // Metal
        new(0.14f, 0.46f),   // Water
        new(0.065f, 0.78f),  // Mud
        new(0.06f, 0.72f),   // Snow (ash)
        new(0.04f, 0.92f),   // Dirt
    ]);

    /// <summary>
    /// Sand paddles: they scoop through sand like nothing else and roll far easier there, and slip on hard floors.
    /// </summary>
    static readonly GroundResponse Paddles = new(
    [
        new(0.07f, 0.96f),   // Sand
        new(0.06f, 0.78f),   // Grass
        new(0.025f, 0.75f),  // Concrete
        new(0.03f, 0.64f),   // Wood
        new(0.025f, 0.6f),   // Metal
        new(0.13f, 0.48f),   // Water
        new(0.08f, 0.68f),   // Mud
        new(0.075f, 0.55f),  // Snow (ash)
        new(0.04f, 0.82f),   // Dirt
    ]);

    /// <summary>
    /// Balloon tyres: low-pressure flotation tyres that ride over shallow water, ash and soft sand rather than through them, and are
    /// poor on anything hard.
    /// </summary>
    static readonly GroundResponse Balloon = new(
    [
        new(0.09f, 0.75f),   // Sand
        new(0.055f, 0.75f),  // Grass
        new(0.02f, 0.75f),   // Concrete
        new(0.025f, 0.64f),  // Wood
        new(0.02f, 0.6f),    // Metal
        new(0.075f, 0.64f),  // Water
        new(0.07f, 0.68f),   // Mud
        new(0.05f, 0.8f),    // Snow (ash)
        new(0.04f, 0.78f),   // Dirt
    ]);

    /// <summary>
    /// Track units: a sole with grousers holds on every ground better than any tyre but the paddles on sand.
    /// </summary>
    static readonly GroundResponse TrackSoles = new(
    [
        new(0.09f, 0.9f),    // Sand
        new(0.06f, 1.0f),    // Grass
        new(0.03f, 1.0f),    // Concrete
        new(0.035f, 0.9f),   // Wood
        new(0.03f, 0.82f),   // Metal
        new(0.12f, 0.66f),   // Water
        new(0.07f, 1.0f),    // Mud
        new(0.07f, 0.95f),   // Snow (ash)
        new(0.04f, 1.05f),   // Dirt
    ]);

    /// <summary>
    /// The Hog's tracks: a long sole that holds on every ground as nothing on wheels does, and costs the most to turn.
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

    internal static readonly Tread RoadTread = new("road", GroundResponse.Default, 1, 1, 1, 1, 1, 1, "madbeep_tyre_road.mesh"),
        AllTerrainTread = new("allterrain", AllTerrain, 1.4f, 1, 1.3f, 1.5f, 1.03f, 1.05f, "madbeep_tyre_allterrain.mesh"),
        OffRoadTread = new("offroad", OffRoad, 2.4f, 0.9f, 1.6f, 2, 1.08f, 1.15f, "madbeep_tyre_offroad.mesh"),
        PaddleTread = new("paddle", Paddles, 1.4f, 1, 1.5f, 2, 1, 1.25f, "madbeep_tyre_paddle.mesh"),
        BalloonTread = new("balloon", Balloon, 2.4f, 0.8f, 2, 3, 1.25f, 1.7f, "madbeep_tyre_balloon.mesh"),
        TrackTread = new("tracks", TrackSoles, 3.6f, 0.8f, 5, 8, 1, 1, null);

    public static readonly ComponentDefinition
        RoadTyres = Set(RoadTread, SmallSet, "Small road tires"),
        AllTerrainTyres = Set(AllTerrainTread, SmallSet, "Small all-terrain tires"),
        OffRoadTyres = Set(OffRoadTread, SmallSet, "Small off-road tires"),
        PaddleTyres = Set(PaddleTread, SmallSet, "Small sand paddles"),
        BalloonTyres = Set(BalloonTread, SmallSet, "Small balloon tires"),
        TrackUnits = Set(TrackTread, SmallSet, "Small track units"),
        MediumRoadTyres = Set(RoadTread, MediumSet, "Medium road tires"),
        MediumAllTerrainTyres = Set(AllTerrainTread, MediumSet, "Medium all-terrain tires"),
        MediumOffRoadTyres = Set(OffRoadTread, MediumSet, "Medium off-road tires"),
        MediumPaddleTyres = Set(PaddleTread, MediumSet, "Medium sand paddles"),
        MediumBalloonTyres = Set(BalloonTread, MediumSet, "Medium balloon tires"),
        LargeRoadTyres = Set(RoadTread, LargeSet, "Large road tires"),
        LargeAllTerrainTyres = Set(AllTerrainTread, LargeSet, "Large all-terrain tires"),
        LargeOffRoadTyres = Set(OffRoadTread, LargeSet, "Large off-road tires"),
        LargePaddleTyres = Set(PaddleTread, LargeSet, "Large sand paddles"),
        LargeBalloonTyres = Set(BalloonTread, LargeSet, "Large balloon tires"),
        BikeRoadTyres = Set(RoadTread, BikeSet, "Foxhound road tires"),
        BikeOffRoadTyres = Set(OffRoadTread, BikeSet, "Foxhound off-road tires"),
        BikePaddleTyres = Set(PaddleTread, BikeSet, "Foxhound sand paddles");

    /// <summary>
    /// Every set of tyres with its type and size.
    /// </summary>
    static Dictionary<string, (Tread Tread, TyreSize Size)> Sets => field ??= [];

    /// <summary>
    /// The type and size of a set of tyres (null: not one of these).
    /// </summary>
    internal static (Tread Tread, TyreSize Size)? SetOf(ComponentDefinition tyres) => Sets.TryGetValue(tyres.Id, out var set) ? set : null;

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
            Details = [Detail("Turns on the spot"), Detail("Drag at speed", Change(FullTrackResistance))],
            Apply = d => d with { Skid = new SkidSteering { TurnRate = 0.7f }, Resistance = d.Resistance * FullTrackResistance },
        };

    const float FullTrackResistance = 1.8f;

    static ComponentDefinition[] Running =>
    [
        RoadTyres, AllTerrainTyres, OffRoadTyres, PaddleTyres, BalloonTyres, TrackUnits,
        MediumRoadTyres, MediumAllTerrainTyres, MediumOffRoadTyres, MediumPaddleTyres, MediumBalloonTyres,
        LargeRoadTyres, LargeAllTerrainTyres, LargeOffRoadTyres, LargePaddleTyres, LargeBalloonTyres,
        BikeRoadTyres, BikeOffRoadTyres, BikePaddleTyres, StockForks, OffRoadForks, LongForks, StockSprings, OffRoadSprings, LongSprings,
        TransferCase, HalfTrackBogies, FullTrack,
    ];

    /// <summary>
    /// A set of tyres of a type and a size: the type's ground response, the steering lock and the chassis' resistance times its
    /// own, and track units' running gear taking its share of the engine's power (<see cref="TrackLoss"/>). Its tooltip gives what differs from road
    /// tyres.
    /// </summary>
    static ComponentDefinition Set(Tread tread, TyreSize size, string name)
    {
        string id = size == BikeSet ? $"madbeep-tyres-bike-{tread.Id}" : $"madbeep-tyres-{tread.Id}-{size.Id}";
        float loss = tread.Mesh is null ? TrackLoss : 0;
        Sets[id] = (tread, size);
        return new ComponentDefinition(id)
        {
            Name = name, Kind = Tyres, Width = size.Width, Height = size.Height, Weight = size.Weight * tread.Weight,
            Value = (int)MathF.Round(size.Price * tread.Price / 100) * 100, Mesh = tread.Mesh is null ? "madbeep_tyre_track_item.mesh" : $"madbeep_tyre_{tread.Id}_item.mesh",
            Details =
            [
                .. tread.Mesh is null ? [Detail("Better grip on all terrain")] : Versus(tread.Ground).ToArray(),
                .. Changed("Drag at speed", tread.Drag), .. Changed("Steering lock", tread.Steer),
                .. loss > 0 ? [Detail("Engine power cost", watts: loss * 1000)] : Array.Empty<ComponentDetail>(),
            ],
            Apply = d => d with
            {
                Ground = tread.Ground,
                MaxSteer = d.MaxSteer * tread.Steer,
                Resistance = d.Resistance * tread.Drag,
                Power = loss > 0 && d.Power.Source == PowerSource.Engine ? d.Power with { Watts = MathF.Max(1, d.Power.Watts - loss * 1000) } : d.Power,
            },
        };
    }

    /// <summary>
    /// A ground response's rows against road tyres': grip and rolling where they differ by 5% or more, the ground types in the
    /// groups a player tells apart (roads for concrete, wood and metal floors; dirt for dirt, grass and the flats; ash; shallow water).
    /// </summary>
    static IEnumerable<ComponentDetail> Versus(GroundResponse ground)
    {
        var road = GroundResponse.Default;
        float Grip(GroundType type) => ground[type].Grip / road[type].Grip;
        float Rolling(GroundType type) => ground[type].Rolling / road[type].Rolling;
        return
        [
            .. Noted("Grip on roads", Grip(GroundType.Concrete)), .. Noted("Grip on dirt", Grip(GroundType.Dirt)),
            .. Noted("Grip on sand", Grip(GroundType.Sand)), .. Noted("Grip on ash", Grip(GroundType.Snow)),
            .. Noted("Grip in water", Grip(GroundType.Water)), .. Noted("Rolling on roads", Rolling(GroundType.Concrete)),
            .. Noted("Rolling on sand", Rolling(GroundType.Sand)), .. Noted("Rolling on ash", Rolling(GroundType.Snow)),
            .. Noted("Rolling in water", Rolling(GroundType.Water)),
        ];
    }

    /// <summary>
    /// The row a factor gives when it changes its figure by 5% or more.
    /// </summary>
    static IEnumerable<ComponentDetail> Noted(string label, float factor) => MathF.Abs(factor - 1) < 0.05f ? [] : [Detail(label, Change(factor))];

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
