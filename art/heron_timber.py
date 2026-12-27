"""What a boat made by hand is built of, on formkit and blendkit: hewn beams, crooked logs, planks with one board of the timber texture laid
along each, lashings, casks, cloth and nets. Everything takes game points and returns Blender objects for blendkit.join.
"""
import math

import bmesh
from mathutils import Vector, noise

import formkit as fk
from blendkit import B, mesh_object

V = Vector
# Where rope lies round timber: (game point, radius), for the dirt function to darken the wood there.
LASHED = []
# The boards of OldTimber_DIF: from u to u.
GRAIN = ((0.005, 0.185), (0.522, 0.648), (0.656, 0.762), (0.77, 0.893))


def lerp(a, b, t):
    return a + (b - a) * t


def noisy(*p):
    return noise.noise(V((*p, 0.0, 0.0)[:3]))


def shaded(ob, k):
    """ob's faces k times as light (blendkit.export_tiled's shade), its texture left where it lies."""
    delta = ob.data.attributes.new("shade_delta", "FLOAT", "FACE")
    delta.data.foreach_set("value", [k - 1] * len(ob.data.polygons))
    return ob


def way(points, step=2.6):
    """Points between points (Catmull-Rom), about step apart, each with where it lies between them (an index)."""
    pts, out = [V(p) for p in points], []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        n = max(1, round((c - b).length / step))
        for k in range(n):
            t = k / n
            out.append((0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3), i + t))
    return out + [(pts[-1], len(pts) - 1.0)]


def at(values, q):
    """values (numbers or tuples) read at the index q."""
    i = min(int(q), len(values) - 1)
    a, b, t = values[i], values[min(i + 1, len(values) - 1)], q - i
    return tuple(lerp(x, y, t) for x, y in zip(a, b)) if isinstance(a, tuple) else lerp(a, b, t)


def loft(name, rings, mat, rng, shade=(0.84, 1.0), bevel=0.0, grain=None):
    """A closed solid through rings of game points, the timber's grain along it: one board of the texture (or a strip of a bark) goes round it
    and back, so nothing jumps at the seam; grain names the board (GRAIN)."""
    n, tile = len(rings[0]), mat["tile"]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    verts = [[bm.verts.new(B(p)) for p in ring] for ring in rings]
    along = [rng.random()]
    for a, b in zip(rings, rings[1:]):
        along.append(along[-1] + sum((V(q) - V(p)).length for p, q in zip(a, b)) / n / tile)
    mid, around = rings[len(rings) // 2], [0.0]
    for i in range(n):
        around.append(around[-1] + (V(mid[(i + 1) % n]) - V(mid[i])).length)
    whole = around[-1]
    if mat.get("boards"):
        u0, u1 = rng.choice(GRAIN) if grain is None else GRAIN[grain]
        reach = min(u1 - u0, whole / 2 / tile)
        u0 += rng.random() * (u1 - u0 - reach)
    else:
        u0, reach = rng.random(), whole / 2 / tile

    half = min(range(1, n), key=lambda i: abs(around[i] - whole / 2))      # it turns back at a corner, never within a face

    def across(k):
        return u0 + reach * (around[k] / around[half] if k <= half else (whole - around[k]) / (whole - around[half]))

    for j in range(len(rings) - 1):
        for i in range(n):
            k = (i + 1) % n
            f = bm.faces.new((verts[j][i], verts[j][k], verts[j + 1][k], verts[j + 1][i]))
            for loop, uv in zip(f.loops, ((across(i), along[j]), (across(i + 1), along[j]), (across(i + 1), along[j + 1]), (across(i), along[j + 1]))):
                loop[layer] = V((*uv, 1.0))
    bm.faces.new(verts[0][::-1])
    bm.faces.new(verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = shaded(mesh_object(name, bm, mat), rng.uniform(*shade))
    return fk.bevel(ob, bevel, 1, 35) if bevel else ob


def hewn(name, points, sizes, mat, rng, side=(1, 0, 0), chamfer=0.2, rough=0.05, step=2.6, shade=(0.84, 1.0), grain=None):
    """A beam squared with an axe along game points: sizes (across along side, deep) at each point or one for all, its corners knocked off,
    every length of it a little off the last."""
    w = way(points, step)
    pts, s, rings = [p for p, _ in w], V(side).normalized(), []
    for i, (p, q) in enumerate(w):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        across = (s - d * s.dot(d)).normalized()
        n = d.cross(across)
        a, b = at(sizes, q) if isinstance(sizes, list) else sizes
        a, b = a / 2 * rng.uniform(1 - rough * 1.6, 1 + rough * 1.6), b / 2 * rng.uniform(1 - rough * 1.6, 1 + rough * 1.6)
        c = chamfer * min(a, b) * 2 * rng.uniform(0.7, 1.3)
        dx, dy = rng.uniform(-rough, rough) * a, rng.uniform(-rough, rough) * b
        rings.append([tuple(p + across * (x + dx) + n * (y + dy)) for x, y in (
            (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b), (a - c, -b), (a, -b + c))])
    return loft(name, rings, mat, rng, shade, grain=grain)


def log(name, points, radii, mat, rng, sides=7, rough=0.08, step=2.6, shade=(0.84, 1.0)):
    """A crooked pole or a log through game points, radii at each or one for all, never quite round."""
    w = way(points, step)
    pts, rings, u = [p for p, _ in w], [], None
    turn = rng.uniform(0, 6)
    for i, (p, q) in enumerate(w):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if u is None:
            u = d.cross(V((0.13, 1, 0.21)))
            u = u if u.length > 1e-3 else V((1, 0, 0))
        u = (u - d * u.dot(d)).normalized()
        v = d.cross(u)
        r = at(radii, q) if isinstance(radii, list) else radii
        rings.append([tuple(p + (u * math.cos(turn + math.tau * k / sides) + v * math.sin(turn + math.tau * k / sides)) * r * rng.uniform(1 - rough, 1 + rough))
                      for k in range(sides)])
    return loft(name, rings, mat, rng, shade)


def lash(name, centre, axis, radius, mat, turns=4, r=0.16, segments=10, flat=None):
    """Turns of rope side by side round something: one ridged sleeve about axis at centre, radius the thing's own; flat (a direction and a
    share) presses it to a flatter timber."""
    w = turns * 2 * r
    LASHED.append((tuple(centre), max(radius, w / 2) * 1.25))
    profile = [(-w / 2, radius - 0.15)]
    for i in range(turns):
        t = -w / 2 + (2 * i + 1) * r
        profile += [(t - r * 0.6, radius + r * 1.5), (t + r * 0.6, radius + r * 1.5), (t + r, radius + r * 0.4)]
    profile[-1] = (w / 2, radius - 0.15)
    ob = fk.revolve(name, centre, axis, profile, mat, segments, caps=False)
    if flat:
        d, c = B(flat[0]).normalized(), B(centre)
        for v in ob.data.vertices:
            v.co += d * ((v.co - c).dot(d) * (flat[1] - 1))
    return ob


def wound(name, points, sizes, q0, turns, mat, side=(1, 0, 0), r=0.26, segments=10):
    """Turns of rope one after another round a hewn beam, following its bends: from the share q0 of its points on, each close to the beam's own section."""
    w, s, out = way(points, 0.12), V(side).normalized(), []
    i = min(range(len(w)), key=lambda k: abs(w[k][1] - q0))
    for t in range(turns):
        p, q = w[i]
        d = (w[min(i + 2, len(w) - 1)][0] - w[max(i - 2, 0)][0]).normalized()
        across = (s - d * s.dot(d)).normalized()
        n = d.cross(across)
        a, b = (c / 2 + 0.5 * r for c in at(sizes, q))
        pts = [tuple(p + across * a * math.copysign(abs(math.cos(u)) ** 0.72, math.cos(u)) + n * b * math.copysign(abs(math.sin(u)) ** 0.72, math.sin(u)) + d * 0.12 * math.sin(2 * u + t))
               for u in (math.tau * (k + 0.5) / segments for k in range(segments))]
        out.append(fk.sweep(f"{name}{t}", pts, [(r * math.cos(math.tau * k / 5), r * math.sin(math.tau * k / 5)) for k in range(5)], mat, closed=True))
        if t == turns // 2:
            LASHED.append((tuple(p), max(a, b) * 1.4))
        here = p
        while i < len(w) - 1 and (w[i][0] - here).length < 2 * r:
            i += 1
    return out


def ring(name, centre, axis, radius, r, mat, segments=12):
    """One round hoop of rope or withy about axis."""
    return fk.revolve(name, centre, axis, [(math.sin(math.tau * k / 4) * r, radius + math.cos(math.tau * k / 4) * r) for k in range(5)], mat, segments, caps=False)


def cord(name, points, mat, r=0.14, sides=5, bend=0.3):
    return fk.pipe(name, points, r, mat, bend=bend, sides=sides, steps=1)


def hang(a, b, sag, n=8):
    """A slack line from a to b."""
    a, b = V(a), V(b)
    return [tuple(a.lerp(b, i / n) - V((0, 4 * sag * (i / n) * (1 - i / n), 0))) for i in range(n + 1)]


def web(name, lines, mat, r=0.09, up=(1, 0, 0)):
    """Thin three-sided cords through lines of game points as one part: a net."""
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    tile, upv = mat["tile"], V(up)
    for line in lines:
        pts, rings, s = [V(p) for p in line], [], 0.0
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            u = d.cross(upv)
            u = u.normalized() if u.length > 1e-3 else d.cross(V((0, 1, 0))).normalized()
            v = d.cross(u)
            rings.append(([bm.verts.new(B(p + (u * math.cos(math.tau * k / 3) + v * math.sin(math.tau * k / 3)) * r)) for k in range(3)], s))
            s += (pts[min(i + 1, len(pts) - 1)] - p).length
        for (ra, sa), (rb, sb) in zip(rings, rings[1:]):
            for k in range(3):
                q = (k + 1) % 3
                f = bm.faces.new((ra[k], ra[q], rb[q], rb[k]))
                for loop, uv in zip(f.loops, ((sa, k), (sa, k + 1), (sb, k + 1), (sb, k))):
                    loop[layer] = V((uv[0] / tile, uv[1] * 2 * r / tile, 1.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def net(name, surface, nu, nv, mat, r=0.09, up=(1, 0, 0)):
    """A net of diamond meshes over surface(s, t) (both 0 to 1), nu meshes wide and nv deep, with its edge ropes."""
    lines = []
    for way_ in (1, -1):
        for i in range(-nv, nu + nv + 1):
            line = []
            for j in range(nv + 1):
                k = i + way_ * j
                if 0 <= k <= nu:
                    line.append(surface(k / nu, j / nv))
            if len(line) > 1:
                lines.append(line)
    ob = web(name, lines, mat, r, up)
    edge = web(name + "_edge", [[surface(i / nu, 1.0) for i in range(nu + 1)], [surface(i / nu, 0.0) for i in range(nu + 1)],
                                [surface(0.0, j / nv) for j in range(nv + 1)], [surface(1.0, j / nv) for j in range(nv + 1)]], mat, r * 1.8, up)
    return [ob, edge]


def cask(name, foot, radius, height, mats, rng, axis=(0, 1, 0), hoops=(0.14, 0.32, 0.7, 0.88), staves=13):
    """A cask of split staves standing on foot (or lying along axis from it), its hoops of iron, its lid sunk in."""
    wood, hoop = mats
    b = lambda t: radius * (0.8 + 0.2 * math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.8)
    rim = height
    profile = [(0.0, b(0))] + [(height * t, b(t)) for t in (0.18, 0.36, 0.5, 0.64, 0.82)] + [(rim, b(1)), (rim, b(1) - 0.32), (rim - 0.45, b(1) - 0.36)]
    parts = [shaded(fk.revolve(name, foot, axis, profile, wood, staves), rng.uniform(0.85, 1.0))]
    for i, t in enumerate(hoops):
        r = b(t)
        parts.append(fk.revolve(f"{name}_hoop{i}", foot, axis, [(height * t - 0.24, r - 0.05), (height * t - 0.24, r + 0.13), (height * t + 0.24, r + 0.13), (height * t + 0.24, r - 0.05)],
                                hoop, staves, caps=False))
    return parts


def trap(name, a, b, radius, mats, rng):
    """An eel trap from its closed neck at a to its mouth at b: withies bent over rings, dark inside, its mouth flared."""
    wicker, withy = mats
    a, b = V(a), V(b)
    prof = [(0.0, 0.2), (0.07, 0.42), (0.22, 0.6), (0.42, 0.95), (0.62, 1.0), (0.82, 0.78), (0.9, 0.8), (1.0, 1.15)]
    n, (u, v, w) = (b - a).length, fk._frame(b - a)
    parts = [fk.revolve(name, tuple(a), tuple(w), [(n * t, radius * r - 0.12) for t, r in prof[:-1]] + [(n * 0.97, radius * 0.95), (n * 0.8, radius * 0.3)], wicker, 9)]
    lines = []
    for k in range(12):
        c = math.tau * k / 12
        lines.append([tuple(a + w * (n * (t if t < 1 else 1 + rng.uniform(-0.01, 0.04))) + (u * math.cos(c + 0.5 * t) + v * math.sin(c + 0.5 * t)) * radius * r * rng.uniform(0.96, 1.04)) for t, r in prof])
    parts.append(web(name + "_withies", lines, withy, 0.15, tuple(u)))
    for i, (t, r) in enumerate(((0.05, 0.4), (0.24, 0.66), (0.44, 0.98), (0.64, 1.0), (0.85, 0.8), (0.98, 1.12))):
        parts.append(ring(f"{name}_ring{i}", tuple(a.lerp(b, t)), tuple(w), radius * r + 0.05, 0.17, withy, 8))
    return parts
