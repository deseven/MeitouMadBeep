"""Lames, plates and panels, and the walls, skirts and decks they run on in."""
import math

from mathutils import Vector

from common.formkit import V
from kits.lacedkit.bars import beam, grip, node
from kits.lacedkit.base import LAP, PITCH, SIZES, THICK, UP, WIDE, _laid, _rng, Frame, Shape
from kits.lacedkit.lacquer import _mat
from kits.lacedkit.slats import _band, _cross, _rows, _shifted, _slat, strap


def _facing(lines, closed=False):
    """The outward direction at each point of a shell of lines: away from the middle of its line."""
    out = []
    for i, line in enumerate(lines):
        a, b, n = lines[max(0, i - 1)], lines[min(len(lines) - 1, i + 1)], len(line)
        mid, row = sum(line, Vector()) / n, []
        for k, p in enumerate(line):
            p0, p1 = (line[(k - 1) % (n - 1)], line[(k + 1) % (n - 1)]) if closed else (line[max(0, k - 1)], line[min(n - 1, k + 1)])
            q = (p1 - p0).cross(b[k] - a[k])
            q = q.normalized() if q.length > 1e-9 else (p - mid).normalized()
            row.append(q if q.dot(p - mid) >= 0 else -q)
        out.append(row)
    return out


def _lames(s, m, lines, mat, way=1, thick=0.45, lift=0.4, over=0.55, far=False, outs=None, closed=False, mats=None, crown=0.05, lining=None):
    """Broad bands between successive lines of points (all of one count), lapping like a lobster's tail: way 1: each free edge looks to the last
    line, -1: to the first. outs: the shell's outward directions [line][point]; closed: the lines are rings, their last point their first again;
    mats {band: material}; lining: a material for the shell's inner side (open below or behind)."""
    lines = [[V(p) for p in line] for line in lines]
    outs = outs or _facing(lines, closed)
    for i in range(len(lines) - 1):
        a, b, na, nb = lines[i], lines[i + 1], outs[i], outs[i + 1]
        flip = (a[1] - a[0]).cross(b[0] - a[0]).dot(na[0] + na[1]) < 0
        if way < 0:
            a, b, na, nb, flip = b, a, nb, na, not flip
        colour = _mat(m, (mats or {}).get(i, mat))
        s.new(_rng.uniform(0.84, 1.06))
        rows, run, wave = [[] for _ in range(6)], 0.0, 0.0
        for k, (p, q, o, e) in enumerate(zip(a, b, na, nb)):
            d = q - p
            length = max(1e-6, d.length)
            d, run = d / length, run + ((p - a[k - 1]).length if k else 0)
            if closed and k == len(a) - 1:
                for row in rows:
                    row.append((*row[0][:3], (run, row[0][3][1])))
                continue
            wave = 0.6 * wave + _rng.uniform(-0.06, 0.06)
            hop, out = over + wave, 0.0 if far else _rng.uniform(-0.05, 0.05)
            mid = (o + e).normalized() if (o + e).length > 1e-6 else o
            for row, (pt, dirt, rust, v) in zip(rows, (
                    (p + o * 0.02, 0.7, 0.4, 0), (p.lerp(q, 0.5) + mid * (0.5 * (lift + thick) + crown + out), 1.0, _rng.uniform(0, 0.25), 0.5 * length),
                    (q + d * (hop - 0.15 - _rng.uniform(0, 0.08)) + e * (lift + thick + out), 1.0, _rng.uniform(0.05, 0.6), length + hop - 0.18), (q + d * hop + e * (lift + thick - 0.15 + out), 1.0, 0.1, length + hop),
                    (q + d * hop - e * 0.04, 0.55, 0.5, length + hop + 0.6), (q - e * 0.04, 0.5, 0.5, length + 2 * hop))):
                row.append((pt, dirt, rust, (run, v)))
        free = i == (len(lines) - 2 if way > 0 else 0)         # the last one, open below
        rows = ([rows[0], rows[2], rows[4]] if far else rows[:5]) + rows[5:] * free
        idx = []
        for row in rows:
            ring = []
            for pt, dirt, rust, uv in row:
                ring += s.add([pt], dirt, rust)
                s.uv[ring[-1]] = uv
            idx.append(ring)
        n = len(a) - 1
        bevel = [_rng.uniform(1.05, 1.5) for _ in range(n)]
        for r, (p, q) in enumerate(zip(idx, idx[1:])):
            last, rim = r >= (1 if far else 3), r == 2 and not far
            s.loft(*((q, p) if flip else (p, q)), colour, bevel if rim else 0.8 if last else 1.0, closed=False)
        if not closed:
            e0, e1 = [r[0] for r in idx], [r[-1] for r in idx]
            s.face(e0[::-1] if flip else e0, colour, 0.8)
            s.face(e1 if flip else e1[::-1], colour, 0.8)
    if lining:
        s.new()
        idx = [s.add([p - o * 0.04 for p, o in zip(line, row)], 0.7) for line, row in zip(lines, outs)]
        flip = (lines[0][1] - lines[0][0]).cross(lines[1][0] - lines[0][0]).dot(outs[0][0] + outs[0][1]) < 0
        for p, q in zip(idx, idx[1:]):
            s.loft(*((p, q) if flip else (q, p)), _mat(m, lining), 0.8, closed=False)


def _arch(z, x0, x1, y, rise, n=8, flat=0.72):
    """A low arch over x at z, from its foot at x1 over its crown y + rise to its foot at x0."""
    out = []
    for k in range(n + 1):
        a = math.pi * k / n
        c, q = math.cos(a), max(0.0, math.sin(a))
        out.append(V(((x0 + x1) / 2 + (x1 - x0) / 2 * math.copysign(abs(c) ** flat, c), y + rise * q ** flat, z)))
    return out


def lames(name, m, lines, mat="lame", way=1, middle=None, far=False, lining="board", closed=False, mats=None, thick=0.45, lift=0.4, over=0.55):
    """A shell of lames over lines of game points (all of one count, from one end of the body to the other): each band between two lines laps over the
    next one. way 1: the free edges look to the last line, -1: to the first; middle: the index of a line from which they look both ways (lay a strap
    over it). For a prow, a back, a shoulder."""
    s = Shape(name)
    kw = dict(far=far, lining=lining, closed=closed, thick=thick, lift=lift, over=over, mats=mats)
    lines = [[V(p) for p in line] for line in lines]
    if middle is None:
        _lames(s, m, lines, mat, way, **kw)
    else:
        outs = _facing(lines, closed)
        _lames(s, m, lines[middle:], mat, 1, outs=outs[middle:], **kw)
        _lames(s, m, lines[:middle + 1], mat, -1, outs=outs[:middle + 1], **kw)
    return [s.build()]


def _over(name, m, line, outs, side, lift=0.75, width=1.7, rivets=True):
    """A strap laid over a line of a shell."""
    s = Shape(name)
    pts = [p + o * lift for p, o in zip(line, outs)]
    _band(s, m, pts, outs, V(side), width, deep=lift + 0.05)
    for i, j in ((0, 1), (-1, -2)) if rivets else ():
        for e in (-0.24, 0.24):
            s.stud(pts[i] + (pts[j] - pts[i]).normalized() * 0.55 + V(side) * (e * width) + outs[i] * 0.2, outs[i], m["iron"], 0.16 * width)
    return [s.build()]


# --- plates and panels ----------------------------------------------------------------------------------------------------------------------

def plate(name, m, frame, w, h, thick=0.6, mat="paint", rivets=True, **_):
    """A single broad plate with uneven rounded corners, two rivets at each end: a patch, a lid, a sign."""
    s, mat = Shape(name, frame), _mat(m, mat)
    s.new(_rng.uniform(0.86, 1.06))
    c = min(1.6, 0.3 * min(w, h))
    j = lambda d: _rng.uniform(-d, d)  # noqa: E731
    pts = []
    for x, y, turn in ((1, -1, 0), (1, 1, 1), (-1, 1, 0), (-1, -1, 1)):
        q = [(x * (w / 2 - c), y * h / 2), (x * (w / 2 - 0.3 * c), y * (h / 2 - 0.3 * c)), (x * w / 2, y * (h / 2 - c))]
        pts += [(a + j(0.1), b + j(0.1)) for a, b in (q[::-1] if turn else q)]
    a = s.add([(u, v, 0) for u, v in pts], 0.75, 0.4)
    b = s.add([(u, v, thick - 0.15 + j(0.05)) for u, v in pts], 0.9, 0.5)
    d = s.add([(u - math.copysign(0.2, u), v - math.copysign(0.2, v), thick) for u, v in pts])
    for i in d:
        s.rust[i] = _rng.uniform(0, 0.5)
    s.cap(a, mat, 0.8, back=True)
    s.loft(a, b, mat, 0.88)
    s.loft(b, d, mat, [_rng.uniform(1.0, 1.25) for _ in range(12)])
    mid = s.add([(j(0.15 * w), j(0.15 * h), thick + _rng.choice((-0.12, 0.1)))])[0]
    for i in range(12):
        s.face((d[i], d[(i + 1) % 12], mid), mat)
    if rivets:
        for x in (-1, 1):
            for y in (-1, 1):
                s.stud(V((x * (w / 2 - 0.9), y * 0.22 * h, thick)) if w >= h else V((x * 0.22 * w, y * (h / 2 - 0.9), thick)), Vector((0, 0, 1)), m["iron"], 0.26)
    return [s.build()]


def panel(name, m, frame, w=PITCH, h=PITCH, kind="plain", mat="paint", far=False, rows=None, ties=True, joint=False, mats=None, belt=None, phase=0, **_):
    """The standard panel: rows of slats laced over a dark leather board on two battens, the lowest hanging free. kind: plain; vent (thick slanted
    lames over a dark opening); slit (a viewing slit right through, under a visor); hatch (a door leaf with two strap hinges and a bound lever);
    grating (forged bars, open behind). far: fewer cuts, no ties and rivets, for the big ships; rows: how many (one to 8.5 high, two to 14);
    ties: True laces every joint, 2 or 3 every second or third (phase: where the count starts), False none; joint: over its right edge too (wall's); mats {row: material}, 0 the top; belt: a strap over the row, at that share of the height."""
    s = Shape(name, frame)
    x, y = w / 2, h / 2
    foot = lambda v, e=0.0: [(-x + e, v, 0), (x - e, v, 0)]  # noqa: E731
    parts = []
    if kind in ("plain", "hatch"):
        door = 0.55 if kind == "hatch" else 0.0
        _rows(s, m, foot(-y + door, door), h - 2 * door, mat, rows, far=far, ties=ties if kind == "plain" else False, mats=mats, base=0.3 + 0.3 * bool(door), lift=0.35 if not door or h > 8.5 else 0.1, phase=phase)
        if joint and ties and not far and kind == "plain" and (round(w / WIDE) - 1 + phase) % int(ties) == 0:
            r = rows or max(1, round((h - 0.5) / 6.3))
            hs = (h + LAP * (r - 1)) / r
            for i in range(r):
                top = y - i * (hs - LAP)
                for v in (0.26, 0.74):
                    seen = hs if i == 0 else hs - LAP
                    _cross(s, V((x, top - hs + seen * v + _rng.uniform(-0.1, 0.1), 0.3 + THICK + 0.22)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)), m["tie"])
        if door:
            k = 0.45
            for a, b, o, u in (((-x + k, -y - 0.3), (-x + k, y + 0.3), 1, 0), ((x - k, -y - 0.3), (x - k, y + 0.3), 1, 0), ((-x, y - k), (x, y - k), 0, 1), ((-x, -y + k), (x, -y + k), 0, 1)):
                s.new(_rng.uniform(0.9, 1.1))
                s.bar(V((*a, 0.45)), V((*b, 0.45)), Vector((k * o, k * u, 0)), Vector((0, 0, 0.45)), m["frame"])
            for v in (-0.27 * h, 0.27 * h):        # the strap hinges
                e = min(0.62 * w, 5.0)
                _band(s, m, [(-x - 0.1, v, 1.0), (-x + 0.9, v, 1.5), (-x + e, v, 1.5)], [Vector((0, 0, 1))] * 3, Vector((0, 1, 0)), 1.25, stitch=not far)
                for u in (e - 0.55, 0.45):
                    s.stud(V((-x + u, v, 1.62 if u > 1 else 1.4)), Vector((0, 0, 1)), m["iron"], 0.3)
            u = x - 1.7
            s.stud(V((u, 0.2, 1.2)), Vector((0, 0, 1)), m["iron"], 0.6, 0.55)
            s.bar(V((u, 0.8, 1.85)), V((u - 0.15, -2.4, 1.9)), Vector((0.24, 0, 0)), Vector((0, 0, 0.17)), m["iron"])
            parts += grip(f"{name}g", m, frame.p(u - 0.05, -0.5, 1.88), frame.p(u - 0.15, -2.2, 1.9), 0.4, 3)
    elif kind == "vent":
        s.new()
        s.bar(V((0, -y + 0.3, 0.12)), V((0, y - 0.3, 0.12)), Vector((x - 0.2, 0, 0)), Vector((0, 0, 0.12)), m["hole"])
        n = max(2, round(h / 1.75))
        t = math.radians(38)
        u, r = Vector((0, math.cos(t), -math.sin(t))), Vector((1, 0, 0))
        for k in range(n):
            v = -y + (k + 0.5) * h / n
            _slat(s, m, V((0, v, 0.75)), -u, r, 2.05 * h / n / 1.75, w - 0.5, _mat(m, mat), thick=0.4, far=far, bend=0.0, dent=0.6)
        for e in (-1, 1):
            s.new(_rng.uniform(0.9, 1.1))
            s.bar(V((e * (x - 0.42), -y - 0.1, 0.8)), V((e * (x - 0.42), y + 0.1, 0.8)), Vector((0.42, 0, 0)), Vector((0, 0, 0.8)), m["frame"])
            if not far:
                for v in (-0.36 * h, 0.36 * h):
                    s.stud(V((e * (x - 0.42), v, 1.6)), Vector((0, 0, 1)), m["iron"], 0.28)
    elif kind == "slit":
        gap = min(1.7, 0.26 * h)
        at = (0.16 if h > 6 else 0.1) * h           # the slit's middle
        low, top = at - gap / 2 + y, y - at - gap / 2
        _rows(s, m, foot(-y), low, mat, rows, far=far, ties=ties if low > 3 else False, mats=mats, phase=phase)
        n = 1 if top < 1.6 or far else 2          # the visor over it
        level = [(y - 0.05, 0.25), *([(y - 0.05 - 0.5 * top, 0.8)] if n > 1 else []), (at + gap / 2 - 0.1, 1.75)]
        shell = [[V((-x - 0.05 + i * (w + 0.1) / 4, v, o + 0.3 * math.sin(math.pi * i / 4) * o)) for i in range(5)] for v, o in level]
        q = Vector((0, 0.75, 0.66)).normalized()
        _lames(s, m, shell, mat, 1, thick=0.42, lift=0.12, over=0.15, far=far, outs=[[q] * 5] * len(shell), lining="board")
        for e in (-1, 1):
            s.new()
            s.bar(V((e * (x - 0.4), -y + 0.5, 0.35)), V((e * (x - 0.4), y - 0.5, 0.35)), Vector((0.4, 0, 0)), Vector((0, 0, 0.35)), m["frame"])
    elif kind == "grating":
        n = max(2, round(w / 1.9))
        for k in range(n):
            u = -x + (k + 0.5) * w / n
            s.new(_rng.uniform(0.9, 1.1))
            s.bar(V((u, -y + 0.5, 0.55)), V((u + _rng.uniform(-0.06, 0.06), y - 0.5, 0.55)), Vector((0.36, 0, 0)), Vector((0, 0, 0.27)), m["raw"])
        for v in (-y + 0.75, y - 0.75):
            s.new(_rng.uniform(0.9, 1.1))
            s.bar(V((-x, v, 0.5)), V((x, v, 0.5)), Vector((0, 0.55, 0)), Vector((0, 0, 0.5)), m["frame"])
            for k in range(0 if far else n):
                s.stud(V((-x + (k + 0.5) * w / n, v, 1.0)), Vector((0, 0, 1)), m["iron"], 0.27)
    if belt is not None:
        _band(s, m, [(-x - 0.05, h * belt - y, 1.32), (0, h * belt - y, 1.36), (x + 0.05, h * belt - y, 1.32)], [Vector((0, 0, 1))] * 3, Vector((0, 1, 0)), stitch=not far)
        for v in (-0.38, 0.38):
            s.stud(V((-x + 0.7, h * belt - y + v, 1.54)), Vector((0, 0, 1)), m["iron"], 0.27)
    return [s.build()] + parts


def _clip(poly, axis, limit, keep):
    """A convex outline cut at limit along an axis, the side keep (1 above, -1 below) left."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = keep * (a[axis] - limit), keep * (b[axis] - limit)
        if da >= 0:
            out.append(a)
        if (da < 0) != (db < 0):
            t = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def mark(name, m, frame, kind="bars", w=4.0, h=3.0, mat="mark", **_):
    """A worn painted mark: the strokes of a broad brush over the slats that lie within 3 units of the frame and face its way (make them first), each
    slat with its own piece. kind: bars (two slanted strokes), stripe (one level), double (two level ones), corner (one down, one across)."""
    s, mat = Shape(name, frame), _mat(m, mat)
    strokes = {"bars": [((-0.34, -0.5), (-0.06, 0.5), 0.36), ((0.1, -0.5), (0.38, 0.42), 0.36)], "stripe": [((-0.5, 0), (0.5, 0.02), 0.6)],
               "double": [((-0.5, 0.26), (0.5, 0.29), 0.3), ((-0.44, -0.28), (0.36, -0.24), 0.3)], "corner": [((-0.3, 0.5), (-0.27, -0.5), 0.26), ((-0.44, 0.2), (0.5, 0.26), 0.2)]}[kind]
    for a, b, wide in strokes:
        p, q = Vector((a[0] * w, a[1] * h)), Vector((b[0] * w, b[1] * h))
        d = (q - p).normalized()
        n, wide = Vector((-d.y, d.x)), wide * min(w, h)
        polys = []
        for k in range(4):          # the brush leaves four tracks, each ragged and dry in places
            t, c = _rng.uniform(0, 0.12), (k - 1.5) * 0.25 * wide
            half = _rng.uniform(0.06, 0.13) * wide
            while t < 0.97:
                e, half2 = min(1.0, t + _rng.uniform(0.12, 0.3)), _rng.uniform(0.04, 0.15) * wide
                if _rng.random() > 0.12 + 0.35 * t * (k != 1):
                    g0, g1, bend = p.lerp(q, t) + n * c, p.lerp(q, e) + n * c, n * _rng.uniform(-0.04, 0.04) * wide
                    polys.append([tuple(g0 - n * half), tuple(g1 + bend - n * half2), tuple(g1 + bend + n * half2), tuple(g0 + n * half)])
                t, half = e, half2
        for poly in polys:
            if (poly[1][0] - poly[0][0]) * (poly[2][1] - poly[1][1]) - (poly[1][1] - poly[0][1]) * (poly[2][0] - poly[1][0]) < 0:
                poly.reverse()
            for at, right, up, wide_, tall, seen in _laid:
                out = right.cross(up)
                o = at - frame.at
                if out.dot(frame.out) < 0.75 or not -1 < o.dot(frame.out) < 3 or abs(o.dot(frame.right)) > w or abs(o.dot(frame.up)) > h + tall:
                    continue
                u, v = o.dot(frame.right), o.dot(frame.up)
                r = poly
                for axis, limit, keep in ((0, u - wide_ / 2 + 0.2, 1), (0, u + wide_ / 2 - 0.2, -1), (1, v - tall / 2 + 0.35, 1), (1, v + seen - 0.35, -1)):
                    r = _clip(r, axis, limit, keep)
                    if len(r) < 3:
                        break
                if len(r) < 3:
                    continue
                pts = []
                for x, y in r:       # onto the slat's face
                    g = V(frame.p(x, y, 0))
                    t = (at + out * (THICK + 0.1) - g).dot(out) / frame.out.dot(out)
                    pts.append((x, y, t))
                s.new(_rng.uniform(0.7, 1.0))
                s.face(s.add(pts, 0.95), mat)
    return [s.build()] if s.f else []


# --- runs of panels -------------------------------------------------------------------------------------------------------------------------

def _pick(kinds, i):
    return kinds if isinstance(kinds, str) else kinds[min(i, len(kinds) - 1)]


def wall(name, m, a, b, height=PITCH, kinds="plain", out=None, mat="paint", mats=None, post="S", top=True, nodes=True, pitch=PITCH, lean=0.0, far=False,
         belt=None, rows=None, ties=None, **_):
    """A run of panels from a to b (game points on its foot, in the plane the panels' backs stand in), as many as fit the pitch, laced to forged posts
    behind them whose heads stand over a bar along the top. kinds: a panel kind for all or a list, one a panel ("gap" leaves one out); mats {index:
    material} for the odd one from another vehicle; out: the way it faces (default: away from the vehicle's middle); lean: how far its top leans out;
    nodes: a guard plate on the bar at each end; belt: a strap along it, at that share of the height; far: as panel's;
    ties: as panel's; left out, every joint of up to 3 panels, every second of up to 6, every third of a longer wall (from the game's camera more is noise)."""
    a, b = V(a), V(b)
    d = b - a
    n = max(1, round(d.length / pitch))
    step, along = d.length / n, d.normalized()
    ties = (1 if n < 4 else 2 if n < 7 else 3) if ties is None else ties
    way = V(out).normalized() if out is not None else along.cross(UP).normalized()
    if out is None and way.dot(Vector(((a.x + b.x) / 2, 0, (a.z + b.z) / 2))) < 0:
        way = -way
    up = (Vector((0, height, 0)) + way * lean).normalized()
    face = along.cross(up)
    if face.dot(way) < 0:
        a, b, along, face = b, a, -along, -face        # so that the panels follow each other to the right
        kinds = kinds if isinstance(kinds, str) else ([*kinds, *[kinds[-1]] * n][:n])[::-1]
        mats = {n - 1 - i: v for i, v in (mats or {}).items()}
    k = SIZES.get(post, post) if post else 0
    parts = []
    for i in range(n):
        kind = _pick(kinds, i)
        if kind != "gap":
            mid = a + along * (step * (i + 0.5)) + up * (height / 2)
            joint = i + 1 < n and kind == "plain" == _pick(kinds, i + 1)
            parts += panel(f"{name}{i}", m, Frame(mid, face, up), step - (0 if kind == "plain" else 0.12), height, kind, (mats or {}).get(i, mat), far, rows, ties, joint, phase=i * round(step / WIDE))
    if belt is not None:
        parts += strap(f"{name}belt", m, [a + along * (step * i) + up * (height * belt) + face * 1.34 for i in range(n + 1)], face, side=up, rivets="both", stitch=not far)
    if post:
        for i in range(n + 1):
            foot = a + along * min(max(step * i, k / 2), d.length - k / 2) - face * (k / 2)
            parts += beam(f"{name}p{i}", m, foot, foot + up * (height + (0.9 if top else 0)), post, up=face, ends="none" if far else "flat")
        if top:
            c = up * (height - 0.2) - face * (k / 2)
            parts += beam(f"{name}t", m, a + c - along * 0.6, b + c + along * 0.6, post, up=face, ends="none" if far else "flat")
            for e, q in ((-1, a), (1, b)) if nodes and not far else ():
                parts += node(f"{name}n{e}", m, q + c - along * (e * 0.1), 0.9 * k, along * e, up, wedge=False)
    return parts


def skirt(name, m, points, height=6.0, rows=None, flare=1.2, mat="paint", far=False, belt=True, inside=None, mats=None, wide=WIDE, ties=True):
    """Rows of slats hanging from a line of game points (round a turret, a cab's foot, under a deck's edge), height long in all, their foot standing out
    by flare; a line that ends where it began is closed. inside: a point behind them (default: the middle of a line that turns, else the vehicle's).
    belt: a strap along their heads; ties: as panel's."""
    path = [V(p) for p in points]
    closed = (path[0] - path[-1]).length < 1e-6
    middle = V(inside) if inside is not None else sum(path[:-1], Vector()) / (len(path) - 1) if closed or len(path) > 3 else Vector((0, path[0].y, 0))
    turn = sum((b - a).cross(UP).normalized().dot((a + b) / 2 - middle) for a, b in zip(path, path[1:]))
    if turn < 0:
        path.reverse()
    s = Shape(name)
    _rows(s, m, [p - UP * height for p in path], height, mat, rows, flare=flare, far=far, mats=mats, wide=wide, ties=ties, base=0.2)
    if belt:
        line = _shifted(path, UP, 0.95)
        outs = []
        for i in range(len(line)):
            ns = [(b - a).cross(UP).normalized() for a, b in ((line[i - 1], line[i]) if i else (line[-2], line[-1]) if closed else (None, None), (line[i], line[i + 1]) if i + 1 < len(line) else (None, None)) if a is not None]
            outs.append(sum(ns, Vector()).normalized())
        _band(s, m, [p - UP * 0.95 for p in line], outs, UP, 1.5, stitch=not far)
        for e in (-0.36, 0.36):
            s.stud(line[0] + (line[1] - line[0]).normalized() * 0.8 - UP * (0.95 + e) + outs[1 if closed else 0] * 0.2, (line[1] - line[0]).cross(UP).normalized(), m["iron"], 0.27)
    return [s.build()]


def deck(name, m, x0, x1, z0, z1, y, kinds="plain", mat="deck", mats=None, frame="S", pitch=PITCH, thick=0.7, far=False, **_):
    """A floor with its top at y: at the standard pitch both ways, each panel four broad slats lying along the vehicle over a dark board, on a frame of
    bars (frame None: none). kinds ("grating", "gap"), mats: as wall's, counted across (from -x) and then row by row from z0."""
    nx, nz = max(1, round((x1 - x0) / pitch)), max(1, round((z1 - z0) / pitch))
    dx, dz = (x1 - x0) / nx, (z1 - z0) / nz
    parts = []
    for j in range(nz):
        for i in range(nx):
            q = j * nx + i
            kind, colour = _pick(kinds, q), (mats or {}).get(q, mat)
            f = Frame((x0 + dx * (i + 0.5), y - thick, z0 + dz * (j + 0.5)), (0, 1, 0), (0, 0, 1))
            if kind == "gap":
                continue
            if kind == "grating":
                parts += panel(f"{name}{q}", m, f.move(w=-0.3), dx - 0.1, dz - 0.1, kind, far=far)
                continue
            s = Shape(f"{name}{q}", f)
            _rows(s, m, [(-dx / 2, -dz / 2, 0), (dx / 2, -dz / 2, 0)], dz, colour, 1, ties=False, far=far, wide=2.1, base=thick - THICK, lift=0.0, roll=0.0, missing=0, swap=0.0, dent=0.35, share=0.25, margin=0.05)
            parts.append(s.build())
    if frame:
        k = SIZES.get(frame, frame)
        h = y - thick - 0.45 * k
        for i in range(nx + 1):
            x = min(max(x0 + dx * i, x0 + k / 2), x1 - k / 2)
            parts += beam(f"{name}l{i}", m, (x, h, z0), (x, h, z1), frame, ends="none")
        for e, z in enumerate((z0 + k / 2, z1 - k / 2)):
            parts += beam(f"{name}c{e}", m, (x0 - 0.5, h - 0.05, z), (x1 + 0.5, h - 0.05, z), frame, ends="none" if far else "flat")
    return parts
