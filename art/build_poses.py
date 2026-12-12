"""Builds the riders' poses and writes them as two skeleton files the game links to every person's body (MadBeepMod's data phase: an
ANIMATION_FILE record and an ANIMATION record per pose): madbeep_poses_male.skeleton and madbeep_poses_female.skeleton. Plain Python, no
Blender:

    KENSHI_PATH=<Kenshi> python3 art/build_poses.py mod

Each pose is the game's `sitting chair` (one still frame) with bones turned in the body's space (posekit), made once for each sex's
skeleton (their bones are numbered differently). The body's space is a seat's: its point at the origin, facing +z, its left +x, in the
game's units of 10 cm. The seated poses lean the whole body back (RECLINE) and are fitted with the game's body skinned and grown for gear:
it rests on the cushion at CUSHION, its back against a backrest line (BACK, BACK_LEAN), the thighs along the cushion and the soles on the
floor (FLOOR, or LOW_FLOOR in a low seat). Fitting a seat is placing its point so that its backrest stands just behind that line;
art/seatcheck.py shows how a vehicle's riders sit.

The poses are shared by the vehicles: a seat names one (MadBeepMod.Poses). The vehicles' scripts place what a pose reaches for at the
point it reaches for: a steering wheel at WHEEL (with its tilt WHEEL_TILT), the Foxhound's grips and pegs at its build script's GRIP and
PEG with the rider's seat at FOXHOUND_SEAT.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ogre_mesh  # noqa: E402
import ogre_skeleton as ogre  # noqa: E402
import posekit  # noqa: E402
from posekit import Pose, add, length, scale, sub  # noqa: E402

LEFT, UP, FORWARD = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
SKELETONS = {"male": "male_skeleton/male_skeleton.skeleton", "female": "female_skeleton/female_skeleton.skeleton"}

# The poses' names: the ANIMATION records' and the clips' (MadBeepMod.Poses has the same).
SIT, SIT_LOW, DRIVE, DRIVE_LOW = "madbeep sit", "madbeep sit low", "madbeep drive", "madbeep drive low"
SIT_TUCKED, SIT_LOW_TUCKED = "madbeep sit tucked", "madbeep sit low tucked"
HANDLEBARS, KAYAK = "madbeep handlebars", "madbeep kayak"

# A seat as the poses take it, from its point: the cushion's top CUSHION over it (every seat's in the mod); the rider's back against a
# backrest BACK behind the point 1.5 over the cushion and leaning back BACK_LEAN degrees (the seat's point is set so that its backrest
# stands just behind that); how far a seated rider leans back from upright (degrees), and how far the shins lean forward. The floor is at
# the point (FLOOR) or, for a low seat (a car's), LOW_FLOOR over it; the soles SOLE over the floor.
CUSHION, BACK, BACK_LEAN, RECLINE, SHIN = 4.5, -0.42, 5.0, 10.0, 6.0
FLOOR, LOW_FLOOR, LOW_SHIN, SOLE = 0.0, 2.5, 25.0, 0.1
# Where something stands close before a seat (the next row's seat, a console), its rider's shins lean TUCKED degrees further back (on a
# high seat, back under the cushion's front) and the hands rest in the lap.
TUCKED = 12.0
# A steering wheel in front of the driver: its hub, its rim's radius, and how far its top leans toward the nose from upright (degrees).
WHEEL, WHEEL_RADIUS, WHEEL_TILT = (0.0, 9.0, 4.4), 1.7, 25.0
# The Foxhound (art/build_foxhound.py, vehicle space): the rider's seat point (the pose's origin), the grips' and pegs' middles.
FOXHOUND_SEAT = (0.0, -3.03, -1.96)
FOXHOUND_GRIP, FOXHOUND_PEG = (3.3, 4.6, 3.0), (2.8, -3.3, -1.0)
# The kayak's paddler's wrists, on the coaming's front (art/build_kayak.py, from MadBeepMod's seat point).
KAYAK_HANDS = (1.3, 4.0, 2.6)
# What a rider wears: the body grown by this share (posekit.grown) when it is fitted to a seat.
GEAR = 0.05


class Rig:
    """A sex's skeleton and its bare body grown for gear, which the seated poses are fitted with."""

    def __init__(self, sex):
        kenshi = os.environ["KENSHI_PATH"]
        self.sk = ogre.read(os.path.join(kenshi, "data", "character", "meshes", SKELETONS[sex]))
        body = ogre_mesh.read(os.path.join(kenshi, "data", "character", "meshes", "human", f"human_{sex}.mesh"))[0]
        self.weights, self.triangles = body.weights, body.triangles
        self.grown = posekit.grown(body.positions, body.weights, self.sk, GEAR)
        self.main = [self.sk.bones[max(body.weights.get(i, [(0, 1.0)]), key=lambda bw: bw[1])[0]].name for i in range(len(body.positions))]

    def skinned(self, p):
        return posekit.skin(self.grown, self.weights, self.sk, p)


def unit(v):
    return scale(v, 1 / length(v))


def sides():
    return (("L", 1.0), ("R", -1.0))


def legs(p, ankle, bend):
    """Both legs reaching `ankle` (the left's; the right's mirrored), the knees bent toward `bend`; the feet keep the chair's angle to
    the ground."""
    for s, k in sides():
        toe = sub(p.joint(f"Bip01 {s} Toe0"), p.joint(f"Bip01 {s} Foot"))
        p.reach(f"Bip01 {s} Thigh", f"Bip01 {s} Calf", f"Bip01 {s} Foot", (k * ankle[0], ankle[1], ankle[2]), (k * bend[0], bend[1], bend[2]))
        p.aim(f"Bip01 {s} Foot", f"Bip01 {s} Toe0", add(p.joint(f"Bip01 {s} Foot"), toe))


def arms(p, wrist, elbow):
    """Both arms reaching `wrist` (the left's; the right's mirrored), the elbows bent toward `elbow`."""
    for s, k in sides():
        p.reach(f"Bip01 {s} UpperArm", f"Bip01 {s} Forearm", f"Bip01 {s} Hand", (k * wrist[0], wrist[1], wrist[2]),
                (k * elbow[0], elbow[1], elbow[2]))


def lean(p, degrees, head=0.5):
    """Leans the back forward (negative: back) about the hips, the head turned back by `head` of it to keep looking ahead."""
    p.turn("Bip01 Spine", LEFT, degrees)
    p.turn("Bip01 Neck", LEFT, -degrees * head)


SEATED_ON = ("Pelvis", "Thigh", "Spine")
BACK_OF = ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Clavicle")


def fit(p, rig):
    """Moves the body so that it rests on the cushion (its lowest point under the hips at CUSHION) with its back touching the backrest
    (BACK, BACK_LEAN)."""
    hip = p.joint("Bip01 L Thigh")
    pts = rig.skinned(p)
    under = [v[1] for v, b in zip(pts, rig.main) if any(n in b for n in SEATED_ON) and v[2] < hip[2] + 2.5]
    lean = math.tan(math.radians(BACK_LEAN))
    gap = min(v[2] - (BACK - (v[1] - CUSHION - 1.5) * lean) for v, b in zip(pts, rig.main)
              if b.removeprefix("Bip01 ").split(" ")[-1] in BACK_OF and CUSHION < v[1] < CUSHION + 8)
    p.move("Bip01", (0.0, CUSHION - min(under), -gap))


def seat_legs(p, floor, shin, ankle_y):
    """The thighs along the cushion to the knees, the shins leaning `shin` degrees forward down to the ankles at `ankle_y`, as far as they
    reach; the soles flat."""
    for s, k in sides():
        hip = p.joint(f"Bip01 {s} Thigh")
        thigh = length(sub(p.joint(f"Bip01 {s} Calf"), hip))
        calf = length(sub(p.joint(f"Bip01 {s} Foot"), p.joint(f"Bip01 {s} Calf")))
        lean_ = math.radians(shin)
        rise = max(-0.45, min(0.6, (ankle_y + calf * math.cos(lean_) - hip[1]) / thigh))
        a = math.asin(rise)
        knee = add(hip, (k * 0.45, thigh * math.sin(a), thigh * math.cos(a)))
        drop = knee[1] - ankle_y
        ahead = math.copysign(math.sqrt(max(calf * calf - drop * drop, 0.0)), shin) if drop < calf else 0.0
        ankle = (knee[0] + k * 0.2, knee[1] - min(drop, calf), knee[2] + ahead)
        toe = sub(p.joint(f"Bip01 {s} Toe0"), p.joint(f"Bip01 {s} Foot"))
        p.reach(f"Bip01 {s} Thigh", f"Bip01 {s} Calf", f"Bip01 {s} Foot", ankle, (0.0, 1.0, 1.0))
        flat = scale(unit((0.0, -0.46, 0.89)), length(toe))
        p.aim(f"Bip01 {s} Foot", f"Bip01 {s} Toe0", add(p.joint(f"Bip01 {s} Foot"), flat))


def seated(rig, floor, shin=None):
    """Sitting back in a seat: the pelvis tilted back with the whole body by RECLINE (the head kept level), the thighs on the cushion, the
    feet on the floor, fitted to the seat."""
    p = Pose(rig.sk, "sitting chair")
    p.turn("Bip01", LEFT, -RECLINE)
    p.turn("Bip01 Neck", LEFT, RECLINE * 0.8)
    shin = shin if shin is not None else LOW_SHIN if floor > FLOOR else SHIN
    ankle_y = floor + 1.25
    for _ in range(4):
        fit(p, rig)
        seat_legs(p, floor, shin, ankle_y)
        # The soles just over the floor, wherever the skinned feet's lowest points came out.
        sole = min(v[1] for v, b in zip(rig.skinned(p), rig.main) if b.endswith(("Foot", "Toe0")))
        ankle_y += floor + SOLE - sole
    fit(p, rig)
    return p


def sit(rig, floor=FLOOR, shin=None, hands=0.75):
    """A passenger: sitting back, the hands on the thighs (`hands` of the way from the hip to the knee), the elbows by the sides."""
    p = seated(rig, floor, shin)
    for s, k in sides():
        hip, knee = p.joint(f"Bip01 {s} Thigh"), p.joint(f"Bip01 {s} Calf")
        on = add(add(hip, scale(sub(knee, hip), hands)), (-k * 0.2, 1.3, 0.0))
        p.reach(f"Bip01 {s} UpperArm", f"Bip01 {s} Forearm", f"Bip01 {s} Hand", on, (k * 0.15, -1.0, 0.1))
    return p


def sit_low(rig):
    return sit(rig, LOW_FLOOR)


def sit_tucked(rig):
    return sit(rig, FLOOR, SHIN - TUCKED, 0.5)


def sit_low_tucked(rig):
    return sit(rig, LOW_FLOOR, LOW_SHIN - TUCKED, 0.5)


def wheel(seat, radius):
    """Where a vehicle's steering wheel of `radius` goes for the driver on `seat` (the seat's point, vehicle space): its hub, its plane's
    normal (toward the driver) and its rim's up. A wheel bigger than WHEEL_RADIUS sits lower in its plane, so the hands still hold its rim
    (a little nearer its top)."""
    t = math.radians(WHEEL_TILT)
    up, normal = (0.0, math.cos(t), math.sin(t)), (0.0, math.sin(t), -math.cos(t))
    half = WHEEL_RADIUS * math.cos(math.radians(30))
    rise = WHEEL_RADIUS * math.sin(math.radians(30)) - math.sqrt(max(radius * radius - half * half, 0.0))
    return add(add(seat, WHEEL), scale(up, rise)), normal, up


def wheel_grip(side):
    """Where a hand holds the wheel (10 and 2 o'clock), its wrist a little off the rim toward the driver."""
    t = math.radians(WHEEL_TILT)
    up_in_plane, normal = (0.0, math.cos(t), math.sin(t)), (0.0, math.sin(t), -math.cos(t))
    a = math.radians(30)
    rim = add(WHEEL, add(scale(LEFT, side * WHEEL_RADIUS * math.cos(a)), scale(up_in_plane, WHEEL_RADIUS * math.sin(a))))
    return add(rim, scale(normal, 0.5))


def drive(rig, floor=FLOOR):
    """A driver: as the passenger, the hands on a steering wheel at WHEEL."""
    p = seated(rig, floor)
    for s, k in sides():
        p.reach(f"Bip01 {s} UpperArm", f"Bip01 {s} Forearm", f"Bip01 {s} Hand", wheel_grip(k), (k * 0.5, -1.0, 0.0))
    return p


def drive_low(rig):
    return drive(rig, LOW_FLOOR)


def handlebars(rig):
    """The Foxhound's rider: leaning over the tank, the hands on the grips, the feet on the pegs."""
    p = Pose(rig.sk, "sitting chair")
    lean(p, 22, head=0.7)
    grip, peg = sub(FOXHOUND_GRIP, FOXHOUND_SEAT), sub(FOXHOUND_PEG, FOXHOUND_SEAT)
    legs(p, add(peg, (-0.6, 0.7, -0.3)), (0.3, 0.4, 1.0))
    arms(p, add(grip, (-0.9, 0.2, -0.2)), (1.0, -0.6, -0.4))
    return p


def kayak(rig):
    """The paddler: on the floor, the legs straight ahead under the deck, the hands on the cockpit's rim."""
    p = Pose(rig.sk, "sitting chair")
    p.move("Bip01", (0.0, 1.0 - p.joint("Bip01 L Thigh")[1], 0.0))
    lean(p, 4)
    for s, k in sides():
        hip = p.joint(f"Bip01 {s} Thigh")
        toe = (0.0, 1.0, 0.6)
        p.reach(f"Bip01 {s} Thigh", f"Bip01 {s} Calf", f"Bip01 {s} Foot", (k * 1.3, 0.6, hip[2] + 8.5), (0.0, 1.0, 0.0))
        p.aim(f"Bip01 {s} Foot", f"Bip01 {s} Toe0", add(p.joint(f"Bip01 {s} Foot"), toe))
    # The hands on the coaming's front, the elbows in by the sides: the cockpit is narrower than the shoulders' reach out.
    arms(p, KAYAK_HANDS, (0.0, -1.0, -0.3))
    return p


POSES = {SIT: sit, SIT_LOW: sit_low, SIT_TUCKED: sit_tucked, SIT_LOW_TUCKED: sit_low_tucked, DRIVE: drive, DRIVE_LOW: drive_low, HANDLEBARS: handlebars, KAYAK: kayak}


def report(name, p):
    print(f"{name}:")
    for bone in ("Bip01 L Thigh", "Bip01 L Calf", "Bip01 L Foot", "Bip01 L Toe0", "Bip01 Head", "Bip01 HeadNub", "Bip01 L UpperArm",
                 "Bip01 L Forearm", "Bip01 L Hand"):
        print(f"  {bone:18} {tuple(round(v, 2) for v in p.joint(bone))}")


def main():
    out = sys.argv[sys.argv.index("--") + 1 if "--" in sys.argv else 1]
    for sex in SKELETONS:
        rig = Rig(sex)
        poses = ogre.Skeleton()
        poses.bones = rig.sk.bones
        for name, make in POSES.items():
            p = make(rig)
            poses.animations[name] = p.clip(name)
            if sex == "male":
                report(name, p)
        path = os.path.join(out, "meshes", f"madbeep_poses_{sex}.skeleton")
        ogre.write(poses, path)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
