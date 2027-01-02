"""Writes the meshes and the icons of the electric motors (motorkit.py).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/electric/build_motors.py -- art/textures mod [--icons mod/icons] [--only <part of a name>] [--quick]

madbeep_motor_<type>_<tier>.mesh for the types mk1, mk2 and mk3 and the tiers light, medium and heavy, and madbeep_motors.material. --only leaves the
material script alone; --quick bakes roughly.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import ARGS, OUT_DIR, reset, write_tiled_materials  # noqa: E402
from parts import partskit as pk  # noqa: E402
from parts.electric import motorkit as mk  # noqa: E402

ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
SAMPLES = 12 if "--quick" in ARGS else 96


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT_DIR}/{folder}", exist_ok=True)
    reset()
    m, used = pk.materials(), []
    for i, tier in enumerate(mk.TIERS):
        for k, kind in enumerate(mk.TYPES):
            name = f"motor_{kind}_{tier}"
            if ONLY not in name:
                continue
            pk.reseed(10 * i + k)
            used += pk.finish(name, mk.motor(kind, tier, m), f"{OUT_DIR}/meshes/madbeep_{name}.mesh", "MadBeepMotor", mk.size(tier), SAMPLES, seed=3.7 * i + k)
    if not ONLY:
        write_tiled_materials(f"{OUT_DIR}/materials/madbeep_motors.material", "MadBeepMotor", used, OUT_DIR)


main()
