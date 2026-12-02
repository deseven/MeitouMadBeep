"""Builds the kayak in Blender (headless), bakes its texture and writes the game mesh.

    Blender -b --factory-startup --python build_kayak.py -- <textures dir> <out dir> [--preview <png>] [--no-bake]

A hide-over-frame kayak: the hull lofted from cross-sections, a wooden cockpit rim with a dark spray cover the rider's legs go under, rope lines
on the decks, a bundle on the back deck and a paddle resting across the front. The textures dir holds hide.png, wood.png and rope.png.
Output: meitou_kayak.mesh / .png / .material. Game vehicle space (units of 10 cm, x across, y up, z forward); the physics box is 7 by 4 by 40,
its bottom 1.5 under the water at rest, so the water line is at y -0.5.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (BAKE, OUT_DIR, PREVIEW, B, atlas, box, export, join, material, mesh_object, preview, reset, show_baked, torus, tube,
                      unwrap, write_material)

LENGTH, BEAM = 40.0, 7.0
STATIONS, AROUND = 33, 20


def section(z):
    """The hull's cross-section at z: half beam, keel depth below and deck height above the sheer line, and the sheer's height."""
    t = z / (LENGTH / 2)
    width = BEAM / 2 * max(0.0, 1 - t * t) ** 0.6
    keel = 2.0 * max(0.0, 1 - t ** 4) ** 0.5
    deck = 0.9 * max(0.0, 1 - t * t) ** 0.5
    sheer = 0.6 + 1.2 * t ** 4
    return width, keel, deck, sheer


def hull(mat):
    """The hull: rings of points round each station joined into quads, the ends closed on the stem points."""
    bm = bmesh.new()
    rings = []
    for i in range(1, STATIONS - 1):
        z = -LENGTH / 2 + LENGTH * i / (STATIONS - 1)
        width, keel, deck, sheer = section(z)
        ring = []
        for k in range(AROUND):
            a = 2 * math.pi * k / AROUND
            y = sheer + (deck * math.sin(a) if math.sin(a) > 0 else keel * math.sin(a))
            ring.append(bm.verts.new(B((width * math.cos(a), y, z))))
        rings.append(ring)
    for r in range(len(rings) - 1):
        for k in range(AROUND):
            a, b = rings[r][k], rings[r][(k + 1) % AROUND]
            c, d = rings[r + 1][(k + 1) % AROUND], rings[r + 1][k]
            bm.faces.new((a, b, c, d))
    for ring, z, flip in ((rings[0], -LENGTH / 2, True), (rings[-1], LENGTH / 2, False)):
        stem = bm.verts.new(B((0, section(z)[3] + 0.3, z)))
        for k in range(AROUND):
            face = (ring[k], ring[(k + 1) % AROUND], stem)
            bm.faces.new(face[::-1] if flip else face)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object("hull", bm, mat)


def lines(mat):
    """Rope lines criss-crossing the decks, and the deck's ridge cord."""
    parts = []
    for name, z0, z1 in (("fore", 4.0, 15.0), ("aft", -15.0, -5.5)):
        points = []
        for i in range(7):
            z = z0 + (z1 - z0) * i / 6
            width, _, deck, sheer = section(z)
            side = 1 if i % 2 == 0 else -1
            points.append((side * width * 0.85, sheer + 0.15, z))
        parts.append(tube(f"lines_{name}", points, 0.12, mat, sides=6))
    return parts


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = {
        "hide": material("hide", "hide.png", 10, 0.75),
        "wood": material("wood", "wood.png", 8, 0.7),
        "rope": material("rope", "rope.png", 3, 0.9),
    }
    parts = [hull(m["hide"])]

    # The cockpit: a wooden rim round an oval opening and the dark spray cover inside it, the rider's legs under the front deck.
    rim = torus("rim", (0, 1.65, -2.5), 2.4, 0.3, m["wood"], axis="y")
    rim.scale = (0.75, 1.5, 1)
    parts.append(rim)
    cover = torus("cover", (0, 1.45, -2.5), 1.2, 1.15, m["hide"], axis="y")
    cover.scale = (0.75, 1.5, 0.25)
    parts.append(cover)

    parts.extend(lines(m["rope"]))

    # The bundle on the back deck, lashed down.
    parts.append(box("bundle", (-1.6, 1.4, -12.5), (1.6, 3.2, -8.5), m["hide"], 0.6))
    parts.append(tube("lash", [(-1.8, 1.3, -10.5), (-1.8, 3.4, -10.5), (1.8, 3.4, -10.5), (1.8, 1.3, -10.5)], 0.15, m["rope"], sides=6))

    # The paddle resting across the front deck, its blades past both sides.
    parts.append(tube("shaft", [(-11, 2.1, 4.5), (11, 2.1, 4.5)], 0.25, m["wood"], sides=8))
    for side in (-1, 1):
        parts.append(box(f"blade{side}", (side * 10.5 - 1.6, 1.95, 3.2), (side * 10.5 + 1.6, 2.25, 5.8), m["wood"], 0.12))

    kayak = join("kayak", parts)
    unwrap(kayak)
    if BAKE:
        atlas(kayak, 2048, os.path.join(OUT_DIR, "meitou_kayak.png"))
    export(kayak, "MeitouKayak", os.path.join(OUT_DIR, "meitou_kayak.mesh"))
    write_material(os.path.join(OUT_DIR, "meitou_kayak.material"), [("MeitouKayak", "meitou_kayak.png")])

    if PREVIEW:
        if BAKE:
            show_baked(kayak, "meitou_kayak.png")
        preview([kayak], PREVIEW)


main()
