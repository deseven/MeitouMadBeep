"""Builds the Ox in Blender (headless) and writes the game meshes: the vehicle is made in salvage.py, what drives it in drive.py, its bodies in
bodies.py, its armour in armour.py.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/ox/build.py -- <textures dir> <out dir> [--picture <png>]

Writes madbeep_ox_body.mesh (the pod, the batteries' shell and trays, the rack, the frame and the bed's floor), madbeep_ox_bed.mesh (stakes, sides and
chest, drawn while no body is fitted), the bodies' madbeep_ox_cargo.mesh, madbeep_ox_seats.mesh and madbeep_ox_turrets.mesh, the suspensions'
madbeep_ox_axles.mesh and madbeep_ox_axles_lifted.mesh, madbeep_ox_armour_scrap.mesh, madbeep_ox_armour_plates.mesh, what is drawn with a motor
(madbeep_ox_motor.mesh) and with a battery (madbeep_ox_held_<size>.mesh, madbeep_ox_wedges.mesh), and madbeep_ox_salvage.material. Drawn from the game's
textures tiled over the parts, ambient occlusion and dirt in the vertex colours (blendkit's tiled export). The game draws the motors (build_motors.py),
the batteries (build_batteries.py), the tyres (build_tyres.py) and the guns itself; plain wheels are made here for the picture alone.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, bake_vertex_ao, cylinder, export_tiled, join, picture, placed, reset, suspension_frame, write_tiled_materials  # noqa: E402
from vehicles.ox import armour  # noqa: E402
from vehicles.ox import bodies  # noqa: E402
from vehicles.ox import drive  # noqa: E402
from vehicles.ox import salvage as ox  # noqa: E402

PREFIX = "MadBeepOxSalvage"


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ox.materials()
    looks, used = {}, []
    for name, build in (("madbeep_ox_body", lambda m: ox.build_body(m) + drive.build_drive(m)), ("madbeep_ox_bed", ox.build_bed),
                        ("madbeep_ox_axles", lambda m: ox.build_axles(m, False) + drive.build_gears(m, False)),
                        ("madbeep_ox_axles_lifted", lambda m: ox.build_axles(m, True) + drive.build_gears(m, True)),
                        ("madbeep_ox_cargo", bodies.build_cover), ("madbeep_ox_seats", bodies.build_benches), ("madbeep_ox_turrets", bodies.build_guns),
                        ("madbeep_ox_armour_scrap", armour.build_scrap), ("madbeep_ox_armour_plates", armour.build_plates),
                        ("madbeep_ox_motor", drive.build_motor), ("madbeep_ox_wedges", drive.build_wedges),
                        *((f"madbeep_ox_held_{size}", lambda m, size=size: drive.build_held(m, size)) for size in ("light", "medium", "heavy"))):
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
