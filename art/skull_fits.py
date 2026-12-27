"""What is fitted to the Skull: the door guns' stands, the cargo net and the three stages of its armour (build_skull.py makes the rest). Armour is
made as the wreck is: shells of the same crust, cast over the body's own surface (skull_cast) and pegged on over hides, and hammered sheets.
What closes an opening is a mesh of its own, left and right: a door gun's gunner sits in it instead."""
import math
import random

import numpy as np
from mathutils import Vector, noise

import skull_cast as fc
from blendkit import box, hull, vary
from formkit import bolts, crumple, grid, pipe, revolve, sweep
from skull_cast import along, grain, lean
from skull_form import CORE, FLOOR, LOBE_A, LOBE_B, LOBE_R, ROTOR_HUB, WING_TOP, angle_for, densely, on, outside, wing_half

GUN = (21.3, -4.0, 3.0)                         # the left gun's foot (Skull.cs)
GUNNER = (9.0, FLOOR, 1.5)                      # its gunner's seat point: the hips 1.5 further out, 4.5 over the floor


def side(a, s):
    """The angle a of the left side on side s."""
    return a if s > 0 else 180 - a


def corners(a, b):
    """The lower and the upper corner of the box between two points."""
    return tuple(min(p, q) for p, q in zip(a, b)), tuple(max(p, q) for p, q in zip(a, b))


def pegs(name, spots, mat, radius=0.42, height=0.5):
    """Pins through what stands off the body: [(z, angle, lift)]."""
    return bolts(name, [(on(z, a, lift), CORE.normal(z, a)) for z, a, lift in spots], mat, radius, height)


# --- the door guns ------------------------------------------------------------------------------------------------------------------------------

def gun(m, s):
    """A door gun's place on side s: a cast stand strapped round the wing's stub with the gun's foot on top, out far enough that the longest gun's
    grips come before the gunner; a shard of the crust before their shins, lower than any gun's swing; the gunner's stool inside the
    opening, boards for their feet, a box of rounds."""
    parts = []
    add = parts.append
    rng = random.Random(30 + s)
    gx, gy, gz = GUN
    lo, hi = sorted((s * 16.6, s * 24.4))
    g = fc.Grid((lo, -8.9, -0.9), (hi, gy + 0.6, 6.9), 0.2)
    q = (g.p[0] * s, g.p[1], g.p[2])
    d = fc.block(q, (20.1, -8.05, gz), (2.75, 0.5, 2.9), 0.35)
    d = fc.join_(d, fc.drum(q, (20.7, -8.0, gz), (gx, gy - 0.8, gz), 2.05, 1.4, 0.3), 0.9)
    d = fc.join_(d, fc.drum(q, (gx, gy - 0.95, gz), (gx, gy, gz), 2.45, None, 0.25), 0.5)
    for a, b in (((18.1, -7.6, gz), (20.4, -5.4, gz)), ((20.3, -7.6, gz - 2.3), (20.9, -5.5, gz - 0.5)), ((20.3, -7.6, gz + 2.3), (20.9, -5.5, gz + 0.5))):
        d = fc.join_(d, fc.bar(q, a, b, 0.55, 0.42), 0.5)
    add(g.mesh("stand", d + 0.04 * fc.bumps(g.p, 2.5, 60 + s), m["dark"], 620, lambda p, n: ~((p[1] < WING_TOP + 0.1) & (n[1] < -0.5)), least=1.0))
    add(bolts("stand_bolts", [((s * (gx + 1.95 * math.sin(math.tau * k / 6)), gy - 0.02, gz + 1.95 * math.cos(math.tau * k / 6)), (0, 1, 0)) for k in range(6)], m["steel"], 0.3, 0.3))
    # Two straps round the stub, over the stand's plate.
    for i, (x, w) in enumerate(((18.0, 0.6), (22.0, 0.42))):
        top = [(-5.3, WING_TOP + 0.15), (0.0, WING_TOP + 0.15), (0.35, -7.4), (5.65, -7.4), (6.0, WING_TOP + 0.15), (9.6, WING_TOP + 0.15)]
        low = [(z, WING_TOP - 2 * float(wing_half(z)) - 0.15) for z in (9.9, 7.5, 4.0, 0.0, -3.0, -5.3)]
        path = [(s * x, y, z) for z, y in top + low]
        add(sweep(f"stub_strap{i}", path, [(-0.17, -w), (0.17, -w), (0.17, w), (-0.17, w)], m["iron"], closed=True, up=(1, 0, 0)))
        add(bolts(f"stub_strap_bolts{i}", [((s * x, -7.24, gz + e * 1.9), (0, 1, 0)) for e in (-1, 1)], m["steel"], 0.4, 0.4))
    # The shard: a piece of the crust on its edge along the stub's front.
    lo, hi = sorted((s * 12.6, s * 22.2))
    g = fc.Grid((lo, -8.9, 4.8), (hi, -3.0, 10.6), 0.2)
    q = (g.p[0] * s, g.p[1], g.p[2])
    shape = [(13.6, -8.7), (13.4, -5.6), (14.6, -4.3), (17.2, -3.9), (19.6, -4.4), (20.9, -5.6), (21.0, -8.7)]
    edge = fc.outline(q[0], q[1], fc.ragged(shape, rng, 0.22, 1.5))
    wall = np.sqrt((q[0] - 17.2) ** 2 + (q[2] - 0.4) ** 2 + (q[1] + 9.0) ** 2 * 0.25) - 8.9
    d = fc.both_(np.abs(wall) - 0.42, edge, 0.3)
    d = fc.join_(d, fc._box2(edge + 0.5, wall, 0.5, 0.72, 0.3), 0.4)
    add(g.mesh("shard", d + 0.05 * fc.bumps(g.p, 2.6, 70 + s), m["bone"], 640, least=1.0))
    for x in (15.4, 19.25):
        z = 0.4 + math.sqrt(8.9 ** 2 - (x - 17.2) ** 2)
        add(box(f"shard_foot{x}", *corners((s * (x - 0.55), WING_TOP - 0.05, z - 2.1), (s * (x + 0.55), WING_TOP + 0.3, z - 0.2)), m["iron"], 0.08))
        add(box(f"shard_leaf{x}", *corners((s * (x - 0.5), WING_TOP, z - 0.85), (s * (x + 0.5), WING_TOP + 2.2, z - 0.5)), m["iron"], 0.08))
        add(bolts(f"shard_bolts{x}", [((s * x, WING_TOP + 0.3, z - 1.55), (0, 1, 0)), ((s * x, WING_TOP + 1.5, z - 0.85), (0, 0, -1))], m["steel"], 0.32, 0.3))
    # Boards under the gunner's feet, level with the cabin's.
    for k in range(3):
        x = 12.55 + 1.36 * k
        plank = box(f"foot_board{k}", *corners((s * x, WING_TOP - 0.1, -1.7 + rng.uniform(-0.3, 0.3)), (s * (x + 1.25), FLOOR - rng.uniform(0, 0.06), 4.9 + rng.uniform(-0.3, 0.3))), m["timber"], 0.0)
        vary(grain(plank, (0, 0, 1)), rng, (0.75, 1.0))
        add(plank)
    stool(m, add, s)
    # The rounds.
    chest(m, add, "rounds", (s * 13.7, WING_TOP, -5.0), (s * 17.3, WING_TOP + 2.9, -2.3), rng)
    for ob in parts:
        lean(ob)
    return parts


def stool(m, add, s):
    """The gunner's seat: a turned foot on the cabin's floor, a pan with hide on it, a low back."""
    x, y, z = GUNNER[0] + 1.5, GUNNER[1], GUNNER[2]
    top = y + 4.5
    add(revolve("seat_foot", (s * x, y - 0.05, z), (0, 1, 0), [(0, 1.9), (0.35, 1.9), (0.6, 1.0), (2.6, 0.85), (3.0, 1.5), (3.2, 1.5)], m["dark"], 10))
    add(box("seat_pan", *corners((s * (x - 2.35), top - 1.45, z - 2.3), (s * (x + 2.2), top - 0.8, z + 2.3)), m["steel"], 0.15))
    add(box("cushion_gunner", *corners((s * (x - 2.1), top - 0.85, z - 2.1), (s * (x + 2.05), top, z + 2.1)), m["hide"], 0.35))
    add(hull("seat_back", [(s * (x - 2.35 - 0.16 * yy - e), top - 0.9 + yy, z + w * k) for k in (-1, 1) for yy, w in ((0.0, 2.1), (4.0, 1.9), (5.0, 1.2)) for e in (0, 0.45)], m["dark"], 0.1))
    add(hull("seat_back_pad", [(s * (x - 1.95 - 0.16 * yy - e), top - 0.9 + yy, z + w * k) for k in (-1, 1) for yy, w in ((1.2, 1.7), (3.9, 1.6)) for e in (0, 0.5)], m["hide"], 0.15))
    add(sweep("seat_back_strap", [(s * (x - 2.75 - e), top + 1.4, z + k) for e, k in ((0.45, -2.15), (0.45, 2.15), (-0.75, 2.15), (-0.75, -2.15))], [(-0.1, -0.35), (0.1, -0.35), (0.1, 0.35), (-0.1, 0.35)], m["rope"], closed=True))


def chest(m, add, name, a, b, rng):
    """A box of boards with two iron bands and a lid that stands over a little."""
    lo, hi = corners(a, b)
    add(box(f"{name}_dark", tuple(v + 0.25 for v in lo), tuple(v - 0.3 for v in hi), m["soot"], 0.0))
    rows = max(2, round((hi[1] - lo[1] - 0.5) / 1.35))
    step = (hi[1] - lo[1] - 0.5) / rows
    for k in range(rows):
        y0, y1 = lo[1] + step * k, lo[1] + step * (k + 1) - 0.1
        for tag, p, q, way in (("a", (lo[0], y0, lo[2]), (hi[0], y1, lo[2] + 0.35), (1, 0, 0)), ("b", (lo[0], y0, hi[2] - 0.35), (hi[0], y1, hi[2]), (1, 0, 0)),
                               ("c", (lo[0], y0, lo[2] + 0.35), (lo[0] + 0.35, y1, hi[2] - 0.35), (0, 0, 1)), ("d", (hi[0] - 0.35, y0, lo[2] + 0.35), (hi[0], y1, hi[2] - 0.35), (0, 0, 1))):
            board = box(f"{name}_{tag}{k}", p, q, m["timber"], 0.0)
            vary(grain(board, way), rng, (0.72, 1.0))
            add(board)
    n = max(2, round((hi[2] - lo[2]) / 1.5))
    for k in range(n):
        z0 = lo[2] - 0.15 + (hi[2] - lo[2] + 0.3) * k / n
        lid = box(f"{name}_lid{k}", (lo[0] - 0.15, hi[1] - 0.5, z0), (hi[0] + 0.15, hi[1] - rng.uniform(0, 0.08), z0 + (hi[2] - lo[2] + 0.3) / n - 0.1), m["timber"], 0.0)
        vary(grain(lid, (1, 0, 0)), rng, (0.72, 1.0))
        add(lid)
    for t in (0.2, 0.8):
        x = lo[0] + (hi[0] - lo[0]) * t
        path = [(x, lo[1] + 0.05, lo[2] - 0.05), (x, hi[1] - 0.05, lo[2] - 0.2), (x, hi[1] + 0.02, hi[2] + 0.2), (x, lo[1] + 0.05, hi[2] + 0.05)]
        add(sweep(f"{name}_band{t}", path, [(-0.09, -0.4), (0.09, -0.4), (0.09, 0.4), (-0.09, 0.4)], m["iron"], up=(1, 0, 0)))


# --- the cargo ------------------------------------------------------------------------------------------------------------------------------------

# What lies under the net between the bench's feet and the front seats: chests (low corner, high corner); sacks (middle, half sizes, turn).
CHESTS = (((-6.7, FLOOR, 0.0), (-0.5, -3.5, 5.7)), ((0.1, FLOOR, 0.4), (6.0, -4.7, 6.3)), ((-7.0, FLOOR, 6.9), (-0.6, -4.4, 11.1)))
SACKS = (((-3.7, -2.75, 1.5), (3.0, 0.95, 1.75), 3), ((-3.4, -2.75, 4.3), (2.9, 0.95, 1.7), -4), ((3.1, -3.9, 2.0), (2.9, 1.0, 1.8), -3), ((3.0, -3.9, 5.0), (2.8, 0.95, 1.6), 5),
         ((-2.9, -1.3, 2.9), (1.75, 0.9, 2.7), 6), ((2.7, -2.3, 3.4), (1.8, 0.95, 2.8), -7), ((-0.3, -0.35, 2.9), (2.9, 0.95, 1.7), 9), ((-3.7, -3.55, 9.0), (2.9, 0.95, 1.8), 4))
ROLL = ((-6.5, -1.65, 8.3), (-0.8, -1.55, 9.2), 1.1)


def cargo(m):
    """The cargo net: three chests, sacks laid on them crosswise and a rolled hide, all of it under one net made fast to rings in the floor."""
    parts = []
    add = parts.append
    rng = random.Random(17)
    for i, (a, b) in enumerate(CHESTS):
        chest(m, add, f"chest{i}", a, b, rng)
    g = fc.Grid((-7.4, -5.4, -1.2), (6.8, 1.4, 11.8), 0.2)
    x, y, z = g.p
    load = None
    for i, (c, r, turn) in enumerate(SACKS):
        k, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        u, v = np.abs((x - c[0]) * k + (z - c[2]) * n) / r[0], np.abs((z - c[2]) * k - (x - c[0]) * n) / r[2]
        full = np.maximum(1 - u ** 3, 0) * np.maximum(1 - v ** 3, 0)
        # Full in the middle, thin along the seam, its corners standing out as ears.
        sack = np.maximum((np.abs(y - c[1] + 0.12 * (u * v) ** 2) - r[1] * full ** 0.42 - 0.12) * 0.8, np.maximum((u - 1.03) * r[0], (v - 1.03) * r[2]))
        load = sack if load is None else np.minimum(load, sack)
    load = load + 0.07 * fc.bumps(g.p, 1.6, 23) + 0.05 * fc.bumps(g.p, 0.8, 24)
    add(g.mesh("sacks", load, m["sack"], 2300, least=2.0))
    a, b, r = ROLL
    add(revolve("roll", a, tuple(Vector(b) - Vector(a)), [(0, 0.1), (0.02, 0.45), (-0.12, 0.5), (-0.1, 0.8), (0.05, 0.85), (0.05, 1.0), (0.2, r), (5.5, r + 0.05), (5.65, 0.9), (5.68, 0.1)], m["hide"], 10))
    for t in (0.2, 0.75):
        p = along(a, b, t)
        add(sweep(f"roll_tie{t}", [(p[0], p[1] + (r + 0.1) * math.sin(math.tau * k / 8), p[2] + (r + 0.1) * math.cos(math.tau * k / 8)) for k in range(8)], [(-0.1, -0.22), (0.1, -0.22), (0.1, 0.22), (-0.1, 0.22)],
                  m["rope"], closed=True, up=(1, 0, 0)))
    # How high it all stands, for the net.
    high = np.where(load < 0, y, FLOOR).max(axis=1)
    X, Z = np.meshgrid(x[:, 0, 0], z[0, 0, :], indexing="ij")
    for lo, hi in CHESTS:
        high = np.where((X > lo[0] - 0.25) & (X < hi[0] + 0.25) & (Z > lo[2] - 0.25) & (Z < hi[2] + 0.25), np.maximum(high, hi[1]), high)
    t = np.clip((X - a[0]) / (b[0] - a[0]), 0, 1)
    off = np.abs(Z - a[2] - (b[2] - a[2]) * t)
    high = np.where((X > a[0]) & (X < b[0]) & (off < r), np.maximum(high, a[1] + np.sqrt(np.maximum((r + 0.05) ** 2 - off ** 2, 0))), high)

    def top(u, v):
        i, j = (int(np.clip(round((w - g.lo[k]) / g.step), 0, g.shape[k] - 1)) for w, k in ((u, 0), (v, 2)))
        return float(high[i, j])

    net(m, add, top)
    for ob in parts:
        lean(ob)
    return parts


def net(m, add, top):
    """Ropes laid slantwise both ways over the load (top: its height at x, z), taut from height to height, down to the floor, and the rope
    round its foot."""
    foot = [(-7.4, -0.7), (6.7, -0.7), (6.7, 7.0), (0.5, 7.2), (0.2, 11.8), (-7.4, 11.8)]

    def within(u, v):
        inside = False
        for (x0, z0), (x1, z1) in zip(foot, foot[1:] + foot[:1]):
            if (z0 > v) != (z1 > v) and u < x0 + (x1 - x0) * (v - z0) / (z1 - z0):
                inside = not inside
        return inside

    n = 0
    for way in (1, -1):
        for k in range(-14, 24):
            runs, here = [], []
            for i in range(130):
                z = -0.9 + i * 0.1
                x = way * (z - 5.4) + 1.75 * (k - 5)
                if within(x, z):
                    here.append((x, top(x, z) + 0.14, z))
                elif here:
                    runs, here = runs + [here], []
            for line in runs + [here]:
                if len(line) > 7:
                    pts = taut([(line[0][0], FLOOR + 0.15, line[0][2])] + line + [(line[-1][0], FLOOR + 0.15, line[-1][2])])
                    add(pipe(f"mesh{n}", pts, 0.12, m["rope"], bend=0.25, sides=3, steps=1))
                    n += 1
    add(pipe("net_foot", [(x, FLOOR + 0.22, z) for x, z in foot + foot[:1]], 0.24, m["rope"], bend=0.6, sides=5, steps=2))
    for i, (x, z) in enumerate(((-7.4, 1.6), (-7.4, 8.8), (6.7, 1.2), (6.7, 5.6), (-2.2, -0.7), (3.2, -0.7), (0.4, 9.4))):
        add(pipe(f"ring{i}", [(x - 0.55, FLOOR - 0.05, z), (x - 0.4, FLOOR + 0.75, z), (x + 0.4, FLOOR + 0.75, z), (x + 0.55, FLOOR - 0.05, z)], 0.16, m["iron"], bend=0.4, sides=5, steps=1))


def taut(points, slack=0.45):
    """A rope over points (in one upright plane): only where it is held up, sagging at most slack below the straight line between two of them,
    and never through what lies under it."""
    keep = [points[0]]
    i = 0
    way = [0.0]
    for a, b in zip(points, points[1:]):
        way.append(way[-1] + math.hypot(b[0] - a[0], b[2] - a[2]) + 1e-4)
    while i < len(points) - 1:
        best = i + 1
        for j in range(len(points) - 1, i + 1, -1):
            t = [(points[i][1] + (points[j][1] - points[i][1]) * (way[k] - way[i]) / (way[j] - way[i])) - points[k][1] for k in range(i + 1, j)]
            if min(t) > -0.12 and max(t) < 2.2 + slack:
                best = j
                break
        keep.append(points[best])
        i = best
    return keep


# --- the armour ------------------------------------------------------------------------------------------------------------------------------------

class Shells:
    """Shells over the body from z0 to z1, both sides alike unless said otherwise: outlines in (angle, z), 0 the flank's middle, 90 the top,
    -90 the belly, or in (z, y) through both sides."""

    def __init__(self, z0, z1, step=0.3):
        self.g = fc.Grid((-18.0, -12.8, z0), (18.0, 17.6, z1), step)
        self.f = fc.BodyField(CORE, self.g.p, grid=self.g)
        a = self.f.a
        self.a = np.where(np.abs(a) > 90, np.sign(a) * 180 - a, a)
        x, y, z = self.g.p
        self.left = (np.abs(x), y, z)
        self.fields = {}

    def around(self, points):
        k = math.radians(1) * 11.0
        return fc.outline(self.a * k, self.g.p[2], [(a * k, z) for a, z in points])

    def through(self, points):
        return np.maximum(fc.outline(self.g.p[2], self.g.p[1], points), 5.0 - self.left[0])

    def add(self, edge, low, thick, lip=0.55, high=0.4, pad=0.5, less=(), s=0, slit=None):
        """A shell inside edge (a field: negative within) from low to low + thick off the core, its rim lip wide and high higher, on a hide that
        looks out pad under it; less: fields it keeps clear of; s: only that side; slit: a field cut out of it, framed in cast iron."""
        for other in less:
            edge = np.maximum(edge, -other)
        if s:
            edge = np.maximum(edge, -s * self.g.p[0])
        d = self.f.d - (low + thick / 2)
        shell = fc.join_(fc.both_(np.abs(d) - thick / 2, edge, 0.35), fc._box2(edge + lip, d - high / 2, lip, thick / 2 + high / 2, 0.3), 0.5)
        if slit is not None:
            shell = fc.cut_(shell, slit, 0.2)
            self.put("frames", fc._box2(slit - 0.35, d, 0.5, thick / 2 + 0.42, 0.25))
        self.put("shells", shell)
        if pad:
            self.put("hides", fc.both_(np.abs(self.f.d - low + 0.5) - 0.62, edge - pad, 0.25))

    def put(self, kind, field):
        self.fields[kind] = np.minimum(self.fields[kind], field) if kind in self.fields else field

    def meshes(self, m, add, name, tris, seed=5, both=False):
        """The shells, the iron on them and the hides under them, each kind one part of the triangles given for it (both: their inner faces
        too)."""
        f, g = self.f, self.g

        def seen(p, n):
            q = np.stack(p, 1)
            out = (np.stack(n, 1) * g._slope(f.d, q)).sum(1)
            return (g.sample(f.d, q) > 1.0) & (both | (out > -0.75) | (p[2] > 23.5))      # under the brow one looks in

        for i, (kind, mat, rough) in enumerate((("shells", "shell", 4.0), ("frames", "dark", 3.0), ("hides", "hide", 1.6))):
            if kind in self.fields:
                add(g.mesh(f"{name}_{kind}", self.fields[kind] + 0.055 * fc.bumps(g.p, rough, seed + i), m[mat], tris[i], seen, least=2.0))

    def pegs(self, name, spots, mat, radius, height):
        """Pins through the shells at [(z, angle)] of the left side and at the same places of the right one, each on its shell's face."""
        held = []
        high = np.linspace(5.5, 0.5, 101)
        for z, a in spots:
            under = self.g.sample(self.fields["shells"], np.array(on(z, a, 0.0)) + high[:, None] * np.array(CORE.normal(z, a))) < 0
            if under.any():
                held += [(z, side(a, s), float(high[under.argmax()]) - 0.08) for s in ((-1, 1) if a != 90 else (1,))]
            else:
                print(f"  CHECK {name}: no shell under a pin at z {z}, angle {a}")
        return pegs(name, held, mat, radius, height)

    # What shells keep clear of.

    def lobes(self, room):
        d = fc.bar(self.left, LOBE_A, along(LOBE_A, LOBE_B, 0.62), LOBE_R + 0.6, LOBE_R + 0.2)
        return np.minimum(d, fc.bar(self.left, along(LOBE_A, LOBE_B, 0.62), along(LOBE_A, LOBE_B, 1.6), LOBE_R + 0.2, LOBE_R + 0.6)) - room

    def hips(self, room):
        d = fc.bar(self.left, (7.0, -5.0, 14.2), (15.4, -5.0, 14.2), 3.5)
        return np.minimum(d, fc.bar(self.left, (5.5, -3.8, -20.6), (14.0, -4.4, -21.0), 3.5)) - room

    def bell(self, room):
        hx, _, hz = ROTOR_HUB
        return np.maximum(np.hypot(self.g.p[0] - hx, self.g.p[2] - hz) - 8.0 - room, 8.0 - self.g.p[1])


CHEEK = [(-19, 19.0), (-15, 20.6), (-9, 21.4), (-0.5, 21.9), (-2.5, 24.2), (-2.5, 27.6), (-10, 28.7), (-30, 28.4), (-49, 26.6), (-57, 22.0), (-54, 19.0)]
FLANK = [(16, -9.3), (12, -13.0), (7, -17.6), (-20, -17.8), (-46, -17.0), (-52, -13.0), (-52, -9.3)]
SHOULDER = [(30, -6.1), (28.5, 2.5), (30, 10.6), (60, 10.6), (62, 5.0), (49, 1.0), (47, -6.1)]
LEAF_REAR, LEAF_FRONT, SILL = -6.0, 10.4, FLOOR - 0.28


def plates(m):
    """The second stage: shells over the cheeks, over the flanks behind the openings and, as eaves, over the openings; the leaves that shut those
    to the shoulders are door()'s."""
    parts = []
    add = parts.append
    k = Shells(-19.5, 30.5)
    k.add(k.around(CHEEK), 1.75, 0.85)
    k.add(k.around(FLANK), 1.75, 0.85, less=(k.hips(0.9), k.lobes(0.7)))
    k.add(k.around(SHOULDER), 1.85, 0.85, less=(k.bell(0.9),))
    k.meshes(m, add, "plates", (5200, 0, 1500))
    spots = [(20.4, -24), (20.2, -48), (25.6, -42), (27.3, -13), (23.2, -7), (-10.8, 6), (-10.8, -45), (-16.2, 0), (-16.0, -40), (-4.6, 39), (8.8, 38), (8.8, 54), (2.4, 38)]
    add(k.pegs("plate_pegs", spots, m["iron"], 0.48, 0.5))
    for ob in parts:
        lean(ob)
    return parts


def door(m, stage, s):
    """What shuts the opening on side s: hides and a sheet in the first stage, a leaf to the shoulders in the second, one to the lintel with a
    slit to look through in the third. The leaves turn on the hoop behind and are latched to the flange ahead."""
    parts = []
    add = parts.append
    if stage == "scrap":
        curtain(m, add, s)
    else:
        heavy_ = stage == "heavy"
        k = Shells(-8.2, 12.6, 0.27)
        top = 8.7 if heavy_ else 1.7
        shape = [(LEAF_REAR, SILL), (LEAF_FRONT, SILL), (LEAF_FRONT, min(top, 4.6)), (8.9, min(top + 0.5, 7.9)), (5.4, top), (-2.4, top), (-5.2, min(top, 6.4)), (LEAF_REAR, min(top - 0.6, 4.0))]
        low, thick = (1.8, 1.25) if heavy_ else (1.8, 0.85)
        slit = np.maximum(k.through([(-3.4, 3.0), (8.0, 3.0), (8.2, 4.5), (-3.4, 4.5)]), -s * k.g.p[0]) if heavy_ else None
        k.add(k.through(shape), low, thick, s=s, pad=0.35, slit=slit)
        k.meshes(m, add, f"leaf{s}", (1700, 420, 420) if heavy_ else (1300, 0, 420), both=True)
        lift = low + thick
        for i, y in enumerate((-5.9, -0.6, 6.0) if heavy_ else (-5.9, -0.6)):
            a = side(angle_for(-1.0, y), s)
            path = [on(z, a, lift + h) for z, h in ((2.2, 0.0), (-3.9, 0.0), (-4.8, 0.42), (-6.0, 0.42), (-6.9, 0.0))]      # over the leaf's rim
            add(sweep(f"hinge_strap{i}", path, [(-0.65, -0.14), (0.65, -0.14), (0.65, 0.24), (-0.65, 0.24)], m["iron"], up=CORE.normal(-2.0, a), edge=0.05))
            add(pegs(f"hinge_bolts{i}", [(z, a, lift + 0.2) for z in (-3.2, -0.8, 1.4)], m["steel"], 0.36, 0.3))
            p = Vector(on(-7.1, a, lift - 0.2))
            add(fc.rod(f"hinge_pin{i}", tuple(p - Vector((0, 1.1, 0))), tuple(p + Vector((0, 1.1, 0))), 0.5, m["steel"], 8))
        a = side(angle_for(9.5, -2.6), s)
        add(CORE.stringer("latch", m["iron"], a, 8.0, 12.2, 1.0, 0.62, lift, 1.4, 0.06))
        p, n = Vector(on(8.7, a, lift + 0.4)), CORE.normal(8.7, a)
        add(pipe("latch_ring", [tuple(p + n * 0.1 + Vector((0, 0.5, 0))), tuple(p + n * 0.8 + Vector((0, 0.2, 0))), tuple(p + n * 0.9 + Vector((0, -1.4, 0))), tuple(p + n * 0.2 + Vector((0, -1.5, 0)))], 0.2, m["steel"], bend=0.4, sides=5, steps=1))
    for ob in parts:
        lean(ob)
    return parts


HEAVY_CHEEK = [(-19, 19.0), (-15, 20.6), (-9, 21.4), (0, 21.9), (-2, 24.2), (-2, 27.9), (-10, 29.0), (-32, 28.9), (-56, 27.0), (-68, 22.0), (-64, 19.0)]
HEAVY_FLANK = [(18, -9.3), (12, -13.0), (7, -17.6), (-20, -17.8), (-52, -17.0), (-62, -13.0), (-62, -9.3)]
NECK = [(26, -17.2), (30, -25.2), (4, -25.2), (4, -17.2)]
ARCH = [(27, -6.1), (26, 2.5), (27, 10.6), (115, 10.6), (115, 5.6), (66, 5.4), (50, 1.0), (47, -6.1)]
BROW = [(4, 22.6), (4, 24.0), (14, 25.2), (30, 26.3), (46, 27.0), (62, 27.6), (74, 27.4), (83, 26.8), (90, 26.6), (115, 26.6), (115, 20.4), (60, 20.8), (30, 21.7)]


def heavy(m):
    """The third stage: a second brow over the sockets, shells over the cheeks, down the flanks and the neck, an arch before the mast from eave to
    eave, sheets over the temples; every shell's rim bound in cast iron. The openings' leaves are door()'s; the spine carries nothing."""
    parts = []
    add = parts.append
    k = Shells(-30.0, 31.5)
    k.add(k.around(HEAVY_CHEEK), 1.8, 1.4, 0.7, 0.5)
    k.add(k.around(HEAVY_FLANK), 1.8, 1.4, 0.7, 0.5, less=(k.hips(0.9), k.lobes(0.7)))
    k.add(k.around(NECK), 1.5, 1.3, 0.7, 0.4, less=(k.hips(0.9), k.lobes(0.7)))
    k.add(k.around(ARCH), 2.2, 1.4, 0.7, 0.5, less=(k.bell(0.9),))
    # Over the neck's collar and the rods that leave it.
    k.add(np.maximum(np.abs(k.g.p[2] + 26.4) - 2.1, k.f.within(-30, 210)), 2.0, 1.2, 0.6, 0.4)
    # The brow: its edge over the sockets a bar of cast iron.
    k.add(k.around(BROW), 2.3, 1.5, 0.7, 0.3, pad=0)
    edge = [(a, z) for a, z in BROW[1:9]]
    edge += [(180 - a, z) for a, z in edge[::-1][1:]]
    path = [on(z - 0.5, a, 3.05) for a, z in densely(edge, 4.0)]
    n = len(path) - 1
    k.put("frames", k.g.beads([(path, [0.75 + 0.5 * math.sin(math.pi * i / n) ** 0.5 for i in range(n + 1)], False)]))
    k.meshes(m, add, "heavy", (7000, 1300, 1900))
    spots = [(20.6, -25), (20.6, -55), (25.8, -47), (27.4, -15), (23.4, -9), (-11.0, 6), (-11.0, -52), (-16.0, -1), (-16.0, -45), (-4.4, 38), (8.6, 36), (8.6, 62), (2.0, 36),
             (-23.6, 11), (-23.6, 23)] + [(22.6 - 0.4 * math.sin(math.radians(a)), a) for a in (16, 42, 68)]
    add(k.pegs("heavy_pegs", spots, m["iron"], 0.6, 0.6))
    # Hammered sheets where the temples have hides.
    for i, a in enumerate((33, 147)):
        ob = CORE.skin(f"temple_sheet{i}", m["sheet"], 16.2, 21.5, a - 25, a + 25, 0.45, 2.1, 1.2, 7.0, edge=0.08)
        add(crumple(ob, 0.28, 2.0, 4.0 + i))
        add(pegs(f"temple_pegs{i}", [(z, a + e, 2.05) for z in (17.0, 20.7) for e in (-20, 0, 20)], m["steel"], 0.4, 0.4))
    for ob in parts:
        lean(ob)
    return parts


# --- scrap: hides and hammered sheets --------------------------------------------------------------------------------------------------------------

def hide_over(m, add, name, s, z0, z1, low, high, lift, seed, nz=18, na=7):
    """A whole hide pegged over the body's side s from z0 to z1 between two angles, its edges as an animal leaves them: drawn in along the
    flanks, a leg out at each corner; a little loose."""
    rng = random.Random(seed)
    rows, places = [], []
    wavy = [[noise.noise(Vector((k * 1.1, seed, e))) * 0.1 for e in (0.4, 6.4)] for k in range(nz + 1)]
    for j in range(nz + 1):
        t = j / nz
        waist = 0.2 * math.sin(math.pi * t) ** 2 - 0.10 * max(0.0, min(1.0, (abs(t - 0.5) - 0.30) / 0.1))
        b0, b1 = waist + wavy[j][0] + rng.uniform(-0.012, 0.012), waist * 0.7 + wavy[j][1] + rng.uniform(-0.012, 0.012)
        row = []
        places.append([])
        for i in range(na + 1):
            u = i / na
            a = low + (high - low) * (b0 + (1 - b0 - b1) * u)
            z = z0 + (z1 - z0) * t + 0.55 * noise.noise(Vector((u * 3 + seed, t * 2, 1.7)))
            loose = 0.45 * noise.noise(Vector((u * 2.6, t * 4.2 + seed, 5.1))) + 0.3 * (1 - u) ** 3
            row.append(on(z, side(a, s), lift + max(-0.15, loose)))
            places[-1].append((z, side(a, s)))
        rows.append(row)
    add(grid(name, rows, m["hide"], 0.24, outward=(0, 0, (z0 + z1) / 2), even=False))
    held = [(j, i, i + (1 if i == 0 else -1)) for j in (1, nz - 1) for i in (0, na)] + [(nz // 2, na, na - 1)]
    add(bolts(f"{name}_pegs", [(along(rows[j][i], rows[j][k], 0.6), CORE.normal(*places[j][i])) for j, i, k in held], m["iron"], 0.5, 0.5))


def saddle(m, add, lift=1.65, seed=3, nz=16, na=34):
    """The largest hide, thrown over the cabin's roof ahead of the mast: a flap over each opening's lintel, a leg out at each corner."""
    hx, _, hz = ROTOR_HUB
    room = 9.4                                  # its rear edge goes round the mast's foot
    rows, places = [], []
    for j in range(nz + 1):
        t = j / nz
        corner = max(0.0, min(1.0, (abs(t - 0.5) - 0.32) / 0.12))
        low = [25 + 8 * math.sin(math.pi * t) ** 2 - 6 * corner + 5 * noise.noise(Vector((t * 7, e, 1.3))) for e in (0.4, 6.4)]
        rows.append([])
        places.append([])
        for i in range(na + 1):
            u = i / na
            a = low[0] + (180 - low[1] - low[0]) * u
            x = abs(on(0, a, lift)[0] - hx)
            back = hz + math.sqrt(room ** 2 - x ** 2) if x < room else hz - 2.4 * min(1.0, (x - room) / 1.6)
            front = 10.5 + 0.5 * noise.noise(Vector((u * 6, seed, 4.2)))
            z = back + (front - back) * t + 0.35 * noise.noise(Vector((u * 7 + seed, t * 2, 1.7))) * (1 - t)
            loose = 0.4 * noise.noise(Vector((u * 7, t * 3.6 + seed, 5.1))) + 0.3 * (2 * abs(u - 0.5)) ** 8
            rows[-1].append(on(z, a, lift + max(-0.1, loose)))
            places[-1].append((z, a))
    add(grid("saddle", rows, m["hide"], 0.24, outward=(0, 0, 2), even=False))
    held = [(j, i, k) for j in (1, nz - 1) for i, k in ((0, 1), (na, na - 1), (na // 4 + 1, na // 4 + 2), (na - na // 4 - 1, na - na // 4 - 2))]
    add(bolts("saddle_pegs", [(along(rows[j][i], rows[j][k], 0.6), CORE.normal(*places[j][i])) for j, i, k in held], m["iron"], 0.5, 0.5))


def sheet_over(m, add, name, s, z0, z1, a0, a1, lift, seed, skew=0.0):
    """A hammered sheet bolted on along its edges, a corner bent up; skew: how far (units) its upper edge is moved along the body."""
    rng = random.Random(seed)
    rows = []
    n = 6
    for j in range(n + 1):
        t = j / n
        row = []
        for i in range(n + 1):
            u = i / n
            up = 0.9 * max(0.0, t + u - 1.55) ** 1.2 * 2
            row.append(on(z0 + (z1 - z0) * t + skew * (u - 0.5), side(a0 + (a1 - a0) * u, s), lift + 0.2 * noise.noise(Vector((u * 2.4 + seed, t * 2.4, 0.3))) + up))
        rows.append(row)
    add(grid(name, rows, m["sheet"], 0.3, outward=(0, 0, (z0 + z1) / 2)))
    spots = [(z0 + (z1 - z0) * t + skew * (u - 0.5), side(a0 + (a1 - a0) * u, s), lift + 0.05) for t, u in ((0.08, 0.1), (0.08, 0.9), (0.5, 0.07), (0.92, 0.1), (0.5, 0.93), (0.08, 0.5))]
    add(pegs(f"{name}_pegs", spots, m["steel"], 0.4, 0.4))


def scrap(m):
    """The first stage: a hide thrown over the cabin's roof, another behind an opening, and hammered sheets where a shot goes through first:
    behind the other opening, over a lintel, on a cheek. What hangs in the openings is door()'s."""
    parts = []
    add = parts.append
    saddle(m, add)
    hide_over(m, add, "hide_neck", -1, -18.0, -8.9, -44, 14, 1.35, 8, 12)
    sheet_over(m, add, "sheet_neck", 1, -16.2, -9.1, -36, 6, 1.45, 5, 1.2)
    sheet_over(m, add, "sheet_lintel", -1, -4.6, 5.0, 29, 49, 2.25, 6, -0.8)
    sheet_over(m, add, "sheet_cheek", -1, 16.3, 23.8, -38, -3, 1.5, 7, 0.9)
    for ob in parts:
        lean(ob)
    return parts


def curtain(m, add, s):
    """In the opening on side s: a hide let down from the lintel over its rear half on the left, its front half on the right, and a sheet
    standing on the sill over the other."""
    rng = random.Random(40 + s)
    z0, z1 = (-5.2, 1.6) if s > 0 else (3.6, 9.6)
    rows = []
    n = 9
    for j in range(n + 1):
        t = j / n
        row = []
        for i in range(8):
            u = i / 7
            y1 = -6.4 + 1.3 * noise.noise(Vector((u * 2.3, s * 3.0, 2.0))) + 0.9 * math.sin(math.pi * u) ** 2
            y = 7.4 + (y1 - 7.4) * t
            z = z0 + (z1 - z0) * (0.5 + (u - 0.5) * (1 - 0.13 * math.sin(math.pi * t))) + 0.25 * noise.noise(Vector((t * 4, u * 2, s)))
            fold = 0.42 * math.sin(u * 13 + 2.0 * t) * t + 0.35 * noise.noise(Vector((u * 3, t * 3, 7.0 + s)))
            row.append((s * (outside(z, min(y, 6.6)) + 1.75 + fold + 0.35 * t), y, z))
        rows.append(row)
    add(grid(f"curtain{s}", rows, m["hide"], 0.22, outward=(0, 0, 2), even=False))
    for i, u in enumerate((0.06, 0.36, 0.66, 0.94)):
        z = z0 + (z1 - z0) * u
        add(sweep(f"curtain_tie{i}", [(s * (outside(z, 6.6) + 1.7 + 0.42 * math.cos(math.tau * q / 6)), 7.1 + 0.8 * math.sin(math.tau * q / 6), z) for q in range(6)], [(-0.1, -0.2), (0.1, -0.2), (0.1, 0.2), (-0.1, 0.2)], m["rope"], closed=True, up=(0, 0, 1)))
    # The sheet on the sill, hammered over the crust's lip.
    a, b = (3.0, 10.2) if s > 0 else (-5.9, 2.2)
    rows = []
    for j in range(7):
        t = j / 6
        z = a + (b - a) * t
        top = -2.0 + 0.5 * math.sin(t * 5 + s)
        rows.append([(s * (outside(z, y) + 1.7 + 0.2 * noise.noise(Vector((t * 3, y * 0.6, 3.0 + s)))), y, z) for y in (SILL + (top - SILL) * i / 5 for i in range(6))])
    add(grid(f"sill_sheet{s}", rows, m["sheet"], 0.32, outward=(0, 0, 2)))
    rim = [rows[j][-1] for j in range(7)]
    add(pipe(f"sill_rim{s}", rim, 0.32, m["sheet"], bend=0.5, sides=6, steps=1))
    for i, z in enumerate((a + 1.0, b - 1.0)):
        for y in (-6.6, -3.2):
            add(bolts(f"sill_bolts{i}{y}", [((s * (outside(z, y) + 1.75), y, z), (s, 0.15 * (y + 1), 0))], m["steel"], 0.4, 0.4))
