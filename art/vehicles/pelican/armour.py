"""The Pelican's armour: plates and scrap."""
import math

from mathutils import Vector as V

from kits import bargekit as wk
from kits.bargekit import RNG, Mould
from vehicles.pelican.form import BELT, DOOR, HOUSE, SEAT, TYRES, painted, plank, ramp, slope, spots

RIM_LINE, BOW_LINE = 23.0, 34.0                             # the plates' raised bulwark: to a man's shoulders along the hold, over his head by the posts
LOOPHOLE = (46.0, 50.5), (24.2, 25.6)                       # in the plates by the posts: along, up
SIGHT = (31.7, 33.3)                                        # the shutters' slits, before the coxswain's eyes


def slab(x, front, outs, thick, mat, tone, uv=None, skip=None, back=True, edge=1.25, sunk={}):
    """A bent plate: front: rows of points from low to high, outs: which way every column looks; tone(point); uv(row, column) in units; skip(row, column): the
    holes; back: whether its inside is seen; sunk: the rows that end in something else, where the bake is too dark for the whole plate, and by how much."""
    n, w = len(front) - 1, len(front[0]) - 1
    rear = [[p - o * thick for p, o in zip(row, outs)] for row in front]
    there = lambda j, i: 0 <= j < n and 0 <= i < w and not (skip and skip(j, i))
    x.new()
    for j in range(n):
        for i in range(w):
            if not there(j, i):
                continue
            ids, out = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)), outs[i] + outs[i + 1]
            f, b = [front[p][q] for p, q in ids], [rear[p][q] for p, q in ids]
            c = [wk._mul(tone(e), sunk.get(p, 1.0)) for e, (p, _) in zip(f, ids)]
            t = [tuple(v / mat["tile"] for v in uv(p, q)) for p, q in ids] if uv else None
            x.face(f, mat, t, c, out)
            if back:
                x.face(b, mat, t, [wk._mul(q, 0.85) for q in c], -out)
            mid = sum(f, V()) / 4
            for k, (p, q) in enumerate(((j - 1, i), (j, i + 1), (j + 1, i), (j, i - 1))):
                if not there(p, q):
                    d = (k + 1) % 4
                    x.face([f[k], f[d], b[d], b[k]], mat, None, [wk._mul(c[k], edge), wk._mul(c[d], edge), c[d], c[k]], (f[k] + f[d]) / 2 - mid)


def spread(a, b, step, *must):
    """Places from a to b no more than step apart, with those of must between them."""
    marks = [a, *sorted(q for q in must if a + 0.05 < q < b - 0.05), b]
    return [p + (q - p) * i / n for p, q in zip(marks, marks[1:]) for n in (max(1, math.ceil((q - p) / step - 1e-6)),) for i in range(n)] + [b]


def forged(seed):
    """An armour plate: dark bare iron, no two quite alike, browned here and there."""
    own = 0.9 + 0.2 * (seed * 0.37 % 1.0)
    def tone(p):
        k = own + 0.3 * (spots(p, 8.0, 40.0 + seed) - 0.5)
        return wk._mix((k, k, k), wk._mul((1.18, 0.90, 0.74), k), 0.8 * ramp(0.45, 0.75, spots(p, 7.0, 47.0 + seed)))
    return tone


def around(q):
    """The wheelhouse's wall, q units along it from the middle of its front, + to the left: (x, z, the way it looks)."""
    x1, z0, z1, r = HOUSE[1], HOUSE[2], HOUSE[3], 4.0
    s, q, a, c = (1 if q >= 0 else -1), abs(q), x1 - r, math.pi / 2 * r
    for long, at in ((a, lambda q: (q, z1, 0.0, 1.0)), (c, lambda q: (a + r * math.sin(q / r), z1 - r + r * math.cos(q / r), math.sin(q / r), math.cos(q / r))),
                     (z1 - z0 - 2 * r, lambda q: (x1, z1 - r - q, 1.0, 0.0)), (c, lambda q: (a + r * math.cos(q / r), z0 + r - r * math.sin(q / r), math.cos(q / r), -math.sin(q / r))),
                     (a, lambda q: (a - q, z0, 0.0, -1.0))):
        if q <= long:
            break
        q -= long
    px, pz, nx, nz = at(q)
    return px * s, pz, V((nx * s, 0, nz))


def shutter(x, a, b, y0, y1, mat, lift=0.8, seed=0.0):
    """A window's shutter from a to b along the wheelhouse's wall, a slit across it."""
    qs = spread(a, b, 2.0, a + 1.0, b - 1.0)
    wall = [around(q) for q in qs]
    ys = (y0, SIGHT[0], SIGHT[1], y1)
    slab(x, [[V((px, y, pz)) + n * lift for px, pz, n in wall] for y in ys], [n for *_, n in wall], 0.5, mat, forged(seed), lambda j, i: (qs[i], ys[j]), lambda j, i: j == 1 and 0 < i < len(qs) - 2)
    for i in (0, len(qs) - 1):                              # two straps, bent up under the roof
        px, pz, n = around(qs[i] + (1.0 if i == 0 else -1.0) * min(1.6, (b - a) / 4))
        x.bar(V((px, y0 + 0.9, pz)) + n * (lift + 0.1), V((px, y1 + 0.2, pz)) + n * (lift + 0.1), 0.9, 0.3, mat, n, tones=[1.25, 1.4])
        for y in (y0 + 1.5, SIGHT[1] + 1.0):
            x.rivet(V((px, y, pz)) + n * (lift + 0.25), n, mat, 0.34, 1.5)


def side_belt(m, t, s):
    """One side's belt: riveted plates along the bulwark, every second one lapped over its neighbours, with room for the tyres' ropes between them."""
    x, mat, low, high = Mould(f"belt{s}"), m["armour"], BELT + 0.35, lambda z: t.top(z) - 1.4
    ys = lambda z, e: (low - e, low + 0.45 * (high(z) - low), high(z) + e)
    joints = (-57.0, -46.5, -36.0, -25.5, -14.5, -4.0, 6.5, 17.0, 28.0, 38.5, 48.0, 58.5) if s > 0 else (-57.0, -43.5, -30.0, -18.0, -6.5, 8.0, 16.5, 25.0, 36.5, 48.0, 58.5)
    for i, (za, zb) in enumerate(zip(joints, joints[1:])):
        lift, lap, more, seed = (1.1, 1.45)[i % 2], 0.35 * (i % 2), 0.07 * (i % 2), RNG.uniform(0, 9)
        za, zb = za + (0.6 if za in TYRES[s] else -lap), zb - (0.6 if zb in TYRES[s] else -lap)
        zs = spread(za, zb, 4.0, za + 0.7, zb - 0.7)
        slab(x, [[t.side(z, ys(z, more)[j], s, lift).at for z in zs] for j in range(3)], [t.side(z, low, s).out for z in zs], lift + 0.02, mat, forged(seed),
             lambda j, i: (zs[i], ys(zs[i], more)[j]), back=False)
        for z in (za + 0.75, zb - 0.75):
            for j in range(5):
                f = t.side(z, low + 0.8 + (high(z) - low - 1.6) * j / 4, s, lift)
                x.rivet(f.at, f.out, mat, 0.36, 1.55)
    return x.done()


def breastworks(m, t, s):
    """One side's plates on the rim, with gaps before the ladder and the bitts: posts at their ends, knees between; the one at the bow slants up to its height
    and has a loophole."""
    x, mat = Mould(f"breastwork{s}"), m["armour"]
    line = lambda z: RIM_LINE if z < 30 else 18.9 + (BOW_LINE - 18.9) * slope(z, 36.9, 45.6, 1.2)
    for za, zb in ((-31.0, -1.2), (-0.9, 29.4), (36.9, 60.2)) if s > 0 else ((-31.0, -3.4), (4.9, 29.4), (36.9, 60.2)):
        seed, bow = RNG.uniform(0, 9), za > 30
        zs = spread(za, zb, 3.2, *((38.5, 41.0, 43.5, 44.6, *LOOPHOLE[0]) if bow else ()))
        foot = [t.side(z, BELT, s) for z in zs]
        sit = lambda i, y: foot[i].at + foot[i].out * (1.95 + 0.07 * (y - t.top(zs[i]))) + V((0, y - BELT, 0))
        between = lambda y, e: lambda z: min(max(y, t.top(z) + e), line(z) + e - 0.2)                 # a row at y, or where the plate is still or already there
        heights = [lambda z: t.top(z) - 0.1, *((between(LOOPHOLE[1][0], 0.0), between(LOOPHOLE[1][1], 0.1)) if bow else ()), line]
        rows = [[sit(i, y(z)) for i, z in enumerate(zs)] for y in heights]
        slab(x, rows, [f.out for f in foot], 0.6, mat, forged(seed), lambda j, i: (zs[i], rows[j][i].y),
             (lambda j, i: j == 1 and LOOPHOLE[0][0] - 0.1 < zs[i] < LOOPHOLE[0][1] - 0.1) if bow else None, sunk={0: 1.3, len(rows) - 1: 2.0})
        top = [rows[-1][i] - foot[i].out * 0.3 for i in range(len(zs))]
        past = lambda p, q: p + (p - q).normalized() * 0.07
        x.pipe([past(top[0], top[1]), *top[1:-1], past(top[-1], top[-2])], 0.45, m["trim"], 6, 0.0, 1, tones=[1.25, 1.25])
        for i in (len(zs) - 1,) if bow else (0, len(zs) - 1):
            if line(zs[i]) - t.top(zs[i]) > 2:
                less = 0.0 if i else 0.07                   # where two of them meet, one stands a little inside the other
                x.bar(rows[0][i] - foot[i].out * 0.3, top[i] - V((0, less, 0)), 1.1, 1.2 - 2 * less, m["trim"], foot[i].out, tones=[1.0, 1.25])
        for i in range(1, len(zs) - 1, 3):
            h = min(4.0, line(zs[i]) - t.top(zs[i]) - 0.5)
            if h > 1.5:
                a, b = rows[0][i] - foot[i].out * 0.6, foot[i].at + foot[i].out * 0.05
                b.y = a.y
                x.loft([[a + V((0, 0, w)), b + V((0, 0, w)), b + V((0, 0.5, w)), a + V((0, h, w))] for w in (-0.22, 0.22)], m["trim"], tones=[1.1, 1.1])
    return x.done()


def build_plates(m, t):
    """The yard's fitted armour: a belt along the bulwark, breastworks on its rim (to the shoulders along the hold, over a man's head by the posts), a shutter
    with a slit before every window of the wheelhouse. Nothing of it stands over the hold."""
    parts = [side(m, t, s) for s in (-1, 1) for side in (side_belt, breastworks)]
    x, mat = Mould("shutters"), m["armour"]
    for i, (a, b, y0) in enumerate(((-4.8, 4.2, 27.3), (4.7, 9.0, 28.4), (15.1, 21.3, 27.3), (21.7, 29.0, 27.3), (29.4, 34.8, 27.3), (46.8, 50.4, 27.3),
                                    (-11.2, -5.2, 27.3), (-21.3, -11.6, 27.3), (-29.0, -21.7, 27.3), (-34.8, -29.4, 27.3), (-50.6, -41.8, 27.3))):
        shutter(x, a, b, y0, 35.2, mat, seed=i * 1.7)
    shutter(x, DOOR[0] + 0.15, DOOR[1] - 0.15, SEAT[1] + 0.2, 34.9, mat, -0.25, 5.0)                    # the door's
    return parts + [x.done()]


def build_ramp_plate(m):
    """The fitted armour's shield on the ramp's outside, over its straps and below the ears its chains hold it by. It stands as on the closed ramp, its origin on
    the hinge's middle (Pelican.cs turns it with the ramp)."""
    x, mat = Mould("ramp_plate"), m["armour"]
    v0, v1 = 3.3, 16.5
    for i, (a, b, d, more) in enumerate(((-14.2, -4.6, 3.0, 0.0), (4.6, 14.2, 3.0, 0.0), (-5.0, 5.0, 3.35, 0.07))):
        us, vs = spread(a, b, 3.4), (v0 - more, v0 + 4.4, v0 + 8.8, v1 + more)
        slab(x, [[V((u, v, d)) for u in us] for v in vs], [V((0, 0, 1))] * len(us), 0.7, mat, forged(20.0 + i), lambda j, k: (us[k], vs[j]))
        for u in (a + 0.8, b - 0.8):
            for j in range(6):
                x.rivet((u, v0 + 0.8 + (v1 - v0 - 1.6) * j / 5, d), "+z", mat, 0.38, 1.55)
    for v in (v0 + 0.5, v1 - 0.5):
        x.bar((-14.0, v, 2.35), (14.0, v, 2.35), 0.9, 0.5, m["trim"], (0, 1, 0))
    return [x.done()]


def hung(x, m, t, s, z, w, low, high, kind, tilt=0.0):
    """One piece of the scrap: hung outside the bulwark by two bent irons over the rim, w wide round z, from low to high."""
    f = t.side(z, BELT, s)
    c, k = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    mid = (low + high) / 2
    spot = lambda u, y, d=0.0: f.at + f.across * (u * c - (y - mid) * k) + f.out * (2.75 + d) + V((0, mid + u * k + (y - mid) * c - BELT, 0))
    piece(x, m, kind, spot, f.out, f.across, w, low, high)
    for u in (-w * 0.32, w * 0.32):                         # the irons
        rim = t.top(z + (f.across.z * u))
        a = [spot(u, rim - 2.2, 0.36), spot(u, rim + 0.45, 0.32), f.at + f.across * u + f.out * -0.35 + V((0, rim + 0.4 - BELT, 0)), f.at + f.across * u + f.out * -0.4 + V((0, rim - 1.5 - BELT, 0))]
        for p, q in zip(a, a[1:]):
            up = f.out if abs((q - p).normalized().y) > 0.6 else (0, 1, 0)
            x.bar(p, q, 1.1, 0.32, m["trim"], up, tones=[1.2, 1.3])


def piece(x, m, kind, spot, out, across, w, low, high):
    """A piece of scrap in its own plane: spot(across, height, out) -> point."""
    h, mid, seed = high - low, (low + high) / 2, RNG.uniform(0, 30)
    us, ys = spread(-w / 2, w / 2, 3.2), spread(low, high, 3.2)
    grid = lambda us, ys, d=lambda u: 0.0: [[spot(u, y, d(u)) for u in us] for y in ys]
    if kind == "sheet":                                     # corrugated
        us = [-w / 2 + w * i / round(w / 0.75) for i in range(round(w / 0.75) + 1)]
        tone = lambda p: painted(p, low - 1.0, seed, 0.95, 0.5)
        slab(x, grid(us, (low, mid, high), lambda u: 0.32 * math.cos(math.pi * (u + w / 2) / 0.75)), [out] * len(us), 0.12, m["zinc"], tone, back=True)
    elif kind == "boards":
        n = round(w / 2.6)
        for i in range(n):
            u, cut = -w / 2 + w * (i + 0.5) / n, RNG.uniform(-0.9, 0.5)
            plank(x, m["timber"], spot(u, low + cut * 0.6), spot(u, high + cut), w / n - 0.2, 0.55, out, shade=RNG.uniform(0.62, 0.95), ends=True)
            plank(x, m["timber"], spot(u, low + cut * 0.6, -0.55), spot(u, high + cut, -0.55), w / n - 0.06, 0.1, -out, shade=0.6)
        for y in (low + h * 0.2, low + h * 0.72):
            x.bar(spot(-w / 2 + 0.2, y, 0.22), spot(w / 2 - 0.2, y, 0.22), 1.1, 0.4, m["trim"], out, tones=[1.2, 1.2])
    elif kind == "door":                                    # a lorry's, its window empty
        cols, rows = spread(-w / 2, w / 2, 3.2, -w / 2 + 1.5, w / 2 - 1.5), [low, low + h * 0.3, high - 5.0, high - 1.2, high]
        slab(x, grid(cols, rows), [out] * len(cols), 0.6, m["old"], lambda p: painted(p, low, seed, 0.95, 3.0), skip=lambda j, i: j == 2 and 0 < i < len(cols) - 2)
        x.bar(spot(w / 2 - 3.2, high - 6.0, 0.45), spot(w / 2 - 1.2, high - 6.0, 0.45), 0.5, 0.4, m["raw"], out)
    elif kind == "end":                                     # a boiler's end
        x.turned(spot(0, mid, -0.5), out, [(0.0, h / 2), (0.5, h / 2), (0.95, h / 2 - 0.5), (1.5, h * 0.3), (1.7, 0.6)], m["raw"], 16, tones=[0.7, 0.9, 1.0, 0.95, 0.9],
                 caps_tone=(0.6, 0.9))
        for i in range(12):
            a = math.tau * i / 12
            x.rivet(spot((h / 2 - 0.85) * math.cos(a), mid + (h / 2 - 0.85) * math.sin(a), 0.68), out, m["raw"], 0.34, 1.5)
    else:                                                   # a hull's plate, burnt out where it was convenient
        edge = lambda u, y: spot(u, y - (1.6 * ramp(w * 0.1, w * 0.5, u) if y > high - 0.1 else 0.0) + (0.9 * math.sin(u * 1.7 + seed) if y < low + 0.1 else 0.0))
        slab(x, [[edge(u, y) for u in us] for y in ys], [out] * len(us), 0.5, m["scrap"], lambda p: 0.8 + 0.5 * spots(p, 4.0, seed), lambda j, i: (us[i] + seed, ys[j]))
        for u in (-w / 2 + 0.8, w / 2 - 0.8):
            for j in range(4):
                x.rivet(spot(u, low + 1.2 + (h - 3.6) * j / 3), out, m["scrap"], 0.34, 1.5)


def build_scrap(m, t):
    """The scrap: whatever the yard had, hung over the bulwark on bent irons and from the wheelhouse's roof, no two pieces alike, clear of the ladder, the tyres,
    the bitts and the coxswain's view ahead."""
    x = Mould("scrap")
    for s, z, w, low, high, kind, tilt in (
            (1, -25.5, 13.5, 11.2, 23.4, "sheet", 1.5), (1, -8.5, 11.0, 9.6, 24.2, "door", -2.0), (1, 5.0, 11.5, 10.0, 21.4, "plate", 2.5), (1, 23.6, 11.4, 9.4, 20.8, "end", 0.0),
            (1, 43.0, 13.0, 10.2, 25.5, "boards", -2.5), (-1, -40.0, 12.0, 11.0, 24.2, "plate", -2.0), (-1, -18.0, 14.5, 10.4, 22.6, "boards", 1.5),
            (-1, 11.6, 13.0, 11.6, 23.8, "sheet", -2.5), (-1, 43.5, 11.5, 9.6, 25.0, "door", 2.0)):
        hung(x, m, t, s, z, w, low, high, kind, tilt)
    lip = 2.95                                              # from the roof's lip: one before the house, one over the windows of either side
    for q, w, low, high, kind in ((-10.8, 9.6, 25.2, 36.4, "plate"), (25.4, 9.5, 27.6, 36.6, "boards"), (-25.4, 9.0, 27.2, 36.8, "sheet")):
        px, pz, n = around(q)
        along = V((n.z, 0, -n.x))
        spot = lambda u, y, d=0.0: V((px, y, pz)) + along * u + n * (lip + d)
        piece(x, m, kind, spot, n, along, w, low, high)
        for u in (-w * 0.33, w * 0.33):
            x.bar(spot(u, high - 1.6, 0.3), spot(u, 37.75, 0.2), 1.0, 0.32, m["trim"], n, tones=[1.2, 1.3])
            x.bar(spot(u, 37.6, 0.2), spot(u, 37.45, -1.7), 1.0, 0.32, m["trim"], (0, 1, 0), tones=[1.2, 1.2])
    return [x.done()]
