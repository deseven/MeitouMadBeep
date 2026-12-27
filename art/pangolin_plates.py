"""The Pangolin's plain solids (build_pangolin.py), over formkit: beams, thick slabs, turned pieces, tusks, bent mudguards. Every edge is bevelled with one
flat facet that is rubbed brighter than its face, as the game's own panels are, and every part gets its own place in its texture and its own shade.

    y = Yard(parts.append, seed=4)
    y.beam("sill", [(12, 1, -2), (12, 1, 14)], (0.8, 1.6), m["black"])
    y.block("peep", (-0.9, 8.3, -32), (0.9, 9.2, -31.6), m["pit"], 0)
"""
import math
import random

import bmesh
from mathutils import Vector

import formkit as fk
from blendkit import B, box, mesh_object

V = Vector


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


class Yard:
    """Makes parts and hands each to add, with one random stream for their shades."""

    def __init__(self, add, seed=1):
        self.add, self.rng = add, random.Random(seed)

    # --- finishing ---

    def tone(self, ob, facets=None, worn=0.0, shade=(0.82, 1.0)):
        """Gives ob its place in its texture and its shade (its facets brighter by worn), and hands it on. Where a surface's own UVs are squeezed
        (a plate's rim, a beam's end) the usual projection takes over."""
        me = ob.data
        own = me.attributes.get("uv_own")
        if own is not None:
            for p in me.polygons:
                if _squeezed(me, own, p):
                    for i in p.loop_indices:
                        own.data[i].vector = (0.0, 0.0, 0.0)
        s = me.attributes.new("uv_shift", "FLOAT2", "FACE")
        d = me.attributes.new("shade_delta", "FLOAT", "FACE")
        du, dv = self.rng.random(), self.rng.random()
        k = self.rng.uniform(*shade)
        for i in range(len(me.polygons)):
            s.data[i].vector = (du, dv)
            d.data[i].value = k * (1 + (worn if facets and facets[i] else 0.0)) - 1
        self.add(ob)
        return ob

    def rub(self, ob, bevel=0.15, worn=0.55, shade=(0.82, 1.0), angle=30):
        """Bevels ob's edges with one facet, applied, the facets brighter by worn."""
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
            for p in me.polygons:
                p.material_index = 0
            me.materials.pop(index=1)
        return self.tone(ob, facets, worn, shade)

    # --- solids ---

    def block(self, name, lo, hi, mat, bevel=0.15, **k):
        return self.rub(box(name, lo, hi, mat, 0), bevel, **k)

    def beam(self, name, path, profile, mat, bevel=0.12, up=(0, 1, 0), worn=0.4, **k):
        """A forged beam along game points: its profile [(across, up)], or (width, height, how much of it its cut corners take)."""
        if isinstance(profile[0], (int, float)):
            w, h = profile[0] / 2, profile[1] / 2
            bevel = max(bevel, min(w, h) * (profile[2] if len(profile) > 2 else 0.0))
            profile = cham(-w, -h, w, h)
        return self.rub(fk.sweep(name, path, profile, mat, up=up), bevel, worn, angle=45, **k)

    def slab(self, name, at, u, v, outline, thick, mat, bevel=0.15, **k):
        """A thick plate: its outline [(a, b)] along the game directions u and v from the game point at (on its back), thick along u x v."""
        at, u, v = V(at), V(u).normalized(), V(v).normalized()
        n = u.cross(v)
        outline = outline if _area(outline) > 0 else outline[::-1]
        bm = bmesh.new()
        low, high = ([bm.verts.new(B(at + u * a + v * b + n * h)) for a, b in outline] for h in (0.0, thick))
        bm.faces.new(high)
        bm.faces.new(low[::-1])
        for i in range(len(outline)):
            j = (i + 1) % len(outline)
            bm.faces.new((low[i], low[j], high[j], high[i]))
        return self.rub(mesh_object(name, bm, mat), bevel, **k)

    def wall(self, name, faces, back, outline, thick, mat, bevel=0.15, **k):
        """An upright (or level) slab: faces "+x", "-x", "+z", "-z" or "+y", its back at that coordinate, its outline in the game's own (z, y), (x, y) or
        (x, z)."""
        _, u, v, to = FACES[faces]
        at = tuple(abs(c) * back for c in OUT[faces])
        return self.slab(name, at, u, v, [to(*p) for p in outline], thick, mat, bevel, **k)

    # --- fittings ---

    def pipe(self, name, points, radius, mat, bend=None, sides=8, steps=3, **k):
        return self.tone(fk.pipe(name, points, radius, mat, bend, sides, steps), **k)

    def turned(self, name, centre, axis, profile, mat, segments=16, **k):
        return self.tone(fk.revolve(name, centre, axis, profile, mat, segments, **k))

    def horn(self, name, path, radii, mat, sides=9, steps=4, hollow=False, **k):
        """A tapering horn along a smooth curve through game points, a radius at each; hollow makes it a roll with its ends open."""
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
            rows.append([tuple(p + (side * math.cos(math.tau * q / sides) + top * math.sin(math.tau * q / sides)) * rad[i]) for q in range(sides)])
        if hollow:   # a roll's ends, wound round nothing
            for at, i, way in ((0, 0, 1), (len(rows), -1, -1)):
                d = (fine[1] - fine[0] if i == 0 else fine[-1] - fine[-2]).normalized() * way
                rim, ring = fine[i], rows[0 if i == 0 else -1]
                more = [[tuple(rim + (V(p) - rim) * k + d * deep) for p in ring] for k, deep in ((0.86, 0.0), (0.6, 0.35), (0.3, 0.5))]
                rows = more[::-1] + rows if i == 0 else rows + more
        return self.tone(fk.capped(name, rows, mat), **k)

    def arch(self, name, x0, x1, cz, cy, r, a0, a1, thick, mat, steps=9, across=3, dents=(), **k):
        """A mudguard: a plate across x0..x1 bent round (cz, cy) at the inner radius r from a0 to a1 degrees (0 ahead, 90 up); dents [(degrees, x, reach in units,
        depth)] push it in toward the hub."""
        rows = []
        for j in range(steps + 1):
            row = []
            for i in range(across + 1):
                a, x = a0 + (a1 - a0) * j / steps, x0 + (x1 - x0) * i / across
                rr = r + thick
                for da, dx, reach, depth in dents:
                    t = math.hypot(math.radians(a - da) * r, x - dx) / reach
                    if t < 1:
                        rr -= depth * (1 - t * t) ** 2
                row.append((x, cy + rr * math.sin(math.radians(a)), cz + rr * math.cos(math.radians(a))))
            rows.append(row)
        return self.rub(fk.grid(name, rows, mat, thick, outward=((x0 + x1) / 2, cy, cz)), 0.12, **k)
