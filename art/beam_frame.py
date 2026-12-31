"""What the Beam's body (build_beam.py) and what is fitted to it (beam_fits.py) share: its measures, the cut plate it is made of, and where things
are on it: the frames' edges, the lugs under their arms, the boiler's skin.

Units are the game's (10 to a metre; x across with +x the left, y up, z forward, the origin in the middle of the physics box). Seats, hubs, bearers,
the lamp and the runners stand here and in Beam.cs, as do the exhausts in build_beam.py and the guns' feet in beam_fits.py.
"""
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

import formkit as fk
from dieselkit import _off, flat

V = Vector

# --- the measures -------------------------------------------------------------------------------------------------------------------------------
GROUND, FLOOR = -16.5, -8.0
HUB = (47.0, 32.5, -4.0)                # the left rotor's hub (Beam.cs's BeamTwin)
RADIUS, RADIUS_LONG = 43.0, 45.5
PILOTS = ((-6.0, FLOOR, 18.0), (6.0, FLOOR, 18.0))
BENCH = ((-7.0, FLOOR, -9.5), (0.0, FLOOR, -9.5), (7.0, FLOOR, -9.5))
FRAMES = (6.0, -14.0)                   # the two frames' z
MID = sum(FRAMES) / 2
SKID_X = 20.2
# The boiler: half width, bottom, top, squareness; its hinder end, its seams with the stern and the fore course, where the end plate is bolted on.
W, Y0, Y1, SQ = 14.0, -12.2, 10.6, 2.6
STERN, SEAM, NOSE_Z, END = -31.0, -14.0, 24.0, 32.0
BODY = [(STERN, 12.6, -11.0, 9.8, SQ), (STERN + 7, W, Y0, Y1, SQ), (NOSE_Z, W, Y0, Y1, SQ)]
FORE = [(NOSE_Z, W, Y0, Y1, SQ), (END, W, Y0, Y1, SQ)]
SLIT = (3.8, 6.9)                       # the visor's windows, their foot and their head
LAMP = (-6.0, 14.6, 17.0)               # the searchlight's drum
# The frames: the saddle's edge (the engines stand in it) and the shoulders' (the gear pots do), where the arms end.
DIP, SHOULDER, TIP = 15.6, 18.6, 56.0
# The cradles (Beam.cs hangs the engines on them): the bearers' top, how far their inner edges are apart, where the longest engine ends (the flywheel
# stands there) and where the shaft begins that the shorter ones are bolted to.
BEARER, GAP, COUPLING, REACH = 18.4, 3.72, 30.0, 18.4
SHAFT_Y = BEARER + 1.3
DOORS = ((10.2, 21.2), (-9.8, 1.8))      # the two doors of a flank, z
SILL, LINTEL = -38.0, 40.0              # and their angles on the skin
BOOM, POST = 5.6, -49.0                 # the boom's plates, x; the rudder's post, z
LUGS = (28.6, 36.6)                     # the pylons' lugs under the frames' arms, x


def skin_x(y, g=0.0):
    """The boiler's half width at the height y, g over its skin."""
    m, h = (Y0 + Y1) / 2, (Y1 - Y0) / 2 + g
    q = min(1.0, abs((y - m) / h))
    return (W + g) * (1 - q ** SQ) ** (1 / SQ)


def smooth(points, r, steps=3):
    """A polyline with its inner corners rounded off by r (or a list with one a corner)."""
    out = [V(points[0])]
    for i in range(1, len(points) - 1):
        a, p, b = V(points[i - 1]), V(points[i]), V(points[i + 1])
        q = r[i - 1] if isinstance(r, (list, tuple)) else r
        q = min(q, (a - p).length * 0.48, (b - p).length * 0.48)
        if q < 0.05:
            out.append(p)
            continue
        s, e = p + (a - p).normalized() * q, p + (b - p).normalized() * q
        out += [s.lerp(p, t).lerp(p.lerp(e, t), t) for t in (k / steps for k in range(steps + 1))]
    return out + [V(points[-1])]


# --- cut plate ----------------------------------------------------------------------------------------------------------------------------------

def inside(p, loop):
    hit = False
    for a, b in zip(loop, loop[1:] + loop[:1]):
        if (a.y > p.y) != (b.y > p.y) and p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x:
            hit = not hit
    return hit


def web(x, m, put, outline, holes, t, broad, thick, faces=(-1, 1), mat=None, flange=None, step=6.0, sides=14):
    """A plate t to either side of its plane, cut to outline [(u, v)], big round holes [(u, v, radius)] in it with a cast ring round each on the sides
    faces, a flange all round, broad to either side of the plane and thick. put(u, v, w): the game point. The plate has points all over, so that dirt and
    shade can lie on it unevenly."""
    mat, flange = mat or m["soot"], flange or m["raw"]
    fine = []
    outline = [V(p) for p in outline]
    for a, b in zip(outline, outline[1:] + outline[:1]):
        n = max(1, round((b - a).length / step))
        fine += [a.lerp(b, k / n) for k in range(n)]
    outline = fine
    rings = [[V((u + r * math.cos(math.tau * k / sides), v + r * math.sin(math.tau * k / sides))) for k in range(sides)] for u, v, r in holes]
    points, edges = [], []
    for loop in [outline] + rings:
        n = len(points)
        points += loop
        edges += [(n + i, n + (i + 1) % len(loop)) for i in range(len(loop))]
    lo, hi = V((min(p.x for p in outline), min(p.y for p in outline))), V((max(p.x for p in outline), max(p.y for p in outline)))
    nu, nv = max(1, round((hi.x - lo.x) / 4.5)), max(1, round((hi.y - lo.y) / 3.6))
    for i in range(nu + 1):
        for j in range(nv + 1):
            p = V((lo.x + (hi.x - lo.x) * (i + 0.5 * (j % 2)) / nu, lo.y + (hi.y - lo.y) * j / nv))
            if inside(p, outline) and min((p - q).length for q in outline) > 1.5 and all((p - V((u, v))).length > r + 1.3 for u, v, r in holes):
                points.append(p)
    verts, _, tris, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-4)
    keep = []
    for tri in tris:
        c = sum((verts[i] for i in tri), V((0, 0))) / 3
        if inside(c, outline) and all((c - V((u, v))).length > r * 0.98 for u, v, r in holes):
            keep.append(tri)
    tone = [_off(0.10) * 1.75 for _ in verts]
    normal = (put(0, 0, 1) - put(0, 0, 0)).normalized()
    for s in (-1, 1):
        x.new()
        for tri in keep:
            x.face([put(verts[i].x, verts[i].y, s * t) for i in tri], mat, None, [tone[i] for i in tri], normal * s)
    for ring, (hu, hv, r) in zip(rings, holes):
        x.new()
        mid = put(hu, hv, 0)
        for k in range(sides):
            a, b = ring[k], ring[(k + 1) % sides]
            x.face([put(a.x, a.y, -t), put(b.x, b.y, -t), put(b.x, b.y, t), put(a.x, a.y, t)], flange, None, 0.95, mid - put((a.x + b.x) / 2, (a.y + b.y) / 2, 0))
        for s in faces:
            x.turned(put(hu, hv, s * t), normal * s, [(-0.05, r * 1.06 + 1.0), (0.46, r * 1.05 + 0.9), (0.66, r * 1.03 + 0.4), (0.3, r * 0.99)], flange, sides, (False, False),
                     up=(0, 1, 0), tones=[0.9, 1.2, 1.3, 0.85])
    n = len(outline)
    area = sum(outline[i].x * outline[(i + 1) % n].y - outline[(i + 1) % n].x * outline[i].y for i in range(n))
    way = 1 if area > 0 else -1
    strip = []
    for i, p in enumerate(outline):
        d0, d1 = (p - outline[i - 1]).normalized(), (outline[(i + 1) % n] - p).normalized()
        n0, n1 = V((d0.y, -d0.x)) * way, V((d1.y, -d1.x)) * way
        nn = (n0 + n1).normalized()
        nn = nn / max(0.55, nn.dot(n0))
        c = min(0.2, thick * 0.3)
        strip.append([put(p.x + nn.x * e, p.y + nn.y * e, w) for e, w in ((-0.06, -broad), (thick - c, -broad), (thick, c - broad), (thick, broad - c), (thick - c, broad), (-0.06, broad))])
    x.loft(strip + [strip[0]], flange, (False, False), side=[1.1, 1.3, 0.92, 1.3, 1.1, 0.72], tones=[_off(0.08) for _ in strip] + [1.0], shade=(1.02, 1.0, 0.98))
    return outline


# --- where things are ---------------------------------------------------------------------------------------------------------------------------

THICK = 0.5                              # half a frame's plate
HOLES = {1: ((18.7, 9.2, 3.5), (41.2, 12.9, 3.1)), -1: ((18.7, 9.2, 3.5), (30.0, 11.2, 3.5), (41.2, 12.9, 3.1))}


def outline():
    """The half of a frame on +x: along the saddle's edge, up the shoulder, out to the tip, back under the arm, down the leg and up its inner side over the boiler."""
    top = [(0, DIP), (28.6, DIP), (34.6, SHOULDER), (TIP, SHOULDER - 0.5)]
    low = [(TIP, 9.4), (37.0, 7.0), (25.0, 4.8), (22.6, -4.0), (23.4, -12.6)]
    inner = [(17.6, -12.6), (16.8, -4.6)] + [(skin_x(y, 0.9), y) for y in (-1.0, 2.0, 5.0, 7.2, 8.8, 9.9)] + [(4.0, Y1 + 0.85), (0, Y1 + 0.9)]
    half = smooth(top, [3, 3], 3) + smooth(low, [1, 10, 9, 5], 4) + smooth(inner, 1.6, 1)
    clean = []
    for p in half:
        if not clean or (V((p[0], p[1])) - clean[-1]).length > 0.3:
            clean.append(V((p[0], p[1])))
    left = [V((-p.x, p.y)) for p in clean[::-1] if p.x > 0.01]
    return [V((0, DIP))] + [p for p in clean if p.x > 0.01] + [V((0, Y1 + 0.9))] + left


def under(x):
    """The height of the arm's lower edge at x."""
    loop = [p for p in outline() if p.x > 0]
    best = 99.0
    for a, b in zip(loop, loop[1:]):
        if min(a.x, b.x) <= x <= max(a.x, b.x) and abs(b.x - a.x) > 1e-6:
            y = a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x)
            if y > 2:
                best = min(best, y)
    return best


def lug(x, z, side=1):
    """The lug under a frame's arm at x on side, z its middle: its foot in the flange, the way along the arm and the way up; the pin is PIN under the foot."""
    rise = side * (under(x + 1.5) - under(x - 1.5)) / 3
    return V((side * x, under(x) - 0.7, z)), V((1, rise, 0)).normalized(), V((-rise, 1, 0)).normalized()


PIN = 1.75


def angle_of(body, z, y, side):
    """The angle at which the skin has the height y at z, on side (1 the left)."""
    lo, hi = -89.0, 89.0
    for _ in range(24):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if body.at(z, mid)[1] < y else (lo, mid)
    return lo if side > 0 else 180 - lo


def on_skin(body, z, y, side, lift):
    return body.at(z, angle_of(body, z, y, side), lift)


def mirrored(parts):
    """The parts' mirror image across x = 0."""
    parts = flat(parts)
    bpy.context.view_layer.update()
    for ob in parts:
        ob.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)) @ ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)
        ob.data.flip_normals()
    return parts
