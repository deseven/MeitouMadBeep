"""What the Firefly and its small brother, the Fly, are made of: their materials, the hoop, the rivets, and how plates, beams and the weather are
laid on. Big plates of one worn paint lie between equal heavy hoops of dark iron; every hoop, strap and rail has the same section (HOOP), a
broad band with a raised spine and a row of rivets on either shoulder.

    import firefly_look as look
    m = look.materials()
    parts += [look.hoop("hoop", look.round_body(BODY, 14, steps=36), m["iron"])]
    parts += [look.rivets("rivets", look.hoop_rivets(look.round_body(BODY, 14, steps=36)), m["iron"])]
    parts += [look.panel("side", lambda u, v: BODY.at(2 + 12 * u, 48 - 84 * v), 4, 8, m["paint"], rng, inside=m["steel"])]
    look.export(ob, "MadBeepFly", path, look.weather(ground=-9))

Game points throughout (units of 10 cm; x across, +x the left, y up, z forward), as formkit has them.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector, noise

import formkit as fk
from blendkit import B, icons_due, mesh_file_multi, mesh_object, mod_file, project, tangents, tiled_material

V = fk.V

# The section of every hoop, strap and rail: (across, over what it lies on). Its feet go 0.4 into the plates.
HOOP = ((-1.6, -0.4), (-1.6, 0.42), (-0.78, 0.55), (-0.55, 1.3), (0.55, 1.3), (0.78, 0.55), (1.6, 0.42), (1.6, -0.4))
# The rivets: in pairs, one on each shoulder of the hoop, this far from its middle and this far apart along it.
RIVET_R, RIVET_H, RIVET_AT, RIVET_PITCH = 0.35, 0.30, 1.19, 4.0

# The paint is the picture of one great painted gate: what one picture covers (units across and down), and the parts of it without its cracked
# weld, its handles, its dark edges and the weeds at its foot (u from, to; v from, to). Every plate gets a piece of it, upright, so that its
# water runs down the plate (gate).
PAINT_SIZE = (40.0, 30.0)
PAINT_PARTS = ((0.545, 0.982, 0.035, 0.945), (0.268, 0.982, 0.035, 0.775))


def materials():
    def t(name, diffuse, tile, normal=None, **k):
        return tiled_material(name, diffuse, tile, normal, **k)

    white = "BoneLoop_DIF_WHITE_HI.dds"
    return {
        # The one paint: pale bone grey, the gate's green taken out of it. It and the iron are warmer than they should look: the game's light at
        # noon turns a neutral grey blue, and paint and iron alike.
        "paint": t("Paint", "basicGate.dds", PAINT_SIZE[0], "basicGate_n.dds", tint=(0.60, 0.54, 0.535)),
        # Frame, hoops and beams: dark iron. Bare worn steel: cut edges, the rings' inside, blades, rods, feet.
        "iron": t("Iron", white, 24, None, tint=(0.225, 0.205, 0.185)),
        "steel": t("Steel", white, 26, None, tint=(0.43, 0.42, 0.43)),
        "timber": t("Timber", "OldTimber_DIF.dds", 14, "OldTimber_NML.dds", tint=(0.62, 0.54, 0.47)),
        "canvas": t("Canvas", "Tiling_Cloth_diffuse.dds", 12, "Tiling_Cloth_normal.dds", tint=(0.345, 0.345, 0.34)),
        "hide": t("Hide", "Leatheresque_DIF.dds", 10, "Leatheresque_NML.dds", tint=(0.46, 0.41, 0.39)),
        # The accent, for one small thing: ochre paint, faded.
        "ochre": t("Ochre", "METAL0059.dds", 16, "METAL0059_n.dds", tint=(0.30, 0.335, 0.36)),
        "lens": t("Lens", "GalvRoof.dds", 10, tint=(0.62, 0.55, 0.40)),
    }


# --- plates --------------------------------------------------------------------------------------------------------------------------------

def shade(ob, by):
    """Gives all faces of ob a shade of its own (1 as it is), read by export."""
    fk.apply(ob)
    me = ob.data
    delta = me.attributes.get("shade_delta") or me.attributes.new("shade_delta", "FLOAT", "FACE")
    delta.data.foreach_set("value", [by - 1] * len(me.polygons))
    return ob


def gate(ob, rng, turn=False, only=None):
    """Lays the paint on ob: every face's own way across it and down it (uv_own; the projection where it has none) in units, moved to a random
    place within one of the picture's good parts, made smaller only where a plate is larger than those. turn swaps across and down; only is the name of the
    material whose faces it touches (default: all)."""
    fk.apply(ob)
    me = ob.data
    own = me.attributes.get("uv_own") or me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    tile = me.materials[0]["tile"]
    groups = {}
    for f in me.polygons:
        if only and me.materials[f.material_index].name != only:
            continue
        n = f.normal
        face = (-n.x, n.z, n.y)
        for i in f.loop_indices:
            x, y, z = own.data[i].vector
            if z > 0.5:
                key, uv = "own", (x * tile, -y * tile)
            else:
                c = me.vertices[me.loops[i].vertex_index].co
                k = max(range(3), key=lambda j: abs(face[j]))
                key, uv = (k, face[k] > 0), project((-c.x, c.z, c.y), face, 1)
            groups.setdefault(key, []).append((i, uv[::-1] if turn else uv))
    for loops in groups.values():
        us, vs = [uv[0] / PAINT_SIZE[0] for _, uv in loops], [uv[1] / PAINT_SIZE[1] for _, uv in loops]
        fits = [(min(1.0, (b - a) / max(1e-6, max(us) - min(us)), (d - c) / max(1e-6, max(vs) - min(vs))), (a, b, c, d)) for a, b, c, d in PAINT_PARTS]
        k = max(f for f, _ in fits)
        u0, u1, v0, v1 = rng.choice([part for f, part in fits if f == k])
        du = rng.uniform(u0, u1 - k * (max(us) - min(us))) - k * min(us)
        dv = rng.uniform(v0, v1 - k * (max(vs) - min(vs))) - k * min(vs)
        for (i, _), u, v in zip(loops, us, vs):
            own.data[i].vector = (u * k + du, v * k + dv, 1.0)
    return ob


def steps(n):
    """The parameters 0 to 1 of a plate's cells: n of them, or as given."""
    return [i / n for i in range(n + 1)] if isinstance(n, int) else list(n)


def panel(name, at, across, down, mat, rng, thickness=0.8, outward=None, inside=None, rim=None, tone=(0.92, 1.06)):
    """A plate over at(u, v): u across it, v down it, 0 to 1 (across and down: how many cells, or their edges). thickness grows inward; its
    inner face and its cut edges can have other materials. Painted plates get their piece of the gate."""
    ob = fk.grid(name, [[at(u, v) for u in steps(across)] for v in steps(down)], mat, thickness, outward=outward)
    if thickness and (inside or rim):
        fk.lined(ob, inside, rim or inside)
    if mat.name == "Paint":
        gate(ob, rng, only="Paint")
    return shade(ob, rng.uniform(*tone))


# --- hoops and rivets ----------------------------------------------------------------------------------------------------------------------

def hoop(name, way, mat, closed=True, scale=1.0, section=HOOP, under=False):
    """The hoop along way: a list of functions (u, v) -> point, one a step, u across the hoop and v over what it lies on. Its underside is left
    out, as it lies in the plates; under keeps it (a strap over a gap)."""
    rows = [[at(u * scale, v * (scale if v > 0 else 1)) for at in way] for u, v in section]
    rows.append(rows[0])
    ob = fk._ring_solid(name, rows, mat, closed, 0)
    if under:
        return ob
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    n = len(way) if closed else len(way) - 1
    under = [bm.faces[(len(section) - 1) * n + i] for i in range(n)]
    bmesh.ops.delete(bm, geom=under, context="FACES_ONLY")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def round_body(body, z, a0=0.0, a1=360.0, steps=36):
    """The way of a hoop round a formkit Body at z, over the arc a0..a1, lying on its skin."""
    whole = abs(a1 - a0) >= 359.9

    def step(a):
        def at(u, v):
            p, n = V(body.at(z + u, a)), body.normal(z, a)
            n = Vector((n.x, n.y, 0)).normalized()
            return tuple(p + n * v)
        return at

    return [step(a0 + (a1 - a0) * i / steps) for i in range(steps if whole else steps + 1)]


def along(points, normals, side):
    """The way of a strap through points: normals the way it faces at each, side the direction across it."""
    s = V(side).normalized()

    def step(p, n):
        p, n = V(p), V(n).normalized()
        return lambda u, v: tuple(p + s * u + n * v)

    return [step(p, n) for p, n in zip(points, normals)]


def hoop_rivets(way, closed=True, scale=1.0, pitch=RIVET_PITCH, keep=None, off=0.5):
    """The places of a hoop's rivets [(point, normal)]: pairs on its two shoulders, pitch apart along it; keep(point) drops some."""
    mids = [V(at(0, 0)) for at in way]
    if closed:
        mids.append(mids[0])
    length = [0.0]
    for a, b in zip(mids, mids[1:]):
        length.append(length[-1] + (b - a).length)
    n = max(1, round(length[-1] / pitch))
    out = []
    for k in range(n):
        s = length[-1] * (k + off) / n
        i = next(j for j in range(len(length) - 1) if s <= length[j + 1])
        t = (s - length[i]) / max(1e-9, length[i + 1] - length[i])
        a, b = way[i], way[(i + 1) % len(way)]
        for side in (-1, 1):
            low, high = (V(a(side * RIVET_AT * scale, v)).lerp(V(b(side * RIVET_AT * scale, v)), t) for v in (0.47 * scale, 1.47 * scale))
            if keep is None or keep(low):
                out.append((low, (high - low).normalized()))
    return out


def rivets(name, spots, mat, radius=RIVET_R, height=RIVET_H, sides=5):
    """Round rivet heads at [(point, normal)] as one part."""
    bm = bmesh.new()
    for p, n in spots:
        u, v, w = fk._frame(n)
        rings = [[bm.verts.new(B(V(p) + w * h + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r)) for k in range(sides)]
                 for h, r in ((-0.08, radius), (height, radius * 0.55))]
        for k in range(sides):
            bm.faces.new((rings[0][k], rings[0][(k + 1) % sides], rings[1][(k + 1) % sides], rings[1][k])).smooth = True
        bm.faces.new(rings[1]).smooth = True
    bm.normal_update()
    ob = mesh_object(name, bm, mat)
    # The frame may be left-handed in Blender's space: every head is turned outward.
    me, per, flip = ob.data, sides + 1, []
    for i, f in enumerate(me.polygons):
        p, n = spots[i // per]
        c = f.center - B(tuple(V(p) - V(n).normalized() * radius))
        if f.normal.dot(c) < 0:
            flip.append(i)
    if flip:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.reverse_faces(bm, faces=[bm.faces[i] for i in flip])
        bm.to_mesh(me)
        bm.free()
    return ob


# --- beams ---------------------------------------------------------------------------------------------------------------------------------

def girder(name, stops, across, up, mat, ch=0.4):
    """A box beam through stops [(middle, width along across, height along up)], its long edges chamfered."""
    s, t = V(across).normalized(), V(up).normalized()
    rows = [[] for _ in range(8)]
    for c, w, h in stops:
        w, h = w / 2, h / 2
        for row, (x, y) in zip(rows, ((-w, -h + ch), (-w, h - ch), (-w + ch, h), (w - ch, h), (w, h - ch), (w, -h + ch), (w - ch, -h), (-w + ch, -h))):
            row.append(tuple(V(c) + s * x + t * y))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, False, 0)


# --- the weather ---------------------------------------------------------------------------------------------------------------------------

def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def weather(ground, standing=None, seed=0.0):
    """What export multiplies the colours by, dirt(point, normal, material's name): sand on what faces up, mud and shadow towards the ground, uneven
    patches; and rust in the paint only where water stands: standing(point), 0 to 1, breaks up into patches."""
    def dirt(p, n, name):
        k = 0.5 + 0.5 * noise.noise(Vector((p[0] / 9 + seed, p[1] / 9, p[2] / 9)))
        low = _smooth(ground, ground + 9, p[1])
        base = (0.70 + 0.30 * low) * (1 - 0.14 * k) * (1.0 if n[1] > -0.35 else 0.88)
        sand = _smooth(0.35, 0.95, n[1]) * (0.55 + 0.45 * k)
        sand = max(sand, 0.55 * (1 - _smooth(ground, ground + 5, p[1])))
        to = {"Paint": (1.10, 0.99, 0.85), "Ochre": (1.10, 1.00, 0.89), "Iron": (1.42, 1.26, 1.08), "Steel": (1.17, 1.09, 0.98)}.get(name, (1.14, 1.06, 0.94))
        colour = [base * (1 + (c - 1) * sand) for c in to]
        wet = standing(p) if standing and name == "Paint" else 0
        if wet > 0:
            wet *= _smooth(0.30, 0.62, 0.5 + 0.8 * noise.noise(Vector((p[0] / 4 + seed + 3, p[1] / 5, p[2] / 4))))
            colour = [c * (1 + (f - 1) * wet) for c, f in zip(colour, (0.84, 0.62, 0.48))]
        return colour
    return dirt


def export(ob, prefix, path, dirt=None):
    """blendkit.export_tiled with the corner's normal given to dirt(point, normal, material's name) -> three factors, and without its shift of the
    textures (gate places the paint). Returns the materials used."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector for c in me.corner_normals]
    ao, deltas, own = me.color_attributes.get("ao"), me.attributes.get("shade_delta"), me.attributes.get("uv_own")
    groups = {}
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat.name, ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        # A sliver whose normals point away from its winding gets its own flat normal.
        over = sum((normals[i] for i in tri.loops), Vector()).dot(fn) <= 0.02
        for loop in tri.loops:
            co = me.vertices[me.loops[loop].vertex_index].co
            n = fn if over else normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = project(p, face, mat["tile"])
            if own is not None and own.data[loop].vector[2] > 0.5:
                uv = tuple(own.data[loop].vector[:2])
            light = 1.0 if ao is None else 0.6 + 0.4 * ao.data[loop].color[0]
            light *= 1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0)
            colour = tuple(int(round(255 * min(1.0, light * t * d))) for t, d in zip(mat["tint"], dirt(p, nn, mat.name) if dirt else (1, 1, 1))) + (255,)
            key = (*(round(c, 4) for c in p), *(round(c, 3) for c in nn), round(uv[0], 5), round(uv[1], 5), colour)
            if key not in index:
                index[key] = len(verts)
                verts.append((p, nn, uv, colour))
            idx.append(index[key])
    submeshes, used = [], []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        submeshes.append((prefix + name, tangents(verts, idx), idx))
        used.append(bpy.data.materials[name])
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(submeshes))
    print(f"wrote {path}: {sum(len(v) for _, v, _ in submeshes)} vertices in {len(submeshes)} submeshes")
    icons_due(ob, path)
    return used
