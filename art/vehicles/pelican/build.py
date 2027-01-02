"""Builds the Pelican in Blender (headless) and writes the game meshes: the barge yard's landing boat, the Dugong's little sister. A short, deep,
round-cornered tub of brown plate with its bow cut out: that piece, with the hull's own strake and rolled rim, hangs between two heavy posts as the ramp.
The rim runs low along the open hold and rises to both ends. The ramp's two hoisting ropes come up out of the stern deck, run forward under the rims through
the frames and go over a great sheave on each post, where a short chain holds the ramp; so nothing crosses the hold, and with the ramp down the chains hang
from the posts (the game draws a lowered ramp longer, so what hangs on it belongs to the hull). On the stern deck a wheelhouse made for a bigger boat stands
from bulwark to bulwark, with a way through it to the kedge anchor, a funnel at either back corner, and before it the yard's twin poles over the ramp's winch.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/pelican/build.py -- <textures dir> <out dir>

Writes madbeep_pelican_body.mesh; the parts that move: _ramp (its origin on the hinge line's middle, lying along -z), _rudder (its origin on its stock,
RUDDER), _drum and _sheave (their axles through their origins along x: DRUM, SHEAVE; they turn with the ramp); the armour: _armour_scrap, _armour_plates and
_armour_plates_ramp (the shield on the ramp, its origin on the hinge, standing as on the closed ramp); madbeep_pelican_yard.material; with --picture <file> the
picture from above for the vehicle's window.

Game space (10 to a metre; x across, +x the left, y up, z forward): the physics box is 44 by 14 by 130, floating 9 deep: the water is at y 2. The hold is
free over its floor at y 7 for x +-19 and z -47..62, and between the posts for x +-15; the ramp is hinged at (0, 7, 65), 30 wide and 22 long.
"""
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, picture, placed, reset, write_tiled_materials  # noqa: E402
from kits.bargekit import finish, moved, reseed  # noqa: E402
from vehicles.pelican.armour import build_plates, build_ramp_plate, build_scrap  # noqa: E402
from vehicles.pelican.form import CLOSED, DRUM, HINGE, PREFIX, RUDDER, SHEAVE  # noqa: E402
from vehicles.pelican.moving import alone, build_drum, build_ramp, build_rudder, build_sheave, moving  # noqa: E402
from vehicles.pelican.stern import build_aft, build_bulkhead, build_house, build_mast  # noqa: E402
from vehicles.pelican.tub import build_bow, build_hold, build_ropes, build_side, paints, tub  # noqa: E402


def main():
    reset()
    reseed(7)
    m = paints()
    t = tub()
    parts = t.shell(m, 16.0) + build_hold(m, t) + build_ropes(m, t) + build_side(m, t) + build_bow(m, t) + build_bulkhead(m, t) + build_house(m, t) + build_mast(m, t) + build_aft(m, t)
    used = finish("body", parts, f"{OUT_DIR}/madbeep_pelican_body.mesh", PREFIX, low=-8.0, high=12.0)
    used += moving("ramp", build_ramp(m, t), HINGE, CLOSED, ("body",))
    used += moving("rudder", moved(build_rudder(m), -RUDDER[0], -RUDDER[1], -RUDDER[2]), RUDDER, beside=("body",))
    used += moving("drum", build_drum(m), DRUM)
    used += moving("sheave", build_sheave(m), SHEAVE)
    alone("body")
    used += finish("armour_scrap", build_scrap(m, t), f"{OUT_DIR}/madbeep_pelican_armour_scrap.mesh", PREFIX, low=-8.0, high=12.0)
    alone("body")
    used += finish("armour_plates", build_plates(m, t), f"{OUT_DIR}/madbeep_pelican_armour_plates.mesh", PREFIX, low=-8.0, high=12.0)
    used += moving("armour_plates_ramp", build_ramp_plate(m), HINGE, beside=("body", "ramp"))
    write_tiled_materials(f"{OUT_DIR}/madbeep_pelican_yard.material", PREFIX, used, OUT_DIR)
    if PICTURE:
        alone("body", "ramp", "drum", "sheave")
        body, ramp_, drum, sheave = (bpy.data.objects[name] for name in ("body", "ramp", "drum", "sheave"))
        planks = bmesh.new()                                # without the hold's planks: their joints would be all one saw
        planks.from_mesh(body.data)
        bmesh.ops.delete(planks, geom=[f for f in planks.faces if body.data.materials[f.material_index].name == m["timber"].name], context="FACES")
        planks.to_mesh(body.data)
        picture([body], PICTURE, [placed(ramp_, HINGE, CLOSED), placed(drum, DRUM), *(placed(sheave, (s * SHEAVE[0], *SHEAVE[1:])) for s in (1, -1))])


main()
