"""The standard parts of the engine-builders: a town by the oil wells that casts pistons and believes in them. The engine is the vehicle, far too big and
in the open; round it blunt shells of riveted plate like boilers and cisterns; people find a place on the machine. The sign it is known by: THE DOUBLE
LINE OF RIVETS along a rolled seam, THE SLANTING-CUT STUB of every exhaust, THE ROUNDED RECTANGLE of every mouth, hatch, slit and seat.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blendkit import reset, write_tiled_materials
    from dieselkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("slate", "cream")               # the shells' paint: "slate", "soot", "cream", "ochre" or the bare "steel"; m["other"] is the second
    parts, body = [], [(-22, 5.4, -2.2, 8.6, 2.8), (-17, 6.8, -2.4, 11, 3), (16, 6.8, -2.4, 11, 3)]      # (z, half width, bottom, top, squareness)
    for x in (-4.6, 4.6):
        parts += girder(f"girder{x}", m, (x, -4.3, -24), (x, -4.3, 21), "M")                             # two girders carry it
    parts += shell("body", m, body, 4, openings=[(-15.5, -5.5, 42, 138)], front="flat", other=(3,))      # a boiler, its cockpit on top, one course swapped
    parts += mouth("mouth", m, Frame((0, 4.3, 16.6), "+z"), 13.5, 16.5)                                  # the radiator is its face
    for s in (-1, 1):                                                                                    # five pots out of each flank, stubs upwards
        parts += bank(f"bank{s}", m, (s * 7.6, 5, -5), (s * 7.6, 5, 14), 5, up=(s * 0.9, 0.44, 0), out="+y", back="-z")
        parts += port(f"port{s}", m, on(body, -11, 90 - s * 75))                                         # what sits on a shell's skin: on()
        for z in (-15, 15):
            parts += spat(f"spat{s}{z}", m, (s * 13, -5, z), 5.6, 5, stay=s * 6.8)                       # round the wheel's middle, inside over the tread
    parts += seat("driver", m, (0, -1.4, -12.6)) + helm("helm", m, (0, -1.4, -12.6), -4.8)               # at the seat's point of the .cs
    parts += gauges("gauges", m, (0, 9.6, -5), "-z", r=0.8) + search("search", m, (-3, 15.2, 9))
    parts += stack("stack", m, (0, 9.5, -19), 13, 1.3, mat=m["other"], stripe=True) + drum("fuel", m, (0, 2.6, -25.4), "+x", 3, 11, cradle=False)
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)           # used + used2 + ... when there are several meshes

A shape the kit lacks is made in its manner with Mould (loft, turned, rect, box, bar, pipe, flange, rivet, bolt, stub), whose faces carry their wear.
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
Body = fk.Body          # Body(sections).at(z, angle), .normal(z, angle): where a shell's skin is (angle 0 the +x side, 90 the top), to bolt things on it

# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
S, M, L = 1.4, 2.2, 3.2                 # the beams' sections
SIZES = {"S": S, "M": M, "L": L}
PITCH = 8.0                             # a panel's width
PLATE = 0.55                            # a shell's plate
LAP = 0.42                              # how far every second course of a shell stands proud
CORNER = 0.25                           # a rounded rectangle's corner, as a share of its smaller side
RIVET = 0.28                            # a rivet's radius


def reseed(n):
    """Starts the kit's own chance anew (dents, shades), so that a build gives the same model every time."""
    RNG.seed(n)


FINISHES = ("slate", "soot", "cream", "ochre", "steel")
_PAINTS = {"slate": (0.372, 0.37, 0.358), "soot": (0.245, 0.24, 0.245), "cream": (0.70, 0.655, 0.58), "ochre": (0.60, 0.485, 0.345)}
_SECOND = {"slate": "cream", "soot": "ochre", "cream": "slate", "ochre": "soot", "steel": "soot"}


def materials(paint="slate", other=None):
    """The engine-builders' materials: black oily machinery and worn paint. paint is the shells' finish: "slate" (faded slate blue), "soot" (black),
    "cream" (dirty cream), "ochre" (dull ochre), all chipped to the dark metal, or "steel" (bare, scoured, light grey); other: the second one,
    for one or two parts taken from another machine (default: the one that goes with it)."""
    def shell(name, finish):
        if finish == "steel":
            return T(name, "greywall02.dds", 24, "BoneLoop_NML.dds", rough=0.7, tint=(0.56, 0.55, 0.52))
        return T(name, "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.85, tint=_PAINTS[finish])
    oily = lambda name, k, tile=15: T(name, "steel.png", tile, own=True, rough=0.55, tint=(0.99 * k, 0.975 * k, 0.965 * k))
    cast = lambda name, tint, tile, rough=0.85: T(name, "BoneLoop_DIF_WHITE_HI.dds", tile, "BoneLoop_NML.dds", rough=rough, tint=tint)
    return {
        "paint": shell("Shell", paint), "other": shell("Other", other or _SECOND[paint]),
        "accent": T("Accent", "Scratch_C_13.dds", 15, "Scratch_C_13_n.dds", rough=0.9, tint=_PAINTS["soot" if paint == "cream" else "cream"]),
        "yellow": T("Yellow", "METAL0059.dds", 10, "METAL0059_n.dds", rough=0.9, tint=(0.60, 0.58, 0.56)),
        "iron": oily("Iron", 0.68), "frame": oily("Frame", 0.76, 18), "deck": oily("Deck", 0.70, 21),
        "alu": cast("Alu", (0.62, 0.69, 0.75), 11, 0.75), "raw": cast("Raw", (0.52, 0.595, 0.67), 9, 0.7), "burnt": cast("Burnt", (0.80, 0.89, 0.965), 9, 0.95),
        "mesh": T("Mesh", "metalstep.dds", 7, rough=0.9, tint=(0.74, 0.71, 0.68)), "core": T("Core", "metalstep.dds", 3.4, rough=0.95, tint=(0.50, 0.48, 0.46)),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.62, 0.62, 0.60)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.42, 0.385, 0.42)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.36, 0.48, 0.60)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.50, 0.53, 0.58)),
        "rope": T("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.43, 0.43, 0.45)),
        "rubber": T("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.62, 0.62, 0.62)),
        "hole": T("Hole", "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.34, 0.31, 0.30)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.35, bump=False, tint=(0.36, 0.40, 0.41)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.92, 0.89, 0.83)),
    }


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


def on(body, z, angle, lift=LAP, up=None):
    """The Frame on the skin of a shell or a hull (its sections, or a Body) at z and angle: 0 the +x side, 90 the top, 180 the -x side, 270 the bottom.
    lift: over the low courses; every second one stands LAP proud, so with less a part may drown in the plate."""
    body = body if isinstance(body, fk.Body) else fk.Body(body)
    n = body.normal(z, angle)
    return Frame(body.at(z, angle, lift), n, up if up is not None else ((0, 1, 0) if abs(n.y) < 0.8 else (0, 0, 1)))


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

    def stub(self, at, out, m, length=4.0, r=0.85, back=(0, 0, -1), sweep=1.0, sides=8, flare=1.22, flange=True, tone=1.0, squash=0.82, root=ROOT):
        """The exhaust stub: out of a flange at at, swept towards back, wider at its mouth, which is cut slanting (square to out) and burnt. root:
        its tone where it begins (HEAT when it goes on from a pipe)."""
        at, o, bk = V(at), _dir(out), _dir(back)
        bk = (bk - o * bk.dot(o))
        bk = bk.normalized() if bk.length > 1e-3 else _axes(o)[0]
        end = (o + bk * sweep).normalized()
        path = [at, at + o * length * 0.34, at + o * length * 0.34 + end * length * 0.72]
        third = o.cross(bk).normalized()

        def ring(c, d, q, cut=0.0, shift=0.0):
            x = (bk - d * bk.dot(d)).normalized()
            pts = []
            for i in range(sides):
                a = math.tau * (i + 0.5) / sides
                e = x * math.cos(a) * q + third * math.sin(a) * q * squash
                p = c + e + d * shift
                p -= d * (e.dot(o) / max(0.45, d.dot(o))) * cut
                pts.append(p)
            return pts
        mid = (o + end).normalized()
        big = r * flare
        rings = [ring(path[0], o, r * 0.92), ring(path[1], mid, r), ring(path[1].lerp(path[2], 0.62), end, r * (1 + (flare - 1) * 0.62), 0.75),
                 ring(path[2], end, big, 1), ring(path[2], end, big * 0.76, 1), ring(path[2], end, big * 0.66, 1, -r * 1.5)]
        self.loft(rings, m["burnt"], (False, True), tones=[_mul(c, tone) for c in (root, HEAT, ASH, SOOT, LIP)] + [0.1], caps_mat=(None, m["hole"]), caps_tone=(1, 0.6))
        if flange:
            self.turned(at - o * 0.05, o, [(0, r * 1.5), (0.42, r * 1.5), (0.5, r * 1.36)], m["iron"], sides, (False, True), tones=[0.8, 1.1, 1.0])
        self.soot.append((path[2] + end * r * 2.2, r * 5.5))
        return path[2]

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


# --- the engines ----------------------------------------------------------------------------------------------------------------------------

def _cylinder(out, m, foot, up, side, r, h, fins=5, limit=None, pushrod=True, tone=1.0):
    """One pot: an iron barrel with deep fins, an aluminium head of two thick fins and its valve box. side: the exhaust's side."""
    f = Frame(foot, up, V(side) * -1)           # the frame's up points away from the exhaust
    dirt = _off(0.08) * tone
    out.turned(foot, up, [(-0.1, r * 1.18), (h * 0.07, r * 1.18), (h * 0.1, r), (h * 0.66, r)], m["iron"], 8, (False, False), tones=[0.7, 0.95, 0.62, 0.62], shade=dirt, start=0.39)
    a, b = h * 0.13, h * 0.62
    step = (b - a) / fins
    room = lambda t: 1.44 * r if limit is None else min(1.44 * r, limit(t))
    for i in range(fins):
        t = a + step * (i + 0.2)
        q, th = room(t) * _off(0.025), step * 0.46
        shape = rrect(q * 2, q * 2, q * 0.62, 1)
        if RNG.random() < 0.3:      # a corner knocked off
            k = RNG.randrange(8)
            shape[k] = (shape[k][0] * 0.8, shape[k][1] * 0.8)
        lean = RNG.uniform(-0.05, 0.05) * step
        ring = lambda d, g: [f.p(x * g, y * g, d + lean * x) for x, y in shape]
        out.loft([ring(t, 1), ring(t + th, 1)], m["iron"], tones=[0.85, 1.12], shade=dirt * _off(0.12), caps_tone=(0.6, 0.86))
    for i, (t, th, g) in enumerate(((h * 0.65, h * 0.055, 1.02), (h * 0.735, h * 0.075, 1.06))):
        q = room(t) * g
        shape = rrect(q * 2, q * 2, q * 0.62, 1)
        out.loft([[f.p(x, y, t) for x, y in shape], [f.p(x, y, t + th) for x, y in shape]], m["alu"], tones=[0.8, 1.05], shade=dirt * _off(0.08), caps_tone=(0.55, 0.92))
    q = room(h * 0.8)
    out.rect(f, q * 1.15, q * 1.75, [(h * 0.80, 0), (h * 0.93, -0.02 * q), (h * 0.985, -0.22 * q)], m["alu"], q * 0.4, 1, tones=[0.7, 1.0, 1.14], shade=dirt, caps_tone=(1, 1.06), v=-q * 0.05)
    if pushrod:
        out.pipe([f.p(-q * 0.42, q * 1.0, 0.0), f.p(-q * 0.42, q * 0.86, h * 0.8)], r * 0.17, m["raw"], 4, caps=(False, False), tones=[0.8, 0.95])
    return f, q


def bank(name, m, a, b, n, up="+y", out=None, radius=None, height=None, exhaust="stubs", back=None, fins=5, case=True, rail=True, tail=None, stub=None, feet=0.0):
    """A row of n pots standing along up on a cast case between a and b (the line on which they stand, its whole length). out: the exhaust's side
    (default: the side the bank leans to, or +x). radius: a pot's (a third of the pitch), height: from the line to the valve box's top.
    exhaust: "stubs" (one a pot, swept towards back), "manifold" (a pipe from each into a thick pipe along the row, open at the end back points
    to, or leading on through the game points tail) or None. case: the cast trough under them, with a buttress between the pots; feet: how far its
    buttresses reach down. Look down on it: the pots' heads are aluminium, the rest iron."""
    a, b, up = V(a), V(b), _dir(up)
    d, length = (b - a).normalized(), (b - a).length
    pitch = length / n
    r = pitch * 0.325 if radius is None else radius
    h = r * 5.0 if height is None else height
    if out is None:
        o = V((up.x, 0, up.z)) if abs(up.y) < 0.98 else V((1, 0, 0)) if abs(d.x) < 0.7 else V((0, 0, -1))
    else:
        o = _dir(out)
    o = o - d * o.dot(d)
    o = (o - up * o.dot(up)).normalized()
    bk = _dir(back) if back is not None else (d if d.z < -0.3 else d * -1)
    x = Mould(name)
    if case:
        w, deep = r * 3.1, r * 1.9
        f = Frame(a, d, up)
        x.loft([[f.p(u, v - deep / 2 + 0.02, z) for u, v in rrect(w, deep, r * 0.6, 2)] for z in (0.0, length)], m["iron"], tones=[0.95, 0.95])
        for z in (0.0, length):
            x.rect(Frame(f.p(0, -deep / 2, z), d * (1 if z else -1), up), w, deep, [(-0.5, 0.22), (0.1, 0.22), (0.22, 0.05)], m["iron"], r * 0.6, 2, tones=[0.8, 1.1, 1.1], caps_tone=(1, 0.8))
        for i in range(n + 1):
            for s in (-1, 1):
                z = min(max(pitch * i, 0.45), length - 0.45)
                p = lambda u, v, e: f.p(s * u, v, z + e)
                side = [(w / 2 - 0.1, 0.35), (w / 2 + r * 0.55, -deep * 0.35), (w / 2 + r * 0.55, -deep - feet), (w / 2 - 0.4, -deep - feet)]
                t = r * 0.17
                x.loft([[p(u, v, -t) for u, v in side], [p(u, v, t) for u, v in side]], m["iron"], tones=[1.0, 1.0], shade=_off(0.1), side=[1.2, 1.1, 0.8, 0.8])
        x.oil.append((tuple(a.lerp(b, 0.25) - up * deep), r * 5))
        x.oil.append((tuple(a.lerp(b, 0.75) - up * deep), r * 5))
    ports = []
    for i in range(n):
        foot = a + d * pitch * (i + 0.5)
        f, q = _cylinder(x, m, foot, up, o, r, h, fins)
        ports.append(foot + up * h * 0.73 + o * q * 0.95)
    if exhaust == "stubs":
        ln, rr = (r * 2.9, r * 0.62) if stub is None else stub
        for p in ports:
            x.stub(p, (o + up * 0.12).normalized(), m, ln * _off(0.05), rr, bk + up * 0.12, 1.0, tone=_off(0.08))
    elif exhaust == "manifold":
        rr, off, drop = r * 0.62, r * 2.0, h * 0.30
        line = [p + o * off - up * drop for p in ports]
        for p, q in zip(ports, line):
            x.pipe([p - o * 0.2, p + o * off * 0.8, q], r * 0.46, m["burnt"], 7, r * 1.1, 2, (False, False), tones=[ROOT, HEAT])
            x.turned(p - o * 0.1, o, [(0, r * 0.72), (0.4, r * 0.72), (0.46, r * 0.6)], m["iron"], 7, (False, True), tones=[0.8, 1.1, 1.0])
        first, last = (line[0], line[-1]) if (line[-1] - line[0]).dot(bk) > 0 else (line[-1], line[0])
        e = (last - first).normalized()
        run = [first - e * pitch * 0.45, last + e * pitch * 0.5] + ([V(p) for p in tail] if tail else [last + e * pitch * 0.9])
        x.pipe(run, rr, m["burnt"], 9, tones=[_mix(ROOT, HEAT, 0.6), HEAT], caps=(True, tail is not None), flanges=(0.02, min(0.96, (last - first).length / max(1e-6, sum((q - p).length for p, q in zip(run, run[1:]))) + 0.12)), ftone=0.75, fmat=m["iron"])
        if not tail:
            x.stub(run[-1], e, m, r * 2.4, rr * 1.02, o * 0.6 + V((0, 0.5, 0)), 0.45, flange=False, root=HEAT)
    if rail:
        q = -o * r * 1.25 + up * h * 0.86
        x.pipe([a + q + d * pitch * 0.2, b + q - d * pitch * 0.2], r * 0.2, m["raw"], 5, tones=[0.75, 0.75])
    return [x.done()]


def vee(name, m, a, b, n, angle=32.0, up="+y", radius=None, height=None, exhaust="stubs", back=None, fins=5, spread=None, **k):
    """Two banks leaning angle degrees to either side on one case: a and b the line between them where the pots would meet the case's middle."""
    a, b, up = V(a), V(b), _dir(up)
    d = (b - a).normalized()
    side = up.cross(d).normalized()
    r = (b - a).length / n * 0.325 if radius is None else radius
    s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    spread = r * 1.5 if spread is None else spread
    parts, deep, w = [], r * 2.4, spread * 2 + r * 2.9
    x = Mould(f"{name}_case")
    f = Frame(a, d, up)
    length = (b - a).length
    shape = [(w * 0.5, -deep * 0.5), (w * 0.5, -0.2 * r), (w * 0.5 - r * 1.2, r * 0.75), (-w * 0.5 + r * 1.2, r * 0.75), (-w * 0.5, -0.2 * r), (-w * 0.5, -deep * 0.5), (-w * 0.28, -deep), (w * 0.28, -deep)]
    x.loft([[f.p(u, v, z) for u, v in shape] for z in (0, length)], m["iron"], side=[1.0, 1.1, 0.9, 1.1, 1.0, 0.75, 0.6, 0.75])
    for z, way in ((0, -1), (length, 1)):
        x.loft([[f.p(u * g, v * g, z + way * t) for u, v in shape] for t, g in ((-0.6, 1.06), (0.1, 1.06), (0.3, 0.98))], m["iron"], tones=[0.8, 1.1, 1.1], caps_tone=(0.8, 0.8))
    x.oil.append((tuple(a.lerp(b, 0.5) - up * deep), w))
    parts.append(x.done())
    for i, q in enumerate((1, -1)):
        o = side * q
        lean = (up * c + o * s).normalized()
        off = o * spread + up * r * 0.05
        parts += bank(f"{name}_{i}", m, a + off, b + off, n, lean, o, r, height, exhaust, back, fins, False, i == 0, **k)
    return parts


def star(name, m, at, axis, radius, n=7, fins=4, collector=True, tail=None, start=90.0, nose=True, deep=1.0):
    """A radial engine: n pots round a crankcase, radius to their valve boxes, the crankcase's nose looking along axis; behind them a collector
    ring whose outlet leaves towards tail (a direction, default down and back). start: where the first pot stands, degrees from the across."""
    at = V(at)
    ex, ey, w = _axes(axis)
    x, R = Mould(name), radius
    r, rc = min(R * 0.155, R * math.sin(math.pi / n) * 0.36), R * 0.34
    wide = r * 1.75 * deep
    x.turned(at, w, [(-wide * 1.25, rc * 0.7), (-wide * 1.1, rc * 1.0), (wide * 0.95, rc * 1.0), (wide * 1.05, rc * 1.1), (wide * 1.35, rc * 1.1), (wide * 1.45, rc * 0.94), (wide * 1.9, rc * 0.62), (wide * 2.1, rc * 0.36)],
             m["alu"], 14, tones=[0.6, 0.72, 0.8, 1.0, 1.08, 0.95, 1.05, 1.0], caps_tone=(0.5, 0.9))
    for i in range(n):
        a = math.tau * (i + 0.5) / n + math.radians(start)
        x.bolt(at + w * wide * 1.36 + (ex * math.cos(a) + ey * math.sin(a)) * rc * 1.0, w, m["raw"], r * 0.24)
    if nose:
        x.turned(at + w * wide * 1.9, w, [(0, rc * 0.36), (wide * 0.7, rc * 0.36), (wide * 0.72, rc * 0.27), (wide * 1.1, rc * 0.27)], m["raw"], 8, (False, True), tones=[0.7, 0.9, 0.8, 1.0])
    foot, big = rc * 0.93, R * 0.60
    limit = lambda t: (foot + t) * math.tan(math.pi / n) * 0.95
    ring_at = at - w * wide * 1.75
    for i in range(n):
        a = math.tau * i / n + math.radians(start)
        d, side = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        _, q = _cylinder(x, m, at + d * foot, d, -w, r, R - foot, fins, limit, False)
        for s in (-1, 1):
            x.pipe([at + w * wide * 1.15 + d * rc * 1.02 + side * s * r * 0.3, at + w * q * 0.72 + d * (R * 0.9) + side * s * r * 0.72], r * 0.15, m["raw"], 4, caps=(False, False), tones=[0.75, 1.0])
        if collector:
            p = at + d * (foot + (R - foot) * 0.74) - w * q * 0.9
            c = ring_at + d * big
            x.pipe([p, p - w * wide * 0.8, c], r * 0.45, m["burnt"], 6, r, 2, (False, False), tones=[ROOT, HEAT])
    if collector:
        k = max(18, n * 3)
        path = [ring_at + (ex * math.cos(math.tau * i / k) + ey * math.sin(math.tau * i / k)) * big for i in range(k)]
        rings = []
        for i, p in enumerate(path):
            rd = (p - ring_at).normalized()
            rings.append([p + (rd * math.cos(math.tau * (j + 0.5) / 7) + w * math.sin(math.tau * (j + 0.5) / 7)) * r * 0.62 for j in range(7)])
        x.loft(rings + [rings[0]], m["burnt"], (False, False), tones=[_mix(ROOT, HEAT, 0.6 + 0.4 * math.sin(i * 1.7)) for i in range(k)] + [_mix(ROOT, HEAT, 0.6)])
        t = _dir(tail) if tail is not None else (V((0, -1, 0)) - w * 0.6).normalized()
        flat_ = t - w * t.dot(w)
        p = ring_at + (flat_.normalized() if flat_.length > 1e-3 else -ey) * big
        x.stub(p + t * r * 0.3, t, m, r * 3.4, r * 0.66, -w, 0.8, root=HEAT)
    x.oil.append((tuple(at - V((0, rc * 1.4, 0))), R * 0.7))
    return [x.done()]


def stubs(name, m, a, b, n, out, back=None, length=4.0, radius=0.85, sweep=1.0, flange=True):
    """A row of n exhaust stubs between a and b, leaving along out and swept towards back (default: from b to a's side, or to the rear)."""
    a, b, x = V(a), V(b), Mould(name)
    d = (b - a)
    bk = _dir(back) if back is not None else (V((0, 0, -1)) if abs(d.normalized().z) > 0.3 or n == 1 else V((0, 1, 0)))
    for i in range(n):
        p = a.lerp(b, i / (n - 1)) if n > 1 else a.lerp(b, 0.5)
        x.stub(p, out, m, length * _off(0.05), radius * _off(0.03), bk, sweep, flange=flange, tone=_off(0.08))
    return [x.done()]


# --- the shells -----------------------------------------------------------------------------------------------------------------------------

def _wear(p, n, k=1.0):
    """How bare a shell's plate is: bright on the shoulders, dark below, in patches."""
    patch = noise.noise(V((p[0] / 7 + 3, p[1] / 7, p[2] / 7)))
    top = max(0.0, 1 - abs(n.y - 0.62) / 0.45)
    return (1 + 0.26 * k * top + 0.24 * k * patch) * (1 - 0.2 * k * max(0.0, -n.y))


def shell(name, m, sections, courses=None, openings=(), front="dome", back="dome", mat=None, other=(), stripes=(), dent=0.16, rivets=True, belts=True, bulge=None, da=15.0, thick=PLATE, rim=0.62):
    """The riveted shell: a round-shouldered body along z through sections [(z, half width, bottom y, top y, squareness[, x offset])], squareness 2 an
    ellipse, 3 to 4 a boiler with shoulders (as formkit.Body, which can be given instead). It is built of lapped courses (a number, or the list of
    seams' z), each seam a rolled bead with a double line of rivets behind it. openings: [(z0, z1, angle0, angle1)] cut into it, angle 0 the +x side,
    90 the top, 270 the bottom, each with a thick rolled rim: a cockpit (z0, z1, 50, 130), a doorway (z0, z1, -40, 40). front and back: "dome" (a
    dished end), "flat" (a plate behind the rim, for a mouth or a star) or "open" (one sees in). other: the courses in m["other"];
    stripes: [(z0, z1)] painted round it in the accent; on(sections, z, angle) gives the Frame for what is bolted on it."""
    body = sections if isinstance(sections, fk.Body) else fk.Body(sections)
    mat = mat or m["paint"]
    z0, z1 = body.z0, body.z1
    if courses is None:
        courses = max(1, round((z1 - z0) / 9))
    zs = list(courses) if isinstance(courses, (list, tuple)) else [z0 + (z1 - z0) * i / courses for i in range(courses + 1)]
    hollow = bool(openings) or "open" in (front, back)
    count = round(360 / da)
    angles = [90 + da * k for k in range(count)]
    parts, openings = [], [tuple(o) for o in openings]

    proud = lambda i: LAP if i % 2 and len(zs) > 2 else 0.0

    def ring(z, lift):
        return [V(body.at(z, a, lift)) for a in angles]

    def inside(z, a, more=0.9):
        for o in openings:
            w = max(1.0, body.station(z)[0])
            if o[0] - more < z < o[1] + more:
                mid, half = (o[2] + o[3]) / 2, abs(o[3] - o[2]) / 2 + math.degrees(more / w)
                if abs((a - mid + 180) % 360 - 180) < half:
                    return True
        return False

    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        x, mt = Mould(f"{name}_course{i}"), m["other"] if i in other else mat
        rows = max(1, round((zb - za) / 4.6))
        cuts = _rows(za, zb, rows, [c for s in stripes for c in s], [st[0] for st in body.st])
        seed = RNG.uniform(0, 50)
        lay, normals = [], []
        for z in cuts:
            t = (z - za) / (zb - za)
            row, nn = [], []
            for a in angles:
                n = body.normal(z, a)
                p = V(body.at(z, a, proud(i)))
                k = noise.noise(V((p.x / 5 + seed, p.y / 5, p.z / 5))) * math.sin(math.pi * t) * 2 * dent
                row.append(p + n * k)
                nn.append(n)
            lay.append(row)
            normals.append(nn)
        arc = [0.0]
        for k in range(count):
            arc.append(arc[-1] + (lay[0][(k + 1) % count] - lay[0][k]).length)
        half, tone_c = arc[-1] / 2, _off(0.07)
        x.new()
        tone = lambda j, k: _wear(lay[j][k], normals[j][k]) * tone_c
        for j in range(len(cuts) - 1):
            mid = (cuts[j] + cuts[j + 1]) / 2
            paint = m["accent"] if any(s[0] < mid < s[1] for s in stripes) else mt
            q = 1 / paint["tile"]
            for k in range(count):
                e = (k + 1) % count
                va, vb = (arc[k], arc[k + 1]) if arc[k] < half - 1e-6 else (arc[-1] - arc[k], arc[-1] - arc[k + 1])
                x.face([lay[j][k], lay[j][e], lay[j + 1][e], lay[j + 1][k]], paint, [(cuts[j] * q, va * q), (cuts[j] * q, vb * q), (cuts[j + 1] * q, vb * q), (cuts[j + 1] * q, va * q)],
                       [tone(j, k), tone(j, e), tone(j + 1, e), tone(j + 1, k)], normals[j][k] + normals[j][e])
        ends_ = [(0, -1), (len(cuts) - 1, 1)]
        if hollow:
            inner = [[p - n * thick for p, n in zip(lay[j], normals[j])] for j in (0, -1)]
            q = 1 / m["iron"]["tile"]
            for k in range(count):
                e = (k + 1) % count
                x.face([inner[0][k], inner[0][e], inner[1][e], inner[1][k]], m["iron"], [(za * q, arc[k] * q), (za * q, arc[k + 1] * q), (zb * q, arc[k + 1] * q), (zb * q, arc[k] * q)], 0.8, -(normals[0][k] + normals[0][e]))
                for (j, way), low in zip(ends_, inner):
                    x.face([lay[j][k], lay[j][e], low[e], low[k]], m["raw"], None, 0.9, (0, 0, way))
        ob = x.done()
        here = [o for o in openings if o[1] > za - 0.6 and o[0] < zb + 0.6]
        if here:
            fk.cut(ob, *[_window(f"{name}_cut", body, o, thick) for o in here], inside=m["raw"])
        parts.append(ob)

    # The seams: the proud course's rolled edge, worn bright, and two lines of rivets along it.
    x = Mould(f"{name}_seams")

    def edge(z, way, mt):
        rows = [ring(z - way * 0.05, LAP + 0.015), ring(z + way * 0.17, LAP * 0.62), ring(z + way * 0.12, -0.2)]
        keep = [k for k in range(count) if not inside(z, angles[k] + da / 2, 0.0)]
        x.loft(rows, mt, (False, False), tones=[1.2, 1.4, 0.8], skip=[k for k in range(count) if k not in keep])

    def dots(z, lift, phase, mt, gap=2.25):
        fine = [90 + 5 * k for k in range(73)]
        pts = [V(body.at(z, a, 0)) for a in fine]
        run = [0.0]
        for a, b in zip(pts, pts[1:]):
            run.append(run[-1] + (b - a).length)
        num = max(8, round(run[-1] / max(gap, run[-1] / 28)))
        k = 0
        for i in range(num):
            s = (i + phase) / num * run[-1]
            while run[k + 1] < s:
                k += 1
            a = fine[k] + 5 * (s - run[k]) / max(1e-6, run[k + 1] - run[k])
            if 236 < a % 360 < 304 or inside(z, a) or RNG.random() < 0.02:
                continue
            n = body.normal(z, a)
            x.rivet(body.at(z, a, lift), n, mt, RIVET, _wear(V(body.at(z, a)), n) * 1.18)

    for i, z in enumerate(zs):
        for k, way in ((i - 1, 1), (i, -1)):       # the course behind the seam, and the one before it
            if not 0 <= k < len(zs) - 1:
                continue
            last = i in (0, len(zs) - 1)
            if not last and not proud(k):
                continue
            if belts and not last:
                edge(z, way, m["other"] if k in other else mat)
            if rivets and zs[k + 1] - zs[k] > 4.2:
                for q, phase in ((0.75, 0.0), (1.55, 0.5)) if not last else ((1.05, 0.0), (1.85, 0.5)):
                    dots(z - way * q, proud(k), phase, m["other"] if k in other else mat)
    if belts:       # a lap along each course, by turns to the left and the right of the crown
        for i, (za, zb) in enumerate(zip(zs, zs[1:])):
            a, mt = (47, 133)[i % 2], m["other"] if i in other else mat
            if zb - za < 5 or any(inside(z, a, 1.5) for z in (za + 1, (za + zb) / 2, zb - 1)):
                continue
            steps = [za + 0.3 + (zb - za - 0.6) * k / 2 for k in range(3)]
            hw = math.degrees(0.85 / max(2.0, body.station((za + zb) / 2)[0]))
            put = lambda z, da_, lift: V(body.at(z, a + da_, proud(i) + lift))
            x.loft([[put(z, -hw, -0.2), put(z, -hw, 0.2), put(z, 0, 0.24), put(z, hw, 0.2), put(z, hw, -0.2)] for z in steps], mt, side=[1.25, 1.08, 1.08, 1.25, 1.0], skip=(4,), shade=_wear(put(steps[1], 0, 0), body.normal(steps[1], a)))
            if rivets:
                num = max(2, round((steps[-1] - steps[0]) / 1.7))
                for k in range(num):
                    for s in (-1, 1):
                        z = steps[0] + (steps[-1] - steps[0]) * (k + (0.5 if s < 0 else 0.8)) / (num + 0.4)
                        x.rivet(put(z, s * hw * 0.55, 0.21), body.normal(z, a), mt, RIVET * 0.92, 1.35)

    for z, way, kind, i in ((z0, -1, back, 0), (z1, 1, front, len(zs) - 2)):
        if kind is None:
            continue
        lift = proud(i)
        mt = m["other"] if i in other else mat
        w, y0, y1, sq, dx = body.station(z)
        mid = V((dx, (y0 + y1) / 2, z))
        edge = ring(z, lift - rim * 0.45)
        rings = []
        for k, p in enumerate(edge):
            n = body.normal(z, angles[k])
            n = V((n.x, n.y, 0)).normalized()
            rings.append([p + n * math.cos(t) * rim + V((0, 0, way * 0.12 + math.sin(t) * rim)) for t in (math.tau * (j + 0.5) / 5 for j in range(5))])
        x.loft(rings + [rings[0]], mt, (False, False), tones=[1.12] * (count + 1), side=[1.1, 1.1, 1.0, 1.0, 1.05])
        if kind == "dome":
            deep = min(w, (y1 - y0) / 2) * 0.38 if bulge is None else bulge
            base = ring(z, lift - rim * 0.6)
            put = lambda s, e: [mid + (p - mid) * s + V((0, 0, way * e)) for p in base]
            x.loft([put(1, 0), put(0.86, deep * 0.52), put(0.6, deep * 0.86), put(0.28, deep)], mt, (False, True), tones=[0.9, 1.12, 1.0, 0.95], wrap=False)
            num = max(8, round(math.pi * (w + (y1 - y0) / 2) / 2.3))
            for k in range(num):
                a = 90 + 360 * (k + 0.5) / num
                if 236 < a % 360 < 304:
                    continue
                p = V(body.at(z, a, lift - rim * 0.6))
                n = (V((0, 0, way)) + (p - mid).normalized() * 0.5).normalized()
                x.rivet(mid + (p - mid) * 0.885 + V((0, 0, way * deep * 0.47)), n, mt, RIVET, 1.2)
        elif kind == "flat":
            x.new().face([p + V((0, 0, way * 0.05)) for p in ring(z, lift - 0.4)], mt, None, 0.85, (0, 0, way))
        if kind != "open" and hollow:
            x.new().face([p - V((0, 0, way * 0.5)) for p in ring(z, -thick * 0.9)], m["iron"], None, 0.7, (0, 0, -way))
    for o in openings:
        path = _around(body, o, LAP * 0.5)
        rings = []
        for p, n, side in path:
            rings.append([p + (n * math.cos(t) + side * math.sin(t)) * rim * 0.92 for t in (math.tau * (j + 0.5) / 6 for j in range(6))])
        x.loft(rings + [rings[0]], m["raw"] if mat is not m["raw"] else mat, (False, False), tones=[_off(0.12) for _ in rings] + [1.0], shade=0.95)
    parts.append(x.done())
    return parts


def _rows(za, zb, rows, must=(), stations=()):
    """The z of a course's rows: evenly between its ends, but through the given ones and through the body's own stations."""
    out = [za, zb] + [c for c in must if za + 0.3 < c < zb - 0.3]
    for c in list(stations) + [za + (zb - za) * k / rows for k in range(1, rows)]:
        if za < c < zb and all(abs(c - q) > 1.1 for q in out):
            out.append(c)
    return sorted(out)


def _around(body, o, lift, grow=0.0, scale=1.0, steps=3):
    """The rounded rectangle of an opening on a shell's skin: [(point, normal, the way out of the opening)]."""
    z0, z1, a0, a1 = o[:4]
    w = max(1.0, body.station((z0 + z1) / 2)[0])
    wide = math.radians(abs(a1 - a0)) * w
    r = min(z1 - z0, wide) * CORNER if len(o) < 5 else o[4]
    shape = []
    for zz, ss in rrect(z1 - z0 + 2 * grow, wide + 2 * grow, r + grow, steps):
        shape.append((zz, ss))
    fill = []       # the long straight sides follow the skin
    for (za, sa), (zb, sb) in zip(shape, shape[1:] + shape[:1]):
        n = max(1, math.ceil(math.hypot(zb - za, sb - sa) / 3.2))
        fill += [(za + (zb - za) * k / n, sa + (sb - sa) * k / n) for k in range(n)]
    zc, ac = (z0 + z1) / 2, (a0 + a1) / 2
    pos = [(zc + zz * scale, ac + math.degrees(ss * scale / w)) for zz, ss in fill]
    pts = [(V(body.at(z, a, lift)), body.normal(z, a)) for z, a in pos]
    out = []
    for i, (p, n) in enumerate(pts):
        d = (pts[(i + 1) % len(pts)][0] - pts[i - 1][0]).normalized()
        out.append((p, n, d.cross(n).normalized()))
    return out


def _window(name, body, o, thick):
    """The cutter of an opening: it follows the skin inside and outside."""
    x = Mould(name)
    lo, hi = -(thick + 1.2), 1.6
    rings = [[p for p, _, _ in _around(body, o, lift, 0, s)] for lift, s in ((lo, 0.3), (lo, 0.65), (lo, 1), (hi, 1), (hi, 0.65), (hi, 0.3))]
    x.loft(rings, _plain())
    return x.done()


def _plain():
    mat = bpy.data.materials.get("cutter") or bpy.data.materials.new("cutter")
    mat["tile"] = 10.0
    return mat


# --- heat and air ---------------------------------------------------------------------------------------------------------------------------

def stack(name, m, at, height=15.0, radius=1.25, lean=(0, 0, -3.5), n=1, along="+x", step=1.7, shield=True, foot=True, stripe=False, mat=None):
    """A tall raked exhaust stack standing on at, a heat shield full of holes round its middle, its mouth cut slanting and open to the side it leans
    to; lean: how far its top stands off its foot. n: a row of them along that direction out of one thick header, like an organ, each step
    shorter than the one before (a negative step: higher). mat instead of burnt iron: a painted stack; stripe: two worn bands under its mouth."""
    at, d, x, r = V(at), _dir(along), Mould(name), radius
    w = (V((0, height, 0)) + V(lean)).normalized()
    bk = V((lean[0], 0, lean[2]))
    bk = bk.normalized() if bk.length > 0.2 else V((0, 0, -1))
    bk = (bk - w * bk.dot(w)).normalized()
    ex = w.cross(bk).normalized()
    gap, skin, base = r * 2.75, mat or m["burnt"], r * 1.3 if n > 1 else 0.0
    if n > 1:
        a, b = at - d * gap * (n - 1) / 2 + V((0, r * 1.15, 0)), at + d * gap * (n - 1) / 2 + V((0, r * 1.15, 0))
        x.pipe([a - d * r * 1.7, b + d * r * 1.7], r * 1.25, m["iron"], 10, tones=[0.85, 0.95])
        for p in (a - d * r * 1.35, b + d * r * 1.35):
            x.flange(p, d, r * 1.2, m["iron"], 10)
    for i in range(n):
        h = height - step * i - base
        p = at + d * gap * (i - (n - 1) / 2) + V((0, base, 0))
        dirt = _off(0.08)
        ring = lambda t, q, cut=0.0: [p + w * (t - cut * math.cos(math.tau * (k + 0.5) / 10) * q) + (bk * math.cos(math.tau * (k + 0.5) / 10) + ex * math.sin(math.tau * (k + 0.5) / 10)) * q for k in range(10)]
        s = [0.74, 0.78, 0.81, 0.85]
        rings = [ring(0, r)] + [ring(h * t, r) for t in s] + [ring(h, r * 1.04, 0.85), ring(h, r * 0.8, 0.85), ring(h - r * 2.2, r * 0.74)]
        acc = m["accent"] if stripe else None
        tones = ([1.0] * 5 + [0.34] if mat else [ROOT, HEAT, HEAT, _mix(HEAT, ASH, 0.6), ASH, SOOT]) + [LIP, 0.1]
        x.loft(rings, skin, (False, True), tones=tones, mats=[None, acc, None, acc, None, None, m["burnt"], m["burnt"]], shade=dirt, caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
        if foot:
            x.turned(p, w, [(-0.2, r * 1.75), (0.45, r * 1.75), (0.55, r * 1.55), (r * 1.5, r * 1.12)], m["iron"], 10, (False, False), tones=[0.8, 1.15, 0.95, 0.9])
            for k in range(4):
                a = math.tau * (k + 0.5) / 4
                x.bolt(p + w * 0.5 + (bk * math.cos(a) + ex * math.sin(a)) * r * 1.5, w, m["raw"], r * 0.2)
        if shield:
            lo, hi, q = h * 0.24, h * 0.68, r * 1.42
            x.loft([ring(lo, q), ring(hi, q)], m["mesh"], (False, False), tones=[0.85, 0.95], shade=dirt)
            for t in (lo, hi):
                x.loft([ring(t - 0.42, r * 0.95), ring(t - 0.42, q + 0.2), ring(t + 0.42, q + 0.2), ring(t + 0.42, r * 0.95)], m["iron"], (False, False), tones=[0.7, 1.1, 1.15, 0.8])
        x.soot.append((p + w * (h + r * 1.6), r * 5))
    if n > 1:       # the clamp that holds the row
        q = height * 0.80 - step * (n - 1) * 0.8
        f = Frame(at + w * q, w, d.cross(w))
        x.rect(f, gap * (n - 1) + r * 2.9, r * 2.9, [(-0.45, 0), (0.45, 0)], m["iron"], r * 1.4, 2, (True, True), tones=[0.9, 1.15])
    return [x.done()]


def mouth(name, m, frame, w=11.0, h=14.0, bars=None, depth=2.0, lip=1.35, cap=True, mat=None):
    """The radiator, tall like a gate: a cast frame with a rolled lip and four sunk bolts, heavy upright bars, a dark honeycomb behind them. It stands on the
    frame's plane, depth deep."""
    f, x, mat = frame, Mould(name), mat or m["iron"]
    x.rect(f, w, h, [(-0.2, 0.0), (depth * 0.3, 0.0), (depth * 0.36, 0.3), (depth - 0.45, 0.3), (depth, -0.12), (depth, -lip + 0.35), (depth - 0.4, -lip), (0.1, -lip)], mat, None, 3, (False, False), tones=[0.8, 1.0, 1.05, 1.1, 1.3, 1.2, 0.8, 0.5])
    iw, ih, r = w - 2 * lip, h - 2 * lip, min(w, h) * CORNER
    x.new().face([f.p(u, v, 0.3) for u, v in rrect(iw + 0.2, ih + 0.2, r - lip, 3)], m["core"], None, 0.9, f.out)
    x.new().face([f.p(u, v, -0.2) for u, v in rrect(w, h, r, 3)], mat, None, 0.75, -f.out)
    n = max(2, round(iw / 2.0) - 1) if bars is None else bars
    for v in (-0.22, 0.24):
        x.bar(f.p(-iw / 2 - 0.2, ih * v, depth * 0.42), f.p(iw / 2 + 0.2, ih * v, depth * 0.42), 0.5, 0.5, mat, f.out, (False, False), tones=[0.7, 0.7])
    for i in range(n):
        u = -iw / 2 + iw * (i + 1) / (n + 1)
        bend, tone = RNG.uniform(-0.12, 0.12), _off(0.12)
        t = min(0.42, iw / (n + 1) * 0.24)
        inset = max(0.0, abs(u) - (iw / 2 - (r - lip)))
        end = ih / 2 + 0.2 - ((r - lip) - math.sqrt(max(0.0, (r - lip) ** 2 - inset ** 2)) if r > lip else 0.0)
        shape = lambda c, v: [f.p(c + a, v, depth * 0.62 + e) for a, e in ((-t, -t), (t, -t), (t, t * 0.5), (t * 0.5, t * 1.3), (-t * 0.5, t * 1.3), (-t, t * 0.5))]
        x.loft([shape(u, -end), shape(u + bend, 0.0), shape(u, end)], mat, (False, False), shade=tone, side=[0.7, 0.95, 1.25, 1.35, 1.25, 0.95])
    k = r - lip * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = f.p(sx * (w / 2 - r + k * 0.72), sy * (h / 2 - r + k * 0.72), depth - 0.02)
            x.turned(p, f.out, [(0, 0.44), (0.06, 0.4)], m["hole"], 7, (False, True))
    if cap:
        x.turned(f.p(0, h / 2 + 0.1, depth * 0.5), f.up, [(0, 0.95), (0.55, 0.95), (0.6, 1.3), (1.15, 1.3), (1.4, 1.0)], m["raw"], 8, (False, True), tones=[0.7, 0.8, 0.9, 1.1, 1.1])
    return [x.done()]


def flywheel(name, m, at, axis="+x", radius=6.0, width=None, spokes=5, weight=True, shaft=1.5, mat=None):
    """A flywheel: a thick rim, bright where the belt runs, stout spokes, a counterweight; shaft: how far the shaft's end stands out along axis."""
    x, R, at = Mould(name), radius, V(at)
    ex, ey, w = _axes(axis)
    b, mat = R * 0.3 if width is None else width, mat or m["iron"]
    x.turned(at, w, [(-b / 2, R * 0.79), (-b / 2, R * 0.97), (-b * 0.4, R), (b * 0.4, R), (b / 2, R * 0.97), (b / 2, R * 0.79), (-b / 2, R * 0.79)], mat, 18 if R < 5 else 24, (False, False),
             tones=[0.8, 1.1, 1.2, 1.2, 1.15, 0.85, 0.8], mats=[None, None, m["raw"], None, None, None])
    s0 = RNG.uniform(0, 1)
    way = lambda a: ex * math.cos(a) + ey * math.sin(a)
    for i in range(spokes):
        d = way(s0 + math.tau * i / spokes)
        x.bar(at + d * R * 0.12, at + d * R * 0.82, R * 0.2, b * 0.62, mat, w, (False, False), tones=[0.85, 1.0], w1=R * 0.13, h1=b * 0.5)
    x.turned(at, w, [(-b * 0.7, R * 0.2), (b * 0.62, R * 0.2), (b * 0.72, R * 0.15), (b * 0.72, R * 0.09), (b * 0.72 + shaft, R * 0.09)], mat, 9, tones=[0.7, 1.1, 1.0, 0.8, 1.1], mats=[None, None, None, m["raw"]])
    if weight:
        a0 = s0 + math.tau * 0.5 / spokes
        ring = lambda a: [at + way(a) * R * q + w * b * e for q, e in ((0.5, -0.44), (0.83, -0.44), (0.83, 0.44), (0.5, 0.44))]
        x.loft([ring(a0 + t) for t in (-0.55, -0.18, 0.18, 0.55)], mat, tones=[1.05, 1.0, 1.0, 1.05])
    return [x.done()]


def _hull2(pts):
    """The convex outline round points in a plane, counter-clockwise."""
    pts = sorted({(round(a, 5), round(b, 5)) for a, b in pts})

    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def belt(name, m, wheels, axis="+x", width=1.6, thick=0.34, chain=False):
    """A belt (or a chain) round wheels [(at, radius)] that turn about the same axis: it runs outside round all of them."""
    x, o = Mould(name), V(wheels[0][0])
    ex, ey, w = _axes(axis)
    pts = []
    for at, r in wheels:
        c = V(at) - o
        pts += [(c.dot(ex) + math.cos(math.tau * i / 22) * (r + 0.03), c.dot(ey) + math.sin(math.tau * i / 22) * (r + 0.03)) for i in range(22)]
    path = _hull2(pts)
    n = len(path)
    if chain:
        run = [0.0]
        for i in range(n):
            run.append(run[-1] + math.dist(path[i], path[(i + 1) % n]))
        num = max(8, 2 * round(run[-1] / 2.2))
        fine, k = [], 0
        for i in range(num):
            s = run[-1] * i / num
            while run[k + 1] < s:
                k += 1
            t = (s - run[k]) / max(1e-6, run[k + 1] - run[k])
            a, b = path[k], path[(k + 1) % n]
            fine.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        path, n = fine, num
    put = lambda p, g, e, nn: o + ex * (p[0] + nn[0] * g) + ey * (p[1] + nn[1] * g) + w * e
    norms = []
    for i in range(n):
        a, b = path[i - 1], path[(i + 1) % n]
        d = (b[0] - a[0], b[1] - a[1])
        q = math.hypot(*d) or 1.0
        norms.append((d[1] / q, -d[0] / q))
    if chain:
        for i in range(n):
            a, b, na, nb = path[i], path[(i + 1) % n], norms[i], norms[(i + 1) % n]
            hw, t = (width / 2, thick * 1.5) if i % 2 else (width * 0.3, thick * 1.1)
            x.loft([[put(p, g, e, nn) for g, e in ((0.0, -hw), (t, -hw), (t, hw), (0.0, hw))] for p, nn in ((a, na), (b, nb))], m["raw"] if i % 2 else m["iron"], shade=_off(0.12))
    else:
        rings = [[put(p, g, e, nn) for g, e in ((0.0, -width / 2), (thick, -width / 2), (thick, width / 2), (0.0, width / 2))] for p, nn in zip(path, norms)]
        x.loft(rings + [rings[0]], m["leather"], (False, False), side=[1.7, 1.3, 1.7, 0.8])
    return [x.done()]


def fan(name, m, at, axis="+z", radius=6.0, blades=6, bars=3, depth=None, mat=None):
    """A fan in a thick ring, bars across its front (the way axis points). blades 0 leaves it out, for one that turns by itself."""
    x, R, at = Mould(name), radius, V(at)
    ex, ey, w = _axes(axis)
    d, mat = R * 0.42 if depth is None else depth, mat or m["iron"]
    x.turned(at, w, [(-d / 2, R), (-d / 2, R * 1.12), (d * 0.22, R * 1.13), (d * 0.28, R * 1.2), (d * 0.5, R * 1.19), (d * 0.62, R * 1.08), (d * 0.5, R * 0.99), (-d / 2, R)], mat, 18 if R < 5 else 24, (False, False),
             tones=[0.7, 0.9, 1.0, 1.1, 1.25, 1.3, 0.9, 0.6])
    if blades:
        s0 = RNG.uniform(0, 1)
        for i in range(blades):
            a = s0 + math.tau * i / blades
            rd, tg = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
            rings = []
            for q, chord, pitch in ((0.16, 0.26, 52), (0.6, 0.46, 38), (0.94, 0.5, 27)):
                c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
                u, v = tg * c + w * s, w * c - tg * s
                rings.append([at + rd * R * q + u * R * chord * e + v * R * g for e, g in ((-0.5, 0.0), (0.0, -0.035), (0.5, 0.0), (0.0, 0.045))])
            x.loft(rings, m["alu"], (False, True), tones=[0.65, 0.85, 1.05], shade=_off(0.1))
        x.turned(at, w, [(-d * 0.35, R * 0.2), (d * 0.3, R * 0.2), (d * 0.5, R * 0.13)], m["iron"], 8, tones=[0.8, 1.05, 1.1])
    else:
        x.new().face([at - w * d * 0.45 + (ex * math.cos(math.tau * i / 14) + ey * math.sin(math.tau * i / 14)) * R * 0.99 for i in range(14)], m["hole"], None, 0.8, w)
    for i in range(bars):
        v = 0.0 if bars == 1 else R * (-0.56 + 1.12 * i / (bars - 1))
        u = math.sqrt(max(0.0, (R * 1.08) ** 2 - v * v))
        x.bar(at + w * d * 0.62 + ey * v - ex * u, at + w * d * 0.62 + ey * v + ex * u, R * 0.1 + 0.12, R * 0.07 + 0.12, mat, w, tones=[1.05, 1.05])
    return [x.done()]


def pipe(name, m, points, radius=0.8, mat=None, flanges=(0.0, 1.0), hot=False, sides=9, bend=None):
    """A thick pipe through game points with bent corners; flanges: the shares of its length where a pair of thick flanges sits; hot: it is an
    exhaust (burnt)."""
    x = Mould(name)
    x.pipe(points, radius, mat or (m["burnt"] if hot else m["iron"]), sides, bend, 3, tones=[ROOT, HEAT] if hot else [_off(0.1), _off(0.1)], flanges=flanges, fmat=m["iron"], ftone=1.05)
    return [x.done()]


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

GIRDERS = {"S": 2.6, "M": 3.8, "L": 5.2}


def girder(name, m, a, b, size="M", up=(0, 1, 0), holes=True, rivets=True, mat=None):
    """A riveted plate girder from a to b (its middle line), size "S", "M", "L" (2.6, 3.8, 5.2 high) or its height: two flanges, a web with round
    lightening holes one sees through, stiffeners between them, the double line of rivets on the top flange."""
    h, a, b, mat = GIRDERS[size] if isinstance(size, str) else float(size), V(a), V(b), mat or m["frame"]
    side, top, d = _axes(b - a, up)
    x, n = Mould(name), (b - a).length
    w, t, web = h * 0.52, h * 0.115 + 0.1, 0.16 + h * 0.02
    for s in (-1, 1):
        c = top * s * (h - t) / 2
        shape = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
        x.loft([[p + c + side * u + top * v for u, v in shape] for p in (a, a.lerp(b, 0.5), b)], mat, side=[0.9, 1.2, 1.0, 1.2], tones=[1.0, _off(0.1), 1.0])
    bays = max(1, round(n / (h * 1.45)))
    pitch, hh, r = n / bays, h / 2 - t * 0.8, h * 0.27
    for i in range(bays):
        c = a + d * pitch * (i + 0.5)
        hw = pitch / 2
        tone = _off(0.08)
        if holes:
            x.new()
            outer = [(hw, 0), (hw, hh), (0, hh), (-hw, hh), (-hw, 0), (-hw, -hh), (0, -hh), (hw, -hh)]
            ring = [(r * math.cos(math.pi * k / 4), r * math.sin(math.pi * k / 4)) for k in range(8)]
            put = lambda q, s: c + d * q[0] + top * q[1] + side * s
            for k in range(8):
                e = (k + 1) % 8
                for s in (-1, 1):
                    x.face([put(outer[k], s * web), put(outer[e], s * web), put(ring[e], s * web), put(ring[k], s * web)], mat, None, [0.92 * tone, 0.92 * tone, 1.08 * tone, 1.08 * tone], side * s)
                x.face([put(ring[k], -web), put(ring[e], -web), put(ring[e], web), put(ring[k], web)], m["raw"], None, 0.95, (d * -(ring[k][0] + ring[e][0]) - top * (ring[k][1] + ring[e][1])))
        else:
            x.bar(c - d * hw, c + d * hw, web * 2, hh * 2, mat, up, (i == 0, i == bays - 1))
        if i:
            p = a + d * pitch * i
            x.loft([[p + top * v + side * u + d * e for u, e in ((-w * 0.42, -0.16), (w * 0.42, -0.16), (w * 0.42, 0.16), (-w * 0.42, 0.16))] for v in (-hh, hh)], mat, (False, False), side=[1.0, 1.2, 1.0, 1.2])
    for p, s in ((a, -1), (b, 1)):
        x.box(Frame(p - d * s * 0.25, d * s, top), w * 1.06, h * 1.04, 0.5, mat, 0.12, (True, True))
    if rivets:
        num = max(2, round(n / 2.6))
        for i in range(num):
            for s in (-1, 1):
                x.rivet(a + d * n * (i + 0.5 + s * 0.12) / num + top * h / 2 + side * s * w * 0.29, top, mat)
    return [x.done()]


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


def block(name, m, x0, x1, y0, y1, z0, z1, buttress=4.5, mat=None, lip=0.55, plinth=0.6, corner=None, bolts=True):
    """The cast housing that fills an engine's place: upright walls with round corners, a plinth, a thick rolled lip round its top with sunk bolts,
    buttresses down its long sides every so many units (0: none)."""
    x, mat = Mould(name), mat or m["iron"]
    f, w, d, h = Frame(((x0 + x1) / 2, y0, (z0 + z1) / 2), "+y", "+z"), x1 - x0, z1 - z0, y1 - y0
    r = min(w, d) * 0.22 if corner is None else corner
    x.rect(f, w, d, [(0, plinth), (min(1.2, h * 0.2), plinth), (min(1.6, h * 0.26), 0), (h - 1.25, 0), (h - 1.15, lip), (h - 0.3, lip), (h, lip - 0.35)], mat, r, 2, tones=[0.7, 1.05, 0.85, 1.0, 1.1, 1.2, 1.1], caps_tone=(1, 0.95))
    if buttress:
        long_z = d >= w
        n = max(1, round((d if long_z else w) / buttress))
        for i in range(n):
            q = -(d if long_z else w) / 2 + (d if long_z else w) * (i + 0.5) / n
            if abs(q) > (d if long_z else w) / 2 - r * 0.8:
                continue
            for s in (-1, 1):
                face = (w if long_z else d) / 2
                pt = lambda o, v, e: (f.p(s * (face + o), q + e, v) if long_z else f.p(q + e, s * (face + o), v))
                side = [(-0.2, 0.0), (plinth + 0.55, 0.0), (plinth + 0.45, h * 0.3), (lip + 0.1, h - 1.2), (-0.2, h - 1.2)]
                x.loft([[pt(o, v, e) for o, v in side] for e in (-0.42, 0.42)], mat, shade=_off(0.08), side=[0.8, 1.15, 1.15, 1.0, 1.0])
    if bolts:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x.turned(f.p(sx * (w / 2 - r * 0.42), sy * (d / 2 - r * 0.42), h - 0.02), f.out, [(0, 0.46), (0.06, 0.42)], m["hole"], 7, (False, True))
    x.oil.append((V(((x0 + x1) / 2, y0, (z0 + z1) / 2)), max(w, d) * 0.55))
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


def _visor(x, m, f, w, h, depth, mat, plate=True):
    if plate:
        x.rect(f, w + 2.0, h + 2.2, [(-1.2, 0), (0.42, 0), (0.55, -0.16)], mat, None, None, tones=[0.8, 1.1, 1.0], v=0.25)
    x.new().face([f.p(u, v, 0.63) for u, v in rrect(w, h, h * 0.45, 2)], m["hole"], None, 0.55, f.out)
    top = h / 2
    side = [(top - 0.02, 0.4), (top - 0.12, depth - 0.25), (top + 0.12, depth), (top + 0.62, depth * 0.86), (top + 1.05, 0.4)]
    rings = []
    for u, k in ((-w / 2 - 0.85, 0.42), (-w / 2 - 0.35, 0.86), (-w * 0.22, 1.0), (w * 0.22, 1.0), (w / 2 + 0.35, 0.86), (w / 2 + 0.85, 0.42)):
        drop = (1 - k) * 0.55
        rings.append([f.p(u, v - drop, 0.4 + (e - 0.4) * k) for v, e in side])
    x.loft(rings, mat, side=[0.6, 1.2, 1.3, 1.1, 1.0])
    x.bar(f.p(-w / 2 - 0.3, -top - 0.16, 0.72), f.p(w / 2 + 0.3, -top - 0.16, 0.72), 0.3, 0.55, mat, f.up, tones=[1.15, 1.15])
    for u in (-w / 2 - 0.55, w / 2 + 0.55):
        x.rivet(f.p(u, -top - 0.35, 0.52), f.out, mat)


def visor(name, m, frame, w=7.0, h=1.1, depth=2.0, mat=None):
    """The viewing slit: a dark slot under a heavy cast brow, on its own bolted plate; it goes on a panel, a cab or a shell (on())."""
    x = Mould(name)
    _visor(x, m, frame, w, h, depth, mat or m["iron"])
    return [x.done()]


def gauges(name, m, at, facing="-z", n=3, r=0.95, up=None):
    """A cluster of dials in a cast plate, looking towards facing: one bigger, its needle in the dull yellow."""
    x, f = Mould(name), Frame(at, facing, up)
    sizes = [r * (1.25 if i == n // 2 else 0.9) for i in range(n)]
    wide = sum(s * 2.35 for s in sizes)
    x.rect(f, wide + 0.7, r * 3.3, [(-0.5, 0), (0.25, 0), (0.42, -0.2)], m["iron"], None, 2, (True, True), tones=[0.8, 1.15, 1.0])
    u = -wide / 2
    for i, s in enumerate(sizes):
        u += s * 1.175
        p = f.p(u, 0, 0.4)
        x.turned(p, f.out, [(0, s), (0.36, s), (0.42, s * 0.84), (0.2, s * 0.8)], m["raw"], 9, (False, True), tones=[0.8, 1.2, 1.1, 0.6], caps_mat=(None, m["accent"]), caps_tone=(1, 0.85))
        a = RNG.uniform(0.3, 2.8)
        d, e = f.across * math.cos(a) + f.up * math.sin(a), f.up * math.cos(a) - f.across * math.sin(a)
        c = p + f.out * 0.27
        x.new().face([c - e * s * 0.13 - d * s * 0.2, c - e * s * 0.02 + d * s * 0.68, c + e * s * 0.13 - d * s * 0.2], m["yellow"] if i == n // 2 else m["hole"], None, 0.8, f.out)
        u += s * 1.175
    return [x.done()]


def _light(x, m, f, r, mat, bars=0):
    x.turned(f.at, f.out, [(-r * 1.35, r * 0.3), (-r * 1.2, r * 0.72), (-r * 0.55, r * 0.98), (r * 0.3, r), (r * 0.34, r * 1.2), (r * 0.66, r * 1.2), (r * 0.78, r * 1.06), (r * 0.42, r * 0.92)], mat, 12, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.05, 0.95, 1.05, 1.2, 1.3, 0.6], caps_mat=(None, m["lamp"]))
    for i in range(bars):
        u = r * (-0.42 + 0.84 * i / max(1, bars - 1)) if bars > 1 else 0.0
        v = math.sqrt(max(0.1, (r * 1.08) ** 2 - u * u))
        x.bar(f.p(u, -v, r * 0.72), f.p(u, v, r * 0.72), r * 0.16, r * 0.16, mat, f.out, tones=[1.1, 1.1])


def search(name, m, at, along="+z", r=2.0, foot=1.5, mat=None):
    """The searchlight: at is the middle of its drum, along the way it shines; it hangs in a fork on a post foot units high."""
    f, x, mat = Frame(at, along), Mould(name), mat or m["iron"]
    _light(x, m, f, r, mat, 2)
    up = V((0, 1, 0))
    s, base = f.across, V(at) - up * r * 1.55
    x.pipe([V(at) + s * r * 1.32 + up * r * 0.22, base + s * r * 1.32, base - s * r * 1.32, V(at) - s * r * 1.32 + up * r * 0.22], r * 0.2, m["frame"], 6, r * 0.7, 2)
    for k in (-1, 1):
        x.turned(V(at) + s * k * r * 0.95, s * k, [(0, r * 0.3), (r * 0.62, r * 0.3), (r * 0.66, r * 0.2)], m["raw"], 7, (False, True))
    x.turned(base - up * (foot + r * 0.1), up, [(0, r * 0.62), (0.35, r * 0.62), (0.45, r * 0.3), (foot + r * 0.12, r * 0.3)], m["frame"], 8, tones=[0.8, 1.1, 0.9, 1.0])
    return [x.done()]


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


# --- wheels' guards -------------------------------------------------------------------------------------------------------------------------

def spat(name, m, at, radius, width, a0=8.0, a1=172.0, tail=0.0, skirt=None, cheek=None, mat=None, stay=None, bead=True):
    """The mudguard: two pressed halves riveted on a rolled seam over the crown of the wheel whose middle is at (its axle across). radius: its inner
    side over the tread; a0..a1: from where to where, degrees from ahead over the top; tail > 0 draws it out behind into a drop (0.35 a
    good one); skirt: how far its sides come down; cheek "+x" or "-x" closes that side down to the axle, a full spat. stay: the x of the body's
    side, to which two arms run."""
    x, at, mat = Mould(name), V(at), mat or m["paint"]
    skirt, hw, t = radius * 0.16 if skirt is None else skirt, width / 2, 0.46
    n = max(5, round((a1 - a0) / 15))
    cross = [(-1.0, -skirt), (-1.0, 0.0), (-0.74, hw * 0.34), (0.0, hw * 0.46), (0.74, hw * 0.34), (1.0, 0.0), (1.0, -skirt)]
    grow = lambda a: radius * (1 + tail * max(0.0, (a - 80) / 90) ** 1.6)
    spot = lambda a, q, u: at + V((u, math.sin(math.radians(a)) * q, math.cos(math.radians(a)) * q))
    rings, tones = [], []
    seed = RNG.uniform(0, 40)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        q = grow(a) + 0.06 * noise.noise(V((i * 0.9, seed, 0)))
        rings.append([spot(a, q + d + t, u * hw) for u, d in cross] + [spot(a, q + d * 0.96, u * (hw - t)) for u, d in cross[::-1]])
        tones.append(_off(0.1))
    side = [1.05, 1.18, 1.12, 1.12, 1.18, 1.05, 1.3, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 1.3]
    x.loft(rings, mat, tones=tones, side=side, caps_tone=(1.2, 1.2))
    crown = hw * 0.46 + t
    if bead:
        path = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
        x.loft([[spot(a, grow(a) + crown + g, u) for u, g in ((-0.42, -0.1), (-0.22, 0.26), (0.22, 0.26), (0.42, -0.1))] for a in path], mat, side=[1.2, 1.3, 1.2, 1.0], skip=(3,))
        for i in range(n * 2):
            a = a0 + (a1 - a0) * (i + 0.5) / (n * 2)
            u = hw * 0.36
            for s in (-1, 1):
                x.rivet(spot(a, grow(a) + crown - hw * 0.06, s * u), spot(a, 1, 0) - at + V((s * 0.16, 0, 0)), mat, RIVET, 1.3)
    if cheek:
        s = 1 if cheek == "+x" else -1
        arc = [spot(a0 + (a1 - a0) * i / n, grow(a0 + (a1 - a0) * i / n) + 0.1, 0) for i in range(n + 1)]
        mid = at + V((0, radius * 0.24, -radius * tail * 0.4))
        put = lambda e, k: [mid + (p - mid) * k + V((s * e, 0, 0)) for p in arc]
        x.loft([put(hw - 0.5, 1.0), put(hw, 1.0), put(hw + 0.5, 0.9), put(hw + 0.72, 0.55)], mat, tones=[0.9, 1.1, 1.15, 1.0])
        x.turned(mid + V((s * (hw + 0.6), radius * 0.12, 0)), (s, 0, 0), [(0, radius * 0.24), (0.35, radius * 0.22), (0.5, radius * 0.12)], m["iron"], 9, (False, True), tones=[0.8, 1.2, 1.1])
    if stay is not None:
        way = math.copysign(1, stay - at.x)
        for f in (0.28, 0.72):
            a = a0 + (a1 - a0) * f
            p = spot(a, grow(a) - 0.1, way * hw * 0.6)
            x.pipe([p, V((stay + way * 0.3, p.y - 0.4, p.z))], 0.36, m["frame"], 6, tones=[0.95, 0.95])
    return [x.done()]


def guard(name, m, at, radius, width, a0=12.0, a1=168.0, mat=None, stay=None, **k):
    """The open mudguard: a spat without cheeks."""
    return spat(name, m, at, radius, width, a0, a1, mat=mat, stay=stay, **k)


# --- flat work ------------------------------------------------------------------------------------------------------------------------------

def _lip(x, f, w, h, z, mat, wide=0.55, high=0.26, tone=1.2):
    """The rolled rim round a rounded rectangle."""
    x.rect(f, w, h, [(z - 0.1, 0.0), (z + high, -0.1), (z + high, -wide + 0.12), (z - 0.1, -wide)], mat, None, None, (False, False), tones=[0.9, tone, tone, 0.8])


def panel(name, m, frame, w=PITCH, h=8.0, kind="plain", mat=None, back=True, rivets=True, slit=1.1):
    """The standard panel: a heavy rounded rectangle with a rolled rim and the double line of rivets down its two sides. kind: "plain"; "vent" (thick
    slanted louvres); "slit" (a viewing slit under a cast brow); "hatch" (a door leaf with hinges and a hand wheel); "grating" (a plate full of
    holes behind bars); "open" (nothing)."""
    f, x, mat, t = frame, Mould(name), mat or m["paint"], PLATE
    if kind == "open":
        return []
    w, h, dirt = w - 0.12, h - 0.12, _off(0.08)
    if kind in ("plain", "slit", "hatch"):
        x.rect(f, w, h, [(0, 0), (t, 0)], mat, None, None, (back, True), tones=[0.9, 1.0], shade=dirt)
        _lip(x, f, w, h, t, mat, tone=1.22 * dirt)
        if rivets:
            n = max(2, round((h - 2 * min(w, h) * CORNER) / 1.7) + 1)
            run = h - 2 * min(w, h) * CORNER
            for i in range(n):
                v = -run / 2 + run * i / (n - 1)
                for s in (-1, 1):
                    x.rivet(f.p(s * (w / 2 - 1.0), v, t), f.out, mat)
                    if w > 5 and i < n - 1:
                        x.rivet(f.p(s * (w / 2 - 1.65), v + run / (n - 1) / 2, t), f.out, mat)
    if kind == "slit":
        _visor(x, m, f.moved(v=h * 0.12, w=t - 0.3), w * 0.56, slit, 1.9, m["iron"], False)
    elif kind == "hatch":
        lw, lh = w - 3.4, h - 2.2
        x.rect(f.moved(w=t), lw, lh, [(0, 0), (0.42, 0), (0.6, -0.22)], mat, None, None, tones=[0.7, 1.2, 1.0], shade=dirt * 0.97)
        for v in (-lh * 0.27, lh * 0.27):
            x.box(f, 2.0, 0.8, 0.34, m["iron"], 0.1, (False, True), z=t + 0.5, u=-lw / 2 + 0.2, v=v, tone=1.05)
            x.turned(f.p(-lw / 2 - 0.55, v - 0.7, t + 0.45), f.up, [(0, 0.42), (1.4, 0.42)], m["raw"], 6)
        c = f.p(lw * 0.16, 0, t + 0.6)
        x.turned(c, f.out, [(0, 0.5), (0.75, 0.3)], m["iron"], 7)
        path = [c + f.out * 0.8 + (f.across * math.cos(math.tau * i / 10) + f.up * math.sin(math.tau * i / 10)) * 1.25 for i in range(10)]
        rings = [[p + ((p - c - f.out * 0.8).normalized() * math.cos(a) + f.out * math.sin(a)) * 0.2 for a in (math.tau * j / 4 for j in range(4))] for p in path]
        x.loft(rings + [rings[0]], m["raw"], (False, False))
        for a in (0.4, 0.4 + math.pi / 2):
            d = (f.across * math.cos(a) + f.up * math.sin(a)) * 1.25
            x.bar(c + f.out * 0.8 - d, c + f.out * 0.8 + d, 0.26, 0.22, m["raw"], f.out, (False, False))
    elif kind in ("vent", "grating"):
        g = 0.95
        x.rect(f, w, h, [(0, 0), (t - 0.05, 0), (t + 0.22, -0.16), (t + 0.22, -g + 0.2), (t - 0.05, -g), (0.05, -g)], mat, None, None, (False, False), tones=[0.85, 1.1, 1.25, 1.2, 0.9, 0.6], shade=dirt)
        back_mat = m["hole"] if kind == "vent" else m["mesh"]
        x.new().face([f.p(u, v, 0.08 if kind == "vent" else 0.22) for u, v in rrect(w - 2 * g + 0.1, h - 2 * g + 0.1, min(w, h) * CORNER - g, 2)], back_mat, None, 0.8, f.out)
        if back:
            x.new().face([f.p(u, v, 0.0) for u, v in rrect(w - 0.4, h - 0.4)], m["iron"], None, 0.7, -f.out)
        if kind == "vent":
            n = max(3, round((h - 2 * g) / 1.45))
            for i in range(n):
                v = -h / 2 + g + (h - 2 * g) * (i + 0.5) / n
                hw = w / 2 - g + 0.15 - (0.5 if i in (0, n - 1) else 0)
                k = (h - 2 * g) / n * 0.62
                side = [(k * 0.8, 0.12), (-k * 0.7, t + 0.42), (-k * 0.7 - 0.1, t + 0.12), (k * 0.5, 0.0)]
                x.loft([[f.p(u, v + a, b) for a, b in side] for u in (-hw, hw)], mat, (True, True), side=[1.05, 1.35, 0.7, 0.6], shade=dirt * _off(0.08))
        else:
            for i in range(3):
                u = (w - 2 * g) * (-0.27 + 0.27 * i)
                x.bar(f.p(u, -h / 2 + g * 0.7, t * 0.8), f.p(u, h / 2 - g * 0.7, t * 0.8), 0.46, 0.4, mat, f.out, (False, False), tones=[1.1, 1.1])
    return [x.done()]


def wall(name, m, a, b, height, kinds="plain", out=None, size="S", mats=None):
    """A run of panels from a to b (its foot) at the standard pitch between rolled posts under a pipe rail; it faces out (default: to the right hand of
    someone walking from a to b). kinds: one kind, or a list taken in turn, None for an open bay."""
    a, b, s = V(a), V(b), _size(size)
    d, up = (b - a).normalized(), V((0, 1, 0))
    o = _dir(out) if out is not None else d.cross(up)
    n = max(1, round((b - a).length / PITCH))
    bay, kinds, mats, parts = (b - a).length / n, kinds if isinstance(kinds, (list, tuple)) else [kinds], mats or [None], []
    for i in range(n + 1):
        parts += beam(f"{name}_post{i}", m, a + d * bay * i, a + d * bay * i + up * (height - 0.4), s, o, (False, False))
    x = Mould(f"{name}_rail")
    x.pipe([a - d * 0.8 + up * height, b + d * 0.8 + up * height], 0.52, m["frame"], 8)
    parts.append(x.done())
    for i in range(n):
        if kinds[i % len(kinds)]:
            parts += panel(f"{name}{i}", m, Frame(a + d * bay * (i + 0.5) + up * (height - 0.7) / 2 - o * PLATE / 2, o), bay - s * 0.7, height - 0.8, kinds[i % len(kinds)], mats[i % len(mats)])
    return parts


def deck(name, m, x0, x1, z0, z1, y, mat=None, beams="S", skip=(), other=()):
    """A floor whose top is at y: heavy plates at the pitch, riveted down on beams of that size (None: no beams). skip, other: (column, row)."""
    mat, parts = mat or m["deck"], []
    nx, nz = max(1, round((x1 - x0) / PITCH)), max(1, round((z1 - z0) / PITCH))
    wx, wz, x = (x1 - x0) / nx, (z1 - z0) / nz, Mould(name)
    for i in range(nx):
        for k in range(nz):
            if (i, k) in skip:
                continue
            f = Frame((x0 + wx * (i + 0.5), y - PLATE + RNG.uniform(-0.03, 0.0), z0 + wz * (k + 0.5)), "+y")
            x.box(f, wx - 0.12, wz - 0.12, PLATE, m["other"] if (i, k) in other else mat, 0.1, (True, True), tone=_off(0.12))
            x.new().face([f.p(u * wx / 2, v * wz / 2, PLATE * 0.4) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], m["hole"], None, 0.7, (0, 1, 0))
            for sx in (-1, 1):
                for sz in (-1, 0, 1):
                    x.rivet(f.p(sx * (wx / 2 - 0.7), sz * (wz / 2 - 0.7), PLATE), (0, 1, 0), mat, RIVET * 0.9, 1.2)
    parts.append(x.done())
    if beams:
        s = _size(beams)
        for k in range(nz + 1):
            z = min(max(z0 + wz * k, z0 + s * 0.5), z1 - s * 0.5)
            parts += beam(f"{name}_beam{k}", m, (x0, y - PLATE - s / 2, z), (x1, y - PLATE - s / 2, z), s, ends=(False, False))
    return parts


def mark(name, m, frame, kind="bars", w=PITCH, h=8.0, mat=None, lift=PLATE + 0.07):
    """A worn painted mark on a panel of w by h at frame: "bars" (two across it), "bar" (one), "stripe" (one down it)."""
    x, f, mat = Mould(name), frame, mat or m["accent"]
    spans = {"bars": [(-0.42, 0.42, -0.13, -0.04), (-0.42, 0.42, 0.04, 0.13)], "bar": [(-0.42, 0.42, -0.07, 0.07)], "stripe": [(-0.09, 0.09, -0.44, 0.44)]}[kind]
    for u0, u1, v0, v1 in spans:
        n = 5
        for i in range(n):
            if RNG.random() < 0.12:
                continue
            a, b = ((u0 + (u1 - u0) * i / n) * w, (u0 + (u1 - u0) * (i + 1) / n) * w) if kind != "stripe" else (u0 * w, u1 * w)
            c, d = (v0 * h, v1 * h) if kind != "stripe" else ((v0 + (v1 - v0) * i / n) * h, (v0 + (v1 - v0) * (i + 1) / n) * h)
            j = lambda: RNG.uniform(-0.1, 0.1)
            x.new().face([f.p(a, c + j(), lift), f.p(b, c + j(), lift), f.p(b, d + j(), lift), f.p(a, d + j(), lift)], mat, None, _off(0.12), f.out)
    return [x.done()]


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


def rail(name, m, points, height=6.0, spacing=8.0, size=0.36):
    """Pipe stanchions with ball joints and two pipes through them along game points (their feet)."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            p = a.lerp(b, i / n)
            x.turned(p, up, [(0, size * 2.4), (0.28, size * 2.4), (0.34, size * 1.1), (height, size)], m["frame"], 6, tones=[0.8, 1.1, 0.9, 1.0])
            for t in (0.52, 1.0):
                x.turned(p + up * (height * t - size * 1.5), up, [(0, size), (size * 0.8, size * 1.9), (size * 2.2, size * 1.9), (size * 3.0, size)], m["frame"], 6, tones=[0.9, 1.15, 1.15, 1.0])
        for t in (0.52, 1.0):
            x.pipe([a + up * height * t, a.lerp(b, 0.5) + up * (height * t - RNG.uniform(0, 0.25)), b + up * height * t], size * 0.9, m["frame"], 6, 1.0, 1, (False, False), tones=[1.05, 1.05])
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


# --- what is built of plate -----------------------------------------------------------------------------------------------------------------

def _hole(name, f, w, h, deep=3.0, r=None):
    x = Mould(name)
    x.rect(f, w, h, [(-deep, 0), (deep, 0)], _plain(), r, 3, (True, True))
    return x.done()


def cover(name, m, x0, x1, y, z0, z1, foot=None, mat=None, cant=None, louvres=3, size="S"):
    """The engine's lid: a round-shouldered sheet over it, open below and at its ends, its top at y, slanted louvres on its shoulders; four posts down
    to foot (None: no posts)."""
    x, mat = Mould(name), mat or m["paint"]
    c, hw = (x0 + x1) / 2, (x1 - x0) / 2
    cant = hw * 0.8 if cant is None else cant
    arc = [fk.superellipse(hw, y - 2 * cant, y, 2.7, a) for a in (180, 165, 150, 135, 118, 90, 62, 45, 30, 15, 0)]
    low = y - cant
    n = max(1, round((z1 - z0) / 6))
    rings = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        outer = [V((c + u, v + 0.08 * noise.noise(V((u / 3, i * 1.3, 7))), z)) for u, v in arc]
        inner = [V((c + u * (1 - PLATE / hw), low + (v - low) * (1 - PLATE / cant), z)) for u, v in arc[::-1]]
        rings.append(outer + inner)
    k = len(arc)
    x.loft(rings, mat, side=[1.0, 1.08, 1.18, 1.18, 1.05, 1.05, 1.18, 1.18, 1.08, 1.0, 1.2] + [0.6] * (k - 1) + [1.2], caps_tone=(1.25, 1.25))
    for z, way in ((z0, 1), (z1, -1)):
        band = lambda e, g: [V((c + u * (1 + g / hw), low + (v - low) * (1 + g / cant), z + way * e)) for u, v in arc]
        rows = [band(0.05, -0.1), band(0.05, 0.24), band(1.9, 0.24), band(1.95, -0.1)]
        x.loft(rows, mat, (False, False), tones=[0.9, 1.25, 1.2, 0.85], closed=False)
        for a in range(12, 171, 13):
            u, v = fk.superellipse(hw + 0.24, y - 2 * cant - 0.2, y + 0.24, 2.7, a)
            nn = V((math.copysign(abs(u / hw) ** 1.7, u), abs((v - low) / cant) ** 1.7, 0))
            for q, s in ((0.55, 0), (1.35, 6)):
                u2, v2 = fk.superellipse(hw + 0.24, y - 2 * cant - 0.2, y + 0.24, 2.7, a + s)
                x.rivet((c + u2, v2, z + way * q), nn, mat, RIVET, 1.25)
    for s in (-1, 1):
        for i in range(louvres):
            z = z0 + 2.4 + (z1 - z0 - 4.8) * (i + 0.5) / louvres
            dz = (z1 - z0 - 4.8) / louvres * 0.36
            p = lambda a, g: V((c + s * fk.superellipse(hw + g, 0, 1, 2.7, a)[0], fk.superellipse(hw, y - 2 * cant - g, y + g, 2.7, a)[1], 0))
            ring = lambda e, g: [p(a, g) + V((0, 0, z + e)) for a in (22, 36, 52, 66)]
            x.loft([ring(dz, 0.0), ring(dz * 0.9, 0.62), ring(-dz, 0.05)], mat, (False, False), tones=[0.5, 1.3, 1.0], closed=False)
    if foot is not None:
        s = _size(size)
        for px in (x0 + s * 0.5, x1 - s * 0.5):
            for pz in (z0 + 1.0, z1 - 1.0):
                x.bar((px, foot, pz), (px, low + 0.4, pz), s * 0.7, s, m["frame"], (0, 0, 1), tones=[0.9, 1.0])
    return [x.done()]


def cab(name, m, x0, x1, y0, y1, z0, z1, eye=None, back="open", doors="both", hatch=True, slit=1.5, mat=None, shoulder=None, floor=True, corner=None, slits=None):
    """The blunt cab, a cistern stood on end: walls with generous corners rolling over into the roof, a viewing slit under a cast brow, doorways with thick
    rolled rims. x0..x1, z0..z1 its outside, y0 its foot, y1 the roof's top. A seated rider's eyes are 13.4 and the crown 14.7 over the
    seat's point, the knees 8.5 before it: with y1 17 over the seats' points the slit is at the eyes (eye: its middle). doors: "both", "left"
    (+x), "right" (-x), "none"; back: "open", "half", "closed"; slits: [(x, width)] instead of one across."""
    mat, parts, w, d = mat or m["paint"], [], x1 - x0, z1 - z0
    r = min(w, d) * 0.27 if corner is None else corner
    sh = min(4.0, (y1 - y0) * 0.24, min(w, d) * 0.3) if shoulder is None else shoulder
    eye = y1 - 3.6 if eye is None else eye
    f = Frame(((x0 + x1) / 2, y0, (z0 + z1) / 2), "+y", "+z")
    t, h = PLATE, y1 - y0
    x = Mould(f"{name}_wall")
    seed = RNG.uniform(0, 40)

    def ring(y, g, wob=0.0):
        pts = [f.p(u, v, y) for u, v in rrect(w + 2 * g, d + 2 * g, max(0.4, r + g), 3)]
        full = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            n = max(1, round((q - p).length / 3.4))
            full += [p.lerp(q, k / n) for k in range(n)]
        c = f.p(0, 0, y)
        return [p + (p - c).normalized() * wob * noise.noise(V((p.x / 4 + seed, p.y / 4, p.z / 4))) for p in full]
    count = len(ring(0, 0))
    roll_ = [(h - sh * (1 - math.sin(a)), -sh * (1 - math.cos(a))) for a in (0, math.radians(28), math.radians(56), math.radians(80))] + [(h, -sh * 1.5)]
    rows = [(0, 0), (h * 0.22, 0), (h * 0.45, 0), ((h - sh) * 0.86, 0)] + roll_

    def fit(y, g):      # the same count of points at every height
        base, c = ring(y, 0, 0.2 if 0 < y < h - sh * 0.9 else 0.0), f.p(0, 0, y)
        kx, kz = (w + 2 * g) / w, (d + 2 * g) / d
        return [V((c.x + (p.x - c.x) * kx, p.y, c.z + (p.z - c.z) * kz)) for p in base]
    outer = [fit(y, g) for y, g in rows]
    inner = [fit(min(y, h - t), g - t) for y, g in rows]
    tones = [0.85, 0.95, 1.0, 1.05, 1.1, 1.2, 1.15, 1.0, 0.95]
    x.loft(inner[::-1] + outer, mat, (True, True), tones=[0.6] * len(inner) + tones, mats=[m["iron"]] * (len(inner) - 1) + [m["raw"]] + [None] * (len(outer) - 1), caps_mat=(m["iron"], None), caps_tone=(0.6, 0.95))
    body = x.done()
    cuts, x = [], Mould(f"{name}_fittings")
    zf, zb, cx = z1, z0, (x0 + x1) / 2
    slits = [(cx, w - 2 * r - 0.6)] if slits is None else slits
    for sx, sw in slits:
        ff = Frame((sx, eye, zf), "+z")
        cuts.append(_hole(f"{name}_c0", ff, sw, slit, 1.6, slit * 0.45))
        side = [(slit / 2 + 0.02, 0.0), (slit / 2 - 0.1, 1.5), (slit / 2 + 0.15, 1.75), (slit / 2 + 0.75, 1.45), (slit / 2 + 1.35, 0.0)]
        rings = [[ff.p(u, v - (1 - k) * 0.7, e * k) for v, e in side] for u, k in ((-sw / 2 - 1.0, 0.35), (-sw / 2 - 0.4, 0.85), (-sw * 0.2, 1.0), (sw * 0.2, 1.0), (sw / 2 + 0.4, 0.85), (sw / 2 + 1.0, 0.35))]
        x.loft(rings, m["iron"], side=[0.6, 1.2, 1.3, 1.1, 1.0])
        x.rect(ff, sw + 0.7, slit + 0.7, [(-0.1, 0), (0.3, -0.05), (0.3, -0.32), (-0.1, -0.38)], m["iron"], slit * 0.5, 2, (False, False), tones=[0.8, 1.15, 1.1, 0.7])

    ways = []

    def way_in(nm, ff, ww, hh):
        cuts.append(_hole(nm, ff, ww, hh, 1.6))
        ways.append((ff, ww / 2 + 1.0, hh / 2 + 1.0))
        x.rect(ff, ww, hh, [(-PLATE - 0.1, 0.05), (-PLATE - 0.1, 0.55), (0.0, 0.8), (0.42, 0.55), (0.42, 0.1), (0.0, -0.12), (-PLATE - 0.1, 0.05)], m["raw"], None, 3, (False, False), tones=[0.7, 0.9, 1.05, 1.2, 1.2, 0.9, 0.7], shade=0.92)
    dw, dh = min(d - 2 * r * 0.55 - 1.0, 9.0), h - sh * 0.75 - 2.6
    for s, x_ in ((1, x1), (-1, x0)):
        ff = Frame((x_, y0 + 1.7 + dh / 2, (z0 + z1) / 2 - d * 0.04), (s, 0, 0))
        if doors == "both" or doors == ("left" if s > 0 else "right"):
            way_in(f"{name}_c{s}", ff, dw, dh)
        else:
            parts += port(f"{name}_port{s}", m, Frame((x_, eye - 0.4, (z0 + z1) / 2), (s, 0, 0)), min(1.7, d * 0.13))
    if back in ("open", "half"):
        lo = 1.7 if back == "open" else h * 0.42
        hh = h - sh * 0.75 - 0.9 - lo
        way_in(f"{name}_cb", Frame((cx, y0 + lo + hh / 2, zb), "-z"), w - 2 * r * 0.55 - 1.0, hh)
    fk.cut(body, *cuts, inside=m["raw"])
    parts.append(body)
    # The foot's flange and the seam under the shoulder, each with its double line of rivets.
    top = h - sh
    x.loft([fit(0.01, -0.1), fit(0.05, 0.32), fit(1.5, 0.32), fit(1.56, -0.1)], mat, (False, False), tones=[0.8, 1.1, 1.25, 0.9])
    pts = fit(top - 0.3, 0)
    run = [0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        run.append(run[-1] + (b - a).length)
    n = max(12, round(run[-1] / 1.8))
    c = f.p(0, 0, 0)
    for i in range(n):
        for q, ph in ((0.0, 0.0), (0.8, 0.5)):
            s = run[-1] * (i + ph) / n
            k = next(j for j in range(count) if s <= run[j + 1] + 1e-6)
            p = pts[k].lerp(pts[(k + 1) % count], (s - run[k]) / max(1e-6, run[k + 1] - run[k])) + V((0, q - 0.4, 0))
            e = (pts[(k + 1) % count] - pts[k]).normalized()
            nn = V((e.z, 0, -e.x))
            nn = nn if nn.dot(V((p.x - c.x, 0, p.z - c.z))) > 0 else -nn
            hidden = any(nn.z > 0.8 and abs(p.x - sx) < sw / 2 + 1.2 and eye - slit < p.y < eye + slit + 1.2 for sx, sw in slits)
            hidden = hidden or any(abs((p - ff.at).dot(ff.out)) < 2 and abs((p - ff.at).dot(ff.across)) < u and abs((p - ff.at).dot(ff.up)) < v for ff, u, v in ways)
            if not hidden:
                x.rivet(p + nn * 0.04, nn, mat, RIVET, 1.25)
    if hatch:
        q = min(3.0, min(w, d) * 0.24)
        x.turned((cx + w * 0.06, y1 - 0.2, (z0 + z1) / 2 - 0.3), "+y", [(0, q * 1.12), (0.5, q * 1.12), (0.6, q), (1.0, q), (1.35, q * 0.72), (1.5, q * 0.3)], m["iron"], 12, (False, True), tones=[0.8, 1.15, 0.8, 1.2, 1.05, 1.0])
        x.pipe([(cx + w * 0.06 - 0.8, y1 + 1.0, (z0 + z1) / 2 - 0.3), (cx + w * 0.06 - 0.8, y1 + 1.9, (z0 + z1) / 2 - 0.3), (cx + w * 0.06 + 0.8, y1 + 1.9, (z0 + z1) / 2 - 0.3), (cx + w * 0.06 + 0.8, y1 + 1.0, (z0 + z1) / 2 - 0.3)], 0.2, m["raw"], 5, 0.5)
    parts.append(x.done())
    if floor:
        parts += deck(f"{name}_floor", m, x0 + r * 0.45, x1 - r * 0.45, z0 + r * 0.45, z1 - r * 0.45, y0 + PLATE + 0.25, beams=None)
    return parts


def hull(name, m, sections, bow="blunt", stern="blunt", courses=None, deck_y=None, mat=None, other=(), rail_=0.85, rivets=True, strakes=(0.36,), keel=True, dent=0.14, stripes=()):
    """A boat's body, half a cistern: sections [(z, half width, keel y, gunwale y, squareness[, x offset])] from the stern forward; courses of plate as in
    shell, a rolled gunwale as thick as an arm, riveted strakes along it (strakes: how far down, as a share of its depth). bow and stern: "blunt" adds a
    full round end to the last section (it reaches about the section's half width further), "flat" a plate, None nothing. deck_y: a floor at that
    height. other, stripes: as in shell."""
    st = sorted([tuple(s) + (0.0,) * (6 - len(s)) for s in sections])
    for kind, s, way in ((bow, st[-1], 1), (stern, st[0], -1)):
        if kind == "blunt":
            z, w, y0, y1, n, dx = s
            deep = y1 - y0
            for e, k, u in ((0.42, 0.90, 0.08), (0.74, 0.66, 0.24), (0.92, 0.38, 0.44), (0.99, 0.14, 0.62)):
                st.append((z + way * w * e, w * k, y0 + deep * u, y1 + deep * 0.05 * e, max(2.0, n - 0.6 * e), dx))
    st = sorted(st)
    line = fk.Body([(z, w, y0, y1, n, dx) for z, w, y0, y1, n, dx in st])
    body = fk.Body([(z, w, y0, 2 * y1 - y0, n, dx) for z, w, y0, y1, n, dx in st])     # its lower half is the hull
    mat, z0, z1 = mat or m["paint"], body.z0, body.z1
    courses = max(2, round((z1 - z0) / 10)) if courses is None else courses
    zs = list(courses) if isinstance(courses, (list, tuple)) else [z0 + (z1 - z0) * i / courses for i in range(courses + 1)]
    angles = [180 + 180 * k / 14 for k in range(15)]
    parts, every = [], set()
    x = Mould(f"{name}_plates")
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        proud = LAP if i % 2 else 0.0
        rows = max(1, round((zb - za) / 4.0))
        cuts = _rows(za, zb, rows, [c for s in stripes for c in s], [q[0] for q in st])
        every.update(cuts)
        mt, tone_c, seed = m["other"] if i in other else mat, _off(0.07), RNG.uniform(0, 50)
        lay, nor = [], []
        for z in cuts:
            t = (z - za) / (zb - za)
            nn = [body.normal(z, a) for a in angles]
            pp = [V(body.at(z, a, proud)) for a in angles]
            lay.append([p + n * noise.noise(V((p.x / 5 + seed, p.y / 5, p.z / 5))) * math.sin(math.pi * t) * 2 * dent for p, n in zip(pp, nn)])
            nor.append(nn)
        arc = [0.0]
        for k in range(14):
            arc.append(arc[-1] + (lay[0][k + 1] - lay[0][k]).length)
        x.new()
        for j in range(len(cuts) - 1):
            paint = m["accent"] if any(s[0] < (cuts[j] + cuts[j + 1]) / 2 < s[1] for s in stripes) else mt
            q = 1 / paint["tile"]
            for k in range(14):
                va, vb = (arc[k], arc[k + 1]) if k < 7 else (arc[-1] - arc[k], arc[-1] - arc[k + 1])
                ts = [_wear(lay[a][b], V((nor[a][b].x, nor[a][b].y + 0.45, nor[a][b].z))) * tone_c for a, b in ((j, k), (j, k + 1), (j + 1, k + 1), (j + 1, k))]
                x.face([lay[j][k], lay[j][k + 1], lay[j + 1][k + 1], lay[j + 1][k]], paint, [(cuts[j] * q, va * q), (cuts[j] * q, vb * q), (cuts[j + 1] * q, vb * q), (cuts[j + 1] * q, va * q)], ts, nor[j][k] + nor[j][k + 1])
        inner = [[p - n * PLATE for p, n in zip(lay[j], nor[j])] for j in (0, -1)]
        for k in range(14):
            x.face([inner[0][k], inner[0][k + 1], inner[1][k + 1], inner[1][k]], m["iron"], None, 0.75, -(nor[0][k] + nor[0][k + 1]))
            for j, way in ((0, -1), (-1, 1)):
                x.face([lay[j][k], lay[j][k + 1], inner[j][k + 1], inner[j][k]], m["raw"], None, 0.9, (0, 0, way))
        if rivets:
            for j, way in ((0, 1), (-1, -1)):
                if not proud:
                    continue
                z = (za, zb)[j]
                for e, ph in ((0.7, 0.0), (1.5, 0.5)):
                    num = max(6, round(arc[-1] / 2.1))
                    for b in range(num):
                        a = 180 + 180 * (b + 0.5 + ph * 0.6) / num
                        n = body.normal(z + way * e, a)
                        if n.y > -0.72:
                            x.rivet(body.at(z + way * e, a, proud), n, mt, RIVET, 1.25)
    parts.append(x.done())
    x = Mould(f"{name}_rims")
    zz = sorted(every)
    for share in strakes:       # a riveted rubbing strake
        for left in (0, 1):
            put = lambda z, dv, g: V(body.at(z, (180 + 57.3 * share + dv) if left else (360 - 57.3 * share - dv), LAP + g))
            hw = lambda z: 57.3 * 0.8 / max(3.0, line.station(z)[2] - line.station(z)[1])
            x.loft([[put(z, -hw(z), -0.5), put(z, -hw(z) * 0.8, 0.42), put(z, hw(z) * 0.8, 0.42), put(z, hw(z), -0.5)] for z in zz], mat, side=[1.2, 1.25, 1.1, 1.0], skip=(3,))
            if rivets:
                num = round((z1 - z0) / 2.6)
                for k in range(num):
                    z = z0 + (z1 - z0) * (k + 0.5) / num
                    x.rivet(put(z, 0, 0.42), body.normal(z, (180 + 57.3 * share) if left else (360 - 57.3 * share)), mat, RIVET, 1.35)
    path = [V(body.at(z, 0, 0)) for z in zz] + [V(body.at(z, 180, 0)) for z in reversed(zz)]     # the gunwale, all the way round
    r, up = rail_, V((0, 1, 0))
    rings = []
    for i, p in enumerate(path):
        d = path[(i + 1) % len(path)] - path[i - 1]
        s = V((d.z, 0, -d.x)).normalized()
        rings.append([p + (s * math.cos(a) * 1.15 + up * math.sin(a)) * r + up * 0.15 for a in (math.tau * (j + 0.5) / 7 for j in range(7))])
    x.loft(rings + [rings[0]], m["raw"] if mat is m["paint"] else mat, (False, False), tones=[_off(0.1) for _ in rings] + [1.0], shade=0.92)
    for z, way, kind in ((z0, -1, stern), (z1, 1, bow)):
        pts = [V(body.at(z, a, 0.05)) for a in angles]
        mid = sum(pts, V((0, 0, 0))) / len(pts)
        if kind == "blunt":
            x.loft([pts, [mid + (p - mid) * 0.6 + V((0, 0, way * body.station(z)[0] * 0.35)) for p in pts]], mat, (False, True), tones=[1.05, 1.0])
        elif kind:
            x.new().face([p + V((0, 0, way * 0.05)) for p in pts], mat, None, 1.0, (0, 0, way))
        if kind:
            x.new().face([p - V((0, 0, way * 0.4)) for p in pts], m["iron"], None, 0.7, (0, 0, -way))
    if keel:
        keel_ = [V((line.station(z)[4], body.at(z, 270)[1], z)) for z in zz[1:-1]]
        x.loft([[p + V((u, v, 0)) for u, v in ((-0.7, 0.3), (0.7, 0.3), (0.5, -1.1), (-0.5, -1.1))] for p in keel_], m["frame"], side=[1, 1.1, 0.9, 1.1])
    parts.append(x.done())
    if deck_y is not None:
        half = lambda z: max((abs(body.at(z, 180 + a)[0] - body.station(z)[4]) for a in range(0, 90, 3) if body.at(z, 180 + a)[1] >= deck_y - 0.6), default=0.0) if body.station(z)[1] < deck_y - 0.8 else 0.0
        x, n = Mould(f"{name}_deck"), max(2, round((z1 - z0) / 6))
        zs_ = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
        for za, zb in zip(zs_, zs_[1:]):
            wa, wb = half(za + 0.1) - PLATE * 0.8, half(zb - 0.1) - PLATE * 0.8
            if min(wa, wb) < 0.6 and max(wa, wb) < 1.2:
                continue
            cols = max(1, round(max(wa, wb) * 2 / 7))
            for c in range(cols):
                u0, u1 = -1 + 2 * c / cols, -1 + 2 * (c + 1) / cols
                y, g = deck_y + RNG.uniform(-0.04, 0), 0.06
                x.new().face([(max(0.05, wa) * u0 + g, y, za + g), (max(0.05, wa) * u1 - g, y, za + g), (max(0.05, wb) * u1 - g, y, zb - g), (max(0.05, wb) * u0 + g, y, zb - g)], m["deck"], None, _off(0.12), (0, 1, 0))
                for z, w_ in ((za + 0.8, wa), (zb - 0.8, wb)):
                    for u in (u0 + 0.08, u1 - 0.08):
                        x.rivet((w_ * u, y, z), (0, 1, 0), m["deck"], RIVET * 0.9)
            x.new().face([(max(0.1, wa), deck_y - 0.35, za), (-max(0.1, wa), deck_y - 0.35, za), (-max(0.1, wb), deck_y - 0.35, zb), (max(0.1, wb), deck_y - 0.35, zb)], m["hole"], None, 0.8, (0, 1, 0))
        parts.append(x.done())
    return parts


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
    lo, hi, x, mat = V(lo), V(hi), Mould(name), mat or m["other"]
    c, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
    f = Frame((c.x, lo.y, c.z), "+y", "+z")
    x.rect(f, w, d, [(0, -0.1), (h * 0.7, 0), (h * 0.7, 0.2), (h * 0.9, 0.2), (h, -0.2)], mat, min(w, d) * 0.16, 1, tones=[0.8, 1.0, 1.2, 1.15, 1.1], caps_tone=(1, 0.95))
    for u in (-0.28, 0.28):
        x.box(Frame((c.x + u * w, lo.y + h * 0.68, hi.z + 0.1), "+z"), 0.9, 1.5, 0.35, m["iron"], 0.1)
    return [x.done()]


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
            deep = 0.34 if mat.name.startswith(("Iron", "Frame")) else 0.52       # black in the folds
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
