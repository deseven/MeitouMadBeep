"""The Cicada's gondola (build.py draws the bag in its net): a deck of planks on the stripped ribs of some ancient wing, clinging to a long
pole under the bag with six thin jointed legs, as an insect clings to a branch; the thin shell of a capsule at its bow for a cabin, a hide laced
over the quarter it has lost; rails of rope, a slatted pocket for a turret at each corner; the engines bare on two beams under the pole's stern, held
as the deck is.

Game vehicle space (units of 10 cm; x across, y up, z forward). What the code measures by (Cicada.cs): the deck at y 3 inside x +-23,
the ramp's hinge at (0, 3, -80), the pockets' openings z 28 to 48 and -76 to -56 out to x +-39, the seats, the lamp, the engines' mounts, the
tanks, the exhaust.
"""
from common import formkit as fk
from common.blendkit import cylinder
from vehicles.cicada.capsule import build_pod, build_seats, lamp
from vehicles.cicada.deck import build_frame, build_legs, build_planks, build_pockets, build_rails, build_rigging
from vehicles.cicada.drive import build_drive
from vehicles.cicada.forms import board, Kit, pierced
from vehicles.cicada.plan import RAMP_L, RAMP_W


def build(m, propeller, exhaust):
    g = Kit(m, 11)
    build_frame(g)
    build_planks(g)
    build_legs(g)
    build_rails(g)
    build_pockets(g)
    build_rigging(g)
    build_pod(g)
    build_seats(g)
    lamp(g)
    build_drive(g, propeller, exhaust)
    return g.parts


def build_ramp(m):
    """The ramp, its origin on the hinge line's middle, lying flat along -z: planks with gaps between them on two pierced rails (the game makes it
    longer to reach the ground)."""
    g = Kit(m, 23)
    m, add = g.m, g.add
    w, l = RAMP_W / 2, RAMP_L
    for s in (-1, 1):
        x = s * (w - 0.6)
        step = (l - 0.6) / 5
        bays = [(0.3 + step * i, 0.3 + step * (i + 1), (-1.9, -0.75), (-1.9, -0.75), (1.35, 0.36)) for i in range(5)]
        add(pierced(f"rail{s}", (x, 0, 0), (0, 0, -1), (0, 1, 0), bays, 0.42, m["g_spar"]))
        add(fk.bar(f"rail_foot{s}", (x, -1.95, -0.2), (x, -1.95, -l + 0.2), 1.4, 0.36, m["g_spar"], edge=0.08))
        add(fk.bar(f"beam{s}", (s * 5.2, -1.3, -0.6), (s * 5.2, -1.3, -l + 0.8), 0.9, 1.1, m["g_iron"], edge=0.12))
        for k, x in enumerate((11.0, 4.2)):
            add(cylinder(f"knuckle{s}{k}", (s * x, -0.7, 0), 0.7, 3.4, m["g_steel"], axis="x", segments=10, bevel=0.15))
    z = -0.5
    for i, d in enumerate((2.7, 3.1, 2.5, 2.9, 2.6, 3.0, 2.4)):
        add(board(f"plank{i}", (-w, -0.42, z - d / 2), (w, -0.42, z - d / 2), d - 0.42, 0.78, m["g_plank"]), (0.74, 1.0))
        z -= d
    add(fk.bar("tip", (-w - 0.3, -0.75, -l + 0.65), (w + 0.3, -0.75, -l + 0.65), 1.3, 1.5, m["g_yellow"], edge=0.18))
    for s in (-1, 1):
        g.lash(f"tip_lash{s}", (s * 11.0, -0.75, -l + 0.65), (1, 0, 0), 1.05, 1.6)
    return g.parts
