"""What the Skull's smith forged, not beat: the tail with the guard round its rotor, the four legs, the steps (build.py puts them on the body;
the measures are in form.py)."""
import math

import numpy as np
from mathutils import Vector

from common.blendkit import box, hull
from common.formkit import _ring_solid, pipe, revolve
from vehicles.skull.form import CORE, FEET, FRONT, GROUND_Y, REAR, RING, RING_R, STEP_TOP, on
from vehicles.skull.sheet import band, curve, rivets, rounded, sideways, taper, thinned


def strip(name, points, outs, sizes, mat, lies=False):
    """A flat iron bent along game points: outs the way its face looks at each, sizes its (width, thickness) at each. Its back is on the points
    (lies: on something, so that nobody sees it)."""
    p = [Vector(q) for q in points]
    n = len(p)
    rows, looks = [[], [], [], []], []
    for i in range(n):
        t = (p[min(i + 1, n - 1)] - p[max(i - 1, 0)]).normalized()
        o = Vector(outs[i])
        o = (o - t * o.dot(t)).normalized()
        c = t.cross(o)
        w, h = sizes[i]
        for row, (x, y) in zip(rows, ((-w / 2, 0), (-w / 2, h), (w / 2, h), (w / 2, 0))):
            row.append(tuple(p[i] + c * x + o * y))
        looks.append(o)
    return band(name, rows, looks, mat) if lies else _ring_solid(name, rows + rows[:1], mat, False, 0)


# --- the tail ---------------------------------------------------------------------------------------------------------------------------------

# The line of the tail (y, z), toward its end.
LINE = [(2.0, -20.0), (2.2, -28.0), (3.3, -37.5), (5.2, -47.0), (7.7, -56.5), (10.2, -65.5), (12.2, -74.0), (13.4, -82.0), (14.2, -90.0)]
# The spacers: z, how far they reach; where the three rods run through them, in shares of that: across, up. The plate the rods end in.
SPACERS = ((-34.2, 4.55), (-41.4, 4.0), (-49.0, 3.5), (-57.0, 3.05), (-65.4, 2.65))
RODS = ((0.0, 1.22), (1.12, -0.42), (-1.12, -0.42))
LAST = -74.4


def line(z):
    """The tail's middle at z and the way it runs there, toward its end."""
    i = next(k for k in range(1, len(LINE) - 2) if LINE[k + 1][1] <= z)
    lo, hi = 0.0, 1.0
    p = LINE[i - 1:i + 3]

    def pos(u):
        return tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * u + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * u * u
                            + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * u ** 3) for c in (0, 1))

    for _ in range(24):
        u = (lo + hi) / 2
        lo, hi = (u, hi) if pos(u)[1] > z else (lo, u)
    a, b = pos(u - 0.02), pos(u + 0.02)
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    return (0.0, pos(u)[0], z), (0.0, (b[0] - a[0]) / n, (b[1] - a[1]) / n)


def off(z, a=0.0, b=0.0, x=0.0):
    """The point a along the tail from z, b over its middle, x across."""
    c, w = line(z)
    return (x, c[1] + w[1] * a - w[2] * b, c[2] + w[2] * a + w[1] * b)


def spacer(name, z, eyes, r, hole, web, thick, mat):
    """A plate square to the tail at z: three corners rounded by r about the rods' places eyes [(across, up)], a round hole in it, its sides drawn in
    until no more than web is left between them and that."""
    eyes = eyes[::-1]       # the way round that angles go
    way = []
    for i, (x, y) in enumerate(eyes):
        u, v = eyes[(i + 1) % 3]
        a0 = math.atan2(y - eyes[i - 1][1], x - eyes[i - 1][0]) - math.pi / 2
        a1 = math.atan2(v - y, u - x) - math.pi / 2
        turn = (a1 - a0) % math.tau
        way += [(x + r * math.cos(a0 + turn * k / 3), y + r * math.sin(a0 + turn * k / 3)) for k in range(4)]
        side = [((x + (u - x) * t + r * math.cos(a1)), (y + (v - y) * t + r * math.sin(a1))) for t in (1 / 3, 1 / 2, 2 / 3)]
        draw = min(1.0, (hole + web) / math.hypot(*side[1]))
        way += [(p * draw, q * draw) for p, q in (side[0], side[2])]
    rows = [[], [], [], []]
    for x, y in way:
        far = hole / math.hypot(x, y)
        for row, (k, t) in zip(rows, ((1, -thick / 2), (1, thick / 2), (far, thick / 2), (far, -thick / 2))):
            row.append(off(z, t, y * k, x * k))
    return _ring_solid(name, rows + rows[:1], mat, True, 0)


def tail(m, add):
    """Three rods from the neck to a plate, held apart by spacers, thin ties across each bay; the tail rotor's shaft through the middle; the gears
    and the guard at its end."""
    ends = [(0.0, 2.7), (2.5, -1.0), (-2.5, -1.0)]
    eyes = {z: [(x * r, y * r) for x, y in RODS] for z, r in SPACERS}
    for z, r in SPACERS:
        add(spacer(f"spacer{z}", z, eyes[z], 0.28 * r + 0.1, 0.62 * r, 0.16 * r + 0.15, 0.4, m["iron"]))
        # The shaft's bearing on a flat across the hole.
        c, w = line(z)
        add(hull(f"bearing_bar{z}", [off(z, t, v, u) for t in (0.1, 0.5) for u in (-0.45, 0.45) for v in (-0.75 * r, 0.80 * r)], m["iron"], 0.0))
        add(revolve(f"bearing{z}", off(z, -0.55), w, [(0, 0.95), (1.2, 0.95)], m["steel"], 9))
    add(spacer("tail_plate", LAST, ends, 0.95, 0.75, 1.1, 0.5, m["iron"]))
    root = [on(-28.4, a, h) for a, h in ((90, 0.2), (-22, 0.4), (202, 0.4))]
    nuts = []
    for j in range(3):
        q = [root[j]] + [off(z, 0, eyes[z][j][1], eyes[z][j][0]) for z, _ in SPACERS] + [off(LAST, 1.0, ends[j][1], ends[j][0])]
        add(pipe(f"rod{j}", q, 0.42, m["steel"], bend=0.8, sides=7, steps=1))
        for (z, r), p in zip(SPACERS + ((LAST, 0),), q[1:]):
            _, w = line(z)
            nuts += [(tuple(p[k] + w[k] * s * 0.2 for k in range(3)), tuple(s * q for q in w)) for s in ((-1, 1) if z != LAST else (-1,))]
        add(revolve(f"rod_foot{j}", tuple(np.array(q[0]) + (np.array(q[1]) - np.array(q[0])) * -0.02), tuple(Vector(q[1]) - Vector(q[0])), [(0, 1.0), (0.7, 1.0), (0.75, 0.68), (1.7, 0.68)], m["iron"], 8))
    add(rivets("rod_nuts", nuts, m["iron"], 0.66, 0.42, 6, 0.95))
    # A thin tie across each bay, one a side.
    zs = [z for z, _ in SPACERS] + [LAST]
    at = {**eyes, LAST: ends}
    for i in range(len(zs) - 1):
        for j, k in ((0, 1), (2, 0), (1, 2)):
            j, k = (j, k) if i % 2 else (k, j)
            a, b = at[zs[i]][j], at[zs[i + 1]][k]
            add(pipe(f"tie{i}{j}{k}", [off(zs[i], 0.1, a[1], a[0]), off(zs[i + 1], -0.1, b[1], b[0])], 0.15, m["steel"], sides=4))
    add(pipe("shaft", [off(z) for z in (-28.0, -36, -44, -52, -60, -68, LAST)], 0.5, m["steel"], bend=2, sides=8, steps=1))
    guard(m, add)


def guard(m, add):
    """The tube to the gears, the gears, and the flat iron bent round under and behind the rotor on two stays: it keeps people out of it and takes
    the ground's knocks."""
    cx, cy, cz = RING
    hub = (-1.5, cy, cz)
    add(taper("tail_tube", off(LAST, -0.2, 0, -0.6), (-1.5, cy, cz + 0.8), 0.95, 0.85, m["iron"], 9))
    add(revolve("gears", (hub[0] - 1.6, hub[1], hub[2]), (1, 0, 0), [(0, 1.1), (0.2, 1.7), (1.2, 2.0), (2.0, 2.0), (2.2, 1.4), (2.6, 1.1), (2.65, 0.7), (4.4, 0.7)], m["iron"], 12))
    turned = [math.radians(a) for a in range(-13, 209, 9)]
    way = [(0.0, cy - RING_R * math.sin(a), cz + RING_R * math.cos(a)) for a in turned]
    add(strip("guard", way, [(0, -math.sin(a), math.cos(a)) for a in turned], [(2.2 - 0.5 * k / len(turned), 0.4) for k in range(len(turned))], m["iron"]))
    for a in (96, 176):
        a = math.radians(a)
        end = (-0.3, cy - (RING_R + 0.1) * math.sin(a), cz + (RING_R + 0.1) * math.cos(a))
        start = (-1.7, cy - 1.7 * math.sin(a), cz + 1.7 * math.cos(a))
        add(pipe(f"stay{a}", [start, end], 0.3, m["steel"], sides=6))
        add(rivets(f"stay_nut{a}", [(tuple(end[k] + (0, -math.sin(a), math.cos(a))[k] * 0.3 for k in range(3)), (0, -math.sin(a), math.cos(a)))], m["iron"], 0.55, 0.35, 6, 0.9))


# --- the legs ---------------------------------------------------------------------------------------------------------------------------------

def foot(name, at, m, add):
    """A round plate on a ball."""
    add(revolve(name, at, (0, 1, 0), [(0, 2.2), (0.42, 2.2), (0.55, 2.0), (0.62, 1.1), (1.15, 0.75)], m["iron"], 14))
    add(revolve(f"{name}_ball", (at[0], at[1] + 0.85, at[2]), (0, 1, 0), [(0, 0.55), (0.3, 0.82), (0.75, 0.84), (1.2, 0.4)], m["steel"], 9))


def leg(m, add, i, s):
    """The front (i 0) or the rear leg on side s: a pack of three flat springs clamped on the hoop, the longest swept out to the foot, and a thin
    tie from there to the belly, which keeps the foot from spreading."""
    z = (FRONT, REAR)[i][0]
    q = [(on(z, a, 1.95), CORE.normal(z, a)) for a in ((14, 6, -2, -10) if i == 0 else (22, 14, 5, -5))]
    p = [Vector((s * a[0], a[1], a[2])) for a, _ in q]
    n = [Vector((s * b[0], b[1], b[2])) for _, b in q]
    fx, fz = FEET[i]
    end = Vector((s * fx, GROUND_Y + 1.7, fz))
    hip = p[-1]
    d = end - hip
    rest = [hip + Vector((d.x * u, d.y * v, d.z * w)) for u, v, w in ((0.05, 0.27, 0.10), (0.20, 0.52, 0.30), (0.50, 0.79, 0.62), (1.0, 1.0, 1.0))]
    way = [Vector(c) for c in curve([tuple(c) for c in p + rest], 3)]
    outs = []
    for k in range(len(way)):
        t = (way[min(k + 1, len(way) - 1)] - way[max(k - 1, 0)]).normalized()
        o = n[0].lerp(Vector((s, 0.45, 0)), k / len(way))
        outs.append((o - t * o.dot(t)).normalized())
    lengths = [0.0]
    for a, b in zip(way, way[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    total = lengths[-1]
    for j, (upto, w0, w1, t0, t1) in enumerate(((1.0, 2.4, 1.3, 0.72, 0.62), (0.64, 2.3, 1.7, 0.45, 0.32), (0.42, 2.2, 1.8, 0.45, 0.32))):
        k1 = max(k for k in range(len(way)) if lengths[k] <= upto * total + 1e-6)
        lift = (0, 0.72, 1.18)[j]
        some = thinned(way[:k1 + 1])
        add(strip(f"leaf{i}{s}{j}", [tuple(way[k] + outs[k] * lift) for k in some], [outs[k] for k in some],
                  [(w0 + (w1 - w0) * lengths[k] / lengths[k1], t0 + (t1 - t0) * lengths[k] / lengths[k1]) for k in some], m["steel" if j == 0 else "iron"], lies=j > 0))
    for k in (1, 7):
        t = (way[k + 1] - way[k - 1]).normalized()
        c = t.cross(outs[k])
        w = [way[k] + outs[k] * h + c * x + t * v for h in (-0.5, 1.84) for x in (-1.5, 1.5) for v in (-0.5, 0.5)]
        add(hull(f"clamp{i}{s}{k}", [tuple(v) for v in w], m["iron"], 0.0))
        add(rivets(f"clamp_nuts{i}{s}{k}", [(tuple(way[k] + outs[k] * 1.84 + c * x), tuple(outs[k])) for x in (-0.75, 0.75)], m["rivet"], 0.45, 0.35, 6, 0.9))
    b = on(z, -66, 1.5)
    add(pipe(f"tie_leg{i}{s}", [(s * b[0], b[1], b[2]), tuple(end + Vector((-s * 0.7, 0.9, 0)))], 0.24, m["steel"], sides=6))
    foot(f"foot{i}{s}", (s * fx, GROUND_Y, fz), m, add)


def legs(m, add):
    for i in range(2):
        for s in (-1, 1):
            leg(m, add, i, s)


# --- the steps --------------------------------------------------------------------------------------------------------------------------------

def steps(m, add):
    """A tread of plate under each way in on two arms from the belly, its edges folded down, strips across it to stand on: what a door gun
    stands on too."""
    for s in (-1, 1):
        plan = rounded(np.array([(11.0, -5.6), (22.2, -5.6), (23.4, -4.4), (23.4, 7.4), (21.4, 9.8), (11.0, 9.8)]), 0.5)
        rim = [(s * x, z) for x, z in plan]
        top = STEP_TOP
        add(hull(f"tread{s}", [(x, y, z) for x, z in rim for y in (top - 0.42, top)], m["tread"], 0.0))
        # The folded edge.
        inner = plan - sideways(plan) * 0.42
        outer_ = [k for k in range(len(plan)) if plan[k][0] > 11.2]
        for k, q in zip(outer_, outer_[1:]):
            deep = [1.7 - 0.9 * max(0.0, (plan[j][0] - 12) / 12) for j in (k, q)]
            add(hull(f"fold{s}{k}", [(s * p[j][0], y, p[j][1]) for p in (plan, inner) for j, d in zip((k, q), deep) for y in (top - 0.42, top - d)], m["tread"], 0.0))
        for x in (14.2, 17.4, 20.6):
            add(box(f"cleat{s}{x}", (min(s * x, s * (x + 0.7)), top - 0.05, -4.4), (max(s * x, s * (x + 0.7)), top + 0.16, 8.4), m["iron"], 0.0))
        for z in (-3.6, 7.6):
            add(hull(f"step_arm{s}{z}", [(s * x, y, z + v) for x, y in ((8.6, -11.2), (10.6, -8.9), (22.6, -8.85), (22.6, -9.7)) for v in (-0.45, 0.45)], m["iron"], 0.0))
