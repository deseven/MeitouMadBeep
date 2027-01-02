"""The standard parts of the drillers: people who live on platforms over the oil and tar pits and have welded, bolted and climbed one thing all their
lives, the rig. Every vehicle of theirs is a small oil rig that moves: an open skeleton of dark lattice with a few full, round, pale bodies hung in it.
The sign it is known by: THE BIG SINGLE X in a bay of angle iron, THE BOLTED FLANGE PAIR, THE VALVE WHEEL with four spokes in dull ochre.

What goes together: dark lattice, ONE OR TWO pale tanks, one run of dull pipe with a valve, one hook. A mast is as thick as it looks here; never thinner.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
    from common.blendkit import reset, write_tiled_materials
    from kits.rigkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("sand", "lead")                 # the tanks' paint: "sand", "lead" or "cream"; m["other"] is the second one
    parts, foot, top = [], V((0, 2.6, -9)), V((0, 35, -25))
    for x in (-6.5, 6.5):                                                                        # two lattice girders carry it
        parts += truss(f"side{x}", m, (x, -0.9, -22), (x, -0.9, 22), 5, prong=(0, 3))
    parts += strut("rear", m, (-6.5, -2, -20), (6.5, -2, -20), "M") + strut("front", m, (-6.5, -2, 20), (6.5, -2, 20), "M")
    parts += deck("floor", m, -8, 8, -22, 22, 2.6)
    parts += mast("mast", m, foot, top, 9, 4.6)                                                  # it leans back over the tail
    parts += crown("crown", m, top, 2.2, up=top - foot) + hook("hook", m, top + V((0, 3.2, -4.6)), (0, 13, -29.6), 0.8)
    parts += tank("tank", m, (0.6, 2.6, 3), 6, 12.5, band=True, hatch="+x", glass="-x")            # the pale body
    parts += pipe("line", m, [(6, 5.6, 3), (10.6, 5.6, 3), (10.6, 5.6, -13), (10.6, -1, -13), (7, -1, -13)], 1.1, (0.12, 0.62, 1), bend=2.6)
    parts += valve("tap", m, (10.6, 5.6, -5), "+z", 1.1) + flare("flare", m, (-6, 2.6, -8), 24, lean=(-1.5, 0, -2))
    parts += seat("driver", m, (0, 2.6, 12.5)) + helm("helm", m, (0, 2.6, 12.5), 21.5)               # at the seat's point of the .cs
    parts += lamp("lamp", m, (-6, 5, 22.5)) + rail("rail", m, [(-7.4, 2.6, 21), (-7.4, 2.6, 9)], 6)
    for x in (-13, 13):
        for z in (-14, 14):
            parts += guard(f"guard{x}{z}", m, (x, -5, z), 6, 5, stay=x / 2)                      # round the wheel's middle, inside over the tread
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)   # used + used2 + ... when there are several meshes

Mast(foot, top, 9, 4.6) says where its corners, sides and joints are, to fix something on it. A shape the kit lacks is made in its manner with Mould (loft,
turned, rect, box, bar, pipe, flange, rivet, bolt), whose faces carry their wear.
"""
from kits.mouldkit import DIRS, Frame, V, _axes, _bent, _dir, _mix, _mul, _sweep, flat, moved, rrect  # noqa: F401
from kits.rigkit.base import FINISHES, L, M, PITCH, RIVET, RNG, S, SIZES, materials, Mould, reseed, _off  # noqa: F401
from kits.rigkit.lattice import knee, Mast, mast, strut, truss, _angle, _flat  # noqa: F401
from kits.rigkit.pipes import bent, handwheel, manifold, pipe, tree, valve, _band, _handwheel, _valve  # noqa: F401
from kits.rigkit.bodies import tank, vessel, _hoop, _manhole, _Round  # noqa: F401
from kits.rigkit.decks import deck, grating, hut, ladder, panel, rail, _corrugated  # noqa: F401
from kits.rigkit.people import case, helm, lamp, lever, seat  # noqa: F401
from kits.rigkit.machines import barrel, beam, bit, crown, flare, hoist, hook, hose, lump, pump, rods, roll  # noqa: F401
from kits.rigkit.hulls import blade, guard, hull, mark, sheet  # noqa: F401
from kits.rigkit.output import DUST, DUSTY, export, finish  # noqa: F401
