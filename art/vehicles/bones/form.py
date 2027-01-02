"""The Bones' measures and materials."""
import math
import random

from mathutils import Vector

from common.blendkit import tiled_material
from common.formkit import V
from vehicles.bones.frames import limb

GROUND = -6.5
AXLE_Y = -3.1
FRONT_AXLE, REAR_AXLE = (0.0, AXLE_Y, 7.4), (0.0, AXLE_Y, -7.0)
# Where the axles come to with the suspension on its stops: what lies over a wheel goes round this.
BUMP_Y = -2.2
FRONT_BUMP, REAR_BUMP = (0.0, BUMP_Y, 7.4), (0.0, BUMP_Y, -7.0)
# The middle of the guards' plates from there: clear of the off-road tyre, the largest.
GUARD_R = 4.18
GRIP, PEG = (2.4, 4.28, 2.62), (2.65, -3.82, -1.8)
# Outside the shins, which come down beside it on the longer forks.
EXHAUST_END = (-2.95, -4.12, -8.75)
# The tops of the two cross poles the engines stand on.
BEARER_Y, BEARERS = -4.4, (2.35, 0.1)
# The steering head's line stands this far behind the fork's legs.
HEAD_BACK = 0.5
# How far out the forelegs stand by the height (y, x): wide over the wheel, which stays upright when the raked fork turns, to clear it at full lock.
LEG_X = [(-3.6, 1.46), (-2.45, 1.5), (-1.9, 1.63), (-1.4, 1.74), (-1.0, 1.84), (-0.6, 1.97), (0.3, 2.05), (1.2, 2.09), (1.9, 2.0), (3.0, 1.75), (3.9, 1.55), (4.5, 1.5)]
# The left hind leg's knee: so low that the axle, swung down about it, stays under its place.
KNEE = (1.88, -3.45, -3.4)
# The rear springs bend round the knee, for the swinging shins to draw them straight out of the horns they slide in: their radius, how far out they
# stand, and in degrees above the level behind the knee their feet on the heels, the horns' mouths, their own upper ends and the horns' roots.
SPRING_R, SPRING_X, SPRING = 4.55, 1.62, (16.0, 30.5, 52.5, 54.5)
# The skull: the top of its head, the way down its face and the way out of it.
PITCH = math.radians(49)
POLL, DOWN, OUT = Vector((0, 6.1, 6.75)), Vector((0, -math.sin(PITCH), math.cos(PITCH))), Vector((0, math.cos(PITCH), math.sin(PITCH)))
# The way of the backbone (y, z) from the steering head, over the neck, under the saddle and up the tail, and the hook its bar ends in (y, z, radius).
SPINE = [(3.42, 4.75), (3.3, 4.0), (2.92, 3.0), (2.38, 2.0), (1.76, 1.0), (1.28, 0.0), (1.02, -1.0), (0.93, -2.2), (1.05, -3.4), (1.5, -4.6), (2.2, -5.7),
         (3.15, -6.65), (4.15, -7.45), (5.15, -8.15), (6.0, -8.7), (6.4, -8.95)]
HOOK = [(6.75, -9.22, 0.21), (6.88, -9.62, 0.2), (7.2, -9.84, 0.2), (7.52, -9.64, 0.17)]
# The bedroll's middle, radius and half length: on the rear shoulder blade, under the tail.
ROLL, ROLL_R, ROLL_X = (0.0, 2.62, -8.32), 0.78, 2.05
RNG = random.Random(11)
# How each engine sits on the bearers: its size, how far up and ahead, whether it is turned about (Bones.cs, BonesEngines), the ends of its
# headers in its own space (FLAT: one a cylinder, on both sides), the way out of its back for the drive in the vehicle's, the side its exhaust
# runs along (-1 the right).
FLAT = lambda *pairs: [(s * 3.7, 0.75, z + s * 0.38 - 0.9) for s in (-1, 1) for z in pairs]
ENGINES = {
    "flattwin": dict(size=1.0, up=0.0, ahead=1.4, stubs=[(-2.6, 0.45, -2.6), (2.6, 0.45, -2.6)], back=None, side=-1),
    "rattler": dict(size=0.7, up=0.0, ahead=1.5, stubs=[(0.7, 0.75, -2.6)], back=(0.0, -3.35, -0.5), side=-1),
    "twin2": dict(size=0.63, up=0.0, ahead=1.5, stubs=[(-1.92, 0.75, -2.6), (1.92, 0.75, -2.6)], back=(0.0, -3.38, -0.5), side=-1),
    "thumper": dict(size=0.62, up=0.0, ahead=0.35, stubs=[(2.0, 6.6, 3.2)], back=(-0.55, -3.15, -2.35), side=1),
    "four": dict(size=0.8, up=0.0, ahead=0.75, stubs=[(-1.5, 0.5, -2.95)], back=(0.0, -2.56, -1.95), side=-1),
    "flat4": dict(size=0.7, up=0.75, ahead=0.87, turn=True, stubs=FLAT(0.825, -0.825), back=(0.0, -1.62, -1.3), side=-1),
    "six": dict(size=0.6, up=0.98, ahead=0.75, turn=True, stubs=FLAT(1.65, 0.0, -1.65), back=(0.0, -1.86, -1.6), side=-1),
}


def fork_z(y):
    """Where the fork's legs are along the vehicle at a height: raked, through the axle."""
    return FRONT_AXLE[2] - (y - AXLE_Y) * (1.9 / 7.1)


def leg_x(y):
    """How far out a foreleg stands at a height."""
    return next((a + (b - a) * (y - ya) / (yb - ya) for (ya, a), (yb, b) in zip(LEG_X, LEG_X[1:]) if ya <= y <= yb), LEG_X[0][1] if y < LEG_X[0][0] else LEG_X[-1][1])


def spring_at(a, s):
    """The middle of a rear spring a degrees above the level behind the knee."""
    a = math.radians(a)
    return (s * SPRING_X, KNEE[1] + SPRING_R * math.sin(a), KNEE[2] - SPRING_R * math.cos(a))


def face(x, s, h=0.0):
    """The game point of the skull at x across, s down its face from the poll, h out of the face."""
    return tuple(POLL + DOWN * s + OUT * h + Vector((x, 0, 0)))


def materials():
    """Pale bone and dark hide, grey boughs, black iron; a faded blue blanket is the one other colour."""
    t = tiled_material
    return {
        "bone": t("Bone", "bones_bone.png", 4.5, own=True, rough=0.95, tint=(0.54, 0.51, 0.48)),
        "old": t("OldBone", "bones_bone.png", 4.5, own=True, rough=0.95, tint=(0.465, 0.435, 0.405)),
        "horn": t("Horn", "Plaster-Walls_DIF.dds", 4, "Plaster-Walls_NML.dds", rough=0.7, tint=(0.74, 0.70, 0.68)),
        "tar": t("TarHide", "Leatheresque_DIF.dds", 7, "Leatheresque_NML.dds", rough=0.65, tint=(0.42, 0.40, 0.44)),
        "raw": t("RawHide", "Leatheresque_DIF.dds", 4, "Leatheresque_NML.dds", rough=0.8, tint=(0.70, 0.66, 0.67)),
        "pelt": t("Pelt", "bones_pelt.png", 4, own=True, rough=1.0, tint=(0.95, 0.95, 0.95)),
        "cloth": t("Blanket", "Tiling_Cloth_diffuse.dds", 4, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.42, 0.48, 0.55)),
        "stripe": t("BlanketStripe", "Tiling_Cloth_diffuse.dds", 4, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.66, 0.62, 0.57)),
        "pole": t("Pole", "bough.png", 5, own=True, rough=0.97, tint=(0.47, 0.40, 0.345)),
        "iron": t("Iron", "wall02.dds", 9, "wall02_n.dds", rough=0.6, metal=0.4, tint=(1.0, 0.98, 0.95)),
        "worn": t("WornIron", "basicGate.dds", 7, "basicGate_n.dds", rough=0.7, metal=0.3, tint=(0.46, 0.41, 0.37)),
        "pipe": t("Pipe", "wall02.dds", 7, "wall02_n.dds", rough=0.85, metal=0.2, tint=(1.0, 0.88, 0.78)),
        "hole": t("Hole", "wall02.dds", 6, "wall02_n.dds", rough=0.95, tint=(0.40, 0.37, 0.35)),
        "glass": t("Glass", "Scratch_C_82.dds", 12, rough=0.2, bump=False, tint=(1.0, 0.88, 0.66)),
    }


# --- lashings -----------------------------------------------------------------------------------------------------------------------------

def crossing(name, pa, a, ra, pb, b, rb, mat, turns=(0.0,), width=0.21, thick=0.09):
    """A square lashing of raw hide where pole a (its axis through pa) lies on pole b (through pb): thongs crosswise over the one and under
    the other, turns their places side by side."""
    pa, pb, a, b = V(pa), V(pb), V(a).normalized(), V(b).normalized()
    n = (pa - pb).normalized()
    mid = (pa + n * ra + pb - n * rb) / 2
    high = ((pa - pb).length + ra + rb) / 2 + thick * 0.7
    parts = []
    for i, d in enumerate(((a + b).normalized(), (a - b).normalized())):
        side = n.cross(d).normalized()
        for j, off in enumerate(turns):
            ring = []
            for k in range(9):
                c, s = math.cos(math.tau * k / 8 + 0.39), math.sin(math.tau * k / 8 + 0.39)
                w = 1.32 * max(ra, rb) + 0.04 * j
                p = mid + d * (w * math.copysign(abs(c) ** 0.8, c)) + n * (high * math.copysign(abs(s) ** 0.62, s)) + side * (off + RNG.uniform(-0.03, 0.03))
                ring.append((*p, thick, width * RNG.uniform(0.85, 1.15)))
            parts.append(limb(f"{name}{i}{j}", ring, mat, 4, 1, up=tuple(side), round_=0.0))
    return parts
