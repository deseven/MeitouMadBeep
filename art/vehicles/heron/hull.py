"""The Heron's hull and roof as numbers and surfaces: what build.py builds the boat on and fits.py hangs its fitted parts on. Game
units, the vehicle's space (x across, + to the left; y up; z forward), as build.py's.
"""
import math

from common import formkit as fk
from common.boatkit import ease
from vehicles.heron.timber import V, lerp, noisy

BOTTOM, WATER = -4.0, -0.5
FLOOR, SEAT_TOP = 0.6, 5.1
# The stern deck (the helmsman sits on its front edge) and the bow deck.
STERN_DECK_Z, BOW_DECK, BOW_DECK_Z = -28.4, 6.5, 30.2
# The beams through the hull, their ends sticking out: z, the middle's height, how far past the strakes, and their section.
BEAMS = ((-28.6, 3.9, 2.2, (2.3, 1.8)), (8.4, 4.2, 2.4, (2.1, 1.8)), (30.8, 5.2, 2.2, (2.2, 1.8)))
# The ribs, and those whose heads stand past the rail to tie something to.
RIBS, HEADS = (-37.5, -22.0, -16.6, -7.6, 1.4, 12.6, 18.8, 25.0, 36.4), (12.6,)
# The roof's bent poles: their z and the height of their tops.
HOOPS = ((-33.4, 17.2), (-24.0, 17.2), (-14.0, 17.5), (-3.2, 18.0), (8.6, 18.8))
# Where round the roof the left side's hides are rolled up (degrees, 0 the left rail, 90 the ridge).
ROLL = 30.0


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

# The strakes' edges as shares of the side's height, how much each covers of the one below, how thick they are and how far a lower edge stands off.
STOPS, COVER, THICK, LAP = (0.0, 0.30, 0.55, 0.78, 1.0), 0.06, 0.8, 1.02
FLAT, TURN = 0.62, 0.72


def beam(z):
    return 11.0 - 4.3 * ease((-z - 4) / 42) - 6.4 * ease((z + 4) / 50, 2.2) - 3.2 * ease((z - 24) / 22, 1.8)


def bottom(z):
    return BOTTOM + 4.2 * ease((-z - 14) / 32) + 5.4 * ease((z - 12) / 34, 2.2)


def sheer(z):
    return 5.2 + 3.2 * ease(-z / 46, 2.2) + 7.0 * ease(z / 46, 2.4)


def ends(k):
    """Where the strakes end at the share k of the side's height: at the stern timber and at the stem."""
    return -44.8 - 2.4 * k, 42.0 + 3.6 * k


def edge(z, k):
    """The planking's line at z, a share k up from the chine to the sheer: its half width and height. It swells, then falls in to the rail."""
    x = beam(z) * (FLAT + (1 - FLAT) * (1 - ((TURN - k) / TURN) ** 2 if k < TURN else 1.0))
    if k > TURN:
        x -= 0.9 * ((k - TURN) / (1 - TURN)) ** 1.4 * max(0.0, min(1.0, (34 - z) / 24))
    return x, lerp(bottom(z), sheer(z), k)


def skin(side, z, k, out=0.0):
    """The point on the strakes' outer face at z, a share k up the side, out off it."""
    c = next(i for i in range(4) if k <= STOPS[i + 1] or i == 3)
    ka, kb = STOPS[c] - (COVER if c else 0.0), STOPS[c + 1]
    (xa, ya), (xb, yb) = edge(z, ka), edge(z, kb)
    s, n = (k - ka) / (kb - ka), V((yb - ya, xa - xb, 0)).normalized()
    # At their ends the strakes are let into each other and lie flush.
    low = lerp(0.52, LAP, max(0.0, min(1.0, (41 - z) / 7, (z + 47) / 6)))
    o = lerp(low, 0.16, s) + out
    return V((side * (lerp(xa, xb, s) + n.x * o), lerp(ya, yb, s) + n.y * o, z))


def share(z, y):
    return (y - bottom(z)) / (sheer(z) - bottom(z))


def inner(z, y):
    """The inside's half width at z and height y."""
    return edge(z, max(0.0, min(1.0, share(z, y))))[0] - THICK + 0.1


def rail(side, z, out=0.0, up=0.0):
    """The middle of the rail on the top strake's edge."""
    x, y = edge(z, 1.0)
    return V((side * (x - 0.1 + out), y + 0.45 + up + 0.14 * noisy(z / 7, side * 5 + out), z))


def ring_at(side, z):
    """Where a lashing ring hangs on the inner face of the rib at z."""
    return tuple(skin(side, z, share(z, 4.4), -THICK - 1.5))


def beam_end(i):
    """Where the beam i leaves the strakes' outer face."""
    z, y = BEAMS[i][:2]
    return skin(1, z, share(z, y)).x


# --- the roof -------------------------------------------------------------------------------------------------------------------------------

def _vault():
    """The roof's surface: crisp over the bent poles, the hides slack between them."""
    st = [(-40.0, 15.4), (-35.4, 16.6)]
    for (za, ta), (zb, tb) in zip(HOOPS, HOOPS[1:]):
        for t in (0.0, 0.17, 0.35, 0.5, 0.65, 0.83):
            st.append((lerp(za, zb, t), lerp(ta, tb, t) - 1.05 * 4 * t * (1 - t)))
    st += [HOOPS[-1], (11.0, 17.7), (16.0, 16.2)]
    return fk.Body([(z, beam(z) + 0.45, 2 * (sheer(z) - 0.2) - top, top, 2.8, 0.0) for z, top in st], smooth=False)


VAULT = _vault()


def over(z, a, lift=0.0):
    """The point on the roof at z and angle a (0 the left rail, 90 the ridge, 180 the right), lift off it across the boat."""
    p, (f, g) = V(VAULT.at(z, a)), (V(VAULT.at(z, a + d)) for d in (-2.5, 2.5))
    t = (g - f).normalized()
    return p + V((t.y, -t.x, 0)) * lift


def spread(z, s, lift):
    """The point on the roof at z, s round it from the ridge (+ to the left), lift off it."""
    a, p = 90.0, over(z, 90.0)
    while s and s > 0:
        q = over(z, a - 1.5)
        s, a, p = s - (q - p).length, a - 1.5, q
    while s and s < 0:
        q = over(z, a + 1.5)
        s, a, p = min(0.0, s + (q - p).length), a + 1.5, q
    return over(z, a, lift)


def hoop_at(z, a):
    """A bent pole's middle at z: under the cover, its feet inside the rail."""
    return tuple(over(z, a, -0.72 - 1.5 * abs(math.cos(math.radians(a))) ** 3))
