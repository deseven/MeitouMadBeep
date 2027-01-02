"""What the Dogfish's raised decks carry, for its bays aft and fore (src/MadBeep/Vehicles/Dogfish.cs, which has the riders' and the guns' places too): the crew
cabin, the cargo and three gunners' stands aft, two stands or two benches on either, all in the yard's plates, planks and old paint; and the shields the armour's
plates bring to the gunners. Each function gives the parts of one mesh, in the vehicle's space; what fits either deck as it stands on the foredeck.
"""
import math

from kits.bargekit import *  # noqa: F403
from vehicles.dogfish.yard import *  # noqa: F403

UP = V((0, 1, 0))
# What the weather has made of canvas (a share of its colour).
TAN = (0.575, 0.592, 0.578)
# The gunners' stands: a gun's foot over its stand's floor (Bays.Gunner), how far the stand's middle lies before the gun (its gunner sits there), its
# radius, the height of its rail over the floor: under the lowest a gun swings. The low floor (a step over the deck) and the bandstand's, 5 higher.
GUN, BEFORE, STAND_R, STAND_RAIL = 8.3, 1.2, 8.2, 6.4
LOW, HIGH = RAISED + 2.1, RAISED + 7.1
# The guns [(x, z), the way each faces (degrees from ahead to port), its floor].
AFT_GUNS = (((-11.0, -59.5), -90.0, LOW), ((11.0, -59.5), 90.0, LOW), ((0.0, -89.5), 180.0, LOW))
FORE_GUNS = (((0.0, 66.0), 0.0, HIGH), ((0.0, 89.0), 0.0, LOW))
# The crew cabin: half its width, its rear and its front wall, the top of its side walls, its roof's crown; the riders' rows, their places across; the slits.
CABIN_X, CABIN_Z, CABIN_EAVES, CABIN_CROWN = 13.4, (-90.85, -42.4), 29.3, 31.7
CABIN_ROWS, CABIN_SEAT, CABIN_SLIT = (-50.6, -59.9, -69.2, -78.5, -87.8), 7.0, (26.6, 28.4)
# The hold the cargo stands in (x from, to, z from, to). The benches' platform (half its width, z from, to), its floor, the rows.
HOLD = (-12.7, 12.7, -91.0, -45.0)
BENCH_X, BENCH_Z, BENCH_FLOOR, BENCH_ROWS = 11.4, (56.6, 83.4), RAISED + 0.9, (62.5, 72.5)


def way(yaw):
    """Ahead and to the left for one who faces yaw."""
    a = math.radians(yaw)
    return V((math.sin(a), 0, math.cos(a))), V((math.cos(a), 0, -math.sin(a)))


# --- the gunners' stands ----------------------------------------------------------------------------------------------------------------------

def stand(name, m, at, yaw, floor, step=8.0):
    """A gunner's place: a round plated drum on the deck, its floor of planks, the gun's pedestal with the stool before it, a pipe rail with a wind cloth, open
    behind where one steps up."""
    x, paint, trim, iron = Mould(name), m["house"], m["trim"], m["iron"]
    d, s = way(yaw)
    foot, r, h = V((at[0], floor, at[1])), STAND_R, floor - RAISED
    c = foot + d * BEFORE
    on = lambda t, q, y=0.0: c + (d * math.cos(t) + s * math.sin(t)) * q + UP * y
    x.turned(c - UP * h, "+y", [(-0.2, r + 0.5), (0.4, r + 0.5), (0.5, r), (h - 1.15, r), (h - 1.05, r + 0.42), (h - 0.3, r + 0.5), (h + 0.12, r + 0.3), (h + 0.12, r - 0.4),
                                 (h - 0.4, r - 0.45)], paint, 24, (False, False), mats=[trim, trim, None, trim, trim, trim, trim, trim],
             tones=[0.8, 1.05, 0.9, 1.0, 1.0, 1.2, 1.35, 1.25, 0.8])
    x.new().face([on(math.tau * i / 24, r - 0.3, -0.14) for i in range(24)], m["hole"], None, 0.5, (0, 1, 0))
    gap = 0.46                                                  # half the opening behind, radians
    if h > 4:                                                   # the bandstand's wall: straps over its seams, the ready lockers' doors
        for k in range(10):
            t = math.pi * (k + 0.5) / 5
            if abs(t - math.pi) > gap:
                x.bar(on(t, r + 0.1, 0.4 - h), on(t, r + 0.1, -1.1), 1.3, 0.5, trim, on(t, 1) - c, tones=[1.0, 1.15])
                for y in (1.3, 3.2, 5.1):
                    x.rivet(on(t, r + 0.34, y - h), on(t, 1) - c, trim, 0.3, 1.35)
    # The pedestal: a bolted foot, three knees behind, a turned collar for the gun's own foot.
    x.turned(foot - UP * 0.05, "+y", [(0, 2.5), (0.5, 2.5), (0.6, 1.75), (1.5, 1.15), (GUN - 1.35, 1.0), (GUN - 1.25, 1.4), (GUN - 0.2, 1.45), (GUN + 0.05, 1.25)], trim, 12, (False, True),
             tones=[0.8, 1.15, 0.95, 1.0, 1.05, 1.2, 1.3, 1.3])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.bolt(foot + (d * math.cos(a) + s * math.sin(a)) * 2.1 + UP * 0.45, "+y", iron, 0.36)
    for a in (2.1, math.pi, -2.1):
        o = d * math.cos(a) + s * math.sin(a)
        e = o.cross(UP) * 0.22
        x.loft([[foot + o * u + UP * v + e * w for u, v in ((0.8, 0.5), (2.3, 0.5), (2.3, 0.9), (0.9, 4.2))] for w in (-1, 1)], trim, side=[1, 1.1, 1.25, 1.0])
    # The stool on its arm.
    x.bar(foot + d * 0.8 + UP * 3.1, foot + d * 4.4 + UP * 3.75, 0.7, 1.0, iron, tones=[1.0, 1.15])
    pan = Frame(foot + d * 3.75 + UP * 3.95, "+y", d)
    x.rect(pan, 4.2, 3.5, [(-0.1, -0.7), (0.1, 0), (0.4, 0), (0.42, -0.2)], iron, 1.1, 2, (True, False), tones=[0.7, 1.0, 1.25, 1.1])
    x.rect(pan, 3.7, 3.0, [(0.3, 0), (0.7, 0), (0.86, -0.35)], m["leather"], 1.0, 2, tones=[0.7, 1.05, 1.1], caps_tone=(1, 1.05))
    # The rail, its cloth laced on all round but behind.
    q, n = r - 0.05, 20
    line = [math.pi * 2 * i / n - math.pi for i in range(n + 1)]
    line = [t * (math.pi - gap) / math.pi for t in line]
    x.pipe([on(line[0], q, 0.1)] + [on(t, q, STAND_RAIL) for t in line] + [on(line[-1], q, 0.1)], 0.4, trim, 6, 1.0, 1, tones=[1.15, 1.15])
    for t in (-2.0, -1.2, -0.4, 0.4, 1.2, 2.0):
        x.turned(on(t, q, -0.1), "+y", [(0, 0.8), (0.4, 0.8), (0.5, 0.33), (STAND_RAIL, 0.33)], trim, 6, (False, False), tones=[0.9, 1.3, 1.0, 1.15])
    cloth(x, m, [on(t, q) for t in line[2:-2]], [on(t, 1) - c for t in line[2:-2]], 0.9, STAND_RAIL + 0.3)
    # What lies ready: a box of bolts and a sheaf of them standing in a bucket at the rail.
    t = 2.0
    f = Frame(on(t, r - 2.2, 0.02), "+y", on(t, 1) - c)
    x.box(f, 3.6, 2.2, 2.3, paint, 0.12, (False, True), tone=0.8)
    x.box(f, 3.9, 2.5, 0.4, trim, 0.1, z=2.25, tone=1.15)
    b = on(-2.05, r - 1.6, 0.02)
    x.turned(b, "+y", [(0, 0.95), (2.6, 1.15), (2.6, 1.0), (1.6, 0.9)], iron, 8, (False, True), tones=[0.9, 1.25, 1.0, 0.5], caps_tone=(1, 0.4))
    for u, v, lean in ((0.4, 0.1, 0.3), (-0.3, 0.35, -0.4), (0.0, -0.4, 0.15), (-0.35, -0.2, 0.5)):
        o = b + V((u, 1.6, v))
        x.bar(o, o + V((lean, 5.4, lean * 0.6)), 0.24, 0.24, m["wood"], tones=[0.8, 1.0])
        x.turned(o + V((lean, 5.4, lean * 0.6)), "+y", [(-0.1, 0.24), (0.9, 0.02)], m["raw"], 4, tones=[1.2, 1.3])
    # The way up behind: a step, or the bandstand's steep stairs.
    if h < 4:
        x.box(Frame(c - d * (r + 0.6) - UP * (h + 0.2), "+y", d), step, 4.6, h * 0.52 + 0.15, trim, 0.16, (False, True), tone=1.0)
        x.box(Frame(c - d * (r + 1.0) - UP * (h * 0.48 + 0.05), "+y", d), step - 1.0, 2.4, 0.22, m["plank"], 0.05, (False, True), tone=1.15)
    else:
        a, b = c - d * (r + 3.7) - UP * h, c - d * (r + 0.1)
        for w in (-2.7, 2.7):
            x.bar(a + s * w + UP * 0.4, b + s * w - UP * 0.5, 0.7, 1.7, trim, tones=[1.0, 1.15])
        for i in range(3):
            p = a.lerp(b, (i + 1) / 3.9)
            x.box(Frame(p - UP * 0.25, "+y", d), 5.0, 2.1, 0.5, m["wood"], 0.08, tone=0.7)
    parts = [rusted(x.done(), ("House",), 0.34, 6.0)]
    if h > 4:
        for k in (-1, 1):
            t = k * math.pi / 2
            parts += leaf(f"{name}_locker{k}", m, Frame(on(t, r - 0.25, 1.0 - h), on(t, 1) - c), 5.0, 4.3, 0.8, 1, mat=paint)
    e = r - 0.42
    return parts + planks(f"{name}_floor", m, Plan(e, c.z - e, c.z + e, stern=e, bow=e, x=c.x), floor, 2.0, 30.0, 1.05)


def cloth(x, m, feet, ways, low, high):
    """Canvas laced to a rail along points, slack between its posts: from low to high over them, ways the way each looks."""
    n = len(feet)
    slack = [0.0 if i in (0, n - 1) else (0.2, 0.55, 0.4)[i % 3] for i in range(n)]
    rows = [[p + UP * (v - (0.3 * k if v > high - 1 else 0)) + w * (0.42 + g * (0.3 + k)) for p, w, k in zip(feet, ways, slack)] for v,
            g in ((low, 0.1), ((low + high) / 2, 0.7), (high, 0.0))]
    strips = [RNG.uniform(0.86, 1.06) for _ in range(n)]
    for side, k in ((1, 1.0), (-1, 0.75)):
        x.new()
        for r, q, u0, u1 in zip(rows, rows[1:], (0.74, 0.98), (0.98, 1.06)):       # splashed along its foot
            for i in range(n - 1):
                a, b = (ways[j] * (0.0 if side > 0 else -0.12) for j in (i, i + 1))
                t = [tuple(q * k * strips[i] * v for q in TAN) for v in (u0, u0, u1, u1)]
                x.face([r[i] + a, r[i + 1] + b, q[i + 1] + b, q[i] + a], m["canvas"], None, t, (ways[i] + ways[i + 1]) * side)
    for i in range(n - 1):
        p, q = rows[2][i].lerp(rows[2][i + 1], 0.5), (rows[2][i + 1] - rows[2][i]).normalized() * 0.15
        o = (ways[i] + ways[i + 1]).normalized()
        x.loft([[p + q * w + o * u + UP * v for u, v in ((0.12, -0.8), (0.12, 0.1), (-0.95, 0.25), (-0.95, -0.1), (-0.1, -0.05), (-0.1, -0.8))] for w in (-1, 1)], m["rope"],
               tones=[0.55, 0.55])


def locker(name, m, x0, x1, z0, z1, high, base=RAISED):
    """The ready locker: a painted chest on two bearers, its lid in two leaves, each with a bar to lift it."""
    x, trim = Mould(name), m["trim"]
    cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    for u in (-0.36, 0.36):
        x.box(Frame((cx + u * w, base - 0.2, cz), "+y", "+z"), 1.2, d + 0.5, 0.7, trim, 0.08)
    f = Frame((cx, base + 0.45, cz), "+y", "+z")
    x.rect(f, w, d, [(0, 0), (high - 1.2, 0), (high - 1.15, 0.25), (high - 0.7, 0.25)], m["house"], 0.5, 1, (False, False), mats=[None, trim, trim], tones=[0.8, 1.0, 1.1, 1.2])
    for s in (-1, 1):
        x.box(f, w / 2 - 0.12, d + 0.3, 0.55, m["house"], 0.16, (False, True), z=high - 0.75, u=s * w / 4, tone=1.0 + 0.08 * s)
        x.pipe([f.p(s * w / 4 - 1.2, d * 0.28, high - 0.3), f.p(s * w / 4 - 1.2, d * 0.28, high + 0.3), f.p(s * w / 4 + 1.2, d * 0.28, high + 0.3),
                f.p(s * w / 4 + 1.2, d * 0.28, high - 0.3)], 0.17, m["iron"], 4, 0.3, 1, tones=[1.2, 1.2])
    for u in (-0.5, 0, 0.5):
        x.bar(f.p(u * w * 0.98, d / 2 + 0.12, 0.1), f.p(u * w * 0.98, d / 2 + 0.12, high - 1.2), 0.9, 0.3, trim, (0, 0, 1), tones=[1.0, 1.1])
        x.bar(f.p(u * w * 0.98, -d / 2 - 0.12, 0.1), f.p(u * w * 0.98, -d / 2 - 0.12, high - 1.2), 0.9, 0.3, trim, (0, 0, 1), tones=[1.0, 1.1])
    return [rusted(x.done(), ("House",), 0.4, 5.0)]


def sheaf(name, m, at, along, length, n=7):
    """A sheaf of bolts for the guns, bound twice."""
    x, at = Mould(name), V(at)
    ex, ey, w = axes_(along)
    for i in range(n):
        a, q = math.tau * i / (n - 1), 0.62 if i < n - 1 else 0.0
        o, e = at + ex * math.cos(a) * q + ey * (math.sin(a) * q), RNG.uniform(-0.4, 0.4)
        x.bar(o - w * (length / 2 + e), o + w * (length / 2 - e), 0.36, 0.36, m["wood"], tones=[0.75, 0.95])
        x.turned(o + w * (length / 2 - e), w, [(-0.1, 0.34), (1.1, 0.03)], m["raw"], 4, tones=[1.1, 1.3])
    for t in (-0.25, 0.25):
        x.turned(at + w * t * length, w, [(-0.3, 0.95), (0.3, 0.95)], m["rope"], 8, (False, False), tones=[0.6, 0.6])
    return [x.done()]


def axes_(along):
    f = Frame((0, 0, 0), along)
    return f.across, f.up, f.out


def triple(m):
    """Three gunners' stands aft: one each side, looking out over the rail, one at the stern; their ready locker between them."""
    parts = []
    for i, (at, yaw, floor) in enumerate(AFT_GUNS):
        parts += stand(f"stand_aft{i}", m, at, yaw, floor, 9.8 if i == 2 else 8.0)    # the last covers the grating
    parts += locker("locker_aft", m, -7.0, 7.0, -76.2, -71.6, 4.2)
    return parts + sheaf("sheaf_aft", m, (-2.6, RAISED + 5.5, -74.4), "+x", 7.4)


def twin(m):
    """Two gunners' stands one behind the other forward, the after one a bandstand that fires over the other's head; a ready locker beside them."""
    parts = []
    for i, (at, yaw, floor) in enumerate(FORE_GUNS):
        parts += stand(f"stand_fore{i}", m, at, yaw, floor)
    parts += locker("locker_fore", m, -16.2, -10.4, 75.2, 79.8, 3.9)
    return parts + sheaf("sheaf_fore", m, (-13.2, RAISED + 5.2, 77.8), "+x", 5.0)


def shields(m, guns):
    """The armour's plates round the gunners of a gun deck: bolted to the stands' rims, as high as the guns swing free, one a door."""
    parts = []
    for i, (at, yaw, floor) in enumerate(guns):
        x, trim, paint = Mould(f"shield{i}"), m["trim"], m["house"]
        d, s = way(yaw)
        c, q, t0, t1 = V((at[0], floor, at[1])) + d * BEFORE, STAND_R + 0.6, 0.4, 7.75
        on = lambda t, o, y: c + (d * math.cos(t) + s * math.sin(t)) * o + UP * y
        n, k = 7, 3
        for p in range(n):
            a, b = math.tau * (p - 0.5) / n + 0.018, math.tau * (p + 0.5) / n - 0.018
            behind = p in (3, 4)
            shade = RNG.uniform(0.86, 1.06)
            y0, y1 = (-0.9, t1) if not behind else (0.35, t1)
            x.new()
            for j in range(k):
                u, v = a + (b - a) * j / k, a + (b - a) * (j + 1) / k
                mid = on((u + v) / 2, 1, 0) - c
                rows = [y0, (y0 + y1) / 2, y1]
                for g, h in zip(rows, rows[1:]):
                    x.face([on(u, q + t0, g), on(v, q + t0, g), on(v, q + t0, h), on(u, q + t0, h)], paint, None, shade, mid)
                x.face([on(u, q, y0), on(v, q, y0), on(v, q, y1), on(u, q, y1)], m["lining"], None, 0.9, -mid)
                x.face([on(u, q, y1), on(v, q, y1), on(v, q + t0, y1), on(u, q + t0, y1)], trim, None, 1.4, (0, 1, 0))
                x.face([on(u, q, y0), on(v, q, y0), on(v, q + t0, y0), on(u, q + t0, y0)], trim, None, 0.8, (0, -1, 0))
            for t, w in ((a, -1), (b, 1)):
                x.face([on(t, q, y0), on(t, q + t0, y0), on(t, q + t0, y1), on(t, q, y1)], trim, None, 1.2, (on(t + w * 0.1, 1, 0) - on(t, 1, 0)))
            for y in (0.6, t1 - 0.9):
                for j in range(4):
                    t = a + (b - a) * (j + 0.5) / 4
                    x.rivet(on(t, q + t0 - 0.02, y), on(t, 1, 0) - c, trim, 0.3, 1.35)
        for p in range(n):                                      # straps over the seams, but where it opens
            t = math.tau * (p + 0.5) / n
            if p != 3:
                x.bar(on(t, q + t0 + 0.12, -1.0), on(t, q + t0 + 0.12, t1 + 0.1), 1.25, 0.34, trim, on(t, 1, 0) - c, tones=[1.0, 1.2])
        parts.append(rusted(x.done(), ("House",), 0.32, 6.0))
    return parts


# --- the crew cabin ---------------------------------------------------------------------------------------------------------------------------

def cabin(m):
    """The crew's cabin: a long low house of the gate's plates and paint under a cambered roof, a slit beside each row, the door ahead, five rows of two either
    side of an aisle; on the roof a hatch, vents, the stove's pipe and the crew's bedding."""
    x, paint, trim, lining = Mould("cabin"), m["house"], m["trim"], m["lining"]
    hx, (zb, zf), y0, y1 = CABIN_X, CABIN_Z, RAISED - 0.2, CABIN_EAVES
    lo, hi = CABIN_SLIT
    curve = lambda u: CABIN_CROWN - (CABIN_CROWN - y1) * (u / hx) ** 2
    slits = [(z - 2.9, z + 4.4) for z in CABIN_ROWS]
    front, back = Frame((0, 0, zf), "+z"), Frame((0, 0, zb), "-z")
    slab(x, Frame((hx, 0, 0), "+x"), (-zf, -zb), (y0, y1), 1.0, paint, [(-b, -a, lo, hi) for a, b in slits], trim, lining, step=2.2)
    slab(x, Frame((-hx, 0, 0), "-x"), (zb, zf), (y0, y1), 1.0, paint, [(a, b, lo, hi) for a, b in slits], trim, lining, step=2.2)
    slab(x, front, (-hx, hx), (y0, y1), 1.0, paint, [(-10.4, -4.4, lo, hi), (4.4, 10.4, lo, hi)], trim, lining, step=2.2)
    slab(x, back, (-hx, hx), (y0, y1), 1.0, paint, [(-3.0, 3.0, lo, hi)], trim, lining, step=2.2)
    us = [-hx + 2 * hx * i / 10 for i in range(11)]
    for f, w in ((front, 1), (back, -1)):                       # the gables over the end walls
        for z, k, mt in ((f.at.z, 1, paint), (f.at.z - w * 1.0, -1, lining)):
            x.new().face([(-hx, y1, z), (hx, y1, z)] + [(u, curve(u) - 0.05, z) for u in us[::-1][1:-1]], mt, None, 0.95, (0, 0, w * k))
    # The iron it is held together with: angles up its corners, one along the foot, a band under the slits, their posts.
    for sx in (-1, 1):
        for z, w in ((zf, 1), (zb, -1)):
            x.bar((sx * (hx - 0.55), y0, z - w * 0.55), (sx * (hx - 0.55), y1, z - w * 0.55), 1.9, 1.9, trim, (0, 0, 1), tones=[0.85, 1.15])
            for i in range(5):
                y = y0 + 2.0 + (y1 - y0 - 3.4) * i / 4
                x.rivet((sx * (hx - 0.5), y, z + w * 0.4), (0, 0, w), trim, 0.3, 1.35)
                x.rivet((sx * (hx + 0.4), y, z - w * 0.5), (sx, 0, 0), trim, 0.3, 1.35)
        x.bar((sx * (hx + 0.2), lo - 0.5, zb - 0.3), (sx * (hx + 0.2), lo - 0.5, zf + 0.3), 1.2, 1.2, trim, tones=[1.15, 1.15])    # a lip before the sills
        x.bar((sx * (hx + 0.2), y0 + 0.65, zb - 0.1), (sx * (hx + 0.2), y0 + 0.65, zf + 0.1), 0.9, 1.4, trim, tones=[0.95, 0.95])
        for a, b in zip(slits, slits[1:]):
            z = (a[0] + b[1]) / 2
            x.bar((sx * (hx + 0.12), y0 + 1.2, z), (sx * (hx + 0.12), y1, z), 1.5, 0.7, trim, (1, 0, 0), tones=[1.0, 1.15])
            for y in (17.0, 19.6, 22.2, 24.4):
                x.rivet((sx * (hx + 0.46), y, z), (sx, 0, 0), trim, 0.3, 1.35)
    e = hx + 0.1                                                # past the walls: their ends would lie in the walls' plane
    for z, w, spans in ((zf, 1, ((-e, -3.9), (3.9, e))), (zb, -1, ((-e, e),))):
        for a, b in spans:
            x.bar((a, lo - 0.5, z + w * 0.2), (b, lo - 0.5, z + w * 0.2), 1.2, 1.2, trim, tones=[1.15, 1.15])
            x.bar((a, y0 + 0.65, z + w * 0.2), (b, y0 + 0.65, z + w * 0.2), 0.9, 1.4, trim, tones=[0.95, 0.95])
    for u in (-3.6, 3.6):                                       # the door's frame
        x.bar((u, y0, zf + 0.33), (u, 28.6, zf + 0.33), 1.3, 1.3, trim, (0, 0, 1), tones=[0.9, 1.2])
    x.bar((-4.25, 28.7, zf + 0.3), (4.25, 28.7, zf + 0.3), 1.7, 1.2, trim, tones=[1.25, 1.25])
    x.box(Frame((0, y0, zf + 1.4), "+y", "+z"), 6.4, 2.8, 0.8, trim, 0.14, tone=1.1)
    parts = [rusted(x.done(), ("House",), 0.24, 8.0, y0, y0 + 8.0,
                    [((sx * hx, 26, (a[0] + b[1]) / 2), 2.4, 9) for sx in (-1, 1) for a, b in list(zip(slits, slits[1:]))[::2]] + [((-8, 26, zf), 2.2, 8), ((6, 26, zb), 2.6, 9)])]
    parts += door("cabin_door", m, Frame((0, y0 + 1.1, zf + 0.05), "+z"), 5.8, 12.6)
    return parts + cabin_roof(m, curve) + cabin_seats(m) + cabin_top(m, curve)


def cabin_roof(m, curve):
    """Plates over a camber, patched, a lap at each seam, a rolled edge; the ceiling."""
    x, trim, over = Mould("cabin_roof"), m["trim"], 0.75
    hx, (zb, zf) = CABIN_X + over, (CABIN_Z[0] - over, CABIN_Z[1] + over)
    U = [-hx + 2 * hx * i / 10 for i in range(11)]
    x.new()
    for a, b in zip(U, U[1:]):
        x.face([(a, curve(a) - 0.1, zb), (b, curve(b) - 0.1, zb), (b, curve(b) - 0.1, zf), (a, curve(a) - 0.1, zf)], m["lining"], None, 0.55, (0, -1, 0))
        x.face([(a, curve(a) + 0.3, zb), (b, curve(b) + 0.3, zb), (b, curve(b) + 0.3, zf), (a, curve(a) + 0.3, zf)], m["hole"], None, 0.8, (0, 1, 0))
    rows = [zb + 0.3 + (zf - zb - 0.6) * i / 6 for i in range(7)]
    bare = {(1, 0): "patch", (4, 1): "patch", (5, 0): "plate"}
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for j, (l, h) in enumerate(((-hx + 0.3, -0.1), (0.1, hx - 0.3))):
            kind = bare.get((i, j))
            t = RNG.uniform(0.8, 0.95) * (1.0 if not kind else 1.1)
            lift = 0.42 + 0.1 * ((i + j) % 2)
            P, Q = cuts(l, h, (), 2.9), cuts(a + 0.06, b - 0.06, (), 2.9)
            x.new()
            for p, q in zip(P, P[1:]):
                for r, s in zip(Q, Q[1:]):
                    x.face([(p, curve(p) + lift, r), (q, curve(q) + lift, r), (q, curve(q) + lift, s), (p, curve(p) + lift, s)], m[kind] if kind else m["house"], None, t, (0, 1, 0))
            for r, w in ((a + 0.06, -1), (b - 0.06, 1)):
                for p, q in zip(P, P[1:]):
                    x.face([(p, curve(p) + 0.25, r), (q, curve(q) + 0.25, r), (q, curve(q) + lift, r), (p, curve(p) + lift, r)], trim, None, 1.1, (0, 0, w))
            for u in (l + 0.8, (l + h) / 2, h - 0.8):
                for r in (a + 0.7, b - 0.7):
                    x.rivet((u, curve(u) + lift, r), (0, 1, 0), trim, 0.3, 1.3)
    for sx in (-1, 1):
        x.bar((sx * hx, curve(hx) + 0.1, zb - 0.4), (sx * hx, curve(hx) + 0.1, zf + 0.4), 1.0, 1.15, trim, tones=[1.2, 1.2])
    for z in (zb, zf):
        x.loft([[(u, curve(u) + 0.1 + v, z + w) for w, v in ((-0.5, -0.55), (0.5, -0.55), (0.5, 0.55), (-0.5, 0.55))] for u in U], trim, tones=[1.2] * 11)
    return [rusted(x.done(), ("House",), 0.4, 7.0)]


def cabin_seats(m):
    """The rows: a plank to sit on and two for the back, on cheeks of plate."""
    x = Mould("cabin_seats")
    for z in CABIN_ROWS:
        for s in (-1, 1):
            u = s * (CABIN_SEAT + 1.1)                          # out to the wall
            x.box(Frame((u, RAISED + 3.95, z + 1.9), "+y", "+z"), 8.0, 4.7, 0.5, m["wood"], 0.1, tone=0.8)
            for v in (6.4, 9.0):
                x.box(Frame((u, RAISED + v, z - 0.47), "-z"), 8.0, 2.2, 0.5, m["wood"], 0.08, tone=0.75)
            for w in (-3.7, 3.7):
                x.loft([[(u + w + e, RAISED + v, z + d) for d, v in ((-1.3, -0.2), (3.6, -0.2), (3.9, 3.95), (-0.5, 3.95), (-0.9, 10.2), (-1.5, 10.2))] for e in (-0.2, 0.2)], m["frame"])
    return [x.done()]


def cabin_top(m, curve):
    """What stands and lies on the cabin's roof, the ladder up to it, the water cask beside its door."""
    x, trim, iron = Mould("cabin_top"), m["trim"], m["iron"]
    # The hatch.
    hz, hu = -80.0, 5.4
    f = Frame((hu, curve(hu) + 0.2, hz), (0.13, 1, 0), "+z")
    x.rect(f, 7.4, 7.0, [(0, 0), (1.0, 0), (1.05, 0.3), (1.6, 0.3), (1.75, 0)], trim, 0.8, 1, mats=[None, None, m["house"], m["house"]], tones=[0.8, 1.05, 1.0, 1.1, 1.1],
           caps_mat=(None, m["house"]), caps_tone=(1, 1.05))
    x.pipe([f.p(-1.3, 2.2, 1.6), f.p(-1.3, 2.2, 2.4), f.p(1.3, 2.2, 2.4), f.p(1.3, 2.2, 1.6)], 0.2, iron, 5, 0.4, 1, tones=[1.2, 1.2])
    for u in (-2.2, 2.2):
        x.bar(f.p(u, -4.3, 1.3), f.p(u, -2.6, 1.95), 0.9, 0.35, iron, f.out, tones=[1.1, 1.2])
    # The stove's pipe with its hat, stayed to the roof.
    px, pz = -8.4, -48.6
    b = V((px, curve(px) + 0.2, pz))
    x.turned(b, "+y", [(0, 2.1), (0.45, 2.1), (0.55, 1.35), (1.4, 1.15)], trim, 10, (False, False), tones=[0.9, 1.15, 1.0, 1.0])
    x.turned(b + UP * 0.8, "+y", [(0, 0.95), (5.6, 0.95), (6.0, 0.95), (6.6, 0.95)], m["burnt"], 10, (False, True), tones=[0.75, 0.55, 0.34, 0.25], caps_tone=(1, 0.1))
    x.turned(b + UP * 3.9, "+y", [(0, 0.95), (0.05, 1.25), (0.75, 1.25), (0.8, 0.95)], trim, 10, (False, False), tones=[0.8, 1.2, 1.2, 0.9])
    x.turned(b + UP * 7.9, "+y", [(0, 1.9), (0.15, 1.95), (0.95, 0.4)], m["burnt"], 10, tones=[0.3, 0.5, 0.45])
    for a in (0.5, 2.6, 4.7):
        o = V((math.cos(a), 0, math.sin(a))) * 0.95
        x.bar(b + o + UP * 6.9, b + o * 1.25 + UP * 8.0, 0.22, 0.22, iron)
    x.soot.append((b + UP * 8.0, 5.0))
    # Two mushroom vents over the aisle.
    for z in (-57.0, -72.5):
        x.turned((1.6, curve(1.6) + 0.2, z), "+y", [(0, 1.7), (0.35, 1.7), (0.45, 1.0), (1.9, 1.0), (1.95, 1.9), (2.3, 2.1), (2.8, 1.8), (3.2, 0.7)], m["house"], 12, (False, True),
                 mats=[trim, trim, None, trim, trim, trim, trim], caps_mat=(None, trim), tones=[0.8, 1.1, 0.9, 0.8, 0.7, 1.1, 1.25, 1.2])
    # Grab rails along the eaves.
    for s in (-1, 1):
        u, y = s * (CABIN_X - 1.7), curve(CABIN_X - 1.7) + 0.35
        x.pipe([(u, y, -46.0), (u, y + 1.7, -46.0), (u, y + 1.7, -87.0), (u, y, -87.0)], 0.27, trim, 5, 0.6, 1, tones=[1.15, 1.15])
        for z in (-56.3, -66.5, -76.7):
            x.turned((u, y, z), "+y", [(0, 0.27), (1.7, 0.27)], trim, 5, (False, False), tones=[1.0, 1.15])
    # The ladder up the back.
    zb = CABIN_Z[0] - 1.5
    for u in (-9.6, -5.8):
        x.pipe([(u, RAISED, zb), (u, CABIN_CROWN + 3.2, zb), (u, CABIN_CROWN + 3.2, zb + 3.4), (u, curve(u) + 0.3, zb + 3.4)], 0.36, trim, 6, 1.4, 2, tones=[0.95, 1.2])
    for i in range(6):
        x.turned((-9.6, RAISED + 1.9 + 2.55 * i, zb), "+x", [(0, 0.26), (3.8, 0.26)], iron, 5, (False, False), tones=[1.2, 1.2])
    parts = [rusted(x.done(), ("House",), 0.42, 4.0)]
    # The crew's bedding, lashed down.
    bed = Mould("bedding")
    for i, (z, u, l, r, k) in enumerate(((-61.4, -5.8, 9.0, 1.35, "hide"), (-64.3, -5.4, 8.4, 1.45, "canvas"), (-67.2, -6.0, 9.2, 1.3, "hide"), (-65.7, -5.6, 8.0, 1.25, "canvas"))):
        y = curve(u) + 0.35 + r * 0.92 + (2.3 if i == 3 else 0.0)
        roll_ = roll(f"bedroll{i}", m, (u, y, z), (1, 0.1, 0), l, r, m[k])
        parts += [lit(q, 0.85) for q in roll_] if k == "canvas" else roll_
    for u in (-8.0, -3.4):
        y = curve(u)
        bed.pipe([(u, y + 0.5, -59.4), (u, y + 3.2, -60.6), (u, y + 5.6, -64.6), (u, y + 5.6, -66.8), (u, y + 3.0, -68.6), (u, y + 0.5, -69.4)], 0.2, m["rope"], 5, 0.8, 1, tones=[0.6, 0.6])
    return parts + [bed.done()] + cask("water", m, (-9.6, RAISED, -39.4), "+y", 2.5, 6.6)


# --- the cargo --------------------------------------------------------------------------------------------------------------------------------

def cask(name, m, at, axis, r, length, tone=1.0):
    """A cooper's cask from the middle of its head at at along axis: staves and four hoops."""
    x, l = Mould(name), length
    prof = [(0.35, r * 0.7), (0.35, r * 0.8), (0.0, r * 0.84), (l * 0.16, r * 0.93), (l * 0.32, r * 0.99), (l * 0.5, r), (l * 0.68, r * 0.99), (l * 0.84, r * 0.93), (l, r * 0.84), (l - 0.35, r * 0.8),
            (l - 0.35, r * 0.7)]
    x.turned(at, axis, prof, m["wood"], 12, tones=[0.6, 0.6, 1.0, 0.8, 0.85, 0.9, 0.85, 0.8, 1.0, 0.6, 0.6], shade=tone, caps_tone=(0.75, 0.75))
    for t in (0.07, 0.28, 0.72, 0.93):
        q = r * (0.885 if t in (0.07, 0.93) else 0.985)
        x.turned(at, axis, [(l * t - 0.42, q), (l * t - 0.4, q + 0.17), (l * t + 0.4, q + 0.17), (l * t + 0.42, q)], m["trim"], 12, (False, False), tones=[0.9, 1.25, 1.25, 0.9])
    return [x.done()]


def case(x, m, lo, hi, tone=1.0, mat=None):
    """A packing case: boards inside a frame of battens."""
    lo, hi = V(lo), V(hi)
    c, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
    x.box(Frame((c.x, lo.y + 0.1, c.z), "+y", "+z"), w - 0.6, d - 0.6, h - 0.35, mat or m["wood"], 0.0, (False, True), tone=tone, caps_tone=(1, tone * 1.05))
    e, t = 0.45, tone * 1.18
    for sx in (-1, 1):
        for sz in (-1, 1):
            x.bar((c.x + sx * (w / 2 - e), lo.y, c.z + sz * (d / 2 - e)), (c.x + sx * (w / 2 - e), hi.y, c.z + sz * (d / 2 - e)), 0.9, 0.9, m["wood"], (0, 0, 1), tones=[t * 0.9, t])
        for y in (lo.y + 0.55, hi.y - 0.45):
            x.bar((c.x + sx * (w / 2 - 0.3), y, lo.z + 0.9), (c.x + sx * (w / 2 - 0.3), y, hi.z - 0.9), 0.5, 0.9, m["wood"], tones=[t, t])
    for sz in (-1, 1):
        for y in (lo.y + 0.55, hi.y - 0.45):
            x.bar((lo.x + 0.9, y, c.z + sz * (d / 2 - 0.3)), (hi.x - 0.9, y, c.z + sz * (d / 2 - 0.3)), 0.5, 0.9, m["wood"], tones=[t, t])


def even(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def drape(boxes, X, Z, floor, grow=0.5):
    """The heights of a cloth pulled over boxes [(x from, to, z from, to, top)] and down to floor at its edges, for every place in X across, a row for every one
    in Z along."""
    nx, nz = len(X) - 1, len(Z) - 1
    under = [[max([floor] + [t for a, b, c, d, t in boxes if a - grow <= u <= b + grow and c - grow <= v <= d + grow]) for u in X] for v in Z]
    edge = lambda i, j: i in (0, nx) or j in (0, nz)
    h = [[floor if edge(i, j) else under[j][i] for i in range(nx + 1)] for j in range(nz + 1)]
    for _ in range(160):
        for j in range(1, nz):
            for i in range(1, nx):
                h[j][i] = max(under[j][i], 0.25 * (h[j - 1][i] + h[j + 1][i] + h[j][i - 1] + h[j][i + 1]))
    return h


def cargo(m):
    """The cargo aft: a coaming round a boarded floor, and in it cases under a net, casks in two tiers, sacks, a stack under canvas, lashed to the deck's rings."""
    x0, x1, z0, z1 = HOLD
    y = RAISED + 0.7                                            # over the gratings
    x = Mould("hold")
    coaming(None, m, x0, x1, z0, z1, RAISED - 0.07, 1.8, 1.0, x)
    x.new().face([(x0, y - 0.12, z0), (x1, y - 0.12, z0), (x1, y - 0.12, z1), (x0, y - 0.12, z1)], m["hole"], None, 0.6, (0, 1, 0))
    cx = (x0 + x1) / 2
    parts = planks("hold_floor", m, Plan((x1 - x0) / 2, z0 + 0.05, z1 - 0.05, stern=0.1, bow=0.1, x=cx), y, 3.2, 23.0, 0.95, 6.0)
    # The cases.
    cases = [((-12.2, y, -58.2), (-3.9, y + 8.6, -46.0), 0.95), ((-3.5, y, -57.4), (4.6, y + 8.6, -46.6), 1.1), ((5.0, y, -58.4), (12.2, y + 6.6, -46.2), 0.85),
             ((-9.4, y + 8.6, -56.6), (1.4, y + 14.0, -47.6), 1.02)]
    for lo, hi, t in cases:
        case(x, m, lo, hi, t)
    parts.append(x.done())
    parts += crate("strongbox", m, (5.8, y + 6.6, -56.0), (11.6, y + 10.2, -48.4), m["house"])
    parts += [net(m, [(a.x, b.x, a.z, b.z, b.y) for a, b in ((V(lo), V(hi)) for lo, hi, _ in cases)] + [(5.8, 11.6, -56.0, -48.4, y + 10.2)], y)]
    # The casks: eight on bearers, three more in the hollows between them.
    x = Mould("bearers")
    r, l = 3.05, 7.4
    for j, z in enumerate((-67.4, -75.6)):
        for dz in (1.3, 6.1):
            x.bar((x0 + 0.1, y + 0.35, z + dz), (x1 - 0.1, y + 0.35, z + dz), 0.9, 0.7, m["wood"], tones=[0.8, 0.8])
        for i in range(4):
            u = (i - 1.5) * 6.25
            parts += cask(f"cask{j}{i}", m, (u + RNG.uniform(-0.05, 0.05), y + 0.7 + r, z + RNG.uniform(-0.15, 0.15)), "+z", r, l, RNG.uniform(0.85, 1.15))
        for i in ((0, 1, 2) if j == 0 else (1,)):
            u = (i - 1.0) * 6.25
            parts += cask(f"cask_top{j}{i}", m, (u, y + 0.7 + r + 5.25, z + RNG.uniform(-0.3, 0.3)), "+z", r, l, RNG.uniform(0.85, 1.15))
    for u in (-9.4, 9.0):
        parts += sack(f"sack{u:.0f}", m, (u, y + 7.3, -71.4), 4.6, 3.2, 1.7, 20 if u < 0 else -35)
    for z in (-65.4, -61.8):                                    # the lashings over them, to the coaming
        x.pipe([(x0 - 0.5, y + 1.0, z), (x0 + 0.1, y + 4.6, z), (-7.6, y + 11.4, z), (-6.2, y + 12.3, z), (6.2, y + 12.3, z), (7.6, y + 11.4, z), (x1 - 0.1, y + 4.6, z), (x1 + 0.5, y + 1.0, z)],
               0.24, m["rope"], 5, 1.0, 1, tones=[0.55, 0.55])
    parts.append(x.done())
    # The stack under canvas, roped to the rings of the deck's iron and to the coaming.
    boxes = [(-11.4, -0.6, -89.6, -78.4, y + 9.4), (0.4, 11.6, -89.0, -78.0, y + 7.0)]
    return parts + covering(m, boxes, y) + coil_("hold_coil", m, (6.2, y + 7.5, -84.0))


def net(m, boxes, floor):
    """The net over the cases: ropes both ways, down to the floor's edge, knotted where they cross."""
    x0, x1, _, z1 = HOLD
    X, Z = [x0 + 0.08, *even(x0 + 0.28, x1 - 0.28, 20), x1 - 0.08], [-59.6, *even(-58.8, z1 - 0.75, 12), z1 - 0.12]      # clear of the cases' sides
    h = drape(boxes, X, Z, floor + 0.3, 0.75)
    x = Mould("net")
    top = lambda j, i: V((X[i], h[j][i] + 0.22, Z[j]))
    for j in range(1, 14, 2):
        x.pipe([top(j, i) for i in range(23)], 0.17, m["rope"], 4, 0.05, 1, tones=[0.62, 0.62])
    for i in range(1, 22, 2):
        x.pipe([top(j, i) for j in range(15)], 0.17, m["rope"], 4, 0.05, 1, tones=[0.62, 0.62])
    return x.done()


def covering(m, boxes, floor):
    """Canvas over a stack, two ropes across it."""
    x0, x1, z0, _ = HOLD
    nx, nz = 20, 11
    X, Z = even(x0 + 0.05, x1 - 0.05, nx), even(z0 + 0.05, -76.6, nz)
    h = drape(boxes, X, Z, floor + 0.15)
    x = Mould("covering")
    wob = [[RNG.uniform(-0.2, 0.2) if 0 < i < nx and 0 < j < nz else 0.0 for i in range(nx + 1)] for j in range(nz + 1)]
    p = lambda j, i: V((X[i], h[j][i] + 0.25 + wob[j][i], Z[j]))
    x.new()
    for j in range(nz):
        for i in range(nx):
            t = RNG.uniform(0.95, 1.05)
            x.face([p(j, i), p(j, i + 1), p(j + 1, i + 1), p(j + 1, i)], m["canvas"], None, tuple(0.88 * t * q for q in TAN), (0, 1, 0))
    for j in (3, 8):
        x.pipe([p(j, 0) + V((-0.6, 0.6, 0))] + [p(j, i) + UP * 0.2 for i in range(1, nx)] + [p(j, nx) + V((0.6, 0.6, 0))], 0.24, m["rope"], 5, 0.1, 1, tones=[0.55, 0.55])
    return [x.done()]


def sack(name, m, at, w, d, h, turn=0.0):
    """A full sack, tied at its neck."""
    x, at = Mould(name), V(at)
    a = math.radians(turn)
    u, v = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a)))
    rings = []
    for t, k in ((-0.5, 0.45), (-0.42, 0.85), (-0.15, 1.0), (0.15, 1.0), (0.38, 0.75), (0.46, 0.3), (0.56, 0.5)):
        rings.append([at + u * t * w + v * math.cos(math.tau * i / 8) * d / 2 * k * RNG.uniform(0.94, 1.05) + UP * (math.sin(math.tau * i / 8) * h / 2 * k) for i in range(8)])
    x.loft(rings, m["hide"], tones=[0.9, 1.1, 1.25, 1.2, 1.1, 0.8, 1.2])
    return [x.done()]


def coil_(name, m, at, r=2.2, turns=3):
    x, at = Mould(name), V(at)
    for i in range(turns):
        q = r - 0.14 * i
        rings = []
        for k in range(13):
            d = V((math.cos(math.tau * k / 12), 0, math.sin(math.tau * k / 12)))
            rings.append([at + UP * (0.3 + 0.55 * i) + d * (q + 0.38 * math.cos(math.tau * j / 5)) + UP * (0.38 * math.sin(math.tau * j / 5)) for j in range(5)])
        x.loft(rings, m["rope"], (False, False), shade=0.62)
    return [x.done()]


# --- the benches ------------------------------------------------------------------------------------------------------------------------------

def benches(m):
    """Two benches of three on a slatted platform, facing ahead: planks on iron frames, a hand rail behind the first, a pipe rail round their sides and front with a
    wind cloth before the first row."""
    x, trim, iron, wood = Mould("benches"), m["trim"], m["iron"], m["wood"]
    hx, (z0, z1), y = BENCH_X, BENCH_Z, BENCH_FLOOR
    x.new().face([(-hx, y - 0.3, z0), (hx, y - 0.3, z0), (hx, y - 0.3, z1), (-hx, y - 0.3, z1)], m["hole"], None, 0.5, (0, 1, 0))
    for sx in (-1, 1):
        x.bar((sx * hx, y - 0.5, z0 - 0.45), (sx * hx, y - 0.5, z1 + 0.45), 0.9, 1.2, trim, tones=[1.1, 1.1])
    for z in (z0, z1):
        x.bar((0.44 - hx, y - 0.5, z), (hx - 0.44, y - 0.5, z), 0.9, 1.14, trim, tones=[1.1, 1.1])
    n = 12
    for i in range(n):                                          # the slats, a finger apart
        a, b = z0 + 0.45 + (z1 - z0 - 0.9) * i / n + 0.12, z0 + 0.45 + (z1 - z0 - 0.9) * (i + 1) / n - 0.12
        q, t, k = RNG.choice(BOARDS), RNG.uniform(1.15, 1.45), RNG.random()
        x.new()
        x.shift = (0, k)
        e = hx - 0.45
        x.face([(-e, y, a), (e, y, a), (e, y, b), (-e, y, b)], m["plank"], [(q[0], -e / 24), (q[0], e / 24), (q[1], e / 24), (q[1], -e / 24)], t, (0, 1, 0))
        for r, w in ((a, -1), (b, 1)):
            x.face([(-e, y - 0.3, r), (e, y - 0.3, r), (e, y, r), (-e, y, r)], m["plank"], None, t * 0.6, (0, 0, w))
    wide = 17.6
    for k, z in enumerate(BENCH_ROWS):
        for d, w in ((0.75, 2.2), (3.1, 2.2)):
            x.box(Frame((0, y + 4.0, z + d), "+y", "+z"), wide, w, 0.5, wood, 0.12, tone=RNG.uniform(0.95, 1.15))
        lean = Frame((0, y + 8.2, z - 0.6), (0, -0.09, -1))
        for v, h in ((-1.55, 2.4), (1.2, 2.4)):
            x.box(lean, wide, h, 0.45, wood, 0.1, v=v, tone=RNG.uniform(0.95, 1.15))
        for u in (-7.6, 0.0, 7.6):                              # the frames: a foot, a post up the back, a bracket under the seat
            x.bar((u, y + 0.2, z - 1.6), (u, y + 0.2, z + 3.6), 0.9, 0.4, iron, tones=[1.1, 1.1])
            x.bar((u, y + 0.1, z - 1.2), (u, y + 11.0, z - 1.75), 0.8, 0.8, iron, (0, 0, 1), tones=[1.0, 1.15])
            x.bar((u, y + 3.65, z - 1.2), (u, y + 3.65, z + 4.0), 0.8, 0.7, iron, tones=[1.1, 1.1])
            x.bar((u, y + 0.4, z + 0.4), (u, y + 3.4, z + 3.2), 0.6, 0.6, iron, tones=[1.0, 1.0])
        if k:
            x.pipe([(-7.6, y + 10.4, z - 1.9), (-7.6, y + 11.6, z - 2.5), (7.6, y + 11.6, z - 2.5), (7.6, y + 10.4, z - 1.9)], 0.3, trim, 6, 0.7, 1, tones=[1.2, 1.2])
    ex, zs, high = hx - 0.1, (61.2, z1 - 0.1), 8.6              # the rail
    path = [(-ex, y, zs[0]), (-ex, y, zs[1]), (ex, y, zs[1]), (ex, y, zs[0])]
    x.pipe([V(path[0])] + [V(p) + UP * high for p in path] + [V(path[-1])], 0.4, trim, 6, 1.5, 2, tones=[1.15, 1.15])
    x.pipe([V(p) + UP * 4.4 for p in path], 0.28, trim, 5, 1.2, 2, tones=[1.05, 1.05])
    for a, b in zip(path, path[1:]):
        k = round(math.dist(a, b) / 7.2)
        for i in range(1, k + (b != path[-1])):
            p = V(a).lerp(V(b), i / k)
            if i == k:                                          # at a corner, in the pipe's bend
                p += V((-0.44 if p.x > 0 else 0.44, 0, -0.44))
            x.turned(p, "+y", [(0, 0.85), (0.35, 0.85), (0.45, 0.35), (high, 0.35)], trim, 6, (False, False), tones=[0.9, 1.25, 1.0, 1.15])
    c, r = 1.5, 0.44
    half = [V((ex * i / 3.5, y, zs[1])) for i in (0.5, 1.5, 2.5)] + [V((ex - c, y, zs[1])), V((ex - r, y, zs[1] - r)), V((ex, y, zs[1] - c)), V((ex, y, zs[1] - 5.0)), V((ex, y, zs[1] - 9.0))]
    ways = [V((0, 0, 1))] * 4 + [V((1, 0, 1)).normalized()] + [V((1, 0, 0))] * 3
    mirror = lambda p: V((-p.x, p.y, p.z))
    line, out_ = [mirror(p) for p in half[::-1]] + half, [mirror(p) for p in ways[::-1]] + ways
    cloth(x, m, line, out_, 0.9, high + 0.35)
    parts = [x.done()]
    # What the passengers have with them.
    parts += roll("bundle0", m, (-4.6, y + 1.2, BENCH_ROWS[0] - 3.4), (1, 0, 0.12), 7.0, 1.2) + crate("bundle1", m, (3.0, y, BENCH_ROWS[0] - 5.2), (8.2, y + 3.0, BENCH_ROWS[0] - 1.9), wood)
    return parts
