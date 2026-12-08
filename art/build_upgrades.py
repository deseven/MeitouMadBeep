"""Builds the engine upgrades as items in Blender (headless) and writes their meshes: each kind of upgradekit at each tier it has.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_upgrades.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials, the game's textures tiled over the parts, ambient occlusion in the vertex colours). Writes
madbeep_upgrade_<kind>_<tier>.mesh for every kind and tier of upgradekit.TIERS (the light tier's model scaled by the tier's scale, its
origin the middle of its underside) and madbeep_upgrades.material (the materials MadBeepUpgrade<name>). --preview renders each beside a
standing figure (path with -<kind>_<tier>) and all of them in a row (path), as build_engines does; --icons draws their icons (icons.py:
madbeep-upgrade-<kind>-<tier>.png, square at the tier's footprint).
"""
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit as ek  # noqa: E402
import upgradekit as uk  # noqa: E402
from blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, tint_for_render, write_tiled_materials  # noqa: E402
from build_engines import render_preview  # noqa: E402


def settle(ob, scale):
    """Scales ob about the origin and moves it so that the middle of its underside is the origin (Blender's z is the game's y)."""
    me = ob.data
    me.transform(Matrix.Scale(scale, 4))
    xs, ys, zs = ([v.co[k] for v in me.vertices] for k in range(3))
    me.transform(Matrix.Translation(-Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))))
    me.update()


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    used, items = [], []
    for tier, (kinds, scale) in uk.TIERS.items():
        for kind in kinds:
            name = f"{kind}_{tier}"
            parts = []
            uk.build(ek.Place(parts.append, m, tag=name), kind, tier)
            ob = join(name, parts)
            settle(ob, scale)
            bake_vertex_ao(ob)
            used.extend(export_tiled(ob, "MadBeepUpgrade", os.path.join(OUT_DIR, f"madbeep_upgrade_{name}.mesh")))
            items.append((name, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_upgrades.material"), "MadBeepUpgrade", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
