"""What the Doc's scripts share (build_doc.py, doc_fits.py): its measures and the pieces that are made the same way everywhere on it: rope,
baulks and boards.

Units of 10 cm; x across, -x the driver's side, y up, z forward, the origin at the physics box's middle: the box is 22 by 8.7 by 55, floating
2.6 deep, so the water is at y -1.75. The deck's top is at FLOOR, the seats' points on it.
"""
import math
import random

from mathutils import Vector

from blendkit import hull, vary
from boatkit import own_uvs
from formkit import Body, pipe, sweep

WATER, FLOOR = -1.75, 4.35
# The bodies' middles across.
LX, RX = 7.1, -7.55
# The two timbers across both bodies: their z, and what each clamp has: bands round the body before and behind the timber, and over it plates
# along z on either side of the body's middle.
BEAMS, BEAM_LOW, BEAM_TOP, BEAM_DEEP, BEAM_END = (15.0, -20.5), 2.2, 4.2, 1.25, 10.9
BAND, BAND_WIDE, BAND_THICK, PLATE_X, PLATE_TOP = 1.8, 1.0, 0.45, 2.2, 4.72
# The deck: its ends, its half width, its planks' underside.
DECK_BACK, DECK_FRONT, DECK_HALF, PLANK_LOW = -18.9, 13.5, 5.5, 3.75
# The bulwarks either side of the bay, just far enough apart for the feet of two people side by side: their ends, their chocks, and the rings
# inside them that a load is lashed to, clear of where the benches' riders put their feet.
RAIL_X, RAIL_BACK, RAIL_FRONT, RAIL_TOP = 5.45, -3.3, 12.6, FLOOR + 1.4
CHOCKS, RINGS = (-2.5, 2.4, 7.3, 11.8), (-1.4, 2.2, 7.7)
# The seats' points (MadBeepMod's): the driver on -x.
SEAT_Y, SEAT_Z, DRIVER_X, MATE_X = FLOOR, -13.5, -3.1, 3.1
# The rib behind them: its half width, its top, how square its arch is.
RIB_X, RIB_TOP, RIB_N = 5.35, FLOOR + 10.2, 3.2
# The windbreak: its middle, half width, foot and top, and the place of its foot's middle.
SHIELD_X, SHIELD_HALF, SHIELD_LOW, SHIELD_TOP, SHIELD_Z = -2.75, 3.1, FLOOR + 0.45, FLOOR + 9.3, -4.55
# The lamp's middle (MadBeepMod's light) on its mast at the windbreak's outer corner.
LAMP = (-5.75, 15.7, -2.9)
# The windbreak's hoop and its bolts (across and up it, shield_point).
SHIELD_HOOP, SHIELD_BOLTS = 0.44, [(u, v) for u in (-0.55, 0.55) for v in (0.07, 0.44, 0.84)]
# The motor's swivel, the engine's place on its bed, the screw's hub and radius, the exhaust's end: MadBeepMod's DocMotor, DocEngine, DocScrew,
# its Screwed and outlet.
MOTOR, ENGINE, SCREW, SCREW_RADIUS, EXHAUST_END = (0.0, 4.5, -24.9), (0.0, 5.5, -28.2), (0.0, -5.1, -30.8), 1.3, (-1.5, 4.9, -34.2)
# The grapnel: its winch on the forward timber, its roller on the wedge's head (anchorkit.over_roller).
ANCHOR_SCALE, WINCH, DRUM_R, ROLLER, ROLLER_R = 1.0, (RX, 6.0, 15.0), 0.55, (RX, 3.25, 25.1), 0.45
# The ribbed body's wedge: the ring it stands on, and its stem from foot to head (y, z).
CAP_Z, STEM = 19.4, ((-2.9, 22.6), (2.3, 25.3))

RNG = random.Random(11)

# The tank's hoops (middle, width): its nose's rim, the clamps' bands, the neck's; the marks (from, to) of a lost one; its dents (z, angle,
# radius, depth).
RIM, THROAT = (21.9, 1.7), (-24.4, 1.0)
HOOPS = (RIM, *((z + k * BAND, BAND_WIDE) for z in BEAMS for k in (1, -1)), THROAT)
GONE, HIT = (-8.4, -7.1), ((3.1, 30, 2.9, 1.7), (1.9, 6, 2.2, 0.9))

# The bodies: stations (z, half width, bottom, top, squareness, x).
TANK = Body([(z, w, y0, y1, 2, LX) for z, w, y0, y1 in (
    (-27.4, 1.65, -2.55, 0.75), (-25.8, 1.65, -2.55, 0.75), (-24.9, 2.3, -3.2, 1.4), (-23.9, 3.1, -4.0, 2.2), (-22.9, 3.45, -4.35, 2.55),
    (22.2, 3.45, -4.35, 2.55), (23.5, 3.3, -4.2, 2.4), (24.7, 2.85, -3.75, 1.95), (25.6, 2.15, -3.05, 1.25), (26.2, 1.2, -2.1, 0.3), (26.4, 0.4, -1.3, -0.5))])
STAGE = Body([(-27.0, 2.85, -4.35, 1.75, 3, RX), (22.0, 2.85, -4.35, 1.75, 3, RX)])
# The ribbed body's upper outer flank: open bays, one boarded over; its ribs beside them.
FLANK, OPEN, BOARDED = (116, 174), ((-15.3, -9.7), (2.7, 8.3)), (-6.3, -0.7)
RIBS = (-26.0, -24.3, -15.3, -9.7, -6.3, -0.7, 2.7, 8.3, 11.3)


def loop(name, centre, major, minor, mat, axis="x", n=14, sides=5):
    """A ring of round bar or rope about a game axis (blendkit's torus with fewer sides)."""
    u, v, w = {"x": ((0, 1, 0), (0, 0, 1), (1, 0, 0)), "y": ((0, 0, 1), (1, 0, 0), (0, 1, 0)), "z": ((1, 0, 0), (0, 1, 0), (0, 0, 1))}[axis]
    c, u, v = Vector(centre), Vector(u), Vector(v)
    path = [tuple(c + (u * math.cos(a) + v * math.sin(a)) * major) for a in (math.tau * k / n for k in range(n))]
    profile = [(minor * math.cos(math.tau * k / sides), minor * math.sin(math.tau * k / sides)) for k in range(sides)]
    return sweep(name, path, profile, mat, closed=True, up=w)


def rope(m, name, points, radius=0.13, sides=5, bend=0.4, steps=2):
    return pipe(name, points, radius, m["rope"], bend=bend, sides=sides, steps=steps)


def timber(name, lo, hi, mat, axis, bevel=0.09, wobble=0.0, shade=(0.8, 1.0), rng=RNG):
    """A baulk or a board from corner to corner with its grain along a game axis, its corners off by up to wobble."""
    k = "xyz".index(axis)
    points = [tuple(c + rng.uniform(-wobble, wobble) for c in (x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    ob = hull(name, points, mat, bevel)
    ob.modifiers["bevel"].segments = 1
    tile = mat["tile"]

    def rule(p, n):
        a = max(range(3), key=lambda i: abs(n[i]))
        u, v = [i for i in range(3) if i != k] if a == k else (next(i for i in range(3) if i not in (a, k)), k)
        return p[u] / tile, p[v] / tile
    own_uvs(ob, rule)
    vary(ob, rng, shade)
    return ob


def over(body, z, x):
    """The height of the body's upper side at (x, z)."""
    w, y0, y1, n, dx = body.station(z)
    t = min(1.0, abs(x - dx) / w)
    return (y0 + y1) / 2 + (y1 - y0) / 2 * (1 - t ** n) ** (1 / n)


def back_plane(y):
    """Where (z) the rib behind the seats stands at the height y: the riders' backs lean on what is stretched in it."""
    return SEAT_Z - 0.12 - (y - SEAT_Y - 6.0) * math.tan(math.radians(5.0))


def rib_half(y):
    """The rib's half width at the height y: a rounded arch from the deck to RIB_TOP."""
    t = max(0.0, min(1.0, (y - FLOOR) / (RIB_TOP - FLOOR)))
    return RIB_X * (1 - t ** RIB_N) ** (1 / RIB_N)


def shield_point(u, v, lift=0.0):
    """A point of the windbreak: u -1..1 across, v 0..1 up it: bowed out ahead like the tank it was cut from, leaning back a little, its upper
    corners cut round."""
    half = SHIELD_HALF * (1 - max(0.0, (v - 0.78) / 0.22) ** 2.5 * 0.24)
    y = SHIELD_LOW + (SHIELD_TOP - SHIELD_LOW) * v
    x = u * half
    return Vector((SHIELD_X + x, y, SHIELD_Z - 1.75 * (x / SHIELD_HALF) ** 2 - 0.9 * v + lift))


SHIELD_VS = (0.0, 0.2, 0.38, 0.5, 0.65, 0.8, 0.88, 0.95, 1.0)
