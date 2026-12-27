"""What the Bard takes beside the armourers' standard parts (lacedkit), in their manner: forged bars bent any way, stiff hides cut to a grid of points,
skirts of slats whose length and slope change along the line, broad boards that lap round a corner, laces and straps laid over whatever is uneven, leaf
springs. As the kit's own parts, each function takes the kit's materials and returns a list of Blender objects; points are the game's.
"""
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

import lacedkit as wk
from lacedkit import SIZES, UP, Frame, Shape, V, _band, _cross, _mat, _oval, _round, _slat, _turned


def rnd(a, b):
    return wk._rng.uniform(a, b)


def between(table, t):
    """The row of numbers at t in a table {t: numbers or a number}, run evenly between its rows."""
    keys = sorted(table)
    t = min(max(t, keys[0]), keys[-1])
    a = max(k for k in keys if k <= t)
    b = min(k for k in keys if k >= t)
    f = 0 if a == b else (t - a) / (b - a)
    p, q = table[a], table[b]
    return p + (q - p) * f if isinstance(p, (int, float)) else tuple(x + (y - x) * f for x, y in zip(p, q))


# --- bars and straps ------------------------------------------------------------------------------------------------------------------------

def forged(name, m, points, size, up=(0, 1, 0), mat="iron", ends=True, taper=None):
    """The kit's forged bar bent along points, its broad faces towards up all the way; ends: beaten flat (put a point a little before such an end), True,
    False or "first"; taper: its size at each point as a share."""
    s, pts, up = Shape(name), [V(p) for p in points], V(up).normalized()
    k = SIZES.get(size, size)
    s.new(rnd(0.95, 1.05))
    rings, run = [], 0.0
    for i, p in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        t = ((b - p).normalized() + (p - a).normalized()).normalized()
        h = t.cross(up).normalized()
        v = h.cross(t).normalized()
        w, e = (1.12, 0.5) if i in {True: (0, len(pts) - 1), "first": (0,)}.get(ends, ()) else (1, 1)
        q = taper[i] if taper else 1
        run += (p - a).length
        ring = s.add([p + h * (x * q + rnd(-0.012, 0.012) * k) + v * (y * q + rnd(-0.012, 0.012) * k) for x, y in _oval(k, w, e)])
        for j, c in enumerate(ring):
            s.uv[c] = (run, 0.6 * k * abs(j - 3))
        rings.append(ring)
    shades = [rnd(0.88, 1.12) for _ in range(6)]
    for a, b in zip(rings, rings[1:]):
        s.loft(b, a, _mat(m, mat), shades)
    s.cap(s.add([s.v[i] for i in rings[0]]), _mat(m, mat))
    s.cap(s.add([s.v[i] for i in rings[-1]]), _mat(m, mat), back=True)
    return [s.build()]


def slab(name, m, a, b, half_across, half_up, mat="deck", shade=1.0):
    """A plain squared bar or board from a to b with the half sections given as vectors."""
    s = Shape(name)
    s.new(rnd(0.92, 1.06))
    s.bar(V(a), V(b), V(half_across), V(half_up), _mat(m, mat), shade)
    return [s.build()]


def girth(s, m, pts, outs, sides, width=1.5, thick=0.22, deep=0.3, stitch=True, rivets="both", mat="strap"):
    """The kit's strap along points of a surface that turns, into the shape s: outs the way it faces, sides the direction of its width, one of each a
    point; rivets where it ends: "both", "first" or None."""
    s.new(rnd(0.9, 1.05))
    run, t = [0.0], 0.0
    for a, b in zip(pts, pts[1:]):
        t += (b - a).length
        run.append(t)
    lines = []
    for e, h, dirt in ((-0.5, -deep, 0.6), (-0.46, thick * 0.75, 0.85), (-0.33, thick, 1.0), (0.33, thick, 1.0), (0.46, thick * 0.75, 0.85), (0.5, -deep, 0.6)):
        i = s.add([p + d * (e * width + rnd(-0.04, 0.04)) + o * h for p, o, d in zip(pts, outs, sides)], dirt)
        for k, u in zip(i, run):
            s.uv[k] = (u, e * width)
        lines.append(i)
    flip = (pts[1] - pts[0]).cross(sides[0]).dot(outs[0]) < 0
    for a, b in zip(lines, lines[1:]):
        s.loft(*((b, a) if flip else (a, b)), _mat(m, mat), closed=False)
    for e in (-0.4, 0.4) if stitch else ():
        for i in range(len(pts) - 1):
            k = max(1, round((pts[i + 1] - pts[i]).length / 0.95))
            for j in range(k):
                q = []
                for w, y in ((0.25, -0.035), (0.72, -0.035), (0.72, 0.035), (0.25, 0.035)):
                    t = (j + w) / k
                    d, o = sides[i].lerp(sides[i + 1], t), outs[i].lerp(outs[i + 1], t)
                    q.append(pts[i].lerp(pts[i + 1], t) + d * (e * width + y) + o * (thick + 0.02))
                f = s.add(q)
                s.face(f[::-1] if flip else f, m["cord"], 0.5)
    for i, j in {"both": ((0, 1), (-1, -2)), "first": ((0, 1),)}.get(rivets, ()):
        for e in (-0.24, 0.24):
            s.stud(pts[i] + (pts[j] - pts[i]).normalized() * 0.6 + sides[i] * (e * width) + outs[i] * 0.2, outs[i], m["iron"], 0.17 * width)


def ribbon(name, m, points, outs, side=None, **kw):
    """The strap as a part of its own; outs: one direction or one a point; side: the direction of its width (default square to both)."""
    pts = [V(p) for p in points]
    outs = [V(outs).normalized()] * len(pts) if isinstance(outs[0], (int, float)) else [V(o).normalized() for o in outs]
    way = [(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    s = Shape(name)
    girth(s, m, pts, outs, [V(side).normalized()] * len(pts) if side is not None else [o.cross(d).normalized() for o, d in zip(outs, way)], **kw)
    return [s.build()]


def clamp(name, m, at, along, size, width=1.5, out=(1, 0, 0), mat="strap", thick=0.22, grow=1.03):
    """A band drawn round a forged bar of that size at a point of it, two rivets on the side it shows (out)."""
    d, out, k = V(along).normalized(), V(out).normalized(), SIZES.get(size, size)
    up = d.cross(out).normalized()
    up = up if up.y >= 0 else -up
    s, ring = Shape(name), [(x * grow, y * grow) for x, y in _oval(k)]
    pts = [V(at) + out * x + up * y for x, y in ring]
    outs = [(out * (x / 0.27) + up * (y / 0.2)).normalized() for x, y in ring]
    _band(s, m, pts, outs, d, width, thick, _mat(m, mat), stitch=False, closed=True, deep=0.12)
    for e in (-0.24, 0.24):
        s.stud(V(at) + out * (0.78 * k * 0.52 * grow + 0.2) + up * (0.24 * k * grow) + d * (e * width), (out * 0.89 + up * 0.45).normalized(), m["iron"], 0.16 * width)
    return [s.build()]


def cap(name, m, at, out, size, grow=1.1, thick=0.3, mat="iron"):
    """The flat lid on the end of a forged bar of that size, at the bar's end, facing out: the bar's own outline a little larger, four bolts."""
    k, s = SIZES.get(size, size), Shape(name, Frame(at, out))
    s.new(rnd(0.95, 1.05))
    a, b, c = (s.add([(x * q, y * q, w) for x, y in _oval(k)], d) for q, w, d in ((grow, -0.06, 0.8), (grow, 0.6 * thick, 1.0), (0.93 * grow, thick, 1.0)))
    s.cap(a, _mat(m, mat), 0.9, back=True)
    s.loft(a, b, _mat(m, mat), 0.95)
    s.loft(b, c, _mat(m, mat), [rnd(1.0, 1.25) for _ in a])
    s.cap(c, _mat(m, mat))
    for x in (-0.27, 0.27):
        for y in (-0.23, 0.23):
            s.stud(V((x * k, y * k, thick)), V((0, 0, 1)), m["raw"], 0.075 * k, 0.05 * k)
    return [s.build()]


def disc(name, m, at, out, radius, thick, mat="iron", n=10, bolts=0):
    """A flat round plate with its back at `at` (a pipe's flange, a foot, a washer), with bolts near its rim."""
    s = Shape(name, Frame(at, out))
    s.new(rnd(0.92, 1.05))
    _turned(s, [(0, radius), (0.7 * thick, radius), (thick, 0.92 * radius)], _mat(m, mat), n)
    for i in range(bolts):
        a = math.tau * (i + 0.5) / bolts
        s.stud(V((0.72 * radius * math.cos(a), 0.72 * radius * math.sin(a), thick)), V((0, 0, 1)), m["raw"], 0.13 * radius, 0.1 * radius)
    return [s.build()]


def eye(name, m, at, out, hang, radius=0.52):
    """A lashing ring on a plate at a point of a surface that faces out; hang: the way the ring lies."""
    at, out, hang = V(at), V(out).normalized(), V(hang).normalized()
    s, side = Shape(name), out.cross(hang).normalized()
    s.new()
    s.bar(at - side * 0.62 + out * 0.07, at + side * 0.62 + out * 0.07, hang * 0.36, out * 0.09, m["iron"])
    for e in (-0.42, 0.42):
        s.stud(at + side * e + out * 0.16, out, m["raw"], 0.13)
    c, n, rings = at + hang * (0.8 * radius) + out * 0.3, 8, []
    for i in range(n):
        a = math.tau * i / n
        d = side * math.cos(a) + hang * math.sin(a)
        rings.append(s.add([c + d * (radius + 0.11 * math.cos(q)) + out * (0.11 * math.sin(q)) for q in (math.tau * k / 5 for k in range(5))]))
    turned = side.cross(hang).dot(out) > 0
    for a, b in zip(rings, rings[1:] + rings[:1]):
        s.loft(*((a, b) if turned else (b, a)), m["raw"])
    return [s.build()]


# --- hides ----------------------------------------------------------------------------------------------------------------------------------

def sheet(name, m, rows, out, mat="skin", thick=0.32, shade=1.0, edge=0.72):
    """A stiff hide over a grid of points (rows from its head to its foot), its other side and its edges too. out: the way its outer side faces, a
    direction or a point it faces away from given as ("from", point)."""
    s = Shape(name)
    s.new(rnd(0.95, 1.05))
    rows = [[V(p) for p in row] for row in rows]
    nr, nc = len(rows), len(rows[0])
    hint = (lambda p: p - V(out[1])) if out[0] == "from" else (lambda p: V(out))
    front, back = [], []
    u = [0.0]
    for a, b in zip(rows[nr // 2], rows[nr // 2][1:]):
        u.append(u[-1] + (b - a).length)
    v = [0.0]
    for a, b in zip(rows, rows[1:]):
        v.append(v[-1] + (b[nc // 2] - a[nc // 2]).length)
    turned = None
    for i in range(nr):
        f, g = [], []
        for j in range(nc):
            a = rows[i][min(j + 1, nc - 1)] - rows[i][max(j - 1, 0)]
            b = rows[min(i + 1, nr - 1)][j] - rows[max(i - 1, 0)][j]
            n = a.cross(b).normalized()
            turned = (n.dot(hint(rows[i][j])) < 0) if turned is None else turned
            n = -n if turned else n
            rim = i in (0, nr - 1) or j in (0, nc - 1)
            p = rows[i][j] + n * (0 if rim else rnd(-0.05, 0.05))
            f += s.add([p], edge if rim else rnd(0.9, 1.0))
            g += s.add([p - n * thick], 0.6)
            s.uv[f[-1]] = s.uv[g[-1]] = (u[j], v[i])
        front.append(f)
        back.append(g)
    for i in range(nr - 1):
        for j in range(nc - 1):
            q = (front[i][j], front[i][j + 1], front[i + 1][j + 1], front[i + 1][j])
            w = (back[i][j], back[i][j + 1], back[i + 1][j + 1], back[i + 1][j])
            s.face(q[::-1] if turned else q, _mat(m, mat), shade)
            s.face(w if turned else w[::-1], _mat(m, mat), 0.8 * shade)
    ring = [(0, j) for j in range(nc)] + [(i, nc - 1) for i in range(1, nr)] + [(nr - 1, j) for j in range(nc - 2, -1, -1)] + [(i, 0) for i in range(nr - 2, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        q = (front[a[0]][a[1]], back[a[0]][a[1]], back[b[0]][b[1]], front[b[0]][b[1]])
        s.face(q[::-1] if turned else q, _mat(m, mat), 0.85 * shade)
    return [s.build()]


def cushion(s, m, at, half_u, half_v, high, corner=0.65, straps=False):
    """A hide cushion on a flat part, into the shape s: the middle of its underside at `at` in the shape's frame; straps: two over it."""
    at = V(at)
    s.new()
    outline = ((-1, -1, 1, 0), (1, -1, -1, 0), (1, -1, 0, 1), (1, 1, 0, -1), (1, 1, -1, 0), (-1, 1, 1, 0), (-1, 1, 0, -1), (-1, -1, 0, 1))
    ring = lambda k, w, dirt=1.0: s.add([at + V((k * (a * half_u + c * corner), k * (b * half_v + d * corner), w)) for a, b, c, d in outline], dirt)  # noqa: E731
    r = [ring(0.96, 0, 0.7), ring(1.02, 0.36 * high), ring(0.97, 0.77 * high), ring(0.82, high)]
    for a, b in zip(r, r[1:]):
        s.loft(a, b, m["hide"])
    s.cap(r[-1], m["hide"])
    for u in (-0.52 * half_u, 0.52 * half_u) if straps else ():
        pts = [at + V((u, k * half_v, w * high)) for k, w in ((-1.05, 0.05), (-0.86, 0.92), (0, 1.0), (0.86, 0.92), (1.05, 0.05))]
        _band(s, m, pts, [V((0, a, b)).normalized() for a, b in ((-1, 0.1), (-0.4, 1), (0, 1), (0.4, 1), (1, 0.1))], V((1, 0, 0)), 0.8, 0.12, stitch=False)


def tarp(name, m, xs, zs, top, hem, mat="canvas", thick=0.12):
    """A canvas thrown over a load that lies between xs and zs (two numbers each): top(x, z), the load's height; its edges hang to the height hem in
    loose folds."""
    ways = ((-1.02, 1), (-1.0, 0.5), (-0.96, 0.08), (-0.82, 0), (-0.42, 0), (0, 0), (0.42, 0), (0.82, 0), (0.96, 0.08), (1.0, 0.5), (1.02, 1))
    cx, hx, cz, hz = sum(xs) / 2, abs(xs[1] - xs[0]) / 2, sum(zs) / 2, abs(zs[1] - zs[0]) / 2
    rows = []
    for j, (w, a) in enumerate(ways):
        row = []
        for i, (u, b) in enumerate(ways):
            x, z, d = cx + hx * u, cz + hz * w, max(a, b)
            fold = d * ((0.26 if (i + j) % 2 else -0.1) + rnd(-0.05, 0.05))
            row.append(V((x + fold * u * (b >= a), top(x, z) * (1 - d) + hem * d + rnd(-0.08, 0.08), z + fold * w * (a >= b))))
        rows.append(row)
    return sheet(name, m, rows, ("from", (cx, hem, cz)), mat, thick)


def stretched(name, m, heads, feet, out, bar, bulge=0.3, hem=1.0, dip=0.4):
    """A hide laced to a bar over it: heads and feet, an odd count of points along its upper and its lower edge, an eyelet at every second one, between
    which the edge hangs dip lower; bar: the points of the bar's underside over the eyelets; out: the way it faces; hem: the strap along its foot."""
    heads, feet, out, n = [V(p) for p in heads], [V(p) for p in feet], V(out).normalized(), len(heads)
    rows = []
    for t in (0, 0.12, 0.36, 0.7, 1):
        row = []
        for k, (a, b) in enumerate(zip(heads, feet)):
            down = (b - a).normalized()
            along = math.sin(math.pi * k / (n - 1))
            loose = (k % 2) * (1 - t) ** 3
            row.append(a.lerp(b, t) + down * (dip * loose) + out * (bulge * math.sin(math.pi * t ** 0.8) * (0.4 + 0.6 * along) + 0.12 * loose))
        rows.append(row)
    p = sheet(name, m, rows, out)
    eyes = [a + (b - a).normalized() * 0.32 + out * 0.1 for a, b in list(zip(heads, feet))[::2]]
    p += cording(f"{name}cord", m, bar, eyes)
    if hem:
        p += ribbon(f"{name}hem", m, [q + (rows[-2][k] - q).normalized() * (hem / 2) + out * 0.1 for k, q in enumerate(rows[-1])], out, side=(heads[0] - feet[0]), width=hem)
    return p


def cording(name, m, heads, feet, radius=0.13, mat="cord"):
    """One cord going up and down between two lines of points, as a hide is laced to its bar."""
    way = [q for a, b, i in zip(heads, feet, range(len(heads))) for q in ((a, b) if i % 2 else (b, a))]
    s, pts = Shape(name), [V(p) for p in way]
    for a, b in zip(pts, pts[1:]):
        d = (b - a).normalized()
        x = d.cross(UP if abs(d.y) < 0.9 else Vector((0, 0, 1))).normalized()
        s.new(rnd(0.85, 1.05))
        s.bar(a, b, x * radius, d.cross(x) * radius, _mat(m, mat))
    return [s.build()]


# --- slats and boards -----------------------------------------------------------------------------------------------------------------------

def hang(name, m, line, lean, length, side=1, mat="paint", wide=2.3, ties=2, belt=1.5, mats=None, laces=(0.32, 0.76), roll=4.5):
    """Slats hanging from a line of points that runs from the front to the back (side 1: on +x, -1: on -x; from +x to -x with side 1 across the tail),
    laced over a leather board under a strap: lean, how far they stand out (degrees), and length, one a point; mats {slat: material}."""
    path, lean, length = [V(p) for p in line], [math.radians(a) for a in lean], list(length)
    if side < 0:
        path, lean, length = path[::-1], lean[::-1], length[::-1]
    outs = []
    for i in range(len(path)):
        o = sum(((b - a).normalized().cross(UP) for a, b in zip(path[max(0, i - 1):i + 1], path[max(0, i - 1) + 1:i + 2])), Vector())
        o.y = 0
        outs.append(o.normalized())
    run = [0.0]
    for a, b in zip(path, path[1:]):
        run.append(run[-1] + (b - a).length)

    def at(t):
        """At t along the line: its point, the way down its slats, the way they face and how long they are."""
        i = next((i for i in range(len(path) - 1) if t <= run[i + 1] + 1e-6), len(path) - 2)
        k = (t - run[i]) / (run[i + 1] - run[i])
        o, a = outs[i].lerp(outs[i + 1], k).normalized(), lean[i] + (lean[i + 1] - lean[i]) * k
        return path[i].lerp(path[i + 1], k), o * math.sin(a) - UP * math.cos(a), o * math.cos(a) + UP * math.sin(a), length[i] + (length[i + 1] - length[i]) * k
    s = Shape(name)
    feet = [p + d * q for p, d, _, q in (at(t) for t in run)]
    n = max(1, round((run[-1] + sum((b - a).length for a, b in zip(feet, feet[1:]))) / 2 / wide))
    joints = [at(run[-1] * i / n) for i in range(n + 1)]
    edges = [s.add([p + d * (q + v if v < 0 else v) + o * w for p, d, o, q in joints], 0.8) for v, w in ((-0.7, 0.0), (-0.7, 0.26), (0.5, 0.26), (0.5, 0.0))]
    for a, b in zip(edges, edges[1:] + edges[:1]):
        s.loft(a, b, m["board"], closed=False)
    s.face([q[0] for q in edges][::-1], m["board"])
    s.face([q[-1] for q in edges], m["board"])
    put, mats = [], mats or {}
    for i in range(n):
        (a0, d0, o0, q0), (a1, d1, o1, q1) = joints[i], joints[i + 1]
        tall = (q0 + q1) / 2
        a0, a1 = a0 + o0 * 0.3, a1 + o1 * 0.3
        f0, f1 = a0 + d0 * tall, a1 + d1 * tall
        u, x = ((a0 + a1) - (f0 + f1)).normalized(), (a1 - a0) + (f1 - f0)
        pitch = x.length / 2
        x = (x - u * x.dot(u)).normalized()
        z, turn, tilt = x.cross(u), math.radians(roll * rnd(0.6, 1.4)), math.radians(rnd(-0.9, 0.9))
        x = x * math.cos(turn) + z * math.sin(turn)
        u, x = u * math.cos(tilt) + x * math.sin(tilt), x * math.cos(tilt) - u * math.sin(tilt)
        c, h = (a0 + a1 + f0 + f1) / 4, tall * rnd(0.975, 1.02)
        k = i if side > 0 else n - 1 - i          # counted from the front
        _slat(s, m, c, x, u, pitch * 1.05, h, _mat(m, mats.get(k, mats.get(k - n, mat))), lapped=i > 0, whole=i in (0, n - 1))
        wk._laid.append((c, x, u, pitch, h, h / 2))
        put.append((c, x, u, pitch, h))
    for i in range(n - 1) if ties else ():
        if i % int(ties):
            continue
        (c, x, u, p, h), (c2, x2, _, p2, _h) = put[i], put[i + 1]
        d = (c2 - c).normalized()
        o = d.cross(u).normalized()
        for v in laces:
            _cross(s, (c + x * (p / 2) + c2 - x2 * (p2 / 2)) / 2 + u * (h * v - h / 2 + rnd(-0.1, 0.1)) + o * (wk.THICK + 0.05), d, u, o, m["tie"], p / 1.9)
    if belt:
        pts = [(p + d * (0.2 + belt / 2) + o * 0.98, o, -d) for p, d, o, _ in (at(t) for t in run)]
        girth(s, m, [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts], belt)
        pts = [(p - d * 0.12 + o * 0.55, -d, o) for p, d, o, _ in (at(t) for t in run)]          # over the slats' heads
        girth(s, m, [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts], 1.35, 0.18, stitch=False, rivets=None)
    return [s.build()]


def boards(name, m, lines, away, mat="paint", way=1, thick=0.75, lift=0.4, over=0.55, lining="board", mats=None):
    """Broad boards between successive lines of points, lapping over each other (the kit's lames where a line hardly turns). away: a point they all
    face away from, or a function (a point) -> that point. Returns the parts and the outward directions [line][point]."""
    lines = [[V(p) for p in line] for line in lines]
    far, outs = away if callable(away) else (lambda p: V(away)), []
    for i, line in enumerate(lines):
        a, b, row = lines[max(0, i - 1)], lines[min(len(lines) - 1, i + 1)], []
        for k, p in enumerate(line):
            q = (line[min(len(line) - 1, k + 1)] - line[max(0, k - 1)]).cross(b[k] - a[k]).normalized()
            row.append(q if q.dot(p - far(p)) >= 0 else -q)
        outs.append(row)
    s = Shape(name)
    wk._lames(s, m, lines, mat, way, thick=thick, lift=lift, over=over, outs=outs, lining=lining, mats=mats)
    return [s.build()], outs


def surface(parts):
    """Where a line from outside meets the parts: (a point, the way out there) -> the point on them, to lay a strap on what is uneven."""
    points, faces = [], []
    for ob in parts:
        n = len(points)
        points += [V((-v.co.x, v.co.z, v.co.y)) for v in ob.data.vertices]
        faces += [[n + i for i in q.vertices] for q in ob.data.polygons]
    tree = BVHTree.FromPolygons(points, faces)
    return lambda p, out: tree.ray_cast(p + out * 4, -out)[0] or p


def laced(name, m, on, spots, size=1.0, mat="tie"):
    """Crossed ties over laps, all alike and drawn taut from edge to edge: spots [(point, along the lap, across it, out)], on: the surface they lie on."""
    s, ts = Shape(name), (-1, -0.66, -0.4, -0.15, 0.12, 0.4, 0.66, 1)
    for at, along, across, out in spots:
        for k in (-1, 1):
            a = math.radians(k * rnd(26, 31))
            d = (across * math.cos(a) + along * math.sin(a)).normalized()
            side, half = out.cross(d).normalized() * (0.17 * size), 1.1 * size * rnd(0.95, 1.05)
            s.new(rnd(0.85, 1.1))
            rows, high = [], [(on(at + d * (t * half), out) - at).dot(out) for t in ts]
            for i, t in enumerate(ts):
                h = max((high[a] + (high[b] - high[a]) * (t - ts[a]) / (ts[b] - ts[a]) for a in range(i) for b in range(i + 1, len(ts))), default=high[i])
                if h > high[i] + 0.01 and i not in (3, 4):          # in the air between two that lie
                    continue
                p = at + d * (t * half) + out * (max(h, high[i]) + (0.02 if abs(t) == 1 else 0.13 + 0.07 * (k > 0)))
                rows.append(s.add([p - side, p + side]))
            for a_, b_ in zip(rows, rows[1:]):
                s.face((a_[1], a_[0], b_[0], b_[1]) if d.cross(side).dot(out) > 0 else (a_[0], a_[1], b_[1], b_[0]), _mat(m, mat))
    return [s.build()]


def roll(name, m, points, radius, mat="strap", sides=6):
    """A round leather edging along points (a board's or a hide's rim)."""
    pts, s = [V(p) for p in points], Shape(name)
    rings, run = [], 0.0
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        h = t.cross(UP).normalized()
        v = h.cross(t)
        run += (p - pts[max(i - 1, 0)]).length
        ring = s.add([p + h * (radius * math.cos(a)) + v * (radius * math.sin(a)) for a in (math.tau * k / sides for k in range(sides))])
        for k, q in enumerate(ring):
            s.uv[q] = (run, k * radius)
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        s.loft(b, a, _mat(m, mat))
    s.cap(rings[0], _mat(m, mat))
    s.cap(rings[-1], _mat(m, mat), back=True)
    return [s.build()]


def buckler(name, m, at, out, radius, face="hide", up=(0, 1, 0)):
    """A round shield, the middle of its back at `at`: a dished board under hide, an iron rim and boss, two straps crossed over it."""
    s, r, n = Shape(name, Frame(at, out, up)), radius, 14
    s.new(rnd(0.95, 1.05))
    dish = lambda q: 0.2 * r * (1 - q * q)  # noqa: E731
    _turned(s, [(0, 0.94 * r), (0.02, 1.03 * r), (0.34, 1.03 * r), (0.38, 0.9 * r), (0.32 + dish(0.62), 0.62 * r), (0.32 + dish(0.3), 0.3 * r)],
            [m["board"], m["iron"], m["iron"], _mat(m, face), _mat(m, face)], n, [0.9, 1.0, 1.15, 1.0, 1.0])
    _turned(s, [(0.3 + dish(0.3), 0.33 * r), (0.42 + dish(0.3), 0.31 * r), (0.6 + dish(0), 0.2 * r), (0.72 + dish(0), 0.08 * r)], m["iron"], 10)
    for a in (28, 118):
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        for e in (-1, 1):
            pts = [d * (e * q * r) + V((0, 0, 0.36 + dish(q))) for q in (0.29, 0.6, 0.9)]
            _band(s, m, pts, [(V((0, 0, 1)) + d * (e * 0.4 * q)).normalized() for q in (0.29, 0.6, 0.9)], d.cross(V((0, 0, 1))), 0.26 * r, 0.12, stitch=False, deep=0.1)
            s.stud(d * (e * 0.94 * r) + V((0, 0, 0.38)), V((0, 0, 1)), m["iron"], 0.09 * r)
    return [s.build()]


# --- running gear ---------------------------------------------------------------------------------------------------------------------------

def leaves(name, m, at, half, rise, count=4, width=1.25, thick=0.28, mat="raw"):
    """A leaf spring along z, its longest leaf's middle at `at`, half its length to each eye, the eyes rise higher; count leaves, each shorter one under
    the last. A strap of iron on either side of the middle, an eye at each end."""
    s, c = Shape(name), V(at)
    for i in range(count):
        k = 1 - 0.22 * i
        s.new(rnd(0.85, 1.1))
        rows = []
        for t in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1):
            z = half * k * t
            y = rise * (z / half) ** 2 - thick * i
            w = width / 2 * (0.86 if abs(t) == 1 and i else 1)
            rows.append(s.add([c + V(q) for q in ((-w, y - thick * 0.46, z), (w, y - thick * 0.46, z), (w, y + thick * 0.46, z), (-w, y + thick * 0.46, z))], 0.9, 0.3))
        for a, b in zip(rows, rows[1:]):
            s.loft(a, b, _mat(m, mat))
        s.cap(rows[0], _mat(m, mat), back=True)
        s.cap(rows[-1], _mat(m, mat))
    low, top = -thick * (count - 0.5) - 0.1, thick * 0.5 + 0.1
    for e in (-1, 1):
        s.new()
        for y0, y1 in ((low - 0.14, low), (top, top + 0.14)):
            s.bar(c + V((0, (y0 + y1) / 2, e * 0.95 - 0.28)), c + V((0, (y0 + y1) / 2, e * 0.95 + 0.28)), V((width / 2 + 0.16, 0, 0)), V((0, 0.14, 0)), m["iron"])
        for x in (-1, 1):
            s.bar(c + V((x * (width / 2 + 0.12), low, e * 0.95)), c + V((x * (width / 2 + 0.12), top, e * 0.95)), V((0.14, 0, 0)), V((0, 0, 0.28)), m["iron"])
    parts = [s.build()]
    for e in (-1, 1):
        q = Shape(f"{name}eye{e}", Frame(c + V((0, rise, e * half)), (1, 0, 0)))
        _turned(q, [(-width / 2 - 0.2, 0.36), (width / 2 + 0.2, 0.36)], m["iron"], 8)
        parts.append(q.build())
    return parts


def bundle(name, m, at, length, columns=2, layers=3, wide=1.9, mats=()):
    """Slats strapped into a bundle that lies along z, the middle of its foot at `at`."""
    s, c, n = Shape(name), V(at), 0
    for j in range(layers):
        for i in range(columns):
            x = (i - (columns - 1) / 2) * wide * 1.02 + rnd(-0.12, 0.12)
            mat = mats[n % len(mats)] if mats else "paint"
            _slat(s, m, c + V((x, j * 0.56, rnd(-0.35, 0.35))), V((-1, 0, 0)), V((0, 0, 1)), wide * 0.98, length * rnd(0.95, 1.0), _mat(m, mat), bend=0.02, dent=0.5, whole=True)
            n += 1
    w, h = columns * wide / 2 + 0.12, layers * 0.56 + 0.05
    parts = [s.build()]
    for e in (-0.27, 0.3):
        q = Shape(f"{name}strap{e}")
        ring = [(-w, 0.12), (-w + 0.12, -0.06), (w - 0.12, -0.06), (w, 0.12), (w, h - 0.25), (w - 0.3, h), (-w + 0.3, h), (-w, h - 0.25)]
        pts = [c + V((x, y, e * length)) for x, y in ring]
        _band(q, m, pts, [V((x / w, (y - h / 2) / h * 2, 0)).normalized() for x, y in ring], V((0, 0, 1)), 1.25, 0.18, stitch=False, closed=True, deep=0.1)
        for d in (-0.3, 0.3):
            q.stud(c + V((0.6, h + 0.18, e * length + d)), UP, m["iron"], 0.2)
        parts.append(q.build())
    return parts


def bedroll(name, m, at, half, radius):
    """A blanket rolled up and strapped twice, lying along x: flattened by its weight, the turns of its cloth to be seen at the ends."""
    s, r, n = Shape(name), rnd, 12
    s.new()

    def ring(x, k):
        """Once round from the blanket's free edge, which stands out by its thickness."""
        return [V(at) + V((x, 0.86 * radius * k * (1 + 0.13 * i / n) * math.sin(a), 1.06 * radius * k * (1 + 0.13 * i / n) * math.cos(a))) for i, a in ((i, 0.7 + math.tau * i / n) for i in range(n + 1))]
    xs = (-1, -0.94, -0.62, -0.5, -0.38, 0, 0.4, 0.52, 0.64, 0.95, 1)
    rows = [s.add(ring(half * x, k)) for x, k in zip(xs, (0.93, 1.0, 1.02, 0.86, 1.0, 1.03, 1.02, 0.86, 1.0, 1.0, 0.94))]
    for a, b in zip(rows, rows[1:]):
        s.loft(b, a, m["canvas"], [r(0.7, 0.88) for _ in range(n + 1)])
    for e, row in ((-1, rows[0]), (1, rows[-1])):
        s.cap(s.add([s.v[i] - V((e * 0.14, 0, 0)) for i in row], 0.5), m["board"], 0.7, back=e > 0)
        turns, last = 8 * 5 // 2, None
        for i in range(turns + 1):          # the cloth's edge, winding in
            a, k = 0.7 + math.tau * i / 8, 0.98 - 0.86 * i / turns
            d = V((0, 0.86 * math.sin(a), 1.06 * math.cos(a))) * radius
            q = [V(at) + V((e * (half + w), 0, 0)) + d * c for c, w in ((k, -0.14), (k, 0.03), (k - 0.17, 0.03), (k - 0.17, -0.14))]
            now = s.add(q)
            for j in range(3) if last else ():
                f = (last[j], now[j], now[j + 1], last[j + 1])
                s.face(f if e < 0 else f[::-1], m["canvas"], 0.72)
            last = now
    p = [s.build()]
    for x in (-0.5, 0.52):
        g, loop = Shape(f"{name}strap{x}", Frame(V(at) + V((half * x, 0, 0)), (1, 0, 0), (0, 1, 0))), []
        for u, v in _round(10, 0.93 * radius):
            loop.append(V((u * 1.06, v * 0.88, 0)))
        _band(g, m, loop, [q.normalized() for q in loop], V((0, 0, 1)), 0.75, 0.16, stitch=False, closed=True)
        p.append(g.build())
    return p
