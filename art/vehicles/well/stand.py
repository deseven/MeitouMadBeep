"""What the Well stands on and hangs on: the legs, the lying pipe with its cradle and condenser, the upright column."""
import math

from kits import rigkit as wk
from kits.rigkit import bent, bit, Frame, mark, Mould, reseed
from vehicles.well.form import (AHEAD, BALL, CROSS, FEET, FINS, HUB, KEEL, LEFT, LOG, LOG_R, LOG_X, NECK, PAN, R, SHAFT, SIZE, T, TAIL, TREE, UP, V, YOKE, chance, clip,
                                collar, cord, handwheel_, keel, m, run, uphill)


def foot(x, at, leg):
    """A round shoe under a ball at the leg's end: its rim is off the ground, so on a slope it doesn't dig in. leg: the way up the leg."""
    x.turned(at, UP, [(0, 0.7), (0.1, 1.35), (0.42, 2.0), (0.85, 2.3), (1.15, 2.3), (1.32, 2.05), (1.32, 1.35), (1.75, 1.3), (1.95, 1.05)], m["flange"], 14, (True, True), tones=[0.5, 0.6, 0.8, 1.2, 1.35, 1.15, 0.7, 1.15, 1.0])
    ball = at + UP * 2.3
    x.turned(ball, leg, [(-0.95, 0.4), (-0.6, 0.85), (0.0, 1.08), (0.55, 0.9), (0.75, 0.72)], m["raw"], 10, (False, False), tones=[0.6, 0.9, 1.15, 1.0, 0.7])
    x.turned(ball, leg, [(0.6, 0.95), (0.95, 1.12), (1.5, 1.12), (1.62, 0.8)], m["flange"], 10, (True, False), tones=[0.8, 1.2, 1.3, 0.9])
    return ball


def front_leg(f):
    """The way of a front leg's pipe from the casting to its shoe at f, bent at the knee; the directions of its two ends."""
    knee = NECK + V((f.x, 0, f.z - TREE)) * 0.68 + UP * 0.8
    out, down = (knee - NECK).normalized(), (f + UP * 2.3 - knee).normalized()
    return bent([NECK + out * 1.5, knee, f + UP * 2.3 - down * 0.9], 4.4, 6), out, down


def legs():
    x = Mould("legs")
    for f in FEET[:2]:
        way, out, down = front_leg(f)
        foot(x, f, -down)
        run(x, way, (R, 0.84))
        x.turned(NECK, out, [(1.2, 1.95), (2.1, 1.75), (2.9, 1.4), (3.3, R)], m["lead"], 12, (False, False), tones=[0.8, 1.0, 1.1, 0.9])     # the casting's branch
        collar(x, NECK + out * 3.75, out, R)
    f = FEET[2]
    top = V((0, KEEL, CROSS))
    down = (f + UP * 2.3 - top).normalized()
    ball = foot(x, f, -down)
    run(x, [top + down * 1.0, top + down * 5, ball - down * 0.9], (R, 0.84))
    x.turned(top, down, [(0.6, 1.55), (1.5, 1.5), (2.0, R)], m["lead"], 12, (False, False), tones=[0.8, 1.1, 0.9])
    collar(x, top + down * 2.5, down, R)
    return [x.done()]


# --- the lying pipe ---------------------------------------------------------------------------------------------------------------------------

def tail():
    x = Mould("tail")
    x.turned(NECK, -AHEAD, [(1.2, 1.95), (2.1, 1.75), (2.9, 1.4), (3.3, R)], m["lead"], 12, (False, False), tones=[0.8, 1.0, 1.1, 0.9])
    collar(x, (0, KEEL, TREE - 4.6), AHEAD, R)
    run(x, [(0, KEEL, TREE - 1.8), (0, KEEL, 2), (0, KEEL, -5), (0, KEEL, CROSS)], R)
    x.turned((0, KEEL, CROSS), AHEAD, [(-1.9, R), (-1.55, 1.4), (1.55, 1.4), (1.9, R)], m["lead"], 12, (False, False), tones=[0.8, 1.15, 1.1, 0.8])
    # behind the cross as drill pipe is: each length thinner, screwed into the last with a thick joint
    ends, thick = (CROSS - 1.0, -23.6, -31.2, TAIL.z), (0.92, 0.8, 0.68)
    for i, r in enumerate(thick):
        a, b = ends[i:i + 2]
        n = max(3, round((a - b) / 2.4))
        run(x, [keel(a + (b - a) * k / n) for k in range(n + 1)], r, 11)
        if i < 2:
            x.turned(keel(b), uphill(b), [(-1.5, r), (-1.1, r + 0.27), (-0.05, r + 0.27), (0.0, r + 0.15), (0.05, r + 0.24), (0.95, r + 0.24), (1.3, thick[i + 1])], m["raw"], 11, (False, False), tones=[0.8, 1.2, 1.0, 0.4, 1.0, 1.25, 0.8])
    # the small rotor's gear case, its shaft to the left, and the pipe's end behind it: a bit
    c, d = V((0, TAIL.y, TAIL.z)), uphill(TAIL.z + 0.2)
    x.turned(c, LEFT, [(-1.15, 0.45), (-1.0, 0.95), (-0.4, 1.22), (0.4, 1.22), (0.95, 0.95), (1.15, 0.62), (1.75, 0.55)], m["iron"], 10, (True, True), tones=[0.9, 1.2, 1.1, 1.1, 1.2, 0.8, 1.1])
    x.turned(c, d, [(-1.7, 0.7), (-1.2, 1.0), (-0.6, 1.0)], m["iron"], 10, (False, False), tones=[0.8, 1.2, 1.0])
    x.oil.append((c, 1.6))
    return [x.done()] + bit("tailbit", m, c + d * 0.6, d, 1.3)


def cradle():
    """What hangs under the lying pipe: two lengths of pipe side by side, from the tank under the seat back past the fire and up beside the cross fitting, held by
    a pipe from the casting before the engine and a yoke round the lying pipe behind the fire. On them lie the engine's two bearers and the irons under the ash pan."""
    x = Mould("cradle")
    for k in (-1, 1):
        path = log(k)
        run(x, path, LOG_R, 9, mat=m["burnt"], tones=[0.55 + 0.25 * abs(math.sin(i * 1.7)) for i in range(len(path))])
        drop = bent([(k * 1.3, KEEL - 0.6, 8.5), (k * LOG_X, KEEL - 1.3, 8.5), (k * LOG_X, LOG, 8.5)], 1.7, 4)
        run(x, drop, LOG_R, 9, mat=m["burnt"], tones=[0.6 + 0.2 * abs(math.sin(i * 1.3)) for i in range(len(drop))])
        for z, long in ((8.5, 0.85), (SHAFT.z + 2.7 * SIZE, 0.5), (SHAFT.z - 2.7 * SIZE, 0.5), (BALL.z + 1.8, 0.45), (BALL.z - 1.8, 0.45)):
            x.turned((k * LOG_X, LOG, z), AHEAD, [(-long, LOG_R), (-long, LOG_R + 0.17), (long, LOG_R + 0.17), (long, LOG_R)], m["frame"], 9, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
    top = SHAFT.y - 1.8 * SIZE                                                # the underside of the engine's bed
    for z in (SHAFT.z + 2.7 * SIZE, SHAFT.z - 2.7 * SIZE):                    # the bearers: channel irons, their backs up
        for w, y, h in ((0.85, -0.14, 0.28), (0.24, -0.58, 0.62)):
            x.bar((-LOG_X - 0.3, top + y, z), (LOG_X + 0.3, top + y, z), w, h, m["frame"], tones=[1.25, 1.25])
    for z in (BALL.z + 1.8, BALL.z - 1.8):
        x.bar((-LOG_X - 0.3, PAN - 0.13, z), (LOG_X + 0.3, PAN - 0.13, z), 0.7, 0.26, m["frame"], tones=[1.2, 1.2])
    return [x.done()]


def log(k):
    """The way of the lower pipe on that side, as far as the condenser."""
    return bent([(k * LOG_X, LOG, 15.0), (k * LOG_X, LOG, -9.8), (k * 2.1, KEEL + 0.1, -11.5), flank(k, FINS[0])], [1.9, 1.5], 4)


def flank(k, z):
    """The finned pipe's middle on that side of the tail at z: the farther back, the higher over it, so that the water runs down."""
    return keel(z) + LEFT * k * 1.9 + LEFT.cross(uphill(z)) * (0.5 + 0.7 * (z - FINS[0]) / (FINS[1] - FINS[0]))


def condenser():
    """What turns the used steam to water again under the rotor's wind: the two lower pipes go on along the tail, one on either side of it, with a fin at every
    half unit, and end in a small drum across it. The steam comes up the left one, the water runs down the right one to the tank; what stays steam leaves by the
    vent on the drum. Two yokes round the tail hold them."""
    x, r, big = Mould("condenser"), 0.34, 0.72
    n = lambda z: LEFT.cross(uphill(z))
    c = keel(FINS[1] - 0.9) + n(FINS[1] - 0.9) * 1.45
    for k in (-1, 1):
        zs = [FINS[0] + (FINS[1] - FINS[0]) * i / 6 for i in range(7)]
        way = [flank(k, z) for z in zs]
        run(x, way + [V((way[-1].x, c.y - 0.1, c.z))], r, 8, mat=m["lead"])
        x.turned(way[0], way[1] - way[0], [(-0.5, LOG_R), (-0.3, LOG_R + 0.16), (0.25, LOG_R + 0.16), (0.5, r)], m["iron"], 9, (False, False), tones=[0.7, 1.1, 1.2, 0.8])
        fins = round((way[-1] - way[0]).length / 0.52)
        for i in range(2, fins):
            z = FINS[0] + (FINS[1] - FINS[0]) * i / fins
            if abs(z - YOKE) > 0.45:
                x.turned(flank(k, z), uphill(z), [(-0.05, r * 0.9), (-0.05, big), (0.05, big), (0.05, r * 0.9)], m["raw"], 10, (False, False), tones=[0.6, 1.1, 1.35, 0.6], shade=wk._off(0.1))
    for z, thick in ((FINS[0] + 0.35, 0.92), (YOKE, 0.92)):
        d, o = uphill(z), keel(z)
        clip(x, o, d, thick, 0.3, sides=11)
        for k in (-1, 1):
            q = flank(k, z)
            side = (q - o).normalized()
            x.bar(o + side * (thick + 0.1), q - side * 0.25, 0.5, 0.2, m["frame"], d.cross(side), tones=[1.1, 1.1])
            clip(x, q, d, LOG_R + 0.04 if z > FINS[0] else r, 0.3)                 # the front one over the pipe's sleeve
    # the drum they end in, strapped to the tail, its vent
    x.turned(c, LEFT, [(-2.62, 0.2), (-2.6, 0.45), (-2.4, 0.62), (2.4, 0.62), (2.6, 0.45), (2.62, 0.2)], m["lead"], 12, tones=[0.9, 1.1, 1.0, 1.0, 1.1, 0.9])
    for k in (-1, 1):
        x.turned(c + LEFT * k * 1.9, LEFT, [(-0.55, 0.6), (-0.55, 0.72), (0.55, 0.72), (0.55, 0.6)], m["iron"], 12, (False, False), tones=[0.7, 1.1, 1.1, 0.7])
    z = FINS[1] - 0.9
    d, o = uphill(z), n(z)
    round_ = [(0.86 * math.sin(a), 0.86 * math.cos(a)) for a in (math.radians(20 - 220 * i / 6) for i in range(7))]
    x.loft([[keel(z) + o * a + LEFT * b + d * w for a, b in round_ + [(1.7, -0.8), (2.14, -0.5), (2.14, 0.5), (1.7, 0.8)]] for w in (-0.2, 0.2)], m["frame"], (False, False), tones=[1.0, 1.0])
    x.turned(c + UP * 0.5, UP, [(0, 0.34), (0.22, 0.34), (0.26, 0.2), (1.0, 0.2), (1.02, 0.36), (1.3, 0.3), (1.32, 0.2)], m["accent"], 8, (False, True), tones=[0.8, 1.2, 0.9, 1.0, 0.8, 1.2, 1.2])
    return [x.done()]


# --- the upright line -------------------------------------------------------------------------------------------------------------------------

def column():
    chance(4, 712)
    x, at = Mould("column"), V((0, 0, TREE))
    x.turned(NECK, UP, [(-2.35, 1.1), (-2.1, 1.75), (-1.3, 2.15), (1.1, 2.15), (2.0, 1.75), (2.35, T)], m["lead"], 14, tones=[0.7, 0.85, 1.0, 1.08, 1.15, 0.9])      # where the four pipes meet
    x.oil.append((NECK - UP * 2.0, 2.4))
    # the gear case under it: the engine's shaft comes in behind, the bit's rod runs down through it
    case = V((0, SHAFT.y, TREE))
    x.turned(case, UP, [(-1.55, 1.42), (-1.95, 1.42), (-1.95, 1.72), (-1.5, 1.95), (1.0, 1.95), (1.4, 1.65), (1.55, 1.12)], m["iron"], 14, (False, False), tones=[0.35, 1.1, 1.4, 1.5, 1.45, 1.6, 1.2])
    x.turned(at, UP, [(SHAFT.y + 1.4, 1.0), (KEEL - 2.0, 1.0)], m["lead"], 10, (False, False), tones=[0.9, 0.8])
    collar(x, (0, (SHAFT.y + 1.5 + KEEL - 2.3) / 2, TREE), UP, 1.0, 0.5, 0.2, 6, 10)
    x.turned(case, -AHEAD, [(1.5, 1.4), (2.3, 1.15), (2.45, 1.15), (2.45, 1.5), (2.74, 1.5)], m["iron"], 12, (False, True), tones=[1.0, 1.3, 0.8, 1.5, 1.6])
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        x.bolt(case + V((math.cos(a) * 1.62, 1.12, math.sin(a) * 1.62)), UP, m["raw"], 0.2)
    x.oil.append((case - UP * 1.4, 2.4))
    # the neck, the main valve with its wheel on the right and a blind flange on the left
    main = at + UP * 8.75
    x.turned(at, UP, [(KEEL + 2.2, T), (6.3, T)], m["lead"], 12, (False, False), tones=[1.0, 1.0])
    collar(x, (0, KEEL + 2.7, TREE), UP, T, studs=8)
    x.turned(main, UP, [(-2.6, T), (-2.2, T + 0.12), (-1.7, 1.7), (-1.05, 2.12), (-0.35, 2.28), (0.35, 2.28), (1.05, 2.12), (1.7, 1.7), (2.2, T + 0.12), (2.6, T)], m["lead"], 14, tones=[0.7, 0.85, 0.95, 1.0, 1.05, 1.08, 1.1, 1.05, 0.95, 0.8])
    for k in (-1, 1):
        collar(x, main + UP * k * 2.6, UP, T, studs=8)
    x.turned(main, -LEFT, [(1.5, 1.6), (2.45, 1.25), (2.6, 1.25), (2.6, 1.85), (2.95, 1.85), (3.1, 0.7), (4.1, 0.5)], m["lead"], 12, (False, True), tones=[0.75, 0.9, 0.75, 1.2, 1.3, 0.85, 1.05])
    for i in range(6):
        a = math.tau * i / 6
        x.rivet(main - LEFT * 2.95 + V((0, math.cos(a), math.sin(a))) * 1.5, -LEFT, m["raw"], 0.22)
    x.turned(main, -LEFT, [(4.0, 0.24), (5.0, 0.24)], m["raw"], 6)
    handwheel_(x, main - LEFT * 4.6, -LEFT, 2.3, 18)
    x.turned(main, LEFT, [(1.5, 1.6), (2.4, 1.2), (3.1, 1.2)], m["lead"], 12, (False, False), tones=[0.8, 1.05, 1.0])
    collar(x, main + LEFT * 3.2, LEFT, 1.2, 0.62, 0.22, 8, 12, True)
    x.oil.append((main - LEFT * 2.8, 1.8))
    # the cross: a blind arm on the left, the boiler's line behind, the shaft's gland on top
    c = at + UP * 13.35
    x.turned(at, UP, [(11.2, T), (12.0, T)], m["lead"], 12, (False, False))
    x.turned(c, UP, [(-1.55, T), (-1.2, 1.68), (0.95, 1.68), (1.35, 1.3)], m["lead"], 12, (True, True), tones=[0.8, 1.05, 1.15, 0.9])
    x.turned(c, LEFT, [(1.3, 1.05), (2.0, 0.8), (3.1, 0.8)], m["lead"], 9, (False, False), tones=[0.8, 1.05, 1.0])
    collar(x, c + LEFT * 3.2, LEFT, 0.8, 0.5, 0.2, 6, 9, True)
    x.turned(c, -AHEAD, [(1.3, 0.95), (2.0, 0.6)], m["lead"], 9, (False, False), tones=[0.8, 1.05])
    x.turned(at, UP, [(14.6, 1.72), (14.9, 1.72), (14.95, 1.3), (15.5, 1.0), (15.55, 0.7)], m["flange"], 12, (True, False), tones=[0.7, 1.3, 1.0, 1.2, 0.8])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.bolt(at + V((math.cos(a) * 1.48, 14.9, math.sin(a) * 1.48)), UP, m["raw"], 0.2)
    x.turned(at, UP, [(15.4, 0.55), (HUB.y - 0.3, 0.55)], m["raw"], 10, (False, False), tones=[0.9, 1.2])
    x.turned(at, UP, [(16.0, 0.6), (16.0, 1.45), (16.35, 1.45), (16.35, 0.6)], m["raw"], 12, (False, False), tones=[0.6, 1.0, 1.3, 0.9])     # the ring that tilts the blades
    for i, (dx, a, b) in enumerate(((1.95, 1.3, 1.9), (2.3, 1.45, 2.1), (2.65, 1.2, 1.8))):       # a coil of rope over the blind arm
        o = c + V((dx, 0.8 + 0.2 - b, 0.12 * (i - 1)))
        cord(x, [o + V((0, math.cos(math.tau * q / 10) * b, math.sin(math.tau * q / 10) * a)) for q in range(10)], 0.21, True)
    x.oil.append((c + UP * 1.4, 2.0))
    reseed(6)                                                                 # a chance that leaves all five strokes readable
    return [x.done()] + mark("tally", m, Frame(main + LEFT * 3.42, LEFT), "tally", 2.7, 2.4, lift=0.05) + bit("bit", m, (0, SHAFT.y - 0.05, TREE), "-y", 1.25)
