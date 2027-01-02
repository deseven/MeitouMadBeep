"""The Furnace's barrel and what it lies on: frame, bed, front, guards, tail."""
import math

from mathutils import noise

from kits import dieselkit as wk
from kits.dieselkit import RNG, _off, beam, Frame, gauges, girder, Mould, search, shell
from vehicles.furnace.form import (BARREL, BED_BACK, BED_FRONT, BED_TOP, CHEST, FACE, FRONT, FUNNEL, FUNNEL_H, GIRDER_X, GIRDER_Y, LAMP, LID, LID_CHIPS, LID_R, PIPE_END,
                                   PIPE_X, REAR, RIM, SADDLES, SEAMS, STATIONS, TAIL_BIN, TAIL_TANK, V, WAIST, WHEEL_Y, Barrel, dish, filler, hand_wheel, heap, ringed)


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
