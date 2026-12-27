"""Builds the Ox in Blender (headless) and writes the game meshes: the vehicle is made in ox_salvage.py, its bodies in ox_bodies.py, its armour in
ox_armour.py.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_ox.py -- <textures dir> <out dir> [--picture <png>]

Writes madbeep_ox_body.mesh (the pod, the engine's shell, the rack, the frame and the bed's floor), madbeep_ox_bed.mesh (stakes, sides and chest, drawn
while no body is fitted), the bodies' madbeep_ox_cargo.mesh, madbeep_ox_seats.mesh and madbeep_ox_turrets.mesh, the suspensions' madbeep_ox_axles.mesh
and madbeep_ox_axles_lifted.mesh, madbeep_ox_armour_scrap.mesh, madbeep_ox_armour_plates.mesh, and madbeep_ox_salvage.material. Drawn from the game's
textures tiled over the parts, ambient occlusion and dirt in the vertex colours (blendkit's tiled export). The game draws the engine (build_engines.py),
the tyres (build_tyres.py) and the guns itself; plain wheels are made here for the picture alone.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ox_armour  # noqa: E402
import ox_bodies  # noqa: E402
import ox_salvage as ox  # noqa: E402
from blendkit import (OUT_DIR, PICTURE, bake_vertex_ao, cylinder, export_tiled, join, picture, placed, reset, suspension_frame,  # noqa: E402
                      write_tiled_materials)

PREFIX = "MadBeepOxSalvage"


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ox.materials()
    looks, used = {}, []
    for name, build in (("madbeep_ox_body", ox.build_body), ("madbeep_ox_bed", ox.build_bed),
                        ("madbeep_ox_axles", lambda m: ox.build_axles(m, False)), ("madbeep_ox_axles_lifted", lambda m: ox.build_axles(m, True)),
                        ("madbeep_ox_cargo", ox_bodies.build_cover), ("madbeep_ox_seats", ox_bodies.build_benches), ("madbeep_ox_turrets", ox_bodies.build_guns),
                        ("madbeep_ox_armour_scrap", ox_armour.build_scrap), ("madbeep_ox_armour_plates", ox_armour.build_plates)):
        ob = looks[name] = join(name, build(m))
        bake_vertex_ao(ob)
        used += export_tiled(ob, PREFIX, os.path.join(OUT_DIR, name + ".mesh"), ox.dirt)
        print(f"{name}: {sum(len(f.vertices) - 2 for f in ob.data.polygons)} triangles")
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_ox_salvage.material"), PREFIX, used, OUT_DIR)
    if PICTURE:
        wheels = [placed(cylinder(f"wheel{x}{z}", (0, 0, 0), 5, w, m["dark"], bevel=0.6), (x, ox.HUB_Y, z), (0, 1.5707963, 0))
                  for z, reach, w in ((ox.FRONT_Z, ox.WHEEL_X, 3.2), (ox.REAR_Z, ox.REAR_X, 6.1)) for x in (-reach, reach)]
        wheels.append(placed(cylinder("spare", (0, 0, 0), 4.8, 3.6, m["dark"], bevel=0.6), ox.SPARE, (1.5707963, 0, 0)))
        picture([looks["madbeep_ox_body"], looks["madbeep_ox_bed"], looks["madbeep_ox_axles"]], PICTURE, wheels,
                beneath=[suspension_frame([(ox.FRONT_Z, 8.4, ox.HUB_Y), (ox.REAR_Z, 5.85, ox.HUB_Y)])])


main()
