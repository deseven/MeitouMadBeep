using System.Numerics;
using VehicleFramework.Vehicles;

namespace MadBeep;

/// <summary>
/// What hangs on the MWP1's shoulders and back: its pod slots, and the weapon arm as the legs fitted have it held.
/// </summary>
static class Mwp1Pods
{
    /// <summary>
    /// Where a pod hangs on the MWP1 (art/vehicles/mwp1/build.py's POD_MOUNTS): its mount (the outer face of its joint) and the pod's own frame
    /// there, <paramref name="Out"/> from the body and <paramref name="Along"/> it (ahead on the shoulders, toward +x on the back), so that
    /// one pod is mirrored on the right and turned on the back.
    /// </summary>
    internal readonly record struct PodPlace(Vector3 Mount, Vector3 Out, Vector3 Along)
    {
        /// <summary>
        /// A point of the pod (u out, v up, w along) in the mount's space.
        /// </summary>
        public Vector3 At(float u, float v, float w) => Out * u + Vector3.UnitY * v + Along * w;

        /// <summary>
        /// A way of the pod (<paramref name="turn"/> radians from out toward +w) as a yaw of the vehicle's.
        /// </summary>
        public float Yaw(float turn)
        {
            var way = At(MathF.Cos(turn), 0, MathF.Sin(turn));
            return MathF.Atan2(way.X, way.Z);
        }
    }

    /// <summary>
    /// A pod slot of the MWP1 at <paramref name="place"/> (<paramref name="id"/> names its meshes, art/vehicles/mwp1/build.py), taking a cargo box
    /// and, on a shoulder (<paramref name="arm"/>: the station's name there), a weapon arm, on the back a rocket launcher
    /// (<see cref="Components.Mwp1Launcher"/>, drawn as it is); empty, the joint's cap is held shut by a bar across it. A cargo box's
    /// grids are added to those the other boxes already give (the framework takes one component's storage only). Each brings a box of its
    /// own, the cargo box's, or the arm its two as it stands at rest, held as the legs installed beside it ask (<see cref="HeldArm"/>): its
    /// shoulder with the upper arm out to the elbow, and its gun pod with the yoke under the elbow.
    /// </summary>
    internal static SlotDefinition Pod(string id, PodPlace place, string? arm, Vector2 point, Vector2 box)
    {
        Vector3 Sized(Vector3 size) => Vector3.Abs(place.At(size.X, size.Y, size.Z));
        return new SlotDefinition(id)
        {
            Kind = Components.Pod, Width = 10, Height = 10, Mount = place.Mount, Point = point, Box = box,
            Refuses = arm is null ? Not(Components.Mwp1Arm) : Not(Components.Mwp1Launcher),
            Empty = d => d with
            {
                Parts =
                [
                    .. d.Parts,
                    new VehiclePart("madbeep_mwp1_joint_cover.mesh")
                    {
                        Offset = place.Mount, Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitY, MathF.Atan2(-place.Out.Z, place.Out.X)),
                    },
                ],
            },
            Adapt = pod => arm is not null && pod.Id == Components.Mwp1Arm.Id
                ? pod
                : Fitted((Components.Mwp1CargoPod, [new($"madbeep_mwp1_cargo_{id}.mesh")], null))(pod) with { Inventory = null },
            AdaptBeside = arm is null ? null : (pod, installed) => pod.Id == Components.Mwp1Arm.Id
                ? HeldArm(pod, id, place, arm, ArmHeld(installed.GetValueOrDefault("legs")),
                    p => installed.ContainsKey(SlotDefinition.FittedId(id, p.Slot!)))
                : pod,
            Fit = (d, pod) =>
            {
                bool cargo = pod.Id == Components.Mwp1CargoPod.Id;
                BodyBox Box(Vector3 centre, Vector3 size) => new(place.Mount + place.At(centre.X, centre.Y, centre.Z), Sized(size));
                var made = d with
                {
                    Boxes =
                    [
                        .. d.Boxes,
                        .. cargo
                            ? [Box(new(5.4f, -0.2f, 0), new(9.8f, 14.2f, 19))]
                            : pod.Id == Components.Mwp1Launcher.Id ? [Box(Components.LauncherBox.Centre, Components.LauncherBox.Size)]
                            : (BodyBox[])[.. ArmBoxes(pod).Select(b => Box((b.Low + b.High) / 2, b.High - b.Low))],
                    ],
                };
                return cargo && Components.Mwp1CargoPod.Inventory is { } grid
                    ? made with { Inventory = d.Inventory is { } held && held with { Count = grid.Count } == grid ? held with { Count = held.Count + grid.Count } : grid }
                    : made;
            },
        };
    }

    /// <summary>
    /// How the legs in the legs' slot hold the weapon arms (<see cref="Components.Mwp1ArmHeld"/>; with no legs, as the stock ones).
    /// </summary>
    static ArmHold ArmHeld(ComponentDefinition? legs) =>
        Components.Mwp1ArmHeld.GetValueOrDefault((legs ?? Components.ForwardLegs).Id, Components.Mwp1ArmHeld[Components.ForwardLegs.Id]);

    /// <summary>
    /// The weapon arm on a shoulder (<see cref="Components.Mwp1Arm"/>, made for the left one) as the legs hold it (<paramref name="held"/>):
    /// its shoulder with the upper arm raised out from hanging straight down by that angle and as long as they have it, both fixed (the
    /// upper arm's mesh, one a length, turned out to it), the elbow at its end and the turret there (its pivot the elbow), pointing as far
    /// as they let it. On the right everything mirrored across, so that both turn out to their own side and across the front alike. A port
    /// with no gun in it (<paramref name="gun"/>) is plugged.
    /// </summary>
    static ComponentDefinition HeldArm(ComponentDefinition arm, string id, PodPlace place, string name, ArmHold held, Func<WeaponPlace, bool> gun)
    {
        float side = place.Out.X, raise = held.Raise * MathF.PI / 180;
        Vector3 Across(Vector3 v) => v with { X = side * v.X };
        const float degrees = MathF.PI / 180;
        var station = arm.Weapons[0];
        var carriage = station.Carriage!;
        var elbow = ArmElbow(held);
        float outward = MathF.Min(carriage.Right, held.Out * degrees), inward = MathF.Min(carriage.Left, held.In * degrees);
        return arm with
        {
            Parts =
            [
                new VehiclePart($"madbeep_mwp1_arm_{id}.mesh"),
                new VehiclePart(UpperArm(held.Length)) { Offset = Across(Components.Mwp1ArmShoulder), Rotation = Quaternion.CreateFromAxisAngle(Vector3.UnitZ, side * raise) },
                new VehiclePart("madbeep_mwp1_elbow.mesh") { Offset = Across(elbow) },
            ],
            Weapons =
            [
                station with
                {
                    Name = name,
                    Carriage = carriage with
                    {
                        Pivot = Across(elbow), Down = MathF.Min(carriage.Down, held.Down * degrees),
                        Left = side > 0 ? inward : outward, Right = side > 0 ? outward : inward,
                        Turning = [new VehiclePart($"madbeep_mwp1_yoke_{id}.mesh")],
                        Tilting =
                        [
                            new VehiclePart($"madbeep_mwp1_forearm_{id}.mesh"),
                            .. station.Places.Where(p => !gun(p)).Select(p => new VehiclePart("madbeep_mwp1_port_cover.mesh") { Offset = Across(p.Position) }),
                        ],
                    },
                    Places = [.. station.Places.Select(p => p with { Position = Across(p.Position) })],
                },
            ],
        };
    }

    /// <summary>
    /// The elbow of the left arm held as <paramref name="held"/> has it, from the slot's mount.
    /// </summary>
    internal static Vector3 ArmElbow(ArmHold held)
    {
        float raise = held.Raise * MathF.PI / 180;
        return Components.Mwp1ArmShoulder + new Vector3(MathF.Sin(raise), -MathF.Cos(raise), 0) * held.Length;
    }

    /// <summary>
    /// The upper arm from the shoulder down to the elbow, <paramref name="length"/> units long: a mesh for each length the legs hold the
    /// arm at (art/vehicles/mwp1/build.py's ARM_HOLDS).
    /// </summary>
    internal static string UpperArm(float length) => $"madbeep_mwp1_upperarm_{(int)MathF.Round(length)}.mesh";

    /// <summary>
    /// The weapon arm's boxes as it stands at rest, in its slot's frame (out, up, along; art/vehicles/mwp1/build.py's ARM_*): its shoulder with the
    /// upper arm out to the elbow, and its gun pod with the yoke under the elbow.
    /// </summary>
    static (Vector3 Low, Vector3 High)[] ArmBoxes(ComponentDefinition arm)
    {
        var carriage = arm.Weapons[0].Carriage!;
        var shoulder = Components.Mwp1ArmShoulder;
        var elbow = carriage.Pivot with { X = MathF.Abs(carriage.Pivot.X) };
        var reach = new Vector3(UpperArmHalf.X, UpperArmHalf.X, UpperArmHalf.Y);
        var trunnion = elbow + carriage.Elbow;
        return
        [
            (Vector3.Min(ArmShoulderBox.Low, Vector3.Min(shoulder, elbow) - reach), Vector3.Max(ArmShoulderBox.High, Vector3.Max(shoulder, elbow) + reach)),
            (Vector3.Min(trunnion + ArmPod.Low, elbow + ArmYoke.Low), Vector3.Max(trunnion + ArmPod.High, elbow + ArmYoke.High)),
        ];
    }

    /// <summary>
    /// The weapon arm's parts as boxes (art/vehicles/mwp1/build.py's ARM_*; Mwp1ArmTests checks the arm with them): the shoulder in its slot's
    /// frame (out, up, along), the upper arm's half thickness across and along the body, the elbow's housing round its axis (its radius,
    /// how far down and up from the elbow), the yoke turning under it from the elbow (out, up, ahead), and the gun pod from its trunnions.
    /// </summary>
    internal static readonly (Vector3 Low, Vector3 High) ArmShoulderBox = (new(-0.5f, 0, -5), new(9, 12, 10)),
        ArmYoke = (new(-3.4f, -12, -3.4f), new(4.3f, -4, 3.4f)),
        ArmPod = (new(4.8f, -5.5f, -6), new(14.5f, 5.5f, 20));

    internal static readonly Vector2 UpperArmHalf = new(3, 3);

    internal static readonly Vector3 ArmElbowHousing = new(3.6f, -4, 3);
}
