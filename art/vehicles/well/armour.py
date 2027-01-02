"""The Well's scrap armour."""
import math

from kits import rigkit as wk
from kits.rigkit import RNG, Frame, Mould
from vehicles.well.form import AHEAD, FEET, LEFT, LOG, LOG_R, LOG_X, R, SEAT, SHAFT, SIZE, UP, V, along, chance, clip, m, strap
from vehicles.well.stand import front_leg


def shell(x, at, n, m_, hoops=(), thick=0.2, rows=4, tone=1.0):
    """A sheet cut out of a round tank's wall, n by rows faces a side. at(u, v): the point of its hollow side at the shares u across and v up, and the way out
    there; hoops: at which v the tank's rolled hoops are left on it."""
    grid = [[at(i / n, j / rows) for i in range(n + 1)] for j in range(rows + 1)]
    run_ = [1.0 if i % 3 != 1 else RNG.uniform(0.55, 0.8) for i in range(n + 1)]                # rust under every third place of its upper edge
    tones = lambda i, j: tone * (1.0 - (1 - run_[i]) * min(1, 1.6 * (1 - j / rows))) * (0.8 if j == 0 else 1.0)
    k = 1 / m_["tile"]
    long = [0.0]
    for a, b in zip(grid[rows // 2], grid[rows // 2][1:]):
        long.append(long[-1] + (b[0] - a[0]).length)
    high = sum((b[n // 2][0] - a[n // 2][0]).length for a, b in zip(grid, grid[1:]))
    x.new()
    for j in range(rows):
        for i in range(n):
            four = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            uv = [(long[a] * k, 0.3 + high * b / rows * k) for a, b in four]
            for e, way in ((thick, 1), (0.0, -1)):
                x.face([grid[b][a][0] + grid[b][a][1] * e for a, b in four], m_, uv, [tones(a, b) * (1.0 if way > 0 else 0.62) for a, b in four], grid[j][i][1] * way)
    rim = [(i, 0) for i in range(n)] + [(n, j) for j in range(rows)] + [(i, rows) for i in range(n, 0, -1)] + [(0, j) for j in range(rows, 0, -1)]
    mid = sum((g[0] for r in grid for g in r), V((0, 0, 0))) / ((n + 1) * (rows + 1))
    for (a, b), (c, d) in zip(rim, rim[1:] + rim[:1]):
        (p, o), (q, w) = grid[b][a], grid[d][c]
        x.face([p, q, q + w * thick, p + o * thick], m_, None, 1.45 * tone, (p + q) / 2 - mid - o * (((p + q) / 2 - mid).dot(o)))
    for h in hoops:
        line = [at(i / n, h) for i in range(n + 1)]
        ups = [(at(i / n, min(1, h + 0.05))[0] - at(i / n, max(0, h - 0.05))[0]).normalized() for i in range(n + 1)]
        x.loft([[p + o * (thick + e) + u * v for v, e in ((-0.34, -0.05), (-0.16, 0.17), (0.16, 0.17), (0.34, -0.05))] for (p, o), u in zip(line, ups)], m_, (True, True), skip=(3,), points=[0.7, 1.1, 1.35, 1.0], tones=[tone * wk._off(0.1) for _ in line])


def shackle(x, p, d, r, to, out):
    """A clamp round a pipe of radius r at p, running along d, and the flat iron from it to the point to, bolted there, out the way the bolt looks."""
    p, d, to, out = V(p), V(d).normalized(), V(to), V(out).normalized()
    x.turned(p, d, [(-0.4, r), (-0.4, r + 0.18), (0.4, r + 0.18), (0.4, r)], m["frame"], 10, (False, False), tones=[0.55, 0.95, 0.95, 0.55])
    o = to - p
    o = (o - d * o.dot(d)).normalized()
    x.bar(p + o * (r + 0.05), to + (to - p).normalized() * 0.45, 0.62, 0.2, m["frame"], out, tones=[1.0, 1.1])
    x.bolt(to + out * 0.1, out, m["raw"], 0.26)


def armour():
    """What was at hand: a walkway's grating before the pilot's legs, a sheet of an old tank's wall under the bend of each front leg beside the seat, and one bent
    round the engine from below and from the left, where nothing else stands before it, all on clamps round the pipes. Above the hips the pilot stays in the
    open."""
    chance(6, 1424)
    x = Mould("armour")
    # the grating, on the foot rail's ends and the chair's front pipes
    f, w, h = Frame((0, -4.35, 24.75), (0, 0.12, 0.99)), 7.4, 5.8
    for v in (-h / 2, h / 2):
        x.bar(f.p(-w / 2, v, 0), f.p(w / 2, v, 0), 0.5, 0.5, m["frame"], f.out, tones=[1.0, 1.15])
    for u in (-w / 2, w / 2):
        x.bar(f.p(u, -h / 2, 0), f.p(u, h / 2, 0), 0.5, 0.5, m["frame"], f.out, tones=[0.95, 1.15])
    for i in (1, 2, 3, 4, 6, 7):                                              # one bar is gone, its neighbour bent
        u = -w / 2 + w * i / 8
        x.bar(f.p(u, -h / 2 + 0.2, 0), f.p(u + (0.3 if i == 4 else 0), h / 2 - 0.2, 0), 0.3, 0.42, m["deck"], f.out, (False, False), tones=[0.9 * wk._off(0.15), 1.2 * wk._off(0.15)])
    for v in (-0.23, 0.2):
        x.bar(f.p(-w / 2, h * v, 0.02), f.p(w / 2, h * v, 0.02), 0.24, 0.5, m["deck"], f.out, (False, False), tones=[0.85, 0.85])
    for k in (-1, 1):
        shackle(x, SEAT + V((k * 3.0, -0.55, 7.0)), LEFT, 0.42, f.p(k * 3.0, -h / 2 + 0.05, -0.25), UP)
        shackle(x, SEAT + V((k * 2.3, 1.55, 6.09)), (0, 1, -0.44), 0.33, f.p(k * 3.55, 0.9, -0.25), LEFT * k)
    # a sheet beside the seat under each front leg's bend, cut to the pipe
    for k, leg in zip((1, -1), FEET[:2]):
        way = front_leg(leg)[0]
        a, b, deep = V((k * 5.9, 0, 12.7)), V((k * 7.9, 0, 19.6)), 1.3        # its rear and its front edge, how far it bulges between them
        d = (b - a).normalized()
        o = V((k * d.z, 0, -k * d.x))
        plan = lambda u: a.lerp(b, u) + o * deep * (1 - (2 * u - 1) ** 2)
        fine = [way[i].lerp(way[i + 1], q / 6) for i in range(len(way) - 1) for q in range(6)]

        def under(p):
            """How high the sheet may reach at p: clear of the pipe over it."""
            near = [(q.y, 1.35 ** 2 - (q.x - p.x) ** 2 - (q.z - p.z) ** 2) for q in fine]
            return min((y - math.sqrt(r) for y, r in near if r > 0), default=9.0)

        def at(u, v):
            top = min(0.7 - 0.5 * u, *(under(plan(u * q / 12)) for q in range(13)))        # nowhere higher again behind the pipe
            low = -5.5 + 0.35 * math.sin(u * 5 + k) + 2.4 * max(0.0, u - 0.8)
            out = (o - d * (4 * deep * (1 - 2 * u) / (b - a).length)).normalized()
            return plan(u) + UP * (low + (top - low) * v) + o * 0.5 * (1 - v), out
        shell(x, at, 9, m["paint"], (0.2, 0.72), tone=0.82)
        for share, u, v in ((0.30, 0.22, 0.9), (0.62, 0.8, 0.86)):
            p, q = along(way, share)
            t, out = at(u, v)
            shackle(x, p, q, R, t + out * 0.25, out)
    # the sheet round the engine from below and from the left, bolted to the lower pipes' clamps and held by two irons
    shape = [V((u, v, 0)) for u, v in ((-5.0, -6.8), (-4.6, -7.28), (-3.9, -7.5), (-2.0, -7.58), (0.0, -7.6), (2.0, -7.58), (3.9, -7.52), (5.3, -7.42), (6.5, -6.95), (7.1, -6.05), (7.25, -4.9), (7.2, -3.7), (7.05, -2.6))]

    def round_(u, v):
        q = u * (len(shape) - 1)
        i = min(int(q), len(shape) - 2)
        p = shape[i].lerp(shape[i + 1], q - i)
        d = shape[min(len(shape) - 1, i + 2)] - shape[max(0, i - 1)]
        if u == 1.0:                                                          # its upper edge cut by eye
            p = p + UP * (0.3 * math.sin(v * 5 + 2))
        return V((p.x, p.y, 0.7 + 7.1 * v)), V((d.y, -d.x, 0)).normalized()
    shell(x, round_, 12, m["paint"], (0.2, 0.8), rows=5, tone=0.82)
    for z in (SHAFT.z - 2.7 * SIZE, SHAFT.z + 2.7 * SIZE):
        for k in (-1, 1):
            x.turned((k * LOG_X, -7.7, z), -UP, [(-0.05, 0.42), (0.1, 0.42)], m["raw"], 8, tones=[0.8, 1.1])
            x.bolt((k * LOG_X, -7.8, z), -UP, m["raw"], 0.26)
    for p, d, side, way, bolt in (((LOG_X, -3.1, 8.5), UP, UP, [(4.4, -3.1, 8.32), (7.02, -3.1, 7.4), (7.05, -3.1, 6.5)], (7.3, -3.1, 6.9)),
                                  ((LOG_X, LOG, 1.5), AHEAD, AHEAD, [(4.35, -6.45, 1.5), (7.15, -4.6, 1.5), (7.13, -3.7, 1.5)], (7.4, -4.15, 1.5))):
        clip(x, p, d, LOG_R, 0.4)
        strap(x, way, 0.62, 0.16, side)
        x.bolt(bolt, LEFT, m["raw"], 0.26)
    return [x.done()]
