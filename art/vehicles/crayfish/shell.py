"""The Crayfish's own forms, in the laced kit's manner (lacedkit) at a ship's size: rows of laced boards over any lines (Shell), a board that hangs from a rail
(leaf), forged bars along a line (forged), timber between iron (planks, strakes), and what stands on the decks: coamings, ladders, funnels, the anchor's
windlass, bitts, a gangplank, benches, boxes, harpoons in their racks, stores under a sheet. Every function returns a list of Blender objects, as the kit's
do; units and axes are the game's.
"""
import math

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from common.blendkit import B, tiled_material as T
from kits import lacedkit as wk
from kits.lacedkit import Frame, Shape, UP, V, beam, node

ACROSS = Vector((1, 0, 0))


def rand(a, b):
    return wk._rng.uniform(a, b)


def colours():
    """The kit's materials with the ship's own: great (bare steel, the big boards), bone and ash (chalky lacquer: the helmet's, and a greyer one for single
    rows), planks (timber), hemp (light cord). All are darker and warmer than on the small vehicles: out on the water the sun is brighter, and boards this
    size would shine in it."""
    m = wk.materials("steel")

    def lacquer(name, tint):
        out = T(name, wk.LACQUER, 27, own=True, rough=0.95, tint=tint)
        out["pale"], out["chips"] = True, 1
        return out
    m["great"] = T("PaintGreat", wk.STEEL, 27, own=True, rough=0.95, tint=(0.36, 0.345, 0.315))
    m["great"]["chips"] = 0
    m["bone"], m["ash"] = lacquer("PaintBone", (0.465, 0.415, 0.36)), lacquer("PaintAsh", (0.33, 0.30, 0.255))
    m["planks"] = T("Planks", "OldTimber_DIF.dds", 26, "OldTimber_NML.dds", rough=0.95, tint=(0.74, 0.66, 0.53))
    m["hemp"] = T("Hemp", "rope.png", 4, own=True, rough=0.95, tint=(0.50, 0.48, 0.445))
    for name, tint in (("mark", (0.52, 0.48, 0.41)), ("wood", (0.48, 0.42, 0.33)), ("canvas", (0.36, 0.37, 0.37)), ("frame", (0.27, 0.25, 0.22)), ("iron", (0.35, 0.325, 0.285)),
                       ("deck", (0.30, 0.28, 0.245)), ("paint", (0.36, 0.345, 0.315)), ("lame", (0.30, 0.28, 0.245)), ("other", (0.30, 0.28, 0.245)),
                       ("edge", (0.50, 0.465, 0.41)), ("raw", (0.40, 0.375, 0.33))):
        m[name]["tint"] = tint
    return m


def toward(s, idx, way, mat, shade=1.0):
    """A face whose outside looks along way."""
    n = Vector()
    pts = [s.v[i] for i in idx]
    for i, p in enumerate(pts):
        n += p.cross(pts[(i + 1) % len(pts)])
    s.face(idx if n.dot(way) >= 0 else idx[::-1], mat, shade)


# --- a shell of laced boards ----------------------------------------------------------------------------------------------------------------

class Shell:
    """Rows of boards between successive lines of points (all of one count), each row lapping over the next: way 1: the free edges look to the last line,
    -1: to the first. at gives a point of a row's face, where ties and marks lie; t runs along the lines from 0 to 1, v over the row to its free edge."""

    def __init__(self, lines, way=1, thick=1.0, lift=0.8, over=1.2, crown=0.12, outs=None):
        self.lines, self.way = [[V(p) for p in line] for line in lines], way
        self.outs = outs or wk._facing(self.lines)
        self.thick, self.lift, self.over, self.crown = thick, lift, over, crown

    def _on(self, i, t):
        line, outs = self.lines[i], self.outs[i]
        u = min(max(t, 0.0), 1.0) * (len(line) - 1)
        k = min(int(u), len(line) - 2)
        o = outs[k].lerp(outs[k + 1], u - k)
        return line[k].lerp(line[k + 1], u - k), o.normalized() if o.length > 1e-6 else outs[k]

    def row(self, i, t):
        """The row's hidden edge, its free edge, both ways out and the way over it, at t."""
        (p, o), (q, e) = self._on(i, t), self._on(i + 1, t)
        if self.way < 0:
            p, q, o, e = q, p, e, o
        d = q - p
        return p, q, o, e, d.normalized() if d.length > 1e-6 else Vector((0, -1, 0)), d.length

    def _speed(self, i, t):
        """Units along the free edge for one of t."""
        k = i + (1 if self.way > 0 else 0)
        a, b = max(0.0, t - 0.01), min(1.0, t + 0.01)
        return max(1e-3, (self._on(k, b)[0] - self._on(k, a)[0]).length / (b - a))

    def at(self, i, t, v):
        """A point of the row's face, its way out and the way over the row."""
        p, q, o, e, d, _ = self.row(i, t)
        full, half = self.lift + self.thick, 0.5 * (self.lift + self.thick) + self.crown
        h = 0.02 + (half - 0.02) * v / 0.5 if v < 0.5 else half + (full - half) * (v - 0.5) / 0.5
        n = o.lerp(e, v)
        n = n.normalized() if n.length > 1e-6 else o
        return p.lerp(q, v) + n * h, n, d

    def build(self, name, m, mat="great", cuts=None, gaps=(), mats=None, lining="board", corner=1.3, seam=0.34, step=None):
        """cuts: a row's joints, {row: [t, ...]} (none: one board from end to end); gaps: boards left out, (row, board); mats: {row or (row, board):
        material}; corner: how round the boards' corners are; lining: the material behind them, None for none."""
        s, n = Shape(name), len(self.lines[0]) - 1
        for i in range(len(self.lines) - 1):
            joints = [0.0, *(cuts or {}).get(i, []), 1.0]
            for j, (t0, t1) in enumerate(zip(joints, joints[1:])):
                if (i, j) in gaps:
                    continue
                self._board(s, m, i, t0, t1, wk._mat(m, (mats or {}).get((i, j), (mats or {}).get(i, mat))), corner, seam, n, step)
        if lining:
            s.new()
            rows = [s.add([p - o * 0.05 for p, o in zip(line, row)], 0.7) for line, row in zip(self.lines, self.outs)]
            for (a, b), outs in zip(zip(rows, rows[1:]), self.outs):
                for k in range(n):
                    toward(s, (a[k], a[k + 1], b[k + 1], b[k]), outs[k] + outs[k + 1], wk._mat(m, lining), 0.8)
                    toward(s, (a[k], a[k + 1], b[k + 1], b[k]), -outs[k] - outs[k + 1], wk._mat(m, lining), 0.7)
        return [s.build()]

    def _board(self, s, m, i, t0, t1, mat, corner, seam, n, step):
        s.new(rand(0.86, 1.08))
        inside = [k / n for k in range(1, n) if t0 < k / n < t1] if step is None else [t0 + (t1 - t0) * k / step for k in range(1, step)]
        speed0, speed1 = self._speed(i, t0), self._speed(i, t1)
        a, b = t0 + (seam / 2 / speed0 if t0 > 0 else 0), t1 - (seam / 2 / speed1 if t1 < 1 else 0)
        ts = [a, a + 0.3 * corner / speed0, a + corner / speed0]
        ts += [t for t in inside if ts[-1] + 0.5 / speed0 < t < b - (corner + 0.5) / speed1] + [b - corner / speed1, b - 0.3 * corner / speed1, b]
        full, half, rows, run, last = self.lift + self.thick, 0.5 * (self.lift + self.thick) + self.crown, [[] for _ in range(5)], 0.0, None
        free = i == (len(self.lines) - 2 if self.way > 0 else 0)
        if free:
            rows.append([])
        lean, twist = rand(-0.05, 0.12), rand(-0.1, 0.1)
        for k, t in enumerate(ts):
            p, q, o, e, d, length = self.row(i, t)
            near = min((t - a) * speed0, (b - t) * speed1)
            back = corner - math.sqrt(max(0.0, corner ** 2 - (corner - near) ** 2)) if near < corner else 0.0
            hop, out = self.over - back + rand(-0.04, 0.04), lean + twist * (2 * k / (len(ts) - 1) - 1)
            mid = (o + e).normalized() if (o + e).length > 1e-6 else o
            run += (q - last).length if last is not None else 0.0
            last = q
            for row, (pt, dirt, rust, v) in zip(rows, (
                    (p + o * 0.02, 0.7, 0.4, 0.0), (p.lerp(q, 0.5) + mid * (half + 0.5 * out), 1.0, rand(0, 0.25), 0.5 * length),
                    (q + d * (hop - 0.3) + e * (full + out), 1.0, rand(0.05, 0.55), length + hop - 0.3), (q + d * hop + e * (full - 0.3 + out), 1.0, 0.1, length + hop),
                    (q + d * hop - e * 0.05, 0.55, 0.5, length + hop + 1.0), (q - e * 0.05, 0.5, 0.5, length + 2 * hop))):
                row.append((pt, dirt, rust, (run, v)))
        idx = []
        for row in rows:
            ring = []
            for pt, dirt, rust, uv in row:
                ring += s.add([pt], dirt, rust)
                s.uv[ring[-1]] = uv
            idx.append(ring)
        worn = wk._worn(len(ts) - 1, 0.5)
        mids = [self.at(i, (u + v) / 2, 0.5) for u, v in zip(ts, ts[1:])]
        for r, (p, q) in enumerate(zip(idx, idx[1:])):
            for k in range(len(ts) - 1):
                _, out, d = mids[k]
                way = out if r < 2 else out + d if r == 2 else d if r == 3 else -out
                toward(s, (p[k], p[k + 1], q[k + 1], q[k]), way, m["edge"] if r == 2 and worn[k] else mat, 1.0 if r < 2 else rand(0.8, 1.2) if r == 2 else 0.8)
        for e, k in ((-1, 0), (1, -1)):
            ring = [r[k] for r in idx[:5]]
            q0, q1 = self._on(i, ts[0])[0], self._on(i, ts[-1])[0]
            toward(s, ring, (q1 - q0) * e if (q1 - q0).length > 1e-3 else ACROSS * e, mat, 0.75)

    def ties(self, name, m, spots, mat="hemp", mats=None, size=1.0):
        """Crossed cords over the laps, two and two: spots [(row, t)]; mats {row: material}."""
        s = Shape(name)
        for i, t in spots:
            self._cross(s, wk._mat(m, (mats or {}).get(i, mat)), i, t, size)
        return [s.build()]

    def _cross(self, s, mat, i, t, size):
        j = i + self.way
        if not 0 <= j < len(self.lines) - 1:
            return
        p, q, o, e, d, length = self.row(i, t)
        *_, d2, length2 = self.row(j, t)
        u0, u1 = self._on(i, max(0.0, t - 0.01))[0], self._on(i, min(1.0, t + 0.01))[0]
        side = (u1 - u0).normalized()
        full = self.lift + self.thick
        a, na, _ = self.at(i, t, max(0.1, 1 - 1.25 * size / length))
        b, nb, _ = self.at(j, t, min(0.9, (self.over + 1.7 * size) / length2))
        s.new(rand(0.88, 1.1))
        for x in (-1, 1):
            up = 0.02 if x < 0 else 0.16
            for y in (-0.27, 0.27):
                w = 0.95 * size * x
                path = [(a, na, -1.0), (q + d * (self.over - 0.35) + e * (full + 0.03), e, -0.12), (q + d * (self.over + 0.1) + e * (full - 0.32), (e + d).normalized(), 0.05),
                        (q + d * (self.over + 0.12) + d2 * 0.1 + e * 0.5, (e + d).normalized(), 0.22), (b, nb, 1.0)]
                cord(s, [c + side * (w * k + y * size) + n * up for c, n, k in path], [n for _, n, _ in path], side, 0.46 * size, 0.2 * size, mat)


def cord(s, pts, outs, side, wide, high, mat):
    """A flat cord along points of a surface."""
    rows = []
    for k, (p, o) in enumerate(zip(pts, outs)):
        rows.append(s.add([p - side * (wide / 2) - o * 0.05, p + o * high, p + side * (wide / 2) - o * 0.05], 1.0))
    run = 0.0
    for k, r in enumerate(rows):
        run += (pts[k] - pts[k - 1]).length if k else 0
        for q, x in zip(r, (0, 0.6 * wide, 1.2 * wide)):
            s.uv[q] = (x, run)
    for a, b, o0, o1 in zip(rows, rows[1:], outs, outs[1:]):
        o = o0 + o1
        toward(s, (a[0], a[1], b[1], b[0]), o - side, mat)
        toward(s, (a[1], a[2], b[2], b[1]), o + side, mat, 0.92)


def surface(ob):
    """What lies under a point of an object built here: at(p, out, up): the point on it along -out, lifted by up; p itself where there is nothing."""
    tree = BVHTree.FromPolygons([B(v.co) for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])

    def at(p, out, up=0.0):
        hit = tree.ray_cast(p + out * 6, -out, 12.0)[0]
        return (hit if hit is not None else p) + out * up
    return at


def pierce(obs, at, r, n=12):
    """A round hole straight down through built boards, its middle at a game point."""
    c = B(at)
    ways = [B((math.cos(a), 0, math.sin(a))) for a in (math.tau * k / n for k in range(n))]
    for ob in obs:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        near = lambda f: all(min((v.co - c).dot(w) for v in f.verts) < r for w in ways)  # noqa: E731
        for w in ways:
            faces = [f for f in bm.faces if near(f)]
            bmesh.ops.bisect_plane(bm, geom=[*{v for f in faces for v in f.verts}, *{e for f in faces for e in f.edges}, *faces], plane_co=c + w * r, plane_no=w)
        inside = [f for f in bm.faces if all((f.calc_center_median() - c).dot(w) < r for w in ways)]
        bmesh.ops.delete(bm, geom=inside, context="FACES")
        bm.to_mesh(ob.data)
        bm.free()


def painted(on, place, name, m, paths, mat="mark"):
    """Broad brush strokes on an object built here: paths [([(u, v), ...], width)], place(u, v) a point near its face and the way out there; the tracks are
    ragged and dry in places."""
    s, lay = Shape(name), surface(on)
    for k, (path, wide) in enumerate(paths):
        pts, spots = [Vector(p) for p in path], []
        for a, b in zip(pts, pts[1:]):
            n = max(1, round((place(*b)[0] - place(*a)[0]).length / 0.8))
            spots += [a.lerp(b, i / n) for i in range(n)]
        face = [place(*p) for p in [*spots, pts[-1]]]
        sides = [o.cross(face[min(i + 1, len(face) - 1)][0] - face[max(i - 1, 0)][0]).normalized() for i, (_, o) in enumerate(face)]
        for track in range(5):
            c, w = (track - 2) * 0.2 * wide, wide * rand(0.085, 0.1)
            s.new(rand(0.86, 1.0))
            rows = [s.add([lay(p + e * (c + x), o, 0.08 + 0.02 * k) for x in (-w, w)], 0.95) for (p, o), e in zip(face, sides)]
            for (a, b), (_, o) in zip(zip(rows, rows[1:]), face):
                if rand(0, 1) > (0.16 if track in (0, 4) else 0.05):
                    toward(s, (a[0], a[1], b[1], b[0]), o, m[mat])
    return [s.build()]


# --- a board that hangs ---------------------------------------------------------------------------------------------------------------------

PETAL = [(0.0, 0.86), (0.12, 0.96), (0.3, 1.0), (0.5, 1.0), (0.68, 0.99), (0.82, 0.94), (0.92, 0.80), (0.98, 0.56), (1.0, 0.34)]
LAME = [(0.0, 0.88), (0.035, 0.96), (0.1, 1.0), (0.3, 1.0), (0.5, 1.0), (0.7, 1.0), (0.86, 1.0), (0.93, 0.97), (0.975, 0.89), (1.0, 0.72)]


def leaf(name, m, foot, along, off, profile, width, outline=PETAL, thick=1.0, crown=0.7, mat="great", inner="paint", roll=0.0, up=UP, ridge=0.0):
    """A thick board bent along profile [(off, up)] from foot, width wide along `along`, its outside looking along off; outline: its half width along its
    length, in shares from the foot to the tip; crown: how far its middle stands out, ridge: and how sharply; roll: one edge out, over the next board's."""
    s = Shape(name)
    s.new(rand(0.88, 1.08))
    foot, along, up, off = V(foot), V(along).normalized(), V(up).normalized(), V(off).normalized()
    if roll:
        a = math.radians(roll)
        along, off = along * math.cos(a) + off * math.sin(a), off * math.cos(a) - along * math.sin(a)
    pts = [Vector(p) for p in profile]
    length = wk._length(pts)
    # Which side of the way up is out.
    turn = 1 if along.cross(up).dot(off) < 0 else -1

    def spot(d):
        a, b = wk._along(pts, max(0.0, d - 0.8)), wk._along(pts, min(length, d + 0.8))
        p, t = wk._along(pts, min(d, length)), (b - a).normalized()
        return foot + off * p.x + up * p.y, off * t.y - up * t.x
    rows = []
    for share, u in outline:
        c, n = spot(share * length)
        x = u * width / 2
        bulge = lambda q: crown * (1 - (q * u) ** 2) + ridge * (1 - abs(q * u))  # noqa: E731
        j = rand(-0.05, 0.05)
        b = min(0.35, 0.2 * x) / x
        o = [s.add([c + along * (q * x) + n * (bulge(q) + h * thick + (j if h == 1 else 0))], 0.97)[0] for q, h in ((-1, 0.45), (-1 + b, 1), (-0.5, 1), (0, 1), (0.5, 1), (1 - b, 1), (1, 0.45))]
        i = [s.add([c + along * (q * x) + n * bulge(q)], 0.8)[0] for q in (-1, -0.5, 0, 0.5, 1)]
        for k, q in zip(o, (-1, -1 + b, -0.5, 0, 0.5, 1 - b, 1)):
            s.uv[k] = (q * x, share * length)
            s.rust[k] = rand(0.0, 0.6) if share < 0.12 or share > 0.9 or abs(q) == 1 else rand(0.0, 0.2)
        for k, q in zip(i, (-1, -0.5, 0, 0.5, 1)):
            s.uv[k] = (q * x, share * length)
        rows.append((c, n, o, i))
    main, back = wk._mat(m, mat), wk._mat(m, inner)
    worn = [wk._worn(len(rows) - 1, 0.55) for _ in range(2)]
    for r, ((c, n, o, i), (c2, n2, p, q)) in enumerate(zip(rows, rows[1:])):
        for k in range(6):
            rim = k in (0, 5)
            toward(s, (o[k], o[k + 1], p[k + 1], p[k]), n + n2 + along * ((k - 2.5) * 0.8 if rim else 0), m["edge"] if rim and worn[k == 5][r] else main, rand(0.85, 1.1) if rim else 1.0)
        for k in range(4):
            toward(s, (i[k], i[k + 1], q[k + 1], q[k]), -n - n2, back, 0.9)
        for e, a, b in ((-1, 0, 0), (1, 6, 4)):
            toward(s, (o[a], p[a], q[b], i[b]), along * e, main, 0.8)
    for (c, n, o, i), (c2, *_) in ((rows[0], rows[1]), (rows[-1], rows[-2])):
        ring = s.add([s.v[k] for k in o + i[::-1]], 0.85, 0.3)
        toward(s, ring, c - c2, main, 0.85)
    return [s.build()]


def forged(name, m, points, wide=1.6, high=1.2, side=(0, 0, 1), mat="frame"):
    """A forged bar bent along game points, wide along side, high across it; slightly oval, as the kit's beams."""
    pts, side = [V(p) for p in points], V(side).normalized()
    s = Shape(name)
    s.new(rand(0.9, 1.08))
    rings, run = [], 0.0
    for i, p in enumerate(pts):
        a = (p - pts[i - 1]).normalized() if i else (pts[1] - p).normalized()
        b = (pts[i + 1] - p).normalized() if i + 1 < len(pts) else a
        t = (a + b).normalized()
        x = (side - t * side.dot(t)).normalized()
        y, grow = t.cross(x), 1 / max(0.6, t.dot(a))
        ring = s.add([p + x * (u * wide / 2) + y * (v * high / 2 * grow) for u, v in ((1, 0), (0.56, 1), (-0.56, 1), (-1, 0), (-0.56, -1), (0.56, -1))])
        run += (p - pts[i - 1]).length if i else 0
        for k, q in enumerate(ring):
            s.uv[q] = (run, 0.5 * (wide + high) * 0.5 * abs(k - 3))
        rings.append(ring)
    shades = [rand(0.86, 1.14) for _ in range(6)]
    for a, b in zip(rings, rings[1:]):
        s.loft(a, b, wk._mat(m, mat), shades)
    s.cap(s.add([s.v[i] for i in rings[0]]), wk._mat(m, mat), back=True)
    s.cap(s.add([s.v[i] for i in rings[-1]]), wk._mat(m, mat))
    return [s.build()]


# --- timber between iron --------------------------------------------------------------------------------------------------------------------

GRAIN = (0.585, 0.71, 0.835, 0.10, 0.16)       # where a whole plank lies in the timber's texture


def _plank(s, m, quad, down, mat, thick, tile=26.0):
    """One plank: its top a quad (two ends of two points each), its sides thick deep along down."""
    a, b, c, d = quad
    s.new(rand(0.80, 1.16))
    s.shift = (wk._rng.choice(GRAIN), wk._rng.random())
    long, wide = ((d - a).length + (c - b).length) / 2, ((b - a).length + (c - d).length) / 2
    top = s.add([a, b, c, d])
    for i, uv in zip(top, ((-wide / 2, 0), (wide / 2, 0), (wide / 2, long), (-wide / 2, long))):
        s.uv[i] = uv
    toward(s, top, -down, mat)
    for p, q, w in ((a, d, a - b), (b, c, b - a)):
        side = s.add([p, q, q + down * thick, p + down * thick], 0.75)
        for i, uv in zip(side, ((0, 0), (0, long), (thick, long), (thick, 0))):
            s.uv[i] = uv
        toward(s, side, w, mat, 0.85)


def timber(name, m, a, b, wide=2.0, high=None, up=UP, mat="wood"):
    """A squared timber from a to b with its edges taken off, high along up: posts, sills, a mast."""
    a, b, high = V(a), V(b), high or wide
    d = (b - a).normalized()
    x = d.cross(V(up)).normalized()
    y, u, v, c, s = x.cross(d), wide / 2, high / 2, 0.24 * min(wide, high), Shape(name)
    s.new(rand(0.84, 1.12))
    s.shift = (wk._rng.choice(GRAIN), wk._rng.random())
    outline = [(u, c - v), (u, v - c), (u - c, v), (c - u, v), (-u, v - c), (-u, c - v), (c - u, -v), (u - c, -v)]
    rows, run = [], [0.0]
    for (p, q), (e, f) in zip(outline, outline[1:] + outline[:1]):
        run.append(run[-1] + math.hypot(e - p, f - q))
    for z, end in ((0.0, a), ((b - a).length, b)):
        row = s.add([end + x * p + y * q for p, q in outline + outline[:1]])
        for i, w in zip(row, run):
            s.uv[i] = (w, z)
        rows.append(row)
    for k in range(8):
        (p, q), (e, f) = outline[k], outline[(k + 1) % 8]
        toward(s, (rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]), x * (p + e) + y * (q + f), m[mat], rand(0.88, 1.1))
    for row, way in zip(rows, (-d, d)):
        toward(s, s.add([s.v[i] for i in row[:8]]), way, m[mat], 0.85)
    return [s.build()]


def planks(name, m, zs, sides, y, wide=2.9, gap=0.16, bars=True, mat="planks", bar=1.7, under="hole"):
    """A floor of planks lying along the ship, its top at y: zs, the iron bars across it that hold their ends down (low and broad, 0.3 proud); sides(z, k): the
    stretches [(x0, x1)] planked between bar k and the next, at z."""
    s, down = Shape(name), Vector((0, -1, 0))
    for k, (z0, z1) in enumerate(zip(zs, zs[1:])):
        for (a0, b0), (a1, b1) in zip(sides(z0, k), sides(z1, k)):
            n = max(1, round(((b0 - a0) + (b1 - a1)) / 2 / wide))
            for i in range(n):
                h, g = y + rand(-0.07, 0.05), gap / 2
                _plank(s, m, [V((a0 + (b0 - a0) * i / n + g, h, z0)), V((a0 + (b0 - a0) * (i + 1) / n - g, h, z0)), V((a1 + (b1 - a1) * (i + 1) / n - g, h, z1)),
                              V((a1 + (b1 - a1) * i / n + g, h, z1))], down, m[mat], 0.5)
            s.new(0.8)
            toward(s, s.add([(a0, y - 0.45, z0), (b0, y - 0.45, z0), (b1, y - 0.45, z1), (a1, y - 0.45, z1)], 0.6), UP, m[under])
    if bars:
        for k, z in enumerate(zs):
            runs = {*sides(z, max(0, k - 1)), *sides(z, min(k, len(zs) - 2))}
            for x0, x1 in runs:
                if any(a <= x0 and x1 <= b for a, b in runs - {(x0, x1)}):
                    s.new(rand(0.88, 1.12))         # beside a bay, under the deck's full bar: left out, its dice thrown all the same
                    continue
                flat(s, m, V((x0, y, z)), V((x1, y, z)), UP, bar, 0.3)
    return [s.build()]


def flat(s, m, a, b, out, wide=1.7, high=0.3, mat="frame", studs=True):
    """A flat iron bar lying on a surface from a to b, two rivets at its ends."""
    d = (b - a).normalized()
    side, w, c = d.cross(out), wide / 2, min(0.3, 0.3 * wide)
    s.new(rand(0.88, 1.12))
    rows = [s.add([p - side * w, p - side * (w - c) + out * high, p + side * (w - c) + out * high, p + side * w], 0.95) for p in (a, b)]
    for k in range(3):
        toward(s, (rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]), out + side * ((k - 1) * 0.8), m[mat], (0.9, 1.0, 1.15)[k])
    for e, r in ((-1, rows[0]), (1, rows[1])):
        toward(s, r, d * e, m[mat], 0.9)
    if studs and (b - a).length > 5:
        for p in (a + d * 1.1, b - d * 1.1):
            s.stud(p + out * high, out, m["iron"], 0.34)


def apart(obs, m, out, by=0.05):
    """The kit's wall with what shares a plane in its panels set apart, `by` of the kit's units the way it faces (out): the dark behind a vent from its frame's
    back; a door's uprights from its board's back, and twice as far the bars across them, whose ends are drawn in as much."""
    way = B(V(out).normalized()) * by
    for ob in obs:
        me, own = ob.data, list(range(len(ob.data.vertices)))
        if len(me.materials) < 2:           # a post, a bar, a node
            continue

        def first(i):
            while own[i] != i:
                i = own[i]
            return i
        for p in me.polygons:
            for i in p.vertices[1:]:
                own[first(i)] = first(p.vertices[0])
        pieces = {}
        for p in me.polygons:
            pieces.setdefault(first(p.vertices[0]), (me.materials[p.material_index], set()))[1].update(p.vertices)
        vent = any(mat == m["hole"] for mat, _ in pieces.values())
        for mat, points in pieces.values():
            if mat != m["hole" if vent else "frame"]:
                continue
            low, high = ([ends(me.vertices[i].co[k] for i in points) for k in range(3)] for ends in (min, max))
            size = [q - p for p, q in zip(low, high)]
            long = size.index(max(size))
            for i in points:
                co = me.vertices[i].co
                if not vent and long < 2:           # a bar across
                    co[long] += by if co[long] < (low[long] + high[long]) / 2 else -by
                    co += way
                co += way
    return obs


def strakes(name, m, line, low, high, rows, mat="planks", thick=0.7, mats=None, way=1):
    """Timber boards lying along line [(x, z)] on a wall between the heights low(z) and high(z), rows over each other, a board from each point to the next;
    their outside is away from the middle of the ship (way 1) or looks to it (-1)."""
    s = Shape(name)
    for (x0, z0), (x1, z1) in zip(line, line[1:]):
        out = Vector((z1 - z0, 0, x0 - x1)).normalized()
        if out.x * (x0 + x1) * way < 0:
            out = -out
        for r in range(rows):
            f = lambda z, e: low(z) + (high(z) - low(z)) * (r + e) / rows  # noqa: E731
            j = out * (thick + rand(-0.12, 0.12))
            a, b = Vector((x0, 0, z0)) + j, Vector((x1, 0, z1)) + j
            _plank(s, m, [a + UP * (f(z0, 0) + 0.09), a + UP * (f(z0, 1) - 0.09), b + UP * (f(z1, 1) - 0.09), b + UP * (f(z1, 0) + 0.09)], -out, m[(mats or {}).get(r, mat)], thick)
        s.new(0.8)
        toward(s, s.add([(x0, low(z0), z0), (x0, high(z0), z0), (x1, high(z1), z1), (x1, low(z1), z1)], 0.6), out, m["hole"])
    return [s.build()]


def coaming(name, m, x, z0, z1, y, high=1.3, wide=1.7, mat="frame"):
    """The rim round a bay, from -x to x and z0 to z1: four forged bars with a guard plate over each corner, a lashing ring inside each."""
    parts = []
    for i, (a, b) in enumerate((((-x, z0), (x, z0)), ((x, z0), (x, z1)), ((x, z1), (-x, z1)), ((-x, z1), (-x, z0)))):
        d = (Vector((b[0], 0, b[1])) - Vector((a[0], 0, a[1]))).normalized()
        side, long = d.cross(UP), d * (wide / 2 * (1 if i % 2 else -1))         # the bars along the ship close the corners
        s = Shape(f"{name}{i}")
        s.new(rand(0.92, 1.08))
        rows = [s.add([p + side * u + UP * v for u, v in ((-wide / 2, -0.4), (-wide / 2, 0.75 * high), (-0.3 * wide, high), (0.3 * wide, high), (wide / 2, 0.75 * high), (wide / 2, -0.4))])
                for p in (V((a[0], y, a[1])) - long, V((b[0], y, b[1])) + long)]
        for k, w in enumerate((-side, UP - side, UP, UP + side, side)):
            toward(s, (rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]), w, m["edge"] if k in (1, 3) and rand(0, 1) < 0.4 else m[mat], (0.85, 1.1, 1.0, 1.1, 0.85)[k])
        for e, r in ((-1, rows[0]), (1, rows[1])) if i % 2 else ():
            toward(s, r, d * e, m[mat], 0.85)
        parts.append(s.build())
        parts += node(f"{name}n{i}", m, (a[0], y + high, a[1]), 1.55, UP, wedge=False)
        parts += ring(f"{name}r{i}", m, (a[0] - math.copysign(2.6, a[0]), y + 0.1, a[1] + (2.6 if a[1] == z0 else -2.6)))
    return parts


def ring(name, m, at, r=0.95, turn=0.0):
    """A lashing ring lying on the deck in its eye."""
    c, s = V(at), Shape(name)
    pts = [c + Vector((r * math.cos(a), 0.16 + 0.1 * math.sin(a), r + r * math.sin(a))) for a in (math.tau * k / 8 + turn for k in range(8))]
    rows = []
    for k, p in enumerate(pts):
        o = (p - c - Vector((0, 0.16, r))).normalized()
        rows.append(s.add([p + o * 0.2, p + UP * 0.22, p - o * 0.2], 0.95))
    for a, b, p in zip(rows, rows[1:] + rows[:1], pts):
        o = p - c - Vector((0, 0, r))
        toward(s, (a[0], a[1], b[1], b[0]), UP + o, m["raw"], 0.9)
        toward(s, (a[1], a[2], b[2], b[1]), UP - o, m["raw"], 0.8)
    s.stud(c + UP * 0.02, UP, m["iron"], 0.5, 0.45)
    return [s.build()]


def hatch_boards(name, m, x, z0, z1, y, n, mat="deck", mats=None, edge=0.9):
    """The bay's floor: n broad boards of iron lying across it, each lapping a little over the next, a lifting ring in every second one."""
    lines = [[V((x * (k / 2 - 1), y - 0.62, z0 + (z1 - z0) * i / n)) for k in range(5)] for i in range(n + 1)]
    shell = Shell(lines, 1, 0.45, 0.17, 0.5, 0.0, [[UP] * 5] * (n + 1))
    parts = shell.build(name, m, mat, mats=mats, corner=edge)
    for i in range(1, n, 2):
        z = z0 + (z1 - z0) * (i + 0.42) / n
        for u in (-0.5, 0.5):
            parts += ring(f"{name}r{i}{u}", m, (x * u, y + 0.02, z), 0.8)
    return parts


# --- what stands on the decks ---------------------------------------------------------------------------------------------------------------

def ladder(name, m, foot, head, side=(1, 0, 0), width=5.0, pitch=2.9, over=0.0, grips=True):
    """Two forged stringers from foot to head with rungs between; over: how far they go on past the head, bent back level as handholds."""
    a, b, side = V(foot), V(head), V(side).normalized()
    d = (b - a).normalized()
    parts = []
    for e in (-1, 1):
        o = side * (e * width / 2)
        top = [b + o + UP * over * 0.7, b + o + UP * over + Vector((d.x, 0, d.z)).normalized() * over * 0.5] if over else []
        parts += forged(f"{name}s{e}", m, [a + o, b + o, *top], 0.75, 1.25, side)
        if over and grips:
            parts += wk.grip(f"{name}g{e}", m, top[0].lerp(b + o, 0.55), top[0], 0.72, 3)
    n = round((b - a).length / pitch)
    s = Shape(f"{name}r")
    for i in range(1, n + 1):
        c = a.lerp(b, (i - 0.4) / n)
        s.new(rand(0.95, 1.2))
        s.bar(c - side * (width / 2), c + side * (width / 2), d.cross(side) * 0.42, d * 0.3, m["raw"], ends=False)
    return parts + [s.build()]


def funnel(name, m, foot, to, height, r=2.6, mat="great", pipe=0):
    """A funnel: a forged pipe on a riveted foot, a belt of boards strapped round it, a rolled rim at its mouth; the smoke leaves at foot + to * height.
    pipe: the side (+1, -1) a steam pipe stands on."""
    s, n = Shape(name, Frame(foot, to, (0, 0, -1))), 14
    wk._turned(s, [(-2.0, 1.75 * r), (0.5, 1.75 * r), (0.85, 1.5 * r), (1.6, 1.12 * r)], m["iron"], n)
    prof = [(1.4, 1.04 * r, "frame"), (height - 1.5, r, "frame"), (height - 1.3, 1.17 * r, "iron"), (height - 0.35, 1.2 * r, "iron"), (height, 1.08 * r, "raw"), (height - 0.05, 0.86 * r, "hole"), (height - 5, 0.8 * r, "hole")]
    rings = [s.add([(x, y, w) for x, y in wk._round(n, q)], 1.0 if w < height - 1 else 0.8) for w, q, _ in prof]
    for a, b, (_, _, mat_) in zip(rings, rings[1:], prof[1:]):
        s.loft(a, b, m[mat_])
    s.cap(rings[-1], m["hole"], 0.5)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        s.stud(V((1.62 * r * math.cos(a), 1.62 * r * math.sin(a), 0.62)), Vector((0, 0, 1)), m["iron"], 0.42)
    a, tall = 0.17 * height, 0.5 * height
    wk._rows(s, m, wk._circle(12, 1.1 * r, a), tall, mat, 1, up=Vector((0, 0, 1)), wide=1.9, missing=0, ties=False, base=0.35, lift=0.5, dent=0.8, swap=0.0)
    for w in (0.24, 0.76):
        q = [V((x, y, a + tall * w)) for x, y in wk._round(14, 1.1 * r + 1.35 - 0.35 * w)]
        wk._band(s, m, q, [V((p.x, p.y, 0)).normalized() for p in q], Vector((0, 0, 1)), 1.2, 0.2, stitch=False, closed=True)
    parts = [s.build()]
    if pipe:
        f = s.frame
        x = pipe * (1.1 * r + 2.4)
        parts += forged(f"{name}p", m, [f.p(x, 0, -1.5), f.p(x, 0, height + 1.6), f.p(x * 0.9, -0.4, height + 2.8)], 0.95, 0.95, (0, 0, 1), "raw")
        for w in (0.3, 0.8):
            parts += forged(f"{name}q{w}", m, [f.p(x, 0, height * w), f.p(pipe * r, 0, height * w)], 0.8, 0.5, (0, 0, 1))
    return parts


def chain(name, m, points, pitch=1.45, size=1.0, mat="iron"):
    """A chain lying along game points: open links, every other turned a quarter."""
    pts, s = [V(p) for p in points], Shape(name)
    n = max(1, round(wk._length(pts) / pitch))
    for i in range(n):
        c, e = wk._along(pts, wk._length(pts) * (i + 0.5) / n), wk._along(pts, min(wk._length(pts), wk._length(pts) * (i + 0.6) / n))
        d = (e - c).normalized()
        x = d.cross(UP if abs(d.y) < 0.9 else ACROSS).normalized()
        y = x.cross(d)
        if i % 2:
            x, y = y, -x
        s.new(rand(0.85, 1.15))
        rows = []
        for u, v in ((0.48 * math.cos(a), math.sin(a)) for a in (math.tau * k / 8 for k in range(8))):
            p = c + x * (u * size) + d * (v * size)
            o = (x * u + d * v).normalized()
            rows.append(s.add([p + o * 0.22 * size, p + y * 0.22 * size, p - o * 0.22 * size, p - y * 0.22 * size], 0.9))
        for a, b in zip(rows, rows[1:] + rows[:1]):
            c0 = sum((s.v[k] for k in a + b), Vector()) / 8
            for k in range(4):
                q = (a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k])
                toward(s, q, sum((s.v[j] for j in q), Vector()) / 4 - c0, m[mat])
    return [s.build()]


def windlass(name, m, at, half=6.6, axle=3.7, r=1.75, links=(2.0, 5.0)):
    """The anchor's windlass, across the ship, its middle at `at` on the deck: two forged cheeks on a sill, the drum between them bound with chain from x
    links[0] to links[1], a cross of handspikes on each end."""
    c = V(at)
    parts = beam(f"{name}sill", m, c + Vector((-half - 2, 0.55, 0)), c + Vector((half + 2, 0.55, 0)), "M")
    for e in (-1, 1):
        x = e * half
        s = Shape(f"{name}cheek{e}")
        out = [(-3.0, 0.0), (3.0, 0.0), (1.5, axle), (0.9, axle + 1.35), (-0.9, axle + 1.35), (-1.5, axle)]
        s.new(rand(0.95, 1.1))
        a, b = (s.add([c + Vector((x + q, v, u)) for u, v in out]) for q in (-0.5, 0.5))
        for ring_, w in ((a, -ACROSS), (b, ACROSS)):
            toward(s, ring_, w, m["frame"])
        for k in range(6):
            q = (a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k])
            toward(s, q, sum((s.v[j] for j in q), Vector()) / 4 - (c + Vector((x, axle * 0.5, 0))), m["frame"], 1.1)
        parts.append(s.build())
        parts += node(f"{name}boss{e}", m, c + Vector((x + e * 0.8, axle, 0)), 1.5, (e, 0, 0), wedge=False)
        q = Shape(f"{name}spikes{e}")           # the handspikes
        for k, turn in enumerate((20, 110)):
            a_ = math.radians(turn + 14 * e)
            d = Vector((0, math.sin(a_), math.cos(a_)))
            p = c + Vector((x + e * (1.7 + 0.35 * k), axle, 0))
            q.new(rand(0.9, 1.1))
            q.bar(p - d * 3.6, p + d * 3.6, ACROSS * 0.36, d.cross(ACROSS) * 0.36, m["wood"])
        parts.append(q.build())
    s = Shape(f"{name}drum", Frame(c + Vector((-half, axle, 0)), ACROSS))
    wk._turned(s, [(-1.8, 0.7), (0.2, 0.7), (0.4, r), (2 * half - 0.4, r), (2 * half - 0.2, 0.7), (2 * half + 1.8, 0.7)], [m["frame"], m["frame"], m["wood"], m["frame"], m["frame"]], 10)
    parts.append(s.build())
    turns = round((links[1] - links[0]) / 1.05)
    path = []
    for k in range(turns * 8 + 1):
        a = math.tau * k / 8
        path.append(c + Vector((links[0] + (links[1] - links[0]) * k / (turns * 8), axle + (r + 0.35) * math.cos(a), -(r + 0.35) * math.sin(a))))
    parts += chain(f"{name}turns", m, path, 1.5, 0.85)
    return parts


def bitts(name, m, at, along=(0, 0, 1), rope=True):
    """A pair of mooring bitts on a foot plate, a rope belayed round them."""
    c, d = V(at), V(along).normalized()
    parts, s = [], Shape(name)
    flat(s, m, c - d * 3.1, c + d * 3.1, UP, 2.7, 0.45, "iron", False)
    parts.append(s.build())
    for e in (-1, 1):
        p = c + d * (e * 1.7)
        q = Shape(f"{name}{e}", Frame(p, (0, 1, 0), d))
        q.new(rand(0.95, 1.15))
        wk._turned(q, [(0.2, 0.85), (2.6, 0.78), (2.75, 1.12), (3.25, 1.12), (3.45, 0.85)], m["frame"], 8)
        parts.append(q.build())
    if rope:
        for k in range(3):
            y = 0.95 + 0.52 * k
            pts = [c + d * (2.6 * math.sin(a)) + d.cross(UP) * (1.15 * math.sin(2 * a)) + UP * (y + 0.12 * math.cos(2 * a)) for a in (math.tau * i / 12 for i in range(13))]
            s = Shape(f"{name}rope{k}")
            s.new(rand(0.85, 1.05))
            tubed(s, pts, 0.3, m["hemp"])
            parts.append(s.build())
    return parts


def tubed(s, pts, r, mat, n=5):
    """A round rope along points."""
    rows, run = [], 0.0
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        if (pts[0] - pts[-1]).length < 1e-6 and i in (0, len(pts) - 1):
            a, b = pts[-2], pts[1]
        t = (b - a).normalized()
        x = t.cross(UP if abs(t.y) < 0.9 else ACROSS).normalized()
        y = x.cross(t)
        run += (p - pts[i - 1]).length if i else 0
        row = s.add([p + (x * math.cos(q) + y * math.sin(q)) * r for q in (math.tau * k / n for k in range(n))])
        for k, q in enumerate(row):
            s.uv[q] = (k * r * 1.2, run)
        rows.append((p, row))
    for (p, a), (q, b) in zip(rows, rows[1:]):
        c = (p + q) / 2
        for k in range(n):
            f = (a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])
            toward(s, f, sum((s.v[j] for j in f), Vector()) / 4 - c, mat)
    if (pts[0] - pts[-1]).length > 1e-6:
        toward(s, rows[0][1], pts[0] - pts[1], mat, 0.8)
        toward(s, rows[-1][1], pts[-1] - pts[-2], mat, 0.8)


def tunnel(name, m, lay, at, out, r):
    """A side thruster's mouth in the hull's side: a dark round under a forged lip, two bars across it; lay: the hull's surface."""
    c, out = V(at), V(out)
    ring_ = [c + V((0, r * math.sin(a), r * math.cos(a))) for a in (math.tau * k / 14 for k in range(15))]
    s = Shape(name)
    s.new(0.6)
    toward(s, s.add([lay(c, out, 0.45)] , 0.5) + s.add([lay(p, out, 0.3) for p in ring_[:2]], 0.5), out, m["hole"])
    for p, q in zip(ring_[1:], ring_[2:]):
        toward(s, s.add([lay(c, out, 0.45), lay(p, out, 0.3), lay(q, out, 0.3)], 0.5), out, m["hole"])
    parts = [s.build()] + forged(f"{name}lip", m, [lay(p, out, 0.35) for p in ring_], 0.9, 0.9, out)
    for u in (-0.36, 0.36):
        parts += forged(f"{name}bar{u}", m, [lay(c + V((0, v * r * 0.95, u * r)), out, 0.75) for v in (-1, 0, 1)], 0.6, 0.5, (0, 0, 1))
    return parts


def coil(name, m, at, r=2.4, turns=4, mat="hemp"):
    """A coil of rope lying on the deck."""
    s, c = Shape(name), V(at)
    s.new(rand(0.9, 1.05))
    pts = []
    for k in range(turns * 10 + 1):
        a = math.tau * k / 10
        q = r * (1 - 0.10 * (k // 10)) + 0.1 * math.sin(3 * a)
        pts.append(c + Vector((q * math.cos(a), 0.4 + 0.42 * k / 10 * (0.5 if k > 20 else 1) + 0.1, q * math.sin(a))))
    tubed(s, pts, 0.4, m[mat])
    return [s.build()]


def gangplank(name, m, a, b, up, out, width=4.6):
    """A boarding plank from a to b, standing on its edge: two long boards on battens."""
    a, b, up, out = V(a), V(b), V(up).normalized(), V(out).normalized()
    d, s = (b - a).normalized(), Shape(name)
    for k in range(2):
        lo, hi = up * (width * k / 2 + 0.08), up * (width * (k + 1) / 2 - 0.08)
        for e in (1, -1):
            _plank(s, m, [a + lo + out * (0.35 * e), a + hi + out * (0.35 * e), b + hi + out * (0.35 * e), b + lo + out * (0.35 * e)], -out * e, m["planks"], 0.35)
    n = round((b - a).length / 3.6)
    for i in range(n):
        p = a + d * ((b - a).length * (i + 0.5) / n)
        s.new(rand(0.8, 1.1))
        s.bar(p + out * 0.6 + up * 0.25, p + out * 0.6 + up * (width - 0.25), d * 0.42, out * 0.28, m["wood"])
    return [s.build()]


def round_floor(name, m, c, r):
    """A round floor of planks lying along the ship, the middle of its top at c."""
    c, s, n = V(c), Shape(name), round(2 * r / 2.9)
    for i in range(n):
        x0, x1 = -r + 2 * r * i / n + 0.08, -r + 2 * r * (i + 1) / n - 0.08
        e = [math.sqrt(max(0.0, r * r - x * x)) for x in (x0, x1)]
        _plank(s, m, [c + V((x0, 0, -e[0])), c + V((x1, 0, -e[1])), c + V((x1, 0, e[1])), c + V((x0, 0, e[0]))], Vector((0, -1, 0)), m["planks"], 0.6)
    s.new(0.7)
    for y, way, mat in ((-0.5, UP, "hole"), (-0.9, -UP, "frame")):
        toward(s, s.add([c + V((r * math.cos(a), y, r * math.sin(a))) for a in (math.tau * i / 20 for i in range(20))], 0.7), way, m[mat])
    return [s.build()]


def staves(name, m, c, r, height, n=16, hoops=(0.22, 0.8), mat="planks"):
    """A drum of upright timber staves standing on c, bound by forged hoops at those shares of its height."""
    c, s = V(c), Shape(name)
    ways = [V((math.sin(a), 0, math.cos(a))) for a in (math.tau * k / n for k in range(n + 1))]
    for d, e in zip(ways, ways[1:]):
        side = (e - d).normalized() * 0.08
        j = 1 + rand(-0.012, 0.012)
        _plank(s, m, [c + d * r * j + side, c + e * r * j - side, c + e * r * j - side + UP * height, c + d * r * j + side + UP * height], -(d + e).normalized(), m[mat], 0.5)
    s.new(0.7)
    toward(s, s.add([c + d * (r - 0.3) + UP * (height - 0.1) for d in ways[:-1]], 0.6), UP, m["hole"])
    parts = [s.build()]
    for i, h in enumerate(hoops):
        parts += forged(f"{name}h{i}", m, [c + d * (r + 0.25) + UP * (h * height) for d in ways], 1.3, 0.6, UP)
    return parts


def bench(name, m, a, b, ahead, backed=True):
    """A timber bench under riders whose seats' points lie on the line from a to b (on the floor): its top 4.5 over them, three legs, behind them a row of
    laced boards hanging from a bar."""
    a, b, ahead = V(a), V(b), V(ahead).normalized()
    along, s = (b - a).normalized(), Shape(name)
    for z0, z1 in ((-1.5, 1.35), (1.5, 4.2)):
        _plank(s, m, [a + ahead * z0 + UP * 4.5, a + ahead * z1 + UP * 4.5, b + ahead * z1 + UP * 4.5, b + ahead * z0 + UP * 4.5], -UP, m["planks"], 0.7)
    parts, long = [s.build()], (b - a).length
    n = max(1, round(long / 13))
    for i in range(n + 1):
        c = a + along * (1.2 + (long - 2.4) * i / n)
        for z in (-0.8, 3.4):
            parts += timber(f"{name}l{i}{z}", m, c + ahead * z, c + ahead * z + UP * 3.6, 1.3, up=ahead)
        parts += timber(f"{name}t{i}", m, c - ahead * 1.6 + UP * 3.3, c + ahead * 4.0 + UP * 3.3, 1.2)
        if backed:
            parts += forged(f"{name}p{i}", m, [c - ahead * 1.9, c - ahead * 2.0 + UP * 6, c - ahead * 2.3 + UP * 11.4], 1.2, 0.8, along)
    return parts


def bolts(name, m, at, along, n=5, long=12.0):
    """Harpoons for the crossbows lying in two notched timbers, n beside each other and one less on them."""
    c, d = V(at), V(along).normalized()
    side, parts = d.cross(UP), []
    for i, z in enumerate((-0.3 * long, 0.26 * long)):
        parts += timber(f"{name}t{i}", m, c + d * z - side * (0.75 * n) + UP * 0.75, c + d * z + side * (0.75 * n) + UP * 0.75, 1.5)
    s = Shape(name)
    for row in range(2):
        for i in range(n - row):
            p = c + side * ((i - (n - row - 1) / 2) * 1.35) + UP * (2.05 + 1.15 * row) + d * rand(-0.4, 0.4)
            s.new(rand(0.85, 1.1))
            s.bar(p - d * (long / 2), p + d * (long * 0.36), side * 0.32, UP * 0.32, m["wood"])
            s.bar(p + d * (long * 0.33), p + d * (long * 0.38), side * 0.5, UP * 0.5, m["frame"])
            s.bar(p + d * (long * 0.38), p + d * (long * 0.6), side * 0.72, UP * 0.36, m["raw"], taper=0.08)
    return parts + [s.build()]


def heap(name, m, at, w, h, l, mat="canvas", ropes=3):
    """Stores under a sheet, standing on `at`: w across, h high, l along, lashed down with ropes."""
    c, s = V(at), Shape(name)
    lumps = [(rand(-0.6, 0.6), rand(-0.6, 0.6), rand(0.05, 0.16)) for _ in range(6)]

    def spot(u, v, out=0.0):
        fall = max(0.0, 1 - abs(u) ** 3.6) ** 0.5 * max(0.0, 1 - abs(v) ** 4.5) ** 0.5
        y = h * fall * (0.86 + sum(q * math.exp(-((u - a) ** 2 + (v - b) ** 2) / 0.09) for a, b, q in lumps))
        return c + V((u * w / 2 * (1 + 0.05 * (1 - fall)), y + out, v * l / 2 * (1 + 0.04 * (1 - fall))))
    us, vs = [-1, -0.93, -0.72, -0.45, -0.15, 0.15, 0.45, 0.72, 0.93, 1], [-1, -0.94, -0.76, -0.5, -0.25, 0, 0.25, 0.5, 0.76, 0.94, 1]
    grid = [s.add([spot(u, v) for u in us], 0.95) for v in vs]
    for a, b in zip(grid, grid[1:]):
        for k in range(len(us) - 1):
            q = (a[k], a[k + 1], b[k + 1], b[k])
            mid = sum((s.v[i] for i in q), Vector()) / 4
            toward(s, q, mid - c + UP * 0.6 * h, m[mat], rand(0.92, 1.05))
    parts = [s.build()]
    lay = surface(parts[0])
    for i in range(ropes):
        v = -0.7 + 1.4 * (i + 0.5) / ropes
        r = Shape(f"{name}rope{i}")
        r.new(rand(0.9, 1.05))
        tubed(r, [lay(spot(u, v), UP, 0.22) if abs(u) < 0.95 else spot(u, v, 0.2) for u in (-1.02, -0.94, -0.72, -0.45, -0.15, 0.15, 0.45, 0.72, 0.94, 1.02)], 0.32, m["hemp"])
        parts.append(r.build())
    return parts


def chest(name, m, at, w=8.0, h=6.0, l=10.0, yaw=0.0):
    """A box of boards standing on `at`, bound with iron: a flat bar over each corner and two round it."""
    a = math.radians(yaw)
    z = Vector((math.sin(a), 0, math.cos(a)))
    x, c, s = Vector((z.z, 0, -z.x)), V(at), Shape(name)
    p = lambda i, j, k: c + x * (i * w / 2) + UP * (j * h) + z * (k * l / 2)  # noqa: E731
    down = -UP
    for i in range(3):
        u, v = -1 + 2 * i / 3, -1 + 2 * (i + 1) / 3
        _plank(s, m, [p(u, 1, -1) + x * 0.06, p(v, 1, -1) - x * 0.06, p(v, 1, 1) - x * 0.06, p(u, 1, 1) + x * 0.06], down, m["planks"], 0.5)
    for j in range(2):
        lo, hi = UP * 0.06, -UP * 0.06
        for e in (-1, 1):
            _plank(s, m, [p(e, j / 2, -1) + lo, p(e, (j + 1) / 2, -1) + hi, p(e, (j + 1) / 2, 1) + hi, p(e, j / 2, 1) + lo], -x * e, m["planks"], 0.4)
            _plank(s, m, [p(-1, j / 2, e) + lo * 2, p(-1, (j + 1) / 2, e) + hi * 2, p(1, (j + 1) / 2, e) + hi * 2, p(1, j / 2, e) + lo * 2], -z * e, m["planks"], 0.4)
    for k in (-0.62, 0.62):
        flat(s, m, p(-1, 1, k), p(1, 1, k), UP, 1.1, 0.25, "frame", False)
        for e in (-1, 1):
            flat(s, m, p(e, 0.03, k), p(e, 1, k), x * e, 1.1, 0.25, "frame", False)
    return [s.build()]
