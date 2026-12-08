"""Builds the Puma in Blender (headless) and writes the game meshes: a muscle car's front grafted onto a pickup's back, all of it scrap. A
long bonnet with a raised power bulge and a scoop over the engine, a full-width grille in a heavy surround with a round headlamp in each end,
a steel bumper; a two-seat cab with a sloped windshield and a flat roof; behind it a pickup bed (mismatched, rusted panels, a welded
tailgate) that takes one of the attachments, and two exhaust tips under the back.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_puma.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Geep is (blendkit's tiled export: the game's building textures tiled over the parts, ambient occlusion and grime in the vertex
colours; the tyres and the seats are the mod's own rubber and leather). Writes madbeep_puma_body.mesh, madbeep_puma_wheel.mesh,
madbeep_puma_wheel_offroad.mesh, the suspensions' madbeep_puma_axles.mesh and madbeep_puma_axles_lifted.mesh (axles, springs and shocks
at the wheels' rest height), the attachments' madbeep_puma_seats.mesh (four seats in the bed), madbeep_puma_cargo.mesh (racks and the load)
and madbeep_puma_turret.mesh (the gunner's stool, one turret pedestal and its bolt crates), the armour's madbeep_puma_armour_scrap.mesh and
madbeep_puma_armour_plates.mesh (armourkit's tiers), and madbeep_puma.material.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, -x the left, y up, z forward) with the cab's back near z -4, then
moved SHIFT forward so the length is centred on the origin (the physics box's middle): the box is 19 by 8 by 48, the wheels at rest at
(+-FRONT_X, -3, FRONT_Z) and (+-REAR_X, -3, REAR_Z) as drawn (LIFT lower on the lifted suspension), radius 3.6, so the ground at
rest is at y -6.6. The front seats' cushions have their tops at SEAT_TOP (low: the riders' heads under the roof) and their middles at z
SEAT_Z; the bed's floor is at BED_FLOOR from BED_FRONT to BED_BACK (all as drawn: MadBeepMod's positions are SHIFT further forward).
Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armourkit as ak  # noqa: E402
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, strip, picture, reset, tiled_material,
                      torus, tube, write_tiled_materials)

WHEEL_RADIUS, WHEEL_WIDTH = 3.6, 2.6
# The front wheels stand inside the wings, the rear ones wider, out past the bed's sides under bolted-on flares.
FRONT_X, REAR_X, FRONT_Z, REAR_Z = 7.8, 8.7, 12.0, -16.0
# The body's side, the sill's bottom, the beltline (the bonnet's and the bed rails' height), the cowl (the windshield's foot) and the nose.
SIDE_X, SILL_Y, BELT_Y, COWL_Z, NOSE_Z = 9.2, -3.2, 3.6, 7.0, 19.0
# How far the drawn model moves forward to centre its length (the front bumper at NOSE_Z + 1.3, the hitch at BED_BACK - 2.2) on the origin.
SHIFT = 3.25
# The cab: its back wall, the roof's height and its front and back edges, the floor's top.
CAB_BACK, ROOF_Y, ROOF_FRONT, ROOF_BACK, FLOOR_Y = -4.2, 9.2, 0.6, -3.8, -2.4
# The bed: its floor's top, its front (behind the cab) and back (the tailgate's inside), its sides' top.
BED_FLOOR, BED_FRONT, BED_BACK, BED_TOP = -0.4, -4.8, -24.6, 4.0
# The front seats: their middles across (the driver at -x), the cushions' middle along z and half their width.
SEATS, SEAT_Z, SEAT_HALF, SEAT_TOP = (-3.8, 3.8), -0.4, 2.5, -1.7
# How much lower the lifted suspension holds the wheels at rest (MadBeepMod's lift).
LIFT = 1.0
# The headlamps' glass (+-x, y, z): MadBeepMod's lights stand just ahead of it.
LAMP = (6.9, 0.9, NOSE_Z + 0.55)
# The exhaust tips under the back (+-x, y, z), pointing back: MadBeepMod's exhaust outlets.
EXHAUST_END = (5.4, -3.6, BED_BACK - 1.6)
# The attachments: the bed seats' rows (cushions' middles), the gunner's cushion and the turret's foot (y the pedestal's top, z).
BED_SEAT_ZS = (-9.6, -18.2)
GUNNER_Z = -10.4
TURRET_FOOT = (6.8, REAR_Z)


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    chassis(m, add)
    front(m, parts)
    cab(m, parts)
    bed(m, parts)
    rear(m, add)
    return parts


def chassis(m, add):
    """The ladder frame and the twin exhaust (one pipe a bank) under it all (the axles are the suspensions' meshes)."""
    for side in (-1, 1):
        add(box(f"frame{side}", (side * 4.2 - 0.5, -3.9, BED_BACK - 0.6), (side * 4.2 + 0.5, -2.6, NOSE_Z - 0.6), m["dark"], 0.1))
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        add(tube(f"pipe{side}", [(side * 3.0, -2.8, FRONT_Z - 3.0), (side * 3.0, -3.7, 6.0), (x - side * 0.6, -3.8, -4.0),
                                 (x, -3.8, -9.0), (x, -3.8, -22.0), (x, ey, ez + 0.6)], 0.32, m["dark"]))
        add(cylinder(f"muffler{side}", (x - side * 0.3, -3.8, -6.5), 0.9, 4.5, m["dark"], axis="z", segments=14, bevel=0.3))
        add(cylinder(f"tip{side}", (x, ey, ez + 0.4), 0.5, 1.2, m["chrome"], axis="z", segments=14, bevel=0.08))


def interpolate(profile, z):
    """The y of a (z, y) profile ordered by falling z, at z."""
    for (z0, y0), (z1, y1) in zip(profile, profile[1:]):
        if z1 <= z <= z0:
            return y0 + (y1 - y0) * (z0 - z) / (z0 - z1)
    return profile[-1][1]


def arched_side(add, name, x0, x1, z_front, z_back, top, mat, arch_z, arch_r):
    """A side panel from z_front back to z_back between the sill and top(z), cut by an arch of arch_r round the wheel at arch_z."""
    zs = [z_front, z_back] + [arch_z + arch_r * math.cos(math.pi * i / 12) for i in range(13)]
    zs = sorted({round(z, 3) for z in zs if z_back <= z <= z_front}, reverse=True)

    def bottom(z):
        rise = arch_r ** 2 - (z - arch_z) ** 2
        return max(SILL_Y, -3.0 + math.sqrt(rise)) if rise > 0 else SILL_Y

    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        add(hull(f"{name}_{i}", [(x, y, z) for x in (x0, x1) for z in (za, zb) for y in (bottom(z), top(z))], mat, 0.04))


def front(m, parts):
    """The long front: the fenders (the body's sides) over the front wheels, the bonnet with its bulge and scoop, the grille, the bumper."""
    add = parts.append
    arch = WHEEL_RADIUS + 0.9

    # The fenders, a hair lower toward the nose; a crease along each at the beltline.
    def fender_top(z):
        return interpolate([(NOSE_Z, BELT_Y - 0.4), (COWL_Z, BELT_Y)], z)

    for side in (-1, 1):
        x0, x1 = sorted((side * (SIDE_X - 0.3), side * SIDE_X))
        arched_side(add, f"fender{side}", x0, x1, NOSE_Z, COWL_Z - 0.5, fender_top, m["paint"], FRONT_Z, arch)
        add(tube(f"crease{side}", [(side * (SIDE_X + 0.02), BELT_Y - 0.9, NOSE_Z - 0.3), (side * (SIDE_X + 0.02), BELT_Y - 0.6, COWL_Z - 0.5)],
                 0.1, m["paint"]))
        # The arch liner, inboard of the wheel.
        p0, p1 = sorted((side * 6.1, side * 6.4))
        add(box(f"liner{side}", (p0, -2.4, FRONT_Z - 4.4), (p1, BELT_Y - 0.4, FRONT_Z + 4.4), m["dark"], 0.05))
        # A scrap patch riveted over the left fender's rot.
    plate(add, "fender_patch", (-SIDE_X - 0.12, -0.6, NOSE_Z - 2.4), (-SIDE_X + 0.02, 2.6, NOSE_Z - 0.2), m["rust"], "x")

    # The bonnet: a flat panel over the whole front, the power bulge down its middle and the scoop on the bulge.
    add(hull("bonnet", [(x, y, z) for (x, y) in ((-SIDE_X, BELT_Y - 0.4), (SIDE_X, BELT_Y - 0.4), (-SIDE_X + 0.4, BELT_Y), (SIDE_X - 0.4, BELT_Y))
                        for z in (COWL_Z - 0.4, NOSE_Z - 0.2)], m["paint"], 0.15))
    bulge = [(-3.6, BELT_Y), (3.6, BELT_Y), (-2.8, BELT_Y + 0.7), (2.8, BELT_Y + 0.7)]
    add(hull("bulge", [(x, y, z) for (x, y) in bulge for z in (COWL_Z - 0.2, NOSE_Z - 1.5)], m["salvage"], 0.2))
    scoop_z = 12.5
    add(hull("scoop", [(x, y, z) for x in (-2.0, 2.0) for (y, z) in ((BELT_Y + 0.7, scoop_z - 3.5), (BELT_Y + 1.6, scoop_z - 3.0),
                                                                     (BELT_Y + 0.7, scoop_z + 1.5), (BELT_Y + 1.6, scoop_z + 0.8))],
             m["salvage"], 0.12))
    add(box("scoop_mouth", (-1.7, BELT_Y + 0.85, scoop_z + 0.7), (1.7, BELT_Y + 1.45, scoop_z + 0.95), m["dark"], 0.03))
    for side in (-1, 1):
        add(cylinder(f"pin{side}", (side * 6.6, BELT_Y + 0.05, NOSE_Z - 1.6), 0.3, 0.2, m["chrome"], axis="y", segments=10, bevel=0.03))
    add(box("cowl_vent", (-7.6, BELT_Y - 0.1, COWL_Z - 0.6), (7.6, BELT_Y + 0.25, COWL_Z + 0.4), m["dark"], 0.05))
    add(box("bay", (-6.0, -2.6, COWL_Z), (6.0, BELT_Y - 0.4, NOSE_Z - 0.5), m["dark"], 0.2))

    grille(m, add)
    bz = NOSE_Z + 1.3
    add(hull("bumper", [(x, y, z) for x in (-SIDE_X - 0.2, SIDE_X + 0.2) for (y, z) in ((-2.6, NOSE_Z), (-1.2, NOSE_Z), (-2.4, bz), (-1.4, bz))],
             m["chrome"], 0.2))
    for side in (-1, 1):
        add(cylinder(f"fog{side}", (side * 5.6, -3.1, NOSE_Z + 0.5), 0.45, 0.4, m["amber"], axis="z", segments=14, bevel=0.06))
        add(torus(f"hook{side}", (side * 3.2, -3.0, bz - 0.2), 0.4, 0.12, m["dark"], axis="x", segments=12))
    add(box("valance", (-7.0, -3.4, NOSE_Z - 1.0), (7.0, -2.5, NOSE_Z + 0.2), m["dark"], 0.1))


def grille(m, add):
    """The full-width grille: a heavy steel surround, a dark mesh of horizontal bars, a centre post, and a round headlamp in each end."""
    z0, z1, top, bottom, edge = NOSE_Z - 0.4, NOSE_Z + 0.4, BELT_Y - 0.6, -1.3, SIDE_X - 0.3
    add(box("grille_back", (-edge, bottom, z0 - 0.3), (edge, top, z0), m["dark"], 0.05))
    add(box("surround_top", (-edge + 0.06, top - 0.45, z0 + 0.06), (edge - 0.06, top, z1), m["chrome"], 0.12))
    add(box("surround_bottom", (-edge + 0.06, bottom, z0 + 0.06), (edge - 0.06, bottom + 0.45, z1), m["chrome"], 0.12))
    for side in (-1, 1):
        # The side bars lap over the ends of the top and bottom ones.
        a, b = sorted((side * (edge - 0.5), side * (edge + 0.05)))
        add(box(f"surround{side}", (a, bottom - 0.05, z0), (b, top + 0.05, z1 + 0.05), m["chrome"], 0.12))
    add(box("post", (-0.35, bottom + 0.06, z0), (0.35, top - 0.06, z1 - 0.1), m["chrome"], 0.08))
    for i in range(6):
        y = bottom + 0.6 + i * (top - bottom - 1.1) / 5
        add(tube(f"bar{i}", [(-edge + 0.5, y, z1 - 0.3), (edge - 0.5, y, z1 - 0.3)], 0.09, m["steel"]))
    lx, ly, lz = LAMP
    for side in (-1, 1):
        x = side * lx
        add(torus(f"lamp_ring{side}", (x, ly, lz - 0.05), 0.95, 0.16, m["chrome"], axis="z", segments=20))
        add(cylinder(f"lamp{side}", (x, ly, lz - 0.2), 0.88, 0.4, m["glass"], axis="z", segments=20, bevel=0.1))


def cab(m, parts):
    """The cab: its doors (the body's sides from the cowl to the back wall), the A-pillars and a sloped windshield up to the flat roof, the
    back wall with its window; the dash, the steering wheel and the two seats inside."""
    add = parts.append
    for side in (-1, 1):
        x0, x1 = sorted((side * (SIDE_X - 0.35), side * SIDE_X))
        add(box(f"door{side}", (x0, SILL_Y, CAB_BACK), (x1, BELT_Y, COWL_Z - 0.5), m["paint"] if side < 0 else m["patch"], 0.08))
        add(box(f"handle{side}", (side * (SIDE_X + 0.05) - 0.1, BELT_Y - 0.9, -1.6), (side * (SIDE_X + 0.05) + 0.1, BELT_Y - 0.6, -0.4),
                m["chrome"], 0.03))
        add(box(f"sill{side}", (side * SIDE_X - 0.3, SILL_Y - 0.3, CAB_BACK), (side * SIDE_X + 0.3, SILL_Y + 0.2, COWL_Z - 0.5), m["dark"], 0.05))
        # The pillars: the A-pillar from the cowl up to the roof, the B-pillar up the back corner; open side windows between them.
        px = side * (SIDE_X - 0.5)
        rx = side * (SIDE_X - 1.0)
        add(tube(f"a_pillar{side}", [(px, BELT_Y, COWL_Z - 0.6), (rx, ROOF_Y - 0.2, ROOF_FRONT)], 0.3, m["paint"]))
        add(box(f"b_pillar{side}", (min(px, rx) - 0.3, BELT_Y, CAB_BACK), (max(px, rx) + 0.3, ROOF_Y - 0.1, CAB_BACK + 1.4), m["paint"], 0.08))
        add(tube(f"mirror_arm{side}", [(side * SIDE_X, BELT_Y + 0.3, COWL_Z - 1.4), (side * (SIDE_X + 0.8), BELT_Y + 0.9, COWL_Z - 1.6)], 0.08,
                 m["chrome"]))
        add(cylinder(f"mirror{side}", (side * (SIDE_X + 0.9), BELT_Y + 1.1, COWL_Z - 1.6), 0.45, 0.25, m["chrome"], axis="z", segments=14,
                     bevel=0.05))
    add(hull("roof", [(x, y, z) for x in (-SIDE_X + 0.8, SIDE_X - 0.8) for (y, z) in ((ROOF_Y - 0.4, ROOF_FRONT), (ROOF_Y, ROOF_FRONT - 0.6),
                                                                                      (ROOF_Y, ROOF_BACK), (ROOF_Y - 0.4, CAB_BACK))],
             m["paint"], 0.2))
    # The windshield's empty frame (no glass), leaning back from the cowl to the roof, a bar down its middle.
    add(tube("ws_bottom", [(-SIDE_X + 0.6, BELT_Y + 0.2, COWL_Z - 0.7), (SIDE_X - 0.6, BELT_Y + 0.2, COWL_Z - 0.7)], 0.2, m["paint"]))
    add(tube("ws_post", [(0, BELT_Y + 0.2, COWL_Z - 0.7), (0, ROOF_Y - 0.3, ROOF_FRONT + 0.2)], 0.15, m["dark"]))
    add(tube("antenna", [(SIDE_X - 0.6, BELT_Y + 0.1, COWL_Z - 0.3), (SIDE_X - 0.6, BELT_Y + 7.5, COWL_Z - 1.1)], 0.05, m["chrome"]))
    # The back wall with its open window.
    add(box("back_wall", (-SIDE_X + 0.4, SILL_Y, CAB_BACK - 0.3), (SIDE_X - 0.4, BELT_Y + 1.6, CAB_BACK), m["paint"], 0.08))
    add(box("back_top", (-SIDE_X + 0.8, ROOF_Y - 1.6, CAB_BACK - 0.3), (SIDE_X - 0.8, ROOF_Y - 0.3, CAB_BACK), m["paint"], 0.08))
    for side in (-1, 1):
        add(tube(f"window_bar{side}", [(side * 2.5, BELT_Y + 1.6, CAB_BACK - 0.15), (side * 2.5, ROOF_Y - 1.6, CAB_BACK - 0.15)], 0.12, m["dark"]))
    add(box("floor", (-SIDE_X + 0.4, -2.9, CAB_BACK), (SIDE_X - 0.4, FLOOR_Y, COWL_Z), m["plate"], 0.1))
    add(box("firewall", (-SIDE_X + 0.4, FLOOR_Y, COWL_Z - 0.34), (SIDE_X - 0.4, BELT_Y - 0.06, COWL_Z), m["dark"], 0.05))

    add(box("dash", (-SIDE_X + 0.4, 1.6, COWL_Z - 2.2), (SIDE_X - 0.4, BELT_Y + 0.2, COWL_Z - 0.4), m["dark"], 0.2))
    dx = SEATS[0]
    for i, x in enumerate((dx - 0.8, dx + 0.8)):
        add(cylinder(f"gauge{i}", (x, 2.6, COWL_Z - 2.25), 0.55, 0.15, m["chrome"], axis="z", segments=14, bevel=0.03))
    hub = (dx, 2.4, COWL_Z - 3.3)
    add(tube("column", [(dx, 1.8, COWL_Z - 2.0), hub], 0.22, m["dark"]))
    steer = torus("steer", hub, 1.7, 0.17, m["dark"], axis="z")
    steer.rotation_euler = (math.radians(-60), 0, 0)
    add(steer)
    add(box("shifter", (-0.3, FLOOR_Y, 0.6), (0.3, 1.4, 1.2), m["dark"], 0.05))
    add(cylinder("knob", (0, 1.6, 0.9), 0.3, 0.4, m["chrome"], axis="y", segments=10, bevel=0.1))
    for i, x in enumerate(SEATS):
        seat(f"front{i}", x, SEAT_Z, FLOOR_Y, SEAT_TOP, m, add)


def seat(name, x, z, floor, top, m, add):
    """A bucket seat whose cushion's middle is at (x, z), its top at y top, on a box from the floor at y floor when there is room under the
    cushion; its back leans behind it."""
    if top - 1.0 > floor + 0.2:
        add(box(f"{name}_base", (x - SEAT_HALF + 0.5, floor, z - 2.0), (x + SEAT_HALF - 0.5, top - 1.0, z + 1.8), m["dark"], 0.1))
    add(box(f"{name}_cushion", (x - SEAT_HALF, max(floor, top - 1.0), z - 2.3), (x + SEAT_HALF, top, z + 2.3), m["leather"], 0.3))
    back = [(x + dx, y, zz) for dx in (-SEAT_HALF, SEAT_HALF) for (y, zz) in ((top - 0.2, z - 2.6), (top + 6.0, z - 3.6), (top - 0.2, z - 1.7),
                                                                              (top + 6.0, z - 2.7))]
    add(hull(f"{name}_back", back, m["leather"], 0.3))


def bed(m, parts):
    """The pickup bed: its sides (an arch over each rear wheel) with a rail along their tops, the wheel wells inside, the floor, the
    headboard behind the cab and the tailgate."""
    add = parts.append
    for side in (-1, 1):
        x0, x1 = sorted((side * (SIDE_X - 0.3), side * SIDE_X))
        arched_side(add, f"bed_side{side}", x0, x1, CAB_BACK - 0.3, BED_BACK - 0.4, lambda z: BED_TOP, m["rust"] if side < 0 else m["salvage"],
                    REAR_Z, WHEEL_RADIUS + 0.9)
        add(box(f"bed_rail{side}", (side * SIDE_X - 0.35, BED_TOP, BED_BACK - 0.4), (side * SIDE_X + 0.35, BED_TOP + 0.4, CAB_BACK - 0.3),
                m["steel"], 0.08))
        # A flare bolted round the arch, out over the wider rear wheel.
        r, steps = WHEEL_RADIUS + 0.9, 10
        f0, f1 = sorted((side * (SIDE_X - 0.05), side * (REAR_X + WHEEL_WIDTH / 2 + 0.25)))
        angles = [math.radians(8 + 164 * i / steps) for i in range(steps + 1)]
        for i, (p, q) in enumerate(zip(angles, angles[1:])):
            pts = [(x, -3.0 + rr * math.sin(a), REAR_Z + rr * math.cos(a)) for a in (p, q) for rr in (r, r + 0.3) for x in (f0, f1)]
            add(hull(f"flare{side}_{i}", pts, m["dark"], 0.04))
            if i % 3 == 1:
                a = (p + q) / 2
                add(cylinder(f"flare_bolt{side}_{i}", (side * (SIDE_X + 0.45), -3.0 + (r + 0.32) * math.sin(a), REAR_Z + (r + 0.32) * math.cos(a)),
                             0.14, 0.12, m["steel"], axis="y", segments=6, bevel=0.0))
        w0, w1 = sorted((side * 5.6, side * (SIDE_X - 0.3)))
        add(box(f"well{side}", (w0, BED_FLOOR, REAR_Z - 4.2), (w1, 1.8, REAR_Z + 4.2), m["paint"], 0.25))
        for i, z in enumerate((-7.0, -13.0, -19.5)):
            add(torus(f"tie{side}{i}", (side * (SIDE_X - 0.5), BED_TOP - 0.6, z), 0.35, 0.08, m["dark"], axis="x", segments=10))
    add(box("bed_floor", (-SIDE_X + 0.3, BED_FLOOR - 0.5, BED_BACK), (SIDE_X - 0.3, BED_FLOOR, BED_FRONT), m["plate"], 0.05))
    for x in (-4.5, -1.5, 1.5, 4.5):
        add(box(f"rib{x}", (x - 0.2, BED_FLOOR, BED_BACK + 0.2), (x + 0.2, BED_FLOOR + 0.2, BED_FRONT - 0.2), m["steel"], 0.05))
    add(box("bed_under", (-SIDE_X + 0.3, SILL_Y, BED_BACK), (SIDE_X - 0.3, BED_FLOOR - 0.5, CAB_BACK - 0.3), m["dark"], 0.05))
    add(box("headboard", (-SIDE_X + 0.3, BED_FLOOR, BED_FRONT), (SIDE_X - 0.3, BED_TOP + 0.4, CAB_BACK - 0.3), m["salvage"], 0.08))
    add(box("tailgate", (-SIDE_X + 0.3, SILL_Y + 0.6, BED_BACK - 0.4), (SIDE_X - 0.3, BED_TOP, BED_BACK), m["patch"], 0.08))
    plate(add, "tailgate_patch", (-6.0, -1.0, BED_BACK - 0.55), (-2.4, 2.6, BED_BACK - 0.35), m["rust"], "z")
    plate(add, "bed_patch", (SIDE_X - 0.02, -0.8, -11.0), (SIDE_X + 0.12, 2.8, -6.0), m["patch"], "x")
    add(tube("gate_chain_l", [(-SIDE_X + 0.4, BED_TOP - 0.2, BED_BACK - 0.2), (-SIDE_X + 0.4, BED_TOP - 0.2, BED_BACK + 1.2)], 0.08,
             m["dark"]))
    add(tube("gate_chain_r", [(SIDE_X - 0.4, BED_TOP - 0.2, BED_BACK - 0.2), (SIDE_X - 0.4, BED_TOP - 0.2, BED_BACK + 1.2)], 0.08,
             m["dark"]))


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


def rear(m, add):
    """The back: a step bumper, the tail lamps, a hitch."""
    bz = BED_BACK - 1.2
    add(box("rear_bumper", (-SIDE_X, -3.0, bz), (SIDE_X, -1.8, BED_BACK - 0.4), m["steel"], 0.15))
    add(box("step", (-2.0, -2.0, bz - 0.2), (2.0, -1.7, bz + 0.6), m["plate"], 0.05))
    add(box("hitch", (-0.4, -3.4, bz - 1.0), (0.4, -2.8, bz), m["dark"], 0.05))
    add(cylinder("ball", (0, -2.6, bz - 0.7), 0.35, 0.5, m["chrome"], axis="y", segments=10, bevel=0.1))
    for side in (-1, 1):
        a, b = sorted((side * (SIDE_X - 1.6), side * (SIDE_X - 0.2)))
        add(box(f"tail{side}", (a, 0.6, BED_BACK - 0.55), (b, 3.2, BED_BACK - 0.35), m["tail"], 0.05))


# --- the attachments ----------------------------------------------------------------------------------------------------------------------

def build_seats(m):
    """Four seats in the bed, two rows of two facing ahead, their cushions' middles at BED_SEAT_ZS."""
    parts = []
    for row, z in enumerate(BED_SEAT_ZS):
        for i, x in enumerate(SEATS):
            seat(f"bed{row}{i}", x * 0.85, z, BED_FLOOR, BED_FLOOR + 2.4, m, parts.append)
    return parts


def build_cargo(m):
    """The cargo racks: a cage of rails over the bed's sides, crates, sacks and drums lashed in under a tarp."""
    parts = []
    add = parts.append
    top = BED_TOP + 4.2
    for z in (BED_FRONT - 0.2, -14.5, BED_BACK + 0.2):
        add(tube(f"hoop{z}", [(-SIDE_X + 0.2, BED_TOP + 0.4, z), (-SIDE_X + 0.2, top, z), (SIDE_X - 0.2, top, z),
                              (SIDE_X - 0.2, BED_TOP + 0.4, z)], 0.22, m["steel"]))
    for side in (-1, 1):
        for y in (BED_TOP + 2.0, top):
            add(tube(f"rack{side}{y}", [(side * (SIDE_X - 0.2), y, BED_FRONT - 0.2), (side * (SIDE_X - 0.2), y, BED_BACK + 0.2)], 0.18,
                     m["steel"]))
    add(box("crate0", (-7.6, BED_FLOOR, -11.0), (-1.0, BED_TOP + 2.2, BED_FRONT - 0.4), m["wood"], 0.15))
    add(box("crate1", (0.0, BED_FLOOR, -9.0), (5.4, BED_TOP, BED_FRONT - 0.4), m["wood"], 0.15))
    add(box("crate2", (0.4, BED_TOP, -8.6), (4.6, BED_TOP + 2.6, -5.4), m["salvage"], 0.15))
    for i, x in enumerate((-6.0, -3.2)):
        add(cylinder(f"drum{i}", (x, BED_FLOOR + 3.0, -22.0), 1.3, 6.0, m["patch"] if i else m["rust"], axis="y", segments=18, bevel=0.15))
    add(box("bundle", (-1.0, BED_FLOOR, BED_BACK + 0.4), (7.8, BED_TOP + 3.0, -10.0), m["canvas_dark"], 0.9))
    for z in (-13.0, -20.0):
        add(tube(f"strap{z}", [(-1.2, BED_FLOOR, z), (-1.1, BED_TOP + 2.8, z), (-0.4, BED_TOP + 3.3, z), (7.2, BED_TOP + 3.3, z),
                               (7.9, BED_TOP + 2.8, z), (8.0, BED_FLOOR, z)], 0.12, m["dark"]))
    for i, z in enumerate((-12.5, -14.0, -15.5)):
        add(cylinder(f"sack{i}", (-4.2, BED_FLOOR + 1.3, z), 1.3, 6.4, m["canvas"], axis="x", segments=14, bevel=0.5))
    return parts


def build_turret(m):
    """One turret pedestal over the rear axle, tall enough to fire over the cab, on a braced plinth; the gunner's stool ahead of it (its
    cushion at GUNNER_Z), a foot rail round the pedestal, bolt crates and a bundle of spare bolts lashed in behind it."""
    parts = []
    add = parts.append
    y, z = TURRET_FOOT
    add(box("plinth", (-3.4, BED_FLOOR, z - 3.0), (3.4, BED_FLOOR + 0.6, z + 3.0), m["plate"], 0.1))
    for sx in (-1, 1):
        for sz in (-1, 1):
            add(tube(f"leg{sx}{sz}", [(sx * 3.0, BED_FLOOR + 0.6, z + sz * 2.6), (sx * 0.9, y - 1.0, z + sz * 0.8)], 0.25, m["dark"]))
            add(cylinder(f"bolt{sx}{sz}", (sx * 3.0, BED_FLOOR + 0.7, z + sz * 2.6), 0.4, 0.3, m["steel"], axis="y", segments=8, bevel=0.05))
        # A stay from each bed side to the pedestal's collar, so it does not rock.
        add(tube(f"stay{sx}", [(sx * (SIDE_X - 0.5), BED_TOP - 0.2, z), (sx * 0.9, y - 1.4, z)], 0.18, m["steel"]))
    add(cylinder("column", (0, (BED_FLOOR + y) / 2, z), 0.9, y - BED_FLOOR - 1.0, m["dark"], axis="y", segments=14, bevel=0.1))
    add(cylinder("collar", (0, y - 1.3, z), 1.3, 0.6, m["steel"], axis="y", segments=16, bevel=0.1))
    add(cylinder("ring", (0, y - 0.35, z), 1.9, 0.7, m["steel"], axis="y", segments=20, bevel=0.15))
    gz = GUNNER_Z
    add(box("stool", (-1.6, BED_FLOOR + 1.2, gz - 1.6), (1.6, 1.0, gz + 1.6), m["leather"], 0.3))
    add(tube("stool_post", [(0, BED_FLOOR + 0.1, gz), (0, BED_FLOOR + 1.2, gz)], 0.35, m["dark"]))
    add(cylinder("stool_foot", (0, BED_FLOOR + 0.1, gz), 1.2, 0.2, m["steel"], axis="y", segments=12, bevel=0.05))
    # Bolt crates against the tailgate and the headboard's corner, a bundle of bolts on the left wheel well.
    add(box("crate0", (-7.8, BED_FLOOR, BED_BACK + 0.3), (-3.6, BED_FLOOR + 2.6, BED_BACK + 3.4), m["wood"], 0.12))
    add(box("crate1", (-7.4, BED_FLOOR + 2.6, BED_BACK + 0.5), (-4.2, BED_FLOOR + 4.4, BED_BACK + 3.0), m["salvage"], 0.12))
    add(box("crate2", (3.8, BED_FLOOR, BED_BACK + 0.3), (7.8, BED_FLOOR + 2.2, BED_BACK + 3.2), m["wood"], 0.12))
    add(box("crate3", (4.6, BED_FLOOR, BED_FRONT - 3.2), (7.8, BED_FLOOR + 2.4, BED_FRONT - 0.3), m["patch"], 0.12))
    for i, (dy, dx) in enumerate(((0.0, -0.35), (0.0, 0.35), (0.55, 0.0))):
        add(cylinder(f"bolts{i}", (-7.2 + dx, 2.2 + dy, REAR_Z), 0.3, 7.0, m["wood"], axis="z", segments=8, bevel=0.05))
    for dz in (-2.4, 2.4):
        add(torus(f"bolt_tie{dz}", (-7.2, 2.4, REAR_Z + dz), 0.75, 0.08, m["dark"], axis="z", segments=12))
    return parts


def build_engine(m, turbo):
    """What shows of a bigger engine through the bonnet: the V8's air cleaner standing out of the scoop under a chromed lid, a breather
    either side of it. The turbo one stands a blower's case on the scoop instead, a belt down its front, three stacks on top, and an
    intercooler low before the grille with a pipe up each side of the bonnet."""
    parts = []
    add = parts.append
    y, z = BELT_Y + 1.6, 11.2
    if not turbo:
        add(cylinder("cleaner", (0, y + 0.5, z), 1.7, 1.0, m["dark"], axis="y", segments=20, bevel=0.15))
        add(cylinder("cleaner_lid", (0, y + 1.1, z), 1.85, 0.3, m["chrome"], axis="y", segments=20, bevel=0.1))
        add(cylinder("cleaner_nut", (0, y + 1.35, z), 0.25, 0.3, m["chrome"], axis="y", segments=6, bevel=0.0))
        for side in (-1, 1):
            add(cylinder(f"breather{side}", (side * 2.9, BELT_Y + 1.1, z - 1.5), 0.4, 0.9, m["chrome"], axis="y", segments=10, bevel=0.1))
        return parts
    add(box("blower", (-1.6, y - 0.2, z - 2.2), (1.6, y + 1.5, z + 1.6), m["steel"], 0.3))
    for i in range(5):
        add(box(f"blower_rib{i}", (-1.7, y - 0.1, z - 1.9 + i * 0.8), (1.7, y + 1.4, z - 1.7 + i * 0.8), m["chrome"], 0.03))
    add(cylinder("blower_pulley", (0, y + 0.6, z + 1.9), 0.9, 0.4, m["dark"], axis="z", segments=16, bevel=0.05))
    add(cylinder("crank_pulley", (0, BELT_Y + 0.9, z + 1.9), 0.6, 0.5, m["dark"], axis="z", segments=14, bevel=0.05))
    for sx in (-1, 1):
        add(tube(f"belt{sx}", [(sx * 0.75, y + 0.6, z + 1.9), (sx * 0.5, BELT_Y + 0.9, z + 1.9)], 0.1, m["rubber"], sides=4))
    add(box("hat", (-1.5, y + 1.5, z - 1.8), (1.5, y + 2.0, z + 1.0), m["patch"], 0.1))
    for i in range(3):
        sz = z - 1.3 + i * 0.9
        add(cylinder(f"stack{i}", (0, y + 2.5, sz), 0.42, 1.0, m["chrome"], axis="y", segments=12, bevel=0.05))
        add(torus(f"stack_lip{i}", (0, y + 3.0, sz), 0.45, 0.09, m["chrome"], axis="y", segments=12))
    add(box("cooler", (-4.2, -1.0, NOSE_Z + 0.45), (4.2, 1.4, NOSE_Z + 1.1), m["steel"], 0.1))
    for i in range(8):
        fx = -3.5 + i
        add(box(f"cooler_fin{i}", (fx - 0.1, -0.8, NOSE_Z + 1.1), (fx + 0.1, 1.2, NOSE_Z + 1.22), m["dark"], 0.0))
    for side in (-1, 1):
        add(tube(f"cooler_pipe{side}", [(side * 4.0, 1.0, NOSE_Z + 0.8), (side * 5.0, BELT_Y + 0.5, NOSE_Z - 0.6), (side * 4.6, BELT_Y + 0.6, z + 3.0),
                                        (side * 1.6, y + 0.4, z + 0.6)], 0.32, m["chrome"]))
    return parts


def build_axles(m, lifted):
    """The suspension: both differentials at the wheels' rest height (LIFT lower when lifted; the game draws the axles from their middles to
    the wheels), the driveshaft, leaf springs
    under the frame rails and a shock by each wheel from the arch down to the axle's end. The lifted one adds blocks between the springs and
    the frame and a second, longer shock by each wheel."""
    parts = []
    add = parts.append
    y = -3.0 - (LIFT if lifted else 0.0)
    for z in (FRONT_Z, REAR_Z):
        add(cylinder(f"diff{z}", (0.0, y, z), 1.1, 1.2, m["dark"], axis="z", segments=14, bevel=0.15))
        for side in (-1, 1):
            add(box(f"spring{side}{z}", (side * 4.2 - 0.35, y - 0.5, z - 3.2), (side * 4.2 + 0.35, y - 0.1, z + 3.2), m["steel"], 0.08))
            for end in (-1, 1):
                add(tube(f"hanger{side}{z}{end}", [(side * 4.2, y - 0.3, z + end * 3.0), (side * 4.2, -3.6, z + end * 3.2)], 0.15, m["dark"]))
            if lifted:
                add(box(f"block{side}{z}", (side * 4.2 - 0.45, y - 0.1, z - 0.9), (side * 4.2 + 0.45, -3.8, z + 0.9), m["patch"], 0.05))
            shocks = ((0.9, 0.3), (-0.9, 0.3)) if lifted else ((0.9, 0.25),)
            for dz, r in shocks:
                top, bottom = (side * 6.0, 1.2, z + dz), (side * 6.6, y, z + dz * 0.6)
                add(tube(f"shock{side}{z}{dz}", [top, bottom], r, m["dark"]))
                add(tube(f"shock_body{side}{z}{dz}", [top, (side * 6.2, (top[1] + y) / 2 + 0.3, z + dz * 0.8)], r + 0.18,
                         m["patch"] if lifted else m["steel"]))
    add(tube("driveshaft", [(0, y, FRONT_Z - 4.0), (0, y - 0.2, REAR_Z + 1.0)], 0.3, m["dark"]))
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------

def windshield_at(y):
    """The windshield's plane (its middle post's line) as a game point's (y, z): the z at height y."""
    (y0, z0), (y1, z1) = (BELT_Y + 0.2, COWL_Z - 0.7), (ROOF_Y - 0.3, ROOF_FRONT + 0.2)
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def build_armour(m, tier):
    """The armour of tier (armourkit), all on the cab and the front, the bed left clear and nothing over the roof: the scrap plates are a
    guard of odd bars on the bumper before the grille, sheets over the doors and the windshield's lower half and one over the left fender's
    top; the armour plates guard the grille with louvres and cover the doors with their open windows (a slit in each), the whole windshield
    (a slit in each half) and both fenders' tops."""
    parts = []
    add = parts.append
    # The grille's guard stands on the bumper, ahead of the blower's intercooler, between the headlamps; two stays to the surround's top.
    gz = NOSE_Z + 1.25
    outline = ak.rect("z", gz, (-5.5, -1.45), (5.5, BELT_Y - 0.6))
    ak.grille(add, m, tier, "grille", outline, "+z", 5)
    for side in (-1, 1):
        x = side * (5.5 - 11.0 * 0.18)
        add(tube(f"grille_stay{side}", [(x, BELT_Y - 1.0, gz + 0.2), (x, BELT_Y - 1.0, NOSE_Z + 0.2)], 0.12, m["weld" if tier == "scrap" else "bolt"]))
    # The doors on short stand-offs clear of the handles; with the plates the open windows over them too, cut back under the mirror's arm.
    for side in (-1, 1):
        x, out = side * SIDE_X, "+x" if side > 0 else "-x"
        if tier == "scrap":
            outline = ak.rect("x", x, (-2.4, CAB_BACK + 0.5), (BELT_Y - 0.3, COWL_Z - 0.9))
            ak.panel(add, m, tier, f"door_sheet{side}", outline, out, gap=0.2)
        else:
            outline = [(x, -2.4, CAB_BACK + 0.3), (x, -2.4, COWL_Z - 0.8), (x, BELT_Y - 0.6, COWL_Z - 0.8), (x, ROOF_Y - 0.8, ROOF_FRONT + 0.2),
                       (x, ROOF_Y - 0.8, CAB_BACK + 0.3)]
            ak.panel(add, m, tier, f"door{side}", outline, out, gap=0.2, slit=((x, 6.4, -0.6), 3.0))
    # The windshield, off its frame on brackets: its lower half in scrap; else whole, a slit in each half either side of the post.
    top = BELT_Y + 2.6 if tier == "scrap" else ROOF_Y - 0.9
    lo, hi = BELT_Y + 0.4, top
    normal = (0, COWL_Z - 0.7 - ROOF_FRONT - 0.2, ROOF_Y - 0.3 - BELT_Y - 0.2)
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.05, side * 8.0))
        outline = [(xx, y, windshield_at(y)) for (xx, y) in ((x0, lo), (x1, lo), (x1, hi), (x0, hi))]
        brackets = [(side * 0.3, y, windshield_at(y)) for y in (lo + 0.2, hi - 0.3)] + [(side * 7.4, BELT_Y + 0.2, windshield_at(BELT_Y + 0.2))]
        if tier != "scrap":
            brackets.append((side * 7.9, hi - 0.3, windshield_at(hi - 0.3)))
        slit = None if tier == "scrap" else ((side * 4.0, 6.6, windshield_at(6.6)), 3.6)
        ak.panel(add, m, tier, f"windshield{side}", outline, normal, gap=0.4, brackets=brackets, slit=slit)
    # The fenders' tops over the front wheels' arches, under the crease, clear of the bonnet's edge.
    for side in (-1, 1) if tier != "scrap" else (-1,):
        x = side * SIDE_X
        outline = [(x, 1.7, COWL_Z), (x, 1.7, NOSE_Z - 0.4), (x, BELT_Y - 0.6, NOSE_Z - 0.4), (x, BELT_Y - 0.2, COWL_Z)]
        ak.panel(add, m, tier, f"fender_top{side}", outline, "+x" if side > 0 else "-x", gap=0.25)
    return parts


# --- the wheels ---------------------------------------------------------------------------------------------------------------------------

def build_wheel(m, offroad):
    """One wheel centred on the origin, its axle along x: a wide street tyre (shallow grooves) or a knobby off-road one, a steel rim with
    five spokes and a chrome cap."""
    parts = [cylinder("tyre", (0, 0, 0), WHEEL_RADIUS - (0.45 if offroad else 0.05), WHEEL_WIDTH, m["rubber"], axis="x", segments=32,
                      bevel=0.6)]
    if offroad:
        for i in range(20):
            for row, side in enumerate((-1, 1)):
                a = 2 * math.pi * (i + 0.5 * row) / 20
                lug = box(f"lug{i}_{row}", (min(0, side * 1.25), -0.45, -0.5), (max(0, side * 1.25), 0.45, 0.5), m["rubber"], 0.12)
                lug.location = B((0, math.cos(a) * (WHEEL_RADIUS - 0.45), math.sin(a) * (WHEEL_RADIUS - 0.45)))
                lug.rotation_euler = (-a, 0, 0)
                parts.append(lug)
    for side in (-1, 1):
        x = side * (WHEEL_WIDTH / 2 - 0.1)
        parts.append(torus(f"rim{side}", (x, 0, 0), 2.1, 0.22, m["dark"], axis="x", segments=24))
        parts.append(cylinder(f"hub{side}", (x, 0, 0), 0.8, 0.5, m["chrome"], axis="x", segments=12, bevel=0.1))
        for i in range(5):
            a = 2 * math.pi * i / 5
            parts.append(tube(f"spoke{side}{i}", [(x, 0, 0), (x, math.cos(a) * 2.0, math.sin(a) * 2.0)], 0.28, m["dark"]))
    parts.append(cylinder("dish", (0, 0, 0), 2.0, WHEEL_WIDTH - 0.4, m["dark"], axis="x", segments=24, bevel=0.1))
    return parts


# --- output -------------------------------------------------------------------------------------------------------------------------------

def grime(p):
    """The dirt on the Puma (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.72 + 0.28 * max(0.0, min(1.0, (p[1] + 5) / 9))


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


def render_preview(path):
    """EEVEE renders from the front three-quarter, the rear three-quarter and the side, the tints shown."""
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
    bpy.ops.mesh.primitive_plane_add(size=600, location=B((0, -3.0 - WHEEL_RADIUS, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    scene.camera = cam
    views = (((44, 20, 52), ""), ((-46, 22, -50), "-rear"), ((-62, 6, 0), "-side"))
    for eye, suffix in views:
        cam.location = B(eye)
        cam.rotation_euler = (B((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def place(ob, at):
    """A linked copy of ob at game point at."""
    copy = ob.copy()
    copy.data = ob.data
    copy.location = B(at)
    bpy.context.collection.objects.link(copy)
    return copy


def centred(ob):
    """ob moved SHIFT forward (game z is Blender y)."""
    for v in ob.data.vertices:
        v.co.y += SHIFT
    return ob


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepPuma"
    m = {
        "paint": tiled_material("Paint", "Severe_C_01.dds", 12, rough=0.5, tint=(0.32, 0.32, 0.34)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.62, 0.6, 0.56)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.75, 0.72, 0.7)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.6, 0.42, 0.36)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "chrome": tiled_material("Chrome", "basicGate.dds", 8, "basicGate_n.dds", rough=0.3, metal=0.8, tint=(1.0, 1.0, 1.0)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.4, 0.4, 0.4)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "wood": tiled_material("Wood", "wood.png", 8, own=True, rough=0.8),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.9, 0.82, 0.68)),
        "canvas_dark": tiled_material("Tarp", "Tiling_Cloth_diffuse.dds", 10, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.55, 0.5, 0.42)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.6, 0.6, 0.6)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.5, 0.58, 0.66)),
        "amber": tiled_material("Amber", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.62, 0.15)),
        "tail": tiled_material("Tail", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.25, 0.18)),
    }
    m.update(ak.materials())
    body = centred(join("body", build_body(m)))
    bake_vertex_ao(body)
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_puma_body.mesh"), grime)
    wheels = {}
    for name, offroad in (("madbeep_puma_wheel", False), ("madbeep_puma_wheel_offroad", True)):
        wheel = join(name, build_wheel(m, offroad))
        bake_vertex_ao(wheel)
        used += export_tiled(wheel, prefix, os.path.join(OUT_DIR, name + ".mesh"))
        wheels[name] = wheel
    extras = {}
    for name, build in (("madbeep_puma_axles", lambda m: build_axles(m, False)), ("madbeep_puma_axles_lifted", lambda m: build_axles(m, True)),
                        ("madbeep_puma_seats", build_seats), ("madbeep_puma_cargo", build_cargo), ("madbeep_puma_turret", build_turret),
                        ("madbeep_puma_v8", lambda m: build_engine(m, False)), ("madbeep_puma_v8turbo", lambda m: build_engine(m, True)),
                        ("madbeep_puma_armour_scrap", lambda m: build_armour(m, "scrap")),
                        ("madbeep_puma_armour_plates", lambda m: build_armour(m, "plates"))):
        extra = centred(join(name, build(m)))
        bake_vertex_ao(extra)
        used += export_tiled(extra, prefix, os.path.join(OUT_DIR, name + ".mesh"), grime)
        extras[name] = extra
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_puma.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([body, extras["madbeep_puma_axles"]], PICTURE, [place(wheels["madbeep_puma_wheel"], (side * x, -3.0, z + SHIFT))
                                                                for side in (-1, 1) for x, z in ((FRONT_X, FRONT_Z), (REAR_X, REAR_Z))])

    if PREVIEW:
        # One preview per attachment (none, seats, cargo, turret) on the stock wheels, the bare one on the off-road wheels, and one per
        # armour tier (the plates with the blower, its intercooler behind the grille's guard).
        show_tints(m)
        stock, offroad = wheels["madbeep_puma_wheel"], wheels["madbeep_puma_wheel_offroad"]
        render_setup = False
        for label, shown, wheel in (("", None, stock), ("-seats", "madbeep_puma_seats", stock), ("-cargo", "madbeep_puma_cargo", stock),
                                    ("-turret", "madbeep_puma_v8", stock), ("-offroad", "madbeep_puma_v8turbo", offroad),
                                    ("-scrap", "madbeep_puma_armour_scrap", stock), ("-plates", ("madbeep_puma_armour_plates", "madbeep_puma_v8turbo"), stock)):
            for ob in [stock, offroad, *extras.values()]:
                ob.hide_render = True
            extras["madbeep_puma_axles"].hide_render = False
            for name in ((shown,) if isinstance(shown, str) else shown or ()):
                extras[name].hide_render = False
            copies = [place(wheel, (side * x, -3.0, z + SHIFT)) for side in (-1, 1) for x, z in ((FRONT_X, FRONT_Z), (REAR_X, REAR_Z))]
            for c in copies:
                c.hide_render = False
            if not render_setup:
                render_preview(PREVIEW.replace(".png", label + ".png"))
                render_setup = True
            else:
                render_again(PREVIEW.replace(".png", label + ".png"))
            for c in copies:
                bpy.data.objects.remove(c)


def render_again(path):
    """The front and rear three-quarter views again, for another attachment."""
    scene = bpy.context.scene
    cam = scene.camera
    for eye, suffix in (((44, 20, 52), ""), ((-46, 22, -50), "-rear")):
        cam.location = B(eye)
        cam.rotation_euler = (B((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


main()
