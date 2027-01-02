"""Builds the suspensions (the Foxhound's forks too) and the AWD kit as items in Blender (headless) and writes their meshes.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/running/build_running.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials and runningkit's paints, the game's textures tiled over the parts, ambient occlusion in the
vertex colours). Writes madbeep_suspension_<kind>.mesh for every suspension kind of runningkit.KINDS, madbeep_drive_transfer.mesh (the AWD
kit), each with its origin the middle of its underside, and madbeep_running.material (the materials MadBeepRunning<name>). --preview
renders each beside a standing figure (path with -<kind>) and all of them in a row (path), as build_engines does; --icons draws their icons
(icons.py).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, tint_for_render, write_tiled_materials  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from parts.items import render_preview, settle  # noqa: E402
from parts.running import runningkit as rk  # noqa: E402


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    m.update(rk.materials())
    used, items = [], []
    for kind in rk.KINDS:
        parts = []
        rk.build(ek.Place(parts.append, m, tag=kind), kind)
        ob = join(kind, parts)
        settle(ob, 1.0)
        bake_vertex_ao(ob)
        mesh = "madbeep_drive_transfer.mesh" if kind == "transfer" else f"madbeep_suspension_{kind}.mesh"
        used.extend(export_tiled(ob, "MadBeepRunning", os.path.join(OUT_DIR, mesh)))
        items.append((kind, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_running.material"), "MadBeepRunning", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
