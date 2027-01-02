"""Builds the Rickshaw in Blender (headless) and writes the game meshes: a pulled carriage for a team of four. A lacquered tub on two tall
spoked wheels with mudguards, a footboard, a paper lantern on a post, and ahead of it a ladder of three bamboo poles and three crossbars:
two lanes, each puller walking between two poles behind the front or the middle bar (nobody behind the one by the footboard). Two short
legs under the front bar for when it stands.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/rickshaw/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit's materials (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes
madbeep_rickshaw_body.mesh, madbeep_rickshaw_wheel.mesh (centred on its axle, along x), the attachments' madbeep_rickshaw_seat.mesh (a
cushioned bench under a folding hood of straw mat on bamboo hoops) and madbeep_rickshaw_cargo.mesh (lacquered chests, sacks and jars under
ropes) and madbeep_rickshaw.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 15 by
12 by 50, the ground at GROUND. Rickshaw.cs has the wheels at (+-WHEEL_X, AXLE_Y, AXLE_Z) with RADIUS, the pullers at (+-LANE_X, GROUND,
each of ROWS), and the passenger's seat 4.5 under and 1.5 behind the bench's cushion (SEAT_TOP, SEAT_Z).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, torus, tube,  # noqa: E402
                             write_tiled_materials)
from common.boatkit import crate, lantern, materials, render, render_setup, show_tints  # noqa: E402

GROUND = -8.0
RADIUS, WHEEL_X, AXLE_Z = 5.5, 7.4, -18.0
AXLE_Y = GROUND + RADIUS
# The tub: its floor's top, its half width and its ends; the bench's cushion.
FLOOR, HALF, BACK, FRONT = -1.6, 5.0, -24.5, -11.5
SEAT_TOP, SEAT_Z = FLOOR + 4.5, -19.5
# The pulling frame: the poles' height and places across, the crossbars and the rows of pullers behind them.
HAND, POLES, LANE_X = GROUND + 9.3, (-6.2, 0.0, 6.2), 3.1
BARS, ROWS = (-1.5, 10.5, 22.5), (7.0, 19.0)
POLE_END = 23.6
LAMP = (-5.6, FLOOR + 8.4, FRONT + 0.4)


def arc(centre, radius, a0, a1, steps, x):
    """Points of an arc in the yz plane at x, angles from +z toward +y (radians)."""
    cy, cz = centre
    return [(x, cy + radius * math.sin(a0 + (a1 - a0) * i / steps), cz + radius * math.cos(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]


def build_body(m):
    parts = []
    add = parts.append

    # The floor on two side rails, sprung on the axle; lacquered panels round its back and sides, cut low toward the front.
    add(box("floor", (-HALF, FLOOR - 0.5, BACK), (HALF, FLOOR, FRONT), m["deck"], 0.06))
    for side in (-1, 1):
        x = side * (HALF - 0.4)
        add(box(f"rail{side}", (x - 0.4, FLOOR - 1.3, BACK), (x + 0.4, FLOOR - 0.5, FRONT + 3.2), m["post"], 0.08))
        add(tube(f"spring{side}", arc((AXLE_Y + 3.4, AXLE_Z), 3.6, math.radians(215), math.radians(325), 8, x), 0.16, m["dark"], sides=6))
        add(box(f"shackle{side}", (x - 0.3, AXLE_Y - 0.5, AXLE_Z - 0.5), (x + 0.3, AXLE_Y + 0.5, AXLE_Z + 0.5), m["steel"], 0.05))
        # The side panel: tall at the back, swept down to the footboard.
        px = side * HALF
        pts = [(px + dx, y, z) for dx in (-0.18, 0.18) for (y, z) in ((FLOOR, BACK), (FLOOR + 5.2, BACK), (FLOOR + 5.6, BACK + 5.0),
                                                                     (FLOOR + 2.2, FRONT - 1.0), (FLOOR + 1.2, FRONT), (FLOOR, FRONT))]
        add(hull(f"panel{side}", pts, m["red"], 0.06))
        add(tube(f"trim{side}", [(px, FLOOR + 5.3, BACK), (px, FLOOR + 5.7, BACK + 5.0), (px, FLOOR + 2.3, FRONT - 1.0), (px, FLOOR + 1.3, FRONT)],
                 0.2, m["post"], sides=6))
        # The mudguard over the wheel on two stays.
        wx = side * WHEEL_X
        add(tube(f"guard{side}", arc((AXLE_Y, AXLE_Z), RADIUS + 0.9, math.radians(35), math.radians(165), 12, wx), 0.42, m["dark"], sides=6))
        for i, a in enumerate((60, 120)):
            y, z = AXLE_Y + (RADIUS + 0.9) * math.sin(math.radians(a)), AXLE_Z + (RADIUS + 0.9) * math.cos(math.radians(a))
            add(tube(f"stay{side}{i}", [(px, FLOOR + 1.0, z * 0.5 + AXLE_Z * 0.5), (wx, y, z)], 0.1, m["steel"], sides=6))
        add(cylinder(f"cap{side}", (side * (WHEEL_X + 0.75), AXLE_Y, AXLE_Z), 0.5, 0.35, m["steel"], axis="x", segments=10, bevel=0.06))
    add(box("back", (-HALF, FLOOR, BACK - 0.18), (HALF, FLOOR + 5.2, BACK + 0.18), m["red"], 0.06))
    add(box("back_board", (-3.4, FLOOR + 1.2, BACK - 0.3), (3.4, FLOOR + 4.2, BACK - 0.16), m["post"], 0.04))
    add(cylinder("axle", (0, AXLE_Y, AXLE_Z), 0.32, 2 * WHEEL_X + 1.2, m["dark"], axis="x", segments=10, bevel=0.05))
    # The footboard, a step down ahead of the tub, on the poles' roots.
    add(hull("footboard", [(x, y, z) for x in (-HALF - 0.08, HALF + 0.08) for (y, z) in ((FLOOR - 0.5, FRONT), (FLOOR, FRONT), (FLOOR - 1.5, FRONT + 3.4),
                                                                         (FLOOR - 2.0, FRONT + 3.4))], m["plate"], 0.06))

    # The pulling frame: three poles from under the footboard up to hand height and on to the front bar, a crossbar ahead of each row.
    for i, x in enumerate(POLES):
        root = x * (HALF - 0.4) / POLES[2]
        add(tube(f"pole{i}", [(root, FLOOR - 1.0, FRONT - 2.0), (root, FLOOR - 1.2, FRONT + 2.6), (x, HAND - 0.5, BARS[0] - 4.0),
                              (x, HAND, BARS[0] - 1.5), (x, HAND, POLE_END)], 0.36, m["bamboo"], sides=8))
        for k, z in enumerate((FRONT + 3.0, BARS[0] + 5.5, BARS[1] + 5.5, POLE_END - 0.2)):
            y = HAND if k else FLOOR - 0.9
            add(torus(f"node{i}{k}", (x if k else root * 1.0, y, z), 0.37, 0.09, m["post"], axis="z", segments=10))
    for i, z in enumerate(BARS):
        add(tube(f"bar{i}", [(POLES[0] - 0.7, HAND + 0.5, z), (POLES[2] + 0.7, HAND + 0.5, z)], 0.3, m["bamboo"], sides=8))
        for side in (-1, 1):
            add(cylinder(f"grip{i}{side}", (side * LANE_X, HAND + 0.5, z), 0.38, 3.2, m["leather"], axis="x", segments=10, bevel=0.08))
        for k, x in enumerate(POLES):
            add(torus(f"lash{i}{k}", (x, HAND + 0.25, z), 0.42, 0.12, m["rope"], axis="x", segments=10))
    for side in (-1, 1):
        x = POLES[1 + side]
        add(tube(f"leg{side}", [(x, HAND - 0.3, BARS[2] - 0.6), (x, GROUND + 1.4, BARS[2] - 0.2)], 0.24, m["post"], sides=6))

    # A paper lantern on a post by the footboard.
    lx, ly, lz = LAMP
    add(tube("lamp_post", [(lx, FLOOR + 1.0, lz - 0.6), (lx, ly + 2.2, lz - 0.6), (lx, ly + 2.5, lz - 0.1), (lx, ly + 1.9, lz)], 0.13, m["post"], sides=6))
    lantern(add, "lamp", LAMP, m, radius=0.75, height=1.7)
    return parts


def build_wheel(m):
    """A tall thin spoked wheel with an iron tyre, centred on its axle (along x)."""
    parts = [
        torus("tyre", (0, 0, 0), RADIUS - 0.16, 0.18, m["dark"], axis="x", segments=36),
        torus("felloe", (0, 0, 0), RADIUS - 0.5, 0.26, m["red"], axis="x", segments=36),
        cylinder("hub", (0, 0, 0), 0.7, 1.5, m["post"], axis="x", segments=12, bevel=0.12),
        cylinder("hub_band", (0, 0, 0), 0.78, 0.45, m["steel"], axis="x", segments=12, bevel=0.04),
    ]
    spokes = 14
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        reach = RADIUS - 0.55
        parts.append(tube(f"spoke{i}", [(0, 0.55 * math.sin(a), 0.55 * math.cos(a)), (0, reach * math.sin(a), reach * math.cos(a))], 0.12,
                          m["post"], sides=6))
    return parts


def build_seat(m):
    """The attachment's seat: a cushioned bench with a padded back and armrests, under a folding hood."""
    parts = []
    add = parts.append
    w = HALF - 0.5
    add(box("bench", (-w, FLOOR, SEAT_Z - 2.6), (w, SEAT_TOP - 0.7, SEAT_Z + 2.4), m["post"], 0.08))
    add(box("cushion", (-w + 0.2, SEAT_TOP - 0.8, SEAT_Z - 2.4), (w - 0.2, SEAT_TOP, SEAT_Z + 2.5), m["leather"], 0.3))
    add(hull("backpad", [(x, y, z) for x in (-w + 0.3, w - 0.3) for (y, z) in ((SEAT_TOP - 0.2, SEAT_Z - 2.5), (SEAT_TOP + 4.6, SEAT_Z - 3.6),
                                                                           (SEAT_TOP + 4.6, SEAT_Z - 4.2), (SEAT_TOP - 0.2, SEAT_Z - 3.1))],
             m["leather"], 0.25))
    for side in (-1, 1):
        x = side * (w + 0.1)
        add(tube(f"arm{side}", [(x, SEAT_TOP + 0.2, SEAT_Z - 3.4), (x, SEAT_TOP + 2.2, SEAT_Z - 3.0), (x, SEAT_TOP + 2.2, SEAT_Z + 2.0),
                                (x, SEAT_TOP - 0.2, SEAT_Z + 2.6)], 0.22, m["post"], sides=6))
        add(box(f"armpad{side}", (x - 0.45, SEAT_TOP + 2.3, SEAT_Z - 2.4), (x + 0.45, SEAT_TOP + 2.7, SEAT_Z + 1.6), m["leather"], 0.15))
    # The hood: four bamboo hoops fanned from a pivot by each armrest's back, straw mat between them.
    pivot_y, pivot_z, reach, hw = SEAT_TOP + 2.4, SEAT_Z - 3.2, 9.6, w + 0.5
    angles = [math.radians(a) for a in (112, 88, 62, 38)]
    hoops = []
    for i, a in enumerate(angles):
        y, z = pivot_y + reach * math.sin(a), pivot_z + reach * math.cos(a)
        hoops.append((y, z))
        add(tube(f"hoop{i}", [(-hw, pivot_y, pivot_z), (-hw, y - 1.0, z - 0.2), (-hw + 1.0, y, z), (hw - 1.0, y, z), (hw, y - 1.0, z - 0.2),
                              (hw, pivot_y, pivot_z)], 0.14, m["bamboo"], sides=6))
    for i, ((y0, z0), (y1, z1)) in enumerate(zip(hoops, hoops[1:])):
        add(hull(f"mat{i}", [(x, y + dy, z) for x in (-hw + 0.9, hw - 0.9) for (y, z) in ((y0, z0), (y1, z1)) for dy in (0.05, 0.2)],
                 m["mat"] if i != 1 else m["canvas"], 0.03))
        for side in (-1, 1):
            add(hull(f"mat_side{i}{side}", [(side * hw + dx, y, z) for dx in (-0.06, 0.06)
                                           for (y, z) in ((pivot_y + 0.8, pivot_z + 0.2), (y0 - 1.0, z0 - 0.2), (y1 - 1.0, z1 - 0.2))], m["mat"], 0.02))
    # A back curtain, and a tassel on each front corner.
    add(hull("curtain", [(x, y, z) for x in (-hw + 0.9, hw - 0.9) for (y, z) in ((hoops[0][0], hoops[0][1]), (hoops[0][0], hoops[0][1] - 0.12),
                                                                           (SEAT_TOP + 4.8, SEAT_Z - 4.3), (SEAT_TOP + 4.8, SEAT_Z - 4.42))],
             m["canvas"], 0.02))
    for side in (-1, 1):
        y, z = hoops[-1]
        add(tube(f"tassel{side}", [(side * (hw - 0.6), y - 0.4, z), (side * (hw - 0.6), y - 2.0, z)], 0.07, m["rope"], sides=6))
        add(cylinder(f"tuft{side}", (side * (hw - 0.6), y - 2.4, z), 0.22, 0.8, m["red"], axis="y", segments=8, bevel=0.08))
    return parts


def build_cargo(m):
    """The attachment's cargo: lacquered chests, a second tier, sacks, a roll and jars, roped down."""
    parts = []
    add = parts.append
    w = HALF - 0.5
    crate(add, "chest_a", (-w, FLOOR, BACK + 0.6), (w, FLOOR + 4.6, BACK + 7.0), m["red"], m["dark"])
    crate(add, "chest_b", (-w, FLOOR, BACK + 7.3), (-0.3, FLOOR + 3.8, FRONT - 0.5), m["crate"], m["steel"])
    crate(add, "chest_c", (0.1, FLOOR, BACK + 7.3), (w, FLOOR + 3.2, FRONT - 0.5), m["crate"], m["dark"])
    crate(add, "chest_d", (-w + 0.5, FLOOR + 4.7, BACK + 1.0), (1.2, FLOOR + 8.2, BACK + 6.4), m["crate"], m["steel"])
    add(box("sack_a", (1.6, FLOOR + 4.7, BACK + 1.2), (w - 0.2, FLOOR + 7.0, BACK + 6.2), m["mat"], 0.8))
    add(box("sack_b", (0.3, FLOOR + 3.3, BACK + 7.6), (w - 0.3, FLOOR + 5.4, FRONT - 0.9), m["canvas"], 0.7))
    add(box("sack_c", (-w + 0.3, FLOOR + 3.9, BACK + 7.6), (-0.6, FLOOR + 5.6, FRONT - 0.9), m["mat"], 0.7))
    add(cylinder("roll", (0, FLOOR + 8.95, BACK + 3.7), 0.75, 2 * w - 0.6, m["canvas"], axis="x", segments=12, bevel=0.25))
    for i, x in enumerate((-2.6, 2.6)):
        add(cylinder(f"jar{i}", (x, FLOOR + 6.6, FRONT - 2.4), 1.0, 1.9, m["rust"], axis="y", segments=12, bevel=0.3))
        add(cylinder(f"jar_neck{i}", (x, FLOOR + 7.75, FRONT - 2.4), 0.55, 0.5, m["rust"], axis="y", segments=10, bevel=0.08))
        add(cylinder(f"jar_lid{i}", (x, FLOOR + 8.1, FRONT - 2.4), 0.65, 0.2, m["mat"], axis="y", segments=10, bevel=0.05))
    for i, z in enumerate((BACK + 2.4, BACK + 5.2)):
        add(tube(f"rope{i}", [(-HALF - 0.3, FLOOR + 0.3, z), (-HALF - 0.25, FLOOR + 4.7, z), (-w + 0.4, FLOOR + 8.4, z), (0.0, FLOOR + 9.8, z),
                              (w - 0.1, FLOOR + 7.2, z), (HALF + 0.25, FLOOR + 4.7, z), (HALF + 0.3, FLOOR + 0.3, z)], 0.1, m["rope"]))
    add(tube("rope_f", [(-HALF - 0.3, FLOOR + 0.3, FRONT - 2.6), (-HALF - 0.2, FLOOR + 2.6, FRONT - 2.6), (-w + 0.2, FLOOR + 5.8, FRONT - 3.4),
                        (w - 0.2, FLOOR + 5.6, FRONT - 3.4), (HALF + 0.2, FLOOR + 2.6, FRONT - 2.6), (HALF + 0.3, FLOOR + 0.3, FRONT - 2.6)], 0.1, m["rope"]))
    return parts


def grime(p):
    """The dirt (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.72 + 0.28 * max(0.0, min(1.0, (p[1] - GROUND) / 5))


def dummies():
    """Standing figures of boxes in the four places, and a seated one, for the preview."""
    mat = bpy.data.materials.new("dummy")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
    parts = []
    for z in ROWS:
        for side in (-1, 1):
            x = side * LANE_X
            parts += [box("legs", (x - 1.5, GROUND, z - 0.9), (x + 1.5, GROUND + 9.0, z + 0.9), mat, 0.4),
                      box("torso", (x - 1.9, GROUND + 9.0, z - 1.1), (x + 1.9, GROUND + 14.8, z + 1.1), mat, 0.4),
                      box("head", (x - 1.0, GROUND + 15.2, z - 1.0), (x + 1.0, GROUND + 17.6, z + 1.0), mat, 0.5)]
    parts += [box("sit_torso", (-1.9, SEAT_TOP, SEAT_Z - 2.2), (1.9, SEAT_TOP + 6.0, SEAT_Z), mat, 0.4),
              box("sit_head", (-1.0, SEAT_TOP + 6.4, SEAT_Z - 2.1), (1.0, SEAT_TOP + 8.8, SEAT_Z - 0.1), mat, 0.5),
              box("sit_thighs", (-1.9, SEAT_TOP, SEAT_Z - 0.2), (1.9, SEAT_TOP + 1.6, SEAT_Z + 4.0), mat, 0.4),
              box("sit_shins", (-1.9, FLOOR, SEAT_Z + 2.8), (1.9, SEAT_TOP + 0.4, SEAT_Z + 4.2), mat, 0.4)]
    return join("dummies", parts)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepRickshaw"
    m = materials()
    used, objects = [], {}
    for name, parts, dirt in (("body", build_body(m), grime), ("wheel", build_wheel(m), None), ("seat", build_seat(m), None),
                              ("cargo", build_cargo(m), None)):
        ob = objects[name] = join(name, parts)
        # blendkit's join leaves its smoothing in a modifier the export does not see: applied here (as the Fly's).
        for mod in list(ob.modifiers):
            ob.modifiers.remove(mod)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(50))
        bpy.ops.object.modifier_apply(modifier=ob.modifiers[-1].name)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_rickshaw_{name}.mesh"), dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_rickshaw.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([objects["body"], objects["seat"]], PICTURE, [placed(objects["wheel"], (x, AXLE_Y, AXLE_Z)) for x in (-WHEEL_X, WHEEL_X)])

    if PREVIEW:
        show_tints(m)
        cam = render_setup(GROUND)
        wheel = objects["wheel"]
        wheel.location = (-WHEEL_X, AXLE_Z, AXLE_Y)
        other = wheel.copy()
        other.location = (WHEEL_X, AXLE_Z, AXLE_Y)
        bpy.context.collection.objects.link(other)
        team = dummies()
        team.hide_render = True
        objects["cargo"].hide_render = True
        cam.data.lens = 40
        render(cam, PREVIEW, [("", (48, 26, 44)), ("-rear", (-40, 22, -62)), ("-side", (-90, 6, 0))], target=(0, 2, -4))
        team.hide_render = False
        render(cam, PREVIEW, [("-team", (52, 30, 40))], target=(0, 2, -2))
        team.hide_render = True
        objects["seat"].hide_render = True
        objects["cargo"].hide_render = False
        render(cam, PREVIEW, [("-cargo", (-36, 22, 6))], target=(0, 2, -16))


main()
