"""The Shell's hull: a great turtle's carapace turned on its back, long and narrow, as one closed skin of our own making, and the texture of its
horn. Everything takes and gives game points (units of 10 cm; x across, y up, z forward).

The skin is made of columns: each starts on the backbone, runs out over the smooth inside and up to the thin lip, over it and down outside
and back under the keel. A place on it is (s, l): s the way round the lip (0 the bow's tip, HALF the middle of the stern, the port side first, then
the starboard one back), l the way down from the lip along the column, on the inside or the outside. The columns lean forward as the stem does,
and with them the seams of the horn's plates: a row of small ones that overlap along the lip, one of big ones under it and one across the keel, each a low
hill with the rings it grew by (the texture's). What is fixed to the shell asks it for a place (lip, wall, inner_y, outer_x) instead of guessing.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from common.blendkit import B, TEX_DIR, mesh_object
from vehicles.shell.poles import catmull

# The lip on the port side, from the bow's tip to the middle of the stern: z, half the width there, its height. A long rising bow, a waist, a
# collar round the riders, two lobes at the stern and between them the gap the neck came out of, where the motor's poles lie.
PLAN = ((31.4, 0.0, 9.1), (30.6, 0.62, 8.85), (28.6, 1.72, 8.05), (25.2, 3.2, 6.95), (20.5, 4.85, 5.85), (14.5, 6.4, 4.95), (7.5, 7.6, 4.3),
        (0.5, 8.3, 4.05), (-6.0, 8.6, 4.45), (-12.0, 8.5, 5.0), (-17.0, 8.0, 4.85), (-21.0, 7.0, 4.45), (-23.9, 5.8, 4.15), (-25.1, 4.75, 3.75), (-24.7, 3.85, 3.0),
        (-23.6, 3.2, 2.25), (-22.8, 1.8, 1.95), (-22.6, 0.0, 1.9))
# The backbone's ends (z), the floor over it, the keel under it, how far forward of its root a column meets the lip.
FORE, AFT, FLOOR, KEEL, LEAN = 16.0, -13.5, -0.5, -3.0, 4.0
# How many small plates one side of the lip has; half as many big ones lie under them.
SMALL = 12
LIP = 0.16
# A column inside, from the backbone to the lip: how far out (share of the way) and how high (share of the rise), amidships, at the bow, at the stern.
MID = ((0, 0), (0.28, 0), (0.50, 0.012), (0.665, 0.09), (0.79, 0.255), (0.885, 0.50), (0.95, 0.765), (1, 1))
BOW = ((0, 0), (0.20, 0.05), (0.38, 0.155), (0.55, 0.305), (0.70, 0.475), (0.83, 0.655), (0.93, 0.835), (1, 1))
STERN = ((0, 0), (0.30, 0), (0.55, 0.03), (0.72, 0.13), (0.84, 0.32), (0.92, 0.56), (0.965, 0.79), (1, 1))
# Where its rows lie: inside as shares of its length from the lip, outside on the small plate (shares of its height) and on the big one (of the rest).
INSIDE = (1.0, 0.87, 0.74, 0.61, 0.49, 0.38, 0.28, 0.19, 0.11, 0.05, 0.0)
PLATE, UNDER = (0.0, 0.3, 0.7, 1.0), (0.0, 0.045, 0.10, 0.155, 0.205, 0.25, 0.295, 0.36, 0.43, 0.50, 0.57, 0.72, 0.87, 1.0)
# Under the small plates: the ridge from bow to stern, and the seam under water between the big plates and those along the keel.
RIDGE, SEAM = 0.25, 0.50
# The horn's texture: four big plates two by two (each 512 by 320 pixels of its 1024 square), four small ones in a row under them (256 by 160) and the
# pale inside in a band round the rest. The oldest spot of each plate, round which its rings lie.
HORN = "shell_horn.png"
BIG = ((0.66, 0.46), (0.58, 0.50), (0.72, 0.49), (0.62, 0.53))
LITTLE = ((0.80, 0.93), (0.86, 0.90), (0.74, 0.95), (0.82, 0.86))


def _ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _mix(a, b, t):
    return a + (b - a) * t


def grown(u, v, at, corner=0.56, most=max):
    """How far out from a plate's oldest spot (u, v) lies: 0 there, 1 along its edges. The rings run straight along the edges, their corners cut."""
    gx, gy = most((u - at[0]) / (1 - at[0]), (at[0] - u) / at[0]), most((v - at[1]) / (1 - at[1]), (at[1] - v) / at[1])
    return most(most(gx, gy), corner * (gx + gy))


def n3(x, y, z, size):
    return noise.noise(Vector((x / size, y / size, z / size)))


class Shell:
    def __init__(self, seed=7):
        pts = [Vector((x, h, z)) for z, x, h in PLAN]
        line = [catmull(pts, i / 40) for i in range(40 * (len(pts) - 1) + 1)]
        acc = [0.0]
        for a, b in zip(line, line[1:]):
            acc.append(acc[-1] + (b - a).length)
        self.half = acc[-1]
        self._s, self._x, self._h, self._z = (np.array(v) for v in (acc, [max(0.0, p.x) for p in line], [p.y for p in line], [p.z for p in line]))
        rng = random.Random(seed)
        w = self.half / SMALL
        # A small plate lies over the bow's tip and one over the stern's middle; the big ones' seams run under the small ones' middles.
        self.small = [(k + 0.5 + (rng.uniform(-0.13, 0.13) if 0 < k < SMALL - 1 else 0)) * w for k in range(SMALL)]
        self.big = [(2 * j + 1 + rng.uniform(-0.16, 0.16)) * w for j in range(SMALL // 2)]
        self.mood = [rng.uniform(-1, 1) for _ in range(4 * SMALL)]
        # Which of the texture's plates each one has, never the same as its neighbour.
        self.cells = [0]
        while len(self.cells) < 4 * SMALL:
            self.cells.append((self.cells[-1] + rng.randrange(1, 4)) % 4)
        # Both sides have their columns at the same places, so that they meet on the backbone.
        cols = [0.0, self.half]
        for q in self.small:
            cols += [q - 0.05, q + 0.05]
        for q in self.big:
            cols += [q + d for d in (-1.25, -0.45, -0.05, 0.05, 0.45, 1.25)]
        cols = sorted(c for c in cols if 0 <= c <= self.half)
        out = [cols[0]]
        for c in cols[1:]:
            if c - out[-1] > 0.085:
                out.append(c)
        full = [out[0]]
        for a, b in zip(out, out[1:]):
            n = max(1, round((b - a) / 1.25))
            full += [a + (b - a) * i / n for i in range(1, n + 1)]
        full[-1] = self.half
        self.cols = full + [2 * self.half - c for c in full[-2:0:-1]]
        self._cache = {}

    # --- the smooth form -------------------------------------------------------------------------------------------------------------------

    def rim(self, s, uneven=True):
        """The lip's place at s."""
        s %= 2 * self.half
        side, q = (1, s) if s <= self.half else (-1, 2 * self.half - s)
        x, h, z = (float(np.interp(q, self._s, v)) for v in (self._x, self._h, self._z))
        x *= side
        if uneven:
            k = min(1.0, q / 6, (self.half - q) / 6)
            x *= 1 + 0.030 * k * n3(x + 40, 0, z, 9.0)
            h += k * (0.26 * n3(x, 3, z, 7.0) + 0.10 * n3(x, 8, z, 2.6))
        return Vector((x, h, z))

    def root(self, s):
        """Where the column at s starts on the backbone, inside."""
        z = self.rim(s, False).z - LEAN
        z = FORE - _soft(FORE - z)
        z = AFT + _soft(z - AFT)
        return Vector((0, FLOOR + 0.35 * _ease((z - 9) / 7), z))

    def column(self, s):
        """The inside at s as points a little apart from the lip down to the backbone: (way down from the lip, point, outward normal), and the way
        out."""
        key = round(s % (2 * self.half), 5)
        if key in self._cache:
            return self._cache[key]
        r, root = self.rim(s), self.root(s)
        out = Vector((r.x, 0, r.z - root.z))
        d = out.length
        out /= d
        bow, aft = _ease((r.z - 17) / 10), _ease((-20.5 - r.z) / 2.0)
        ctrl = []
        for m, b, a in zip(MID, BOW, STERN):
            q, y = (_mix(_mix(m[k], b[k], bow), a[k], aft) for k in (0, 1))
            ctrl.append(Vector((q * d, root.y + y * (r.y - root.y), 0)))
        flat = [catmull(ctrl, (len(ctrl) - 1) * (1 - i / 48)) for i in range(49)]
        way, rows = 0.0, []
        for i, p in enumerate(flat):
            if i:
                way += (p - flat[i - 1]).length
            t = (flat[max(i - 1, 0)] - flat[min(i + 1, 48)]).normalized()
            rows.append((way, root + out * p.x + Vector((0, p.y - root.y, 0)), out * t.y + Vector((0, -t.x, 0)), out * t.x + Vector((0, t.y, 0))))
        self._cache[key] = (np.array([w for w, *_ in rows]), rows, out)
        return self._cache[key]

    def inner(self, s, l):
        """The inside l down from the lip at s: the point, the normal through the skin to the outside, the way up to the lip."""
        ways, rows, _ = self.column(s)
        l = max(0.0, min(l, ways[-1]))
        i = min(int(np.searchsorted(ways, l, "right")) - 1, len(rows) - 2)
        t = (l - ways[i]) / (ways[i + 1] - ways[i])
        a, b = rows[i], rows[i + 1]
        return a[1].lerp(b[1], t), a[2].lerp(b[2], t).normalized(), a[3].lerp(b[3], t).normalized()

    def length(self, s):
        return float(self.column(s)[0][-1])

    def small_height(self, s):
        """How high the small plate is at s: its lower edge is a bow."""
        r = self.rim(s, False)
        high = _mix(_mix(1.95, 2.55, _ease((r.z - 8) / 18)), 1.2, _ease((3.6 - r.y) / 1.5))
        return high * (1 + 0.15 * math.sin(math.pi * self._aft(s, False)))

    def thick(self, s, l):
        """The skin's thickness without its plates' relief."""
        m, long = self.small_height(s), self.length(s)
        root = self.root(s)
        bow = _ease((self.rim(s, False).z - 20) / 9)
        keel = root.y - (KEEL + 0.55 * _ease((root.z - 8) / 9))
        body = LIP + _mix(0.42, 0.55, bow) * min(1.0, l / m)
        return body + (keel - 0.58) * max(0.0, (l - m) / (long - m)) ** _mix(1.5, 1.75, bow) if l > m else body

    # --- the plates ------------------------------------------------------------------------------------------------------------------------

    def _plate(self, s, big):
        """The plate at s: its number, how far through it (0 its fore end, 1 its aft one), its length and how far its nearest seam is."""
        full, seams = 2 * self.half, self.big if big else self.small
        port = s <= self.half
        q = s if port else full - s
        k = sum(1 for v in seams if v <= q)
        if k == 0:                              # over the bow's tip: from its middle aft on either side
            a, b = 0.0, seams[0]
            t = (q - a) / (b - a)
            return 0, 0.5 + (0.5 if port else -0.5) * t, 2 * b, b - q
        if k == len(seams):                     # over the stern's middle
            a, b = seams[-1], self.half
            t = (q - a) / (b - a)
            return k, 0.5 * t if port else 1 - 0.5 * t, 2 * (b - a), q - a
        a, b = seams[k - 1], seams[k]
        return k + (0 if port else len(seams)), (q - a) / (b - a), b - a, min(q - a, b - q)

    def _aft(self, s, big):
        """How far aft through its plate s lies (0 its fore end): what its overlap goes by, the same on both sides."""
        seams = self.big if big else self.small
        q = min(s, 2 * self.half - s)
        k = sum(1 for v in seams if v <= q)
        a, b = seams[k - 1] if k else -seams[0], seams[k] if k < len(seams) else 2 * self.half - seams[-1]
        return (q - a) / (b - a)

    def _cell(self, k, t, big):
        """The texture's plate for plate k and where t lies on it: those over the bow's tip and the stern's middle are the same to either side."""
        c = self.cells[k + (2 * SMALL if big else 0)]
        if k in (0, len(self.big if big else self.small)):
            a = (BIG if big else LITTLE)[c][0]
            t = a + (1 - a) * abs(2 * t - 1)
        return c, max(0.0, min(1.0, t))

    def _big(self, k, t, q):
        """The same for a big plate and the way down it: one ends at the seam, the one under it lies across the keel."""
        c, t = self._cell(k, t, True)
        if q <= SEAM:
            return c, t, q / SEAM
        c = (c + 1) % 4
        return c, t, BIG[c][1] * (q - SEAM) / (1 - SEAM)

    def skin(self, s, l, outside):
        """The skin at (s, l) with its relief: the point and its shade (a factor each of red, green and blue)."""
        p, n, up = self.inner(s, l)
        m, long = self.small_height(s), self.length(s)
        k, t, wide, far = self._plate(s, False)
        aft = self._aft(s, False)
        mood = self.mood[k]
        # The small plates' aft ends stand out over the next one's fore end, at the lip too: a row of blunt teeth.
        lift = up * (0.50 * (1 - (1 - aft) ** 2.2 - 0.6 - 0.25 * _ease((aft - 0.86) / 0.14)) + 0.09 * mood) * _ease(1 - l / 1.3)
        if not outside:
            return self._inside(p, n, s, l, lift)
        th = self.thick(s, l)
        if l <= m + 1e-6:
            q = l / m
            c, tt = self._cell(k, t, False)
            knob = 1 - min(1.0, grown(tt, q, LITTLE[c]))
            d = th + 0.03 + 0.12 * q + 0.20 * aft ** 1.2 * _ease(0.15 + q) + 0.32 * knob + 0.05 * n3(p.x + 9, p.y, p.z, 2.3)
            shade = 0.94 + 0.09 * mood + 0.08 * (aft - 0.5) - 0.16 * _ease((0.07 - aft) / 0.07)
            # Rubbed pale along the lip.
            shade += 0.15 * _ease(1 - l / 0.55) * (0.6 + 0.8 * n3(p.x, 5, p.z, 3.0))
            return p + n * d + lift, _tone(shade, 0.2)
        return self.under(s, (l - m) / (long - m))

    def under(self, s, q):
        """The big plates at s, q of the way from the small ones down to the keel."""
        m, long = self.small_height(s), self.length(s)
        l = m + (long - m) * q
        p, n, _ = self.inner(s, l)
        if q >= 1:
            root = self.root(s)
            return Vector((0, root.y - self.thick(s, long), root.z)), (0.5, 0.5, 0.5)
        k, t, wide, far = self._plate(s, True)
        aft, mood = self._aft(s, True), self.mood[2 * SMALL + k]
        fade = _ease((0.95 - q) / 0.3)
        # Each plate is a low hill round its oldest spot, a furrow between it and the next.
        c, tt, v = self._big(k, t, q)
        hill = min(1.0, (1 - min(1.0, grown(tt, v, BIG[c]))) / 0.74) ** 0.85 * (1 if q < SEAM else 0.4)
        d = self.thick(s, l) - 0.12 + fade * (0.80 * hill + 0.10 * aft - 0.24 * math.exp(-(far / 0.28) ** 2) - 0.14 * math.exp(-((q - SEAM) / 0.03) ** 2))
        d += 0.10 * fade * n3(p.x, p.y, p.z + 7, 4.5)
        # A ridge runs over the hills from end to end and turns the spray down, just over the water.
        ridge = math.exp(-((q - RIDGE) / 0.045) ** 2)
        d += (0.30 + 0.14 * hill) * ridge
        shade = 0.92 + 0.12 * mood + 0.24 * ridge + 0.08 * hill - 0.34 * math.exp(-(far / 0.24) ** 2) * fade
        shade -= 0.26 * math.exp(-(q / 0.05) ** 2) + 0.25 * math.exp(-((q - SEAM) / 0.03) ** 2)
        p = p + n * d
        # The water's mark: dark and wet at the bottom, a rim of dried salt over it.
        y = p.y + 0.35 * n3(p.x, 0, p.z, 3.0)
        shade += 0.18 * math.exp(-((y + 0.75) / 0.30) ** 2)
        if y < -1.05:
            shade *= 0.72
        return p, _tone(shade, 0.0)

    def _inside(self, p, n, s, l, lift):
        """The pale inside: smooth, the beast's ribs a low ridge under every seam of the big plates, the horn's edge dark along the lip."""
        _, _, _, far = self._plate(s, True)
        long = self.length(s)
        run = _ease((l - 1.3) / 1.6) * _ease((long - l) / 1.5)
        # They end where the floor's poles lie.
        rib = math.exp(-(far / 0.46) ** 2) * run * _ease((p.y - 0.1) / 1.0)
        blot = n3(p.x, 7, p.z, 5.5), n3(p.x + 9, 2, p.z, 1.9), n3(p.x, p.y + 3, p.z, 9.0)
        d = 0.05 * n3(p.x, 0, p.z, 5.0) + 0.42 * rib
        shade = 0.95 + 0.12 * blot[0] + 0.07 * blot[1] + 0.10 * rib - 0.25 * math.exp(-((far - 0.95) / 0.45) ** 2) * run
        # What the bilge left: a brown bottom, a dried line over it.
        y = p.y + 0.5 * blot[0] + 0.25 * blot[1]
        mud = _ease((0.55 - y) / 0.7)
        shade = shade * (1 - 0.40 * mud) + 0.06 * math.exp(-((y - 0.8) / 0.18) ** 2)
        c = [shade * v for v in (1.0, 1 - 0.05 * mud, 1 - 0.13 * mud)]
        horn = _ease((1.25 + 0.9 * n3(p.x, 11, p.z, 2.4) - l) / 0.5)
        c = [_mix(v, w, horn) for v, w in zip(c, (0.62, 0.56, 0.50))] if l > 0.7 else list(_tone(0.92 + 0.2 * _ease(1 - l / 0.4), 0.3))
        return p - n * d + lift, tuple(c)

    # --- places for what is fixed to it ----------------------------------------------------------------------------------------------------

    def s_at(self, z, side=1):
        """Where the lip passes z on side (1 port, -1 starboard), ahead of the stern's lobes."""
        i = next(i for i, v in enumerate(self._z) if v <= z)
        q = float(self._s[i])
        return q if side > 0 else 2 * self.half - q

    def lip(self, s):
        """The lip's top as built at s."""
        p, _ = self.skin(s, 0.0, False)
        q, _ = self.skin(s, 0.0, True)
        return p.lerp(q, 0.5)

    def wall(self, s, l, outside=False, lift=0.0):
        """A place on the skin as built, lift out from it, and the way out from the skin there."""
        p, _ = self.skin(s, l, outside)
        n = self.inner(s, l)[1] * (1 if outside else -1)
        return p + n * lift, n

    def inner_y(self, x, z):
        """The inside's height at (x, z)."""
        hit = self.bvh.ray_cast(Vector((x, 14, z)), Vector((0, -1, 0)), 20)[0]
        return hit.y if hit is not None else FLOOR

    def inner_x(self, y, z, side):
        """How far out the inside stands at (y, z) on side."""
        hit = self.bvh.ray_cast(Vector((0, y, z)), Vector((side, 0, 0)), 20)[0]
        return hit.x if hit is not None else side * 8

    def outer_x(self, y, z, side):
        """How far out the outside stands at (y, z) on side, seen from abeam."""
        hit = self.bvh.ray_cast(Vector((side * 20, y, z)), Vector((-side, 0, 0)), 20)[0]
        return hit.x if hit is not None else side * 8

    # --- the skin --------------------------------------------------------------------------------------------------------------------------

    def build(self, name, horn, pearl):
        """The closed skin: horn outside and along the lip, the pale inside."""
        cols, half = self.cols, self.half
        rows = [("in", q) for q in INSIDE] + [("small", q) for q in PLATE] + [("big", q) for q in UNDER]
        pos, col = [], []
        for kind, q in rows:
            pr, cr = [], []
            for s in cols:
                if kind == "in":
                    p, c = self.skin(s, q * self.length(s), False)
                    if q == 1.0:
                        p = self.root(s)
                elif kind == "small":
                    p, c = self.skin(s, q * self.small_height(s), True)
                else:
                    p, c = self.under(s, q)
                pr.append(p)
                cr.append(c)
            pos.append(pr)
            col.append(cr)
        n, cn = len(rows), len(cols)
        bm = bmesh.new()
        layer = bm.loops.layers.float_vector.new("uv_own")
        verts = [[bm.verts.new(B(p)) for p in row] for row in pos]
        for j in range(n - 1):
            (ka, qa), (kb, qb) = rows[j], rows[j + 1]
            for i in range(cn):
                h = (i + 1) % cn
                f = bm.faces.new((verts[j][i], verts[j][h], verts[j + 1][h], verts[j + 1][i]))
                f.smooth = True
                band = kb == "in" and qa <= 0.111 or kb == "small"
                f.material_index = 0 if band or kb == "big" else 1
                sa, sb = cols[i], cols[h] if h else 2 * half
                mid = (sa + sb) / 2
                for loop, (jj, s) in zip(f.loops, ((j, sa), (j, sb), (j + 1, sb), (j + 1, sa))):
                    kind, q = rows[jj]
                    if band:
                        num, t0, wide, _ = self._plate(mid, False)
                        t = t0 + (s - mid) / wide
                        v = min(1.0, q * self.length(mid) / self.small_height(mid)) if kind == "in" else q
                        uv = on_little(*self._cell(num, t, False), v)
                    elif kb == "big":
                        num, t0, wide, _ = self._plate(mid, True)
                        t = t0 + (s - mid) / wide
                        low = q > SEAM or qa == SEAM
                        uv = on_big(*self._big(num, t, 0.0 if kind == "small" else q + (1e-6 if low else 0)))
                    else:
                        uv = on_inside(s, half, q)
                    loop[layer] = Vector((*uv, 1.0))
        bmesh.ops.remove_doubles(bm, verts=[v for j in (0, n - 1) for v in verts[j]], dist=1e-3)
        bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = mesh_object(name, bm, horn)
        ob.data.materials.append(pearl)
        self.points, self.colours = [p for row in pos for p in row], [c for row in col for c in row]
        polys = [(j * cn + i, j * cn + (i + 1) % cn, (j + 1) * cn + (i + 1) % cn, (j + 1) * cn + i) for j in range(n - 1) for i in range(cn)]
        self.bvh = BVHTree.FromPolygons([tuple(p) for p in self.points], polys)
        self.tree = KDTree(len(self.points))
        for i, p in enumerate(self.points):
            self.tree.insert(p, i)
        self.tree.balance()
        return ob

    def colour(self, p):
        return self.colours[self.tree.find(Vector(p))[1]]


def _soft(x, r=1.5):
    """x, but not under 0, rounded over r."""
    return x if x > r else 0.0 if x < -r else (x + r) ** 2 / (4 * r)


def _tone(shade, warm):
    """A shade of the horn: warmer where it is worn."""
    f = max(0.25, shade)
    return f, f * (0.985 - 0.01 * warm), f * (0.955 - 0.03 * warm)


# --- the horn's texture ----------------------------------------------------------------------------------------------------------------------

def texture():
    """shell_horn.png, made in art/textures when it isn't there. An own one, since the rings have to follow each plate's edges: brown round the oldest
    spot and grey toward the edge, a dark groove and a worn crest a ring (one plate of each size is worn nearly plain), streaks from the middle out,
    pits. Its relief comes from its light and shade (blendkit makes the normal map)."""
    path = os.path.join(TEX_DIR, HORN)
    if not TEX_DIR or os.path.exists(path):
        return
    rng = np.random.default_rng(12)

    def field(w, h, nx, ny, round_=False):
        """Slow noise from -1 to 1 with nx by ny swells; round_: its right edge goes on at its left one."""
        g = rng.uniform(-1, 1, (ny + 2, nx + 2))
        if round_:
            g[:, nx:] = g[:, :2]
        x, y = np.linspace(0, nx, w, endpoint=False), np.linspace(0, ny, h, endpoint=False)
        i, j = x.astype(int), y.astype(int)
        fx, fy = ((v * v * (3 - 2 * v)) for v in (x - i, y - j))
        a = g[np.ix_(j, i)] * (1 - fx) + g[np.ix_(j, i + 1)] * fx
        b = g[np.ix_(j + 1, i)] * (1 - fx) + g[np.ix_(j + 1, i + 1)] * fx
        return a * (1 - fy)[:, None] + b * fy[:, None]

    def dents(rgb, count, sizes, deep, spots=None):
        h, w, _ = rgb.shape
        for _ in range(count):
            x, y = spots() if spots else (rng.uniform(0, w), rng.uniform(0, h))
            q, flat = sizes[0] + (sizes[1] - sizes[0]) * rng.uniform() ** 3, rng.uniform(0.55, 1.0)
            reach = int(3 * q) + 2
            yy, xx = np.mgrid[max(0, int(y) - reach):min(h, int(y) + reach), max(0, int(x) - reach):min(w, int(x) + reach)]
            if yy.size:
                e = np.exp(-(((xx - x) / q) ** 2 + ((yy - y) / (flat * q)) ** 2) ** 1.5)
                rim = np.exp(-(((xx - x) / q) ** 2 + ((yy - y - 1.1 * q) / (flat * q)) ** 2))
                rgb[yy, xx] *= (1 - deep * e + 0.35 * deep * rim)[..., None]

    def scratches(rgb, count, long, slant, tone, mix):
        h, w, _ = rgb.shape
        for _ in range(count):
            x, y, a, far = rng.uniform(0, w), rng.uniform(0, h), rng.normal(0, slant), rng.uniform(*long)
            t = np.arange(0, far, 0.5)
            i, j = (y + t * math.sin(a) + 1.5 * np.sin(t / 37)).astype(int), (x + t * math.cos(a)).astype(int)
            ok = (i >= 0) & (i < h - 1) & (j >= 0) & (j < w)
            rgb[i[ok], j[ok]] = rgb[i[ok], j[ok]] * (1 - mix) + tone * mix
            rgb[i[ok] + 1, j[ok]] *= 1 - 0.3 * mix

    brown, grey, pale = np.array((0.168, 0.126, 0.098)), np.array((0.246, 0.219, 0.189)), np.array((0.400, 0.352, 0.292))

    def plate(w, h, at, rings, core, lip, strong):
        big = h > 200
        u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
        r = grown(u + 0.011 * field(w, h, 4, 3) + 0.0035 * field(w, h, 22, 14), v + 0.017 * field(w, h, 4, 3) + 0.006 * field(w, h, 22, 14), at, most=np.maximum)
        r = np.clip(r, 0, 1.15)
        # The rings get narrower outward: the beast grew ever less.
        steps = np.cumsum(rng.uniform(0.6, 1.4, rings) * np.linspace(1.3, 0.7, rings))
        edge = np.concatenate([[-0.2, core], core + (1 - core) * steps / steps[-1], [1.4]])
        k = np.clip(np.searchsorted(edge, r, "right") - 1, 0, rings + 1)
        px = (0.5 if big else 0.8) * h
        width = (edge[k + 1] - edge[k]) * px
        into, left = (r - edge[k]) * px, (edge[k + 1] - r) * px
        # Brown inside, grey where it weathers; brown streaks run out from the middle over the rings.
        turn = np.arctan2((v - at[1]) * h, (u - at[0]) * w)
        rays = np.zeros((h, w))
        for a in np.linspace(-math.pi, math.pi, 13)[:-1] + rng.uniform(-0.19, 0.19, 12):
            d = np.abs((turn - a + 0.06 * field(w, h, 5, 4) + 0.03 * field(w, h, 19, 14) + math.pi) % math.tau - math.pi)
            rays = np.maximum(rays, rng.uniform(0.45, 1.0) * np.exp(-(d / rng.uniform(0.05, 0.13)) ** 4))
        rays *= np.clip((r - 0.8 * core) / 0.15, 0, 1) * np.clip(0.80 + 0.7 * field(w, h, 9, 7), 0, 1)
        age = np.clip(1.25 * r - 0.12 + 0.34 * field(w, h, 4, 3) + 0.12 * field(w, h, 15, 10), 0, 1) * (1 - 0.95 * rays)
        rgb = brown * (1 - age[..., None]) + grey * age[..., None]
        light = (1 + strong * rng.uniform(-0.10, 0.10, rings + 2)[k]) * (1 - 0.30 * rays)
        light *= 1 + 0.10 * field(w, h, 6, 4) + 0.06 * field(w, h, w // 9, h // 9) + 0.045 * rng.uniform(-1, 1, (h, w))
        light *= 1 + 0.13 * field(w, h, w // 22, h // 22) + 0.09 * field(w, h, w // 6, h // 6)
        # Each ring rises to its crest and falls into the next one's groove.
        light *= 1 + 0.14 * strong * (np.clip(into / np.maximum(width, 1), 0, 1) - 0.5)
        deep = np.clip(0.75 + 0.6 * field(w, h, 7, 5), 0.25, 1)
        light *= 1 - 0.31 * strong * deep * np.exp(-(into / 1.7) ** 2) * (k > 0)
        worn = np.clip(0.36 + 0.9 * field(w, h, 5, 4) + 0.45 * field(w, h, 27, 19), 0, 1)
        crest = 0.44 * strong * worn * np.exp(-((left - 3.0) / 2.2) ** 2) * (k > 0) * (k <= rings)
        # Bare patches where it was dragged over stones.
        bald = np.clip((field(w, h, 4, 3) + 0.6 * field(w, h, 19, 13) + 0.3 * field(w, h, 60, 40) - 0.62) / 0.5, 0, 1) * 0.34
        if lip:
            bald = np.maximum(bald, np.clip(1 - v / (0.13 + 0.07 * field(w, h, 9, 2)), 0, 1) * 0.50)
        part = np.clip(crest + bald, 0, 0.9)[..., None]
        rgb = rgb * light[..., None] * (1 - part) + pale * (0.45 + 0.55 * light[..., None]) * part
        dents(rgb, 700 if big else 170, (0.8, 3.6), 0.40)
        dents(rgb, 170 if big else 0, (1.2, 5.2), 0.45, lambda: (w * (at[0] + rng.normal(0, 0.12)), h * (at[1] + rng.normal(0, 0.13))))
        scratches(rgb, 9 if big else 3, (40, 190), 0.10, pale, 0.42)
        rgb *= (1 - 0.40 * np.clip((r - 0.97) / 0.06, 0, 1))[..., None]
        return rgb

    def inside(w, h):
        """Smooth and pale: faint lines along the lip and out across them, stains that ran down from it, scuffs of feet and loads."""
        v = np.linspace(0, 1, h)[:, None]
        base = np.array((0.665, 0.632, 0.580)) + np.array((0.012, -0.004, -0.020)) * (field(w, h, 7, 3, True) + 0.6 * field(w, h, 16, 5, True))[..., None]
        light = 1 + 0.045 * field(w, h, 9, 3, True) + 0.030 * field(w, h, 31, 7, True) + 0.018 * field(w, h, 150, 40, True) + 0.012 * rng.uniform(-1, 1, (h, w))
        along = v * 34 + 0.9 * field(w, h, 5, 2, True)
        line = np.exp(-((along % 5.3 - 2) / 0.16) ** 2) * np.clip(field(w, h, 11, 4, True) + 0.4, 0, 1)
        light = light * (1 + 0.020 * np.interp(along, np.arange(40), rng.uniform(-1, 1, 40)) - 0.050 * line)
        light = light * (1 + 0.016 * np.tile(np.interp(np.arange(w), np.linspace(0, w, 171), np.r_[(q := rng.uniform(-1, 1, 170)), q[0]]), (h, 1)))
        stain = np.zeros((h, w))
        for x in np.linspace(0, w, 15)[:-1] + rng.uniform(-24, 24, 14):
            wide, far = rng.uniform(5, 19), rng.uniform(0.2, 0.75)
            d = np.abs((np.arange(w)[None, :] - x - 7 * np.sin(v * 5 + x) + w / 2) % w - w / 2)
            stain = np.maximum(stain, rng.uniform(0.25, 0.75) * np.exp(-(d / (wide * (1 - 0.45 * v))) ** 2) * np.clip(1 - v / far, 0, 1) ** 0.7)
        stain *= np.clip(0.7 + 0.7 * field(w, h, 40, 9, True), 0, 1)
        rgb = base * light[..., None] * (1 - stain[..., None] * np.array((0.26, 0.32, 0.39)))
        dents(rgb, 150, (0.7, 2.4), 0.30)
        scratches(rgb, 26, (30, 150), 0.12, np.array((0.42, 0.385, 0.34)), 0.38)
        return rgb

    img = np.zeros((1024, 1024, 3))
    for c, at in enumerate(BIG):
        y, x = 320 * (c // 2), 512 * (c % 2)
        img[y:y + 320, x:x + 512] = plate(512, 320, at, (7, 6, 7, 6)[c], (0.27, 0.32, 0.25, 0.29)[c], False, (1, 0.8, 1, 0.25)[c])
    for c, at in enumerate(LITTLE):
        img[640:800, 256 * c:256 * c + 256] = plate(256, 160, at, (5, 4, 5, 4)[c], 0.20, True, (1, 0.25, 0.8, 1)[c])
    img[800:] = inside(1024, 224)
    image = bpy.data.images.new("shell_horn", 1024, 1024, alpha=True)
    image.pixels.foreach_set(np.concatenate([np.clip(img, 0, 1), np.ones((1024, 1024, 1))], 2)[::-1].astype(np.float32).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)


def on_big(c, t, v):
    return (512 * (c % 2) + 3 + 506 * t) / 1024, (320 * (c // 2) + 3 + 314 * v) / 1024


def on_little(c, t, v):
    return (256 * c + 3 + 250 * t) / 1024, (643 + 154 * v) / 1024


def on_inside(s, half, v):
    return 3 * s / half, (804 + 216 * v) / 1024
