"""The armourers' measures and chance, where a part sits (Frame), what its faces are laid in (Shape), and the finish."""
import math
import random

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

from common.blendkit import B, bake_vertex_ao, export_tiled, join, project, vary
from common.formkit import V, grime, stain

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
