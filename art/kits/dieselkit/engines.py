"""Engines: cylinders in banks, vees and stars, and their exhaust stubs."""
import math

from kits.dieselkit.base import Mould
from kits.mouldkit import _axes, _dir, _mix, rrect
from kits.platekit import HEAT, RNG, ROOT, V, _off, Frame


def _cylinder(out, m, foot, up, side, r, h, fins=5, limit=None, pushrod=True, tone=1.0):
    """One pot: an iron barrel with deep fins, an aluminium head of two thick fins and its valve box. side: the exhaust's side."""
    f = Frame(foot, up, V(side) * -1)           # the frame's up points away from the exhaust
    dirt = _off(0.08) * tone
    out.turned(foot, up, [(-0.1, r * 1.18), (h * 0.07, r * 1.18), (h * 0.1, r), (h * 0.66, r)], m["iron"], 8, (False, False), tones=[0.7, 0.95, 0.62, 0.62], shade=dirt, start=0.39)
    a, b = h * 0.13, h * 0.62
    step = (b - a) / fins
    room = lambda t: 1.44 * r if limit is None else min(1.44 * r, limit(t))
    for i in range(fins):
        t = a + step * (i + 0.2)
        q, th = room(t) * _off(0.025), step * 0.46
        shape = rrect(q * 2, q * 2, q * 0.62, 1)
        if RNG.random() < 0.3:      # a corner knocked off
            k = RNG.randrange(8)
            shape[k] = (shape[k][0] * 0.8, shape[k][1] * 0.8)
        lean = RNG.uniform(-0.05, 0.05) * step
        ring = lambda d, g: [f.p(x * g, y * g, d + lean * x) for x, y in shape]
        out.loft([ring(t, 1), ring(t + th, 1)], m["iron"], tones=[0.85, 1.12], shade=dirt * _off(0.12), caps_tone=(0.6, 0.86))
    for i, (t, th, g) in enumerate(((h * 0.65, h * 0.055, 1.02), (h * 0.735, h * 0.075, 1.06))):
        q = room(t) * g
        shape = rrect(q * 2, q * 2, q * 0.62, 1)
        out.loft([[f.p(x, y, t) for x, y in shape], [f.p(x, y, t + th) for x, y in shape]], m["alu"], tones=[0.8, 1.05], shade=dirt * _off(0.08), caps_tone=(0.55, 0.92))
    q = room(h * 0.8)
    out.rect(f, q * 1.15, q * 1.75, [(h * 0.80, 0), (h * 0.93, -0.02 * q), (h * 0.985, -0.22 * q)], m["alu"], q * 0.4, 1, tones=[0.7, 1.0, 1.14], shade=dirt, caps_tone=(1, 1.06), v=-q * 0.05)
    if pushrod:
        out.pipe([f.p(-q * 0.42, q * 1.0, 0.0), f.p(-q * 0.42, q * 0.86, h * 0.8)], r * 0.17, m["raw"], 4, caps=(False, False), tones=[0.8, 0.95])
    return f, q


def bank(name, m, a, b, n, up="+y", out=None, radius=None, height=None, exhaust="stubs", back=None, fins=5, case=True, rail=True, tail=None, stub=None, feet=0.0):
    """A row of n pots standing along up on a cast case between a and b (the line on which they stand, its whole length). out: the exhaust's side
    (default: the side the bank leans to, or +x). radius: a pot's (a third of the pitch), height: from the line to the valve box's top.
    exhaust: "stubs" (one a pot, swept towards back), "manifold" (a pipe from each into a thick pipe along the row, open at the end back points
    to, or leading on through the game points tail) or None. case: the cast trough under them, with a buttress between the pots; feet: how far its
    buttresses reach down. Look down on it: the pots' heads are aluminium, the rest iron."""
    a, b, up = V(a), V(b), _dir(up)
    d, length = (b - a).normalized(), (b - a).length
    pitch = length / n
    r = pitch * 0.325 if radius is None else radius
    h = r * 5.0 if height is None else height
    if out is None:
        o = V((up.x, 0, up.z)) if abs(up.y) < 0.98 else V((1, 0, 0)) if abs(d.x) < 0.7 else V((0, 0, -1))
    else:
        o = _dir(out)
    o = o - d * o.dot(d)
    o = (o - up * o.dot(up)).normalized()
    bk = _dir(back) if back is not None else (d if d.z < -0.3 else d * -1)
    x = Mould(name)
    if case:
        w, deep = r * 3.1, r * 1.9
        f = Frame(a, d, up)
        x.loft([[f.p(u, v - deep / 2 + 0.02, z) for u, v in rrect(w, deep, r * 0.6, 2)] for z in (0.0, length)], m["iron"], tones=[0.95, 0.95])
        for z in (0.0, length):
            x.rect(Frame(f.p(0, -deep / 2, z), d * (1 if z else -1), up), w, deep, [(-0.5, 0.22), (0.1, 0.22), (0.22, 0.05)], m["iron"], r * 0.6, 2, tones=[0.8, 1.1, 1.1], caps_tone=(1, 0.8))
        for i in range(n + 1):
            for s in (-1, 1):
                z = min(max(pitch * i, 0.45), length - 0.45)
                p = lambda u, v, e: f.p(s * u, v, z + e)
                side = [(w / 2 - 0.1, 0.35), (w / 2 + r * 0.55, -deep * 0.35), (w / 2 + r * 0.55, -deep - feet), (w / 2 - 0.4, -deep - feet)]
                t = r * 0.17
                x.loft([[p(u, v, -t) for u, v in side], [p(u, v, t) for u, v in side]], m["iron"], tones=[1.0, 1.0], shade=_off(0.1), side=[1.2, 1.1, 0.8, 0.8])
        x.oil.append((tuple(a.lerp(b, 0.25) - up * deep), r * 5))
        x.oil.append((tuple(a.lerp(b, 0.75) - up * deep), r * 5))
    ports = []
    for i in range(n):
        foot = a + d * pitch * (i + 0.5)
        f, q = _cylinder(x, m, foot, up, o, r, h, fins)
        ports.append(foot + up * h * 0.73 + o * q * 0.95)
    if exhaust == "stubs":
        ln, rr = (r * 2.9, r * 0.62) if stub is None else stub
        for p in ports:
            x.stub(p, (o + up * 0.12).normalized(), m, ln * _off(0.05), rr, bk + up * 0.12, 1.0, tone=_off(0.08))
    elif exhaust == "manifold":
        rr, off, drop = r * 0.62, r * 2.0, h * 0.30
        line = [p + o * off - up * drop for p in ports]
        for p, q in zip(ports, line):
            x.pipe([p - o * 0.2, p + o * off * 0.8, q], r * 0.46, m["burnt"], 7, r * 1.1, 2, (False, False), tones=[ROOT, HEAT])
            x.turned(p - o * 0.1, o, [(0, r * 0.72), (0.4, r * 0.72), (0.46, r * 0.6)], m["iron"], 7, (False, True), tones=[0.8, 1.1, 1.0])
        first, last = (line[0], line[-1]) if (line[-1] - line[0]).dot(bk) > 0 else (line[-1], line[0])
        e = (last - first).normalized()
        run = [first - e * pitch * 0.45, last + e * pitch * 0.5] + ([V(p) for p in tail] if tail else [last + e * pitch * 0.9])
        x.pipe(run, rr, m["burnt"], 9, tones=[_mix(ROOT, HEAT, 0.6), HEAT], caps=(True, tail is not None), flanges=(0.02, min(0.96, (last - first).length / max(1e-6, sum((q - p).length for p, q in zip(run, run[1:]))) + 0.12)), ftone=0.75, fmat=m["iron"])
        if not tail:
            x.stub(run[-1], e, m, r * 2.4, rr * 1.02, o * 0.6 + V((0, 0.5, 0)), 0.45, flange=False, root=HEAT)
    if rail:
        q = -o * r * 1.25 + up * h * 0.86
        x.pipe([a + q + d * pitch * 0.2, b + q - d * pitch * 0.2], r * 0.2, m["raw"], 5, tones=[0.75, 0.75])
    return [x.done()]


def vee(name, m, a, b, n, angle=32.0, up="+y", radius=None, height=None, exhaust="stubs", back=None, fins=5, spread=None, **k):
    """Two banks leaning angle degrees to either side on one case: a and b the line between them where the pots would meet the case's middle."""
    a, b, up = V(a), V(b), _dir(up)
    d = (b - a).normalized()
    side = up.cross(d).normalized()
    r = (b - a).length / n * 0.325 if radius is None else radius
    s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    spread = r * 1.5 if spread is None else spread
    parts, deep, w = [], r * 2.4, spread * 2 + r * 2.9
    x = Mould(f"{name}_case")
    f = Frame(a, d, up)
    length = (b - a).length
    shape = [(w * 0.5, -deep * 0.5), (w * 0.5, -0.2 * r), (w * 0.5 - r * 1.2, r * 0.75), (-w * 0.5 + r * 1.2, r * 0.75), (-w * 0.5, -0.2 * r), (-w * 0.5, -deep * 0.5), (-w * 0.28, -deep), (w * 0.28, -deep)]
    x.loft([[f.p(u, v, z) for u, v in shape] for z in (0, length)], m["iron"], side=[1.0, 1.1, 0.9, 1.1, 1.0, 0.75, 0.6, 0.75])
    for z, way in ((0, -1), (length, 1)):
        x.loft([[f.p(u * g, v * g, z + way * t) for u, v in shape] for t, g in ((-0.6, 1.06), (0.1, 1.06), (0.3, 0.98))], m["iron"], tones=[0.8, 1.1, 1.1], caps_tone=(0.8, 0.8))
    x.oil.append((tuple(a.lerp(b, 0.5) - up * deep), w))
    parts.append(x.done())
    for i, q in enumerate((1, -1)):
        o = side * q
        lean = (up * c + o * s).normalized()
        off = o * spread + up * r * 0.05
        parts += bank(f"{name}_{i}", m, a + off, b + off, n, lean, o, r, height, exhaust, back, fins, False, i == 0, **k)
    return parts


def star(name, m, at, axis, radius, n=7, fins=4, collector=True, tail=None, start=90.0, nose=True, deep=1.0):
    """A radial engine: n pots round a crankcase, radius to their valve boxes, the crankcase's nose looking along axis; behind them a collector
    ring whose outlet leaves towards tail (a direction, default down and back). start: where the first pot stands, degrees from the across."""
    at = V(at)
    ex, ey, w = _axes(axis)
    x, R = Mould(name), radius
    r, rc = min(R * 0.155, R * math.sin(math.pi / n) * 0.36), R * 0.34
    wide = r * 1.75 * deep
    x.turned(at, w, [(-wide * 1.25, rc * 0.7), (-wide * 1.1, rc * 1.0), (wide * 0.95, rc * 1.0), (wide * 1.05, rc * 1.1), (wide * 1.35, rc * 1.1), (wide * 1.45, rc * 0.94), (wide * 1.9, rc * 0.62), (wide * 2.1, rc * 0.36)],
             m["alu"], 14, tones=[0.6, 0.72, 0.8, 1.0, 1.08, 0.95, 1.05, 1.0], caps_tone=(0.5, 0.9))
    for i in range(n):
        a = math.tau * (i + 0.5) / n + math.radians(start)
        x.bolt(at + w * wide * 1.36 + (ex * math.cos(a) + ey * math.sin(a)) * rc * 1.0, w, m["raw"], r * 0.24)
    if nose:
        x.turned(at + w * wide * 1.9, w, [(0, rc * 0.36), (wide * 0.7, rc * 0.36), (wide * 0.72, rc * 0.27), (wide * 1.1, rc * 0.27)], m["raw"], 8, (False, True), tones=[0.7, 0.9, 0.8, 1.0])
    foot, big = rc * 0.93, R * 0.60
    limit = lambda t: (foot + t) * math.tan(math.pi / n) * 0.95
    ring_at = at - w * wide * 1.75
    for i in range(n):
        a = math.tau * i / n + math.radians(start)
        d, side = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        _, q = _cylinder(x, m, at + d * foot, d, -w, r, R - foot, fins, limit, False)
        for s in (-1, 1):
            x.pipe([at + w * wide * 1.15 + d * rc * 1.02 + side * s * r * 0.3, at + w * q * 0.72 + d * (R * 0.9) + side * s * r * 0.72], r * 0.15, m["raw"], 4, caps=(False, False), tones=[0.75, 1.0])
        if collector:
            p = at + d * (foot + (R - foot) * 0.74) - w * q * 0.9
            c = ring_at + d * big
            x.pipe([p, p - w * wide * 0.8, c], r * 0.45, m["burnt"], 6, r, 2, (False, False), tones=[ROOT, HEAT])
    if collector:
        k = max(18, n * 3)
        path = [ring_at + (ex * math.cos(math.tau * i / k) + ey * math.sin(math.tau * i / k)) * big for i in range(k)]
        rings = []
        for i, p in enumerate(path):
            rd = (p - ring_at).normalized()
            rings.append([p + (rd * math.cos(math.tau * (j + 0.5) / 7) + w * math.sin(math.tau * (j + 0.5) / 7)) * r * 0.62 for j in range(7)])
        x.loft(rings + [rings[0]], m["burnt"], (False, False), tones=[_mix(ROOT, HEAT, 0.6 + 0.4 * math.sin(i * 1.7)) for i in range(k)] + [_mix(ROOT, HEAT, 0.6)])
        t = _dir(tail) if tail is not None else (V((0, -1, 0)) - w * 0.6).normalized()
        flat_ = t - w * t.dot(w)
        p = ring_at + (flat_.normalized() if flat_.length > 1e-3 else -ey) * big
        x.stub(p + t * r * 0.3, t, m, r * 3.4, r * 0.66, -w, 0.8, root=HEAT)
    x.oil.append((tuple(at - V((0, rc * 1.4, 0))), R * 0.7))
    return [x.done()]


def stubs(name, m, a, b, n, out, back=None, length=4.0, radius=0.85, sweep=1.0, flange=True):
    """A row of n exhaust stubs between a and b, leaving along out and swept towards back (default: from b to a's side, or to the rear)."""
    a, b, x = V(a), V(b), Mould(name)
    d = (b - a)
    bk = _dir(back) if back is not None else (V((0, 0, -1)) if abs(d.normalized().z) > 0.3 or n == 1 else V((0, 1, 0)))
    for i in range(n):
        p = a.lerp(b, i / (n - 1)) if n > 1 else a.lerp(b, 0.5)
        x.stub(p, out, m, length * _off(0.05), radius * _off(0.03), bk, sweep, flange=flange, tone=_off(0.08))
    return [x.done()]
