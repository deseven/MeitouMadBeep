"""What drives the Keg, but for the engine itself (SteamEngine.cs draws it, the same on every steam vehicle): the boiler with the fire in its foot, the chimney behind it, the
steam's pipe to the engine and the used steam's to the chimney, the water's tank with its hose, the coal's bunker, the bar before the flywheel. What all of it stands on is
build_nodder.py's frame."""
import math

import rigkit as wk
from rigkit import *  # noqa: F401,F403
from nodder_plan import *  # noqa: F401,F403

SIDES = 16


def way(degrees):
    """A level way out of the boiler, counted from the engine's side (0) by the front (90) to the outside (180) and the back (270)."""
    return V((math.cos(math.radians(degrees)), 0, math.sin(math.radians(degrees))))


# What stands where round the boiler.
GLASS, LOCK, DOOR, STRAPS = 62.0, 90.0, 126.0, (155.0, 211.0)
FLUE = math.degrees(math.atan2(STACK[1] - BOILER.z, STACK[0] - BOILER.x))
STEAM_Y = BOILER.y + 5.35                                                        # the steam and the smoke leave between the hoop and the ribs


def boiler(m):
    """The boiler: a pale riveted wall with old streaks from under its lid, its seam on the outside, two ribs pressed into it, a ring for a foot, a hoop whose lock is behind
    the driver; the lid held by six dogs, on it the safety valve and the eye to lift it off by; two straps hold it down on the bearer outside the girder."""
    c, r, h = BOILER, BOILER_R, BOILER_H
    x, (ex, ey, _) = Mould("boiler"), wk._axes(Y)
    seed, top = wk.RNG.uniform(0, 60), h - 2.6
    levels, off = [0.0, top * 0.36, top * 0.72, top, h], wk.RNG.random()
    turn = [math.tau * i / SIDES for i in range(SIDES)]
    rings = [[c + Y * t + (ex * math.cos(a) + ey * math.sin(a)) * r * (1 + (0.016 * noise.noise(V((i * 0.9, t * 0.21, seed))) if 0 < t < h else 0)) for i, a in enumerate(turn)] for t in levels]

    def places(u, v):
        j = min(len(levels) - 2, max(0, int(v)))
        return off + u / SIDES, 1.0 - (h - levels[j] - (levels[j + 1] - levels[j]) * (v - j)) / 19.0
    used, down, hot = [], [], math.atan2(0.66, 0.75) / math.tau * SIDES
    for i in range(5):                                                           # most of the streaks on the outer front
        for _ in range(20):
            u = round(hot + wk.RNG.gauss(0, 2.4)) % SIDES if i < 3 else wk.RNG.randrange(SIDES)
            if u not in used:
                break
        used.append(u)
        end = 0 if i == 0 else wk.RNG.choice((0, 1, 1, 2, 2))
        down.append(("v", u, wk.RNG.uniform(0.12, 0.44), [0.0 if j <= end else 0.5 + 0.5 * (j - end) / (4 - end) for j in range(5)]))
    wall = wk._Round(rings, places, [0.72, 1.0, 1.05, 0.92, 0.62])
    wall.wall(x, m["paint"], down)

    def level(t):
        j = max(i for i in range(4) if levels[i] <= t)
        return j + (t - levels[j]) / (levels[j + 1] - levels[j])

    def on(u, t, lift=0.0):
        q, n = wall.at(u, level(t))
        return q + n * lift
    for t in (0.95, top - 0.2):                                                  # riveted to the foot's ring and to its upper course
        for i in range(2 * SIDES):
            x.rivet(*wall.at(i / 2 + 0.25, level(t)), m["paint"], 0.19, 1.25)
    u0, u1, edge = SIDES - 0.79, SIDES - 0.21, [0.62, levels[1], levels[2], top - 0.55]         # the strip over its seam, on the outside
    x.new().shift = (0.0, 0.0)
    for t0, t1 in zip(edge, edge[1:]):
        for (ua, ka), (ub, kb), tone in (((u0, 0.0), (u0, 0.13), 0.8), ((u0, 0.13), (u1, 0.13), 1.08), ((u1, 0.13), (u1, 0.0), 1.3)):
            x.face([on(ua, t0, ka), on(ub, t0, kb), on(ub, t1, kb), on(ua, t1, ka)], m["paint"], [places(u, level(t)) for u, t in ((ua, t0), (ub, t0), (ub, t1), (ua, t1))], tone, way(180 + 180 / SIDES) if ua != ub else way(180 + 180 / SIDES + (90 if ua == u0 else -90)))
    for t, d, tone in ((edge[0], -Y, 0.7), (edge[-1], Y, 1.3)):
        x.face([on(u0, t), on(u1, t), on(u1, t, 0.13), on(u0, t, 0.13)], m["paint"], [places(u, level(t)) for u in (u0, u1, u1, u0)], tone, d)
    for i in range(9):
        x.rivet(on(SIDES - 0.5 + 0.13 * (-1) ** i, 0.95 + 0.57 * i, 0.13), wall.at(SIDES - 0.5, 1.5)[1], m["paint"], 0.19, 1.3)
    for t in (top + 0.55, top + 1.5):
        x.turned(c, Y, [(t - 0.42, r * 0.985), (t - 0.12, r + 0.34), (t + 0.12, r + 0.34), (t + 0.42, r * 0.985)], m["paint"], SIDES, (False, False), tones=[0.45, 0.85, 0.95, 0.5], shade=0.86, place=(off, 0.35))
    x.turned(c, Y, [(-0.05, r + 0.75), (0.45, r + 0.75), (0.6, r + 0.55), (0.6, r * 0.98)], m["frame"], SIDES, (True, False), tones=[0.7, 1.1, 1.35, 0.7])
    x.turned(c, Y, [(h - 0.55, r * 0.98), (h - 0.5, r + 0.5), (h + 0.35, r + 0.55), (h + 0.42, r + 0.3)], m["paint"], SIDES, (False, False), tones=[0.45, 0.95, 1.08, 0.6], place=(off, 0.12))
    wk._hoop(x, m, c, Y, 3.2, r, SIDES, lug=math.atan2(way(LOCK).dot(ey), way(LOCK).dot(ex)))
    parts = [x.done()]

    x, lid = Mould("lid"), c + Y * (h + 0.4)
    x.turned(lid, Y, [(0, r + 0.72), (0.5, r + 0.72), (0.62, r + 0.5), (0.95, r * 0.86), (1.25, r * 0.55), (1.38, r * 0.2)], m["paint"], SIDES, tones=[0.75, 1.15, 1.0, 0.92, 0.85, 0.7], place=(0.3, 0.12))
    for i in range(6):                                                           # the dogs, clear of the steam's wheel
        o = way(60 * i + 45)
        x.box(Frame(lid + o * (r + 0.2) + Y * 0.55, Y, o), 0.9, 1.5, 0.34, m["frame"], 0.0, tone=1.15)
        x.turned(lid + o * (r + 0.88) - Y * 1.1, Y, [(0, 0.26), (1.75, 0.26)], m["raw"], 5, (False, False), tones=[0.9, 1.1])
        nut(x, lid + o * (r + 0.88) + Y * 0.85, Y, m["raw"], 0.46, 0.36)
        x.box(Frame(lid + o * (r - 0.1) - Y * 1.15, o, Y), 0.95, 0.6, 1.35, m["frame"], 0.0, tone=1.1)
    f = V((-0.72, 0, 0.69))
    e = lid - f * r * 0.42 + Y * 0.9                                             # the eye
    x.pipe([e - X * 0.6, e - X * 0.6 + Y * 1.0, e + X * 0.6 + Y * 1.0, e + X * 0.6], 0.17, m["raw"], 6, 0.5, 2, tones=[1.0, 1.2])
    g, w = lid + f * r * 0.55 + Y * 1.12, V((f.z, 0, -f.x))                       # the safety valve: a seat on a flange, a spring that keeps it shut under a yoke on two studs
    x.turned(g, Y, [(-0.3, 1.12), (0.22, 1.12), (0.3, 1.0)], m["flange"], 12, (False, True), tones=[0.7, 1.2, 1.3], caps_tone=(1, 1.05))
    x.turned(g, Y, [(0.28, 0.56), (0.5, 0.56), (0.62, 0.86), (0.88, 0.86), (0.96, 0.7)], m["accent"], 12, (False, True), tones=[0.7, 0.9, 1.2, 1.35, 1.25])
    for i in range(3):
        x.turned(g + Y * (0.94 + 0.2 * i), Y, [(0, 0.26), (0.05, 0.37), (0.13, 0.37), (0.18, 0.26)], m["raw"], 8, (False, False), tones=[0.5, 1.1, 1.25, 0.6])
    for s in (-1, 1):
        x.turned(g + w * s * 0.8 + Y * 0.25, Y, [(0, 0.12), (1.4, 0.12)], m["raw"], 5, tones=[0.8, 1.15])
        nut(x, g + w * s * 0.8 + Y * 1.76, Y, m["raw"], 0.22, 0.17)
    x.bar(g - w * 1.04 + Y * 1.64, g + w * 1.04 + Y * 1.64, 0.42, 0.24, m["iron"], tones=[1.2, 1.2])
    nut(x, g + Y * 1.76, Y, m["raw"], 0.26, 0.2)
    parts.append(x.done())

    x = Mould("straps")
    for a in STRAPS:                                                             # over the shoulder of the foot, down on the bearer
        o = way(a)
        along = V((o.z, 0, -o.x))
        w = [(h * 0.5 + 0.7, r + 0.05), (h * 0.5 - 0.2, r + 0.36), (1.3, r + 0.12), (0.72, r + 0.85), (0.1, r + 1.0)]
        for (y0, d0), (y1, d1) in zip(w, w[1:]):
            p, q = c + o * d0 + Y * y0, c + o * d1 + Y * y1
            k = (q - p).normalized().cross(along).normalized()
            k = k if k.dot(o) > 0 else -k
            x.loft([[e_ + along * u * 0.55 + k * v * 0.24 for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for e_ in (p, q)], m["frame"], points=[0.9, 0.9, 1.45, 1.45])
        x.box(Frame(c + o * (r + 1.0) - Y * 0.02, Y, o), 1.3, 1.0, 0.32, m["frame"], 0.08, tone=1.2)
        nut(x, c + o * (r + 1.05) + Y * 0.28, Y, m["raw"], 0.34, 0.3)
        nut(x, c + o * (r + 0.3) + Y * (h * 0.5 + 0.25), o, m["raw"], 0.34, 0.24)
    return parts + [x.done()]


def fire(m):
    """The fire in the boiler's foot: a cast front bolted to the wall, in it the iron door on two hinges, through which the coal goes in, and under the door the barred
    opening for the air, where the ashes are raked out onto a shelf."""
    x, o = Mould("fire"), way(DOOR)
    f = Frame(BOILER + Y * 2.45 + o * BOILER_R * 0.97, o, Y)
    x.rect(f, 2.5, 3.5, [(-0.35, 0), (0.42, 0), (0.54, -0.1)], m["iron"], 0.4, 2, tones=[0.7, 1.0, 1.3])
    for u in (-1.04, 1.04):
        for v in (-1.5, -0.62, 1.5):
            nut(x, f.p(u, v, 0.54), o, m["raw"], 0.17, 0.12)
    x.box(f, 1.55, 0.62, 0.05, m["hole"], 0.0, (False, True), z=0.54, v=-1.18, tone=0.8)
    for u in (-0.27, 0.27):
        x.box(f, 0.18, 0.7, 0.1, m["iron"], 0.0, (False, True), z=0.55, u=u, v=-1.18, tone=1.2)
    d = f.moved(0, 0.42)
    x.rect(d, 1.9, 2.2, [(0.5, 0.06), (0.8, 0.0), (0.88, -0.09)], m["flange"], 0.35, 2, tones=[0.6, 1.3, 1.6], caps_tone=(1, 1.45))
    for v in (-0.66, 0.66):                                                      # its hinges
        x.box(d, 1.6, 0.3, 0.12, m["raw"], 0.0, (False, True), z=0.88, u=0.26, v=v, tone=0.95)
        x.turned(d.p(1.08, v - 0.26, 0.86), Y, [(0, 0.19), (0.52, 0.19)], m["raw"], 7, tones=[0.9, 1.2])
    x.bar(d.p(-0.35, 0, 0.98), d.p(-1.12, 0, 0.98), 0.3, 0.2, m["raw"], o, tones=[1.1, 1.2])          # and the latch
    x.turned(d.p(-0.45, 0, 0.88), o, [(0, 0.24), (0.3, 0.24), (0.36, 0.16)], m["raw"], 7, (False, True), tones=[0.8, 1.1, 1.25])
    x.box(f, 1.6, 0.12, 0.48, m["iron"], 0.0, (False, True), z=0.52, v=-1.56, tone=1.0)
    x.box(f, 1.6, 0.26, 0.1, m["iron"], 0.0, z=0.98, v=-1.49, tone=1.25)
    x.soot.append((tuple(f.p(0, 2.7, 0.1)), 1.9))
    return [x.done()]


def glass(m):
    """The water's height in the boiler, in a glass between two cocks where the driver sees it."""
    x, o = Mould("glass"), way(GLASS)
    f, half = Frame(BOILER + Y * 3.7 + o * BOILER_R * 0.98, o, Y), 1.35
    x.pipe([f.p(0, -half, 0.8), f.p(0, 0.2, 0.8)], 0.2, m["oil"], 6)
    x.pipe([f.p(0, 0.2, 0.8), f.p(0, half, 0.8)], 0.19, m["glass"], 6, tones=[1.6, 1.6])
    for v in (-half, half):
        x.turned(f.p(0, v, -0.2), o, [(0, 0.34), (0.55, 0.34), (0.55, 0.42), (1.3, 0.42), (1.4, 0.3)], m["raw"], 7, (False, True), tones=[0.7, 0.9, 1.1, 1.2, 1.1])
    for u in (-0.42, 0.42):
        x.bar(f.p(u, -half - 0.2, 1.05), f.p(u, half + 0.2, 1.05), 0.14, 0.14, m["iron"], o, tones=[1.2, 1.2])
    return [x.done()]


def chimney(m):
    """The chimney: a cast shoe bolted to the hind bracket, which the used steam enters to pull the fire's smoke up after it; the flue from the boiler; a pipe burnt grey
    towards its top, one stay to the headboard's post, and round its mouth the cage that keeps the sparks in."""
    x, r = Mould("chimney"), STACK_R
    at = lambda y: V((STACK[0], y, STACK[1]))
    x.turned(at(-0.95), Y, [(0, 0.5), (0.08, 1.05), (0.3, 1.24), (3.75, 1.24), (3.8, 1.7), (4.05, 1.7), (4.1, 1.55)], m["iron"], 12, (True, False), tones=[0.6, 0.8, 1.0, 1.0, 1.1, 1.3, 1.1])
    b = BRACKETS[1] - 0.95                                                       # its foot on the bracket's flanges
    x.box(Frame((STACK[0], 0.52, b - 1.0), "+z", "+y"), 1.5, 1.0, 1.0, m["iron"], 0.0, (False, False), tone=0.95)
    x.box(Frame((STACK[0], 0.52, b - 0.3), "+z", "+y"), 3.0, 1.3, 0.3, m["iron"], 0.0, tone=1.15)
    for s in (-1.15, 1.15):
        nut(x, (STACK[0] + s, 0.52, b - 0.3), "-z", m["raw"], 0.3, 0.22)
    joint, top = 10.6, at(MOUTH)
    x.turned(at(3.1), Y, [(-0.05, 1.68), (0.22, 1.68), (0.27, r + 0.06), (0.3, r)], m["flange"], 12, (False, False), tones=[0.9, 1.25, 0.9, 0.7])
    x.turned(at(3.2), Y, [(0, r), (joint - 3.2, r)], m["lead"], 10, (False, False), tones=[0.85, 1.0])
    x.turned(at(STEAM_Y), Y, [(-1.55, r), (-1.5, r + 0.16), (1.5, r + 0.16), (1.55, r)], m["iron"], 10, (False, False), tones=[0.7, 1.05, 1.1, 0.7])                 # the sleeve the flue is riveted to
    x.flange(at(joint), Y, r, m["flange"], 10, studs=6)
    x.turned(at(joint), Y, [(0, r), (2.2, r), (MOUTH - joint, r * 1.02), (MOUTH - joint, r * 0.8), (MOUTH - joint - 1.6, r * 0.8)], m["burnt"], 10, (False, False), tones=[0.72, 0.66, (0.44, 0.39, 0.37), 0.22, 0.12])
    x.turned(top - Y * 1.4, Y, [(0, r * 0.9), (0.02, r * 0.02)], m["hole"], 10, (False, False), tones=[0.3, 0.3])
    k = 0.7                                                                      # the cage
    c = top - Y * 0.9
    x.turned(c, Y, [(-0.4, r * 1.0), (-0.24, 1.36), (0.24, 1.36), (0.4, r * 1.0)], m["burnt"], 10, (False, False), tones=[0.4, 0.62, 0.62, 0.4])
    for i in range(6):
        o = way(60 * i)
        t = V((o.z, 0, -o.x))
        pts = [(c + o * k * 1.75, 0.26), (c + o * k * 2.7 + Y * k * 2.2, 0.26), (c + o * k * 1.9 + Y * k * 4.6, 0.22)]
        x.loft([[p + t * u * w + o * v * w for u, v in ((-1.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-1.2, 0.7))] for p, w in pts], m["burnt"], tones=[0.5, 0.42, 0.6])
    for t, q in ((2.2, 2.75), (4.5, 2.0)):
        x.turned(c + Y * k * t, Y, [(-0.22, k * q), (-0.22, k * q + 0.22), (0.22, k * q + 0.22), (0.22, k * q), (-0.22, k * q)], m["burnt"], 10, (False, False), tones=[0.3, 0.55, 0.6, 0.35, 0.3])
    x.soot.append((tuple(top + Y * 2), 6.5))

    o = way(FLUE)                                                                # the flue, on a ring riveted to the boiler's wall
    p = BOILER + Y * (STEAM_Y - BOILER.y)
    x.pipe([p + o * (BOILER_R - 0.2), at(STEAM_Y)], 1.0, m["lead"], 10, tones=[0.8, 0.95])
    x.flange(p + o * (BOILER_R + 1.0), o, 1.0, m["flange"], 10, studs=6)
    x.turned(p + o * (BOILER_R - 0.25), o, [(0, 1.5), (0.4, 1.5), (0.48, 1.36), (0.48, 0.9)], m["iron"], 12, (False, False), tones=[0.7, 1.1, 1.2, 0.8])
    x.soot.append((tuple(p + o * (BOILER_R + 1.0) + Y * 1.2), 2.6))
    y = 8.0                                                                      # the stay
    x.turned(at(y), Y, [(-0.3, r), (-0.28, r + 0.18), (0.28, r + 0.18), (0.3, r)], m["frame"], 10, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    q = V((-GIRDER_X - 0.9, HEAD_Y - 0.35, BED_Z1 + 1.15))
    d = (q - at(y)).normalized()
    x.bar(at(y) + d * (r + 0.05), q, 0.5, 0.22, m["frame"], Y, tones=[1.2, 1.1])
    nut(x, q - d * 0.35 + Y * 0.11, Y, m["raw"], 0.22, 0.14)
    return [x.done()]


def pipes(m):
    """The steam's way: out of the boiler over the water through the one stop valve, its wheel leaning towards the driver, wrapped in canvas down to the valve chest between
    the cylinders; and the used steam's from the chest's front down beside the engine's bed, under the boiler's edge, and behind it over the girder into the chimney's shoe."""
    x, r = Mould("steam"), 0.45
    into = SHAFT + V((0, 2.4, 7.4))                                              # the engine's flanges, as in steamkit.py
    p = V((BOILER.x, STEAM_Y, BOILER.z))
    o = V((into.x, STEAM_Y, into.z)) - p
    far, o = o.length, o.normalized()
    lean = V((-o.z, 0, o.x)) * 0.5 + Y * 0.866                                    # square to the pipe: up and ahead
    long = r * 1.75 + 0.5
    x.turned(p + o * (BOILER_R - 0.2), o, [(0, 1.1), (0.34, 1.1), (0.4, 1.0), (0.4, r)], m["iron"], 10, (False, False), tones=[0.7, 1.1, 1.2, 0.8])
    x.pipe([p + o * (BOILER_R - 0.2), p + o * (BOILER_R + 0.8)], r, m["lead"], 8, caps=(False, False))
    wk._valve(x, m, p + o * (BOILER_R + 0.55 + long), o, r, lean, wheel=1.35, stem=0.75)
    a = BOILER_R + 0.55 + 2 * long
    x.pipe([p + o * (a + 0.2), p + o * far, into + Y * 0.2], r, m["lead"], 8, 0.85, 4, (False, False), tones=[0.9, 0.9])
    path = [p + o * (a + 0.36), p + o * far, into + Y * 0.62]                      # its wrapping, tied round
    x.pipe(path, 0.74, m["canvas"], 9, 0.86, 4, tones=[1.0, 0.95])
    for q, d in ((path[0] + o * 0.14, o), (into + Y * 1.65, Y), (into + Y * 0.8, Y)):
        x.turned(q, d, [(-0.09, 0.72), (-0.07, 0.81), (0.07, 0.81), (0.09, 0.72)], m["rope"], 9, (False, False), tones=[0.7, 1.0, 1.0, 0.7])
    x.turned(into, Y, [(0.02, 0.86), (0.04, 0.9), (0.24, 0.9), (0.28, 0.82), (0.3, r)], m["flange"], 10, (False, False), tones=[0.6, 1.1, 1.3, 1.2, 0.8])
    for i in range(6):
        nut(x, into + way(60 * i + 30) * 0.68 + Y * 0.27, Y, m["raw"], 0.13, 0.12)
    parts = [x.done()]

    x, out, low = Mould("used"), SHAFT + V((0, 0.6, 9.3)), -0.92
    side, back, high = -4.0, STACK[1], 1.95
    ahead = out.z + 1.05
    x.pipe([out + Z * 0.15, V((out.x, out.y, ahead)), V((side, low, ahead)), V((side, low, back)), V((side, high, back)), V((STACK[0] + 1.1, high, back))], r, m["lead"], 8, 0.8, 3, tones=[1.0, 1.0])
    x.turned(out, Z, [(0.02, 0.86), (0.04, 0.9), (0.24, 0.9), (0.28, 0.82), (0.3, r)], m["flange"], 10, (False, False), tones=[0.6, 1.1, 1.3, 1.2, 0.8])
    for i in range(6):
        nut(x, out + (X * math.cos(math.tau * i / 6) + Y * math.sin(math.tau * i / 6)) * 0.68 + Z * 0.27, Z, m["raw"], 0.13, 0.12)
    q = V((STACK[0] + 1.24, high, back))
    x.turned(q - X * 0.2, X, [(0, 0.8), (0.42, 0.75), (0.42, 1.0), (0.7, 1.0), (0.76, 0.9)], m["iron"], 10, (False, False), tones=[0.8, 0.9, 1.1, 1.3, 1.1])
    x.turned(q + X * 0.58, X, [(0, 1.0), (0.24, 1.0), (0.3, 0.9), (0.32, r)], m["flange"], 10, (False, False), tones=[0.8, 1.25, 1.2, 0.8])
    at = V((side, low, 0.6))                                                     # hung from the girder's upper chord
    wk._band(x, m, at, Z, r, mat=m["frame"])
    y = TOP - CHORD[1] - 0.08
    x.bar((side - 0.3, y, at.z), (-GIRDER_X + 0.5, y, at.z), 0.7, 0.2, m["frame"], tones=[1.1, 1.0])
    return parts + [x.done()]


def tanks(m):
    """Two flat riveted tanks low between the girders, on two irons over the lower chords, a flat iron over each. The left one is the water's: one fills it from beside the
    car, over the girder before the headboard, through a wide mouth under a lid; its thin pipe goes up into the boiler's foot. The right one is the foot of the coal's
    bunker."""
    parts, (a, b), (y0, y1), (z0, z1) = [], TANK_X, TANK_Y, TANK_Z
    wide, long, irons = b - a, z1 - z0, (z1 - 0.6, z1 - 2.8)                    # further back the chain's case hangs as low as these on the longest springs
    for s in (-1, 1):
        x, mid = Mould("tank" + "rl"[s > 0]), s * (a + b) / 2
        f = Frame((mid, y0, (z0 + z1) / 2), "+y", "+z")
        x.rect(f, wide, long, [(0, -0.14), (0.14, 0), (y1 - y0 - 0.14, 0), (y1 - y0, -0.14)], m["other"], 0.4, 2, (True, True), tones=[0.7, 0.9, 1.05, 1.25], caps_tone=(0.7, 1.12))
        for e in (z1 - 0.32, z0 + 0.32):                                         # its ends are riveted in
            for i in range(5):
                x.rivet((mid + (i - 2) * (wide - 1.0) / 4, y1, e), Y, m["raw"], 0.15, 1.2)
        for i in range(5):
            for v in (y0 + 0.35, y1 - 0.4):
                x.rivet((mid + (i - 2) * (wide - 1.0) / 4, v, z1), Z, m["raw"], 0.15, 1.2)
        for i in range(6):
            for k in (-1, 1):
                x.rivet((mid + k * (wide / 2 - 0.3), y1, z0 + 0.95 + (long - 1.9) * i / 5), Y, m["raw"], 0.15, 1.2)
        strap(x, m["flange"], [(mid + s * k * (wide / 2 + 0.02), y, irons[1]) for k, y in ((-1, y0 - 0.03), (-1, y1 + 0.02), (1, y1 + 0.02), (1, y0 - 0.03))], Z * s, 0.6, 0.12, 1.15)
        if s < 0:                                                                # the foot of the bin's front on the girder
            wk._angle(x, (-b - 0.1, TOP + 0.01, BIN_Z[1]), (BIN_X[1], TOP + 0.01, BIN_Z[1]), -Y, -Z, 0.6, 0.12, m["frame"])
        else:
            g = V((3.75, y1 + 0.95, z1 - 1.25))                                  # its mouth over the girder's edge
            x.turned(g, Y, [(-0.95, 0.95), (0.42, 0.95), (0.46, 1.12), (0.66, 1.12), (0.74, 0.98)], m["paint"], 12, (False, True), tones=[0.6, 0.85, 1.15, 1.25, 1.1])
            x.box(Frame(g + Y * 0.72 + Z * 0.0, Y, Z), 0.5, 2.5, 0.14, m["raw"], 0.0, tone=1.15)
            x.pipe([g + V((-0.3, 0.8, 0.55)), g + V((-0.3, 1.2, 0.55)), g + V((0.3, 1.2, 0.55)), g + V((0.3, 0.8, 0.55))], 0.09, m["raw"], 5, 0.2, 1, tones=[1.0, 1.2])
        parts.append(x.done())
    x = Mould("lines")
    for z in irons:
        low = LOW + CHORD[1] - 0.02
        x.bar((-GIRDER_X + 0.35, (y0 + low) / 2, z), (GIRDER_X - 0.35, (y0 + low) / 2, z), 0.7, y0 - low, m["frame"], tones=[1.0, 1.0])
    y = -2.8                                                                     # under the chain's case, on the longest springs too
    x.pipe([(1.5, y, z1 - 0.05), (1.5, y, z1 + 0.6), (-4.78, y, z1 + 0.6), (-4.78, y, 1.6), (-4.78, BOILER.y + 0.05, 1.6)], 0.19, m["raw"], 6, 0.5, 2, tones=[1.0, 1.0])
    return parts + [x.done()]


def water(m):
    """What belongs to the water's tank: on its front, where one sees it over the engine, a gauge glass between two cocks; and over its lid, on a peg of the headboard, the
    canvas hose to fill it with."""
    x, f, half = Mould("gauge"), Frame((2.2, sum(TANK_Y) / 2, TANK_Z[1]), "+z"), 1.1
    for v in (-half, half):
        x.turned(f.p(0, v, -0.05), Z, [(0, 0.28), (0.1, 0.28), (0.12, 0.15), (0.3, 0.15), (0.32, 0.21), (0.6, 0.21), (0.64, 0.13)], m["raw"], 7, (False, True), tones=[0.8, 1.2, 0.8, 0.9, 1.1, 1.3, 1.2])
    for a, b, tone in ((-half, 0.5, (0.62, 0.78, 0.9)), (0.5, half, 1.7)):
        x.turned(f.p(0, a, 0.42), Y, [(0, 0.13), (b - a, 0.13)], m["glass"], 6, (False, False), tones=[tone, tone])
    for u in (-0.2, 0.2):
        x.bar(f.p(u, -half, 0.5), f.p(u, half, 0.5), 0.07, 0.07, m["raw"], Z, (False, False), tones=[1.1, 1.2])
    parts = [x.done()]

    x, c, r, turns, n = Mould("hose"), V((3.4, 4.85, BED_Z1 + 1.35)), 0.25, 3, 11
    line = []
    for i in range(turns * n + 1):                                               # one length, none of its turns quite like the last
        q, k = i / n, math.tau * i / n
        big = 1.55 + 0.09 * math.sin(2.3 * q)
        line.append(c + V((big * math.cos(k) + 0.06 * math.sin(1.7 * q), -big * 1.06 * math.sin(k), 1.8 * r * (q - 0.3))))
    line = line[:-1] + [line[-1] + V(p) for p in ((0, 0.15, 0.0), (0.05, -0.7, 0.02), (0.0, -1.4, 0.04), (-0.08, -2.0, 0.04))]
    rings, _ = wk._sweep(line, [r] * len(line), 8)
    x.loft(rings, m["canvas"], tones=[wk._off(0.1) * 0.9 for _ in rings])
    x.turned(line[-1] + Y * 0.1, -Y, [(0, r + 0.02), (0.02, r + 0.12), (0.3, r + 0.12), (0.34, r - 0.02), (0.62, r - 0.02), (0.66, r + 0.1), (0.95, r + 0.1)], m["accent"], 7, (False, True), tones=[0.7, 1.1, 1.2, 0.8, 0.9, 1.2, 1.3], caps_tone=(1, 0.4))
    y = c.y + 1.3                                                                # the peg, through the grating
    strap(x, m["raw"], [(c.x, y - 0.12, BED_Z1 + 0.85), (c.x, y - 0.12, line[-1].z + 0.4), (c.x, y + 0.45, line[-1].z + 0.52)], X, 0.42, 0.12, 1.1)
    return parts + [x.done()]


def lump(x, m, at, r):
    """A lump of coal, its foot buried, but for what a slope leaves of it."""
    ex, ey, w = wk._axes(V((wk.RNG.uniform(-0.5, 0.5), 1, wk.RNG.uniform(-0.5, 0.5))))
    turn = wk.RNG.uniform(0, 6)
    ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / 5) + ey * math.sin(turn + math.tau * i / 5)) * r * g * wk.RNG.uniform(0.75, 1.2) for i in range(5)]
    x.loft([ring(-0.35, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], m["coal"], shade=wk.RNG.uniform(0.8, 1.75), caps_tone=(0.6, 1.25), wrap=False)


def bunker(m):
    """The coal's bunker: the right tank, its top cut open before the headboard, and round the hole a bin of plate, higher behind, so that the coal leans on that and not on
    the engine. It reaches over the girder, where three boards between two irons close it: they are lifted out one by one as the coal sinks, and one shovels from beside
    the car, two steps from the fire's door. The shovel stands in the coal, between two pegs on the headboard's rail."""
    x, mat, t = Mould("bunker"), m["other"], 0.12
    (x0, x1), (z0, z1), (low, high), (y0, y1), edge = BIN_X, BIN_Z, BIN_Y, TANK_Y, -TANK_X[1] - 0.05
    foot = TOP + 0.04                                                            # on the girder
    plate(x, mat, [(x0, y1 - 0.55, z1 - t), (edge, y1 - 0.55, z1 - t), (edge, foot, z1 - t), (x1, foot, z1 - t), (x1, low, z1 - t), (x0, low, z1 - t)], Z, t, tone=0.95)
    plate(x, mat, [(x0 - t, y1 + 0.2, z0), (edge, y1 + 0.2, z0), (edge, foot, z0), (x1, foot, z0), (x1, low + 0.35, z0), (x1 + 1.0, high, z0), (x0 - t, high, z0)], Z, t, tone=0.9)
    back = z0 + 0.06                                                             # before the tank's strap
    plate(x, mat, [(x0 - t, y1 - 0.45, z1 - t), (x0 - t, low, z1 - t), (x0 - t, high, back), (x0 - t, y1 - 0.45, back)], X, t, tone=0.95)
    for i in range(6):                                                           # riveted to the tank
        x.rivet((x0 - 0.35 - 0.7 * i, y1 - 0.33, z1), Z, m["raw"], 0.15, 1.2)
    for i in range(4):
        x.rivet((x0, y1 - 0.25, z1 - 0.4 - 0.55 * i), X, m["raw"], 0.15, 1.2)
    # its rims, and an iron down its front
    wk._angle(x, (x1 - 0.02, low + 0.08, z1 + t), (x0 + 0.02, low + 0.08, z1 + t), Y, Z, 0.5, t, m["frame"], (0.35, 0.7), tone=0.95)
    for i in range(7):
        x.rivet((x0 - 0.4 - 0.86 * i, low - 0.2, z1 + t), Z, m["raw"], 0.15, 1.3)
    strap(x, m["frame"], [(x1, low + 0.33, z0 + 0.1), (x1 + 1.0, high - 0.02, z0 + 0.1), (x0, high - 0.02, z0 + 0.1)], Z, 0.3, 0.1, 1.0)
    strap(x, m["frame"], [(x0 - 0.06, low + 0.02, z1 - 0.16), (x0 - 0.06, high - 0.02, z0 + 0.28)], X, 0.3, 0.1, 0.95)
    x.box(Frame((-2.55, (y1 - 0.5 + low - 0.45) / 2, z1), "+z", "+y"), 0.62, low - y1 + 0.05, 0.1, m["frame"], 0.0, tone=1.1)
    for y in (y1 - 0.1, low - 0.85):
        nut(x, (-2.55, y, z1 + 0.1), Z, m["raw"], 0.22, 0.13)
    # the boards in its end and the irons they stand behind
    n, wide = 3, (low - 0.1 - foot) / 3
    for i in range(n):
        y = foot + wide * (i + 0.5)
        plank(x, m, (x1 + 0.4, y, z1 - t - 0.02), (x1 + 0.4, y, z0 + t + 0.02), -X, wide - 0.05, 0.38, wk._off(0.12))
    for z, top in ((z1 - 0.27, low + 0.05), (z0 + 0.27, low + 0.3)):
        x.box(Frame((x1 + 0.01, (foot + top) / 2, z), -X, "+y"), 0.52, top - foot, 0.13, m["frame"], 0.0, tone=1.2)
        for y in (foot + 0.35, low - 0.4):
            nut(x, (x1 - 0.12, y, z), -X, m["raw"], 0.2, 0.13)
    nut(x, (-5.9, foot + 0.08, z1 + 0.34), Y, m["raw"], 0.22, 0.15)

    # The coal: it lies against the back, lowest where one shovels.
    nx, nz, lumps = 11, 4, 21

    def put(u, v):
        px = x0 - t - 0.02 + (x1 + 0.42 - x0 + t) * u
        h = low - 0.25 + (high - low + 0.1) * v ** 0.8 + 1.0 * (math.sin(math.pi * min(1, 1.15 * u + 0.1)) * math.sin(math.pi * v)) ** 0.7
        h = min(h, low - 0.26 + (px - x1 - 0.42) * (0.8 + 0.4 * math.sin(math.pi * v)), low - 0.2 + (high - low) * v + x0 - px)          # under both ends' rims
        return V((px, h, z1 - t - 0.01 + (z0 - z1 + 2 * t + 0.02) * v))
    jolt = lambda: V((wk.RNG.uniform(-1, 1), wk.RNG.uniform(-0.6, 0.6), wk.RNG.uniform(-1, 1))) * 0.16
    at = [[put(i / nx, j / nz) + jolt() * (0 < i < nx and 0 < j < nz) for j in range(nz + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = at[i][j], at[i][j + 1], at[i + 1][j + 1], at[i + 1][j]
            for tri in ((a, b, c), (a, c, d)) if wk.RNG.random() < 0.5 else ((a, b, d), (b, c, d)):
                x.new().face(tri, m["coal"], None, wk.RNG.uniform(0.45, 1.15))              # each with an edge to what lies beside it
    a, b = V((-4.55, 3.5, -6.75)), V((-5.0, 10.3, 0))                            # the shovel's blade and its grip
    for i in range(lumps):
        p = put(min(max((i + wk.RNG.uniform(0.2, 0.8)) / lumps, 0.09), 0.93), (i * 0.38 + wk.RNG.uniform(0.0, 0.15)) % 0.84 + 0.08)          # none through an end
        if (p - a).length > 1.15:
            lump(x, m, p, wk.RNG.uniform(0.2, 0.44))

    # The shovel.
    b.z = BED_Z1 + 1.43 + 0.18 - (b.y - HEAD_Y) * 0.22
    d = (b - a).normalized()
    across = (X - d * d.x).normalized()
    face = across.cross(d)
    x.pipe([a + d * 0.9, b], 0.15, m["wood"], 6, caps=(False, False), tones=[0.9, 1.1])
    x.bar(b - across * 0.5, b + across * 0.5, 0.26, 0.26, m["wood"], d)
    blade = lambda t, half, bow: [a + d * t + across * u * half + face * (bow * u * u + e) for u, e in ((-1, 0), (0, 0), (1, 0), (1, 0.08), (0, 0.08), (-1, 0.08))]
    x.loft([blade(-0.8, 0.8, 0.16), blade(0.75, 0.9, 0.24), blade(1.0, 0.7, 0.16), blade(1.2, 0.22, 0.0), blade(1.8, 0.18, 0.0)], m["raw"], tones=[1.2, 1.0, 1.15, 1.1, 0.9])
    c = a.lerp(b, (HEAD_Y - 0.1 - a.y) / (b.y - a.y))
    for k in (-1, 1):
        x.bar((c.x + k * 0.3, c.y, BED_Z1 + 1.4), (c.x + k * 0.3, c.y + 0.1, c.z + 0.3), 0.14, 0.14, m["raw"], tones=[1.0, 1.3])
    return [x.done()]


def bar(m):
    """The bent pipe outside the flywheel, on the left girder, that keeps hands and coats out of it."""
    x, u, half, high = Mould("bar"), GIRDER_X, 3.75, 2.2
    x.pipe([(u, TOP + 0.1, SHAFT.z - half), (u, high, SHAFT.z - half), (u, high, SHAFT.z + half), (u, TOP + 0.1, SHAFT.z + half)], 0.24, m["lead"], 7, 0.9, 3, tones=[0.95, 1.05])
    for k in (-1, 1):
        x.box(Frame((u, TOP - 0.04, SHAFT.z + k * half), "+y", "+z"), 0.95, 1.7, 0.24, m["frame"], 0.05, tone=1.15)
        for v in (-0.6, 0.6):
            nut(x, (u, TOP + 0.2, SHAFT.z + k * half + v), "+y", m["raw"], 0.2, 0.15)
    return [x.done()]


__all__ = ["boiler", "fire", "glass", "chimney", "pipes", "tanks", "bar", "bunker", "water"]
