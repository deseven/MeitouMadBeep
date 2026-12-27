"""The armourers' works: standard parts of laced steel. An empire's smithies that have punched one small plate for its soldiers' armour for generations
were ordered to make vehicles, and made them of the same plate. The sign it is known by: THE SLAT (a long narrow plate of thick steel with rounded ends;
a panel is a row of them, laced with crossed leather ties over a leather board, a wall is rows that hang over each other), THE STRAP (a stitched band
with two rivets where it ends) and, on whatever is round, THE LAMES (broad dark bands lapping like a lobster's tail). They hang on black forged bars with
flattened ends, a round guard plate where two meet, cord where hands go.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and give
them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blendkit import reset, write_tiled_materials
    from lacedkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); seed(4)
    m = materials("steel")                                                        # "steel", "black" or "bone": the slats; the lames stay dark
    parts = []
    for x in (-6, 6):
        parts += beam(f"rail{x}", m, (x, -2.4, -19), (x, -2.4, 22), "L")          # the frame: two bars and what lies across them
    for i, z in enumerate((-13, -1, 13)):
        parts += beam(f"cross{i}", m, (-10, 0, z), (10, 0, z), "M") + node(f"plate{i}", m, (8.6, 0, z), "M", (1, 0, 0))
    parts += deck("bed", m, -9, 9, -17, -1, 2.7, frame=None) + deck("floor", m, -7, 7, -1, 12, 2.7, frame=None)     # tops at y 2.7; a cab has no floor
    parts += cab("cab", m, -8, 8, 2.7, 19.7, -1, 14)                               # floor and roof: 17 over the seats' points fits a seated rider
    parts += seat("driver", m, (0, 2.7, 4.5)) + wheel("wheel", m, (0, 2.7, 4.5), 11.5)      # at the seat's point of the .cs
    parts += wall("side", m, (9, 2.7, -17), (9, 2.7, -1), 5) + drum("fuel", m, (0, 6.9, -8.5), (1, 0, 0), 3.2, 13)
    parts += lamp("lamp", m, (0, 3.5, 19), foot=2.4) + stack("stack", m, (-6.5, 2.7, -3.4), 17)
    parts += guard("guard", m, (12, -4, 12), 5.4, 5, side=1) + mark("mark", m, Frame((-4, 10, 14)), "bars", 5, 5)
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x.material", "madbeep_x_", used, out)    # used + used2 + ... when there are several meshes

What is far or large (a ship's sides, a hold's floor) takes far=True: fewer cuts, no ties, no stitches, about a third of the triangles; ties=2 or 3 laces only
every second or third joint, which walls over 3 panels and hulls over 30 long do by themselves. A shape the kit lacks
is made of skirt (slats hanging from any line), lames (a shell over any lines), strap, plate and beam, or in their manner with Shape, _rows and _lames.

Two dark backs lie in one plane with what is beside them, which flickers where both can be seen: a shell's lining with the next band's underside, and a
vent panel's or a door's board with its side bars. Set such a part 0.05 off there.
"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

import blendkit
from blendkit import B, bake_vertex_ao, export_tiled, join, project, tiled_material as T, vary, write_tiled_materials  # noqa: F401
from formkit import V, canvas, grime, pipe, revolve, stain, sweep  # noqa: F401

PITCH = 8.0          # a panel's width in a wall or a deck
WIDE = 1.9           # a slat's share of a row
THICK = 0.5          # a slat's thickness
LAP = 1.5            # how far a row hangs over the next one
SIZES = {"S": 1.4, "M": 2.2, "L": 3.2}
UP = Vector((0, 1, 0))

_rng = random.Random(11)
_laid = []           # every slat of a row, for the marks painted over them: its middle, right, up, width, height and how far up it shows


def seed(n):
    """The hand's dice: another number bends and wears a vehicle's parts differently."""
    _rng.seed(n)


# --- materials ------------------------------------------------------------------------------------------------------------------------------

PAINTS = ("steel", "black", "bone")
SWAPPED = {"steel": "black", "black": "steel", "bone": "steel"}
STEEL, LACQUER = "armour.png", "lacquer.png"       # made by the kit when they are missing
CHIPS = {"steel": 0, "black": 1, "bone": 3}         # places on a slat's rim where the lacquer is gone


def _steel_texture():
    """The kit's bare steel: the mod's scratched steel.png made lighter, calmer and less orange, written beside it when it is missing."""
    path = os.path.join(blendkit.TEX_DIR, STEEL)
    if not os.path.exists(path):
        src = bpy.data.images.load(os.path.join(blendkit.TEX_DIR, "steel.png"))
        w, h = src.size
        rgba = np.array(src.pixels[:], dtype=np.float32).reshape(h, w, 4)
        grey = rgba[..., :3].mean(axis=2, keepdims=True)
        away = grey - grey.mean()
        level = 0.43 + np.where(away > 0, 0.42 * away / (1 + 1.1 * away), 0.75 * away)          # the scuffs and the rust stand out less
        rgba[..., :3] = np.clip(level * (1 + 0.42 * (rgba[..., :3] / np.maximum(grey, 1e-3) - 1)), 0, 0.9)
        rgba[..., 3] = 1
        blendkit.write_png(path, rgba)
        bpy.data.images.remove(src)


def _lacquer_texture():
    """Old pale lacquer: chalky, crazed by the steel's scratches, with chips down to it; written beside armour.png when it is missing."""
    path = os.path.join(blendkit.TEX_DIR, LACQUER)
    if os.path.exists(path):
        return
    src = bpy.data.images.load(os.path.join(blendkit.TEX_DIR, STEEL))
    w, h = src.size
    rgba = np.array(src.pixels[:], dtype=np.float32).reshape(h, w, 4)
    noise = np.random.default_rng(7)
    r = np.hypot(np.fft.fftfreq(h)[:, None] * h, np.fft.fftfreq(w)[None] * w)

    def cloud(low, high):       # noise of low to high waves across the tile
        n = np.fft.ifft2(np.fft.fft2(noise.standard_normal((h, w))) * ((r >= low) & (r <= high)) / np.maximum(r, 1)).real
        return n / n.std()
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))  # noqa: E731
    grey = rgba[..., :3].mean(axis=2)
    chips = 0.95 * cloud(3, 34) + 0.3 * cloud(30, 160)
    bare, rim = ease((chips - 1.85) / 0.08), ease((chips - 1.5) / 0.35)
    chalk = np.clip(0.66 + 0.055 * cloud(1, 9) + 0.015 * cloud(20, 120) + 0.45 * np.minimum(grey - grey.mean(), 0.08), 0.35, 0.85) * (1 - 0.22 * rim)
    pale = chalk[..., None] * np.array((1.0, 0.985, 0.92), dtype=np.float32)
    rgba[..., :3] = pale + (0.85 * rgba[..., :3] - pale) * bare[..., None]
    blendkit.write_png(path, rgba)
    bpy.data.images.remove(src)


def materials(paint="steel", accent="ochre", tag=""):
    """The materials every part takes, by role: paint (steel: bare scratched steel with brown stains; black: lacquer worn to the steel; bone: old chalky
    lacquer, light grey with a trace of yellow, chipped down to the steel), lame (the dark finish of what is made of lames: black lacquer, on a black vehicle dark steel), other (the finish
    of a row taken from another vehicle), accent (dull ochre, or "bone"), mark (bone paint), edge (steel worn bare), frame (black forged bars), iron
    (rivets, guard plates), raw (bare metal), deck, wood, hide (cushions), strap, tie, board (the leather behind a row), cord, rope, canvas, rubber, hole
    (what lies in the dark), lamp (a lens). tag: put behind the materials' names, when one mesh has two finishes' sets."""
    _steel_texture()
    _lacquer_texture()

    def bare(name, tint, tile=17):
        return T(name + tag, STEEL, tile, own=True, rough=0.95, tint=tint)

    def dark(name, tint, tile=19):
        return T(name + tag, STEEL, tile, own=True, rough=0.95, tint=tint)

    def lacquer(name, tint, tile=20):
        return T(name + tag, LACQUER, tile, own=True, rough=0.95, tint=tint)

    def skin(name, tint, tile=7):
        return T(name + tag, "Leatheresque_DIF.dds", tile, "Leatheresque_NML.dds", rough=0.95, tint=tint)
    issue = {"steel": lambda n: bare(n, (0.61, 0.62, 0.63)), "black": lambda n: dark(n, (0.345, 0.34, 0.335)), "bone": lambda n: lacquer(n, (0.51, 0.50, 0.495))}
    out = {
        "paint": issue[paint]("Paint"), "other": issue[SWAPPED[paint]]("Other"),
        "lame": dark("Lame", (0.53, 0.525, 0.515)) if paint == "black" else issue["black"]("Lame"),
        "accent": lacquer("Accent", (0.33, 0.285, 0.215) if accent == "ochre" else (0.51, 0.50, 0.495)),
        "mark": lacquer("Mark", (0.47, 0.465, 0.455), 14),
        "edge": bare("Edge", (0.80, 0.80, 0.79), 9),
        "frame": dark("Frame", (0.345, 0.335, 0.315), 14), "iron": dark("Iron", (0.47, 0.455, 0.435), 10), "raw": bare("Raw", (0.58, 0.575, 0.56), 12),
        "deck": dark("Deck", (0.47, 0.47, 0.465)),
        "wood": T("Wood" + tag, "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.62, 0.62, 0.61)),
        "hide": skin("Hide", (0.41, 0.415, 0.48), 14),
        "strap": T("Strap" + tag, "Leatheresque_DIF.dds", 13, None, rough=0.95, tint=(0.24, 0.24, 0.29)),
        "tie": skin("Tie", (0.20, 0.18, 0.20), 9), "board": skin("Board", (0.21, 0.20, 0.22), 11),
        "canvas": T("Canvas" + tag, "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.52, 0.55, 0.58)),
        "rope": T("Rope" + tag, "rope.png", 3, own=True, rough=0.95, tint=(0.62, 0.70, 0.82)),
        "cord": T("Cord" + tag, "rope.png", 5, own=True, rough=0.95, tint=(0.40, 0.435, 0.51)),
        "rubber": T("Rubber" + tag, "rubber.png", 8, own=True, rough=0.9),
        "hole": T("Hole" + tag, "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.36, 0.34, 0.33)),
        "lamp": T("Lamp" + tag, "Scratch_C_82.dds", 9, None, rough=0.4, tint=(1.0, 0.92, 0.78)),
    }
    for key, chips in (("paint", CHIPS[paint]), ("other", CHIPS[SWAPPED[paint]]), ("accent", 3)):
        out[key]["chips"] = chips
    for key, pale in (("paint", paint == "bone"), ("accent", accent != "ochre")):
        out[key]["pale"] = pale
    return out


def _mat(m, mat):
    return m[mat] if isinstance(mat, str) else mat


# --- where a part sits ----------------------------------------------------------------------------------------------------------------------

class Frame:
    """Where a part sits: a point, the way it faces and its up. A flat part stands on it: its back lies in the frame's plane, it grows outward."""

    def __init__(self, at, out=(0, 0, 1), up=(0, 1, 0)):
        self.at, self.out = V(at), V(out).normalized()
        up = V(up)
        if abs(up.normalized().dot(self.out)) > 0.999:
            up = V((0, 0, 1)) if abs(self.out.y) > 0.9 else V((0, 1, 0))
        self.right = up.cross(self.out).normalized()      # to the right for who looks at it
        self.up = self.out.cross(self.right).normalized()

    def p(self, u=0.0, v=0.0, w=0.0):
        """The game point u to the right, v up and w out of the frame."""
        return tuple(self.at + self.right * u + self.up * v + self.out * w)

    def move(self, u=0.0, v=0.0, w=0.0):
        return Frame(self.p(u, v, w), self.out, self.up)

    def turn(self, degrees):
        """Rolled about the way it faces, counter-clockwise for who looks at it."""
        a = math.radians(degrees)
        return Frame(self.at, self.out, self.up * math.cos(a) - self.right * math.sin(a))


WORLD = Frame((0, 0, 0))         # its right, up and out are the game's x, y and z


# --- the builder ----------------------------------------------------------------------------------------------------------------------------

class Shape:
    """Faces in a frame's own axes (right, up, out), as one object. Its pieces (new) have a shade and a cut of the texture each; its points
    carry dirt (1 clean) and rust (0 none), its faces a material and a shade."""

    def __init__(self, name, frame=WORLD):
        self.name, self.frame, self.v, self.f, self.dirt, self.rust, self.uv = name, frame, [], [], [], [], {}
        self.new()

    def new(self, shade=1.0):
        self.shade, self.shift = shade, (_rng.random(), _rng.random())
        return self

    def add(self, points, dirt=1.0, rust=0.0):
        n = len(self.v)
        self.v += [Vector(p) for p in points]
        self.dirt += [dirt] * (len(self.v) - n)
        self.rust += [rust] * (len(self.v) - n)
        return list(range(n, len(self.v)))

    def face(self, idx, mat, shade=1.0):
        self.f.append((tuple(idx), mat, shade * self.shade, self.shift))

    def loft(self, a, b, mat, shade=1.0, closed=True):
        """The wall between two rings of the same count: outward for counter-clockwise rings, the one further back first. mat, shade: one or one a side."""
        n = len(a)
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            self.face((a[k], a[j], b[j], b[k]), mat[k] if isinstance(mat, list) else mat, shade[k] if isinstance(shade, list) else shade)

    def cap(self, ring, mat, shade=1.0, back=False, holes=()):
        """Fills a ring, facing out, or back; holes: rings left out (then, and for hollow outlines, holes=[] draws triangles)."""
        if holes == ():
            self.face(ring[::-1] if back else ring, mat, shade)
            return
        loops = [list(ring), *map(list, holes)]
        flat = [i for loop in loops for i in loop]
        normal = sum(((self.v[a] - self.v[ring[0]]).cross(self.v[b] - self.v[ring[0]]) for a, b in zip(ring[1:], ring[2:])), Vector())
        for t in tessellate_polygon([[self.v[i] for i in loop] for loop in loops]):
            a, b, c = (flat[k] for k in t)
            n = (self.v[b] - self.v[a]).cross(self.v[c] - self.v[a])
            if n.length > 1e-7:
                self.face((a, b, c) if (n.dot(normal) > 0) != back else (a, c, b), mat, shade)

    def bar(self, a, b, across, up, mat, shade=1.0, taper=1.0, ends=True):
        """A squared bar from a to b with the half sections across and up (vectors); taper: its size at b."""
        r = [self.add([p + (across * i + up * j) * k for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) for p, k in ((V(a), 1), (V(b), taper))]
        if across.cross(up).dot(V(b) - V(a)) < 0:
            r = [q[::-1] for q in r]
        self.loft(*r, mat, shade)
        if ends:
            self.cap(r[0], mat, shade, back=True)
            self.cap(r[1], mat, shade)

    def stud(self, at, out, mat, r=0.3, h=None, n=6):
        """A low rivet head at a point of a surface that faces out."""
        out = out.normalized()
        x = out.cross(UP if abs(out.y) < 0.9 else Vector((0, 0, 1))).normalized()
        y, h = out.cross(x), 0.55 * r if h is None else h
        ring = lambda k, w: [at + (x * math.cos(q) + y * math.sin(q)) * (r * k) + out * w for q in (math.tau * i / n for i in range(n))]  # noqa: E731
        low, top = self.add(ring(1.0, -0.04), 0.65), self.add(ring(0.62, h))
        self.loft(low, top, mat)
        self.cap(top, mat, 1.1)

    def build(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([B(self.frame.p(*p)) for p in self.v], [], [f[0] for f in self.f])
        mats = []
        for f in self.f:
            if f[1] not in mats:
                mats.append(f[1])
                me.materials.append(f[1])
        me.polygons.foreach_set("material_index", [mats.index(f[1]) for f in self.f])
        me.attributes.new("shade_delta", "FLOAT", "FACE").data.foreach_set("value", [f[2] - 1 for f in self.f])
        me.attributes.new("uv_shift", "FLOAT2", "FACE").data.foreach_set("vector", [c for f in self.f for c in f[3]])
        me.attributes.new("dirt", "FLOAT", "POINT").data.foreach_set("value", self.dirt)
        me.attributes.new("rust", "FLOAT", "POINT").data.foreach_set("value", self.rust)
        own = me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER").data
        for poly, f in zip(me.polygons, self.f):
            pts, n = [self.v[i] for i in f[0]], Vector()
            for i, p in enumerate(pts):
                n += p.cross(pts[(i + 1) % len(pts)])
            for loop, i in zip(poly.loop_indices, f[0]):
                q = self.uv.get(i)
                own[loop].vector = (q[0] / f[1]["tile"], q[1] / f[1]["tile"], 1.0) if q else (*project(self.v[i], n, f[1]["tile"]), 1.0)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


def _worn(n, share=0.3):
    """Which of n sides of an edge are worn bright: a few short stretches."""
    out, on = [], False
    for _ in range(n):
        on = _rng.random() < (0.45 if on else share * 0.75)
        out.append(on)
    return out


# --- the slat and its rows ------------------------------------------------------------------------------------------------------------------

def _slat(s, m, at, right, up, w, h, mat, thick=THICK, far=False, bend=0.14, share=0.12, dent=1.0, hidden=False, lapped=False, whole=False):
    """One slat, the middle of its back at `at` (the shape's axes): its ends rounded with four straight cuts each (far: three), both a little bent
    out, its sides slanting to a worn rim, its face beaten, brown at its foot and round its ties. hidden: its head lies under another row, lapped: its left
    side under the next slat; whole: with all of its back."""
    j = lambda d: _rng.uniform(-d, d)  # noqa: E731
    out, x, y = right.cross(up), w / 2, h / 2
    s.new(_rng.uniform(0.80, 1.08))
    end = [(-1, 0.34), (-0.42, 0.0), (0.42, 0.0), (1, 0.34)] if far else [(-1, 0.44), (-0.68, 0.12), (0.0, 0.0), (0.68, 0.12), (1, 0.44)]
    pts = []
    for e in (-1, 1):
        pts += [(-e * x * u * (1 if abs(u) == 1 else _rng.uniform(0.86, 1.14)) + (j(0.12) if u == 0 else 0), e * (y - d * w * _rng.uniform(0.75, 1.3)) + j(0.05)) for u, d in end]
        if not far:         # halfway up its side
            pts.append((-e * x * _rng.uniform(0.97, 1.0), j(0.05 * h)))
    n, half, low, top = len(pts), len(pts) // 2, [], []
    for u, v in pts:
        o, k = (-0.1 if hidden and v > 0 else bend) * (abs(v) / y) ** 3 + (0 if far else j(0.05)), 0.17 + (0 if far else j(0.05))
        low.append(at + right * u + up * v + out * (o - 0.04))
        top.append(at + right * (u - math.copysign(min(k, abs(u)), u)) + up * (v - math.copysign(min(k, abs(v)), v)) + out * (o + thick))
    a, b = s.add(low, 0.72, 0.5), s.add(top, 0.96)
    for i, k, (u, v) in zip(a, b, pts):
        s.uv[i], s.uv[k] = (u * (1 + 0.6 / x), v * (1 + 0.6 / y)), (u, v)
    for i, (u, v) in zip(b, pts):
        s.rust[i] = _rng.uniform(0.0, 0.15) if abs(v) < 0.2 * h else _rng.uniform(0.3, 0.85) if v < 0 else _rng.uniform(0.0, 0.25)
    worn = _worn(n, max(share, 0.13 * mat.get("chips", 0)))
    for k in range(n):
        if lapped and (k >= n - 1 if far else k >= n - 2 or k == n - 1):
            continue
        s.face((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]), m["edge"] if worn[k] else mat, _rng.uniform(0.72, 0.95) if worn[k] else 1.14)
    for q in (a,) if whole else (a[:half if far else half - 1], a[half:n if far else n - 1])[:1 if hidden else 2]:         # past the board its back shows
        s.face(q[::-1], mat, 0.75)
    if far:
        s.cap(b, mat)
        return
    c, d = s.add([at + right * j(0.2 * w) + up * (e * h * _rng.uniform(0.16, 0.3)) + out * (thick + dent * _rng.choice((-0.15, -0.09, -0.04, 0.05, 0.1))) for e in (-1, 1)])
    s.rust[c], s.rust[d], s.dirt[c] = _rng.uniform(0.05, 0.4), _rng.uniform(0.0, 0.15), 0.97
    for i, e in ((c, -0.23), (d, 0.23)):
        s.uv[i] = (0.0, e * h)
    r, q = b[5], b[11]           # the middles of the right and the left side
    for tri in ((b[0], b[1], c), (b[1], b[2], c), (b[2], b[3], c), (b[3], b[4], c), (b[4], r, c), (r, d, c), (r, b[6], d), (b[6], b[7], d), (b[7], b[8], d), (b[8], b[9], d), (b[9], b[10], d),
                (b[10], q, d), (q, c, d), (q, b[0], c)):
        s.face(tri, mat)
    for _ in range(mat.get("chips", 0)):           # lacquer gone from the rim down to the steel
        k = _rng.choice((0, 1, 2, 3, 0, 1, 2, 3, 6, 7, 8, 9))
        p0, p1, mid = s.v[b[k]], s.v[b[k + 1]], s.v[c if k < 5 else d]
        i, e, lift = _rng.uniform(0, 0.35), _rng.uniform(0.6, 1.0), out * 0.05
        p0, p1 = p0.lerp(p1, i), p0.lerp(p1, e)
        f = s.add([p0 + lift, p1 + lift, p1.lerp(mid, _rng.uniform(0.05, 0.2)) + lift, p0.lerp(p1, 0.45).lerp(mid, _rng.uniform(0.15, 0.4)) + lift, p0.lerp(mid, _rng.uniform(0.02, 0.15)) + lift], 0.9, _rng.uniform(0.1, 0.6))
        s.face(f, m["edge"], _rng.uniform(0.55, 0.8))


def _tie(s, at, along, up, out, mat, length=1.7, wide=0.3, high=0.2):
    """One end-to-end leather tie over a joint: a strip bent over it, its ends drawn down onto the slats."""
    side = out.cross(along).normalized() * (wide / 2)
    a, c, b = at - along * (length / 2) - out * 0.03, at + out * high, at + along * (length / 2) - out * 0.03
    j = along * _rng.uniform(-0.14, 0.14) * length
    i = s.add([a - side * 0.85 - j, c - side, b - side * 0.7 + j, a + side * 0.7 + j, c + side, b + side * 0.85 - j])
    for f in ((0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 1), (3, 4, 5)):
        s.face([i[k] for k in f], mat)


def _cross(s, at, along, up, out, mat, size=1.0):
    """Two ties crossed over a joint."""
    s.new(_rng.uniform(0.8, 1.1))
    for k in (-1, 1):
        a = math.radians(k * _rng.uniform(11, 27) + _rng.uniform(-3, 3))
        d = along * math.cos(a) + up * math.sin(a)
        _tie(s, at + up * _rng.uniform(-0.08, 0.08), d, up, out, mat, size * _rng.uniform(1.25, 2.0), size * _rng.uniform(0.27, 0.40), 0.10 if k < 0 else 0.18)


def _along(path, t):
    """The point t units along a line of points."""
    for a, b in zip(path, path[1:]):
        d = (b - a).length
        if t <= d or b is path[-1]:
            return a + (b - a) * (t / max(d, 1e-9))
        t -= d


def _length(path):
    return sum((b - a).length for a, b in zip(path, path[1:]))


def _shifted(path, up, d):
    """A line of points moved outward (to the right of who walks it with up over the head) by d."""
    if abs(d) < 1e-6:
        return list(path)
    out = []
    closed = (path[0] - path[-1]).length < 1e-6
    for i, p in enumerate(path):
        before = path[i - 1] if i else path[-2] if closed else None
        after = path[i + 1] if i + 1 < len(path) else path[1] if closed else None
        ns = [(b - a).cross(up).normalized() for a, b in ((before, p), (p, after)) if a is not None and b is not None]
        n = ns[0] if len(ns) == 1 else (ns[0] + ns[1]) / max(0.35, 1 + ns[0].dot(ns[1]))
        out.append(p + n * d)
    return out


def _rows(s, m, path, height, mat, rows=None, up=UP, flare=0.0, ties=True, far=False, wide=WIDE, board=True, base=0.3, mats=None, missing=0.015, lift=0.35, roll=5.0, swap=0.035, margin=0.7,
          dent=1.0, share=0.12, lines=(0.26, 0.74), phase=0):
    """Rows of slats on a line of points along their feet (the shape's axes; outside is to the right of who walks it), the upper lapping over the
    lower, height high in all; flare: how far the foot stands out; base: how far their backs stand off the line; mats {row: material}, 0 the top;
    ties: laced at every joint (True), at every second or third (2, 3, the count starting at phase) or not at all."""
    path = [V(p) for p in path]
    rows = rows or max(1, round((height - 0.5) / 6.3))
    h = (height + LAP * (rows - 1)) / rows
    wide = min(wide, 0.55 * h)
    n = max(1, round(_length(path) / (wide * (1.25 if far else 1))))
    lean = lambda v: base + flare * (1 - v / height) ** 1.4 if flare else base  # noqa: E731
    closed = (path[0] - path[-1]).length < 1e-6
    if board:
        s.new()
        edges = []
        for v, w in ((margin, 0.0), (margin, 0.26), (height - margin, 0.26), (height - margin, 0.0)):
            edges.append(s.add([p + up * v for p in _shifted(path, up, lean(v) - base + w)], 0.8))
        for a, b in zip(edges, edges[1:] + edges[:1]):
            s.loft(a, b, m["board"], closed=False)
        if not closed:
            s.face([q[0] for q in edges], m["board"])
            s.face([q[-1] for q in edges][::-1], m["board"])
    for r in range(rows - 1, -1, -1):
        top = height - r * (h - LAP)
        low, colour = top - h, _mat(m, (mats or {}).get(r, mat))
        tuck = lift if rows > 1 else 0.6 * lift
        inner, outer = _shifted(path, up, lean(top)), _shifted(path, up, lean(max(0.0, low)) + tuck)
        put = []
        for i in range(n):
            ends = [[_along(q, _length(q) * (i + e) / n) + up * v for e in (0, 1)] for q, v in ((outer, low), (inner, top))]
            a, b = (ends[0][0] + ends[0][1]) / 2, (ends[1][0] + ends[1][1]) / 2
            u, x = (b - a).normalized(), ((ends[0][1] - ends[0][0]) + (ends[1][1] - ends[1][0]))
            pitch = x.length / 2
            x = (x - u * x.dot(u)).normalized()
            turn = math.radians(roll * _rng.uniform(0.6, 1.4))
            z = x.cross(u)
            x = x * math.cos(turn) + z * math.sin(turn)
            tilt = math.radians(_rng.uniform(-1.1, 1.1))
            u, x = u * math.cos(tilt) + x * math.sin(tilt), x * math.cos(tilt) - u * math.sin(tilt)
            hh = h * _rng.uniform(0.965, 1.03)
            c = (a + b) / 2 + u * _rng.uniform(-0.08, 0.08)
            gone = not far and rows * n > 5 and 0 < i < n - 1 and _rng.random() < missing
            if not gone:
                _slat(s, m, c, x, u, pitch * 1.05, hh, m["other"] if mat == "paint" and _rng.random() < swap else colour, far=far, dent=dent, share=share, hidden=r > 0, lapped=i > 0 and roll > 0, whole=not closed and i in (0, n - 1))
                f = s.frame
                turned = [f.right * q.x + f.up * q.y + f.out * q.z for q in (x, u)]
                _laid.append((V(f.p(*c)), *turned, pitch, hh, hh / 2 - (LAP if r else 0)))
            put.append((c, x, u, pitch, gone))
        if ties and not far:
            seen = h if r == 0 else h - LAP
            for i in range(n if closed else n - 1):
                (c, x, u, p, g), (c2, x2, _, p2, g2) = put[i], put[(i + 1) % n]
                if g or g2 or (i + phase) % int(ties):
                    continue
                for v in lines:
                    at = (c + x * (p / 2) + c2 - x2 * (p2 / 2)) / 2 + u * (seen * v - h / 2 + _rng.uniform(-0.1, 0.1))
                    d = (c2 - c).normalized()
                    o = d.cross(u).normalized()
                    _cross(s, at + o * (THICK + 0.05), d, u, o, m["tie"], pitch / 1.9)
    return s


# --- the strap ------------------------------------------------------------------------------------------------------------------------------

def _band(s, m, pts, outs, side, width=1.6, thick=0.22, mat=None, stitch=True, closed=False, deep=0.3):
    """A leather band along points of a surface (outs: the way it faces at each), width along side (one direction)."""
    s.new(_rng.uniform(0.88, 1.08))
    mat, side = mat or m["strap"], side.normalized()
    pts = [V(p) for p in pts]
    if closed:
        pts, outs = pts + pts[:1], list(outs) + list(outs[:1])
    run, t = [0.0], 0.0
    for a, b in zip(pts, pts[1:]):
        t += (b - a).length
        run.append(t)
    lines = []
    for e, h, dirt in ((-0.5, -deep, 0.6), (-0.46, thick * 0.75, 0.85), (-0.33, thick, 1.0), (0.33, thick, 1.0), (0.46, thick * 0.75, 0.85), (0.5, -deep, 0.6)):
        wave = [_rng.uniform(-0.05, 0.05) for _ in pts]
        i = s.add([p + side * (e * width + q) + o * h for p, o, q in zip(pts, outs, wave)], dirt)
        for k, u in zip(i, run):
            s.uv[k] = (u, e * width)
        lines.append(i)
    flip = (pts[1] - pts[0]).cross(side).dot(outs[0]) < 0
    for a, b in zip(lines, lines[1:]):
        s.loft(*((b, a) if flip else (a, b)), mat, closed=False)
    if stitch:
        for e in (-0.4, 0.4):
            for (a, oa), (b, ob) in zip(zip(pts, outs), zip(pts[1:], outs[1:])):
                d, k = b - a, max(1, round((b - a).length / 0.95))
                for i in range(k):
                    p, q, o = a + d * ((i + 0.25) / k), a + d * ((i + 0.72) / k), (oa + ob).normalized() * (thick + 0.02)
                    f = s.add([p + side * (e * width - 0.035) + o, q + side * (e * width - 0.035) + o, q + side * (e * width + 0.035) + o, p + side * (e * width + 0.035) + o])
                    s.face(f[::-1] if flip else f, m["cord"], 0.5)


def strap(name, m, points, out, width=1.6, side=None, rivets="end", mat=None, stitch=True, closed=False):
    """The strap: a broad stitched leather band along game points on a body, two big rivets where it ends (rivets "end", "both" or None). out: the
    way it faces, one direction or one a point; side: the direction of its width (default: square to both)."""
    s = Shape(name)
    pts = [V(p) for p in points]
    outs = [V(out).normalized()] * len(pts) if isinstance(out[0], (int, float)) else [V(o).normalized() for o in out]
    side = V(side) if side is not None else outs[0].cross(pts[1] - pts[0])
    _band(s, m, pts, outs, side, width, mat=_mat(m, mat) if mat else None, stitch=stitch, closed=closed)
    for a, b, o in ([(pts[0], pts[1], outs[0])] if rivets else []) + ([(pts[-1], pts[-2], outs[-1])] if rivets == "both" else []):
        for e in (-0.24, 0.24):
            s.stud(a + (b - a).normalized() * 0.7 + side.normalized() * (e * width) + o * 0.2, o, m["iron"], 0.17 * width)
    return [s.build()]


# --- bars and guard plates ------------------------------------------------------------------------------------------------------------------

def _oval(k, wide=1.0, high=1.0):
    x, y = 0.52 * k * wide, 0.45 * k * high
    return [(x, 0), (0.56 * x, y), (-0.56 * x, y), (-x, 0), (-0.56 * x, -y), (0.56 * x, -y)]


def beam(name, m, a, b, size="M", up=(0, 1, 0), ends="flat", mat="frame"):
    """The standard forged bar from a to b, slightly oval, its broad faces up and down (up). ends: flat (beaten flat and rounded), none (it ends in a
    guard plate or a panel)."""
    mat, d = _mat(m, mat), V(b) - V(a)
    length, k = d.length, SIZES.get(size, size)
    s = Shape(name, Frame(a, d, up))
    s.new(_rng.uniform(0.9, 1.08))
    e, t = 0.02 * k, min(1.15 * k, 0.3 * length)
    rows = [(0.0, 1, 1), (length, 1, 1)] if ends == "none" else [
        (0.0, 0.72, 0.42), (0.3 * k, 1.16, 0.52), (t, 1, 1), (length - t, 1, 1), (length - 0.3 * k, 1.16, 0.52), (length, 0.72, 0.42)]
    rings = [s.add([(x + _rng.uniform(-e, e), y + _rng.uniform(-e, e), w) for x, y in _oval(k, p, q)]) for w, p, q in rows]
    for r, (w, _, _) in zip(rings, rows):
        for i, q in enumerate(r):
            s.uv[q] = (w, 0.6 * k * abs(i - 3))
    shades = [_rng.uniform(0.86, 1.12) for _ in range(6)]
    for i, (p, q) in enumerate(zip(rings, rings[1:])):
        s.loft(p, q, mat, [c * (1.12 if len(rings) > 2 and i != 2 else 1) for c in shades])
    s.cap(s.add([s.v[i] for i in rings[0]]), mat, back=True)
    s.cap(s.add([s.v[i] for i in rings[-1]]), mat)
    return [s.build()]


def node(name, m, at, size="M", out=(0, 0, 1), up=(0, 1, 0), wedge=True, mat="iron", **_):
    """The guard plate where bars meet: a thick round plate on the bar that runs along out, a wedge driven through the bar before it."""
    k, mat = SIZES.get(size, size), _mat(m, mat)
    s = Shape(name, Frame(at, out, up))
    s.new(_rng.uniform(0.9, 1.05))
    n, r, t = 12, 1.02 * k, 0.2 * k
    ring = lambda q, w: s.add([(r * q * math.cos(a) * (1 + 0.035 * math.cos(4 * a)), r * q * math.sin(a) * (1 + 0.035 * math.cos(4 * a)), w) for a in (math.tau * (i + 0.5) / n for i in range(n))])  # noqa: E731
    a, b, c = ring(1.0, -t), ring(1.0, 0.55 * t), ring(0.86, t)
    s.cap(a, mat, 0.9, back=True)
    s.loft(a, b, mat, 0.9)
    s.loft(b, c, mat, [_rng.uniform(1.0, 1.35) for _ in range(n)])
    s.cap(c, mat)
    if wedge:
        w = t + 0.17 * k
        s.bar(V((-0.86 * k, 0.03 * k, w)), V((0.80 * k, -0.02 * k, w)), Vector((0, 0.15 * k, 0)), Vector((0, 0, 0.17 * k)), m["raw"], 0.85, 0.7)
    return [s.build()]


def knee(name, m, corner, along, up=(0, 1, 0), size=4.0, thick=0.9, mat="frame"):
    """The bracket in the corner between two parts, one leaving it along, the other up: a forged bar bent in a curve between two rounded feet; size: its
    legs."""
    a, b, k, mat = V(along).normalized(), V(up).normalized(), size, _mat(m, mat)
    s = Shape(name, Frame(V(corner) - a.cross(b) * (thick / 2), a.cross(b), b))
    s.new(_rng.uniform(0.9, 1.1))
    t = 0.2 * k
    inner = [(1.0, 0.16), (0.62, 0.22), (0.4, 0.4), (0.22, 0.62), (0.16, 1.0)]
    outer = [(1.0, 0.0), (0.45, 0.0), (0.16, 0.16), (0.0, 0.45), (0.0, 1.0)]
    r = [s.add([(k * x, k * y, w) for x, y in line]) for line, w in ((outer, 0), (outer, thick), (inner, thick), (inner, 0))]
    for p, q, c in ((r[0], r[1], 0.9), (r[1], r[2], 1.0), (r[2], r[3], 1.1), (r[3], r[0], 0.9)):
        s.loft(q, p, mat, c, closed=False)
    s.face([q[0] for q in r], mat)
    s.face([q[-1] for q in r][::-1], mat)
    for w, o, x, y in ((thick, 1, 0.86, 0.09), (0, -1, 0.09, 0.86)):
        s.stud(V((k * x, k * y, w)), Vector((0, 0, o)), m["iron"], 0.07 * k)
    return [s.build()]


def grip(name, m, a, b, radius=0.8, turns=None):
    """Cord wound round a bar from a to b, where hands go; radius: the cord's own. turns: how many of its turns stand proud (default one in 1.3)."""
    d = V(b) - V(a)
    s, n = Shape(name, Frame(a, d)), 6
    turns = max(1, round(d.length / 1.3)) if turns is None else turns
    s.new(_rng.uniform(0.9, 1.05))
    rings = []
    for i in range(2 * turns + 1):
        r, w = radius * (0.9 if i % 2 == 0 else 1.0), d.length * i / (2 * turns)
        ring = s.add([(r * math.cos(q), r * math.sin(q), w) for q in (math.tau * k / n for k in range(n + 1))], 0.72 if i % 2 == 0 else 1.0)
        for k, q in enumerate(ring):
            s.uv[q] = (k * radius * 1.05, w + 0.06 * k)         # its turns climb
        rings.append(ring)
    s.cap(rings[0][:-1], m["cord"], back=True)
    for p, q in zip(rings, rings[1:]):
        s.loft(p, q, m["cord"], closed=False)
    s.cap(rings[-1][:-1], m["cord"])
    return [s.build()]


# --- lames ----------------------------------------------------------------------------------------------------------------------------------

def _facing(lines, closed=False):
    """The outward direction at each point of a shell of lines: away from the middle of its line."""
    out = []
    for i, line in enumerate(lines):
        a, b, n = lines[max(0, i - 1)], lines[min(len(lines) - 1, i + 1)], len(line)
        mid, row = sum(line, Vector()) / n, []
        for k, p in enumerate(line):
            p0, p1 = (line[(k - 1) % (n - 1)], line[(k + 1) % (n - 1)]) if closed else (line[max(0, k - 1)], line[min(n - 1, k + 1)])
            q = (p1 - p0).cross(b[k] - a[k])
            q = q.normalized() if q.length > 1e-9 else (p - mid).normalized()
            row.append(q if q.dot(p - mid) >= 0 else -q)
        out.append(row)
    return out


def _lames(s, m, lines, mat, way=1, thick=0.45, lift=0.4, over=0.55, far=False, outs=None, closed=False, mats=None, crown=0.05, lining=None):
    """Broad bands between successive lines of points (all of one count), lapping like a lobster's tail: way 1: each free edge looks to the last
    line, -1: to the first. outs: the shell's outward directions [line][point]; closed: the lines are rings, their last point their first again;
    mats {band: material}; lining: a material for the shell's inner side (open below or behind)."""
    lines = [[V(p) for p in line] for line in lines]
    outs = outs or _facing(lines, closed)
    for i in range(len(lines) - 1):
        a, b, na, nb = lines[i], lines[i + 1], outs[i], outs[i + 1]
        flip = (a[1] - a[0]).cross(b[0] - a[0]).dot(na[0] + na[1]) < 0
        if way < 0:
            a, b, na, nb, flip = b, a, nb, na, not flip
        colour = _mat(m, (mats or {}).get(i, mat))
        s.new(_rng.uniform(0.84, 1.06))
        rows, run, wave = [[] for _ in range(6)], 0.0, 0.0
        for k, (p, q, o, e) in enumerate(zip(a, b, na, nb)):
            d = q - p
            length = max(1e-6, d.length)
            d, run = d / length, run + ((p - a[k - 1]).length if k else 0)
            if closed and k == len(a) - 1:
                for row in rows:
                    row.append((*row[0][:3], (run, row[0][3][1])))
                continue
            wave = 0.6 * wave + _rng.uniform(-0.06, 0.06)
            hop, out = over + wave, 0.0 if far else _rng.uniform(-0.05, 0.05)
            mid = (o + e).normalized() if (o + e).length > 1e-6 else o
            for row, (pt, dirt, rust, v) in zip(rows, (
                    (p + o * 0.02, 0.7, 0.4, 0), (p.lerp(q, 0.5) + mid * (0.5 * (lift + thick) + crown + out), 1.0, _rng.uniform(0, 0.25), 0.5 * length),
                    (q + d * (hop - 0.15 - _rng.uniform(0, 0.08)) + e * (lift + thick + out), 1.0, _rng.uniform(0.05, 0.6), length + hop - 0.18), (q + d * hop + e * (lift + thick - 0.15 + out), 1.0, 0.1, length + hop),
                    (q + d * hop - e * 0.04, 0.55, 0.5, length + hop + 0.6), (q - e * 0.04, 0.5, 0.5, length + 2 * hop))):
                row.append((pt, dirt, rust, (run, v)))
        free = i == (len(lines) - 2 if way > 0 else 0)         # the last one, open below
        rows = ([rows[0], rows[2], rows[4]] if far else rows[:5]) + rows[5:] * free
        idx = []
        for row in rows:
            ring = []
            for pt, dirt, rust, uv in row:
                ring += s.add([pt], dirt, rust)
                s.uv[ring[-1]] = uv
            idx.append(ring)
        n = len(a) - 1
        bevel = [_rng.uniform(1.05, 1.5) for _ in range(n)]
        for r, (p, q) in enumerate(zip(idx, idx[1:])):
            last, rim = r >= (1 if far else 3), r == 2 and not far
            s.loft(*((q, p) if flip else (p, q)), colour, bevel if rim else 0.8 if last else 1.0, closed=False)
        if not closed:
            e0, e1 = [r[0] for r in idx], [r[-1] for r in idx]
            s.face(e0[::-1] if flip else e0, colour, 0.8)
            s.face(e1 if flip else e1[::-1], colour, 0.8)
    if lining:
        s.new()
        idx = [s.add([p - o * 0.04 for p, o in zip(line, row)], 0.7) for line, row in zip(lines, outs)]
        flip = (lines[0][1] - lines[0][0]).cross(lines[1][0] - lines[0][0]).dot(outs[0][0] + outs[0][1]) < 0
        for p, q in zip(idx, idx[1:]):
            s.loft(*((p, q) if flip else (q, p)), _mat(m, lining), 0.8, closed=False)


def _arch(z, x0, x1, y, rise, n=8, flat=0.72):
    """A low arch over x at z, from its foot at x1 over its crown y + rise to its foot at x0."""
    out = []
    for k in range(n + 1):
        a = math.pi * k / n
        c, q = math.cos(a), max(0.0, math.sin(a))
        out.append(V(((x0 + x1) / 2 + (x1 - x0) / 2 * math.copysign(abs(c) ** flat, c), y + rise * q ** flat, z)))
    return out


def lames(name, m, lines, mat="lame", way=1, middle=None, far=False, lining="board", closed=False, mats=None, thick=0.45, lift=0.4, over=0.55):
    """A shell of lames over lines of game points (all of one count, from one end of the body to the other): each band between two lines laps over the
    next one. way 1: the free edges look to the last line, -1: to the first; middle: the index of a line from which they look both ways (lay a strap
    over it). For a prow, a back, a shoulder."""
    s = Shape(name)
    kw = dict(far=far, lining=lining, closed=closed, thick=thick, lift=lift, over=over, mats=mats)
    lines = [[V(p) for p in line] for line in lines]
    if middle is None:
        _lames(s, m, lines, mat, way, **kw)
    else:
        outs = _facing(lines, closed)
        _lames(s, m, lines[middle:], mat, 1, outs=outs[middle:], **kw)
        _lames(s, m, lines[:middle + 1], mat, -1, outs=outs[:middle + 1], **kw)
    return [s.build()]


def _over(name, m, line, outs, side, lift=0.75, width=1.7, rivets=True):
    """A strap laid over a line of a shell."""
    s = Shape(name)
    pts = [p + o * lift for p, o in zip(line, outs)]
    _band(s, m, pts, outs, V(side), width, deep=lift + 0.05)
    for i, j in ((0, 1), (-1, -2)) if rivets else ():
        for e in (-0.24, 0.24):
            s.stud(pts[i] + (pts[j] - pts[i]).normalized() * 0.55 + V(side) * (e * width) + outs[i] * 0.2, outs[i], m["iron"], 0.16 * width)
    return [s.build()]


# --- plates and panels ----------------------------------------------------------------------------------------------------------------------

def plate(name, m, frame, w, h, thick=0.6, mat="paint", rivets=True, **_):
    """A single broad plate with uneven rounded corners, two rivets at each end: a patch, a lid, a sign."""
    s, mat = Shape(name, frame), _mat(m, mat)
    s.new(_rng.uniform(0.86, 1.06))
    c = min(1.6, 0.3 * min(w, h))
    j = lambda d: _rng.uniform(-d, d)  # noqa: E731
    pts = []
    for x, y, turn in ((1, -1, 0), (1, 1, 1), (-1, 1, 0), (-1, -1, 1)):
        q = [(x * (w / 2 - c), y * h / 2), (x * (w / 2 - 0.3 * c), y * (h / 2 - 0.3 * c)), (x * w / 2, y * (h / 2 - c))]
        pts += [(a + j(0.1), b + j(0.1)) for a, b in (q[::-1] if turn else q)]
    a = s.add([(u, v, 0) for u, v in pts], 0.75, 0.4)
    b = s.add([(u, v, thick - 0.15 + j(0.05)) for u, v in pts], 0.9, 0.5)
    d = s.add([(u - math.copysign(0.2, u), v - math.copysign(0.2, v), thick) for u, v in pts])
    for i in d:
        s.rust[i] = _rng.uniform(0, 0.5)
    s.cap(a, mat, 0.8, back=True)
    s.loft(a, b, mat, 0.88)
    s.loft(b, d, mat, [_rng.uniform(1.0, 1.25) for _ in range(12)])
    mid = s.add([(j(0.15 * w), j(0.15 * h), thick + _rng.choice((-0.12, 0.1)))])[0]
    for i in range(12):
        s.face((d[i], d[(i + 1) % 12], mid), mat)
    if rivets:
        for x in (-1, 1):
            for y in (-1, 1):
                s.stud(V((x * (w / 2 - 0.9), y * 0.22 * h, thick)) if w >= h else V((x * 0.22 * w, y * (h / 2 - 0.9), thick)), Vector((0, 0, 1)), m["iron"], 0.26)
    return [s.build()]


def panel(name, m, frame, w=PITCH, h=PITCH, kind="plain", mat="paint", far=False, rows=None, ties=True, joint=False, mats=None, belt=None, phase=0, **_):
    """The standard panel: rows of slats laced over a dark leather board on two battens, the lowest hanging free. kind: plain; vent (thick slanted
    lames over a dark opening); slit (a viewing slit right through, under a visor); hatch (a door leaf with two strap hinges and a bound lever);
    grating (forged bars, open behind). far: fewer cuts, no ties and rivets, for the big ships; rows: how many (one to 8.5 high, two to 14);
    ties: True laces every joint, 2 or 3 every second or third (phase: where the count starts), False none; joint: over its right edge too (wall's); mats {row: material}, 0 the top; belt: a strap over the row, at that share of the height."""
    s = Shape(name, frame)
    x, y = w / 2, h / 2
    foot = lambda v, e=0.0: [(-x + e, v, 0), (x - e, v, 0)]  # noqa: E731
    parts = []
    if kind in ("plain", "hatch"):
        door = 0.55 if kind == "hatch" else 0.0
        _rows(s, m, foot(-y + door, door), h - 2 * door, mat, rows, far=far, ties=ties if kind == "plain" else False, mats=mats, base=0.3 + 0.3 * bool(door), lift=0.35 if not door or h > 8.5 else 0.1, phase=phase)
        if joint and ties and not far and kind == "plain" and (round(w / WIDE) - 1 + phase) % int(ties) == 0:
            r = rows or max(1, round((h - 0.5) / 6.3))
            hs = (h + LAP * (r - 1)) / r
            for i in range(r):
                top = y - i * (hs - LAP)
                for v in (0.26, 0.74):
                    seen = hs if i == 0 else hs - LAP
                    _cross(s, V((x, top - hs + seen * v + _rng.uniform(-0.1, 0.1), 0.3 + THICK + 0.22)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), m["tie"])
        if door:
            k = 0.45
            for a, b, o, u in (((-x + k, -y - 0.3), (-x + k, y + 0.3), 1, 0), ((x - k, -y - 0.3), (x - k, y + 0.3), 1, 0), ((-x, y - k), (x, y - k), 0, 1), ((-x, -y + k), (x, -y + k), 0, 1)):
                s.new(_rng.uniform(0.9, 1.1))
                s.bar(V((*a, 0.45)), V((*b, 0.45)), Vector((k * o, k * u, 0)), Vector((0, 0, 0.45)), m["frame"])
            for v in (-0.27 * h, 0.27 * h):        # the strap hinges
                e = min(0.62 * w, 5.0)
                _band(s, m, [(-x - 0.1, v, 1.0), (-x + 0.9, v, 1.5), (-x + e, v, 1.5)], [Vector((0, 0, 1))] * 3, Vector((0, 1, 0)), 1.25, stitch=not far)
                for u in (e - 0.55, 0.45):
                    s.stud(V((-x + u, v, 1.62 if u > 1 else 1.4)), Vector((0, 0, 1)), m["iron"], 0.3)
            u = x - 1.7
            s.stud(V((u, 0.2, 1.2)), Vector((0, 0, 1)), m["iron"], 0.6, 0.55)
            s.bar(V((u, 0.8, 1.85)), V((u - 0.15, -2.4, 1.9)), Vector((0.24, 0, 0)), Vector((0, 0, 0.17)), m["iron"])
            parts += grip(f"{name}g", m, frame.p(u - 0.05, -0.5, 1.88), frame.p(u - 0.15, -2.2, 1.9), 0.4, 3)
    elif kind == "vent":
        s.new()
        s.bar(V((0, -y + 0.3, 0.12)), V((0, y - 0.3, 0.12)), Vector((x - 0.2, 0, 0)), Vector((0, 0, 0.12)), m["hole"])
        n = max(2, round(h / 1.75))
        t = math.radians(38)
        u, r = Vector((0, math.cos(t), -math.sin(t))), Vector((1, 0, 0))
        for k in range(n):
            v = -y + (k + 0.5) * h / n
            _slat(s, m, V((0, v, 0.75)), -u, r, 2.05 * h / n / 1.75, w - 0.5, _mat(m, mat), thick=0.4, far=far, bend=0.0, dent=0.6)
        for e in (-1, 1):
            s.new(_rng.uniform(0.9, 1.1))
            s.bar(V((e * (x - 0.42), -y - 0.1, 0.8)), V((e * (x - 0.42), y + 0.1, 0.8)), Vector((0.42, 0, 0)), Vector((0, 0, 0.8)), m["frame"])
            if not far:
                for v in (-0.36 * h, 0.36 * h):
                    s.stud(V((e * (x - 0.42), v, 1.6)), Vector((0, 0, 1)), m["iron"], 0.28)
    elif kind == "slit":
        gap = min(1.7, 0.26 * h)
        at = (0.16 if h > 6 else 0.1) * h           # the slit's middle
        low, top = at - gap / 2 + y, y - at - gap / 2
        _rows(s, m, foot(-y), low, mat, rows, far=far, ties=ties if low > 3 else False, mats=mats, phase=phase)
        n = 1 if top < 1.6 or far else 2          # the visor over it
        level = [(y - 0.05, 0.25), *([(y - 0.05 - 0.5 * top, 0.8)] if n > 1 else []), (at + gap / 2 - 0.1, 1.75)]
        shell = [[V((-x - 0.05 + i * (w + 0.1) / 4, v, o + 0.3 * math.sin(math.pi * i / 4) * o)) for i in range(5)] for v, o in level]
        q = Vector((0, 0.75, 0.66)).normalized()
        _lames(s, m, shell, mat, 1, thick=0.42, lift=0.12, over=0.15, far=far, outs=[[q] * 5] * len(shell), lining="board")
        for e in (-1, 1):
            s.new()
            s.bar(V((e * (x - 0.4), -y + 0.5, 0.35)), V((e * (x - 0.4), y - 0.5, 0.35)), Vector((0.4, 0, 0)), Vector((0, 0, 0.35)), m["frame"])
    elif kind == "grating":
        n = max(2, round(w / 1.9))
        for k in range(n):
            u = -x + (k + 0.5) * w / n
            s.new(_rng.uniform(0.9, 1.1))
            s.bar(V((u, -y + 0.5, 0.55)), V((u + _rng.uniform(-0.06, 0.06), y - 0.5, 0.55)), Vector((0.36, 0, 0)), Vector((0, 0, 0.27)), m["raw"])
        for v in (-y + 0.75, y - 0.75):
            s.new(_rng.uniform(0.9, 1.1))
            s.bar(V((-x, v, 0.5)), V((x, v, 0.5)), Vector((0, 0.55, 0)), Vector((0, 0, 0.5)), m["frame"])
            for k in range(0 if far else n):
                s.stud(V((-x + (k + 0.5) * w / n, v, 1.0)), Vector((0, 0, 1)), m["iron"], 0.27)
    if belt is not None:
        _band(s, m, [(-x - 0.05, h * belt - y, 1.32), (0, h * belt - y, 1.36), (x + 0.05, h * belt - y, 1.32)], [Vector((0, 0, 1))] * 3, Vector((0, 1, 0)), stitch=not far)
        for v in (-0.38, 0.38):
            s.stud(V((-x + 0.7, h * belt - y + v, 1.54)), Vector((0, 0, 1)), m["iron"], 0.27)
    return [s.build()] + parts


def _clip(poly, axis, limit, keep):
    """A convex outline cut at limit along an axis, the side keep (1 above, -1 below) left."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = keep * (a[axis] - limit), keep * (b[axis] - limit)
        if da >= 0:
            out.append(a)
        if (da < 0) != (db < 0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def mark(name, m, frame, kind="bars", w=4.0, h=3.0, mat="mark", **_):
    """A worn painted mark: the strokes of a broad brush over the slats that lie within 3 units of the frame and face its way (make them first), each
    slat with its own piece. kind: bars (two slanted strokes), stripe (one level), double (two level ones), corner (one down, one across)."""
    s, mat = Shape(name, frame), _mat(m, mat)
    strokes = {"bars": [((-0.34, -0.5), (-0.06, 0.5), 0.36), ((0.1, -0.5), (0.38, 0.42), 0.36)], "stripe": [((-0.5, 0), (0.5, 0.02), 0.6)],
               "double": [((-0.5, 0.26), (0.5, 0.29), 0.3), ((-0.44, -0.28), (0.36, -0.24), 0.3)], "corner": [((-0.3, 0.5), (-0.27, -0.5), 0.26), ((-0.44, 0.2), (0.5, 0.26), 0.2)]}[kind]
    for a, b, wide in strokes:
        p, q = Vector((a[0] * w, a[1] * h)), Vector((b[0] * w, b[1] * h))
        d = (q - p).normalized()
        n, wide = Vector((-d.y, d.x)), wide * min(w, h)
        polys = []
        for k in range(4):          # the brush leaves four tracks, each ragged and dry in places
            t, c = _rng.uniform(0, 0.12), (k - 1.5) * 0.25 * wide
            half = _rng.uniform(0.06, 0.13) * wide
            while t < 0.97:
                e, half2 = min(1.0, t + _rng.uniform(0.12, 0.3)), _rng.uniform(0.04, 0.15) * wide
                if _rng.random() > 0.12 + 0.35 * t * (k != 1):
                    g0, g1, bend = p.lerp(q, t) + n * c, p.lerp(q, e) + n * c, n * _rng.uniform(-0.04, 0.04) * wide
                    polys.append([tuple(g0 - n * half), tuple(g1 + bend - n * half2), tuple(g1 + bend + n * half2), tuple(g0 + n * half)])
                t, half = e, half2
        for poly in polys:
            if (poly[1][0] - poly[0][0]) * (poly[2][1] - poly[1][1]) - (poly[1][1] - poly[0][1]) * (poly[2][0] - poly[1][0]) < 0:
                poly.reverse()
            for at, right, up, wide_, tall, seen in _laid:
                out = right.cross(up)
                o = at - frame.at
                if out.dot(frame.out) < 0.75 or not -1 < o.dot(frame.out) < 3 or abs(o.dot(frame.right)) > w or abs(o.dot(frame.up)) > h + tall:
                    continue
                u, v = o.dot(frame.right), o.dot(frame.up)
                r = poly
                for axis, limit, keep in ((0, u - wide_ / 2 + 0.2, 1), (0, u + wide_ / 2 - 0.2, -1), (1, v - tall / 2 + 0.35, 1), (1, v + seen - 0.35, -1)):
                    r = _clip(r, axis, limit, keep)
                    if len(r) < 3:
                        break
                if len(r) < 3:
                    continue
                pts = []
                for x, y in r:       # onto the slat's face
                    g = V(frame.p(x, y, 0))
                    t = (at + out * (THICK + 0.1) - g).dot(out) / frame.out.dot(out)
                    pts.append((x, y, t))
                s.new(_rng.uniform(0.7, 1.0))
                s.face(s.add(pts, 0.95), mat)
    return [s.build()] if s.f else []


# --- runs of panels -------------------------------------------------------------------------------------------------------------------------

def _pick(kinds, i):
    return kinds if isinstance(kinds, str) else kinds[min(i, len(kinds) - 1)]


def wall(name, m, a, b, height=PITCH, kinds="plain", out=None, mat="paint", mats=None, post="S", top=True, nodes=True, pitch=PITCH, lean=0.0, far=False,
         belt=None, rows=None, ties=None, **_):
    """A run of panels from a to b (game points on its foot, in the plane the panels' backs stand in), as many as fit the pitch, laced to forged posts
    behind them whose heads stand over a bar along the top. kinds: a panel kind for all or a list, one a panel ("gap" leaves one out); mats {index:
    material} for the odd one from another vehicle; out: the way it faces (default: away from the vehicle's middle); lean: how far its top leans out;
    nodes: a guard plate on the bar at each end; belt: a strap along it, at that share of the height; far: as panel's;
    ties: as panel's; left out, every joint of up to 3 panels, every second of up to 6, every third of a longer wall (from the game's camera more is noise)."""
    a, b = V(a), V(b)
    d = b - a
    n = max(1, round(d.length / pitch))
    step, along = d.length / n, d.normalized()
    ties = (1 if n < 4 else 2 if n < 7 else 3) if ties is None else ties
    way = V(out).normalized() if out is not None else along.cross(UP).normalized()
    if out is None and way.dot(Vector(((a.x + b.x) / 2, 0, (a.z + b.z) / 2))) < 0:
        way = -way
    up = (Vector((0, height, 0)) + way * lean).normalized()
    face = along.cross(up)
    if face.dot(way) < 0:
        a, b, along, face = b, a, -along, -face        # so that the panels follow each other to the right
        kinds = kinds if isinstance(kinds, str) else ([*kinds, *[kinds[-1]] * n][:n])[::-1]
        mats = {n - 1 - i: v for i, v in (mats or {}).items()}
    k = SIZES.get(post, post) if post else 0
    parts = []
    for i in range(n):
        kind = _pick(kinds, i)
        if kind != "gap":
            mid = a + along * (step * (i + 0.5)) + up * (height / 2)
            joint = i + 1 < n and kind == "plain" == _pick(kinds, i + 1)
            parts += panel(f"{name}{i}", m, Frame(mid, face, up), step - (0 if kind == "plain" else 0.12), height, kind, (mats or {}).get(i, mat), far, rows, ties, joint, phase=i * round(step / WIDE))
    if belt is not None:
        parts += strap(f"{name}belt", m, [a + along * (step * i) + up * (height * belt) + face * 1.34 for i in range(n + 1)], face, side=up, rivets="both", stitch=not far)
    if post:
        for i in range(n + 1):
            foot = a + along * min(max(step * i, k / 2), d.length - k / 2) - face * (k / 2)
            parts += beam(f"{name}p{i}", m, foot, foot + up * (height + (0.9 if top else 0)), post, up=face, ends="none" if far else "flat")
        if top:
            c = up * (height - 0.2) - face * (k / 2)
            parts += beam(f"{name}t", m, a + c - along * 0.6, b + c + along * 0.6, post, up=face, ends="none" if far else "flat")
            for e, q in ((-1, a), (1, b)) if nodes and not far else ():
                parts += node(f"{name}n{e}", m, q + c - along * (e * 0.1), 0.9 * k, along * e, up, wedge=False)
    return parts


def skirt(name, m, points, height=6.0, rows=None, flare=1.2, mat="paint", far=False, belt=True, inside=None, mats=None, wide=WIDE, ties=True):
    """Rows of slats hanging from a line of game points (round a turret, a cab's foot, under a deck's edge), height long in all, their foot standing out
    by flare; a line that ends where it began is closed. inside: a point behind them (default: the middle of a line that turns, else the vehicle's).
    belt: a strap along their heads; ties: as panel's."""
    path = [V(p) for p in points]
    closed = (path[0] - path[-1]).length < 1e-6
    middle = V(inside) if inside is not None else sum(path[:-1], Vector()) / (len(path) - 1) if closed or len(path) > 3 else Vector((0, path[0].y, 0))
    turn = sum((b - a).cross(UP).normalized().dot((a + b) / 2 - middle) for a, b in zip(path, path[1:]))
    if turn < 0:
        path.reverse()
    s = Shape(name)
    _rows(s, m, [p - UP * height for p in path], height, mat, rows, flare=flare, far=far, mats=mats, wide=wide, ties=ties, base=0.2)
    if belt:
        line = _shifted(path, UP, 0.95)
        outs = []
        for i in range(len(line)):
            ns = [(b - a).cross(UP).normalized() for a, b in ((line[i - 1], line[i]) if i else (line[-2], line[-1]) if closed else (None, None), (line[i], line[i + 1]) if i + 1 < len(line) else (None, None)) if a is not None]
            outs.append(sum(ns, Vector()).normalized())
        _band(s, m, [p - UP * 0.95 for p in line], outs, UP, 1.5, stitch=not far)
        for e in (-0.36, 0.36):
            s.stud(line[0] + (line[1] - line[0]).normalized() * 0.8 - UP * (0.95 + e) + outs[1 if closed else 0] * 0.2, (line[1] - line[0]).cross(UP).normalized(), m["iron"], 0.27)
    return [s.build()]


def deck(name, m, x0, x1, z0, z1, y, kinds="plain", mat="deck", mats=None, frame="S", pitch=PITCH, thick=0.7, far=False, **_):
    """A floor with its top at y: at the standard pitch both ways, each panel four broad slats lying along the vehicle over a dark board, on a frame of
    bars (frame None: none). kinds ("grating", "gap"), mats: as wall's, counted across (from -x) and then row by row from z0."""
    nx, nz = max(1, round((x1 - x0) / pitch)), max(1, round((z1 - z0) / pitch))
    dx, dz = (x1 - x0) / nx, (z1 - z0) / nz
    parts = []
    for j in range(nz):
        for i in range(nx):
            q = j * nx + i
            kind, colour = _pick(kinds, q), (mats or {}).get(q, mat)
            f = Frame((x0 + dx * (i + 0.5), y - thick, z0 + dz * (j + 0.5)), (0, 1, 0), (0, 0, 1))
            if kind == "gap":
                continue
            if kind == "grating":
                parts += panel(f"{name}{q}", m, f.move(w=-0.3), dx - 0.1, dz - 0.1, kind, far=far)
                continue
            s = Shape(f"{name}{q}", f)
            _rows(s, m, [(-dx / 2, -dz / 2, 0), (dx / 2, -dz / 2, 0)], dz, colour, 1, ties=False, far=far, wide=2.1, base=thick - THICK, lift=0.0, roll=0.0, missing=0, swap=0.0, dent=0.35, share=0.25, margin=0.05)
            parts.append(s.build())
    if frame:
        k = SIZES.get(frame, frame)
        h = y - thick - 0.45 * k
        for i in range(nx + 1):
            x = min(max(x0 + dx * i, x0 + k / 2), x1 - k / 2)
            parts += beam(f"{name}l{i}", m, (x, h, z0), (x, h, z1), frame, ends="none")
        for e, z in enumerate((z0 + k / 2, z1 - k / 2)):
            parts += beam(f"{name}c{e}", m, (x0 - 0.5, h - 0.05, z), (x1 + 0.5, h - 0.05, z), frame, ends="none" if far else "flat")
    return parts


# --- the cab --------------------------------------------------------------------------------------------------------------------------------

def cab(name, m, x0, x1, y0, y1, z0, z1, front="slit", sides=("open", "open"), back="open", sill=None, roof="hatch", mat="paint", mats=None, cut=None, post="S",
        eye=None, far=False, **_):
    """The standard cab from y0 (its floor's top: lay a deck there, it brings none) to y1 (its skull's top), built like a helmet: a low skull of lames on forged bars, a brow over one long slit
    round its front, a breast of slats under the slit and a flaring skirt round its foot, belted. front, back, each of sides (at -x, at +x): slit
    (closed up to the slit), plain (the slit curtained with hide), open (the skirt to step over, open above it), none. eye: the slit's height over the
    floor (12 by default: a seated rider's eyes are 12 over the seat's point); sill: the skirt's top over the floor; roof: hatch or plain; mats {"skirt",
    "breast", "skull", "brow": material}: the skull and the brow are dark lames by default."""
    mats = mats or {}
    w, d, xm = x1 - x0, z1 - z0, (x0 + x1) / 2
    c = min(0.32 * w, 0.3 * d) if cut is None else cut
    rise = min(2.5, 0.15 * w)
    brow = y1 - rise - 0.9                      # the skull's foot, over the slit
    eye = y0 + (min(12.0, brow - y0 - 1.3) if eye is None else eye)
    low, foot = eye - 0.85, y0 - 1.2
    tall = (low - foot + LAP) / 2 if sill is None else y0 + sill - foot         # a row's height
    at = lambda x, z, y=0.0: V((x, y, z))  # noqa: E731
    kind = {"side0": sides[0], "front": front, "side1": sides[1], "back": back}
    piece = {"side0": [at(x0, z0), at(x0, z1 - c)], "side1": [at(x1, z1 - c), at(x1, z0)], "back": [at(x1, z0), at(x0, z0)],
             "front": [at(x0, z1 - c), at(x0 + 0.13 * c, z1 - 0.5 * c), at(x0 + 0.5 * c, z1 - 0.13 * c), at(x0 + c, z1), at(x1 - c, z1), at(x1 - 0.5 * c, z1 - 0.13 * c),
                       at(x1 - 0.13 * c, z1 - 0.5 * c), at(x1, z1 - c)]}

    def runs(wanted):
        """The plan's stretches whose sides are wanted, joined where they meet."""
        out = []
        for key, line in piece.items():
            if kind[key] in wanted:
                if out and (out[-1][-1] - line[0]).length < 1e-6:
                    out[-1] += line[1:]
                else:
                    out.append(list(line))
        if len(out) > 1 and (out[-1][-1] - out[0][0]).length < 1e-6:
            out[0] = out.pop() + out[0][1:]
        return out

    def outward(line):
        ns = [(b - a).cross(UP).normalized() for a, b in zip(line, line[1:])]
        return [ns[0]] + [(a + b).normalized() for a, b in zip(ns, ns[1:])] + [ns[-1]]
    s = Shape(name)
    for line in runs(("slit", "plain", "open")):
        _rows(s, m, [p + UP * foot for p in line], tall, mats.get("skirt", mat), 1, flare=1.5, far=far, base=0.2, lines=(0.27,), missing=0.0, ties=2)
    for line in runs(("slit", "plain")):
        up2 = foot + tall - LAP
        _rows(s, m, [p + UP * up2 for p in line], low - up2, mats.get("breast", mat), None if sill is not None else 1, far=far, base=0.75, lift=0.5, lines=(0.76,) if sill is None else (0.26, 0.74), missing=0.0)
        belt = _shifted(line, UP, 1.7)
        _band(s, m, [p + UP * (up2 + 1.1) for p in belt], outward(belt), UP, 1.7, stitch=not far)
        for e in (-0.42, 0.42):
            for i, j in ((0, 1), (-1, -2)):
                o = outward(belt)[i]
                s.stud(belt[i] + (belt[j] - belt[i]).normalized() * 0.8 + UP * (up2 + 1.1 + e) + o * 0.2, o, m["iron"], 0.29)
    for line in runs(("plain",)):
        q = [s.add([p + UP * y for p in _shifted(line, UP, 0.1)], 0.9) for y in (low - 0.6, brow + 0.4)]
        s.loft(q[0], q[1], m["hide"], closed=False)
        s.loft(q[1], q[0], m["hide"], 0.8, closed=False)
    # The brow: a broad plate round the front, over the slit and half of the sides.
    f = piece["front"]
    reach = 0.5 * (d - c)
    line = [at(x0, z1 - c - reach)] + f + [at(x1, z1 - c - reach)]
    ns, inner = outward(line), _shifted(line, UP, -0.35)
    outer = [p + n * (1.1 + 1.7 * max(0.0, n.z)) for p, n in zip(line, ns)]
    tip = [(n * 0.42 + UP).normalized() for n in ns]
    _lames(s, m, [[p + UP * (brow + 0.75) for p in inner], [p + UP * (brow - 0.8) for p in outer]], mats.get("brow", "lame"), 1, thick=0.6, lift=0.06, over=0.15, far=far, outs=[tip, tip], lining="board",
           crown=0.08)
    # The skull: arches from the back to the front, its lames looking both ways from the crown.
    n = max(3, round(d / 4.6))
    lines = []
    for i in range(n + 1):
        t = i / n
        z = z0 - 0.7 + (d + 1.0) * t
        q = max(0.0, (z - (z1 - c)) / c)
        half = w / 2 + 0.35 - 0.62 * c * min(1.0, q) ** 1.8
        k = 1 - 0.6 * max(0.0, (t - 0.4) / 0.6) ** 1.6 - 0.35 * max(0.0, (0.4 - t) / 0.4) ** 1.6
        lines.append(_arch(z, xm - half, xm + half, brow, rise * k, 8 if not far else 6, 0.5))
    outs, mid = _facing(lines), max(1, round(0.4 * n))
    for part, way in ((slice(mid, None), 1), (slice(None, mid + 1), -1)):
        _lames(s, m, lines[part], mats.get("skull", "lame"), way, outs=outs[part], lining="board", far=far, over=0.7, lift=0.5, thick=0.6, crown=0.0)
    for line, back_ in ((lines[-1], False), (lines[0], True)):
        s.new(0.85)
        s.cap(s.add(line, 0.8), m["board"] if back_ else _mat(m, mats.get("skull", "lame")), back=back_, holes=[])
    parts = [s.build()]
    parts += _over(f"{name}belt", m, lines[mid], outs[mid], (0, 0, 1), 0.36, 1.9)
    # The frame: posts, the rail under the skull, the slit's bars.
    k = SIZES.get(post, post)
    e = 0.5 * k + 0.15
    for i, (x, z) in enumerate(((x0 + e, z0 + e), (x1 - e, z0 + e), (x0 + e, z1 - c), (x1 - e, z1 - c))):
        parts += beam(f"{name}p{i}", m, (x, y0 - 0.6, z), (x, brow + 0.6, z), post, up=(1, 0, 0), ends="none")
        if kind["side0" if x < xm else "side1"] == "open" and i < 2 and not far:
            parts += grip(f"{name}g{i}", m, (x, y0 + 7.6, z), (x, y0 + 11.4, z), 0.66 * k)
    for i, x in enumerate((x0 + c + 0.2, x1 - c - 0.2)):
        parts += beam(f"{name}q{i}", m, (x, low - 1.5, z1 - e), (x, brow + 0.6, z1 - e), 0.95, up=(0, 0, 1), ends="none")
    for x in (x0 + e, x1 - e):
        parts += beam(f"{name}r{x}", m, (x, brow + 0.1, z0 - 0.9), (x, brow + 0.1, z1 - c + 1), post, ends="none" if far else "flat")
        if kind["side0" if x < xm else "side1"] == "open":
            parts += beam(f"{name}s{x}", m, (x, foot + tall - 0.7, z0), (x, foot + tall - 0.7, z1 - c), 0.95, ends="none")
            if not far:
                parts += knee(f"{name}k{x}", m, (x, brow - 0.5 * k + 0.1, z1 - c - 0.4 * k), (0, 0, -1), (0, -1, 0), 0.24 * (brow - y0), 0.8)
    parts += beam(f"{name}b", m, (x0 - 0.7, brow - 0.1, z0 + e), (x1 + 0.7, brow - 0.1, z0 + e), post, ends="none" if far else "flat")
    if roof == "hatch":
        i = max(0, mid - 1)
        z = (lines[i][0].z + lines[mid][0].z) / 2 - 0.5
        y = max(p.y for p in lines[i]) + 0.75
        parts += lid(f"{name}hatch", m, (xm, y, z), min(2.7, 0.2 * w))
    return parts


def lid(name, m, at, radius=2.7, up=(0, 1, 0), mat="iron"):
    """A round hatch lying on `at`: a thick plate like a guard plate on a rim, a bound grip across it."""
    s, r, mat = Shape(name, Frame(at, up, (0, 0, 1))), radius, _mat(m, mat)
    n = 12
    ring = lambda q, w, d=1.0: s.add([(q * math.cos(a), q * math.sin(a), w) for a in (math.tau * (i + 0.5) / n for i in range(n))], d)  # noqa: E731
    rows = [ring(1.12 * r, -0.7, 0.7), ring(1.12 * r, 0.12, 0.9), ring(1.0 * r, 0.14, 0.7), ring(1.0 * r, 0.5), ring(0.9 * r, 0.68), ring(0.55 * r, 0.74)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        s.loft(a, b, m["frame"] if i < 2 else mat, [_rng.uniform(1.0, 1.35) if i == 3 else 1.0 for _ in range(n)])
    s.cap(rows[-1], mat)
    for e in (-1, 1):
        s.bar(V((e * 0.5 * r, 0, 0.6)), V((e * 0.46 * r, 0, 1.35)), Vector((0.2, 0, 0)), Vector((0, 0.24, 0)), m["iron"])
    f = s.frame
    return [s.build()] + grip(f"{name}g", m, f.p(-0.56 * r, 0, 1.35), f.p(0.56 * r, 0, 1.35), 0.36, 4)


# --- what stands on it ----------------------------------------------------------------------------------------------------------------------

def _round(n, r=1.0):
    return [(r * math.cos(math.tau * (k + 0.5) / n), r * math.sin(math.tau * (k + 0.5) / n)) for k in range(n)]


def _turned(s, profile, mat, n=12, shades=None):
    """A turned solid along the frame's out: profile [(out, radius)] from its back to its front, closed at both ends; mat one or one a step."""
    rings = [s.add([(x, y, w) for x, y in _round(n, r)]) for w, r in profile]
    mats = mat if isinstance(mat, (list, tuple)) else [mat] * (len(profile) - 1)
    s.cap(rings[0], mats[0], 0.9, back=True)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        s.loft(a, b, mats[i], shades[i] if shades else 1.0)
    s.cap(rings[-1], mats[-1], shades[-1] if shades else 1.0)
    return rings


def _circle(n, r, w=0.0):
    """A closed ring of points round the out axis, its last point its first."""
    return [V((x, y, w)) for x, y in _round(n, r)] + [V((*_round(n, r)[0], w))]


def seat(name, m, at, floor=0.0, width=5.0, yaw=0.0, back=True, cushion="hide", mat="paint"):
    """The standard seat for a rider whose seat is at that point in the vehicle's file (Poses.cs: the cushion's top 4.5 over it, the backrest just behind
    the rider's back); floor: how far over the point it stands (2.5 for the low poses); yaw as the seat's (degrees). A hide cushion strapped to a
    pan on two bent bars, three broad slats laced to a leather board as its back."""
    a = math.radians(yaw)
    ahead, at, up = Vector((math.sin(a), 0, math.cos(a))), V(at), Vector((0, 1, 0))
    mid = at + ahead * 1.6
    f = Frame(mid + up * 2.9, up, ahead)            # its right is the rider's right or left, its up ahead
    s, x, y = Shape(name, f), width / 2, 2.55
    s.new()
    s.bar(V((0, -y, 0.25)), V((0, y, 0.25)), Vector((x + 0.2, 0, 0)), Vector((0, 0, 0.25)), m["frame"])
    c = 0.7
    ring = lambda k, w, dirt=1.0: s.add([(k * u, k * v, w) for u, v in  # noqa: E731
                                         ((-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c))], dirt)
    r = [ring(0.96, 0.5, 0.7), ring(1.03, 0.9), ring(0.98, 1.35), ring(0.82, 1.6)]
    for p, q in zip(r, r[1:]):
        s.loft(p, q, m[cushion] if isinstance(cushion, str) else cushion)
    s.cap(r[-1], _mat(m, cushion))
    for u in (-0.27 * width, 0.27 * width):
        _band(s, m, [(u, -y - 0.12, 0.5), (u, -y + 0.35, 1.52), (u, 0, 1.6), (u, y - 0.35, 1.52), (u, y + 0.12, 0.5)],
              [Vector((0, -1, 0.1)).normalized(), Vector((0, -0.4, 1)).normalized(), Vector((0, 0, 1)), Vector((0, 0.4, 1)).normalized(), Vector((0, 1, 0.1)).normalized()], Vector((1, 0, 0)), 0.8, 0.12, stitch=False)
    parts = [s.build()]
    if floor < 2.2:
        side = up.cross(ahead)
        for e in (-1, 1):
            q = mid + side * (e * 0.34 * width)
            parts += beam(f"{name}l{e}", m, q + up * floor - ahead * 1.9, q + up * 2.95 - ahead * 0.9, 0.95, up=ahead, ends="none") + beam(f"{name}k{e}", m, q + up * floor + ahead * 1.9, q + up * 2.95 + ahead * 0.9, 0.95, up=ahead, ends="none")
            parts += beam(f"{name}f{e}", m, q + up * (floor + 0.25) - ahead * 2.6, q + up * (floor + 0.25) + ahead * 2.6, 0.9)
    if back:
        lean = (up - ahead * 0.0875).normalized()
        out = up.cross(ahead).cross(lean).normalized()      # square to the back, to the rider
        g = Frame(at + up * 8.3 - ahead * 0.72, out, lean)
        b = Shape(f"{name}back", g)
        _rows(b, m, [(-x - 0.2, -4.4, -1.05), (x + 0.2, -4.4, -1.05)], 9.4, mat, 1, wide=(width + 0.4) / 3, missing=0, swap=0, base=0.25, lift=0.0, lines=(0.86,), dent=0.6)
        b.new()
        c, v0, v1 = 0.7, -3.4, 1.9
        ring = lambda k, w, dirt=1.0: b.add([(k * u, (v0 + v1) / 2 + k * (v - (v0 + v1) / 2), w) for u, v in  # noqa: E731
                                             ((-x + c, v0), (x - c, v0), (x - 0.1, v0 + c), (x - 0.1, v1 - c), (x - c, v1), (-x + c, v1), (-x + 0.1, v1 - c), (-x + 0.1, v0 + c))], dirt)
        r = [ring(0.95, -0.4, 0.7), ring(1.0, 0.0), ring(0.84, 0.28)]
        for p, q in zip(r, r[1:]):
            b.loft(p, q, _mat(m, cushion))
        b.cap(r[-1], _mat(m, cushion))
        for u in (-0.27 * width, 0.27 * width):
            _band(b, m, [(u, 3.4, -0.2), (u, v1 - 0.1, 0.22), (u, -0.7, 0.3), (u, v0 + 0.2, 0.2)], [Vector((0, 0.3, 1)).normalized(), Vector((0, 0.2, 1)).normalized(), Vector((0, 0, 1)), Vector((0, -0.2, 1)).normalized()], Vector((1, 0, 0)), 0.75, 0.1, stitch=False)
            b.stud(V((u, 3.1, -0.1)), Vector((0, 0.3, 1)), m["iron"], 0.22)
            b.new()
            b.bar(V((u, -5.2, -1.4)), V((u, 4.0, -1.4)), Vector((0.32, 0, 0)), Vector((0, 0, 0.26)), m["frame"])
        parts.append(b.build())
    return parts


def wheel(name, m, at, dash, radius=1.7):
    """The driver's wheel where the driving poses hold it (at: the seat's point; Poses.Drive, DriveLow), on a column to a dash at game z dash: an
    eight-sided ring bound with cord on a cross of two bars."""
    tilt = math.radians(25)
    hub = V(at) + Vector((0, 9.0, 4.4))
    s = Shape(name, Frame(hub, (0, math.sin(tilt), -math.cos(tilt))))      # facing the driver
    o, i = _round(8, 1.12 * radius), _round(8, 0.84 * radius)
    a0, a1, b1, b0 = (s.add([(x, y, w) for x, y in q]) for q, w in ((o, -0.2), (o, 0.2), (i, 0.2), (i, -0.2)))
    for p, q in ((a0, a1), (a1, b1), (b1, b0), (b0, a0)):
        s.loft(p, q, [m["cord"], m["iron"], m["cord"], m["cord"]] * 2)
    s.bar(V((0, -0.95 * radius, 0)), V((0, 0.95 * radius, 0)), Vector((0.2, 0, 0)), Vector((0, 0, 0.12)), m["raw"])
    s.bar(V((-0.95 * radius, 0, 0.02)), V((0.95 * radius, 0, 0.02)), Vector((0, 0.2, 0)), Vector((0, 0, 0.12)), m["raw"])
    _turned(s, [((hub.z - dash) / math.cos(tilt), 0.32), (-0.35, 0.36)], m["frame"], 6)
    _turned(s, [(-0.35, 0.7), (-0.1, 0.7), (0.3, 0.45)], m["iron"], 8)
    return [s.build()]


def lamp(name, m, at, along=(0, 0, 1), size=3.0, foot=1.6, down=(0, -1, 0), mat="lame"):
    """A lamp with the middle of its lens at `at`, shining along: a round can under a hood of two lames, two bars before the lens, on a forged stem foot
    units long to a guard plate (foot 0: none)."""
    f, k = Frame(at, along), size
    s, colour = Shape(name, f), _mat(m, mat)
    s.new(0.95)
    _turned(s, [(-0.85 * k, 0.24 * k), (-0.62 * k, 0.4 * k), (-0.02 * k, 0.4 * k), (-0.02 * k, 0.33 * k)], [m["frame"]] * 3, 10)
    lens = s.add([(x, y, 0.0) for x, y in _round(10, 0.35 * k)])
    s.cap(lens, m["lamp"], 1.2)
    lines, outs = [], []
    for w, q in ((-0.72 * k, 0.36), (-0.3 * k, 0.44), (0.22 * k, 0.47)):
        an = [math.radians(-4 + 188 * i / 8) for i in range(9)]
        lines.append([V((q * k * math.cos(t), q * k * math.sin(t), w)) for t in an])
        outs.append([V((math.cos(t), math.sin(t), 0)) for t in an])
    _lames(s, m, lines, mat, 1, thick=0.1 * k, lift=0.07 * k, over=0.06 * k, outs=outs, lining="board", crown=0.02 * k)
    for y in (-0.13 * k, 0.11 * k):
        s.bar(V((-0.4 * k, y, 0.06 * k)), V((0.4 * k, y, 0.06 * k)), Vector((0, 0.035 * k, 0)), Vector((0, 0, 0.035 * k)), m["iron"])
    parts = [s.build()]
    if foot:
        d, out = V(down).normalized(), V(along).normalized()
        a = V(at) - out * (0.36 * k) + d * (0.3 * k)
        b = a + d * (0.12 * k + foot)
        parts += beam(f"{name}stem", m, a, b, 0.32 * k, up=out, ends="none") + node(f"{name}foot", m, b - d * 0.15, 0.4 * k, -d, out, wedge=False)
    return parts


def drum(name, m, at, axis=(0, 0, 1), radius=3.2, length=9.0, down=(0, -1, 0), mat="lame", cradle=1.0, far=False):
    """A drum with its middle at `at`: lames round a cask, two straps, a filler on its upper side, in a cradle of two forged saddles whose foot is cradle
    units under it (0: none; upright it needs none)."""
    a, d = V(axis).normalized(), V(down).normalized()
    level = abs(a.dot(d)) < 0.7
    f = Frame(at, a, -d if level else (0, 0, 1))
    s, r, h, n = Shape(name, f), radius, length / 2, 14 if not far else 10
    for e in (-1, 1):          # the ends, dished
        rows = [s.add([(x, y, e * w) for x, y in _round(n, q)], t) for q, w, t in ((r - 0.05, h - 0.3, 0.8), (0.9 * r, h, 1.0), (0.78 * r, h - 0.05, 0.7), (0.72 * r, h - 0.4, 0.8))]
        for p, q in zip(rows, rows[1:]):
            s.loft(*((p, q) if e > 0 else (q, p)), m["iron"])
        s.cap(rows[-1], m["frame"], back=e < 0)
    k = max(3, round(length / 2.8))
    lines = [_circle(n, r - 0.35, -h + 0.1 + (length - 0.8) * i / k) for i in range(k + 1)]
    _lames(s, m, lines, mat, 1, closed=True, far=far, outs=[[V((p.x, p.y, 0)).normalized() for p in line] for line in lines], lift=0.3, over=0.4)
    parts = [s.build()]
    if level:
        parts += node(f"{name}cap", m, f.p(0, r + 0.55, 0.05 * length), 0.42 * r, -d, a)
    for i, w in enumerate((-0.3 * length, 0.3 * length)):
        q = Shape(f"{name}strap{i}", f.move(w=w))
        ring = _round(n, r + 0.42)
        if level and not far:         # over the top, down to the saddle
            ring = [(x, y) for x, y in ring if y > -0.35 * r]
            ring.sort(key=lambda p: math.atan2(p[1] + 0.4 * r, p[0]))
        _band(q, m, [V((x, y, 0)) for x, y in ring], [V((x, y, 0)).normalized() for x, y in ring], Vector((0, 0, 1)), 1.3, stitch=False, closed=not (level and not far))
        if level:
            x, y = ring[len(ring) // 2 - 2]
            o = V((x, y, 0)).normalized()
            for e in (-0.3, 0.3):
                q.stud(V((x, y, e)) + o * 0.2, o, m["iron"], 0.24)
        if level and cradle:
            b, half = r + cradle, 0.55
            out = [(-0.95 * r, -b), (0.95 * r, -b), (0.95 * r, -0.55 * r), (0.8 * r, -0.42 * r), (0.45 * r, -0.86 * r), (-0.45 * r, -0.86 * r), (-0.8 * r, -0.42 * r), (-0.95 * r, -0.55 * r)]
            p0, p1 = q.add([(x, y, -half) for x, y in out], 0.8), q.add([(x, y, half) for x, y in out], 0.8)
            q.loft(p0, p1, m["frame"])
            q.cap(p0, m["frame"], back=True, holes=[])
            q.cap(p1, m["frame"], holes=[])
        parts.append(q.build())
    return parts


def stack(name, m, at, height=12.0, to=(0, 1, 0), radius=0.95, back=(0, 0, -1), mat="paint"):
    """An exhaust stack from `at` (its flange) height units along to: a thick pipe standing in a collar of slats strapped round it, its mouth cut
    slanting towards back. Smoke leaves at `at` + to * height."""
    s = Shape(name, Frame(at, to, back))
    r, h, n = radius, height, 8
    s.new()
    _turned(s, [(0.0, 2.3 * r), (0.35, 2.3 * r), (0.55, 2.05 * r)], m["iron"], 10)

    def ring(q, w, dirt=1.0):
        return s.add([(x, y, w(y) if callable(w) else w) for x, y in _round(n, q)], dirt)

    def mouth(y):
        return h - 0.6 * (y + r)
    rings = [ring(r, 0.45), ring(r, mouth), ring(0.66 * r, mouth), ring(0.62 * r, h - 3.2 * r, 0.4)]
    for a, b, q in zip(rings, rings[1:], (m["frame"], m["raw"], m["hole"])):
        s.loft(a, b, q)
    s.cap(rings[-1], m["hole"], 0.6)
    a, tall = 0.16 * h, 0.56 * h
    path = _circle(8, 1.3 * r, a)
    _rows(s, m, path, tall, mat, 1, up=Vector((0, 0, 1)), wide=1.2, missing=0, ties=False, base=0.25, lift=0.5, dent=0.6)
    for w in (0.3, 0.74):
        ring_ = [V((x, y, a + tall * w)) for x, y in _round(12, 1.3 * r + 1.12 - 0.35 * w)]
        _band(s, m, ring_, [V((p.x, p.y, 0)).normalized() for p in ring_], Vector((0, 0, 1)), 0.95, 0.16, stitch=False, closed=True)
    return [s.build()]


def rail(name, m, points, height=9.0, step=PITCH, mat="frame", far=False):
    """A railing along game points on the deck: forged stanchions in guard plates at the points and every step between them, two bars along, the upper
    one bound with cord where hands take it."""
    pts, up = [V(p) for p in points], Vector((0, 1, 0))
    posts, parts = [pts[0]], []
    for a, b in zip(pts, pts[1:]):
        n, d = max(1, round((b - a).length / step)), (b - a).normalized()
        posts += [a.lerp(b, (i + 1) / n) for i in range(n)]
        for k, z in ((1.0, 0.95), (0.54, 0.75)):
            parts += beam(f"{name}r{len(parts)}", m, a + up * (height * k) - d * 0.8, b + up * (height * k) + d * 0.8, z, ends="none" if far else "flat", mat=mat)
        for i in range(0 if far else n):
            c = a.lerp(b, (i + 0.5) / n) + up * height
            parts += grip(f"{name}g{len(parts)}", m, c - d * 1.5, c + d * 1.5, 0.62, 3)
    for i, p in enumerate(posts):
        parts += beam(f"{name}p{i}", m, p + up * (0 if far else 0.1), p + up * (height + 0.3), 1.05, up=(0, 0, 1), ends="none", mat=mat)
        if not far:
            parts += node(f"{name}n{i}", m, p + up * 0.2, 0.95, up, (0, 0, 1), wedge=False)
    return parts


def guard(name, m, at, radius=4.6, width=4.4, side=1, mat="lame", stay=True, far=False):
    """A wheel's mudguard round the wheel's middle `at`: lames lapping down both ways from a strap over its top, like a shoulder's, radius from the
    middle to their inner faces (the tyre's and its travel), width across; side: +1 on +x, -1 on -x (the stay to the body stands on the inner side)."""
    c, x = V(at), width / 2
    s, lines, outs = Shape(name), [], []
    for i in range(7):
        a = math.radians(18 + 144 * i / 6)
        d, along = Vector((0, math.sin(a), math.cos(a))), Vector((1, 0, 0))
        r = radius + 0.1 + (0.35 if i in (0, 6) else 0)
        lines.append([c + along * (side * u) + d * (r + v) for u, v in ((-x, -0.25), (-0.62 * x, 0.1), (0.35 * x, 0.12), (0.86 * x, -0.15), (x, -1.05))])
        outs.append([d, d, d, (d + along * (0.5 * side)).normalized(), (d * 0.25 + along * side).normalized()])
    kw = dict(far=far, lining="board", lift=0.35, over=0.5)
    _lames(s, m, lines[3:], mat, 1, outs=outs[3:], **kw)
    _lames(s, m, lines[:4], mat, -1, outs=outs[:4], **kw)
    parts = [s.build()] + _over(f"{name}strap", m, lines[3], outs[3], (0, 0, 1), 0.42, 1.5)
    if stay:
        u = c.x - side * (x - 0.4)
        parts += beam(f"{name}s", m, (u + side * 0.8, c.y + radius - 0.5, c.z), (u - side * 3.0, c.y + radius - 0.5, c.z), 1.3)
        for e in (-1, 1):
            q = math.radians(90 + e * 48)
            parts += beam(f"{name}a{e}", m, (u, c.y + radius - 0.4, c.z), (u, c.y + (radius - 0.35) * math.sin(q), c.z + (radius - 0.35) * math.cos(q)), 0.95, up=(1, 0, 0), ends="none")
    return parts


def cover(name, m, x0, x1, y, z0, z1, floor=None, depth=3.0, mat="lame", vents=True, post="S", far=False, mats=None):
    """The engine's cover with its top at y: a low vault of lames, lapping forward, strapped down, open below, on four posts down to floor (none without
    it); vents: a row of short slats hanging along both sides, gaps between them; its ends closed with bars over the dark."""
    w, l, foot = x1 - x0, z1 - z0, y - depth - 0.1
    n = max(2, round(l / 3.4))
    lines = [_arch(z0 + 0.3 + (l - 1.0) * i / n, x0, x1, foot, depth - 0.85, 8 if not far else 6, 0.6) for i in range(n + 1)]
    s, outs = Shape(name), _facing(lines)
    _lames(s, m, lines, mat, 1, outs=outs, lining="board", far=far, over=0.5, mats=mats)
    s.new()
    for line, back in ((lines[0], True), (lines[-1], False)):
        q = [p + Vector((0, 0, 0.5 if back else -0.5)) for p in line]
        s.cap(s.add(q, 0.8), m["hole"], back=back, holes=[])
        for i in range(1, 5):
            x = x0 + w * i / 5
            top = max(p.y for p in line) - (depth - 0.85) * abs(2 * i / 5 - 1) ** 3
            s.bar(V((x, foot, q[0].z + (-0.35 if back else 0.35))), V((x, top - 0.1, q[0].z + (-0.35 if back else 0.35))), Vector((0.28, 0, 0)), Vector((0, 0, 0.2)), m["frame"])
    if vents:
        for e in (-1, 1):
            ends = [V((x0 if e < 0 else x1, foot - 1.7, z)) for z in (z0 + 0.6, z1 - 0.6)]
            _rows(s, m, ends if e < 0 else ends[::-1], 3.0, "paint", 1, ties=False, far=far, wide=1.65, board=False, base=-0.05, lift=0.4, missing=0.0, roll=3.0)
    parts = [s.build()]
    for i in ((1, n - 1) if n > 4 else (n // 2,)):
        line = [a.lerp(b, 0.55) for a, b in zip(lines[i - 1], lines[i])]
        parts += _over(f"{name}strap{i}", m, line, outs[i], (0, 0, 1), 0.62, 1.5)
    k = SIZES.get(post, post)
    for e in (-1, 1):
        x = (x0 if e < 0 else x1) - e * 0.55 * k
        parts += beam(f"{name}b{e}", m, (x, foot - 0.2, z0 - 0.7), (x, foot - 0.2, z1 + 0.7), post, ends="none" if far else "flat")
        for z in (z0 + 0.9 * k, z1 - 0.9 * k) if floor is not None else ():
            parts += beam(f"{name}p{e}{z}", m, (x, floor, z), (x, foot - 0.2, z), post, up=(1, 0, 0), ends="none") + node(f"{name}n{e}{z}", m, (x, floor + 0.3, z), 0.9 * k, UP, (0, 0, 1), wedge=False)
    return parts


def crate(name, m, at, w=8.0, h=6.0, l=11.0, mat="other", yaw=0.0):
    """The works' chest standing on `at`: a leather box in a row of slats, a lid of lames, two straps over it."""
    a = math.radians(yaw)
    f = Frame(at, (0, 1, 0), (math.sin(a), 0, math.cos(a)))        # its right is the chest's -x, its up along the chest
    s, x, y, tall, up = Shape(name, f), w / 2 - 0.9, l / 2 - 0.9, 0.72 * h, Vector((0, 0, 1))
    path = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, 0)]
    _rows(s, m, path, tall, mat, 1, up=up, wide=1.9, ties=False, missing=0.0, base=0.3, lift=0.2)
    lines = []
    for i in range(5):
        v = -y - 0.5 + (2 * y + 1.0) * i / 4
        lines.append([V((p.x, v, p.y)) for p in _arch(0, -w / 2 + 0.1, w / 2 - 0.1, tall - 0.5, h - tall - 0.2, 6, 0.55)])
    outs = _facing(lines)
    _lames(s, m, lines, mat, 1, outs=outs, over=0.35, lift=0.3)
    for line, back in ((lines[0], True), (lines[-1], False)):
        s.cap(s.add(line, 0.8), m["board"], back=back, holes=[])
    parts = [s.build()]
    for i in (1, 3):
        t, e = Shape(f"{name}s{i}", f), w / 2 + 0.15
        v = lines[i][0].y
        pts = [V((e, v, 0.3)), V((e + 0.1, v, tall - 0.4))] + [p + o * 0.55 for p, o in zip(lines[i][1:-1], outs[i][1:-1])] + [V((-e - 0.1, v, tall - 0.4)), V((-e, v, 0.3))]
        ns = [V((1, 0, 0)), V((1, 0, 0.3)).normalized()] + outs[i][1:-1] + [V((-1, 0, 0.3)).normalized(), V((-1, 0, 0))]
        _band(t, m, pts, ns, Vector((0, 1, 0)), 1.2, stitch=False)
        parts.append(t.build())
    return parts


def blade(name, m, root, tip, chord=4.0, up=(0, 1, 0), thick=0.55, mat="paint", tipped="accent"):
    """A rotor's blade from root to tip (leave the hub's own radius free), chord wide, facing up: one long forged blade with a ridge along it and a slanting
    point, its root bound with cord behind a guard plate; tipped: the paint on its last tenth (None: none)."""
    a, d, up = V(root), V(tip) - V(root), V(up).normalized()
    length, colour = d.length, _mat(m, mat)
    d.normalize()
    f = Frame(a, up, d)
    x, g = chord / 2, min(5.5, 0.17 * length)          # the grip's length
    s = Shape(name, f)
    s.new(1.0)
    rows, n = [], max(4, round(length / 7))
    for i in range(n + 1):
        t = i / n
        v = g + 0.4 + (length - g - 0.4 - 0.9 * chord) * t
        q = (0.8 + 0.2 * min(1.0, 3 * t)) * (1 - 0.1 * t)
        j = _rng.uniform(-0.05, 0.05)
        rows.append([(-x * q, v, 0.5 * thick), (-x * q + 0.3, v, 0.78 * thick), (-0.18 * x, v, thick + 0.12 + j), (x * q - 0.3, v, 0.72 * thick), (x * q, v, 0.42 * thick), (x * q - 0.3, v, 0.1 * thick), (-x * q + 0.3, v, 0.1 * thick)])
    e = rows[-1]
    rows.append([(p[0], length - 0.9 * chord * (0.06 + 0.8 * (p[0] + x) / chord) + 0.2, p[2]) for p in e])
    colours = [colour, colour, colour, m["edge"], m["edge"], colour, colour]
    rings = [s.add(r) for r in rows]
    for r in rings:
        for q in r:
            s.uv[q] = (0.42 * s.v[q].y, 0.8 * s.v[q].x)
    for i, (p, q) in enumerate(zip(rings, rings[1:])):
        c = [_mat(m, tipped)] * 7 if tipped and i >= n - max(0, round(0.1 * length / ((length - g) / n)) - 1) else colours
        s.loft(p, q, c)
    s.cap(rings[0], colour, back=True)
    s.cap(rings[-1], m["edge"])
    mid = f.p(0, 0, 0.45 * thick)
    parts = [s.build()]
    parts += beam(f"{name}tang", m, mid, V(mid) + d * (g + 1.0), 0.42 * chord, up=up, ends="none", mat="iron")
    parts += grip(f"{name}grip", m, V(mid) + d * 1.0, V(mid) + d * (g - 0.1), 0.29 * chord, max(3, round(g / 0.9)))
    parts += node(f"{name}guard", m, V(mid) + d * (g + 0.25), 0.46 * chord, d, up, wedge=False)
    return parts


# --- hulls ----------------------------------------------------------------------------------------------------------------------------------

def section(half, bottom, top, chine=None):
    """The standard hull section's half outline [(x, y)], from its gunwale down to the middle of its bottom: an upright side and a round bilge; half: half
    the beam."""
    c = 0.5 * (top - bottom) if chine is None else chine
    c = min(c, 0.7 * half)
    return [(half, top), (half, bottom + c), (half - 0.12 * c, bottom + 0.5 * c), (half - 0.45 * c, bottom + 0.14 * c), (half - c, bottom), (0.0, bottom - 0.03 * c)]


def hull(name, m, sections, bow=(12.0, 0.36, 0.62), stern=(0.0, 1.0, 0.0), mat="paint", mats=None, thick=1.0, gunwale="auto", nodes=True, foredeck=True, afterdeck=False, x=0.0,
         bulwark=None, belly=None, far=False, sheer=0.0, inner="board", ties=None, **_):
    """A boat's body: sections (half outline, z0, length, count), equal sections from z0 forward; the outline as section makes it, from the gunwale down
    to x 0. Below the wale broad lames over ribs, lapping aft; above it slats hanging from the gunwale over the wale, strapped down where two sections meet.
    bow and stern: (length, how wide they end as a share, how far their foot rises as a share of the height), closing in lames like a shoulder guard to
    a blunt plate; a stern of no length is a flat transom. gunwale: the bar on its edge (None: none), nodes: guard plates on it; foredeck, afterdeck: a
    floor over the end pieces; bulwark: the slats' height (default half the side, 4.5 to 8), belly: the lames' finish;
    mats {section index, "bow", "stern": material} for slats from another boat; sheer: how much higher the bow's tip stands; x: its middle (a float);
    far: as panel's, for ships; ties: as panel's; left out, every joint of a boat up to 30 long, every second up to 60, every third of a longer one."""
    half, z0, length, count = sections
    top, low = half[0][1], min(p[1] for p in half)
    big = max(1.0, min(2.0, (top - low) / 12))
    gunwale = ("M" if big < 1.5 else "L") if gunwale == "auto" else gunwale
    bulwark = min(8.0, max(4.5, 0.52 * (top - low))) if bulwark is None else bulwark
    wale, mats, belly = top - bulwark, mats or {}, belly or "lame"
    z1 = z0 + length * count
    whole = length * count + bow[0] + stern[0]
    ties = (1 if whole <= 30 else 2 if whole <= 60 else 3) if ties is None else ties
    parts = []
    # The outline below the wale, from +x round to -x.
    under = [(half[0][0], wale)]
    for (xa, ya), (xb, yb) in zip(half, half[1:]):
        if yb < wale:
            if ya > wale:
                under[0] = (xa + (xb - xa) * (ya - wale) / (ya - yb), wale)
            under.append((xb, yb))
    under = under + [(-p[0], p[1]) for p in reversed(under[:-1])]
    k = max(1, round(length / (4.6 * big)))          # lames a section
    stations = [(z0 + length * i / k, 1.0, 0.0) for i in range(k * count + 1)]
    ends = {}
    for label, z, way, (far_, narrow, rise) in (("bow", z1, 1, bow), ("stern", z0, -1, stern)):
        n = max(2, round(far_ / (3.2 * big))) if far_ else 0
        ends[label] = [(z + way * far_ * i / n, 1 - (1 - narrow) * (i / n) ** 1.9, rise * (i / n) ** 1.7) for i in range(1, n + 1)]
    stations = ends["stern"][::-1] + stations + ends["bow"]

    lift = lambda z: sheer * max(0.0, (z - z1) / max(1e-6, bow[0])) ** 1.5 if sheer else 0.0  # noqa: E731

    def ring(z, narrow, rise, shrink=0.0):
        return [V((x + (abs(px) - shrink) * narrow * (1 if px >= 0 else -1), py + (wale - py) * rise + lift(z) + shrink * (1 if py < wale - 0.1 else 0), z)) for px, py in under]
    lines = [ring(*q) for q in stations]
    s = Shape(name)
    outs = _facing(lines)
    _lames(s, m, lines, belly, -1, outs=outs, far=far, thick=0.5 * big, lift=0.42 * big, over=0.6, lining=None)
    # Inside: the boards between the ribs, up to the gunwale.
    s.new()
    deep = [[V((p[0].x, top + lift(p[0].z), p[0].z))] + p + [V((p[-1].x, top + lift(p[0].z), p[-1].z))] for p in (ring(*q, shrink=thick) for q in stations)]
    idx = [s.add(line, 0.75) for line in deep]
    for a, b in zip(idx, idx[1:]):
        s.loft(a, b, _mat(m, inner), closed=False)
    for i in range(0, len(deep), 2):        # the ribs
        t, p = 0.4 * big, deep[i]
        rows = []
        for dz, dn in ((-t, 0.0), (-t, 0.7 * big), (t, 0.7 * big), (t, 0.0)):
            mid = V((x, top, p[0].z))
            rows.append(s.add([q + (mid - q).normalized() * dn + Vector((0, 0, dz)) for q in p], 0.9))
        s.new(_rng.uniform(0.9, 1.1))
        for a, b in zip(rows, rows[1:]):
            s.loft(a, b, m["frame"], closed=False)
    # The ends of the lames: blunt plates.
    for line, inner_line, way in ((lines[-1], deep[-1], 1), (lines[0], deep[0], -1)):
        s.new(0.95)
        out = [q + Vector((0, 0, 0.35 * way)) for q in line]
        s.cap(s.add(out, 0.92, 0.2), _mat(m, belly), back=way > 0, holes=[])
        a, b = s.add(line, 0.8), s.add(out, 0.9, 0.3)
        s.loft(*((a, b) if way < 0 else (b, a)), m["iron"], 1.0, closed=False)
        s.cap(s.add([V((q.x, q.y, q.z - 0.35 * way)) for q in inner_line], 0.7), _mat(m, inner), back=way < 0, holes=[])
    # The bulwark: slats round the whole boat, hanging from the gunwale over the wale.
    side = lambda e, q: V((x + e * half[0][0] * q[1], wale - 0.9 + lift(q[0]), q[0]))  # noqa: E731
    port, star = [side(-1, q) for q in stations], [side(1, q) for q in stations[::-1]]
    tall = bulwark + 0.9
    walls = [(port, None), (star, None), ([port[-1], star[0]], "bow"), ([star[-1], port[0]], "stern")]
    for line, label in walls:
        # Along the sides: one stretch a section, so that a section's slats can be another boat's.
        if label:
            _rows(s, m, line, tall, mats.get(label, mat), None, far=far, base=0.25 + 0.42 * big, ties=ties)
            continue
        cuts = [("stern", -1e9, z0), *[(i, z0 + length * i, z0 + length * (i + 1)) for i in range(count)], ("bow", z1, 1e9)]
        for key, a, b in cuts:
            piece = [p for p in line if a - 1e-6 <= p.z <= b + 1e-6]
            if len(piece) > 1:           # its ends a little inside the section, off the plane where the wale's bars meet
                piece = [piece[0].lerp(piece[1], 0.03), *piece[1:-1], piece[-1].lerp(piece[-2], 0.03)]
                _rows(s, m, piece, tall, mats.get(key, mat), None, far=far, base=0.25 + 0.42 * big, ties=ties)
    parts.append(s.build())
    # The wale under the slats' feet, the gunwale on their heads, straps where two sections meet.
    for e, line in ((-1, port), (1, star)):
        w = 0.8 * big
        for i, (a, b) in enumerate(zip(line, line[1:])):
            if (b - a).length > 0.5:
                o = (b - a).cross(UP).normalized()
                parts += beam(f"{name}w{e}{i}", m, a + o * 0.25 + UP * 0.5, b + o * 0.25 + UP * 0.5, w * 1.5, ends="none")
    if gunwale:
        k = SIZES.get(gunwale, gunwale)
        up = UP * (bulwark + 0.9 + 0.12 * k)
        for e, line in ((-1, port), (1, star), (0, [port[-1], star[0]]), (2, [star[-1], port[0]])):
            pts = [line[0]] + [q for p, q, r in zip(line, line[1:], line[2:]) if (q - p).normalized().dot((r - q).normalized()) < 0.9995] + [line[-1]]
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                o = (b - a).cross(UP).normalized() * (-0.25 * k)
                t = (b - a).normalized() * (0.7 if e in (0, 2) else 0.15)
                parts += beam(f"{name}g{e}{i}", m, a + up + o - t, b + up + o + t, gunwale, ends="flat" if e in (0, 2) and not far else "none")
        for e in (-1, 1):
            for i in range(count + 1):
                z = z0 + length * i
                at = V((x + e * (half[0][0] - 0.25 * k), top + 0.12 * k, z))
                if nodes and not far:
                    parts += node(f"{name}n{e}{i}", m, at, 0.72 * k, (0, 0, 1), UP, wedge=False)
                edge = x + e * (half[0][0] + 0.25 + 0.42 * big + THICK + 0.1)
                pts = [V((at.x - e * 0.62 * k, top + 0.05, z)), V((at.x - e * 0.4 * k, top + 0.62 * k, z)), V((at.x + e * 0.4 * k, top + 0.62 * k, z)), V((edge - e * 0.1, top - 0.6, z)), V((edge + e * 0.3, wale - 0.2, z)),
                       V((edge - e * 0.35, wale - 1.3, z))]
                ns = [V((-e, 0, 0)), V((-e * 0.6, 1, 0)).normalized(), V((e * 0.6, 1, 0)).normalized(), V((e, 0.2, 0)).normalized(), V((e, 0, 0)), V((e, -0.4, 0)).normalized()]
                if nodes:
                    q = Shape(f"{name}s{e}{i}")
                    _band(q, m, pts, ns, V((0, 0, 1)), 1.5 * big, stitch=False)
                    for dz in (-0.34 * big, 0.34 * big):
                        q.stud(pts[4] + V((e * 0.2, 0.7, dz)), V((e, 0, 0)), m["iron"], 0.27 * big)
                    parts.append(q.build())
    for label, on, way in (("bow", foredeck, 1), ("stern", afterdeck, -1)):
        if on and ends[label]:
            q = Shape(f"{name}{label}deck")
            plan = [(z1 if way > 0 else z0, 1.0, 0.0)] + ends[label]
            left, right = [V((x - (half[0][0] - 0.8) * n, top - 1.0 + lift(z), z)) for z, n, _r in plan], [V((x + (half[0][0] - 0.8) * n, top - 1.0 + lift(z), z)) for z, n, _r in plan]
            quarter = [[a.lerp(b, t) for t in (0, 0.25, 0.5, 0.75, 1)] for a, b in zip(left, right)]
            up = [[UP] * 5] * len(quarter)
            _lames(q, m, quarter, "deck", -1 if way > 0 else 1, outs=up, far=far, thick=0.35, lift=0.2, over=0.4, lining="board", crown=0.0)
            parts.append(q.build())
    return parts


def moved(parts, x=0.0, y=0.0, z=0.0, turn=0.0):
    """Finished parts turned about the y axis through the origin (degrees, from +z to +x) and then moved: a group built square and set down askew."""
    m = Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for ob in parts:
        ob.matrix_world = m @ ob.matrix_world
    return parts


# --- output ---------------------------------------------------------------------------------------------------------------------------------

def finish(name, parts, path, prefix, low=-8.0, high=8.0, dark=0.66, spots=(), patches=0.03):
    """Joins the parts, bakes their shadows and writes the mesh to path, dusty from low up to high (game y), with rust in patches and at spots
    [(game point, radius, run)]; returns the materials used, for blendkit.write_tiled_materials."""
    for ob in parts:            # what other kits made gets a shade of its own too
        if ob.type == "MESH" and ob.data.attributes.get("shade_delta") is None:
            vary(ob, _rng, (0.9, 1.04))
    ob = join(name, parts, angle=30, weighted=False)
    bake_vertex_ao(ob)
    me = ob.data
    baked = me.color_attributes.get("ao")          # none when zcheck.py runs the script
    ao = [c.color[0] for c in baked.data] if baked else [1.0] * len(me.loops)
    if baked:
        me.color_attributes.remove(baked)
    deep, dirt = me.color_attributes.new("ao", "FLOAT_COLOR", "CORNER"), me.attributes.get("dirt")
    own = [d.value for d in dirt.data] if dirt else None
    for loop, c, v in zip(me.loops, deep.data, ao):
        k = (0.36 + 0.64 * v) * ((own[loop.vertex_index] or 1.0) if own else 1.0)
        x = (k - 0.6) / 0.4       # export_tiled makes 0.6 + 0.4 x of it
        c.color = (x, x, x, 1.0)
    pale = [k.name for k in me.materials if k.get("pale")]
    skins = [k.name for k in me.materials if k.name.startswith(("Paint", "Other", "Lame", "Deck", "Accent", "Edge")) and k.name not in pale]
    rust = stain(grime(low, high, dark, 0.2, 9.0), spots, patches, 8.0, (0.80, 0.63, 0.50), only=skins)
    marks = me.attributes.get("rust")
    brown = {(-v.co.x, v.co.z, v.co.y): d.value for v, d in zip(me.vertices, marks.data)} if marks else {}

    def wear(p, material):
        k = brown.get(p, 0.0) if material in skins or material in pale else 0.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = min(1.0, k + 0.22 * (1 - t))
        return tuple(c * (1 + (d - 1) * k) for c, d in zip(rust(p, material), (0.76, 0.735, 0.70) if material in pale else (0.66, 0.52, 0.42)))
    return export_tiled(ob, prefix, path, wear)
