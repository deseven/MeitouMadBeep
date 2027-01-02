"""Builds the Cart in Blender (headless) and writes the game meshes: a hand cart pushed by its bar. A plank tray with slatted sides on a
timber frame, patched with a steel plate, two spoked wooden wheels with iron tyres on a through axle under its back, two small iron
casters on pins under its nose (they steer it), two shafts running back and up to a push bar, and a load of crates, sacks and a roll
under a rope.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/cart/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit's materials (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes
madbeep_cart_body.mesh, madbeep_cart_wheel.mesh and madbeep_cart_caster.mesh (each centred on its axle, which runs along x) and
madbeep_cart.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 9 by 8
by 16, the ground at GROUND. Cart.cs has the wheels at (+-WHEEL_X, AXLE_Y, AXLE_Z) with RADIUS, the casters at (+-CASTER_X, GROUND +
CASTER, CASTER_Z) with CASTER, and its pusher standing STAND_BACK behind the push bar's middle (HANDLE).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, join, picture, placed, reset, torus, tube,  # noqa: E402
                             write_tiled_materials)
from common.boatkit import crate, materials, render, render_setup, show_tints  # noqa: E402

GROUND = -5.0
RADIUS, WHEEL_X, AXLE_Z = 3.5, 5.3, -2.0
CASTER, CASTER_X, CASTER_Z = 1.4, 2.6, 6.5
AXLE_Y = GROUND + RADIUS
# The tray: its floor's top, its sides' top, its half width and its ends.
FLOOR, RIM, HALF, BACK, FRONT = -0.6, 2.6, 3.9, -7.0, 8.0
HANDLE = (0.0, 4.4, -13.0)
STAND_BACK = 3.6


def build_body(m):
    parts = []
    add = parts.append

    # The frame: two long timbers that run on behind the tray as the shafts, up to the push bar; cross timbers under the floor.
    for side in (-1, 1):
        x = side * 3.3
        add(tube(f"shaft{side}", [(x, FLOOR - 0.9, FRONT), (x, FLOOR - 0.9, BACK), (x, FLOOR + 1.6, BACK - 3.0), (x, HANDLE[1], HANDLE[2])],
                 0.42, m["post"], sides=8))
        add(cylinder(f"grip{side}", (side * 2.3, HANDLE[1], HANDLE[2]), 0.5, 1.5, m["leather"], axis="x", segments=10, bevel=0.1))
    add(tube("bar", [(-3.75, HANDLE[1], HANDLE[2]), (3.75, HANDLE[1], HANDLE[2])], 0.34, m["steel"], sides=8))
    for i, z in enumerate((FRONT - 0.6, AXLE_Z + 2.2, AXLE_Z - 2.2, BACK + 0.6)):
        add(box(f"cross{i}", (-HALF, FLOOR - 1.4, z - 0.4), (HALF, FLOOR - 0.5, z + 0.4), m["post"], 0.08))

    # The floor's boards (along the cart) and the slatted sides between corner posts.
    n = 5
    for i in range(n):
        x0, x1 = -HALF + 2 * HALF * i / n + 0.06, -HALF + 2 * HALF * (i + 1) / n - 0.06
        add(box(f"floor{i}", (x0, FLOOR - 0.5, BACK), (x1, FLOOR, FRONT), m["deck"], 0.06))
    for side in (-1, 1):
        x = side * HALF
        for i, (y0, y1) in enumerate(((FLOOR, FLOOR + 1.0), (FLOOR + 1.25, FLOOR + 2.1), (FLOOR + 2.35, RIM))):
            add(box(f"side{side}_{i}", (x - 0.2, y0, BACK), (x + 0.2, y1, FRONT), m["wood"] if i != 1 else m["crate"], 0.06))
        # The posts stand in the boards' thickness and a little past their ends: no face of theirs in a board's.
        a, b = sorted((x - side * 0.12, x + side * 0.7))
        for i, z in enumerate((BACK + 0.32, AXLE_Z, FRONT - 0.32)):
            add(box(f"post{side}_{i}", (a, FLOOR - 1.0, z - 0.4), (b, RIM + 0.3, z + 0.4), m["post"], 0.08))
    for i, (y0, y1) in enumerate(((FLOOR, FLOOR + 1.0), (FLOOR + 1.25, FLOOR + 2.1), (FLOOR + 2.35, RIM))):
        add(box(f"front{i}", (-HALF, y0, FRONT - 0.2), (HALF, y1, FRONT + 0.2), m["wood"], 0.06))
    add(box("tail", (-HALF, FLOOR, BACK - 0.2), (HALF, FLOOR + 1.6, BACK + 0.2), m["wood"], 0.06))
    # Scrap over a broken board, and iron straps on the corners.
    add(box("patch", (HALF + 0.18, FLOOR + 0.3, 3.2), (HALF + 0.32, RIM - 0.3, 6.6), m["rust"], 0.03))
    add(box("patch2", (-2.2, FLOOR + 0.4, FRONT + 0.18), (1.4, RIM - 0.5, FRONT + 0.3), m["red"], 0.03))
    for side in (-1, 1):
        for z in (BACK + 0.32, FRONT - 0.32):
            add(box(f"strap{side}{z}", (side * HALF - 0.55 + side * 0.25, RIM - 0.5, z - 0.58), (side * HALF + 0.55 + side * 0.25, RIM - 0.1, z + 0.58),
                    m["dark"], 0.03))

    # The axle under the frame on two blocks.
    add(cylinder("axle", (0, AXLE_Y, AXLE_Z), 0.3, 2 * WHEEL_X + 1.4, m["dark"], axis="x", segments=10, bevel=0.05))
    for side in (-1, 1):
        add(box(f"block{side}", (side * 3.3 - 0.5, AXLE_Y - 0.5, AXLE_Z - 0.9), (side * 3.3 + 0.5, FLOOR - 1.2, AXLE_Z + 0.9), m["post"], 0.08))
        add(cylinder(f"pin{side}", (side * (WHEEL_X + 0.75), AXLE_Y, AXLE_Z), 0.45, 0.3, m["steel"], axis="x", segments=10, bevel=0.05))
        # A caster's pin and fork under the nose.
        cx = side * CASTER_X
        add(cylinder(f"pin_c{side}", (cx, FLOOR - 1.85, CASTER_Z), 0.3, 1.1, m["dark"], axis="y", segments=8, bevel=0.04))
        for k in (-1, 1):
            add(box(f"fork{side}{k}", (cx + k * 0.75 - 0.12, GROUND + CASTER - 0.3, CASTER_Z - 0.35), (cx + k * 0.75 + 0.12, FLOOR - 2.3, CASTER_Z + 0.35),
                    m["steel"], 0.03))
        add(box(f"fork_top{side}", (cx - 0.95, FLOOR - 2.5, CASTER_Z - 0.4), (cx + 0.95, FLOOR - 2.25, CASTER_Z + 0.4), m["steel"], 0.03))

    load(m, add)
    return parts


def load(m, add):
    """What it carries: crates, sacks and a rolled tarp, a rope over them, a pail hung on the tail."""
    crate(add, "crate_a", (-3.4, FLOOR, 2.6), (0.4, FLOOR + 3.4, 7.4), m["crate"], m["dark"])
    crate(add, "crate_b", (0.8, FLOOR, 3.4), (3.5, FLOOR + 2.6, 7.3), m["crate"], m["steel"])
    crate(add, "crate_c", (-3.3, FLOOR, -2.6), (-0.2, FLOOR + 2.4, 2.0), m["crate"], m["steel"])
    add(box("sack_a", (0.3, FLOOR, -2.4), (3.5, FLOOR + 2.0, 2.8), m["canvas"], 0.7))
    add(box("sack_b", (-3.3, FLOOR, -6.5), (0.6, FLOOR + 1.8, -3.0), m["mat"], 0.7))
    add(box("sack_c", (0.5, FLOOR + 1.9, -1.6), (3.3, FLOOR + 3.5, 2.4), m["mat"], 0.7))
    add(box("sack_d", (0.9, FLOOR, -6.4), (3.4, FLOOR + 1.6, -2.9), m["canvas"], 0.6))
    add(cylinder("roll", (-1.6, FLOOR + 3.1, -0.4), 0.75, 5.2, m["canvas"], axis="z", segments=12, bevel=0.25))
    for i, z in enumerate((-1.2, 4.9)):
        top = FLOOR + (4.0 if i == 0 else 3.55)
        add(tube(f"rope{i}", [(-HALF - 0.3, FLOOR + 0.2, z), (-HALF - 0.25, RIM + 0.1, z), (-2.6, top, z), (2.4, top - 0.3, z),
                              (HALF + 0.25, RIM + 0.1, z), (HALF + 0.3, FLOOR + 0.2, z)], 0.1, m["rope"]))
    add(cylinder("pail", (2.2, FLOOR + 0.2, BACK - 1.1), 0.85, 1.7, m["galv"], axis="y", segments=12, bevel=0.08))
    add(tube("pail_bail", [(1.4, FLOOR + 1.0, BACK - 1.1), (1.5, FLOOR + 1.9, BACK - 0.7), (2.2, FLOOR + 2.2, BACK - 0.3), (2.9, FLOOR + 1.9, BACK - 0.7),
                           (3.0, FLOOR + 1.0, BACK - 1.1)], 0.06, m["dark"]))


def build_wheel(m):
    """A spoked wooden wheel with an iron tyre, centred on its axle (along x)."""
    parts = [
        torus("tyre", (0, 0, 0), RADIUS - 0.22, 0.24, m["dark"], axis="x", segments=28),
        torus("felloe", (0, 0, 0), RADIUS - 0.62, 0.34, m["post"], axis="x", segments=28),
        cylinder("hub", (0, 0, 0), 0.75, 1.3, m["post"], axis="x", segments=12, bevel=0.12),
        cylinder("hub_band", (0, 0, 0), 0.82, 0.4, m["steel"], axis="x", segments=12, bevel=0.04),
    ]
    spokes = 10
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        reach = RADIUS - 0.7
        parts.append(tube(f"spoke{i}", [(0, 0.6 * math.sin(a), 0.6 * math.cos(a)), (0, reach * math.sin(a), reach * math.cos(a))], 0.17,
                          m["wood"], sides=6))
    return parts


def build_caster(m):
    """A small iron caster wheel, centred on its axle (along x)."""
    return [
        torus("tyre", (0, 0, 0), CASTER - 0.3, 0.3, m["dark"], axis="x", segments=18),
        cylinder("disc", (0, 0, 0), CASTER - 0.35, 0.35, m["rust"], axis="x", segments=18, bevel=0.05),
        cylinder("hub", (0, 0, 0), 0.4, 1.3, m["steel"], axis="x", segments=10, bevel=0.05),
    ]


def grime(p):
    """The dirt (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.72 + 0.28 * max(0.0, min(1.0, (p[1] - GROUND) / 4))


def dummy():
    """A standing figure of boxes behind the bar, for the preview."""
    mat = bpy.data.materials.new("dummy")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
    z = HANDLE[2] - STAND_BACK
    parts = [box("legs", (-1.6, GROUND, z - 0.9), (1.6, GROUND + 9.0, z + 0.9), mat, 0.4),
             box("torso", (-2.0, GROUND + 9.0, z - 1.1), (2.0, GROUND + 14.8, z + 1.1), mat, 0.4),
             box("head", (-1.0, GROUND + 15.2, z - 1.0), (1.0, GROUND + 17.6, z + 1.0), mat, 0.5)]
    return join("dummy", parts)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepCart"
    m = materials()
    used, objects = [], {}
    for name, parts, dirt in (("body", build_body(m), grime), ("wheel", build_wheel(m), None), ("caster", build_caster(m), None)):
        ob = objects[name] = join(name, parts)
        # blendkit's join leaves its smoothing in a modifier the export does not see: applied here (as the Fly's).
        for mod in list(ob.modifiers):
            ob.modifiers.remove(mod)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(50))
        bpy.ops.object.modifier_apply(modifier=ob.modifiers[-1].name)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cart_{name}.mesh"), dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cart.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([objects["body"]], PICTURE, [placed(objects[name], (side * x, y, z)) for side in (-1, 1) for name, x, y, z in
                                             (("wheel", WHEEL_X, AXLE_Y, AXLE_Z), ("caster", CASTER_X, GROUND + CASTER, CASTER_Z))])

    if PREVIEW:
        show_tints(m)
        cam = render_setup(GROUND)
        wheel = objects["wheel"]
        wheel.location = (-WHEEL_X, AXLE_Z, AXLE_Y)
        other = wheel.copy()
        other.location = (WHEEL_X, AXLE_Z, AXLE_Y)
        bpy.context.collection.objects.link(other)
        caster = objects["caster"]
        caster.location = (-CASTER_X, CASTER_Z, GROUND + CASTER)
        second = caster.copy()
        second.location = (CASTER_X, CASTER_Z, GROUND + CASTER)
        bpy.context.collection.objects.link(second)
        rider = dummy()
        rider.hide_render = True
        cam.data.lens = 45
        render(cam, PREVIEW, [("", (22, 12, 26)), ("-rear", (-20, 12, -30)), ("-side", (-42, 2, -2)), ("-top", (0.01, 48, -2))], target=(0, 0, -2))
        rider.hide_render = False
        render(cam, PREVIEW, [("-pusher", (-30, 14, -34))], target=(0, 3, -8))


main()
