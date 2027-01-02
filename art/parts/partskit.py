"""What the loose parts of the electric and the steam drives share (motorkit.py, build_batteries.py, build_steamstores.py): dieselkit's Mould with a few
shapes more, their materials, and the finish that wears, measures and writes a part and draws its icon.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward); a part's origin is the middle of its underside, as it stands loose.
dieselkit's own finish is for vehicles: its dirt is spread over metres, and its icons show neither the shade nor the worn edges.
"""
import math

import bpy
from mathutils import Vector, noise

from common.blendkit import bake_vertex_ao, icons_due, join, mod_file, project, tangents, tiled_material as T
from common.ogre_mesh import mesh_file_multi
from kits.dieselkit import RNG, Frame, Mould, _axes, _bent, _dir, _mul, _sweep, flat, reseed, rrect  # noqa: F401

V = Vector
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
# How strongly the icon darkens with the vertex colours. The game multiplies displayed values (2.2 here); today's icons show bare tints (1).
ICON_GAMMA = 1.3


def materials():
    """The parts' materials. Only textures with a shininess of their own, and of the mod's own ones the files other parts use already (own_texture_name)."""
    steel = lambda name, k, tile, rough=0.55: T(name, "steel.png", tile, own=True, rough=rough, tint=(k, k * 0.985, k * 0.965))
    worn = lambda name, tint, tile, rough=0.75: T(name, "BoneLoop_DIF_WHITE_HI.dds", tile, None, rough=rough, tint=tint)
    paint = lambda name, tint, tile=11: T(name, "Scratch_C_13.dds", tile, "Scratch_C_13_n.dds", rough=0.85, tint=tint)
    return {
        "iron": steel("Iron", 0.72, 8), "dark": steel("Dark", 0.50, 7), "raw": worn("Raw", (0.50, 0.545, 0.585), 6), "alu": worn("Alu", (0.60, 0.645, 0.67), 8),
        "rust": T("Rust", "BoneLoop_DIF.dds", 8, "BoneLoop_NML.dds", rough=0.85, tint=(0.98, 0.98, 0.98)),
        "slate": paint("Slate", (0.362, 0.366, 0.384)), "ochre": paint("Ochre", (0.545, 0.43, 0.31)),
        "copper": T("Copper", "steel.png", 6, own=True, rough=0.55, tint=(0.80, 0.53, 0.385)), "brass": worn("Brass", (0.475, 0.425, 0.315), 9, 0.7),
        "enamel": T("Enamel", "relic_worn.png", 9, own=True, rough=0.93, tint=(0.60, 0.585, 0.555)),
        "plate": T("Plate", "armour.png", 9, own=True, rough=0.8, tint=(0.72, 0.71, 0.68)),
        "bakelite": T("Bakelite", "Leatheresque_DIF.dds", 6, "BoneLoop_NML.dds", rough=0.6, tint=(0.245, 0.225, 0.235)),
        "cable": T("Cable", "rope.png", 0.9, own=True, rough=0.9, tint=(0.13, 0.133, 0.145)), "binding": T("Binding", "rope.png", 2.2, own=True, rough=0.95, tint=(0.40, 0.385, 0.37)),
        "hole": T("Hole", "wall02.dds", 10, "wall02_n.dds", rough=0.95, tint=(0.24, 0.22, 0.215)),
        "leather": T("Leather", "Leatheresque_DIF.dds", 6, "Leatheresque_NML.dds", rough=0.95, tint=(0.44, 0.39, 0.40)),
        "label": T("Label", "Scratch_C_82.dds", 5, None, rough=0.95, tint=(0.475, 0.42, 0.315)),
        "sheet": paint("Sheet", (0.302, 0.325, 0.346), 15), "sheet2": T("SheetOld", "lacquer.png", 14, own=True, rough=0.95, tint=(0.372, 0.383, 0.398)),
        "umber": T("Umber", "Scratch_C_13.dds", 13, "Scratch_C_13_n.dds", rough=0.85, tint=(0.37, 0.318, 0.282)),
        "hose": T("Hose", "Tiling_Cloth_diffuse.dds", 3, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.315, 0.315, 0.32)),
        "boards": T("Boards", "OldTimber_DIF.dds", 9, "OldTimber_NML.dds", rough=0.95, tint=(0.74, 0.735, 0.72)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.7, bump=False, tint=(0.52, 0.56, 0.57)),
        "coal": T("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197)),
    }


# Where down its texture a piece may lie (from, to): a small one would otherwise show nothing but the scratched paint's black foot, a plate look new.
CALM = {"Slate": (0.13, 0.57), "Ochre": (0.13, 0.57), "Umber": (0.13, 0.62), "Label": (0.52, 0.98), "Sheet": (0.13, 0.62)}


class Part(Mould):
    """A Mould for things of the size of a hand to that of a barrel: thick plates with worn edges, nuts, cables with their lugs."""

    def steps(self, mat, rings, tones, caps=(True, True), caps_tone=(1.0, 1.0), **k):
        """A loft whose tones change at an edge and not across a face: a tone (a number or a colour) a span between two rings, or a pair (from, to)."""
        rs, ts = [], []
        for i, t in enumerate(tones):
            a, b = t if isinstance(t, tuple) and len(t) == 2 else (t, t)
            rs += [rings[i], rings[i + 1]]
            ts += [a, b]
        return self.loft(rs, mat, caps, tones=ts, caps_tone=caps_tone, **k)

    def crisp(self, mat, rings, tones, caps=(True, True), caps_tone=(1.0, 1.0)):
        """steps, but with hard corners between the sides: a squared casting, not a barrel."""
        n = len(rings[0])
        for i in range(n):
            self.steps(mat, rings, tones, (False, False), skip=[j for j in range(n) if j != i])
        return self.steps(mat, rings, tones, caps, caps_tone, skip=range(n))

    def lining(self, mat, rings, tones):
        """steps turned inside out, for the inner wall of something open: a loft by itself looks outwards, and the game doesn't draw a face from behind."""
        n = len(self.faces)
        self.steps(mat, rings, tones, (False, False))
        self.faces[n:] = [(ids[::-1], mt, uvs[::-1] if uvs else None, ts[::-1], shift) for ids, mt, uvs, ts, shift in self.faces[n:]]
        return self

    def slab(self, f, w, h, d, mat, e=0.06, cut=None, tone=1.0, worn=1.45, back=True, u=0.0, v=0.0, z=0.0, **k):
        """A thick plate on a frame, its corners cut off by cut and its edges broken by e and worn bright; back: whether its back is made as its face is, "flat" one
        without broken edges, for where it is seen only from below or from behind."""
        cut = e * 1.4 if cut is None else cut

        def ring(at, g):
            a, b, c = w / 2 - g, h / 2 - g, max(0.01, cut - g * 0.58)
            return [f.p(u + x, v + y, z + at) for x, y in ((a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b))]
        rings = [ring(0, e), ring(e, 0), ring(d - e, 0), ring(d, e)] if back is True else [ring(0, 0), ring(d - e, 0), ring(d, e)]
        tones = [_mul(tone, worn * 0.85), tone, _mul(tone, worn)] if back is True else [tone, _mul(tone, worn)]
        return self.steps(mat, rings, tones, (bool(back), True), (tone, tone), **k)

    def spun(self, at, axis, profile, tones, mat, sides=16, caps=(False, False), start=None, up=None, **k):
        """A turned part whose tones change at its edges: profile [(along the axis, radius)], a tone a span (or a pair: from, to); flats up, down and aside."""
        at, (ex, ey, w) = V(at), _axes(axis, up)
        a = math.pi / sides if start is None else start
        rings = [[at + w * t + (ex * math.cos(a + math.tau * i / sides) + ey * math.sin(a + math.tau * i / sides)) * max(r, 1e-3) for i in range(sides)] for t, r in profile]
        return self.steps(mat, rings, tones, caps, **k)

    def beam(self, a, b, w, h, mat, up=(0, 1, 0), c=0.05, caps=(True, True), tone=1.0, worn=1.4):
        """A squared bar between two points, w across and h towards up, its four long edges taken off by c."""
        a, b = V(a), V(b)
        ex, ey, _ = _axes(b - a, up)
        p, q = w / 2, h / 2
        shape = [(p, -q + c), (p, q - c), (p - c, q), (-p + c, q), (-p, q - c), (-p, -q + c), (-p + c, -q), (p - c, -q)]
        return self.loft([[o + ex * u + ey * v for u, v in shape] for o in (a, b)], mat, caps, tones=[tone, tone], side=[1.0, worn] * 4, caps_tone=(tone, tone))

    def block(self, f, w, h, d, mat, e=0.05, tone=1.0, worn=1.35, u=0.0, v=0.0, z=0.0, grain=False, back=False):
        """A plain block standing on a frame, only the edges of its outer face broken: for what there are many of; grain: a board, its grain along w; back: whether
        it is closed on the frame's side too."""
        ring = lambda t, g: [f.p(u + x, v + y, z + t) for x, y in ((w / 2 - g, -h / 2 + g), (w / 2 - g, h / 2 - g), (-w / 2 + g, h / 2 - g), (-w / 2 + g, -h / 2 + g))]
        if not e:
            return self.steps(mat, [ring(0, 0), ring(d, 0)], [(tone * 0.9, tone * 1.15)], (back, True), (tone, tone))
        self.steps(mat, [ring(0, 0), ring(d - e, 0), ring(d, e)], [(tone * 0.9, tone), tone * worn], (back, not grain), (tone, tone))
        if grain:
            k = 1 / mat["tile"]
            self.face(ring(d, e), mat, [((h / 2 + y) * k, (w / 2 + x) * k) for x, y in ((w / 2 - e, -h / 2 + e), (w / 2 - e, h / 2 - e), (-w / 2 + e, h / 2 - e), (-w / 2 + e, -h / 2 + e))], tone, f.out)
        return self

    def prism(self, shape, at, axis, wide, mat, up=None, e=0.05, tone=1.0, worn=1.4, caps=(True, True), **k):
        """An outline [(across, up)] about at, wide along the axis, its two edges broken; the outline is star-shaped about its own middle."""
        ex, ey, w = _axes(axis, up)
        at = V(at)
        mx, my = sum(p[0] for p in shape) / len(shape), sum(p[1] for p in shape) / len(shape)

        def ring(t, g):
            out = []
            for x, y in shape:
                q = math.hypot(x - mx, y - my) or 1.0
                s = max(0.0, 1 - g / q)
                out.append(at + w * t + ex * (mx + (x - mx) * s) + ey * (my + (y - my) * s))
            return out
        rings = [ring(-wide / 2, e), ring(-wide / 2 + e, 0), ring(wide / 2 - e, 0), ring(wide / 2, e)]
        return self.steps(mat, rings, [_mul(tone, worn), tone, _mul(tone, worn)], caps, (tone, tone), **k)

    def disc(self, at, axis, r, wide, mat, sides=12, e=0.05, tone=1.0, worn=1.4, caps=(True, True), start=None, up=None, **k):
        """A turned disc or short drum about at, its two edges broken."""
        a = math.pi / sides if start is None else start
        return self.prism([(math.cos(a + math.tau * i / sides) * r, math.sin(a + math.tau * i / sides) * r) for i in range(sides)], at, axis, wide, mat, up, e, tone, worn, caps, **k)

    def nut(self, at, out, mat, r=0.13, h=None, tone=1.25, sides=6):
        """A hexagonal bolt's head."""
        at, (ex, ey, w) = V(at), _axes(out)
        h, s = r * 0.8 if h is None else h, RNG.uniform(0, 1)
        ring = lambda t, q: [at + w * t + (ex * math.cos(s + math.tau * i / sides) + ey * math.sin(s + math.tau * i / sides)) * q for i in range(sides)]
        return self.loft([ring(-0.03, r), ring(h, r * 0.94)], mat, (False, True), tones=[tone * 0.62, tone * 1.12], caps_tone=(1, tone), wrap=False)

    def dome(self, at, out, mat, r=0.09, tone=1.2):
        """A rivet's head, four-sided."""
        at, (ex, ey, w) = V(at), _axes(out)
        self.new()
        s = RNG.uniform(0, 1.5)
        ring = [at - w * 0.02 + (ex * math.cos(s + math.tau / 4 * i) + ey * math.sin(s + math.tau / 4 * i)) * r for i in range(4)]
        for i in range(4):
            self.face([ring[i], ring[(i + 1) % 4], at + w * r * 0.55], mat, None, [_mul(tone, 0.7), _mul(tone, 0.7), _mul(tone, 1.25)], w)
        return self

    def sign(self, f, w, h, m, u=0.0, v=0.0, z=0.0):
        """A faded plate with a bolt of lightning on it."""
        self.block(f, w, h, 0.03, m["label"], 0.01, worn=1.1, u=u, v=v, z=z)
        self.new()
        k = min(w * 1.1, h) * 0.42
        for shape in ((0.16, 1.0), (-0.52, -0.08), (0.10, 0.10)), ((-0.16, -1.0), (0.52, 0.08), (-0.10, -0.10)):
            self.face([f.p(u + a * k, v + b * k, z + 0.05) for a, b in shape], m["dark"], None, 0.55, f.out)

    def cable(self, points, r, mat, sides=6, bend=None, steps=1, caps=(False, False), tone=1.0):
        """A lead through points, its corners bent wide."""
        path = _bent([V(p) for p in points], r * 4 if bend is None else bend, steps)
        rings, _ = _sweep(path, [r] * len(path), sides)
        return self.loft(rings, mat, caps, tones=[_mul(tone, RNG.uniform(0.9, 1.12)) for _ in rings])

    def lug(self, at, along, out, mat, r=0.13, nut=None):
        """A cable's shoe: its sleeve ends at at and runs on along, flattened, to a hole with its nut; out: the side the nut is on. Returns the hole's middle."""
        at, o = V(at), _dir(out)
        w = (_dir(along) - o * _dir(along).dot(o)).normalized()
        side = w.cross(o)
        ring = lambda t, a, b: [at + w * t + side * (a * x) + o * (b * y) for x, y in ((1, -0.6), (1, 0.6), (0, 1.1), (-1, 0.6), (-1, -0.6), (0, -1.1))]
        flat = lambda t: [at + w * t + side * (r * 1.5 * x) + o * (r * 0.42 * y) for x, y in ((1, -1), (1, 1), (0, 1.02), (-1, 1), (-1, -1), (0, -1.02))]
        self.loft([ring(-r * 1.6, r * 1.1, r * 1.1), ring(r * 0.5, r * 1.1, r * 1.1), flat(r * 1.3), flat(r * 3.4)], mat, tones=[1.0, 1.15, 1.0, 1.2])
        hole = at + w * r * 2.4 + o * r * 0.42
        if nut:
            self.nut(hole, o, nut, r * 0.95)
        return hole


# --- the finish -----------------------------------------------------------------------------------------------------------------------------

DUST = (1.05, 1.0, 0.92)      # the colour of the dust, as a share of its brightness
CLEAN = ("Glass",)
DEEP = {"Iron": 0.38, "Dark": 0.38, "Rust": 0.40, "Hole": 0.3, "Coal": 0.45}      # how dark a fold gets, else 0.5


def _weather(size, seed):
    """How the years lie on a part, its dirt spread over the part whatever its size: a point's game place and normal to a factor each of red, green and blue,
    and how much of an edge's wear there is (1 as its tone says)."""
    big, small = max(size) * 0.42, max(size) * 0.13

    def fn(p, n, name):
        if name.startswith(CLEAN):
            return (1.0, 1.0, 1.0), 1.0
        t = min(1.0, max(0.0, p[1] / (size[1] * 0.6))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / big + seed, p[1] / big, p[2] / big)))
        fine = 0.5 + 0.5 * noise.noise(V((p[0] / small + seed, p[1] / small / 1.6, p[2] / small)))
        base = (0.80 + 0.20 * t) * (1.10 - 0.26 * k) * (1.08 - 0.22 * fine)
        up = max(0.0, n[1] - 0.3) / 0.7
        dust = min(1.0, up * (0.35 + 0.7 * k) + (1 - t) * 0.45)
        base *= 1 + 0.16 * up * (0.3 + 0.8 * k) - 0.14 * max(0.0, -n[1])
        bare = noise.noise(V((p[2] / small * 0.7 + seed, p[0] / small * 0.7, p[1] / small * 0.7)))
        return tuple(base * (1 + (d - 1) * dust) for d in DUST), min(1.25, max(0.1, 0.72 + 1.3 * bare))
    return fn


def _fit(ob, size, path):
    """Brings the part to its exact size, the origin in the middle of its underside, and says how far off it was: a slip in its measures, not a way to scale."""
    me = ob.data
    co = [(-v.co.x, v.co.z, v.co.y) for v in me.vertices]
    lo, hi = ([f(p[k] for p in co) for k in range(3)] for f in (min, max))
    s = [size[k] / (hi[k] - lo[k]) for k in range(3)]
    print(f"SIZE {path.rsplit('/', 1)[-1]}: {' x '.join(f'{k:g}' for k in size)}, built {[round(a, 3) for a in lo]} to {[round(a, 3) for a in hi]}")
    if max(abs(k - 1) for k in s) > 0.05:
        raise ValueError("too far from its size")
    mid = ((lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2)
    for v, p in zip(me.vertices, co):
        x, y, z = ((p[k] - mid[k]) * s[k] for k in range(3))
        v.co = (-x, z, y)
    me.update()


def _shown(mat):
    """The game's colours and texture places, which _export leaves in the corners' "years" and "places", in the material's nodes, so that the icon has them."""
    if mat.get("tint_shown"):
        return
    mat["tint_shown"] = True                                                 # blendkit.tint_for_render leaves it alone
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    bsdf, image = nodes.get("Principled BSDF"), next((n for n in nodes if n.type == "TEX_IMAGE"), None)
    colour, gamma = nodes.new("ShaderNodeVertexColor"), nodes.new("ShaderNodeGamma")
    colour.layer_name, gamma.inputs["Gamma"].default_value = "years", ICON_GAMMA
    links.new(colour.outputs["Color"], gamma.inputs["Color"])
    if image is None:
        links.new(gamma.outputs["Color"], bsdf.inputs["Base Color"])
        return
    places, times = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeVectorMath")
    places.uv_map, times.operation, image.projection = "places", "MULTIPLY", "FLAT"
    links.new(places.outputs["UV"], image.inputs["Vector"])
    links.new(image.outputs["Color"], times.inputs[0])
    links.new(gamma.outputs["Color"], times.inputs[1])
    links.new(times.outputs["Vector"], bsdf.inputs["Base Color"])


def _calmed(ob):
    """For the faces of every piece whose material has a calm stretch (CALM): how far it has to move down its texture to lie in it."""
    me, pieces, move = ob.data, {}, {}
    shifts, own = me.attributes["uv_shift"].data, me.attributes["uv_own"].data
    for poly in me.polygons:
        mat = ob.material_slots[poly.material_index].material
        if mat.name not in CALM:
            continue
        face, (du, dv) = (-poly.normal.x, poly.normal.z, poly.normal.y), shifts[poly.index].vector
        for loop in poly.loop_indices:
            co = me.vertices[me.loops[loop].vertex_index].co
            v = own[loop].vector[1] if own[loop].vector[2] > 0.5 else project((-co.x, co.z, co.y), face, mat["tile"])[1]
            pieces.setdefault((mat.name, du, dv), ([], []))[0].append(v)
        pieces[mat.name, du, dv][1].append(poly.index)
    for (name, _, dv), (vs, faces) in pieces.items():
        low, high = CALM[name]
        room = (high - low) - (max(vs) - min(vs))
        start = low + dv * room if room > 0 else max(0.0, low + room / 2)
        for i in faces:
            move[i] = start - min(vs) - dv
    return move


def _export(ob, prefix, path, weather):
    """blendkit.export_tiled with the Mould's tones, leaving each corner's colour and texture place in the object for the icon."""
    me = ob.data
    me.calc_loop_triangles()
    normals, ao = [c.vector.copy() for c in me.corner_normals], me.color_attributes.get("ao")
    shifts, own, tones = (me.attributes[k].data for k in ("uv_shift", "uv_own", "tone"))
    places, colours = me.uv_layers.new(name="places"), []
    groups, move = {}, _calmed(ob)
    for poly in me.polygons:
        mat = ob.material_slots[poly.material_index].material
        face, deep = (-poly.normal.x, poly.normal.z, poly.normal.y), DEEP.get(mat.name, 0.5)
        for loop in poly.loop_indices:
            co, n = me.vertices[me.loops[loop].vertex_index].co, normals[loop]
            uv = own[loop].vector[:2] if own[loop].vector[2] > 0.5 else project((-co.x, co.z, co.y), face, mat["tile"])
            uv = (uv[0] + shifts[poly.index].vector[0], uv[1] + shifts[poly.index].vector[1] + move.get(poly.index, 0.0))
            light = 1.0 if ao is None or mat.name.startswith(CLEAN) else deep + (1 - deep) * ao.data[loop].color[0]
            years, bare = weather((-co.x, co.z, co.y), (-n.x, n.z, n.y), mat.name)
            worn = [1 + (k - 1) * bare if k > 1 else k for k in tones[loop].vector]
            colours.append(tuple(min(1.0, max(0.0, light * t * d * k)) for t, d, k in zip(mat["tint"], years, worn)))
            places.data[loop].uv = (uv[0], 1 - uv[1])
    shown = me.color_attributes.new("years", "FLOAT_COLOR", "CORNER")
    for loop, c in enumerate(colours):
        shown.data[loop].color = (*c, 1.0)
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat.name, ([], [], {}))
        over = sum((normals[i] for i in tri.loops), V()).dot(tri.normal) <= 0.02
        for loop in tri.loops:
            co, n, (u, v) = me.vertices[me.loops[loop].vertex_index].co, tri.normal if over else normals[loop], places.data[loop].uv
            vertex = ((-co.x, co.z, co.y), (-n.x, n.z, n.y), (u, 1 - v), tuple(round(255 * c) for c in colours[loop]) + (255,))
            key = (*(round(c, 4) for c in vertex[0]), *(round(c, 3) for c in vertex[1]), *(round(c, 5) for c in vertex[2]), vertex[3])
            if key not in index:
                index[key] = len(verts)
                verts.append(vertex)
            idx.append(index[key])
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi([(prefix + name, tangents(verts, idx), idx) for name, (verts, idx, _) in groups.items()]))
    used = [bpy.data.materials[name] for name in groups]
    print(f"wrote {path}: {len(me.loop_triangles)} triangles in {len(used)} materials")
    for mat in used:
        _shown(mat)
    icons_due(ob, path)
    return used


def finish(name, parts, path, prefix, size, samples=64, seed=0.0):
    """Joins the parts, brings them to size (x, y, z), bakes, wears and writes them as path, the materials named prefix + name, and draws the icon when it
    is asked for. Returns the materials used, for blendkit.write_tiled_materials (the lists of several parts added up)."""
    body = join(name, flat(parts), 46)
    _fit(body, size, path)
    bake_vertex_ao(body, samples)
    used = _export(body, prefix, path, _weather(size, seed))
    body.hide_render = True                                                  # it would shade the next one
    return used
