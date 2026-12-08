"""Builds the Hog in Blender (headless) and writes the game meshes: a heavy half-track on the lines of the 1930s Kegresse cars, cobbled from
scrap. A tall narrow bonnet behind an upright radiator, a round headlamp on a bracket at each side of it, a covered three-seat cab under a
canvas roof (empty frames, no glass), a flat bed behind it that takes one of the attachments; a hull tub between the running gear.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_hog.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Mule is (blendkit's tiled export). Writes madbeep_hog_body.mesh, the front wheel madbeep_hog_wheel.mesh, the running gears'
body-fixed parts madbeep_hog_halftrack.mesh (front axle and mudguards, the rear track units' frames and guards) and
madbeep_hog_fulltrack.mesh (the long tracks' frames and guards, a nose plate), the tracks' madbeep_hog_link.mesh,
madbeep_hog_roadwheel.mesh, madbeep_hog_bogiewheel.mesh, madbeep_hog_sprocket.mesh and madbeep_hog_idler.mesh (the game runs the belt round them), the bigger engines'
madbeep_hog_v8.mesh and madbeep_hog_v10.mesh, the armour's madbeep_hog_plates.mesh and madbeep_hog_heavy.mesh, the attachments'
madbeep_hog_cabin.mesh (a covered troop cabin) and madbeep_hog_guns.mesh (an open gun deck), and madbeep_hog.material.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), its length centred on the
origin (the physics box's middle): the box is 24 by 10 by 62, the ground at rest at GROUND. The tracks run at +-TRACK_X, 4 wide, so the hull
below HULL_TOP stays within +-HULL_X. MadBeepMod's positions (Vehicles/Hog.cs) are the constants below. Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, tiled_material, torus,
                      tube, write_tiled_materials)

GROUND = -9.0
# The front wheels: their radius and width, their hubs at rest (+-x, y, z).
WHEEL_RADIUS, WHEEL_WIDTH = 4.5, 3.0
WHEEL_X, WHEEL_Y, FRONT_Z = 10.5, -4.5, 23.0
# The tracks: their middle across, the belt's width, a link's thickness (the belt's line is its inner face) and length.
TRACK_X, TRACK_WIDTH, LINK_THICK, LINK_LENGTH = 10.5, 4.0, 0.6, 1.35
ROAD_RADIUS, BOGIE_RADIUS, SPROCKET_RADIUS, IDLER_RADIUS, TRACK_WHEEL_WIDTH = 2.4, 2.0, 3.0, 2.8, 3.0
# The hubs' height at rest of the full track's road wheels and of the half-track's smaller bogie wheels (their soles level).
ROAD_Y, BOGIE_Y = -6.0, -6.4
# The half-track's rear units: the sprocket and the idler (z, y), the two bogies' middles and their wheels (z, BOGIE_SPREAD ahead of and
# behind each middle), the belt's links.
HALF_SPROCKET, HALF_IDLER = (-3.5, -5.2), (-28.0, -5.2)
HALF_BOGIES, BOGIE_SPREAD, HALF_LINKS = (-11.0, -20.0), 2.2, 46
HALF_ROADS = tuple(z + d for z in HALF_BOGIES for d in (BOGIE_SPREAD, -BOGIE_SPREAD))
# The full track: the sprocket and the idler (z, y), the road wheels (z), the belt's links.
FULL_SPROCKET, FULL_IDLER = (26.5, -4.6), (-28.6, -5.2)
FULL_ROADS, FULL_LINKS = (17.0, 7.0, -3.0, -13.0, -23.0), 90
# The hull tub between the tracks: its half width, its bottom, the top of what must stay that narrow; narrower still under the bonnet (the
# half-track's springs stand beside it there).
HULL_X, HULL_BOTTOM, HULL_TOP, NOSE_X = 7.5, -4.6, -0.8, 4.5
# The bonnet: its half width, its top at the cowl and at the grille, the grille's face, the cowl (the cab's front).
BONNET_X, BONNET_Y, GRILLE_Z, COWL_Z = 6.5, 11.0, 31.0, 14.0
# The cab: its half width, its back, its floor's top, the beltline (the windows' sills), the roof's top.
CAB_X, CAB_BACK, CAB_FLOOR, BELT_Y, ROOF_Y = 11.5, -2.0, 2.0, 9.5, 20.5
# The bench: the three riders across (the driver at -x), their hips along z, the cushions' top.
SEATS, SEAT_Z, SEAT_TOP = (-7.0, 0.0, 7.0), 5.0, 6.5
# The bed: its top, front and back, its half width.
BED_TOP, BED_FRONT, BED_BACK, BED_X = 2.0, -2.5, -30.5, 11.6
# The headlamps' glass (+-x, y, z): MadBeepMod's lights stand just ahead of it.
LAMP = (8.0, 6.0, 30.5)
# The exhaust stacks beside the bonnet just ahead of the cowl (+-x, z): the stock one's (-x) tip's height, the V8's and the V10's (both
# sides), all over the cab's roof; each tip is cut back, its mouth STACK_BACK behind the stack.
STACK_X, STACK_Z, STACK_TOP, V8_TOP, V10_TOP = 7.5, 15.6, 22.5, 23.5, 24.5
STACK_BACK = 0.4
# The troop cabin: the riders' hips across and along, its roof.
CABIN_X, CABIN_ROWS, CABIN_ROOF = 7.5, (-8.0, -16.0, -24.0), 20.0
# The gun deck: its bench's riders' hips (the cab's seats across, facing back), the turrets' feet (+-x, y, z), the gunners' hips across and how far
# out their tubs reach.
DECK_SEAT_Z, TURRET, GUNNER_X, TUB_X = -6.0, (4.5, 10.3, -25.5), 9.5, 13.5


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def plate(add, name, lo, hi, mat, axis, out=0):
    """A scrap plate from game corners lo..hi welded on, a rivet near each corner on its face across axis ("x", "y" or "z"): the face away
    from the vehicle's middle, or with out the high (1) or the low (-1) one."""
    add(box(name, lo, hi, mat, 0.05))
    k = "xyz".index(axis)
    face = hi[k] if (out > 0 if out else hi[k] >= 0) else lo[k]
    others = [i for i in range(3) if i != k]
    for n, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = [0.0, 0.0, 0.0]
        p[k] = face
        for i, pick in zip(others, (a, b)):
            p[i] = lo[i] + 0.4 if pick == 0 else hi[i] - 0.4
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.15, 0.14, mat, axis=axis, segments=8, bevel=0.0))


def rivets(add, name, points, axis, mat, r=0.16):
    for i, p in enumerate(points):
        add(cylinder(f"{name}_r{i}", p, r, 0.16, mat, axis=axis, segments=8, bevel=0.0))


def arc(add, name, side, x0, x1, cz, cy, r, a0, a1, mat, thickness=0.3, steps=10):
    """A mudguard's curved plate across x0..x1 (|x|, on side), round (cz, cy) at radius r from a0 to a1 degrees (0 ahead, 90 up)."""
    xa, xb = sorted((side * x0, side * x1))
    angles = [math.radians(a0 + (a1 - a0) * i / steps) for i in range(steps + 1)]
    for i, (p, q) in enumerate(zip(angles, angles[1:])):
        pts = []
        for a in (p, q):
            for rr in (r, r + thickness):
                pts += [(x, cy + rr * math.sin(a), cz + rr * math.cos(a)) for x in (xa, xb)]
        add(hull(f"{name}_{i}", pts, mat, 0.04))


def build_body(m):
    parts = []
    add = parts.append
    tub(m, add)
    front(m, add)
    cab(m, add)
    bed(m, add)
    return parts


def tub(m, add):
    """The hull between the running gear: a riveted tub from the tail to the cowl, a narrower sump box under the bonnet, the pan the cab
    and the bed stand on over the tracks."""
    add(hull("tub", [(x, y, z) for x in (-HULL_X, HULL_X) for (y, z) in ((HULL_BOTTOM, -27.5), (HULL_BOTTOM, COWL_Z - 2.0), (HULL_TOP, -30.0),
                                                                           (HULL_TOP, COWL_Z))], m["armour"], 0.15))
    add(hull("sump", [(x, y, z) for x in (-NOSE_X, NOSE_X) for (y, z) in ((-3.6, COWL_Z - 2.5), (-3.6, 27.0), (HULL_TOP + 0.1, COWL_Z - 2.5),
                                                                           (HULL_TOP + 0.1, GRILLE_Z - 0.6))], m["dark"], 0.15))
    # The pan over the tracks, from the tail to the cowl, on outriggers off the tub.
    add(box("pan", (-BED_X + 0.1, HULL_TOP + 1.0, BED_BACK + 0.1), (BED_X - 0.1, CAB_FLOOR - 0.9, COWL_Z - 0.1), m["dark"], 0.06))
    for i, z in enumerate((-28.0, -20.0, -12.0, -4.0, 4.0, 11.5)):
        add(box(f"outrigger{i}", (-BED_X + 0.5, HULL_TOP - 0.05, z - 0.4), (BED_X - 0.5, HULL_TOP + 1.05, z + 0.4), m["steel"], 0.05))
    for side in (-1, 1):
        x = side * (HULL_X + 0.02)
        rivets(add, f"tub_row{side}", [(x, -1.4, z) for z in range(-28, 13, 4)], "x", m["armour"])
        plate(add, f"tub_patch{side}", (min(x, x + side * 0.15), -4.0, -9.0 + side * 6), (max(x, x + side * 0.15), -1.8, -3.0 + side * 6),
              m["rust"] if side < 0 else m["salvage"], "x")
    # The tail: a towing pintle, the tail lamps.
    add(box("hitch", (-1.0, -3.4, -30.9), (1.0, -1.6, -29.4), m["dark"], 0.08))
    add(torus("pintle", (0, -2.5, -31.4), 0.7, 0.22, m["dark"], axis="y", segments=12))
    for side in (-1, 1):
        add(box(f"tail{side}", (side * 6.0 - 0.8, -0.6, BED_BACK - 0.25), (side * 6.0 + 0.8, 0.8, BED_BACK + 0.3), m["tail"], 0.05))


def front(m, add):
    """The front: the tall bonnet with its louvres, the radiator in its surround, the headlamps on brackets, a bumper bar on two irons, the
    stock engine's exhaust stack up the right side of the cowl to over the cab's roof."""
    for side in (-1, 1):
        a, b = sorted((side * (BONNET_X - 0.3), side * BONNET_X))
        add(hull(f"bonnet_side{side}", [(x, y, z) for x in (a, b) for (y, z) in ((HULL_TOP, COWL_Z), (HULL_TOP, GRILLE_Z - 0.3),
                                                                                (BONNET_Y - 1.0, COWL_Z), (BONNET_Y - 1.5, GRILLE_Z - 0.3))],
                 m["paint"] if side < 0 else m["salvage"], 0.05))
        for i in range(7):
            z = 17.0 + i * 1.5
            add(box(f"louvre{side}{i}", (min(side * (BONNET_X + 0.15), side * BONNET_X - side * 0.05), 3.0, z),
                    (max(side * (BONNET_X + 0.15), side * BONNET_X - side * 0.05), 7.6, z + 0.6), m["dark"], 0.03))
        # A latch strap over each side.
        add(box(f"strap{side}", (min(side * (BONNET_X + 0.2), side * (BONNET_X - 0.1)), 8.2, 21.0),
                (max(side * (BONNET_X + 0.2), side * (BONNET_X - 0.1)), 9.6, 21.7), m["leather"], 0.05))
    top = [(x, y, z) for (x, dy) in ((-BONNET_X, -1.0), (BONNET_X, -1.0), (-BONNET_X + 1.6, 0.0), (BONNET_X - 1.6, 0.0))
           for (y, z) in ((BONNET_Y + dy, COWL_Z), (BONNET_Y - 0.5 + dy, GRILLE_Z - 0.3))]
    add(hull("bonnet_top", top, m["paint"], 0.3))
    add(tube("hinge", [(0, BONNET_Y + 0.05, COWL_Z + 0.2), (0, BONNET_Y - 0.45, GRILLE_Z - 0.5)], 0.18, m["steel"]))
    add(box("bonnet_floor", (-BONNET_X + 0.3, HULL_TOP - 0.2, COWL_Z), (BONNET_X - 0.3, HULL_TOP + 0.2, GRILLE_Z - 0.5), m["dark"], 0.05))
    plate(add, "bonnet_patch", (-5.0, BONNET_Y - 0.12, 17.0), (-1.5, BONNET_Y + 0.1, 22.0), m["rust"], "y", out=1)

    # The radiator: a heavy surround, vertical slats over a dark core, a cap on top, a crank hole under it.
    z0, z1, t, b, e = GRILLE_Z - 0.7, GRILLE_Z, BONNET_Y - 0.6, HULL_TOP, BONNET_X + 0.1
    add(box("core", (-e + 0.5, b + 0.4, z0 - 0.3), (e - 0.5, t - 0.5, z0 + 0.1), m["dark"], 0.05))
    add(box("surround_top", (-e + 0.05, t - 1.1, z0 + 0.05), (e - 0.05, t, z1), m["paint"], 0.2))
    add(box("surround_bottom", (-e + 0.05, b - 0.14, z0 + 0.05), (e - 0.05, b + 1.0, z1), m["paint"], 0.12))
    for side in (-1, 1):
        a, c = sorted((side * (e - 0.9), side * e))
        add(box(f"surround{side}", (a, b - 0.05, z0), (c, t + 0.05, z1 + 0.05), m["paint"], 0.15))
    for i in range(10):
        x = -4.5 + i
        add(box(f"slat{i}", (x - 0.2, b + 0.9, z0 + 0.1), (x + 0.2, t - 1.0, z1 - 0.15), m["steel"], 0.04))
    add(cylinder("rad_cap", (0, t + 0.3, GRILLE_Z - 0.9), 0.55, 0.7, m["chrome"], axis="y", segments=10, bevel=0.08))
    add(cylinder("crank", (0, b - 0.9, GRILLE_Z - 0.3), 0.45, 1.2, m["dark"], axis="z", segments=10, bevel=0.05))

    lx, ly, lz = LAMP
    for side in (-1, 1):
        x = side * lx
        add(tube(f"lamp_arm{side}", [(side * (BONNET_X - 0.1), 3.6, lz - 1.6), (x, ly - 1.4, lz - 1.6)], 0.25, m["dark"]))
        add(cylinder(f"lamp_stem{side}", (x, ly - 1.1, lz - 1.6), 0.25, 1.2, m["dark"], axis="y", segments=8, bevel=0.0))
        add(cylinder(f"lamp_bucket{side}", (x, ly, lz - 1.3), 1.3, 1.9, m["paint"], axis="z", segments=20, bevel=0.3))
        add(torus(f"lamp_ring{side}", (x, ly, lz - 0.25), 1.15, 0.16, m["chrome"], axis="z", segments=20))
        add(cylinder(f"lamp{side}", (x, ly, lz - 0.3), 1.05, 0.25, m["glass"], axis="z", segments=20, bevel=0.06))

    # The bumper: a length of girder on two irons off the sump box, a towing eye each side.
    add(box("bumper", (-8.0, -3.0, GRILLE_Z + 0.9), (8.0, -1.2, GRILLE_Z + 1.9), m["steel"], 0.15))
    for side in (-1, 1):
        add(box(f"bumper_iron{side}", (side * 3.4 - 0.4, -2.6, 26.0), (side * 3.4 + 0.4, -1.6, GRILLE_Z + 1.0), m["dark"], 0.05))
        add(torus(f"eye{side}", (side * 6.2, -2.1, GRILLE_Z + 2.2), 0.6, 0.18, m["dark"], axis="x", segments=12))

    # The exhaust: out of the bonnet's right side and up a stack before the cowl to over the roof, its tip cut back.
    x = -STACK_X
    add(tube("stack_feed", [(-BONNET_X + 0.2, 2.6, STACK_Z + 1.2), (x, 2.2, STACK_Z + 0.9), (x, 3.0, STACK_Z)], 0.4, m["dark"]))
    add(tube("stack", [(x, 3.0, STACK_Z), (x, STACK_TOP - 0.5, STACK_Z), (x, STACK_TOP, STACK_Z - STACK_BACK)], 0.4, m["rust"], sides=12))
    add(box("stack_bracket", (x, 8.6, STACK_Z - 0.25), (-BONNET_X + 0.1, 9.0, STACK_Z + 0.25), m["dark"], 0.03))
    add(tube("stack_stay", [(x, 14.5, STACK_Z), (-BONNET_X + 1.0, BONNET_Y - 0.6, STACK_Z + 0.6)], 0.12, m["dark"]))
    # A jerrycan in a rack on the other side of the bonnet.
    add(box("can", (6.6, HULL_TOP + 1.3, 17.4), (8.8, 5.6, 20.6), m["patch"], 0.3))
    add(cylinder("can_cap", (7.2, 5.8, 19.8), 0.35, 0.5, m["dark"], axis="y", segments=8, bevel=0.05))
    add(box("can_rack", (6.55, HULL_TOP + 0.9, 17.2), (9.0, HULL_TOP + 1.3, 20.8), m["dark"], 0.04))
    add(tube("can_strap", [(6.6, 3.2, 17.3), (8.9, 3.2, 17.3), (8.9, 3.2, 20.7), (6.6, 3.2, 20.7)], 0.1, m["leather"]))


def cab(m, add):
    """The cab: its floor on the pan, half doors under open sides, the split windshield's empty frame, a canvas roof on a tube frame, a
    steel back wall with a slit; the dash, the wheel and the bench of three inside."""
    add(box("cab_floor", (-CAB_X + 0.08, CAB_FLOOR - 0.9, CAB_BACK + 0.06), (CAB_X - 0.08, CAB_FLOOR, COWL_Z - 0.06), m["plate"], 0.08))
    add(box("firewall", (-CAB_X + 0.4, CAB_FLOOR - 0.5, COWL_Z - 0.4), (CAB_X - 0.4, BELT_Y, COWL_Z), m["paint"], 0.05))
    add(box("cowl", (-CAB_X + 0.3, BELT_Y - 0.9, COWL_Z - 0.9), (CAB_X - 0.3, BELT_Y + 0.1, COWL_Z + 0.5), m["paint"], 0.2))
    for side in (-1, 1):
        x0, x1 = sorted((side * (CAB_X - 0.4), side * CAB_X))
        add(box(f"door{side}", (x0, CAB_FLOOR - 0.95, 4.2), (x1, BELT_Y, COWL_Z - 0.5), m["paint"] if side < 0 else m["patch"], 0.08))
        add(box(f"quarter{side}", (x0, CAB_FLOOR - 0.95, CAB_BACK), (x1, BELT_Y + 1.5, 4.0), m["salvage"] if side < 0 else m["paint"], 0.08))
        add(box(f"handle{side}", (side * (CAB_X + 0.05) - 0.1, BELT_Y - 1.4, 5.0), (side * (CAB_X + 0.05) + 0.1, BELT_Y - 1.0, 6.4), m["chrome"],
                0.03))
        for y in (4.0, 8.0):
            add(cylinder(f"door_hinge{side}{y}", (side * (CAB_X + 0.1), y, COWL_Z - 0.9), 0.25, 0.9, m["dark"], axis="y", segments=8, bevel=0.0))
        px = side * (CAB_X - 0.3)
        add(tube(f"a_pillar{side}", [(px, BELT_Y, COWL_Z - 0.4), (px, ROOF_Y - 0.9, COWL_Z - 1.2)], 0.32, m["paint"]))
        add(tube(f"b_pillar{side}", [(px, BELT_Y + 1.4, CAB_BACK + 0.4), (px, ROOF_Y - 0.9, CAB_BACK + 0.4)], 0.35, m["paint"]))
        add(tube(f"roof_rail{side}", [(px, ROOF_Y - 0.9, CAB_BACK + 0.2), (px, ROOF_Y - 0.9, COWL_Z - 1.2)], 0.25, m["dark"]))
        # A step under the door on two irons off the pan.
        add(box(f"step{side}", (min(side * 11.0, side * 13.2), -2.4, 5.0), (max(side * 11.0, side * 13.2), -2.0, 11.5), m["plate"], 0.05))
        for z in (6.0, 10.5):
            add(tube(f"step_iron{side}{z}", [(side * 11.0, HULL_TOP + 1.0, z), (side * 12.0, -2.2, z)], 0.18, m["dark"]))
        # The mirror on an arm off the pillar.
        mx = side * (CAB_X + 1.8)
        add(tube(f"mirror_arm{side}", [(px, BELT_Y + 1.6, COWL_Z - 0.6), (mx, BELT_Y + 2.6, COWL_Z - 0.3)], 0.1, m["dark"]))
        add(cylinder(f"mirror{side}", (mx, BELT_Y + 3.3, COWL_Z - 0.3), 0.9, 0.25, m["dark"], axis="z", segments=14, bevel=0.05))
    # The windshield's empty frame in two panes, upright.
    for y in (BELT_Y + 0.2, ROOF_Y - 1.0):
        add(tube(f"ws_rail{y}", [(-CAB_X + 0.4, y, COWL_Z - 0.4 - (0.8 if y > 12 else 0)), (CAB_X - 0.4, y, COWL_Z - 0.4 - (0.8 if y > 12 else 0))],
                 0.25, m["paint"]))
    add(tube("ws_post", [(0, BELT_Y + 0.2, COWL_Z - 0.4), (0, ROOF_Y - 1.0, COWL_Z - 1.2)], 0.3, m["paint"]))
    # The canvas roof stretched over three bows, sagging a little between them, a peak over the windshield.
    bows = (CAB_BACK + 0.2, 6.0, COWL_Z - 1.0)
    for i, (za, zb) in enumerate(zip(bows, bows[1:])):
        pts = []
        for z, s in ((za, 0.0), (zb, 0.0), ((za + zb) / 2, 0.3)):
            pts += [(x, y - s, z) for (x, y) in ((-CAB_X - 0.2, ROOF_Y - 1.3), (CAB_X + 0.2, ROOF_Y - 1.3), (-CAB_X + 1.6, ROOF_Y),
                                                 (CAB_X - 1.6, ROOF_Y))]
            pts += [(x, ROOF_Y - 1.8, z) for x in (-CAB_X - 0.2, CAB_X + 0.2)]
        add(hull(f"canvas{i}", pts, m["tarp"], 0.3))
    for i, z in enumerate(bows):
        add(tube(f"bow{i}", [(-CAB_X - 0.3, ROOF_Y - 1.9, z), (-CAB_X - 0.3, ROOF_Y - 1.2, z), (-CAB_X + 1.6, ROOF_Y + 0.12, z),
                             (CAB_X - 1.6, ROOF_Y + 0.12, z), (CAB_X + 0.3, ROOF_Y - 1.2, z), (CAB_X + 0.3, ROOF_Y - 1.9, z)], 0.18,
                 m["tarp_dark"]))
    # The peak is cut away where the engines' stacks rise past it.
    for i, (xa, xb, reach) in enumerate(((-CAB_X + 0.3, -STACK_X - 1.3, 1.4), (-STACK_X - 1.3, -STACK_X + 1.3, -0.7), (-STACK_X + 1.3, STACK_X - 1.3, 1.4),
                                         (STACK_X - 1.3, STACK_X + 1.3, -0.7), (STACK_X + 1.3, CAB_X - 0.3, 1.4))):
        drop = 0.8 * (reach + 1.2) / 2.6
        add(hull(f"peak{i}", [(x, y, z) for x in (xa + 0.02, xb - 0.02) for (y, z) in ((ROOF_Y - 1.1, COWL_Z - 1.2), (ROOF_Y - 0.8, COWL_Z - 1.2),
                                                                                   (ROOF_Y - 1.1 - drop, COWL_Z + reach), (ROOF_Y - 0.9 - drop, COWL_Z + reach))],
                 m["tarp_dark"], 0.05))
    # The back wall: steel to the bows, a slit to look through.
    zb = (CAB_BACK, CAB_BACK + 0.4)
    add(box("back_low", (-CAB_X + 0.4, CAB_FLOOR - 0.95, zb[0]), (CAB_X - 0.4, 12.0, zb[1]), m["paint"], 0.06))
    add(box("back_top", (-CAB_X + 0.4, 13.6, zb[0]), (CAB_X - 0.4, ROOF_Y - 1.2, zb[1]), m["salvage"], 0.06))
    for side in (-1, 1):
        a, b = sorted((side * 5.0, side * (CAB_X - 0.4)))
        add(box(f"back_side{side}", (a, 11.9, zb[0] + 0.03), (b, 13.7, zb[1] - 0.03), m["paint"], 0.04))
    plate(add, "back_patch", (2.0, 4.0, CAB_BACK - 0.15), (8.0, 9.5, CAB_BACK + 0.05), m["rust"], "z", out=-1)

    # Inside: the dash, two gauges, the wheel before the driver, the levers a half-track steers its brakes with, the bench of three.
    add(box("dash", (-CAB_X + 0.4, BELT_Y - 2.2, COWL_Z - 2.2), (CAB_X - 0.4, BELT_Y - 0.2, COWL_Z - 0.4), m["dark"], 0.2))
    dx = SEATS[0]
    for i, x in enumerate((dx - 0.9, dx + 0.9)):
        add(cylinder(f"gauge{i}", (x, BELT_Y - 1.0, COWL_Z - 2.25), 0.6, 0.15, m["chrome"], axis="z", segments=14, bevel=0.03))
    hub = (dx, BELT_Y + 0.4, COWL_Z - 4.6)
    add(tube("column", [(dx, BELT_Y - 1.8, COWL_Z - 1.8), hub], 0.25, m["dark"]))
    steer = torus("steer", hub, 2.1, 0.2, m["dark"], axis="z")
    steer.rotation_euler = (math.radians(-40), 0, 0)
    add(steer)
    for i, x in enumerate((-3.6, -2.6)):
        add(tube(f"lever{i}", [(x, CAB_FLOOR, 11.5), (x, CAB_FLOOR + 5.6, 10.6 - i * 0.6)], 0.14, m["dark"]))
        add(cylinder(f"lever_knob{i}", (x, CAB_FLOOR + 5.9, 10.6 - i * 0.6), 0.35, 0.6, m["dark"], axis="y", segments=10, bevel=0.12))
    add(box("bench_base", (-CAB_X + 0.6, CAB_FLOOR, SEAT_Z - 2.0), (CAB_X - 0.6, SEAT_TOP - 1.2, SEAT_Z + 1.8), m["dark"], 0.1))
    for i, x in enumerate(SEATS):
        add(box(f"cushion{i}", (x - 3.2, SEAT_TOP - 1.2, SEAT_Z - 2.4), (x + 3.2, SEAT_TOP, SEAT_Z + 2.4), m["leather"], 0.35))
    add(hull("bench_back", [(x, y, z) for x in (-CAB_X + 0.6, CAB_X - 0.6) for (y, z) in ((SEAT_TOP - 0.3, SEAT_Z - 2.8),
                                                                                          (SEAT_TOP + 6.0, CAB_BACK + 0.6),
                                                                                          (SEAT_TOP - 0.3, SEAT_Z - 1.8),
                                                                                          (SEAT_TOP + 6.0, CAB_BACK + 1.6))],
             m["leather"], 0.35))


def bed(m, add):
    """The flat bed behind the cab: planks on the pan between steel edge rails, a row of lashing rings each side."""
    e = 0.08
    add(box("bed", (-BED_X + 0.5, BED_TOP - 0.9, BED_BACK + 0.45), (BED_X - 0.5, BED_TOP, BED_FRONT - e), m["wood"], 0.06))
    for side in (-1, 1):
        a, b = sorted((side * (BED_X - 0.55), side * BED_X))
        add(box(f"bed_rail{side}", (a, BED_TOP - 1.0, BED_BACK), (b, BED_TOP + 0.06, BED_FRONT), m["steel"], 0.06))
        for i in range(4):
            add(torus(f"ring{side}{i}", (side * (BED_X + 0.25), BED_TOP - 0.5, -6.0 - i * 7.0), 0.4, 0.12, m["dark"], axis="z", segments=10))
    add(box("bed_end", (-BED_X + 0.45, BED_TOP - 1.05, BED_BACK + 0.04), (BED_X - 0.45, BED_TOP + 0.1, BED_BACK + 0.5), m["steel"], 0.06))


# --- the running gears --------------------------------------------------------------------------------------------------------------------

def track_frame(m, add, side, sprocket, idler, roads, road_y, tag):
    """One track unit's frame inboard of its belt: a girder from the idler to the sprocket hung off the tub, an axle stub out to each wheel."""
    x0, x1 = sorted((side * 7.55, side * 8.3))
    back, front = min(idler[0], sprocket[0]), max(idler[0], sprocket[0])
    add(box(f"girder{tag}{side}", (x0, -5.7, back + 0.5), (x1, -4.5, front - 0.5), m["dark"], 0.08))
    for i, (z, y) in enumerate((sprocket, idler)):
        add(hull(f"horn{tag}{side}{i}", [(x, yy, zz) for x in (x0 - 0.07, x1 + 0.07) for (yy, zz) in ((-5.8, z - 1.6), (-5.8, z + 1.6), (y + 0.9, z - 0.9),
                                                                                         (y + 0.9, z + 0.9), (-2.4, z - 1.6), (-2.4, z + 1.6))],
                 m["steel"], 0.08))
        add(cylinder(f"stub{tag}{side}{i}", (side * 9.3, y, z), 0.55, 2.4, m["dark"], axis="x", segments=10, bevel=0.05))
    for i, z in enumerate(roads):
        add(cylinder(f"axle{tag}{side}{i}", (side * 9.3, road_y, z), 0.45, 2.4, m["dark"], axis="x", segments=10, bevel=0.05))
        add(box(f"drop{tag}{side}{i}", (x0 + 0.05, road_y - 0.6, z - 0.7), (x1 - 0.05, -5.6, z + 0.7), m["steel"], 0.06))
    n = max(2, int((front - back) / 9))
    for i in range(n + 1):
        z = back + 2.0 + i * (front - back - 4.0) / n
        add(tube(f"hang{tag}{side}{i}", [(side * 7.9, -4.6, z), (side * 7.9, HULL_TOP + 1.0, z)], 0.28, m["dark"]))


def track_guard(m, add, side, back, front, tag, mat, nose=None):
    """A guard over a track: a plate along it, its back end turned down, its front turned down toward nose (z, y) when given, an angle iron
    along its outer edge."""
    x0, x1, top = sorted((side * 8.35, side * 12.9)) + [-0.7]
    add(box(f"guard{tag}{side}", (x0, top - 0.25, back), (x1, top, front), mat, 0.05))
    add(hull(f"guard_tail{tag}{side}", [(x, y, z) for x in (x0, x1) for (y, z) in ((top - 0.25, back + 0.05), (top, back + 0.05), (top - 1.9, back - 1.3),
                                                                                  (top - 1.65, back - 1.45))], mat, 0.04))
    if nose:
        nz, ny = nose
        add(hull(f"guard_nose{tag}{side}", [(x, y, z) for x in (x0, x1) for (y, z) in ((top - 0.25, front - 0.05), (top, front - 0.05), (ny, nz),
                                                                                      (ny + 0.25, nz + 0.12))], mat, 0.04))
    ex = side * 12.9
    add(box(f"guard_edge{tag}{side}", (min(ex, ex + side * 0.2), top - 0.7, back + 0.3), (max(ex, ex + side * 0.2), top + 0.08, front - 0.3),
            m["steel"], 0.04))


def build_halftrack(m):
    """The stock running gear's fixed parts: the front beam axle on two leaf springs with its tie rod and the mudguards over the front
    wheels; each rear unit's frame, the beams of its two bogies outside the road wheels, and a guard over its track."""
    parts = []
    add = parts.append
    y, z = WHEEL_Y, FRONT_Z
    add(box("beam", (-9.0, y - 0.6, z - 0.5), (9.0, y + 0.42, z + 0.5), m["dark"], 0.12))
    add(tube("tie_rod", [(-8.8, y - 0.2, z - 1.8), (8.8, y - 0.2, z - 1.8)], 0.2, m["steel"]))
    for side in (-1, 1):
        sx = side * 6.0
        for k, (half, dy) in enumerate(((4.8, 0.9), (3.8, 1.3), (2.6, 1.7))):
            add(box(f"leaf{side}{k}", (sx - 0.5, y + dy - 0.4, z - half), (sx + 0.5, y + dy, z + half), m["steel"], 0.05))
        for end in (-1, 1):
            add(tube(f"hanger{side}{end}", [(sx, y + 0.7, z + end * 4.6), (side * (NOSE_X - 0.1), -2.2, z + end * 4.6)], 0.22, m["dark"]))
        add(tube(f"shock{side}", [(side * 7.6, y + 0.2, z + 1.4), (side * (BONNET_X - 0.2), 1.2, z + 1.4)], 0.3, m["steel"]))
        add(cylinder(f"knuckle{side}", (side * 8.9, y, z), 0.7, 1.8, m["dark"], axis="y", segments=10, bevel=0.1))
        add(tube(f"arm{side}", [(side * 8.9, y - 0.2, z), (side * 8.8, y - 0.2, z - 1.8)], 0.2, m["steel"]))
        # The mudguard round the wheel, a flat tail running back to the cab's step, stays to the bonnet.
        r = WHEEL_RADIUS + 1.0
        arc(add, f"fender{side}", side, 8.3, 12.8, z, y, r, 20, 150, m["paint"] if side > 0 else m["rust"])
        za, ya = z + r * math.cos(math.radians(150)), y + r * math.sin(math.radians(150))
        a, b = sorted((side * 8.3, side * 12.8))
        add(hull(f"fender_tail{side}", [(x, yy, zz) for x in (a, b) for (yy, zz) in ((ya, za), (ya + 0.3, za - 0.1), (-1.9, COWL_Z + 0.4),
                                                                                    (-1.6, COWL_Z + 0.3))], m["paint"] if side > 0 else m["rust"], 0.04))
        for dz in (-2.5, 3.0):
            add(tube(f"fender_stay{side}{dz}", [(side * (BONNET_X - 0.1), 1.6, z + dz), (side * 8.5, y + r * 0.92, z + dz * 0.6)], 0.18, m["dark"]))
        track_frame(m, add, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, BOGIE_Y, "h")
        # Each bogie's beam outside its two road wheels, a cap on each hub and on its pivot.
        ox = side * 12.6
        for i, bz in enumerate(HALF_BOGIES):
            w, by = BOGIE_SPREAD, BOGIE_Y
            add(hull(f"bogie{side}{i}", [(x, yy, zz) for x in (min(ox, ox + side * 0.35), max(ox, ox + side * 0.35))
                                         for (yy, zz) in ((by - 0.6, bz - w - 0.6), (by + 0.6, bz - w - 0.6), (by - 0.6, bz + w + 0.6),
                                                          (by + 0.6, bz + w + 0.6), (by + 1.5, bz - 0.8), (by + 1.5, bz + 0.8))],
                     m["paint"], 0.06))
            add(cylinder(f"pivot{side}{i}", (ox + side * 0.4, by + 0.7, bz), 0.6, 0.3, m["dark"], axis="x", segments=10, bevel=0.05))
            for dz in (-w, w):
                add(cylinder(f"cap{side}{i}{dz}", (ox + side * 0.4, by, bz + dz), 0.5, 0.3, m["steel"], axis="x", segments=10, bevel=0.05))
        # The two bogies hang from a rocker off the guard.
        mid = (HALF_BOGIES[0] + HALF_BOGIES[1]) / 2
        add(tube(f"rocker{side}", [(ox + side * 0.2, BOGIE_Y + 1.3, HALF_BOGIES[1]), (ox + side * 0.2, -3.0, mid),
                                   (ox + side * 0.2, BOGIE_Y + 1.3, HALF_BOGIES[0])], 0.25, m["steel"]))
        add(tube(f"rocker_post{side}", [(ox + side * 0.2, -3.0, mid), (ox + side * 0.2, -1.0, mid)], 0.3, m["dark"]))
        track_guard(m, add, side, -30.0, -1.2, "h", m["paint"] if side < 0 else m["salvage"], nose=(0.6, -2.2))
    return parts


def build_fulltrack(m):
    """The full-track gear's fixed parts: each long track's frame, a rail outside its road wheels hung from the guard with an arm down to
    each hub, a guard over the whole of it; a nose box and a sloped plate where the front axle was."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        track_frame(m, add, side, FULL_SPROCKET, FULL_IDLER, FULL_ROADS, ROAD_Y, "f")
        ox = side * 12.6
        a, b = min(ox, ox + side * 0.35), max(ox, ox + side * 0.35)
        add(box(f"rail{side}", (a, -3.7, FULL_ROADS[-1] - 1.0), (b, -3.0, FULL_ROADS[0] + 4.5), m["steel"], 0.06))
        for i, z in enumerate(FULL_ROADS):
            add(hull(f"swing{side}{i}", [(x, yy, zz) for x in (a - 0.07, b + 0.07) for (yy, zz) in ((ROAD_Y - 0.55, z - 0.55), (ROAD_Y - 0.55, z + 0.55),
                                                                                                    (ROAD_Y + 0.55, z - 0.55), (-3.05, z + 2.6),
                                                                                                    (-3.05, z + 3.9), (ROAD_Y + 0.2, z + 0.75))],
                     m["paint"] if i % 2 else m["salvage"], 0.06))
            add(cylinder(f"cap{side}{i}", (ox + side * 0.45, ROAD_Y, z), 0.5, 0.3, m["steel"], axis="x", segments=10, bevel=0.05))
            add(cylinder(f"swing_pin{side}{i}", (ox + side * 0.45, -3.35, z + 3.25), 0.4, 0.3, m["dark"], axis="x", segments=8, bevel=0.05))
        for i, z in enumerate((-22.0, -8.0, 6.0, 20.0)):
            add(tube(f"rail_post{side}{i}", [(ox + side * 0.18, -3.1, z), (ox + side * 0.18, -0.9, z)], 0.25, m["dark"]))
        track_guard(m, add, side, -30.6, 28.5, "f", m["paint"] if side < 0 else m["salvage"], nose=(31.6, -2.6))
        for i, z in enumerate((17.0, 24.0, 28.0)):
            add(tube(f"guard_stay{side}{i}", [(side * (BONNET_X - 0.1), 1.2, z), (side * 8.6, -0.75, z)], 0.18, m["dark"]))
    # The nose: a box over the sump between the tracks, a sloped plate down its front.
    e = 8.2
    add(hull("nose", [(x, y, z) for x in (-e, e) for (y, z) in ((-4.3, COWL_Z - 1.0), (-4.3, 27.2), (HULL_TOP - 0.15, COWL_Z - 1.0),
                                                                 (HULL_TOP - 0.15, 30.2))], m["armour"], 0.12))
    add(hull("glacis", [(x, y, z) for x in (-e - 0.1, e + 0.1) for (y, z) in ((-4.5, 27.1), (-4.3, 27.5), (HULL_TOP - 0.05, 30.3),
                                                                             (HULL_TOP + 0.1, 30.0))], m["rust"], 0.05))
    rivets(add, "glacis", [(x, -2.4, 28.95) for x in (-7, -3.5, 0, 3.5, 7)], "z", m["rust"])
    return parts


def build_wheel(m):
    """The front wheel centred on the origin, its axle along x: a ribbed tyre on a dished steel disc, a hub with its studs, on each face."""
    width = WHEEL_WIDTH
    parts = [cylinder("tyre", (0, 0, 0), WHEEL_RADIUS - 0.05, width, m["rubber"], axis="x", segments=36, bevel=0.7)]
    for x in (-0.22 * width, 0.22 * width):
        parts.append(torus(f"groove{x}", (x, 0, 0), WHEEL_RADIUS - 0.02, 0.14, m["dark"], axis="x", segments=36))
    for side in (-1, 1):
        x = side * (width / 2 - 0.15)
        parts.append(torus(f"rim{side}", (x, 0, 0), 2.8, 0.28, m["paint"], axis="x", segments=28))
        parts.append(cylinder(f"disc{side}", (side * (width / 2 - 0.5), 0, 0), 2.7, 0.4, m["paint"], axis="x", segments=28, bevel=0.1))
        parts.append(cylinder(f"hub{side}", (x, 0, 0), 1.0, 0.9, m["dark"], axis="x", segments=14, bevel=0.15))
        for i in range(5):
            a = 2 * math.pi * i / 5
            parts.append(cylinder(f"stud{side}{i}", (side * (width / 2 - 0.2), math.cos(a) * 1.6, math.sin(a) * 1.6), 0.2, 0.3, m["steel"],
                                  axis="x", segments=6, bevel=0.0))
    return parts


def track_wheel(m, name, radius, tyre, holes, hole_at, hole_size, teeth=0):
    """A track's wheel on the origin, its axle along x, the same from both sides: two discs with a gap for the belt's middle between them,
    a steel rim round each (or teeth), a ring of lightening holes, a hub through both."""
    parts = []
    half = TRACK_WHEEL_WIDTH / 2
    for side in (-1, 1):
        x = side * (half - 0.55)
        core = radius - (0.35 if teeth else 0.0)
        parts.append(cylinder(f"{name}_disc{side}", (x, 0, 0), core - (0.3 if tyre else 0.0), 0.7, m["paint"], axis="x", segments=28, bevel=0.08))
        if tyre:
            parts.append(cylinder(f"{name}_tyre{side}", (x, 0, 0), radius, 1.0, m["steel"], axis="x", segments=28, bevel=0.2))
        for i in range(teeth):
            a = 2 * math.pi * i / teeth
            tooth = box(f"{name}_tooth{side}{i}", (-0.3, -0.3, -0.42), (0.3, 0.3, 0.42), m["steel"], 0.06)
            tooth.location = B((x, math.cos(a) * (radius - 0.3), math.sin(a) * (radius - 0.3)))
            tooth.rotation_euler = (-a, 0, 0)
            parts.append(tooth)
        for i in range(holes):
            a = 2 * math.pi * (i + 0.5) / holes
            parts.append(cylinder(f"{name}_hole{side}{i}", (side * (half - 0.2 if not tyre else half - 0.04), math.cos(a) * hole_at,
                                                           math.sin(a) * hole_at), hole_size, 0.1, m["dark"], axis="x", segments=10, bevel=0.0))
        parts.append(cylinder(f"{name}_cap{side}", (side * (half - 0.05), 0, 0), 0.75, 0.5, m["dark"], axis="x", segments=12, bevel=0.1))
    parts.append(cylinder(f"{name}_hub", (0, 0, 0), 0.95, TRACK_WHEEL_WIDTH - 0.5, m["dark"], axis="x", segments=12, bevel=0.05))
    return parts


def build_link(m):
    """One link of the belt, its origin on the belt's line (its inner face), its outer face toward y: a steel shoe across the track, a
    grouser bar standing on it, a hinge pin's ends at its sides."""
    half = TRACK_WIDTH / 2
    return [
        box("shoe", (-half, 0.0, -LINK_LENGTH / 2), (half, 0.36, LINK_LENGTH / 2), m["dark"], 0.06),
        box("grouser", (-half + 0.15, 0.3, -0.22), (half - 0.15, LINK_THICK, 0.22), m["steel"], 0.06),
        cylinder("pin", (0, 0.18, LINK_LENGTH / 2 - 0.1), 0.16, TRACK_WIDTH + 0.2, m["steel"], axis="x", segments=6, bevel=0.0),
    ]


# --- the engines and the armour -----------------------------------------------------------------------------------------------------------

def build_engine(m, big):
    """What shows of a bigger engine: a stack up each side of the cowl to over the cab's roof in a shield (over the stock one's on the right), an
    oil-bath air cleaner on the bonnet; the V10 has taller stacks, a blister riveted over the bonnet's top and a second cleaner."""
    parts = []
    add = parts.append
    top = V10_TOP if big else V8_TOP
    for side in (-1, 1):
        x = side * STACK_X
        add(tube(f"feed{side}", [(side * (BONNET_X - 0.2), 3.4, STACK_Z + 1.0), (x, 3.0, STACK_Z + 0.8), (x, 3.8, STACK_Z)], 0.48, m["dark"]))
        add(tube(f"stack{side}", [(x, 3.6, STACK_Z), (x, top - 0.5, STACK_Z), (x, top, STACK_Z - STACK_BACK)], 0.52, m["rust"], sides=12))
        add(cylinder(f"shield{side}", (x, (5.0 + top - 1.6) / 2, STACK_Z), 0.8, top - 6.6, m["steel"], axis="y", segments=14, bevel=0.1))
        add(tube(f"stay{side}", [(x, 15.0, STACK_Z), (side * (BONNET_X - 1.2), BONNET_Y - 0.5, STACK_Z + 0.8)], 0.14, m["dark"]))
        for y in (5.4, top - 2.0):
            add(torus(f"clamp{side}{y}", (x, y, STACK_Z), 0.84, 0.1, m["dark"], axis="y", segments=14))
        add(box(f"bracket{side}", (min(x, side * (BONNET_X - 0.1)), 9.2, STACK_Z - 0.3), (max(x, side * (BONNET_X - 0.1)), 9.6, STACK_Z + 0.3), m["dark"], 0.03))
    cleaners = ((2.6, 18.0), (-2.6, 18.0)) if big else ((2.6, 18.0),)
    for i, (ax, az) in enumerate(cleaners):
        ay = BONNET_Y + (1.9 if big else 1.2)
        add(cylinder(f"cleaner{i}", (ax, ay, az), 1.4, 2.4, m["patch"], axis="y", segments=18, bevel=0.2))
        add(cylinder(f"cleaner_lid{i}", (ax, ay + 1.4, az), 1.55, 0.4, m["steel"], axis="y", segments=18, bevel=0.1))
        add(cylinder(f"cleaner_cap{i}", (ax, ay + 1.8, az), 0.4, 0.5, m["chrome"], axis="y", segments=10, bevel=0.08))
    if big:
        add(hull("blister", [(x, y, z) for (x, y) in ((-4.6, BONNET_Y - 0.3), (4.6, BONNET_Y - 0.3), (-3.6, BONNET_Y + 0.9), (3.6, BONNET_Y + 0.9))
                             for z in (15.0, 29.0)], m["salvage"], 0.25))
        rivets(add, "blister", [(sx * 4.3, BONNET_Y + 0.1, z) for sx in (-1, 1) for z in (16, 19.5, 23, 26.5)], "y", m["salvage"])
    return parts


def slit_plate(add, name, lo, hi, mat, m, axis, slit, out=0):
    """An armour plate with a dark vision slit (lo, hi corners of the slit, a little proud of the plate)."""
    plate(add, name, lo, hi, mat, axis, out)
    add(box(f"{name}_slit", slit[0], slit[1], m["dark"], 0.0))


def build_plates(m):
    """The scrap plates: a guard of bars before the radiator, a plate on each door, a plate with a slit over each half of the windshield."""
    parts = []
    add = parts.append
    z = GRILLE_Z + 0.35
    for i in range(6):
        x = -5.0 + i * 2.0
        add(box(f"bar{i}", (x - 0.35, HULL_TOP + 0.6, z), (x + 0.35, BONNET_Y - 1.4, z + 0.3), m["armour"] if i % 2 else m["rust"], 0.05))
    for y in (2.0, 8.4):
        add(box(f"bar_rail{y}", (-BONNET_X, y, z + 0.25), (BONNET_X, y + 0.7, z + 0.55), m["steel"], 0.05))
    for side in (-1, 1):
        x = side * (CAB_X + 0.06)
        a, b = min(x, x + side * 0.3), max(x, x + side * 0.3)
        plate(add, f"door_plate{side}", (a, CAB_FLOOR - 0.4, 4.6), (b, BELT_Y + 0.6, COWL_Z - 1.0), m["armour"] if side < 0 else m["rust"], "x")
        s0, s1 = sorted((side * 0.7, side * (CAB_X - 0.8)))
        zf = COWL_Z - 0.05
        slit_plate(add, f"ws_plate{side}", (s0, BELT_Y + 0.5, zf), (s1, ROOF_Y - 1.6, zf + 0.3), m["rust"] if side < 0 else m["armour"], m, "z",
                   ((s0 + 1.6, 13.0, zf + 0.28), (s1 - 1.6, 13.8, zf + 0.36)), out=1)
    return parts


def build_heavy(m):
    """The heavy plating: thick riveted plate over the radiator (shuttered), the bonnet's sides and top, the cab's doors, sides and
    windshield (slits to see through), and along the bed's sides."""
    parts = []
    add = parts.append
    A, R = m["armour"], m["rust"]
    z = GRILLE_Z + 0.3
    for i in range(4):
        y = HULL_TOP + 0.4 + i * 2.5
        add(hull(f"shutter{i}", [(x, yy, zz) for x in (-BONNET_X - 0.2, BONNET_X + 0.2) for (yy, zz) in ((y, z + 0.9), (y + 0.4, z + 1.1), (y + 2.6, z),
                                                                                                        (y + 2.8, z + 0.3))], A if i % 2 else R, 0.05))
    for side in (-1, 1):
        add(box(f"shutter_post{side}", (side * (BONNET_X + 0.2) - 0.3, HULL_TOP, z - 0.2), (side * (BONNET_X + 0.2) + 0.3, BONNET_Y - 0.6, z + 1.2),
                m["steel"], 0.05))
        x = side * (BONNET_X + 0.2)
        a, b = min(x, x + side * 0.4), max(x, x + side * 0.4)
        plate(add, f"bonnet_plate_a{side}", (a, HULL_TOP + 0.2, 21.8), (b, BONNET_Y - 1.2, GRILLE_Z - 0.4), A, "x")
        plate(add, f"bonnet_plate_b{side}", (a + side * 0.08, HULL_TOP + 0.5, 18.2), (b + side * 0.08, BONNET_Y - 1.5, 22.2),
              R if side < 0 else A, "x")
        x = side * (CAB_X + 0.06)
        a, b = min(x, x + side * 0.45), max(x, x + side * 0.45)
        plate(add, f"door_plate{side}", (a, CAB_FLOOR - 0.9, 4.3), (b, BELT_Y + 0.8, COWL_Z - 0.6), A, "x")
        plate(add, f"quarter_plate{side}", (a, CAB_FLOOR - 0.9, CAB_BACK + 0.1), (b, BELT_Y + 2.2, 4.1), R if side > 0 else A, "x")
        # Over the open side: a plate hung from the roof rail, a slit in it.
        slit_plate(add, f"side_plate{side}", (a + 0.02, BELT_Y + 2.4, CAB_BACK + 0.3), (b - 0.02, ROOF_Y - 1.5, COWL_Z - 1.0), A if side > 0 else R, m, "x",
                   ((min(b, b + side * 0.08) if side > 0 else a - 0.08, 13.0, 4.5), (b + 0.08 if side > 0 else a, 13.8, 11.0)))
        plate(add, f"side_skirt{side}", (a + 0.04, BELT_Y + 0.9, 4.4), (b - 0.04, BELT_Y + 2.5, COWL_Z - 0.8), A, "x")
        s0, s1 = sorted((side * 0.2, side * (CAB_X - 0.3)))
        zf = COWL_Z - 0.05
        slit_plate(add, f"ws_plate{side}", (s0, BELT_Y + 0.3, zf), (s1, ROOF_Y - 1.5, zf + 0.45), A, m, "z",
                   ((s0 + 2.0, 13.0, zf + 0.42), (s1 - 2.0, 13.8, zf + 0.5)), out=1)
        # Along the bed: a row of overlapping plates standing on its edge rail.
        edges = [BED_FRONT - 0.26 - i * 4.55 for i in range(5)]
        for i, (za, zb) in enumerate(zip(edges, edges[1:])):
            lap = 0.07 * (i % 2)
            x = side * (BED_X + 0.07 + lap)
            a, b = min(x, x + side * 0.4), max(x, x + side * 0.4)
            plate(add, f"bed_plate{side}{i}", (a, BED_TOP - 1.6 - lap, zb - 0.2), (b, BED_TOP + 3.6 + 0.5 * (i % 2), za + 0.2), (A, R, A, m["patch"])[(i + (side > 0)) % 4],
                  "x")
    add(hull("bonnet_roof", [(x, y, z) for (x, dy) in ((-BONNET_X - 0.3, -0.9), (BONNET_X + 0.3, -0.9), (-BONNET_X + 1.6, 0.2), (BONNET_X - 1.6, 0.2))
                             for (y, z) in ((BONNET_Y + 0.1 + dy, COWL_Z + 4.4), (BONNET_Y + 0.5 + dy, COWL_Z + 4.4), (BONNET_Y - 0.4 + dy, GRILLE_Z + 0.2),
                                            (BONNET_Y + dy, GRILLE_Z + 0.2))], A, 0.08))
    rivets(add, "bonnet_roof", [(sx * 4.0, BONNET_Y + 0.5, zz) for sx in (-1, 1) for zz in (20, 24, 28)], "y", A)
    return parts


# --- the attachments ----------------------------------------------------------------------------------------------------------------------

def build_cabin(m):
    """The troop cabin over the bed: steel walls with firing slits to over the riders' shoulders, a canvas roof on hoops over them, a closed
    front, a doorway in the back with a step; a bench along each side for three facing inward."""
    parts = []
    add = parts.append
    wall, roof = 14.0, CABIN_ROOF
    posts = [BED_FRONT - 0.5, -12.0, -20.0, BED_BACK + 0.5]
    panels = (m["paint"], m["salvage"], m["paint"], m["patch"], m["rust"], m["paint"])
    for side in (-1, 1):
        a, b = sorted((side * (BED_X - 0.4), side * (BED_X - 0.05)))
        for i, (za, zb) in enumerate(zip(posts, posts[1:])):
            add(box(f"panel{side}{i}", (a, BED_TOP, zb), (b, wall, za), panels[(i + (side > 0) * 3) % len(panels)], 0.05))
            sx = side * (BED_X - 0.05)
            add(box(f"slit{side}{i}", (min(sx - side * 0.02, sx + side * 0.06), 10.2, (za + zb) / 2 - 1.6),
                    (max(sx - side * 0.02, sx + side * 0.06), 11.0, (za + zb) / 2 + 1.6), m["dark"], 0.0))
        for i, z in enumerate(posts):
            add(box(f"post{side}{i}", (side * (BED_X - 0.2) - 0.4, BED_TOP - 0.1, z - 0.4), (side * (BED_X - 0.2) + 0.4, wall + 0.3, z + 0.4), m["steel"],
                    0.06))
        add(tube(f"cap_rail{side}", [(side * (BED_X - 0.2), wall + 0.2, BED_BACK + 0.4), (side * (BED_X - 0.2), wall + 0.2, BED_FRONT - 0.4)], 0.22,
                 m["steel"]))
        # The bench: a plank seat on brackets off the wall, cushions on it, a padded rail behind the shoulders.
        x0, x1 = sorted((side * 5.4, side * (BED_X - 0.45)))
        add(box(f"bench{side}", (x0, SEAT_TOP - 1.5, -28.0), (x1, SEAT_TOP - 0.9, -4.0), m["wood"], 0.08))
        for z in (-27.0, -16.0, -5.0):
            add(tube(f"bench_leg{side}{z}", [(side * 5.9, BED_TOP, z), (side * 5.9, SEAT_TOP - 1.5, z)], 0.2, m["dark"]))
        for i, z in enumerate(CABIN_ROWS):
            c0, c1 = sorted((side * 5.5, side * 10.4))
            add(box(f"cushion{side}{i}", (c0, SEAT_TOP - 0.92, z - 2.8), (c1, SEAT_TOP, z + 2.8), m["leather"], 0.3))
        r0, r1 = sorted((side * 10.2, side * (BED_X - 0.42)))
        add(box(f"backrest{side}", (r0, SEAT_TOP + 1.2, -27.6), (r1, SEAT_TOP + 5.2, -4.4), m["leather"], 0.3))
    plate(add, "side_patch", (-BED_X - 0.1, BED_TOP + 1.0, -19.0), (-BED_X + 0.1, 8.5, -13.0), m["rust"], "x")
    add(box("front_wall", (-BED_X + 0.4, BED_TOP, BED_FRONT - 0.5), (BED_X - 0.4, roof - 1.6, BED_FRONT - 0.16), m["salvage"], 0.05))
    # The back: a wall either side of the doorway, a half door hung open on the left, a step.
    door = 3.4
    for side in (-1, 1):
        a, b = sorted((side * door, side * (BED_X - 0.4)))
        add(box(f"back_wall{side}", (a, BED_TOP, BED_BACK + 0.16), (b, wall, BED_BACK + 0.5), m["paint"] if side < 0 else m["patch"], 0.05))
        add(box(f"jamb{side}", (side * door - 0.35, BED_TOP - 0.1, BED_BACK - 0.05), (side * door + 0.35, roof - 1.7, BED_BACK + 0.6), m["steel"], 0.05))
    add(box("lintel", (-door, roof - 2.4, BED_BACK + 0.1), (door, roof - 1.62, BED_BACK + 0.45), m["steel"], 0.05))
    add(box("half_door", (door + 0.4, BED_TOP + 0.3, BED_BACK - 0.45), (door + 6.6, 8.5, BED_BACK - 0.12), m["rust"], 0.05))
    add(box("step", (-door + 0.3, -3.3, BED_BACK - 1.9), (door - 0.3, -2.9, BED_BACK - 0.5), m["plate"], 0.04))
    for side in (-1, 1):
        add(tube(f"step_iron{side}", [(side * (door - 0.5), BED_TOP - 1.0, BED_BACK + 0.2), (side * (door - 0.5), -3.1, BED_BACK - 1.2)], 0.18, m["dark"]))
    # The canvas roof on four hoops from the walls' tops, a gap for air under its eaves.
    hoops = [BED_FRONT - 0.5, -11.8, -21.2, BED_BACK + 0.5]
    for i, (za, zb) in enumerate(zip(hoops, hoops[1:])):
        pts = []
        for z, s in ((za, 0.0), (zb, 0.0), ((za + zb) / 2, 0.3)):
            pts += [(x, y - (s if y > wall + 2 else 0), z) for (x, y) in ((-BED_X - 0.25 + s, wall + 0.9), (BED_X + 0.25 - s, wall + 0.9),
                                                                         (-BED_X - 0.25 + s, roof - 1.8), (BED_X + 0.25 - s, roof - 1.8),
                                                                         (-BED_X + 2.2, roof - s), (BED_X - 2.2, roof - s))]
        add(hull(f"tarp{i}", pts, m["tarp"], 0.3))
    for i, z in enumerate(hoops):
        add(tube(f"hoop{i}", [(-BED_X - 0.1, wall, z), (-BED_X - 0.35, roof - 1.8, z), (-BED_X + 2.2, roof + 0.1, z), (BED_X - 2.2, roof + 0.1, z),
                              (BED_X + 0.35, roof - 1.8, z), (BED_X + 0.1, wall, z)], 0.2, m["tarp_dark"]))
    for side in (-1, 1):
        for i, z in enumerate((-7.0, -16.5, -26.0)):
            add(tube(f"lash{side}{i}", [(side * (BED_X + 0.3), wall + 1.2, z), (side * (BED_X + 0.1), wall - 2.0, z - 0.2)], 0.08, m["rope"]))
    return parts


def build_guns(m):
    """The gun deck: low armour along the bed's sides, a bench across its front for three facing back, and at the back two turret
    pedestals side by side, each gunner on a stool outboard of theirs in a shielded tub that hangs out past the bed's side."""
    parts = []
    add = parts.append
    wall = BED_TOP + 4.2
    tx, ty, tz = TURRET
    tub_front, tub_back = tz + 4.0, tz - 4.0
    plates = (m["armour"], m["rust"], m["armour"], m["patch"])
    edges = [BED_FRONT - 0.5, -9.0, -15.2, tub_front + 0.1]
    for side in (-1, 1):
        for i, (za, zb) in enumerate(zip(edges, edges[1:])):
            lap = 0.06 * (i % 2)
            a, b = sorted((side * (BED_X - 0.42 - lap), side * (BED_X - 0.05 - lap)))
            add(box(f"armour{side}{i}", (a, BED_TOP - 0.1 - lap, zb - 0.15), (b, wall + 0.5 * (i % 2), za + 0.15), plates[(i + (side > 0) * 2) % 4], 0.06))
        add(box(f"angle{side}", (side * (BED_X - 0.25) - 0.4, wall - 0.1, tub_front), (side * (BED_X - 0.25) + 0.4, wall + 0.25, BED_FRONT - 0.5),
                m["dark"], 0.05))
        # The tub: a floor hung out past the side on two brackets, a shield round it to the gunner's chest, the bed's back corner closed.
        a, b = sorted((side * (BED_X - 0.1), side * TUB_X))
        add(box(f"tub_floor{side}", (a, BED_TOP - 0.7, tub_back), (b, BED_TOP - 0.02, tub_front), m["plate"], 0.06))
        for z in (tub_back + 1.0, tub_front - 1.0):
            add(tube(f"tub_bracket{side}{z}", [(side * (BED_X - 0.6), HULL_TOP + 1.0, z), (side * (TUB_X - 0.3), BED_TOP - 0.7, z)], 0.25, m["dark"]))
        o0, o1 = sorted((side * TUB_X, side * (TUB_X + 0.35)))
        top = BED_TOP + 6.2
        add(box(f"tub_out{side}", (o0, BED_TOP - 0.8, tub_back - 0.1), (o1, top, tub_front + 0.1), m["armour"], 0.06))
        sx = side * (TUB_X + 0.35)
        add(box(f"tub_slit{side}", (min(sx - side * 0.02, sx + side * 0.06), top - 1.6, tz - 1.6), (max(sx - side * 0.02, sx + side * 0.06), top - 0.9, tz + 1.6),
                m["dark"], 0.0))
        for k, z in enumerate((tub_front, tub_back)):
            c0, c1 = sorted((side * (BED_X - 0.45), side * (TUB_X + 0.05)))
            add(box(f"tub_end{side}{k}", (c0, BED_TOP - 0.85, z - 0.2), (c1, top - 0.6 * k, z + 0.2), m["rust"] if k else m["armour"], 0.06))
        plate(add, f"tub_patch{side}", (o1 - 0.05 if side > 0 else o0 - 0.15, BED_TOP + 0.6, tz - 3.0), (o1 + 0.15 if side > 0 else o0 + 0.05, BED_TOP + 3.4, tz + 0.2),
              m["patch"], "x")
        # The stool, the gunner's hips over it facing out.
        gx = side * GUNNER_X
        add(box(f"stool{side}", (gx - 1.7, SEAT_TOP - 0.8, tz - 1.7), (gx + 1.7, SEAT_TOP, tz + 1.7), m["leather"], 0.3))
        add(tube(f"stool_post{side}", [(gx, BED_TOP, tz), (gx, SEAT_TOP - 0.8, tz)], 0.4, m["dark"]))
        # The pedestal: a plinth on the bed, four legs to a ring under the turret's foot.
        px = side * tx
        add(box(f"plinth{side}", (px - 2.3, BED_TOP, tz - 2.3), (px + 2.3, BED_TOP + 0.7, tz + 2.3), m["steel"], 0.1))
        for ax in (-1, 1):
            for az in (-1, 1):
                add(tube(f"leg{side}{ax}{az}", [(px + ax * 1.9, BED_TOP + 0.7, tz + az * 1.9), (px + ax * 0.9, ty - 0.6, tz + az * 0.9)], 0.26, m["dark"]))
        add(cylinder(f"column{side}", (px, (BED_TOP + ty) / 2, tz), 0.8, ty - BED_TOP - 1.0, m["dark"], axis="y", segments=14, bevel=0.1))
        add(cylinder(f"ring{side}", (px, ty - 0.35, tz), 1.9, 0.7, m["steel"], axis="y", segments=20, bevel=0.15))
    add(box("back_plate", (-BED_X + 0.45, BED_TOP, BED_BACK + 0.1), (BED_X - 0.45, wall, BED_BACK + 0.5), m["armour"], 0.06))
    plate(add, "back_patch", (-6.0, BED_TOP + 0.5, BED_BACK - 0.1), (-1.0, wall - 0.5, BED_BACK + 0.15), m["rust"], "z", out=-1)
    # The bench across the front, its back to the cab: three cushions on a box, the riders facing the turrets.
    z = DECK_SEAT_Z
    add(box("bench_base", (-10.4, BED_TOP, z - 2.0), (10.4, SEAT_TOP - 0.9, z + 2.2), m["dark"], 0.1))
    for i, x in enumerate(SEATS):
        add(box(f"cushion{i}", (x - 3.2, SEAT_TOP - 0.92, z - 2.5), (x + 3.2, SEAT_TOP, z + 2.5), m["leather"], 0.3))
    add(hull("bench_back", [(x, y, zz) for x in (-10.4, 10.4) for (y, zz) in ((SEAT_TOP - 0.3, z + 2.1), (SEAT_TOP + 5.0, z + 2.5), (SEAT_TOP - 0.3, z + 2.9),
                                                                             (SEAT_TOP + 5.0, z + 3.2))], m["leather"], 0.3))
    for x in (-10.0, 0.0, 10.0):
        add(tube(f"back_post{x}", [(x, BED_TOP, z + 3.25), (x, SEAT_TOP + 4.6, z + 3.25)], 0.2, m["dark"]))
    return parts


# --- output -------------------------------------------------------------------------------------------------------------------------------

def grime(p):
    """The dirt on the Hog (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.68 + 0.32 * max(0.0, min(1.0, (p[1] + 8) / 12))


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


VIEWS = (((64, 26, 78), ""), ((-68, 30, -74), "-rear"), ((-95, 4, 0), "-side"))


def render_setup():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 900
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=900, location=B((0, GROUND, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    scene.camera = cam


def render(path, views):
    scene = bpy.context.scene
    cam = scene.camera
    for eye, suffix in views:
        cam.location = B(eye)
        cam.rotation_euler = (B((0, 3, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def place(ob, at, turn=0.0):
    """A linked copy of ob at game point at, turned about the game's x (for the preview's belt)."""
    copy = ob.copy()
    copy.data = ob.data
    copy.location = B(at)
    copy.rotation_euler = (turn, 0, 0)
    bpy.context.collection.objects.link(copy)
    return copy


def belt_line(wheels, count):
    """count points evenly along the belt round wheels ((z, y, radius), any order round the loop), as the game runs it (the outer tangents
    and the arcs between them): each (z, y, outward (z, y))."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(wheels, wheels[1:] + wheels[:1]))
    if area < 0:
        wheels = wheels[::-1]

    def outside(a, b):
        wz, wy = b[0] - a[0], b[1] - a[1]
        apart = math.hypot(wz, wy)
        wz, wy = wz / apart, wy / apart
        lean = max(-1.0, min(1.0, (a[2] - b[2]) / apart))
        s = math.sqrt(1 - lean * lean)
        return (wz * lean + wy * s, wy * lean - wz * s)

    n = len(wheels)
    outs = [outside(wheels[i], wheels[(i + 1) % n]) for i in range(n)]
    pieces = []
    for i in range(n):
        a, b, o = wheels[i], wheels[(i + 1) % n], outs[i]
        p, q = (a[0] + o[0] * a[2], a[1] + o[1] * a[2]), (b[0] + o[0] * b[2], b[1] + o[1] * b[2])
        pieces.append(("line", math.dist(p, q), p, q, o))
        nxt = outs[(i + 1) % n]
        sweep = math.atan2(nxt[1], nxt[0]) - math.atan2(o[1], o[0])
        if sweep < 0:
            sweep += 2 * math.pi
        if sweep > 1.5 * math.pi:
            sweep = 0.0
        pieces.append(("arc", sweep * b[2], b, math.atan2(o[1], o[0]), None))
    total = sum(p[1] for p in pieces)
    points = []
    for k in range(count):
        s = total * k / count
        for kind, length, a, b, o in pieces:
            if s > length:
                s -= length
                continue
            if kind == "line":
                t = s / length if length else 0
                points.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, o))
            else:
                ang = b + s / a[2]
                points.append((a[0] + math.cos(ang) * a[2], a[1] + math.sin(ang) * a[2], (math.cos(ang), math.sin(ang))))
            break
    return points


def show_track(shown, gear, side, sprocket, idler, roads, road, links):
    """One side's track in a preview: its wheels where they stand at rest and the belt's links along its line."""
    x = side * TRACK_X
    shown.append(place(gear["madbeep_hog_sprocket"], (x, sprocket[1], sprocket[0])))
    shown.append(place(gear["madbeep_hog_idler"], (x, idler[1], idler[0])))
    mesh, road_y, radius = road
    wheels = [(sprocket[0], sprocket[1], SPROCKET_RADIUS)] + [(z, road_y, radius) for z in sorted(roads, reverse=sprocket[0] > idler[0])]
    wheels.append((idler[0], idler[1], IDLER_RADIUS))
    for z in roads:
        shown.append(place(gear[mesh], (x, road_y, z)))
    for z, y, (oz, oy) in belt_line(wheels, links):
        shown.append(place(gear["madbeep_hog_link"], (x, y, z), math.atan2(-oz, oy)))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepHog"
    m = {
        # A drab khaki long faded by the sand, over scrap of every other colour.
        "paint": tiled_material("Paint", "Severe_C_01.dds", 12, rough=0.6, tint=(0.8, 0.76, 0.5)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.56, 0.56, 0.5)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.75, 0.7, 0.66)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.55, 0.5, 0.36)),
        "armour": tiled_material("Armour", "Corrosion_C_12.dds", 14, "Corrosion_C_12_n.dds", rough=0.7, metal=0.5, tint=(0.5, 0.5, 0.46)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.72, 0.74, 0.72)),
        "chrome": tiled_material("Chrome", "basicGate.dds", 8, "basicGate_n.dds", rough=0.35, metal=0.8, tint=(0.95, 0.95, 0.9)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.36, 0.36, 0.36)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "wood": tiled_material("Wood", "wood.png", 8, own=True, rough=0.8),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.9),
        "tarp": tiled_material("Tarp", "hide.png", 18, own=True, rough=0.9, tint=(0.8, 0.76, 0.6)),
        "tarp_dark": tiled_material("TarpDark", "hide.png", 10, own=True, rough=0.9, tint=(0.52, 0.5, 0.4)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.6, 0.6, 0.6)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.5, 0.58, 0.66)),
        "tail": tiled_material("Tail", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.25, 0.18)),
    }
    body = join("body", build_body(m))
    bake_vertex_ao(body)
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_hog_body.mesh"), grime)
    gear = {}
    for name, build in (("madbeep_hog_wheel", lambda: build_wheel(m)), ("madbeep_hog_link", lambda: build_link(m)),
                        ("madbeep_hog_roadwheel", lambda: track_wheel(m, "road", ROAD_RADIUS, True, 6, 1.25, 0.32)),
                        ("madbeep_hog_bogiewheel", lambda: track_wheel(m, "bogie", BOGIE_RADIUS, True, 5, 1.05, 0.26)),
                        ("madbeep_hog_sprocket", lambda: track_wheel(m, "sprocket", SPROCKET_RADIUS, False, 7, 1.7, 0.5, teeth=16)),
                        ("madbeep_hog_idler", lambda: track_wheel(m, "idler", IDLER_RADIUS, False, 5, 1.7, 0.6))):
        ob = join(name, build())
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"))
        gear[name] = ob
    extras = {}
    for name, build in (("madbeep_hog_halftrack", build_halftrack), ("madbeep_hog_fulltrack", build_fulltrack),
                        ("madbeep_hog_v8", lambda m: build_engine(m, False)), ("madbeep_hog_v10", lambda m: build_engine(m, True)),
                        ("madbeep_hog_plates", build_plates), ("madbeep_hog_heavy", build_heavy), ("madbeep_hog_cabin", build_cabin),
                        ("madbeep_hog_guns", build_guns)):
        extra = join(name, build(m))
        bake_vertex_ao(extra)
        used += export_tiled(extra, prefix, os.path.join(OUT_DIR, name + ".mesh"), grime)
        extras[name] = extra
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_hog.material"), prefix, used, OUT_DIR)

    if PICTURE:
        copies = [place(gear["madbeep_hog_wheel"], (side * WHEEL_X, WHEEL_Y, FRONT_Z)) for side in (-1, 1)]
        for side in (-1, 1):
            show_track(copies, gear, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, ("madbeep_hog_bogiewheel", BOGIE_Y, BOGIE_RADIUS), HALF_LINKS)
        picture([body, extras["madbeep_hog_halftrack"]], PICTURE, copies)

    if PREVIEW:
        # The stock half-track bare; with the scrap plates, the V8 and the gun deck; the full track with the heavy plating, the V10 and the
        # troop cabin; the full track bare.
        show_tints(m)
        render_setup()
        for label, full, shown, views in (("", False, (), VIEWS), ("-guns", False, ("plates", "v8", "guns"), VIEWS[:2]),
                                          ("-full", True, ("heavy", "v10", "cabin"), VIEWS), ("-full-bare", True, (), VIEWS[:1])):
            for ob in [*gear.values(), *extras.values()]:
                ob.hide_render = True
            for name in (("fulltrack" if full else "halftrack"), *shown):
                extras["madbeep_hog_" + name].hide_render = False
            copies = []
            for side in (-1, 1):
                if full:
                    show_track(copies, gear, side, FULL_SPROCKET, FULL_IDLER, FULL_ROADS, ("madbeep_hog_roadwheel", ROAD_Y, ROAD_RADIUS), FULL_LINKS)
                else:
                    show_track(copies, gear, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, ("madbeep_hog_bogiewheel", BOGIE_Y, BOGIE_RADIUS), HALF_LINKS)
                    copies.append(place(gear["madbeep_hog_wheel"], (side * WHEEL_X, WHEEL_Y, FRONT_Z)))
            for c in copies:
                c.hide_render = False
            render(PREVIEW.replace(".png", label + ".png"), views)
            for c in copies:
                bpy.data.objects.remove(c)


main()
