"""The Deadhead's shell: its surface, the places on it, and the ways its plates, tears, hoops and lashings are made. build_deadhead.py makes the
vehicle with it, deadhead_kits.py what is bought for it.

Everything is in the vehicle's own space (units of 10 cm; +x left, y up, z forward, the origin in the middle of the physics box). The ground at
rest is at y -8.7. What Vehicles/Deadhead.cs has too: SEAT, WHEEL_X, FRONT_Z, REAR_Z, HUB_Y, LAMP, POT, ENGINE, BENCH, GUN, GUNNER.
"""
import math
import random

import bmesh
from mathutils import Vector, geometry, kdtree, noise

import formkit as fk
from boatkit import own_uvs
from blendkit import B, hull, mesh_object
from formkit import Body, V, bolts, capped, grid, revolve

# --- the numbers the code has too -----------------------------------------------------------------------------------------------------------
SEAT = (3.8, -5.9, 1.6)            # the riders' seat points (+-x, y, z): the driver at -x
WHEEL_X, FRONT_Z, REAR_Z, HUB_Y = 9.5, 15.8, -13.5, -4.6
LAMP = (-5.2, -0.3, 25.0)          # the one lamp's glass, in the barrel on the nose's right cheek
POT = (-9.0, 10.0, -5.5)           # the mouth of the pot on the arm's stump: the exhaust's end
ENGINE = (0.0, -3.7, 16.8)         # the middle of the engine's underside
BENCH = (3.35, -2.9, -12.25)       # the four on the bed: +-x, y, and the z they sit 1.05 before and behind, back to back
GUN, GUNNER = (0.0, 9.6, -13.5), (0.0, -0.4, -9.4)  # the foot of the gun on the pedestal, its gunner's seat point (on the planks)

# --- the bed (the bay's kits stand on it: keep its floor) ------------------------------------------------------------------------------------
BED_Y, BED_FRONT, BED_BACK, BED_X = -0.4, -2.3, -21.35, 7.1

FLOOR_Y = SEAT[1] + 2.5
SILL = -3.4
GIRDER_X = 3.9
COLLAR_Z = 16.05

# --- surfaces -------------------------------------------------------------------------------------------------------------------------------

class Pod(Body):
    """The head's surface: a Body with dents (everything laid on it follows them)."""

    def __init__(self, stations, dents):
        super().__init__(stations)
        self.dents = []
        self.dents = [(V(self.at(z, a)), r, V(self.normal(z, a)) * -d) for z, a, r, d in dents]

    def _raw(self, z, angle):
        p = super()._raw(z, angle)
        for c, r, d in self.dents:
            k = (p - c).length / r
            if k < 1:
                p = p + d * (1 - k * k) ** 2
        return p


class Raised(Body):
    """Another body's surface raised along its normals, by a length or by a function of z and the angle: for what stands off it."""

    def __init__(self, body, lift):
        super().__init__(body.st)
        self.body, self.lift = body, lift

    def _raw(self, z, angle):
        h = self.lift(z, angle) if callable(self.lift) else self.lift
        return self.body._raw(z, angle) + self.body.normal(z, angle) * h


class Placed(Body):
    """Another body turned and moved: where its origin lies and its own x and y point. It is open at its z0; its own angles hold on it."""

    def __init__(self, body, origin, x, y):
        super().__init__(body.st)
        self.body, self.origin = body, V(origin)
        x, y = V(x).normalized(), V(y).normalized()
        self.axes = (x, y, x.cross(y))

    def _turn(self, p):
        return self.axes[0] * p.x + self.axes[1] * p.y + self.axes[2] * p.z

    def _raw(self, z, angle):
        return self.origin + self._turn(self.body._raw(z, angle))

    def normal(self, z, angle):
        return self._turn(self.body.normal(z, angle))


# The head: shoulders over the riders, a waist between the front wheels just wide enough for the largest engine, a blunt heavy nose. Its dents:
# (z, angle, radius, depth).
POD = Pod([(-3.2, 8.6, -5.4, 9.7, 2.6), (0.5, 9.3, -5.6, 10.4, 2.6), (3.5, 9.5, -5.6, 10.6, 2.6), (6.4, 9.4, -5.4, 10.2, 2.6), (8.3, 9.1, -5.2, 9.45, 2.6),
           (9.6, 8.6, -5.0, 8.1, 2.55), (10.8, 7.9, -4.75, 6.85, 2.5), (12.4, 7.0, -4.4, 6.05, 2.45), (14.5, 6.3, -4.1, 5.6, 2.4), (17.0, 6.2, -4.1, 5.3, 2.45),
           (19.5, 6.4, -4.25, 5.0, 2.55), (21.5, 6.2, -4.3, 4.4, 2.65), (23.2, 5.4, -3.95, 3.4, 2.6), (24.4, 4.1, -3.3, 2.2, 2.5), (25.2, 2.5, -2.4, 0.9, 2.3),
           (25.6, 0.04, -0.9, -0.82, 2.0)],
          [(23.2, 62, 3.9, 1.25), (23.4, -20, 3.4, 0.9), (21.0, 200, 3.0, 0.5), (9.9, 30, 3.4, 0.9), (3.6, 42, 3.4, 0.8), (2.4, 128, 3.4, 0.7),
           (12.6, -14, 3.0, 0.6)])


# The slanted cut at the neck, and the hoop over the brow (z at a point across and up).
def neck(x, y):
    return -1.8 + 0.13 * (y + 3.4)


def brow(x, y):
    return 7.3 + 0.06 * (y + 3.4)


def collar(x, y):
    return COLLAR_Z


# --- the surface: places on it --------------------------------------------------------------------------------------------------------------

def solve(body, cut, a):
    """The z where body's surface at angle a meets the slanted cut."""
    z = cut(0.0, 3.0)
    for _ in range(9):
        x, y, _ = body.at(z, a)
        z = cut(x, y)
    return z


def flank(body, z, y, side):
    """The angle of body's surface at height y on its side (+-1)."""
    w, y0, y1, n, _ = body.station(z)
    s = max(-1.0, min(1.0, (y - (y1 + y0) / 2) / ((y1 - y0) / 2)))
    a = math.degrees(math.asin(math.copysign(abs(s) ** (n / 2), s)))
    return a if side > 0 else 180 - a


def over(body, z, x):
    """The angle of body's top at x."""
    w, _, _, n, dx = body.station(z)
    c = max(-1.0, min(1.0, (x - dx) / w))
    return math.degrees(math.acos(math.copysign(abs(c) ** (n / 2), c)))


def crown(body, z, x):
    """The height of body's top at x."""
    return body.at(z, over(body, z, x))[1]


def ray(body, origin, direction):
    """Where a ray from inside body leaves it (its dents left out), and the normal there."""
    def f(p):
        w, y0, y1, n, dx = body.station(p.z)
        return abs((p.x - dx) / w) ** n + abs((2 * p.y - y1 - y0) / (y1 - y0)) ** n - 1 if body.z0 < p.z < body.z1 else 1.0
    o, d, lo, hi = V(origin), V(direction).normalized(), 0.0, 14.0
    for _ in range(26):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(o + d * mid) < 0 else (lo, mid)
    p, e = o + d * lo, 0.03
    return p, Vector([f(p + Vector(k) * e) - f(p - Vector(k) * e) for k in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]).normalized()


def cut_path(body, cut, a0=0.0, a1=360.0, da=6.0, lift=0.0):
    """The spots (point, normal) along the slanted cut of body from a0 to a1."""
    whole = abs(a1 - a0) >= 359.9
    n = int(math.ceil(abs(a1 - a0) / da))
    out = []
    for i in range(n if whole else n + 1):
        a = a0 + (a1 - a0) * i / n
        z = solve(body, cut, a)
        out.append((body.at(z, a, lift), body.normal(z, a)))
    return out


def along(body, points, lift=0.0):
    """Spots on body through [(z, angle)]."""
    return [(body.at(z, a, lift), body.normal(z, a)) for z, a in points]


def lifted(spots, h):
    """The spots raised by h along their normals."""
    return [(tuple(V(p) + V(n) * h), n) for p, n in spots]


# --- the skin: one plate with its openings --------------------------------------------------------------------------------------------------

TORN = []       # the torn edges' points once bent: the rust goes round them


class Flat:
    """The body's skin laid out flat, to be cut and meshed there: across by the angle, up by the way along the body (its mean over the sides)."""
    ACROSS = 0.11

    def __init__(self, body, n=500):
        self.body = body
        self.zs = [body.z0 + (body.z1 - body.z0) * i / n for i in range(n + 1)]
        sides = [[body._raw(z, a) for z in self.zs] for a in range(0, 360, 45)]
        self.way = [0.0]
        for i in range(1, n + 1):
            self.way.append(self.way[-1] + sum((s[i] - s[i - 1]).length for s in sides) / len(sides))

    def _between(self, xs, ys, x):
        lo, hi = 0, len(xs) - 1
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if xs[mid] <= x else (lo, mid)
        t = (x - xs[lo]) / max(1e-9, xs[hi] - xs[lo])
        return ys[lo] + (ys[hi] - ys[lo]) * t

    def length(self, z):
        return self._between(self.zs, self.way, z)

    def z(self, way):
        return self._between(self.way, self.zs, way)

    def to(self, z, a):
        return Vector((a * self.ACROSS, self.length(z)))


def within(p, polygon):
    """Whether the flat point p lies inside polygon."""
    inside, n = False, len(polygon)
    for i in range(n):
        a, b = polygon[i], polygon[i - 1]
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            inside = not inside
    return inside


def turning(polygon):
    """The flat polygon's area, positive when it runs round to the left."""
    return sum(polygon[i - 1].x * polygon[i].y - polygon[i].x * polygon[i - 1].y for i in range(len(polygon))) / 2


def sawn(body, points, step=0.55):
    """The edge of a sawn opening through [(z, angle)]: spots (z, angle, 0)."""
    out = []
    for (z0, a0), (z1, a1) in zip(points, points[1:] + points[:1]):
        k = max(1, int(math.ceil((V(body.at(z1, a1)) - V(body.at(z0, a0))).length / step)))
        out += [(z0 + (z1 - z0) * i / k, a0 + (a1 - a0) * i / k, 0.0) for i in range(k)]
    return out


def ripped(body, tips, seed, step=0.4, bite=(0.13, 0.27), left=None):
    """The edge of a torn opening through its tips [(z, angle, how far the tip is bent out)]: between two tips the plate is bitten out in one long
    arc, so that only the tips stand, bent up. Spots (z, angle, bend). With left (whether the bites go to the left of the way) the edge is open, from
    the first tip to the last."""
    rng, closed = random.Random(seed), left is None
    left = left if not closed else sum(tips[i - 1][1] * tips[i][0] - tips[i][1] * tips[i - 1][0] for i in range(len(tips))) > 0
    out = []
    for i, (z0, a0, h0) in enumerate(tips if closed else tips[:-1]):
        z1, a1, h1 = tips[(i + 1) % len(tips)]
        turn = max(1.0, body.station((z0 + z1) / 2)[0]) * math.pi / 180
        dx, dz = (a1 - a0) * turn, z1 - z0
        length = math.hypot(dx, dz)
        depth = min(1.0, rng.uniform(*bite) * length)
        nx, nz = ((dz, -dx) if left else (-dz, dx))
        nx, nz = nx / length, nz / length
        k = max(2, int(math.ceil(length / step)))
        skew = rng.uniform(0.75, 1.35)
        for j in range(k):
            t = j / k
            off = depth * 4 * t ** skew * (1 - t ** skew) + (0.09 * noise.noise(Vector((i * 3.1 + seed, j * 0.9, 0.5))) if j else 0.0)
            out.append((z0 + dz * t + nz * off, a0 + (dx * t + nx * off) / turn, h0 * (1 - t) ** 2.4 + h1 * t ** 2.4))
    return out if closed else out + [tips[-1]]


def skin(name, body, outer, openings, thickness, mats, step=0.9, fine=0.45, tip=None):
    """The body's shell as one plate, thickness inward, cut to outer and with openings: loops of spots (z, angle, bend) as sawn and ripped give
    them (ripped ones as (loop, True)). A torn edge is bent out in a curl and has a rough broken face; mats: the outside's, and the inside's and the
    edges' material. Beyond the z tip the texture is laid round the closed end instead of along the body, where it would be pinched."""
    flat = Flat(body)
    loops = [o if isinstance(o, tuple) else (o, False) for o in (outer, *openings)]
    spots, links, polygons, info = [], [], [], []
    for number, (loop, torn_) in enumerate(loops):
        start, n = len(spots), len(loop)
        polygon = [flat.to(z, a) for z, a, _ in loop]
        turn = turning(polygon)
        spots += polygon
        links += [(start + i, start + (i + 1) % n) for i in range(n)]
        polygons.append(polygon)
        for i, (z, a, h) in enumerate(loop):
            t = polygon[(i + 1) % n] - polygon[i - 1]
            t = t.normalized() if t.length > 1e-6 else Vector((1, 0))
            # Into the opening (out of the plate, for the outer edge).
            into = Vector((-t.y, t.x)) * (1 if (turn > 0) == (number > 0) else -1)
            p = V(body.at(z, a))
            q = polygon[i] + into * 0.05
            e = V(body.at(flat.z(q.y), q.x / flat.ACROSS)) - p
            info.append((p, body.normal(z, a), e.normalized() if e.length > 1e-6 else Vector((0, 0, 0)), h, torn_))
    fixed = len(spots)
    every, torn_tree = kdtree.KDTree(fixed), kdtree.KDTree(max(1, sum(1 for i in info if i[4])))
    for i, k in enumerate(info):
        every.insert(k[0], i)
        if k[4]:
            torn_tree.insert(k[0], i)
    every.balance()
    torn_tree.balance()
    near = 1.9

    def torn_near(p):
        return torn_tree.find(p)[2] if any(k[4] for k in info) else 99.0

    total = flat.way[-1]
    for size, close in ((step, False), (fine, True)):
        rows = max(2, int(total / size))
        for j in range(1, rows):
            z = flat.z(total * j / rows)
            count = max(6, int(math.tau * max(0.5, body.station(z)[0]) * 0.93 / size))
            for i in range(count):
                a = -90 + (i + (j % 2) / 2 + 0.25) * 360 / count
                p = V(body.at(z, a))
                if (torn_near(p) < near) != close or every.find(p)[2] < 0.55 * size:
                    continue
                q = flat.to(z, a)
                if within(q, polygons[0]) and not any(within(q, o) for o in polygons[1:]):
                    spots.append(q)
    co, _, faces, origins, _, _ = geometry.delaunay_2d_cdt(spots, links, [], 0, 1e-6)
    place = {k: i for i, o in enumerate(origins) for k in o}
    # Into space, the two sides of the seam below and the nose's tip welded.
    weld, points, normals, uv, index = {}, [], [], [], []
    round_, between = [0.0], [body.z0 + (body.z1 - body.z0) * t for t in (0.11, 0.25, 0.39, 0.6, 0.77)]
    for a in range(1, 361):
        round_.append(round_[-1] + sum((body._raw(z, a - 90) - body._raw(z, a - 91)).length for z in between) / len(between))
    # Round the closed end the texture is laid true to area.
    cap, area = [0.0] * len(flat.zs), 0.0
    for i in range(len(flat.zs) - 2, -1, -1):
        sides = [body._raw(flat.zs[i], a) for a in range(0, 360, 20)]
        area += sum((sides[k] - sides[k - 1]).length for k in range(18)) * (flat.way[i + 1] - flat.way[i])
        cap[i] = math.sqrt(area / math.pi)
    round_tip = []
    for q in co:
        a, z = q.x / flat.ACROSS, flat.z(q.y)
        r = flat._between(flat.zs, cap, z)
        round_tip.append((r * math.cos(math.radians(a)), r * math.sin(math.radians(a))))
        p = V(body.at(z, a))
        n = body.normal(z, a)
        key = "tip" if z > body.z1 - 0.02 else tuple(round(c, 2) for c in p)
        if key not in weld:
            weld[key] = len(points)
            near_ = torn_tree.find(p) if any(k[4] for k in info) else None
            if near_ is not None and near_[2] < near + 0.4:
                _, _, e, h, _ = info[near_[1]]
                reach = 0.7 + 1.1 * abs(h)
                f = max(0.0, 1 - near_[2] / reach) ** 2
                p = p + n * (h * f) - e * (0.4 * abs(h) * f) + n * (0.10 * f * noise.noise(p * 0.9))
            points.append(p)
            normals.append(n)
        index.append(weld[key])
        k = min(359.999, max(0.0, a + 90))
        uv.append((round_[int(k)] + (round_[int(k) + 1] - round_[int(k)]) * (k - int(k)), q.y))
    triangles = []
    for f in faces:
        c = (co[f[0]] + co[f[1]] + co[f[2]]) / 3
        if not within(c, polygons[0]) or any(within(c, o) for o in polygons[1:]):
            continue
        t = [index[i] for i in f]
        if len(set(t)) < 3:
            continue
        a, b, c = (points[i] for i in t)
        flip = (b - a).cross(c - a).dot(normals[t[0]] + normals[t[1]] + normals[t[2]]) < 0
        laid = round_tip if tip is not None and flat.z(sum(co[i].y for i in f) / 3) > tip else uv
        triangles.append((t[::-1] if flip else t, [laid[i] for i in (f[::-1] if flip else f)]))
    true = [Vector() for _ in points]
    used = {}
    for t, _ in triangles:
        a, b, c = (points[i] for i in t)
        for i in t:
            true[i] += (b - a).cross(c - a)
        for i in range(3):
            pair = frozenset((t[i], t[(i + 1) % 3]))
            used[pair] = used.get(pair, 0) + 1
    inner = [p - (n.normalized() if n.length > 1e-9 else m) * thickness for p, n, m in zip(points, true, normals)]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    tile0, tile1 = mats[0]["tile"], mats[1]["tile"]
    seen = {i for t, _ in triangles for i in t}
    top = {i: bm.verts.new(B(points[i])) for i in seen}
    low = {i: bm.verts.new(B(inner[i])) for i in seen}
    for t, coords in triangles:
        for verts, tile, mat, order in ((top, tile0, 0, (0, 1, 2)), (low, tile1, 1, (2, 1, 0))):
            f = bm.faces.new([verts[t[i]] for i in order])
            f.smooth, f.material_index = True, mat
            for corner, i in zip(f.loops, order):
                corner[layer] = Vector((coords[i][0] / tile, -coords[i][1] / tile, 1.0))
    # The edges: a face in two strips, the broken ones rough.
    start = 0
    for loop, torn_ in loops:
        n = len(loop)
        ring = [index[place[start + i]] for i in range(n)]
        mid = {}
        for i, k in enumerate(ring):
            if k in seen and k not in mid:
                e = info[start + i][2]
                out = 0.08 + 0.16 * (0.5 + noise.noise(points[k] * 1.7)) if torn_ else 0.05
                mid[k] = bm.verts.new(B(points[k].lerp(inner[k], 0.42) + e * out))
                if torn_:
                    TORN.append(points[k].copy())
        for i, k in enumerate(ring):
            j = ring[(i + 1) % n]
            if k == j or used.get(frozenset((k, j)), 0) != 1:
                continue
            for a, b in ((top, mid), (mid, low)):
                f = bm.faces.new((a[k], a[j], b[j], b[k]))
                f.material_index, f.smooth = 1, True
                normal = (points[j] - points[k]).cross(inner[k] - points[k])
                if normal.dot(info[start + i][2]) < 0:
                    f.normal_flip()
        start += n
    bm.normal_update()
    ob = mesh_object(name, bm, mats[0])
    ob.data.materials.append(mats[1])
    print(f"{name}: {len(triangles)} triangles a side")
    return ob


# --- helpers over formkit -------------------------------------------------------------------------------------------------------------------

def ring(name, centre, major, minor, mat, axis="x", segments=14, sides=6):
    """A small ring round a game axis (or a direction)."""
    u, v, w = fk._frame({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}.get(axis, axis))
    c = V(centre)
    rows = [[tuple(c + (u * math.cos(t) + v * math.sin(t)) * (major + minor * math.cos(k)) + w * (minor * math.sin(k)))
             for t in (math.tau * i / segments for i in range(segments))]
            for k in (math.tau * j / sides for j in range(sides))]
    return fk._ring_solid(name, rows + rows[:1], mat, True, 0)


def grained(ob, along_, tile):
    """Lays the wood's grain along a direction: projected, it runs up a beam's sides and across a lying board."""
    w = V(along_).normalized()

    def rule(p, n):
        s = w.cross(V(n))
        return None if s.length < 0.5 else (V(p).dot(s.normalized()) / tile, V(p).dot(w) / tile)
    return own_uvs(ob, rule)


def lashing(add, name, centre, half, r, mat, turns=((-24, -0.18), (22, 0.06), (-10, 0.28))):
    """A few turns of rope round a post and what lies along it: flat loops of half (x, z) about centre, each tilted (degrees) and raised."""
    hx, hz = half
    corners = [(math.copysign(hx - 0.3 * (1 - abs(math.cos(t))), math.cos(t)) if abs(math.cos(t)) > 0.3 else hx * 1.35 * math.cos(t),
                math.copysign(hz - 0.3 * (1 - abs(math.sin(t))), math.sin(t)) if abs(math.sin(t)) > 0.3 else hz * 1.35 * math.sin(t))
               for t in (math.tau * (i + 0.5) / 12 for i in range(12))]
    for k, (tilt, up) in enumerate(turns):
        slope, h = math.tan(math.radians(tilt)), r * 0.3 * (k % 2)
        c = [V(centre) + Vector((x + math.copysign(h, x), up + z * slope, z + math.copysign(h, z))) for x, z in corners]
        rows = [[] for _ in range(4)]
        for i, p in enumerate(c):
            t = (c[(i + 1) % 12] - c[i - 1]).normalized()
            out = Vector((p.x - centre[0], 0, p.z - centre[2]))
            out = (out - t * out.dot(t)).normalized()
            side = t.cross(out)
            for j in range(4):
                a = math.tau * j / 4
                rows[j].append(tuple(p + out * (r * math.cos(a)) + side * (r * math.sin(a))))
        add(fk._ring_solid(f"{name}{k}", rows + rows[:1], mat, True, 0))


def peg(name, centre, radius, height, mat, chamfer=0.09):
    """A small upright cylinder with chamfered ends."""
    x, y, z = centre
    return revolve(name, (x, y - height / 2, z), (0, 1, 0),
                   [(0, radius - chamfer), (chamfer, radius), (height - chamfer, radius), (height, radius - chamfer)], mat, 10)


def projected(ob):
    """ob with its texture projected instead of running with its rows (a lid's rows run together in its middle)."""
    for corner in ob.data.attributes["uv_own"].data:
        corner.vector = (0, 0, 0)
    return ob


def lip(width, depth, sink=0.3):
    """A forged rim's section: a flat back and a chamfered front."""
    return [(-width / 2, -sink), (-width / 2, depth * 0.5), (-width * 0.27, depth), (width * 0.27, depth), (width / 2, depth * 0.5), (width / 2, -sink)]


def rim(name, spots, profile, mat, closed=True, edge=0.0):
    """A profile [(across, out)] carried along spots [(point, normal)], standing square on the surface everywhere."""
    n = len(spots)
    pts = [V(p) for p, _ in spots]
    rows = [[] for _ in profile]
    for i in range(n):
        a = pts[(i - 1) % n] if closed or i else pts[i]
        b = pts[(i + 1) % n] if closed or i < n - 1 else pts[i]
        t = (b - a).normalized()
        s = t.cross(V(spots[i][1])).normalized()
        out = s.cross(t).normalized()
        for r, (x, y) in zip(rows, profile):
            r.append(tuple(pts[i] + s * x + out * y))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, closed, edge)


def rounded(corners, radius, steps=5, step=1.0):
    """A closed outline with its corners rounded and its long sides divided."""
    pts = [Vector(c) for c in corners]
    out = []
    n = len(pts)
    for i, p in enumerate(pts):
        a, b = pts[i - 1], pts[(i + 1) % n]
        r = min(radius, (a - p).length * 0.48, (b - p).length * 0.48)
        s, e = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        for k in range(steps + 1):
            t = k / steps
            out.append(s.lerp(p, t).lerp(p.lerp(e, t), t))
    dense = []
    for i, p in enumerate(out):
        q = out[(i + 1) % len(out)]
        k = max(1, int((q - p).length / step))
        dense += [p.lerp(q, j / k) for j in range(k)]
    return [tuple(p) for p in dense]


def two_faced(ob, inner, thickness, edge=0.0):
    """Makes the surface ob a plate of thickness (inward), its inner face and its rims of the material inner."""
    ob.data.materials.append(inner)
    mod = ob.modifiers.new("solid", "SOLIDIFY")
    mod.thickness, mod.offset, mod.use_even_offset = thickness, -1.0, True
    mod.material_offset = mod.material_offset_rim = 1
    if edge:
        fk.bevel(ob, edge, 1, 50)
    return ob


def mend_uvs(ob):
    """Takes the own UVs off the faces they are squeezed or stretched on (the rims a thickness adds): those are projected."""
    me = ob.data
    own = me.attributes["uv_own"].data
    for f in me.polygons:
        uv = [own[i].vector for i in f.loop_indices]
        if min(q[2] for q in uv) <= 0.5:
            area = 0.0
        else:
            area = abs(sum(uv[i - 1][0] * uv[i][1] - uv[i][0] * uv[i - 1][1] for i in range(len(uv)))) / 2
        if area * ob.material_slots[f.material_index].material["tile"] ** 2 < 0.35 * f.area:
            for i in f.loop_indices:
                own[i].vector = (0, 0, 0)


def straighten(ob):
    """Gives the slivers a bevel turned over (their normals point away from their winding) their own flat normals: the export stops at them."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector.copy() for c in me.corner_normals]
    count = 0
    for t in me.loop_triangles:
        if t.area > 1e-9 and sum((normals[i] for i in t.loops), Vector()).dot(t.normal) <= 0.02:
            count += 1
            for i in t.loops:
                normals[i] = t.normal.copy()
    if count:
        me.normals_split_custom_set(normals)
        print(f"straightened {count} slivers")


def smooth(points, step=0.6):
    """A smooth curve through 2D or 3D points (Catmull-Rom), divided."""
    pts = [Vector(p) for p in points]
    n, out = len(pts), []
    for i in range(n - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
        k = max(1, int((p2 - p1).length / step))
        for j in range(k):
            t = j / k
            out.append(0.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    return [tuple(p) for p in out + [pts[-1]]]


def _hoop(centre, axis, r, width, n=12):
    """The rows of a flat band round an axis, for fk._ring_solid."""
    u, v, w = fk._frame(axis)
    rows = [[tuple(V(centre) + w * e + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * (r * k)) for i in range(n)]
            for e, k in ((-width / 2, 0.8), (-width / 2, 1), (width / 2, 1), (width / 2, 0.8))]
    return [rows + [rows[0]]]


def soft_roll(add, name, path, radius, ties, mat, cord, width=0.14):
    """A roll of hide along path, lumpy, drawn in where the cords go round it (ties, lengths along it)."""
    pts = [V(q) for q in smooth(path, 0.3)]
    along_ = [0.0]
    for a, b in zip(pts, pts[1:]):
        along_.append(along_[-1] + (b - a).length)
    rows = []
    for i, (q, t) in enumerate(zip(pts, along_)):
        u, v, w = fk._frame(tuple(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]))
        r = radius * (1 - 0.24 * max(0.0, 1 - min(abs(t - k) for k in ties) / 0.5)) * min(1.0, 0.72 + min(t, along_[-1] - t) * 1.2)
        rows.append([tuple(q + (u * math.cos(a) + v * math.sin(a)) * r *
                           (1 + 0.2 * noise.noise(Vector((t * 0.8, 1.6 * math.cos(a), 1.6 * math.sin(a) + radius * 9)))))
                     for a in (math.tau * k / 12 for k in range(12))])
    add(capped(name, rows, mat))
    for k in ties:
        i = max(1, min(range(len(pts)), key=lambda j: abs(along_[j] - k)))
        for d in (-0.6, 0.6):
            axis = (pts[i] - pts[i - 1]).normalized()
            add(fk._ring_solid(f"{name}_cord{k}{d}", *_hoop(tuple(pts[i] + axis * d * width), tuple(axis), radius * 0.89, width), cord, True, 0))


def patch(name, body, mats, z0, z1, y0, y1, side, lift=0.35, thickness=0.5, lean=0.13):
    """A plate riveted on a flank between the heights y0 and y1; returns it and its rivets' spots."""
    rows, n, k = [], 8, 6
    for j in range(k + 1):
        y = y0 + (y1 - y0) * j / k
        row = []
        for i in range(n + 1):
            z = z0 + (z1 - z0) * i / n + lean * (y - y0)
            row.append(body.at(z, flank(body, z, y, side), lift))
        rows.append(row)
    spots = [(rows[j][i], body.normal(z0 + (z1 - z0) * i / n, flank(body, z0, y0 + (y1 - y0) * j / k, side))) for j, i in
             ((0, 1), (0, 4), (0, 7), (k, 1), (k, 4), (k, 7), (3, 0), (3, n))]
    middle = V(rows[k // 2][n // 2])
    spots = [(tuple(V(p).lerp(middle, 0.10)), q) for p, q in spots]
    return two_faced(grid(name, rows, mats[0], outward=(0, 1, middle.z)), mats[1], thickness, 0.12), spots


def block(name, origin, axes, lo, hi, mat, edge=0.08):
    """A box from lo to hi in the frame axes (three directions) at origin."""
    o, (u, v, w) = V(origin), axes
    return hull(name, [tuple(o + u * a + v * b + w * c) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])], mat, edge)


def joint(name, m, add, body, cut, a, height, wide):
    """Where a hoop's two halves meet at the angle a: two ears standing on it (height its depth) and one thick bolt through them."""
    z = solve(body, cut, a)
    p, n = V(body.at(z, a)), V(body.normal(z, a)).normalized()
    t = V(body.at(solve(body, cut, a + 2), a + 2)) - p
    t = (t - n * t.dot(n)).normalized()
    s = t.cross(n).normalized()
    for k in (-1, 1):
        add(block(f"{name}_ear{k}", p + t * 0.36 * k, (t, s, n), (-0.24, -wide / 2, height - 0.35), (0.24, wide / 2, height + 1.05), m["iron"], 0.1))
    add(revolve(f"{name}_bolt", tuple(p + n * (height + 0.5) - t * 1.0), tuple(t),
                [(0.0, 0.36), (0.4, 0.36), (0.42, 0.2), (1.6, 0.2), (1.62, 0.36), (2.0, 0.36)], m["frame"], 6))


# --- the shell's openings --------------------------------------------------------------------------------------------------------------------

LOW = flank(POD, 3.0, SILL, 1)      # where the shell ends over the sills

# The tear over the engine, its tips (z, angle, how far each is bent out): from the left cheek over the crown to the right flank. It is as wide as
# the largest engine needs, whose top reaches out of it.
GASH = [(21.3, 13, 0.5), (22.1, 38, 1.7), (21.5, 70, 0.6), (21.2, 84, 1.3), (19.5, 121, 0.5), (18.9, 133, 1.0), (17.7, 161, 0.6), (15.8, 174, 0.7),
        (13.7, 168, 1.2), (13.3, 140, 0.4), (12.9, 124, 0.9), (13.0, 80, 0.4), (13.7, 59, 0.8), (17.3, 45, 0.5), (19.0, 21, 0.9), (20.1, 8, 0.2)]
# The louvres on the left flank (z), and the crack that runs on from the tear's lower end round the cheek.
LOUVRES = (11.45, 12.5, 13.55, 14.6)
CRACK = [(21.2, 2.5, 0.0), (22.3, -4, 0.0), (23.3, -17, 0.0), (22.5, 0, 0.0)]
# The passenger's window (z, angle, bend), torn too.
WINDOW = [(z, flank(POD, z, y, 1), h) for z, y, h in ((0.6, 6.9, 0.3), (1.6, 5.8, 0.5), (4.6, 5.4, 0.7), (5.7, 6.6, 0.3), (5.0, 7.9, 0.6), (2.0, 8.6, 0.4))]
# The slit to look out by, from above (x, z); the driver's doorway from the side (z, y); the passenger's hatch, its middle and half width and height.
SLIT = rounded([(-7.3, 8.4), (0, 8.7), (6.4, 8.4), (6.1, 9.6), (0, 10.55), (-7.0, 10.75)], 0.55, 4, 0.7)
DOORWAY = rounded([(1.0, 7.6), (0.75, 2.4), (0.95, -2.4), (5.95, -2.4), (6.05, 2.4), (5.9, 7.2)], 1.1, 5, 0.6)
HATCH = (3.2, 0.9, 2.35, 3.0)


def socket(k=1.0, n=40):
    """The hatch's outline k times as large: [(z, angle)]."""
    z, y, half, high = HATCH
    out = []
    for t in (math.tau * i / n for i in range(n)):
        c, s = (math.copysign(abs(f(t)) ** 0.8, f(t)) for f in (math.cos, math.sin))
        out.append((z + k * half * c, flank(POD, z + k * half * c, y + k * high * s, 1)))
    return out


# --- pieces of shell ------------------------------------------------------------------------------------------------------------------------

DOOR_PIN, DOOR_SWING = Vector((-10.25, 0, 6.6)), math.radians(12)     # the driver's door: its hinge, and how far it stands ajar
DOOR_BACK, DOOR_OUT = Vector((-math.sin(DOOR_SWING), 0, -math.cos(DOOR_SWING))), Vector((-math.cos(DOOR_SWING), 0, math.sin(DOOR_SWING)))


def door_at(u, v, w):
    """A point of the driver's door: u back from its hinge, v up, w out of its planks' inner face."""
    return tuple(DOOR_PIN + DOOR_BACK * u + DOOR_OUT * w + Vector((0.055 * (v - 1.0), v, 0)))


def on_flank(body, points, side):
    """[(z, angle)] of the points (z, y) on body's side (+-1)."""
    return [(z, flank(body, z, y, side)) for z, y in points]


def on_top(body, points):
    """[(z, angle)] of the points (z, x) on body's top."""
    return [(z, over(body, z, x)) for z, x in points]


def brim(body, height, z0, n=22):
    """The line round body's closed end at a height (a function of z), from its +x side at z0 to the other: [(z, angle)]."""
    lo, hi = z0, body.z1
    for _ in range(30):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if body.station(mid)[2] > height(mid) else (lo, mid)
    half = []
    for i in range(n + 1):
        z = z0 + (lo - z0) * (1 - (1 - i / n) ** 2.2)
        half.append((z, flank(body, z, height(z), 1)))
    return half + [(z, 180 - a) for z, a in half[-2::-1]]


def broken(body, corners, seed, step=0.45):
    """The outline of a piece broken off, through its corners [(z, angle, how far bent out)]: uneven edges, as often bulging as bitten."""
    rng, out = random.Random(seed), []
    for i, (z0, a0, h0) in enumerate(corners):
        z1, a1, h1 = corners[(i + 1) % len(corners)]
        turn = max(1.0, body.station((z0 + z1) / 2)[0]) * math.pi / 180
        dx, dz = (a1 - a0) * turn, z1 - z0
        length = math.hypot(dx, dz)
        bow, k = rng.uniform(-0.05, 0.06) * length, max(2, int(math.ceil(length / step)))
        for j in range(k):
            t = j / k
            off = bow * 4 * t * (1 - t) + (0.55 * noise.noise(Vector((i * 3.1 + seed, t * length * 0.55, 0.5))) * min(1.0, 5 * t * (1 - t)) if j else 0.0)
            out.append((z0 + dz * t - dx / length * off, a0 + (dx * t + dz / length * off) / turn, h0 * (1 - t) ** 2.4 + h1 * t ** 2.4))
    return out, True


def inset(body, outline, d):
    """A closed outline [(z, angle)] drawn in by d."""
    turn = [max(0.5, body.station(z)[0]) * math.pi / 180 for z, _ in outline]
    pts = [Vector((a * t, z)) for (z, a), t in zip(outline, turn)]
    left = 1 if turning(pts) > 0 else -1
    out = []
    for i, p in enumerate(pts):
        a, b = (p - pts[i - 1]).normalized(), (pts[(i + 1) % len(pts)] - p).normalized()
        n = Vector((-a.y - b.y, a.x + b.x)) * left
        n = n.normalized() * (d / max(0.5, n.length / 2)) if n.length > 1e-6 else Vector((0, 0))
        out.append((p.y + n.y, (p.x + n.x) / turn[i]))
    return out


def fitted(add, name, body, corners, m, openings=(), radius=0.8, thickness=0.4, every=3, mat="grey", step=1.2):
    """A plate cut to body, bound with a flat iron strip that is bolted down: corners and openings are outlines [(z, angle)]."""
    outline = rounded([(z, a * 0.12) for z, a in corners], radius, 3, 1.2)
    outline = [(z, a / 0.12) for z, a in outline]
    add(skin(name, body, sawn(body, outline, step), [sawn(body, o, 0.5) for o in openings], thickness, (m[mat], m["iron"]), step, 0.6))
    edge = along(body, inset(body, outline, 0.34))
    add(rim(name + "_edge", edge, lip(0.8, 0.17, 0.1), m["iron"]))
    add(bolts(name + "_bolts", lifted(edge[::every], 0.16), m["frame"], 0.2, 0.14))


def shard(add, name, body, tips, seed, m, thickness=0.42, inside="iron", step=0.9):
    """A piece broken off another shell lying on body, its corners [(z, angle, how far bent out)]."""
    add(skin(name, body, broken(body, tips, seed), (), thickness, (m["bone"], m[inside]), step, 0.5))


def strap(add, name, body, path, m, width=0.8, depth=0.2, mat="iron"):
    """A flat strap over body through [(z, angle, lift)], bolted at both ends."""
    spots = [(body.at(z, a, h), body.normal(z, a)) for z, a, h in path]
    add(rim(name, spots, lip(width, depth, 0.08), m[mat], closed=False))
    ends = [(V(spots[0][0]).lerp(V(spots[1][0]), 0.35), spots[0][1]), (V(spots[-1][0]).lerp(V(spots[-2][0]), 0.35), spots[-1][1])]
    add(bolts(name + "_bolts", [(tuple(p + V(n).normalized() * depth), n) for p, n in ends], m["frame"], 0.22, 0.17))


def cramp(add, name, body, spot, other, m, reach=0.42):
    """An iron staple over a joint: a straight bar and a foot at each end, on body at the two spots (z, angle)."""
    ends = [(V(body.at(z, a)), V(body.normal(z, a)).normalized()) for z, a in (spot, other)]
    n = (ends[0][1] + ends[1][1]).normalized()
    t = ends[1][0] - ends[0][0]
    long = (t - n * t.dot(n)).length / 2
    t = (t - n * t.dot(n)).normalized()
    s = t.cross(n).normalized()
    middle = (ends[0][0] + ends[1][0]) / 2
    add(block(name, middle + n * reach, (t, s, n), (-long - 0.42, -0.33, -0.13), (long + 0.42, 0.33, 0.15), m["frame"], 0.07))
    tops = [(middle - p).dot(n) + reach for p, _ in ends]
    for k, (p, _) in enumerate(ends):
        add(block(f"{name}_foot{k}", p, (t, s, n), (-0.34, -0.26, -0.5), (0.34, 0.26, tops[k]), m["frame"], 0.07))
    add(bolts(name + "_bolts", [(tuple(p + n * (top + 0.14)), tuple(n)) for (p, _), top in zip(ends, tops)], m["iron"], 0.24, 0.2))
