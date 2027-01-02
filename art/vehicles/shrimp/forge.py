"""What the Shrimp's scripts share (build.py, its body and rotors; fits.py, what is fitted to it): its places, the lines of its back,
the materials, the small forged things and the finish.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward, the origin in the middle of the physics box, 24 by 18 by 60); the ground
is at GROUND. HUB, TAIL_HUB, the seats, the lamp and the exhausts are the ones of Vehicles/Shrimp.cs: change them together.
"""
import math

from mathutils import Vector

from common import formkit as fk
from common.blendkit import bake_vertex_ao, export_tiled, join, tiled_material
from kits import lacedkit as wk
from kits.lacedkit import SIZES, UP, Shape, V, materials

GROUND, FLOOR = -15.0, -8.0
HUB, RADIUS, LONG_RADIUS = (0.0, 22.5, -4.0), 67.0, 73.0
TAIL_HUB, TAIL_RADIUS = (4.7, 13.6, -88.0), 10.0
PILOTS = ((-6.0, FLOOR, 12.5), (6.0, FLOOR, 12.5))
BENCH = ((-7.0, FLOOR, -9.5), (0.0, FLOOR, -9.5), (7.0, FLOOR, -9.5))
LAMP = (-13.6, -1.4, 23.6)
EXHAUST = ((7.3, 13.4, 5.2), (7.6, 16.0, 3.9), (8.7, 17.6, 1.2), (9.9, 18.2, -2.6))       # a bank's pipe up over the crest, on the left; its last point is its mouth

# The back's stations from the visor to the tail's end: the z and y of its feet, of its crown, and half its width. Their planes fan out like a shrimp's rings.
VISOR = [(17.5, 7.8, 29.9, 9.8, 13.8), (14.5, 7.8, 24.0, 12.8, 13.9)]
BACK = [
    (9.6, 7.7, 15.8, 15.2, 13.8),
    (4.2, 7.5, 8.6, 16.4, 13.6),
    (-0.6, 7.3, 1.8, 17.0, 13.4),
    (-5.0, 6.9, -4.6, 17.1, 13.1),
    (-9.9, 5.9, -12.6, 16.6, 12.6),
    (-15.4, 4.0, -21.2, 15.1, 11.8),
    (-21.8, 1.8, -29.5, 12.8, 10.6),
    (-28.8, 0.3, -37.3, 10.4, 9.2),
    (-36.3, -0.4, -44.5, 8.4, 7.8),
    (-43.9, -0.3, -51.3, 7.0, 6.5),
    (-51.4, 0.5, -57.7, 6.3, 5.4),
    (-58.7, 1.7, -63.7, 6.2, 4.4),
    (-65.7, 3.2, -69.3, 6.9, 3.6),
    (-72.3, 5.1, -74.5, 8.3, 2.9),
    (-78.4, 7.4, -79.4, 10.2, 2.3),
    (-83.7, 10.0, -83.7, 12.4, 1.8),
]
MID, LAST = 3, len(BACK) - 1          # the station under the mast, from which the belts look both ways; the last one
RIM, LID = 8.8, 6.2                   # where the shoulders end at the engine's gap, and half its lid's width (x)
SQUARE = 0.72
PALE = (1, 4, 7, 10, 13)              # every third belt is lacquered pale: the workshop's mark, and what keeps the far flank from going black
RUNNER = 13.9
LEGS = {"front": ((13.1, 6.4, 4.4), (RUNNER, -13.2, 12.0)), "rear": ((12.7, 5.2, -9.6), (RUNNER, -13.2, -20.0))}


def palette():
    """The materials: the black set, and the bone one of which the pale belts' lacquer is taken. The iron is dark and brownish, darker than it should look:
    in the game's sun and dust it comes out a good deal lighter, and only then do the pale belts stand out from it."""
    m, bone = materials("black"), materials("bone", tag="Bone")
    m["lame"]["tint"] = (0.38, 0.366, 0.342)
    m["paint"]["tint"] = (0.35, 0.335, 0.31)
    m["frame"]["tint"] = (0.35, 0.33, 0.30)
    m["iron"]["tint"] = (0.42, 0.40, 0.365)
    m["deck"]["tint"] = (0.39, 0.37, 0.335)
    m["other"]["tint"] = (0.68, 0.65, 0.60)
    m["edge"]["tint"] = (0.66, 0.645, 0.62)
    m["raw"]["tint"] = (0.48, 0.465, 0.44)
    m["wood"]["tint"] = (0.50, 0.475, 0.43)
    bone["paint"]["tint"] = (0.565, 0.53, 0.53)
    m["tie"] = tiled_material("Lace", "rope.png", 4, own=True, rough=0.95, tint=(0.70, 0.78, 0.91))          # pale hemp, not the kit's dark leather
    return m, bone


def arch(station, a0=0.0, a1=1.0, n=12, grow=0.0):
    """A line over the back at a station, from the left foot (a 0) over the crown to the right foot (a 1)."""
    zf, yf, zc, yc, w = station
    out = []
    for k in range(n + 1):
        a = math.pi * (a0 + (a1 - a0) * k / n)
        c, q = math.cos(a), max(0.0, math.sin(a))
        t = q ** SQUARE
        out.append(V(((w + grow) * math.copysign(abs(c) ** SQUARE, c), yf + (yc + grow - yf) * t, zf + (zc - zf) * t)))
    return out


def cut(station, x):
    """The share of the way over the back (arch's a) at which it is x wide."""
    return math.acos(min(1.0, (x / station[4]) ** (1 / SQUARE))) / math.pi


def surface(station, x, grow=0.0):
    """The point of the back at a station that lies x across."""
    zf, yf, zc, yc, w = station
    c = min(1.0, abs(x) / (w + grow)) ** (1 / SQUARE)
    t = math.sqrt(1 - c * c) ** SQUARE
    return V((x, yf + (yc + grow - yf) * t, zf + (zc - zf) * t))


def shrink(i):
    """How much thinner a belt of the tail is than the ones over the cabin."""
    return 1.0 if i < MID else 1 - 0.5 * (i - MID) / (LAST - MID)


def between(p, q, t):
    return tuple(a + (b - a) * t for a, b in zip(p, q))


def seams(i):
    """Of the seam at a station: which way its upper belt lies (1 ahead of it, -1 behind) and the outward directions along it."""
    ahead = i > MID
    lines = [arch(q) for q in BACK[max(0, i - 1):i + 2]]
    return (1 if ahead else -1), wk._facing(lines)[min(i, 1)]


def leg(key, y, out=0.0):
    """The point of a leg (on the left) at a height."""
    (x0, y0, z0), (x1, y1, z1) = LEGS[key]
    t = (y0 - y) / (y0 - y1)
    return (x0 + (x1 - x0) * t + out, y, z0 + (z1 - z0) * t)


def round_front(w, z0, z1, y, n=12):
    """The plan of the front from the right (-x) round to the left at height y: w half its width, z0 where it leaves the flanks, z1 its middle."""
    return [V((-p.x, y, p.z)) for p in arch((z0, y, z1, y, w), n=n)]


def outward(line):
    ns = [(b - a).cross(UP).normalized() for a, b in zip(line, line[1:])]
    return [ns[0]] + [(a + b).normalized() for a, b in zip(ns, ns[1:])] + [ns[-1]]


# --- small forged things --------------------------------------------------------------------------------------------------------------------

def bent(name, m, points, size="M", across=(1, 0, 0), mat="frame", flat=(True, True), high=1.0):
    """The kit's forged bar bent along a line of points; across: the direction of its broad side; flat: which ends are beaten flat; high: its thickness
    as a share of the kit's."""
    k, mat, side = SIZES.get(size, size), wk._mat(m, mat), V(across).normalized()
    pts = [V(p) for p in points]
    rows = []
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - p).normalized() + (p - pts[max(i - 1, 0)]).normalized()).normalized()
        rows.append((p, t, 1.0, high))
    for end, on in ((0, flat[0]), (-1, flat[1])):
        if on:
            p, t = rows[end][0], rows[end][1] * (1 if end == 0 else -1)
            new = [(p, rows[end][1], 0.72, 0.42 * high), (p + t * (0.3 * k), rows[end][1], 1.16, 0.52 * high), (p + t * (1.15 * k), rows[end][1], 1.0, high)]
            rows[end:end + 1 or None] = new if end == 0 else new[::-1]
    s = Shape(name)
    s.new(wk._rng.uniform(0.9, 1.08))
    rings, run, e = [], 0.0, 0.02 * k
    for i, (p, t, wide, tall) in enumerate(rows):
        run += (p - rows[i - 1][0]).length if i else 0
        a = (side - t * side.dot(t)).normalized()
        b = t.cross(a)
        ring = s.add([p + a * (x + wk._rng.uniform(-e, e)) + b * (y + wk._rng.uniform(-e, e)) for x, y in wk._oval(k, wide, tall)])
        for j, q in enumerate(ring):
            s.uv[q] = (run, 0.6 * k * abs(j - 3))
        rings.append(ring)
    shades = [wk._rng.uniform(0.86, 1.12) for _ in range(6)]
    for a, b in zip(rings, rings[1:]):
        s.loft(a, b, mat, shades)
    s.cap(s.add([s.v[i] for i in rings[0]]), mat, back=True)
    s.cap(s.add([s.v[i] for i in rings[-1]]), mat)
    return [s.build()]


def slab(s, at, right, up, w, h, thick, mat, edge=None, bevel=0.18, back=False):
    """A forged plate standing on a surface: at the middle of its back, w along right, h along up, its four corners cut and its rim bevelled."""
    right, up = right.normalized(), up.normalized()
    out, c = right.cross(up), min(0.28 * w, 0.28 * h, 0.7)
    s.new(wk._rng.uniform(0.88, 1.1))
    pts = [(w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2), (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c), (-w / 2 + c, -h / 2)]
    ring = lambda k, o, d: s.add([at + right * (u - math.copysign(k, u)) + up * (v - math.copysign(k, v)) + out * o for u, v in pts], d, 0.3)  # noqa: E731
    a, b, c_ = ring(0.0, -0.05, 0.7), ring(0.0, thick - bevel, 0.95), ring(bevel, thick, 1.0)
    s.loft(a, b, mat, 0.95)
    s.loft(b, c_, edge or mat, [wk._rng.uniform(1.0, 1.35) for _ in pts])
    s.cap(c_, mat)
    if back:
        s.cap(a, mat, 0.8, back=True)
    return out


def rod(s, a, b, r, mat, n=8, ends=True, shade=1.0):
    """A round bar from a to b."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    x = d.cross(UP if abs(d.y) < 0.9 else Vector((0, 0, 1))).normalized()
    y, length = d.cross(x), (b - a).length
    rings = []
    for p, w in ((a, 0.0), (b, length)):
        ring = s.add([p + (x * math.cos(q) + y * math.sin(q)) * r for q in (math.tau * i / n for i in range(n))])
        for i, k in enumerate(ring):
            s.uv[k] = (w, r * i * 0.8)
        rings.append(ring)
    s.loft(*rings, mat, shade)
    if ends:
        s.cap(rings[0], mat, shade, back=True)
        s.cap(rings[1], mat, shade)
    return d, x, y


def lace(s, m, at, out, step, size=1.0, up=UP, mat="tie"):
    """Two crossed cords over the free edge of a belt, down (away from up) onto the next one, which lies step behind it."""
    side = up.cross(out).normalized()
    for k in (-1, 1):
        x = side * (k * 0.75 * size)
        pts = [at - x + up * (1.5 * size) - out * 0.22 * size, at - x * 0.2 + up * 0.1 + out * (0.1 * (k > 0)), at + x * 0.3 - up * 0.7 + out * (0.1 * (k > 0) - 0.1), at + x - up * (2.1 * size) - out * step]
        wk._band(s, m, pts, [out] * 4, side, 0.5 * size, 0.2, m[mat], stitch=False, deep=0.1)


def boards(name, m, a, b, c, d, n, mat="paint", heights=(0.24, 0.76), size=1.0, odd=None, swell=0.0):
    """The laced boards: n of them side by side in the four-sided field a b c d (game points; a to b its foot, d to c its head, seen from outside from left
    to right), a leather board behind, every joint tied with crossed cords at heights (shares of its own). odd {index: material}."""
    a, b, c, d = map(V, (a, b, c, d))
    out = ((b - a) + (c - d)).cross((d - a) + (c - b)).normalized()
    s = Shape(name)
    s.new()
    back = [[a, b], [d, c]]
    lo, hi = s.add([p + (q - p) * 0.05 + out * 0.02 for p, q in zip(back[0], back[1])], 0.8), s.add([q - (q - p) * 0.05 + out * 0.02 for p, q in zip(back[0], back[1])], 0.8)
    s.face((lo[0], lo[1], hi[1], hi[0]), m["board"])
    lo, hi = s.add([p + (q - p) * 0.05 - out * 0.12 for p, q in zip(back[0], back[1])], 0.8), s.add([q - (q - p) * 0.05 - out * 0.12 for p, q in zip(back[0], back[1])], 0.8)
    s.face((lo[1], lo[0], hi[0], hi[1]), m["board"])
    put = []
    for i in range(n):
        p, q = a.lerp(b, (i + 0.5) / n), d.lerp(c, (i + 0.5) / n)
        u = (q - p).normalized()
        x = ((b - a) / n + (c - d) / n) / 2
        pitch = x.length
        x = (x - u * x.dot(u)).normalized()
        h = (q - p).length * wk._rng.uniform(0.97, 1.02)
        o = out * (0.12 + 0.10 * (i % 2) + swell * math.sin(math.pi * (i + 0.5) / n))
        wk._slat(s, m, (p + q) / 2 + o, x, u, pitch * 0.97, h, wk._mat(m, (odd or {}).get(i, mat)), whole=True, bend=0.05, dent=0.8)
        put.append((p + o, q + o))
    for (p0, q0), (p1, q1) in zip(put, put[1:]):
        for v in heights:
            at = (p0.lerp(q0, v) + p1.lerp(q1, v)) / 2
            u = ((q0 - p0) + (q1 - p1)).normalized()
            x = (p1 - p0)
            x = (x - u * x.dot(u)).normalized()
            wk._cross(s, at + out * (wk.THICK + 0.08), x, u, out, m["tie"], size)
    return [s.build()]


def set_off(parts, mat, by=0.08):
    """The faces of a material moved outward by that much: the kit lays a belt's leather in one plane with the next belt's underside, and a vent's dark back
    in one with its bars, which flickers."""
    for me in (ob.data for ob in parts):
        around = {}
        for p in me.polygons:
            if me.materials[p.material_index] == mat:
                for i in p.vertices:
                    around.setdefault(i, []).append(p.normal.copy())
        for i, normals in around.items():
            n = sum(normals, Vector()).normalized()
            me.vertices[i].co += n * (by * len(normals) / sum(n.dot(k) for k in normals))
    return parts


def finish(name, parts, path, prefix, low=GROUND, high=-4.0):
    """The kit's finish with a softer shadow in its corners and sand on what looks up: the kit's own makes a dark vehicle's far side black."""
    ob = join(name, parts, angle=30, weighted=False)
    bake_vertex_ao(ob)
    me = ob.data
    baked = me.color_attributes.get("ao")          # none when zcheck.py runs the script
    ao = [c.color[0] for c in baked.data] if baked else [1.0] * len(me.loops)
    if baked:
        me.color_attributes.remove(baked)
    deep, own = me.color_attributes.new("ao", "FLOAT_COLOR", "CORNER"), [d.value for d in me.attributes["dirt"].data]
    normals = [c.vector for c in me.corner_normals]
    for loop, c, v, n in zip(me.loops, deep.data, ao, normals):
        k = (0.46 + 0.54 * v) * (own[loop.vertex_index] or 1.0) * (1 + 0.16 * max(0.0, n.z) ** 2)
        x = (k - 0.6) / 0.4       # export_tiled makes 0.6 + 0.4 x of it
        c.color = (x, x, x, 1.0)
    pale = [k.name for k in me.materials if k.get("pale")]
    skins = [k.name for k in me.materials if k.name.startswith(("Paint", "Other", "Lame", "Deck", "Accent", "Edge")) and k.name not in pale]
    rust = fk.stain(fk.grime(low, high, 0.84, 0.18, 9.0), (), 0.03, 8.0, (0.80, 0.63, 0.50), only=skins)
    brown = {(-v.co.x, v.co.z, v.co.y): d.value for v, d in zip(me.vertices, me.attributes["rust"].data)}

    def wear(p, material):
        k = brown.get(p, 0.0) if material in skins or material in pale else 0.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = min(1.0, k + 0.22 * (1 - t))
        return tuple(c * (1 + (d - 1) * k) for c, d in zip(rust(p, material), (0.76, 0.735, 0.70) if material in pale else (0.70, 0.58, 0.49)))
    return export_tiled(ob, prefix, path, wear)
