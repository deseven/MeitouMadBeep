"""What the Well lives on: the coal's bunker with its screw, the water."""
import math

from kits import rigkit as wk
from kits.rigkit import RNG, Frame, Mould, rrect
from vehicles.well.form import AHEAD, BIN, FEED, KEEL, LEFT, LOG, LOG_R, LOG_X, R, RIM, SEAT, UP, V, WATER, WATER_HALF, WATER_R, circle, clip, fitted, m, onto, run, strap


def lump(x, at, r):
    """A lump of coal, its foot buried."""
    ex, ey, w = wk._axes(V((RNG.uniform(-0.5, 0.5), 1, RNG.uniform(-0.5, 0.5))))
    turn = RNG.uniform(0, 6)
    ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / 5) + ey * math.sin(turn + math.tau * i / 5)) * r * g * RNG.uniform(0.75, 1.2) for i in range(5)]
    x.loft([ring(-0.3, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], m["coal"], (False, True), shade=RNG.uniform(0.8, 1.75), caps_tone=(0.6, 1.25), wrap=False)


def coal(x, put, nx, nz, lumps, big):
    """Coal over a square of (u, v), 0 to 1 each, as high as put(u, v): a broken surface with lumps on it."""
    jolt = lambda: V((RNG.uniform(-1, 1), RNG.uniform(-0.6, 0.6), RNG.uniform(-1, 1))) * 0.14
    at = [[put(i / nx, j / nz) + jolt() * (0 < i < nx and 0 < j < nz) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = at[i][j], at[i][j + 1], at[i + 1][j + 1], at[i + 1][j]
            for tri in ((a, b, c), (a, c, d)) if RNG.random() < 0.5 else ((a, b, d), (b, c, d)):
                x.new().face(tri, m["coal"], None, RNG.uniform(0.45, 1.15), UP)
    for i in range(lumps):
        lump(x, put(0.1 + 0.8 * ((i * 0.382 + RNG.uniform(0, 0.15)) % 1), 0.07 + 0.86 * (i + RNG.uniform(0.2, 0.8)) / lumps), RNG.uniform(*big))


def bunker():
    """The bunker on the right of the engine: a bin of sheet whose floor slopes down to the gutter in which the screw lies, heaped with coal under a grating that
    keeps it there in flight, hinged on the side of the lying pipe. Two irons bent round it from below stand on the lower pipe, two hang it from the lying one.
    Behind it the gutter is open as far as the fire's neck."""
    x, sheet_, r = Mould("bunker"), m["other"], 0.68
    (x0, x1), (z0, z1) = BIN
    slope = math.radians(32)
    arc = [V((FEED.x + r * math.cos(a), FEED.y - r * math.sin(a), 0)) for a in ((math.pi / 2 + slope) * i / 5 for i in range(6))]
    low = arc[-1].y + (arc[-1].x - x1) * math.tan(slope)                      # where the floor meets the outer side
    shape = [V((x0, RIM, 0))] + arc + [V((x1, low, 0)), V((x1, RIM, 0))]
    at = lambda z: [p + AHEAD * z for p in shape]
    x.loft([at(z0), at(z0 + 0.5), at((z0 + z1) / 2), at(z1 - 0.5), at(z1)], sheet_, skip=(len(shape) - 1,), points=[1.05, 0.8, 0.7, 0.7, 0.7, 0.7, 0.75, 1.0, 1.1], tones=[1.05, 0.95, 1.0, 0.95, 1.05])
    # its inner sides, as far as one sees them, and the grating's frame on its edge
    inner = lambda y: [V((a, y, b)) for a, b in ((x0 - 0.1, z0 + 0.1), (x0 - 0.1, z1 - 0.1), (x1 + 0.1, z1 - 0.1), (x1 + 0.1, z0 + 0.1))]
    for (a, b), (c, d) in zip(zip(inner(RIM), inner(RIM)[1:] + inner(RIM)[:1]), zip(inner(RIM - 0.6), inner(RIM - 0.6)[1:] + inner(RIM - 0.6)[:1])):
        x.new().face([a, b, d, c], sheet_, None, [0.8, 0.8, 0.4, 0.4], V(((x0 + x1) / 2, RIM, (z0 + z1) / 2)) - (a + b) / 2)
    y, w = RIM + 0.08, 0.3
    for z in (z0 + w / 2, z1 - w / 2):
        x.bar((x0 - 0.03, y, z), (x1 - 0.06, y, z), w, 0.16, m["iron"], tones=[1.15, 1.15])
    for a in (x0 - w / 2 - 0.03, x1 + w / 2 - 0.06):
        x.bar((a, y - 0.01, z0 + w), (a, y - 0.01, z1 - w), w, 0.16, m["iron"], (0, 1, 0), (False, False), tones=[1.15, 1.15])
    bow = lambda t: RIM + 0.14 + 0.72 * math.sin(math.pi * t) ** 0.7
    n = 6
    for i in range(n):
        z = z0 + (z1 - z0) * (i + 0.5) / n
        run(x, [V((x0 - 0.2 + (x1 + 0.1 - x0 + 0.2) * t, bow(t), z)) for t in (0, 0.14, 0.36, 0.64, 0.86, 1)], 0.1, 5, mat=m["raw"], tones=[1.0, 1.1, 1.25, 1.25, 1.1, 1.0])
    for t in (0.27, 0.73):
        run(x, [V((x0 - 0.2 + (x1 + 0.1 - x0 + 0.2) * t, bow(t) + 0.15, z)) for z in (z0 + 0.3, z1 - 0.3)], 0.09, 5, (True, True), m["raw"], [1.15, 1.15])
    for z in (z0 + 0.9, z1 - 0.9):                                            # its two hinges
        x.turned((x0 + 0.06, y + 0.02, z), AHEAD, [(-0.3, 0.14), (0.3, 0.14)], m["raw"], 6, tones=[1.1, 1.1])
    z = (z0 + z1) / 2                                                         # its hasp, a pin through it
    strap(x, [(x1 + 0.1, y + 0.13, z), (x1 - 0.16, y + 0.13, z), (x1 - 0.16, y - 0.75, z)], 0.5, 0.1, AHEAD, m["raw"], 1.1)
    x.turned((x1 - 0.2, y - 0.5, z), -LEFT, [(0, 0.1), (0.3, 0.1)], m["iron"], 6, (False, True), tones=[1.0, 1.3])
    # what carries it
    for z in (z0 + 1.0, z1 - 1.5):
        clip(x, (-LOG_X, LOG, z), AHEAD, LOG_R)
        foot_ = arc[-1].y + (arc[-1].x + LOG_X) * math.tan(slope)
        strap(x, [(-LOG_X, LOG + LOG_R, z), (-LOG_X, foot_ - 0.1, z), (x1 - 0.09, low - 0.05, z), (x1 - 0.09, RIM - 0.25, z)], 0.62, 0.16, AHEAD, tone=1.1)
        for p in ((x1 - 0.16, RIM - 0.5, z), (x1 - 0.16, low + 0.35, z)):
            x.rivet(p, -LEFT, m["raw"], 0.17, 1.2)
    for z in (z0 + 1.75, z1 - 1.5):
        strap(x, [(-R - 0.05, KEEL + 0.5, z), (-R - 0.05, KEEL - 0.45, z), (x0 + 0.09, KEEL - 1.1, z), (x0 + 0.09, RIM - 0.9, z)], 0.6, 0.15, AHEAD, tone=1.1)
        x.bolt((x0 + 0.15, RIM - 0.6, z), LEFT, m["raw"], 0.2)
        x.bolt((-R - 0.1, KEEL + 0.15, z), -LEFT, m["raw"], 0.2)
    # the coal: heaped in the middle, as high as its grating lets it
    put = lambda u, v: V((x0 - 0.12 + (x1 - x0 + 0.24) * u, RIM - 0.25 + 0.72 * (math.sin(math.pi * u) * math.sin(math.pi * v)) ** 0.55, z0 + 0.12 + (z1 - z0 - 0.24) * v))
    coal(x, put, 6, 8, 20, (0.24, 0.42))
    # the gutter behind it, and what lies in it between the thread's turns
    ring = lambda q, z: [V((FEED.x + q * math.cos(a), FEED.y - q * math.sin(a), z)) for a in (math.pi * i / 6 for i in range(7))]
    x.loft([ring(r, z) + ring(r - 0.1, z)[::-1] for z in (z0, -0.7, -2.3)], sheet_, (False, False), points=[1.25] + [0.85] * 5 + [1.25, 1.2] + [0.6] * 5 + [1.2], tones=[0.8, 1.0, 0.9])
    coal(x, lambda u, v: V((FEED.x + 0.55 - 1.1 * u, FEED.y - 0.17, z0 - 3.4 * v)), 2, 8, 0, (0, 0))
    x.turned((FEED.x, FEED.y, z0), -AHEAD, [(-0.02, r + 0.25), (0.1, r + 0.25), (0.12, r - 0.1)], m["iron"], 12, (False, False), tones=[0.8, 1.2, 0.8])      # a ring round its way out
    x.turned((FEED.x, FEED.y, z1 - 0.05), AHEAD, [(0, 0.5), (0.13, 0.5), (0.16, 0.24), (0.5, 0.24)], m["iron"], 9, (False, False), tones=[0.8, 1.2, 0.9, 1.0])
    return [x.done()]


def screw():
    """The screw that pushes the coal to the fire, drawn from FEED back, as far as one sees it. Its thread runs back as it turns with its top to the left."""
    x, pitch, n, r0, r1 = Mould("screw"), 1.05, 10, 0.12, 0.5
    x.turned((0, 0, 0.2), -AHEAD, [(0, r0), (4.0, r0)], m["raw"], 7, (False, False), tones=[1.1, 1.1])
    at = lambda i, r, e: V((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), 0.15 - pitch * i / n + e))
    x.new()
    for i in range(round(3.9 / pitch * n)):
        for e, way in ((0.035, 1), (-0.035, -1)):
            x.face([at(i, r0, e), at(i, r1, e), at(i + 1, r1, e), at(i + 1, r0, e)], m["raw"], None, [0.8, 1.2, 1.2, 0.8], AHEAD * way)
        x.face([at(i, r1, -0.035), at(i, r1, 0.035), at(i + 1, r1, 0.035), at(i + 1, r1, -0.035)], m["raw"], None, 1.45, at(i + 0.5, 1, 0) - at(i + 0.5, 0, 0))
    return [x.done()]


def water():
    """The water's tank, a drum across under the seat, which stands on its two hoops: both lower pipes end in its back and hold it, and the right one has its water. On
    its left a wide mouth under a hinged lid and, in the middle of its end, a gauge glass."""
    x, c, r, sides, raw = Mould("water"), WATER, WATER_R, 18, m["raw"]
    half = WATER_HALF
    at = (-half + 0.5, -1.6, 1.6, half - 0.5)
    ring = lambda t: [c + V((t, r * math.cos(math.tau * i / sides), r * math.sin(math.tau * i / sides))) for i in range(sides)]
    places = lambda u, v: (0.1 + (at[int(v)] + (at[min(3, int(v) + 1)] - at[int(v)]) * (v - int(v)) + half) / 18, 0.92 - min(u % sides, sides - u % sides) / sides * math.tau * r / 18)
    wk._Round([ring(t) for t in at], places, [1.0] * 4).wall(x, m["paint"], [("u", 0.6, 0.15, [max(0.0, 0.9 - abs(j - 3) * 0.25) for j in range(sides)]), ("u", 2.2, 0.1, [max(0.0, 0.8 - abs(j - 14) * 0.2) for j in range(sides)])])
    for k in (-1, 1):
        # its flat end, on the clean part of the paint's picture, and the hoop where it begins
        end = [(half - 0.5, r), (half - 0.12, r * 0.95), (half, r * 0.85)]
        x.turned(c, LEFT * k, end, m["paint"], sides, (False, False), tones=[0.8, 0.9, 0.85], place=(0.3, 0.25))
        x.new()
        x.shift = (-0.4 * k, 0.05)
        x.face(circle(c + LEFT * k * half, LEFT * k, r * 0.85, sides)(0), m["paint"], None, 0.85, LEFT * k)
        wk._hoop(x, m, c, LEFT, k * (half - 0.66), r, sides, m["frame"], 0.16, 0.1)
        # the seat's pipes on the hoops, before the lever that lifts
        wk._hoop(x, m, c, LEFT, k * 2.3, r, sides, m["frame"], 0.32, 0.12)
        q = V((k * 2.3, SEAT.y + 3.2, c.z + 0.65))
        x.bar((q.x, c.y + r - 0.06, q.z), (q.x, q.y - 0.3, q.z), 0.62, 0.3, m["frame"], tones=[1.1, 1.1])
        clip(x, q, AHEAD, 0.36, 0.34)
        # the lower pipes' ends
        d = dict(c=c, r=r, axis=LEFT)
        end = circle((k * LOG_X, LOG, 0), AHEAD, LOG_R, 9)
        x.loft([[V((p.x, p.y, 15.0)) for p in end(0)], [onto(p, AHEAD, -0.04, **d) for p in end(0)]], m["burnt"], (False, False), tones=[0.7, 0.6])
        fitted(x, end, AHEAD, 0.32, 2, **d)
    # the mouth, its lid with a hinge behind and a bow
    o = V((0, 0.86, 0.51)).normalized()
    f = Frame(c + LEFT * 3.85 + o * r * 0.9, o, (0, -0.51, 0.86))
    lid = lambda e, g: [f.p(u, v, e) for u, v in rrect(1.2 + 2 * g, 1.6 + 2 * g, 0.55 + g, 3)]
    x.loft([lid(-0.3, 0), lid(0.5, 0), lid(0.5, 0.13), lid(0.61, 0.13)], m["lead"], (False, True), tones=[0.7, 1.0, 1.15, 1.2])
    x.loft([lid(0.62, 0.1), lid(0.64, 0.17), lid(0.75, 0.17), lid(0.85, -0.05), lid(0.89, -0.3)], raw, (False, True), tones=[0.7, 1.15, 1.4, 1.3, 1.2], caps_tone=(1, 1.25))
    x.turned(f.p(-0.35, -0.98, 0.7), f.across, [(0, 0.14), (0.6, 0.14)], m["iron"], 6)
    x.pipe([f.p(-0.42, 0.1, 0.83), f.p(-0.34, 0.1, 1.2), f.p(0.34, 0.1, 1.2), f.p(0.42, 0.1, 0.83)], 0.1, m["iron"], 5, 0.25, 2, (False, False))
    # the gauge glass
    g, low, mid, high = Frame(c + LEFT * half, LEFT), -1.1, 0.35, 1.25
    for v in (low, high):
        x.turned(g.p(0, v, -0.3), g.out, [(0, 0.24), (0.42, 0.24), (0.44, 0.15), (0.5, 0.2), (0.82, 0.2), (0.86, 0.12)], m["accent"], 7, (False, True), tones=[0.8, 1.2, 0.8, 1.1, 1.3, 1.2])
    for a, b, tone in ((low, mid, (0.62, 0.78, 0.9)), (mid, high, 1.7)):
        x.turned(g.p(0, a, 0.37), UP, [(0, 0.11), (b - a, 0.11)], m["glass"], 6, (False, False), tones=[tone, tone])
    return [x.done()]
