"""Pipes, valves and what is put together of them."""
import math

from kits.mouldkit import V, _axes, _bent, _dir, _sweep, Frame
from kits.rigkit.base import RNG, _clamp, _off, Mould


def _band(x, m, at, axis, r, to=None, reach=1.4, mat=None):
    """A strap round a pipe and its bracket towards to."""
    x.turned(at, axis, [(-0.42, r * 0.98), (-0.4, r * 1.0 + 0.24), (0.4, r * 1.0 + 0.24), (0.42, r * 0.98)], mat or m["frame"], 8, (False, False), tones=[0.7, 1.3, 1.3, 0.7])
    if to is not None:
        t = _dir(to)
        x.box(Frame(V(at) + t * r * 0.8, t, axis), r * 1.1 + 0.5, 0.9, reach + r * 0.2, mat or m["frame"], 0.0, tone=1.0)
        x.box(Frame(V(at) + t * (r + reach - 0.1), t, axis), r * 1.9 + 1.0, 1.5, 0.35, mat or m["frame"], 0.1, tone=1.1)


def bent(points, bends, steps=4):
    """A path through points whose inner corners are arcs of a circle; bends: how far from the corner each begins."""
    pts = [V(p) for p in points]
    path = [pts[0]]
    for a, p, b, t in zip(pts, pts[1:], pts[2:], bends if isinstance(bends, (list, tuple)) else [bends] * (len(pts) - 2)):
        u, v = (a - p).normalized(), (b - p).normalized()
        w = math.sin(u.angle(v) / 2)
        for i in range(steps + 1):
            k = i / steps
            f = ((1 - k) ** 2, 2 * k * (1 - k) * w, k * k)
            path.append(((p + u * t) * f[0] + p * f[1] + (p + v * t) * f[2]) / sum(f))
    return path + [pts[-1]]


def pipe(name, m, points, r=1.4, flanges=(0.0, 1.0), clamps=(), studs=6, bend=None, mat=None, sides=None, ends=(True, True)):
    """A run of thick pipe through game points with real bends. flanges: the shares of its length where a bolted flange pair sits (0 and 1 its ends);
    clamps: [(share, way to the frame, reach)], a strap round it with a bracket that long. r 1.2 to 3. Give every run a beginning and an end: a tank,
    a valve, a pump."""
    x, sides = Mould(name), sides or (10 if r > 1.9 else 8)
    path = _bent([V(p) for p in points], r * 2.4 if bend is None else bend, 3)
    rings, dirs = _sweep(path, [r] * len(path), sides)
    x.loft(rings, mat or m["lead"], ends, tones=[_off(0.1) for _ in rings])
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + (b - a).length)

    def spot(share):
        q = _clamp(share, 0, 1) * at[-1]
        i = next(j for j in range(len(path) - 1) if q <= at[j + 1] + 1e-6)
        return path[i].lerp(path[i + 1], (q - at[i]) / max(1e-6, at[i + 1] - at[i])), (path[i + 1] - path[i]).normalized()
    for f in flanges:
        p, d = spot(f)
        x.flange(p, d, r, m["flange"], sides, studs=studs, tone=_off(0.08))
        x.oil.append((p, r * 2.4))
    for c in clamps:
        p, d = spot(c[0])
        _band(x, m, p, d, r, c[1], c[2] if len(c) > 2 else 1.4)
    return [x.done()]


def _handwheel(x, m, at, axis, R, rim=None, dish=0.35, mat=None):
    """The valve wheel: a thick rim, four spokes, a nut."""
    at, (ex, ey, w) = V(at), _axes(axis)
    t, mat, n = rim or (0.17 + R * 0.075), mat or m["accent"], 10
    rings = []
    for i in range(n):
        a = math.tau * i / n
        o = ex * math.cos(a) + ey * math.sin(a)
        rings.append([at + w * dish + o * (R + t * p * 1.1) + w * t * q for p, q in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8))])
    x.loft(rings + [rings[0]], mat, (False, False), points=[0.75, 1.15, 1.35, 1.0], tones=[_off(0.12) for _ in range(n)] + [1.0])
    s = RNG.uniform(0, math.pi / 2)
    for i in range(4):
        a = s + math.pi / 2 * i
        o, side = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        x.loft([[c + side * p * k + w * q * t * 0.7 for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for c, k in ((at, t * 1.3), (at + w * dish + o * R * 0.97, t * 0.85))], mat, (False, False), side=[0.7, 1.0, 1.25, 1.0])
    x.turned(at - w * 0.12, w, [(0, t * 2.3), (0.3 + t, t * 2.1), (0.55 + t, t * 1.1)], m["raw"], 6, (False, True), tones=[0.8, 1.1, 1.2])


def handwheel(name, m, at, axis="+y", r=2.2, mat=None):
    """The valve wheel alone, at its hub, looking along axis: a brake, a hatch, a tiller."""
    x = Mould(name)
    _handwheel(x, m, at, axis, r, mat=mat)
    return [x.done()]


def _valve(x, m, at, axis, r, up="+y", wheel=None, stem=1.0, flanges=True, studs=6):
    at, d, u = V(at), _dir(axis), _dir(up)
    u = (u - d * u.dot(d)).normalized()
    long = r * 1.75 + 0.5
    x.turned(at, d, [(-long, r * 1.02), (-long * 0.72, r * 1.05), (-long * 0.42, r * 1.5), (long * 0.42, r * 1.5), (long * 0.72, r * 1.05), (long, r * 1.02)], m["lead"], 8, tones=[0.8, 0.85, 1.1, 1.1, 0.85, 0.8], up=u)
    if flanges:
        for k in (-1, 1):
            x.flange(at + d * k * long, d, r, m["flange"], 8, studs=studs)
    h = r * 1.5
    x.turned(at + u * h * 0.72, u, [(0, r * 1.0), (h * 0.55, r * 0.85), (h * 0.55, r * 1.25), (h * 0.55 + 0.45, r * 1.25), (h * 0.55 + 0.6, r * 0.5), (h * 0.55 + 0.6 + r * 0.8, r * 0.36)], m["lead"], 8, (False, True), tones=[0.8, 0.8, 1.2, 1.3, 0.85, 1.0])
    top = at + u * (h * 1.27 + 0.6 + r * 0.8)
    x.turned(top - u * 0.1, u, [(0, 0.2 + r * 0.06), (stem + 0.3, 0.2 + r * 0.06)], m["raw"], 5)
    _handwheel(x, m, top + u * stem, u, wheel or (r * 1.35 + 0.75))
    x.oil.append((at, r * 3))
    return top + u * stem


def valve(name, m, at, axis="+x", r=1.4, up="+y", wheel=None, stem=1.0):
    """A cast valve in a run of pipe of radius r: at its middle, axis along the pipe, its body between two flange pairs, its wheel (radius wheel) in dull ochre
    towards up. It covers r * 1.75 + 0.5 of the pipe on each side."""
    x = Mould(name)
    _valve(x, m, at, axis, r, up, wheel, stem)
    return [x.done()]


def manifold(name, m, a, b, n=3, r=1.6, up="+y", branch=None, length=3.4, valves=True, blind=(True, True)):
    """A thick header of radius r from a to b with n branches towards up, a valve with its wheel (looking sideways) in each, a flange on each branch's end;
    blind: whether its own ends are closed with a blind flange."""
    a, b, x = V(a), V(b), Mould(name)
    d = (b - a).normalized()
    u = _dir(up)
    u = (u - d * u.dot(d)).normalized()
    out, q = u.cross(d), branch or r * 0.62
    x.turned(a, d, [(0, r), (0.5 * (b - a).length, r), ((b - a).length, r)], m["lead"], 10, tones=[0.95, _off(0.08), 0.95])
    for p, k, on_ in ((a, -1, blind[0]), (b, 1, blind[1])):
        x.flange(p - d * k * 0.2, d * k, r, m["flange"], 10, blind=on_)
    for i in range(n):
        p = a.lerp(b, (i + 0.5) / n)
        x.turned(p, u, [(r * 0.7, q * 1.5), (r * 1.15, q * 1.05), (r + length, q)], m["lead"], 8, tones=[0.75, 1.0, 0.95])
        if valves:
            _valve(x, m, p + u * (r + length * 0.62), u, q, out, None, 0.5, False)
        x.flange(p + u * (r + length), u, q, m["flange"], 8)
    return [x.done()]


def tree(name, m, at, height=15.0, r=1.5, arms=("+x", "-x"), reach=5.0, wheel="+z", cap=True):
    """The wellhead: a thick upright pipe of radius r on a big foot flange at at, height high, a main valve, a cross with an arm to each of arms (reach long, a
    valve and a blind flange on it), a second valve and a blind cap. wheel: the way the main wheels look."""
    x, at, up = Mould(name), V(at), V((0, 1, 0))
    x.turned(at, up, [(0, r * 2.5), (0.7, r * 2.5), (0.85, r * 2.3), (0.85, r * 1.5), (height * 0.2, r * 1.1), (height * 0.2, r)], m["lead"], 12, (True, False), tones=[0.7, 1.15, 1.2, 0.7, 1.0, 0.9])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.rivet(at + V((math.cos(a), 0, math.sin(a))) * r * 2.0 + up * 0.85, up, m["flange"], 0.42, 1.35)
    x.turned(at, up, [(height * 0.15, r), (height * 0.94, r)], m["lead"], 10, (False, False), tones=[0.9, 1.05])
    _valve(x, m, at + up * height * 0.34, up, r, wheel, None, 0.7)
    c = at + up * height * 0.62
    x.turned(c, up, [(-r * 1.5, r * 1.1), (-r * 1.2, r * 1.45), (r * 1.2, r * 1.45), (r * 1.5, r * 1.1)], m["lead"], 8, tones=[0.8, 1.05, 1.15, 0.9])
    for k in (-1, 1):
        x.flange(c + up * k * r * 1.75, up, r, m["flange"], 8)
    for way in arms:
        d = _dir(way)
        x.turned(c, d, [(r * 0.9, r * 1.15), (r * 1.7, r * 0.8), (reach, r * 0.8)], m["lead"], 8, tones=[0.8, 1.0, 1.0])
        _valve(x, m, c + d * (reach * 0.6 + 0.3), d, r * 0.72, up, None, 0.5, False)
        x.flange(c + d * reach, d, r * 0.8, m["flange"], 8, blind=True)
    if cap:
        _valve(x, m, at + up * height * 0.84, up, r * 0.82, wheel, None, 0.6, False)
        x.flange(at + up * height * 0.95, up, r, m["flange"], 8, blind=True)
    x.oil.append((at + up * height * 0.3, r * 4))
    return [x.done()]
