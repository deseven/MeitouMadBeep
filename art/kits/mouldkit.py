"""What the builders' kits are all made with: where a part sits (Frame), the mould its faces are laid in (Mould), and paths bent and followed by rings.

A kit takes the Mould over with a chance of its own (rng), so that one used beside another changes nothing of it, and adds what its builders have besides: rivets,
flanges, castings. Units are the game's (10 to a metre, x across with +x the left, y up, z forward).
"""
import math

import bpy
from mathutils import Matrix, Vector

from common.blendkit import B

V = Vector

# --- frames --------------------------------------------------------------------------------------------------------------------------------
DIRS = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def _dir(d):
    """A direction, given by name or as a vector, as a vector one long."""
    return V(DIRS[d]) if isinstance(d, str) else V(d).normalized()


class Frame:
    """Where a flat part sits: the middle of its back, the way it faces (out) and its up, as game vectors or "+x", "-z" and so on; up defaults to
    y, for a part that faces up or down to z. across is to the right as seen from outside."""

    def __init__(self, at, out="+z", up=None):
        self.at, self.out = V(at), _dir(out)
        up = _dir(up) if up is not None else V((0, 1, 0)) if abs(self.out.y) < 0.9 else V((0, 0, 1))
        self.across = up.cross(self.out).normalized()
        self.up = self.out.cross(self.across).normalized()

    def p(self, u, v, w=0.0):
        """The game point u across, v up and w out from the middle."""
        return self.at + self.across * u + self.up * v + self.out * w

    def moved(self, u=0.0, v=0.0, w=0.0):
        return Frame(self.p(u, v, w), self.out, self.up)


def rrect(w, h, r=None, steps=2, corner=0.25):
    """A rounded rectangle: 4 * (steps + 1) points, counter-clockwise; steps 0: a square-cornered one. r: its corners' radius, by default the share corner of its
    smaller side."""
    if steps == 0:
        return [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    r = min(w, h) * corner if r is None else max(0.0, min(r, w / 2, h / 2))
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


# --- tones ---------------------------------------------------------------------------------------------------------------------------------

def _mul(a, b):
    """Two tones multiplied, each a number or three."""
    a, b = (a if isinstance(a, tuple) else (a, a, a)), (b if isinstance(b, tuple) else (b, b, b))
    return tuple(x * y for x, y in zip(a, b))


def _mix(a, b, t):
    """From tone a to tone b by t."""
    a, b = (a if isinstance(a, tuple) else (a, a, a)), (b if isinstance(b, tuple) else (b, b, b))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


# --- the mould -----------------------------------------------------------------------------------------------------------------------------

class Mould:
    """One part in the making: faces with their materials, texture places and tones (a factor on the colour, 1 the material's own)."""
    rng = None                  # the kit's own chance
    corner = 0.25               # a rounded rectangle's corner, as a share of its smaller side

    def __init__(self, name):
        self.name, self.points, self.index, self.faces, self.piece, self.soot, self.oil = name, [], {}, [], 0, [], []
        self.shift = (0.0, 0.0)

    def new(self):
        self.piece += 1
        self.shift = (self.rng.random(), self.rng.random())
        return self

    def _vertex(self, p):
        key = (self.piece, round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if key not in self.index:
            self.index[key] = len(self.points)
            self.points.append(V(p))
        return self.index[key]

    def face(self, points, mat, uvs=None, tones=1.0, out=None):
        """A face of game points, counter-clockwise from outside (or towards out); tones: one for all, or a list with one a corner."""
        points = [V(p) for p in points]
        tones = list(tones) if isinstance(tones, list) else [tones] * len(points)
        if out is not None:
            n = sum((points[i].cross(points[(i + 1) % len(points)]) for i in range(len(points))), V((0, 0, 0)))
            if n.dot(V(out)) < 0:
                points, uvs, tones = points[::-1], uvs[::-1] if uvs else None, tones[::-1]
        ids = [self._vertex(p) for p in points]
        keep = [i for i in range(len(ids)) if ids[i] != ids[i - 1]]
        if len({ids[i] for i in keep}) < 3:
            return
        self.faces.append(([ids[i] for i in keep], mat, [uvs[i] for i in keep] if uvs else None, [_mul(tones[i], 1.0) for i in keep], self.shift))

    def loft(self, rings, mat, caps=(True, True), tones=None, mats=None, side=None, skip=(), shade=1.0, caps_mat=(None, None), caps_tone=(1.0, 1.0), closed=True, wrap=True, points=None, place=None):
        """A solid through rings of game points (the same count in each). tones: one a ring; mats: one a span between two rings (None the main
        one); side: a tone a side; skip: sides left out; closed: whether each ring closes; points: a tone a point of the ring (so that a corner is worn
        and a hollow is dark); place: where in the texture it lies (default by chance)."""
        n = len(rings[0])
        rings = [[V(p) for p in r] for r in rings]
        span = n if closed else n - 1
        corner = lambda j, i: (rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i])
        volume, o = 0.0, sum(rings[0], V((0, 0, 0))) / n
        for j in range(len(rings) - 1):
            for i in range(n):
                a, b, c, d = (p - o for p in corner(j, i))
                volume += a.dot(b.cross(c)) + a.dot(c.cross(d))
        for r, way in ((rings[0], -1), (rings[-1], 1)):
            for i in range(1, n - 1):
                volume += way * (r[0] - o).dot((r[i] - o).cross(r[i + 1] - o))
        flip = volume < 0
        self.new()
        if place:
            self.shift = place
        wide = max(rings, key=lambda r: sum((r[i] - r[i - 1]).length for i in range(n)))
        us = [0.0]
        for i in range(n):
            us.append(us[-1] + (wide[(i + 1) % n] - wide[i]).length)
        vs = [0.0]
        for a, b in zip(rings, rings[1:]):
            vs.append(vs[-1] + sum((q - p).length for p, q in zip(a, b)) / n)
        tones = tones or [1.0] * len(rings)
        for j in range(len(rings) - 1):
            mt = mats[j] if mats and mats[j] is not None else mat
            k = 1 / mt["tile"]
            for i in range(span):
                if i in skip:
                    continue
                pts = list(corner(j, i))
                uv = [(us[i] * k, vs[j] * k), (us[i + 1] * k, vs[j] * k), (us[i + 1] * k, vs[j + 1] * k), (us[i] * k, vs[j + 1] * k)]
                t0, t1 = (_mul(_mul(tones[q], shade), side[i] if side else 1.0) for q in (j, j + 1))
                ts = [t0, t0, t1, t1]
                if points:
                    c0, c1 = points[i], points[(i + 1) % n]
                    ts = [_mul(t0, c0), _mul(t0, c1), _mul(t1, c1), _mul(t1, c0)]
                if flip:
                    pts, uv, ts = pts[::-1], uv[::-1], ts[::-1]
                self.face(pts, mt, uv if wrap else None, ts)
        for on_, r, back, cm, ct in ((caps[0], rings[0], True, caps_mat[0], caps_tone[0]), (caps[1], rings[-1], False, caps_mat[1], caps_tone[1])):
            if on_ and (cm or mat).get("ogre_diffuse", "").startswith("HarpoonLight"):       # the lens, once over the whole face
                mid, keep = sum(r, V((0, 0, 0))) / n, self.shift
                e = [(r[0] - mid), (r[n // 4] - mid)]
                uv = [(0.435 + 0.41 * (q - mid).dot(e[0]) / e[0].length_squared, 0.565 - 0.41 * (q - mid).dot(e[1]) / e[1].length_squared) for q in r]
                self.shift = (0.0, 0.0)
                self.face(r[::-1] if back != flip else r, cm or mat, uv[::-1] if back != flip else uv, _mul(ct, shade))
                self.shift = keep
            elif on_:
                self.face(r[::-1] if back != flip else r, cm or mat, None, _mul(ct, shade))
        return self

    # simple shapes
    def turned(self, at, axis, profile, mat, sides=10, caps=(True, True), up=None, start=0.0, **k):
        """A turned part: profile [(along the axis, radius)]."""
        at = V(at)
        ex, ey, w = _axes(axis, up)
        rings = [[at + w * t + (ex * math.cos(start + math.tau * i / sides) + ey * math.sin(start + math.tau * i / sides)) * max(r, 1e-3) for i in range(sides)] for t, r in profile]
        return self.loft(rings, mat, caps, **k)

    def outline(self, f, shape, steps, mat, caps=(False, True), **k):
        """An outline [(across, up)] lofted out of a frame: steps [(out, grow, or a function of it)]; grow moves every point away from the middle."""
        def ring(w, g):
            out = []
            for x, y in shape:
                q = math.hypot(x, y) or 1.0
                out.append(f.p(x + g * x / q, y + g * y / q, w))
            return out
        return self.loft([ring(w, g) for w, g in steps], mat, caps, **k)

    def rect(self, f, w, h, steps, mat, r=None, corner=None, caps=(False, True), u=0.0, v=0.0, **k):
        """A rounded rectangle lofted out of a frame: steps [(out, grow)]."""
        r = min(w, h) * self.corner if r is None else r
        corner = (3 if min(w, h) > 5.2 else 2) if corner is None else corner
        return self.loft([[f.p(x + u, y + v, d) for x, y in rrect(w + 2 * g, h + 2 * g, max(0.05, r + g), corner)] for d, g in steps], mat, caps, **k)

    def box(self, f, w, h, d, mat, bevel=0.14, caps=(True, True), z=0.0, u=0.0, v=0.0, tone=1.0, **k):
        """A squared block on a frame, d thick, its front edges taken off."""
        ring = lambda e, g: [f.p(u + x, v + y, z + e) for x, y in ((w / 2 - g, -h / 2 + g), (w / 2 - g, h / 2 - g), (-w / 2 + g, h / 2 - g), (-w / 2 + g, -h / 2 + g))]
        steps = [ring(0, 0), ring(d - bevel, 0), ring(d, bevel)] if bevel else [ring(0, 0), ring(d, 0)]
        return self.loft(steps, mat, caps, tones=[tone, tone, _mul(tone, 1.18)][:len(steps)], **k)

    def bar(self, a, b, w, h, mat, up=(0, 1, 0), caps=(True, True), tones=None, w1=None, h1=None):
        """A squared bar between two points; w1 and h1: its far end's section."""
        a, b = V(a), V(b)
        ex, ey, _ = _axes(b - a, up)
        ring = lambda o, x, y: [o + ex * p * x / 2 + ey * q * y / 2 for p, q in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
        return self.loft([ring(a, w, h), ring(b, w1 or w, h1 or h)], mat, caps, tones=tones)

    def bolt(self, at, out, mat, r=0.42, h=None, tone=1.1):
        """A square-shouldered nut on its stud, six-sided."""
        h = r * 0.7 if h is None else h
        return self.turned(V(at) - _dir(out) * 0.05, out, [(0, r), (h * 0.8, r), (h, r * 0.72)], mat, 6, (False, True), tones=[0.8, tone, tone], start=self.rng.uniform(0, 1))

    def pipe(self, points, r, mat, sides=8, bend=None, steps=2, caps=(True, True), tones=None, flanges=(), ftone=1.0, fmat=None):
        """A thick pipe or rod through points with its corners bent; r: one, or one a ring of the bent path; flanges: shares of its length where a pair of flanges
        sits (the kit's flange)."""
        path = _bent([V(p) for p in points], (r if not isinstance(r, (list, tuple)) else r[0]) * 2.2 if bend is None else bend, steps)
        rings, _ = _sweep(path, r if isinstance(r, (list, tuple)) else [r] * len(path), sides)
        if tones is None or len(tones) != len(rings):
            a, b = (tones[0], tones[-1]) if tones else (1.0, 1.0)
            tones = [_mix(a, b, i / max(1, len(rings) - 1)) for i in range(len(rings))]
        self.loft(rings, mat, caps, tones=tones)
        if flanges:
            at = [0.0]
            for a, b in zip(path, path[1:]):
                at.append(at[-1] + (b - a).length)
            rr = r if not isinstance(r, (list, tuple)) else r[0]
            for f in flanges:
                s = f * at[-1]
                i = next(q for q in range(len(path) - 1) if s <= at[q + 1] + 1e-6)
                p = path[i].lerp(path[i + 1], (s - at[i]) / max(1e-6, at[i + 1] - at[i]))
                self.flange(p, path[i + 1] - path[i], rr, fmat or mat, sides, ftone)
        return self

    def lie(self, ids, mat, uvs, move):
        """Where a face's texture lies: its corners' own places (or None, by its projection) and how far the piece's is moved."""
        return uvs, move

    def suit(self, tone, mat):
        """A face's tone as the mesh gets it: a kit may keep it within what mat can take."""
        return tone

    def done(self):
        """The part as a Blender object, its faces' tones and texture places in attributes that the kit's export reads."""
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([B(p) for p in self.points], [], [f[0] for f in self.faces])
        slots = {}
        for f in self.faces:
            if f[1].name not in slots:
                slots[f[1].name] = len(slots)
                me.materials.append(f[1])
        own, tone = me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER"), me.attributes.new("tone", "FLOAT_VECTOR", "CORNER")
        delta, shift = me.attributes.new("shade_delta", "FLOAT", "FACE"), me.attributes.new("uv_shift", "FLOAT2", "FACE")
        for poly, (ids, mat, uvs, tones, move) in zip(me.polygons, self.faces):
            uvs, move = self.lie(ids, mat, uvs, move)
            poly.material_index, shift.data[poly.index].vector, poly.use_smooth = slots[mat.name], move, True
            for k, loop in enumerate(poly.loop_indices):
                tone.data[loop].vector = self.suit(tones[k], mat)
                if uvs:
                    own.data[loop].vector = (*uvs[k], 1.0)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        ob["soot"], ob["oil"] = ([c for p, r in spots for c in (*p, r)] for spots in (self.soot, self.oil))
        return ob


# --- paths ---------------------------------------------------------------------------------------------------------------------------------

def _axes(axis, up=None):
    """Two directions square to axis (the first across, the second as near to up as can be) and axis itself, of length one."""
    w = _dir(axis)
    up = _dir(up) if up is not None else V((0, 1, 0)) if abs(w.y) < 0.95 else V((0, 0, 1))
    ex = up.cross(w)
    ex = ex.normalized() if ex.length > 1e-4 else V((1, 0, 0))
    return ex, w.cross(ex).normalized(), w


def _bent(pts, bend, steps=2):
    """A path with its corners bent, in steps short pieces each."""
    path = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        r = min(bend, (a - p).length * 0.48, (b - p).length * 0.48)
        s, e = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        path += [s.lerp(p, t).lerp(p.lerp(e, t), t) for t in (k / steps for k in range(steps + 1))]
    return path + [pts[-1]]


def _sweep(path, radii, sides, up=None):
    """Rings round a path (no twist), and the way at each."""
    d = (path[1] - path[0]).normalized()
    u, _, _ = _axes(d, up)
    rings, dirs = [], []
    for i, p in enumerate(path):
        a = (path[min(i + 1, len(path) - 1)] - p)
        b = (p - path[max(i - 1, 0)])
        t = (a.normalized() if a.length > 1e-6 else V((0, 0, 0))) + (b.normalized() if b.length > 1e-6 else V((0, 0, 0)))
        t = t.normalized() if t.length > 1e-6 else d
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rings.append([p + (u * math.cos(math.tau * (k + 0.5) / sides) + v * math.sin(math.tau * (k + 0.5) / sides)) * radii[i] for k in range(sides)])
        dirs.append(t)
    return rings, dirs


# --- groups of parts -----------------------------------------------------------------------------------------------------------------------

def moved(parts, x=0.0, y=0.0, z=0.0, turn=0.0):
    """The parts moved by game units, after a turn about the vehicle's upright axis (degrees, to the left): a group built round the origin."""
    parts = flat(parts)
    for ob in parts:
        ob.matrix_world = Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ ob.matrix_world
    return parts


def flat(parts):
    """A list of parts without the lists in it."""
    out = []
    for p in parts:
        out.extend(flat(p)) if isinstance(p, (list, tuple)) else out.append(p)
    return out
