"""The armourers' works: standard parts of laced steel. An empire's smithies that have punched one small plate for its soldiers' armour for generations
were ordered to make vehicles, and made them of the same plate. The sign it is known by: THE SLAT (a long narrow plate of thick steel with rounded ends;
a panel is a row of them, laced with crossed leather ties over a leather board, a wall is rows that hang over each other), THE STRAP (a stitched band
with two rivets where it ends) and, on whatever is round, THE LAMES (broad dark bands lapping like a lobster's tail). They hang on black forged bars with
flattened ends, a round guard plate where two meet, cord where hands go.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and give
them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
    from common.blendkit import reset, write_tiled_materials
    from kits.lacedkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); seed(4)
    m = materials("steel")                                                        # "steel", "black" or "bone": the slats; the lames stay dark
    parts = []
    for x in (-6, 6):
        parts += beam(f"rail{x}", m, (x, -2.4, -19), (x, -2.4, 22), "L")          # the frame: two bars and what lies across them
    for i, z in enumerate((-13, -1, 13)):
        parts += beam(f"cross{i}", m, (-10, 0, z), (10, 0, z), "M") + node(f"plate{i}", m, (8.6, 0, z), "M", (1, 0, 0))
    parts += deck("bed", m, -9, 9, -17, -1, 2.7, frame=None) + deck("floor", m, -7, 7, -1, 12, 2.7, frame=None)     # tops at y 2.7; a cab has no floor
    parts += cab("cab", m, -8, 8, 2.7, 19.7, -1, 14)                               # floor and roof: 17 over the seats' points fits a seated rider
    parts += seat("driver", m, (0, 2.7, 4.5)) + wheel("wheel", m, (0, 2.7, 4.5), 11.5)      # at the seat's point of the .cs
    parts += wall("side", m, (9, 2.7, -17), (9, 2.7, -1), 5) + drum("fuel", m, (0, 6.9, -8.5), (1, 0, 0), 3.2, 13)
    parts += lamp("lamp", m, (0, 3.5, 19), foot=2.4) + stack("stack", m, (-6.5, 2.7, -3.4), 17)
    parts += guard("guard", m, (12, -4, 12), 5.4, 5, side=1) + mark("mark", m, Frame((-4, 10, 14)), "bars", 5, 5)
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x.material", "madbeep_x_", used, out)    # used + used2 + ... when there are several meshes

What is far or large (a ship's sides, a hold's floor) takes far=True: fewer cuts, no ties, no stitches, about a third of the triangles; ties=2 or 3 laces only
every second or third joint, which walls over 3 panels and hulls over 30 long do by themselves. A shape the kit lacks
is made of skirt (slats hanging from any line), lames (a shell over any lines), strap, plate and beam, or in their manner with Shape, _rows and _lames.

Two dark backs lie in one plane with what is beside them, which flickers where both can be seen: a shell's lining with the next band's underside, and a
vent panel's or a door's board with its side bars. Set such a part 0.05 off there.
"""
from common.formkit import V, pipe  # noqa: F401
from kits.lacedkit.base import LAP, PITCH, SIZES, THICK, UP, WIDE, WORLD, finish, Frame, moved, seed, Shape, _laid, _rng, _worn  # noqa: F401
from kits.lacedkit.lacquer import CHIPS, LACQUER, PAINTS, STEEL, SWAPPED, materials, _mat  # noqa: F401
from kits.lacedkit.slats import laying, strap, _along, _band, _cross, _length, _rows, _slat  # noqa: F401
from kits.lacedkit.bars import beam, grip, knee, node, _oval  # noqa: F401
from kits.lacedkit.plates import deck, lames, mark, panel, plate, skirt, wall, _arch, _facing, _lames, _over  # noqa: F401
from kits.lacedkit.bodies import cab, cover, crate, hull, lid, section  # noqa: F401
from kits.lacedkit.things import blade, drum, guard, lamp, rail, seat, stack, wheel, _circle, _round, _turned  # noqa: F401
