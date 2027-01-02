"""Soft lumps as distance fields: a function of points (an array, one a row) to how far each is from the skin, negative inside."""
import math

import numpy as np
from mathutils import Matrix

from kits.castkit.base import CORNER, LIP
from kits.mouldkit import V, _dir, Frame


class Lump:
    """One lump of a casting: how far game points (an array, one a row) are from its skin, negative inside, and the box it lies in. mat: the key
    of its material in the dictionary, None the casting's own."""

    def __init__(self, fn, lo, hi, mat=None):
        self.fn, self.lo, self.hi, self.mat = fn, np.minimum(lo, hi), np.maximum(lo, hi), mat

    def __call__(self, P):
        return self.fn(P)


def _turn3(turn):
    """The axes of a turn (nose up, nose to the left, roll; degrees) as the columns of an array."""
    p, y, r = (math.radians(a) for a in turn)
    return np.array(Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(-p, 3, "X") @ Matrix.Rotation(r, 3, "Z"))


def box(at, size, turn=(0, 0, 0), r=None, taper=0.0, mat=None):
    """A lump: a block of size (across, up, along) round its middle at, turned (nose up, nose left, roll), its shoulders r round (default a third
    of its smallest side); taper: by which share its front end is smaller (one, or across and up)."""
    c, h, R = np.array(at, float), np.array(size, float) / 2, _turn3(turn)
    r = min(h) * 2 / 3 if r is None else min(r, min(h) * 0.98)
    tx, ty = taper if isinstance(taper, (tuple, list)) else (taper, taper)

    def fn(P):
        q = (P - c) @ R
        if tx or ty:
            k = np.clip(q[:, 2] / h[2] * 0.5 + 0.5, 0, 1)
            q = q / np.stack([1 - tx * k, 1 - ty * k, np.ones(len(k))], 1)
        e = np.abs(q) - (h - r)
        return np.sqrt((np.maximum(e, 0) ** 2).sum(1)) + np.minimum(e.max(1), 0) - r
    x = np.abs(R) @ (h * (1 / max(0.2, 1 - min(0, tx)), 1 / max(0.2, 1 - min(0, ty)), 1) if min(tx, ty) >= 0 else h * (1 - min(0, tx), 1 - min(0, ty), 1))
    return Lump(fn, c - x, c + x, mat)


def capsule(a, b, r, r1=None, wide=1.0, mat=None):
    """A lump: a round-ended body from a to b (the middles of its ends), r thick at a and r1 at b; wide: how much wider than high it is."""
    a, b = np.array(a, float), np.array(b, float)
    d, r1 = b - a, r if r1 is None else r1
    long = max(1e-6, float(d @ d))
    w = d / math.sqrt(long)
    side = np.cross((0, 1, 0), w) if abs(w[1]) < 0.95 else np.array((1.0, 0, 0))
    side = side / np.linalg.norm(side)

    def fn(P):
        q = P - a
        t = np.clip(q @ d / long, 0, 1)
        v = q - t[:, None] * d
        if wide != 1:
            v = v - np.outer(v @ side, side) * (1 - 1 / wide)
        return np.sqrt((v ** 2).sum(1)) - (r + (r1 - r) * t)
    m = max(r, r1) * max(1.0, wide)
    return Lump(fn, np.minimum(a, b) - m, np.maximum(a, b) + m, mat)


def drum(at, axis, r, length, soft=None, r1=None, mat=None):
    """A lump: a drum round its middle at, its rims soft (default a third of its smaller measure); r1: its radius at the far end."""
    c, w, r1 = np.array(at, float), np.array(_dir(axis)), r if r1 is None else r1
    s = min(r, r1, length / 2) * 0.62 if soft is None else min(soft, min(r, r1, length / 2) * 0.98)

    def fn(P):
        q = P - c
        t = q @ w
        rho = np.sqrt(np.maximum((q ** 2).sum(1) - t ** 2, 0))
        e0, e1 = rho - (r + (r1 - r) * np.clip(t / length + 0.5, 0, 1) - s), np.abs(t) - (length / 2 - s)
        return np.hypot(np.maximum(e0, 0), np.maximum(e1, 0)) + np.minimum(np.maximum(e0, e1), 0) - s
    x = np.abs(w) * length / 2 + np.sqrt(np.maximum(0, 1 - w ** 2)) * max(r, r1)
    return Lump(fn, c - x, c + x, mat)


def ball(at, r, mat=None):
    """A lump: a ball, or with three radii an egg."""
    c, k = np.array(at, float), np.array(r if isinstance(r, (tuple, list)) else (r, r, r), float)

    def fn(P):
        q = P - c
        k0, k1 = np.sqrt(((q / k) ** 2).sum(1)), np.sqrt(((q / k ** 2) ** 2).sum(1))
        return np.maximum(k0 * (k0 - 1) / np.maximum(k1, 1e-6), -min(k))
    return Lump(fn, c - k, c + k, mat)


def beads(points, r0, r1=None, n=None, mat=None):
    """A lump: a beaded limb poured into the body; n swellings a stretch (default by its thickness)."""
    pts, r1 = [np.array(p, float) for p in points], r0 if r1 is None else r1
    lens = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    at = np.concatenate([[0], np.cumsum(lens)])

    def fn(P):
        out = None
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            q, d = P - a, b - a
            t = np.clip(q @ d / max(1e-6, lens[i] ** 2), 0, 1)
            r = r0 + (r1 - r0) * (at[i] + t * lens[i]) / at[-1]
            c = n or max(1, round(lens[i] / (2.9 * (r0 + r1) / 2)))
            e = np.sqrt(((q - t[:, None] * d) ** 2).sum(1)) - r * (0.85 + 0.21 * np.abs(np.sin(math.pi * t * c)) ** 0.7)
            out = e if out is None else np.minimum(out, e)
        return out
    m = max(r0, r1) * 1.1
    return Lump(fn, np.min(pts, 0) - m, np.max(pts, 0) + m, mat)


class opening:
    """A hole in a casting: a cockpit, a doorway, a bay, a slot, an eye. at: about where its mouth is (it finds the skin itself, up to 7 units off),
    out: the way it faces, w by h its mouth, deep: how far down its floor lies, lip: how thick the roll round it is (1.2 to 2.5); r: its corners
    (default soft, a full round with r=w / 2), up: its upright, reach: how far over the mouth it cuts lumps that stand in the way; mat: its
    lining's key; through: no floor."""

    def __init__(self, at, out="+y", w=12.0, h=12.0, deep=8.0, lip=LIP, r=None, up=None, reach=4.0, mat="hole", through=False):
        self.f, self.w, self.h, self.deep, self.lip, self.mat, self.reach, self.through = Frame(at, out, up), w, h, deep, lip, mat, reach, through
        self.r = min(w, h) * CORNER if r is None else min(r, w / 2, h / 2)

    def settle(self, body):
        o, n = np.array(self.f.at), np.array(self.f.out)
        t = np.arange(7, -7, -0.1)
        inside = np.nonzero(body(o + t[:, None] * n) < 0)[0]
        shift = float(t[inside[0]]) if len(inside) and inside[0] > 0 else 0.0
        self.o, self.a, self.u, self.n_ = o + n * shift, np.array(self.f.across), np.array(self.f.up), n
        return self

    def flat(self, P):
        """How far out of the mouth's outline a point is, and how far over the mouth."""
        q = P - self.o
        e0, e1 = np.abs(q @ self.a) - (self.w / 2 - self.r), np.abs(q @ self.u) - (self.h / 2 - self.r)
        return np.hypot(np.maximum(e0, 0), np.maximum(e1, 0)) + np.minimum(np.maximum(e0, e1), 0) - self.r, q @ self.n_

    def box(self):
        c = [self.o + self.a * i * (self.w / 2 + self.lip * 1.6) + self.u * j * (self.h / 2 + self.lip * 1.6) + self.n_ * k for i in (-1, 1) for j in (-1, 1) for k in (-self.deep - 1.4, self.lip)]
        return np.min(c, 0), np.max(c, 0)


class field(opening):
    """A quiet thing for a calm surface, given among a casting's openings: a shallow recessed field of w by h, sunk by deep, in one thick lip (about at,
    facing out; it follows the curve of the lump)."""

    def __init__(self, at, out="+y", w=9.0, h=6.0, deep=0.8, lip=1.0, r=None, up=None):
        super().__init__(at, out, w, h, deep, lip, r, up, mat=None)


class holes(field):
    """A quiet thing for a calm surface, given among a casting's openings: a row of n round blind holes of radius r at a pitch along the direction along,
    its middle about at, facing out."""

    def __init__(self, at, out="+y", n=4, r=1.0, pitch=None, along="+z", deep=None, lip=0.7):
        self.n, self.pitch = n, pitch or r * 3.1
        out_, along_ = _dir(out), _dir(along)
        super().__init__(at, out, (n - 1) * self.pitch + 2 * r, 2 * r, deep or r * 1.5, lip, r, along_.cross(out_) * -1 if abs(along_.dot(out_)) < 0.9 else None)

    def flat(self, P):
        q = P - self.o
        u, v = q @ self.a, q @ self.u
        k = np.clip(np.round(u / self.pitch + (self.n - 1) / 2), 0, self.n - 1) - (self.n - 1) / 2
        return np.hypot(u - k * self.pitch, v) - self.r, q @ self.n_


def step(lump, at=0.0, width=5.0, high=0.7, axis="+z", mat=None):
    """A quiet thing for a calm surface, given among a casting's lumps: a broad step of that width running round a lump (one of the others), its middle
    at that game coordinate on axis, standing high out of it."""
    w = np.array(_dir(axis))
    i = int(np.argmax(np.abs(w)))
    e = high * 0.6

    def fn(P):
        a, b = lump(P) - high, np.abs(P[:, i] - at) - width / 2
        return np.minimum(np.maximum(a, b), -e) + np.hypot(np.maximum(a + e, 0), np.maximum(b + e, 0))
    lo, hi = lump.lo - high, lump.hi + high
    lo[i], hi[i] = max(lo[i], at - width / 2), min(hi[i], at + width / 2)
    l = Lump(fn, lo, hi, mat or lump.mat)
    l.crisp = True
    return l


def _join(a, b, k):
    """Two distances run together with a fillet of k."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def _waves(seed, size, n=8):
    """A slow unevenness of about -1 to 1, its waves about size long."""
    rng = np.random.default_rng(seed)
    k = rng.normal(size=(n, 3))
    k = k / np.linalg.norm(k, axis=1, keepdims=True) * (math.tau / size) * rng.uniform(0.6, 1.5, (n, 1))
    ph = rng.uniform(0, math.tau, n)
    return lambda P: np.sin(P @ k.T + ph).sum(1) / math.sqrt(n)


def on(body, at, out="+y", straight=False):
    """The Frame on a body's skin, to set an eye, a bell, a lamp on it: body is a casting's list of lumps, or the sections of a cowl; the skin is looked
    for from outside through the game point at, along out. It faces the way the skin does there (straight: the way out says)."""
    if isinstance(body, (tuple, list)) and not isinstance(body[0], Lump):
        fn = _sections(body)[0]
    else:
        lumps = list(body) if isinstance(body, (tuple, list)) else [body]
        fn = lambda P: np.min([l(P) for l in lumps], 0)
    o, n = np.array(V(at)), np.array(_dir(out))
    t = np.arange(30, -30, -0.1)
    inside = np.nonzero(fn(o + t[:, None] * n) < 0)[0]
    p = o + n * (float(t[inside[0]]) if len(inside) else 0.0)
    g = V(_slope(fn, p[None])[0])
    return Frame(p, out if straight or g.length < 1e-3 else g.normalized())


def _slope(field, P, e=0.12):
    """Which way a field rises fastest at some points, and how fast."""
    g = np.stack([field(P + d) - field(P - d) for d in np.eye(3) * e], 1) / (2 * e)
    return g


def _sections(sections, open_top=False):
    """The field of a body along z from its sections [(z, half width, bottom, top, squareness)], its ends rounded off."""
    s = np.array(sorted([(tuple(q) + (2.6,))[:5] for q in sections]), float)
    if open_top:
        s[:, 3] = 2 * s[:, 3] - s[:, 2]
    z0, z1 = s[0, 0], s[-1, 0]

    def fn(P):
        z = np.clip(P[:, 2], z0, z1)
        w, y0, y1, n = (np.interp(z, s[:, 0], s[:, i]) for i in (1, 2, 3, 4))
        h, yc = np.maximum((y1 - y0) / 2, 0.05), (y0 + y1) / 2
        x, y = np.abs(P[:, 0]) / w + 1e-5, np.abs(P[:, 1] - yc) / h + 1e-5
        k = (x ** n + y ** n) ** (1 / n)
        g = np.hypot(x ** (n - 1) / w, y ** (n - 1) / h) * k ** (1 - n)
        d = np.maximum((k - 1) / np.maximum(g, 1e-6), -np.minimum(w, h))
        e = np.maximum(P[:, 2] - z1, z0 - P[:, 2])
        r = np.minimum(w, h) * 0.55
        return np.minimum(np.maximum(d, e), -r) + np.hypot(np.maximum(d + r, 0), np.maximum(e + r, 0))
    w = s[:, 1].max()
    return fn, np.array((-w, s[:, 2].min(), z0)), np.array((w, s[:, 3].max(), z1)), s
