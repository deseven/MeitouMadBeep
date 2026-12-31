"""Builds the Bones in Blender (headless): a hunter's mount from the bone fields, a beast's skeleton with a bought engine in its
ribs. One backbone, vertebra by vertebra on an iron bar, runs from the horned skull over the neck, under the rider and up into a raised tail.
Two pairs of open ribs and the tarred hide of the tank hang from the neck; the first, strongest pair goes down to two long boughs. These carry
the engine on two cross poles slung under them and end lashed to the knees of the beast's own hind legs, whose shins are the rear wheel's swing
arms. The fork is two forelegs whose shanks slide in sleeves of hide, the mudguards are shoulder blades, the saddle is a pelt over a wooden tree,
a bedroll is strapped on behind it. Its scrap armour is a hide laced between two ribs before each leg and a shoulder blade on each side of the
front wheel.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_bones.py -- <textures dir> <out dir> [--picture <png>]

Writes madbeep_bones_body.mesh, madbeep_bones_fork.mesh (what turns with the steering), what goes down with the wheels on longer forks:
madbeep_bones_legs.mesh (the shanks with the front axle) and madbeep_bones_arm.mesh (the shins with the rear one, turned about KNEE),
madbeep_bones_fitting_<engine>.mesh (what joins each engine to the frame: its exhaust, its drive, the blocks under it), the scrap armour's
madbeep_bones_armour_scrap.mesh (the leg guards) and _armour_scrap_fork.mesh (the shoulder blades beside the front wheel, on the shanks) and
madbeep_bones_bone.material. All are modelled in place, for the stock forks. --picture draws the vehicle's window's picture, as it stands with
its stock parts.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle; -x is the vehicle's
right). Bones.cs has the wheels at FRONT_AXLE and REAR_AXLE, the fork turning about the steering head's line (fork_z less HEAD_BACK), the rider
with the hands on GRIP and the feet on PEG, the engines on BEARER_Y by ENGINES, the lamp at LAMP, the exhaust's end at EXHAUST_END, the shins'
pivot at KNEE.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit
from blendkit import OUT_DIR, PICTURE, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, tiled_material, vary, write_tiled_materials
from formkit import V, apply, bar, bolts, capped, crumple, cut, grid, lined, prism, revolve
from bones_frames import blob, cord, drop, frames, fuse, hoop, limb, put, spline, wrap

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


# --- the backbone -------------------------------------------------------------------------------------------------------------------------

def vertebra(name, mat, tall, wide, tris, seed):
    """A vertebra round the origin, its axis along z (+z toward the head), its back up: a waisted body, a blade tall units high leaning to the
    tail (0: a flat back, for under the saddle), two wings wide units out."""
    parts = [limb("body", [(0, 0, -0.5, 0.64, 0.58), (0, 0, -0.32, 0.55, 0.49), (0, 0, 0.0, 0.42, 0.40), (0, 0, 0.32, 0.55, 0.49), (0, 0, 0.5, 0.64, 0.58)], mat, 12, 2,
                  round_=0.12)]
    if tall > 0:
        parts += [limb("arch", [(0, 0.35, 0.12, 0.34, 0.36), (0, 0.75, -0.02, 0.24, 0.36)], mat, 8, 2, up=(0, 0, 1)),
                  limb("joints", [(0, 0.62, -0.5, 0.28, 0.15), (0, 0.66, 0.0, 0.32, 0.2), (0, 0.6, 0.48, 0.28, 0.15)], mat, 8, 2),
                  limb("blade", [(0, 0.6, 0.0, 0.17, 0.42), (0, 0.6 + tall * 0.5, -0.15, 0.11, 0.36), (0, 0.6 + tall, -0.40, 0.14, 0.33)], mat, 8, 3, up=(0, 0, 1), round_=0.3)]
    for s in (-1, 1):
        parts.append(limb("wing", [(s * 0.3, 0.2, 0.0, 0.3, 0.22), (s * (0.3 + wide * 0.6), 0.22, -0.1, 0.21, 0.14), (s * (0.4 + wide), 0.27, -0.24, 0.27, 0.16)], mat, 8, 3))
    return fuse(name, parts, mat, 0.08, tris, 2, 0.05, 0.5, seed)


def along_spine():
    """The backbone's way as (point, along to the head, up) by the length from the steering head."""
    pts = spline([(0, y, z) for y, z in SPINE], 14)
    fr = frames(pts)
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (V(b) - V(a)).length)

    def at(d):
        i = max(1, min(len(pts) - 1, next((k for k, l in enumerate(lengths) if l >= d), len(pts) - 1)))
        t = (d - lengths[i - 1]) / (lengths[i] - lengths[i - 1])
        return V(pts[i - 1]).lerp(V(pts[i]), t), -(fr[i - 1][0].lerp(fr[i][0], t)).normalized(), fr[i - 1][1].lerp(fr[i][1], t).normalized()
    return at, lengths[-1]


def backbone(m, add):
    """The vertebrae on their iron bar, one line from the steering head to the hook at the tail's end: blades on the neck and the tail, flat ones
    under the saddle. Returns the gaps between them as (z, the height of the back)."""
    b = m["bone"]
    neck = vertebra("neck_bone", b, 0.78, 0.48, 230, 1)
    flat = vertebra("flat", b, 0, 0.3, 50, 4)
    tall = vertebra("tall", b, 0.95, 0.5, 230, 6)
    small = vertebra("small", b, 0.9, 0.45, 160, 9)
    at, length = along_spine()
    d, gaps, tail = 1.0, [], [1.1, 1.2, 1.12, 1.0, 0.88]
    while d < length - 0.2:
        z = at(d)[0].z
        # The first one behind the saddle is short: the rider's back is before it.
        scale = 1.3 if z > 0.45 else 1.12 if z > -5.2 else tail.pop(0) if tail else 0.85
        kind = neck if z > 0.45 or z <= -5.2 and len(tail) == 4 else flat if z > -5.2 else tall if len(tail) > 1 else small
        p, along, up = at(d)
        side = up.cross(along)
        lean = RNG.uniform(-0.05, 0.05)
        ob = put(kind, p, side + up * lean, up - side * lean, along, scale * RNG.uniform(0.98, 1.02))
        apply(ob)
        vary(ob, RNG, (0.9, 1.0))
        add(ob)
        gap = at(d + 0.57 * scale)
        gaps.append((gap[0].z, gap[0].y + 0.92 * scale))
        d += 1.13 * scale
    for ob in (neck, flat, tall, small):
        bpy.data.objects.remove(ob)
    way = [tuple(at(length * i / 14)[0]) for i in range(15)]
    add(limb("bar", [(*p, 0.22) for p in way], m["iron"], 5, 1, round_=0.0))
    add(limb("hook", [(*way[-1], 0.22)] + [(0, y, z, r) for y, z, r in HOOK], m["iron"], 6, 2, round_=0.5))
    return gaps


def head(m, add):
    """The steering head: a forged tube with two collars, the cheeks that grip the first vertebrae, the braces down to the first ribs."""
    at = lambda y, x=0.0: (x, y, fork_z(y) - HEAD_BACK)
    add(limb("head", [(*at(1.98), 0.44), (*at(3.8), 0.44)], m["iron"], 10, 1, round_=0.0))
    for i, y in enumerate((2.12, 3.66)):
        add(hoop(f"collar{i}", at(y), V(at(3)) - V(at(1)), 0.47, 0.13, m["worn"], 10, 3))
    for side in (-1, 1):
        way = [at(3.2, side * 0.42), (side * 0.80, 3.26, 4.55), (side * 0.84, 3.14, 3.7)]
        add(limb(f"cheek{side}", [(*way[0], 0.12, 0.4), (*way[1], 0.12, 0.36), (*way[2], 0.12, 0.28)], m["iron"], 6, 1, up=(0, 1, 0.3), round_=0.25))
        add(bolts(f"cheek_bolts{side}", [((side * 0.9, 3.26, 4.45), (side, 0, 0)), ((side * 0.93, 3.17, 3.85), (side, 0, 0))], m["worn"], 0.2, 0.14))
        add(limb(f"brace{side}", [(*at(2.35, side * 0.35), 0.18), (side * 1.0, 2.05, 4.55, 0.18), (side * 1.62, 1.55, 4.05, 0.18)], m["iron"], 6, 1, round_=0.3))


# --- the ribs and the cradle --------------------------------------------------------------------------------------------------------------

# The left ribs from the backbone down (x, y, z, half width, half thickness): the one that carries, and the two open ones.
RIB_1 = [(0.42, 2.95, 3.72, 0.36, 0.30), (1.1, 2.85, 3.85, 0.40, 0.32), (1.75, 1.9, 3.86, 0.38, 0.30), (2.02, 0.5, 3.66, 0.35, 0.27), (2.05, -1.1, 3.36, 0.32, 0.25),
         (1.86, -2.5, 3.17, 0.31, 0.25), (1.5, -3.55, 3.1, 0.32, 0.26), (1.14, -4.35, 3.06, 0.33, 0.26), (0.98, -4.72, 3.04, 0.27, 0.22)]
RIB_2 = [(0.45, 2.45, 2.6, 0.34, 0.27), (1.05, 2.42, 2.66, 0.37, 0.26), (1.72, 1.8, 2.7, 0.35, 0.23), (2.05, 0.8, 2.62, 0.30, 0.20), (2.03, 0.12, 2.48, 0.25, 0.17), (1.9, -0.22, 2.38, 0.17, 0.13)]
RIB_3 = [(0.45, 1.82, 1.42, 0.33, 0.27), (1.0, 1.82, 1.46, 0.36, 0.25), (1.62, 1.35, 1.5, 0.34, 0.22), (1.95, 0.5, 1.45, 0.29, 0.19), (1.97, 0.05, 1.34, 0.24, 0.16), (1.86, -0.26, 1.26, 0.16, 0.12)]
# The left bough: its thin end ahead, along under the engine, to under the hind leg's knee.
BOUGH = [(1.66, -4.12, 3.62, 0.25), (1.68, -4.18, 2.6, 0.31), (1.70, -4.25, 0.6, 0.33), (1.71, -4.18, -1.5, 0.34), (1.79, -3.94, -2.75, 0.33), (1.84, -3.84, -3.4, 0.29)]


def ribs(m, add):
    for i, way in enumerate((RIB_1, RIB_2, RIB_3)):
        for s in (-1, 1):
            ob = limb(f"rib{i}{s}", [(s * x, y, z, a, b) for x, y, z, a, b in way], m["bone"] if i else m["old"], 6, 2, up=(0, 1, 0), rough=0.07, size=0.7, seed=s + 3 * i, round_=0.5)
            vary(ob, RNG, (0.88, 1.0))
            add(ob)


def cradle(m, add):
    """The two boughs, the first ribs lashed to their front ends, the hind legs' knees to their back ones; the two bearers slung under them."""
    for s in (-1, 1):
        ob = limb(f"bough{s}", [(s * x, y + RNG.uniform(-0.03, 0.03), z, r) for x, y, z, r in BOUGH], m["pole"], 7, 2, rough=0.10, size=0.9, seed=2.0 * s, round_=0.0)
        add(ob)
        # The stub of a cut branch.
        z = 1.3 if s > 0 else -0.6
        add(limb(f"knot{s}", [(s * 1.75, -4.1, z, 0.2), (s * 1.98, -3.84, z + 0.12, 0.15)], m["pole"], 7, 1, round_=0.0))
        for part in crossing(f"rib_tie{s}", (s * 1.21, -4.16, 3.08), (-s * 0.4, -0.9, 0), 0.26, (s * 1.68, -4.16, 3.08), (0, 0, 1), 0.31, m["raw"]):
            add(part)
        add(wrap(f"knee_tie{s}", (s * 1.88, -3.55, -3.08), (0, 0.2, -0.98), 0.54, m["raw"], 2, 0.25, 8, squash=1.2, rng=RNG))
    for i, z in enumerate(BEARERS):
        y = BEARER_Y - 0.26
        ends = 2.42 if i == 0 else 2.36
        ob = limb(f"bearer{i}", [(-ends, y - 0.02, z + 0.05, 0.24), (-1.2, y, z, 0.26), (0.3, y + 0.0, z + 0.03, 0.26), (1.4, y, z, 0.27), (ends + 0.08, y + 0.03, z - 0.04, 0.25)], m["pole"], 8, 1,
                  rough=0.05, size=0.7, seed=5.0 + i, round_=0.0)
        add(ob)
        for s in (-1, 1):
            for part in crossing(f"bearer_tie{i}{s}", (s * 1.69, -4.22, z), (0, 0, 1), 0.33, (s * 1.69, y, z), (1, 0, 0), 0.26, m["raw"]):
                add(part)


def pegs(m, add):
    """The rider's pegs: two short bones on the boughs, wound with hide."""
    x, y, z = PEG
    for s in (-1, 1):
        parts = [limb("shaft", [(s * 1.3, y - 0.05, z, 0.2), (s * 1.9, y, z, 0.17), (s * 3.0, y, z, 0.17)], m["bone"], 6, 1), blob("knuckle", (s * 3.16, y + 0.02, z), (0.22, 0.27, 0.27), m["bone"], sub=1)]
        for ob in parts:
            add(ob)
        add(wrap(f"peg_wrap{s}", (s * x, y, z), (1, 0, 0), 0.17, m["tar"], 2, 0.36, 7, rng=RNG))
        for part in crossing(f"peg_tie{s}", (s * 1.72, y - 0.02, z), (1, 0, 0), 0.2, (s * 1.72, -4.13, z), (0, 0, 1), 0.34, m["raw"], width=0.17):
            add(part)


# --- the tank -----------------------------------------------------------------------------------------------------------------------------

# The bag from its hind end: z, its middle's height, its half width and half height. SLINGS are the straps that carry it.
BAG = [(1.0, 1.02, 0.22, 0.2), (1.3, 1.0, 0.75, 0.42), (1.9, 1.08, 1.28, 0.72), (2.6, 1.28, 1.56, 0.96), (3.2, 1.5, 1.5, 1.04), (3.7, 1.68, 1.12, 0.86), (4.02, 1.82, 0.5, 0.42)]
SLINGS = (2.02, 3.22)


def bag_point(z, a, grow=0.0):
    """The skin of the tank's bag at z, a turns round it (0 the top, 0.25 the left side, 0.5 the belly)."""
    st = spline(BAG, 6)
    i = next((j for j in range(len(st) - 1) if st[j][0] <= z <= st[j + 1][0]), 0 if z < st[0][0] else len(st) - 2)
    t = min(1.0, max(0.0, (z - st[i][0]) / (st[i + 1][0] - st[i][0])))
    cy, rx, ry = (st[i][j] + (st[i + 1][j] - st[i][j]) * t for j in (1, 2, 3))
    c, d = math.cos(math.tau * a), math.sin(math.tau * a)
    x, y = d * rx * (1 - 0.10 * c), c * ry
    g = 1 - 0.08 * sum(math.exp(-((z - q) / 0.2) ** 2) for q in SLINGS)
    g *= 1 + 0.07 * noise.noise(Vector((d * 1.1, c * 1.1, z * 0.9)))
    g += grow / (math.hypot(x, y) + 1e-6)
    return (x * g, cy + y * g, z)


def tank(m, add, gaps):
    """The tank: a whole hide, tarred, sewn shut and slung under the neck, inside the ribs; its neck, corded and plugged, is the filler."""
    zs, n = [1.0, 1.15, 1.45, 1.85, 2.1, 2.6, 3.0, 3.25, 3.6, 3.85, 4.02], 16
    add(capped("bag", [[bag_point(z, k / n) for k in range(n)] for z in zs], m["tar"]))
    for s in (-1, 1):
        # The seam along its side, laced with thick thongs.
        a = 0.34 if s > 0 else 0.66
        add(limb(f"seam{s}", [(*bag_point(z, a, 0.03), 0.09, 0.13) for z in (1.25, 1.9, 2.6, 3.2, 3.8)], m["tar"], 4, 1, round_=0.0))
        for i in range(4):
            z, w = 1.6 + 0.58 * i + RNG.uniform(-0.06, 0.06), 0.05
            add(cord(f"stitch{s}{i}", [bag_point(z - 0.07, a - w, -0.03), bag_point(z, a, 0.19), bag_point(z + 0.07, a + w, -0.03)], 0.075, m["raw"], 4, 1))
    # The filler: the hide's neck between the first two ribs on the left, corded, a bone for a plug.
    add(limb("neck", [(1.05, 2.05, 3.22, 0.5), (1.42, 2.5, 3.26, 0.36), (1.6, 2.78, 3.28, 0.27), (1.72, 3.0, 3.3, 0.36)], m["tar"], 8, 2, rough=0.08, size=0.3))
    add(wrap("neck_tie", (1.6, 2.78, 3.28), (0.45, 0.85, 0.06), 0.28, m["raw"], 2, 0.13, 8, rng=RNG))
    add(limb("plug", [(1.7, 2.95, 3.3, 0.2), (1.82, 3.2, 3.32, 0.2), (1.92, 3.4, 3.34, 0.27)], m["bone"], 6, 1))
    # The slings: one broad strap each, round the bag and over the backbone between two vertebrae.
    for i, q in enumerate(SLINGS):
        z0, top = min(gaps, key=lambda g: abs(g[0] - q))
        ring = [(*bag_point(q, a, 0.05), 0.07, 0.2) for a in (0.09, 0.17, 0.25, 0.33, 0.41, 0.5, 0.59, 0.67, 0.75, 0.83, 0.91)]
        ring += [(-0.42, top - 0.1, z0, 0.07, 0.17), (0.0, top + 0.06, z0, 0.07, 0.15), (0.42, top - 0.1, z0, 0.07, 0.17)]
        add(limb(f"sling{i}", ring + [ring[0], ring[1]], m["raw"], 4, 1, up=(0, 0, 1), round_=0.0))


# --- the saddle ---------------------------------------------------------------------------------------------------------------------------

def pelt_point(u, z):
    """The pelt's top at u across (-1..1, 0 the ridge) and z: between the pommel and the cantle, under the thighs, its sides hanging behind the
    rider's legs."""
    at = lambda table: next((a + (b - a) * (z - za) / (zb - za) for (za, a), (zb, b) in zip(table, table[1:]) if za <= z <= zb), table[0][1] if z < table[0][0] else table[-1][1])
    top = at([(-5.2, 2.42), (-4.8, 2.12), (-4.2, 1.92), (-3.2, 1.76), (-2.3, 1.66), (-1.5, 1.62), (-0.6, 1.72)])
    thigh = at([(-5.2, 2.2), (-4.3, 1.78), (-3.3, 1.6), (-2.4, 1.28), (-0.6, 1.2)])
    out = at([(-5.2, 1.86), (-4.1, 2.02), (-3.0, 1.9), (-2.2, 1.66), (-0.6, 1.5)])
    low = at([(-5.2, 0.95), (-4.75, 0.25), (-4.3, -0.55), (-3.85, -0.7), (-3.4, -0.35), (-2.9, -0.45), (-2.4, -0.2), (-1.9, 0.12), (-1.2, 0.28), (-0.6, 0.62)])
    half = [(0.0, top + 0.05), (0.7, top), (1.2, thigh), (out - 0.1, thigh - 0.42), (out, (thigh + low) / 2), (out - 0.08, low)]
    k = min(0.9999, abs(u)) * 5
    i = int(k)
    x, y = (half[i][j] + (half[i + 1][j] - half[i][j]) * (k - i) for j in (0, 1))
    return (math.copysign(x, u) if u else 0.0, y, z)


def saddle(m, add):
    """A saddle of the old kind: a wooden tree (pommel, cantle, the two boards between them) and a short-haired pelt laid over it, laced to the
    cantle."""
    arch = lambda outline, z, thick, lean: capped("arch", [[(x, y, z + dz + (y - 1.5) * lean) for x, y in outline] for dz in (0.0, thick)], m["pole"])
    pommel = [(-1.05, 0.95), (-0.98, 1.4), (-0.6, 1.95), (-0.36, 2.42), (-0.2, 2.62), (0.2, 2.62), (0.36, 2.42), (0.6, 1.95), (0.98, 1.4), (1.05, 0.95), (0.72, 0.95), (0.55, 1.4), (0.0, 1.62), (-0.55, 1.4), (-0.72, 0.95)]
    cantle = [(-1.7, 1.2), (-1.72, 1.75), (-1.5, 2.4), (-0.95, 2.88), (0.0, 3.05), (0.95, 2.88), (1.5, 2.4), (1.72, 1.75), (1.7, 1.2), (1.2, 1.2), (1.05, 1.75), (0.7, 2.2), (0.0, 2.36), (-0.7, 2.2), (-1.05, 1.75), (-1.2, 1.2)]
    add(arch(pommel, -0.72, 0.36, 0.12))
    add(arch(cantle, -5.32, 0.32, -0.16))
    for s in (-1, 1):
        rows = [[(s * x, y, z) for x, y in ((0.72 + o, 1.5 + h), (1.45 + o, 0.98 + h), (1.38 + o, 0.86 + h), (0.65 + o, 1.38 + h))] for z, o, h in ((-0.62, -0.2, -0.2), (-2.0, -0.1, -0.12), (-3.4, 0.05, 0.05), (-4.4, 0.2, 0.25), (-5.35, 0.28, 0.5))]
        add(capped(f"tree_board{s}", rows, m["pole"]))
    zs = [-5.14, -4.8, -4.5, -4.2, -3.85, -3.5, -3.1, -2.7, -2.25, -1.8, -1.3, -0.72]
    us = [-1, -0.88, -0.72, -0.58, -0.42, -0.2, 0, 0.2, 0.42, 0.58, 0.72, 0.88, 1]
    rows = []
    for z in zs:
        row = []
        for u in us:
            x, y, zz = pelt_point(u, z)
            k = 0.05 * noise.noise(Vector((x * 1.4, y * 1.4, z * 1.4)))
            edge = max(0.0, abs(u) - 0.8) * 5
            row.append((x + math.copysign(k * (1 + 2 * edge), u or 1), y + k + edge * 0.14 * noise.noise(Vector((z * 2.6, u, 9.0))), zz))
        rows.append(row)
    # Turned, so that the hair runs down its sides.
    rows = [list(r) for r in zip(*rows)]
    add(lined(grid("pelt", rows, m["pelt"], 0.14, outward=(0, -1.5, -2.9), tile=m["pelt"]["tile"]), m["raw"], m["raw"]))
    for i, x in enumerate((-1.25, -0.75, -0.25, 0.25, 0.75, 1.25)):
        y = 2.36 - 0.2 * abs(x) ** 2 * 0.5
        add(cord(f"cantle_lace{i}", [(x, y - 0.32, -4.92), (x, y + 0.12, -5.0), (x * 1.02, y + 0.18, -5.24), (x * 1.02, y - 0.12, -5.44)], 0.075, m["raw"], 4, 1))


# --- the back -----------------------------------------------------------------------------------------------------------------------------

def hips(m, add):
    """The pelvis behind the saddle: the backbone's own bone, two wings, the sockets of the legs and the two prongs over the wheel."""
    b = m["old"]
    parts = [limb("sacrum", [(0, 1.45, -4.95, 0.55, 0.45), (0, 1.9, -5.6, 0.8, 0.5), (0, 2.5, -6.2, 0.5, 0.42)], b, 10, 3)]
    for s in (-1, 1):
        parts += [limb("neck", [(s * 0.3, 1.85, -5.5, 0.55), (s * 1.05, 1.6, -5.7, 0.42), (s * 1.52, 0.66, -5.85, 0.6)], b, 10, 3),
                  limb("wing", [(s * 0.95, 1.5, -5.7, 0.36, 0.3), (s * 1.42, 2.0, -5.8, 0.52, 0.2), (s * 1.72, 2.62, -5.95, 0.6, 0.16), (s * 1.82, 2.95, -6.0, 0.42, 0.14)], b, 10, 3, up=(s, 0, 0)),
                  limb("prong", [(s * 1.42, 0.65, -6.05, 0.42), (s * 1.38, 1.05, -6.7, 0.3), (s * 1.24, 1.55, -7.4, 0.29), (s * 1.1, 1.85, -7.75, 0.4)], b, 10, 3)]
    ob = fuse("hips", parts, b, 0.11, 520, 3, 0.07, 0.8, 5.0)
    add(ob)


def band(name, m, at, way, across, along):
    """An iron band round the mouth of a sleeve: its half widths across x and square to that."""
    return hoop(name, tuple(V(at) - V(way).normalized() * 0.03), tuple(way), along - 0.02, 0.08, m["iron"], 11, 3, (across - 0.02) / (along - 0.02))


def hind_legs(m, add):
    """What stands fast of the beast's crouching hind legs: the thighs from the pelvis down to the knees on the boughs' ends, and behind each a horn
    lashed under the pelvis, for the spring to slide in."""
    b = m["old"]
    x, y, z = KNEE
    for s in (-1, 1):
        thigh = [limb("shaft", [(s * 1.62, 0.35, -5.8, 0.5), (s * 1.77, -0.6, -5.22, 0.38), (s * 1.87, -1.7, -4.5, 0.34), (s * 1.9, -2.6, -3.92, 0.4), (s * x, -3.15, -3.55, 0.5)], b, 10, 4),
                 blob("ball", (s * 1.55, 0.42, -5.85), (0.55, 0.55, 0.55), b), blob("spur", (s * 2.0, 0.2, -5.95), (0.3, 0.45, 0.4), b),
                 blob("knuckle_a", (s * (x - 0.24), y + 0.12, z), (0.3, 0.46, 0.5), b), blob("knuckle_b", (s * (x + 0.24), y + 0.12, z), (0.3, 0.46, 0.5), b)]
        ob = fuse(f"thigh{s}", thigh, b, 0.1, 225, 3, 0.07, 0.6, 2.0 + s)
        vary(ob, RNG, (0.9, 1.0))
        add(ob)
        add(cylinder(f"knee_pin{s}", (s * (x + 0.02), y, z), 0.17, 1.3, m["iron"], axis="x", segments=8, bevel=0.0))
        add(cylinder(f"knee_nut{s}", (s * (x + 0.64), y, z), 0.32, 0.2, m["worn"], axis="x", segments=6, bevel=0.0))
        root, mouth = SPRING[3], SPRING[1]
        horn = [(*spring_at(root + (mouth - root) * t, s), r) for t, r in ((0, 0.38), (0.35, 0.43), (0.7, 0.47), (1.0, 0.51))]
        add(limb(f"spring_horn{s}", horn, m["horn"], 9, 3, rough=0.06, size=0.4, seed=2.0 + s, round_=0.0))
        end = V(spring_at(mouth, s))
        way = (end - V(spring_at(mouth + 2, s))).normalized()
        add(band(f"horn_mouth{s}", m, end, way, 0.5, 0.5))
        add(limb(f"horn_dark{s}", [(*end, 0.46), (*(end + way * 0.05), 0.46)], m["hole"], 9, 1, round_=0.0))
        add(wrap(f"horn_tie{s}", spring_at(47.5, s), V(spring_at(48.5, s)) - V(spring_at(46.5, s)), 0.42, m["raw"], 1, 0.4, 9, rng=RNG))
    # The hide boot over the joint the drive shaft swings in.
    add(limb("boot", [(-0.92, -2.79, -2.72, 0.27), (-0.92, -2.8, -2.95, 0.35), (-0.92, -2.8, -3.2, 0.35), (-0.93, -2.82, -3.42, 0.25)], m["tar"], 7, 2, round_=0.0))


def build_arm(m):
    """What goes down with the rear axle, swinging about the knees: the shins with their heels, the hock irons, the axle, the springs' stacks of hide
    discs on the heels, as long as the longest forks draw them out of their horns, and the drive shaft with its bevel box on the hub."""
    parts, rng = [], random.Random(6)
    add = parts.append
    b = m["old"]
    x, y, z = KNEE
    for s in (-1, 1):
        shin = [limb("shaft", [(s * x, y, z, 0.42), (s * 1.86, -3.37, -4.1, 0.33), (s * 1.78, -3.22, -5.2, 0.3), (s * 1.68, -3.1, -6.3, 0.4), (s * 1.62, -3.06, -6.9, 0.45)], b, 10, 4),
                limb("heel", [(s * 1.62, -2.92, -7.0, 0.42), (s * 1.63, -2.6, -7.42, 0.36), (s * 1.63, -2.36, -7.72, 0.4)], b, 8, 3)]
        ob = fuse(f"shin{s}", shin, b, 0.1, 205, 3, 0.07, 0.6, 6.0 + s)
        vary(ob, rng, (0.9, 1.0))
        add(ob)
        add(limb(f"hock_iron{s}", [(s * 1.69, -3.09, -6.4, 0.51), (s * 1.62, -3.09, -6.95, 0.52), (s * 1.62, -3.12, -7.32, 0.45), (s * 1.62, -3.12, -7.44, 0.3)], m["iron"], 8, 1, round_=0.0))
        add(cylinder(f"axle_nut{s}", (s * 2.16, AXLE_Y, REAR_AXLE[2]), 0.36, 0.22, m["worn"], axis="x", segments=6, bevel=0.0))
        low, high, n = SPRING[0], SPRING[2], 7
        discs = []
        for k in range(n):
            a, step, r = low + (high - low) * k / n, (high - low) / n, 0.42 - 0.08 * k / n + 0.02 * math.sin(k * 2.1 + s)
            discs += [(a + 0.02 * step, 0.28), (a + 0.2 * step, r), (a + 0.84 * step, r)] if k % 2 else [(a + 0.05 * step, 0.28), (a + 0.52 * step, r + 0.02)]
        add(limb(f"spring{s}", [(*spring_at(a, s), r) for a, r in [(low - 1, 0.4)] + discs + [(high, 0.29)]], m["tar"], 7, 1, round_=0.0))
        foot = V(spring_at(low, s))
        add(revolve(f"spring_foot{s}", tuple(foot), tuple(V(spring_at(low + 2, s)) - foot), [(-0.34, 0.24), (-0.12, 0.47), (0.03, 0.47)], m["iron"], 8))
    add(cylinder("rear_axle", REAR_AXLE, 0.2, 4.3, m["iron"], axis="x", segments=8, bevel=0.0))
    # Inside the right shin.
    add(limb("shaft", [(-0.92, -2.78, -2.75, 0.17), (-1.04, -3.08, -6.6, 0.17)], m["iron"], 7, 1, round_=0.0))
    add(cylinder("bevel_box", (-1.04, AXLE_Y, REAR_AXLE[2]), 0.62, 0.46, m["worn"], axis="x", segments=10, bevel=0.0))
    add(cylinder("bevel_neck", (-1.04, -3.07, -6.3), 0.27, 0.6, m["worn"], axis="z", segments=8, bevel=0.0))
    return parts


def on_arc(centre, x, r, a):
    """The game point at x across, r from a wheel's axle at centre, a degrees round it (0 ahead, 90 up)."""
    a = math.radians(a)
    return (centre[0] + x, centre[1] + r * math.sin(a), centre[2] + r * math.cos(a))


def over_wheel(centre, r, a0, a1):
    """The way of a shoulder blade bent over a wheel (see shoulder_blade): r from the axle's place centre, from a0 to a1 degrees round it."""
    return lambda x, t, lift: on_arc(centre, x, r + lift, a0 + (a1 - a0) * t)


def shoulder_blade(name, mat, place, wide, tris, seed, left=1, ridge=1.0, hole=None):
    """A shoulder blade. place(x, t, lift) gives the game point x across it, t of the way from its socket (0) to its broad edge (1), lift out of
    its face; wide is its half width at the edge. It is a left (1) or a right one (-1), so one border is straight and the other bulges; a high
    ridge divides its outer face, a corner is broken off, a crack runs in from the edge, and hole (across, along, size) is worn through its
    thin part."""
    widths = [(0.0, 0.40), (0.1, 0.30), (0.22, 0.36), (0.5, 0.68), (0.8, 0.96), (0.93, 1.0), (1.0, 0.9)]

    def width(t):
        t = min(1.0, max(0.0, t))
        i = next(k for k in range(len(widths) - 1) if widths[k][0] <= t <= widths[k + 1][0])
        (ta, a), (tb, b) = widths[i], widths[i + 1]
        return wide * (a + (b - a) * (t - ta) / (tb - ta))

    def at(u, t, lift=0.0):
        w = width(t)
        x = u * w * (1 + 0.08 * noise.noise(Vector((t * 5, u, seed)))) + left * 0.12 * wide * math.sin(math.pi * min(1.0, t))
        bite = 0.13 * max(0.0, u * left - 0.4) / 0.6 * max(0.0, t - 0.75) / 0.25      # the broken corner
        end = 0.03 * (1 + noise.noise(Vector((u * 2.6, seed, 1.0)))) if t > 0.99 else 0
        return place(x, t * (1 - 0.07 * u * left * t) + end - bite, lift - 0.34 * u * u * w / wide)
    n, out = 14, lambda t: (V(place(0, t, 1)) - V(place(0, t, 0))).normalized()
    plate = grid("plate", [[at(-1 + k / 4, i / n) for k in range(9)] for i in range(n + 1)], mat, 0.26, outward=place(0, 0.5, -3), even=False)
    line = [(0.02, 0.1), (0.1, 0.62), (0.28, 0.68), (0.55, 0.46), (0.88, 0.1)]
    parts = [plate, limb("ridge", [(*at(-0.18, t, h * 0.42 * ridge), 0.12, 0.1 + h * 0.6 * ridge) for t, h in line], mat, 8, 3, up=out(0)),
             limb("lip", [(*at(-0.18, t, h * 0.92 * ridge), 0.22, 0.13) for t, h in line[:4]], mat, 8, 3, up=out(0)),
             blob("socket", place(0, 0, 0.02), (0.6, 0.42, 0.42), mat)]
    for u in (-0.97, 0.97):
        parts.append(limb("border", [(*at(u, t, -0.05), 0.17) for t in (0.08, 0.3, 0.55, 0.74 if u * left > 0 else 0.95)], mat, 8, 3))
    ob = fuse(name, parts, mat, 0.105, tris, 2, 0.06, 0.6, seed)
    cuts = [limb("crack", [(*at(u, t), 0.05, 0.6) for u, t in ((0.12, 0.99), (0.2, 0.9), (0.12, 0.82), (0.24, 0.72))], mat, 4, 1, up=out(0.8), round_=0.0)]
    if hole:
        u, t, size = hole
        c, o = V(at(u, t)), out(t)
        x = (V(place(1, t, 0)) - V(place(0, t, 0))).normalized()
        y = o.cross(x)
        ring = [(size * (1 + 0.45 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, seed)))), a) for a in (math.tau * k / 9 for k in range(9))]
        rows = [[tuple(c + o * h + (x * math.cos(a) * 0.75 + y * math.sin(a) * 1.25) * q) for q, a in ring] for h in (-0.7, 0.7)]
        cuts.append(capped("hole", rows, mat))
    return cut(ob, *cuts, solver="MANIFOLD")


def rear_guard(m, add):
    """A shoulder blade over the rear wheel, its neck under an iron strap between the pelvis's prongs."""
    add(shoulder_blade("rear_blade", m["old"], over_wheel(REAR_BUMP, GUARD_R, 92, 150), 1.45, 340, 4.0, ridge=0.5, hole=(0.45, 0.72, 0.26)))
    add(bar("guard_strap", (-1.42, 1.98, -7.62), (1.42, 1.98, -7.62), 0.5, 0.16, m["iron"], up=(0, 1, -0.25), edge=0.03))
    for s in (-1, 1):
        add(wrap(f"guard_tie{s}", (s * 1.17, 1.72, -7.55), (0, 0.5, -0.87), 0.36, m["raw"], 2, 0.24, 8, rng=RNG))


def bedroll(m, add):
    """A blanket rolled up on the rear shoulder blade, two broad straps round it down to the pelvis."""
    cx, cy, cz = ROLL

    def turn(x, a, r):
        r *= (0.88 if abs(x) == 0.45 else 1.0) * (1 + 0.05 * noise.noise(Vector((x * 2, math.cos(a) * 1.2, math.sin(a) * 1.2))))
        return (cx + x * ROLL_X, cy + r * math.sin(a), cz + r * math.cos(a))
    lines = (-0.96, -0.82, -0.72, -0.57, -0.45, -0.33, 0.33, 0.45, 0.57, 0.72, 0.82, 0.96)
    rows = [[turn(x, math.tau * k / 12, ROLL_R * (0.96 if abs(x) == 0.96 else 1.0)) for k in range(12)] for x in lines]
    for i, (a, b) in enumerate(((0, 1), (1, 2), (2, 9), (9, 10), (10, 11))):
        add(grid(f"bedroll{i}", rows[a:b + 1], m["stripe" if i in (1, 3) else "cloth"], closed=True, outward=ROLL))
    for s in (-1, 1):
        add(revolve(f"roll_dark{s}", turn(s * 0.9, 0, 0), (s, 0, 0), [(0.0, ROLL_R * 0.95), (0.02, 0.02)], m["hole"], 12, caps=False))
        n = 18
        way = [(math.tau * (2.2 * i / n + 0.35) * s, 0.16 + (ROLL_R * 0.93 - 0.16) * i / n) for i in range(n + 1)]
        edge = [[(cx + x * ROLL_X * (1 + 0.03 * noise.noise(Vector((i * 0.4, s, 5)))), cy + r * math.sin(a), cz + r * math.cos(a)) for i, (a, r) in enumerate(way)] for x in (s * 0.9, s * 1.0)]
        add(grid(f"roll_edge{s}", edge, m["cloth"], 0.15, outward=ROLL, even=False))
    for s in (-1, 1):
        x = s * 0.45 * ROLL_X
        ring = [(x + 0.03 * math.sin(3 * a), cy + (ROLL_R * 0.93) * math.sin(a), cz + (ROLL_R * 0.93) * math.cos(a), 0.16, 0.07) for a in (math.tau * k / 9 for k in range(10))]
        add(limb(f"roll_strap{s}", ring, m["raw"], 4, 1, up=(0, 0, 1), round_=0.0))
        add(limb(f"roll_stay{s}", [(x, cy + 0.3, cz + ROLL_R * 0.95, 0.16, 0.07), (s * 1.1, 2.15, -7.4, 0.16, 0.07), (s * 1.22, 1.5, -7.1, 0.16, 0.07)], m["raw"], 5, 2, up=(0, 1, 1), round_=0.0))


def build_body(m):
    parts = []
    add = parts.append
    gaps = backbone(m, add)
    head(m, add)
    ribs(m, add)
    cradle(m, add)
    pegs(m, add)
    tank(m, add, gaps)
    saddle(m, add)
    hips(m, add)
    hind_legs(m, add)
    rear_guard(m, add)
    bedroll(m, add)
    return parts


# --- the fork -----------------------------------------------------------------------------------------------------------------------------

def skull(m, add):
    """The beast's skull over the fork, its face down as it charged: a broad brow, sockets with thick rims, cheekbones, a long nose, its upper
    teeth; the lamp set in a hole sawn into its forehead. The bone split from the hole down the nose and is laced shut with raw hide."""
    b = m["bone"]
    stations = [(-0.25, 0.85, -1.25, -0.35), (0.15, 1.32, -1.8, -0.03), (0.75, 1.42, -2.05, 0.05), (1.5, 1.3, -2.05, 0.05), (2.2, 1.06, -1.9, 0.0),
                (3.0, 0.84, -1.65, -0.06), (3.8, 0.7, -1.35, -0.1), (4.4, 0.7, -1.05, -0.12), (4.85, 0.6, -0.85, -0.2), (5.1, 0.34, -0.7, -0.34)]
    main = limb("main", [(*face(0, s, (h0 + h1) / 2), w, (h1 - h0) / 2) for s, w, h0, h1 in stations], b, 16, 3, up=tuple(OUT), round_=0.15)
    parts = [main, limb("brow", [(*face(x, 0.12 + 0.1 * abs(x), -0.32), r) for x, r in ((-1.55, 0.42), (-0.8, 0.42), (0, 0.5), (0.8, 0.42), (1.55, 0.42))], b, 8, 3)]
    for s in (-1, 1):
        out = Vector((s * 0.9, 0, 0)) + OUT * 0.42 + DOWN * 0.12
        parts += [hoop("socket", face(s * 1.36, 1.85, -0.62), out, 0.62, 0.21, b, 16, 6, 0.92),
                  limb("cheek", [(*face(s * 1.42, 2.45, -1.1), 0.24), (*face(s * 1.66, 1.6, -1.5), 0.2), (*face(s * 1.56, 0.7, -1.55), 0.24), (*face(s * 1.2, 0.1, -1.2), 0.3)], b, 8, 3),
                  limb("crest", [(*face(s * 1.2, 2.5, -0.95), 0.26), (*face(s * 0.95, 3.2, -0.95), 0.2), (*face(s * 0.72, 4.0, -0.75), 0.16)], b, 8, 3),
                  limb("nose", [(*face(s * 0.26, 2.5, -0.02), 0.26, 0.16), (*face(s * 0.24, 3.4, -0.04), 0.24, 0.16), (*face(s * 0.16, 4.15, 0.0), 0.12, 0.1)], b, 8, 3, up=tuple(OUT)),
                  limb("core", [(*face(s * 1.2, 0.3, -0.4), 0.55), (*face(s * 1.95, 0.25, -0.52), 0.4)], b, 10, 2)]
        for i in range(4):
            parts.append(blob("tooth", face(s * (0.86 - 0.07 * i), 2.35 + 0.42 * i, -1.78 + 0.13 * i), (0.2, 0.2, 0.42), b, ((1, 0, 0), DOWN, OUT), 1))
    ob = fuse("skull", parts, b, 0.1, 1050, 2, 0.08, 0.6, 3.0)
    # The sockets, the nose, the lamp's hole and the split.
    cutters = []
    for s in (-1, 1):
        out = (Vector((s * 0.9, 0, 0)) + OUT * 0.42 + DOWN * 0.12).normalized()
        cutters.append(limb("eye", [(*(V(face(s * 1.36, 1.85, -0.62)) + out * d), r) for d, r in ((-0.85, 0.3), (-0.55, 0.52), (0.0, 0.5), (0.6, 0.62))], b, 14, 2, round_=0.0))
    cutters.append(limb("nostril", [(*face(0, 3.95, 0.0), 0.16, 0.5), (*face(0, 4.4, -0.05), 0.42, 0.5), (*face(0, 4.8, -0.15), 0.3, 0.45)], b, 10, 3, up=tuple(OUT)))
    axis = lamp_axis()
    cutters.append(prism("lamp_hole", V(LAMP) + axis * 0.55, axis, [(0.95 * math.cos(a), 0.95 * math.sin(a)) for a in (math.tau * k / 16 for k in range(16))], 1.25))
    split = [(0.34, 2.0), (0.5, 2.35), (0.36, 2.62), (0.52, 2.95), (0.42, 3.25), (0.5, 3.5)]
    cutters.append(limb("split", [(*face(x, s, 0.0), 0.075 - 0.01 * i, 0.55) for i, (x, s) in enumerate(split)], b, 4, 1, up=tuple(OUT), round_=0.0))
    cut(ob, *cutters, inside=m["hole"], solver="MANIFOLD")
    add(ob)
    bpy.context.view_layer.update()
    for i, (x, s, w, turn) in enumerate(((0.42, 2.46, 0.27, 0.06), (0.44, 2.78, 0.25, -0.05), (0.47, 3.12, 0.22, 0.1))):
        a, c = (V(drop(ob, face(x + e * w, s + e * turn, 1.5), -OUT)) for e in (-1, 1))
        way = [(a, -0.14), (a, 0.02), (a.lerp(c, 0.25), 0.1), (a.lerp(c, 0.75), 0.1), (c, 0.02), (c, -0.14)]
        add(limb(f"lacing{i}", [(*(p + OUT * h), 0.045, 0.085) for p, h in way], m["raw"], 5, 1, up=tuple(DOWN), round_=0.0))


def lamp_axis():
    """The way the lamp's glass faces: out of the forehead, a little up."""
    return Vector((0, 0.34, 0.94)).normalized()


# The middle of the lamp's glass.
LAMP = tuple(POLL + DOWN * 1.28 + OUT * -0.28)


def lamp(m, add):
    axis = lamp_axis()
    c = V(LAMP)
    add(revolve("lamp_can", tuple(c - axis * 0.5), tuple(axis), [(-0.55, 0.45), (0.0, 0.7), (0.62, 0.72), (0.66, 0.9), (0.84, 0.9), (0.86, 0.68), (0.5, 0.66)], m["iron"], 18, caps=False))
    add(revolve("lamp_glass", tuple(c - axis * 0.08), tuple(axis), [(0.0, 0.69), (0.1, 0.5), (0.14, 0.02)], m["glass"], 18, caps=False))
    u = Vector((1, 0, 0))
    v = axis.cross(u)
    for i, (x, h) in enumerate(((-0.27, 0.78), (0.24, 0.8))):       # two bars before the glass, not quite straight
        add(bar(f"lamp_guard{i}", tuple(c + axis * 0.33 + u * x - v * h), tuple(c + axis * 0.33 + u * (x * 0.8 + 0.05) + v * h), 0.13, 0.12, m["iron"], up=tuple(axis), edge=0.0))


# The left horn: out of the brow, back over the bars and up, its tip turning ahead again.
HORN = [(1.5, 5.72, 6.62, 0.60), (2.35, 5.72, 6.35, 0.58), (3.1, 5.92, 5.75, 0.52), (3.6, 6.5, 5.25, 0.44), (3.72, 7.25, 5.12, 0.33), (3.6, 7.95, 5.4, 0.21), (3.45, 8.32, 5.72, 0.13), (3.42, 8.4, 5.8, 0.05)]


def horns(m, add):
    """A whole horn on the left, its tip worn blunt; the right one is broken off half way, an iron band keeps it from splitting on."""
    add(limb("horn_l", HORN, m["horn"], 10, 3, rough=0.06, size=0.5, round_=0.0))
    right = [(-x, y, z, r) for x, y, z, r in HORN[:4]] + [(-3.74, 7.3, 5.12, 0.37)]
    ob = limb("horn_r", right, m["horn"], 10, 3, rough=0.06, size=0.5, seed=4.0, round_=0.0)
    end, way = V(right[-1][:3]), (V(right[-1][:3]) - V(right[-2][:3])).normalized()
    up = (Vector((0, 0, -1)) + way * way.z).normalized()
    side = way.cross(up)
    # It broke in three faces: a slanting one, a bite out of it, a splinter left standing on the outside.
    square = [(-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)]
    cuts = []
    for back, u, w in ((0.42, 0.55, 0.35), (0.3, -0.75, 0.2), (0.12, 0.1, -1.1)):
        normal = (way + up * u + side * w).normalized()
        cuts.append(prism("break", end - way * back + normal * 0.9, normal, square, 0.9, m["bone"]))
    add(cut(ob, *cuts, inside=m["bone"], solver="MANIFOLD"))
    add(hoop("horn_band", tuple(V(right[3][:3]) - way * 0.05), tuple(way), 0.46, 0.12, m["iron"], 11, 4))


def on_leg(s, y, dx=0.0, dz=0.0):
    """The middle of a foreleg at a height."""
    return (s * (leg_x(y) + dx), y, fork_z(y) + dz)


def forelegs(m, add):
    """The fork's two forelegs to below their middle joints: the upper bones in iron at the yokes, and round each joint a sleeve of raw hide, shrunk on
    hard, an iron band in its mouth."""
    b = m["old"]
    down = V(on_leg(0, -1)) - V(on_leg(0, 0))
    for s in (-1, 1):
        ob = limb(f"fore{s}", [(*on_leg(s, y), r) for y, r in ((4.42, 0.42), (3.7, 0.38), (2.8, 0.32), (1.9, 0.35), (1.2, 0.42))], b, 7, 2, rough=0.07, size=0.7, seed=s)
        vary(ob, RNG, (0.9, 1.0))
        add(ob)
        sleeve = ((1.42, 0.42, 0.43), (1.05, 0.46, 0.52), (0.3, 0.43, 0.52), (-0.6, 0.45, 0.55))
        add(limb(f"sleeve{s}", [(*on_leg(s, y), rx, rz) for y, rx, rz in sleeve], m["raw"], 10, 2, up=(0, 0, 1), rough=0.07, size=0.4, seed=3.0 + s, round_=0.0))
        add(band(f"sleeve_mouth{s}", m, on_leg(s, -0.6), down, 0.45, 0.55))
        add(wrap(f"sleeve_tie{s}", on_leg(s, 1.26), (0, 1, -0.27), 0.43, m["raw"], 2, 0.22, 8, squash=1.12, rng=RNG, up=(0, 0.27, 1)))
    for name, y, h in (("yoke_low", 1.5, 0.42), ("yoke_top", 3.86, 0.36)):
        zc, wide = fork_z(y + h / 2), leg_x(y + h / 2)
        pts = [(sx * x, yy, zc + dz) for sx in (-1, 1) for yy in (y, y + h) for x, dz in ((wide + 0.48, 0.3), (wide + 0.48, -0.35), (wide + 0.12, 0.58), (wide, -0.62), (0.6, -0.86), (0.3, 0.6))]
        add(hull(name, pts, m["iron"], 0.0))
    # The brackets the skull sits on.
    for s in (-1, 1):
        add(limb(f"bracket_top{s}", [(s * 0.75, 4.05, 5.8, 0.2, 0.12), (s * 0.8, 4.35, 6.4, 0.2, 0.12), (*face(s * 0.75, 1.2, -1.75), 0.2, 0.12)], m["iron"], 6, 2, round_=0.0))
        add(limb(f"bracket_low{s}", [(s * 0.7, 1.75, 6.5, 0.2, 0.13), (s * 0.68, 2.25, 7.0, 0.18, 0.13), (*face(s * 0.6, 2.5, -1.6), 0.2, 0.13)], m["iron"], 6, 2, round_=0.0))


def build_legs(m):
    """What goes down with the front wheel, turning with the fork: the forelegs' shanks, long enough to stay in their sleeves on the longest forks, the
    iron shoes on them and the axle."""
    parts, rng = [], random.Random(5)
    add = parts.append
    b = m["old"]
    for s in (-1, 1):
        # Straight as far as it slides.
        shank = [limb("shaft", [(s * min(1.93, leg_x(y)), y, fork_z(y), rx, rz) for y, rx, rz in ((1.05, 0.27, 0.3), (0.4, 0.3, 0.34), (-0.6, 0.31, 0.34), (-1.5, 0.33, 0.36), (-2.3, 0.46, 0.46))], b, 10, 4, up=(0, 0, 1)),
                 blob("knuckle_a", on_leg(s, -2.4, -0.2), (0.27, 0.46, 0.46), b), blob("knuckle_b", on_leg(s, -2.4, 0.24), (0.27, 0.46, 0.46), b)]
        ob = fuse(f"shank{s}", shank, b, 0.1, 205, 3, 0.06, 0.7, 1.0 + s)
        vary(ob, rng, (0.9, 1.0))
        add(ob)
        add(limb(f"shoe{s}", [(*on_leg(s, -2.42), 0.58, 0.57), (*on_leg(s, -2.7), 0.56, 0.56), (*on_leg(s, -3.1), 0.44, 0.51), (*on_leg(s, -3.42), 0.36, 0.42), (*on_leg(s, -3.52), 0.23, 0.28)], m["iron"], 8, 1, up=(0, 0, 1), round_=0.0))
        add(cylinder(f"nut{s}", (s * 1.95, AXLE_Y, FRONT_AXLE[2]), 0.32, 0.3, m["worn"], axis="x", segments=6, bevel=0.0))
    add(cylinder("axle", FRONT_AXLE, 0.2, 4.1, m["iron"], axis="x", segments=8, bevel=0.0))
    return parts


def bars(m, add):
    """The first vertebra after the skull stands on the steering's stem, its broad wings hold the bars: two thigh bones lashed to them, wound
    in hide from there to the knuckles, an iron lever before each grip."""
    b = m["bone"]
    x, y, z = GRIP
    atlas = vertebra("atlas", b, 0.55, 0.95, 280, 12)
    along = Vector((0, 0.72, 0.69)).normalized()
    ob = put(atlas, (0, 4.72, 4.92), (1, 0, 0), Vector((1, 0, 0)).cross(along) * -1, along, 1.22)
    apply(ob)
    bpy.data.objects.remove(atlas)
    add(ob)
    add(limb("stem", [(0, 3.9, 5.05, 0.36), (0, 4.5, 4.98, 0.3), (0, 5.3, 5.45, 0.26), (*face(0, 0.4, -1.1), 0.26)], m["iron"], 8, 2, round_=0.0))
    for s in (-1, 1):
        add(limb(f"bar{s}", [(s * 0.55, y + 0.62, 4.86, 0.36), (s * 1.1, y + 0.45, 4.4, 0.31), (s * 1.75, y + 0.12, 3.5, 0.27), (s * x, y, z, 0.27), (s * 3.15, y + 0.02, z - 0.75, 0.3)], m["tar"], 7, 2, round_=0.2))
        parts = [limb("shaft", [(s * 3.0, y + 0.02, z - 0.6, 0.27), (s * 3.42, y + 0.03, z - 1.02, 0.36)], b, 9, 2),
                 blob("knuckle_a", (s * 3.68, y + 0.06, z - 1.0), (0.3, 0.34, 0.32), b), blob("knuckle_b", (s * 3.36, y + 0.06, z - 1.32), (0.3, 0.34, 0.32), b)]
        add(fuse(f"bar_end{s}", parts, b, 0.08, 110, 2, 0.05, 0.6, s))
        way = (s * 0.7, 0, -0.71)
        add(wrap(f"grip{s}", (s * (x + 0.06), y, z - 0.06), way, 0.27, m["raw"], 2, 0.3, 7, rng=RNG))
        add(wrap(f"bar_tie{s}", (s * 0.98, y + 0.52, 4.5), (s * 0.55, -0.15, -0.8), 0.38, m["raw"], 2, 0.3, 8, squash=1.2, rng=RNG))
        add(limb(f"lever{s}", [(s * 3.4, y - 0.3, z - 0.85, 0.1, 0.07), (s * 3.12, y - 0.42, z - 0.25, 0.1, 0.07), (s * 2.3, y - 0.38, z + 0.65, 0.1, 0.07), (s * 1.7, y - 0.12, z + 1.2, 0.1, 0.08)], m["iron"], 5, 2, round_=0.0))


def front_guard(m, add):
    """A shoulder blade over the front wheel, its neck ahead, its broad edge under the skull, on an iron tongue from the lower yoke."""
    add(shoulder_blade("front_blade", m["old"], over_wheel(FRONT_BUMP, GUARD_R, 38, 94), 1.28, 340, 2.0, ridge=0.45))
    add(limb("guard_tongue", [(0, 1.6, 6.2, 0.42, 0.12), (0, 1.88, 7.0, 0.42, 0.12), (*on_arc(FRONT_BUMP, 0, 4.38, 80), 0.42, 0.11), (*on_arc(FRONT_BUMP, 0, 4.32, 72), 0.34, 0.09)], m["iron"], 6, 2, round_=0.0))
    add(bolts("guard_bolts", [(on_arc(FRONT_BUMP, x, 4.45, a), on_arc((0, 0, 0), 0, 1, a)) for x, a in ((-0.2, 80), (0.2, 77))], m["worn"], 0.14, 0.1))


def build_fork(m):
    parts = []
    add = parts.append
    skull(m, add)
    lamp(m, add)
    horns(m, add)
    forelegs(m, add)
    bars(m, add)
    front_guard(m, add)
    return parts


# --- what joins an engine to the frame ----------------------------------------------------------------------------------------------------

def exhaust(m, add, side):
    """The one exhaust along a side (-1 the right): from the collector behind the rider's foot out round the shin and back to a flared mouth beyond
    the hub, hung by a strap from the knee's pin. Returns the collector's mouth."""
    ex, ey, ez = EXHAUST_END
    start = (side * 2.42, -4.42, -3.0)
    add(limb("tail", [(*start, 0.29), (side * 2.5, -4.44, -4.0, 0.29), (side * 2.68, -4.42, -5.0, 0.31)], m["pipe"], 9, 2, round_=0.0))
    a, b = V((side * 2.67, -4.42, -4.9)), V((-side * ex, ey, ez))
    n = (b - a).length
    ob = revolve("mouth", tuple(a), tuple(b - a), [(0.0, 0.34), (0.12, 0.36), (0.3 * n, 0.42), (0.62 * n, 0.5), (0.92 * n, 0.57), (n, 0.64)], m["pipe"], 12, thickness=0.09)
    add(lined(crumple(ob, 0.05, 0.6, side), m["hole"], m["pipe"]))
    add(hoop("mouth_band", tuple(a + (b - a) * 0.04), tuple(b - a), 0.38, 0.1, m["iron"], 11, 4))
    x, y, z = KNEE
    add(limb("hanger", [(side * (x + 0.58), y + 0.05, z, 0.2, 0.06), (side * 2.7, y - 0.4, z - 0.03, 0.17, 0.06), (side * 2.82, -4.4, z - 0.06, 0.17, 0.06), (side * 2.5, -4.77, z - 0.08, 0.17, 0.06), (side * 2.15, -4.68, z - 0.08, 0.17, 0.06)],
             m["iron"], 5, 2, up=(1, 0, 0), round_=0.0))
    return start


def build_fitting(m, key):
    parts = []
    add = parts.append
    e = ENGINES[key]
    side, size, turn = e["side"], e["size"], -1 if e.get("turn") else 1
    stubs = [(p[0] * size * turn, BEARER_Y + e["up"] + p[1] * size, e["ahead"] + p[2] * size * turn) for p in e["stubs"]]
    start = exhaust(m, add, side)
    # Under the boughs from the other side, behind the engine, into the collector.
    across = [(-side * 2.2, -4.62, -2.0), (-side * 1.1, -4.88, -2.45), (side * 0.8, -4.88, -2.6), (side * 1.9, -4.62, -2.85), (side * 2.36, -4.44, -3.3)]
    beside = [(side * 2.58, -4.05, -1.45), (side * 2.52, -4.36, -2.0), start]

    def header(i, run, r=0.25):
        add(limb(f"header{i}", [(*p, r) for p in run], m["pipe"], 8, 2, round_=0.0))

    def sleeve(i, at, way, r=0.31):
        way = V(way).normalized()
        add(limb(f"sleeve{i}", [(*(V(at) - way * 0.2), r), (*(V(at) + way * 0.22), r)], m["iron"], 8, 1, round_=0.0))
    if key == "flattwin":
        for i, p in enumerate(stubs):
            header(i, [p] + (beside if p[0] * side > 0 else [(-side * 2.58, -4.05, -1.45)] + across))
            sleeve(i, p, (0, 0, -1))
    elif turn < 0:
        for s in (-1, 1):
            bank = sorted((p for p in stubs if p[0] * s > 0), key=lambda p: p[2])
            header(s + 1, [(s * 2.62, -3.95, bank[-1][2] - 0.1), (s * 2.6, -3.95, -1.1)] + (beside if s == side else [(s * 2.58, -4.05, -1.45)] + across))
            for i, p in enumerate(bank):
                # The hindmost of the six goes over the rider's toes first.
                run = [p, (s * 2.5, p[1] - 0.06, 0.5), (s * 2.62, -3.42, 0.95), (s * 2.62, -3.92, 1.0)] if p[2] < 0.6 else [p, (s * 2.55, -3.32, p[2] + 0.05), (s * 2.62, -3.92, p[2])]
                header(f"{s}{i}", run, 0.17)
        # The blocks its sump lies on.
        top = BEARER_Y + e["up"] + 0.78 * size
        for i, z in enumerate((BEARERS[0] - 0.18, BEARERS[1])):
            add(hull(f"block{i}", [(x, y, z + dz) for y, w in ((BEARER_Y - 0.1, 1.0), (top, 0.62)) for x in (-w, w) for dz in (-0.24, 0.24)], m["pole"], 0.0))
    elif key == "thumper":
        # Its silencer stands under the tank: a bend leads out between the ribs and down before the foot.
        x, y, z = stubs[0]
        header(0, [(x, y - 0.12, z), (x + 0.05, y + 0.2, z - 0.1), (1.72, y + 0.3, 2.02), (2.3, y - 0.05, 1.95), (2.6, -1.6, 1.75), (2.62, -3.2, 1.45), (2.6, -3.93, 0.7), (2.6, -3.95, -1.1)] + beside, 0.23)
        add(box("gear_case", (-1.0, -3.75, -2.6), (0.0, -2.5, -1.95), m["worn"], 0.08))
    else:
        for i, p in enumerate(stubs):
            sleeve(i, p, (0, 0, -1), 0.27 if size < 0.75 else 0.32)
            if key == "four":
                header(i, [p, (-1.12, -4.12, -2.1), (-1.55, -4.62, -2.65), (-2.36, -4.44, -3.3)], 0.24)
            elif p[0] < 0:
                header(i, [p, (-1.22, -3.92, -1.2), (-1.15, -4.2, -1.95), (-1.2, -4.6, -2.5), (-1.75, -4.66, -2.85), (-2.36, -4.44, -3.35)], 0.2)
            else:
                header(i, [p, (p[0] * 0.95, -3.92, -1.2), (p[0] * 0.8, -4.2, -1.95), (0.1, -4.68, -2.45), (-0.95, -4.76, -2.6), (-1.75, -4.66, -2.85), (-2.36, -4.44, -3.35)], 0.2)
        if key == "four":
            # Its pan is shallow ahead: a block fills up to it.
            add(hull("block", [(x, y, BEARERS[0] - 0.1 + dz) for y, w in ((BEARER_Y - 0.1, 1.05), (-3.6, 0.8)) for x in (-w, w) for dz in (-0.24, 0.24)], m["pole"], 0.0))
    if e["back"]:
        # The drive from its gears to the shaft.
        x, y, z = e["back"]
        add(limb("drive", [(x, y, z, 0.42), (x, y, z - 0.35, 0.36), (-0.75, (y - 2.8) / 2, min(z - 0.7, -2.55), 0.24), (-0.92, -2.8, -3.05, 0.24)], m["iron"], 8, 2, round_=0.0))
    return parts


# --- the scrap armour ---------------------------------------------------------------------------------------------------------------------

# A leg guard's two ribs in its own plane: across (+ outward), up, half width, half thickness.
GUARD_IN = [(-1.02, 3.2, 0.17, 0.14), (-1.12, 2.5, 0.22, 0.17), (-1.2, 1.3, 0.26, 0.2), (-1.22, 0.0, 0.27, 0.2), (-1.16, -1.4, 0.26, 0.2), (-1.04, -2.5, 0.22, 0.17), (-0.92, -3.15, 0.17, 0.14)]
GUARD_OUT = [(1.2, 3.12, 0.17, 0.14), (1.32, 2.5, 0.22, 0.17), (1.42, 1.3, 0.26, 0.2), (1.44, 0.0, 0.27, 0.2), (1.34, -1.4, 0.26, 0.2), (1.14, -2.5, 0.22, 0.17), (1.0, -3.1, 0.17, 0.14)]


def leg_guard(m, add, s):
    """What keeps bolts off a leg: a hide laced between two ribs that two bars hold apart; it stands before the knee and the engine's head on a stay
    from the frame's first rib and one from the bough."""
    middle = Vector((s * 3.36, -0.42, 2.92))
    across = Vector((s * 0.87, 0, -0.49)).normalized()
    up = Vector((0, 0.98, -0.2))
    up = (up - across * up.dot(across)).normalized()
    out = across.cross(up)
    out *= math.copysign(1, out.z)

    def at(a, b, h=0.0):
        return middle + across * a + up * b + out * (h - 0.16 * a * a)
    ribs = []
    for name, way in (("in", GUARD_IN), ("out", GUARD_OUT)):
        pts = [(a, b + RNG.uniform(-0.08, 0.08), w, h) for a, b, w, h in way]
        ob = limb(f"guard_{name}{s}", [(*at(a, b), w, h) for a, b, w, h in pts], m["bone"], 7, 3, up=tuple(out), rough=0.05, size=0.7, seed=(7.6 if name == "in" else 10.4) + 3 * s, round_=0.5)
        vary(ob, RNG, (0.92, 1.0))
        add(ob)
        ribs.append(spline(pts, 8))

    def edge(k, b):
        """Where rib k (0 the inner) is across at the height b."""
        (a0, b0, *_), (a1, b1, *_) = next((p, q) for p, q in zip(ribs[k], ribs[k][1:]) if q[1] <= b <= p[1])
        return a0 + (a1 - a0) * (b0 - b) / max(1e-6, b0 - b1)
    # The hide: drawn to the ribs at its holes, slack between them.
    holes = [1.9, 1.15, 0.4, -0.35, -1.1, -1.85]
    rows, lines = [], [2.28] + [b for pair in zip(holes, [(p + q) / 2 for p, q in zip(holes, holes[1:])] + [-2.25]) for b in pair]
    for b in lines:
        gap = 0.24 if b in holes else 0.36
        a0, a1 = edge(0, b) + gap, edge(1, b) - gap
        rows.append([tuple(at(a0 + (a1 - a0) * f, b, 0.08 + 0.42 * (1 - (2 * f - 1) ** 2) * min(1.0, (a1 - a0) / 1.6) + 0.05 * noise.noise(Vector((f * 2.2, b * 0.9, s * 3))))) for f in (0, 0.12, 0.3, 0.5, 0.7, 0.88, 1)])
    add(lined(grid(f"guard_hide{s}", rows, m["pelt"], 0.09, outward=tuple(at(0, 0, -3))), m["raw"], m["raw"]))
    for b in holes:
        for k, side in ((0, -1), (1, 1)):
            a = edge(k, b)
            way = [(-0.52, 0.02), (-0.4, 0.21), (-0.06, 0.27), (0.2, 0.2), (0.32, 0.06), (0.3, -0.1), (0.1, -0.24), (-0.28, -0.2)]
            add(limb(f"lace{k}{s}", [(*at(a + side * x, b + 0.02 * i + RNG.uniform(-0.02, 0.02), h), 0.10, 0.04) for i, (x, h) in enumerate(way)], m["raw"], 4, 1, up=tuple(out), round_=0.0))
    # The bars that hold the ribs apart, the pole on its back and the two stays.
    for i, b in enumerate((2.66, -2.62)):
        tilt = RNG.uniform(-0.07, 0.07)
        add(limb(f"guard_bar{i}{s}", [(*at(-1.62, b - tilt, 0.36), 0.15), (*at(0.1, b + 0.03, 0.34), 0.17), (*at(1.86, b + tilt, 0.36), 0.14)], m["pole"], 6, 2, rough=0.05, size=0.6, seed=4 * s + i, round_=0.0))
        for k in (0, 1):
            slant = (up + across * (0.8 if i == k else -0.8)).normalized()
            add(wrap(f"guard_tie{i}{k}{s}", tuple(at(edge(k, b), b, 0.17)), tuple(slant), 0.36, m["raw"], 3, 0.17, 8, squash=1.12, rng=RNG, up=tuple(out)))
    add(limb(f"guard_pole{s}", [(*at(0.12, 3.1, -0.42), 0.14), (*at(0.05, 0.4, -0.3), 0.17), (*at(0.12, -3.05, -0.42), 0.15)], m["pole"], 6, 2, rough=0.05, size=0.6, seed=s, round_=0.0))
    for name, a, b, bow in (("stay_up", (s * 1.45, 1.12, 3.55), at(0.62, 1.35, -0.62), 0.0), ("stay_low", (s * 1.5, -3.98, 3.72), at(0.42, -3.08, -0.38), 0.14)):
        add(limb(f"{name}{s}", [(*a, 0.17), (*(V(a).lerp(V(b), 0.5) + Vector((0, 0.05, bow))), 0.18), (*b, 0.15)], m["pole"], 7, 2, rough=0.05, size=0.6, seed=2 * s, round_=0.0))
    for part in crossing(f"stay_tie_rib{s}", (s * 1.9, 1.12, 3.76), (-s * 0.1, 1, 0.1), 0.29, (s * 1.9, 1.12, 3.3), (s * 2.2, 0, -1.2), 0.17, m["raw"]) + crossing(
            f"stay_tie_pole{s}", tuple(at(0.08, 1.35, -0.33)), tuple(up), 0.16, tuple(at(0.08, 1.33, -0.6)), tuple(V(at(0.62, 1.35, -0.62)) - Vector((s * 1.45, 1.12, 3.55))), 0.17, m["raw"]):
        add(part)


def build_armour(m):
    parts = []
    for s in (-1, 1):
        leg_guard(m, parts.append, s)
    return parts


def build_armour_fork(m):
    """A flat shoulder blade each side of the front wheel, held off the fork's shank by a pole lashed to it and an iron from its shoe, its broad edge
    ahead: it goes down with the shank, past the sleeve."""
    parts = []
    for s in (-1, 1):
        root, edge = Vector((s * 2.26, 0.95, 7.72)), Vector((s * 2.26, -2.72, 10.15))
        along = edge - root
        out = (Vector((s, 0, 0)) - along * (s * along.x / along.length_squared)).normalized()
        across = out.cross(along.normalized())

        def place(x, t, lift):
            return tuple(root + along * t + across * x + out * (lift + 0.2 * math.sin(math.pi * min(1.0, max(0.0, t)))))
        parts.append(shoulder_blade(f"cheek{s}", m["bone"], place, 1.42, 420, 8.0 + s, left=s, ridge=0.75, hole=(0.4, 0.7, 0.24) if s > 0 else None))
        parts.append(limb(f"cheek_pole{s}", [(s * 2.34, -1.26, 6.36, 0.14), (s * 2.18, -1.06, 7.1, 0.15), (s * 1.92, -0.76, 8.5, 0.14)], m["pole"], 6, 2, rough=0.05, size=0.5, seed=s, round_=0.3))
        parts.append(wrap(f"cheek_tie{s}", (s * 2.03, -1.13, 6.87), (0, 1, -0.27), 0.42, m["raw"], 2, 0.24, 9, squash=0.98, rng=RNG, up=(0, 0.27, 1)))
        parts.append(limb(f"cheek_stay{s}", [(s * 1.8, -2.4, 7.4, 0.09, 0.2), (s * 2.12, -2.35, 8.0, 0.08, 0.18), (s * 2.2, -2.2, 9.0, 0.07, 0.17)], m["iron"], 5, 2, up=(0, 1, 0), round_=0.3))
    return parts


# --- shading ------------------------------------------------------------------------------------------------------------------------------

# The skull's sooty places: middle, reach, how much of the light is left there.
SOOT = [(face(s * 1.36, 1.85, -0.5), 0.95, 0.42) for s in (-1, 1)] + [(face(0, 4.4, 0.0), 0.75, 0.5), (face(0, 0.75, 0.05), 1.15, 0.62)]


def dirt(p, name):
    """The dirt (a vertex colour factor for red, green and blue, 1 clean): darker toward the ground. Bone is stained brown, muddy round the
    wheels and sooty in the skull's holes; the horns are dark to their tips."""
    q = Vector(p)
    t = min(1.0, max(0.0, (q.y - GROUND - 0.6) / 6.0))
    k = noise.noise(q / 1.7 + Vector((0, 5, 0)))
    if name in ("Bone", "OldBone"):
        base = 0.66 + 0.34 * t ** 0.8
        s = min(1.0, max(0.0, (k + 0.2) / 0.6))
        base *= 1 - 0.24 * (0.5 + 0.5 * noise.noise(q / 0.6))
        for c, reach, deep in SOOT:
            d = (q - Vector(c)).length / reach
            if d < 1:
                base *= deep + (1 - deep) * d * d * (3 - 2 * d)
        mud = 0.0
        for c in (FRONT_BUMP, REAR_BUMP):
            r = math.hypot(q.y - c[1], q.z - c[2])
            mud = max(mud, min(1.0, max(0.0, (4.3 - r) / 0.7)) * max(0.0, 1 - abs(q.x) / 2.6) * (0.8 + 0.4 * k))
        return tuple(base * (1 + (c - 1) * s) * (1 + (e - 1) * min(1.0, mud)) for c, e in ((0.82, 0.64), (0.75, 0.59), (0.67, 0.53)))
    base = 0.72 + 0.28 * t ** 0.7
    if name == "Horn":
        d = math.dist((abs(q.x), q.y, q.z), HORN[0][:3]) / 4.6
        s = min(1.0, max(0.0, (d - 0.12) / 0.62)) ** 0.8
        return tuple(base * (1 + (c - 1) * s) for c in (0.42, 0.39, 0.39))
    return tuple(base * (1 - 0.16 * (0.5 + 0.5 * k)) for _ in range(3))


def deepen(ob):
    """Dirt gathers in the hollows: the baked light falls off faster there."""
    light = ob.data.color_attributes.get("ao")
    for c in light.data if light else ():       # zcheck.py skips the bake
        k = max(0.0, (c.color[0] - 0.2) / 0.8) ** 1.5
        c.color = (k, k, k, 1)


def count(parts):
    """The triangles of each kind of part, the most first (BONES_COUNT=1)."""
    found, dg = {}, bpy.context.evaluated_depsgraph_get()
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        key = ob.name.split(".")[0].rstrip("0123456789-")
        found[key] = found.get(key, 0) + sum(len(f.vertices) - 2 for f in me.polygons)
    print(", ".join(f"{k} {n}" for k, n in sorted(found.items(), key=lambda e: -e[1])[:45]))


def wheel(m):
    """A tyre for the picture alone: the game draws build_tyres.py's."""
    parts = [revolve("tyre", (-0.65, 0, 0), (1, 0, 0), [(0.0, 2.4), (0.05, 3.1), (0.3, 3.4), (1.0, 3.4), (1.25, 3.1), (1.3, 2.4)], m["hole"], 32)]
    for i in range(18):
        a = math.tau * i / 18
        way = Vector((0, math.sin(a), math.cos(a)))
        parts.append(bar(f"lug{i}", tuple(way * 3.45 + Vector((-0.68, 0, 0))), tuple(way * 3.45 + Vector((0.68, 0, 0))), 0.5, 0.2, m["hole"], up=tuple(way), edge=0.0))
    return join("wheel", parts, weighted=False)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepBonesOf"
    m = materials()
    used, made = [], {}
    # What slides comes first, for the bake to see nothing over the ends that are hidden on the stock forks.
    built = [("legs", build_legs), ("arm", build_arm), ("body", build_body), ("fork", build_fork), ("armour_scrap", build_armour), ("armour_scrap_fork", build_armour_fork)] + [(f"fitting_{key}", lambda mats, k=key: build_fitting(mats, k)) for key in ENGINES]
    only = os.environ.get("BONES_ONLY", "").split()       # a few of the meshes, for a quick look (the material file stays as it is)
    for name, build in built:
        if only and name not in only:
            continue
        parts = build(m)
        if "BONES_COUNT" in os.environ:
            count(parts)
        ob = join(name, parts, angle=64, weighted=False)
        bake_vertex_ao(ob)
        deepen(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_bones_{name}.mesh"), dirt))
        made[name] = ob
        print(f"{name}: {len(ob.data.loop_triangles)} triangles")
    if not only:
        write_tiled_materials(os.path.join(OUT_DIR, "madbeep_bones_bone.material"), prefix, used, OUT_DIR)
    if PICTURE:
        engine, tyre = [], wheel(m)
        enginekit.build(enginekit.Place(engine.append, enginekit.materials(), (0, BEARER_Y, ENGINES["flattwin"]["ahead"])), "flattwin")
        picture([made[name] for name in ("body", "fork", "legs", "arm", "fitting_flattwin")] + [join("engine", engine)], PICTURE, [placed(tyre, FRONT_AXLE), placed(tyre, REAR_AXLE)])


main()
