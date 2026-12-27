"""The Skull's measures and its surface, shared by the scripts that build it (build_skull: the body; skull_fits: what is fitted to it). Units,
axes and what is where: build_skull.py."""
import math

import numpy as np

from formkit import Body

GROUND_Y, FLOOR = -15.0, -8.0
ROTOR_HUB, ROTOR_RADIUS = (0.0, 20.0, -4.0), 67.0
LONGEST = 73.0                                  # the long blades' radius: the tail keeps clear of them too
# The tail rotor's hub and radius; the ring round it: its middle, its tube's middle radius.
TAIL_HUB, TAIL_RADIUS = (1.7, 12.6, -84.0), 7.0
RING, RING_R = (0.0, 12.6, -84.0), 9.0
# The seats (Skull.cs): the pilot in the middle of the cage, the co-pilot behind on the left, the bench.
PILOT, COPILOT = (0.0, FLOOR, 16.5), (4.9, FLOOR, 10.6)
BENCH = ((-6.6, FLOOR, -9.5), (0.0, FLOOR, -9.5), (6.6, FLOOR, -9.5))
# The feet (Skull.cs's legs): x, z.
FEET = ((13.5, 14.0), (13.5, -22.0))
# The left lobe: its root, its end (an exhaust's mouth: Skull.cs), its radius there.
LOBE_A, LOBE_B, LOBE_R = (7.6, 7.2, -12.0), (13.4, 12.4, -18.8), 4.3

# The bulb's core: z, half width, bottom, top, squareness.
CORE = Body([(-31, 4.3, -1.9, 6.2, 2.2), (-26, 5.5, -3.7, 6.9, 2.3), (-20, 8.4, -6.9, 8.4, 2.4), (-14, 11.4, -9.4, 10.4, 2.5), (-6, 12.8, -10.3, 11.7, 2.6),
             (4, 13.0, -10.5, 12.1, 2.6), (13, 12.9, -10.4, 11.8, 2.5), (20, 12.3, -10.0, 10.9, 2.35), (26, 10.8, -9.3, 8.6, 2.25), (30, 8.3, -8.1, 5.2, 2.15),
             (32.4, 5.6, -6.9, 1.7, 2.1)])
CRUST = 1.05                                    # the crust's thickness on the core
WALL = -12.2                                    # the cabin's back
MOUTH_Y = -3.1
# The hoops round it: z, width, how far they stand off the core: the neck's collar, one behind the doors, the two flanges the cage is bolted on by.
HOOPS = ((-26.2, 1.7, 1.7), (-7.6, 2.0, 1.55), (11.9, 1.4, 2.0), (14.2, 1.4, 2.0))
# The sockets: angle, half of what they take of the way round, z from, z to.
EYES = ((36, 25.5, 24.7, 30.6), (144, 25.5, 24.7, 30.6))
NOSE = (90, 15.5, 25.0, 30.4)
TEMPLES = ((33, 22, 17.0, 21.3), (147, 22, 17.0, 21.3))
HATCH = (90, 27, -25.0, -15.4)                  # over the engine
# The forehead's crack (way round from the top, + left; z).
CRACK = ((-3.9, 15.2), (3.2, 22.6))
# The way in at the sides (z, y).
DOOR = [(-5.0, FLOOR), (9.4, FLOOR), (9.4, 4.0), (8.0, 6.9), (5.2, 7.9), (-1.8, 7.6), (-4.4, 5.6), (-5.0, 3.4)]


def on(z, a, lift=0.0):
    return CORE.at(z, a, lift)


def ring_of(s, round_, out, lift, step=1.1):
    """Points along the edge of the socket s (angle, half of it, z from, z to; its corners rounded), out units outside it, lift over the core."""
    a, half, z0, z1 = s
    w, y0, y1, _, _ = CORE.station((z0 + z1) / 2)
    r = (w + (y1 - y0) / 2) / 2
    h, v, c = math.radians(half) * r + out, (z1 - z0) / 2 + out, round_ + out
    path = []
    for cx, cy, a0 in ((h - c, v - c, 0), (c - h, v - c, 90), (c - h, c - v, 180), (h - c, c - v, 270)):
        path += [(cx + c * math.cos(math.radians(a0 + e)), cy + c * math.sin(math.radians(a0 + e))) for e in (0, 30, 60, 90)]
    return [on((z0 + z1) / 2 + v_, a + math.degrees(u / r), lift) for u, v_ in densely(path + path[:1], step)[:-1]]


def densely(path, step):
    """A way with points put in, so that none are further apart than step."""
    out = []
    for p, q in zip(path, path[1:]):
        n = max(1, math.ceil(math.dist(p, q) / step))
        out += [tuple(p[k] + (q[k] - p[k]) * i / n for k in range(len(p))) for i in range(n)]
    return out + [path[-1]]


def outside(z, y):
    """Half the core's width at a height."""
    w, y0, y1, n, _ = CORE.station(z)
    t = min(1.0, abs(y - (y0 + y1) / 2) / ((y1 - y0) / 2))
    return w * (1 - t ** n) ** (1 / n)


def angle_at(u, z):
    """The angle (Body.at's) u units round the surface from the top toward +x, as the crust's outlines take it."""
    w, y0, y1, _, _ = CORE.station(z)
    return 90 - math.degrees(u / ((w + (y1 - y0) / 2) / 2))


def angle_for(z, y):
    """The angle (Body.at's) at which the +x side has the height y at z."""
    _, y0, y1, n, _ = CORE.station(z)
    t = max(-1.0, min(1.0, (y - (y0 + y1) / 2) / ((y1 - y0) / 2)))
    return math.degrees(math.atan2(math.copysign(abs(t) ** (n / 2), t), math.sqrt(max(0.0, 1 - abs(t) ** n))))


def half_inside(z, y):
    """Half the cabin's width at a height."""
    return outside(z, y) - 1.3


WING_TOP = -8.35                                # a step under the doors' sills


def wing_half(z):
    """Half the wing's thickness at z: thick ahead, thin behind, flat on top."""
    t = np.clip((10.4 - z) / 16.4, 0, 1)
    return 0.55 + 1.25 * np.maximum(np.sin(np.pi * t ** 0.62), 0) ** 0.8
