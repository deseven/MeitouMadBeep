"""Builds the Geep in Blender (headless) and writes the game meshes: a small open car for one that goes anywhere, kept alive by whoever drives it: a red tub of
heavy sheet on angle iron, a green bonnet with the windscreen's frame folded down on it, two fenders that stand free, an upright face of bars; behind the seat a
plain hoop and what one person needs for a week, tied down.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/geep/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>] [--bare]

Writes madbeep_geep_body.mesh (skin.py, front.py, gear.py, load.py, over the measures and the frame in form.py); the folded windscreen
_screen, drawn while no roof is on, and the hardtop _cabin (top.py), drawn in its place; what shows of the two flat engines, _engine_six and _engine_flat4,
and the scrap armour _armour_scrap (fits.py); the track units that the Geep and the Puma wear, madbeep_track_*.mesh (track.py); and
madbeep_geep.material. The game draws the tyres with build_tyres.py's models: the wheel here is the window's picture's. What the paint is says one table,
skin.PAINT; --bare leaves the red and the green away.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, the origin in the middle of the physics box, 15 by 6 by 24):
the wheels at (+-6.3, -3, +-7.6), radius 3; the seat's point, 4.5 under its cushion, is the code's (0, -4.5, -4.5). Blender gets (-x, z, y)."""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import ARGS, OUT_DIR, PICTURE, bake_vertex_ao, export_tiled, join, picture, placed, reset, suspension_frame, write_tiled_materials  # noqa: E402
from vehicles.geep import fits  # noqa: E402
from vehicles.geep import form as gf  # noqa: E402
from vehicles.geep import front  # noqa: E402
from vehicles.geep import gear  # noqa: E402
from vehicles.geep import load  # noqa: E402
from vehicles.geep import skin  # noqa: E402
from vehicles.geep import top  # noqa: E402
from vehicles.geep import track  # noqa: E402

PREFIX = "MadBeepGeep"
# The meshes and the makers of each, every one with a chance of its own, so that a change in one leaves every stain on the others where it is.
MESHES = {
    "body": (gf.under, gf.floor, gf.bay, skin.tub, front.bonnet, front.face, front.fenders, front.bumper, gear.driver, gear.seat, gear.hoop, load.load, load.spare,
        load.can, load.tail, load.sides, front.ears),
    "screen": (front.screen,),
    "cabin": (top.windscreen, top.roof, top.wall, top.quarters),
    "engine_six": (fits.six,),
    "engine_flat4": (fits.flat4,),
    "armour_scrap": (fits.before_radiator, fits.at_entries, fits.behind_seat),
}


def wheel(m):
    """A plain tyre on its disc, centred on the origin with its axle along x, for the picture."""
    r, h, rim = gf.WHEEL_RADIUS, gf.WHEEL_WIDTH / 2, 1.85
    tyre = [(-h * 0.7, rim), (-h, r - 0.5), (-h * 0.8, r), (h * 0.8, r), (h, r - 0.5), (h * 0.7, rim)]
    return [fk.revolve("tyre", (0, 0, 0), (1, 0, 0), tyre, m["dark"], 24), fk.revolve("disc", (0, 0, 0), (1, 0, 0), [(-0.3, 0), (-0.3, rim), (0.3, rim), (0.3, 0)],
        m["steel"], 18)]


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    used = []

    def write(ob, file, dirt=None):
        used.extend(export_tiled(ob, PREFIX, os.path.join(OUT_DIR, f"madbeep_{file}.mesh"), dirt))

    # The track units first, with nothing of the Geep's there yet.
    units = track.materials()
    standing = track.car(units)
    for name, make in track.units():
        standing.append(join(name, make(units)))
        bake_vertex_ao(standing[-1])
        write(standing[-1], name)
    for ob in standing:
        bpy.data.objects.remove(ob)
    bare = "--bare" in ARGS
    m, dirt = skin.materials(bare) | {"rubber": units["rubber"]}, skin.dirt(bare)
    # The spare tyre is of the belt's material, but in its own tint: each mesh takes the tint its material has when it is written.
    m["rubber"]["tint"] = (0.7, 0.7, 0.7)
    made = {}
    for name, makers in MESHES.items():
        parts = []
        for i, make in enumerate(makers):
            make(gf.Smith(parts.append, 40 + i), m)
        made[name] = join(name, parts)
        # Each part's light is the body's beside it, never another part's.
        for other, ob in made.items():
            ob.hide_render = other not in ("body", name)
        bake_vertex_ao(made[name])
        write(made[name], f"geep_{name}", dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_geep.material"), PREFIX, used, OUT_DIR)

    if PICTURE:
        stock = join("wheel", wheel(m))
        rows = (gf.WHEEL_Z, -gf.WHEEL_Z)
        for ob in made.values():
            ob.hide_render = False
        picture([made["body"], made["screen"]], PICTURE, [placed(stock, (side * gf.WHEEL_X, -3.0, z)) for side in (-1, 1) for z in rows],
                beneath=[suspension_frame([(z, gf.WHEEL_X - gf.WHEEL_WIDTH / 2, -3.0) for z in rows])])


main()
