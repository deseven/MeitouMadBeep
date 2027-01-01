"""Builds the Well in Blender (headless) and writes the game meshes: the drillers' wellhead that flies by steam (rigkit.py), all of it pipe. One upright line and
one lying one make it, and they meet in a casting on three bent legs. Upright: the drill bit drawn up into the gear case, the wellhead's column with its main
valve and its cross, on top of it the rotor. Lying: a long pipe that carries the boiler, a riveted ball over an upright firebox, and the chimney, then climbs to the
small rotor, narrower from joint to joint. Under it hang two thinner pipes side by side. They hold the water's tank, a drum under the seat before the column, and
behind the column the open steam engine (build_steam.py's meshes, placed by Well.cs), in line with the gears that turn the rotor; on its right is the bunker, whose
screw feeds the fire. Then they go on along the tail with fins, where the used steam turns to water again. The pilot sits before the column between the two front legs.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_well.py -- <textures dir> <out dir> [--count] [--picture <png>]

Writes madbeep_well_body.mesh, madbeep_well_screw.mesh, madbeep_well_armour_scrap.mesh, madbeep_well_rotor.mesh, madbeep_well_rotor_long.mesh,
madbeep_well_tailrotor.mesh and madbeep_well_well.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the physics box's middle), the ground at
rest at y -11.2. HUB, TAIL, SEAT, FEET, SHAFT, SIZE, FEED, WATER, BIN, the chimney's mouth and the condenser's vent are Well.cs's.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigkit as wk
import steamkit
from blendkit import B, PICTURE, picture, reset, tiled_material as T_, write_tiled_materials
from rigkit import *

TEXTURES, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
PREFIX = "madbeep_well_well_"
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

reset()
reseed(4)
m = materials("cream", "lead")
m["coal"] = T_("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197))
NECK = V((0, KEEL, TREE))


def chance(seed, past):
    """The kit's chance (reseed), past numbers after its start: a part that begins with its own has the same wear whatever is built before it."""
    reseed(seed)
    wk.RNG.getrandbits(32 * past)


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


# --- what it stands on ------------------------------------------------------------------------------------------------------------------------

def foot(x, at, leg):
    """A round shoe under a ball at the leg's end: its rim is off the ground, so on a slope it doesn't dig in. leg: the way up the leg."""
    x.turned(at, UP, [(0, 0.7), (0.1, 1.35), (0.42, 2.0), (0.85, 2.3), (1.15, 2.3), (1.32, 2.05), (1.32, 1.35), (1.75, 1.3), (1.95, 1.05)], m["flange"], 14, (True, True), tones=[0.5, 0.6, 0.8, 1.2, 1.35, 1.15, 0.7, 1.15, 1.0])
    ball = at + UP * 2.3
    x.turned(ball, leg, [(-0.95, 0.4), (-0.6, 0.85), (0.0, 1.08), (0.55, 0.9), (0.75, 0.72)], m["raw"], 10, (False, False), tones=[0.6, 0.9, 1.15, 1.0, 0.7])
    x.turned(ball, leg, [(0.6, 0.95), (0.95, 1.12), (1.5, 1.12), (1.62, 0.8)], m["flange"], 10, (True, False), tones=[0.8, 1.2, 1.3, 0.9])
    return ball


def front_leg(f):
    """The way of a front leg's pipe from the casting to its shoe at f, bent at the knee; the directions of its two ends."""
    knee = NECK + V((f.x, 0, f.z - TREE)) * 0.68 + UP * 0.8
    out, down = (knee - NECK).normalized(), (f + UP * 2.3 - knee).normalized()
    return bent([NECK + out * 1.5, knee, f + UP * 2.3 - down * 0.9], 4.4, 6), out, down


def legs():
    x = Mould("legs")
    for f in FEET[:2]:
        way, out, down = front_leg(f)
        foot(x, f, -down)
        run(x, way, (R, 0.84))
        x.turned(NECK, out, [(1.2, 1.95), (2.1, 1.75), (2.9, 1.4), (3.3, R)], m["lead"], 12, (False, False), tones=[0.8, 1.0, 1.1, 0.9])     # the casting's branch
        collar(x, NECK + out * 3.75, out, R)
    f = FEET[2]
    top = V((0, KEEL, CROSS))
    down = (f + UP * 2.3 - top).normalized()
    ball = foot(x, f, -down)
    run(x, [top + down * 1.0, top + down * 5, ball - down * 0.9], (R, 0.84))
    x.turned(top, down, [(0.6, 1.55), (1.5, 1.5), (2.0, R)], m["lead"], 12, (False, False), tones=[0.8, 1.1, 0.9])
    collar(x, top + down * 2.5, down, R)
    return [x.done()]


# --- the lying pipe ---------------------------------------------------------------------------------------------------------------------------

def tail():
    x = Mould("tail")
    x.turned(NECK, -AHEAD, [(1.2, 1.95), (2.1, 1.75), (2.9, 1.4), (3.3, R)], m["lead"], 12, (False, False), tones=[0.8, 1.0, 1.1, 0.9])
    collar(x, (0, KEEL, TREE - 4.6), AHEAD, R)
    run(x, [(0, KEEL, TREE - 1.8), (0, KEEL, 2), (0, KEEL, -5), (0, KEEL, CROSS)], R)
    x.turned((0, KEEL, CROSS), AHEAD, [(-1.9, R), (-1.55, 1.4), (1.55, 1.4), (1.9, R)], m["lead"], 12, (False, False), tones=[0.8, 1.15, 1.1, 0.8])
    # behind the cross as drill pipe is: each length thinner, screwed into the last with a thick joint
    ends, thick = (CROSS - 1.0, -23.6, -31.2, TAIL.z), (0.92, 0.8, 0.68)
    for i, r in enumerate(thick):
        a, b = ends[i:i + 2]
        n = max(3, round((a - b) / 2.4))
        run(x, [keel(a + (b - a) * k / n) for k in range(n + 1)], r, 11)
        if i < 2:
            x.turned(keel(b), uphill(b), [(-1.5, r), (-1.1, r + 0.27), (-0.05, r + 0.27), (0.0, r + 0.15), (0.05, r + 0.24), (0.95, r + 0.24), (1.3, thick[i + 1])], m["raw"], 11, (False, False), tones=[0.8, 1.2, 1.0, 0.4, 1.0, 1.25, 0.8])
    # the small rotor's gear case, its shaft to the left, and the pipe's end behind it: a bit
    c, d = V((0, TAIL.y, TAIL.z)), uphill(TAIL.z + 0.2)
    x.turned(c, LEFT, [(-1.15, 0.45), (-1.0, 0.95), (-0.4, 1.22), (0.4, 1.22), (0.95, 0.95), (1.15, 0.62), (1.75, 0.55)], m["iron"], 10, (True, True), tones=[0.9, 1.2, 1.1, 1.1, 1.2, 0.8, 1.1])
    x.turned(c, d, [(-1.7, 0.7), (-1.2, 1.0), (-0.6, 1.0)], m["iron"], 10, (False, False), tones=[0.8, 1.2, 1.0])
    x.oil.append((c, 1.6))
    return [x.done()] + bit("tailbit", m, c + d * 0.6, d, 1.3)


def cradle():
    """What hangs under the lying pipe: two lengths of pipe side by side, from the tank under the seat back past the fire and up beside the cross fitting, held by
    a pipe from the casting before the engine and a yoke round the lying pipe behind the fire. On them lie the engine's two bearers and the irons under the ash pan."""
    x = Mould("cradle")
    for k in (-1, 1):
        path = log(k)
        run(x, path, LOG_R, 9, mat=m["burnt"], tones=[0.55 + 0.25 * abs(math.sin(i * 1.7)) for i in range(len(path))])
        drop = bent([(k * 1.3, KEEL - 0.6, 8.5), (k * LOG_X, KEEL - 1.3, 8.5), (k * LOG_X, LOG, 8.5)], 1.7, 4)
        run(x, drop, LOG_R, 9, mat=m["burnt"], tones=[0.6 + 0.2 * abs(math.sin(i * 1.3)) for i in range(len(drop))])
        for z, long in ((8.5, 0.85), (SHAFT.z + 2.7 * SIZE, 0.5), (SHAFT.z - 2.7 * SIZE, 0.5), (BALL.z + 1.8, 0.45), (BALL.z - 1.8, 0.45)):
            x.turned((k * LOG_X, LOG, z), AHEAD, [(-long, LOG_R), (-long, LOG_R + 0.17), (long, LOG_R + 0.17), (long, LOG_R)], m["frame"], 9, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
    top = SHAFT.y - 1.8 * SIZE                                                # the underside of the engine's bed
    for z in (SHAFT.z + 2.7 * SIZE, SHAFT.z - 2.7 * SIZE):                    # the bearers: channel irons, their backs up
        for w, y, h in ((0.85, -0.14, 0.28), (0.24, -0.58, 0.62)):
            x.bar((-LOG_X - 0.3, top + y, z), (LOG_X + 0.3, top + y, z), w, h, m["frame"], tones=[1.25, 1.25])
    for z in (BALL.z + 1.8, BALL.z - 1.8):
        x.bar((-LOG_X - 0.3, PAN - 0.13, z), (LOG_X + 0.3, PAN - 0.13, z), 0.7, 0.26, m["frame"], tones=[1.2, 1.2])
    return [x.done()]


def log(k):
    """The way of the lower pipe on that side, as far as the condenser."""
    return bent([(k * LOG_X, LOG, 15.0), (k * LOG_X, LOG, -9.8), (k * 2.1, KEEL + 0.1, -11.5), flank(k, FINS[0])], [1.9, 1.5], 4)


def flank(k, z):
    """The finned pipe's middle on that side of the tail at z: the farther back, the higher over it, so that the water runs down."""
    return keel(z) + LEFT * k * 1.9 + LEFT.cross(uphill(z)) * (0.5 + 0.7 * (z - FINS[0]) / (FINS[1] - FINS[0]))


def condenser():
    """What turns the used steam to water again under the rotor's wind: the two lower pipes go on along the tail, one on either side of it, with a fin at every
    half unit, and end in a small drum across it. The steam comes up the left one, the water runs down the right one to the tank; what stays steam leaves by the
    vent on the drum. Two yokes round the tail hold them."""
    x, r, big = Mould("condenser"), 0.34, 0.72
    n = lambda z: LEFT.cross(uphill(z))
    c = keel(FINS[1] - 0.9) + n(FINS[1] - 0.9) * 1.45
    for k in (-1, 1):
        zs = [FINS[0] + (FINS[1] - FINS[0]) * i / 6 for i in range(7)]
        way = [flank(k, z) for z in zs]
        run(x, way + [V((way[-1].x, c.y - 0.1, c.z))], r, 8, mat=m["lead"])
        x.turned(way[0], way[1] - way[0], [(-0.5, LOG_R), (-0.3, LOG_R + 0.16), (0.25, LOG_R + 0.16), (0.5, r)], m["iron"], 9, (False, False), tones=[0.7, 1.1, 1.2, 0.8])
        fins = round((way[-1] - way[0]).length / 0.52)
        for i in range(2, fins):
            z = FINS[0] + (FINS[1] - FINS[0]) * i / fins
            if abs(z - YOKE) > 0.45:
                x.turned(flank(k, z), uphill(z), [(-0.05, r * 0.9), (-0.05, big), (0.05, big), (0.05, r * 0.9)], m["raw"], 10, (False, False), tones=[0.6, 1.1, 1.35, 0.6], shade=wk._off(0.1))
    for z, thick in ((FINS[0] + 0.35, 0.92), (YOKE, 0.92)):
        d, o = uphill(z), keel(z)
        clip(x, o, d, thick, 0.3, sides=11)
        for k in (-1, 1):
            q = flank(k, z)
            side = (q - o).normalized()
            x.bar(o + side * (thick + 0.1), q - side * 0.25, 0.5, 0.2, m["frame"], d.cross(side), tones=[1.1, 1.1])
            clip(x, q, d, LOG_R + 0.04 if z > FINS[0] else r, 0.3)                 # the front one over the pipe's sleeve
    # the drum they end in, strapped to the tail, its vent
    x.turned(c, LEFT, [(-2.62, 0.2), (-2.6, 0.45), (-2.4, 0.62), (2.4, 0.62), (2.6, 0.45), (2.62, 0.2)], m["lead"], 12, tones=[0.9, 1.1, 1.0, 1.0, 1.1, 0.9])
    for k in (-1, 1):
        x.turned(c + LEFT * k * 1.9, LEFT, [(-0.55, 0.6), (-0.55, 0.72), (0.55, 0.72), (0.55, 0.6)], m["iron"], 12, (False, False), tones=[0.7, 1.1, 1.1, 0.7])
    z = FINS[1] - 0.9
    d, o = uphill(z), n(z)
    round_ = [(0.86 * math.sin(a), 0.86 * math.cos(a)) for a in (math.radians(20 - 220 * i / 6) for i in range(7))]
    x.loft([[keel(z) + o * a + LEFT * b + d * w for a, b in round_ + [(1.7, -0.8), (2.14, -0.5), (2.14, 0.5), (1.7, 0.8)]] for w in (-0.2, 0.2)], m["frame"], (False, False), tones=[1.0, 1.0])
    x.turned(c + UP * 0.5, UP, [(0, 0.34), (0.22, 0.34), (0.26, 0.2), (1.0, 0.2), (1.02, 0.36), (1.3, 0.3), (1.32, 0.2)], m["accent"], 8, (False, True), tones=[0.8, 1.2, 0.9, 1.0, 0.8, 1.2, 1.2])
    return [x.done()]


# --- the upright line -------------------------------------------------------------------------------------------------------------------------

def column():
    chance(4, 712)
    x, at = Mould("column"), V((0, 0, TREE))
    x.turned(NECK, UP, [(-2.35, 1.1), (-2.1, 1.75), (-1.3, 2.15), (1.1, 2.15), (2.0, 1.75), (2.35, T)], m["lead"], 14, tones=[0.7, 0.85, 1.0, 1.08, 1.15, 0.9])      # where the four pipes meet
    x.oil.append((NECK - UP * 2.0, 2.4))
    # the gear case under it: the engine's shaft comes in behind, the bit's rod runs down through it
    case = V((0, SHAFT.y, TREE))
    x.turned(case, UP, [(-1.55, 1.42), (-1.95, 1.42), (-1.95, 1.72), (-1.5, 1.95), (1.0, 1.95), (1.4, 1.65), (1.55, 1.12)], m["iron"], 14, (False, False), tones=[0.35, 1.1, 1.4, 1.5, 1.45, 1.6, 1.2])
    x.turned(at, UP, [(SHAFT.y + 1.4, 1.0), (KEEL - 2.0, 1.0)], m["lead"], 10, (False, False), tones=[0.9, 0.8])
    collar(x, (0, (SHAFT.y + 1.5 + KEEL - 2.3) / 2, TREE), UP, 1.0, 0.5, 0.2, 6, 10)
    x.turned(case, -AHEAD, [(1.5, 1.4), (2.3, 1.15), (2.45, 1.15), (2.45, 1.5), (2.74, 1.5)], m["iron"], 12, (False, True), tones=[1.0, 1.3, 0.8, 1.5, 1.6])
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        x.bolt(case + V((math.cos(a) * 1.62, 1.12, math.sin(a) * 1.62)), UP, m["raw"], 0.2)
    x.oil.append((case - UP * 1.4, 2.4))
    # the neck, the main valve with its wheel on the right and a blind flange on the left
    main = at + UP * 8.75
    x.turned(at, UP, [(KEEL + 2.2, T), (6.3, T)], m["lead"], 12, (False, False), tones=[1.0, 1.0])
    collar(x, (0, KEEL + 2.7, TREE), UP, T, studs=8)
    x.turned(main, UP, [(-2.6, T), (-2.2, T + 0.12), (-1.7, 1.7), (-1.05, 2.12), (-0.35, 2.28), (0.35, 2.28), (1.05, 2.12), (1.7, 1.7), (2.2, T + 0.12), (2.6, T)], m["lead"], 14, tones=[0.7, 0.85, 0.95, 1.0, 1.05, 1.08, 1.1, 1.05, 0.95, 0.8])
    for k in (-1, 1):
        collar(x, main + UP * k * 2.6, UP, T, studs=8)
    x.turned(main, -LEFT, [(1.5, 1.6), (2.45, 1.25), (2.6, 1.25), (2.6, 1.85), (2.95, 1.85), (3.1, 0.7), (4.1, 0.5)], m["lead"], 12, (False, True), tones=[0.75, 0.9, 0.75, 1.2, 1.3, 0.85, 1.05])
    for i in range(6):
        a = math.tau * i / 6
        x.rivet(main - LEFT * 2.95 + V((0, math.cos(a), math.sin(a))) * 1.5, -LEFT, m["raw"], 0.22)
    x.turned(main, -LEFT, [(4.0, 0.24), (5.0, 0.24)], m["raw"], 6)
    handwheel_(x, main - LEFT * 4.6, -LEFT, 2.3, 18)
    x.turned(main, LEFT, [(1.5, 1.6), (2.4, 1.2), (3.1, 1.2)], m["lead"], 12, (False, False), tones=[0.8, 1.05, 1.0])
    collar(x, main + LEFT * 3.2, LEFT, 1.2, 0.62, 0.22, 8, 12, True)
    x.oil.append((main - LEFT * 2.8, 1.8))
    # the cross: a blind arm on the left, the boiler's line behind, the shaft's gland on top
    c = at + UP * 13.35
    x.turned(at, UP, [(11.2, T), (12.0, T)], m["lead"], 12, (False, False))
    x.turned(c, UP, [(-1.55, T), (-1.2, 1.68), (0.95, 1.68), (1.35, 1.3)], m["lead"], 12, (True, True), tones=[0.8, 1.05, 1.15, 0.9])
    x.turned(c, LEFT, [(1.3, 1.05), (2.0, 0.8), (3.1, 0.8)], m["lead"], 9, (False, False), tones=[0.8, 1.05, 1.0])
    collar(x, c + LEFT * 3.2, LEFT, 0.8, 0.5, 0.2, 6, 9, True)
    x.turned(c, -AHEAD, [(1.3, 0.95), (2.0, 0.6)], m["lead"], 9, (False, False), tones=[0.8, 1.05])
    x.turned(at, UP, [(14.6, 1.72), (14.9, 1.72), (14.95, 1.3), (15.5, 1.0), (15.55, 0.7)], m["flange"], 12, (True, False), tones=[0.7, 1.3, 1.0, 1.2, 0.8])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.bolt(at + V((math.cos(a) * 1.48, 14.9, math.sin(a) * 1.48)), UP, m["raw"], 0.2)
    x.turned(at, UP, [(15.4, 0.55), (HUB.y - 0.3, 0.55)], m["raw"], 10, (False, False), tones=[0.9, 1.2])
    x.turned(at, UP, [(16.0, 0.6), (16.0, 1.45), (16.35, 1.45), (16.35, 0.6)], m["raw"], 12, (False, False), tones=[0.6, 1.0, 1.3, 0.9])     # the ring that tilts the blades
    for i, (dx, a, b) in enumerate(((1.95, 1.3, 1.9), (2.3, 1.45, 2.1), (2.65, 1.2, 1.8))):       # a coil of rope over the blind arm
        o = c + V((dx, 0.8 + 0.2 - b, 0.12 * (i - 1)))
        cord(x, [o + V((0, math.cos(math.tau * q / 10) * b, math.sin(math.tau * q / 10) * a)) for q in range(10)], 0.21, True)
    x.oil.append((c + UP * 1.4, 2.0))
    reseed(6)                                                                 # a chance that leaves all five strokes readable
    return [x.done()] + mark("tally", m, Frame(main + LEFT * 3.42, LEFT), "tally", 2.7, 2.4, lift=0.05) + bit("bit", m, (0, SHAFT.y - 0.05, TREE), "-y", 1.25)


# --- the boiler -------------------------------------------------------------------------------------------------------------------------------

def seam(x, way, n, pitch=0.62, half=0.42, high=0.09, tone=1.0):
    """The strip over the joint of two of the ball's plates, a row of rivets on either side of it. way: the direction from the ball's middle at a share of its
    length, of n pieces."""
    at = [way(i / n).normalized() for i in range(n + 1)]
    sides = [d.cross(at[min(i + 1, n)] - at[max(i - 1, 0)]).normalized() for i, d in enumerate(at)]
    if (at[0] - at[-1]).length < 1e-4:
        sides[0] = sides[-1] = at[0].cross(at[1] - at[-2]).normalized()
    x.loft([[BALL + d * (BALL_R + h) + s_ * half * a for a, h in ((-1, -0.05), (1, -0.05), (0.84, high), (-0.84, high))] for d, s_ in zip(at, sides)], m["paint"], (False, False), skip=(0,), points=[0.55, 0.55, 0.9, 0.9], tones=[tone * wk._off(0.05) for _ in at], place=(RNG.random(), 0.35))
    many = round(sum((b - a).length for a, b in zip(at, at[1:])) * BALL_R / pitch)
    for i in range(many):
        q = (i + 0.5) / many * n
        j = min(int(q), n - 1)
        d, s_ = at[j].lerp(at[j + 1], q - j).normalized(), sides[j].lerp(sides[j + 1], q - j)
        for k in (-1, 1):
            x.rivet(BALL + d * (BALL_R + high - 0.01) + s_ * k * half * 0.5, d, m["paint"], 0.15, 0.95)


def boiler():
    """The round boiler: two halves of thick plates riveted over their joints and bolted together at a lip, on a saddle before and one behind on the lying pipe and
    on the two flues that come up from the fire on either side of it. On its lid the safety valve, which a weight on a lever keeps shut; on its left its gauge glass
    and its pressure gauge; its line over to the column, and the water's into its belly with a cock."""
    x, c, r, sides, rows = Mould("boiler"), BALL, BALL_R, 30, 14
    turns = [math.radians(-78 + 158 * j / rows) for j in range(rows + 1)]
    round_ = lambda a, b: V((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))           # a: round from the left ahead, b: up

    tall = math.pi * r * 1.02
    places = lambda u, v: (0.31 + u / sides * 2, 0.96 - (turns[-1] - (turns[0] + (turns[-1] - turns[0]) * v / rows)) * r / tall)
    g = wk._Round([[c + round_(math.tau * (i + 0.25) / sides, a) * r for i in range(sides)] for a in turns], places, [0.62 + 0.4 * min(1, 1.3 * j / rows) for j in range(rows + 1)])
    down = [("v", u, half, [0.0 if j <= end else 0.4 + 0.5 * (j - end) / (rows - end) for j in range(rows + 1)]) for u, half, end in ((8.0, 0.25, 9), (17.0, 0.3, 8), (26.0, 0.2, 10))]
    g.wall(x, m["paint"], down)
    x.turned(c - UP * r * 0.99, UP, [(0.0, 0.2), (0.1, 1.15)], m["paint"], 12, (True, False), tones=[0.5, 0.5])
    for i in range(6):                                                        # its plates: six round the middle above and below, a dished one on top
        a = math.tau * i / 6
        seam(x, lambda t: round_(a, math.radians(2 + 45 * t)), 5)
        seam(x, lambda t: round_(a, math.radians(-2 - (38 if i % 3 == 0 else 50) * t)), 5, tone=0.95)
    seam(x, lambda t: round_(math.tau * t, math.radians(50)), 24, 0.66)
    x.turned(c, UP, [(-0.2, r * 0.97), (-0.2, r + 0.4), (-0.03, r + 0.4), (0.0, r + 0.28), (0.03, r + 0.4), (0.2, r + 0.4), (0.2, r * 0.97)], m["flange"], sides, (False, False), tones=[0.6, 1.1, 1.0, 0.4, 1.1, 1.35, 0.9])
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        for k in (-1, 1):
            x.rivet(c + V((math.cos(a) * (r + 0.2), k * 0.2, math.sin(a) * (r + 0.2))), (0, k, 0), m["raw"], 0.2, 1.2)
    for k in (-1, 1):                                                         # the saddles
        z = c.z + k * 2.55
        x.turned((0, KEEL, z), AHEAD, [(-0.5, R), (-0.5, R + 0.2), (0.5, R + 0.2), (0.5, R)], m["frame"], 12, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        us = [-1.3, -0.65, 0.0, 0.65, 1.3]
        x.loft([[onto((u, 0, z + w), UP, -0.03) for u in us] + [V((0.75, KEEL + 0.9, z + w)), V((-0.75, KEEL + 0.9, z + w))] for w in (-0.3, 0.3)], m["frame"], points=[1.2, 1.0, 1.0, 1.0, 1.2, 0.9, 0.9])
    # the lid, and on it the safety valve
    wk._manhole(x, m, Frame(c + UP * r * 0.965, UP), 0.95, 0.42, bolts=6, handle=False)
    p, d = c + UP * (r * 0.965 + 1.2), V((-0.8, 0, -0.6))
    x.turned(p, UP, [(0, 0.5), (0.14, 0.5), (0.17, 0.3), (0.42, 0.3), (0.46, 0.44), (0.7, 0.44), (0.76, 0.16), (1.02, 0.13)], m["accent"], 9, (False, True), tones=[0.7, 1.1, 0.8, 0.9, 1.1, 1.25, 1.0, 1.2])
    x.bar(p - d * 0.46 + UP * 0.05, p - d * 0.46 + UP * 1.2, 0.2, 0.3, m["iron"], d)
    x.bar(p - d * 0.66 + UP * 1.1, p + d * 2.0 + UP * 1.1, 0.15, 0.26, m["raw"])
    x.turned(p + d * 1.7 + UP * 1.1, d, [(-0.34, 0.36), (-0.27, 0.46), (0.27, 0.46), (0.34, 0.36)], m["iron"], 10, tones=[1.2, 1.0, 1.0, 1.2])
    # the gauge glass
    d = V((0.94, 0, 0.34)).normalized()
    ends = [(c + d * r * 0.86 + UP * h, c + d * (r + 0.72) + UP * h) for h in (-2.3, 2.3)]
    for a, b in ends:
        run(x, [a, b], 0.2, 6, (False, True), m["raw"])
        x.turned(b - UP * 0.4, UP, [(0, 0.3), (0.8, 0.3)], m["raw"], 6, tones=[0.9, 1.3])
    lo, hi = ends[0][1], ends[1][1]
    x.turned(lo, UP, [(0.3, 0.19), ((hi - lo).length * 0.45, 0.19)], m["glass"], 6, (False, False), tones=[(0.62, 0.78, 0.9)] * 2)
    x.turned(lo, UP, [((hi - lo).length * 0.45, 0.19), ((hi - lo).length - 0.3, 0.19)], m["glass"], 6, (False, False), tones=[1.6, 1.6])
    # the pressure gauge on its bent pipe
    d = round_(math.radians(40), math.radians(22))
    a, b = c + d * r * 0.98, c + d * (r + 0.75)
    f = Frame(b + UP * 1.15, V((d.x, 0.12, d.z)))
    run(x, bent([a, b, f.at - UP * 0.6], 0.45, 3), 0.13, 6, mat=m["raw"])
    x.turned(f.at, f.out, [(-0.3, 0.55), (-0.2, 0.72), (0.14, 0.72), (0.16, 0.82), (0.3, 0.8), (0.3, 0.64), (0.22, 0.62)], m["raw"], 12, (True, True), tones=[0.8, 1.0, 0.9, 1.2, 1.35, 1.1, 0.7], caps_mat=(None, m["paint"]), caps_tone=(1.0, 1.1))
    x.bar(f.p(0.12, -0.12, 0.25), f.p(-0.36, 0.34, 0.25), 0.1, 0.05, m["hole"], f.out)
    # the line to the column, its valve
    a = math.radians(33)
    s = c + V((0, math.cos(a), math.sin(a))) * r
    o = (s - c).normalized()
    x.turned(s - o * 0.3, o, [(0, 1.15), (0.5, 1.15), (0.6, 0.8)], m["flange"], 9, (False, True), tones=[0.7, 1.2, 1.2])
    y = 13.35
    corner = s + o * ((y - s.y) / o.y)
    run(x, bent([s, corner, V((0, y, TREE - 1.6))], 1.0, 4), 0.5, 8)
    wk._valve(x, m, (0, y, 4.2), AHEAD, 0.5, (-0.62, 0.78, 0), 1.45, 0.35)
    # the water's, out of the right one of the lower pipes, its cock towards whoever stands at the fire's door
    e = V((-0.70, -0.52, 0.49)).normalized()
    s = c + e * r * 0.97
    x.turned(s - e * 0.2, e, [(0, 0.62), (0.45, 0.62), (0.5, 0.36)], m["flange"], 8, (False, True), tones=[0.7, 1.2, 1.1])
    at = V((-LOG_X, -0.2, -3.0))
    run(x, bent([s, s + e * 1.1, V((at.x, s.y - 2.0, at.z)), at, V((at.x, LOG + 0.3, at.z))], [0.6, 0.6, 0.2], 4), 0.24, 8)
    x.turned((at.x, LOG, at.z), UP, [(0.35, 0.5), (0.75, 0.42), (0.8, 0.3)], m["lead"], 8, (False, True), tones=[0.8, 1.1, 1.0])
    wk._valve(x, m, at, UP, 0.42, -LEFT, 1.1, 0.3, False)
    x.oil.append((c + UP * r, 1.7))
    x.soot.append((c - UP * (r + 1.5), 4.5))
    return [x.done()]


def flue(x, k):
    """The flue on that side, from the firebox's lid up into the ball beside the lying pipe: bent plate, an iron riveted round it at both ends."""
    outline = lambda g: [V((k * 2.1 + u, 0, BALL.z + v)) for u, v in rrect(1.7 + 2 * g, 3.1 + 2 * g, 0.7 + g, 2)]
    low = lambda g, y: [p + UP * (FIRE_TOP + y) for p in outline(g)]
    high = lambda lift: [onto(p, UP, lift) for p in outline(0)]
    x.loft([low(0, -0.05), low(0, 1.6), high(1.2), high(-0.06)], m["flange"], (False, False), tones=[0.9, 1.15, 1.05, 0.7])
    x.loft([low(0.34, -0.02), low(0.34, 0.12), low(0.28, 0.17), low(0.0, 0.17)], m["iron"], (False, False), tones=[0.7, 1.1, 1.3, 1.0])
    for p in low(0.17, 0.16)[::2]:
        x.rivet(p, UP, m["raw"], 0.16, 1.2)
    fitted(x, outline, UP)


def firebox():
    """The fire under the ball: a length of wide casing upright on the irons between the lower pipes, with a lid that the two flues stand on, and the ash pan under
    its grate, open all round for the air. Its door, which one reaches from the ground, looks to the right and a little back."""
    x, c = Mould("firebox"), V((0, 0, BALL.z))
    wall, iron = m["flange"], m["iron"]
    x.turned(c, UP, [(GRATE, FIRE_R), (-3.4, FIRE_R), (-1.8, FIRE_R), (FIRE_TOP - 0.3, FIRE_R)], wall, 24, (False, False), tones=[1.05, 1.2, 1.1, 0.95])
    x.turned(c, UP, [(FIRE_TOP - 0.34, FIRE_R), (FIRE_TOP - 0.34, FIRE_R + 0.3), (FIRE_TOP - 0.04, FIRE_R + 0.3), (FIRE_TOP, FIRE_R + 0.26), (FIRE_TOP, 0.1)], iron, 24, (False, True), tones=[0.6, 1.0, 1.3, 1.25, 0.8])
    x.turned(c, UP, [(GRATE - 0.18, 2.9), (GRATE - 0.18, FIRE_R + 0.3), (GRATE + 0.12, FIRE_R + 0.3), (GRATE + 0.12, FIRE_R)], iron, 24, (False, False), tones=[0.5, 1.0, 1.3, 0.8])
    x.turned(c, UP, [(PAN, 2.75), (PAN + 0.12, 2.95), (GRATE - 0.18, 2.95)], wall, 24, (True, False), tones=[0.7, 1.0, 0.7])
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        o = V((math.cos(a), 0, math.sin(a)))
        x.rivet(c + o * (FIRE_R + 0.15) + UP * (GRATE + 0.11), UP, m["raw"], 0.2, 1.2)
        x.rivet(c + o * (FIRE_R + 0.15) + UP * (FIRE_TOP - 0.01), UP, m["raw"], 0.2, 1.2)
        f = Frame(c + o * 2.9 + UP * ((PAN + GRATE) / 2 - 0.05), o)
        x.box(f, 0.95, 0.36, 0.09, m["hole"], 0.0, tone=0.4)
    # the door in its frame: two hinges, three slots for the air, the latch
    o = V((-math.cos(DOOR), 0, -math.sin(DOOR)))
    f = Frame(c + o * (FIRE_R - 0.5) + UP * -2.95, o)
    x.rect(f, 3.0, 2.6, [(0.0, 0.0), (0.72, 0.0), (0.78, -0.08)], iron, 0.35, 1, tones=[0.7, 1.1, 1.3])
    x.rect(f, 2.5, 2.1, [(0.74, 0.0), (1.0, 0.0), (1.06, -0.1)], m["burnt"], 0.3, 1, tones=[0.4, 0.85, 1.05], caps_tone=(1, 0.9))
    for v in (-0.62, 0.62):
        x.bar(f.p(1.45, v, 1.1), f.p(-0.75, v, 1.1), 0.38, 0.13, iron, f.out, tones=[1.1, 1.2])
        x.turned(f.p(1.45, v - 0.3, 1.0), UP, [(0, 0.19), (0.6, 0.19)], m["raw"], 7)
    for u in (-0.5, 0.0, 0.5):
        x.box(f, 0.22, 0.6, 0.03, m["hole"], 0.0, z=1.05, u=u, tone=0.35)
    x.bar(f.p(-0.85, 0.0, 1.1), f.p(-1.55, 0.0, 1.1), 0.28, 0.15, m["raw"], f.out, tones=[1.1, 1.2])
    x.turned(f.p(-1.05, 0.0, 1.1), f.out, [(0, 0.12), (0.45, 0.12), (0.5, 0.2), (0.7, 0.2)], m["raw"], 7)
    x.soot.append((f.p(0, 1.6, 1.0), 2.2))
    for k in (-1, 1):
        flue(x, k)
    # the neck that the screw brings the coal in by, welded on
    r, drum = 0.7, dict(c=c, r=FIRE_R, axis=UP)
    neck = circle((FEED.x, FEED.y, 20), -AHEAD, r)
    mouth_ = [V((p.x, p.y, -2.3)) for p in neck(0)]
    x.loft([[onto(p, -AHEAD, -0.05, **drum) for p in neck(0)], mouth_, [V((p.x, p.y, -2.3)) for p in neck(-0.1)], [V((p.x, p.y, -3.3)) for p in neck(-0.1)]], wall, (False, True), tones=[0.9, 1.2, 1.3, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.3))
    return [x.done()]


def chimney():
    """The chimney over the hind leg, on a blind branch of the cross fitting: the flare with its cage, which catches the sparks; a short flue brings it the smoke
    from the back of the ball."""
    x, foot_, r = Mould("chimney"), V((0, KEEL + 1.6, CROSS)), 0.74
    x.turned((0, KEEL, CROSS), UP, [(0.5, 1.3), (1.75, 1.15), (1.85, 0.75)], m["lead"], 10, (False, False), tones=[0.8, 1.1, 0.8])
    y = 5.15
    up = (FLARE_TOP - foot_).normalized()
    meets = foot_ + up * ((y - foot_.y) / up.y)
    duct = circle((0, y, -20), AHEAD, r)
    x.loft([[onto(p, AHEAD, -0.05) for p in duct(0)]] + [[V((p.x, p.y, z)) for p in duct(0)] for z in (-10.9, meets.z + 0.3)], m["burnt"], (False, False), tones=[0.55, 0.7, 0.55])
    fitted(x, duct, AHEAD, every=2)
    x.turned((0, y, meets.z + r), AHEAD, [(-0.05, r), (0.0, r + 0.2), (0.45, r + 0.2), (0.5, r)], m["iron"], 12, (False, False), tones=[0.7, 1.1, 1.2, 0.8])
    x.soot.append((FLARE_TOP, 7))
    return [x.done()] + flare("flare", m, foot_, FLARE_TOP.y - foot_.y, r, (0, 0, FLARE_TOP.z - foot_.z))


# --- the engine's pipes and what it drives ----------------------------------------------------------------------------------------------------

def steam():
    """The steam's way through the engine: down the column, out of the lying pipe before its first joint and round to the chest's lid; used, out of the chest's end
    and down into the left one of the lower pipes. The crankshaft goes on into the gears under the column, through the case of the chain that drives the screw."""
    x, r = Mould("steam"), 0.36
    a, b = on_engine(0, 2.4, 7.4), on_engine(0, 0.6, 9.3)
    z = TREE - 3.85
    x.turned((0, KEEL, z), LEFT, [(0.6, 0.66), (1.3, 0.62), (1.35, 0.72), (1.6, 0.72), (1.65, r)], m["lead"], 9, (False, False), tones=[0.8, 1.05, 1.2, 1.2, 0.8])
    run(x, bent([(1.5, KEEL, z), (2.9, KEEL, z), (a.x, KEEL, a.z), a + UP * 0.1], [0.9, 1.0]), r, 8)
    x.turned(a, UP, [(0.0, 0.54), (0.16, 0.54), (0.19, r + 0.06), (0.4, r)], m["flange"], 9, (False, False), tones=[0.8, 1.3, 1.0, 0.9])
    x.turned(b, LEFT, [(0.0, 0.54), (0.16, 0.54), (0.19, r + 0.06), (0.4, r)], m["flange"], 9, (False, False), tones=[0.8, 1.3, 1.0, 0.9])
    run(x, bent([b + LEFT * 0.1, b + LEFT * 0.66, (b.x + 0.66, LOG, b.z), (LOG_X + 0.7, LOG, b.z)], [0.5, 0.9]), r, 8)
    x.turned((LOG_X, LOG, b.z), LEFT, [(0.3, 0.55), (0.75, 0.5), (0.8, r)], m["lead"], 9, (False, False), tones=[0.8, 1.1, 0.8])
    for p in (a, b):
        x.oil.append((p, 1.0))
    x.turned((0, SHAFT.y, TREE - 2.95), AHEAD, [(0, 0.3), (0.3, 0.3)], m["raw"], 8, (False, False), tones=[1.1, 1.1])
    drive = case("drive", m, (0, SHAFT.y, 0), (0, FEED.y, FEED.x), 0.62, 1.2, 0.6)        # drawn with its shafts across
    return [x.done()] + moved(drive, 0, 0, TREE - 3.18, 90)


# --- what it lives on -------------------------------------------------------------------------------------------------------------------------

def lump(x, at, r):
    """A lump of coal, its foot buried."""
    ex, ey, w = wk._axes(V((RNG.uniform(-0.5, 0.5), 1, RNG.uniform(-0.5, 0.5))))
    turn = RNG.uniform(0, 6)
    ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / 5) + ey * math.sin(turn + math.tau * i / 5)) * r * g * RNG.uniform(0.75, 1.2) for i in range(5)]
    x.loft([ring(-0.3, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], m["coal"], (False, True), shade=RNG.uniform(0.8, 1.75), caps_tone=(0.6, 1.25), wrap=False)


def coal(x, put, nx, nz, lumps, big):
    """Coal over a square of (u, v), 0 to 1 each, as high as put(u, v): a broken surface with lumps on it."""
    jolt = lambda: V((RNG.uniform(-1, 1), RNG.uniform(-0.6, 0.6), RNG.uniform(-1, 1))) * 0.14
    at = [[put(i / nx, j / nz) + jolt() * (0 < i < nx and 0 < j < nz) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = at[i][j], at[i][j + 1], at[i + 1][j + 1], at[i + 1][j]
            for tri in ((a, b, c), (a, c, d)) if RNG.random() < 0.5 else ((a, b, d), (b, c, d)):
                x.new().face(tri, m["coal"], None, RNG.uniform(0.45, 1.15), UP)
    for i in range(lumps):
        lump(x, put(0.1 + 0.8 * ((i * 0.382 + RNG.uniform(0, 0.15)) % 1), 0.07 + 0.86 * (i + RNG.uniform(0.2, 0.8)) / lumps), RNG.uniform(*big))


def bunker():
    """The bunker on the right of the engine: a bin of sheet whose floor slopes down to the gutter in which the screw lies, heaped with coal under a grating that
    keeps it there in flight, hinged on the side of the lying pipe. Two irons bent round it from below stand on the lower pipe, two hang it from the lying one.
    Behind it the gutter is open as far as the fire's neck."""
    x, sheet_, r = Mould("bunker"), m["other"], 0.68
    (x0, x1), (z0, z1) = BIN
    slope = math.radians(32)
    arc = [V((FEED.x + r * math.cos(a), FEED.y - r * math.sin(a), 0)) for a in ((math.pi / 2 + slope) * i / 5 for i in range(6))]
    low = arc[-1].y + (arc[-1].x - x1) * math.tan(slope)                      # where the floor meets the outer side
    shape = [V((x0, RIM, 0))] + arc + [V((x1, low, 0)), V((x1, RIM, 0))]
    at = lambda z: [p + AHEAD * z for p in shape]
    x.loft([at(z0), at(z0 + 0.5), at((z0 + z1) / 2), at(z1 - 0.5), at(z1)], sheet_, skip=(len(shape) - 1,), points=[1.05, 0.8, 0.7, 0.7, 0.7, 0.7, 0.75, 1.0, 1.1], tones=[1.05, 0.95, 1.0, 0.95, 1.05])
    # its inner sides, as far as one sees them, and the grating's frame on its edge
    inner = lambda y: [V((a, y, b)) for a, b in ((x0 - 0.1, z0 + 0.1), (x0 - 0.1, z1 - 0.1), (x1 + 0.1, z1 - 0.1), (x1 + 0.1, z0 + 0.1))]
    for (a, b), (c, d) in zip(zip(inner(RIM), inner(RIM)[1:] + inner(RIM)[:1]), zip(inner(RIM - 0.6), inner(RIM - 0.6)[1:] + inner(RIM - 0.6)[:1])):
        x.new().face([a, b, d, c], sheet_, None, [0.8, 0.8, 0.4, 0.4], V(((x0 + x1) / 2, RIM, (z0 + z1) / 2)) - (a + b) / 2)
    y, w = RIM + 0.08, 0.3
    for z in (z0 + w / 2, z1 - w / 2):
        x.bar((x0 - 0.03, y, z), (x1 - 0.06, y, z), w, 0.16, m["iron"], tones=[1.15, 1.15])
    for a in (x0 - w / 2 - 0.03, x1 + w / 2 - 0.06):
        x.bar((a, y - 0.01, z0 + w), (a, y - 0.01, z1 - w), w, 0.16, m["iron"], (0, 1, 0), (False, False), tones=[1.15, 1.15])
    bow = lambda t: RIM + 0.14 + 0.72 * math.sin(math.pi * t) ** 0.7
    n = 6
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 0.5) / n
        run(x, [V((x0 - 0.2 + (x1 + 0.1 - x0 + 0.2) * t, bow(t), z)) for t in (0, 0.14, 0.36, 0.64, 0.86, 1)], 0.1, 5, mat=m["raw"], tones=[1.0, 1.1, 1.25, 1.25, 1.1, 1.0])
    for t in (0.27, 0.73):
        run(x, [V((x0 - 0.2 + (x1 + 0.1 - x0 + 0.2) * t, bow(t) + 0.15, z)) for z in (z0 + 0.3, z1 - 0.3)], 0.09, 5, (True, True), m["raw"], [1.15, 1.15])
    for z in (z0 + 0.9, z1 - 0.9):                                            # its two hinges
        x.turned((x0 + 0.06, y + 0.02, z), AHEAD, [(-0.3, 0.14), (0.3, 0.14)], m["raw"], 6, tones=[1.1, 1.1])
    z = (z0 + z1) / 2                                                         # its hasp, a pin through it
    strap(x, [(x1 + 0.1, y + 0.13, z), (x1 - 0.16, y + 0.13, z), (x1 - 0.16, y - 0.75, z)], 0.5, 0.1, AHEAD, m["raw"], 1.1)
    x.turned((x1 - 0.2, y - 0.5, z), -LEFT, [(0, 0.1), (0.3, 0.1)], m["iron"], 6, (False, True), tones=[1.0, 1.3])
    # what carries it
    for z in (z0 + 1.0, z1 - 1.5):
        clip(x, (-LOG_X, LOG, z), AHEAD, LOG_R)
        foot_ = arc[-1].y + (arc[-1].x + LOG_X) * math.tan(slope)
        strap(x, [(-LOG_X, LOG + LOG_R, z), (-LOG_X, foot_ - 0.1, z), (x1 - 0.09, low - 0.05, z), (x1 - 0.09, RIM - 0.25, z)], 0.62, 0.16, AHEAD, tone=1.1)
        for p in ((x1 - 0.16, RIM - 0.5, z), (x1 - 0.16, low + 0.35, z)):
            x.rivet(p, -LEFT, m["raw"], 0.17, 1.2)
    for z in (z0 + 1.75, z1 - 1.5):
        strap(x, [(-R - 0.05, KEEL + 0.5, z), (-R - 0.05, KEEL - 0.45, z), (x0 + 0.09, KEEL - 1.1, z), (x0 + 0.09, RIM - 0.9, z)], 0.6, 0.15, AHEAD, tone=1.1)
        x.bolt((x0 + 0.15, RIM - 0.6, z), LEFT, m["raw"], 0.2)
        x.bolt((-R - 0.1, KEEL + 0.15, z), -LEFT, m["raw"], 0.2)
    # the coal: heaped in the middle, as high as its grating lets it
    put = lambda u, v: V((x0 - 0.12 + (x1 - x0 + 0.24) * u, RIM - 0.25 + 0.72 * (math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.55, z0 + 0.12 + (z1 - z0 - 0.24) * v))
    coal(x, put, 6, 8, 20, (0.24, 0.42))
    # the gutter behind it, and what lies in it between the thread's turns
    ring = lambda q, z: [V((FEED.x + q * math.cos(a), FEED.y - q * math.sin(a), z)) for a in (math.pi * i / 6 for i in range(7))]
    x.loft([ring(r, z) + ring(r - 0.1, z)[::-1] for z in (z0, -0.7, -2.3)], sheet_, (False, False), points=[1.25] + [0.85] * 5 + [1.25, 1.2] + [0.6] * 5 + [1.2], tones=[0.8, 1.0, 0.9])
    coal(x, lambda u, v: V((FEED.x + 0.55 - 1.1 * u, FEED.y - 0.17, z0 - 3.4 * v)), 2, 8, 0, (0, 0))
    x.turned((FEED.x, FEED.y, z0), -AHEAD, [(-0.02, r + 0.25), (0.1, r + 0.25), (0.12, r - 0.1)], m["iron"], 12, (False, False), tones=[0.8, 1.2, 0.8])      # a ring round its way out
    x.turned((FEED.x, FEED.y, z1 - 0.05), AHEAD, [(0, 0.5), (0.13, 0.5), (0.16, 0.24), (0.5, 0.24)], m["iron"], 9, (False, False), tones=[0.8, 1.2, 0.9, 1.0])
    return [x.done()]


def screw():
    """The screw that pushes the coal to the fire, drawn from FEED back, as far as one sees it. Its thread runs back as it turns with its top to the left."""
    x, pitch, n, r0, r1 = Mould("screw"), 1.05, 10, 0.12, 0.5
    x.turned((0, 0, 0.2), -AHEAD, [(0, r0), (4.0, r0)], m["raw"], 7, (False, False), tones=[1.1, 1.1])
    at = lambda i, r, e: V((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), 0.15 - pitch * i / n + e))
    x.new()
    for i in range(round(3.9 / pitch * n)):
        for e, way in ((0.035, 1), (-0.035, -1)):
            x.face([at(i, r0, e), at(i, r1, e), at(i + 1, r1, e), at(i + 1, r0, e)], m["raw"], None, [0.8, 1.2, 1.2, 0.8], AHEAD * way)
        x.face([at(i, r1, -0.035), at(i, r1, 0.035), at(i + 1, r1, 0.035), at(i + 1, r1, -0.035)], m["raw"], None, 1.45, at(i + 0.5, 1, 0) - at(i + 0.5, 0, 0))
    return [x.done()]


def water():
    """The water's tank, a drum across under the seat, which stands on its two hoops: both lower pipes end in its back and hold it, and the right one has its water. On
    its left a wide mouth under a hinged lid and, in the middle of its end, a gauge glass."""
    x, c, r, sides, raw = Mould("water"), WATER, WATER_R, 18, m["raw"]
    half = WATER_HALF
    at = (-half + 0.5, -1.6, 1.6, half - 0.5)
    ring = lambda t: [c + V((t, r * math.cos(math.tau * i / sides), r * math.sin(math.tau * i / sides))) for i in range(sides)]
    places = lambda u, v: (0.1 + (at[int(v)] + (at[min(3, int(v) + 1)] - at[int(v)]) * (v - int(v)) + half) / 18, 0.92 - min(u % sides, sides - u % sides) / sides * math.tau * r / 18)
    wk._Round([ring(t) for t in at], places, [1.0] * 4).wall(x, m["paint"], [("u", 0.6, 0.15, [max(0.0, 0.9 - abs(j - 3) * 0.25) for j in range(sides)]), ("u", 2.2, 0.1, [max(0.0, 0.8 - abs(j - 14) * 0.2) for j in range(sides)])])
    for k in (-1, 1):
        # its flat end, on the clean part of the paint's picture, and the hoop where it begins
        end = [(half - 0.5, r), (half - 0.12, r * 0.95), (half, r * 0.85)]
        x.turned(c, LEFT * k, end, m["paint"], sides, (False, False), tones=[0.8, 0.9, 0.85], place=(0.3, 0.25))
        x.new()
        x.shift = (-0.4 * k, 0.05)
        x.face(circle(c + LEFT * k * half, LEFT * k, r * 0.85, sides)(0), m["paint"], None, 0.85, LEFT * k)
        wk._hoop(x, m, c, LEFT, k * (half - 0.66), r, sides, m["frame"], 0.16, 0.1)
        # the seat's pipes on the hoops, before the lever that lifts
        wk._hoop(x, m, c, LEFT, k * 2.3, r, sides, m["frame"], 0.32, 0.12)
        q = V((k * 2.3, SEAT.y + 3.2, c.z + 0.65))
        x.bar((q.x, c.y + r - 0.06, q.z), (q.x, q.y - 0.3, q.z), 0.62, 0.3, m["frame"], tones=[1.1, 1.1])
        clip(x, q, AHEAD, 0.36, 0.34)
        # the lower pipes' ends
        d = dict(c=c, r=r, axis=LEFT)
        end = circle((k * LOG_X, LOG, 0), AHEAD, LOG_R, 9)
        x.loft([[V((p.x, p.y, 15.0)) for p in end(0)], [onto(p, AHEAD, -0.04, **d) for p in end(0)]], m["burnt"], (False, False), tones=[0.7, 0.6])
        fitted(x, end, AHEAD, 0.32, 2, **d)
    # the mouth, its lid with a hinge behind and a bow
    o = V((0, 0.86, 0.51)).normalized()
    f = Frame(c + LEFT * 3.85 + o * r * 0.9, o, (0, -0.51, 0.86))
    lid = lambda e, g: [f.p(u, v, e) for u, v in rrect(1.2 + 2 * g, 1.6 + 2 * g, 0.55 + g, 3)]
    x.loft([lid(-0.3, 0), lid(0.5, 0), lid(0.5, 0.13), lid(0.61, 0.13)], m["lead"], (False, True), tones=[0.7, 1.0, 1.15, 1.2])
    x.loft([lid(0.62, 0.1), lid(0.64, 0.17), lid(0.75, 0.17), lid(0.85, -0.05), lid(0.89, -0.3)], raw, (False, True), tones=[0.7, 1.15, 1.4, 1.3, 1.2], caps_tone=(1, 1.25))
    x.turned(f.p(-0.35, -0.98, 0.7), f.across, [(0, 0.14), (0.6, 0.14)], m["iron"], 6)
    x.pipe([f.p(-0.42, 0.1, 0.83), f.p(-0.34, 0.1, 1.2), f.p(0.34, 0.1, 1.2), f.p(0.42, 0.1, 0.83)], 0.1, m["iron"], 5, 0.25, 2, (False, False))
    # the gauge glass
    g, low, mid, high = Frame(c + LEFT * half, LEFT), -1.1, 0.35, 1.25
    for v in (low, high):
        x.turned(g.p(0, v, -0.3), g.out, [(0, 0.24), (0.42, 0.24), (0.44, 0.15), (0.5, 0.2), (0.82, 0.2), (0.86, 0.12)], m["accent"], 7, (False, True), tones=[0.8, 1.2, 0.8, 1.1, 1.3, 1.2])
    for a, b, tone in ((low, mid, (0.62, 0.78, 0.9)), (mid, high, 1.7)):
        x.turned(g.p(0, a, 0.37), UP, [(0, 0.11), (b - a, 0.11)], m["glass"], 6, (False, False), tones=[tone, tone])
    return [x.done()]


# --- the pilot's place ------------------------------------------------------------------------------------------------------------------------

def place():
    """A pipe chair between the front legs, its back's bow strapped to their roots, its front run down to a foot rail; on it the pedals, the stick with its two
    grips and, on the left, a small panel on a stalk; by the hip the lever that lifts."""
    chance(6, 940)
    x, s = Mould("place"), SEAT
    p = lambda u, v, w: s + V((u, v, w))
    hw = 2.3
    parts = seat("seat", m, s, floor=s.y + 2.7, width=5.0, height=6.2)
    run(x, bent([p(hw, 10.2, -1.64), p(hw, 11.7, -1.77), p(-hw, 11.7, -1.77), p(-hw, 10.2, -1.64)], 1.3, 4), 0.36, 7)
    for k in (-1, 1):
        run(x, bent([p(k * hw, 3.15, 4.45), p(k * hw, 3.15, 5.4), p(k * hw, -0.5, 7.0)], 0.9, 4), 0.33, 7)
        out = front_leg(FEET[0 if k > 0 else 1])[1]                            # a strap round the leg's root and the chair's back
        q = NECK + out * 5.35
        x.turned(q, out, [(-0.42, R), (-0.42, R + 0.17), (0.42, R + 0.17), (0.42, R)], m["frame"], 12, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        x.turned(p(k * hw, 7.75, -1.43), UP, [(-0.5, 0.4), (-0.5, 0.56), (0.5, 0.56), (0.5, 0.4)], m["frame"], 8, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        x.bar(p(k * 0.9, 2.75, -0.6), V((k * 0.9, SHAFT.y + 0.4, TREE + 1.5)), 0.5, 0.7, m["frame"], tones=[1.1, 1.0])       # the stay to the gear case
    # the rail, two pedals hinged on it
    rail_ = p(0, -0.55, 7.0)
    run(x, [rail_ - LEFT * 3.5, rail_, rail_ + LEFT * 3.5], 0.42, 8)
    for k in (-1, 1):
        mouth(x, rail_ + LEFT * k * 3.55, LEFT * k, 0.42)
        x.turned(rail_ + LEFT * k * 1.6, LEFT, [(-0.6, 0.42), (-0.6, 0.55), (0.6, 0.55), (0.6, 0.42)], m["raw"], 8, (False, False), tones=[0.8, 1.2, 1.2, 0.8])
        shape = [(-1.55, -0.02), (1.35, -0.02), (1.75, 0.38), (1.62, 0.5), (1.25, 0.16), (-1.55, 0.16)]
        x.loft([[rail_ + V((k * 1.6 + u, 0.4 + b, a - 0.35)) for a, b in shape] for u in (-0.8, 0.8)], m["frame"], points=[0.9, 0.9, 1.2, 1.5, 1.2, 1.3])
        for z in (-1.0, -0.1, 0.8):
            x.bar(rail_ + V((k * 1.6 - 0.7, 0.58, z - 0.3)), rail_ + V((k * 1.6 + 0.7, 0.58, z - 0.3)), 0.2, 0.12, m["raw"], tones=[1.2, 1.2])
    # the stick: up between the knees, a grip for each hand
    x.turned(rail_ + UP * 0.35, (0, 1, -0.1), [(0, 0.75), (0.2, 0.72), (0.45, 0.5), (0.95, 0.42), (1.1, 0.46), (1.3, 0.25)], m["hide"], 9, tones=[0.8, 1.2, 0.9, 1.1, 1.3, 1.0])
    head = p(0, 8.35, 4.62)
    run(x, bent([rail_ + UP * 0.9, p(0, 4.5, 6.25), head], 1.6, 3), 0.23, 7)
    x.turned(head, (0, 1, -0.4), [(-0.35, 0.3), (-0.2, 0.42), (0.25, 0.42), (0.4, 0.25)], m["raw"], 8, tones=[0.8, 1.1, 1.2, 1.1])
    for k in (-1, 1):
        low, top = p(k * 2.0, 8.92, 4.4), p(k * 0.7, 11.02, 5.36)
        run(x, bent([head, p(k * 2.15, 8.35, 4.25), low, top], [0.45, 0.2], 3), 0.19, 6, (True, True), m["raw"])
        d = top - low
        x.turned(low, d, [(0.12, 0.19), (0.18, 0.3), (d.length * 0.5, 0.27), (d.length - 0.05, 0.31), (d.length + 0.08, 0.16)], m["hide"], 7, tones=[0.8, 1.2, 1.0, 1.3, 1.2])
    # the panel: two gauges through a small plate
    f = Frame(p(4.1, 6.9, 6.9), V((-0.36, 0.5, -0.78)))
    run(x, bent([rail_ + LEFT * 2.75, p(4.1, 1.6, 7.6), f.p(0.1, -0.6, -0.1)], 1.4, 3), 0.24, 7)
    x.rect(f, 2.9, 1.9, [(-0.1, -0.06), (0.0, 0), (0.12, 0), (0.2, -0.06)], m["frame"], 0.8, 3, (True, True), tones=[0.8, 0.95, 1.0, 1.05], caps_tone=(0.9, 1.0))
    for u, v, big, a in ((-0.5, 0.06, 0.78, 0.7), (0.82, 0.12, 0.46, 2.3)):
        x.turned(f.p(u, v, 0.15), f.out, [(-0.85, big * 0.82), (-0.75, big * 0.95), (0.2, big * 0.95), (0.22, big * 1.08), (0.4, big * 1.06), (0.4, big * 0.86), (0.3, big * 0.84)], m["raw"], 12, (True, True), tones=[0.8, 1.0, 0.9, 1.2, 1.35, 1.1, 0.7], caps_mat=(None, m["paint"]), caps_tone=(1.0, 1.1))
        x.bar(f.p(u, v, 0.52), f.p(u + math.cos(a) * big * 0.62, v + math.sin(a) * big * 0.62, 0.52), 0.1, 0.05, m["hole"], f.out)
    x.turned(f.p(0.75, -0.62, 0.15), f.out, [(0, 0.16), (0.3, 0.13)], m["raw"], 6, tones=[1.0, 1.3])
    return parts + [x.done()] + lever("lift", m, p(2.95, 3.35, 0.1), (0.12, 3.1, 3.3))


def wrench(a, b, up, size=1.0):
    """A pipe wrench as long as a leg, from the end of its handle to its head, lying on its side with up out of it."""
    x, a, b = Mould("wrench"), V(a), V(b)
    d = (b - a).normalized()
    n = (V(up) - d * V(up).dot(d)).normalized()
    s, long = n.cross(d), (b - a).length / size
    def plate(shape, w0, w1, tones):
        x.loft([[a + (d * u + s * v + n * w) * size for u, v in shape] for w in (w0, w1)], m["raw"], points=tones)
    k = long - 7.0
    plate([(0, -0.5), (0.5, -0.62), (4.4 + k, -0.42), (4.7 + k, -0.95), (5.6 + k, -0.95), (5.7 + k, 0.95), (4.9 + k, 0.95), (4.3 + k, 0.42), (0.5, 0.62), (0, 0.5)], 0.0, 0.62, [1.2, 1.1, 0.9, 1.1, 1.1, 1.4, 1.4, 0.9, 1.1, 1.2])
    plate([(3.6 + k, -0.2), (7.0 + k, -0.2), (7.0 + k, 1.7), (6.3 + k, 1.7), (6.05 + k, 0.55), (3.6 + k, 0.5)], 0.12, 1.0, [0.9, 1.2, 1.4, 1.5, 1.0, 0.8])
    x.turned(a + (d * (3.95 + k) + n * 0.5 + s * 0.1) * size, d, [(0, 0.85 * size), (0.55 * size, 0.85 * size)], m["raw"], 8, tones=[0.7, 1.1])
    return [x.done()]


def things():
    """What the driller carries: the big wrench strapped on the tail between the finned pipes, the bedroll belted on the lying pipe between the column and the
    boiler."""
    over = lambda z, h: keel(z) + LEFT.cross(uphill(z)) * h
    parts, x = wrench(over(-22.6, 0.95) - LEFT * 0.1, over(-16.4, 0.95) - LEFT * 0.1, UP, 0.78), Mould("straps")
    for z in (-17.9, -20.9):
        q, d = over(z, 0.36), uphill(z)
        n = LEFT.cross(d)
        ring = [(math.cos(math.tau * i / 10), math.sin(math.tau * i / 10)) for i in range(10)]
        x.loft([[q + d * w + LEFT * u * (1.0 + e) + n * v * (1.34 + e) for u, v in ring] for w, e in ((-0.36, -0.1), (-0.3, 0.05), (0.3, 0.05), (0.36, -0.1))], m["hide"], (False, False), tones=[0.5, 0.8, 0.8, 0.5])
    c, big = V((0, KEEL + R + 0.85, 2.85)), 0.95
    for k in (-1, 1):
        def belt(w, e):
            top = [V((math.cos(q) * (big + e), c.y + math.sin(q) * (big + e), c.z + k * 1.45 + w)) for q in (math.pi * i / 6 for i in range(7))]
            return top + [V((math.cos(q) * (R + e), KEEL + math.sin(q) * (R + e), c.z + k * 1.45 + w)) for q in (math.pi * (1 + i / 6) for i in range(7))]
        x.loft([belt(w, e) for w, e in ((-0.36, -0.08), (-0.3, 0.09), (0.3, 0.09), (0.36, -0.08))], m["hide"], (False, False), tones=[0.5, 0.8, 0.8, 0.5])
    return parts + [x.done()] + roll("bedroll", m, c, "+z", 5.0, big, m["canvas"])


# --- the scrap armour -------------------------------------------------------------------------------------------------------------------------

def shell(x, at, n, m_, hoops=(), thick=0.2, rows=4, tone=1.0):
    """A sheet cut out of a round tank's wall, n by rows faces a side. at(u, v): the point of its hollow side at the shares u across and v up, and the way out
    there; hoops: at which v the tank's rolled hoops are left on it."""
    grid = [[at(i / n, j / rows) for i in range(n + 1)] for j in range(rows + 1)]
    run_ = [1.0 if i % 3 != 1 else RNG.uniform(0.55, 0.8) for i in range(n + 1)]                # rust under every third place of its upper edge
    tones = lambda i, j: tone * (1.0 - (1 - run_[i]) * min(1, 1.6 * (1 - j / rows))) * (0.8 if j == 0 else 1.0)
    k = 1 / m_["tile"]
    long = [0.0]
    for a, b in zip(grid[rows // 2], grid[rows // 2][1:]):
        long.append(long[-1] + (b[0] - a[0]).length)
    high = sum((b[n // 2][0] - a[n // 2][0]).length for a, b in zip(grid, grid[1:]))
    x.new()
    for j in range(rows):
        for i in range(n):
            four = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            uv = [(long[a] * k, 0.3 + high * b / rows * k) for a, b in four]
            for e, way in ((thick, 1), (0.0, -1)):
                x.face([grid[b][a][0] + grid[b][a][1] * e for a, b in four], m_, uv, [tones(a, b) * (1.0 if way > 0 else 0.62) for a, b in four], grid[j][i][1] * way)
    rim = [(i, 0) for i in range(n)] + [(n, j) for j in range(rows)] + [(i, rows) for i in range(n, 0, -1)] + [(0, j) for j in range(rows, 0, -1)]
    mid = sum((g[0] for r in grid for g in r), V((0, 0, 0))) / ((n + 1) * (rows + 1))
    for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]):
        (p, o), (q, w) = grid[b][a], grid[d][c]
        x.face([p, q, q + w * thick, p + o * thick], m_, None, 1.45 * tone, (p + q) / 2 - mid - o * (((p + q) / 2 - mid).dot(o)))
    for h in hoops:
        line = [at(i / n, h) for i in range(n + 1)]
        ups = [(at(i / n, min(1, h + 0.05))[0] - at(i / n, max(0, h - 0.05))[0]).normalized() for i in range(n + 1)]
        x.loft([[p + o * (thick + e) + u * v for v, e in ((-0.34, -0.05), (-0.16, 0.17), (0.16, 0.17), (0.34, -0.05))] for (p, o), u in zip(line, ups)], m_, (True, True), skip=(3,), points=[0.7, 1.1, 1.35, 1.0], tones=[tone * wk._off(0.1) for _ in line])


def shackle(x, p, d, r, to, out):
    """A clamp round a pipe of radius r at p, running along d, and the flat iron from it to the point to, bolted there, out the way the bolt looks."""
    p, d, to, out = V(p), V(d).normalized(), V(to), V(out).normalized()
    x.turned(p, d, [(-0.4, r), (-0.4, r + 0.18), (0.4, r + 0.18), (0.4, r)], m["frame"], 10, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
    o = to - p
    o = (o - d * o.dot(d)).normalized()
    x.bar(p + o * (r + 0.05), to + (to - p).normalized() * 0.45, 0.62, 0.2, m["frame"], out, tones=[1.0, 1.1])
    x.bolt(to + out * 0.1, out, m["raw"], 0.26)


def armour():
    """What was at hand: a walkway's grating before the pilot's legs, a sheet of an old tank's wall under the bend of each front leg beside the seat, and one bent
    round the engine from below and from the left, where nothing else stands before it, all on clamps round the pipes. Above the hips the pilot stays in the
    open."""
    chance(6, 1424)
    x = Mould("armour")
    # the grating, on the foot rail's ends and the chair's front pipes
    f, w, h = Frame((0, -4.35, 24.75), (0, 0.12, 0.99)), 7.4, 5.8
    for v in (-h / 2, h / 2):
        x.bar(f.p(-w / 2, v, 0), f.p(w / 2, v, 0), 0.5, 0.5, m["frame"], f.out, tones=[1.0, 1.15])
    for u in (-w / 2, w / 2):
        x.bar(f.p(u, -h / 2, 0), f.p(u, h / 2, 0), 0.5, 0.5, m["frame"], f.out, tones=[0.95, 1.15])
    for i in (1, 2, 3, 4, 6, 7):                                              # one bar is gone, its neighbour bent
        u = -w / 2 + w * i / 8
        x.bar(f.p(u, -h / 2 + 0.2, 0), f.p(u + (0.3 if i == 4 else 0), h / 2 - 0.2, 0), 0.3, 0.42, m["deck"], f.out, (False, False), tones=[0.9 * wk._off(0.15), 1.2 * wk._off(0.15)])
    for v in (-0.23, 0.2):
        x.bar(f.p(-w / 2, h * v, 0.02), f.p(w / 2, h * v, 0.02), 0.24, 0.5, m["deck"], f.out, (False, False), tones=[0.85, 0.85])
    for k in (-1, 1):
        shackle(x, SEAT + V((k * 3.0, -0.55, 7.0)), LEFT, 0.42, f.p(k * 3.0, -h / 2 + 0.05, -0.25), UP)
        shackle(x, SEAT + V((k * 2.3, 1.55, 6.09)), (0, 1, -0.44), 0.33, f.p(k * 3.55, 0.9, -0.25), LEFT * k)
    # a sheet beside the seat under each front leg's bend, cut to the pipe
    for k, leg in zip((1, -1), FEET[:2]):
        way = front_leg(leg)[0]
        a, b, deep = V((k * 5.9, 0, 12.7)), V((k * 7.9, 0, 19.6)), 1.3        # its rear and its front edge, how far it bulges between them
        d = (b - a).normalized()
        o = V((k * d.z, 0, -k * d.x))
        plan = lambda u: a.lerp(b, u) + o * deep * (1 - (2 * u - 1) ** 2)
        fine = [way[i].lerp(way[i + 1], q / 6) for i in range(len(way) - 1) for q in range(6)]

        def under(p):
            """How high the sheet may reach at p: clear of the pipe over it."""
            near = [(q.y, 1.35 ** 2 - (q.x - p.x) ** 2 - (q.z - p.z) ** 2) for q in fine]
            return min((y - math.sqrt(r) for y, r in near if r > 0), default=9.0)

        def at(u, v):
            top = min(0.7 - 0.5 * u, *(under(plan(u * q / 12)) for q in range(13)))        # nowhere higher again behind the pipe
            low = -5.5 + 0.35 * math.sin(u * 5 + k) + 2.4 * max(0.0, u - 0.8)
            out = (o - d * (4 * deep * (1 - 2 * u) / (b - a).length)).normalized()
            return plan(u) + UP * (low + (top - low) * v) + o * 0.5 * (1 - v), out
        shell(x, at, 9, m["paint"], (0.2, 0.72), tone=0.82)
        for share, u, v in ((0.30, 0.22, 0.9), (0.62, 0.8, 0.86)):
            p, q = along(way, share)
            t, out = at(u, v)
            shackle(x, p, q, R, t + out * 0.25, out)
    # the sheet round the engine from below and from the left, bolted to the lower pipes' clamps and held by two irons
    shape = [V((u, v, 0)) for u, v in ((-5.0, -6.8), (-4.6, -7.28), (-3.9, -7.5), (-2.0, -7.58), (0.0, -7.6), (2.0, -7.58), (3.9, -7.52), (5.3, -7.42), (6.5, -6.95), (7.1, -6.05), (7.25, -4.9), (7.2, -3.7), (7.05, -2.6))]

    def round_(u, v):
        q = u * (len(shape) - 1)
        i = min(int(q), len(shape) - 2)
        p = shape[i].lerp(shape[i + 1], q - i)
        d = shape[min(len(shape) - 1, i + 2)] - shape[max(0, i - 1)]
        if u == 1.0:                                                          # its upper edge cut by eye
            p = p + UP * (0.3 * math.sin(v * 5 + 2))
        return V((p.x, p.y, 0.7 + 7.1 * v)), V((d.y, -d.x, 0)).normalized()
    shell(x, round_, 12, m["paint"], (0.2, 0.8), rows=5, tone=0.82)
    for z in (SHAFT.z - 2.7 * SIZE, SHAFT.z + 2.7 * SIZE):
        for k in (-1, 1):
            x.turned((k * LOG_X, -7.7, z), -UP, [(-0.05, 0.42), (0.1, 0.42)], m["raw"], 8, tones=[0.8, 1.1])
            x.bolt((k * LOG_X, -7.8, z), -UP, m["raw"], 0.26)
    for p, d, side, way, bolt in (((LOG_X, -3.1, 8.5), UP, UP, [(4.4, -3.1, 8.32), (7.02, -3.1, 7.4), (7.05, -3.1, 6.5)], (7.3, -3.1, 6.9)),
                                  ((LOG_X, LOG, 1.5), AHEAD, AHEAD, [(4.35, -6.45, 1.5), (7.15, -4.6, 1.5), (7.13, -3.7, 1.5)], (7.4, -4.15, 1.5))):
        clip(x, p, d, LOG_R, 0.4)
        strap(x, way, 0.62, 0.16, side)
        x.bolt(bolt, LEFT, m["raw"], 0.26)
    return [x.done()]


# --- the rotors -------------------------------------------------------------------------------------------------------------------------------

def clean(parts):
    """The parts with their sheet iron laid on the clean part of its picture, which has moss along its foot on the left and a rusted joint beside it."""
    for i, ob in enumerate(parts):
        shift = ob.data.attributes["uv_shift"].data
        for poly in ob.data.polygons:
            if ob.data.materials[poly.material_index].name.startswith("Sheet"):
                shift[poly.index].vector = (0.30 + 0.05 * (i % 4), shift[poly.index].vector[1])
    return parts


def rotor(reach):
    """Four blades of reach in a plain cast hub, the thick edge ahead as it turns (from +z towards +x) and a little up; a rod from each root down to the ring on the shaft."""
    x, parts, pitch = Mould("hub"), [], math.radians(8)
    x.turned((0, 0, 0), UP, [(-0.75, 0.8), (-0.6, 1.35), (0.5, 1.35), (0.65, 1.1), (0.7, 0.75)], m["iron"], 12, tones=[0.7, 1.0, 1.2, 1.35, 1.0])
    x.turned((0, 0, 0), UP, [(0.65, 0.8), (1.0, 0.78), (1.15, 0.45), (1.45, 0.35)], m["raw"], 6, (False, True), tones=[0.8, 1.2, 1.0, 1.25])
    for i in range(4):
        a = math.radians(TURN + 90 * i)
        d = V((math.sin(a), 0, math.cos(a)))
        lead = UP.cross(d)
        x.turned((0, 0, 0), d, [(1.0, 0.85), (1.9, 0.72)], m["iron"], 8, (False, False), tones=[0.9, 1.2])
        parts += blade(f"blade{i}", m, d * 1.8, d * reach, 3.7, up=UP * math.cos(pitch) - lead * math.sin(pitch), thick=0.6, mat=m["sheet"])
        run(x, [d * 1.2 + lead * 0.55 - UP * 1.7, d * 2.6 + lead * 0.85 - UP * 0.15], 0.11, 5, (True, True), m["raw"])
    return [x.done()] + clean(parts)


def tailrotor():
    """Four short paddles on spokes of drill rod, the thick edge ahead."""
    x = Mould("tailhub")
    x.turned((0, 0, 0), LEFT, [(-0.75, 0.55), (-0.5, 0.9), (0.4, 0.9), (0.55, 0.55), (0.6, 0.36), (0.95, 0.34)], m["raw"], 8, tones=[0.7, 1.0, 1.1, 1.2, 0.9, 1.1])
    for i in range(4):
        a = math.radians(30 + 90 * i)
        d = V((0, math.cos(a), math.sin(a)))
        t = math.radians(16)
        side = LEFT.cross(d) * math.cos(t) + LEFT * math.sin(t)
        n = d.cross(side)
        x.turned((0, 0, 0), d, [(0.6, 0.3), (2.4, 0.26)], m["lead"], 6, tones=[0.8, 1.0])
        shape = ((0.5, 0.1), (0.15, 0.5), (-0.5, 0.1), (-0.5, -0.1), (0.15, -0.5))
        ring = lambda q, c, e=0.0: [d * q + side * u * (c + e) + n * v * (0.42 + e) for u, v in shape]
        x.loft([ring(q, c) for q, c in ((1.7, 0.9), (2.2, 1.8), (3.9, 2.0), (4.7, 1.8))], m["sheet"], mats=[None, None, m["accent"]], points=[1.5, 1.15, 0.95, 0.9, 1.0], shade=1.5)
        x.loft([ring(q, 1.86, 0.14) for q in (2.6, 2.95)], m["frame"], points=[1.5, 1.2, 1.1, 1.1, 1.0], shade=1.4)
    return clean([x.done()])


TURN = 7                                      # how the rotor stands at rest


def alone(name, make, seed):
    """Finishes a part that turns. It is built round the origin, where anything else that stands there would shade it."""
    for ob in bpy.data.objects:
        ob.hide_render = True
    return finish(name, make(), f"{OUT}/meshes/madbeep_well_{name}.mesh", PREFIX, low=-40, high=-39, seed=seed)


parts = legs() + tail() + cradle() + column() + boiler() + firebox() + chimney() + steam() + condenser() + bunker() + water() + place() + things()
if "--count" in sys.argv:
    for ob in flat(parts):
        print("TRIANGLES", ob.name, sum(len(q.vertices) - 2 for q in ob.data.polygons))
used = finish("body", parts, f"{OUT}/meshes/madbeep_well_body.mesh", PREFIX, low=GROUND, high=2.0)
used += finish("armour_scrap", armour(), f"{OUT}/meshes/madbeep_well_armour_scrap.mesh", PREFIX, low=GROUND, high=2.0, seed=2)
used += alone("screw", screw, 4)
chance(6, 1864)
used += alone("rotor", lambda: rotor(42), 3)
used += alone("rotor_long", lambda: rotor(48), 3)
used += alone("tailrotor", tailrotor, 5)
write_tiled_materials(f"{OUT}/materials/madbeep_well_well.material", PREFIX, used, OUT)

if PICTURE:
    turning = [bpy.data.objects[name].copy() for name in ("rotor", "tailrotor")]
    for ob, at in zip(turning, (HUB, TAIL)):
        ob.location = B(at)
    turning[0].rotation_euler.z = math.radians(45 - TURN)                      # its blades between the slots' places
    stands = [bpy.data.objects[name] for name in ("body", "screw")]
    stands[1].location = B(FEED)
    for ob in turning + stands:
        ob.hide_render = False
    picture(stands + steamkit.engine(m, SHAFT, SIZE, 90), PICTURE, turning)
