"""The standard parts of the drillers: people who live on platforms over the oil and tar pits and have welded, bolted and climbed one thing all their
lives, the rig. Every vehicle of theirs is a small oil rig that moves: an open skeleton of dark lattice with a few full, round, pale bodies hung in it.
The sign it is known by: THE BIG SINGLE X in a bay of angle iron, THE BOLTED FLANGE PAIR, THE VALVE WHEEL with four spokes in dull ochre.

What goes together: dark lattice, ONE OR TWO pale tanks, one run of dull pipe with a valve, one hook. A mast is as thick as it looks here; never thinner.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blendkit import reset, write_tiled_materials
    from rigkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("sand", "lead")                 # the tanks' paint: "sand", "lead" or "cream"; m["other"] is the second one
    parts, foot, top = [], V((0, 2.6, -9)), V((0, 35, -25))
    for x in (-6.5, 6.5):                                                                        # two lattice girders carry it
        parts += truss(f"side{x}", m, (x, -0.9, -22), (x, -0.9, 22), 5, prong=(0, 3))
    parts += strut("rear", m, (-6.5, -2, -20), (6.5, -2, -20), "M") + strut("front", m, (-6.5, -2, 20), (6.5, -2, 20), "M")
    parts += deck("floor", m, -8, 8, -22, 22, 2.6)
    parts += mast("mast", m, foot, top, 9, 4.6)                                                  # it leans back over the tail
    parts += crown("crown", m, top, 2.2, up=top - foot) + hook("hook", m, top + V((0, 3.2, -4.6)), (0, 13, -29.6), 0.8)
    parts += tank("tank", m, (0.6, 2.6, 3), 6, 12.5, band=True, hatch="+x", glass="-x")            # the pale body
    parts += pipe("line", m, [(6, 5.6, 3), (10.6, 5.6, 3), (10.6, 5.6, -13), (10.6, -1, -13), (7, -1, -13)], 1.1, (0.12, 0.62, 1), bend=2.6)
    parts += valve("tap", m, (10.6, 5.6, -5), "+z", 1.1) + flare("flare", m, (-6, 2.6, -8), 24, lean=(-1.5, 0, -2))
    parts += seat("driver", m, (0, 2.6, 12.5)) + helm("helm", m, (0, 2.6, 12.5), 21.5)               # at the seat's point of the .cs
    parts += lamp("lamp", m, (-6, 5, 22.5)) + rail("rail", m, [(-7.4, 2.6, 21), (-7.4, 2.6, 9)], 6)
    for x in (-13, 13):
        for z in (-14, 14):
            parts += guard(f"guard{x}{z}", m, (x, -5, z), 6, 5, stay=x / 2)                      # round the wheel's middle, inside over the tread
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)   # used + used2 + ... when there are several meshes

Mast(foot, top, 9, 4.6) says where its corners, sides and joints are, to fix something on it. A shape the kit lacks is made in its manner with Mould (loft,
turned, rect, box, bar, pipe, flange, rivet, bolt), whose faces carry their wear.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import formkit as fk
from blendkit import B, bake_vertex_ao, icons_due, join, mod_file, project, tangents, tiled_material as T, vary, write_tiled_materials
from make_assets import mesh_file_multi

V = Vector
RNG = random.Random(11)

# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
S, M, L = 1.0, 1.35, 1.8                # the angle irons' widths
SIZES = {"S": S, "M": M, "L": L}
PITCH = 8.0                             # a grating's and a sheet's width
RIVET = 0.28                            # a bolt's radius


def reseed(n):
    """Starts the kit's own chance anew (dents, shades, which bar is bent), so that a build gives the same model every time."""
    RNG.seed(n)


FINISHES = ("sand", "lead", "cream")
_PAINTS = {"sand": (0.47, 0.447, 0.40), "lead": (0.345, 0.335, 0.312), "cream": (0.575, 0.54, 0.465)}
_SECOND = {"sand": "lead", "lead": "cream", "cream": "lead"}


def materials(paint="sand", other=None):
    """The drillers' materials. paint is the tanks' finish: "sand" (pale warm grey), "lead" (mid grey), "cream" (faded bone); other: the second one, for a
    part taken from another rig (default: the one that goes with it). The rest is the same on every vehicle: frame (the lattice, black-brown iron),
    iron (castings), lead (pipes and valve bodies), flange (brown), accent (dull ochre: valve wheels, one band), sheet (corrugated iron), deck, oil."""
    tank = lambda name, k: T(name, "greywall02.dds", 24, "Scratch_C_13_n.dds", rough=0.85, tint=_PAINTS[k])
    bone = lambda name, tint, tile, rough=0.85: T(name, "BoneLoop_DIF_WHITE_HI.dds", tile, None, rough=rough, tint=tint)
    return {
        "paint": tank("Tank", paint), "other": tank("Second", other or _SECOND[paint]),
        "frame": T("Frame", "greywall02.dds", 13, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.250, 0.237, 0.222)), "iron": bone("Iron", (0.25, 0.262, 0.28), 9, 0.7),
        "lead": bone("Lead", (0.47, 0.515, 0.55), 12, 0.75), "flange": bone("Flange", (0.275, 0.255, 0.24), 9), "raw": bone("Raw", (0.40, 0.445, 0.485), 8, 0.75),
        "burnt": bone("Burnt", (0.52, 0.55, 0.58), 9, 0.95),
        "accent": T("Accent", "Scratch_C_13.dds", 9, "Scratch_C_13_n.dds", rough=0.9, tint=(0.335, 0.285, 0.215)),
        "sheet": T("Sheet", "basicGate.dds", 19, "basicGate_n.dds", rough=0.9, tint=(0.385, 0.36, 0.385)),
        "deck": bone("Deck", (0.36, 0.37, 0.385), 9), "oil": T("Oil", "wall02.dds", 9, "wall02_n.dds", rough=0.8, tint=(0.30, 0.275, 0.27)),
        "cable": T("Cable", "rope.png", 2.4, own=True, rough=0.9, tint=(0.20, 0.215, 0.245)),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.72, 0.72, 0.70)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.42, 0.42, 0.49)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.8, tint=(0.62, 0.78, 0.92)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.38, 0.40, 0.42)),
        "rope": T("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.60, 0.66, 0.76)),
        "rubber": T("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.60, 0.59, 0.58)),
        "hole": T("Hole", "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.34, 0.31, 0.30)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.7, bump=False, tint=(0.42, 0.38, 0.33)),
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



def rrect(w, h, r=None, steps=2):
    """The rounded rectangle: 4 * (steps + 1) points, counter-clockwise."""
    r = min(w, h) * 0.25 if r is None else max(0.0, min(r, w / 2, h / 2))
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

    def loft(self, rings, mat, caps=(True, True), tones=None, mats=None, side=None, points=None, skip=(), shade=1.0, caps_mat=(None, None), caps_tone=(1.0, 1.0), closed=True, wrap=True, place=None):
        """A solid through rings of game points (the same count in each). tones: one a ring; mats: one a span between two rings (None the main
        one); side: a tone a side; points: a tone a point of the ring (so that
        a corner is worn and a hollow is dark); skip: sides left out; closed: whether each ring closes."""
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
        r = min(w, h) * 0.25 if r is None else r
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
        ring = [at - w * 0.04 + (ex * math.cos(s + math.tau / 4 * i) + ey * math.sin(s + math.tau / 4 * i)) * r for i in range(4)]
        for i in range(4):
            self.face([ring[i], ring[(i + 1) % 4], at + w * r * 0.40], mat, None, [_mul(tone, 0.6), _mul(tone, 0.6), _mul(tone, 1.3)], w)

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

    def flange(self, at, axis, r, mat, sides=8, tone=1.0, studs=6, blind=False, nut=None):
        """The bolted pair of thick discs round a pipe of radius r, its middle at at; studs: how many bolts; blind: the last one closed (a lid)."""
        t, big = max(0.3, r * 0.32), r * 1.42 + 0.42
        prof = [(-t, r * 0.96), (-t, big), (-0.07, big), (0.0, big * 0.88), (0.07, big), (t, big), (t, r * 0.5 if blind else r * 0.96)]
        self.turned(at, axis, prof, mat, sides, (False, blind), tones=[0.75, 1.3, 1.05, 0.35, 1.05, 1.35, 0.95], shade=tone)
        ex, ey, w = _axes(axis)
        for i in range(studs):
            a = math.tau * (i + 0.5) / studs
            p = (ex * math.cos(a) + ey * math.sin(a)) * (r + big) * 0.5
            for k in (-1, 1):
                self.rivet(V(at) + p + w * k * t, w * k, nut or mat, max(0.2, (big - r) * 0.34), 1.35 * tone)
        return self

    @staticmethod
    def _along(points, uvs, move, tile):
        """The lattice's texture runs along the bars, clear of its picture's dark foot: it would show as a hard step across them."""
        if uvs:
            uvs = [(v + move[1], u + move[0]) for u, v in uvs]
        else:
            d = max((b - a for a, b in zip(points, points[1:] + points[:1])), key=lambda e: e.length).normalized()
            n = max(((points[i - 1] - points[i]).cross(points[(i + 1) % len(points)] - points[i]) for i in range(len(points))), key=lambda e: e.length).normalized()
            e = n.cross(d)
            uvs = [(p.dot(d) / tile + move[0], p.dot(e) / tile + move[1]) for p in points]
        low, high = min(v for _, v in uvs), max(v for _, v in uvs)
        start = 0.16 + (low % 1.0) * max(0.0, 0.8 - (high - low))
        return [(u, v - low + start) for u, v in uvs]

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
        for poly, (ids, mat, uvs, tones, move) in zip(me.polygons, self.faces):
            if mat.name.startswith("Frame"):
                uvs, move = self._along([self.points[i] for i in ids], uvs, move, mat["tile"]), (0.0, 0.0)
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


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


# --- the lattice ----------------------------------------------------------------------------------------------------------------------------
# The tones of an angle iron's outline: its corner worn bright, its edges lighter, its hollow dark.
_ANGLE = (1.75, 1.3, 1.0, 0.55, 1.0, 1.3)


def _flat(x, p, q, n, w, t, lift, mat, tone=1.0, bow=None, caps=(False, False)):
    """A flat bar from p to q on a face of normal n, from lift to lift + t over it; bow: how its middle is bent (a vector)."""
    p, q = V(p), V(q)
    side = n.cross(q - p).normalized()
    pts = [p, q] if bow is None else [p, p.lerp(q, 0.30) + bow * 0.72, p.lerp(q, 0.58) + bow, q]
    x.loft([[c + side * u * w / 2 + n * (lift + v * t) for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for c in pts], mat, caps, side=[0.7, 1.15, 1.0, 1.15], points=[0.9, 0.9, 1.2, 1.2], shade=tone * _off(0.09))


def _angle(x, a, b, ox, oy, s, th, mat, cuts=(), caps=(True, True), tone=1.0, s1=None):
    """An angle iron from a to b, its corner on that line, ox and oy the ways its corner looks; cuts: shares of its length with an own shade; s1: its width at b."""
    a, b, s1 = V(a), V(b), s1 or s
    shape = lambda q: [V((0, 0, 0)), -ox * q, -ox * q - oy * th, -ox * th - oy * th, -ox * th - oy * q, -oy * q]
    at = [0.0, *cuts, 1.0]
    x.loft([[a.lerp(b, t) + q for q in shape(s + (s1 - s) * t)] for t in at], mat, caps, tones=[_off(0.12) * tone for _ in at], points=_ANGLE)


def _gusset(x, c, u, d, n, s, lo, hi, high, mat, bolts=3, nut=None, tone=1.0):
    """The plate over a joint: c on the leg's corner, u inwards, d along the leg, n outwards; it runs lo down and hi up the leg, high over the face."""
    k = _off(0.08)
    shape = [(-0.02, -lo * k), (-0.02, hi * k), (1.42 * s, hi * 0.42), (1.42 * s, -lo * 0.42)]
    x.loft([[c + u * p + d * q + n * w for p, q in shape] for w in (0.05, high)], mat, points=[1.25, 1.25, 1.05, 1.05], shade=tone * _off(0.08))
    spots = [(0.5 * s, hi * 0.56), (0.5 * s, -lo * 0.56), (1.1 * s, (hi - lo) * 0.2)]
    for p, q in ([z for z in spots if abs(z[1]) > 0.1 or lo * hi > 0] if bolts > 2 else spots[:2] if lo * hi > 0 else spots[(0 if hi > lo else 1):][:1]):
        x.rivet(c + u * p + d * q + n * high, n, nut or mat, 0.22 + s * 0.09, 1.7)


class Mast:
    """Where a mast is, for bolting things to it: the same a, b, wa, wb, bays and up as mast() got. levels: the shares of its length where its bays end."""

    def __init__(self, a, b, wa, wb=None, bays=None, up=None):
        self.a, self.b, self.wa, self.wb = V(a), V(b), wa, wa if wb is None else wb
        self.ex, self.ey, self.d = _axes(self.b - self.a, up)
        self.length = (self.b - self.a).length
        self.even = abs(self.wa - self.wb) < 0.02 * max(self.wa, self.wb)
        mean = self.wa if self.even else (self.wa - self.wb) / math.log(self.wa / self.wb)
        self.bays = n = bays or max(1, round(self.length / mean / 1.12))
        self.levels = [i / n if self.even else (self.wa * (self.wb / self.wa) ** (i / n) - self.wa) / (self.wb - self.wa) for i in range(n + 1)]
        self.ways = ((self.ex, self.ey), (self.ey, -self.ex), (-self.ex, -self.ey), (-self.ey, self.ex))      # a side's outward way and its across

    def width(self, t):
        return self.wa + (self.wb - self.wa) * t

    def middle(self, t):
        """The game point in the middle of the mast at a share t of its length."""
        return self.a.lerp(self.b, t)

    def side(self, way):
        """The number of the side that looks nearest to way ("+z", a vector, or its number)."""
        return way if isinstance(way, int) else max(range(4), key=lambda k: self.ways[k][0].dot(_dir(way)))

    def corner(self, t, k, q):
        """The corner at t of side k, q -1 or 1: the left or the right one along its across."""
        n, u = self.ways[k]
        return self.middle(t) + (n + u * q) * self.width(t) / 2

    def on(self, t, way):
        """The Frame on a side's middle at t, looking out, its up along the mast."""
        k = self.side(way)
        n, u = self.ways[k]
        d = (self.middle(1) + n * self.wb / 2 - self.middle(0) - n * self.wa / 2).normalized()
        return Frame(self.middle(t) + n * self.width(t) / 2, (n - d * n.dot(d)).normalized(), d)


def mast(name, m, a, b, wa, wb=None, bays=None, size=None, up=None, brace="x", open=(), bent=True, patch=True, feet=True, head=True, bolts=2, mat=None):
    """THE part of this kit: a tapering lattice mast of square section from a to b (its middle line), wa and wb wide there. Four legs of heavy angle iron,
    one big X of flat bar to a bay and side whose bars cross with a gap (brace="single": one bar, turning about from bay to bay), gussets bolted over
    the joints, a frame at each end (feet, head; feet also puts a plate under each leg). bays: default as long as the mast is wide there, so they get
    shorter with the taper. size: the legs' width, "S", "M", "L" or a number (default from wa). up: the way one side looks (default +z upright, +y lying).
    open: what stays without bracing, a list of sides ("+z"), bays (0 at a) or (bay, side) pairs. bent, patch: one bar bent, and one replaced by a pipe with
    its splint: True (anywhere), (bay, side) or False. Mast(a, b, wa, wb, bays, up) says where its sides and joints are."""
    g = Mast(a, b, wa, wb, bays, up)
    x, mat = Mould(name), mat or m["frame"]
    s = _size(size) if size is not None else _clamp(0.085 * max(g.wa, g.wb) + 0.42, 0.9, 1.7)
    thin = lambda t: s * (0.52 + 0.48 * g.width(t) / max(g.wa, g.wb))         # the irons get lighter with the taper
    th, bw, bt = 0.14 + s * 0.2, max(0.6, s * 0.64), 0.14 + s * 0.12
    left_out = set()
    for q in ([open] if isinstance(open, (str, int)) else open):
        if isinstance(q, tuple) and len(q) == 2 and not isinstance(q[0], float):
            left_out.add((q[0] % g.bays, g.side(q[1])))
        elif isinstance(q, int):
            left_out.update((q % g.bays, k) for k in range(4))
        else:
            left_out.update((i, g.side(q)) for i in range(g.bays))
    free = [(i, k) for i in range(g.bays) for k in range(4) if (i, k) not in left_out]
    pick = lambda v: (v[0] % g.bays, g.side(v[1])) if isinstance(v, (tuple, list)) else (free.pop(RNG.randrange(len(free))) if v and len(free) > 3 else None)
    bent, patch = pick(bent), pick(patch)
    for k in range(4):                                                        # the legs
        ox, oy = g.ways[k]
        _angle(x, g.corner(0, k, 1), g.corner(1, k, 1), ox, oy, thin(0), th, mat, g.levels[1:-1], s1=thin(1))
    for k in range(4):
        n, u = g.ways[k]
        f = g.on(0.5, k)
        nf, d = f.out, f.up
        high = bt + 0.16 + s * 0.06
        for i in range(g.bays):
            if (i, k) in left_out:
                continue
            t0, t1 = g.levels[i], g.levels[i + 1]
            e = min(s * 0.85, (t1 - t0) * g.length * 0.16)
            spot = lambda t, q, w: g.corner(t, k, q) - u * q * thin(t) * 0.62 + d * w
            pairs = [(spot(t0, -1, e), spot(t1, 1, -e)), (spot(t0, 1, e), spot(t1, -1, -e))]
            for j, (p, q) in enumerate(pairs):
                if brace == "single" and j != (i + k) % 2:
                    continue
                lift = 0.0 if j == 0 else -th - bt
                if patch == (i, k) and j == 0:                                # a length of pipe in the bar's place, strapped on
                    r = bw * 0.52
                    x.pipe([p + nf * (r + bt), q + nf * (r + bt)], r, m["lead"], 7, tones=[0.9, 1.05])
                    for c in (p.lerp(q, 0.09), p.lerp(q, 0.91)):
                        x.turned(c + nf * (r + bt), q - p, [(-0.45, r * 1.0), (-0.42, r * 1.28), (0.42, r * 1.28), (0.45, r * 1.0)], m["flange"], 7, (False, False), tones=[0.7, 1.3, 1.3, 0.7])
                    continue
                bow = (u * (-0.45 if j else 0.5) + d * 0.5 + nf * (0.5 if j == 0 else -0.4)) * (q - p).length * 0.075 if bent == (i, k) and j == 0 else None
                _flat(x, p, q, nf, max(0.6, bw * thin((t0 + t1) / 2) / s), bt, lift, mat, 1.0, bow)
        for i, t in enumerate(g.levels):                                      # the gussets
            for q in (-1, 1):
                z = thin(t)
                lo = min(1.25 * z, (t - g.levels[i - 1]) * g.length * 0.2) if i and (i - 1, k) not in left_out else 0.0
                hi = min(1.25 * z, (g.levels[i + 1] - t) * g.length * 0.2) if i < g.bays and (i, k) not in left_out else 0.0
                if lo or hi:
                    _gusset(x, g.corner(t, k, q), -u * q, d, nf, z, max(lo, 0.4 * z), max(hi, 0.4 * z), high, mat, bolts)
    if patch:                                                                 # the splint on the leg beside it
        i, k = patch
        n, u = g.ways[k]
        t = (g.levels[i] + g.levels[i + 1]) / 2
        c, d = g.corner(t, k, 1), (g.corner(1, k, 1) - g.corner(0, k, 1)).normalized()
        h = min(2.3 * s, (g.levels[i + 1] - g.levels[i]) * g.length * 0.3)
        x.loft([[c + d * w + q for q in (n * 0.2 + u * 0.2, n * 0.2 - u * s * 1.05, -u * s * 1.05, V((0, 0, 0)), -n * s * 1.05, -n * s * 1.05 + u * 0.2)] for w in (-h, h)], mat, points=[1.3, 1.05, 0.9, 0.8, 0.9, 1.05], shade=1.2)
        for w in (-0.62, 0.62):
            x.rivet(c + d * h * w - u * s * 0.5 + n * 0.2, n, m["flange"], 0.32, 1.4)
            x.rivet(c + d * h * w - n * s * 0.5 + u * 0.2, u, m["flange"], 0.32, 1.4)
    for t, on_, way in ((0.0, feet, 1), (1.0, head, -1)):                     # the frames at its ends
        if not on_:
            continue
        tall, lip = s * (1.15 if way > 0 else 1.45), 0.44 + s * 0.18          # its lips stand over the gussets
        for k in range(4):
            f = g.on(t, k)
            w = g.width(t) / 2 + 0.12
            c = f.at + f.up * way * (tall / 2 if way < 0 else tall / 2 + 0.25)
            hw = w + (0.32 if k % 2 else 0.0)
            rings = [[c + f.across * z * hw + f.up * v * tall / 2 + f.out * o for v, o in ((-1, -0.12), (1, -0.12), (1, lip), (0.62, lip), (0.5, 0.26), (-0.5, 0.26), (-0.62, lip), (-1, lip))] for z in (-1, 1)]
            x.loft(rings, mat, points=[0.7, 0.8, 1.35, 1.2, 0.8, 0.75, 1.1, 1.3], shade=_off(0.08))
    if feet:
        for k in range(4):
            c = g.corner(0, k, 1)
            ox, oy = g.ways[k]
            f = Frame(c - (ox + oy) * s * 0.42 - g.d * 0.35, g.d, ox)
            x.box(f, s * 2.6, s * 2.6, 0.5, mat, 0.12, tone=1.0)
            for p, q in ((-0.95, 0.95), (0.95, -0.95), (0.95, 0.95)):
                x.rivet(f.p(p * s, q * s, 0.5), g.d, mat, 0.38, 1.7)
    return [x.done()]


def truss(name, m, a, b, h, bays=None, size=None, up="+y", brace="x", prong=(0.0, 0.0), posts=True, open=(), patch=False, bolts=2, mat=None):
    """A flat lattice girder from a to b (its middle line), h high over all: two heavy tee irons and one X to a bay, a bar on each side of their webs, gussets
    on both faces, a post at each end. For a chassis, a keel, a rack. prong: how far the chords stick out past the end posts at a and b (a fork, a buffer).
    open: bays without bracing (an axle or a pipe goes through). patch: a bay whose one bar is a pipe."""
    a, b = V(a), V(b)
    side, top, d = _axes(b - a, up)
    x, mat, n = Mould(name), mat or m["frame"], (b - a).length
    s = _size(size) if size is not None else _clamp(h * 0.16 + 0.3, 0.85, 1.7)
    th, web, bw, bt = 0.14 + s * 0.2, 0.12 + s * 0.12, max(0.6, s * 0.64), 0.12 + s * 0.1
    bays = bays or max(1, round(n / (h * 1.1)))
    for k in (-1, 1):
        y = top * k * h / 2
        shape = [(-s * 0.7, 0), (s * 0.7, 0), (s * 0.7, -th), (web, -th), (web, -s), (-web, -s), (-web, -th), (-s * 0.7, -th)]
        at = [a - d * prong[0]] + [a.lerp(b, i / bays) for i in range(0 if prong[0] else 1, bays + (1 if prong[1] else 0))] + [b + d * prong[1]]
        x.loft([[p + y + side * u + top * v * k for u, v in shape] for p in at], mat, tones=[_off(0.1) for _ in at], points=[1.3, 1.3, 1.2, 0.65, 0.95, 0.95, 0.65, 1.2])
    lo, hi = -h / 2 + th, h / 2 - th
    e = s * 0.8
    for i in range(bays):
        if i in open:
            continue
        p0, p1 = a.lerp(b, i / bays), a.lerp(b, (i + 1) / bays)
        for j, k in ((0, 1), (1, -1)):
            if brace == "single" and j != i % 2:
                continue
            ya, yb = (lo + s * 0.4, hi - s * 0.4) if j == 0 else (hi - s * 0.4, lo + s * 0.4)
            p, q = p0 + top * ya + d * e, p1 + top * yb - d * e
            if patch is not False and patch is not None and i == (0 if patch is True else patch) and j == 0:
                x.pipe([p + side * (web + bw * 0.55), q + side * (web + bw * 0.55)], bw * 0.5, m["lead"], 7, tones=[0.95, 1.05])
                continue
            _flat(x, p, q, side * k, bw, bt, web, mat)
    for i in range(bays + 1):
        c = a.lerp(b, i / bays)
        left, right = i > 0 and i - 1 not in open, i < bays and i not in open
        if not (left or right):
            continue
        for k in (-1, 1):
            for z in (-1, 1):
                _gusset(x, c + top * k * (h / 2 - th) + side * z * 0.0, top * -k, d, side * z, s * 0.9, 1.3 * s if left else 0.5 * s, 1.3 * s if right else 0.5 * s, web + bt + 0.1 + s * 0.05, mat, bolts)
    if posts:
        for p, k in ((a, 1), (b, -1)):
            x.box(Frame(p - d * k * 0.32, d * k, top), s * 1.5, h * 1.02, 0.55, mat, 0.12, tone=1.05)
            for v in (-0.32, 0.32):
                x.rivet(p + top * v * h - d * k * 0.34, -d * k, m["flange"], 0.34, 1.35)
    return [x.done()]


def strut(name, m, a, b, size="M", out=("+x", "+y"), kind="angle", ends=True, mat=None):
    """A single member from a to b with a plate at each end: "angle" (an angle iron whose corner looks to the two ways of out), "flat" (a flat bar on edge), "pipe"."""
    s, a, b, x = _size(size), V(a), V(b), Mould(name)
    mat = mat or m["lead" if kind == "pipe" else "frame"]
    d = (b - a).normalized()
    ox = _dir(out[0])
    ox = (ox - d * ox.dot(d)).normalized()
    oy = _dir(out[1])
    oy = oy - d * oy.dot(d) - ox * oy.dot(ox)
    oy = oy.normalized() if oy.length > 1e-3 else d.cross(ox)
    if kind == "angle":
        _angle(x, a + (ox + oy) * s * 0.35, b + (ox + oy) * s * 0.35, ox, oy, s, 0.14 + s * 0.2, mat, (0.5,))
    elif kind == "pipe":
        x.pipe([a, b], s * 0.42, mat, 8, tones=[_off(0.08), _off(0.08)])
    else:
        _flat(x, a, b, ox, max(0.6, s * 0.8), 0.3 + s * 0.08, -0.2, mat, caps=(True, True))
    if ends:
        for p, k in ((a, 1), (b, -1)):
            x.box(Frame(p - d * k * 0.18, d * k, oy), s * 1.5, s * 1.5, 0.36, mat, 0.1, tone=1.05)
            for u in (-1, 1):
                x.rivet(p + d * k * 0.18 + (ox - oy) * u * s * 0.5, d * k, m["flange"], 0.28, 1.35)
    return [x.done()]


def knee(name, m, corner, along, up, size="M", mat=None):
    """The gusset in a corner where two members meet: a thick plate with a cut throat, three bolts a side."""
    s, u, v, c = _size(size), _dir(along), _dir(up), V(corner)
    n, r, x = u.cross(v), _size(size) * 3.0, Mould(name)
    x.loft([[c + u * p + v * q + n * w for p, q in ((-0.3 * s, -0.3 * s), (r, -0.3 * s), (r, s * 0.5), (s * 0.5, r), (-0.3 * s, r))] for w in (-0.24, 0.24)], mat or m["frame"], points=[1.0, 1.2, 1.2, 1.2, 1.2])
    for p, q in ((r * 0.78, s * 0.15), (s * 0.3, s * 0.3), (s * 0.15, r * 0.78)):
        for w in (-1, 1):
            x.rivet(c + u * p + v * q + n * w * 0.24, n * w, m["flange"], 0.32, 1.35)
    return [x.done()]


# --- pipes ----------------------------------------------------------------------------------------------------------------------------------

def _band(x, m, at, axis, r, to=None, reach=1.4, mat=None):
    """A strap round a pipe and its bracket towards to."""
    x.turned(at, axis, [(-0.42, r * 0.98), (-0.4, r * 1.0 + 0.24), (0.4, r * 1.0 + 0.24), (0.42, r * 0.98)], mat or m["frame"], 8, (False, False), tones=[0.7, 1.3, 1.3, 0.7])
    if to is not None:
        t = _dir(to)
        x.box(Frame(V(at) + t * r * 0.8, t, axis), r * 1.1 + 0.5, 0.9, reach + r * 0.2, mat or m["frame"], 0.0, tone=1.0)
        x.box(Frame(V(at) + t * (r + reach - 0.1), t, axis), r * 1.9 + 1.0, 1.5, 0.35, mat or m["frame"], 0.1, tone=1.1)


def pipe(name, m, points, r=1.4, flanges=(0.0, 1.0), clamps=(), studs=6, bend=None, mat=None, sides=None, ends=(True, True)):
    """A run of thick pipe through game points with real bends. flanges: the shares of its length where a bolted flange pair sits (0 and 1 its ends);
    clamps: [(share, way to the frame, reach)], a strap round it with a bracket that long. r 1.2 to 3. Give every run a beginning and an end: a tank,
    a valve, a pump."""
    x, sides = Mould(name), sides or (10 if r > 1.9 else 8)
    path = _bent([V(p) for p in points], r * 2.4 if bend is None else bend, 3)
    rings, dirs = _sweep(path, [r] * len(path), sides)
    x.loft(rings, mat or m["lead"], ends, tones=[_off(0.1) for _ in rings])
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + (b - a).length)

    def spot(share):
        q = _clamp(share, 0, 1) * at[-1]
        i = next(j for j in range(len(path) - 1) if q <= at[j + 1] + 1e-6)
        return path[i].lerp(path[i + 1], (q - at[i]) / max(1e-6, at[i + 1] - at[i])), (path[i + 1] - path[i]).normalized()
    for f in flanges:
        p, d = spot(f)
        x.flange(p, d, r, m["flange"], sides, studs=studs, tone=_off(0.08))
        x.oil.append((p, r * 2.4))
    for c in clamps:
        p, d = spot(c[0])
        _band(x, m, p, d, r, c[1], c[2] if len(c) > 2 else 1.4)
    return [x.done()]


def _handwheel(x, m, at, axis, R, rim=None, dish=0.35, mat=None):
    """The valve wheel: a thick rim, four spokes, a nut."""
    at, (ex, ey, w) = V(at), _axes(axis)
    t, mat, n = rim or (0.17 + R * 0.075), mat or m["accent"], 10
    rings = []
    for i in range(n):
        a = math.tau * i / n
        o = ex * math.cos(a) + ey * math.sin(a)
        rings.append([at + w * dish + o * (R + t * p * 1.1) + w * t * q for p, q in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8))])
    x.loft(rings + [rings[0]], mat, (False, False), points=[0.75, 1.15, 1.35, 1.0], tones=[_off(0.12) for _ in range(n)] + [1.0])
    s = RNG.uniform(0, math.pi / 2)
    for i in range(4):
        a = s + math.pi / 2 * i
        o, side = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        x.loft([[c + side * p * k + w * q * t * 0.7 for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, k in ((at, t * 1.3), (at + w * dish + o * R * 0.97, t * 0.85))], mat, (False, False), side=[0.7, 1.0, 1.25, 1.0])
    x.turned(at - w * 0.12, w, [(0, t * 2.3), (0.3 + t, t * 2.1), (0.55 + t, t * 1.1)], m["raw"], 6, (False, True), tones=[0.8, 1.1, 1.2])


def handwheel(name, m, at, axis="+y", r=2.2, mat=None):
    """The valve wheel alone, at its hub, looking along axis: a brake, a hatch, a tiller."""
    x = Mould(name)
    _handwheel(x, m, at, axis, r, mat=mat)
    return [x.done()]


def _valve(x, m, at, axis, r, up="+y", wheel=None, stem=1.0, flanges=True, studs=6):
    at, d, u = V(at), _dir(axis), _dir(up)
    u = (u - d * u.dot(d)).normalized()
    long = r * 1.75 + 0.5
    x.turned(at, d, [(-long, r * 1.02), (-long * 0.72, r * 1.05), (-long * 0.42, r * 1.5), (long * 0.42, r * 1.5), (long * 0.72, r * 1.05), (long, r * 1.02)], m["lead"], 8, tones=[0.8, 0.85, 1.1, 1.1, 0.85, 0.8], up=u)
    if flanges:
        for k in (-1, 1):
            x.flange(at + d * k * long, d, r, m["flange"], 8, studs=studs)
    h = r * 1.5
    x.turned(at + u * h * 0.72, u, [(0, r * 1.0), (h * 0.55, r * 0.85), (h * 0.55, r * 1.25), (h * 0.55 + 0.45, r * 1.25), (h * 0.55 + 0.6, r * 0.5), (h * 0.55 + 0.6 + r * 0.8, r * 0.36)], m["lead"], 8, (False, True), tones=[0.8, 0.8, 1.2, 1.3, 0.85, 1.0])
    top = at + u * (h * 1.27 + 0.6 + r * 0.8)
    x.turned(top - u * 0.1, u, [(0, 0.2 + r * 0.06), (stem + 0.3, 0.2 + r * 0.06)], m["raw"], 5)
    _handwheel(x, m, top + u * stem, u, wheel or (r * 1.35 + 0.75))
    x.oil.append((at, r * 3))
    return top + u * stem


def valve(name, m, at, axis="+x", r=1.4, up="+y", wheel=None, stem=1.0):
    """A cast valve in a run of pipe of radius r: at its middle, axis along the pipe, its body between two flange pairs, its wheel (radius wheel) in dull ochre
    towards up. It covers r * 1.75 + 0.5 of the pipe on each side."""
    x = Mould(name)
    _valve(x, m, at, axis, r, up, wheel, stem)
    return [x.done()]


def manifold(name, m, a, b, n=3, r=1.6, up="+y", branch=None, length=3.4, valves=True, blind=(True, True)):
    """A thick header of radius r from a to b with n branches towards up, a valve with its wheel (looking sideways) in each, a flange on each branch's end;
    blind: whether its own ends are closed with a blind flange."""
    a, b, x = V(a), V(b), Mould(name)
    d = (b - a).normalized()
    u = _dir(up)
    u = (u - d * u.dot(d)).normalized()
    out, q = u.cross(d), branch or r * 0.62
    x.turned(a, d, [(0, r), (0.5 * (b - a).length, r), ((b - a).length, r)], m["lead"], 10, tones=[0.95, _off(0.08), 0.95])
    for p, k, on_ in ((a, -1, blind[0]), (b, 1, blind[1])):
        x.flange(p - d * k * 0.2, d * k, r, m["flange"], 10, blind=on_)
    for i in range(n):
        p = a.lerp(b, (i + 0.5) / n)
        x.turned(p, u, [(r * 0.7, q * 1.5), (r * 1.15, q * 1.05), (r + length, q)], m["lead"], 8, tones=[0.75, 1.0, 0.95])
        if valves:
            _valve(x, m, p + u * (r + length * 0.62), u, q, out, None, 0.5, False)
        x.flange(p + u * (r + length), u, q, m["flange"], 8)
    return [x.done()]


def tree(name, m, at, height=15.0, r=1.5, arms=("+x", "-x"), reach=5.0, wheel="+z", cap=True):
    """The wellhead: a thick upright pipe of radius r on a big foot flange at at, height high, a main valve, a cross with an arm to each of arms (reach long, a
    valve and a blind flange on it), a second valve and a blind cap. wheel: the way the main wheels look."""
    x, at, up = Mould(name), V(at), V((0, 1, 0))
    x.turned(at, up, [(0, r * 2.5), (0.7, r * 2.5), (0.85, r * 2.3), (0.85, r * 1.5), (height * 0.2, r * 1.1), (height * 0.2, r)], m["lead"], 12, (True, False), tones=[0.7, 1.15, 1.2, 0.7, 1.0, 0.9])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.rivet(at + V((math.cos(a), 0, math.sin(a))) * r * 2.0 + up * 0.85, up, m["flange"], 0.42, 1.35)
    x.turned(at, up, [(height * 0.15, r), (height * 0.94, r)], m["lead"], 10, (False, False), tones=[0.9, 1.05])
    _valve(x, m, at + up * height * 0.34, up, r, wheel, None, 0.7)
    c = at + up * height * 0.62
    x.turned(c, up, [(-r * 1.5, r * 1.1), (-r * 1.2, r * 1.45), (r * 1.2, r * 1.45), (r * 1.5, r * 1.1)], m["lead"], 8, tones=[0.8, 1.05, 1.15, 0.9])
    for k in (-1, 1):
        x.flange(c + up * k * r * 1.75, up, r, m["flange"], 8)
    for way in arms:
        d = _dir(way)
        x.turned(c, d, [(r * 0.9, r * 1.15), (r * 1.7, r * 0.8), (reach, r * 0.8)], m["lead"], 8, tones=[0.8, 1.0, 1.0])
        _valve(x, m, c + d * (reach * 0.6 + 0.3), d, r * 0.72, up, None, 0.5, False)
        x.flange(c + d * reach, d, r * 0.8, m["flange"], 8, blind=True)
    if cap:
        _valve(x, m, at + up * height * 0.84, up, r * 0.82, wheel, None, 0.6, False)
        x.flange(at + up * height * 0.95, up, r, m["flange"], 8, blind=True)
    x.oil.append((at + up * height * 0.3, r * 4))
    return [x.done()]


# --- the full bodies ------------------------------------------------------------------------------------------------------------------------

class _Round:
    """A round wall in rings, with its texture's places and its tones, so that a run of oil can lie on it."""

    def __init__(self, rings, places, tones):
        self.rings, self.places, self.tones, self.n = rings, places, tones, len(rings[0])       # places: a function of (u, v) to a texture place

    def _pair(self, v):
        j = min(len(self.rings) - 2, max(0, int(v)))
        return j, v - j

    def at(self, u, v):
        j, t = self._pair(v)
        i, s = math.floor(u), u - math.floor(u)
        p = [self.rings[a][(i + b) % self.n] for a, b in ((j, 0), (j, 1), (j + 1, 0), (j + 1, 1))]
        c = (sum(self.rings[j], V((0, 0, 0))) / self.n).lerp(sum(self.rings[j + 1], V((0, 0, 0))) / self.n, t)
        q = p[0].lerp(p[1], s).lerp(p[2].lerp(p[3], s), t)
        return q, (q - c).normalized()

    def tone(self, v):
        j, t = self._pair(v)
        return self.tones[j] + (self.tones[j + 1] - self.tones[j]) * t

    def wall(self, x, mat, runs=(), below=None, dark=0.15):
        """Its faces. runs: black runs of oil in its paint, soft at their edges: (along, at, half width, [how strong at each ring or column]) with along "v" (down
        the wall, over the column at) or "u" (round it, at the place at between two rings). below: (columns, material), tar on some of its sides."""
        cols, rows = {float(i): {} for i in range(self.n + 1)}, {float(j): {} for j in range(len(self.rings))}
        for along, at, half, force in runs:
            grid, turns = (cols, (at, at - self.n, at + self.n)) if along == "v" else (rows, (at,))
            for c in turns:
                for q in (c - half, c, c + half):
                    if 0 <= q <= (self.n if along == "v" else len(self.rings) - 1):
                        grid.setdefault(round(q, 4), {})
                if round(c, 4) in grid:
                    grid[round(c, 4)] = {i: max(k, grid[round(c, 4)].get(i, 0)) for i, k in enumerate(force)}
        x.new().shift = (0.0, 0.0)
        us, vs, tar = sorted(cols), sorted(rows), set(below[0]) if below else ()

        def tone(u, v):
            k = cols[u].get(v, 0.0) if v == int(v) else 0.0
            k = max(k, rows[v].get(u % self.n, 0.0) if u == int(u) else 0.0)
            return self.tone(v) * (1 - k * (1 - dark))
        spots = {(u, v): (self.at(u, v)[0], self.places(u, v), tone(u, v)) for u in us for v in vs}
        for a, b in zip(us, us[1:]):
            mt = below[1] if int(a) % self.n in tar else mat
            for c, d in zip(vs, vs[1:]):
                q = [spots[k] for k in ((a, c), (b, c), (b, d), (a, d))]
                x.face([k[0] for k in q], mt, [k[1] for k in q], [k[2] for k in q], self.at((a + b) / 2, (c + d) / 2)[1])


def _hoop(x, m, at, w, t, r, sides, mat=None, wide=0.55, high=0.32, lug=None, start=0.0):
    ex, ey, w = _axes(w)
    x.turned(at + w * t, w, [(-wide, r * 0.99), (-wide * 0.8, r + high), (wide * 0.8, r + high), (wide, r * 0.99)], mat or m["frame"], sides, (False, False), tones=[0.6, 1.25, 1.25, 0.8], start=start)
    if lug is not None:
        o = ex * math.cos(lug) + ey * math.sin(lug)
        c = o.cross(w)
        for k in (-1, 1):
            x.box(Frame(at + w * t + o * (r + 0.1) + c * k * 0.55, o, w), 0.5, wide * 2.3, 1.15, mat or m["frame"], 0.0, tone=1.15)
        x.turned(at + w * t + o * (r + 0.75) - c * 1.2, c, [(0, 0.24), (2.4, 0.24)], m["raw"], 5)


def _manhole(x, m, f, r, neck=0.7, mat=None, bolts=6, handle=True):
    """A bolted lid on a neck."""
    x.turned(f.at, f.out, [(-0.6, r * 0.9), (neck, r * 0.9), (neck, r * 1.22), (neck + 0.3, r * 1.22), (neck + 0.36, r * 1.18), (neck + 0.62, r * 1.16), (neck + 0.8, r * 0.8)], mat or m["flange"], 10, (False, True), up=f.up, tones=[0.6, 0.7, 1.0, 1.25, 0.5, 1.25, 1.2])
    for i in range(bolts):
        a = math.tau * (i + 0.5) / bolts
        x.rivet(f.p(math.cos(a) * r * 0.98, math.sin(a) * r * 0.98, neck + 0.7), f.out, m["raw"], 0.26, 1.2)
    if handle:
        x.bar(f.p(-r * 0.4, 0, neck + 1.05), f.p(r * 0.4, 0, neck + 1.05), 0.28, 0.28, m["raw"], f.out, tones=[1.0, 1.0])
        for k in (-1, 1):
            x.bar(f.p(k * r * 0.3, 0, neck + 0.7), f.p(k * r * 0.3, 0, neck + 1.0), 0.24, 0.24, m["raw"], f.up, (False, False), tones=[0.7, 0.9])


def tank(name, m, at, r=7.0, h=16.0, lid="cone", hoops=2, ribs=2, hatch="+z", glass="-x", runs=7, band=False, foot=True, vent=True, sides=16, mat=None):
    """The upright round tank, the pale full body of every vehicle here: at the middle of its foot, r its radius (5 to 14), h the height of its wall. lid: a
    shallow "cone" (with radial bars), a "dome" or "flat"; hoops round its middle, ribs pressed under its lid; hatch: the way its lower manhole and the lid's
    look (None: only the lid's); glass: the way its sight glass looks (None: none); runs: how many black runs of oil come down from the lid; band: a band in dull ochre."""
    x, at, w, mat = Mould(name), V(at), V((0, 1, 0)), mat or m["paint"]
    ex, ey, _ = _axes(w)
    way = lambda d: math.atan2(_dir(d).dot(ey), _dir(d).dot(ex))
    seed = RNG.uniform(0, 60)
    top = h - (0.9 * ribs + 0.8 if ribs else 0.0)                           # where the pressed ribs begin
    levels = [0.0, top * 0.36, top * 0.72, top] + ([h] if ribs else [])
    ring = lambda t, q: [at + w * t + (ex * math.cos(math.tau * i / sides) + ey * math.sin(math.tau * i / sides)) * q * (1 + 0.016 * noise.noise(V((i * 0.9, t * 0.21, seed))) * (0.0 if t in (0.0, h) else 1.0)) for i in range(sides)]
    tall = max(19.0, h * 1.03)
    rep = max(1, round(math.tau * r / 22))
    off = RNG.random()

    def places(u, v):
        j = min(len(levels) - 2, max(0, int(v)))
        return off + u / sides * rep, 1.0 - (h - levels[j] - (levels[j + 1] - levels[j]) * (v - j)) / tall
    tones = [0.72, 1.0, 1.05, 0.92] + ([0.62] if ribs else [])
    g = _Round([ring(t, r) for t in levels], places, tones)
    used, down = [], []
    hot = way(hatch) / math.tau * sides if hatch else 0.0
    for i in range(runs):                                                    # most of them come from under the lid's manhole
        for _ in range(20):
            u = round(hot + RNG.gauss(0, 2.4)) % sides if i < runs * 0.6 else RNG.randrange(sides)
            if u not in used:
                break
        used.append(u)
        end = 0 if i == 0 else RNG.choice((0, 1, 1, 2, 2))                    # the ring where it fades out
        last = len(levels) - 1
        down.append(("v", u, RNG.uniform(0.12, 0.44), [0.0 if j <= end else 0.5 + 0.5 * (j - end) / (last - end) for j in range(last + 1)]))
    g.wall(x, mat, down)
    for i in range(ribs):                                                    # ribs pressed into the sheet
        t = top + 0.55 + 0.95 * i
        x.turned(at, w, [(t - 0.42, r * 0.985), (t - 0.12, r + 0.34), (t + 0.12, r + 0.34), (t + 0.42, r * 0.985)], mat, sides, (False, False), tones=[0.45, 0.85, 0.95, 0.5], shade=0.86, place=(off, 0.35))
    for i in range(hoops):
        _hoop(x, m, at, w, top * ((i + 0.62) / (hoops + 0.12) if hoops > 1 else 0.5), r, sides, lug=way(glass or "-x") + 0.7 + i * 0.12)
    if band:
        t = top * 0.52 if hoops != 1 else top * 0.72
        x.turned(at, w, [(t - 0.9, r * 1.012 + 0.03), (t + 0.9, r * 1.012 + 0.03)], m["accent"], sides, (False, False), tones=[0.95, 1.05])
    if foot:
        x.turned(at, w, [(-0.05, r + 0.75), (0.45, r + 0.75), (0.6, r + 0.55), (0.6, r * 0.98)], m["frame"], sides, (True, False), tones=[0.7, 1.1, 1.35, 0.7])
    rise = {"cone": r * 0.24, "dome": r * 0.34, "flat": 0.25}[lid]
    prof = [(h - 0.55, r * 0.98), (h - 0.5, r + 0.5), (h + 0.35, r + 0.55), (h + 0.55, r + 0.3)]
    prof += {"cone": [(h + 0.55 + rise, r * 0.2)], "dome": [(h + 0.55 + rise * 0.52, r * 0.78), (h + 0.55 + rise * 0.88, r * 0.46), (h + 0.55 + rise, r * 0.16)], "flat": [(h + 0.8, r * 0.5)]}[lid]
    x.turned(at, w, prof, mat, sides, (False, True), tones=[0.45, 0.95, 1.08, 0.88] + {"cone": [0.6], "dome": [0.8, 0.72, 0.6], "flat": [0.66]}[lid], place=(RNG.random(), 0.12))
    high = lambda q: h + 0.55 + (rise * (1 - (q - 0.2 * r) / (0.8 * r)) if lid == "cone" else rise * (1 - (q / r) ** 2) if lid == "dome" else 0.2)
    if lid == "cone":
        for i in range(6):
            a = math.tau * (i + 0.25) / 6
            o = ex * math.cos(a) + ey * math.sin(a)
            x.bar(at + w * (high(r * 0.24) + 0.02) + o * r * 0.24, at + w * (high(r) - 0.02) + o * (r + 0.1), 0.62, 0.5, m["frame"], w, tones=[1.1, 1.25])
    a = way(hatch) if hatch else 0.8
    o = ex * math.cos(a) + ey * math.sin(a)
    q = r * 0.5
    _manhole(x, m, Frame(at + w * (high(q) - 0.25) + o * q, (w + o * (0.2 if lid == "cone" else 0.1)).normalized(), o), _clamp(r * 0.24, 1.1, 2.4), 0.75)
    if vent:                                                                 # a bent breather
        o2 = -(ex * math.cos(a + 0.5) + ey * math.sin(a + 0.5))
        p = at + w * high(r * 0.55) + o2 * r * 0.55
        x.pipe([p - w * 0.4, p + w * 2.6, p + w * 2.6 + o2 * 1.6, p + w * 1.5 + o2 * 1.7], 0.42, m["lead"], 7, 0.8, 2, tones=[0.8, 1.1])
    if hatch:
        _manhole(x, m, Frame(at + w * max(2.6, h * 0.2) + o * r * 0.97, o), _clamp(r * 0.26, 1.2, 2.3), 0.55, bolts=8)
    if glass:
        o = _dir(glass)
        f = Frame(at + o * r * 0.98 + w * top * 0.5, o)
        half = min(top * 0.34, 6.0)
        x.pipe([f.p(0, -half, 0.9), f.p(0, -half * 0.1, 0.9)], 0.42, m["oil"], 6)
        x.pipe([f.p(0, -half * 0.1, 0.9), f.p(0, half, 0.9)], 0.40, m["glass"], 6, tones=[1.6, 1.6])
        for v in (-half, half):
            x.turned(f.p(0, v, -0.2), o, [(0, 0.55), (0.75, 0.55), (0.75, 0.78), (1.5, 0.78), (1.65, 0.5)], m["lead"], 6, (False, True), tones=[0.7, 0.9, 1.1, 1.2, 1.1])
        for u in (-0.85, 0.85):
            x.bar(f.p(u, -half - 0.6, 1.35), f.p(u, half + 0.6, 1.35), 0.34, 0.3, m["frame"], o, tones=[1.2, 1.2])
        for v in (-half * 0.55, half * 0.55):
            x.bar(f.p(-1.0, v, 1.44), f.p(1.0, v, 1.44), 0.34, 0.26, m["frame"], o, tones=[1.2, 1.2])
    return [x.done()]


def vessel(name, m, a, b, r=5.0, hoops=1, saddles=2, down="-y", hatch=0.5, runs=3, band=False, ends=("dome", "dome"), stub=None, foot=1.6, tar=0, sides=16, mat=None):
    """The same body lying: from a to b (its straight wall, the domed ends reach about r / 2 further), a studded ring at each end, hoops between, saddles standing
    foot below it (0: none), a manhole on top at a share hatch of its length (None: none), dark runs down its sides. ends: "dome", "flange" (a flat bolted
    lid) or "open" (goes on into another part). stub: "a" or "b", a short flanged pipe out of that end. tar: how many of its sixteen sides are tarred on each half of
    its belly (5: up to the waterline of a float)."""
    a, b, x, mat = V(a), V(b), Mould(name), mat or m["paint"]
    w, long = (b - a).normalized(), (b - a).length
    up = -_dir(down)
    up = (up - w * up.dot(w)).normalized()
    ex = up.cross(w)                                                         # angle 0 the top, half a turn the belly
    seed = RNG.uniform(0, 60)
    cap = [(0.34, 0.88), (0.52, 0.62), (0.60, 0.26)]
    prof = ([(-e * r, k * r) for e, k in cap[::-1]] if ends[0] == "dome" else []) + [(0.0, r), (long * 0.5, r), (long, r)] + ([(long + e * r, k * r) for e, k in cap] if ends[1] == "dome" else [])
    first = 3 if ends[0] == "dome" else 0
    ring = lambda t, q: [a + w * t + (up * math.cos(math.tau * i / sides) + ex * math.sin(math.tau * i / sides)) * q * (1 + (0.014 * noise.noise(V((i * 0.9, t * 0.2, seed))) if 0 < t < long else 0)) for i in range(sides)]
    tall = math.pi * r / 0.9
    wide = _clamp(tall, 13, 30)
    arc = [0.0]
    for p, q in zip(prof, prof[1:]):
        arc.append(arc[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    off = RNG.random()

    def places(u, v):
        j = min(len(prof) - 2, max(0, int(v)))
        turn = (u % sides) / sides
        turn = turn if turn <= 0.5 else 1 - turn
        return off + (arc[j] + (arc[j + 1] - arc[j]) * (v - j)) / wide, 0.9 - turn * 2 * 0.86
    g = _Round([ring(t, q) for t, q in prof], places, [1.0 if 0 <= t <= long else 0.94 for t, _ in prof])
    round_ = []
    for i in range(runs):                                                    # runs from its top line down both sides
        v0 = first + (i + RNG.uniform(0.2, 0.8)) * 2 / max(1, runs)
        v0 += 0.12 if abs(v0 - first - 1) < 0.1 else 0.0
        left, right = (RNG.randint(1, sides // 2 - 1) for _ in range(2))
        force = [max(1 - j / left if j <= sides / 2 else 0.0, 1 - (sides - j) / right if j > sides / 2 else 0.0, 0.0) for j in range(sides)]
        round_.append(("u", v0, RNG.uniform(0.035, 0.075) * min(1.6, 24 / long), [min(1.0, k * 1.6) for k in force]))
    g.wall(x, mat, round_, (range(sides // 2 - tar, sides // 2 + tar), m["oil"]) if tar else None)
    for q, k in ((0, ends[0]), (-1, ends[1])):
        way_ = -1 if q == 0 else 1
        if k == "dome":                                                      # its middle, clear of the picture's dark foot: it looked like a hole
            mid = sum(g.rings[q], V((0, 0, 0))) / sides
            x.new().shift = (0.0, 0.0)
            x.face(g.rings[q], mat, [(off + (p - mid).dot(ex) / wide, 0.5 + (p - mid).dot(up) / wide) for p in g.rings[q]], 0.9, w * way_)
        elif k == "flange":
            x.turned(a if q == 0 else b, w * way_, [(-0.7, r * 0.98), (-0.7, r + 0.9), (-0.08, r + 0.9), (0.0, r + 0.7), (0.08, r + 0.9), (0.7, r + 0.9), (0.85, r + 0.7)], m["flange"], sides, (False, True), tones=[0.6, 1.2, 1.0, 0.4, 1.0, 1.25, 1.2])
            for i in range(10):
                t = math.tau * (i + 0.5) / 10
                x.rivet((a if q == 0 else b) + (up * math.cos(t) + ex * math.sin(t)) * (r + 0.42) + w * way_ * 0.85, w * way_, m["raw"], 0.36, 1.2)
    for t, k in ((0.0, ends[0]), (long, ends[1])):
        if k == "dome":
            e = 0.75 / r                                                     # its outer edge goes down onto the dome, or one sees through under it
            low = r * ((1 - 0.12 * e / 0.34 if e < 0.34 else 0.88 - 0.26 * (e - 0.34) / 0.18) - 0.03)
            x.turned(a + w * t, w, [(-0.75, r * 0.985 if t else low), (-0.7, r + 0.26), (0.7, r + 0.26), (0.75, low if t else r * 0.985)], m["flange"], sides, (False, False), tones=[0.6, 1.25, 1.25, 0.6])
            for i in range(12):
                q = math.tau * (i + 0.5) / 12
                o = up * math.cos(q) + ex * math.sin(q)
                x.rivet(a + w * t + o * (r + 0.2), o, m["raw"], 0.3, 1.1)
    for i in range(hoops):
        _hoop(x, m, a, w, long * (i + 1) / (hoops + 1), r, sides)
    if band:
        x.turned(a + w * long * 0.25, w, [(-0.9, r * 1.012 + 0.03), (0.9, r * 1.012 + 0.03)], m["accent"], sides, (False, False), tones=[1.0, 1.0])
    if hatch is not None:
        _manhole(x, m, Frame(a + w * long * hatch + up * r * 0.97, up, w), _clamp(r * 0.3, 1.1, 2.2), 0.7)
    for i in range(saddles):
        t = long * (0.5 if saddles == 1 else 0.16 + 0.68 * i / (saddles - 1))
        c = a + w * t
        arc_ = [c - up * r * math.cos(q) * 1.0 + ex * r * math.sin(q) for q in (0.95, 0.5, 0.0, -0.5, -0.95)]
        base = [c - up * (r + foot) + ex * r * 0.98 * k for k in (-1, 1)]
        x.loft([[p + w * z for p in arc_ + base] for z in (-0.75, 0.75)], m["frame"], side=[0.8, 0.8, 0.8, 0.8, 1.15, 0.8, 1.15])
        x.box(Frame(c - up * (r + foot) - up * 0.02, -up, w), r * 2.25, 2.6, 0.4, m["frame"], 0.0, tone=1.1)
    if stub:
        p, d = (a - w * r * 0.55, -w) if stub == "a" else (b + w * r * 0.55, w)
        x.turned(p, d, [(0, r * 0.3 + 0.2), (1.6, r * 0.24 + 0.2)], m["lead"], 8, tones=[0.8, 1.0])
        x.flange(p + d * 1.7, d, r * 0.24 + 0.2, m["flange"], 8, blind=True)
    return [x.done()]


# --- the hoist ------------------------------------------------------------------------------------------------------------------------------

def _sheave(x, m, at, axis, r, wide, sides=14, mat=None):
    """A grooved pulley, its web dark."""
    x.turned(at, axis, [(-wide * 0.3, r * 0.3), (-wide * 0.3, r * 0.74), (-wide / 2, r * 0.78), (-wide / 2, r), (0, r * 0.84), (wide / 2, r), (wide / 2, r * 0.78), (wide * 0.3, r * 0.74), (wide * 0.3, r * 0.3)], mat or m["iron"], sides, (True, True),
             tones=[1.0, 0.7, 1.2, 1.5, 0.45, 1.5, 1.2, 0.7, 1.0])


def crown(name, m, at, r=2.6, n=2, axis="+x", up="+y", foot=None, eye=True, base=True, mat=None):
    """The crown block: n thick pulleys of radius r between cast cheeks on a base plate; at the middle of its foot (the mast's head), axis the way the pulleys' pin
    runs, up the way it stands (a leaning mast's own direction). It covers a head 4 to 6 wide. eye: the heavy eye over it. hook() hangs from the rim of its
    pulleys: its a is at + up * (r * 1.25 + 1), and from there r + 0.5 towards the side it hangs on."""
    x, at, u, d, mat = Mould(name), V(at), _dir(up), _dir(axis), mat or m["iron"]
    d = (d - u * d.dot(u)).normalized()
    e = u.cross(d)
    foot = r * 1.25 + 0.4 if foot is None else foot
    wide = r * 0.5 + 0.25
    c = at + u * (foot + 0.6)
    total = n * wide + (n + 1) * 0.55
    q = r * 1.12
    shape = [(-q * 1.05, -foot), (q * 1.05, -foot), (q * 1.02, -foot * 0.45), (q * 0.92, q * 0.42), (q * 0.5, q * 0.92), (-q * 0.5, q * 0.92), (-q * 0.92, q * 0.42), (-q * 1.02, -foot * 0.45)]
    for z in (-total / 2 + 0.28, total / 2 - 0.28):
        x.loft([[c + e * p + u * v + d * (z + k * 0.3) for p, v in shape] for k in (-1, 1)], mat, points=[1.0, 1.0, 1.15, 1.25, 1.35, 1.35, 1.25, 1.15])
        o = d * (1 if z > 0 else -1)
        x.turned(c + d * z + o * 0.28, o, [(0, r * 0.42), (0.35, r * 0.42), (0.4, r * 0.24), (0.85, r * 0.24)], m["raw"], 8, (False, True), tones=[0.8, 1.1, 0.8, 1.1])
        for p, v in ((-0.86, -0.7), (0.86, -0.7), (-0.55, 0.62), (0.55, 0.62)):
            x.rivet(c + e * p * r + u * (v * (foot if v < 0 else r)) + d * z + o * 0.3, o, m["flange"], 0.36, 1.4)
    for i in range(n):
        _sheave(x, m, c + d * (-total / 2 + 0.55 + wide / 2 + (wide + 0.55) * i), d, r, wide, 14, m["frame"])
    if base:
        x.box(Frame(at, u, e), total + 1.6, r * 2.9, 0.6, m["frame"], 0.14, tone=1.05)
    if eye:                                                                  # the heavy eye, thick as an arm
        hw, y0 = r * 0.72, r * 0.86
        path = [c + e * hw * p + u * (y0 + v * r) for p, v in ((-1, -0.1), (-0.94, 0.42), (-0.5, 0.86), (0.5, 0.86), (0.94, 0.42), (1, -0.1))]
        rings = []
        for i, p in enumerate(path):
            s = (path[min(i + 1, 5)] - path[max(i - 1, 0)]).normalized().cross(d)
            rings.append([p + s * f * 0.42 * (0.8 + r * 0.1) + d * g * (total * 0.36) for f, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        x.loft(rings, mat, points=[1.0, 1.35, 1.35, 1.0])
        for k in (-1, 1):
            x.bar(c + e * hw * k + u * (y0 - 0.4) - d * (total / 2 + 0.14), c + e * hw * k + u * (y0 - 0.4) + d * (total / 2 + 0.14), 1.1, 1.0, mat, u, tones=[1.1, 1.1])
    return [x.done()]


def hook(name, m, a, b, size=1.0, lines=4, spread=None, axis="+x", band=True):
    """The cables down from a (between the crown block's pulleys) to the big hook block whose hook ends at b: lines cables (2 or 4), spread apart at a (default a
    pulley's width), the block with its pulley between two cheeks and a band in dull ochre, a swivel, a forged hook as thick as an arm. size 1: block and
    hook are 9 high; axis: the way the block's pin runs."""
    a, b, x, k = V(a), V(b), Mould(name), size
    u = (a - b).normalized()
    d = _dir(axis)
    d = (d - u * d.dot(u)).normalized()
    e = u.cross(d)
    r = 1.75 * k
    c = b + u * 6.9 * k                                                      # the block's pin
    bend = [(0.0, 4.4, 0.42), (0.0, 3.3, 0.5), (0.25, 2.7, 0.62), (1.15, 1.95, 0.72), (1.25, 0.85, 0.8), (0.35, 0.1, 0.82), (-0.85, 0.25, 0.7), (-1.5, 1.15, 0.5), (-1.55, 1.95, 0.26)]
    rings, _ = _sweep([b + e * p * k + u * (q + 0.55) * k for p, q, _ in bend], [q * k for _, _, q in bend], 7, d)
    x.loft(rings, m["iron"], tones=[1.0, 1.0, 1.0, 1.05, 1.15, 1.35, 1.35, 1.1, 1.3])
    x.bar(b + e * -1.5 * k + u * 2.3 * k, b + e * 0.2 * k + u * 3.3 * k, 0.34 * k, 0.42 * k, m["raw"], d, tones=[1.0, 1.0])       # its latch
    x.turned(b + u * 4.6 * k, u, [(0, 0.62 * k), (0.2 * k, 0.95 * k), (0.9 * k, 0.95 * k), (1.1 * k, 0.55 * k)], m["raw"], 8, tones=[0.7, 1.05, 1.15, 1.0])
    shape = [(-0.55, -1.5), (0.55, -1.5), (1.02, -0.6), (1.05, 0.5), (0.62, 1.3), (-0.62, 1.3), (-1.05, 0.5), (-1.02, -0.6)]
    for s in (-1, 1):
        x.loft([[c + e * p * r * 1.12 + u * q * r + d * s * (0.62 + w) * k for p, q in shape] for w in (0.0, 0.55)], m["iron"], points=[1.0, 1.0, 1.2, 1.2, 1.3, 1.3, 1.2, 1.2])
        if band:
            x.new().face([c + e * p * r * 1.13 + u * q * r + d * s * (1.17 * k + 0.06) for p, q in ((-1.0, -0.42), (1.0, -0.42), (1.0, 0.42), (-1.0, 0.42))], m["accent"], None, [0.9, 1.1, 1.0, 0.85], d * s)
        x.turned(c + d * s * 1.15 * k, d * s, [(0, 0.62 * k), (0.4 * k, 0.55 * k), (0.42 * k, 0.32 * k), (0.75 * k, 0.32 * k)], m["raw"], 7, (False, True), tones=[0.8, 1.15, 0.9, 1.15])
        for p in (-0.5, 0.5):
            x.rivet(c + e * p * r - u * 1.05 * r + d * s * 1.17 * k, d * s, m["flange"], 0.3 * k, 1.35)
    _sheave(x, m, c, d, r * 1.02, 1.0 * k, 12, m["frame"])
    spread = 1.0 * k if spread is None else spread
    for i in range(lines):                                                   # the cables
        s, q = (1 if i % 2 else -1), (0.0 if lines < 3 else (0.24 if i < 2 else -0.24) * k)
        top, low = a + e * s * spread + d * q * 1.8, c + e * s * r * 0.88 + d * q
        x.turned(low, top - low, [(0, 0.17), ((top - low).length, 0.17)], m["cable"], 5, (False, False), tones=[1.0, 1.1])
    return [x.done()]


# --- people's places ------------------------------------------------------------------------------------------------------------------------

def case(name, m, a, b, ra=1.2, rb=1.5, wide=0.8, mat=None):
    """The closed sheet case of a chain between two shafts that lie across, from a (its end's radius ra) to b (rb): two halves on a seam, a collar on
    each side of both ends."""
    x, mat = Mould(name), mat or m["iron"]
    a, b, X = V(a), V(b), V((1, 0, 0))
    d = (b - a).normalized()
    n = X.cross(d).normalized()
    lean = math.asin((ra - rb) / (b - a).length)

    def outline(w, g, steps=6):
        ends = []
        for c, r, way in ((a, ra + g, -1), (b, rb + g, 1)):                   # round each end from one of the two common tangents to the other
            half = math.pi / 2 - way * lean
            ends += [c + X * w + (d * way * math.cos(t) + n * way * math.sin(t)) * r for t in (-half + 2 * half * i / steps for i in range(steps + 1))]
        return ends
    w = wide / 2
    x.loft([outline(t, g) for t, g in ((-w, -0.12), (-w + 0.1, 0), (-0.06, 0), (-0.06, 0.16), (0.06, 0.16), (0.06, 0), (w - 0.1, 0), (w, -0.12))], mat, tones=[1.15, 1.0, 0.85, 1.2, 1.2, 0.85, 1.0, 1.15])
    spots = outline(0, -0.3, 2)
    for s in (-1, 1):
        for c, r in ((a, ra), (b, rb)):
            x.turned(c + X * s * w, X * s, [(-0.05, r * 0.52), (0.07, r * 0.52), (0.1, r * 0.46)], m["raw"], 9, (False, True), tones=[0.7, 1.1, 1.3])
        for p in spots + [(spots[2] + spots[3]) / 2, (spots[5] + spots[0]) / 2]:
            x.rivet(p + X * s * w, X * s, m["raw"], 0.17, 1.3)
    return [x.done()]


def seat(name, m, at, floor=None, width=5.6, back=True, height=7.0, facing=(0, 0, 1), mat=None):
    """The driller's seat for the rider whose seat's point (the vehicle's file) is at: two bent pipes, a sheet between them, hide cushions strapped on, the
    cushion's top 4.5 over the point. floor: the height its feet stand on (default the seat's point; up to 3 over it, for the low poses)."""
    at, fwd, x, mat = V(at), _dir(facing), Mould(name), mat or m["lead"]
    f, up, base = Frame(at, fwd), V((0, 1, 0)), 0.0 if floor is None else floor - at.y
    hw, tall = width / 2 - 0.2, 4.2 + height
    for s in (-1, 1):
        path = [f.p(s * hw, 3.2, 4.5), f.p(s * hw, 3.2, -1.0), f.p(s * hw, tall, -1.0 - 0.09 * (tall - 3.2))] if back else [f.p(s * hw, 3.2, 4.5), f.p(s * hw, 3.2, -1.0)]
        if 3.2 - base > 0.6:
            path = [f.p(s * hw, base, 4.5)] + path
            x.pipe([f.p(s * hw, base, -0.6), f.p(s * hw, 3.2, -0.6)], 0.34, mat, 6, tones=[0.8, 1.0])
            for w in (4.5, -0.6):
                x.box(Frame(f.p(s * hw, base, w), up, fwd), 1.5, 1.5, 0.28, m["frame"], 0.0, tone=1.1)
        x.pipe(path, 0.36, mat, 6, 1.0, 2, tones=[1.0, 1.15])
    pan = Frame(f.p(0, 3.2, 1.9), up, fwd)
    x.box(pan, width - 0.2, 5.6, 0.5, m["frame"], 0.12, (True, True))
    x.rect(pan, width - 1.0, 5.2, [(0.4, 0), (1.0, 0.1), (1.3, -0.35)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2], caps_tone=(1, 1.1))
    for w in (-1.3, 1.5):
        x.box(pan, width - 0.7, 0.55, 1.05, m["leather"], 0.0, (False, True), z=0.32, v=w, tone=0.9)
    if back:
        lean = math.atan(0.09)
        u, out = up * math.cos(lean) - fwd * math.sin(lean), fwd * math.cos(lean) + up * math.sin(lean)
        n = 2 if height > 4.5 else 1
        each = (height - 1.6) / n
        for i in range(n):
            c = f.p(0, 5.2, -1.0 - 0.09 * 2.0) + u * (each * (i + 0.5) + 0.12)
            x.box(Frame(c - out * 0.42, out, u), width - 0.3, each * 0.55, 0.3, m["frame"], 0.0, (True, True))
            x.rect(Frame(c - out * 0.14, out, u), width - 0.9, each - 0.25, [(0, 0), (0.42, 0.08), (0.68, -0.3)], m["hide"], 0.6, 1, (True, True), tones=[0.6, 1.05, 1.15])
    return [x.done()]


def helm(name, m, seat, dash_z, radius=2.0):
    """The driver's wheel is a valve wheel: where the driving poses hold it, for the driver whose seat's point is seat, on a pipe from the dash at dash_z."""
    from build_poses import wheel
    hub, normal, _ = wheel(tuple(seat), radius)
    hub, normal, x = V(hub), V(normal), Mould(name)
    reach = (dash_z - hub.z) / -normal.z
    x.pipe([hub - normal * (reach - 0.1), hub - normal * 0.3], 0.4, m["lead"], 6, tones=[0.85, 1.0])   # its end inside the foot plate
    x.turned(hub - normal * reach, normal, [(0, 0.95), (0.35, 0.95), (0.4, 0.5)], m["frame"], 7, tones=[0.8, 1.2, 1.1])
    _handwheel(x, m, hub - normal * 0.12, normal, radius - 0.1, 0.27, 0.12)
    return [x.done()]


def lever(name, m, at, lean=(0.0, 5.0, 1.0)):
    """A brake lever: a flat bar out of its quadrant at at, a ring of ochre at its hand, lean from its foot."""
    x, a, l = Mould(name), V(at), V(lean)
    x.box(Frame(a, l, (0, 0, 1)), 0.9, 2.0, 0.5, m["iron"], 0.12, (True, True))
    x.pipe([a, a + l], 0.19, m["raw"], 5)
    x.turned(a + l * 0.86, l, [(0, 0.3), (0.05, 0.36), (l.length * 0.16, 0.36), (l.length * 0.17, 0.2)], m["accent"], 6)
    return [x.done()]


def lamp(name, m, at, along="+z", mount=None, size=1.0, mat=None):
    """The lamp: a cast pot with thick glass behind a cage of bars; at is the middle of its light. mount: a game point its arm runs back to; None: a short foot
    below it; "none": nothing."""
    f, x, r = Frame(at, along), Mould(name), 1.25 * size
    x.turned(f.at, f.out, [(-r * 1.9, r * 0.34), (-r * 1.8, r * 0.7), (-r * 1.0, r * 0.95), (-r * 0.15, r), (-r * 0.1, r * 1.3), (r * 0.22, r * 1.3), (r * 0.3, r * 1.12), (r * 0.02, r * 0.95)], mat or m["iron"], 10, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.05, 0.9, 1.1, 1.35, 1.3, 0.5], caps_mat=(None, m["lamp"]))
    for i in range(3):
        u = r * 0.72 * (i - 1)
        v = math.sqrt(max(0.1, (r * 1.1) ** 2 - u * u))
        x.loft([[p + f.across * a * 0.12 * size + n_ * b * 0.12 * size for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p, n_ in ((f.p(u, -v, r * 0.2), -f.up), (f.p(u, -v * 0.62, r * 0.78), f.out), (f.p(u, v * 0.62, r * 0.78), f.out), (f.p(u, v, r * 0.2), f.up))], m["frame"], (False, False), tones=[1.0, 1.3, 1.3, 1.0])
    if mount is None:
        x.turned(f.p(0, -r * 2.0, -r * 0.7), f.up, [(0, r * 0.75), (0.3, r * 0.75), (0.36, r * 0.36), (r * 1.1, r * 0.36)], m["frame"], 7, tones=[0.8, 1.1, 0.9, 0.9])
    elif not isinstance(mount, str):
        x.pipe([V(mount), f.p(0, 0, -r * 1.8)], 0.34 * size + 0.1, m["frame"], 6)
    return [x.done()]


# --- sheet, floor, hut ----------------------------------------------------------------------------------------------------------------------

def _corrugated(x, f, w, h, mat, top=None, low=None, pitch=1.5, deep=0.32, thick=0.13, ragged=0.0, tone=1.0):
    """A corrugated sheet on a frame, its ridges along the frame's up, thick at its edges. top, low: functions of the place across for its upper and lower edge."""
    n = max(2, round(w / pitch) * 2)
    us, k, shade = [-w / 2 + w * i / n for i in range(n + 1)], 1 / mat["tile"], tone * _off(0.08)
    lo = [(low(u) if low else -h / 2) + RNG.uniform(0, ragged) for u in us]
    hi = [(top(u) if top else h / 2) - RNG.uniform(0, ragged * 0.5) for u in us]
    pt = lambda i, v, e: f.p(us[i], v, (deep if i % 2 else 0.0) + e)
    x.new()
    x.shift = (x.shift[0], max(hi) * k + 0.05 + RNG.random() * max(0.0, 0.9 - (max(hi) - min(lo)) * k))      # clear of the picture's foot, it has a yellow line
    for i in range(n):
        uv = [(us[a] * k, -v * k) for a, v in ((i, lo[i]), (i + 1, lo[i + 1]), (i + 1, hi[i + 1]), (i, hi[i]))]
        for e, out, crest in ((thick, 1, 1), (0.0, -1, 0)):
            ts = [shade * (1.16 if a % 2 == crest else 0.7) * (0.88 if j < 2 else 1.0) for j, a in enumerate((i, i + 1, i + 1, i))]
            x.face([pt(i, lo[i], e), pt(i + 1, lo[i + 1], e), pt(i + 1, hi[i + 1], e), pt(i, hi[i], e)], mat, uv, ts, f.out * out)
        for v, way in ((lo, -1), (hi, 1)):
            x.face([pt(i, v[i], 0), pt(i + 1, v[i + 1], 0), pt(i + 1, v[i + 1], thick), pt(i, v[i], thick)], mat, None, 1.35 * shade, f.up * way)
    for i, way in ((0, -1), (n, 1)):
        x.face([pt(i, lo[i], 0), pt(i, hi[i], 0), pt(i, hi[i], thick), pt(i, lo[i], thick)], mat, None, 1.3 * shade, f.across * way)


def panel(name, m, frame, w=PITCH, h=8.0, kind="sheet", mat=None, ragged=0.35):
    """A single wall of sheet on a frame (the middle of its back): "sheet" (corrugated, its ridges upright, bolted to two flat bars behind it), "plate" (a flat
    plate with a bar round its edge), "patched" (a sheet with a second one over a corner)."""
    x, f, mat = Mould(name), frame, mat or m["sheet" if kind != "plate" else "frame"]
    if kind == "plate":
        x.box(f, w, h, 0.4, mat, 0.1, (True, True))
        for u, v, a, b in ((0, h / 2 - 0.3, w, 0.6), (0, -h / 2 + 0.3, w, 0.6), (w / 2 - 0.3, 0, 0.6, h - 1.2), (-w / 2 + 0.3, 0, 0.6, h - 1.2)):
            x.box(f, a, b, 0.24, mat, 0.0, (False, True), z=0.4, u=u, v=v, tone=1.15)
        return [x.done()]
    _corrugated(x, f, w, h, mat, ragged=ragged)
    for v in (-h * 0.3, h * 0.3):
        x.box(f, w - 0.3, 0.9, 0.3, m["frame"], 0.0, (True, False), z=-0.3, v=v)
        for u in (-w * 0.36, 0, w * 0.36):
            x.rivet(f.p(u, v, 0.42), f.out, m["raw"], 0.3, 1.1)
    if kind == "patched":
        _corrugated(x, f.moved(w * 0.18, -h * 0.16, 0.4), w * 0.52, h * 0.5, m["other"], tone=0.9)
        for u, v in ((-0.03, 0.02), (0.38, 0.02), (0.38, -0.34)):
            x.rivet(f.p(u * w, v * h, 0.86), f.out, m["raw"], 0.32, 1.1)
    return [x.done()]


def grating(name, m, x0, x1, z0, z1, y, along="z", pitch=1.35, under=True, frame=True, mat=None):
    """A floor to stand on, its top at y, its frame's foot 1.0 below: thick bars along z or x in a frame of angle iron, a dark sheet below them (under=False: one
    sees through)."""
    x, mat, up = Mould(name), mat or m["deck"], V((0, 1, 0))
    p = (lambda a, h, b: V((a, h, b))) if along == "z" else (lambda a, h, b: V((b, h, a)))
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == "z" else (z0, z1, x0, x1)
    e = 0.5 if frame else 0.0
    n = max(1, round((a1 - a0 - 2 * e) / pitch))
    for i in range(n):                                                       # the bars, open below
        a = a0 + e + (a1 - a0 - 2 * e) * (i + 0.5) / n
        x.loft([[p(a - 0.24, y - 0.62, b), p(a - 0.24, y - 0.04, b), p(a + 0.24, y - 0.04, b), p(a + 0.24, y - 0.62, b)] for b in (b0 + e * 0.6, b1 - e * 0.6)], mat, (False, False), points=[0.55, 1.45, 1.45, 0.55], skip=(3,), shade=_off(0.12))
    ties = max(1, round((b1 - b0) / 5))
    for i in range(ties):
        b = b0 + (b1 - b0) * (i + 0.5) / ties
        x.loft([[p(a, y - 0.5, b - 0.3), p(a, y - 0.2, b - 0.3), p(a, y - 0.2, b + 0.3), p(a, y - 0.5, b + 0.3)] for a in (a0 + e * 0.6, a1 - e * 0.6)], mat, (False, False), side=[0.8, 1.1, 0.8, 0.6], skip=(3,))
    if frame:
        for q in (0, 1):
            a, s = (a0, 1) if q == 0 else (a1, -1)
            x.loft([[p(a, y - 1.0, b), p(a, y + 0.06, b), p(a + s * 0.62, y + 0.06, b), p(a + s * 0.62, y - 1.0, b)] for b in (b0, b1)], m["frame"], points=[0.9, 1.5, 1.35, 0.7])
            b, s = (b0, 1) if q == 0 else (b1, -1)
            x.loft([[p(a, y - 1.0, b), p(a, y + 0.03, b), p(a, y + 0.03, b + s * 0.62), p(a, y - 1.0, b + s * 0.62)] for a in (a0 + 0.62, a1 - 0.62)], m["frame"], (False, False), points=[0.9, 1.5, 1.35, 0.7])
    if under:
        for h, way, t in ((y - 0.8, 1, 0.7), (y - 0.86, -1, 0.8)):
            x.new().face([p(a, h, b) for a, b in ((a0 + 0.1, b0 + 0.1), (a1 - 0.1, b0 + 0.1), (a1 - 0.1, b1 - 0.1), (a0 + 0.1, b1 - 0.1))], m["hole"], None, t, up * way)
    return [x.done()]


def deck(name, m, x0, x1, z0, z1, y, mat=None, beams="S", skip=(), other=()):
    """A floor whose top is at y: gratings at the pitch on angle irons (beams: their size, None for none). skip, other: (column, row) left out or closed with a plate.
    What it lies on ends 1.0 below y."""
    parts = []
    nx, nz = max(1, round((x1 - x0) / PITCH)), max(1, round((z1 - z0) / PITCH))
    wx, wz, x = (x1 - x0) / nx, (z1 - z0) / nz, Mould(f"{name}_plates")
    for i in range(nx):
        for k in range(nz):
            a, b = x0 + wx * i, z0 + wz * k
            if (i, k) in skip:
                continue
            if (i, k) in other:
                f = Frame((a + wx / 2, y - 0.5, b + wz / 2), "+y")
                x.box(f, wx - 0.1, wz - 0.1, 0.55, m["frame"], 0.1, (True, True))
                for u in (-1, 1):
                    for v in (-1, 1):
                        x.rivet(f.p(u * (wx / 2 - 0.8), v * (wz / 2 - 0.8), 0.55), (0, 1, 0), m["frame"], 0.32, 1.7)
            else:
                parts += grating(f"{name}{i}{k}", m, a + 0.05, a + wx - 0.05, b + 0.05, b + wz - 0.05, y, mat=mat)
    if x.faces:
        parts.append(x.done())
    if beams:
        s = _size(beams)
        for k in range(nz + 1):
            z = min(max(z0 + wz * k, z0 + s * 0.5), z1 - s * 0.5)
            parts += strut(f"{name}_beam{k}", m, (x0, y - 1.06 - s * 0.36, z), (x1, y - 1.06 - s * 0.36, z), s, ("+y", "+z" if k else "-z"), ends=False)
    return parts


def hut(name, m, x0, x1, y0, y1, z0, z1, eye=None, doors="+x", back="closed", slope=2.4, over=1.2, flap=32.0, floor=True, roof=None, patch=True, mat=None):
    """The driller's hut, a list of parts: thick corrugated sheet on angle iron, floor at y0, a lean-to roof from y1 (over the front, z1) down to y1 - slope at
    the back, a long low slit at eye (default 13.4 over the floor) under a flap propped open (flap: its angle over the level, None: no flap). doors: the
    sides without a wall, to climb in ("+x", "-x", "both", ""); back: "closed", "half" (breast-high) or "open". Give y1 17 over the seat's point or more."""
    mat, parts = mat or m["sheet"], []
    x = Mould(f"{name}_frame")
    eye = min(y0 + 13.4, y1 - 2.4) if eye is None else eye
    s, th, c, w, d = 1.15, 0.36, (x0 + x1) / 2, x1 - x0, z1 - z0
    line = lambda z: y1 - slope * (z1 - z) / d                                # the roof's underside
    for px, ox in ((x0, V((-1, 0, 0))), (x1, V((1, 0, 0)))):
        for pz, oz in ((z0, V((0, 0, -1))), (z1, V((0, 0, 1)))):
            _angle(x, (px, y0, pz), (px, line(pz), pz), ox, oz, s, th, m["frame"], (0.5,))
        x.bar((px - math.copysign(0.3, px - c), line(z0) - 0.45, z0 + 0.4), (px - math.copysign(0.3, px - c), line(z1) - 0.45, z1 - 0.4), 0.45, 0.9, m["frame"], tones=[1.1, 1.1])
        x.bar((px - math.copysign(0.3, px - c), y0 + 0.48, z0 + 0.4), (px - math.copysign(0.3, px - c), y0 + 0.48, z1 - 0.4), 0.5, 0.8, m["frame"], tones=[1.0, 1.0])
        for z, k in ((z0, 1), (z1, -1)):                                     # gussets under the roof
            o = V((math.copysign(1, px - c), 0, 0))
            _gusset(x, V((px, line(z), z)) + o * 0.02, V((0, 0, k)), V((0, 1, 0)), o, s * 1.5, 1.9, 0.0, 0.3, m["frame"], 2)
    for z in (z0 + 0.3, z1 - 0.3):
        for y in (y0 + 0.4, line(z) - 0.45):
            x.bar((x0 + 0.5, y, z), (x1 - 0.5, y, z), 0.5, 0.9, m["frame"], tones=[1.05, 1.05])
    low, high = eye - 1.25, eye + 1.15
    for y, t in ((low - 0.1, 0.75), (high + 0.1, 0.75)):                      # the slit's bars
        x.bar((x0 + 0.4, y, z1 + 0.12), (x1 - 0.4, y, z1 + 0.12), t, 0.6, m["frame"], tones=[1.35, 1.35])
    parts.append(x.done())
    x = Mould(f"{name}_walls")
    f = Frame((c, 0, z1 - 0.12), "+z")
    _corrugated(x, f, w - 0.7, 0, mat, lambda u: low, lambda u: y0 + 0.2)
    _corrugated(x, f, w - 0.7, 0, mat, lambda u: y1 - 0.15, lambda u: high)
    if back != "open":
        f = Frame((c, 0, z0 + 0.12), "-z")
        _corrugated(x, f, w - 0.7, 0, mat, lambda u: line(z0) - 0.1 if back == "closed" else y0 + 9.0, lambda u: y0 + 0.2, tone=0.95)
        if back == "half":
            x.bar((x0 + 0.4, y0 + 9.0, z0 - 0.1), (x1 - 0.4, y0 + 9.0, z0 - 0.1), 0.8, 0.6, m["frame"], tones=[1.4, 1.4])
    for way, px, k in (("+x", x1 - 0.12, 1), ("-x", x0 + 0.12, -1)):
        if doors in (way, "both"):
            x.box(Frame((px, y0 + 0.1, (z0 + z1) / 2), (k, 0, 0)), d * 0.5, 0.35, 1.5, m["frame"], 0.0, tone=1.2)          # a step before the open side
            continue
        f = Frame((px, 0, (z0 + z1) / 2), way)
        _corrugated(x, f, d - 0.7, 0, mat, lambda u, f=f: line(f.p(u, 0).z) - 0.1, lambda u: y0 + 0.2, tone=1.0)
        x.bar(f.p(-d / 2 + 0.4, eye - 5.4, 0.5), f.p(d / 2 - 0.4, eye - 5.4, 0.5), 0.8, 0.3, m["frame"], tones=[1.25, 1.25])
        for u in (-0.34, 0, 0.34):
            x.rivet(f.p(u * d, eye - 5.4, 0.65), f.out, m["raw"], 0.3, 1.1)
    if flap is not None:                                                     # a plate on hinges, two rods hold it up
        a = math.radians(flap)
        o = V((0, math.sin(a), math.cos(a)))
        hinge, long = V((c, high + 0.25, z1 + 0.5)), 3.0
        g = Frame(hinge + o * long / 2, V((0, math.cos(a), -math.sin(a))), o)
        x.box(g, w - 1.8, long, 0.34, m["frame"], 0.1, (True, True), z=-0.17, tone=1.1)
        x.box(g, w - 1.8, 0.5, 0.2, m["frame"], 0.0, (False, True), z=0.17, v=long / 2 - 0.25, tone=1.15)
        for u in (-0.36, 0.36):
            x.pipe([hinge + o * (long - 0.4) + V((u * w, -0.2, 0)), V((c + u * w, low + 0.1, z1 + 0.35))], 0.2, m["frame"], 5, tones=[1.2, 1.2])
            x.turned(hinge + V((u * w - 0.8, 0.02, -0.1)), "+x", [(0, 0.32), (1.6, 0.32)], m["frame"], 6, tones=[1.2, 1.2])
    parts.append(x.done())
    x = Mould(f"{name}_roof")
    n = V((0, 1, -slope / d)).normalized()
    along = V((0, slope / d, 1)).normalized()
    f = Frame(V((c, line((z0 + z1) / 2) + 0.12, (z0 + z1) / 2)), n, along)
    long = math.hypot(d, slope) + 2 * over
    _corrugated(x, f, w + 2 * over, long, roof or mat, ragged=0.35, tone=1.0)
    for v in (-0.3, 0.32):
        x.box(f, w + 2 * over - 0.6, 0.8, 0.3, m["frame"], 0.0, (False, True), z=0.46, v=v * long, tone=1.1)
        for u in (-0.4, -0.05, 0.36):
            x.rivet(f.p(u * w, v * long, 0.76), n, m["raw"], 0.32, 1.2)
    if patch:                                                                # a sheet from another hut over a leak
        g = Frame(f.p(-w * 0.2, long * 0.02, 0.5), n, along + V((0.12, 0, 0)))
        x.box(g, w * 0.36, long * 0.44, 0.16, m["other"], 0.0, (False, True), tone=0.8)
        for u, v in ((-0.15, -0.18), (0.15, -0.18), (0.15, 0.18), (-0.15, 0.18)):
            x.rivet(g.p(u * w, v * long, 0.16), n, m["raw"], 0.3, 1.1)
    parts.append(x.done())
    if floor:
        parts += grating(f"{name}_floor", m, x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y0 + 0.3, frame=False)
    return parts


def ladder(name, m, a, b, width=4.6, hoops=0, out=None, step=2.7):
    """A ladder from a (its foot) to b: two flat stringers, round rungs. hoops: how many hoops round the climber's back, with two straps along them. out: the way
    the climber's back looks (default +z)."""
    a, b, x = V(a), V(b), Mould(name)
    d, long = (b - a).normalized(), (b - a).length
    o = _dir(out or "+z")
    o = (o - d * o.dot(d)).normalized()
    u = d.cross(o)
    for k in (-1, 1):
        x.loft([[p + u * k * (width / 2 + q * 0.16) + o * r * 0.42 for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)], m["frame"], points=[0.8, 1.0, 1.5, 1.4])
    n = max(1, round(long / step))
    for i in range(n):
        x.turned(a + d * long * (i + 0.5) / n - u * width / 2, u, [(0, 0.24), (width, 0.24)], m["frame"], 5, (False, False), tones=[1.35, 1.35])
    if hoops:
        spots = [long * (0.32 + 0.66 * i / max(1, hoops - 1)) for i in range(hoops)]
        arc = lambda t, q, e: a + d * (t + e) + u * math.cos(q) * width * (0.5 + 0.14 * math.sin(q)) * 1.02 + o * math.sin(q) * 4.6
        turns = [math.pi * i / 6 for i in range(7)]
        for t in spots:
            x.loft([[arc(t, q, -0.3), arc(t, q, 0.3), arc(t, q, 0.3) * 1.0 + (u * math.cos(q) + o * math.sin(q)) * 0.2, arc(t, q, -0.3) + (u * math.cos(q) + o * math.sin(q)) * 0.2] for q in turns], m["frame"], side=[0.8, 1.2, 1.3, 0.8])
        for q in (math.pi / 3, 2 * math.pi / 3):
            c = u * math.cos(q) + o * math.sin(q)
            x.bar(arc(spots[0], q, -0.3) - c * 0.12, arc(spots[-1], q, 0.3) - c * 0.12, 0.6, 0.2, m["frame"], c, tones=[1.2, 1.2])
    return [x.done()]


def rail(name, m, points, height=7.0, spacing=8.0, mid=True):
    """A handrail of pipe along game points (their feet): stout posts in sockets, a rail as thick as a wrist, a second one half-way."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            x.turned(a.lerp(b, i / n), up, [(0, 0.62), (0.9, 0.62), (0.95, 0.36), (height, 0.36)], m["frame"], 6, tones=[0.8, 1.3, 0.95, 1.2])
        for t in ((0.52, 1.0) if mid else (1.0,)):
            x.pipe([a + up * height * t, a.lerp(b, 0.5) + up * (height * t - RNG.uniform(0, 0.3)), b + up * height * t], 0.4 if t == 1.0 else 0.3, m["frame"], 6, 1.0, 1, (True, True), tones=[1.25, 1.25])
    return [x.done()]


# --- the machines ---------------------------------------------------------------------------------------------------------------------------

def hoist(name, m, at, width=8.0, r=2.0, axis="+x", brake=True, chain=True):
    """The cable drum: at is the middle of its foot, axis the way it lies, width between its cheeks, r its cable's radius. A brake band with a lever of dull ochre at
    its left end, a chain from a pinion at its right one. Its cable comes off at the top: at + up * (3.1 r + 0.6)."""
    x, at, up, w = Mould(name), V(at), V((0, 1, 0)), _dir(axis)
    e = up.cross(w).normalized()
    R = r * 1.75
    c = at + up * (R + 0.75)
    ridges = max(3, round(width / 1.15))
    prof = [(-width / 2, r * 0.94)]
    for i in range(ridges):
        t = -width / 2 + width * (i + 0.5) / ridges
        prof += [(t - width / ridges * 0.32, r * 1.05), (t + width / ridges * 0.32, r * 1.05), (t + width / ridges * 0.5, r * 0.93)]
    x.turned(c, w, prof, m["cable"], 10, (False, False), tones=[0.6] + [1.25, 1.25, 0.6] * ridges)
    for k in (-1, 1):
        x.turned(c + w * k * (width / 2 + 0.3), w * k, [(-0.3, R * 0.9), (-0.3, R), (0.3, R), (0.42, R * 0.86), (0.2, R * 0.8), (0.2, r * 0.6), (1.3, r * 0.5)], m["iron"], 14, (True, True), tones=[0.8, 1.35, 1.4, 1.2, 0.7, 0.9, 1.2])
        p = at + w * k * (width / 2 + 1.7)
        x.loft([[p + e * a * r + up * b + w * k * q for a, b in ((-1.5, 0), (1.5, 0), (0.62, R + 0.9), (0.4, R + 1.6), (-0.4, R + 1.6), (-0.62, R + 0.9))] for q in (-0.3, 0.3)], m["frame"], points=[1.0, 1.0, 1.2, 1.4, 1.4, 1.2])
        x.turned(c + w * k * (width / 2 + 1.9), w * k, [(0, r * 0.5), (0.5, r * 0.5), (0.6, r * 0.3), (0.95, r * 0.3)], m["raw"], 7, (False, True), tones=[0.8, 1.2, 0.9, 1.2])
        x.box(Frame(p - up * 0.02, up, e), 1.7, r * 3.6, 0.45, m["frame"], 0.0, tone=1.15)
    if brake:
        k = c - w * (width / 2 - 0.55)
        x.turned(k, w, [(-0.6, R * 0.84), (-0.6, R * 0.98), (0.6, R * 0.98), (0.6, R * 0.84), (-0.6, R * 0.84)], m["lead"], 14, (False, False), tones=[0.7, 1.2, 1.2, 0.7, 0.7])
        x.box(Frame(k + e * R * 0.9, e, w), 1.4, 1.6, 0.8, m["raw"], 0.0, tone=1.0)
        foot = k + e * (R * 0.98 + 0.6)
        x.bar(foot - up * 0.4, foot + up * (R + 2.4) + e * 1.5, 0.42, 0.7, m["frame"], w, tones=[1.0, 1.3])
        x.bar(foot + up * (R + 1.5) + e * 1.27, foot + up * (R + 3.5) + e * 1.78, 0.6, 0.8, m["accent"], w, tones=[1.0, 1.1])
    if chain:
        q = width / 2 + 0.95
        big, small, r1, r2 = c + w * q, c + w * q - e * R * 1.75 - up * R * 0.35, R * 0.74, R * 0.32
        d = (small - big).normalized()
        side = w.cross(d)
        for p, rr in ((big, r1), (small, r2)):
            x.turned(p, w, [(-0.22, rr * 0.92), (-0.22, rr), (0.22, rr), (0.22, rr * 0.92)], m["raw"], 12, tones=[0.8, 1.0, 1.0, 0.8])
        for s in (-1, 1):
            a, b = big + side * s * (r1 + 0.12) + d * (r1 - r2) * 0.3, small + side * s * (r2 + 0.12) + d * (r1 - r2) * 0.1
            n = max(4, round((b - a).length / 0.75))
            for i in range(n):
                x.bar(a.lerp(b, (i + (0.05 if i % 2 else -0.2)) / n), a.lerp(b, (i + (0.95 if i % 2 else 1.2)) / n), *((0.62, 0.32) if i % 2 else (0.36, 0.2)), m["iron"], side, tones=[1.3, 1.3])
        x.turned(small - w * 0.2, w, [(0, 0.45), (1.6, 0.45)], m["raw"], 6)
        x.box(Frame(at - e * R * 1.75 + w * (width / 2 + 1.7), up, e), 1.0, 1.4, small.y - at.y + 0.6, m["frame"], 0.1, tone=1.0)
    x.oil.append((at, R * 2))
    return [x.done()]


def beam(name, m, at, length=28.0, height=16.0, tilt=10.0, facing="+z", crank=True, rod=True, size=None, mat=None):
    """THE WALKING BEAM of a pump: a thick girder rocking on a lattice post, the curved head at its facing end with its two cables and the polished rod, at the other
    two long arms down to the cranks with their counterweights on a cast gear case. at: the middle under the post, length over all, height of the
    pin, tilt: degrees its head is up."""
    at, up, fwd, mat = V(at), V((0, 1, 0)), _dir(facing), mat or m["frame"]
    side, a = up.cross(fwd), math.radians(tilt)
    pin = at + up * height
    k = length / 28 if size is None else size
    parts = mast(f"{name}_post", m, at, pin - up * 1.7 * k, height * 0.44, 3.4 * k, None, None, fwd, bent=False, patch=False)
    x = Mould(name)
    d, n = fwd * math.cos(a) + up * math.sin(a), up * math.cos(a) - fwd * math.sin(a)
    q = lambda t, v, u: pin + d * t + n * v + side * u
    x.box(Frame(pin - up * 1.8 * k, up, fwd), 3.8 * k, 3.6 * k, 0.6 * k, mat, 0.12, tone=1.1)       # the saddle
    for s in (-1, 1):
        x.loft([[pin + side * s * (1.5 + e) * k + fwd * u * k + up * v * k for u, v in ((-1.5, -1.3), (1.5, -1.3), (0.8, 0.7), (-0.8, 0.7))] for e in (0.0, 0.5)], m["iron"], points=[1, 1, 1.3, 1.3])
    x.turned(pin - side * 2.7 * k, side, [(0, 0.55 * k), (0.2, 0.75 * k), (5.2 * k, 0.75 * k), (5.4 * k, 0.55 * k)], m["raw"], 8, tones=[1.0, 1.2, 1.2, 1.0])
    R = length * 0.52
    for t0, t1, h0, h1 in ((-length * 0.44, 0, 1.7 * k, 3.1 * k), (0, R - 2.4 * k, 3.1 * k, 1.9 * k)):
        rings = []
        for t, h in ((t0, h0), (t1, h1)):
            w, f, b, v0 = 0.95 * k, 0.42 * k, 0.26 * k, 0.55 * k
            rings.append([q(t, v0 + v, u) for u, v in ((-w, -h / 2), (w, -h / 2), (w, -h / 2 + f), (b, -h / 2 + f), (b, h / 2 - f), (w, h / 2 - f), (w, h / 2), (-w, h / 2), (-w, h / 2 - f), (-b, h / 2 - f), (-b, -h / 2 + f), (-w, -h / 2 + f))])
        x.loft(rings, mat, points=[1.1, 1.1, 1.2, 0.7, 0.7, 1.2, 1.5, 1.5, 1.2, 0.7, 0.7, 1.2])
    for t in (-length * 0.22, length * 0.24):                                # stiffeners
        x.box(Frame(q(t, 0.55 * k, 0) - d * 0.15, d, n), 1.8 * k, 1.9 * k, 0.3, mat, 0.0, tone=1.1)
    lo, hi, steps = -0.46, 0.27, 7                                           # the head: an arc round the pin
    arc = [lo + (hi - lo) * i / (steps - 1) for i in range(steps)]
    out_ = [(R * math.cos(t), R * math.sin(t)) for t in arc]
    shape = out_ + [(R - 2.3 * k, R * math.sin(hi) * 0.86), (R - 4.4 * k, 1.5 * k), (R - 4.4 * k, -0.4 * k), (R - 2.2 * k, R * math.sin(lo) * 0.86)]
    x.loft([[q(t, v, u * k) for t, v in shape] for u in (-0.62, 0.62)], m["iron"], points=[1.2] * steps + [1.2, 0.9, 0.9, 1.1])
    rim = [[q((R + e * k) * math.cos(t), (R + e * k) * math.sin(t), u * k) for u, e in ((-1.1, 0.0), (1.1, 0.0), (1.1, 0.42), (-1.1, 0.42))] for t in arc]
    x.loft(rim, m["iron"], points=[0.9, 0.9, 1.5, 1.5])
    for t in (0.55, 0.85):
        for s in (-1, 1):
            x.rivet(q(R - 4.4 * k + 2.0 * k * t, 0.6 * k, s * 0.62 * k), side * s, m["raw"], 0.4 * k, 1.1)
    if rod:                                                                  # the bridle hangs where the arc's tangent is upright
        front = pin + fwd * (R + 0.55 * k)
        low = at.y + height * 0.36
        for u in (-0.75, 0.75):
            top = q((R + 0.55 * k) * math.cos(hi), (R + 0.55 * k) * math.sin(hi), u * k)
            x.pipe([top, front + side * u * k + up * 0.4, V((front.x, low, front.z)) + side * u * k], 0.2 * k, m["cable"], 5, 2.0, 2)
        foot = V((front.x, low, front.z))
        x.box(Frame(foot - up * 0.5 * k, up, fwd), 2.4 * k, 1.2 * k, 0.9 * k, m["accent"], 0.12, tone=1.0)
        x.pipe([foot + up * 1.4 * k, V((front.x, at.y, front.z))], 0.34 * k, m["raw"], 6)
    if crank:
        tail = q(-length * 0.42, 0.4 * k, 0)
        c = at - fwd * length * 0.40 + up * height * 0.36
        t = math.radians(200 - tilt * 6)
        o, r = fwd * math.cos(t) + up * math.sin(t), 2.9 * k
        x.turned(tail - side * 3.1 * k, side, [(0, 0.5 * k), (6.2 * k, 0.5 * k)], m["raw"], 7, tones=[1.1, 1.1])
        case = Frame(V((c.x, at.y, c.z)), up, fwd)
        x.rect(case, 3.6 * k, 5.6 * k, [(0, 0.5), (0.8, 0.5), (1.1, 0.0), (height * 0.36 + 1.2 * k, 0.0), (height * 0.36 + 1.8 * k, -0.7 * k)], m["iron"], 0.9 * k, 1, tones=[0.8, 1.2, 0.9, 1.1, 1.3])
        x.turned(c - side * 3.3 * k, side, [(0, 0.8 * k), (6.6 * k, 0.8 * k)], m["raw"], 8, tones=[1.0, 1.0])
        for s in (-1, 1):
            hub, e = c + side * s * 2.75 * k, side * s
            x.bar(hub - o * 0.8 * k, hub + o * (r + 0.8 * k), 0.9 * k, 1.5 * k, mat, e.cross(o), tones=[1.1, 1.3])
            p = o.cross(side)
            shape = [(0.6, -1.1), (-1.6, -2.3), (-4.1, -2.0), (-4.8, 0.0), (-4.1, 2.0), (-1.6, 2.3), (0.6, 1.1)]      # the weight, across from the pin
            x.loft([[hub + (o * u + p * v) * k + e * w * k for u, v in shape] for w in (0.1, 1.35)], m["iron"], points=[1.0, 1.2, 1.35, 1.4, 1.35, 1.2, 1.0])
            pinned = hub + o * r + e * 0.7 * k
            x.bar(pinned, tail + side * s * 3.45 * k, 0.55 * k, 0.95 * k, mat, fwd, tones=[1.1, 1.2])
            for z in (pinned, tail + side * s * 3.45 * k):
                x.turned(z - e * 0.1, e, [(0, 0.72 * k), (0.5 * k, 0.72 * k), (0.6 * k, 0.4 * k)], m["raw"], 7, (False, True), tones=[0.9, 1.2, 1.1])
        x.oil.append((c, 6 * k))
    return parts + [x.done()]


def pump(name, m, at, n=2, facing="+z", size=1.0, wheel="+x"):
    """A squat mud pump: a cast crankcase on a skid, n fluid ends before it with their capped valve pots, a rod in a fork to each, a flat pulley on the side wheel.
    at: the middle of its foot; about 7 wide (n=2), 11 long, 7 high at size 1."""
    at, fwd, up, k, x = V(at), _dir(facing), V((0, 1, 0)), size, Mould(name)
    f = Frame(at, fwd)
    side = f.across
    wide = (n * 2.9 + 1.2) * k
    p = lambda u, v, w: at + side * u * k + up * v * k + fwd * w * k
    for u in (-wide / 2 / k + 0.6, wide / 2 / k - 0.6):
        x.bar(p(u, 0.5, -5.2), p(u, 0.5, 6.2), 0.9 * k, 1.0 * k, m["frame"], tones=[1.2, 1.2])
    base = Frame(p(0, 0.9, -2.2), up, fwd)
    x.rect(base, wide, 5.6 * k, [(0, 0.35 * k), (0.6 * k, 0.35 * k), (0.8 * k, 0), (3.4 * k, 0), (4.9 * k, -0.9 * k), (5.2 * k, -1.7 * k)], m["iron"], 1.0 * k, 2, tones=[0.7, 1.15, 0.9, 1.05, 1.35, 1.3])
    _manhole(x, m, Frame(p(0, 6.0, -2.2), up, fwd), 1.15 * k, 0.3 * k, m["iron"], 6)
    for i in range(n):
        u = (i - (n - 1) / 2) * 2.9
        for s in (-0.75, 0.75):                                              # the fork over the rod
            x.bar(p(u + s, 2.4, 0.4), p(u + s, 2.4, 3.2), 0.4 * k, 0.8 * k, m["frame"], tones=[1.2, 1.2])
        x.turned(p(u, 2.4, 0.2), fwd, [(0, 0.42 * k), (1.5 * k, 0.42 * k), (1.5 * k, 0.75 * k), (2.1 * k, 0.75 * k), (2.1 * k, 0.36 * k), (3.3 * k, 0.36 * k)], m["raw"], 7, tones=[1.0, 1.1, 1.1, 1.2, 0.9, 1.0])
        x.rect(Frame(p(u, 0.9, 4.5), up, fwd), 2.5 * k, 3.0 * k, [(0, 0.1), (3.6 * k, 0), (4.0 * k, -0.3 * k)], m["lead"], 0.5 * k, 1, tones=[0.7, 1.05, 1.25])
        x.turned(p(u, 4.8, 4.5), up, [(0, 0.85 * k), (0.7 * k, 0.85 * k), (0.7 * k, 1.15 * k), (1.2 * k, 1.15 * k), (1.35 * k, 0.9 * k), (1.35 * k, 0.45 * k), (1.8 * k, 0.45 * k)], m["flange"], 8, (False, True), tones=[0.7, 0.8, 1.2, 1.5, 1.3, 1.0, 1.3])
        x.turned(p(u, 2.4, 5.9), fwd, [(0, 1.05 * k), (0.4 * k, 1.05 * k), (0.5 * k, 0.8 * k)], m["flange"], 8, (False, True), tones=[0.9, 1.4, 1.2])
    e = _dir(wheel)
    c = p(0, 3.9, -2.9) + e * (wide / 2 + 0.2)
    x.turned(c, e, [(0, 0.7 * k), (0.7 * k, 0.7 * k), (0.7 * k, 2.3 * k), (0.4 * k, 2.4 * k), (0.4 * k, 2.8 * k), (2.0 * k, 2.8 * k), (2.0 * k, 2.4 * k), (1.3 * k, 2.3 * k), (1.3 * k, 0.6 * k), (1.9 * k, 0.5 * k)], m["frame"], 12, (False, True), tones=[0.8, 0.8, 0.8, 1.0, 1.4, 1.4, 1.2, 0.7, 0.9, 1.3])
    x.oil.append((at, 8 * k))
    return [x.done()]


def flare(name, m, at, height=24.0, r=0.8, lean=(0.0, 0.0, -1.5), guys=(), burnt=True):
    """The exhaust: a tall thin stack from at (its foot flange) with a burnt cage round its mouth. lean: how far its mouth is off; guys: game points to which its
    cables run (two or three)."""
    x, at = Mould(name), V(at)
    top = at + V(lean) + V((0, height, 0))
    d = (top - at).normalized()
    x.turned(at, d, [(0, r * 2.2), (0.45, r * 2.2), (0.5, r * 1.15), (1.0, r)], m["flange"], 8, tones=[0.7, 1.3, 1.0, 0.9])
    n = (top - at).length
    x.turned(at, d, [(0.4, r), (n * 0.45, r), (n * 0.7, r), (n, r * 1.02), (n, r * 0.78), (n - 1.7, r * 0.78)], m["burnt"] if burnt else m["lead"], 8, (False, False), tones=[0.62, 0.7, (0.62, 0.52, 0.48), (0.25, 0.24, 0.24), 0.24, 0.15])
    x.flange(at + d * n * 0.42, d, r, m["flange"], 8, studs=5)
    c = top - d * r * 1.2
    x.turned(c, d, [(-0.5, r * 1.02), (-0.3, r * 1.9), (0.3, r * 1.9), (0.5, r * 1.02)], m["burnt"], 8, (False, False), tones=[0.4, 0.62, 0.62, 0.4])
    ex, ey, _ = _axes(d)
    for i in range(6):                                                       # the cage
        a = math.tau * i / 6
        o = ex * math.cos(a) + ey * math.sin(a)
        t = ey * math.cos(a) - ex * math.sin(a)
        pts = [(c + o * r * 1.7, 0.26), (c + o * r * 2.7 + d * r * 2.2, 0.26), (c + o * r * 1.9 + d * r * 4.6, 0.22)]
        x.loft([[p + t * u * w + o * v * w for u, v in ((-1.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-1.2, 0.7))] for p, w in pts], m["burnt"], tones=[0.5, 0.42, 0.6])
    for t, q in ((2.2, 2.75), (4.5, 2.0)):
        x.turned(c + d * r * t, d, [(-0.24, r * q), (-0.24, r * q + 0.24), (0.24, r * q + 0.24), (0.24, r * q), (-0.24, r * q)], m["burnt"], 8, (False, False), tones=[0.3, 0.55, 0.6, 0.35, 0.3])
    x.turned(top - d * 1.5, d, [(0, r * 0.9), (0.02, r * 0.02)], m["hole"], 8, (False, False), tones=[0.3, 0.3])
    if guys:
        y = at + d * n * 0.74
        x.turned(y, d, [(-0.4, r), (-0.4, r + 0.3), (0.4, r + 0.3), (0.4, r)], m["frame"], 8, (False, False), tones=[0.8, 1.4, 1.4, 0.8])
        for g in guys:
            g = V(g)
            x.turned(y, g - y, [(0.5, 0.14), ((g - y).length, 0.14)], m["cable"], 5, (False, False), tones=[1.1, 1.1])
            x.turned(g + (y - g).normalized() * 1.2, y - g, [(0, 0.14), (0.2, 0.36), (1.9, 0.36), (2.1, 0.14)], m["raw"], 6, tones=[1.0, 1.0, 1.0, 1.0])
    x.soot.append((top + d * r * 3, r * 9))
    return [x.done()]


def bit(name, m, at, axis="-y", r=3.0, kind="cones", mat=None):
    """The drill bit, its shank at at, looking along axis, r its radius: "cones" (three toothed cones in their legs) or "tail" (a fishtail: two broad blades). About
    2.6 r long. Black with oil."""
    x, at, d, mat = Mould(name), V(at), _dir(axis), mat or m["iron"]
    ex, ey, _ = _axes(d)
    x.turned(at, d, [(0, r * 0.5), (r * 0.25, r * 0.58), (r * 0.55, r * 0.58), (r * 0.55, r * 0.42), (r * 0.8, r * 0.42), (r * 1.05, r * 0.72), (r * 1.4, r * 0.7), (r * 1.55, r * 0.3)], m["raw"], 9, tones=[0.9, 1.1, 1.2, 0.7, 0.8, 1.2, 0.9, 0.5])
    if kind == "tail":
        for s in (0, 1):
            o, q = (ex if s == 0 else ey), (ey if s == 0 else -ex)
            for k in (-1, 1):
                shape = [(0.12, 0.7, 0.16), (0.55, 0.95, 0.2), (1.0, 1.8, 0.16), (0.86, 2.45, 0.1), (0.1, 2.75, 0.1), (0.05, 1.2, 0.3)]
                x.loft([[at + d * v * r + o * k * u * r + q * (e * w + k * (v - 1) * 0.12) * r for u, v, w in shape] for e in (-1, 1)], mat, points=[0.9, 1.2, 1.45, 1.7, 1.7, 0.8])
        return [x.done()]
    for i in range(3):
        a = math.tau * i / 3 + 0.4
        o = ex * math.cos(a) + ey * math.sin(a)
        t = ey * math.cos(a) - ex * math.sin(a)
        x.loft([[at + d * v * r + o * u * r + t * w * z * r for u, w in ((0.30, -1), (0.98, -0.8), (0.98, 0.8), (0.30, 1))] for v, z in ((0.95, 0.30), (1.5, 0.34), (2.15, 0.26))], mat, points=[0.8, 1.35, 1.35, 0.8])
        c, w = at + d * r * 2.0 + o * r * 0.78, (d * 0.42 - o).normalized()     # a cone on its pin, its tip to the middle
        prof = [(-0.05, 0.40), (0.05, 0.62), (0.32, 0.60), (0.62, 0.40), (0.86, 0.12)]
        x.turned(c, w, [(u * r, v * r) for u, v in prof], mat, 9, tones=[0.6, 1.2, 1.0, 1.0, 1.3])
        fx, fy, w = _axes(w)
        for u, v, n, z in ((0.17, 0.60, 9, 0.21), (0.47, 0.49, 7, 0.18), (0.74, 0.25, 4, 0.15)):
            for j in range(n):
                b = math.tau * (j + 0.3 * z) / n
                g = fx * math.cos(b) + fy * math.sin(b)
                h = (g + w * 0.35).normalized()
                p, s = c + w * u * r + g * v * r * 0.97, g.cross(w)
                ring = [p + (s * k1 * 0.75 + w * k2) * z * r * 0.62 for k1, k2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                tip = p + h * z * r * 1.35
                x.new()
                for q in range(4):
                    x.face([ring[q], ring[(q + 1) % 4], tip], m["raw"], None, [0.6, 0.6, 1.5], ring[q] + ring[(q + 1) % 4] - p * 2 + h * 0.1)
    x.oil.append((at + d * r * 1.6, r * 2.2))
    return [x.done()]


def rods(name, m, a, b, n=6, r=0.62, rack=True, up="+y", mat=None):
    """Drill pipes stacked from a to b (the middle under the stack): n of them in layers, each with its thick joint at one end (turned about, one sticking out), in a
    rack of two forks."""
    a, b, x = V(a), V(b), Mould(name)
    d, u = (b - a).normalized(), _dir(up)
    u = (u - d * u.dot(d)).normalized()
    s, long = u.cross(d), (b - a).length
    row = max(2, math.ceil(math.sqrt(n * 1.6)))
    pitch, left, layer = r * 2.75, n, 0
    while left > 0:
        k = min(left, row - layer % 2)
        for i in range(k):
            c = s * (i - (k - 1) / 2) * pitch + u * (r * 1.4 + 0.5 + layer * r * 2.4)
            slip, way = RNG.uniform(-0.5, 0.5) + (1.6 if RNG.random() < 0.2 else 0), 1 if (i + layer) % 2 else -1
            p = (a if way > 0 else b) + c + d * slip
            x.turned(p, d * way, [(0, r * 0.7), (0, r * 1.32), (r * 3.0, r * 1.32), (r * 3.7, r), (long - 1.0, r), (long - 0.9, r * 0.7), (long, r * 0.62)], mat or m["lead"], 7, tones=[0.4, 1.1, 1.2, 0.9, 1.0, 0.8, 1.0], shade=_off(0.16))
        left, layer = left - k, layer + 1
    if rack:
        w, h = row * pitch / 2 + 0.35, layer * r * 2.4 + r + 1.0
        for t in (0.2, 0.8):
            c = a.lerp(b, t)
            x.bar(c - s * (w + 0.5) + u * 0.25, c + s * (w + 0.5) + u * 0.25, 0.9, 0.5, m["frame"], u, tones=[1.2, 1.2])
            for k in (-1, 1):
                x.bar(c + s * k * w, c + s * k * (w + 0.12) + u * h, 0.42, 0.9, m["frame"], s, tones=[1.0, 1.35])
    return [x.done()]


def hose(name, m, points, r=0.9, couplings=True):
    """A ribbed hose through game points (put a low point between its ends: it hangs), a clamped coupling at each end."""
    x = Mould(name)
    path = _bent([V(p) for p in points], 1e3, 5)
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + (b - a).length)
    n = max(3, round(at[-1] / (r * 1.5)))

    def spot(q):
        i = next((j for j in range(len(path) - 1) if q <= at[j + 1] + 1e-6), len(path) - 2)
        return path[i].lerp(path[i + 1], (q - at[i]) / max(1e-6, at[i + 1] - at[i]))
    line, radii, tones = [], [], []
    for i in range(n):
        for t, k, tone in ((0.12, 0.9, 1.1), (0.5, 1.06, 1.7)):
            line.append(spot(at[-1] * (i + t) / n)), radii.append(r * k), tones.append(tone)
    rings, _ = _sweep(line, radii, 8)
    x.loft(rings, m["oil"], tones=tones)
    if couplings:
        for p, q in ((path[0], path[1]), (path[-1], path[-2])):
            x.turned(p, q - p, [(-0.3, r * 0.9), (-0.3, r * 1.4), (0.5, r * 1.4), (0.55, r * 1.18), (1.7, r * 1.18), (1.7, r)], m["raw"], 6, (True, False), tones=[0.9, 1.1, 1.2, 0.8, 1.1, 0.8])
    return [x.done()]


def sheet(name, m, corners, sag=0.9, lace=True, patch=True, seed=1, mat=None):
    """A windbreak of oily canvas between four game corners (in order round), laced to whatever stands there: a rope end through its hem every two and a half units."""
    c = [V(p) for p in corners]
    parts = [fk.canvas(name, corners, mat or m["canvas"], sag, 0.16, 7, 0.4, 0.0, seed)]
    x, mid = Mould(f"{name}_laces"), sum(c, V((0, 0, 0))) / 4
    n = (c[1] - c[0]).cross(c[3] - c[0]).normalized()
    if lace:
        for a, b in zip(c, c[1:] + c[:1]):
            k = max(2, round((b - a).length / 2.6))
            for i in range(k):
                p = a.lerp(b, i / k)
                o = (p - mid).normalized()
                x.bar(p - o * 0.6 + n * 0.16, p + o * 0.5 + n * RNG.uniform(-0.1, 0.1), 0.26, 0.2, m["rope"], n, tones=[0.8, 0.7])
    if patch:
        e, f = (c[1] - c[0]) * 0.13, (c[3] - c[0]) * 0.13
        p = c[0].lerp(c[2], 0.36)
        for w in (0.3, -0.3):
            x.new().face([p + e * u + f * v + n * w - V((0, sag * 0.86, 0)) for u, v in ((-1, -1), (1.1, -0.9), (0.9, 1), (-1, 1.1))], m["hide"], None, 0.9, n * w)
    return parts + ([x.done()] if x.faces else [])


def guard(name, m, at, radius, width, a0=14.0, a1=166.0, mat=None, stay=None):
    """The mudguard: a length of corrugated sheet bent round the wheel whose middle is at (its axle across); radius: its inner side over the tread; a0..a1: from where to
    where, degrees from ahead over the top; stay: the x of the body's side, to which two flat bars run."""
    x, at, mat = Mould(name), V(at), mat or m["sheet"]
    n, k = max(5, round((a1 - a0) / 15)), max(4, round(width / 1.5) * 2)
    us, thick, tile = [-width / 2 + width * i / k for i in range(k + 1)], 0.16, 1 / mat["tile"]
    q = lambda a, u, e: at + V((u, math.sin(math.radians(a)) * (radius + e), math.cos(math.radians(a)) * (radius + e)))
    turns = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    lift = lambda i: 0.34 if i % 2 else 0.0
    x.new()
    for a, b in zip(turns, turns[1:]):
        o = q((a + b) / 2, 0, 0) - at
        for i in range(k):
            uv = [(us[j] * tile, c * radius * 0.01745 * tile) for j, c in ((i, a), (i + 1, a), (i + 1, b), (i, b))]
            for e, way in ((thick, 1), (0.0, -1)):
                x.face([q(a, us[i], lift(i) + e), q(a, us[i + 1], lift(i + 1) + e), q(b, us[i + 1], lift(i + 1) + e), q(b, us[i], lift(i) + e)], mat, uv, [(1.2 if (j % 2 == 1) == (way > 0) else 0.65) for j in (i, i + 1, i + 1, i)], o * way)
        for i, way in ((0, -1), (k, 1)):
            x.face([q(a, us[i], lift(i)), q(b, us[i], lift(i)), q(b, us[i], lift(i) + thick), q(a, us[i], lift(i) + thick)], mat, None, 1.4, (way, 0, 0))
    for a, way in ((a0, -1), (a1, 1)):
        o = (q(a + 1, 0, 0) - q(a, 0, 0)) * way
        for i in range(k):
            x.face([q(a, us[i], lift(i)), q(a, us[i + 1], lift(i + 1)), q(a, us[i + 1], lift(i + 1) + thick), q(a, us[i], lift(i) + thick)], mat, None, 1.4, o)
    for f in (0.24, 0.76):                                                   # two straps over it, and the bars to the body
        a = a0 + (a1 - a0) * f
        o = (q(a, 0, 0) - at).normalized()
        x.bar(q(a, -width / 2 - 0.15, 0.68), q(a, width / 2 + 0.15, 0.68), 0.9, 0.26, m["frame"], o, tones=[1.3, 1.3])
        for u in (-0.36, 0.36):
            x.rivet(q(a, u * width, 0.8), o, m["raw"], 0.3, 1.1)
        if stay is not None:
            way = math.copysign(1, stay - at.x)
            p = q(a, way * width * 0.5, 0.6)
            x.bar(p - V((way * 0.6, 0, 0)), V((stay + way * 0.3, p.y - 0.5, p.z)), 0.8, 0.5, m["frame"], o, tones=[1.1, 1.0])
    return [x.done()]


def hull(name, m, sections, bow="cone", stern="dome", deck_y=None, mat=None, tar=True, pipes=2, ties=None, grate=True, rail_=None):
    """A boat's body of two fat closed pipes (pipes=1: a single one) from the stern forward, tied together by cross beams under a deck of gratings. sections, as in the
    other kits: [(z, half width, keel y, gunwale y)]; a pipe is as thick as the hull is deep there. The belly is tarred (tar). bow and stern: "cone" (a nose
    drawn up, reaching about 2.2 of its radius further), "dome", "flat" (a blind flange), None. deck_y: the gratings' top (default 1.9 over the pipes); ties: how many
    cross beams; grate=False leaves the floor out."""
    st = sorted(tuple(s[:4]) for s in sections)
    mat, parts, centres = mat or m["paint"], [], []
    z0, z1 = st[0][0], st[-1][0]
    sides = 16
    for way in ((-1, 1) if pipes == 2 else (0,)):
        x = Mould(f"{name}_pipe{way}")
        spots = []
        for z, half, keel, top in st:
            r = (top - keel) / 2
            spots.append((z, way * (half - r), (keel + top) / 2, r))
        if len(spots) == 2:
            a, b = spots
            spots = [a, tuple((p + q) / 2 for p, q in zip(a, b)), b]
        first = 0
        z, cx, cy, r = spots[0]
        if stern == "dome":
            spots = [(z - e * r, cx, cy + f * r, k * r) for e, k, f in ((0.62, 0.24, 0.06), (0.52, 0.6, 0.05), (0.32, 0.88, 0.02))] + spots
            first = 3
        z, cx, cy, r = spots[-1]
        if bow == "cone":
            spots += [(z + e * r, cx, cy + f * r, k * r) for e, k, f in ((0.8, 0.9, 0.09), (1.5, 0.64, 0.33), (2.0, 0.32, 0.62), (2.2, 0.16, 0.76))]
        elif bow == "dome":
            spots += [(z + e * r, cx, cy + f * r, k * r) for e, k, f in ((0.32, 0.88, 0.02), (0.52, 0.6, 0.05), (0.62, 0.24, 0.06))]
        rings = [[V((cx_ + math.sin(math.tau * i / sides) * r_, cy_ + math.cos(math.tau * i / sides) * r_, z_)) for i in range(sides)] for z_, cx_, cy_, r_ in spots]
        big = max(s[3] for s in spots)
        zs, off = [s[0] for s in spots], RNG.random()

        def places(u, v, zs=zs, off=off):
            j = min(len(zs) - 2, max(0, int(v)))
            t = (u % sides) / sides
            return off + (zs[j] + (zs[j + 1] - zs[j]) * (v - j)) / 24, 0.9 - (t if t <= 0.5 else 1 - t) * 1.72
        g = _Round(rings, places, [1.0] * len(rings))
        runs = []
        for i in range(2):
            v0 = first + 0.3 + i * (len(st) - 1 or 1) * 0.8 + RNG.uniform(0, 0.3)
            force = [max(0.0, 1 - min(j, sides - j) / RNG.randint(3, 6)) for j in range(sides)]
            runs.append(("u", v0, 0.05, force))
        g.wall(x, mat, runs, (range(sides // 2 - 4, sides // 2 + 4), m["oil"]) if tar else None)
        for q, k in ((0, stern), (-1, bow)):
            f = -1 if q == 0 else 1
            z, cx_, cy_, r_ = spots[q]
            if k in ("dome", "cone"):
                x.new().face(rings[q], mat, None, 1.0, (0, 0, f))
            elif k == "flat":
                x.turned((cx_, cy_, z), (0, 0, f), [(-0.8, r_ * 0.98), (-0.8, r_ + 0.7), (-0.06, r_ + 0.7), (0.0, r_ + 0.5), (0.06, r_ + 0.7), (0.7, r_ + 0.7), (0.9, r_ + 0.45)], m["flange"], sides, (False, True), tones=[0.6, 1.3, 1.0, 0.4, 1.0, 1.4, 1.1])
        if bow == "cone":                                                    # a ring to tow it by
            z, cx_, cy_, r_ = spots[-1]
            x.turned((cx_, cy_, z - 0.2), (0, 0.45, 1), [(0, r_ * 1.35), (0.7, r_ * 1.35), (0.8, r_ * 0.7), (1.6, r_ * 0.6)], m["flange"], 8, tones=[0.8, 1.4, 1.0, 1.3])
        body = [s for s in spots if z0 - 1e-6 <= s[0] <= z1 + 1e-6]

        def where(z, body=body):
            for a, b in zip(body, body[1:]):
                if z <= b[0] + 1e-6:
                    t = (z - a[0]) / max(1e-6, b[0] - a[0])
                    return tuple(p + (q - p) * t for p, q in zip(a, b))
            return body[-1]
        n = max(1, round((z1 - z0) / 14))
        for i in range(n + 1):                                               # hoops, a flange pair where the lengths meet
            z, cx_, cy_, r_ = where(z0 + (z1 - z0) * i / n)
            if 0 < i < n and i % 2:
                x.flange((cx_, cy_, z), "+z", r_, m["flange"], sides, studs=12)
            elif not (i == 0 and stern == "flat") and not (i == n and bow == "flat"):
                _hoop(x, m, V((cx_, cy_, 0)), V((0, 0, 1)), z, r_, sides)
        centres.append(where)
        parts.append(x.done())
    top = max(s[3] for s in st)
    deck_y = top + 1.9 if deck_y is None else deck_y
    if pipes == 2:
        x, n = Mould(f"{name}_ties"), ties or max(2, round((z1 - z0) / 9))
        for i in range(n):
            z = z0 + (z1 - z0) * (0.06 + 0.88 * i / max(1, n - 1))
            half = [c(z) for c in centres]
            y = deck_y - 1.55
            w = abs(half[0][1]) + half[0][3] * 0.55
            x.loft([[V((s * w, y + v, z + u)) for u, v in ((-0.7, -0.75), (0.7, -0.75), (0.7, -0.45), (0.18, -0.45), (0.18, 0.4), (0.7, 0.4), (0.7, 0.6), (-0.7, 0.6))] for s in (-1, 0, 1)], m["frame"], points=[0.8, 0.8, 1.2, 0.7, 0.7, 1.2, 1.4, 1.4])
            for _, cx_, cy_, r_ in half:                                      # each sits on a saddle on its pipe
                a, h = r_ * 0.62, cy_ + r_
                if y - 0.7 > cy_ + r_ * 0.7:
                    x.loft([[V((cx_ + u, v, z + e)) for u, v in ((-a, h - 0.25 * r_), (-a * 0.5, h - 0.05 * r_), (a * 0.5, h - 0.05 * r_), (a, h - 0.25 * r_), (a * 0.8, y - 0.6), (-a * 0.8, y - 0.6))] for e in (-0.8, 0.8)], m["frame"], side=[0.8, 0.8, 0.8, 1.1, 1.2, 1.1])
        parts.append(x.done())
    if grate:
        half = min(s[1] for s in st) - 0.4 if pipes == 2 else min(s[1] for s in st) * 0.7
        parts += deck(f"{name}_deck", m, -half, half, z0, z1, deck_y, beams=None)
    return parts


def blade(name, m, root, tip, chord, up="+y", thick=0.8, mat=None, stripe=True):
    """A rotor's blade from root to tip: a drill pipe as its spar, bolted on at a flange, a skin of heavy sheet folded round it and strapped, the edge ahead (to the left
    of the way out, seen from up) worn bright, a band in dull ochre near its tip."""
    a, b, n, x, mat = V(root), V(tip), _dir(up), Mould(name), mat or m["lead"]
    d, long = (b - a).normalized(), (b - a).length
    lead = n.cross(d).normalized()
    r = min(0.62, thick * 0.72)
    x.turned(a, d, [(0, r * 1.7), (0.5, r * 1.7), (0.55, r * 1.15), (long * 0.24, r)], m["lead"], 8, tones=[0.9, 1.3, 0.9, 1.1])
    for i in range(5):
        q = math.tau * i / 5
        x.rivet(a + d * 0.5 + (n * math.cos(q) + lead * math.sin(q)) * r * 1.42, d, m["raw"], 0.26, 1.2)
    shape = ((0.5, -0.05), (0.36, 0.5), (0.02, 0.5), (-0.5, 0.1), (-0.5, -0.1), (0.02, -0.46), (0.36, -0.48))
    ring = lambda t, c, k=1.0: [a + d * long * t + lead * u * c + n * v * thick * k for u, v in shape]
    s = [(0.13, 0.62), (0.2, 1.0), (0.55, 1.0), (0.84, 0.97), (0.9, 0.96), (1.0, 0.9)]
    acc = m["accent"] if stripe else None
    x.loft([ring(t, chord * c) for t, c in s], mat, mats=[None, None, None, acc, None], points=[1.7, 1.15, 0.95, 1.2, 1.1, 0.8, 1.0], tones=[0.9, 1.0, _off(0.08), 1.0, 1.0, 1.1])
    for t in (0.17, 0.34, 0.52, 0.70):                                       # straps round it
        c = chord * (1.0 if t > 0.19 else 0.86)
        x.loft([ring(t + e / long, c * 1.02 + 0.1, 1.0 + 0.24 / thick) for e in (-0.45, 0.45)], m["frame"], (True, True), points=[1.6, 1.3, 1.1, 1.3, 1.1, 0.9, 1.0])
        for u in (0.2, -0.16):
            x.rivet(a + d * long * t + lead * u * c + n * (thick * 0.62 if u > 0 else (thick + 0.24) * 0.362), n, m["raw"], 0.28, 1.2)
    return [x.done()]


def mark(name, m, frame, kind="bars", w=PITCH, h=8.0, mat=None, lift=0.1):
    """A worn painted mark w by h on a flat part, lift over the frame (0.55 on a corrugated sheet): "bars" (two across it), "bar", "stripe" (down it), "tally" (four strokes
    and one across: how drillers count wells)."""
    x, f, mat = Mould(name), frame, mat or m["accent"]
    spans = {"bars": [(-0.42, 0.42, -0.14, -0.04), (-0.42, 0.42, 0.04, 0.14)], "bar": [(-0.42, 0.42, -0.07, 0.07)], "stripe": [(-0.09, 0.09, -0.44, 0.44)],
             "tally": [(-0.3 + 0.17 * i, -0.24 + 0.17 * i, -0.28 + 0.02 * i, 0.26 + 0.015 * i) for i in range(4)]}[kind]
    j = lambda: RNG.uniform(-0.08, 0.08)
    for u0, u1, v0, v1 in spans:
        across = (u1 - u0) * w > (v1 - v0) * h
        for i in range(4):
            if kind != "tally" and RNG.random() < 0.12:
                continue
            t0, t1 = i / 4, (i + 1) / 4
            a, b, c, d = (u0 + (u1 - u0) * t0, u0 + (u1 - u0) * t1, v0, v1) if across else (u0, u1, v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1)
            x.new().face([f.p(a * w, c * h + j(), lift), f.p(b * w, c * h + j(), lift), f.p(b * w, d * h + j(), lift), f.p(a * w, d * h + j(), lift)], mat, None, _off(0.14), f.out)
    if kind == "tally":
        x.new().face([f.p(u * w, v * h, lift + 0.03) for u, v in ((-0.38, -0.2), (-0.36, -0.26), (0.36, 0.16), (0.34, 0.22))], mat, None, 1.0, f.out)
    return [x.done()]


def barrel(name, m, at, r=2.3, h=6.6, axis="+y", mat=None):
    """An oil barrel with its two rolled ribs, at the middle of its foot (axis "+y") or of one end."""
    x = Mould(name)
    x.turned(at, axis, [(0, r * 0.94), (0, r), (0.35, r), (0.4, r * 0.95), (h * 0.33 - 0.25, r * 0.95), (h * 0.33, r * 1.05), (h * 0.33 + 0.25, r * 0.95), (h * 0.67 - 0.25, r * 0.95), (h * 0.67, r * 1.05), (h * 0.67 + 0.25, r * 0.95), (h - 0.4, r * 0.95), (h - 0.35, r), (h, r), (h, r * 0.92), (h - 0.3, r * 0.9)],
             mat or m["other"], 12, shade=0.78, tones=[0.8, 1.2, 1.2, 0.8, 0.95, 1.3, 0.85, 0.95, 1.3, 0.85, 0.95, 1.2, 1.4, 1.2, 0.6], caps_tone=(1, 0.8), place=(RNG.random(), 0.2))
    ex, ey, w = _axes(axis)
    x.turned(V(at) + w * (h - 0.3) + ex * r * 0.55, w, [(0, 0.36), (0.3, 0.36)], m["raw"], 6, (False, True))
    return [x.done()]


def roll(name, m, at, axis="+x", length=7.0, radius=1.15, mat=None):
    """A bedroll (or a rolled canvas: mat=m["canvas"]) in two straps."""
    x, at = Mould(name), V(at)
    ex, ey, w = _axes(axis)
    rings = [[at + w * t * length + (ex * math.cos(math.tau * i / 9) + ey * math.sin(math.tau * i / 9) * 0.9) * radius * q * _off(0.04) for i in range(9)] for t, q in ((-0.5, 0.62), (-0.46, 0.94), (-0.28, 0.86), (0.0, 1.04), (0.28, 0.86), (0.46, 0.96), (0.5, 0.6))]
    x.loft(rings, mat or m["hide"], tones=[0.8, 1.05, 0.9, 1.05, 0.9, 1.05, 0.8])
    for t in (-0.28, 0.28):
        x.turned(at + w * t * length, w, [(-0.28, radius * 0.86), (-0.26, radius * 0.97), (0.26, radius * 0.97), (0.28, radius * 0.86)], m["leather"], 9, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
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


DUST = (1.06, 1.0, 0.90)      # the colour of the dust, as a share of its brightness
CLEAN = ("Lamp", "Glass")
DUSTY = {"Frame": 0.65, "Iron": 0.5, "Deck": 0.5, "Flange": 0.4, "Lead": 0.3, "Cable": 0.4, "Tank": 0.0, "Second": 0.0, "Sheet": 0.12, "Oil": 0.35}      # how much lies on an upper face


def _weather(low, high, seed, soot, oil):
    """How the years lie on a point: its game place, its normal and its material's name to a factor each of red, green and blue."""
    def fn(p, n, name):
        if name.startswith(CLEAN):
            return 1.0, 1.0, 1.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / 11 + seed, p[1] / 11, p[2] / 11)))
        fine = 0.5 + 0.5 * noise.noise(V((p[0] / 3.4 + seed, p[1] / 6.0, p[2] / 3.4)))
        base = (0.76 + 0.24 * t) * (1.08 - 0.30 * k) * (1.05 - 0.2 * fine)
        up = max(0.0, n[1] - 0.25) / 0.75
        much = next((v for q, v in DUSTY.items() if name.startswith(q)), 0.24)
        dust = min(1.0, up * (0.45 + 0.7 * k) + (1 - t) * 0.4)
        base *= 1 + much * up * (0.45 + 0.65 * k) - 0.16 * max(0.0, -n[1])
        c = [base * (1 + (d - 1) * dust) for d in DUST]
        if not name.startswith("Burnt"):
            s = 0.0
            for x, y, z, r in soot:
                q = 1 - math.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) / r
                s = max(s, q) if q > 0 else s
            c = [v * (1 - 0.62 * min(1.0, s * 1.5)) for v in c]
        o = 0.0
        for x, y, z, r in oil:                                               # it runs down: more below the spot than over it
            dy = p[1] - y
            q = 1 - math.sqrt((p[0] - x) ** 2 + (dy * (1.5 if dy > 0 else 0.6)) ** 2 + (p[2] - z) ** 2) / r
            o = max(o, q) if q > 0 else o
        o = min(1.0, o * 1.5) * (0.35 + 0.8 * fine)
        return tuple(v * (1 - w * min(1.0, o)) for v, w in zip(c, (0.40, 0.44, 0.48)))
    return fn


def _open_shade(ob, reach=10.0, rays=20):
    """The baked shade sits only in a face's corners, and those of a long bar or pipe are buried in its joints: it would be black over its whole length. So every
    corner of a long face also looks round from a little way along the edge, and the lighter value counts."""
    me = ob.data
    if "ao" not in me.color_attributes:                                      # zcheck.py leaves the bake out
        return
    ao, normals = me.color_attributes["ao"], [c.vector.copy() for c in me.corner_normals]
    co = [v.co.copy() for v in me.vertices]
    tree = BVHTree.FromPolygons(co, [tuple(p.vertices) for p in me.polygons])
    turn = math.pi * (3 - math.sqrt(5))
    fan = [(math.sqrt((i + 0.5) / rays) * math.cos(i * turn), math.sqrt((i + 0.5) / rays) * math.sin(i * turn), math.sqrt(1 - (i + 0.5) / rays)) for i in range(rays)]
    seen = {}

    def light(p, n):
        ex = n.orthogonal().normalized()
        ey = n.cross(ex)
        o = p + n * 0.05
        return sum(tree.ray_cast(o, ex * a + ey * b + n * c, reach)[0] is None for a, b, c in fan) / rays
    for poly in me.polygons:
        ids, loops = poly.vertices, poly.loop_indices
        count, mid = len(ids), poly.center
        for k in range(count):
            here = co[ids[k]]
            old = ao.data[loops[k]].color[0]
            far = max((co[ids[(k + 1) % count]], co[ids[k - 1]]), key=lambda q: (q - here).length_squared)
            length = (far - here).length
            if old > 0.8 or length < 2.4:
                continue
            n = normals[loops[k]]
            key = (ids[k], round(far.x, 2), round(far.y, 2), round(far.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
            if key not in seen:
                inset = (mid - here).normalized() * 0.1
                seen[key] = max(light(here.lerp(far, 0.22) + inset, n) * 0.95, light(here.lerp(far, 0.45) + inset, n) * 0.9)
            if seen[key] > old:
                v = seen[key]
                ao.data[loops[k]].color = (v, v, v, 1.0)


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
            shade = (1.0 if ao is None or mat.name.startswith(CLEAN) else 0.4 + 0.6 * ao.data[loop].color[0]) * (1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0))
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
    flare's mouth and oil under flanges and valves by themselves. Returns the materials used, for blendkit.write_tiled_materials (the lists of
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
    _open_shade(body)
    ys = [v.co.z for v in body.data.vertices]
    low, high = min(ys) if low is None else low, min(ys) + 0.5 * (max(ys) - min(ys)) if high is None else high
    return export(body, prefix, path, _weather(low, high, seed, spots["soot"], spots["oil"]))
