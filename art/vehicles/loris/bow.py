"""What stands on the deck before the Loris' cab (build.py): what its crew keeps there while nothing else does, or a gun with its gunner's well."""
import math

from common import formkit as fk
from common.blendkit import steering_wheel
from kits.yardkit import cham
from vehicles.loris.fittings import crate
from vehicles.loris.yard import FORE, RAIL_X, SEAMS, WELL

# The gun's foot and its gunner's seat's point (Loris.cs has the same).
GUN, GUNNER = (3.9, 6.2, 36.45), (-0.2, -2.7, 28.2)
# The spare wheel's middle (Loris.cs draws it).
SPARE = (6.5, 7.9, 31.0)
# The well's opening across.
OPEN = (-3.75, 3.2)


def foredeck(y, m):
    """The three boards that close the deck over the empty frame; the bar that holds the spare wheel down; a tarpaulin rolled up and lashed along the right
    edge; a coil of rope."""
    small, bare = m["iron"], m["bare"]
    for i in range(2, 5):
        a, b = SEAMS[i], SEAMS[i + 1]
        y.plank(f"middle{i}", (-RAIL_X + 0.03, FORE - 0.22, (a + b) / 2), (RAIL_X - 0.03, FORE - 0.22, (a + b) / 2), (0, 0, 1), b - a - 0.07, 0.44, m["board"], 0.07)
        y.rivets(f"middle_bolts{i}", [((s * (RAIL_X - 0.45), FORE, (a + b) / 2), (0, 1, 0)) for s in (1, -1)], small, 0.24, 0.12)
    # The spare wheel's bar, on a bolt up through its hub.
    x, h, z = SPARE
    y.pipe("spare_bolt", [(x, FORE, z), (x, h + 1.75, z)], 0.24, bare, sides=6)
    y.lump("spare_bar", (x, h + 0.95, z), 28, (-2.9, 0, -0.42), (2.9, 0.34, 0.42), small, 0.07)
    y.turned("spare_nut", (x, h + 1.29, z), (0, 1, 0), [(0, 0.52), (0.34, 0.52)], bare, 6)
    # The tarpaulin.
    x, r = -10.1, 1.25
    y.horn("roll", [(x - 0.05, FORE + r - 0.05, 26.9), (x + 0.12, FORE + r, 30.4), (x - 0.08, FORE + r - 0.03, 33.6), (x + 0.05, FORE + r - 0.05, 36.7)], (r - 0.14, r, r - 0.05, r - 0.16), m["canvas"], sides=12, steps=3,
           hollow=True, shade=(0.8, 0.95))
    for z in (28.4, 35.2):
        a = [math.radians(t) for t in range(-62, 243, 28)]
        y.cord(f"roll_tie{z}", [(x + 1.9, FORE + 0.06, z)] + [(x + math.cos(t) * (r + 0.06), FORE + r + math.sin(t) * (r + 0.06), z) for t in a] + [(-11.75, FORE + 0.06, z)], m["rope"], 0.16, 5)
        for e in (x + 1.9, -11.75):
            y.flat(f"roll_eye{z}{e:.0f}", [(e, FORE - 0.05, z - 0.34), (e, FORE + 0.33, z - 0.28), (e, FORE + 0.33, z + 0.28), (e, FORE - 0.05, z + 0.34)], (1, 0, 0), bare, w=0.3, t=0.14, bevel=0)
    # The rope, coiled flat.
    turns = [(i * math.tau / 14, 1.45 + 0.43 * abs((i / 14) % 4 - 2), 0.22 + 0.2 * (i / 28)) for i in range(75)]
    y.cord("coil", [(-5.2 + math.cos(a) * r, FORE + h, 36.4 + math.sin(a) * r) for a, r, h in turns], m["rope"], 0.22, 4)


def frontgun(y, m):
    """The bow gun's place: a plate over the left rail that any gun stands on, and right of it, between the rails, a well of sheet in which the gunner
    sits up to the elbows, with a hand wheel that turns the gun by a shaft under the deck; a chest for its rounds."""
    iron, small, sheet = m["beam"], m["iron"], m["sheet"]
    (x0, x1), (z0, z1), (sx, sy, sz), head = OPEN, WELL, GUNNER, 38.4
    # What is left of the boards, and the edge round the opening.
    for name, a, b in (("left", x1 + 0.03, RAIL_X - 0.03), ("right", -RAIL_X + 0.03, x0 - 0.03)):
        y.plank(f"well_{name}", ((a + b) / 2, FORE - 0.22, z0 + 0.03), ((a + b) / 2, FORE - 0.22, z1 - 0.03), (1, 0, 0), b - a, 0.44, m["board"], 0.07)
    for name, a, b, out in (("aft", (x0 - 0.22, z0), (x1 + 0.22, z0), (0, 0, -1)), ("fore", (x1 + 0.22, z1), (x0 - 0.22, z1), (0, 0, 1)), ("left", (x1, z0), (x1, z1), (1, 0, 0)), ("right", (x0, z1), (x0, z0), (-1, 0, 0))):
        y.iron(f"well_edge_{name}", [(a[0], FORE - 0.02, a[1]), (b[0], FORE - 0.02, b[1])], (0, 1, 0), out, iron, w=0.85, t=0.22)
    # The well, a box between the rails.
    low, high, back = sy + 2.2, FORE - 0.5, sz - 1.2
    y.block("well_floor", (-3.65, low + 0.05, back + 0.1), (3.65, low + 0.35, head - 0.1), m["tread"], 0)
    for s, f in ((1, "-x"), (-1, "+x")):
        y.wall(f"well_side{s}", f, s * 3.72 if s > 0 else -3.72, [(back, low), (head, low), (head, high), (back, high)], 0.18, sheet, 0)
    y.wall("well_back", "+z", back + 0.04, [(-3.6, low + 0.02), (3.6, low + 0.02), (3.6, high - 0.02), (-3.6, high - 0.02)], 0.18, sheet, 0)
    y.wall("well_front", "-z", head - 0.04, [(-3.6, low + 0.02), (3.6, low + 0.02), (3.6, high - 0.02), (-3.6, high - 0.02)], 0.18, sheet, 0)
    # The seat.
    y.block("gun_locker", (sx - 2.5, low + 0.3, back + 0.2), (sx + 2.5, sy + 3.9, sz + 3.7), m["board"], 0.08)
    y.block("gun_cushion", (sx - 2.35, sy + 3.8, back + 0.35), (sx + 2.35, sy + 4.55, sz + 3.9), m["hide"], 0.3, worn=0.2)
    y.wedge("gun_back", [(sx + a, h, z + d) for a in (-2.0, 2.0) for h, z in ((sy + 5.6, back + 0.25), (sy + 10.4, back - 0.1)) for d in (0.0, 0.5)], m["hide"], 0.2, worn=0.2)
    for x in (-1.2, 1.2):
        y.flat(f"gun_back_iron{x}", [(sx + x, sy + 4.4, back + 0.2), (sx + x, FORE + 0.2, back + 0.05), (sx + x, sy + 10.0, back - 0.2)], (1, 0, 0), small, w=0.7, t=0.2)
    # What turns the gun.
    steering_wheel(lambda ob: y.tone(fk.apply(ob)), GUNNER, 1.95, 0.2, small, small, 34.4, spokes=4)
    y.block("gun_gear", (sx - 0.8, FORE - 1.75, 33.9), (sx + 0.8, FORE - 0.46, 35.22), m["dark"], 0.15)
    # The gun's foot.
    y.wall("gun_plate", "+y", FORE - 0.02, cham(GUN[0] - 2.4, z1 + 0.9, GUN[0] + 2.4, GUN[2] + 2.8, (0, 0, 0.7, 0.7)), GUN[1] - FORE + 0.02, iron, 0.08)
    y.bolts("gun_bolts", [(GUN[0] + a * 2.0, GUN[1], GUN[2] + b) for a in (1, -1) for b in (-1.3, 1.7)], (0, 1, 0), m["bare"], 0.28, 0.18)
    crate(y, m, "rounds", (-8.4, FORE - 0.02, 30.6), 4.6, 2.5, 6.4, 2)


FOREDECK = {"foredeck": foredeck, "frontgun": frontgun}
