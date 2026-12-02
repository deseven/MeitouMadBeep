"""Builds the landing craft in Blender (headless), bakes its textures and writes the game meshes.

    Blender -b --factory-startup --python build_pelican.py -- <textures dir> <out dir> [--preview <png>] [--no-bake]

A flat-bottomed 4.4 by 13 m landing craft after the D-day LCVP: a steel hull with a raked forefoot, a plank well deck between high armoured
sides, the coxswain's armoured station across the stern, and a bow ramp (its own mesh, drawn turned about the hinge). Output: meitou_pelican_body
and meitou_pelican_ramp (.mesh / .png) and meitou_pelican.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the hull box is 44 by
14 by 130, the deck at y 7 inside the sides, x +-19, z +-62; the station's box spans x -20..20, y 7..27, z -63..-47; the ramp is hinged at
(0, 7, 65), 30 wide and 22 long, lying along -z from its hinge in its own mesh (the game turns it round to the bow).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (BAKE, OUT_DIR, PREVIEW, B, atlas, box, cylinder, export, hull, join, material, preview, reset, show_baked, tube,
                      unwrap, write_material)

HALF_X, HALF_Z, DECK, BOTTOM = 22.0, 65.0, 7.0, -7.0
SIDE_IN, SIDE_TOP = 19.0, 23.0
STATION = ((-20.0, DECK, -63.0), (20.0, 27.0, -47.0))
RAMP_W, RAMP_L = 30.0, 22.0


def build_hull(m):
    """The hull: a flat bottom rising to the bow in a raked forefoot under the ramp, a rubbing strake, the plank deck and skegs aft."""
    lo, hi = BOTTOM, DECK - 0.4
    points = [(x, lo, z) for x in (-HALF_X + 1, HALF_X - 1) for z in (-HALF_Z + 2, HALF_Z - 16)]
    points += [(x, hi, z) for x in (-HALF_X, HALF_X) for z in (-HALF_Z, HALF_Z)]
    parts = [hull("hull", points, m["paint"], 0.5)]
    parts.append(box("deck", (-SIDE_IN, DECK - 0.6, -HALF_Z + 2), (SIDE_IN, DECK, HALF_Z - 1), m["wood"], 0.1))
    for side in (-1, 1):
        parts.append(tube(f"strake{side}", [(side * (HALF_X + 0.4), 2, -HALF_Z), (side * (HALF_X + 0.4), 2, HALF_Z - 7)], 0.7, m["steel"]))
        parts.append(box(f"skeg{side}", (side * 8 - 0.6, BOTTOM - 2.5, -HALF_Z + 2), (side * 8 + 0.6, BOTTOM, -HALF_Z + 30), m["steel"], 0.2))
    parts.append(cylinder("prop", (0, BOTTOM - 1.5, -HALF_Z + 1), 2.2, 1.2, m["engine"], axis="z", segments=12))
    return parts


def build_sides(m):
    """The high armoured sides along both flanks and across the stern, ribbed outside, and the short pieces either side of the ramp."""
    parts = []
    for side in (-1, 1):
        x0, x1 = sorted((side * SIDE_IN, side * HALF_X))
        parts.append(box(f"side{side}", (x0, DECK - 0.5, -HALF_Z), (x1, SIDE_TOP, HALF_Z), m["paint"], 0.4))
        parts.append(box(f"cap{side}", (x0 - 0.3, SIDE_TOP, -HALF_Z), (x1 + 0.3, SIDE_TOP + 0.8, HALF_Z), m["steel"], 0.2))
        for i in range(8):   # not over the raked forefoot
            z = -HALF_Z + 8 + 14.5 * i
            parts.append(box(f"rib{side}{i}", (side * HALF_X - 0.6, BOTTOM + 3, z - 0.7), (side * HALF_X + 0.6, SIDE_TOP, z + 0.7), m["steel"], 0.2))
        bx0, bx1 = sorted((side * RAMP_W / 2, side * HALF_X))
        parts.append(box(f"bow{side}", (bx0, DECK - 0.5, HALF_Z - 3), (bx1, SIDE_TOP + 4, HALF_Z), m["paint"], 0.4))
    parts.append(box("transom", (-HALF_X, DECK - 0.5, -HALF_Z), (HALF_X, SIDE_TOP, -HALF_Z + 2), m["paint"], 0.4))
    return parts


def build_station(m):
    """The coxswain's armoured station across the stern: a low box with vision slits, an open cockpit hatch and two gun rings either side."""
    (x0, y0, z0), (x1, y1, z1) = STATION
    parts = [box("station", (x0, y0, z0), (x1, y1, z1), m["paint"], 0.4)]
    parts.append(box("hatch", (-6, y1, z0 + 3), (6, y1 + 1.5, z1 - 3), m["engine"], 0.3))
    for i in range(3):
        x = -12 + 12 * i
        parts.append(box(f"slit{i}", (x - 3.5, y1 - 6, z1 - 0.2), (x + 3.5, y1 - 4.5, z1 + 0.3), m["engine"], 0.1))
    for side in (-1, 1):
        ring = (side * 14, y1 + 1, z0 + 8)
        parts.append(cylinder(f"ring{side}", ring, 4, 1.2, m["steel"], axis="y", segments=16, bevel=0.2))
        parts.append(tube(f"gun{side}", [(side * 14, y1 + 3, z0 + 8), (side * 14, y1 + 4, z1 + 8)], 0.5, m["engine"], sides=8))
    parts.append(tube("stack", [(x1 - 4, y1, z0 + 3), (x1 - 4, y1 + 8, z0 + 3)], 1.2, m["engine"], sides=10))
    return parts


def build_ramp(m):
    """The bow ramp, its origin on the hinge line's middle, lying flat along -z: a steel plate with side beams, cleats across its walking face
    and the hinge knuckle (the game turns it round to the bow and makes it longer to reach the bed or the shore)."""
    parts = [box("plate", (-RAMP_W / 2, -1.5, -RAMP_L), (RAMP_W / 2, 0, 0), m["paint"], 0.3)]
    for side in (-1, 1):
        parts.append(box(f"beam{side}", (side * RAMP_W / 2 - 1.2, -2.5, -RAMP_L), (side * RAMP_W / 2 + 1.2, 1.2, 0), m["steel"], 0.3))
    for i in range(5):
        z = -3 - 4 * i
        parts.append(box(f"cleat{i}", (-RAMP_W / 2 + 1.5, 0, z - 0.4), (RAMP_W / 2 - 1.5, 0.5, z + 0.4), m["steel"], 0.1))
    for i in range(3):
        z = -4 - 7 * i
        parts.append(box(f"brace{i}", (-RAMP_W / 2 + 1, -2.6, z - 0.6), (RAMP_W / 2 - 1, -1.5, z + 0.6), m["steel"], 0.2))
    parts.append(cylinder("hinge", (0, -0.8, 0), 1.2, RAMP_W, m["engine"], axis="x", segments=12))
    return parts


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = {
        "paint": material("paint", "paint.png", 30, 0.85),
        "steel": material("steel", "steel.png", 10, 0.55, 0.6),
        "wood": material("wood", "wood.png", 20, 0.8),
        "engine": material("engine", "engine.png", 8, 0.7, 0.4),
    }
    body = join("body", build_hull(m) + build_sides(m) + build_station(m))
    ramp = join("ramp", build_ramp(m))
    meshes = [(body, "meitou_pelican_body", "MeitouPelicanBody", 2048), (ramp, "meitou_pelican_ramp", "MeitouPelicanRamp", 1024)]
    for ob, *_ in meshes:
        unwrap(ob)

    for ob, name, material_name, size in meshes:
        if BAKE:
            atlas(ob, size, os.path.join(OUT_DIR, name + ".png"))
        export(ob, material_name, os.path.join(OUT_DIR, name + ".mesh"))
    write_material(os.path.join(OUT_DIR, "meitou_pelican.material"), [(material_name, name + ".png") for _, name, material_name, _ in meshes])

    if PREVIEW:
        if BAKE:
            for ob, name, *_ in meshes:
                show_baked(ob, name + ".png")
        # The ramp raised at the bow, as it sails: turned round, then up about its hinge.
        ramp.location = B((0, DECK, HALF_Z))
        ramp.rotation_euler = (-1.5708, 0, 3.1416)
        preview([body, ramp], PREVIEW, scale=3)


main()
