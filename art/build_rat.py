"""Builds the post-apocalyptic buggy in Blender (headless) and writes the game meshes: two bucket seats side by side (the wheel on the
driver's side, -x) and behind them an empty bay for an attachment (the vehicle's Attachments: a trunk, two more seats, a turret), closed at
the back by a bulkhead before the engine; and the attachments' own meshes.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_rat.py -- <textures dir> <out dir> [--preview <png>]

Drawn as the barge is (blendkit's tiled export): the game's building textures and their normal maps tiled over the parts, ambient occlusion and
grime in the vertex colours; the seats' leather and the tyres are the mod's own textures (art/textures), with normal maps made from them.
Writes meitou_rat_body.mesh, meitou_rat_wheel.mesh, the attachments' meitou_rat_seats.mesh (the second row) and
meitou_rat_gunmount.mesh (the gunner's stool in the bay and the turret's platform over the engine), and meitou_rat.material.

Geometry is written in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle). The model is
drawn at the old 34-unit length and stretched (blendkit.stretch): the nose ahead of the dash forward by FRONT, the engine and the rear behind
the seats' hoop back by REAR, the cabin as it is; the box is 18 by 6 by 50, its wheels at (+-10, -3, +-19.5); wheel radius 4, width 3. The
bay runs from the hoop (z -5) to the bulkhead (z -18) over the floor (y -2), 15 across; the attachments' meshes are drawn where they sit, in
the vehicle's space (not stretched). Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (ARGS, OUT_DIR, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, preview, reset, stretch, strip,
                      tiled_material, torus, tube, write_tiled_materials)

WHEEL_RADIUS, WHEEL_WIDTH = 4.0, 3.0
BODY = "meitou_rat_body"
# The seats' middles across (x) and the driver's: two side by side with the driver at -x.
SEATS, DRIVER_X = [-3.4, 3.4], -3.4
SEAT_HALF = 2.6
# How far the nose (ahead of the dash, z 5) and the rear (behind the seats' hoop, z -10) are stretched out (units; the nose's is negative: a
# short bonnet, the front wheels brought back with it): the rear's length is the bay's.
FRONT, REAR = -4.0, 12.0
WHEEL_Z = 12 + (FRONT + REAR) / 2
# How far stretch moves the cabin (the length kept centred), and so the bay's front (the hoop) and back (the bulkhead's face), the middle of
# the attachments' seat cushions and the top of the turret's engine housing, in the vehicle's space (MadBeepMod's attachments sit there).
CENTRE = (REAR - FRONT) / 2
BAY_FRONT, BAY_BACK = -9.5 + CENTRE, -10.4 - REAR + CENTRE
BAY_SEAT_Z, HOUSING_TOP = -8.0, 8.2
# The headlamps on the bonnet: their buckets' middle across and up, and along z as drawn (before the stretch; FRONT + CENTRE ahead of that in
# the vehicle's space, their glass at z 17: MadBeepMod's lights stand just ahead of it).
LAMP_X, LAMP_Y, LAMP_Z = 5.0, 2.6, 12.5
# The stingers' ends (+-x) as drawn, pointing up and back (0, 1.4, -1): in the vehicle's space z moves REAR - CENTRE back, to -23.4.
EXHAUST_END = (7.0, 6.6, -19.4)
# The differentials' middles' height under the floor, at the wheels' z as drawn (before the stretch): the game draws the drive axles from there
# to the wheels (MadBeepMod's Drivetrain height).
DRIVE_Y, DRIVE_Z = -3.9, 12.0


# --- the buggy ----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append

    # Floor pan and the lower frame rails round it.
    add(box("floor", (-7.5, -3.4, -15), (7.5, -2.0, 13), m["steel"], 0.15))
    add(tube("rail_l", [(-8, -2, -16), (-8, -2, 14), (-6, -1.5, 17)], 0.45, m["steel"]))
    add(tube("rail_r", [(8, -2, -16), (8, -2, 14), (6, -1.5, 17)], 0.45, m["steel"]))
    add(tube("rail_back", [(-8, -2, -16), (8, -2, -16)], 0.45, m["steel"]))
    # Under the floor: a differential at each axle's middle and the driveshaft between them.
    for z in (DRIVE_Z, -DRIVE_Z):
        add(cylinder(f"diff{z}", (0, DRIVE_Y, z), 1.1, 1.6, m["engine"], axis="z", segments=14, bevel=0.2))
    add(tube("driveshaft", [(0, DRIVE_Y, DRIVE_Z - 0.8), (0, DRIVE_Y, -DRIVE_Z + 0.8)], 0.3, m["engine"]))

    # The roll cage: main hoop behind the seat, the A-pillars, the roof bars and the stays to the back.
    add(tube("hoop", [(-8, -2, -9), (-7, 8, -9.5), (-5.5, 10.5, -9.5), (5.5, 10.5, -9.5), (7, 8, -9.5), (8, -2, -9)], 0.5, m["steel"]))
    add(tube("pillar_l", [(-8, -2, 4), (-7, 4, 2), (-5.5, 10, -2)], 0.45, m["steel"]))
    add(tube("pillar_r", [(8, -2, 4), (7, 4, 2), (5.5, 10, -2)], 0.45, m["steel"]))
    add(tube("roof_l", [(-5.5, 10.5, -9.5), (-5.5, 10, -2)], 0.45, m["steel"]))
    add(tube("roof_r", [(5.5, 10.5, -9.5), (5.5, 10, -2)], 0.45, m["steel"]))
    add(tube("roof_front", [(-5.5, 10, -2), (5.5, 10, -2)], 0.45, m["steel"]))
    add(tube("stay_l", [(-5.5, 10.5, -9.5), (-7, 0, -16)], 0.4, m["steel"]))
    add(tube("stay_r", [(5.5, 10.5, -9.5), (7, 0, -16)], 0.4, m["steel"]))
    add(tube("cross", [(-7, 8, -9.5), (7, 4, -9.4)], 0.35, m["steel"]))

    # The nose: a sloped bonnet over a wedge, fenders over the front wheels, a bumper with two lamps.
    add(hull("nose", [(-7, -2, 4), (7, -2, 4), (-7, 1.8, 4), (7, 1.8, 4), (-6, -2, 16.5), (6, -2, 16.5), (-6, -0.2, 16.5), (6, -0.2, 16.5)],
             m["paint"]))
    # Fenders arched over the front wheels (the wheel's top at rest is about y 1, its front and back at z 8 and 16).
    fender = [(-1.0, 6.8), (1.4, 8.6), (2.0, 11.0), (2.0, 13.0), (1.4, 15.4), (-0.2, 17.0)]
    parts.extend(strip("fender_l", fender, -7.6, -12.2, 0.3, m["paint"]))
    parts.extend(strip("fender_r", fender, 7.6, 12.2, 0.3, m["paint"]))
    rear_fender = [(-1.0, -16.8), (1.2, -15.6), (2.0, -13.2), (2.0, -10.8), (1.2, -8.6)]
    parts.extend(strip("rfender_l", rear_fender, -7.8, -12.2, 0.3, m["paint"]))
    parts.extend(strip("rfender_r", rear_fender, 7.8, 12.2, 0.3, m["paint"]))
    # Each fender stands on an inner panel from the frame up to its inner edge, inboard of the wheel (an arch liner), so it does not float.
    for side in (-1, 1):
        x0, x1 = sorted((side * 7.2, side * 7.9))
        add(box(f"fender_panel{side}", (x0, -2.2, 6.8), (x1, 1.8, 16.6), m["steel"], 0.1))
        add(box(f"rfender_panel{side}", (x0, -2.2, -16.6), (x1, 1.8, -8.8), m["steel"], 0.1))

    # Bumper with a grille of bars, a light bar on the roof; the headlamps stand on the bonnet.
    add(tube("bumper", [(-7.5, -1.2, 18), (7.5, -1.2, 18)], 0.6, m["steel"]))
    add(tube("bumper_l", [(-5, -1.2, 18), (-5, -1.5, 16)], 0.4, m["steel"]))
    add(tube("bumper_r", [(5, -1.2, 18), (5, -1.5, 16)], 0.4, m["steel"]))
    for i, x in enumerate((-3.0, -1.0, 1.0, 3.0)):
        add(tube(f"grille{i}", [(x, -2.6, 17.4), (x, -1.2, 18), (x, 0.8, 17.2)], 0.25, m["steel"]))
    add(tube("grille_top", [(-4.5, 0.8, 17.2), (4.5, 0.8, 17.2)], 0.3, m["steel"]))
    for side in (-1, 1):
        headlamp(f"headlamp{side}", side * LAMP_X, m, add)
    add(box("lightbar", (-4.5, 10.4, -2.9), (4.5, 11.6, -1.7), m["steel"], 0.15))
    for i, x in enumerate((-3.0, -1.0, 1.0, 3.0)):
        add(cylinder(f"spot{i}", (x, 11.0, -1.4), 0.5, 0.6, m["engine"], axis="z", segments=10, bevel=0.05))

    # Side skirts with a dent of a slant, and a dash panel.
    add(hull("skirt_l", [(-8.2, -2.4, -8), (-8.2, -2.4, 4), (-8.2, 0.6, -7), (-8.2, 0.6, 3.5), (-8.8, -2.2, -7.5), (-8.8, 0.3, 3)], m["paint"], 0.1))
    add(hull("skirt_r", [(8.2, -2.4, -8), (8.2, -2.4, 4), (8.2, 0.6, -7), (8.2, 0.6, 3.5), (8.8, -2.2, -7.5), (8.8, 0.3, 3)], m["paint"], 0.1))
    add(box("dash", (-6.5, 1.8, 3.2), (6.5, 3.6, 4.4), m["paint"], 0.2))

    # The seats: thin bucket seats low in the frame (the rider's hips at y 0, its head under the roof bars) on a steel pedestal, a thin
    # backrest; the steering wheel on its column before the driver's.
    for i, x in enumerate(SEATS):
        seat(f"front{i}", x, -4.1, m, add)
    add(tube("column", [(DRIVER_X, 1, 4), (DRIVER_X, 3.5, 1.5)], 0.25, m["steel"]))
    steer = torus("steer", (DRIVER_X, 3.8, 1.2), 1.7, 0.25, m["steel"], axis="z")
    steer.rotation_euler = (math.radians(55), 0, 0)
    add(steer)

    # The bay behind the seats: a bulkhead before the engine (behind the rear cut, so it moves back with it) and a rail along each side from
    # the hoop to it (stretched across the cut).
    add(box("bulkhead", (-7.5, -2.0, -10.7), (7.5, 3.0, -10.4), m["steel"], 0.1))
    add(tube("bay_rail_l", [(-8, 2.5, -9.4), (-8, 2.5, -10.6)], 0.35, m["steel"]))
    add(tube("bay_rail_r", [(8, 2.5, -9.4), (8, 2.5, -10.6)], 0.35, m["steel"]))

    # The engine behind the seat, its air box, and the spare wheel on the back. The twin two-stroke's exhaust: a header out of each side of
    # the engine up into an expansion chamber along the side (over the rear fender and the fuel can, outside the turret's housing), a stinger
    # out of its back turned up and back; its end is EXHAUST_END, MadBeepMod's exhaust outlets.
    add(box("engine", (-4.5, -2, -15.5), (4.5, 3.5, -10.5), m["engine"], 0.3))
    add(box("head", (-3.5, 3.5, -15), (3.5, 5.0, -11), m["engine"], 0.2))
    add(cylinder("airbox", (3.5, 6.2, -12.5), 1.4, 2.5, m["steel"], axis="y", segments=16))
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        add(tube(f"header{side}", [(side * 4.5, 2.0, -12.0), (side * 6.3, 2.4, -12.4), (x, 4.8, -13.8)], 0.45, m["steel"]))
        add(cylinder(f"chamber{side}", (x, 4.8, -15.2), 1.1, 3.6, m["engine"], axis="z", segments=16, bevel=0.5))
        add(tube(f"stinger{side}", [(x, 4.8, -16.8), (x, 5.2, ez + 1.0), (x, ey, ez)], 0.32, m["steel"]))
    add(torus("spare", (0, 3.5, -17.2), 3.0, 1.2, m["rubber"], axis="z"))
    add(box("can", (4.5, -2, -17.5), (7.5, 3, -16), m["paint"], 0.2))
    return parts


def headlamp(name, x, m, add):
    """A bucket headlamp on a stalk on the bonnet at x (drawn at LAMP_Z, before the stretch): a foot on the bonnet, the stalk up to a yoke
    holding the bucket by its sides on two bolts, a ring round the glass."""
    y, z = LAMP_Y, LAMP_Z
    bonnet = 1.8 - 2.0 * (z - 4) / 12.5   # the nose's top there (it falls from y 1.8 at z 4 to -0.2 at z 16.5)
    add(cylinder(f"{name}_foot", (x, bonnet + 0.1, z), 0.6, 0.4, m["steel"], axis="y", segments=12, bevel=0.1))
    add(tube(f"{name}_stalk", [(x, bonnet, z), (x, y - 0.6, z)], 0.18, m["steel"]))
    add(tube(f"{name}_yoke", [(x - 1.15, y, z), (x - 1.15, y - 0.6, z), (x + 1.15, y - 0.6, z), (x + 1.15, y, z)], 0.12, m["steel"]))
    for side in (-1, 1):
        add(cylinder(f"{name}_bolt{side}", (x + side * 1.15, y, z), 0.2, 0.3, m["engine"], axis="x", segments=8, bevel=0.03))
    add(cylinder(f"{name}_bucket", (x, y, z - 0.2), 1.0, 1.3, m["engine"], axis="z", segments=20, bevel=0.15))
    add(cylinder(f"{name}_back", (x, y, z - 1.0), 0.7, 0.4, m["engine"], axis="z", segments=16, bevel=0.1))
    add(torus(f"{name}_ring", (x, y, z + 0.45), 0.95, 0.14, m["steel"], axis="z", segments=20))
    add(cylinder(f"{name}_glass", (x, y, z + 0.42), 0.88, 0.12, m["glass"], axis="z", segments=20, bevel=0.02))


def seat(name, x, z, m, add):
    """A thin bucket seat whose cushion's middle is at (x, z) in the vehicle's space: the cushion's top at y 0 on a steel pedestal, its
    backrest leaning back behind it."""
    add(box(f"{name}_pedestal", (x - SEAT_HALF + 0.8, -2.0, z - 1.7), (x + SEAT_HALF - 0.8, -1.0, z + 1.5), m["steel"], 0.1))
    add(box(f"{name}_cushion", (x - SEAT_HALF, -1.0, z - 2.3), (x + SEAT_HALF, 0.0, z + 2.3), m["leather"], 0.3))
    back = [(x + dx, y, zz) for dx in (-SEAT_HALF, SEAT_HALF) for (y, zz) in ((0, z - 2.5), (7, z - 3.9), (0, z - 1.9), (7, z - 3.3))]
    add(hull(f"{name}_back", back, m["leather"], 0.25))


def build_seats(m):
    """The second row in the bay (the 2 seats attachment): two seats like the front ones, their cushions' middles at BAY_SEAT_Z."""
    parts = []
    for i, x in enumerate(SEATS):
        seat(f"rear{i}", x, BAY_SEAT_Z, m, parts.append)
    return parts


def build_gunmount(m):
    """The turret attachment's own pieces: the gunner's seat in the middle of the bay and an armoured housing over the engine, from the bay's
    bulkhead back to the spare wheel, its top (HOUSING_TOP) the turret's foot; the turret's stem below its foot is buried in it, as in a wall."""
    parts = []
    seat("gunner", 0.0, BAY_SEAT_Z, m, parts.append)
    parts.append(box("housing", (-5.5, 3.0, -20.0), (5.5, HOUSING_TOP, BAY_BACK), m["steel"], 0.2))
    return parts


def build_wheel(m):
    """One wheel centred on the origin, its axle along x: the tyre's tread blocks round a beveled drum, a rim and a hub."""
    parts = [cylinder("tyre", (0, 0, 0), WHEEL_RADIUS - 0.35, WHEEL_WIDTH, m["rubber"], axis="x", segments=28, bevel=0.6)]
    for i in range(16):
        a = 2 * math.pi * i / 16
        block = box(f"tread{i}", (-WHEEL_WIDTH / 2 + 0.1, -0.5, -0.9), (WHEEL_WIDTH / 2 - 0.1, 0.5, 0.9), m["rubber"], 0.15)
        block.location = B((0, math.cos(a) * (WHEEL_RADIUS - 0.45), math.sin(a) * (WHEEL_RADIUS - 0.45)))
        block.rotation_euler = (-a, 0, 0)
        parts.append(block)
    for side in (-1, 1):
        parts.append(cylinder(f"rim{side}", (side * (WHEEL_WIDTH / 2 - 0.1), 0, 0), 2.3, 0.4, m["steel"], axis="x", segments=20, bevel=0.1))
        parts.append(cylinder(f"hub{side}", (side * (WHEEL_WIDTH / 2 + 0.1), 0, 0), 0.8, 0.5, m["engine"], axis="x", segments=10, bevel=0.1))
    return parts


def grime(p):
    """The dirt on the buggy (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.75 + 0.25 * max(0.0, min(1.0, (p[1] + 3) / 8))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MeitouRat"
    m = {
        "paint": tiled_material("Paint", "horange1-cropped.dds", 12, "horange1-cropped_n.dds", rough=0.7, tint=(0.85, 0.75, 0.7)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "engine": tiled_material("Engine", "basicGate.dds", 6, "basicGate_n.dds", rough=0.5, metal=0.5, tint=(0.5, 0.5, 0.5)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.75, 0.75, 0.68)),
    }
    parts = build_body(m)
    stretch(parts, 5.0, FRONT, -10.0, REAR, rigid_front=("fender",), rigid_rear=("rfender",))
    body = join("body", parts)
    bake_vertex_ao(body)
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, BODY + ".mesh"), grime)
    wheel = join("wheel", build_wheel(m))
    bake_vertex_ao(wheel)
    used += export_tiled(wheel, prefix, os.path.join(OUT_DIR, "meitou_rat_wheel.mesh"))
    extras = []
    for name, build in (("meitou_rat_seats", build_seats), ("meitou_rat_gunmount", build_gunmount)):
        extra = join(name, build(m))
        bake_vertex_ao(extra)
        used += export_tiled(extra, prefix, os.path.join(OUT_DIR, name + ".mesh"), grime)
        extras.append(extra)
    write_tiled_materials(os.path.join(OUT_DIR, "meitou_rat.material"), prefix, used, OUT_DIR)

    if PREVIEW:
        preview([body] + extras, PREVIEW)


main()
