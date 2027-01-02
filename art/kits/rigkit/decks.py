"""Sheet, gratings, decks, the hut, ladders and rails."""
import math

from kits.mouldkit import V, _dir, Frame
from kits.rigkit.base import PITCH, RNG, _off, _size, Mould
from kits.rigkit.lattice import _angle, _gusset, strut


def _corrugated(x, f, w, h, mat, top=None, low=None, pitch=1.5, deep=0.32, thick=0.13, ragged=0.0, tone=1.0):
    """A corrugated sheet on a frame, its ridges along the frame's up, thick at its edges. top, low: functions of the place across for its upper and lower edge."""
    n = max(2, round(w / pitch) * 2)
    us, k, shade = [-w / 2 + w * i / n for i in range(n + 1)], 1 / mat["tile"], tone * _off(0.08)
    lo = [(low(u) if low else -h / 2) + RNG.uniform(0, ragged) for u in us]
    hi = [(top(u) if top else h / 2) - RNG.uniform(0, ragged * 0.5) for u in us]
    pt = lambda i, v, e: f.p(us[i], v, (deep if i % 2 else 0.0) + e)
    x.new()
    x.shift = (x.shift[0], max(hi) * k + 0.05 + RNG.random() * max(0.0, 0.9 - (max(hi) - min(lo)) * k))      # clear of the picture's foot, it has a yellow line
    for i in range(n):
        uv = [(us[a] * k, -v * k) for a, v in ((i, lo[i]), (i + 1, lo[i + 1]), (i + 1, hi[i + 1]), (i, hi[i]))]
        for e, out, crest in ((thick, 1, 1), (0.0, -1, 0)):
            ts = [shade * (1.16 if a % 2 == crest else 0.7) * (0.88 if j < 2 else 1.0) for j, a in enumerate((i, i + 1, i + 1, i))]
            x.face([pt(i, lo[i], e), pt(i + 1, lo[i + 1], e), pt(i + 1, hi[i + 1], e), pt(i, hi[i], e)], mat, uv, ts, f.out * out)
        for v, way in ((lo, -1), (hi, 1)):
            x.face([pt(i, v[i], 0), pt(i + 1, v[i + 1], 0), pt(i + 1, v[i + 1], thick), pt(i, v[i], thick)], mat, None, 1.35 * shade, f.up * way)
    for i, way in ((0, -1), (n, 1)):
        x.face([pt(i, lo[i], 0), pt(i, hi[i], 0), pt(i, hi[i], thick), pt(i, lo[i], thick)], mat, None, 1.3 * shade, f.across * way)


def panel(name, m, frame, w=PITCH, h=8.0, kind="sheet", mat=None, ragged=0.35):
    """A single wall of sheet on a frame (the middle of its back): "sheet" (corrugated, its ridges upright, bolted to two flat bars behind it), "plate" (a flat
    plate with a bar round its edge), "patched" (a sheet with a second one over a corner)."""
    x, f, mat = Mould(name), frame, mat or m["sheet" if kind != "plate" else "frame"]
    if kind == "plate":
        x.box(f, w, h, 0.4, mat, 0.1, (True, True))
        for u, v, a, b in ((0, h / 2 - 0.3, w, 0.6), (0, -h / 2 + 0.3, w, 0.6), (w / 2 - 0.3, 0, 0.6, h - 1.2), (-w / 2 + 0.3, 0, 0.6, h - 1.2)):
            x.box(f, a, b, 0.24, mat, 0.0, (False, True), z=0.4, u=u, v=v, tone=1.15)
        return [x.done()]
    _corrugated(x, f, w, h, mat, ragged=ragged)
    for v in (-h * 0.3, h * 0.3):
        x.box(f, w - 0.3, 0.9, 0.3, m["frame"], 0.0, (True, False), z=-0.3, v=v)
        for u in (-w * 0.36, 0, w * 0.36):
            x.rivet(f.p(u, v, 0.42), f.out, m["raw"], 0.3, 1.1)
    if kind == "patched":
        _corrugated(x, f.moved(w * 0.18, -h * 0.16, 0.4), w * 0.52, h * 0.5, m["other"], tone=0.9)
        for u, v in ((-0.03, 0.02), (0.38, 0.02), (0.38, -0.34)):
            x.rivet(f.p(u * w, v * h, 0.86), f.out, m["raw"], 0.32, 1.1)
    return [x.done()]


def grating(name, m, x0, x1, z0, z1, y, along="z", pitch=1.35, under=True, frame=True, mat=None):
    """A floor to stand on, its top at y, its frame's foot 1.0 below: thick bars along z or x in a frame of angle iron, a dark sheet below them (under=False: one
    sees through)."""
    x, mat, up = Mould(name), mat or m["deck"], V((0, 1, 0))
    p = (lambda a, h, b: V((a, h, b))) if along == "z" else (lambda a, h, b: V((b, h, a)))
    a0, a1, b0, b1 = (x0, x1, z0, z1) if along == "z" else (z0, z1, x0, x1)
    e = 0.5 if frame else 0.0
    n = max(1, round((a1 - a0 - 2 * e) / pitch))
    for i in range(n):                                                       # the bars, open below
        a = a0 + e + (a1 - a0 - 2 * e) * (i + 0.5) / n
        x.loft([[p(a - 0.24, y - 0.62, b), p(a - 0.24, y - 0.04, b), p(a + 0.24, y - 0.04, b), p(a + 0.24, y - 0.62, b)] for b in (b0 + e * 0.6, b1 - e * 0.6)], mat, (False, False), points=[0.55, 1.45, 1.45, 0.55], skip=(3,), shade=_off(0.12))
    ties = max(1, round((b1 - b0) / 5))
    for i in range(ties):
        b = b0 + (b1 - b0) * (i + 0.5) / ties
        x.loft([[p(a, y - 0.5, b - 0.3), p(a, y - 0.2, b - 0.3), p(a, y - 0.2, b + 0.3), p(a, y - 0.5, b + 0.3)] for a in (a0 + e * 0.6, a1 - e * 0.6)], mat, (False, False), side=[0.8, 1.1, 0.8, 0.6], skip=(3,))
    if frame:
        for q in (0, 1):
            a, s = (a0, 1) if q == 0 else (a1, -1)
            x.loft([[p(a, y - 1.0, b), p(a, y + 0.06, b), p(a + s * 0.62, y + 0.06, b), p(a + s * 0.62, y - 1.0, b)] for b in (b0, b1)], m["frame"], points=[0.9, 1.5, 1.35, 0.7])
            b, s = (b0, 1) if q == 0 else (b1, -1)
            x.loft([[p(a, y - 1.0, b), p(a, y + 0.03, b), p(a, y + 0.03, b + s * 0.62), p(a, y - 1.0, b + s * 0.62)] for a in (a0 + 0.62, a1 - 0.62)], m["frame"], (False, False), points=[0.9, 1.5, 1.35, 0.7])
    if under:
        for h, way, t in ((y - 0.8, 1, 0.7), (y - 0.86, -1, 0.8)):
            x.new().face([p(a, h, b) for a, b in ((a0 + 0.1, b0 + 0.1), (a1 - 0.1, b0 + 0.1), (a1 - 0.1, b1 - 0.1), (a0 + 0.1, b1 - 0.1))], m["hole"], None, t, up * way)
    return [x.done()]


def deck(name, m, x0, x1, z0, z1, y, mat=None, beams="S", skip=(), other=()):
    """A floor whose top is at y: gratings at the pitch on angle irons (beams: their size, None for none). skip, other: (column, row) left out or closed with a plate.
    What it lies on ends 1.0 below y."""
    parts = []
    nx, nz = max(1, round((x1 - x0) / PITCH)), max(1, round((z1 - z0) / PITCH))
    wx, wz, x = (x1 - x0) / nx, (z1 - z0) / nz, Mould(f"{name}_plates")
    for i in range(nx):
        for k in range(nz):
            a, b = x0 + wx * i, z0 + wz * k
            if (i, k) in skip:
                continue
            if (i, k) in other:
                f = Frame((a + wx / 2, y - 0.5, b + wz / 2), "+y")
                x.box(f, wx - 0.1, wz - 0.1, 0.55, m["frame"], 0.1, (True, True))
                for u in (-1, 1):
                    for v in (-1, 1):
                        x.rivet(f.p(u * (wx / 2 - 0.8), v * (wz / 2 - 0.8), 0.55), (0, 1, 0), m["frame"], 0.32, 1.7)
            else:
                parts += grating(f"{name}{i}{k}", m, a + 0.05, a + wx - 0.05, b + 0.05, b + wz - 0.05, y, mat=mat)
    if x.faces:
        parts.append(x.done())
    if beams:
        s = _size(beams)
        for k in range(nz + 1):
            z = min(max(z0 + wz * k, z0 + s * 0.5), z1 - s * 0.5)
            parts += strut(f"{name}_beam{k}", m, (x0, y - 1.06 - s * 0.36, z), (x1, y - 1.06 - s * 0.36, z), s, ("+y", "+z" if k else "-z"), ends=False)
    return parts


def hut(name, m, x0, x1, y0, y1, z0, z1, eye=None, doors="+x", back="closed", slope=2.4, over=1.2, flap=32.0, floor=True, roof=None, patch=True, mat=None):
    """The driller's hut, a list of parts: thick corrugated sheet on angle iron, floor at y0, a lean-to roof from y1 (over the front, z1) down to y1 - slope at
    the back, a long low slit at eye (default 13.4 over the floor) under a flap propped open (flap: its angle over the level, None: no flap). doors: the
    sides without a wall, to climb in ("+x", "-x", "both", ""); back: "closed", "half" (breast-high) or "open". Give y1 17 over the seat's point or more."""
    mat, parts = mat or m["sheet"], []
    x = Mould(f"{name}_frame")
    eye = min(y0 + 13.4, y1 - 2.4) if eye is None else eye
    s, th, c, w, d = 1.15, 0.36, (x0 + x1) / 2, x1 - x0, z1 - z0
    line = lambda z: y1 - slope * (z1 - z) / d                                # the roof's underside
    for px, ox in ((x0, V((-1, 0, 0))), (x1, V((1, 0, 0)))):
        for pz, oz in ((z0, V((0, 0, -1))), (z1, V((0, 0, 1)))):
            _angle(x, (px, y0, pz), (px, line(pz), pz), ox, oz, s, th, m["frame"], (0.5,))
        x.bar((px - math.copysign(0.3, px - c), line(z0) - 0.45, z0 + 0.4), (px - math.copysign(0.3, px - c), line(z1) - 0.45, z1 - 0.4), 0.45, 0.9, m["frame"], tones=[1.1, 1.1])
        x.bar((px - math.copysign(0.3, px - c), y0 + 0.48, z0 + 0.4), (px - math.copysign(0.3, px - c), y0 + 0.48, z1 - 0.4), 0.5, 0.8, m["frame"], tones=[1.0, 1.0])
        for z, k in ((z0, 1), (z1, -1)):                                     # gussets under the roof
            o = V((math.copysign(1, px - c), 0, 0))
            _gusset(x, V((px, line(z), z)) + o * 0.02, V((0, 0, k)), V((0, 1, 0)), o, s * 1.5, 1.9, 0.0, 0.3, m["frame"], 2)
    for z in (z0 + 0.3, z1 - 0.3):
        for y in (y0 + 0.4, line(z) - 0.45):
            x.bar((x0 + 0.5, y, z), (x1 - 0.5, y, z), 0.5, 0.9, m["frame"], tones=[1.05, 1.05])
    low, high = eye - 1.25, eye + 1.15
    for y, t in ((low - 0.1, 0.75), (high + 0.1, 0.75)):                      # the slit's bars
        x.bar((x0 + 0.4, y, z1 + 0.12), (x1 - 0.4, y, z1 + 0.12), t, 0.6, m["frame"], tones=[1.35, 1.35])
    parts.append(x.done())
    x = Mould(f"{name}_walls")
    f = Frame((c, 0, z1 - 0.12), "+z")
    _corrugated(x, f, w - 0.7, 0, mat, lambda u: low, lambda u: y0 + 0.2)
    _corrugated(x, f, w - 0.7, 0, mat, lambda u: y1 - 0.15, lambda u: high)
    if back != "open":
        f = Frame((c, 0, z0 + 0.12), "-z")
        _corrugated(x, f, w - 0.7, 0, mat, lambda u: line(z0) - 0.1 if back == "closed" else y0 + 9.0, lambda u: y0 + 0.2, tone=0.95)
        if back == "half":
            x.bar((x0 + 0.4, y0 + 9.0, z0 - 0.1), (x1 - 0.4, y0 + 9.0, z0 - 0.1), 0.8, 0.6, m["frame"], tones=[1.4, 1.4])
    for way, px, k in (("+x", x1 - 0.12, 1), ("-x", x0 + 0.12, -1)):
        if doors in (way, "both"):
            x.box(Frame((px, y0 + 0.1, (z0 + z1) / 2), (k, 0, 0)), d * 0.5, 0.35, 1.5, m["frame"], 0.0, tone=1.2)          # a step before the open side
            continue
        f = Frame((px, 0, (z0 + z1) / 2), way)
        _corrugated(x, f, d - 0.7, 0, mat, lambda u, f=f: line(f.p(u, 0).z) - 0.1, lambda u: y0 + 0.2, tone=1.0)
        x.bar(f.p(-d / 2 + 0.4, eye - 5.4, 0.5), f.p(d / 2 - 0.4, eye - 5.4, 0.5), 0.8, 0.3, m["frame"], tones=[1.25, 1.25])
        for u in (-0.34, 0, 0.34):
            x.rivet(f.p(u * d, eye - 5.4, 0.65), f.out, m["raw"], 0.3, 1.1)
    if flap is not None:                                                     # a plate on hinges, two rods hold it up
        a = math.radians(flap)
        o = V((0, math.sin(a), math.cos(a)))
        hinge, long = V((c, high + 0.25, z1 + 0.5)), 3.0
        g = Frame(hinge + o * long / 2, V((0, math.cos(a), -math.sin(a))), o)
        x.box(g, w - 1.8, long, 0.34, m["frame"], 0.1, (True, True), z=-0.17, tone=1.1)
        x.box(g, w - 1.8, 0.5, 0.2, m["frame"], 0.0, (False, True), z=0.17, v=long / 2 - 0.25, tone=1.15)
        for u in (-0.36, 0.36):
            x.pipe([hinge + o * (long - 0.4) + V((u * w, -0.2, 0)), V((c + u * w, low + 0.1, z1 + 0.35))], 0.2, m["frame"], 5, tones=[1.2, 1.2])
            x.turned(hinge + V((u * w - 0.8, 0.02, -0.1)), "+x", [(0, 0.32), (1.6, 0.32)], m["frame"], 6, tones=[1.2, 1.2])
    parts.append(x.done())
    x = Mould(f"{name}_roof")
    n = V((0, 1, -slope / d)).normalized()
    along = V((0, slope / d, 1)).normalized()
    f = Frame(V((c, line((z0 + z1) / 2) + 0.12, (z0 + z1) / 2)), n, along)
    long = math.hypot(d, slope) + 2 * over
    _corrugated(x, f, w + 2 * over, long, roof or mat, ragged=0.35, tone=1.0)
    for v in (-0.3, 0.32):
        x.box(f, w + 2 * over - 0.6, 0.8, 0.3, m["frame"], 0.0, (False, True), z=0.46, v=v * long, tone=1.1)
        for u in (-0.4, -0.05, 0.36):
            x.rivet(f.p(u * w, v * long, 0.76), n, m["raw"], 0.32, 1.2)
    if patch:                                                                # a sheet from another hut over a leak
        g = Frame(f.p(-w * 0.2, long * 0.02, 0.5), n, along + V((0.12, 0, 0)))
        x.box(g, w * 0.36, long * 0.44, 0.16, m["other"], 0.0, (False, True), tone=0.8)
        for u, v in ((-0.15, -0.18), (0.15, -0.18), (0.15, 0.18), (-0.15, 0.18)):
            x.rivet(g.p(u * w, v * long, 0.16), n, m["raw"], 0.3, 1.1)
    parts.append(x.done())
    if floor:
        parts += grating(f"{name}_floor", m, x0 + 0.3, x1 - 0.3, z0 + 0.3, z1 - 0.3, y0 + 0.3, frame=False)
    return parts


def ladder(name, m, a, b, width=4.6, hoops=0, out=None, step=2.7):
    """A ladder from a (its foot) to b: two flat stringers, round rungs. hoops: how many hoops round the climber's back, with two straps along them. out: the way
    the climber's back looks (default +z)."""
    a, b, x = V(a), V(b), Mould(name)
    d, long = (b - a).normalized(), (b - a).length
    o = _dir(out or "+z")
    o = (o - d * o.dot(d)).normalized()
    u = d.cross(o)
    for k in (-1, 1):
        x.loft([[p + u * k * (width / 2 + q * 0.16) + o * r * 0.42 for q, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for p in (a, b)], m["frame"], points=[0.8, 1.0, 1.5, 1.4])
    n = max(1, round(long / step))
    for i in range(n):
        x.turned(a + d * long * (i + 0.5) / n - u * width / 2, u, [(0, 0.24), (width, 0.24)], m["frame"], 5, (False, False), tones=[1.35, 1.35])
    if hoops:
        spots = [long * (0.32 + 0.66 * i / max(1, hoops - 1)) for i in range(hoops)]
        arc = lambda t, q, e: a + d * (t + e) + u * math.cos(q) * width * (0.5 + 0.14 * math.sin(q)) * 1.02 + o * math.sin(q) * 4.6
        turns = [math.pi * i / 6 for i in range(7)]
        for t in spots:
            x.loft([[arc(t, q, -0.3), arc(t, q, 0.3), arc(t, q, 0.3) * 1.0 + (u * math.cos(q) + o * math.sin(q)) * 0.2, arc(t, q, -0.3) + (u * math.cos(q) + o * math.sin(q)) * 0.2] for q in turns], m["frame"], side=[0.8, 1.2, 1.3, 0.8])
        for q in (math.pi / 3, 2 * math.pi / 3):
            c = u * math.cos(q) + o * math.sin(q)
            x.bar(arc(spots[0], q, -0.3) - c * 0.12, arc(spots[-1], q, 0.3) - c * 0.12, 0.6, 0.2, m["frame"], c, tones=[1.2, 1.2])
    return [x.done()]


def rail(name, m, points, height=7.0, spacing=8.0, mid=True):
    """A handrail of pipe along game points (their feet): stout posts in sockets, a rail as thick as a wrist, a second one half-way."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            x.turned(a.lerp(b, i / n), up, [(0, 0.62), (0.9, 0.62), (0.95, 0.36), (height, 0.36)], m["frame"], 6, tones=[0.8, 1.3, 0.95, 1.2])
        for t in ((0.52, 1.0) if mid else (1.0,)):
            x.pipe([a + up * height * t, a.lerp(b, 0.5) + up * (height * t - RNG.uniform(0, 0.3)), b + up * height * t], 0.4 if t == 1.0 else 0.3, m["frame"], 6, 1.0, 1, (True, True), tones=[1.25, 1.25])
    return [x.done()]
