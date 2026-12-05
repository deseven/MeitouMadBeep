"""Builds the Geep in Blender (headless) and writes the game meshes: a small open scout cobbled together from scrap on the lines of the
classic quarter-ton field car, one seat on its centreline behind the bare cowl (no windshield), a salvaged bonnet over a slotted grille,
mismatched flat-topped fenders, welded patch plates, and its load (a tarp-covered bundle, two boxes, a rolled tarp) in the tub behind the
seat; a spare wheel and a fuel can on the back, the shovel on its left.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_geep.py -- <textures dir> <out dir> [--preview <png>]

Drawn as the Rat is (blendkit's tiled export): the game's building textures and their normal maps tiled over the parts (the Rat's
rusted orange paint and steel, a green-painted bonnet, corroded and red-painted scrap, canvas, chequer plate), ambient occlusion and grime in
the vertex colours; the tyres and the seat are the Rat's own rubber and leather (art/textures), the lamps' glass the engine texture. Writes madbeep_geep_body.mesh, madbeep_geep_wheel.mesh and madbeep_geep.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the left, y up, z forward, origin at the physics box's middle): the box
is 15 by 6 by 24 (a short bonnet and load bed round a full-size cockpit), the wheels at (+-6.3, -3, +-7.6), radius 3, width 2, so the ground
at rest is at y -6. The seat's cushion has its
top at y 0 and its middle at z -3 (MadBeepMod's seat is 4.5 under and 1.5 behind that). Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, strip, reset, tiled_material,
                      torus, tube, write_tiled_materials)

WHEEL_RADIUS, WHEEL_WIDTH = 3.0, 2.0
WHEEL_X, WHEEL_Z = 6.3, 7.6
# The tub: its sides' outer face, the floor's top, the rim's height, its back and the cowl's front; the grille's back (the bonnet's front).
SIDE_X, FLOOR_Y, RIM_Y, BACK_Z, COWL_Z = 6.2, -2.0, 2.9, -10.4, 4.4
# The exhaust's tip under the back, pointing back, out and up a little (0.3, 0.4, -1.7).
EXHAUST_END = (4.8, -3.0, BACK_Z - 0.8)
NOSE_Z = 9.9
# The seat: its cushion's middle along z and half its width.
SEAT_Z, SEAT_HALF = -3.0, 2.3


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    chassis(m, add)
    tub(m, parts)
    patches(m, add)
    front(m, parts)
    cockpit(m, add)
    load(m, add)
    rear(m, add)
    fittings(m, add)
    return parts


def chassis(m, add):
    """The ladder frame, the differentials (the game draws the drive axles from their middles to the wheels) with the driveshaft between them,
    the leaf springs, the floor and the exhaust, under the tub."""
    for side in (-1, 1):
        add(box(f"frame{side}", (side * 3.2 - 0.4, -3.6, BACK_Z - 0.6), (side * 3.2 + 0.4, -2.6, NOSE_Z + 0.8), m["dark"], 0.1))
        for z in (WHEEL_Z, -WHEEL_Z):
            add(box(f"spring{side}{z}", (side * 3.2 - 0.3, -3.4, z - 2.4), (side * 3.2 + 0.3, -3.0, z + 2.4), m["dark"], 0.1))
    for z in (WHEEL_Z, -WHEEL_Z):
        add(cylinder(f"diff{z}", (0.0, -3.0, z), 1.0, 1.0, m["dark"], axis="z", segments=14, bevel=0.15))
    add(tube("driveshaft", [(0, -3.0, WHEEL_Z - 0.5), (0, -3.0, -WHEEL_Z + 0.5)], 0.28, m["dark"]))
    add(box("floor", (-SIDE_X + 0.3, -2.6, BACK_Z + 0.3), (SIDE_X - 0.3, FLOOR_Y, COWL_Z - 0.6), m["plate"], 0.1))
    # The inline-four's exhaust: down the right under the floor through a muffler (ahead of the rear wheel), out under the back, its tip
    # (EXHAUST_END) turned out and up a little: MadBeepMod's exhaust outlet.
    add(tube("exhaust", [(2.5, -3.3, 4.0), (4.4, -3.5, 1.0), (4.5, -3.5, -2.0), (4.5, -3.4, BACK_Z + 0.9), EXHAUST_END], 0.3, m["dark"]))
    add(cylinder("muffler", (4.4, -3.5, -1.2), 0.85, 4.0, m["dark"], axis="z", segments=14, bevel=0.3))


def side_top(z):
    """The height of a tub side's top edge at z: the rim, dipping low at the open entry beside the seat."""
    profile = [(COWL_Z, RIM_Y + 0.5), (2.8, 2.2), (1.2, 0.6), (-4.4, 0.6), (-5.8, 1.9), (-6.6, RIM_Y), (BACK_Z, RIM_Y)]
    return interpolate(profile, z)


def side_bottom(z):
    """The height of a tub side's bottom edge at z: the floor's underside, arched over the rear wheel."""
    rise = (WHEEL_RADIUS + 0.8) ** 2 - (z + WHEEL_Z) ** 2
    return max(-2.6, -3.2 + math.sqrt(rise)) if rise > 0 else -2.6


def interpolate(profile, z):
    """The y of a (z, y) profile ordered by falling z, at z."""
    for (z0, y0), (z1, y1) in zip(profile, profile[1:]):
        if z1 <= z <= z0:
            return y0 + (y1 - y0) * (z0 - z) / (z0 - z1)
    return profile[-1][1]


def tub(m, parts):
    """The open tub: its sides (an entry dipped low beside the seat, an arch over each rear wheel) with a welded tube rim, the wheel wells inside,
    the cowl and the rear panel."""
    add = parts.append
    arch = WHEEL_RADIUS + 0.8
    zs = [COWL_Z, 3.6, 2.8, 2.0, 1.2, -1.0, -4.4, -5.1, -5.8, -6.6] + [-WHEEL_Z + arch - arch / 8 * i for i in range(17)] + [BACK_Z]
    zs = [z for z in zs if z >= BACK_Z]
    zs = sorted(set(round(z, 3) for z in zs), reverse=True)
    for side in (-1, 1):
        x0, x1 = sorted((side * (SIDE_X - 0.3), side * SIDE_X))
        for i, (za, zb) in enumerate(zip(zs, zs[1:])):
            points = [(x, y, z) for x in (x0, x1) for z in (za, zb) for y in (side_bottom(z), side_top(z))]
            add(hull(f"side{side}_{i}", points, m["paint"], 0.04))
        add(tube(f"rim{side}", [(side * (SIDE_X - 0.15), side_top(z) + 0.1, z) for z in zs if z <= 2.8], 0.2, m["steel"]))
        # The wheel well inside the tub over the rear wheel, a step for the load behind the seat.
        add(box(f"well{side}", (min(side * 3.9, side * (SIDE_X - 0.3)), FLOOR_Y, BACK_Z + 0.3), (max(side * 3.9, side * (SIDE_X - 0.3)), 1.4, -6.0),
                m["paint"], 0.2))
        # A grab handle on the rear quarter.
        add(tube(f"grab{side}", [(side * SIDE_X, 1.9, BACK_Z + 0.6), (side * (SIDE_X + 0.4), 1.9, BACK_Z + 1.0),
                                 (side * (SIDE_X + 0.4), 1.9, BACK_Z + 2.4), (side * SIDE_X, 1.9, BACK_Z + 2.8)], 0.12, m["dark"]))
    add(box("back", (-SIDE_X, -2.6, BACK_Z - 0.3), (SIDE_X, RIM_Y, BACK_Z), m["paint"], 0.1))
    add(tube("back_rim", [(-SIDE_X + 0.15, RIM_Y + 0.1, BACK_Z - 0.15), (SIDE_X - 0.15, RIM_Y + 0.1, BACK_Z - 0.15)], 0.2, m["steel"]))
    add(hull("cowl", [(x, y, z) for x in (-SIDE_X + 0.06, SIDE_X - 0.06)
                      for (y, z) in ((-2.54, COWL_Z + 0.06), (RIM_Y + 0.5, COWL_Z + 0.06), (-2.54, 2.8), (RIM_Y + 0.5, 3.2))],
             m["paint"], 0.15))


def plate(add, name, lo, hi, mat, axis):
    """A scrap plate from game corners lo..hi welded on, a rivet near each corner on its face across axis ("x", "y" or "z")."""
    add(box(name, lo, hi, mat, 0.05))
    k = "xyz".index(axis)
    face = hi[k] if hi[k] >= 0 else lo[k]
    others = [i for i in range(3) if i != k]
    for n, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = [0.0, 0.0, 0.0]
        p[k] = face
        for i, pick in zip(others, (a, b)):
            p[i] = lo[i] + 0.35 if pick == 0 else hi[i] - 0.35
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.12, 0.12, mat, axis=axis, segments=8, bevel=0.0))


def patches(m, add):
    """The scrap plates welded over the tub's holes, each of another sheet than the one under it."""
    plate(add, "patch_l", (-SIDE_X - 0.12, -2.3, -4.2), (-SIDE_X + 0.02, -0.1, 1.0), m["salvage"], "x")
    plate(add, "patch_lr", (-SIDE_X - 0.12, 0.8, BACK_Z + 0.2), (-SIDE_X + 0.02, 2.6, BACK_Z + 1.4), m["rust"], "x")
    plate(add, "patch_r", (SIDE_X - 0.02, -2.3, -4.6), (SIDE_X + 0.12, 0.3, 2.0), m["patch"], "x")
    plate(add, "patch_rr", (SIDE_X - 0.02, 0.8, BACK_Z + 0.3), (SIDE_X + 0.12, 2.6, BACK_Z + 3.0), m["salvage"], "x")
    plate(add, "patch_back", (-2.9, -2.3, BACK_Z - 0.42), (-0.9, 0.6, BACK_Z - 0.28), m["rust"], "z")


def front(m, parts):
    """The flat bonnet, the engine bay under it, the fenders, the slotted grille with its lamps, and the bumper."""
    add = parts.append
    add(hull("bonnet", [(x, y, z) for z in (COWL_Z, NOSE_Z) for (x, y) in ((-4.4, 2.6), (4.4, 2.6), (-4.2, 3.9), (4.2, 3.9))], m["salvage"], 0.15))
    add(tube("hinge", [(0, 3.95, COWL_Z + 0.2), (0, 3.95, NOSE_Z - 0.2)], 0.1, m["steel"]))
    plate(add, "bonnet_patch", (-3.6, 3.85, 5.6), (-1.0, 4.0, 8.8), m["rust"], "y")
    for side in (-1, 1):
        add(box(f"latch{side}", (side * 4.45 - 0.15, 2.4, 6.8), (side * 4.45 + 0.15, 3.1, 7.4), m["dark"], 0.05))
    add(box("bay", (-4.1, -2.4, COWL_Z), (4.1, 2.6, NOSE_Z - 0.1), m["dark"], 0.2))

    # Flat-topped fenders from the cowl over the front wheels, dropping to the bumper; each on a panel inboard of its wheel.
    fender = [(-1.0, COWL_Z - 0.6), (1.4, 5.0), (2.3, 5.8), (2.4, 9.0), (1.6, 10.6), (-0.4, 11.2)]
    for side in (-1, 1):
        x0, x1 = sorted((side * 4.3, side * 7.6))
        parts.extend(strip(f"fender{side}", fender, x0, x1, 0.25, m["rust"] if side < 0 else m["patch"]))
        p0, p1 = sorted((side * 4.2, side * 4.5))
        add(box(f"fender_panel{side}", (p0, -2.4, 5.0), (p1, 2.4, NOSE_Z + 0.4), m["steel"], 0.05))

    grille(m, add)
    bz = NOSE_Z + 1.5
    add(tube("bumper", [(-7.6, -2.0, bz - 0.6), (-7.0, -2.0, bz), (7.0, -2.0, bz), (7.6, -2.0, bz - 0.6)], 0.5, m["steel"]))
    for side in (-1, 1):
        add(tube(f"bumper_stay{side}", [(side * 3.2, -2.0, bz), (side * 3.2, -2.9, NOSE_Z + 0.1)], 0.3, m["steel"]))
    for side in (-1, 1):
        add(box(f"horn{side}", (side * 2.0 - 0.4, -2.7, NOSE_Z + 0.5), (side * 2.0 + 0.4, -1.6, NOSE_Z + 0.9), m["dark"], 0.05))
        add(torus(f"hook{side}", (side * 5.6, -2.2, bz + 0.3), 0.45, 0.12, m["dark"], axis="x", segments=12))


def grille(m, add):
    """The grille: a dark panel behind nine tall slots between steel bars, a headlamp in each upper corner, a parking lamp under each."""
    z0, z1, top, bottom, edge, slots = NOSE_Z, NOSE_Z + 0.5, 3.8, -1.6, 2.9, 9
    add(box("grille_back", (-edge, bottom, z0 - 0.4), (edge, top, z0 + 0.06), m["dark"], 0.05))
    for side in (-1, 1):
        a, b = sorted((side * edge, side * 4.4))
        add(hull(f"grille_side{side}", [(x, y, z) for z in (z0, z1) for (x, y) in ((a, bottom), (b, bottom), (a, top), (b, top))], m["steel"], 0.08))
    add(box("grille_top", (-edge, top - 0.5, z0), (edge, top, z1), m["steel"], 0.08))
    add(box("grille_bottom", (-edge, bottom, z0), (edge, bottom + 0.5, z1), m["steel"], 0.08))
    pitch = 2 * edge / slots
    for i in range(slots + 1):
        x = -edge + i * pitch
        add(tube(f"bar{i}", [(x, bottom + 0.05, z1 - 0.22), (x, top - 0.05, z1 - 0.22)], 0.15, m["steel"]))
    for side in (-1, 1):
        x = side * 3.65
        add(torus(f"lamp_ring{side}", (x, 2.5, z1 + 0.05), 0.75, 0.13, m["steel"], axis="z", segments=20))
        add(cylinder(f"lamp{side}", (x, 2.5, z1 - 0.05), 0.7, 0.3, m["glass"], axis="z", segments=20, bevel=0.1))
        add(cylinder(f"park{side}", (x, 0.6, z1 + 0.05), 0.3, 0.25, m["glass"], axis="z", segments=12, bevel=0.05))



def cockpit(m, add):
    """The dash with its gauges, the steering wheel on the centreline and the one seat in the middle of the tub."""
    add(box("dash", (-SIDE_X + 0.3, 1.4, 2.6), (SIDE_X - 0.3, 3.46, 3.4), m["steel"], 0.15))
    for i, x in enumerate((-1.6, 1.6, 3.2)):
        add(cylinder(f"gauge{i}", (x, 2.5, 2.55), 0.5, 0.15, m["dark"], axis="z", segments=14, bevel=0.03))
    # The wheel's rim leans its top back toward the driver (its plane's normal is (0, 0.57, 0.82): up and forward); the column comes up to its
    # hub along that normal.
    hub = (0, 3.8, 1.2)
    add(tube("column", [(0, hub[1] - 2.0 * 0.57, hub[2] + 2.0 * 0.82), hub], 0.22, m["dark"]))
    wheel = torus("steer", hub, 1.6, 0.17, m["dark"], axis="z")
    wheel.rotation_euler = (math.radians(-55), 0, 0)
    add(wheel)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        dx, dy = math.cos(a) * 1.5, math.sin(a) * 1.5
        add(tube(f"spoke{i}", [hub, (dx, hub[1] + dy * 0.82, hub[2] - dy * 0.57)], 0.08, m["dark"]))
    add(box("pedals", (-1.2, -1.9, 3.4), (1.2, -1.2, 3.8), m["dark"], 0.05))

    # The seat: a leather cushion and an upright back on a steel box (the fuel tank under it).
    add(box("seat_box", (-SEAT_HALF, FLOOR_Y, SEAT_Z - 2.4), (SEAT_HALF, -1.0, SEAT_Z + 2.0), m["steel"], 0.15))
    add(box("cushion", (-SEAT_HALF, -1.1, SEAT_Z - 2.3), (SEAT_HALF, 0.0, SEAT_Z + 2.3), m["leather"], 0.35))
    back = [(x, y, z) for x in (-SEAT_HALF, SEAT_HALF) for (y, z) in ((-0.2, SEAT_Z - 2.6), (5.4, SEAT_Z - 3.5), (-0.2, SEAT_Z - 1.6),
                                                                      (5.4, SEAT_Z - 2.5))]
    add(hull("seat_back", back, m["leather"], 0.3))
    add(tube("seat_frame", [(-SEAT_HALF - 0.1, -1.0, SEAT_Z - 2.6), (-SEAT_HALF - 0.1, 5.4, SEAT_Z - 3.6), (SEAT_HALF + 0.1, 5.4, SEAT_Z - 3.6),
                            (SEAT_HALF + 0.1, -1.0, SEAT_Z - 2.6)], 0.12, m["dark"]))


def load(m, add):
    """What it carries behind the seat (its inventory): a tarp-covered bundle strapped down, two scrap boxes on the wheel wells, a rolled
    tarp across the back."""
    add(box("bundle", (-3.6, FLOOR_Y, BACK_Z + 0.3), (3.6, 2.6, -6.4), m["canvas_dark"], 0.9))
    for z in (-9.0, -7.4):
        add(tube(f"strap{z}", [(-3.8, FLOOR_Y, z), (-3.7, 2.4, z), (-3.0, 2.85, z), (3.0, 2.85, z), (3.7, 2.4, z), (3.8, FLOOR_Y, z)], 0.12,
                 m["dark"]))
    for side in (-1, 1):
        x0, x1 = sorted((side * 4.0, side * 5.8))
        add(box(f"ammo{side}", (x0, 1.4, BACK_Z + 0.4), (x1, 3.2, BACK_Z + 3.4), m["patch"] if side < 0 else m["salvage"], 0.1))
        mid = (x0 + x1) / 2
        add(tube(f"box_handle{side}", [(mid, 3.2, BACK_Z + 1.2), (mid, 3.6, BACK_Z + 1.6), (mid, 3.6, BACK_Z + 2.2), (mid, 3.2, BACK_Z + 2.6)],
                 0.08, m["dark"]))
    add(cylinder("top_roll", (0, 3.4, -8.6), 0.8, 7.0, m["canvas"], axis="x", segments=16, bevel=0.3))


def rear(m, add):
    """The back: the spare wheel on the right, the fuel can on the left, the tail lamps, the bumperettes and the towing pintle; the shovel
    along the left side."""
    sz = BACK_Z - 0.3 - WHEEL_WIDTH / 2
    add(cylinder("spare", (2.6, 0.8, sz), WHEEL_RADIUS - 0.2, WHEEL_WIDTH, m["rubber"], axis="z", segments=28, bevel=0.5))
    add(cylinder("spare_rim", (2.6, 0.8, sz - 0.2), 1.8, WHEEL_WIDTH - 0.2, m["dark"], axis="z", segments=20, bevel=0.1))
    add(torus("spare_edge", (2.6, 0.8, sz - WHEEL_WIDTH / 2 + 0.05), 1.85, 0.16, m["steel"], axis="z", segments=24))
    add(cylinder("spare_disc", (2.6, 0.8, sz - WHEEL_WIDTH / 2 + 0.22), 1.35, 0.3, m["patch"], axis="z", segments=20, bevel=0.1))
    add(cylinder("spare_hub", (2.6, 0.8, sz - WHEEL_WIDTH / 2), 0.65, 0.6, m["dark"], axis="z", segments=10, bevel=0.1))
    add(box("can", (-5.6, -1.8, BACK_Z - 1.8), (-3.2, 3.4, BACK_Z - 0.3), m["patch"], 0.2))
    add(box("can_bracket", (-5.8, -2.0, BACK_Z - 1.0), (-3.0, -1.6, BACK_Z - 0.2), m["dark"], 0.05))
    for i, x in enumerate((-5.0, -4.4, -3.8)):
        add(tube(f"can_handle{i}", [(x, 3.4, BACK_Z - 1.4), (x, 3.9, BACK_Z - 1.05), (x, 3.4, BACK_Z - 0.7)], 0.08, m["patch"]))
    for side in (-1, 1):
        add(cylinder(f"tail{side}", (side * 5.6, 1.9, BACK_Z - 0.4), 0.35, 0.3, m["tail"], axis="z", segments=12, bevel=0.05))
        add(box(f"bumperette{side}", (side * 5.0 - 0.5, -2.9, BACK_Z - 1.4), (side * 5.0 + 0.5, -1.8, BACK_Z - 0.3), m["dark"], 0.1))
    add(torus("pintle", (0, -2.6, BACK_Z - 0.9), 0.4, 0.12, m["dark"], axis="x", segments=12))

    # The shovel along the left side under the entry, its handle forward.
    add(tube("shovel_handle", [(-SIDE_X - 0.25, -0.6, -4.6), (-SIDE_X - 0.25, -0.6, 2.2)], 0.12, m["steel"]))
    add(hull("shovel_blade", [(x, y, z) for x in (-SIDE_X - 0.2, -SIDE_X - 0.35) for (y, z) in ((-1.4, -4.6), (0.2, -4.6), (-1.1, -6.6),
                                                                                               (-0.1, -6.6))], m["dark"], 0.05))


def fittings(m, add):
    """What makes it a scout's car: the windshield's bare frame folded flat on the bonnet, a roll hoop behind the seat with a spotlight and
    a whip aerial, a mirror on the cowl, the gear levers and the handbrake, a strap across each entry, a blackout lamp on the left fender,
    a tow rope on the bumper, an axe over the shovel, a water bag on the right side and a step under each entry."""
    # The windshield frame, folded forward onto two blocks on the bonnet (no glass in it), its hinges on the cowl.
    y = 4.3
    add(tube("screen", [(-4.0, y, COWL_Z + 0.5), (-4.0, y, NOSE_Z - 0.9), (4.0, y, NOSE_Z - 0.9), (4.0, y, COWL_Z + 0.5), (-4.0, y, COWL_Z + 0.5)],
             0.16, m["steel"]))
    add(tube("screen_mid", [(0, y, COWL_Z + 0.5), (0, y, NOSE_Z - 0.9)], 0.11, m["steel"]))
    for side in (-1, 1):
        add(box(f"screen_block{side}", (side * 3.4 - 0.4, 3.9, NOSE_Z - 1.6), (side * 3.4 + 0.4, y - 0.1, NOSE_Z - 0.9), m["rubber"], 0.08))
        add(box(f"screen_hinge{side}", (side * 4.0 - 0.3, 3.5, COWL_Z - 0.1), (side * 4.0 + 0.3, y + 0.22, COWL_Z + 0.7), m["dark"], 0.06))
        add(tube(f"screen_strap{side}", [(side * 2.0, 3.9, NOSE_Z - 2.6), (side * 2.0, y + 0.2, NOSE_Z - 2.3), (side * 2.0, y + 0.2, NOSE_Z - 1.2)], 0.07,
                 m["leather"]))

    # The roll hoop behind the seat, from the tub's floor up past its rim, braced back to the wheel wells; a gusset in each corner.
    hz, top, hx = -6.15, 9.6, 5.0
    add(tube("hoop", [(-5.6, FLOOR_Y + 0.08, hz), (-5.6, 5.5, hz), (-hx + 0.9, top, hz), (hx - 0.9, top, hz), (5.6, 5.5, hz),
                      (5.6, FLOOR_Y + 0.08, hz)], 0.28,
             m["steel"], sides=12))
    for side in (-1, 1):
        add(tube(f"hoop_stay{side}", [(side * 5.55, 6.4, hz - 0.1), (side * 5.4, 2.9, BACK_Z + 0.7)], 0.2, m["steel"]))
        add(hull(f"hoop_gusset{side}", [(side * 5.6, 5.7, hz), (side * 5.6, 7.6, hz), (side * 4.3, top - 0.1, hz), (side * 5.6, 5.7, hz - 0.12),
                                        (side * 5.6, 7.6, hz - 0.12), (side * 4.3, top - 0.1, hz - 0.12)], m["rust"], 0.02))
        add(box(f"hoop_foot{side}", (side * 5.6 - 0.6, FLOOR_Y - 0.04, hz - 0.6), (side * 5.6 + 0.6, FLOOR_Y + 0.15, hz + 0.6), m["steel"], 0.04))
    # The spotlight on the hoop's left corner, turned ahead, and the aerial on its right with a rag for a pennant.
    sx = -3.2
    add(tube("spot_arm", [(sx, top, hz), (sx, top + 0.9, hz + 0.2)], 0.12, m["dark"]))
    add(cylinder("spot", (sx, top + 1.55, hz + 0.35), 0.85, 1.1, m["dark"], axis="z", segments=18, bevel=0.15))
    add(torus("spot_ring", (sx, top + 1.55, hz + 0.9), 0.8, 0.1, m["steel"], axis="z", segments=18))
    add(cylinder("spot_glass", (sx, top + 1.55, hz + 0.88), 0.74, 0.1, m["glass"], axis="z", segments=18, bevel=0.02))
    add(cylinder("aerial_base", (4.6, top + 0.3, hz), 0.22, 0.7, m["dark"], axis="y", segments=8, bevel=0.04))
    add(tube("aerial", [(4.6, top + 0.6, hz), (4.6, top + 7.0, hz - 0.5), (4.55, top + 12.5, hz - 1.6)], 0.05, m["dark"], sides=4))
    add(hull("pennant", [(4.58, top + 11.9, hz - 1.5), (4.58, top + 10.7, hz - 1.3), (4.5, top + 11.2, hz - 3.4), (4.62, top + 11.9, hz - 1.5),
                         (4.62, top + 10.7, hz - 1.3)], m["patch"], 0.0))

    # The mirror on a stalk on the cowl's left, the gear levers and the handbrake right of the seat.
    add(tube("mirror_arm", [(-SIDE_X + 0.2, RIM_Y + 0.5, COWL_Z - 0.6), (-SIDE_X - 0.7, RIM_Y + 2.0, COWL_Z - 0.7)], 0.08, m["dark"]))
    add(cylinder("mirror", (-SIDE_X - 0.8, RIM_Y + 2.5, COWL_Z - 0.75), 0.6, 0.15, m["dark"], axis="z", segments=14, bevel=0.03))
    add(cylinder("mirror_glass", (-SIDE_X - 0.8, RIM_Y + 2.5, COWL_Z - 0.84), 0.5, 0.04, m["glass"], axis="z", segments=14, bevel=0.0))
    for i, (x, lean, h) in enumerate(((3.0, 0.5, 2.4), (3.7, 0.2, 1.7))):
        add(tube(f"lever{i}", [(x, FLOOR_Y, 0.6), (x, FLOOR_Y + h, 0.6 - lean)], 0.09, m["dark"]))
        add(cylinder(f"lever_knob{i}", (x, FLOOR_Y + h + 0.15, 0.6 - lean), 0.2, 0.3, m["rubber"], axis="y", segments=8, bevel=0.08))
    add(tube("handbrake", [(-3.2, FLOOR_Y, 0.2), (-3.2, FLOOR_Y + 0.8, -0.2), (-3.2, FLOOR_Y + 1.5, -1.6)], 0.1, m["steel"]))
    add(cylinder("boot", (3.35, FLOOR_Y + 0.25, 0.5), 0.75, 0.5, m["rubber"], axis="y", segments=10, bevel=0.15))

    for side in (-1, 1):
        # A strap across the entry, hooked to the rim either end, sagging; a step on two hangers under it.
        x = side * (SIDE_X - 0.1)
        add(tube(f"entry_strap{side}", [(x, 2.3, 2.7), (x, 1.5, 1.2), (x, 1.2, -1.6), (x, 1.5, -4.4), (x, 2.0, -5.6)], 0.1, m["leather"], sides=6))
        sx0, sx1 = sorted((side * (SIDE_X + 0.1), side * (SIDE_X + 1.4)))
        add(box(f"step{side}", (sx0, -3.5, -2.6), (sx1, -3.3, 0.6), m["plate"], 0.04))
        for z in (-2.3, 0.3):
            add(tube(f"step_hanger{side}{z}", [(side * (SIDE_X - 0.1), -2.5, z), (side * (SIDE_X + 0.6), -3.4, z)], 0.1, m["dark"]))

    # The blackout lamp on the left fender, its hood over a slit.
    add(cylinder("blackout", (-6.0, 3.0, NOSE_Z - 0.6), 0.4, 0.9, m["dark"], axis="z", segments=12, bevel=0.08))
    add(tube("blackout_stalk", [(-6.0, 2.4, NOSE_Z - 0.7), (-6.0, 2.7, NOSE_Z - 0.7)], 0.1, m["dark"]))
    add(box("blackout_hood", (-6.45, 3.15, NOSE_Z - 0.3), (-5.55, 3.45, NOSE_Z + 0.15), m["dark"], 0.04))
    add(cylinder("blackout_glass", (-6.0, 2.95, NOSE_Z - 0.13), 0.3, 0.05, m["glass"], axis="z", segments=10, bevel=0.0))

    # A tow rope wound round the bumper's middle.
    bz = NOSE_Z + 1.5
    for i in range(7):
        add(torus(f"rope{i}", (-1.5 + 0.5 * i, -2.0, bz), 0.62, 0.17, m["canvas"], axis="x", segments=12))

    # The axe over the shovel on the left side, its head ahead, on two clips.
    ax = -SIDE_X - 0.25
    add(tube("axe_handle", [(ax, 0.3, -4.2), (ax, 0.25, 1.2)], 0.11, m["canvas"]))
    add(hull("axe_head", [(xx, yy, zz) for xx in (ax - 0.12, ax + 0.12) for (yy, zz) in ((0.75, 1.0), (0.75, 1.8), (-0.65, 0.8), (-0.75, 1.9))],
             m["dark"], 0.03))
    for z in (-3.0, -0.6):
        add(box(f"tool_clip{z}", (ax - 0.2, -0.85, z - 0.2), (-SIDE_X + 0.1, 0.55, z + 0.2), m["steel"], 0.03))

    # A canvas water bag hung on the right side's rear quarter.
    add(box("waterbag", (SIDE_X + 0.05, -1.2, -9.4), (SIDE_X + 0.9, 1.0, -7.6), m["canvas"], 0.35))
    add(tube("waterbag_cord", [(SIDE_X + 0.45, 0.9, -9.0), (SIDE_X + 0.1, RIM_Y, -8.5), (SIDE_X + 0.45, 0.9, -8.0)], 0.05, m["dark"], sides=4))
    add(cylinder("waterbag_spout", (SIDE_X + 0.5, 1.15, -8.5), 0.18, 0.35, m["dark"], axis="y", segments=8, bevel=0.03))


def build_turbo(m):
    """What shows of the turbo engine: a snorkel up the cowl's right corner with a mushroom cap, its pipe along the bonnet's side, and the
    blower's snail on the bonnet under a heat plate."""
    parts = []
    add = parts.append
    x = SIDE_X - 0.6
    add(tube("snorkel", [(4.5, 3.2, 7.4), (x, 3.4, COWL_Z + 0.3), (x, 4.2, COWL_Z - 0.2), (x, 8.8, COWL_Z - 0.2)], 0.38, m["dark"], sides=12))
    add(cylinder("snorkel_cap", (x, 9.2, COWL_Z - 0.2), 0.75, 0.6, m["steel"], axis="y", segments=14, bevel=0.15))
    add(cylinder("snorkel_neck", (x, 8.75, COWL_Z - 0.2), 0.5, 0.3, m["dark"], axis="y", segments=12, bevel=0.03))
    add(box("snorkel_clamp", (x - 0.5, 5.0, COWL_Z - 0.75), (x + 0.5, 5.3, COWL_Z + 0.35), m["steel"], 0.03))
    add(tube("snorkel_stay", [(x, 5.15, COWL_Z - 0.6), (x - 1.2, RIM_Y + 0.5, COWL_Z - 0.6)], 0.1, m["steel"]))
    add(cylinder("snail", (3.0, 4.35, 8.2), 0.85, 0.7, m["steel"], axis="y", segments=16, bevel=0.2))
    add(cylinder("snail_hub", (3.0, 4.8, 8.2), 0.4, 0.4, m["dark"], axis="y", segments=10, bevel=0.08))
    add(tube("snail_pipe", [(3.7, 4.3, 8.2), (4.3, 3.8, 7.8), (4.5, 3.2, 7.4)], 0.3, m["rust"]))
    add(box("heat_plate", (2.0, 3.9, 7.0), (4.2, 4.0, 9.4), m["rust"], 0.02))
    return parts


def build_wheel(m, offroad=False):
    """One wheel centred on the origin, its axle along x: a narrow tyre with chevron lugs (two rows offset) and ribbed shoulders, a dished
    steel wheel on each face: the rim's edge, a disc set back in it with five holes, the hub's cap and the five nuts round it."""
    half = WHEEL_WIDTH / 2
    parts = [cylinder("tyre", (0, 0, 0), WHEEL_RADIUS - 0.35, WHEEL_WIDTH, m["rubber"], axis="x", segments=32, bevel=0.5)]
    # The off-road tyre: fewer, taller and longer lugs, standing proud of the sidewalls.
    count, tall, reach, long = (12, 0.6, 1.15, 0.55) if offroad else (18, 0.35, 0.9, 0.4)
    for i in range(count):
        for row, side in enumerate((-1, 1)):
            a = 2 * math.pi * (i + 0.5 * row) / count
            lug = box(f"lug{i}_{row}", (min(0, side * reach), -tall, -long), (max(0, side * reach), tall, long), m["rubber"], 0.12)
            lug.location = B((0, math.cos(a) * (WHEEL_RADIUS - 0.4), math.sin(a) * (WHEEL_RADIUS - 0.4)))
            lug.rotation_euler = (-a, side * math.radians(20), 0)
            parts.append(lug)
            # A shoulder block on the sidewall under each lug's outer end.
            block = box(f"shoulder{i}_{row}", (side * (half - 0.12), -0.3, -0.3), (side * (half + 0.06), 0.3, 0.3), m["rubber"], 0)
            block.location = B((0, math.cos(a) * (WHEEL_RADIUS - 0.85), math.sin(a) * (WHEEL_RADIUS - 0.85)))
            block.rotation_euler = (-a, 0, 0)
            parts.append(block)
    for side in (-1, 1):
        parts.append(torus(f"rim{side}", (side * (half - 0.05), 0, 0), 1.85, 0.16, m["steel"], axis="x", segments=24))
        parts.append(cylinder(f"well{side}", (side * (half - 0.3), 0, 0), 1.8, 0.3, m["dark"], axis="x", segments=24, bevel=0.05))
        parts.append(cylinder(f"disc{side}", (side * (half - 0.22), 0, 0), 1.35, 0.3, m["patch"], axis="x", segments=20, bevel=0.1))
        parts.append(cylinder(f"hub{side}", (side * (half - 0.02), 0, 0), 0.5, 0.45, m["steel"], axis="x", segments=10, bevel=0.1))
        for i in range(5):
            a = 2 * math.pi * i / 5
            parts.append(cylinder(f"hole{side}{i}", (side * (half - 0.09), math.cos(a) * 1.02, math.sin(a) * 1.02), 0.22, 0.08, m["dark"],
                                  axis="x", segments=8, bevel=0.0))
            b2 = a + math.pi / 5
            parts.append(cylinder(f"nut{side}{i}", (side * (half - 0.02), math.cos(b2) * 0.75, math.sin(b2) * 0.75), 0.1, 0.2, m["dark"],
                                  axis="x", segments=6, bevel=0.0))
    return parts


def grime(p):
    """The dirt on the Geep (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.72 + 0.28 * max(0.0, min(1.0, (p[1] + 4) / 8))


def show_tints(materials):
    """For the preview only: each material's colour times its tint (the game multiplies it in through the vertex colours)."""
    for mat in materials.values():
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        image = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*mat["tint"], 1.0)
        if image:
            links.new(image.outputs["Color"], mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = (0.6, 0.6, 0.6, 1.0)
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


def render_preview(objects, path):
    """EEVEE renders from the front and the rear three-quarter, the tints shown."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 900
    if scene.camera is None:
        world = bpy.data.worlds.new("sky")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
        world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
        scene.world = world
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 4
        sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
        bpy.context.collection.objects.link(sun)
        bpy.ops.mesh.primitive_plane_add(size=400, location=B((0, -3.0 - WHEEL_RADIUS, 0)))
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        bpy.context.collection.objects.link(cam)
        cam.data.lens = 40
        scene.camera = cam
    cam = scene.camera
    for eye, out in (((26, 14, 34), path), ((-28, 16, -32), path.replace(".png", "-rear.png")), ((-34, 4, 4), path.replace(".png", "-side.png"))):
        cam.location = B(eye)
        cam.rotation_euler = (B((0, -1, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepGeep"
    m = {
        "paint": tiled_material("Paint", "horange1-cropped.dds", 12, "horange1-cropped_n.dds", rough=0.7, tint=(0.85, 0.75, 0.7)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.8, 0.8, 0.75)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.75, 0.72, 0.7)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.5, 0.42)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.45, 0.45, 0.45)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.9, 0.82, 0.68)),
        "canvas_dark": tiled_material("Tarp", "Tiling_Cloth_diffuse.dds", 10, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.6, 0.55, 0.45)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.55, 0.62, 0.7)),
        "tail": tiled_material("Tail", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.25, 0.18)),
    }
    extras = []
    for name, build in (("madbeep_geep_wheel_offroad", lambda: build_wheel(m, True)), ("madbeep_geep_turbo", lambda: build_turbo(m))):
        extra = join(name, build())
        bake_vertex_ao(extra)
        extras.append(extra)
    body = join("body", build_body(m))
    bake_vertex_ao(body)
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_geep_body.mesh"), grime)
    wheel = join("wheel", build_wheel(m))
    bake_vertex_ao(wheel)
    used += export_tiled(wheel, prefix, os.path.join(OUT_DIR, "madbeep_geep_wheel.mesh"))
    for extra in extras:
        used += export_tiled(extra, prefix, os.path.join(OUT_DIR, extra.name + ".mesh"))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_geep.material"), prefix, used, OUT_DIR)

    if PREVIEW:
        show_tints(m)
        for extra in extras:
            extra.hide_render = True
        wheels = []
        for x in (-WHEEL_X, WHEEL_X):
            for z in (-WHEEL_Z, WHEEL_Z):
                w = wheel.copy()
                w.data = wheel.data
                w.location = B((x, -3.0, z))
                bpy.context.collection.objects.link(w)
                wheels.append(w)
        bpy.data.objects.remove(wheel)
        render_preview([body] + wheels, PREVIEW)
        # Again as upgraded: the turbo's parts and the off-road tyres.
        offroad = extras[0]
        for w in wheels:
            w.data = offroad.data
        extras[1].hide_render = False
        render_preview([], PREVIEW.replace(".png", "-turbo.png"))
    


main()
