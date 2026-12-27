"""Builds the Well in Blender (headless) and writes the game meshes: the drillers' wellhead that flies (rigkit.py), all of it pipe. One upright line and one
lying one make it, and they meet in a casting on three bent legs. Upright: the drill bit drawn up into the gear case, the wellhead's column with its main
valve and its cross, on top of it the rotor. Lying: a long pipe that carries the fuel in a round tank of thin sheet, then climbs to the small rotor, narrower
from joint to joint. The pilot sits before the column between the two front legs, the engine hangs behind it under the lying pipe, on two bearers across its
own exhausts, which run back into the pipe and out of the flare over the hind leg.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_well.py -- <textures dir> <out dir> [--count] [--picture <png>]

Writes madbeep_well_body.mesh, madbeep_well_armour_scrap.mesh, madbeep_well_rotor.mesh, madbeep_well_rotor_long.mesh, madbeep_well_tailrotor.mesh and
madbeep_well_well.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the physics box's middle), the ground at
rest at y -11.2. HUB, TAIL, SEAT, FEET, ENGINE, BALL and the flare's mouth are Well.cs's.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rigkit as wk
from blendkit import B, PICTURE, picture, reset, write_tiled_materials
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
ENGINE = V((0, -6.3, 4.7))                     # the bay's mount: the tops of the two bearers
BALL, BALL_R = V((0, 8.2, -5.6)), 4.9
FLARE_TOP = V((0, 11.2, -15.4))

KEEL, R = 1.6, 1.05                            # the lying pipe's middle where it is straight, its radius (the legs' too)
T = 1.3                                        # the column's radius
SHAFT = ENGINE.y + 2.15                        # the aero engines' shaft on the bearers (Well.cs lets their sump down to them)
CROSS = -13.6                                  # the fitting the hind leg and the flare stand on
LOG, LOG_X, LOG_R = ENGINE.y - 0.45, 3.72, 0.46      # the exhausts under the engine's stubs

reset()
reseed(4)
m = materials("cream", "lead")
NECK = V((0, KEEL, TREE))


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


def mouth(x, at, axis, r, mat=None, deep=1.2):
    """An open pipe's end at at, looking along axis: its thin wall and the dark in it."""
    x.turned(V(at), axis, [(-0.6, r), (0, r), (0, r * 0.8), (-deep, r * 0.78)], mat or m["lead"], 8, (False, True), tones=[1.0, 1.35, 0.6, 0.25], caps_mat=(None, m["hole"]), caps_tone=(1, 0.4))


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
    """The middle of the lying pipe at z: straight under the tank, then up to the small rotor."""
    return V((0, KEEL + (TAIL.y - KEEL) * (max(0.0, -12.0 - z) / (-12.0 - TAIL.z)) ** 1.9, z))


def uphill(z):
    return (keel(z - 0.1) - keel(z + 0.1)).normalized()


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


def exhaust():
    """The engine's bearers and what they lie on: a pipe under the exhaust stubs on each side, hung from the casting before the engine, bent up behind it into
    the lying pipe, which ends in the flare."""
    x = Mould("exhaust")
    for k in (-1, 1):
        path = bent([(k * 1.2, KEEL - 0.35, 7.5), (k * LOG_X, KEEL - 0.9, 7.5), (k * LOG_X, LOG, 7.5), (k * LOG_X, LOG, -3.6), (k * 0.7, KEEL - 0.4, -10.6)], [1.7, 1.7, 3.2], 4)
        run(x, path, LOG_R, 9, mat=m["burnt"], tones=[0.55 + 0.25 * abs(math.sin(i * 1.7)) for i in range(len(path))])
        for z in (ENGINE.z - 1.8, ENGINE.z + 1.2):
            x.turned((k * LOG_X, LOG, z), AHEAD, [(-0.5, LOG_R), (-0.5, LOG_R + 0.17), (0.5, LOG_R + 0.17), (0.5, LOG_R)], m["frame"], 9, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        p, d = along(path, 0.955)
        x.turned(p, d, [(-0.5, LOG_R), (-0.4, LOG_R + 0.3), (0.9, LOG_R + 0.42)], m["lead"], 9, (False, False), tones=[0.8, 1.2, 0.9])
    for z in (ENGINE.z - 1.8, ENGINE.z + 1.2):                                 # the bearers: channel irons, their backs up
        for w, y, h in ((0.85, -0.14, 0.28), (0.24, -0.45, 0.62)):
            x.bar((-LOG_X + 0.1, ENGINE.y + y, z), (LOG_X - 0.1, ENGINE.y + y, z), w, h, m["frame"], tones=[1.25, 1.25])
        for k in (-1, 1):
            x.bolt((k * 2.75, ENGINE.y, z), UP, m["raw"], 0.26)
    x.turned((0, KEEL, CROSS), UP, [(0.5, 1.3), (1.75, 1.15), (1.85, 0.75)], m["lead"], 10, (False, False), tones=[0.8, 1.1, 0.8])
    foot_ = V((0, KEEL + 1.6, CROSS))
    x.soot.append((FLARE_TOP, 7))
    return [x.done()] + flare("flare", m, foot_, FLARE_TOP.y - foot_.y, 0.58, (0, 0, FLARE_TOP.z - foot_.z))


# --- the upright line -------------------------------------------------------------------------------------------------------------------------

def column():
    x, at = Mould("column"), V((0, 0, TREE))
    x.turned(NECK, UP, [(-2.35, 1.1), (-2.1, 1.75), (-1.3, 2.15), (1.1, 2.15), (2.0, 1.75), (2.35, T)], m["lead"], 14, tones=[0.7, 0.85, 1.0, 1.08, 1.15, 0.9])      # where the four pipes meet
    x.oil.append((NECK - UP * 2.0, 2.4))
    # the gear case under it: the engine's shaft comes in behind, the bit's rod runs down through it
    case = V((0, SHAFT, TREE))
    x.turned(case, UP, [(-1.55, 1.42), (-1.95, 1.42), (-1.95, 1.72), (-1.5, 1.95), (1.0, 1.95), (1.4, 1.65), (1.55, 1.12)], m["iron"], 14, (False, False), tones=[0.35, 1.1, 1.4, 1.5, 1.45, 1.6, 1.2])
    x.turned(at, UP, [(SHAFT + 1.4, 1.0), (KEEL - 2.0, 1.0)], m["lead"], 10, (False, False), tones=[0.9, 0.8])
    collar(x, (0, (SHAFT + 1.5 + KEEL - 2.3) / 2, TREE), UP, 1.0, 0.5, 0.2, 6, 10)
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
    # the cross: a blind arm on the left, the tank's line behind, the shaft's gland on top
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
    return [x.done()] + mark("tally", m, Frame(main + LEFT * 3.42, LEFT), "tally", 2.7, 2.4, lift=0.05) + bit("bit", m, (0, SHAFT - 0.05, TREE), "-y", 1.25)


# --- the tank ---------------------------------------------------------------------------------------------------------------------------------

def ball():
    """The round pale tank: thin sheet, beaten round, dented; its two halves bolted together at a narrow lip. Four straps hang it in a ring on the
    lying pipe, and over each runs a weld up to the lid. A gauge glass on its left, its lid on top, its line over to the column."""
    x, c, r, sides, rows = Mould("ball"), BALL, BALL_R, 32, 14
    turns = [math.radians(-78 + 158 * j / rows) for j in range(rows + 1)]
    dents = [(V((-0.66, 0.36, 0.60)).normalized(), 0.34, 0.13), (V((0.66, 0.42, 0.50)).normalized(), 0.28, 0.10), (V((0.80, -0.30, -0.45)).normalized(), 0.32, 0.10), (V((-0.55, 0.3, -0.75)).normalized(), 0.35, 0.12)]

    def way(i, a):
        t = math.tau * (i + 0.25) / sides                                     # no column under a weld or a strap: their shade would spread over two
        return V((math.cos(t) * math.cos(a), math.sin(a), math.sin(t) * math.cos(a)))

    def skin(d):
        k = 1 + 0.012 * wk.noise.noise(d * 1.9 + V((3, 1, 7)))
        return c + d * r * (k - sum(deep * math.exp(-(d.angle(q) / wide) ** 2) for q, wide, deep in dents))
    tall = math.pi * r * 1.02
    places = lambda u, v: (0.31 + u / sides * 2, 0.96 - (turns[-1] - (turns[0] + (turns[-1] - turns[0]) * v / rows)) * r / tall)
    g = wk._Round([[skin(way(i, a)) for i in range(sides)] for a in turns], places, [0.78 + 0.27 * min(1, 1.5 * j / rows) for j in range(rows + 1)])
    down = [("v", u, half, [0.0 if j <= end else 0.4 + 0.5 * (j - end) / (rows - end) for j in range(rows + 1)]) for u, half, end in ((5.0, 0.22, 9), (13.0, 0.3, 8), (23.0, 0.2, 10))]
    g.wall(x, m["paint"], down)
    for i in (3.75, 11.75, 19.75, 27.75):                                     # the welds
        rings = []
        for j in range(7, rows + 1):
            d = way(i, turns[j])
            s, p = V((-d.z, 0, d.x)).normalized(), skin(d)
            rings.append([p - s * 0.13 - d * 0.05, p + s * 0.13 - d * 0.05, p + s * 0.06 + d * 0.05, p - s * 0.06 + d * 0.05])
        x.loft(rings, m["paint"], (False, False), skip=(0,), tones=[0.95] * (rows - 6))
    x.turned(c, UP, [(-0.2, r * 0.97), (-0.2, r + 0.4), (-0.03, r + 0.4), (0.0, r + 0.28), (0.03, r + 0.4), (0.2, r + 0.4), (0.2, r * 0.97)], m["flange"], sides, (False, False), tones=[0.6, 1.1, 1.0, 0.4, 1.1, 1.35, 0.9])
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        for k in (-1, 1):
            x.rivet(c + V((math.cos(a) * (r + 0.2), k * 0.2, math.sin(a) * (r + 0.2))), (0, k, 0), m["raw"], 0.2, 1.2)
    # the ring it sits in, on two saddles, and the straps up to the lip
    ring_r = 2.7
    low = c.y - math.sqrt(r * r - ring_r ** 2) - 0.12
    x.turned((c.x, low, c.z), UP, [(-0.25, ring_r - 0.35), (-0.25, ring_r + 0.3), (0.15, ring_r + 0.3), (0.15, ring_r - 0.35), (-0.25, ring_r - 0.35)], m["frame"], 16, (False, False), tones=[0.7, 1.1, 1.4, 1.0, 0.7])
    for i in range(4):
        a = math.tau * (i + 0.5) / 4
        o = V((math.cos(a), 0, math.sin(a)))
        s = V((-o.z, 0, o.x))
        x.bar(V((c.x, low - 0.1, c.z)) + o * ring_r, V((math.copysign(0.95, o.x), KEEL + 0.35, c.z + math.copysign(1.9, o.z))), 0.75, 0.34, m["frame"], o, tones=[1.25, 1.0])
        rings = []
        for j in range(7):
            b = math.radians(-52 + 52 * j / 6)
            d = o * math.cos(b) + UP * math.sin(b)
            q = c + d * (r + 0.05)
            rings.append([q - s * 0.32, q + s * 0.32, q + s * 0.32 + d * 0.11, q - s * 0.32 + d * 0.11])
        x.loft(rings, m["frame"], (True, True), points=[0.9, 0.9, 1.3, 1.3])
        x.turned(c + o * (r + 0.42) - UP * 1.1, UP, [(0, 0.12), (0.2, 0.26), (0.75, 0.26), (0.9, 0.12), (1.45, 0.12)], m["raw"], 6, tones=[1.0, 1.1, 1.1, 1.0, 1.2])
    for z in (c.z - 1.9, c.z + 1.9):
        x.turned((0, KEEL, z), AHEAD, [(-0.5, R), (-0.5, R + 0.2), (0.5, R + 0.2), (0.5, R)], m["frame"], 12, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
    wk._manhole(x, m, Frame(c + UP * r * 0.965, UP), 0.95, 0.42, bolts=6)
    # the gauge glass
    d = V((0.94, 0, 0.34)).normalized()
    ends = [(c + d * r * 0.86 + UP * h, c + d * (r + 0.72) + UP * h) for h in (-2.3, 2.3)]
    for a, b in ends:
        run(x, [a, b], 0.2, 6, (False, True), m["raw"])
        x.turned(b - UP * 0.4, UP, [(0, 0.3), (0.8, 0.3)], m["raw"], 6, tones=[0.9, 1.3])
    lo, hi = ends[0][1], ends[1][1]
    x.turned(lo, UP, [(0.3, 0.19), ((hi - lo).length * 0.3, 0.19)], m["accent"], 6, (False, False), tones=[0.9, 1.2])
    x.turned(lo, UP, [((hi - lo).length * 0.3, 0.19), ((hi - lo).length - 0.3, 0.19)], m["glass"], 6, (False, False), tones=[1.6, 1.6])
    # the line to the column, its valve
    a = math.radians(33)
    s = c + V((0, math.cos(a), math.sin(a))) * r
    o = (s - c).normalized()
    x.turned(s - o * 0.3, o, [(0, 1.15), (0.5, 1.15), (0.6, 0.8)], m["flange"], 9, (False, True), tones=[0.7, 1.2, 1.2])
    y = 13.35
    corner = s + o * ((y - s.y) / o.y)
    run(x, bent([s, corner, V((0, y, TREE - 1.6))], 1.0, 4), 0.5, 8)
    wk._valve(x, m, (0, y, 4.2), AHEAD, 0.5, (-0.62, 0.78, 0), 1.45, 0.35)
    # the line to the engine out of its belly, its cock on the left
    e = V((0.62, -0.70, 0.36)).normalized()
    s = c + e * r * 0.97
    x.turned(s - e * 0.2, e, [(0, 0.62), (0.45, 0.62), (0.5, 0.36)], m["flange"], 8, (False, True), tones=[0.7, 1.2, 1.1])
    at = V((s.x + 0.35, 0.5, s.z + 0.5))
    run(x, bent([s, V((at.x, s.y - 0.9, at.z)), at, V((at.x, -2.0, at.z)), V((1.2, -3.1, ENGINE.z - 2.2))], [0.5, 0.2, 0.9], 4), 0.27, 8, (False, True))
    wk._valve(x, m, at, UP, 0.44, LEFT, 1.2, 0.3, False)
    x.oil.append((c + UP * r, 1.7))
    return [x.done()]


# --- the pilot's place ------------------------------------------------------------------------------------------------------------------------

def place():
    """A pipe chair between the front legs, its back's bow strapped to their roots, its front run down to a foot rail; on it the pedals, the stick with its two
    grips and, on the left, a small panel on a stalk; by the hip the lever that lifts."""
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
        x.bar(p(k * 0.9, 2.75, -0.6), V((k * 0.9, SHAFT + 0.4, TREE + 1.5)), 0.5, 0.7, m["frame"], tones=[1.1, 1.0])       # the stay to the gear case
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
    """What the driller carries: the big wrench strapped to the tail, the bedroll belted on the lying pipe between the column and the tank."""
    a, b = keel(-22.0) + V((-1.0, 0.1, 0)), keel(-15.8) + V((-1.08, 0.1, 0))
    parts, x = wrench(a, b, -LEFT, 0.85), Mould("straps")
    for z in (-17.6, -20.6):
        q, d = keel(z), uphill(z)
        side = UP.cross(d).normalized()
        n = d.cross(side)
        ring = [(math.cos(math.tau * i / 10), math.sin(math.tau * i / 10)) for i in range(10)]
        x.loft([[q - LEFT * 0.40 + d * w + side * u * (1.36 + e) + n * v * (1.02 + e) for u, v in ring] for w, e in ((-0.36, -0.1), (-0.3, 0.05), (0.3, 0.05), (0.36, -0.1))], m["hide"], (False, False), tones=[0.5, 0.8, 0.8, 0.5])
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
    round the engine from below, all on clamps round the pipes. Above the hips the pilot stays in the open."""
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
    # the trough round the engine from below, its corners bolted to the exhausts it lies against
    half = [(5.05, -3.5), (5.15, -4.7), (5.0, -5.8), (4.55, -6.85), (3.75, -7.45), (2.5, -7.75)]
    shape = [V((-a, b, 0)) for a, b in half] + [V((0, -7.85, 0))] + [V((a, b, 0)) for a, b in half[::-1]]
    mid = V((0, -4.0, 0))

    def round_(u, v):
        q = u * (len(shape) - 1)
        i = min(int(q), len(shape) - 2)
        p = shape[i].lerp(shape[i + 1], q - i)
        s, t = shape[max(0, i - 1)], shape[min(len(shape) - 1, i + 2)]
        o = V((t.y - s.y, -(t.x - s.x), 0)).normalized()
        o = o if o.dot(p - mid) > 0 else -o
        z = -0.3 + 7.0 * v
        if u in (0.0, 1.0):                                                   # its upper edges cut by eye
            p = p + UP * (0.35 * math.sin(v * 5 + u * 2))
        return V((p.x, p.y, z)), o
    shell(x, round_, 12, m["paint"], (0.2, 0.8), rows=5, tone=0.82)
    for k in (-1, 1):
        for z in (1.4, 4.4):
            p, o = V((k * 4.4, -7.02, z)), V((k * 0.75, -0.66, 0))
            x.turned(p, o, [(0.15, 0.5), (0.3, 0.5)], m["raw"], 8, tones=[0.8, 1.1])
            x.bolt(p + o * 0.3, o, m["raw"], 0.28)
        shackle(x, (k * LOG_X, -4.0, 7.5), UP, LOG_R, (k * 5.2, -4.1, 6.2), (k, 0, 0))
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

parts = legs() + tail() + exhaust() + column() + ball() + place() + things()
if "--count" in sys.argv:
    for ob in flat(parts):
        print("TRIANGLES", ob.name, sum(len(q.vertices) - 2 for q in ob.data.polygons))
used = finish("body", parts, f"{OUT}/meshes/madbeep_well_body.mesh", PREFIX, low=GROUND, high=2.0)
used += finish("armour_scrap", armour(), f"{OUT}/meshes/madbeep_well_armour_scrap.mesh", PREFIX, low=GROUND, high=2.0, seed=2)
used += finish("rotor", rotor(42), f"{OUT}/meshes/madbeep_well_rotor.mesh", PREFIX, low=-40, high=-39, seed=3)
used += finish("rotor_long", rotor(48), f"{OUT}/meshes/madbeep_well_rotor_long.mesh", PREFIX, low=-40, high=-39, seed=3)
used += finish("tailrotor", tailrotor(), f"{OUT}/meshes/madbeep_well_tailrotor.mesh", PREFIX, low=-40, high=-39, seed=5)
write_tiled_materials(f"{OUT}/materials/madbeep_well_well.material", PREFIX, used, OUT)

if PICTURE:
    turning = [bpy.data.objects[name].copy() for name in ("rotor", "tailrotor")]
    for ob, at in zip(turning, (HUB, TAIL)):
        ob.location = B(at)
    turning[0].rotation_euler.z = math.radians(45 - TURN)                      # its blades between the slots' places
    picture([bpy.data.objects["body"]], PICTURE, turning)
