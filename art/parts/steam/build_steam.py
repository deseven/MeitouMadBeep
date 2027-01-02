"""Writes the meshes of the vehicles' steam engine (steamkit.py).

    KENSHI_PATH=<Kenshi> blender -b --factory-startup --python art/parts/steam/build_steam.py -- art/textures mod

madbeep_steam_engine.mesh stands still. What moves: the crank with its flywheel (crank), and what is drawn once a cylinder, a connecting rod
(rod), a crosshead with its piston rod (slide) and an eccentric's rod (valve).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import reset, write_tiled_materials  # noqa: E402
from kits import rigkit as rk  # noqa: E402
from parts.steam import steamkit as sk  # noqa: E402

TEXTURES, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
SAMPLES = 8 if "--quick" in sys.argv else 48


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT}/{folder}", exist_ok=True)
    reset()
    m, used = sk.materials("cream", "lead"), []
    for seed, (name, part) in enumerate(sk.parts(m).items(), 3):
        rk.reseed(seed)
        used += rk.finish(name, part(), f"{OUT}/meshes/madbeep_steam_{name}.mesh", "madbeep_steam_", low=-6, high=2, samples=SAMPLES)
        bpy.data.objects[name].hide_render = True                             # they don't shade each other
    write_tiled_materials(f"{OUT}/materials/madbeep_steam.material", "madbeep_steam_", used, OUT)


main()
