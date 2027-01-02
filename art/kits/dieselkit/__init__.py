"""The standard parts of the engine-builders: a town by the oil wells that casts pistons and believes in them. The engine is the vehicle, far too big and
in the open; round it blunt shells of riveted plate like boilers and cisterns; people find a place on the machine. The sign it is known by: THE DOUBLE
LINE OF RIVETS along a rolled seam, THE SLANTING-CUT STUB of every exhaust, THE ROUNDED RECTANGLE of every mouth, hatch, slit and seat.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
    from common.blendkit import reset, write_tiled_materials
    from kits.dieselkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("slate", "cream")               # the shells' paint: "slate", "soot", "cream", "ochre" or the bare "steel"; m["other"] is the second
    parts, body = [], [(-22, 5.4, -2.2, 8.6, 2.8), (-17, 6.8, -2.4, 11, 3), (16, 6.8, -2.4, 11, 3)]      # (z, half width, bottom, top, squareness)
    for x in (-4.6, 4.6):
        parts += girder(f"girder{x}", m, (x, -4.3, -24), (x, -4.3, 21), "M")                             # two girders carry it
    parts += shell("body", m, body, 4, openings=[(-15.5, -5.5, 42, 138)], front="flat", other=(3,))      # a boiler, its cockpit on top, one course swapped
    parts += mouth("mouth", m, Frame((0, 4.3, 16.6), "+z"), 13.5, 16.5)                                  # the radiator is its face
    for s in (-1, 1):                                                                                    # five pots out of each flank, stubs upwards
        parts += bank(f"bank{s}", m, (s * 7.6, 5, -5), (s * 7.6, 5, 14), 5, up=(s * 0.9, 0.44, 0), out="+y", back="-z")
        parts += port(f"port{s}", m, on(body, -11, 90 - s * 75))                                         # what sits on a shell's skin: on()
        for z in (-15, 15):
            parts += spat(f"spat{s}{z}", m, (s * 13, -5, z), 5.6, 5, stay=s * 6.8)                       # round the wheel's middle, inside over the tread
    parts += seat("driver", m, (0, -1.4, -12.6)) + helm("helm", m, (0, -1.4, -12.6), -4.8)               # at the seat's point of the .cs
    parts += gauges("gauges", m, (0, 9.6, -5), "-z", r=0.8) + search("search", m, (-3, 15.2, 9))
    parts += stack("stack", m, (0, 9.5, -19), 13, 1.3, mat=m["other"], stripe=True) + drum("fuel", m, (0, 2.6, -25.4), "+x", 3, 11, cradle=False)
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)           # used + used2 + ... when there are several meshes

A shape the kit lacks is made in its manner with Mould (loft, turned, rect, box, bar, pipe, flange, rivet, bolt, stub), whose faces carry their wear.
"""
from kits.mouldkit import *  # noqa: F401,F403
from kits.mouldkit import _axes, _bent, _dir, _mul, _sweep  # noqa: F401
from kits.platekit import *  # noqa: F401,F403
from kits.platekit import _lip, _off  # noqa: F401
from kits.dieselkit.base import FINISHES, LAP, PITCH, PLATE, Body, export, finish, materials, Mould, on  # noqa: F401
from kits.dieselkit.engines import bank, star, stubs, vee  # noqa: F401
from kits.dieselkit.shells import shell, _around, _wear  # noqa: F401
from kits.dieselkit.air import belt, fan, flywheel, mouth, stack  # noqa: F401
from kits.dieselkit.fittings import crate, gauges, search, visor, _visor  # noqa: F401
from kits.dieselkit.plates import GIRDERS, block, deck, girder, guard, mark, panel, rail, spat, wall  # noqa: F401
from kits.dieselkit.bodies import cab, cover, hull, _hole  # noqa: F401
