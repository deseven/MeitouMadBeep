"""The Well's measures and materials, and the pipe work all of it is made of."""
import math

from kits import rigkit as wk
from kits.rigkit import reseed

V = wk.V
UP, LEFT, AHEAD = V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))


# --- as Well.cs has them
GROUND = -11.2
TREE = 10.5                                    # the upright line's z
HUB = V((0, 18, TREE))
TAIL = V((2.5, 12.4, -38.0))                   # its paddles pass under the main blades' tips, the long ones' too, which reach 48
SEAT = V((0, -6.0, 16.0))
FEET = [V((11.5, GROUND, 21)), V((-11.5, GROUND, 21)), V((0, GROUND, -15.75))]       # a third of the weight on each, round the centre of mass at z 8.75
SHAFT, SIZE = V((0, -4.15, 5.0)), 0.6           # the steam engine: the middle of its crankshaft, in line with the gears under the column, and its size; its
                                               # cylinders lie to the left and its flywheel is behind (on_engine); its measures are steamkit.py's times that
BALL, BALL_R = V((0, 8.2, -5.6)), 4.9          # the boiler; its firebox stands under its middle
FLARE_TOP = V((0, 11.2, -15.4))

KEEL, R = 1.6, 1.05                            # the lying pipe's middle where it is straight, its radius (the legs' too)
T = 1.3                                        # the column's radius
CROSS = -13.6                                  # the fitting the hind leg and the flare stand on
LOG, LOG_X, LOG_R = -6.75, 3.9, 0.46           # the two pipes under it that carry the rest, from the water's tank past the fire to the condenser
FIRE_R, FIRE_TOP, GRATE, PAN = 3.35, -0.1, -5.15, -5.98      # the firebox: its radius, its lid's top, its grate and the underside of its ash pan
FINS, YOKE = (-16.6, -28.2), -22.0             # from where to where the lower pipes have fins, beside the tail; the yoke that holds them there
DOOR = math.radians(20)                        # how far behind the right side its door looks
FEED = V((-2.45, -2.6, 1.0))                   # the screw that takes it its coal: where it comes out of the bunker
BIN, RIM = ((-1.77, -6.1), (1.0, 6.7)), 0.3    # the bunker beside the engine: its sides, its back and front, and its rim's height
WATER, WATER_R, WATER_HALF = V((0, -5.95, 16.9)), 1.8, 5.6      # the water's tank under the seat

m = {}                                         # its materials: main fills it in
NECK = V((0, KEEL, TREE))


def chance(seed, past):
    """The kit's chance (reseed), past numbers after its start: a part that begins with its own has the same wear whatever is built before it."""
    reseed(seed)
    wk.RNG.getrandbits(32 * past)


# --- pipe work --------------------------------------------------------------------------------------------------------------------------------

def along(path, share):
    """The point at a share of a path's length, and the way there."""
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + (b - a).length)
    q = share * at[-1]
    i = next((j for j in range(len(path) - 1) if q <= at[j + 1] + 1e-6), len(path) - 2)
    return path[i].lerp(path[i + 1], (q - at[i]) / max(1e-6, at[i + 1] - at[i])), (path[i + 1] - path[i]).normalized()


def run(x, path, r, sides=12, ends=(False, False), mat=None, tones=None):
    """A pipe along a path given point by point; r: its radius at both ends (one number, or two)."""
    path = [V(p) for p in path]
    r0, r1 = r if isinstance(r, (list, tuple)) else (r, r)
    n = len(path) - 1
    rings, _ = wk._sweep(path, [r0 + (r1 - r0) * i / n for i in range(n + 1)], sides)
    x.loft(rings, mat or m["lead"], ends, tones=tones or [wk._off(0.08) for _ in rings])


def collar(x, at, axis, r, wide=0.55, t=0.2, studs=6, sides=12, blind=False, tone=1.0, mat=None):
    """The bolted pair of flanges as thin pipe has them: two plates with the joint's dark line between them, a nut at each stud."""
    at, big = V(at), r + wide
    prof = [(-t, r * 0.97), (-t, big), (-0.05, big), (0.0, big * 0.93), (0.05, big), (t, big), (t, r * 0.6 if blind else r * 0.97)]
    x.turned(at, axis, prof, mat or m["flange"], sides, (False, blind), tones=[0.75, 1.35, 1.1, 0.35, 1.1, 1.4, 1.0], shade=tone * wk._off(0.08))
    ex, ey, w = wk._axes(axis)
    for i in range(studs):
        a = math.tau * (i + 0.5) / studs
        p = (ex * math.cos(a) + ey * math.sin(a)) * (r + wide * 0.52)
        for k in (-1, 1):
            x.rivet(at + p + w * k * t, w * k, m["raw"], 0.21, 1.3)
    x.oil.append((at, r * 1.5))


def mouth(x, at, axis, r, mat=None, deep=0.8):
    """The open end at at of run's pipe with eight sides, looking along axis: its thin wall and the dark in it. Inside the pipe the wall goes back past the
    dark: without that the kit takes the hollow for the solid and turns it all inside out."""
    wall = [(-deep - 0.1, r * 0.88), (-0.06, r * 0.88), (-0.05, r), (0, r), (0, r * 0.8), (-deep, r * 0.78)]
    x.turned(V(at), axis, wall, mat or m["lead"], 8, (False, True), start=math.pi / 8, tones=[1.0, 1.0, 1.0, 1.35, 0.6, 0.25], caps_mat=(None, m["hole"]), caps_tone=(1, 0.4))


def handwheel_(x, at, axis, big, n=14):
    """The kit's valve wheel with a rounder rim: at its hub, looking along axis."""
    at, (ex, ey, w) = V(at), wk._axes(axis)
    t, dish = 0.15 + big * 0.062, 0.3
    rings = []
    for i in range(n):
        a = math.tau * i / n
        o = ex * math.cos(a) + ey * math.sin(a)
        rings.append([at + w * dish + o * (big + t * p) + w * t * q for p, q in ((-0.95, -0.4), (0, -1.0), (0.95, -0.4), (0.95, 0.4), (0, 1.0), (-0.95, 0.4))])
    x.loft(rings + [rings[0]], m["accent"], (False, False), points=[0.8, 0.8, 1.05, 1.3, 1.25, 0.95], tones=[wk._off(0.12) for _ in range(n)] + [1.0])
    for i in range(4):
        a = 0.5 + math.pi / 2 * i
        o, side = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        x.loft([[c + side * p * k + w * q * t * 0.65 for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, k in ((at, t * 1.25), (at + w * dish + o * big * 0.97, t * 0.85))], m["accent"], (False, False), side=[0.7, 1.0, 1.25, 1.0])
    x.turned(at - w * 0.12, w, [(0, t * 2.2), (0.3 + t, t * 2.0), (0.55 + t, t * 1.1)], m["raw"], 6, (False, True), tones=[0.8, 1.1, 1.2])


def cord(x, points, r=0.2, closed=False, mat=None):
    """A rope through game points."""
    pts = [V(p) for p in points]
    rings, _ = wk._sweep(pts + [pts[0], pts[1]] if closed else pts, [r] * (len(pts) + 2 * closed), 5)
    if closed:
        rings = [rings[-2], *rings[1:-2], rings[-2]]
    x.loft(rings, mat or m["rope"], (not closed, not closed), tones=[0.74 * wk._off(0.12) for _ in rings])


def keel(z):
    """The middle of the lying pipe at z: straight as far as the hind leg, then up to the small rotor."""
    return V((0, KEEL + (TAIL.y - KEEL) * (max(0.0, -12.0 - z) / (-12.0 - TAIL.z)) ** 1.9, z))


def uphill(z):
    return (keel(z - 0.1) - keel(z + 0.1)).normalized()


def on_engine(x, y, z):
    """A point of steamkit's engine as it lies here."""
    return SHAFT + V((z, y, -x)) * SIZE


def onto(p, d, lift=0.0, c=BALL, r=BALL_R, axis=None):
    """Where the line from p along d meets the ball, or another round thing with its middle at c (axis: a drum that lies that way), lift over its wall."""
    q, w = V(p) - c, V(d)
    if axis is not None:
        q, w = q - axis * q.dot(axis), w - axis * w.dot(axis)
    k, b = w.length_squared, q.dot(w)
    return V(p) - V(d) * ((b + math.sqrt(b * b - k * (q.length_squared - (r + lift) ** 2))) / k)


def fitted(x, outline, d, wide=0.42, every=1, c=BALL, r=BALL_R, axis=None):
    """The iron round a duct's end on a round wall (as onto has it), cut to it and riveted on. outline(g): the duct's outline grown by g; d: its way to the wall."""
    ring = lambda g, lift: [onto(p, d, lift, c, r, axis) for p in outline(g)]
    x.loft([ring(0.0, 0.16), ring(wide, 0.16), ring(wide + 0.06, 0.1), ring(wide + 0.06, -0.06)], m["iron"], (False, False), tones=[1.0, 1.3, 1.1, 0.7])
    for p in ring(wide * 0.6, 0.15)[::every]:
        o = p - c
        x.rivet(p, o - axis * o.dot(axis) if axis is not None else o, m["raw"], 0.17, 1.2)


def circle(at, d, r, n=12):
    """The outline of a pipe through at along d, for fitted."""
    ex, ey, _ = wk._axes(d)
    return lambda g: [V(at) + (ex * math.cos(math.tau * i / n) + ey * math.sin(math.tau * i / n)) * (r + g) for i in range(n)]


def strap(x, path, wide, t, side, mat=None, tone=1.0):
    """Flat iron bent along a path that lies in the plane square to side, wide along that, t thick."""
    path, side, rings = [V(p) for p in path], V(side), []
    for i, p in enumerate(path):
        u, v = ((b - a).normalized() for a, b in ((path[max(i - 1, 0)], path[max(i, 1)]), (path[min(i, len(path) - 2)], path[min(i + 1, len(path) - 1)])))
        n = side.cross(u + v).normalized() / max(0.5, math.cos(u.angle(v, 0.0) / 2))
        rings.append([p + side * a * wide / 2 + n * b * t / 2 for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    x.loft(rings, mat or m["frame"], points=[0.95, 1.2, 1.2, 0.95], shade=tone)


def clip(x, at, axis, r, long=0.36, mat=None, sides=9):
    """A clamp's ring round a pipe."""
    x.turned(at, axis, [(-long, r * 0.99), (-long + 0.02, r + 0.17), (long - 0.02, r + 0.17), (long, r * 0.99)], mat or m["frame"], sides, (False, False), tones=[0.7, 1.05, 1.05, 0.7])
