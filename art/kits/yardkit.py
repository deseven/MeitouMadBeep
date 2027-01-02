"""What the yards that knock vehicles together from plate and bar are made with (the Hog, the Puma, the Geep, the Rat, the Loris, the Pangolin, the MWP1), over
formkit: thick plates with cut corners, holes and dents, angle and flat iron, beams, planks, bent mudguards, horns, cords and rings. Every piece is bevelled with
one flat facet that is rubbed brighter than its face, as the game's own panels are, and gets its own place in its texture and its own shade.

    parts = []
    y = Yard(parts.append, seed=4)
    y.wall("door", "+x", 8.8, cham(-4, -3, 6.3, 3.5, 0.3), 0.5, m["ochre"], dents=[(1, 0, 3, -0.3)])
    y.iron("sill", [(9.2, -3.2, 6), (9.2, -3.2, -4)], (-1, 0, 0), (0, 1, 0), m["dark"])
    body = join("body", parts, 30)

Plates are given in game axes; a part's own UVs (uv_own) are kept, the rest is projected by blendkit.export_tiled.
"""
import math
import random

import bmesh
from mathutils import Vector, noise

from common import formkit as fk
from common.blendkit import B, box, hull, mesh_object, project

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


# A plate's directions by what it faces: its two natural axes (as its outline is given), then u and v (u x v the way it faces) and how the
# natural pair goes to (u, v).
FACES = {
    "+x": ("zy", (0, 0, -1), (0, 1, 0), lambda a, b: (-a, b)),
    "-x": ("zy", (0, 0, 1), (0, 1, 0), lambda a, b: (a, b)),
    "+z": ("xy", (1, 0, 0), (0, 1, 0), lambda a, b: (a, b)),
    "-z": ("xy", (-1, 0, 0), (0, 1, 0), lambda a, b: (-a, b)),
    "+y": ("xz", (0, 0, 1), (1, 0, 0), lambda a, b: (b, a)),
}
OUT = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+z": (0, 0, 1), "-z": (0, 0, -1), "+y": (0, 1, 0)}


# The four whole boards of the timber texture, by the part of its width each takes.
BOARDS = ((0.533, 0.655), (0.667, 0.768), (0.780, 0.900), (0.012, 0.185))


def _area(o):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(o, o[1:] + o[:1]))


def _squeezed(me, own, p):
    """Whether p's own UVs press its texture together to about half or less in some direction: it would show as streaks."""
    tile = me.materials[0]["tile"]
    co = [me.vertices[i].co for i in p.vertices]
    uv = [own.data[i].vector for i in p.loop_indices]
    n = len(co)
    mid, u0, v0 = sum(co, V()) / n, sum(q[0] for q in uv) / n, sum(q[1] for q in uv) / n
    x = (co[1] - co[0]).normalized()
    y = p.normal.cross(x)
    rows = [((c - mid).dot(x), (c - mid).dot(y), (q[0] - u0) * tile, (q[1] - v0) * tile) for c, q in zip(co, uv)]
    total = lambda i, j: sum(r[i] * r[j] for r in rows)
    aa, ab, bb = total(0, 0), total(0, 1), total(1, 1)
    d = aa * bb - ab * ab
    if d < 1e-9:
        return True
    # The UVs' best linear map over the face; its singular values are the scales along its two axes.
    sa, sb, ta, tb = ((total(0, k) * bb - total(1, k) * ab) / d if way == 0 else (total(1, k) * aa - total(0, k) * ab) / d for k, way in ((2, 0), (2, 1), (3, 0), (3, 1)))
    f, det = sa * sa + sb * sb + ta * ta + tb * tb, abs(sa * tb - sb * ta)
    large = math.sqrt((f + math.sqrt(max(0.0, f * f - 4 * det * det))) / 2)
    return large < 1e-6 or det / large < 0.55


def _within(me, own, slot, dv):
    """The shift along the texture's height for each face of the material in that slot, which has a "band" (from, to) of it to stay in: dv, or the next
    one that keeps them all there, or, where none does, each by itself."""
    low, high = me.materials[slot]["band"]
    spans = {}
    for p in me.polygons:
        if p.material_index == slot:
            face = game(p.normal)
            vs = [own.data[i].vector[1] if own is not None and own.data[i].vector[2] > 0.5 else project(game(me.vertices[me.loops[i].vertex_index].co), face, me.materials[slot]["tile"])[1] for i in p.loop_indices]
            spans[p.index] = (min(vs), max(vs) - min(vs))
    find = lambda faces, default: next((dv + i / 24 for i in range(24) if all((a + dv + i / 24 - low) % 1 + b <= high - low for a, b in faces)), default)
    whole = find(spans.values(), None)
    return {i: find([span], dv) if whole is None else whole for i, span in spans.items()}


class Yard:
    """Makes parts and hands each to add. One random stream shades them and lays their textures: seed and start (how far into it) choose where every
    stain lies. A yard with finer edges or smaller bolts than these has its own numbers in a class of its own."""
    EDGE = BLOCK_EDGE = PLATE_EDGE = 0.15       # how wide the facets are of a thing without one of its own, of a block, of a plate
    ARCH_EDGE = 0.12
    WORN, SHADE = 0.55, (0.82, 1.0)             # how much brighter the facets are; the darkest and the lightest shade
    BOLT = 0.34, 0.24                           # a bolt head's radius and height
    CUTS, WAVE = 2.6, 6                         # into how long pieces an uneven plate is cut, how far apart its bumps are
    MENDS = True                                # whether squeezed UVs are given up for the projection

    def __init__(self, add, seed=1, start=0):
        self.add, self.rng = add, random.Random(seed)
        for _ in range(start):
            self.rng.random()

    # --- finishing ---

    def tone(self, ob, facets=None, worn=0.0, shade=None, shift=True):
        """Gives ob its place in its texture (shift False: as its UVs have it; a number: that far along the texture's width, so that a big plate keeps to a
        part of it) and its shade (its facets brighter by worn), and hands it on. Where a surface's own UVs are squeezed (a plate's rim, a beam's end) the
        usual projection takes over. A material's "band" is the part of its texture's height to stay in."""
        me = ob.data
        own = me.attributes.get("uv_own")
        if own is not None and self.MENDS:
            for p in me.polygons:
                if _squeezed(me, own, p):
                    for i in p.loop_indices:
                        own.data[i].vector = (0.0, 0.0, 0.0)
        s = me.attributes.new("uv_shift", "FLOAT2", "FACE")
        d = me.attributes.new("shade_delta", "FLOAT", "FACE")
        du, dv = (self.rng.random(), self.rng.random()) if shift else (0.0, 0.0)
        if shift is not True and shift:
            du = shift
        lifts = self.banded(me, own, dv) if shift else {}
        k = self.rng.uniform(*(shade or self.SHADE))
        for i in range(len(me.polygons)):
            s.data[i].vector = (du, lifts.get(i, dv))
            d.data[i].value = k * (1 + (worn if facets and facets[i] else 0.0)) - 1
        self.add(ob)
        return ob

    def banded(self, me, own, dv):
        """{face: its shift along the texture's height} for the faces of materials with a "band", which is dv for the others."""
        lifts = {}
        for slot, mat in enumerate(me.materials):
            if "band" in mat:
                lifts |= _within(me, own, slot, dv)
        return lifts

    def rub(self, ob, bevel=None, worn=None, shade=None, shift=True, angle=30, lay=None, edge=None):
        """Bevels ob's edges with one facet, applied, the facets brighter by worn; lay(ob) then sets its UVs. With edge, a material, the facets
        are of that instead: paint rubbed off to what is under it."""
        bevel, worn = self.EDGE if bevel is None else bevel, self.WORN if worn is None else worn
        fk.apply(ob)
        me = ob.data
        facets = None
        if bevel:
            me.materials.append(me.materials[0])
            mod = ob.modifiers.new("bevel", "BEVEL")
            mod.width, mod.segments, mod.limit_method, mod.angle_limit, mod.material = bevel, 1, "ANGLE", math.radians(angle), 1
            fk.apply(ob)
            me = ob.data
            facets = [p.material_index == 1 for p in me.polygons]
            if edge:
                me.materials[1] = edge
            else:
                for p in me.polygons:
                    p.material_index = 0
                me.materials.pop(index=1)
        if lay:
            lay(ob)
        return self.tone(ob, facets, worn, shade, shift)

    # --- solids ---

    def block(self, name, lo, hi, mat, bevel=None, **k):
        return self.rub(box(name, lo, hi, mat, 0), self.BLOCK_EDGE if bevel is None else bevel, **k)

    def wedge(self, name, points, mat, bevel=None, **k):
        """The hull of game points, its flat faces whole."""
        ob = hull(name, points, mat, 0)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1), verts=bm.verts, edges=bm.edges)
        bm.to_mesh(ob.data)
        bm.free()
        return self.rub(ob, bevel, **k)

    def beam(self, name, path, profile, mat, bevel=0.12, up=(0, 1, 0), worn=0.4, **k):
        """A forged beam along game points: its profile [(across, up)], or (width, height, how much of it its cut corners take)."""
        if isinstance(profile[0], (int, float)):
            w, h = profile[0] / 2, profile[1] / 2
            bevel = max(bevel, min(w, h) * (profile[2] if len(profile) > 2 else 0.0))
            profile = cham(-w, -h, w, h)
        return self.rub(fk.sweep(name, path, profile, mat, up=up), bevel, worn, angle=45, **k)

    def slab(self, name, at, u, v, outline, thick, mat, bevel=None, cuts=None, warp=0.0, dents=(), holes=(), fit=None, **k):
        """A thick plate: its outline [(a, b)] along the game directions u and v from the game point at (on its back), thick along u x v. warp
        hammers it uneven by that much (bent at every cuts units), dents [(a, b, radius, depth)] press it out (or in, below 0) round a point, holes are outlines cut
        through; fit (left, top, right, bottom) lays that part of its texture once over it instead of tiling it (one with worn edges of its own)."""
        at, u, v = V(at), V(u).normalized(), V(v).normalized()
        n, bevel, cuts = u.cross(v), self.PLATE_EDGE if bevel is None else bevel, cuts or self.CUTS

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

        a0, a1 = min(p[0] for p in outline), max(p[0] for p in outline)
        b0, b1 = min(p[1] for p in outline), max(p[1] for p in outline)
        bm = solid(outline, 0.0, thick)
        if warp or dents:
            for axis, lo, hi in ((u, a0, a1), (v, b0, b1)):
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
                d = warp * 1.6 * noise.noise(V((a / self.WAVE + seed, b / self.WAVE, seed)))
                for da, db, r, depth in dents:
                    t = math.hypot(a - da, b - db) / r
                    if t < 1:
                        d += depth * (1 - t * t) ** 2
                vert.co += B(n * d)
        if fit:
            def lay(ob):
                attr = ob.data.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
                for loop in ob.data.loops:
                    p = game(ob.data.vertices[loop.vertex_index].co) - at
                    attr.data[loop.index].vector = (fit[0] + (fit[2] - fit[0]) * (p.dot(u) - a0) / (a1 - a0), fit[3] - (fit[3] - fit[1]) * (p.dot(v) - b0) / (b1 - b0), 1.0)
            return self.rub(ob, bevel, shift=False, lay=lay, **k)
        return self.rub(ob, bevel, **k)

    def wall(self, name, faces, back, outline, thick, mat, bevel=None, dents=(), holes=(), **k):
        """An upright (or level) slab: faces "+x", "-x", "+z", "-z" or "+y", its back at that coordinate, its outline, dents and holes in the
        game's own (z, y), (x, y) or (x, z)."""
        _, u, v, to = FACES[faces]
        at = tuple(abs(c) * back for c in OUT[faces])
        return self.slab(name, at, u, v, [to(*p) for p in outline], thick, mat, bevel, dents=[(*to(a, b), r, d) for a, b, r, d in dents],
                         holes=[[to(*p) for p in h] for h in holes], **k)

    def arch(self, name, x0, x1, cz, cy, r, a0, a1, thick, mat, steps=9, across=3, dents=(), ribs=(), torn=0.0, **k):
        """A mudguard: a plate across x0..x1 bent round (cz, cy) at the inner radius r from a0 to a1 degrees (0 ahead, 90 up); dents [(degrees,
        x, reach in units, depth)] push it in toward the hub, ribs [x] are rolled into it as a drum has them, torn
        frays its front end."""
        xs = {x0 + (x1 - x0) * i / across for i in range(across + 1)}
        for x in ribs:
            xs |= {x - 0.3, x - 0.12, x + 0.12, x + 0.3}
        rows = []
        for j in range(steps + 1):
            row = []
            for x in sorted(xs):
                a = a0 + (a1 - a0) * j / steps
                if torn and j == 0:
                    a += math.degrees(torn / r) * self.rng.random()
                rr = r + thick + (0.2 if any(abs(x - q) < 0.2 for q in ribs) else 0.0)
                for da, dx, reach, depth in dents:
                    t = math.hypot(math.radians(a - da) * r, x - dx) / reach
                    if t < 1:
                        rr -= depth * (1 - t * t) ** 2
                row.append((x, cy + rr * math.sin(math.radians(a)), cz + rr * math.cos(math.radians(a))))
            rows.append(row)
        return self.rub(fk.grid(name, rows, mat, thick, outward=((x0 + x1) / 2, cy, cz)), self.ARCH_EDGE, **k)

    # --- iron, timber and cord ---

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

    # --- fittings ---

    def ring(self, name, at, axis, major, minor, mat, points=12):
        """A ring of round bar square to axis."""
        w = V(axis).normalized()
        u = w.cross(V((0, 1, 0)) if abs(w.y) < 0.9 else V((1, 0, 0))).normalized()
        v = w.cross(u)
        path = [tuple(V(at) + (u * math.cos(math.tau * i / points) + v * math.sin(math.tau * i / points)) * major) for i in range(points)]
        return self.tone(fk.sweep(name, path, [(math.cos(math.tau * i / 6) * minor, math.sin(math.tau * i / 6) * minor) for i in range(6)], mat, closed=True, up=axis))

    def bolts(self, name, spots, normal, mat, radius=None, height=None):
        """Hexagonal bolt heads at game points, all facing one way."""
        return self.tone(fk.bolts(name, [(p, normal) for p in spots], mat, radius or self.BOLT[0], height or self.BOLT[1]), shade=(0.9, 1.0))

    def pipe(self, name, points, radius, mat, bend=None, sides=8, steps=3, **k):
        return self.tone(fk.pipe(name, points, radius, mat, bend, sides, steps), **k)

    def turned(self, name, centre, axis, profile, mat, segments=16, caps=True, **k):
        return self.tone(fk.revolve(name, centre, axis, profile, mat, segments, caps=caps), **k)

    def horn(self, name, path, radii, mat, sides=9, steps=4, jag=0.0, flat=1.0, hollow=False, **k):
        """A tapering horn along a smooth curve through game points, a radius at each; jag breaks its end off ragged, flat squashes it, hollow makes it a roll with
        its ends open."""
        pts = [V(p) for p in path]
        fine, rad = [], []
        for i in range(len(pts) - 1):
            p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
            for s in range(steps):
                t = s / steps
                fine.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
                rad.append(radii[i] + (radii[i + 1] - radii[i]) * t)
        fine.append(pts[-1])
        rad.append(radii[-1])
        rows = []
        side = None
        for i, p in enumerate(fine):
            d = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized()
            side = (side - d * side.dot(d)).normalized() if side is not None else d.cross(V((0, 0.3, 1))).normalized()
            top = d.cross(side)
            row = []
            for q in range(sides):
                a = math.tau * q / sides
                pull = d * (jag * ((q % 2) * 0.7 + self.rng.uniform(-0.1, 0.5))) if jag and i == len(fine) - 1 else V((0, 0, 0))
                row.append(tuple(p + (side * math.cos(a) * flat + top * math.sin(a)) * rad[i] + pull))
            rows.append(row)
        if hollow:   # a roll's ends, wound round nothing
            for at, i, way in ((0, 0, 1), (len(rows), -1, -1)):
                d = (fine[1] - fine[0] if i == 0 else fine[-1] - fine[-2]).normalized() * way
                rim, ring = fine[i], rows[0 if i == 0 else -1]
                more = [[tuple(rim + (V(p) - rim) * k + d * deep) for p in ring] for k, deep in ((0.86, 0.0), (0.6, 0.35), (0.3, 0.5))]
                rows = more[::-1] + rows if i == 0 else rows + more
        if jag:   # hollow where it broke
            rows.append([tuple(fine[-1] + (V(p) - fine[-1]) * 0.35 - d * 0.5) for p in rows[-1]])
        return self.tone(fk.capped(name, rows, mat), **k)
