"""What the Rat is knocked together from (build_rat.py), over formkit: thick plates, angle and flat iron, planks, hewn baulks, hides and their
lacing. Every piece is bevelled with one flat facet that is rubbed brighter than its face, and gets its own place in its texture and its own shade.

    y = Yard(parts.append, seed=4)
    y.iron("rail", [(6.2, -2.4, 11.7), (6.2, -2.4, -22.9)], (1, 0, 0), (0, -1, 0), m["iron"])
    y.wall("side", "+x", 7.1, cham(-7.4, -2.8, 2.6, 2.6, 0.4), 0.3, m["worn"], dents=[(-3, 0, 2, 0.2)])
    y.plank("step", (8.2, -4, 1.5), (8.2, -4, 9), (1, 0, 0), 1.6, 0.35, m["timber"])
"""
import math
import random

import bmesh
from mathutils import Vector, noise

import formkit as fk
from blendkit import B, box, hull, mesh_object

V = Vector


def game(co):
    """Blender space to game space."""
    return V((-co.x, co.z, co.y))


def cham(a0, b0, a1, b1, c=0.0):
    """A rectangle's outline with cut corners: c for all, or (at a0 b0, at a1 b0, at a1 b1, at a0 b1)."""
    c = (c,) * 4 if isinstance(c, (int, float)) else c
    out = []
    for (a, b, da, db, k, first) in ((a0, b0, 1, 1, c[0], "b"), (a1, b0, -1, 1, c[1], "a"), (a1, b1, -1, -1, c[2], "b"), (a0, b1, 1, -1, c[3], "a")):
        if not k:
            out.append((a, b))
        elif first == "b":
            out += [(a, b + db * k), (a + da * k, b)]
        else:
            out += [(a + da * k, b), (a, b + db * k)]
    return out


# A plate's directions by what it faces: its back's normal, then u and v (u x v the way it faces) and how its natural pair ((z, y), (x, y) or
# (x, z)) goes to (u, v).
FACES = {
    "+x": ((1, 0, 0), (0, 0, -1), (0, 1, 0), lambda a, b: (-a, b)),
    "-x": ((-1, 0, 0), (0, 0, 1), (0, 1, 0), lambda a, b: (a, b)),
    "+z": ((0, 0, 1), (1, 0, 0), (0, 1, 0), lambda a, b: (a, b)),
    "-z": ((0, 0, -1), (-1, 0, 0), (0, 1, 0), lambda a, b: (-a, b)),
    "+y": ((0, 1, 0), (0, 0, 1), (1, 0, 0), lambda a, b: (b, a)),
}
# The whole boards in the timber texture (their share of its width): a plank shows one, from edge to edge.
BOARDS = ((0.533, 0.655), (0.667, 0.768), (0.780, 0.900), (0.012, 0.185))


def _area(o):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1]))


class Yard:
    """Makes parts and hands each to add, with one random stream for their shades."""

    def __init__(self, add, seed=1):
        self.add, self.rng = add, random.Random(seed)

    # --- finishing ---

    def tone(self, ob, facets=None, worn=0.0, shade=(0.84, 1.0), shift=True):
        """Gives ob its place in its texture (shift False: as its UVs have it; a number: that far along the texture's width, so that a big plate
        keeps to a part of it) and its shade (its facets brighter by worn), and hands it on."""
        me = ob.data
        s = me.attributes.new("uv_shift", "FLOAT2", "FACE")
        d = me.attributes.new("shade_delta", "FLOAT", "FACE")
        du, dv = (self.rng.random(), self.rng.random()) if shift else (0.0, 0.0)
        if shift is not True and shift:
            du = shift
        k = self.rng.uniform(*shade)
        for i in range(len(me.polygons)):
            s.data[i].vector = (du, dv)
            d.data[i].value = k * (1 + (worn if facets and facets[i] else 0.0)) - 1
        self.add(ob)
        return ob

    def rub(self, ob, bevel=0.08, worn=0.5, shade=(0.84, 1.0), shift=True, angle=30, lay=None):
        """Bevels ob's edges with one facet, applied, the facets brighter by worn; lay(ob) then sets its UVs."""
        fk.apply(ob)
        facets = None
        if bevel:
            ob.data.materials.append(ob.data.materials[0])
            mod = ob.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments, mod.limit_method, mod.angle_limit, mod.material = bevel, 1, "ANGLE", math.radians(angle), 1
            fk.apply(ob)
            me = ob.data
            facets = [p.material_index == 1 for p in me.polygons]
            for p in me.polygons:
                p.material_index = 0
            me.materials.pop(index=1)
        if lay:
            lay(ob)
        return self.tone(ob, facets, worn, shade, shift)

    # --- iron ---

    def block(self, name, lo, hi, mat, bevel=0.1, **k):
        return self.rub(box(name, lo, hi, mat, 0), bevel, **k)

    def wedge(self, name, points, mat, bevel=0.08, **k):
        """The hull of game points, its flat faces whole."""
        ob = hull(name, points, mat, 0)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges)
        bm.to_mesh(ob.data)
        bm.free()
        return self.rub(ob, bevel, **k)

    def iron(self, name, path, p, q, mat, w=0.95, t=0.2, bevel=0.05, worn=0.55, **k):
        """An angle iron: its outer corner runs along the path of game points, one flange lies along p and one along q from there (turned square
        to the way); mitred where the path bends."""
        pts = [V(c) for c in path]
        p, q = V(p), V(q)
        rows = [[] for _ in range(6)]
        for i, c in enumerate(pts):
            d0 = (c - pts[i - 1] if i else pts[1] - c).normalized()
            d1 = (pts[i + 1] - c).normalized() if i < len(pts) - 1 else d0
            mitre = (d0 + d1).normalized()
            a = (p - d0 * p.dot(d0)).normalized()
            b = q - d0 * q.dot(d0)
            b = (b - a * b.dot(a)).normalized()
            for row, (x, y) in zip(rows, ((0, 0), (w, 0), (w, t), (t, t), (t, w), (0, w))):
                o = a * x + b * y
                row.append(tuple(c + o - d0 * (o.dot(mitre) / d0.dot(mitre))))
        rows.append(rows[0])
        return self.rub(fk._ring_solid(name, rows, mat, False, 0), bevel, worn, **k)

    def flat(self, name, path, side, mat, w=0.8, t=0.18, bevel=0.04, worn=0.5, **k):
        """A flat iron bent along game points, w wide along side."""
        profile = [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)]
        return self.rub(fk.sweep(name, path, profile, mat, up=side), bevel, worn, angle=45, **k)

    def slab(self, name, at, u, v, outline, thick, mat, bevel=0.07, cuts=2.4, warp=0.0, dents=(), holes=(), **k):
        """A thick plate: its outline [(a, b)] along the game directions u and v from the game point at (on its back), thick along u x v. warp
        hammers it uneven by that much, dents [(a, b, radius, depth)] press it out (or in, below 0) round a point, holes are outlines cut
        through."""
        at, u, v = V(at), V(u).normalized(), V(v).normalized()
        n = u.cross(v)

        def solid(outline, h0, h1):
            outline = outline if _area(outline) > 0 else outline[::-1]
            bm = bmesh.new()
            low, high = ([bm.verts.new(B(at + u * a + v * b + n * h)) for a, b in outline] for h in (h0, h1))
            bm.faces.new(high)
            bm.faces.new(low[::-1])
            for i in range(len(outline)):
                j = (i + 1) % len(outline)
                bm.faces.new((low[i], low[j], high[j], high[i]))
            return bm

        bm = solid(outline, 0.0, thick)
        if warp or dents:
            for axis, along in ((u, [p[0] for p in outline]), (v, [p[1] for p in outline])):
                lo, hi = min(along), max(along)
                m = max(1, round((hi - lo) / cuts))
                for i in range(1, m):
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=B(at + axis * (lo + (hi - lo) * i / m)),
                                           plane_no=B(axis))
        ob = mesh_object(name, bm, mat)
        if holes:
            fk.cut(ob, *[mesh_object(f"{name}_cut{i}", solid(h, -1.0, thick + 1.0), mat) for i, h in enumerate(holes)])
        if warp or dents:
            seed = self.rng.random() * 50
            for vert in ob.data.vertices:
                p = game(vert.co) - at
                a, b = p.dot(u), p.dot(v)
                d = warp * 1.6 * noise.noise(V((a / 5 + seed, b / 5, seed)))
                for da, db, r, depth in dents:
                    t = math.hypot(a - da, b - db) / r
                    if t < 1:
                        d += depth * (1 - t * t) ** 2
                vert.co += B(n * d)
        return self.rub(ob, bevel, **k)

    def wall(self, name, faces, back, outline, thick, mat, bevel=0.07, dents=(), holes=(), **k):
        """An upright (or level) slab: faces "+x", "-x", "+z", "-z" or "+y", its back at that coordinate, its outline, dents and holes in the
        game's own (z, y), (x, y) or (x, z)."""
        out, u, v, to = FACES[faces]
        at = tuple(abs(c) * back for c in out)
        return self.slab(name, at, u, v, [to(*p) for p in outline], thick, mat, bevel, dents=[(*to(a, b), r, d) for a, b, r, d in dents],
                         holes=[[to(*p) for p in h] for h in holes], **k)

    def arch(self, name, x0, x1, cz, cy, r, a0, a1, thick, mat, steps=9, across=3, dents=(), ribs=(), **k):
        """A mudguard: a plate across x0..x1 bent round (cz, cy) at the inner radius r from a0 to a1 degrees (0 ahead, 90 up); dents [(degrees,
        x, reach in units, depth)] push it in toward the hub, ribs [x] are rolled into it as a drum has them."""
        xs = {x0 + (x1 - x0) * i / across for i in range(across + 1)}
        for x in ribs:
            xs |= {x - 0.3, x - 0.12, x + 0.12, x + 0.3}
        rows = []
        for j in range(steps + 1):
            row = []
            for x in sorted(xs):
                a = a0 + (a1 - a0) * j / steps
                rr = r + thick + (0.2 if any(abs(x - q) < 0.2 for q in ribs) else 0.0)
                for da, dx, reach, depth in dents:
                    t = math.hypot(math.radians(a - da) * r, x - dx) / reach
                    if t < 1:
                        rr -= depth * (1 - t * t) ** 2
                row.append((x, cy + rr * math.sin(math.radians(a)), cz + rr * math.cos(math.radians(a))))
            rows.append(row)
        return self.rub(fk.grid(name, rows, mat, thick, outward=((x0 + x1) / 2, cy, cz)), 0.06, **k)

    # --- timber ---

    def plank(self, name, a, b, across, wide, thick, mat, bevel=0.07, skew=(0.0, 0.0), worn=0.35, **k):
        """A board from a to b (its middle line), wide along across: one whole board of the timber texture, its grain along it. skew cuts its
        two ends oblique by that much."""
        a, b = V(a), V(b)
        d = (b - a).normalized()
        w = (V(across) - d * V(across).dot(d)).normalized()
        n = d.cross(w)
        corners = [end + w * (s * wide / 2) + n * (t * thick / 2) + d * (cut * s * way) for end, cut, way in ((a, skew[0], 1), (b, skew[1], 1)) for s in (-1, 1)
                   for t in (-1, 1)]
        ob = hull(name, corners, mat, 0)
        u0, u1 = BOARDS[self.rng.randrange(4)]
        run, start, side = wide / (u1 - u0), self.rng.random(), self.rng.random() * 0.4

        def lay(ob):
            me = ob.data
            attr = me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
            for f in me.polygons:
                fn = V((-f.normal.x, f.normal.z, f.normal.y))
                if abs(fn.dot(d)) > 0.8:
                    continue
                flat = abs(fn.dot(n)) >= abs(fn.dot(w))
                for i in f.loop_indices:
                    p = game(me.vertices[me.loops[i].vertex_index].co) - a
                    c = (p.dot(w) / wide + 0.5) if flat else side + (p.dot(n) / wide)
                    attr.data[i].vector = (u0 + (u1 - u0) * c, start + p.dot(d) / run, 1.0)
        return self.rub(ob, bevel, worn, shift=False, lay=lay, **k)

    def baulk(self, name, path, wide, high, mat, cut=0.22, rough=0.05, steps=7, up=(0, 1, 0), **k):
        """A hewn baulk along game points, its corners taken off by cut (a share of its size) and its faces uneven by rough."""
        pts = [V(p) for p in path]
        lengths = [0.0]
        for p, q in zip(pts, pts[1:]):
            lengths.append(lengths[-1] + (q - p).length)
        seed = self.rng.random() * 40
        rows = []
        for j in range(steps + 1):
            s = lengths[-1] * j / steps
            i = next(i for i in range(len(pts) - 1) if s <= lengths[i + 1] + 1e-6)
            d = (pts[i + 1] - pts[i]).normalized()
            c = pts[i] + d * (s - lengths[i])
            side = d.cross(V(up)).normalized()
            top = side.cross(d)
            row = []
            for q, (x, y) in enumerate(cham(-wide / 2, -high / 2, wide / 2, high / 2, cut * min(wide, high))):
                push = 1 + (rough * 2 / min(wide, high)) * noise.noise(V((seed + q * 3.7, s * 0.45, seed))) * 1.8
                row.append(tuple(c + side * (x * push) + top * (y * push)))
            rows.append(row)
        return self.tone(fk.capped(name, rows, mat), **k)

    # --- hides and cord ---

    def skin(self, name, rows, mat, thick=0.15, up=(0, 1, 0), **k):
        """A hide or a cloth through rows of game points, its upper side toward up."""
        mid = sum((V(p) for row in rows for p in row), V()) / sum(len(row) for row in rows)
        return self.tone(fk.grid(name, rows, mat, thick, outward=tuple(mid - V(up) * 60), even=False), shade=(0.94, 1.0), **k)

    def cord(self, name, points, mat, radius=0.075, sides=4):
        """A cord drawn tight from point to point: one ring at each, so it is cheap enough to lace with."""
        pts = [V(p) for p in points]
        n = len(pts)
        rows = [[] for _ in range(sides)]
        d = (pts[1] - pts[0]).normalized()
        u = d.cross(V((0.31, 0.9, 0.17))).normalized()
        for i, p in enumerate(pts):
            t = ((pts[i + 1] - p).normalized() if i < n - 1 else V()) + ((p - pts[i - 1]).normalized() if i else V())
            t = t.normalized() if t.length > 1e-6 else d
            u = (u - t * u.dot(t)).normalized()
            v = t.cross(u)
            for k in range(sides):
                a = math.tau * k / sides
                rows[k].append(tuple(p + (u * math.cos(a) + v * math.sin(a)) * radius))
        rows.append(rows[0])
        return self.tone(fk._ring_solid(name, rows, mat, False, 0), shade=(0.8, 1.0))

    def lashing(self, name, centre, axis, half, turns, mat, radius=0.1, pitch=0.2):
        """Turns of cord round a square bar along the game axis, half its size each way (in the axes' order)."""
        k = "xyz".index(axis)
        a, b = [i for i in range(3) if i != k]
        points = []
        for i in range(turns * 4 + 1):
            c = list(centre)
            sa, sb = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i % 4]
            c[a] += sa * (half[0] + radius * 0.6)
            c[b] += sb * (half[1] + radius * 0.6)
            c[k] += (i / 4 - turns / 2) * pitch + self.rng.uniform(-0.03, 0.03)
            points.append(tuple(c))
        return self.cord(name, points, mat, radius)

    # --- fittings ---

    def bolts(self, name, spots, normal, mat, radius=0.2, height=0.15):
        """Hexagonal bolt heads at game points, all facing one way."""
        return self.tone(fk.bolts(name, [(p, normal) for p in spots], mat, radius, height), shade=(0.9, 1.0))

    def pipe(self, name, points, radius, mat, bend=None, sides=8, steps=3, **k):
        return self.tone(fk.pipe(name, points, radius, mat, bend, sides, steps), **k)

    def turned(self, name, centre, axis, profile, mat, segments=16, caps=True, **k):
        return self.tone(fk.revolve(name, centre, axis, profile, mat, segments, caps=caps), **k)
