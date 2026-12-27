"""What the Nodder is fitted with, made in the vehicle's space: the benches, the racks and the well's head with its gun on the free bed, and the two stages of
armour. All of it is the drillers' own stuff: rolled iron with a big X in it, pipe with its flanges, a tank's sheet, oiled planks."""
import math

import rigkit as wk
from rigkit import *  # noqa: F401,F403
from nodder_plan import *  # noqa: F401,F403

FLOOR_TOP = BED_Y + 0.07                                                         # over the gratings' frames: what stands on the bed stands here


def cross(x, m, a, b, c, d, out, w=0.95, t=0.24, lift=0.0, tone=1.15, mat=None):
    """The big X: flat bars from a to c and from b to d (the corners in order round) on a face that looks to out, a bolt where they cross."""
    out, mat = V(out).normalized(), mat or m["frame"]
    a, b, c, d = V(a), V(b), V(c), V(d)
    for p, q, over, k in ((a, c, lift, 1.0), (b, d, lift + t, 1.08)):
        side = out.cross(q - p).normalized()
        x.loft([[e + side * u * w / 2 + out * (over + v * t) for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for e in (p, q)], mat, side=[0.7, 1.15, 1.0, 1.15], points=[0.9, 0.9, 1.2, 1.2],
               shade=tone * k * wk._off(0.09), caps_tone=(1.7, 1.7))               # the ends lie in the corners, where the shade is black
    u, v = c - a, d - b                                                          # the crossing, seen from out
    k = (b - a).cross(v).dot(out) / u.cross(v).dot(out)
    nut(x, a + u * k + out * (lift + 2 * t), out, m["raw"], 0.42, 0.28)


def plank(x, m, a, b, up, w, t, tone=1.0):
    """A thick plank from a to b, w wide and t thick towards up, its long edges worn."""
    a, b = V(a), V(b)
    ex, ey, _ = wk._axes(b - a, up)
    ring = lambda p: [p + ex * u + ey * v for u, v in ((-w / 2, 0), (w / 2, 0), (w / 2, t - 0.1), (w / 2 - 0.12, t), (-w / 2 + 0.12, t), (-w / 2, t - 0.1))]
    x.loft([ring(p) for p in (a, a.lerp(b, 0.5), b)], m["wood"], points=[0.8, 0.8, 1.0, 1.2, 1.2, 1.0], tones=[tone * wk._off(0.08) for _ in range(3)], caps_tone=(0.8, 0.8))


def chest(name, m, at, w, d, h, turn=0.0, bands=(-0.3, 0.3)):
    """A chest of planks with a flat lid, iron bands round it and a rope handle at each end: at the middle of its foot, w across, d along, h high."""
    x, hw, hd = Mould(name), w / 2, d / 2
    lid = 0.62
    side = (h - lid) / 2
    for i in range(2):                                                           # its walls are two boards high
        e = 0.0 if i else 0.06
        x.box(Frame((0, side * i, 0), "+y", "+z"), w - e, d - e, side - 0.05, m["wood"], 0.07, tone=wk._off(0.12))
    x.box(Frame((0, h - lid, 0), "+y", "+z"), w + 0.3, d + 0.3, lid, m["wood"], 0.12, tone=1.12)
    long = d >= w
    for b in bands:
        c = V((0, 0, b * d)) if long else V((b * w, 0, 0))
        half, o = (hw, X) if long else (hd, Z)
        for s in (-1, 1):
            x.box(Frame(c + o * s * half + Y * (h - lid) / 2, o * s, "+y"), 0.75, h - lid, 0.16, m["iron"], 0.0, tone=1.15)
            x.box(Frame(c + o * s * (half + 0.15) + Y * (h - lid / 2), o * s, "+y"), 0.75, lid + 0.1, 0.16, m["iron"], 0.0, tone=1.2)
        x.box(Frame(c + Y * h, "+y", o), 0.75, 2 * half + 0.62, 0.14, m["iron"], 0.0, tone=1.25)
    for s in (-1, 1):
        o, u = (Z, X) if long else (X, Z)
        c = o * s * (hd if long else hw) + Y * h * 0.55
        for k in (-1, 1):
            x.box(Frame(c + u * k * 0.75, o * s, "+y"), 0.42, 0.7, 0.3, m["iron"], 0.0, tone=1.1)
        x.pipe([c + u * 0.75 + o * s * 0.3, c + o * s * 0.42 - Y * 0.75, c - u * 0.75 + o * s * 0.3], 0.17, m["rope"], 5, 1.0, 2)
    return moved([x.done()], *at, turn=turn)


# --- the bed's kits -----------------------------------------------------------------------------------------------------------------------------

def benches(m):
    """Two benches across the bed that look ahead: thick planks between frames of angle iron, a big X in each end, and before the first one a guard that
    keeps the feet out of the cranks and gives the hands something to hold."""
    x, ends = Mould("benches"), 5.95
    for z in ROWS:
        top = BENCH_Y + 4.42
        for w, tone in ((0.42, 1.0), (2.92, 1.08)):
            plank(x, m, (-ends + 0.1, top - 0.55, z + w), (ends - 0.1, top - 0.55, z + w), Y, 2.36, 0.55, tone)
        plank(x, m, (-ends + 0.1, BENCH_Y + 9.35, z - 1.28), (ends - 0.1, BENCH_Y + 9.35, z - 1.28), Z, 2.5, 0.5, 1.04)
        for px in (-ends, 0.0, ends):
            s = math.copysign(1, px) if px else 0
            if s:                                                                # an end: two posts and the X between them; the hind one is flat, the feet of those behind go past it
                x.bar((px - s * 0.17, FLOOR_TOP, z - 1.17), (px - s * 0.17, BENCH_Y + 10.7, z - 1.17), 0.34, 0.9, m["frame"], "+z", tones=[0.95, 1.1])
                wk._angle(x, (px, FLOOR_TOP, z + 4.1), (px, top - 0.5, z + 4.1), X * s, Z, 0.95, 0.28, m["frame"], tone=0.78)
                cross(x, m, (px, FLOOR_TOP + 0.45, z - 1.2), (px, FLOOR_TOP + 0.45, z + 3.7), (px, top - 1.25, z + 3.7), (px, top - 1.25, z - 1.2), X * s, 0.85, 0.2, 0.0, 0.95)
            else:
                x.bar((0, FLOOR_TOP - 0.02, z - 1.55), (0, BENCH_Y + 10.7, z - 1.55), 1.0, 0.45, m["frame"], "+z", tones=[1.0, 1.15])
                x.bar((0, FLOOR_TOP - 0.02, z + 3.5), (0, top - 0.6, z + 3.5), 1.0, 0.45, m["frame"], "+z", tones=[1.0, 1.1])
            x.bar((px - s * 0.53, top - 0.8, z - 1.5), (px - s * 0.53, top - 0.8, z + 3.9), 0.9, 0.5, m["frame"], tones=[1.05, 1.15])       # what the planks lie on
            for w in (0.42, 2.92):
                nut(x, (px - s * 0.5, top, z + w), "+y", m["raw"], 0.26, 0.12)
    parts, z = [x.done()], BED_Z1 - 0.42
    x = Mould("crankguard")
    x.pipe([(-ends, FLOOR_TOP, z), (-ends, 6.6, z), (ends, 6.6, z), (ends, FLOOR_TOP, z)], 0.4, m["lead"], 8, 1.3, 3, tones=[0.95, 0.95])
    for s in (-1, 1):
        x.turned((s * ends, FLOOR_TOP - 0.02, z), "+y", [(0, 0.85), (0.27, 0.85), (0.34, 0.55)], m["flange"], 8, tones=[0.8, 1.2, 1.1])
    x.bar((-ends, 4.6, z), (ends, 4.6, z), 0.3, 0.8, m["frame"], tones=[1.1, 1.1])
    n = 8
    for i in range(n):
        u = -ends + 2 * ends * (i + 0.5) / n
        x.bar((u, FLOOR_TOP - 0.03, z), (u, 4.7, z), 0.62, 0.2, m["frame"], "+z", (False, False), tones=[1.0, 1.15])
    return parts + [x.done()]


def heap(name, m, spots, x0, x1, z0, z1, y, ropes=(), along=(), seed=3):
    """Goods under a tied cover from x0 to x1 and z0 to z1, its hem at y. spots: what bulges under it (x, z, half widths across and along, height over y);
    ropes: the z of those across it, along: the x of those along it."""
    x, nx, nz = Mould(name), 14, 14
    us, vs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)], [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    tight = [(z, 0) for z in ropes] + [(u, 1) for u in along]

    def high(u, v):
        best = 0.0
        for cx, cz, hx, hz, h in spots:
            d = math.hypot(max(0.0, abs(u - cx) - hx), max(0.0, abs(v - cz) - hz))
            best = max(best, h - 1.55 * d ** 1.25 - 0.10 * h * ((u - cx) / hx) ** 2 * (d == 0) - 0.06 * h * ((v - cz) / hz) ** 2 * (d == 0))
        edge = min(u - x0, x1 - u, v - z0, z1 - v)
        best = min(best, 0.35 + edge * 3.4)                                      # it falls steeply to its hem
        pull = max([math.exp(-((u if k else v) - at) ** 2 / 0.5) for at, k in tight] or [0.0])
        fold = noise.noise(V((u * 0.55, v * 0.55, seed))) * 0.34 + noise.noise(V((u * 1.3, v * 1.3, seed + 4))) * 0.14
        return max(0.05, best + (fold - 0.26 * pull) * min(1.0, edge * 1.2))
    p = [[V((u, y + high(u, v), v)) for u in us] for v in vs]
    row = [[0.0] for _ in vs]
    for j in range(nz + 1):
        for i in range(nx):
            row[j].append(row[j][-1] + (p[j][i + 1] - p[j][i]).length)
    col = [[0.0] for _ in us]
    for i in range(nx + 1):
        for j in range(nz):
            col[i].append(col[i][-1] + (p[j + 1][i] - p[j][i]).length)
    mid = row[nz // 2][-1] / 2
    k = 1 / m["canvas"]["tile"]
    uv = lambda j, i: ((row[j][i] - row[j][-1] / 2 + mid) * k, col[i][j] * k)
    tone = lambda j, i: 0.72 + 0.34 * min(1.0, (p[j][i].y - y) / 3.0)
    x.new()
    for j in range(nz):
        for i in range(nx):
            ids = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            x.face([p[a][b] for a, b in ids], m["canvas"], [uv(a, b) for a, b in ids], [tone(a, b) for a, b in ids], Y)
    for at, kind in tight:
        n = 16
        line = []
        for i in range(n + 1):
            t = i / n
            u, v = (at, z0 + (z1 - z0) * t) if kind else (x0 + (x1 - x0) * t, at)
            line.append(V((u, y + max(0.0, high(u, v)) + 0.1, v)))
        x.pipe(line, 0.2, m["rope"], 5, 0.05, 1, tones=[1.0, 1.0])
    return [x.done()]


def racks(m):
    """A rig's cargo basket: posts and rails of angle iron with a big X in each bay, and in it what the crew takes along: three drums ahead, behind them a
    heap of goods under a tied cover, on its rails a bundle of pipes."""
    x, w, z0, z1, top = Mould("basket"), 6.05, BED_Z0 + 0.62, BED_Z1 - 0.62, 7.4
    mid = (z0 + z1) / 2
    for s in (-1, 1):
        for z, k in ((z0, -1), (z1, 1)):
            wk._angle(x, (s * w, FLOOR_TOP, z), (s * w, top + 0.5, z), X * s, Z * k, 1.25, 0.34, m["frame"], (0.5,), tone=0.78)
        x.bar((s * (w - 0.3), FLOOR_TOP, mid), (s * (w - 0.3), top, mid), 1.2, 0.6, m["frame"], X * s, (False, False), tones=[1.0, 1.15])
        for y in (top, FLOOR_TOP + 0.5):                                         # the rails
            x.bar((s * (w - 0.23), y - 0.45, z0 + 0.3), (s * (w - 0.23), y - 0.45, z1 - 0.3), 0.36, 0.95, m["frame"], tones=[1.1, 1.1])
        for a, b in ((z0 + 0.35, mid - 0.1), (mid + 0.1, z1 - 0.35)):
            cross(x, m, (s * w, FLOOR_TOP + 0.3, a), (s * w, FLOOR_TOP + 0.3, b), (s * w, top - 0.3, b), (s * w, top - 0.3, a), X * s, 1.05, 0.24, 0.02, 0.95)
    for z, k in ((z0, -1), (z1, 1)):
        x.bar((-w + 0.3, top - 0.45, z - k * 0.23), (w - 0.3, top - 0.45, z - k * 0.23), 0.36, 0.95, m["frame"], tones=[1.1, 1.1])
        x.bar((-w + 0.3, FLOOR_TOP + 0.5, z - k * 0.23), (w - 0.3, FLOOR_TOP + 0.5, z - k * 0.23), 0.36, 0.95, m["frame"], tones=[1.1, 1.1])
    cross(x, m, (-w + 0.35, FLOOR_TOP + 0.3, z0), (w - 0.35, FLOOR_TOP + 0.3, z0), (w - 0.35, top - 0.3, z0), (-w + 0.35, top - 0.3, z0), -Z, 1.05, 0.24, 0.02, 0.95)
    parts = [x.done()]
    for i, (u, mat) in enumerate(((-3.7, "flange"), (0.05, "lead"), (3.75, "other"))):
        parts += barrel(f"drum{i}", m, (u, FLOOR_TOP, z1 - 2.65 - 0.85 * (i == 1)), 1.8, 6.3, mat=m[mat])
    parts += heap("goods", m, [(-2.2, z0 + 3.1, 2.6, 2.2, 5.6), (2.9, z0 + 2.9, 1.9, 2.0, 6.7), (0.4, z0 + 7.6, 4.4, 1.5, 4.6)], -5.45, 5.45, z0 + 0.55, z1 - 5.5, FLOOR_TOP, (z0 + 2.9, z0 + 7.4), (0.7,))
    return parts


def wellhead(m):
    """The head of a well that stays behind where the Nodder has pumped: its pipe on two beams along the bed, propped by three legs, the gun's bed on its top flange. From its
    left arm, through a gear case, the gunner turns the gun with a valve's wheel; the gun swings over their head. On the right the rounds in their chest."""
    x, c, arm = Mould("wellhead"), V((GUN.x, FLOOR_TOP, GUN.z)), 5.17
    for s in (-1, 1):                                                            # what spreads its weight over the gratings
        ibeam(x, m["frame"], (c.x + s * 1.75, c.y + 0.45, c.z - 5.3), (c.x + s * 1.75, c.y + 0.45, c.z + 5.2), Y, 1.25, 0.9, f=0.24, e=0.18, tone=1.15)
    for z in (-4.7, 4.5):
        x.box(Frame((c.x, c.y + 0.9, c.z + z), "+y", "+z"), 5.0, 1.3, 0.36, m["frame"], 0.1, tone=1.1)
    base = c.y + 0.88
    x.box(Frame((c.x, base, c.z), "+y", "+z"), 5.2, 4.7, 0.5, m["iron"], 0.12, tone=1.1)
    for u in (-2.05, 2.05):
        for v in (-1.8, 1.8):
            nut(x, (c.x + u, base + 0.5, c.z + v), "+y", m["raw"], 0.36, 0.3)
    foot = base + 0.48
    y = lambda h: h - foot                                                       # heights in the vehicle's space along the pipe
    x.turned((c.x, foot, c.z), "+y", [(0, 1.95), (0.28, 1.95), (0.42, 1.5), (y(arm - 1.35), 1.32), (y(arm - 0.95), 1.85), (y(arm + 0.95), 1.85), (y(arm + 1.35), 1.32), (y(8.0), 1.2), (y(GUN.y - 0.75), 1.2)], m["lead"], 12, (False, False),
             tones=[0.8, 1.1, 0.85, 0.95, 1.12, 1.12, 0.95, 1.0, 0.85])
    x.flange((c.x, 7.35, c.z), "+y", 1.28, m["flange"], 12, studs=6)
    x.turned((c.x, GUN.y - 0.82, c.z), "+y", [(0, 1.15), (0.04, 2.3), (0.78, 2.4), (0.82, 2.3)], m["flange"], 12, (False, True), tones=[0.6, 1.0, 1.25, 1.1], caps_tone=(1, 0.95))
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        nut(x, (c.x + math.cos(a) * 1.75, GUN.y - 0.78, c.z + math.sin(a) * 1.75), "-y", m["raw"], 0.3, 0.3)
    x.oil.append(((c.x, 7.3, c.z), 3.2))
    # three legs hold it against the gun's kick: two ahead, one behind
    ring = 9.55
    x.turned((c.x, ring - 0.45, c.z), "+y", [(0, 1.15), (0.02, 1.6), (0.9, 1.6), (0.92, 1.15)], m["iron"], 12, (False, False), tones=[0.7, 1.15, 1.25, 0.8])
    for a, o in (((c.x + 1.9, c.y + 1.2, c.z + 4.5), V((0.62, 0, 1.0))), ((c.x - 1.9, c.y + 1.2, c.z + 4.5), V((-0.62, 0, 1.0))), ((c.x, c.y + 1.2, c.z - 4.7), V((0, 0, -1.0)))):
        o = o.normalized()
        b = V((c.x, ring, c.z)) + o * 1.35
        ibeam(x, m["frame"], a, b, o, 1.0, 1.15, f=0.24, e=0.17, tone=1.15)
        x.box(Frame(V(a) - Y * 0.08, "+y", o), 1.5, 1.7, 0.3, m["frame"], 0.08, tone=1.2)
    # the arms: a long one to the gunner's gear case, a short one shut by a blind flange
    g = V((GUNNER.x, arm, c.z))
    x.turned((c.x + 1.6, arm, c.z), X, [(0, 0.95), (0.25, 0.68), (g.x - 0.8 - c.x - 1.6, 0.68)], m["lead"], 9, (False, False), tones=[0.75, 1.0, 1.0])
    x.flange((c.x + 3.05, arm, c.z), X, 0.68, m["flange"], 9, studs=5)
    x.turned((g.x - 1.0, arm, c.z), X, [(0, 0.85), (0.12, 1.1), (1.85, 1.1), (2.0, 0.85), (2.25, 0.4)], m["iron"], 10, tones=[0.85, 1.15, 1.15, 1.2, 1.25])
    x.turned((c.x - 1.6, arm, c.z), -X, [(0, 0.95), (0.25, 0.68), (1.5, 0.68)], m["lead"], 9, (False, False), tones=[0.75, 1.0, 1.0])
    x.flange((c.x - 3.2, arm, c.z), -X, 0.68, m["flange"], 9, studs=5, blind=True)
    parts = [x.done()]
    parts += helm("traverse", m, tuple(GUNNER), g.z - 0.95)
    parts += seat("gunner", m, tuple(GUNNER), FLOOR_TOP, 4.4, height=4.9)
    parts += chest("rounds", m, (-4.6, FLOOR_TOP, -23.95), 2.9, 4.4, 3.3)
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------------

def scrap(m):
    """The first stage: whatever lay about, hung on what is hit first, with gaps everywhere: a corrugated sheet before the driver's shins and an old tank's
    lid beside it, a piece of a tank's wall at the driver's side, a grating at the passenger's, another sheet tied on the post beside the engine."""
    parts, x = [], Mould("shins")
    bar = V((0, 1.0, SEAT_Z + 9.6))
    f = Frame((-3.35, 2.35, bar.z + 0.62), (0, 0.16, 1))
    wk._corrugated(x, f, 6.3, 6.0, m["sheet"], ragged=0.55)
    for u in (-2.0, 1.9):                                                        # two straps over the bar
        x.box(f, 0.75, 1.7, 0.18, m["frame"], 0.0, z=0.45, u=u, v=-1.1, tone=1.2)
        for v in (-1.65, -0.55):
            x.rivet(f.p(u, v, 0.62), f.out, m["raw"], 0.3, 1.2)
        x.box(Frame((f.at.x + u, 1.55, bar.z), "+y", "+z"), 0.75, 1.5, 0.18, m["frame"], 0.0, tone=1.2)
    parts.append(x.done())
    x, f = Mould("oldlid"), Frame((1.95, 2.35, bar.z + 0.6), (0.05, 0.1, 1))
    x.turned(f.at, f.out, [(-0.1, 1.95), (0.0, 2.15), (0.4, 2.15), (0.5, 1.9), (0.78, 1.2), (0.9, 0.4)], m["paint"], 14, (True, True), up=f.up, tones=[0.7, 0.9, 1.1, 0.95, 0.9, 0.85], caps_tone=(0.6, 0.85))
    for i in range(7):                                                           # one bolt of eight is missing
        a = math.tau * (i + 0.5) / 8
        x.rivet(f.p(math.cos(a) * 1.95, math.sin(a) * 1.95, 0.42), f.out, m["raw"], 0.26, 1.2)
    for u in (-1.0, 1.0):
        x.pipe([f.p(u, -0.6, -0.1), f.p(u * 1.05, -1.4, -1.15), f.p(u, -0.3, -1.25), f.p(u, 0.3, -0.15)], 0.16, m["rope"], 5, 0.4, 1)
    parts.append(x.done())

    # the piece of a tank's wall: a shallow curve seen from above, its upper edge as the torch left it, its paint clear of the picture's dark foot
    x, zs = Mould("tankwall"), [SEAT_Z - 1.6 + 7.6 * i / 8 for i in range(9)]
    bulge = lambda i: -(GIRDER_X + 0.95) - 0.95 * math.sin(math.pi * (i + 0.6) / 9.6)
    tops = [4.4, 4.9, 5.2, 5.4, 5.3, 5.5, 5.1, 4.6, 3.5]
    x.new().shift = (0.0, 0.0)
    levels = [-1.0, 1.0, 3.0, None]
    at = lambda j, i, e: V((bulge(i) - e, levels[j] if levels[j] is not None else tops[i], zs[i]))
    for i in range(8):
        for j in range(3):
            for e, way in ((0.3, -1), (0.0, 1)):
                four = [at(j, i, e), at(j, i + 1, e), at(j + 1, i + 1, e), at(j + 1, i, e)]
                t = [(0.55 if q == 2 else 1.0) * (1.0 if way < 0 else 0.7) * wk._off(0.05) for q in (j, j, j + 1, j + 1)]
                x.face(four, m["paint"], [(0.23 + p.z / 24, 0.10 + (5.6 - p.y) / 24) for p in four], t, X * way)
        for j in (0, 3):
            x.face([at(j, i, 0.0), at(j, i + 1, 0.0), at(j, i + 1, 0.3), at(j, i, 0.3)], m["burnt" if j else "raw"], None, 0.9, Y * (1 if j else -1))
    for i, way in ((0, -1), (8, 1)):
        for j in range(3):
            x.face([at(j, i, 0.0), at(j + 1, i, 0.0), at(j + 1, i, 0.3), at(j, i, 0.3)], m["burnt"], None, 0.9, Z * way)
    for i in (1, 6):                                                             # on two posts that stand on the girder
        z = zs[i] + 0.4
        x.bar((-GIRDER_X - 0.45, TOP - 0.9, z), (-GIRDER_X - 0.95, 3.9, z), 0.9, 0.5, m["frame"], "+x", tones=[1.0, 1.15])
        for y in (0.4, 2.9):
            nut(x, (bulge(i) - 0.32, y, z), "-x", m["raw"], 0.36, 0.24)
    parts.append(x.done())

    # at the passenger's side a piece of floor grating, and on the post's left legs the other sheet
    g = Frame((GIRDER_X + 0.75, 1.75, SEAT_Z + 2.3), (1, 0.12, 0))
    parts += upright_grating("oldgrating", m, g, 7.0, 4.6)
    x = Mould("engineside")
    hind, front, n, up = post_side(1)
    mid = hind(3.9).lerp(front(3.9), 0.5)
    f = Frame(mid + n * 0.95, n, up + Z * 0.05)
    wk._corrugated(x, f, 8.6, 5.3, m["sheet"], ragged=0.6)
    parts.append(x.done())
    x = Mould("ties")
    for h, u, v in ((g, -2.4, -1.45), (g, 2.4, -1.4)):                            # hung on the girder's chord by two hooks
        c = h.p(u, v, -0.05)
        x.box(Frame((GIRDER_X + 0.55, TOP + 0.02, c.z), "+y", "+x"), 0.8, 1.6, 0.18, m["frame"], 0.0, tone=1.2)
        x.box(h, 0.8, 1.6, 0.16, m["frame"], 0.0, u=u, v=v + 0.28, z=-0.2, tone=1.1)
    for leg, y, u in ((hind, 5.6, 1.7), (front, 5.6, -1.7), (hind, 2.7, 1.2), (front, 2.7, -1.2)):       # a turn of rope through the sheet and round the leg
        c = leg(y) + n * 1.32
        k = Z * math.copysign(0.75, u)
        x.pipe([c - k + up * 0.25, c - k * 0.8 + n * 0.12, c + k * 0.8 + n * 0.12, c + k - up * 0.2, c + k - n * 1.5 - up * 0.2, c - k - n * 1.5 + up * 0.25, c - k + up * 0.25], 0.18, m["rope"], 5, 0.3, 1)
    parts.append(x.done())
    return parts


def wall(x, mat, corners, out, thick=0.3, nu=4, nv=4, tone=1.0, rim=0.74, raw=None):
    """A painted plate over four corners (below: two, then above: two, in order round), thick towards out, fine enough for its paint to be worn: dark at its rim,
    uneven over its middle."""
    a, b, c, d = (V(p) for p in corners)
    out = V(out).normalized()
    p = [[a.lerp(b, i / nu).lerp(d.lerp(c, i / nu), j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    along, top = (b - a).normalized(), max(q.y for q in (a, b, c, d))
    t = [[tone * wk._off(0.07) * (rim if i in (0, nu) or j in (0, nv) else 1.0) for i in range(nu + 1)] for j in range(nv + 1)]
    x.new().shift, place = (0.0, 0.0), (wk.RNG.random(), wk.RNG.random())
    for j in range(nv):
        for i in range(nu):
            ids = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            four = [p[q][r] + out * thick for q, r in ids]
            x.face(four, mat, [(place[0] + q.dot(along) / mat["tile"], place[1] + (top - q.y) / mat["tile"]) for q in four], [t[q][r] for q, r in ids], out)
    x.face([a, b, c, d], mat, None, 0.6 * tone, -out)
    mid = (a + b + c + d) / 4
    for q, r in ((a, b), (b, c), (c, d), (d, a)):
        x.face([q, r, r + out * thick, q + out * thick], raw or mat, None, 1.15, (q + r) / 2 - mid)


def post_side(s):
    """The post's side s (1 left) for what is fixed on it: its hind and its front leg's middle as functions of the height, the way it looks, its up along the slope."""
    foot, head = ([V((PUMP_X + s * q, h, z)) for z in reversed(zs)] for q, h, zs in ((FOOT_X, FOOT_Y, FOOT_Z), (HEAD_X, HEAD_Y, HEAD_Z)))
    n = (head[0] + head[1] - foot[0] - foot[1]).cross(Z).normalized()
    n = n if n.x * s > 0 else -n
    up = Z.cross(n) if Z.cross(n).y > 0 else n.cross(Z)
    leg = lambda i: lambda y: foot[i].lerp(head[i], (y - FOOT_Y) / (HEAD_Y - FOOT_Y))
    return leg(0), leg(1), n, up


def upright_grating(name, m, f, w, h, pitch=1.3):
    """A piece of floor grating on edge: a frame of flat iron, its bars upright, a tie across."""
    x = Mould(name)
    for v in (-h / 2 + 0.25, h / 2 - 0.25):
        x.box(f, w, 0.5, 0.62, m["frame"], 0.06, v=v, tone=1.2)
    for u in (-w / 2 + 0.25, w / 2 - 0.25):
        x.box(f, 0.5, h - 1.0, 0.62, m["frame"], 0.06, u=u, tone=1.2)
    n = round((w - 1.0) / pitch)
    for i in range(n):
        x.box(f, 0.4, h - 0.9, 0.42, m["deck"], 0.0, (False, False), z=0.1, u=-w / 2 + 0.5 + (w - 1.0) * (i + 0.5) / n, tone=wk._off(0.12) * 1.1)
    x.box(f, w - 0.9, 0.4, 0.2, m["deck"], 0.0, (True, False), z=0.0, tone=0.95)
    return [x.done()]


# The doghouse, the drillers' cabin, which the plates make of the riders' place: half its width, its back, its front (upright up to KNEE, from there leaning back
# to the roof's edge at BROW), the roof's underside. It stays under the beam at the bottom of its swing and behind the horse head's tip.
CAB_X, CAB_BACK, CAB_FRONT, KNEE, BROW = 6.45, 10.55, 19.05, 5.0, 17.5
ROOF = lambda z: 9.45 + (z - CAB_BACK) * 0.07


def plates(m):
    """The second stage: the doghouse over both seats, tank plate on angle iron with the big X on its doors, a slit under a flap for the driver, a corrugated roof;
    and a plate with louvres on the post beside the engine."""
    parts, x = [], Mould("doghouse_frame")
    brow, knee, high = V((0, ROOF(BROW), BROW)), V((0, KNEE, CAB_FRONT)), ROOF(CAB_BACK)
    lean = (brow - knee).normalized()                                             # the front's upper half
    look = X.cross(lean) if X.cross(lean).z > 0 else lean.cross(X)
    for s in (-1, 1):
        c, o = X * s * (CAB_X - 0.08), X * s
        wk._angle(x, c + V((0, TOP, CAB_BACK)), c + V((0, high, CAB_BACK)), o, -Z, 0.9, 0.3, m["frame"], (0.5,), tone=0.85)
        wk._angle(x, c + V((0, TOP, CAB_FRONT + 0.36)), c + knee + Z * 0.36 - Y * 0.06, o, Z, 0.9, 0.3, m["frame"], tone=0.85)
        wk._angle(x, c + knee + look * 0.36, c + brow + look * 0.36 - lean * 0.06, o, look, 0.9, 0.3, m["frame"], tone=0.85)
        x.bar(c + V((-s * 0.5, high - 0.4, CAB_BACK)), c + brow + V((-s * 0.5, -0.4, 0)), 0.6, 0.8, m["frame"], tones=[1.0, 1.0])
    x.bar((-CAB_X + 0.3, high - 0.46, CAB_BACK + 0.36), (CAB_X - 0.3, high - 0.46, CAB_BACK + 0.36), 0.6, 0.8, m["frame"], tones=[1.0, 1.0])
    x.bar(brow + V((-CAB_X + 0.3, -0.45, -0.1)), brow + V((CAB_X - 0.3, -0.45, -0.1)), 0.6, 0.8, m["frame"], tones=[1.0, 1.0])
    parts.append(x.done())

    x, e = Mould("doghouse"), CAB_X - 0.15
    on = lambda u, v: knee + X * u + lean * v                                     # a point of the front's upper half
    long = (brow - knee).length
    slit = (-5.3, -0.75, (6.55 - KNEE) / lean.y, (7.95 - KNEE) / lean.y)           # from the driver's right to the middle, over and under the eyes
    wall(x, m["plate"], [(-e, TOP + 0.05, CAB_FRONT), (0.05, TOP + 0.05, CAB_FRONT), (0.05, KNEE, CAB_FRONT), (-e, KNEE, CAB_FRONT)], Z, nu=4, nv=3)
    wall(x, m["plate"], [(0.13, TOP + 0.05, CAB_FRONT), (e, TOP + 0.05, CAB_FRONT), (e, KNEE, CAB_FRONT), (0.13, KNEE, CAB_FRONT)], Z, nu=4, nv=3, tone=0.94)
    wall(x, m["plate"], [on(0.13, 0.05), on(e, 0.05), on(e, long), on(0.13, long)], look, nu=4, nv=3)                      # the passenger's half is closed
    wall(x, m["plate"], [on(-e, 0.05), on(0.05, 0.05), on(0.05, slit[2]), on(-e, slit[2])], look, nu=4, nv=1, rim=0.85)
    wall(x, m["plate"], [on(-e, slit[3]), on(0.05, slit[3]), on(0.05, long), on(-e, long)], look, nu=4, nv=1, rim=0.85, tone=0.92)
    for u0, u1 in ((-e, slit[0]), (slit[1], 0.05)):
        wall(x, m["plate"], [on(u0, slit[2]), on(u1, slit[2]), on(u1, slit[3]), on(u0, slit[3])], look, nu=1, nv=1, rim=0.9)
    front = Frame(knee, look, lean)
    for v in (slit[2] - 0.2, slit[3] + 0.2):                                      # the slit's frame
        x.box(front, slit[1] - slit[0] + 1.0, 0.45, 0.3, m["frame"], 0.0, u=(slit[0] + slit[1]) / 2, v=v, z=0.28, tone=1.15)
    g = Frame(front.p((slit[0] + slit[1]) / 2, slit[3] + 0.42, 0.62), (0, 1, -0.32), (0, 0.32, 1))                     # its flap, propped open
    wall(x, m["plate"], [g.p(-2.6, 0.0), g.p(2.6, 0.0), g.p(2.6, 2.1), g.p(-2.6, 2.1)], g.out, 0.24, 3, 1, rim=0.85)
    x.turned(g.p(-2.4, -0.05, 0.05), X * math.copysign(1, g.across.x), [(0, 0.28), (4.8, 0.28)], m["frame"], 6, tones=[1.1, 1.1])
    for u in (-2.2, 2.2):
        x.pipe([g.p(u, 1.75, -0.05), front.p((slit[0] + slit[1]) / 2 + u * math.copysign(1, g.across.x), slit[2] - 0.2, 0.5)], 0.17, m["raw"], 5, tones=[1.1, 1.1])
    x.box(Frame((0.09, (TOP + KNEE) / 2, CAB_FRONT + 0.28), "+z"), 0.9, KNEE - TOP - 0.3, 0.2, m["frame"], 0.0, tone=1.15)                       # the strap over the joint in the middle
    x.box(front, 0.9, long - 0.2, 0.2, m["frame"], 0.0, u=0.09, v=long / 2, z=0.28, tone=1.15)
    x.box(front, 2 * e, 0.8, 0.2, m["frame"], 0.0, v=0.0, z=0.3, tone=1.2)
    for u in (-5.3, -3.6, -1.7, 1.9, 3.7, 5.3):
        nut(x, front.p(u, 0.0, 0.5), look, m["raw"], 0.3, 0.2)
    for u, v in ((1.0, long - 0.7), (5.2, long - 0.7), (1.0, 2.2), (5.2, 2.2)):
        nut(x, front.p(u, v, 0.3), look, m["raw"], 0.3, 0.2)
    x.turned((-SEAT_X, 1.05, CAB_FRONT + 0.25), (0, -0.42, 0.91), [(0, 0.95), (0.35, 0.95), (0.45, 0.5)], m["flange"], 8, tones=[0.8, 1.2, 1.1])              # the wheel's column goes through here

    for s in (-1, 1):                                                            # the sides: a door between two fixed pieces, all under the roof
        o, at = X * s, lambda y, z: V((s * CAB_X, y, z))
        z0, z1 = CAB_BACK + 0.95, 17.0
        corners = lambda a, b: [at(TOP + 0.1, a), at(TOP + 0.1, b), at(ROOF(b) - 0.1, b), at(ROOF(a) - 0.1, a)]
        wall(x, m["plate"], corners(z0, z1), o, 0.3, 4, 5)
        wall(x, m["plate"], [at(TOP + 0.1, z1 + 0.08), at(TOP + 0.1, CAB_FRONT + 0.2), at(KNEE, CAB_FRONT + 0.2), at(KNEE, z1 + 0.08)], o, 0.24, 1, 2, tone=0.92, rim=0.9)
        wall(x, m["plate"], [at(KNEE, z1 + 0.08), at(KNEE, CAB_FRONT + 0.2), at(ROOF(BROW) - 0.1, BROW + 0.1), at(ROOF(BROW) - 0.1, z1 + 0.08)], o, 0.24, 1, 2, tone=0.92, rim=0.9)
        w = 0.32
        cross(x, m, at(0.75, z0 + 0.4) + o * w, at(0.75, z1 - 0.4) + o * w, at(6.0, z1 - 0.4) + o * w, at(6.0, z0 + 0.4) + o * w, o, 1.0, 0.24, 0.0, 1.0)
        x.box(Frame(at(6.55, (z0 + z1) / 2) + o * w, o, "+y"), z1 - z0 - 0.2, 0.75, 0.24, m["frame"], 0.0, tone=1.05)
        x.box(Frame(at(7.95, (z0 + z1) / 2 + 0.5) + o * w, o, "+y"), 2.6, 1.15, 0.22, m["frame"], 0.06, tone=1.15)                               # a shutter over the side's sight hole
        for y in (1.2, 5.6):                                                     # its hinges
            x.turned(at(y - 0.75, z0 - 0.02) + o * 0.42, Y, [(0, 0.34), (1.5, 0.34)], m["raw"], 7, tones=[0.9, 1.15])
        x.pipe([at(3.0, z1 - 0.5) + o * 0.5, at(3.0, z1 - 0.5) + o * 1.0, at(4.8, z1 - 0.5) + o * 1.0, at(4.8, z1 - 0.5) + o * 0.5], 0.17, m["raw"], 5, 0.3, 1, tones=[1.2, 1.2])
    x.box(Frame((0, (6.95 + high) / 2, CAB_BACK - 0.05), "-z", "+y"), 2 * CAB_X - 1.6, high - 6.95, 0.26, m["frame"], 0.08, tone=0.95)                   # behind the heads, over the radiator
    parts.append(x.done())

    x = Mould("doghouse_roof")
    a, b = V((0, ROOF(CAB_BACK) + 0.02, CAB_BACK)), brow + Y * 0.02
    along = (b - a).normalized()
    f = Frame(a.lerp(b, 0.5) + along * 0.15, along.cross(X) if along.cross(X).y > 0 else X.cross(along), along)
    wk._corrugated(x, f, 2 * CAB_X + 1.1, (b - a).length + 1.5, m["sheet"], ragged=0.25)
    for v in (-2.4, 2.5):
        x.box(f, 2 * CAB_X + 0.7, 0.75, 0.22, m["frame"], 0.0, z=0.45, v=v, tone=1.1)
        for u in (-5.6, 0.0, 5.6):
            nut(x, f.p(u, v, 0.66), f.out, m["raw"], 0.3, 0.2)
    parts.append(x.done())

    x = Mould("engineplate")                                                     # on the post's left side
    hind, fore, n, up = post_side(1)
    low, tall, off = 1.75, 6.9, n * 1.02
    corners = [hind(low) - Z * 0.55, fore(low) + Z * 0.55, fore(tall) + Z * 0.55, hind(tall) - Z * 0.55]
    plate(x, m["frame"], [c + off for c in corners], n, 0.3, [hind(low + 0.6) + off, fore(low + 0.6) + off, hind(tall - 0.7) + off, fore(tall - 0.7) + off], 0.0, 1.0, m["raw"], 0.36)
    for i in range(3):
        y = 2.75 + 1.15 * i
        c = hind(y).lerp(fore(y), 0.5) + off + n * 0.3
        half = (fore(y).z - hind(y).z) / 2 - 1.15
        x.loft([[c + Z * k * half + up * v + n * w for v, w in ((-0.28, -0.02), (0.34, -0.02), (0.26, 0.1), (-0.28, 0.5))] for k in (-1, 1)], m["frame"], points=[0.5, 0.95, 1.05, 1.15])
        x.new().face([c + Z * k * (half - 0.06) + up * -0.3 + n * w for k, w in ((-1, 0.02), (1, 0.02), (1, 0.42), (-1, 0.42))], m["hole"], None, 0.6, -up)
    return parts + [x.done()]


def skirts(m):
    """What the second stage has before the tyres (balloon tyres leave no room for it): a skirt outside the twins, clear of the widest others, and a length of casing pushed over
    each end of the drill pipe, behind which the front ones turn."""
    x, (wx, wz) = Mould("skirts"), REAR
    out = wx + 3.55
    for s in (-1, 1):                                                            # on two arms ahead of the twins and behind
        o = X * s
        shape = [(-5.6, -1.6), (-4.4, -3.1), (4.2, -3.1), (5.4, -1.6), (5.4, 0.75), (-5.6, 0.75)]
        plate(x, m["frame"], [V((s * out, TOP + 0.3 + v, wz + u)) for u, v in shape], o, 0.3, [], 0.0, 1.0)
        for u in (-5.05, 4.85):
            x.bar((s * (GIRDER_X + 0.7), TOP - 0.75, wz + u), (s * (out + 0.02), TOP - 0.2, wz + u), 0.8, 0.8, m["frame"], tones=[1.0, 1.1])
            for v in (-0.35, 0.45):
                nut(x, (s * (out + 0.3), TOP - 0.2 + v, wz + u), o, m["raw"], 0.32, 0.22)
        c = V((s * 7.0, -3.05, Z1 + 2.24))                                        # the casing
        x.turned(c, o, [(0.3, 1.15), (0, 1.3), (0, 1.6), (4.1, 1.6), (4.1, 1.2)], m["lead"], 12, (False, True), tones=[0.4, 0.9, 0.95, 0.95, 0.9], caps_tone=(1, 0.45))
        for u in (0.55, 3.55):
            x.turned(c + o * u, o, [(-0.4, 1.58), (-0.38, 1.72), (0.38, 1.72), (0.4, 1.58)], m["flange"], 12, (False, False), tones=[0.7, 1.2, 1.2, 0.7])
    return [x.done()]


__all__ = ["benches", "racks", "wellhead", "scrap", "plates", "skirts"]
