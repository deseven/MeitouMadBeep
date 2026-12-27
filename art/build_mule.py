"""Builds the Mule in Blender (headless) and writes the game meshes: the plain hauler of its land, loaded like the animal it is named after. Ahead
an engine in an open stall: a lean-to of bent sheets on iron posts, one flank bare, the other closed halfway with slats, a crooked cooler tank with its
coil before it and a hewn beam as a bumper with a lantern on a pole; a square hut of timber and hand-cut sheets for three, with a slit and a
shuttered opening ahead under an awning, a stovepipe at its back and the crew's household roped down on its roof; behind it a bare ladder frame
that takes one of the attachments.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_mule.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Puma is (blendkit's tiled export: the game's building textures tiled over the parts, ambient occlusion and grime in the vertex
colours). Its measures are in mule_plan, its beams, sheets, ropes and cloth come out of mule_parts, the attachments out of mule_bodies, the armour
out of mule_armour. The engine is a model of its own at ENGINE: no part of the body may touch it, whichever of the medium ones it is. Writes
madbeep_mule_body.mesh, the suspensions' madbeep_mule_axles.mesh and madbeep_mule_axles_lifted.mesh, the attachments' madbeep_mule_cargo.mesh (the
covered bed), madbeep_mule_bus.mesh (the passenger box), madbeep_mule_turrets.mesh (the gun platform) and madbeep_mule_tanker.mesh (the fuel tank)
with its loose item's madbeep_mule_tanker_item.mesh, the armour's madbeep_mule_armour_scrap.mesh, madbeep_mule_armour_plates.mesh and
madbeep_mule_armour_skirts.mesh, and madbeep_mule.material. The game draws the tyres with build_tyres.py's shared models: the stock wheels (the front ones and the rear twins) are built
here only for the picture and the preview.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), its length centred on the
origin (the physics box's middle): the box is 24 by 10 by 78, the wheels at rest at (+-WHEEL_X, -3, FRONT_Z) and, twins, (+-REAR_X, -3, REAR_Z)
(LIFT lower on the lifted suspension), radius 5, so the ground at rest is at y -8. The cab's bench has its cushions' tops at SEAT_TOP and their
middles at SEAT_Z; the attachments' floor tops are at BED_TOP from BED_FRONT to BED_BACK. The positions in Vehicles/Mule.cs are these.
Blender gets (-x, z, y).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
import mule_armour as armour  # noqa: E402
import mule_bodies as bodies  # noqa: E402
import mule_parts as mp  # noqa: E402
from mule_plan import *  # noqa: E402,F403
from blendkit import (steering_wheel, suspension_frame, OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, tiled_material, torus,
                      tube, write_tiled_materials)


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    chassis(m, add)
    guards(m, add)
    stall(m, add)
    cooler(m, parts)
    bumper(m, add)
    cab(m, add)
    cab_inside(m, add)
    awning(m, add)
    pack(m, add)
    exhaust(m, add)
    rear(m, add)
    return parts


def chassis(m, add):
    """The ladder frame: two channel rails, open inward, and its crossmembers; the engine's two cradles; the tanks behind the cab."""
    for side in (-1, 1):
        # Across runs toward -x along +z: the web outside, the flanges inward.
        web, k = -side * 0.5, side
        shape = [(web, 0.0), (web + k * 1.0, 0.0), (web + k * 1.0, 0.42), (web + k * 0.38, 0.42), (web + k * 0.38, 2.58), (web + k * 1.0, 2.58), (web + k * 1.0, 3.0), (web, 3.0)]
        add(fk.sweep(f"rail{side}", [(side * RAIL_X, 0.0, z) for z in (TAIL_Z, -26.0, -12.0, 2.0, 18.0, NOSE_Z - 1.5)], shape, m["dark"]))
    for i, z in enumerate((36.4, 10.0, -6.0, -26.0)):
        add(box(f"cross{i}", (-RAIL_X + 0.1, 0.5, z - 0.45), (RAIL_X - 0.1, 2.5, z + 0.45), m["dark"], 0.08))
        if z < 0:
            for side in (-1, 1):
                add(hull(f"gusset{i}{side}", [(side * (RAIL_X - 0.15), y, z + dz) for y in (2.46, 2.6) for dz in (-1.9, 1.9)]
                         + [(side * (RAIL_X - 2.0), y, z + dz) for y in (2.46, 2.6) for dz in (-0.45, 0.45)], m["steel"], 0.0))
                add(mp.nails(f"rail_rivets{i}{side}", [(side * (RAIL_X + 0.5), y, z + dz) for y in (0.8, 2.2) for dz in (-0.7, 0.7)], (side, 0, 0), m["dark"], 0.2, 0.16))
    # The tail: a hewn beam let in between the rails' ends.
    add(mp.timber("tail_beam", (-RAIL_X + 0.1, 1.5, TAIL_Z + 0.75), (RAIL_X - 0.1, 1.5, TAIL_Z + 0.75), 1.3, 2.2, m["beam"], ends=0))
    # The engine hangs low between the rails in two straps of thick iron laid over them.
    x, y, z = ENGINE
    for i, dz in enumerate((-2.1, 1.5)):
        add(mp.flat(f"cradle{i}", [(-6.0, RAIL_TOP + 0.28, z + dz), (-4.1, RAIL_TOP + 0.28, z + dz), (-3.1, y - 0.28, z + dz), (3.1, y - 0.28, z + dz), (4.1, RAIL_TOP + 0.28, z + dz), (6.0, RAIL_TOP + 0.28, z + dz)],
                    1.1, 0.5, m["steel"]))
        add(mp.nails(f"cradle_bolts{i}", [(sx * 5.3, RAIL_TOP + 0.52, z + dz) for sx in (-1, 1)], Y, m["dark"], 0.3, 0.3))
    # The gearbox behind it, half under the cab, and the shaft between them, which every engine reaches.
    add(hull("gearbox", [(sx * w, yy, zz) for sx in (-1, 1) for (w, yy, zz) in ((1.7, 1.0, 14.0), (1.7, 3.1, 14.0), (2.1, 0.8, 21.0), (2.3, 4.6, 21.0), (1.3, 5.9, 21.0), (1.3, 5.6, 18.4))], m["dark"], 0.25))
    add(cylinder("bell_flange", (0, 3.6, 21.1), 2.5, 0.5, m["steel"], axis="z", segments=18, bevel=0.08))
    add(cylinder("shaft", (0, 4.0, 22.2), 1.2, 2.4, m["dark"], axis="z", segments=14, bevel=0.1))
    tanks(m, add)


def tanks(m, add):
    """The saddle tanks on irons hung from the rails between the cab and the rear wheels: a drum on the right, a square one of plate on the left."""
    for side in (-1, 1):
        for z in (-7.0, -1.4):
            add(mp.flat(f"tank_iron{side}{z}", [(side * 5.05, 2.4, z), (side * 5.3, -2.35, z), (side * 10.0, -2.35, z), (side * 10.2, -1.2, z)], 0.8, 0.26, m["dark"]))
    add(fk.revolve("drum", (-7.6, -0.2, -4.2), Z, [(-4.6, 0.3), (-4.55, 1.7), (-4.3, 2.0), (-1.6, 2.04), (-1.45, 2.16), (-1.2, 2.16), (-1.05, 2.04), (1.05, 2.04), (1.2, 2.16), (1.45, 2.16), (1.6, 2.04), (4.3, 2.0), (4.55, 1.7), (4.6, 0.3)],
                   m["iron"], segments=18))
    add(cylinder("drum_cap", (-7.6, 1.95, -1.0), 0.55, 0.55, m["steel"], axis="y", segments=10, bevel=0.08))
    loop = [(5.9, -2.05), (10.4, -2.05), (10.4, 1.9), (5.9, 1.9)]
    add(hull("tank_box", [(px, py, z) for px, py in loop for z in (-8.6, 0.2)], m["iron"], 0.35))
    for z in (-7.0, -1.4):
        add(mp.flat(f"tank_band{z}", [(px + (0.1 if px > 8 else -0.1), py + (0.1 if py > 0 else -0.04), z) for px, py in loop], 0.7, 0.22, m["dark"], closed=True))
    add(cylinder("tank_cap", (8.4, 2.25, -4.2), 0.7, 0.5, m["steel"], axis="y", segments=12, bevel=0.08))
    add(cylinder("tank_neck", (8.4, 1.93, -4.2), 0.95, 0.22, m["dark"], axis="y", segments=12, bevel=0.04))


def guards(m, add):
    """The mudguards: one thick sheet bent square over each wheel, its outer edge folded down, on two irons out of the frame. The front ones
    carry a tread of two boards: one stands there to work on the engine or to climb to the roof."""
    def guard(name, side, z, x0, x1, top, fold, reach, drop, tread, mat):
        w, mid = (x1 - x0) / 2, side * (x0 + x1) / 2
        # Along +z across runs toward -x: the fold at the outer edge.
        o = -side
        lip = [(o * w, -fold), (o * (w - 0.42), -fold), (o * (w - 0.42), 0.0), (o * -w, 0.0), (o * -w, 0.45), (o * w, 0.45)]
        path = [(mid, top - drop[0], z - reach[0]), (mid, top, z - reach[1]), (mid, top, z + reach[1]), (mid, top - drop[1], z + reach[2])]
        add(fk.sweep(name, path, lip if o < 0 else lip[::-1], mat, edge=0.05))
        for dz in (-3.0, 3.0):
            add(mp.flat(f"{name}_arm{dz}", [(side * (RAIL_X + 0.35), 1.2, z + dz), (side * (RAIL_X + 0.75), top - 0.35, z + dz), (side * (x1 - 0.9), top - 0.14, z + dz)], 0.9, 0.3, m["dark"]))
        if tread:
            for k, (a, b) in enumerate(((x0 + 0.5, x0 + 2.75), (x0 + 2.95, x1 - 0.45))):
                e = mp.RNG.uniform(-0.3, 0.3)
                add(mp.timber(f"{name}_tread{k}", (side * (a + b) / 2, top + 0.64, z - reach[1] + 0.2 + e), (side * (a + b) / 2, top + 0.64, z + reach[1] + 0.1 + e), b - a, 0.42, m["timber"], rough=0.03))
                add(mp.nails(f"{name}_nails{k}", [(side * (a + b) / 2 + dx, top + 0.85, z + dz) for dx in (-0.6, 0.6) for dz in (-2.8, 2.8)], Y, m["dark"], 0.17, 0.1))

    for side in (-1, 1):
        guard(f"guard{side}", side, FRONT_Z, 6.9, GUARD_X, GUARD_TOP, 0.6, (6.6, 4.3, 6.9), (4.4, 3.1), True, m["dun" if side > 0 else "iron"])
        guard(f"rear_guard{side}", side, REAR_Z, REAR_X - TWIN_HALF - 0.25, REAR_GUARD_X, REAR_GUARD_TOP, 0.35, (6.9, 4.6, 6.7), (3.6, 3.4), False, m["dun" if side < 0 else "iron"])


def stall_top(x):
    """The stall's roof's outer face over x: it falls toward the driver's side, who looks over it."""
    return STALL_LOW + (STALL_HIGH - STALL_LOW) * (x + STALL_X) / (2 * STALL_X)


def stall(m, add):
    """The engine's stall: two hewn beams across the frame, four iron posts on them, a pole along either side on the posts and a roof of two lapped bent
    sheets. The left flank and the roof before the engine's middle are open; the right flank has two boards and a sheet hooked over them."""
    for i, z in enumerate((19.5, 33.2)):
        add(mp.timber(f"stall_sill{i}", (-8.3, RAIL_TOP + 0.62, z), (8.4, RAIL_TOP + 0.62, z + 0.1), 1.3, 1.25, m["beam"]))
        for side in (-1, 1):
            top = stall_top(side * STALL_X) - 1.1
            add(mp.angle(f"stall_post{i}{side}", (side * (STALL_X + 0.62), RAIL_TOP + 1.0, z + (0.35 if i else -0.35)), (side * (STALL_X + 0.62), top, z + (0.35 if i else -0.35)), 1.15, 0.32, m["dark"], up=Z, turn=(-side, -1 if i else 1)))
            add(mp.nails(f"stall_foot{i}{side}", [(side * (STALL_X + 0.64), RAIL_TOP + 1.35 + k * 0.7, z) for k in (0, 1)], (side, 0, 0), m["steel"], 0.2, 0.18))
    for side in (-1, 1):
        y = stall_top(side * STALL_X) - 0.85
        add(mp.timber(f"stall_pole{side}", (side * STALL_X, y, STALL_Z0 - 0.4), (side * (STALL_X - 0.1), y - 0.05, STALL_Z1 + 1.0), 0.95, 0.95, m["beam"], bow=0.12))
    for i, z in enumerate((19.6, 26.8, 33.2)):
        add(mp.timber(f"rafter{i}", (-STALL_X - 1.0, stall_top(-STALL_X - 1.0) - 0.62, z), (STALL_X + 1.1, stall_top(STALL_X + 1.1) - 0.62, z), 0.85, 0.75, m["beam"]))
    # The roof: each sheet bent down over the low edge, its high edge turned up a little.
    def section(x1, lift):
        out = [(-8.75, stall_top(-8.3) - 1.75), (-8.7, stall_top(-8.3) - 0.9), (-8.55, stall_top(-8.3) - 0.25), (-8.1, stall_top(-8.1) - 0.02)]
        n = max(2, round((x1 + 8.1) / 2.3))
        out += [(-8.1 + (x1 + 8.1) * k / n, stall_top(-8.1 + (x1 + 8.1) * k / n)) for k in range(1, n + 1)]
        if x1 > 6:
            out += [(x1 + 0.45, stall_top(x1) + 0.32), (x1 + 0.55, stall_top(x1) + 0.7)]
        # The upper sheet's fold lies outside the lower one's too.
        return [(px - (lift if px < -8.3 else 0.0), py + lift) for px, py in out]
    add(mp.bent("stall_roof0", section(8.1, 0.10), STALL_Z0, 24.0, m["old"], 0.42))
    add(mp.bent("stall_roof1", section(8.3, 0.52), 21.4, 27.7, m["slate"], 0.42))
    for z in (22.2, 26.8):
        add(mp.nails(f"roof_bolts{z}", [(x, stall_top(x) + 0.54, z) for x in (-6.8, -2.4, 2.0, 6.6)], (-0.23, 1, 0), m["dark"], 0.26, 0.2))
    # The right flank.
    for k, (y, h, z0, z1) in enumerate(((5.1, 1.5, 18.6, 34.5), (6.95, 1.35, 19.0, 34.0))):
        add(mp.timber(f"slat{k}", (-STALL_X - 0.75, y, z0), (-STALL_X - 0.72, y - 0.1, z1), 0.5, h, m["timber"], rough=0.04))
        add(mp.nails(f"slat_nails{k}", [(-STALL_X - 1.0, y + dy, z) for z in (19.5, 33.2) for dy in (-0.35, 0.35)], (-1, 0, 0), m["dark"], 0.2, 0.14))
    add(mp.sheet("flank_sheet", (-STALL_X - 1.18, 8.6, 19.3), Z, DOWN, 6.0, 4.6, m["dull"], 0.36, lift=lambda u, v: 0.3 * v))
    for z in (20.6, 24.0):
        add(mp.flat(f"flank_strap{z}", [(-STALL_X - 1.42, 7.3, z), (-STALL_X - 1.46, 8.7, z), (-STALL_X - 0.62, 10.2, z), (-STALL_X - 0.6, 11.0, z)], 0.7, 0.2, m["dark"]))
        add(mp.nails(f"flank_nails{z}", [(-STALL_X - 1.52, 7.65 + 0.6 * k, z) for k in (0, 1)], (-1, 0, 0), m["steel"], 0.17, 0.13))


def cooler(m, parts):
    """The water tank that cools the engine, hung crooked before the stall in two irons, its coil outside round its right corner; a filler with its lid,
    the hoses to the engine. It stands to the left, out of the driver's sight."""
    local = []
    add = local.append
    w, h, d = 4.5, 8.3, 1.55
    r = 0.7

    def loop(grow, y):
        out = []
        for cx, cz, a0 in ((w - r, d - r, 0), (-w + r, d - r, 90), (-w + r, -d + r, 180), (w - r, -d + r, 270)):
            for k in range(4):
                a = math.radians(a0 + 30 * k)
                out.append((cx + (r + grow) * math.cos(a), y, cz + (r + grow) * math.sin(a)))
        return out

    levels = [(0.0, -0.25), (0.25, 0.0), (1.2, 0.05), (2.6, 0.22), (4.1, 0.26), (5.6, 0.22), (7.0, 0.05), (7.9, 0.0), (h, -0.02)]
    add(fk.capped("cooler", [loop(g, y) for y, g in levels], m["iron"]))
    for y in (1.2, 7.0):
        add(mp.flat(f"cooler_band{y}", loop(0.2, y), 0.9, 0.36, m["dark"], Y, closed=True))
        add(mp.nails(f"cooler_studs{y}", [(x, y, d + 0.4) for x in (-3.4, 3.4)], Z, m["steel"], 0.24, 0.2))
    add(box("cooler_lid", (-w - 0.25, h - 0.1, -d - 0.25), (w + 0.25, h + 0.32, d + 0.25), m["dark"], 0.12))
    add(cylinder("filler", (-2.2, h + 0.75, 0.1), 1.0, 1.1, m["iron"], axis="y", segments=14, bevel=0.1))
    add(cylinder("filler_lid", (-2.2, h + 1.45, 0.1), 1.3, 0.4, m["steel"], axis="y", segments=14, bevel=0.12))
    add(box("filler_grip", (-3.0, h + 1.6, -0.1), (-1.4, h + 1.95, 0.3), m["dark"], 0.08))
    # The coil: out of the breast, to and fro round the right corner, back in; its clips. On the breast's other half a plate over a leak.
    z, x = d + 0.95, -w - 0.95
    way = [(0.1, 6.05, d - 0.4)]
    for k, y in enumerate((6.05, 4.8, 3.55, 2.3)):
        turn = [(0.1, y, z), (x, y, z), (x, y, -d + 0.1)]
        way += turn[::-1] if k % 2 else turn
    way.append((0.1, 2.3, d - 0.4))
    add(fk.pipe("coil", way, 0.46, m["steel"], bend=0.6, sides=8, steps=3))
    add(box("coil_iron", (-2.6, 1.7, d + 0.1), (-1.9, 6.7, z - 0.3), m["dark"], 0.05))
    add(box("coil_clip", (-2.6, 1.5, z + 0.36), (-1.9, 6.9, z + 0.58), m["dark"], 0.05))
    add(mp.nails("coil_bolts", [(-2.25, y, z + 0.58) for y in (6.65, 5.42, 4.17, 2.92, 1.75)], Z, m["steel"], 0.2, 0.16))
    add(mp.sheet("cooler_patch", (0.95, 6.2, d + 0.36), (1, -0.06, 0), (-0.06, -1, 0), 3.1, 3.4, m["dun"], 0.2, jag=0.1, warp=0.05, nx=2, ny=2))
    add(mp.nails("cooler_patch_nails", [(0.95 + dx, 6.2 - dy, d + 0.4) for dx, dy in ((0.4, 0.45), (2.7, 0.6), (0.2, 2.9), (2.5, 3.1), (1.5, 0.5), (1.4, 3.0))], Z, m["dark"], 0.17, 0.14))
    parts += mp.moved(local, (1.9, 4.35, 35.5), roll=-7.0, pitch=2.5, yaw=2.0)
    add = parts.append
    # Its bed: a hewn beam over the rails and a wedge under the side it has sunk to.
    add(mp.timber("cooler_bed", (-6.6, 3.6, 35.7), (7.6, 3.6, 35.5), 1.7, 1.2, m["beam"]))
    add(hull("cooler_wedge", [(-2.9, 4.15, zz) for zz in (34.4, 36.6)] + [(0.8, 4.15, zz) for zz in (34.4, 36.6)] + [(-2.9, 4.65, zz) for zz in (34.4, 36.6)], m["timber"], 0.05))
    for x in (-3.4, 6.9):
        top = stall_top(x) - 0.4
        add(mp.flat(f"cooler_stay{x}", [(x, top, 33.4), (x + 0.2, top + 0.1, 34.3), (x + 0.35, 10.9 + (0.45 if x < 0 else -0.45), 34.4)], 0.6, 0.22, m["dark"], X))
    # The hoses: the hot water from the engine's top to the tank's, the cold one low into its front.
    add(fk.pipe("hose_top", [(0.7, 8.9, 28.8), (0.9, 9.6, 30.9), (1.2, 10.3, 33.0), (1.6, 10.2, 34.8)], 0.62, m["hose"], bend=1.6, sides=10))
    add(fk.pipe("hose_low", [(-0.9, 4.7, 29.0), (-0.9, 4.9, 31.6), (-0.6, 5.6, 33.0), (-0.4, 5.7, 34.8)], 0.55, m["hose"], bend=1.4, sides=10))


def bumper(m, add):
    """The bumper: a beam hewn out of one trunk, in two irons round it from the rails' ends; a ring to be towed by; the lantern on its crooked
    pole, lashed to the beam; the lamp on the end of the stall's left pole."""
    y, z = 0.25, NOSE_Z - 0.75
    add(mp.timber("bumper", (-12.6, y - 0.25, z - 0.3), (12.5, y - 0.1, z - 0.2), 2.6, 2.75, m["beam"], chamfer=0.55, rough=0.045, bow=0.45, ends=0.3, steps=9, shade=(0.9, 1.0)))
    for side in (-1, 1):
        x = side * RAIL_X
        add(mp.flat(f"bumper_iron{side}", [(x, y + 1.95, 35.4), (x, y + 1.95, z + 1.05), (x, y + 1.5, z + 1.62), (x, y - 1.05, z + 1.62), (x, y - 1.5, z + 1.05), (x, y - 1.5, 36.0)], 1.25, 0.32, m["dark"], X))
        add(mp.nails(f"bumper_bolts{side}", [(x, y + dy, z + 1.78) for dy in (-0.75, 1.0)], Z, m["steel"], 0.3, 0.26))
    add(box("tow_eye", (7.9, y - 0.45, z + 1.1), (8.6, y + 0.45, z + 1.75), m["dark"], 0.08))
    add(torus("tow_ring", (8.25, y - 0.75, z + 1.85), 0.85, 0.22, m["steel"], axis="x", segments=14))
    # The lantern.
    lx, ly, lz = LANTERN
    add(mp.wrap("lantern_lashing", (-10.9, y - 0.2, z - 0.55), X, Y, (1.42, 1.62), 7, 0.17, m["rope"]))
    add(mp.pole("lantern_pole", [(-10.95, y - 2.4, z - 1.95), (-11.1, 5.2, z - 1.5), (-10.75, 9.4, z - 0.5), (-10.9, 12.9, z + 0.4), (-10.3, 14.1, z + 1.6), (lx, 14.0, lz)], 0.34, m["beam"], bend=1.6, sides=7, steps=3))
    lantern(add, "lantern", (lx, 13.75, lz), m, 1.45)
    # The lamp: a deep box of sheet with a hood, on an iron foot strapped to the end of the stall's left pole, clear over the cooler.
    x, y, z = LAMP
    add(mp.flat("lamp_foot", [(x, y - 1.3, z - 3.0), (x, y - 1.3, z - 0.1)], 1.0, 0.28, m["dark"], X))
    add(mp.flat("lamp_strap", [(x - 0.62, y - 2.7, z - 1.9), (x - 0.62, y - 1.2, z - 1.9), (x + 0.62, y - 1.2, z - 1.9), (x + 0.62, y - 2.7, z - 1.9)], 0.7, 0.18, m["dark"]))
    add(fk.sweep("lamp", [(x, y, z - 2.3), (x, y, z)], [(-1.15, -1.15), (1.15, -1.15), (1.15, 1.15), (-1.15, 1.15)], m["iron"], up=Y, edge=0.12))
    add(box("lamp_glass", (x - 0.85, y - 0.85, z - 0.1), (x + 0.85, y + 0.85, z + 0.06), m["lens"], 0.04))
    add(mp.sheet("lamp_hood", (x - 1.35, y + 1.4, z - 2.4), X, (0, -0.1, 1), 2.7, 3.5, m["dull"], 0.2, jag=0.05, nx=2, ny=2))
    add(box("lamp_bar", (x - 0.14, y - 1.1, z + 0.05), (x + 0.14, y + 1.1, z + 0.3), m["dark"], 0.03))


def lantern(add, name, at, m, size=1.0):
    """A lantern hanging at a point: a cap, four thin posts round the light, a foot."""
    x, y, z = at
    s = 0.62 * size
    add(cylinder(f"{name}_cap", (x, y - 0.5 * size, z), 0.95 * size, 0.35 * size, m["dark"], axis="y", segments=8, bevel=0.08))
    add(cylinder(f"{name}_chimney", (x, y - 0.25 * size, z), 0.45 * size, 0.4 * size, m["dark"], axis="y", segments=8, bevel=0.05))
    add(cylinder(f"{name}_light", (x, y - 1.5 * size, z), 0.5 * size, 1.5 * size, m["amber"], axis="y", segments=8, bevel=0.05))
    for i, (dx, dz) in enumerate(((-s, -s), (s, -s), (-s, s), (s, s))):
        add(tube(f"{name}_post{i}", [(x + dx, y - 0.6 * size, z + dz), (x + dx, y - 2.4 * size, z + dz)], 0.11 * size, m["dark"], sides=4))
    add(cylinder(f"{name}_foot", (x, y - 2.45 * size, z), 0.9 * size, 0.28 * size, m["dark"], axis="y", segments=8, bevel=0.05))
    add(tube(f"{name}_ring", [(x, y - 0.35 * size, z), (x, y + 0.35, z)], 0.1 * size, m["dark"], sides=4))


def wall(name, side, z0, z1, top, bottom, mat, lift=0.0, **more):
    """A sheet of a side wall from z0 to z1 and from top down to bottom, nailed on the posts of that side, lifted off them by lift."""
    x = side * (POST_X + 1.05 + lift)
    return mp.sheet(name, (x, top, z1 if side > 0 else z0), (0, 0, -side), DOWN, z1 - z0, top - bottom, mat, **more)


def cab(m, add):
    """The hut: four hewn posts on two sills, beams halved over them with their ends left on, hand-cut sheets lapped outside; ahead a slit before the
    driver and an opening with a board shutter before the others; on either side a low door on strap hinges, the left one under a plate propped out on
    a stick, the right one under a hide rolled up along the eaves; a hatch in the back."""
    wood, beam, dull, dun = m["timber"], m["beam"], m["dull"], m["dun"]
    # The frame. The posts' heads stand over the roof: the load's ropes are made fast to them.
    for z in (4.4, 15.6):
        add(mp.timber(f"bearer{z}", (-11.3, 2.55, z), (11.3, 2.55, z), 1.3, 1.3, beam))
    for side in (-1, 1):
        add(mp.timber(f"sill{side}", (side * POST_X, 3.45, 1.45), (side * POST_X, 3.45, 18.9), 1.35, 1.35, beam))
        add(mp.timber(f"plate{side}", (side * POST_X, 18.7, 1.4), (side * POST_X, 18.75, 19.7), 1.1, 1.1, beam))
        for z, top in ((POST_BACK, 21.5 - 0.3 * side), (POST_FRONT, 21.7 + 0.2 * side)):
            add(mp.timber(f"post{side}{z}", (side * POST_X, 3.9, z), (side * (POST_X - 0.1), top, z + 0.05), 1.3, 1.3, beam, up=Z, ends=0.25))
        add(mp.timber(f"door_post{side}", (side * (POST_X + 0.05), 4.0, 7.2), (side * (POST_X + 0.05), 18.3, 7.2), 0.95, 1.0, beam, up=Z))
    # The front one a little lower: level with it, the roof's sheets would flicker against its top.
    for i, (y, z) in enumerate(((19.35, POST_BACK - 0.1), (19.25, POST_FRONT + 0.25))):
        add(mp.timber(f"beam{i}", (-12.0, y, z), (12.1, y - 0.05, z), 1.15, 1.1, beam, bow=0.15))
    add(box("cab_floor", (-9.3, CAB_FLOOR - 0.8, 2.3), (9.3, CAB_FLOOR, 17.7), wood, 0.05))
    # The roof: five sheets from back to front, every other one over its neighbours.
    for i in range(5):
        lift = 0.0 if i % 2 else 0.24
        add(mp.sheet(f"roof{i}", (-10.8 + i * 4.24, 20.0 + lift, 1.0 + 0.25 * (i % 3)), X, Z, 4.75, 17.9 - 0.3 * (i % 2), (dun, m["old"], m["old"], dun, m["old"])[i], 0.36, warp=0.14))

    # Ahead: boards and sheets up to the driver's slit and to the others' opening, a board over both, a post between them.
    front = CAB_FRONT
    mp.planks(add, "front_left", (7.4, 15.6, front + 0.15), DOWN, X, 12.3, 3.3, 2, wood, nailed=(0.7, 6.0, 11.4), iron=m["dark"])
    mp.planks(add, "front_right", (-10.7, 15.3, front + 0.15), DOWN, X, 12.0, 3.4, 2, wood, nailed=(0.7, 6.0, 11.2), iron=m["dark"])
    for name, x0, w, top, mat, lift in (("b", -7.5, 6.6, 15.45, dull, 0.26), ("c", -1.2, 4.9, 14.45, dun, 0.0), ("d", 3.4, 4.3, 14.9, m["iron"], 0.26)):
        add(mp.sheet(f"front_{name}", (x0, top, front + lift), X, DOWN, w, top - 3.3, mat))
    add(mp.timber("mullion", (-1.65, 11.5, POST_FRONT + 0.2), (-1.65, 19.0, POST_FRONT + 0.25), 1.1, 1.1, beam, up=Z))
    add(mp.timber("front_board", (-9.9, 18.35, front + 0.05), (10.0, 18.3, front + 0.05), 0.5, 1.05, wood, rough=0.03))
    for side, x0, x1, y in ((-1, -9.4, -2.0, 15.2), (1, -1.3, 5.0, 14.4)):
        add(mp.timber(f"front_ledge{side}", (x0, y, front + 0.02), (x1, y + 0.05, front + 0.02), 1.3, 0.7, wood, rough=0.02))
    for k in range(2):
        y = 15.55 + k * 1.56
        add(mp.timber(f"shutter{k}", (4.3 + 0.1 * (k % 2), y, front + 0.72), (9.7 - 0.15 * (k % 2), y, front + 0.72), 0.42, 1.5, wood, rough=0.03, shade=(0.62, 0.85)))
    for x in (5.2, 8.8):
        add(mp.flat(f"shutter_iron{x}", [(x, 15.0, front + 1.02), (x, 17.7, front + 1.02)], 0.6, 0.2, m["dark"], X))
        add(mp.nails(f"shutter_nails{x}", [(x, 15.55 + k * 1.56, front + 1.13) for k in range(2)], Z, m["steel"], 0.17, 0.12))

    # The sides: behind the doors two lapped sheets, the doors, what closes the opening over them.
    for side in (-1, 1):
        add(wall(f"quarter_low{side}", side, 1.7, 7.5, 11.6, 2.7, dull))
        add(wall(f"quarter_top{side}", side, 1.9, 7.7, 18.5, 10.7, dun, 0.26))
        for k in range(5):
            z = 8.75 + k * 1.76
            add(mp.timber(f"door_board{side}{k}", (side * (POST_X + 0.72), 3.3 + mp.RNG.uniform(-0.2, 0.25), z), (side * (POST_X + 0.72), 11.9 + mp.RNG.uniform(-0.35, 0.35), z), 0.5, 1.7, wood, up=Z, rough=0.03, shade=(0.66, 0.95)))
        # Strap hinges off the front post, and a bolt of wood in a loop of rope behind.
        for y in (5.0, 10.4):
            add(mp.flat(f"hinge{side}{y}", [(side * (POST_X + 1.1), y, 17.7), (side * (POST_X + 1.12), y - 0.1, 10.2)], 0.75, 0.24, m["dark"], Y))
            add(cylinder(f"hinge_pin{side}{y}", (side * (POST_X + 1.15), y, 17.5), 0.38, 1.3, m["dark"], axis="y", segments=8, bevel=0.05))
            add(mp.nails(f"hinge_nails{side}{y}", [(side * (POST_X + 1.24), y - 0.02 * k, 15.8 - k * 1.76) for k in range(4)], (side, 0, 0), m["steel"], 0.18, 0.14))
        add(mp.timber(f"door_bolt{side}", (side * (POST_X + 1.25), 8.6, 11.0), (side * (POST_X + 1.25), 8.65, 6.7), 0.55, 0.65, wood, rough=0.04))
        add(mp.flat(f"bolt_loop{side}", [(side * (POST_X + 0.9), 8.1, 9.4), (side * (POST_X + 1.65), 8.1, 9.4), (side * (POST_X + 1.65), 9.15, 9.4), (side * (POST_X + 0.9), 9.15, 9.4)], 0.6, 0.18, m["dark"]))
        # The step, on two irons from the sill.
        for z in (8.9, 15.2):
            add(mp.flat(f"step_iron{side}{z}", [(side * (POST_X + 0.75), 3.4, z), (side * (POST_X + 0.85), -1.95, z), (side * 12.3, -1.95, z)], 0.8, 0.28, m["dark"]))
        add(mp.timber(f"step{side}", (side * 11.45, -1.5, 7.6), (side * 11.45, -1.55, 16.6), 2.1, 0.65, wood))
    # The left door's plate, and the one over its opening: hung from two hinges under the beam, propped out on a stick.
    add(mp.sheet("door_plate", (POST_X + 1.16, 9.9, 16.3), (0, 0, -1), DOWN, 5.6, 4.4, m["rust"], 0.3, warp=0.12))
    a = math.radians(33)
    reach, at = 4.5, (POST_X + 0.95, 18.35)
    low = (at[0] + reach * math.sin(a), at[1] - reach * math.cos(a))
    add(mp.sheet("flap", (at[0], at[1], 16.7), (0, 0, -1), (math.sin(a), -math.cos(a), 0), 8.9, reach, m["slate"], 0.4, warp=0.12))
    add(mp.flat("flap_batten", [(at[0] + 0.72 * (low[0] - at[0]) + 0.1, at[1] + 0.72 * (low[1] - at[1]) + 0.05, z) for z in (16.3, 8.2)], 0.8, 0.26, m["dark"], (math.sin(a), -math.cos(a), 0)))
    for z in (9.6, 15.0):
        add(mp.flat(f"flap_hinge{z}", [(POST_X + 0.6, 18.75, z), (at[0] + 0.2, at[1] + 0.25, z), (at[0] + 0.35 * (low[0] - at[0]) + 0.16, at[1] + 0.35 * (low[1] - at[1]) + 0.12, z)], 0.8, 0.22, m["dark"]))
    add(mp.pole("flap_stick", [(POST_X + 0.6, 12.1, 8.2), (low[0] - 0.35, low[1] + 0.2, 8.4)], 0.24, m["beam"], sides=6))
    # The right door's patch, and the hide rolled up under the beam.
    add(mp.sheet("door_patch", (-POST_X - 1.16, 11.0, 11.0), Z, DOWN, 5.4, 3.9, dun, 0.3, warp=0.12))
    roll = [(-0.72, 0.0), (-0.45, 0.55), (0.2, 0.72), (0.66, 0.3), (0.55, -0.45), (-0.1, -0.75)]
    add(fk.capped("side_hide", [[(-POST_X - 1.2 + px * (1 + 0.12 * math.sin(k * 2.1)), 18.7 + py * (1 + 0.1 * math.cos(k * 1.7)) - 0.12 * math.sin(math.pi * k / 7), 7.8 + k * 1.26) for px, py in roll] for k in range(8)], m["hide"]))
    for z in (9.4, 12.2, 15.1):
        add(mp.wrap(f"hide_tie{z}", (-POST_X - 0.72, 18.72, z), Z, X, (1.3, 0.78), 3, 0.11, m["rope"], corners=8))

    # The back: boards at its corners and lapped sheets between them, a hatch to look at the load.
    mp.planks(add, "back_left", (10.5, 18.4, 1.9), DOWN, (-1, 0, 0), 15.5, 5.2, 3, wood, nailed=(0.8, 7.5, 14.4), iron=m["dark"])
    mp.planks(add, "back_right", (-5.6, 18.3, 1.9), DOWN, (-1, 0, 0), 15.4, 5.0, 3, wood, nailed=(0.8, 7.5, 14.4), iron=m["dark"])
    for k, (x1, w, top, mat, lift) in enumerate(((5.9, 4.4, 18.6, m["iron"], 0.24), (2.0, 4.5, 12.6, dun, 0.0), (-1.9, 4.2, 18.5, dull, 0.24))):
        add(mp.sheet(f"back{k}", (x1, top, 2.05 - lift), (-1, 0, 0), DOWN, w, top - 2.9, mat, 0.36))
    add(mp.timber("back_board", (-3.4, 17.3, 1.95), (3.4, 17.35, 1.95), 0.5, 1.9, wood))
    add(mp.timber("back_ledge", (-3.4, 12.7, 1.95), (3.4, 12.7, 1.95), 0.7, 0.7, wood))
    for k in range(2):
        add(mp.timber(f"back_shutter{k}", (-2.6, 13.75 + 1.4 * k, 1.75), (0.6, 13.75 + 1.4 * k, 1.75), 0.35, 1.34, wood, shade=(0.62, 0.8)))


def cab_inside(m, add):
    """Inside: a shelf of boards for a dash, the wheel, the gear stick, the pedals, and the bench for three."""
    wood = m["timber"]
    add(mp.timber("dash", (-9.0, BELT_Y - 0.2, 16.7), (9.0, BELT_Y - 0.2, 16.7), 1.7, 0.7, wood))
    add(mp.timber("dash_board", (-9.0, BELT_Y - 1.4, 17.1), (-2.2, BELT_Y - 1.4, 17.1), 0.5, 2.0, wood))
    dx = SEATS[0]
    # The wheel where the driving pose holds it (MadBeepMod's driver's seat point).
    steering_wheel(add, (dx, CAB_FLOOR, SEAT_Z - 1.5), 2.2, 0.22, m["dark"], m["dark"], 16.6, column_radius=0.28)
    for i, x in enumerate((dx - 1.9, dx + 1.6)):
        add(hull(f"pedal{i}", [(x + sx * 0.6, y, z + dz) for sx in (-1, 1) for (y, z) in ((CAB_FLOOR + 0.1, 16.7), (CAB_FLOOR + 1.5, 17.3)) for dz in (0, 0.3)], m["dark"], 0.05))
    add(tube("gear", [(-2.6, CAB_FLOOR, 12.5), (-2.8, CAB_FLOOR + 5.5, 11.6)], 0.17, m["dark"]))
    add(cylinder("knob", (-2.8, CAB_FLOOR + 5.8, 11.6), 0.42, 0.65, wood, axis="y", segments=10, bevel=0.15))
    add(box("bench_base", (-8.8, CAB_FLOOR, SEAT_Z - 2.0), (8.8, SEAT_TOP - 1.2, SEAT_Z + 1.8), wood, 0.08))
    for i, x in enumerate(SEATS):
        add(box(f"cushion{i}", (x - 2.9, SEAT_TOP - 1.2, SEAT_Z - 2.4), (x + 2.9, SEAT_TOP, SEAT_Z + 2.4), m["hide"], 0.35))
    for k in range(3):
        lean = (SEAT_TOP - 0.1 + 2.1 * k, SEAT_Z - 2.55 - 0.2 * k)
        add(mp.timber(f"bench_back{k}", (-8.9, lean[0] + 1.0, lean[1]), (8.9, lean[0] + 1.0, lean[1]), 0.5, 2.0, wood, up=(0, 1, -0.1)))
    add(hull("bench_pad", [(x, y, z) for x in (-8.4, 8.4) for (y, z) in ((SEAT_TOP + 0.3, SEAT_Z - 2.3), (SEAT_TOP + 5.6, SEAT_Z - 2.75), (SEAT_TOP + 0.3, SEAT_Z - 1.85), (SEAT_TOP + 5.6, SEAT_Z - 2.3))], m["hide"], 0.2))


def awning(m, add):
    """The awning: a sail laid over the roof's front under the rolled tent that holds it, drawn over a spar on two crooked poles and laced round it, a short
    hem left hanging; high enough that the driver sees out under it."""
    spar_z, spar_y = 23.2, 19.1
    for side, foot in ((-1, (-8.6, 12.6, 18.9)), (1, (8.3, 14.6, 18.9))):
        head = (side * 9.7, spar_y - 0.25 - 0.1 * side, spar_z)
        mid = ((foot[0] + head[0]) / 2 + side * 0.5, (foot[1] + head[1]) / 2 - 0.5, (foot[2] + head[2]) / 2 + 0.35)
        add(mp.pole(f"awning_pole{side}", [foot, mid, (head[0] + side * 0.1, head[1] - 0.1, head[2] + 0.55)], 0.32, m["beam"], bend=1.8, sides=7))
        add(mp.wrap(f"awning_tie{side}", (head[0] + side * 0.7, head[1] + 0.05, head[2] + 0.2), X, Y, (0.42, 0.62), 4, 0.12, m["rope"], corners=8))
    add(mp.pole("spar", [(-11.7, spar_y - 0.1, spar_z - 0.2), (-4.0, spar_y - 0.18, spar_z), (4.5, spar_y, spar_z + 0.1), (11.5, spar_y - 0.15, spar_z - 0.15)], 0.36, m["beam"], bend=3.0, sides=7))
    # Along (z, height, slack): over the roof, the beam, down to the spar, over it, the hem.
    way = [(14.4, 20.7, 0.0), (16.2, 20.8, 0.0), (17.9, 20.8, 0.05), (19.1, 20.72, 0.1), (20.4, 20.15, 0.5), (21.8, 19.72, 0.5), (22.8, 19.62, 0.1), (23.35, 19.6, 0.0), (23.8, 19.25, 0.0), (23.92, 18.6, 0.05), (24.0, 18.05, 0.1)]
    n = 14

    def at(u, j):
        """The sail's upper face, u across (0..1), j along the way."""
        k = min(int(j), len(way) - 2)
        z, y, slack = (a + (b - a) * (j - k) for a, b in zip(way[k], way[k + 1]))
        fold = math.sin(u * math.pi * 5 + 0.8 * math.sin(u * 9)) * (0.05 + 0.24 * slack)
        sag = slack * 0.6 * (1 - (2 * u - 1) ** 2)
        rough = 0.16 * noise.noise(Vector((u * 5.3, j * 0.8, 4.2)))
        hem = max(0.0, j - 8) / 2
        y += -sag + fold * (1 - hem) + (rough if j > 3 else 0.3 * rough) - hem * (0.35 * noise.noise(Vector((u * 5.5, 1.7, 0.4))) + 0.1)
        z += hem * (0.32 * math.sin(u * math.pi * 6 + 1.0) + rough)
        return (-10.7 + 21.3 * u) * (1 - 0.03 * slack - 0.012 * hem) + 0.15 * noise.noise(Vector((j * 1.3, 8 if u < 0.5 else 3, 1))), y, z

    sail = fk.grid("sail", [[at(i / n, j) for i in range(n + 1)] for j in range(len(way))], m["cloth"], 0.16, outward=(0, 5, 14))
    mp.vary(sail, mp.RNG, (0.96, 1.0))
    add(sail)
    # A patch of the tent's canvas sewn on it.
    patch = [[tuple(Vector(at(0.62 + 0.035 * i + 0.004 * j, 3.1 + 0.62 * j)) + Vector((0, 0.09, 0.05))) for i in range(6)] for j in range(5)]
    add(fk.grid("sail_patch", patch, m["canvas"], 0.05, outward=(0, 5, 14)))
    # The lacing: one thin line round and round the spar, through the sail.
    lace = []
    for k in range(8 * 9 + 1):
        u, a = 0.03 + 0.94 * k / 72, math.tau * k / 8
        x, y, z = at(u, 7)
        lace.append((x, y - 0.5 + 0.62 * math.cos(a), spar_z + 0.08 + 0.58 * math.sin(a)))
    add(mp.rope("lacing", lace, 0.09, m["rope"], bend=0.0, sides=4, steps=1))


def pack(m, add):
    """The household on the roof, three things: the tent rolled round its poles across the front, a chest and a water cask behind it on two runners, all
    roped down from beam to beam, the ropes taut over their edges."""
    top = 20.25
    wood = m["timber"]
    for i, z in enumerate((4.6, 11.6)):
        add(mp.timber(f"runner{i}", (-10.6, top + 0.45, z), (10.7, top + 0.45, z + 0.1), 0.95, 0.85, m["beam"]))
    y = top + 0.88
    # The chest: boards round a frame, two irons round it, a lid that laps over.
    x0, x1, z0, z1, h = -9.1, 0.7, 4.0, 11.2, 4.0
    for k in range(3):
        yy = y + 0.66 + k * 1.3
        for z in (z0 + 0.25, z1 - 0.25):
            add(mp.timber(f"chest_long{k}{z}", (x0, yy, z), (x1, yy, z), 0.5, 1.26, wood, rough=0.02, shade=(0.72, 0.95)))
        for x in (x0 + 0.25, x1 - 0.25):
            add(mp.timber(f"chest_end{k}{x}", (x, yy, z0 + 0.4), (x, yy, z1 - 0.4), 0.5, 1.26, wood, rough=0.02, shade=(0.72, 0.95)))
    for k in range(4):
        zz = z0 + 0.85 + k * (z1 - z0 - 1.7) / 3
        add(mp.timber(f"chest_lid{k}", (x0 - 0.3, y + h + 0.12, zz), (x1 + 0.3, y + h + 0.12, zz), (z1 - z0) / 4 + 0.08, 0.5, wood, rough=0.02, shade=(0.8, 1.0)))
    for x in (x0 + 2.1, x1 - 2.1):
        add(mp.flat(f"chest_iron{x}", [(x, y + 0.1, z1 + 0.12), (x, y + h + 0.47, z1 + 0.3), (x, y + h + 0.47, z0 - 0.3), (x, y + 0.1, z0 - 0.12)], 0.8, 0.2, m["dark"], X))
        add(mp.nails(f"chest_nails{x}", [(x, y + 0.7 + 1.3 * k, z1 + 0.25) for k in range(3)], Z, m["steel"], 0.17, 0.12))
    # The cask, lying in two chocks.
    cx, cr = 4.55, 2.45
    cy, cz = y + cr + 0.1, 7.6
    add(fk.revolve("cask", (cx, cy, cz), Z, [(-4.3, 1.75), (-4.25, 2.05), (-2.8, 2.32), (-1.2, 2.45), (1.2, 2.45), (2.8, 2.32), (4.25, 2.05), (4.3, 1.75)], m["staves"], segments=20))
    for dz, r in ((-3.75, 2.2), (-1.55, 2.46), (1.55, 2.46), (3.75, 2.2)):
        add(fk.revolve(f"cask_hoop{dz}", (cx, cy, cz + dz), Z, [(-0.32, r - 0.08), (-0.32, r + 0.1), (0.32, r + 0.1), (0.32, r - 0.08)], m["dark"], segments=20))
    for z in (4.6, 11.6):
        for s in (-1, 1):
            add(hull(f"chock{z}{s}", [(cx + s * 0.75, y - 0.1, z + dz) for dz in (-0.45, 0.45)] + [(cx + s * 2.6, y - 0.1, z + dz) for dz in (-0.45, 0.45)] + [(cx + s * 2.35, y + 1.25, z + dz) for dz in (-0.45, 0.45)], wood, 0.05))
    add(cylinder("bung", (cx + 0.3, cy + 2.45, cz + 0.4), 0.42, 0.5, wood, axis="y", segments=8, bevel=0.05))
    # The tent, a canvas rolled up round its poles, sagging a little over the roof's sheets.
    ty, tz, tr = top + 1.72, 15.1, 1.55
    rows, k_n = [], 14
    for k in range(k_n + 1):
        u = k / k_n
        x = -8.9 + 17.6 * u
        tied = min(abs(x - b) for b in (-6.0, 0.1, 5.9))
        r = tr * (1.0 - 0.13 * math.exp(-(tied / 0.55) ** 2) - (0.16 if k in (0, k_n) else 0.0))
        rows.append([(x, ty + 0.12 * math.sin(u * 5) + r * (1 + 0.09 * noise.noise(Vector((a * 1.3, u * 5, 2)))) * math.sin(a), tz + r * (1.05 + 0.09 * noise.noise(Vector((a * 1.7, u * 5, 9)))) * math.cos(a))
                     for a in (math.tau * i / 14 for i in range(14))])
    add(fk.capped("tent", rows, m["canvas"]))
    for dy, dz, a, b in ((0.2, 0.35, -10.6, 10.0), (-0.35, -0.3, -9.9, 10.7)):
        add(mp.pole(f"tent_pole{dy}", [(a, ty + dy, tz + dz), (0, ty + dy + 0.1, tz + dz), (b, ty + dy - 0.05, tz + dz)], 0.3, m["beam"], sides=6))
    for i, x in enumerate((-6.0, 0.1, 5.9)):
        add(mp.wrap(f"tent_tie{i}", (x, ty + 0.03, tz), X, Y, (tr * 0.93, tr * 0.98), 4, 0.12, m["rope"], corners=12))
    # The ropes across, from beam end to beam end.
    r = 0.14
    corners = [(x0 - 0.3 - r, y + h + 0.4 + r), (x1 + 0.3 + r, y + h + 0.4 + r)]
    for i, z in enumerate((6.6, 9.3)):
        way = mp.taut((-10.9, 19.2), (11.0, 19.2), corners + mp.ring((cx, cy), 2.46 + r, 18))
        add(mp.rope(f"rope_across{i}", [(px, py, z + 0.25 * math.sin(px * 0.4 + i)) for px, py in way], r, m["rope"], bend=0.5))
        for side in (-1, 1):
            add(mp.wrap(f"rope_end{i}{side}", (side * 9.7, 18.75, z), Z, X, (0.62, 0.62), 4, r * 0.85, m["rope"]))
    # The ropes along, from the front beam over the tent, the chest or the cask, to the back one.
    for i, x in enumerate((-4.6, cx)):
        over = mp.ring((tz, ty), tr + r, 16) + ([(z1 + 0.3, y + h + 0.4 + r), (z0 - 0.3, y + h + 0.4 + r)] if i == 0 else [(cz + dz, cy + rr + r + 0.1) for dz, rr in ((-4.2, 2.05), (-1.2, 2.45), (1.2, 2.45), (4.2, 2.05))])
        way = mp.taut((POST_BACK - 0.85, 19.5), (POST_FRONT + 1.0, 19.5), over)
        add(mp.rope(f"rope_along{i}", [(x + 0.15 * math.sin(pz * 0.5), py + 0.16, pz) for pz, py in way], r, m["rope"], bend=0.5))
        for z in (POST_BACK - 0.1, POST_FRONT + 0.25):
            add(mp.wrap(f"rope_foot{i}{z}", (x, 19.35, z), X, Y, (0.6, 0.62), 4, r * 0.85, m["rope"]))


def exhaust(m, add):
    """The exhaust: a cast box beside either row of ports, into which every engine's manifold opens, a pipe across behind the engine and along the left
    rail through a pot under the cab, and up the cab's back corner as a stovepipe with a hat."""
    for side in (-1, 1):
        add(hull(f"exhaust_box{side}", [(side * px, py, pz) for px in (3.1, 4.8) for (py, pz) in ((4.3, 21.7), (4.3, 23.2), (6.1, 21.7), (5.9, 23.4))], m["soot"], 0.18))
    add(fk.pipe("exhaust_across", [(-3.9, 5.3, 21.9), (-3.9, 6.5, 21.2), (3.9, 6.5, 21.2), (3.9, 5.3, 21.9)], 0.42, m["soot"], sides=8))
    add(fk.pipe("exhaust_pipe", [(4.6, 5.0, 22.4), (5.75, 4.6, 22.0), (5.8, 1.1, 21.2), (5.8, 1.0, 2.6), (STACK_X, 1.0, STACK_Z), (STACK_X, 10.0, STACK_Z), (STACK_X + 0.12, 17.0, STACK_Z - 0.05), (STACK_X - 0.05, STACK_TOP - 0.6, STACK_Z)],
                    0.5, m["soot"], bend=1.2, sides=10))
    add(fk.revolve("muffler", (5.95, 0.9, 10.2), Z, [(-3.4, 0.55), (-3.0, 1.05), (3.0, 1.05), (3.4, 0.55)], m["rust"], segments=14))
    for y in (7.5, 14.0, 20.6):
        add(cylinder(f"stack_joint{y}", (STACK_X + 0.06, y, STACK_Z), 0.64, 0.5, m["soot"], axis="y", segments=12, bevel=0.06))
    for y in (9.5, 17.9):
        add(mp.flat(f"stack_clamp{y}", [(STACK_X - 0.95, y, 2.0), (STACK_X - 0.75, y, 0.75), (STACK_X + 0.8, y, 0.75), (STACK_X + 1.0, y, 2.0)], 0.6, 0.18, m["dark"], Y))
    x = STACK_X - 0.05
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        add(tube(f"hat_leg{a}", [(x + 0.45 * c, STACK_TOP - 0.9, STACK_Z + 0.45 * s), (x + 0.6 * c, STACK_TOP + 0.35, STACK_Z + 0.6 * s)], 0.09, m["dark"], sides=4))
    add(fk.revolve("hat", (x, STACK_TOP + 0.15, STACK_Z), (0.08, 1, 0.05), [(0.0, 1.15), (0.1, 1.2), (0.85, 0.15), (0.9, 0.05)], m["soot"], segments=14))


def rear(m, add):
    """The back of the frame: a hewn beam under it on two irons, the hitch."""
    add(mp.timber("underrun", (-10.4, -1.95, TAIL_Z + 0.1), (10.3, -1.9, TAIL_Z + 0.1), 1.35, 1.6, m["beam"], ends=0.25))
    for side in (-1, 1):
        add(mp.flat(f"underrun_iron{side}", [(side * RAIL_X, 2.2, TAIL_Z - 0.2), (side * RAIL_X, 0.4, TAIL_Z - 0.3), (side * RAIL_X, -1.1, TAIL_Z - 0.78), (side * RAIL_X, -2.95, TAIL_Z - 0.78), (side * RAIL_X, -2.95, TAIL_Z + 1.2)], 1.0, 0.3, m["dark"], X))
    add(box("hitch", (-1.1, 0.1, TAIL_Z - 0.9), (1.1, 1.9, TAIL_Z + 0.4), m["dark"], 0.1))
    add(torus("pintle", (0, 0.95, TAIL_Z - 1.35), 0.75, 0.24, m["steel"], axis="y", segments=12))


# --- the axles ----------------------------------------------------------------------------------------------------------------------------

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
                add(box(f"block{side}{z}", (side * RAIL_X - 0.55, y - 0.5, z - 1.2), (side * RAIL_X + 0.55, 0.0, z + 1.2), m["steel"], 0.05))
            shocks = ((1.4, 0.32), (-1.4, 0.32)) if lifted else ((1.4, 0.3),)
            for dz, r in shocks:
                # The rear ones stand inboard of the rails: the twin wheels fill the space outside them.
                tx, bx = (RAIL_X + 1.0, RAIL_X + 2.2) if z == FRONT_Z else (RAIL_X - 1.0, RAIL_X - 1.5)
                top, bottom = (side * tx, 2.4, z + dz), (side * bx, y, z + dz * 0.6)
                add(tube(f"shock{side}{z}{dz}", [(top[0], 2.3, top[2]), bottom], r, m["dark"]))          # its end a little inside the body's
                add(tube(f"shock_body{side}{z}{dz}", [top, ((top[0] + bottom[0]) / 2, (top[1] + y) / 2 + 0.3, z + dz * 0.8)], r + 0.2,
                         m["rust"] if lifted else m["steel"]))
    tz = 4.0
    add(box("transfer", (-1.4, y + 0.2, tz - 1.6), (1.4, 1.0, tz + 1.6), m["dark"], 0.15))
    add(tube("shaft_front", [(0, y + 0.8, tz + 1.6), (0, y, FRONT_Z - 1.0)], 0.4, m["dark"]))
    add(tube("shaft_rear", [(0, y + 0.8, tz - 1.6), (0, y, REAR_Z + 1.0)], 0.45, m["dark"]))
    add(tube("shaft_in", [(0, 1.5, 22.0), (0, y + 1.2, tz + 1.4)], 0.45, m["dark"]))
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
        parts.append(torus(f"rim{tag}{side}", (x, 0, 0), 3.0, 0.3, m["rust"], axis="x", segments=28))
        parts.append(cylinder(f"disc{tag}{side}", (dx + side * (width / 2 - 0.5), 0, 0), 2.9, 0.4, m["rust"], axis="x", segments=28, bevel=0.1))
        parts.append(cylinder(f"hub{tag}{side}", (x, 0, 0), 1.2, 0.9, m["dark"], axis="x", segments=14, bevel=0.15))
        for i in range(6):
            a = 2 * math.pi * i / 6
            parts.append(cylinder(f"hole{tag}{side}{i}", (dx + side * (width / 2 - 0.3), math.cos(a) * 2.0, math.sin(a) * 2.0), 0.5, 0.12,
                                  m["dark"], axis="x", segments=10, bevel=0.0))
            b = a + math.pi / 6
            parts.append(cylinder(f"stud{tag}{side}{i}", (dx + side * (width / 2 + 0.2), math.cos(b) * 0.9, math.sin(b) * 0.9), 0.17, 0.4,
                                  m["steel"], axis="x", segments=6, bevel=0.0))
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
        # Dark hewn beams and lighter boards, dull iron and dun paint worn through, tan canvas; one sheet of slate on the stall, one over the door,
        # one of rust on it. Out of textures that hardly shine: the sky turns shiny ones blue.
        "beam": tiled_material("Beam", "OldTimber_DIF.dds", 22, "OldTimber_NML.dds", rough=0.95, tint=(0.63, 0.56, 0.467)),
        "timber": tiled_material("Timber", "OldTimber_DIF.dds", 20, "OldTimber_NML.dds", rough=0.95, tint=(0.745, 0.663, 0.556)),
        "staves": tiled_material("Staves", "OldTimber_DIF.dds", 17, "OldTimber_NML.dds", rough=0.95, tint=(0.575, 0.515, 0.43)),
        "iron": tiled_material("Iron", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.85, metal=0.3, tint=(0.307, 0.28, 0.279)),
        "dull": tiled_material("Dull", "armour.png", 17, own=True, rough=0.95, tint=(0.565, 0.492, 0.425)),
        "dun": tiled_material("Dun", "Scratch_C_82.dds", 18, "Corrosion_C_12_n.dds", rough=0.85, metal=0.2, tint=(0.386, 0.339, 0.312)),
        "slate": tiled_material("Slate", "Scratch_C_13.dds", 28, "Scratch_C_13_n.dds", rough=0.85, metal=0.2, tint=(0.341, 0.342, 0.339)),
        "soot": tiled_material("Soot", "Corrosion_C_12.dds", 9, "Corrosion_C_12_n.dds", rough=0.85, metal=0.3, tint=(0.20, 0.17, 0.15)),
        "cloth": tiled_material("Cloth", "Tiling_Cloth_diffuse.dds", 15, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.485, 0.49, 0.475)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 11, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.433, 0.434, 0.41)),
        "hide": tiled_material("Hide", "Leatheresque_DIF.dds", 14, "Leatheresque_NML.dds", rough=0.95, tint=(0.60, 0.555, 0.58)),
        "hose": tiled_material("Hose", "Leatheresque_DIF.dds", 6, "Leatheresque_NML.dds", rough=0.95, tint=(0.40, 0.40, 0.47)),
        "lens": tiled_material("Lens", "engine.png", 30, own=True, rough=0.6, bump=False, tint=(0.95, 0.86, 0.66)),
        "old": tiled_material("Old", "armour.png", 22, own=True, rough=0.95, tint=(0.465, 0.402, 0.347)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 12, "Corrosion_C_12_n.dds", rough=0.85, metal=0.3, tint=(0.265, 0.228, 0.219)),
        "steel": tiled_material("Steel", "Corrosion_C_12.dds", 9, "Corrosion_C_12_n.dds", rough=0.8, metal=0.3, tint=(0.376, 0.353, 0.359)),
        "dark": tiled_material("Dark", "wall02.dds", 12, "wall02_n.dds", rough=0.85, metal=0.3, tint=(0.95, 0.88, 0.82)),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.467, 0.456, 0.45)),
        "amber": tiled_material("Amber", "engine.png", 30, own=True, rough=0.6, bump=False, tint=(0.85, 0.58, 0.26)),
        # Only the picture's wheels.
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.6, 0.6, 0.6)),
    }
    body = join("body", build_body(m))
    bake_vertex_ao(body)
    # Dust and wear from the ground up, and a little rust coming through the painted sheets and running from their nails.
    worn = fk.stain(fk.grime(-8, 13, 0.64, 0.2, 8.0), [((11, 10.4, z), 1.6, 5.0) for z in (12.0, 16.0)] + [((-11, 10.4, z), 1.6, 5.0) for z in (12.0, 16.0)],
                    patches=0.13, size=8.0, colour=(0.90, 0.80, 0.71), only={"Slate"})
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_mule_body.mesh"), worn)
    # Not exported: the game draws build_tyres.py's tyres; these are the picture's and the preview's.
    wheel, twin = join("wheel", build_wheel(m)), join("wheel_twin", build_twin(m))
    for ob in (wheel, twin):
        bake_vertex_ao(ob)
    extras = {}
    for name, build in (("madbeep_mule_axles", lambda m: build_axles(m, False)), ("madbeep_mule_axles_lifted", lambda m: build_axles(m, True)),
                        ("madbeep_mule_cargo", bodies.covered_bed), ("madbeep_mule_bus", bodies.passenger_box), ("madbeep_mule_turrets", bodies.gun_platform),
                        ("madbeep_mule_tanker", bodies.fuel_tank),
                        ("madbeep_mule_armour_scrap", armour.scrap),
                        ("madbeep_mule_armour_plates", armour.plates), ("madbeep_mule_armour_skirts", armour.skirts)):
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
        # One preview per attachment (none, cargo, passengers, turrets, tank), the bare one lifted, and one per armour tier (the scrap
        # plates with the covered bed, the armour plates with the turrets).
        show_tints(m)
        render_setup()
        for label, shown, lifted in (("", None, False), ("-cargo", "madbeep_mule_cargo", False), ("-bus", "madbeep_mule_bus", False),
                                     ("-turrets", "madbeep_mule_turrets", False), ("-tanker", "madbeep_mule_tanker", False),
                                     ("-lifted", None, True),
                                     ("-scrap", ("madbeep_mule_armour_scrap", "madbeep_mule_cargo"), False),
                                     ("-plates", ("madbeep_mule_armour_plates", "madbeep_mule_armour_skirts", "madbeep_mule_turrets"), False)):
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
