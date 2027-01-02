"""The Well's boiler, firebox and chimney, and the engine's pipes."""
import math

from kits import rigkit as wk
from kits.rigkit import RNG, bent, case, flare, Frame, Mould, moved, rrect
from vehicles.well.form import (AHEAD, BALL, BALL_R, CROSS, DOOR, FEED, FIRE_R, FIRE_TOP, FLARE_TOP, GRATE, KEEL, LEFT, LOG, LOG_X, PAN, R, SHAFT, TREE, UP, V, circle,
                                fitted, m, on_engine, onto, run)


def seam(x, way, n, pitch=0.62, half=0.42, high=0.09, tone=1.0):
    """The strip over the joint of two of the ball's plates, a row of rivets on either side of it. way: the direction from the ball's middle at a share of its
    length, of n pieces."""
    at = [way(i / n).normalized() for i in range(n + 1)]
    sides = [d.cross(at[min(i + 1, n)] - at[max(i - 1, 0)]).normalized() for i, d in enumerate(at)]
    if (at[0] - at[-1]).length < 1e-4:
        sides[0] = sides[-1] = at[0].cross(at[1] - at[-2]).normalized()
    x.loft([[BALL + d * (BALL_R + h) + s_ * half * a for a, h in ((-1, -0.05), (1, -0.05), (0.84, high), (-0.84, high))] for d, s_ in zip(at, sides)], m["paint"], (False, False), skip=(0,), points=[0.55, 0.55, 0.9, 0.9], tones=[tone * wk._off(0.05) for _ in at], place=(RNG.random(), 0.35))
    many = round(sum((b - a).length for a, b in zip(at, at[1:])) * BALL_R / pitch)
    for i in range(many):
        q = (i + 0.5) / many * n
        j = min(int(q), n - 1)
        d, s_ = at[j].lerp(at[j + 1], q - j).normalized(), sides[j].lerp(sides[j + 1], q - j)
        for k in (-1, 1):
            x.rivet(BALL + d * (BALL_R + high - 0.01) + s_ * k * half * 0.5, d, m["paint"], 0.15, 0.95)


def boiler():
    """The round boiler: two halves of thick plates riveted over their joints and bolted together at a lip, on a saddle before and one behind on the lying pipe and
    on the two flues that come up from the fire on either side of it. On its lid the safety valve, which a weight on a lever keeps shut; on its left its gauge glass
    and its pressure gauge; its line over to the column, and the water's into its belly with a cock."""
    x, c, r, sides, rows = Mould("boiler"), BALL, BALL_R, 30, 14
    turns = [math.radians(-78 + 158 * j / rows) for j in range(rows + 1)]
    round_ = lambda a, b: V((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))           # a: round from the left ahead, b: up

    tall = math.pi * r * 1.02
    places = lambda u, v: (0.31 + u / sides * 2, 0.96 - (turns[-1] - (turns[0] + (turns[-1] - turns[0]) * v / rows)) * r / tall)
    g = wk._Round([[c + round_(math.tau * (i + 0.25) / sides, a) * r for i in range(sides)] for a in turns], places, [0.62 + 0.4 * min(1, 1.3 * j / rows) for j in range(rows + 1)])
    down = [("v", u, half, [0.0 if j <= end else 0.4 + 0.5 * (j - end) / (rows - end) for j in range(rows + 1)]) for u, half, end in ((8.0, 0.25, 9), (17.0, 0.3, 8), (26.0, 0.2, 10))]
    g.wall(x, m["paint"], down)
    x.turned(c - UP * r * 0.99, UP, [(0.0, 0.2), (0.1, 1.15)], m["paint"], 12, (True, False), tones=[0.5, 0.5])
    for i in range(6):                                                        # its plates: six round the middle above and below, a dished one on top
        a = math.tau * i / 6
        seam(x, lambda t: round_(a, math.radians(2 + 45 * t)), 5)
        seam(x, lambda t: round_(a, math.radians(-2 - (38 if i % 3 == 0 else 50) * t)), 5, tone=0.95)
    seam(x, lambda t: round_(math.tau * t, math.radians(50)), 24, 0.66)
    x.turned(c, UP, [(-0.2, r * 0.97), (-0.2, r + 0.4), (-0.03, r + 0.4), (0.0, r + 0.28), (0.03, r + 0.4), (0.2, r + 0.4), (0.2, r * 0.97)], m["flange"], sides, (False, False), tones=[0.6, 1.1, 1.0, 0.4, 1.1, 1.35, 0.9])
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        for k in (-1, 1):
            x.rivet(c + V((math.cos(a) * (r + 0.2), k * 0.2, math.sin(a) * (r + 0.2))), (0, k, 0), m["raw"], 0.2, 1.2)
    for k in (-1, 1):                                                         # the saddles
        z = c.z + k * 2.55
        x.turned((0, KEEL, z), AHEAD, [(-0.5, R), (-0.5, R + 0.2), (0.5, R + 0.2), (0.5, R)], m["frame"], 12, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
        us = [-1.3, -0.65, 0.0, 0.65, 1.3]
        x.loft([[onto((u, 0, z + w), UP, -0.03) for u in us] + [V((0.75, KEEL + 0.9, z + w)), V((-0.75, KEEL + 0.9, z + w))] for w in (-0.3, 0.3)], m["frame"], points=[1.2, 1.0, 1.0, 1.0, 1.2, 0.9, 0.9])
    # the lid, and on it the safety valve
    wk._manhole(x, m, Frame(c + UP * r * 0.965, UP), 0.95, 0.42, bolts=6, handle=False)
    p, d = c + UP * (r * 0.965 + 1.2), V((-0.8, 0, -0.6))
    x.turned(p, UP, [(0, 0.5), (0.14, 0.5), (0.17, 0.3), (0.42, 0.3), (0.46, 0.44), (0.7, 0.44), (0.76, 0.16), (1.02, 0.13)], m["accent"], 9, (False, True), tones=[0.7, 1.1, 0.8, 0.9, 1.1, 1.25, 1.0, 1.2])
    x.bar(p - d * 0.46 + UP * 0.05, p - d * 0.46 + UP * 1.2, 0.2, 0.3, m["iron"], d)
    x.bar(p - d * 0.66 + UP * 1.1, p + d * 2.0 + UP * 1.1, 0.15, 0.26, m["raw"])
    x.turned(p + d * 1.7 + UP * 1.1, d, [(-0.34, 0.36), (-0.27, 0.46), (0.27, 0.46), (0.34, 0.36)], m["iron"], 10, tones=[1.2, 1.0, 1.0, 1.2])
    # the gauge glass
    d = V((0.94, 0, 0.34)).normalized()
    ends = [(c + d * r * 0.86 + UP * h, c + d * (r + 0.72) + UP * h) for h in (-2.3, 2.3)]
    for a, b in ends:
        run(x, [a, b], 0.2, 6, (False, True), m["raw"])
        x.turned(b - UP * 0.4, UP, [(0, 0.3), (0.8, 0.3)], m["raw"], 6, tones=[0.9, 1.3])
    lo, hi = ends[0][1], ends[1][1]
    x.turned(lo, UP, [(0.3, 0.19), ((hi - lo).length * 0.45, 0.19)], m["glass"], 6, (False, False), tones=[(0.62, 0.78, 0.9)] * 2)
    x.turned(lo, UP, [((hi - lo).length * 0.45, 0.19), ((hi - lo).length - 0.3, 0.19)], m["glass"], 6, (False, False), tones=[1.6, 1.6])
    # the pressure gauge on its bent pipe
    d = round_(math.radians(40), math.radians(22))
    a, b = c + d * r * 0.98, c + d * (r + 0.75)
    f = Frame(b + UP * 1.15, V((d.x, 0.12, d.z)))
    run(x, bent([a, b, f.at - UP * 0.6], 0.45, 3), 0.13, 6, mat=m["raw"])
    x.turned(f.at, f.out, [(-0.3, 0.55), (-0.2, 0.72), (0.14, 0.72), (0.16, 0.82), (0.3, 0.8), (0.3, 0.64), (0.22, 0.62)], m["raw"], 12, (True, True), tones=[0.8, 1.0, 0.9, 1.2, 1.35, 1.1, 0.7], caps_mat=(None, m["paint"]), caps_tone=(1.0, 1.1))
    x.bar(f.p(0.12, -0.12, 0.25), f.p(-0.36, 0.34, 0.25), 0.1, 0.05, m["hole"], f.out)
    # the line to the column, its valve
    a = math.radians(33)
    s = c + V((0, math.cos(a), math.sin(a))) * r
    o = (s - c).normalized()
    x.turned(s - o * 0.3, o, [(0, 1.15), (0.5, 1.15), (0.6, 0.8)], m["flange"], 9, (False, True), tones=[0.7, 1.2, 1.2])
    y = 13.35
    corner = s + o * ((y - s.y) / o.y)
    run(x, bent([s, corner, V((0, y, TREE - 1.6))], 1.0, 4), 0.5, 8)
    wk._valve(x, m, (0, y, 4.2), AHEAD, 0.5, (-0.62, 0.78, 0), 1.45, 0.35)
    # the water's, out of the right one of the lower pipes, its cock towards whoever stands at the fire's door
    e = V((-0.70, -0.52, 0.49)).normalized()
    s = c + e * r * 0.97
    x.turned(s - e * 0.2, e, [(0, 0.62), (0.45, 0.62), (0.5, 0.36)], m["flange"], 8, (False, True), tones=[0.7, 1.2, 1.1])
    at = V((-LOG_X, -0.2, -3.0))
    run(x, bent([s, s + e * 1.1, V((at.x, s.y - 2.0, at.z)), at, V((at.x, LOG + 0.3, at.z))], [0.6, 0.6, 0.2], 4), 0.24, 8)
    x.turned((at.x, LOG, at.z), UP, [(0.35, 0.5), (0.75, 0.42), (0.8, 0.3)], m["lead"], 8, (False, True), tones=[0.8, 1.1, 1.0])
    wk._valve(x, m, at, UP, 0.42, -LEFT, 1.1, 0.3, False)
    x.oil.append((c + UP * r, 1.7))
    x.soot.append((c - UP * (r + 1.5), 4.5))
    return [x.done()]


def flue(x, k):
    """The flue on that side, from the firebox's lid up into the ball beside the lying pipe: bent plate, an iron riveted round it at both ends."""
    outline = lambda g: [V((k * 2.1 + u, 0, BALL.z + v)) for u, v in rrect(1.7 + 2 * g, 3.1 + 2 * g, 0.7 + g, 2)]
    low = lambda g, y: [p + UP * (FIRE_TOP + y) for p in outline(g)]
    high = lambda lift: [onto(p, UP, lift) for p in outline(0)]
    x.loft([low(0, -0.05), low(0, 1.6), high(1.2), high(-0.06)], m["flange"], (False, False), tones=[0.9, 1.15, 1.05, 0.7])
    x.loft([low(0.34, -0.02), low(0.34, 0.12), low(0.28, 0.17), low(0.0, 0.17)], m["iron"], (False, False), tones=[0.7, 1.1, 1.3, 1.0])
    for p in low(0.17, 0.16)[::2]:
        x.rivet(p, UP, m["raw"], 0.16, 1.2)
    fitted(x, outline, UP)


def firebox():
    """The fire under the ball: a length of wide casing upright on the irons between the lower pipes, with a lid that the two flues stand on, and the ash pan under
    its grate, open all round for the air. Its door, which one reaches from the ground, looks to the right and a little back."""
    x, c = Mould("firebox"), V((0, 0, BALL.z))
    wall, iron = m["flange"], m["iron"]
    x.turned(c, UP, [(GRATE, FIRE_R), (-3.4, FIRE_R), (-1.8, FIRE_R), (FIRE_TOP - 0.3, FIRE_R)], wall, 24, (False, False), tones=[1.05, 1.2, 1.1, 0.95])
    x.turned(c, UP, [(FIRE_TOP - 0.34, FIRE_R), (FIRE_TOP - 0.34, FIRE_R + 0.3), (FIRE_TOP - 0.04, FIRE_R + 0.3), (FIRE_TOP, FIRE_R + 0.26), (FIRE_TOP, 0.1)], iron, 24, (False, True), tones=[0.6, 1.0, 1.3, 1.25, 0.8])
    x.turned(c, UP, [(GRATE - 0.18, 2.9), (GRATE - 0.18, FIRE_R + 0.3), (GRATE + 0.12, FIRE_R + 0.3), (GRATE + 0.12, FIRE_R)], iron, 24, (False, False), tones=[0.5, 1.0, 1.3, 0.8])
    x.turned(c, UP, [(PAN, 2.75), (PAN + 0.12, 2.95), (GRATE - 0.18, 2.95)], wall, 24, (True, False), tones=[0.7, 1.0, 0.7])
    for i in range(12):
        a = math.tau * (i + 0.5) / 12
        o = V((math.cos(a), 0, math.sin(a)))
        x.rivet(c + o * (FIRE_R + 0.15) + UP * (GRATE + 0.11), UP, m["raw"], 0.2, 1.2)
        x.rivet(c + o * (FIRE_R + 0.15) + UP * (FIRE_TOP - 0.01), UP, m["raw"], 0.2, 1.2)
        f = Frame(c + o * 2.9 + UP * ((PAN + GRATE) / 2 - 0.05), o)
        x.box(f, 0.95, 0.36, 0.09, m["hole"], 0.0, tone=0.4)
    # the door in its frame: two hinges, three slots for the air, the latch
    o = V((-math.cos(DOOR), 0, -math.sin(DOOR)))
    f = Frame(c + o * (FIRE_R - 0.5) + UP * -2.95, o)
    x.rect(f, 3.0, 2.6, [(0.0, 0.0), (0.72, 0.0), (0.78, -0.08)], iron, 0.35, 1, tones=[0.7, 1.1, 1.3])
    x.rect(f, 2.5, 2.1, [(0.74, 0.0), (1.0, 0.0), (1.06, -0.1)], m["burnt"], 0.3, 1, tones=[0.4, 0.85, 1.05], caps_tone=(1, 0.9))
    for v in (-0.62, 0.62):
        x.bar(f.p(1.45, v, 1.1), f.p(-0.75, v, 1.1), 0.38, 0.13, iron, f.out, tones=[1.1, 1.2])
        x.turned(f.p(1.45, v - 0.3, 1.0), UP, [(0, 0.19), (0.6, 0.19)], m["raw"], 7)
    for u in (-0.5, 0.0, 0.5):
        x.box(f, 0.22, 0.6, 0.03, m["hole"], 0.0, z=1.05, u=u, tone=0.35)
    x.bar(f.p(-0.85, 0.0, 1.1), f.p(-1.55, 0.0, 1.1), 0.28, 0.15, m["raw"], f.out, tones=[1.1, 1.2])
    x.turned(f.p(-1.05, 0.0, 1.1), f.out, [(0, 0.12), (0.45, 0.12), (0.5, 0.2), (0.7, 0.2)], m["raw"], 7)
    x.soot.append((f.p(0, 1.6, 1.0), 2.2))
    for k in (-1, 1):
        flue(x, k)
    # the neck that the screw brings the coal in by, welded on
    r, drum = 0.7, dict(c=c, r=FIRE_R, axis=UP)
    neck = circle((FEED.x, FEED.y, 20), -AHEAD, r)
    mouth_ = [V((p.x, p.y, -2.3)) for p in neck(0)]
    x.loft([[onto(p, -AHEAD, -0.05, **drum) for p in neck(0)], mouth_, [V((p.x, p.y, -2.3)) for p in neck(-0.1)], [V((p.x, p.y, -3.3)) for p in neck(-0.1)]], wall, (False, True), tones=[0.9, 1.2, 1.3, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.3))
    return [x.done()]


def chimney():
    """The chimney over the hind leg, on a blind branch of the cross fitting: the flare with its cage, which catches the sparks; a short flue brings it the smoke
    from the back of the ball."""
    x, foot_, r = Mould("chimney"), V((0, KEEL + 1.6, CROSS)), 0.74
    x.turned((0, KEEL, CROSS), UP, [(0.5, 1.3), (1.75, 1.15), (1.85, 0.75)], m["lead"], 10, (False, False), tones=[0.8, 1.1, 0.8])
    y = 5.15
    up = (FLARE_TOP - foot_).normalized()
    meets = foot_ + up * ((y - foot_.y) / up.y)
    duct = circle((0, y, -20), AHEAD, r)
    x.loft([[onto(p, AHEAD, -0.05) for p in duct(0)]] + [[V((p.x, p.y, z)) for p in duct(0)] for z in (-10.9, meets.z + 0.3)], m["burnt"], (False, False), tones=[0.55, 0.7, 0.55])
    fitted(x, duct, AHEAD, every=2)
    x.turned((0, y, meets.z + r), AHEAD, [(-0.05, r), (0.0, r + 0.2), (0.45, r + 0.2), (0.5, r)], m["iron"], 12, (False, False), tones=[0.7, 1.1, 1.2, 0.8])
    x.soot.append((FLARE_TOP, 7))
    return [x.done()] + flare("flare", m, foot_, FLARE_TOP.y - foot_.y, r, (0, 0, FLARE_TOP.z - foot_.z))


# --- the engine's pipes and what it drives ----------------------------------------------------------------------------------------------------

def steam():
    """The steam's way through the engine: down the column, out of the lying pipe before its first joint and round to the chest's lid; used, out of the chest's end
    and down into the left one of the lower pipes. The crankshaft goes on into the gears under the column, through the case of the chain that drives the screw."""
    x, r = Mould("steam"), 0.36
    a, b = on_engine(0, 2.4, 7.4), on_engine(0, 0.6, 9.3)
    z = TREE - 3.85
    x.turned((0, KEEL, z), LEFT, [(0.6, 0.66), (1.3, 0.62), (1.35, 0.72), (1.6, 0.72), (1.65, r)], m["lead"], 9, (False, False), tones=[0.8, 1.05, 1.2, 1.2, 0.8])
    run(x, bent([(1.5, KEEL, z), (2.9, KEEL, z), (a.x, KEEL, a.z), a + UP * 0.1], [0.9, 1.0]), r, 8)
    x.turned(a, UP, [(0.0, 0.54), (0.16, 0.54), (0.19, r + 0.06), (0.4, r)], m["flange"], 9, (False, False), tones=[0.8, 1.3, 1.0, 0.9])
    x.turned(b, LEFT, [(0.0, 0.54), (0.16, 0.54), (0.19, r + 0.06), (0.4, r)], m["flange"], 9, (False, False), tones=[0.8, 1.3, 1.0, 0.9])
    run(x, bent([b + LEFT * 0.1, b + LEFT * 0.66, (b.x + 0.66, LOG, b.z), (LOG_X + 0.7, LOG, b.z)], [0.5, 0.9]), r, 8)
    x.turned((LOG_X, LOG, b.z), LEFT, [(0.3, 0.55), (0.75, 0.5), (0.8, r)], m["lead"], 9, (False, False), tones=[0.8, 1.1, 0.8])
    for p in (a, b):
        x.oil.append((p, 1.0))
    x.turned((0, SHAFT.y, TREE - 2.95), AHEAD, [(0, 0.3), (0.3, 0.3)], m["raw"], 8, (False, False), tones=[1.1, 1.1])
    drive = case("drive", m, (0, SHAFT.y, 0), (0, FEED.y, FEED.x), 0.62, 1.2, 0.6)        # drawn with its shafts across
    return [x.done()] + moved(drive, 0, 0, TREE - 3.18, 90)
