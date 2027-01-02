"""The Heron's fitted parts (build.py exports them), made of what the boat itself is made of: the two thwarts for four, the goods under their
net, the gun's post, and the armour: scrap is panels of boards, framed hides and loose boards hung out where bolts come in first, plates are walls
of split boards from the stern to the bow deck that shut the roof's sides and ends but for slits. The hull and the roof they stand and hang on are hull.py's.
"""
import math
import random

import bpy
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree

from common import formkit as fk
from common.blendkit import B
from vehicles.heron import timber as ht
from vehicles.heron.hull import FLOOR, HOOPS, SEAT_TOP, inner, over, rail, ring_at
from vehicles.heron.timber import V, cord, hewn, lash, lerp, log, loft, noisy, shaded

# The benches' two thwarts, and how far from the middle their riders sit.
ROWS, SEAT_X = (15.0, 23.0), 4.0
# The gun's foot, as far ahead as the machine gun needs to turn clear of the roof's edge, and its gunner's place on the thwart behind it, to the left
# of the gun: neither the barrel nor the grips pass through them but aimed over their own shoulder.
GUN, GUNNER = (0.0, 8.9, 21.5), (4.9, 17.0)


def frame(centre, out, up=(0, 1, 0)):
    """A function from (across, up, out) on a plane at centre facing out to game points."""
    c, w, v = V(centre), V(out).normalized(), V(up)
    v = (v - w * v.dot(w)).normalized()
    u = v.cross(w)
    return lambda x, y, z=0.0: tuple(c + u * x + v * y + w * z)


def board(name, a, b, side, size, mat, rng, shade=(0.78, 1.0), rough=0.03):
    """A straight sawn or split board from a to b, size (its width along side, its thickness)."""
    return hewn(name, [a, b], size, mat, rng, side=side, chamfer=0.12, rough=rough, step=99, shade=shade)


# --- the thwarts ----------------------------------------------------------------------------------------------------------------------------

def thwart(m, add, rng, name, z, legs=(0.3,)):
    """Half a log across the hull, its flat side up at the seat's height."""
    w = inner(z, 4.4) + 0.1
    add(hewn(name, [(-w, SEAT_TOP - 0.85, z), (0, SEAT_TOP - 0.85, z), (w, SEAT_TOP - 0.85, z)], (3.9, 1.6), m["sole"], rng, side=(0, 0, 1), chamfer=0.12, rough=0.025, step=5))
    for i, x in enumerate(legs):
        add(log(f"{name}_leg{i}", [(x, FLOOR - 0.1, z), (x + 0.2, SEAT_TOP - 1.4, z)], 1.05, m["pole"], rng, 8))


def pad(name, x, z, half, mat, seed):
    """A piece of hide folded over a thwart."""
    rows = []
    for i in range(6):
        u = lerp(-1, 1, i / 5)
        wide = 1 + 0.05 * noisy(seed, u * 3)
        rows.append([(x + u * half * wide + 0.12 * noisy(k, u, seed), SEAT_TOP + y + 0.05 * noisy(u * 2, k, seed), z + dz + 0.1 * noisy(u * 4, seed, k))
                     for k, (dz, y) in enumerate(((-2.12, -0.95 - 0.25 * noisy(u * 3, seed)), (-2.08, 0.0), (-1.75, 0.2), (0.0, 0.24), (1.75, 0.2), (2.08, 0.0), (2.12, -0.8 + 0.3 * noisy(u * 3, 9, seed))))])
    return fk.grid(name, rows, mat, 0.14, outward=(x, 0, z))


def paddle(m, add, rng, name, grip, tip, flat):
    """A paddle from its grip to its blade's tip, the blade's width along flat."""
    a, b = V(grip), V(tip)
    d = (b - a).normalized()
    f = V(flat)
    f = (f - d * f.dot(d)).normalized()
    n, long = d.cross(f), (b - a).length
    add(log(name, [tuple(a), tuple(a.lerp(b, 0.5) + n * 0.12), tuple(b - d * 5.0)], [0.27, 0.32, 0.34], m["pole"], rng, 6, step=6))
    add(log(name + "_grip", [tuple(a - f * 0.75), tuple(a + f * 0.75)], 0.27, m["pole"], rng, 6))
    rings = []
    for s, w, t in ((long - 5.9, 0.34, 0.3), (long - 5.0, 0.7, 0.26), (long - 3.6, 1.15, 0.2), (long - 1.4, 1.25, 0.16), (long - 0.3, 0.95, 0.13), (long, 0.5, 0.1)):
        p = a + d * s
        rings.append([tuple(p + f * (w * x) + n * (t * y)) for x, y in ((1, 0), (0.45, 1), (-0.45, 1), (-1, 0), (-0.45, -1), (0.45, -1))])
    add(loft(name + "_blade", rings, m["sole"], rng, (0.9, 1.0)))


def build_seats(m):
    """Two thwarts for four on a pole along the ribs each side, a hide for each rider, a paddle stowed along either side."""
    parts, rng = [], random.Random(7)
    add = parts.append
    for side in (-1, 1):
        zs = (10.4, 16.0, 22.0, 28.4)
        add(log(f"riser{side}", [(side * (inner(z, 2.9) - 1.45), 2.95, z) for z in zs], [0.5, 0.55, 0.52, 0.45], m["pole"], rng, 7, step=6))
        for z in (12.6, 18.8, 25.0):
            add(lash(f"riser_lash{side}{z}", (side * (inner(z, 2.9) - 1.45), 2.95, z), (0, 0, 1), 0.6, m["cord"], 3, 0.24, 8))
        paddle(m, add, rng, f"paddle{side}", (side * 7.75, 5.55, 9.9), (side * 7.05, 6.15, 29.6), (0, 1, 0.1))
        add(cord(f"paddle_tie{side}", [(side * 7.0, 5.15, 15.2), (side * 7.25, 6.0, 15.0), (side * 7.85, 6.05, 15.0), (side * 8.2, 5.15, 14.8)], m["cord"], 0.18, 4))
    for r, z in enumerate(ROWS):
        thwart(m, add, rng, f"row{r}", z)
        for i, x in enumerate((-SEAT_X, SEAT_X)):
            add(shaded(pad(f"pad{r}{i}", x, z, 2.2, m["pelt" if (r + i) % 2 else "hide"], 3 * r + i), 0.95))
    return parts


# --- the cargo ------------------------------------------------------------------------------------------------------------------------------

def crate(m, add, rng, name, at, size, turn):
    """A crate of split slats on four posts, dark between them."""
    (x, y, z), (w, h, l) = at, size
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def p(a, b, e):
        return (x + a * c + e * s, y + b, z - a * s + e * c)
    add(shaded(loft(name + "_dark", [[p(a * (w / 2 - 0.3), b, e * (l / 2 - 0.3)) for a, b in ((-1, 0.1), (1, 0.1), (1, h - 0.3), (-1, h - 0.3))] for e in (-1, 1)], m["tar"], rng), 0.7))
    up, across, along = (0, 1, 0), V(p(1, 0, 0)) - V(p(0, 0, 0)), V(p(0, 0, 1)) - V(p(0, 0, 0))
    for sa in (-1, 1):
        for se in (-1, 1):
            add(board(f"{name}_post{sa}{se}", p(sa * (w / 2 - 0.05), 0, se * (l / 2 - 0.05)), p(sa * (w / 2 - 0.05), h - 0.12, se * (l / 2 - 0.05)), across, (0.75, 0.75), m["beam"], rng))
    side, n = h - 0.35, max(2, round(h / 1.75))
    for i in range(n):
        yy, wide = (i + 0.5) * side / n, side / n * 0.8
        for q in (-1, 1):
            add(board(f"{name}_l{i}{q}", p(q * w / 2, yy, -l / 2 - 0.1), p(q * w / 2, yy + rng.uniform(-0.1, 0.1), l / 2 + 0.1), up, (wide, 0.4), m["sole"], rng, (0.75, 1.0)))
            add(board(f"{name}_e{i}{q}", p(0.12 - w / 2, yy, q * l / 2), p(w / 2 - 0.12, yy + rng.uniform(-0.1, 0.1), q * l / 2), up, (wide, 0.4), m["sole"], rng, (0.75, 1.0)))
    for i in range(3):
        a = lerp(-w / 2 - 0.3, w / 2 + 0.3, (i + 0.5) / 3)
        add(board(f"{name}_t{i}", p(a, h + 0.1, -l / 2 - 0.5), p(a, h + rng.uniform(0.08, 0.14), l / 2 + 0.5), across, ((w + 0.6) / 3 * 0.9, 0.42), m["sole"], rng, (0.85, 1.0)))


def sack(m, add, name, at, r, h, lean, mat, seed):
    """A full sack, its neck tied; lean is how far it lies over, to the left and ahead."""
    a, b = (math.radians(d) for d in lean)
    axis = (math.sin(a), math.cos(a) * math.cos(b), math.sin(b))
    ob = fk.revolve(name, at, axis, [(0.0, r * 0.72), (h * 0.08, r * 0.92), (h * 0.3, r), (h * 0.55, r * 0.93), (h * 0.75, r * 0.62), (h * 0.84, r * 0.24), (h * 0.9, r * 0.22), (h, r * 0.42), (h * 0.98, r * 0.2)], mat, 11)
    add(fk.crumple(ob, 0.5, 2.6, seed))
    c = V(at) + V(axis).normalized() * h * 0.87
    add(ht.ring(name + "_tie", tuple(c), axis, r * 0.27, 0.16, m["cord"], 7))


def basket(m, add, rng, name, at, r, h, fill):
    """A round basket of withies, its rim bound, filled to the brim."""
    x, y, z = at
    prof = ((0.0, 0.76), (0.35, 0.93), (0.75, 1.0), (1.0, 0.97))
    add(fk.revolve(name, at, (0, 1, 0), [(h * t, r * q) for t, q in prof] + [(h - 0.1, r * 0.84), (h * 0.7, r * 0.8)], m["wicker"], 12))
    lines = []
    for k in range(18):
        a = math.tau * k / 18
        lines.append([(x + math.cos(a) * (r * q + 0.06), y + h * t, z + math.sin(a) * (r * q + 0.06)) for t, q in prof])
    add(ht.web(name + "_withies", lines, m["withy"], 0.16))
    for i, t in enumerate((0.3, 0.98)):
        add(ht.ring(f"{name}_ring{i}", (x, y + h * t, z), (0, 1, 0), r * 0.97, 0.26 if i else 0.2, m["withy"], 12))
    ob = fk.revolve(name + "_fill", (x, y + h * 0.75, z), (0, 1, 0), [(0.0, r * 0.84), (h * 0.18, r * 0.8), (h * 0.34, r * 0.5), (h * 0.42, r * 0.1)], fill, 9)
    add(fk.crumple(ob, 0.45, 1.1, 4.0))


def roll(m, add, rng, name, a, b, r, mat):
    """Hides rolled up and tied."""
    a, b = V(a), V(b)
    add(log(name, [tuple(a), tuple(a.lerp(b, 0.33)), tuple(a.lerp(b, 0.67)), tuple(b)], [r * 0.95, r, r * 1.04, r * 0.93], mat, rng, 10, 0.06, step=9, shade=(0.8, 1.0)))
    for i, t in enumerate((0.22, 0.76)):
        add(lash(f"{name}_tie{i}", tuple(a.lerp(b, t)), tuple(b - a), r + 0.02, m["cord"], 2, 0.2, 10))


def over_goods(goods, ring):
    """The net's surface over the goods (Blender objects): taut from one to the next, down to the height ring at its edge. Returns surface(s, t),
    s from aft to ahead and t from right to left."""
    trees = []
    graph = bpy.context.evaluated_depsgraph_get()
    for ob in goods:
        me = ob.evaluated_get(graph).to_mesh()
        trees.append(BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(f.vertices) for f in me.polygons]))
    z0, z1, nz, nx = 10.3, 29.5, 44, 36

    def place(i, j):
        z = lerp(z0, z1, i / nz)
        return lerp(-1, 1, j / nx) * (inner(z, 2.6) - 0.75), z

    def top(x, z):
        hits = [t.ray_cast(B((x, 30, z)), V((0, 0, -1)))[0] for t in trees]
        return max([h.z for h in hits if h is not None] + [FLOOR])
    own = [[top(*place(i, j)) + 0.36 for j in range(nx + 1)] for i in range(nz + 1)]
    edge_ = [[i in (0, nz) or j in (0, nx) for j in range(nx + 1)] for i in range(nz + 1)]
    h = [[ring if edge_[i][j] else max(ring, own[i][j]) for j in range(nx + 1)] for i in range(nz + 1)]
    for _ in range(260):
        h = [[h[i][j] if edge_[i][j] else max(own[i][j], (h[i - 1][j] + h[i + 1][j] + h[i][j - 1] + h[i][j + 1]) / 4 - 0.012) for j in range(nx + 1)] for i in range(nz + 1)]

    def surface(s, t):
        u, v = min(s * nz, nz - 1e-6), min(t * nx, nx - 1e-6)
        i, j = int(u), int(v)
        a, b = u - i, v - j
        x, z = place(u, v)
        return (x, lerp(lerp(h[i][j], h[i + 1][j], a), lerp(h[i][j + 1], h[i + 1][j + 1], a), b), z)
    return surface


def build_cargo(m):
    """The bay full of goods in two layers: crates, a cask and a keg, sacks, a basket of dried fish and rolls of hides, highest aft and low toward the
    bow, a rope net drawn taut over them and tied to the ribs' rings."""
    parts, rng = [], random.Random(12)
    add = parts.append
    crate(m, add, rng, "crate_a", (-4.6, FLOOR, 14.3), (6.6, 4.8, 6.4), 4)
    crate(m, add, rng, "crate_b", (5.2, FLOOR, 20.6), (4.8, 3.9, 5.6), -7)
    crate(m, add, rng, "crate_c", (-4.9, FLOOR + 5.05, 14.2), (4.7, 3.5, 5.0), 13)
    for name, foot, r, h, axis in (("cask", (3.1, FLOOR, 13.8), 2.75, 5.8, (0, 1, 0)), ("keg", (-7.0, FLOOR + 5.45, 19.0), 1.75, 5.2, (1, 0.02, 0.12))):
        for ob in ht.cask(name, foot, r, h, (m["beam"], m["iron"]), rng, axis):
            add(ob)
    sack(m, add, "sack_a", (7.0, FLOOR, 14.4), 1.9, 4.6, (6, 0), m["cloth"], 1.0)
    sack(m, add, "sack_b", (0.3, FLOOR, 19.6), 2.2, 4.7, (-6, 4), m["cloth"], 2.0)
    sack(m, add, "sack_c", (0.6, FLOOR + 7.4, 13.4), 1.75, 4.6, (80, 6), m["cloth"], 3.0)
    sack(m, add, "sack_d", (5.3, FLOOR + 4.2, 19.4), 2.0, 4.4, (-4, 10), m["cloth"], 4.0)
    sack(m, add, "sack_e", (-4.8, FLOOR, 20.9), 2.35, 4.4, (5, 12), m["cloth"], 5.0)
    basket(m, add, rng, "basket", (4.7, FLOOR + 4.2, 22.4), 1.75, 2.3, m["dried"])
    roll(m, add, rng, "roll_a", (-5.4, FLOOR + 1.35, 25.4), (5.0, FLOOR + 1.35, 25.6), 1.35, m["pelt"])
    roll(m, add, rng, "roll_b", (-4.9, FLOOR + 1.25, 28.2), (4.6, FLOOR + 1.25, 28.1), 1.25, m["hide"])
    roll(m, add, rng, "roll_c", (-4.6, FLOOR + 3.6, 26.9), (5.2, FLOOR + 3.6, 26.7), 1.3, m["hide"])
    surface = over_goods(parts, 2.3)
    for ob in ht.net("cargo_net", surface, 11, 12, m["cord"], 0.13, up=(0, 1, 0)):
        add(ob)
    for side in (-1, 1):
        for i, z in enumerate((12.6, 18.8, 25.0)):
            p, q = V(surface((z - 10.3) / 19.2, 1.0 if side > 0 else 0.0)), V(ring_at(side, z))
            add(cord(f"net_tie{side}{i}", [tuple(p + V((0, 0, 0.3))), tuple(q + V((0, -0.35, 0.2))), tuple(q + V((side * 0.3, -0.5, 0))), tuple(q + V((0, -0.35, -0.2))), tuple(p + V((0, 0, -0.4)))], m["cord"], 0.18, 4))
    return parts


# --- the gun's post -------------------------------------------------------------------------------------------------------------------------

def bolt(m, add, rng, name, a, b):
    """A harpoon: a shaft with an iron head."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    add(log(name, [tuple(a), tuple(b)], 0.17, m["pole"], rng, 5, 0.03, step=99, shade=(0.8, 1.0)))
    add(fk.revolve(name + "_head", tuple(b - d * 0.2), tuple(d), [(0.0, 0.2), (0.15, 0.3), (1.3, 0.06)], m["iron"], 5))


def build_turret(m):
    """The gun's post: a tree's crotch stepped on a sleeper across the floor and roped to the thwart behind it, an iron plate on it for the gun's
    foot, its three boughs cut level with that for the feet of the crossbows' stand; the gunner's hide on the thwart, an open box of harpoons."""
    parts, rng = [], random.Random(23)
    add = parts.append
    (gx, gy, gz), (sx, sz) = GUN, GUNNER
    thwart(m, add, rng, "thwart", sz, (-6.4, 6.6))
    add(shaded(pad("gunner_pad", sx, sz, 2.3, m["pelt"], 5), 0.95))
    w = inner(gz, 1.4) - 0.3
    add(hewn("sleeper", [(-w, FLOOR + 0.55, gz), (-1, FLOOR + 0.55, gz), (2.75, FLOOR + 0.55, gz)], (2.8, 1.3), m["beam"], rng, side=(0, 0, 1), chamfer=0.2, rough=0.04, step=5))
    add(log("trunk", [(0.1, FLOOR, gz), (-0.1, 3.0, gz + 0.1), (0.05, 5.6, gz), (0, 8.55, gz)], [2.35, 2.05, 2.1, 2.3], m["grey"], rng, 10, 0.06, step=1.9, shade=(0.8, 0.86)))
    # The boughs' ends under the crossbow stand's three feet.
    for i, (dx, dz, r) in enumerate(((4.4, 3.8, 0.95), (-4.4, 3.8, 0.95), (0.0, -6.3, 1.05))):
        add(log(f"bough{i}", [(dx * 0.12, 4.6, gz + dz * 0.12), (dx * 0.5, 6.2, gz + dz * 0.5), (dx * 0.86, 7.4, gz + dz * 0.86), (dx, gy, gz + dz)], [r * 1.35, r * 1.2, r * 1.02, r * 0.92], m["grey"], rng, 8, 0.07, step=1.7, shade=(0.8, 0.88)))
    add(fk.revolve("post_plate", (gx, gy - 0.42, gz), (0, 1, 0), [(0.0, 2.1), (0.0, 2.6), (0.34, 2.6), (0.42, 2.45)], m["iron"], 14))
    add(fk.bolts("post_nails", [((gx + 2.1 * math.cos(a), gy, gz + 2.1 * math.sin(a)), (0, 1, 0)) for a in (0.4, 1.45, 2.5, 3.5, 4.55, 5.6)], m["steel"], 0.24, 0.13, 6))
    add(fk.revolve("post_band", (0, 3.9, gz), (0, 1, 0), [(0.0, 1.8), (0.0, 2.38), (0.85, 2.36), (0.85, 1.8)], m["iron"], 13, caps=False))
    # A knee on the sleeper to the right, one ahead: the gunner's legs are to the left.
    add(hewn("post_knee0", [(-5.0, FLOOR + 1.0, gz), (-1.7, 4.4, gz)], (1.2, 1.2), m["beam"], rng, side=(0, 0, 1), chamfer=0.25, step=3))
    add(hewn("post_knee1", [(0.7, FLOOR - 0.1, gz + 5.4), (0.4, 3.6, gz + 1.6)], (1.25, 1.15), m["beam"], rng, side=(1, 0, 0), chamfer=0.25, step=3))
    for s in (-1, 1):
        for k in range(3):       # the lashing round the post and the thwart
            o, y = 0.52 * k, 1.55 * k
            add(cord(f"post_rope{s}{k}", [(0, 5.85 + y * 0.2, gz + 2.32 + 0.1 * k), (s * 1.75, 5.75 + y * 0.2, gz + 1.5), (s * 2.3, 5.6, gz - 0.1), (s * (1.8 + o), 5.36, gz - 2.7), (s * (1.5 + o), 5.36, sz + 0.2), (s * (1.4 + o), 5.2, sz - 2.1),
                                             (s * (1.4 + o), 3.9, sz - 2.1), (s * (1.6 + o), 3.2, sz + 0.6), (s * 2.2, 3.1 - y * 0.3, gz - 1.0), (s * 1.75, 3.05 - y * 0.3, gz + 1.5), (0, 3.0 - y * 0.3, gz + 2.3)], m["cord"], 0.25, 5))
    # The harpoons in their box on the right, its lid behind it against the ribs.
    x0, x1, z0, z1, h = -6.9, -3.7, 23.6, 29.4, 2.9
    for i, (a, b, side) in enumerate((((x0, FLOOR + h / 2, z0), (x0, FLOOR + h / 2, z1), (0, 1, 0)), ((x1, FLOOR + h / 2, z0), (x1, FLOOR + h / 2, z1), (0, 1, 0)),
                                      ((x0, FLOOR + h / 2, z0), (x1, FLOOR + h / 2, z0), (0, 1, 0)), ((x0, FLOOR + h / 2, z1), (x1, FLOOR + h / 2, z1), (0, 1, 0)))):
        add(board(f"box{i}", a, b, side, (h, 0.45), m["beam"], rng, (0.85, 1.0)))
    add(board("box_floor", ((x0 + x1) / 2, FLOOR + 0.5, z0 + 0.1), ((x0 + x1) / 2, FLOOR + 0.5, z1 - 0.1), (1, 0, 0), (x1 - x0 - 0.3, 0.4), m["tar"], rng))
    for i, z in enumerate((z0 + 1.2, z1 - 1.2)):
        add(fk.sweep(f"box_strap{i}", [(x0 - 0.3, FLOOR + h + 0.1, z), (x0 - 0.3, FLOOR, z), (x1 + 0.3, FLOOR, z), (x1 + 0.3, FLOOR + h + 0.1, z)], [(-0.32, -0.08), (0.32, -0.08), (0.32, 0.08), (-0.32, 0.08)], m["iron"], up=(0, 0, 1)))
    for i in range(6):
        x, y = lerp(x0 + 0.55, x1 - 0.55, (i % 3) / 2 + rng.uniform(-0.06, 0.06)), FLOOR + 2.1 + 0.42 * (i // 3)
        bolt(m, add, rng, f"bolt{i}", (x, y, z0 + 0.4), (x + rng.uniform(-0.2, 0.2), y + rng.uniform(0, 0.15), z1 - 1.5))
    return parts


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

def turned(out, degrees):
    """The way up of something on a plane facing out, turned round by that much."""
    return Quaternion(V(out).normalized(), math.radians(degrees)) @ V((0, 1, 0))


def panel(m, add, rng, name, at, out, w, h, turn=0.0, wood="sole", n=4):
    """Split boards side by side on two battens behind them, nailed through: w to each side of its middle and h up and down."""
    p = frame(at, out, turned(out, turn))
    cuts = [-w] + [lerp(-w, w, (i + 1) / n) + rng.uniform(-0.22, 0.22) for i in range(n - 1)] + [w]
    nails = []
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        foot, head, off, lean, rings = -h * rng.uniform(0.88, 1.03), h * rng.uniform(0.88, 1.03), rng.uniform(-0.07, 0.07), rng.uniform(-0.07, 0.07), []
        ends = rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22)
        for t in (0, 0.35, 0.7, 1):
            askew = lerp(*ends, t) if t in (0, 1) else 0.0
            row = [(x + lean * (2 * t - 1), lerp(foot, head, t) + askew * e) for x, e in ((a + 0.06, -1), ((a + b) / 2, 0), (b - 0.06, 1))]
            rings.append([p(x, y, 0.30 + off) for x, y in row] + [p(x, y, -0.16) for x, y in reversed(row)])
        add(loft(f"{name}_b{i}", rings, m[wood], rng, (0.74, 1.0)))
        nails += [(p((a + b) / 2 + dx, y + 0.1 * dx, 0.30 + off), tuple(out)) for y in (-0.56 * h, 0.58 * h) for dx in ((-0.25 * (b - a), 0.25 * (b - a)) if b - a > 1.5 else (0,))]
    for i, y in enumerate((-0.56 * h, 0.58 * h)):
        add(hewn(f"{name}_batten{i}", [p(-w * 0.97, y - 0.06, -0.36), p(w * 0.97, y + 0.06, -0.36)], (0.42, 0.85), m["beam"], rng, side=tuple(out), chamfer=0.1, rough=0.03, step=9))
    add(fk.bolts(name + "_nails", nails, m["iron"], 0.19, 0.12, 4))


def stretched(m, add, rng, name, at, out, w, h, turn=0.0, hide="hide"):
    """A hide laced into a frame of four poles tied where they cross, w to each side of its middle and h up and down."""
    way = turned(out, turn)
    p, across = frame(at, out, way), V(way).cross(V(out)).normalized()
    for i, e in enumerate((-1, 1)):
        d = [rng.uniform(-0.12, 0.12) for _ in range(4)]
        add(log(f"{name}_side{i}", [p(e * w + d[0], -h - rng.uniform(0.5, 0.9), 0), p(e * w - d[0], h + rng.uniform(0.5, 1.0), 0)], [0.36, 0.29], m["pole"], rng, 6, step=5))
        add(log(f"{name}_bar{i}", [p(-w - rng.uniform(0.5, 0.9), e * h + d[1], 0.52), p(w + rng.uniform(0.5, 0.9), e * h - d[1], 0.52)], [0.33, 0.28], m["pole"], rng, 6, step=5))
    for i, e in enumerate((-1, 1)):
        for j, f in enumerate((-1, 1)):
            add(lash(f"{name}_tie{i}{j}", p(e * w, f * h, 0.24), tuple((V(way) + across * (0.9 if i == j else -0.9)).normalized()), 0.56, m["cord"], 2, 0.17, 7))
    seed, nu, nv = rng.random() * 40, 3 * max(2, round(w * 2 / 2.2)), 3 * max(2, round(h * 2 / 2.2))
    inset = lambda i, q: 0.44 + (0.05 if i % 3 == 0 else 0.34) + 0.08 * noisy(i * 0.7, q, seed)  # noqa: E731

    def at_(i, j, more=0.0):
        """Where the hide's point i of nu across and j of nv up is, more further in from the frame."""
        x0, x1, y0, y1 = -w + inset(j, 0) + more, w - inset(j, 3) - more, -h + inset(i, 6) + more, h - inset(i, 9) - more
        s, t = i / nu, j / nv
        return lerp(x0, x1, s), lerp(y0, y1, t), 0.12 + 0.42 * math.sin(math.pi * s) * math.sin(math.pi * t) + 0.1 * noisy(s * 3, t * 3, seed)
    rows = [[p(*at_(i, j)) for i in range(nu + 1)] for j in range(nv + 1)]
    add(shaded(fk.grid(name, rows, m[hide], 0.14, outward=p(0, 0, -30)), rng.uniform(0.92, 1.0)))
    k = 0
    for i, j, dx, dy in [(i, j, e, 0) for i, e in ((0, -1), (nu, 1)) for j in range(0, nv + 1, 3)] + [(i, j, 0, e) for j, e in ((0, -1), (nv, 1)) for i in range(3, nu, 3)]:
        (x0, y0, z0), (x1, y1, z1) = at_(i, j, 0.42), at_(i, j)
        q, z = (dx * w if dx else x1, dy * h if dy else y1), 0.52 if dy else 0.0
        add(cord(f"{name}_lace{k}", [p(x0, y0, z0 + 0.08), p(x1, y1, z1 + 0.2), p(q[0], q[1], z + 0.42), p(q[0] + dx * 0.44, q[1] + dy * 0.44, z)], m["cord"], 0.11, 3))
        k += 1


def hung(side, z, y, off=0.5):
    """Where something hangs on the outside of the roof's side at z and height y, leaning on the rail and on the roof's edge (on the left the rolled
    hides), off clear of them; and the way out of it."""
    r, q = rail(side, z), over(z, 27.5 if side > 0 else 152)
    low, high = V((side * (abs(r.x) + 1.0), r.y, z)), V((side * (abs(q.x) + (1.15 if side > 0 else 1.0)), q.y, z))
    d = (high - low).normalized()
    out = V((side * d.y, -side * d.x, 0))
    return low + d * ((y - low.y) / d.y) + out * off, out


def on_rail(side, z, up, off=0.45, lean=6):
    """The same on the rail ahead of the roof, up over the rail's middle."""
    r, out = rail(side, z), V((side * math.cos(math.radians(lean)), -math.sin(math.radians(lean)), 0))
    return V((side * (abs(r.x) + 1.0), r.y, z)) + V((0, 1, 0)) * up + out * off, out


def paling(m, add, rng, name, s0, s1, foot, head, width=(2.0, 3.1), gap=(0.05, 0.22), woods=("beam", "sole"), shade=(0.72, 1.0), thick=0.6, uneven=0.45, slits=(), skip=()):
    """Split boards side by side from s0 to s1, each from foot(s) to head(s): no two of a width or a height; slits are left open wider."""
    s, i = s0, 0
    while s < s1 - 0.5:
        w = min(rng.uniform(*width), s1 - s)
        if s1 - s - w < 1.3:
            w = s1 - s
        mid = s + w / 2
        if not any(a < mid < b for a, b in skip):
            f, h = V(foot(mid)), V(head(mid))
            d, along = (h - f).normalized(), (V(foot(s + w)) - V(foot(s))).normalized()
            out, rings = along.cross(d).normalized(), []
            f, h = f + d * rng.uniform(-0.3, 0.2), h + d * rng.uniform(-uneven, uneven)
            for t in (0.0, 0.5, 1.0):
                c, half = f.lerp(h, t) + out * (0.14 * noisy(i * 3.1, t * 2, s0)), w / 2 * (1 + rng.uniform(-0.035, 0.035))
                tip = (rng.uniform(-0.5, 0.05), rng.uniform(-0.5, 0.05)) if t else (rng.uniform(-0.1, 0.2), rng.uniform(-0.1, 0.2))
                rings.append([tuple(c + along * (e * half) + out * (g * thick / 2) + d * (tip[e > 0] if t != 0.5 else 0)) for e, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            add(loft(f"{name}{i}", rings, m[woods[0] if rng.random() < 0.62 else woods[1]], rng, shade))
        s, i = s + w + (0.65 if any(s < q <= s + w + 0.8 for q in slits) else rng.uniform(*gap)), i + 1


def strap(m, add, name, points, out, wide=0.95):
    """An iron band along game points, a nail every other of them; out(point) is the way it faces."""
    add(fk.sweep(name, points, [(-0.12, -wide / 2), (0.12, -wide / 2), (0.12, wide / 2), (-0.12, wide / 2)], m["iron"]))
    add(fk.bolts(name + "_nails", [(tuple(V(p) + V(out(p)) * 0.12), out(p)) for p in points[::1]], m["steel"], 0.24, 0.16, 5))


def sideways(p):
    return (1.0 if p[0] > 0 else -1.0, 0, 0)


def quarter(m, add, rng, side, name, **kw):
    """Boards on the outside of the rail beside the engine, clear of the long-tail as it swings."""
    paling(m, add, rng, name, -46.4, -36.6, lambda z: (side * (abs(rail(side, z).x) + 1.3), rail(side, z).y - 1.8, z), lambda z: (side * (abs(rail(side, z).x) + 1.45), 12.7, z), **kw)


def build_scrap(m):
    """The scrap: panels of boards and framed hides hung on the rail where the roof is open, one of them beside the helmsman, and along the bay; loose
    boards on two poles beside the engine, two on stakes on its other side."""
    parts, rng = [], random.Random(31)
    add = parts.append
    at, out = hung(1, -30.4, 10.7)
    stretched(m, add, rng, "helm_hide", at, out, 3.0, 2.6, 2, "hide")
    at, out = hung(1, -19.2, 8.7)
    panel(m, add, rng, "panel_a", at, out, 3.3, 3.2, 1.5, "sole", 5)
    at, out = hung(1, -10.6, 8.9)
    stretched(m, add, rng, "hide_b", at, out, 3.0, 3.2, -2, "pelt")
    at, out = hung(1, -1.8, 8.4)
    panel(m, add, rng, "panel_c", at, out, 3.4, 3.0, -2, "plank", 4)
    for side, z, up, kind in ((1, 18.4, 0.6, 0), (-1, 17.2, 0.5, 1), (-1, 25.4, 0.4, 0)):
        at, out = on_rail(side, z, up)
        if kind:
            panel(m, add, rng, f"bay_panel{z}", at, out, 3.2, 2.7, 2 * side, "sole")
        else:
            stretched(m, add, rng, f"bay_hide{z}", at, out, 3.2, 2.4, 2 * side, "pelt" if side > 0 else "hide")
    # On the roof's shoulders, two tied to one another over the ridge, the third to the rolled hides on the other side.
    for z, a, r, name in ((-14.0, 128, 3.3, "sole"), (-14.0, 50, 3.1, ""), (8.6, 129, 3.1, "")):
        c = over(z, a)
        out = (over(z, a, 1.0) - c).normalized()
        if name:
            panel(m, add, rng, f"roof_panel{z}{a}", c + out * 0.95, out, r, r * 0.86, 3, name, 5)
        else:
            stretched(m, add, rng, f"roof_hide{z}{a}", c + out * 0.95, out, r, r * 0.8, 3 if a < 90 else -3, "pelt")
    for z, up, end in ((-14.9, 0.88, ((71, 0.95), (66, 1.3))), (-13.0, 0.88, ((70, 0.95), (65, 1.3))), (7.9, 0.62, ((40, 0.66), (34, 1.0), (28, 1.25), (22, 0.95))), (9.5, 0.62, ((40, 0.66), (34, 1.0), (28, 1.25), (22, 0.95)))):
        line = [(112, 1.3), (106, up + 0.2)] + [(a, up) for a in range(98, end[0][0] + 4, -8)] + list(end)
        add(cord(f"roof_tie{z}", [tuple(over(z + 0.2 * noisy(a / 9, z), a, lift)) for a, lift in line], m["cord"], 0.2, 5))
    # One hung from the drying rack's pole, ahead of its aft post and clear of the fish.
    panel(m, add, rng, "rack_panel", (-14.25, 10.6, -26.3), (-1, 0.04, 0), 2.6, 2.5, 2, "plank", 4)
    for i, z in enumerate((-27.2, -25.3)):
        add(cord(f"rack_rope{i}", [(-13.9, 12.9, z), (-13.6, 14.6, z), (-13.0, 15.75, z), (-12.3, 15.0, z), (-13.1, 13.4, z)], m["cord"], 0.2, 5))
    for name, z, y, r in (("a", -19.2, 8.7, 3.2), ("c", -1.8, 8.4, 3.0)):      # hung from the rolled hides
        c, out = hung(1, z, y + r - 0.2)
        q = over(z, 27.5)
        for i, dz in enumerate((-1.2, 1.3)):
            add(cord(f"panel_rope_{name}{i}", [tuple(c + V((0.15, -0.1, dz))), tuple(q + V((0.9, 0.95, dz * 0.9))), tuple(q + V((-0.4, 1.1, dz * 0.8)))], m["cord"], 0.2, 5))
    quarter(m, add, rng, 1, "loose", width=(2.0, 2.6), gap=(0.7, 1.3), uneven=1.0, shade=(0.7, 1.0))
    for i, y in enumerate((8.9, 11.2)):
        pts = [(rail(1, z).x + 1.95 + 0.05 * i, y + 0.15 * (z + 41), z) for z in (-47.2, -41.5, -35.6)]
        add(log(f"loose_pole{i}", pts, [0.4, 0.45, 0.4], m["pole"], rng, 6, step=6))
        for z in (-45.0, -38.2):
            add(lash(f"loose_lash{i}{z}", (rail(1, z).x + 1.8, y + 0.15 * (z + 41), z), (0, 0.15, 1), 0.72, m["cord"], 3, 0.22, 8))
    for i, z in enumerate((-45.2, -37.6)):
        x = -(abs(rail(-1, z).x) + 1.2)
        add(log(f"stake{i}", [(x, rail(-1, z).y - 1.9, z), (x - 0.15, 12.9, z + 0.3)], [0.55, 0.42], m["pole"], rng, 6, step=4))
        add(lash(f"stake_lash{i}", (x + 0.1, rail(-1, z).y, z), (0, 1, 0), 0.75, m["cord"], 3, 0.24, 8))
    for i, (y, w) in enumerate(((9.7, 2.5), (12.2, 1.9))):
        pts = [(-(abs(rail(-1, z).x) + 1.75), y + dy, z) for z, dy in ((-46.6, 0.3 * i), (-41.3, 0.1), (-35.9, -0.35 * i))]
        add(hewn(f"stake_board{i}", pts, (w, 0.55), m["beam" if i else "sole"], rng, side=(0, 1, 0), chamfer=0.12, rough=0.04, step=6, shade=(0.8, 1.0)))
    return parts


def build_plates(m):
    """The plates: split boards from the rail to the roof's edge on both sides, breastworks along the bay, walls beside the engine, a wall and a brow
    across the roof's front with a slit between them, a screen behind the helmsman that leaves the tiller its room, planks over the roof's
    shoulders. The machine gun looks over the breastworks."""
    parts, rng = [], random.Random(58)
    add = parts.append

    def side_foot(side):
        def foot(z):
            r = rail(side, z)
            up = 0.0 if side > 0 and z < -22.5 else -0.3 if abs(z - 8.4) < 1.5 else -1.8
            return (side * (abs(r.x) + (1.35 if side > 0 else 2.35)), r.y + up, z)
        return foot

    def side_head(side):
        def head(z):
            q = over(z, 27.5 if side > 0 else 152)
            return (side * (abs(q.x) + (1.5 if side > 0 else 1.35)), q.y + (0.75 if side > 0 else 0.5), z)
        return head
    paling(m, add, rng, "wall_left", -35.8, 11.8, side_foot(1), side_head(1), slits=(-31.6, -27.0, -13.0, -9.6))
    # The rack's two posts stand in the right wall.
    paling(m, add, rng, "wall_right", -35.8, 11.8, side_foot(-1), side_head(-1), skip=((-29.6, -27.2), (7.5, 9.8)))
    for side in (-1, 1):
        quarter(m, add, rng, side, f"quarter{side}")
        paling(m, add, rng, f"breast{side}", 12.5, 29.4, lambda z: (side * (abs(rail(side, z).x) + 1.3), rail(side, z).y - 2.0, z),
               lambda z: (side * (abs(rail(side, z).x) + 1.6), 8.9 + 0.06 * (z - 14), z), uneven=0.35)
        strap(m, add, f"breast_strap{side}", [(side * (abs(rail(side, z).x) + 1.95), rail(side, z).y + 1.3, z) for z in (12.7, 15.9, 19.0, 22.2, 25.3, 28.6)], sideways)
        strap(m, add, f"quarter_strap{side}", [(side * (abs(rail(side, z).x) + 1.75), 11.2, z) for z in (-46.2, -43.0, -39.8, -36.8)], sideways)
    for i, (dy, y) in enumerate(((0.35, 0), (0, 10.9))):
        pts = [(rail(1, z).x + 2.0 if not i else over(z, 27.5).x + 1.95, rail(1, z).y + dy if not i else over(z, 27.5).y - 0.7, z) for z in ((-21.6, -15.0, -8.0, -1.0, 6.0) if not i else (-35.4, -30.0, -24.0, -14.0, -3.2, 4.0, 11.4))]
        add(hewn(f"wall_batten{i}", pts, (1.25, 0.6), m["beam"], rng, side=(0, 1, 0), chamfer=0.15, rough=0.05, step=6, shade=(0.85, 1.0)))
    for z in (-19.6, -11.4, -3.2, 3.6):      # the lower one is roped to the rail through the wall
        r = rail(1, z)
        add(lash(f"batten_lash{z}", (r.x + 0.95, r.y + 0.35, z), (0, 0, 1), 1.75, m["cord"], 3, 0.24, 10, ((0, 1, 0), 0.62)))
    # Ahead: a wall on the beam with a way through, a brow under the roof's edge.
    wide = inner(9.8, 5.2) - 0.2
    paling(m, add, rng, "front", -wide, wide, lambda x: (x, 3.4, 9.85), lambda x: (x, 10.1, 9.85), slits=(), skip=((-1.6, 1.6),), uneven=0.35)
    add(hewn("front_batten", [(-wide, 8.5, 9.35), (0, 8.7, 9.3), (wide, 8.5, 9.35)], (1.2, 0.5), m["beam"], rng, side=(0, 1, 0), chamfer=0.15, step=6))

    def under(x, z, lift):
        a = 90 - 2 * x
        for _ in range(12):
            a += (over(z, a, lift).x - x) * 3.2
        return over(z, a, lift)
    paling(m, add, rng, "brow", -8.6, 8.6, lambda x: (x, under(x, 9.8, -0.55).y, 9.95), lambda x: (x, 14.2 if abs(x) < 7 else 13.4, 10.15), width=(1.9, 2.7), uneven=0.4)
    add(log("brow_pole", [(-9.4, 14.7, 9.35), (0, 15.0, 9.3), (9.4, 14.7, 9.35)], 0.48, m["pole"], rng, 7, step=5))
    # Aft, behind the helmsman: to the deck on the left, over the tiller elsewhere.
    zs = -34.75
    for i, (x0, x1, low) in enumerate(((-8.0, 0.85, 10.5), (0.95, 6.4, SEAT_TOP - 0.1), (6.5, 8.0, 8.3))):
        paling(m, add, rng, f"aft{i}", x0, x1, lambda x: (x, under(x, zs, -0.75).y, zs), lambda x, low=low: (x, low, zs), width=(1.9, 2.8), uneven=0.12)
    add(board("aft_sill", (-6.3, SEAT_TOP + 0.75, zs), (1.0, SEAT_TOP + 0.75, zs), (0, 1, 0), (1.6, 0.55), m["beam"], rng))
    add(log("aft_pole", [(-8.3, 11.2, zs + 0.5), (0, 11.4, zs + 0.5), (8.2, 11.2, zs + 0.5)], 0.42, m["pole"], rng, 6, step=6))
    # The planks on the roof's shoulders, each straight from one bent pole to the next, roped to each other over the ridge.
    for a, joints in ((40, (-36.2, -14.0, 11.0)), (53, (-36.6, -24.0, 11.8)), (127, (-36.4, -3.2, 12.0)), (140, (-36.8, -24.0, -3.2, 11.4)), (153, (-36.0, -14.0, 11.0))):
        for i, (za, zb) in enumerate(zip(joints, joints[1:])):
            pts = [tuple(over(z, a, 0.72)) for z in [za + 0.1] + [h for h, _ in HOOPS if za + 1 < h < zb - 1] + [zb - 0.1]]
            t = V(over(-10, a + 4)) - V(over(-10, a - 4))
            add(hewn(f"plank{a}{i}", pts, (rng.uniform(2.5, 2.8), 0.55), m["beam" if (i + a) % 2 else "sole"], rng, side=tuple(t), chamfer=0.13, rough=0.04, step=30, shade=(0.76, 1.0)))

    def plank(z, a, lift):
        zs_ = [h for h, _ in HOOPS]
        i = max(j for j, h in enumerate(zs_) if h < z)
        return over(zs_[i], a, lift).lerp(over(zs_[i + 1], a, lift), (z - zs_[i]) / (zs_[i + 1] - zs_[i]))
    for i, z in enumerate((-30.0, -20.6, -9.6, 5.8)):
        way = [(33, 0.2), (31.2, 0.75), (33.5, 1.4), (40, 1.35), (47, 1.3), (53, 1.35), (59.5, 1.35)], [(120.5, 1.35), (127, 1.35), (133.5, 1.3), (140, 1.35), (146.5, 1.3), (153, 1.35), (159, 1.4), (161.2, 0.75), (159.5, 0.2)]
        across = [V(over(z, a, 0.85)) for a in (68, 79, 90, 101, 112)]
        add(cord(f"roof_rope{i}", [tuple(p + V((0, 0, 0.35 * noisy(k / 2, i)))) for k, p in enumerate([plank(z, *q) for q in way[0]] + across + [plank(z, *q) for q in way[1]])], m["cord"], 0.24, 5))
    # A second layer on the breastworks, where the riders of the bay sit.
    for side, z in ((1, 16.2), (1, 24.2), (-1, 16.8), (-1, 24.8)):
        at, out = on_rail(side, z, 0.4, 1.45)
        panel(m, add, rng, f"panel{side}{z}", at, out, 3.1, 2.3, 3 * noisy(z, side), "plank" if z < 20 else "sole", 4)
    return parts
