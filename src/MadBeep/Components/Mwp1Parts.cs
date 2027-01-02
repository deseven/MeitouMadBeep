using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The MWP1's own parts: its legs, the cargo box for a shoulder or its back and the weapon arm (its launcher has <see cref="Mwp1Launcher"/>'s file).
/// </summary>
static partial class Components
{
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
    /// What the reverse-joint legs make of a walker's stand (art/vehicles/mwp1/build.py has the MWP1's as STAND_REVERSE); what the quick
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

    static ComponentDefinition[] Mwp1Legs => [ForwardLegs, ReverseLegs, SpiderLegs, QuadLegs];

    /// <summary>
    /// What hangs on a walker's shoulder or back, 10 by 10 cells: a cargo box, or on a shoulder a weapon arm (<see cref="Mwp1Arm"/>).
    /// </summary>
    public static readonly ComponentDefinition
        Mwp1CargoPod = Kit(Pod, "cargo", "MWP1 cargo box", 10, 10, 300, 1500, "madbeep_mwp1_cargo.mesh", storage: new InventoryDefinition(20, 20) { Count = 2 });

    static readonly string[] ArmGunNames = ["Inner gun", "Outer gun"];

    const string ArmRefusesText = "A turret needs a mount of its own: only a gun fits on the arm.";

    /// <summary>
    /// The MWP1 arm's shoulder (its hinge's middle, the hinge along the body) from its slot's mount, its upper arm's length from there to
    /// the elbow as the stock legs hold it, and how far under the elbow the pod's trunnions stand (units): before the arm, which is made of
    /// them.
    /// </summary>
    internal static readonly Vector3 Mwp1ArmShoulder = new(4.5f, 8, 3);
    internal const float Mwp1ArmLength = 15, Mwp1ArmTrunnion = 9;

    /// <summary>
    /// The MWP1's weapon arm (art/vehicles/mwp1/build.py's ARM_* has these numbers), as it hangs on the left shoulder (the slot mirrors it on the
    /// right and holds it out as far as the legs fitted ask, <see cref="Mwp1ArmHeld"/>). A bulky armoured shoulder on the torso's upper flank
    /// with a hinge along the body, a thick upper arm from it down to the elbow that does not move as it aims (held out as the legs ask),
    /// and at the elbow a plain turret (the framework's carriage; the owner's decision: no arm kinematics in the framework): the forearm
    /// turns under the elbow on its ring and tilts in a yoke's
    /// trunnions under it, a level gun pod 0.97 m wide, 1.1 m tall and 2.6 m long out beside them, carried near its back, with its two
    /// guns side by side in its front, their barrels out through it, and their magazine along its outer side: its own two slots, each taking
    /// a gun (not one of the game's turrets, which stand only on a mount of their own). The pilot aims it (the driver's station) and its
    /// guns take their rounds from the vehicle's ammo store, to which the arm brings four crates' room (8 by 8, the most of any part); with
    /// no gun in it, it does nothing. It points from 75 degrees down to 60 up, 85 out to its own side and 28 across the front (the two arms'
    /// arcs overlap ahead), never behind it, as far as the legs let it. Its limits keep it clear of the torso, its armour, the other pods
    /// and the legs standing and stepping, and the pod of its own upper arm and elbow (Mwp1ArmTests). It turns and tilts at 1.2 rad/s: brisk, but
    /// seen to swing from one target to the next (at 2 it looked instant). Weighed as
    /// 1.2 t: the pod's welded plate round its guns and ammunition, the armoured upper arm and the shoulder.
    /// </summary>
    public static readonly ComponentDefinition Mwp1Arm = Kit(Pod, "arm", "MWP1 weapon arm", 10, 10, 1200, 6000, "madbeep_mwp1_arm.mesh") with
    {
        AmmoStore = new AmmoStoreDefinition(8, 8),
        Slots =
        [
            .. ArmGunNames.Select((name, i) => new SlotDefinition(MountId(i))
            {
                Name = name, Kind = Turret, Width = TurretWidth, Height = TurretHeight,
                Refuses = gun => gun.Weapon is { Building: not null } ? ArmRefusesText : null,
            }),
        ],
        Weapons =
        [
            new WeaponStationDefinition("arm", Vector3.Zero, 0)
            {
                Operator = WeaponOperator.Driver,
                Carriage = new CarriageDefinition
                {
                    Pivot = Mwp1ArmShoulder - new Vector3(0, Mwp1ArmLength, 0), Elbow = new Vector3(0, -Mwp1ArmTrunnion, 0),
                    Left = 28 * MathF.PI / 180, Right = 85 * MathF.PI / 180, Down = 75 * MathF.PI / 180, Up = 60 * MathF.PI / 180, TurnRate = 1.2f,
                    Turning = [new VehiclePart("madbeep_mwp1_yoke_left.mesh")],
                    Tilting = [new VehiclePart("madbeep_mwp1_forearm_left.mesh")],
                },
                // The guns side by side in the pod's front half, their trunnions 1.3 m ahead of the pod's: the receivers inside, the
                // barrels out through its front.
                Places = [new WeaponPlace(new Vector3(7.3f, 0, 13)) { Slot = MountId(0) }, new WeaponPlace(new Vector3(12, 0, 13)) { Slot = MountId(1) }],
            },
        ],
    };
}

/// <summary>
/// How a set of legs holds the MWP1's weapon arms: how far out from the body the upper arm is raised at the shoulder (degrees from hanging
/// straight down), how long it is from the shoulder to the elbow (units), and how far the forearm then points down, out to its own side
/// and in across the front at most (degrees).
/// </summary>
internal readonly record struct ArmHold(float Raise, float Length, float Down = 75, float Out = 85, float In = 28);
