"""The Firefly's measures, its barrel's and hood's outlines, and the small shapes all of it is made of."""
import math
import random

from common import formkit as fk
from common.blendkit import box, hull, project
from common.formkit import Body, pipe, revolve
from vehicles.firefly.look import gate, shade

GROUND_Y = -15.0
FLOOR = -8.0
PITCH = 12.0
HOOPS = tuple(38.0 - PITCH * i for i in range(7))
# The seams between the plates: under the doorways' sills and over their heads.
SILL_Y, SHOULDER_Y = -7.2, 7.8
# The rings: their axes, the plane their rotors turn in, the wall's inside and outside, the lip's roll (its middle's radius and height, its own
# radius), the lower edge.
RING_X, RING_Z, ROTOR_Y = 30.5, -4.0, 10.4
LINER_R, WALL_R = 14.8, 18.1
LIP_R, LIP_Y, LIP = 17.2, 14.1, 2.5
RING_FOOT = 4.6
# The blades' reach: the stock ones leave a hand's breadth to the wall, the long ones fill the ring.
BLADES, LONG_BLADES = 12.6, 14.3
# The beam: its middle's height.
BEAM_Y = 15.6
# The seats (MadBeep's Firefly.cs): the pilot, the pair behind the front doorways, the pair behind the rear ones.
PILOT = (0.0, FLOOR, 33.5)
FRONT_PAIR, REAR_PAIR = (3.3, 4.0), (3.4, -27.0)
# The feet: their x and z (Firefly.cs's Skids). The left battery's box: its middle and half its size (the battery's mount is on its floor).
FOOT_X, FEET = 13.5, (14.0, -22.0)
BOX, BOX_HALF = (12.25, -8.35, -4.0), (2.6, 1.95, 4.9)

# The barrel: z, half width, bottom, top, squareness.
HULL = Body([
    (50.4, 4.9, -8.5, 1.1, 2.0), (48.4, 7.2, -9.9, 2.9, 2.0), (45.0, 8.7, -10.6, 3.8, 2.1), (38.0, 10.5, -10.9, 8.8, 2.2),
    (32.0, 10.9, -11.0, 10.1, 2.3), (26.0, 10.9, -11.0, 10.6, 2.3), (14.0, 10.7, -11.0, 10.7, 2.3), (2.0, 10.4, -10.9, 10.7, 2.3),
    (-10.0, 10.0, -10.7, 10.7, 2.3), (-22.0, 9.2, -10.0, 10.5, 2.3), (-34.0, 6.9, -6.4, 9.8, 2.2), (-45.0, 4.2, -1.0, 8.4, 2.0),
    (-48.0, 3.6, 0.4, 7.7, 2.0)])
# The batteries' hood on its back: its foot is inside the barrel's roof.
HOOD = Body([
    (10.6, 4.4, 9.0, 17.2, 2.6), (9.0, 5.8, 7.5, 18.8, 2.6), (5.0, 6.9, 6.0, 20.2, 2.7), (-4.0, 7.2, 6.0, 20.6, 2.7), (-13.0, 6.9, 6.0, 20.2, 2.7),
    (-17.0, 5.8, 7.5, 18.8, 2.6), (-18.6, 4.4, 9.0, 17.2, 2.6)])

rng = random.Random(41)
V = fk.V


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def block(name, lo, hi, mat, ch=0.25):
    """A box with one flat chamfer round every edge."""
    ob = box(name, lo, hi, mat, 0)
    return fk.bevel(ob, ch, 1, 30) if ch else ob


def slab(name, points, mat, ch=0.2):
    """A convex lump over game points with one flat chamfer."""
    ob = hull(name, points, mat, 0)
    return fk.bevel(ob, ch, 1, 30) if ch else ob


def painted(ob, tone=(0.94, 1.05)):
    return shade(gate(ob, rng), rng.uniform(*tone))


def laid(ob, u, v):
    """Lays its material's picture on each face of ob from (u, v) on (shares of the picture), for a field that must not get the picture's edge."""
    fk.apply(ob)
    me = ob.data
    own = me.attributes.get("uv_own") or me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    for f in me.polygons:
        n = (-f.normal.x, f.normal.z, f.normal.y)
        at = [project((-c.x, c.z, c.y), n, me.materials[0]["tile"]) for c in (me.vertices[me.loops[i].vertex_index].co for i in f.loop_indices)]
        du, dv = u - min(a for a, _ in at), v - min(b for _, b in at)
        for i, (a, b) in zip(f.loop_indices, at):
            own.data[i].vector = (a + du, b + dv, 1.0)
    return ob


def angle(body, z, y, side):
    """The angle at which body's section at z is at height y, on the side of +x (1) or -x (-1)."""
    _, y0, y1, n, _ = body.station(z)
    t = max(-1.0, min(1.0, (y - (y0 + y1) / 2) / ((y1 - y0) / 2)))
    a = math.degrees(math.asin(math.copysign(abs(t) ** (n / 2), t)))
    return a if side > 0 else 180 - a


def half_width(body, z, y):
    w, y0, y1, n, _ = body.station(z)
    t = abs((y - (y0 + y1) / 2) / ((y1 - y0) / 2))
    return w * (1 - t ** n) ** (1 / n) if t < 1 else 0.0


def roof(z, x):
    """The barrel's height over the point x beside its middle."""
    w, y0, y1, n, _ = HULL.station(z)
    return (y0 + y1) / 2 + (y1 - y0) / 2 * (1 - (abs(x) / w) ** n) ** (1 / n)


def sill(z):
    """The lower seam's height: level under the doorways, rising with the tail's belly."""
    return max(SILL_Y, HULL.station(z)[1] + 3.0)


def shoulder(z):
    return min(SHOULDER_Y, HULL.station(z)[2] - 2.2)


def skin(body, z, a):
    """A frame on body's skin at z and angle a: at(s, u, v) goes s ahead, u round it (on the left side up, on the top to the right), v out of it."""
    p, n = V(body.at(z, a)), V(body.normal(z, a)).normalized()
    ahead = (V((0, 0, 1)) - n * n.z).normalized()
    round_ = ahead.cross(n)
    return lambda s, u, v: tuple(p + ahead * s + round_ * u + n * v)


def sign(name, m, add, at, half):
    """The yellow plate that warns of the current, on the plane at(across, up, out)."""
    add(slab(name, [at(a * half, b * half, v) for a in (-1, 1) for b in (-1, 1) for v in (0, 0.06)], m["label"], 0))
    for e in (-1, 1):
        add(slab(f"{name}_flash{e}", [at(e * a * half * 0.8, e * b * half * 0.8, v) for a, b in ((0.16, 1.0), (-0.52, -0.08), (0.1, 0.1)) for v in (-0.05, 0.13)], m["iron"], 0))


def cable(name, m, points, bend=0.9, r=0.3):
    return pipe(name, points, r, m["cable"], bend=bend, sides=6, steps=2)


def gland(name, m, at, out, r=0.5):
    """The brass nut a cable goes through a wall by."""
    return revolve(name, at, out, [(-0.15, r * 1.25), (0.2, r * 1.25), (0.25, r), (0.55, r * 0.9), (0.6, 0.3)], m["steel"], 8)
