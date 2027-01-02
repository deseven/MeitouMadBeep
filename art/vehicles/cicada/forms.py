"""The shapes the Cicada's gondola is made of: lofts, lines, twisted ropes, boards, panels, sheets; Kit makes parts of them."""
import math
import random

import bmesh
from mathutils import Vector, noise

from common import formkit as fk
from common.blendkit import B, hull, mesh_object, vary


def V(p):
    return Vector(p)


def smooth(stations, per=4):
    """More stations through the given ones: the points on a curve through them, the sizes eased from one to the next."""
    st, out = [tuple(s) for s in stations], []
    p = [V(s[:3]) for s in st]
    t = [0.0]
    for a, b in zip(p, p[1:]):
        t.append(t[-1] + max(1e-6, (b - a).length))
    slope = [(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]) / (t[min(i + 1, len(p) - 1)] - t[max(i - 1, 0)]) for i in range(len(p))]
    for i in range(len(st) - 1):
        h = t[i + 1] - t[i]
        for j in range(per):
            k = j / per
            k2, k3 = k * k, k ** 3
            q = p[i] * (2 * k3 - 3 * k2 + 1) + slope[i] * h * (k3 - 2 * k2 + k) + p[i + 1] * (3 * k2 - 2 * k3) + slope[i + 1] * h * (k3 - k2)
            e = k * k * (3 - 2 * k)
            out.append((*q, *(a + (b - a) * e for a, b in zip(st[i][3:], st[i + 1][3:]))))
    out.append(st[-1])
    return out


def loft(name, stations, mat, ref=(0, 1, 0), count=8, chamfer=0.2, flat=False, tile=None):
    """A forged bar of rounded square section: stations (x, y, z, a, b, n), a its half size across ref, b its half size along ref, n its squareness
    (2 round, 4 and more a box with round corners); its ends chamfered. flat keeps the sections upright along a path that climbs."""
    pts = [V(s[:3]) for s in stations]
    rows = []
    for i, s in enumerate(stations):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        if flat:
            d.y = 0
        d.normalize()
        v = V(ref) - d * V(ref).dot(d)
        v.normalize()
        u = d.cross(v)
        a, b, n = s[3], s[4], s[5]
        e = 2.0 / n

        def ring(c, a, b):
            out = []
            for k in range(count):
                w = math.tau * (k + 0.5) / count
                co, si = math.cos(w), math.sin(w)
                out.append(tuple(c + u * (a * math.copysign(abs(co) ** e, co)) + v * (b * math.copysign(abs(si) ** e, si))))
            return out

        cut = min(chamfer, a * 0.5, b * 0.5)
        if i == 0 and chamfer:
            rows += [ring(pts[i], a - cut, b - cut), ring(pts[i] + d * cut, a, b)]
        elif i == len(pts) - 1 and chamfer:
            rows += [ring(pts[i] - d * cut, a, b), ring(pts[i], a - cut, b - cut)]
        else:
            rows.append(ring(pts[i], a, b))
    return fk.capped(name, rows, mat, tile)


def collar(name, at, along, a, b, n, length, mat, ref=(0, 1, 0), chamfer=0.12, count=10):
    """A short band round a bar of that section at the game point at."""
    p, d = V(at), V(along).normalized()
    return loft(name, [(*(p - d * length / 2), a, b, n), (*(p + d * length / 2), a, b, n)], mat, ref, count, chamfer)


def turned(name, centre, axis, profile, mat, segments=22, a0=0.0, a1=360.0, edge=0.0):
    """A thick ring: a closed profile [(distance along axis, radius)] turned round the axis through centre."""
    u, v, w = fk._frame(axis)
    whole = abs(a1 - a0) >= 359.9
    n = segments if whole else max(3, int(segments * abs(a1 - a0) / 360))
    angles = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n if whole else n + 1)]
    rows = [[tuple(V(centre) + w * t + (u * math.cos(a) + v * math.sin(a)) * r) for a in angles] for t, r in profile]
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, whole, edge)


def line(name, points, radius, mat, sides=5, closed=False):
    """A thin round bar or a rope through game points, as many of them as its curve needs; radius a number or one for each point."""
    pts = [V(p) for p in points]
    n = len(pts)
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * n
    u, rows = None, [[] for _ in range(sides)]
    for i, p in enumerate(pts):
        a, b = (pts[i - 1], pts[(i + 1) % n]) if closed else (pts[max(i - 1, 0)], pts[min(i + 1, n - 1)])
        t = (b - a).normalized()
        if u is None:
            u = t.cross(Vector((0, 1, 0)))
            u = u if u.length > 1e-3 else Vector((1, 0, 0))
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        for k in range(sides):
            w = math.tau * k / sides
            rows[k].append(tuple(p + (u * math.cos(w) + v * math.sin(w)) * radii[i]))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, closed, 0)


# The upright rope in rope.png: the part of the texture's width it takes.
STRAND = (0.084, 0.162)


def twist(name, points, radius, mat, sides=5, closed=False, shade=1.0):
    """A rope through game points: line's shape, one laid rope of the texture wrapped once round it, its strands running on along it."""
    ob = line(name, points, radius, mat, sides, closed)
    me, own = ob.data, ob.data.attributes["uv_own"]
    tile, r = mat["tile"], radius if not isinstance(radius, (list, tuple)) else max(radius)
    wide = STRAND[1] - STRAND[0]
    round_ = 2 * sides * r * math.sin(math.pi / sides)
    for f in me.polygons:
        if len(f.loop_indices) != 4:
            continue
        uv = [own.data[i].vector.copy() for i in f.loop_indices]
        k = round(min(v[1] for v in uv) * tile / (round_ / sides))
        low = min(v[1] for v in uv)
        for i, v in zip(f.loop_indices, uv):
            side = k + (1 if v[1] > low + 1e-6 else 0)
            own.data[i].vector = (STRAND[0] + wide * side / sides, v[0] * tile * wide / round_, 1.0)
    delta = me.attributes.new("shade_delta", "FLOAT", "FACE")
    for i in range(len(me.polygons)):
        delta.data[i].value = shade - 1
    return ob


def hang(a, b, sag, n=6):
    """The points of a rope from a to b that hangs through by sag."""
    a, b = V(a), V(b)
    return [tuple(a.lerp(b, i / n) - Vector((0, 4 * sag * (i / n) * (1 - i / n), 0))) for i in range(n + 1)]


def panel(name, corners, thick, mat, bevel=0.1):
    """A plate over four (or more) game corners in order round, thick to both sides of them by half."""
    p = [V(c) for c in corners]
    n = (p[1] - p[0]).cross(p[2] - p[0]).normalized() * (thick / 2)
    return hull(name, [tuple(q + n * k) for q in p for k in (-1, 1)], mat, bevel)


def board(name, a, b, width, thick, mat, up=(0, 1, 0), edge=0.1):
    """A plank from a to b, its top along up, the timber's grain running along it."""
    ob = fk.bar(name, a, b, width, thick, mat, up=up, edge=edge)
    fk.apply(ob)
    me, tile = ob.data, mat["tile"]
    own = me.attributes["uv_own"]
    along = (B(b) - B(a)).normalized()
    top = B(up).normalized()
    side = along.cross(top).normalized()
    for f in me.polygons:
        across = side if abs(f.normal.dot(side)) < 0.7 else top
        end = abs(f.normal.dot(along)) > 0.7
        for loop in f.loop_indices:
            co = me.vertices[me.loops[loop].vertex_index].co
            own.data[loop].vector = (co.dot(side) / tile, co.dot(top) / tile, 1.0) if end else (co.dot(across) / tile, co.dot(along) / tile, 1.0)
    return ob


def pierced(name, origin, s, t, bays, thick, mat, n=8):
    """A plate with a hole through each bay, as the ancients lightened their ribs: from origin along s and up t, bays [(s from, s to, (bottom, top)
    at the first, (bottom, top) at the other, the hole's half length and half height, or None)]."""
    o, s, t = V(origin), V(s).normalized(), V(t).normalized()
    out_of, k = s.cross(t) * (thick / 2), n // 4
    bm = bmesh.new()

    def point(a, b, side):
        return bm.verts.new(B(o + s * a + t * b + out_of * side))

    for i, (s0, s1, (lo0, hi0), (lo1, hi1), hole) in enumerate(bays):
        c = [(s0, lo0), (s1, lo1), (s1, hi1), (s0, hi0)]
        edge = [(c[e][0] + (c[(e + 1) % 4][0] - c[e][0]) * j / k, c[e][1] + (c[(e + 1) % 4][1] - c[e][1]) * j / k) for e in range(4) for j in range(k)]
        outer, inner = {}, {}
        for side in (-1, 1):
            outer[side] = [point(a, b, side) for a, b in edge]
            if hole:
                cs, ct = (s0 + s1) / 2, (lo0 + hi0 + lo1 + hi1) / 4
                inner[side] = [point(cs + hole[0] * math.cos(math.radians(225) + math.tau * j / n),
                        ct + hole[1] * math.sin(math.radians(225) + math.tau * j / n), side)
                               for j in range(n)]
                for j in range(n):
                    bm.faces.new((outer[side][j], outer[side][(j + 1) % n], inner[side][(j + 1) % n], inner[side][j]))
            else:
                bm.faces.new(outer[side])
        for j in range(n):
            q = (j + 1) % n
            wall = j // k
            if wall in (0, 2) or wall == 1 and i == len(bays) - 1 or wall == 3 and i == 0:
                bm.faces.new((outer[-1][j], outer[-1][q], outer[1][q], outer[1][j]))
            if hole:
                bm.faces.new((inner[-1][j], inner[-1][q], inner[1][q], inner[1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def sheet(name, first, last, mat, sag=0.0, down=(0, -1, 0), rows=6, ripple=0.3, thick=0.16, seed=1, laces=0, scallop=0.0, ragged=0.0, outward=None):
    """A cloth between two lines of as many game points: it bellies by sag along down, a little uneven; between laces (that many along each line)
    its hem draws back by scallop; ragged frays the last line."""
    a, b = [V(p) for p in first], [V(p) for p in last]
    n, d = len(a) - 1, V(down)
    rng, out = random.Random(seed), []
    for j in range(rows + 1):
        v, row = j / rows, []
        for i, (p, q) in enumerate(zip(a, b)):
            u, x = i / n, p.lerp(q, v)
            if laces and j in (0, rows):
                f = (u * laces) % 1.0
                x += (q - p).normalized() * ((1 if j == 0 else -1) * scallop * (4 * f * (1 - f)) ** 0.7)
            if ragged and j == rows:
                x += (p - q).normalized() * ragged * rng.random()
            swing = noise.noise(Vector((u * 7 + seed, v * 1.6, seed * 3.1))) * min(1.0, 4 * v if laces else 0.4 + 2 * v)
            row.append(tuple(x + d * (sag * 16 * u * (1 - u) * v * (1 - v) + ripple * swing)))
        out.append(row)
    return fk.grid(name, out, mat, thick, outward=outward)


def wrapped(ob, z0=62.0, radius=19.0):
    """The plate with its texture wrapped round an upright axis at z0 (laid on from above where it faces up): along its own strips it would run
    together at a nose, and laid on from the front and the sides it would show an edge at the nose's shoulders."""
    me, tile = ob.data, ob.data.materials[0]["tile"]
    own = me.attributes["uv_own"]
    for f in me.polygons:
        for i in f.loop_indices:
            q = me.vertices[me.loops[i].vertex_index].co       # (-x, z, y)
            uv = (-q.x, q.y) if abs(f.normal.z) > 0.86 else (math.atan2(-q.x, q.y - z0) * radius, -q.z * 1.15)
            own.data[i].vector = (uv[0] / tile, uv[1] / tile, 1.0)
    return ob


def whole(ob, share=0.12):
    """The object without the crumbs a cut left loose: only what is joined and at least that share of its biggest piece."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    left, pieces = set(bm.faces), []
    while left:
        stack, piece = [left.pop()], []
        while stack:
            f = stack.pop()
            piece.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.discard(g)
                        stack.append(g)
        pieces.append((sum(f.calc_area() for f in piece), piece))
    top = max((a for a, _ in pieces), default=0)
    crumbs = [f for a, piece in pieces if a < top * share for f in piece]
    if crumbs:
        bmesh.ops.delete(bm, geom=crumbs, context="FACES")
        bm.to_mesh(ob.data)
    bm.free()
    return ob


class Kit:
    """The parts as they are made: add takes one, or a list; odd parts of one material get their own place in its texture and their own shade."""

    def __init__(self, m, seed):
        self.m, self.parts, self.rng = m, [], random.Random(seed)

    def add(self, part, shade=None):
        for p in part if isinstance(part, list) else [part]:
            for mod in p.modifiers:
                if mod.type == "BEVEL":
                    mod.segments = 1        # a chamfer is enough: the weighted normals round it
            if shade:
                vary(p, self.rng, shade)
            self.parts.append(p)
        return part

    def bolts(self, name, spots, mat="g_steel", radius=0.3, height=0.22):
        self.parts.append(fk.bolts(name, spots, self.m[mat], radius, height, 5))

    def rope(self, name, points, radius=0.2, sides=5):
        return self.add(twist(name, points, radius, self.m["g_rope"], sides, shade=self.rng.uniform(0.85, 1.0)))

    def lash(self, name, at, along, radius, length=1.0):
        """A few turns of rope round something."""
        p, d = V(at), V(along).normalized()
        st = [(*(p + d * length * k), radius, radius, 2) for k in (-0.5, 0.5)]
        small = radius < 0.9
        return self.add(loft(name, st, self.m["g_rope"], (0, 1, 0) if abs(d.y) < 0.8 else (1, 0, 0), 7 if small else 8, 0 if small else 0.15,
                tile=6), (0.82, 1.0))
