"""What the Bear runs on: the belt, its wheels, rollers and links."""
import math

from kits.bargekit import V, _off, Frame, Mould
from vehicles.bear.form import BELT_HALF, FOOT, IDLER, ROAD_Y, ROADS, ROLLER_R, ROLLERS, SOLE, SPROCKET, TRACK_X, UNDER, slab


def belt(wheels, n):
    """The line the game runs a belt along (the framework's TrackBelt): round wheels [(z, y, radius)] in the code's order. Its length, and its n links' places at rest
    [(z, y, the outside's z, the outside's y)]."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(wheels, wheels[1:] + wheels[:1])) < 0:
        wheels = wheels[::-1]
    count, runs, length, places = len(wheels), [], 0.0, []

    def outside(a, b):
        apart = math.dist(a[:2], b[:2])
        dz, dy, lean = (b[0] - a[0]) / apart, (b[1] - a[1]) / apart, (a[2] - b[2]) / apart
        q = math.sqrt(1 - lean * lean)
        return dz * lean + dy * q, dy * lean - dz * q
    outs = [outside(wheels[i], wheels[(i + 1) % count]) for i in range(count)]
    for i, o in enumerate(outs):
        a, b, turn = wheels[i], wheels[(i + 1) % count], outs[(i + 1) % count]
        p, q = [(w[0] + o[0] * w[2], w[1] + o[1] * w[2]) for w in (a, b)]
        runs.append((length, math.dist(p, q), lambda s, p=p, q=q, o=o, l=math.dist(p, q): (p[0] + (q[0] - p[0]) * s / l, p[1] + (q[1] - p[1]) * s / l, *o)))
        length += math.dist(p, q)
        t0 = math.atan2(o[1], o[0])
        sweep = (math.atan2(turn[1], turn[0]) - t0) % math.tau
        if 0 < sweep <= 1.5 * math.pi:
            runs.append((length, sweep * b[2], lambda s, b=b, t0=t0: (b[0] + b[2] * math.cos(t0 + s / b[2]), b[1] + b[2] * math.sin(t0 + s / b[2]), math.cos(t0 + s / b[2]), math.sin(t0 + s / b[2]))))
            length += sweep * b[2]
    for i in range(n):
        s = i * length / n
        start, _, at = next(r for r in runs if s < r[0] + r[1])
        places.append(at(s - start))
    return length, places


def fulltrack(m, h):
    """The running gear's fixed parts, a side: outside the belt a girder of plate, a panel to a wheel with an arch over it, straps on its joints that go on up as the shelf's
    struts, its ends round the sprocket's and the idler's bearings; the axles, which stand in the tub's own sides."""
    x, trim, iron = Mould("gear"), m["trim"], m["iron"]
    back, top, pitch = TRACK_X + 2.05, -0.55, ROADS[0] - ROADS[1]
    for s in (-1, 1):
        at = lambda a, b, w: V((s * (back + w), b, a))
        arch = lambda z: [(z + a, b) for a, b in ((3.3, -6.7), (3.0, -5.2), (2.0, -4.15), (-2.0, -4.15), (-3.0, -5.2), (-3.3, -6.7))]
        round_ = lambda c, r, a0, a1, n=5: [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        for i, z in enumerate(ROADS):
            ahead, behind = z + pitch / 2 - 0.03, z - pitch / 2 + 0.03
            shape = [(ahead, top), (ahead, -6.7)] + arch(z) + [(behind, -6.7), (behind, top)]
            if z == ROADS[0]:                                       # up to the sprocket
                shape = round_(SPROCKET, 1.7, 80, -100) + [(24.6, -5.9), (22.9, -6.4)] + arch(z)[1:] + [(behind, -6.7), (behind, top), (25.0, top)]
            elif z == ROADS[-1]:                                    # and back to the idler
                shape = [(ahead, top), (ahead, -6.7)] + arch(z)[:-1] + [(z - 3.6, -5.7)] + round_(IDLER, 1.7, 280, 100) + [(-27.0, top)]
            slab(x, m, at, shape, 0.6, tone=1.12 * _off(0.05), edge=1.45)
        for z in [q + pitch / 2 for q in ROADS[1:]] + [24.9, -27.3]:
            lower = -6.3 if -26 < z < 24 else -3.6 if z > 0 else -2.6
            f = Frame((s * (back + 0.58), lower, z), (s, 0, 0), (0, 1, 0))
            x.box(f, 1.5, UNDER + 0.1 - lower, 0.42, trim, 0.12, (False, True), v=(UNDER + 0.1 - lower) / 2, tone=1.2)
            x.loft([[f.p(u, v - lower, w) for u, v in ((-1.9, UNDER + 0.15), (-1.9, 0.75), (-0.7, -0.35), (0.7, -0.35), (1.9, 0.75), (1.9, UNDER + 0.15))] for w in (0.02, 0.5)], trim, (False, True), shade=1.15)
            for y in ((lower + 0.7, -1.3) if lower > -5 else (-5.6, -3.4, -1.3)):
                x.bolt(f.p(0, y - lower, 0.42), (s, 0, 0), trim, 0.42, 0.36, 1.45)
        for (z, y), r in ((SPROCKET, 1.35), (IDLER, 1.25)):
            x.turned((s * (back + 0.5), y, z), (s, 0, 0), [(0, r), (0.5, r), (0.62, r * 0.86), (0.62, r * 0.55), (1.0, r * 0.5), (1.1, r * 0.3)], iron, 12, (False, True), tones=[0.8, 1.2, 1.45, 1.1, 1.3, 1.4])
            for i in range(5):
                a = math.tau * (i + 0.5) / 5
                x.bolt((s * (back + 1.1), y + math.cos(a) * r * 0.72, z + math.sin(a) * r * 0.72), (s, 0, 0), m["raw"], 0.2, 0.2, 1.2)
            x.turned((s * (FOOT - 0.2), y, z), (s, 0, 0), [(0, 2.3), (0.55, 2.3), (0.7, 1.0), (back - FOOT + 0.3, 1.0)], iron, 12, (False, False), tones=[0.9, 1.0, 0.9, 0.9])
        for z in ROADS:
            x.turned((s * (FOOT - 0.2), ROAD_Y, z), (s, 0, 0), [(0, 1.5), (0.5, 1.5), (0.6, 0.7), (4.6, 0.7)], iron, 9, (False, False), tones=[0.9, 1.0, 0.9, 0.9])
        for z, y in ROLLERS:
            x.turned((s * (FOOT - 0.2), y, z), (s, 0, 0), [(0, 0.4), (back - FOOT + 0.3, 0.4)], iron, 6, (False, False))
    return [x.done()]


def track_wheel(m, name, r, spokes, holes=0, start=0.0, teeth=0, sides=20):
    """A track's wheel round the origin, its axle along x, the same from both sides: two thick cast discs with a groove between them for the links' horns, a rim the belt has
    worn bright, ribs from hub to rim or holes between them; the sprocket's teeth from start round (radians from the top, forwards)."""
    x, mat, raw = Mould(name), m["cast"], m["worn"]
    tread = r if not teeth else r - 0.12
    for s in (-1, 1):
        x.turned((0, 0, 0), (s, 0, 0), [(0.42, r * 0.55), (0.42, tread), (1.55, tread), (1.75, tread - 0.2), (1.75, r * 0.82), (1.15, r * 0.76), (1.05, r * 0.44), (1.5, r * 0.38), (1.85, r * 0.27), (1.9, r * 0.12)], mat, sides, (False, True),
                 mats=[None, raw, raw] + [None] * 6, tones=[0.5, 0.75, 0.75, 1.3, 1.25, 0.75, 0.7, 1.1, 1.35, 1.25])
        for i in range(spokes):
            a = start + math.tau * i / spokes
            d = V((0, math.cos(a), math.sin(a)))
            x.bar(V((s * 1.15, 0, 0)) + d * r * 0.34, V((s * 1.25, 0, 0)) + d * r * 0.82, 0.62, 0.7, mat, (1, 0, 0), (False, False), tones=[1.25, 1.2], w1=0.9)
        for i in range(holes):
            a = start + math.tau * (i + 0.5) / holes
            x.turned((s * 1.0, math.cos(a) * r * 0.6, math.sin(a) * r * 0.6), (s, 0, 0), [(0, r * 0.13), (0.14, r * 0.13)], m["hole"], 7, (False, True), caps_tone=(1, 0.4))
        for i in range(teeth):                            # between the links, so that each one pushes
            a = start + math.tau * i / teeth
            d, t = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))
            x.loft([[V((s * px, 0, 0)) + d * q + t * e for q, e in ((r - 0.4, -0.62), (r + 0.1, -0.5), (r + 0.6, -0.2), (r + 0.6, 0.2), (r + 0.1, 0.5), (r - 0.4, 0.62))] for px in (0.7, 1.45)], mat, shade=1.15)
    x.turned((-0.5, 0, 0), "+x", [(0, r * 0.5), (1.0, r * 0.5)], mat, 12, (False, False), tones=[0.5, 0.5])
    return [x.done()]


def roller(m):
    x, r = Mould("roller"), ROLLER_R
    for s in (-1, 1):
        x.turned((0, 0, 0), (s, 0, 0), [(0.0, r * 0.5), (0.45, r * 0.5), (0.45, r), (1.6, r), (1.7, r * 0.8), (1.7, r * 0.3)], m["cast"], 10, (False, True), tones=[0.6, 0.6, 1.0, 1.2, 1.2, 1.0])
    return [x.done()]


def shoe(x, m, long, at, tone=1.0):
    """One link of the belt, long units from pin to pin; at: from its own place (its origin on the belt's line, the belt's inner face; its outer face towards y) to the game's:
    a broad flat cast shoe, a low grouser across it, a horn inside that runs between the wheels' discs, the pin's ends."""
    w, a = BELT_HALF, long / 2 - 0.09
    sole = [(-a, 0.0), (a, 0.0), (a, 0.40), (0.52, 0.44), (0.34, SOLE + 0.08), (-0.30, SOLE + 0.08), (-0.56, 0.44), (-a, 0.40)]
    x.loft([[at(px, y, z) for z, y in sole] for px in (-w, w)], m["steel"], side=[0.8, 1.05, 1.3, 1.5, 2.1, 1.5, 1.3, 1.05], shade=tone)
    x.loft([[at(px * k, y, pz * k) for px, pz in ((-0.28, -0.5), (0.28, -0.5), (0.28, 0.5), (-0.28, 0.5))] for k, y in ((1.0, 0.05), (0.45, -0.95))], m["steel"], (False, True), tones=[0.9, 1.4], shade=tone)
    for s in (-1, 1):
        x.loft([[at(s * px, 0.22 + u, long / 2 + v) for u, v in ((-0.26, 0), (0, 0.26), (0.26, 0), (0, -0.26))] for px in (w - 0.1, w + 0.16)], m["raw"], (False, True), tones=[0.9, 1.2])


def link(m, long):
    x = Mould("link")
    shoe(x, m, long, lambda *p: V(p))
    return [x.done()]
