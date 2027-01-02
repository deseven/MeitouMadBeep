"""The Knot's measures, and the pipe work all of it is made of."""
import math

from mathutils import noise

from kits import rigkit as wk
from kits.rigkit import V, bent

# The frame's tubes are given by their middle lines. RAIL: the radius of the rails, the hoops, the bearers and the stays; THIN: of what stands between them.
RAIL, THIN = 0.55, 0.44
# The rails: how far from the middle and how high they run, where they bend in towards the nose and by how much to a unit, the cross tube at the tail, the
# bumper at their front ends.
WIDE, LOW, BEND, SLOPE, TAIL, BUMPER = 7.5, -2.45, 8.4, 0.258, -22.2, 21.8
CROWN, HOOP, LEAN, BENT = 13.2, 0.5, 0.088, 2.6            # the hoop's crown, its feet's z, how far it leans back to a unit, how far from its corners it bends
# The second hoop, as high as the first: its z, how high the tube between its legs runs that what the bay takes leans on. From hoop to hoop: how far out the ties
# over the boiler lie, how high the bearers under its ends run.
BACK, REST, TIE, BEAR = -11.9, 3.5, 6.2, 2.35
DASH, DASH_TOP, FACE, FACE_TOP = 12.6, 4.8, 20.2, 2.0      # the two hoops under the nose: their feet's z and their crowns
# The floors' tops, the riders' and the bay's; the riders' seats' points (Knot.cs), 2.5 under their feet.
FLOOR, BAY, BAY_Z = -2.0, -1.0, -12.0
SEAT_X, SEAT_Y, SEAT_Z = 3.5, FLOOR - 2.5, 3.2
# The boiler: its middle, its radius, half its straight wall, the x of its saddles and straps.
DRUM_Y, DRUM_Z, DRUM_R, DRUM_HALF, SADDLE = 7.8, -6.3, 4.5, 8.4, 7.05
FLUE, MOUTH = V((-4.5, 0, -3.6)), 16.4     # where the chimney stands on it, and the height of its mouth (Knot.cs)
END = 11.9                                 # how far out what stands before its ends lies
FIRE = (-6.0, -3.0), (-8.9, -2.5), -1.94   # the firebox: its sides, its back and front, its bottom
SHAFT, SIZE = V((0, -0.45, -9.0)), 0.8     # the steam engine: the middle of its shaft and its size (Knot.cs); its measures are steamkit.py's times that
LINE = -1.3                                # the z of the steam's pipes between the boiler and what stands on the hoop
# What the boiler lives on, at the riders' backs: the foot of the water's tank and of the coal's bunker, the tank's top, how far from the middle they begin and end.
STORE, TOP, INNER, OUTER = LOW + THIN + 0.05, 5.7, 0.08, WIDE - RAIL - 0.12
# What the bay takes: its riders' and its gunner's seats' z, their points as low over the grating as the front ones over theirs, and the gun's foot (Knot.cs).
# The foot is as low as the longest barrel lets it be (3.5 over it, 12.9 long): turned to any side and tilted down as far as it goes, by 20 degrees, that
# passes 0.2 over the manhole's handle and the ties between the hoops. It is so far back that the barrel ends 0.5 before the chimney's cage, and what hangs up
# to 3.6 under the foot of the game's own turrets stays clear of the gunner's head.
BENCH_Z, GUN = -13.5, V((0, 14.7, -17.8))
# The cab of armour plates in the vehicle's middle (y, z): the plate before the riders, the roof from the slot over it back to the hoop; how far out its sides
# stand by the doors and how much less to a unit ahead of them.
BREAST, ROOF, CAB, CAB_IN = ((4.95, 13.15), (8.0, 11.0)), ((9.75, 10.0), (12.4, -0.1)), 8.1, 0.2
# The wheels at rest, and the height the drive shafts leave the axles at (Knot.cs).
FRONT, REAR, AXLE_Y = (10.97, -4.78, 16.4), (10.38, -3.88, -17.2), -4.5
LAMP = V((6.4, 1.95, 20.9))                # the middle of the left lamp's glass (Knot.cs)
RUST = (0.74, 0.60, 0.49)                  # a pipe's end where it was welded, a share of its colour


def gauge(z):
    """How far from the middle the rails run at z."""
    return WIDE - max(0.0, z - BEND) * SLOPE


def hoop_z(y):
    return HOOP - (y - LOW) * LEAN


STAY = V((WIDE, 8.4, BACK)), V((WIDE, LOW + 0.1, TAIL + 0.6))               # the left stay's ends, on the second hoop and on the rail
STAY_R = {-1: 0.5, 1: 0.6}


def arch(z, lean=0.0):
    """The line of a hoop with its feet at z: up from the right rail, over the car, down to the left one."""
    over = z - (CROWN - LOW) * lean
    return [(-WIDE, LOW, z), (-WIDE, CROWN, over), (WIDE, CROWN, over), (WIDE, LOW, z)]


def shoulder(line, side):
    """Where a hoop's bend passes the tie on that side, and which way it runs there."""
    path = bent(line, BENT)
    a, b = next((a, b) for a, b in zip(path, path[1:]) if min(a.y, b.y) > CROWN - BENT and (a.x - side * TIE) * (b.x - side * TIE) <= 0)
    return a.lerp(b, (side * TIE - a.x) / (b.x - a.x)), b - a


def stay(z):
    """How high the stays are at z."""
    a, b = STAY
    return a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z)


# --- pipe work --------------------------------------------------------------------------------------------------------------------------------

def tube(x, m, points, r=RAIL, bends=1.6, mat=None, sides=10, tone=1.0, open_=(False, False), rust=RUST):
    """A length of pipe through points, bent at its corners: brown towards the ends that are welded, an open one with its wall and the dark in it."""
    path = bent(points, bends) if len(points) > 2 else [V(p) for p in points]
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + (b - a).length)
    stops = set(at)
    for a, b in zip(at, at[1:]):
        n = max(1, round((b - a) / 4.5))
        stops.update(a + (b - a) * i / n for i in range(1, n))
    stops.update(q for q in (r + 0.4, r + 1.7, at[-1] - r - 0.4, at[-1] - r - 1.7) if at[-1] > 6 and all(abs(q - p) > 0.3 for p in at))
    stops, line, tones, k, seed = sorted(stops), [], [], tone * wk._off(0.08), wk.RNG.uniform(0, 50)
    for q in stops:
        i = next(j for j in range(len(path) - 1) if q <= at[j + 1] + 1e-6)
        line.append(path[i].lerp(path[i + 1], (q - at[i]) / max(1e-6, at[i + 1] - at[i])))
        near = min([9.0] + [e for e, o in ((q, open_[0]), (at[-1] - q, open_[1])) if not o])
        hot = max(0.0, min(1.0, 1.25 - (near - r) / 1.5))
        tones.append(wk._mul(wk._mix(1.0, rust, hot), k * (1 + 0.16 * noise.noise(V((q / 5, seed, 0))))))
    rings, dirs = wk._sweep(line, [r] * len(line), sides)
    inner = lambda j, way, share: [p.lerp(line[j], 1 - share) + dirs[j] * way for p in rings[j]]
    if open_[0]:
        rings, tones = [inner(0, 1.1, 0.74), inner(0, 0.02, 0.78)] + rings, [0.25, 0.7] + [1.25] + tones[1:]
    if open_[1]:
        n = len(line) - 1
        rings, tones = rings + [[p.lerp(line[n], 0.22) - dirs[n] * 0.02 for p in rings[-1]], [p.lerp(line[n], 0.26) - dirs[n] * 1.1 for p in rings[-1]]], tones[:-1] + [1.25, 0.7, 0.25]
    x.loft(rings, mat or m["lead"], open_, tones=tones, caps_mat=(m["hole"], m["hole"]), caps_tone=(0.4, 0.4))
    return line


def weld(x, m, at, way, along, r, big, sides=10, mat=None):
    """The bead round the foot of a tube of radius r that leaves the middle line of another one, of radius big, at at towards way; along: the way that runs."""
    at, w, l = V(at), wk._dir(way), wk._dir(along)
    a = (l - w * l.dot(w)).normalized()
    b = w.cross(a)

    def foot(o, q):                                                          # how far up the tube a line on it, q from its middle, leaves the other one
        wp, op = w - l * w.dot(l), o - l * o.dot(l)
        k, h, c = wp.length_squared, q * wp.dot(op), q * q * op.length_squared - big * big
        return (-h + math.sqrt(max(0.0, h * h - k * c))) / k
    rings = [[], [], []]
    for i in range(sides):
        t = math.tau * i / sides
        o = a * math.cos(t) + b * math.sin(t)
        low, high, j = foot(o, r + 0.12), foot(o, r), wk.RNG.uniform(0.85, 1.15)
        rings[0].append(at + w * (low - 0.05) + o * (r + 0.12 * j))
        rings[1].append(at + w * (high + 0.09) + o * (r + 0.09 * j))
        rings[2].append(at + w * (high + 0.22 * j) + o * (r - 0.02))
    x.loft(rings, mat or m["flange"], (False, False), tones=[0.75, 1.2, 0.85])


def sleeve(x, m, at, axis, r, long=1.0):
    """A coupling screwed over the joint of two lengths."""
    x.turned(at, axis, [(-long, r * 0.98), (-long + 0.08, r + 0.2), (-long * 0.5, r + 0.24), (long * 0.5, r + 0.24), (long - 0.08, r + 0.2), (long, r * 0.98)], m["flange"], 10, (False, False), tones=[0.6, 1.2, 0.95, 1.0, 1.25, 0.7])


def collar(x, m, at, axis, r, wide=0.5, t=0.2, studs=6):
    """A thin pair of flanges, bolted."""
    at, big = V(at), r + wide
    x.turned(at, axis, [(-t, r * 0.97), (-t, big), (-0.05, big), (0.0, big * 0.93), (0.05, big), (t, big), (t, r * 0.97)], m["flange"], 12, (False, False), tones=[0.75, 1.35, 1.1, 0.35, 1.1, 1.4, 1.0])
    ex, ey, w = wk._axes(axis)
    for i in range(studs):
        a = math.tau * (i + 0.5) / studs
        for k in (-1, 1):
            x.rivet(at + (ex * math.cos(a) + ey * math.sin(a)) * (r + wide * 0.55) + w * k * t, w * k, m["raw"], 0.2, 1.25)


def clip(x, m, at, axis, r, mat=None):
    """A strap round a pipe."""
    x.turned(at, axis, [(-0.38, r * 0.98), (-0.36, r + 0.17), (0.36, r + 0.17), (0.38, r * 0.98)], mat or m["iron"], 10, (False, False), tones=[0.7, 1.25, 1.25, 0.7])


def gusset(x, m, a, b, c, t=0.24, mat=None):
    """A plate welded into the corner between two tubes, on its three points."""
    a, b, c = V(a), V(b), V(c)
    n = (b - a).cross(c - a).normalized() * t / 2
    x.loft([[p + n * k for p in (a, b, c)] for k in (-1, 1)], mat or m["iron"], side=[1.2, 1.3, 1.2], tones=[1.0, 1.0])


def flat(x, path, wide, t, mat, side=(1, 0, 0), caps=(True, True), tone=1.0):
    """Flat iron along a path that lies in the plane square to side, wide along that, t thick."""
    path, side = [V(p) for p in path], V(side)
    rings = []
    for i, p in enumerate(path):
        n = side.cross(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        rings.append([p + side * a * wide / 2 + n * b * t / 2 for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    x.loft(rings, mat, caps, points=[1.0, 1.15, 1.15, 1.0], shade=tone)
