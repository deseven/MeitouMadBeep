using System.Numerics;
using Meitou.Data.World;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What else a ground vehicle runs on: suspensions, the motorcycles' forks, the AWD kit, the Hog's half-track and the full track. A suspension
/// scales the travel a chassis gives its wheels (which is the off-road one's); the axles' meshes, the lift, the springs' stiffness and what a
/// suspension weighs there are each chassis' own (its slot's, <see cref="RunningGear.Sprung"/>).
/// </summary>
static partial class Components
{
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
    /// suspension slot's, <see cref="RunningGear.Sprung"/>).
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

    /// <summary>
    /// <paramref name="ground"/> rolling <paramref name="factor"/> times as hard on every ground.
    /// </summary>
    static GroundResponse Rolled(GroundResponse ground, float factor) =>
        new([.. Enumerable.Range(0, GroundResponse.Count).Select(t => ground[(GroundType)t] with { Rolling = ground[(GroundType)t].Rolling * factor })]);

    static ComponentDefinition[] Running =>
    [
        StockForks, OffRoadForks, LongForks, StockSprings, OffRoadSprings, LongSprings, TransferCase, HalfTrackBogies, FullTrack,
    ];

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
