"""What is fitted to the Skull: the door guns' stands, the cargo net and the three stages of its armour (build.py makes the rest). Armour is laid
on the body as its skin is (sheet.py), over the sheets, irons and hoops that are there (skin.ground): it neither sinks into them nor hangs
over them. What closes an opening is a mesh of its own, left and right: a door gun's gunner sits in it instead."""
import math
import random

import numpy as np
from mathutils import Vector, noise

from common.blendkit import box, hull, vary
from common.formkit import _ring_solid, grid, pipe, revolve, sweep
from vehicles.skull import skin
from vehicles.skull.form import CORE, FILLER, FLOOR, SOCKET, STEP_TOP, along, angle_for, doorway, loop, mirrored, on
from vehicles.skull.iron import strip
from vehicles.skull.sheet import band, grain, lean, rivets, rod, smooth

GUN = (21.3, -4.0, 3.0)                         # the left gun's foot (Skull.cs)
GUNNER = (9.0, FLOOR, 1.5)                      # its gunner's seat point: the hips 1.5 further out, 4.5 over the floor


def corners(a, b):
    """The lower and the upper corner of the box between two points."""
    return tuple(min(p, q) for p, q in zip(a, b)), tuple(max(p, q) for p, q in zip(a, b))


# --- the door guns ------------------------------------------------------------------------------------------------------------------------------

def gun(m, s):
    """A door gun's place on side s: a post on a foot plate that lies on the step's cleats, bolted down through them and clamped over the step's edge, out
    far enough that the longest gun's grips come before the gunner; a bent sheet along the step's front edge, lower than any gun's swing: wind
    and shots from ahead stay off the gunner's legs; the gunner's stool inside the opening, boards for their feet, a box of rounds."""
    parts = []
    add = parts.append
    rng = random.Random(30 + s)
    gx, gy, gz = GUN
    deck = STEP_TOP + 0.16
    plan = [(17.0, gz - 2.2), (17.7, gz - 2.9), (22.4, gz - 2.9), (23.1, gz - 2.2), (23.1, gz + 2.2), (22.4, gz + 2.9), (17.7, gz + 2.9), (17.0, gz + 2.2)]
    foot = deck + 0.36
    add(hull("stand_foot", [(s * x, y, z) for x, z in plan for y in (deck - 0.04, foot)], m["iron"], 0.0))
    add(revolve("stand_post", (s * gx, 0, gz), (0, 1, 0), [(foot - 0.05, 1.05), (gy - 0.95, 0.9), (gy - 0.55, 1.5), (gy - 0.5, 2.3), (gy, 2.3)], m["steel"], 12))
    for a in range(4):      # webs between the post and its foot
        u, v = ((1, 0), (0, 1), (-1, 0), (0, -1))[a]
        far = 1.7 if u == 1 else 2.6
        add(hull(f"stand_web{a}", [(s * (gx + u * r + v * w), y, gz + v * r + u * w) for r, y in ((0.7, foot - 0.02), (far, foot - 0.02), (far, foot + 0.3), (0.7, foot + 2.5)) for w in (-0.16, 0.16)], m["iron"], 0.0))
    heads = [((s * x, foot, gz + z), (0, 1, 0)) for x in (17.75, 22.3) for z in (-2.15, 2.15)] + [((s * 17.75, foot, gz), (0, 1, 0))]
    heads += [((s * (gx + 1.85 * math.sin(math.tau * (k + 0.5) / 6)), gy - 0.02, gz + 1.85 * math.cos(math.tau * (k + 0.5) / 6)), (0, 1, 0)) for k in range(6)]
    add(rivets("stand_bolts", heads, m["rivet"], 0.36, 0.3, 6, 0.85))
    for z in (gz - 1.3, gz + 1.3):      # hooked over the step's folded edge
        for tag, x0, x1, y0, y1 in (("", 22.5, 23.75, foot, foot + 0.25), ("_leg", 23.45, 23.75, -9.5, foot), ("_hook", 22.7, 23.75, -9.75, -9.5)):
            add(box(f"clamp{tag}{z}", *corners((s * x0, y0, z - 0.5), (s * x1, y1, z + 0.5)), m["iron"], 0.0))
    # The sheet before their legs, on two feet of angle iron.
    way = [(12.9, 9.1), (16.6, 9.1), (20.2, 9.1), (21.1, 8.8), (22.6, 7.2), (22.9, 6.4), (22.9, 5.4)]
    tops = [-4.7 - 1.0 * max(0.0, (14.4 - x) / 1.5) - 1.1 * max(0.0, (6.4 - z) / 1.0) for x, z in way]
    middle = Vector((17.0 * s, 0, 1.0))
    outs = [(Vector((s * x, 0, z)) - middle).normalized() for x, z in way]
    lines = [[(s * x + o.x * h, y, z + o.z * h) for (x, z), y, o in zip(way, ys, outs)] for h, ys in ((0.16, [deck - 0.05] * len(way)), (0.16, tops), (-0.16, tops), (-0.16, [deck - 0.05] * len(way)))]
    add(_ring_solid("legs_sheet", lines + lines[:1], m["taupe" if s > 0 else "blue"], False, 0))
    add(pipe("legs_rim", [(s * x, y, z) for (x, z), y in zip(way, tops)], 0.27, m["iron"], bend=0.4, sides=5, steps=1))
    for x in (14.6, 19.4):
        add(box(f"legs_foot{x}", *corners((s * (x - 0.5), deck - 0.03, 7.4), (s * (x + 0.5), deck + 0.25, 8.92)), m["iron"], 0.0))
        add(box(f"legs_angle{x}", *corners((s * (x - 0.44), deck, 8.66), (s * (x + 0.44), deck + 2.0, 8.95)), m["iron"], 0.0))
    add(rivets("legs_bolts", [((s * x, deck + 0.25, 8.0), (0, 1, 0)) for x in (14.6, 19.4)] + [((s * x, deck + 1.5, 8.66), (0, 0, -1)) for x in (14.6, 19.4)]
               + [((s * x, deck + 1.5, 9.26), (0, 0, 1)) for x in (14.6, 19.4)], m["rivet"], 0.3, 0.22))
    # Boards under the gunner's feet, level with the cabin's.
    for k in range(3):
        x = 12.5 + 1.36 * k
        plank = box(f"foot_board{k}", *corners((s * x, STEP_TOP - 0.1, -1.7 + rng.uniform(-0.3, 0.3)), (s * (x + 1.25), FLOOR - rng.uniform(0, 0.06), 4.9 + rng.uniform(-0.3, 0.3))), m["timber"], 0.0)
        vary(grain(plank, (0, 0, 1)), rng, (0.75, 1.0))
        add(plank)
    stool(m, add, s)
    chest(m, add, "rounds", (s * 13.7, STEP_TOP, -5.0), (s * 17.3, STEP_TOP + 2.9, -2.3), rng)
    for ob in parts:
        lean(ob)
    return parts


def stool(m, add, s):
    """The gunner's seat: a foot on the cabin's floor, a pan with hide on it, a low back."""
    x, y, z = GUNNER[0] + 1.5, GUNNER[1], GUNNER[2]
    top = y + 4.5
    add(revolve("seat_foot", (s * x, y - 0.05, z), (0, 1, 0), [(0, 1.9), (0.35, 1.9), (0.5, 0.75), (2.9, 0.75), (3.0, 1.5), (3.2, 1.5)], m["iron"], 10))
    add(box("seat_pan", *corners((s * (x - 2.35), top - 1.45, z - 2.3), (s * (x + 2.2), top - 0.8, z + 2.3)), m["steel"], 0.15))
    add(box("cushion_gunner", *corners((s * (x - 2.1), top - 0.85, z - 2.1), (s * (x + 2.05), top, z + 2.1)), m["hide"], 0.35))
    add(hull("seat_back", [(s * (x - 2.35 - 0.16 * yy - e), top - 0.9 + yy, z + w * k) for k in (-1, 1) for yy, w in ((0.0, 2.1), (4.0, 1.9), (5.0, 1.2)) for e in (0, 0.45)], m["iron"], 0.1))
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


def full(t):
    """How high a sack stands over its seam at the share t of the way out to it."""
    return max(0.0, 1 - t ** 3) ** 0.45


def sack(name, c, r, turn, mat, seed):
    """A full sack lying down: high in its middle, thin along the seam, whose corners stand out."""
    rows = []
    k, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for t, up in ((0.8, -0.75), (1.0, -0.05), (0.96, 0.32), (0.84, 0.6), (0.55, 0.9), (0.02, 1.0)):
        row = []
        for i in range(12):
            a = math.tau * (i + 0.5) / 12
            u, v = (math.copysign(abs(w) ** 0.55, w) for w in (math.cos(a), math.sin(a)))
            u, v = u * r[0] * t, v * r[2] * t
            p = Vector((c[0] + u * k - v * n, c[1], c[2] + u * n + v * k))
            p.y += r[1] * up * (1 + 0.16 * noise.noise(Vector((p.x * 0.6, seed, p.z * 0.6)))) + 0.12 * noise.noise(Vector((p.x, seed + 3, p.z)))
            row.append(tuple(p))
        rows.append(row)
    return grid(name, rows, mat, closed=True, outward=tuple(c))


def heap(x, z):
    """How high the load stands at a place."""
    y = FLOOR
    for lo, hi in CHESTS:
        if lo[0] - 0.25 < x < hi[0] + 0.25 and lo[2] - 0.25 < z < hi[2] + 0.25:
            y = max(y, hi[1])
    for c, r, turn in SACKS:
        k, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        u, v = ((x - c[0]) * k + (z - c[2]) * n) / r[0], ((z - c[2]) * k - (x - c[0]) * n) / r[2]
        t = (abs(u) ** 3.6 + abs(v) ** 3.6) ** (1 / 3.6)
        if t < 1:
            y = max(y, c[1] + r[1] * (full(t) + 0.1))
    a, b, r = ROLL
    if a[0] < x < b[0]:
        off = abs(z - a[2] - (b[2] - a[2]) * (x - a[0]) / (b[0] - a[0]))
        if off < r:
            y = max(y, a[1] + math.sqrt((r + 0.05) ** 2 - off ** 2))
    return y


def cargo(m):
    """The cargo net: three chests, sacks laid on them crosswise and a rolled hide, all of it under one net made fast to rings in the floor."""
    parts = []
    add = parts.append
    rng = random.Random(17)
    for i, (a, b) in enumerate(CHESTS):
        chest(m, add, f"chest{i}", a, b, rng)
    for i, (c, r, turn) in enumerate(SACKS):
        ob = sack(f"sack{i}", c, r, turn, m["sack"], i * 7.3)
        vary(ob, rng, (0.82, 1.0))
        add(ob)
    a, b, r = ROLL
    add(revolve("roll", a, tuple(Vector(b) - Vector(a)), [(0, 0.1), (0.02, 0.45), (-0.12, 0.5), (-0.1, 0.8), (0.05, 0.85), (0.05, 1.0), (0.2, r), (5.5, r + 0.05), (5.65, 0.9), (5.68, 0.1)], m["hide"], 10))
    for t in (0.2, 0.75):
        p = along(a, b, t)
        ring = [math.tau * k / 8 for k in range(8)]
        add(band(f"roll_tie{t}", [[(p[0] + e * 0.22, p[1] + (r + h) * math.sin(q), p[2] + (r + h) * math.cos(q)) for q in ring] for e, h in ((-1, 0), (-1, 0.16), (1, 0.16), (1, 0))],
                 [(0, math.sin(q), math.cos(q)) for q in ring], m["rope"], closed=True))
    net(m, add)
    for ob in parts:
        lean(ob)
    return parts


def net(m, add):
    """Ropes laid slantwise both ways over the load, taut from height to height, down to the floor, and the rope round its foot."""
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
                x = way * (z - 5.4) + 2.0 * (k - 5)
                if within(x, z):
                    here.append((x, heap(x, z) + 0.14, z))
                elif here:
                    runs, here = runs + [here], []
            for line in runs + [here]:
                if len(line) > 7:
                    add(cord(f"mesh{n}", taut([(line[0][0], FLOOR + 0.15, line[0][2])] + line + [(line[-1][0], FLOOR + 0.15, line[-1][2])]), 0.13, m["rope"]))
                    n += 1
    add(pipe("net_foot", [(x, FLOOR + 0.22, z) for x, z in foot + foot[:1]], 0.24, m["rope"], bend=0.6, sides=5, steps=1))
    for i, (x, z) in enumerate(((-7.4, 1.6), (-7.4, 8.8), (6.7, 1.2), (6.7, 5.6), (-2.2, -0.7), (3.2, -0.7), (0.4, 9.4))):
        add(pipe(f"ring{i}", [(x - 0.55, FLOOR - 0.05, z), (x - 0.4, FLOOR + 0.75, z), (x + 0.4, FLOOR + 0.75, z), (x + 0.55, FLOOR - 0.05, z)], 0.16, m["iron"], bend=0.4, sides=4, steps=1))


def cord(name, points, radius, mat):
    """A thin rope through points in one upright plane, three-sided, a bend at each."""
    p = [Vector(q) for q in points]
    across = Vector((p[-1].z - p[0].z, 0, p[0].x - p[-1].x)).normalized()
    rows = [[], [], []]
    for i, q in enumerate(p):
        t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        up = across.cross(t)
        up = up if up.y > 0 or abs(up.y) < 1e-3 else -up
        for row, a in zip(rows, (90, 210, 330)):
            row.append(tuple(q + across * (radius * math.cos(math.radians(a))) + up * (radius * math.sin(math.radians(a)))))
    return _ring_solid(name, rows + rows[:1], mat, False, 0)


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

# Outlines on the left side, (angle, z): 0 the flank's middle, 90 the top, -90 the belly. mirrored() for the right one.
CHEEK = [(-60, 14.9), (-16, 14.9), (-16, 20.4), (-4.5, 22.8), (-4.5, 30.1), (-60, 30.1)]
FLANK = [(-46, -18.8), (12, -18.8), (12, -6.5), (-46, -6.5)]
EAVE = [(39.5, -0.2), (39.5, 6.2), (31, 9.6), (31, 11.9), (70, 11.9), (70, 4.6), (60, 2.8), (48, 0.8)]
CROWN = [(60, 14.9), (120, 14.9), (120, 20.6), (60, 20.6)]
FULL_CHEEK = [(-66, 14.9), (3, 14.9), (3, 21.4), (-4.5, 23.0), (-4.5, 30.1), (-66, 30.1)]
INNER_FLANK = [(-37, -17.2), (4, -17.2), (4, -8.1), (-37, -8.1)]
RIDGE = [(71.5, 6.1), (108.5, 6.1), (108.5, 11.9), (71.5, 11.9)]
TEMPLE_LID = [(6, 14.9), (59, 14.9), (59, 20.9), (50, 21.9), (6, 22.3)]
TEMPLE_SLIT = [(28, 17.3), (37, 17.3), (37, 21.0), (28, 21.0)]
EYE_SLIT = [(17, 29.35), (47, 29.25), (46, 30.2), (18, 30.3)]
NECK = [(-50, -26.8), (56, -26.8), (56, -22.9), (-50, -22.9)]


def second_brow(a0, a1):
    """The outline of a plate on the brow between two angles: a little behind its edge, a little ahead of the edge it is bolted along."""
    turns = np.linspace(a0, a1, max(3, round(abs(a1 - a0) / 9)))
    front, back = ([(float(a), float(np.interp(a, *zip(*way))) + by) for a in turns] for way, by in ((skin.BROW, -0.5), (skin.BACK, 0.2)))
    return front + back[::-1]


def lay_scrap(m, k):
    """The first stage: what was at hand, bolted over what is hit first, no two pieces alike and gaps between them: on the right a sheet over the
    cheek and the temple's foot, one over the door's eave, one on the flank; on the left the cheek, two on the flank, the eave; one over the front
    seats."""
    def piece(name, s, way, mat, seed, bent=None, ribs=(), **kw):
        """bent: (angle, z, reach, height) of a corner that stands up; ribs: beads across it."""
        def stand(a, z):
            return bent[3] * smooth(1 - np.hypot((a - (bent[0] if s > 0 else 180 - bent[0])) * 0.2, z - bent[1]) / bent[2])
        def turned(points):
            return points if s > 0 else mirrored(points)
        k.lay(name, turned(way), m[mat], seed=seed, stand=stand if bent else None, beads=[(*turned([(a0, z0), (a1, z1)]), 1.5, 0.38) for a0, z0, a1, z1 in ribs],
              **{**dict(thick=0.42, over="laps", ramp=1.8, round_=0.6, dent=0.2, waver=0.09, cut=False, held=(0.32, 0.22, 3.1)), **kw})
    piece("cheek_right", -1, [(-50, 15.1), (3, 14.8), (5, 21.4), (-7, 24.6), (-46, 25.2)], "sheet", 60, bent=(-7, 24.6, 3.0, 0.8))
    piece("eave_right", -1, [(41, 1.4), (37, 10.9), (65, 11.8), (69, 5.6), (57, 2.6)], "taupe", 61, ribs=[(43, z, 62, z + 0.3) for z in (4.2, 6.2, 8.2, 10.2)])
    piece("flank_right", -1, [(-40, -18.2), (5, -17.2), (10, -7.6), (-12, -6.9), (-37, -9.4)], "sheet", 62, bent=(-37, -9.4, 3.0, 0.7))
    piece("cheek_left", 1, [(-57, 21.8), (-20, 20.8), (-5, 23.8), (-3, 29.4), (-36, 29.9), (-60, 28.0)], "sheet", 63)
    piece("flank_left_low", 1, [(-47, -17.2), (-15, -18.5), (-9, -9.4), (-44, -7.0)], "iron", 64)
    piece("flank_left", 1, [(-21, -14.4), (9, -15.2), (12, -6.9), (-18, -7.4)], "ochre", 65, ribs=[(-17, z, 7, z - 0.4) for z in (-9.2, -11.2, -13.2)])
    piece("eave_left", 1, [(43, 3.2), (40, 11.3), (63, 11.6), (68, 6.0), (58, 3.0)], "sheet", 66, bent=(68, 6.0, 3.0, 0.7))
    piece("crown", 1, [(64, 15.1), (112, 16.2), (116, 20.3), (73, 20.8)], "sheet", 67, bent=(116, 20.3, 3.2, 0.9))


def lay_plates(m, k):
    """The second stage: one kind of plate, fitted and bent to the body, each side like the other: over the cheeks, the flanks behind the openings,
    the openings' eaves and the front seats."""
    fitted = dict(thick=0.55, stand=0.25, over="laps", stiff=True, skirt=True, ramp=3.0, round_=1.0, dent=0.03, waver=0.02, cut=False, step=3.0, held=(0.34, 0.22, 3.3))
    for s in (1, -1):
        for name, way in (("cheek", CHEEK), ("flank", FLANK), ("eave", EAVE)):
            k.lay(f"{name}{s}", way if s > 0 else mirrored(way), m["armour"], seed=70 + s, **fitted)
    k.lay("crown", CROWN, m["armour"], seed=73, **fitted)


def lay_heavy(m, k):
    """The third stage: slabs all round: lids with slits set into the sockets' irons under the brow and over the temples, a second brow on the first,
    the cheeks, the flanks and the neck, an arch before the mast from eave to eave. Returns the slits' ways."""
    slab = dict(thick=0.95, stand=0.3, over="laps", stiff=True, skirt=True, ramp=3.0, round_=1.1, dent=0.04, waver=0.02, step=3.2, held=(0.46, 0.3, 4.3))
    bent = {**slab, "stiff": False, "skirt": False, "stand": None, "thick": 0.7, "held": (0.34, 0.22, 2.6)}
    filler = [(FILLER[1] + 10.5 * math.cos(t), FILLER[0] + 2.15 * math.sin(t)) for t in (math.tau * q / 12 for q in range(12))]
    slits = []
    for s in (1, -1):
        def way(points):
            return points if s > 0 else mirrored(points)
        k.lay(f"cheek{s}", way(FULL_CHEEK), m["slab"], seed=80 + s, cut=[filler] if s > 0 else False, **slab)
        k.lay(f"flank{s}", way(FLANK), m["slab"], seed=82 + s, cut=False, **slab)
        k.lay(f"inner_flank{s}", way(INNER_FLANK), m["slab"], seed=84 + s, cut=False, **{**slab, "stand": 0.0, "thick": 0.6})
        k.lay(f"neck{s}", way(NECK), m["slab"], seed=86 + s, cut=False, **slab)
        k.lay(f"eave{s}", way(EAVE), m["slab"], seed=88 + s, cut=False, **{**slab, "stand": 0.0, "thick": 0.75})     # low: a harpoon's grips swing before it
        k.lay(f"temple{s}", way(TEMPLE_LID), m["slab"], seed=90 + s, cut=[way(TEMPLE_SLIT)], **slab)
        # The lids lie on the irons and under the brow, not on it.
        k.lay(f"eye{s}", k.grown(way(loop(SOCKET)), 0.45), m["slab"], seed=92 + s, cut=[way(EYE_SLIT)], **{**bent, "over": k.under("brow", way(loop(SOCKET)))})
        k.lay(f"brow{s}", second_brow(5, 61) if s > 0 else second_brow(119, 175), m["slab"], seed=94 + s, cut=False, **{**bent, "stand": 0.35, "skirt": True, "thick": 0.8})
        slits += [way(TEMPLE_SLIT), way(EYE_SLIT)]
    k.lay("crown", CROWN, m["slab"], seed=96, cut=False, **slab)
    k.lay("ridge", RIDGE, m["slab"], seed=97, cut=False, **slab)
    k.lay("brow0", second_brow(63, 117), m["slab"], seed=98, cut=False, **{**bent, "stand": 0.35, "skirt": True, "thick": 0.8})
    return slits


def framed(m, add, k, name, slit, deep):
    """A slit's edge: a flat iron round it, deep into it."""
    for ob in k.flat(name, slit, m["iron"], 0.5, 0.22, jamb=deep, step=2.4, stiff=0, sink=0.1):
        add(ob)


LAID = {"scrap": lay_scrap, "plates": lay_plates, "heavy": lay_heavy}


def armour(m, stage):
    """What a stage puts on the body; what shuts its openings is door()'s."""
    parts = []
    k, n = skin.ground(m)
    slits = LAID[stage](m, k)
    parts += k.made(m["rivet"], first=n)
    for i, slit in enumerate(slits or ()):
        framed(m, parts.append, k, f"slit{i}", slit, 1.0)
    for ob in parts:
        lean(ob)
    return parts


def door(m, stage, s):
    """What shuts the opening on side s: a hide and a sheet, a leaf to the shoulders, or a whole one."""
    parts = []
    k, _ = skin.ground(m)
    LAID[stage](m, k)
    if stage == "scrap":
        curtain(m, parts.append, k, s)
    else:
        leaf(m, parts.append, k, s, stage == "heavy")
    for ob in parts:
        lean(ob)
    return parts


def curtain(m, add, k, s):
    """Over the opening's rear half on the left, its front half on the right, a hide let down from under a flat iron along the lintel; over the other
    half a sheet that stands on the step, bolted to the door's iron."""
    rng = random.Random(40 + s)
    z0, z1 = (-5.4, 1.8) if s > 0 else (3.2, 9.9)

    def outer(y, z, h):
        """The point h over the irons at a height, spanning the opening."""
        a = angle_for(z, y) if s > 0 else 180 - angle_for(z, y)
        return on(z, a, max(1.7, float(k.top([(a, z)])[0])) + h)
    rows, n = [], 9
    for j in range(n + 1):
        t = j / n
        row = []
        for i in range(8):
            u = i / 7
            y1 = -6.2 + 1.3 * noise.noise(Vector((u * 2.3, s * 3.0, 2.0))) + 0.9 * math.sin(math.pi * u) ** 2
            y = 8.5 + (y1 - 8.5) * t
            z = z0 + (z1 - z0) * (0.5 + (u - 0.5) * (1 - 0.13 * math.sin(math.pi * t))) + 0.25 * noise.noise(Vector((t * 4, u * 2, s)))
            fold = 0.42 * math.sin(u * 13 + 2.0 * t) * t + 0.35 * noise.noise(Vector((u * 3, t * 3, 7.0 + s))) * min(1.0, 3 * t)
            row.append(outer(y, z, 0.15 + max(0.0, fold + 0.3 * t)))
        rows.append(row)
    add(grid("curtain", rows, m["hide"], 0.22, outward=(0, 0, 2), even=False))
    # The flat iron it hangs from.
    zs = [z0 - 0.3 + (z1 - z0 + 0.6) * i / 5 for i in range(6)]
    normals = [CORE.normal(z, angle_for(z, 8.0) if s > 0 else 180 - angle_for(z, 8.0)) for z in zs]
    add(strip("curtain_iron", [outer(8.0, z, 0.42) for z in zs], normals, [(0.8, 0.25)] * 6, m["iron"]))
    add(rivets("curtain_bolts", [(tuple(Vector(outer(8.0, z, 0.67))), w) for z, w in list(zip(zs, normals))[::2] + [(zs[-1], normals[-1])]], m["rivet"], 0.28, 0.2))
    # The sheet on the step.
    first = len(k.sheets)
    way = [(-37, 2.4), (-13, 2.8), (-10, 6.0), (-16, 10.1), (-37, 10.1)] if s > 0 else [(-37, -5.7), (-11, -5.7), (-15, -1.0), (-12, 2.4), (-37, 2.7)]
    k.lay("sill_sheet", way if s > 0 else mirrored(way), m["sheet"], thick=0.42, over="laps", ramp=1.8, round_=0.6, dent=0.2, waver=0.09, cut=False, held=(0.32, 0.22, 3.1), seed=110 + s, inside=m["sheet"],
          stiff=True)
    for ob in k.made(m["rivet"], first=first):
        add(ob)


def leaf(m, add, k, s, tall):
    """A leaf on the door's iron: to the shoulders, or (tall) to the lintel with a slit to look through; it turns on straps behind and is latched
    ahead."""
    n = len(k.sheets)
    way = [(a, z) for a, z in doorway(1) if a > -34] if tall else [(2, -5.0), (2, 9.4)]
    way = k.grown([(-34, -5.0)] + way + [(-34, 9.4)], 0.65)
    slit = [(7.5, -3.4), (14.5, -3.4), (14.5, 7.8), (7.5, 7.8)]
    face = dict(thick=0.9, stand=0.2, held=(0.4, 0.26, 3.4)) if tall else dict(thick=0.5, stand=0.1, held=(0.32, 0.2, 3.2))
    k.lay("leaf", way if s > 0 else mirrored(way), m["slab" if tall else "armour"], over="laps", stiff=True, skirt=True, round_=0.9, dent=0.04, waver=0.02, step=3.0, seed=100 + s,
          cut=[slit if s > 0 else mirrored(slit)] if tall else False, inside=m["inner"], **face)
    for ob in k.made(m["rivet"], first=n):
        add(ob)
    if tall:
        framed(m, add, k, "slit", slit if s > 0 else mirrored(slit), 1.1)
    for i, a in enumerate((-24, 0, 24) if tall else (-24, -6)):
        hinge(m, add, k, i, a if s > 0 else 180 - a, 1.3 if tall else 1.0)
    # The latch: a flat bar in two keepers, pushed over the door's iron, a ring to pull it by.
    a = -9 if s > 0 else 189
    lift = float(k.top([(a, 6.0)])[0])
    add(strip("latch", [on(z, a, lift + 0.12) for z in (5.6, 7.5, 9.5, 11.2)], [CORE.normal(z, a) for z in (5.6, 7.5, 9.5, 11.2)], [(0.8, 0.3)] * 4, m["steel"]))
    for z in (6.4, 9.2):
        add(strip(f"keeper{z}", [on(z, a + e * 5.2, lift + (0.0 if abs(e) == 1 else 0.4)) for e in (-1, -0.45, 0.45, 1)], [CORE.normal(z, a)] * 4, [(0.6, 0.18)] * 4, m["iron"], lies=True))
    p, w = Vector(on(7.8, a, lift + 0.4)), CORE.normal(7.8, a)
    add(pipe("latch_ring", [tuple(p + w * u + Vector((0, y, 0))) for u, y in ((0.0, 0.3), (0.5, 0.1), (0.6, -1.3), (0.1, -1.4))], 0.17, m["steel"], bend=0.35, sides=5, steps=1))


def hinge(m, add, k, i, a, wide):
    """A strap hinge at the angle a: one flat along the leaf, one on what lies behind it, a pin between them."""
    lift = float(k.top([(a, z) for z in (-4.6, -2.0, 1.0)]).max()) + 0.02
    back = float(k.top([(a, z) for z in (-7.4, -8.4, -9.4)]).max()) + 0.02
    pin = -6.35
    high = max(lift, back) - 0.05
    for name, way in (("strap", [(2.4, lift), (-1.2, lift), (-5.0, lift), (pin, high)]), ("lug", [(pin, high), (pin - 1.0, back), (-8.4, back), (-9.6, back)])):
        add(strip(f"hinge_{name}{i}", [on(z, a, h) for z, h in way], [CORE.normal(z, a) for z, _ in way], [(wide, 0.26)] * 4, m["iron"], lies=True))
    half = math.degrees(0.75 * wide / 13)
    add(rod(f"hinge_pin{i}", on(pin, a - half, high + 0.15), on(pin, a + half, high + 0.15), 0.36, m["steel"], 7))
    add(rivets(f"hinge_bolts{i}", [(on(z, a, h + 0.26), CORE.normal(z, a)) for z, h in ((1.6, lift), (-1.4, lift), (-4.2, lift), (-8.8, back))], m["rivet"], 0.28, 0.18))
