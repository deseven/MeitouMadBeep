"""Builds the anchors and their lines in Blender (headless) and writes the game meshes (anchorkit has their shapes and their own spaces):
madbeep_anchor.mesh (the light fluke anchor: the Dogfish's, and the Pelican's drawn smaller), madbeep_anchor_heavy.mesh (the stockless one:
the Dugong's, and the Cetus' drawn larger), madbeep_chain_link.mesh and madbeep_chain_link_heavy.mesh (a link of each one's chain),
madbeep_grapnel.mesh (the small boats' grapnel: the Goby's, and the Cod's drawn larger) and madbeep_rope_link.mesh (a piece of its rope, laid
by the framework as a chain's links), and madbeep_anchor.material; prints each mesh's reach.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/boats/build_anchors.py -- <textures dir> <out dir> [--preview <png>]

--preview renders the anchors hanging side by side (the grapnel in front), and a short chain of each kind and a rope lying on a bed under
them.
"""
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, write_tiled_materials  # noqa: E402
from common.boatkit import render, render_setup, show_tints  # noqa: E402
from parts.boats import anchorkit as ak  # noqa: E402

PREFIX = "MadBeep"


def reach(ob, name):
    co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    game = np.stack([-co[:, 0], co[:, 2], co[:, 1]], axis=1)
    lo, hi = game.min(axis=0), game.max(axis=0)
    print(f"{name}: x {lo[0]:.2f}..{hi[0]:.2f}, y {lo[1]:.2f}..{hi[1]:.2f}, z {lo[2]:.2f}..{hi[2]:.2f}; {len(ob.data.polygons)} faces")


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ak.materials()
    used, objects = [], {}
    for name, kind in (("anchor", "basic"), ("anchor_heavy", "heavy"), ("grapnel", "grapnel")):
        ob = objects[name] = ak.build(kind, m)
        bake_vertex_ao(ob)
        reach(ob, name)
        used += export_tiled(ob, PREFIX, os.path.join(OUT_DIR, f"madbeep_{name}.mesh"))
    for name, kind in (("chain_link", "basic"), ("chain_link_heavy", "heavy")):
        ob = objects[name] = join(name, ak.link_parts(kind, m["iron"]), angle=70, weighted=False)
        reach(ob, name)
        used += export_tiled(ob, PREFIX, os.path.join(OUT_DIR, f"madbeep_{name}.mesh"))
    ob = objects["rope_link"] = join("rope_link", [ak.rope_piece(m["anchor_rope"])], angle=60, weighted=False)
    reach(ob, "rope_link")
    used += export_tiled(ob, PREFIX, os.path.join(OUT_DIR, "madbeep_rope_link.mesh"))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_anchor.material"), PREFIX, used, OUT_DIR)

    if PREVIEW:
        show_tints(m)
        from common.blendkit import B
        objects["anchor"].location = B((-8.0, 0.0, 0.0))
        objects["anchor_heavy"].location = B((8.0, 4.0, 0.0))
        objects["grapnel"].location = B((0.0, -4.0, 8.0))
        for ob in (objects["chain_link"], objects["chain_link_heavy"], objects["rope_link"]):
            ob.hide_render = True
        parts = []
        ak.chain(parts.append, "basic_run", (-14.0, -16.0, 6.0), (-2.0, -16.0, 6.0), "basic", m["iron"])
        ak.chain(parts.append, "heavy_run", (2.0, -16.0, 6.0), (16.0, -16.0, 6.0), "heavy", m["iron"])
        join("runs", parts, angle=70, weighted=False)
        # The rope's pieces at their pitch along a sagging line, every other one turned a quarter as the framework lays them.
        import math
        from mathutils import Matrix
        rope = []
        for i in range(30):
            s0, s1 = i * ak.ROPE_PITCH, (i + 1) * ak.ROPE_PITCH
            sag = [(-8.0 + 16.0 * t / (30 * ak.ROPE_PITCH), -15.0 + 0.04 * (t - 9) ** 2, 12.0) for t in (s0, s1)]
            mid = [(a + b) / 2 for a, b in zip(*sag)]
            run = Vector([b - a for a, b in zip(*sag)]).normalized()
            piece = ak.rope_piece(m["anchor_rope"], f"rope{i}")
            z = run
            x = z.cross(Vector((0.0, 1.0, 0.0))).normalized()
            y = z.cross(x)
            turn = Matrix((x, y, z)).transposed() @ Matrix.Rotation(math.pi / 2 * (i % 2), 3, "Z")
            c = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
            world = (c @ turn @ c.inverted()).to_4x4()
            world.translation = B(tuple(mid))
            piece.matrix_world = world
            rope.append(piece)
        cam = render_setup(None)
        render(cam, PREVIEW, [("", (10.0, 0.0, 45.0)), ("-side", (45.0, -2.0, 6.0)), ("-links", (2.0, -8.0, 16.0))], target=(0.0, -8.0, 0.0))
        render(cam, PREVIEW, [("-grapnel", (6.0, -2.0, 20.0))], target=(0.0, -8.0, 8.0))
        render(cam, PREVIEW, [("-rope", (3.0, -10.0, 20.0))], target=(0.0, -13.5, 12.0))


main()
