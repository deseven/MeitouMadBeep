"""What the Strider is tied together with, what it carries and what it hides behind, for build.py: thick rope drawn round any crossing of poles, taut
cords, the net hung under a frame or drawn over a heap, the load in it (sacks, a bale, a crock), and screens of hide, of withies and of split boughs. Made with
the hives' kit (nestkit); lists of Blender objects, or parts of a Mould (x)."""
import math

import numpy as np
from mathutils.bvhtree import BVHTree

from kits import nestkit as wk
from kits.nestkit import Mould, V
from kits.nestkit import _off


# --- paths ----------------------------------------------------------------------------------------------------------------------------------

def smooth(points, steps=4, bend=1e9):
    """A bough's bent path; bend: how far from a corner its bend begins (a small one leaves a knee)."""
    return wk._bent([V(p) for p in points], bend, steps)


def along(path, t):
    """The point at the share t of a path's length."""
    lens = [(b - a).length for a, b in zip(path, path[1:])]
    t = min(max(t, 0.0), 1.0) * sum(lens)
    for a, b, l in zip(path, path[1:], lens):
        if t <= l:
            return a.lerp(b, t / max(l, 1e-6))
        t -= l
    return path[-1].copy()


def way(path, t, e=0.03):
    """The direction of a path at the share t of its length."""
    return (along(path, t + e) - along(path, t - e)).normalized()


def nearest(path, p):
    """The share of a path's length at which it is nearest to a point."""
    p = V(p)
    return min((i / 200 for i in range(201)), key=lambda t: (along(path, t) - p).length)


# --- rope -----------------------------------------------------------------------------------------------------------------------------------

def _hull(points):
    """The convex outline of flat points, counter-clockwise."""
    pts = sorted({(round(x, 5), round(y, 5)) for x, y in points})

    def half(ps):
        out = []
        for p in ps:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def _even(outline, n):
    """n points at even steps along a closed outline, from the place beside its middle on."""
    cx, cy = (sum(p[k] for p in outline) / len(outline) for k in (0, 1))
    at = 0
    for i, (p, q) in enumerate(zip(outline, outline[1:] + outline[:1])):
        if (p[1] < cy) != (q[1] < cy):
            t = (cy - p[1]) / (q[1] - p[1])
            x = p[0] + (q[0] - p[0]) * t
            if x > cx:
                at, start = i, (x, cy)
                break
    ring = [start] + outline[at + 1:] + outline[:at + 1] + [start]
    lens = [math.dist(p, q) for p, q in zip(ring, ring[1:])]
    out, i, gone = [], 0, 0.0
    for k in range(n):
        d = sum(lens) * k / n
        while d > gone + lens[i]:
            gone, i = gone + lens[i], i + 1
        t = (d - gone) / max(lens[i], 1e-9)
        out.append(tuple(a + (b - a) * t for a, b in zip(ring[i], ring[i + 1])))
    return out


def bind(x, mat, at, normal, sticks, turns=3, thick=0.30, pitch=0.54, n=14):
    """Turns of thick rope drawn tight round sticks [(point, way, radius)] side by side or crossing: each turn lies in a plane square to normal, and runs
    round the outline the sticks have in it."""
    o, w = V(at), wk._dir(normal)
    ex, ey, _ = wk._axes(w)

    def ring(t, out):
        flat = []
        for p, a, r in sticks:
            p, a = V(p), V(a).normalized()
            u, v, _ = wk._axes(a)
            for i in range(20):
                q = p + (u * math.cos(math.tau * i / 20) + v * math.sin(math.tau * i / 20)) * (r + out)
                q = q + a * ((o + w * t - q).dot(w) / a.dot(w)) - o
                flat.append((q.dot(ex), q.dot(ey)))
        return [o + w * t + ex * a + ey * b for a, b in _even(_hull(flat), n)]
    _turns(x, mat, ring, turns, thick, pitch)


def cuff(name, m, skin, at, axis, reach, turns=3, thick=0.42, pitch=0.68, n=15):
    """Turns of thick rope drawn round a sleeve of skin (a Lump, no thicker than reach there), tight on its folds."""
    x, o, w, far = Mould(name), V(at), wk._dir(axis), np.linspace(0.4, reach, 48)
    ex, ey, _ = wk._axes(w)

    def ring(t, out):
        flat = []
        for i in range(24):
            c, s = math.cos(math.tau * i / 24), math.sin(math.tau * i / 24)
            free = np.nonzero(skin(np.array(o + w * t) + far[:, None] * np.array(ex * c + ey * s)) > 0)[0]
            q = (far[free[0]] if len(free) else reach) + out
            flat.append((q * c, q * s))
        return [o + w * t + ex * a + ey * b for a, b in _even(_hull(flat), n)]
    _turns(x, m["cord"], ring, turns, thick, pitch)
    return [x.done()]


def _turns(x, mat, ring, turns, thick, pitch):
    """The rope itself: ring(t, out) is the outline at the place t along the binding, out from what it is tied round."""
    rings, tones = [], []
    for i in range(turns):
        c, h = (i - (turns - 1) / 2) * pitch, thick * _off(0.08)
        rings += [ring(c - pitch / 2, thick * 0.35 if i else -0.05), ring(c - pitch * 0.24, h), ring(c + pitch * 0.24, h)]
        tones += [0.5, _off(0.05), 1.06 * _off(0.05)]
    x.loft(rings + [ring(turns * pitch / 2, -0.05)], mat, caps=(False, False), tones=tones + [0.5])


def coil(name, m, at, axis, r, turns=3, thick=0.38, end=2.4, n=14, pitch=0.68):
    """Turns of thick rope round one limb, its end hanging."""
    x, p, w = Mould(name), V(at), wk._dir(axis)
    bind(x, m["cord"], p, w, [(p, w, r)], turns, thick, pitch, n)
    if end:
        ex, ey, _ = wk._axes(w)
        k = wk.RNG.uniform(0, math.tau)
        out = ex * math.cos(k) + ey * math.sin(k)
        cord(x, [p + out * (r + thick * 0.6), p + out * (r + thick + 0.35) - V((0, end * 0.45, 0)), p + out * (r + thick) - V((0, end, 0))], 0.2, m["cord"], 4)
    return [x.done()]


def crossed(name, m, p, a, ra, q, b, rb, turns=3, both=True, thick=0.28):
    """The lashing of two poles that cross, p and q the places of their middles, a and b their ways: drawn over the crossing one way and the other."""
    x, a, b = Mould(name), V(a).normalized(), V(b).normalized()
    b = b if a.dot(b) >= 0 else -b
    o = (V(p) + V(q)) / 2
    for i, n in enumerate((a + b, a - b)[:2 if both else 1]):
        bind(x, m["cord"], o, n, [(p, a, ra + 0.05 * i), (q, b, rb + 0.05 * i)], turns, thick)
    return [x.done()]


def cord(x, points, r, mat, sides=5, tone=1.0):
    """One rope through points."""
    rings, _ = wk._sweep([V(p) for p in points], [r] * len(points), sides)
    x.loft(rings, mat, caps=(False, False), tones=[tone * _off(0.06) for _ in rings])


def slack(a, b, sag, n=5):
    """The points of a rope from a to b that hangs through by sag in its middle."""
    a, b = V(a), V(b)
    return [a.lerp(b, i / n) - V((0, 4 * sag * (i / n) * (1 - i / n), 0)) for i in range(n + 1)]


# --- the net and its load -------------------------------------------------------------------------------------------------------------------

class Bag:
    """The hanging of a net between its edges: x from -half to half, z from back to front, its edge as high as edge(u, v) says (u across and v along, -1 to
    1), its middle deep lower."""

    def __init__(self, half, back, front, edge, deep):
        self.half, self.mid, self.long, self.edge, self.deep = half, (back + front) / 2, (front - back) / 2, edge, deep

    def height(self, u, v):
        a, b = np.clip(1 - np.abs(u) ** 3.0, 0, 1), np.clip(1 - np.abs(v) ** 3.0, 0, 1)
        return self.edge(u, v) - self.deep * (a * b) ** 0.55

    def at(self, u, v, out=0.0):
        """The place on the net at u, v, out below it."""
        return V((self.half * u, float(self.height(u, v)) - out, self.mid + self.long * v))

    def over(self, P):
        """How far points are out of the bag, about (negative: in it)."""
        u, v = np.clip(P[:, 0] / self.half, -1, 1), np.clip((P[:, 2] - self.mid) / self.long, -1, 1)
        e = 0.03
        su, sv = (self.height(u + e, v) - self.height(u - e, v)) / (2 * e * self.half), (self.height(u, v + e) - self.height(u, v - e)) / (2 * e * self.long)
        return (self.height(u, v) - P[:, 1]) / np.sqrt(1 + np.clip(su, -6, 6) ** 2 + np.clip(sv, -6, 6) ** 2)

    def net(self, name, mat, strands=13, r=0.19, steps=10):
        """Its strands, both ways across, on the outside of what lies in it."""
        x = Mould(name)
        for s in (-1, 1):
            for i in range(strands):
                c = -1.82 + 3.64 * (i + 0.5 + wk.RNG.uniform(-0.12, 0.12)) / strands
                a, b = (max(-1.0, c - 1), min(1.0, c + 1)), (min(1.0, c + 1), max(-1.0, c - 1))
                n = max(3, round(steps * math.dist(a, b) / 2.6))
                pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
                cord(x, [self.at(u, v * s, 0.1 + 0.05 * s) for u, v in pts], r, mat, 4, _off(0.08))
        return [x.done()]


def folds(P, at, axis, n, seed=0.0):
    """The gathers of skin or cloth round an axis: 1 on their sharp ridges, 0 in the hollows between."""
    o, w = np.array(V(at)), wk._dir(axis)
    ex, ey, _ = wk._axes(w)
    q = P - o
    t = np.arctan2(q @ np.array(ey), q @ np.array(ex))
    return 1 - np.abs(np.sin(n * (t + 0.10 * np.sin(3 * t + seed)) / 2 + seed))


SACK = ((0.0, 0.20), (0.03, 0.62), (0.13, 0.90), (0.30, 1.02), (0.48, 1.0), (0.64, 0.86), (0.77, 0.62), (0.87, 0.36), (0.93, 0.19), (0.97, 0.20), (1.05, 0.36), (1.10, 0.40), (1.04, 0.16))


def sack(name, m, mat, foot, neck, r, bag=None, flat=0.86, sides=14, light=1.0):
    """A full sack from its foot to its tied neck, r thick: drawn into pleats towards the cord, its mouth a frill beyond it; bag: the Bag it fills, which
    gives it its underside; flat: how much it has sagged across."""
    x, a, w = Mould(name), V(foot), V(neck) - V(foot)
    long, w = w.length / 0.95, w.normalized()
    ex, ey, _ = wk._axes(w)
    phase, seen = wk.RNG.uniform(0, 6), []
    for j, (t, q) in enumerate(SACK):
        pleat = min(1.0, max(0.0, (t - 0.50) / 0.35)) * (0.13 if t < 0.95 else 0.08)
        ring = []
        for i in range(sides):
            f = math.tau * i / sides
            k = q * r * (1 + (pleat if i % 2 else -pleat)) * (1 + (0.05 * math.sin(2 * f + phase + 3 * t) + 0.04 * math.sin(3 * f + 2 * phase - 5 * t) if 0.02 < t < 0.8 else 0))
            p = a + w * (t * long + (0.10 * r * math.sin(3 * f + phase) + 0.05 * r * math.sin(5 * f) if t > 1 else 0)) + ex * math.cos(f) * k + ey * math.sin(f) * k * (flat if t < 0.8 else 1)
            if bag is not None:         # beyond the net's edge it lies over the edge
                p.y = max(p.y, float(bag.height(*(min(1.0, max(-1.0, q)) for q in (p.x / bag.half, (p.z - bag.mid) / bag.long)))) + 0.14)
            ring.append(p)
        seen.append(ring)
    tones = [0.7, 0.8, 0.95, 1.0, 1.04, 1.04, 1.0, 0.86, 0.6, 0.55, 0.78, 0.82, 0.4]
    x.loft(seen, mat, tones=[c * light * _off(0.03) for c in tones], caps_tone=(0.7, 0.35))
    tie = a + w * (0.945 * long)
    bind(x, m["cord"], tie, w, [(tie, w, 0.21 * r)], 2, 0.2, 0.36, 9)
    return [x.done()]


def bale(name, m, mat, at, size, turn=(0, 0, 0), straps=3, tris=440):
    """A bale in its wrapping, drawn in by its straps of rope, which go round it square to its length (x)."""
    R, c, h = wk._turn3(turn), np.array(V(at)), np.array(size, float) / 2
    block, waver = wk.box(at, size, turn, r=min(size) * 0.26), wk._waves(wk.RNG.randrange(999), 4.5)
    places = [h[0] * (2 * (i + 0.5) / straps - 1) * 0.92 + wk.RNG.uniform(-0.25, 0.25) for i in range(straps)]

    def dist(P):
        u = (P - c) @ R[:, 0]
        near = np.min([np.abs(u - p) for p in places], 0)
        return block(P) + 0.10 * waver(P) + 0.46 * np.exp(-(near / 0.62) ** 2) - 0.10
    ob = wk._poured(name, dist, block.lo - 0.4, block.hi + 0.4, tris, lambda P, tri: [mat] * len(tri), fine=48)
    x, g = Mould(name + "_straps"), lambda u, v, w: V(c + R @ np.array((u, v, w)))
    for p in places:
        out = [g(p + 0.05 * math.sin(3 * i), b, a) for i, (a, b) in enumerate(wk.rrect(2 * h[2] - 0.62, 2 * h[1] - 0.62, min(size) * 0.22, 3))]
        cord(x, out + out[:2], 0.24, m["cord"], 5)
    for s in (-1, 1):                   # and one the long way, which the others are caught in
        cord(x, [g(u, s * (h[1] - 0.1), wk.RNG.uniform(-0.2, 0.2)) for u in (-h[0] + 0.5, *places, h[0] - 0.5)], 0.2, m["cord"], 4)
    return [ob, x.done()]


def crock(name, m, mat, at, size=1.0, lean=(0.05, 1, 0.03), sides=16):
    """A big round clay jar, 4 high at size 1, a hide tied over its mouth."""
    x, p, w, s = Mould(name), V(at), wk._dir(lean), size
    prof = [(0, 0.78, 0.6), (0.35, 1.22, 0.85), (1.0, 1.72, 0.98), (1.75, 1.93, 1.04), (2.35, 1.72, 1.04), (2.75, 1.34, 0.98), (2.86, 1.24, 0.72), (2.98, 1.26, 1.05), (3.35, 0.96, 0.9)]
    x.turned(p, w, [(a * s, r * s) for a, r, _ in prof], mat, sides, tones=[t * _off(0.04) for *_, t in prof])
    top, rim = p + w * 3.22 * s, []
    ex, ey, _ = wk._axes(w)
    for h, r, wild in ((-0.62, 1.32, 0.16), (-0.12, 1.06, 0.0), (0.28, 1.10, 0.0), (0.46, 0.82, 0.0), (0.5, 0.2, 0.0)):
        rim.append([top + w * (h - wild * (i % 3) * 1.6) * s + (ex * math.cos(math.tau * i / sides) + ey * math.sin(math.tau * i / sides)) * (r + wild * 0.6 * (i % 2)) * s for i in range(sides)])
    x.loft(rim, m["hide"], caps=(False, True), tones=[0.85, 0.7, 1.05, 1.15, 1.15])
    bind(x, m["cord"], top - w * 0.1 * s, w, [(top, w, 1.04 * s)], 2, 0.22, 0.42, sides)
    return [x.done()]


# --- a load heaped on a floor, and the net drawn over it -------------------------------------------------------------------------------------

class Ground:
    """A flat floor at the height y, for sack(bag=...): what lies on it keeps over it."""
    half, mid, long = 1.0, 0.0, 1.0

    def __init__(self, y):
        self.y = y

    def height(self, u, v):
        return self.y


def oval(at, half, a, power=2.6):
    """A point (x, z) of a rounded oval round at, half as wide and as long as half says, at the angle a."""
    c, s = math.cos(a), math.sin(a)
    q = (abs(c) ** power + abs(s) ** power) ** (-1 / power)
    return at[0] + half[0] * c * q, at[1] + half[1] * s * q


def spare(path, off):
    """A path with no more points than it takes to stay within off of it."""
    a, b = path[0], path[-1]
    d = (b - a).normalized()
    far, i = max(((p - a - d * min(max((p - a).dot(d), 0), (b - a).length)).length, i) for i, p in enumerate(path))
    return [a, b] if far < off or len(path) < 3 else spare(path[:i + 1], off)[:-1] + spare(path[i:], off)


def drape(name, m, load, at, half, y, strands=12, r=0.19, cell=0.3):
    """A net drawn over a heap (load: its finished objects) and down to a thick rope that lies round it on a floor at y, an oval round at (x, z): taut from the
    top of one thing to the next, on what it lies on."""
    points, faces = [], []
    for ob in load:
        n = len(points)
        points += [V((-q.x, q.z, q.y)) for q in (ob.matrix_world @ v.co for v in ob.data.vertices)]
        faces += [[n + i for i in p.vertices] for p in ob.data.polygons]
    tree, power = BVHTree.FromPolygons(points, faces), 2.6
    nx, nz = (int(math.ceil(2 * h / cell)) + 3 for h in half)
    gx, gz = (np.linspace(c - h - cell, c + h + cell, n) for c, h, n in zip(at, half, (nx, nz)))
    X, Z = np.meshgrid(gx, gz, indexing="ij")
    held = np.abs((X - at[0]) / half[0]) ** power + np.abs((Z - at[1]) / half[1]) ** power < 1
    floor = np.full((nx, nz), y)
    for i, j in zip(*np.nonzero(held)):
        hit = tree.ray_cast(V((gx[i], y + 30, gz[j])), V((0, -1, 0)))[0]
        floor[i, j] = max(y, hit.y) if hit else y

    def nearby(h, pick):
        """The least or the most of each place and those beside it."""
        q = np.pad(h, 1, mode="edge")
        return pick.reduce([q[1 + a:q.shape[0] - 1 + a, 1 + b:q.shape[1] - 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    firm = nearby(nearby(floor, np.minimum), np.maximum)          # without what is too thin to carry it: a sack's mouth sticks out between the strands
    h = firm.copy()
    for _ in range(500):
        q = np.pad(h, 1, mode="edge")
        h = np.where(held, np.maximum(firm, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4 - 0.004), y)
    h = nearby(h, np.maximum)

    def on(x, z, out):
        i, j = np.clip((x - gx[0]) / (gx[1] - gx[0]), 0, nx - 1.001), np.clip((z - gz[0]) / (gz[1] - gz[0]), 0, nz - 1.001)
        a, b, i, j = i % 1, j % 1, int(i), int(j)
        return V((x, float((h[i, j] * (1 - a) + h[i + 1, j] * a) * (1 - b) + (h[i, j + 1] * (1 - a) + h[i + 1, j + 1] * a) * b) + out, z))
    x = Mould(name)
    for s in (-1, 1):
        for i in range(strands):
            c = 1.42 * (2 * (i + 0.5 + wk.RNG.uniform(-0.12, 0.12)) / strands - 1)
            ts = [t for t in np.linspace(-1.5, 1.5, 151) if abs((c + t) / 1.0) ** power + abs((c - t) / 1.0) ** power < 1]
            if len(ts) < 12:
                continue
            strand = [on(at[0] + half[0] * (c + t), at[1] + half[1] * s * (c - t), 0.15 + 0.05 * s) for t in ts]
            strand[0].y = strand[-1].y = y + 0.3
            cord(x, spare(strand, 0.13), r, m["thread"], 4, _off(0.08))
    ring = [oval(at, half, math.tau * i / 26, power) for i in range(28)]
    cord(x, [V((a, y + 0.28 + 0.1 * math.sin(2.1 * i), b)) for i, (a, b) in enumerate(ring)], 0.36, m["cord"], 6)
    return [x.done()]


# --- screens: all of them take a place g(across, up, out) -----------------------------------------------------------------------------------

def bowed(f, r=None):
    """The place on a frame bent round an upright axis r behind it (None: flat)."""
    return f.p if r is None else lambda u, v, w: f.p((r + w) * math.sin(u / r), v, (r + w) * math.cos(u / r) - r)


def framed(name, m, g, w, h, belly=0.5, mat="hide", dip=0.0, over=(0.5, 1.2)):
    """A hide laced into a frame of four boughs bound where they cross, w by h between their middles, swelling out by belly; dip: how much of it from below
    was dipped in tar (a share of its height)."""
    a, b, parts, more = w / 2, h / 2, [], lambda: wk.RNG.uniform(*over)
    way_ = lambda p, q: (g(*q) - g(*p)).normalized()  # noqa: E731
    lean = [wk.RNG.uniform(-0.16, 0.16) for _ in range(4)]
    for s, e, f in ((-1, *lean[:2]), (1, *lean[2:])):
        parts += wk.pole(f"{name}_side{s}", m, g(s * a - e, -b - more(), -0.3), g(s * a + e, b + more(), -0.3), 0.38, 0.29, 0.012, mat=m["bough"], sides=6, knots=False)
        parts += wk.pole(f"{name}_bar{s}", m, g(-a - more(), s * b - f, 0.30), g(a + more(), s * b + f, 0.30), 0.34, 0.27, 0.012, mat=m["bough"], sides=6, knots=False)
    for i in (-1, 1):
        for j in (-1, 1):
            parts += crossed(f"{name}_tie{i}{j}", m, g(i * a, j * b, -0.3), way_((0, 0, 0), (0, 1, 0)), 0.34, g(i * a, j * b, 0.30), way_((0, 0, 0), (i * j, 0, 0)), 0.31, 2, both=False, thick=0.13)
    nu, nv = (3 * max(2, round(q / 2.1)) for q in (w, h))
    edge = lambda n: [0.42 + (wk.RNG.uniform(0.20, 0.36) if i % 3 else wk.RNG.uniform(-0.04, 0.06)) for i in range(n + 1)]  # noqa: E731
    left, right, foot, head = edge(nv), edge(nv), edge(nu), edge(nu)

    def at(i, j, more=0.0):
        """Where the hide's point i of nu across and j of nv up is, more further in from the frame."""
        u0, u1, v0, v1 = left[j] - a + more, a - right[j] - more, foot[i] - b + more, b - head[i] - more
        return u0 + (u1 - u0) * i / nu, v0 + (v1 - v0) * j / nv, 0.1 + belly * math.sin(math.pi * i / nu) * math.sin(math.pi * j / nv)
    x = Mould(name)
    skin = lambda i, j, o: g(*(lambda u, v, d: (u, v, d + o))(*at(i, j)))  # noqa: E731
    x.loft([[skin(i, j, 0.12) for j in range(nv + 1)] + [skin(i, j, -0.12) for j in range(nv, -1, -1)] for i in range(nu + 1)], m[mat],
           tones=[0.7] + [_off(0.06) for _ in range(nu - 1)] + [0.7], side=[0.75] + [1.0] * (nv - 1) + [0.75] + [0.6] * (nv + 1))
    if dip:
        o, down = g(0, -b, 0), way_((0, 0, 0), (0, -1, 0))
        for ids, _, _, tones, *_ in x.faces:
            tones[:] = [wk._mul(t, 1 - 0.58 * min(1.0, max(0.0, ((x.points[i] - o).dot(down) / h + dip) / 0.08))) for t, i in zip(tones, ids)]
    for j in range(0, nv + 1, 3):                         # laced to the uprights, and between them to the bars
        for i, s in ((0, -1), (nu, 1)):
            u, v, d = at(i, j)
            p, q, e = at(i, j, 0.4)
            cord(x, [g(p, q, e + 0.12), g(u, v, d + 0.26), g(s * a, v + 0.05, 0.16), g(s * (a + 0.42), v + 0.1, -0.3), g(s * a, v + 0.12, -0.70)], 0.10, m["cord"], 3)
    for i in range(3, nu, 3):
        for j, s in ((0, -1), (nv, 1)):
            u, v, d = at(i, j)
            p, q, e = at(i, j, 0.4)
            cord(x, [g(p, q, e + 0.12), g(u, v, d + 0.24), g(u + 0.05, s * b, 0.70), g(u + 0.1, s * (b + 0.38), 0.30), g(u + 0.12, s * b, -0.05)], 0.10, m["cord"], 3)
    return parts + [x.done()]


def hurdle(name, m, g, w, h, uprights=6, arch=0.22, mat="pole", over=(0.5, 1.4), under=(0.3, 0.8)):
    """A hurdle, w by h: withies woven through upright sticks, each row on the other side of a stick than the one below it; arch: how much lower its top is at
    the ends; over, under: how far the sticks stand out over and under it."""
    x = Mould(name)
    us = [w * ((i + 0.5) / uprights - 0.5) + wk.RNG.uniform(-0.12, 0.12) for i in range(uprights)]
    top = lambda u: h / 2 - arch * h * (2 * u / w) ** 2  # noqa: E731
    for u in us:
        l = wk.RNG.uniform(-0.25, 0.25)
        x.pipe([g(u - l, -h / 2 - wk.RNG.uniform(*under), 0), g(u, 0, wk.RNG.uniform(-0.08, 0.08)), g(u + l, top(u) + wk.RNG.uniform(*over), 0)], 0.31, m["bough"], 5, 0.4, steps=1, tones=[0.75, 1.2])
    v, j = -h / 2 + 0.3, 0
    while v < h / 2 - 0.15:
        r = wk.RNG.uniform(0.25, 0.34)
        inside = [u for u in us if top(u) > v]
        if len(inside) >= 2:
            ends = [inside[0] - wk.RNG.uniform(0.35, 0.95), *inside, inside[-1] + wk.RNG.uniform(0.35, 0.95)]
            if wk.RNG.random() < 0.18:                    # one that broke off, or ran out
                ends = ends[:-2] if j % 2 else ends[2:]
            i0 = us.index(inside[0]) if ends[0] < inside[0] else us.index(inside[0]) + 1
            pts = [g(u, v + wk.RNG.uniform(-0.09, 0.09), (0.40 if (i0 + k - 1 + j) % 2 else -0.40) * (0.4 if u in (ends[0], ends[-1]) else 1)) for k, u in enumerate(ends)]
            x.loft(wk._sweep(pts, [r * _off(0.08) for _ in pts], 5)[0], m[mat], tones=[_off(0.12) for _ in pts], shade=_off(0.16), caps_tone=(1.4, 1.4))
        v += 2 * r - 0.04
        j += 1
    return [x.done()]


def slabs(name, m, g, boards, across, mat="pole"):
    """Split boughs side by side, their round sides out: boards [(middle across, half as wide, from, to)]; bound to a stick behind them at each height of across."""
    x = Mould(name)
    for u, half, a, b in boards:
        lean, rough, rings = wk.RNG.uniform(-0.18, 0.18), [wk.RNG.uniform(-0.45, 0.45) for _ in range(2)], []
        for k, v in enumerate((a, a + (b - a) * 0.45, b)):
            tilt = rough[k // 2] if k != 1 else 0.0
            q = half * _off(0.08)
            rings.append([g(u + lean * (v - a) / (b - a) + e * q, v + tilt * e, o) for e, o in ((-1, 0), (-0.78, 0.36), (0, 0.6), (0.78, 0.36), (1, 0))])
        x.loft(rings, m[mat], tones=[0.8, _off(0.08), 1.1], shade=_off(0.18), caps_tone=(0.9, 1.45))
        for v in across:
            for s in (-1, 1):
                x.loft(wk._sweep([g(u + lean * (v - a) / (b - a) + e * half * 1.06, v + s * e * 0.34, o) for e, o in ((-1, -0.3), (-0.8, 0.44), (0, 0.68), (0.8, 0.44), (1, -0.3))], [0.13] * 5, 4)[0], m["cord"], caps=(False, False), tones=[0.6, 1, 1.1, 1, 0.6])
    parts, u0, u1 = [x.done()], min(b[0] - b[1] for b in boards), max(b[0] + b[1] for b in boards)
    for i, v in enumerate(across):
        parts += wk.pole(f"{name}_{i}", m, g(u0 - 0.7, v + 0.1, -0.32), g(u1 + 0.8, v - 0.15, -0.32), 0.36, 0.28, 0.01, mat=m["bough"], sides=6, knots=False)
    return parts
