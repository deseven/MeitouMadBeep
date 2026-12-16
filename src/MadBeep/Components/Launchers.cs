using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// The MWP1's rocket launcher: a pod for its back with a weapon station of its own that the pilot works, a box of twenty tubes on a turntable
/// lobbing short-range rockets into crowds (the mod's own weapon, <see cref="SalvoLauncher"/>), put away into its frame under a hatch to reload
/// one tube at a time from the vehicle's ammo store, which takes the rockets' crates (<see cref="RocketCrateId"/>, <see cref="AmmoItems"/>).
/// </summary>
static partial class Components
{
    /// <summary>
    /// The rockets' crate, an item of the mod's own (<see cref="AddAmmoRecords"/>): ten rockets, a tube loaded with one a charge (half a
    /// salvo).
    /// </summary>
    public const string RocketCrateId = "madbeep-ammo-rockets";
    public const int CrateRockets = 10;
    const string RocketCrateName = "Rocket crate [80mm]";
    const string RocketCrateText = "A long wooden crate of ten short-range 80mm rockets in racks, scavenged and refilled by hand: too heavy to carry far. Kept in a vehicle's ammo store, its rocket launcher loads one a tube.";

    /// <summary>
    /// A rocket in flight (art/build_guns.py's madbeep_rocket.mesh: 80 mm across, 1 m long, its origin its middle) trailing its smoke
    /// (mod/madbeep_rocket.pu), lobbed on the framework's short artillery arc (leaving at 0.8 rad, 15 m/s²: 2 s to 30 m, 4.5 s to 150 m) and
    /// bursting as the framework's warhead (<see cref="ShellDefinition.Warhead"/>: lethal within 1 m, knocking down to 3 m). A short-range
    /// rocket of 8 kg: an 80 mm S-8 is 11 kg and 1.6 m long for a range of kilometres, this one carries a motor for 150 m and a smaller
    /// warhead.
    /// </summary>
    public static readonly ShellDefinition Rocket = new("madbeep_rocket")
    {
        Parts = [new VehiclePart("madbeep_rocket.mesh")],
        Trail = "madbeep_rocket_smoke",
        TrailFrom = new Vector3(0, 0, -5),
    };

    /// <summary>
    /// The launcher's box of twenty tubes (art/build_guns.py's madbeep_launcher_tubes.mesh: four rows of five, 1.2 m long, its origin at its
    /// trunnions, 0.3 m from its back), their mouths 0.9 m ahead of the trunnions, in the order they fire: the outer columns first, each
    /// tube followed by the one diagonally opposite it, crossing from side to side and from the outer rows to the inner, so the box's
    /// recoil stays even.
    /// </summary>
    static readonly Vector3[] TubeMouths =
    [
        .. new (float X, float Y)[]
        {
            (-2.4f, 1.65f), (2.4f, -1.65f), (2.4f, 1.65f), (-2.4f, -1.65f), (-2.4f, 0.55f), (2.4f, -0.55f), (2.4f, 0.55f), (-2.4f, -0.55f),
            (-1.2f, 1.65f), (1.2f, -1.65f), (1.2f, 1.65f), (-1.2f, -1.65f), (-1.2f, 0.55f), (1.2f, -0.55f), (1.2f, 0.55f), (-1.2f, -0.55f),
            (0, 1.65f), (0, -1.65f), (0, 0.55f), (0, -0.55f),
        }.Select(t => new Vector3(t.X, t.Y, 9.1f)),
    ];

    /// <summary>
    /// The launcher: <see cref="SalvoDefinition"/>'s defaults but for its twenty tubes and putting itself away, which are what the MWP1's launcher is meant
    /// to be: twenty tubes rippled off one every four ticks (2.5 s a salvo), fired only between 30 and 150 m, only at three hostiles or more within the burst's
    /// reach and with none of its own side there, the salvo spreading with range (half within 1.3 m at 30 m, 6.7 m at 150 m). Its turntable
    /// turns all round at 1 rad/s and its box tilts from level up to 1 rad (57 degrees), past the rockets' launch at 0.8. Spent, it goes
    /// down into its frame (<see cref="StowSeconds"/>: it turns ahead and tilts straight up, sinks into the well and the hatch shuts over it),
    /// loads each tube in 2 s from the ammo store in there (40 s for all twenty) and comes out again armed: 48 s from the last rocket to the
    /// next salvo. It also
    /// stays down while nothing is near enough to shoot at (<see cref="StowIdle"/> without a target or a hostile within its range and a fifth). The
    /// turntable's motor, the lift and the loader draw 2 units of electricity.
    /// </summary>
    public static readonly WeaponDefinition RocketLauncher =
        SalvoLauncher.Of(new SalvoDefinition(Rocket) { Tubes = 20, MinTargets = 6, Ammo = [RocketCrateId], Mouths = TubeMouths, StowSeconds = StowSeconds, StowIdle = StowIdle }) with
        {
            Draw = 2,
            Parts = [new VehiclePart("madbeep_launcher_tubes.mesh")],
            Muzzle = new Vector3(0, 0, 9.1f),
            // The turntable on the pod's deck, the yoke's trunnions 0.47 m over it: high enough for the tall box's back to clear the
            // turntable at every tilt up to straight up (art/build_guns.py's LAUNCHER_ELBOW).
            Carriage = new CarriageDefinition
            {
                Elbow = new Vector3(0, 4.7f, 0), Down = 0, Up = 1, TurnRate = 1,
                Turning = [new VehiclePart("madbeep_launcher_turret.mesh")],
            },
            Sound = new ShotSoundDefinition { Kind = ShotKind.Rocket, Calibre = 0.8f },
            Flash = "madbeep_rocket_launch", FlashSeconds = 1,
            Mechanism = new MechanismSoundDefinition(),
            // Drawn only: each rocket jolts the box and pushes the vehicle's body down and back a little, a full ripple a bump of some
            // 10 cm and 1.5 degrees.
            Recoil = new RecoilDefinition { Kick = 0.01f, KickSeconds = 0.05f, Push = 0.35f, Tip = 0.008f, BodySeconds = 0.15f },
            Pose = new LauncherStow
            {
                Depth = StowDepth,
                Doors = [HatchLeaf(1), HatchLeaf(-1)],
            },
        };

    /// <summary>
    /// The seconds the launcher takes to go down into its frame, or to come out of it.
    /// </summary>
    public const float StowSeconds = 4;

    /// <summary>
    /// The seconds with nothing hostile about after which the launcher goes down: long enough to stay at the ready through a fight.
    /// </summary>
    public const float StowIdle = 15;

    /// <summary>
    /// How far the launcher sinks into the frame's well (art/build_guns.py's LAUNCHER_DEPTH): the tube box standing straight up on the
    /// turntable reaches 1.375 m over the deck, so sunk its top stands 3.5 cm under the deck and the shut hatch, and the lift's table 2 cm
    /// over the well's floor.
    /// </summary>
    public const float StowDepth = 14.1f;

    /// <summary>
    /// Where a hatch leaf's hinge lies from the turntable (art/build_guns.py's LAUNCHER_HINGE): at the deck's edge on its side, along z. A
    /// property: <see cref="RocketLauncher"/> is made before the fields declared after it.
    /// </summary>
    static Vector3 HatchHinge => new(6, 0.185f, 0);

    /// <summary>
    /// A leaf of the hatch over the well (<paramref name="side"/> 1 the left one, over +x; art/build_guns.py's madbeep_launcher_hatch_*.mesh,
    /// its origin on its hinge): open it has turned up, over and down three quarters of a turn to hang beside the frame's side, out of the
    /// tube box's way at every turn and tilt.
    /// </summary>
    static HatchDoor HatchLeaf(int side)
    {
        var hinge = HatchHinge with { X = side * HatchHinge.X };
        string mesh = side > 0 ? "madbeep_launcher_hatch_left.mesh" : "madbeep_launcher_hatch_right.mesh";
        return new HatchDoor(new VehiclePart(mesh) { Offset = hinge }, hinge, new Vector3(0, 0, -side), 1.5f * MathF.PI);
    }

    /// <summary>
    /// Where the launcher's turntable stands in the back pod's mount space (x across, y up, z ahead: the pod hangs behind the torso): 0.75 m
    /// behind the joint and on the frame's deck 0.86 m over it, a little over the roof's rear, so that its sweep (under 1 m round the
    /// turntable) clears the exhaust stacks over the back of the roof, and the arms at the torso's sides by far.
    /// </summary>
    static readonly Vector3 LauncherTurntable = new(0, 8.6f, -7.5f);

    /// <summary>
    /// The launcher pod's physics box in the pod's own frame (u out from the body, v up, w along it; centre and size): the frame behind the
    /// joint, from its floor 0.67 m under the joint to the top of the tube box over the deck at rest (the open hatch's leaves hang 0.06 m
    /// outside it, drawn only).
    /// </summary>
    internal static readonly (Vector3 Centre, Vector3 Size) LauncherBox = (new Vector3(6.25f, 4.55f, 0), new Vector3(12.5f, 22.5f, 11));

    /// <summary>
    /// The MWP1's rocket launcher, for its back only (art/build_guns.py's madbeep_mwp1_launcher.mesh, its origin at the back slot's mount): a
    /// closed armoured box bolted to the back joint, 1.25 m deep, 1.1 m wide and 1.5 m tall, racks of rockets in its corners round the well under its
    /// deck, and in the deck's opening the turntable with the tube box and the loader on the lift's table, which takes them down into the
    /// well under a hatch of two leaves to load. The pilot works it (the driver's station), and it brings room for three crates of rockets
    /// to the ammo store (8 by 12: thirty rockets, a full reload and half another, beside the twenty in the tubes). Weighed as 850 kg empty:
    /// the box of twenty tubes 250, the turntable, its yoke and its drive 200, the loader, its lift and its racks 250, the frame and its
    /// hatch 150 (the ten-tube launcher's 600 with what the bigger box, its taller yoke and the deeper well add).
    /// </summary>
    public static readonly ComponentDefinition Mwp1Launcher = new("madbeep-pod-launcher")
    {
        Name = "MWP1 rocket launcher", Kind = Pod, Width = 10, Height = 10, Weight = 850, Value = 16000, Mesh = "madbeep_pod_launcher.mesh",
        Parts = [new VehiclePart("madbeep_mwp1_launcher.mesh")],
        AmmoStore = new AmmoStoreDefinition(8, 12),
        Weapons =
        [
            new WeaponStationDefinition("launcher", LauncherTurntable, 0)
            {
                Name = "Rocket launcher", Operator = WeaponOperator.Driver, Places = [new WeaponPlace(Vector3.Zero) { Weapon = RocketLauncher }],
            },
        ],
    };

    static ComponentDefinition[] Launchers => [Mwp1Launcher];
}

/// <summary>
/// How the launcher is drawn on its way down into its frame and out of it (the framework's <see cref="IWeaponPose"/>, by how far the
/// launcher is away, 0 out to 1: <see cref="SalvoDefinition.StowSeconds"/>): first its carriage turns to straight ahead and tilts straight up, then all of it that
/// moves sinks <see cref="Depth"/> into the well, then the <see cref="Doors"/> shut over it; coming out is the same backwards.
/// </summary>
sealed record LauncherStow : IWeaponPose
{
    public float Depth { get; init; }
    public IReadOnlyList<HatchDoor> Doors { get; init; } = [];

    /// <summary>
    /// The shares of the way at which the carriage stands upright and at which it is down.
    /// </summary>
    const float Upright = 0.4f, Down = 0.8f;

    /// <summary>
    /// How far each of the three moves has got (0 to 1, eased) at <paramref name="away"/>.
    /// </summary>
    public static (float Upright, float Sunk, float Shut) Phases(float away) =>
        (Ease(away / Upright), Ease((away - Upright) / (Down - Upright)), Ease((away - Down) / (1 - Down)));

    static float Ease(float t)
    {
        t = Math.Clamp(t, 0, 1);
        return t * t * (3 - 2 * t);
    }

    public void Apply(ref WeaponPosing posing)
    {
        var (upright, sunk, shut) = Phases(posing.Value);
        posing.Yaw = MathF.IEEERemainder(posing.Yaw, MathF.Tau) * (1 - upright);
        posing.Pitch = float.Lerp(posing.Pitch, MathF.PI / 2, upright);
        posing.Moving = Matrix4x4.CreateTranslation(0, -Depth * sunk, 0);
        foreach (var door in Doors) posing.Draw(door.Part with { Offset = default }, door.Placed(1 - shut));
    }
}

/// <summary>
/// A leaf of a hatch: <paramref name="Part"/> in the station's space as it lies shut, turned <paramref name="Open"/> radians about
/// <paramref name="Axis"/> through <paramref name="Hinge"/> when open.
/// </summary>
sealed record HatchDoor(VehiclePart Part, Vector3 Hinge, Vector3 Axis, float Open)
{
    /// <summary>
    /// Where the leaf is in the station's space, <paramref name="open"/> 0 shut to 1 open.
    /// </summary>
    public Matrix4x4 Placed(float open) =>
        Matrix4x4.CreateTranslation(Part.Offset - Hinge) * Matrix4x4.CreateFromAxisAngle(Vector3.Normalize(Axis), Open * open) * Matrix4x4.CreateTranslation(Hinge);
}
