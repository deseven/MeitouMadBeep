"""Builds the Furnace in Blender (headless) and writes its game meshes: a road locomotive as the engine-builders would make one. One enormous black
barrel lies between two girders on six wheels, its own end the face: a round pale door in a ring of dogs, a hood over it. A squat kiln of a funnel stands
off the middle on its left shoulder, a square steam chest on its crown; from that one fat bandaged pipe goes down the right flank to an open steam
engine hung on the girder. The engine's crankshaft goes on across under the barrel, to the bevel wheels of the axles' shaft and to the chain that turns
the flywheel on the left. The barrel's last third is cut open from above: the crew of three sits in it as in a tub, looking over the rest of it, levers
and dials before them, a sheet roof over them; the coal box hangs beside them on the right, the feed tank before the flywheel. Behind lies the low flat
bed, which takes racks, benches in two halves of a boiler shell, or two gunners' tubs; under its tail hang a second bunker and a second tank. The armour
is boiler plate, one pale piece in every stage.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_furnace.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Everything is made of the engine-builders' kit (dieselkit.py) or in its manner. Writes madbeep_furnace_<body, flywheel, racks, benches, guns, armour_scrap,
armour_plates, armour_heavy>.mesh, all in the vehicle's space (the game turns the flywheel about FLY), and their materials
(madbeep_furnace_diesel.material); and madbeep_furnace_crank.mesh, which takes the crank's place among the steam engine's meshes (steamkit.py), in their
space and of their materials.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), the physics box (24 by 10 by 62) round the
origin, the ground at GROUND. Vehicles/Furnace.cs has the seats, the lamps, the funnel's mouth, the flywheel, the bed's floor and the boxes at the
constants below.
"""
from contextlib import contextmanager
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector, geometry, noise
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
import dieselkit as wk  # noqa: E402
import rigkit as rk  # noqa: E402
import steamkit  # noqa: E402
from blendkit import OUT_DIR, PICTURE, picture, reset, suspension_frame, write_tiled_materials  # noqa: E402
from dieselkit import *  # noqa: E402,F401,F403
from dieselkit import Mould, _axes, _dir, _off, RNG  # noqa: E402

V = Vector
PREFIX = "madbeep_furnace_diesel_"
GROUND = -9.35
# The wheels at rest on the stock tyres (x 10.6, radius 5.15, 3.7 wide): their hubs' y, the axles' z. A tyre's crown comes up to y 3 at most.
WHEEL_Y, FRONT, REAR = -4.2, 22.0, (-9.0, -21.0)
# The barrel: its widest height, its stations (z, half width, bottom, top, squareness of the shoulders), its courses' seams; before the first seam it is
# the crew's tub.
WAIST = 8.6
STATIONS = [(-3.4, 9.5, -0.1, 17.0, 2.5), (2.0, 9.95, -0.5, 17.7, 2.5), (7.8, 10.2, -0.7, 18.1, 2.5), (10.8, 10.65, -1.05, 18.7, 2.5), (18.0, 10.85, -1.2, 19.0, 2.5), (25.0, 10.85, -1.2, 19.0, 2.5), (30.2, 10.4, -0.9, 18.4, 2.5)]
SEAMS = [7.8, 12.9, 21.6, 30.2]
RIM, FACE = 30.2, 31.9                              # where its last course ends, the front end's plate
LID, LID_R, LID_CHIPS = (0.5, 7.9), 7.6, (0.51, 0.392)   # the door: its middle (x, y), its radius, where on its texture it lies
SADDLES = (15.35, 29.0)                             # clear of the turned front wheels
GIRDER_X, GIRDER_Y = 4.6, -0.3                      # their middle line; 3.8 high
FUNNEL, FUNNEL_H = (21.4, 60.0), 8.2                # where on the barrel it stands (z, angle), its height
CHEST = (-0.9, 12.0)                                # the steam chest's middle (x, z)
PIPE_X, PIPE_END = -12.0, (-10.8, 2.2, 12.1)        # the fat pipe's fall beside the flank, its lower end
# The steam engine: the middle of its crankshaft and its size (Furnace.cs); its measures are steamkit.py's times that. Then the brackets that carry it (z), how
# far across its shaft goes on, and the chain from there to the flywheel (x).
ENGINE, SIZE = V((-8.9, -3.25, 7.0)), 0.85
BRACKETS, SHAFT_END, CHAIN_X = (8.7, 12.7), 10.65, 9.9
# The crew: the tub's floor, the seats' points across, along (the driver at -x).
FLOOR, SEATS, SEAT_Z = 9.0, (-5.8, 0.0, 5.8), -1.6
# The cut that opens the tub: (z, how far over the barrel's waist its rim is on the left, on the right, in degrees), low at the ladder on the right.
CUT = [(-3.4, 22, 22), (-1.2, 22, 22), (1.0, 22, 22), (2.6, 22, 21), (3.2, 23, 12), (3.7, 24, 3), (5.9, 32, 3), (6.4, 38, 14), (6.9, 45, 36), (7.4, 53, 52), (7.95, 62, 62)]
FLY, FLY_R = (11.55, 5.4, 1.9), 6.2                 # the flywheel
COAL = (-10.0, -13.7, -3.9, 3.2)                    # the coal box at its rim: x, x, z, z
TAIL_BIN, TAIL_TANK = 3.4, (5.95, 11.45)            # the second bunker's half width, between the girders; the second tank's ends (x), beside them
LAMP = (9.3, 4.7, 33.6)
BED_TOP, BED_FRONT, BED_BACK = 4.0, -4.7, -30.5
ROWS = (-9.0, -17.0, -25.0)                         # the benches' rows, their seats at x +-9
# The gunners' tubs: their middles (x to a side, z of the right and of the left one), their radius, how far inboard of it the gun stands.
TUB_X, GUNS, TUB_R, PIVOT = 5.6, (-15.0, -24.3), 5.75, 3.6
CAB_X = 10.35                                       # the armoured crew's walls


class Barrel(fk.Body):
    """The barrel's skin: angles as seen from its middle at WAIST (0 the +x side, 90 the crown), square-shouldered above it, an ellipse below, drawn in over
    the front wheels, which come up there when they are turned."""

    def _raw(self, z, angle):
        w, y0, y1, n, dx = self.station(z)
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        h, n = (WAIST - y0, 2 - 0.36 * math.exp(-((z - FRONT + 0.8) / 5) ** 2)) if s < 0 else (y1 - WAIST, n)
        r = (abs(c / w) ** n + abs(s / h) ** n) ** (-1 / n)
        return V((c * r + dx, WAIST + s * r, z))


BARREL = Barrel(STATIONS)


@contextmanager
def apart(seed, over=0):
    """What is made inside takes its chance from seed; the kit's own goes on after it as if over numbers had been drawn, so that the dents and the wear of
    everything else stay as they are, whatever is made here."""
    state = RNG.getstate()
    reseed(seed)
    yield
    RNG.setstate(state)
    for _ in range(over):
        RNG.random()


# --- shapes the kit lacks -------------------------------------------------------------------------------------------------------------------

def ringed(x, at, axis, radius, r, mat, sides=6, steps=12, tone=1.0):
    """A thick ring (a lashing eye, a hand wheel's rim)."""
    ex, ey, w = _axes(axis)
    rings = []
    for i in range(steps):
        d = ex * math.cos(math.tau * i / steps) + ey * math.sin(math.tau * i / steps)
        rings.append([V(at) + d * (radius + r * math.cos(math.tau * j / sides)) + w * r * math.sin(math.tau * j / sides) for j in range(sides)])
    x.loft(rings + [rings[0]], mat, (False, False), shade=tone)


def hand_wheel(x, m, at, axis, r, stem=1.2):
    """A valve's hand wheel on its stem, which starts at at."""
    ex, ey, w = _axes(axis)
    at = V(at)
    x.turned(at, w, [(0, 0.45), (0.3, 0.45), (0.35, 0.24), (stem + 0.2, 0.24)], m["raw"], 7, (False, True))
    hub = at + w * stem
    ringed(x, hub, w, r, 0.13 * r + 0.08, m["raw"], 5, 12)
    for a in (0.5, 0.5 + math.pi / 2):
        d = (ex * math.cos(a) + ey * math.sin(a)) * r
        x.bar(hub - d, hub + d, 0.22 * r, 0.16 * r + 0.08, m["raw"], w, (False, False))


def dish(x, at, across, profile, mat, tones, shift=(0.0, 0.0), n=36):
    """A painted round plate from its profile [(height, radius)], upright, across the way over it (+x: it faces ahead). Its texture lies flat on it, so
    that the chips in the paint run across it as on a plate, not round it as on a lathe's work."""
    at, tile, ex, ey = V(at), mat["tile"], _dir(across), V((0, 1, 0))
    way = ex.cross(ey)
    rings = [[at + ex * math.cos(a) * r + ey * math.sin(a) * r + way * h for a in (math.tau * (i + 0.5) / n for i in range(n))] for h, r in profile]
    uv = lambda p: ((p - at).dot(ex) / tile + shift[0], (at.y - p.y) / tile + shift[1])
    x.new().shift = (0.0, 0.0)
    for (ra, ta), (rb, tb) in zip(zip(rings, tones), zip(rings[1:], tones[1:])):
        for k in range(n):
            e = (k + 1) % n
            q = [ra[k], ra[e], rb[e], rb[k]]
            c = (q[0] + q[1] + q[2] + q[3]) / 4 - at
            x.face(q, mat, [uv(v) for v in q], [ta, ta, tb, tb], (c - way * c.dot(way)).normalized() * 0.6 + way)
    x.face(rings[-1], mat, [uv(v) for v in rings[-1]], [tones[-1]] * n, way)


def tin(x, mat, x0, x1, path, seed, pitch=1.3, amp=0.24, thick=0.24, skew=0.0, tone=1.0):
    """A corrugated sheet from x0 to x1 along path [(z, y)], its waves running along it."""
    n = max(4, round((x1 - x0) / pitch) * 4)
    rings = []
    for k, (z, y) in enumerate(path):
        sag = 0.12 * noise.noise(V((seed, k * 0.8, 3.0)))
        top = [V((x0 + (x1 - x0) * i / n + skew * k / (len(path) - 1), y + sag + amp * (0, 1, 0, -1)[i % 4] + 0.16 * noise.noise(V((i / 7 + seed, k * 0.7, 0))), z)) for i in range(n + 1)]
        rings.append(top + [p - V((0, thick, 0)) for p in top[::-1]])
    x.loft(rings, mat, shade=tone, tones=[1.15] + [_off(0.08) for _ in rings[1:-1]] + [1.15], caps_tone=(1.2, 1.2))


def filler(x, m, paint, f, w, h):
    """A tank's mouth for water, wide enough for a bucket, under a lid: f lies on the tank's skin, its up the way to the lid's hinge; w by h the mouth."""
    x.rect(f, w, h, [(-0.4, 0.0), (0.5, 0.0)], paint, 0.45, 2, (False, False), tones=[0.7, 1.05])
    x.rect(f, w, h, [(0.48, 0.17), (0.7, 0.17), (0.78, 0.07)], m["raw"], 0.55, 2, (True, True), tones=[0.75, 1.15, 1.25], caps_tone=(0.5, 1.05))
    x.box(f.moved(v=0.2, w=0.76), 0.42, h + 0.55, 0.12, m["frame"], 0.0, tone=1.25)
    x.turned(f.p(-0.45, h / 2 + 0.36, 0.72), f.across, [(0, 0.17), (0.9, 0.17)], m["frame"], 6, tones=[1.1, 1.1])
    e = -h / 2 + 0.3
    x.pipe([f.p(-0.36, e, 0.74), f.p(-0.36, e, 1.12), f.p(0.36, e, 1.12), f.p(0.36, e, 0.74)], 0.09, m["raw"], 5, 0.2, 1, tones=[1.0, 1.2])


def heap(x, coal, put, across, along, lumps, clear=()):
    """Coal, its surface at put(u, v) (each from 0 to 1): broken into bits across by along, each with an edge to what lies beside it, and lumps on it, none
    through a wall and none nearer than 0.55 to one of the lines clear (two points each)."""
    jolt = lambda: V((RNG.uniform(-1, 1), RNG.uniform(-0.6, 0.6), RNG.uniform(-1, 1))) * 0.16
    at = [[put(i / across, k / along) + jolt() * (0 < i < across and 0 < k < along) for k in range(along + 1)] for i in range(across + 1)]
    for i in range(across):
        for k in range(along):
            a, b, c, d = at[i][k], at[i][k + 1], at[i + 1][k + 1], at[i + 1][k]
            for tri in ((a, b, c), (a, c, d)) if RNG.random() < 0.5 else ((a, b, d), (b, c, d)):
                x.new().face(tri, coal, None, RNG.uniform(0.45, 1.15), (0, 1, 0))
    for i in range(lumps):
        p = put(0.14 + 0.72 * ((i * 0.38 + RNG.uniform(0.0, 0.15)) % 1.0), 0.12 + 0.78 * (i + RNG.uniform(0.2, 0.8)) / lumps)
        if all((p - geometry.intersect_point_line(p, *line)[0]).length > 0.55 for line in clear):
            lump(x, coal, p, RNG.uniform(0.2, 0.44))


def lump(x, coal, at, r):
    """A lump of coal, its foot buried."""
    ex, ey, w = _axes(V((RNG.uniform(-0.5, 0.5), 1, RNG.uniform(-0.5, 0.5))))
    turn = RNG.uniform(0, 6)
    ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / 5) + ey * math.sin(turn + math.tau * i / 5)) * r * g * RNG.uniform(0.75, 1.2) for i in range(5)]
    x.loft([ring(-0.35, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], coal, shade=RNG.uniform(0.8, 1.75), caps_tone=(0.6, 1.25), wrap=False)


# --- the barrel -----------------------------------------------------------------------------------------------------------------------------

def barrel(m):
    """The barrel: three courses of plate, the iron straps that hold it down in its saddles, the saddles on the girders."""
    parts = shell("barrel", m, Barrel([q for q in STATIONS if q[0] >= SEAMS[0]]), SEAMS, front="open", back="flat", mat=m["paint"], dent=0.11, da=10.0)
    x, mat = Mould("bulkhead"), m["iron"]
    x.new().face([V(BARREL.at(16.6, a, -0.5)) for a in range(0, 360, 15)], mat, None, 0.75, (0, 0, 1))
    z, wide = SADDLES[0], 0.85
    rows = []
    for i in range(25):
        a = -32 + 244 * i / 24
        rows.append([V(BARREL.at(z + e, a, q)) for e, q in ((-wide, 0.2), (-wide, 0.75), (-wide + 0.2, 0.92), (wide - 0.2, 0.92), (wide, 0.75), (wide, 0.2))])
    x.loft(rows, mat, side=[1.0, 1.2, 1.0, 1.2, 1.0, 0.7])
    for s in (-1, 1):
        for sz in SADDLES:
            foot = [(5.3, -1.9), (6.9, -1.9), (7.5, -0.6), (10.6, 4.4), (10.3, 5.2), (8.6, 4.4), (5.3, 1.7)]
            x.loft([[V((s * px, py, sz + e)) for px, py in foot] for e in (-0.8, -0.65, 0.65, 0.8)], m["frame"], tones=[1.2, 1.0, 1.0, 1.2])
            for py in (-1.2, 0.6):
                x.bolt((s * 6.55, py, sz + 0.8), "+z", m["raw"], 0.42)
        # The strap's foot: a lug on the saddle, the bolt that draws it tight.
        a = -32 if s > 0 else 212
        p, n = V(BARREL.at(z, a, 0.5)), BARREL.normal(z, a)
        t = V((-n.y, n.x, 0)) * (-s)
        x.box(Frame(p - n * 0.6 - t * 0.2, n, t), 2.2, 1.5, 1.7, mat, 0.2, tone=1.1)
        x.turned(p + n * 0.6 - t * 1.0, t, [(0, 0.3), (2.6, 0.3)], m["raw"], 6)
        x.bolt(p + n * 0.6 + t * 0.9, t, m["raw"], 0.6, 0.55)
    parts.append(x.done())
    return parts


def end(m, lid, hood):
    """The barrel's front end: a thick plate rolled over at its rim, a hood over it, and the round pressed door: a flange with a ring of dogs, a shallow
    dome with a pressed step, two hinges on the driver's side, a small hatch in it."""
    n, turns, black = 36, [math.tau * (i + 0.5) / 36 for i in range(36)], m["paint"]
    cx, cy = LID
    mid = V((0, (STATIONS[-1][2] + STATIONS[-1][3]) / 2, 0))

    def edge(k, z):
        return [V((p.x * k, mid.y + (p.y - mid.y) * k, z)) for p in (V(BARREL.at(RIM, math.degrees(a))) for a in turns)]

    def circle(r, z):
        return [V((cx + math.cos(a) * r, cy + math.sin(a) * r, z)) for a in turns]
    x, mat = Mould("end"), m["iron"]
    rings = [edge(0.985, RIM - 0.4), edge(0.985, RIM + 0.5), edge(0.96, RIM + 1.1), edge(0.92, RIM + 1.5), edge(0.86, FACE), circle(LID_R - 0.5, FACE), circle(LID_R - 0.5, FACE - 0.8), edge(0.86, FACE - 0.8), edge(0.94, RIM - 0.4)]
    x.loft(rings + [rings[0]], black, (False, False), tones=[0.8, 1.05, 1.25, 1.2, 1.0, 0.85, 0.6, 0.6, 0.6, 0.8], mats=[None, None, None, None, None, mat, mat, mat, mat])
    x.new().face(circle(LID_R - 0.4, FACE - 0.75), mat, None, 0.7, (0, 0, -1))
    # The hood: a heavy brow that lies on the plate behind the rim, its lip as thick as an arm.
    rings, reach = [], 74
    for t in range(-reach, reach + 1, 6):
        t = max(-reach, min(reach, t))
        a, k = 90 + t, 1 - (abs(t) / reach) ** 2.6
        p, o, front, rear = V(BARREL.at(RIM, a)), V(BARREL.normal(RIM, a)), RIM + 2.0 + 3.9 * k, RIM - 0.7 - 2.7 * k
        o = V((o.x, o.y, 0)).normalized()
        q = V(BARREL.at(rear, a))
        rings.append([V((p.x + o.x * r, p.y + o.y * r, z)) for r, z in ((-0.95, RIM + 1.2), (-0.75, front - 0.45), (-0.4, front), (0.35, front - 0.05), (0.85, front - 0.5))] + [V((q.x + o.x * r, q.y + o.y * r, z)) for r, z in ((0.85, rear), (0.1, rear - 0.15))])
    x.loft(rings, hood, side=[0.6, 0.8, 1.2, 1.35, 1.15, 1.0, 0.9])
    lip = [[a.lerp(b, 0.42) + (b - a).normalized() * math.cos(q) * 0.8 + V((0, 0, math.sin(q) * 0.8 - 0.3)) for q in (math.tau * i / 7 for i in range(7))] for a, b in ((r[2], r[3]) for r in rings)]
    for i, j in ((0, 1), (-1, -2)):                 # its ends stand a little out of the hood's
        lip[i] = [p + (p - q).normalized() * 0.07 for p, q in zip(lip[i], lip[j])]
    x.loft(lip, mat, shade=1.2)
    for a in range(30, 151, 10):
        x.rivet(BARREL.at(RIM - 0.9, a, 0.86), BARREL.normal(RIM - 0.9, a), hood, tone=1.3)
    x.soot += [(V((0, 18.3, FACE + 1.2)), 4.5), (V((6.5, 16.3, FACE + 1.0)), 3.5), (V((-6.0, 16.5, FACE + 1.0)), 3.5)]
    for i in range(7):                              # the rivets of the end plate's rim, below the hood
        for s in (-1, 1):
            a = -80 + 15.5 * i
            p = V(BARREL.at(RIM, a if s > 0 else 180 - a))
            x.rivet((p.x * 0.91, mid.y + (p.y - mid.y) * 0.91, RIM + 1.55), "+z", black, tone=1.3)
    # The door.
    at = V((cx, cy, FACE))
    x.turned(at, "+z", [(-0.3, LID_R), (0.75, LID_R), (0.95, LID_R - 0.2), (0.95, LID_R - 1.1)], mat, n, (False, False), tones=[0.7, 1.1, 1.25, 1.0])
    dish(x, at, "+x", [(0.9, LID_R - 0.95), (1.35, LID_R - 1.25), (2.0, LID_R - 2.0), (2.25, LID_R - 2.7), (2.2, LID_R - 3.1), (2.55, LID_R - 3.5), (3.0, LID_R - 4.8), (3.15, LID_R - 6.4)], lid,
         [0.75, 1.15, 1.25, 1.05, 0.8, 1.15, 1.05, 1.0], LID_CHIPS)
    for i in range(10):
        a = math.tau * i / 10
        if i in (4, 5, 6):
            continue                                # the hinges' side
        d = V((math.cos(a), math.sin(a), 0))
        g = Frame(at + d * (LID_R - 0.35) + V((0, 0, 0.75)), "+z", d)
        x.box(g, 2.0, 2.5, 1.15, mat, 0.25, tone=_off(0.08) * 1.1)
        x.bolt(g.p(0, 0.1, 1.15), "+z", m["raw"], 0.78, 0.6)
    for dy in (-2.7, 2.7):
        y, hx = cy + dy, cx - LID_R - 1.2
        x.turned((hx, y - 1.3, FACE + 0.55), "+y", [(0, 0.95), (0.12, 1.1), (2.48, 1.1), (2.6, 0.95)], mat, 9, tones=[0.9, 1.1, 1.15, 1.0])
        x.loft([[(px, y + q, FACE + z) for q, z in ((-e, a), (e, a), (e - 0.15, b), (-e + 0.15, b))] for px, e, a, b in ((hx, 1.0, 0.4, 1.5), (cx - LID_R + 0.7, 1.0, 0.6, 1.8), (cx - LID_R + 2.6, 0.85, 1.7, 2.75), (cx - LID_R + 4.3, 0.55, 2.2, 3.1))], mat, side=[0.8, 1.2, 1.25, 1.0])
        x.bolt((cx - LID_R + 0.5, y, FACE + 1.7), "+z", m["raw"], 0.5)
        x.bolt((cx - LID_R + 3.0, y, FACE + 2.75), "+z", m["raw"], 0.42)
    x.turned((cx - LID_R - 1.2, cy - 4.6, FACE + 0.55), "+y", [(0, 0.5), (9.2, 0.5)], m["raw"], 7, tones=[0.8, 1.0])
    # The small hatch in the door, a hand wheel on it.
    c, axis = at + V((2.0, -2.1, 2.5)), V((0.16, -0.17, 1.0))
    x.turned(c, axis, [(-0.6, 2.35), (0.5, 2.35), (0.7, 2.15), (0.7, 1.85), (1.0, 1.75), (1.25, 1.0)], mat, 14, (False, True), tones=[0.7, 1.1, 1.3, 0.8, 1.15, 1.05])
    hand_wheel(x, m, c + V(axis).normalized() * 1.1, axis, 1.35, 0.9)
    return [x.done()]


def funnel(m):
    """The funnel: a squat kiln that narrows upwards, riveted on the barrel's left shoulder, a hoop round it, a thick cast lip."""
    z, a = FUNNEL
    x, base, mat = Mould("funnel"), V(BARREL.at(z, a)), m["iron"]
    w = V((0.07, 1.0, -0.09)).normalized()
    foot = [p for p, _, _ in wk._around(BARREL, (z - 4.3, z + 4.3, a - 23, a + 23, 1.9), 0.0)]
    n = len(foot)
    ex, ey = V((1, 0, 0)) - w * w.x, w.cross(V((1, 0, 0)) - w * w.x)
    ex, ey = ex.normalized(), ey.normalized()
    way = [ex * math.cos(math.tau * i / 22) + ey * math.sin(math.tau * i / 22) for i in range(22)]
    skin = lambda lift, k: [V(BARREL.at(*_spot(base.lerp(p, k)), lift)) for p in foot]
    ring = lambda h, r: [base + w * h + d * r for d in way]
    black = m["paint"]
    x.loft([skin(-0.3, 1.0), skin(0.45, 1.0), skin(0.65, 0.95)], mat, (False, True), tones=[0.7, 1.1, 1.2])
    x.loft([ring(-2.2, 4.0), ring(1.1, 3.95), ring(1.6, 3.6)], mat, (False, False), tones=[0.7, 1.15, 1.0])
    h = FUNNEL_H
    x.loft([ring(0.6, 3.65), ring(3.4, 3.35), ring(6.2, 3.0), ring(h - 0.9, 2.75)], black, (False, False), tones=[1.15, 1.05, 0.95, 0.7])
    x.loft([[base + w * hh + (way[0] * math.cos(q) + w.cross(way[0]) * math.sin(q)) * (r + e) for q, e in ((-0.16, -0.1), (-0.15, 0.16), (0.15, 0.16), (0.16, -0.1))] for hh, r in ((1.5, 3.55), (h - 1.0, 2.76))], black, tones=[1.2, 0.95])
    x.loft([ring(4.3, 3.1), ring(4.3, 3.5), ring(4.45, 3.62), ring(5.25, 3.52), ring(5.4, 3.4), ring(5.4, 3.0)], mat, (False, False), tones=[0.8, 1.1, 1.25, 1.2, 1.1, 0.8])
    x.loft([ring(h - 1.3, 2.7), ring(h - 1.0, 3.35), ring(h - 0.1, 3.55), ring(h + 0.25, 3.35), ring(h + 0.25, 2.6), ring(h - 2.4, 2.3)], mat, (False, True), tones=[0.6, 0.95, 0.9, 0.75, 0.45, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.3))
    for i in range(8):
        d = V(BARREL.at(*_spot(foot[round((i + 0.5) * n / 8) % n].lerp(base, 0.1)), 0.6))
        x.bolt(d, BARREL.normal(*_spot(d)), m["raw"], 0.5, 0.4)
    # Its mouth's soot, and what the wind of the drive lays on the barrel behind it.
    x.soot += [(base + w * (h + 1.0), 6.5), (V((5.5, 18.6, 16.6)), 3.6), (V((4.6, 18.6, 12.6)), 3.2)]
    return [x.done()]


def _spot(p):
    """Where on the barrel a point near it lies: z and the angle."""
    return p[2], math.degrees(math.atan2(p[1] - WAIST, p[0]))


def chest(m):
    """The steam chest on the crown, the crew's dials and valves on its back, the lever safety valve on its lid; the fat pipe from it over the right
    shoulder, bandaged where it runs down beside the flank."""
    (cx, cz), x, mat = CHEST, Mould("chest"), m["iron"]
    f = Frame((cx, 17.4, cz), "+y", "+z")
    x.rect(f, 7.4, 3.9, [(-0.6, 0.55), (1.35, 0.55), (1.65, 0.0), (2.75, 0.0), (2.85, 0.45), (3.35, 0.45), (3.55, 0.3)], mat, 0.8, 2, tones=[0.8, 1.05, 0.9, 1.0, 1.1, 1.25, 1.1])
    for u in (-3.35, -1.1, 1.1, 3.35):
        for v in (-1.75, 1.75):
            x.bolt(f.p(u, v, 3.5), "+y", m["raw"], 0.4)
    # The safety valve: a stub, a lever from its pivot over it, the weight at the lever's end.
    a = V((cx + 0.4, 20.9, cz))
    x.turned(a, "+y", [(0, 1.0), (0.35, 1.0), (0.45, 0.6), (1.3, 0.6), (1.35, 0.8), (1.6, 0.8)], m["raw"], 8, (False, True))
    x.bar(a + V((1.2, 1.95, 0)), a + V((-3.9, 1.75, 0)), 0.3, 0.5, m["frame"], (0, 1, 0))
    x.bar(a + V((1.0, 0, 0)), a + V((1.0, 2.1, 0)), 0.5, 0.4, m["frame"], (0, 0, 1))
    x.turned(a + V((-3.3, 0.25, 0)), "+y", [(0, 0.85), (0.1, 0.95), (1.2, 0.95), (1.3, 0.8)], mat, 10, tones=[0.9, 1.1, 1.15, 1.2])
    # The pipe.
    path = [(cx - 3.4, 19.6, cz), (-8.7, 19.2, cz), (PIPE_X, 14.6, cz), (PIPE_X, 5.4, cz + 0.1), PIPE_END]
    x.pipe(path, 1.3, mat, 10, 2.9, 3, tones=[1.0, 1.0])
    x.flange((cx - 4.35, 19.55, cz), (1, 0.03, 0), 1.3, mat, 10, 1.1, bolts=6)
    x.flange((PIPE_X, 4.9, cz + 0.1), (0, 1, 0), 1.3, mat, 10, 1.1, bolts=6)
    rings, tones = [], []
    for i in range(13):
        y, r = 13.6 - 7.5 * i / 12, 1.62 + (0.16 if i % 2 else 0.0) + 0.06 * math.sin(i * 2.1)
        rings.append([V((PIPE_X + math.cos(q) * r, y + 0.25 * math.sin(q + i), cz + math.sin(q) * r)) for q in (math.tau * j / 10 for j in range(10))])
        tones.append(1.1 if i % 2 else 0.72)
    x.loft(rings, m["canvas"], tones=tones)
    for y in (12.9, 9.9, 6.8):
        x.turned((PIPE_X, y, cz), "+y", [(-0.32, 1.6), (-0.3, 1.86), (0.3, 1.86), (0.32, 1.6)], m["leather"], 10, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    # The stay that holds it off the flank.
    x.bar((-10.4, 14.2, cz), (PIPE_X - 0.2, 14.2, cz), 0.9, 0.5, m["frame"], (0, 0, 1))
    parts = [x.done()]
    back = cz - 2.4
    parts += gauges("gauges", m, (cx - 1.9, 20.0, back), "-z", 2, 0.85)
    x = Mould("valve")
    hand_wheel(x, m, (cx + 1.9, 20.0, back + 0.4), "-z", 1.25, 1.3)
    parts.append(x.done())
    return parts


# --- what belongs to the steam engine, which itself is steamkit.py's --------------------------------------------------------------------------

def engine_room(m):
    """Two brackets from the right girder under the engine's bed; the fat pipe drawn in to its steam chest, its used steam under the girder into the barrel's
    nose, where the funnel stands. And along its crankshaft, which goes on across: the case of the bevel wheels that drive the axles' shaft, hung on a bar
    between the girders, a bearing under the left girder, and the case of the chain that turns the flywheel."""
    x, mat, (ex, ey, ez), at = Mould("engine_room"), m["iron"], ENGINE, lambda *p: ENGINE + V(p) * SIZE
    bed = at(0, steamkit.BED, 0).y + 0.04
    for z in BRACKETS:
        line = [(-4.7, -1.2), (-4.7, -2.7), (-6.4, -5.9), (-11.7, -5.3), (-11.95, -5.1), (-11.95, bed), (-6.7, bed), (-6.05, -4.1), (-6.05, -0.6)]
        x.loft([[V((px, py, z + e)) for px, py in line] for e in (-0.35, 0.35)], m["frame"], side=[0.8, 0.85, 0.9, 1.1, 1.2, 1.2, 1.1, 1.1, 1.2], shade=1.05)
    # The steam in: a cone on the fat pipe's end, a thinner pipe to the flange on the chest's lid.
    end, way, lid = V(PIPE_END), (V(PIPE_END) - V((PIPE_X, 5.4, PIPE_END[2]))).normalized(), at(0, 2.4, 7.4)
    x.turned(end, way, [(-0.3, 1.32), (-0.25, 1.5), (0.05, 1.5), (0.15, 1.3), (1.4, 0.62), (1.65, 0.62), (1.7, 0.5)], mat, 10, (False, False), tones=[0.8, 1.15, 1.2, 1.0, 1.05, 1.2, 0.8])
    x.pipe([end + way * 1.6, end + way * 2.25, lid + V((0, 1.35, 0)), lid], 0.5, mat, 8, 0.8, 3, tones=[1.0, 1.05])
    x.turned(lid, "+y", [(0.0, 0.74), (0.24, 0.74), (0.3, 0.52)], mat, 10, (False, False), tones=[0.9, 1.2, 1.2])
    for i in range(5):
        a = math.tau * (i + 0.5) / 5
        x.bolt(lid + V((math.cos(a) * 0.64, 0.24, math.sin(a) * 0.64)), "+y", m["raw"], 0.14, 0.12)
    # The steam out, close to the flange: the widest tyres come near when they turn.
    out, inner = at(0, 0.6, 9.3), -2.55
    z = out.z + 0.38
    x.turned(out, "+z", [(0.0, 0.74), (0.2, 0.74), (0.26, 0.4)], mat, 10, (False, False), tones=[0.9, 1.2, 1.2])
    x.pipe([out, (ex, out.y, z), (inner, out.y, z), (inner, -0.5, z)], 0.34, mat, 8, 0.38, 2, tones=[1.0, 1.0])
    x.turned((inner, -1.4, z), "+y", [(0, 0.36), (0, 0.72), (0.9, 0.72)], mat, 9, (False, False), tones=[0.8, 1.1, 1.1])
    # The bevel wheels' case over the end of the axles' shaft, the bar it hangs on. The ash pan's front leans over the crankshaft, half a unit from its middle.
    x.bar((-3.75, -1.84, 8.0), (3.75, -1.84, 8.0), 0.84, 0.6, m["frame"])
    line = [(7.5, -2.0), (8.0, -2.0), (8.5, -2.95), (8.5, -4.25), (7.9, -4.85), (6.5, -4.85), (6.05, -4.4), (6.35, -3.45)]
    x.loft([[V((px, ey + (b - ey) * k, ez + (a - ez) * k)) for a, b in line] for px, k in ((-1.1, 0.9), (-0.95, 1.0), (0.95, 1.0), (1.1, 0.9))], mat, tones=[1.15, 1.0, 1.0, 1.15])
    for s in (-1, 1):
        x.turned((s * 1.05, ey, ez), (s, 0, 0), [(0, 0.45), (0.35, 0.45)], m["raw"], 9, (False, True), tones=[0.9, 1.2])
    # The bearing under the left girder.
    line = [(7.5, -2.05), (8.6, -2.05), (8.45, -2.6), (7.8, -3.6), (7.25, -3.95), (6.7, -3.85), (6.45, -3.3)]
    x.loft([[V((px, b, a)) for a, b in line] for px in (4.15, 5.05)], m["frame"], shade=1.05)
    x.turned((4.0, ey, ez), "+x", [(0, 0.45), (1.2, 0.45)], m["raw"], 9, tones=[1.1, 1.1])
    x.oil.append((V((-12.2, -3.2, 9.4)), 5.0))
    return [x.done()] + rk.case("chain_case", m, (CHAIN_X, *FLY[1:]), (CHAIN_X, ey, ez), 0.85, 0.85, 0.6)


def crank(path):
    """The engine's crankshaft as it is here: steamkit's without its flywheel, for which the girder leaves no room, and on across the vehicle through the bevel
    wheels' case and a coupling to the chain's, out of which its nut shows. In steamkit's space and materials, drawn at SIZE like the engine's other meshes."""
    reset()
    rk.reseed(4)
    m, X, end, r = steamkit.materials("cream", "lead"), steamkit.X, (SHAFT_END - ENGINE.x) / SIZE, 0.42
    part, shape = steamkit.crank(m), bmesh.new()
    shape.from_mesh(part.data)                      # Blender's x is the game's the other way round
    bmesh.ops.delete(shape, geom=[f for f in shape.faces if any(v.co.x < -(steamkit.RAIL + 0.6) for v in f.verts)], context="FACES")
    shape.to_mesh(part.data)
    shape.free()
    x, a, b = rk.Mould("across"), steamkit.SIDE + 0.46, steamkit.RAIL + 0.6
    x.turned(X * a, X, [(0, 0.34), (b - a, 0.34), (b - a + 0.05, r)] + [(b - a + 0.05 + (end - b - 0.5) * i / 4, r) for i in range(1, 5)], m["raw"], 10, (False, True), tones=[1.0] * 7)
    c = (7.4 - ENGINE.x) / SIZE                     # the coupling, in sight between the left girder and the chain's case
    for s in (-1, 1):
        x.turned(X * c, X * s, [(0.02, 0.9), (0.24, 0.9), (0.3, 0.82), (0.32, 0.6), (0.85, 0.56), (0.9, 0.4)], m["iron"], 12, tones=[0.9, 1.2, 1.3, 0.9, 1.1, 1.2])
        for i in range(4):
            x.bolt(X * (c + s * 0.3) + steamkit.turn(45 + 90 * i, 0.72), X * s, m["raw"], 0.13, 0.12, 1.3)
    x.turned(X * (end - 0.45), X, [(0, 0.62), (0.1, 0.62), (0.12, 0.5), (0.42, 0.5), (0.45, 0.42)], m["raw"], 6, tones=[1.0, 1.2, 0.9, 1.2, 1.3])
    return rk.finish("crank", [part, x.done()], path, "madbeep_steam_", low=-6, high=2)


# --- the crew's tub -------------------------------------------------------------------------------------------------------------------------

def tub(m, pale):
    """The barrel's last third, cut open from above: the cut sweeps down from the crown to a rolled rim. Its round rear end with the fire door looks back
    over the bed; the ash pan hangs below."""
    x, black, mat, n, q = Mould("tub"), m["paint"], m["iron"], 30, 1 / m["paint"]["tile"]
    rows = []
    for j, (z, left, right) in enumerate(CUT):
        row = []
        for k in range(n + 1):
            a = 180 - right + (180 + left + right) * k / n
            o, p = V(BARREL.normal(z, a)), V(BARREL.at(z, a))
            p += o * 0.12 * noise.noise(V((p.y / 5, z / 5, p.x / 5))) * (0 < j < len(CUT) - 1)
            row.append((p, o, (z * q, math.radians(a) * 10 * q)))
        rows.append(row)
    x.new()
    for ra, rb in zip(rows, rows[1:]):
        for k in range(n):
            c = (ra[k], ra[k + 1], rb[k + 1], rb[k])
            x.face([p for p, _, _ in c], black, [uv for _, _, uv in c], [wk._wear(p, o) for p, o, _ in c], c[0][1] + c[1][1])
            x.face([p - o * 0.55 for p, o, _ in c], black, [uv for _, _, uv in c], 0.8, -(c[0][1] + c[1][1]))
    rim = lambda way: [V(BARREL.at(z, left if way > 0 else 180 - right, -0.25)) for z, left, right in CUT]
    x.pipe(rim(-1)[::-1] + rim(1), 0.45, m["frame"], 7, 0.8, 1, tones=[1.1, 1.1])
    z0, mid = CUT[0][0], 6.4
    edge = lambda k, z: [V((p.x * k, mid + (p.y - mid) * k, z)) for p, _, _ in rows[0]]
    x.loft([edge(1.0, z0 + 0.3), edge(1.025, z0 + 0.1), edge(1.025, z0 - 0.45), edge(0.99, z0 - 0.8), edge(0.93, z0 - 0.8), edge(0.9, z0 - 0.5)], black, (False, True), tones=[0.9, 1.1, 1.25, 1.2, 1.0, 0.95])
    for v in edge(0.96, z0 - 0.8)[1:n:2]:
        x.rivet(v, "-z", black, tone=1.3)
    for w in (-1, 1):
        for a in range(-58, 18, 8):
            b = a if w > 0 else 180 - a
            x.rivet(BARREL.at(-2.3, b), BARREL.normal(-2.3, b), black, tone=1.25)
    # The fire door, on a plate paler than the rest of this wall.
    d = Frame((0, 7.9, z0 - 0.45), "-z")
    x.rect(d, 10.2, 6.2, [(0, 0), (0.32, 0), (0.45, -0.15)], pale, 1.7, 3, tones=[0.8, 1.35, 1.25])
    x.rect(d, 7.8, 4.4, [(0, 0), (0.75, 0), (0.95, -0.2), (0.95, -0.6), (0.4, -0.75)], mat, 0.9, 2, (False, False), tones=[0.8, 1.1, 1.25, 1.0, 0.5])
    x.rect(d, 6.4, 3.0, [(0.3, 0), (1.0, 0), (1.2, -0.25)], mat, 0.6, 2, tones=[0.6, 1.0, 0.85])
    for u in (-1.6, 1.6):
        x.bar(d.p(u, -1.1, 1.25), d.p(u, 1.1, 1.25), 0.6, 0.35, mat, d.out, tones=[1.2, 1.2])
    x.turned(d.p(-4.0, -1.5, 1.05), "+y", [(0, 0.45), (3.0, 0.45)], m["raw"], 7)
    x.pipe([d.p(2.4, 0.3, 1.15), d.p(2.4, 0.3, 2.05), d.p(4.5, 0.3, 1.85)], 0.26, m["raw"], 6)
    x.soot.append((d.p(0, 1.9, 1.0), 4.2))
    # The ash pan between the girders, its slide pulled out to the left.
    pan = lambda y, w, a, b: [V((-w, y, a)), V((w, y, a)), V((w, y, b)), V((-w, y, b))]
    x.loft([pan(0.9, 5.8, -2.6, 7.4), pan(-1.9, 5.8, -2.6, 7.4), pan(-5.0, 4.0, 0.0, 5.0), pan(-5.6, 4.0, 0.0, 5.0)], mat, tones=[0.8, 0.95, 1.1, 1.2])
    x.box(Frame((0.6, -5.75, 2.5), "+y", "+z"), 10.4, 3.6, 0.35, m["raw"], 0.08)
    x.pipe([(5.7, -5.6, 1.6), (6.6, -5.6, 1.6), (6.6, -5.6, 3.4), (5.7, -5.6, 3.4)], 0.2, m["raw"], 6)
    return [x.done()]


def stand(m, grey):
    """What the crew has in the tub: a floor, a bench across it with a plate back, wheel and levers."""
    parts = deck("stand", m, -9.3, 9.3, CUT[0][0] + 0.2, 7.7, FLOOR, m["deck"], "S")
    x, mat = Mould("bench"), m["iron"]
    c, w, zs = (SEATS[0] + SEATS[2]) / 2, SEATS[2] - SEATS[0] + 5.6, SEAT_Z
    # The box under the cushions (the crew's chest), its two doors.
    x.rect(Frame((c, FLOOR + 1.65, zs - 0.7), "+z"), w - 0.6, 3.3, [(0, 0), (4.6, 0), (4.8, -0.2)], m["paint"], 0.4, 1, (True, True), tones=[0.8, 1.05, 1.1])
    for u in (-4.1, 4.1):
        x.rect(Frame((c + u, FLOOR + 1.6, zs + 4.05), "+z"), 5.6, 2.0, [(0, 0), (0.25, 0), (0.35, -0.12)], grey, 0.4, 1, tones=[0.7, 1.1, 1.0])
    x.rect(Frame((c, FLOOR + 3.3, zs + 2.0), "+y", "+z"), w, 5.6, [(-0.1, -0.1), (0.1, 0), (0.55, 0), (0.6, -0.2)], mat, 0.5, 1, tones=[0.8, 1.1, 1.2, 1.0])
    for sx in SEATS:                                # three pads, no two alike
        x.rect(Frame((sx, FLOOR + 3.8, zs + 2.0), "+y", "+z"), 5.0 * _off(0.03), 4.9, [(0, -0.1), (0.35, 0), (0.62, -0.25), (0.7, -0.9)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.2, 1.25])
    lean = math.radians(5)
    up, rear = V((0, math.cos(lean), -math.sin(lean))), V((0, -math.sin(lean), -math.cos(lean)))
    b = Frame(V((c, FLOOR + 6.0, zs - 0.62)) + up * 1.1, rear, up)
    x.rect(b, w - 0.5, 10.2, [(0, 0), (0.5, 0), (0.7, -0.25)], grey, 0.9, 2, (True, True), tones=[1.2, 1.1, 1.0])
    wk._lip(x, Frame(b.p(0, 0, 0.05), -b.out, up), w - 0.5, 10.2, 0.0, grey, 0.6, 0.35, 1.3)
    for u in (-5.8, 0.0, 5.8):
        x.bar(b.p(u, -4.6, 0.7), b.p(u, 4.3, 0.7), 0.7, 0.5, m["frame"], b.out)
    for sx in SEATS:
        x.rect(Frame(b.p((sx - c) * (1 if b.across.x > 0 else -1), 1.2, -0.05), -b.out, up), 4.6, 5.6, [(0, 0), (0.22, 0), (0.42, -0.3)], m["leather"], 0.7, 1, tones=[0.6, 1.05, 1.15])
    # The barrel's rear end: the steering's box, where the column goes in, and a foot rail.
    x.rect(Frame((SEATS[0], FLOOR + 6.4, 7.9), "-z"), 3.0, 2.6, [(-0.3, 0), (0.9, 0), (1.1, -0.3)], mat, 0.6, 1, tones=[0.8, 1.1, 1.2])
    x.pipe([(-8.3, FLOOR + 1.6, 7.9), (-8.3, FLOOR + 1.6, 6.9), (8.3, FLOOR + 1.6, 6.9), (8.3, FLOOR + 1.6, 7.9)], 0.3, m["raw"], 6)
    parts.append(x.done())
    parts += roll("bedding", m, (-3.1, FLOOR + 10.6, -4.75), (1, 0.02, 0), 9.4, 1.35, m["canvas"])
    parts += roll("blanket", m, (4.7, FLOOR + 10.4, -4.65), (1, -0.03, 0), 5.0, 1.1)
    parts += helm("helm", m, (SEATS[0], FLOOR, zs), 7.0)
    for i in range(2):
        parts += lever(f"lever{i}", m, (-3.25 + i * 0.7, FLOOR + 0.2, 5.0), (0, 6.6, -1.5 + i * 0.7))
    return parts


def roof(m, sheet, tarp_):
    """The roof: two posts on the tub's rim behind the bench, a rafter on each with a knee, three corrugated sheets that lap each other; a tarp tied
    over the left one, its end hanging down behind."""
    parts, posts, zp = [], (-8.95, 8.95), -2.85
    y0, y1, z0, z1 = 24.6, 26.7, -6.0, 4.9
    slope = lambda z: y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    x = Mould("roof")
    for px in posts:
        parts += beam(f"post{px}", m, (px, 9.4, zp), (px, slope(zp) - 0.5, zp), 1.7, (0, 0, 1), (True, False))
        parts += beam(f"rafter{px}", m, (px, slope(z0 + 0.4) - 0.85, z0 + 0.4), (px, slope(z1 - 0.5) - 0.85, z1 - 0.5), 1.3)
        x.bar((px, 19.0, zp + 0.7), (px, slope(2.0) - 1.4, 2.0), 0.95, 0.9, m["frame"], (1, 0, 0))
        x.rect(Frame((px + (0.75 if px > 0 else -0.75), slope(zp) - 1.6, zp + 0.2), "+x" if px > 0 else "-x"), 3.0, 3.2, [(0, 0), (0.3, 0), (0.38, -0.1)], m["frame"], 0.5, 1)
    for z in (z0 + 1.0, z1 - 0.9):
        x.bar((-10.6, slope(z) - 0.35, z), (11.6, slope(z) - 0.35, z), 0.8, 0.6, m["frame"])
    path = lambda lift, a, b: [(a + (b - a) * k / 4, slope(a + (b - a) * k / 4) + lift) for k in range(5)]
    tin(x, sheet, -11.1, -3.0, path(0.35, z0, z1 - 0.3), 1.0, skew=0.3)
    tin(x, sheet, 4.2, 12.1, path(0.32, z0 + 0.5, z1 + 0.5), 5.0, skew=-0.3, tone=0.86)
    tin(x, sheet, -3.7, 4.9, path(0.66, z0 - 0.6, z1), 9.0, skew=0.1, tone=1.1)
    for px in (-9.7, -5.0, -1.4, 2.6, 6.6, 10.6):
        for z in (z0 + 1.0, z1 - 0.9):
            x.turned((px, slope(z) + (0.8 if -3 < px < 4 else 0.45), z), "+y", [(0, 0.42), (0.18, 0.42), (0.2, 0.22), (0.5, 0.2)], m["raw"], 6, (False, True))
    parts.append(x.done())
    # The tarp: over the left sheet, down behind the bench.
    rows, seed = [], 4.0
    over = [(z1 - 1.4, slope(z1 - 1.4) + 0.75), (2.0, slope(2.0) + 0.78), (-1.2, slope(-1.2) + 0.72), (-4.2, slope(-4.2) + 0.75), (z0 - 0.35, slope(z0) + 0.6), (z0 - 0.75, slope(z0) - 1.0), (z0 - 0.55, slope(z0) - 3.2), (z0 - 0.5, slope(z0) - 5.6)]
    for j, (z, y) in enumerate(over):
        row, hang = [], max(0.0, j - 4) / 3
        for i in range(15):
            t = i / 14
            px = 2.4 + 2.9 * (1 - j / 7) ** 1.6 + (10.3 - 2.9 * (1 - j / 7) ** 1.6) * t
            over_ = max(0.0, px - 12.0)             # past the roof's edge it hangs
            fold = math.sin(px * 1.9 + j * 0.45 + 1.5 * noise.noise(V((j * 0.6, 1.7, seed))))
            row.append((min(px, 12.3) - 0.35 * hang * t, y + (0.24 + 0.22 * fold) * (1 - hang) - 2.6 * over_ * (1 - hang) + hang * (0.9 * math.sin(t * 2.6 + 0.4) - 0.9 * t), z + (0.42 * fold - 0.1) * hang + (0.9 * noise.noise(V((t * 3, 0, seed))) if j == 0 else 0.0)))
        rows.append(row)
    parts.append(fk.grid("tarp", rows, tarp_, 0.16, outward=(7, 18, -1)))
    x = Mould("ties")
    for p, q in ((rows[-1][0], (3.4, 17.6, -3.6)), (rows[-1][-1], (9.5, 16.6, -4.2)), (rows[0][0], (3.2, slope(3.0) - 0.6, 4.4)), (rows[0][-1], (10.4, slope(3.0) - 0.7, 3.8))):
        x.pipe([p, V(p).lerp(V(q), 0.5) + V((0, -0.3, 0)), q], 0.17, m["rope"], 5)
    parts.append(x.done())
    return parts


def coal_box(m, coal):
    """The coal box on the barrel's flank beside the crew, wider at its rim, heaped; a shovel stuck in the coal, in reach of whoever stands on the bed before
    the fire door. Before it the ladder up to the tub."""
    (xi, xo, z0, z1), x, black, mat = COAL, Mould("coalbox"), m["paint"], m["iron"]
    top, low, t = 10.6, 1.9, 0.45
    ring = lambda y, k, g=0.0: [V((xi + 1.4 * k, y, z0 + 0.7 * k - g)), V((xi + 1.4 * k, y, z1 - 0.5 * k + g)), V((xo + 1.7 * k - g, y, z1 - 0.5 * k + g)), V((xo + 1.7 * k - g, y, z0 + 0.7 * k - g))]
    x.loft([ring(low, 1.0), ring(4.4, 0.8), ring(top, 0.0)], black, (True, False), side=[1.0, 1.05, 1.0, 1.0], tones=[0.85, 1.0, 1.1])
    x.new()
    for i, inward in enumerate(((-1, 0, 0), (0, 0, -1), (1, 0, 0), (0, 0, 1))):
        (a, b), (d, c) = ((r[i], r[(i + 1) % 4]) for r in (ring(top, 0.0), ring(top - 2.6, 0.2, -t)))
        x.face([a, b, c, d], mat, None, [1.0, 1.0, 0.6, 0.6], inward)
    # The angle iron round its rim, a band at its foot, two ribs down the outside.
    a, b, c, d = ring(top, 0.0, 0.25)
    for p, q in ((b, c), (c, d), (d, a)):
        e = (q - p).normalized() * 0.35
        x.bar(p - e, q + e, 0.75, 0.8, m["frame"], (0, 1, 0), tones=[1.15, 1.15])
    for z in (z0 + 2.2, z1 - 2.1):
        out = lambda y, k, g: V((xo + 1.7 * k - g, y, z))
        x.loft([[out(y, k, g) + V((0, 0, e)) for e, g in ((-0.4, -0.1), (-0.3, 0.45), (0.3, 0.45), (0.4, -0.1))] for y, k in ((low + 0.2, 0.97), (4.4, 0.8), (top - 0.5, 0.05))], m["frame"], side=[1.0, 1.2, 1.0, 0.8])
    for z in (z0 + 0.9, (z0 + z1) / 2 + 0.05, z1 - 0.8):
        for y, k in ((3.0, 0.92), (6.0, 0.6), (8.6, 0.26)):
            x.rivet((xo + 1.7 * k, y, z), "-x", black, tone=1.3)
    for z in (z0 + 1.4, z1 - 1.2):                  # its brackets out from the girder
        x.loft([[V((px, py, z + e)) for px, py in ((-5.4, 1.2), (-5.4, -1.6), (-6.2, -1.6), (-12.0, 1.2), (-12.0, 1.9), (-5.4, 1.9))] for e in (-0.4, 0.4)], m["frame"], side=[1, 1, 1.1, 1.2, 1.2, 1])
    # The heap, from wall to wall.
    a, b = V((-12.1, 11.3, -1.0)), V((-12.6, 17.3, -3.2))                 # the shovel's shaft
    high = lambda u, v: top - 0.7 + 2.15 * (max(0.0, math.sin(math.pi * u)) ** 0.7) * (max(0.0, math.sin(math.pi * v)) ** 0.6) * (0.75 + 0.35 * v)
    with apart(21, 184):
        heap(x, coal, lambda u, v: V((xi + 0.1 + (xo - xi + 0.08) * u, high(u, v), z0 + 0.14 + (z1 - z0 - 0.27) * v)), 8, 13, 42, [(a + V((e, 0, 0)), b + V((e, 0, 0))) for e in (-1, 0, 1)])
    # The shovel.
    d = (b - a).normalized()
    x.pipe([a, b], 0.22, m["wood"], 6, tones=[0.9, 1.1])
    x.bar(b - V((0.8, 0, 0)), b + V((0.8, 0, 0)), 0.35, 0.35, m["wood"], d)
    s = d.cross(V((1, 0, 0))).normalized()
    x.loft([[a - d * h + V((e * g, 0, 0)) + s * (0.25 * abs(e) - 0.1 + q) for e, q in ((-1, 0), (0, 0), (1, 0), (1, 0.16), (0, 0.16), (-1, 0.16))] for h, g in ((-0.9, 0.35), (0.0, 1.0), (1.6, 1.05), (2.2, 0.7))], m["raw"], shade=0.9)
    # The ladder: two stiles from the tub's floor to a low stirrup, four rungs.
    lz = (z1 + 0.7, z1 + 2.5)
    for z in lz:
        x.pipe([(-9.5, FLOOR + 0.5, z), (-11.5, FLOOR + 0.5, z), (-12.1, 6.5, z), (-12.1, -5.2, z), (-10.0, -5.2, z)], 0.32, m["raw"], 6, 0.9)
    for y in (6.0, 2.6, -1.2):
        x.box(Frame((-12.1, y, sum(lz) / 2), "+y", "+z"), 1.5, lz[1] - lz[0], 0.4, m["frame"], 0.1, tone=1.15)
    x.box(Frame((-11.5, -5.4, sum(lz) / 2), "+y", "+z"), 2.2, lz[1] - lz[0] + 0.6, 0.45, m["frame"], 0.1, tone=1.15)
    x.bar((-5.4, 0.2, lz[0]), (-12.1, 0.2, lz[0]), 0.7, 0.9, m["frame"])
    return [x.done()]


def feed(m, paint):
    """The feed tank on the left between the front wheel and the flywheel, shaped to the barrel above it: its lidded mouth on its shoulder, a gauge glass down
    its side, its pipe into the barrel with a valve."""
    x, z0, z1, mat = Mould("feed"), 8.5, 14.0, m["iron"]
    shape = [(6.6, -4.8), (11.0, -4.8), (12.0, -4.4), (12.5, -3.4), (12.5, 3.4), (12.1, 4.6), (11.1, 5.2), (9.8, 5.4), (8.2, 3.0), (6.6, 1.2)]
    mid = V((9.6, 0.2, 0))
    ring = lambda z, k, g=0.0: [V((mid.x + (px - mid.x) * k + (px - mid.x) / 4 * g, mid.y + (py - mid.y) * k + (py - mid.y) / 5 * g, z)) for px, py in shape]
    x.loft([ring(z0 - 0.35, 0.72), ring(z0, 0.93), ring(z0 + 0.5, 1.0), ring(z1 - 0.5, 1.0), ring(z1, 0.93), ring(z1 + 0.35, 0.72)], paint, tones=[0.95, 1.15, 1.05, 1.0, 1.15, 0.95])
    for z in (z0 + 1.3, z1 - 1.3):
        x.loft([ring(z - 0.45, 0.98), ring(z - 0.42, 1.0, 0.3), ring(z + 0.42, 1.0, 0.3), ring(z + 0.45, 0.98)], paint, (False, False), tones=[0.8, 1.25, 1.25, 0.8])
        for y in (-3.0, -0.9, 1.2, 3.2):
            for e in (-0.22, 0.22):
                x.rivet((12.8, y + e * 2, z + e), "+x", paint, tone=1.35)
    with apart(27, 2):
        filler(x, m, paint, Frame((11.5, 4.7, (z0 + z1) / 2), (0.5, 1, 0), (-1, 0.5, 0)), 1.45, 1.7)
        low, full, high, z = -2.7, 1.3, 2.7, (z0 + z1) / 2                     # the glass: no further out than the armour's plate leaves room for
        for y in (low, high):
            x.turned((12.45, y, z), "+x", [(0, 0.3), (0.13, 0.3), (0.15, 0.16), (0.2, 0.16), (0.22, 0.22), (0.42, 0.22), (0.46, 0.14)], m["raw"], 7, (False, True), tones=[0.8, 1.2, 0.8, 0.9, 1.1, 1.3, 1.2])
        for a, b, tone in ((low, full, (0.62, 0.78, 0.9)), (full, high, 1.7)):
            x.turned((12.76, a, z), "+y", [(0, 0.14), (b - a, 0.14)], m["gauge"], 7, (False, False), tones=[tone, tone])
        for e in (-0.24, 0.24):
            x.bar((12.84, low, z + e), (12.84, high, z + e), 0.09, 0.09, m["raw"], "+x", (False, False), tones=[1.1, 1.2])
    x.pipe([(11.2, 4.6, 9.6), (11.9, 7.0, 9.6), (11.5, 9.3, 9.6), (9.6, 9.6, 9.6)], 0.42, m["raw"], 7, 1.0, 2, tones=[1.0, 0.9])
    x.flange((10.75, 9.45, 9.6), (1, -0.15, 0), 0.42, mat, 8, 1.1, 0.28)
    hand_wheel(x, m, (11.95, 7.3, 9.6), (1, 0.1, 0.25), 0.85, 0.8)
    for z in (z0 + 1.0, z1 - 1.0):
        x.loft([[V((px, py, z + e)) for px, py in ((5.4, -0.2), (5.4, -2.0), (6.6, -5.6), (11.4, -5.6), (11.4, -4.7), (7.0, -4.7))] for e in (-0.45, 0.45)], m["frame"], shade=1.05)
    return [x.done()]


def flywheel_(m):
    """The flywheel where it turns: a black cast disc with six round holes, a thick rim worn bright, a counterweight bolted on. A mesh of its own."""
    x, at, R, mat, black, n = Mould("flywheel"), V(FLY), FLY_R, m["iron"], m["paint"], 36
    x.turned(at, "+x", [(-0.95, R * 0.83), (-0.95, R * 0.97), (-0.75, R), (0.75, R), (0.95, R * 0.97), (0.95, R * 0.83), (0.45, R * 0.79), (-0.45, R * 0.79), (-0.95, R * 0.83)], mat, n, (False, False), tones=[0.8, 1.15, 1.2, 1.2, 1.25, 1.0, 0.8, 0.8, 0.8],
             mats=[None, None, m["raw"], None, None, None, None, None])
    # The disc: a sector a hole, each side a fan of quads round the hole.
    k6, hole, rh, inner, outer = 6, R * 0.47, R * 0.155, R * 0.2, R * 0.8
    for s in (-1, 1):
        x.new()
        for i in range(k6):
            a0 = math.tau * i / k6
            put = lambda r, a: at + V((s * 0.32, math.cos(a) * r, math.sin(a) * r))
            half = math.pi / k6
            edge = [(outer, a0 - half), (outer, a0 - half / 3), (outer, a0 + half / 3), (outer, a0 + half), (hole, a0 + half), (inner, a0 + half), (inner, a0), (inner, a0 - half), (hole, a0 - half)]
            c = put(hole, a0)
            for (r1, b1), (r2, b2) in zip(edge, edge[1:] + edge[:1]):
                p, q = put(r1, b1), put(r2, b2)
                dp, dq = (p - c).normalized() * rh, (q - c).normalized() * rh
                x.face([p, q, c + dq, c + dp], black, None, [0.9, 0.9, 1.15, 1.15], (s, 0, 0))
                if s > 0:
                    x.face([c + dp, c + dq, c + dq - V((0.64, 0, 0)), c + dp - V((0.64, 0, 0))], m["raw"], None, 0.9, -(dp + dq))
    for s in (-1, 1):
        x.turned(at + V((s * 0.3, 0, 0)), (s, 0, 0), [(0, 1.5), (0.55, 1.4), (0.8, 1.15), (0.8, 0.7), (1.0, 0.7), (1.05, 0.55)], mat, 12, (False, True), tones=[0.8, 1.1, 1.25, 0.9, 1.1, 1.2])
    seg = lambda a: [at + V((e, math.cos(a) * r, math.sin(a) * r)) for r, e in ((R * 0.715, 0.25), (R * 0.82, 0.25), (R * 0.82, 0.72), (R * 0.735, 0.72))]
    x.loft([seg(t) for t in (-0.85, -0.5, -0.17, 0.17, 0.5, 0.85)], mat, shade=1.15, caps_tone=(1.2, 1.2))
    for t in (-0.6, 0.0, 0.6):
        x.bolt(at + V((0.72, math.cos(t) * R * 0.777, math.sin(t) * R * 0.777)), "+x", m["raw"], 0.32, 0.3)
    return [x.done()]


def bearing(m):
    """What the flywheel's shaft runs in: a cast boss bolted on the barrel's flank."""
    x, (_, fy, fz) = Mould("bearing"), FLY
    x.box(Frame((8.6, fy, fz), "+x"), 5.6, 5.0, 1.1, m["iron"], 0.3)
    x.turned((9.6, fy, fz), "+x", [(0, 1.7), (0.3, 1.7), (0.45, 1.4), (0.45, 0.8), (1.2, 0.8)], m["raw"], 10, (False, False), tones=[0.8, 1.1, 1.1, 0.9, 1.0])
    return [x.done()]


# --- the frame, the bed, the front ----------------------------------------------------------------------------------------------------------

def frame(m):
    """The girders, the axles' springs and differentials, the tandem's rockers."""
    parts = []
    for s in (-1, 1):
        parts += girder(f"girder{s}", m, (s * GIRDER_X, GIRDER_Y, -30.2), (s * GIRDER_X, GIRDER_Y, 32.0), "M")
    x, mat = Mould("axles"), m["iron"]
    x.turned((0, WHEEL_Y + 0.2, FRONT), "+x", [(-7.8, 0.7), (-7.0, 1.0), (7.0, 1.0), (7.8, 0.7)], mat, 8)
    for z in REAR:
        x.turned((0, WHEEL_Y + 0.2, z), "+x", [(-7.6, 0.8), (-2.6, 1.0), (-1.9, 2.0), (1.9, 2.0), (2.6, 1.0), (7.6, 0.8)], mat, 10, tones=[0.9, 1.0, 1.1, 1.1, 1.0, 0.9])
        x.turned((0, WHEEL_Y + 0.3, z), "+z", [(-1.9, 1.0), (-1.4, 1.7), (1.4, 1.7), (2.4, 1.0), (3.2, 0.8)], mat, 10)
    x.turned((0, WHEEL_Y + 0.3, REAR[1] + 2.8), "+z", [(0, 0.6), (7.8, 0.6)], m["raw"], 7)
    x.turned((0, WHEEL_Y + 0.3, REAR[0] + 2.8), "+z", [(0, 0.6), (13.0, 0.6)], m["raw"], 7)
    for s in (-1, 1):
        for half, y in ((5.4, -3.2), (4.0, -2.85), (2.6, -2.5)):
            x.loft([[V((s * GIRDER_X + a, y + b + 0.022 * z * z - 0.1, FRONT + z)) for a, b in ((-0.8, -0.18), (0.8, -0.18), (0.8, 0.18), (-0.8, 0.18))] for z in (-half, -half / 2, 0, half / 2, half)], mat, shade=_off(0.1))
        x.box(Frame((s * GIRDER_X, -4.6, FRONT), "+y", "+z"), 2.2, 2.0, 2.4, m["frame"], 0.15)
        mid = sum(REAR) / 2
        for half, y in ((7.4, -2.9), (5.6, -3.3), (3.8, -3.7), (2.2, -4.1)):
            x.loft([[V((s * 6.7 + a, y + b - 0.018 * z * z + 0.6, mid + z)) for a, b in ((-0.8, -0.18), (0.8, -0.18), (0.8, 0.18), (-0.8, 0.18))] for z in (-half, -half / 2, 0, half / 2, half)], mat, shade=_off(0.1))
        x.loft([[V((s * px, py, mid + pz)) for pz, py in ((-2.2, 1.2), (2.2, 1.2), (1.2, -4.2), (-1.2, -4.2))] for px in (5.5, 5.9, 7.4, 7.8)], m["frame"], tones=[1.0, 1.0, 1.0, 1.1])
    parts.append(x.done())
    return parts


def bed(m, wood, grey):
    """The bed: sleepers across bearers on the girders, a rolled rim round them, a tail beam with its hook and a stirrup to climb up by."""
    parts, x = [], Mould("bed")
    under = BED_TOP - 0.8
    for z, half in ((BED_FRONT - 0.4, 8.4), (-9.4, 8.1), (-15.0, 11.2), (-20.6, 8.1), (-26.7, 11.2)):      # the short ones over the wheels
        parts += beam(f"bearer{z}", m, (-half, under - 0.75, z), (half, under - 0.75, z), 1.5, ends=(False, False))
    for s in (-1, 1):                               # a sill under the bearers' ends, inside the wheels
        x.box(Frame((s * 7.75, under - 1.65, (BED_FRONT + BED_BACK) / 2), "+y", "+z"), 1.1, BED_FRONT - BED_BACK - 0.6, 1.6, m["frame"], 0.15, tone=0.9)
    n, long = 11, BED_FRONT - BED_BACK - 1.0
    for i in range(n):
        z, w = BED_FRONT - 0.5 - long * (i + 0.5) / n, long / n - 0.14
        tone, dy, dw = _off(0.2), RNG.uniform(-0.08, 0.04), RNG.uniform(-0.12, 0.0)
        end_ = 8.45 if any(abs(z - a) < 3.9 for a in REAR) else 11.25      # sawn off where a balloon tyre comes up
        ring = lambda px, k: [V((px, under + dy, z - w / 2 + k)), V((px, BED_TOP + dy - 0.12, z - w / 2 + k + dw)), V((px, BED_TOP + dy, z - w / 2 + 0.16 + k)), V((px, BED_TOP + dy, z + w / 2 - 0.16 + k)), V((px, BED_TOP + dy - 0.12, z + w / 2 + k)), V((px, under + dy, z + w / 2 + k))]
        x.loft([ring(px, 0.05 * noise.noise(V((px / 4, i * 2.1, 0)))) for px in (-end_, -end_ / 2, 0, end_ / 2, end_)], wood, side=[0.8, 1.15, 1.0, 1.15, 0.8, 0.7], tones=[tone * _off(0.06) for _ in range(5)])
        for s in (-1, 1):
            for e in (-0.5, 0.5):
                x.rivet((s * min(end_ - 1.0, GIRDER_X + 3.6), BED_TOP + dy, z + e), "+y", m["raw"], 0.26, 0.9)
    f = lambda px, py, z: V((px, py, z))
    for s in (-1, 1):                               # the rim: a channel with a rolled lip
        side = lambda low: [(11.3, low), (11.9, low), (12.0, max(low + 0.1, BED_TOP - 0.1)), (12.0, BED_TOP + 0.6), (11.75, BED_TOP + 0.85), (11.4, BED_TOP + 0.75), (11.3, BED_TOP + 0.3)]
        cuts = [(BED_BACK, 0.0)] + [(a + d, k) for a in REAR[::-1] for d, k in ((-4.1, 0.0), (-3.0, 1.0), (3.0, 1.0), (4.1, 0.0))] + [(BED_FRONT, 0.0)]
        x.loft([[f(s * a, b, z) for a, b in side(under - 0.3 + 1.05 * k)] for z, k in cuts], m["frame"], side=[0.8, 1.05, 1.15, 1.3, 1.3, 1.0, 0.8])
        for za, zb in ((-12.0, BED_FRONT - 0.4), (-25.5, -16.5)):               # thin steel in their place, flush: the wheels come up under it
            g = Frame((s * 9.88, BED_TOP - 0.12, (za + zb) / 2), "+y", "+z")
            x.rect(g, 2.8, zb - za, [(0, 0), (0.13, 0), (0.18, -0.08)], grey, 0.2, 1, (True, True), tones=[0.8, 1.15, 0.95])
            for u in (-1.0, 1.0):
                for v in (za + 0.6, (za + zb) / 2, zb - 0.6):
                    x.rivet((s * 9.88 + u, BED_TOP + 0.05, v), "+y", m["raw"], 0.28, 0.9)
    x.rect(Frame((0, BED_TOP - 1.35, BED_BACK - 0.1), "-z"), 24.0, 3.6, [(-0.5, 0), (0.6, 0), (0.95, -0.35)], m["frame"], 0.8, 2, (True, True), tones=[0.9, 1.1, 1.2])
    x.box(Frame((0, BED_TOP - 1.7, BED_BACK - 1.0), "-z"), 2.8, 2.6, 0.8, m["iron"], 0.2)
    ringed(x, (0, BED_TOP - 1.7, BED_BACK - 2.5), "+y", 0.95, 0.32, m["raw"], 6, 12)
    for u in (-10.2, -9.2, 9.2, 10.2):
        for v in (-0.9, -2.1):
            x.rivet((u, BED_TOP + v, BED_BACK - 1.05), "-z", m["frame"], 0.34)
    z = BED_BACK - 1.2
    x.pipe([(-8.3, 2.6, z + 0.2), (-8.3, 1.4, z), (-8.1, -2.6, z), (-4.9, -2.6, z), (-4.7, 1.4, z), (-4.7, 2.6, z + 0.2)], 0.32, m["raw"], 6, 0.7)
    x.box(Frame((-6.5, -2.75, z), "+y", "+z"), 3.0, 1.6, 0.4, m["frame"], 0.1, tone=1.15)
    # The front edge, up against the barrel's end, short of the flywheel.
    x.bar((-10.6, BED_TOP + 0.1, BED_FRONT), (10.2, BED_TOP + 0.1, BED_FRONT), 0.7, 1.4, m["frame"])
    parts.append(x.done())
    return parts


def front(m):
    """The frame's front: a beam across the girders' ends, two cheeks ahead of it and the tow drum between them, its rope wound on it; a lamp on
    each end of the beam."""
    parts, x, mat = beam("bumper", m, (-10.6, -0.9, 32.9), (10.6, -0.9, 32.9), "L", ends=(False, False)), Mould("drum"), m["iron"]
    y, z, n, r0 = -1.3, 36.1, 9, 1.55
    rope = [(-3.7 + 7.4 * i / (2 * n), r0 + (0.17 if i % 2 else -0.05)) for i in range(2 * n + 1)]
    x.turned((0, y, z), "+x", rope, m["rope"], 12, (False, False), tones=[1.0 if i % 2 else 0.55 for i in range(2 * n + 1)])
    for s in (-1, 1):
        x.turned((s * 3.65, y, z), (s, 0, 0), [(0, 0.8), (0, 2.05), (0.14, 2.2), (0.56, 2.2), (0.7, 2.05), (0.7, 0.8)], mat, 16, (False, False), tones=[0.7, 1.0, 1.25, 1.25, 1.0, 0.8])
        cheek = [(33.6, 0.5), (35.6, 0.4), (37.3, -0.5), (37.6, -1.7), (36.9, -2.9), (35.0, -2.9), (33.6, -2.3)]
        x.loft([[V((s * px, py, pz)) for pz, py in cheek] for px in (4.55, 4.7, 5.6, 5.75)], m["frame"], tones=[1.0, 1.0, 1.1, 1.1])
        x.turned((s * 5.6, y, z), (s, 0, 0), [(0, 1.15), (0.4, 1.15), (0.55, 0.95), (0.55, 0.5), (0.95, 0.5)], m["raw"], 9, (False, True), tones=[0.8, 1.1, 1.1, 0.8, 1.0])
    x.pipe([(2.4, y + 1.6, z - 0.2), (3.0, y + 1.9, z - 1.0), (3.4, y + 0.6, 34.6)], 0.28, m["rope"], 6, 0.9, 2)
    x.pipe([(0, y - 1.5, z + 1.3), (0.2, y - 2.2, z + 1.8), (0.1, y - 3.1, z + 1.7), (-0.3, y - 3.2, z + 1.0)], 0.34, m["raw"], 6, 0.8, 2, tones=[1.0, 1.1])
    for s in (-1, 1):            # its ends: black blocks, two bolts through each
        x.rect(Frame((s * 10.4, -0.9, 32.9), (s, 0, 0), (0, 1, 0)), 3.7, 3.7, [(-1.6, 0), (0.5, 0), (0.75, -0.3)], m["paint"], 0.6, 1, (True, True), tones=[0.9, 1.1, 1.2])
        for v in (-0.85, 0.85):
            x.bolt((s * 9.85, -0.9 + v, 34.75), "+z", m["raw"], 0.5)
    parts.append(x.done())
    start = RNG.getstate()
    for s in (-1, 1):            # a pair, worn alike
        RNG.setstate(start)
        parts += search(f"lamp{s}", m, (s * LAMP[0], LAMP[1], LAMP[2]), "+z", 1.7, 1.15)
    return parts


def guards(m, grey):
    """A thick plate over each front wheel, bent down at its ends, on two brackets off the barrel's flank; a long one along each side of the bed over both
    rear wheels, broad at its ends, narrow between them where the wheels come up beside the bed, lashing rings on it."""
    x = Mould("guards")
    for s in (-1, 1):
        line = ((-6.7, 2.7), (-5.8, 3.95), (-4.4, 4.6), (4.2, 4.6), (5.7, 3.85), (6.9, 2.5))
        x.loft([[V((s * (10.9 + a), y + b, FRONT + z)) for a, b in ((-2.3, 0.05), (1.45, 0.0), (1.55, 0.6), (2.15, 0.65), (2.3, 0.45), (2.3, -0.6), (-2.3, -0.55))] for z, y in line],
               grey, side=[1.05, 0.95, 1.25, 1.3, 1.1, 0.6, 1.0], caps_tone=(1.25, 1.25))
        for v in (-3.4, 3.2):
            x.loft([[V((s * a, b, FRONT + v + e)) for a, b in ((9.2, 6.7), (10.0, 6.5), (12.3, 4.95), (12.3, 4.3), (9.0, 4.3))] for e in (-0.35, 0.35)], m["frame"], side=[0.9, 1.2, 1.1, 0.9, 1.0])
            for u in (9.9, 11.9):
                x.rivet((s * u, 4.62, FRONT + v + 1.0), "+y", grey, tone=1.3)
        # Its line: (z, the top's y, the inner edge's x).
        line = ((-2.3, -1.2, 8.9), (-2.6, 0.6, 8.9), (-3.85, 2.5, 10.8), (-5.4, 3.95, 11.8), (-7.2, 4.6, 11.8), (-15.0, 4.63, 11.8), (-23.0, 4.6, 11.8), (-25.1, 3.95, 11.8), (-26.9, 2.35, 10.8), (-27.9, 0.4, 8.9), (-28.15, -1.4, 8.9))
        rings = []
        for i, (z, y, xi) in enumerate(line):
            (za, ya, _), (zb, yb, _) = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
            n = V((0, abs(zb - za), (yb - ya) * (1 if zb < za else -1))).normalized()       # out of the wheel's side of the plate
            dent = 0.06 * noise.noise(V((i * 1.3, s * 3.0, 0)))
            rings.append([V((s * a, y, z)) + n * (b + dent) for a, b in ((xi, 0.0), (12.95, -0.03), (13.05, 0.6), (13.65, 0.65), (13.8, 0.45), (13.8, -0.55), (xi, -0.5))])
        x.loft(rings, grey, side=[1.05, 0.95, 1.25, 1.3, 1.1, 0.6, 1.0], caps_tone=(1.25, 1.25))
        for z in (-8.2, -15.0, -21.8):
            x.box(Frame((s * 12.4, 4.45, z), "+y"), 1.0, 1.7, 0.4, m["iron"], 0.12)
            ringed(x, (s * 12.45, 5.0, z), (0, 1, 0.12), 0.62, 0.19, m["raw"], 5, 9)
    return [x.done()]


def tail(m, paint, coal):
    """The second stores, hung behind the last axle, where one gets at them from the ground. Between the girders a bunker of plate, open behind the tail beam,
    where the coal slides down to whoever shovels it; on the left, under the beam, a tank across, its lidded mouth behind the beam."""
    x, black, half, (low, lip), fore = Mould("rear_bunker"), m["paint"], TAIL_BIN, (-3.1, -1.05), -31.3
    line = [(-25.6, 0.9), (-28.4, low), (-33.0, low), (-33.7, -2.5), (-33.7, lip), (fore, 0.5), (-30.0, 0.6)]
    x.loft([[V((px, y, z)) for z, y in line] for px in (-half, half)], black, side=[0.8, 0.7, 0.9, 1.05, 0.6, 0.7, 0.7])
    rim = [((-half - 0.1, lip + 0.2, -33.8), (half + 0.1, lip + 0.2, -33.8))]
    rim += [((s * (half + 0.02), lip + 0.12, -34.0), (s * (half + 0.02), 0.98, -31.62)) for s in (-1, 1)]
    for a, b in rim:                                # the angle iron round its mouth
        x.bar(a, b, 0.5, 0.7, m["frame"], (0, 1, 0), tones=[1.15, 1.15])
    for px in (-1.7, 1.7):
        x.box(Frame((px, (low + lip) / 2 + 0.2, -33.68), "-z"), 0.6, 1.5, 0.2, m["frame"], 0.08, tone=1.1)
    for px in (-2.8, -0.85, 0.85, 2.8):
        x.rivet((px, -2.2, -33.7), "-z", black, tone=1.3)
    for z in (-28.9, -30.05):                       # the irons it lies in, from girder to girder
        path = [(-4.6, -2.15), (-4.6, low - 0.14), (4.6, low - 0.14), (4.6, -2.15)]
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            x.bar((ax, ay, z), (bx, by, z), 0.7 if ay == by else 0.85, 0.34, m["frame"], (0, 1, 0) if ay == by else (1, 0, 0))

    def put(u, v):
        bulge = math.sin(math.pi * u) ** 0.5 * math.sin(math.pi * v) ** 0.8
        return V(((u - 0.5) * (2 * half - 0.3), lip + 0.1 + (0.62 - lip) * v ** 0.85 + 0.35 * bulge, -33.62 + (fore + 33.62) * v))
    heap(x, coal, put, 13, 5, 33)
    parts, x, (x0, x1) = [x.done()], Mould("rear_tank"), TAIL_TANK
    line, (cz, cy) = [(-29.4, -3.3), (-30.0, -3.95), (-32.5, -3.95), (-33.2, -3.25), (-33.2, -1.0), (-31.85, 0.45), (-31.4, 0.6), (-29.9, 0.6), (-29.4, 0.1)], (-31.3, -1.65)
    ring = lambda px, k: [V((px, cy + (y - cy) * k, cz + (z - cz) * k)) for z, y in line]
    x.loft([ring(x0, 0.72), ring(x0 + 0.3, 0.93), ring(x0 + 0.75, 1.0), ring(x1 - 0.75, 1.0), ring(x1 - 0.3, 0.93), ring(x1, 0.72)], paint, tones=[0.95, 1.15, 1.05, 1.0, 1.15, 0.95])
    for px in (x0 + 1.3, x1 - 1.25):                # its bands, the lid clear of both
        x.loft([ring(px - 0.35, 0.98), ring(px - 0.32, 1.07), ring(px + 0.32, 1.07), ring(px + 0.35, 0.98)], paint, (False, False), tones=[0.8, 1.25, 1.25, 0.8])
        for y in (-2.9, -2.1, -1.3):
            x.rivet((px, y, -33.33), "-z", paint, tone=1.35)
        x.box(Frame((px, 0.5, -30.65), "+y", "+z"), 0.8, 1.0, 0.5, m["frame"], 0.0)          # by them it hangs from the beam
    filler(x, m, paint, Frame(((x0 + x1) / 2 + 0.05, -0.3, -32.53), (0, 1.35, -1.45), (0, 1.45, 1.35)), 1.6, 1.15)
    return parts + [x.done()]


# --- what the bed takes ---------------------------------------------------------------------------------------------------------------------

def benches(m, grey):
    """Benches for six, facing each other: a boiler shell sawn in half lengthways, a half a side behind the backs, its rim dipping between the rows, where
    one climbs in; along it a locker with a pad a rider."""
    x, black, z0, z1, n = Mould("shells"), m["paint"], -5.8, -29.2, 32
    out = lambda y: 11.45 * math.sqrt(1 - ((y - 11.5) / 14) ** 2)
    zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
    rim = lambda z: 12.7 + 2.3 * math.sin(math.pi / 2 * max(-1.0, min(1.0, 1.35 * math.cos(math.tau * (z - ROWS[0]) / (ROWS[0] - ROWS[1])) + 0.25)))
    for s in (-1, 1):
        x.new()
        q, rows = 1 / black["tile"], []
        for z in zs:
            row = []
            for k in range(8):
                y = BED_TOP + 0.05 + (rim(z) - BED_TOP - 0.05) * k / 7
                dent = 0.12 * noise.noise(V((y / 5, z / 5, s * 4.0)))
                row.append((V((s * (out(y) + dent), y, z)), (z * q, y * q)))
            rows.append(row)
        for ra, rb in zip(rows, rows[1:]):
            for k in range(7):
                c = (ra[k], ra[k + 1], rb[k + 1], rb[k])
                x.face([a for a, _ in c], black, [uv for _, uv in c], [wk._wear(a, V((s, 0, 0))) for a, _ in c], (s, 0, 0))
                x.face([a - V((s * 0.45, 0, 0)) for a, _ in c], black, [uv for _, uv in c], 0.85, (-s, 0, 0))
        edge = [V((s * (out(rim(z)) - 0.2), rim(z), z)) for z in zs]
        low = [V((s * (out(BED_TOP + 0.3) - 0.2), BED_TOP + 0.3, z)) for z in (z0, z1)]
        x.pipe([low[0]] + edge + [low[1]], 0.42, m["frame"], 7, 0.5, 1, tones=[1.1, 1.1])
        for z in (-13.0, -21.0):                    # the straps over its seams
            strap = lambda y: [V((s * (out(y) + e), y, z + d)) for d, e in ((-0.9, 0.0), (-0.8, 0.22), (0.8, 0.22), (0.9, 0.0))]
            x.loft([strap(y) for y in (BED_TOP + 0.2, 7.0, 9.0, rim(z) - 0.2)], black, side=[1.2, 1.1, 1.2, 0.7])
            for y in (5.9, 7.1, 8.3, 9.5):
                for d in (-0.45, 0.45):
                    x.rivet((s * (out(y) + 0.22), y + d * 0.4, z + d), (s, 0, 0), black, tone=1.3)
        # The locker, its doors on the aisle.
        zc, long = (z0 + z1) / 2, z0 - z1 - 1.0
        x.rect(Frame((s * 7.4, BED_TOP + 0.02, zc), "+y", "+z"), 4.6, long, [(0, 0), (3.1, 0), (3.25, -0.12)], black, 0.3, 1, tones=[0.8, 1.05, 1.0])
        x.box(Frame((s * 7.3, BED_TOP + 3.25, zc), "+y", "+z"), 5.2, long + 0.3, 0.38, m["iron"], 0.1, tone=1.05)
        for i, z in enumerate(ROWS):
            d = Frame((s * 5.1, BED_TOP + 1.65, z), (-s, 0, 0))
            x.rect(d, 5.8, 2.3, [(0, 0), (0.22, 0), (0.32, -0.12)], grey, 0.5, 1, tones=[0.7, 1.1 * _off(0.08), 1.0])
            x.bar(d.p(-0.8, 0.45, 0.5), d.p(0.8, 0.45, 0.5), 0.28, 0.3, m["raw"], d.out)
            # The pads: seat and back, no two alike.
            tone = _off(0.12)
            x.rect(Frame((s * 7.25, BED_TOP + 3.6, z + RNG.uniform(-0.1, 0.1)), "+y", "+z"), 4.9, 5.2 * _off(0.03), [(0, -0.1), (0.35, 0), (0.72, -0.2), (0.9, -0.8)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.2, 1.25], shade=tone)
            lean = math.radians(5)
            b = Frame((s * 9.57, BED_TOP + 7.7, z), (-s * math.cos(lean), math.sin(lean), 0), (s * math.sin(lean), math.cos(lean), 0))
            x.rect(b, 5.3, 5.9, [(-1.3, 0), (-0.75, 0), (-0.7, -0.1)], m["iron"], 0.8, 1, (True, True), tones=[0.8, 1.15, 1.0])
            x.rect(b, 4.8, 5.4, [(-0.75, 0), (-0.3, 0), (0.0, -0.4)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.15], shade=tone * _off(0.06))
    return [x.done()]


def sack(x, mat, tone, at, size, turn=0.0, seed=0.0, tie=None):
    """A full sack lying at at (the middle of its underside), size (across, high, long), turned about the vertical, squeezed flat at its ends; tone: how
    sooty it is; tie: the material of the cord round its neck."""
    at, (w, h, l) = V(at), size
    c, s, rings, tones = math.cos(turn), math.sin(turn), [], []
    for t, kw, kh in ((-0.52, 0.5, 0.10), (-0.47, 0.86, 0.34), (-0.34, 0.99, 0.80), (-0.1, 1.0, 1.0), (0.14, 0.98, 0.97), (0.34, 0.90, 0.76), (0.44, 0.50, 0.42), (0.47, 0.34, 0.30), (0.54, 0.46, 0.34)):
        ring = []
        for i in range(12):
            a = math.tau * (i + 0.5) / 12
            u = math.copysign(abs(math.cos(a)) ** 0.72, math.cos(a)) * w / 2 * kw
            v = (math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)) * kh + 1 - (1 - kh) * 0.45) * h / 2
            p = V((u, max(0.0, v), t * l))
            k = 1 + 0.16 * noise.noise(V((p.x * 0.5 + seed, p.y * 0.8, p.z * 0.5 + seed * 1.7)))
            p = V((p.x * k, p.y * k, p.z))
            ring.append(at + V((p.x * c + p.z * s, p.y, -p.x * s + p.z * c)))
        rings.append(ring)
        tones.append(0.8 if kh < 0.5 else 1.0 * _off(0.06))
    x.loft(rings, mat, tones=tones, shade=tone, side=[1.0, 1.08, 1.15, 1.15, 1.08, 1.0, 0.85, 0.7, 0.65, 0.65, 0.7, 0.85])
    if tie:
        ring = lambda r, d: [q + (q - sum(rings[7], V((0, 0, 0))) / 12).normalized() * r + V((s, 0, c)) * d for q in rings[7]]
        x.loft([ring(-0.05, -0.2), ring(0.16, -0.16), ring(0.16, 0.16), ring(-0.05, 0.2)], tie, (False, False), tones=[0.8, 1.2, 1.2, 0.8])


def case(x, wood, lo, hi, iron, tone=1.0):
    """A wooden case: planks between battens, iron round two edges."""
    lo, hi = V(lo), V(hi)
    c, d = (lo + hi) / 2, hi - lo
    n = max(2, round(d.y / 2.4))
    for i in range(n):                              # planks round it, the lid's last
        y, h = lo.y + d.y * i / n, d.y / n - 0.08
        x.box(Frame((c.x, y, c.z), "+y", "+z"), d.x - 0.5, d.z - 0.5, h, wood, 0.08, tone=tone * _off(0.14))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x.box(Frame((c.x + sx * (d.x / 2 - 0.45), lo.y, c.z + sz * (d.z / 2 - 0.45)), "+y", "+z"), 0.9, 0.9, d.y + 0.02, wood, 0.08, tone=tone * _off(0.1) * 1.1)
    for sx in (-1, 1):
        x.box(Frame((c.x + sx * d.x * 0.27, hi.y - 0.02, c.z), "+y", "+z"), 1.3, d.z - 0.1, 0.35, wood, 0.08, tone=tone * _off(0.1) * 1.15)
    for sz in (-1, 1):
        x.box(Frame((c.x, lo.y + d.y * 0.8, c.z + sz * (d.z / 2 - 0.28)), (0, 0, sz)), d.x - 1.7, 0.7, 0.2, iron, 0.06)


def racks(m, grey, tank, coal):
    """Cargo between plate sides: stakes in the bed, a boiler plate or three bars between two of them, a tailboard; drums and cases in front, coal in sacks
    behind, lashed down."""
    x, black, side = Mould("sides"), m["paint"], 11.62
    parts, posts = [], (-5.9, -13.6, -21.4, -29.3)
    for s in (-1, 1):
        for z in posts:
            parts += beam(f"stake{s}{z}", m, (s * 10.72, BED_TOP, z), (s * 10.72, 13.4, z), 1.15, (0, 0, 1), (False, False))
            x.box(Frame((s * 10.72, 13.3, z), "+y", "+z"), 1.5, 1.5, 0.4, m["frame"], 0.12, tone=1.2)
        out = "+x" if s > 0 else "-x"
        for i, kind in enumerate(("grey", "black", "bars") if s > 0 else ("bars", "black", "grey")):
            za, zb = posts[i], posts[i + 1]
            zc, w = (za + zb) / 2, za - zb - 0.35
            if kind == "bars":
                for y in (6.6, 9.4, 12.2):
                    x.pipe([(s * 11.5, y, za + 0.7), (s * 11.5, y - 0.15, zc), (s * 11.5, y, zb - 0.7)], 0.36, m["raw"], 6, 1.0, 1)
                continue
            h, mat, turn = (8.6, black, 0.012) if kind == "black" else (7.3, grey, -0.02)
            f = Frame((s * (side - 0.35), 4.95 + h / 2, zc), out, (0, math.cos(turn), math.sin(turn)))
            x.rect(f, w, h, [(0, 0), (0.42, 0), (0.55, -0.14)], mat, 0.9, 2, (True, True), tones=[0.85, 1.1, 1.0])
            wk._lip(x, f, w, h, 0.45, mat, 0.6, 0.28, 1.25)
            for u in (-w / 2 + 1.0, w / 2 - 1.0):
                for k in range(5):
                    x.rivet(f.p(u, (k - 2) * h / 5.6, 0.55), f.out, mat, tone=1.3)
    # The tailboard, hinged at the bed.
    t = Frame((0, 7.1, BED_BACK - 0.1), "-z", (0, 1, -0.05))
    x.rect(t, 20.6, 5.0, [(-0.25, 0), (0.25, 0), (0.4, -0.15)], black, 0.9, 2, (True, True), tones=[0.85, 1.1, 1.0])
    wk._lip(x, t, 20.6, 5.0, 0.3, black, 0.6, 0.28, 1.25)
    for u in (-7.0, 7.0):
        x.bar(t.p(u, -2.4, 0.55), t.p(u, 1.6, 0.55), 1.1, 0.4, m["iron"], t.out)
        x.turned(t.p(u - 0.9, -2.45, 0.5), "+x", [(0, 0.45), (1.8, 0.45)], m["raw"], 7)
    parts.append(x.done())
    # The load.
    for i, (px, pz, mat) in enumerate(((7.3, -8.6, black), (1.1, -8.3, tank), (7.0, -15.0, tank))):
        parts += drum(f"drum{i}", m, (px, BED_TOP + 4.45, pz), "+y", 2.85, 8.7, False, mat)
    x, wood, y0 = Mould("load"), m["wood"], BED_TOP + 0.02
    case(x, wood, (-10.0, y0, -13.0), (-2.6, y0 + 6.6, -5.4), m["iron"], 0.95)
    case(x, wood, (-8.8, y0 + 6.95, -11.4), (-3.2, y0 + 10.6, -6.4), m["iron"], 1.1)
    case(x, wood, (-10.0, y0, -29.5), (-2.4, y0 + 4.4, -22.3), m["iron"], 0.88)
    lay = [(-7.5, 0.0, -17.6, 0.06), (-2.5, 0.0, -17.5, -0.05), (2.3, 0.0, -17.3, 0.04), (0.6, 0.0, -25.6, 0.05), (5.6, 0.0, -26.0, -0.06),
           (-5.6, 2.55, -17.4, -0.10), (-0.4, 2.55, -17.7, 0.12), (3.2, 2.55, -25.3, 1.50), (-6.0, 4.65, -25.8, 1.62), (-3.2, 5.0, -17.4, 1.45)]
    for i, (px, dy, pz, turn) in enumerate(lay):
        sack(x, m["canvas"], 0.6 * _off(0.08), (px, y0 + dy, pz), (5.0 * _off(0.05), 2.9 * _off(0.06), 8.2 * _off(0.03)), turn, i * 2.3, m["rope"])
    # One stands open, its coal showing.
    c = V((8.1, y0, -20.4))
    ring = lambda y, r: [c + V((math.cos(a) * r * (1 + 0.07 * math.sin(3 * a + y)), y, math.sin(a) * r * (1 - 0.06 * math.cos(2 * a + y)))) for a in (math.tau * i / 14 for i in range(14))]
    x.loft([ring(0.0, 1.5), ring(0.4, 1.85), ring(2.6, 1.98), ring(4.9, 1.75), ring(5.35, 1.95), ring(5.7, 2.0), ring(5.75, 1.8), ring(5.2, 1.55)], m["canvas"], shade=0.58, tones=[0.7, 0.9, 1.05, 1.0, 0.95, 1.2, 1.15, 0.6], caps_mat=(None, coal))
    with apart(23, 32):
        for i in range(20):
            a, r = math.tau * 0.382 * i, 1.15 * math.sqrt((i + 0.5) / 20)
            lump(x, coal, c + V((math.cos(a) * r, 5.3 + 0.4 * (1 - r / 1.15), math.sin(a) * r)), RNG.uniform(0.25, 0.44))
    parts.append(x.done())
    x, trees = Mould("ropes"), [under(ob) for ob in parts]
    for a, b in (((-12.45, 5.3, -8.2), (12.45, 5.3, -8.2)), ((-12.45, 5.3, -15.0), (12.45, 5.3, -18.0)), ((-12.45, 5.3, -21.8), (12.45, 5.3, -27.4))):
        lashing(x, trees, V(a), V(b), m["rope"])
    parts.append(x.done())
    return parts


def under(ob):
    """The surface of a part, for what is laid over it."""
    return BVHTree.FromPolygons([V((-v.co.x, v.co.z, v.co.y)) for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def lashing(x, trees, a, b, mat, r=0.2):
    """A rope from a to b, taut over whatever stands between them."""
    n, line = 60, [(0.0, a.y)]
    for i in range(1, n):
        p = a.lerp(b, i / n)
        tops = [hit[0].y for hit in (t.ray_cast(V((p.x, 60, p.z)), V((0, -1, 0))) for t in trees) if hit[0]]
        if tops:
            line.append((i / n, max(tops) + r * 0.7))
    hull = []
    for q in line + [(1.0, b.y)]:
        while len(hull) > 1 and (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0]) <= (q[1] - hull[-2][1]) * (hull[-1][0] - hull[-2][0]):
            hull.pop()
        hull.append(q)
    x.pipe([V((a.lerp(b, t).x, y, a.lerp(b, t).z)) for t, y in hull], r, mat, 6, 0.4, 1)


def gun_deck(m, grey):
    """Two gunners' tubs, each a ring cut from a boiler and stood on end, open towards the middle: in each a pedestal for the gun and the gunner's stool
    before it. The right one stands ahead of the left one, to keep the guns apart. Lockers in the corners between them."""
    x, black, iron = Mould("tubs"), m["paint"], m["iron"]
    for s, z in ((-1, GUNS[0]), (1, GUNS[1])):
        c, R, top = V((s * TUB_X, 0, z)), TUB_R, BED_TOP + 5.7
        at = lambda a, r, y: c + V((s * math.cos(a) * r, y, math.sin(a) * r))       # angle 0 outboard
        # The ring's plate: from one side of its door to the other, lower towards it.
        turns = [math.radians(-138 + 276 * i / 36) for i in range(37)]
        rim = lambda a: top - 1.5 * max(0.0, (abs(math.degrees(a)) - 95) / 43) ** 1.5
        rings = []
        for a in turns:
            y1 = rim(a)
            rings.append([at(a, r, y) for r, y in ((R, BED_TOP + 0.05), (R + 0.02, BED_TOP + 2.8), (R, y1), (R - 0.5, y1), (R - 0.5, BED_TOP + 0.05))])
        x.loft(rings, black, side=[1.0, 1.05, 1.2, 0.8, 0.7], caps_tone=(1.2, 1.2))
        x.pipe([at(turns[0], R - 0.25, BED_TOP + 0.2)] + [at(a, R - 0.25, rim(a)) for a in turns] + [at(turns[-1], R - 0.25, BED_TOP + 0.2)], 0.42, m["frame"], 7, 0.5, 1, tones=[1.1, 1.1])
        for y in (BED_TOP + 0.95, BED_TOP + 4.6):                                    # its rivets, two belts
            for i in range(24):
                a = math.radians(-126 + 252 * i / 23)
                if y < rim(a) - 0.7:
                    x.rivet(at(a, R, y), at(a, 1, 0) - c, black, tone=1.3)
        x.loft([[at(a, r, y) for r, y in ((R - 0.1, BED_TOP + 0.03), (R + 0.65, BED_TOP + 0.03), (R + 0.65, BED_TOP + 0.28), (R + 0.1, BED_TOP + 0.5))] for a in turns[1:-1]], m["frame"], side=[0.7, 1.0, 1.25, 1.1])
        # The pedestal, its top 8.3 over the floor.
        p = c + V((-s * PIVOT, 0, 0))
        x.turned(p + V((0, BED_TOP, 0)), "+y", [(0.0, 1.9), (0.35, 1.9), (0.6, 1.5), (1.5, 0.95), (6.9, 0.82), (7.4, 1.15), (7.8, 1.75), (8.2, 1.8), (8.3, 1.7)], iron, 14, tones=[0.8, 1.15, 1.1, 0.95, 1.05, 1.1, 1.2, 1.15, 1.0])
        for i in range(6):
            a = math.tau * (i + 0.5) / 6
            x.bolt(p + V((math.cos(a) * 1.55, BED_TOP + 0.4, math.sin(a) * 1.55)), "+y", m["raw"], 0.3, 0.3)
        x.turned(p + V((0, BED_TOP + 4.6, 0)), "+y", [(0, 0.9), (0.05, 1.12), (0.7, 1.12), (0.75, 0.9)], m["raw"], 12, (False, False), tones=[0.8, 1.2, 1.2, 0.8])
        # The stool on an arm of the pedestal: the gunner's hips 2.5 ahead of it.
        q = p + V((s * 2.65, 0, 0))
        x.bar(p + V((s * 0.6, BED_TOP + 3.5, 0)), q + V((s * 0.6, BED_TOP + 3.5, 0)), 0.9, 1.0, m["frame"])
        x.turned(q + V((0, BED_TOP + 3.0, 0)), "+y", [(0, 0.55), (0.9, 0.55), (0.95, 1.2), (1.15, 1.45)], m["frame"], 10, tones=[0.9, 1.0, 1.1, 1.1])
        x.turned(q + V((0, BED_TOP + 4.1, 0)), "+y", [(0, 1.45), (0.2, 1.62), (0.45, 1.62), (0.66, 1.4)], m["leather"], 14, tones=[0.8, 1.1, 1.2, 1.15])
        # A plate for the gunner's feet.
        x.rect(Frame(p + V((s * 6.6, BED_TOP - 0.02, 0)), "+y", "+z"), 4.4, 7.6, [(0, 0), (0.1, 0), (0.14, -0.06)], grey, 0.6, 1, tones=[0.8, 1.1, 1.0])
    # The lockers: a long one on the left before the tub, a low one on the right behind the other.
    for i, (lo, hi) in enumerate((((1.6, BED_TOP, -14.2), (10.6, BED_TOP + 5.2, -8.9)), ((-10.6, BED_TOP, -29.6), (-2.6, BED_TOP + 3.9, -25.0)))):
        lo, hi = V(lo), V(hi)
        mid, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
        f = Frame((mid.x, lo.y, mid.z), "+y", "+z")
        mat = grey if i else black
        x.rect(f, w, d, [(0, 0), (h - 1.1, 0), (h - 1.05, 0.22), (h - 0.55, 0.22), (h - 0.1, -0.35), (h, -1.0)], mat, 0.8, 2, tones=[0.8, 1.0, 1.2, 1.25, 1.1, 1.0])
        way = -1 if i == 0 else 1
        g = Frame((mid.x, lo.y + h - 1.6, hi.z if way > 0 else lo.z), (0, 0, way))
        for u in (-w * 0.28, w * 0.28):
            x.box(g, 0.9, 1.7, 0.4, iron, 0.1, u=u, v=0.3)
        for u in (-w / 2 + 1.0, w / 2 - 1.0):
            for v in (0.0, -1.1, -2.2):
                if h - 1.6 + v > 0.4:
                    x.rivet(g.p(u, v, 0.0), g.out, mat, tone=1.3)
    return [x.done()]


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

def laid(x, put, w, h, mat, thick=0.5, r=1.0, turn=0.0, tone=1.0, bolts=(0, 0), bolt=None):
    """A plate with round corners on a surface, whose points put(u, v, lift) gives; turn tilts it there; bolts: how many along its width and its height,
    round its edge (of the material bolt, or rivets of its own)."""
    c, s, q = math.cos(turn), math.sin(turn), 1 / mat["tile"]
    at = lambda u, v, e: V(put(u * c - v * s, u * s + v * c, e))
    nu, mid = max(2, math.ceil(w / 3.0)), max(1, math.ceil((h - 2 * r) / 3.0))
    corner = [(r * (1 - math.cos(t)), r * (1 - math.sin(t))) for t in (0.0, 0.52, 1.05, math.pi / 2)]
    rows = [(-h / 2 + a, b) for a, b in corner] + [(-h / 2 + r + (h - 2 * r) * k / mid, 0.0) for k in range(1, mid)] + [(h / 2 - a, b) for a, b in corner[::-1]]
    flat_ = lambda inset: [[((w / 2 - inset - b * (1 - inset / r)) * (2 * i / nu - 1), v * (1 - 2 * inset / h)) for i in range(nu + 1)] for v, b in rows]
    loop = lambda g: g[0] + [row[-1] for row in g[1:]] + g[-1][-2::-1] + [row[0] for row in g[-2:0:-1]]
    outer, inner = flat_(0.0), flat_(0.15)
    x.loft([[at(u, v, e) for u, v in loop(g)] for g, e in ((outer, 0.0), (outer, thick - 0.16), (inner, thick))], mat, (False, False), tones=[0.85, 1.25, 1.2], shade=tone)
    x.new()
    for g, e, k in ((inner, thick, 1), (outer, 0.0, -1)):
        for ra, rb in zip(g, g[1:]):
            for i in range(nu):
                uv = (ra[i], ra[i + 1], rb[i + 1], rb[i])
                pts = [at(u, v, e) for u, v in uv]
                n = (at(*uv[0], e + 1) - pts[0]) * k
                x.face(pts, mat, [(u * q, v * q) for u, v in uv], [wk._wear(p, n) * tone for p in pts] if k > 0 else 0.7 * tone, n)
    spots = [(-w / 2 + 0.85 + (w - 1.7) * i / max(1, bolts[0] - 1), t * (h / 2 - 0.85)) for i in range(bolts[0]) for t in (-1, 1)]
    spots += [(t * (w / 2 - 0.85), -h / 2 + 0.85 + (h - 1.7) * i / (bolts[1] - 1)) for i in range(1, bolts[1] - 1) for t in (-1, 1)]
    for u, v in spots:
        p = at(u, v, thick)
        n = (at(u, v, thick + 1) - p).normalized()
        if bolt:
            x.bolt(p - n * 0.05, n, bolt, 0.42, 0.42)
        else:
            x.rivet(p, n, mat, tone=1.3 * tone)


def slab(x, points, out, thick, mat, tone=1.0, bevel=0.18, rivets=()):
    """A plate cut to an outline of game points, thick towards out; rivets: the edges (by their first corner) that have a line of them."""
    pts, o = [V(p) for p in points], _dir(out)
    c = sum(pts, V((0, 0, 0))) / len(pts)
    x.loft([pts, [p + o * (thick - bevel) for p in pts], [p + o * thick + (c - p).normalized() * bevel * 1.4 for p in pts]], mat, tones=[0.85, 1.25, 1.1], shade=tone)
    for i in rivets:
        a, b = pts[i], pts[(i + 1) % len(pts)]
        d, l = (b - a).normalized(), (b - a).length
        inward = o.cross(d) * (1 if o.cross(d).dot(c - a) > 0 else -1)
        n = max(2, round((l - 1.6) / 1.9) + 1)
        for k in range(n):
            x.rivet(a + d * (0.8 + (l - 1.6) * k / (n - 1)) + inward * 0.75 + o * thick, o, mat, tone=1.3 * tone)


def on_barrel(z, a, lift):
    """Where a plate laid on the barrel round (z, angle) has its points: u along it, v round it."""
    w = BARREL.station(z)[0]
    return lambda u, v, e: BARREL.at(z + u, a + math.degrees(v / w), lift + e)


def on_side(s, at_x, y, z, lean=0.0):
    """The same for an upright plate on a side: u along the vehicle, v up; lean: how far in it goes a unit of height."""
    return lambda u, v, e: V((s * (at_x + e - lean * v), y + v, z + u))


def hook(x, m, s, z, reach, low):
    """A flat iron hook over the lip of the board above the hind wheels, down to low at reach."""
    path = [(12.95, 4.55), (13.0, 5.45), (13.9, 5.5), (reach, 5.1), (reach, low)]
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        x.bar((s * xa, ya, z), (s * xb, yb, z), 0.28, 0.9, m["frame"], (0, 0, 1))


def armour_scrap(m, lid, grey):
    """Loose plates, no two alike: on the flanks, before the crew's sides (an old boiler's lid before the driver) and the driver's face, and hung on hooks
    over the hind wheels."""
    x, black, raw = Mould("scrap"), m["paint"], m["raw"]
    for z, a, w, h, mat, turn in ((19.2, 12, 5.2, 8.0, black, 0.05), (26.0, 1.5, 7.2, 5.2, grey, -0.05), (19.1, 164, 5.0, 9.4, grey, -0.05), (25.7, 176, 7.6, 5.4, black, 0.06)):
        laid(x, on_barrel(z, a, 1.0), w, h, mat, 0.5, 1.0, turn, _off(0.1), (2, 2), raw)
        for u in (-w / 2 + 0.85, w / 2 - 0.85):      # its stand-offs
            for v in (-h / 2 + 0.85, h / 2 - 0.85):
                q = (z + u * math.cos(turn) - v * math.sin(turn), a + math.degrees((v * math.cos(turn) + u * math.sin(turn)) / BARREL.station(z)[0]))
                x.turned(BARREL.at(*q, 0.0), BARREL.normal(*q), [(0, 0.45), (1.05, 0.45)], m["frame"], 6, (False, False))
    # The crew's right side: the lid, bolted to the roof's post by two irons.
    at = V((-10.55, 16.0, 0.75))
    x.turned(at, "-x", [(-0.35, 3.0), (-0.35, 3.35), (0.25, 3.35), (0.4, 3.2), (0.4, 2.7)], m["iron"], 28, (False, False), tones=[0.7, 0.9, 1.2, 1.2, 1.0])
    x.new().face([at + V((0.3, math.sin(a) * 3.1, math.cos(a) * 3.1)) for a in (math.tau * i / 28 for i in range(28))], m["iron"], None, 0.7, (1, 0, 0))
    dish(x, at, (0, 0, 1), [(0.3, 2.85), (0.75, 2.6), (1.1, 2.0), (1.1, 1.7), (1.35, 1.45), (1.5, 0.7)], lid, [0.8, 1.15, 1.1, 0.85, 1.1, 1.0], (0.3, 0.62), 28)
    for y in (14.4, 17.7):
        x.bar((-10.0, y, -3.4), (-10.0, y, 2.6), 0.9, 0.35, m["frame"], (1, 0, 0))
        x.bolt((-10.2, y, -2.85), "-x", raw, 0.42)
    # Its left side: a plate on two irons.
    laid(x, on_side(1, 10.25, 16.3, 1.5), 7.4, 6.2, grey, 0.5, 1.0, 0.05, 0.9, (2, 2), raw)
    for y in (14.6, 18.0):
        x.bar((10.0, y, -3.4), (10.0, y, 4.2), 0.9, 0.35, m["frame"], (1, 0, 0))
        x.bolt((10.2, y, -2.85), "+x", raw, 0.42)
    # Before the driver: a plate with a slit, on two stays off the barrel's end.
    lean = math.radians(9)
    f = Frame((-6.0, 21.2, 8.15), (0, math.sin(lean), math.cos(lean)), (0, math.cos(lean), -math.sin(lean)))
    laid(x, lambda u, v, e: f.p(u, v, e), 6.4, 5.6, black, 0.45, 1.0, 0.03, 1.1, (2, 2), raw)
    wk._visor(x, m, f.moved(v=1.2, w=0.1), 3.6, 1.0, 1.5, m["iron"], False)
    for u in (-2.2, 2.0):
        x.bar((-6.0 + u, 15.4 if u < 0 else 17.0, 8.35), f.p(u, 0.4, -0.1), 0.8, 0.35, m["frame"], (0, 0, 1))
    # Over the hind wheels.
    for s, z, y, w, h, mat, turn in ((1, -8.9, 1.3, 7.0, 5.6, black, 0.05), (1, -20.6, 1.0, 7.8, 5.0, grey, -0.05), (-1, -9.3, 1.2, 7.6, 5.2, grey, -0.05), (-1, -20.8, 1.2, 6.8, 6.0, black, 0.06)):
        laid(x, on_side(s, 14.95, y, z), w, h, mat, 0.45, 0.9, turn, _off(0.1))
        for u in (-w * 0.3, w * 0.3):
            hook(x, m, s, z + u, 14.86, y + h / 2 - 1.6)
            x.bolt((s * 15.35, y + h / 2 - 1.1, z + u), (s, 0, 0), raw, 0.42)
    return [x.done()]


def cabin(x, m, mat, door, t, brow):
    """The crew closed in: plates t thick from the barrel's shoulders and the tub's rim up to the roof, a visor before each of the three, one a side and one
    behind, the door (of the material door) over the ladder; a pipe up every corner."""
    w, raw = CAB_X, m["raw"]
    side = lambda s, points: [(s * w, y, z) for z, y in points]
    slab(x, side(1, [(-3.9, 12.1), (3.6, 12.1), (5.5, 13.1), (7.0, 15.4), (8.0, 18.2), (8.0, 19.2), (6.2, 26.4), (-3.9, 24.5)]), "+x", t, mat, 1.0, rivets=(0, 5, 7))
    slab(x, side(-1, [(-3.9, 12.3), (1.8, 12.3), (1.8, 25.5), (-3.9, 24.5)]), "-x", t, mat, 0.95, rivets=(1, 3))
    slab(x, side(-1, [(6.55, 10.6), (7.3, 12.3), (8.0, 14.6), (8.0, 19.2), (6.55, 24.7)]), "-x", t, mat)
    slab(x, side(-1, [(3.4, 9.95), (6.3, 9.95), (6.3, 12.2), (3.4, 12.2)]), "-x", t, mat)
    # The door: hinged behind, a handle ahead.
    laid(x, on_side(-1, w, 19.0, 4.2), 4.4, 13.0, door, t, 0.9)
    for y in (14.6, 23.6):
        x.turned((-w - t - 0.1, y - 0.8, 1.95), "+y", [(0, 0.4), (1.6, 0.4)], raw, 7)
        x.bar((-w - t, y, 2.0), (-w - t, y, 4.4), 0.9, 0.3, m["iron"], (1, 0, 0))
    x.pipe([(-w - t, 16.2, 5.6), (-w - t - 0.8, 16.4, 5.6), (-w - t - 0.8, 18.6, 5.6), (-w - t, 18.8, 5.6)], 0.24, raw, 6, 0.4)
    # Ahead: round the barrel's shoulders, then leaning back to the roof's edge.
    half, _, y1, n, _ = BARREL.station(8.0)
    half += 0.3
    foot = lambda px: max(12.4, WAIST + (y1 - WAIST + 0.3) * max(0.0, 1 - (abs(px) / half) ** n) ** (1 / n))
    xs = [-w, -9.9, -9.3, -8.4, -7.2, -5.6, -3.6, -1.4, 1.4, 3.6, 5.6, 7.2, 8.4, 9.3, 9.9, w]
    x.loft([[V((px, py, pz)) for py, pz in ((foot(px), 8.05), (19.25, 8.05), (19.25, 8.05 + t), (foot(px), 8.05 + t))] for px in xs], mat, side=[0.7, 1.0, 1.0, 1.2])
    lean = math.atan2(1.8, 7.2)
    out, along = V((0, math.sin(lean), math.cos(lean))), V((0, math.cos(lean), -math.sin(lean)))
    slab(x, [(-w, 19.2, 8.0), (w, 19.2, 8.0), (w, 26.4, 6.2), (-w, 26.4, 6.2)], out, t, mat, 1.05, rivets=(0, 2))
    for sx in SEATS:
        wk._visor(x, m, Frame(V((sx, 22.5, 7.18)) + out * (t - 0.35), out, along), 3.3, 1.0, brow, m["iron"])
    wk._visor(x, m, Frame((w + t - 0.35, 22.0, 1.4), "+x"), 3.4, 1.0, brow, m["iron"])
    wk._visor(x, m, Frame((-w - t + 0.35, 22.0, 4.2), "-x"), 2.2, 1.0, brow, m["iron"])
    wk._visor(x, m, Frame((-w - t + 0.35, 21.6, -1.2), "-x"), 2.4, 1.0, brow, m["iron"])
    x.box(Frame((0, 26.1, 5.25), "+y", "+z"), 2 * w, 2.3, 0.32, mat, 0.1)      # from its top back under the roof's edge
    slab(x, [(w, 21.1, -3.45), (-w, 21.1, -3.45), (-w, 24.6, -3.45), (w, 24.6, -3.45)], "-z", t, mat, rivets=(1, 3))
    wk._visor(x, m, Frame((0, 22.7, -3.45 - t + 0.35), "-z"), 5.0, 0.9, brow * 0.8, m["iron"])
    r = 0.42 + t * 0.25
    for sx in (-1, 1):
        e = sx * (w + t * 0.5)
        x.pipe([(e, 12.23 if sx < 0 else 12.3, -3.7 - t * 0.3), (e, 24.5, -3.7 - t * 0.3)], r, m["frame"], 8)      # a little below the plate's foot
        x.pipe([(e, 14.8 if sx < 0 else 16.8, 8.0 + t * 0.4), (e, 19.3, 8.0 + t * 0.4), (e, 26.5, 6.15 + t * 0.4)], r, m["frame"], 8, 0.8, 1)


def arms(x, m, to):
    """What the plate before the steam engine hangs on, out to it at to: an arm over the engine from the girder, one from the end of each bracket under it."""
    x.bar((-5.8, -0.85, BRACKETS[0]), (to, -0.85, BRACKETS[0]), 0.6, 0.6, m["frame"])
    for z, e in zip(BRACKETS, (-0.4, -1.1)):
        x.bar((-11.6, -5.05, z), (to, -3.0, z + e), 0.6, 0.5, m["frame"])


def armour_plates(m, lid, grey):
    """Fitted plates: the crew closed in, a second skin on the barrel's flanks, cheeks on the boards over the front wheels, skirts over the hind ones, a
    plate before the feed tank and one before the steam engine. The door over the ladder is off another machine."""
    x, black, raw = Mould("plates"), m["paint"], m["raw"]
    cabin(x, m, black, lid, 0.5, 1.7)
    for z, a, w, h in ((18.95, 11, 4.9, 8.4), (25.95, 2, 7.7, 5.4), (18.95, 163, 4.9, 10.4), (25.95, 178, 7.7, 5.4)):
        laid(x, on_barrel(z, a, 0.4), w, h, black, 0.6, 1.1, 0.0, _off(0.05), (2, max(3, round(h / 2))))
    for s in (-1, 1):
        laid(x, on_side(s, 13.3, 6.9, 22.0, 0.14), 13.2, 4.8, black, 0.5, 1.5, 0.0, 1.0, (7, 2))
        for i, (z, w) in enumerate(((-10.35, 10.7), (-21.4, 11.0))):
            laid(x, on_side(s, 14.9, 0.5, z), w, 8.6, grey if (i == 0) == (s > 0) else black, 0.5, 2.2, 0.0, _off(0.06), (5, 2))
        for z in (-6.6, -15.0, -16.7, -25.4):
            x.bar((s * 13.4, 4.9, z), (s * 15.0, 4.2, z), 1.0, 0.45, m["frame"], (0, 1, 0))
            x.bolt((s * 15.4, 3.6, z), (s, 0, 0), raw, 0.45)
    laid(x, on_side(1, 13.05, 1.0, 11.25), 5.4, 9.0, black, 0.5, 1.2, 0.0, 1.1, (2, 4))
    laid(x, on_side(-1, 14.3, -0.7, 9.6), 6.4, 7.0, grey, 0.5, 1.6, 0.0, 1.0, (2, 3), raw)
    with apart(24):
        arms(x, m, -14.35)
    return [x.done()]


def armour_heavy(m, lid, grey):
    """Closed round: the crew's place in plate twice as thick under a roof of plate, a second ring round the barrel's nose, open before the pale door,
    casings on the flanks and over the pipe, sponsons on the front boards, walls along the bed and skirts below them; a plough under the bumper."""
    x, black, iron, dark = Mould("heavy"), m["paint"], m["iron"], m["frame"]
    cabin(x, m, black, lid, 1.0, 2.5)
    # The roof, on the sheets and the tarp, a hatch in it.
    lift = lambda z: 24.6 + 2.1 * (z + 6.0) / 10.9 + 1.35
    top = lambda u, v, e: V((0.5 + u, lift(-0.2 + v) + e, -0.2 + v))
    edge = [(0.0, -7.0), (10.6, -7.0), (12.0, -6.4), (12.6, -5.0), (12.6, 5.0), (12.0, 6.4), (10.6, 7.0), (0.0, 7.0), (-10.6, 7.0), (-12.0, 6.4), (-12.6, 5.0), (-12.6, -5.0), (-12.0, -6.4), (-10.6, -7.0)]
    brim = lambda k, e: [top(u * k, v * (1 - (1 - k) * 1.8), e) for u, v in edge]
    x.loft([brim(0.955, -2.0), brim(1.0, -2.0), brim(1.0, 0.45), brim(0.985, 0.8), brim(0.955, 0.95)], black, (False, True), tones=[0.7, 1.15, 1.2, 1.3, 1.05])
    x.loft([brim(0.955, -2.0), brim(0.955, -0.2)], black, (False, True), shade=0.6)
    for u, v in [(u, v) for u in (-10.4, -5.2, 0.0, 5.2, 10.4) for v in (-5.6, 5.6)] + [(-11.0, 0.0), (11.0, 0.0)]:
        x.bolt(top(u, v, 0.9), "+y", dark, 0.5, 0.42)
    c = top(-5.6, 0.4, 0.8)
    x.turned(c, (0, 1, -0.19), [(0, 2.7), (0.4, 2.7), (0.45, 2.45), (0.75, 2.45), (1.0, 2.1), (1.1, 1.2)], iron, 16, (False, True), tones=[0.8, 1.15, 0.9, 1.1, 1.2, 1.1])
    for u in (-0.9, 0.9):
        x.bar(c + V((u, 0.5, -2.9)), c + V((u, 1.3, -0.4)), 0.6, 0.45, m["frame"])
    # The second ring round the nose, outside the hood; its lower ends come down to the bumper.
    rings = []
    for a in range(-20, 201, 10):
        k = 1 - (abs(a - 90) / 110) ** 2.6
        front, inner = 34.8 + 1.7 * k, 1.05 if 12 < a < 168 else 0.35
        p = lambda z, e: V(BARREL.at(min(z, RIM), a)) + V(BARREL.normal(RIM, a)) * e + V((0, 0, max(0.0, z - RIM)))
        rings.append([p(25.6, inner + 0.1), p(25.6, 2.0), p(26.1, 2.3), p(30.2, 2.4), p(front - 0.6, 2.5), p(front, 2.1), p(front, 1.35), p(front - 0.6, inner + 0.05), p(30.2, inner + 0.05)])
    x.loft(rings, black, side=[0.8, 1.2, 1.05, 1.05, 1.25, 1.35, 1.2, 0.6, 0.5], caps_tone=(1.2, 1.2))
    for a in range(-15, 196, 10):
        for z in (26.7, 27.7):
            x.rivet(BARREL.at(z, a, 2.32), BARREL.normal(z, a), black, tone=1.3)
    for a in (55, 125):                             # its lifting eyes
        q, n = V(BARREL.at(29.5, a, 2.3)), BARREL.normal(29.5, a)
        ringed(x, q + n * 0.7, (0, 0, 1), 0.8, 0.26, dark, 6, 10)
    for s in (-1, 1):
        slab(x, [(s * 11.35, 5.6, 29.7), (s * 11.35, 5.6, 34.7), (s * 11.35, -1.2, 34.7), (s * 11.35, -2.9, 33.4), (s * 11.35, -2.9, 29.7)], (s, 0, 0), 0.9, black, rivets=(1, 4))
    # The flanks: casings on bolts.
    for z, a, w, h in ((20.8, 11, 8.9, 7.6), (20.8, 146, 8.9, 16.8), (11.6, 42, 5.0, 8.0)):
        laid(x, on_barrel(z, a, 1.0), w, h, black, 1.0, 1.5, 0.0, _off(0.05), (4 if w > 6 else 2, max(3, round(h / 2.4))), dark)
    # The pipe's guard, in two shells.
    for y0, y1 in ((3.4, 7.5), (8.1, 12.4)):
        arc = [math.radians(q) for q in range(72, 289, 18)]
        ring = lambda y, r: [V((PIPE_X + math.cos(q) * r, y, CHEST[1] + math.sin(q) * r)) for q in arc]
        x.loft([ring(y, 2.45) + ring(y, r)[::-1] for y, r in ((y0, 2.95), (y1 - 0.3, 2.95), (y1, 2.7))], black, tones=[0.9, 1.1, 1.25])
        x.loft([ring(y1 - 0.9, 1.3) + ring(y1 - 0.9, 2.6)[::-1], ring(y1 - 0.4, 1.3) + ring(y1 - 0.4, 2.6)[::-1]], iron, tones=[0.8, 1.0])
        for q in range(108, 253, 36):
            for y in (y0 + 0.8, y1 - 0.8):
                d = V((math.cos(math.radians(q)), 0, math.sin(math.radians(q))))
                x.rivet(V((PIPE_X, y, CHEST[1])) + d * 2.95, d, black, tone=1.3)
    laid(x, on_side(-1, 14.4, -1.0, 9.7), 7.0, 8.0, black, 0.9, 1.6, 0.0, 1.0, (3, 3), dark)
    with apart(24):
        arms(x, m, -14.45)
    laid(x, on_side(1, 13.1, 0.8, 11.25), 5.6, 10.6, black, 0.9, 1.4, 0.0, 1.1, (2, 4), dark)
    for s in (-1, 1):
        # The sponson on the front board, closed at its ends.
        laid(x, on_side(s, 14.0, 7.5, 22.0, 0.24), 14.2, 6.6, black, 0.9, 1.4, 0.0, 1.0, (4, 2), dark)
        for z, way in ((15.4, -1), (28.6, 1)):
            slab(x, [(s * 10.6, 5.2, z), (s * 14.5, 4.6, z), (s * 13.3, 10.2, z), (s * 11.4, 10.2, z)], (0, 0, way), 0.6, black)
        # The bed's wall, on the board's lip, and the skirts hung under it.
        laid(x, on_side(s, 14.0, 7.3, -17.7), 25.0, 5.8, black, 0.9, 1.3, 0.0, 1.0, (7, 2), dark)
        for z in (-6.8, -17.7, -28.6):
            x.bar((s * 13.4, 4.9, z), (s * 14.4, 5.6, z), 1.4, 0.8, m["frame"], (0, 1, 0))
        for i in range(4):
            z = -8.3 - 6.25 * i
            laid(x, on_side(s, 14.95, -0.6, z), 5.95, 9.6, grey if i % 2 else black, 0.6, 1.3, 0.0, _off(0.07), (2, 2), dark)
            for u in (-1.7, 1.7):
                x.turned((s * 15.3, 4.35, z + u - 0.7), "+z", [(0, 0.45), (1.4, 0.45)], m["frame"], 7)
    # The barrel's rear end, either side of the fire door.
    for s in (-1, 1):
        slab(x, [(s * 5.6, 5.3, -4.25), (s * 9.5, 5.3, -4.25), (s * 9.5, 11.0, -4.25), (s * 7.6, 15.0, -4.25), (s * 5.6, 15.6, -4.25)], "-z", 0.7, black, rivets=(1,))
    # The plough.
    shape = ((-2.75, 34.2), (-4.4, 33.2), (-5.9, 31.6), (-6.2, 31.9), (-4.7, 33.7), (-2.9, 35.0))
    x.loft([[V((px, y, z - dz)) for y, z in shape] for px, dz in ((-10.6, 1.6), (-8.0, 0.5), (0.0, 0.0), (8.0, 0.5), (10.6, 1.6))], black, side=[0.7, 0.7, 1.25, 1.1, 1.1, 1.0])
    for px in (-6.5, 6.5):
        x.bar((px, -2.6, 33.4), (px, -5.0, 32.4), 1.0, 0.8, m["frame"], (1, 0, 0))
    return [x.done()]


def tyre(m, x, z):
    """A stock tyre at rest, for the picture alone."""
    t = Mould(f"tyre{x}{z}")
    t.turned((x, WHEEL_Y, z), "+x", [(-1.85, 3.2), (-1.85, 4.7), (-1.3, 5.15), (1.3, 5.15), (1.85, 4.7), (1.85, 3.2)], m["hole"], 32)
    return t.done()


def main():
    out = lambda n: f"{OUT_DIR}/meshes/madbeep_furnace_{n}.mesh"
    crank(out("crank"))
    reset()
    reseed(7)
    T = wk.T
    m = materials("soot")
    # Blackened iron, warm and matt: the game's daylight lifts dark plate a lot, the kit's shinier irons as far as the hood's grey.
    iron = lambda name, k, size=15: T(name, "steel.png", size, own=True, rough=0.9, tint=(k, 0.95 * k, 0.9 * k))
    m["paint"] = T("Boiler", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.95, tint=(0.155, 0.144, 0.134))
    m["iron"], m["frame"], m["deck"], m["raw"] = iron("Cast", 0.42), iron("Girder", 0.49, 18), iron("Plate", 0.52, 21), iron("Worn", 0.68, 9)
    # The game's noon turns weathered wood pale: browner and darker than the kit's.
    m["wood"] = T("Timber", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.50, 0.465, 0.42))
    # The soft goods greyer than the kit's, which turn golden and pink in full sun.
    m["rope"] = T("Hemp", "rope.png", 3, own=True, rough=0.95, tint=(0.40, 0.425, 0.48))
    m["leather"] = m["hide"] = T("OldHide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.36, 0.355, 0.40))
    m["canvas"] = T("Sail", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.42, 0.46, 0.50))
    # The water's gauge: no shinier than another vehicle's glass, whose texture it shares.
    m["gauge"] = T("Gauge", "steel.png", 40, own=True, rough=0.7, bump=False, tint=(0.36, 0.40, 0.41))
    # The door's paint: the kit's cream, gone dull with oil and soot (ochre on a round lid is taken for brass).
    lid = T("Lid", "Scratch_C_13.dds", 30, "Scratch_C_13_n.dds", rough=0.95, tint=(0.52, 0.462, 0.402))
    # The guards': the kit's worn grey, darker and with less green in it, which the sun brings out on faces as large as these; the hood's a step
    # above the barrel.
    grey = T("Grey", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.95, tint=(0.285, 0.268, 0.256))
    hood = T("Hood", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.95, tint=(0.215, 0.20, 0.187))
    tank = T("Tank", "Scratch_C_13.dds", 17, "Scratch_C_13_n.dds", rough=0.95, tint=(0.30, 0.272, 0.248))
    sheet = T("Sheet", "Scratch_C_13.dds", 19, "Scratch_C_13_n.dds", rough=0.95, tint=(0.32, 0.302, 0.288))
    coal = T("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197))
    body = barrel(m) + end(m, lid, hood) + funnel(m) + chest(m)
    with apart(20, 34):
        body += engine_room(m)
    body += tub(m, sheet) + stand(m, grey) + roof(m, sheet, m["canvas"])
    body += coal_box(m, coal) + feed(m, tank) + bearing(m) + frame(m) + bed(m, m["wood"], grey) + front(m) + guards(m, grey)
    with apart(44):
        body += tail(m, tank, coal)
    used = finish("body", body, out("body"), PREFIX, GROUND, 6.0)
    used += finish("flywheel", flywheel_(m), out("flywheel"), PREFIX, GROUND, 6.0)
    used += finish("racks", racks(m, grey, tank, coal), out("racks"), PREFIX, GROUND, 6.0)
    used += finish("benches", benches(m, grey), out("benches"), PREFIX, GROUND, 6.0)
    used += finish("guns", gun_deck(m, grey), out("guns"), PREFIX, GROUND, 6.0)
    for stage, made in (("scrap", armour_scrap), ("plates", armour_plates), ("heavy", armour_heavy)):
        used += finish(f"armour_{stage}", made(m, lid, grey), out(f"armour_{stage}"), PREFIX, GROUND, 6.0)
    write_tiled_materials(f"{OUT_DIR}/materials/madbeep_furnace_diesel.material", PREFIX, used, OUT_DIR)
    if PICTURE:
        engine = steamkit.engine({**m, **dict.fromkeys(("accent", "flange", "frame", "raw", "stave"), m["iron"])}, ENGINE, SIZE)
        picture([bpy.data.objects["body"], bpy.data.objects["flywheel"], *engine], PICTURE, [tyre(m, s * 10.6, z) for s in (-1, 1) for z in (FRONT, *REAR)],
                beneath=[suspension_frame([(z, 8.7, WHEEL_Y) for z in (FRONT, *REAR)])])


main()
