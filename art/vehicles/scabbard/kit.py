"""What the Scabbard's scripts share: its measures (Scabbard.cs has the same), the line of the bar that is its backbone, and the shapes lacedkit lacks:
flat forged bars, thick plates, leather laces, a wheel's laced shoulder guard, a plain one, boards along a line, and the mirror for the left side's parts.

Geometry is in the game's vehicle space (10 to a metre; x across with +x the left, y up, z forward, the origin in the middle of the physics box).
"""
import math

import bmesh
import bpy
from common.blendkit import B, tiled_material as T
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from kits import lacedkit as wk
from kits.lacedkit import Frame, Shape, V, pipe

X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))

GROUND, AXLE, RADIUS, WIDE = -6.5, -3.0, 3.605, 2.31    # the all-terrain tyre as drawn; an off-road one is 3.78 by 2.53, a paddle 2.75 wide
PRESSED = 0.9                                   # how far a wheel rises into its guard with the suspension fully in
FRONT, REAR = 9.35, -8.8
SEAT = (0.0, -2.2, -3.9)                        # the rider's seat point
GRIP, PEG = (2.2, 4.87, 1.46), (2.7, -3.27, -2.94)  # under the rider's palms and soles, from it
BASE = -5.1                                     # the engines' underside, on the cradle's two bearers
GATE = 4.8                                      # the two down bars before the engine
LAMP = (0.0, 4.4, 9.95)
PIPE_END = (2.35, -4.55, -7.0)
RAKE, TRAIL = 0.338, 0.3                        # how far the steering line goes back for each unit up; how far it passes behind the axle
NOSE, TAIL = 7.45, -13.1                         # the bar's ends
SIDE_X, SIDE_Z = 11.2, -8.3                    # a sidecar's wheel


def materials():
    """lacedkit's black set, its iron and its dark boards browned (a neutral grey turns blue in the shade of noon); m["bone"]: the pale boards' old lacquer,
    m["bar"]: the bar's, lighter; m["light"]: a cord of old pale hemp; m["plank"], m["tarp"], m["pelt"]: brown wood, tan canvas, brown hides."""
    m = wk.materials("black")
    for role, tint in {"frame": (0.260, 0.223, 0.184), "iron": (0.336, 0.296, 0.251), "raw": (0.425, 0.382, 0.334), "edge": (0.665, 0.605, 0.53), "lame": (0.350, 0.311, 0.268),
                       "paint": (0.262, 0.231, 0.202), "other": (0.415, 0.362, 0.304)}.items():
        m[role]["tint"] = tint
    m["plank"] = T("Plank", "OldTimber_DIF.dds", 11.0, "OldTimber_NML.dds", rough=0.95, tint=(0.50, 0.415, 0.33))
    m["tarp"] = T("Tarp", "Tiling_Cloth_diffuse.dds", 12.0, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.42, 0.42, 0.42))
    m["pelt"] = T("Pelt", "Leatheresque_DIF.dds", 9.0, "Leatheresque_NML.dds", rough=0.95, tint=(0.325, 0.275, 0.24))
    m["bone"] = T("Bone", wk.LACQUER, 20.0, own=True, rough=0.95, tint=(0.465, 0.40, 0.357))
    m["bar"] = T("Bar", wk.LACQUER, 20.0, own=True, rough=0.95, tint=(0.68, 0.605, 0.56))        # mostly seen from its shaded sides
    for k in ("bone", "bar"):
        m[k]["chips"], m[k]["pale"] = wk.CHIPS["bone"], True
    m["lamp"] = T("Lens", "Scratch_C_82.dds", 9, None, rough=0.4, tint=(1.0, 0.82, 0.64))        # a paler yellow turns green in the blue shade of noon
    m["light"] = T("LightCord", "rope.png", 3.0, own=True, rough=0.95, tint=(0.585, 0.615, 0.66))
    return m


def steer(y):
    """The steering line's z at the height y."""
    return FRONT - TRAIL - RAKE * (y - AXLE)


def leg(y):
    """The fork's legs' line."""
    return FRONT - RAKE * (y - AXLE)


# --- the bar --------------------------------------------------------------------------------------------------------------------------------

LOW = (SEAT[2], 1.32)                           # the lowest point of the bar's middle, under the rider


def spine(z):
    """The bar's middle at z, the way along it (forward) and its upper side: a long rise to the steering, a sweep up that leaves the rear
    wheel its travel, straight from there."""
    d = z - LOW[0]
    if d > 0:
        y, slope = LOW[1] + 0.0194 * d * d, 0.0388 * d
    else:
        e = min(-d, 3.5)
        y, slope = LOW[1] + 0.08 * e * e + 0.56 * max(0.0, -d - 3.5), -0.16 * e
    t = V((0, slope, 1)).normalized()
    return V((0, y, z)), t, V((0, t.z, -t.y))


def thick(z):
    """The bar's half width and half height at z: a sheathed blade's, flat, a little slimmer towards its tip."""
    back = max(0.0, (-5 - z) / 8) ** 1.2
    return 0.74 - 0.20 * back, 0.80 - 0.10 * back


OVAL = [(0.52, 1.0), (1.0, 0.5), (1.0, -0.5), (0.52, -1.0), (-0.52, -1.0), (-1.0, -0.5), (-1.0, 0.5), (-0.52, 1.0)][::-1]


def around(z, k=1.0, more=0.0):
    """A ring of points round the bar at z, k times its size and more out."""
    p, _, n = spine(z)
    w, t = thick(z)
    return [p + X * (u * (w * k + more)) + n * (v * (t * k + more)) for u, v in OVAL]


def lace(s, m, pts, wide=0.27, thick_=0.1, closed=False, deep=0.05, mat=None):
    """A flat lace (mat: of leather when none is given) along points of a surface [(point, the way it faces)], its two ends drawn into it; closed: its last
    point is its first again; deep: how far its underside lies in the surface."""
    run, last, n = 0.0, None, len(pts)
    for i, (p, o) in enumerate(pts):
        a, b = (pts[1], pts[-2]) if closed and i in (0, n - 1) else (pts[min(i + 1, n - 1)], pts[max(i - 1, 0)])
        side = (a[0] - b[0]).cross(o).normalized() * (wide / 2)
        h = thick_ - (0.16 if i in (0, n - 1) and not closed else 0.0)
        row = s.add([p - side - o * deep, p - side * 0.75 + o * h, p + side * 0.75 + o * h, p + side - o * deep])
        run += (p - pts[i - 1][0]).length if i else 0.0
        for q, w in zip(row, (-0.65, -0.35, 0.35, 0.65)):
            s.uv[q] = (run, w * wide)
        if last:
            good = (s.v[last[2]] - s.v[last[1]]).cross(s.v[row[1]] - s.v[last[1]]).dot(o) > 0
            s.loft(*((last, row) if good else (row, last)), mat or m["tie"])
        last = row


def band(name, m, points, outs, width=1.1, side=None, closed=True, rivet=None):
    """A strap round a body of ours."""
    s = Shape(name)
    wk._band(s, m, points, outs, side or Z, width, 0.17, stitch=False, closed=closed)
    if rivet is not None:
        p, o = points[rivet], outs[rivet]
        for e in (-0.24, 0.24):
            s.stud(p + (side or Z).normalized() * (e * width) + o * 0.14, o, m["iron"], 0.17 * width)
    return [s.build()]


def surface(ob):
    """Where a line from a point along a way first meets a finished part, or None: a function of the two."""
    tree = BVHTree.FromPolygons([v.co.copy() for v in ob.data.vertices], [tuple(q.vertices) for q in ob.data.polygons])

    def met(p, way):
        hit = tree.ray_cast(B(tuple(p)), B(tuple(way)))[0]
        return None if hit is None else V((-hit.x, hit.z, hit.y))
    return met


# --- plates and flat bars ---------------------------------------------------------------------------------------------------------------------

def slab(s, outline, w0, w1, mat, rim=None, cut=0.14):
    """A thick plate in the shape's frame: a convex outline [(right, up)] counter-clockwise, from w0 out to w1, its edges bevelled; rim: the bevels'
    material."""
    cx, cy = sum(p[0] for p in outline) / len(outline), sum(p[1] for p in outline) / len(outline)

    def shrunk(line, d):
        out = []
        for x, y in line:
            r = math.hypot(x - cx, y - cy)
            out.append((x - (x - cx) / r * d, y - (y - cy) / r * d))
        return out
    inner = shrunk(outline, cut)
    rings = [s.add([(x, y, w) for x, y in line], d) for line, w, d in ((inner, w0, 0.85), (outline, w0 + cut, 0.9), (outline, w1 - cut, 0.95), (inner, w1, 1.0))]
    n = len(outline)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        s.loft(a, b, rim if rim and i != 1 else mat, [wk._rng.uniform(1.0, 1.25) for _ in range(n)] if i != 1 else 1.0)
    s.cap(rings[0], mat, 0.95, back=True)
    s.cap(rings[-1], mat)


def disc_line(r, n=16, lobes=0.0):
    return [(r * math.cos(a) * (1 + lobes * math.cos(4 * a)), r * math.sin(a) * (1 + lobes * math.cos(4 * a))) for a in (math.tau * (i + 0.5) / n for i in range(n))]


def flat(name, m, points, wide, thick_, across=(1, 0, 0), mat="frame", rim="iron", ends=(0.6, 0.6), worn=0.4):
    """A flat forged bar through game points, thin along across, its two edges ground like a blade's and worn here and there; wide: its width, one or
    one a point; ends: how much of it is left where it is beaten round at either end."""
    pts, ax = [V(p) for p in points], V(across).normalized()
    s = Shape(name)
    s.new(wk._rng.uniform(0.92, 1.06))
    n = len(pts)
    wide = wide if isinstance(wide, (list, tuple)) else [wide] * n
    rows = []

    def ring(p, d, w, t):
        side = d.cross(ax).normalized()                 # ax, side, d: right-handed
        a = ax - d * ax.dot(d)
        return [p + a * (x * t / 2) + side * (y * w / 2) for x, y in ((0, -1), (1, -0.62), (1, 0.62), (0, 1), (-1, 0.62), (-1, -0.62))]
    ds = [((pts[min(i + 1, n - 1)] - pts[i]).normalized() + (pts[i] - pts[max(i - 1, 0)]).normalized()).normalized() for i in range(n)]
    e = 0.45 * wide[0]
    rows.append(ring(pts[0] - ds[0] * e, ds[0], wide[0] * ends[0], thick_ * 0.8))
    for p, d, w in zip(pts, ds, wide):
        rows.append(ring(p, d, w, thick_))
    e = 0.45 * wide[-1]
    rows.append(ring(pts[-1] + ds[-1] * e, ds[-1], wide[-1] * ends[1], thick_ * 0.8))
    idx, run = [], 0.0
    for i, r in enumerate(rows):
        run += (sum(r, V((0, 0, 0))) / 6 - sum(rows[i - 1], V((0, 0, 0))) / 6).length if i else 0.0
        q = s.add(r)
        for k, j in enumerate(q):
            s.uv[j] = (run, 0.45 * k)
        idx.append(q)
    body, edge = wk._mat(m, mat), wk._mat(m, rim)
    ccw = (rows[0][1] - rows[0][0]).cross(rows[0][2] - rows[0][0]).dot(ds[0]) > 0
    for a, b in zip(idx, idx[1:]):
        mats = [edge if k in (0, 2, 3, 5) and wk._rng.random() < worn else body for k in range(6)]
        s.loft(*((a, b) if ccw else (a[::-1], b[::-1])), mats if ccw else mats[::-1], [wk._rng.uniform(0.92, 1.12) for _ in range(6)])
    s.cap(idx[0] if ccw else idx[0][::-1], body, back=True)
    s.cap(idx[-1] if ccw else idx[-1][::-1], body)
    return [s.build()]


def curve(points, steps=5):
    """A smooth line through points (Catmull-Rom)."""
    p = [V(q) for q in points]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(steps):
            t = k / steps
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def rod(name, m, points, radius, mat, sides=6, steps=3):
    return [pipe(name, points, radius, wk._mat(m, mat), sides=sides, steps=steps)]


def ray(a):
    """The way from an axle at a degrees round it: 0 ahead, 90 up."""
    return V((0, math.sin(math.radians(a)), math.cos(math.radians(a))))


# --- shells ---------------------------------------------------------------------------------------------------------------------------------

#        share of the half width, how far down, how much it faces aside
NARROW = [(-1.0, -1.25, -1.6), (-0.97, -0.55, -1.1), (-0.87, -0.05, -0.45), (-0.45, 0.07, -0.12), (0.0, 0.14, 0.0), (0.45, 0.07, 0.12), (0.87, -0.05, 0.45), (0.97, -0.55, 1.1), (1.0, -1.25, 1.6)]
BROAD = [(u, -1.45 * abs(u) ** 2.3, 1.15 * math.copysign(abs(u) ** 1.3, u)) for u in (-1.0, -0.88, -0.68, -0.38, 0.0, 0.38, 0.68, 0.88, 1.0)]


def shoulder(name, m, centre, angles, halves, radii, bow, section=NARROW, skins=(), columns=(0.55,), cord=None, mat="lame", wide=0.27, thick_=0.38, lift=0.32, knots=False):
    """Broad lames over a wheel, laced to each other like a shoulder guard's, from the first angle (degrees round the axle, 0 ahead, 90 up) to the last,
    whose free edge stands furthest out; halves: half their width at each edge, radii: how far from the axle, bow: how many degrees further their edges
    reach in the middle; mat: the lames' material, skins {lame: material} for single ones; columns: where the pairs of cords run, in shares of the half width;
    knots: only a cross of cord over each joint there, not a pair of cords all the way; cord: their material (leather when none is given), wide: their width;
    thick_, lift: the lames' thickness, how far their edges stand off the next."""
    way, hop, c0 = 1 if angles[-1] > angles[0] else -1, 0.5, V(centre)
    lines, outs = [], []
    for i, (a, half, r) in enumerate(zip(angles, halves, radii)):
        line, out = [], []
        for u, v, lean in section:
            d = ray(a + way * (bow if i else 0.0) * (1 - 1.15 * u * u))
            line.append(c0 + X * (u * half) + d * (r + v))
            out.append((d + X * lean).normalized())
        lines.append(line)
        outs.append(out)
    s = Shape(name)
    wk._lames(s, m, lines, mat, 1, outs=outs, thick=thick_, lift=lift, over=hop, crown=0.1, lining="board", mats=dict(skins))
    n = len(section) - 1
    for i in dict(skins):               # their rims: the lacquer is gone in places
        for k in range((4 * n + 2) * i + 2 * n, (4 * n + 2) * i + 3 * n):
            idx, was, shade, shift = s.f[k]
            s.f[k] = (idx, m["edge"], 0.62 * shade, shift) if wk._rng.random() < 0.4 else (idx, was, min(shade, 1.05), shift)
    shell = s.build()
    met, c, step = surface(shell), Shape(f"{name}lace"), 1.5 * 2.4 * math.radians(1) * radii[0]

    def half_at(t):
        return next(p + (q - p) * (t - a) / (b - a) for a, b, p, q in zip(angles, angles[1:], halves, halves[1:]) if (t - a) * (t - b) <= 0 or b == angles[-1])

    def cord_on(ts, xs, overs, lean, end=False):
        """A cord over the lames through the points xs across at the angles ts, taut over their edges."""
        rs = []
        for t, x in zip(ts, xs):
            hit = met(c0 + X * x + ray(t) * (max(radii) + 4), -ray(t))
            rs.append(rs[-1] if hit is None else (hit - c0).dot(ray(t)))
        rs = [max(rs[max(0, k - 1):k + 2]) for k in range(len(rs))]
        for order in (range(1, len(rs)), range(len(rs) - 2, -1, -1)):
            for k in order:
                rs[k] = max(rs[k], rs[k - order.step] - step)
        pts = [(c0 + X * x + ray(t) * (r + over), (ray(t) + X * lean).normalized()) for t, x, r, over in zip(ts, xs, rs, overs)]
        if end:                         # round the last lame's edge
            pts.append((pts[-1][0] - pts[-1][1] * 0.5, (pts[-1][0] - pts[-2][0]).normalized()))
        lace(c, m, pts, wide, 0.1, mat=cord)
    for u in [e * k for k in columns for e in (-1, 1)]:
        lean = next(p[2] + (q[2] - p[2]) * (u - p[0]) / (q[0] - p[0]) for p, q in zip(section, section[1:]) if u <= q[0])
        edges = [a + way * (bow * (1 - 1.15 * u * u) + math.degrees(hop / r)) for a, r in zip(angles[1:], radii[1:])]        # where a lame ends at u
        for e in (-1, 1):
            c.new(wk._rng.uniform(0.85, 1.1))
            if knots:
                for q in edges[:-1]:
                    c.new(wk._rng.uniform(0.85, 1.1))
                    fs = [k / 3 for k in range(-3, 4)]
                    ts = [q + way * (-1.5 + 7 * f) for f in fs]
                    cord_on(ts, [u * half_at(t) + e * 1.5 * wide * f for t, f in zip(ts, fs)], [0.06 * (1 - abs(f)) * (e > 0) for f in fs], lean)
                continue
            crossings = [q - way * 3.5 for q in edges]
            k = round(abs(edges[-1] - angles[0]) / 2.4)
            ts = [angles[0] + way * 2 + (edges[-1] + way * 0.6 - angles[0] - way * 2) * i / (k - 1) for i in range(k)]
            xs, overs = [], []
            for t in ts:
                q = min(range(len(crossings)), key=lambda q: abs(crossings[q] - t))
                f = max(-1.0, min(1.0, (t - crossings[q]) * way / 5.5))
                xs.append(u * half_at(t) + e * wide * f * (-1) ** q)
                overs.append(0.09 * (1 - abs(f)) * (e > 0))
            cord_on(ts, xs, overs, lean, True)
    return [shell, c.build()]


def solid(ob):
    """An object of closed bodies with every face turned outward."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def boards(name, m, path, low, tops, wide=1.75, thick_=0.36, mats=None, cord="light", lines=(0.3, 0.72), roll=4.0, tied=None):
    """One row of boards standing along a line of points (game x and z; their outside to the right of who walks it), laced to each other: from the height low
    up to tops (one, or a function of a point); mats {number: material} for the odd ones; tied(point): whether a joint there is laced. Returns the parts and
    the line along their heads [(point, outward)]."""
    s = Shape(name)
    pts = [V((p[0], low, p[1])) for p in path]
    n = max(1, round(wk._length(pts) / wide))
    ends = [wk._along(pts, wk._length(pts) * i / n) for i in range(n + 1)]
    put = []
    for i, (a, b) in enumerate(zip(ends, ends[1:])):
        along = (b - a).normalized()
        out = along.cross(Y)
        mid = (a + b) / 2
        at, to = [(tops(q) if callable(tops) else tops) - low for q in (a, b)]
        h = (at + to) / 2 + wk._rng.uniform(-0.12, 0.12)
        turn, tilt = math.radians(roll * wk._rng.uniform(0.5, 1.4)), math.radians(wk._rng.uniform(-1.0, 1.0))
        x = along * math.cos(turn) - out * math.sin(turn)
        up = Y * math.cos(tilt) + x * math.sin(tilt)
        x, first = (x - up * x.dot(up)).normalized(), len(s.v)
        wk._slat(s, m, mid + Y * (h / 2), x, up, (b - a).length * 1.06, h, wk._mat(m, (mats or {}).get(i, "paint")), thick=thick_, lapped=i > 0, whole=True, dent=0.6)
        for q in s.v[first:]:               # its head follows the line of the tops
            q.y += (to - at) * (q - mid).dot(along) / (b - a).length * max(0.0, (q.y - low) / h - 0.4) / 0.6
        put.append((mid, along, out, h, (b - a).length))
    corners = []
    for joint, (a, d, o, h, w), (b, e, q, k, u) in zip(ends[1:], put, put[1:]):
        if o.dot(q) < 0.5 or tied and not tied(joint):          # not round a sharp corner
            continue
        for v in lines:
            at = joint + Y * (min(h, k) * v)
            if o.dot(q) < 0.97:
                corners.append((at, (d, e), (o, q)))
            else:
                out = (o + q).normalized()
                wk._cross(s, at + out * (thick_ + 0.06), (b - a).normalized(), Y, out, wk._mat(m, cord), 0.5 * (w + u) / 1.9)
    wall, ties = s.build(), Shape(f"{name}ties")
    met = surface(wall)
    for at, ways, outs in corners:      # where the wall turns, two ties drawn tight from the one board's face to the other's
        for k in (-1, 1):
            ties.new(wk._rng.uniform(0.8, 1.1))
            rise, pts = k * wk._rng.uniform(0.25, 0.5), []
            for j, x in ((0, -0.75), (0, -0.2), (1, 0.2), (1, 0.75)):
                p, out = at + ways[j] * x + Y * (rise * x), outs[j]
                hit = met(p + out * 2, -out)
                pts.append((p + out * thick_ if hit is None else hit, out if abs(x) > 0.5 else (out * 2 + outs[1 - j]).normalized()))
            lace(ties, m, [(p + o * (0.08 if 0 < i < 3 and k > 0 else 0.0), o) for i, (p, o) in enumerate(pts)], 0.3, 0.13, mat=wk._mat(m, cord))
    return [wall] + ([ties.build()] if corners else []), [(a + Y * h, o) for a, _, o, h, _ in put]


def mirrored(parts):
    """Copies of finished parts for the vehicle's other side (x to -x)."""
    out = []
    for ob in parts:
        me = ob.data.copy()
        me.transform(ob.matrix_world)
        me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        me.flip_normals()
        copy = bpy.data.objects.new(ob.name + "_left", me)
        bpy.context.collection.objects.link(copy)
        out.append(copy)
    return out


def clear(a):
    """How far from an axle at rest a guard's inner face has to be at a degrees: off-road tyres with the suspension fully in, a finger's breadth over them."""
    a = math.radians(a)
    return PRESSED * math.sin(a) + math.sqrt(3.86 ** 2 - (PRESSED * math.cos(a)) ** 2)


def rest(name, m, at, half, high, lean, mat, boards_=3, lines=(0.72,), pad=1.5):
    """A back to lean on that looks good from behind: boards laced to each other on two bars, a hide pad before them. at: the middle of its foot, on the pad's
    face; it leans back by lean for each unit up; half: half its width; pad: how far down from its head the pad ends."""
    up = V((0, 1, -lean)).normalized()
    s = Shape(name, Frame(at, up.cross(X), up))         # facing back
    n = boards_
    for i in range(n):
        u = half * ((2 * i + 1) / n - 1)
        h = high * (1 - 0.05 * abs(2 * i + 1 - n) / n)
        wk._slat(s, m, V((u, h / 2, 0.42)), V((1, 0, 0)), V((0, 1, 0)), 2 * half / n * 1.05, h, wk._mat(m, mat), thick=0.3, lapped=i > 0, whole=True, dent=0.6)
    for i in range(1, n):
        for v in lines:
            wk._cross(s, V((half * (2 * i / n - 1), high * v, 0.78)), V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1)), m["tie"], half / n)
    s.new(1.0)
    c = 0.45
    ring = lambda k, w, d=1.0: s.add([(k * x, high / 2 - 0.15 + k * y, w) for x, y in ((-half + c, -high / 2 + pad), (half - c, -high / 2 + pad), (half - 0.12, -high / 2 + pad + c), (half - 0.12, high / 2 - pad), (half - c, high / 2 - pad + c), (-half + c, high / 2 - pad + c), (-half + 0.12, high / 2 - pad), (-half + 0.12, -high / 2 + pad + c))], d)  # noqa: E731
    r = [ring(0.96, 0.44, 0.7), ring(1.0, 0.2), ring(0.84, 0.0)]
    for a, b in zip(r, r[1:]):
        s.loft(b, a, m["hide"])
    s.cap(r[-1], m["hide"], back=True)
    for e in (-1, 1):
        s.new()
        s.bar(V((e * 0.52 * half, -0.9, 0.3)), V((e * 0.52 * half, 0.8 * high, 0.3)), V((0.2, 0, 0)), V((0, 0, 0.15)), m["frame"])
    return [s.build()]
