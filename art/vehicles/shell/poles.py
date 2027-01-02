"""What the Shell is rigged with, beside formkit: crooked poles with their grain along them, hewn beams, ropes, lashings, cords sewn through hide, and
curves through points; and what bores the holes. Everything takes game points (units of 10 cm; x across, y up, z forward) and returns Blender objects."""
import math
import random

import bmesh
import bpy
from mathutils import Vector, noise

from common.blendkit import B, mesh_object
from common.formkit import apply


def V(*p):
    return Vector(p[0]) if len(p) == 1 else Vector(p)


def catmull(vals, u):
    """The smooth curve through vals (Vectors or numbers at u 0, 1, 2, ...) at u; straight on past its ends."""
    n = len(vals) - 1
    if u <= 0:
        return vals[0] + (vals[1] - vals[0]) * u
    if u >= n:
        return vals[n] + (vals[n] - vals[n - 1]) * (u - n)
    i = min(int(u), n - 1)
    t = u - i
    p1, p2 = vals[i], vals[i + 1]
    p0 = vals[i - 1] if i > 0 else p1 * 2 - p2
    p3 = vals[i + 2] if i + 2 <= n else p2 * 2 - p1
    return (p1 * 2 + (p2 - p0) * t + (p0 * 2 - p1 * 5 + p2 * 4 - p3) * (t * t) + (p1 * 3 - p0 - p2 * 3 + p3) * (t * t * t)) * 0.5


def through(points, step=3.0):
    """Points about step apart along the smooth curve through points."""
    pts = [V(p) for p in points]
    if len(pts) == 2:
        n = max(1, round((pts[1] - pts[0]).length / step))
        return [pts[0].lerp(pts[1], i / n) for i in range(n + 1)]
    out = [pts[0]]
    for i in range(len(pts) - 1):
        n = max(1, round((pts[i + 1] - pts[i]).length / step))
        out += [catmull(pts, i + (k + 1) / n) for k in range(n)]
    return out


def frames(path):
    """A frame (side, up, along) at each point of path, carried along without a twist."""
    n, out, u = len(path), [], None
    for i in range(n):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        if u is None:
            u = t.cross(Vector((0, 1, 0)))
            u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
        u = u - t * u.dot(t)
        u = u.normalized() if u.length > 1e-6 else Vector((1, 0, 0))
        out.append((u, t.cross(u), t))
    return out


def _tube(bm, layer, path, radii, sides, tile, grain, point=(0.0, 0.0), closed=False, caps=True, rough=0.0, rng=None, skew=0.0, phase=0.0, shift=(0.0, 0.0)):
    """A round bar into bm: radii at each point; grain "v" lays the texture's v along it (timber), "u" its u (rope), from shift on; point draws an end
    out to a tip that long."""
    fr = frames(path)
    n, rows, along = len(path), [], [0.0]
    for i in range(1, n):
        along.append(along[-1] + (path[i] - path[i - 1]).length)
    if closed:
        # The loop's frames meet: what the frame has turned by over the loop is taken out along it.
        u0, v0, _ = fr[0]
        ul = fr[-1][0]
        turn = math.atan2(ul.dot(v0), ul.dot(u0))
    wob = [1 + (rng.uniform(-rough, rough) if rng else 0) for _ in range(sides)]
    for i, (p, (u, v, _)) in enumerate(zip(path, fr)):
        row = []
        for k in range(sides):
            a = math.tau * k / sides + phase - (turn * i / max(1, n - 1) if closed else 0)
            r = radii[i] * wob[k] * (1 + (rng.uniform(-rough, rough) * 0.6 if rng else 0))
            row.append(bm.verts.new(B(p + (u * math.cos(a) + v * math.sin(a)) * r)))
        rows.append(row)
    girth = math.tau * max(radii) / sides
    last = along[-1] + (path[0] - path[-1]).length

    def uv(i, k):
        a, s = (last if i == n else along[i]) / tile, k * girth / tile
        return (s + shift[0], a + shift[1], 1.0) if grain == "v" else (a, s + a * skew, 1.0)
    for i in range(n if closed else n - 1):
        for k in range(sides):
            j, q = (i + 1) % n, (k + 1) % sides
            f = bm.faces.new((rows[i][k], rows[i][q], rows[j][q], rows[j][k]))
            f.smooth = True
            for loop, (a, b) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                loop[layer] = Vector(uv(a, b))
    if closed or not caps:
        return
    for end, sgn in ((0, -1), (n - 1, 1)):
        ring, reach = rows[end], point[0 if end == 0 else 1]
        if reach:
            u, v, t = fr[end]
            off = (rng.uniform(-0.35, 0.35) if rng else 0.2) * radii[end]
            tip = bm.verts.new(B(path[end] + t * sgn * reach + u * off))
            for k in range(sides):
                q = (k + 1) % sides
                f = bm.faces.new((ring[k], ring[q], tip) if sgn > 0 else (ring[q], ring[k], tip))
                f.smooth = True
                for loop, (s, a) in zip(f.loops, ((k, 0), (k + 1, 0), (k + 0.5, reach))):
                    loop[layer] = Vector((s * girth / tile, (along[end] + sgn * a) / tile, 1.0)) if grain == "v" else Vector((0, 0, 0))
        else:
            bm.faces.new(ring if sgn > 0 else ring[::-1])


def _done(name, bm, mat):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def pole(name, points, r, mat, r1=None, sides=7, crook=0.12, seed=1, step=3.2, point=(0.0, 0.0), rough=0.05, exact=False, phase=None):
    """A pole as thick as an arm through points: tapering from r to r1, a little crooked, its grain along it, its ends cut or (point) hewn to a
    tip."""
    rng = random.Random(seed)
    path = [V(p) for p in points] if exact else through(points, step)
    n, r1 = len(path), r if r1 is None else r1
    fr = frames(path)
    wave = rng.random() * 100
    bent = []
    for i, (p, (u, v, _)) in enumerate(zip(path, fr)):
        k = min(1.0, 2.0 * min(i, n - 1 - i) / max(1, n - 1) + 0.25)
        s = i * step / 7.0
        bent.append(p + (u * noise.noise(Vector((s, wave, 0))) + v * noise.noise(Vector((s, wave, 9)))) * crook * 2 * k)
    radii = [(r + (r1 - r) * i / max(1, n - 1)) * (1 + 0.10 * noise.noise(Vector((i * 0.9, wave, 5)))) for i in range(n)]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    phase = rng.random() * 6 if phase is None else phase
    _tube(bm, layer, bent, radii, sides, mat["tile"], "v", point, rough=rough, rng=rng, phase=phase, shift=(rng.random(), rng.random()))
    return _done(name, bm, mat)


def rope(name, points, r, mat, sides=7, step=3.0, exact=False, sag=0.0, skew=0.5):
    """A rope through points (hanging by sag in the middle of a two-point run)."""
    path = [V(p) for p in points] if exact else through(points, step)
    if sag:
        m = len(path) - 1
        path = [p - Vector((0, sag * 4 * i / m * (1 - i / m), 0)) for i, p in enumerate(path)]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    _tube(bm, layer, path, [r] * len(path), sides, mat["tile"], "u", skew=skew)
    return _done(name, bm, mat)


def cords(name, lines, r, mat, sides=4, closed=False):
    """Many short cords (each a list of points) as one part: stitches, laces; their ends lie in what they hold and stay open."""
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    for line in lines:
        _tube(bm, layer, [V(p) for p in line], [r] * len(line), sides, mat["tile"], "u", closed=closed, caps=False, skew=0.5)
    return _done(name, bm, mat)


def lashing(name, centre, axis, ru, rv, turns, r, mat, up=(0, 1, 0), segments=12, square=2.4, seed=1):
    """Rope wound turns times round whatever lies along axis at centre: a ridged sleeve ru wide to the side and rv up (up made square to axis),
    its section a rounded box by square."""
    rng = random.Random(seed)
    w = V(axis).normalized()
    v = V(up) - w * V(up).dot(w)
    v = v.normalized() if v.length > 1e-4 else w.orthogonal().normalized()
    u = v.cross(w)
    c = V(centre)
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    tile, rows, across = mat["tile"], [], []
    pitch = 1.75 * r
    for i in range(turns):
        d = (i - (turns - 1) / 2) * pitch
        k, slip = rng.uniform(-0.15, 0.25) * r, rng.uniform(-0.12, 0.12) * r
        for e, lift in ((-0.5, 0.0 if i == 0 else 0.95), (-0.18, 1.65), (0.18, 1.65)) + (((0.5, 0.0),) if i == turns - 1 else ()):
            rows.append((d + e * pitch + slip, lift * r + k))
            across.append((i + e + 0.5) * pitch)
    verts = []
    for d, lift in rows:
        ring = []
        for j in range(segments):
            a = math.tau * j / segments
            ca, sa, e = math.cos(a), math.sin(a), 2 / square
            x, y = math.copysign(abs(ca) ** e, ca) * (ru + lift), math.copysign(abs(sa) ** e, sa) * (rv + lift)
            ring.append(bm.verts.new(B(c + u * x + v * y + w * d)))
        verts.append(ring)
    girth = math.tau * (ru + rv) / 2 / segments
    for i in range(len(verts) - 1):
        for j in range(segments):
            q = (j + 1) % segments
            f = bm.faces.new((verts[i][j], verts[i][q], verts[i + 1][q], verts[i + 1][j]))
            f.smooth = True
            for loop, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                loop[layer] = Vector((b * girth / tile, across[a] * 2.2 / tile, 1.0))
    return _done(name, bm, mat)


def cross_lashing(name, centre, a, b, ra, rb, turns, r, mat, seed=1):
    """Two poles crossing (directions a and b, radii ra and rb, lying on each other at centre) bound with a wound band along each diagonal."""
    a, b = V(a).normalized(), V(b).normalized()
    out = a.cross(b).normalized()
    parts = []
    for k, diag in enumerate((a + b, a - b)):
        d = diag.normalized()
        other = d.cross(out).normalized()
        # The band runs along `other` round both poles: wound about d.
        parts.append(lashing(f"{name}{k}", centre, d, 1.05 * max(ra, rb) * 1.25, ra + rb, turns, r * (1 + 0.12 * k), mat, up=out, segments=12, square=2.2, seed=seed + k))
    return parts


def hewn(name, a, b, w, h, mat, up=(0, 1, 0), segments=5, rough=0.07, seed=1, taper=1.0, chamfer=0.22):
    """A beam hewn with an axe from a to b, w wide and h high along up: its eight-cornered section uneven along it, its grain along it."""
    rng = random.Random(seed)
    a, b = V(a), V(b)
    t = (b - a).normalized()
    side = t.cross(V(up)).normalized()
    top = side.cross(t).normalized()
    tile, shift = mat["tile"], (rng.random(), rng.random())
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    cx, cy = w / 2, h / 2
    e = chamfer * min(w, h)
    outline = [(-cx + e, -cy), (cx - e, -cy), (cx, -cy + e), (cx, cy - e), (cx - e, cy), (-cx + e, cy), (-cx, cy - e), (-cx, -cy + e)]
    along = (b - a).length
    rows = []
    for i in range(segments + 1):
        s = i / segments
        g = 1 + (taper - 1) * s
        shift = (side * rng.uniform(-1, 1) + top * rng.uniform(-1, 1)) * rough * 0.5 * min(w, h)
        end = rng.uniform(-0.5, 0.5) * 0.25 * min(w, h) if i in (0, segments) else 0
        rows.append([bm.verts.new(B(a + (b - a) * s + shift + side * (x * g * (1 + rng.uniform(-rough, rough))) + top * (y * g * (1 + rng.uniform(-rough, rough)))
                                    + t * (end * (x / w + y / h)))) for x, y in outline])
    acc = [0.0]
    for k in range(8):
        p, q = outline[k], outline[(k + 1) % 8]
        acc.append(acc[-1] + math.hypot(p[0] - q[0], p[1] - q[1]))
    for i in range(segments):
        for k in range(8):
            q = (k + 1) % 8
            f = bm.faces.new((rows[i][k], rows[i][q], rows[i + 1][q], rows[i + 1][k]))
            for loop, (m, n) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                loop[layer] = Vector((acc[n] / tile + shift[0], m / segments * along / tile + shift[1], 1.0))
    bm.faces.new(rows[0][::-1])
    bm.faces.new(rows[-1])
    return _done(name, bm, mat)


def carve(ob, cutters, inside):
    """formkit.cut for the shell: its EXACT solver leaves nothing of so uneven a skin, the one for closed bodies does."""
    apply(ob)
    for c in cutters:
        apply(c)
        c.data.materials.clear()
        c.data.materials.append(inside)
        before = len(ob.data.polygons)
        mod = ob.modifiers.new("cut", "BOOLEAN")
        mod.operation, mod.solver, mod.object = "DIFFERENCE", "MANIFOLD", c
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.modifier_apply(modifier=mod.name)
        if len(ob.data.polygons) < 0.8 * before:
            raise SystemExit(f"{c.name} emptied {ob.name}")
        bpy.data.objects.remove(c)
