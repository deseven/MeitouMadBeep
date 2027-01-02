"""What the Kite (build.py) is made of, beside formkit's forms: bent poles, the ropes that bind them where they cross, and cloth stretched
between them: laced to its poles through eyelets, hanging in a belly, folded where it is pulled, painted in bands. Everything takes and gives
game points."""
import math
import random

import bmesh
from mathutils import Vector, noise

from common.blendkit import B, hull, mesh_object
from common.formkit import capped


def V(p):
    return Vector(p[:3])


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def spline(ctrl, n):
    """n + 1 points evenly spaced along a smooth way through ctrl, tuples of any length whose first three are the place (what follows, a radius
    say, goes along); or the points at the shares n of its length, where it bends in one place only."""
    shares = n if isinstance(n, (list, tuple)) else [i / n for i in range(n + 1)]
    pts = [tuple(float(c) for c in p) for p in ctrl]
    if len(pts) == 2:
        return [lerp(pts[0], pts[1], t) for t in shares]
    ext = [tuple(2 * a - b for a, b in zip(pts[0], pts[1])), *pts, tuple(2 * a - b for a, b in zip(pts[-1], pts[-2]))]
    dense = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1:i + 3]
        for k in range(16):
            t = k / 16
            dense.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                               for a, b, c, d in zip(p0, p1, p2, p3)))
    dense.append(pts[-1])
    way = [0.0]
    for a, b in zip(dense, dense[1:]):
        way.append(way[-1] + math.dist(a[:3], b[:3]))
    out, k = [], 0
    for t in shares:
        want = way[-1] * t
        while k < len(way) - 2 and way[k + 1] < want:
            k += 1
        out.append(lerp(dense[k], dense[k + 1], min(1.0, (want - way[k]) / max(1e-9, way[k + 1] - way[k]))))
    return out


class Pole:
    """A bent pole through ctrl [(x, y, z, radius)], to be asked where it is: at(t) by its length's share, by(axis, value) where its x (0), y or
    z (2) has that value."""

    def __init__(self, ctrl):
        self.ctrl, self.pts = ctrl, spline(ctrl, 200)

    def at(self, t):
        k = max(0.0, min(1.0, t)) * (len(self.pts) - 1)
        i = min(int(k), len(self.pts) - 2)
        return lerp(self.pts[i], self.pts[i + 1], k - i)

    def share(self, axis, value):
        for i, (a, b) in enumerate(zip(self.pts, self.pts[1:])):
            if (a[axis] - value) * (b[axis] - value) <= 0 and a[axis] != b[axis]:
                return (i + (value - a[axis]) / (b[axis] - a[axis])) / (len(self.pts) - 1)
        return 0.0 if abs(self.pts[0][axis] - value) < abs(self.pts[-1][axis] - value) else 1.0

    def by(self, axis, value):
        return self.at(self.share(axis, value))

    def way(self, t):
        return (V(self.at(t + 0.01)) - V(self.at(t - 0.01))).normalized()


# What the cut ends of a wood are made of (the wood's name: a material): the grain that runs along it doesn't run across its end, where it
# breaks up into bright dots.
END_GRAIN = {}


def sawn(name, rows, mat, tile=None):
    """formkit.capped, its two end faces in the wood's end grain."""
    ob = capped(name, rows, mat, tile)
    end = END_GRAIN.get(mat.name)
    if end:
        ob.data.materials.append(end)
        own = ob.data.attributes["uv_own"]
        for f in ob.data.polygons:
            if own.data[f.loop_start].vector[2] < 0.5:      # not unrolled along the wood: an end
                f.material_index = 1
    return ob


def limb(name, ctrl, mat, n=8, sides=8, power=2.0, flat=1.0, up=None, rough=0.0, seed=0.0, cap=(0.12, 0.12), tile=None):
    """A bent member through ctrl [(x, y, z, radius)]: a pole, a runner, a horn. Its section is round (power 2) or a rounded box (4 and more),
    flat times as deep along up as across; rough makes its surface uneven by that share of its radius; its ends are drawn in over cap times
    their radius (0: cut square)."""
    pts = spline(ctrl, n)
    pos = [V(p) for p in pts]
    rows, u = [], None
    first, last = [], []
    for i, p in enumerate(pos):
        d = (pos[min(i + 1, len(pos) - 1)] - pos[max(i - 1, 0)]).normalized()
        if up is not None:
            v = V(up) - d * V(up).dot(d)
            v = v.normalized() if v.length > 1e-4 else d.orthogonal().normalized()
            u = d.cross(v)
        else:
            u = (u - d * u.dot(d)).normalized() if u is not None else (d.cross(Vector((0, 1, 0))) if abs(d.y) < 0.95 else Vector((1, 0, 0)))
            u = (u - d * u.dot(d)).normalized()
            v = u.cross(d)

        def ring(centre, r, u=u, v=v):
            out = []
            for k in range(sides):
                a = math.tau * (k + (0.5 if power > 2.5 else 0.0)) / sides
                c, s = math.cos(a), math.sin(a)
                x, y = math.copysign(abs(c) ** (2 / power), c), math.copysign(abs(s) ** (2 / power), s) * flat
                q = centre + (u * x + v * y) * r
                if rough:
                    q += (u * x + v * y).normalized() * r * rough * 2 * noise.noise(q * 0.5 + Vector((seed, seed * 1.7, 3.1)))
                out.append(tuple(q))
            return out

        r = pts[i][3]
        rows.append(ring(p, r))
        if i == 0 and cap[0]:
            first = [ring(p - d * r * cap[0], r * 0.72)]
        if i == len(pos) - 1 and cap[1]:
            last = [ring(p + d * r * cap[1], r * 0.72)]
    return sawn(name, first + rows + last, mat, tile)


# --- rope -----------------------------------------------------------------------------------------------------------------------------------

# Where the ropes lie in rope.png (shares of its height) and how much of it each fills; between these shares of its width nothing crosses them.
ROPE_ROWS, ROPE_WIDE, ROPE_CLEAR = (0.231, 0.298, 0.365, 0.600), 0.030, (0.20, 0.80)


def cord(name, pts, mat, sides=5, closed=False, row=0):
    """A rope exactly through pts [(x, y, z, radius)], with one of the texture's ropes laid along it, so that its strands twist round it."""
    pos = [V(p) for p in pts]
    n = len(pos)
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    rings, along, u = [], [0.0], None
    for i, p in enumerate(pos):
        a = pos[i - 1] if closed or i else p
        b = pos[(i + 1) % n] if closed or i < n - 1 else p
        d = (b - a).normalized()
        u = (d.cross(Vector((0.31, 0.93, 0.2))) if u is None else u - d * u.dot(d)).normalized()
        v = d.cross(u)
        rings.append([bm.verts.new(B(p + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * pts[i][3])) for k in range(sides)])
        along.append(along[-1] + (pos[(i + 1) % n] - p).length)
    tile = math.pi * pts[0][3] / (2 * ROPE_WIDE)
    lo, hi = ROPE_CLEAR

    def uv(i, k):
        m = (along[i] / tile) % (2 * (hi - lo))
        w = 1 - abs(2 * k / sides - 1)
        return Vector((lo + (m if m < hi - lo else 2 * (hi - lo) - m), ROPE_ROWS[row % len(ROPE_ROWS)] + ROPE_WIDE * (2 * w - 1), 1.0))

    for i in range(n if closed else n - 1):
        for k in range(sides):
            corners = [(i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k)]
            f = bm.faces.new([rings[a % n][b % sides] for a, b in corners])
            f.smooth = True
            for loop, (a, b) in zip(f.loops, corners):
                loop[layer] = uv(a, b)
    if not closed:
        for ring in (rings[0], rings[-1]):
            bm.faces.new(ring)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    ob["cord"] = True       # its texture stays where it is laid (build.py)
    return ob


def rope(name, a, b, radius, mat, sides=6, row=0):
    """A taut rope from a to b, with a ring wherever the texture laid along it turns back (cord)."""
    a, b = V(a), V(b)
    step, long = (ROPE_CLEAR[1] - ROPE_CLEAR[0]) * math.pi * radius / (2 * ROPE_WIDE), (b - a).length
    places = [step * k for k in range(int(long / step - 0.05) + 1)] + [long]
    return cord(name, [(*a.lerp(b, x / long), radius) for x in places], mat, sides, row=row)


def square_to(d):
    u = d.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 0.05 else Vector((1, 0, 0))
    return u, u.cross(d).normalized()


def coil(name, at, way, radius, width, mat, turns=3, thick=0.2, steps=8, flat=1.0, start=0.0, sides=4):
    """One rope wound round a member in turns beside each other: a helix of that width along way about at, on the radius; flat makes the
    winding that much deeper upward."""
    c, d = V(at), V(way).normalized()
    u, v = square_to(d)
    pts, n = [], int(turns * steps)
    for i in range(n + 1):
        a = start + math.tau * i / steps
        r = radius + thick * 0.75
        pts.append((*(c + d * width * (i / n - 0.5) + u * math.cos(a) * r + v * math.sin(a) * r * flat), thick))
    return cord(name, pts, mat, sides, row=turns)


def wound(name, at, way, radius, mat, turns=3, thick=0.16, sides=7):
    """A few turns of rope round a member as one sleeve, the ropes side by side as they lie in the texture: for the small ties."""
    c, d = V(at), V(way).normalized()
    u, v = square_to(d)
    half, tile = turns * thick * 1.08, math.pi * thick / (2 * ROPE_WIDE)
    rows = ((-half - 0.03, radius - 0.04), (-half + thick * 0.35, radius + thick * 1.45), (half - thick * 0.35, radius + thick * 1.45), (half + 0.03, radius - 0.04))
    lo, hi = ROPE_CLEAR
    top, low = ROPE_ROWS[0] - ROPE_WIDE, ROPE_ROWS[turns - 1] + ROPE_WIDE
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    rings = [[bm.verts.new(B(c + d * x + (u * math.sin(math.tau * k / sides) - v * math.cos(math.tau * k / sides)) * r)) for k in range(sides)] for x, r in rows]
    for j in range(3):
        for k in range(sides):
            f = bm.faces.new([rings[j][k], rings[j][(k + 1) % sides], rings[j + 1][(k + 1) % sides], rings[j + 1][k]])
            f.smooth = True
            for loop, (a, b) in zip(f.loops, ((j, k), (j, k + 1), (j + 1, k + 1), (j + 1, k))):
                m = (math.tau * (radius + thick) * b / sides / tile) % (2 * (hi - lo))
                loop[layer] = Vector((lo + (m if m < hi - lo else 2 * (hi - lo) - m), top + (low - top) * (rows[a][0] + half + 0.03) / (2 * half + 0.06), 1.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    ob["cord"] = True
    return ob


def outline(points):
    """The convex outline of 2D points, counter-clockwise."""
    points = sorted({(round(x, 4), round(y, 4)) for x, y in points})

    def half(ps):
        out = []
        for p in ps:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out
    return half(points)[:-1] + half(points[::-1])[:-1]


def evenly(loop, n):
    """n points round a closed outline, closer together where it bends."""
    m, way = len(loop), []
    total = 0.0
    for i, p in enumerate(loop):
        a, b = loop[i - 1], loop[(i + 1) % m]
        bend = abs(math.remainder(math.atan2(b[1] - p[1], b[0] - p[0]) - math.atan2(p[1] - a[1], p[0] - a[0]), math.tau))
        way.append((total, p))
        total += bend * 1.1
        way.append((total, p))
        total += math.dist(p, b) * 0.35
    way.append((total, loop[0]))
    out, k = [], 0
    for i in range(n):
        want = total * i / n
        while way[k + 1][0] < want:
            k += 1
        (s0, p), (s1, q) = way[k], way[k + 1]
        out.append(lerp(p, q, (want - s0) / max(1e-9, s1 - s0)))
    return out


def bind(name, a, b, da, db, ra, rb, mat, turns=3, thick=0.16, steps=12, sides=4, wedge=None, wood=None):
    """Two members that cross, bound to each other: a and b the points of their middle lines where they pass, da and db their ways, ra and rb
    their radii. turns turns of rope over each of the two diagonals, every one laid tight over what it goes round and the second lot over the
    first. wedge (width, height, length, how far it is driven past the middle): a peg of wood under the crossing on a's outer side, that keeps
    it tight. Returns its parts."""
    a, b = V(a), V(b)
    n = b - a
    high = n.length
    n.normalize()
    da, db = (V(d) - n * V(d).dot(n) for d in (da, db))
    da.normalize()
    db.normalize()
    out = []
    for q, d in enumerate((da + db, da - db)):
        d.normalize()
        s = n.cross(d)
        lift = thick * 1.7 * q
        for t in range(turns):
            off = (t - (turns - 1) / 2) * thick * 1.98
            around = []
            for way, r, base in ((da, ra, 0.0), (db, rb, high)):
                slant = way.dot(s)
                shift, reach = way.dot(d) * off / slant, r / abs(slant)
                for k in range(28):
                    w = math.tau * k / 28
                    around.append((shift + math.cos(w) * (reach + thick), base + math.sin(w) * (r + thick + lift)))
            if wedge:
                slant = da.dot(s)
                shift = da.dot(d) * off / slant
                for side in (-1, 1):
                    around.append((shift + side * (wedge[0] / 2 / abs(slant) + thick * 0.5), -(ra + wedge[1] * 0.8 + thick + lift)))
            loop = [(*(a + d * x + n * y + s * off), thick) for x, y in evenly(outline(around), steps)]
            out.append(cord(f"{name}{q}{t}", loop, mat, sides, True, t + q))
    if wedge:
        wide, tall, long, past = wedge
        side = n.cross(da)
        pts = []
        for t, share in ((past - long, 0.12), (past - long * 0.45, 0.75), (past, 1.0)):
            for x in (-1, 1):
                for y in (0.35, -tall * share):
                    pts.append(tuple(a + da * t + side * x * wide * (0.42 + 0.08 * share) + n * (y - ra)))
        out.append(hull(f"{name}_wedge", pts, wood, 0.05))
    return out


# --- cloth ----------------------------------------------------------------------------------------------------------------------------------

def cloth(name, rows, top, under=None, thickness=0.28, pick=None, skip=None, up=(0, 1, 0), tile=None, rim=None):
    """A sheet of cloth or hide through rows of game points (each the same count) with a thickness: its outer face (the one toward up) of the
    material top, or of pick(j, i) for the cell of row j and column i; its other face of under, a material or such a pick; skip(j, i) leaves
    out a cell. Its texture lies flat on it (projected square to the sheet's own middle plane), so it neither shears nor is stretched."""
    under, tile = under or top, tile or top["tile"]
    rim = rim or (top if callable(under) else under)
    m, n = len(rows), len(rows[0])
    P = [[V(p) for p in row] for row in rows]
    N = [[None] * n for _ in range(m)]
    mean = Vector()
    for j in range(m):
        for i in range(n):
            a = P[j][min(i + 1, n - 1)] - P[j][max(i - 1, 0)]
            b = P[min(j + 1, m - 1)][i] - P[max(j - 1, 0)][i]
            k = a.cross(b)
            N[j][i] = k.normalized() if k.length > 1e-7 else Vector((0, 1, 0))
            mean += k
    turn = mean.dot(V(up)) < 0
    if turn:
        N = [[-k for k in row] for row in N]
        mean = -mean
    mean.normalize()
    e1 = P[m // 2][n - 1] - P[m // 2][0]
    e1 = (e1 - mean * e1.dot(mean)).normalized()
    e2 = mean.cross(e1)
    mats, index = [], {}

    def slot(mat):
        if mat.name not in index:
            index[mat.name] = len(mats)
            mats.append(mat)
        return index[mat.name]

    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    hi = [[bm.verts.new(B(p)) for p in row] for row in P]
    lo = [[bm.verts.new(B(P[j][i] - N[j][i] * thickness)) for i in range(n)] for j in range(m)]

    def face(corners, where, mat, smooth):
        if len({id(c) for c in corners}) < 3:
            return
        try:
            f = bm.faces.new(corners)
        except ValueError:
            return
        f.smooth, f.material_index = smooth, slot(mat)
        for loop, w in zip(f.loops, where):
            loop[layer] = Vector((w.dot(e1) / tile, -w.dot(e2) / tile, 1.0)) if w is not None else Vector((0, 0, 0))

    def gone(j, i):
        return j < 0 or i < 0 or j >= m - 1 or i >= n - 1 or bool(skip and skip(j, i))

    for j in range(m - 1):
        for i in range(n - 1):
            if gone(j, i):
                continue
            q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            if turn:
                q = q[::-1]
            mat = pick(j, i) if pick else top
            # Both faces are split along the same diagonal: a twisted cell's two sides would cut through each other else.
            a, b, c, d = (P[y][x] for y, x in q)
            for three in (((0, 1, 2), (0, 2, 3)) if (a - c).length <= (b - d).length else ((1, 2, 3), (1, 3, 0))):
                t = [q[k] for k in three]
                face([hi[y][x] for y, x in t], [P[y][x] for y, x in t], mat, True)
                face([lo[y][x] for y, x in reversed(t)], [P[y][x] for y, x in reversed(t)], under(j, i) if callable(under) else under, True)
            for (dj, di), (a, b) in (((-1, 0), ((j, i), (j, i + 1))), ((0, 1), ((j, i + 1), (j + 1, i + 1))), ((1, 0), ((j + 1, i + 1), (j + 1, i))),
                                     ((0, -1), ((j + 1, i), (j, i)))):
                if gone(j + dj, i + di):
                    if turn:
                        a, b = b, a
                    face([hi[b[0]][b[1]], hi[a[0]][a[1]], lo[a[0]][a[1]], lo[b[0]][b[1]]], [None] * 4, rim, False)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    ob = mesh_object(name, bm, mats[0])
    for mat in mats[1:]:
        ob.data.materials.append(mat)
    return ob


def strap(name, way, axis, width, mat, thickness=0.2, under=None):
    """A band of hide closed round way [game points], width wide along axis."""
    a = V(axis).normalized() * width / 2
    way = [V(p) for p in way] + [V(way[0])]
    middle = sum(way[:-1], Vector()) / (len(way) - 1)
    # Its outer face is away from the middle: cloth takes one way up for a whole sheet, so the band is made of its two halves.
    half = len(way) // 2
    out = []
    for k, part in enumerate((way[:half + 1], way[half:])):
        up = sum(part, Vector()) / len(part) - middle
        out.append(cloth(f"{name}{k}", [[tuple(p - a), tuple(p + a)] for p in part], mat, under, thickness, up=tuple(up)))
    return out


# Where a sail's cloth has its columns, from one pole to the other: close together where the laces fold it.
COLUMNS = (0.0, 0.06, 0.18, 0.36, 0.55, 0.74, 0.9, 1.0)


class Sail:
    """A quarter of a kite's sail: the cloth between two poles that cross and the edge between their outer ends. Its place p(u, v): u from the
    first pole (0) to the second (1), v from beside the crossing (0) to the outer edge (1), so that a line of one v runs along that edge.
    first and second are functions of v giving the pole's middle there, the way into the panel and the pole's radius; levels are the rows' v.
    It is laced to its poles at `laces` places (on the first, on the second): there its hem is drawn to the pole and folds run into the cloth;
    between them the hem gives way by scallop. With levels at the laces and half way between them every row is a fold's crest or its trough. It hangs by belly in its middle against out, its outer edge is drawn in by the share drawn of its length, and fold is how
    high its folds stand: those of the laces, and the long ones that fan out from its two outer corners."""

    def __init__(self, first, second, levels, laces=(6, 6), belly=1.0, drawn=0.05, gap=0.3, scallop=0.35, fold=0.2, seed=0.0, out=(0, 1, 0), columns=COLUMNS):
        self.first, self.second, self.levels, self.laces, self.columns = first, second, levels, laces, columns
        self.belly, self.drawn, self.gap, self.scallop, self.fold, self.seed, self.out = belly, drawn, gap, scallop, fold, seed, V(out)
        self.corner = tuple(self.side(which, v) for which, v in ((0, 0.0), (1, 0.0), (0, 1.0), (1, 1.0)))
        a0, b0, a1, b1 = self.corner
        self.inward = ((a0 + b0) / 2 - (a1 + b1) / 2).normalized()

    def place_of(self, which, k):
        """The v of lace k on the first (0) or the second (1) pole."""
        return (k + 0.5) / self.laces[which]

    def side(self, which, v):
        """The cloth's hem beside the first or the second pole at v."""
        c, way, r = (self.first, self.second)[which](v)
        k = v * self.laces[which] - 0.5
        k -= math.floor(k)
        slack = self.scallop * (4 * k * (1 - k)) ** 0.8 * min(1.0, 3 * (1 - v) * self.laces[which])
        return V(c) + V(way).normalized() * (r + self.gap + slack)

    def edge(self, u):
        """The outer edge at u."""
        a, b = self.corner[2:]
        return a.lerp(b, u) + self.inward * ((b - a).length * self.drawn * 4 * u * (1 - u))

    def flat(self, u, v):
        a0, b0, a1, b1 = self.corner
        inner = a0.lerp(b0, u) - self.inward * 0.18 * (a0 - b0).length * 4 * u * (1 - u)
        return self.side(0, v).lerp(self.side(1, v), u) + inner.lerp(self.edge(u), v) - a0.lerp(b0, u).lerp(a1.lerp(b1, u), v)

    def normal(self, u, v):
        e = 0.03
        n = (self.flat(min(1, u + e), v) - self.flat(max(0, u - e), v)).cross(self.flat(u, min(1, v + e)) - self.flat(u, max(0, v - e)))
        n = n.normalized() if n.length > 1e-9 else self.out
        return n if n.dot(self.out) > 0 else -n

    def rise(self, u, v):
        """How far the cloth stands out of the flat sheet at u and v."""
        a, b = self.side(0, v), self.side(1, v)
        wide = (b - a).length
        hang = -self.belly * (4 * u * (1 - u)) ** 0.8 * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.12 + 0.88 * v)))
        folds = 0.0
        # From each lace into the cloth, dying out over a hand or two.
        for n, far, slant in ((self.laces[0], u * wide, 0.05), (self.laces[1], (1 - u) * wide, -0.05)):
            k = v * n - 0.5 + slant * far
            folds += math.cos(math.tau * k) * math.exp(-far / 1.9) * min(1.0, 1.1 * far) * 1.25
        # From each outer corner, by which the whole sheet is pulled.
        for c, turn in ((u, 0.6), (1 - u, 2.1)):
            r, a = math.hypot(c, 1 - v), math.atan2(1 - v, max(c, 1e-6))
            folds += 0.95 * math.sin(math.pi * min(1.0, r / 0.85)) ** 1.5 * math.cos(6.2 * a + turn + self.seed)
        small = noise.noise(Vector((u * 5 + self.seed, v * 4, self.seed * 2.3)))
        rim = min(1.0, 14 * min(u, 1 - u)) * min(1.0, 0.25 + 6 * (1 - v))
        return hang + self.fold * (folds + 0.8 * small) * rim

    def p(self, u, v, lift=0.0):
        """The cloth at u and v, lifted off it."""
        return self.flat(u, v) + self.normal(u, v) * (self.rise(u, v) + lift)

    def sheet(self, name, top, under, thickness=0.26, bands=(), seen=(), rim=None):
        """The panel's cloth: bands [(v from, v to, material)] painted along its outer edge, seen the same on its other face."""
        rows = [[tuple(self.p(u, v)) for u in self.columns] for v in self.levels]

        def painted(plain, stripes):
            def pick(j, i):
                v = (self.levels[j] + self.levels[j + 1]) / 2
                return next((mat for a, b, mat in stripes if a <= v < b), plain)
            return pick

        return cloth(name, rows, top, painted(under, seen), thickness, painted(top, bands), None, tuple(self.out), rim=rim or top)

    def hem(self, name, radius, mat, ends, n=9, sides=6):
        """The hem of the outer edge, sewn over a rope, from pole to pole (ends: the points it is tied at)."""
        pts = [(*self.p(i / n, 1.0, -0.13), radius) for i in range(n + 1)]
        ob = limb(name, [(*ends[0][:3], radius * 0.7), *pts[1:-1], (*ends[1][:3], radius * 0.7)], mat, n + 2, sides, cap=(0, 0))
        return ob

    def on_sheet(self, u, v):
        """The place at u and v on the sheet as it is made, flat between its rows and columns."""
        def cell(at, x):
            k = next((k for k in range(len(at) - 2) if x < at[k + 1]), len(at) - 2)
            return at[k], at[k + 1], (x - at[k]) / (at[k + 1] - at[k])
        (u0, u1, a), (v0, v1, b) = cell(self.columns, u), cell(self.levels, v)
        return self.p(u0, v0).lerp(self.p(u1, v0), a).lerp(self.p(u0, v1).lerp(self.p(u1, v1), a), b)

    def eyelet(self, which, k):
        """The hole of lace k beside its first (0) or second (1) pole: its place and the cloth's normal."""
        v = self.place_of(which, k)
        wide = (self.side(1, v) - self.side(0, v)).length
        u = min(0.3, 0.62 / wide)
        u = u if which == 0 else 1 - u
        return self.on_sheet(u, v), self.normal(u, v)

    def patch(self, name, u0, u1, v0, v1, mat, thickness=0.12, lift=0.15, seed=1):
        """A piece sewn on over u0..u1 and v0..v1, its outline uneven; its rows and columns are the sheet's, so that it follows its folds."""
        rng = random.Random(seed)
        us, vs = ([a, *(x for x in at if a + 0.04 < x < b - 0.04), b] for at, a, b in ((self.columns, u0, u1), (self.levels, v0, v1)))
        rows = []
        for j, v in enumerate(vs):
            row = []
            for i, u in enumerate(us):
                a, b = i in (0, len(us) - 1), j in (0, len(vs) - 1)
                du = 0.10 * (u1 - u0) * rng.uniform(-1, 1) if a else 0
                dv = 0.10 * (v1 - v0) * rng.uniform(-1, 1) if b else 0
                if a and b:     # a corner is rounded, never drawn out
                    du, dv = (0.06 * (u1 - u0) * (1 if i == 0 else -1), 0.10 * (v1 - v0) * (1 if j == 0 else -1))
                row.append(tuple(self.on_sheet(u + du, v + dv) + self.normal(u, v) * lift))
            rows.append(row)
        return cloth(name, rows, mat, None, thickness, up=tuple(self.out))

    def stitches(self, name, u0, u1, v0, v1, mat, count=(4, 3), size=0.55, lift=0.15, seed=1):
        """The big stitches round such a piece, count along its u and its v, from it over its edge into the sheet it is sewn on."""
        rng, out = random.Random(seed), []
        where = [(u0 + (u1 - u0) * (k + 0.5) / count[0], v, 0, s) for k in range(count[0]) for v, s in ((v0, -1), (v1, 1))]
        where += [(u, v0 + (v1 - v0) * (k + 0.5) / count[1], s, 0) for k in range(count[1]) for u, s in ((u0, -1), (u1, 1))]
        for k, (u, v, du, dv) in enumerate(where):
            step = size * rng.uniform(0.8, 1.2) / (self.on_sheet(u + 0.02 * du, v + 0.02 * dv) - self.on_sheet(u, v)).length * 0.02
            n = self.normal(u, v)
            pts = [self.on_sheet(u + du * step * q, v + dv * step * q) + n * h for q, h in ((-1, lift + 0.03), (0.1, lift + 0.12), (1, 0.03))]
            out.append(cord(f"{name}{k}", [(*q, 0.09) for q in pts], mat, 4))
        return out


def lacing(name, one, two, which, radius, mat, washer, up):
    """What holds two panels to the pole between them: one cord wound along it, up out of an eyelet in one's hem, over the pole, down through
    the other's and on under the pole to the next; round each eyelet a washer of hide on both faces of the cloth. which: the pole's place in
    the panels (0 their first, 1 their second); up: which way is over."""
    upv, pts, out = V(up), [], []
    pole = one.first if which == 0 else one.second
    n = one.laces[which]
    for k in range(n):
        (a, na), (b, nb) = one.eyelet(which, k), two.eyelet(which, k)
        v = one.place_of(which, k)
        c, _, r = pole(v)
        c, r = V(c), r + radius
        pts += [a - na * 0.5, a + na * 0.32, c + (a - c).normalized() * r * 0.75 + upv * r * 0.75, c + upv * r * 1.02,
                c + (b - c).normalized() * r * 0.75 + upv * r * 0.75, b + nb * 0.32, b - nb * 0.5]
        if k < n - 1:
            c, _, r = pole(v + 0.5 / n)
            pts.append(V(c) - upv * (r + radius))
        for side, (q, nq) in enumerate(((a, na), (b, nb))):
            out.append(washer_on(f"{name}_eye{k}{side}", q, nq, 0.44, washer))
    out.append(cord(f"{name}_cord", [(*p, radius) for p in pts], mat, 4))
    return out


def washer_on(name, at, normal, radius, mat, seed=0):
    """A scrap of hide sewn on both faces of a cloth at one of its points, as cut: no two are alike."""
    u = normal.cross(Vector((0.3, 0.2, 0.9))).normalized()
    v = normal.cross(u)
    rng = random.Random(name)
    corners = [(math.tau * (k + rng.uniform(-0.2, 0.2)) / 5, radius * rng.uniform(0.85, 1.3)) for k in range(5)]
    return capped(name, [[tuple(at + normal * h + (u * math.cos(a) + v * math.sin(a)) * r) for a, r in corners] for h in (-0.31, 0.06)], mat)


def smooth_cords(ob, kinds):
    """Smooths ob's thin tubes of the materials named kinds all round: five sides are enough for a rope then."""
    me = ob.data
    soft = {i for i, mat in enumerate(me.materials) if mat.name.startswith(kinds)}
    sharp = me.attributes.get("sharp_edge")
    if sharp:
        for f in me.polygons:
            if f.material_index in soft:
                for k in f.loop_indices:
                    sharp.data[me.loops[k].edge_index].value = False


def ribbon(name, start, way, length, width, mat, seed=0, n=6, fall=0.6, across=(1, 0, 0)):
    """A strip of cloth tied at start, blown along way and falling by that share of its length, frayed at its end."""
    p, d, a = V(start), V(way).normalized(), V(across).normalized()
    rows = []
    for j in range(n + 1):
        t = j / n
        c = p + d * length * t + Vector((0, -fall * length * t * t, 0)) + a * 0.45 * math.sin(4.2 * t + seed) + d.cross(a) * 0.4 * math.sin(6.0 * t + seed * 2)
        w = width * (0.3 + 0.7 * min(1.0, 2.5 * t)) / 2 * (1 + 0.25 * noise.noise(Vector((t * 5, seed, 2.0))))
        tilt = Vector((0, 0.35 * math.sin(5 * t + seed), 0))
        rows.append([tuple(c + a * w + tilt), tuple(c - a * w - tilt + (d * 0.7 if j == n else Vector()))])
    return cloth(name, rows, mat, None, 0.12, up=tuple(d.cross(a)))


def bows(name, start, way, places, mats, line, size=1.0, seed=0):
    """A kite's tail: a line hanging from start through way (steps from point to point), a rag tied across it at each of places (shares of
    it), of the materials mats in turn."""
    pts = [V(start)]
    for step in way:
        pts.append(pts[-1] + V(step))
    out = [cord(name, [(*p, 0.17) for p in pts], line, 5)]
    rng = random.Random(seed)
    for k, t in enumerate(places):
        x = t * (len(pts) - 1)
        i = min(int(x), len(pts) - 2)
        c, d = pts[i].lerp(pts[i + 1], x - i), (pts[i + 1] - pts[i]).normalized()
        a = rng.uniform(-0.5, 0.5)
        u, v = square_to(d)
        side = u * math.sin(a) + v * math.cos(a)
        face = side.cross(d)
        mat = mats[k % len(mats)]
        for e in (-1, 1):
            rows, long = [], size * rng.uniform(1.25, 1.6)
            for j in range(4):
                f = j / 3
                q = c + side * e * (0.12 + long * f) - Vector((0, 1, 0)) * size * 0.55 * f * f + face * 0.22 * math.sin(4 * f + k)
                w = d * size * (0.16 + 0.62 * f)
                rows.append([tuple(q - w), tuple(q + w + (side * e * -0.3 if j == 3 else Vector()))])
            out.append(cloth(f"{name}_rag{k}{e}", rows, mat, None, 0.12, up=tuple(face)))
        out.append(limb(f"{name}_tie{k}", [(*(c + d * 0.3 * size), 0.3 * size), (*(c - d * 0.3 * size), 0.3 * size)], mat, 1, 6, cap=(0.3, 0.3)))
    return out


def stub(name, pole, t, around, length, mat):
    """What an axe left of a branch on a pole at t: around, the way it stood out."""
    c, d = pole.at(t), pole.way(t)
    out = V(around) - d * V(around).dot(d)
    out = (out.normalized() + d * 0.5).normalized()
    p = V(c) + out * c[3] * 0.7
    return limb(name, [(*p, c[3] * 0.5), (*(p + out * length), c[3] * 0.36)], mat, 1, 6, cap=(0, 0.1))
