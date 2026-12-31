"""The Skull's measures and its surface, shared by the scripts that build it (build_skull: the body; skull_fits: what is fitted to it). Units,
axes and what is where: build_skull.py."""
import math

import numpy as np

from formkit import Body

GROUND_Y, FLOOR = -15.0, -8.0
ROTOR_HUB, ROTOR_RADIUS = (0.0, 20.0, -4.0), 67.0
LONGEST = 73.0                                  # the long blades' radius: the tail keeps clear of them too
# The tail rotor's hub and radius; the guard round it: its middle, its iron's radius.
TAIL_HUB, TAIL_RADIUS = (1.7, 12.6, -84.0), 7.0
RING, RING_R = (0.0, 12.6, -84.0), 9.0
# The seats (Skull.cs): the pilot in the middle of the head, the co-pilot behind on the left, the bench.
PILOT, COPILOT = (0.0, FLOOR, 16.5), (4.9, FLOOR, 10.6)
BENCH = ((-6.6, FLOOR, -9.5), (0.0, FLOOR, -9.5), (6.6, FLOOR, -9.5))
# The feet (Skull.cs's legs): x, z. The front ones stand between and outside the places the pilot and the co-pilot get out at (18 out, z 16.5 and 10.6).
FEET = ((21.5, 13.8), (16.4, -22.6))
# The left drum's axis: from inside the body to its mouth, where an exhaust ends (Skull.cs).
DRUM_A, DRUM_B = (7.6, 7.2, -12.0), (13.4, 12.4, -18.8)

# The hoops' and stringers' outer faces, what the sheets lie on: z, half width, bottom, top, squareness.
CORE = Body([(-31, 4.3, -1.9, 6.2, 2.2), (-26, 5.5, -3.7, 6.9, 2.3), (-20, 8.4, -6.9, 8.4, 2.4), (-14, 11.4, -9.4, 10.4, 2.5), (-6, 12.8, -10.3, 11.7, 2.6),
             (4, 13.0, -10.5, 12.1, 2.6), (13, 12.9, -10.4, 11.8, 2.5), (20, 12.3, -10.0, 10.9, 2.35), (26, 10.8, -9.3, 8.6, 2.25), (30, 8.3, -8.1, 5.2, 2.15),
             (32.4, 5.6, -6.9, 1.7, 2.1)])
WALL = -12.2                                    # the cabin's back
MOUTH_Y = -3.1
# The hoops that lie outside, over the sheets' joints: z, width, thickness (the collar's: only those). The legs and the tail pull at them.
FRONT, REAR, COLLAR = (13.2, 1.9, 0.7), (-20.9, 1.7, 0.7), (-27.4, 1.8, 0.9)
# What the bars in the sockets and in the small opening between them span: angle, half of what it takes of the way round, z from, z to.
EYES = ((36, 25.5, 24.7, 30.6), (144, 25.5, 24.7, 30.6))
NOSE = (90, 15.5, 25.0, 30.4)
HATCH = (90, 27, -25.0, -15.4)                  # over the engine
FILLER = (18.4, -3)                             # the tanks' (z, angle)
# The way in at the sides (z, y).
DOOR = [(-5.0, FLOOR), (9.4, FLOOR), (9.4, 4.0), (8.0, 6.9), (5.2, 7.9), (-1.8, 7.6), (-4.4, 5.6), (-5.0, 3.4)]


def on(z, a, lift=0.0):
    return CORE.at(z, a, lift)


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


def angle_for(z, y):
    """The angle (Body.at's) at which the +x side has the height y at z."""
    _, y0, y1, n, _ = CORE.station(z)
    t = max(-1.0, min(1.0, (y - (y0 + y1) / 2) / ((y1 - y0) / 2)))
    return math.degrees(math.atan2(math.copysign(abs(t) ** (n / 2), t), math.sqrt(max(0.0, 1 - abs(t) ** n))))


STEP_TOP = -8.35                                # a step under the doors' sills


def turn(p, a):
    """Game point p turned by a (radians) about +y (a point on +z goes toward +x)."""
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def along(a, b, t):
    """The point at the share t of the way from a to b."""
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


# --- the openings as ways (angle, z) round the body, for what is cut and bent along them --------------------------------------------------------------

def loop(points, n=4):
    """A closed way through points, smooth, n steps between two of them."""
    p = [np.asarray(q, float) for q in points]
    out = []
    for i in range(len(p)):
        a, b, c, d = (p[(i + k) % len(p)] for k in (-1, 0, 1, 2))
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


# The left socket: level under the brow, its outer corner drooping; the small opening between the two: narrow above, broad below. Points (angle, z)
# round them.
SOCKET = [(55, 25.0), (38, 24.5), (20, 24.9), (10.5, 26.3), (8, 28.5), (13.5, 30.3), (28, 30.7), (43, 30.4), (54.5, 29.0), (60.5, 26.8)]
NOSTRIL = [(90, 25.3), (83.5, 25.8), (79, 27.4), (75, 29.2), (77.5, 30.35), (90, 30.6), (102.5, 30.35), (105, 29.2), (101, 27.4), (96.5, 25.8)]
TEMPLE = [(33, 16.9), (17, 17.1), (11, 19.2), (17, 21.2), (33, 21.4), (48, 21.2), (54, 19.2), (48, 17.1)]


def mirrored(way):
    """A way on the left side on the right one."""
    return [(180 - a, z) for a, z in way]


def hatchway():
    """The edge of the hatch over the engine, its corners rounded."""
    a, half, z0, z1 = HATCH
    return [(a + e * (half - 5 * (1 - math.sin(t))), (z0 + z1) / 2 + f * ((z1 - z0) / 2 - 1.1 * (1 - math.cos(t)))) for e, f, ts in
            ((1, 1, (0.0, 0.5, 1.0, math.pi / 2)), (1, -1, (math.pi / 2, 1.0, 0.5, 0.0)), (-1, -1, (0.0, 0.5, 1.0, math.pi / 2)), (-1, 1, (math.pi / 2, 1.0, 0.5, 0.0)))
            for t in ts]


def doorway(s, low=FLOOR):
    """The way in on side s, from its rear corner on the floor up, forward and down to the front one; low: its lower end."""
    path = densely([(DOOR[0][0], low)] + DOOR[:1:-1] + [(DOOR[1][0], low)], 1.2)
    return [(angle_for(z, y) if s > 0 else 180 - angle_for(z, y), z) for z, y in path]
