"""Builds the gearboxes as items in Blender (headless) and writes their meshes: each kind of gearboxkit at each tier.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/engines/build_gearboxes.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials, the game's textures tiled over the parts, ambient occlusion in the vertex colours). Writes
madbeep_gearbox_<kind>_<tier>.mesh for every kind of gearboxkit.KINDS and tier of gearboxkit.TIERS (the light tier's model scaled by the
tier's scale, its origin the middle of its underside, the bell housing toward +z) and madbeep_gearboxes.material (the materials
MadBeepGearbox<name>). --preview renders each beside a standing figure (path with -<kind>_<tier>) and all of them in a row (path), as
build_engines does; --icons draws their icons (icons.py: madbeep-gearbox-<kind>-<tier>.png at the tier's footprint).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, tint_for_render, write_tiled_materials  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from parts.engines import gearboxkit as gk  # noqa: E402
from parts.items import render_preview, settle  # noqa: E402


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    used, items = [], []
    for tier, scale in gk.TIERS.items():
        for kind in gk.KINDS:
            name = f"{kind}_{tier}"
            parts = []
            gk.build(ek.Place(parts.append, m, tag=name), kind, tier)
            ob = join(name, parts)
            settle(ob, scale)
            bake_vertex_ao(ob)
            used.extend(export_tiled(ob, "MadBeepGearbox", os.path.join(OUT_DIR, f"madbeep_gearbox_{name}.mesh")))
            items.append((name, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_gearboxes.material"), "MadBeepGearbox", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
