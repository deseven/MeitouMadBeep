"""What stands on it: seats, wheels, lamps, drums, stacks, rails, guards, blades."""
import math

from mathutils import Vector

from common.formkit import V
from kits.lacedkit.bars import beam, grip, node
from kits.lacedkit.base import PITCH, _rng, Frame, Shape
from kits.lacedkit.lacquer import _mat
from kits.lacedkit.plates import _lames, _over
from kits.lacedkit.slats import _band, _rows


def _round(n, r=1.0):
    return [(r * math.cos(math.tau * (k + 0.5) / n), r * math.sin(math.tau * (k + 0.5) / n)) for k in range(n)]


def _turned(s, profile, mat, n=12, shades=None):
    """A turned solid along the frame's out: profile [(out, radius)] from its back to its front, closed at both ends; mat one or one a step."""
    rings = [s.add([(x, y, w) for x, y in _round(n, r)]) for w, r in profile]
    mats = mat if isinstance(mat, (list, tuple)) else [mat] * (len(profile) - 1)
    s.cap(rings[0], mats[0], 0.9, back=True)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        s.loft(a, b, mats[i], shades[i] if shades else 1.0)
    s.cap(rings[-1], mats[-1], shades[-1] if shades else 1.0)
    return rings


def _circle(n, r, w=0.0):
    """A closed ring of points round the out axis, its last point its first."""
    return [V((x, y, w)) for x, y in _round(n, r)] + [V((*_round(n, r)[0], w))]


def seat(name, m, at, floor=0.0, width=5.0, yaw=0.0, back=True, cushion="hide", mat="paint"):
    """The standard seat for a rider whose seat is at that point in the vehicle's file (Poses.cs: the cushion's top 4.5 over it, the backrest just behind
    the rider's back); floor: how far over the point it stands (2.5 for the low poses); yaw as the seat's (degrees). A hide cushion strapped to a
    pan on two bent bars, three broad slats laced to a leather board as its back."""
    a = math.radians(yaw)
    ahead, at, up = Vector((math.sin(a), 0, math.cos(a))), V(at), Vector((0, 1, 0))
    mid = at + ahead * 1.6
    f = Frame(mid + up * 2.9, up, ahead)            # its right is the rider's right or left, its up ahead
    s, x, y = Shape(name, f), width / 2, 2.55
    s.new()
    s.bar(V((0, -y, 0.25)), V((0, y, 0.25)), Vector((x + 0.2, 0, 0)), Vector((0, 0, 0.25)), m["frame"])
    c = 0.7
    ring = lambda k, w, dirt=1.0: s.add([(k * u, k * v, w) for u, v in  # noqa: E731
                                         ((-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c))], dirt)
    r = [ring(0.96, 0.5, 0.7), ring(1.03, 0.9), ring(0.98, 1.35), ring(0.82, 1.6)]
    for p, q in zip(r, r[1:]):
        s.loft(p, q, m[cushion] if isinstance(cushion, str) else cushion)
    s.cap(r[-1], _mat(m, cushion))
    for u in (-0.27 * width, 0.27 * width):
        _band(s, m, [(u, -y - 0.12, 0.5), (u, -y + 0.35, 1.52), (u, 0, 1.6), (u, y - 0.35, 1.52), (u, y + 0.12, 0.5)],
              [Vector((0, -1, 0.1)).normalized(), Vector((0, -0.4, 1)).normalized(), Vector((0, 0, 1)), Vector((0, 0.4, 1)).normalized(), Vector((0, 1, 0.1)).normalized()], Vector((1, 0, 0)), 0.8, 0.12, stitch=False)
    parts = [s.build()]
    if floor < 2.2:
        side = up.cross(ahead)
        for e in (-1, 1):
            q = mid + side * (e * 0.34 * width)
            parts += beam(f"{name}l{e}", m, q + up * floor - ahead * 1.9, q + up * 2.95 - ahead * 0.9, 0.95, up=ahead, ends="none") + beam(f"{name}k{e}", m, q + up * floor + ahead * 1.9, q + up * 2.95 + ahead * 0.9, 0.95, up=ahead, ends="none")
            parts += beam(f"{name}f{e}", m, q + up * (floor + 0.25) - ahead * 2.6, q + up * (floor + 0.25) + ahead * 2.6, 0.9)
    if back:
        lean = (up - ahead * 0.0875).normalized()
        out = up.cross(ahead).cross(lean).normalized()      # square to the back, to the rider
        g = Frame(at + up * 8.3 - ahead * 0.72, out, lean)
        b = Shape(f"{name}back", g)
        _rows(b, m, [(-x - 0.2, -4.4, -1.05), (x + 0.2, -4.4, -1.05)], 9.4, mat, 1, wide=(width + 0.4) / 3, missing=0, swap=0, base=0.25, lift=0.0, lines=(0.86,), dent=0.6)
        b.new()
        c, v0, v1 = 0.7, -3.4, 1.9
        ring = lambda k, w, dirt=1.0: b.add([(k * u, (v0 + v1) / 2 + k * (v - (v0 + v1) / 2), w) for u, v in  # noqa: E731
                                             ((-x + c, v0), (x - c, v0), (x - 0.1, v0 + c), (x - 0.1, v1 - c), (x - c, v1), (-x + c, v1), (-x + 0.1, v1 - c), (-x + 0.1, v0 + c))], dirt)
        r = [ring(0.95, -0.4, 0.7), ring(1.0, 0.0), ring(0.84, 0.28)]
        for p, q in zip(r, r[1:]):
            b.loft(p, q, _mat(m, cushion))
        b.cap(r[-1], _mat(m, cushion))
        for u in (-0.27 * width, 0.27 * width):
            _band(b, m, [(u, 3.4, -0.2), (u, v1 - 0.1, 0.22), (u, -0.7, 0.3), (u, v0 + 0.2, 0.2)], [Vector((0, 0.3, 1)).normalized(), Vector((0, 0.2, 1)).normalized(), Vector((0, 0, 1)), Vector((0, -0.2, 1)).normalized()], Vector((1, 0, 0)), 0.75, 0.1, stitch=False)
            b.stud(V((u, 3.1, -0.1)), Vector((0, 0.3, 1)), m["iron"], 0.22)
            b.new()
            b.bar(V((u, -5.2, -1.4)), V((u, 4.0, -1.4)), Vector((0.32, 0, 0)), Vector((0, 0, 0.26)), m["frame"])
        parts.append(b.build())
    return parts


def wheel(name, m, at, dash, radius=1.7):
    """The driver's wheel where the driving poses hold it (at: the seat's point; Poses.Drive, DriveLow), on a column to a dash at game z dash: an
    eight-sided ring bound with cord on a cross of two bars."""
    tilt = math.radians(25)
    hub = V(at) + Vector((0, 9.0, 4.4))
    s = Shape(name, Frame(hub, (0, math.sin(tilt), -math.cos(tilt))))      # facing the driver
    o, i = _round(8, 1.12 * radius), _round(8, 0.84 * radius)
    a0, a1, b1, b0 = (s.add([(x, y, w) for x, y in q]) for q, w in ((o, -0.2), (o, 0.2), (i, 0.2), (i, -0.2)))
    for p, q in ((a0, a1), (a1, b1), (b1, b0), (b0, a0)):
        s.loft(p, q, [m["cord"], m["iron"], m["cord"], m["cord"]] * 2)
    s.bar(V((0, -0.95 * radius, 0)), V((0, 0.95 * radius, 0)), Vector((0.2, 0, 0)), Vector((0, 0, 0.12)), m["raw"])
    s.bar(V((-0.95 * radius, 0, 0.02)), V((0.95 * radius, 0, 0.02)), Vector((0, 0.2, 0)), Vector((0, 0, 0.12)), m["raw"])
    _turned(s, [((hub.z - dash) / math.cos(tilt), 0.32), (-0.35, 0.36)], m["frame"], 6)
    _turned(s, [(-0.35, 0.7), (-0.1, 0.7), (0.3, 0.45)], m["iron"], 8)
    return [s.build()]


def lamp(name, m, at, along=(0, 0, 1), size=3.0, foot=1.6, down=(0, -1, 0), mat="lame"):
    """A lamp with the middle of its lens at `at`, shining along: a round can under a hood of two lames, two bars before the lens, on a forged stem foot
    units long to a guard plate (foot 0: none)."""
    f, k = Frame(at, along), size
    s, colour = Shape(name, f), _mat(m, mat)
    s.new(0.95)
    _turned(s, [(-0.85 * k, 0.24 * k), (-0.62 * k, 0.4 * k), (-0.02 * k, 0.4 * k), (-0.02 * k, 0.33 * k)], [m["frame"]] * 3, 10)
    lens = s.add([(x, y, 0.0) for x, y in _round(10, 0.35 * k)])
    s.cap(lens, m["lamp"], 1.2)
    lines, outs = [], []
    for w, q in ((-0.72 * k, 0.36), (-0.3 * k, 0.44), (0.22 * k, 0.47)):
        an = [math.radians(-4 + 188 * i / 8) for i in range(9)]
        lines.append([V((q * k * math.cos(t), q * k * math.sin(t), w)) for t in an])
        outs.append([V((math.cos(t), math.sin(t), 0)) for t in an])
    _lames(s, m, lines, mat, 1, thick=0.1 * k, lift=0.07 * k, over=0.06 * k, outs=outs, lining="board", crown=0.02 * k)
    for y in (-0.13 * k, 0.11 * k):
        s.bar(V((-0.4 * k, y, 0.06 * k)), V((0.4 * k, y, 0.06 * k)), Vector((0, 0.035 * k, 0)), Vector((0, 0, 0.035 * k)), m["iron"])
    parts = [s.build()]
    if foot:
        d, out = V(down).normalized(), V(along).normalized()
        a = V(at) - out * (0.36 * k) + d * (0.3 * k)
        b = a + d * (0.12 * k + foot)
        parts += beam(f"{name}stem", m, a, b, 0.32 * k, up=out, ends="none") + node(f"{name}foot", m, b - d * 0.15, 0.4 * k, -d, out, wedge=False)
    return parts


def drum(name, m, at, axis=(0, 0, 1), radius=3.2, length=9.0, down=(0, -1, 0), mat="lame", cradle=1.0, far=False):
    """A drum with its middle at `at`: lames round a cask, two straps, a filler on its upper side, in a cradle of two forged saddles whose foot is cradle
    units under it (0: none; upright it needs none)."""
    a, d = V(axis).normalized(), V(down).normalized()
    level = abs(a.dot(d)) < 0.7
    f = Frame(at, a, -d if level else (0, 0, 1))
    s, r, h, n = Shape(name, f), radius, length / 2, 14 if not far else 10
    for e in (-1, 1):          # the ends, dished
        rows = [s.add([(x, y, e * w) for x, y in _round(n, q)], t) for q, w, t in ((r - 0.05, h - 0.3, 0.8), (0.9 * r, h, 1.0), (0.78 * r, h - 0.05, 0.7), (0.72 * r, h - 0.4, 0.8))]
        for p, q in zip(rows, rows[1:]):
            s.loft(*((p, q) if e > 0 else (q, p)), m["iron"])
        s.cap(rows[-1], m["frame"], back=e < 0)
    k = max(3, round(length / 2.8))
    lines = [_circle(n, r - 0.35, -h + 0.1 + (length - 0.8) * i / k) for i in range(k + 1)]
    _lames(s, m, lines, mat, 1, closed=True, far=far, outs=[[V((p.x, p.y, 0)).normalized() for p in line] for line in lines], lift=0.3, over=0.4)
    parts = [s.build()]
    if level:
        parts += node(f"{name}cap", m, f.p(0, r + 0.55, 0.05 * length), 0.42 * r, -d, a)
    for i, w in enumerate((-0.3 * length, 0.3 * length)):
        q = Shape(f"{name}strap{i}", f.move(w=w))
        ring = _round(n, r + 0.42)
        if level and not far:         # over the top, down to the saddle
            ring = [(x, y) for x, y in ring if y > -0.35 * r]
            ring.sort(key=lambda p: math.atan2(p[1] + 0.4 * r, p[0]))
        _band(q, m, [V((x, y, 0)) for x, y in ring], [V((x, y, 0)).normalized() for x, y in ring], Vector((0, 0, 1)), 1.3, stitch=False, closed=not (level and not far))
        if level:
            x, y = ring[len(ring) // 2 - 2]
            o = V((x, y, 0)).normalized()
            for e in (-0.3, 0.3):
                q.stud(V((x, y, e)) + o * 0.2, o, m["iron"], 0.24)
        if level and cradle:
            b, half = r + cradle, 0.55
            out = [(-0.95 * r, -b), (0.95 * r, -b), (0.95 * r, -0.55 * r), (0.8 * r, -0.42 * r), (0.45 * r, -0.86 * r), (-0.45 * r, -0.86 * r), (-0.8 * r, -0.42 * r), (-0.95 * r, -0.55 * r)]
            p0, p1 = q.add([(x, y, -half) for x, y in out], 0.8), q.add([(x, y, half) for x, y in out], 0.8)
            q.loft(p0, p1, m["frame"])
            q.cap(p0, m["frame"], back=True, holes=[])
            q.cap(p1, m["frame"], holes=[])
        parts.append(q.build())
    return parts


def stack(name, m, at, height=12.0, to=(0, 1, 0), radius=0.95, back=(0, 0, -1), mat="paint"):
    """An exhaust stack from `at` (its flange) height units along to: a thick pipe standing in a collar of slats strapped round it, its mouth cut
    slanting towards back. Smoke leaves at `at` + to * height."""
    s = Shape(name, Frame(at, to, back))
    r, h, n = radius, height, 8
    s.new()
    _turned(s, [(0.0, 2.3 * r), (0.35, 2.3 * r), (0.55, 2.05 * r)], m["iron"], 10)

    def ring(q, w, dirt=1.0):
        return s.add([(x, y, w(y) if callable(w) else w) for x, y in _round(n, q)], dirt)

    def mouth(y):
        return h - 0.6 * (y + r)
    rings = [ring(r, 0.45), ring(r, mouth), ring(0.66 * r, mouth), ring(0.62 * r, h - 3.2 * r, 0.4)]
    for a, b, q in zip(rings, rings[1:], (m["frame"], m["raw"], m["hole"])):
        s.loft(a, b, q)
    s.cap(rings[-1], m["hole"], 0.6)
    a, tall = 0.16 * h, 0.56 * h
    path = _circle(8, 1.3 * r, a)
    _rows(s, m, path, tall, mat, 1, up=Vector((0, 0, 1)), wide=1.2, missing=0, ties=False, base=0.25, lift=0.5, dent=0.6)
    for w in (0.3, 0.74):
        ring_ = [V((x, y, a + tall * w)) for x, y in _round(12, 1.3 * r + 1.12 - 0.35 * w)]
        _band(s, m, ring_, [V((p.x, p.y, 0)).normalized() for p in ring_], Vector((0, 0, 1)), 0.95, 0.16, stitch=False, closed=True)
    return [s.build()]


def rail(name, m, points, height=9.0, step=PITCH, mat="frame", far=False):
    """A railing along game points on the deck: forged stanchions in guard plates at the points and every step between them, two bars along, the upper
    one bound with cord where hands take it."""
    pts, up = [V(p) for p in points], Vector((0, 1, 0))
    posts, parts = [pts[0]], []
    for a, b in zip(pts, pts[1:]):
        n, d = max(1, round((b - a).length / step)), (b - a).normalized()
        posts += [a.lerp(b, (i + 1) / n) for i in range(n)]
        for k, z in ((1.0, 0.95), (0.54, 0.75)):
            parts += beam(f"{name}r{len(parts)}", m, a + up * (height * k) - d * 0.8, b + up * (height * k) + d * 0.8, z, ends="none" if far else "flat", mat=mat)
        for i in range(0 if far else n):
            c = a.lerp(b, (i + 0.5) / n) + up * height
            parts += grip(f"{name}g{len(parts)}", m, c - d * 1.5, c + d * 1.5, 0.62, 3)
    for i, p in enumerate(posts):
        parts += beam(f"{name}p{i}", m, p + up * (0 if far else 0.1), p + up * (height + 0.3), 1.05, up=(0, 0, 1), ends="none", mat=mat)
        if not far:
            parts += node(f"{name}n{i}", m, p + up * 0.2, 0.95, up, (0, 0, 1), wedge=False)
    return parts


def guard(name, m, at, radius=4.6, width=4.4, side=1, mat="lame", stay=True, far=False):
    """A wheel's mudguard round the wheel's middle `at`: lames lapping down both ways from a strap over its top, like a shoulder's, radius from the
    middle to their inner faces (the tyre's and its travel), width across; side: +1 on +x, -1 on -x (the stay to the body stands on the inner side)."""
    c, x = V(at), width / 2
    s, lines, outs = Shape(name), [], []
    for i in range(7):
        a = math.radians(18 + 144 * i / 6)
        d, along = Vector((0, math.sin(a), math.cos(a))), Vector((1, 0, 0))
        r = radius + 0.1 + (0.35 if i in (0, 6) else 0)
        lines.append([c + along * (side * u) + d * (r + v) for u, v in ((-x, -0.25), (-0.62 * x, 0.1), (0.35 * x, 0.12), (0.86 * x, -0.15), (x, -1.05))])
        outs.append([d, d, d, (d + along * (0.5 * side)).normalized(), (d * 0.25 + along * side).normalized()])
    kw = dict(far=far, lining="board", lift=0.35, over=0.5)
    _lames(s, m, lines[3:], mat, 1, outs=outs[3:], **kw)
    _lames(s, m, lines[:4], mat, -1, outs=outs[:4], **kw)
    parts = [s.build()] + _over(f"{name}strap", m, lines[3], outs[3], (0, 0, 1), 0.42, 1.5)
    if stay:
        u = c.x - side * (x - 0.4)
        parts += beam(f"{name}s", m, (u + side * 0.8, c.y + radius - 0.5, c.z), (u - side * 3.0, c.y + radius - 0.5, c.z), 1.3)
        for e in (-1, 1):
            q = math.radians(90 + e * 48)
            parts += beam(f"{name}a{e}", m, (u, c.y + radius - 0.4, c.z), (u, c.y + (radius - 0.35) * math.sin(q), c.z + (radius - 0.35) * math.cos(q)), 0.95, up=(1, 0, 0), ends="none")
    return parts


def blade(name, m, root, tip, chord=4.0, up=(0, 1, 0), thick=0.55, mat="paint", tipped="accent"):
    """A rotor's blade from root to tip (leave the hub's own radius free), chord wide, facing up: one long forged blade with a ridge along it and a slanting
    point, its root bound with cord behind a guard plate; tipped: the paint on its last tenth (None: none)."""
    a, d, up = V(root), V(tip) - V(root), V(up).normalized()
    length, colour = d.length, _mat(m, mat)
    d.normalize()
    f = Frame(a, up, d)
    x, g = chord / 2, min(5.5, 0.17 * length)          # the grip's length
    s = Shape(name, f)
    s.new(1.0)
    rows, n = [], max(4, round(length / 7))
    for i in range(n + 1):
        t = i / n
        v = g + 0.4 + (length - g - 0.4 - 0.9 * chord) * t
        q = (0.8 + 0.2 * min(1.0, 3 * t)) * (1 - 0.1 * t)
        j = _rng.uniform(-0.05, 0.05)
        rows.append([(-x * q, v, 0.5 * thick), (-x * q + 0.3, v, 0.78 * thick), (-0.18 * x, v, thick + 0.12 + j), (x * q - 0.3, v, 0.72 * thick), (x * q, v, 0.42 * thick), (x * q - 0.3, v, 0.1 * thick), (-x * q + 0.3, v, 0.1 * thick)])
    e = rows[-1]
    rows.append([(p[0], length - 0.9 * chord * (0.06 + 0.8 * (p[0] + x) / chord) + 0.2, p[2]) for p in e])
    colours = [colour, colour, colour, m["edge"], m["edge"], colour, colour]
    rings = [s.add(r) for r in rows]
    for r in rings:
        for q in r:
            s.uv[q] = (0.42 * s.v[q].y, 0.8 * s.v[q].x)
    for i, (p, q) in enumerate(zip(rings, rings[1:])):
        c = [_mat(m, tipped)] * 7 if tipped and i >= n - max(0, round(0.1 * length / ((length - g) / n)) - 1) else colours
        s.loft(p, q, c)
    s.cap(rings[0], colour, back=True)
    s.cap(rings[-1], m["edge"])
    mid = f.p(0, 0, 0.45 * thick)
    parts = [s.build()]
    parts += beam(f"{name}tang", m, mid, V(mid) + d * (g + 1.0), 0.42 * chord, up=up, ends="none", mat="iron")
    parts += grip(f"{name}grip", m, V(mid) + d * 1.0, V(mid) + d * (g - 0.1), 0.29 * chord, max(3, round(g / 0.9)))
    parts += node(f"{name}guard", m, V(mid) + d * (g + 0.25), 0.46 * chord, d, up, wedge=False)
    return parts
