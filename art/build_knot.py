"""Builds the Knot in Blender (headless) and writes the game meshes: the drillers' small car, a light open buggy for two with a boiler behind the seats. The
drillers have no angle iron, they have old pipe, so its frame is welded of that: two rails along the floor, a hoop behind the seats and a second one behind the
boiler, tubes from one to the other over it and under its ends, two stays from the second hoop down to the tail, a low hoop in front under a short nose of
sheet. The boiler is a pale pressure vessel that lies across between the hoops, wider than the frame, over its firebox on the right and the open steam engine in the
middle (build_steam.py's meshes, placed by Knot.cs). Behind the seats' backs its water is in a flat tank on the right and its coal in an open bunker on the left,
and a pail of coal stands ready by the fire's door. A small bay lies over the rear axle. Beside the body: what the bay takes (a bench, a tool chest, a gun's stand)
and the armour.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_knot.py -- <textures dir> <out dir> [--quick] [--picture <png>] [--icons <dir>]

Made with the drillers' kit (rigkit.py). --quick bakes with few samples.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, the origin in the middle of the physics box).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import noise  # noqa: E402
from blendkit import PICTURE, join, picture, reset, suspension_frame, write_tiled_materials  # noqa: E402
from build_poses import wheel  # noqa: E402
import rigkit as wk  # noqa: E402
from rigkit import *  # noqa: E402,F403

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT, SAMPLES = ARGS[1], 12 if "--quick" in ARGS else 48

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

def bent(points, bends, steps=4):
    """A path through points whose inner corners are arcs of a circle; bends: how far from the corner each begins."""
    pts = [V(p) for p in points]
    path = [pts[0]]
    for a, p, b, t in zip(pts, pts[1:], pts[2:], bends if isinstance(bends, (list, tuple)) else [bends] * (len(pts) - 2)):
        u, v = (a - p).normalized(), (b - p).normalized()
        w = math.sin(u.angle(v) / 2)
        for i in range(steps + 1):
            k = i / steps
            f = ((1 - k) ** 2, 2 * k * (1 - k) * w, k * k)
            path.append(((p + u * t) * f[0] + p * f[1] + (p + v * t) * f[2]) / sum(f))
    return path + [pts[-1]]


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


# --- the frame --------------------------------------------------------------------------------------------------------------------------------

def frame(m):
    x, up, ahead = Mould("frame"), V((0, 1, 0)), V((0, 0, 1))
    # What the drillers had: most of it one worn grey pipe, the hoop at the nose from a painted one, the left stay darker and thicker, the right rail and
    # the second hoop brown.
    grey, brown, dark, painted = m["lead"], m["flange"], m["iron"], m["blue"]
    lean = V((0, 1, -LEAN)).normalized()
    # The hoop, two bent lengths with a coupling where they meet, and the second one behind the boiler.
    front, back = arch(HOOP, LEAN), arch(BACK)
    tube(x, m, front, RAIL, BENT, sides=12)
    sleeve(x, m, (2.2, CROWN, hoop_z(CROWN)), "+x", RAIL)
    tube(x, m, back, RAIL, BENT, brown, 12, 1.3)
    for s in (-1, 1):
        rear = TAIL - (1.5 if s < 0 else 0.8)                                 # the right one was a bit too long
        tube(x, m, [(s * WIDE, LOW, rear), (s * WIDE, LOW, BEND), (s * gauge(BUMPER), LOW, BUMPER)], RAIL, 1.6, brown if s < 0 else grey, tone=1.3 if s < 0 else 1.0, open_=(True, False))
        weld(x, m, (s * WIDE, LOW, HOOP), lean, ahead, RAIL, RAIL)
        weld(x, m, (s * WIDE, LOW, BACK), up, ahead, RAIL, RAIL)
        # from hoop to hoop: over the boiler, and under its ends the bearers it rests on
        (a, p), (b, q) = shoulder(front, s), shoulder(back, s)
        for a, b, r, ways in ((a, b, THIN, (p, q)), (V((s * WIDE, BEAR, hoop_z(BEAR))), V((s * WIDE, BEAR, BACK)), RAIL, (lean, up))):
            tube(x, m, [a, b], r)
            weld(x, m, a, b - a, ways[0], r, RAIL)
            weld(x, m, b, a - b, ways[1], r, RAIL)
        # the stay from the second hoop down to the tail
        a, b = (V((s * p.x, p.y, p.z)) for p in STAY)
        d, r = (b - a).normalized(), STAY_R[s]
        tube(x, m, [a, b], r, mat=dark if s > 0 else grey, tone=1.3 if s > 0 else 1.0)
        weld(x, m, a, d, up, r, RAIL)
        weld(x, m, b, -d, ahead, r, RAIL)
        # plates in the corners that work
        gusset(x, m, (s * WIDE, LOW + 0.5, HOOP - 0.4), (s * WIDE, LOW + 0.5, HOOP - 2.6), (s * WIDE, LOW + 2.8, HOOP - 0.7))
        gusset(x, m, b - d * 3.8, (s * WIDE, LOW + 0.4, b.z + 3.6), b + V((0, 0.2, 0.6)))
        gusset(x, m, a + d * 2.2, a - up * 2.7, a - ahead * 0.2)
    collar(x, m, STAY[0].lerp(STAY[1], 0.55), STAY[1] - STAY[0], STAY_R[1])
    sleeve(x, m, (-WIDE, LOW, -8.4), ahead, RAIL)
    sleeve(x, m, (WIDE, LOW, 3.4), ahead, RAIL)
    # Across: under the hoop, between the two gratings, under the dash, for the front spring, under the second hoop, at the tail; the rest for the bay.
    for z, y, r in ((HOOP, LOW, THIN), (BEND + 0.1, LOW, THIN), (DASH, LOW, THIN), (FRONT[2], LOW + 0.55, 0.5), (BACK, LOW, THIN), (TAIL, LOW, 0.5), (BACK, REST, THIN)):
        half = gauge(z)
        tube(x, m, [(-half, y, z), (half, y, z)], r)
        for s in (-1, 1):
            weld(x, m, (s * half, y, z), (-s, 0, 0), up if y == REST else (-s * SLOPE, 0, 1) if z > BEND + 1 else ahead, r, RAIL)
    # In front: the hoop before the riders' feet, the one at the nose, two tubes between them under the sheet, the bumper.
    for z, top, bend, mat in ((DASH, DASH_TOP, 1.9, grey), (FACE, FACE_TOP, 1.5, painted)):
        half, back = gauge(z), 0.0 if z == DASH else 0.8
        tube(x, m, [(-half, LOW, z), (-half, top, z - back), (half, top, z - back), (half, LOW, z)], 0.48, bend, mat)
        for s in (-1, 1):
            weld(x, m, (s * half, LOW, z), V((0, top - LOW, -back)), (-s * SLOPE, 0, 1), 0.48, RAIL)
    for s in (-1, 1):
        a, b = skin(0.0, 0.0, 4 * s), skin(1.0, 0.0, 4 * s)
        tube(x, m, [a, b], 0.4)
        weld(x, m, a, b - a, (1, -s, 0), 0.4, 0.48)
        weld(x, m, b, a - b, (1, -s, 0), 0.4, 0.48)
    tube(x, m, [(-7.1, LOW + 0.05, BUMPER), (7.9, LOW + 0.05, BUMPER)], 0.62, open_=(True, True), sides=12)
    for s in (-1, 1):
        weld(x, m, (s * gauge(BUMPER), LOW, BUMPER), (s * SLOPE, 0, -1), (1, 0, 0), RAIL, 0.62)
    # At the riders' hips a tube from the hoop forward and down to the rail.
    for s in (-1, 1):
        a, b = V((s * WIDE, 2.8, hoop_z(2.8))), V((s * WIDE, LOW, 7.9))
        path = tube(x, m, [a, (s * WIDE, 2.35, 5.3), b], 0.42, 1.3)
        weld(x, m, a, path[1] - a, lean, 0.42, RAIL)
        weld(x, m, b, path[-2] - b, ahead, 0.42, RAIL)
    return [x.done()]


# --- what it carries --------------------------------------------------------------------------------------------------------------------------

def shell(z, way=1):
    """How high the boiler's wall is at z, on its upper side or (way -1) on its lower one."""
    return DRUM_Y + way * math.sqrt(DRUM_R ** 2 - (z - DRUM_Z) ** 2)


def collar_on(at, q, lift, n=14):
    """A circle of radius q round the upright through at, laid on the boiler's upper wall and lifted off it: where something that stands there is fitted to it."""
    ways = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]
    return [V((at.x + a * q, shell(at.z + b * q) + lift, at.z + b * q)) for a, b in ways]


def boiler(m):
    """The boiler: the vessel in a saddle on each bearer, strapped down to it; its hand holes' lids, a patch over a hole, its manhole and the safety valve, which a
    weight on a lever keeps shut. The manhole's lid is low and the valve stands ahead of the middle: the guns pass over them."""
    r, mid = DRUM_R, V((0, DRUM_Y, DRUM_Z))
    parts = vessel("vessel", m, mid + V((DRUM_HALF, 0, 0)), mid - V((DRUM_HALF, 0, 0)), r, hoops=0, saddles=0, hatch=None, runs=3, band=True, sides=20)
    x = Mould("saddles")
    for s in (-1, 1):
        c, low = mid + V((s * SADDLE, 0, 0)), BEAR + RAIL + 0.1
        arc = [c + V((0, -r * math.cos(q), r * math.sin(q))) for q in (1.1, 0.75, 0.4, 0.0, -0.4, -0.75, -1.1)]
        base = [V((c.x, low, DRUM_Z + k * r * 0.72)) for k in (-1, 1)]
        x.loft([[p + V((w, 0, 0)) for p in arc + base] for w in (-0.55, 0.55)], m["frame"], side=[0.9] * 6 + [1.25, 0.8, 1.25])
        x.box(Frame((s * (WIDE - 0.2), low - 0.2, DRUM_Z), "+y", "+z"), 1.9, 7.2, 0.3, m["iron"], 0.06, tone=1.05)
        wk._hoop(x, m, mid, V((1, 0, 0)), s * SADDLE, r, 20, m["iron"], 0.5, 0.26)
        for k in (-1, 1):                                                     # the strap's ends on the saddle, the saddle's on the bearer
            q = c + V((0, -r * math.cos(1.25), k * r * math.sin(1.25)))
            o = (q - c).normalized()
            x.box(Frame(q + o * 0.1, o, "+x"), 1.5, 1.9, 0.62, m["iron"], 0.12, tone=1.05)
            x.bolt(q + o * 0.7, o, m["raw"], 0.36, 0.24)
            clip(x, m, (s * WIDE, BEAR, DRUM_Z + k * 4.2), "+z", RAIL)
        # a hand hole's lid in the middle of its end
        end = V((s * (DRUM_HALF + r * 0.6), DRUM_Y, DRUM_Z))
        x.turned(end, (s, 0, 0), [(-0.1, 1.75), (0.14, 1.75), (0.2, 1.4), (0.42, 1.35), (0.5, 1.1)], m["flange"], 12, (False, True), tones=[0.7, 1.0, 0.8, 1.2, 1.3])
        for i in range(5):
            q = math.tau * (i + 0.3) / 5
            x.rivet(end + V((s * 0.14, math.cos(q) * 1.57, math.sin(q) * 1.57)), (s, 0, 0), m["raw"], 0.2, 1.2)
        x.oil.append((tuple(end - V((0, 1.2, 0))), 3.6))
    # the patch: a bent plate bolted over a hole
    u0, u1, a0, a1 = 1.4, 5.2, 0.5, 1.3
    ring = lambda u, e: [mid + V((u, (r + e) * math.cos(q), (r + e) * math.sin(q))) for q in (a0 + (a1 - a0) * i / 4 for i in range(5))]
    x.loft([ring(u0, 0.0) + ring(u0, 0.2)[::-1], ring(u1, 0.0) + ring(u1, 0.2)[::-1]], m["lead"], shade=0.95, points=[0.7] * 5 + [1.2] * 5)
    for u in (u0 + 0.5, u1 - 0.5):
        for q in (a0 + 0.12, a1 - 0.12):
            o = V((0, math.cos(q), math.sin(q)))
            x.rivet(mid + V((u, 0, 0)) + o * (r + 0.19), o, m["raw"], 0.32, 1.1)
    wk._manhole(x, m, Frame((1.9, DRUM_Y + r * 0.97, DRUM_Z), "+y", "+x"), 1.35, -0.2)
    # the safety valve on its stub
    p = V((-1.65, 12.32, -5.0))
    level = lambda y, q: [V((p.x + q * math.cos(math.tau * i / 12), p.y + y, p.z + q * math.sin(math.tau * i / 12))) for i in range(12)]
    x.loft([collar_on(p, 0.8, -0.05, 12), collar_on(p, 0.8, 0.12, 12), collar_on(p, 0.5, 0.15, 12), level(0.02, 0.48), level(0.03, 0.7), level(0.2, 0.7), level(0.24, 0.4), level(0.44, 0.4), level(0.48, 0.54), level(0.68, 0.54), level(0.75, 0.2), level(0.96, 0.16)],
           m["flange"], (False, True), tones=[0.7, 1.1, 0.85, 0.9, 0.9, 1.2, 0.8, 0.85, 1.1, 1.3, 1.0, 1.2])
    x.bar(p + V((0.6, 0.12, 0)), p + V((0.6, 1.12, 0)), 0.2, 0.34, m["iron"], "+x")
    x.bar(p + V((0.8, 1.0, 0)), p + V((-2.0, 1.04, 0)), 0.17, 0.28, m["raw"])
    x.turned(p + V((-1.75, 1.03, 0)), "+x", [(-0.4, 0.4), (-0.32, 0.5), (0.32, 0.5), (0.4, 0.4)], m["iron"], 10, tones=[1.2, 1.0, 1.0, 1.2])
    return parts + [x.done()]


def firebox(m):
    """The fire under the boiler's right half: a box of plate up to its belly, irons round its edges riveted to both, in its outer side the door. The chimney stands
    on the boiler over it, the drillers' cage on its mouth to catch the sparks, strapped to the tie over the boiler."""
    x, iron, wall, dark = Mould("firebox"), m["iron"], m["flange"], m["burnt"]
    (x0, x1), (z0, z1), low = FIRE
    zs = [z0 + (z1 - z0) * i / 8 for i in range(9)]
    x.loft([[V((x0, low, z)), V((x1, low, z)), V((x1, shell(z, -1) + 0.2, z)), V((x0, shell(z, -1) + 0.2, z))] for z in zs], wall, points=[1.25, 1.25, 0.9, 0.9])
    for u, way in ((x0, -1), (x1, 1)):
        for z, ahead in ((z0, -1), (z1, 1)):
            wk._angle(x, (u + way * 0.1, low, z + ahead * 0.1), (u + way * 0.1, shell(z, -1) + 0.1, z + ahead * 0.1), V((way, 0, 0)), V((0, 0, ahead)), 0.75, 0.12, iron)
        # the iron along the boiler's belly
        flat(x, [V((u + way * 0.24, shell(z, -1) - 0.02, z)) for z in [z0 - 0.1] + zs[1:-1] + [z1 + 0.1]], 0.5, 0.22, iron, tone=1.1)
    for z in (z0 + 0.45, z0 + 2.4, z1 - 1.9, z1 - 0.45):
        for y in (low + 0.35,) if z0 + 1 < z < z1 - 1 else (low + 0.5, low + 2.4, low + 4.3):
            x.rivet((x0 - 0.1, y, z), "-x", m["raw"], 0.22, 1.2)
    wk._angle(x, (x0 - 0.1, low - 0.02, z0), (x0 - 0.1, low - 0.02, z1), V((-1, 0, 0)), V((0, -1, 0)), 0.7, 0.12, iron)
    # the door on its two hinges, three slots for the air in it
    f = Frame((x0, -0.1, -6.2), "-x")
    x.rect(f, 3.3, 2.5, [(-0.05, 0.0), (0.16, 0.0), (0.2, -0.1)], iron, 0.3, 1, tones=[0.8, 1.15, 0.8])
    x.rect(f, 2.8, 2.0, [(0.16, 0.0), (0.4, 0.0), (0.46, -0.12)], dark, 0.25, 1, tones=[0.35, 0.62, 0.7])
    for v in (-0.62, 0.62):
        x.bar(f.p(-1.75, v, 0.5), f.p(0.7, v, 0.5), 0.42, 0.14, iron, f.out, tones=[1.1, 1.2])
        x.turned(f.p(-1.75, v - 0.3, 0.42), "+y", [(0, 0.2), (0.6, 0.2)], m["raw"], 7)
    for u in (-0.55, 0.0, 0.55):
        x.box(f, 0.24, 0.66, 0.03, m["hole"], 0.0, z=0.45, u=u, tone=0.35)
    x.bar(f.p(0.95, 0.0, 0.5), f.p(1.85, 0.0, 0.5), 0.3, 0.16, m["raw"], f.out, tones=[1.1, 1.2])
    x.turned(f.p(1.15, 0.0, 0.5), f.out, [(0, 0.13), (0.5, 0.13), (0.55, 0.2), (0.75, 0.2)], m["raw"], 7)
    # the chimney: its foot fitted to the boiler's shoulder, two lengths of pipe
    level = lambda q, y: [V((p.x, y, p.z)) for p in collar_on(FLUE, q, 0)]
    x.loft([collar_on(FLUE, 1.5, -0.05), collar_on(FLUE, 1.5, 0.16), collar_on(FLUE, 1.0, 0.2)], m["paint"], (False, False), tones=[0.6, 0.95, 0.7])
    x.loft([collar_on(FLUE, 1.03, 0.1), level(0.98, 12.4), level(0.82, 12.7)], wall, (False, False), tones=[0.85, 0.95, 1.1])
    for q in collar_on(FLUE, 1.27, 0.16)[::2]:
        x.rivet(q, q - V((q.x, DRUM_Y, DRUM_Z)), m["raw"], 0.22, 1.2)
    r, c = 0.8, V((FLUE.x, MOUTH, FLUE.z))
    x.turned((c.x, 12.0, c.z), "+y", [(0, r), (1.4, r), (2.7, r), (MOUTH - 12.0, r), (MOUTH - 12.0, r * 0.8), (MOUTH - 13.4, r * 0.8)], dark, 12, (False, True), tones=[0.72, 0.72, 0.6, 0.36, 0.3, 0.12], caps_mat=(None, m["hole"]), caps_tone=(1, 0.2))
    sleeve(x, m, (c.x, 14.2, c.z), "+y", r, 0.7)
    for i in range(6):                                                        # the cage
        a = math.tau * (i + 0.5) / 6
        o, t = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
        x.loft([[c + o * q + V((0, y, 0)) + t * u * w + o * v * w for u, v in ((-1.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-1.2, 0.7))] for q, y, w in ((0.92, -0.75, 0.17), (1.28, 0.35, 0.17), (1.28, 1.05, 0.17), (0.62, 2.2, 0.15))], dark, tones=[0.55, 0.42, 0.42, 0.55])
    for y, q in ((-0.6, 0.8), (0.75, 1.26), (2.1, 0.55)):
        x.turned(c + V((0, y, 0)), "+y", [(-0.16, q), (-0.16, q + 0.22), (0.16, q + 0.22), (0.16, q), (-0.16, q)], dark, 12, (False, False), tones=[0.3, 0.55, 0.6, 0.35, 0.3])
    x.soot.append((tuple(c + V((0, 1.5, 0))), 5.0))
    x.soot.append(((x0, 2.6, -5.6), 3.4))
    # the strap that holds it to the tie
    y = shoulder(arch(BACK), -1)[0].y
    clip(x, m, (c.x, y, c.z), "+y", r)
    clip(x, m, (-TIE, y, c.z), "+z", THIN)
    x.bar((c.x - r * 0.8, y, c.z), (-TIE + 0.4, y, c.z), 0.9, 0.26, iron, tones=[1.1, 1.1])
    return [x.done()]


def steam(m):
    """The steam's two pipes. The boiler's, in a wrap of canvas, from its top down before it and back to the engine's chest; the valve in it is over the seats'
    backs, where the driver reaches it. The used steam's, from the engine across behind the tanks, up by the hoop's leg and into the chimney's foot."""
    x, mid = Mould("steam"), V((0, DRUM_Y, DRUM_Z))
    n = V((0, math.cos(0.5), math.sin(0.5)))
    top, chest = mid + n * DRUM_R, SHAFT + V((0, 2.4, 7.4)) * SIZE
    r, stop, low = 0.45, V((0, 9.6, LINE)), chest.y + 1.25
    x.turned(top, n, [(-0.12, 1.05), (0.16, 1.05), (0.2, 0.66), (0.42, 0.62)], m["flange"], 12, (False, True), tones=[0.7, 1.15, 0.85, 1.1])
    path = [top + n * 0.3, top + n * 1.15, (0, top.y + 0.75, LINE), stop + V((0, 0.8, 0))], [stop - V((0, 0.8, 0)), (0, low, LINE), (0, low, chest.z), chest + V((0, 0.2, 0))]
    for points in path:
        x.pipe(points, r, m["lagging"], 10, 0.95, 3, tones=[1.0, 1.0])
    for q, w in (((0, 7.6, LINE), "+y"), ((0, 5.6, LINE), "+y"), ((0, 3.6, LINE), "+y"), ((0, low, (LINE + chest.z) / 2), "+z")):
        x.turned(q, w, [(-0.13, r), (-0.12, r + 0.05), (0.12, r + 0.05), (0.13, r)], m["iron"], 10, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    x.turned(chest, "+y", [(0.0, 0.72), (0.22, 0.72), (0.25, 0.5), (0.5, 0.48)], m["flange"], 10, (False, True), tones=[0.8, 1.2, 0.9, 1.0])
    x.turned(stop, "+y", [(-0.92, 0.5), (-0.92, 0.78), (-0.72, 0.78), (-0.7, 0.42), (-0.38, 0.6), (0.38, 0.6), (0.7, 0.42), (0.72, 0.78), (0.92, 0.78), (0.92, 0.5)], m["lead"], 10, tones=[0.7, 1.15, 1.0, 0.75, 1.0, 1.0, 0.75, 1.0, 1.15, 0.7])
    x.turned(stop, "+z", [(0.3, 0.44), (0.72, 0.42), (0.74, 0.62), (0.92, 0.62), (0.98, 0.22), (1.7, 0.16)], m["lead"], 8, tones=[0.7, 0.85, 1.1, 1.25, 1.0, 1.1])
    wk._handwheel(x, m, stop + V((0, 0, 1.35)), "+z", 1.08, 0.15, 0.2)
    # the used steam's
    port, r, back, side = SHAFT + V((0, 0.6, 9.3)) * SIZE, 0.34, -0.95, -5.9
    x.turned(port, "+z", [(0.0, 0.72), (0.2, 0.72), (0.23, 0.42), (0.4, 0.4)], m["flange"], 10, (False, True), tones=[0.8, 1.2, 0.9, 1.0])
    foot, corner = V((FLUE.x, 11.8, FLUE.z)), V((side, 11.8, LINE))
    d = (corner - foot).normalized()
    tube(x, m, [port + V((0, 0, 0.1)), (0, port.y, back), (side, port.y, back), (side, 1.6, LINE), corner, foot + d * 0.6], r, [0.5, 0.8, 0.8, 0.8, 0.8], m["flange"], 8, 0.9, rust=(0.9, 0.86, 0.8))
    x.turned(foot + d * 0.95, d, [(-0.2, r + 0.3), (0.12, r + 0.3), (0.16, r - 0.02)], m["iron"], 10, (False, False), tones=[0.8, 1.15, 1.0])
    return [x.done()]


def water(m):
    """The water's flat tank behind the driver, on the tube between the front hoop's feet. In its top a wide mouth for a bucket under a hinged lid, on its front,
    where both riders see it between the seats' backs, a gauge glass. A thin pipe takes the water up to the boiler's belly, through a cock and a valve that lets
    nothing back. Two irons from leg to leg hold it, and the bunker beside it."""
    x, y, iron, raw = Mould("water"), (STORE + TOP) / 2, m["iron"], m["raw"]
    f = Frame((0, y, hoop_z(y)), (0, LEAN, 1), (0, 1, -LEAN))
    w, h = OUTER - INNER, TOP - STORE
    x.rect(f, w, h, [(-0.42, -0.16), (-0.28, 0), (0.62, 0), (0.76, -0.16)], m["lead"], 0.6, 2, (True, True), u=-(w / 2 + INNER), tones=[0.9, 1.1, 1.1, 1.0])
    for s in (-1, 1):
        for e in (0.84, -0.5):
            x.bar(f.p(s * (WIDE - 0.3), 1.7, e), f.p(0, 1.7, e), 0.16, 0.8, iron, f.up, tones=[1.1, 1.1])
    # the mouth and its lid
    c = f.p(-4.3, h / 2, 0.15)
    oval = lambda e, g: [c + V((u, e, v)) for u, v in rrect(2.7 + 2 * g, 1.1 + 2 * g, 0.5 + g, 3)]
    x.loft([oval(-0.1, 0), oval(0.4, 0), oval(0.4, 0.13), oval(0.52, 0.13)], m["lead"], (False, True), tones=[0.7, 1.0, 1.15, 1.2])
    x.loft([oval(0.53, 0.1), oval(0.55, 0.17), oval(0.68, 0.17), oval(0.8, -0.05), oval(0.84, -0.3)], m["blue"], (False, True), tones=[0.6, 1.0, 1.25, 1.1, 1.0])
    for u in (-0.7, 0.7):                                                     # its hinge, and the bow it is lifted by
        x.turned(c + V((u - 0.25, 0.6, -0.78)), "+x", [(0, 0.15), (0.5, 0.15)], raw, 6)
    x.pipe([c + V((-0.55, 0.75, 0.05)), c + V((-0.45, 1.2, 0.05)), c + V((0.45, 1.2, 0.05)), c + V((0.55, 0.75, 0.05))], 0.1, raw, 5, 0.25, 2, (False, False))
    # the gauge glass, before the irons
    g, low, mid, high = f.moved(-0.44, 0, 1.13), -1.0, 1.1, 3.0
    for v in (low, high):
        x.turned(g.p(0, v, -0.4), g.out, [(0, 0.26), (0.08, 0.26), (0.1, 0.14), (0.22, 0.14), (0.24, 0.2), (0.56, 0.2), (0.6, 0.12)], m["accent"], 7, (False, True), tones=[0.8, 1.2, 0.8, 0.9, 1.1, 1.3, 1.2])
    for a, b, tone in ((low, mid, (0.62, 0.78, 0.9)), (mid, high, 1.7)):
        x.turned(g.p(0, a), g.up, [(0, 0.11), (b - a, 0.11)], m["glass"], 6, (False, False), tones=[tone, tone])
    for u in (-0.17, 0.17):
        x.bar(g.p(u, low, 0.06), g.p(u, high, 0.06), 0.06, 0.06, raw, g.out, (False, False), tones=[1.1, 1.2])
    # the pipe to the boiler
    p = V((-2.7, -1.3, hoop_z(-1.3) - 0.42))
    x.turned(p, "-z", [(-0.05, 0.36), (0.1, 0.36), (0.13, 0.22), (0.4, 0.22)], m["flange"], 8, tones=[0.8, 1.15, 0.9, 1.0])
    x.turned(p + V((0, -0.1, -0.27)), "+y", [(0, 0.14), (0.42, 0.14)], raw, 6)
    x.bar(p + V((-0.34, 0.36, -0.27)), p + V((0.34, 0.36, -0.27)), 0.16, 0.1, raw)
    p.z -= 0.3
    n = V((0, -0.62, 0.785)).normalized()
    q = V((p.x, DRUM_Y, DRUM_Z)) + n * DRUM_R
    x.turned(q, n, [(-0.1, 0.55), (0.12, 0.55), (0.15, 0.3), (0.3, 0.3), (0.35, 0.42), (0.75, 0.42), (0.8, 0.24), (0.95, 0.24)], m["flange"], 8, tones=[0.7, 1.15, 0.8, 0.9, 1.1, 1.2, 0.9, 1.0])
    x.pipe([p, (p.x, 0.85, -0.38), (p.x, 1.6, -0.9), (p.x, q.y - 1.1, -0.9), q + n * 0.9], 0.16, raw, 6, 0.5, 2)      # before the used steam's pipe, then behind the iron
    return [x.done()]


def lump(x, m, at, r):
    """A lump of coal, its foot buried, but for what a slope leaves of it."""
    ex, ey, w = wk._axes(V((wk.RNG.uniform(-0.5, 0.5), 1, wk.RNG.uniform(-0.5, 0.5))))
    turn = wk.RNG.uniform(0, 6)
    ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / 5) + ey * math.sin(turn + math.tau * i / 5)) * r * g * wk.RNG.uniform(0.75, 1.2) for i in range(5)]
    x.loft([ring(-0.35, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], m["coal"], shade=wk.RNG.uniform(0.8, 1.75), caps_tone=(0.6, 1.25), wrap=False)


def facet(x, m, *points):
    """A bit of the coal's surface, counter-clockwise from outside, with an edge to what lies beside it."""
    x.new().face(points, m["coal"], None, wk.RNG.uniform(0.45, 1.15))


def lining(x, mat, rings, tones):
    """The inner side of an open wall: a loft turned inside out."""
    n = len(x.faces)
    x.loft(rings, mat, (False, False), tones=tones)
    x.faces[n:] = [(ids[::-1], mt, uvs[::-1] if uvs else None, ts[::-1], shift) for ids, mt, uvs, ts, shift in x.faces[n:]]


def bunker(m):
    """The coal's bunker behind the passenger, who stokes: an open bin of plate, a thin pipe welded round its rim. Above the irons its back leans out to the boiler,
    so that the coal slides to the shovel, and it is higher there, so that none falls on the engine; its corners are cut off before the steam's pipe and the bolt of
    the boiler's strap. The shovel stands in a clip on the hoop's leg."""
    x, mat, front = Mould("bunker"), m["plain"], lambda y: hoop_z(y) + 0.76

    def ring(y, back, cut, g=0.0, rise=0.0):                                 # its corners at y, g inwards; rise: how much higher the back is to a unit
        shape = [(OUTER, front(y), -1, -1), (OUTER, cut, -1, 0.6), (5.2, back, -0.4, 1), (1.3, back, 0.6, 1), (INNER, cut, 1, 0.5), (INNER, front(y), 1, -1)]
        return [V((u + a * g, y + (front(y) - v) * rise, v + b * g)) for u, v, a, b in shape]
    flat_ = lambda y, g=0.0: ring(y, hoop_z(y) - 0.42, hoop_z(y) - 0.42, g)
    edge = lambda g, y=6.2: ring(y, -1.25, -0.48, g, 0.48)
    x.loft([flat_(STORE, 0.14), flat_(STORE + 0.14), flat_(4.05), ring(5.1, -1.3, -0.55), edge(0.0)], mat, (True, False), tones=[0.8, 1.0, 1.0, 1.0, 1.1])
    lining(x, mat, [edge(0.1), edge(0.1, 5.3)], [0.9, 0.5])
    rim = edge(0.05)
    start = rim[0].lerp(rim[-1], 0.35)
    line = bent([start] + rim + [start], 0.3, 2)
    rings, _ = wk._sweep(line, [0.16] * len(line), 6)
    x.loft(rings, m["lead"], (False, False), tones=[RUST] + [(0.95, 0.9, 0.86)] * (len(line) - 2) + [RUST])
    # the coal: heaped against the back, lower where the shovel takes it
    nx, nz, lumps = 12, 4, 22

    def put(u, v):
        px = INNER + 0.15 + (OUTER - INNER - 0.3) * u
        ahead, behind = front(6.2) - 0.12, -1.13 + 0.77 * max(0.0, (1.3 - px) / (1.3 - INNER), (px - 5.2) / (OUTER - 5.2))
        swell = (math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.6 * (0.9 + 0.2 * math.sin(7 * u + 1)) * (1 - 0.65 * max(0.0, 1 - abs(u - 0.8) / 0.2))
        return V((px, 5.85 + 0.8 * v + 1.1 * swell, ahead + (behind - ahead) * v))
    jolt = lambda: V((wk.RNG.uniform(-1, 1), wk.RNG.uniform(-0.6, 0.6), wk.RNG.uniform(-1, 1))) * 0.16
    at = [[put(i / nx, j / nz) + jolt() * (0 < i < nx and 0 < j < nz) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = at[i][j], at[i][j + 1], at[i + 1][j + 1], at[i + 1][j]
            for tri in ((c, b, a), (d, c, a)) if wk.RNG.random() < 0.5 else ((d, b, a), (d, c, b)):
                facet(x, m, *tri)
    for i in range(lumps):                                                   # none through a wall
        u, v = (i + wk.RNG.uniform(0.2, 0.8)) / lumps, (i * 0.38 + wk.RNG.uniform(0.0, 0.15)) % 0.84 + 0.08
        lump(x, m, put(min(max(u, 0.06), 0.92), min(max(v, 0.18), 0.82)), wk.RNG.uniform(0.2, 0.44))
    # the shovel
    a, b = V((5.0, 6.35, -0.5)), V((6.2, 11.4, -0.72))
    d = (b - a).normalized()
    across = (V((1, 0, 0)) - d * d.x).normalized()
    face = across.cross(d)
    x.pipe([a + d * 0.9, b], 0.14, m["wood"], 6, caps=(False, False), tones=[0.9, 1.1])
    x.bar(b - across * 0.45, b + across * 0.45, 0.24, 0.24, m["wood"], d)
    blade = lambda t, half, bow: [a + d * t + across * u * half + face * (bow * u * u + e) for u, e in ((-1, 0), (0, 0), (1, 0), (1, 0.08), (0, 0.08), (-1, 0.08))]
    x.loft([blade(-0.7, 0.75, 0.16), blade(0.75, 0.85, 0.24), blade(1.0, 0.66, 0.16), blade(1.2, 0.2, 0.0), blade(1.75, 0.16, 0.0)], m["raw"], tones=[1.2, 1.0, 1.15, 1.1, 0.9])
    c = a.lerp(b, (9.8 - a.y) / (b.y - a.y))
    x.turned(c, d, [(-0.15, 0.14), (-0.14, 0.24), (0.14, 0.24), (0.15, 0.14)], m["iron"], 7, (False, False), tones=[0.7, 1.2, 1.2, 0.7])
    x.bar(c + across * 0.2, (WIDE - RAIL + 0.1, c.y, hoop_z(c.y)), 0.3, 0.12, m["iron"], (0, 0, 1))
    return [x.done()]


def scuttle(m):
    """A pail of coal beside the fire's door, to be tipped in there over its lip: it stands in a ring of flat iron at the second hoop's leg."""
    x, up, leg = Mould("scuttle"), V((0, 1, 0)), V((-WIDE, 3.7, BACK))
    c, lip = V((-9.0, 2.85, -13.35)), V((-0.6, 0, 0.8))
    side, n = up.cross(lip), 12

    def ring(y, r, out=0.0, rise=0.0):                                       # out, rise: how much further and higher its lip is
        around = []
        for i in range(n):
            o = lip * math.cos(math.tau * i / n) + side * math.sin(math.tau * i / n)
            k = max(0.0, o.dot(lip)) ** 2
            around.append(c + o * (r + out * k) + up * (y + rise * k))
        return around
    x.loft([ring(0, 0.82), ring(0.85, 0.99), ring(1.5, 1.12, 0.1), ring(2.1, 1.24, 0.45, 0.3), ring(2.16, 1.22, 0.45, 0.3)], m["raw"], (True, False), tones=[0.85, 1.0, 1.05, 1.3, 1.1])
    lining(x, m["raw"], [ring(2.16, 1.22, 0.45, 0.3), ring(1.5, 1.06, 0.1)], [1.0, 0.5])
    edge, hill = ring(1.75, 1.1, 0.15), [c + lip * math.cos(q) * 0.55 + side * math.sin(q) * 0.55 + up * wk.RNG.uniform(2.05, 2.3) for q in (math.tau * i / 6 for i in range(6))]
    top = c + up * 2.35
    for i in range(6):
        a, b, p, q, r = hill[i], hill[(i + 1) % 6], edge[2 * i], edge[2 * i + 1], edge[(2 * i + 2) % n]
        for tri in ((a, p, q), (a, q, b), (b, q, r), (a, b, top)):
            facet(x, m, *tri)
    for i in range(8):
        q, r = wk.RNG.uniform(0, math.tau), 0.8 * math.sqrt(wk.RNG.random())
        lump(x, m, c + (lip * math.cos(q) + side * math.sin(q)) * r + up * (2.3 - 0.45 * r), wk.RNG.uniform(0.24, 0.4))
    # the ring it stands in
    x.turned(c + up * 0.85, up, [(-0.16, 0.97), (-0.16, 1.1), (0.16, 1.14), (0.16, 1.03), (-0.16, 0.97)], m["iron"], n, (False, False), tones=[0.7, 1.1, 1.25, 0.8, 0.7])
    way = V((c.x - leg.x, 0, c.z - leg.z))
    clip(x, m, leg, "+y", RAIL)
    x.bar(leg + way.normalized() * (RAIL + 0.1), leg + way - way.normalized() * 1.06, 0.26, 0.5, m["iron"], tones=[1.0, 1.15])
    return [x.done()]


def cradle(m):
    """What the engine stands on: two lengths of pipe between the cross tubes under the hoops, its bed bolted to plates on them; two irons from the right one to the
    rail for the firebox. From the engine's shaft its chain goes in a case of sheet back to the axle; the tube before the bay passes between its two runs."""
    x, up = Mould("cradle"), V((0, 1, 0))
    bed = SHAFT.y - 1.8 * SIZE                                                # the bed's underside
    for s in (-1, 1):
        u = s * 2.7 * SIZE
        tube(x, m, [(u, LOW, HOOP), (u, LOW, BACK)], THIN)
        for z, way in ((HOOP, -1), (BACK, 1)):
            weld(x, m, (u, LOW, z), (0, 0, way), (1, 0, 0), THIN, THIN)
        for z in (-10.1, -5.8, -2.0):
            x.box(Frame((u, LOW + THIN - 0.1, z), "+y", "+z"), 1.15, 0.8, bed - LOW - THIN + 0.1, m["iron"], 0.0, tone=1.1)
            for k in (-1, 1):
                x.bolt((u + k * 0.46, bed, z), "+y", m["raw"], 0.13, 0.12)
    (x0, x1), (z0, z1), low = FIRE
    for z in (z0 + 0.9, z1 - 0.9):
        x.bar((-WIDE + 0.3, low - 0.2, z), (-2.7 * SIZE - 0.2, low - 0.2, z), 0.95, 0.36, m["iron"], tones=[1.05, 1.05])
    x.oil.append(((0, LOW, SHAFT.z), 4.0))
    return [x.done()] + case("drive", m, SHAFT, (0, AXLE_Y + 0.1, REAR[2]), 1.2 * SIZE, 1.5, 0.8 * SIZE)


def skin(k, e, u):
    """A point of the nose: k from the dash hoop's middle line (0) to the front one's (1), e outside of them, u which corner of its section: 0 the middle of the
    top, +-2 where the left and the right shoulder begin, +-4 halfway round them, where the tubes between the hoops lie, +-6 where they end."""
    mix = lambda a, b: a + (b - a) * k
    cx, cy, q = mix(gauge(DASH) - 1.9, gauge(FACE) - 1.5), mix(DASH_TOP - 1.9, FACE_TOP - 1.5), mix(1.9, 1.5) + e
    n, s = abs(u), 1 if u > 0 else -1
    a = math.radians(90 - 22.5 * max(0, n - 2))
    px, py = (cx * n / 2, cy + q) if n <= 2 else (cx + q * math.cos(a), cy + q * math.sin(a))
    return V((s * px, py, mix(DASH, FACE - 0.8 * (py - LOW) / (FACE_TOP - LOW))))


def nose(m):
    """The short nose over the front axle and the feet: a sheet let in between the two hoops and the tubes that join them, a piece of another one over a hole in
    it; behind it the sheet before the riders' feet with the pedals and the wheel's column in it."""
    x, t = Mould("nose"), 0.16
    seed = wk.RNG.uniform(0, 50)
    dent = lambda p, k: 0.34 * noise.noise(V((p.x / 3.0 + seed, p.y / 3.0, p.z / 3.0))) * min(1.0, 7 * k * (1 - k))
    us, ks = range(-4, 5), (0.0, 0.16, 0.32, 0.5, 0.68, 0.84, 1.0)
    rings = []
    for k in ks:
        e = {u: 0.1 + dent(skin(k, 0, u), k) * (abs(u) < 4) for u in us}
        rings.append([skin(k, e[u] + t, u) for u in us] + [skin(k, e[u], u) for u in reversed(us)])
    n = len(us)
    x.loft(rings, m["plain"], tones=[0.9, 1.0, 1.04, 0.97, 1.03, 1.0, 0.95], points=[0.9] + [1.0] * (n - 2) + [0.9] + [0.7] * n)
    # the patch, a little askew, before the driver
    rows, cols = (0.42, 0.62, 0.86), (-3.5, -2.5, -1.4, -0.35)

    def over(k, u, e):                                                       # a point of the skin between its corners
        i = math.floor(u)
        return skin(k, e, i).lerp(skin(k, e, i + 1), u - i)
    lift = lambda k, u: 0.1 + t + max(0.04, dent(over(k, u, 0), k) + 0.05)
    x.loft([[over(k + 0.02 * (u + 2), u, lift(k, u) + 0.12) for u in cols] + [over(k + 0.02 * (u + 2), u, lift(k, u) - 0.1) for u in reversed(cols)] for k in rows], m["accent"], points=[1.2, 1.0, 1.0, 1.2] + [0.8] * 4)
    for k in (rows[0] + 0.05, rows[-1] - 0.06):
        for u in (-3.2, -1.95, -0.65):
            p = over(k + 0.02 * (u + 2), u, lift(k, u) + 0.11)
            x.bolt(p, p - over(k + 0.02 * (u + 2), u, -1.0), m["raw"], 0.2, 0.11)
    for s in (-1, 1):                                                         # bolted to lugs on the tubes
        for k in (0.12, 0.5, 0.88):
            p = over(k, s * 3.35, 0.1 + t)
            x.bolt(p, p - over(k, s * 3.35, -1.0), m["raw"], 0.22, 0.12)
    # the side before the passenger: a sheet of another sort let in between the hoops and the tube, cut out over the spring
    ks, lows = (0.0, 0.18, 0.35, 0.42, 0.54, 0.66, 0.73, 0.87, 1.0), (-1.95, -1.9, -1.8, -0.55, -0.3, -0.55, -1.55, -1.6, -1.6)
    rings = []
    for k, low in zip(ks, lows):
        z = lambda y: DASH + (FACE - 0.8 * (y - LOW) / (FACE_TOP - LOW) - DASH) * k
        side = lambda e: [skin(k, e + dent(skin(k, 0, u), k) * 0.6, u) for u in (4, 5, 6)] + [V((gauge(DASH) + (gauge(FACE) - gauge(DASH)) * k + e, y, z(y))) for y in ((low + skin(k, 0, 6).y) / 2, low)]
        rings.append(side(0.07) + side(-0.07)[::-1])
    x.loft(rings, m["sheet"], points=[0.8, 1.0, 1.0, 1.0, 1.25, 1.2, 0.7, 0.7, 0.7, 0.7])
    # the sheet before the feet, on the front of the dash hoop
    half, top, z = gauge(DASH) - 0.1, DASH_TOP - 0.1, DASH + 0.42
    shape = [(-half, FLOOR), (half, FLOOR), (half, top - 1.8), (half - 0.55, top - 0.55), (half - 1.8, top), (1.8 - half, top), (0.55 - half, top - 0.55), (-half, top - 1.8)]
    x.loft([[V((a, b, z + e)) for a, b in shape] for e in (0.0, 0.15)], m["brown"], tones=[1.0, 1.0])
    for b in (0.2, 2.6):                                                      # two folds stiffen it
        x.bar((-half + 0.5, b, z), (half - 0.5, b, z), 0.5, 0.34, m["brown"], tones=[1.05, 1.05])
    for u in (-4.6, -2.7):
        x.bar((u, 0.7, z), (u, -0.75, z - 0.55), 0.3, 0.26, m["raw"])
        x.box(Frame((u, -0.75, z - 0.5), (0, 0.35, -1), "+y"), 1.1, 1.3, 0.2, m["iron"], 0.0, tone=1.2)
    return [x.done()]


def helm(m):
    """The driver's wheel: a rim of thin pipe in a wrap of hide on three flat spokes."""
    x, r = Mould("helm"), 1.8
    hub, n, up = (V(q) for q in wheel((-SEAT_X, SEAT_Y, SEAT_Z), r))
    side = up.cross(n)
    way = lambda a: side * math.cos(a) + up * math.sin(a)
    rings = [[hub + way(math.tau * i / 16) * (r + 0.2 * math.cos(b)) + n * 0.2 * math.sin(b) for b in (math.tau * j / 6 for j in range(6))] for i in range(16)]
    x.loft(rings + [rings[0]], m["hide"], (False, False), tones=[0.9 * wk._off(0.14) for _ in range(16)] + [0.9])
    for a in (-90, 30, 150):
        o = way(math.radians(a))
        x.bar(hub - n * 0.12, hub + o * (r - 0.1), 0.5, 0.14, m["iron"], n, (False, False), tones=[1.0, 1.1])
    x.turned(hub - n * 0.35, n, [(0, 0.5), (0.4, 0.5), (0.5, 0.3)], m["iron"], 8, tones=[0.9, 1.2, 1.2])
    reach = (hub.z - DASH - 0.5) / n.z
    x.pipe([hub - n * reach, hub - n * 0.3], 0.26, m["raw"], 6, tones=[0.8, 1.0])
    x.turned(hub - n * (reach - 0.05), n, [(0, 0.75), (0.3, 0.75), (0.35, 0.4)], m["iron"], 8, tones=[0.8, 1.2, 1.1])
    return [x.done()]


def grate(x, m, f, w, l, high=0.8, pitch=0.86):
    """A panel of platform grating, its top on the frame f, w across and l along: flat bars on edge in a rim of flat iron, thin rods across them; one sees
    through."""
    mat, n, k = m["deck"], max(2, round(w / pitch)), max(2, round(l / 1.9))
    for i in range(1, n):
        a = w * (i / n - 0.5)
        x.loft([[f.p(a + u, b, d) for u, d in ((-0.12, -0.55), (-0.12, -0.04), (0.12, -0.04), (0.12, -0.55))] for b in (0.1 - l / 2, l / 2 - 0.1)], mat, (False, False), points=[0.5, 1.25, 1.25, 0.5], skip=(3,), shade=wk._off(0.14))
    for i in range(1, k):
        b = l * (i / k - 0.5)
        x.loft([[f.p(a, b + u, d) for u, d in ((-0.1, -0.25), (-0.1, -0.06), (0.1, -0.06), (0.1, -0.25))] for a in (0.1 - w / 2, w / 2 - 0.1)], mat, (False, False), points=[0.6, 1.1, 1.1, 0.6], skip=(3,))
    for s in (-1, 1):
        x.loft([[f.p(s * (w / 2 - u), b, d) for u, d in ((0, -high), (0, 0), (0.26, 0), (0.26, -high))] for b in (-l / 2, l / 2)], m["iron"], points=[0.8, 1.3, 1.3, 0.8])
        x.loft([[f.p(a, s * (l / 2 - u), d) for u, d in ((0, -high), (0, -0.01), (0.26, -0.01), (0.26, -high))] for a in (0.26 - w / 2, w / 2 - 0.26)], m["iron"], (False, False), points=[0.8, 1.3, 1.3, 0.8])


def floor(m):
    """Gratings between the rails and over the bay, there with a folded sheet over the chain's case between them, the seats, sheet at the riders' hips."""
    parts, g = [], Mould("gratings")
    grate(g, m, Frame((0, FLOOR, (BEND + DASH + 0.15) / 2), "+y"), 11.76, DASH - BEND - 1.05)
    for s in (-1, 1):
        for w, z0, z1, y, gap in ((6.87, HOOP + 0.95, BEND - 0.4, FLOOR, 0.03), (6.3, TAIL + 0.55, BAY_Z - 0.75, BAY, 0.58)):
            grate(g, m, Frame((s * (w / 2 + gap), y, (z0 + z1) / 2), "+y"), w, z1 - z0, 0.8 if y == FLOOR else 0.98)
    parts.append(g.done())
    for s in (-1, 1):
        parts += seat(f"seat{s}", dict(m, leather=m["hide"]), (s * SEAT_X, SEAT_Y, SEAT_Z), floor=FLOOR, mat=m["iron"])
    x = Mould("sheets")
    for s, mat in ((-1, m["brown"]), (1, m["plain"])):
        shape = [(HOOP + 0.3, LOW + 0.3), (hoop_z(2.6) + 0.35, 2.55), (4.6, 2.12), (5.5, 1.35), (7.1, LOW + 0.3)]
        x.loft([[V((s * (6.94 + e), y, z)) for z, y in shape] for e in (0.0, 0.16)], mat, tones=[1.0, 1.0])
    # the lid over the chain's case, higher where that comes up to it
    lid = ((BAY_Z - 0.7, 0.36), (BAY_Z - 2.0, 0.36), (BAY_Z - 4.0, 0.14), (TAIL + 0.6, 0.14))
    x.loft([[V((u, BAY + e * k, z)) for u, k in ((-0.95, 0.12), (-0.72, 1), (0.72, 1), (0.95, 0.12), (0.95, 0.0), (-0.95, 0.0))] for z, e in lid], m["plain"], points=[1.2, 1.1, 1.1, 1.2, 0.8, 0.8])
    return parts + [x.done()]


# --- what carries it --------------------------------------------------------------------------------------------------------------------------

def leaves(x, m, line, w, side, n=4, t=0.3):
    """A pack of n leaf springs, the longest one along line, each other one shorter and below it; w wide along side."""
    pts, side = [V(p) for p in line], V(side)
    for k in range(n):
        long, path = 1 - 0.24 * k, []
        for i in range(9):
            q = (0.5 + (i / 8 - 0.5) * long) * (len(pts) - 1)
            j = min(int(q), len(pts) - 2)
            path.append(pts[j].lerp(pts[j + 1], q - j) - V((0, k * (t + 0.06), 0)))
        x.loft([[p + side * a * w / 2 + V((0, b * t / 2, 0)) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for p in path], m["iron"], shade=(1.35, 0.85, 1.2, 0.8, 1.1)[k], points=[0.55, 1.35, 1.35, 0.55])


def axles(m):
    """In front a forged beam under one pack of leaves that lies across the rails on a tube of its own, the wheels' upright pins at its ends; behind a cast
    casing on two packs under the bay."""
    x, (hx, hy, hz), pin = Mould("axles"), FRONT, 8.3
    for a, b in ((-pin, 0), (0, pin)):
        x.bar((a, -4.95, hz), (b, -4.95, hz), 0.8, 0.85, m["iron"], tones=[1.0, 1.0])
    seat_y = LOW + 0.55 + 0.5                                                 # the tube's top
    leaves(x, m, [(pin * k, seat_y + 1.3 - 3.1 * k * k, hz) for k in (i / 6 - 1 for i in range(13))], 1.35, (0, 0, 1), 4)
    for u in (-0.9, 0.9):
        x.bar((u, seat_y + 1.6, hz - 1.0), (u, seat_y + 1.6, hz + 1.0), 0.45, 0.3, m["raw"])
        for k in (-1, 1):
            x.bar((u, seat_y - 1.05, hz + 0.85 * k), (u, seat_y + 1.75, hz + 0.85 * k), 0.3, 0.3, m["raw"], "+z")
        x.bar((u, seat_y - 1.05, hz - 1.1), (u, seat_y - 1.05, hz + 1.1), 0.6, 0.2, m["iron"])
    for s in (-1, 1):
        x.turned((s * pin, -4.8, hz), "+y", [(-1.35, 0.65), (-1.25, 0.95), (1.2, 0.95), (1.3, 0.65), (1.8, 0.5)], m["iron"], 10, tones=[0.8, 1.0, 1.25, 1.0, 1.2])
        x.turned((s * pin, hy, hz), (s, 0, 0), [(0.5, 0.8), (1.6, 0.65)], m["raw"], 8)
        for k in (-0.8, 0.8):                                                 # the shackles
            x.bar((s * pin, -3.3, hz + k), (s * (pin - 0.1), seat_y - 1.6, hz + k), 0.5, 0.22, m["raw"], "+z")
        x.pipe([(s * (pin - 1.6), -5.2, hz - 0.4), (s * (gauge(8.6) - 0.1), LOW - 0.5, 8.6)], 0.3, m["iron"], 6)      # the stays that keep the beam square
        x.bar((s * pin, -4.85, hz - 0.5), (s * (pin - 1.2), -4.85, hz - 1.9), 0.6, 0.4, m["iron"])
    x.pipe([(1.2 - pin, -4.85, hz - 1.9), (pin - 1.2, -4.85, hz - 1.9)], 0.26, m["raw"], 6)
    hx, hy, hz = REAR
    x.turned((0, AXLE_Y + 0.1, hz), "+x", [(-7.9, 0.7), (-1.9, 0.85), (1.9, 0.85), (7.9, 0.7)], m["iron"], 12)
    x.turned((0, AXLE_Y + 0.1, hz), "+x", [(-1.7, 0.9), (-1.3, 1.4), (1.3, 1.4), (1.7, 0.9)], m["iron"], 12, tones=[0.8, 1.15, 1.15, 0.8])
    for s in (-1, 1):
        x.turned((s * 7.9, AXLE_Y + 0.2, hz), (s, 0, 0), [(-0.9, 0.9), (-0.8, 1.6), (0.2, 1.6), (0.3, 1.2)], m["flange"], 14, tones=[0.7, 1.1, 1.2, 0.9])
        span = [BAY_Z - 0.4 + (TAIL - BAY_Z + 0.8) * i / 10 for i in range(11)]
        leaves(x, m, [(s * 6.1, -2.95 + 0.5 * ((z - hz) / 4.9) ** 2, z) for z in span], 1.2, (1, 0, 0), 3, 0.26)
        for k in (-0.7, 0.7):
            x.bar((s * 6.1 - 0.85, -2.7, hz + k), (s * 6.1 + 0.85, -2.7, hz + k), 0.35, 0.26, m["raw"])
            for e in (-0.75, 0.75):
                x.bar((s * 6.1 + e, -2.6, hz + k), (s * 6.1 + e, -5.2, hz + k), 0.26, 0.26, m["raw"], "+z")
        x.box(Frame((s * 6.1, -5.25, hz), "+y", "+z"), 2.0, 2.0, 0.3, m["iron"], 0.0)
    return [x.done()]


# --- the rest ---------------------------------------------------------------------------------------------------------------------------------

def headlamp(x, m, at, along, r=1.12):
    """A round tractor's lamp, the middle of its glass at at."""
    f = Frame(at, along)
    x.turned(f.at, f.out, [(-1.95, 0.3), (-1.9, 0.44), (-1.45, 0.86), (-0.75, r * 0.98), (-0.2, r), (-0.18, r + 0.14), (0.08, r + 0.14), (0.14, r + 0.03), (0.0, r - 0.1)], m["iron"], 14, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.1, 1.05, 0.9, 1.25, 1.5, 1.4, 0.6], caps_mat=(None, m["lamp"]))


def details(m):
    x, ahead = Mould("bits"), V((0, 0, 1))
    for s in (-1, 1):
        # the lamps, each on a bracket on the front hoop's leg
        headlamp(x, m, (s * LAMP.x, LAMP.y, LAMP.z), (0, -0.06, 1))
        low = LAMP.y - 1.45
        leg = V((s * gauge(FACE), low, FACE - 0.8 * (low - LOW) / (FACE_TOP - LOW)))
        x.bar(leg, (s * (LAMP.x + 0.45), low, LAMP.z - 0.85), 0.9, 0.26, m["iron"], tones=[0.9, 1.15])
        x.turned((s * LAMP.x, low, LAMP.z - 0.85), "+y", [(0, 0.3), (0.55, 0.3)], m["raw"], 6)
        # a loop of pipe under each rail to step on
        tube(x, m, [(s * gauge(10.9), LOW, 10.9), (s * 7.9, -5.0, 10.6), (s * 8.2, -5.0, 7.6), (s * WIDE, LOW, 7.2)], 0.34, 0.9, m["flange"], 8, 1.2)
    # an eye to tow it by
    p = V((0.6, LOW + 0.05, BUMPER + 0.62))
    x.turned(p + V((0, 0, 0.3)), "+x", [(-0.17, 0.36), (-0.17, 0.78), (0.17, 0.78), (0.17, 0.36), (-0.17, 0.36)], m["iron"], 10, (False, False), tones=[0.7, 1.2, 1.25, 0.9, 0.7])
    # The hose the water is taken in with, three turns of it strapped on the nose before the passenger.
    a, b, c = skin(0.2, 0.3, 2), skin(0.75, 0.3, 2), skin(0.2, 0.3, 0)
    d = (b - a).normalized()
    side = (a - c - d * (a - c).dot(d)).normalized()
    out = d.cross(side)
    out = out if out.y > 0 else -out
    mid, r, n = skin(0.47, 0.33, 1), 0.33, 22
    line = []
    for i in range(3 * n + 6):
        q, turn = math.tau * i / n + 3.5, i / n
        rad = 1.95 - 0.34 * (turn if turn < 2 else 4 - turn) * 0.9 + 0.07 * math.sin(i * 1.3)
        line.append(mid + side * math.cos(q) * rad * 1.08 + d * math.sin(q) * rad + out * (0.05 + (0.0 if turn < 1.9 else min(1.0, (turn - 1.9) * 3) * 0.52)))
    line.append(line[-1] + (line[-1] - line[-2]) * 1.2 + side * 0.25)
    rings, _ = wk._sweep(line, [r] * len(line), 8)
    x.loft(rings, m["oil"], tones=[1.5 * wk._off(0.14) for _ in line])
    x.turned(line[-1], line[-1] - line[-2], [(-0.2, r + 0.1), (0.9, r + 0.1), (0.95, r * 0.6), (1.9, r * 0.45)], m["raw"], 7, tones=[0.9, 1.2, 1.0, 1.2])
    for q in (0.6, 0.6 + math.pi):
        o = side * math.cos(q) + d * math.sin(q)
        p = mid + o * 1.7
        flat(x, [p - o * 0.85, p - o * 0.75 + out * 0.75, p + out * 1.0, p + o * 0.75 + out * 0.75, p + o * 0.85], 0.55, 0.12, m["hide"], o.cross(out), tone=1.2)
    return [x.done()] + lever("lever", m, (0, FLOOR - 0.1, 7.6), (0, 4.6, -0.9))


# --- what the bay takes -----------------------------------------------------------------------------------------------------------------------

def places(x, m, us, half):
    """Low seats across the bay that look back, their middles at us: a pan of folded sheet on feet of flat iron, a board on two uprights strapped to the tube
    between the stays, hide on both."""
    z, back, iron = BENCH_Z, BACK - 0.53, m["iron"]
    flat(x, [(0, -0.45, z - 4.95), (0, 0.2, z - 4.8), (0, 0.1, z + 0.4), (0, 0.6, z + 0.55)], 2 * half, 0.18, m["brown"])
    for u in (0.6 - half, -1.45, 1.45, half - 0.6) if len(us) > 1 else (0.6 - half, half - 0.6):      # the middle ones beside the lid over the chain
        for q in (z - 4.3, z + 0.1):
            x.bar((u, BAY, q), (u, 0.12, q), 0.8, 0.26, iron, "+z")
    y = REST
    for u in (0.7 - half, half - 0.7):
        x.bar((u, 0.15, back), (u, 6.5, back), 0.8, 0.26, iron, "+z", tones=[0.85, 1.15])
        flat(x, [(u, y - 0.85, back + 0.1), (u, y - 0.42, BACK + 0.32), (u, y, BACK + 0.5), (u, y + 0.42, BACK + 0.32), (u, y + 0.85, back + 0.1)], 0.7, 0.14, iron, tone=1.1)
    x.box(Frame((0, 4.85, back - 0.12), "-z"), 2 * half - 0.5, 3.1, 0.14, m["brown"], 0.0, tone=1.05)
    for u in us:
        x.rect(Frame((u, 0.26, z - 2.25), (0, 1, 0.05), "-z"), 4.5, 4.6, [(0, 0), (0.36, 0.12), (0.7, -0.25)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2])
        x.rect(Frame((u, 4.85, back - 0.26), (0, 0.04, -1)), 4.3, 2.9, [(0, 0), (0.26, 0.1), (0.44, -0.22)], m["hide"], 0.6, 1, tones=[0.6, 1.05, 1.15])


def bench(m):
    """The bench for two, their feet before the tube at the tail."""
    x = Mould("bench")
    places(x, m, (-2.8, 2.8), 5.4)
    return [x.done()]


def chest(m):
    """The tool chest: a box of folded sheet on two runners, a bead pressed round it to stiffen it, its lid of another sheet hinged before and latched behind, a
    bent rod at each end to lift it by, two straps of hide over it down to the grating."""
    x, w, low, high, z0, z1, iron = Mould("chest"), 5.0, BAY + 0.4, 4.6, -21.3, -12.9, m["iron"]
    f, t = Frame((0, low, (z0 + z1) / 2), "+y", "-z"), high - low
    for s in (-1, 1):
        x.bar((s * 3.4, BAY + 0.2, z0 + 0.3), (s * 3.4, BAY + 0.2, z1 - 0.3), 0.9, 0.42, iron)
    x.rect(f, 2 * w, z1 - z0, [(0, -0.12), (0.15, 0), (t * 0.40, 0), (t * 0.45, 0.17), (t * 0.58, 0.17), (t * 0.63, 0), (t, 0)], m["plain"], 0.5, 1, (True, True), tones=[0.75, 0.95, 0.95, 1.2, 1.1, 0.85, 1.0])
    lid = f.moved(0, 0, t)
    x.rect(lid, 2 * w, z1 - z0, [(-0.75, 0.08), (-0.75, 0.24), (0.08, 0.24), (0.3, 0.04), (0.42, -0.9)], m["brown"], 0.6, 1, tones=[0.5, 1.2, 1.25, 1.1, 1.0])
    for u in (-2.2, 2.2):
        x.box(Frame((u, high - 0.35, z0 - 0.24), "-z"), 0.9, 1.7, 0.16, iron, 0.0, v=-0.3, tone=1.1)       # the hasps
        x.turned((u, high - 0.9, z0 - 0.38), "-z", [(0, 0.26), (0.4, 0.26), (0.45, 0.16)], m["raw"], 6)
        x.turned((u - 0.8, high + 0.12, z1 + 0.34), "+x", [(0, 0.26), (1.6, 0.26)], m["raw"], 7)             # the hinges
    for s in (-1, 1):
        y, q = low + t * 0.76, (z0 + z1) / 2
        x.pipe([(s * (w - 0.1), y, q - 1.2), (s * (w + 0.55), y, q - 1.2), (s * (w + 0.55), y, q + 1.2), (s * (w - 0.1), y, q + 1.2)], 0.17, m["raw"], 6, 0.4, 2)
        flat(x, [(s * 3.7, BAY + 0.05, z1 + 0.1), (s * 3.7, high - 0.7, z1 + 0.34), (s * 3.7, high + 0.25, z1 + 0.32), (s * 3.7, high + 0.5, z1 - 0.7), (s * 3.7, high + 0.5, z0 + 0.7),
                 (s * 3.7, high + 0.25, z0 - 0.32), (s * 3.7, high - 0.7, z0 - 0.34), (s * 3.7, BAY + 0.05, z0 - 0.1)], 0.75, 0.13, m["hide"], tone=0.8)
    return [x.done()]


def turret(m):
    """The gun's stand: on either side a length of pipe from the second hoop's crown, where it is clamped on, back over the bay and down to the tube at the tail;
    three irons across them and a panel of grating on top, its front edge on the hoop, as wide and as long as the feet of the game's turrets stand; under the
    gun's foot a plate. The gunner sits below, looking back."""
    x, iron, y = Mould("stand"), m["iron"], GUN.y - 0.18
    wide, front, back, high = 4.2, BACK + RAIL, GUN.z - 3.95, 0.6            # the pipes' x, the panel's ends and how thick it is
    for s in (-1, 1):
        a, d = V((s * wide, CROWN, BACK)), V((s * 6.0, LOW, TAIL - 0.1))
        path = tube(x, m, [a, (s * wide, CROWN, -20.7), d], 0.46, 1.5)
        for p, q, r in ((a, path[1], RAIL), (d, path[-2], 0.5)):
            clip(x, m, p, "+x", r)
            weld(x, m, p, q - p, (1, 0, 0), 0.46, r + 0.17)
    low, over = CROWN + 0.46, y - high                                        # the irons lie on the pipes, the panel on them and on the clamps round the hoop
    for q in (-13.6, -16.6, -19.0):
        x.bar((-wide - 0.45, (low + over) / 2, q), (wide + 0.45, (low + over) / 2, q), 0.9, over - low, iron, tones=[1.0, 1.0])
    grate(x, m, Frame((0, y, (front + back) / 2), "+y"), 9.3, front - back, high, 1.0)
    for s in (-1, 1):
        for q in (BACK, -19.0):                                               # clamps that hold it down
            x.box(Frame((s * wide, y - 0.02, q), "+y"), 1.3, 0.8, 0.14, iron, 0.0, tone=1.15)
            x.bolt((s * wide, y + 0.12, q), "+y", m["raw"], 0.26, 0.2)
    x.rect(Frame((0, y - 0.02, GUN.z), "+y"), 4.1, 4.1, [(0, 0), (0.2, 0)], iron, 0.7, 1, (False, True), tones=[0.8, 1.15])
    for u in (-1.65, 1.65):
        for v in (-1.65, 1.65):
            x.bolt((u, GUN.y, GUN.z + v), "+y", m["raw"], 0.26, 0.2)
    places(x, m, (0,), 2.7)
    return [x.done()]


# --- armour -----------------------------------------------------------------------------------------------------------------------------------

def plate(x, points, out, t, mat, tone=1.0, edge=0.8):
    """A flat plate t thick, its back on game points, facing out. It has points inside its edges as well, so that the baked shade of the edges stays at them."""
    pts = [V(p) for p in points]
    n = sum((p.cross(q) for p, q in zip(pts, pts[1:] + pts[:1])), V((0, 0, 0))).normalized()
    if n.dot(V(out)) < 0:
        pts, n = pts[::-1], -n
    ways = [n.cross(q - p).normalized() for p, q in zip(pts, pts[1:] + pts[:1])]
    inner = [p + (a + b) / (1 + a.dot(b)) * edge + n * t for p, a, b in zip(pts, ways[-1:] + ways[:-1], ways)]
    k = tone * wk._off(0.05)
    x.new()
    for i, p in enumerate(pts):
        j = (i + 1) % len(pts)
        x.face([p + n * t, pts[j] + n * t, inner[j], inner[i]], mat, None, [1.12 * k, 1.12 * k, k, k], n)
        x.face([p, pts[j], pts[j] + n * t, p + n * t], mat, None, 1.3 * k, -ways[i])
    x.face(inner, mat, None, k, n)
    x.face(pts, mat, None, 0.8 * k, -n)


def fold(x, line, side, wide, t, mat, tone=1.0):
    """A plate folded along line, its outer face, wide along side and centred on it, t thick towards side x line; with points inside its edges like a flat
    one."""
    side = wk._dir(side)
    for a, b in zip(line, line[1:]):
        a, b = V(a), V(b)
        n = side.cross(b - a).normalized()
        plate(x, [a + side * wide / 2 + n * t, b + side * wide / 2 + n * t, b - side * wide / 2 + n * t, a - side * wide / 2 + n * t], -n, t, mat, tone, min(0.8, (b - a).length * 0.25))


def rivets(x, m, a, b, n, out):
    """A row of n rivets from a to b."""
    for i in range(n):
        x.rivet(V(a).lerp(V(b), (i + 0.5) / n), out, m["raw"], 0.26, 1.15)


def round_end(s, y):
    """The line at the height y from the front hoop's leg out round the boiler's end on that side and back to the second hoop's leg."""
    x = s * (WIDE + RAIL + 0.25)
    return [V((x, y, hoop_z(y) - 0.1)), V((s * END, y, DRUM_Z + 3.4)), V((s * END, y, DRUM_Z - 3.4)), V((x, y, BACK + 0.1))]


def scrap(m):
    """Scrap plates: what lay about, strapped to the tubes before what is hit first. A piece of grating and a sheet stand on the bumper before the front hoop,
    corrugated iron before the driver and at the driver's side, a sheet at the passenger's. The boiler has two pieces at its back, hung in the second hoop, and
    one before each end, on two irons from hoop to hoop; three more stand at the engine, clear of its flywheel and of the fire's door. One still climbs in
    over the low end of either side; the lamps, the view ahead, the water's lid and the coal stay free."""
    x, iron = Mould("scrap"), m["iron"]
    up = V((0, FACE_TOP - LOW, -0.8)).normalized()
    out = V((1, 0, 0)).cross(up)
    f = Frame(V((0, 0.35, FACE - 0.8 * (0.35 - LOW) / (FACE_TOP - LOW))) + out * 1.3, out, up)
    grate(x, m, Frame(f.p(-1.5, 0.05), out, f.across - f.up * 0.03), 4.0, 5.9, 0.7)
    plate(x, [f.p(*q, -0.5) for q in ((1.1, -1.9), (4.5, -1.75), (4.35, 1.75), (1.0, 1.5))], out, 0.2, m["brown"], edge=0.6)
    for u, w in ((-3.4, 0.1), (0.4, 0.1), (3.0, -0.2)):                       # over the hoop above, round the bumper below
        flat(x, [f.p(u, *q) for q in ((0.8, w), (2.05, w), (2.3, w - 0.3), (2.34, -1.3), (2.2, -1.75))], 0.8, 0.16, iron, tone=1.1)
        clip(x, m, (u, LOW + 0.05, BUMPER), "+x", 0.62)
        x.bar((u, LOW + 0.65, BUMPER - 0.15), f.p(u, -1.5, 0.08), 0.8, 0.2, iron, out)
    # before the driver, on two irons clamped to the dash hoop
    f = Frame((-3.5, 6.35, DASH + 0.62), (0, 0.12, 1))
    for u in (-1.75, 1.75):
        x.bar(f.p(u, -2.1, -0.14), f.p(u, 1.1, -0.14), 0.8, 0.26, iron, f.out, tones=[0.95, 1.15])
        clip(x, m, (f.p(u, 0).x, DASH_TOP, DASH), "+x", 0.48)
    wk._corrugated(x, f, 5.4, 2.9, m["sheet"], ragged=0.4)
    for v in (-0.8, 0.9):
        rivets(x, m, f.p(-2.6, v, 0.42), f.p(2.6, v, 0.42), 3, f.out)
    for s, top in ((-1, 7.3), (1, 6.2)):
        # at the riders' sides, on uprights on the tube at their hips
        at = s * (WIDE + 0.72)
        for q in (1.3, 4.5):
            clip(x, m, (s * WIDE, 2.8 - 0.45 * q / 5.3, q), "+z", 0.42)
            x.bar((s * (WIDE + 0.57), 1.6, q), (s * (WIDE + 0.57), top - 0.5, q), 0.8, 0.26, iron, (s, 0, 0), tones=[0.95, 1.15])
        clip(x, m, (s * WIDE, 5.2, hoop_z(5.2)), (0, 1, -LEAN), RAIL)
        x.bar((s * WIDE, 5.2, 0.3), (at, 5.2, 1.0), 0.8, 0.2, iron, "+x")
        if s < 0:
            f = Frame((at, 4.4, 3.0), "-x")
            wk._corrugated(x, f, 5.8, 5.8, m["sheet"], low=lambda u: -2.9 + max(0.0, u - 1.2) * 0.8, ragged=0.35)
            for v in (-1.3, 2.0):
                rivets(x, m, f.p(-2.5, v, 0.42), f.p(2.5, v, 0.42), 3, f.out)
        else:
            plate(x, [(at, *q) for q in ((1.5, 0.1), (1.7, 5.2), (4.9, 5.5), (6.2, 4.2), (6.05, 0.15))], (s, 0, 0), 0.18, m["brown"])
            rivets(x, m, (at + 0.18, 2.6, 0.7), (at + 0.18, 2.6, 5.2), 3, "+x")
            rivets(x, m, (at + 0.18, 5.2, 0.5), (at + 0.18, 5.2, 4.7), 3, "+x")
        # before the boiler's end: its middle and its lower half, where the water is
        y, w, h = 6.0, 5.7, 4.9
        for v in (-1.3, 1.3):
            path = round_end(s, y + v)
            flat(x, path, 0.8, 0.16, iron, (0, 1, 0), tone=1.1)
            for p in (path[0], path[-1]):
                clip(x, m, (s * WIDE, p.y, p.z), "+y", RAIL)
                x.bolt(p + V((s * 0.08, 0, 0)), (s, 0, 0), m["raw"], 0.28, 0.2)
        f = Frame((s * (END + 0.1), y, DRUM_Z), (s, 0, 0))
        if s < 0:
            wk._corrugated(x, f, w, h, m["sheet"], ragged=0.4)
            for v in (-1.3, 1.3):
                rivets(x, m, f.p(-2.6, v, 0.42), f.p(2.6, v, 0.42), 3, f.out)
        else:
            grate(x, m, f.moved(0, 0, 0.62), w, h, 0.62)
            for u in (-1.9, 1.9):
                for v in (-1.3, 1.3):
                    x.box(f, 0.7, 1.0, 0.14, iron, 0.0, z=0.6, u=u, v=v, tone=1.15)
                    x.bolt(f.p(u, v, 0.74), f.out, m["raw"], 0.24, 0.18)
        # at the engine, on uprights between the rail and the bearer: on the left before its cylinders, on the right on either side of the fire's door
        for q in (-1.2, -5.1) if s > 0 else (-1.2, -3.3, -9.2, -11.35):
            for y in (LOW, BEAR):
                clip(x, m, (s * WIDE, y, q), "+z", RAIL)
            x.bar((s * (WIDE + 0.57), LOW + 0.1, q), (s * (WIDE + 0.57), BEAR + 0.2, q), 0.8, 0.26, iron, (s, 0, 0), tones=[0.95, 1.15])
        if s > 0:
            f = Frame((at, 0.05, -3.15), "+x")
            wk._corrugated(x, f, 5.6, 4.0, m["sheet"], ragged=0.35)
            for q in (-1.2, -5.1):
                for v in (-1.2, 1.2):
                    x.rivet((at + 0.42, 0.05 + v, q), "+x", m["raw"], 0.26, 1.15)
        else:
            for shape, mat in ((((-0.5, -1.85), (-0.6, 1.95), (-3.1, 2.05), (-3.95, 1.1), (-3.85, -1.8)), m["plain"]), (((-8.65, -1.75), (-8.55, 0.8), (-9.4, 1.9), (-11.55, 1.95), (-11.6, -1.85)), m["brown"])):
                plate(x, [(at, y, z) for z, y in shape], (s, 0, 0), 0.2, mat, edge=0.6)
            for q in (-1.2, -3.3, -9.2, -11.35):
                for y in (-1.2, 0.95):
                    x.rivet((at - 0.2, y, q), "-x", m["raw"], 0.26, 1.15)
    # at the boiler's back, on irons between the second hoop's crown and the tube across its legs
    z = BACK + RAIL
    for u in (-5.0, -1.2, 2.2, 5.0):
        x.bar((u, REST - 0.2, z + 0.1), (u, CROWN + 0.2, z + 0.1), 0.8, 0.2, iron, (0, 0, 1), tones=[1.0, 1.1])
        clip(x, m, (u, CROWN, BACK), "+x", RAIL)
        clip(x, m, (u, REST, BACK), "+x", THIN)
    f = Frame((-3.05, 7.5, z), "-z")
    wk._corrugated(x, f, 7.0, 6.0, m["sheet"], ragged=0.45)
    for v in (-2.0, 1.9):
        rivets(x, m, f.p(-3.2, v, 0.42), f.p(3.2, v, 0.42), 3, f.out)
    plate(x, [(u, y, z) for u, y in ((0.75, 6.1), (6.35, 5.7), (6.5, 10.9), (5.2, 12.3), (0.9, 12.45))], (0, 0, -1), 0.2, m["brown"])
    for u in (2.2, 5.0):
        for y in (6.7, 9.2, 11.6):
            x.rivet((u, y, z - 0.2), "-z", m["raw"], 0.26, 1.15)
    return [x.done()]


def cab_x(z):
    """How far from the middle the cab's sides stand at z."""
    return CAB - max(0.0, z - BEND) * CAB_IN


def roof_y(z):
    """How high the cab's roof is at z, its underside."""
    (a, p), (b, q) = ROOF
    return a + (b - a) * (z - p) / (q - p)


def casing(e):
    """What stands round the left end of the boiler from hoop to hoop, seen from above: the outer corners (x, z) of a line e further out at the side than its
    foot, and 0.4 of that ahead and behind."""
    ends, side = [], END + 0.45
    for x, z, way in ((CAB + 0.62, -1.0, 1), (CAB + 0.3, BACK + 0.15, -1)):
        slope = (DRUM_Z + way * 3.3 - z) / (side - x)
        ends.append([(u, z + way * 0.4 * e * math.hypot(1, slope) + (u - x) * slope) for u in (x, side + e)])
    return ends[0] + ends[1][::-1]


def plates(m):
    """Armor plates: a closed cab before the hoop. A plate leans from the dash hoop up to a slot across the car; over that the roof goes back to the hoop under
    its crown, two sheets lapped, with a flap over the passenger; each side is one wall down to the rail with a door in it. The boiler lies in a case that is
    open above and below: one plate in the second hoop behind it, two lapped ones folded round each end from hoop to hoop. Under that one before either side
    of the engine, with louvres, on the right with a door before the fire's. More of them before the front hoop and at the sides of the nose."""
    x, plain, brown, iron, raw = Mould("plates"), m["plain"], m["brown"], m["iron"], m["raw"]
    (y0, z0), (y1, z1) = BREAST
    out = V((0, z0 - z1, y1 - y0)).normalized()
    plate(x, [(-cab_x(z0), y0, z0), (cab_x(z0), y0, z0), (cab_x(z1), y1, z1), (-cab_x(z1), y1, z1)], out, 0.3, plain)
    for a, b, v in (((-6.6, y0, z0), (6.6, y0, z0), 0.45), ((-7.0, y1, z1), (7.0, y1, z1), -0.45)):       # flat iron along its edges
        o = (V((0, y1, z1)) - V((0, y0, z0))).normalized() * v + out * 0.4
        x.bar(V(a) + o, V(b) + o, 0.9, 0.2, iron, out, tones=[1.05, 1.05])
        rivets(x, m, V(a) + o + out * 0.1, V(b) + o + out * 0.1, 7, out)
    # the roof
    (y2, z2), (y3, z3) = ROOF
    out, half = V((0, z2 - z3, y3 - y2)).normalized(), CAB + 0.2
    lap = 4.0
    plate(x, [(-half, roof_y(lap), lap), (half, roof_y(lap), lap), (half, y3, z3), (-half, y3, z3)], out, 0.26, plain, 0.8)
    lift = out * 0.27
    plate(x, [V(q) + lift for q in ((cab_x(z2) + 0.2, y2, z2), (half, roof_y(BEND), BEND), (half, roof_y(lap - 1.0), lap - 1.0), (-half, roof_y(lap - 1.0), lap - 1.0), (-half, roof_y(BEND), BEND), (-cab_x(z2) - 0.2, y2, z2))],
          out, 0.26, plain)
    rivets(x, m, V((-half + 0.4, roof_y(lap - 0.5), lap - 0.5)) + out * 0.54, V((half - 0.4, roof_y(lap - 0.5), lap - 0.5)) + out * 0.54, 9, out)
    for s in (-1, 1):                                                         # between the front one, which lies over the other, and the walls
        path = [V((s * (cab_x(z) + 0.1), roof_y(z), z)) + out * 0.13 for z in (lap + 0.02, BEND, z2)]
        for a, b in zip(path, path[1:]):
            x.bar(a, b, 0.3, 0.26, iron, out)
    for u in (-3.6, 0.0, 3.6):                                                # what carries it over the slot
        x.bar((u, y1 - 0.4, z1 + 0.05), (u, y2 + 0.2, z2 - 0.1), 0.9, 0.3, iron, (0, 1, 1), tones=[0.9, 1.1])
    x.bar((-cab_x(z2), y2 - 0.1, z2 + 0.05), (cab_x(z2), y2 - 0.1, z2 + 0.05), 0.24, 0.6, iron, tones=[1.15, 1.15])
    # the flap over the passenger
    f = Frame(V((3.7, roof_y(6.0), 6.0)) + out * 0.54, out, (0, -1, 2.2))
    plate(x, [f.p(*q) for q in ((-2.3, -1.9), (2.3, -1.9), (2.3, 1.9), (-2.3, 1.9))], out, 0.24, brown, 1.1)
    for u in (-1.4, 1.4):
        x.box(f, 0.7, 2.0, 0.14, iron, 0.0, z=0.24, u=u, v=-1.3, tone=1.1)
        x.turned(f.p(u - 0.6, -2.05, 0.2), f.across, [(0, 0.24), (1.2, 0.24)], raw, 6)
    x.pipe([f.p(-0.7, 1.1, 0.2), f.p(-0.7, 1.1, 0.75), f.p(0.7, 1.1, 0.75), f.p(0.7, 1.1, 0.2)], 0.14, raw, 6, 0.25, 1)
    # behind the riders, on the hoop over the tanks, with an opening for the steam's valve
    for s in (-1, 1):
        plate(x, [(s * u, y, hoop_z(y) + RAIL) for u, y in ((1.5, 7.2), (7.5, 7.2), (7.5, 11.0), (6.2, 12.3), (1.5, 12.3))], (0, 0, 1), 0.2, plain)
        for y in (7.8, 10.4):
            clip(x, m, (s * WIDE, y, hoop_z(y)), (0, 1, -LEAN), RAIL)
            x.bolt((s * 7.1, y, hoop_z(y) + RAIL + 0.2), "+z", raw, 0.24, 0.16)
    plate(x, [(u, y, hoop_z(y) + RAIL + 0.21) for u, y in ((-2.1, 11.2), (2.1, 11.2), (2.1, 12.2), (-2.1, 12.2))], (0, 0, 1), 0.2, brown, edge=0.4)
    # behind the boiler, on two irons in the second hoop, lugs on its legs
    z = BACK + RAIL
    plate(x, [(u, y, z) for u, y in ((-6.8, 4.5), (6.8, 4.5), (6.8, 10.8), (5.1, 12.5), (-5.1, 12.5), (-6.8, 10.8))], (0, 0, -1), 0.26, plain, 0.95)
    for u in (-3.4, 3.4):
        x.bar((u, REST - 0.2, z + 0.1), (u, CROWN + 0.2, z + 0.1), 0.9, 0.2, iron, (0, 0, 1))
        clip(x, m, (u, CROWN, BACK), "+x", RAIL)
        clip(x, m, (u, REST, BACK), "+x", THIN)
        rivets(x, m, (u, 4.6, z - 0.26), (u, 12.4, z - 0.26), 5, "-z")
    for s in (-1, 1):
        for y in (5.6, 9.8):
            x.bar((s * 5.7, y, z - 0.35), (s * 7.05, y, z - 0.35), 0.9, 0.18, iron, (0, 0, 1), tones=[1.1, 1.0])
            x.bolt((s * 6.1, y, z - 0.44), "-z", raw, 0.26, 0.2)
    for s in (-1, 1):
        o, at = V((s, 0, 0)), lambda q, w=0.0: V((s * (cab_x(q[0]) + w), q[1], q[0]))
        # the wall: by the door, and ahead of it bent inwards along the rails, cut out for the turned wheel
        plate(x, [at(q) for q in ((hoop_z(LOW) - 0.5, LOW + 0.6), (BEND, LOW + 0.6), (BEND, roof_y(BEND) - 0.02), (z3, y3 - 0.02), (hoop_z(y3) - 0.4, y3 - 0.7))], o, 0.24, plain, 0.86)
        plate(x, [at(q) for q in ((BEND, LOW + 0.6), (10.4, LOW + 0.7), (13.1, 1.5), (z0, y0), (z1, y1), (z2, y2 - 0.02), (BEND, roof_y(BEND) - 0.02))], (s, 0, CAB_IN), 0.24, plain, 0.92)
        x.bar(at((BEND, LOW + 0.6), 0.14), at((BEND, roof_y(BEND) - 0.1), 0.14), 0.7, 0.34, iron, o, tones=[1.0, 1.1])
        # the door
        d = lambda z, y, w=0.24: at((z, y), w)
        a, b, low, top = 1.0, 7.5, LOW + 1.1, 0.95
        plate(x, [d(a, low), d(b - 0.8, low), d(b, low + 1.0), d(b, roof_y(b) - top), d(a, roof_y(a) - top)], o, 0.26, brown)
        for y in (0.6, 6.4):                                                  # hinges ahead
            x.turned(d(b + 0.35, y - 0.6, 0.55), "+y", [(0, 0.3), (1.2, 0.3)], raw, 7)
            x.bar(d(b + 0.3, y, 0.6), d(b - 3.0, y, 0.6), 0.75, 0.18, iron, o, tones=[1.1, 1.0])
            rivets(x, m, d(b - 0.4, y, 0.69), d(b - 2.9, y, 0.69), 3, o)
        x.pipe([d(1.9, 3.7, 0.45), d(1.9, 3.7, 1.05), d(1.9, 5.3, 1.05), d(1.9, 5.3, 0.45)], 0.17, raw, 6, 0.3, 2)       # its handle
        f = Frame(d(5.5, 8.6, 0.5), o)                                       # its own slot under a flap
        x.rect(f, 2.9, 0.75, [(0.0, 0.34), (0.16, 0.3), (0.16, 0.0), (0.03, 0.0)], iron, 0.16, 1, (False, False), tones=[1.0, 1.25, 1.1, 0.5])
        x.rect(f, 2.9, 0.75, [(0.02, 0.0), (0.04, 0.0)], m["hole"], 0.16, 1, tones=[0.3, 0.3])
        x.bar(f.p(-1.6, 0.45, 0.32), f.p(1.6, 0.45, 0.32), 0.62, 0.14, iron, o * 0.6 + V((0, 1, 0)), tones=[1.15, 1.15])
        # at the nose's side, cut out over the spring
        at = lambda z, y, w=0.62: V((s * (gauge(z) + w), y, z))
        plate(x, [at(*q) for q in ((13.4, -1.5), (15.2, -1.5), (15.6, -0.35), (17.2, -0.35), (17.6, -1.5), (19.6, -1.5), (19.05, 1.2), (13.4, 3.4))], (s, 0, SLOPE), 0.22, brown, edge=0.5)
        for z, y in ((14.0, 2.5), (14.0, -0.6), (18.7, 0.8), (18.9, -0.8)):
            x.bolt(at(z, y, 0.86), (s, 0, SLOPE), raw, 0.28, 0.2)
        # round the boiler's end from hoop to hoop, the upper plate over the lower one
        line = lambda e, y: [V((s * u, y, z)) for u, z in casing(e)]
        for (e, foot), (g, top), mat in (((0.0, 3.15), (0.0, 7.5), brown), ((0.27, 7.0), (-1.35, 11.3), plain)):
            low, high = line(e, foot), line(g, top)
            for i, n in enumerate((2, 4, 2)):
                a, b, c, d = low[i], low[i + 1], high[i + 1], high[i]
                way = (b - a).cross(d - a).normalized() * s
                plate(x, [p - way * 0.24 for p in (a, b, c, d)], way, 0.24, mat)
                if e:
                    rivets(x, m, a.lerp(d, 0.06).lerp(b, 0.05), b.lerp(c, 0.06).lerp(a, 0.05), n, way)
                if i != 1:
                    p, q = (a.lerp(d, 0.5), b.lerp(c, 0.5)) if i == 0 else (b.lerp(c, 0.5), a.lerp(d, 0.5))
                    x.bolt(p.lerp(q, 0.1), way, raw, 0.3, 0.2)
        # before the engine, from the rail to the bearer; clamped round both
        a, b, w = -0.75, BACK - 0.4, s * CAB
        plate(x, [(w, LOW + 0.6, a), (w, LOW + 0.6, b), (w, BEAR + 0.6, b), (w, BEAR + 0.6, a - 0.25)], o, 0.24, plain, 1.05)
        for q in (-1.2, -4.0, -8.6, -11.35):
            for y in (LOW, BEAR):
                clip(x, m, (s * WIDE, y, q), "+z", RAIL)
            x.bolt((w + s * 0.24, BEAR, q), o, raw, 0.28, 0.2)
        for a, b in ((-1.7, -3.7), (-8.9, -11.1)) if s < 0 else ((-1.7, -6.0), (-6.9, -11.1)):       # louvres
            for y in (-0.9, 0.2, 1.3):
                x.bar((w + s * 0.25, y - 0.2, a), (w + s * 0.25, y - 0.2, b), 0.46, 0.08, m["hole"], o, tones=[0.4, 0.4])
                x.bar((w + s * 0.38, y + 0.08, a + 0.1), (w + s * 0.38, y + 0.08, b - 0.1), 0.62, 0.14, plain, (s * 0.85, 0.5, 0), tones=[1.25, 1.25])
        if s < 0:                                                             # the door before the fire's
            d = lambda z, y, e=0.24: V((w - e, y, z))
            plate(x, [d(*q) for q in ((-4.3, -1.55), (-8.1, -1.55), (-8.1, 1.65), (-4.3, 1.65))], o, 0.22, brown, edge=0.6)
            for y in (-0.95, 1.05):
                x.turned(d(-4.05, y - 0.45, 0.42), "+y", [(0, 0.24), (0.9, 0.24)], raw, 7)
                x.bar(d(-4.1, y, 0.52), d(-6.2, y, 0.52), 0.6, 0.14, iron, o, tones=[1.1, 1.0])
                rivets(x, m, d(-4.4, y, 0.59), d(-6.1, y, 0.59), 2, o)
            x.pipe([d(-7.5, -0.5, 0.42), d(-7.5, -0.5, 0.95), d(-7.5, 0.7, 0.95), d(-7.5, 0.7, 0.42)], 0.14, raw, 6, 0.25, 2)
    # before the front hoop
    lean = V((0, FACE_TOP - LOW, -0.8)).normalized()
    out = V((1, 0, 0)).cross(lean)
    f = Frame(V((0, 0.2, FACE - 0.8 * (0.2 - LOW) / (FACE_TOP - LOW))) + out * 0.62, out, lean)
    plate(x, [f.p(*q) for q in ((-4.4, -2.0), (4.4, -2.0), (4.6, 1.5), (3.6, 2.35), (-3.6, 2.35), (-4.6, 1.5))], out, 0.26, brown)
    for u in (-2.6, 2.6):
        flat(x, [f.p(u, *q) for q in ((-2.5, 0.34), (2.35, 0.34), (2.55, 0.1), (2.55, -0.8), (2.4, -1.15))], 0.8, 0.16, iron, tone=1.1)
        clip(x, m, (u, LOW + 0.05, BUMPER), "+x", 0.62)
        x.bar((u, LOW + 0.65, BUMPER - 0.2), f.p(u, -1.9, 0.4), 0.8, 0.2, iron, out)
        rivets(x, m, f.p(u, -1.6, 0.42), f.p(u, 2.0, 0.42), 3, out)
    return [x.done()]


def skirts(m):
    """The armour plates' covers over the rear wheels, corrugated iron hung on their edges before the tyre: a part of its own, as paddle and balloon tires
    leave no room for it. Each lies on two bent tubes, from the second hoop's leg and from the stay's foot, clear of the off-road tyre with the springs
    pressed home and of the flanges on the left stay."""
    x = Mould("skirts")
    for s in (-1, 1):
        fold(x, [V((s * 11.05, y, z)) for y, z in ((-0.1, -12.3), (2.25, -14.8), (2.25, -19.6), (-0.1, -22.1))], (s, 0, 0), 4.7, 0.22, m["plain"])
        clip(x, m, (s * WIDE, 1.2, BACK), "+y", RAIL)
        tube(x, m, [(s * WIDE, 1.2, BACK), (s * (WIDE + 0.45), 1.7, -14.9), (s * 12.7, 1.7, -14.9)], 0.3, 0.8)
        tube(x, m, [(s * WIDE, stay(-20.2), -20.2), (s * (WIDE + 0.45), 1.7, -19.5), (s * 12.7, 1.7, -19.5)], 0.3, 0.8)
        for q in (-14.9, -19.5):
            for u in (9.2, 12.0):
                x.rivet((s * u, 2.26, q), "+y", m["raw"], 0.26, 1.15)
        f = Frame((s * 12.9, 0, REAR[2]), (s, 0, 0))
        wk._corrugated(x, f, 9.2, 5.0, m["sheet"], top=lambda u: 1.98 - max(0.0, abs(u) - 2.4) * 0.94, low=lambda u: -2.7 + max(0.0, abs(u) - 2.8) * 0.75)
        for u in (-2.0, 2.0):
            x.box(f, 0.8, 1.2, 0.16, m["iron"], 0.0, z=0.42, u=u, v=1.6, tone=1.1)
            x.rivet(f.p(u, 1.3, 0.58), f.out, m["raw"], 0.26, 1.15)
    return [x.done()]


# --- all of it --------------------------------------------------------------------------------------------------------------------------------

def stock(m):
    """The stock tyres, for the picture: the game draws them from their slot."""
    x = Mould("wheels")
    for (hx, hy, hz), r, w in ((FRONT, 3.7, 1.36), (REAR, 4.43, 1.78)):
        for s in (-1, 1):
            x.turned((s * hx, hy, hz), "+x", [(-w, r * 0.62), (-w, r * 0.9), (-w * 0.72, r), (w * 0.72, r), (w, r * 0.9), (w, r * 0.62)], m["rubber"], 24)
    return [x.done()]


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT}/{folder}", exist_ok=True)
    reset()
    m = materials("cream", "lead")
    m["lead"]["tint"], m["flange"]["tint"], m["frame"]["tint"] = (0.50, 0.505, 0.51), (0.315, 0.285, 0.26), (0.229, 0.208, 0.188)
    m["accent"]["tint"] = (0.315, 0.245, 0.172)
    m["blue"] = T("Blue", "Scratch_C_13.dds", 13, "Scratch_C_13_n.dds", rough=0.85, tint=(0.30, 0.31, 0.312))
    m["lagging"] = T("Lagging", "Tiling_Cloth_diffuse.dds", 9, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.66, 0.70, 0.74))
    m["plain"] = T("Plain", "Scratch_C_45.dds", 18, "Scratch_C_45_n.dds", rough=0.8, metal=0.2, tint=(0.262, 0.243, 0.222))
    m["sheet"]["tint"] = (0.42, 0.352, 0.338)
    m["brown"] = T("Brown", "Corrosion_C_12.dds", 15, "Corrosion_C_12_n.dds", rough=0.9, metal=0.1, tint=(0.232, 0.2, 0.178))
    m["coal"] = T("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197))
    parts = []
    for part, seed in ((frame, 4), (boiler, 5), (nose, 6), (floor, 7), (helm, 12), (cradle, 11), (axles, 8), (firebox, 9), (steam, 14), (water, 15), (bunker, 16), (scuttle, 17), (details, 10)):
        reseed(seed)
        parts += part(m)
    used = finish("body", parts, f"{OUT}/meshes/madbeep_knot_body.mesh", "madbeep_knot_", low=-8, high=4, samples=SAMPLES)
    car = bpy.data.objects["body"]
    kits = [
        ("seats", bench, 21), ("cargo", chest, 22), ("gunmount", turret, 23), ("armour_scrap", scrap, 24), ("armour_plates", plates, 25), ("armour_skirts", skirts, 26)]
    for name, part, seed in kits:
        reseed(seed)
        used += finish(name, part(m), f"{OUT}/meshes/madbeep_knot_{name}.mesh", "madbeep_knot_", low=-8, high=4, samples=SAMPLES)
        bpy.data.objects[name].hide_render = True                             # the car shades each of them, they don't shade each other
    write_tiled_materials(f"{OUT}/materials/madbeep_knot_body.material", "madbeep_knot_", used, OUT)
    if PICTURE:
        picture([car], PICTURE, stock(m), beneath=[suspension_frame([(z, x - w, y) for (x, y, z), w in ((FRONT, 1.36), (REAR, 1.78))])])


main()
