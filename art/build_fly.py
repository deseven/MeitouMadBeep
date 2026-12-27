"""Builds the Fly in Blender (headless) and writes its game meshes: a one-seat helicopter that is little more than a chest of ribs. One painted
spine runs from over the pilot's head back to the tail; five hoops hang from it an even step apart and sweep ahead on their way down, the front three
closed under the painted pan the pilot sits in, the hind two open at the bottom under the engine; one rail ties their feet together from the boom
round the nose. A deck closes the pan's bow over the pilot's feet. The same step goes on along the tail boom, whose hoops get smaller up to the iron
curl round the tail rotor. The Firefly's small brother (firefly_look: its paint, iron, hoops and rivets).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_fly.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_fly_body, madbeep_fly_tank, _tank_enlarged and _tank_longrange, madbeep_fly_rotor and _rotor_long, madbeep_fly_tailrotor,
madbeep_fly_wheel and _wheel_small, madbeep_fly_armour_scrap .mesh and madbeep_fly_cage.material.

Geometry is in the game's vehicle space (units of 10 cm; +x the left, y up, z forward, the origin at the physics box's middle): the box is
16 by 16 by 78, the ground at rest at y -11.2. What the code places (Fly.cs has the same figures): HUB, TAIL_HUB, the wheels' mounts (each
wheel hangs 1.2 below its mount at rest), SEAT, the engine's bearers (BEARER_Y, SHAFT) and the bottles (BOTTLE).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit  # noqa: E402
import firefly_look as look  # noqa: E402
import formkit as fk  # noqa: E402
from blendkit import B, ICON_DIR, OUT_DIR, PICTURE, bake_vertex_ao, box, hull, icons_due, join, picture, placed, reset, tiled_material, write_tiled_materials  # noqa: E402
from firefly_look import along, girder, hoop, hoop_rivets, panel, rivets, shade  # noqa: E402
from formkit import bolts, pipe, prism, revolve  # noqa: E402

# The Firefly's paint and iron further apart: here the paint is seen in narrow pieces between iron, and the open cage stands in its own blue shade.
TINTS = {"paint": (0.64, 0.575, 0.565), "iron": (0.225, 0.205, 0.185)}

GROUND_Y = -11.2
HUB, BLADES, LONG_BLADES = (0.0, 14.0, 13.0), 45.0, 48.0
CONE = math.radians(2.2)
SEAT = (0.0, -7.5, 21.5)                         # the seat's point: the soles; the cushion's top 4.5 over it
MAIN_MOUNT, NOSE_MOUNT, TAIL_MOUNT = (10.5, -7.6, 12.0), (0.0, -8.1, 34.0), (0.0, -8.1, -23.0)
WHEEL, WHEEL_SMALL = (2.4, 1.45), (1.9, 1.2)     # radius, width
# The engine's place: the top of its two bearers, and the gear case's shaft: its height and the face the engines' front ends come up to.
BEARER_Y, SHAFT_Y, SHAFT_Z = -6.25, -4.0, 10.9
# The curl round the tail rotor: its middle (y, z), its radius at its foot and at its tip, and how far round it goes.
CURL, CURL_R, CURL_END = (4.65, -31.5), (6.2, 5.6), 226
TAIL_HUB, TAIL_RADIUS = (1.5, 4.65, -31.5), 4.5

# The ribs: where each leaves the spine (TOP_Y); the step between them, which the tail boom's hoops keep; how they sweep ahead on their way down
# (z a square unit of height under TOP_Y), as a chest's do.
TOP_Y, STEP, SWEEP = 10.0, 5.5, 0.0165
RIBS = tuple(21.25 - STEP * i for i in range(5))
RIB_W = (5.95, 6.2, 6.15, 5.85, 5.35)            # their greatest half widths
WIDEST_Y = 0.3
RIB, RIB_FOOT = 0.42, 0.22                       # their hoop's scale, and how far it goes in under its way (in the open: thinner than on a plate)
# Along z: the spine (its middle's height, width, height), the rail (half width, height), the boom (its middle's height, radius).
SPINE = ((-2.0, 7.75, 1.5, 1.5), (3.0, 9.0, 1.75, 1.75), (8.0, 9.75, 1.9, 1.9), (13.0, 10.05, 2.1, 2.0), (18.0, 9.95, 1.8, 1.8), (24.0, 9.45, 1.4, 1.45),
         (27.0, 9.0, 1.1, 1.1))
RAIL = ((-11.6, 1.05, 2.15), (-8.0, 2.0, -0.7), (-4.0, 3.2, -3.5), (0.0, 4.05, -5.1), (4.0, 4.42, -5.65), (10.0, 4.5, -5.6), (16.0, 4.5, -5.2), (22.0, 4.5, -4.8), (27.2, 4.5, -4.55))
NOSE = (34.15, -4.0)                             # from its last row the rail goes round the nose; its foremost point (z, y)
# The deck over the feet goes from the rail back to a rolled edge: the edge's highest point (z, y); at its ends it is on the rail's last row.
DECK_TOP, DECK_ON = (29.9, -1.55), 0.42          # and how far over the rail's middle the deck meets it
BOOM = ((-31.5, -1.55, 0.84), (-28.25, -1.5, 0.86), (-22.75, -0.75, 0.97), (-17.25, 0.95, 1.09), (-11.75, 3.3, 1.2), (-6.25, 5.95, 1.29), (-0.75, 8.1, 1.36), (1.0, 8.6, 1.38))
BOOM_HOOPS = tuple(-0.75 - STEP * i for i in range(1, 6))
PAN_Y, PAN_E = -8.4, 0.62                        # the pan's keel, and how square its section is
# The bottles, on either flank from the third rib to the fourth: the middle, a bottle's (radius, length) by type.
BOTTLE = (8.15, 1.4, 8.72)
BOTTLES = {"": (1.35, 8.6), "_enlarged": (1.5, 9.4), "_longrange": (1.55, 10.8)}
# The fin on the boom: its outline (back, up), its bands, and the ochre field between two heights.
FIN_FOOT, FIN_LEAN = (0.0, 2.35, -16.6), 0.42
FIN = ((0.0, -0.5), (4.3, -1.9), (5.0, 0.6), (4.7, 5.2), (3.6, 6.6), (0.0, 6.6))
FIN_BANDS, MARK = (0.9, 3.7), (4.55, 6.0)

V = fk.V
rng = random.Random(7)


# --- ways and shapes ------------------------------------------------------------------------------------------------------------------------

def table(rows, z):
    """The columns of a table [(z, ...)] at z, smoothly between its rows (Catmull-Rom, straight beyond its ends)."""
    rows = sorted(rows)
    i = max(0, min(len(rows) - 2, next((k for k in range(len(rows) - 1) if z <= rows[k + 1][0]), len(rows) - 2)))
    a, b = rows[i], rows[i + 1]
    before, after = rows[max(0, i - 1)], rows[min(len(rows) - 1, i + 2)]
    h = b[0] - a[0]
    t = max(0.0, min(1.0, (z - a[0]) / h))
    out = []
    for k in range(1, len(a)):
        m0 = (b[k] - before[k]) / max(1e-9, b[0] - before[0]) * h
        m1 = (after[k] - a[k]) / max(1e-9, after[0] - a[0]) * h
        out.append((2 * t ** 3 - 3 * t * t + 1) * a[k] + (t ** 3 - 2 * t * t + t) * m0 + (3 * t * t - 2 * t ** 3) * b[k] + (t ** 3 - t * t) * m1)
    return out


def curve(points, steps=6):
    """A smooth way through game points (Catmull-Rom)."""
    pts = [V(p) for p in points]
    pts = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for k in range(steps):
            t = k / steps
            out.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) / 2)
    out.append(pts[-2])
    return out


def resample(path, step):
    """The way in even steps."""
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    n = max(2, round(lengths[-1] / step))
    out, i = [], 0
    for k in range(n + 1):
        s = lengths[-1] * k / n
        while i < len(path) - 2 and lengths[i + 1] < s:
            i += 1
        t = (s - lengths[i]) / max(1e-9, lengths[i + 1] - lengths[i])
        out.append(path[i].lerp(path[i + 1], t))
    return out


def outward(points, axis, centre, closed=False):
    """The normals of a way as one sees it along axis, away from centre."""
    n, s, out = len(points), V(axis).normalized(), []
    for i, p in enumerate(points):
        a = points[(i - 1) % n] if closed or i else p
        b = points[(i + 1) % n] if closed or i < n - 1 else p
        o = (b - a).cross(s).normalized()
        out.append(o if o.dot(p - V(centre)) >= 0 else -o)
    return out


def lying(points, normals, closed=False, scales=None):
    """The way of a strap that turns with its points: at each it faces along the normal, and across is square to its way. scales: its size there."""
    n, way = len(points), []
    for i, p in enumerate(points):
        a = points[(i - 1) % n] if closed or i else p
        b = points[(i + 1) % n] if closed or i < n - 1 else p
        t = (b - a).normalized()
        o = (normals[i] - t * normals[i].dot(t)).normalized()
        way.append(lambda u, v, p=p, s=t.cross(o), o=o, k=scales[i] if scales else 1.0: tuple(p + s * (u * k) + o * (v * k)))
    return way


def block(name, lo, hi, mat, ch=0.15):
    """A box with one flat chamfer round every edge."""
    ob = box(name, lo, hi, mat, 0)
    return fk.bevel(ob, ch, 1, 30) if ch else ob


def slab(name, points, mat, ch=0.15):
    """A convex lump over game points with one flat chamfer."""
    ob = hull(name, points, mat, 0)
    return fk.bevel(ob, ch, 1, 30) if ch else ob


def spar(name, stops, mat, ch=0.3, across=(1, 0, 0)):
    """A box beam along stops [(middle, width along across, height)], square to its way everywhere, its long edges chamfered."""
    s, pts = V(across).normalized(), [V(p) for p, _, _ in stops]
    rows = [[] for _ in range(8)]
    for i, (p, (_, w, h)) in enumerate(zip(pts, stops)):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        t = s.cross(d).normalized()
        w, h = w / 2, h / 2
        for row, (x, y) in zip(rows, ((-w, -h + ch), (-w, h - ch), (-w + ch, h), (w - ch, h), (w, h - ch), (w, -h + ch), (w - ch, -h), (-w + ch, -h))):
            row.append(tuple(p + s * x + t * y))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, False, 0)


def collar(centre, way, radius, steps=22):
    """The way of a hoop round a round bar: centre a point of its middle line, way its direction there."""
    x, d = Vector((1, 0, 0)), V(way).normalized()
    u = x.cross(d).normalized()
    ns = [x * math.cos(a) + u * math.sin(a) for a in (math.tau * k / steps for k in range(steps))]
    return along([V(centre) + n * radius for n in ns], ns, d)


def clip(outline, low, high):
    """The part of an outline [(across, up)] between two heights."""
    for keep, edge in ((lambda h: h >= low, low), (lambda h: h <= high, high)):
        out = []
        for (b0, h0), (b1, h1) in zip(outline, outline[1:] + outline[:1]):
            if keep(h0):
                out.append((b0, h0))
            if keep(h0) != keep(h1):
                out.append((b0 + (b1 - b0) * (edge - h0) / (h1 - h0), edge))
        outline = out
    return outline


# --- the cage -------------------------------------------------------------------------------------------------------------------------------

def rail(z):
    """The rail's half width and height at z."""
    return table(RAIL, z)


def leaning(z, y):
    """The z at height y of the rib that leaves the spine at z."""
    return z + SWEEP * max(0.0, TOP_Y - y) ** 2


def rib_way(i):
    """The points of rib i from its crown over the spine down the left: to the pan's keel (the front three), or to the rail."""
    z, w = RIBS[i], RIB_W[i]
    top = table(SPINE, z)[0] + table(SPINE, z)[2] / 2 if i < 4 else table(BOOM, z)[0] + table(BOOM, z)[1]
    crown = top + RIB_FOOT - 0.05
    rail_y = rail(leaning(z, -5.2))[1]
    foot = rail(leaning(z, rail_y))[0] + 0.36 * 1.3 + RIB_FOOT - 0.05
    half = [(x * w, WIDEST_Y + (crown - WIDEST_Y) * up) for x, up in ((0, 1.0), (0.2, 0.985), (0.45, 0.885), (0.74, 0.64), (0.93, 0.34), (1.0, 0.0))]
    half += [(w * 0.985, -2.2), (foot + (w - foot) * 0.42, rail_y + 1.3), (foot, rail_y)]
    half += [(4.72, -6.7), (3.92, -7.98), (2.2, -8.58), (0.0, -8.66)] if i < 3 else [(foot - 0.1, rail_y - 0.7)]
    return curve([(x, y, leaning(z, y)) for x, y in half], 4)


def mirrored(p):
    return V((-p[0], p[1], p[2]))


def cage(m, add):
    """The spine, a painted box beam in lengths from hoop to hoop; the five ribs over its joints, and the rail."""
    iron = m["iron"]
    joints = (26.9, *RIBS[:4], -2.0)
    for k, (za, zb) in enumerate(zip(joints, joints[1:])):
        n = round((za - zb) / 1.4)
        zs = [za + (zb - za) * i / n for i in range(n + 1)]
        ob = spar(f"spine{k}", [((0, table(SPINE, z)[0], z), *table(SPINE, z)[1:]) for z in zs], m["paint"], 0.3)
        add(shade(look.gate(ob, rng), rng.uniform(0.97, 1.05)))
    add(spar("spine_end", [((0, table(SPINE, z)[0], z), table(SPINE, z)[1] + 0.24, table(SPINE, z)[2] + 0.24) for z in (27.1, 26.5)], iron, 0.3))
    section = [(u, -RIB_FOOT if v < 0 else v) for u, v in look.HOOP]
    for i in range(5):
        left = resample(rib_way(i), 1.15)
        whole = i < 3
        path = left + [mirrored(p) for p in (left[-2:0:-1] if whole else [])] if whole else [mirrored(p) for p in left[:0:-1]] + left
        way = lying(path, outward(path, (0, 0, 1), (0, 1, 0), whole), whole)
        add(shade(hoop(f"rib{i}", way, iron, closed=whole, scale=RIB, section=section, under=True), rng.uniform(0.95, 1.05)))
        add(rivets(f"rib_rivets{i}", hoop_rivets(way, closed=whole, scale=RIB, pitch=2.5, keep=lambda p: p.y > -7.6), iron, 0.18, 0.16))
    half = [V((table(RAIL, z)[0], table(RAIL, z)[1], z)) for z in [RAIL[0][0] + (RAIL[-1][0] - RAIL[0][0]) * k / 30 for k in range(31)]]
    half += [V(nose_rail(90 * k / 12)) for k in range(1, 13)]
    path = resample(half + [mirrored(p) for p in half[-2::-1]], 1.2)
    ns = []
    for i, p in enumerate(path):
        d = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        n = Vector((d.z, 0, -d.x)).normalized()
        ns.append(n if n.dot(p - Vector((0, p.y, min(p.z, 26.0)))) >= 0 else -n)
    way = along(path, ns, (0, 1, 0))
    add(hoop("rail", way, iron, closed=False, scale=0.36, section=section, under=True))
    add(rivets("rail_rivets", hoop_rivets(way, closed=False, scale=0.36, pitch=2.75), iron, 0.16, 0.14))


def nose_rail(a):
    """The rail round the nose: a from its left side (0) over the foremost point (90) to its right side (180)."""
    z0, w, y0 = RAIL[-1]
    c, s = math.cos(math.radians(a)), max(0.0, math.sin(math.radians(a)))
    return w * math.copysign(abs(c) ** 1.35, c), y0 + (NOSE[1] - y0) * s * s, z0 + (NOSE[0] - z0) * s ** 0.92


def pan(m, add):
    """The pan the pilot sits in, a painted bowl on the front three hoops: a plate a side from hoop to hoop, one round the nose and one
    across its end; a timber floor."""
    down = (0, 0.1, 0.22, 0.36, 0.5, 0.64, 0.8, 1.0)

    def section(v, w, y, e=PAN_E):
        a = math.radians(90 * v)
        return w * max(0.0, math.cos(a)) ** e, y - (y - PAN_Y) * math.sin(a) ** e

    def flank(z, v, side):
        """The pan's skin on a side, where the rib that leaves the spine at z crosses it."""
        zz = leaning(z, PAN_Y / 2 - 2.5)
        for _ in range(3):
            x, y = section(v, *rail(min(zz, RAIL[-1][0])))
            zz = leaning(z, y)
        return side * x, y, zz

    edges = [RIBS[2] - 0.2, RIBS[1], RIBS[0]]
    for k in range(2):
        for side in (-1, 1):
            add(panel(f"pan{k}{side}", lambda u, v, k=k, side=side: flank(edges[k] + (edges[k + 1] - edges[k]) * u, v, side), 3, down, m["paint"], rng, 0.45, (0, -5, 24), tone=(0.96, 1.04)))
    n = 18

    def bowl(u, v):
        k = round(u * (n + 2)) - 1
        if k in (-1, n + 1):
            return flank(edges[2], v, 1 if k < 0 else -1)
        x, y, z = nose_rail(180 * k / n)
        ahead = math.sin(math.pi * k / n) ** 2
        c, yy = section(v, 1.0, y, PAN_E + 0.22 * ahead)
        return x * c, yy, RAIL[-1][0] + (z - RAIL[-1][0]) * c
    ends = [section(v, *rail(leaning(edges[0], -5))) for v in down[:-1]]
    ends.append((ends[-1][0], PAN_Y))
    end = fk.grid("pan_end", [[(x * u, y, leaning(edges[0], y) + 0.1) for u in (-1, -0.5, 0, 0.5, 1)] for x, y in ends], m["paint"], 0.35, outward=(0, -6, 30))
    add(shade(look.gate(end, random.Random(3)), 0.95))
    add(panel("pan_nose", bowl, n + 2, down, m["paint"], rng, 0.45, (0, -5, 28), tone=(1.0, 1.02)))
    for k in range(4):
        x = -3.24 + 1.64 * k
        end = 30.1 if k in (1, 2) else 28.9
        add(shade(block(f"plank{k}", (x, -7.85, 16.4), (x + 1.58, -7.5, end), m["timber"], 0.08), rng.uniform(0.9, 1.05)))
    add(pipe("foot_rail", [(-3.5, -6.5, 30.1), (3.5, -6.5, 30.1)], 0.2, m["steel"], sides=6))


def deck_edge(s):
    """The deck's rolled edge: s from the right rail (-1) over its middle (0) to the left one (1)."""
    z0, w, y0 = RAIL[-1]
    y0 += DECK_ON
    return V((s * (w - 0.1), y0 + (DECK_TOP[1] - y0) * (1 - abs(s) ** 1.7), z0 + (DECK_TOP[0] - z0) * max(0.0, 1 - s * s) ** 0.75))


def deck_at(s, v):
    """A point of the deck: s as deck_edge has it, v from the edge (0) down to the rail (1)."""
    x, y, z = nose_rail(math.degrees(math.acos(s)))
    p = deck_edge(s).lerp(V((x * 0.97, y + DECK_ON, z - 0.12)), v)
    return p + V((0, 1.1 * v * (1 - v) * (1 - s * s), 0))


def bow(m, add):
    """The deck that closes the pan's bow over the feet: a painted plate on either side of the cutwater, an iron strap down the middle; the pilot
    looks over its rolled edge. Below the rail the strap goes on from the nose wheel's shoe along the keel to the first rib."""
    iron = m["iron"]
    for side in (-1, 1):
        add(panel(f"deck{side}", lambda u, v, side=side: tuple(deck_at(side * u, v)), (0, 0.12, 0.25, 0.4, 0.55, 0.7, 0.84, 0.94, 1), 4, m["paint"], rng, 0.35, (0, -8, 29),
                  tone=(1.0, 1.04)))
    add(pipe("deck_edge", [tuple(deck_edge(-1 + k / 8)) for k in range(17)], 0.27, m["steel"], bend=0.3, sides=7, steps=1))
    top = [deck_at(0, v) for v in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
    y0, stem = NOSE[1], []
    for k in range(9):
        a = math.radians(28 + 62 * k / 8)
        stem.append(V((0, y0 - (y0 - PAN_Y) * math.sin(a) ** (PAN_E + 0.22), RAIL[-1][0] + (NOSE[0] - RAIL[-1][0]) * math.cos(a) ** (PAN_E + 0.22))))
    for name, points in (("cutwater", top), ("stem", stem)):
        way = along(points, outward(points, (1, 0, 0), (0, -5, 27)), (1, 0, 0))
        add(hoop(name, way, iron, closed=False, scale=0.34))
        add(rivets(name + "_rivets", hoop_rivets(way, closed=False, scale=0.34, pitch=1.6), iron, 0.15, 0.13))


def brow(m, add):
    """A small roof over the pilot's head: a painted plate on either side of the spine, from the first rib to a light hoop across its end."""
    z0, z1, w = RIBS[0] - 0.2, 25.6, 2.4

    def on(x, z, lift=0.0):
        return table(SPINE, z)[0] + 0.3 - 0.13 * x * x + lift

    for side in (-1, 1):
        def at(u, v, side=side):
            z, x = z0 + (z1 - z0) * u, 0.45 + (w - 0.45) * v
            return (side * x, on(x, z), z)
        add(panel(f"brow{side}", at, 3, 4, m["paint"], rng, 0.35, (0, 0, 22), m["steel"], tone=(1.02, 1.05)))
    y, _, h = table(SPINE, 25.3)
    half = curve([(0, y + h / 2 + 0.17, 25.3), (0.6, y + h / 2 + 0.14, 25.3)] + [(x, on(x, 25.3, lift), 25.3) for x, lift in ((1.15, 0.3), (1.7, 0.19), (2.2, 0.19), (2.6, 0.17))], 3)
    path = [mirrored(p) for p in half[:0:-1]] + half
    add(hoop("brow_hoop", lying(path, outward(path, (0, 0, 1), (0, 0, 0))), m["iron"], closed=False, scale=0.32, section=[(u, -RIB_FOOT if v < 0 else v) for u, v in look.HOOP], under=True))


# --- the tail -------------------------------------------------------------------------------------------------------------------------------

def boom_at(z):
    """The boom at z: its middle, its direction (back), its radius."""
    y, r = table(BOOM, z)
    slope = (table(BOOM, z + 0.3)[0] - table(BOOM, z - 0.3)[0]) / 0.6
    return V((0, y, z)), Vector((0, -slope, -1)).normalized(), r


def boom(m, add):
    """The painted boom, which takes the spine's line over at the last rib: two plates to a bay between its hoops. Out of its last hoop comes the curl
    round the tail rotor, a hoop's band drawn out to a point; the tail rotor's post and box in it."""
    iron, steel = m["iron"], m["steel"]
    x = Vector((1, 0, 0))
    stops = (0.35, *BOOM_HOOPS)
    for k, (za, zb) in enumerate(zip(stops, stops[1:])):
        for side in (-1, 1):
            def at(u, v, za=za, zb=zb, side=side):
                c, d, r = boom_at(za + (zb - za) * u)
                a = math.radians(90 - 180 * v)
                return tuple(c + (x * side * math.cos(a) + x.cross(d) * -math.sin(a)) * r)
            add(panel(f"boom{k}{side}", at, 3, 8, m["paint"], rng, 0, (0, boom_at((za + zb) / 2)[0].y, (za + zb) / 2)))
    c, d, r = boom_at(stops[0])
    add(revolve("boom_mouth", tuple(c), tuple(-d), [(-0.7, r - 0.02), (-0.7, r + 0.14), (0.0, r + 0.14), (0.12, r), (0.12, 0.0)], iron, 18))
    for z, s in zip(BOOM_HOOPS, (0.36, 0.34, 0.32, 0.30, 0.30)):
        c, d, r = boom_at(z)
        way = collar(c, d, r)
        add(hoop(f"boom_hoop{z}", way, iron, scale=s))
        add(rivets(f"boom_rivets{z}", hoop_rivets(way, scale=s, pitch=1.9), iron, 0.15, 0.13))
    c, d, r = boom_at(BOOM_HOOPS[-1])
    add(revolve("boom_end", tuple(c), tuple(d), [(-0.2, r - 0.02), (0.5, r - 0.02), (0.75, r * 0.7), (0.75, 0.0)], iron, 18))

    def curl(a):
        r = CURL_R[0] + (CURL_R[1] - CURL_R[0]) * (a / CURL_END) ** 2
        return V((0, CURL[0] - r * math.cos(math.radians(a)), CURL[1] - r * math.sin(math.radians(a))))
    n = 34
    path = [V((0, table(BOOM, zz)[0], zz)) for zz in (-28.0, -29.4)] + [curl(-6 + (CURL_END + 6) * k / n) for k in range(n + 1)]
    scales = [0.70, 0.70] + [0.70 - 0.46 * (k / n) ** 0.9 - (0.12 if k == n else 0) for k in range(n + 1)]
    way = lying(path, outward(path, (1, 0, 0), (0, *CURL)), scales=scales)
    add(hoop("curl", way, iron, closed=False, section=[(u, -0.75 if v < 0 else v) for u, v in look.HOOP], under=True))
    add(rivets("curl_rivets", hoop_rivets(way, closed=False, pitch=2.2), iron, 0.15, 0.13))
    y, z = CURL
    add(spar("tail_post", [((0, y - 5.9, z), 0.7, 1.5), ((0, y - 3.0, z), 0.55, 0.9), ((0, y - 0.4, z), 0.55, 0.9)], steel, 0.15))
    add(revolve("tail_box", (0, y, z), (1, 0, 0), [(-0.95, 0), (-0.95, 0.65), (-0.6, 0.95), (0.55, 0.95), (0.85, 0.6), (0.95, 0.32), (1.5, 0.28), (1.5, 0)], iron, 14))


def fin(m, add):
    """The fin on the boom: whole plates on a strong post, two bands across, the ochre field near its top."""
    fx, fy, fz = FIN_FOOT
    lean = [(b + FIN_LEAN * h, h) for b, h in FIN]
    for k, (low, high, mat) in enumerate(((-9, MARK[0], "paint"), (MARK[0], MARK[1], "ochre"), (MARK[1], 30, "paint"))):
        ob = prism(f"fin{k}", FIN_FOOT, (1, 0, 0), clip(lean, low, high), 0.28, m[mat])
        add(shade(look.gate(ob, rng) if mat == "paint" else ob, 1.0))

    def spot(b, h, o=0.0):
        return (fx + o, fy + h, fz - b - FIN_LEAN * h)
    add(spar("fin_post", [(spot(0.0, -1.7), 1.0, 1.35), (spot(0.0, 1.5), 1.0, 1.2), (spot(0.0, 7.0), 0.8, 0.9)], m["iron"], 0.2))
    up = Vector((0, 1, -FIN_LEAN)).normalized()
    for k, (h, b) in enumerate(zip(FIN_BANDS, (4.95, 4.75))):
        for o in (-1, 1):
            way = along([spot(0.3, h, o * 0.28), spot(b, h, o * 0.28)], [(o, 0, 0)] * 2, tuple(up))
            add(hoop(f"fin_band{k}{o}", way, m["iron"], closed=False, scale=0.34, section=[(u, -0.2 if v < 0 else v) for u, v in look.HOOP]))
            add(rivets(f"fin_rivets{k}{o}", hoop_rivets(way, closed=False, scale=0.34, pitch=1.6), m["iron"], 0.14, 0.13))


# --- the machine and the pilot's place ------------------------------------------------------------------------------------------------------

def machine(m, add):
    """Between the pilot and the engine: the gear case on the axle, the mast up through the spine; behind it the two bearers the engine lies on."""
    iron, steel = m["iron"], m["steel"]
    z = HUB[2]
    back = SHAFT_Z + 0.1 - z
    add(revolve("gear_case", (0, SHAFT_Y, z), (0, 0, 1), [(back, 0), (back, 1.75), (back + 0.45, 1.75), (back + 0.5, 1.45), (-0.9, 1.95), (0.9, 1.95), (1.5, 1.4), (1.7, 0.6), (1.7, 0)], iron, 18))
    ring = [((1.5 * math.cos(a), SHAFT_Y + 1.5 * math.sin(a), z + back + 0.45), (0, 0, 1)) for a in (math.tau * (k + 0.5) / 8 for k in range(8))]
    add(bolts("case_bolts", ring, steel, 0.2, 0.22))
    add(revolve("case_neck", (0, SHAFT_Y + 1.5, z), (0, 1, 0), [(0, 1.5), (0.7, 1.35), (0.9, 1.6), (1.25, 1.6), (1.35, 1.0), (1.35, 0)], iron, 16))
    add(slab("case_foot", [(x, yy, z + zz) for x, yy in ((-1.7, -6.2), (1.7, -6.2), (-1.3, -4.8), (1.3, -4.8)) for zz in (-0.9, 0.9)], iron, 0.15))
    y, _, h = table(SPINE, z)
    top = y + h / 2
    add(revolve("mast", (0, SHAFT_Y + 2.6, z), (0, 1, 0), [(0, 0.6), (HUB[1] - 1.4 - SHAFT_Y - 2.6, 0.6)], steel, 12))
    add(revolve("mast_bearing", (0, top, z), (0, 1, 0), [(-0.5, 1.75), (0.35, 1.75), (0.45, 1.55), (0.5, 1.15), (1.2, 0.95), (1.3, 0.6)], iron, 18))
    add(bolts("bearing_bolts", [((1.42 * math.cos(a), top + 0.35, z + 1.42 * math.sin(a)), (0, 1, 0)) for a in (math.tau * (k + 0.5) / 6 for k in range(6))], steel, 0.2, 0.22))
    # The bearers, from the axle back to a tie between the rails.
    for side in (-1, 1):
        add(girder(f"bearer{side}", [((side * 0.98, BEARER_Y - 0.42, 13.0), 0.66, 0.84), ((side * 0.98, BEARER_Y - 0.42, -0.9), 0.66, 0.84)], (1, 0, 0), (0, 1, 0), iron, 0.12))
        add(bolts(f"bearer_bolts{side}", [((side * 0.98, BEARER_Y, zz), (0, 1, 0)) for zz in (-0.3, 11.7)], steel, 0.2, 0.2))
    w, yr = rail(-0.3)
    add(spar("tie", [((side * x, yy, -0.3), 1.0, 0.75) for side, x, yy in ((-1, w, yr - 0.35), (-1, 2.4, BEARER_Y - 0.85), (1, 2.4, BEARER_Y - 0.85), (1, w, yr - 0.35))], iron, 0.16, (0, 0, 1)))


def cockpit(m, add):
    """The pilot's place: a hide seat on one post, a hide back on a bent bar, one stalk with two grips where the driving pose holds a wheel."""
    iron, steel, hide = m["iron"], m["steel"], m["hide"]
    x, y, z = SEAT
    top = y + 4.5
    add(revolve("seat_post", (0, y - 0.05, z + 1.4), (0, 1, 0), [(0, 1.5), (0.3, 1.4), (0.45, 0.6), (3.2, 0.6), (3.5, 1.5), (3.5, 0)], iron, 12))
    add(block("seat_board", (-2.35, top - 1.05, z - 0.75), (2.35, top - 0.7, z + 3.8), m["timber"], 0.08))
    add(block("seat_pad", (-2.5, top - 0.75, z - 0.6), (2.5, top, z + 3.9), hide, 0.25))
    add(slab("seat_back", [(e * w, top + yy, z + zz) for e in (-1, 1) for yy, zz, w in ((0.7, -0.38, 1.95), (5.0, -0.76, 2.05), (0.7, -0.8, 1.95), (5.0, -1.18, 2.05))], hide, 0.18))
    bar = [(2.35, top - 0.9, z + 1.6), (2.35, top - 0.8, z - 0.75), (2.35, top + 5.6, z - 1.35), (-2.35, top + 5.6, z - 1.35), (-2.35, top - 0.8, z - 0.75), (-2.35, top - 0.9, z + 1.6)]
    add(pipe("seat_bar", bar, 0.24, steel, bend=1.3, sides=7, steps=3))
    # A blanket rolled behind the seat, in two straps.
    ry, rz = y + 0.95, z - 3.6
    add(revolve("roll", (-2.9, ry, rz), (1, 0, 0), [(0, 0), (0.05, 0.55), (0.25, 0.9), (1.0, 0.97), (4.8, 0.97), (5.55, 0.9), (5.75, 0.55), (5.8, 0)], m["canvas"], 12))
    for e in (-1.7, 1.6):
        add(revolve(f"roll_strap{e}", (e, ry, rz), (1, 0, 0), [(-0.24, 0.9), (-0.24, 1.07), (0.24, 1.07), (0.24, 0.9)], hide, 12))
    # The grips: where a hand is on a wheel at ten and two o'clock (build_poses.WHEEL), along its rim there.
    from build_poses import WHEEL_RADIUS, wheel
    hub, _, up = wheel(SEAT, WHEEL_RADIUS)
    h, u = V(hub), V(up)
    for side in (-1, 1):
        rim = h + Vector((side * WHEEL_RADIUS * math.cos(math.radians(30)), 0, 0)) + u * WHEEL_RADIUS * 0.5
        tangent = (Vector((-side * 0.5, 0, 0)) + u * math.cos(math.radians(30))).normalized()
        foot = h - u * 1.6 + Vector((0, 0, 0.55))
        add(pipe(f"yoke{side}", [tuple(foot - u * 0.4), tuple(foot + Vector((side * 1.5, 0.15, 0.1))), tuple(rim - tangent * 0.75), tuple(rim + tangent * 0.4)], 0.2, steel, bend=0.9, sides=6, steps=3))
        add(pipe(f"grip{side}", [tuple(rim - tangent * 0.75), tuple(rim + tangent * 0.95)], 0.32, hide, sides=7))
    add(pipe("stalk", [tuple(h - u * 1.7 + Vector((0, 0, 0.55))), (0, y + 3.4, z + 7.2), (0, y, z + 6.6)], 0.27, steel, bend=2.0, sides=7))
    add(revolve("stalk_foot", (0, y - 0.05, z + 6.6), (0, 1, 0), [(0, 0.75), (0.3, 0.7), (0.6, 0.4)], iron, 10))


def gear(m, add):
    """What it stands on: one sprung axle under the gear case from wheel to wheel, each wheel's stub in an upright guide; a fork under the
    pan's nose and one on a post under the boom."""
    iron, steel = m["iron"], m["steel"]
    x, y, z = MAIN_MOUNT
    inner = x - WHEEL[1] / 2 - 0.35
    half = curve([(0, -6.72, 12.9), (3.0, -6.7, 12.85), (6.2, -6.95, 12.5), (inner - 0.25, y - 0.1, z)], 4)
    path = [mirrored(p) for p in half[:0:-1]] + half
    n = len(path) - 1
    stops = [(tuple(p), 1.9 - 0.8 * abs(2 * i / n - 1) ** 1.2, 0.95 - 0.25 * abs(2 * i / n - 1)) for i, p in enumerate(path)]
    add(spar("axle", stops, iron, 0.2, (0, 0, 1)))
    for side in (-1, 1):
        for e in (-1, 1):
            add(block(f"guide{side}{e}", (side * inner - 0.28, y - 2.7, z + e * 0.72 - 0.28), (side * inner + 0.28, y + 0.55, z + e * 0.72 + 0.28), iron, 0.08))
        for yy in (y + 0.3, y - 2.75):
            add(block(f"guide_end{side}{yy}", (side * inner - 0.34, yy, z - 1.1), (side * inner + 0.34, yy + 0.5, z + 1.1), iron, 0.08))
        w, yr = rail(12.7)
        add(block(f"axle_clip{side}", (side * (w + 0.1) - 0.45, yr - 1.35, 11.9), (side * (w + 0.1) + 0.45, yr - 0.35, 13.7), iron, 0.12))
        add(bolts(f"axle_bolts{side}", [((side * (w + 0.55), yr - 0.85, zz), (side, 0, 0)) for zz in (12.3, 13.3)], steel, 0.2, 0.2))
    for name, (cx, cy, cz) in (("nose", NOSE_MOUNT), ("tail", TAIL_MOUNT)):
        crown = cy + WHEEL_SMALL[0] - 0.55
        off = WHEEL_SMALL[1] / 2 + 0.42
        for side in (-1, 1):
            add(block(f"{name}_fork{side}", (side * off - 0.2, cy - 2.3, cz - 0.42), (side * off + 0.2, crown + 0.3, cz + 0.42), iron, 0.07))
        add(block(f"{name}_crown", (-off - 0.3, crown, cz - 0.6), (off + 0.3, crown + 0.6, cz + 0.6), iron, 0.12))
        if name == "nose":
            add(slab("nose_shoe", [(a * w, yy, zz) for a in (-1, 1) for w, yy, zz in ((0.6, crown + 0.4, 33.4), (0.6, crown + 0.4, 34.5), (0.45, -4.7, 33.6), (0.45, -4.5, 34.2))], iron, 0.1))
        else:
            c, _, r = boom_at(-22.75)
            add(spar("tail_leg", [((0, c.y - r + 0.3, -22.6), 0.85, 1.3), ((0, -4.2, -22.75), 0.66, 0.85), ((0, crown + 0.3, cz), 0.66, 0.8)], iron, 0.14))


def build_body(m):
    parts = []
    for build in (cage, pan, bow, brow, boom, fin, machine, cockpit, gear):
        build(m, parts.append)
    return parts


def standing(p):
    """Where water stands on the paint (0 to 1): at the hoops across the spine and the boom, under the rail along the pan, at
    the deck's foot."""
    x, y, z = abs(p[0]), p[1], p[2]
    if z < 1:
        middle, radius = table(BOOM, z)
        near = min(abs(z - h) for h in BOOM_HOOPS)
        return 0.0 if y > middle + radius + 0.3 else max(0.0, 1 - near / 1.5) * (1.0 if y > middle - 0.4 else 0.4)
    if y < 0:
        under = table(RAIL, min(z, RAIL[-1][0]))[1] + 0.1 * max(0.0, z - RAIL[-1][0]) - y
        return max(0.0, 1 - (under - 0.45) / 1.1) * 0.7 if under > -0.3 else max(0.0, 1 + (under + 0.4) / 0.9) * 0.2
    return max(0.0, 1 - min(abs(z - h) for h in (25.3, *RIBS)) / 1.4) * 0.7


def worn(p, n, name, outside=look.weather(GROUND_Y - 4, standing), inside=look.weather(GROUND_Y - 4)):
    """The weather on the body: in the pan it is sand that blew in, thicker towards its bottom, instead of rust."""
    x, y, z = p
    if name != "Paint" or y > -4 or z < 5 or n[0] * x + n[1] * (y + 4) + n[2] * max(0.0, z - 28) > 0:
        return outside(p, n, name)
    much = 0.5 + 0.5 * min(1.0, (-4 - y) / 3)
    return [c * (1 + (f - 1) * much) for c, f in zip(inside(p, n, name), (1.06, 0.97, 0.88))]


# --- the loose parts ------------------------------------------------------------------------------------------------------------------------

def build_tank(m, radius, length):
    """A bottle of fuel about its middle, lying along z, held to the two ribs beside it (towards -x) by a strap each; alike to both ends, so that it
    serves both flanks."""
    iron, steel = m["iron"], m["steel"]
    k, r = length / 2, radius
    parts = [revolve("bottle", (0, 0, 0), (0, 0, 1), [(-k, 0.0), (-k, r * 0.45), (-k + 0.18, r * 0.72), (-k + 0.65, r * 0.95), (-k + 1.1, r), (0, r), (k - 1.1, r), (k - 0.65, r * 0.95), (k - 0.18, r * 0.72),
                                                                  (k, r * 0.45), (k, 0.0)], m["paint"], 18)]
    shade(look.gate(parts[0], rng), 1.03)
    for e in (-1, 1):
        parts.append(revolve(f"neck{e}", (0, 0, e * (k - 0.05)), (0, 0, e), [(0, r * 0.42), (0.35, r * 0.4), (0.4, r * 0.55), (0.75, r * 0.55), (0.8, 0)], steel, 12))
        z = e * STEP * math.cos(math.atan(2 * SWEEP * (TOP_Y - BOTTLE[1]))) / 2
        way = collar((0, 0, z), (0, 0, 1), r, 20)
        parts.append(hoop(f"strap{e}", way, iron, scale=0.4))
        # The clasp: from the strap in to the rib.
        reach = BOTTLE[0] - 6.0
        parts.append(slab(f"clasp{e}", [(xx, yy, z + zz) for xx, h, w in ((-r * 0.8, 0.95, 0.55), (-reach, 0.6, 0.62)) for yy in (-h, h) for zz in (-w, w)], iron, 0.1))
    parts.append(revolve("filler", (0.35, r - 0.12, 0), (0.25, 1, 0), [(0, 0.42), (0.4, 0.42), (0.42, 0.58), (0.72, 0.58), (0.8, 0.4), (0.8, 0)], steel, 10))
    return parts


def rib_x(i, y):
    """The half width of rib i's outer face at height y, on its way down."""
    way = [p for p in rib_way(i) if p.y > -5.8]
    a, b = next(((a, b) for a, b in zip(way, way[1:]) if a.y >= y >= b.y), way[-2:])
    return a.x + (b.x - a.x) * (a.y - y) / max(1e-6, a.y - b.y) + 1.3 * RIB


def build_scrap(m):
    """The scrap plates, in the body's space: two sheets lapped on the deck's edge as a shield the pilot looks over, under one strap that two props hold up;
    and beside the engine, on either flank, a sheet strapped on the last three ribs under the bottle."""
    parts, iron = [], m["iron"]
    add = parts.append

    def shield(x, y, off=0.0):
        """The shield's face: it leans back from the deck's edge and bends round the pilot as that does."""
        e = deck_edge(x / RAIL[-1][1])
        return V((x, y, e.z + 0.1 - 0.2 * (y - e.y) + off))

    lap = 0.3
    for k, (x0, x1) in enumerate(((-3.45, 0.3), (-0.3, 3.45))):
        def at(u, v, x0=x0, x1=x1, off=lap * k):
            x = x0 + (x1 - x0) * u
            high = 4.55 - 1.15 * max(0.0, abs(x) - 2.2) / 1.25      # the outer top corner is cut off
            return tuple(shield(x, high + (deck_edge(x / RAIL[-1][1]).y + 0.2 - high) * v, off))
        add(panel(f"shield{k}", at, 6, 5, m["paint"], rng, lap - 0.02, (0, 0, 20), m["steel"], m["paint"], tone=(0.80, 0.88)))
    n = 14
    points = [shield(-3.3 + 6.6 * k / n, 1.6, 0.05 + lap * min(1.0, max(0.0, (k - n / 2 + 1.5) / 1.5))) for k in range(n + 1)]
    way = along(points, outward(points, (0, 1, 0), (0, 0, 20)), (0, 1, 0.2))
    add(hoop("shield_strap", way, iron, closed=False, scale=0.4))
    add(rivets("shield_rivets", hoop_rivets(way, closed=False, scale=0.4, pitch=1.65), iron, 0.17, 0.15))
    for side in (-1, 1):
        # The prop: from the strap ahead and down to a foot on the deck.
        s, v = side * 0.36, 0.72
        foot = deck_at(s, v)
        head = shield(side * 2.1, 1.6, 0.5 if side < 0 else 0.5 + lap)
        add(pipe(f"prop{side}", [tuple(head), tuple(foot + V((0, 0.25, 0)))], 0.2, m["steel"], sides=7))
        add(block(f"prop_foot{side}", tuple(foot + V((-0.5, -0.25, -0.5))), tuple(foot + V((0.5, 0.35, 0.5))), iron, 0.12))
        add(block(f"prop_head{side}", tuple(head + V((-0.4, -0.4, -0.5))), tuple(head + V((0.4, 0.4, 0.25))), iron, 0.1))

        # The sheet by the engine: over ribs 5 to 3, a little past them at both ends.
        def flank(u, y, off):
            ends = [leaning(RIBS[i], y) for i in (4, 3, 2)]
            z = ends[0] - 0.75 + (ends[2] - ends[0] + 1.5) * u
            k = 0 if z < ends[1] else 1
            t = (z - ends[k]) / (ends[k + 1] - ends[k])
            return side * (rib_x(4 - k, y) + (rib_x(3 - k, y) - rib_x(4 - k, y)) * t + off), y, z
        low, high = -5.0, -1.15
        add(panel(f"flank{side}", lambda u, v: flank(u, high + (low - high) * v, 0.4), 6, 3, m["paint"], rng, 0.34, (0, -3, 7), m["steel"], m["paint"], tone=(0.80, 0.88)))
        for i in (4, 2):
            ys = [high + 0.55 - (high - low + 1.1) * k / 5 for k in range(6)]
            points = [V((side * (rib_x(i, y) + (0.4 if low <= y <= high else 0.2)), y, leaning(RIBS[i], y))) for y in ys]
            way = lying(points, outward(points, (0, 0, 1), (0, -2, 0)))
            add(hoop(f"flank_strap{side}{i}", way, iron, closed=False, scale=0.4))
            add(rivets(f"flank_rivets{side}{i}", hoop_rivets(way, closed=False, scale=0.4, pitch=1.6), iron, 0.17, 0.15))
        add(bolts(f"flank_bolts{side}", [(flank((leaning(RIBS[3], y) - leaning(RIBS[4], y) + 0.75) / (2 * STEP + 1.5), y, 0.4), (side, 0, 0)) for y in (-1.9, -4.1)], m["steel"], 0.26, 0.24))
    return parts


def build_blade(m, reach, i, a):
    """Blade i with its grip, going out from the hub at the angle a (from ahead, +z, towards the left, +x). Its thick rounded edge goes ahead as the
    rotor turns that way, the thin one trails; a long one has a pale end."""
    iron, steel = m["iron"], m["steel"]
    section = ((0.40, -0.30), (0.46, 0.02), (0.38, 0.34), (0.08, 0.40), (-0.54, 0.08), (-0.54, -0.06), (0.10, -0.26))
    out, ahead = Vector((math.sin(a), math.tan(CONE), math.cos(a))).normalized(), Vector((math.cos(a), 0, -math.sin(a)))
    up = out.cross(ahead) if out.cross(ahead).y > 0 else ahead.cross(out)
    parts = [spar(f"grip{i}", [(tuple(out * r), w, h) for r, w, h in ((1.0, 1.5, 0.95), (4.0, 1.35, 0.85), (7.4, 1.7, 0.85), (8.2, 1.5, 0.7))], iron, 0.2, tuple(ahead)),
             bolts(f"grip_bolts{i}", [(tuple(out * r + up * 0.42 + ahead * 0.1), tuple(up)) for r in (6.1, 7.5)], steel, 0.26, 0.25)]
    tip = ((reach - 0.8, 2.8, 5, 0.65), (reach, 2.2, 5, 0.4))
    lengths = [(((5.2, 1.5, 12, 1.0), (7.0, 2.7, 12, 1.0), (10.5, 3.2, 10, 0.95), (reach * 0.62, 3.1, 7, 0.8)), "steel")]
    if reach > BLADES:
        seam = (reach - 7.5, 2.95, 5.8, 0.72)
        lengths = [((*lengths[0][0], seam), "steel"), ((seam, *tip), "tip")]
    else:
        lengths = [((*lengths[0][0], *tip), "steel")]
    for stops, mat in lengths:
        rows = [[] for _ in section]
        for r, chord, pitch, thick in stops:
            p = math.radians(pitch)
            for row, (c, t) in zip(rows, section):
                c, t = c * chord, t * thick
                row.append(tuple(out * r + ahead * (c * math.cos(p) - t * math.sin(p)) + up * (c * math.sin(p) + t * math.cos(p))))
        rows.append(rows[0])
        parts.append(shade(fk._ring_solid(f"blade_{mat}{i}", rows, m[mat], False, 0), rng.uniform(0.94, 1.05)))
    return parts


def build_rotor(m, reach):
    """The rotor about its hub, turning about +y: a boss with a bolted cap and three slender blades."""
    parts = [revolve("boss", (0, 0, 0), (0, 1, 0), [(-1.7, 0.0), (-1.7, 0.85), (-0.9, 1.0), (-0.7, 1.75), (0.45, 1.75), (0.55, 1.95), (0.85, 1.95), (0.95, 1.5), (1.35, 1.2), (1.6, 0.7), (1.68, 0.0)], m["iron"], 18),
             bolts("cap_bolts", [((1.68 * math.cos(a), 0.85, 1.68 * math.sin(a)), (0, 1, 0)) for a in (math.tau * k / 6 for k in range(6))], m["steel"], 0.2, 0.22)]
    for i in range(3):
        parts += build_blade(m, reach, i, math.tau * i / 3)
    return parts


def lay_blades(m, reach):
    """The three blades side by side in a slight fan, as one carries them: for the icon, whose picture is so flat that a whole rotor would be three hairs."""
    parts = []
    for i, along_by in enumerate((0.7, -0.5, 0.2)):
        blade = build_blade(m, reach, i, (i - 1) * 0.026)
        for ob in blade:
            ob.location += B(((i - 1) * 3.1, 0, along_by))
        parts += blade
    return parts


def build_tail_rotor(m):
    """The tail rotor about its hub, turning about +x (from above towards ahead): four broad blades, the thick edge ahead."""
    parts = [revolve("hub", (0, 0, 0), (1, 0, 0), [(-0.4, 0), (-0.4, 0.65), (0.3, 0.65), (0.55, 0.4), (0.6, 0)], m["iron"], 12)]
    section = ((0.42, -0.10), (0.47, 0.0), (0.42, 0.10), (0.1, 0.13), (-0.53, 0.03), (-0.53, -0.03), (0.1, -0.12))
    for i in range(4):
        a = math.tau * i / 4 + 0.35
        out, ahead, up = Vector((0, math.cos(a), math.sin(a))), Vector((0, -math.sin(a), math.cos(a))), Vector((1, 0, 0))
        rows = [[] for _ in section]
        for r, chord, pitch in ((0.4, 0.7, 28), (1.5, 1.15, 26), (3.4, 1.6, 18), (TAIL_RADIUS, 1.4, 14)):
            p = math.radians(pitch)
            for row, (c, t) in zip(rows, section):
                c *= chord
                row.append(tuple(out * r + ahead * (c * math.cos(p) - t * math.sin(p)) + up * (c * math.sin(p) + t * math.cos(p))))
        rows.append(rows[0])
        parts.append(shade(fk._ring_solid(f"blade{i}", rows, m["steel"], False, 0), rng.uniform(0.94, 1.05)))
    return parts


def build_wheel(m, wheel):
    """An iron wheel centred on the origin, its axle along x: a broad tyre, five spokes, a hub that sticks out to both sides."""
    radius, width = wheel
    w, k = width / 2, radius / 2.4
    s = w / 1.6
    ns = [Vector((0, math.cos(a), math.sin(a))) for a in (math.tau * i / 24 for i in range(24))]
    tyre = ((-1.6, 0.0), (-1.6, 0.55), (-1.15, 1.0), (1.15, 1.0), (1.6, 0.55), (1.6, 0.0))
    parts = [hoop("tyre", along([n * (radius - s) for n in ns], ns, (1, 0, 0)), m["iron"], scale=s, section=tyre, under=True),
             revolve("hub", (0, 0, 0), (1, 0, 0), [(-w - 0.3, 0), (-w - 0.3, 0.38 * k), (-w * 0.9, 0.5 * k), (-w * 0.8, 0.75 * k), (w * 0.8, 0.75 * k), (w * 0.9, 0.5 * k), (w + 0.3, 0.38 * k), (w + 0.3, 0)], m["iron"], 10)]
    for i in range(5):
        a = math.tau * i / 5
        c, q = math.cos(a), math.sin(a)
        parts.append(fk.bar(f"spoke{i}", (0, 0.5 * k * c, 0.5 * k * q), (0, (radius - s) * 1.03 * c, (radius - s) * 1.03 * q), width * 0.42, 0.5 * k, m["steel"], up=(0, -q, c), edge=0.0))
    return parts


# --- run ----------------------------------------------------------------------------------------------------------------------------------

def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def count(parts):
    """Prints how many triangles each kind of part takes."""
    dg = bpy.context.evaluated_depsgraph_get()
    total = {}
    for ob in parts:
        key = ob.name.rstrip("0123456789.-_")
        total[key] = total.get(key, 0) + sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).to_mesh().polygons)
    print("COUNT " + ", ".join(f"{k} {v}" for k, v in sorted(total.items(), key=lambda kv: -kv[1])))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepFlyCage"
    m = look.materials()
    for name, tint in TINTS.items():
        m[name]["tint"] = tint
    m["tip"] = tiled_material("Tip", "BoneLoop_DIF_WHITE_HI.dds", 26, None, tint=(0.74, 0.79, 0.84))      # the long blades' pale ends
    used = []

    def write(name, parts, file, dirt=None):
        if "--count" in sys.argv:
            count(parts)
        ob = join(name, parts, angle=50)
        bake_vertex_ao(ob, 12 if "--fast" in sys.argv else 40)
        used.extend(look.export(ob, prefix, os.path.join(OUT_DIR, file), dirt))
        print(f"{file}: {triangles(ob)} triangles")
        return ob

    body = write("body", build_body(m), "madbeep_fly_body.mesh", worn)
    air, wheel = look.weather(-60), look.weather(-4)
    tank, *_ = [write("tank" + name, build_tank(m, radius, length), f"madbeep_fly_tank{name}.mesh", air) for name, (radius, length) in BOTTLES.items()]
    rotor = write("rotor", build_rotor(m, BLADES), "madbeep_fly_rotor.mesh", air)
    write("rotor_long", build_rotor(m, LONG_BLADES), "madbeep_fly_rotor_long.mesh", air)
    tail = write("tail_rotor", build_tail_rotor(m), "madbeep_fly_tailrotor.mesh", air)
    main_wheel = write("wheel", build_wheel(m, WHEEL), "madbeep_fly_wheel.mesh", wheel)
    small_wheel = write("wheel_small", build_wheel(m, WHEEL_SMALL), "madbeep_fly_wheel_small.mesh", wheel)
    if PICTURE:
        parts = []
        enginekit.build(enginekit.Place(parts.append, enginekit.materials(), (0, BEARER_Y - 0.6, 7.7), 0, "flat4"), "flat4")
        engine = join("flat4", parts, angle=50)
        x, y, z = MAIN_MOUNT
        picture([body], PICTURE, [placed(engine, (0, 0, 0)), placed(rotor, HUB), placed(tail, TAIL_HUB), placed(tank, (-BOTTLE[0], *BOTTLE[1:]), (0, 0, math.pi)),
                                  placed(main_wheel, (x, y - 1.2, z)), placed(main_wheel, (-x, y - 1.2, z)), *[placed(small_wheel, (0, mount[1] - 1.2, mount[2])) for mount in (NOSE_MOUNT, TAIL_MOUNT)]])
    write("armour_scrap", build_scrap(m), "madbeep_fly_armour_scrap.mesh", worn)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_fly_cage.material"), prefix, used, OUT_DIR)
    if ICON_DIR:
        for name, reach in (("rotor", BLADES), ("rotor_long", LONG_BLADES)):
            icons_due(join(name + "_blades", lay_blades(m, reach), angle=50), f"madbeep_fly_{name}_blades")


main()
