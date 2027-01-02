"""The pilot's place and the small things round it."""
import math

from kits.rigkit import bent, Frame, lever, Mould, roll, seat
from vehicles.well.form import FEET, KEEL, LEFT, NECK, R, SEAT, SHAFT, TREE, UP, V, chance, keel, m, mouth, run, uphill
from vehicles.well.stand import front_leg


def place():
    """A pipe chair between the front legs, its back's bow strapped to their roots, its front run down to a foot rail; on it the pedals, the stick with its two
    grips and, on the left, a small panel on a stalk; by the hip the lever that lifts."""
    chance(6, 940)
    x, s = Mould("place"), SEAT
    p = lambda u, v, w: s + V((u, v, w))
    hw = 2.3
    parts = seat("seat", m, s, floor=s.y + 2.7, width=5.0, height=6.2)
    run(x, bent([p(hw, 10.2, -1.64), p(hw, 11.7, -1.77), p(-hw, 11.7, -1.77), p(-hw, 10.2, -1.64)], 1.3, 4), 0.36, 7)
    for k in (-1, 1):
        run(x, bent([p(k * hw, 3.15, 4.45), p(k * hw, 3.15, 5.4), p(k * hw, -0.5, 7.0)], 0.9, 4), 0.33, 7)
        out = front_leg(FEET[0 if k > 0 else 1])[1]                            # a strap round the leg's root and the chair's back
        q = NECK + out * 5.35
        x.turned(q, out, [(-0.42, R), (-0.42, R + 0.17), (0.42, R + 0.17), (0.42, R)], m["frame"], 12, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        x.turned(p(k * hw, 7.75, -1.43), UP, [(-0.5, 0.4), (-0.5, 0.56), (0.5, 0.56), (0.5, 0.4)], m["frame"], 8, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        x.bar(p(k * 0.9, 2.75, -0.6), V((k * 0.9, SHAFT.y + 0.4, TREE + 1.5)), 0.5, 0.7, m["frame"], tones=[1.1, 1.0])       # the stay to the gear case
    # the rail, two pedals hinged on it
    rail_ = p(0, -0.55, 7.0)
    run(x, [rail_ - LEFT * 3.5, rail_, rail_ + LEFT * 3.5], 0.42, 8)
    for k in (-1, 1):
        mouth(x, rail_ + LEFT * k * 3.55, LEFT * k, 0.42)
        x.turned(rail_ + LEFT * k * 1.6, LEFT, [(-0.6, 0.42), (-0.6, 0.55), (0.6, 0.55), (0.6, 0.42)], m["raw"], 8, (False, False), tones=[0.8, 1.2, 1.2, 0.8])
        shape = [(-1.55, -0.02), (1.35, -0.02), (1.75, 0.38), (1.62, 0.5), (1.25, 0.16), (-1.55, 0.16)]
        x.loft([[rail_ + V((k * 1.6 + u, 0.4 + b, a - 0.35)) for a, b in shape] for u in (-0.8, 0.8)], m["frame"], points=[0.9, 0.9, 1.2, 1.5, 1.2, 1.3])
        for z in (-1.0, -0.1, 0.8):
            x.bar(rail_ + V((k * 1.6 - 0.7, 0.58, z - 0.3)), rail_ + V((k * 1.6 + 0.7, 0.58, z - 0.3)), 0.2, 0.12, m["raw"], tones=[1.2, 1.2])
    # the stick: up between the knees, a grip for each hand
    x.turned(rail_ + UP * 0.35, (0, 1, -0.1), [(0, 0.75), (0.2, 0.72), (0.45, 0.5), (0.95, 0.42), (1.1, 0.46), (1.3, 0.25)], m["hide"], 9, tones=[0.8, 1.2, 0.9, 1.1, 1.3, 1.0])
    head = p(0, 8.35, 4.62)
    run(x, bent([rail_ + UP * 0.9, p(0, 4.5, 6.25), head], 1.6, 3), 0.23, 7)
    x.turned(head, (0, 1, -0.4), [(-0.35, 0.3), (-0.2, 0.42), (0.25, 0.42), (0.4, 0.25)], m["raw"], 8, tones=[0.8, 1.1, 1.2, 1.1])
    for k in (-1, 1):
        low, top = p(k * 2.0, 8.92, 4.4), p(k * 0.7, 11.02, 5.36)
        run(x, bent([head, p(k * 2.15, 8.35, 4.25), low, top], [0.45, 0.2], 3), 0.19, 6, (True, True), m["raw"])
        d = top - low
        x.turned(low, d, [(0.12, 0.19), (0.18, 0.3), (d.length * 0.5, 0.27), (d.length - 0.05, 0.31), (d.length + 0.08, 0.16)], m["hide"], 7, tones=[0.8, 1.2, 1.0, 1.3, 1.2])
    # the panel: two gauges through a small plate
    f = Frame(p(4.1, 6.9, 6.9), V((-0.36, 0.5, -0.78)))
    run(x, bent([rail_ + LEFT * 2.75, p(4.1, 1.6, 7.6), f.p(0.1, -0.6, -0.1)], 1.4, 3), 0.24, 7)
    x.rect(f, 2.9, 1.9, [(-0.1, -0.06), (0.0, 0), (0.12, 0), (0.2, -0.06)], m["frame"], 0.8, 3, (True, True), tones=[0.8, 0.95, 1.0, 1.05], caps_tone=(0.9, 1.0))
    for u, v, big, a in ((-0.5, 0.06, 0.78, 0.7), (0.82, 0.12, 0.46, 2.3)):
        x.turned(f.p(u, v, 0.15), f.out, [(-0.85, big * 0.82), (-0.75, big * 0.95), (0.2, big * 0.95), (0.22, big * 1.08), (0.4, big * 1.06), (0.4, big * 0.86), (0.3, big * 0.84)], m["raw"], 12, (True, True), tones=[0.8, 1.0, 0.9, 1.2, 1.35, 1.1, 0.7], caps_mat=(None, m["paint"]), caps_tone=(1.0, 1.1))
        x.bar(f.p(u, v, 0.52), f.p(u + math.cos(a) * big * 0.62, v + math.sin(a) * big * 0.62, 0.52), 0.1, 0.05, m["hole"], f.out)
    x.turned(f.p(0.75, -0.62, 0.15), f.out, [(0, 0.16), (0.3, 0.13)], m["raw"], 6, tones=[1.0, 1.3])
    return parts + [x.done()] + lever("lift", m, p(2.95, 3.35, 0.1), (0.12, 3.1, 3.3))


def wrench(a, b, up, size=1.0):
    """A pipe wrench as long as a leg, from the end of its handle to its head, lying on its side with up out of it."""
    x, a, b = Mould("wrench"), V(a), V(b)
    d = (b - a).normalized()
    n = (V(up) - d * V(up).dot(d)).normalized()
    s, long = n.cross(d), (b - a).length / size
    def plate(shape, w0, w1, tones):
        x.loft([[a + (d * u + s * v + n * w) * size for u, v in shape] for w in (w0, w1)], m["raw"], points=tones)
    k = long - 7.0
    plate([(0, -0.5), (0.5, -0.62), (4.4 + k, -0.42), (4.7 + k, -0.95), (5.6 + k, -0.95), (5.7 + k, 0.95), (4.9 + k, 0.95), (4.3 + k, 0.42), (0.5, 0.62), (0, 0.5)], 0.0, 0.62, [1.2, 1.1, 0.9, 1.1, 1.1, 1.4, 1.4, 0.9, 1.1, 1.2])
    plate([(3.6 + k, -0.2), (7.0 + k, -0.2), (7.0 + k, 1.7), (6.3 + k, 1.7), (6.05 + k, 0.55), (3.6 + k, 0.5)], 0.12, 1.0, [0.9, 1.2, 1.4, 1.5, 1.0, 0.8])
    x.turned(a + (d * (3.95 + k) + n * 0.5 + s * 0.1) * size, d, [(0, 0.85 * size), (0.55 * size, 0.85 * size)], m["raw"], 8, tones=[0.7, 1.1])
    return [x.done()]


def things():
    """What the driller carries: the big wrench strapped on the tail between the finned pipes, the bedroll belted on the lying pipe between the column and the
    boiler."""
    over = lambda z, h: keel(z) + LEFT.cross(uphill(z)) * h
    parts, x = wrench(over(-22.6, 0.95) - LEFT * 0.1, over(-16.4, 0.95) - LEFT * 0.1, UP, 0.78), Mould("straps")
    for z in (-17.9, -20.9):
        q, d = over(z, 0.36), uphill(z)
        n = LEFT.cross(d)
        ring = [(math.cos(math.tau * i / 10), math.sin(math.tau * i / 10)) for i in range(10)]
        x.loft([[q + d * w + LEFT * u * (1.0 + e) + n * v * (1.34 + e) for u, v in ring] for w, e in ((-0.36, -0.1), (-0.3, 0.05), (0.3, 0.05), (0.36, -0.1))], m["hide"], (False, False), tones=[0.5, 0.8, 0.8, 0.5])
    c, big = V((0, KEEL + R + 0.85, 2.85)), 0.95
    for k in (-1, 1):
        def belt(w, e):
            top = [V((math.cos(q) * (big + e), c.y + math.sin(q) * (big + e), c.z + k * 1.45 + w)) for q in (math.pi * i / 6 for i in range(7))]
            return top + [V((math.cos(q) * (R + e), KEEL + math.sin(q) * (R + e), c.z + k * 1.45 + w)) for q in (math.pi * (1 + i / 6) for i in range(7))]
        x.loft([belt(w, e) for w, e in ((-0.36, -0.08), (-0.3, 0.09), (0.3, 0.09), (0.36, -0.08))], m["hide"], (False, False), tones=[0.5, 0.8, 0.8, 0.5])
    return parts + [x.done()] + roll("bedroll", m, c, "+z", 5.0, big, m["canvas"])
