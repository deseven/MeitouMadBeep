"""Builds the armour kits as items in Blender (headless) and writes their meshes: what each armour tier is before it goes on a vehicle.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/armour/build_armourkits.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the armour on the vehicles is (armourkit's materials, the game's textures tiled over the parts, ambient occlusion in the vertex
colours), but generic: a kit to fit, not the plates as fitted on one vehicle (those are the vehicles' scripts' own). Writes
madbeep_armour_<tier>.mesh for every tier of armourkit.TIERS (its origin the middle of its underside) and madbeep_armourkits.material (the
materials MadBeepArmourKit<name>). --preview renders each beside a standing figure (path with -<tier>) and all of them in a row (path), as
build_engines does; --icons draws their icons (icons.py: madbeep-armour-<tier>.png at the tier's footprint).

The kits (x across, y up, z along; units of 10 cm):
    scrap   a loose pile of mismatched salvaged sheets, each its own size, turn and paint, some with a corner torn off; two bent angle
            brackets, a coil of wire and a handful of bolts and nuts on top.
    plates  a neat stack of uniform grey plates, drilled round their edges, strapped down on two timber skids; four angle brackets in a
            row and a tin of bolts on top.
    heavy   three thick bevelled slabs, drilled, banded with heavy straps on big skids, a lifting eye at two corners; two heavy angle
            brackets and big bolts with their nuts on top.
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (OUT_DIR, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, reset, tiled_material, tint_for_render, torus,  # noqa: E402
                             write_tiled_materials)
from parts.armour import armourkit as ak  # noqa: E402
from parts.items import render_preview, settle  # noqa: E402


class Lay:
    """A part's plane, lying flat at a game point and turned yaw degrees about y, tilted tilt degrees about its own s axis: (s, t, h) to
    game points, as armourkit's Frame gives them (so its slab and stud draw on it)."""

    def __init__(self, at, yaw=0.0, tilt=0.0):
        a, b = math.radians(yaw), math.radians(tilt)
        self.o = Vector(at)
        self.u = Vector((math.cos(a), 0, -math.sin(a)))
        v, n = Vector((math.sin(a), 0, math.cos(a))), Vector((0, 1, 0))
        self.v, self.n = v * math.cos(b) + n * math.sin(b), n * math.cos(b) - v * math.sin(b)

    def at(self, s, t, h):
        return tuple(self.o + self.u * s + self.v * t + self.n * h)


def rectangle(w, d):
    return [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]


def torn(poly, corner, a, b):
    """poly with its corner cut off a along one edge and b along the other."""
    c, p, q = poly[corner], poly[corner - 1], poly[(corner + 1) % len(poly)]

    def toward(e, d):
        length = math.hypot(e[0] - c[0], e[1] - c[1])
        return (c[0] + (e[0] - c[0]) * d / length, c[1] + (e[1] - c[1]) * d / length)
    return poly[:corner] + [toward(p, a), toward(q, b)] + poly[corner + 1:]


def holes(add, name, f, points, h, r, m):
    """Drilled holes on a face h up: dark discs standing 6 mm proud of it."""
    for k, (s, t) in enumerate(points):
        ak.stud(add, f"{name}_hole{k}", f, s, t, h, r, 0.06, m["slit"], sides=8)


def angle(add, name, f, length, leg, thick, mat, drilled=None):
    """An angle bracket lying on f's face (h 0): one leg flat along s, the other standing up along its far edge; drilled (m) adds a hole in
    each leg near each end."""
    ak.slab(add, f"{name}_flat", f, [(-length / 2, -leg / 2), (length / 2, -leg / 2), (length / 2, leg / 2), (-length / 2, leg / 2)],
            0.0, thick, mat, 0.03)
    t0, t1 = leg / 2 - thick, leg / 2 + 0.05
    add(hull(f"{name}_up", [f.at(s, t, h) for s in (-length / 2 + 0.06, length / 2 - 0.06) for t in (t0, t1) for h in (thick - 0.05, leg)], mat, 0.03))
    if drilled:
        ends = (-length / 2 + leg * 0.6, length / 2 - leg * 0.6)
        holes(add, f"{name}_flat", f, [(s, -leg * 0.1) for s in ends], thick, leg * 0.16, drilled)
        for k, s in enumerate(ends):
            add(hull(f"{name}_uphole{k}", [f.at(s + dx, t1 + 0.06 * side, leg * 0.55 + dz) for dx in (-leg * 0.14, leg * 0.14)
                                           for dz in (-leg * 0.14, leg * 0.14) for side in (0, 1)], drilled["slit"], 0.0))


def bolt(add, name, at, axis, length, r, m):
    """A bolt lying on its side along axis ("x" or "z"), its hex head at at's end and its shank running length on, its underside on at's y."""
    x, y, z = at
    d = Vector((1, 0, 0)) if axis == "x" else Vector((0, 0, 1))
    head = Vector((x, y + r * 1.15, z))
    add(cylinder(f"{name}_head", tuple(head + d * r * 0.4), r * 1.7, r * 0.8, m["bolt"], axis=axis, segments=6, bevel=0.01))
    add(cylinder(f"{name}_shank", tuple(head + d * (r * 0.8 + length / 2)), r, length, m["bolt"], axis=axis, segments=8, bevel=0.0))


def nut(add, name, at, r, m):
    x, y, z = at
    add(cylinder(f"{name}", (x, y + r * 0.45, z), r * 1.7, r * 0.9, m["bolt"], axis="y", segments=6, bevel=0.01))


def skids(add, name, xs, length, width, height, m):
    """Timber skids under a stack, along z."""
    for k, x in enumerate(xs):
        add(box(f"{name}{k}", (x - width / 2, 0.0, -length / 2), (x + width / 2, height, length / 2), m["timber"], 0.06))


def strap(add, name, x, y0, y1, half_z, width, thick, mat):
    """A steel band round a stack across z at x, from y0 up over its top at y1, its ends under the skids' tops."""
    add(box(f"{name}_top", (x - width / 2, y1, -half_z - thick), (x + width / 2, y1 + thick, half_z + thick), mat, 0.02))
    for k, (z0, z1) in enumerate(((-half_z - thick - 0.06, -half_z), (half_z, half_z + thick + 0.06))):
        add(box(f"{name}_side{k}", (x - width / 2 + 0.06, y0, z0), (x + width / 2 - 0.06, y1 + thick - 0.06, z1), mat, 0.02))


def scrap(add, m):
    rng = random.Random(7)
    sheets = [  # x, z, width, depth, yaw, material, torn corner
        (0.0, 0.0, 8.6, 6.4, 3, "scrap_grey", None),
        (0.5, -0.4, 7.4, 5.4, -10, "scrap_rust", 2),
        (-0.6, 0.5, 6.8, 4.6, 15, "scrap_red", 0),
        (0.4, 0.2, 5.4, 4.0, -5, "scrap_salvage", 1),
    ]
    thick = ak.THICK["scrap"]
    y = 0.0
    for i, (x, z, w, d, yaw, mat, corner) in enumerate(sheets):
        f = Lay((x, y, z), yaw)
        poly = rectangle(w, d)
        if corner is not None:
            poly = torn(poly, corner, rng.uniform(1.0, 1.8), rng.uniform(0.8, 1.4))
        ak.slab(add, f"sheet{i}", f, poly, 0.0, thick, m[mat], 0.04)
        # A few holes where it was bolted on before, along the edge that shows.
        holes(add, f"sheet{i}", f, [(w / 2 - 0.5, t) for t in (-d / 2 + 0.6, d / 2 - 0.7)] if i % 2 else [(s, -d / 2 + 0.45) for s in (-w / 3, w / 5)],
              thick, 0.16, m)
        y += thick + 0.07
    top = Lay((0.4, y, 0.2), -5)
    angle(add, "bracket0", Lay((-0.6, y, -0.6), 22), 3.6, 0.9, 0.12, m["scrap_rust"], m)
    angle(add, "bracket1", Lay((1.8, y, 1.2), -40), 2.8, 0.8, 0.12, m["scrap_grey"], m)
    add(torus("wire", (-1.6, y + 0.1, 1.0), 0.75, 0.07, m["weld"], axis="y", segments=14))
    add(torus("wire2", (-1.55, y + 0.24, 1.05), 0.7, 0.07, m["weld"], axis="y", segments=14))
    for k, (s, t) in enumerate(((1.4, -1.2), (1.9, -0.8), (2.1, -1.4))):
        p = top.at(s, t, 0)
        bolt(add, f"bolt{k}", (p[0], y, p[2]), "x" if k % 2 else "z", 0.9, 0.13, m)
    for k, (s, t) in enumerate(((1.3, -0.4), (2.3, -0.3))):
        p = top.at(s, t, 0)
        nut(add, f"nut{k}", (p[0], y, p[2]), 0.15, m)


def plates(add, m):
    w, d = 8.4, 6.2
    thick = ak.THICK["plates"]
    y = 0.0
    # Stacked by hand: each plate a little off the one under it, so that every edge shows.
    for i, (dx, dz, yaw) in enumerate(((0, 0, 0), (0.35, -0.08, 0.5), (-0.3, 0.06, -0.4), (0.15, 0.1, 0.3))):
        f = Lay((dx, y, dz), yaw)
        ak.slab(add, f"plate{i}", f, rectangle(w, d), 0.0, thick, m["kit_plates"], 0.06)
        holes(add, f"plate{i}", f, ak.stud_points(rectangle(w, d), 0.38, 1.6), thick, 0.13, m)
        y += thick + 0.06
    top_y = y - 0.06
    for k, x in enumerate((-3.2, 3.2)):
        strap(add, f"strap{k}", x, 0.05, top_y + 0.01, d / 2 + 0.17, 0.45, 0.06, m["bolt"])
    for k in range(3):
        angle(add, f"bracket{k}", Lay((-0.8, top_y + 0.07, -2.0 + 1.1 * k), 0), 4.0, 0.9, 0.12, m["kit_steel"], m)
    # A tin of bolts, open, their heads showing over its rim.
    tx, tz = 2.0, 1.4
    add(cylinder("tin", (tx, top_y + 0.67, tz), 0.85, 1.2, m["scrap_grey"], axis="y", segments=16, bevel=0.03))
    add(cylinder("tin_in", (tx, top_y + 1.27, tz), 0.75, 0.12, m["slit"], axis="y", segments=16, bevel=0.0))
    for k in range(6):
        a = 2 * math.pi * k / 6
        add(cylinder(f"tin_bolt{k}", (tx + 0.42 * math.cos(a), top_y + 1.32, tz + 0.42 * math.sin(a)), 0.2, 0.14, m["bolt"], axis="y",
                     segments=6, bevel=0.01))
    bolt(add, "bolt0", (-1.4, top_y + 0.07, 1.8), "x", 0.9, 0.13, m)
    bolt(add, "bolt1", (-0.6, top_y + 0.07, 2.3), "x", 0.9, 0.13, m)
    for k, (x, z) in enumerate(((0.9, 1.9), (0.6, 2.5))):
        nut(add, f"nut{k}", (x, top_y + 0.07, z), 0.15, m)


def heavy(add, m):
    w, d, count = 10.0, 8.0, 3
    thick = ak.THICK["heavy"]
    skid_h = 1.1
    skids(add, "skid", (-3.4, 0.0, 3.4), d + 0.6, 1.1, skid_h, m)
    y = skid_h
    for i in range(count):
        f = Lay((0.08 * (i % 2), y, -0.06 * (i % 2)), 0.3 * (i - 1))
        ak.slab(add, f"slab{i}", f, rectangle(w, d), 0.0, thick, m["heavy"], 0.05, chamfer=0.4)
        y += thick + 0.07
    top_y = y - 0.07
    holes(add, "slab_top", f, ak.stud_points(rectangle(w, d), 0.85, 1.7), thick, 0.22, m)
    for k, x in enumerate((-2.2, 2.2)):
        strap(add, f"strap{k}", x, skid_h - 0.4, top_y + 0.01, d / 2 + 0.1, 0.7, 0.1, m["heavy"])
        ak.stud(add, f"strap{k}_buckle", Lay((x, top_y + 0.11, 0)), 0, d / 2 - 0.6, 0, 0.35, 0.22, m["rivet"], sides=6)
    for k, (x, z) in enumerate(((-w / 2 + 0.9, -d / 2 + 0.9), (w / 2 - 0.9, d / 2 - 0.9))):
        add(cylinder(f"eye{k}_base", (x, top_y + 0.12, z), 0.45, 0.24, m["rivet"], axis="y", segments=10, bevel=0.03))
        add(torus(f"eye{k}", (x, top_y + 0.75, z), 0.45, 0.12, m["rivet"], axis="x", segments=12))
    angle(add, "bracket0", Lay((-1.1, top_y + 0.07, 0.0), 90), 5.0, 1.4, 0.25, m["heavy"], m)
    angle(add, "bracket1", Lay((0.6, top_y + 0.07, 0.0), 90), 5.0, 1.4, 0.25, m["heavy"], m)
    for k in range(3):
        bolt(add, f"bolt{k}", (2.7, top_y + 0.07, -2.2 + 0.85 * k), "x", 1.4, 0.2, m)
    for k, (x, z) in enumerate(((2.6, 1.0), (3.4, 1.2), (3.0, 1.9))):
        nut(add, f"nut{k}", (x, top_y + 0.07, z), 0.24, m)


KITS = {"scrap": scrap, "plates": plates, "heavy": heavy}


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ak.materials()
    # The plates kit's plates are the fitted plates' steel before it weathered on a vehicle.
    m["kit_plates"] = tiled_material("KitPlates", "Corrosion_C_12.dds", 14, "Corrosion_C_12_n.dds", rough=0.6, metal=0.55, tint=(0.53, 0.55, 0.56))
    m["kit_steel"] = tiled_material("KitSteel", "basicGate.dds", 6, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.62, 0.63, 0.61))
    m["timber"] = tiled_material("Timber", "wood.png", 8, own=True, rough=0.8, tint=(0.8, 0.72, 0.6))
    used, items = [], []
    for tier in ak.TIERS:
        parts = []
        KITS[tier](parts.append, m)
        ob = join(tier, parts)
        settle(ob, 1.0)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, "MadBeepArmourKit", os.path.join(OUT_DIR, f"madbeep_armour_{tier}.mesh")))
        items.append((tier, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_armourkits.material"), "MadBeepArmourKit", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
