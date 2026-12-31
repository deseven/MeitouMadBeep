"""Where things are on the Biter, for everything that draws it: its body (build_biter.py), the kits of its bed (biter_bed.py) and its armour
(biter_armour.py). Space as in build_biter.py; Biter.cs places the seats, the engine, the lamps, the exhausts and the guns by the same numbers."""
import random

from blendkit import vary
from biter_gatekit import Face

SIDES = (-1, 1)
FRONT_Z, REAR_Z, HUB = 18.0, -17.0, -3.0
SEATS = ((-4.7, -4.1, -2.2), (4.7, -4.1, -2.2))
# A rider's soles are 2.24 over the seat's point in the low poses, the cushion 4.5 over it with its middle 1.5 ahead.
FLOOR, SEAT_TOP, CUSHION_Z = SEATS[0][1] + 2.24, SEATS[0][1] + 4.5, SEATS[0][2] + 1.5
# The driver's eyes, and so the slits.
EYES = 9.25
# The gate: its posts' middles, their tops (right, left), the head beam's middle, and its lean ahead (z a unit of height) from its foot at y -4.
POST_X, POST_TOP, HEAD_Y, GATE_Z, LEAN = 10.1, {-1: 13.9, 1: 13.4}, 11.95, 5.9, 0.09
UP = (0, 1, LEAN)
# The cradle's rails: x, their section and their middle's height at both ends; the bearers' top, on which every engine stands.
RAIL_X, RAIL_W, RAIL_H, RAIL_Z, BED = 5.75, 1.7, 3.2, ((7.0, -0.75), (30.0, 0.15)), -1.2
LAMP, PIPE = (12.35, 8.1, 9.4), (10.3, 5.35, 10.35)
# The left one of the chains that hold the ram up: from its turn round the head beam's end, wide about the beam's middle, to the ring on the ram.
STAY, TURN = ((12.2, 13.4, 8.37), (6.05, 3.47, 25.75)), 1.7
RIBS = (-4.7, -0.7, 3.3)
DECK, DECK_FRONT, DECK_BACK = 0.5, -5.9, -29.0
# The rear wheels' boxes, from z to z, and their top: a wheel comes up 1.4 on the stock springs.
WELL = (-22.9, -11.1, 3.95)
# The bed's tall leaf: across runs back from z -17.6, up its lean outward.
TALL = Face((11.25, 0, -17.6), (0, 0, -1), (0.1, 1, 0))
# The benches along the bed's sides: the riders' seat points, on the deck (their hips 1.5 further in and 4.5 up), facing in.
BENCH_X, BENCH_ZS = 8.7, (-9.9, -15.7, -21.5)
# The gun deck: its floor, the guns' feet (+-x, the pedestals' top, z); each gunner sits 3.5 + 1.5 ahead of theirs.
GUN_FLOOR, GUNS = 4.2, (6.7, 12.5, -16.5)


def G(x, y, ahead=0.0):
    """A point of the leaning gate."""
    return x, y, GATE_Z + (y + 4) * LEAN + ahead


def stay_at(z, side=1):
    """The chain's line at z, without its sag."""
    (x0, y0, z0), (x1, y1, z1) = STAY
    t = (z - z0) / (z1 - z0)
    return side * (x0 + (x1 - x0) * t), y0 + (y1 - y0) * t, z


def roof_y(z):
    """The top of the cab's roof, which leans against the gate."""
    return 11.15 + 0.06 * z


def rail_y(z):
    (z0, y0), (z1, y1) = RAIL_Z
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


def side_face(s, x, z=0.0, lean=0.0):
    """An upright face on side s looking outward, its across running back on the left and ahead on the right: a game z there is -s * (z - z0)."""
    return Face((s * x, 0, z), (0, 0, -s), (lean * s, 1, 0))


def collector(seed):
    """An empty list of parts and the two ways to put one in, each varying its tone a little: add(ob), more(obs)."""
    rng, parts = random.Random(seed), []

    def add(ob):
        vary(ob, rng, (0.88, 1.0))
        parts.append(ob)

    def more(obs):
        for ob in obs:
            add(ob)
    return parts, add, more
