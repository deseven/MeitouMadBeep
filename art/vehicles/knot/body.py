"""The Knot's nose, helm and floor, its axles, lamps and small things."""
import math

from mathutils import noise

from kits import rigkit as wk
from kits.rigkit import V, Frame, lever, Mould, seat
from poses.riders import wheel
from vehicles.knot.form import (AXLE_Y, BAY, BAY_Z, BEND, BUMPER, DASH, DASH_TOP, FACE, FACE_TOP, FLOOR, FRONT, HOOP, LAMP, LOW, REAR, SEAT_X, SEAT_Y, SEAT_Z, TAIL, WIDE,
                                flat, gauge, hoop_z, tube)
from vehicles.knot.works import skin


def nose(m):
    """The short nose over the front axle and the feet: a sheet let in between the two hoops and the tubes that join them, a piece of another one over a hole in
    it; behind it the sheet before the riders' feet with the pedals and the wheel's column in it."""
    x, t = Mould("nose"), 0.16
    seed = wk.RNG.uniform(0, 50)
    dent = lambda p, k: 0.34 * noise.noise(V((p.x / 3.0 + seed, p.y / 3.0, p.z / 3.0))) * min(1.0, 7 * k * (1 - k))
    us, ks = range(-4, 5), (0.0, 0.16, 0.32, 0.5, 0.68, 0.84, 1.0)
    rings = []
    for k in ks:
        e = {u: 0.1 + dent(skin(k, 0, u), k) * (abs(u) < 4) for u in us}
        rings.append([skin(k, e[u] + t, u) for u in us] + [skin(k, e[u], u) for u in reversed(us)])
    n = len(us)
    x.loft(rings, m["plain"], tones=[0.9, 1.0, 1.04, 0.97, 1.03, 1.0, 0.95], points=[0.9] + [1.0] * (n - 2) + [0.9] + [0.7] * n)
    # the patch, a little askew, before the driver
    rows, cols = (0.42, 0.62, 0.86), (-3.5, -2.5, -1.4, -0.35)

    def over(k, u, e):                                                       # a point of the skin between its corners
        i = math.floor(u)
        return skin(k, e, i).lerp(skin(k, e, i + 1), u - i)
    lift = lambda k, u: 0.1 + t + max(0.04, dent(over(k, u, 0), k) + 0.05)
    x.loft([[over(k + 0.02 * (u + 2), u, lift(k, u) + 0.12) for u in cols] + [over(k + 0.02 * (u + 2), u, lift(k, u) - 0.1) for u in reversed(cols)] for k in rows], m["accent"], points=[1.2, 1.0, 1.0, 1.2] + [0.8] * 4)
    for k in (rows[0] + 0.05, rows[-1] - 0.06):
        for u in (-3.2, -1.95, -0.65):
            p = over(k + 0.02 * (u + 2), u, lift(k, u) + 0.11)
            x.bolt(p, p - over(k + 0.02 * (u + 2), u, -1.0), m["raw"], 0.2, 0.11)
    for s in (-1, 1):                                                         # bolted to lugs on the tubes
        for k in (0.12, 0.5, 0.88):
            p = over(k, s * 3.35, 0.1 + t)
            x.bolt(p, p - over(k, s * 3.35, -1.0), m["raw"], 0.22, 0.12)
    # the side before the passenger: a sheet of another sort let in between the hoops and the tube, cut out over the spring
    ks, lows = (0.0, 0.18, 0.35, 0.42, 0.54, 0.66, 0.73, 0.87, 1.0), (-1.95, -1.9, -1.8, -0.55, -0.3, -0.55, -1.55, -1.6, -1.6)
    rings = []
    for k, low in zip(ks, lows):
        z = lambda y: DASH + (FACE - 0.8 * (y - LOW) / (FACE_TOP - LOW) - DASH) * k
        side = lambda e: [skin(k, e + dent(skin(k, 0, u), k) * 0.6, u) for u in (4, 5, 6)] + [V((gauge(DASH) + (gauge(FACE) - gauge(DASH)) * k + e, y, z(y))) for y in ((low + skin(k, 0, 6).y) / 2, low)]
        rings.append(side(0.07) + side(-0.07)[::-1])
    x.loft(rings, m["sheet"], points=[0.8, 1.0, 1.0, 1.0, 1.25, 1.2, 0.7, 0.7, 0.7, 0.7])
    # the sheet before the feet, on the front of the dash hoop
    half, top, z = gauge(DASH) - 0.1, DASH_TOP - 0.1, DASH + 0.42
    shape = [(-half, FLOOR), (half, FLOOR), (half, top - 1.8), (half - 0.55, top - 0.55), (half - 1.8, top), (1.8 - half, top), (0.55 - half, top - 0.55), (-half, top - 1.8)]
    x.loft([[V((a, b, z + e)) for a, b in shape] for e in (0.0, 0.15)], m["brown"], tones=[1.0, 1.0])
    for b in (0.2, 2.6):                                                      # two folds stiffen it
        x.bar((-half + 0.5, b, z), (half - 0.5, b, z), 0.5, 0.34, m["brown"], tones=[1.05, 1.05])
    for u in (-4.6, -2.7):
        x.bar((u, 0.7, z), (u, -0.75, z - 0.55), 0.3, 0.26, m["raw"])
        x.box(Frame((u, -0.75, z - 0.5), (0, 0.35, -1), "+y"), 1.1, 1.3, 0.2, m["iron"], 0.0, tone=1.2)
    return [x.done()]


def helm(m):
    """The driver's wheel: a rim of thin pipe in a wrap of hide on three flat spokes."""
    x, r = Mould("helm"), 1.8
    hub, n, up = (V(q) for q in wheel((-SEAT_X, SEAT_Y, SEAT_Z), r))
    side = up.cross(n)
    way = lambda a: side * math.cos(a) + up * math.sin(a)
    rings = [[hub + way(math.tau * i / 16) * (r + 0.2 * math.cos(b)) + n * 0.2 * math.sin(b) for b in (math.tau * j / 6 for j in range(6))] for i in range(16)]
    x.loft(rings + [rings[0]], m["hide"], (False, False), tones=[0.9 * wk._off(0.14) for _ in range(16)] + [0.9])
    for a in (-90, 30, 150):
        o = way(math.radians(a))
        x.bar(hub - n * 0.12, hub + o * (r - 0.1), 0.5, 0.14, m["iron"], n, (False, False), tones=[1.0, 1.1])
    x.turned(hub - n * 0.35, n, [(0, 0.5), (0.4, 0.5), (0.5, 0.3)], m["iron"], 8, tones=[0.9, 1.2, 1.2])
    reach = (hub.z - DASH - 0.5) / n.z
    x.pipe([hub - n * reach, hub - n * 0.3], 0.26, m["raw"], 6, tones=[0.8, 1.0])
    x.turned(hub - n * (reach - 0.05), n, [(0, 0.75), (0.3, 0.75), (0.35, 0.4)], m["iron"], 8, tones=[0.8, 1.2, 1.1])
    return [x.done()]


def grate(x, m, f, w, l, high=0.8, pitch=0.86):
    """A panel of platform grating, its top on the frame f, w across and l along: flat bars on edge in a rim of flat iron, thin rods across them; one sees
    through."""
    mat, n, k = m["deck"], max(2, round(w / pitch)), max(2, round(l / 1.9))
    for i in range(1, n):
        a = w * (i / n - 0.5)
        x.loft([[f.p(a + u, b, d) for u, d in ((-0.12, -0.55), (-0.12, -0.04), (0.12, -0.04), (0.12, -0.55))] for b in (0.1 - l / 2, l / 2 - 0.1)], mat, (False, False), points=[0.5, 1.25, 1.25, 0.5], skip=(3,), shade=wk._off(0.14))
    for i in range(1, k):
        b = l * (i / k - 0.5)
        x.loft([[f.p(a, b + u, d) for u, d in ((-0.1, -0.25), (-0.1, -0.06), (0.1, -0.06), (0.1, -0.25))] for a in (0.1 - w / 2, w / 2 - 0.1)], mat, (False, False), points=[0.6, 1.1, 1.1, 0.6], skip=(3,))
    for s in (-1, 1):
        x.loft([[f.p(s * (w / 2 - u), b, d) for u, d in ((0, -high), (0, 0), (0.26, 0), (0.26, -high))] for b in (-l / 2, l / 2)], m["iron"], points=[0.8, 1.3, 1.3, 0.8])
        x.loft([[f.p(a, s * (l / 2 - u), d) for u, d in ((0, -high), (0, -0.01), (0.26, -0.01), (0.26, -high))] for a in (0.26 - w / 2, w / 2 - 0.26)], m["iron"], (False, False), points=[0.8, 1.3, 1.3, 0.8])


def floor(m):
    """Gratings between the rails and over the bay, there with a folded sheet over the chain's case between them, the seats, sheet at the riders' hips."""
    parts, g = [], Mould("gratings")
    grate(g, m, Frame((0, FLOOR, (BEND + DASH + 0.15) / 2), "+y"), 11.76, DASH - BEND - 1.05)
    for s in (-1, 1):
        for w, z0, z1, y, gap in ((6.87, HOOP + 0.95, BEND - 0.4, FLOOR, 0.03), (6.3, TAIL + 0.55, BAY_Z - 0.75, BAY, 0.58)):
            grate(g, m, Frame((s * (w / 2 + gap), y, (z0 + z1) / 2), "+y"), w, z1 - z0, 0.8 if y == FLOOR else 0.98)
    parts.append(g.done())
    for s in (-1, 1):
        parts += seat(f"seat{s}", dict(m, leather=m["hide"]), (s * SEAT_X, SEAT_Y, SEAT_Z), floor=FLOOR, mat=m["iron"])
    x = Mould("sheets")
    for s, mat in ((-1, m["brown"]), (1, m["plain"])):
        shape = [(HOOP + 0.3, LOW + 0.3), (hoop_z(2.6) + 0.35, 2.55), (4.6, 2.12), (5.5, 1.35), (7.1, LOW + 0.3)]
        x.loft([[V((s * (6.94 + e), y, z)) for z, y in shape] for e in (0.0, 0.16)], mat, tones=[1.0, 1.0])
    # the lid over the chain's case, higher where that comes up to it
    lid = ((BAY_Z - 0.7, 0.36), (BAY_Z - 2.0, 0.36), (BAY_Z - 4.0, 0.14), (TAIL + 0.6, 0.14))
    x.loft([[V((u, BAY + e * k, z)) for u, k in ((-0.95, 0.12), (-0.72, 1), (0.72, 1), (0.95, 0.12), (0.95, 0.0), (-0.95, 0.0))] for z, e in lid], m["plain"], points=[1.2, 1.1, 1.1, 1.2, 0.8, 0.8])
    return parts + [x.done()]


# --- what carries it --------------------------------------------------------------------------------------------------------------------------

def leaves(x, m, line, w, side, n=4, t=0.3):
    """A pack of n leaf springs, the longest one along line, each other one shorter and below it; w wide along side."""
    pts, side = [V(p) for p in line], V(side)
    for k in range(n):
        long, path = 1 - 0.24 * k, []
        for i in range(9):
            q = (0.5 + (i / 8 - 0.5) * long) * (len(pts) - 1)
            j = min(int(q), len(pts) - 2)
            path.append(pts[j].lerp(pts[j + 1], q - j) - V((0, k * (t + 0.06), 0)))
        x.loft([[p + side * a * w / 2 + V((0, b * t / 2, 0)) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for p in path], m["iron"], shade=(1.35, 0.85, 1.2, 0.8, 1.1)[k], points=[0.55, 1.35, 1.35, 0.55])


def axles(m):
    """In front a forged beam under one pack of leaves that lies across the rails on a tube of its own, the wheels' upright pins at its ends; behind a cast
    casing on two packs under the bay."""
    x, (hx, hy, hz), pin = Mould("axles"), FRONT, 8.3
    for a, b in ((-pin, 0), (0, pin)):
        x.bar((a, -4.95, hz), (b, -4.95, hz), 0.8, 0.85, m["iron"], tones=[1.0, 1.0])
    seat_y = LOW + 0.55 + 0.5                                                 # the tube's top
    leaves(x, m, [(pin * k, seat_y + 1.3 - 3.1 * k * k, hz) for k in (i / 6 - 1 for i in range(13))], 1.35, (0, 0, 1), 4)
    for u in (-0.9, 0.9):
        x.bar((u, seat_y + 1.6, hz - 1.0), (u, seat_y + 1.6, hz + 1.0), 0.45, 0.3, m["raw"])
        for k in (-1, 1):
            x.bar((u, seat_y - 1.05, hz + 0.85 * k), (u, seat_y + 1.75, hz + 0.85 * k), 0.3, 0.3, m["raw"], "+z")
        x.bar((u, seat_y - 1.05, hz - 1.1), (u, seat_y - 1.05, hz + 1.1), 0.6, 0.2, m["iron"])
    for s in (-1, 1):
        x.turned((s * pin, -4.8, hz), "+y", [(-1.35, 0.65), (-1.25, 0.95), (1.2, 0.95), (1.3, 0.65), (1.8, 0.5)], m["iron"], 10, tones=[0.8, 1.0, 1.25, 1.0, 1.2])
        x.turned((s * pin, hy, hz), (s, 0, 0), [(0.5, 0.8), (1.6, 0.65)], m["raw"], 8)
        for k in (-0.8, 0.8):                                                 # the shackles
            x.bar((s * pin, -3.3, hz + k), (s * (pin - 0.1), seat_y - 1.6, hz + k), 0.5, 0.22, m["raw"], "+z")
        x.pipe([(s * (pin - 1.6), -5.2, hz - 0.4), (s * (gauge(8.6) - 0.1), LOW - 0.5, 8.6)], 0.3, m["iron"], 6)      # the stays that keep the beam square
        x.bar((s * pin, -4.85, hz - 0.5), (s * (pin - 1.2), -4.85, hz - 1.9), 0.6, 0.4, m["iron"])
    x.pipe([(1.2 - pin, -4.85, hz - 1.9), (pin - 1.2, -4.85, hz - 1.9)], 0.26, m["raw"], 6)
    hx, hy, hz = REAR
    x.turned((0, AXLE_Y + 0.1, hz), "+x", [(-7.9, 0.7), (-1.9, 0.85), (1.9, 0.85), (7.9, 0.7)], m["iron"], 12)
    x.turned((0, AXLE_Y + 0.1, hz), "+x", [(-1.7, 0.9), (-1.3, 1.4), (1.3, 1.4), (1.7, 0.9)], m["iron"], 12, tones=[0.8, 1.15, 1.15, 0.8])
    for s in (-1, 1):
        x.turned((s * 7.9, AXLE_Y + 0.2, hz), (s, 0, 0), [(-0.9, 0.9), (-0.8, 1.6), (0.2, 1.6), (0.3, 1.2)], m["flange"], 14, tones=[0.7, 1.1, 1.2, 0.9])
        span = [BAY_Z - 0.4 + (TAIL - BAY_Z + 0.8) * i / 10 for i in range(11)]
        leaves(x, m, [(s * 6.1, -2.95 + 0.5 * ((z - hz) / 4.9) ** 2, z) for z in span], 1.2, (1, 0, 0), 3, 0.26)
        for k in (-0.7, 0.7):
            x.bar((s * 6.1 - 0.85, -2.7, hz + k), (s * 6.1 + 0.85, -2.7, hz + k), 0.35, 0.26, m["raw"])
            for e in (-0.75, 0.75):
                x.bar((s * 6.1 + e, -2.6, hz + k), (s * 6.1 + e, -5.2, hz + k), 0.26, 0.26, m["raw"], "+z")
        x.box(Frame((s * 6.1, -5.25, hz), "+y", "+z"), 2.0, 2.0, 0.3, m["iron"], 0.0)
    return [x.done()]


# --- the rest ---------------------------------------------------------------------------------------------------------------------------------

def headlamp(x, m, at, along, r=1.12):
    """A round tractor's lamp, the middle of its glass at at."""
    f = Frame(at, along)
    x.turned(f.at, f.out, [(-1.95, 0.3), (-1.9, 0.44), (-1.45, 0.86), (-0.75, r * 0.98), (-0.2, r), (-0.18, r + 0.14), (0.08, r + 0.14), (0.14, r + 0.03), (0.0, r - 0.1)], m["iron"], 14, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.1, 1.05, 0.9, 1.25, 1.5, 1.4, 0.6], caps_mat=(None, m["lamp"]))


def details(m):
    x, ahead = Mould("bits"), V((0, 0, 1))
    for s in (-1, 1):
        # the lamps, each on a bracket on the front hoop's leg
        headlamp(x, m, (s * LAMP.x, LAMP.y, LAMP.z), (0, -0.06, 1))
        low = LAMP.y - 1.45
        leg = V((s * gauge(FACE), low, FACE - 0.8 * (low - LOW) / (FACE_TOP - LOW)))
        x.bar(leg, (s * (LAMP.x + 0.45), low, LAMP.z - 0.85), 0.9, 0.26, m["iron"], tones=[0.9, 1.15])
        x.turned((s * LAMP.x, low, LAMP.z - 0.85), "+y", [(0, 0.3), (0.55, 0.3)], m["raw"], 6)
        # a loop of pipe under each rail to step on
        tube(x, m, [(s * gauge(10.9), LOW, 10.9), (s * 7.9, -5.0, 10.6), (s * 8.2, -5.0, 7.6), (s * WIDE, LOW, 7.2)], 0.34, 0.9, m["flange"], 8, 1.2)
    # an eye to tow it by
    p = V((0.6, LOW + 0.05, BUMPER + 0.62))
    x.turned(p + V((0, 0, 0.3)), "+x", [(-0.17, 0.36), (-0.17, 0.78), (0.17, 0.78), (0.17, 0.36), (-0.17, 0.36)], m["iron"], 10, (False, False), tones=[0.7, 1.2, 1.25, 0.9, 0.7])
    # The hose the water is taken in with, three turns of it strapped on the nose before the passenger.
    a, b, c = skin(0.2, 0.3, 2), skin(0.75, 0.3, 2), skin(0.2, 0.3, 0)
    d = (b - a).normalized()
    side = (a - c - d * (a - c).dot(d)).normalized()
    out = d.cross(side)
    out = out if out.y > 0 else -out
    mid, r, n = skin(0.47, 0.33, 1), 0.33, 22
    line = []
    for i in range(3 * n + 6):
        q, turn = math.tau * i / n + 3.5, i / n
        rad = 1.95 - 0.34 * (turn if turn < 2 else 4 - turn) * 0.9 + 0.07 * math.sin(i * 1.3)
        line.append(mid + side * math.cos(q) * rad * 1.08 + d * math.sin(q) * rad + out * (0.05 + (0.0 if turn < 1.9 else min(1.0, (turn - 1.9) * 3) * 0.52)))
    line.append(line[-1] + (line[-1] - line[-2]) * 1.2 + side * 0.25)
    rings, _ = wk._sweep(line, [r] * len(line), 8)
    x.loft(rings, m["oil"], tones=[1.5 * wk._off(0.14) for _ in line])
    x.turned(line[-1], line[-1] - line[-2], [(-0.2, r + 0.1), (0.9, r + 0.1), (0.95, r * 0.6), (1.9, r * 0.45)], m["raw"], 7, tones=[0.9, 1.2, 1.0, 1.2])
    for q in (0.6, 0.6 + math.pi):
        o = side * math.cos(q) + d * math.sin(q)
        p = mid + o * 1.7
        flat(x, [p - o * 0.85, p - o * 0.75 + out * 0.75, p + out * 1.0, p + o * 0.75 + out * 0.75, p + o * 0.85], 0.55, 0.12, m["hide"], o.cross(out), tone=1.2)
    return [x.done()] + lever("lever", m, (0, FLOOR - 0.1, 7.6), (0, 4.6, -0.9))
