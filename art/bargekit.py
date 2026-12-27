"""The standard parts of the barge yard: the shipwrights who still know how the old river barges were made, on land, on the water and in the air. Whatever they
build is a BARGE: a riveted tub of brown iron plate with round corners, flat below and raked up at its ends. The sign it is known by: THE ROUND-CORNERED TUB,
THE RUBBING STRAKE with its one bright worn line, THE BULWARK LEANING OUT under a FAT ROLLED RIM, and THE TWIN POLES out of a plated pyramid.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blendkit import reset, write_tiled_materials
    from bargekit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("brown", "blue")                                       # the hull's iron and the houses' old paint
    plan = Plan(13, -30, 30, stern=6, bow=11, nip=(0.92, 0.86))          # seen from above: half width, stern, bow, the corners' radii, how far the ends narrow
    tub = Tub(plan, keel=-6, deck=1.0, rim=6.0, sheer=(1.0, 2.5))        # the heights of its bottom, its deck and its rim; how much the ends rise
    parts = tub.build("hull", m, wells=[(-7, 7, 2, 18, -4)], gaps=[("left", -14, -7)])      # an open hold, a gap in the bulwark to step in
    parts += house("house", m, -8, 8, -24, -10, 1.0, doors=[("front", 2, 7)])                # the wheelhouse over the seats' points (y 1.0)
    parts += seat("driver", m, (-3, 1, -19)) + helm("helm", m, (-3, 1, -19), -10.9)
    parts += twins("mast", m, (0, 1, 23), height=26, foot=(8, 5, 7), yard=11, lamp="+z", stays=[tub.rail(-2, 1), tub.rail(-2, -1)])
    parts += stack("stack", m, (6, 1, -27), 21, 1.2, "-z") + bitts("bitts", m, (9, 1, 12)) + fender("fender", m, tub.side(6, -1), 2.0, tub.rail(6))
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)           # used + used2 + ... when there are several meshes

On wheels the tub hangs over them: shelf() is the flat guard on brackets along its side, beam() its axles. In the air it is the same tub, lighter, under a
rotor or a bag. A shape the kit lacks is made in its manner with Mould and _skin, whose rows show the barges' sheet as their own hulls do.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

import formkit as fk
from blendkit import B, bake_vertex_ao, icons_due, join, mod_file, project, steering_wheel, tangents, tiled_material as T, vary, write_tiled_materials
from make_assets import mesh_file_multi

V = Vector
RNG = random.Random(11)

# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
S, M, L = 1.4, 2.2, 3.2                 # the beams' sections
SIZES = {"S": S, "M": M, "L": L}
PITCH = 8.0                             # a panel's width
PLATE = 0.55                            # a shell's plate
CORNER = 0.25                           # a rounded rectangle's corner, as a share of its smaller side
RIVET = 0.28                            # a rivet's radius


def reseed(n):
    """Starts the kit's own chance anew (dents, shades), so that a build gives the same model every time."""
    RNG.seed(n)



# --- frames ---------------------------------------------------------------------------------------------------------------------------------
DIRS = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def _dir(d):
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


def rrect(w, h, r=None, steps=2):
    """The rounded rectangle, the kit's one outline: 4 * (steps + 1) points, counter-clockwise."""
    r = min(w, h) * CORNER if r is None else max(0.0, min(r, w / 2, h / 2))
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def _mul(a, b):
    a, b = (a if isinstance(a, tuple) else (a, a, a)), (b if isinstance(b, tuple) else (b, b, b))
    return tuple(x * y for x, y in zip(a, b))


def _mix(a, b, t):
    a, b = (a if isinstance(a, tuple) else (a, a, a)), (b if isinstance(b, tuple) else (b, b, b))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _off(x=0.06):
    return 1 + RNG.uniform(-x, x)


# An exhaust from its root to its mouth: black where it leaves the head, browned by the heat, a pale ashy band, black with soot; and its lip.
ROOT, HEAT, ASH, SOOT, LIP = (0.27, 0.27, 0.28), (0.40, 0.34, 0.315), (0.90, 0.89, 0.89), (0.15, 0.15, 0.16), (0.40, 0.385, 0.38)


# --- the mould: every part here is made in one ----------------------------------------------------------------------------------------------

class Mould:
    """One part in the making: faces with their materials, texture places and tones (a factor on the colour, 1 the material's own)."""

    def __init__(self, name):
        self.name, self.points, self.index, self.faces, self.piece, self.soot, self.oil = name, [], {}, [], 0, [], []
        self.shift = (0.0, 0.0)

    def new(self):
        self.piece += 1
        self.shift = (RNG.random(), RNG.random())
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

    def loft(self, rings, mat, caps=(True, True), tones=None, mats=None, side=None, skip=(), shade=1.0, caps_mat=(None, None), caps_tone=(1.0, 1.0), closed=True, wrap=True):
        """A solid through rings of game points (the same count in each). tones: one a ring; mats: one a span between two rings (None the main
        one); side: a tone a side; skip: sides left out; closed: whether each ring closes."""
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
        r = min(w, h) * CORNER if r is None else r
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

    def rivet(self, at, out, mat, r=RIVET, tone=1.16):
        at, (ex, ey, w) = V(at), _axes(out)
        self.piece += 1
        s = RNG.uniform(0, 1.5)
        ring = [at - w * 0.04 + (ex * math.cos(s + math.tau / 5 * i) + ey * math.sin(s + math.tau / 5 * i)) * r for i in range(5)]
        for i in range(5):
            self.face([ring[i], ring[(i + 1) % 5], at + w * r * 0.46], mat, None, [_mul(tone, 0.62), _mul(tone, 0.62), _mul(tone, 1.18)], w)

    def bolt(self, at, out, mat, r=0.42, h=None, tone=1.1):
        """A square-shouldered nut on its stud, six-sided."""
        h = r * 0.7 if h is None else h
        return self.turned(V(at) - _dir(out) * 0.05, out, [(0, r), (h * 0.8, r), (h, r * 0.72)], mat, 6, (False, True), tones=[0.8, tone, tone], start=RNG.uniform(0, 1))

    def pipe(self, points, r, mat, sides=8, bend=None, steps=2, caps=(True, True), tones=None, flanges=(), ftone=1.0, fmat=None):
        """A thick pipe through points with its corners bent; flanges: shares of its length where a pair of thick flanges sits."""
        path = _bent([V(p) for p in points], r * 2.2 if bend is None else bend, steps)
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

    def flange(self, at, axis, r, mat, sides=8, tone=1.0, thick=None, bolts=0):
        """The pair of thick flanges round a pipe of radius r, its middle at at."""
        t, big = (thick or max(0.34, r * 0.42)), r * 1.45 + 0.12
        self.turned(at, axis, [(-t, r * 0.98), (-t, big), (-0.06, big), (0.0, big * 0.9), (0.06, big), (t, big), (t, r * 0.98)], mat, sides, (False, False),
                    tones=[0.8, 1.12, 1.0, 0.6, 1.0, 1.12, 0.8], shade=tone)
        if bolts:
            ex, ey, w = _axes(axis)
            for i in range(bolts):
                a = math.tau * (i + 0.5) / bolts
                self.bolt(V(at) + w * t + (ex * math.cos(a) + ey * math.sin(a)) * (r * 1.22 + 0.06), w, mat, max(0.16, r * 0.17))
        return self

    def done(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([B(p) for p in self.points], [], [f[0] for f in self.faces])
        slots = {}
        for f in self.faces:
            if f[1].name not in slots:
                slots[f[1].name] = len(slots)
                me.materials.append(f[1])
        own, tone = me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER"), me.attributes.new("tone", "FLOAT_VECTOR", "CORNER")
        delta, shift = me.attributes.new("shade_delta", "FLOAT", "FACE"), me.attributes.new("uv_shift", "FLOAT2", "FACE")
        for poly, (_, mat, uvs, tones, move) in zip(me.polygons, self.faces):
            poly.material_index, shift.data[poly.index].vector, poly.use_smooth = slots[mat.name], move, True
            for k, loop in enumerate(poly.loop_indices):
                tone.data[loop].vector = tones[k]
                if uvs:
                    own.data[loop].vector = (*uvs[k], 1.0)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        ob["soot"], ob["oil"] = ([c for p, r in spots for c in (*p, r)] for spots in (self.soot, self.oil))
        return ob


def _axes(axis, up=None):
    """Two directions square to axis (the first across, the second as near to up as can be) and axis itself, of length one."""
    w = _dir(axis)
    up = _dir(up) if up is not None else V((0, 1, 0)) if abs(w.y) < 0.95 else V((0, 0, 1))
    ex = up.cross(w)
    ex = ex.normalized() if ex.length > 1e-4 else V((1, 0, 0))
    return ex, w.cross(ex).normalized(), w


def _bent(pts, bend, steps=2):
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


def _size(size):
    return SIZES[size] if isinstance(size, str) else float(size)


def pipe(name, m, points, radius=0.8, mat=None, flanges=(0.0, 1.0), hot=False, sides=9, bend=None):
    """A thick pipe through game points with bent corners; flanges: the shares of its length where a pair of thick flanges sits; hot: it is an
    exhaust (burnt)."""
    x = Mould(name)
    x.pipe(points, radius, mat or (m["burnt"] if hot else m["iron"]), sides, bend, 3, tones=[ROOT, HEAT] if hot else [_off(0.1), _off(0.1)], flanges=flanges, fmat=m["iron"], ftone=1.05)
    return [x.done()]


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

def beam(name, m, a, b, size="M", up=(0, 1, 0), ends=(True, True), mat=None):
    """The standard beam, a rolled steel section with thick end plates: size "S", "M", "L" (1.4, 2.2, 3.2) or a number."""
    s, a, b, mat, x = _size(size), V(a), V(b), mat or m["frame"], Mould(name)
    side, top, d = _axes(b - a, up)
    w, f, t = s * 0.42, s * 0.24, s * 0.15
    shape = [(-w, -s / 2), (w, -s / 2), (w, -s / 2 + f), (t, -s / 2 + f), (t, s / 2 - f), (w, s / 2 - f), (w, s / 2), (-w, s / 2), (-w, s / 2 - f), (-t, s / 2 - f), (-t, -s / 2 + f), (-w, -s / 2 + f)]
    tones = [0.85, 1.2, 0.9, 0.85, 0.9, 1.2, 1.05, 1.2, 0.9, 0.85, 0.9, 1.2]
    x.loft([[p + side * u + top * v for u, v in shape] for p in (a, a.lerp(b, 0.45), b)], mat, (not ends[0], not ends[1]), side=tones, tones=[1.0, _off(0.08), 1.0])
    for on_, p, k in ((ends[0], a, -1), (ends[1], b, 1)):
        if on_:
            x.box(Frame(p - d * k * 0.3, d * k, top), s * 0.98, s * 1.14, 0.36, mat, 0.1, (True, True))
    return [x.done()]


def knee(name, m, corner, along, up, size="M", mat=None):
    """The gusset in a corner: a thick plate with a cut throat, riveted. corner is where the two beams' faces meet, along and up the ways they run."""
    s, u, v, c = _size(size), _dir(along), _dir(up), V(corner)
    n, r, x = u.cross(v), _size(size) * 2.2, Mould(name)
    shape = [(0, 0), (r, 0), (r, s * 0.4), (s * 0.4, r), (0, r)]
    x.loft([[c + u * a + v * b + n * w for a, b in shape] for w in (-0.24, 0.24)], mat or m["frame"], side=[1, 1.2, 1.25, 1.2, 1])
    for a, b in ((r * 0.8, s * 0.28), (r * 0.42, s * 0.3), (s * 0.3, r * 0.78), (s * 0.3, r * 0.45)):
        for w in (-1, 1):
            x.rivet(c + u * a + v * b + n * w * 0.24, n * w, mat or m["frame"])
    return [x.done()]


# --- small castings -------------------------------------------------------------------------------------------------------------------------

def port(name, m, frame, r=1.7, bolts=6, mat=None):
    """A porthole: thick dark glass deep in a bolted cast ring."""
    x, f, mat = Mould(name), frame, mat or m["iron"]
    x.turned(f.at, f.out, [(-1.2, r * 1.5), (0.4, r * 1.5), (0.6, r * 1.38), (0.6, r * 1.1), (0.12, r * 0.98)], mat, 12, (False, True), up=f.up, tones=[0.8, 1.1, 1.25, 1.2, 0.6], caps_mat=(None, m["glass"]))
    for i in range(bolts):
        a = math.tau * (i + 0.5) / bolts
        x.rivet(f.p(math.cos(a) * r * 1.25, math.sin(a) * r * 1.25, 0.58), f.out, mat, RIVET * 0.95, 1.3)
    return [x.done()]


def _light(x, m, f, r, mat, bars=0):
    x.turned(f.at, f.out, [(-r * 1.35, r * 0.3), (-r * 1.2, r * 0.72), (-r * 0.55, r * 0.98), (r * 0.3, r), (r * 0.34, r * 1.2), (r * 0.66, r * 1.2), (r * 0.78, r * 1.06), (r * 0.42, r * 0.92)], mat, 12, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.05, 0.95, 1.05, 1.2, 1.3, 0.6], caps_mat=(None, m["lamp"]))
    for i in range(bars):
        u = r * (-0.42 + 0.84 * i / max(1, bars - 1)) if bars > 1 else 0.0
        v = math.sqrt(max(0.1, (r * 1.08) ** 2 - u * u))
        x.bar(f.p(u, -v, r * 0.72), f.p(u, v, r * 0.72), r * 0.16, r * 0.16, mat, f.out, tones=[1.1, 1.1])


def lamp(name, m, at, along="+z", mount=None, size=1.0, mat=None):
    """The lamp, a small searchlight behind two bars: at is the middle of its light; mount: a game point its arm runs back to; None: a short foot
    below it; "none": nothing."""
    f, x, r = Frame(at, along), Mould(name), 1.15 * size
    _light(x, m, f.moved(w=-r * 0.5), r, mat or m["iron"], 2)
    if mount is None:
        x.turned(f.p(0, -r * 1.9, -r * 0.6), f.up, [(0, r * 0.7), (0.3, r * 0.7), (0.36, r * 0.34), (r, r * 0.34)], m["frame"], 7, tones=[0.8, 1.1, 0.9, 0.9])
    elif not isinstance(mount, str):
        x.pipe([V(mount), f.p(0, 0, -r * 1.5)], 0.34 * size + 0.1, m["frame"], 6)
    return [x.done()]


def lever(name, m, at, lean=(0.0, 5.0, 1.0)):
    """A hand lever out of a slotted quadrant at at, its knob in dull yellow, lean from its foot."""
    x, a, l = Mould(name), V(at), V(lean)
    x.box(Frame(a, l, (0, 0, 1)), 0.9, 2.2, 0.5, m["iron"], 0.12, (True, True))
    x.pipe([a, a + l], 0.17, m["raw"], 5)
    x.turned(a + l * 0.94, l, [(0, 0.2), (0.25, 0.46), (0.75, 0.46), (1.0, 0.2)], m["yellow"], 7)
    return [x.done()]


def helm(name, m, seat, dash_z, radius=2.0):
    """The steering wheel where the driving poses hold it, for the driver whose seat's point is seat, on a column from the dash at dash_z."""
    parts = []
    steering_wheel(parts.append, tuple(seat), radius, 0.26, m["leather"], m["frame"], dash_z, column_radius=0.36, spokes=3, spoke_mat=m["raw"], spoke_angle=90, boss_mat=m["raw"])
    return parts


def _lip(x, f, w, h, z, mat, wide=0.55, high=0.26, tone=1.2):
    """The rolled rim round a rounded rectangle."""
    x.rect(f, w, h, [(z - 0.1, 0.0), (z + high, -0.1), (z + high, -wide + 0.12), (z - 0.1, -wide)], mat, None, None, (False, False), tones=[0.9, tone, tone, 0.8])


# --- people's places ------------------------------------------------------------------------------------------------------------------------

def seat(name, m, at, floor=None, width=5.6, back=True, height=7.0, facing=(0, 0, 1), mat=None):
    """The pressed bucket of the rider whose seat's point (the vehicle's file) is at: the cushion's top 4.5 over it, a black leather pad on a rounded
    steel back. floor: the height its foot stands on (default the seat's point; at most 3 over it, for the low poses)."""
    at, fwd, x, mat = V(at), _dir(facing), Mould(name), mat or m["iron"]
    f, up, base = Frame(at, fwd), V((0, 1, 0)), 0.0 if floor is None else floor - at.y
    pan = Frame(f.p(0, 3.1, 2.05), up, fwd)
    if 3.1 - base > 0.3:
        x.turned(f.p(0, base, 1.8), up, [(0, 1.9), (0.35, 1.9), (0.5, 0.95), (3.2 - base, 0.8)], m["frame"], 8, (False, False), tones=[0.8, 1.1, 0.9, 0.9])
    x.rect(pan, width, 5.5, [(-0.35, -1.0), (0.1, 0), (0.85, 0), (0.85, -0.3)], mat, None, None, (True, False), tones=[0.7, 0.95, 1.25, 1.0])
    x.rect(pan, width - 0.6, 4.9, [(0.5, 0), (1.12, 0), (1.42, -0.5)], m["leather"], None, 2, tones=[0.7, 1.05, 1.15], caps_tone=(1, 1.1))
    if back:
        lean = math.radians(5)
        u, rear = up * math.cos(lean) - fwd * math.sin(lean), -(fwd * math.cos(lean) + up * math.sin(lean))
        b = Frame(f.p(0, 6.0, -0.75) + u * (4.5 - 6.0 - 0.6 + height / 2), rear, u)
        x.rect(b, width, height, [(-0.15, 0), (0.4, 0), (0.6, -0.3)], mat, None, None, tones=[1.25, 1.1, 1.0])
        _lip(x, Frame(b.p(0, 0, 0.1), -b.out, u), width, height, 0.0, mat, 0.5, 0.3, 1.3)
        inner = Frame(b.p(0, 0, -0.08), -b.out, u)
        n, hh = 3, height - 1.4
        for i in range(n):
            x.rect(inner, width - 1.3, hh / n - 0.08, [(0, 0), (0.24, 0), (0.42, -0.24)], m["leather"], 0.5, 1, tones=[0.6, 1.05, 1.15], v=-hh / 2 + hh * (i + 0.5) / n)
    return [x.done()]


def drum(name, m, at, axis="+z", radius=3.4, length=9.0, cradle=True, mat=None, cap=True):
    """A riveted cistern for fuel or oil with dished ends, its middle at at, lying (axis x or z) in two saddles or standing (axis y)."""
    x, at, w, mat, R, h = Mould(name), V(at), _dir(axis), mat or m["paint"], radius, length / 2
    ex, ey, w = _axes(w)
    dirt = _off(0.06)
    x.turned(at, w, [(-h - 0.02 * R, R * 0.3), (-h + 0.12 * R, R * 0.78), (-h + 0.36 * R, R * 0.99), (0, R * 1.0), (h - 0.36 * R, R * 0.99), (h - 0.12 * R, R * 0.78), (h + 0.02 * R, R * 0.3)], mat, 14, tones=[0.95, 1.1, 1.1, _off(0.06), 1.1, 1.1, 0.95], shade=dirt)
    for t in (-h + 0.62 * R, h - 0.62 * R):
        b, g = 0.95 if R > 2.4 else 0.75, 0.22
        x.turned(at + w * t, w, [(-b, R * 0.97), (-b * 0.9, R + g), (b * 0.9, R + g), (b, R * 0.97)], mat, 14, (False, False), tones=[0.8, 1.25, 1.25, 0.8], shade=dirt)
        n = max(8, round(math.tau * R / 1.9))
        for i in range(n):
            for s in (-1, 1):
                a = math.tau * (i + 0.25 * s) / n
                d = ex * math.cos(a) + ey * math.sin(a)
                if d.y < -0.6 and abs(w.y) < 0.5:
                    continue
                x.rivet(at + w * (t + s * b * 0.45) + d * (R + g) * 0.99, d, mat, RIVET * 0.9, 1.3 * dirt)
    lying = abs(w.y) < 0.5
    if cap:
        top = V((0, 1, 0)) if lying else w
        x.turned(at + top * (R * 0.95 if lying else h - 0.06 * R), top, [(0, 0.95), (0.4, 0.95), (0.45, 0.7), (0.9, 0.7), (1.0, 0.5)], m["raw"], 8, (False, True), tones=[0.8, 1.1, 0.8, 1.1, 1.1])
    if cradle:
        for t in (-h * 0.42, h * 0.42):
            if lying:
                e = w.cross(V((0, 1, 0))).normalized()
                side = [(-1.05, -1.3), (1.05, -1.3), (0.92, -0.5), (0.6, -0.8), (-0.6, -0.8), (-0.92, -0.5)]
                x.loft([[at + w * (t + z) + e * u * R + V((0, v * R, 0)) for u, v in side] for z in (-0.4, 0.4)], m["frame"], side=[0.8, 1.1, 1.2, 0.8, 1.2, 1.1])
            else:
                parts_foot = at - w * (h + 0.1)
                x.bar(parts_foot + V((-R * 1.05, 0, t)), parts_foot + V((R * 1.05, 0, t)), 1.1, 1.1, m["frame"])
    return [x.done()]


def roll(name, m, at, axis="+x", length=7.0, radius=1.15, mat=None):
    """A bedroll (or a rolled tarp: mat=m["canvas"]) in two straps."""
    x, at = Mould(name), V(at)
    ex, ey, w = _axes(axis)
    rings = []
    for t, q in ((-0.5, 0.62), (-0.46, 0.94), (-0.28, 0.86), (0.0, 1.04), (0.28, 0.86), (0.46, 0.96), (0.5, 0.6)):
        rings.append([at + w * t * length + (ex * math.cos(math.tau * i / 9) + ey * math.sin(math.tau * i / 9) * 0.9) * radius * q * _off(0.04) for i in range(9)])
    x.loft(rings, mat or m["hide"], tones=[0.8, 1.05, 0.9, 1.05, 0.9, 1.05, 0.8])
    for t in (-0.28, 0.28):
        x.turned(at + w * t * length, w, [(-0.28, radius * 0.86), (-0.26, radius * 0.97), (0.26, radius * 0.97), (0.28, radius * 0.86)], m["leather"], 9, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    return [x.done()]


def tarp(name, m, corners, sag=1.0, mat=None, ropes=True, seed=1):
    """A canvas between four game corners (in order round), sagging, its corners tied with rope ends."""
    ob = fk.canvas(name, corners, mat or m["canvas"], sag, 0.16, 7, 0.35, 0.0, seed)
    x, c = Mould(f"{name}_ropes"), sum((V(p) for p in corners), V((0, 0, 0))) / 4
    if ropes:
        for p in corners:
            d = (V(p) - c).normalized()
            x.pipe([V(p) - d * 0.5, V(p) + d * 0.9 + V((0, -0.5, 0))], 0.16, m["rope"], 5)
        return [ob, x.done()]
    return [ob]


def blade(name, m, root, tip, chord, up="+y", thick=0.75, mat=None, stripe=True):
    """A rotor's blade from root to tip: a hollow steel blade, riveted along its spar, its leading edge (to the left of the way out, seen from up) worn
    bright, in a forged fork at its root."""
    a, b, n, x, mat = V(root), V(tip), _dir(up), Mould(name), mat or m["paint"]
    d = (b - a).normalized()
    lead, length = n.cross(d).normalized(), (b - a).length
    outline = ((0.5, 0.0), (0.32, 0.5), (-0.1, 0.42), (-0.5, 0.06), (-0.5, -0.06), (-0.1, -0.36), (0.32, -0.42))
    ring = lambda t, c, k: [a + d * t + lead * u * c + n * v * thick * k for u, v in outline]
    s = [0.12, 0.2, 0.55, 0.80, 0.84, 0.88, 0.92, 1.0]
    c = [0.55, 1.0, 1.0, 0.97, 0.96, 0.95, 0.94, 0.88]
    acc = m["accent"] if stripe else None
    x.loft([ring(length * t, chord * q, 1.25 if i == 0 else 1.0) for i, (t, q) in enumerate(zip(s, c))], mat, side=[1.35, 1.08, 1.0, 1.1, 0.9, 0.9, 1.3], mats=[None, None, None, acc, None, acc, None], tones=[0.9, 1.0, _off(0.08), 1.0, 1.0, 1.0, 1.0, 1.1])
    num = max(4, round(length * 0.72 / 2.6))
    for i in range(num):
        t = length * (0.23 + 0.55 * (i + 0.5) / num)
        for u in (0.3, 0.16):
            x.rivet(a + d * (t + (0.5 if u < 0.2 else 0)) + lead * chord * u + n * thick * (0.5 if u > 0.2 else 0.47), n, mat, RIVET * 0.9, 1.25)
    box_ = lambda t, u, v: [a + d * t + lead * p * u + n * q * v for p, q in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    x.loft([box_(0, chord * 0.2, thick * 0.62), box_(length * 0.1, chord * 0.24, thick * 0.7), box_(length * 0.17, chord * 0.42, thick * 0.66), box_(length * 0.21, chord * 0.42, thick * 0.6)], m["iron"], tones=[1.0, 1.0, 1.1, 1.2])
    for t in (0.13, 0.18):
        for u in (-0.22, 0.22):
            x.bolt(a + d * length * t + lead * chord * u * (0.7 if t < 0.15 else 1.0) + n * thick * 0.66, n, m["raw"], 0.3)
    return [x.done()]


def crate(name, m, lo, hi, mat=None):
    """The tool chest: a riveted box with a rolled lid and two clasps."""
    lo, hi, x, mat = V(lo), V(hi), Mould(name), mat or m["house"]
    c, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
    f = Frame((c.x, lo.y, c.z), "+y", "+z")
    x.rect(f, w, d, [(0, -0.1), (h * 0.7, 0), (h * 0.7, 0.2), (h * 0.9, 0.2), (h, -0.2)], mat, min(w, d) * 0.16, 1, tones=[0.8, 1.0, 1.2, 1.15, 1.1], caps_tone=(1, 0.95))
    for u in (-0.28, 0.28):
        x.box(Frame((c.x + u * w, lo.y + h * 0.68, hi.z + 0.1), "+z"), 0.9, 1.5, 0.35, m["iron"], 0.1)
    return [x.done()]


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

# The barges' sheet (Barge01) has bands across it: from which row to which (shares of the image from its top) a part is covered with.
PLATES, STRAKE, STREAKS, ROUGH = (0.645, 0.985), (0.576, 0.612), (0.448, 0.566), (0.006, 0.058)
SHARE = PLATES[1] - PLATES[0]


class Plan:
    """An outline seen from above with round corners. half: the half width; z0, z1: the stern and the bow; stern, bow: the corners' radii (as large as the half
    width: a round end); nip: what share of the half width is left at the stern and at the bow; x: its middle."""

    def __init__(self, half, z0, z1, stern=4.0, bow=6.0, nip=(1.0, 1.0), x=0.0, step=4.0):
        self.h, self.z0, self.z1, self.nip, self.x, self.step = half, z0, z1, nip, x, step
        self.rs, self.rb = min(stern, half * nip[0], (z1 - z0) / 2), min(bow, half * nip[1], (z1 - z0) / 2)

    def _wide(self, z):
        l, t = self.z1 - self.z0, 1.0
        for end, share, reach in ((self.z0 + l * 0.42 - z, self.nip[0], 0.42), (z - self.z1 + l * 0.48, self.nip[1], 0.48)):
            s = min(1.0, max(0.0, end / (l * reach)))
            t *= 1 - (1 - share) * s * s * (3 - 2 * s) if share != 1 else 1
        return self.h * t

    def half(self, z, inset=0.0):
        """The half width at z, inset units inside the edge."""
        h = self._wide(z) - inset
        for r, d in ((self.rs, self.z0 + self.rs - z), (self.rb, z - self.z1 + self.rb)):
            if d > 0:
                q = max(0.05, r - inset)
                h -= q - math.sqrt(max(0.0, q * q - min(d, q) ** 2))
        return max(0.0, h)

    def points(self, must=()):
        """The outline [(x, z, normal's x, normal's z)] from the stern's middle by the left side (+x), the bow and the right side back; must: [(side, at)] with side
        "left", "right" (at a z), "front", "back" (at an x from its middle): points it has to have, always on both sides."""
        zs, back, front = {abs(a) if s in ("front", "back") else a for s, a in must if s in ("left", "right")}, {abs(a) for s, a in must if s == "back"}, {abs(a) for s, a in must if s == "front"}
        rs, rb, n = self.rs, self.rb, 5 if max(self.rs, self.rb) < 5 else 7
        port = []

        def run(a, b, extra):
            k = max(1, math.ceil(abs(b - a) / self.step))
            pts = [a + (b - a) * i / k for i in range(k + 1)]
            for e in extra:
                if min(a, b) + 0.2 < e < max(a, b) - 0.2:
                    pts = [p for p in pts if abs(p - e) > 0.6 or p in (a, b)] + [e]
            return sorted(set(pts), reverse=b < a)
        port += [(x, self.z0) for x in run(0.0, max(0.0, self._wide(self.z0) - rs), back)]
        port += [(self.half(self.z0 + rs - rs * math.cos(math.pi / 2 * i / n)), self.z0 + rs - rs * math.cos(math.pi / 2 * i / n)) for i in range(1, n)]
        port += [(self.half(z), z) for z in run(self.z0 + rs, self.z1 - rb, zs)]
        port += [(self.half(self.z1 - rb + rb * math.sin(math.pi / 2 * i / n)), self.z1 - rb + rb * math.sin(math.pi / 2 * i / n)) for i in range(1, n)]
        port += [(x, self.z1) for x in run(max(0.0, self._wide(self.z1) - rb), 0.0, front)]
        pts = [p for i, p in enumerate(port) if i == 0 or math.dist(p, port[i - 1]) > 0.06]
        ring = pts + [(-x, z) for x, z in pts[-2:0:-1]]
        out = []
        for i, (x, z) in enumerate(ring):
            (xa, za), (xb, zb) = ring[i - 1], ring[(i + 1) % len(ring)]
            l = math.hypot(xb - xa, zb - za) or 1.0
            out.append((x + self.x, z, (zb - za) / l, -(xb - xa) / l))
        return out


def _run(pts):
    out = [0.0]
    for i in range(len(pts)):
        out.append(out[-1] + math.dist(pts[i][:2], pts[(i + 1) % len(pts)][:2]))
    return out


def _skin(x, pts, profile, tile, shade=1.0, skip=None):
    """A skin round an outline (Plan.points): profile [(out, y, tone, band of the span that follows or None, its material)], out and y numbers or functions of z, going
    up outside, over and down inside; skip(step, i): True leaves out that span between two points."""
    n, run = len(pts), _run(pts)
    val = lambda q, z: q(z) if callable(q) else q
    rings = [[V((px + nx * val(o, pz), val(y, pz), pz + nz * val(o, pz))) for px, pz, nx, nz in pts] for o, y, *_ in profile]
    x.new()
    x.shift = (RNG.random(), 0.0)
    for j in range(len(profile) - 1):
        band, mat, t0, t1 = profile[j][3], profile[j][4], _mul(profile[j][2], shade), _mul(profile[j + 1][2], shade)
        for i in range(n):
            if skip and skip(j, i):
                continue
            k = (i + 1) % n
            uv = None if band is None else [(run[i] / tile, band[0]), (run[i] / tile, band[1]), (run[i + 1] / tile, band[1]), (run[i + 1] / tile, band[0])]
            x.face([rings[j][i], rings[j + 1][i], rings[j + 1][k], rings[j][k]], mat, uv, [t0, t1, t1, t0])
    return rings


def _facet(x, a, b, c, d, mat, tile, band=PLATES, tones=(0.92, 1.05), u=None):
    """A quad of the barges' sheet: a, b its lower left and right corner seen from outside, c, d above b and a."""
    a, b, c, d = (V(p) for p in (a, b, c, d))
    keep, x.shift = x.shift, (RNG.random() if u is None else u, 0.0)
    w, e = (b - a).length / tile, ((d - a).dot((b - a).normalized())) / tile
    w2 = ((c - a).dot((b - a).normalized())) / tile
    x.face([a, b, c, d], mat, [(0, band[1]), (w, band[1]), (w2, band[0]), (e, band[0])], [tones[0], tones[0], tones[1], tones[1]])
    x.shift = keep


def _in(gap, p, q):
    """Whether the span between two outline points lies in a gap (side, from, to)."""
    side, a, b = gap
    mx, mz, nx, nz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2, (p[3] + q[3]) / 2
    if side in ("left", "right"):
        return nx * (1 if side == "left" else -1) > 0.6 and min(a, b) < mz < max(a, b)
    return nz * (1 if side == "front" else -1) > 0.6 and min(a, b) < mx < max(a, b)


def _musts(gaps, x=0.0):
    return [(s, q - (x if s in ("front", "back") else 0)) for s, a, b in gaps for q in (a, b)]


class Tub:
    """The barge's hull. keel, deck, rim: the heights of its flat bottom, its deck (or an open boat's floor) and its rim; belt: of the rubbing strake (default the
    deck's; an open boat with a low floor needs its own); lean: how far the bulwark leans out; chine: the bottom's round edge; rake: at the stern and at the bow
    (share of the length over which the bottom rises, share of the side's height it rises); sheer: how much strake and rim rise towards the stern and the bow;
    size: how thick rim and strake are (1 on a hull 14 high)."""

    def __init__(self, plan, keel, deck, rim, belt=None, lean=0.9, chine=None, rake=((0.24, 0.45), (0.3, 0.75)), sheer=(0.0, 0.0), size=None):
        self.plan, self.keel, self.deck, self.rim, self.belt, self.lean, self.rake, self.sheer = plan, keel, deck, rim, deck if belt is None else belt, lean, rake, sheer
        self.k = size or min(1.35, max(0.72, (rim - keel) / 14))
        self.tile = max(16.0, (self.belt - keel) / SHARE)
        self.chine = min(chine if chine is not None else (self.belt - keel) * 0.32, plan.rs * 0.85, plan.rb * 0.85)
        self.thick = 0.35 + 0.3 * self.k

    def _ends(self, z, stern, bow, power):
        l = self.plan.z1 - self.plan.z0
        s, b = max(0.0, self.plan.z0 + l * stern[0] - z) / (l * stern[0]), max(0.0, z - self.plan.z1 + l * bow[0]) / (l * bow[0])
        return stern[1] * min(1.0, s) ** power + bow[1] * min(1.0, b) ** power

    def low(self, z):
        """The bottom's height at z."""
        return self.keel + (self.belt - self.keel) * self._ends(z, *self.rake, 1.35)

    def up(self, z):
        return self._ends(z, (0.36, self.sheer[0]), (0.42, self.sheer[1]), 1.6)

    def top(self, z):
        """The rim's height at z."""
        return self.rim + self.up(z)

    def side(self, z, y, side=1, lift=0.0):
        """The Frame on its skin at z and height y, on the +x side (1) or the -x side (-1): for fenders, patches, lamps, steps, ports."""
        belt, h = self.belt + self.up(z), self.plan.half(z)
        q = self.lean * min(1.0, max(0.0, (y - belt) / max(0.1, self.top(z) - belt)))
        e = (self.plan.half(z + 0.5) - self.plan.half(z - 0.5))
        n = V((side, 0, -e)).normalized()
        return Frame(V((self.plan.x + side * h, y, z)) + n * (q + lift), n)

    def rail(self, z, side=1):
        """The point on the rim's middle at z: for stays, ropes, a lamp's foot, a gun's rest."""
        return V((self.plan.x + side * (self.plan.half(z) + self.lean), self.top(z), z))

    def inner(self, z, y=None):
        """The half width free inside at the deck."""
        return max(0.0, self.plan.half(z) - self.thick - 0.1)

    def build(self, name, m, wells=(), gaps=(), decks=(), mat=None, posts=True, floor=None, patches=0):
        """wells: open holds [(x0, x1, z0, z1, floor's height)] with a coaming; gaps: openings in the bulwark [(side, from, to)], side "left", "right" (from z to z),
        "front", "back" (from x to x), a post at each edge; decks: raised decks [(z0, z1, y)] over the main one, each with its bulkhead; floor: the deck's
        material (default m["panel"]); patches: plates riveted on its sides."""
        x, mat, k, plan, t = Mould(name), mat or m["hull"], self.k, self.plan, self.thick
        pts = plan.points(_musts(gaps, plan.x))
        run = _run(pts)
        c, lean, rh, rw, so, hb = self.chine, self.lean, 1.0 * k, 2.0 * k, 0.62 * k, 1.35 * k
        belt = lambda z: self.belt + self.up(z)
        row = lambda s: PLATES[1] - SHARE * s
        rise = lambda s: (lambda z: self.low(z) + (belt(z) - hb - self.low(z)) * s)
        a, b = min(0.3, c / max(1.0, self.belt - self.keel) * 0.35), min(0.55, c / max(1.0, self.belt - self.keel))
        trim = m["trim"]
        bare = self.rim - self.belt < 1.6 * k               # no bulwark: the rim sits on the strake
        prof = [(-c, self.low, 0.8, (row(0), row(a)), mat), (-c * 0.32, rise(a), 0.88, (row(a), row(b)), mat), (0.0, rise(b), 0.98, (row(b), row(1)), mat),
                (0.0, lambda z: belt(z) - hb, 0.92, (STRAKE[1], STRAKE[1] - 0.008), mat), (so, lambda z: belt(z) - hb * 0.72, 1.12, (STRAKE[1] - 0.008, STRAKE[0] + 0.004), mat),
                (so, lambda z: belt(z) - hb * 0.08, 1.4, (STRAKE[0] + 0.004, STRAKE[0]), mat), (0.0, lambda z: belt(z) + 0.05, 0.9, (STREAKS[1], STREAKS[0]), mat)]
        wall = len(prof) - 1
        if bare:
            prof[-1] = (lean * 0.4, lambda z: belt(z) + 0.05, 0.8, ROUGH[::-1], mat)
        prof += [(lean, lambda z: self.top(z) - rh, 0.95, (ROUGH[1], 0.05), mat), (lean + rw * 0.4, lambda z: self.top(z) - rh * 0.96, 1.0, (0.05, 0.042), mat),
                 (lean + rw * 0.5, lambda z: self.top(z) - rh * 0.4, 1.2, (0.042, 0.034), mat), (lean + rw * 0.33, self.top, 1.45, (0.034, 0.018), mat),
                 (lean - rw * 0.36, self.top, 1.4, (0.018, 0.012), mat), (lean - rw * 0.5, lambda z: self.top(z) - rh * 0.4, 1.1, (0.012, 0.006), mat),
                 (lean - max(t, rw * 0.42), lambda z: self.top(z) - rh * 0.96, 0.85, STREAKS, mat), (-t, self.deck - 0.05, 0.8, None, mat)]
        shut = lambda i: any(_in(g, pts[i], pts[(i + 1) % len(pts)]) for g in gaps)
        rings = _skin(x, pts, prof, self.tile, 1.0, (lambda j, i: j >= wall and shut(i)) if gaps else None)
        n = len(pts)
        for i in range(n):                                    # the sill of a gap
            if gaps and shut(i):
                e = (i + 1) % n
                x.face([rings[wall][i], rings[wall][e], rings[-1][e], rings[-1][i]], trim, None, 1.2, (0, 1, 0))
        x.new()
        x.shift = (RNG.random(), 0.0)
        for i in range(n // 2):                               # the bottom, its plates' seams across
            p, q, r, s = rings[0][i], rings[0][i + 1], rings[0][(n - i - 1) % n], rings[0][(n - i) % n]
            v = lambda o: PLATES[1] - SHARE * min(1.0, abs(o.x - plan.x) / max(1.0, plan.h))
            x.face([p, q, r, s], mat, [(o.z / self.tile, v(o)) for o in (p, q, r, s)], 0.72, (0, -1, 0))
        if posts:
            for g in gaps:
                for at in g[1:]:
                    i = min((i for i in range(n) if _near(g[0], pts[i])), key=lambda i: abs((pts[i][1] if g[0] in ("left", "right") else pts[i][0]) - at))
                    px, pz, nx, nz = pts[i]
                    y0, y1, w = self.deck - 0.2, self.top(pz) + 0.3 * k, 0.55 * k
                    q = lambda a, b, y, e: [V((px + nx * o - nz * u, y, pz + nz * o + nx * u)) for o, u in ((a + e, -w + e), (b - e, -w + e), (b - e, w - e), (a + e, w - e))]
                    lo, hi = (-t - 0.1, so * 0.8), (lean - rw * 0.56, lean + rw * 0.56)
                    x.loft([q(*lo, y0, 0), q(*lo, belt(pz), 0), q(*hi, self.top(pz) - rh, 0), q(*hi, y1 - 0.15, 0), q(*hi, y1, 0.15)], trim, tones=[0.8, 1.0, 1.05, 1.2, 1.3])
        parts = [x.done()]
        parts += deck(f"{name}_deck", m, self, self.deck, plan.z0, plan.z1, wells, floor)
        for i, (z0, z1, y) in enumerate(decks):
            parts += deck(f"{name}_deck{i}", m, self, y, max(z0, plan.z0), min(z1, plan.z1), [w for w in wells if z0 <= w[2] and w[3] <= z1], floor, bulkheads=(z0 > plan.z0 + 0.5, z1 < plan.z1 - 0.5))
        for i in range(patches):
            s, z = (-1, 1)[i % 2], plan.z0 + (plan.z1 - plan.z0) * (0.22 + 0.56 * RNG.random())
            y = self.low(z) + (self.belt - self.low(z)) * RNG.uniform(0.42, 0.58)
            parts += patch(f"{name}_patch{i}", m, self.side(z, y, s), RNG.uniform(4.0, 7.0) * k, (self.belt - self.low(z)) * 0.42)
        return parts


def _near(side, p):
    return {"left": p[2] > 0.6, "right": p[2] < -0.6, "front": p[3] > 0.6, "back": p[3] < -0.6}[side]


def deck(name, m, tub, y, z0, z1, wells=(), mat=None, bulkheads=(False, False)):
    """A deck in a tub (or in a Plan) from z0 to z1 with its top at y: the barges' great square plates; wells: holes with a coaming round them and walls down to their
    floor [(x0, x1, z0, z1, floor)]; bulkheads: plate below its stern's and its bow's edge down to the tub's own deck."""
    plan, inset, foot = (tub.plan, tub.thick - 0.1, tub.deck) if isinstance(tub, Tub) else (tub, 0.05, y - 1.0)
    x, mat = Mould(name), mat or m["panel"]
    zs = {z0 + 0.02, z1 - 0.02} | {p[1] for p in plan.points() if z0 < p[1] < z1} | {q for w in wells for q in w[2:4] if z0 < q < z1}
    zs = sorted(zs)
    zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i - 1] > 0.03]
    wide = lambda z: plan.half(z, inset)
    lean = lambda z: wide(z)
    x.new()
    for a, b in zip(zs, zs[1:]):
        mid, holes = (a + b) / 2, []
        for w in wells:
            if w[2] - 0.05 < mid < w[3] + 0.05:
                holes.append((w[0], w[1]))
        cuts = [None] + [q for h in sorted(holes) for q in h] + [None]
        for i in range(0, len(cuts), 2):
            l0, l1 = (plan.x - lean(a), plan.x - lean(b)) if cuts[i] is None else (cuts[i], cuts[i])
            r0, r1 = (plan.x + lean(a), plan.x + lean(b)) if cuts[i + 1] is None else (cuts[i + 1], cuts[i + 1])
            if r0 - l0 > 0.02 or r1 - l1 > 0.02:
                x.face([(l0, y, a), (r0, y, a), (r1, y, b), (l1, y, b)], mat, None, 1.0, (0, 1, 0))
    for x0, x1, za, zb, floor in wells:
        for p, q, out in (((x0, za), (x1, za), (0, 0, 1)), ((x0, zb), (x1, zb), (0, 0, -1)), ((x0, za), (x0, zb), (1, 0, 0)), ((x1, za), (x1, zb), (-1, 0, 0))):
            x.new()
            x.shift = (RNG.random(), 0.0)
            w = math.dist(p, q) / max(16.0, (y - floor) / SHARE)
            x.face([(p[0], floor, p[1]), (q[0], floor, q[1]), (q[0], y + 0.1, q[1]), (p[0], y + 0.1, p[1])], m["hull"], [(0, PLATES[1]), (w, PLATES[1]), (w, PLATES[0]), (0, PLATES[0])], [0.6, 0.6, 0.85, 0.85], out)
        x.new().face([(x0, floor, za), (x1, floor, za), (x1, floor, zb), (x0, floor, zb)], m["deck"], None, 0.8, (0, 1, 0))
        coaming(None, m, x0, x1, za, zb, y, mould=x)
    for on_, z, out in ((bulkheads[0], z0, -1), (bulkheads[1], z1, 1)):
        if on_ and y - foot > 0.4:
            h = lean(z)
            l, r = ((plan.x - h, z), (plan.x + h, z)) if out < 0 else ((plan.x + h, z), (plan.x - h, z))
            _facet(x, (r[0], foot - 0.1, z), (l[0], foot - 0.1, z), (l[0], y, z), (r[0], y, z), m["hull"], max(18.0, (y - foot) / SHARE), PLATES, (0.75, 1.0))
            x.bar((plan.x - h, y - 0.35, z + out * 0.2), (plan.x + h, y - 0.35, z + out * 0.2), 0.7, 0.95, m["trim"], tones=[1.2, 1.2])
    return [x.done()]


def coaming(name, m, x0, x1, z0, z1, y, high=1.1, wide=0.9, mould=None):
    """The raised lip round a hatch or a well."""
    x = mould or Mould(name)
    for (ax, az), (bx, bz), up in (((x0 - wide, z0 - wide / 2), (x1 + wide, z0 - wide / 2), 0), ((x0 - wide, z1 + wide / 2), (x1 + wide, z1 + wide / 2), 0),
                                   ((x0 - wide / 2, z0), (x0 - wide / 2, z1), 1), ((x1 + wide / 2, z0), (x1 + wide / 2, z1), 1)):
        a, b = V((ax, y + high / 2 - 0.1, az)), V((bx, y + high / 2 - 0.1, bz))
        x.bar(a, b, wide, high - 0.06 * up, m["trim"], tones=[1.2, 1.25])
    return [] if mould else [x.done()]


def hatch(name, m, x0, x1, z0, z1, y, high=1.3, leaves=2, along="x"):
    """A closed hatch: the coaming and its lid of plated leaves, each with a bar to lift it."""
    x = Mould(name)
    coaming(None, m, x0, x1, z0, z1, y, high, 0.9, x)
    for i in range(leaves):
        a, b = i / leaves, (i + 1) / leaves
        lo, hi = ((x0 + (x1 - x0) * a, z0), (x0 + (x1 - x0) * b, z1)) if along == "x" else ((x0, z0 + (z1 - z0) * a), (x1, z0 + (z1 - z0) * b))
        f = Frame(((lo[0] + hi[0]) / 2, y - 0.1, (lo[1] + hi[1]) / 2), "+y")
        w, d = hi[0] - lo[0], hi[1] - lo[1]
        x.box(f, w - 0.14, d - 0.14, high - 0.05 - RNG.uniform(0, 0.12), m["panel"], 0.16, tone=_off(0.08))
        x.bar(f.p(-w * 0.18, 0, high + 0.35), f.p(w * 0.18, 0, high + 0.35), 0.34, 0.34, m["iron"], tones=[1.2, 1.2])
        for s in (-1, 1):
            x.bar(f.p(s * w * 0.17, 0, high - 0.2), f.p(s * w * 0.17, 0, high + 0.4), 0.3, 0.3, m["iron"], (0, 0, 1))
    return [x.done()]


def patch(name, m, frame, w=5.0, h=4.0):
    """A plate riveted over a hole."""
    x, tone = Mould(name), _off(0.1) * 1.12
    x.rect(frame, w, h, [(-0.1, 0), (0.2, 0), (0.3, -0.12)], m["patch"], 0.4, 1, tones=[0.8, tone, tone], caps_tone=(1, tone))
    for i in range(max(2, round(w / 1.3))):
        for s in (-1, 1):
            x.rivet(frame.p(-w / 2 + 0.5 + (w - 1.0) * i / (max(2, round(w / 1.3)) - 1), s * (h / 2 - 0.45), 0.28), frame.out, m["patch"], RIVET * 0.85, 1.25)
    return [x.done()]


# --- what stands on the deck ------------------------------------------------------------------------------------------------------------------

def casing(name, m, x0, x1, y0, y1, z0, z1, r=1.8, mat=None, top=None, skirt=0.5, crown=0.5):
    """A plated casing with round corners: over an engine, for a tank, a locker, a lookout's stand: plates below a strake and a crowned lid."""
    x, mat, plan = Mould(name), mat or m["house"], Plan((x1 - x0) / 2, z0, z1, r, r, x=(x0 + x1) / 2, step=5)
    pts, tile = plan.points(), max(16.0, (y1 - y0) / SHARE)
    own = mat["ogre_diffuse"].startswith("Barge01")
    rows = (lambda a, b: (PLATES[1] - SHARE * a, PLATES[1] - SHARE * b)) if own else (lambda a, b: None)
    e = min(0.9, r * 0.5)
    prof = [(skirt, y0, 0.75, rows(0, 0.08), mat), (0.0, y0 + 0.9, 0.95, rows(0.08, 1), mat), (0.0, y1 - 1.5, 1.0, STRAKE[::-1] if own else None, mat if own else m["trim"]), (0.32, y1 - 1.4, 1.1, STRAKE[::-1] if own else None, mat if own else m["trim"]),
            (0.32, y1 - 0.75, 1.25, STRAKE[::-1] if own else None, mat if own else m["trim"]), (0.0, y1 - 0.65, 0.95, ROUGH if own else None, mat), (-0.12, y1 - 0.2, 1.1, ROUGH if own else None, mat), (-e, y1, 1.2, None, top or m["trim"])]
    rings = _skin(x, pts, prof, tile, _off(0.05))
    c = V((plan.x, y1 + crown, (z0 + z1) / 2))
    x.new()
    for i in range(len(pts)):
        x.face([rings[-1][i], rings[-1][(i + 1) % len(pts)], c], top or m["trim"], None, [1.15, 1.15, 1.0], (0, 1, 0))
    return [x.done()]


def house(name, m, x0, x1, z0, z1, floor, sill=6.8, head=14.6, r=1.5, doors=(), shut=(), mat=None, over=1.4, posts=7.5, rails=False, base=None):
    """The wheelhouse: a low plated wall with round corners, an open band all round on thick posts, a flat roof that juts out. floor: the seats' points' height; sill,
    head: how far over it the open band begins and ends (seated eyes are at 13.4, standing ones at 17.5: then head 19); doors: gaps in the wall [(side, from,
    to)], side "left", "right" (from z to z), "front", "back" (from x to x); shut: sides plated up to the roof; posts: at most how far apart; rails: a rail on
    the roof; base: how far down its wall goes (default the floor)."""
    x, mat, plan = Mould(name), mat or m["house"], Plan((x1 - x0) / 2, z0, z1, r, r, x=(x0 + x1) / 2, step=3.0)
    pts = plan.points(_musts(doors, plan.x))
    n, y0, ys, yh, t = len(pts), floor - 0.15 if base is None else base, floor + sill, floor + head, 0.75
    own = mat["ogre_diffuse"].startswith("Barge01")
    tile = max(16.0, (ys - y0) / SHARE)
    band = (lambda a, b: (PLATES[1] - SHARE * a, PLATES[1] - SHARE * b)) if own else (lambda a, b: None)
    open_ = lambda i: any(_in(d, pts[i], pts[(i + 1) % n]) for d in doors)
    prof = [(0.25, y0, 0.8, band(0, 0.1), mat), (0.0, y0 + 0.7, 0.95, band(0.1, 1), mat), (0.0, ys - 1.15, 1.0, None, m["trim"]), (0.45, ys - 1.0, 1.1, None, m["trim"]), (0.45, ys - 0.2, 1.3, None, m["trim"]),
            (0.25, ys, 1.4, None, m["trim"]), (-t, ys, 1.2, None, m["trim"]), (-t, ys - 1.15, 0.9, None, mat), (-t, floor, 0.7, None, mat)]
    _skin(x, pts, prof, tile, 1.0, lambda j, i: open_(i))
    x.new().face([V((px - nx * (t - 0.05), floor + 0.01, pz - nz * (t - 0.05))) for px, pz, nx, nz in pts], m["deck"], None, 0.85, (0, 1, 0))
    if shut:
        full = lambda i: any(_near(s, pts[i]) and _near(s, pts[(i + 1) % n]) for s in shut) and not open_(i)
        _skin(x, pts, [(0.0, ys - 0.1, 1.0, None, mat), (0.0, yh + 0.2, 1.05, None, mat), (-t * 0.8, yh + 0.2, 0.9, None, mat), (-t * 0.8, ys - 0.1, 0.75, None, mat)], tile, 1.0, lambda j, i: not full(i))
    spots, last = [], None
    for i in range(n):                                        # a post in every round corner, at every door's edge, and between them
        corner = 0.35 < abs(pts[i][2]) < 0.94 and abs(abs(pts[i][2]) - abs(pts[i][3])) < 0.35
        edge = open_(i) != open_(i - 1)
        if (corner and not any(math.dist(pts[i][:2], pts[q][:2]) < 2.2 for q in spots)) or edge:
            spots.append(i)
    for a, b in zip(sorted(spots), sorted(spots)[1:] + [sorted(spots)[0] + n] if spots else []):
        run = [q % n for q in range(a, b + 1)]
        length = sum(math.dist(pts[p][:2], pts[q][:2]) for p, q in zip(run, run[1:]))
        k = math.ceil(length / posts) - 1
        if any(open_(q) for q in run[:-1]):
            continue
        at = 0.0
        want = [length * (j + 1) / (k + 1) for j in range(k)]
        for p, q in zip(run, run[1:]):
            d = math.dist(pts[p][:2], pts[q][:2])
            while want and at + d >= want[0]:
                spots.append(p if want[0] - at < d / 2 else q)
                want.pop(0)
            at += d
    for i in sorted(set(spots)):
        px, pz, nx, nz = pts[i]
        door = open_(i) or open_(i - 1)
        f = Frame((px - nx * 0.38, floor if door else ys - 0.1, pz - nz * 0.38), "+y", (nx, 0, nz))
        x.box(f, 0.95, 0.95, yh - f.at.y + 0.1, m["trim"], 0.0, (False, False), tone=1.05 * _off(0.06))
    _skin(x, pts, [(-t, yh + 1.0, 0.7, None, mat), (-t, yh, 0.75, None, m["trim"]), (0.12, yh, 1.0, None, m["trim"]), (0.12, yh + 1.0, 0.95, None, mat)], tile)
    y = yh + 0.95
    rings = _skin(x, pts, [(over - 0.7, y, 0.7, None, m["trim"]), (over, y + 0.08, 0.95, None, m["trim"]), (over, y + 0.62, 1.2, None, m["trim"]), (over - 0.22, y + 0.8, 1.2, None, m["roof"]), (-min(r, 2.0), y + 1.05, 1.0, None, m["roof"])], tile)
    x.new().face(rings[-1], m["roof"], None, 1.0, (0, 1, 0))
    x.new().face(rings[0], mat, None, 0.6, (0, -1, 0))
    parts = [x.done()]
    if rails:
        e = 0.3
        parts += rail(f"{name}_rail", m, [(x0 + e, y + 0.8, z0 + e), (x0 + e, y + 0.8, z1 - e), (x1 - e, y + 0.8, z1 - e), (x1 - e, y + 0.8, z0 + e)], 5.2)
    return parts


def twins(name, m, at, height=30.0, foot=(9.0, 5.0, 9.0), apart=None, r=0.62, yard=13.0, lamp_=None, stays=(), lamp=None, mat=None, splay=0.0):
    """The barges' mast: two poles side by side (across) out of a plated pyramid, a yard across them, thin stays to the given points (tub.rail). foot: the pyramid's
    width, depth and height; height: of the poles over at; yard: its length; lamp: "+z", "-z" or "both": a lamp under it; splay: how much closer the poles
    stand at their tops."""
    x, at, (w, d, h), mat = Mould(name), V(at), foot, mat or m["hull"]
    apart, tile = apart or w * 0.56, max(16.0, h / SHARE)
    lo = [at + V((a * w / 2, -0.1, b * d / 2)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    hi = [at + V((a * w * 0.2, h, b * d * 0.42)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    x.new()
    for i in range(4):
        j = (i + 1) % 4
        _facet(x, lo[j], lo[i], hi[i], hi[j], mat, tile, PLATES, (0.85, 1.1))
    x.box(Frame(at + V((0, h - 0.25, 0)), "+y", "+z"), w * 0.4 + 0.9, d * 0.84 + 0.9, 0.85, m["trim"], 0.18, tone=1.2)
    x.rect(Frame(at + V((0, -0.05, 0)), "+y", "+z"), w + 1.2, d + 1.2, [(0, 0), (0.35, 0), (0.45, -0.15)], m["trim"], 0.3, 1, tones=[0.8, 1.1, 1.2])
    top = at.y + height
    for s in (-1, 1):
        a = V((at.x + s * apart / 2, at.y + max(0.0, h * (1 - (apart / 2 - w * 0.2) / (w * 0.3))) - 0.6, at.z))
        b = V((at.x + s * (apart / 2 - splay), top, at.z))
        x.turned(a, b - a, [(0, r * 1.25), ((b - a).length * 0.5, r * 1.05), ((b - a).length, r * 0.85)], m["trim"], 8, (False, True), tones=[0.95, 1.05, 1.1])
        x.turned(a + (b - a).normalized() * 0.7, b - a, [(0, r * 1.3), (0.1, r * 1.75), (1.1, r * 1.75), (1.2, r * 1.3)], m["trim"], 8, (False, False), tones=[0.9, 1.25, 1.25, 0.9])
        for i, p in enumerate(stays):
            p = V(p)
            if (p.x - at.x) * s >= -0.5 and not (abs(p.x - at.x) < 0.5 and s < 0):
                x.pipe([b - V((0, 0.9, 0)), p], 0.17, m["iron"], 4, caps=(False, False))
                x.turned(p + V((0, -0.1, 0)), "+y", [(0, 0.42), (0.35, 0.42), (0.5, 0.2)], m["iron"], 6)
    y = top - max(1.6, height * 0.06)
    if yard:
        x.pipe([V((at.x - yard / 2, y, at.z + r * 1.1)), V((at.x + yard / 2, y, at.z + r * 1.1))], r * 0.72, m["trim"], 7, tones=[1.05, 1.05])
    parts = [x.done()]
    for i, way in enumerate({"both": ("+z", "-z"), None: ()}.get(lamp, (lamp,))):
        z = at.z + (1.9 if way == "+z" else -1.3)
        parts += globals()["lamp"](f"{name}_lamp{i}", m, (at.x, y - 1.9, z), way, (at.x, y - 0.3, at.z + r))
    return parts


def stack(name, m, at, height=14.0, r=1.2, out="-z", band=True, mat=None):
    """A barge's funnel: an upright pipe that bends over at its end (towards out), a thick band round it, its end burnt."""
    x, at, o, mat = Mould(name), V(at), _dir(out), mat or m["trim"]
    top = at + V((0, height, 0))
    path = _bent([at - V((0, 0.3, 0)), top - V((0, r * 2.2, 0)), top + o * r * 1.5], r * 1.2, 2)
    radii = [r] * len(path)
    rings, dirs = _sweep(path, radii, 10)
    tones = [0.95 - 0.5 * max(0.0, (i - 1) / (len(path) - 1)) for i in range(len(path))]
    d, c = dirs[-1], path[-1]
    lip = [[c + (p - c) * 0.76 for p in rings[-1]], [c + (p - c) * 0.72 - d * r * 1.6 for p in rings[-1]]]
    x.loft(rings + lip, mat, (False, True), tones=tones + [0.5, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
    x.turned(at - V((0, 0.05, 0)), "+y", [(0, r * 1.7), (0.4, r * 1.7), (0.5, r * 1.5)], m["trim"], 10, (False, True), tones=[0.8, 1.15, 1.2])
    if band:
        x.turned(at + V((0, height * 0.52, 0)), "+y", [(0, r), (0.05, r * 1.24), (1.1, r * 1.24), (1.15, r)], m["trim"], 10, (False, False), tones=[0.8, 1.25, 1.25, 0.9])
    x.soot.append((c + d * r * 1.5, r * 5))
    return [x.done()]


def trunk(name, m, at, w=3.2, d=3.2, height=8.0, out="-z", mat=None):
    """A square funnel of plate, its mouth cut slanting towards out."""
    x, at, o, mat = Mould(name), V(at), _dir(out), mat or m["house"]
    f = Frame(at, "+y", o)
    ring = lambda y, g, cut: [f.p(u, v, y - cut * v / d) for u, v in rrect(w + 2 * g, d + 2 * g, 0.5, 1)]
    s = d * 0.8
    x.loft([ring(-0.2, 0.3, 0), ring(0.6, 0.3, 0), ring(0.8, 0, 0), ring(height, 0, s), ring(height + 0.2, 0.22, s), ring(height + 0.7, 0.22, s), ring(height + 0.75, -0.3, s), ring(height - 2.2, -0.4, s)], mat, (False, True),
           mats=[m["trim"], m["trim"], None, None, m["trim"], m["trim"], m["hole"]], tones=[0.8, 1.0, 0.95, 0.75, 0.8, 0.9, 0.5, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.4))
    x.soot.append((at + V((0, height + 1.5, 0)) + o * d, d * 2.0))
    return [x.done()]


def cowl(name, m, at, height=5.0, r=0.9, to="+z", mat=None):
    """A ship's ventilator: a pipe out of the deck that turns its wide mouth towards to."""
    x, at, o, mat = Mould(name), V(at), _dir(to), mat or m["house"]
    path = _bent([at - V((0, 0.2, 0)), at + V((0, height, 0)), at + V((0, height, 0)) + o * r * 1.9], r * 1.6, 3)
    radii = [r + (r * 0.95) * max(0.0, (i - 2) / (len(path) - 3)) ** 1.5 for i in range(len(path))]
    rings, dirs = _sweep(path, radii, 10)
    d, c = dirs[-1], path[-1]
    lip = [[c + (p - c) * 1.12 + d * 0.15 for p in rings[-1]], [c + (p - c) * 1.1 + d * 0.5 for p in rings[-1]], [c + (p - c) * 0.88 + d * 0.5 for p in rings[-1]], [c + (p - c) * 0.6 - d * r * 1.4 for p in rings[-1]]]
    x.loft(rings + lip, mat, (False, True), tones=[0.85] + [1.0] * (len(rings) - 1) + [1.2, 1.35, 1.1, 0.3], caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
    x.turned(at - V((0, 0.05, 0)), "+y", [(0, r * 1.6), (0.35, r * 1.6), (0.45, r * 1.4)], m["trim"], 10, (False, True), tones=[0.8, 1.15, 1.2])
    return [x.done()]


def bitts(name, m, at, along="+z", size=1.0):
    """A pair of mooring posts on their plate."""
    x, at, d = Mould(name), V(at), _dir(along)
    x.box(Frame(at - V((0, 0.05, 0)), "+y", d), 2.0 * size, 5.2 * size, 0.45 * size, m["trim"], 0.12)
    for s in (-1, 1):
        x.turned(at + d * s * 1.45 * size, "+y", [(0.3, 0.72 * size), (2.3 * size, 0.72 * size), (2.4 * size, 1.05 * size), (2.8 * size, 1.05 * size), (2.95 * size, 0.7 * size)], m["trim"], 9, (False, True), tones=[0.8, 1.05, 1.2, 1.3, 1.3])
    return [x.done()]


def fender(name, m, frame, r=2.2, rope=None):
    """An old tyre hung over the side for a fender: frame: tub.side(z, y, side); rope: the point it hangs from (tub.rail)."""
    x, f, q = Mould(name), frame, r * 0.36
    mid = f.p(0, 0, q * 0.9 + 0.1)
    rings = []
    for i in range(14):
        a = math.tau * i / 14
        c = f.across * math.cos(a) + f.up * math.sin(a)
        rings.append([mid + c * (r - q + q * math.cos(b) * 0.95) + f.out * q * math.sin(b) * 1.05 for b in (math.tau * (j + 0.5) / 6 for j in range(6))])
    x.loft(rings + [rings[0]], m["rubber"], (False, False), side=[1.0, 1.15, 1.2, 1.0, 0.8, 0.8])
    if rope is not None:
        x.pipe([mid + f.up * (r - q * 0.4), V(rope) + f.out * 0.9 - V((0, 0.4, 0)), V(rope)], 0.2, m["rope"], 5, 0.6)
    return [x.done()]


def shelf(name, m, side, wall, out, z0, z1, y, arms=None, drop=4.6, mat=None):
    """The Dromedary's flat guard along the hull's side over its wheels: a thick shelf with a turned-down edge on cut brackets. side: 1 the +x side, -1 the -x side;
    wall, out: how far from the middle it begins and ends; y: its top; arms: the brackets' z (default one near each end); drop: how far they reach down."""
    x, s, mat = Mould(name), 1 if side > 0 else -1, mat or m["trim"]
    a, b = sorted((s * (wall - 0.3), s * out))
    f = Frame(((a + b) / 2, y - 0.6, (z0 + z1) / 2), "+y", "+z")
    x.box(f, b - a, z1 - z0, 0.6, mat, 0.14, tone=1.12)
    x.bar((s * (out - 0.25), y - 0.95, z0), (s * (out - 0.25), y - 0.95, z1), 0.5, 1.5, mat, tones=[1.2, 1.2])
    for z in (z0 + 0.25, z1 - 0.25):
        x.bar((s * (wall - 0.2), y - 0.85, z), (s * (out - 0.45), y - 0.85, z), 0.5, 1.2, mat, tones=[1.0, 1.0])
    for z in arms if arms is not None else (z0 + 1.6, z1 - 1.6):
        shape = [(wall - 0.2, y - 0.5), (out - 0.6, y - 0.5), (out - 0.6, y - 1.6), (wall + (out - wall) * 0.3, y - drop), (wall - 0.2, y - drop)]
        x.loft([[(s * u, v, z + w) for u, v in shape] for w in (-0.35, 0.35)], mat, side=[1.0, 1.1, 1.2, 1.2, 1.0])
    return [x.done()]


def leaf(name, m, frame, w, h, thick=1.1, ribs=None, cleats=0, mat=None, inner=None):
    """A ramp, a gate or a door's leaf: frame is the middle of its lower edge on its inner side, out the way its outside looks: plates between ribs in a frame outside,
    chequer plate (cleats across it for hooves and wheels) inside."""
    x, f, mat, t = Mould(name), frame, mat or m["hull"], thick
    e = min(1.3, w * 0.08)
    _facet(x, f.p(-w / 2 + 0.2, 0.2, t * 0.55), f.p(w / 2 - 0.2, 0.2, t * 0.55), f.p(w / 2 - 0.2, h - 0.2, t * 0.55), f.p(-w / 2 + 0.2, h - 0.2, t * 0.55), mat, max(16.0, h / SHARE))
    x.new().face([f.p(-w / 2 + 0.2, 0.2, 0.2), f.p(-w / 2 + 0.2, h - 0.2, 0.2), f.p(w / 2 - 0.2, h - 0.2, 0.2), f.p(w / 2 - 0.2, 0.2, 0.2)], inner or m["deck"], None, 0.95, -f.out)
    for u in (-w / 2 + e / 2, w / 2 - e / 2):
        x.bar(f.p(u, 0, t / 2), f.p(u, h, t / 2), t, e, m["trim"], f.across, tones=[1.0, 1.15])
    for v in (e / 2, h - e / 2):
        x.bar(f.p(-w / 2 + e, v, t / 2), f.p(w / 2 - e, v, t / 2), t, e, m["trim"], f.up, tones=[1.1, 1.1])
    n = max(1, round(w / 6.5)) - 1 if ribs is None else ribs
    for i in range(n):
        u = -w / 2 + w * (i + 1) / (n + 1)
        x.bar(f.p(u, e, t * 0.75), f.p(u, h - e, t * 0.75), t * 0.55, 0.8, m["trim"], f.across, tones=[1.05, 1.15])
    for i in range(cleats):
        v = h * (i + 0.8) / (cleats + 0.6)
        x.bar(f.p(-w / 2 + e, v, 0.05), f.p(w / 2 - e, v, 0.05), 0.5, 0.6, m["iron"], f.up, tones=[1.2, 1.2])
    return [x.done()]


def rail(name, m, points, height=6.0, spacing=8.0, size=0.3, wires=2):
    """A barge's thin rail along game points (the stanchions' feet)."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            p = a.lerp(b, i / n)
            x.turned(p, up, [(0, size * 2.2), (0.25, size * 2.2), (0.3, size), (height, size)], m["trim"], 6, tones=[0.8, 1.15, 0.95, 1.1])
        for q in range(wires):
            t = 1 - q / wires
            x.pipe([a + up * height * t, a.lerp(b, 0.5) + up * (height * t - RNG.uniform(0, 0.2)), b + up * height * t], size * 0.85, m["trim"], 6, 1.0, 1, (True, True), tones=[1.15, 1.15])
    return [x.done()]


def ladder(name, m, a, b, width=4.4, out=None, step=2.7):
    """A ladder from a (its foot) to b: two stringers, round rungs; out: the way the climber's back looks (default +z)."""
    a, b, x = V(a), V(b), Mould(name)
    d, long = (b - a).normalized(), (b - a).length
    o = _dir(out or "+z")
    o = (o - d * o.dot(d)).normalized()
    u = d.cross(o)
    for k in (-1, 1):
        x.bar(a + u * k * width / 2, b + u * k * width / 2, 0.42, 0.75, m["trim"], o, tones=[1.0, 1.15])
    for i in range(max(1, round(long / step))):
        x.turned(a + d * long * (i + 0.5) / max(1, round(long / step)) - u * width / 2, u, [(0, 0.25), (width, 0.25)], m["iron"], 5, (False, False), tones=[1.2, 1.2])
    return [x.done()]


def materials(iron="brown", house="blue", tint=None):
    """The yard's materials. iron, the hulls' plate: "brown" (the barges' own), "umber" (less red, a dusty dark brown), "tar" (darker, for what lies in
    the water); house, the old paint on houses, casings, cowls and lids: "blue" (blue-grey, flaking to the rust), "sand", "bone", or
    "iron" (none, the hull's own plate)."""
    hull = tint or {"brown": (0.88, 0.97, 0.98), "umber": (0.79, 0.88, 0.96), "tar": (0.50, 0.62, 0.68)}[iron]
    sheet = lambda name, tile, k: T(name, "Barge01_DIF.dds", tile, "Barge01_NML.dds", rough=0.8, tint=tuple(k * q for q in hull))
    paints = {"blue": (0.385, 0.405, 0.415), "sand": (0.52, 0.45, 0.37), "bone": (0.66, 0.615, 0.545)}
    rust = lambda name, k, tile: T(name, "Corrosion_C_12.dds", tile, "Corrosion_C_12_n.dds", rough=0.85, tint=(0.375 * k, 0.315 * k, 0.285 * k))
    walls = sheet("House", 26, 1.05) if house == "iron" else T("House", "Scratch_C_13.dds", 26, "Scratch_C_13_n.dds", rough=0.9, tint=paints[house])
    return {
        "hull": sheet("Hull", 26, 1.0), "house": walls, "patch": rust("Patch", 0.82, 14), "trim": rust("Trim", 0.66, 11),
        "roof": T("Roof", "CraftPanel_DIF.dds", 34, "CraftPanel_NML.dds", rough=0.9, tint=(0.375, 0.34, 0.31)),
        "panel": T("Panel", "CraftPanel_DIF.dds", 40, "CraftPanel_NML.dds", rough=0.9, tint=(0.50, 0.415, 0.36)),
        "deck": T("Deck", "Diamondplate2.dds", 6, rough=0.85, tint=(0.52, 0.455, 0.405)),
        "iron": rust("Iron", 0.58, 9), "frame": rust("Frame", 0.7, 12), "raw": rust("Raw", 1.15, 9), "burnt": rust("Burnt", 1.0, 9),
        "paint": T("Paint", "Scratch_C_13.dds", 22, "Scratch_C_13_n.dds", rough=0.9, tint=paints.get(house, paints["blue"])),
        "accent": T("Accent", "Scratch_C_13.dds", 15, "Scratch_C_13_n.dds", rough=0.9, tint=(0.72, 0.67, 0.58)),
        "yellow": T("Yellow", "METAL0059.dds", 10, "METAL0059_n.dds", rough=0.9, tint=(0.60, 0.58, 0.56)),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.72, 0.72, 0.70)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.46, 0.42, 0.45)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.42, 0.50, 0.58)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.60, 0.62, 0.66)),
        "rope": T("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.66, 0.70, 0.80)),
        "rubber": T("Rubber", "Corrosion_C_12.dds", 6, "Corrosion_C_12_n.dds", rough=0.95, tint=(0.165, 0.158, 0.158)),
        "hole": T("Hole", "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.30, 0.27, 0.26)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.35, bump=False, tint=(0.36, 0.40, 0.41)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.92, 0.89, 0.83)),
    }


# --- all together ---------------------------------------------------------------------------------------------------------------------------

def moved(parts, x=0.0, y=0.0, z=0.0, turn=0.0):
    """The parts moved by game units, after a turn about the vehicle's upright axis (degrees, to the left): a group built round the origin."""
    parts = flat(parts)
    for ob in parts:
        ob.matrix_world = Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ ob.matrix_world
    return parts


def flat(parts):
    out = []
    for p in parts:
        out.extend(flat(p)) if isinstance(p, (list, tuple)) else out.append(p)
    return out


DUST = (1.05, 1.0, 0.91)      # the colour of the dust, as a share of its brightness
CLEAN = ("Lamp", "Glass")


def _weather(low, high, seed, soot, oil):
    """How the years lie on a point: its game place, its normal and its material's name to a factor each of red, green and blue."""
    def fn(p, n, name):
        if name.startswith(CLEAN):
            return 1.0, 1.0, 1.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / 11 + seed, p[1] / 11, p[2] / 11)))
        fine = 0.5 + 0.5 * noise.noise(V((p[0] / 3.4 + seed, p[1] / 6.0, p[2] / 3.4)))
        base = (0.72 + 0.28 * t) * (1.08 - 0.34 * k) * (1.05 - 0.2 * fine)
        up = max(0.0, n[1] - 0.3) / 0.7
        dust = min(1.0, up * (0.35 + 0.7 * k) + (1 - t) * 0.4)
        base *= 1 + 0.24 * up * (0.3 + 0.8 * k) - 0.16 * max(0.0, -n[1])
        c = [base * (1 + (d - 1) * dust) for d in DUST]
        if not name.startswith("Burnt"):
            s = 0.0
            for x, y, z, r in soot:
                q = 1 - math.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) / r
                s = max(s, q) if q > 0 else s
            c = [v * (1 - 0.62 * min(1.0, s * 1.5)) for v in c]
        o = 0.0
        for x, y, z, r in oil:
            q = 1 - math.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) / r
            o = max(o, q) if q > 0 else o
        o = min(1.0, o * 1.5) * (0.5 + 0.7 * fine)
        return tuple(v * (1 - w * min(1.0, o)) for v, w in zip(c, (0.42, 0.46, 0.50)))
    return fn


def export(ob, prefix, path, weather):
    """blendkit.export_tiled with the kit's tones and a weather that knows which way a face looks. Returns the materials used."""
    me = ob.data
    me.calc_loop_triangles()
    normals, ao = [c.vector for c in me.corner_normals], me.color_attributes.get("ao")
    shifts, deltas, own, tones = (me.attributes.get(k) for k in ("uv_shift", "shade_delta", "uv_own", "tone"))
    groups = {}
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat.name, ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        over = sum((normals[i] for i in tri.loops), V()).dot(fn) <= 0.02
        for loop in tri.loops:
            co, n = me.vertices[me.loops[loop].vertex_index].co, fn if over else normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = tuple(own.data[loop].vector[:2]) if own is not None and own.data[loop].vector[2] > 0.5 else project(p, face, mat["tile"])
            if shifts is not None:
                uv = tuple(a + b for a, b in zip(uv, shifts.data[tri.polygon_index].vector))
            deep = 0.42                                                          # dark in the folds
            shade = (1.0 if ao is None or mat.name.startswith(CLEAN) else deep + (1 - deep) * ao.data[loop].color[0]) * (1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0))
            tone = tuple(tones.data[loop].vector) if tones is not None else (1, 1, 1)
            tone = tone if sum(tone) > 1e-4 else (1, 1, 1)
            colour = tuple(int(round(255 * min(1.0, max(0.0, shade * t * d * k)))) for t, d, k in zip(mat["tint"], weather(p, nn, mat.name), tone)) + (255,)
            key = (*(round(c, 4) for c in p), *(round(c, 3) for c in nn), *(round(c, 5) for c in uv), colour)
            if key not in index:
                index[key] = len(verts)
                verts.append((p, nn, uv, colour))
            idx.append(index[key])
    subs = []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        subs.append((prefix + name, tangents(verts, idx), idx))
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(subs))
    print(f"wrote {path}: {len(me.loop_triangles)} triangles in {len(subs)} materials")
    icons_due(ob, path)
    return [bpy.data.materials[name] for name in groups]


def finish(name, parts, path, prefix, low=None, high=None, samples=48, seed=0.0):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), varies, bakes and exports them as path, the materials
    named prefix + name; low..high: from which height to which the dirt of the ground fades (default the lower half). Soot settles round the
    exhausts' mouths and oil under the engines by themselves. Returns the materials used, for blendkit.write_tiled_materials (the lists of
    several meshes added up)."""
    parts = flat(parts)
    bpy.context.view_layer.update()
    spots = {"soot": [], "oil": []}
    for ob in parts:
        if ob.type != "MESH" or ob.data.attributes.get("shade_delta") is None:
            fk.apply(ob)
            vary(ob, RNG, (0.84, 1.0))
        for kind, found in spots.items():
            v = list(ob.get(kind, ()))
            for i in range(0, len(v), 4):
                q = ob.matrix_world @ B(v[i:i + 3])
                found.append((-q.x, q.z, q.y, v[i + 3]))
    body = join(name, parts, 50)
    bake_vertex_ao(body, samples)
    ys = [v.co.z for v in body.data.vertices]
    low, high = min(ys) if low is None else low, min(ys) + 0.5 * (max(ys) - min(ys)) if high is None else high
    return export(body, prefix, path, _weather(low, high, seed, spots["soot"], spots["oil"]))
