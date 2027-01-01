"""What every part of the MWP1 is made with (build_mwp1.py and the mwp1_ files beside it): the measures the code shares, the lines of its torso, the
yard's ways with plates, rivets and bars over the Loris' shop, its paints, and the years on it.

    parts = []
    y, m = Yard(parts.append, seed=4), materials()
    y.plate("cheek", [at("cheek", 1, t, h, 0.7) for t, h in ((0.2, -9), (0.8, -9), (0.8, 9), (0.2, 9))], facing("cheek", 1), 0.7, m["skin"])
    used = write("body", parts, weather(...))
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector, noise

import formkit as fk
import loris_yard
from hog_plates import cham
from blendkit import OUT_DIR, bake_vertex_ao, export_tiled, join, tiled_material

V = Vector
PREFIX = "MadBeepMwp1"
SIDES = (1, -1)

# --- measures (build_mwp1.py's head says what each is) ----------------------------------------------------------------------------------------

HIP_X, HIP_Y, HIP_Z = 11.0, -16.0, -1.0
THIGH, SHIN, ANKLE = 24.0, 26.0, 4.0
SOLE_W, SOLE_L, SOLE_AHEAD = 11.0, 20.0, 3.0
STAND, STAND_REVERSE = 0.8, 0.736
GROUND = HIP_Y - (STAND * (THIGH + SHIN) + ANKLE)
MOUNT = (0.0, HIP_Y, HIP_Z)
ENGINE_MOUNT = (0.0, -9.5, -7.0)
STACK_X, STACK_TIP = 7.0, (20.0, -12.7)
POD_MOUNTS = {"left": (19.0, 4.0, -1.0), "right": (-19.0, 4.0, -1.0), "back": (0.0, 4.0, -15.5)}
LAMP = (9.2, 3.0, 15.5)
# The spider legs: the hips at (+-x, y, HIP_Z +- z) in three pairs (SPIDER_ENDS: each one's place along, of the hips' z and the splay's), each foot out
# from its hip by the splay (across, along); the middle pair stands straight out, as far as the others.
SPIDER_HIP = (14.0, -15.0, 14.0)
SPIDER_THIGH, SPIDER_SHIN, SPIDER_ANKLE, SPIDER_SOLE = 20.0, 34.0, 3.0, 9.0
SPIDER_SPLAY, SPIDER_STAND, SPIDER_ENDS = (20.0, 16.0), 0.75, (-1, 0, 1)
# The quadruped legs: the fore and the hind hips (+-x, y, z from HIP_Z).
QUAD_FORE, QUAD_HIND = (9.0, -15.0, 18.0), (12.0, -15.0, -18.0)
QUAD_THIGH, QUAD_SHIN, QUAD_ANKLE = 22.0, 24.0, 4.0
QUAD_SOLE_W, QUAD_SOLE_L, QUAD_SOLE_AHEAD, QUAD_STAND = 9.0, 12.0, 2.0, 0.85
# The weapon arm (Components.Mwp1Arm; its parts' bounds are MadBeepMod's Mwp1ArmShoulderBox, Mwp1UpperArmHalf, Mwp1ArmElbowHousing,
# Mwp1ArmYoke and Mwp1ArmPod, which Mwp1ArmTests checks), on the left shoulder (out +x; the right one mirrored): the shoulder's hinge from
# the mount (its axis along the body) and the shoulder's bounds in the slot's frame (out, up, along: low, high); the upper arm's half
# thickness (across, along the body); the elbow's round housing about the turn's axis (radius, bottom and top from the elbow); the yoke
# turning under it from the elbow (low, high: out, up, ahead) and its trunnions under the elbow; the gun pod's bounds from the trunnions
# (inner and outer side, top, bottom, back, front) and the guns' trunnions in it (the inner one first). How each set of legs holds the arm
# (Components.Mwp1ArmHeld: raised out so many degrees from hanging down, the upper arm so long): a beam is made for each length.
ARM_SHOULDER = (4.5, 8.0, 3.0)
ARM_SHOULDER_BOX = ((-0.5, 0.0, -5.0), (9.0, 12.0, 10.0))
ARM_UPPER_HALF = (3.0, 3.0)
ARM_ELBOW_HOUSING = (3.6, -4.0, 3.0)
ARM_YOKE = ((-3.4, -12.0, -3.4), (4.3, -4.0, 3.4))
ARM_TRUNNION = 9.0
ARM_POD = (4.8, 14.5, 5.5, -5.5, -6.0, 20.0)
ARM_GUNS = ((7.3, 0.0, 13.0), (12.0, 0.0, 13.0))
ARM_HOLDS = {"forward": (15.0, 15.0), "reverse": (15.0, 15.0), "quad": (15.0, 15.0), "spider": (90.0, 18.0)}
ARM_LENGTHS = sorted({length for _, length in ARM_HOLDS.values()})


def spider_splay(side, end):
    return (side * SPIDER_SPLAY[0], end * SPIDER_SPLAY[1]) if end else (side * math.hypot(*SPIDER_SPLAY), 0.0)


# --- the torso's lines ------------------------------------------------------------------------------------------------------------------------

# Its frame's outer faces: the sides across, the back and the front along, the slope of the cut front corners (from the side's front edge to the
# front's outer one). Plates and irons lie so and so far out from them.
FRAME_X, FRAME_BACK, FRAME_FRONT = 15.1, -13.7, 12.7
CUT_SIDE, CUT_FRONT = 8.1, 10.4
_CUT = V((FRAME_FRONT - CUT_SIDE, FRAME_X - CUT_FRONT)).normalized()
SILL = -9.0         # the top of the girder round its foot


def corner(which, out):
    """Where two of the torso's faces meet (x, z), both so far out from the frame: "back" and side, "side" and cheek, cheek and "front"."""
    if which == "back":
        return FRAME_X + out, FRAME_BACK - out
    reach = _CUT.x * FRAME_X + _CUT.y * CUT_SIDE + out
    if which == "side":
        return FRAME_X + out, (reach - _CUT.x * (FRAME_X + out)) / _CUT.y
    return (reach - _CUT.y * (FRAME_FRONT + out)) / _CUT.x, FRAME_FRONT + out


def at(face, s, along, h, out=0.0):
    """A point of the torso's wall: the face on the side s ("side": along is z; "back" and "front": along is the distance from the middle; "cheek":
    from 0 at the side's corner to 1 at the front's), at the height h and so far out from the frame."""
    if face == "side":
        return s * (FRAME_X + out), h, along
    if face == "cheek":
        (x0, z0), (x1, z1) = corner("side", out), corner("front", out)
        return s * (x0 + (x1 - x0) * along), h, z0 + (z1 - z0) * along
    return s * along, h, FRAME_BACK - out if face == "back" else FRAME_FRONT + out


def facing(face, s):
    return {"side": (s, 0, 0), "cheek": (s * _CUT.x, 0, _CUT.y), "back": (0, 0, -1), "front": (0, 0, 1)}[face]


# How long a cut corner is between its two edges, an iron's thickness out.
CHEEK = (V(at("cheek", 1, 1, 0, 1.0)) - V(at("cheek", 1, 0, 0, 1.0))).length


def roof(z, up=0.0):
    """The height of the roof's frame at z, and so far over it: a little higher toward the front, then sloping down to the front edge."""
    return (10.0 + (z + 14.0) / 22.0 if z <= 8.0 else 11.0 - (z - 8.0) / 3.0) + up


# --- the yard ---------------------------------------------------------------------------------------------------------------------------------

def span(side, a, b):
    """The two x of what reaches from a to b out on that side, the lower one first."""
    return min(side * a, side * b), max(side * a, side * b)


def circle(r, n, start=0.0, mid=(0.0, 0.0)):
    """n points round mid, r from it: an outline, or places for bolts."""
    return [(mid[0] + r * math.cos(math.tau * (i + start) / n), mid[1] + r * math.sin(math.tau * (i + start) / n)) for i in range(n)]


class Yard(loris_yard.Shop):
    """The shop with what heavy plates want: paint worn off their edges to the steel (edges: a material's name to what shows there), plates that lie
    on something and have no back (lying), and rows of heads along a plate's edge."""
    edges = {}

    def rub(self, ob, *args, edge=None, **k):
        return super().rub(ob, *args, edge=edge or self.edges.get(ob.data.materials[0].name), **k)

    def slab(self, name, at, u, v, *rest, lying=False, **k):
        ob = super().slab(name, at, u, v, *rest, **k)
        if lying:
            n = V(u).cross(V(v)).normalized()
            self.without(ob, lambda p, q: q.dot(n) < -0.94)
        return ob

    def sheet(self, name, face, s, along, high, out, thick, mat, cut=0.5, **k):
        """A plate on one of the torso's walls (at): along and high (from, to; the top a number or what it is at each place along), its outer face so far
        out from the frame at its foot and at its top, its corners cut. Returns that face's four corners."""
        (a0, a1), (h0, h1), (d0, d1) = along, high, out
        top = h1 if callable(h1) else lambda _: h1
        tall, long = (top(a0) + top(a1)) / 2 - h0, CHEEK if face == "cheek" else 1.0
        spot = lambda a, q: at(face, s, a, h0 + (top(a) - h0) * q, d0 + (d1 - d0) * q)
        points = [spot(a / long, h / tall) for a, h in cham(a0 * long, 0, a1 * long, tall, cut)]
        self.plate(name, points, facing(face, s), thick, mat, **{"bevel": 0.17, "lying": True, "cuts": 3.3, "warp": 0.05, **k})
        return [spot(a, q) for a, q in ((a0, 0), (a1, 0), (a1, 1), (a0, 1))]

    def post(self, name, outline, y0, y1, mat, bevel=0.18, **k):
        """An upright of the convex section outline [(x, z)] from y0 to y1 (numbers, or what each is at z)."""
        end = lambda h, z: h(z) if callable(h) else h
        return self.wedge(name, [(x, end(h, z), z) for x, z in outline for h in (y0, y1)], mat, bevel, **k)

    def grip(self, name, a, b, off, mat, radius=0.22):
        """A bar to hold on to from a to b, bent off what it is on by the vector off."""
        a, b, off = V(a), V(b), V(off)
        return self.pipe(name, [a - off * 0.12, a + off, b + off, b - off * 0.12], radius, mat, bend=radius * 2.2, sides=6, steps=2)

    def disc(self, name, centre, axis, r, depth, mat, chamfer=0.15, segments=20):
        """A round plate from centre depth along axis, its far edge chamfered."""
        return self.turned(name, centre, axis, [(0, r), (depth - chamfer, r), (depth, r - chamfer)], mat, segments)

    def heads(self, name, centre, axis, r, n, mat, radius=0.38, height=0.3, start=0.5):
        """n bolt heads round centre on a face square to axis."""
        u, v, w = fk._frame(axis)
        return self.bolts(name, [tuple(V(centre) + u * a + v * b) for a, b in circle(r, n, start)], tuple(w), mat, radius, height)


def rim(points, i, n, inset=0.6, ends=0.8):
    """n places along the edge of a plate (its outer face's corners) from its corner i to the next, inset from that edge and from its ends."""
    a, b, mid = V(points[i]), V(points[(i + 1) % len(points)]), sum((V(p) for p in points), V()) / len(points)
    d = (b - a).normalized()
    inward = mid - a - d * (mid - a).dot(d)
    a, b = a + d * ends + inward.normalized() * inset, b - d * ends + inward.normalized() * inset
    return [tuple(a.lerp(b, k / max(1, n - 1))) for k in range(n)]


# --- paints -----------------------------------------------------------------------------------------------------------------------------------

def materials():
    """Near-black iron for the frame, duller steel, an old bleached grey paint on the big plates, a worn ochre on the nose and the box, a pale bone
    on the shins and toes; then what is bare, burnt, woven or of glass."""
    black, scratched = ("wall02.dds", "wall02_n.dds"), ("Scratch_C_13.dds", "Scratch_C_13_n.dds")
    pale, plain = ("BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_45_n.dds"), ("Scratch_C_45.dds", "Scratch_C_45_n.dds")
    cloth = ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds")
    mat = lambda name, pair, tile, tint, rough=0.8, metal=0.3: tiled_material(name, pair[0], tile, pair[1], rough=rough, metal=metal, tint=tint)
    m = {
        "iron": mat("Iron", black, 17, (1.0, 0.98, 0.97), 0.75, 0.4),
        "black": mat("Black", black, 13, (0.67, 0.66, 0.66)),
        "steel": mat("Dull", plain, 22, (0.35, 0.315, 0.29), 0.75, 0.4),
        "edge": mat("Worn", plain, 22, (0.32, 0.30, 0.28), 0.65, 0.5),
        "skin": mat("Skin", pale, 18, (0.535, 0.54, 0.54), 0.75, 0.2),
        "ochre": mat("Ochre", scratched, 14, (0.385, 0.30, 0.215), 0.85, 0.1),
        "bone": mat("Bone", scratched, 11, (0.645, 0.546, 0.477), 0.85, 0.1),
        "bare": mat("Bare", plain, 9, (0.40, 0.375, 0.35), 0.5, 0.5),
        "burnt": mat("Burnt", ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds"), 7, (0.20, 0.17, 0.152), 0.85, 0.2),
        "pit": tiled_material("Pit", "wall02.dds", 9, None, rough=1.0, tint=(0.19, 0.175, 0.16)),
        "lens": tiled_material("Lens", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.56, 0.52, 0.45)),
        "canvas": mat("Canvas", cloth, 9, (0.33, 0.365, 0.39), 0.95, 0.0),
        "strap": mat("Strap", cloth, 5, (0.19, 0.205, 0.215), 0.9, 0.0),
        "timber": mat("Timber", ("OldTimber_DIF.dds", "OldTimber_NML.dds"), 15, (0.60, 0.575, 0.53), 0.9, 0.0),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.47, 0.475, 0.50)),
    }
    Yard.edges = {m[paint].name: m["edge"] for paint in ("skin", "ochre", "bone")}
    return m


PAINTED = ("Skin", "Ochre", "Bone")


# --- the years on it --------------------------------------------------------------------------------------------------------------------------

def weather(low=-24.0, high=6.0, dark=0.74, rust=(), soot=(), mud=None, seed=2.0, splashed=lambda p: True):
    """A dirt function for export_tiled: darker from low up to high, rust through the paint in patches and running down from the spots rust [(point,
    radius, run)], soot round the spots [(point, radius, how much)], and mud (from, to, how much): brown up to the one height, gone at the other, only
    where splashed(p) says so."""
    base = fk.stain(fk.grime(low, high, dark=dark, patch=0.2, size=8.0), rust, patches=0.12, size=6.5, colour=(0.80, 0.68, 0.58), only=PAINTED + ("Dull",), seed=seed)

    def fn(p, name):
        c = base(p, name)
        k = 0.0
        for spot, r, much in soot:
            q = 1 - math.dist(p, spot) / r
            if q > 0:
                k = max(k, much * min(1.0, 1.7 * q))
        if k:
            k *= 0.8 + 0.4 * noise.noise(V((p[0] / 2.6, p[1] / 4.2, p[2] / 2.6 + 9)))
            c = tuple(v * (1 - w * min(1.0, k)) for v, w in zip(c, (0.66, 0.68, 0.70)))
        if mud and splashed(p):
            q = (mud[1] - p[1] + 3.0 * noise.noise(V((p[0] / 3.1, p[1] / 3.7, p[2] / 3.1 + seed)))) / (mud[1] - mud[0])
            q = mud[2] * max(0.0, min(1.0, q))
            c = tuple(v * (1 - w * q) for v, w in zip(c, (0.36, 0.48, 0.60)))
        return c
    return fn


def write(name, parts, dirt=None, turn=None, stem="madbeep_mwp1_"):
    """The parts joined, moved (or mirrored) by the matrix turn (Blender's axes), shaded with nothing else in the scene on them, weathered and written as
    <stem><name>.mesh; the object, hidden from what is shaded after it, and the materials it uses."""
    ob = join(name, parts)
    if turn is not None:
        ob.data.transform(turn)
        if turn.determinant() < 0:
            ob.data.flip_normals()
    if ob.data.color_attributes.get("ao"):
        ob.data.color_attributes.remove(ob.data.color_attributes["ao"])
    for other in bpy.context.scene.objects:
        other.hide_render = other is not ob
    bake_vertex_ao(ob)
    # A little lighter in the crevices than baked: the game's own shadows are dark enough. (zcheck.py leaves the bake out.)
    ao = ob.data.color_attributes.get("ao")
    for c in ao.data if ao else ():
        k = ((0.6 + 0.4 * c.color[0]) ** 0.65 - 0.6) / 0.4
        c.color = (k, k, k, 1.0)
    used = export_tiled(ob, PREFIX, os.path.join(OUT_DIR, f"{stem}{name}.mesh"), dirt)        # which draws its icon too
    ob.hide_render = True
    return ob, used
