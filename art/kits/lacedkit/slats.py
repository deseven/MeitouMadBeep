"""The slat, its rows laced with crossed ties, and the strap."""
import contextlib
import math

from common.formkit import V
from kits.lacedkit.base import LAP, THICK, UP, WIDE, _laid, _rng, _worn, Shape
from kits.lacedkit.lacquer import _mat

_laying = {}


@contextlib.contextmanager
def laying(**how):
    """Rows laid while this is on, whoever lays them: missing, the share of their slats that is gone; lift(point), how much further out the crossed ties
    at a point lie."""
    was = dict(_laying)
    _laying.update(how)
    try:
        yield
    finally:
        _laying.clear()
        _laying.update(was)


def _slat(s, m, at, right, up, w, h, mat, thick=THICK, far=False, bend=0.14, share=0.12, dent=1.0, hidden=False, lapped=False, whole=False):
    """One slat, the middle of its back at `at` (the shape's axes): its ends rounded with four straight cuts each (far: three), both a little bent
    out, its sides slanting to a worn rim, its face beaten, brown at its foot and round its ties. hidden: its head lies under another row, lapped: its left
    side under the next slat; whole: with all of its back."""
    j = lambda d: _rng.uniform(-d, d)  # noqa: E731
    out, x, y = right.cross(up), w / 2, h / 2
    s.new(_rng.uniform(0.80, 1.08))
    end = [(-1, 0.34), (-0.42, 0.0), (0.42, 0.0), (1, 0.34)] if far else [(-1, 0.44), (-0.68, 0.12), (0.0, 0.0), (0.68, 0.12), (1, 0.44)]
    pts = []
    for e in (-1, 1):
        pts += [(-e * x * u * (1 if abs(u) == 1 else _rng.uniform(0.86, 1.14)) + (j(0.12) if u == 0 else 0), e * (y - d * w * _rng.uniform(0.75, 1.3)) + j(0.05)) for u, d in end]
        if not far:         # halfway up its side
            pts.append((-e * x * _rng.uniform(0.97, 1.0), j(0.05 * h)))
    n, half, low, top = len(pts), len(pts) // 2, [], []
    for u, v in pts:
        o, k = (-0.1 if hidden and v > 0 else bend) * (abs(v) / y) ** 3 + (0 if far else j(0.05)), 0.17 + (0 if far else j(0.05))
        low.append(at + right * u + up * v + out * (o - 0.04))
        top.append(at + right * (u - math.copysign(min(k, abs(u)), u)) + up * (v - math.copysign(min(k, abs(v)), v)) + out * (o + thick))
    a, b = s.add(low, 0.72, 0.5), s.add(top, 0.96)
    for i, k, (u, v) in zip(a, b, pts):
        s.uv[i], s.uv[k] = (u * (1 + 0.6 / x), v * (1 + 0.6 / y)), (u, v)
    for i, (u, v) in zip(b, pts):
        s.rust[i] = _rng.uniform(0.0, 0.15) if abs(v) < 0.2 * h else _rng.uniform(0.3, 0.85) if v < 0 else _rng.uniform(0.0, 0.25)
    worn = _worn(n, max(share, 0.13 * mat.get("chips", 0)))
    for k in range(n):
        if lapped and (k >= n - 1 if far else k >= n - 2 or k == n - 1):
            continue
        s.face((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]), m["edge"] if worn[k] else mat, _rng.uniform(0.72, 0.95) if worn[k] else 1.14)
    for q in (a,) if whole else (a[:half if far else half - 1], a[half:n if far else n - 1])[:1 if hidden else 2]:         # past the board its back shows
        s.face(q[::-1], mat, 0.75)
    if far:
        s.cap(b, mat)
        return
    c, d = s.add([at + right * j(0.2 * w) + up * (e * h * _rng.uniform(0.16, 0.3)) + out * (thick + dent * _rng.choice((-0.15, -0.09, -0.04, 0.05, 0.1))) for e in (-1, 1)])
    s.rust[c], s.rust[d], s.dirt[c] = _rng.uniform(0.05, 0.4), _rng.uniform(0.0, 0.15), 0.97
    for i, e in ((c, -0.23), (d, 0.23)):
        s.uv[i] = (0.0, e * h)
    r, q = b[5], b[11]           # the middles of the right and the left side
    for tri in ((b[0], b[1], c), (b[1], b[2], c), (b[2], b[3], c), (b[3], b[4], c), (b[4], r, c), (r, d, c), (r, b[6], d), (b[6], b[7], d), (b[7], b[8], d), (b[8], b[9], d), (b[9], b[10], d),
                (b[10], q, d), (q, c, d), (q, b[0], c)):
        s.face(tri, mat)
    for _ in range(mat.get("chips", 0)):           # lacquer gone from the rim down to the steel
        k = _rng.choice((0, 1, 2, 3, 0, 1, 2, 3, 6, 7, 8, 9))
        p0, p1, mid = s.v[b[k]], s.v[b[k + 1]], s.v[c if k < 5 else d]
        i, e, lift = _rng.uniform(0, 0.35), _rng.uniform(0.6, 1.0), out * 0.05
        p0, p1 = p0.lerp(p1, i), p0.lerp(p1, e)
        f = s.add([p0 + lift, p1 + lift, p1.lerp(mid, _rng.uniform(0.05, 0.2)) + lift, p0.lerp(p1, 0.45).lerp(mid, _rng.uniform(0.15, 0.4)) + lift, p0.lerp(mid, _rng.uniform(0.02, 0.15)) + lift], 0.9, _rng.uniform(0.1, 0.6))
        s.face(f, m["edge"], _rng.uniform(0.55, 0.8))


def _tie(s, at, along, up, out, mat, length=1.7, wide=0.3, high=0.2):
    """One end-to-end leather tie over a joint: a strip bent over it, its ends drawn down onto the slats."""
    side = out.cross(along).normalized() * (wide / 2)
    a, c, b = at - along * (length / 2) - out * 0.03, at + out * high, at + along * (length / 2) - out * 0.03
    j = along * _rng.uniform(-0.14, 0.14) * length
    i = s.add([a - side * 0.85 - j, c - side, b - side * 0.7 + j, a + side * 0.7 + j, c + side, b + side * 0.85 - j])
    for f in ((0, 1, 4, 3), (1, 2, 5, 4), (0, 2, 1), (3, 4, 5)):
        s.face([i[k] for k in f], mat)


def _cross(s, at, along, up, out, mat, size=1.0):
    """Two ties crossed over a joint."""
    if "lift" in _laying:
        at = at + out * _laying["lift"](at)
    s.new(_rng.uniform(0.8, 1.1))
    for k in (-1, 1):
        a = math.radians(k * _rng.uniform(11, 27) + _rng.uniform(-3, 3))
        d = along * math.cos(a) + up * math.sin(a)
        _tie(s, at + up * _rng.uniform(-0.08, 0.08), d, up, out, mat, size * _rng.uniform(1.25, 2.0), size * _rng.uniform(0.27, 0.40), 0.10 if k < 0 else 0.18)


def _along(path, t):
    """The point t units along a line of points."""
    for a, b in zip(path, path[1:]):
        d = (b - a).length
        if t <= d or b is path[-1]:
            return a + (b - a) * (t / max(d, 1e-9))
        t -= d


def _length(path):
    return sum((b - a).length for a, b in zip(path, path[1:]))


def _shifted(path, up, d):
    """A line of points moved outward (to the right of who walks it with up over the head) by d."""
    if abs(d) < 1e-6:
        return list(path)
    out = []
    closed = (path[0] - path[-1]).length < 1e-6
    for i, p in enumerate(path):
        before = path[i - 1] if i else path[-2] if closed else None
        after = path[i + 1] if i + 1 < len(path) else path[1] if closed else None
        ns = [(b - a).cross(up).normalized() for a, b in ((before, p), (p, after)) if a is not None and b is not None]
        n = ns[0] if len(ns) == 1 else (ns[0] + ns[1]) / max(0.35, 1 + ns[0].dot(ns[1]))
        out.append(p + n * d)
    return out


def _rows(s, m, path, height, mat, rows=None, up=UP, flare=0.0, ties=True, far=False, wide=WIDE, board=True, base=0.3, mats=None, missing=0.015, lift=0.35, roll=5.0, swap=0.035, margin=0.7,
          dent=1.0, share=0.12, lines=(0.26, 0.74), phase=0):
    """Rows of slats on a line of points along their feet (the shape's axes; outside is to the right of who walks it), the upper lapping over the
    lower, height high in all; flare: how far the foot stands out; base: how far their backs stand off the line; mats {row: material}, 0 the top;
    ties: laced at every joint (True), at every second or third (2, 3, the count starting at phase) or not at all."""
    path, missing = [V(p) for p in path], _laying.get("missing", missing)
    rows = rows or max(1, round((height - 0.5) / 6.3))
    h = (height + LAP * (rows - 1)) / rows
    wide = min(wide, 0.55 * h)
    n = max(1, round(_length(path) / (wide * (1.25 if far else 1))))
    lean = lambda v: base + flare * (1 - v / height) ** 1.4 if flare else base  # noqa: E731
    closed = (path[0] - path[-1]).length < 1e-6
    if board:
        s.new()
        edges = []
        for v, w in ((margin, 0.0), (margin, 0.26), (height - margin, 0.26), (height - margin, 0.0)):
            edges.append(s.add([p + up * v for p in _shifted(path, up, lean(v) - base + w)], 0.8))
        for a, b in zip(edges, edges[1:] + edges[:1]):
            s.loft(a, b, m["board"], closed=False)
        if not closed:
            s.face([q[0] for q in edges], m["board"])
            s.face([q[-1] for q in edges][::-1], m["board"])
    for r in range(rows - 1, -1, -1):
        top = height - r * (h - LAP)
        low, colour = top - h, _mat(m, (mats or {}).get(r, mat))
        tuck = lift if rows > 1 else 0.6 * lift
        inner, outer = _shifted(path, up, lean(top)), _shifted(path, up, lean(max(0.0, low)) + tuck)
        put = []
        for i in range(n):
            ends = [[_along(q, _length(q) * (i + e) / n) + up * v for e in (0, 1)] for q, v in ((outer, low), (inner, top))]
            a, b = (ends[0][0] + ends[0][1]) / 2, (ends[1][0] + ends[1][1]) / 2
            u, x = (b - a).normalized(), ((ends[0][1] - ends[0][0]) + (ends[1][1] - ends[1][0]))
            pitch = x.length / 2
            x = (x - u * x.dot(u)).normalized()
            turn = math.radians(roll * _rng.uniform(0.6, 1.4))
            z = x.cross(u)
            x = x * math.cos(turn) + z * math.sin(turn)
            tilt = math.radians(_rng.uniform(-1.1, 1.1))
            u, x = u * math.cos(tilt) + x * math.sin(tilt), x * math.cos(tilt) - u * math.sin(tilt)
            hh = h * _rng.uniform(0.965, 1.03)
            c = (a + b) / 2 + u * _rng.uniform(-0.08, 0.08)
            gone = not far and rows * n > 5 and 0 < i < n - 1 and _rng.random() < missing
            if not gone:
                _slat(s, m, c, x, u, pitch * 1.05, hh, m["other"] if mat == "paint" and _rng.random() < swap else colour, far=far, dent=dent, share=share, hidden=r > 0, lapped=i > 0 and roll > 0, whole=not closed and i in (0, n - 1))
                f = s.frame
                turned = [f.right * q.x + f.up * q.y + f.out * q.z for q in (x, u)]
                _laid.append((V(f.p(*c)), *turned, pitch, hh, hh / 2 - (LAP if r else 0)))
            put.append((c, x, u, pitch, gone))
        if ties and not far:
            seen = h if r == 0 else h - LAP
            for i in range(n if closed else n - 1):
                (c, x, u, p, g), (c2, x2, _, p2, g2) = put[i], put[(i + 1) % n]
                if g or g2 or (i + phase) % int(ties):
                    continue
                for v in lines:
                    at = (c + x * (p / 2) + c2 - x2 * (p2 / 2)) / 2 + u * (seen * v - h / 2 + _rng.uniform(-0.1, 0.1))
                    d = (c2 - c).normalized()
                    o = d.cross(u).normalized()
                    _cross(s, at + o * (THICK + 0.05), d, u, o, m["tie"], pitch / 1.9)
    return s


# --- the strap ------------------------------------------------------------------------------------------------------------------------------

def _band(s, m, pts, outs, side, width=1.6, thick=0.22, mat=None, stitch=True, closed=False, deep=0.3):
    """A leather band along points of a surface (outs: the way it faces at each), width along side (one direction)."""
    s.new(_rng.uniform(0.88, 1.08))
    mat, side = mat or m["strap"], side.normalized()
    pts = [V(p) for p in pts]
    if closed:
        pts, outs = pts + pts[:1], list(outs) + list(outs[:1])
    run, t = [0.0], 0.0
    for a, b in zip(pts, pts[1:]):
        t += (b - a).length
        run.append(t)
    lines = []
    for e, h, dirt in ((-0.5, -deep, 0.6), (-0.46, thick * 0.75, 0.85), (-0.33, thick, 1.0), (0.33, thick, 1.0), (0.46, thick * 0.75, 0.85), (0.5, -deep, 0.6)):
        wave = [_rng.uniform(-0.05, 0.05) for _ in pts]
        i = s.add([p + side * (e * width + q) + o * h for p, o, q in zip(pts, outs, wave)], dirt)
        for k, u in zip(i, run):
            s.uv[k] = (u, e * width)
        lines.append(i)
    flip = (pts[1] - pts[0]).cross(side).dot(outs[0]) < 0
    for a, b in zip(lines, lines[1:]):
        s.loft(*((b, a) if flip else (a, b)), mat, closed=False)
    if stitch:
        for e in (-0.4, 0.4):
            for (a, oa), (b, ob) in zip(zip(pts, outs), zip(pts[1:], outs[1:])):
                d, k = b - a, max(1, round((b - a).length / 0.95))
                for i in range(k):
                    p, q, o = a + d * ((i + 0.25) / k), a + d * ((i + 0.72) / k), (oa + ob).normalized() * (thick + 0.02)
                    f = s.add([p + side * (e * width - 0.035) + o, q + side * (e * width - 0.035) + o, q + side * (e * width + 0.035) + o, p + side * (e * width + 0.035) + o])
                    s.face(f[::-1] if flip else f, m["cord"], 0.5)


def strap(name, m, points, out, width=1.6, side=None, rivets="end", mat=None, stitch=True, closed=False):
    """The strap: a broad stitched leather band along game points on a body, two big rivets where it ends (rivets "end", "both" or None). out: the
    way it faces, one direction or one a point; side: the direction of its width (default: square to both)."""
    s = Shape(name)
    pts = [V(p) for p in points]
    outs = [V(out).normalized()] * len(pts) if isinstance(out[0], (int, float)) else [V(o).normalized() for o in out]
    side = V(side) if side is not None else outs[0].cross(pts[1] - pts[0])
    _band(s, m, pts, outs, side, width, mat=_mat(m, mat) if mat else None, stitch=stitch, closed=closed)
    for a, b, o in ([(pts[0], pts[1], outs[0])] if rivets else []) + ([(pts[-1], pts[-2], outs[-1])] if rivets == "both" else []):
        for e in (-0.24, 0.24):
            s.stud(a + (b - a).normalized() * 0.7 + side.normalized() * (e * width) + o * 0.2, o, m["iron"], 0.17 * width)
    return [s.build()]
