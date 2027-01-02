"""Builds the Kite in Blender (headless) and writes the game meshes: a one-seat helicopter made by nomads of what they carry with them:
peeled poles, cloth, hide, rope and bone. A cross of bent poles is let into a hewn hub on the mast and pulled down at its ends like a bow's;
a painted sail is laced into it, a kite lying over the engine, and a second one stands on a pole at the tail as the fin. Four legs go down
from the hub to two runners of bent wood. Between them two rails make a litter: the pilot hangs at its front in a hide, the feet on a bar,
and behind the mast's foot the engine stands on two bearers in three bands of hide; the skins with the fuel hang over the rails like saddle
bags. A long shaft under the backbone turns the tail rotor.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/kite/build.py -- <textures dir> <out dir> [--picture <png>]

Drawn as the other vehicles are (blendkit's tiled export). Writes madbeep_kite_body.mesh, what its slots draw (madbeep_kite_skin.mesh, a full fuel
skin, and _skin_empty.mesh, the limp one of an empty bay; madbeep_kite_chock.mesh, the block a flat aero engine stands on), its rotors
(madbeep_kite_rotor.mesh, _rotor_long.mesh, _tailrotor.mesh) and madbeep_kite.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the physics box's middle): the box is
16 by 16 by 78, the ground at rest at y -11.2, the runners' undersides. src/MadBeep/Vehicles/Kite.cs has the same seat, hubs and mounts. A slot's
mesh has its origin at the slot's mount.
"""
import math
import os
import random
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, bake_vertex_ao, box, export_tiled, join, picture, placed, reset, tiled_material, vary, write_tiled_materials  # noqa: E402
from common.formkit import crumple, prism, revolve  # noqa: E402
from vehicles.kite.sails import (END_GRAIN, Pole, Sail, bind, bows, cloth, coil, lacing, limb, outline, ribbon, rope, sawn, smooth_cords, spline, strap,  # noqa: E402
                                 stub, wound)

GROUND_Y = -11.2
ROTOR_HUB, ROTOR_RADIUS, LONG_RADIUS, CONE = (0.0, 15.0, 13.0), 42.0, 48.0, math.radians(2.0)
# Where the blades stand at rest (degrees from ahead toward the left): beside the sails, not across them.
REST = 41
TAIL_HUB, TAIL_RADIUS = (3.1, 2.7, -37.0), 4.6
# The pilot's seat point: the driving pose's soles at it, the hips 4.5 over it, the hands at GRIP.
SEAT = (0.0, -7.0, 21.0)
GRIP = (1.47, SEAT[1] + 9.77, SEAT[2] + 4.76)
MAST_Z = ROTOR_HUB[2]
ENGINE = (0.0, -5.2, 5.0)       # the middle of the engine's underside
CRANK_Y = ENGINE[1] + 2.9       # the height of an aero engine's shaft
SKIN = (5.72, -4.75, 9.8)       # where a fuel skin hangs on its rail (+- x)

# The cross: the backbone from nose to tail (one bent pole each side of the hub), the spar from tip to tip, drawn down like a bow.
FRONT = Pole([(0.0, 9.9, 14.2, 0.74), (0.12, 10.3, 19.0, 0.71), (0.35, 9.9, 25.0, 0.64), (0.15, 8.6, 30.4, 0.55), (-0.2, 6.6, 35.4, 0.44)])
BACK = Pole([(0.0, 9.9, 11.8, 0.79), (0.05, 9.9, 4.0, 0.77), (-0.3, 9.3, -6.0, 0.72), (0.1, 7.7, -16.5, 0.65), (0.25, 5.3, -27.0, 0.56), (0.0, 2.9, -36.5, 0.46), (-0.1, 2.1, -39.7, 0.42)])
LEFT = Pole([(1.2, 9.9, 13.0, 0.75), (4.8, 9.7, 12.6, 0.7), (8.7, 7.2, 11.3, 0.6), (11.3, 3.9, 10.0, 0.51), (12.9, 0.9, 9.0, 0.43)])
RIGHT = Pole([(-1.2, 9.9, 13.0, 0.76), (-4.6, 9.8, 12.5, 0.71), (-8.5, 7.5, 11.4, 0.61), (-11.2, 4.3, 9.9, 0.52), (-12.8, 1.4, 9.0, 0.44)])
SPARS = {1: LEFT, -1: RIGHT}
# The fin's upright, on the backbone's right side; its foot high enough for a landing with the nose well up.
UPRIGHT = Pole([(-0.65, -5.6, -25.3, 0.38), (-0.8, 0.0, -26.1, 0.5), (-0.87, 5.3, -27.0, 0.56), (-0.75, 9.4, -28.0, 0.47), (-0.6, 13.2, -29.1, 0.36)])
FIN_Z = -27.0

# The runners, their undersides on the ground, and the legs from the hub's foot down to them: each crosses its runner on the inner side.
RUNNER_X, RUNNER_Y = 9.6, -10.55


def runner(side):
    return Pole([(side * 9.05, -4.3, 38.3, 0.36), (side * 9.2, -5.7, 38.75, 0.43), (side * 9.35, -7.7, 37.9, 0.51), (side * 9.5, -9.35, 35.5, 0.59), (side * 9.6, -10.3, 32.0, 0.65), (side * RUNNER_X, RUNNER_Y, 27.5, 0.68),
                 (side * (RUNNER_X + 0.1), RUNNER_Y, 12, 0.69), (side * RUNNER_X, RUNNER_Y, -10, 0.67), (side * 9.55, -10.2, -17.6, 0.5)])


def leg(side, fore):
    return Pole([(side * 1.2, 8.7, MAST_Z + 1.3 * fore, 0.64), (side * 4.6, 0.9, MAST_Z + (7.6 if fore > 0 else 8.0) * fore, 0.62),
                 (side * 8.52, -10.5, MAST_Z + (16.4 if fore > 0 else 17.8) * fore, 0.54)])


RUNNERS = {side: runner(side) for side in (-1, 1)}
LEGS = {(side, fore): leg(side, fore) for side in (-1, 1) for fore in (-1, 1)}
# The litter's rails, inside the legs, sagging under the engine; their front ends hang from the bar at the pilot's knees.
RAILS = {side: Pole([(side * 5.1, -4.25, 26.6, 0.42), (side * 5.25, -4.35, 24.0, 0.45), (side * 5.76, -4.82, 13.0, 0.49), (side * 5.68, -4.72, 8.8, 0.49), (side * 5.2, -4.1, 0.5, 0.46), (side * 5.0, -3.6, -6.4, 0.4)]) for side in (-1, 1)}
# The shaft to the tail, beside the fin: its two ends.
SHAFT = ((1.05, 4.3, 11.4), (1.05, 2.7, -35.6))
# Where the sails' rows lie, in twelfths: at the laces and between them, the bands' edges among them.
LEVELS = [k / 12 for k in range(13)]
FIN_LEVELS = [k / 12 for k in (0, 2, 4, 6, 8, 9, 10, 12)]
FIN_COLUMNS = (0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0)


def nearest(p, q):
    """The points of two poles' middle lines where they pass each other, and their ways there."""
    s, t = min(((i, k) for i in range(0, 201, 2) for k in range(0, 201, 2)), key=lambda c: math.dist(p.pts[c[0]][:3], q.pts[c[1]][:3]))
    s, t = min(((i, k) for i in range(max(0, s - 3), min(200, s + 3) + 1) for k in range(max(0, t - 3), min(200, t + 3) + 1)), key=lambda c: math.dist(p.pts[c[0]][:3], q.pts[c[1]][:3]))
    return p.pts[s], q.pts[t], p.way(s / 200), q.way(t / 200)


def bound(name, p, q, m, turns=3, thick=0.16, wedge=(0.7, 0.36, 2.9, 1.6), **more):
    """Two poles bound where they cross (sails.bind)."""
    a, b, da, db = nearest(p, q)
    return bind(name, a, b, da, db, a[3], b[3], m["lashing"], turns, thick, wedge=wedge, wood=m["wood"], **more)


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def gathered(*builders):
    """The parts of the builders, each called with a function that takes parts or lists of them."""
    parts = []

    def add(*obs):
        for ob in obs:
            if isinstance(ob, (list, tuple)):
                add(*ob)
            else:
                parts.append(ob)

    for build in builders:
        build(add)
    return parts


def build_body(m):
    return gathered(*(lambda add, f=f: f(m, add) for f in (cross, main_sail, fin, hub, gear, sling, pilot, tail, ropes, rags)))


def cross(m, add):
    """The four arms of the cross and the fin's upright."""
    for name, pole, n in (("backbone_front", FRONT, 8), ("backbone_back", BACK, 13), ("spar_left", LEFT, 8), ("spar_right", RIGHT, 8), ("upright", UPRIGHT, 7)):
        add(limb(name, pole.ctrl, m["pole"], n, 8, rough=0.05, seed=len(name) * 1.3, cap=(0.0, 0.2) if name != "upright" else (0.2, 0.2)))
    # The nose is painted as the sails and the blades are; the blue along the straight pieces the pole is made of, which came through it at the bend.
    straight = Pole(FRONT.ctrl)
    straight.pts = spline(FRONT.ctrl, 8)
    add(ringed("ring_a", straight, 0.74, 0.82, m["pole_blue"], 0.08), ringed("ring_b", FRONT, 0.84, 0.875, m["pole_brown"]))


def ringed(name, pole, t0, t1, mat, over=0.03):
    """A band painted round a pole from t0 to t1: a skin just over it (its surface is as uneven)."""
    return limb(name, [(*(p := pole.at(t0 + (t1 - t0) * k / 2))[:3], p[3] + over) for k in range(3)], mat, 2, 8, rough=0.05, seed=18.2, cap=(0, 0))


def across(pole, axis, a, b, way, side=0.0):
    """A pole's place for a Sail, from its value a to b along axis: the middle, the way into the panel, the radius; side moves it over."""
    t0, t1 = pole.share(axis, a), pole.share(axis, b)

    def at(v):
        t = t0 + (t1 - t0) * v
        p = pole.at(t)
        d = pole.way(t)
        w = Vector(way) - d * Vector(way).dot(d)
        return (p[0] + side, p[1], p[2]), w, p[3]
    return at


def bands(m, heart=2 / 12):
    """The paint and the pieces of a sail, the same on every panel, so that they meet round it: the hide round the crossing, then the bands."""
    return [(0.0, heart, m["hide"]), (6 / 12, 8 / 12, m["band_blue"]), (9 / 12, 10 / 12, m["band_dark"])]


def shown_through(m, heart=2 / 12):
    """The same bands on the cloth's shaded side, where the light comes through."""
    return [(0.0, heart, m["hide_dark"]), (6 / 12, 8 / 12, m["blue_under"]), (9 / 12, 10 / 12, m["dark_under"])]


def main_sail(m, add):
    """The low sail: a panel in each quarter of the cross, the front ones short, as a kite's are; its sides hang like a tent's."""
    rear, front = {}, {}
    for side in (1, -1):
        spar = SPARS[side]
        s = rear[side] = Sail(across(spar, 0, side * 2.7, side * 12.0, (0, 0, -1)), across(BACK, 2, 9.9, -14.6, (side, 0, 0)), LEVELS, (6, 6), belly=1.5, drawn=0.02, fold=0.44, seed=3.1 if side > 0 else 8.4)
        add(s.sheet(f"sail_rear{side}", m["sail"], m["sail_under"], bands=bands(m), seen=shown_through(m)), s.hem(f"hem_rear{side}", 0.25, m["hem"], (spar.at(0.985), BACK.by(2, -15.9)), 9, 5))
        if side < 0:
            add(s.patch("patch", 0.40, 0.70, 0.43, 0.735, m["sail_old"], seed=9), s.stitches("stitch", 0.40, 0.70, 0.43, 0.735, m["thong"], (4, 2)))
        s = front[side] = Sail(across(spar, 0, side * 2.7, side * 12.0, (0, 0, 1)), across(FRONT, 2, 16.0, 22.8, (side, 0, 0)), LEVELS, (6, 2), belly=0.7, drawn=0.025, fold=0.28, seed=1.7 + side)
        add(s.sheet(f"sail_front{side}", m["sail"], m["sail_under"], bands=bands(m), seen=shown_through(m)))
        add(s.hem(f"hem_front{side}", 0.25, m["hem"], (spar.at(0.985), FRONT.by(2, 24.0)), 7, 5))
        add(lacing(f"spar_lace{side}", rear[side], front[side], 0, 0.14, m["thong"], m["hide_dark"], (side * 0.5, 1, 0)))
        # The corner tied to the spar's end.
        add(coil(f"spar_tie{side}", spar.at(0.965), spar.way(0.965), spar.at(0.965)[3] + 0.14, 1.1, m["lashing"], 3, 0.17, 7))
    add(lacing("spine_lace", rear[1], rear[-1], 1, 0.14, m["thong"], m["hide_dark"], (0, 1, 0)), lacing("nose_lace", front[1], front[-1], 1, 0.14, m["thong"], m["hide_dark"], (0, 1, 0)))
    for name, pole, z in (("rear_tie", BACK, -15.8), ("front_tie", FRONT, 23.9)):
        t = pole.share(2, z)
        add(wound(name, pole.at(t), pole.way(t), pole.at(t)[3] + 0.1, m["lashing"]))


def fin(m, add):
    """The upright sail: four panels round the crossing of the backbone and the upright, painted on both sides."""
    y = BACK.by(2, FIN_Z)[1]
    up, down = ((y + 1.5, 12.3), (y - 1.5, -4.7))
    fore, aft = (FIN_Z + 1.5, -18.6), (FIN_Z - 1.5, -35.0)
    panels = {}
    for k, ends, along, z, h in (("uf", up, fore, 1, 1), ("lf", down, fore, 1, -1), ("ub", up, aft, -1, 1), ("lb", down, aft, -1, -1)):
        s = panels[k] = Sail(across(UPRIGHT, 1, *ends, (0, 0, z), 0.56), across(BACK, 2, *along, (0, h, 0), -0.54), FIN_LEVELS, (3, 3), belly=0.4, drawn=0.05, scallop=0.3, gap=0.25, fold=0.16,
                             seed=2.2 + len(panels) * 1.7, out=(1, 0, 0), columns=FIN_COLUMNS)
        add(s.sheet(f"fin_{k}", m["sail"] if k != "lb" else m["sail_old"], m["sail"] if k != "lb" else m["sail_old"], 0.24, bands(m), bands(m)))
        add(s.hem(f"fin_hem_{k}", 0.23, m["hem"], (UPRIGHT.by(1, ends[1] + 0.5 * h), BACK.by(2, along[1] + (0.7 if z > 0 else -0.6))), 5, 5))
    for name, one, two, which in (("up", "uf", "ub", 0), ("low", "lf", "lb", 0), ("fore", "uf", "lf", 1), ("aft", "ub", "lb", 1)):
        add(lacing(f"fin_lace_{name}", panels[one], panels[two], which, 0.13, m["thong"], m["hide_dark"], (1, 0, 0)))
    for name, pole, t in (("fin_head", UPRIGHT, 0.955), ("fin_foot", UPRIGHT, 0.045), ("fin_fore", BACK, BACK.share(2, -17.9))):
        add(wound(f"{name}_tie", pole.at(t), pole.way(t), pole.at(t)[3] + 0.1, m["lashing"]))
    add(bound("fin_knot", UPRIGHT, BACK, m, wedge=(0.66, 0.34, 2.6, 1.45)))


def hub(m, add):
    """The mast: a hewn post on the gearbox, through a wooden hub like a wheel's nave that every pole is let into; the drive comes out of its
    top. Half way up it the block out of which the tail's shaft runs."""
    z = MAST_Z
    add(limb("mast", [(0, -0.8, z, 1.1), (0.05, 6.0, z, 1.0), (0, 13.0, z, 0.86)], m["pole_dark"], 5, 8, rough=0.05, seed=4, cap=(0, 0)))
    add(revolve("nave", (0, 7.9, z), (0, 1, 0), [(0, 1.3), (0.1, 1.8), (0.8, 2.15), (3.0, 2.15), (3.6, 1.8), (3.7, 1.0)], m["pole_dark"], 10))
    for y, r in ((8.75, 2.15), (10.95, 2.1)):
        add(revolve(f"nave_hoop{y}", (0, y - 0.25, z), (0, 1, 0), [(0, r - 0.2), (0.02, r + 0.16), (0.5, r + 0.16), (0.52, r - 0.2)], m["iron"], 10))
    add(revolve("mast_collar", (0, 12.2, z), (0, 1, 0), [(0, 0.8), (0.03, 1.2), (0.75, 1.2), (0.8, 0.6)], m["iron"], 10))
    add(revolve("shaft", (0, 12.8, z), (0, 1, 0), [(0, 0.46), (1.6, 0.46)], m["iron"], 7))
    add(box("tail_block", (-1.55, 3.25, z - 1.75), (1.75, 5.3, z + 1.55), m["wood"], 0.25))
    add(box("tail_block_strap", (-1.68, 3.95, z - 1.88), (1.88, 4.55, z + 1.68), m["iron"], 0.08))


def gear(m, add):
    """The four legs out of the hub, the two runners they are bound to, the bar across them behind, and the litter's rails."""
    for (side, fore), p in LEGS.items():
        add(limb(f"leg{side}{fore}", p.ctrl, m["pole"], 6, 8, rough=0.07, seed=side + 3 * fore, cap=(0, 0.1)))
        add(bound(f"foot{side}{fore}", RUNNERS[side], p, m, 2, 0.2))
    y, z, r, half = REAR_BAR
    bar = Pole([(-half, y + 0.1, z - 0.3, r * 0.9), (0, y - 0.1, z, r), (half, y, z + 0.25, r * 0.95)])
    add(limb("bar", bar.ctrl, m["pole"], 4, 7, rough=0.07, seed=z, cap=(0.2, 0.2)))
    for side in (-1, 1):
        shares = (0, 0.035, 0.07, 0.105, 0.14, 0.18, 0.225, 0.27, 0.42, 0.6, 0.78, 0.92, 1)
        add(limb(f"runner{side}", RUNNERS[side].ctrl, m["runner"], shares, 8, power=2.6, flat=0.94, up=(0, 1, 0.001), rough=0.04, seed=side * 5, cap=(0.2, 0.15)))
        add(bound(f"bar_knot{side}", RUNNERS[side], bar, m, 2, 0.17, None, steps=9))
        rail = RAILS[side]
        add(limb(f"rail{side}", rail.ctrl, m["pole"], 7, 8, rough=0.06, seed=side * 2.2, cap=(0.2, 0.2)))
        add(bound(f"rail_knot{side}", LEGS[side, -1], rail, m))
    for k, (pole, t, around, length) in enumerate(STUBS):
        add(stub(f"stub_{k}", pole, t, around, length, m["pole"]))


# The bar over the runners, behind the rear feet: its height, where it lies, its radius, half its length.
REAR_BAR = (-9.45, -7.4, 0.44, 11.2)
# What the axe left on the poles: (pole, where along it, which way it stood out, how long).
STUBS = ((LEGS[1, 1], 0.24, (1, 0.3, 0.4), 0.7), (LEGS[-1, 1], 0.36, (-0.6, 0.2, 1), 0.6), (LEGS[1, -1], 0.34, (1, 0.2, -0.6), 0.7), (FRONT, 0.62, (0.5, 1, 0), 0.65), (LEGS[-1, -1], 0.72, (-1, 0.3, 0), 0.55))
# The hide bands the engine's bearers hang in: where along the rails.
BAND_Z = (1.3, 8.35, 14.7)
BEARER_X, BEARER_R = 2.75, 0.44


def sling(m, add):
    """The engine's place: two bearers under the rails in three bands of hide, boards across them, on which any engine of the bay stands, the block
    with the mast's gears on their front ends, and a hide boot laced over the coupling between it and the engine."""
    x, y, z = ENGINE
    low = y - 0.36 - BEARER_R
    for side in (-1, 1):
        add(limb(f"bearer{side}", [(side * BEARER_X, low, 0.1, 0.39), (side * (BEARER_X + 0.1), low - 0.06, 8, BEARER_R), (side * BEARER_X, low, 15.9, 0.41)], m["pole_dark"], 4, 7, rough=0.05, seed=side, cap=(0.2, 0.2)))
    rng = random.Random(4)
    for k, (a, b) in enumerate(((0.75, 2.2), (2.75, 4.1), (6.05, 7.4), (7.75, 9.2))):
        half = 3.45 + rng.uniform(-0.15, 0.2)
        add(box(f"board{k}", (-half, y - 0.36, a), (half + rng.uniform(-0.2, 0.2), y - 0.01, b), m["wood"], 0.07))
    for k, bz in enumerate(BAND_Z):
        rail = RAILS[1].by(2, bz)
        rx, ry, r = rail[0], rail[1], rail[3] + 0.13
        bow = 0.1 if k == 1 else 0.0        # the bearers' at the middle band
        half = [(rx + 0.15, ry - r * 0.98), (rx + r * 0.95, ry - r * 0.2), (rx + r * 0.55, ry + r * 0.86), (rx - r * 0.55, ry + r * 0.86), (rx - r * 1.02, ry - r * 0.1),
                (BEARER_X + 0.5 + bow, low - 0.22 - bow * 0.6), (BEARER_X + bow, low - 0.6 - bow * 0.6)]
        way = half + [(0.0, low - 0.76)] + [(-a, b) for a, b in reversed(half)]
        add(cloth(f"band{k}", [[(a, b, bz - 0.8), (a, b, bz + 0.8)] for a, b in way], m["hide"], m["hide_dark"], 0.2, up=(0, -1, 0)))
    add(box("gear_block", (-1.95, CRANK_Y - 2.05, 11.0), (1.95, CRANK_Y + 1.9, 15.3), m["pole_dark"], 0.3))
    add(box("gear_sill", (-3.3, y - 0.36, 11.7), (3.3, CRANK_Y - 1.95, 14.3), m["wood"], 0.15))
    for bz in (11.8, 14.5):
        add(box(f"gear_strap{bz}", (-2.1, CRANK_Y - 2.2, bz - 0.36), (2.1, CRANK_Y + 2.05, bz + 0.36), m["iron"], 0.1))
    # The boot: over a gimbal of hide, wide enough for the longest of the engines' shafts.
    folds = [(0.0, 1.32), (0.25, 1.5), (0.9, 1.42), (1.35, 1.62), (1.8, 1.45), (2.3, 1.7), (2.8, 1.58), (3.35, 1.78)]
    add(crumple(revolve("boot", (0, CRANK_Y, 7.75), (0, 0, 1), folds, m["hide"], 12), 0.16, 1.1, 2.0))
    add(limb("boot_tie", [(0, CRANK_Y, 7.9, 1.62), (0, CRANK_Y, 8.4, 1.62)], m["thong"], 1, 12, cap=(0, 0)))


def pilot(m, add):
    """The pilot's place: a hide slung between a bar behind the shoulders and one under the knees, each bound to the front legs, a bar for the
    feet, a stick with two horns for its grips, and a lever at the left."""
    x0, y0, z0 = SEAT
    way = [(10.2, -3.35), (11.05, -3.05), (10.75, -2.35), (9.2, -1.4), (7.2, -1.0), (5.5, -0.88), (4.65, -0.18), (4.38, 1.1), (4.36, 2.6), (4.42, 3.7), (4.3, 4.75), (3.4, 5.15), (2.6, 4.7)]
    way = [(y, z) for _, y, z, _ in spline([(0, y, z, 0) for y, z in way], 14)]
    # Half its width along it: the skin's fore legs tied over the bar behind the shoulders, its flanks, its hind legs round the bar at the knees.
    wide = (2.7, 2.75, 2.5, 2.3, 2.6, 3.1, 2.9, 2.65, 2.8, 3.0, 2.8, 2.9, 3.4, 3.55, 3.2)
    rows = []
    for j, (y, z) in enumerate(way):
        row = []
        t = j / (len(way) - 1)
        seat = min(1.0, max(0.0, (z + 0.9) / 1.2)) * (1 if t < 0.85 else 0.2)
        for i in range(7):
            s = i / 3 - 1
            w = wide[j] * (1 + (0.09 * noise.noise(Vector((j * 0.8, s * 3, 4.0))) if abs(s) == 1 else 0))
            # Its edges hang loose: outward at the back, down over the seat's sides; between its ties it is drawn into folds.
            loose = max(0.0, abs(s) - 0.55) ** 1.5 * 2.2 * math.sin(math.pi * min(1.0, 1.15 * t)) ** 2
            # Over the bar at the knees it ends as it was skinned: short in the middle, the hind legs hanging at the sides.
            leg_hangs = {len(way) - 2: 0.35, len(way) - 1: 1.0}.get(j, 0.0) * (1.5 * math.exp(-((abs(s) - 0.72) / 0.22) ** 2) - 0.55)
            fold = 0.2 * math.cos(math.tau * 1.5 * s) * (max(0.0, 1 - t / 0.35) + 1.4 * max(0.0, (t - 0.66) / 0.34))
            row.append((s * w, y0 + y - leg_hangs + (0.55 * abs(s) ** 3 - loose * 0.9 + fold) * seat, z0 + z + (0.5 * abs(s) ** 3 - loose + fold) * (1 - seat)))
        rows.append(row)
    add(cloth("seat", rows, m["hide"], m["hide_dark"], 0.26, up=(0, 1, 0.6)))
    back, knee, foot = (y0 + 10.6, z0 - 2.0), (y0 + 3.68, z0 + 4.25), (y0 - 0.42, z0 + 7.25)
    for name, (y, z), half, r in (("back_bar", back, 4.0, 0.39), ("knee_bar", knee, 7.6, 0.44), ("foot_bar", foot, 9.0, 0.44)):
        pole = Pole([(-half, y + 0.05, z - 0.1, r * 0.95), (0, y, z, r), (half, y + 0.1, z + 0.1, r * 0.92)])
        add(limb(name, pole.ctrl, m["pole"], 4, 7, rough=0.05, seed=y, cap=(0.2, 0.2)))
        for side in (-1, 1):
            if name == "knee_bar":
                add(bound(f"{name}_knot{side}", LEGS[side, 1], pole, m))
                # A loop of hide over it that carries the rail.
                rail, r2 = RAILS[side].by(2, z), 0.42
                hang = outline([(z + math.cos(math.tau * k / 8) * (r + 0.2), y + math.sin(math.tau * k / 8) * (r + 0.2)) for k in range(8)]
                               + [(z + math.cos(math.tau * k / 8) * 0.3, rail[1] + math.sin(math.tau * k / 8) * (r2 + 0.24)) for k in range(8)])
                add(strap(f"rail_loop{side}", [(rail[0], b, a) for a, b in hang], (1, 0, 0), 0.95, m["hide_dark"], 0.17))
            else:
                add(bound(f"{name}_knot{side}", LEGS[side, 1], pole, m, 2 if name == "foot_bar" else 1, 0.17, None, steps=9))
    for side in (-1, 1):
        p = LEGS[side, 1]
        # The hide's tails, tied off round the bars.
        for bar, spot in ((back, 1.95), (knee, 2.5)):
            add(limb(f"seat_tie{side}{spot}", [(side * spot - 0.32, *bar, 0.8), (side * spot + 0.32, *bar, 0.8)], m["thong"], 1, 7, cap=(0, 0)))
        # Hide wound round the leg where the pilot takes hold to climb in.
        add(limb(f"grip{side}", [(*(q := p.at(0.36 + 0.055 * k))[:3], q[3] + 0.09) for k in range(3)], m["hide_dark"], 2, 8, cap=(0.0, 0.0)))
    stick(m, add, foot, knee)


def stick(m, add, foot, knee):
    x0, y0, z0 = SEAT
    top = (0.0, y0 + 7.7, z0 + 5.6)
    add(limb("stick", [(0.05, foot[0] + 0.35, foot[1] - 0.86, 0.42), (0.1, y0 + 3.2, z0 + 6.55, 0.34), (*top, 0.38)], m["pole_dark"], 5, 7, rough=0.08, seed=8, cap=(0, 0.2)))
    for side in (-1, 1):
        way = [(side * 0.16, top[1] - 1.5, top[2] + 0.4, 0.40), (side * 0.42, top[1] + 0.1, top[2] - 0.12, 0.40), (side * 1.15, GRIP[1] - 0.75, GRIP[2] + 0.1, 0.34), (side * GRIP[0], GRIP[1] + 0.15, GRIP[2], 0.29),
               (side * 1.5, GRIP[1] + 1.25, GRIP[2] - 0.12, 0.2), (side * 1.25, GRIP[1] + 2.1, GRIP[2] - 0.3, 0.06)]
        add(limb(f"horn{side}", way, m["bone"], 7, 6, cap=(0.2, 0)))
    add(coil("horn_tie", (0.02, top[1] - 0.75, top[2] + 0.15), (0, 1, -0.2), 0.6, 0.8, m["thong"], 3, 0.15, 7))
    add(limb("stick_tie", [(-0.32, foot[0] + 0.12, foot[1] - 0.4, 0.92), (0.42, foot[0] + 0.12, foot[1] - 0.4, 0.92)], m["thong"], 1, 8, flat=0.72, up=(0, 1, 0), cap=(0, 0)))
    # The lever, on the bar at the knees.
    y, z = knee
    add(limb("lever", [(4.3, y - 1.5, z - 0.5, 0.26), (4.25, y, z - 0.72, 0.28), (4.1, y + 3.4, z - 2.4, 0.24)], m["pole_dark"], 4, 7, cap=(0.2, 0.2)))
    add(revolve("lever_knob", (4.1, y + 3.3, z - 2.36), (-0.03, 0.91, -0.41), [(0, 0.2), (0.1, 0.42), (0.45, 0.46), (0.75, 0.2)], m["bone"], 8))
    add(limb("lever_tie", [(3.95, y, z - 0.38, 0.9), (4.55, y, z - 0.38, 0.9)], m["thong"], 1, 8, flat=0.72, up=(0, 1, 0), cap=(0, 0)))


def tail(m, add):
    """The shaft to the tail, in two bearings that hang from the backbone on short poles, and the block at the backbone's end that turns its
    drive outward to the tail rotor."""
    a, b = (Vector(p) for p in SHAFT)

    def on(z):
        return a.lerp(b, (z - a.z) / (b.z - a.z))

    add(limb("tail_shaft", [(*a, 0.33), (*on(-12), 0.34), (*b, 0.31)], m["pole_dark"], (0, 0.33, 0.66, 1), 8, cap=(0, 0)))
    for z in (-4.6, -17.0):
        top, low = BACK.by(2, z), on(z)
        add(limb(f"hanger{z}", [(top[0] + 0.45, top[1] - 0.1, z, 0.33), (low.x, low.y - 0.7, z, 0.37)], m["pole"], 2, 7, rough=0.06, seed=z, cap=(0.2, 0.2)))
        add(limb(f"bearing{z}", [(low.x, low.y, z + 0.75, 0.58), (low.x, low.y, z - 0.75, 0.62)], m["hide_dark"], 1, 8, cap=(0.2, 0.2)))
        add(coil(f"hanger_tie{z}", (top[0] + 0.12, top[1], z), BACK.way(BACK.share(2, z)), top[3] + 0.28, 0.7, m["thong"], 2, 0.16, 8))
    x, y, z = TAIL_HUB
    add(box("end_block", (-0.95, y - 1.05, z - 1.0), (1.7, y + 1.05, z + 1.3), m["wood"], 0.22))
    for bz in (z - 0.4, z + 0.7):
        add(box(f"end_strap{bz}", (-1.06, y - 1.16, bz - 0.24), (1.81, y + 1.16, bz + 0.24), m["iron"], 0.07))
    add(revolve("tail_axle", (1.6, y, z), (1, 0, 0), [(0, 0.8), (0.3, 0.8), (0.32, 0.34), (x - 0.8, 0.34)], m["iron"], 8))


def ropes(m, add):
    """The ropes, each holding something: from the spar's ends and the nose down to the runners, which keep the poles bent, and from the fin's foot
    to the runners' ends, which keeps the tail from swinging."""
    for side in (-1, 1):
        tip, x = SPARS[side].at(0.965), side * RUNNER_X
        # Behind the fuel skins, the largest too.
        add(rope(f"guy_spar{side}", (tip[0], tip[1] - 0.3, tip[2]), (x, RUNNER_Y + 0.5, 2.6), 0.24, m["rope"], row=0))
        add(wound(f"guy_spar_tie{side}", (x, RUNNER_Y, 2.6), (0, 0, 1), 0.69, m["lashing"], 2, 0.18))
        nose = FRONT.at(0.95)
        curl = (side * 9.2, -5.0, 38.55)
        add(rope(f"guy_nose{side}", (nose[0], nose[1] - 0.2, nose[2]), curl, 0.24, m["rope"], row=1))
        add(wound(f"guy_nose_tie{side}", curl, (0, 1, 0.1), 0.41, m["lashing"]))
        foot = UPRIGHT.at(0.045)
        add(rope(f"guy_fin{side}", (foot[0], foot[1], foot[2]), (side * 9.56, RUNNER_Y + 0.6, -15.6), 0.22, m["rope"], row=2))
        add(wound(f"guy_fin_tie{side}", (side * 9.57, RUNNER_Y + 0.25, -15.6), (0, 0, 1), 0.57, m["lashing"], 2, 0.18))
    add(coil("nose_tie", FRONT.at(0.945), FRONT.way(0.945), FRONT.at(0.945)[3], 1.1, m["lashing"], 3, 0.17, 7))


def rags(m, add):
    """What its pilot reads the air by: rags at the nose and the fin's head, and a kite's own tail of rags at the backbone's end."""
    h, nose = UPRIGHT.at(0.985), FRONT.at(0.985)
    add(ribbon("tell_head", (h[0], h[1] - 0.2, h[2] - 0.2), (0.12, -0.12, -1), 6.0, 0.95, m["tell"], seed=2.0, fall=0.45, across=(0.5, 1, 0.1), n=7))
    add(ribbon("tell_nose", (nose[0], nose[1] - 0.45, nose[2] - 0.1), (0.25, -0.9, -0.45), 3.6, 0.8, m["tell"], seed=0.4, fall=0.2, across=(0.8, 0.1, 0.3), n=5))
    e = BACK.at(0.985)
    add(bows("kite_tail", (e[0], e[1] - 0.4, e[2]), ((0.05, -1.8, -0.25), (0.1, -1.8, -0.4), (0.0, -1.7, -0.5), (0.0, -1.6, -0.6)), (0.3, 0.62, 0.94), (m["tell"], m["band_blue"], m["tell"]), m["rope"], 0.95, 5))


# --- what the slots draw --------------------------------------------------------------------------------------------------------------------

def build_skin(m):
    """A full fuel skin on the right rail, about the point where it hangs: a sewn sack of tarred hide, its hind end gathered into one knot, its
    neck with a stopper of wood ahead, in two hide straps over the rail."""
    x, y = -2.2, -1.75
    body = [(0.0, 0.62), (0.3, 1.02), (0.95, 1.5), (2.1, 1.86), (3.9, 2.0), (5.7, 1.86), (7.1, 1.42), (8.0, 0.95), (8.5, 0.62)]
    parts = [crumple(revolve("skin", (x, y, -4.2), (0, 0.02, 1), body, m["tar"], 13), 0.4, 2.0, 3.0)]
    # Behind the knot the hide's end stands out in a short frill.
    parts.append(limb("knot", [(x, y, -3.9, 0.66), (x, y - 0.06, -4.55, 0.4), (x, y - 0.14, -4.95, 0.52), (x, y - 0.3, -5.5, 0.86)], m["tar"], 4, 8, rough=0.16, seed=2.0, cap=(0, 0)))
    parts.append(limb("knot_tie", [(x, y - 0.02, -4.38, 0.6), (x, y - 0.09, -4.76, 0.58)], m["thong"], 1, 7, cap=(0, 0)))
    parts.append(limb("neck", [(x, y + 0.2, 3.7, 0.95), (x + 0.1, y + 0.72, 4.8, 0.6), (x + 0.15, y + 1.3, 5.45, 0.42), (x + 0.15, y + 1.75, 5.8, 0.52)], m["tar"], 5, 8, cap=(0, 0.1)))
    parts.append(limb("neck_tie", [(x + 0.14, y + 1.13, 5.28, 0.58), (x + 0.15, y + 1.45, 5.54, 0.56)], m["thong"], 1, 7, cap=(0, 0)))
    parts.append(revolve("stopper", (x + 0.15, y + 1.75, 5.8), (0, 0.78, 0.6), [(0, 0.3), (0.5, 0.34), (0.55, 0.45), (0.8, 0.42), (0.9, 0.2)], m["pole_dark"], 7))
    # The seam it was sewn up with, along its outer side.
    seam = [(x - 1.02 * q * math.cos(0.35), y + 0.02 * (z + 4.2) - 1.02 * q * math.sin(0.35), z) for z, q in ((-3.2, 1.55), (-1.6, 1.9), (0.0, 2.0), (1.6, 1.88), (2.9, 1.45))]
    parts.append(limb("seam", [(*p, 0.12) for p in seam], m["thong"], 6, 4, cap=(0, 0)))
    for z, q in ((-1.9, 1.9), (2.2, 1.84)):
        ring = outline([(0.68 * math.cos(math.tau * k / 24), 0.68 * math.sin(math.tau * k / 24)) for k in range(24)]
                       + [(x + (q + 0.13) * math.cos(math.tau * k / 24), y + 0.02 * (z + 4.2) + (q + 0.13) * math.sin(math.tau * k / 24)) for k in range(24)])
        parts += strap(f"skin_strap{z}", [(a, b, z) for a, b in ring], (0, 0, 1), 0.95, m["hide"], 0.18, m["hide_dark"])
    return parts


def build_empty_skin(m):
    """An empty bay's skin, about the same point: limp, doubled over the rail and tied to it."""
    rows = []
    for j in range(9):
        f = j / 8
        z = -3.4 + 6.8 * f
        long = 0.62 + 0.5 * math.sin(math.pi * (0.06 + 0.88 * f)) ** 0.6 + 0.12 * noise.noise(Vector((f * 3.1, 2.0, 0)))
        row = []
        for x, y, hang in ((0.78, -1.9, 0.6), (0.8, -0.9, 0.5), (0.66, 0.22, 0), (0.0, 0.74, 0), (-0.7, 0.26, 0), (-1.06, -1.0, 0.6), (-1.34, -2.4, 1), (-1.15, -3.8, 1)):
            ply = hang * (0.5 * math.sin(7.5 * f + 0.5 * y + 1.0) + 0.45 * math.sin(math.pi * f) * (-1 if x < 0 else 1))
            row.append((x + ply, y * (long if hang else 1), z + 0.06 * (2 * f - 1) * y * (1 if hang else 0)))
        rows.append(row)
    n = rows[7][-1]
    parts = [cloth("empty_skin", rows, m["tar"], None, 0.36, up=(-0.5, 1, 0)), coil("empty_tie", (0, -0.12, 0.6), (0, 0, 1), 0.86, 0.6, m["thong"], 2, 0.16, 8, 1.06)]
    parts.append(limb("neck", [(n[0] + 0.1, n[1] + 0.6, n[2] - 0.3, 0.55), (n[0], n[1] - 0.4, n[2] + 0.1, 0.36), (n[0], n[1] - 1.0, n[2] + 0.35, 0.45)], m["tar"], 4, 7, cap=(0, 0.2)))
    parts.append(limb("neck_tie", [(n[0], n[1] - 0.25, n[2] + 0.06, 0.5), (n[0], n[1] - 0.6, n[2] + 0.18, 0.48)], m["thong"], 1, 7, cap=(0, 0)))
    return parts


def build_chock(m):
    """A block of hewn timber, hollowed for the round belly of a flat aero engine, whose sump and carburettor hang under it: one stands ahead
    of them and one behind."""
    shape = [(-3.1, 0.0), (3.1, 0.0), (3.0, 0.62), (1.62, 1.72), (1.18, 1.78), (0.98, 1.47), (-0.98, 1.47), (-1.18, 1.78), (-1.62, 1.72), (-3.0, 0.62)]
    return [prism("chock", (0, 0, 0), (0, 0, 1), shape, 0.36, m["wood"])]


# --- the rotors ---------------------------------------------------------------------------------------------------------------------------

def turn(p, a):
    """Game point p turned by a about +y (a point on +z goes toward +x): the way the rotor turns, so a blade on +z leads with its +x edge."""
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def pitched(place, rows, degrees):
    """Sections [(out, lift, [(ahead, up)])] put into the rotor by place(ahead, up, out), each pitched by that angle, its leading edge up."""
    out = []
    for r, lift, section in rows:
        a = math.radians(degrees(r))
        c, s = math.cos(a), math.sin(a)
        out.append([place(x * c - y * s, x * s + y * c + lift, r) for x, y in section])
    return out


def build_rotor(m, radius):
    """The main rotor about its hub, turning about +y: three blades, each a pole for its leading edge with a long narrow sail wrapped round it and
    laced over battens, so that its trailing edge swings in between them; near their tips the bands of the sails. The hub is wood bound in iron."""
    parts = []

    def add(*obs):
        parts.extend(o for ob in obs for o in (ob if isinstance(ob, (list, tuple)) else [ob]))

    add(revolve("hub", (0, -1.0, 0), (0, 1, 0), [(0, 0.8), (0.1, 1.45), (0.65, 1.75), (1.6, 1.75), (2.05, 1.4), (2.15, 0.7), (2.7, 0.55), (2.8, 0.2)], m["pole_dark"], 11))
    for y in (-0.7, 0.78):
        add(revolve(f"hoop{y}", (0, y - 0.2, 0), (0, 1, 0), [(0, 1.3), (0.02, 1.9 if y < 0 else 1.82), (0.38, 1.9 if y < 0 else 1.82), (0.4, 1.3)], m["iron"], 11))
    rise = math.tan(CONE)
    first, last = 8.4, radius - 1.3
    battens = [first + (last - first) * k / 5 for k in range(6)]
    blue, dark = (battens[4], battens[4] + (last - battens[4]) * 0.52), (battens[4] + (last - battens[4]) * 0.68, battens[4] + (last - battens[4]) * 0.84)

    def pole_r(r):
        return 0.6 - 0.24 * r / radius

    def lift(r):
        # It droops under its own weight.
        return r * rise * 1.35 - 0.9 * (r / radius) ** 2

    def chord(r):
        full = 1.5 + 1.75 * math.sin(math.pi / 2 * min(1.0, (r - first) / 7.5)) if r < first + 7.5 else 3.25 - 1.35 * ((r - first - 7.5) / (last - first - 7.5)) ** 1.3
        k = (r - first) / (battens[1] - battens[0])
        k -= math.floor(k + 1e-6)
        return full - 0.42 * 4 * k * (1 - k)

    def pitch(r):
        return 8 * (1 - 0.6 * r / radius)

    for i in range(3):
        ang = math.radians(REST) + math.tau * i / 3

        def place(x, y, r, ang=ang):
            return turn((x, y, r), ang)

        def section(r, i=i):
            p, c = pole_r(r) + 0.13, chord(r)
            sag = 0.1 * noise.noise(Vector((r * 0.4, i * 3.1, 1.0)))
            return [(p, 0.0), (p * 0.72, p * 0.72), (0.0, p * 1.02), (-c * 0.42, p * 0.55 + sag), (-c, 0.12), (-c, -0.12), (-c * 0.42, -p * 0.3 + sag), (0.0, -p), (p * 0.72, -p * 0.72)]

        def cloth_piece(name, r0, r1, mat, n):
            rows = [(r, lift(r), section(r)) for r in (r0 + (r1 - r0) * k / n for k in range(n + 1))]
            add(sawn(name, pitched(place, rows, pitch), mat, 13))

        add(limb(f"pole{i}", [(*place(0, lift(r), r), pole_r(r)) for r in (1.2, 5.0, first + 1.5)], m["pole"], 3, 8, rough=0.04, seed=i, cap=(0, 0)))
        add(limb(f"pole_end{i}", [(*place(0, lift(r), r), pole_r(r)) for r in (last - 1, radius)], m["pole"], 1, 8, cap=(0, 0.3)))
        cloth_piece(f"sail_a{i}", first, blue[0], m["sail"], 12)
        cloth_piece(f"band_a{i}", *blue, m["band_blue"], 3)
        cloth_piece(f"sail_b{i}", blue[1], dark[0], m["sail"], 1)
        cloth_piece(f"band_b{i}", *dark, m["band_dark"], 1)
        cloth_piece(f"sail_c{i}", dark[1], last, m["sail"], 1)
        for k, b in enumerate(battens):
            c, p = chord(b), pole_r(b)
            a = math.radians(pitch(b))
            ends = [(0.0, p + 0.2), (-c * 0.45, p * 0.55 + 0.27), (-c - 0.35, 0.2)]
            way = [(*place(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a) + lift(b), b), 0.17 if j else 0.21) for j, (x, y) in enumerate(ends)]
            add(limb(f"batten{i}{k}", way, m["pole_dark"], 2, 4, cap=(0.2, 0.2)))
            add(limb(f"batten_tie{i}{k}", [(*place(0, lift(r), r), p + 0.24) for r in (b - 0.4, b + 0.4)], m["thong"], 1, 7, cap=(0, 0)))
        for r0, r1 in ((2.0, 3.5), (5.0, 6.6)):
            add(limb(f"wrap{i}{r0}", [(*place(0, lift(r), r), pole_r(r) + 0.14) for r in (r0, r1)], m["iron"] if r0 < 3 else m["hide_dark"], 1, 8, cap=(0, 0)))
    return parts


def build_tail_rotor(m):
    """The tail rotor about its hub, turning about +x: four paddles, a stick with a patch of the sails' cloth bent round it each."""
    parts = [revolve("hub", (-0.55, 0, 0), (1, 0, 0), [(0, 0.5), (0.1, 0.98), (0.95, 0.98), (1.1, 0.55), (1.4, 0.3)], m["iron"], 10)]
    for i in range(4):
        a = math.tau * (i + 0.5) / 4 + 0.2

        def place(x, y, r, a=a):
            # Out along r in the y-z plane, across it x, along the axle y.
            return (y, math.cos(a) * r - math.sin(a) * x, math.sin(a) * r + math.cos(a) * x)

        def section(r):
            t = (r - 1.5) / (TAIL_RADIUS - 1.7)
            c = 0.95 + 0.85 * math.sin(math.pi * min(1.0, 0.15 + 0.62 * t))
            return [(0.36, 0.0), (0.2, 0.32), (-c * 0.5, 0.2), (-c, 0.09), (-c, -0.09), (-c * 0.5, -0.1), (0.2, -0.32)]

        def piece(name, r0, r1, mat, n):
            rows = [(r, 0.0, section(r)) for r in (r0 + (r1 - r0) * k / n for k in range(n + 1))]
            parts.append(sawn(f"{name}{i}", pitched(place, rows, lambda r: 24 - 3 * r), mat))

        parts.append(limb(f"stick{i}", [(*place(0, 0, r), 0.28) for r in (0.4, 1.8)], m["pole_dark"], 1, 7, cap=(0, 0)))
        parts.append(limb(f"stick_end{i}", [(*place(0, 0, r), 0.22) for r in (TAIL_RADIUS - 0.4, TAIL_RADIUS)], m["pole_dark"], 1, 6, cap=(0, 0.2)))
        piece("paddle", 1.5, 3.3, m["sail_old"], 3)
        piece("paddle_tip", 3.3, TAIL_RADIUS - 0.2, m["band_blue"], 2)
    return parts


# --- writing it out -----------------------------------------------------------------------------------------------------------------------

# What a painted band leaves of its cloth's (or its pole's) colour.
PAINT = {"BandDark": (0.41, 0.33, 0.32), "BandBlue": (0.40, 0.53, 0.78), "BandDarkUnder": (0.51, 0.45, 0.43), "BandBlueUnder": (0.495, 0.61, 0.82), "PoleBlue": (0.52, 0.68, 0.96), "PoleBrown": (0.55, 0.49, 0.47)}


def ramp(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def dirt(p, name):
    """The dirt and the paint (a vertex colour factor each of red, green and blue): on the cloth stains, the rotor head's grease round the mast
    and the exhaust's soot; soot round the engine, darker toward the ground; a painted band is its colour over the cloth's, worn through in
    patches."""
    x, y, z = p
    k = noise.noise(Vector((x / 6.0, y / 6.0, z / 6.0)))
    fine = noise.noise(Vector((x / 2.1 + 9, y / 2.1, z / 2.1)))
    base = 0.93 + 0.13 * k + 0.05 * fine
    tone = (1.0, 1.0, 1.0)
    if name.startswith(("Sail", "Band", "Hide", "Hem", "Tell")):
        base *= 0.9 + 0.1 * ramp(-6, 8, y)
        stain = ramp(0.08, 0.42, noise.noise(Vector((x / 4.4 + 3, y / 4.4 + 7, z / 5.2))) + 0.35 * fine)
        grease = 1 - ramp(3.0, 8.5, math.hypot(x, z - MAST_Z) + 1.8 * fine)
        base *= (1 - 0.15 * stain) * (1 - 0.3 * grease)
        tone = (1.0, 1.0 - 0.05 * stain - 0.03 * grease, 1.0 - 0.12 * stain - 0.08 * grease)
    else:
        base *= 0.74 + 0.26 * ramp(-11, -3, y)
        base *= 0.82 + 0.18 * ramp(3, 8, math.dist(p, (0, -3.0, 5.0)))
    if name in PAINT:
        wear = min(1.0, max(0.0, 0.5 + 1.5 * noise.noise(Vector((x / 2.6, y / 2.6 + 4, z / 2.6))) - 0.42))
        return tuple(base * c * (q + (1 - q) * wear * 0.75) for q, c in zip(PAINT[name], tone))
    return tuple(base * c for c in tone)


def materials():
    cloth_, cloth_n = "Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"
    hide_, hide_n = "Leatheresque_DIF.dds", "Leatheresque_NML.dds"

    def sail(name, tint, tile=13):
        return tiled_material(name, cloth_, tile, cloth_n, rough=0.92, tint=tint)

    def peeled(name, tint, tile=10):
        return tiled_material(name, "bough.png", tile, own=True, rough=0.97, tint=tint)

    canvas, lit = (0.61, 0.59, 0.515), (0.92, 0.885, 0.775)
    end = tiled_material("EndGrain", "Scratch_C_82.dds", 9, None, rough=0.95, tint=(0.34, 0.30, 0.27))
    END_GRAIN.update({wood: end for wood in ("Pole", "PoleDark", "Runner", "PoleBlue")})
    return {
        "sail": sail("Sail", canvas), "sail_under": sail("SailUnder", lit), "sail_old": sail("SailOld", (0.47, 0.46, 0.40), 11), "hem": sail("Hem", (0.48, 0.47, 0.41), 8),
        "band_dark": sail("BandDark", canvas), "band_blue": sail("BandBlue", canvas), "dark_under": sail("BandDarkUnder", lit), "blue_under": sail("BandBlueUnder", lit),
        "tell": sail("Tell", (0.58, 0.525, 0.41), 9),
        "hide": tiled_material("Hide", hide_, 12, hide_n, rough=0.85, tint=(0.55, 0.49, 0.455)),
        "hide_dark": tiled_material("HideDark", hide_, 9, hide_n, rough=0.85, tint=(0.46, 0.42, 0.42)),
        "tar": tiled_material("Tar", hide_, 8, hide_n, rough=0.7, tint=(0.62, 0.56, 0.56)),
        "pole": peeled("Pole", (0.44, 0.37, 0.315)), "pole_dark": peeled("PoleDark", (0.35, 0.285, 0.24)), "runner": peeled("Runner", (0.395, 0.33, 0.28), 11),
        "pole_blue": peeled("PoleBlue", (0.455, 0.41, 0.355)), "pole_brown": peeled("PoleBrown", (0.44, 0.37, 0.315)),
        "wood": tiled_material("Wood", "OldTimber_DIF.dds", 16, "OldTimber_NML.dds", rough=0.88, tint=(0.52, 0.45, 0.38)),
        "bone": peeled("Bone", (0.70, 0.63, 0.50), 16),
        "rope": tiled_material("Rope", "rope.png", 3.0, own=True, rough=0.95, tint=(0.39, 0.355, 0.315)), "lashing": tiled_material("RopeLash", "rope.png", 3.0, own=True, rough=0.95, tint=(0.47, 0.435, 0.395)),
        "thong": tiled_material("Thong", hide_, 5, hide_n, rough=0.9, tint=(0.46, 0.39, 0.35)),
        "iron": tiled_material("Iron", "BoneLoop_DIF.dds", 9, "BoneLoop_NML.dds", rough=0.6, metal=0.5, tint=(1.0, 1.0, 1.0)),
    }


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = materials()
    used = []

    def write(parts, name, shade=(0.86, 1.0)):
        rng = random.Random(name)
        count = {}
        for ob in parts:
            vary(ob, rng, shade)
            if ob.get("cord"):
                for shift in ob.data.attributes["uv_shift"].data:
                    shift.vector = (0.0, 0.0)
            kind = ob.name.rstrip("-.0123456789")
            count[kind] = count.get(kind, 0) + sum(len(p.vertices) - 2 for p in ob.data.polygons)
        print("triangles by part:", ", ".join(f"{k} {n}" for k, n in sorted(count.items(), key=lambda c: -c[1])))
        ob = join(name, parts, angle=50, weighted=False)
        smooth_cords(ob, ("Rope", "Thong"))
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, "MadBeepKite", os.path.join(OUT_DIR, f"madbeep_kite_{name}.mesh"), dirt))
        print(f"{name}: {sum(len(p.vertices) - 2 for p in ob.data.polygons)} triangles")
        return ob

    body = write(build_body(m), "body")
    skin, empty = write(build_skin(m), "skin"), write(build_empty_skin(m), "skin_empty")
    write(build_chock(m), "chock")
    rotor, tail_rotor = write(build_rotor(m, ROTOR_RADIUS), "rotor"), write(build_tail_rotor(m), "tailrotor")
    write(build_rotor(m, LONG_RADIUS), "rotor_long")
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_kite.material"), "MadBeepKite", used, OUT_DIR)
    if PICTURE:
        x, y, z = SKIN
        # One blade over the tail: the others leave the pilot's place in sight and the corners behind free for the window's boxes.
        turned = (0, 0, math.radians(60 - REST))
        picture([body], PICTURE, copies=[placed(rotor, ROTOR_HUB, turned), placed(tail_rotor, TAIL_HUB), placed(skin, (-x, y, z)), placed(empty, (x, y, z), (0, 0, math.pi))])


main()
