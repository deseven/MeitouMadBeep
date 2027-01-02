"""Heat and air: stacks, intakes, fans, and the belts and flywheels that drive them."""
import math

from kits.dieselkit.base import Mould
from kits.mouldkit import _axes, _dir, _mix, rrect
from kits.platekit import ASH, HEAT, LIP, RNG, ROOT, SOOT, V, _off, Frame


def stack(name, m, at, height=15.0, radius=1.25, lean=(0, 0, -3.5), n=1, along="+x", step=1.7, shield=True, foot=True, stripe=False, mat=None):
    """A tall raked exhaust stack standing on at, a heat shield full of holes round its middle, its mouth cut slanting and open to the side it leans
    to; lean: how far its top stands off its foot. n: a row of them along that direction out of one thick header, like an organ, each step
    shorter than the one before (a negative step: higher). mat instead of burnt iron: a painted stack; stripe: two worn bands under its mouth."""
    at, d, x, r = V(at), _dir(along), Mould(name), radius
    w = (V((0, height, 0)) + V(lean)).normalized()
    bk = V((lean[0], 0, lean[2]))
    bk = bk.normalized() if bk.length > 0.2 else V((0, 0, -1))
    bk = (bk - w * bk.dot(w)).normalized()
    ex = w.cross(bk).normalized()
    gap, skin, base = r * 2.75, mat or m["burnt"], r * 1.3 if n > 1 else 0.0
    if n > 1:
        a, b = at - d * gap * (n - 1) / 2 + V((0, r * 1.15, 0)), at + d * gap * (n - 1) / 2 + V((0, r * 1.15, 0))
        x.pipe([a - d * r * 1.7, b + d * r * 1.7], r * 1.25, m["iron"], 10, tones=[0.85, 0.95])
        for p in (a - d * r * 1.35, b + d * r * 1.35):
            x.flange(p, d, r * 1.2, m["iron"], 10)
    for i in range(n):
        h = height - step * i - base
        p = at + d * gap * (i - (n - 1) / 2) + V((0, base, 0))
        dirt = _off(0.08)
        ring = lambda t, q, cut=0.0: [p + w * (t - cut * math.cos(math.tau * (k + 0.5) / 10) * q) + (bk * math.cos(math.tau * (k + 0.5) / 10) + ex * math.sin(math.tau * (k + 0.5) / 10)) * q for k in range(10)]
        s = [0.74, 0.78, 0.81, 0.85]
        rings = [ring(0, r)] + [ring(h * t, r) for t in s] + [ring(h, r * 1.04, 0.85), ring(h, r * 0.8, 0.85), ring(h - r * 2.2, r * 0.74)]
        acc = m["accent"] if stripe else None
        tones = ([1.0] * 5 + [0.34] if mat else [ROOT, HEAT, HEAT, _mix(HEAT, ASH, 0.6), ASH, SOOT]) + [LIP, 0.1]
        x.loft(rings, skin, (False, True), tones=tones, mats=[None, acc, None, acc, None, None, m["burnt"], m["burnt"]], shade=dirt, caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
        if foot:
            x.turned(p, w, [(-0.2, r * 1.75), (0.45, r * 1.75), (0.55, r * 1.55), (r * 1.5, r * 1.12)], m["iron"], 10, (False, False), tones=[0.8, 1.15, 0.95, 0.9])
            for k in range(4):
                a = math.tau * (k + 0.5) / 4
                x.bolt(p + w * 0.5 + (bk * math.cos(a) + ex * math.sin(a)) * r * 1.5, w, m["raw"], r * 0.2)
        if shield:
            lo, hi, q = h * 0.24, h * 0.68, r * 1.42
            x.loft([ring(lo, q), ring(hi, q)], m["mesh"], (False, False), tones=[0.85, 0.95], shade=dirt)
            for t in (lo, hi):
                x.loft([ring(t - 0.42, r * 0.95), ring(t - 0.42, q + 0.2), ring(t + 0.42, q + 0.2), ring(t + 0.42, r * 0.95)], m["iron"], (False, False), tones=[0.7, 1.1, 1.15, 0.8])
        x.soot.append((p + w * (h + r * 1.6), r * 5))
    if n > 1:       # the clamp that holds the row
        q = height * 0.80 - step * (n - 1) * 0.8
        f = Frame(at + w * q, w, d.cross(w))
        x.rect(f, gap * (n - 1) + r * 2.9, r * 2.9, [(-0.45, 0), (0.45, 0)], m["iron"], r * 1.4, 2, (True, True), tones=[0.9, 1.15])
    return [x.done()]


def mouth(name, m, frame, w=11.0, h=14.0, bars=None, depth=2.0, lip=1.35, cap=True, mat=None):
    """The radiator, tall like a gate: a cast frame with a rolled lip and four sunk bolts, heavy upright bars, a dark honeycomb behind them. It stands on the
    frame's plane, depth deep."""
    f, x, mat = frame, Mould(name), mat or m["iron"]
    x.rect(f, w, h, [(-0.2, 0.0), (depth * 0.3, 0.0), (depth * 0.36, 0.3), (depth - 0.45, 0.3), (depth, -0.12), (depth, -lip + 0.35), (depth - 0.4, -lip), (0.1, -lip)], mat, None, 3, (False, False), tones=[0.8, 1.0, 1.05, 1.1, 1.3, 1.2, 0.8, 0.5])
    iw, ih, r = w - 2 * lip, h - 2 * lip, min(w, h) * Mould.corner
    x.new().face([f.p(u, v, 0.3) for u, v in rrect(iw + 0.2, ih + 0.2, r - lip, 3)], m["core"], None, 0.9, f.out)
    x.new().face([f.p(u, v, -0.2) for u, v in rrect(w, h, r, 3)], mat, None, 0.75, -f.out)
    n = max(2, round(iw / 2.0) - 1) if bars is None else bars
    for v in (-0.22, 0.24):
        x.bar(f.p(-iw / 2 - 0.2, ih * v, depth * 0.42), f.p(iw / 2 + 0.2, ih * v, depth * 0.42), 0.5, 0.5, mat, f.out, (False, False), tones=[0.7, 0.7])
    for i in range(n):
        u = -iw / 2 + iw * (i + 1) / (n + 1)
        bend, tone = RNG.uniform(-0.12, 0.12), _off(0.12)
        t = min(0.42, iw / (n + 1) * 0.24)
        inset = max(0.0, abs(u) - (iw / 2 - (r - lip)))
        end = ih / 2 + 0.2 - ((r - lip) - math.sqrt(max(0.0, (r - lip) ** 2 - inset ** 2)) if r > lip else 0.0)
        shape = lambda c, v: [f.p(c + a, v, depth * 0.62 + e) for a, e in ((-t, -t), (t, -t), (t, t * 0.5), (t * 0.5, t * 1.3), (-t * 0.5, t * 1.3), (-t, t * 0.5))]
        x.loft([shape(u, -end), shape(u + bend, 0.0), shape(u, end)], mat, (False, False), shade=tone, side=[0.7, 0.95, 1.25, 1.35, 1.25, 0.95])
    k = r - lip * 0.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = f.p(sx * (w / 2 - r + k * 0.72), sy * (h / 2 - r + k * 0.72), depth - 0.02)
            x.turned(p, f.out, [(0, 0.44), (0.06, 0.4)], m["hole"], 7, (False, True))
    if cap:
        x.turned(f.p(0, h / 2 + 0.1, depth * 0.5), f.up, [(0, 0.95), (0.55, 0.95), (0.6, 1.3), (1.15, 1.3), (1.4, 1.0)], m["raw"], 8, (False, True), tones=[0.7, 0.8, 0.9, 1.1, 1.1])
    return [x.done()]


def flywheel(name, m, at, axis="+x", radius=6.0, width=None, spokes=5, weight=True, shaft=1.5, mat=None):
    """A flywheel: a thick rim, bright where the belt runs, stout spokes, a counterweight; shaft: how far the shaft's end stands out along axis."""
    x, R, at = Mould(name), radius, V(at)
    ex, ey, w = _axes(axis)
    b, mat = R * 0.3 if width is None else width, mat or m["iron"]
    x.turned(at, w, [(-b / 2, R * 0.79), (-b / 2, R * 0.97), (-b * 0.4, R), (b * 0.4, R), (b / 2, R * 0.97), (b / 2, R * 0.79), (-b / 2, R * 0.79)], mat, 18 if R < 5 else 24, (False, False),
             tones=[0.8, 1.1, 1.2, 1.2, 1.15, 0.85, 0.8], mats=[None, None, m["raw"], None, None, None])
    s0 = RNG.uniform(0, 1)
    way = lambda a: ex * math.cos(a) + ey * math.sin(a)
    for i in range(spokes):
        d = way(s0 + math.tau * i / spokes)
        x.bar(at + d * R * 0.12, at + d * R * 0.82, R * 0.2, b * 0.62, mat, w, (False, False), tones=[0.85, 1.0], w1=R * 0.13, h1=b * 0.5)
    x.turned(at, w, [(-b * 0.7, R * 0.2), (b * 0.62, R * 0.2), (b * 0.72, R * 0.15), (b * 0.72, R * 0.09), (b * 0.72 + shaft, R * 0.09)], mat, 9, tones=[0.7, 1.1, 1.0, 0.8, 1.1], mats=[None, None, None, m["raw"]])
    if weight:
        a0 = s0 + math.tau * 0.5 / spokes
        ring = lambda a: [at + way(a) * R * q + w * b * e for q, e in ((0.5, -0.44), (0.83, -0.44), (0.83, 0.44), (0.5, 0.44))]
        x.loft([ring(a0 + t) for t in (-0.55, -0.18, 0.18, 0.55)], mat, tones=[1.05, 1.0, 1.0, 1.05])
    return [x.done()]


def _hull2(pts):
    """The convex outline round points in a plane, counter-clockwise."""
    pts = sorted({(round(a, 5), round(b, 5)) for a, b in pts})

    def half(ps):
        h = []
        for p in ps:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    return half(pts) + half(pts[::-1])


def belt(name, m, wheels, axis="+x", width=1.6, thick=0.34, chain=False):
    """A belt (or a chain) round wheels [(at, radius)] that turn about the same axis: it runs outside round all of them."""
    x, o = Mould(name), V(wheels[0][0])
    ex, ey, w = _axes(axis)
    pts = []
    for at, r in wheels:
        c = V(at) - o
        pts += [(c.dot(ex) + math.cos(math.tau * i / 22) * (r + 0.03), c.dot(ey) + math.sin(math.tau * i / 22) * (r + 0.03)) for i in range(22)]
    path = _hull2(pts)
    n = len(path)
    if chain:
        run = [0.0]
        for i in range(n):
            run.append(run[-1] + math.dist(path[i], path[(i + 1) % n]))
        num = max(8, 2 * round(run[-1] / 2.2))
        fine, k = [], 0
        for i in range(num):
            s = run[-1] * i / num
            while run[k + 1] < s:
                k += 1
            t = (s - run[k]) / max(1e-6, run[k + 1] - run[k])
            a, b = path[k], path[(k + 1) % n]
            fine.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        path, n = fine, num
    put = lambda p, g, e, nn: o + ex * (p[0] + nn[0] * g) + ey * (p[1] + nn[1] * g) + w * e
    norms = []
    for i in range(n):
        a, b = path[i - 1], path[(i + 1) % n]
        d = (b[0] - a[0], b[1] - a[1])
        q = math.hypot(*d) or 1.0
        norms.append((d[1] / q, -d[0] / q))
    if chain:
        for i in range(n):
            a, b, na, nb = path[i], path[(i + 1) % n], norms[i], norms[(i + 1) % n]
            hw, t = (width / 2, thick * 1.5) if i % 2 else (width * 0.3, thick * 1.1)
            x.loft([[put(p, g, e, nn) for g, e in ((0.0, -hw), (t, -hw), (t, hw), (0.0, hw))] for p, nn in ((a, na), (b, nb))], m["raw"] if i % 2 else m["iron"], shade=_off(0.12))
    else:
        rings = [[put(p, g, e, nn) for g, e in ((0.0, -width / 2), (thick, -width / 2), (thick, width / 2), (0.0, width / 2))] for p, nn in zip(path, norms)]
        x.loft(rings + [rings[0]], m["leather"], (False, False), side=[1.7, 1.3, 1.7, 0.8])
    return [x.done()]


def fan(name, m, at, axis="+z", radius=6.0, blades=6, bars=3, depth=None, mat=None):
    """A fan in a thick ring, bars across its front (the way axis points). blades 0 leaves it out, for one that turns by itself."""
    x, R, at = Mould(name), radius, V(at)
    ex, ey, w = _axes(axis)
    d, mat = R * 0.42 if depth is None else depth, mat or m["iron"]
    x.turned(at, w, [(-d / 2, R), (-d / 2, R * 1.12), (d * 0.22, R * 1.13), (d * 0.28, R * 1.2), (d * 0.5, R * 1.19), (d * 0.62, R * 1.08), (d * 0.5, R * 0.99), (-d / 2, R)], mat, 18 if R < 5 else 24, (False, False),
             tones=[0.7, 0.9, 1.0, 1.1, 1.25, 1.3, 0.9, 0.6])
    if blades:
        s0 = RNG.uniform(0, 1)
        for i in range(blades):
            a = s0 + math.tau * i / blades
            rd, tg = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
            rings = []
            for q, chord, pitch in ((0.16, 0.26, 52), (0.6, 0.46, 38), (0.94, 0.5, 27)):
                c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
                u, v = tg * c + w * s, w * c - tg * s
                rings.append([at + rd * R * q + u * R * chord * e + v * R * g for e, g in ((-0.5, 0.0), (0.0, -0.035), (0.5, 0.0), (0.0, 0.045))])
            x.loft(rings, m["alu"], (False, True), tones=[0.65, 0.85, 1.05], shade=_off(0.1))
        x.turned(at, w, [(-d * 0.35, R * 0.2), (d * 0.3, R * 0.2), (d * 0.5, R * 0.13)], m["iron"], 8, tones=[0.8, 1.05, 1.1])
    else:
        x.new().face([at - w * d * 0.45 + (ex * math.cos(math.tau * i / 14) + ey * math.sin(math.tau * i / 14)) * R * 0.99 for i in range(14)], m["hole"], None, 0.8, w)
    for i in range(bars):
        v = 0.0 if bars == 1 else R * (-0.56 + 1.12 * i / (bars - 1))
        u = math.sqrt(max(0.0, (R * 1.08) ** 2 - v * v))
        x.bar(at + w * d * 0.62 + ey * v - ex * u, at + w * d * 0.62 + ey * v + ex * u, R * 0.1 + 0.12, R * 0.07 + 0.12, mat, w, tones=[1.05, 1.05])
    return [x.done()]
