"""How the Goby is plated: its materials, the hull's lines with their round corners, and the ways of the yard that riveted it: lengths of a strake, a
bent plate with its bare worn edges, a row of rivets, a strap over a joint, a pipe's flange. What build_goby.py, goby_kits.py and goby_armour.py make
is made with these and with bargekit's Mould. Everything is in the game's vehicle space, as in goby_boat.py.
"""
import math
import os
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bargekit as bk  # noqa: E402
from bargekit import Frame, Mould  # noqa: E402
from blendkit import tiled_material  # noqa: E402
from goby_boat import BOW, HULL, STERN, share  # noqa: E402

# The hull's corners seen from above: the stern's radius, and how far short of the bow's face the sides begin to turn.
ROUND, TURN = 2.2, 0.75
# The plates' thickness, and how far the middle strake stands out over the others.
PLATE, LAP = 0.22, 0.22
# The strakes' edges, as shares of the side's height: the lowest, tarred, the middle one lapped over it (at the bow: lap), the upper one under the rim.
LOW, MIDDLE, UPPER = (-0.01, 0.31), (0.265, 0.63), (0.60, 0.97)
# goby_plate.png's strips (u from, u to: from the lower edge on), each with less of the paint, the last without.
STRIPS = [(k / 4 + 0.004, (k + 1) / 4 - 0.004) for k in range(4)]
# The frames inside; where the bracket's cheeks stand on the transom.
FRAMES, CHEEK = (-22.4, -17.2, -8.0, -1.2, 4.6, 10.4), (1.5, 2.5)


def looks():
    """The materials: the hull's plate, bare, painted or tarred; cast and rolled iron; boards, black leather. Tinted for the game's noon, which bleaches
    everything and brings the rust out."""
    timber = lambda name, tint: tiled_material(name, "goby_wood.png", 14, own=True, rough=0.9, tint=tint)  # noqa: E731
    plate = lambda name, tint: tiled_material(name, "goby_plate.png", 14, own=True, rough=0.76, tint=tint)  # noqa: E731
    return {
        "skin": plate("Skin", (0.605, 0.62, 0.625)),
        "tarred": plate("Tarred", (0.23, 0.245, 0.26)),
        "rim": plate("Rim", (0.545, 0.58, 0.595)),
        "worn": plate("Worked", (0.82, 0.88, 0.91)),
        "pipe": plate("Pipe", (0.49, 0.515, 0.53)),
        "leaf": plate("Leaf", (0.42, 0.475, 0.52)),
        "rusty": plate("Rusty", (0.47, 0.41, 0.37)),
        "cast": tiled_material("Cast", "basicGate.dds", 15, "basicGate_n.dds", rough=0.65, metal=0.4, tint=(0.29, 0.24, 0.222)),
        "bare": tiled_material("Bare", "basicGate.dds", 9, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.40, 0.335, 0.312)),
        "floor": timber("Boards", (0.63, 0.615, 0.595)),
        "timber": timber("Timber", (0.315, 0.272, 0.235)),
        "pad": tiled_material("Pad", "leather.png", 9, own=True, rough=0.92, tint=(0.225, 0.3, 0.385)),
        "cord": tiled_material("Cord", "rope.png", 3, own=True, rough=0.9, tint=(0.33, 0.294, 0.25)),
        "sail": tiled_material("Sail", "Tiling_Cloth_diffuse.dds", 6, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.33, 0.305, 0.27)),
        "dial": tiled_material("Dial", "basicGate.dds", 6, "basicGate_n.dds", rough=0.9, metal=0.2, tint=(0.09, 0.085, 0.08)),
    }


def shown(mats):
    """Lets Blender's own renders (the icons) show these materials as the game draws them: at the texture places and with the tones the parts bring
    (Mould's), where they bring any, instead of box-projected and even."""
    for mat in mats:
        nodes, link = mat.node_tree.nodes, mat.node_tree.links.new
        base = nodes["Principled BSDF"].inputs["Base Color"]
        if not base.is_linked:
            continue
        def node(kind, **values):
            n = nodes.new("ShaderNode" + kind)
            for key, value in values.items():
                setattr(n, key, value)
            return n
        own, shift, tone = (node("Attribute", attribute_name=name) for name in ("uv_own", "uv_shift", "tone"))
        image, place, flag = base.links[0].from_node, node("VectorMath"), node("SeparateXYZ")
        flat = node("TexImage", image=image.image)
        link(own.outputs["Vector"], place.inputs[0])
        link(shift.outputs["Vector"], place.inputs[1])
        link(place.outputs["Vector"], flat.inputs["Vector"])
        link(own.outputs["Vector"], flag.inputs["Vector"])
        size, none = node("VectorMath", operation="LENGTH"), node("Math", operation="LESS_THAN")
        link(tone.outputs["Vector"], size.inputs[0])
        link(size.outputs["Value"], none.inputs[0])
        none.inputs[1].default_value = 0.01
        lit = node("VectorMath", operation="ADD")           # a part without tones reads as 0 there
        link(tone.outputs["Vector"], lit.inputs[0])
        link(none.outputs["Value"], lit.inputs[1])
        pick, times = node("MixRGB"), node("VectorMath", operation="MULTIPLY")
        link(flag.outputs["Z"], pick.inputs["Fac"])
        link(image.outputs["Color"], pick.inputs["Color1"])
        link(flat.outputs["Color"], pick.inputs["Color2"])
        link(pick.outputs["Color"], times.inputs[0])
        link(lit.outputs["Vector"], times.inputs[1])
        link(times.outputs["Vector"], base)


# --- the hull's lines with round corners ----------------------------------------------------------------------------------------------------

def spot(p, k, out=0.0, side=1):
    """A point of the hull's skin, out off its line, and the way out of it. p: how far round it, from the stern's middle (0) over the corner (1 to 2), the
    side (2 to 3) and the bow's corner (3 to 4) to the bow's middle (5); k: the share of the side's height."""
    part, t = min(int(p), 4), p - min(int(p), 4)
    wide = HULL.flat + (1 - HULL.flat) * k
    lean = 0.0
    if part < 2:
        w = HULL.beam(STERN) * wide - ROUND
        a = math.pi / 2 * t if part else 0.0
        nx, nz = math.sin(a), -math.cos(a)
        x, z = (w + ROUND * nx, STERN + ROUND + ROUND * nz) if part else (w * t, STERN)
        lean = nx
    else:
        def at(z):
            slope = (HULL.beam(z + 0.05) - HULL.beam(z - 0.05)) / 0.1 * wide
            return HULL.beam(z) * wide, 1 / math.hypot(1, slope), -slope / math.hypot(1, slope)
        end = BOW - TURN
        if part == 2:
            z = STERN + ROUND + (end - STERN - ROUND) * t
            x, nx, nz = at(z)
        else:
            w, nx0, nz0 = at(end)
            r = TURN / (1 - nz0)
            a = math.asin(nz0) + (math.pi / 2 - math.asin(nz0)) * (t if part == 3 else 1.0)
            nx, nz = math.cos(a), math.sin(a)
            x, z = w - r * nx0 + r * nx, BOW - r + r * nz
            if part == 4:
                x *= 1 - t
        lean = nx
    lo, hi = HULL.bottom(z), HULL.sheer(z)
    tilt = lean * HULL.beam(z) * (1 - HULL.flat) / (hi - lo)
    return Vector((side * (x + nx * out), lo + (hi - lo) * k, z + nz * out)), Vector((side * nx, -tilt, nz)).normalized()


def along(z):
    """How far round the hull (spot's p) its side at z is."""
    return 2 + (z - STERN - ROUND) / (BOW - TURN - STERN - ROUND)


def lap(p):
    """How much higher (a share of the side's height) the lap over the tarred strake lies at p than at the bow: from amidships to the stern the tar shows
    as a line over the water, which stands at WATER with two aboard and their gear."""
    z = STERN if p < 2 else STERN + ROUND + (BOW - TURN - STERN - ROUND) * min(1.0, p - 2)
    t = min(1.0, max(0.0, (z - 4) / 22))
    return 0.5 * (1 - t * t * (3 - 2 * t)) / (HULL.sheer(z) - HULL.bottom(z))


def stops(a, b, step=3.0):
    """The places round the hull between a and b (spot's p) that a plate has to bend at, and both ends."""
    if a > b:
        return stops(b, a, step)[::-1]
    n = math.ceil((BOW - TURN - STERN - ROUND) / step)
    got = [0.0, 1.0, *(1 + i / 6 for i in range(1, 6)), *(2 + i / n for i in range(n + 1)), *(3 + i / 4 for i in range(1, 5)), 5.0]
    return [a, *(p for p in got if a + 0.02 < p < b - 0.02), b]


def half(z, y, out=0.0):
    """The hull's half width at z and the height y, out off its line."""
    w = HULL.beam(z) * (HULL.flat + (1 - HULL.flat) * share(z, y)) + out
    deep, r = STERN + ROUND - z, ROUND + out
    return w - r + math.sqrt(max(0.0, r * r - deep * deep)) if deep > 0 else w


# --- plates ---------------------------------------------------------------------------------------------------------------------------------

class Iron(Mould):
    """A Mould that lays whatever is made of the plate on its texture's bare strip, across it no wider than that."""

    def new(self):
        super().new()
        self.shift = (STRIPS[3][0], self.shift[1])
        return self

    def face(self, points, mat, uvs=None, tones=1.0, out=None):
        if uvs is None and mat["ogre_diffuse"] == "goby_plate.png":
            pts = [Vector(p) for p in points]
            a = max((q - p for p in pts for q in pts), key=lambda d: d.length).normalized()
            b = a.cross((pts[1] - pts[0]).cross(pts[2] - pts[0])).normalized()
            us, vs = [p.dot(b) / mat["tile"] for p in pts], [p.dot(a) / mat["tile"] for p in pts]
            wide = STRIPS[3][1] - STRIPS[3][0]
            k = min(1.0, wide / max(1e-6, max(us) - min(us)))
            uvs = [((u - min(us)) * k, v) for u, v in zip(us, vs)]
        super().face(points, mat, uvs, tones, out)

    def loft(self, rings, mat, *args, **kinds):
        first = len(self.faces)
        super().loft(rings, mat, *args, **kinds)
        laid = [uv for f in self.faces[first:] if f[2] for uv in f[2]]
        if laid:
            wide = STRIPS[3][1] - STRIPS[3][0]
            turned = max(u for u, _ in laid) > 1.3 * wide       # round a wide part the strip runs round it
            k = min(1.0, wide / max(1e-6, max(uv[turned] for uv in laid)))
            put = lambda uv: (uv[turned] * k, uv[not turned])  # noqa: E731
            self.faces[first:] = [(f[0], f[1], [put(uv) for uv in f[2]] if f[2] else None, *f[3:]) for f in self.faces[first:]]
        return self


def shell(x, face, back, mat, strip, tones=None, start=None, inside=None, ways=1, ends=True):
    """A plate of iron: face[j][i] its outer points, j along it and i across from its lower edge, back[j][i] those of its other side. It shows a strip of
    the plate's texture, from start along; tones: one for each point across; inside: the other side's (strip, material, tone)."""
    rows, n, tile = len(face), len(face[0]), mat["tile"]
    tones = tones or [1.0] * n
    mid, v = n // 2, [0.0]
    for a, b in zip(face, face[1:]):
        v.append(v[-1] + (Vector(b[mid]) - Vector(a[mid])).length / tile)
    row = face[rows // 2]
    across = [0.0]
    for a, b in zip(row, row[1:]):
        across.append(across[-1] + (Vector(b) - Vector(a)).length)
    start = bk.RNG.random() if start is None else start
    back_strip, back_mat, back_tone = inside or (strip, mat, 0.9)
    x.new()
    x.shift = (0.0, 0.0)
    for grid, (u0, u1), m_, ts, way in ((face, strip, mat, tones, 1), (back, back_strip, back_mat, [back_tone] * n, -1)):
        us = [u0 + (u1 - u0) * a / across[-1] for a in across]
        for j in range(rows - 1):
            for i in range(n - 1):
                q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                pts = [Vector(grid[a][b]) for a, b in q]
                other = Vector((back if way > 0 else face)[j][i])
                x.face(pts, m_, [(us[b], start + ways * v[a]) for a, b in q], [ts[b] for _, b in q], pts[0] - other)
    # The edges, bare and worn.
    u0 = STRIPS[3][0] + 0.06

    def edge(a, b, c, d, va, vb, way):
        x.face([a, b, c, d], mat, [(u0, start + va), (u0, start + vb), (u0 + 0.02, start + vb), (u0 + 0.02, start + va)], 1.3, way)
    for i, q in ((0, 1), (n - 1, n - 2)):
        for j in range(rows - 1):
            edge(face[j][i], face[j + 1][i], back[j + 1][i], back[j][i], v[j], v[j + 1], Vector(face[j][i]) - Vector(face[j][q]))
    if ends:
        for j, q in ((0, 1), (rows - 1, rows - 2)):
            for i in range(n - 1):
                edge(face[j][i], face[j][i + 1], back[j][i + 1], back[j][i], across[i] / tile, across[i + 1] / tile, Vector(face[j][i]) - Vector(face[q][i]))


def length(x, side, a, b, ks, out, mat, strip, tones=None, inside=None, dent=0.035, lapped=(0, 0, 0)):
    """A length of a strake from a to b (spot's p), its rows at the shares ks of the side's height, each going up with the lap as much as lapped says; its
    outside out off the hull's line, a little uneven."""
    seed = bk.RNG.random() * 40
    face, back = [], []
    for p in stops(a, b):
        uneven = [dent * noise.noise(Vector((p * 9.0, k * 5.0, seed))) for k in ks]
        at = [k + u * lap(p) for k, u in zip(ks, lapped)]
        face.append([spot(p, k, out + d, side)[0] for k, d in zip(at, uneven)])
        back.append([spot(p, k, out + d - PLATE, side)[0] for k, d in zip(at, uneven)])
    shell(x, face, back, mat, strip, tones, None, inside, bk.RNG.choice((-1, 1)))


def row_of(x, side, a, b, k, out, mat, pitch=1.25, r=0.16, tone=1.25, skip=(), lapped=0):
    """A row of rivets round the hull from a to b (spot's p) at the share k of its height, lapped: along the tarred strake's lap."""
    places = stops(a, b, 1.5)
    pts = [spot(p, k + lapped * lap(p), out, side)[0] for p in places]
    run = [0.0]
    for p, q in zip(pts, pts[1:]):
        run.append(run[-1] + (q - p).length)
    n = max(1, round(run[-1] / pitch))
    for i in range(n):
        s = run[-1] * (i + 0.5) / n
        j = next(q for q in range(len(run) - 1) if s <= run[q + 1] + 1e-6)
        p = places[j] + (places[j + 1] - places[j]) * (s - run[j]) / max(1e-6, run[j + 1] - run[j])
        if not any(abs(p - q) * 25 < 0.8 for q in skip if 1.9 < p < 3.1):
            at, n_ = spot(p, k + lapped * lap(p), out, side)
            x.rivet(at, n_, mat, r, tone)


def strap(x, side, p, k0, k1, out, mat, wide=1.05, rivets=4):
    """The strap over a joint between two plates, riveted to both."""
    (a, n), (b, _) = spot(p, k0, out + 0.05, side), spot(p, k1, out + 0.05, side)
    x.bar(a, b, wide, 0.24, mat, n, tones=[1.0, 1.1])
    across = (b - a).cross(n).normalized()
    for i in range(rivets):
        for u in (-0.28, 0.28):
            x.rivet(a.lerp(b, (i + 0.5) / rivets) + n * 0.12 + across * u * wide, n, mat, 0.13, 1.3)


def foot(x, at, out, r, mat, bolts=4, turn=0.4):
    """The flange a pipe of radius r stands on, with its bolts."""
    f = Frame(at, out, (0, 0, 1) if abs(Vector(out).normalized().y) > 0.9 else None)
    x.turned(f.at, f.out, [(-0.03, r + 0.30), (0.12, r + 0.30), (0.16, r + 0.26), (0.16, r + 0.1), (0.34, r + 0.05)], mat, 12, (False, True), tones=[0.9, 1.1, 1.25, 1.1, 1.0], caps_tone=(1.0, 0.6))
    for i in range(bolts):
        a = turn + math.tau * i / bolts
        x.bolt(f.p(math.cos(a) * (r + 0.19), math.sin(a) * (r + 0.19), 0.15), f.out, mat, 0.09, 0.08, 1.4)
