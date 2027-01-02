"""What the Crab (build.py) needs beside the armourers' works' standard parts (lacedkit), in their manner: bars bent along a line, shutters of
slats laced on hide, a collar of boards round a gun's tub, a plate with a hole that carries one, cushions, a load lashed under a sheet; and finish, which writes a mesh with
one material a texture instead of one a part: the parts' tints go into the vertex colours and their tiling into the UVs, so many of them can share one.
"""
import math
import os

import bpy
from mathutils import Vector

from common.blendkit import bake_vertex_ao, icons_due, join, mod_file, project, tangents, tiled_material, vary
from common.formkit import V, grime, stain
from common.ogre_mesh import mesh_file_multi
from kits import lacedkit as K
from kits.lacedkit import SIZES, UP, Shape, beam

ALONG = Vector((0, 0, 1))
rng = K._rng


# --- lines and rings ------------------------------------------------------------------------------------------------------------------------

def ease(t, power):
    return max(0.0, min(1.0, t)) ** power


def oval(cx, cz, rx, rz, y, n, start=0.0):
    """n points round a level oval, from +x towards +z; y: a height or a function of (x, z)."""
    out = []
    for i in range(n):
        a = start + math.tau * i / n
        x, z = cx + rx * math.cos(a), cz + rz * math.sin(a)
        out.append(V((x, y(x, z) if callable(y) else y, z)))
    return out


def tube(s, rings, mat, shade=1.0, caps=True):
    """A solid through rings of points (as lists of the shape's indices), whichever way they run."""
    a, b = [s.v[i] for i in rings[0]], [s.v[i] for i in rings[1]]
    n = sum(((p - a[0]).cross(q - a[0]) for p, q in zip(a[1:], a[2:])), Vector())
    if n.dot(sum(b, Vector()) / len(b) - sum(a, Vector()) / len(a)) < 0:
        rings = [r[::-1] for r in rings]
    for p, q in zip(rings, rings[1:]):
        s.loft(p, q, mat, shade)
    if caps:
        s.cap(rings[0], mat, shade, back=True)
        s.cap(rings[-1], mat, shade)


def bent(name, m, points, size="M", up=(0, 1, 0), ends="flat", mat="frame", closed=False):
    """The kit's forged bar bent along points; up: its narrow side's direction, one for all or a function of the point; closed: a hoop."""
    k, pts, s = SIZES.get(size, size), [V(p) for p in points], Shape(name)
    s.new(rng.uniform(0.9, 1.08))
    if closed:
        pts = pts + pts[:1]
    whole, runs = K._length(pts), [0.0]
    for a, b in zip(pts, pts[1:]):
        runs.append(runs[-1] + (b - a).length)
    stops = [(t, 1, 1) for t in runs]
    if ends == "flat" and not closed:
        e = min(1.15 * k, 0.3 * whole)
        stops = [(0.0, 0.72, 0.42), (0.3 * k, 1.16, 0.52), (e, 1, 1)] + [q for q in stops if e + 0.2 < q[0] < whole - e - 0.2] + [(whole - e, 1, 1), (whole - 0.3 * k, 1.16, 0.52), (whole, 0.72, 0.42)]
    rings = []
    for i, (t, wide, high) in enumerate(stops):
        p = K._along(pts, t)
        if closed:
            d = (pts[(i + 1) % (len(pts) - 1)] - pts[i - 1 if i else -2]).normalized()
        else:
            d = (K._along(pts, min(whole, t + 0.4)) - K._along(pts, max(0.0, t - 0.4))).normalized()
        u = V(up(p) if callable(up) else up)
        r = u.cross(d).normalized()
        u = d.cross(r)
        if closed and i == len(stops) - 1:
            rings.append(rings[0])
            continue
        q = s.add([p + r * (x + rng.uniform(-0.02, 0.02) * k) + u * (y + rng.uniform(-0.02, 0.02) * k) for x, y in K._oval(k, wide, high)])
        for i_, j in enumerate(q):
            s.uv[j] = (t, 0.6 * k * abs(i_ - 3))
        rings.append(q)
    shades = [rng.uniform(0.86, 1.12) for _ in range(6)]
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        s.loft(a, b, K._mat(m, mat), [c * (1.12 if ends == "flat" and not closed and (i < 2 or i > len(rings) - 4) else 1) for c in shades])
    if not closed:
        s.cap(s.add([s.v[i] for i in rings[0]]), K._mat(m, mat), back=True)
        s.cap(s.add([s.v[i] for i in rings[-1]]), K._mat(m, mat))
    return [s.build()]


# --- cord and ties --------------------------------------------------------------------------------------------------------------------------

def tied(name, m, lines, outs, lap, places, mat="tie", wide=0.72, pair=0.56, lift=0.0):
    """Ties in pairs over a back's lap (the index of its line) whose free edge looks to the last line: from the upper lame over its edge and down on
    the next one, at places (x across)."""
    s, run = Shape(name), [(-1.4, 0.76), (0.45, 1.12), (0.9, 1.0), (1.1, 0.34), (2.4, 0.58)]
    line, row = lines[lap], outs[lap]
    for x in places:
        k = next(i for i in range(len(line) - 1) if (line[i].x - x) * (line[i + 1].x - x) <= 0)
        t = (x - line[k].x) / ((line[k + 1].x - line[k].x) or 1)
        at = lambda q: q[k].lerp(q[k + 1], t)  # noqa: B023,E731
        p, a, o = at(line), (line[k + 1] - line[k]).normalized(), (row[k] + row[k + 1]).normalized()
        back, ahead = (at(lines[lap - 1]) - p).normalized(), (at(lines[lap + 1]) - p).normalized()
        for e in (-pair, pair):
            j, q = rng.uniform(-0.08, 0.08), rng.uniform(-0.15, 0.15)
            pts = [p + a * (e + j * z) + (-back if z < 1 else ahead) * (z + q * (abs(z) > 1.2)) + o * (y + lift) for z, y in run]
            K._band(s, m, pts, [o, o, (o + ahead).normalized(), (o + ahead * 0.8).normalized(), o], a, wide, 0.16, K._mat(m, mat), stitch=False, deep=0.12)
    return [s.build()]


# --- shutters -------------------------------------------------------------------------------------------------------------------------------

def shutter(name, m, side, z0, z1, path, slat="slat", last="other", tight=1.72, tie="tie", odd=None):
    """A shutter let down: slats lying along the boat laced on a sheet of hide, each lapping over the next below, along path [(x, y)] from its rod;
    side: 1 on +x, -1 on -x (path's x is always positive); last: the lowest slat's material, odd {index from the top: material}."""
    s, pts = Shape(name), [V((side * x, y, 0)) for x, y in path]
    whole = K._length(pts)
    n = round(whole / tight)
    step, mid, long = whole / n, V((0, 0, (z0 + z1) / 2)), z1 - z0

    def at(t):
        d = (K._along(pts, min(whole, t + 0.4)) - K._along(pts, max(0.0, t - 0.4))).normalized()
        return K._along(pts, t), d, Vector((-d.y, d.x, 0)) * side
    sheet = []
    for i in range(n + 1):
        p, d, o = at(whole * i / n)
        sheet.append(s.add([p + o * w + V((0, 0, z)) for w, z in ((-0.42, z0 + 0.5), (-0.42, z1 - 0.5), (-0.1, z1 - 0.5), (-0.1, z0 + 0.5))], 0.8))
    tube(s, sheet, m["board"])
    r = math.radians(12)
    for i in range(n):
        p, d, o = at((i + 0.5) * step)
        out = o * math.cos(r) - d * math.sin(r)
        tilt = math.radians(rng.uniform(-0.5, 0.5))
        up = (ALONG * math.cos(tilt) + d * math.sin(tilt)).normalized()
        out = (out - up * out.dot(up)).normalized()
        right, tall = up.cross(out), long * rng.uniform(0.985, 1.012)
        c = p + mid + V((0, 0, rng.uniform(-0.1, 0.1)))
        colour = (odd or {}).get(i, last if i == n - 1 else slat)
        K._slat(s, m, c, right, up, 1.2 * step, tall, m[colour], share=0 if colour == "accent" else 0.16)
    for i in range(n - 1):
        p, d, o = at((i + 1) * step)
        for e in (-0.31, 0.31):
            K._cross(s, p + mid + V((0, 0, e * long)) + o * 0.62, d, ALONG, o, m[tie], 1.05)
    return [s.build()]


def rolled(name, m, a, b, radius=1.5, slat="slat"):
    """A shutter rolled up on its rod from a to b."""
    a, b, s = V(a), V(b), Shape(name)
    c, long, w = (a + b) / 2, (b - a).length, (b - a).normalized()
    u = w.cross(UP).normalized()
    v = u.cross(w)
    way = lambda q: u * math.cos(q) + v * math.sin(q)  # noqa: E731
    first = rng.uniform(0, 0.5)
    for i in range(7):
        o = way(first + math.tau * i / 6.35)
        K._slat(s, m, c + o * (radius - 0.085 * i) + w * rng.uniform(-0.25, 0.25), w.cross(o), w, 2.0, long * rng.uniform(0.98, 1.01), m[slat if i else "other"], share=0.16)
    s.new()
    tube(s, [s.add([c + u * x + v * y + w * q for x, y in K._round(10, radius)], 0.8) for q in (0.55 - long / 2, long / 2 - 0.55)], m["board"])
    return [s.build()] + beam(f"{name}rod", m, a - w * 0.9, b + w * 0.9, 1.3, up=v)


# --- a gun's tub ----------------------------------------------------------------------------------------------------------------------------

def collar(name, m, low, top, mat="shell", odd=None, gap=(), lace="tie", rim=1.5, heights=(0.72,), thick=0.55):
    """Boards standing side by side between two rings of points (low and top, as many each, from +x towards +z), lapping, laced with cord at heights (shares
    of a board) on a sheet of hide, a bar as the rim on their heads. odd {board: material}; gap: the boards left out (a way in)."""
    s, n, odd = Shape(name), len(low), odd or {}
    mid = sum(low + top, Vector()) / (2 * n)
    put = {}
    for i in range(n):
        if i in gap:
            continue
        j = (i + 1) % n
        l0, l1, t0, t1 = low[i], low[j], top[i], top[j]
        a, b = (l0 + l1) / 2, (t0 + t1) / 2
        u, x = (b - a).normalized(), ((l0 - l1) + (t0 - t1))
        w = x.length / 2
        x = (x - u * x.dot(u)).normalized()
        o = x.cross(u)
        if o.dot((a + b) / 2 - mid) < 0:
            x, o = -x, -o
        # The hide behind it.
        s.new()
        inner = [l0 - o * 0.32, l1 - o * 0.32, t1 - o * 0.32 - u * 0.4, t0 - o * 0.32 - u * 0.4]
        outer = [p + o * 0.24 for p in inner]
        p, q = s.add(inner, 0.72), s.add(outer, 0.72)
        turn = (inner[1] - inner[0]).cross(inner[2] - inner[0]).dot(o) > 0
        s.face(p[::-1] if turn else p, m["board"])
        s.face(q if turn else q[::-1], m["board"])
        s.face((p[3], p[2], q[2], q[3]) if not turn else (q[3], q[2], p[2], p[3]), m["board"])
        t = math.radians(rng.uniform(3, 6.5))
        x2 = x * math.cos(t) + o * -math.sin(t)
        wide = max((l0 - l1).length, (t0 - t1).length) * 1.04
        K._slat(s, m, (a + b) / 2, x2, u, wide, (b - a).length * rng.uniform(0.985, 1.02), m[odd.get(i, mat)], thick=thick, share=0.2, whole=False)
        put[i] = (a, b, x, u, o, w)
    for i in put:
        j = (i + 1) % n
        if j not in put:
            continue
        for h in heights:
            c = (put[i][0].lerp(put[i][1], h) + put[j][0].lerp(put[j][1], h)) / 2
            o, d = (put[i][4] + put[j][4]).normalized(), (put[j][0].lerp(put[j][1], h) - put[i][0].lerp(put[i][1], h)).normalized()
            K._cross(s, c + o * (thick + 0.22), d, put[i][3], o, K._mat(m, lace), 1.25)
    parts = [s.build()]
    if rim:
        line = [p + UP * 0.1 for p in top]
        if gap:
            first = next(i for i in range(n) if (i - 1) % n in gap and i not in gap)
            line = [top[(first + i) % n] + UP * 0.1 for i in range(n - len(gap) + 1)]
            parts += bent(f"{name}rim", m, line, rim)
        else:
            parts += bent(f"{name}rim", m, line, rim, closed=True)
    return parts


def saddle(name, m, at, hole, half, height, lift=1.2, thick=0.8, mat="shell", n=40, rivets=12):
    """A thick plate lying on a curved back, with a round hole: at (x, z) its middle, hole its radius, half (x, z) its half sizes with round corners;
    height(x, z): the back's surface, lift: how far over it the plate's underside lies."""
    s, (cx, cz), (hx, hz) = Shape(name), at, half
    s.new(rng.uniform(0.95, 1.05))
    way = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]
    edge = [1 / ((abs(c) / hx) ** 6 + (abs(q) / hz) ** 6) ** (1 / 6) for c, q in way]

    def ring(share, up, more=0.0, dirt=1.0, rust=0.0):
        out = []
        for (c, q), e in zip(way, edge):
            r = hole + (e + more - hole) * share
            x, z = cx + c * r, cz + q * r
            out.append((x, height(x, z) + lift + up, z))
        return s.add(out, dirt, rust)
    rows = [ring(0, 0, dirt=0.6), ring(0, thick - 0.15, dirt=0.8, rust=0.3), ring(0.06, thick), ring(0.55, thick + 0.05), ring(0.97, thick, rust=0.4), ring(1, thick - 0.2, rust=0.6), ring(1, -0.6, 0.1, dirt=0.6, rust=0.6)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):       # from +x towards +z and outward: the top faces up for the reversed ring
        s.loft(a, b, K._mat(m, mat), [rng.uniform(1.05, 1.4) for _ in range(n)] if i in (1, 4) else 1.0)
    for i in range(rivets):
        k = round(n * (i + 0.5) / rivets) % n
        (c, q), e = way[k], edge[k]
        r = e - 1.0
        x, z = cx + c * r, cz + q * r
        s.stud(V((x, height(x, z) + lift + thick, z)), V((0.15 * c, 1, 0)), m["iron"], 0.34)
    return [s.build()]


def eye(name, m, at, out=(0, 1, 0), size=1.0):
    """A lashing ring on its plate."""
    f = K.Frame(at, out, (0, 0, 1))
    s = Shape(name, f)
    s.new()
    K._turned(s, [(0.0, 1.0 * size), (0.22, 1.0 * size), (0.32, 0.8 * size)], m["iron"], 8)
    ring = [V(f.p(0.15 * size + 0.8 * size * math.cos(a), 0.8 * size * math.sin(a) + 0.5 * size, 0.45 + 0.18 * math.cos(a))) for a in (math.tau * i / 9 for i in range(9))]
    return [s.build()] + bent(f"{name}r", m, ring, 0.42 * size, up=f.out, mat="iron", closed=True)


# --- what is carried ------------------------------------------------------------------------------------------------------------------------

def cushion(name, m, frame, w, h, thick=1.05):
    """A hide cushion, its back in the frame's plane."""
    s, x, y, c = Shape(name, frame), w / 2, h / 2, 0.7
    s.new()
    out = ((-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c))
    rows = [s.add([(k * u, k * v, o * thick) for u, v in out], dirt) for k, o, dirt in ((0.96, 0.0, 0.7), (1.02, 0.36, 1.0), (0.98, 0.77, 1.0), (0.84, 1.0, 1.0))]
    for a, b in zip(rows, rows[1:]):
        s.loft(a, b, m["hide"])
    s.cap(rows[-1], m["hide"])
    return [s.build()]


def bale(name, m, at, w, h, l, lump=lambda u, v: 0.0, across=(-0.27, 0.27), along=(0.0,), mat="canvas", tie="lace", n=40):
    """A load under a sheet standing on `at`, w across, l along, h high, its hem in folds, lashed: lump(u, v): how much higher what lies under it is there (u, v from
    -1 to 1 across and along); across, along: where a cord runs over it that way, as shares of its length and of its width."""
    s, hx, hz, at = Shape(name), w / 2, l / 2, V(at)
    s.new()
    rows = ((0.0, -0.3), (0.10, -0.1), (0.42, 0.0), (0.76, 0.12), (0.94, 0.5), (1.0, 1.25))     # from the hem to the top: (height, how far in)
    way = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]

    def rise(x, z, y):
        return y * h + lump(max(-1, min(1, x / hx)), max(-1, min(1, z / hz))) * y ** 3
    rings = []
    for k, (y, d) in enumerate(rows):
        pts = []
        for i, (c, q) in enumerate(way):
            fold = (0.34, 0.26, 0.12, 0.05, 0, 0)[k] * (1 if i % 3 == 0 else -0.5) + rng.uniform(-0.05, 0.05)
            r = 1 / ((abs(c) / (hx - d)) ** 7 + (abs(q) / (hz - d)) ** 7) ** (1 / 7) + fold
            pts.append(at + V((c * r, rise(c * r, q * r, y) + (rng.uniform(-0.1, 0.1) if y > 0.8 else 0), q * r)))
        rings.append(s.add(pts, 0.75 if k == 0 else 1.0))
    last = [s.v[i] - at for i in rings[-1]]
    for k in (0.8, 0.58, 0.36, 0.16):
        rings.append(s.add([at + V((k * p.x, rise(k * p.x, k * p.z, 1) + rng.uniform(-0.1, 0.1), k * p.z)) for p in last]))
    for a, b in zip(rings, rings[1:]):
        s.loft(a[::-1], b[::-1], m[mat])
    s.cap(rings[-1][::-1], m[mat])

    def section(half, other, v, put):
        """A cord's points from one hem over the top to the other, v from the middle, with the way each faces."""
        side = []
        for y, d in rows:
            o = other - d
            side.append(((half - d) * max(0.0, 1 - min(1.0, abs(v) / o) ** 7) ** (1 / 7) + 0.2, y))
        x1 = side[-1][0]
        line = side + [(x1 * k, 1) for k in (0.75, 0.5, 0.25, 0, -0.25, -0.5, -0.75)] + [(-x, y) for x, y in side[::-1]]
        out = [(1, 0.1), (1, 0.1), (1, 0.15), (1, 0.35), (0.7, 1), (0.2, 1)]
        ways = out + [(0, 1)] * 7 + [(-x, y) for x, y in out[::-1]]
        pts = []
        for x, y in line:
            p = put(x, 0, v)
            pts.append(at + V((p[0], rise(p[0], p[2], y) + (0.03 if y < 0.9 else 0.14), p[2])))
        return pts, [V(put(x, y, 0)).normalized() for x, y in ways]
    for share in across:
        K._band(s, m, *section(hx, hz, 2 * share * hz, lambda x, y, v: (x, y, v)), ALONG, 0.66, 0.22, m[tie], stitch=False, deep=0.06)
    for share in along:
        K._band(s, m, *section(hz, hx, 2 * share * hx, lambda x, y, v: (v, y, x)), V((1, 0, 0)), 0.66, 0.22, m[tie], stitch=False, deep=0.06)
    return [s.build()]


# --- output ---------------------------------------------------------------------------------------------------------------------------------

SHARED = {"armour": "Steel", "lacquer": "Lacquer", "Leatheresque_DIF": "Leather", "rope": "Hemp", "OldTimber_DIF": "Timber", "Tiling_Cloth_diffuse": "Cloth", "wall02": "Dark",
          "Scratch_C_82": "Lens"}


def shared(mat):
    """The material a part's own is written as: one a texture."""
    source = os.path.splitext(mat["ogre_diffuse"])[0]
    name = SHARED.get(source, "T" + source)
    found = bpy.data.materials.get(name)
    if found is None:
        normal = "Leatheresque_NML.dds" if source == "Leatheresque_DIF" else mat["ogre_normal"] or None
        found = tiled_material(name, mat["ogre_diffuse"], 1, normal, own=mat["own"], rough=1 - mat["gloss"] / 0.8)
    return found


def export_shared(ob, prefix, path, wear):
    """blendkit.export_tiled with one submesh a texture: a corner's colour is its own material's tint, its UV its own material's tiling."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector for c in me.corner_normals]
    ao, shifts, deltas, own = me.color_attributes.get("ao"), me.attributes.get("uv_shift"), me.attributes.get("shade_delta"), me.attributes.get("uv_own")
    groups, used = {}, []
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        to = shared(mat)
        if to not in used:
            used.append(to)
        verts, idx, index = groups.setdefault(to.name, ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        over = sum((normals[i] for i in tri.loops), Vector()).dot(fn) <= 0.02
        for loop in tri.loops:
            co = me.vertices[me.loops[loop].vertex_index].co
            n = fn if over else normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = tuple(own.data[loop].vector[:2]) if own is not None and own.data[loop].vector[2] > 0.5 else project(p, face, mat["tile"])
            if shifts is not None:
                du, dv = shifts.data[tri.polygon_index].vector
                uv = (uv[0] + du, uv[1] + dv)
            shade = (1.0 if ao is None else 0.6 + 0.4 * ao.data[loop].color[0]) * (1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0))
            colour = tuple(int(round(255 * min(1.0, shade * t * d))) for t, d in zip(mat["tint"], wear(p, mat.name))) + (255,)
            key = (*(round(c, 4) for c in p), *(round(c, 3) for c in nn), round(uv[0], 5), round(uv[1], 5), colour)
            if key not in index:
                index[key] = len(verts)
                verts.append((p, nn, uv, colour))
            idx.append(index[key])
    submeshes = []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        submeshes.append((prefix + name, tangents(verts, idx), idx))
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(submeshes))
    print(f"wrote {path}: {sum(len(i) for _, _, i in submeshes) // 3} triangles, {sum(len(v) for _, v, _ in submeshes)} vertices in {len(submeshes)} submeshes")
    icons_due(ob, path)
    return used


def finish(name, parts, path, prefix, low=-8.0, high=8.0, dark=0.66, spots=(), patches=0.03):
    """lacedkit.finish (joined, its shadows baked, dusty from low up to high, with rust in patches and at spots), written with one material a texture."""
    for ob in parts:
        if ob.type == "MESH" and ob.data.attributes.get("shade_delta") is None:
            vary(ob, rng, (0.9, 1.04))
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
        x = ((0.36 + 0.64 * v) * ((own[loop.vertex_index] or 1.0) if own else 1.0) - 0.6) / 0.4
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
    return export_shared(ob, prefix, path, wear)
