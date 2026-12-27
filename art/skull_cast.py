"""Forms cast in one piece, as the game's ancient machines are: solids given as distance fields (negative inside, units of 10 cm, game space),
grown into each other with fillets, hollowed, cut, cracked and torn, then turned into one mesh of as many triangles as asked.

    g = Grid((-16, -13, -36), (16, 16, 36), 0.3)          the box and the step the field is sampled with (a wall is at least three steps thick)
    d = join_(ball(g.p, (0, 0, 0), 5), bar(g.p, (0, 0, 0), (0, 9, 0), 2), 1.0)      the fillet's size last
    d = cut_(d, drum(g.p, (0, 0, -9), (0, 0, 9), 1.5), 0.4)
    parts.append(g.mesh("lump", d, m["bone"], tris=900))

Every field function takes the points as p = (x, y, z), arrays of any shapes that broadcast (the grid's axes, or a list of points), so the
same functions tell afterwards what a face belongs to (mesh's pick and keep).
"""
import math

import bmesh
import bpy
import numpy as np
import openvdb
from mathutils import Vector

from blendkit import hull
from boatkit import own_uvs
from formkit import revolve


def _v(a):
    return np.asarray(a, dtype=np.float32)


def _unit(a):
    a = _v(a)
    return a / np.linalg.norm(a)


# --- putting together -----------------------------------------------------------------------------------------------------------------------

def join_(a, b, k=0.0):
    """Both, with a fillet of about k where they meet."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def cut_(a, b, k=0.0):
    """a without b, the edge rounded by about k."""
    return -join_(-a, b, k)


def both_(a, b, k=0.0):
    """What a and b share."""
    return -join_(-a, -b, k)


# --- solids ---------------------------------------------------------------------------------------------------------------------------------

def ball(p, c, r):
    return np.sqrt((p[0] - c[0]) ** 2 + (p[1] - c[1]) ** 2 + (p[2] - c[2]) ** 2) - r


def bar(p, a, b, r0, r1=None):
    """A round bar with round ends, its radius going from r0 to r1."""
    a, b = _v(a), _v(b)
    r1 = r0 if r1 is None else r1
    ba = b - a
    t = np.clip(sum((p[i] - a[i]) * ba[i] for i in range(3)) / float(ba @ ba), 0, 1)
    return np.sqrt(sum((p[i] - a[i] - ba[i] * t) ** 2 for i in range(3))) - (r0 + (r1 - r0) * t)


def _box2(u, v, a, b, r):
    """The distance to a rectangle of half sizes a, b with corners rounded by r, in its own plane."""
    q, s = np.abs(u) - a + r, np.abs(v) - b + r
    return np.sqrt(np.maximum(q, 0) ** 2 + np.maximum(s, 0) ** 2) + np.minimum(np.maximum(q, s), 0) - r


def drum(p, a, b, r0, r1=None, round_=0.4):
    """A turned drum from a to b, its rims rounded, its radius going from r0 to r1."""
    a, b = _v(a), _v(b)
    r1 = r0 if r1 is None else r1
    length = float(np.linalg.norm(b - a))
    w = (b - a) / length
    t = sum((p[i] - a[i]) * w[i] for i in range(3))
    rad = np.sqrt(np.maximum(sum((p[i] - a[i]) ** 2 for i in range(3)) - t * t, 0))
    r = r0 + (r1 - r0) * np.clip(t / length, 0, 1)
    q, s = rad - r + round_, np.abs(t - length / 2) - length / 2 + round_
    return np.sqrt(np.maximum(q, 0) ** 2 + np.maximum(s, 0) ** 2) + np.minimum(np.maximum(q, s), 0) - round_


def block(p, c, half, round_=0.4, axes=((1, 0, 0), (0, 1, 0), (0, 0, 1))):
    """A box of half sizes along axes, its edges rounded."""
    q = [np.abs(sum((p[i] - c[i]) * _unit(ax)[i] for i in range(3))) - h + round_ for ax, h in zip(axes, half)]
    return np.sqrt(sum(np.maximum(k, 0) ** 2 for k in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - round_


def hoop(p, c, axis, radius, across, deep, round_=0.4):
    """A ring round axis: half its width along the axis across, half its depth deep."""
    w = _unit(axis)
    t = sum((p[i] - c[i]) * w[i] for i in range(3))
    rad = np.sqrt(np.maximum(sum((p[i] - c[i]) ** 2 for i in range(3)) - t * t, 0))
    return _box2(t, rad - radius, across, deep, round_)


# --- outlines (a cut through everything along the third direction) ----------------------------------------------------------------------------

def outline(u, v, points):
    """The distance to a closed outline [(u, v)] in the plane."""
    pts = [_v(q) for q in points]
    d, s = None, None
    for i in range(len(pts)):
        a, b = pts[i], pts[i - 1]
        ex, ey = b - a
        wx, wy = u - a[0], v - a[1]
        t = np.clip((wx * ex + wy * ey) / max(1e-9, float(ex * ex + ey * ey)), 0, 1)
        dd = (wx - ex * t) ** 2 + (wy - ey * t) ** 2
        d = dd if d is None else np.minimum(d, dd)
        c1, c2, c3 = v >= a[1], v < b[1], ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -1.0, 1.0) if s is None else np.where(flip, -s, s)
    return (s * np.sqrt(d)).astype(np.float32)


def crack(u, v, points, width):
    """A crack along the way [(u, v)], widest in its middle, running out at its ends."""
    out = None
    n = len(points) - 1
    for i in range(n):
        a, b = _v(points[i]), _v(points[i + 1])
        e = b - a
        t = np.clip(((u - a[0]) * e[0] + (v - a[1]) * e[1]) / max(1e-9, float(e @ e)), 0, 1)
        s = (i + t) / n
        d = np.sqrt((u - a[0] - e[0] * t) ** 2 + (v - a[1] - e[1] * t) ** 2) - width * (4 * s * (1 - s)) ** 0.6
        out = d if out is None else np.minimum(out, d)
    return out


def zigzag(a, b, n, swing, rng):
    """A jagged way from a to b in the plane."""
    a, b = _v(a), _v(b)
    e = b - a
    side = _v((-e[1], e[0])) / max(1e-6, float(np.linalg.norm(e)))
    out = [tuple(a)]
    for i in range(1, n):
        out.append(tuple(a + e * ((i + rng.uniform(-0.3, 0.3)) / n) + side * (swing * rng.uniform(0.35, 1) * (1 if i % 2 else -1))))
    return out + [tuple(b)]


def ragged(points, rng, amount, step=1.4):
    """A closed outline with its edges torn: every edge broken into bits of about step, moved in and out by up to amount."""
    out = []
    n = len(points)
    for i in range(n):
        a, b = _v(points[i]), _v(points[(i + 1) % n])
        e = b - a
        length = float(np.linalg.norm(e))
        side = _v((-e[1], e[0])) / max(1e-6, length)
        k = max(1, int(round(length / step)))
        out.append(tuple(a))
        for j in range(1, k):
            out.append(tuple(a + e * ((j + rng.uniform(-0.25, 0.25)) / k) + side * amount * rng.uniform(-1, 1)))
    return out


def bumps(p, size, seed=1, n=6):
    """Soft unevenness between about -1 and 1, its waves about size long."""
    rng = np.random.default_rng(seed)
    out = 0
    for _ in range(n):
        k = rng.normal(size=3)
        k = k / np.linalg.norm(k) * (2 * math.pi / size) * rng.uniform(0.6, 1.5)
        out = out + np.sin(p[0] * k[0] + p[1] * k[1] + p[2] * k[2] + rng.uniform(0, 6.28))
    return (out / math.sqrt(n / 2)).astype(np.float32) * 0.6


# --- formkit's Body as a field ----------------------------------------------------------------------------------------------------------------

class BodyField:
    """A formkit.Body at points: d the distance off its surface, a the angle round it as Body.at takes it (degrees, 0 the +x side, 90 the
    top), u the same as a way along the surface from the top (units, + toward +x)."""

    def __init__(self, body, p, zs=400, grid=None):
        """grid (a Grid whose points p are): d is exact near the surface instead of an estimate, which runs off where the body tapers fast."""
        self.body = body
        z = np.linspace(body.z0, body.z1, zs)
        self._z, self._st = z, np.array([body.station(k) for k in z], dtype=np.float32)
        self.p = p
        f, x, y, n, r = self._f(p)
        e = 0.05
        gx = (self._f((p[0] + e, p[1], p[2]))[0] - self._f((p[0] - e, p[1], p[2]))[0]) / (2 * e)
        gy = (self._f((p[0], p[1] + e, p[2]))[0] - self._f((p[0], p[1] - e, p[2]))[0]) / (2 * e)
        gz = (self._f((p[0], p[1], p[2] + e))[0] - self._f((p[0], p[1], p[2] - e))[0]) / (2 * e)
        self.d = np.clip((f - 1) / np.maximum(np.sqrt(gx * gx + gy * gy + gz * gz), 0.02), -12, 12).astype(np.float32)
        if grid is not None:
            near = grid.distance([[body.at(k, a) for a in range(0, 360, 5)] for k in np.linspace(body.z0, body.z1, 90)], 4.5)
            self.d = np.where(np.abs(near) < 4.4, near, np.where(near > 0, np.maximum(self.d, 4.4), np.minimum(self.d, -4.4))).astype(np.float32)
        k = n / 2
        self.a = np.degrees(np.arctan2(np.copysign(np.abs(y) ** k, y), np.copysign(np.abs(x) ** k, x)))
        self.u = (np.radians(((90 - self.a) + 180) % 360 - 180) * r).astype(np.float32)

    def _f(self, p):
        w, y0, y1, n, dx = (np.interp(p[2], self._z, self._st[:, k]).astype(np.float32) for k in range(5))
        x, y = (p[0] - dx) / w, (p[1] - (y0 + y1) / 2) / ((y1 - y0) / 2)
        f = (np.abs(x) ** n + np.abs(y) ** n) ** (1 / n)
        return f, x, y, n, (w + (y1 - y0) / 2) / 2

    def within(self, a0, a1):
        """How far (units along the surface) a point is outside the angles a0..a1: negative between them."""
        w, y0, y1, _, _ = (np.interp(self.p[2], self._z, self._st[:, k]) for k in range(5))
        r = (w + (y1 - y0) / 2) / 2
        mid, half = (a0 + a1) / 2, (a1 - a0) / 2
        return (np.radians(np.abs((self.a - mid + 180) % 360 - 180) - half) * r).astype(np.float32)

    def patch(self, a0, a1, z0, z1, round_=0.6):
        """A rounded patch of the surface between two angles and two z (all the way through): a cage's window, a plate's outline."""
        w, y0, y1, _, _ = (np.interp(self.p[2], self._z, self._st[:, k]) for k in range(5))
        r = (w + (y1 - y0) / 2) / 2
        mid = (a0 + a1) / 2
        across = np.radians(np.abs((self.a - mid + 180) % 360 - 180)) * r
        return _box2(across, self.p[2] - (z0 + z1) / 2, np.radians((a1 - a0) / 2) * r, (z1 - z0) / 2, round_).astype(np.float32)

    def hoop(self, z, width, low, high, round_=0.3):
        """A hoop round the body at z, width wide, from low to high off its surface."""
        return _box2(self.p[2] - z, self.d - (low + high) / 2, width / 2, (high - low) / 2, round_).astype(np.float32)


def crumbs(me, least):
    """Drops the loose bits a ragged cut leaves: every piece with less surface than least (square units)."""
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, gone = set(), []
    for f in bm.faces:
        if f in seen:
            continue
        seen.add(f)
        piece, todo = [f], [f]
        while todo:
            for e in todo.pop().edges:
                for k in e.link_faces:
                    if k not in seen:
                        seen.add(k)
                        piece.append(k)
                        todo.append(k)
        if sum(k.calc_area() for k in piece) < least:
            gone += piece
    if gone:
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(me)
    bm.free()


# --- the grid ---------------------------------------------------------------------------------------------------------------------------------

class Grid:
    def __init__(self, lo, hi, step):
        self.lo, self.step = _v(lo), step
        n = [int(math.ceil((hi[k] - lo[k]) / step)) + 1 for k in range(3)]
        self.shape = tuple(n)
        self.p = tuple(np.meshgrid(*[lo[k] + step * np.arange(n[k], dtype=np.float32) for k in range(3)], indexing="ij", sparse=True))

    def distance(self, rows, most):
        """The distance to the closed surface through rows of game points (each row closed, the two ends filled), exact up to most, the same
        beyond."""
        n = len(rows[0])
        pts = [q for row in rows for q in row] + [tuple(np.mean(rows[k], axis=0)) for k in (0, -1)]
        quads = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(rows) - 1) for i in range(n)]
        last, at = (len(rows) - 1) * n, len(pts) - 2
        caps = [((i + 1) % n, i, at) for i in range(n)] + [(last + i, last + (i + 1) % n, at + 1) for i in range(n)]
        grid = openvdb.FloatGrid.createLevelSetFromPolygons((np.array(pts, np.float32) - self.lo) / self.step, triangles=np.array(caps, np.uint32), quads=np.array(quads, np.uint32),
                                                            halfWidth=most / self.step)
        out = np.empty(self.shape, np.float32)
        grid.copyToArray(out)
        return out * self.step

    def beads(self, runs, far=6.0):
        """The distance to round bars laid along runs of points: [(points, radius or one a point, whether it closes)]: a lip round an opening,
        a brow. Each bar is only worked out near itself."""
        out = np.full(self.shape, far, np.float32)
        for points, radius, closed in runs:
            n = len(points)
            rs = radius if hasattr(radius, "__len__") else [radius] * n
            for i in range(n if closed else n - 1):
                a, b, ra, rb = points[i], points[(i + 1) % n], rs[i], rs[(i + 1) % n]
                cut = []
                for k in range(3):
                    lo, hi = min(a[k], b[k]) - max(ra, rb) - 2.5, max(a[k], b[k]) + max(ra, rb) + 2.5
                    cut.append(slice(max(0, int((lo - self.lo[k]) / self.step)), max(0, int((hi - self.lo[k]) / self.step) + 2)))
                q = (self.p[0][cut[0]], self.p[1][:, cut[1]], self.p[2][:, :, cut[2]])
                if min(q[0].size, q[1].size, q[2].size) == 0:
                    continue
                out[tuple(cut)] = np.minimum(out[tuple(cut)], bar(q, a, b, ra, rb))
        return out

    def sample(self, field, q):
        """The field at game points q (n by 3), between the grid's own."""
        f = np.clip((q - self.lo) / self.step, 0, np.array(self.shape) - 1.001)
        i = f.astype(int)
        t = f - i
        out = 0
        for corner in range(8):
            e = np.array([corner & 1, corner >> 1 & 1, corner >> 2])
            w = np.where(e, t, 1 - t).prod(axis=1)
            j = i + e
            out = out + w * field[j[:, 0], j[:, 1], j[:, 2]]
        return out

    def _slope(self, field, q, reach=0.45):
        n = np.stack([self.sample(field, q + np.eye(3)[k] * reach) - self.sample(field, q - np.eye(3)[k] * reach) for k in range(3)], 1)
        return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)

    def _shading(self, me, field):
        """What shade_cast and bends need of the field: its slope at each corner of each face, taken a little way into the face where the
        vertex lies on a hard edge, and how far the form bends out (+) or in (-) at each vertex."""
        v, at = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loops), np.int32)
        mid, face, count = np.empty(len(me.polygons) * 3, np.float32), np.empty(len(me.polygons) * 3, np.float32), np.empty(len(me.polygons), np.int32)
        me.vertices.foreach_get("co", v)
        me.loops.foreach_get("vertex_index", at)
        me.polygons.foreach_get("center", mid)
        me.polygons.foreach_get("normal", face)
        me.polygons.foreach_get("loop_total", count)
        q, mid, face = (np.stack([-k[:, 0], k[:, 2], k[:, 1]], 1) for k in (v.reshape(-1, 3), mid.reshape(-1, 3), face.reshape(-1, 3)))
        mid, face = np.repeat(mid, count, axis=0), np.repeat(face, count, axis=0)
        n, side = self._slope(field, q)[at], self._slope(field, q[at] + (mid - q[at]) * 0.35)
        n = np.where((n * side).sum(1, keepdims=True) > 0.86, n, side)
        n = np.where((n * face).sum(1, keepdims=True) > 0.5, n, face)
        me.attributes.new("cast_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", np.stack([-n[:, 0], n[:, 2], n[:, 1]], 1).astype(np.float32).ravel())
        bend = sum(self.sample(field, q + np.eye(3)[k] * e) for k in range(3) for e in (-1.0, 1.0)) - 6 * self.sample(field, q)
        me.attributes.new("cast_bend", "FLOAT", "POINT").data.foreach_set("value", np.clip(bend, -1, 1).astype(np.float32))

    def mesh(self, name, field, mats, tris, keep=None, pick=None, smooth=0, least=6.0):
        """The surface of field as one part of about tris triangles. keep(p, n) -> which faces stay (hidden ones cost triangles), pick(p, n)
        -> which of mats each face has (p and n: the faces' middles and normals, tuples of arrays). Loose bits smaller than least go."""
        mats = mats if isinstance(mats, (list, tuple)) else [mats]
        h = self.step
        field = np.broadcast_to(field, self.shape).astype(np.float32)
        d = field.copy()
        far = 4 * h
        np.clip(d, -far, far, out=d)
        for k in range(3):   # closed at the box's sides
            side = [slice(None)] * 3
            for e in (0, -1):
                side[k] = e
                d[tuple(side)] = np.maximum(d[tuple(side)], 0.5 * h)
        grid = openvdb.FloatGrid(far)
        grid.copyFromArray(d)
        pts, _, quads = grid.convertToPolygons(isovalue=0.0, adaptivity=0.0)
        quads = quads.astype(np.int64)
        # Which way round VDB winds its faces: against the field's slope at some of them.
        c = pts[quads].mean(axis=1)
        n = np.cross(pts[quads[:, 1]] - pts[quads[:, 0]], pts[quads[:, 2]] - pts[quads[:, 0]])
        i = np.clip(np.round(c).astype(int), 1, np.array(self.shape) - 2)
        slope = np.stack([d[i[:, 0] + (k == 0), i[:, 1] + (k == 1), i[:, 2] + (k == 2)] - d[i[:, 0] - (k == 0), i[:, 1] - (k == 1), i[:, 2] - (k == 2)]
                          for k in range(3)], 1)
        if (n * slope).sum() < 0:
            quads, n = quads[:, ::-1], -n
        pts = pts * h + self.lo
        if keep is not None:
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            quads = quads[keep(tuple((c * h + self.lo).T), tuple(n.T))]
        used, quads = np.unique(quads, return_inverse=True)
        quads = quads.reshape(-1, 4)
        pts = pts[used]
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.stack([-pts[:, 0], pts[:, 2], pts[:, 1]], 1).tolist(), [], quads.tolist())
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        for mat in mats:
            me.materials.append(mat)
        if smooth:
            mod = ob.modifiers.new("smooth", "SMOOTH")
            mod.factor, mod.iterations = 0.5, smooth
        mod = ob.modifiers.new("decimate", "DECIMATE")
        mod.ratio, mod.use_collapse_triangulate = min(1.0, tris / max(1, 2 * len(quads))), True
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.convert(target="MESH")
        me = ob.data
        crumbs(me, least)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        if pick is not None:
            c, n = np.empty(len(me.polygons) * 3, np.float32), np.empty(len(me.polygons) * 3, np.float32)
            me.polygons.foreach_get("center", c)
            me.polygons.foreach_get("normal", n)
            c, n = c.reshape(-1, 3), n.reshape(-1, 3)
            index = pick((-c[:, 0], c[:, 2], c[:, 1]), (-n[:, 0], n[:, 2], n[:, 1]))
            me.polygons.foreach_set("material_index", np.asarray(index, dtype=np.int32))
        me.update()
        self._shading(me, field)
        return ob


def shade_cast(ob):
    """The cast parts of a joined mesh shaded by the fields they come from: thinned out, their own normals show every facet."""
    me = ob.data
    form = me.attributes.get("cast_normal")
    if form is None:
        return
    own, auto = np.empty(len(me.loops) * 3, np.float32), np.empty(len(me.loops) * 3, np.float32)
    form.data.foreach_get("vector", own)
    me.corner_normals.foreach_get("vector", auto)
    own = own.reshape(-1, 3)
    me.normals_split_custom_set(np.where(np.linalg.norm(own, axis=1, keepdims=True) > 0.5, own, auto.reshape(-1, 3)).tolist())


def bends(ob):
    """{a game point rounded to 0.01: how far the form bends out (+1) or in (-1) there} of a joined mesh's cast parts, for its dirt."""
    me = ob.data
    bend = me.attributes.get("cast_bend")
    return {} if bend is None else {spot((-v.co.x, v.co.z, v.co.y)): b.value for v, b in zip(me.vertices, bend.data)}


def spot(p):
    return round(p[0], 2), round(p[1], 2), round(p[2], 2)


# --- what the smith and the carpenter added ---------------------------------------------------------------------------------------------------

def turn(p, a):
    """Game point p turned by a (radians) about +y (a point on +z goes toward +x)."""
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def along(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def lean(ob):
    """One chamfer an edge: a second is lost at this size."""
    for mod in ob.modifiers:
        if mod.type == "BEVEL":
            mod.segments = 1


def grain(ob, way):
    """A timber's boards along way: the projection lays them across whatever lies along z."""
    lean(ob)
    way, tile = np.array(way) / np.linalg.norm(way), ob.data.materials[0]["tile"]

    def rule(p, n):
        across = np.cross(way, n)
        k = np.linalg.norm(across)
        return None if k < 0.5 else (float(across @ p) / k / tile, float(way @ p) / tile)

    return own_uvs(ob, rule)


def taper(name, a, b, r0, r1, mat, sides=6):
    """A bar thinner toward its end, its end cut slanting."""
    a, b = Vector(a), Vector(b)
    w = (b - a).normalized()
    u = w.cross(Vector((0.3, 0.9, 0.2))).normalized()
    v = w.cross(u)
    pts = [tuple(a + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r0) for k in range(sides)]
    pts += [tuple(b + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r1 + w * (0.8 * r1 * math.cos(math.tau * k / sides))) for k in range(sides)]
    return hull(name, pts, mat, 0)


def rod(name, a, b, r, mat, sides=8):
    """A round bar from a to b, its ends chamfered."""
    a, b = Vector(a), Vector(b)
    n = (b - a).length
    return revolve(name, tuple(a), tuple((b - a) / n), [(0, r * 0.8), (0.15, r), (n - 0.15, r), (n, r * 0.8)], mat, sides)


def nut(name, at, axis, r, thick, mat):
    """A six-sided nut standing on at."""
    return revolve(name, at, axis, [(0, r), (thick * 0.8, r), (thick, r * 0.8)], mat, 6)
