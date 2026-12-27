"""Thick, rounded, ribbed, plated and torn forms, beside blendkit's boxes and tubes: what the game's ancient wrecks
are made of. Everything takes and gives game points (units of 10 cm; x across, y up, z forward) and returns Blender objects that
blendkit.join takes. Curved surfaces carry their own tiling UVs (uv_own, read by blendkit.export_tiled), so a texture runs along them without
the seams of the box projection.

    pod = Body([(-20, 0.5, -1, 1, 2), (-16, 5, -5, 5, 2.6), (10, 6, -6, 6, 3), (18, 3, -3, 2.5, 2.2)])      # z, half width, bottom, top, squareness
    parts += pod.plates("skin", m["paint"], [-16, -8, 0, 10], [(-60, 60), (62, 118), (120, 240)], thickness=0.5, gap=0.25, rng=rng)
    parts += [pod.rib(f"rib{z}", m["dark"], z, 0.9, 0.8) for z in (-16, -8, 0, 10)]
    hole = torn_hole("hole", pod.at(3, 40), pod.normal(3, 40), 2.4, rng); cut(plate, hole)
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from blendkit import B, mesh_object


def V(p):
    return Vector(p)


def _uv(ob, coords):
    """Own tiling UVs: coords[vertex index] = (u, v) in tiles, or a function of (vertex index) per corner."""
    attr = ob.data.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    for loop in ob.data.loops:
        u, v = coords[loop.vertex_index]
        attr.data[loop.index].vector = (u, v, 1.0)


def _solid(ob, thickness, offset=-1.0, even=True):
    """Thickens ob and applies it, remembering each face's side of the plate for lined. The new rim's faces are projected on export: with the
    UVs of the edge they grew from their texture would be drawn out into stripes across the plate's thickness. even keeps the thickness the
    same round corners, but runs away at a torn edge's thin triangles."""
    for _ in range(2):
        ob.data.materials.append(ob.data.materials[0])
    mod = ob.modifiers.new("solid", "SOLIDIFY")
    mod.thickness, mod.offset, mod.use_even_offset, mod.material_offset, mod.material_offset_rim = thickness, offset, even, 1, 2
    apply(ob)
    me = ob.data
    sides = [f.material_index for f in me.polygons]
    me.attributes.new("plate_side", "INT", "FACE").data.foreach_set("value", sides)
    own = me.attributes.get("uv_own")
    for f, side in zip(me.polygons, sides):
        f.material_index = 0
        if side == 2:
            f.use_smooth = False
            if own is not None:
                for i in f.loop_indices:
                    own.data[i].vector = (0, 0, 0)
    while len(me.materials) > 1:
        me.materials.pop(index=len(me.materials) - 1)


def lined(ob, inside=None, rim=None):
    """Gives a plate with a thickness (grid, skin, a turned wall) another material on its inner face and one on its cut edges: a bright raw
    or rusty inside behind a painted shell, a torn edge of bare metal."""
    apply(ob)
    me = ob.data
    slots = {}
    for side, mat in ((1, inside), (2, rim)):
        if mat is not None:
            me.materials.append(mat)
            slots[side] = len(me.materials) - 1
    sides = me.attributes["plate_side"].data
    for f in me.polygons:
        f.material_index = slots.get(sides[f.index].value, 0)
    return ob


def bevel(ob, width, segments=2, angle=32):
    mod = ob.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method, mod.angle_limit = width, segments, "ANGLE", math.radians(angle)
    return ob


def apply(ob):
    """The object's modifiers applied (needed before cutting it by hand or reading its vertices)."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    return ob


# --- grids: every curved surface here -------------------------------------------------------------------------------------------------------

def grid(name, rows, mat, thickness=0.0, closed=False, tile=None, outward=None, edge=0.0, even=True):
    """A surface through rows of game points (every row the same count), rows running along v and points along u; closed joins each row's
    ends. thickness makes it a plate (grown inward, against its normals); outward is a point the surface must face away from (its normals are
    turned if they don't; default: the middle of all points). edge bevels the plate's rim."""
    tile = tile or mat["tile"]
    bm = bmesh.new()
    n = len(rows[0])
    verts = [[bm.verts.new(B(p)) for p in row] for row in rows]
    # Lengths along u (with the row's own closing step) and v for the UVs.
    us, vs = [], [0.0]
    for row in rows:
        acc = [0.0]
        for i in range(1, n):
            acc.append(acc[-1] + (V(row[i]) - V(row[i - 1])).length)
        us.append(acc)
    for j in range(1, len(rows)):
        vs.append(vs[-1] + sum((V(rows[j][i]) - V(rows[j - 1][i])).length for i in range(n)) / n)
    # One u a column (the rows' mean), so a texture doesn't shear where the rows' lengths change (a dome, a nose).
    mean = [sum(acc[i] for acc in us) / len(us) for i in range(n)]
    turn = mean[-1] + sum((V(row[0]) - V(row[-1])).length for row in rows) / len(rows)
    layer = bm.loops.layers.float_vector.new("uv_own")
    span = range(n if closed else n - 1)
    for j in range(len(rows) - 1):
        for i in span:
            k = (i + 1) % n
            quad = [(j, i), (j, k), (j + 1, k), (j + 1, i)]
            corners = [verts[a][b] for a, b in quad]
            if len(set(corners)) < 4 or (corners[0].co - corners[1].co).length < 1e-6 and (corners[2].co - corners[3].co).length < 1e-6:
                continue
            f = bm.faces.new(corners)
            f.smooth = True
            for loop, (a, b) in zip(f.loops, quad):
                u = turn if closed and k == 0 and b == 0 else mean[b]
                loop[layer] = Vector((u / tile, -vs[a] / tile, 1.0))
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
    # Facing: away from `outward`.
    centre = B(outward) if outward is not None else sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
    bm.normal_update()
    if sum(f.normal.dot(f.calc_center_median() - centre) * f.calc_area() for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    if thickness:
        _solid(ob, thickness, even=even)
        if edge:
            bevel(ob, edge, 1, 50)
    return ob


def capped(name, rows, mat, tile=None):
    """A closed solid through closed rows of game points, its two ends filled."""
    ob = grid(name, rows, mat, closed=True, tile=tile)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    ends = [e for e in bm.edges if e.is_boundary]
    if ends:
        # The fill copies its neighbours' UVs, which smear over an end: it is projected instead.
        layer = bm.loops.layers.float_vector.get("uv_own")
        for f in bmesh.ops.holes_fill(bm, edges=ends, sides=0)["faces"]:
            for loop in f.loops:
                loop[layer] = Vector((0, 0, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def _angle(a):
    return math.radians(a)


def superellipse(w, y0, y1, n, angle):
    """The point (x, y) at angle (degrees: 0 the +x side, 90 the top) of a rounded section of half width w from y0 to y1; n 2 is an ellipse,
    4 and more a box with rounded corners, under 2 a diamond."""
    c, s = math.cos(_angle(angle)), math.sin(_angle(angle))
    h, mid = (y1 - y0) / 2, (y1 + y0) / 2
    e = 2.0 / n
    return w * math.copysign(abs(c) ** e, c), mid + h * math.copysign(abs(s) ** e, s)


class Body:
    """A rounded body along z: stations (z, half width, bottom y, top y, squareness[, x offset]) with smooth sections between them. Its skin,
    plates, ribs, stringers and what is bolted on it all follow the same surface."""

    def __init__(self, stations, smooth=True):
        self.st = sorted([tuple(s) + (0.0,) * (6 - len(s)) for s in stations])
        self.smooth = smooth

    @property
    def z0(self):
        return self.st[0][0]

    @property
    def z1(self):
        return self.st[-1][0]

    def station(self, z):
        st = self.st
        if z <= st[0][0]:
            return st[0][1:]
        if z >= st[-1][0]:
            return st[-1][1:]
        i = next(k for k in range(len(st) - 1) if st[k][0] <= z <= st[k + 1][0])
        a, b = st[i], st[i + 1]
        t = (z - a[0]) / max(1e-9, b[0] - a[0])
        if not self.smooth:
            return tuple(a[k] + (b[k] - a[k]) * t for k in range(1, 6))
        out = []
        for k in range(1, 6):   # monotone cubic: smooth, never past its stations
            def slope(j):
                if j <= 0 or j >= len(st) - 1:
                    return 0.0 if 0 < j < len(st) else (st[min(max(j, 0) + 1, len(st) - 1)][k] - st[min(max(j, 0), len(st) - 2)][k]) / max(
                        1e-9, st[min(max(j, 0) + 1, len(st) - 1)][0] - st[min(max(j, 0), len(st) - 2)][0])
                d0 = (st[j][k] - st[j - 1][k]) / max(1e-9, st[j][0] - st[j - 1][0])
                d1 = (st[j + 1][k] - st[j][k]) / max(1e-9, st[j + 1][0] - st[j][0])
                return 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)
            h = b[0] - a[0]
            m0, m1 = slope(i) * h, slope(i + 1) * h
            t2, t3 = t * t, t * t * t
            out.append((2 * t3 - 3 * t2 + 1) * a[k] + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * b[k] + (t3 - t2) * m1)
        return tuple(out)

    def _raw(self, z, angle):
        w, y0, y1, n, dx = self.station(z)
        x, y = superellipse(max(w, 1e-4), y0, max(y1, y0 + 1e-4), max(n, 0.5), angle)
        return Vector((x + dx, y, z))

    def normal(self, z, angle):
        """The surface's outward normal there (game space)."""
        e = 0.05
        za, zb = max(self.z0, z - e), min(self.z1, z + e)
        along = self._raw(zb, angle) - self._raw(za, angle)
        round_ = self._raw(z, angle + 1) - self._raw(z, angle - 1)
        n = round_.cross(along)
        if n.length < 1e-9:
            return Vector((0, 0, 1 if z > (self.z0 + self.z1) / 2 else -1))
        n.normalize()
        w, y0, y1, _, dx = self.station(z)
        out = self._raw(z, angle) - Vector((dx, (y0 + y1) / 2, z))
        return n if n.dot(out) >= 0 or out.length < 1e-6 else -n

    def at(self, z, angle, lift=0.0):
        """The game point on the surface at z and angle (0 the +x side, 90 the top), lifted off it."""
        p = self._raw(z, angle)
        return tuple(p + self.normal(z, angle) * lift) if lift else tuple(p)

    def _angles(self, a0, a1, step):
        n = max(1, int(math.ceil(abs(a1 - a0) / step)))
        return [a0 + (a1 - a0) * i / n for i in range(n + 1)]

    def _zs(self, z0, z1, step):
        n = max(1, int(math.ceil(abs(z1 - z0) / step)))
        return [z0 + (z1 - z0) * i / n for i in range(n + 1)]

    def skin(self, name, mat, z0=None, z1=None, a0=0.0, a1=360.0, thickness=0.5, lift=0.0, dz=3.0, da=10.0, torn=0.0, rng=None, tile=None,
             edge=0.0, inside=None, rim=None):
        """The body's skin from z0 to z1 and from angle a0 to a1 as one plate (all round by default), thickness inward, lifted off the
        surface by lift. torn > 0 frays its free edges by up to that many units (irregular, as metal ripped off). inside and rim: other
        materials for its inner face and its cut edges (lined)."""
        z0, z1 = self.z0 if z0 is None else z0, self.z1 if z1 is None else z1
        whole = abs(a1 - a0) >= 359.9
        angles = self._angles(a0, a1, da)[:-1] if whole else self._angles(a0, a1, da)
        zs = self._zs(z0, z1, dz)
        rng = rng or random.Random(1)
        seed = rng.random() * 100
        # A torn edge never passes the next row or column (the plate would fold over itself).
        most_z, most_a = 0.8 * abs(z1 - z0) / max(1, len(zs) - 1), 0.8 * abs(a1 - a0) / max(1, len(angles) - 1)
        rows = []
        for j, z in enumerate(zs):
            row = []
            for i, a in enumerate(angles):
                zz, aa = z, a
                if torn:
                    k = noise.noise(Vector((i * 0.9, j * 0.9, seed))) + 0.6 * rng.uniform(-1, 1)
                    if j in (0, len(zs) - 1):
                        zz += min(torn * abs(k), most_z) * (1 if j == 0 else -1)
                    if not whole and i in (0, len(angles) - 1):
                        w = max(1.0, self.station(z)[0])
                        aa += min(math.degrees(torn * abs(k) / w), most_a) * (1 if i == 0 else -1) * math.copysign(1, a1 - a0)
                row.append(self.at(zz, aa, lift))
            rows.append(row)
        w, y0, y1, _, dx = self.station((z0 + z1) / 2)
        ob = grid(name, rows, mat, thickness, closed=whole, tile=tile, outward=(dx, (y0 + y1) / 2, (z0 + z1) / 2), edge=edge, even=not torn)
        return lined(ob, inside, rim) if inside is not None or rim is not None else ob

    def torn_course(self, name, mat, za, zb, bite, rng, thickness=0.5, da=9.0, lift=0.0, inside=None, rim=None):
        """A whole ring of the skin from za on whose edge at zb is ripped into tongues: each strip ends up to bite short of zb. Better than
        skin(torn=) for a body broken off: long uneven tongues instead of a saw."""
        n, way = round(360 / da), math.copysign(1, zb - za)
        ends, k = [], 0
        while k < n:        # tongues of a few strips, each with its own reach, their edges jagged
            reach = rng.random() ** 0.8
            for _ in range(rng.choice((2, 3, 3, 4))):
                ends.append(zb - way * bite * min(1.0, max(0.0, reach + rng.uniform(-0.22, 0.22))))
                k += 1
        rows = [[self.at(za + (ends[i] - za) * j / 5, -90 + da * i, lift) for i in range(n)] for j in range(6)]
        w, y0, y1, _, dx = self.station(za)
        ob = grid(name, rows, mat, thickness, closed=True, outward=(dx, (y0 + y1) / 2, (za + zb) / 2), even=False)
        return lined(ob, inside, rim) if inside is not None or rim is not None else ob

    def solid(self, name, mat, z0=None, z1=None, dz=3.0, da=12.0, grow=0.0, tile=None):
        """The body filled, its ends closed: a core to stand behind the plates, or a cutter."""
        z0, z1 = self.z0 if z0 is None else z0, self.z1 if z1 is None else z1
        angles = self._angles(0, 360, da)[:-1]
        return capped(name, [[self.at(z, a, grow) for a in angles] for z in self._zs(z0, z1, dz)], mat, tile)

    def plates(self, name, mats, zs, arcs, thickness=0.5, gap=0.3, lift=0.0, loose=0.0, torn=0.0, rng=None, skip=(), dz=3.0, da=10.0, edge=0.0,
               inside=None, rim=None):
        """The skin as separate plates between the frames zs and over the arcs [(a0, a1)], gap units apart; mats a material or a list one is
        picked from; loose lifts and drops each plate by up to that much, skip leaves out plates by (column, arc) index."""
        rng = rng or random.Random(3)
        mats = mats if isinstance(mats, (list, tuple)) else [mats]
        out = []
        for i in range(len(zs) - 1):
            for k, (a0, a1) in enumerate(arcs):
                if (i, k) in skip:
                    continue
                r = max(1.0, self.station((zs[i] + zs[i + 1]) / 2)[0])
                da_gap = math.degrees(gap / 2 / r)
                out.append(self.skin(f"{name}{i}_{k}", rng.choice(mats), zs[i] + gap / 2, zs[i + 1] - gap / 2, a0 + da_gap, a1 - da_gap,
                                     thickness, lift + rng.uniform(-loose, loose), dz, da, torn, rng, edge=edge, inside=inside, rim=rim))
        return out

    def rib(self, name, mat, z, width=0.8, depth=0.8, a0=0.0, a1=360.0, lift=0.0, da=9.0, edge=0.1):
        """A hoop round the body at z: width along z, depth outward from lift."""
        whole = abs(a1 - a0) >= 359.9
        angles = self._angles(a0, a1, da)[:-1] if whole else self._angles(a0, a1, da)
        path = [(self.at(z, a, lift), self.normal(z, a)) for a in angles]
        rows = []
        for u, v in ((-0.5, 0), (-0.5, 1), (0.5, 1), (0.5, 0)):
            rows.append([tuple(Vector(p) + n * (v * depth) + Vector((0, 0, u * width))) for p, n in path])
        rows.append(rows[0])
        return _ring_solid(name, rows, mat, whole, edge)

    def stringer(self, name, mat, angle, z0, z1, width=0.6, depth=0.6, lift=0.0, dz=2.5, edge=0.08):
        """A bar along the body at angle from z0 to z1."""
        zs = self._zs(z0, z1, dz)
        rows = [[] for _ in range(4)]
        for z in zs:
            p, n = Vector(self.at(z, angle, lift)), self.normal(z, angle)
            side = n.cross(Vector((0, 0, 1)))
            side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
            for r, (u, v) in zip(rows, ((-0.5, 0), (-0.5, 1), (0.5, 1), (0.5, 0))):
                r.append(tuple(p + side * (u * width) + n * (v * depth)))
        rows.append(rows[0])
        return _ring_solid(name, rows, mat, False, edge)

    def bolts(self, name, mat, spots, radius=0.16, height=0.12):
        """Bolt heads at [(z, angle)]."""
        return bolts(name, [(self.at(z, a), self.normal(z, a)) for z, a in spots], mat, radius, height)


def _ring_solid(name, rows, mat, closed, edge):
    """Rows (a closed profile, its first row again at the end) swept along points: a hoop or a bar with its ends filled."""
    tile = mat["tile"]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    n, m = len(rows[0]), len(rows) - 1
    verts = [[bm.verts.new(B(p)) for p in row] for row in rows[:m]]
    along = [0.0]
    for i in range(1, n):
        along.append(along[-1] + (V(rows[0][i]) - V(rows[0][i - 1])).length)
    across = [0.0]
    for j in range(1, m + 1):
        across.append(across[-1] + (V(rows[j % m][0]) - V(rows[j - 1][0])).length)
    for j in range(m):
        for i in range(n if closed else n - 1):
            k, q = (i + 1) % n, (j + 1) % m
            f = bm.faces.new((verts[j][i], verts[j][k], verts[q][k], verts[q][i]))
            end = along[-1] + (V(rows[0][0]) - V(rows[0][-1])).length if k == 0 else along[k]
            for loop, (u, v) in zip(f.loops, ((along[i], across[j]), (end, across[j]), (end, across[j + 1]), (along[i], across[j + 1]))):
                loop[layer] = Vector((u / tile, v / tile, 1.0))
    if not closed:
        bm.faces.new([verts[j][0] for j in range(m)])
        bm.faces.new([verts[j][-1] for j in reversed(range(m))])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    if edge:
        bevel(ob, edge, 1, 40)
    return ob


# --- turned, swept and straight parts -------------------------------------------------------------------------------------------------------

def _frame(axis):
    w = V(axis).normalized()
    u = w.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 1e-4 else Vector((1, 0, 0))
    return u, u.cross(w).normalized(), w


def revolve(name, centre, axis, profile, mat, segments=28, thickness=0.0, a0=0.0, a1=360.0, tile=None, caps=True):
    """A turned part: profile [(distance along axis, radius)] turned round the axis (a game direction) through centre: a drum, a dome, a
    bell nozzle, a funnel. thickness makes it a wall (open ends), 0 a solid with its ends closed. a0..a1 turns only a part."""
    u, v, w = _frame(axis)
    whole = abs(a1 - a0) >= 359.9
    n = segments if whole else max(3, int(segments * abs(a1 - a0) / 360))
    angles = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n if whole else n + 1)]
    rows = [[tuple(V(centre) + w * t + (u * math.cos(a) + v * math.sin(a)) * max(r, 1e-3)) for a in angles] for t, r in profile]
    if thickness:
        mid = sum(t for t, _ in profile) / len(profile)
        return grid(name, rows, mat, thickness, closed=whole, tile=tile, outward=tuple(V(centre) + w * mid))
    ob = capped(name, rows, mat, tile) if whole and caps else grid(name, rows, mat, 0, closed=whole, tile=tile)
    axis_, own = B(tuple(w)), ob.data.attributes["uv_own"]
    for f in ob.data.polygons:      # its flat ends are projected: polar UVs pinch towards the axis
        if abs(f.normal.dot(axis_)) > 0.8:
            for loop in f.loop_indices:
                own.data[loop].vector = (0, 0, 0)
    return ob


def bell(name, centre, axis, r0, r1, length, mat, thickness=0.4, flare=0.55, segments=28):
    """A rocket's bell nozzle from its throat (radius r0 at centre) to its mouth (r1) length along axis."""
    profile = [(length * i / 9, r0 + (r1 - r0) * (i / 9) ** flare) for i in range(10)]
    return revolve(name, centre, axis, profile, mat, segments, thickness)


def sweep(name, path, profile, mat, closed=False, up=(0, 1, 0), edge=0.0, tile=None):
    """A profile [(across, up)] swept along game points: a thick rim, a gunwale, a bumper, a rail. Across is to the right of the way along
    the path seen from up; the profile is closed round. Corners are mitred."""
    pts = [V(p) for p in path]
    n = len(pts)
    upv = V(up).normalized()
    rows = [[] for _ in profile]
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if closed or i > 0 else None
        b = pts[(i + 1) % n] if closed or i < n - 1 else None
        d0 = (p - a).normalized() if a is not None else (b - p).normalized()
        d1 = (b - p).normalized() if b is not None else d0
        d = (d0 + d1)
        d = d.normalized() if d.length > 1e-6 else d0
        side = d.cross(upv)
        side = side.normalized() if side.length > 1e-6 else Vector((1, 0, 0))
        top = side.cross(d).normalized()
        stretch = 1 / max(0.35, math.cos(0.5 * d0.angle(d1, 0.0)))
        for r, (x, y) in zip(rows, profile):
            r.append(tuple(p + side * (x * stretch) + top * y))
    rows.append(rows[0])
    return _ring_solid(name, rows, mat, closed, edge)


def bar(name, a, b, width, height, mat, up=(0, 1, 0), edge=0.08):
    """A square beam between two game points, width across and height along up."""
    w, h = width / 2, height / 2
    return sweep(name, [a, b], [(-w, -h), (w, -h), (w, h), (-w, h)], mat, up=up, edge=edge)


def pipe(name, points, radius, mat, bend=None, sides=8, steps=4):
    """A round pipe through game points with its corners bent (radius bend, default three times the pipe's)."""
    bend = radius * 3 if bend is None else bend
    pts = [V(p) for p in points]
    path = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        r = min(bend, (a - p).length * 0.45, (b - p).length * 0.45)
        s, e = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        path += [s.lerp(p, t).lerp(p.lerp(e, t), t) for t in (k / steps for k in range(steps + 1))]
    path.append(pts[-1])
    # A frame carried along the way (no twist).
    d = (path[1] - path[0]).normalized()
    u = d.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
    rows = [[] for _ in range(sides)]
    for i, p in enumerate(path):
        t = ((path[min(i + 1, len(path) - 1)] - p).normalized() + (p - path[max(i - 1, 0)]).normalized())
        t = t.normalized() if t.length > 1e-6 else d
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        for k in range(sides):
            a = math.tau * k / sides
            rows[k].append(tuple(p + (u * math.cos(a) + v * math.sin(a)) * radius))
    rows.append(rows[0])
    return _ring_solid(name, rows, mat, False, 0)


def truss(name, a, b, width, height, bays, chord, brace, mat, up=(0, 1, 0), brace_mat=None, kind="warren", sides=6, taper=1.0):
    """A lattice girder of four chords from a to b (width across, height along up; taper: the far end's share of them) with diagonal braces
    ("warren" zigzag, "x" crossed) and a frame at each bay. Returns its parts."""
    a, b, up = V(a), V(b), V(up).normalized()
    d = (b - a).normalized()
    side = d.cross(up).normalized()
    top = side.cross(d).normalized()
    brace_mat = brace_mat or mat

    def corner(k, t):
        s = 1 + (taper - 1) * t
        x, y = ((-1, -1), (1, -1), (1, 1), (-1, 1))[k % 4]
        return a + (b - a) * t + side * (x * width / 2 * s) + top * (y * height / 2 * s)

    parts = [pipe(f"{name}c{k}", [corner(k, 0), corner(k, 1)], chord, mat, sides=sides) for k in range(4)]
    for i in range(bays + 1):
        t = i / bays
        for k in range(4):
            parts.append(pipe(f"{name}f{i}{k}", [corner(k, t), corner(k + 1, t)], brace, brace_mat, sides=5))
        if i < bays:
            for k in range(4):
                flip = (i + k) % 2
                parts.append(pipe(f"{name}d{i}{k}", [corner(k + flip, t), corner(k + 1 - flip, (i + 1) / bays)], brace, brace_mat, sides=5))
                if kind == "x":
                    parts.append(pipe(f"{name}e{i}{k}", [corner(k + 1 - flip, t), corner(k + flip, (i + 1) / bays)], brace, brace_mat, sides=5))
    return parts


def bolts(name, spots, mat, radius=0.16, height=0.12, sides=6):
    """Bolt heads at [(game point, game normal)] as one part."""
    bm = bmesh.new()
    for p, n in spots:
        u, v, w = _frame(n)
        low = [bm.verts.new(B(V(p) - w * 0.05 + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * radius)) for k in range(sides)]
        high = [bm.verts.new(B(V(p) + w * height + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * radius * 0.8))
                for k in range(sides)]
        for k in range(sides):
            bm.faces.new((low[k], low[(k + 1) % sides], high[(k + 1) % sides], high[k]))
        bm.faces.new(high)
        bm.faces.new(low[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def spikes(name, spots, length, radius, mat, sides=5, rng=None, bent=0.12):
    """Forged spikes at [(game point, game direction)] as one part, each a little uneven."""
    rng = rng or random.Random(5)
    bm = bmesh.new()
    for p, d in spots:
        u, v, w = _frame(d)
        k_len = length * rng.uniform(0.8, 1.15)
        tip = V(p) + w * k_len + (u * rng.uniform(-1, 1) + v * rng.uniform(-1, 1)) * bent * length
        ring = [bm.verts.new(B(V(p) - w * radius * 0.4 + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * radius)) for k in range(sides)]
        top = bm.verts.new(B(tip))
        for k in range(sides):
            bm.faces.new((ring[k], ring[(k + 1) % sides], top))
        bm.faces.new(ring[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


# --- cutting, tearing, denting --------------------------------------------------------------------------------------------------------------

def cut(ob, *cutters, keep=False, inside=None, solver="EXACT"):
    """Cuts the cutters' volumes out of ob (its modifiers applied first); the cutters are removed unless keep. The cutters must be closed
    solids; ob should have thickness (a plate, a wall, a solid). The cut's own faces get the material inside (default: ob's). solver
    "MANIFOLD" is the one for a closed organic skin, which EXACT may lose after a few cuts."""
    apply(ob)
    for c in cutters:
        apply(c)
        c.data.materials.clear()
        c.data.materials.append(inside or ob.data.materials[0])
        mod = ob.modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", solver, c
        mod.material_mode = "TRANSFER"      # the cut faces keep the cutter's material, not its slot's number
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)
        if not keep:
            bpy.data.objects.remove(c)
    return ob


def prism(name, centre, normal, outline, depth, mat=None, turn=0.0):
    """A closed prism with its outline [(across, up)] square to normal, depth to both sides of centre: a cutter for windows and slits, or a
    part."""
    u, v, w = _frame(normal)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    bm = bmesh.new()
    rings = []
    for e in (-depth, depth):
        rings.append([bm.verts.new(B(V(centre) + w * e + u * (-(x * c - y * s)) + v * (x * s + y * c))) for x, y in outline])
    n = len(outline)
    for k in range(n):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if mat is None:
        mat = bpy.data.materials.get("cutter") or bpy.data.materials.new("cutter")
        mat["tile"] = 10
    return mesh_object(name, bm, mat)


def slit(width, height, round_=0.45, steps=4):
    """The outline of a slit or a window with rounded corners, for prism (round_ the corners' share of the smaller half)."""
    r = min(width, height) / 2 * round_ * 2 * 0.5
    w, h = width / 2, height / 2
    out = []
    for cx, cy, a0 in ((w - r, h - r, 0), (-w + r, h - r, 90), (-w + r, -h + r, 180), (w - r, -h + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def torn_hole(name, centre, normal, radius, rng, depth=2.0, points=13, jag=0.45, squash=0.7):
    """A cutter for a ragged hole (metal shot or rusted through): an irregular star square to normal."""
    out = []
    for k in range(points):
        a = math.tau * (k + rng.uniform(-0.3, 0.3)) / points
        r = radius * (1 - jag * rng.random())
        out.append((r * math.cos(a), r * math.sin(a) * squash))
    return prism(name, centre, normal, out, depth, turn=rng.uniform(0, 180))


def dent(ob, at, radius, depth, direction):
    """Presses ob in round a game point: its vertices within radius moved depth along the game direction, falling off to the rim. Only as
    fine as the mesh: a skin with small dz and da takes a dent best."""
    apply(ob)
    c, d = B(at), B(direction).normalized() * depth
    for v in ob.data.vertices:
        t = (v.co - c).length / radius
        if t < 1:
            v.co += d * (1 - t * t) ** 2
    return ob


def crumple(ob, amount, size, seed=0.0):
    """Uneven, hammered metal: every vertex moved by a noise of that size and amount (units). Give plates enough vertices first."""
    apply(ob)
    for v in ob.data.vertices:
        p = v.co / size + Vector((seed, seed * 1.7, seed * 0.3))
        v.co += Vector((noise.noise(p), noise.noise(p + Vector((31, 7, 3))), noise.noise(p + Vector((5, 17, 41))))) * amount
    return ob


# --- cloth and hide -------------------------------------------------------------------------------------------------------------------------

def canvas(name, corners, mat, sag=1.0, thickness=0.12, n=10, flutter=0.15, ragged=0.0, seed=1):
    """A sheet of cloth or hide between four game corners (in order round), hanging down by sag in its middle, a little uneven, its edges
    ragged by up to that many units."""
    a, b, c, d = (V(p) for p in corners)
    rng = random.Random(seed)
    rows = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            s, t = i / n, j / n
            p = a.lerp(b, s).lerp(d.lerp(c, s), t)
            hang = sag * 16 * s * (1 - s) * t * (1 - t)
            p = p + Vector((0, -hang + flutter * noise.noise(Vector((s * 5 + seed, t * 5, seed * 3.1))), 0))
            if ragged and (i in (0, n) or j in (0, n)):
                p = p.lerp((a + b + c + d) / 4, ragged * rng.random() / max(1.0, (p - (a + b + c + d) / 4).length))
            row.append(tuple(p))
        rows.append(row)
    mid = (a + b + c + d) / 4
    return grid(name, rows, mat, thickness, outward=(mid.x, mid.y - 50, mid.z), even=not ragged)


def grime(low, high, dark=0.62, patch=0.18, size=9.0, seed=0.0):
    """A dirt function for export_tiled: dark from the ground up (low: darkest, high: clean) and uneven patches all over."""
    def dirt(p):
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low)))
        k = noise.noise(Vector((p[0] / size + seed, p[1] / size, p[2] / size)))
        return max(0.3, (dark + (1 - dark) * t ** 0.7) * (1 - patch * (0.5 + 0.5 * k)))
    return dirt


def stain(dirt, spots=(), patches=0.3, size=14.0, colour=(0.80, 0.56, 0.42), only=None, seed=0.0):
    """A dirt function in colour for export_tiled: dirt (grime's) and rust coming through the paint, colour where it is strongest. It comes in
    uneven patches size units large over about that share of the surface, and at spots [(game point, radius, run)] with a streak run units
    down from each (under a hoop, a hinge, a hole). only: the names of the materials it may touch (the painted ones). It is as fine as the
    mesh: small dz and da on the plates that show it."""
    def fn(p, name):
        base = dirt(p)
        if only is not None and name not in only:
            return base, base, base
        n = 0.5 + 0.8 * noise.noise(Vector((p[0] / size + seed, p[1] / size + 7, p[2] / size)))
        k = min(1.0, max(0.0, (n - 1 + patches + 0.12) / 0.24)) * 0.75 if patches else 0.0
        for c, r, run in spots:
            across, down = math.hypot(p[0] - c[0], p[2] - c[2]) / r, c[1] - p[1]
            t = max(0.0, 1 - across) * (1 - down / run) if down > 0 else 1 - math.hypot(across, down / r)
            k = max(k, min(1.0, 1.6 * t)) if t > 0 else k
        return tuple(base * (1 + (c - 1) * k) for c in colour)
    return fn
