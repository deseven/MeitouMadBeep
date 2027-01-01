"""What drives the Ox: the trays its batteries stand on and what holds them there, the cables along the frame, the socket it is charged through with the
lead for it, the gear cases on its axles, and what hangs a motor on one of them.

build_ox.py puts build_drive into the body and build_gears into each suspension's axles, and exports build_motor (drawn with each motor), build_held
(with each battery, one a size) and build_wedges. Units and places as in ox_salvage.py; what the code has too is marked "Ox.cs".
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import cylinder  # noqa: E402
from formkit import bolts, pipe, prism, revolve, sweep  # noqa: E402
from ox_salvage import FRONT_Z, HUB_Y, LIFT, RAIL_X, REAR_Z, block, collector, grained, lathe, lump  # noqa: E402

# Ox.cs: where the batteries stand (the middles of their undersides), how far ahead of its axle a motor's shaft lies and how far over its feet.
FRONT, RIGHT, LEFT = (0.0, 1.75, 24.15), (-8.7, -2.6, -4.4), (8.7, -2.3, -1.4)
AHEAD, DOWN = 3.95, 2.25
LONG, SHORT = 4.9, 1.74             # half a tray's length: for a big battery, for a light one
WIDE = 2.6                          # half its width
POLE = 2.8                          # how far out the batteries' leads come down to it
BEAM = (-0.1, 1.3)                  # the beams across the frame, from where to where up: under the front tray
LIES = {"light": 2.46, "medium": 2.79, "heavy": 5.59}       # how high over a battery's underside the battens across it lie
RUN = (3.45, -0.52)                 # the cables under the rails' inner edges, clear of the lifted axles' blocks and dampers: x, y
GEAR = (-2.78, -2.0)                # the gear cases, from where to where across


def own(parts, seed):
    """An `add` with shades of its own, so that a change here moves no other part's."""
    return collector(parts, source=random.Random(seed))


def cable(name, points, r, m, bend=0.7):
    return pipe(name, points, r, m["cable"], bend=bend, sides=6, steps=2)


# --- the trays ----------------------------------------------------------------------------------------------------------------------------------

def tray(name, at, half, m, add):
    """Three planks in an iron rim, a battery's underside at `at`; on the middle of either side the lug its leads come down to."""
    x, y, z = at
    w = 2 * (WIDE - 0.14) / 3
    for i in range(3):
        a = x - WIDE + 0.14 + i * w
        add(grained(block(f"{name}_plank{i}", (a + 0.04, y - 0.36, z - half + 0.1), (a + w - 0.04, y - 0.03, z + half - 0.1), m["wood2" if i == 1 else "wood"], 0), 2))
    for side in (-1, 1):
        add(block(f"{name}_side{side}", (x + side * (WIDE - 0.16), y - 0.44, z - half), (x + side * WIDE, y + 0.26, z + half), m["iron"], 0))
        add(block(f"{name}_end{side}", (x - WIDE + 0.15, y - 0.42, z + side * (half - 0.15)), (x + WIDE - 0.15, y + 0.23, z + side * (half - 0.01)), m["iron"], 0))
        add(block(f"{name}_lug{side}", (x + side * (WIDE - 0.01), y - 0.3, z - 0.34), (x + side * (POLE + 0.24), y + 0.1, z + 0.34), m["worn"], 0.06))


def build_held(m, size):
    """What holds a battery of a size on its tray, round the middle of its underside: two straps over battens, which keep the iron off its poles; and its two leads."""
    parts = []
    add = own(parts, 5)
    y = LIES[size]
    far = 0.0 if size == "light" else 3.05
    for z in (-far - 0.68, far + 0.68):
        add(grained(block(f"batten{z}", (-2.5, y, z - 0.3), (2.5, y + 0.4, z + 0.3), m["wood2"], 0.06), 0))
        out = WIDE + 0.07
        add(sweep(f"strap{z}", [(-out, -0.06, z), (-out, y + 0.47, z), (out, y + 0.47, z), (out, -0.06, z)], [(-0.07, -0.22), (0.07, -0.22), (0.07, 0.22), (-0.07, 0.22)], m["iron"], up=(0, 0, 1)))
        add(bolts(f"strap_bolts{z}", [((side * (out + 0.07), 0.08, z), (side, 0, 0)) for side in (-1, 1)], m["worn"], 0.16, 0.13))
    for side in (-1, 1):
        x, z = side * 1.35, side * far
        add(revolve(f"boot{side}", (x, y - 0.12, z), (0, 1, 0), [(0, 0.3), (0.34, 0.28), (0.62, 0.17)], m["cable"], 8))
        # It falls down the battery's side and lies along the tray to the lug.
        down = [(side * 2.66, y - 0.25, z * 0.99), *((side * (2.68 + 0.12 * (1 - t) ** 2), 0.5 + (y - 0.9) * t ** 1.7, z * t ** 0.45) for t in ((0.8, 0.55, 0.3, 0.1) if far else (0.5,)))]
        add(cable(f"lead{side}", [(x, y + 0.3, z), (x, y + 0.62, z), (side * 2.2, y + 0.58, z), *down, (side * POLE, 0.34, 0), (side * POLE, 0.1, 0)], 0.15, m, 0.5))
        add(revolve(f"plug{side}", (side * POLE, 0.02, 0), (0, 1, 0), [(0, 0.2), (0.3, 0.2), (0.38, 0.15)], m["worn"], 8))
    return parts


def build_wedges(m):
    """The boards that keep a light battery in the middle of a long tray."""
    parts = []
    add = own(parts, 6)
    for side in (-1, 1):
        add(grained(block(f"wedge{side}", (-2.3, -0.02, side * 1.54), (2.3, 0.5, side * 2.1), m["wood"], 0.06), 0))
        add(bolts(f"wedge_bolts{side}", [((x, 0.5, side * 1.82), (0, 1, 0)) for x in (-1.5, 1.5)], m["worn"], 0.16, 0.12))
    return parts


# --- the frame ------------------------------------------------------------------------------------------------------------------------------------

def gland(name, at, out, m, add, r=0.24):
    """Where a cable goes through iron."""
    add(revolve(name, at, out, [(-0.05, r + 0.14), (0.16, r + 0.14), (0.3, r + 0.04)], m["worn"], 8))


def run(name, side, before, cleats, after, m, add):
    """A cable under a rail's inner edge, held up by a cleat off the rail at each z of `cleats`, slack between them, with the points before and after."""
    x, y = side * RUN[0], RUN[1]
    way = []
    for a, b in zip(cleats, cleats[1:] + [None]):
        way.append((x, y, a))
        if b is not None:
            way.append((x, y - 0.03 * abs(b - a), (a + b) / 2))
    add(cable(name, [*before, *way, *after], 0.2, m, 1.2))
    for z in cleats:
        add(block(f"{name}_cleat{z}", (x - 0.34, y - 0.3, z - 0.3), (x + 0.34, -0.07, z + 0.3), m["iron"], 0.05))
        add(block(f"{name}_ear{z}", (x + side * 0.1, -0.14, z - 0.24), (x + side * 1.3, 0.02, z + 0.24), m["iron"], 0))


def build_drive(m):
    """What is fixed to the frame: the beams over the motors and under the front tray, the three trays, the cables, and the socket with its lead."""
    parts = []
    add = own(parts, 7)
    # The front tray lies between the rails on two beams; the rear one of them and the third, at the rear axle, take the motors' cables from below.
    for i, z in enumerate((FRONT_Z + AHEAD, 28.3, REAR_Z + AHEAD)):
        add(block(f"beam{i}", (-RAIL_X, BEAM[0], z - 0.5), (RAIL_X, BEAM[1], z + 0.5), m["iron"], 0))
        if i != 1:
            gland(f"beam_gland{i}", (0, BEAM[0], z), (0, -1, 0), m, add)
    tray("tray", FRONT, LONG, m, add)
    # The side ones hang on arms off the rails.
    for side, at, half, reach, span in ((-1, RIGHT, LONG, 11.2, 4.45), (1, LEFT, SHORT, 11.2, 1.15)):
        x, y, z = at
        tray(f"tray{side}", at, half, m, add)
        low = y - 0.44 - 0.25
        for end in (-1, 1):
            zz = z + end * span
            top = [(-RAIL_X + 0.1, 1.35, zz), (-5.8, 1.35, zz), (-5.8, low, zz)] if side < 0 else [(5.43, 2.9, zz), (5.43, low, zz)]
            add(sweep(f"arm{side}{end}", [*top, (side * reach, low, zz)], [(-0.25, -0.4), (0.25, -0.4), (0.25, 0.4), (-0.25, 0.4)], m["iron"], up=(0, 0, 1), edge=0.07))
            if side > 0:
                add(bolts(f"arm_bolts{end}", [((5.68, yy, zz), (1, 0, 0)) for yy in (2.65, 0.35)], m["worn"], 0.2, 0.16))
    # The right rail's cable: from the front tray to the beam over the rear motor, with one off the right tray; the left rail's: to the left tray and the socket.
    ahead = [(POLE, FRONT[1] - 0.2, FRONT[2]), (POLE, 1.0, 24.0), (3.05, 0.4, 23.3), (3.2, -0.1, 22.5)]
    up = [(-0.35, -1.0), (-0.05, -0.85), (0, -0.2)]             # from below into the lug of a side tray: across and up from its middle
    run("run_r", -1, [(-x, y, z) for x, y, z in ahead], [21.7, 13.2, 7.2, 1.6, -4.4, -9.2], [(-3.1, -0.4, -10.2), (-2.7, 0.5, -10.8), (-2.7, 0.5, -11.5)], m, add)
    gland("run_gland", (-2.7, 0.5, REAR_Z + AHEAD + 0.5), (0, 0, 1), m, add)
    run("run_l", 1, ahead, [21.7, 13.2, 7.2, 2.4], [(3.7, -0.9, 0.2), (4.6, -2.3, LEFT[2] + 0.1), *((LEFT[0] - POLE + x, LEFT[1] + y, LEFT[2]) for x, y in up)], m, add)
    add(cable("branch", [(-RUN[0], RUN[1] - 0.05, -4.4), (-4.5, -2.0, -4.4), *((RIGHT[0] + POLE - x, RIGHT[1] + y, RIGHT[2]) for x, y in up)], 0.2, m, 0.8))
    charging(m, add)
    return parts


def charging(m, add):
    """The socket, on a post of pipe behind the pod's sawn end: a cap on a hinge keeps the sand out of it. Under it, on a peg, the lead for it, coiled, its plug
    hanging."""
    x, top, z, slope = 10.5, 6.9, 0.85, math.radians(28)
    add(block("post_foot", (RAIL_X + 0.55, 0.25, 0.9), (RAIL_X + 0.8, 2.75, 2.1), m["iron"], 0.05))
    add(bolts("post_bolts", [((RAIL_X + 0.8, y, 1.5 + dz), (1, 0, 0)) for y in (0.5, 2.5) for dz in (-0.4, 0.4)], m["worn"], 0.17, 0.14))
    n = (math.cos(slope), math.sin(slope), 0)
    head = (x + 1.0, top + 0.7, z)
    add(pipe("post", [(RAIL_X + 0.7, 1.5, 1.5), (x, 1.5, 1.1), (x, top, z), head], 0.45, m["iron"], bend=1.1, sides=10, steps=3))
    gland("post_gland", (6.4, 1.07, 1.42), (0, -1, 0), m, add)
    add(cable("post_cable", [(6.4, 1.1, 1.42), (6.4, -0.1, 1.45), (5.3, -0.75, 1.8), (RUN[0], RUN[1] - 0.05, 2.4)], 0.2, m, 0.8))

    def face(a, b, out):
        """A point of the socket's face: a along the vehicle, b up its slope, `out` of it."""
        return head[0] + n[0] * out - n[1] * b, head[1] + n[1] * out + n[0] * b, head[2] + a
    add(revolve("socket", head, n, [(-0.35, 0.5), (-0.05, 1.0), (0.45, 1.0)], m["iron"], 14))
    add(revolve("cap", face(0, -0.03, 0.5), n, [(0, 1.1), (0.14, 1.1), (0.22, 0.98)], m["worn"], 14))
    add(prism("cap_hinge", face(0, 1.1, 0.5), n, [(-0.4, -0.2), (0.4, -0.2), (0.4, 0.2), (-0.4, 0.2)], 0.3, m["iron"]))
    add(prism("cap_tab", face(0, -1.14, 0.62), n, [(-0.24, -0.2), (0.24, -0.2), (0.24, 0.2), (-0.24, 0.2)], 0.07, m["worn"]))
    add(prism("cap_plate", face(0, -0.03, 0.74), n, [(-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)], 0.05, m["label"]))
    for s in (1, -1):
        add(lump(f"cap_sign{s}", [face(s * a * 0.5, s * b * 0.5 - 0.03, out) for a, b in ((0.16, 1.0), (-0.52, -0.08), (0.1, 0.1)) for out in (0.72, 0.84)], m["dark"], 0))
    # The lead: the texture's strands, three times as thick, are its turns.
    cx, cy, r = x + 0.9, 4.2, 1.15
    add(pipe("peg", [(x + 0.3, cy + r - 0.43, z), (cx + 0.53, cy + r - 0.43, z), (cx + 0.55, cy + r + 0.12, z)], 0.14, m["worn"], bend=0.25, sides=6, steps=1))
    coil = lathe("lead", (cx, cy, z), (1, 0, 0), [(-0.38, r - 0.1), (-0.34, r + 0.12), (-0.1, r + 0.3), (0.1, r + 0.3), (0.34, r + 0.12), (0.38, r - 0.1), (0.2, r - 0.28), (-0.2, r - 0.28)], m["cable"], 18)
    for loop in coil.data.attributes["uv_own"].data:
        loop.vector = (loop.vector[0] / 3, loop.vector[1] / 3, 1.0)
    add(coil)
    end = (cx + 0.2, cy - 1.7, z - r + 0.06)
    add(cable("lead_end", [(end[0], cy + 0.1, z - r - 0.02), (end[0] + 0.08, cy - 0.8, z - r - 0.1), end], 0.16, m, 0.5))
    add(revolve("lead_plug", end, (0, -1, 0), [(-0.1, 0.2), (0.1, 0.28), (0.55, 0.28), (0.6, 0.36), (0.9, 0.36), (0.92, 0.24), (1.2, 0.22)], m["dark"], 8))


# --- the axles and their motors -----------------------------------------------------------------------------------------------------------------

def build_gears(m, lifted):
    """The gear case of each axle beside its differential, with the closed bearing that a motor's shaft goes into."""
    parts = []
    add = own(parts, 8)
    y = HUB_Y - (LIFT if lifted else 0.0)
    for z in (FRONT_Z, REAR_Z):
        outline = [(1.45, a) for a in range(90, 271, 30)] + [(1.05, a) for a in range(-90, 91, 30)]
        points = [(x, y + r * math.sin(math.radians(a)), (z if r > 1.2 else z + AHEAD) + r * math.cos(math.radians(a))) for r, a in outline for x in GEAR]
        add(lump(f"gear{z}", points, m["iron"], 0.14))
        add(revolve(f"bearing{z}", (GEAR[1] - 0.03, y, z + AHEAD), (1, 0, 0), [(0, 0.96), (0.13, 0.9)], m["worn"], 14))
        add(bolts(f"bearing_bolts{z}", [((GEAR[1] + 0.1, y + 0.74 * math.sin(a), z + AHEAD + 0.74 * math.cos(a)), (1, 0, 0)) for a in (math.radians(v) for v in range(45, 360, 72))], m["worn"], 0.13, 0.08))
        add(cylinder(f"gear_boss{z}", (GEAR[0], y, z + AHEAD), 0.5, 0.4, m["worn"], axis="x", segments=10, bevel=0.08))
    return parts


def build_motor(m):
    """What hangs a motor on its axle, round the middle of its underside: two irons under its feet and on under the differential, bolted up to it from below; and its
    cable into the beam over it, which ends inside the beam on the stock axles and in its gland on the lifted ones."""
    parts = []
    add = own(parts, 9)
    for side in (-1, 1):
        x = side * 1.16
        path = [(x, 0.24, 2.4), (x, -0.12, 2.38), (x, -0.12, -2.35), (x, DOWN - 1.43, -AHEAD + 0.75), (x, DOWN - 1.43, -AHEAD - 0.72), (x, DOWN - 0.62, -AHEAD - 1.35)]
        add(sweep(f"iron{side}", path, [(-0.1, -0.28), (0.1, -0.28), (0.1, 0.28), (-0.1, 0.28)], m["iron"], up=(1, 0, 0)))
        add(bolts(f"iron_bolts{side}", [((x, DOWN - 1.53, -AHEAD), (0, -1, 0)), ((x, -0.22, 1.9), (0, -1, 0)), ((x, -0.22, -1.9), (0, -1, 0))], m["worn"], 0.17, 0.13))
    add(block("terminals", (-0.78, 4.2, -0.44), (0.78, 4.72, 0.44), m["cable"], 0.1))
    add(cable("motor_cable", [(0, 4.6, 0), (0, 6.5, 0)], 0.22, m))
    return parts
