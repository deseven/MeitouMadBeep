"""What the Hog is plated with (build_hog.py), over formkit: thick slabs with bent corners and slots, beams, girders, forged horns, bent
mudguards, rings and a canvas stretched over bows (Cloth). Every plate is bevelled with one flat facet that is rubbed brighter than its face, as
the game's own panels are, and gets its own place in its texture and its own shade.

    y = Yard(parts.append, seed=4)
    y.wall("door", "+x", 11.1, cham(4.6, 1.3, 13.4, 10.0, 1.2), 0.8, m["ochre"], holes=[cham(7, 7, 11, 8.2, 0.4)], dents=[(4.6, 10, 4, 0.6)])
    y.block("sill", (10.7, 0.1, -2.4), (12, 1.7, 14.2), m["steel"])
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

    def tone(self, ob, facets=None, worn=0.0, shade=(0.82, 1.0), shift=True):
        """Gives ob its place in its texture and its shade (its facets brighter by worn), and hands it on. Where a surface's own UVs are squeezed
        (a plate's rim, a beam's end) the usual projection takes over. A material's "band" is the part of its texture's height to stay in."""
        me = ob.data
        own = me.attributes.get("uv_own")
        if own is not None:
            for p in me.polygons:
                if _squeezed(me, own, p):
                    for i in p.loop_indices:
                        own.data[i].vector = (0.0, 0.0, 0.0)
        s = me.attributes.new("uv_shift", "FLOAT2", "FACE")
        d = me.attributes.new("shade_delta", "FLOAT", "FACE")
        du, dv = (self.rng.random(), self.rng.random()) if shift else (0.0, 0.0)
        band = me.materials[0].get("band")
        if band is not None and shift:
            vs = [x.vector[1] for x in own.data if x.vector[2] > 0.5] if own is not None else []
            vs = vs or [-game(v.co).y / me.materials[0]["tile"] for v in me.vertices]
            room = band[1] - band[0] - (max(vs) - min(vs))
            if room > 0:
                dv = band[0] - min(vs) + room * self.rng.random()
        k = self.rng.uniform(*shade)
        for i in range(len(me.polygons)):
            s.data[i].vector = (du, dv)
            d.data[i].value = k * (1 + (worn if facets and facets[i] else 0.0)) - 1
        self.add(ob)
        return ob

    def rub(self, ob, bevel=0.15, worn=0.55, shade=(0.82, 1.0), shift=True, angle=30, lay=None, edge=None):
        """Bevels ob's edges with one facet, applied, the facets brighter by worn; lay(ob) then sets its UVs. With edge, a material, the facets
        are of that instead: paint rubbed off to what is under it."""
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

    def block(self, name, lo, hi, mat, bevel=0.15, **k):
        return self.rub(box(name, lo, hi, mat, 0), bevel, **k)

    def wedge(self, name, points, mat, bevel=0.15, **k):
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

    def slab(self, name, at, u, v, outline, thick, mat, bevel=0.15, cuts=2.6, warp=0.0, dents=(), holes=(), fit=None, **k):
        """A thick plate: its outline [(a, b)] along the game directions u and v from the game point at (on its back), thick along u x v. warp
        hammers it uneven by that much, dents [(a, b, radius, depth)] press it out (or in, below 0) round a point, holes are outlines cut
        through; fit (left, top, right, bottom) lays that part of its texture once over it instead of tiling it (one with worn edges of its own)."""
        at, u, v = V(at), V(u).normalized(), V(v).normalized()
        n = u.cross(v)

        def solid(name, outline, h0, h1, mat):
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
        bm = solid(name, outline, 0.0, thick, mat)
        if warp or dents:
            for axis, lo, hi in ((u, a0, a1), (v, b0, b1)):
                m = max(1, round((hi - lo) / cuts))
                for i in range(1, m):
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=B(at + axis * (lo + (hi - lo) * i / m)),
                                           plane_no=B(axis))
        ob = mesh_object(name, bm, mat)
        if holes:
            cutters = []
            for i, h in enumerate(holes):
                c = mesh_object(f"{name}_cut{i}", solid("c", h, -1.0, thick + 1.0, mat), mat)
                cutters.append(c)
            fk.cut(ob, *cutters)
        if warp or dents:
            seed = self.rng.random() * 50
            for vert in ob.data.vertices:
                p = game(vert.co) - at
                a, b = p.dot(u), p.dot(v)
                d = warp * 1.6 * noise.noise(V((a / 6 + seed, b / 6, seed)))
                for da, db, r, depth in dents:
                    t = math.hypot(a - da, b - db) / r
                    if t < 1:
                        d += depth * (1 - t * t) ** 2
                vert.co += B(n * d)
        lay = None
        if fit:
            def lay(ob):
                attr = ob.data.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
                for loop in ob.data.loops:
                    p = game(ob.data.vertices[loop.vertex_index].co) - at
                    attr.data[loop.index].vector = (fit[0] + (fit[2] - fit[0]) * (p.dot(u) - a0) / (a1 - a0), fit[3] - (fit[3] - fit[1]) * (p.dot(v) - b0) / (b1 - b0), 1.0)
        return self.rub(ob, bevel, shift=not fit, lay=lay, **k)

    def wall(self, name, faces, back, outline, thick, mat, bevel=0.15, dents=(), holes=(), **k):
        """An upright (or level) slab: faces "+x", "-x", "+z", "-z" or "+y", its back at that coordinate, its outline, dents and holes in the
        game's own (z, y), (x, y) or (x, z)."""
        _, u, v, to = FACES[faces]
        at = tuple(abs(c) * back for c in OUT[faces])
        return self.slab(name, at, u, v, [to(*p) for p in outline], thick, mat, bevel, dents=[(*to(a, b), r, d) for a, b, r, d in dents],
                         holes=[[to(*p) for p in h] for h in holes], **k)

    def girder(self, name, a, b, w, h, mat, web=0.8, flange=0.65, bevel=0.1, **k):
        """An I-beam between two game points, w across its flanges and h high."""
        x, y, s = w / 2, h / 2, web / 2
        profile = [(-x, -y), (x, -y), (x, flange - y), (s, flange - y), (s, y - flange), (x, y - flange), (x, y), (-x, y), (-x, y - flange), (-s, y - flange), (-s, flange - y), (-x, flange - y)]
        return self.rub(fk.sweep(name, [a, b], profile, mat), bevel, 0.4, angle=45, **k)

    # --- fittings ---

    def ring(self, name, at, axis, major, minor, mat, points=12):
        """A ring of round bar square to axis."""
        w = V(axis).normalized()
        u = w.cross(V((0, 1, 0)) if abs(w.y) < 0.9 else V((1, 0, 0))).normalized()
        v = w.cross(u)
        path = [tuple(V(at) + (u * math.cos(math.tau * i / points) + v * math.sin(math.tau * i / points)) * major) for i in range(points)]
        return self.tone(fk.sweep(name, path, [(math.cos(math.tau * i / 6) * minor, math.sin(math.tau * i / 6) * minor) for i in range(6)], mat, closed=True, up=axis))

    def bolts(self, name, spots, normal, mat, radius=0.34, height=0.24):
        """Big hexagonal bolt heads at game points, all facing one way."""
        return self.tone(fk.bolts(name, [(p, normal) for p in spots], mat, radius, height), shade=(0.9, 1.0))

    def pipe(self, name, points, radius, mat, bend=None, sides=8, steps=3, **k):
        return self.tone(fk.pipe(name, points, radius, mat, bend, sides, steps), **k)

    def weld(self, name, points, mat, radius=0.15):
        """A lumpy weld bead along game points."""
        path = []
        for a, b in zip(points, points[1:]):
            n = max(1, round(math.dist(a, b) / 0.9))
            path += [tuple(V(a).lerp(V(b), i / n)) for i in range(n)]
        path.append(points[-1])
        return self.horn(name, path, [radius * self.rng.uniform(0.7, 1.35) for _ in path], mat, sides=5, steps=1)

    def turned(self, name, centre, axis, profile, mat, segments=16, **k):
        return self.tone(fk.revolve(name, centre, axis, profile, mat, segments, **k))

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

    def arch(self, name, x0, x1, cz, cy, r, a0, a1, thick, mat, steps=9, across=3, dents=(), torn=0.0, **k):
        """A mudguard: a plate across x0..x1 bent round (cz, cy) at the inner radius r from a0 to a1 degrees (0 ahead, 90 up); dents [(degrees,
        x, reach in units, depth)] push it in toward the hub, torn frays its front end."""
        rows = []
        for j in range(steps + 1):
            row = []
            for i in range(across + 1):
                a, x = a0 + (a1 - a0) * j / steps, x0 + (x1 - x0) * i / across
                if torn and j == 0:
                    a += math.degrees(torn / r) * self.rng.random()
                rr = r + thick
                for da, dx, reach, depth in dents:
                    t = math.hypot(math.radians(a - da) * r, x - dx) / reach
                    if t < 1:
                        rr -= depth * (1 - t * t) ** 2
                row.append((x, cy + rr * math.sin(math.radians(a)), cz + rr * math.cos(math.radians(a))))
            rows.append(row)
        return self.rub(fk.grid(name, rows, mat, thick, outward=((x0 + x1) / 2, cy, cz)), 0.12, **k)


class Cloth:
    """A cloth stretched over bows (at these z) and lashed down along its sides: line [(x, y)] is its section over a bow from hem to hem. It
    hangs by sag between the bows; creases [(s, z, s, z, width, height)] pull it from one place to another (s along the section from its
    middle), gather puckers it by that much toward its lashed hems."""

    def __init__(self, line, bows, sag, creases=(), gather=0.0, pitch=2.3, reach=4.5, wrinkle=0.1, seed=1.0):
        self.line, self.bows, self.sag, self.creases, self.gather, self.pitch, self.reach, self.wrinkle, self.seed = line, bows, sag, creases, gather, pitch, reach, wrinkle, seed
        self.lengths = [0.0]
        for p, q in zip(line, line[1:]):
            self.lengths.append(self.lengths[-1] + math.dist(p, q))
        self.half = self.lengths[-1] / 2
        self.wide = max(abs(p[0]) for p in line)

    def _section(self, s):
        s = max(0.0, min(2 * self.half, s + self.half))
        i = next(i for i in range(len(self.line) - 1) if s <= self.lengths[i + 1] + 1e-9)
        a, b = self.line[i], self.line[i + 1]
        f = (s - self.lengths[i]) / (self.lengths[i + 1] - self.lengths[i])
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def at(self, s, z, lift=0.0, drop=0.0):
        """The game point s along the section from its middle and at z, lifted off the cloth, let down by drop (past the end bows)."""
        x, y = self._section(s)
        (xa, ya), (xb, yb) = self._section(s - 0.6), self._section(s + 0.6)
        n = V((ya - yb, xb - xa, 0)).normalized()
        for a, b in zip(self.bows, self.bows[1:]):
            if a <= z <= b:
                y -= self.sag * math.sin(math.pi * (z - a) / (b - a)) * max(0.0, 1 - (x / self.wide) ** 4)
        d = lift + self.wrinkle * noise.noise(V((s * 0.45 + self.seed, z * 0.4, self.seed * 2.3)))
        for s0, z0, s1, z1, width, height in self.creases:
            ds, dz = s1 - s0, z1 - z0
            long = math.hypot(ds, dz)
            t = ((s - s0) * ds + (z - z0) * dz) / long ** 2
            off = ((s - s0) * dz - (z - z0) * ds) / long / width
            fade = max(0.0, 1 - max(0.0, -t, t - 1) * long / 1.2) * (1 - 0.55 * min(1.0, max(0.0, t)))
            d += height * fade * (math.exp(-off * off) - 0.7 * math.exp(-(off - 1.35) ** 2))
        k = min(1.0, max(0.0, (abs(s) - self.half + self.reach) / self.reach)) ** 1.5
        d += self.gather * k * math.sin(math.tau * z / self.pitch + 1.3 * math.sin(z * 0.37 + self.seed) + (0 if s > 0 else 2.1))
        return tuple(V((x, y - drop, z)) + n * d)

    def sheet(self, yard, name, mat, zs, s0=None, s1=None, n=24, lift=0.0, thick=0.16, ragged=0.0, shade=None):
        """The cloth itself, or a patch on it: through zs (a z, or (z, how far it is let down there)) from s0 to s1, its rim uneven by ragged;
        shade(z) is a factor on its tone (widths of cloth of different age)."""
        s0, s1 = -self.half if s0 is None else s0, self.half if s1 is None else s1
        rows = []
        for j, z in enumerate(zs):
            z, drop = z if isinstance(z, tuple) else (z, 0.0)
            row = []
            for i in range(n + 1):
                s, zz = s0 + (s1 - s0) * i / n, z
                if ragged and i in (0, n):
                    s += ragged * noise.noise(V((self.seed, z * 0.9, i)))
                if ragged and j in (0, len(zs) - 1):
                    zz += ragged * noise.noise(V((s * 0.8, self.seed, j)))
                row.append(self.at(s, zz, lift, drop))
            rows.append(row)
        mid = [z[0] if isinstance(z, tuple) else z for z in zs]
        ob = yard.tone(fk.grid(name, rows, mat, thick, outward=(0, -60, sum(mid) / len(mid))), shade=(1.0, 1.0))
        if shade:
            tones = ob.data.attributes["shade_delta"].data
            for p in ob.data.polygons:
                tones[p.index].value = shade(game(p.center).z) - 1
        return ob

    def seam(self, yard, name, mat, z, n=26, width=0.62, high=0.15):
        """A flat seam across the cloth at z, where two widths of it are sewn over each other."""
        rows = [[self.at(-self.half + 2 * self.half * i / n, z + dz * width, h * high) for i in range(n + 1)] for dz, h in ((-0.5, -0.4), (-0.4, 1.0), (0.4, 1.0), (0.5, -0.4))]
        return yard.tone(fk.grid(name, rows, mat, 0, outward=(0, -60, z)), shade=(1.0, 1.0))
