"""Builds the Furnace in Blender (headless) and writes its game meshes: a road locomotive as the engine-builders would make one. One enormous black
barrel lies between two girders on six wheels, its own end the face: a round pale door in a ring of dogs, a hood over it. A squat kiln of a funnel stands
off the middle on its left shoulder, a square steam chest on its crown; from that one fat bandaged pipe goes down the right flank to an open steam
engine hung on the girder. The engine's crankshaft goes on across under the barrel, to the bevel wheels of the axles' shaft and to the chain that turns
the flywheel on the left. The barrel's last third is cut open from above: the crew of three sits in it as in a tub, looking over the rest of it, levers
and dials before them, a sheet roof over them; the coal box hangs beside them on the right, the feed tank before the flywheel. Behind lies the low flat
bed, which takes racks, benches in two halves of a boiler shell, or two gunners' tubs; under its tail hang a second bunker and a second tank. The armour
is boiler plate, one pale piece in every stage.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/furnace/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Everything is made of the engine-builders' kit (kits/dieselkit) or in its manner. Writes madbeep_furnace_<body, flywheel, racks, benches, guns, armour_scrap,
armour_plates, armour_heavy>.mesh, all in the vehicle's space (the game turns the flywheel about FLY), and their materials
(madbeep_furnace_diesel.material); and madbeep_furnace_crank.mesh, which takes the crank's place among the steam engine's meshes (steamkit.py), in their
space and of their materials.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), the physics box (24 by 10 by 62) round the
origin, the ground at GROUND. Vehicles/Furnace.cs has the seats, the lamps, the funnel's mouth, the flywheel, the bed's floor and the boxes at
form.py's constants.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, picture, reset, suspension_frame, tiled_material as T, write_tiled_materials  # noqa: E402
from kits.dieselkit import finish, materials, Mould, reseed  # noqa: E402
from parts.steam import steamkit  # noqa: E402
from vehicles.furnace.armour import armour_heavy, armour_plates, armour_scrap  # noqa: E402
from vehicles.furnace.body import barrel, bed, chest, end, frame, front, funnel, guards, tail  # noqa: E402
from vehicles.furnace.crew import bearing, coal_box, crank, engine_room, feed, flywheel_, roof, stand, tub  # noqa: E402
from vehicles.furnace.fits import benches, gun_deck, racks  # noqa: E402
from vehicles.furnace.form import ENGINE, FRONT, GROUND, PREFIX, REAR, SIZE, WHEEL_Y, apart  # noqa: E402


def tyre(m, x, z):
    """A stock tyre at rest, for the picture alone."""
    t = Mould(f"tyre{x}{z}")
    t.turned((x, WHEEL_Y, z), "+x", [(-1.85, 3.2), (-1.85, 4.7), (-1.3, 5.15), (1.3, 5.15), (1.85, 4.7), (1.85, 3.2)], m["hole"], 32)
    return t.done()


def main():
    out = lambda n: f"{OUT_DIR}/meshes/madbeep_furnace_{n}.mesh"
    crank(out("crank"))
    reset()
    reseed(7)
    m = materials("soot")
    # Blackened iron, warm and matt: the game's daylight lifts dark plate a lot, the kit's shinier irons as far as the hood's grey.
    iron = lambda name, k, size=15: T(name, "steel.png", size, own=True, rough=0.9, tint=(k, 0.95 * k, 0.9 * k))
    m["paint"] = T("Boiler", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.95, tint=(0.155, 0.144, 0.134))
    m["iron"], m["frame"], m["deck"], m["raw"] = iron("Cast", 0.42), iron("Girder", 0.49, 18), iron("Plate", 0.52, 21), iron("Worn", 0.68, 9)
    # The game's noon turns weathered wood pale: browner and darker than the kit's.
    m["wood"] = T("Timber", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.50, 0.465, 0.42))
    # The soft goods greyer than the kit's, which turn golden and pink in full sun.
    m["rope"] = T("Hemp", "rope.png", 3, own=True, rough=0.95, tint=(0.40, 0.425, 0.48))
    m["leather"] = m["hide"] = T("OldHide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.36, 0.355, 0.40))
    m["canvas"] = T("Sail", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.42, 0.46, 0.50))
    # The water's gauge: no shinier than another vehicle's glass, whose texture it shares.
    m["gauge"] = T("Gauge", "steel.png", 40, own=True, rough=0.7, bump=False, tint=(0.36, 0.40, 0.41))
    # The door's paint: the kit's cream, gone dull with oil and soot (ochre on a round lid is taken for brass).
    lid = T("Lid", "Scratch_C_13.dds", 30, "Scratch_C_13_n.dds", rough=0.95, tint=(0.52, 0.462, 0.402))
    # The guards': the kit's worn grey, darker and with less green in it, which the sun brings out on faces as large as these; the hood's a step
    # above the barrel.
    grey = T("Grey", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.95, tint=(0.285, 0.268, 0.256))
    hood = T("Hood", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.95, tint=(0.215, 0.20, 0.187))
    tank = T("Tank", "Scratch_C_13.dds", 17, "Scratch_C_13_n.dds", rough=0.95, tint=(0.30, 0.272, 0.248))
    sheet = T("Sheet", "Scratch_C_13.dds", 19, "Scratch_C_13_n.dds", rough=0.95, tint=(0.32, 0.302, 0.288))
    coal = T("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197))
    body = barrel(m) + end(m, lid, hood) + funnel(m) + chest(m)
    with apart(20, 34):
        body += engine_room(m)
    body += tub(m, sheet) + stand(m, grey) + roof(m, sheet, m["canvas"])
    body += coal_box(m, coal) + feed(m, tank) + bearing(m) + frame(m) + bed(m, m["wood"], grey) + front(m) + guards(m, grey)
    with apart(44):
        body += tail(m, tank, coal)
    used = finish("body", body, out("body"), PREFIX, GROUND, 6.0)
    used += finish("flywheel", flywheel_(m), out("flywheel"), PREFIX, GROUND, 6.0)
    used += finish("racks", racks(m, grey, tank, coal), out("racks"), PREFIX, GROUND, 6.0)
    used += finish("benches", benches(m, grey), out("benches"), PREFIX, GROUND, 6.0)
    used += finish("guns", gun_deck(m, grey), out("guns"), PREFIX, GROUND, 6.0)
    for stage, made in (("scrap", armour_scrap), ("plates", armour_plates), ("heavy", armour_heavy)):
        used += finish(f"armour_{stage}", made(m, lid, grey), out(f"armour_{stage}"), PREFIX, GROUND, 6.0)
    write_tiled_materials(f"{OUT_DIR}/materials/madbeep_furnace_diesel.material", PREFIX, used, OUT_DIR)
    if PICTURE:
        engine = steamkit.engine({**m, **dict.fromkeys(("accent", "flange", "frame", "raw", "stave"), m["iron"])}, ENGINE, SIZE)
        picture([bpy.data.objects["body"], bpy.data.objects["flywheel"], *engine], PICTURE, [tyre(m, s * 10.6, z) for s in (-1, 1) for z in (FRONT, *REAR)],
                beneath=[suspension_frame([(z, 8.7, WHEEL_Y) for z in (FRONT, *REAR)])])


main()
