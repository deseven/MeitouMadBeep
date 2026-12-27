"""The Crayfish's lines: the heights, lengths and curves its hull (build_crayfish), what its bays carry (crayfish_kits) and its armour (crayfish_armour)
share, and the kit's parts at a ship's gauge (ship). Units are the game's: x across (+x the left), y up, z forward, the origin in the middle of the physics
box (SIZE); it floats DRAFT deep, the water at WATER.
"""
import math

from mathutils import Matrix, Vector

import lacedkit as wk
from lacedkit import V

SIZE, DRAFT, WATER = (58, 27, 224), 17, 3.5
HALF, WALE = 21.2, 3.0                  # half the hull's width, and how far out of it the wale's bar lies
AFT, FORE, WAY, FLOOR, ROOF = 13.0, 17.0, 11.6, 16.0, 37.4         # floors: the after deck, the fore deck, the gangways past the helmet, the bridge, the fighting top
STERN, BACK, FRONT, BOW = -88.0, -26.0, 45.0, 94.5         # the tail's pivots, the after end of the engine's casing, the fore deck's after end, the head's pivots
AFT_BAY, FORE_BAY = (15.2, -80.0, -34.0), (13.2, 51.0, 89.0)       # the coamings: half the width, from, to
TEMPLE = (20.0, 25.6, 16.0)             # the helmet's round pivots
TOP_Z, TOP_R = 12.5, 12.8               # the fighting top's middle and its boards' feet


def spread(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def half(z):
    """Half the hull's width at z."""
    if z > 48:
        return HALF * (1 - 0.20 * ((z - 48) / 47) ** 1.9)
    if z < -34:
        return HALF * (1 - 0.24 * ((-34 - z) / 54) ** 1.6)
    return HALF


def wale(z):
    """The wale's height at z: it rises to both ends."""
    return 9.3 + 1.5 * max(0.0, (z - 25) / 70) ** 2 + 0.9 * max(0.0, (-z - 25) / 65) ** 2


def edge(z):
    """The decks' edge at z."""
    return half(z) + WALE - 0.6


def cap(z):
    """The bulwark's top at z: one line from the tail to the head, level past the helmet, then up to the fore deck's."""
    t = min(1.0, max(0.0, (z - 30) / 20))
    return 17.6 + 4.2 * t * t * (3 - 2 * t) + 0.8 * max(0.0, (-z - 30) / 58) ** 2 + 0.8 * max(0.0, (z - 50) / 45) ** 2


def deck_at(z):
    return AFT if z < BACK else WAY if z < FRONT - 1 else FORE


# --- the rails ------------------------------------------------------------------------------------------------------------------------------

RAIL = {"aft": AFT + 9.6, "fore": FORE + 9.2}         # their heights
SLOTS = {"aft": spread(-37.0, -86.0, 5), "fore": spread(46.0, 93.0, 5)}        # the great lames' places along them, from the helmet to the ends
LAMES, MARKED = [("aft", 0), ("aft", 1), ("fore", 0), ("fore", 1)], ("fore", 0)      # the lames it has from the start, both sides alike; the one with the works' mark
BOARDING, HAWSE_GAP = (-35.6, -28.0), (82.5, 90.0)      # the gaps in the bulwark: where people come aboard, on both sides; where the anchor's chain goes out, to port


def at_rail(side, z, y):
    return V((side * (half(z) + WALE - 0.4), y, z))


# --- the head and the tail ------------------------------------------------------------------------------------------------------------------

def visor(z, way, reach, wide, angles, x0, start=2.4, fx=0.55, fy=0.6, n=14):
    """Lines for rows that turn about two pivots, one on each side at z, like a visor: from upright (angle 0) down towards way (+1 the bow, -1 the stern);
    reach(a), wide(a): how far the row at a stands from the pivots, how wide it is at its middle (its ends are the pivots', x0 from the middle)."""
    y, lines = wale(z) + 0.4, []
    for a in angles:
        t, line = math.radians(a), []
        for k in range(n + 1):
            c, q = math.cos(math.pi * k / n), max(0.0, math.sin(math.pi * k / n))
            r = start + (reach(a) - start) * q ** fy
            x = abs(c) ** fx * (wide(a) + (x0 - wide(a)) * (1 - q) ** 1.5)
            line.append(V((-math.copysign(x, c), y + r * math.cos(t), z + way * r * math.sin(t))))
        lines.append(line)
    return lines


HEAD = visor(BOW, 1, lambda a: 13.6 + 1.6 * math.sin(math.radians(min(a, 90))), lambda a: 18.4 - 6.8 * math.sin(math.radians(min(a, 100))) ** 1.6, [0, 21, 42, 63, 84, 105, 126], half(BOW) + WALE - 1.0)
TAIL = visor(STERN, -1, lambda a: 10.6 + 6.0 * math.sin(math.radians(min(a, 80))) ** 1.2, lambda a: 18.4 - 6.0 * math.sin(math.radians(min(a, 100))) ** 1.5, [0, 21, 41, 59, 76, 96], half(STERN) + WALE - 1.0)


# --- the helmet and the fighting top --------------------------------------------------------------------------------------------------------

SKULL = [(39.4, 32.6), (34.8, 34.5), (27.6, 35.7), (17.0, 36.0), (6.5, 35.1), (-0.8, 32.0), (-4.2, 27.4, 21.0), (-6.0, 23.6, 22.4)]       # its middle line (z, y), and how wide it is; the last row flares, a neck guard over the sill
HATCH, HATCH_RIM, HATCH_R = (-12.2, 30.6), 37.3, 5.4         # the starboard post's hatch in the skull: x, z; its rim's top; its radius


def skull_line(z, y, wide=TEMPLE[0], n=14, start=2.6, fx=0.5, fy=0.55):
    """A line of the skull from temple to temple, over the point (z, y) of its middle line."""
    d = Vector((y - TEMPLE[1], z - TEMPLE[2]))
    r, d = d.length, d.normalized()
    line = []
    for k in range(n + 1):
        c, q = math.cos(math.pi * k / n), max(0.0, math.sin(math.pi * k / n))
        reach = start + (r - start) * q ** fy
        line.append(V((wide * math.copysign(abs(c) ** fx, -c), TEMPLE[1] + reach * d.x, TEMPLE[2] + reach * d.y)))
    return line


def around(r, y, gap=17.0, n=20, x0=0.0, z0=TOP_Z, back=0.0):
    """Points round a tower (the fighting top's middle, or x0, z0) from one side of its way in to the other; gap: degrees left open each side of the way
    in, which lies astern of it, or back degrees from there towards +x."""
    return [V((x0 + r * math.sin(math.radians(a + back)), y, z0 - r * math.cos(math.radians(a + back)))) for a in (gap + (360 - 2 * gap) * i / n for i in range(n + 1))]


# --- the gauge ------------------------------------------------------------------------------------------------------------------------------

def ship(make, name, m, *args, k=2.0, **kw):
    """A kit part at k times its size: its points are given in the kit's own units (the game's over k: g), its textures keep their grain."""
    ones = {id(x): x for x in m.values()}.values()
    for x in ones:
        x["tile"] = x["tile"] / k
    got = make(name, m, *args, **kw)
    for x in ones:
        x["tile"] = x["tile"] * k
    for ob in got:
        ob.matrix_world = Matrix.Scale(k, 4) @ ob.matrix_world
    return got


def g(*p, k=2.0):
    """A game point in the ship gauge's units."""
    return tuple(c / k for c in p)


def whole(make):
    """make with no slat missing: at the ship's gauge a gap is a hole."""
    rows = wk._rows
    wk._rows = lambda *args, **kw: rows(*args, **{**kw, "missing": 0.0})
    got = make()
    wk._rows = rows
    return got


def lifted(make, at):
    """make with the crossed ties at a game point a little higher: they would lie in their slat's face."""
    cross = wk._cross
    wk._cross = lambda s, p, along, up, out, *args: cross(s, p + out * (0.04 if (2 * p - V(at)).length < 1 else 0), along, up, out, *args)
    got = make()
    wk._cross = cross
    return got
