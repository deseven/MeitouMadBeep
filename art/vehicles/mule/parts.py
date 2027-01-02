"""What the Mule is put together from, beside blendkit and formkit: hewn beams and boards whose grain runs along them, sheets cut by hand, flat iron,
ropes pulled taut over a load, lashings, cloth. Everything takes game points (units of 10 cm; x across, y up, z forward) and returns Blender
objects that blendkit.join takes."""
import math
import random
import zlib

import bmesh
from mathutils import Matrix, Vector, noise

from common import formkit as fk
from common.blendkit import B, mesh_object, vary

RNG = random.Random(29)
V = Vector

# The single boards of OldTimber_DIF between their joints (its u, from and to), without the ones with nailed irons on them.
GRAIN = ((0.535, 0.650), (0.668, 0.760), (0.778, 0.888), (0.015, 0.180))
# The upright strand of rope.png (its u).
STRAND = (0.087, 0.170)


def own(name):
    """A part's own chance, so that it stays as it is whatever is added before it."""
    return random.Random(zlib.crc32(name.encode()))


def worn(ob, mat, length, rng):
    """Moves a scraped paint's texture (Scratch_C_13 and _82: whole above, worn off below their middle) so that a sheet is worn toward its lower
    edge."""
    if mat["ogre_diffuse"].startswith("Scratch_C_"):
        v = rng.uniform(0.46, 0.60) - length / mat["tile"]
        for face in ob.data.attributes["uv_shift"].data:
            face.vector = (face.vector[0], v)


def shaded(ob, low, high, rng=None):
    """Every face of ob a shade of its own part's, so boards out of one texture differ (blendkit.vary without its offset into the texture)."""
    k = (rng or own(ob.name)).uniform(low, high) - 1
    delta = ob.data.attributes.new("shade_delta", "FLOAT", "FACE")
    delta.data.foreach_set("value", [k] * len(ob.data.polygons))
    return ob


def timber(name, a, b, w, h, mat, up=(0, 1, 0), chamfer=None, rough=0.05, bow=0.0, ends=0.12, steps=None, shade=(0.74, 1.0), taper=0.0, rng=None):
    """A hewn beam or a board from a to b, w across and h along up: its edges worn off, its sides not quite true (rough, a share of its size),
    bowed up by bow in its middle, its ends cut askew by up to ends, the end at b thinner by the share taper. Its grain runs along it."""
    rng = rng or own(name)
    a, b = V(a), V(b)
    d = (b - a).normalized()
    side = d.cross(V(up)).normalized()
    top = side.cross(d).normalized()
    length, tile = (b - a).length, mat["tile"]
    n = steps or max(1, round(length / 4.5))
    c = min(w, h) * 0.16 if chamfer is None else chamfer
    x1, y1 = w / 2, h / 2
    outline = [(-x1 + c, -y1), (x1 - c, -y1), (x1, -y1 + c), (x1, y1 - c), (x1 - c, y1), (-x1 + c, y1), (-x1, y1 - c), (-x1, -y1 + c)]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    rings, along = [], []
    slant = {0: (rng.uniform(-ends, ends), rng.uniform(-ends, ends)), n: (rng.uniform(-ends, ends), rng.uniform(-ends, ends))}
    for k in range(n + 1):
        t = k / n
        small = 1 - taper * t
        at = a + d * (length * t) + top * (bow * 4 * t * (1 - t)) + side * (rng.uniform(-rough, rough) * w * 0.7) + top * (rng.uniform(-rough, rough) * h * 0.7)
        sx, sy = small * (1 + rng.uniform(-rough, rough)), small * (1 + rng.uniform(-rough, rough))
        ring = []
        for x, y in outline:
            p = at + side * (x * sx) + top * (y * sy)
            if k in slant:
                p += d * (slant[k][0] * x / x1 + slant[k][1] * y / y1)
            ring.append(bm.verts.new(B(p)))
        rings.append(ring)
        along.append(length * t / tile)
    v0 = rng.random()
    strip = rng.choice(GRAIN)
    for j in range(8):
        i = (j + 1) % 8
        wide = math.dist(outline[j], outline[i]) / tile
        if j % 2 == 0:
            strip = rng.choice(GRAIN)
        room = strip[1] - strip[0]
        u0 = strip[0] + rng.random() * max(0.0, room - wide)
        u1 = min(u0 + wide, strip[1])
        for k in range(n):
            f = bm.faces.new((rings[k][j], rings[k][i], rings[k + 1][i], rings[k + 1][j]))
            f.smooth = True
            for loop, uv in zip(f.loops, ((u0, along[k]), (u1, along[k]), (u1, along[k + 1]), (u0, along[k + 1]))):
                loop[layer] = V((uv[0], uv[1] + v0, 1.0))
    for ring in (rings[0], rings[-1]):
        f = bm.faces.new(ring)
        for loop, (x, y) in zip(f.loops, outline):
            loop[layer] = V((strip[0] + (x + x1) / tile * 0.6, v0 + y / tile, 1.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return shaded(mesh_object(name, bm, mat), *shade, rng)


def sheet(name, corner, across, down, w, h, mat, t=0.4, jag=0.13, warp=0.10, lift=None, nx=None, ny=None, shade=(0.80, 1.0), trim=None, rng=None):
    """A sheet cut by hand: its outer face from corner (its top left seen from outside) w along across and h along down, t thick inward. Its
    edges wander by jag, it bulges and sinks by warp; lift(u, v) (0..1 across and down) lifts it further off its plane, trim(u) (0..1 across)
    shortens it from below."""
    rng = rng or own(name)
    across, down = V(across).normalized(), V(down).normalized()
    out = down.cross(across).normalized()
    nx, ny = nx or max(2, round(w / 2.4)), ny or max(2, round(h / 2.6))
    s = rng.uniform(0, 900)

    def edge(k, x):
        return jag * 1.6 * noise.noise(V((s + 31.7 * k, x * 0.45, s * 0.3)))

    rows = []
    for j in range(ny + 1):
        v = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx
            x0, x1 = edge(0, v * h), w + edge(1, v * h)
            y0, y1 = edge(2, u * w), h + edge(3, u * w) - (trim(u) if trim else 0.0)
            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * v
            p = V(corner) + across * x + down * y
            off = warp * 1.5 * noise.noise(V((s + x * 0.22, y * 0.22, s * 0.7))) + (lift(u, v) if lift else 0.0)
            row.append(tuple(p + out * off))
        rows.append(row)
    centre = V(corner) + across * w / 2 + down * h / 2
    ob = fk.grid(name, rows, mat, t, outward=tuple(centre - out * 60))
    vary(ob, rng, shade)
    worn(ob, mat, h, rng)
    return ob


def planks(add, name, corner, along, across, length, width, n, mat, t=0.5, ragged=0.2, gap=0.06, shade=(0.66, 0.95), nailed=(), iron=None, steps=None, rough=0.03):
    """A wall of n boards nailed side by side on a frame: their outer faces from corner, each running length along `along`, the next one further
    across; outside is along x across. No two are quite as wide or as long (ragged), nor lie quite in one plane. nailed: how far along them the
    rows of nails stand, of iron."""
    rng = own(name)
    along, across = V(along).normalized(), V(across).normalized()
    out = along.cross(across)
    wide = [rng.uniform(0.80, 1.20) for _ in range(n)]
    k, at, spots = width / sum(wide), 0.0, []
    for i, b in enumerate(x * k for x in wide):
        base = V(corner) + across * (at + b / 2) - out * rng.uniform(0.0, 0.1)
        a, e = rng.uniform(-ragged, ragged), length + rng.uniform(-ragged, ragged)
        middle = base - out * t / 2
        add(timber(f"{name}_{i}", middle + along * a, middle + along * e, t, b - gap, mat, up=across, rough=rough, ends=0.06, steps=steps, shade=shade))
        spots += [tuple(base + along * (s + rng.uniform(-0.12, 0.12)) + across * (b * d)) for s in nailed for d in ((-0.24, 0.24) if b > 1.2 else (0.0,))]
        at += b
    if spots:
        add(nails(f"{name}_nails", spots, tuple(out), iron, 0.16, 0.11, 4))


def side_boards(add, name, side, x, z0, z1, y0, y1, n, mat, at=(), iron=None, **more):
    """Boards lying along a side wall whose outer face is x out: from z0 to z1 and from y0 up to y1, nailed at the posts' z of at."""
    corner, along = ((x, y0, z1), (0, 0, -1)) if side > 0 else ((-x, y0, z0), (0, 0, 1))
    planks(add, name, corner, along, (0, 1, 0), z1 - z0, y1 - y0, n, mat, nailed=[abs(z - corner[2]) for z in at], iron=iron, **more)


def side_uprights(add, name, side, x, z0, z1, bottom, top, n, mat, at=(), iron=None, **more):
    """Boards standing side by side on a side wall whose outer face is x out, from z0 to z1, nailed at the rails' heights of at."""
    corner, across = ((x, top, z1), (0, 0, -1)) if side > 0 else ((-x, top, z0), (0, 0, 1))
    planks(add, name, corner, (0, -1, 0), across, top - bottom, z1 - z0, n, mat, nailed=[top - y for y in at], iron=iron, **more)


def side_sheet(name, side, x, z0, z1, bottom, top, mat, **more):
    """A sheet on a side wall, its outer face x out."""
    return sheet(name, (side * x, top, z1 if side > 0 else z0), (0, 0, -side), (0, -1, 0), z1 - z0, top - bottom, mat, **more)


def bent(name, section, z0, z1, mat, t=0.4, crumple=0.10, nz=None, jag=0.12, shade=(0.84, 1.0), inside=None, rng=None):
    """A bent sheet along z: section [(x, y)] its outer face across, from the end at z0 to the one at z1, t thick away from `inside` outward
    (a point (x, y) the sheet lies over; default: under its middle)."""
    rng = rng or own(name)
    nz = nz or max(2, round((z1 - z0) / 2.4))
    s = rng.uniform(0, 900)
    rows = []
    for k in range(nz + 1):
        q = k / nz
        row = []
        for i, (x, y) in enumerate(section):
            end = jag * 1.6 * noise.noise(V((s + i * 0.5, (0 if k == 0 else 9) if k in (0, nz) else 4, 0))) if k in (0, nz) else 0.0
            n = V((noise.noise(V((s + x * 0.25, q * (z1 - z0) * 0.25, 3))), noise.noise(V((s + x * 0.25, q * (z1 - z0) * 0.25, 11))), 0)) * crumple * 1.5
            row.append((x + n.x, y + n.y, z0 + (z1 - z0) * q + end))
        rows.append(row)
    mid = inside or (sum(x for x, _ in section) / len(section), min(y for _, y in section) - 12)
    ob = fk.grid(name, rows, mat, t, outward=(mid[0], mid[1], (z0 + z1) / 2))
    vary(ob, rng, shade)
    worn(ob, mat, z1 - z0, rng)
    return ob


def flat(name, points, w, t, mat, wide=(0, 0, 1), closed=False):
    """Flat iron t thick bent through game points, its width w along `wide`, which the way through the points stays square to."""
    pts, wide = [V(p) for p in points], V(wide).normalized()
    n = len(pts)
    rows = [[] for _ in range(4)]
    for i, p in enumerate(pts):
        a = pts[(i - 1) % n] if closed or i > 0 else None
        b = pts[(i + 1) % n] if closed or i < n - 1 else None
        d0 = (p - a).normalized() if a is not None else (b - p).normalized()
        d1 = (b - p).normalized() if b is not None else d0
        out = (wide.cross(d0).normalized() + wide.cross(d1).normalized()).normalized()
        stretch = 1 / max(0.45, math.cos(0.5 * d0.angle(d1, 0.0)))
        for row, (x, y) in zip(rows, ((-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2))):
            row.append(tuple(p + wide * x + out * (y * stretch)))
    return fk._ring_solid(name, rows + [rows[0]], mat, closed, 0)


def angle(name, a, b, size, t, mat, up=(0, 1, 0), turn=(1, 1)):
    """Angle iron from a to b, its legs size wide and t thick, one along up (turn[1] its way), one across (turn[0] its way)."""
    sx, sy = turn
    shape = [(0, 0), (sx * size, 0), (sx * size, sy * t), (sx * t, sy * t), (sx * t, sy * size), (0, sy * size)]
    return fk.sweep(name, [a, b], shape if sx * sy > 0 else shape[::-1], mat, up=up)


def nails(name, points, normal, mat, radius=0.15, height=0.12, sides=6):
    return fk.bolts(name, [(p, normal) for p in points], mat, radius, height, sides)


# --- rope -----------------------------------------------------------------------------------------------------------------------------------

def rounded(points, bend, steps):
    """The way through points with its corners rounded by bend."""
    pts = [V(p) for p in points]
    path = [pts[0]]
    for a, p, b in zip(pts, pts[1:], pts[2:]):
        r = min(bend, (a - p).length * 0.48, (b - p).length * 0.48)
        s, e = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        path += [s.lerp(p, t).lerp(p.lerp(e, t), t) for t in (k / steps for k in range(steps + 1))]
    path.append(pts[-1])
    out = [path[0]]
    for p in path[1:]:
        if (p - out[-1]).length > 1e-3:
            out.append(p)
    return out


def rope(name, points, r, mat, bend=None, sides=6, steps=2, strip=STRAND, tile=None):
    """A rope of radius r through game points, its strands running along it: the upright strip of its texture (u from, to) laid half round it and
    back; tile: how much of the way one tile covers (default: as much as keeps the strand's proportions)."""
    path = rounded(points, r * 2.5 if bend is None else bend, steps)
    d = (path[1] - path[0]).normalized()
    u = d.cross(V((0, 1, 0)))
    u = u.normalized() if u.length > 1e-3 else V((1, 0, 0))
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    rings, way = [], [0.0]
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - p).normalized() + (p - path[max(i - 1, 0)]).normalized()
        t = t.normalized() if t.length > 1e-6 else d
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rings.append([bm.verts.new(B(p + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r)) for k in range(sides)])
        if i:
            way.append(way[-1] + (p - path[i - 1]).length)
    tile = tile or 2 * r / (strip[1] - strip[0])
    # An odd number of sides has the strip once all round: laid there and back, one side would get none of its width.
    half = sides / 2
    us = [strip[0] + (strip[1] - strip[0]) * (k / sides if sides % 2 else k / half if k <= half else 2 - k / half) for k in range(sides + 1)]
    for i in range(len(path) - 1):
        for k in range(sides):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
            f.smooth = True
            for loop, uv in zip(f.loops, ((us[k], way[i]), (us[k + 1], way[i]), (us[k + 1], way[i + 1]), (us[k], way[i + 1]))):
                loop[layer] = V((uv[0], uv[1] / tile, 1.0))
    for ring in (rings[0], rings[-1]):
        f = bm.faces.new(ring)
        for loop in f.loops:
            loop[layer] = V((strip[0] + 0.04, 0.5, 1.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def pole(name, points, r, mat, bend=1.8, sides=7, steps=3):
    """A crooked pole through game points, out of the same timber as the beams, its grain along it."""
    return shaded(rope(name, points, r, mat, bend, sides, steps, GRAIN[3], mat["tile"]), 0.72, 0.9)


def taut(a, b, points):
    """The way of a rope pulled tight from a to b over points, all (across, height), a the one with the smaller across: their upper hull."""
    pts = sorted([a, b] + [p for p in points if a[0] < p[0] < b[0]])
    out = []
    for p in pts:
        while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) >= 0:
            out.pop()
        out.append(p)
    return out


def ring(c, r, n=14):
    """Points round a lying round thing's section (across, height), for taut."""
    return [(c[0] + r * math.cos(math.tau * i / n), c[1] + r * math.sin(math.tau * i / n)) for i in range(n)]


def wrap(name, centre, axis, across, half, turns, r, mat, pitch=None, rng=None, sides=5, corners=4):
    """Turns of rope drawn tight round something: its axis, the direction across it, its half sizes along that and along the third direction;
    corners: 4 for a beam, more for a round thing."""
    rng = rng or own(name)
    axis, across = V(axis).normalized(), V(across).normalized()
    third, pitch = axis.cross(across), pitch or r * 1.9
    # A beam's corners lie on its section's corners, a round thing's on its circle.
    out = math.sqrt(2) if corners == 4 else 1 / math.cos(math.pi / corners)
    pts = []
    for i in range(turns * corners + 1):
        a = math.tau * (i + 0.5) / corners
        z = (i / corners - turns / 2) * pitch + rng.uniform(-0.1, 0.1) * r
        pts.append(tuple(V(centre) + axis * z + across * (math.cos(a) * out * (half[0] + r)) + third * (math.sin(a) * out * (half[1] + r))))
    return rope(name, pts, r, mat, bend=r * 1.5 if corners == 4 else 0.0, sides=sides, steps=1)


# --- moved parts ----------------------------------------------------------------------------------------------------------------------------

def moved(parts, at, roll=0.0, pitch=0.0, yaw=0.0):
    """Parts made round the origin turned (degrees: roll about z toward -x, pitch about x nose up, yaw about y toward +x) and put at a game point."""
    turn = (Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pitch), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y"))
    place = Matrix.Translation(B(at)) @ turn
    for ob in parts:
        ob.matrix_basis = place @ ob.matrix_basis
    return parts
