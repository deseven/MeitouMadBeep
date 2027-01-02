"""Builds the Blade in Blender (headless): a long thin-walled drop the Ancients poured in one piece, nose down, with a hollow for two riders and a thick
arm across it (cast.py), and what people of today put on it: axles hung on iron bands, seats of slats and hide, a lamp on each end of the arm, a deck
of boards on the tail's ring, and the kits and the scrap armour strapped to it (fit.py); what drives it is in drive.py.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/blade/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_blade_body.mesh; the suspensions at the wheels' rest height, axles (the stock one) and axles_lifted (the off-road one, which the lifted
one hangs lower); what hangs a motor on its axle, motor_front and motor_rear (each round the motor's mount), and what closes an axle without one,
cover_front and cover_rear (at the stock suspension's height); what holds a battery down and leads its current (each round the middle of its underside),
held_medium and held_light in the big one's place, held_second in the small one's, and the wedges beside a light one in the big one's; the kits of the deck,
seats (the bench), cargo (the trunk) and turret (the gun's column); armour_scrap; and madbeep_blade_body.material, which all of them use. --picture draws the
vehicle from above for its window, --icons the kits' icons.

The game's space: 10 units a metre, +x left, y up, z forward, the origin in the middle of the physics box; the ground at rest at y -6.3. What the
code shares with it (src/MadBeep/Vehicles/Blade.cs) is in the constants marked "Blade.cs".
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, B, picture, reset, steering_wheel, write_tiled_materials  # noqa: E402
from kits import relickit as wk  # noqa: E402
from kits.relickit import Frame, finish, graft, lamp, materials, reseed  # noqa: E402
from poses.riders import wheel  # noqa: E402
from vehicles.blade import cast as bc  # noqa: E402
from vehicles.blade import drive  # noqa: E402
from vehicles.blade import fit  # noqa: E402
from vehicles.blade.cast import ARM, ARM_Y, ARM_Z, V, ramp  # noqa: E402
from vehicles.blade.fit import SIDES, belt, girth, on_flank, ray_y, round_hull  # noqa: E402

FRONT_X, REAR_X, FRONT_Z, REAR_Z, HUB = 10.4, 10.0, 16.9, -13.8, -3.0          # Blade.cs: the wheels at rest
SEATS, SEAT_Y, SEAT_Z = (-3.05, 3.05), -5.6, 4.8                              # Blade.cs: the seats' points, the driver at -x
LAMP = (8.95, 9.35, 4.4)                                                      # Blade.cs: the left one, the other its mirror image
DECK = 0.75                                                                   # Blade.cs: the boards' top on the tail's ring
BENCH = ((-3.1, -1.75, -18.1), (3.1, -1.75, -18.1))                             # Blade.cs: the bench's seats' points
GUN = (0, DECK + 8.3, -18)                                                     # Blade.cs: the gun's foot
SHOE = -1.95                                                                  # the underside of the blocks the springs are bolted to
PACK = 3.45                                                                   # how far out the front ones are, either side of the motor
LIFT, LONG = 1.0, 0.8                                                         # Blade.cs: how much lower the off-road axles hang, and the lifted ones still


# --- the castings ------------------------------------------------------------------------------------------------------------------------------

def drop(m):
    d = bc.Drop(toe=2.35)
    seed = 77

    ob = wk._poured("drop", d, d.lo, d.hi, TRIS["drop"], lambda P, tri: [m["cast"]] * len(tri), cell=0.21, seed=seed, relief=0.25, tops=[d.hi[1]], shapes=[d.skin])
    slow, small = wk._waves(41, 14), wk._waves(42, 4.0)

    def tone(P, N, names):
        up, spots = np.clip(N[:, 1], 0, 1), 0.5 + 0.35 * slow(P) + 0.15 * small(P)
        k = 0.90 + 0.20 * up * np.clip(spots, 0, 1.2) + 0.10 * spots
        k *= 1 - 0.34 * ramp(P[:, 1] - d.of(P[:, 2])[1], 0.1, -1.4)                              # the belly under the shell's edge
        core = ramp(np.min([np.abs(b(P)) for b in d.bites], 0), 0.30, 0.05)                             # where it is chipped
        inside = ramp(d.skin(P), -0.35, -1.3) * (np.minimum(d.hollow(P), d.plan(P, bc.BAY)) < 0.4)
        k *= 1 - 0.66 * inside
        brown = np.clip(d.damp(P) * (0.30 + 1.1 * spots) + 0.25 * spots * (1 - up), 0, 1)
        return k[:, None] * (1 + (np.array((0.70, 0.58, 0.485)) - 1) * brown[:, None]) * (1 + (np.array((0.70, 0.56, 0.45)) - 1) * core[:, None])
    return d, bc.shaded(ob, tone)


def lips(m, d):
    """What must be true of line on the casting: the roll along the shell's lower edge, broken off where it is chipped; the rings of the holes in the bed's
    walls, of the towing eye and of the empty seat."""
    x = wk.Mould("lips")
    path, runs = edge(d), [[]]
    for p in path:
        if not_chipped(d, p):
            runs[-1].append(p)
        elif runs[-1]:
            runs.append([])
    for run in runs:
        if len(run) > 2:
            rings, _ = wk._sweep(run, [0.40] * len(run), 6, up=(0, 1, 0))
            x.loft(rings, m["cast"], tones=[wk._off(0.07) for _ in rings], side=[1.2, 1.2, 0.8, 0.5, 0.6, 0.95])
    top = lambda q: V((q[0], float(ray_y(d, q[0], q[1])), q[1]))
    e = top(bc.EYE[:2])
    n = (top((0, bc.EYE[1] - 1.6)) - top((0, bc.EYE[1] + 1.6))).cross(V((1, 0, 0))).normalized()
    n = n if n.y > 0 else -n
    r = bc.EYE[2]
    ring(x, e, n, [(-2.2, r * 0.96), (-0.2, r * 0.94), (0.16, r * 0.98), (0.34, r + 0.12), (0.38, r + 0.36), (0.26, r + 0.60), (-0.10, r + 0.74), (-0.7, r + 0.76)], m["cast"], 20, (False, False), tones=[0.25, 0.5, 0.95, 1.2, 1.2, 1.0, 0.6, 0.45], wrap=False)
    z0, w, h = bc.SEAT
    rings, up = [], V((0, 1, 0))
    for sx, a0 in ((1, 0), (-1, math.pi)):
        for a in (a0 + math.pi * i / 6 for i in range(7)):
            o = V((math.sin(a), 0, math.cos(a)))
            p = top((sx * (w - h) + (h + 0.16) * o.x, z0 + (h + 0.16) * o.z)) + up * 0.06
            rings.append([p + (o * math.cos(t) + up * math.sin(t)) * 0.21 for t in (math.tau * (k + 0.5) / 6 for k in range(6))])
    x.loft(rings + rings[:1], m["cast"], caps=(False, False), side=[1.1, 1.2, 1.1, 0.6, 0.5, 0.7])
    for u in (-1.7, 1.7):                                                               # and the stubs of the bolts that held it
        x.turned(top((u, z0)) - V((0, 0.55, 0)), (0, 1, 0.3), [(-0.1, 0.24), (0.26, 0.24), (0.34, 0.12)], m["iron"], 7, (False, True), tones=[0.5, 1.1, 1.3])
    y = wk.Mould("rims")
    for s in SIDES:
        for z, r in bc.HOLES:
            q, axis = on_flank(d, s, bc.HOLES_Y, z)
            ring(y, q, axis, [(-0.8, r * 0.98), (0.0, r * 0.92), (0.22, r * 1.0), (0.30, r + 0.14), (0.20, r + 0.34), (-0.3, r + 0.42)], m["cast"], 12, (False, False), tones=[0.25, 0.5, 0.75, 0.9, 0.8, 0.5], wrap=False)
    return [x.done(), bc.shaded(y.done(), lambda P, N, names: 1 + (np.array((0.72, 0.56, 0.44)) - 1) * np.clip(d.damp(P) * (0.75 + 0.5 * wk._waves(43, 1.6)(P)), 0, 1)[:, None])]


def ring(x, at, axis, *shape, **k):
    """A turned ring without a bottom, its faces out of its metal: loft knows a solid's outside by its volume, which such a ring hasn't got."""
    n = len(x.faces)
    x.turned(at, axis, *shape, **k)
    a, b, c = (x.points[i] for i in x.faces[n][0][:3])                                        # on its inner wall, which looks at the axis
    w = V(axis).normalized()
    if (b - a).cross(c - b).dot(a - V(at) - w * (a - V(at)).dot(w)) > 0:
        x.faces[n:] = [(ids[::-1], mat, uvs and uvs[::-1], tones[::-1], *rest) for ids, mat, uvs, tones, *rest in x.faces[n:]]


def not_chipped(d, p):
    return min(float(b(np.array([tuple(p)]))[0]) for b in d.bites) > 0.15


def edge(d):
    """The shell's lower edge from the front axle's arch back round the tail to the other side of it."""
    def out(cx, cz, a):
        ts = np.arange(9.8, 0.5, -0.02)
        P = np.stack([cx + ts * math.cos(a), np.zeros(len(ts)), cz + ts * math.sin(a)], 1)
        P[:, 1] = d.of(P[:, 2])[1] + 0.85
        hit = np.nonzero(d.out(P) < 0)[0]
        p = P[hit[0]] if len(hit) else P[-1]
        return V((p[0], float(d.of(p[2])[1]) + 0.36, p[2]))
    a0 = bc.ARCH[1] - bc.ARCH[2] - 0.1
    flank = [out(0, z, 0) for z in np.linspace(a0, -16, 31)]
    tail = [out(0, -16, -a) for a in np.linspace(0, math.pi, 13)[1:-1]]
    over = lambda run: [V((-p.x, p.y, p.z)) for p in run[::-1]]
    return flank + tail + over(flank)


def caps(m):
    return [bc.cap(f"cap{s}", m, s) for s in SIDES]


# --- today's work ------------------------------------------------------------------------------------------------------------------------------

def seats(m):
    """Two seats of slats on iron rails, a hide over each, their backs lashed to the arm."""
    x = wk.Mould("seats")
    for i, sx in enumerate(SEATS):
        p = lambda u, v, w: V((sx + u, SEAT_Y + v, SEAT_Z + w))
        x.soft = False
        for s in SIDES:
            x.bar(p(s * 1.95, 3.55, -1.1), p(s * 1.95, 3.55, 5.3), 0.28, 0.42, m["raw"], tones=[0.7, 1.0])
            x.bar(p(s * 1.95, 3.5, -1.28), p(s * 1.95, 10.3, -1.75), 0.30, 0.34, m["raw"], up=(0, 0, 1), tones=[0.7, 1.1])
            for w in (-0.9, 4.9):
                x.bar(p(s * 1.95, 2.45, w), p(s * 1.95, 3.5, w), 0.3, 0.3, m["raw"], up=(0, 0, 1), tones=[0.6, 0.8])
        for j in range(4):
            c, w = p(wk.RNG.uniform(-0.12, 0.12), 3.77, -0.15 + 1.5 * j), 5.3 * wk._off(0.04)
            x.box(Frame(c, "+y", (0, 0, 1)), w, 1.28, 0.34, m["wood"], 0.07, tone=wk._off(0.12))
        for j in range(3):
            v = 5.5 + 1.95 * j
            c = p(wk.RNG.uniform(-0.12, 0.12), v, -1.08 - 0.07 * (v - 3.5))
            x.box(Frame(c, (0, 0.07, 1), (0, 1, 0)), 5.2 * wk._off(0.05), 1.35, 0.32, m["wood"], 0.07, tone=wk._off(0.12))
        x.soft = True
        up, fwd = V((0, 1, 0)), V((0, 0, 1))
        st = [(p(0, 2.7, 5.55), fwd), (p(0, 4.0, 5.2), up * 0.7 + fwd * 0.7), (p(0, 4.13, 3.4), up), (p(0, 4.13, 1.0), up), (p(0, 4.7, -0.55), up * 0.6 + fwd * 0.8), (p(0, 7.6, -0.98), fwd),
              (p(0, 10.2, -1.15), fwd * 0.8 + up * 0.6), (p(0, 10.6, -1.7), up)]
        wk._sheet(x, st, 2.15, m["hide"], V((1, 0, 0)), 0.26, 6, 0.5, seed=3 + i)
    x.soft = False
    for j, (u, w) in enumerate(((-4.3, 2.5), (-1.7, 2.6), (1.05, 2.7), (3.9, 2.8))):          # boards for their feet
        x.box(Frame((u, bc.HOLLOW["floor"] - 0.27, 9.2 + 0.15 * (j % 2)), "+y", (0, 0, 1)), w, 8.2, 0.36, m["wood"], 0.06, tone=wk._off(0.14))
    return [x.done()]


def helm(m):
    """The steering wheel where the driver's hands are, its column out of the deck's underside."""
    parts, x, at = [], wk.Mould("helm"), (SEATS[0], SEAT_Y, SEAT_Z)
    steering_wheel(parts.append, at, 2.0, 0.32, m["leather"], m["iron"], SEAT_Z + 7.6, column_radius=0.42, spokes=3, spoke_mat=m["iron"])
    hub, normal, _ = wheel(at, 2.0)
    x.turned(hub, normal, [(-0.34, 0.45), (0.22, 0.56), (0.34, 0.34)], m["raw"], 8, tones=[0.8, 1.1, 1.2])
    return parts + [x.done()]


def winding(m):
    """The old winding's two loops, either side of the batteries."""
    x = wk.Mould("winding")
    coil = dict(m)["copper"]
    n = 6
    for s in SIDES:
        path = [(bc.WINDOW["z"] + a * 3.55, bc.WINDOW["y"] + 0.15 + b * 2.2) for a, b in rounded(1.0, 1.0, 0.42, 3)]
        rings, tones = [], []
        cz, cy = bc.WINDOW["z"], bc.WINDOW["y"] + 0.15
        for i, (z, y) in enumerate(path + path[:1]):
            q = (z - cz) / 3.55, (y - cy) / 2.2
            k = math.hypot(z - cz, y - cy)
            o = V((0, (y - cy) / k, (z - cz) / k)) if abs(q[0]) > 0.62 and abs(q[1]) > 0.62 else V((0, math.copysign(1, q[1]), 0)) if abs(q[1]) > abs(q[0]) else V((0, 0, math.copysign(1, q[0])))
            at, ring = V((s * 5.48, y, z)), []
            for j in range(2 * n + 1):                  # the strands' crests and the gaps between them, over its back
                u = -1 + j / n
                ring.append(at + V((s * -0.52 * u, 0, 0)) + o * (0.62 * (1 - abs(u) ** 3) + (0.0 if j % 2 else -0.10) + 0.35))
            ring += [at + V((s * -0.45, 0, 0)) - o * 0.55, at + V((s * 0.45, 0, 0)) - o * 0.55]
            rings.append(ring)
            tones.append(1.0 if q[1] > 0 else 0.7)
        hue = [wk.RNG.choice((0.7, 0.85, 1.0, 1.15, 1.35)) for _ in range(n)]
        x.loft(rings, coil, caps=(False, False), tones=tones, side=[wk._t(hue[min(j // 2, n - 1)], 0.1) if j % 2 else wk._t(0.45, 0.7) for j in range(2 * n + 1)] + [wk._t(0.35, 0.9)] * 2)
    return [x.done()]


def rounded(w, h, r, steps):
    """A rounded rectangle of half sizes w and h, corners cut at the share r of them, as points in order round it."""
    out = []
    for cx, cy, a0 in ((w - r * w, h - r * h, 0), (-w + r * w, h - r * h, 90), (-w + r * w, -h + r * h, 180), (w - r * w, -h + r * h, 270)):
        out += [(cx + r * w * math.cos(math.radians(a0 + 90 * i / steps)), cy + r * h * math.sin(math.radians(a0 + 90 * i / steps))) for i in range(steps + 1)]
    return out


def deck(m):
    """Boards on the ledge of the tail's ring, one short, and four iron rings in them to lash a load to."""
    x, z = wk.Mould("deck"), -9.7
    x.soft = False
    while z > -19.6:
        w = wk.RNG.uniform(1.45, 1.85)
        half = np.interp(z - w / 2, (-20.2, -19.0, -17.0, -13.0, -9.0), (2.4, 3.9, 4.75, 5.3, 5.4))
        c = V((wk.RNG.uniform(-0.1, 0.1), DECK - 0.55, z - w / 2))
        x.box(Frame(c, "+y", (0, 0, 1)), 2 * half - 0.1, w - 0.12, 0.55 * wk._off(0.1), m["wood"], 0.09, tone=wk._off(0.16))
        z -= w
    for s in SIDES:
        for u, z, lie in ((4.35, -10.1, -1), (2.6, -18.8, 1)):
            x.soft = False
            x.box(Frame((s * u, DECK - 0.12, z), "+y", (0, 0, 1)), 0.66, 1.0, 0.22, m["raw"], 0.04, tone=1.05)
            x.soft = True
            x.pipe([(s * u, DECK, z - 0.2), (s * u, DECK + 0.32, z - 0.13), (s * u, DECK + 0.32, z + 0.13), (s * u, DECK, z + 0.2)], 0.08, m["iron"], 5)
            way, r = V((0.25 * s, -0.30, lie)).normalized(), 0.46                                 # lying back on the boards
            hub, across = V((s * u, DECK + 0.20, z)) + way * (r - 0.08), V((1, 0, -0.25 * s * lie)).normalized()
            spokes = [across * math.cos(a) + way * math.sin(a) for a in (math.tau * i / 10 for i in range(10))]
            rings = [[hub + o * (r + 0.085 * math.cos(t)) + across.cross(way) * 0.085 * math.sin(t) for t in (math.tau * k / 5 for k in range(5))] for o in spokes]
            x.loft(rings + rings[:1], m["raw"], caps=(False, False), tones=[1.25] * 11)
    return [x.done()]


def tack(m, d):
    """Lamps, the ropes on the arm."""
    parts, r, (h, z) = [], 2.43, LAMP[1:]                                                      # r: round the ring the arm's end lies in
    for s in SIDES:
        at, inner = s * LAMP[0], s * (LAMP[0] - 0.4)
        parts += lamp(f"lamp{s}", m, (at, h, z), (0, -0.10, 1), mount="none", size=0.82, mat=m["raw"])
        y = wk.Mould(f"clamp{s}")
        belt(y, [(inner, ARM_Y + r * math.cos(a), ARM_Z + r * math.sin(a)) for a in (math.tau * i / 16 for i in range(16))], (1, 0, 0), 0.62, 0.18, m["raw"])
        y.pipe([(inner, ARM_Y + r - 0.1, ARM_Z + 0.2), (at - s * 0.1, h, z - 1.5), (at, h, z - 0.9)], 0.28, m["raw"], 7)
        parts += [y.done()]
    for u in (-3.05, 3.05):
        parts += graft("lash", m, "lash", (u, ARM_Y, ARM_Z), axis="+x", r=ARM + 0.02, size=0.9)
    return parts


def fittings(m, d):
    """What is left of the old machine on it, and small things of today: the beads along the edge; the staples in a crack, a step."""
    x = wk.Mould("fittings")
    for s in SIDES:
        for z in np.arange(14.5, 5.4, -0.61):
            if any(float(b(np.array([(s * 8.0, float(d.of(z)[1]) + 1.5, z)]))[0]) < 0.4 for b in d.bites) or (s < 0 and 8.2 < z < 10.4):       # chipped off, worn off
                continue
            q, n = on_flank(d, s, float(d.of(z)[1]) + 1.5, z)
            x.turned(q - n * 0.14, n, [(0, 0.32), (0.20, 0.29), (0.36, 0.15)], m["cast"], 7, (False, True), tones=[0.35, 0.8, 1.0], wrap=False)
    crack(x, m, d)
    # The step on the left, on two hooks from the shell's edge.
    x.soft = False
    x.box(Frame((8.7, -3.25, 8.3), "+y", (0, 0, 1)), 1.75, 6.4, 0.42, m["wood"], 0.08, tone=1.0)
    for z in (6.2, 10.4):
        e = float(d.of(z)[1])
        belt(x, [(6.0, -4.2, z), (9.1, -3.75, z), (9.56, -3.45, z), (9.54, -2.7, z)], (0, 0, 1), 0.62, 0.16, m["raw"], closed=False)
        x.bar((8.6, -3.8, z), (6.6, e - 0.1, z), 0.3, 0.3, m["raw"], up=(0, 0, 1))
    return [x.done()]


def crack(x, m, d):
    """A crack down the right flank, from the riders' hollow to where its edge is chipped, and the staples of iron that hold it."""
    way = [(3.55, 10.6), (2.9, 11.3), (2.35, 11.2), (1.6, 11.9), (0.9, 11.85), (0.2, 12.6), (-0.5, 12.7), (-1.0, 13.2)]
    pts = [on_flank(d, -1, y, z) for y, z in way]
    x.soft = False
    for i, ((a, na), (b, nb)) in enumerate(zip(pts, pts[1:])):
        w0, w1 = (0.05 + 0.13 * math.sin(math.pi * (j + 0.6) / len(way)) for j in (i, i + 1))
        u = (b - a).normalized()
        sa, sb = u.cross(na).normalized() * w0, u.cross(nb).normalized() * w1
        x.new().face([a + na * 0.06 + sa, a + na * 0.06 - sa, b + nb * 0.06 - sb, b + nb * 0.06 + sb], m["hole"], tones=0.5, out=na)
    for i, turn in ((1, 0.2), (3, -0.15), (5, 0.1)):
        p, n = (pts[i][0] + pts[i + 1][0]) / 2, pts[i][1]
        u = (pts[i + 1][0] - pts[i][0]).normalized()
        w = (n.cross(u) + u * turn).normalized()
        x.box(Frame(p + n * 0.02, n, w), 0.36, 1.5, 0.20, m["raw"], 0.05, tone=0.95)
        for e in (-0.72, 0.72):
            x.box(Frame(p + w * e - n * 0.1, n, w), 0.52, 0.42, 0.40, m["raw"], 0.08, tone=1.05)
    x.soft = True


def spring(x, m, z, half, low, leaves, arch, root=0.0):
    """A pack of leaves across the vehicle, its top at low, its ends in shackles on the axle; root: where its blocks are, one either side (0: one in the
    middle): then it is two packs, each from its block outwards."""
    x.soft = False
    t = 0.17
    for i, share in enumerate(leaves):
        for s in SIDES if root else (0,):
            a, b = (root - 0.72, root + (half - root) * share) if s else (-half * share, half * share)
            n = 8 if i == 0 and not s else 4
            rings = []
            for j in range(n + 1):
                u = a + (b - a) * j / n
                c = V(((s or 1) * u, low - t * (len(leaves) - 0.5 - i) - arch * (max(0, abs(u) - root) / (half - root)) ** 2, z))
                k = 1.0 if 0 < j < n else 0.8
                rings.append([c + V((0, t * q * 0.48, 0.62 * k * p)) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            x.loft(rings, m["iron"], tones=[wk._off(0.06) * 1.15 for _ in rings], side=[0.7, 1.2, 1.3, 1.2])


def mounts(m, d):
    """What the axles hang on: two blocks under the neck, the motor's room between them, in iron bands over the casting, and one block under two bars slung from
    the old holes in the tail's ring; and where the motors' cables go into the casting."""
    x = wk.Mould("mounts")
    x.soft = False
    for u, z, w in ((-PACK, FRONT_Z, 1.5), (PACK, FRONT_Z, 1.5), (0, REAR_Z, 3.6)):
        x.box(Frame((u, SHOE, z), "+y", (0, 0, 1)), w, 2.3, 0.95, m["raw"], 0, tone=0.85)
    for w in (-1.06, 1.06):                                                            # beside the leaves, which are bolted to the same blocks
        path = girth(d, FRONT_Z + w, (0, 0.2), [(s * (PACK + 0.77), SHOE + (-0.02 if q else 0.6)) for s in SIDES for q in (0, 1)])
        belt(x, hooked(path, PACK - 0.50, SHOE - 0.02), (0, 0, 1), 0.80, 0.20, m["raw"], closed=False)
    for z, r in d_holes():
        x.bar((-6.7, SHOE + 0.42, z), (6.7, SHOE + 0.42, z), 0.7, 0.62, m["raw"], tones=[0.95, 0.95])
        for s in SIDES:
            sling(x, m, d, s, z, r)
    for at in ((0, bc.PIT[2] + 0.05, FRONT_Z), (0, -0.30, drive.CABLE)):
        drive.gland(x, m, at, (0, -1, 0), 0.32)
    return [x.done()]


def hooked(path, inner, low):
    """A band's path opened at the bottom: from under one block, up round the casting and down to under the other."""
    keep = [p for p in path if p[1] > low + 0.05 or abs(p[0]) > inner]
    i = max(range(len(keep)), key=lambda i: math.dist(keep[i - 1], keep[i]))
    keep = keep[i:] + keep[:i]
    return [(math.copysign(inner, keep[0][0]), low, path[0][2]), *keep, (math.copysign(inner, keep[-1][0]), low, path[0][2])]


def axles(m, lifted=False):
    """An axle in front, its tubes' ends apart for a motor between them, and one behind with the case of its gear, each under leaves bolted to its blocks: flat
    packs, or the off-road springs, arched and on a stack of iron, LIFT lower. The stack and the bolts reach LONG up into the block, as the lifted suspension
    hangs that much lower still."""
    x = wk.Mould("axles")
    leaves, arch, stack, up = ((1.0, 0.82, 0.64, 0.46, 0.28), 0.62, 0.42, LONG) if lifted else ((1.0, 0.70, 0.42), 0.20, 0.0, 0.5)
    hub, low = HUB - (LIFT if lifted else 0), SHOE - stack - 0.03
    foot = low - 0.17 * len(leaves)
    for z, X, front in ((FRONT_Z, FRONT_X, True), (REAR_Z, REAR_X, False)):
        spring(x, m, z, X - 3.0, low, leaves, arch, PACK if front else 0)
        for c, w, bolts in ((-PACK, 1.4, 0.42), (PACK, 1.4, 0.42)) if front else ((0, 3.0, 1.25),):
            if lifted:
                x.box(Frame((c, low, z), "+y", (0, 0, 1)), w, 1.5, stack + up, m["iron"], 0, tone=0.8)
            for u in (c - bolts, c + bolts):
                belt(x, [(u, SHOE + up, z - 0.72), (u, foot - 0.09, z - 0.72), (u, foot - 0.09, z + 0.72), (u, SHOE + up, z + 0.72)], (1, 0, 0), 0.42, 0.14, m["iron"], closed=False)
        x.soft = True
        if front:
            for s in SIDES:
                x.turned((s * 2.28, hub, z), (s, 0, 0), [(0, 1.05), (0.2, 1.05), (0.26, 0.82), (1.1, 0.43), (X - 3.78, 0.43)], m["raw"], 10, (True, False), tones=[1.0, 1.1, 0.85, 0.95, 0.95])
        else:
            x.pipe([(-X + 1.5, hub, z), (X - 1.5, hub, z)], 0.43, m["raw"], 9, tones=[0.95, 0.95])
        for s in SIDES:
            x.turned((s * (X - 2.1), hub, z), (s, 0, 0), [(0, 0.5), (0.15, 0.95), (0.45, 1.0), (0.55, 1.5), (1.05, 1.55), (1.2, 1.2), (1.75, 0.75), (2.0, 0.5)], m["raw"], 12, tones=[0.7, 1.0, 1.1, 0.8, 1.1, 1.2, 1.1, 0.9])
            x.soft = False
            for w in (-0.75, 0.75):
                x.bar((s * (X - 3.1), hub - 0.35, z + w), (s * (X - 3.1), max(hub + 0.62, foot - arch + 0.15), z + w), 0.55, 0.16, m["raw"], up=(0, 0, 1), tones=[0.8, 1.1])
            x.soft = True
            if front:
                x.turned((s * (X - 2.45), hub - 1.15, z), "+y", [(0, 0.35), (0.1, 0.52), (0.5, 0.52), (0.6, 0.38), (1.7, 0.38), (1.8, 0.52), (2.2, 0.52), (2.3, 0.35)], m["raw"], 8, tones=[0.8, 1, 1.1, 0.8, 0.8, 1, 1.15, 1.1])
                x.pipe([(s * (X - 2.45), hub - 0.7, z), (s * (X - 2.7), hub - 0.7, z - 1.9)], 0.26, m["raw"], 6)
        if front:
            x.pipe([(-X + 2.6, hub - 0.7, z - 1.9), (X - 2.6, hub - 0.7, z - 1.9)], 0.20, m["raw"], 6)
        else:
            x.turned((-1.35, hub, z), "+x", [(0, 0.5), (0.35, 1.0), (0.95, 1.32), (1.2, 1.45), (1.5, 1.45), (1.75, 1.32), (2.35, 1.0), (2.7, 0.5)], m["raw"], 12, tones=[0.8, 1.0, 1.05, 1.15, 1.15, 1.05, 1.0, 0.8])
            drive.gear(x, m, hub)
    return [x.done()]


def d_holes():
    """The two of the old holes that the hind axle hangs on: the ones beside it."""
    return sorted(bc.HOLES, key=lambda h: abs(h[0] - REAR_Z))[:2]


def sling(x, m, d, s, z, r):
    """An iron strap out of a hole, down the outside of the ring and round the bar under it."""
    ts = np.arange(9.5, 5.0, -0.03)
    pts = []
    for y in (bc.HOLES_Y - r + 0.05, 0.9, 0.3, -0.3, -0.9):
        P = np.stack([ts, np.full(len(ts), y), np.full(len(ts), z + r + 0.5)], 1)
        hit = np.nonzero(d.skin(P) < 0)[0]
        pts.append((ts[hit[0]] + 0.05 if len(hit) else 6.6, y))
    low = SHOE + 0.42 - 0.40
    top = bc.HOLES_Y - r + 0.12
    ring = round_hull([(5.2, top)] + pts + [(6.6, low), (5.9, low)])
    start = min(range(len(ring)), key=lambda i: math.dist(ring[i], (5.2, top)))
    ring = ring[start:] + ring[:start]
    if ring[1][1] < ring[-1][1]:
        ring = [ring[0]] + ring[:0:-1]
    belt(x, [(s * a, b, z) for a, b in ring], (0, 0, 1), 0.62, 0.16, m["raw"], closed=True)


def tyre(m, x, z):
    """A stock tyre, for the window's picture alone: the game draws build_tyres.py's."""
    y, r, w = wk.Mould("tyre"), 3.3, 2.3
    y.turned((x - w / 2, HUB, z), "+x", [(0, 1.8), (0, r - 0.5), (0.35, r - 0.1), (w - 0.35, r - 0.1), (w, r - 0.5), (w, 1.8)], m["rubber"], 28)
    for i in range(7):
        a = math.pi * (i + 0.5) / 7
        for k in SIDES:
            o = V((0, math.sin(a + k * 0.1), math.cos(a + k * 0.1)))
            y.box(Frame(V((x + k * w * 0.26, HUB, z)) + o * (r - 0.15), o, (1, 0, 0)), 0.8, w * 0.42, 0.3, m["rubber"], 0)
    return y.done()


def under(m):
    """The axles and their springs as plain bars: what the window's picture shows of them through the body."""
    x = wk.Mould("under")
    for z, X in ((FRONT_Z, FRONT_X), (REAR_Z, REAR_X)):
        x.bar((1.2 - X, HUB, z), (X - 1.2, HUB, z), 0.86, 0.86, m["raw"])
        x.bar((3.0 - X, SHOE - 0.4, z), (X - 3.0, SHOE - 0.4, z), 1.9, 0.4, m["raw"])
    return x.done()


TRIS = {"drop": 13500}
# Where in the run of chance (the shades of its pieces) each part starts, so that one can change and the others stay as they are.
CHANCE = dict(lips=4, mounts=192, caps=394, seats=402, winding=694, deck=807, tack=935, fittings=1163, helm=1351, body=1355, axles=1385, axles_lifted=1617, bench=1913, trunk=2121, gun=3235, scrap=3487,
              tray=4000, loom=4100, charging=4200, motor_front=4300, motor_rear=4400, cover_front=4500, cover_rear=4600, held_medium=4700, held_light=4800, held_second=4900, wedges=5000)


def chance(name):
    reseed(4)
    wk.RNG.getrandbits(32 * CHANCE[name])


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    out = args[1]
    bc.stone()
    reset()
    reseed(4)
    m, prefix, clock = materials("basalt", "umber"), "madbeep_blade_", time.time()
    for key, tint in (("raw", (0.47, 0.435, 0.40)), ("wood", (0.41, 0.37, 0.325)), ("rope", (0.32, 0.305, 0.28))):          # warmer than the kit's: noon bleaches them
        m[key]["tint"] = tint
    m["sheet"] = wk.T("Sheet", "relic_worn.png", 22, own=True, rough=0.93, tint=(0.165, 0.128, 0.102))                  # today's iron, rusted through
    m["copper"] = wk.T("Copper", "relic.png", 11, own=True, rough=0.95, tint=(0.235, 0.138, 0.084))
    m["cable"] = wk.T("Cable", "rope.png", 0.9, own=True, rough=0.9, tint=(0.13, 0.133, 0.145))                         # the batteries' own
    m["sign"] = wk.T("Sign", "Scratch_C_82.dds", 5, rough=0.95, tint=(0.475, 0.42, 0.315))
    m["cast"] = bc.cast_iron("Cast2", (0.290, 0.281, 0.266))
    d, body = drop(m)
    parts, used = [body], []
    print(f"PART drop {time.time() - clock:.1f} s")

    def built(name, build):
        chance(name)
        made = wk.flat(build())
        print(f"PART {name}: {sum(len(q.vertices) - 2 for ob in made if ob.type == 'MESH' for q in ob.data.polygons)} triangles, {time.time() - clock:.1f} s")
        return made

    def wrote(name, made, low, high, runs=0, at=None, turn=0):
        """at, turn: the mount its slot draws it from (none: it is in the vehicle's space): what stands round it there is put round it, for its shadows."""
        place = Matrix.Translation(B(at or (0, 0, 0))) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        rest = [ob for ob in bpy.context.scene.objects if at and ob not in made]
        for ob in rest:
            ob.matrix_world = place.inverted() @ ob.matrix_world
        used.extend(finish(name, made, f"{out}/meshes/madbeep_blade_{name}.mesh", prefix, low=low, high=high, runs=runs))
        for ob in rest:
            ob.matrix_world = place @ ob.matrix_world
    for name, build in (("lips", lambda: lips(m, d)), ("mounts", lambda: mounts(m, d)), ("caps", lambda: caps(m)), ("seats", lambda: seats(m)), ("winding", lambda: winding(m)), ("deck", lambda: deck(m)),
                        ("tack", lambda: tack(m, d)), ("fittings", lambda: fittings(m, d)), ("helm", lambda: helm(m)), ("tray", lambda: drive.tray(m, d)), ("loom", lambda: drive.loom(m)),
                        ("charging", lambda: drive.charging(m))):
        parts += built(name, build)
    chance("body")
    wrote("body", parts, None, None, 1.0)
    for name, lifted in (("axles", False), ("axles_lifted", True)):
        wrote(name, built(name, lambda: axles(m, lifted)), -6.3, 1.5)
    bpy.data.objects["axles_lifted"].hide_render = True
    for name, build, at, turn in (("motor_front", lambda: drive.front_motor(m), (0, HUB - drive.DOWN, FRONT_Z), 0), ("motor_rear", lambda: drive.rear_motor(m), (0, HUB - drive.DOWN, drive.MOTOR), 0),
                                  ("cover_front", lambda: drive.front_cover(m), None, 0), ("cover_rear", lambda: drive.rear_cover(m), None, 0), ("held_medium", lambda: drive.held(m, "medium"), drive.BATTERY, 0),
                                  ("held_light", lambda: drive.held(m, "light"), drive.BATTERY, 0), ("wedges", lambda: drive.wedges(m), drive.BATTERY, 0), ("held_second", lambda: drive.held(m, "light", True), drive.SECOND, 90)):
        wrote(name, built(name, build), -6.3 - (at[1] if at else 0), 1.5 - (at[1] if at else 0), at=at, turn=turn)
        bpy.data.objects[name].hide_render = True                                       # the kits are shaded by what is always there
    bpy.data.objects["axles_lifted"].hide_render = False
    for name, part, build in (("seats", "bench", lambda: fit.bench(m, d, BENCH)), ("cargo", "trunk", lambda: fit.trunk(m, d, DECK)), ("turret", "gun", lambda: fit.gun(m, d, DECK, GUN)),
                              ("armour_scrap", "scrap", lambda: fit.scrap(m, d, (HUB + 0.8, REAR_Z, 4.45)))):
        wrote(name, built(part, build), DECK - 1, DECK + 6)
    write_tiled_materials(f"{out}/materials/madbeep_blade_body.material", prefix, used, out)
    if PICTURE:
        tyres = [tyre(m, s * X, z) for s in SIDES for X, z in ((FRONT_X, FRONT_Z), (REAR_X, REAR_Z))]
        picture([bpy.data.objects["body"], bpy.data.objects["axles"]], PICTURE, tyres, beneath=[under(m)])


main()
