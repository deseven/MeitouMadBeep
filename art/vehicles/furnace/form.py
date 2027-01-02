"""The Furnace's measures, its barrel's outline, and the shapes the kit lacks."""
import math
from contextlib import contextmanager

from mathutils import Vector, geometry, noise

from common import formkit as fk
from kits.dieselkit import RNG, _axes, _dir, _off, reseed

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
