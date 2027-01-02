"""How the years lie on a casting, the runs under its lips, and the finish."""
import math
import random

import bpy
import numpy as np
from mathutils import noise
from mathutils.bvhtree import BVHTree

from common import formkit as fk
from common.blendkit import bake_vertex_ao, icons_due, join, mod_file, project, tangents, vary
from common.ogre_mesh import mesh_file_multi
from kits.castkit.base import RNG, YEARS
from kits.mouldkit import V, flat

SAND = (1.03, 1.0, 0.94)      # the colour of the dust, as a share of its brightness
CLEAN = ("Lamp",)


def _weather(low, high, seed):
    """How the desert lies on a point: its game place, its normal and its material's name to a factor each of red, green and blue."""
    def fn(p, n, name):
        if name.startswith(CLEAN):
            return 1.0, 1.0, 1.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / 13 + seed, p[1] / 13, p[2] / 13)))
        up = max(0.0, n[1] - 0.35) / 0.65
        base = (0.76 + 0.24 * t) * (1.05 - 0.20 * k) * (1 + 0.12 * up * (0.3 + 0.8 * k))
        dust = min(1.0, up * (0.3 + 0.7 * k) + (1 - t) * 0.5)
        return tuple(base * (1 + (d - 1) * dust) for d in SAND)
    return fn


def _runs(points, tris, corners, normals, places, wet, lit, rust, amount, rng):
    """Runs of rust under what is dark: narrow tongues on the skin below lips and grooves, cut along the skin's own triangles, rust in their middle and
    exactly the skin at their edges. points, tris: the skin; corners, normals, places: a colour, a normal and a place in the texture for each corner; wet: how
    dark a corner of a casting is (0 none), lit: how much sky it sees; rust: a triangle's colour in the middle of a run. Returns
    [(three (point, normal, uv, colour), the triangle under them)]."""
    tree = BVHTree.FromPolygons([tuple(p) for p in points], [tuple(int(i) for i in t) for t in tris])
    starts = np.argwhere((wet > 0.42) & (lit > 0.40))
    if not len(starts) or amount <= 0:
        return []
    at = [[V(points[i]) for i in t] for t in tris]
    across = [(b - a).cross(c - a) for a, b, c in at]

    def share(p, i, n):
        """A point's weights in a triangle of the skin, seen along n."""
        a, b, c = at[i]
        big = max(across[i].dot(n), 1e-9)
        return (c - b).cross(p - b).dot(n) / big, (a - c).cross(p - c).dot(n) / big, (b - a).cross(p - a).dot(n) / big

    def lay(shape, n):
        """A triangle [(point, how rusty)] cut along the triangles of the skin under it. Returns how much of it (seen along n) found no skin."""
        size = lambda a, b, c: abs((b - a).cross(c - a).dot(n))  # noqa: E731
        mid, bare = (shape[0][0] + shape[1][0] + shape[2][0]) / 3, size(*(p for p, _ in shape))
        for _, _, i, _ in tree.find_nearest_range(mid, max((p - mid).length for p, _ in shape)):
            if across[i].length < 1e-3 or across[i].normalized().dot(n) < 0.3 or not wet[i].max() > 0:
                continue
            poly = [(*share(p, i, n), f) for p, f in shape]
            for k in range(3):
                cutted = []
                for u, v in zip(poly[-1:] + poly[:-1], poly):
                    if (u[k] >= 0) != (v[k] >= 0):
                        t = u[k] / (u[k] - v[k])
                        cutted.append(tuple(x + (y - x) * t for x, y in zip(u, v)))
                    if v[k] >= 0:
                        cutted.append(v)
                poly = cutted
                if len(poly) < 3:
                    break
            if len(poly) < 3:
                continue
            made = []
            for *w, f in poly:
                nn = sum((V(normals[i][j]) * w[j] for j in range(3)), V((0, 0, 0))).normalized()
                colour = sum(corners[i][j] * w[j] for j in range(3)) * (1 + (np.array(rust[i]) - 1) * f)
                made.append((sum((at[i][j] * w[j] for j in range(3)), V((0, 0, 0))) + nn * (0.004 + 0.021 * min(1.0, f * 4)), nn, tuple(sum(places[i][j][k] * w[j] for j in range(3)) for k in (0, 1)), colour))
            for j in range(1, len(made) - 1):
                tri = (made[0], made[j], made[j + 1])
                x = (tri[1][0] - tri[0][0]).cross(tri[2][0] - tri[0][0])
                bare -= size(*(p for p, *_ in tri))
                if x.length > 1e-5:
                    out.append((tri if x.dot(tri[0][1] + tri[1][1] + tri[2][1]) > 0 else tri[::-1], i))
        return max(bare, 0.0)
    area = np.array([n.length / 2 for n in across])
    count = int(min(700, amount * area[wet.max(1) > 0].sum() / 130))
    out, taken, lines = [], [], np.empty((0, 4))
    for _ in range(count * 6):
        if len(taken) >= count:
            break
        t, c = starts[rng.randrange(len(starts))]
        p = at[t][c].lerp(at[t][(c + 1) % 3], rng.random() * 0.6) + V((rng.uniform(-0.6, 0.6), 0, rng.uniform(-0.6, 0.6)))
        if any((p - q).length < 1.1 for q in taken[-160:]):
            continue
        long, wide, deep = rng.choice((3.5, 5.0, 7.0, 10.0, 14.0)) * rng.uniform(0.8, 1.2), rng.uniform(0.8, 2.2), rng.uniform(0.6, 1.0)
        steps = max(6, round(long / 1.6))
        way, q = [], p
        while len(way) <= steps:
            q, _, i, _ = tree.find_nearest(q)
            w = share(q, i, across[i])
            n = sum((V(normals[i][j]) * w[j] for j in range(3)), V((0, 0, 0))).normalized()
            down = V((0, -1, 0)) - n * -n.y
            if down.length < 0.45 or n.y < -0.55 or not wet[i].max() > 0 or (way and way[-1][1].dot(n) < 0.5):
                break
            way.append((q, n, n.cross(down).normalized()))
            q = q + down.normalized() * (long / steps)
        while len(way) > 2 and (way[1][0] - way[0][0]).normalized().dot((way[2][0] - way[1][0]).normalized()) < 0.9:       # it starts below a bend, not as a hook
            way.pop(0)
        face = None
        while len(way) > 2:             # seen along one direction, so that its pieces meet at the skin's edges
            face = sum((n for _, n, _ in way), V((0, 0, 0))).normalized()
            if min(n.dot(face) for _, n, _ in way) > 0.6:
                break
            way.pop()
        if len(way) < 4 or (way[-1][0] - way[0][0]).length < 1.8 * wide:      # cut short it would be a patch, not a tongue
            continue
        # Two of them never lie over each other: they would be two faces in one plane.
        line = np.array([(*a[0].lerp(b[0], k / 3), wide * 0.6) for a, b in zip(way, way[1:]) for k in range(1, 4)] + [(*way[0][0], wide * 0.6)])
        if (np.linalg.norm(line[:, None, :3] - lines[None, :, :3], axis=2) < line[:, None, 3] + lines[None, :, 3] + 0.1).any():
            continue
        rows = []
        for j, (q, n, side) in enumerate(way):
            t = j / (len(way) - 1)
            w = wide * min(1.0, t * 5) * (1 - t) ** 0.6 * (1 + 0.2 * math.sin(t * long * 0.77 + long)) / 2
            f = deep * min(1.0, t * 4) * (1 - t ** 2) ** 0.7
            rows.append([(q - side * w, 0.0), (q, f), (q + side * w, 0.0)])
        before, bare = len(out), 0.0
        for j, (a, b) in enumerate(zip(rows, rows[1:])):
            for k in (0, 1):
                if j + 2 < len(rows):
                    bare += lay((a[k], b[k], b[k + 1]), face)
                if j:
                    bare += lay((a[k], b[k + 1], a[k + 1]), face)
        if bare > 0.12 * wide * long:           # half of it would hang over an edge or lie on skin turned away: a rag, not a run
            del out[before:]
            continue
        lines = np.concatenate([lines, line])
        taken.append(p)
    return out


def export(ob, prefix, path, weather, casts, runs=1.0):
    """blendkit.export_tiled with the kit's tones, the castings' own normals and a weather that knows which way a face looks; casts: how the names of
    the poured materials begin, which the runs are drawn on."""
    me = ob.data
    me.calc_loop_triangles()
    normals, ao = [c.vector for c in me.corner_normals], me.color_attributes.get("ao")
    shifts, deltas, own, tones, smooth = (me.attributes.get(k) for k in ("uv_shift", "shade_delta", "uv_own", "tone", "own_normal"))
    groups, skin, shades, turns, wet, sky, places = {}, [], [], [], [], [], []
    names = [slot.material.name for slot in ob.material_slots]
    poured = [n.startswith(casts) for n in names]

    def add(name, p, nn, uv, rgb):
        verts, idx, index = groups.setdefault(name, ([], [], {}))
        colour = tuple(int(round(255 * min(1.0, max(0.0, c)))) for c in rgb) + (255,)
        key = (*(round(c, 4) for c in p), *(round(c, 3) for c in nn), *(round(c, 5) for c in uv), colour)
        if key not in index:
            index[key] = len(verts)
            verts.append((tuple(p), tuple(nn), uv, colour))
        idx.append(index[key])
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        name = mat.name
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        ns = [V(smooth.data[i].vector) if smooth is not None and V(smooth.data[i].vector).length > 0.5 else normals[i] for i in tri.loops]
        over = sum(ns, V()).dot(fn) <= 0.02
        shift = shifts.data[tri.polygon_index].vector if shifts is not None else (0.0, 0.0)
        delta = deltas.data[tri.polygon_index].value if deltas is not None else 0.0
        rgbs, nns, dark, seen, uvs = [], [], [], [], []
        for loop, own_n in zip(tri.loops, ns):
            co, n = me.vertices[me.loops[loop].vertex_index].co, fn if over else own_n
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = tuple(own.data[loop].vector[:2]) if own is not None and own.data[loop].vector[2] > 0.5 else project(p, face, mat["tile"])
            uv = (uv[0] + shift[0], uv[1] + shift[1])
            lit = 1.0 if ao is None or name.startswith(CLEAN) else ao.data[loop].color[0]
            tone = tuple(tones.data[loop].vector) if tones is not None else (1, 1, 1)
            tone = tone if sum(tone) > 1e-4 else (1, 1, 1)
            rgb = [(0.42 + 0.58 * lit) * (1 + delta) * t * d * k for t, d, k in zip(mat["tint"], weather(p, nn, name), tone)]
            add(name, p, nn, uv, rgb)
            rgbs.append(rgb)
            nns.append(nn)
            seen.append(lit)
            uvs.append(uv)
            dark.append((1.001 - min(1.0, lit * sum(tone) / 3)) if poured[tri.material_index] else 0.0)
        skin.append(tuple(me.loops[i].vertex_index for i in tri.loops))
        shades.append(rgbs)
        turns.append(nns)
        wet.append(dark)
        sky.append(seen)
        places.append(uvs)
    if runs > 0 and any(poured):
        points = np.array([(-v.co.x, v.co.z, v.co.y) for v in me.vertices])
        skin, years = np.array(skin), [YEARS[slot.material.get("years", "ash")][3] for slot in ob.material_slots]
        rusts = [years[t.material_index] for t in me.loop_triangles]
        for corners, i in _runs(points, skin, np.array(shades), turns, places, np.array(wet), np.array(sky), rusts, runs, random.Random(5)):
            for p, nn, uv, rgb in corners:
                add(names[me.loop_triangles[i].material_index], p, nn, uv, rgb)
    subs = []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        subs.append((prefix + name, tangents(verts, idx), idx))
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(subs))
    print(f"wrote {path}: {sum(len(i) for _, _, i in subs) // 3} triangles in {len(subs)} materials, {len(me.loop_triangles)} without the runs")
    icons_due(ob, path)
    return [bpy.data.materials[name] for name in groups]


def _even(ob):
    """The baked shadow made one value a vertex, shared by the smooth faces round it, and smoothed once over its neighbours."""
    me = ob.data
    ao, smooth, count = me.color_attributes.get("ao"), me.attributes.get("own_normal"), len(me.loops)
    if smooth is None or ao is None:        # zcheck.py leaves the bake out
        return
    c, at, n = np.empty(count * 4, np.float32), np.empty(count, np.int32), np.empty(count * 3, np.float32)
    ao.data.foreach_get("color", c)
    me.loops.foreach_get("vertex_index", at)
    smooth.data.foreach_get("vector", n)
    c, n = c.reshape(-1, 4), n.reshape(-1, 3)
    start, total = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", start)
    me.polygons.foreach_get("loop_total", total)
    first, long = np.repeat(start, total), np.repeat(total, total)
    after = first + (np.arange(count) - first + 1) % long
    round_ = (n ** 2).sum(1) > 0.25
    _, group = np.unique(np.column_stack([at, np.round(n * 2).astype(int)]), axis=0, return_inverse=True)
    group = group.ravel()
    v = np.bincount(group, c[:, 0]) / np.bincount(group)
    more, many = np.bincount(group, v[group[after]], len(v)), np.bincount(group, minlength=len(v))
    more, many = more + np.bincount(group[after], v[group], len(v)), many + np.bincount(group[after], minlength=len(v))
    near = more / np.maximum(many, 1)
    v = np.maximum(0.6 * v + 0.4 * near, 0.72 * near)          # a lone dark point is a fold of the thinned skin, not a shadow
    c[round_, :3] = v[group][round_][:, None]
    ao.data.foreach_set("color", c.ravel())


def finish(name, parts, path, prefix, low=None, high=None, samples=48, seed=0.0, runs=1.0, casts=("Cast",)):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), bakes their shadows on each other and exports them as
    path, the materials named prefix + name; low..high: from which height to which the dust of the ground fades (default the lower half); runs: how
    many runs of rust hang under the castings' lips and grooves (0 none; each about 24 triangles, a quarter of a body). Returns the materials used, for blendkit.write_tiled_materials (the lists of several meshes added up)."""
    parts = flat(parts)
    bpy.context.view_layer.update()
    for ob in parts:
        if ob.type != "MESH" or ob.data.attributes.get("shade_delta") is None:
            fk.apply(ob)
            vary(ob, RNG, (0.88, 1.0))
        smooth = ob.data.attributes.get("own_normal")
        if smooth is not None and ob.matrix_world.to_quaternion().angle > 1e-5:        # the castings' own normals turn with them
            v = np.empty(len(smooth.data) * 3, np.float32)
            smooth.data.foreach_get("vector", v)
            smooth.data.foreach_set("vector", (v.reshape(-1, 3) @ np.array(ob.matrix_world.to_quaternion().to_matrix()).T).astype(np.float32).ravel())
    body = join(name, parts, 55)
    bake_vertex_ao(body, samples)
    _even(body)
    ys = [v.co.z for v in body.data.vertices]
    low, high = min(ys) if low is None else low, min(ys) + 0.5 * (max(ys) - min(ys)) if high is None else high
    return export(body, prefix, path, _weather(low, high, seed), casts, runs)
