"""Bars and the guard plates on them."""
import math

from mathutils import Vector

from common.formkit import V
from kits.lacedkit.base import SIZES, _rng, Frame, Shape
from kits.lacedkit.lacquer import _mat


def _oval(k, wide=1.0, high=1.0):
    x, y = 0.52 * k * wide, 0.45 * k * high
    return [(x, 0), (0.56 * x, y), (-0.56 * x, y), (-x, 0), (-0.56 * x, -y), (0.56 * x, -y)]


def beam(name, m, a, b, size="M", up=(0, 1, 0), ends="flat", mat="frame"):
    """The standard forged bar from a to b, slightly oval, its broad faces up and down (up). ends: flat (beaten flat and rounded), none (it ends in a
    guard plate or a panel)."""
    mat, d = _mat(m, mat), V(b) - V(a)
    length, k = d.length, SIZES.get(size, size)
    s = Shape(name, Frame(a, d, up))
    s.new(_rng.uniform(0.9, 1.08))
    e, t = 0.02 * k, min(1.15 * k, 0.3 * length)
    rows = [(0.0, 1, 1), (length, 1, 1)] if ends == "none" else [
        (0.0, 0.72, 0.42), (0.3 * k, 1.16, 0.52), (t, 1, 1), (length - t, 1, 1), (length - 0.3 * k, 1.16, 0.52), (length, 0.72, 0.42)]
    rings = [s.add([(x + _rng.uniform(-e, e), y + _rng.uniform(-e, e), w) for x, y in _oval(k, p, q)]) for w, p, q in rows]
    for r, (w, _, _) in zip(rings, rows):
        for i, q in enumerate(r):
            s.uv[q] = (w, 0.6 * k * abs(i - 3))
    shades = [_rng.uniform(0.86, 1.12) for _ in range(6)]
    for i, (p, q) in enumerate(zip(rings, rings[1:])):
        s.loft(p, q, mat, [c * (1.12 if len(rings) > 2 and i != 2 else 1) for c in shades])
    s.cap(s.add([s.v[i] for i in rings[0]]), mat, back=True)
    s.cap(s.add([s.v[i] for i in rings[-1]]), mat)
    return [s.build()]


def node(name, m, at, size="M", out=(0, 0, 1), up=(0, 1, 0), wedge=True, mat="iron", **_):
    """The guard plate where bars meet: a thick round plate on the bar that runs along out, a wedge driven through the bar before it."""
    k, mat = SIZES.get(size, size), _mat(m, mat)
    s = Shape(name, Frame(at, out, up))
    s.new(_rng.uniform(0.9, 1.05))
    n, r, t = 12, 1.02 * k, 0.2 * k
    ring = lambda q, w: s.add([(r * q * math.cos(a) * (1 + 0.035 * math.cos(4 * a)), r * q * math.sin(a) * (1 + 0.035 * math.cos(4 * a)), w) for a in (math.tau * (i + 0.5) / n for i in range(n))])  # noqa: E731
    a, b, c = ring(1.0, -t), ring(1.0, 0.55 * t), ring(0.86, t)
    s.cap(a, mat, 0.9, back=True)
    s.loft(a, b, mat, 0.9)
    s.loft(b, c, mat, [_rng.uniform(1.0, 1.35) for _ in range(n)])
    s.cap(c, mat)
    if wedge:
        w = t + 0.17 * k
        s.bar(V((-0.86 * k, 0.03 * k, w)), V((0.80 * k, -0.02 * k, w)), Vector((0, 0.15 * k, 0)), Vector((0, 0, 0.17 * k)), m["raw"], 0.85, 0.7)
    return [s.build()]


def knee(name, m, corner, along, up=(0, 1, 0), size=4.0, thick=0.9, mat="frame"):
    """The bracket in the corner between two parts, one leaving it along, the other up: a forged bar bent in a curve between two rounded feet; size: its
    legs."""
    a, b, k, mat = V(along).normalized(), V(up).normalized(), size, _mat(m, mat)
    s = Shape(name, Frame(V(corner) - a.cross(b) * (thick / 2), a.cross(b), b))
    s.new(_rng.uniform(0.9, 1.1))
    t = 0.2 * k
    inner = [(1.0, 0.16), (0.62, 0.22), (0.4, 0.4), (0.22, 0.62), (0.16, 1.0)]
    outer = [(1.0, 0.0), (0.45, 0.0), (0.16, 0.16), (0.0, 0.45), (0.0, 1.0)]
    r = [s.add([(k * x, k * y, w) for x, y in line]) for line, w in ((outer, 0), (outer, thick), (inner, thick), (inner, 0))]
    for p, q, c in ((r[0], r[1], 0.9), (r[1], r[2], 1.0), (r[2], r[3], 1.1), (r[3], r[0], 0.9)):
        s.loft(q, p, mat, c, closed=False)
    s.face([q[0] for q in r], mat)
    s.face([q[-1] for q in r][::-1], mat)
    for w, o, x, y in ((thick, 1, 0.86, 0.09), (0, -1, 0.09, 0.86)):
        s.stud(V((k * x, k * y, w)), Vector((0, 0, o)), m["iron"], 0.07 * k)
    return [s.build()]


def grip(name, m, a, b, radius=0.8, turns=None):
    """Cord wound round a bar from a to b, where hands go; radius: the cord's own. turns: how many of its turns stand proud (default one in 1.3)."""
    d = V(b) - V(a)
    s, n = Shape(name, Frame(a, d)), 6
    turns = max(1, round(d.length / 1.3)) if turns is None else turns
    s.new(_rng.uniform(0.9, 1.05))
    rings = []
    for i in range(2 * turns + 1):
        r, w = radius * (0.9 if i % 2 == 0 else 1.0), d.length * i / (2 * turns)
        ring = s.add([(r * math.cos(q), r * math.sin(q), w) for q in (math.tau * k / n for k in range(n + 1))], 0.72 if i % 2 == 0 else 1.0)
        for k, q in enumerate(ring):
            s.uv[q] = (k * radius * 1.05, w + 0.06 * k)         # its turns climb
        rings.append(ring)
    s.cap(rings[0][:-1], m["cord"], back=True)
    for p, q in zip(rings, rings[1:]):
        s.loft(p, q, m["cord"], closed=False)
    s.cap(rings[-1][:-1], m["cord"])
    return [s.build()]
