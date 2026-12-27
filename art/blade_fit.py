"""What people strap on the Blade: iron bands round and over its casting, the kits for the deck in its tail and the scrap armour. The game's space, as in
build_blade.py; what the code shares is there.
"""
import math

import numpy as np

import blade_cast as bc
import relickit as wk
from blade_cast import V
from relickit import Frame, graft

SIDES, UP = (-1, 1), V((0, 1, 0))


# --- the casting's skin, and iron on it --------------------------------------------------------------------------------------------------------

def belt(x, path, side, w, t, mat, closed=True, tones=None):
    """A flat iron band w wide and t thick along a path of game points; side: the way across it. Its thickness goes to the outside of the loop."""
    pts, side = [V(p) for p in path], V(side).normalized()
    n, mid = len(pts), sum((V(p) for p in path), V((0, 0, 0))) / len(path)
    rings = []
    for i, p in enumerate(pts):
        a, b = pts[(i - 1) % n] if closed or i else p, pts[(i + 1) % n] if closed or i < n - 1 else p
        out = side.cross((b - a).normalized()).normalized()
        out = out if out.dot(p - mid) > 0 else -out
        rings.append([p + side * u * w / 2 + out * v * t for u, v in ((-1, 0), (1, 0), (1, 0.8), (0.86, 1), (-0.86, 1), (-1, 0.8))])
    if closed:
        rings.append(rings[0])
    return x.loft(rings, mat, caps=(not closed, not closed), tones=tones or [wk._off(0.08) for _ in rings], side=[0.6, 0.9, 1.25, 1.0, 1.25, 0.9])


def round_hull(points):
    """The points of a flat set [(a, b)] a tight band touches, in order round it."""
    pts = sorted(set((round(a, 4), round(b, 4)) for a, b in points))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    half = []
    for run in (pts, pts[::-1]):
        h = []
        for p in run:
            while len(h) > 1 and cross(h[-2], h[-1], p) <= 1e-6:
                h.pop()
            h.append(p)
        half += h[:-1]
    return half


def girth(field, z, mid, extra=(), n=40, reach=9.0, gap=0.03):
    """A band's path round a casting at z, tight over the outside of its section and the points extra [(x, y)]."""
    pts, ts = [], np.arange(reach, 0.2, -0.04)
    for i in range(n):
        a = math.tau * i / n
        P = np.stack([mid[0] + ts * math.cos(a), mid[1] + ts * math.sin(a), np.full(len(ts), z)], 1)
        hit = np.nonzero(field(P) < 0)[0]
        if len(hit):
            t = ts[hit[0]] + gap
            pts.append((mid[0] + t * math.cos(a), mid[1] + t * math.sin(a)))
    ring = round_hull(pts + list(extra))
    out = []
    for a, b in zip(ring, ring[1:] + ring[:1]):           # long straight runs in shorter pieces, for the shading
        k = max(1, round(math.dist(a, b) / 2.2))
        out += [(a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k, z) for j in range(k)]
    return out


def over(field, mid, out, a0, a1, n=16, gap=0.03):
    """A band's path over a wall of a casting, in the upright plane through mid (a point inside the wall) and out (level, away from it): from a0 to a1
    degrees round mid, 0 outwards, 90 up."""
    mid, out, ts, path = V(mid), V(out).normalized(), np.arange(0.05, 8, 0.03), []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        way = out * math.cos(a) + UP * math.sin(a)
        free = np.nonzero(field(np.array(mid)[None] + ts[:, None] * np.array(way)[None]) > 0)[0]
        path.append(mid + way * (ts[free[0]] + gap if len(free) else 0.5))
    return path


def ray_y(d, x, z):
    """The height of the drop's back at (x, z)."""
    ts = np.arange(9.0, -4.0, -0.02)
    return ts[np.nonzero(d.out(np.stack([np.full(len(ts), x), ts, np.full(len(ts), z)], 1)) < 0)[0][0]]


def skin_at(d, z, y):
    """How far out the drop's flank is at (y, z)."""
    ts = np.arange(9.8, 3.0, -0.02)
    hit = np.nonzero(d.skin(np.stack([ts, np.full(len(ts), y), np.full(len(ts), z)], 1)) < 0)[0]
    return float(ts[hit[0]]) if len(hit) else 6.0


def on_flank(d, s, y, z):
    """The point of the drop's flank at (y, z) on the side s, and the way out of it."""
    X = skin_at(d, z, y)
    ny, nz = (skin_at(d, z, y + 0.4) - skin_at(d, z, y - 0.4)) / 0.8, (skin_at(d, z + 0.4, y) - skin_at(d, z - 0.4, y)) / 0.8
    return V((s * X, y, z)), V((s, -ny, -nz)).normalized()


def plank(x, m, a, b, out, w, t=0.42, tone=None, bevel=0.07):
    """A board from a to b, w wide, its back on that line and its face, t in front of it, to out."""
    a, b = V(a), V(b)
    x.box(Frame((a + b) / 2, out, b - a), w, (b - a).length, t, m["wood"], bevel, tone=tone or wk._off(0.16))


def plate(x, stations, across, t, mat, tone=1.0):
    """A sheet of iron t thick, bent along stations [(point, the way its face looks, how far it reaches to either side along across)]."""
    across, rings = V(across).normalized(), []
    for p, n, lo, hi in stations:
        p, n = V(p), V(n).normalized()
        rings.append([p + across * lo, p + across * hi, p + across * hi + n * t, p + across * lo + n * t])
    x.loft(rings, mat, tones=[wk._off(0.07) * tone for _ in rings], side=[0.6, 1.25, 1.0, 1.25], caps_tone=(1.2, 1.2), wrap=False)


def bolt(x, m, at, out, r=0.26):
    x.turned(at, out, [(-0.1, r), (0.16, r), (0.26, r * 0.55)], m["raw"], 6, (False, True), tones=[0.6, 1.2, 1.35])


# --- the kits of the tail's deck ---------------------------------------------------------------------------------------------------------------

def bench(m, d, seats):
    """A bench for two on the deck, made as the seats in front: slats on iron rails, a hide for each, its back stayed to the ring's edge behind it."""
    x = wk.Mould("bench")
    y0, z0, mid = seats[0][1], seats[0][2], abs(seats[0][0])
    p = lambda u, v, w: V((u, y0 + v, z0 + w))
    x.soft = False
    for s in SIDES:
        x.bar(p(s * 3.7, 3.55, -1.2), p(s * 3.7, 3.55, 5.0), 0.34, 0.42, m["raw"], tones=[0.7, 1.0])
        x.bar(p(s * 3.7, 3.4, -1.25), p(s * 3.7, 10.3, -1.78), 0.34, 0.36, m["raw"], up=(0, 0, 1), tones=[0.7, 1.1])
        for w in (-0.9, 4.6):
            x.bar(p(s * 3.7, 2.5, w), p(s * 3.7, 3.4, w), 0.34, 0.34, m["raw"], up=(0, 0, 1), tones=[0.6, 0.8])
        u = 3.1 if s > 0 else -1.7                                                             # the stays, hooked over the ring's edge (clear of where it is broken off)
        x.bar(p(s * 3.7, 7.6, -1.6), (u, 3.6, -20.75), 0.26, 0.30, m["raw"], tones=[1.0, 0.8])
        belt(x, over(d, (u, 2.3, -20.75), (0, 0, -1), 5, 175, 10), (1, 0, 0), 0.62, 0.15, m["raw"], closed=False)
    for j, half in enumerate((4.0, 4.5, 4.8, 4.9)):
        c = p(wk.RNG.uniform(-0.1, 0.1), 3.77, -0.15 + 1.45 * j)
        x.box(Frame(c, "+y", (0, 0, 1)), 2 * half, 1.26, 0.34, m["wood"], 0.07, tone=wk._off(0.13))
    for j in range(3):
        v = 5.9 + 1.85 * j
        x.box(Frame(p(wk.RNG.uniform(-0.15, 0.15), v, -1.08 - 0.07 * (v - 3.5)), (0, 0.07, 1), (0, 1, 0)), (8.2, 10.2, 9.8)[j], 1.4, 0.32, m["wood"], 0.07, tone=wk._off(0.13))
    x.soft = True
    fwd = V((0, 0, 1))
    for i, u in enumerate((-mid, mid)):
        st = [(p(u, 2.9, 5.0), fwd), (p(u, 4.0, 4.7), UP * 0.7 + fwd * 0.7), (p(u, 4.13, 3.0), UP), (p(u, 4.13, 0.8), UP), (p(u, 4.7, -0.55), UP * 0.6 + fwd * 0.8), (p(u, 7.6, -0.98), fwd),
              (p(u, 10.3, -1.15), fwd * 0.8 + UP * 0.6), (p(u, 10.7, -1.75), UP), (p(u, 9.3, -2.15), -fwd)]
        wk._sheet(x, st, 1.95, m["hide"], V((1, 0, 0)), 0.26, 6, 0.5, seed=11 + i)
    return [x.done()]


def trunk(m, d, deck):
    """A great chest bound with iron, roped down through the old holes in the ring's walls, and two sacks behind it."""
    x, parts = wk.Mould("trunk"), []
    w, z0, z1, y0, y1, lid = 4.45, -16.5, -10.7, deck + 0.3, deck + 5.3, 0.95
    x.soft = False
    for z in (z0 + 0.9, z1 - 0.9):
        x.bar((-w, deck + 0.16, z), (w, deck + 0.16, z), 0.8, 0.36, m["wood"], tones=[0.7, 0.7])
    n, high = 3, (y1 - y0) / 3
    for j in range(n):
        v = y0 + high * (j + 0.5)
        for z, out in ((z0, (0, 0, -1)), (z1, (0, 0, 1))):
            plank(x, m, (-w, v, z), (w, v, z), out, high - 0.09, 0.32)
        for s in SIDES:
            plank(x, m, (s * w, v, z0 - 0.3), (s * w, v, z1 + 0.3), (s, 0, 0), high - 0.09, 0.32)
    top = lambda t: V((0, y1 + lid * (1 - t * t), (z0 + z1) / 2 + t * ((z1 - z0) / 2 + 0.55)))
    for j in range(5):
        a, b = top(-1 + 0.4 * j), top(-0.6 + 0.4 * j)
        out = (b - a).cross(V((1, 0, 0))).normalized()
        out = out if out.y > 0 else -out
        c = (a + b) / 2
        plank(x, m, c - V((w + 0.45, 0, 0)), c + V((w + 0.45, 0, 0)), out, (b - a).length - 0.05, 0.36)
    for u in (-2.75, 2.75):                                                                 # the iron on it: bands round the whole, corners
        arc = [top(-1 + 0.25 * j) + V((u, 0.38, 0)) for j in range(9)]
        belt(x, [(u, y0 - 0.02, z0 - 0.34), *arc, (u, y0 - 0.02, z1 + 0.34)], (1, 0, 0), 0.8, 0.14, m["raw"], closed=False)
    for sx in SIDES:
        for z, sz in ((z0 - 0.32, -1), (z1 + 0.32, 1)):
            e = w + 0.33
            belt(x, [(sx * (e - 0.75), y0 + 2.4, z + sz * 0.02), (sx * e, y0 + 2.4, z + sz * 0.02), (sx * e, y0 + 2.4, z - sz * 0.8)], (0, 1, 0), 4.4, 0.10, m["raw"], closed=False)
    x.box(Frame((0, y1 - 0.4, z0 - 0.32), "-z"), 1.1, 1.9, 0.26, m["raw"], 0.07)
    x.box(Frame((0, y1 - 0.75, z0 - 0.55), "-z"), 0.8, 0.8, 0.42, m["iron"], 0.12)
    x.soft = True
    for z, _ in bc.HOLES[1:3]:
        y = lambda zz: top((zz - (z0 + z1) / 2) / ((z1 - z0) / 2 + 0.55)).y + 0.62
        x.pipe([(-7.3, 1.7, z), (-5.9, 1.95, z), (-w - 0.62, 3.2, z), (-w - 0.62, y(z) - 0.35, z), (0, y(z), z + 0.1), (w + 0.62, y(z) - 0.35, z), (w + 0.62, 3.2, z), (5.9, 1.95, z), (7.3, 1.7, z)], 0.2, m["rope"], 6, bend=0.6)
        for s in SIDES:                                                                      # its knots outside the wall
            x.turned((s * (skin_at(d, z, 1.95) + 0.1), 1.75, z), (s, 0, 0), [(-0.3, 0.3), (0, 0.55), (0.4, 0.5), (0.6, 0.2)], m["rope"], 7, tones=[0.6, 1.0, 1.1, 0.9])
    parts += [x.done()]
    parts += graft("sack1", m, "sack", (-2.0, deck, -18.5), size=0.80)
    parts += graft("sack2", m, "sack", (1.9, deck, -18.6), size=0.74)
    return parts


def gun(m, d, deck, foot):
    """The gun's column: a length of some shaft of the Ancients, stood on its flange and stayed to the ring's edge; the gunner's stool on an iron arm, boxes for its rounds."""
    x, (_, y, z) = wk.Mould("gun"), foot
    h = y - deck - 0.02
    x.turned((0, deck, z), "+y", [(0, 2.0), (0.45, 2.0), (0.62, 1.8), (0.72, 1.15), (1.2, 0.92), (3.0, 0.82), (3.12, 1.18), (3.75, 1.18), (3.87, 0.82), (h - 1.25, 0.78), (h - 0.8, 1.0), (h - 0.60, 1.38), (h - 0.08, 1.45), (h, 1.35)], m["cast"], 14,
             tones=[0.6, 1.1, 1.15, 0.6, 0.8, 0.95, 0.75, 1.15, 0.8, 1.0, 0.7, 1.05, 1.2, 1.0], wrap=False)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        bolt(x, m, (1.55 * math.cos(a), deck + 0.6, z + 1.55 * math.sin(a)), UP)
    x.soft = False
    neck = V((0, deck + 5.6, z))                                                               # a collar and three stays to the edge
    belt(x, [neck + V((math.cos(a) * 0.95, 0, math.sin(a) * 0.95)) for a in (math.tau * i / 12 for i in range(12))], UP, 0.7, 0.2, m["raw"])
    for mid, out in (((0, 2.3, -20.75), V((0, 0, -1))), ((5.75, 2.75, z + 1.45), V((1, 0, 0))), ((-5.75, 2.75, z + 1.45), V((-1, 0, 0)))):
        path = over(d, mid, out, 5, 175, 10)
        belt(x, path, out.cross(UP), 0.62, 0.15, m["raw"], closed=False)
        top = max(path, key=lambda q: q.y)
        way = (neck - top).normalized()
        x.bar(top + UP * 0.05, neck - V((way.x, 0, way.z)) * 0.95, 0.30, 0.36, m["raw"], tones=[0.85, 1.05])
    seat = V((0, deck + 4.62, z + 2.75))                                                       # the stool
    x.pipe([(0, deck + 3.45, z + 0.7), (0, deck + 3.45, z + 2.2), seat - V((0, 0.3, 0.2))], 0.3, m["raw"], 7, bend=0.7, tones=[0.8, 0.95])
    for u in (-1.0, 0, 1.0):
        x.box(Frame(seat + V((u, -0.32, 0)), UP, (0, 0, 1)), 0.94, 2.5 - 0.35 * abs(u), 0.32, m["wood"], 0.06, tone=wk._off(0.12))
    x.soft = True
    wk._sheet(x, [(seat + V((0, -0.75, 1.40)), (0, 0, 1)), (seat + V((0, -0.05, 1.2)), (0, 1, 1)), (seat + V((0, 0.02, 0)), UP), (seat + V((0, -0.02, -1.15)), (0, 1, -1))], 1.5, m["hide"], V((1, 0, 0)), 0.24, 5, 0.4, seed=5)
    for at, turn in (((3.75, deck, -13.7), 5), ((-3.8, deck, -15.3), -7)):
        rounds(x, m, at, turn)
    return [x.done()]


def hooks(x, m, d, s, z, a0, a1, pad=0.0, w=0.7, mid=None):
    """A band over the edge of a flank on the side s at z, from a0 to a1 degrees round the middle of its wall; pad: what lies under it."""
    belt(x, over(d, mid or (s * 7.45, 2.4, z), (s, 0, 0), a0, a1, 14, 0.03 + pad), (0, 0, 1), w, 0.15, m["raw"], closed=False)


def scrap(m, d, radiator, tyre):
    """The scrap armour, what was at hand, strapped over what is hit first: a sheet and boards before the riders, a sheet beside the driver, a hide over the other
    side, boards and half a sheet across the engine's windows, boards behind the radiator (its tank's height and place along z), a hood of boards over each hind tyre
    (its hoop's middle, y and z, and radius)."""
    x = wk.Mould("scrap")
    x.soft, fwd = False, V((0, 0, 1))
    # Before the riders, leaning back on irons hooked over the hollow's lip: a sheet low enough for the driver to look over, boards higher up before the
    # passenger, with a slit between them.
    lean = V((0, 0.33, 1)).normalized()
    rise = lambda u, v: V((u, 4.75 + v, 13.0 - 0.33 * v))
    for u, v in ((-3.7, 1.25), (0.55, 3.7), (4.35, 3.55)):
        x.bar(rise(u, -0.75), rise(u, v), 0.62, 0.26, m["raw"], up=tuple(lean), tones=[0.8, 1.1])
        belt(x, over(d, (u, 2.9, 12.75), (0, 0, 1), 60, 200, 10), (1, 0, 0), 0.62, 0.15, m["raw"], closed=False)
    for v, l, u, skew, w in ((0.35, 10.4, 0.3, 0.06, 1.25), (1.50, 6.4, 2.5, -0.05, 0.98), (3.36, 5.9, 2.75, 0.07, 0.86)):
        plank(x, m, rise(u - l / 2, v - skew) + lean * 0.14, rise(u + l / 2, v + skew) + lean * 0.14, lean, w)
    st = [(rise(-3.05, -0.3) + lean * 0.70, lean, -2.35, 2.2), (rise(-3.05, 0.6) + lean * 0.58, lean, -2.5, 2.45), (rise(-3.05, 1.55) + lean * 0.66, lean + UP * 0.3, -2.4, 2.1)]
    plate(x, st, (1, 0, 0), 0.12, m["sheet"])
    for u, v in ((-5.2, 0.45), (-3.7, 0.95), (-0.95, 0.4), (0.55, 1.55), (4.35, 1.45), (0.55, 3.35), (4.35, 3.42)):
        bolt(x, m, rise(u, v) + lean * (0.70 if u < 0 else 0.56), lean)
    # The driver's side: a sheet on the casting's shoulder, held by two bands from the edge of the shell up over the lip.
    st = [((-8.52, 1.5, 8.2), (-1, 0.12, 0), -2.2, 2.5), ((-8.28, 3.4, 8.2), (-1, 0.2, 0), -2.9, 3.1), ((-7.95, 5.0, 8.2), (-1, 0.24, 0), -2.95, 2.7), ((-7.6, 6.9, 8.2), (-1, 0.2, 0), -2.6, 0.9)]
    plate(x, st, (0, 0, 1), 0.13, m["sheet"])
    for z in (6.3, 9.9):
        hooks(x, m, d, -1, z, -66, 172)
        x.bar((-7.95, 3.6, z), (-7.62, 6.3 if z < 8 else 5.6, z), 0.26, 0.6, m["raw"], up=(0, 0, 1), tones=[0.8, 1.1])
        for y, X in ((2.2, -8.56), (5.2, -8.04)):
            bolt(x, m, (X, y, z), (-1, 0.2, 0))
    # The way in: a hide thrown over the edge, a band over it.
    path = over(d, (7.45, 2.4, 8.0), (1, 0, 0), -48, 168, 8, 0.02)
    mid = V((7.45, 2.4, 8.0))
    x.soft = True
    wk._sheet(x, [(q, (q - mid).normalized()) for q in path], 2.6, m["hide"], fwd, 0.26, 6, 0.32, seed=21)
    x.soft = False
    hooks(x, m, d, 1, 7.7, -70, 176, 0.33)
    # The engine's windows: two boards on the left, half a sheet on the right, where the exhaust comes out behind it.
    for y, z0, z1, w in ((0.95, -7.7, 0.0, 1.3), (2.75, -7.2, -0.3, 1.2)):
        q = max(skin_at(d, z, y) for z in (-7.0, -3.4, -0.2)) + 0.5
        plank(x, m, (q, y - 0.08, z0), (q, y + 0.08, z1), (1, 0.05, 0), w)
        if w > 1.25:
            far = q + 0.44
    for z in (-6.4, -1.1):
        rim = over(d, (6.95, 3.9, z), (1, 0, 0), 40, 175, 8)[::-1]
        belt(x, [*rim, (far + 0.02, 3.3, z), (far + 0.02, 0.35, z), (skin_at(d, z, 0.2) - 0.1, -0.75, z)], fwd, 0.7, 0.15, m["raw"], closed=False)
    q = max(skin_at(d, z, 1.7) for z in (-3.6, -0.2)) + 0.5
    plate(x, [((-q, 1.7, -4.3), (-1, 0, 0), -1.25, 1.0), ((-q, 1.7, -2.4), (-1, 0, 0), -1.5, 1.65), ((-q + 0.1, 1.7, 0.1), (-1, 0, 0), -1.2, 1.5)], UP, 0.12, m["sheet"])
    rim = over(d, (-6.95, 3.9, -1.7), (-1, 0, 0), 40, 175, 8)[::-1]
    belt(x, [*rim, (-q - 0.15, 3.3, -1.7), (-q - 0.15, 0.3, -1.7), (-skin_at(d, -1.7, 0.2) + 0.1, -0.8, -1.7)], fwd, 0.7, 0.15, m["raw"], closed=False)
    # Behind the radiator, on two irons over its tank.
    y, z = radiator
    for u in (-2.2, 2.2):
        belt(x, [(u, y + 0.2, z + 0.75), (u, y + 0.62, z + 0.3), (u, y + 0.66, z - 0.3), (u, y + 0.3, z - 0.72), (u, y - 2.0, z - 0.78)], (1, 0, 0), 0.5, 0.13, m["raw"], closed=False)
    for v, l, u in ((-1.55, 6.6, 0.15), (-0.35, 7.3, -0.1)):
        plank(x, m, (u - l / 2, y + v, z - 0.95), (u + l / 2, y + v + 0.07, z - 0.95), (0, 0.03, -1), 1.0, 0.34)
    # Over the hind tyres: boards laid across two hoops, on irons out of the ring's holes and stayed from its edge; the right one is shorter, for the exhaust.
    y0, z0, r = tyre
    for s, turns in ((1, (-63, -42, -21, 0, 21, 42)), (-1, (-63, -42, -21, 0))):
        at = lambda a, k=0.0: V((0, y0 + (r + k) * math.cos(math.radians(a)), z0 + (r + k) * math.sin(math.radians(a))))
        for a in turns:
            o, l = at(a) - V((0, y0, z0)), 4.2 * wk._off(0.05)
            plank(x, m, at(a) + V((s * 7.25, 0, 0)), at(a) + V((s * (7.25 + l), 0, 0)), o, 1.5, 0.36)
        for X in (8.0, 10.75):
            belt(x, [at(t, -0.16) + V((s * X, 0, 0)) for t in np.linspace(turns[0] - 11, turns[-1] + 11, 9)], (1, 0, 0), 0.6, 0.15, m["raw"], closed=False)
        for hz, _ in (bc.HOLES[3], bc.HOLES[0])[:1 if s < 0 else 2]:
            y = y0 + math.sqrt((r - 0.2) ** 2 - (hz - z0) ** 2) - 0.22
            belt(x, [(s * (skin_at(d, hz, 1.95) - 1.6), 1.62, hz), (s * (skin_at(d, hz, 1.95) + 0.25), y + 0.15, hz), (s * 11.2, y, hz)], fwd, 0.7, 0.2, m["raw"], closed=False)
        edge = over(d, (s * 6.1, 2.7, z0), (s, 0, 0), 20, 178, 10)
        belt(x, edge, fwd, 0.6, 0.15, m["raw"], closed=False)
        x.bar(max(edge, key=lambda q: q.y) + V((s * 0.55, -0.1, 0)), at(0, 0.42) + V((s * 10.75, 0, 0)), 0.24, 0.34, m["raw"], tones=[1.0, 1.0])
    x.soft = True
    return [x.done()]


def rounds(x, m, at, turn):
    """A box of rounds: boards with an iron band round either end, rope for its handles."""
    c, a = V(at), math.radians(turn)
    f = Frame(c, UP, (math.sin(a), 0, math.cos(a)))
    w, l, h = 2.0, 3.4, 1.9
    x.soft = False
    x.box(f, w, l, h, m["wood"], 0.10, tone=0.95)
    x.box(f.moved(0, 0, h + 0.02), w + 0.16, l + 0.16, 0.28, m["wood"], 0.07, tone=1.1)
    for e in (-1.05, 1.05):
        belt(x, [f.p(u, e, v) for u, v in ((-w / 2 - 0.02, 0.02), (-w / 2 - 0.10, h + 0.32), (w / 2 + 0.10, h + 0.32), (w / 2 + 0.02, 0.02))], f.up, 0.42, 0.09, m["raw"], closed=False)
    x.soft = True
