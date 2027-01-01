"""What the Keg is fitted with, made in the vehicle's space: on its bed the benches, the racks or the gun's pedestal, and the two stages of armour. All of it is
what lies about at the wells: rolled and flat iron, floor gratings, boards, a tank's plate."""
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
    """Two benches across the bed that look ahead: thick planks between frames of angle iron, a big X in each end. Those on the first one have the headboard to
    brace their feet against."""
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
                wk._angle(x, (px, FLOOR_TOP, z + 4.1), (px, top - 0.55, z + 4.1), X * s, Z, 0.95, 0.28, m["frame"], tone=0.78)
                cross(x, m, (px, FLOOR_TOP + 0.45, z - 1.2), (px, FLOOR_TOP + 0.45, z + 3.7), (px, top - 1.25, z + 3.7), (px, top - 1.25, z - 1.2), X * s, 0.85, 0.2, 0.0, 0.95)
            else:
                x.bar((0, FLOOR_TOP - 0.02, z - 1.55), (0, BENCH_Y + 10.7, z - 1.55), 1.0, 0.45, m["frame"], "+z", tones=[1.0, 1.15])
                x.bar((0, FLOOR_TOP - 0.02, z + 3.5), (0, top - 0.6, z + 3.5), 1.0, 0.45, m["frame"], "+z", tones=[1.0, 1.1])
            x.bar((px - s * 0.53, top - 0.8, z - 1.5), (px - s * 0.53, top - 0.8, z + 3.9), 0.9, 0.5, m["frame"], tones=[1.05, 1.15])       # what the planks lie on
            for w in (0.42, 2.92):
                nut(x, (px - s * 0.5, top, z + w), "+y", m["raw"], 0.26, 0.12)
    return [x.done()]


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


def pedestal(m):
    """The gun's stand beside its gunner: three legs on two light beams across from girder to girder, so that the gratings carry neither its weight nor its kick. A rolled
    one ahead, in the middle: a harpoon gun has a plate for a foot on either side of it. Two of angle iron behind, a big X between them, a flat iron from each to the front
    one; on top the plate the gun is bolted on. The gunner sits low, under the gun's swing, and turns the gun by the wheel: its column goes into a gear case before
    their knees, from there one shaft leads across and another back into the case in the stand's middle, from which one goes up to the gun. Ahead of their feet the
    rounds in their chest."""
    x, c, g = Mould("pedestal"), V((GUN.x, FLOOR_TOP, GUN.z)), V((GUNNER.x, 5.2, GUNNER.z + 6.75))
    beam, head = 0.72, GUN.y - 0.4
    foot = c.y + beam
    up = lambda y: (y - foot) / (head - foot)
    leg = lambda s, y: V((c.x + s * (2.5 - 1.3 * up(y)), y, c.z - 3.98 + 3.1 * up(y)))          # a hind leg's outer corner at a height
    fore = lambda y: V((c.x, y, c.z + 3.75 - 2.8 * up(y)))                         # the front one's middle
    for k in (-1, 1):
        z = c.z + k * 3.7                                                        # before and behind the seat's feet
        ibeam(x, m["frame"], (-6.05, c.y + beam / 2, z), (6.05, c.y + beam / 2, z), Y, 0.68, beam, f=0.2, e=0.15, tone=1.2)
        for s in (-1, 1):
            nut(x, (s * 5.7, foot, z), "+y", m["raw"], 0.26, 0.18)
    ibeam(x, m["frame"], fore(foot - 0.02), fore(head), Z, 0.78, 0.85, f=0.2, e=0.14, tone=1.1)
    x.box(Frame(fore(foot) - Y * 0.03, "+y", "+z"), 1.9, 0.74, 0.24, m["frame"], 0.0, tone=1.15)
    for s in (-1, 1):
        nut(x, fore(foot) + V((s * 0.68, 0.2, -0.05)), "+y", m["raw"], 0.24, 0.18)
        wk._angle(x, leg(s, foot - 0.02), leg(s, head), X * s, -Z, 0.95, 0.27, m["frame"], (0.45,), tone=1.05)
        nut(x, leg(s, foot) + V((-s * 0.6, 0, 0.28)), "+y", m["raw"], 0.24, 0.3)
        p, q = fore(2.25) + V((s * 0.5, 0, 0.3)), leg(s, 5.0) + V((s * 0.11, 0, 0.05))
        x.bar(p, q, 0.22, 0.85, m["frame"], tones=[1.15, 1.1])
        for e, d in ((p, q - p), (q, p - q)):
            nut(x, e + d.normalized() * 0.42 + X * s * 0.11, X * s, m["raw"], 0.26, 0.18)
    a, b = leg(-1, 5.9), leg(1, 5.9)
    x.bar(a - Z * 0.11, b - Z * 0.11, 0.22, 0.85, m["frame"], tones=[1.1, 1.15])
    for q in (a + X * 0.45, b - X * 0.45):
        nut(x, q - Z * 0.22, -Z, m["raw"], 0.26, 0.18)
    a, b, d, e = leg(-1, foot + 0.4) + X * 0.5, leg(1, foot + 0.4) - X * 0.5, leg(1, 5.15) - X * 0.5, leg(-1, 5.15) + X * 0.5
    out = (b - a).cross(e - a)
    cross(x, m, a, b, d, e, out if out.z < 0 else -out, 0.85, 0.18, 0.0, 1.0)
    x.turned((c.x, head - 0.02, c.z), Y, [(0, 1.7), (0.1, 1.8), (0.34, 1.8), (0.42, 1.72)], m["iron"], 8, tones=[0.8, 1.1, 1.25, 1.2], caps_tone=(0.8, 1.2), start=math.pi / 8)           # what the gun stands on
    for u, v in ((-1.25, 0.3), (1.25, 0.3), (-0.75, 1.1), (0.75, 1.1)):
        nut(x, (c.x + u, head - 0.02, c.z + v), "-y", m["raw"], 0.26, 0.24)
    # From the wheel to the gun: the gunner's gear case, the shaft across, the one back beside the front leg, the case in the stand's middle, the one up.
    side = c.x + 1.0
    x.turned((g.x - 0.85, g.y + 0.08, g.z), X, [(0, 0.6), (0.1, 0.8), (1.6, 0.8), (1.7, 0.6)], m["iron"], 10, tones=[0.85, 1.15, 1.2, 1.1])
    x.turned((side - 0.7, g.y, g.z), X, [(0, 0.46), (0.1, 0.66), (1.3, 0.66), (1.4, 0.3), (g.x - 0.05 - side, 0.3)], m["iron"], 9, (True, False), tones=[0.9, 1.2, 1.15, 0.95, 1.05])
    x.turned((side, g.y, g.z - 0.5), -Z, [(0, 0.27), (g.z - c.z - 1.0, 0.27)], m["iron"], 8, (False, False), tones=[1.05, 0.95])
    x.bar((c.x - 1.4, 4.54, c.z), (c.x + 1.4, 4.54, c.z), 1.0, 0.24, m["frame"], tones=[1.0, 1.0])
    x.box(Frame((c.x + 0.45, 4.64, c.z), "+y", "+z"), 2.0, 1.05, 1.1, m["iron"], 0.14, tone=1.15)
    x.turned((c.x, 5.7, c.z), Y, [(0, 0.48), (0.2, 0.48), (0.24, 0.27), (head - 5.7, 0.27)], m["iron"], 9, (False, False), tones=[0.9, 1.15, 1.0, 1.0])
    for u in (g.x, side):
        strap(x, m["frame"], [(u, g.y - 0.55, g.z + 0.3), (u, c.y + 0.02, g.z + 0.3), (u, c.y + 0.02, g.z + 1.35)], -X, 0.8, 0.22, 1.1)
        nut(x, (u, c.y + 0.24, g.z + 0.98), "+y", m["raw"], 0.26, 0.18)
    parts = [x.done()]
    parts += helm("traverse", m, tuple(GUNNER), g.z - 0.55)
    parts += seat("gunner", m, tuple(GUNNER), FLOOR_TOP, 4.4, height=4.9)
    parts += chest("rounds", m, (3.3, FLOOR_TOP, -11.9), 4.4, 2.9, 3.3)
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------------

def cut(x, mat, at, out, us, vs, holes=(), thick=0.28, tone=1.0, rim=0.74, worn=0.3):
    """A flat plate, its back on the surface at(u, v) over the grid of us and vs but for the cells (i, j) of holes; thick towards out, along its edges and round its
    holes a narrow dark rim, uneven over its middle."""
    out, middle, k = V(out).normalized(), lambda q: (q[0] + q[-1]) / 2, 1 / mat["tile"]

    def finer(q, line, unit):
        """The grid's lines, and one close to each edge and each side of a hole; unit: how long one of its steps is."""
        n, e = len(q) - 1, worn / unit
        ends = {0, n} | {i + d for i in line for d in (0, 1)}
        return sorted([*q, *(q[i] + d * e for i in ends for d in (-1, 1) if 0 <= i + d <= n and abs(q[i + d] - q[i]) > 2.2 * e)])
    fu = finer(us, {i for i, _ in holes}, (V(at(us[-1], middle(vs))) - V(at(us[0], middle(vs)))).length / (us[-1] - us[0]))
    fv = finer(vs, {j for _, j in holes}, (V(at(middle(us), vs[-1])) - V(at(middle(us), vs[0]))).length / (vs[-1] - vs[0]))
    nu, nv, lift = len(fu) - 1, len(fv) - 1, out * thick
    cell = lambda q, f, i: sum(c <= middle(f[i:i + 2]) for c in q) - 1
    solid = lambda i, j: 0 <= i < nu and 0 <= j < nv and (cell(us, fu, i), cell(vs, fv, j)) not in holes
    p = [[V(at(u, v)) for u in fu] for v in fv]
    run = lambda line: [sum((b - a).length for a, b in zip(line[:i], line[1:i + 1])) * k for i in range(len(line))]
    lu, lv = run(p[nv // 2]), run([row[nu // 2] for row in p])
    t = [[tone * wk._off(0.07) * (1.0 if all(solid(a, b) for a in (i - 1, i) for b in (j - 1, j)) else rim) for i in range(nu + 1)] for j in range(nv + 1)]
    x.new()
    for j in range(nv):
        for i in range(nu):
            if not solid(i, j):
                continue
            ids = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            uv, mid = [(lu[b], -lv[a]) for a, b in ids], sum((p[a][b] for a, b in ids), V((0, 0, 0))) / 4
            x.face([p[a][b] + lift for a, b in ids], mat, uv, [t[a][b] for a, b in ids], out)
            x.face([p[a][b] for a, b in ids], mat, uv, 0.62 * tone, -out)
            for q, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                if not solid(i + di, j + dj):
                    a, b = (p[c][d] for c, d in (ids[q], ids[(q + 1) % 4]))
                    x.face([a, b, b + lift, a + lift], mat, None, 1.15 * tone, (a + b) / 2 - mid)


def scrap(m):
    """The first stage: whatever lay about, over what is hit first, with gaps everywhere: two boards on the rail before the riders' chests, a piece of plate at the
    driver's side and a floor grating at the passenger's, both short enough to climb in before them; a corrugated sheet beside the cylinders, open above and short of the
    flywheel; and before the boiler, as high as its fire and its water, a piece cut out of an old tank's wall, which leaves its door free."""
    x, parts = Mould("railboards"), []
    front = RAIL.z + 0.44
    for y, w, a, b, tone in ((3.82, 1.4, -6.05, 5.6, 1.0), (5.28, 1.3, -5.5, 6.15, 1.12)):
        plank(x, m, (a, y, front), (b, y + 0.06, front), Z, w, 0.42, tone)
    for u in (-3.7, 3.6):                                                        # a flat iron over them, bolted round the pipe
        x.box(Frame((u, 4.5, front + 0.42), "+z", "+y"), 0.8, 2.75, 0.2, m["frame"], 0.0, tone=1.2)
        wk._band(x, m, (u, RAIL.y, RAIL.z), "+x", 0.42)
        for y in (3.7, RAIL.y - 0.55, RAIL.y + 0.55):
            nut(x, (u, y, front + 0.62), "+z", m["raw"], 0.26, 0.18)
    parts.append(x.done())

    x, foot = Mould("sidepiece"), -0.12                                           # the plate at the driver's side, a corner burnt off it
    top = lambda z: min(5.25 - (z - 9.9) * 0.116, 4.75 - (z - 14.2) * 1.37)
    cut(x, m["plate"], lambda z, v: V((-6.81, foot + (top(z) - foot) * v, z)), -X, [10.1, 14.2, 15.7], [0, 1], tone=0.86)
    for z in (10.8, 14.6):                                                       # on two flat irons that stand on the girder's chord
        strap(x, m["frame"], [(-5.5, TOP + 0.01, z), (-6.8, TOP + 0.01, z), (-6.8, 3.7, z)], -Z, 0.85, 0.24, 1.1)
        nut(x, (-5.95, TOP + 0.25, z), "+y", m["raw"], 0.26, 0.18)
        for y in (0.6, 3.1):
            nut(x, (-7.09, y, z), "-x", m["raw"], 0.34, 0.22)
    parts.append(x.done())

    g = Frame((GIRDER_X + 0.85, 2.05, 12.8), (1, 0.08, 0))                         # hung on the girder's chord by two hooks
    parts += upright_grating("oldgrating", m, g, 5.8, 4.3)
    x = Mould("hooks")
    for u in (-1.9, 1.9):
        c = g.p(u, -1.75, -0.05)
        x.box(Frame((GIRDER_X + 0.45, TOP + 0.02, c.z), "+y", "+x"), 0.8, 1.4, 0.18, m["frame"], 0.0, tone=1.2)
        x.box(g, 0.8, 1.6, 0.16, m["frame"], 0.0, u=u, v=-1.4, z=-0.2, tone=1.1)
    parts.append(x.done())

    x = Mould("sheet")                                                           # the sheet, tied with rope to two irons on the chord
    wk._corrugated(x, Frame((6.1, 2.25, 5.75), "+x", (0, 1, 0.03)), 6.3, 4.5, m["sheet"], ragged=0.5)
    for z in (3.6, 8.1):
        wk._angle(x, (6.05, TOP, z), (6.05, 4.15, z), X, Z, 0.75, 0.24, m["frame"], tone=1.0)
        x.box(Frame((5.7, TOP - 0.01, z - 0.35), "+y", "+z"), 1.3, 1.2, 0.22, m["frame"], 0.0, tone=1.15)
        nut(x, (5.35, TOP + 0.2, z - 0.35), "+y", m["raw"], 0.24, 0.18)
        for y in (1.0, 3.4):
            c = V((6.52, y, z - 0.35))
            x.pipe([c - Z * 0.7 + Y * 0.2, c - Z * 0.55 + X * 0.12, c + Z * 0.55 + X * 0.12, c + Z * 0.7 - Y * 0.2, c + Z * 0.7 - X * 1.35 - Y * 0.2, c - Z * 0.7 - X * 1.35 + Y * 0.2, c - Z * 0.7 + Y * 0.2], 0.16, m["rope"], 5, 0.3, 1)
    parts.append(x.done())

    # A piece of a tank's wall, a wider tank than the boiler: from its front edge to its hind one, each on an iron that stands on the bearer, clear of the fire's door.
    x, p, q, big = Mould("tankwall"), V((BEARER_X - 0.72, 0, 7.0)), V((BEARER_X - 0.2, 0, -0.8)), 9.0
    mid, half, along = (p + q) / 2, (p - q).length / 2, (p - q).normalized()
    out, deep = along.cross(Y) if along.cross(Y).x < 0 else Y.cross(along), math.sqrt(big * big - half * half)
    way = lambda u: (along * u + out * math.sqrt(big * big - u * u)) / big
    on = lambda u, y, w=0.0: mid - out * deep + way(u) * (big + w) + Y * y
    line = [(half, 0.62, 3.15), (half - 0.35, 0.6, 3.1), (2.2, 0.58, 2.95), (1.65, 0.55, 4.75), (0.4, 0.5, 5.05), (-0.9, 0.62, 4.55), (-1.5, 0.66, 5.45), (0.35 - half, 0.6, 5.3), (-half, 0.6, 5.25)]
    skin(x, m["other"], [[on(u, low + (high - low) * t) for u, low, high in line] for t in (0.0, 0.09, 0.5, 0.91, 1.0)], 0.3, out)
    for e, k, high in ((p, 1, 2.95), (q, -1, 5.0)):
        wk._angle(x, (e.x + 0.03, TOP, e.z + k * 0.25), (e.x + 0.03, high, e.z + k * 0.25), -X, Z * k, 0.62, 0.22, m["frame"], tone=1.0)
        x.box(Frame((BEARER_X - 0.18, TOP - 0.01, e.z - k * 0.1), "+y", "+z"), 1.1, 0.95, 0.22, m["frame"], 0.0, tone=1.15)
        nut(x, (BEARER_X + 0.1, TOP + 0.2, e.z - k * 0.1), "+y", m["raw"], 0.26, 0.18)
        for y in (1.05, high - 0.4):
            nut(x, on(k * (half - 0.25), y, 0.3), way(k * half), m["raw"], 0.32, 0.22)
    for i in range(6):                                                           # its old seam, and a branch that was closed long ago
        x.rivet(on(-1.95, 1.05 + 0.72 * i, 0.3), way(-1.95), m["other"], 0.2, 1.3)
    o, c = way(0.6), on(0.6, 2.35, 0.3)
    x.turned(c, o, [(-0.05, 1.15), (0.14, 1.15), (0.2, 1.05), (0.34, 1.05), (0.4, 0.92)], m["flange"], 12, (False, True), tones=[0.7, 1.05, 0.6, 1.2, 1.3])
    for i in range(6):
        t = math.tau * (i + 0.5) / 6
        nut(x, c + Y * math.sin(t) * 0.72 + o.cross(Y) * math.cos(t) * 0.72 + o * 0.4, o, m["raw"], 0.2, 0.13)
    parts.append(x.done())
    return parts


# The cabin the plates make of the riders' place: the inner face of its sides, its back, its front (upright on the dash's plank to over the rail, from there leaning
# back to the roof's edge), its doors' ends, the roof's underside, clear of the tallest heads.
CAB_X, CAB_BACK, CAB_FRONT, KNEE, BROW, DOOR = 6.78, 9.75, 20.95, 5.65, 18.8, (10.95, 17.7)
ROOF = lambda z: 9.65 + (z - CAB_BACK) * 0.035
FOOT = TOP + 1.35                                                                # over the boiler's brackets: what crosses one is notched or stands on it


def plates(m):
    """The second stage: tank plate all round: a cabin over both seats, plates round the boiler, beside the engine, before the water and the coal and on the headboard."""
    return cabin(m) + sides(m) + mantle(m)


def cabin(m):
    """The cabin: a door on each side on strap hinges, an opening under a flap for each rider, and one behind the driver, who sees the boiler's glass through it and reaches the
    steam's wheel. On the right it stands on the boiler's front bracket."""
    x, tank = Mould("cabin"), m["plate"]
    brow, knee = V((0, ROOF(BROW), BROW)), V((0, KNEE, CAB_FRONT))
    lean, long = (brow - knee).normalized(), (brow - knee).length                 # the front's upper half
    look, e = X.cross(lean), CAB_X - 0.02
    on = lambda u, v, w=0.0: knee + X * u + lean * v + look * w
    low, high = (6.75 - KNEE) / lean.y, (8.45 - KNEE) / lean.y                    # the openings, over and under the eyes
    cut(x, tank, lambda u, y: V((u, y, CAB_FRONT)), Z, [-e, 0, e], [3.06, KNEE], tone=0.96)
    cut(x, tank, on, look, [-e, -5.75, -0.8, 0.8, 5.75, e], [0.02, low, high, long], ((1, 1), (3, 1)))
    strap(x, m["frame"], [(0, 3.1, CAB_FRONT + 0.29), on(0, 0, 0.29) + Z * 0.02, on(0, low + 0.1, 0.29)], X, 1.0, 0.2, 1.15)
    for p, o in (((0, 3.7, CAB_FRONT + 0.49), Z), ((0, KNEE - 0.5, CAB_FRONT + 0.49), Z), (on(0, 0.6, 0.49), look)):
        nut(x, p, o, m["raw"], 0.3, 0.2)
    for s, up in ((-1, 74), (1, 38)):                                             # the flaps, the driver's wide open, each on two stays
        a, mid = math.radians(up), s * 3.27
        away, hinge = look * math.sin(a) - lean * math.cos(a), on(mid, high + 0.12, 0.42)
        cut(x, tank, lambda u, v: hinge + X * u + away * v, look * math.cos(a) + lean * math.sin(a), [-2.65, 2.65], [0.05, 1.95], thick=0.22, tone=1.05)
        x.turned(hinge - X * 2.5, X, [(0, 0.24), (5.0, 0.24)], m["frame"], 6, tones=[1.1, 1.1])
        for u in (-2.3, 2.3):
            x.pipe([hinge + X * u + away * 1.6, on(mid + u * 1.13, low + 0.25, 0.32)], 0.13, m["raw"], 5, tones=[1.1, 1.0])
    back = CAB_BACK - 0.3
    cut(x, tank, lambda u, v: V((u, 5.05 + (ROOF(CAB_BACK) - 5.05) * v, CAB_BACK)), -Z, [-e, -5.0, -0.6, e], [0, 0.08, 0.7, 1.0], ((1, 1),), tone=0.9)
    cut(x, tank, lambda u, y: V((u, y, back + 0.01)), -Z, [-CAB_X, 1.2 - GIRDER_X, CAB_X], [TOP + 0.02, FOOT + 0.25, 5.35], ((0, 0),), tone=0.85)          # behind the seats' backs
    for u in (-6.45, -3.2, 0, 3.2, 6.45):
        nut(x, (u, 5.18, back - 0.27), -Z, m["raw"], 0.26, 0.16)
    for s in (-1, 1):
        o, (z0, z1) = X * s, DOOR
        side = lambda z, y, w=0.0: V((s * (CAB_X + w), y, z))
        nose = lambda y: CAB_FRONT + 0.3 - max(0.0, y - KNEE) * (CAB_FRONT - BROW) / (ROOF(BROW) - KNEE)          # the front's edge at a height
        cut(x, tank, lambda z, v: side(z, -0.42 + (ROOF(z) + 0.42) * v), o, [back, BRACKETS[0] + 1.02, z0 - 0.1], [0, (FOOT + 0.42) / (ROOF(back) + 0.42), 1], ((0, 0),) if s < 0 else (), tone=0.9)
        cut(x, tank, lambda z, v: side(z, 0.02 + (ROOF(z) - 0.1) * v, 0.06), o, [z0, 12.9, 15.9, z1], [0, 0.68, 0.83, 1], ((1, 1),), tone=1.02)
        cut(x, tank, lambda u, y: side(z1 + 0.1 + (nose(y) - z1 - 0.1) * u, y), o, [0, 1], [-0.42, KNEE, ROOF(BROW)], tone=0.9)
        for y in (1.35, 6.0):                                                    # the hinges: long straps, their pins behind the door
            strap(x, m["frame"], [side(back + 0.6, y, 0.29), side(z0 - 0.35, y, 0.29), side(z0 + 0.15, y, 0.35), side(16.6, y, 0.35)], Y * s, 0.8, 0.2, 1.15)
            x.turned(side(z0 - 0.05, y - 0.55, 0.5), Y, [(0, 0.27), (1.1, 0.27)], m["raw"], 7, tones=[0.9, 1.15])
            for z, w in ((back + 0.75, 0.49), (12.2, 0.55), (14.2, 0.55), (16.1, 0.55)):
                nut(x, side(z, y, w), o, m["raw"], 0.26, 0.16)
        x.pipe([side(17.1, y, w) for y, w in ((3.3, 0.3), (3.3, 0.85), (4.9, 0.85), (4.9, 0.3))], 0.15, m["raw"], 5, 0.3, 1, tones=[1.2, 1.2])
        # The irons in the corners.
        wk._angle(x, side(CAB_FRONT + 0.34, 2.3, 0.32), side(CAB_FRONT + 0.34, KNEE + 0.05, 0.32), o, Z, 0.75, 0.24, m["frame"], tone=1.0)
        wk._angle(x, on(s * (CAB_X + 0.32), 0, 0.34), on(s * (CAB_X + 0.32), long, 0.34), o, look, 0.75, 0.24, m["frame"], tone=1.0)
        wk._angle(x, side(back - 0.04, FOOT + 0.2 if s < 0 else TOP + 0.02, 0.32), side(back - 0.04, ROOF(back), 0.32), o, -Z, 0.75, 0.24, m["frame"], tone=1.0)
    # The roof: two plates, the left one lapping over the other, on two irons.
    w, lap = CAB_X + 0.45, lambda u: 0.36 - 0.34 * (u + 0.55) / (CAB_X + 0.55)
    for a, b, lift, tone in ((-w, 0.55, lambda u: 0.02, 0.86), (-0.55, w, lap, 0.94)):
        cut(x, tank, lambda u, z: V((u, ROOF(z) + lift(u), z)), Y, [a, b], [back - 0.35, BROW + 0.75], tone=tone)
    for z in (10.4, 12.9, 15.4, 17.9):
        nut(x, (0.0, ROOF(z) + lap(0) + 0.28, z), "+y", m["raw"], 0.28, 0.16)
    for z in (CAB_BACK + 0.5, BROW - 0.45):
        x.bar((-CAB_X + 0.1, ROOF(z) - 0.3, z), (CAB_X - 0.1, ROOF(z) - 0.3, z), 0.6, 0.6, m["frame"], tones=[0.9, 0.9])
    return [x.done()]


def sides(m):
    """Beside the engine two plates, open above and hooked on so that they lift off: one with louvres at the cylinders, one with a slot over the flywheel, to turn it by hand,
    which falls towards the headboard, so that one can fill the water's tank over its end. Behind the lattice one before that tank and one before the bunker's foot; and one
    on the headboard."""
    x, tank, at = Mould("sideplates"), m["plate"], lambda z, y, w=0.0: V((6.45 + w, y, z))          # outside the flywheel's bar
    z0, z1, high, slots = 2.8, CAB_BACK - 0.55, 4.3, [(0.95, 1.35), (1.95, 2.35), (2.95, 3.35)]
    cut(x, tank, at, X, [z0, z0 + 1.1, z1 - 1.1, z1], [TOP + 0.03, *(v for q in slots for v in q), high], [(1, j) for j in (1, 3, 5)], tone=0.94)
    for a, b in slots:                                                           # the louvres' lips
        x.loft([[at(z, b + 0.05, 0.26), at(z, b + 0.2, 0.26), at(z, a + 0.12, 0.74), at(z, a, 0.68)] for z in (z0 + 0.95, z1 - 0.95)], tank, points=[0.7, 0.95, 1.0, 0.8])
    for z in (z0 + 0.85, z1 - 0.35):                                             # hooked over an angle iron that stands on the chord
        wk._angle(x, (6.43, TOP, z), (6.43, high - 0.25, z), X, Z, 0.7, 0.22, m["frame"], tone=1.0)
        strap(x, m["frame"], [at(z - 0.3, 3.5, -0.35), at(z - 0.3, high + 0.02, -0.35), at(z - 0.3, high + 0.02, 0.29), at(z - 0.3, 3.4, 0.29)], Z, 0.75, 0.16, 1.2)
        nut(x, at(z - 0.3, 3.75, 0.45), X, m["raw"], 0.24, 0.14)
    foot, tail, bend = TOP + 0.03, SHAFT.z - 4.8, SHAFT.z - 1.7
    share, edge = lambda y: (y - foot) / (high - foot), lambda z: high - max(0.0, bend - z) * 0.86
    cut(x, tank, lambda z, v: at(z, foot + (edge(z) - foot) * v), X, [tail, bend, bend + 0.35, SHAFT.z + 1.25, z0 - 0.1], [0, share(2.62), share(3.6), 1], ((2, 1),), tone=0.98)
    for z in (bend - 0.6, SHAFT.z + 2.6):                                        # hung on the bar by two hooks
        strap(x, m["frame"], [at(z, 1.45, -0.02), at(z, 2.62, -0.02), at(z, 2.62, -0.95), at(z, 1.85, -0.95)], Z, 0.8, 0.16, 1.2)
        nut(x, at(z, 1.75, 0.28), X, m["raw"], 0.28, 0.18)
    for s in (-1, 1):                                                            # before the tank and the bunker, bolted to the upper chord's stem from within
        cut(x, tank, lambda z, y: V((s * 5.44, y, z)), X * s, [NODES[2] + 0.68, NODES[3] - 0.68], [LOW + 1.1, TOP - 0.5], thick=0.25, tone=1.1)
        for z in (NODES[2] + 1.4, (NODES[2] + NODES[3]) / 2, NODES[3] - 1.4):
            nut(x, (s * 5.69, LOW + 1.6, z), X * s, m["raw"], 0.26, 0.16)
    z = BED_Z1 + 0.43                                                            # on the headboard, towards the bed
    cut(x, tank, lambda u, y: V((u, y, z)), -Z, [-6.6, -3.3, 0, 3.3, 6.6], [1.5, 6.7], tone=0.9)
    for u in (-6.1, -0.45, 0.45, 6.1):
        for y in (2.0, 6.2):
            nut(x, (u, y, z - 0.28), "-z", m["raw"], 0.28, 0.16)
    return [x.done()]


def mantle(m):
    """Round the boiler, as high as its fire and its water: a plate from the cabin's corner out to the bearer, with a hatch before the fire's door, two along the bearer, one
    in towards the chimney; bent irons over their corners, behind these a post on the bearer. Open above, and below for the fire's air."""
    x, tank, t = Mould("mantle"), m["plate"], 0.28
    c, d, y0, y1 = V((BEARER_X - 0.8, 0, 7.2)), V((BEARER_X - 0.8, 0, -1.1)), 0.65, 6.2
    a, p = V((0.9063, 0, 0.4226)), V((0.671, 0, -0.7415))                          # the ways along the first and the last
    b, q = a.cross(Y), Y.cross(p)                                                # and out of them
    ahead = lambda u, y, w=0.0: c + a * u + b * w + Y * y
    beside = lambda u, y, w=0.0: c - Z * u - X * w + Y * y
    behind = lambda u, y, w=0.0: d + p * u + q * w + Y * y
    cut(x, tank, ahead, b, [0.02, 0.95, 3.3, 5.0, 5.9], [FOOT, 4.55, y1], ((1, 0),), t, 0.95)
    cut(x, tank, lambda u, y: ahead(u, y, 0.06), b, [1.03, 3.22], [FOOT + 0.05, 4.47], (), t, 1.04)          # the hatch, on hinges like the doors'
    for y in (2.0, 3.8):
        strap(x, m["frame"], [ahead(5.0, y, 0.29), ahead(3.55, y, 0.29), ahead(3.05, y, 0.35), ahead(1.4, y, 0.35)], Y, 0.7, 0.2, 1.15)
        x.turned(ahead(3.3, y - 0.5, 0.5), Y, [(0, 0.25), (1.0, 0.25)], m["raw"], 7, tones=[0.9, 1.15])
        for u, w in ((4.65, 0.49), (2.6, 0.55), (1.75, 0.55)):
            nut(x, ahead(u, y, w), b, m["raw"], 0.24, 0.15)
    x.pipe([ahead(1.35, y, w) for y, w in ((2.5, 0.3), (2.5, 0.8), (3.3, 0.8), (3.3, 0.3))], 0.13, m["raw"], 5, 0.3, 1, tones=[1.2, 1.2])
    long, mid = c.z - d.z, c.z - BOILER.z
    for u0, u1, tone in ((0.02, mid - 0.04, 1.0), (mid + 0.04, long - 0.02, 0.92)):                          # finer, else the shade under the irons darkens all of it
        cut(x, tank, beside, -X, [u0, u0 + 0.95, (u0 + u1) / 2, u1 - 0.95, u1], [y0, (y0 + y1) / 2, y1], (), t, tone)
    low, z, u = TOP - 1.11, BOILER.z, BEARER_X - 0.81                              # over their joint a flat iron that goes down before the bearer and is bolted under it
    strap(x, m["frame"], [(BEARER_X - 0.1, low, z), (u, low, z), (u, TOP - 0.1, z), (c.x - 0.29, y0 + 0.1, z), (c.x - 0.29, y1 - 0.25, z)], Z, 1.4, 0.2, 1.1)
    nut(x, (BEARER_X - 0.4, low - 0.2, z), -Y, m["raw"], 0.3, 0.2)
    for y in (1.35, 3.4, 5.45):
        for u in (-0.4, 0.4):
            nut(x, beside(mid + u, y, 0.49), -X, m["raw"], 0.26, 0.16)
    plate(x, tank, [behind(u, y) for u, y in ((0.02, FOOT + 0.25), (2.83, FOOT + 0.25), (2.83, 4.6), (1.4, y1), (0.02, y1))], q, t, [], 0.0, 0.95)

    def corner(e, f, g, h):
        """Where the level lines from e along f and from g along h meet."""
        return e + f * ((g - e).cross(h).dot(Y) / f.cross(h).dot(Y))
    k = corner(ahead(0, 0, t), a, V((-CAB_X - t, 0, 0)), Z)                        # the first of the bent irons comes from the cabin's side
    for foot, top, line, out in ((2.0, 5.35, (k + Z * 0.55, k, ahead(5.3, 0, t)), b - X),
                                 (y0, y1, (ahead(0.72, 0, t), corner(ahead(0, 0, t), a, beside(0, 0, t), Z), beside(0.72, 0, t)), b - X),
                                 (FOOT + 0.25, y1, (beside(long - 0.65, 0, t), corner(beside(0, 0, t), Z, behind(0, 0, t), p), behind(0.72, 0, t)), q - X)):
        skin(x, m["frame"], [[e + Y * h for e in line] for h in (foot, (foot + top) / 2, top)], 0.2, out, 1.15, 0.9)
        for h in (foot + 0.6, top - 0.6):
            for e in (line[0], line[2]):
                o = (line[1] - e).cross(Y).normalized()
                o = o if o.dot(out) > 0 else -o
                nut(x, e.lerp(line[1], 0.42) + Y * h + o * 0.2, o, m["raw"], 0.24, 0.15)
    for z, k in ((c.z - 0.1, 1), (d.z + 0.1, -1)):
        wk._angle(x, (c.x + 0.02, TOP, z), (c.x + 0.02, y1 - 0.3, z), -X, Z * k, 0.75, 0.24, m["frame"], tone=1.0)
        x.box(Frame((BEARER_X - 0.17, TOP - 0.01, z - k * 0.3), "+y", "+z"), 1.1, 0.9, 0.22, m["frame"], 0.0, tone=1.15)
        nut(x, (BEARER_X + 0.1, TOP + 0.2, z - k * 0.35), "+y", m["raw"], 0.26, 0.18)
    wk._angle(x, behind(2.75, FOOT - 0.15, -0.02), behind(2.75, 4.5, -0.02), q, p, 0.75, 0.24, m["frame"], tone=1.0)          # the last one's end stands on the hind bracket
    for y in (1.9, 4.0):
        nut(x, behind(2.4, y, t), q, m["raw"], 0.28, 0.18)
    return [x.done()]


def skirts(m):
    """What the second stage has before the tyres (balloon tyres leave no room for it): a skirt outside the twins, clear of the widest others, hung from the mudguard's
    edge, and a plate before each front one, bent back beside it, on two clamps round the drill pipe's joint."""
    x, (wx, wz), top = Mould("skirts"), REAR, GUARD_Y + 0.35
    out = wx + 3.5
    for s in (-1, 1):
        o = X * s
        shape = [(-5.3, -1.0), (-4.0, -2.9), (4.0, -2.9), (5.3, -1.0), (5.3, top - 0.9), (4.4, top), (-4.4, top), (-5.3, top - 0.9)]
        plate(x, m["plate"], [V((s * out, y, wz + u)) for u, y in shape], o, 0.28, [], 0.0, 0.95)
        for u in (-2.98, 0.62, 4.22):                                            # on irons from the guard
            strap(x, m["frame"], [(s * (GUARD_X[1] - 1.6), GUARD_Y + 0.33, wz + u), (s * (out + 0.29), GUARD_Y + 0.33, wz + u), (s * (out + 0.29), 0.1, wz + u)], Z * s, 0.8, 0.2, 1.15)
            for p, q in (((s * (GUARD_X[1] - 1.1), GUARD_Y + 0.53, wz + u), Y), ((s * (out + 0.49), 1.6, wz + u), o), ((s * (out + 0.49), 0.6, wz + u), o)):
                nut(x, p, q, m["raw"], 0.26, 0.16)
        y, z, r = -3.05, Z1 + 1.95, 1.24                                         # the pipe's joint
        plan = [(7.0, r, 0.3), (7.4, r, 0.0), (9.9, r, 0.0), (11.7, r - 1.5, 0.0), (12.2, r - 2.0, 0.7)]
        skin(x, m["frame"], [[V((s * u, y + 0.1 + (1.95 - trim) * h, z + w)) for u, w, trim in plan] for h in (-1, -0.8, 0, 0.8, 1)], 0.28, Z, 1.25)
        for u in (7.55, 8.5):
            round_ = [(s * u, y + r * math.cos(a), z - r * math.sin(a)) for a in (math.pi * i / 6 for i in range(7))]
            strap(x, m["frame"], [(s * u, y + r, z + r), *round_, (s * u, y - r, z + r)], X, 0.6, 0.18, 1.1)
            for v in (-0.85, 0.85):
                nut(x, (s * u, y + v, z + r + 0.28), "+z", m["raw"], 0.26, 0.18)
    return [x.done()]


__all__ = ["benches", "racks", "pedestal", "scrap", "plates", "skirts"]
