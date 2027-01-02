"""Builds the Bear in Blender (headless) and writes its meshes: a small landing barge of the barge yard set down between two full-length tracks. One riveted tub
of brown plate, flat below and raked up at its bow, its foot down between the belts; the yard's thick strake runs round its bow and on along the edges of the broad
shelves over the tracks. Amidships the tub is a strongbox: walls to the crew's chins and over them a deep square-cut lid in old pale paint, a slit left between the
two; ahead of it a round-cornered shield of the tub's plate with a band right across it for the crew's eyes and a port at each side, their shutters thrown up. Behind it
the tub goes on as an open hold with a gate in its stern, before it as a low foredeck, so that they see the ground ahead of the bow.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/bear/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Made of the barge yard's parts (bargekit.py) and, what that kit lacks, in its manner. Writes madbeep_bear_body.mesh; the running gear's madbeep_bear_fulltrack.mesh (the
frames, the struts under the shelves, the axles) and what turns or runs in it: madbeep_bear_sprocket, _roadwheel, _idler, _roller and _link.mesh; what the hold takes:
madbeep_bear_hold, _cabin and _guns.mesh; the armour's stages: madbeep_bear_armour_scrap, _plates and _heavy.mesh; and madbeep_bear_barge.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), the ground at GROUND. Vehicles/Bear.cs has the seats, the
lamps, the funnel's mouth, the wheels, the belts and the boxes at form.py's constants.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, picture, placed, reset, suspension_frame, tiled_material, write_tiled_materials  # noqa: E402
from kits.bargekit import finish, materials, reseed  # noqa: E402
from vehicles.bear.armour import heavy, plates, scrap  # noqa: E402
from vehicles.bear.form import FOOT, GROUND, IDLER, IDLER_R, LINKS, PREFIX, ROAD_R, ROAD_Y, ROADS, ROLLER_R, ROLLERS, SPROCKET, SPROCKET_R, TEETH, TRACK_X  # noqa: E402
from vehicles.bear.gear import belt, fulltrack, link, roller, track_wheel  # noqa: E402
from vehicles.bear.hold import cabin, cargo, gundeck  # noqa: E402
from vehicles.bear.tub import body, Hull  # noqa: E402


def paints():
    """The yard's materials, and the Bear's own: the strake's worn iron, cast wheels, the hold's planks, its dark shelves, what the strongbox is lined with, and the blue of
    everything that opens."""
    m = materials("umber", "bone")
    T, rust = tiled_material, ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds")
    m["house"] = T("House", "Scratch_C_82.dds", 27, rough=0.9, bump=False, tint=(0.50, 0.452, 0.418))
    m["worn"] = T("Worn", rust[0], 9, rust[1], rough=0.7, tint=(0.52, 0.47, 0.41))
    m["steel"] = T("Steel", rust[0], 9, rust[1], rough=0.8, tint=(0.235, 0.217, 0.218))
    m["cast"] = T("Cast", rust[0], 10, rust[1], rough=0.85, tint=(0.40, 0.36, 0.33))
    m["plank"] = T("Plank", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.62, 0.61, 0.60))
    m["shelf"] = T("Shelf", "Diamondplate2.dds", 6, rough=0.9, tint=(0.62, 0.50, 0.40))
    m["lining"] = T("Lining", rust[0], 14, rust[1], rough=0.9, tint=(0.34, 0.30, 0.27))
    m["blue"] = T("Blue", "Scratch_C_13.dds", 22, "Scratch_C_13_n.dds", rough=0.9, tint=(0.33, 0.345, 0.365))
    return m


def main():
    reset()
    reseed(7)
    m, h = paints(), Hull()
    out = lambda n: f"{OUT_DIR}/meshes/madbeep_bear_{n}.mesh"
    # The belt as Bear.cs has it; where a joint between two links stands on the sprocket, a tooth goes.
    length, places = belt([(*SPROCKET, SPROCKET_R)] + [(z, ROAD_Y, ROAD_R) for z in ROADS] + [(*IDLER, IDLER_R)] + [(*c, ROLLER_R) for c in ROLLERS], LINKS)
    on = [math.atan2(oz, oy) for z, y, oz, oy in places if abs(math.dist((z, y), SPROCKET) - SPROCKET_R) < 0.01]
    print(f"belt {length:.3f} long, a link {length / LINKS:.3f}, a tooth {math.tau * SPROCKET_R / TEETH:.3f}, {len(on)} links on the sprocket")
    tooth = on[len(on) // 2] + math.pi / TEETH
    used = finish("body", body(m, h), out("body"), PREFIX, GROUND, 6.0)
    used += finish("fulltrack", fulltrack(m, h), out("fulltrack"), PREFIX, GROUND, 4.0)
    for name, part in (("hold", cargo), ("cabin", cabin), ("guns", gundeck)):
        used += finish(name, part(m, h), out(name), PREFIX, GROUND, 6.0)
    for name, parts in (("scrap", scrap(m, h, length / LINKS)), ("plates", plates(m, h)), ("heavy", heavy(m, h))):
        used += finish(f"armour_{name}", parts, out(f"armour_{name}"), PREFIX, GROUND, 6.0)
    for name, parts in (("sprocket", track_wheel(m, "sprocket", SPROCKET_R, TEETH, 0, tooth, TEETH, 18)), ("roadwheel", track_wheel(m, "road", ROAD_R, 0, 5)), ("idler", track_wheel(m, "idler", IDLER_R, 6)),
                        ("roller", roller(m)), ("link", link(m, length / LINKS))):
        used += finish(name, parts, out(name), PREFIX, -40, -30)
    write_tiled_materials(f"{OUT_DIR}/materials/madbeep_bear_barge.material", PREFIX, used, OUT_DIR)
    if PICTURE:                                           # the belts' ends that look out before and behind the shelves, and the first axle, which nothing shows
        made = bpy.data.objects
        ends = [placed(made["link"], (s * TRACK_X, y, z), (-math.atan2(oz, oy), 0, 0)) for s in (-1, 1) for z, y, oz, oy in places if not -31 < z < 29]
        picture([made["body"], made["fulltrack"]], PICTURE, ends, beneath=[suspension_frame([(ROADS[0], FOOT, ROAD_Y)])])


main()
