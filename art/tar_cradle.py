"""What the Tar (build_tar.py) needs beside the hives' kit, in its manner: a hull whose skin is drawn over ribs, its hold (a mouth as long as a boat), a hood of
skin drawn over boughs and pinned down at its corners, boughs along a path of their own, nets over goods, hides slung over bars, laced into frames or drawn
stiff for shields, and paint: where the years left a skin paler or darker.
"""
import contextlib
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import nestkit as K
from nestkit import Lump, Mould, opening

V = Vector


# --- lines ------------------------------------------------------------------------------------------------------------------------------------

def curve(keys, soft=3.0, step=0.25):
    """A soft line through about these keys [(at, value)], for arrays: the straight pieces between them with their corners rubbed off over soft units."""
    k = np.array(sorted(keys), float)
    x = np.arange(k[0, 0] - 12 * soft, k[-1, 0] + 12 * soft, step)
    y = np.interp(x, k[:, 0], k[:, 1])
    if soft > 0:
        w = np.exp(-0.5 * (np.arange(-3 * soft, 3 * soft + step, step) / soft) ** 2)
        half = len(w) // 2
        y = np.convolve(np.pad(y, half, mode="edge"), w / w.sum(), mode="same")[half:-half]
    return lambda v: np.interp(v, x, y)


def through(points, n=6, closed=False):
    """A soft path through all these points (of any dimension), n pieces from each to the next."""
    p = np.array(points, float)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        q = [p[(i + k) % m] if closed else p[min(max(i + k, 0), m - 1)] for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(0.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3))
    return np.array(out if closed else out + [p[-1]])


class Outline:
    """How far points of a plane are from a closed line (negative inside), looked up in a table made once."""

    def __init__(self, line, cell=0.16, margin=9.0):
        a = np.array(line, float)
        b = np.roll(a, -1, 0)
        self.lo, self.cell = a.min(0) - margin, cell
        n = np.ceil((a.max(0) + margin - self.lo) / cell).astype(int) + 1
        u, v = (self.lo[i] + cell * np.arange(n[i]) for i in (0, 1))
        q = np.stack(np.meshgrid(u, v, indexing="ij"), -1).reshape(-1, 2)
        best, inside = np.full(len(q), 1e9), np.zeros(len(q), bool)
        for p0, p1 in zip(a, b):
            d = p1 - p0
            t = np.clip(((q - p0) @ d) / max(d @ d, 1e-12), 0, 1)
            best = np.minimum(best, ((q - p0 - t[:, None] * d) ** 2).sum(1))
            if p0[1] != p1[1]:
                cross = (p0[1] > q[:, 1]) != (p1[1] > q[:, 1])
                inside ^= cross & (q[:, 0] < (p1[0] - p0[0]) * (q[:, 1] - p0[1]) / (p1[1] - p0[1]) + p0[0])
        d = np.sqrt(best)
        self.table = np.where(inside, -d, d).reshape(n)

    def __call__(self, u, v):
        n = self.table.shape
        p, q = (np.clip((w - self.lo[i]) / self.cell, 0, n[i] - 1.001) for i, w in enumerate((u, v)))
        i, j = p.astype(int), q.astype(int)
        s, t, T = p - i, q - j, self.table
        return (T[i, j] * (1 - s) + T[i + 1, j] * s) * (1 - t) + (T[i, j + 1] * (1 - s) + T[i + 1, j + 1] * s) * t


# --- the hull -----------------------------------------------------------------------------------------------------------------------------------

class Ribs:
    """Where a boat's ribs stand along it, [(z, how hard it holds the skin, 0 to 1)], and what a skin drawn over them does: sag(z), 0 on a rib that holds it
    and about 1 in the middle of a gap of WIDE (more in a wider one), creased at every rib as a tent's cloth is over its poles; crest(z), a rib's hold on it
    and nothing beside it."""
    WIDE = 12.0

    def __init__(self, *ribs):
        self.at, self.hold = np.array(sorted(ribs), float).T

    def sag(self, z):
        i = np.clip(np.searchsorted(self.at, z) - 1, 0, len(self.at) - 2)
        gap = self.at[i + 1] - self.at[i]
        t = np.clip((z - self.at[i]) / gap, 0, 1)
        return 0.8 * np.interp(z, self.at, 1 - self.hold) + 4 * t * (1 - t) * np.minimum(gap / self.WIDE, 1.15) * 0.9

    def crest(self, z, wide=0.9):
        return np.max(np.exp(-(np.abs(np.asarray(z)[..., None] - self.at) / wide) ** 2) * self.hold, -1)


def leaning(z, y, lean=0.0045, foot=0.0):
    """Which rib's plane a point lies in: the ribs fan out, those ahead leaning forward and those behind aft."""
    return z - lean * z * (y - foot)


def shape(sections, mat=None):
    """A lump along z from sections [(z, half width, bottom, top, squareness)] (the kit's _sections, for a nest), its ribs fanning out."""
    fn, lo, hi, _ = K._sections(sections)
    return Lump(lambda P: fn(np.stack([P[:, 0], P[:, 1], leaning(P[:, 2], P[:, 1])], 1)), lo - (0, 0, 2), hi + (0, 0, 2), mat)


class hold(opening):
    """A nest's mouth as long as a boat: line its closed outline from above [(x, z)], mouth_y about how high its rim lies at the lowest, floor the height of
    its floor (a function of z, which may rise to the ends with the keel); its sides draw in towards the floor by in_ a unit and round into it, as the
    hull's do. The skin is pinched up round it as round any mouth."""

    def __init__(self, line, mouth_y, floor, lip=2.4, reach=9.0, mat="frame", in_=0.27):
        line = np.array(line, float)
        size, mid = line.max(0) - line.min(0), (line.max(0) + line.min(0)) / 2
        self.low, self.floor, self.in_ = float(np.min(floor(np.linspace(*line[:, 1][[line[:, 1].argmin(), line[:, 1].argmax()]], 60)))), floor, in_
        super().__init__((mid[0], mouth_y, mid[1]), "+y", size[0], size[1], mouth_y - self.low, lip, 1.0, reach=reach, mat=mat)
        self.line, self.top = Outline(line), mouth_y

    def settle(self, body):
        self.o = np.array(self.f.at)
        self.a, self.u, self.n_ = np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), np.array((0, 1.0, 0))
        return self

    def flat(self, P):
        w = P[:, 1] - self.top - (self.floor(P[:, 2]) - self.low)
        h = w + self.deep           # over the floor; the last term keeps the rim's roll from showing on the hull's underside
        return self.line(P[:, 0], P[:, 2]) + self.in_ * np.maximum(-w, 0) + 0.45 * np.maximum(1 - h, 0) ** 2 + 1.6 * np.maximum(-1.2 - h, 0), w


@contextlib.contextmanager
def painted(paint, warm=1.0):
    """What the kit pours while this is on is painted over: paint(P, N, finish) is a factor on the colour (one row of three a point) where the
    kit's years are those of finish, warm how much of their own brown is left. The kit's thinning keeps corners where a shade ends, so a painted line stays a line."""
    marks, tone = K._marks, K._tone
    K._marks = lambda field, P, N, waves: dict(marks(field, P, N, waves), at=(P, N))

    def toned(m, finish, light=1.0):
        c = tone(m, finish, light)
        grey = c.mean(1, keepdims=True)
        return (grey + (c - grey) * warm) * paint(*m["at"], finish)
    K._tone = toned
    try:
        yield
    finally:
        K._marks, K._tone = marks, tone


@contextlib.contextmanager
def cut_down(over):
    """What the kit pours while this is on ends where over(P), how far a point is over the highest that may stay there, is 0."""
    poured = K._poured
    K._poured = lambda name, field, *a, **k: poured(name, lambda P: -K._join(-field(P), -over(P), 0.8), *a, **k)
    try:
        yield
    finally:
        K._poured = poured


# --- the hood -----------------------------------------------------------------------------------------------------------------------------------

class Skin:
    """A hide over boughs from side to side: a tunnel along z, given by its half width, its height and how square its arch is at every place q along it. Its
    arches fan out: lean(q) is how far forward one stands at the height of LEAN over its feet. A point of it is (q, s), s how far round from its ridge (to
    the right positive); line: its outline there, the corners in it as sharp as they are given; ribs: where a bough lifts it, [(q, how high)]; mouth: a
    round hole in it, (q, s, r)."""
    FOOT, LEAN, ROUND = 3.0, 13.0, 13.5         # the height the arches are measured from; and what lean and s are told by

    def __init__(self, wide, high, square, lean, line, thick=0.95, lip=1.75, ribs=(), mouth=None):
        self.wide, self.high, self.square, (self.c0, self.c1), self.thick, self.lip = wide, high, square, lean, thick, lip
        self.outline, self.ribs, self.mouth = Outline(line), ribs, mouth

    def line(self, q, s):
        """How far a point is out of the hide: past its edge, or in its mouth."""
        o = self.outline(q, s)
        if self.mouth is None:
            return o
        mq, ms, mr = self.mouth
        return np.maximum(o, mr - np.hypot(q - mq, s - ms))

    def _radius(self, a, q):
        n = self.square(q)
        r = ((np.abs(np.cos(a)) / self.wide(q)) ** n + (np.abs(np.sin(a)) / self.high(q)) ** n) ** (-1 / n)
        return r + sum(h / (1 + ((q - at) / 0.85) ** 2) for at, h in self.ribs)

    def _place(self, P):
        """(q, s) of game points, and their height over the skin."""
        h = (P[:, 1] - 7) / self.LEAN
        q = (P[:, 2] - self.c0 * h) / np.maximum(1 + self.c1 * h, 0.4)
        y = P[:, 1] - self.FOOT
        a = np.arctan2(np.maximum(y, 0.02), P[:, 0])
        return q, (a - math.pi / 2) * self.ROUND, np.hypot(P[:, 0], y) - self._radius(a, q)

    def at(self, q, s, out=0.0):
        """The game point of (q, s), out over the skin."""
        a, q_ = np.array([s / self.ROUND + math.pi / 2]), np.array([float(q)])
        r = float(self._radius(a, q_)[0]) + out
        x, y = r * math.cos(a[0]), self.FOOT + r * math.sin(a[0])
        return V((x, y, q + (self.c0 + self.c1 * q) * (y - 7) / self.LEAN))

    def rim(self, s, end, inside=0.6, out=0.0):
        """The game point at s on its front (end 1) or its hind (-1) edge, or inside it by that much."""
        q = np.arange(-40, 24, 0.05)
        q = q[self.outline(q, np.full(len(q), float(s))) < -inside]
        return self.at(q.max() if end > 0 else q.min(), s, out)

    def hem(self, line, every=1.5, over=0.5):
        """Where stitches go round its edge: for each the three points of a thread from its upper side round the edge to its lower one, along a stretch of
        its outline [(q, s)]."""
        p = np.array(line, float)
        at = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        out = []
        for d in np.arange(every / 2, at[-1], every):
            q, s = (np.interp(d + K.RNG.uniform(-0.2, 0.2), at, p[:, i]) for i in (0, 1))
            e = 0.05
            g = np.array([float(self.outline(np.array([q + a]), np.array([s + b]))[0] - self.outline(np.array([q - a]), np.array([s - b]))[0]) for a, b in ((e, 0), (0, e))])
            g = g / max(np.linalg.norm(g), 1e-6)
            place = lambda k, o: self.at(q + g[0] * k, s + g[1] * k, o)
            out.append([place(-1.7, 0.36), place(-0.75, over + 0.3), place(0.12, over), place(0.3, -0.1), place(-0.6, -over - 0.3)])
        return out

    def finger(self, corner, back, out=0.0):
        """The game point in the middle of a corner's finger, back from its end."""
        a = np.linspace(0, math.tau, 181)
        q, s = corner[0] + back * np.cos(a), corner[1] + back * np.sin(a)
        i = int(np.argmin(self.outline(q, s)))
        return self.at(q[i], s[i], out)

    def pour(self, name, m, tris=6500, mat="other", inside="frame", light=1.0, uneven=0.16, cell=0.30):
        waver, e = K._waves(K.RNG.randrange(1 << 30), 9), 0.08

        def sheet(P):
            f = self._place(P)[2]
            g = np.stack([self._place(P + d)[2] - f for d in np.eye(3) * e], 1) / e
            return f / np.maximum(np.sqrt((g ** 2).sum(1)), 0.5)

        def dist(P):
            q, s, _ = self._place(P)
            h, o = sheet(P) + uneven * waver(P), self.line(q, s)
            d = np.maximum(np.abs(h) - self.thick / 2, o)
            return K._join(d, np.hypot(h, o + self.lip * 0.35) - self.lip / 2, 0.7)
        size = np.array(self.outline.table.shape) * self.outline.cell - 18
        at = [self.at(self.outline.lo[0] + 9 + size[0] * u, self.outline.lo[1] + 9 + size[1] * v, o) for u in np.linspace(0, 1, 9) for v in np.linspace(0, 1, 9) for o in (-2, 2)]
        lo, hi = np.min(at, 0), np.max(at, 0)

        def dress(P, tri):
            mid = P[tri].mean(1)
            q, s, _ = self._place(mid)
            under = (sheet(mid) < 0) & (self.line(q, s) < -self.lip * 0.75)
            return [m[inside] if u else m[mat] for u in under]
        return [K._poured(name, dist, lo, hi, tris, dress, cell=cell, light=light, tops=[float(hi[1])])]


# --- on a skin ----------------------------------------------------------------------------------------------------------------------------------

class Cast:
    """Built parts as something to set others on: the game point where a ray from at the way it goes first meets their skin, deep under it."""

    def __init__(self, parts):
        p, t = [], []
        for ob in parts:
            k = len(p)
            p += [V((-v.co.x, v.co.z, v.co.y)) for v in ob.data.vertices]
            t += [[k + i for i in f.vertices] for f in ob.data.polygons]
        self.tree = BVHTree.FromPolygons(p, t)

    def __call__(self, at, way, deep=0.0):
        d = V(way).normalized()
        hit = self.tree.ray_cast(V(at), d)[0]
        if hit is None:
            raise ValueError(f"nothing to set on from {tuple(round(c, 1) for c in at)} along {tuple(round(c, 2) for c in d)}")
        return hit + d * deep


def bough(name, m, points, r0, r1=None, n=4, sides=7, mat=None, knots=0.12, wild=0.12, tone=1.0):
    """A pole of the kit along a path of its own: r0 thick at its first point, r1 at its last, with knots and a little unrest."""
    x, path = Mould(name), [V(p) for p in through(points, n)]
    r1 = r0 * 0.55 if r1 is None else r1
    k = len(path) - 1
    path = [p + V((K.RNG.uniform(-1, 1), K.RNG.uniform(-1, 1), K.RNG.uniform(-1, 1))) * wild * (0 < i < k) for i, p in enumerate(path)]
    radii = [(r0 + (r1 - r0) * i / k) * (1 + K.RNG.uniform(0.4, 1.5) * knots if i % 3 == 1 else 1 - K.RNG.uniform(0, 0.6) * knots) for i in range(k + 1)]
    rings, _ = K._sweep(path, radii, sides)
    x.loft(rings, mat or m["pole"], tones=[K._mul(K._off(0.12), tone) for _ in rings], caps_tone=(1.4, 1.4))
    return [x.done()]


def binding(name, m, at, axis, r, turns=4, wide=0.55, squash=1.0, up=None, mat=None, light=0.7, on=None, sides=10):
    """Turns of cord drawn round a bundle at at along axis, r its half height along up and r * squash its half width. on: the Cast it lies on, taut over
    its hollows."""
    x = Mould(name)
    ex, ey, w = K._axes(axis, up)
    p, mat = V(at), mat or m["rope"]
    for i in range(turns):
        c, k, t = p + w * ((i - (turns - 1) / 2) * wide * 0.92), K._off(0.04), K.RNG.uniform(-0.12, 0.12)
        ways = [ex * math.cos(math.tau * j / sides) + ey * math.sin(math.tau * j / sides) for j in range(sides)]
        far = [k / math.hypot(u.dot(ex) / (r * squash), u.dot(ey) / r) for u in ways]
        if on:
            hits = [on.tree.ray_cast(c + u * f * 1.7, -u)[0] for u, f in zip(ways, far)]
            near = [min(max((h - c).length, 0.6 * f), 1.6 * f) if h else f for h, f in zip(hits, far)]
            far = [max(n, 1.6 * near[j - 1] * near[(j + 1) % sides] / (near[j - 1] + near[(j + 1) % sides])) for j, n in enumerate(near)]
        rings = [[c + w * (along * wide + t * u.dot(ey)) + u * (f + grow) for u, f in zip(ways, far)] for along, grow in ((-0.5, -0.06), (0, 0.24), (0.5, -0.06))]
        x.loft(rings, mat, (False, False), tones=[0.5 * light, K._off(0.1) * 1.05 * light, 0.5 * light])
    return [x.done()]


def goods(name, m, at, size, turn=0.0, lean=0.0, mat=None, seed=1):
    """A bundle: a soft bag of goods lying at at (the middle of its underside), size its length along, height and depth, turned about its upright (degrees)
    and tied round twice."""
    l, h, w = size
    rng = np.random.default_rng(seed)
    x, a = Mould(name), math.radians(turn)
    ex = V((math.cos(a), math.sin(math.radians(lean)), -math.sin(a))).normalized()
    ez = ex.cross(V((0, 1, 0))).normalized()
    ey = ez.cross(ex).normalized()
    ey = ey if ey.y > 0 else -ey
    c, rings, tones = V(at) + ey * h / 2, [], []
    for t, k, tone in ((-0.5, 0.34, 0.75), (-0.45, 0.72, 0.95), (-0.25, 1.0, 1.08), (-0.2, 0.86, 0.7), (-0.15, 0.98, 1.0), (0.0, 1.04, 1.12), (0.17, 0.98, 1.0), (0.22, 0.85, 0.7), (0.27, 1.0, 1.08), (0.44, 0.7, 0.95), (0.5, 0.3, 0.75)):
        rings.append([c + ex * t * l + (ez * math.cos(math.tau * i / 9) * w / 2 + ey * math.copysign(abs(math.sin(math.tau * i / 9)) ** 0.8, math.sin(math.tau * i / 9)) * h / 2) * k * (1 + rng.uniform(-0.05, 0.05)) for i in range(9)])
        tones.append(tone)
    x.loft(rings, mat or m["canvas"], tones=tones)
    for t in (-0.2, 0.22):
        x.loft([[c + ex * (t * l + d) + (ez * math.cos(math.tau * i / 9) * w / 2 + ey * math.sin(math.tau * i / 9) * h / 2) * (0.88 + g) for i in range(9)] for d, g in ((-0.22, 0), (0, 0.08), (0.22, 0))], m["rope"], (False, False), tones=[0.45, 0.75, 0.45])
    return [x.done()]


def taut(u, v):
    """The height over places u of a string drawn tight over heights v."""
    keep = []
    for p in zip(u, v):
        while len(keep) > 1 and (keep[-1][0] - keep[-2][0]) * (p[1] - keep[-2][1]) >= (keep[-1][1] - keep[-2][1]) * (p[0] - keep[-2][0]):
            keep.pop()
        keep.append(p)
    return np.interp(u, *np.array(keep).T)


def cord(x, points, r, mat, tone=0.8, sides=5):
    """A cord through points."""
    rings, _ = K._sweep([V(p) for p in points], [r] * len(points), sides)
    x.loft(rings, mat, tones=[tone * K._off(0.06)] * len(rings))


def net(name, m, on, side, zs, ys, r=0.13, across=(), mat=None):
    """Cords drawn tight over goods that hang on a boat's side (side 1 the left): one upright at every z of zs from the height ys[0] down to ys[1], and one along
    at every height of across; on is the Cast of the goods and the side."""
    x, mat = Mould(name), mat or m["rope"]
    out = lambda y, z: side * on((side * 40, y, z), (-side, 0, 0)).x
    y = np.linspace(ys[1], ys[0], 13)
    for z in zs:
        d = taut(y, [out(b, z) for b in y])
        cord(x, [(side * (d[0] - 0.4), y[0], z), *((side * (a + 0.08), b, z) for a, b in zip(d, y)), (side * (d[-1] - 0.4), y[-1], z)], r, mat)
    z = np.linspace(min(zs), max(zs), 17)
    for h in across:
        d = taut(z, [out(h, c) for c in z])
        cord(x, [(side * (a + 0.2), h + 0.12 * math.sin(c * 1.7 + h), c) for a, c in zip(d, z)], r, mat)
    return [x.done()]


def stays(name, m, a, b, n=4, cross=2, sag=0.02, r=0.15, mat=None):
    """Lines spanned from one edge to another (lists of game points, as the kit's web), as cords with short ones knotted between them."""
    x, mat = Mould(name), mat or m["rope"]

    def along(points, t):
        p = np.array([tuple(q) for q in points])
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        return V(tuple(np.interp(t * d[-1], d, p[:, i]) for i in range(3)))
    rows = []
    for i in range(n):
        t = i / max(1, n - 1)
        p, q = along(a, t), along(b, t)
        rows.append([p.lerp(q, k / 5) - V((0, 4 * sag * (q - p).length * k / 5 * (1 - k / 5), 0)) for k in range(6)])
        cord(x, rows[-1], r * K._off(0.1), mat)
    for u, v in zip(rows, rows[1:]):
        for k in range(cross):
            t = (k + K.RNG.uniform(0.6, 1.1)) / (cross + 0.5) * 5
            i = min(4, int(t))
            p, q = (w[i].lerp(w[i + 1], t - i) for w in (u, v))
            cord(x, [p, q], r * 0.8, mat, sides=4)
    return [x.done()]


def patch(name, m, on, at, way, size, mat, seed=1, thick=0.2):
    """A piece sewn on: about size (across, up), drawn out to its four corners, round the place where a ray from at the way it goes meets a skin, and the
    thread round it."""
    x, rng, w = Mould(name), np.random.default_rng(seed), V(way).normalized()
    ex, ey, _ = K._axes(-w)
    corners = [(a * rng.uniform(0.86, 1.08), b * rng.uniform(0.82, 1.1)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    edge = []
    for (a, b), (c, d) in zip(corners, corners[1:] + corners[:1]):
        for t in (0.05, 0.35, 0.65, 0.95):
            k = 1 - 0.13 * math.sin(math.pi * t)
            edge.append(((a + (c - a) * t) * k * size[0] / 2, (b + (d - b) * t) * k * size[1] / 2))
    n, lie = len(edge), lambda u, v, up: on(V(at) + ex * u + ey * v, w, -up)
    rings = [[lie(u * k, v * k, up) for u, v in edge] for k, up in ((1.0, -0.12), (0.985, thick), (0.7, thick + 0.05), (0.36, thick + 0.05), (0.04, thick + 0.05))]
    x.loft(rings, mat, (False, True), tones=[0.4, 0.8, 0.7, 0.68, 0.7])
    for i in range(n):
        t = rng.uniform(0.3, 0.7)
        u, v = (edge[i][k] + (edge[(i + 1) % n][k] - edge[i][k]) * t for k in (0, 1))
        q = math.hypot(u, v)
        cord(x, [lie(u * (1 + d / q), v * (1 + d / q), up) for d, up in ((-0.45, thick + 0.04), (0.02, thick + 0.1), (0.3, 0.03))], 0.07, m["rope"], 0.7, 4)
    return [x.done()]


# --- what one lashes on it --------------------------------------------------------------------------------------------------------------------

def sling(name, m, x0, x1, bars, r, mat, sag=0.35, hang=1.7, n=7):
    """A hide laid over two bars that run across the boat, [(their middle's height, z)], r thick, from x0 to x1: slack between them, its ends hanging down
    before the one and behind the other."""
    (y0, z0), (y1, z1) = bars
    rings, t = [], 0.24
    for i in range(n + 1):
        k = i / n
        low = [hang * (0.55 + 0.45 * math.sin(math.pi * min(max(k, 0.08), 0.92))) * K.RNG.uniform(0.72, 1.22) for _ in (0, 1)]
        dip, x = sag * K.RNG.uniform(0.8, 1.15), x0 + (x1 - x0) * k + K.RNG.uniform(-0.2, 0.2) * (0 < i < n)
        over = [(y0 - low[0], z0 - r - 0.14), (y0, z0 - r - 0.10), (y0 + 0.72 * r, z0 - 0.72 * r), (y0 + r + 0.04, z0), (y0 + r - dip * 0.8, z0 + 0.3 * (z1 - z0)),
                (y1 + r - dip * 0.9, z0 + 0.7 * (z1 - z0)), (y1 + r + 0.04, z1), (y1 + 0.72 * r, z1 + 0.72 * r), (y1, z1 + r + 0.10), (y1 - low[1], z1 + r + 0.14)]
        top = [V((x, y, z)) for y, z in over]
        way = [(top[min(j + 1, 9)] - top[max(j - 1, 0)]).normalized() for j in range(10)]
        rings.append([p + V((0, w.z, -w.y)) * t for p, w in zip(top, way)] + [p for p in reversed(top)])
    x = Mould(name)
    x.loft(rings, mat, tones=[0.85] + [K._off(0.1) for _ in range(n - 1)] + [0.85], side=[0.8, 0.9, 1.05, 1.0, 0.95, 1.0, 1.1, 1.0, 0.8, 0.9] + [0.6] * 10)
    return [x.done()]


def drape(name, m, on, half, us, zs, foot, r=0.13, slack=0.25, mat=None):
    """A net drawn over a heap half(z) wide to each side: a cord along every one of us (a share of half) and one across at every one of zs, knotted where they
    cross, resting on what on (a Cast) has under them and going down to the height foot at the net's edges, where a thicker one runs round."""
    x, mat, sub = Mould(name), mat or m["rope"], 3
    fine = lambda a: np.interp(np.arange((len(a) - 1) * sub + 1) / sub, np.arange(len(a)), a)
    fu, fz = fine(us), fine(zs)
    reach = np.array([half(w) for w in fz])

    def under(u, w):
        hit = on.tree.ray_cast(V((u, 40, w)), V((0, -1, 0)))[0]
        return max(foot, hit.y + 0.12) if hit else foot
    raw = np.array([[under(u * q, w) for q, w in zip(reach, fz)] for u in fu])
    raw[[0, -1], :], raw[:, [0, -1]] = foot, foot
    knots = raw[::sub, ::sub].copy()
    line = lambda at, v: np.maximum(taut(at, v) * (1 - slack) + v * slack, v)
    along = lambda i: line(fz, np.maximum(raw[i * sub], np.interp(fz, zs, knots[i])))
    over = lambda j: line(fu * reach[j * sub], np.maximum(raw[:, j * sub], np.interp(fu, us, knots[:, j])))
    for _ in range(3):              # both families meet at their knots
        a = np.stack([along(i)[::sub] for i in range(len(us))])
        b = np.stack([over(j)[::sub] for j in range(len(zs))], 1)
        knots = np.maximum(a, b)
        knots[[0, -1], :], knots[:, [0, -1]] = foot, foot
    for i in range(1, len(us) - 1):
        cord(x, [(fu[i * sub] * q, y, w) for q, y, w in zip(reach, along(i), fz)], r, mat, 0.9, 4)
    for j in range(1, len(zs) - 1):
        cord(x, [(u * reach[j * sub], y, fz[j * sub]) for u, y in zip(fu, over(j))], r, mat, 0.9, 4)
    q0, q1 = half(zs[0]), half(zs[-1])
    rim = [(u * q0, zs[0]) for u in us] + [(half(w), w) for w in zs[1:]] + [(u * q1, zs[-1]) for u in us[::-1][1:]] + [(-half(w), w) for w in zs[::-1][1:]]
    cord(x, [(u, foot + K.RNG.uniform(-0.05, 0.12), w) for u, w in rim], r * 1.6, mat, 0.8, 5)
    return [x.done()]


def board(x, a, b, w, t, out, mat, shade=1.0, n=3):
    """A split bough from a to b, w wide and t thick, its round side to out, its ends cut askew."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    o = V(out)
    o = (o - d * o.dot(d)).normalized()
    c, rings = d.cross(o), []
    for j in range(n + 1):
        k, q = j / n, w / 2 * K.RNG.uniform(0.9, 1.06)
        askew = K.RNG.uniform(-0.28, 0.28) if j in (0, n) else 0.0
        p = a.lerp(b, k) + c * K.RNG.uniform(-0.06, 0.06) * w * (0 < j < n)
        rings.append([p + c * u * q + o * v * t + d * askew * u * w * 0.5 for u, v in ((-1, 0), (-1, 0.55), (-0.5, 1), (0.5, 1), (1, 0.55), (1, 0))])
    x.loft(rings, mat, tones=[K._off(0.1) for _ in rings], side=[0.7, 0.95, 1.1, 0.95, 0.7, 0.65], shade=K._mul(K._off(0.16), shade), caps_tone=(1.3, 1.3))


def framed(name, m, feet, tops, out, mat, low=0.3, by=0.5):
    """A hide laced into a frame of four boughs: two posts from feet to tops, a bar across them at their heads and one at low of their height. The hide lies by
    in from them, pulled out to every thread and slack between two; its face to out."""
    f, t, o = [V(p) for p in feet], [V(p) for p in tops], V(out).normalized()
    parts = [ob for i in (0, 1) for ob in bough(f"{name}_post{i}", m, [f[i], f[i].lerp(t[i], 0.5) + o * 0.12, t[i] + (t[i] - f[i]).normalized() * 0.9], 0.52, 0.38, 2, 6, wild=0.04)]
    at = lambda i, k: f[i].lerp(t[i], k)
    bars = [(at(0, low), at(1, low)), (at(0, 0.94), at(1, 0.94))]
    for i, (a, b) in enumerate(bars):
        e = (b - a).normalized()
        parts += bough(f"{name}_bar{i}", m, [a - e * 0.9 + o * 0.35, a.lerp(b, 0.5) + o * 0.42, b + e * 0.9 + o * 0.35], 0.4, 0.34, 2, 6, wild=0.04)
    (c00, c10), (c01, c11) = bars
    wide, high = (c10 - c00).length, (c01 - c00).length
    nu, nv = 3 * max(2, round(wide / 1.9)), 3 * max(2, round(high / 1.9))
    edge = lambda n: [by + (K.RNG.uniform(0.2, 0.36) if i % 3 else K.RNG.uniform(-0.05, 0.12)) for i in range(n + 1)]
    left, right, foot, head = edge(nv), edge(nv), edge(nu), edge(nu)

    def skin(i, j, up=0.0, more=0.0):
        """The hide's point i of nu along it and j of nv up it; more: that much further in from the frame."""
        l, r, d, h = left[j] + more, wide - right[j] - more, foot[i] + more, high - head[i] - more
        u, v = (l + (r - l) * i / nu) / wide, (d + (h - d) * j / nv) / high
        return c00.lerp(c10, u).lerp(c01.lerp(c11, u), v) + o * (0.3 + 0.4 * math.sin(math.pi * i / nu) * math.sin(math.pi * j / nv) + up)
    x = Mould(f"{name}_hide")
    rings = [[skin(i, j, 0.12) for j in range(nv + 1)] + [skin(i, j, -0.12) for j in range(nv, -1, -1)] for i in range(nu + 1)]
    x.loft(rings, mat, tones=[0.72] + [K._off(0.06) for _ in range(nu - 1)] + [0.72], side=[0.76] + [1.0] * (nv - 1) + [0.76] + [0.65] * (nv + 1))
    threads = [(0, j, c00.lerp(c01, j / nv)) for j in range(0, nv + 1, 3)] + [(nu, j, c10.lerp(c11, j / nv)) for j in range(0, nv + 1, 3)]
    threads += [(i, 0, c00.lerp(c10, i / nu)) for i in range(3, nu, 3)] + [(i, nv, c01.lerp(c11, i / nu)) for i in range(3, nu, 3)]
    for i, j, q in threads:
        e, inner = skin(i, j), skin(i, j, 0.16, 0.42)
        d = (q - e).normalized()
        q = q + o * (0.38 if j in (0, nv) else 0.0)
        cord(x, [inner, e + o * 0.2, q - d * 0.1 + o * 0.5, q + d * 0.5 + o * 0.05], 0.085, m["rope"], 0.8, 4)
    return parts + [x.done()]


def shield(name, m, at, out, up, size, mat, hang=()):
    """A shield: a long hide drawn stiff over one stick that goes past both its ends, the thread that holds it across the stick at four places; hang: the
    points it is tied to, behind it."""
    ex, ey, o = K._axes(out, up)
    (w, h), p, x = size, V(at), Mould(name)
    dome = lambda s, t: 0.55 * (1 - 0.7 * s * s) * (1 - 0.6 * t * t)
    half = lambda t: w / 2 * max(0.06, 1 - abs(t) ** 2.3) ** 0.55
    rows, across = [-1 + 2 * i / 9 for i in range(10)], (-1, -0.55, 0, 0.55, 1)
    rings = []
    for t in rows:
        q = half(t) * K.RNG.uniform(0.95, 1.05)
        line = [(s * q, t * h / 2, dome(s, t)) for s in across]
        rings.append([p + ex * a + ey * b + o * (c + 0.13) for a, b, c in line] + [p + ex * a + ey * b + o * (c - 0.13) for a, b, c in reversed(line)])
    x.loft(rings, mat, tones=[0.65] + [K._off(0.1) for _ in range(8)] + [0.65], side=[0.8, 1.05, 1.05, 0.8, 0.55] + [0.65] * 5)
    for t in (-0.66, -0.24, 0.2, 0.62):
        c = p + ey * (t * h / 2) + o * dome(0, t)
        cord(x, [c - ex * 0.75 + o * 0.1, c - ex * 0.4 + o * 0.5, c + ey * 0.12 + o * 0.86, c + ex * 0.4 + o * 0.5, c + ex * 0.75 + o * 0.1], 0.1, m["rope"], 0.8, 4)
    for q in hang:
        cord(x, [p + ey * h * 0.22, V(q)], 0.11, m["rope"], 0.75, 4)
    return [x.done()] + bough(f"{name}_stick", m, [p - ey * (h / 2 + 1.0) + o * 0.3, p + o * 0.92, p + ey * (h / 2 + 1.4) + o * 0.3], 0.36, 0.26, 3, 6, wild=0.03)
