"""Builds the Strider in Blender (headless) and writes the game meshes: the hives' load carrier on the water. A round nest of drawn skin for two hangs clear of
the water in the knees of four crooked boughs, each standing on a tarred float of its own. Behind it a big net hangs between two long poles with a load in it
(sacks, a bale, a crock), and behind that the motor stands in the open. From the horn at the nest's back a beam runs over to a forked mast: the derrick the
load is slung from. Ahead of the nest is an empty floor of boughs, the place of a bay's kit.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/strider/build.py -- <textures dir> <out dir> [--rough] [--count] [--picture <png>]
        [--icons <dir>]

Made with the hives' kit (nestkit) and rig.py (ropes, nets, load, screens). Writes madbeep_strider_body.mesh, the swinging leg's madbeep_strider_motor.mesh
(its origin on its swivel, MOTOR), the kits of the floor ahead, madbeep_strider_seats.mesh (a bench) and madbeep_strider_cargo.mesh (a second net), the
madbeep_strider_armour_scrap.mesh, all in the vehicle's space, and madbeep_strider_nest.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward, origin at the physics box's middle): the box is 22 by
6 by 56, floating 3 deep, so the water is at y 0.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
import numpy as np  # noqa: E402
import bmesh  # noqa: E402
from common import ogre_mesh  # noqa: E402
from common.blendkit import ARGS, B, OUT_DIR, PICTURE, mesh_object, mod_file, picture, placed, reset, tiled_material as T, write_tiled_materials  # noqa: E402
from common.boatkit import fitted_screw  # noqa: E402
from kits import nestkit as wk  # noqa: E402
from vehicles.strider import rig  # noqa: E402
from kits.nestkit import *  # noqa: E402,F403
from kits.nestkit import _off  # noqa: E402
from vehicles.strider.rig import along, coil, cord, crossed, folds, slack, smooth, way  # noqa: E402

PREFIX = "madbeep_strider_nest_"
ROUGH = "--rough" in ARGS                                 # a quick one, to look at the big forms

# --- where things are (Strider.cs has the same places) -----------------------------------------------------------------------------------------
FLOOR = 6.6
DRIVER, MATE = (-3.3, FLOOR - 2.5, 1.7), (3.3, FLOOR - 2.5, 1.7)
BASE, BED = 7.85, -20.0                                   # the motor's feet: their height, and the place of its crank
MOTOR, SCREW = (0.0, 8.0, -26.9), (0.0, -2.4, -28.5)      # the leg's swivel behind the motor, the screw's hub on its foot
STACK = (5.2, 12.4, -25.4)                                # the end of the exhaust, a crooked little chimney of tarred daub
LANTERN = (8.7, 17.2, 22.0)                               # where the lantern hangs, on the branch of the left front knee
GRAPNEL = (-6.6, 9.9, 24.6)                               # the ring of the stowed grapnel, on the branch of the right front one
JAR = (-5.7, 8.35, -16.9)                                 # the fuel's jar, on the poles beside the motor
BAY = (15.6, 27.6, 6.1)                                   # the floor ahead of the nest: from where to where, and its height

# --- the four legs: each from the nest's wall up to its knee and down into its float (its path, how thick at the nest and at the foot) ---------------------
LEGS = {
    "fl": ([(5.2, 6.2, 10.2), (7.5, 9.3, 15.0), (8.2, 14.7, 18.0), (9.0, 9.0, 20.6), (8.0, 0.4, 20.8)], 1.55, 0.98),
    "fr": ([(-5.0, 6.4, 10.4), (-7.2, 9.6, 14.7), (-7.8, 15.2, 17.4), (-8.8, 9.2, 19.8), (-7.9, 0.4, 20.0)], 1.45, 0.92),
    "rl": ([(5.4, 6.4, 1.2), (8.5, 10.0, -3.6), (9.2, 15.2, -7.0), (9.7, 9.6, -11.2), (7.9, 0.4, -12.9)], 1.6, 1.0),
    "rr": ([(-5.6, 6.6, 1.4), (-8.7, 9.7, -3.2), (-9.4, 14.5, -6.4), (-9.8, 9.0, -10.8), (-7.85, 0.4, -12.3)], 1.55, 0.96),
}
PATHS = {k: smooth(p, 4, 2.4) for k, (p, _, _) in LEGS.items()}
THIGH = {k: sum((b - a).length for a, b in zip(map(V, p[:3]), map(V, p[1:3]))) / sum((b - a).length for a, b in zip(PATHS[k], PATHS[k][1:])) for k, (p, _, _) in LEGS.items()}
SLEEVE = {"fl": 0.72, "fr": 0.74, "rl": 0.70, "rr": 0.76}               # how far up its thigh the skin is drawn along each leg

# --- the poles the net and the motor hang in: the two long ones run from the nest's sides to the stern ----------------------------------------------------
SIDES = {1: [(6.0, 8.3, -0.6), (6.8, 7.5, -8.0), (7.0, 7.2, -15.4), (6.6, 7.35, -27.6)], -1: [(-6.2, 8.1, -0.4), (-6.7, 7.4, -7.4), (-7.0, 7.3, -15.0), (-6.7, 7.2, -27.2)]}
POSTS = {1: [(7.7, 0.4, -22.8), (8.3, 6.0, -23.6), (8.6, 11.6, -25.2)], -1: [(-7.6, 0.4, -23.2), (-8.3, 6.2, -23.8), (-8.2, 10.4, -24.6)]}
BAG = rig.Bag(6.2, -14.7, -4.5, lambda u, v: 7.3 + 1.2 * np.clip(v, 0, 1) ** 2 - 0.5 * np.clip(-v, 0, 1) ** 2, 5.4)


def thick(k, t):
    """How thick a leg is at the share t of its length."""
    _, r0, r1 = LEGS[k]
    return r0 + (r1 - r0) * t


def bough(name, m, points, r0, r1, sides=9, mat=None, steps=4, unrest=0.10, wall=0.0, bend=2.4, caps=(True, True)):
    """A thick bough grown through game points, r0 thick at its butt and r1 at its end, with a knee at each of its points. wall: how far from the nest's
    middle it starts, so that its butt ends in the wall."""
    x, path = Mould(name), smooth(points, steps, bend)
    far = [math.hypot(p.x - MID[0], (p.z - MID[1]) * HALF / LONG) for p in path]
    i = next(i for i, d in enumerate(far) if d >= wall)
    if i:
        path = [path[i - 1].lerp(path[i], (wall - far[i - 1]) / (far[i] - far[i - 1]))] + path[i:]
    n = len(path) - 1
    path = [p + V([wk.RNG.uniform(-unrest, unrest) for _ in range(3)]) if 0 < i < n else p for i, p in enumerate(path)]
    radii = [(r0 + (r1 - r0) * i / n) * (wk.RNG.uniform(1.08, 1.2) if i % 5 == 3 else wk.RNG.uniform(0.93, 1.02)) for i in range(n + 1)]
    rings, _ = wk._sweep(path, radii, sides)
    x.loft(rings, mat or m["bough"], caps, tones=[_off(0.12) for _ in rings], caps_tone=(1.5, 1.5))
    return [x.done()]


# --- the nest -------------------------------------------------------------------------------------------------------------------------------
MID, HALF, LONG = (0.0, 5.7), 9.2, 9.7                    # its middle (across, along), half its width and its length
LOW, RIM, ROLL, PULL = 4.0, 12.6, 1.4, 4.2                # its bottom, its rim's height, how thick the rim's roll is (its radius), how far the skin spans
WALL = 1.1                                                # its wall at the least: of a thinner one the thinning draws the two sides into one another
RIBS = np.radians([9, 44, 71, 98, 136, 171, 196, 224, 250, 291, 318, 340])          # the bent boughs under the skin (from +x towards +z)
SKIN = {"paint": (0.258, 0.209, 0.153), "lining": (0.45, 0.368, 0.275)}                 # the colour of the skin outside, and inside with the light behind it
CLIMB = {math.radians(24): 1.5, math.radians(157): 1.7}   # where one climbs in, over the ladders: how far the rim is trodden down there
HORN = [(5.4, 8.8, -0.4), (6.3, 13.2, -1.8), (6.9, 16.2, -3.6), (6.3, 17.9, -6.0)]
HORN_R = [3.3, 2.6, 1.75, 1.02]
BEAM = [(6.7, 15.8, -3.2), (6.0, 18.3, -6.0), (2.8, 19.3, -6.6), (-3.4, 18.7, -5.0), (-10.2, 17.7, -2.5)]          # the bough in the horn, over to the mast's fork
MAST = [(-6.3, 8.6, 0.2), (-7.9, 13.0, -1.2), (-8.4, 16.0, -2.3), (-8.7, 19.3, -4.1)]
PRONG = [(-8.3, 15.0, -2.0), (-8.6, 16.9, -1.0), (-9.3, 19.8, -0.5)]


def spire(points, radii, bend=2.6, mat=None):
    """A lump: the kit's horn with a radius of its own at each of its points and sharper bends, so that it stands crooked, not curved like a neck."""
    pts = [V(p) for p in points]
    path = [np.array(p) for p in wk._bent(pts, bend, 3)]
    ends = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) for a, b in zip(path, path[1:])])])
    marks = np.concatenate([[0], np.cumsum([(b - a).length for a, b in zip(pts, pts[1:])])])
    r = np.interp(ends / ends[-1], marks / marks[-1], radii)

    def fn(P):
        out = None
        for i, (a, b) in enumerate(zip(path, path[1:])):
            d = b - a
            t = np.clip((P - a) @ d / max(1e-6, float(d @ d)), 0, 1)
            e = np.sqrt(((P - a - t[:, None] * d) ** 2).sum(1)) - (r[i] + (r[i + 1] - r[i]) * t)
            out = e if out is None else np.minimum(out, e)
        return out
    return wk.Lump(fn, np.min(path, 0) - max(radii), np.max(path, 0) + max(radii), mat)


def tub(half, long, low, r):
    """A lump: an upright round tub, open upwards without end: half as wide, long as long, its bottom at low and r round."""
    k = half / long

    def fn(P):
        rho = np.hypot(P[:, 0] - MID[0], (P[:, 2] - MID[1]) * k)
        e0, e1 = rho - (half - r), r - (P[:, 1] - low)
        return np.hypot(np.maximum(e0, 0), np.maximum(e1, 0)) + np.minimum(np.maximum(e0, e1), 0) - r
    return wk.Lump(fn, np.array((MID[0] - half, low, MID[1] - long)), np.array((MID[0] + half, RIM + 2.0, MID[1] + long)))


def between(a):
    """Where an azimuth lies between two ribs: 0 on a rib, 1 in the middle of a field of skin, and how wide that field is (radians)."""
    a = np.mod(a, math.tau)
    marks = np.concatenate([[RIBS[-1] - math.tau], RIBS, [RIBS[0] + math.tau]])
    i = np.clip(np.searchsorted(marks, a) - 1, 0, len(marks) - 2)
    wide = marks[i + 1] - marks[i]
    return np.sin(math.pi * np.clip((a - marks[i]) / wide, 0, 1)), wide


def azimuth(P):
    return np.arctan2((P[:, 2] - MID[1]) * HALF / LONG, P[:, 0] - MID[0])


def sleeve_end(k):
    """Where the skin's sleeve on a leg ends, and the leg's way there."""
    t = THIGH[k] * SLEEVE[k]
    return along(PATHS[k], t), way(PATHS[k], t), thick(k, t)


def nest_bowl(m):
    """The bowl: skin over a ring of bent boughs, hollow between them, its rim turned over into a thick roll; it climbs into the horn at the back on the left,
    and runs out along each leg as a sleeve, in long folds that fan out over the bowl from there."""
    outer, inner = tub(HALF, LONG, LOW, 6.6), tub(7.65, 8.25, FLOOR, 1.5)
    horn_, mast = spire(HORN, HORN_R, 3.4), spire([MAST[0], V(MAST[0]).lerp(V(MAST[1]), 0.85)], [2.3, 1.3])
    sleeves = []
    for k in LEGS:
        end, e, r = sleeve_end(k)
        root = V(LEGS[k][0][0])
        sleeves.append((spire([root, root.lerp(end, 0.5), end], [3.3, 2.35, r + 0.42]), root, (end - root).normalized(), 1.0 + 0.7 * len(sleeves), np.array(end)))
    waver = wk._waves(5, 10)

    def cut(P):
        """How far over the rim a point is: it hangs a little between the ribs, climbs towards the horn and the mast, and is trodden down where one climbs in."""
        a = azimuth(P)
        near, tall = np.clip(1 - horn_(P) / 5.0, 0, 1.15), np.clip(1 - mast(P) / 3.6, 0, 1.15)
        rim = RIM - 0.55 * np.sin(a) - 0.40 * between(a)[0] + 0.25 * np.sin(2 * a + 0.8)
        for at, deep in CLIMB.items():
            rim = rim - deep * np.exp(-((np.mod(a - at + math.pi, math.tau) - math.pi) / 0.25) ** 2)
        return (P[:, 1] - rim - 1.7 * near ** 2 - 0.9 * tall ** 2) / np.sqrt(1 + (0.6 * near) ** 2 + (0.45 * tall) ** 2)

    def gathers(P):
        """The folds of the four sleeves: how far out they stand, sharp on the sleeve and wider and lower the further they run over the bowl."""
        near = [np.exp(-(np.maximum(lump(P), 0) / 6.4) ** 2) for lump, *_ in sleeves]
        tied = [1 - 0.85 * np.exp(-(((P - end) ** 2).sum(1)) / 5.0) for *_, end in sleeves]                     # drawn flat under the rope at a sleeve's end
        out = np.max([0.62 * folds(P, root, e, 11, seed) * q * k for q, k, (_, root, e, seed, _) in zip(near, tied, sleeves)], 0)
        under = np.maximum(np.clip((-cut(P) - 0.9) / 1.8, 0, 1), np.clip((np.hypot(P[:, 0] - MID[0], (P[:, 2] - MID[1]) * HALF / LONG) - HALF - 1.2) / 1.6, 0, 1))
        return out * under * np.clip((P[:, 1] - LOW + 0.6) / 3.0, 0.1, 1)             # they end in the crease under the rim

    def dist(P):
        a, y = azimuth(P), P[:, 1]
        rho = np.hypot(P[:, 0] - MID[0], (P[:, 2] - MID[1]) * HALF / LONG)
        bow, wide = between(a)
        rise = np.clip((y - LOW - 0.8) / 3.2, 0, 1)
        w = 0.14 * waver(P)
        skin, c = outer(P) + w + 1.05 * wide * bow * rise - 0.10 * rise, cut(P)
        skin = wk._join(skin, inner(P) - WALL, 0.5)
        d = np.maximum(skin, c)
        for lump, *_ in sleeves:
            d = wk._join(d, lump(P) + w, PULL)
        d = wk._join(wk._join(d, horn_(P) + w, 5.0), mast(P) + w, 2.6)
        d = d - gathers(P)
        # The roll lies on the wall's edge as a rope would, over the skin and with a dark crease under it; it runs out into the horn.
        fat = ROLL * (1 - 0.6 * np.clip(1.0 - horn_(P) / 2.6, 0, 1)) + 0.10 * np.sin(23 * a + 1.5 * waver(P * 0.4)) * np.clip(waver(P * 0.7) + 0.6, 0, 1)
        d = wk._join(d, np.hypot((rho - HALF + 0.05) / 1.22, c) - fat, 0.12)
        off = np.abs(np.mod(a[:, None] - RIBS[None, :] + math.pi, math.tau) - math.pi).min(1) * 7.6                 # how far beside the next rib
        well = np.maximum(inner(P) + 0.55 * np.sqrt(np.clip(1 - (off / 0.62) ** 2, 0, 1)) * np.clip((y - FLOOR - 0.6) / 1.5, 0, 1), y - RIM - 3.0)
        return np.maximum(d, -well)

    def dress(P, tri):
        mid = P[tri].mean(1)
        return [m["lining"] if q else m["paint"] for q in (inner(mid) < 0.24) & (cut(mid) < -1.0)]
    lumps = [outer, horn_, mast] + [s[0] for s in sleeves]
    lo, hi = np.min([l.lo for l in lumps], 0) - 1.7, np.max([l.hi for l in lumps], 0) + 1.7
    ob = wk._poured("bowl", dist, lo, hi, 4200 if ROUGH else 8800, dress, fine=80 if ROUGH else 135, light=1.04)
    shine(ob, cut)
    return [ob], wk.Lump(dist, lo, hi)


def shine(ob, cut):
    """The daylight through the skin, seen from inside: the lining starts under the rim in the skin's own colour, and further down it is light and warm in
    the middle of each field between two ribs, darker along the ribs and by the floor."""
    me = ob.data
    n = len(me.loops)
    at, co, tone = np.empty(n, np.int32), np.empty(len(me.vertices) * 3, np.float32), np.empty(n * 3, np.float32)
    me.loops.foreach_get("vertex_index", at)
    me.vertices.foreach_get("co", co)
    me.attributes["tone"].data.foreach_get("vector", tone)
    co, tone = co.reshape(-1, 3)[at], tone.reshape(-1, 3)
    P = np.stack([-co[:, 0], co[:, 2], co[:, 1]], 1)
    lined = np.zeros(n, bool)
    for p in me.polygons:
        if me.materials[p.material_index].name.startswith("Lining"):
            lined[p.loop_start:p.loop_start + p.loop_total] = True
    bow, _ = between(azimuth(P))
    up, deep = np.clip((P[:, 1] - FLOOR - 0.4) / 3.4, 0, 1), np.clip((-cut(P) - 1.0) / 1.5, 0, 1)[:, None]
    glow = (np.clip(bow, 0, 1) ** 1.3 * up)[:, None]
    lit = np.array((0.74, 0.72, 0.70)) * (1 - glow) + np.array((1.55, 1.44, 1.30)) * glow
    lit = np.array(m_ratio("paint", "lining")) * (1 - deep) + lit * deep
    tone[lined] = (tone[lined] * (1 - 0.6 * deep[lined]) + 0.6 * deep[lined]) * lit[lined]
    me.attributes["tone"].data.foreach_set("vector", tone.ravel())


def m_ratio(a, b):
    """The colour of one of the skin's two materials as a share of the other's."""
    return [p / q for p, q in zip(SKIN[a], SKIN[b])]


def seams(m, skin):
    """Where the hides of the skin are sewn together: a welt down the bowl from under its rim, drawn shut with coarse stitches."""
    parts = []
    for i, (deg, high, low) in enumerate(((60, 10.6, 5.0), (268, 11.2, 5.4), (350, 10.2, 5.0))):
        x, rows, n = Mould(f"seam{i}"), [], 10
        for j in range(n + 1):
            t = j / n
            a = math.radians(deg + 6 * math.sin(2.6 * t + i))
            c = V((math.cos(a), 0, math.sin(a) * LONG / HALF))
            rows.append(wk.on([skin], V((MID[0], high + (low - high) * t, MID[1])) + c * 12, V((math.cos(a), -0.5 * t, math.sin(a)))))
        for j, f in enumerate(rows):
            down = (rows[min(j + 1, n)].at - rows[max(j - 1, 0)].at).normalized()
            rows[j] = Frame(f.at, f.out, down * -1)
        lie = lambda f, u, v, w: wk.on([skin], f.p(u, v, 3), f.out).at + f.out * w  # noqa: E731
        shape = ((0.40, -0.15), (0.22, 0.14), (-0.22, 0.14), (-0.40, -0.15))
        x.loft([[lie(f, u, 0, w) for u, w in shape] for f in rows], m["paint"], caps=(False, False), closed=False, tones=[_off(0.08) * 0.66 for _ in rows])
        for j, f in enumerate(rows[:-1]):
            lean = 0.16 if j % 2 else -0.2
            cord(x, [lie(f, 0.70, lean, -0.05), lie(f, 0.30, lean * 0.4, 0.32), lie(f, -0.30, -lean * 0.4, 0.32), lie(f, -0.70, -lean, -0.05)], 0.13, m["thread"], 3, 1.25)
        parts.append(x.done())
    # The heads of the ribs, out through the rim.
    x = Mould("heads")
    for a in RIBS[[0, 6, 8]]:
        o = V((math.cos(a), 0, math.sin(a) * LONG / HALF))
        p = V((MID[0], RIM - 0.55 * math.sin(a) + 0.2, MID[1])) + o * (HALF + 0.6)
        lean = V((wk.RNG.uniform(-0.25, 0.25), 1.0, wk.RNG.uniform(-0.25, 0.25))) + o * 0.45
        x.pipe([p, p + lean * 1.2, p + lean * wk.RNG.uniform(1.9, 2.7)], [0.42, 0.40, 0.37, 0.32], m["bough"], 6, 0.3, steps=1, tones=[0.8, 1.3])
    return parts + [x.done()]


# --- the floats: spindles of daub over withies, tarred, their skin drawn up round the foot of the leg that stands on each --------------------------------
FLOATS = {"fl": ((7.6, -0.35, 18.0), (2.8, 2.85, 7.2), (8.3, 0.9, 27.9), (8.7, 0.8, 7.2)), "fr": ((-7.55, -0.35, 17.4), (2.75, 2.8, 7.2), (-6.9, 1.1, 27.4), (-8.7, 0.8, 6.8)),
          "rl": ((7.5, -0.35, -16.8), (2.9, 2.9, 8.2), (8.3, 0.9, -5.4), (7.0, 0.8, -27.9)), "rr": ((-7.45, -0.35, -16.4), (2.9, 2.9, 8.2), (-8.1, 0.8, -5.0), (-7.1, 1.0, -27.6))}


def floats(m):
    parts = []
    for i, (k, (mid, fat, fore, aft)) in enumerate(FLOATS.items()):
        leg = PATHS[k]
        foot = V(LEGS[k][0][-1])
        top = along(leg, next(t / 100 for t in range(60, 101) if along(leg, t / 100).y < 2.9))
        ends = [wk.horn([mid, V(mid).lerp(V(e), 0.72) - V((0, 0.55, 0)), e], fat[0] * 0.84, 0.5) for e in (fore, aft)]
        climb = [wk.horn([(foot.x, -0.3, foot.z), foot + V((0, 0.6, 0)), top], 2.6, thick(k, 0.95) + 0.34)]
        if k[0] == "r":
            post = POSTS[1 if k[1] == "l" else -1]
            climb.append(wk.horn([(post[0][0], -0.3, post[0][2]), V(post[0]).lerp(V(post[1]), 0.5)], 2.1, 1.05))
        egg, waver, up = wk.ball(mid, fat), wk._waves(40 + i, 7), (top - foot).normalized()

        def dist(P, egg=egg, ends=ends, climb=climb, waver=waver, foot=foot, up=up, phase=i * 1.3):
            d = egg(P) + 0.14 * waver(P)
            for l in ends:
                d = wk._join(d, l(P), 1.6)
            for l in climb:
                d = wk._join(d, l(P), 2.6)
            near = np.sqrt(((P - np.array(foot + up * 2.4)) ** 2).sum(1))
            return d - 0.34 * folds(P, foot, up, 11, phase) * np.clip(1.3 - near / 5.2, 0, 1)
        lumps = [egg, *ends, *climb]
        ob = wk._poured(f"float_{k}", dist, np.min([l.lo for l in lumps], 0) - 0.4, np.max([l.hi for l in lumps], 0) + 0.4, 700 if ROUGH else 1060, lambda P, tri: [m["other"]] * len(tri), fine=46 if ROUGH else 64)
        wet(ob)
        parts.append(ob)
        core = Mould(f"stick_{k}")
        for e, b in ((V(fore), V(mid)), (V(aft), V(mid))):
            out = (e - (b.lerp(e, 0.72) - V((0, 0.55, 0)))).normalized()
            core.pipe([e - out * 1.0, e + out * 0.6, e + out * wk.RNG.uniform(1.0, 1.5) + V((0, 0.12, 0))], 0.36, m["bough"], 6, 0.1, steps=1)
            parts += coil(f"nose_{k}{out.z > 0}", m, e + out * 0.1, out, 0.50, 2, 0.26, 0, 9, 0.5)
        parts.append(core.done())
        parts += coil(f"ankle_{k}", m, top - up * 0.1, up, thick(k, 0.95) + 0.20, 3, 0.36, 1.8)
    return parts


def wet(ob):
    """The water's work on a float: black below it, a pale line of salt where it stands, dust on its back."""
    me = ob.data
    n = len(me.loops)
    at, co, tone = np.empty(n, np.int32), np.empty(len(me.vertices) * 3, np.float32), np.empty(n * 3, np.float32)
    me.loops.foreach_get("vertex_index", at)
    me.vertices.foreach_get("co", co)
    me.attributes["tone"].data.foreach_get("vector", tone)
    y, z = co.reshape(-1, 3)[at][:, 2], co.reshape(-1, 3)[at][:, 1]
    line = np.exp(-((y - 0.45 - 0.12 * np.sin(z * 0.9)) / 0.42) ** 2)[:, None]
    under = np.clip((0.2 - y) / 0.6, 0, 1)[:, None]
    tone = tone.reshape(-1, 3) * (1 - 0.35 * under) * (1 + line * np.array((0.55, 0.50, 0.42)))
    me.attributes["tone"].data.foreach_set("vector", tone.astype(np.float32).ravel())


# --- the poles, the raft, the floor ahead ---------------------------------------------------------------------------------------------------------
def frame(m):
    """The long poles at the sides and what carries them, the motor's bearers, the posts at the stern, the floor ahead of the nest: each crossing tied once,
    with thick rope."""
    parts, cross = [], {}
    for s, pts in SIDES.items():
        parts += bough(f"side{s}", m, pts, 0.98, 0.78, 8, wall=8.6, bend=3.5)
        parts += bough(f"post{s}", m, POSTS[s], 0.92, 0.66, 7, bend=2.5)
        path, post, leg = smooth(pts, 4, 3.5), smooth(POSTS[s], 4, 2.5), PATHS["rl" if s > 0 else "rr"]
        for name, other, r in (("post", post, 0.82), ("leg", leg, 1.22)):
            t, u = min(((t / 60, u / 60) for t in range(61) for u in range(61)), key=lambda q: (along(path, q[0]) - along(other, q[1])).length)
            parts += crossed(f"side{s}_{name}", m, along(path, t), way(path, t), 0.84, along(other, u), way(other, u), r, 3 if name == "leg" else 4, both=name == "leg")
        cross[s] = path
    for i, (z, r) in enumerate(((-15.5, 0.86), (-24.3, 0.80))):
        a, b = (min((along(cross[s], t / 100) for t in range(101)), key=lambda p: abs(p.z - z)) for s in (1, -1))
        a, b = a - V((0, 1.52, 0.3 * i)), b - V((0, 1.52, -0.4))
        d = (a - b).normalized()
        parts += pole(f"cross{i}", m, a + d * 2.0, b - d * 1.6, r * 1.08, r * 0.92, 0.012, mat=m["bough"], sides=8, knots=False)
        for s, p in ((1, a), (-1, b)):
            parts += crossed(f"cross{i}{s}", m, p, d, r, p + V((0, 1.52, 0)), (0, 0, 1), 0.84, 2, both=False)
    for s in (-1, 1):
        parts += pole(f"bearer{s}", m, (s * 1.2, BASE - 0.72, -14.2 + s * 0.5), (s * 1.75, BASE - 0.72, -27.4), 0.80, 0.70, 0.008, mat=m["bough"], sides=8, knots=False)
        for z in (-15.5, -24.3):
            x = s * (1.2 + 0.55 * (z + 14.2) / -13.2)
            parts += crossed(f"bearer{s}{z}", m, (x, BASE - 0.72, z), (0, 0, 1), 0.74, (x, 5.72, z), (1, 0, 0), 0.82, 2, both=False)
    return parts + forefloor(m)


def forefloor(m):
    """The floor ahead of the nest: crooked boughs laid close across two long ones, which run out from under the bowl over a pole between the front legs."""
    z0, z1, y = BAY
    parts, x = [], Mould("floor")
    feet = {s: min((along(PATHS[k], t / 100) for t in range(60, 101)), key=lambda p: abs(p.y - y + 3.0)) for s, k in ((1, "fl"), (-1, "fr"))}
    a, b = feet[1] + V((0.4, -0.05, 1.5)), feet[-1] + V((-0.3, 0.05, 1.45))
    parts += pole("yoke", m, a + V((1.0, 0, 0)), b - V((0.9, 0, 0)), 0.80, 0.72, 0.01, mat=m["bough"], sides=8, knots=False)
    for s, p, k in ((1, a, "fl"), (-1, b, "fr")):
        parts += crossed(f"yoke{s}", m, p, (1, 0, 0), 0.78, feet[s], way(PATHS[k], 0.9), 1.08)
    for s in (-1, 1):
        parts += pole(f"long{s}", m, (s * 3.6, y - 1.62, 10.0), (s * 4.6, y - 1.58, z1 + 0.6 + 0.5 * s), 0.74, 0.62, 0.012, mat=m["bough"], sides=7, knots=False)
        parts += crossed(f"long{s}", m, (s * 4.35, y - 1.6, a.z), (s * 0.06, 0, 1), 0.66, (s * 4.35, y - 3.0, a.z), (1, 0, 0), 0.76, 2, both=False)
    n = 13
    for i in range(n):
        t = (i + 0.5) / n
        z, r = z0 + (z1 - z0) * t, wk.RNG.uniform(0.38, 0.62)
        half = 5.2 + 1.3 * math.sin(math.pi * min(1, t * 1.5 + 0.1)) if t < 0.5 else 6.2 * math.sqrt(1 - ((t - 0.42) / 0.68) ** 2)          # an oval, open to the nest
        l, k = half + wk.RNG.uniform(-0.9, 0.7), half + wk.RNG.uniform(-0.9, 0.7)
        skew = wk.RNG.uniform(-0.3, 0.3)
        path = [V((l, y - r, z + skew)), V((l * 0.35, y - r + 0.05, z + wk.RNG.uniform(-0.15, 0.15))), V((-k * 0.4, y - r + 0.05, z + wk.RNG.uniform(-0.15, 0.15))), V((-k, y - r, z - skew))]
        path = path if i % 2 else path[::-1]
        rings, _ = wk._sweep(path, [r * 1.1, r * 1.02, r * 0.96, r * 0.84], 6)
        x.loft(rings, m["pole"], tones=[_off(0.1) for _ in rings], shade=_off(0.2), caps_tone=(1.35, 1.35))
    for s in (-1, 1):                   # a rope over them all along each of the two long ones
        pts = [V((s * (3.9 + 0.5 * math.sin(3 * t)), y + (0.12 if j % 2 else -0.22), z0 + 0.2 + (z1 - z0 - 0.4) * t)) for j, t in enumerate(q / (2 * n) for q in range(2 * n + 1))]
        cord(x, pts, 0.17, m["cord"], 4)
    return parts + [x.done()]


# --- the net and its load ---------------------------------------------------------------------------------------------------------------------------
def load(m):
    """The net hung in the frame behind the nest, its load heaped in it, and the four cords from the boom's ring to the bale on its top."""
    parts = BAG.net("net", m["thread"])
    x = Mould("edge")
    edge = [BAG.at(u, v, -0.15) for u, v in [(1, t / 4 - 1) for t in range(9)] + [(1 - t / 3, 1) for t in range(1, 6)] + [(-1, 1 - t / 4) for t in range(9)] + [(-1 + t / 3, -1) for t in range(1, 6)]]
    cord(x, edge + edge[:2], 0.36, m["cord"], 6)
    parts.append(x.done())
    for s, pts in SIDES.items():
        path = smooth(pts, 4, 3.5)
        for i, z in enumerate((-6.6, -9.6, -12.9)):
            p = min((along(path, t / 100) for t in range(101)), key=lambda q: abs(q.z - z))
            q = V((s * BAG.half, float(BAG.height(s, (z - BAG.mid) / BAG.long)) + 0.15, z))
            x = Mould(f"sling{s}{i}")
            rig.bind(x, m["cord"], (p + q) / 2, (0, 0, 1), [(p, (0, 0, 1), 0.86), (q, (0, 0, 1), 0.36)], 2, 0.26, 0.5, 11)
            parts.append(x.done())
    parts += rig.sack("sack0", m, m["canvas"], (0.3, 3.0, -7.6), (7.0, 11.0, -7.2), 3.3, BAG)
    parts += rig.sack("sack1", m, m["burlap"], (-0.5, 3.0, -8.0), (-7.4, 10.4, -8.6), 3.35, BAG)
    parts += rig.sack("sack2", m, m["canvas"], (-2.5, 2.3, -11.4), (-3.7, 11.6, -13.3), 3.2, BAG, light=0.9)
    parts += rig.crock("crock", m, m["clay"], (2.8, 4.4, -11.9), 1.80, (0.05, 1, -0.04))
    parts += rig.bale("bale", m, m["wrap"], (-0.5, 12.0, -7.4), (8.6, 4.6, 5.2), (3, 8, -4))
    return parts


# --- all else -------------------------------------------------------------------------------------------------------------------------------------
def rigging(m, skin):
    """The beam from the horn's tip to the fork of the mast, the bale in its sling hung from it, webs in its corners, the branches with the lantern and the
    grapnel, the ladders."""
    parts = bough("beam", m, BEAM, 0.86, 0.52, 8, bend=2.4, unrest=0.05) + coil("horntip", m, V(HORN[-1]) + V((-0.05, 0.05, 0.1)), V(HORN[-1]) - V(HORN[-2]), 0.98, 3, 0.36, 2.0)
    parts += bough("mast", m, MAST, 1.12, 0.52, 8, wall=8.6) + bough("prong", m, PRONG, 0.74, 0.42, 7)
    beam, x = smooth(BEAM, 4, 2.4), Mould("sling")
    at = lambda px: min((along(beam, t / 200) for t in range(60, 201)), key=lambda p: abs(p.x - px))  # noqa: E731
    fork = at(-8.5)
    parts += crossed("fork", m, fork, (1, 0.14, -0.35), 0.56, fork - V((0, 0.9, 0)), (-0.1, 1, -0.3), 0.66, 2)
    end = at(-0.5)
    ring = end - V((0, 2.1, 0.5))
    rig.bind(x, m["cord"], end, (1, 0.05, 0), [(end, (1, 0.05, -0.2), 0.68)], 3, 0.26, 0.5, 10)
    cord(x, [end - V((0, 0.6, 0.1)), ring], 0.26, m["cord"], 6)
    x.turned(ring - V((0, 0.55, 0.0)), "+y", [(0, 0.36), (0.2, 0.54), (0.5, 0.54), (0.75, 0.32)], m["cord"], 8, tones=[0.7, 1, 1, 0.8])
    for u, w in ((-2.7, -2.1), (-2.5, 2.2), (2.6, -2.2), (2.5, 2.0)):
        cord(x, slack(ring - V((0, 0.35, 0)), V((-0.5 + u, 13.95, -7.4 + w)), -0.12, 3), 0.2, m["cord"], 5)
    parts.append(x.done())
    # Webs in the two corners under the beam.
    parts += web("corner0", m, [(5.9, 16.2, -4.4), (5.6, 14.6, -3.2), (5.0, 13.6, -2.4)], [at(4.6) - V((0, 0.6, 0)), at(3.0) - V((0, 0.6, 0)), at(1.4) - V((0, 0.6, 0))], 5, 3, 0.04, 0.2, 0.05)
    parts += web("corner1", m, [(-8.3, 15.2, -2.0), (-8.0, 13.8, -1.6), (-7.6, 12.9, -1.2)], [at(-7.2) - V((0, 0.55, 0)), at(-5.6) - V((0, 0.55, 0)), at(-3.8) - V((0, 0.55, 0))], 5, 3, 0.04, 0.2, 0.05)
    # The branches of the two front knees.
    knee = {k: V(LEGS[k][0][2]) for k in LEGS}
    parts += pole("branch_fl", m, knee["fl"] + V((0, -0.6, -0.2)), V(LANTERN) + V((0.1, 0.55, 1.0)), 0.78, 0.42, 0.06, mat=m["bough"], sides=7)
    parts += graft("lantern", dict(m, iron=m["black"], accent=m["horn"]), "lantern", LANTERN, size=1.15)
    g = V(GRAPNEL)
    parts += pole("branch_fr", m, along(PATHS["fr"], THIGH["fr"] + 0.13), g + V((-0.2, 1.3, 0.9)), 0.74, 0.46, 0.05, mat=m["bough"], sides=7)
    x = Mould("becket")
    for s in (-0.18, 0.18):
        eye, q = g + V((0, -0.14, 0)), g + V((-0.13, 1.2, 0.1))
        pts = [eye + V((s * 0.4, 0, 0.1))] + [q + V((s, 0.66 * math.sin(t), 0.66 * math.cos(t))) for t in (math.radians(-15 + 42 * j) for j in range(6))] + [eye + V((s * 0.4, 0, -0.1))]
        cord(x, pts, 0.16, m["cord"], 4)
    parts.append(x.done())
    # The way in: a ladder from the right float's tail, a notched trunk with pegs from the left one's.
    parts += ladder("ladder", m, (-10.2, 13.4, 8.6), (-9.7, 1.4, 9.2), 3.7, (0.0, 0, 1), 2.5)
    trunk = [(9.2, 0.7, 9.8), (10.0, 6.6, 9.4), (10.1, 11.0, 8.4), (10.4, 14.2, 8.6)]
    parts += bough("trunk", m, trunk, 0.62, 0.44, 7, bend=3.0)
    x, path = Mould("pegs"), smooth(trunk, 4, 3.0)
    for i in range(5):
        p = along(path, 0.20 + 0.155 * i)
        s = 1 if i % 2 else -1
        x.pipe([p - V((0.05, 0, s * 0.6)), p + V((0.1, 0.12, s * 1.9))], 0.32, m["pole"], 6, tones=[1.0, 1.25])
    parts.append(x.done())
    parts += comb("comb", m, wk.on([skin], (-12, 8.4, 2.4), (-1, 0.0, -0.25)).moved(0, 0, -0.35), 4.6, 4.2, 0.80, 1.1)
    return parts


def machine(m):
    """What stands round the bought motor and doesn't swing: the iron yoke on the bearers' ends, the shaft and the housing over the swivel, the chimney's
    foot under the motor's pipes, the fuel's jar, and the helm's two cords, which run along the side poles and round the drum."""
    parts, (_, my, mz) = [], MOTOR
    x = Mould("yoke")
    x.box(Frame((0, BASE + 0.02, mz), "+y", "+z"), 4.9, 2.3, 0.34, m["iron"], 0.12, tone=0.55)
    h = BASE + 1.9
    x.turned((0, h, -21.6), "-z", [(0, 0.42), (3.5, 0.42), (3.55, 0.66), (3.9, 0.66), (3.95, 0.46), (4.5, 0.46)], m["iron"], 9, tones=[0.8, 0.9, 0.7, 1.0, 0.7, 0.8])
    x.box(Frame((0, h - 0.55, mz + 0.1), "+y", "+z"), 1.9, 2.5, 1.5, m["iron"], 0.28, tone=0.5)
    x.turned((0, h + 0.9, mz), "+y", [(0, 0.72), (0.22, 0.72), (0.3, 0.5), (0.62, 0.42)], m["iron"], 8, tones=[0.4, 0.55, 0.45, 0.55])
    for s in (-1, 1):
        x.bar((s * 1.55, BASE + 0.2, mz + 0.95), (s * 0.8, h - 0.5, mz + 1.0), 0.42, 0.5, m["iron"], tones=[0.7, 0.8])
    # The jar and the hose from its lid to the motor's side.
    jx, jy, jz = JAR
    parts += jar("jar", m, JAR, 1.02, m["clay"]) + pole("sill0", m, (jx - 2.2, jy - 0.42, jz + 0.9), (-1.2, BASE + 0.28, jz + 0.7), 0.42, 0.38, 0.01, mat=m["bough"], sides=6, knots=False) \
        + pole("sill1", m, (jx - 2.0, jy - 0.42, jz - 0.9), (-1.2, BASE + 0.28, jz - 1.0), 0.42, 0.38, 0.01, mat=m["bough"], sides=6, knots=False)
    x.pipe([(jx + 0.9, jy + 3.2, jz), (jx + 1.9, jy + 3.3, jz - 0.3), (jx + 3.0, jy + 1.3, jz - 1.0), (-1.6, BASE + 1.7, BED + 0.6)], 0.24, m["rubber"], 5, 1.4, steps=3)
    # The helm's cords.
    for s, pts in SIDES.items():
        path = smooth(pts, 4, 3.5)
        run = [(s * 6.4, 10.0, -1.6)] + [along(path, t) + V((-s * 0.25, 1.05, 0)) for t in (0.30, 0.55, 0.80, 0.955)]
        cord(x, run + [V((s * 1.17, my + 0.72, mz + 0.35))], 0.17, m["cord"], 4)
        p = along(path, 0.955)
        rig.bind(x, m["cord"], p, way(path, 0.9), [(p, way(path, 0.9), 0.80), (p + V((-s * 0.25, 1.05, 0)), way(path, 0.9), 0.14)], 2, 0.26, 0.5, 11)
    return parts + [x.done()] + chimney(m)


def chimney(m):
    """The exhaust: a crooked little chimney of tarred daub, its foot under the motor's pipes."""
    x, top = Mould("chimney"), V(STACK)
    path = smooth([(1.7, 6.7, -22.6), (3.7, 6.5, -23.0), (5.0, 8.4, -24.2), (4.7, 10.6, -24.9), top], 3)
    n, out = len(path) - 1, V((0.1, 1, -0.3)).normalized()
    path[-1] = top
    radii = [float(np.interp(i / n, (0, 0.2, 0.5, 0.75, 0.93, 1), (1.0, 1.1, 1.05, 0.88, 1.02, 0.95))) * _off(0.05) for i in range(n + 1)]
    rings, _ = wk._sweep(path, radii, 11)
    for back, r in ((0.0, 0.64), (1.5, 0.5)):
        rings.append([top - out * back + (p - top).normalized() * r for p in rings[n]])
    x.loft(rings, m["other"], tones=[_off(0.1) for _ in range(n)] + [1.2, 0.8, 0.3], caps=(True, True), caps_mat=(None, m["hole"]))
    return [x.done()]


def leg(m):
    """What swings behind the motor: the drum the helm's cords run round, an iron tube bound to a split bough, the screw's gear on its foot, a fin of skin behind
    it; it swings about MOTOR."""
    x, y, z = MOTOR
    sx, sy, sz = SCREW
    k = Mould("leg")
    k.turned((x, y + 0.36, z), "+y", [(0, 1.3), (0.14, 1.34), (0.2, 1.08), (0.54, 1.08), (0.6, 1.34), (0.74, 1.3)], m["raw"], 12, tones=[0.7, 1.05, 0.55, 0.55, 1.05, 1.0])
    k.pipe([(x, y + 0.6, z), (x, sy + 1.6, z), (sx, sy + 0.2, z - 0.4)], 0.5, m["iron"], 8)
    k.turned((0, sy, sz + 0.2), "+z", [(0, 0.5), (0.4, 0.85), (2.2, 0.9), (2.9, 0.4)], m["iron"], 10)
    parts = [k.done()] + pole("splint", m, (0.1, y - 1.4, z + 0.8), (0, sy + 0.9, z + 0.72), 0.7, 0.5, 0.02, mat=m["bough"])
    for h in (5.0, 1.6, -0.8):
        parts += coil(f"bind{h}", m, (0, h, z + 0.36), "+y", 0.98, 2, 0.28, 0, 11)
    return parts + wing("fin", m, (0, 4.4, z - 0.5), (0, -1.0, z - 0.6), 2.4, up="+x", veins=3, thick=0.4, spar=0.4, belly=0.1)


# --- what goes on the floor ahead of the nest --------------------------------------------------------------------------------------------------
BENCH = ((4.75, 19.3), (4.75, 24.7))                       # where its two sit (x, z), across, their feet towards the other side


def bench(m):
    """The bench for two along the floor's left edge, made as the nest is: a wall of skin over bent boughs with a rolled rim, high behind them and low at both
    ends, under their arms; a stuffed hide in it to sit on; tied down to the floor."""
    y0, (cx, cz), (a, b), power = BAY[2], (1.5, 22.0), (5.05, 5.45), 2.8
    ribs, waver = (18.8, 22.0, 25.2), wk._waves(77, 5)

    def around(P):
        """How far out of the middle of the wall a point is: half an oval, open to the right."""
        u, v = np.maximum(P[:, 0] - cx, 0), P[:, 2] - cz
        rho = ((u / a) ** power + (np.abs(v) / b) ** power) ** (1 / power)
        return (rho - 1) * np.where(rho > 1e-3, np.hypot(u, v) / np.maximum(rho, 1e-3), b)

    def top(x):
        return y0 + 2.65 + 4.1 * np.clip((x - 1.5) / 4.8, 0, 1) ** 4
    edge = [(u, float(top(u)), cz + s * b * (1 - (max(0, u - cx) / a) ** power) ** (1 / power)) for s, us in ((-1, (0.75, 2.0, 3.2, 4.2, 4.9, 5.5, 5.95, 6.25, 6.42)), (1, (6.55, 6.42, 6.25, 5.95, 5.5, 4.9, 4.2, 3.2, 2.0, 0.75))) for u in us]
    rolled = spire(edge, [0.62] + [0.72] * (len(edge) - 2) + [0.62], 0.5)
    pad = wk.box((3.3, y0 + 0.95, cz), (5.6, 2.35, 10.8), r=0.8)

    def dist(P):
        d = around(P)
        ridge = np.max([np.exp(-((P[:, 2] - z) / 0.50) ** 2) for z in ribs], 0) * np.clip(P[:, 0] - 4.0, 0, 1)
        wall = np.maximum(np.maximum(np.abs(d) - 0.42 - 0.40 * ridge * (d > 0), P[:, 1] - top(P[:, 0])), np.maximum(0.7 - P[:, 0], y0 - 0.3 - P[:, 1]))
        return wk._join(wall, rolled(P) - 0.06 * waver(P * 1.7), 0.25)

    def soft(P):
        dent = np.max([np.exp(-(((P[:, 0] - x + 0.4) / 2.2) ** 2 + ((P[:, 2] - z) / 2.2) ** 2)) for x, z in BENCH], 0)
        q = pad(P) + 0.34 * dent * (P[:, 1] > y0 + 1.0) + 0.30 * np.exp(-((P[:, 2] - cz) / 0.5) ** 2) - 0.05 * waver(P)
        return np.maximum(q, around(P) + 0.1)
    lo, hi = np.array((0.0, y0 - 0.4, cz - b - 1.2)), np.array((cx + a + 1.2, y0 + 7.8, cz + b + 1.2))
    parts = [wk._poured("bench", dist, lo, hi, 700 if ROUGH else 1500, lambda P, tri: [m["paint"]] * len(tri), fine=60 if ROUGH else 92, light=1.04),
             wk._poured("cushion", soft, pad.lo - 0.3, pad.hi + 0.3, 420, lambda P, tri: [m["hide"]] * len(tri), fine=60)]
    skin, x = wk.Lump(lambda P: np.minimum(dist(P), soft(P)), lo, hi), Mould("bench_boughs")
    for z, l in zip(ribs, (1.5, 2.2, 1.8)):               # the heads of its boughs, out through the rim
        u = cx + a * (1 - (abs(z - cz) / b) ** power) ** (1 / power)
        p = V((u + 0.1, float(top(u)), z))
        x.pipe([p, p + V((0.1, 1.0, 0.05)), p + V((0.15, 0.8 + l * 0.8, wk.RNG.uniform(-0.3, 0.3)))], [0.42, 0.40, 0.37, 0.32], m["bough"], 6, 0.3, steps=1, tones=[0.8, 1.3])
    st = [((5.98, y0 + 3.6), (-1, 0.05)), ((5.92, y0 + 5.6), (-1, 0.1)), ((6.0, y0 + 7.0), (-0.7, 0.7)), ((6.65, y0 + 7.45), (0, 1)), ((7.35, y0 + 6.9), (0.8, 0.6)), ((7.45, y0 + 5.0), (1, 0.05)), ((7.5, y0 + 3.7), (1, 0))]
    wk._sheet(x, [((u, v, 23.75), (*o, 0)) for (u, v), o in st], 1.75, m["hide"], V((0, 0, 1)), 0.28, 6, 0.5, seed=4)
    for z in (17.9, 23.4, 26.2):                          # what ties it to the floor
        out = cx + a * (1 - min(1, abs(z - cz) / b) ** power) ** (1 / power)
        cord(x, [(out + 0.35, y0 + 2.6, z), (out + 0.75, y0 + 1.6, z + 0.1), (out + 0.55, y0 + 0.1, z), (out - 0.9, y0 - 1.3, z - 0.1)], 0.26, m["cord"], 5)
    over = [wk.on([skin], (u, y0 + 1.5, cz), "+y").at for u in (4.9, 3.6, 2.2, 1.2)]
    cord(x, [p + V((0, 0.05, 0)) for p in over] + [(0.45, y0 + 1.1, cz), (0.35, y0 - 0.1, cz)], 0.24, m["cord"], 5)
    # The seam in its back, drawn shut with coarse stitches.
    rows = [wk.on([skin], (6.0, y0 + 5.6 - 0.5 * i, 20.3 + 0.12 * math.sin(i)), "+x") for i in range(9)]
    for i, f in enumerate(rows):
        cord(x, [f.p(-0.55, 0.16, -0.05), f.p(-0.2, 0.05, 0.22), f.p(0.2, -0.05, 0.22), f.p(0.55, -0.16, -0.05)], 0.11, m["thread"], 3, 1.25)
    return parts + [x.done()]


def heap(m):
    """The second load, heaped on the floor and higher than the one behind: bales at the back, sacks and a crock before and on them, a roll of hides; under a
    net tied down all round. Low enough that the driver looks over it."""
    y0, at, half = BAY[2], (0.45, 22.3), (5.85, 5.15)
    floor = rig.Ground(y0)
    goods = rig.bale("bale0", m, m["wrap"], (2.9, y0 + 2.15, 19.9), (6.0, 4.3, 4.5), (0, 6, 0))
    goods += rig.bale("bale1", m, m["burlap"], (-2.8, y0 + 1.9, 20.6), (4.6, 3.8, 4.4), (0, -14, 3), 2)
    goods += rig.crock("crock1", m, m["clay"], (-2.3, y0 - 0.1, 24.5), 1.2, (-0.05, 1, 0.04))
    goods += rig.sack("sack3", m, m["canvas"], (0.5, y0 + 1.6, 24.4), (5.5, y0 + 2.7, 24.8), 1.85, floor)
    goods += rig.sack("sack4", m, m["canvas"], (2.6, y0 + 5.7, 19.0), (1.5, y0 + 4.9, 25.4), 1.85, floor, light=0.95)
    goods += rig.sack("sack5", m, m["burlap"], (-2.5, y0 + 5.0, 18.7), (-3.4, y0 + 5.0, 24.6), 1.65, floor, light=0.95)
    goods += graft("roll", m, "roll", (5.0, y0 + 4.9, 21.0), axis=(-0.10, -0.03, 1), length=5.2, r=0.95)
    parts = goods + rig.drape("net", m, goods, at, half, y0)
    x = Mould("ties")
    for deg in (12, 58, 100, 140, 196, 238, 300, 340):
        u, v = rig.oval(at, half, math.radians(deg))
        q = V((u, y0 + 0.3, v))
        inward = (V((at[0], 0, at[1])) - V((u, 0, v))).normalized()
        cord(x, [q + V((0, 0.42, 0)) + inward * 0.1, q - inward * 0.45, q + V((0, -0.9, 0)) + inward * 0.2, q + V((0, -1.7, 0)) + inward * 1.1], 0.2, m["cord"], 4)
    return parts + [x.done()]


# --- the armour: improvised, over what is hit first ------------------------------------------------------------------------------------------------
def flap(name, m, skin, a0, a1, drop, n=7):
    """A raw hide thrown over the bowl's rim between two azimuths (degrees), from its inside over the roll and drop down the wall, held by cords."""
    x, rows, far = Mould(name), [], np.arange(0.0, 5.0, 0.05)
    reach = lambda c, d: c + d * float(far[np.argmax(skin(np.array(c) + far[:, None] * np.array(d)) > 0)])  # noqa: E731
    for i in range(n):
        t = i / (n - 1)
        a = math.radians(a0 + (a1 - a0) * t)
        o = V((math.cos(a), 0, math.sin(a) * LONG / HALF))
        out, foot = o.normalized(), V((MID[0], 0, MID[1])) + o * HALF
        c = V((foot.x, wk.on([skin], (foot.x, 12.6, foot.z), "+y").at.y - ROLL, foot.z))
        turns = [170 + wk.RNG.uniform(-12, 8), 135, 100, 65, 30, 0]
        line = [(reach(c, d), d) for d in (out * math.cos(math.radians(q)) + V((0, math.sin(math.radians(q)), 0)) for q in turns)]
        end = drop * (0.78 + 0.22 * math.sin(math.pi * t)) * wk.RNG.uniform(0.86, 1.0)
        for k in (0.45, 0.72, 1.0):
            line.append((reach(c - V((0, end * k, 0)) - out * 0.4, out), out))
        rows.append([p + d * (0.34 + wk.RNG.uniform(-0.05, 0.08)) for p, d in line] + [p + d * 0.06 for p, d in line[::-1]])
    k = len(rows[0]) // 2
    x.loft(rows, m["hide"], tones=[_off(0.10) for _ in rows], side=[_off(0.08) for _ in range(k - 1)] + [1.15] + [0.6] * (k - 1) + [1.1])
    for i in (1, n - 2):                                  # sewn on through the skin
        p, q = rows[i][k - 1], rows[i][k - 2]
        for s in (-0.35, 0.35):
            cord(x, [q.lerp(p, 0.5) + V((0, 0.1, s)), p + (p - rows[i][k]) * 0.6 + V((0, 0, s * 0.6)), p - V((0, 0.8, 0)) - (p - rows[i][k]) * 0.8], 0.13, m["cord"], 3)
    return [x.done()]


def scrap(m, skin):
    """Scrap armour: a framed hide and a hurdle leaning over the rim ahead of the two, boards along the passenger's side and a raw hide over the driver's, another
    framed hide, boards and wrappings tied to the legs, and a hurdle and a third hide on the long poles beside the motor and its fuel."""
    parts = []
    f = Frame((3.4, 16.1, 14.25), (0.16, 0.52, 0.84))      # its frame clear of the shoulder of whoever sits on the bench's rear seat
    parts += rig.framed("hide0", m, f.p, 5.8, 5.6, 0.7, dip=0.36)
    parts += pole("strut", m, f.p(-0.6, 2.8, -0.1), (2.7, 13.1, 12.6), 0.42, 0.34, 0.01, mat=m["bough"], sides=6, knots=False)
    g = Frame((-3.7, 13.2, 17.3), (-0.28, 0.32, 0.90))
    h = rig.bowed(g, 10.0)
    parts += rig.hurdle("hurdle0", m, h, 4.4, 4.9, 5, 0.14, over=(0.3, 0.9), under=(0.2, 0.5))
    x = Mould("stays")
    for u in (-1.35, 1.4):                                 # ropes over the roll to the hurdle's sticks
        a = h(u, 1.6, 0.5)
        b, c = wk.on([skin], (a.x * 0.96, 12.6, a.z - 2.6), "+y").at, wk.on([skin], (a.x * 0.90, 12.2, a.z - 5.5), (0, 0.45, -1)).at
        cord(x, [h(u, 1.0, 0.55), a, h(u, 2.0, 0.1), b + V((0, 0.1, 0)), c + V((0, 0.1, -0.05))], 0.2, m["cord"], 4)
    for v in (-0.5, 1.4):                                 # and from the hide's frame to the left knee
        p, q = f.p(3.2, v, -0.3), along(PATHS["fl"], THIGH["fl"] * (0.90 + 0.05 * v))
        cord(x, slack(p, q - V((0.8, 0, 0)), 0.1, 3), 0.2, m["cord"], 4)
    q = along(PATHS["fl"], THIGH["fl"] * 0.92)
    rig.bind(x, m["cord"], q, way(PATHS["fl"], THIGH["fl"] * 0.9), [(q, way(PATHS["fl"], THIGH["fl"] * 0.9), thick("fl", 0.4) + 0.06)], 3, 0.3, 0.52, 12)
    s = Frame((7.35, 13.3, 4.9), (0.98, -0.21, 0.0))
    parts += rig.slabs("slabs0", m, s.p, [(1.75, 0.52, -4.4, 2.6), (0.62, 0.56, -4.0, 3.9), (-0.55, 0.55, -4.6, 3.2), (-1.7, 0.50, -4.2, 4.3)], (-0.2, 2.0))
    parts += flap("flap0", m, skin, 177, 204, 2.6)
    # The legs ahead: a framed hide on the left one, split boughs down the right one's shin.
    k = V((9.0, 9.0, 20.6))
    e = Frame((10.60, 8.9, 20.9), (1, 0.06, 0.12))
    parts += rig.framed("hide1", m, e.p, 4.7, 6.2, 0.5)
    for v in (-1.7, 1.6):
        p = along(PATHS["fl"], rig.nearest(PATHS["fl"], k + V((0, v, 0))))
        rig.bind(x, m["cord"], p, "+y", [(p, (0, 1, 0), 1.16), (e.p(2.35, v, -0.3), (0, 1, 0), 0.36), (e.p(-2.35, v, -0.3), (0, 1, 0), 0.36)], 2, 0.24, 0.44, 16)
    e = Frame((-9.35, 7.0, 20.75), (-0.60, 0.02, 0.80), (0.10, 1, 0))
    parts += rig.slabs("slabs1", m, e.p, [(-1.05, 0.50, -4.7, 3.6), (0.0, 0.55, -4.1, 4.7), (1.05, 0.48, -4.9, 3.0)], ())
    for v in (-2.7, 2.0):
        p = along(PATHS["fr"], rig.nearest(PATHS["fr"], e.p(0, v, -1.2)))
        rig.bind(x, m["cord"], p, "+y", [(p, (0, 1, 0), 1.05), (e.p(-0.9, v, 0.1), (0, 1, 0), 0.55), (e.p(0.9, v, 0.1), (0, 1, 0), 0.55)], 3, 0.26, 0.48, 16)
    # Hides wrapped round the two behind.
    for leg_, (t0, t1) in (("rl", (0.60, 0.80)), ("rr", (0.58, 0.77))):
        path, rings = PATHS[leg_], []
        for i in range(6):
            t = t0 + (t1 - t0) * i / 5
            p, w = along(path, t), way(path, t)
            ex, ey, _ = wk._axes(w)
            out = thick(leg_, t) * 1.2 + (0.30 if i % 5 else 0.18)
            rings.append([p + w * (wk.RNG.uniform(-0.45, 0.45) if i in (0, 5) else 0) + (ex * math.cos(math.tau * j / 12) + ey * math.sin(math.tau * j / 12)) * out * (1.09 if j % 3 == 0 else 0.98) for j in range(12)])
        x.loft(rings, m["hide"], tones=[1.1, 0.95, 1.05, 0.95, 1.05, 0.8])
        for t in (0.2, 0.55, 0.86):
            t = t0 + (t1 - t0) * t
            p, w = along(path, t), way(path, t)
            rig.bind(x, m["cord"], p, w, [(p, w, thick(leg_, t) * 1.2 + 0.32)], 2, 0.26, 0.48, 12)
    # Beside the motor and its fuel.
    e = Frame((8.35, 8.3, -17.8), (1, 0.10, 0))
    parts += rig.hurdle("hurdle1", m, e.p, 8.2, 5.8, 7, 0.10)
    e1 = Frame((-8.35, 8.2, -18.5), (-1, 0.12, 0))
    parts += rig.framed("hide2", m, e1.p, 7.4, 5.4, 0.7)
    for side, f, us, r in ((1, e, (-2.4, 2.5), 0.72), (-1, e1, (-2.1, 2.3), 0.30)):
        path = smooth(SIDES[side], 4, 3.5)
        for u in us:
            z = f.p(u, 0, 0).z
            p = min((along(path, t / 100) for t in range(101)), key=lambda q: abs(q.z - z))
            if side > 0:                                  # round the hurdle and the pole
                rig.bind(x, m["cord"], p, "+z", [(p, (0, 0, 1), 0.86), (f.p(u, p.y - f.at.y, 0), (0, 0, 1), r)], 3, 0.26, 0.48, 14)
            else:                                         # from the hide's upper bough over the pole
                rig.bind(x, m["cord"], p, "+z", [(p, (0, 0, 1), 0.86), (f.p(u, 2.7, 0.30), (0, 0, 1), 0.33)], 2, 0.24, 0.44, 14)
    return parts + [x.done()]


def people(m):
    parts = []
    for name, at in (("driver", DRIVER), ("mate", MATE)):
        parts += seat(name, m, at, floor=FLOOR, height=6.4, mat=m["paint"])
    return parts + helm("helm", m, DRIVER, 13.0)


def materials_(m):
    """The kit's materials, and this boat's own: old hemp for its lashings, a lighter lining, tar without a tint, the cloths and the clay of its load."""
    wk.YEARS["tar"] = ((0.50, 0.49, 0.48), (1.22, 1.18, 1.10), (0.72, 0.71, 0.70), (0.70, 0.68, 0.66), 1.45)
    m["paint"] = T("Cast", "daub.png", 44, own=True, rough=0.98, tint=SKIN["paint"])
    m["paint"]["years"] = "paper"
    m["bough"] = T("Bough", "bough.png", 15, own=True, rough=0.97, tint=(0.152, 0.122, 0.094))
    m["pole"] = T("Pole", "bough.png", 15, own=True, rough=0.97, tint=(0.172, 0.138, 0.107))
    m["lining"] = T("Lining", "daub.png", m["paint"]["tile"], own=True, rough=0.98, tint=SKIN["lining"])
    m["lining"]["years"] = "paper"
    m["other"] = T("Other", "daub.png", 40, own=True, rough=0.98, tint=(0.112, 0.097, 0.082))
    m["other"]["years"] = "tar"
    m["cord"] = T("Cord", "rope.png", 9, own=True, rough=0.95, tint=(0.248, 0.229, 0.205))
    m["canvas"] = T("Canvas", "Tiling_Cloth_diffuse.dds", 13, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.41, 0.40, 0.37))
    m["burlap"] = T("Burlap", "Tiling_Cloth_diffuse.dds", 11, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.30, 0.285, 0.26))
    m["wrap"] = T("Wrap", "Tiling_Cloth_diffuse.dds", 19, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.35, 0.333, 0.30))
    m["hide"] = T("Hide", "Leatheresque_DIF.dds", 13, "Leatheresque_NML.dds", rough=0.95, tint=(0.31, 0.275, 0.27))
    m["iron"] = T("Iron", "relic_dark.png", 23, own=True, rough=0.9, tint=(0.44, 0.41, 0.385))
    m["raw"] = T("Raw", "relic_dark.png", 23, own=True, rough=0.9, tint=(0.58, 0.55, 0.52))
    m["iron"]["years"] = m["raw"]["years"] = "basalt"
    m["black"] = T("Black", "relic_dark.png", 23, own=True, rough=0.9, tint=(0.235, 0.215, 0.198))
    m["rope"] = T("Rope", "rope.png", 2, own=True, rough=0.95, tint=(0.30, 0.282, 0.26))
    m["leather"] = T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.34, 0.35, 0.37))
    m["horn"] = T("Horn", "daub.png", 9, own=True, rough=0.98, tint=(0.36, 0.25, 0.135))
    m["clay"] = T("Clay", "daub.png", 15, own=True, rough=0.98, tint=(0.185, 0.132, 0.098))
    m["thread"] = T("Thread", "daub.png", 9, own=True, rough=0.98, tint=(0.24, 0.20, 0.16))
    m["comb"] = T("Comb", "daub.png", 14, own=True, rough=0.98, tint=(0.17, 0.133, 0.098))
    return m


def stock_engine(mat):
    """The stock engine as it stands in the bay, for the picture in the window: its mesh from the mod's folder."""
    bm = bmesh.new()
    for part in ogre_mesh.read(mod_file(f"{OUT_DIR}/meshes/madbeep_engine_twin2.mesh")):
        corners = [bm.verts.new(B(V(p) + V((0, BASE, BED)))) for p in part.positions]
        for t in part.triangles:
            bm.faces.new([corners[i] for i in t])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    return mesh_object("stock_engine", bm, mat)


def main():
    reset()
    reseed(7)
    m = materials_(materials("paper", "soot"))
    body, skin = nest_bowl(m)
    body += floats(m)
    for k, (points, r0, r1) in LEGS.items():
        body += bough(f"leg_{k}", m, points, r0, r1, 10, wall=8.8)
        end, e, r = sleeve_end(k)
        body += rig.cuff(f"cuff_{k}", m, skin, end - e * 0.4, e, r + 1.3)
    body += seams(m, skin) + frame(m) + load(m) + rigging(m, skin) + machine(m) + people(m)
    if "--count" in ARGS:                                 # each part's triangles, the most first, and how far it reaches across
        for ob in sorted((o for o in flat(body) if o.type == "MESH"), key=lambda o: -len(o.data.polygons)):
            ob.data.calc_loop_triangles()
            xs, ys, zs = zip(*((ob.matrix_world @ v.co)[:] for v in ob.data.vertices))
            print(f"COUNT {len(ob.data.loop_triangles)} {ob.name} x {-max(xs):.1f}..{-min(xs):.1f}")
    save = lambda name, parts, y=0.0, runs=0.0: finish(name, parts, f"{OUT_DIR}/meshes/madbeep_strider_{name}.mesh", PREFIX, low=-3.0 - y, high=5.0 - y, runs=runs, samples=16 if ROUGH else 48)  # noqa: E731
    used = save("body", body, runs=0.0 if ROUGH else 0.2)
    used += save("motor", moved(leg(m), *(-c for c in MOTOR)), MOTOR[1])
    used += save("seats", bench(m)) + save("cargo", heap(m)) + save("armour_scrap", scrap(m, skin))
    write_tiled_materials(f"{OUT_DIR}/materials/madbeep_strider_nest.material", PREFIX, used, OUT_DIR)
    if PICTURE:
        made = bpy.data.objects
        picture([made["body"], stock_engine(m["iron"]), fitted_screw("stock", SCREW, 1.3)], PICTURE, [placed(made["motor"], MOTOR)])


main()
