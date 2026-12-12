"""Builds the Mule in Blender (headless) and writes the game meshes: a bonneted medium truck of the 1950s cobbled from scrap. A tall bonnet
between rounded front fenders, an upright grille with a chevron across it and a round headlamp on a bracket at each side of it, a steel
bumper; a three-seat cab with a split windshield (empty frames, no glass); behind it a bare ladder frame that takes one of the attachments.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_mule.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Puma is (blendkit's tiled export: the game's building textures tiled over the parts, ambient occlusion and grime in the vertex
colours; the tyres and the seats are the mod's own rubber and leather). Writes madbeep_mule_body.mesh, the suspensions' madbeep_mule_axles.mesh and madbeep_mule_axles_lifted.mesh, the bigger engines' madbeep_mule_engine_v8.mesh, the attachments'
madbeep_mule_cargo.mesh (a covered bed), madbeep_mule_bus.mesh (a windowed box of seats) and madbeep_mule_turrets.mesh (a fortified,
stepped platform of three turret pedestals), madbeep_mule_tanker.mesh (a fuel tank in a cage) and its loose item's madbeep_mule_tanker_item.mesh, the armour's madbeep_mule_armour_scrap.mesh and madbeep_mule_armour_plates.mesh (armourkit's
tiers), and madbeep_mule.material. The game draws the tyres with build_tyres.py's shared models: the stock wheels (the front ones and
the rear twins) are built here only for the picture and the preview.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), its length centred on the
origin (the physics box's middle): the box is 24 by 10 by 78, the wheels at rest at (+-WHEEL_X, -3, FRONT_Z) and, twins, (+-REAR_X, -3, REAR_Z)
(LIFT lower on the lifted suspension), radius 5, so the ground at rest is at y -8. The cab's bench has its cushions' tops at SEAT_TOP and their
middles at SEAT_Z; the attachments' floor tops are at BED_TOP from BED_FRONT to BED_BACK. MadBeepMod's positions are these.
Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armourkit as ak  # noqa: E402
from blendkit import (steering_wheel, suspension_frame, OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, tiled_material, torus,
                      tube, write_tiled_materials)

WHEEL_RADIUS, WHEEL_WIDTH = 5.0, 3.2
WHEEL_X, FRONT_Z, REAR_Z = 10.0, 25.0, -18.0
# The rear wheels are twins: each pair's middle across (MadBeepMod's rear wheels), one tyre's width and the gap between the two.
REAR_X, TWIN_WIDTH, TWIN_GAP = 8.9, 2.9, 0.3
# The bigger engines' exhaust stack behind the cab's right corner: its middle (x, z) and its tip's height (MadBeepMod's exhaust outlet with
# them: the tip, pointing up and back).
STACK_X, STACK_Z, STACK_TOP = 9.4, 1.3, 24.0
TWIN_HALF = TWIN_WIDTH + TWIN_GAP / 2
# The frame rails' middles across and their top; the front bumper's face and the frame's back end.
RAIL_X, RAIL_TOP, NOSE_Z, TAIL_Z = 4.6, 3.0, 39.0, -38.8
# The bonnet: its half width, its top at the cowl and at the grille, the grille's face; the cowl (the cab's front).
BONNET_X, BONNET_Y, GRILLE_Z, COWL_Z = 6.2, 11.0, 36.0, 18.0
# The cab: its half width, its back, its floor's top, the beltline (the windows' sills), the roof.
CAB_X, CAB_BACK, CAB_FLOOR, BELT_Y, ROOF_Y = 10.4, 2.0, 4.0, 11.5, 19.5
# The bench: the three riders across (the driver at -x), the cushions' middle along z, their top.
SEATS, SEAT_Z, SEAT_TOP = (-6.0, 0.0, 6.0), 9.5, 8.5
# The attachments' floor: its top, front and back; their sides' half width.
BED_TOP, BED_FRONT, BED_BACK, BED_X = 5.5, 0.6, TAIL_Z, 11.6
# How much lower the lifted suspension holds the wheels at rest (MadBeepMod's lift).
LIFT = 1.5
# The headlamps' glass (+-x, y, z): MadBeepMod's lights stand just ahead of it.
LAMP = (8.9, 6.0, GRILLE_Z - 0.4)
# The exhaust's end (x, y, z) under the right side behind the cab, pointing back, out and down: MadBeepMod's exhaust outlet.
EXHAUST_END = (9.6, -1.6, -11.6)
# The passenger box's rows (the cushions' middles along z) and its seats across.
BUS_ROWS, BUS_X = (-4.6, -11.6, -18.6, -25.6, -32.6), 7.4
# The turret platform's tiers (their floors' tops and z ranges, front to back) and the gunners' cushions' middles along z; each turret's foot
# stands TURRET_BEHIND behind its gunner's feet and TURRET_UP over them (the Puma's crossbow posts).
TIERS = ((BED_TOP, BED_FRONT, -12.6), (BED_TOP + 2.5, -12.6, -25.6), (BED_TOP + 5.0, -25.6, BED_BACK))
GUNNER_ZS = (-3.6, -16.6, -29.6)
TURRET_BEHIND, TURRET_UP = 3.5, 8.3


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    chassis(m, add)
    front(m, add)
    cab(m, add)
    rear(m, add)
    return parts


def chassis(m, add):
    """The ladder frame from the bumper to the tail, its crossmembers, the rear mudguards on their brackets, the fuel tank, a battery box and
    the exhaust under the right side."""
    for side in (-1, 1):
        add(box(f"rail{side}", (side * RAIL_X - 0.5, 0.0, TAIL_Z), (side * RAIL_X + 0.5, RAIL_TOP, NOSE_Z - 1.5), m["dark"], 0.1))
    for i, z in enumerate((34.0, 10.0, -6.0, -26.0, TAIL_Z + 0.5)):
        add(box(f"cross{i}", (-RAIL_X, 0.4, z - 0.4), (RAIL_X, 2.6, z + 0.4), m["dark"], 0.08))
    # The rear mudguards: an arc of plate over each rear wheel, held off the rail by two brackets.
    for side in (-1, 1):
        arc(add, f"guard{side}", side, REAR_X - TWIN_HALF - 0.3, REAR_X + TWIN_HALF + 0.3, REAR_Z, WHEEL_RADIUS + 0.9, 30, 150, m["rust"] if side < 0 else m["salvage"])
        for dz in (-3.0, 3.0):
            add(tube(f"guard_arm{side}{dz}", [(side * (RAIL_X + 0.5), 1.5, REAR_Z + dz), (side * (REAR_X - TWIN_HALF + 0.2), 2.4, REAR_Z + dz * 1.15)], 0.2,
                     m["dark"]))
    # The fuel tank hung under the left rail, the battery and tool box under the right one, between the cab and the rear wheels.
    add(cylinder("tank", (-7.6, -0.2, -4.0), 2.0, 9.0, m["paint"], axis="z", segments=20, bevel=0.3))
    for dz in (-2.5, 2.5):
        add(torus(f"tank_strap{dz}", (-7.6, -0.2, -4.0 + dz), 2.05, 0.12, m["dark"], axis="z", segments=20))
    add(cylinder("tank_cap", (-7.6, 1.9, -1.5), 0.45, 0.5, m["chrome"], axis="y", segments=10, bevel=0.08))
    add(box("toolbox", (6.0, -2.0, -8.8), (10.6, 2.0, 0.0), m["patch"], 0.12))
    add(box("toolbox_lid", (6.2, 1.6, -8.6), (10.8, 2.08, -0.2), m["steel"], 0.06))
    for z in (-6.5, -2.3):
        add(box(f"latch{z}", (10.6, 0.6, z - 0.3), (10.85, 1.3, z + 0.3), m["chrome"], 0.03))
    # The exhaust from the manifold down the right rail, through a muffler under the cab, out behind the tool box.
    ex, ey, ez = EXHAUST_END
    add(tube("pipe", [(3.4, 2.0, 30.0), (5.6, -0.6, 27.0), (5.8, -1.4, 16.0), (5.8, -1.4, -9.0), (ex - 0.4, ey, ez + 0.4)], 0.4, m["dark"]))
    add(cylinder("muffler", (5.8, -1.4, 8.0), 1.2, 7.0, m["rust"], axis="z", segments=14, bevel=0.3))
    add(cylinder("tip", (ex, ey, ez), 0.5, 1.2, m["dark"], axis="z", segments=12, bevel=0.06))


def arc(add, name, side, x0, x1, cz, r, a0, a1, mat, cy=-3.0, thickness=0.35, steps=10):
    """A fender's curved plate across x0..x1 (|x|, on side), round the wheel at (cz, cy) at radius r from a0 to a1 degrees (0 ahead, 90 up)."""
    xa, xb = sorted((side * x0, side * x1))
    angles = [math.radians(a0 + (a1 - a0) * i / steps) for i in range(steps + 1)]
    for i, (p, q) in enumerate(zip(angles, angles[1:])):
        pts = []
        for a in (p, q):
            for rr in (r, r + thickness):
                pts += [(x, cy + rr * math.sin(a), cz + rr * math.cos(a)) for x in (xa, xb)]
        add(hull(f"{name}_{i}", pts, mat, 0.04))


def front(m, add):
    """The front: the bonnet with its louvres between the round fenders, the grille, the headlamps on brackets, the bumper."""
    # The fenders round the front wheels, running back into the step under the cab's door.
    for side in (-1, 1):
        arc(add, f"fender{side}", side, WHEEL_X - 2.4, WHEEL_X + 2.2, FRONT_Z, WHEEL_RADIUS + 1.1, 8, 168, m["paint"])
        a, b = sorted((side * 6.2, side * (WHEEL_X - 2.4)))
        add(box(f"apron{side}", (a, 1.0, FRONT_Z - 5.5), (b, 2.4, FRONT_Z + 6.0), m["dark"], 0.05))
        s0, s1 = sorted((side * (CAB_X - 1.2), side * (WHEEL_X + 2.2)))
        add(box(f"step{side}", (s0, -2.2, CAB_BACK + 0.4), (s1, -1.6, FRONT_Z - 5.8), m["plate"], 0.06))
        add(tube(f"step_arm{side}", [(side * (RAIL_X + 0.5), 1.0, 9.0), (side * (CAB_X - 0.8), -1.7, 9.0)], 0.22, m["dark"]))

    # The bonnet: its sides down to the aprons, a rounded top falling a little toward the grille, the hinge down its middle, louvres.
    for side in (-1, 1):
        a, b = sorted((side * (BONNET_X - 0.3), side * BONNET_X))
        add(hull(f"bonnet_side{side}", [(x, y, z) for x in (a, b) for (y, z) in ((1.0, COWL_Z), (1.0, GRILLE_Z), (BONNET_Y - 0.9, COWL_Z),
                                                                                (BONNET_Y - 1.4, GRILLE_Z))], m["paint"], 0.05))
        for i in range(5):
            z = 21.0 + i * 1.3
            add(box(f"louvre{side}{i}", (min(side * (BONNET_X + 0.15), side * BONNET_X), 5.0, z),
                    (max(side * (BONNET_X + 0.15), side * BONNET_X), 8.6, z + 0.55), m["dark"], 0.03))
    top = [(x, y, z) for (x, dy) in ((-BONNET_X, -0.9), (BONNET_X, -0.9), (-BONNET_X + 1.2, 0.0), (BONNET_X - 1.2, 0.0))
           for (y, z) in ((BONNET_Y + dy, COWL_Z), (BONNET_Y - 0.5 + dy, GRILLE_Z))]
    add(hull("bonnet_top", top, m["paint"], 0.3))
    add(tube("hinge", [(0, BONNET_Y + 0.05, COWL_Z + 0.2), (0, BONNET_Y - 0.45, GRILLE_Z - 0.2)], 0.18, m["steel"]))
    add(box("cowl", (-CAB_X + 0.4, BELT_Y - 1.2, COWL_Z - 0.6), (CAB_X - 0.4, BELT_Y, COWL_Z + 0.4), m["paint"], 0.15))
    for side in (-1, 1):
        add(cylinder(f"filler{side}", (side * 3.0, BONNET_Y + 0.1, COWL_Z + 2.0), 0.5, 0.6, m["chrome"], axis="y", segments=10, bevel=0.08))

    grille(m, add)
    lx, ly, lz = LAMP
    for side in (-1, 1):
        x = side * lx
        add(tube(f"lamp_arm{side}", [(side * BONNET_X, 3.0, lz - 1.6), (x, ly - 1.3, lz - 1.6)], 0.25, m["dark"]))
        add(cylinder(f"lamp_stem{side}", (x, ly - 1.0, lz - 1.6), 0.25, 1.2, m["dark"], axis="y", segments=8, bevel=0.0))
        add(cylinder(f"lamp_bucket{side}", (x, ly, lz - 1.3), 1.25, 1.8, m["paint"], axis="z", segments=20, bevel=0.3))
        add(torus(f"lamp_ring{side}", (x, ly, lz - 0.25), 1.1, 0.16, m["chrome"], axis="z", segments=20))
        add(cylinder(f"lamp{side}", (x, ly, lz - 0.35), 1.0, 0.25, m["glass"], axis="z", segments=20, bevel=0.06))

    add(box("bumper", (-12.0, -1.2, NOSE_Z - 1.8), (12.0, 1.2, NOSE_Z), m["steel"], 0.15))
    for side in (-1, 1):
        add(box(f"bumper_iron{side}", (side * RAIL_X - 0.4, -0.6, NOSE_Z - 2.6), (side * RAIL_X + 0.4, 0.6, NOSE_Z - 1.6), m["dark"], 0.05))
        add(torus(f"hook{side}", (side * 7.5, -1.6, NOSE_Z - 0.6), 0.6, 0.18, m["dark"], axis="x", segments=12))
    add(box("plate", (-2.6, -0.8, NOSE_Z - 0.05), (2.6, 0.8, NOSE_Z + 0.1), m["salvage"], 0.02))


def grille(m, add):
    """The upright grille in a heavy surround: vertical slats over a dark back, a chevron across them pointing down, a badge under it."""
    z0, z1, top, bottom, edge = GRILLE_Z - 0.6, GRILLE_Z + 0.2, BONNET_Y - 1.4, 1.0, BONNET_X
    add(box("grille_back", (-edge + 0.4, bottom, z0 - 0.4), (edge - 0.4, top, z0), m["dark"], 0.05))
    add(box("surround_top", (-edge + 0.06, top - 0.6, z0 + 0.06), (edge - 0.06, top, z1), m["paint"], 0.15))
    add(box("surround_bottom", (-edge + 0.06, bottom, z0 + 0.06), (edge - 0.06, bottom + 0.7, z1), m["paint"], 0.12))
    for side in (-1, 1):
        a, b = sorted((side * (edge - 0.7), side * edge))
        add(box(f"surround{side}", (a + side * 0.05, bottom - 0.05, z0), (b + side * 0.05, top + 0.05, z1 + 0.05), m["paint"], 0.12))
    for i in range(9):
        x = -4.4 + i * 1.1
        add(box(f"slat{i}", (x - 0.18, bottom + 0.6, z0), (x + 0.18, top - 0.5, z1 - 0.15), m["steel"], 0.04))
    for side in (-1, 1):
        add(tube(f"chevron{side}", [(side * (edge - 0.6), top - 1.0, z1 + 0.05), (0, top - 4.8, z1 + 0.05)], 0.32, m["chrome"]))
    add(box("badge", (-1.4, bottom + 1.0, z1 - 0.1), (1.4, bottom + 1.8, z1 + 0.1), m["chrome"], 0.05))


def cab(m, add):
    """The cab: its floor on the frame, the doors and their open windows, a quarter window behind each, the split windshield's empty frame,
    the roof with a visor, the back wall with its window, the mirrors; the dash, the wheel and the bench inside."""
    add(box("cab_floor", (-CAB_X + 0.08, CAB_FLOOR - 1.0, CAB_BACK + 0.06), (CAB_X - 0.08, CAB_FLOOR, COWL_Z), m["plate"], 0.08))
    add(box("firewall", (-CAB_X + 0.4, CAB_FLOOR, COWL_Z - 0.4), (CAB_X - 0.4, BELT_Y - 1.0, COWL_Z), m["dark"], 0.05))
    for side in (-1, 1):
        x0, x1 = sorted((side * (CAB_X - 0.4), side * CAB_X))
        door = m["paint"] if side < 0 else m["patch"]
        add(box(f"door{side}", (x0, CAB_FLOOR - 1.06, 6.4), (x1, BELT_Y, COWL_Z - 0.6), door, 0.08))
        add(box(f"quarter{side}", (x0, CAB_FLOOR - 1.06, CAB_BACK), (x1, BELT_Y, 6.2), m["paint"], 0.08))
        add(box(f"handle{side}", (side * (CAB_X + 0.05) - 0.1, BELT_Y - 1.2, 7.4), (side * (CAB_X + 0.05) + 0.1, BELT_Y - 0.8, 8.8), m["chrome"],
                0.03))
        for z in (8.0, 15.0):
            add(cylinder(f"door_hinge{side}{z}", (side * (CAB_X + 0.1), z - 8.0 + 4.0, 17.2), 0.25, 0.9, m["dark"], axis="y", segments=8,
                         bevel=0.0))
        # The pillars round the open windows: the A-pillar raked back up to the roof, the door's back post, the B-pillar at the back corner.
        px = side * (CAB_X - 0.3)
        add(tube(f"a_pillar{side}", [(px, BELT_Y, COWL_Z - 0.4), (px, ROOF_Y - 0.4, COWL_Z - 1.6)], 0.32, m["paint"]))
        add(tube(f"post{side}", [(px, BELT_Y, 6.3), (px, ROOF_Y - 0.4, 6.3)], 0.28, m["paint"]))
        add(tube(f"b_pillar{side}", [(px, BELT_Y, CAB_BACK + 0.4), (px, ROOF_Y - 0.4, CAB_BACK + 0.4)], 0.4, m["paint"]))
        add(tube(f"sill{side}", [(px, BELT_Y + 0.1, CAB_BACK + 0.4), (px, BELT_Y + 0.1, COWL_Z - 0.4)], 0.22, m["paint"]))
        # The big mirror on two arms off the A-pillar.
        mx = side * (CAB_X + 2.2)
        for dy in (0.0, 3.0):
            add(tube(f"mirror_arm{side}{dy}", [(px, BELT_Y + 1.0 + dy, COWL_Z - 0.8), (mx, BELT_Y + 1.6 + dy * 0.6, COWL_Z - 1.0)], 0.1,
                     m["dark"]))
        add(box(f"mirror{side}", (mx - 0.6, BELT_Y + 1.0, COWL_Z - 1.4), (mx + 0.6, BELT_Y + 4.6, COWL_Z - 0.9), m["dark"], 0.08))
        add(box(f"mirror_face{side}", (mx - 0.45, BELT_Y + 1.15, COWL_Z - 1.5), (mx + 0.45, BELT_Y + 4.45, COWL_Z - 1.4), m["chrome"], 0.0))
    # The windshield's empty frame (no glass), in two panes either side of a middle post, raked back from the cowl to the roof.
    for y, z in ((BELT_Y + 0.1, COWL_Z - 0.4), (ROOF_Y - 0.5, COWL_Z - 1.6)):
        add(tube(f"ws_rail{y}", [(-CAB_X + 0.4, y, z), (CAB_X - 0.4, y, z)], 0.25, m["paint"]))
    add(tube("ws_post", [(0, BELT_Y + 0.1, COWL_Z - 0.4), (0, ROOF_Y - 0.5, COWL_Z - 1.6)], 0.3, m["paint"]))
    add(tube("wiper", [(-3.0, BELT_Y + 0.4, COWL_Z - 0.5), (-6.5, BELT_Y + 2.6, COWL_Z - 0.75)], 0.07, m["dark"]))
    # The roof, its edges rounded, a visor over the windshield.
    add(hull("roof", [(x, y, z) for (x, y) in ((-CAB_X, ROOF_Y - 0.6), (CAB_X, ROOF_Y - 0.6), (-CAB_X + 1.0, ROOF_Y + 0.3),
                                               (CAB_X - 1.0, ROOF_Y + 0.3)) for z in (CAB_BACK - 0.2, COWL_Z - 1.4)], m["paint"], 0.35))
    add(hull("visor", [(x, y, z) for x in (-CAB_X + 0.4, CAB_X - 0.4) for (y, z) in ((ROOF_Y - 0.2, COWL_Z - 1.6), (ROOF_Y, COWL_Z - 1.6),
                                                                                    (ROOF_Y - 0.6, COWL_Z + 0.4), (ROOF_Y - 0.4, COWL_Z + 0.4))],
               m["salvage"], 0.05))
    for side in (-1, 1):
        add(cylinder(f"marker{side}", (side * 4.0, ROOF_Y + 0.4, COWL_Z - 2.0), 0.4, 0.5, m["amber"], axis="y", segments=10, bevel=0.08))
    # The back wall with its open window.
    zb = (CAB_BACK, CAB_BACK + 0.4)
    add(box("back_low", (-CAB_X + 0.4, CAB_FLOOR, zb[0]), (CAB_X - 0.4, 13.0, zb[1]), m["paint"], 0.06))
    add(box("back_top", (-CAB_X + 0.4, 17.0, zb[0]), (CAB_X - 0.4, ROOF_Y - 0.4, zb[1]), m["paint"], 0.06))
    for side in (-1, 1):
        a, b = sorted((side * 4.0, side * (CAB_X - 0.4)))
        add(box(f"back_side{side}", (a, 13.0, zb[0]), (b, 17.0, zb[1]), m["paint"], 0.06))
    plate(add, "back_patch", (2.0, 6.0, CAB_BACK - 0.15), (7.0, 10.5, CAB_BACK + 0.05), m["rust"], "z", out=-1)
    plate(add, "door_patch", (-CAB_X - 0.15, 5.0, 11.0), (-CAB_X + 0.05, 9.0, 15.5), m["salvage"], "x")

    # Inside: the dash, the gauges, a wheel before the driver nearly flat as a truck's, the gear stick, the bench of three.
    add(box("dash", (-CAB_X + 0.4, BELT_Y - 2.0, COWL_Z - 2.4), (CAB_X - 0.4, BELT_Y + 0.2, COWL_Z - 0.4), m["dark"], 0.2))
    dx = SEATS[0]
    for i, x in enumerate((dx - 0.9, dx + 0.9)):
        add(cylinder(f"gauge{i}", (x, BELT_Y - 0.6, COWL_Z - 2.45), 0.6, 0.15, m["chrome"], axis="z", segments=14, bevel=0.03))
    # The wheel where the driving pose holds it (MadBeepMod's driver's seat point).
    steering_wheel(add, (dx, CAB_FLOOR, SEAT_Z - 1.5), 2.2, 0.2, m["dark"], m["dark"], COWL_Z - 1.8, column_radius=0.25)
    add(tube("gear", [(-2.6, CAB_FLOOR, 12.5), (-2.8, CAB_FLOOR + 5.5, 11.6)], 0.15, m["dark"]))
    add(cylinder("knob", (-2.8, CAB_FLOOR + 5.8, 11.6), 0.4, 0.6, m["dark"], axis="y", segments=10, bevel=0.15))
    add(box("bench_base", (-CAB_X + 0.6, CAB_FLOOR, SEAT_Z - 2.0), (CAB_X - 0.6, SEAT_TOP - 1.2, SEAT_Z + 1.8), m["dark"], 0.1))
    for i, x in enumerate(SEATS):
        add(box(f"cushion{i}", (x - 2.9, SEAT_TOP - 1.2, SEAT_Z - 2.4), (x + 2.9, SEAT_TOP, SEAT_Z + 2.4), m["leather"], 0.35))
    add(hull("bench_back", [(x, y, z) for x in (-CAB_X + 0.6, CAB_X - 0.6) for (y, z) in ((SEAT_TOP - 0.3, SEAT_Z - 2.8),
                                                                                          (SEAT_TOP + 6.2, SEAT_Z - 3.4),
                                                                                          (SEAT_TOP - 0.3, SEAT_Z - 1.8),
                                                                                          (SEAT_TOP + 6.2, SEAT_Z - 2.4))],
               m["leather"], 0.35))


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
            p[i] = lo[i] + 0.35 if pick == 0 else hi[i] - 0.35
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.13, 0.12, mat, axis=axis, segments=8, bevel=0.0))


def rear(m, add):
    """The back of the frame: an underrun bar, the tail lamps on brackets, the hitch."""
    add(box("underrun", (-10.0, -2.6, TAIL_Z - 0.2), (10.0, -1.2, TAIL_Z + 0.6), m["steel"], 0.1))
    for side in (-1, 1):
        add(tube(f"underrun_arm{side}", [(side * RAIL_X, 0.4, TAIL_Z + 2.0), (side * RAIL_X, -1.6, TAIL_Z + 0.2)], 0.3, m["dark"]))
        add(tube(f"tail_arm{side}", [(side * (RAIL_X + 0.5), 1.6, TAIL_Z + 0.6), (side * 9.2, 1.6, TAIL_Z + 0.2)], 0.2, m["dark"]))
        add(box(f"tail{side}", (side * 9.2 - 0.9, 0.9, TAIL_Z - 0.3), (side * 9.2 + 0.9, 2.4, TAIL_Z + 0.4), m["tail"], 0.05))
    add(box("hitch", (-1.0, 0.0, TAIL_Z - 0.8), (1.0, 1.8, TAIL_Z + 0.4), m["dark"], 0.08))
    add(torus("pintle", (0, 0.9, TAIL_Z - 1.2), 0.7, 0.22, m["dark"], axis="y", segments=12))


# --- the attachments ----------------------------------------------------------------------------------------------------------------------

def bed_floor(m, add, mat):
    """The bearers across the rails and a floor on them (top at BED_TOP), every attachment's base. The floor stands a little inside the
    bed's outline, so the walls that come down over its edge do not lie in its faces."""
    for i in range(7):
        z = BED_FRONT - 1.6 - i * (BED_FRONT - BED_BACK - 3.0) / 6
        add(box(f"bearer{i}", (-BED_X + 0.4, RAIL_TOP, z - 0.5), (BED_X - 0.4, BED_TOP - 0.9, z + 0.5), m["dark"], 0.06))
    e = 0.08
    add(box("floor", (-BED_X + e, BED_TOP - 1.0 + e, BED_BACK + e), (BED_X - e, BED_TOP, BED_FRONT - e), mat, 0.08))


def build_cargo(m):
    """The covered bed: ribbed steel drop sides on stakes, a headboard and a tailgate, hoops and a canvas tarp lashed down over them standing
    a little over the cab's roof, its back flap rolled up halfway."""
    parts = []
    add = parts.append
    bed_floor(m, add, m["wood"])
    side_top, tarp_top = BED_TOP + 4.6, ROOF_Y + 1.6
    for side in (-1, 1):
        a, b = sorted((side * (BED_X - 0.35), side * BED_X))
        add(box(f"side{side}", (a, BED_TOP, BED_BACK + 0.4), (b, side_top, BED_FRONT - 0.4), m["paint"] if side < 0 else m["salvage"], 0.06))
        for y in (BED_TOP + 1.2, BED_TOP + 3.2):
            add(tube(f"rib{side}{y}", [(side * (BED_X + 0.05), y, BED_BACK + 0.6), (side * (BED_X + 0.05), y, BED_FRONT - 0.6)], 0.14,
                     m["steel"]))
        for i in range(6):
            z = BED_FRONT - 0.6 - i * (BED_FRONT - BED_BACK - 1.2) / 5
            add(box(f"stake{side}{i}", (side * (BED_X + 0.25) - 0.35, BED_TOP - 1.2, z - 0.4), (side * (BED_X + 0.25) + 0.35, side_top, z + 0.4),
                    m["steel"], 0.05))
        add(box(f"rave{side}", (side * BED_X - 0.4, side_top, BED_BACK), (side * BED_X + 0.4, side_top + 0.4, BED_FRONT - 0.06), m["steel"], 0.06))
    add(box("headboard", (-BED_X, BED_TOP, BED_FRONT - 0.4), (BED_X, side_top + 1.4, BED_FRONT), m["steel"], 0.06))
    add(box("tailgate", (-BED_X + 0.4, BED_TOP - 1.0, BED_BACK), (BED_X - 0.4, side_top, BED_BACK + 0.35), m["paint"], 0.06))
    for y in (BED_TOP + 1.2, BED_TOP + 3.2):
        add(tube(f"gate_rib{y}", [(-BED_X + 0.6, y, BED_BACK - 0.05), (BED_X - 0.6, y, BED_BACK - 0.05)], 0.14, m["steel"]))
    plate(add, "gate_patch", (3.0, BED_TOP + 0.4, BED_BACK - 0.2), (7.5, side_top - 0.4, BED_BACK + 0.05), m["rust"], "z")

    # The tarp: a hull from the sides' tops over the hoops, its top corners rounded, a little sag between the hoops (the hoops stand out).
    hoops = [BED_FRONT - 0.8 - i * (BED_FRONT - BED_BACK - 1.6) / 4 for i in range(5)]
    for i, (za, zb) in enumerate(zip(hoops, hoops[1:])):
        sag = 0.25
        pts = []
        for z, s in ((za, 0.0), (zb, 0.0), ((za + zb) / 2, sag)):
            low = side_top - 0.6
            pts += [(x, y - (s if y > side_top + 1 else 0), z) for (x, y) in ((-BED_X - 0.25 + s, low), (BED_X + 0.25 - s, low),
                                                                               (-BED_X - 0.25 + s, tarp_top - 2.2), (BED_X + 0.25 - s, tarp_top - 2.2),
                                                                               (-BED_X + 2.0, tarp_top - s), (BED_X - 2.0, tarp_top - s))]
        add(hull(f"tarp{i}", pts, m["tarp"], 0.3))
    for i, z in enumerate(hoops):
        add(tube(f"hoop{i}", [(-BED_X - 0.35, side_top + 0.05, z), (-BED_X - 0.35, tarp_top - 2.2, z), (-BED_X + 2.0, tarp_top + 0.1, z),
                              (BED_X - 2.0, tarp_top + 0.1, z), (BED_X + 0.35, tarp_top - 2.2, z), (BED_X + 0.35, side_top + 0.05, z)],
                     0.2, m["tarp_dark"]))
    # The flap over the back, rolled up to halfway, the opening below it dark; the front closed.
    flap_y = side_top + 3.6
    add(box("front_cover", (-BED_X - 0.1, side_top - 0.4, BED_FRONT - 0.6), (BED_X + 0.1, tarp_top - 0.4, BED_FRONT - 0.3), m["tarp"], 0.2))
    add(box("back_cover", (-BED_X, flap_y, BED_BACK + 0.7), (BED_X, tarp_top - 0.4, BED_BACK + 0.9), m["tarp"], 0.2))
    add(cylinder("roll", (0, flap_y, BED_BACK + 0.6), 0.8, 2 * BED_X - 0.4, m["tarp_dark"], axis="x", segments=14, bevel=0.2))
    add(box("hold", (-BED_X + 0.5, side_top, BED_BACK + 1.0), (BED_X - 0.5, flap_y, BED_BACK + 1.2), m["dark"], 0.0))
    # Lashings down the sides to the stakes' feet.
    for side in (-1, 1):
        for i, z in enumerate(hoops[1:-1]):
            add(tube(f"lash{side}{i}", [(side * (BED_X + 0.45), side_top + 1.0, z - 1.5), (side * (BED_X + 0.5), BED_TOP - 0.8, z - 1.6)], 0.08,
                     m["rope"]))
    return parts


def bus_seat(add, name, x, z, m):
    """A forward-facing seat: a tube frame on the floor, its cushion's middle at (x, z) and top 4.5 over the floor, a thin back leaning
    behind it."""
    top = BED_TOP + 4.5
    for dx in (-1.9, 1.9):
        add(tube(f"{name}_leg{dx}", [(x + dx, BED_TOP, z - 0.2), (x + dx, top - 0.98, z + 0.6), (x + dx, top - 0.98, z - 1.8),
                                     (x + dx, BED_TOP, z - 1.8)], 0.15, m["dark"]))
    add(box(f"{name}_cushion", (x - 2.4, top - 0.9, z - 2.2), (x + 2.4, top, z + 2.2), m["leather"], 0.3))
    back = [(x + dx, y, zz) for dx in (-2.4, 2.4) for (y, zz) in ((top - 0.2, z - 2.2), (top + 5.6, z - 2.9), (top - 0.2, z - 1.8),
                                                                  (top + 5.6, z - 2.5))]
    add(hull(f"{name}_back", back, m["leather"], 0.25))
    add(tube(f"{name}_grip", [(x - 2.0, top + 5.7, z - 2.7), (x + 2.0, top + 5.7, z - 2.7)], 0.12, m["chrome"]))


def build_bus(m):
    """The passenger box: a steel frame of posts round open windows (no glass) on the floor, scrap panels below and above them, a rounded
    roof; inside, a forward-facing seat either side of a wide aisle in each of five rows, a grab rail down the roof; a doorway in the back with
    a step under it."""
    parts = []
    add = parts.append
    bed_floor(m, add, m["plate"])
    sill, head, roof = BED_TOP + 6.0, BED_TOP + 13.0, BED_TOP + 16.0
    posts = [BED_FRONT - 0.4] + [z - 3.5 for z in BUS_ROWS] + [BED_BACK + 0.4]
    panels = (m["paint"], m["salvage"], m["paint"], m["patch"], m["paint"], m["rust"])
    for side in (-1, 1):
        a, b = sorted((side * (BED_X - 0.35), side * BED_X))
        for i, (za, zb) in enumerate(zip(posts, posts[1:])):
            add(box(f"panel{side}{i}", (a, BED_TOP - 1.0, zb), (b, sill, za), panels[(i + (side > 0) * 2) % len(panels)], 0.05))
        add(box(f"header{side}", (a, head, BED_BACK + 0.4), (b, roof, BED_FRONT - 0.4), m["paint"], 0.05))
        for i, z in enumerate(posts):
            add(box(f"post{side}{i}", (side * BED_X - 0.45, BED_TOP - 1.06, z - 0.45), (side * BED_X + 0.45, roof - 0.06, z + 0.45), m["steel"], 0.06))
        for y in (sill, head):
            add(tube(f"frame{side}{y}", [(side * (BED_X + 0.1), y, BED_BACK + 0.2), (side * (BED_X + 0.1), y, BED_FRONT - 0.2)], 0.2, m["steel"]))
        # A guard bar across each window.
        add(tube(f"guard{side}", [(side * (BED_X + 0.35), (sill + head) / 2, BED_BACK + 0.6), (side * (BED_X + 0.35), (sill + head) / 2,
                                                                                               BED_FRONT - 0.6)], 0.12, m["dark"]))
    plate(add, "side_patch", (-BED_X - 0.15, BED_TOP + 0.6, -24.0), (-BED_X + 0.05, sill - 0.6, -17.5), m["rust"], "x")
    add(box("front_wall", (-BED_X, BED_TOP - 1.0, BED_FRONT - 0.4), (BED_X, roof, BED_FRONT), m["salvage"], 0.05))
    for side in (-1, 1):
        a, b = sorted((side * 1.0, side * 5.0))
        add(box(f"front_slot{side}", (a, sill + 1.0, BED_FRONT - 0.05), (b, sill + 3.0, BED_FRONT + 0.05), m["dark"], 0.0))
    # The back wall either side of the doorway, the lintel over it, a step under it.
    door = 3.2
    for side in (-1, 1):
        a, b = sorted((side * door, side * BED_X))
        add(box(f"back_wall{side}", (a, BED_TOP - 1.0, BED_BACK), (b, roof, BED_BACK + 0.4), m["paint"] if side < 0 else m["patch"], 0.05))
        add(box(f"jamb{side}", (side * door - 0.4, BED_TOP, BED_BACK - 0.2), (side * door + 0.4, roof - 0.06, BED_BACK + 0.5), m["steel"], 0.05))
    add(box("lintel", (-door, head + 0.8, BED_BACK), (door, roof, BED_BACK + 0.4), m["paint"], 0.05))
    for i, y in enumerate((BED_TOP - 3.5, BED_TOP - 6.5)):
        add(box(f"rung{i}", (-door + 0.4, y - 0.3, BED_BACK - 1.6), (door - 0.4, y, BED_BACK - 0.4), m["plate"], 0.04))
    for side in (-1, 1):
        add(tube(f"ladder{side}", [(side * (door - 0.2), BED_TOP - 1.0, BED_BACK), (side * (door - 0.2), BED_TOP - 6.8, BED_BACK - 1.6)], 0.2,
                 m["dark"]))
    # The roof, rounded at its edges, a vent on it; the grab rail down the aisle.
    add(hull("roof", [(x, y, z) for (x, y) in ((-BED_X - 0.3, roof), (BED_X + 0.3, roof), (-BED_X + 1.4, roof + 1.2), (BED_X - 1.4, roof + 1.2))
                      for z in (BED_BACK - 0.3, BED_FRONT + 0.3)], m["paint"], 0.4))
    add(box("vent", (-2.0, roof + 1.0, -16.0), (2.0, roof + 1.8, -12.0), m["steel"], 0.1))
    add(tube("rail", [(0, roof - 1.4, BED_FRONT - 1.0), (0, roof - 1.4, BED_BACK + 1.0)], 0.14, m["chrome"]))
    for z in (BED_FRONT - 1.0, -18.0, BED_BACK + 1.0):
        add(tube(f"rail_hanger{z}", [(0, roof - 1.4, z), (0, roof - 0.2, z)], 0.1, m["dark"]))
    for row, z in enumerate(BUS_ROWS):
        for i, x in enumerate((-BUS_X, BUS_X)):
            bus_seat(add, f"seat{row}{i}", x, z, m)
    return parts


def build_turrets(m):
    """The fortified platform: three tiers stepping up toward the back, each a turret pedestal behind its gunner's stool; armour plates
    round it all to the front gunner's waist, a taller shield behind the cab, firing slits, a ladder at the back."""
    parts = []
    add = parts.append
    bed_floor(m, add, m["plate"])
    wall = BED_TOP + 8.0
    for i, (y, z0, z1) in enumerate(TIERS):
        if i:
            add(box(f"tier{i}", (-BED_X + 0.35, BED_TOP, max(z1, BED_BACK + 0.2)), (BED_X - 0.35, y, z0), m["plate"], 0.08))
            add(box(f"riser{i}", (-BED_X + 0.4, BED_TOP - 0.05, z0 - 0.3), (BED_X - 0.4, y + 0.2, z0 + 0.06), m["steel"], 0.05))
    for i, ((y, _, _), gz) in enumerate(zip(TIERS, GUNNER_ZS)):
        feet_z = gz - 1.5
        tz, ty = feet_z - TURRET_BEHIND, y + TURRET_UP
        add(box(f"plinth{i}", (-2.6, y, tz - 2.4), (2.6, y + 0.8, tz + 2.4), m["steel"], 0.1))
        for sx in (-1, 1):
            for sz in (-1, 1):
                add(tube(f"leg{i}{sx}{sz}", [(sx * 2.1, y + 0.8, tz + sz * 1.8), (sx * 1.0, ty - 0.6, tz + sz * 0.8)], 0.28, m["dark"]))
        add(cylinder(f"column{i}", (0, (y + ty) / 2, tz), 0.9, ty - y - 1.0, m["dark"], axis="y", segments=14, bevel=0.1))
        add(cylinder(f"ring{i}", (0, ty - 0.35, tz), 2.0, 0.7, m["steel"], axis="y", segments=20, bevel=0.15))
        stool_top = y + 4.5
        add(box(f"stool{i}", (-1.7, stool_top - 0.8, gz - 1.7), (1.7, stool_top, gz + 1.7), m["leather"], 0.3))
        add(tube(f"stool_post{i}", [(0, y + 0.1, gz), (0, stool_top - 0.8, gz)], 0.4, m["dark"]))
        add(cylinder(f"stool_foot{i}", (0, y + 0.15, gz), 1.3, 0.3, m["dark"], axis="y", segments=12, bevel=0.05))
    # The armour: scrap plates of every kind round the sides and back, a taller shield behind the cab, angle iron along the tops.
    plates = (m["armour"], m["rust"], m["armour"], m["patch"], m["armour"], m["salvage"])
    edges = [BED_FRONT - 0.4 - i * (BED_FRONT - BED_BACK - 0.8) / 6 for i in range(7)]
    for side in (-1, 1):
        for i, (za, zb) in enumerate(zip(edges, edges[1:])):
            top = wall + (0.6 if i % 2 else 0.0)
            # The plates overlap: every other one lies over its neighbours.
            lap = 0.06 * (i % 2)
            a, b = sorted((side * (BED_X - 0.45 + lap), side * (BED_X + lap)))
            add(box(f"armour{side}{i}", (a, BED_TOP - 1.0 - lap, zb - 0.15), (b, top, za + 0.15), plates[(i + (side > 0) * 3) % len(plates)], 0.06))
            sx = side * (BED_X + 0.02 + lap)
            add(box(f"slit{side}{i}", (min(sx, sx + side * 0.1), wall - 3.0, (za + zb) / 2 - 1.2), (max(sx, sx + side * 0.1), wall - 2.3,
                                                                                                   (za + zb) / 2 + 1.2), m["dark"], 0.0))
        add(box(f"angle{side}", (side * BED_X - 0.5, wall, BED_BACK), (side * BED_X + 0.5, wall + 0.35, BED_FRONT - 0.06), m["dark"], 0.05))
    add(box("shield", (-BED_X - 0.06, BED_TOP - 1.06, BED_FRONT - 0.5), (BED_X + 0.06, ROOF_Y - 1.0, BED_FRONT), m["armour"], 0.08))
    for side in (-1, 1):
        a, b = sorted((side * 2.0, side * 6.5))
        add(box(f"shield_slit{side}", (a, ROOF_Y - 4.2, BED_FRONT - 0.05), (b, ROOF_Y - 3.4, BED_FRONT + 0.05), m["dark"], 0.0))
    plate(add, "shield_patch", (-8.0, BED_TOP + 2.0, BED_FRONT - 0.65), (-3.0, BED_TOP + 6.5, BED_FRONT - 0.45), m["rust"], "z", out=-1)
    back_top = TIERS[-1][0] + 3.0
    add(box("back_plate", (-BED_X, BED_TOP - 1.06, BED_BACK), (BED_X, back_top, BED_BACK + 0.45), m["armour"], 0.06))
    plate(add, "back_patch", (2.0, BED_TOP, BED_BACK - 0.2), (7.0, back_top - 1.5, BED_BACK + 0.05), m["patch"], "z")
    # A ladder up the back to the top tier.
    for side in (-1, 1):
        add(tube(f"ladder{side}", [(side * 2.0, back_top, BED_BACK - 0.4), (side * 2.0, BED_TOP - 7.0, BED_BACK - 1.6)], 0.2, m["dark"]))
    for i in range(5):
        t = (i + 0.5) / 5
        y = back_top + (BED_TOP - 7.0 - back_top) * t
        add(tube(f"rung{i}", [(-2.0, y, BED_BACK - 0.4 - 1.2 * t), (2.0, y, BED_BACK - 0.4 - 1.2 * t)], 0.14, m["steel"]))
    return parts


def oval(name, centre, a, b, depth, mat, segments=32, bevel=0.2):
    """An elliptical cylinder along game z: a across, b up (half widths)."""
    ob = cylinder(name, centre, b, depth, mat, axis="z", segments=segments, bevel=bevel)
    ob.scale = (a / b, 1.0, 1.0)
    return ob


def build_tanker(m):
    """The fuel tank: a long painted vessel of oval section, nearly as wide as the cab, lying along the bed on three saddles, held in a cage
    of welded scrap tube with straps over it; a manhole with its lid and a catwalk on top, a ladder at the back, the outlet's valve and a hose
    coiled on a reel under the tail."""
    parts = []
    add = parts.append
    bed_floor(m, add, m["plate"])
    # The vessel's half width and half height, its middle's height; it fills the bed from just behind the cab to the tail.
    a, b = 8.8, 5.8
    cy = BED_TOP + 0.9 + b
    z0, z1 = BED_BACK + 1.2, BED_FRONT - 1.4
    top = cy + b

    def on(t, grow=0.0):
        """The point of the vessel's section at angle t (0 at the bottom, up the right side positive), grown outward by grow."""
        return (math.sin(t) * (a + grow), cy - math.cos(t) * (b + grow))

    add(oval("drum", (0, cy, (z0 + z1) / 2), a, b, z1 - z0, m["paint"], segments=40, bevel=0.6))
    for i, z in enumerate((z0 - 0.06, z1 + 0.06)):
        add(oval(f"end{i}", (0, cy, z), a - 1.2, b - 1.0, 0.3, m["salvage"], segments=32, bevel=0.08))
    # Scrap patches welded over the shell: curved plates following its side (their chord's fill lies inside the vessel).
    for name, mat, t0, t1, za, zb in (("patch", m["rust"], 1.25, 1.85, -27.0, -20.0), ("patch2", m["patch"], -1.95, -1.35, -10.0, -4.5),
                                      ("patch3", m["salvage"], 2.3, 2.75, -33.0, -29.0)):
        steps = [t0 + (t1 - t0) * k / 4 for k in range(5)]
        add(hull(name, [(*on(t, g), z) for t in steps for g in (0.08, -0.3) for z in (za, zb)], mat, 0.04))
        for k, t in enumerate((t0 + 0.05, t1 - 0.05)):
            x, y = on(t, 0.1)
            for j, z in enumerate((za + 0.4, zb - 0.4)):
                add(cylinder(f"{name}_rivet{k}{j}", (x, y, z), 0.13, 0.12, mat, axis="x", segments=8, bevel=0.0))
    saddles = (z0 + 3.5, (z0 + z1) / 2, z1 - 3.5)
    for i, z in enumerate(saddles):
        # A saddle cut to the vessel's curve, and a strap over the top bolted down to it either side.
        low = [(x, BED_TOP - 0.05, zz) for x in (-a + 0.6, a - 0.6) for zz in (z - 0.8, z + 0.8)]
        cradle = [(*on(t, -0.25), zz) for t in (-1.1, -0.55, 0.0, 0.55, 1.1) for zz in (z - 0.8, z + 0.8)]
        add(hull(f"saddle{i}", low + cradle, m["dark"], 0.05))
        strap = [(*on(t, 0.14), z) for t in [1.1 + k * (2 * math.pi - 2.2) / 16 for k in range(17)]]
        add(tube(f"strap{i}", strap, 0.16, m["steel"], sides=4))
    # The cage: posts at the bed's corners and between, rails along the sides at the vessel's middle and over it.
    posts = (BED_FRONT - 0.8, -12.6, -25.6, BED_BACK + 0.6)
    rail_y, rail_x = top + 1.0, 4.6
    for side in (-1, 1):
        x = side * (BED_X - 0.6)
        for i, z in enumerate(posts):
            add(tube(f"post{side}{i}", [(x, BED_TOP - 0.1, z), (x, cy + 1.5, z), (side * rail_x, rail_y, z)], 0.28,
                     m["salvage" if i % 2 else "steel"], sides=6))
        add(tube(f"rail{side}", [(x, cy, posts[0]), (x, cy, posts[-1])], 0.24, m["steel"], sides=6))
        add(tube(f"top_rail{side}", [(side * rail_x, rail_y, posts[0]), (side * rail_x, rail_y, posts[-1])], 0.22, m["dark"], sides=6))
    # The catwalk over the vessel and the manhole through it.
    add(box("catwalk", (-2.0, top + 0.15, BED_BACK + 2.0), (2.0, top + 0.4, -14.0), m["plate"], 0.04))
    for i, z in enumerate((BED_BACK + 2.6, -25.0, -14.6)):
        add(box(f"catwalk_foot{i}", (-1.6, top - 0.4, z - 0.3), (1.6, top + 0.16, z + 0.3), m["dark"], 0.03))
    add(cylinder("manhole", (0, top - 0.1, -8.0), 2.0, 1.2, m["steel"], axis="y", segments=18, bevel=0.1))
    add(cylinder("lid", (0, top + 0.6, -8.0), 2.25, 0.3, m["dark"], axis="y", segments=18, bevel=0.08))
    add(box("lid_handle", (-1.2, top + 0.75, -8.25), (1.2, top + 1.05, -7.75), m["steel"], 0.04))
    add(cylinder("vent", (2.4, top - 0.1, -3.5), 0.3, 1.4, m["dark"], axis="y", segments=8, bevel=0.03))
    # The ladder up the back, the outlet low on the back end with its valve, the hose reel under the tail.
    foot = BED_TOP - 6.0
    for side in (-1, 1):
        add(tube(f"ladder{side}", [(side * 1.2 + 4.5, top + 0.3, BED_BACK + 0.4), (side * 1.2 + 4.5, foot, BED_BACK - 1.0)], 0.18, m["dark"]))
    for i in range(8):
        t = (i + 0.5) / 8
        y = top + 0.3 + (foot - top - 0.3) * t
        add(tube(f"rung{i}", [(3.3, y, BED_BACK + 0.4 - 1.4 * t), (5.7, y, BED_BACK + 0.4 - 1.4 * t)], 0.12, m["steel"]))
    low = cy - b + 1.4
    add(tube("outlet", [(-2.0, low, z0 - 0.1), (-2.0, low, BED_BACK - 0.8), (-2.0, BED_TOP - 2.0, BED_BACK - 1.0)], 0.35, m["dark"]))
    add(cylinder("valve", (-2.0, low, BED_BACK - 0.3), 0.6, 0.6, m["patch"], axis="z", segments=10, bevel=0.06))
    add(torus("valve_wheel", (-2.0, low + 1.0, BED_BACK - 0.3), 0.6, 0.1, m["chrome"], axis="y", segments=12))
    add(cylinder("reel", (-2.0, BED_TOP - 3.4, BED_BACK + 1.6), 1.5, 4.2, m["dark"], axis="x", segments=16, bevel=0.1))
    add(cylinder("hose", (-2.0, BED_TOP - 3.4, BED_BACK + 1.6), 1.2, 3.6, m["rubber"], axis="x", segments=16, bevel=0.2))
    add(cylinder("nozzle", (0.4, BED_TOP - 3.4, BED_BACK - 0.05), 0.25, 1.6, m["chrome"], axis="z", segments=8, bevel=0.03))
    return parts


def build_engine(m):
    """What shows of a bigger engine (a V8 or a V10, petrol or diesel): an exhaust stack up the cab's back corner in a perforated heat
    shield, its tip cut on a slant, and an oil-bath air cleaner on the bonnet's right side piped into it."""
    parts = []
    add = parts.append
    x, z = STACK_X, STACK_Z
    add(tube("stack_feed", [(5.8, -1.4, 4.0), (x, -1.0, 2.6), (x, 1.0, z)], 0.4, m["dark"]))
    add(tube("stack", [(x, 1.0, z), (x, STACK_TOP - 0.6, z), (x, STACK_TOP, z - 0.5)], 0.45, m["rust"], sides=12))
    add(cylinder("stack_shield", (x, 11.5, z), 0.75, 9.0, m["steel"], axis="y", segments=14, bevel=0.1))
    for y in (7.4, 15.6):
        add(torus(f"stack_clamp{y}", (x, y, z), 0.78, 0.1, m["dark"], axis="y", segments=14))
        add(box(f"stack_bracket{y}", (x - 0.3, y - 0.2, z), (x + 0.3, y + 0.2, CAB_BACK + 0.1), m["dark"], 0.03))
    ax, ay, az = BONNET_X + 1.5, 8.2, 22.0
    add(cylinder("cleaner", (ax, ay, az), 1.3, 2.6, m["patch"], axis="y", segments=18, bevel=0.2))
    add(cylinder("cleaner_lid", (ax, ay + 1.5, az), 1.45, 0.4, m["steel"], axis="y", segments=18, bevel=0.1))
    add(cylinder("cleaner_cap", (ax, ay + 1.9, az), 0.4, 0.5, m["chrome"], axis="y", segments=10, bevel=0.08))
    add(tube("cleaner_pipe", [(ax, ay - 0.6, az), (BONNET_X + 0.6, ay - 1.0, az), (BONNET_X - 0.2, ay - 1.0, az)], 0.4, m["dark"]))
    add(box("cleaner_bracket", (BONNET_X, ay - 1.6, az - 0.4), (ax, ay - 1.3, az + 0.4), m["dark"], 0.04))
    return parts


def build_axles(m, lifted):
    """The suspension: a differential at each axle at the wheels' rest height (LIFT lower when lifted; the game draws the drive axles from
    their middles to the wheels), the driveshafts from a transfer box, a leaf spring pack under each rail at each axle with its hangers, and a
    shock by each wheel. The lifted one adds blocks between the springs and the rails and a second, longer shock by each wheel."""
    parts = []
    add = parts.append
    y = -3.0 - (LIFT if lifted else 0.0)
    for z in (FRONT_Z, REAR_Z):
        add(cylinder(f"diff{z}", (0.0, y, z), 1.6, 1.8, m["dark"], axis="z", segments=16, bevel=0.2))
        add(cylinder(f"housing{z}", (0.0, y, z), 0.9, 2 * RAIL_X + 1.8, m["dark"], axis="x", segments=12, bevel=0.1))
        for side in (-1, 1):
            for k, (half, dy) in enumerate(((4.6, -0.5), (3.6, -0.9), (2.4, -1.3))):
                add(box(f"leaf{side}{z}{k}", (side * RAIL_X - 0.45, y + dy - 0.4, z - half), (side * RAIL_X + 0.45, y + dy, z + half),
                        m["steel"], 0.05))
            for end in (-1, 1):
                add(tube(f"hanger{side}{z}{end}", [(side * RAIL_X, y - 0.7, z + end * 4.4), (side * RAIL_X, 0.2, z + end * 4.8)], 0.2, m["dark"]))
            if lifted:
                add(box(f"block{side}{z}", (side * RAIL_X - 0.55, y - 0.5, z - 1.2), (side * RAIL_X + 0.55, 0.0, z + 1.2), m["patch"], 0.05))
            shocks = ((1.4, 0.32), (-1.4, 0.32)) if lifted else ((1.4, 0.3),)
            for dz, r in shocks:
                # The rear ones stand inboard of the rails: the twin wheels fill the space outside them.
                tx, bx = (RAIL_X + 1.0, RAIL_X + 2.2) if z == FRONT_Z else (RAIL_X - 1.0, RAIL_X - 1.5)
                top, bottom = (side * tx, 2.4, z + dz), (side * bx, y, z + dz * 0.6)
                add(tube(f"shock{side}{z}{dz}", [top, bottom], r, m["dark"]))
                add(tube(f"shock_body{side}{z}{dz}", [top, ((top[0] + bottom[0]) / 2, (top[1] + y) / 2 + 0.3, z + dz * 0.8)], r + 0.2,
                         m["patch"] if lifted else m["steel"]))
    tz = 4.0
    add(box("transfer", (-1.4, y + 0.2, tz - 1.6), (1.4, 1.0, tz + 1.6), m["dark"], 0.15))
    add(tube("shaft_front", [(0, y + 0.8, tz + 1.6), (0, y, FRONT_Z - 1.0)], 0.4, m["dark"]))
    add(tube("shaft_rear", [(0, y + 0.8, tz - 1.6), (0, y, REAR_Z + 1.0)], 0.45, m["dark"]))
    add(tube("shaft_in", [(0, 1.5, 22.0), (0, y + 1.2, tz + 1.4)], 0.45, m["dark"]))
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------

def windshield_at(y):
    """The windshield's plane (its middle post's line): the z at height y."""
    (y0, z0), (y1, z1) = (BELT_Y + 0.1, COWL_Z - 0.4), (ROOF_Y - 0.5, COWL_Z - 1.6)
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def build_armour(m, tier):
    """The armour of tier (armourkit), on the cab and the front only (the frame behind takes bodies with walls of their own): the scrap
    plates are a guard of odd bars standing on the bumper before the grille, sheets on stand-offs over the doors and the windshield's lower
    half, one along the bonnet's left side; the armour plates guard the grille with louvres and cover the doors and the quarters, the whole
    windshield (a slit in each pane), both of the bonnet's sides under the engines' cleaner, and its top either side of the
    hinge."""
    parts = []
    add = parts.append
    # The grille's guard on the bumper, as wide as the surround; two stays back to the surround's top.
    gz = NOSE_Z - 0.8
    ak.grille(add, m, tier, "grille", ak.rect("z", gz, (-BONNET_X, 1.1), (BONNET_X, BONNET_Y - 1.5)), "+z", 6)
    for side in (-1, 1):
        x = side * BONNET_X * 0.64
        add(tube(f"grille_stay{side}", [(x, BONNET_Y - 2.0, gz + 0.2), (x, BONNET_Y - 2.0, GRILLE_Z)], 0.15, m["weld" if tier == "scrap" else "bolt"]))
    # The doors (and with the plates the quarters) on stand-offs clear of the hinges, the handles and the patch.
    for side in (-1, 1):
        x, out = side * CAB_X, "+x" if side > 0 else "-x"
        back = 7.0 if tier == "scrap" else CAB_BACK + 0.6
        ak.panel(add, m, tier, f"door{side}", ak.rect("x", x, (CAB_FLOOR - 0.4, back), (BELT_Y - 0.6, COWL_Z - 1.3)), out, gap=0.42,
                 brackets=[(x, y, z) for y in (CAB_FLOOR + 0.4, BELT_Y - 1.8) for z in (back + 0.8, COWL_Z - 2.1)])
    # The windshield off its frame on brackets: its lower half in scrap; else whole, a slit in each pane.
    lo, hi = BELT_Y + 0.1, (BELT_Y + 3.8 if tier == "scrap" else ROOF_Y - 0.7)
    normal = (0, 1.2, ROOF_Y - 0.6 - BELT_Y)
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.05, side * (CAB_X - 0.7)))
        outline = [(xx, y, windshield_at(y)) for (xx, y) in ((x0, lo), (x1, lo), (x1, hi), (x0, hi))]
        # On the bottom rail and the post; with the whole windshield on the top rail too.
        spots = [(0.35, lo + 0.1), (CAB_X - 1.5, lo + 0.1), (0.35, hi - 0.1)] + ([(CAB_X - 1.5, hi)] if tier != "scrap" else [])
        brackets = [(side * xx, y, windshield_at(y)) for xx, y in spots]
        slit = None if tier == "scrap" else ((side * 4.8, 15.2, windshield_at(15.2)), 4.0)
        ak.panel(add, m, tier, f"windshield{side}", outline, normal, gap=0.45, brackets=brackets, slit=slit)
    # The bonnet's sides, over the louvres, under the cleaner's pipe, behind the lamps' arms.
    for side in (-1, 1) if tier != "scrap" else (-1,):
        x = side * (BONNET_X + 0.15)
        ak.panel(add, m, tier, f"bonnet_side{side}", ak.rect("x", x, (2.6, COWL_Z + 1.0), (6.0, GRILLE_Z - 2.8)), "+x" if side > 0 else "-x")
    if tier == "scrap":
        return parts
    # The bonnet's top either side of the hinge, behind the filler caps, along its fall to the grille.
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.45, side * (BONNET_X - 1.5)))
        z0, z1 = COWL_Z + 3.0, GRILLE_Z - 0.8
        y0, y1 = (BONNET_Y + (BONNET_Y - 0.5 - BONNET_Y) * (z - COWL_Z) / (GRILLE_Z - COWL_Z) for z in (z0, z1))
        outline = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
        ak.panel(add, m, tier, f"bonnet_top{side}", outline, "+y", gap=0.1)
    return parts


# --- the wheels ---------------------------------------------------------------------------------------------------------------------------

def build_wheel(m, width=WHEEL_WIDTH, dx=0.0, tag="", faces=(-1, 1)):
    """One wheel centred on the origin (dx along its axle from it), its axle along x: a truck's tyre with ribs round it; a dished steel disc
    painted red long ago, a ring of holes in it, a hub with its studs, on each of its faces."""
    parts = [cylinder(f"tyre{tag}", (dx, 0, 0), WHEEL_RADIUS - 0.05, width, m["rubber"], axis="x", segments=36, bevel=0.7)]
    for x in (-0.22 * width, 0.22 * width):
        parts.append(torus(f"groove{tag}{x}", (dx + x, 0, 0), WHEEL_RADIUS - 0.02, 0.14, m["dark"], axis="x", segments=36))
    for side in faces:
        x = dx + side * (width / 2 - 0.15)
        parts.append(torus(f"rim{tag}{side}", (x, 0, 0), 3.0, 0.3, m["patch"], axis="x", segments=28))
        parts.append(cylinder(f"disc{tag}{side}", (dx + side * (width / 2 - 0.5), 0, 0), 2.9, 0.4, m["patch"], axis="x", segments=28, bevel=0.1))
        parts.append(cylinder(f"hub{tag}{side}", (x, 0, 0), 1.2, 0.9, m["dark"], axis="x", segments=14, bevel=0.15))
        for i in range(6):
            a = 2 * math.pi * i / 6
            parts.append(cylinder(f"hole{tag}{side}{i}", (dx + side * (width / 2 - 0.3), math.cos(a) * 2.0, math.sin(a) * 2.0), 0.5, 0.12,
                                  m["dark"], axis="x", segments=10, bevel=0.0))
            b = a + math.pi / 6
            parts.append(cylinder(f"stud{tag}{side}{i}", (dx + side * (width / 2 + 0.2), math.cos(b) * 0.9, math.sin(b) * 0.9), 0.17, 0.4,
                                  m["chrome"], axis="x", segments=6, bevel=0.0))
    return parts


def build_twin(m):
    """A rear pair on one hub, centred on the origin: two narrower tyres side by side, each showing its disc on its outer face, and the
    axle's end between them."""
    off = (TWIN_WIDTH + TWIN_GAP) / 2
    parts = build_wheel(m, TWIN_WIDTH, -off, "a", faces=(-1,)) + build_wheel(m, TWIN_WIDTH, off, "b", faces=(1,))
    parts.append(cylinder("spacer", (0, 0, 0), 2.2, TWIN_GAP + 1.4, m["dark"], axis="x", segments=20, bevel=0.1))
    return parts


# --- output -------------------------------------------------------------------------------------------------------------------------------

def grime(p):
    """The dirt on the Mule (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.7 + 0.3 * max(0.0, min(1.0, (p[1] + 7) / 14))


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


VIEWS = (((70, 30, 85), ""), ((-74, 34, -80), "-rear"), ((-100, 10, 0), "-side"))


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
    bpy.ops.mesh.primitive_plane_add(size=900, location=B((0, -3.0 - WHEEL_RADIUS, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    scene.camera = cam


def render(path, views):
    scene = bpy.context.scene
    cam = scene.camera
    for eye, suffix in views:
        cam.location = B(eye)
        cam.rotation_euler = (B((0, 4, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def place(ob, at):
    """A linked copy of ob at game point at."""
    copy = ob.copy()
    copy.data = ob.data
    copy.location = B(at)
    bpy.context.collection.objects.link(copy)
    return copy


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepMule"
    m = {
        # A faded sky blue over the scrap, as the old trucks of the north wear it.
        "paint": tiled_material("Paint", "Severe_C_01.dds", 12, rough=0.55, tint=(0.62, 0.86, 1.0)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.62, 0.6, 0.56)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.75, 0.72, 0.7)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.6, 0.42, 0.36)),
        "armour": tiled_material("Armour", "Corrosion_C_12.dds", 14, "Corrosion_C_12_n.dds", rough=0.7, metal=0.5, tint=(0.5, 0.5, 0.48)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "chrome": tiled_material("Chrome", "basicGate.dds", 8, "basicGate_n.dds", rough=0.3, metal=0.8, tint=(1.0, 1.0, 1.0)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.38, 0.38, 0.38)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "wood": tiled_material("Wood", "wood.png", 8, own=True, rough=0.8),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.9),
        "tarp": tiled_material("Tarp", "hide.png", 18, own=True, rough=0.9, tint=(0.82, 0.84, 0.78)),
        "tarp_dark": tiled_material("TarpDark", "hide.png", 10, own=True, rough=0.9, tint=(0.55, 0.56, 0.52)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.6, 0.6, 0.6)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.5, 0.58, 0.66)),
        "amber": tiled_material("Amber", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.62, 0.15)),
        "tail": tiled_material("Tail", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.25, 0.18)),
    }
    m.update(ak.materials())
    body = join("body", build_body(m))
    bake_vertex_ao(body)
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_mule_body.mesh"), grime)
    # Not exported: the game draws build_tyres.py's tyres; these are the picture's and the preview's.
    wheel, twin = join("wheel", build_wheel(m)), join("wheel_twin", build_twin(m))
    for ob in (wheel, twin):
        bake_vertex_ao(ob)
    extras = {}
    for name, build in (("madbeep_mule_axles", lambda m: build_axles(m, False)), ("madbeep_mule_axles_lifted", lambda m: build_axles(m, True)),
                        ("madbeep_mule_cargo", build_cargo), ("madbeep_mule_bus", build_bus), ("madbeep_mule_turrets", build_turrets),
                        ("madbeep_mule_tanker", build_tanker),
                        ("madbeep_mule_engine_v8", build_engine),
                        ("madbeep_mule_armour_scrap", lambda m: build_armour(m, "scrap")),
                        ("madbeep_mule_armour_plates", lambda m: build_armour(m, "plates"))):
        extra = join(name, build(m))
        bake_vertex_ao(extra)
        used += export_tiled(extra, prefix, os.path.join(OUT_DIR, name + ".mesh"), grime)
        extras[name] = extra
    # The tank lying loose: the same mesh, the middle of its underside at the origin.
    item = extras["madbeep_mule_tanker"].copy()
    item.data = item.data.copy()
    bpy.context.collection.objects.link(item)
    co = [v.co for v in item.data.vertices]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    item.data.transform(Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    used += export_tiled(item, prefix, os.path.join(OUT_DIR, "madbeep_mule_tanker_item.mesh"), grime)
    item.hide_render = True
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_mule.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([body, extras["madbeep_mule_axles"]], PICTURE,
                [place(wheel, (x, -3.0, FRONT_Z)) for x in (-WHEEL_X, WHEEL_X)]
                + [place(twin, (x, -3.0, REAR_Z)) for x in (-REAR_X, REAR_X)],
                beneath=[suspension_frame([(FRONT_Z, WHEEL_X - WHEEL_WIDTH / 2, -3.0), (REAR_Z, REAR_X - TWIN_WIDTH - TWIN_GAP / 2, -3.0)])])

    if PREVIEW:
        # One preview per attachment (none, cargo, passengers, turrets, tank), the bare one lifted with a V8, and one per armour tier (the scrap
        # plates with the covered bed, the armour plates with the turrets and a V8).
        show_tints(m)
        render_setup()
        for label, shown, lifted in (("", None, False), ("-cargo", "madbeep_mule_cargo", False), ("-bus", "madbeep_mule_bus", False),
                                     ("-turrets", "madbeep_mule_turrets", False), ("-tanker", "madbeep_mule_tanker", False),
                                     ("-lifted", "madbeep_mule_engine_v8", True),
                                     ("-scrap", ("madbeep_mule_armour_scrap", "madbeep_mule_cargo"), False),
                                     ("-plates", ("madbeep_mule_armour_plates", "madbeep_mule_turrets", "madbeep_mule_engine_v8"), False)):
            for ob in [wheel, twin, *extras.values()]:
                ob.hide_render = True
            axles = extras["madbeep_mule_axles_lifted" if lifted else "madbeep_mule_axles"]
            axles.hide_render = False
            for name in ((shown,) if isinstance(shown, str) else shown or ()):
                extras[name].hide_render = False
            copies = ([place(wheel, (x, -3.0, FRONT_Z)) for x in (-WHEEL_X, WHEEL_X)]
                      + [place(twin, (x, -3.0, REAR_Z)) for x in (-REAR_X, REAR_X)])
            for c in copies:
                c.hide_render = False
                if c.location.x > 0:   # game -x: the left side, mirrored as the game draws it
                    c.scale.x = -1
            body.location = B((0, LIFT if lifted else 0.0, 0))
            for ob in extras.values():
                ob.location = body.location
            render(PREVIEW.replace(".png", label + ".png"), VIEWS if not label else VIEWS[:2])
            body.location = B((0, 0, 0))
            for ob in extras.values():
                ob.location = body.location
            for c in copies:
                bpy.data.objects.remove(c)


main()
