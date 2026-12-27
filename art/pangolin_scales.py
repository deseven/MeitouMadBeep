"""What the Pangolin is built of (build_pangolin.py): plates beaten out of the bar by hand and lapped like scales over a curved shell, and the hewn
boards, iron bows and logs under them, over formkit and pangolin_plates' Yard. A shell knows its surface as (q, s): q units along it in the way its
scales lap, s units across from its middle (+ to the vehicle's left); a scale is laid with its upper edge at q, its free end standing off the next
row under it.

    back = Shell([(0.5, 16.0, 13.0, 11.2, 2.6), (16.5, 12.8, 13.0, 10.4, 3.2)])       # z, ridge, half width, eave, squareness
    smith = Smith(parts.append, seed=3, edge=m["dusk"], worn=m["worn"])
    smith.scale("a", back, q=0, s=4, w=6.5, long=7.6, mat=m["iron"], cover=2.4)
"""
import math
import random

import bmesh
from mathutils import Vector, noise

import formkit as fk
from blendkit import B, mesh_object
from pangolin_plates import Yard

V = Vector


def curve_at(st, z):
    """The stations' values at z, a smooth curve through them (monotone cubic, formkit's Body.station)."""
    if z <= st[0][0]:
        return st[0][1:]
    if z >= st[-1][0]:
        return st[-1][1:]
    i = next(k for k in range(len(st) - 1) if st[k][0] <= z <= st[k + 1][0])
    a, b = st[i], st[i + 1]
    h = b[0] - a[0]
    t = (z - a[0]) / h
    t2, t3 = t * t, t * t * t

    def slope(j, k):
        lo, hi = max(j - 1, 0), min(j + 1, len(st) - 1)
        if j in (0, len(st) - 1):
            return (st[hi][k] - st[lo][k]) / (st[hi][0] - st[lo][0])
        d0, d1 = (st[j][k] - st[j - 1][k]) / (st[j][0] - st[j - 1][0]), (st[j + 1][k] - st[j][k]) / (st[j + 1][0] - st[j][0])
        return 0.0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)

    return tuple((2 * t3 - 3 * t2 + 1) * a[k] + (t3 - 2 * t2 + t) * slope(i, k) * h + (-2 * t3 + 3 * t2) * b[k] + (t3 - t2) * slope(i + 1, k) * h
                 for k in range(1, len(a)))


class Shell:
    """An arched surface along z through stations (z, the ridge's height, the half width, the eaves' height, squareness): q runs from the first
    station given to the last."""

    def __init__(self, stations, across=28, step=0.5, measure=0.45):
        self.back = stations[0][0] > stations[-1][0]
        st = sorted(stations)
        n = max(2, int(math.ceil((st[-1][0] - st[0][0]) / step)))
        zs = [st[0][0] + (st[-1][0] - st[0][0]) * i / n for i in range(n + 1)]
        if self.back:
            zs = zs[::-1]
        self.n, self.rows, self.half = across, [], []
        for z in zs:
            ridge, w, eave, k = curve_at(st, z)
            fine = []
            for i in range(121):
                a = math.pi / 2 * i / 120
                fine.append(V((w * math.sin(a) ** (2 / k), eave + (ridge - eave) * math.cos(a) ** (2 / 2.0), z)))
            lengths = [0.0]
            for p, q in zip(fine, fine[1:]):
                lengths.append(lengths[-1] + (q - p).length)
            row, j = [], 0
            for i in range(across + 1):
                want = lengths[-1] * i / across
                while j < len(fine) - 2 and lengths[j + 1] < want:
                    j += 1
                t = (want - lengths[j]) / max(1e-9, lengths[j + 1] - lengths[j])
                row.append(fine[j].lerp(fine[j + 1], t))
            self.rows.append(row)
            self.half.append(lengths[-1])
        m = round(measure * across)
        self.qs = [0.0]
        for a, b in zip(self.rows, self.rows[1:]):
            self.qs.append(self.qs[-1] + (b[m] - a[m]).length)
        self.long = self.qs[-1]

    def _row(self, q):
        """The place of q among the rows: an index and a share of the way to the next (past the ends: on along the last step)."""
        if q <= 0:
            return 0, q / self.qs[1]
        if q >= self.long:
            return len(self.qs) - 2, 1 + (q - self.long) / (self.qs[-1] - self.qs[-2])
        i = next(k for k in range(len(self.qs) - 1) if q <= self.qs[k + 1])
        return i, (q - self.qs[i]) / (self.qs[i + 1] - self.qs[i])

    def reach(self, q):
        """The surface's length from the ridge to an eave at q."""
        i, t = self._row(q)
        return self.half[i] + (self.half[i + 1] - self.half[i]) * t

    def at(self, q, s, lift=0.0):
        """The game point at (q, s), lifted off the surface."""
        i, t = self._row(q)
        a = abs(s) / (self.half[i] + (self.half[i + 1] - self.half[i]) * t) * self.n
        k = min(int(a), self.n - 1)
        f = a - k

        def on(row):
            return row[k] + (row[k + 1] - row[k]) * f

        p = on(self.rows[i]) + (on(self.rows[i + 1]) - on(self.rows[i])) * t
        p = V((math.copysign(p.x, s) if s else 0.0, p.y, p.z))
        return p + self.normal(q, s) * lift if lift else p

    def normal(self, q, s, e=0.7):
        """The outward normal there."""
        n = (self.at(q, s + e) - self.at(q, s - e)).cross(self.at(q + e, s) - self.at(q - e, s)).normalized()
        return n if self.back else -n


class Wall:
    """A flat or bent surface given by a function (q, s) -> game point; out is the way it faces."""

    def __init__(self, at, out):
        self._at, self.out = at, V(out)

    def at(self, q, s, lift=0.0):
        p = V(self._at(q, s))
        return p + self.normal(q, s) * lift if lift else p

    def normal(self, q, s, e=0.7):
        n = (V(self._at(q, s + e)) - V(self._at(q, s - e))).cross(V(self._at(q + e, s)) - V(self._at(q - e, s))).normalized()
        return n if n.dot(self.out) > 0 else -n


# The calm planks of OldTimber_DIF, from edge to edge across it (the ones between them have nail plates painted on).
GRAIN = ((0.005, 0.19), (0.527, 0.651), (0.661, 0.764), (0.776, 0.893))


def ease(x, a, b):
    """0 at a, 1 at b, smooth between."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Smith(Yard):
    """A Yard that also beats scales and hews timber. edge is the dark metal of a plate's cut rim, worn the metal of its rubbed edge. Every vertex can carry
    its own light in the attribute "wear" (1 as it is, 0 not set): dark where the next plate laps over, pale at the free end; worn_coat reads it."""

    def __init__(self, add, seed, edge, worn):
        super().__init__(add, seed)
        self.edge, self.worn = edge, worn
        self.spots = []     # rivets still to be driven: (point, normal, radius)

    def put(self, ob, shade=(0.82, 1.0), shift=True, facets=None, worn=0.0):
        """Gives ob its place in its textures and its shade, and hands it on (tone without its look at squeezed UVs)."""
        me = ob.data
        n = len(me.polygons)
        du, dv = (self.rng.random(), self.rng.random()) if shift else (0.0, 0.0)
        k = self.rng.uniform(*shade)
        me.attributes.new("uv_shift", "FLOAT2", "FACE").data.foreach_set("vector", [du, dv] * n)
        me.attributes.new("shade_delta", "FLOAT", "FACE").data.foreach_set("value", [k * (1 + (worn if facets and facets[i] else 0.0)) - 1 for i in range(n)])
        self.add(ob)
        return ob

    def scale(self, name, shell, q, s, w, long, mat, cover=0.0, lift=0.75, rise=0.19, turn=0.0, thick=0.56, dome=0.35, keel=0.0, tip=None, blunt=None, beat=0.12,
              ragged=0.19, top=0.94, edge=0.22, rivets=(), fine=1.25, bright=1.0, shade=(0.8, 1.0), shut=False, hem=0.0, bare=None):
        """One plate: its upper edge's middle at (q, s), w wide and long down the shell, turned by turn degrees; lift is where its upper edge stands off the
        shell, rise how much further off it stands each unit down, cover how much of it the next row laps over. tip and blunt round its free end off, dome bulges
        its middle, keel pinches it up along its middle; beat is the hammer's marks, ragged how uneven its outline is, edge its rubbed bevel. rivets
        [(u, v, radius)] in it, u -1..1 across, v 0..1 down it. Its upper edge is left open, for what laps over it, unless it is shut; hem bends its sides
        down to the shell. bare is its edge's material when it is no iron (a hide's)."""
        rng = self.rng
        seed = rng.random() * 90
        c, si = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        skew, lean = rng.uniform(-0.04, 0.04), rng.uniform(-0.05, 0.05)
        tip = rng.uniform(0.11, 0.28) if tip is None else tip
        blunt = rng.choice((1.9, 2.4, 3.0, 3.8)) if blunt is None else blunt
        beaten = [(rng.uniform(-0.7, 0.7), rng.uniform(0.45, 0.9), rng.uniform(1.2, 2.2), rng.uniform(0.12, 0.3)) for _ in range(rng.choice((0, 1, 1, 2)))]
        nu, nv = max(5, round(w * fine / 1.0) | 1), max(4, round(long * fine / 1.45))

        def point(u, v, over=0.0):
            wide = w / 2 * (top + (1 - top) * min(1.0, v * 1.8))
            x = u * wide + skew * w * (v - 0.5)
            y = v * long * (1 - tip * abs(u) ** blunt + lean * u)
            x += ragged * 2.0 * abs(u) ** 5 * noise.noise(V((seed, v * long / 2.1, u)))
            y += ragged * 2.0 * v ** 5 * noise.noise(V((u * w / 2.1, seed, 4.0)))
            h = lift + rise * y + dome * (1 - u * u) * math.sin(math.pi * min(1.0, v) * 0.82) + keel * max(0.0, 1 - abs(u) * 1.15) ** 1.4 - hem * abs(u) ** 6 + thick + over
            for du, dv, dr, deep in beaten:
                t = math.hypot((u - du) * w / 2, (v - dv) * long) / dr
                if t < 1:
                    h -= deep * (1 - t * t) ** 2
            h += beat * 1.7 * noise.noise(V((x / 2.2 + seed, y / 2.2, seed * 1.7)))
            return shell.at(q + y * c + x * si, s + x * c - y * si, h)

        cu, cv, du, dv = edge / (w / 2), edge / long, 1.4 / (w / 2), 1.4 / long
        us, vs = [-1 + 2 * i / (nu - 1) for i in range(nu)], [j / (nv - 1) for j in range(nv)]
        path = [(0, j) for j in range(nv)] + [(i, nv - 1) for i in range(1, nu)] + [(nu - 1, j) for j in reversed(range(nv - 1))]
        path += [(i, 0) for i in reversed(range(1, nu - 1))] if shut else []
        bm = bmesh.new()
        layer, wear = bm.loops.layers.float_vector.new("uv_own"), bm.verts.layers.float.new("wear")
        lap, spin, tile = -0.6 if shut else cover / long, rng.uniform(0, math.tau), mat["tile"]
        cs, sn = math.cos(spin) / tile, math.sin(spin) / tile
        flat = {}

        def vert(u, v, over, k):
            b = bm.verts.new(B(point(u, v, over)))
            b[wear] = max(0.05, k * bright)
            flat[b] = (u * w / 2, v * long)
            return b

        def light(u, v):
            """How the hands, the sand and the next row's shadow have left the face there."""
            k = 0.40 + 0.60 * ease(v, lap - 0.02, lap + 0.36) + 0.16 * ease(v, 0.72, 1.0)
            return k * (1 + 0.20 * noise.noise(V((u * w / 5 + seed, v * long / 5, 3.0))) + 0.06 * abs(u) ** 3)

        def rubbed(u, v):
            """How far its edge is rubbed away there: more in one place than in the next."""
            return 0.85 + 1.1 * noise.noise(V((u * w / 2.6 + seed, v * long / 2.6, 7.0)))

        def inset(v, by):
            """v drawn in from the free end by that share (from both ends of a shut plate)."""
            return by + v * (1 - 2 * by) if shut else v * (1 - by)

        face = [[vert(u * (1 - cu * rubbed(u, v)), inset(v, cv * rubbed(u, v)), 0.0, light(u, v)) for u in us] for v in vs]
        rings = [[face[j][i] for i, j in path]]
        for shrink, over, k0, k1 in ((0, -0.85 * edge, 0.30, 1.1), (0, -thick, 0.25, 0.55), (1, -thick, 0.22, 0.30)):
            rings.append([vert(us[i] * (1 - du * shrink), inset(vs[j], dv * shrink), over * (rubbed(us[i], vs[j]) if over > -thick else 1.0),
                               (k0 + (k1 - k0) * ease(vs[j], max(0.0, lap), 0.8)) * (1 + 0.45 * noise.noise(V((us[i] * w / 1.9, seed, vs[j] * long / 1.9))))) for i, j in path])
        faces = [bm.faces.new((face[j][i], face[j][i + 1], face[j + 1][i + 1], face[j + 1][i])) for j in range(nv - 1) for i in range(nu - 1)]
        n = shell.normal(q + long / 2 * c, s - long / 2 * si)
        for r, (a, b) in enumerate(zip(rings, rings[1:])):
            for k in range(len(path) if shut else len(path) - 1):
                e = (k + 1) % len(path)
                f = bm.faces.new((a[k], a[e], b[e], b[k]))
                f.material_index = (1, 2, 2)[r]
                faces.append(f)
        for f in faces:
            f.smooth = True
            for loop in f.loops:
                x, y = flat[loop.vert]
                loop[layer] = V((x * cs + y * sn, y * cs - x * sn, 1.0)) if f.material_index < 2 else V((0, 0, 0))
        bm.normal_update()
        if sum(f.normal.dot(B(n)) for f in faces[:(nu - 1) * (nv - 1)]) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        ob = mesh_object(name, bm, mat)
        ob.data.materials.append(bare or self.worn)
        ob.data.materials.append(bare or self.edge)
        for u, v, r in rivets:
            e = 0.06
            nn = (point(u + e, v) - point(u - e, v)).cross(point(u, v + e) - point(u, v - e)).normalized()
            self.spots.append((point(u, v), nn if nn.dot(n) > 0 else -nn, r))
        self.put(ob, shade)
        return point

    def drive(self, name, mat, sides=8):
        """All rivets asked for so far, as one part: low domes, no two quite alike."""
        if not self.spots:
            return
        bm = bmesh.new()
        for p, n, r in self.spots:
            r *= self.rng.uniform(0.88, 1.12)
            u, v, w = fk._frame(n)
            rings = []
            for h, k in ((-0.15, 1.0), (0.22 * r, 0.96), (0.58 * r, 0.55)):
                rings.append([bm.verts.new(B(V(p) + w * h + (u * math.cos(math.tau * i / sides) + v * math.sin(math.tau * i / sides)) * r * k)) for i in range(sides)])
            for a, b in zip(rings, rings[1:]):
                for i in range(sides):
                    bm.faces.new((a[i], a[(i + 1) % sides], b[(i + 1) % sides], b[i]))
            bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True
        self.spots = []
        self.put(mesh_object(name, bm, mat), shade=(0.9, 1.0))

    # --- timber and iron under the scales ---

    def _swept(self, name, rows, mat, wide, along, facets, shade, worn, closed=True):
        """A bar through rows of points (each the same profile round), its grain along it: wide the profile's widths, along the rows' places; a face
        wider than a bevel lies inside one plank of the texture. The faces between profile points of facets are rubbed brighter by worn."""
        rng, tile = self.rng, mat["tile"]
        bm = bmesh.new()
        layer = bm.loops.layers.float_vector.new("uv_own")
        verts = [[bm.verts.new(B(p)) for p in row] for row in rows]
        n, marks = len(rows[0]), []
        lay = []
        for i in range(n if closed else n - 1):
            size = wide[i] / tile
            fits = [g for g in GRAIN if g[1] - g[0] >= size] or [GRAIN[0]]
            g = rng.choice(fits)
            k = min(1.0, (g[1] - g[0]) / size)
            a = g[0] + rng.random() * (g[1] - g[0] - size * k)
            lay.append((a, a + size * k))
        start = rng.random()
        for j in range(len(rows) - 1):
            for i in range(n if closed else n - 1):
                f = bm.faces.new((verts[j][i], verts[j][(i + 1) % n], verts[j + 1][(i + 1) % n], verts[j + 1][i]))
                f.smooth = True
                marks.append(i in facets)
                a, b = lay[i]
                for loop, uv in zip(f.loops, ((a, along[j]), (b, along[j]), (b, along[j + 1]), (a, along[j + 1]))):
                    loop[layer] = V((uv[0], start + uv[1] / tile, 1.0))
        if closed:
            for row, pts in ((verts[0], rows[0]), (verts[-1], rows[-1])):
                f = bm.faces.new(row)
                marks.append(False)
                o = V(pts[0])
                a = (V(pts[1]) - o).normalized()
                b = (V(pts[n // 2]) - o - a * (V(pts[n // 2]) - o).dot(a)).normalized()
                for loop, p in zip(f.loops, pts):
                    d = V(p) - o
                    loop[layer] = V((GRAIN[0][0] + 0.02 + min(0.16, max(0.0, 0.03 + d.dot(b) / tile)), start + d.dot(a) / tile, 1.0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.put(mesh_object(name, bm, mat), shade, False, marks, worn)

    def log(self, name, path, w, h, mat, up=(0, 1, 0), rough=0.10, cut=0.18, step=4.5, shade=(0.8, 1.0), worn=0.22, high=None):
        """A hewn beam along game points, w across and h along up: its corners knocked off, not quite straight nor square, its grain along it. high gives
        its height at each point of the path in shares of h (a grown knee that thins out)."""
        rng, pts, tall = self.rng, [], []
        high = high or [1.0] * len(path)
        for k, (a, b) in enumerate(zip(path, path[1:])):
            n = max(1, round((V(b) - V(a)).length / step))
            pts += [V(a).lerp(V(b), i / n) + (V([rng.uniform(-rough, rough) for _ in range(3)]) if i else V((0, 0, 0))) for i in range(n)]
            tall += [high[k] + (high[k + 1] - high[k]) * i / n for i in range(n)]
        pts.append(V(path[-1]))
        tall.append(high[-1])
        upv, c = V(up).normalized(), min(w, h) * cut
        rows, along = [], [0.0]
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            side = d.cross(upv).normalized()
            top = side.cross(d).normalized()
            a, b = w / 2 * rng.uniform(0.97, 1.03), h / 2 * tall[i] * rng.uniform(0.97, 1.03)
            e = [min(c * rng.uniform(0.6, 1.4), 0.8 * b) for _ in range(4)]
            rows.append([tuple(p + side * x + top * y) for x, y in ((-a + e[0], -b), (a - e[1], -b), (a, -b + e[1]), (a, b - e[2]), (a - e[2], b), (-a + e[3], b), (-a, b - e[3]), (-a, -b + e[0]))])
            if i:
                along.append(along[-1] + (p - pts[i - 1]).length)
        return self._swept(name, rows, mat, (w, c, h, c, w, c, h, c), along, (1, 3, 5, 7), shade, worn)

    def boards(self, name, shell, q0, q1, cuts, mat, thick=0.75, lift=0.0, gap=0.14, dq=3.0, ragged=0.35, skip=(), shade=(0.74, 1.0), worn=0.1, fan=True):
        """Hewn boards side by side along a shell from q0 to q1 between the cuts: places across it, as shares of its reach (fan: they narrow as the shell
        does) or units. Each is flat across, its ends uneven by ragged."""
        rng = self.rng
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            if k in skip:
                continue
            e0, e1 = q0 + rng.uniform(-ragged, ragged), q1 + rng.uniform(-ragged, ragged)
            n, up = max(1, round(abs(e1 - e0) / dq)), rng.uniform(-0.05, 0.08)
            rows, along, wide = [], [], 0.0
            for i in range(n + 1):
                q = e0 + (e1 - e0) * i / n
                far = shell.reach(q) if fan else 1.0
                sa, sb = a * far + gap / 2 + rng.uniform(-0.04, 0.04), b * far - gap / 2 + rng.uniform(-0.04, 0.04)
                pa, pb, out = shell.at(q, sa), shell.at(q, sb), shell.normal(q, (sa + sb) / 2)
                over = (pb - pa).normalized()
                wide = max(wide, (pb - pa).length)
                c = 0.16
                pa, pb = pa + out * (lift + up), pb + out * (lift + up)
                rows.append([tuple(p) for p in (pa - out * thick, pa - out * c, pa + over * c, pb - over * c, pb - out * c, pb - out * thick)])
                along.append(abs(q - e0))
            self._swept(f"{name}{k}", rows, mat, (thick, 0.2, wide, 0.2, thick, wide), along, (1, 3), shade, worn)

    def bow(self, name, shell, q, s0, s1, w, h, mat, lift=0.0, step=2.0, bevel=0.14, rivets=0.0, size=0.4, slant=0.0):
        """A forged band across a shell at q from s0 to s1, w wide and h thick, over what lies on it at lift; rivets every so many units in it."""
        n = max(2, round(abs(s1 - s0) / step))
        path, ups = [], []
        for i in range(n + 1):
            s = s0 + (s1 - s0) * i / n
            qq = q + slant * (s - s0) / max(1e-6, s1 - s0)
            path.append(shell.at(qq, s, lift))
            ups.append(shell.normal(qq, s))
        self.band(name, path, ups, w, h, mat, bevel)
        if rivets:
            k = max(1, round(abs(s1 - s0) / rivets))
            for i in range(k):
                s = s0 + (s1 - s0) * (i + 0.5) / k
                qq = q + slant * (s - s0) / max(1e-6, s1 - s0)
                self.spots.append((shell.at(qq, s, lift + h), shell.normal(qq, s), size))

    def band(self, name, path, ups, w, h, mat, bevel=0.12, shade=(0.8, 1.0), worn=0.5):
        """A flat bar of iron (or a belt) along game points, lying on them with its back, flat to the normals ups there."""
        path, tile = [V(p) for p in path], mat["tile"]
        rows, along = [], [0.0]
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            up = V(ups[i]).normalized()
            side = d.cross(up).normalized()
            up = side.cross(d).normalized()
            a = w / 2
            rows.append([tuple(p + side * x + up * y) for x, y in ((-a, 0), (a, 0), (a, h - bevel), (a - bevel, h), (-a + bevel, h), (-a, h - bevel))])
            if i:
                along.append(along[-1] + (p - path[i - 1]).length)
        bm = bmesh.new()
        layer = bm.loops.layers.float_vector.new("uv_own")
        verts = [[bm.verts.new(B(p)) for p in row] for row in rows]
        marks, across = [], (0.0, w, w + h, w + h + bevel, 2 * w + h, 2 * w + h + bevel, 2 * w + 2 * h)
        for j in range(len(rows) - 1):
            for i in range(6):
                f = bm.faces.new((verts[j][i], verts[j][(i + 1) % 6], verts[j + 1][(i + 1) % 6], verts[j + 1][i]))
                f.smooth = True
                marks.append(i in (2, 4))
                for loop, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    loop[layer] = V((along[v] / tile, across[u] / tile, 1.0))
        for row in (verts[0], verts[-1]):
            marks.append(False)
            for loop in bm.faces.new(row).loops:
                loop[layer] = V((0, 0, 0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        return self.put(mesh_object(name, bm, mat), shade, True, marks, worn)


def worn_coat(ob, coat):
    """The dirt function coat for export_tiled with ob's own light (Smith's "wear") on top of it."""
    attr = ob.data.attributes.get("wear")
    if attr is None:
        return coat
    key = lambda x, y, z: (round(x, 3), round(y, 3), round(z, 3))      # noqa: E731
    light = {}
    for v, a in zip(ob.data.vertices, attr.data):
        if a.value > 0:
            light[key(-v.co.x, v.co.z, v.co.y)] = a.value

    def both(p, name):
        k = light.get(key(*p), 1.0)
        c = coat(p, name)
        return tuple(x * k for x in c) if isinstance(c, tuple) else (c * k,) * 3
    return both
