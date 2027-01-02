"""Builds the Well in Blender (headless) and writes the game meshes: the drillers' wellhead that flies by steam (kits/rigkit), all of it pipe. One upright line and
one lying one make it, and they meet in a casting on three bent legs. Upright: the drill bit drawn up into the gear case, the wellhead's column with its main
valve and its cross, on top of it the rotor. Lying: a long pipe that carries the boiler, a riveted ball over an upright firebox, and the chimney, then climbs to the
small rotor, narrower from joint to joint. Under it hang two thinner pipes side by side. They hold the water's tank, a drum under the seat before the column, and
behind the column the open steam engine (build_steam.py's meshes, placed by Well.cs), in line with the gears that turn the rotor; on its right is the bunker, whose
screw feeds the fire. Then they go on along the tail with fins, where the used steam turns to water again. The pilot sits before the column between the two front legs.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/well/build.py -- <textures dir> <out dir> [--count] [--picture <png>]

Writes madbeep_well_body.mesh, madbeep_well_screw.mesh, madbeep_well_armour_scrap.mesh, madbeep_well_rotor.mesh, madbeep_well_rotor_long.mesh,
madbeep_well_tailrotor.mesh and madbeep_well_well.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the physics box's middle), the ground at
rest at y -11.2. HUB, TAIL, SEAT, FEET, SHAFT, SIZE, FEED, WATER, BIN, the chimney's mouth and the condenser's vent are Well.cs's.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import B, PICTURE, picture, reset, tiled_material as T_, write_tiled_materials  # noqa: E402
from kits.rigkit import finish, flat, materials, reseed  # noqa: E402
from parts.steam import steamkit  # noqa: E402
from vehicles.well.armour import armour  # noqa: E402
from vehicles.well.fire import boiler, chimney, firebox, steam  # noqa: E402
from vehicles.well.form import FEED, GROUND, HUB, SHAFT, SIZE, TAIL, chance, m  # noqa: E402
from vehicles.well.place import place, things  # noqa: E402
from vehicles.well.rotors import TURN, rotor, tailrotor  # noqa: E402
from vehicles.well.stand import column, condenser, cradle, legs, tail  # noqa: E402
from vehicles.well.stores import bunker, screw, water  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1:][1]
PREFIX = "madbeep_well_well_"


def alone(name, make, seed):
    """Finishes a part that turns. It is built round the origin, where anything else that stands there would shade it."""
    for ob in bpy.data.objects:
        ob.hide_render = True
    return finish(name, make(), f"{OUT}/meshes/madbeep_well_{name}.mesh", PREFIX, low=-40, high=-39, seed=seed)


def main():
    reset()
    reseed(4)
    m.update(materials("cream", "lead"), coal=T_("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197)))
    parts = legs() + tail() + cradle() + column() + boiler() + firebox() + chimney() + steam() + condenser() + bunker() + water() + place() + things()
    if "--count" in sys.argv:
        for ob in flat(parts):
            print("TRIANGLES", ob.name, sum(len(q.vertices) - 2 for q in ob.data.polygons))
    used = finish("body", parts, f"{OUT}/meshes/madbeep_well_body.mesh", PREFIX, low=GROUND, high=2.0)
    used += finish("armour_scrap", armour(), f"{OUT}/meshes/madbeep_well_armour_scrap.mesh", PREFIX, low=GROUND, high=2.0, seed=2)
    used += alone("screw", screw, 4)
    chance(6, 1864)
    used += alone("rotor", lambda: rotor(42), 3)
    used += alone("rotor_long", lambda: rotor(48), 3)
    used += alone("tailrotor", tailrotor, 5)
    write_tiled_materials(f"{OUT}/materials/madbeep_well_well.material", PREFIX, used, OUT)
    if PICTURE:
        turning = [bpy.data.objects[name].copy() for name in ("rotor", "tailrotor")]
        for ob, at in zip(turning, (HUB, TAIL)):
            ob.location = B(at)
        turning[0].rotation_euler.z = math.radians(45 - TURN)                      # its blades between the slots' places
        stands = [bpy.data.objects[name] for name in ("body", "screw")]
        stands[1].location = B(FEED)
        for ob in turning + stands:
            ob.hide_render = False
        picture(stands + steamkit.engine(m, SHAFT, SIZE, 90), PICTURE, turning)


main()
