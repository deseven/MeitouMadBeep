using System.Numerics;
using Meitou.Data.World;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What a ground vehicle runs on: sets of tyres (one item is the whole set) of five types in three sizes and the motorcycles' pairs,
/// suspensions, the motorcycles' forks, the AWD kit, the Hog's half-track, the full track and the MWP1's legs. A set of tyres brings its ground response, its
/// steering lock and its drag at speed; a suspension scales the travel a chassis gives its wheels (which is the off-road one's).
/// Every type shares one model, drawn at each vehicle's size (<see cref="MadBeepMod"/>'s <c>Shod</c>); the axles' meshes, the
/// lift, the springs' stiffness and what a suspension weighs there are each chassis' own (its slot's).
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

    /// <summary>
    /// The motorcycles' forks and rear springs, 4 by 3 cells.
    /// </summary>
    public static readonly ComponentDefinition
        StockForks = Springs("forks-stock", "Motorcycle stock forks", 4, 3, 15, 300, 0.6f),
        OffRoadForks = Springs("forks-offroad", "Motorcycle off-road forks", 4, 3, 20, 700, 1),
        LongForks = Springs("forks-long", "Motorcycle long-travel forks", 4, 3, 25, 1200, 1.4f, 1.6f);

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
        Name = "AWD kit", Kind = Drive, Width = 6, Height = 4, Weight = 45, Value = 1500, Mesh = "madbeep_drive_transfer.mesh",
        Details = [Detail("All wheels driven")],
        Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Driven = true })] },
    };

    /// <summary>
    /// A tracked vehicle's running gear, 12 by 20 cells: the Hog's bogies under the bed behind steering front wheels, or a full track, which steers
    /// by its sides' drive and turns on the spot, holds and climbs with its whole length, and is heavier and slower for it (the long
    /// belts' rolling, and a gearing that leaves the engine enough to turn it): a side-grade on purpose. The wheels and the belts
    /// of each are the chassis'.
    /// </summary>
    public static readonly ComponentDefinition
        HalfTrackBogies = new("madbeep-gear-halftrack")
        {
            Name = "Hog half-track", Kind = Gear, Width = 12, Height = 20, Weight = 1200, Value = 6000, Mesh = "madbeep_hog_halftrack.mesh",
        },
        FullTrack = new("madbeep-gear-fulltrack")
        {
            Name = "Full track", Kind = Gear, Width = 12, Height = 20, Weight = 1600, Value = 9000, Mesh = "madbeep_hog_fulltrack.mesh",
            Details = [Detail("Turns on the spot"), Detail("Rolling on dirt", Change(FullTrackRolling))],
            Apply = d => d with { Skid = new SkidSteering { TurnRate = 0.7f }, Ground = Rolled(d.Ground ?? GroundResponse.Default, FullTrackRolling) },
        };

    /// <summary>
    /// What the full track's long belts roll against, over the half-track's.
    /// </summary>
    const float FullTrackRolling = 1.3f;

    /// <summary>
    /// <paramref name="ground"/> rolling <paramref name="factor"/> times as hard on every ground.
    /// </summary>
    static GroundResponse Rolled(GroundResponse ground, float factor) =>
        new([.. Enumerable.Range(0, GroundResponse.Count).Select(t => ground[(GroundType)t] with { Rolling = ground[(GroundType)t].Rolling * factor })]);

    /// <summary>
    /// The MWP1's legs, 12 by 14 cells, the pair of them one part: the stock ones, which bend forward at the knee, and
    /// reverse-joint ones, which bend backward as a bird's. The same lengths, feet and weight; the reverse-joint ones are a side-grade on
    /// purpose: they stand more crouched, which leaves the legs a longer stride (so a higher pace for a stronger engine to reach), and
    /// a blow throws them off their balance sooner. Two sets of more legs, side-grades too, each heavier and bringing the frame that
    /// carries its hips: the six spider legs (six the owner's wish) stand splayed round the body and step in threes, the slowest and by
    /// far the hardest to knock over; the quadruped legs stand under it fore and aft and pace by sides, between the two in both. On them
    /// the body is held level. What each looks like and how its legs stand on the chassis is the chassis'.
    /// </summary>
    public static readonly ComponentDefinition
        ForwardLegs = new("madbeep-legs-forward")
        {
            Name = "MWP1 legs", Kind = Legs, Width = 12, Height = 14, Weight = 6000, Value = 20000, Mesh = "madbeep_mwp1_legs.mesh",
        },
        ReverseLegs = new("madbeep-legs-reverse")
        {
            Name = "MWP1 reverse-joint legs", Kind = Legs, Width = 12, Height = 14, Weight = 6000, Value = 20000,
            Mesh = "madbeep_mwp1_legs_reverse.mesh",
            Details = [Detail("Lower stance, longer stride"), .. Changed("Steadiness under blows", 1 / ForwardLegsKnock)],
            Apply = d => d with { Resistance = d.Resistance * ReverseLegsResistance },
        },
        SpiderLegs = new("madbeep-legs-spider")
        {
            Name = "MWP1 spider legs", Kind = Legs, Width = 12, Height = 14, Weight = 8000, Value = 26000,
            Mesh = "madbeep_mwp1_legs_spider.mesh",
            Details =
            [
                Detail("Six splayed legs, stepping in threes"), .. Changed("Steadiness under blows", SpiderLegsKnock / ForwardLegsKnock),
                .. Changed("Balance recovery", SpiderLegsRecovery),
            ],
        },
        QuadLegs = new("madbeep-legs-quad")
        {
            Name = "MWP1 quadruped legs", Kind = Legs, Width = 12, Height = 14, Weight = 7000, Value = 23000,
            Mesh = "madbeep_mwp1_legs_quad.mesh",
            Details = [Detail("Four legs under the body, pacing by sides"), .. Changed("Steadiness under blows", QuadLegsKnock / ForwardLegsKnock)],
            Apply = d => d with { Resistance = d.Resistance * QuadLegsResistance },
        };

    /// <summary>
    /// How a set of legs has the MWP1's weapon arms (<see cref="Mwp1Arm"/>) held (<see cref="ArmHold"/>), by its id: a narrow set lets
    /// them hang close to the body, a wide one holds them out over its knees. Each the least that keeps the arm clear of that set's legs
    /// standing and stepping over its whole arc (Mwp1ArmTests holds it, and that every set of legs is here).
    /// </summary>
    internal static readonly Dictionary<string, ArmHold> Mwp1ArmHeld = new()
    {
        [ForwardLegs.Id] = new(15, 15), [ReverseLegs.Id] = new(15, 15), [QuadLegs.Id] = new(15, 15), [SpiderLegs.Id] = new(90, 18, Out: 35, In: 10),
    };

    /// <summary>
    /// What a set of legs makes of the walker its chassis has on it (the chassis' slot calls this once it has put the legs on:
    /// a component's own function runs before its slot's, when there is no walker yet). On the spider legs it collapses where it stands
    /// instead of going over, on purpose: so low and wide, it only went over by rolling onto its back.
    /// </summary>
    internal static WalkerDefinition Tuned(ComponentDefinition legs, WalkerDefinition walker)
    {
        var made = legs.Id == ReverseLegs.Id ? walker with { Stand = walker.Stand * ReverseLegsStand, RunLift = 0.2f, RiseSeconds = 5 }
            : legs.Id == SpiderLegs.Id ? walker with
            {
                KnockSpeed = walker.KnockSpeed * SpiderLegsKnock, Recovery = walker.Recovery * SpiderLegsRecovery, Lean = walker.Lean * FourLegsLean,
                Collapses = true, RunLift = 0.05f, AnkleTilt = SpiderLegsAnkle * MathF.PI / 180, Dig = SpiderLegsDig, RiseSeconds = 3,
            }
            : legs.Id == QuadLegs.Id ? walker with
            {
                KnockSpeed = walker.KnockSpeed * QuadLegsKnock, Lean = walker.Lean * FourLegsLean, RunLift = 0.15f, Dig = QuadLegsDig, RiseSeconds = 4,
            }
            : walker with { KnockSpeed = walker.KnockSpeed * ForwardLegsKnock, RunLift = 0.18f, RiseSeconds = 5 };
        return (made with { Flight = LegsFlight(legs) }).Paced((LegsPace(legs) + PaceOver) / 0.36f);
    }

    /// <summary>
    /// What a pace is set over its figure (km/h), so that the window, which cuts the decimals off, shows the figure.
    /// </summary>
    const float PaceOver = 0.2f;

    /// <summary>
    /// The fastest each set of legs carries a walker (km/h), whatever its engine: the quadruped legs the fastest, the reverse-joint
    /// ones a middle, the stock ones slow and the spider legs the slowest. How soon it gets there is its engine's and its load's. These
    /// paces and the quick sets' resistance below are the owner's balance: don't retune them.
    /// </summary>
    static float LegsPace(ComponentDefinition legs) =>
        legs.Id == QuadLegs.Id ? 90 : legs.Id == ReverseLegs.Id ? 65 : legs.Id == SpiderLegs.Id ? 25 : 40;

    /// <summary>
    /// The share of a running step each set may have no foot on the ground, which is what lets its legs carry it at its pace. It doesn't
    /// leap that far: a running walker is off the ground for a moment only (the owner's wish). The spider legs always have feet down.
    /// </summary>
    static float LegsFlight(ComponentDefinition legs) =>
        legs.Id == QuadLegs.Id ? 0.68f : legs.Id == ReverseLegs.Id ? 0.58f : legs.Id == SpiderLegs.Id ? 0 : 0.48f;

    /// <summary>
    /// What the reverse-joint legs make of a walker's stand (art/build_mwp1.py has the MWP1's as STAND_REVERSE); what the quick
    /// sets leave of what walking costs it, so that its engine takes it to their pace; the stock legs' steadiness under blows.
    /// </summary>
    const float ReverseLegsStand = 0.96f, ReverseLegsResistance = 0.5f, QuadLegsResistance = 0.1f, ForwardLegsKnock = 1.2f;

    /// <summary>
    /// How much steeper ground the many-legged sets' feet hold on by digging into it (rise over run; a walker's default, the two-legged sets',
    /// is 0.2: 45 degrees of dirt), and how far the spider's ankles tilt (degrees). The owner's limits: the spider's claws hold on 60 degrees
    /// of dirt, the quadruped's hooves on 47, where its weight comes out from between its feet.
    /// </summary>
    const float SpiderLegsDig = 0.93f, QuadLegsDig = 0.26f, SpiderLegsAnkle = 45;

    /// <summary>
    /// What four legs make of the blow that knocks a walker over (the spider legs' also of how fast its balance comes back), and of
    /// how far it leans into its pull and its turns: legs fore and aft hold the body level.
    /// </summary>
    const float SpiderLegsKnock = 1.6f, SpiderLegsRecovery = 1.5f, QuadLegsKnock = 1.3f, FourLegsLean = 0.3f;

    static ComponentDefinition[] Running =>
    [
        AllTerrainTyres, OffRoadTyres, PaddleTyres, BalloonTyres, TrackUnits,
        MediumAllTerrainTyres, MediumOffRoadTyres, MediumPaddleTyres, MediumBalloonTyres,
        LargeAllTerrainTyres, LargeOffRoadTyres, LargePaddleTyres, LargeBalloonTyres,
        BikeAllTerrainTyres, BikeOffRoadTyres, BikePaddleTyres, StockForks, OffRoadForks, LongForks, StockSprings, OffRoadSprings, LongSprings,
        TransferCase, HalfTrackBogies, FullTrack, ForwardLegs, ReverseLegs, SpiderLegs, QuadLegs,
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

    /// <summary>
    /// A suspension: the wheels' travel times <paramref name="travel"/>, and their springs' natural frequency set when given (softer
    /// for a longer travel).
    /// </summary>
    static ComponentDefinition Springs(string id, string name, int width, int height, float kg, int value, float travel, float? frequency = null) =>
        new($"madbeep-suspension-{id}")
        {
            Name = name, Kind = Suspension, Width = width, Height = height, Weight = kg, Value = value, Mesh = $"madbeep_suspension_{id.Replace('-', '_')}.mesh",
            // Against the stock one's.
            Details = [.. Changed("Wheel travel", travel / 0.6f)],
            Apply = d => d with { Wheels = [.. d.Wheels.Select(w => w with { Travel = w.Travel * travel, Frequency = frequency ?? w.Frequency })] },
        };

    /// <summary>
    /// How much lower a motorcycle's wheels stand at rest on <paramref name="forks"/> than on the stock ones (units): what more of the travel, 2.5 on
    /// the off-road ones, a sprung wheel hangs down by (all of them rest at 0.4 of it).
    /// </summary>
    public static float ForkDrop(ComponentDefinition? forks) => forks?.Id == LongForks.Id ? 1.2f : forks?.Id == OffRoadForks.Id ? 0.6f : 0;

    /// <summary>
    /// A motorcycle's <paramref name="forks"/> as it has them: the fork's lower legs and the swing arm, two meshes modelled in place for the stock ones
    /// (<c>madbeep_&lt;vehicle&gt;_legs.mesh</c>, <c>_arm.mesh</c>), set down to the wheels by <see cref="ForkDrop"/>. The legs slide out of the fork and turn
    /// with it (<paramref name="steer"/>), the arm swings about its <paramref name="pivot"/>, <paramref name="reach"/> ahead of the rear axle. For a suspension
    /// slot that draws its parts and has no mount.
    /// </summary>
    public static ComponentDefinition OnForks(ComponentDefinition forks, string vehicle, PartMotion steer, Vector3 pivot, float reach)
    {
        float drop = ForkDrop(forks);
        var swing = Quaternion.CreateFromAxisAngle(Vector3.UnitX, -MathF.Asin(drop / reach));
        return forks with
        {
            Parts =
            [
                // A wheel goes straight down, a raked leg ahead as well: half of that at the axle and half in the fork shows at neither.
                new VehiclePart($"madbeep_{vehicle}_legs.mesh") { Offset = new Vector3(0, -drop, -drop * steer.Axis.Z / steer.Axis.Y / 2), Motion = steer },
                new VehiclePart($"madbeep_{vehicle}_arm.mesh") { Offset = pivot - Vector3.Transform(pivot, swing), Rotation = swing },
            ],
        };
    }
}

/// <summary>
/// How a set of legs holds the MWP1's weapon arms: how far out from the body the upper arm is raised at the shoulder (degrees from hanging
/// straight down), how long it is from the shoulder to the elbow (units), and how far the forearm then points down, out to its own side
/// and in across the front at most (degrees).
/// </summary>
internal readonly record struct ArmHold(float Raise, float Length, float Down = 75, float Out = 85, float In = 28);
