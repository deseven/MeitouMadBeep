"""Builds the Knot in Blender (headless) and writes the game meshes: the drillers' small car, a light open buggy for two with a boiler behind the seats. The
drillers have no angle iron, they have old pipe, so its frame is welded of that: two rails along the floor, a hoop behind the seats and a second one behind the
boiler, tubes from one to the other over it and under its ends, two stays from the second hoop down to the tail, a low hoop in front under a short nose of
sheet. The boiler is a pale pressure vessel that lies across between the hoops, wider than the frame, over its firebox on the right and the open steam engine in the
middle (build_steam.py's meshes, placed by Knot.cs). Behind the seats' backs its water is in a flat tank on the right and its coal in an open bunker on the left,
and a pail of coal stands ready by the fire's door. A small bay lies over the rear axle. Beside the body: what the bay takes (a bench, a tool chest, a gun's stand)
and the armour.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/knot/build.py -- <textures dir> <out dir> [--quick] [--picture <png>] [--icons <dir>]

Made with the drillers' kit (kits/rigkit). --quick bakes with few samples.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, the origin in the middle of the physics box).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, picture, reset, suspension_frame, tiled_material as T, write_tiled_materials  # noqa: E402
from kits.rigkit import finish, materials, Mould, reseed  # noqa: E402
from vehicles.knot.armour import plates, scrap, skirts  # noqa: E402
from vehicles.knot.bay import bench, chest, turret  # noqa: E402
from vehicles.knot.body import axles, details, floor, helm, nose  # noqa: E402
from vehicles.knot.form import FRONT, REAR  # noqa: E402
from vehicles.knot.works import boiler, bunker, cradle, firebox, frame, scuttle, steam, water  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT, SAMPLES = ARGS[1], 12 if "--quick" in ARGS else 48


# --- all of it --------------------------------------------------------------------------------------------------------------------------------

def stock(m):
    """The stock tyres, for the picture: the game draws them from their slot."""
    x = Mould("wheels")
    for (hx, hy, hz), r, w in ((FRONT, 3.7, 1.36), (REAR, 4.43, 1.78)):
        for s in (-1, 1):
            x.turned((s * hx, hy, hz), "+x", [(-w, r * 0.62), (-w, r * 0.9), (-w * 0.72, r), (w * 0.72, r), (w, r * 0.9), (w, r * 0.62)], m["rubber"], 24)
    return [x.done()]


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT}/{folder}", exist_ok=True)
    reset()
    m = materials("cream", "lead")
    m["lead"]["tint"], m["flange"]["tint"], m["frame"]["tint"] = (0.50, 0.505, 0.51), (0.315, 0.285, 0.26), (0.229, 0.208, 0.188)
    m["accent"]["tint"] = (0.315, 0.245, 0.172)
    m["blue"] = T("Blue", "Scratch_C_13.dds", 13, "Scratch_C_13_n.dds", rough=0.85, tint=(0.30, 0.31, 0.312))
    m["lagging"] = T("Lagging", "Tiling_Cloth_diffuse.dds", 9, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.66, 0.70, 0.74))
    m["plain"] = T("Plain", "Scratch_C_45.dds", 18, "Scratch_C_45_n.dds", rough=0.8, metal=0.2, tint=(0.262, 0.243, 0.222))
    m["sheet"]["tint"] = (0.42, 0.352, 0.338)
    m["brown"] = T("Brown", "Corrosion_C_12.dds", 15, "Corrosion_C_12_n.dds", rough=0.9, metal=0.1, tint=(0.232, 0.2, 0.178))
    m["coal"] = T("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197))
    parts = []
    for part, seed in ((frame, 4), (boiler, 5), (nose, 6), (floor, 7), (helm, 12), (cradle, 11), (axles, 8), (firebox, 9), (steam, 14), (water, 15), (bunker, 16), (scuttle, 17), (details, 10)):
        reseed(seed)
        parts += part(m)
    used = finish("body", parts, f"{OUT}/meshes/madbeep_knot_body.mesh", "madbeep_knot_", low=-8, high=4, samples=SAMPLES)
    car = bpy.data.objects["body"]
    kits = [
        ("seats", bench, 21), ("cargo", chest, 22), ("gunmount", turret, 23), ("armour_scrap", scrap, 24), ("armour_plates", plates, 25), ("armour_skirts", skirts, 26)]
    for name, part, seed in kits:
        reseed(seed)
        used += finish(name, part(m), f"{OUT}/meshes/madbeep_knot_{name}.mesh", "madbeep_knot_", low=-8, high=4, samples=SAMPLES)
        bpy.data.objects[name].hide_render = True                             # the car shades each of them, they don't shade each other
    write_tiled_materials(f"{OUT}/materials/madbeep_knot_body.material", "madbeep_knot_", used, OUT)
    if PICTURE:
        picture([car], PICTURE, stock(m), beneath=[suspension_frame([(z, x - w, y) for (x, y, z), w in ((FRONT, 1.36), (REAR, 1.78))])])


main()
