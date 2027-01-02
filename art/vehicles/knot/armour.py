"""The Knot's armour: scrap, plates, skirts."""
import math

from kits import rigkit as wk
from kits.rigkit import V, Frame, Mould
from vehicles.knot.body import grate
from vehicles.knot.form import (BACK, BEAR, BEND, BREAST, BUMPER, CAB, CAB_IN, CROWN, DASH, DASH_TOP, DRUM_Z, END, FACE, FACE_TOP, LEAN, LOW, RAIL, REAR, REST, ROOF,
                                SLOPE, THIN, WIDE, clip, flat, gauge, hoop_z, stay, tube)


def plate(x, points, out, t, mat, tone=1.0, edge=0.8):
    """A flat plate t thick, its back on game points, facing out. It has points inside its edges as well, so that the baked shade of the edges stays at them."""
    pts = [V(p) for p in points]
    n = sum((p.cross(q) for p, q in zip(pts, pts[1:] + pts[:1])), V((0, 0, 0))).normalized()
    if n.dot(V(out)) < 0:
        pts, n = pts[::-1], -n
    ways = [n.cross(q - p).normalized() for p, q in zip(pts, pts[1:] + pts[:1])]
    inner = [p + (a + b) / (1 + a.dot(b)) * edge + n * t for p, a, b in zip(pts, ways[-1:] + ways[:-1], ways)]
    k = tone * wk._off(0.05)
    x.new()
    for i, p in enumerate(pts):
        j = (i + 1) % len(pts)
        x.face([p + n * t, pts[j] + n * t, inner[j], inner[i]], mat, None, [1.12 * k, 1.12 * k, k, k], n)
        x.face([p, pts[j], pts[j] + n * t, p + n * t], mat, None, 1.3 * k, -ways[i])
    x.face(inner, mat, None, k, n)
    x.face(pts, mat, None, 0.8 * k, -n)


def fold(x, line, side, wide, t, mat, tone=1.0):
    """A plate folded along line, its outer face, wide along side and centred on it, t thick towards side x line; with points inside its edges like a flat
    one."""
    side = wk._dir(side)
    for a, b in zip(line, line[1:]):
        a, b = V(a), V(b)
        n = side.cross(b - a).normalized()
        plate(x, [a + side * wide / 2 + n * t, b + side * wide / 2 + n * t, b - side * wide / 2 + n * t, a - side * wide / 2 + n * t], -n, t, mat, tone, min(0.8, (b - a).length * 0.25))


def rivets(x, m, a, b, n, out):
    """A row of n rivets from a to b."""
    for i in range(n):
        x.rivet(V(a).lerp(V(b), (i + 0.5) / n), out, m["raw"], 0.26, 1.15)


def round_end(s, y):
    """The line at the height y from the front hoop's leg out round the boiler's end on that side and back to the second hoop's leg."""
    x = s * (WIDE + RAIL + 0.25)
    return [V((x, y, hoop_z(y) - 0.1)), V((s * END, y, DRUM_Z + 3.4)), V((s * END, y, DRUM_Z - 3.4)), V((x, y, BACK + 0.1))]


def scrap(m):
    """Scrap plates: what lay about, strapped to the tubes before what is hit first. A piece of grating and a sheet stand on the bumper before the front hoop,
    corrugated iron before the driver and at the driver's side, a sheet at the passenger's. The boiler has two pieces at its back, hung in the second hoop, and
    one before each end, on two irons from hoop to hoop; three more stand at the engine, clear of its flywheel and of the fire's door. One still climbs in
    over the low end of either side; the lamps, the view ahead, the water's lid and the coal stay free."""
    x, iron = Mould("scrap"), m["iron"]
    up = V((0, FACE_TOP - LOW, -0.8)).normalized()
    out = V((1, 0, 0)).cross(up)
    f = Frame(V((0, 0.35, FACE - 0.8 * (0.35 - LOW) / (FACE_TOP - LOW))) + out * 1.3, out, up)
    grate(x, m, Frame(f.p(-1.5, 0.05), out, f.across - f.up * 0.03), 4.0, 5.9, 0.7)
    plate(x, [f.p(*q, -0.5) for q in ((1.1, -1.9), (4.5, -1.75), (4.35, 1.75), (1.0, 1.5))], out, 0.2, m["brown"], edge=0.6)
    for u, w in ((-3.4, 0.1), (0.4, 0.1), (3.0, -0.2)):                       # over the hoop above, round the bumper below
        flat(x, [f.p(u, *q) for q in ((0.8, w), (2.05, w), (2.3, w - 0.3), (2.34, -1.3), (2.2, -1.75))], 0.8, 0.16, iron, tone=1.1)
        clip(x, m, (u, LOW + 0.05, BUMPER), "+x", 0.62)
        x.bar((u, LOW + 0.65, BUMPER - 0.15), f.p(u, -1.5, 0.08), 0.8, 0.2, iron, out)
    # before the driver, on two irons clamped to the dash hoop
    f = Frame((-3.5, 6.35, DASH + 0.62), (0, 0.12, 1))
    for u in (-1.75, 1.75):
        x.bar(f.p(u, -2.1, -0.14), f.p(u, 1.1, -0.14), 0.8, 0.26, iron, f.out, tones=[0.95, 1.15])
        clip(x, m, (f.p(u, 0).x, DASH_TOP, DASH), "+x", 0.48)
    wk._corrugated(x, f, 5.4, 2.9, m["sheet"], ragged=0.4)
    for v in (-0.8, 0.9):
        rivets(x, m, f.p(-2.6, v, 0.42), f.p(2.6, v, 0.42), 3, f.out)
    for s, top in ((-1, 7.3), (1, 6.2)):
        # at the riders' sides, on uprights on the tube at their hips
        at = s * (WIDE + 0.72)
        for q in (1.3, 4.5):
            clip(x, m, (s * WIDE, 2.8 - 0.45 * q / 5.3, q), "+z", 0.42)
            x.bar((s * (WIDE + 0.57), 1.6, q), (s * (WIDE + 0.57), top - 0.5, q), 0.8, 0.26, iron, (s, 0, 0), tones=[0.95, 1.15])
        clip(x, m, (s * WIDE, 5.2, hoop_z(5.2)), (0, 1, -LEAN), RAIL)
        x.bar((s * WIDE, 5.2, 0.3), (at, 5.2, 1.0), 0.8, 0.2, iron, "+x")
        if s < 0:
            f = Frame((at, 4.4, 3.0), "-x")
            wk._corrugated(x, f, 5.8, 5.8, m["sheet"], low=lambda u: -2.9 + max(0.0, u - 1.2) * 0.8, ragged=0.35)
            for v in (-1.3, 2.0):
                rivets(x, m, f.p(-2.5, v, 0.42), f.p(2.5, v, 0.42), 3, f.out)
        else:
            plate(x, [(at, *q) for q in ((1.5, 0.1), (1.7, 5.2), (4.9, 5.5), (6.2, 4.2), (6.05, 0.15))], (s, 0, 0), 0.18, m["brown"])
            rivets(x, m, (at + 0.18, 2.6, 0.7), (at + 0.18, 2.6, 5.2), 3, "+x")
            rivets(x, m, (at + 0.18, 5.2, 0.5), (at + 0.18, 5.2, 4.7), 3, "+x")
        # before the boiler's end: its middle and its lower half, where the water is
        y, w, h = 6.0, 5.7, 4.9
        for v in (-1.3, 1.3):
            path = round_end(s, y + v)
            flat(x, path, 0.8, 0.16, iron, (0, 1, 0), tone=1.1)
            for p in (path[0], path[-1]):
                clip(x, m, (s * WIDE, p.y, p.z), "+y", RAIL)
                x.bolt(p + V((s * 0.08, 0, 0)), (s, 0, 0), m["raw"], 0.28, 0.2)
        f = Frame((s * (END + 0.1), y, DRUM_Z), (s, 0, 0))
        if s < 0:
            wk._corrugated(x, f, w, h, m["sheet"], ragged=0.4)
            for v in (-1.3, 1.3):
                rivets(x, m, f.p(-2.6, v, 0.42), f.p(2.6, v, 0.42), 3, f.out)
        else:
            grate(x, m, f.moved(0, 0, 0.62), w, h, 0.62)
            for u in (-1.9, 1.9):
                for v in (-1.3, 1.3):
                    x.box(f, 0.7, 1.0, 0.14, iron, 0.0, z=0.6, u=u, v=v, tone=1.15)
                    x.bolt(f.p(u, v, 0.74), f.out, m["raw"], 0.24, 0.18)
        # at the engine, on uprights between the rail and the bearer: on the left before its cylinders, on the right on either side of the fire's door
        for q in (-1.2, -5.1) if s > 0 else (-1.2, -3.3, -9.2, -11.35):
            for y in (LOW, BEAR):
                clip(x, m, (s * WIDE, y, q), "+z", RAIL)
            x.bar((s * (WIDE + 0.57), LOW + 0.1, q), (s * (WIDE + 0.57), BEAR + 0.2, q), 0.8, 0.26, iron, (s, 0, 0), tones=[0.95, 1.15])
        if s > 0:
            f = Frame((at, 0.05, -3.15), "+x")
            wk._corrugated(x, f, 5.6, 4.0, m["sheet"], ragged=0.35)
            for q in (-1.2, -5.1):
                for v in (-1.2, 1.2):
                    x.rivet((at + 0.42, 0.05 + v, q), "+x", m["raw"], 0.26, 1.15)
        else:
            for shape, mat in ((((-0.5, -1.85), (-0.6, 1.95), (-3.1, 2.05), (-3.95, 1.1), (-3.85, -1.8)), m["plain"]), (((-8.65, -1.75), (-8.55, 0.8), (-9.4, 1.9), (-11.55, 1.95), (-11.6, -1.85)), m["brown"])):
                plate(x, [(at, y, z) for z, y in shape], (s, 0, 0), 0.2, mat, edge=0.6)
            for q in (-1.2, -3.3, -9.2, -11.35):
                for y in (-1.2, 0.95):
                    x.rivet((at - 0.2, y, q), "-x", m["raw"], 0.26, 1.15)
    # at the boiler's back, on irons between the second hoop's crown and the tube across its legs
    z = BACK + RAIL
    for u in (-5.0, -1.2, 2.2, 5.0):
        x.bar((u, REST - 0.2, z + 0.1), (u, CROWN + 0.2, z + 0.1), 0.8, 0.2, iron, (0, 0, 1), tones=[1.0, 1.1])
        clip(x, m, (u, CROWN, BACK), "+x", RAIL)
        clip(x, m, (u, REST, BACK), "+x", THIN)
    f = Frame((-3.05, 7.5, z), "-z")
    wk._corrugated(x, f, 7.0, 6.0, m["sheet"], ragged=0.45)
    for v in (-2.0, 1.9):
        rivets(x, m, f.p(-3.2, v, 0.42), f.p(3.2, v, 0.42), 3, f.out)
    plate(x, [(u, y, z) for u, y in ((0.75, 6.1), (6.35, 5.7), (6.5, 10.9), (5.2, 12.3), (0.9, 12.45))], (0, 0, -1), 0.2, m["brown"])
    for u in (2.2, 5.0):
        for y in (6.7, 9.2, 11.6):
            x.rivet((u, y, z - 0.2), "-z", m["raw"], 0.26, 1.15)
    return [x.done()]


def cab_x(z):
    """How far from the middle the cab's sides stand at z."""
    return CAB - max(0.0, z - BEND) * CAB_IN


def roof_y(z):
    """How high the cab's roof is at z, its underside."""
    (a, p), (b, q) = ROOF
    return a + (b - a) * (z - p) / (q - p)


def casing(e):
    """What stands round the left end of the boiler from hoop to hoop, seen from above: the outer corners (x, z) of a line e further out at the side than its
    foot, and 0.4 of that ahead and behind."""
    ends, side = [], END + 0.45
    for x, z, way in ((CAB + 0.62, -1.0, 1), (CAB + 0.3, BACK + 0.15, -1)):
        slope = (DRUM_Z + way * 3.3 - z) / (side - x)
        ends.append([(u, z + way * 0.4 * e * math.hypot(1, slope) + (u - x) * slope) for u in (x, side + e)])
    return ends[0] + ends[1][::-1]


def plates(m):
    """Armor plates: a closed cab before the hoop. A plate leans from the dash hoop up to a slot across the car; over that the roof goes back to the hoop under
    its crown, two sheets lapped, with a flap over the passenger; each side is one wall down to the rail with a door in it. The boiler lies in a case that is
    open above and below: one plate in the second hoop behind it, two lapped ones folded round each end from hoop to hoop. Under that one before either side
    of the engine, with louvres, on the right with a door before the fire's. More of them before the front hoop and at the sides of the nose."""
    x, plain, brown, iron, raw = Mould("plates"), m["plain"], m["brown"], m["iron"], m["raw"]
    (y0, z0), (y1, z1) = BREAST
    out = V((0, z0 - z1, y1 - y0)).normalized()
    plate(x, [(-cab_x(z0), y0, z0), (cab_x(z0), y0, z0), (cab_x(z1), y1, z1), (-cab_x(z1), y1, z1)], out, 0.3, plain)
    for a, b, v in (((-6.6, y0, z0), (6.6, y0, z0), 0.45), ((-7.0, y1, z1), (7.0, y1, z1), -0.45)):       # flat iron along its edges
        o = (V((0, y1, z1)) - V((0, y0, z0))).normalized() * v + out * 0.4
        x.bar(V(a) + o, V(b) + o, 0.9, 0.2, iron, out, tones=[1.05, 1.05])
        rivets(x, m, V(a) + o + out * 0.1, V(b) + o + out * 0.1, 7, out)
    # the roof
    (y2, z2), (y3, z3) = ROOF
    out, half = V((0, z2 - z3, y3 - y2)).normalized(), CAB + 0.2
    lap = 4.0
    plate(x, [(-half, roof_y(lap), lap), (half, roof_y(lap), lap), (half, y3, z3), (-half, y3, z3)], out, 0.26, plain, 0.8)
    lift = out * 0.27
    plate(x, [V(q) + lift for q in ((cab_x(z2) + 0.2, y2, z2), (half, roof_y(BEND), BEND), (half, roof_y(lap - 1.0), lap - 1.0), (-half, roof_y(lap - 1.0), lap - 1.0), (-half, roof_y(BEND), BEND), (-cab_x(z2) - 0.2, y2, z2))],
          out, 0.26, plain)
    rivets(x, m, V((-half + 0.4, roof_y(lap - 0.5), lap - 0.5)) + out * 0.54, V((half - 0.4, roof_y(lap - 0.5), lap - 0.5)) + out * 0.54, 9, out)
    for s in (-1, 1):                                                         # between the front one, which lies over the other, and the walls
        path = [V((s * (cab_x(z) + 0.1), roof_y(z), z)) + out * 0.13 for z in (lap + 0.02, BEND, z2)]
        for a, b in zip(path, path[1:]):
            x.bar(a, b, 0.3, 0.26, iron, out)
    for u in (-3.6, 0.0, 3.6):                                                # what carries it over the slot
        x.bar((u, y1 - 0.4, z1 + 0.05), (u, y2 + 0.2, z2 - 0.1), 0.9, 0.3, iron, (0, 1, 1), tones=[0.9, 1.1])
    x.bar((-cab_x(z2), y2 - 0.1, z2 + 0.05), (cab_x(z2), y2 - 0.1, z2 + 0.05), 0.24, 0.6, iron, tones=[1.15, 1.15])
    # the flap over the passenger
    f = Frame(V((3.7, roof_y(6.0), 6.0)) + out * 0.54, out, (0, -1, 2.2))
    plate(x, [f.p(*q) for q in ((-2.3, -1.9), (2.3, -1.9), (2.3, 1.9), (-2.3, 1.9))], out, 0.24, brown, 1.1)
    for u in (-1.4, 1.4):
        x.box(f, 0.7, 2.0, 0.14, iron, 0.0, z=0.24, u=u, v=-1.3, tone=1.1)
        x.turned(f.p(u - 0.6, -2.05, 0.2), f.across, [(0, 0.24), (1.2, 0.24)], raw, 6)
    x.pipe([f.p(-0.7, 1.1, 0.2), f.p(-0.7, 1.1, 0.75), f.p(0.7, 1.1, 0.75), f.p(0.7, 1.1, 0.2)], 0.14, raw, 6, 0.25, 1)
    # behind the riders, on the hoop over the tanks, with an opening for the steam's valve
    for s in (-1, 1):
        plate(x, [(s * u, y, hoop_z(y) + RAIL) for u, y in ((1.5, 7.2), (7.5, 7.2), (7.5, 11.0), (6.2, 12.3), (1.5, 12.3))], (0, 0, 1), 0.2, plain)
        for y in (7.8, 10.4):
            clip(x, m, (s * WIDE, y, hoop_z(y)), (0, 1, -LEAN), RAIL)
            x.bolt((s * 7.1, y, hoop_z(y) + RAIL + 0.2), "+z", raw, 0.24, 0.16)
    plate(x, [(u, y, hoop_z(y) + RAIL + 0.21) for u, y in ((-2.1, 11.2), (2.1, 11.2), (2.1, 12.2), (-2.1, 12.2))], (0, 0, 1), 0.2, brown, edge=0.4)
    # behind the boiler, on two irons in the second hoop, lugs on its legs
    z = BACK + RAIL
    plate(x, [(u, y, z) for u, y in ((-6.8, 4.5), (6.8, 4.5), (6.8, 10.8), (5.1, 12.5), (-5.1, 12.5), (-6.8, 10.8))], (0, 0, -1), 0.26, plain, 0.95)
    for u in (-3.4, 3.4):
        x.bar((u, REST - 0.2, z + 0.1), (u, CROWN + 0.2, z + 0.1), 0.9, 0.2, iron, (0, 0, 1))
        clip(x, m, (u, CROWN, BACK), "+x", RAIL)
        clip(x, m, (u, REST, BACK), "+x", THIN)
        rivets(x, m, (u, 4.6, z - 0.26), (u, 12.4, z - 0.26), 5, "-z")
    for s in (-1, 1):
        for y in (5.6, 9.8):
            x.bar((s * 5.7, y, z - 0.35), (s * 7.05, y, z - 0.35), 0.9, 0.18, iron, (0, 0, 1), tones=[1.1, 1.0])
            x.bolt((s * 6.1, y, z - 0.44), "-z", raw, 0.26, 0.2)
    for s in (-1, 1):
        o, at = V((s, 0, 0)), lambda q, w=0.0: V((s * (cab_x(q[0]) + w), q[1], q[0]))
        # the wall: by the door, and ahead of it bent inwards along the rails, cut out for the turned wheel
        plate(x, [at(q) for q in ((hoop_z(LOW) - 0.5, LOW + 0.6), (BEND, LOW + 0.6), (BEND, roof_y(BEND) - 0.02), (z3, y3 - 0.02), (hoop_z(y3) - 0.4, y3 - 0.7))], o, 0.24, plain, 0.86)
        plate(x, [at(q) for q in ((BEND, LOW + 0.6), (10.4, LOW + 0.7), (13.1, 1.5), (z0, y0), (z1, y1), (z2, y2 - 0.02), (BEND, roof_y(BEND) - 0.02))], (s, 0, CAB_IN), 0.24, plain, 0.92)
        x.bar(at((BEND, LOW + 0.6), 0.14), at((BEND, roof_y(BEND) - 0.1), 0.14), 0.7, 0.34, iron, o, tones=[1.0, 1.1])
        # the door
        d = lambda z, y, w=0.24: at((z, y), w)
        a, b, low, top = 1.0, 7.5, LOW + 1.1, 0.95
        plate(x, [d(a, low), d(b - 0.8, low), d(b, low + 1.0), d(b, roof_y(b) - top), d(a, roof_y(a) - top)], o, 0.26, brown)
        for y in (0.6, 6.4):                                                  # hinges ahead
            x.turned(d(b + 0.35, y - 0.6, 0.55), "+y", [(0, 0.3), (1.2, 0.3)], raw, 7)
            x.bar(d(b + 0.3, y, 0.6), d(b - 3.0, y, 0.6), 0.75, 0.18, iron, o, tones=[1.1, 1.0])
            rivets(x, m, d(b - 0.4, y, 0.69), d(b - 2.9, y, 0.69), 3, o)
        x.pipe([d(1.9, 3.7, 0.45), d(1.9, 3.7, 1.05), d(1.9, 5.3, 1.05), d(1.9, 5.3, 0.45)], 0.17, raw, 6, 0.3, 2)       # its handle
        f = Frame(d(5.5, 8.6, 0.5), o)                                       # its own slot under a flap
        x.rect(f, 2.9, 0.75, [(0.0, 0.34), (0.16, 0.3), (0.16, 0.0), (0.03, 0.0)], iron, 0.16, 1, (False, False), tones=[1.0, 1.25, 1.1, 0.5])
        x.rect(f, 2.9, 0.75, [(0.02, 0.0), (0.04, 0.0)], m["hole"], 0.16, 1, tones=[0.3, 0.3])
        x.bar(f.p(-1.6, 0.45, 0.32), f.p(1.6, 0.45, 0.32), 0.62, 0.14, iron, o * 0.6 + V((0, 1, 0)), tones=[1.15, 1.15])
        # at the nose's side, cut out over the spring
        at = lambda z, y, w=0.62: V((s * (gauge(z) + w), y, z))
        plate(x, [at(*q) for q in ((13.4, -1.5), (15.2, -1.5), (15.6, -0.35), (17.2, -0.35), (17.6, -1.5), (19.6, -1.5), (19.05, 1.2), (13.4, 3.4))], (s, 0, SLOPE), 0.22, brown, edge=0.5)
        for z, y in ((14.0, 2.5), (14.0, -0.6), (18.7, 0.8), (18.9, -0.8)):
            x.bolt(at(z, y, 0.86), (s, 0, SLOPE), raw, 0.28, 0.2)
        # round the boiler's end from hoop to hoop, the upper plate over the lower one
        line = lambda e, y: [V((s * u, y, z)) for u, z in casing(e)]
        for (e, foot), (g, top), mat in (((0.0, 3.15), (0.0, 7.5), brown), ((0.27, 7.0), (-1.35, 11.3), plain)):
            low, high = line(e, foot), line(g, top)
            for i, n in enumerate((2, 4, 2)):
                a, b, c, d = low[i], low[i + 1], high[i + 1], high[i]
                way = (b - a).cross(d - a).normalized() * s
                plate(x, [p - way * 0.24 for p in (a, b, c, d)], way, 0.24, mat)
                if e:
                    rivets(x, m, a.lerp(d, 0.06).lerp(b, 0.05), b.lerp(c, 0.06).lerp(a, 0.05), n, way)
                if i != 1:
                    p, q = (a.lerp(d, 0.5), b.lerp(c, 0.5)) if i == 0 else (b.lerp(c, 0.5), a.lerp(d, 0.5))
                    x.bolt(p.lerp(q, 0.1), way, raw, 0.3, 0.2)
        # before the engine, from the rail to the bearer; clamped round both
        a, b, w = -0.75, BACK - 0.4, s * CAB
        plate(x, [(w, LOW + 0.6, a), (w, LOW + 0.6, b), (w, BEAR + 0.6, b), (w, BEAR + 0.6, a - 0.25)], o, 0.24, plain, 1.05)
        for q in (-1.2, -4.0, -8.6, -11.35):
            for y in (LOW, BEAR):
                clip(x, m, (s * WIDE, y, q), "+z", RAIL)
            x.bolt((w + s * 0.24, BEAR, q), o, raw, 0.28, 0.2)
        for a, b in ((-1.7, -3.7), (-8.9, -11.1)) if s < 0 else ((-1.7, -6.0), (-6.9, -11.1)):       # louvres
            for y in (-0.9, 0.2, 1.3):
                x.bar((w + s * 0.25, y - 0.2, a), (w + s * 0.25, y - 0.2, b), 0.46, 0.08, m["hole"], o, tones=[0.4, 0.4])
                x.bar((w + s * 0.38, y + 0.08, a + 0.1), (w + s * 0.38, y + 0.08, b - 0.1), 0.62, 0.14, plain, (s * 0.85, 0.5, 0), tones=[1.25, 1.25])
        if s < 0:                                                             # the door before the fire's
            d = lambda z, y, e=0.24: V((w - e, y, z))
            plate(x, [d(*q) for q in ((-4.3, -1.55), (-8.1, -1.55), (-8.1, 1.65), (-4.3, 1.65))], o, 0.22, brown, edge=0.6)
            for y in (-0.95, 1.05):
                x.turned(d(-4.05, y - 0.45, 0.42), "+y", [(0, 0.24), (0.9, 0.24)], raw, 7)
                x.bar(d(-4.1, y, 0.52), d(-6.2, y, 0.52), 0.6, 0.14, iron, o, tones=[1.1, 1.0])
                rivets(x, m, d(-4.4, y, 0.59), d(-6.1, y, 0.59), 2, o)
            x.pipe([d(-7.5, -0.5, 0.42), d(-7.5, -0.5, 0.95), d(-7.5, 0.7, 0.95), d(-7.5, 0.7, 0.42)], 0.14, raw, 6, 0.25, 2)
    # before the front hoop
    lean = V((0, FACE_TOP - LOW, -0.8)).normalized()
    out = V((1, 0, 0)).cross(lean)
    f = Frame(V((0, 0.2, FACE - 0.8 * (0.2 - LOW) / (FACE_TOP - LOW))) + out * 0.62, out, lean)
    plate(x, [f.p(*q) for q in ((-4.4, -2.0), (4.4, -2.0), (4.6, 1.5), (3.6, 2.35), (-3.6, 2.35), (-4.6, 1.5))], out, 0.26, brown)
    for u in (-2.6, 2.6):
        flat(x, [f.p(u, *q) for q in ((-2.5, 0.34), (2.35, 0.34), (2.55, 0.1), (2.55, -0.8), (2.4, -1.15))], 0.8, 0.16, iron, tone=1.1)
        clip(x, m, (u, LOW + 0.05, BUMPER), "+x", 0.62)
        x.bar((u, LOW + 0.65, BUMPER - 0.2), f.p(u, -1.9, 0.4), 0.8, 0.2, iron, out)
        rivets(x, m, f.p(u, -1.6, 0.42), f.p(u, 2.0, 0.42), 3, out)
    return [x.done()]


def skirts(m):
    """The armour plates' covers over the rear wheels, corrugated iron hung on their edges before the tyre: a part of its own, as paddle and balloon tires
    leave no room for it. Each lies on two bent tubes, from the second hoop's leg and from the stay's foot, clear of the off-road tyre with the springs
    pressed home and of the flanges on the left stay."""
    x = Mould("skirts")
    for s in (-1, 1):
        fold(x, [V((s * 11.05, y, z)) for y, z in ((-0.1, -12.3), (2.25, -14.8), (2.25, -19.6), (-0.1, -22.1))], (s, 0, 0), 4.7, 0.22, m["plain"])
        clip(x, m, (s * WIDE, 1.2, BACK), "+y", RAIL)
        tube(x, m, [(s * WIDE, 1.2, BACK), (s * (WIDE + 0.45), 1.7, -14.9), (s * 12.7, 1.7, -14.9)], 0.3, 0.8)
        tube(x, m, [(s * WIDE, stay(-20.2), -20.2), (s * (WIDE + 0.45), 1.7, -19.5), (s * 12.7, 1.7, -19.5)], 0.3, 0.8)
        for q in (-14.9, -19.5):
            for u in (9.2, 12.0):
                x.rivet((s * u, 2.26, q), "+y", m["raw"], 0.26, 1.15)
        f = Frame((s * 12.9, 0, REAR[2]), (s, 0, 0))
        wk._corrugated(x, f, 9.2, 5.0, m["sheet"], top=lambda u: 1.98 - max(0.0, abs(u) - 2.4) * 0.94, low=lambda u: -2.7 + max(0.0, abs(u) - 2.8) * 0.75)
        for u in (-2.0, 2.0):
            x.box(f, 0.8, 1.2, 0.16, m["iron"], 0.0, z=0.42, u=u, v=1.6, tone=1.1)
            x.rivet(f.p(u, 1.3, 0.58), f.out, m["raw"], 0.26, 1.15)
    return [x.done()]
