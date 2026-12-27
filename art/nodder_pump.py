"""The Nodder's pump: the post that straddles the engine, the walking beam with its curved head, the gear case with the cranks, the rods between them, and the
hook that hangs at the head and holds the pump's own rod. Everything but the post and the gear case moves with the engine (NodderPump in Nodder.cs): each is a
mesh of its own, built where it stands when the shaft's turn is nought: the beam half way through its swing, the eccentrics ahead of their shaft.
"""
import math

import rigkit as wk
from rigkit import *  # noqa: F401,F403
from nodder_plan import *  # noqa: F401,F403

# The head: its curve's middle and radius, from where to where (degrees), and its back edge (y, z) from its crest over the beam down to its tip: over the
# riders' eyes, so that they look out under it.
HEAD_R, CABLE_R = 9.6, 0.27
HEAD = V((PUMP_X, 13.6, CABLE_Z - 0.3 - CABLE_R - HEAD_R))
HEAD_FROM, HEAD_TO = -28.5, 27.0
HEAD_BACK = [(17.75, 20.8), (16.95, 19.5), (15.9, 18.45), (14.3, 18.1), (12.95, 18.55), (11.75, 19.6), (10.5, 20.55), (9.4, 21.15)]


def post(m):
    """The post like a trestle: an A of rolled beams on each side of the engine, leaning in, a big plate over its joints, and the cap across both that carries the
    beam's two bearings."""
    x = Mould("post")
    for s in (1, -1):
        foot, head = ([V((PUMP_X + s * q, y, z)) for z in zs] for q, y, zs in ((FOOT_X, FOOT_Y, FOOT_Z), (HEAD_X, HEAD_Y, HEAD_Z)))
        n = (head[0] + head[1] - foot[0] - foot[1]).cross(Z).normalized()
        n = n if n.x * s > 0 else -n
        leg = lambda i, t: foot[i].lerp(head[i], t)
        way = [(head[i] - foot[i]).normalized() for i in (0, 1)]
        for i, d in enumerate(way):
            ibeam(x, m["frame"], foot[i] - d * 0.15, head[i] + d * 0.35, n.cross(d), 1.3, 1.8, w1=1.2, h1=1.6, tone=1.12)
            x.box(Frame(foot[i] - Y * 0.03, "+y", "+z"), 2.7, 3.0, 0.45, m["frame"], 0.12, tone=1.2)
            for u, v in ((-0.95, -1.12), (0.95, -1.12), (-0.95, 1.12), (0.95, 1.12)):
                nut(x, foot[i] + V((u, 0.42, v)), "+y", m["raw"], 0.32, 0.24)
        t = [(FOOT_Y + 2.9 - foot[i].y) / (head[i].y - foot[i].y) for i in (0, 1)]
        a, b = leg(0, t[0]), leg(1, t[1])
        u = (b - a).normalized()
        ibeam(x, m["frame"], a + u * 0.65, b - u * 0.65, n.cross(u), 1.1, 1.25, tone=1.1)          # the bar, low, so that one sees the engine over it
        for i, w in ((0, u), (1, -u)):                                           # bolted through a small plate at each end
            c, d = leg(i, t[i]), way[i]
            plate(x, m["frame"], [c + d * 1.05 - w * 0.55, c + d * 1.05 + w * 0.5, c + w * 1.95 + Y * 0.5, c + w * 1.95 - Y * 0.5, c - d * 1.05 + w * 0.5, c - d * 1.05 - w * 0.55], n, 0.26,
                  [c + d * 0.1, c + w * 1.35], 0.62, 1.15, m["raw"], 0.32)
        edge = [way[i].cross(n) * (1 if way[i].cross(n).z * (1 if i == 0 else -1) > 0 else -1) for i in (0, 1)]
        plate(x, m["frame"], [leg(0, 0.76) + edge[0] * 0.8, leg(0, 1.0) + edge[0] * 0.8, leg(1, 1.0) + edge[1] * 0.8, leg(1, 0.74) + edge[1] * 0.8], n, 0.3,
              [leg(0, 0.84), leg(0, 0.95), leg(1, 0.95), leg(1, 0.84)], 0.6, 1.12, m["raw"], 0.32)
    y, z = HEAD_Y + 0.5, PIN.z
    ibeam(x, m["frame"], (PUMP_X - HEAD_X - 1.15, y, z), (PUMP_X + HEAD_X + 1.15, y, z), Y, 3.1, 1.0, f=0.3, e=0.6, tone=1.2)
    top = y + 0.5
    for s in (-1, 1):                                                            # the bearings: cast cheeks on their feet
        c = V((PUMP_X + s * 1.55, PIN.y, z))
        base = top - PIN.y
        shape = [(base, -1.5), (base, 1.5), (base + 0.5, 1.45), (0.35, 1.0), (0.95, 0.5), (0.95, -0.5), (0.35, -1.0), (base + 0.5, -1.45)]
        x.loft([[c + X * s * e + V((0, v, u)) for v, u in shape] for e in (0.0, 0.75)], m["iron"], points=[1.0, 1.0, 1.1, 1.3, 1.4, 1.4, 1.3, 1.1], caps_tone=(0.9, 1.15))
        for u in (-1.12, 1.12):
            x.box(Frame(c + V((s * 0.38, base - 0.02, u)), "+y", "+z"), 1.7, 0.85, 0.36, m["iron"], 0.1, tone=1.2)
            nut(x, c + V((s * 1.0, base + 0.32, u)), "+y", m["raw"], 0.32, 0.26)
        x.turned(c + X * s * 0.72, X * s, [(0, 1.05), (0.22, 1.0), (0.3, 0.72), (0.55, 0.66)], m["raw"], 9, (False, True), tones=[0.8, 1.2, 1.0, 1.25])
    x.oil.append((tuple(PIN), 3.5))
    return [x.done()]


def walking(m):
    """The walking beam, slim enough to look past, with its curved head: a calm painted field in a worn rim, the two cables lying over it."""
    q = lambda t, v, u=0.0: PIN + ALONG * t + OVER * v + X * u
    x = Mould("beam")
    w, f, b = 1.25, 0.5, 0.42
    spots = [(-TAIL - 1.0, 0.72, 2.3), (-1.9, 0.3, 3.4), (1.9, 0.3, 3.4), (REACH - 3.0, 1.05, 2.45)]
    edge = lambda t: next((l0 + (l1 - l0) * (t - t0) / (t1 - t0), h0 + (h1 - h0) * (t - t0) / (t1 - t0)) for (t0, l0, h0), (t1, l1, h1) in zip(spots, spots[1:]) if t <= t1 + 1e-6)
    ring = lambda t, lo, h: [q(t, lo + v, u) for u, v in ((-w, 0), (w, 0), (w, f), (b, f), (b, h - f), (w, h - f), (w, h), (-w, h), (-w, h - f), (-b, h - f), (-b, f), (-w, f))]
    x.loft([ring(t, *edge(t)) for t in (-TAIL - 1.0, -6.5, -1.9, 1.9, 6.0, 10.5, REACH - 3.0)], m["beam"], points=[0.9, 0.9, 1.3, 1.5, 1.5, 1.0, 1.05, 1.05, 1.0, 1.5, 1.5, 1.3], tones=[wk._off(0.07) for _ in range(7)])      # its web, always under the flange's shadow, is lighter
    for t in (-6.4, -1.75, 1.75, 7.2, 11.6):                                      # stiffeners
        lo, h = edge(t)
        x.box(Frame(q(t, lo + h / 2) - ALONG * 0.2, ALONG, OVER), w * 1.84, h - f * 1.6, 0.4, m["beam"], 0.0, tone=1.45)
    x.box(Frame(q(0, -0.95), OVER, ALONG), 2.3, 2.5, 1.4, m["iron"], 0.14, tone=1.05)       # the shoe on the pin
    x.turned(PIN - X * 1.7, X, [(0, 0.72), (3.4, 0.72)], m["raw"], 9, (False, False), tones=[1.0, 1.0])
    x.box(Frame(q(0, 3.68), OVER, ALONG), w * 2 + 0.25, 3.6, 0.3, m["iron"], 0.12, tone=1.25)                    # the plate over it
    for u in (-0.85, 0.85):
        for t in (-1.35, 1.35):
            x.bolt(q(t, 3.98, u), OVER, m["raw"], 0.34, 0.24)
    p, o = q(2.6, sum(edge(2.6))), q(9.4, sum(edge(9.4)))                         # a doubler on the front half
    e = (o - p).normalized()
    k = e.cross(X)
    k = k if k.y > 0 else -k
    x.loft([[c + X * u + k * v for u, v in ((-0.95, -0.05), (0.95, -0.05), (0.95, 0.2), (-0.95, 0.2))] for c in (p, o)], m["beam"], points=[0.8, 0.8, 1.1, 1.1])
    for t in (3.1, 4.9, 7.1, 8.9):
        for u in (-0.6, 0.6):
            x.rivet(q(t, sum(edge(t)) + 0.2, u), k, m["beam"], 0.28, 1.3)

    # the head
    r = HEAD_R
    arc = [math.radians(HEAD_FROM + (HEAD_TO - HEAD_FROM) * i / 13) for i in range(14)]
    polar = lambda t, d=0.0, u=0.0: HEAD + V((u, (r + d) * math.sin(t), (r + d) * math.cos(t)))
    back = curve([V((PUMP_X, y, z)) for y, z in HEAD_BACK], 3)                    # from the crest down
    x.loft([[polar(t, 0, u) for t in arc] + [c + X * u for c in back] for u in (-0.95, 0.95)], m["iron"], caps_tone=(1.45, 1.45), points=[1.0] * (len(arc) + len(back)))
    groove = [(-1.5, -0.4), (1.5, -0.4), (1.5, 0.75), (1.02, 0.75), (1.02, 0.3), (-1.02, 0.3), (-1.02, 0.75), (-1.5, 0.75)]
    x.loft([[polar(t, e, u) for u, e in groove] for t in arc], m["flange"], points=[0.8, 0.8, 1.4, 1.35, 0.6, 0.6, 1.35, 1.4], tones=[wk._off(0.08) for _ in arc])
    run = [polar(arc[-1], -0.2)] + back + [polar(arc[0], -0.2)]                   # the rim round its back
    rings = []
    for i, c in enumerate(run):
        d = (run[min(i + 1, len(run) - 1)] - run[max(i - 1, 0)]).normalized()
        k = d.cross(X).normalized()
        rings.append([c + X * u + k * v for u, v in ((-1.38, -0.2), (1.38, -0.2), (1.38, 0.28), (-1.38, 0.28))])
    x.loft(rings, m["flange"], points=[1.0, 1.0, 1.3, 1.3], tones=[wk._off(0.08) for _ in rings])
    # the paint on its sides, worn back from the rim: in strips from the curve to the back edge
    length = [0.0]
    for c, d in zip(back, back[1:]):
        length.append(length[-1] + (d - c).length)

    def rear(s):
        """The back edge at a share s of its length from the tip up."""
        g = (1 - s) * length[-1]
        i = next(j for j in range(len(back) - 1) if g <= length[j + 1] + 1e-6)
        return back[i].lerp(back[i + 1], (g - length[i]) / max(1e-6, length[i + 1] - length[i]))
    rows, cols = 10, 5
    pale = lambda c: (0.31 + c.z / 24, 0.10 + (18.2 - c.y) / 24)                   # upright on the picture, clear of its dark foot
    for s in (-1, 1):
        grid = []
        for i in range(rows + 1):
            g = 0.05 + 0.9 * i / rows
            a, c = polar(math.radians(HEAD_FROM + (HEAD_TO - HEAD_FROM) * g), -0.62 - wk.RNG.uniform(0, 0.16)), rear(g)
            d = (a - c).normalized()
            c = c + d * (0.42 + wk.RNG.uniform(0, 0.22))
            line = []
            for j in range(cols + 1):
                v = j / cols
                e = a.lerp(c, v) + V((s * 1.0, 0, 0))
                side = min(v, 1 - v, i / rows, 1 - i / rows)
                line.append((e, (0.72 if side < 0.05 else 1.02) * wk._off(0.09)))
            grid.append(line)
        x.new().shift = (0.0, 0.0)
        for lo, hi in zip(grid, grid[1:]):
            for j in range(cols):
                four = [lo[j], lo[j + 1], hi[j + 1], hi[j]]
                x.face([c for c, _ in four], m["bone"], [pale(c) for c, _ in four], [t for _, t in four], X * s)
    for s in (-1, 1):                                                            # the straps that hold it on the beam's end
        c = q(REACH - 5.0, 2.3)
        x.box(Frame(c + X * s * (b - 0.02), X * s, OVER), 4.6, 1.36, 1.04, m["iron"], 0.12, tone=1.3)
        for t in (-1.6, 0.0, 1.6):
            x.bolt(c + ALONG * t + X * s * 1.44, X * s, m["raw"], 0.36, 0.24)
    t = arc[-1] - 0.045
    x.box(Frame(polar(t, 0.25), polar(t, 1) - HEAD, polar(t - 0.1) - polar(t)), 2.1, 1.35, 0.85, m["iron"], 0.14, tone=1.25)      # where the cables are clamped
    for u in (-0.6, 0.6):
        x.bolt(polar(t, 1.1, u), polar(t, 1) - HEAD, m["raw"], 0.32, 0.26)
        x.pipe([polar(t + (0.0 - t) * i / 6, 0.3 + CABLE_R, u) for i in range(7)] + [polar(-0.05, 0.3 + CABLE_R, u)], CABLE_R, m["cable"], 6, 0.5, 1, tones=[1.2, 1.2])
    # the tail's bearing under it, and the pin that the rods hold
    x.box(Frame(TAIL_PIN + OVER * 0.95, -OVER, ALONG), 2.4, 2.2, 1.75, m["iron"], 0.16, tone=1.1)
    x.turned(TAIL_PIN - X * 3.5, X, [(0, 0.4), (0.1, 0.55), (6.9, 0.55), (7.0, 0.4)], m["raw"], 8, tones=[1.1, 1.1, 1.1, 1.1])
    for i in range(5):                                                           # and on the beam the tally of the wells it has pumped
        (t0, v0), (t1, v1) = ((-1.05 + 0.62 * i, 1.2), (-0.95 + 0.62 * i, 2.75)) if i < 4 else ((-1.6, 1.45), (1.5, 2.5))
        c, o = (q(4.6 + t, v, b + 0.05 + 0.04 * (i == 4)) for t, v in ((t0, v0), (t1, v1)))
        e = (o - c).normalized().cross(X) * 0.13
        stroke = [c - e, c + e, o + e * wk.RNG.uniform(0.5, 0.9), o - e * wk.RNG.uniform(0.5, 0.9)]
        x.new().shift = (0.0, 0.0)
        x.face(stroke, m["bone"], [pale(p) for p in stroke], [wk.RNG.uniform(0.9, 1.3) for _ in stroke], X)
    return [x.done()]


def bridle(m):
    """What hangs at the head: the two cables, the block and its hook, and in it the eye of the pump's rod, which goes down through its gland (gland()): over a
    well the string below is screwed to its end."""
    x, foot, size = Mould("bridle"), 1.7, 0.42                                   # small enough to stay under the riders' eyes at the top of the stroke
    block = foot + 6.9 * size
    for s in (-1, 1):                                                            # their upper ends lie on the head's own whatever way they slide
        x.pipe([(PUMP_X + s * 0.6, HEAD.y + 1.3, CABLE_Z - 0.2), (PUMP_X + s * 0.6, HEAD.y - 0.2, CABLE_Z), (PUMP_X + s * 0.78, block + 0.2, CABLE_Z)], CABLE_R * 0.8, m["cable"], 6, 0.6, 1, tones=[1.2, 1.1])
        x.turned((PUMP_X + s * 0.74, block + 1.1, CABLE_Z), "+y", [(0, 0.28), (0.1, 0.37), (1.2, 0.37), (1.4, 0.28)], m["raw"], 7, tones=[0.9, 1.2, 1.2, 1.0])
    mid = V((PUMP_X - 0.1, foot - 0.55, CABLE_Z))
    ring = [mid + V((0, 1.6 * math.sin(t), 0.72 * math.cos(t))) for t in (math.pi * i / 8 for i in range(9))]
    x.loft([[p + X * u * 0.3 + (p - mid).normalized() * v * 0.25 for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in ring], m["raw"], tones=[1.1] * 9)
    x.turned((PUMP_X - 0.1, mid.y + 0.12, CABLE_Z), "-y", [(0, 0.8), (0.08, 0.92), (0.45, 0.92), (0.6, 0.6), (0.6, 0.31), (4.5, 0.31), (4.5, 0.5), (5.3, 0.5), (5.4, 0.36)], m["raw"], 9,
             tones=[1.0, 1.2, 1.2, 1.0, 1.35, 1.35, 0.9, 1.1, 1.0])
    return [x.done()] + hook("hook", m, (PUMP_X, HEAD.y - 0.4, CABLE_Z), (PUMP_X, foot, CABLE_Z), size, 2, 0.6, "+z")


def gland(m):
    """The beam ahead of the feet with the gland the pump's rod slides in."""
    x, y = Mould("gland"), -2.2
    c = V((PUMP_X - 0.1, y, CABLE_Z))
    ibeam(x, m["frame"], (-GIRDER_X, y - 0.55, CABLE_Z), (GIRDER_X, y - 0.55, CABLE_Z), Y, 1.9, 1.1, tone=1.1)
    x.turned(c, "+y", [(-0.05, 1.3), (0.35, 1.3), (0.42, 1.15), (0.42, 0.78), (1.1, 0.72)], m["lead"], 10, (False, False), tones=[0.7, 1.2, 1.2, 0.9, 1.0])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.rivet(c + V((math.cos(a) * 1.05, 0.38, math.sin(a) * 1.05)), "+y", m["flange"], 0.24, 1.4)
    x.turned(c + Y * 1.05, "+y", [(0, 0.98), (0.55, 0.98), (0.7, 0.8), (0.7, 0.34)], m["accent"], 6, (False, False), tones=[0.8, 1.1, 1.2, 0.6])
    x.oil.append((tuple(c + Y), 2.6))
    return [x.done()]


def gears(m):
    """The gear case the engine turns: pale, so that the dark cranks before it are seen, on a beam between the girders."""
    x, foot = Mould("gears"), TOP + 0.02
    ibeam(x, m["frame"], (-GIRDER_X, TOP - 0.5, SHAFT.z), (GIRDER_X, TOP - 0.5, SHAFT.z), Y, 3.2, 1.2, f=0.34, tone=1.1)
    x.box(Frame((PUMP_X, foot, SHAFT.z), "+y", "+z"), 2.1, 3.7, 0.4, m["paint"], 0.1, tone=0.95)
    x.bar((PUMP_X, foot + 0.3, SHAFT.z), (PUMP_X, SHAFT.y - 1.6, SHAFT.z), 1.7, 3.0, m["paint"], "+z", (False, False), tones=[0.8, 1.0], h1=3.4)
    for v in (-1.55, 1.55):
        nut(x, (PUMP_X - 0.7, foot + 0.4, SHAFT.z + v), "+y", m["raw"], 0.28, 0.24)
        nut(x, (PUMP_X + 0.7, foot + 0.4, SHAFT.z + v), "+y", m["raw"], 0.28, 0.24)
    for s in (-1, 1):                                                            # two halves, their joint round the rim
        x.turned(SHAFT + X * s * 0.12, X * s, [(0, 2.45), (0.72, 2.45), (1.12, 1.95), (1.2, 1.2), (1.38, 1.1), (1.38, 0.72)], m["paint"], 14, (False, False), tones=[0.75, 1.1, 1.1, 0.8, 1.0, 0.6])
    x.turned(SHAFT - X * 0.24, X, [(0, 2.4), (0, 2.82), (0.48, 2.82), (0.48, 2.4)], m["flange"], 14, (False, False), tones=[0.8, 1.2, 1.2, 0.8])
    x.turned((PUMP_X, SHAFT.y + 2.7, SHAFT.z), "+y", [(0, 0.4), (0.4, 0.4), (0.4, 0.56), (0.75, 0.5)], m["accent"], 6, (False, True), tones=[0.7, 0.8, 1.1, 1.1])
    # the drive from the engine: into its bell's middle, whichever stands there
    a, b = V((PUMP_X, 2.75, SHAFT.z + 1.6)), V((ENGINE.x, 1.75, -0.6))                 # over the post's cross beam
    x.turned(a, b - a, [(0, 0.8), (0.55, 0.8), (0.65, 0.42), (2.1, 0.42), (2.1, 0.78), (2.5, 0.78), (2.6, 0.42), ((b - a).length, 0.42)], m["raw"], 8, tones=[0.8, 1.1, 0.9, 1.0, 1.0, 1.2, 0.9, 1.0])
    x.oil.append((tuple(SHAFT - Y), 5))
    return [x.done()]


def cranks(m):
    """What turns: the shaft, a dark weight on each side of the gear case, hanging down as it is drawn, and outside of it the eccentric that moves the rod."""
    x = Mould("cranks")
    x.turned(SHAFT - X * 3.75, X, [(0, 0.5), (0.12, 0.66), (7.38, 0.66), (7.5, 0.5)], m["raw"], 8, tones=[1.2, 1.2, 1.2, 1.2])
    sector = lambda r, half, n: [(r * math.sin(a), -r * math.cos(a)) for a in (math.radians(-half + 2 * half * i / n) for i in range(n + 1))]
    outline = sector(2.9, 74, 8) + [(1.25, 0.35), (0.75, 0.98), (-0.75, 0.98), (-1.25, 0.35)]
    slab = sector(2.45, 46, 5) + [(0.75, -1.05), (-0.75, -1.05)]
    for s in (-1, 1):
        e = X * s
        at = lambda c, w: SHAFT + e * w + V((0, c[1], c[0]))
        x.loft([[at((u * k, v * k), w) for u, v in outline] for w, k in ((1.58, 0.97), (1.7, 1.0), (2.42, 1.0), (2.55, 0.96))], m["iron"], tones=[0.9, 1.25, 1.35, 1.25], caps_tone=(0.9, 1.05))
        x.loft([[at((u * k, v * k + g), w) for u, v in slab] for w, k, g in ((2.5, 1.0, 0.0), (2.72, 1.0, 0.0), (2.8, 0.94, -0.08))], m["iron"], (False, True), tones=[0.8, 1.35, 1.35], caps_tone=(1.0, 1.25))
        for u, v in ((-1.0, -1.72), (1.0, -1.72)):
            x.bolt(at((u, v), 2.78), e, m["raw"], 0.32, 0.12)
        c = SHAFT + Z * THROW
        x.turned(c + e * 2.72, e, [(0, 1.0), (0.72, 1.0), (0.78, 0.92)], m["raw"], 12, tones=[1.0, 1.1, 1.25], caps_tone=(1.0, 1.15))
    return [x.done()]


def rods(m):
    """The two rods from the eccentrics up to the tail's pin: a strap round each eccentric, a flat bar, an eye."""
    x = Mould("rods")
    low = SHAFT + Z * THROW
    for s in (-1, 1):
        e = X * s
        c, top = low + e * 2.8, TAIL_PIN + e * 2.8
        up = (top - c).normalized()
        x.turned(c, e, [(0.0, 1.0), (0.0, 1.42), (0.55, 1.42), (0.55, 1.0)], m["frame"], 12, (False, False), tones=[0.9, 1.45, 1.6, 1.2])
        for z in (-1, 1):                                                        # the strap's lugs
            x.box(Frame(c + e * 0.03 + Z * z * 1.35, Z * z, "+y"), 0.5, 0.9, 0.42, m["frame"], 0.08, tone=1.3)
        x.loft([[c + e * (0.05 + 0.45 * a) + Z * b * w + up * h for a, b in ((0, -1), (1, -1), (1, 1), (0, 1))] for h, w in ((1.25, 0.8), (2.0, 0.52), ((top - c).length - 1.2, 0.46), ((top - c).length - 0.5, 0.6))], m["frame"], tones=[1.4, 1.4, 1.5, 1.5])
        x.turned(top - e * 0.12, e, [(0, 0.95), (0.75, 0.95), (0.82, 0.62), (0.95, 0.56)], m["raw"], 9, tones=[0.9, 1.2, 1.1, 1.25])
    return [x.done()]
