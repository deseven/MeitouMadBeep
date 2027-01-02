"""Builds the boats' screws as items in Blender (headless) and writes their meshes: each type in each size.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/boats/build_propellers.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials and a bronze, the game's textures tiled over the parts, ambient occlusion in the vertex
colours). Writes madbeep_propeller_<id>.mesh for every type in every size (lying flat, its shaft upright, its origin on the shaft at its
underside: item gives its hub's height over that, which the boats draw it fitted by) and madbeep_propellers.material (the materials
MadBeepPropeller<name>). --preview renders each beside a standing figure (path with -<id>) and all of them in a row (path), as build_engines
does; --icons draws their icons (icons.py: madbeep-propeller-<id>.png).

The screws themselves are in propellerkit.py.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, reset, tint_for_render, write_tiled_materials  # noqa: E402
from parts.boats.propellerkit import SIZES, TYPES, item, materials  # noqa: E402
from parts.items import render_preview  # noqa: E402


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = materials()
    used, items = [], []
    for size, (R, extra) in SIZES.items():
        for kind in TYPES:
            pid = f"{size}{kind}"
            ob, hub = item(pid, m)
            print(f"screw {pid}: radius {R}, hub {hub:.3f} over its underside")
            bake_vertex_ao(ob)
            used.extend(export_tiled(ob, "MadBeepPropeller", os.path.join(OUT_DIR, f"madbeep_propeller_{pid.replace('-', '_')}.mesh")))
            items.append((pid, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_propellers.material"), "MadBeepPropeller", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
