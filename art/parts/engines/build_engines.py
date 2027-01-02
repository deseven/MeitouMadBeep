"""Builds the engines as items in Blender (headless) and writes their meshes: each engine standing alone (enginekit's look of it).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/engines/build_engines.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]
        [--only <id>,<id>...]

Drawn as the vehicles are (blendkit's tiled export: the game's textures tiled over the parts, ambient occlusion in the vertex colours).
Writes madbeep_engine_<id>.mesh for every engine of enginekit.ENGINES (its origin the middle of its underside, its front, where it has
one, toward +z) and madbeep_engines.material. --preview renders every engine beside a standing figure (17 units tall) (path with -<id>),
and all of them in a row (path); --icons draws the engines' icons (icons.py); --only builds just the engines named (for looking at them:
the material script then lacks the others').
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import ARGS, OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, tint_for_render, write_tiled_materials  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from parts.items import render_preview  # noqa: E402

ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    used, items = [], []
    for name in ek.ENGINES:
        if ONLY and name not in ONLY:
            continue
        parts = []
        ek.build(ek.Place(parts.append, m, tag=name), name)
        ob = join(name, parts)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, "MadBeepEngine", os.path.join(OUT_DIR, f"madbeep_engine_{name}.mesh")))
        items.append((name, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_engines.material"), "MadBeepEngine", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
