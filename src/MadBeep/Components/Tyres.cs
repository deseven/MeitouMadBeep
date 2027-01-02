using Meitou.Data.World;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The sets of tyres (one item is the whole set), of five types in three sizes, and the motorcycles' pairs. A set brings its ground response, its
/// steering lock and its drag at speed. Every type shares one model, drawn at each vehicle's size (<see cref="RunningGear.Shod"/>).
/// No road tyres on purpose: the game's ground has no use for them.
/// </summary>
static partial class Components
{
    /// <summary>
    /// A type of tyre: its ground response (its rolling on dirt is what it changes of the top speed: a tyre rolls, it doesn't change the
    /// body's air drag), its steering lock, its weight and price against all-terrain tyres of its size, its wheel's radius and
    /// width against the chassis' own wheel (the bare wheel its body is drawn round, no tyre's) and its model (null: a track unit).
    /// Each is tuned against all-terrain tyres, the stock and the plainest ones, which on purpose roll the easiest on dirt: every other
    /// type pays there for what it does better elsewhere.
    /// </summary>
    internal sealed record Tread(string Id, GroundResponse Ground, float Steer, float Weight, float Price, float Grow,
        float Widen, string? Mesh);

    /// <summary>
    /// A size of set: its footprint and what all-terrain tyres of it weigh and cost.
    /// </summary>
    internal sealed record TyreSize(string Id, int Width, int Height, float Weight, int Price);

    internal static readonly TyreSize SmallSet = new("small", 6, 6, 60, 600),
        MediumSet = new("medium", 8, 8, 300, 1500),
        LargeSet = new("large", 12, 12, 2500, 6000),
        BikeSet = new("bike", 4, 2, 12, 300);

    /// <summary>
    /// What the track units' running gear takes of the engine's power (kW: an engine that makes no more can't turn them). They come
    /// in the small size only, for the Geep and the Puma. The Geep's stock engine makes just this much and doesn't move on them: left
    /// that way on purpose.
    /// </summary>
    const float TrackLoss = 30;

    /// <summary>
    /// All-terrain tyres: a mild block tread, fair on roads and loose ground alike; the stock tyres, which the others are tuned against.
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
        new(0.046f, 0.88f),   // Dirt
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
        new(0.052f, 0.92f),   // Dirt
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
        new(0.056f, 0.82f),   // Dirt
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
        new(0.05f, 0.78f),   // Dirt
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
        new(0.06f, 1.05f),   // Dirt
    ]);

    internal static readonly Tread AllTerrainTread = new("allterrain", AllTerrain, 1, 1, 1, 1.03f, 1.05f, "madbeep_tyre_allterrain.mesh"),
        OffRoadTread = new("offroad", OffRoad, 0.9f, 1.6f, 2, 1.08f, 1.15f, "madbeep_tyre_offroad.mesh"),
        PaddleTread = new("paddle", Paddles, 1, 1.5f, 2, 1, 1.25f, "madbeep_tyre_paddle.mesh"),
        BalloonTread = new("balloon", Balloon, 0.8f, 2, 3, 1.25f, 1.7f, "madbeep_tyre_balloon.mesh"),
        TrackTread = new("tracks", TrackSoles, 0.8f, 5, 8, 1, 1, null);

    public static readonly ComponentDefinition
        AllTerrainTyres = Set(AllTerrainTread, SmallSet, "Small all-terrain tires"),
        OffRoadTyres = Set(OffRoadTread, SmallSet, "Small off-road tires"),
        PaddleTyres = Set(PaddleTread, SmallSet, "Small sand paddles"),
        BalloonTyres = Set(BalloonTread, SmallSet, "Small balloon tires"),
        TrackUnits = Set(TrackTread, SmallSet, "Small track units"),
        MediumAllTerrainTyres = Set(AllTerrainTread, MediumSet, "Medium all-terrain tires"),
        MediumOffRoadTyres = Set(OffRoadTread, MediumSet, "Medium off-road tires"),
        MediumPaddleTyres = Set(PaddleTread, MediumSet, "Medium sand paddles"),
        MediumBalloonTyres = Set(BalloonTread, MediumSet, "Medium balloon tires"),
        LargeAllTerrainTyres = Set(AllTerrainTread, LargeSet, "Large all-terrain tires"),
        LargeOffRoadTyres = Set(OffRoadTread, LargeSet, "Large off-road tires"),
        LargePaddleTyres = Set(PaddleTread, LargeSet, "Large sand paddles"),
        LargeBalloonTyres = Set(BalloonTread, LargeSet, "Large balloon tires"),
        BikeAllTerrainTyres = Set(AllTerrainTread, BikeSet, "Motorcycle all-terrain tires"),
        BikeOffRoadTyres = Set(OffRoadTread, BikeSet, "Motorcycle off-road tires"),
        BikePaddleTyres = Set(PaddleTread, BikeSet, "Motorcycle sand paddles");

    /// <summary>
    /// Every set of tyres with its type and size.
    /// </summary>
    static Dictionary<string, (Tread Tread, TyreSize Size)> Sets => field ??= [];

    /// <summary>
    /// The type and size of a set of tyres (null: not one of these).
    /// </summary>
    internal static (Tread Tread, TyreSize Size)? SetOf(ComponentDefinition tyres) => Sets.TryGetValue(tyres.Id, out var set) ? set : null;

    static ComponentDefinition[] TyreSets =>
    [
        AllTerrainTyres, OffRoadTyres, PaddleTyres, BalloonTyres, TrackUnits,
        MediumAllTerrainTyres, MediumOffRoadTyres, MediumPaddleTyres, MediumBalloonTyres,
        LargeAllTerrainTyres, LargeOffRoadTyres, LargePaddleTyres, LargeBalloonTyres,
        BikeAllTerrainTyres, BikeOffRoadTyres, BikePaddleTyres,
    ];

    /// <summary>
    /// A set of tyres of a type and a size: the type's ground response, the steering lock times its own, and track units' running gear taking its share of the engine's power (<see cref="TrackLoss"/>). Its tooltip gives what differs from
    /// all-terrain tyres.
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
                .. Changed("Steering lock", tread.Steer),
                .. loss > 0 ? [Detail("Engine power cost", watts: loss * 1000)] : Array.Empty<ComponentDetail>(),
            ],
            Apply = d => d with
            {
                Ground = tread.Ground,
                MaxSteer = d.MaxSteer * tread.Steer,
                Power = loss > 0 && d.Power.Source == PowerSource.Engine ? d.Power with { Watts = MathF.Max(1, d.Power.Watts - loss * 1000) } : d.Power,
            },
        };
    }

    /// <summary>
    /// A ground response's rows against all-terrain tyres': grip and rolling where they differ by 5% or more, the ground types in the
    /// groups a player tells apart (roads for concrete, wood and metal floors; dirt for dirt, grass and the flats; ash; shallow water).
    /// </summary>
    static IEnumerable<ComponentDetail> Versus(GroundResponse ground)
    {
        float Grip(GroundType type) => ground[type].Grip / AllTerrain[type].Grip;
        float Rolling(GroundType type) => ground[type].Rolling / AllTerrain[type].Rolling;
        return
        [
            .. Noted("Grip on roads", Grip(GroundType.Concrete)), .. Noted("Grip on dirt", Grip(GroundType.Dirt)),
            .. Noted("Grip on sand", Grip(GroundType.Sand)), .. Noted("Grip on ash", Grip(GroundType.Snow)),
            .. Noted("Grip in water", Grip(GroundType.Water)), .. Noted("Rolling on dirt", Rolling(GroundType.Dirt)),
            .. Noted("Rolling on roads", Rolling(GroundType.Concrete)),
            .. Noted("Rolling on sand", Rolling(GroundType.Sand)), .. Noted("Rolling on ash", Rolling(GroundType.Snow)),
            .. Noted("Rolling in water", Rolling(GroundType.Water)),
        ];
    }

    /// <summary>
    /// The row a factor gives when it changes its figure by 5% or more.
    /// </summary>
    static IEnumerable<ComponentDetail> Noted(string label, float factor) => MathF.Abs(factor - 1) < 0.05f ? [] : [Detail(label, Change(factor))];
}
