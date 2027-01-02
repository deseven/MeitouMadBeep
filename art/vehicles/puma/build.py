"""Builds the Puma in Blender (headless) and writes the game meshes: a small pickup made by a smith after one that had worn out, of heavy plates cut by
hand, lapped over one another and bolted to a frame of angle iron, with one door in ochre; a closed cab for two, behind it a bed of weathered boards
between irons that takes one of the kits.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/puma/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_puma_body.mesh (skin.py); the three suspensions madbeep_puma_axles.mesh, _axles_lifted and _axles_long at the height their wheels
rest at (form.py); the bed's kits madbeep_puma_seats.mesh, _cargo and _turret (kits.py); the armour madbeep_puma_armour_scrap.mesh and
_armour_plates, each with what hangs over the rear wheels in a mesh of its own, _skirts_scrap and _skirts_plates, for the wide tyres stand out past
that (armour.py); and madbeep_puma.material. The game draws the tyres with build_tyres.py's models: the wheel here is the window's picture's.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward) with the cab's back near z -4, then moved
SHIFT forward so that its length is centred on the origin: what the code places (seats, lamps, exhausts, the gun) is SHIFT further forward than it
is drawn. The measures both share are form.py's. The ground is at y -6.7 on the stock suspension. Blender gets (-x, z, y).
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import OUT_DIR, PICTURE, bake_vertex_ao, export_tiled, join, picture, placed, reset, suspension_frame, write_tiled_materials  # noqa: E402
from kits.yardkit import Yard  # noqa: E402
from vehicles.puma import armour  # noqa: E402
from vehicles.puma import form as pf  # noqa: E402
from vehicles.puma import kits  # noqa: E402
from vehicles.puma import skin  # noqa: E402

PREFIX = "MadBeepPuma"
# How much lower than the stock suspension the others hold the wheels at rest (the code's lifts).
LIFTS = {"axles": 0.0, "axles_lifted": 1.0, "axles_long": 1.8}
KITS = {"seats": kits.benches, "cargo": kits.racks, "turret": kits.pedestal}
ARMOUR = {"armour_scrap": armour.scrap, "skirts_scrap": armour.scrap_skirts, "armour_plates": armour.plates, "skirts_plates": armour.plate_skirts}


def wheel(m):
    """A plain tyre on its disc, centred on the origin with its axle along x, for the picture."""
    r, h, rim = pf.WHEEL_RADIUS, pf.WHEEL_WIDTH / 2, 2.2
    tyre = [(-h * 0.7, rim), (-h, r - 0.5), (-h * 0.8, r), (h * 0.8, r), (h, r - 0.5), (h * 0.7, rim)]
    return [fk.revolve("tyre", (0, 0, 0), (1, 0, 0), tyre, m["dark"], 24), fk.revolve("disc", (0, 0, 0), (1, 0, 0), [(-0.3, 0), (-0.3, rim), (0.3, rim), (0.3, 0)], m["steel"], 18)]


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m, used = skin.materials(), []

    def write(name, parts):
        ob = join(name, parts)
        for v in ob.data.vertices:
            v.co.y += pf.SHIFT
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, PREFIX, os.path.join(OUT_DIR, f"madbeep_puma_{name}.mesh"), skin.dirt))
        return ob

    def made(build, seed, *args):
        parts = []
        build(Yard(parts.append, seed), m, *args)
        return parts

    body = write("body", skin.build_body(m))
    axles = {name: write(name, made(pf.axles, 7, lift)) for name, lift in LIFTS.items()}
    for i, (name, build) in enumerate((KITS | ARMOUR).items()):
        write(name, made(build, 20 + i))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_puma.material"), PREFIX, used, OUT_DIR)

    if PICTURE:
        stock = join("wheel", wheel(m))
        rows = ((pf.FRONT_X, pf.FRONT_Z + pf.SHIFT), (pf.REAR_X, pf.REAR_Z + pf.SHIFT))
        picture([body, axles["axles"]], PICTURE, [placed(stock, (side * x, pf.HUB_Y, z)) for x, z in rows for side in (-1, 1)],
                beneath=[suspension_frame([(z, x - pf.WHEEL_WIDTH / 2, pf.HUB_Y) for x, z in rows])])


main()
