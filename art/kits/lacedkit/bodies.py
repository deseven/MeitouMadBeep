"""The cab, hulls, covers and chests."""
import math

from mathutils import Vector

from common.formkit import V
from kits.lacedkit.bars import beam, grip, knee, node
from kits.lacedkit.base import LAP, SIZES, THICK, UP, _rng, Frame, Shape
from kits.lacedkit.lacquer import _mat
from kits.lacedkit.plates import _arch, _facing, _lames, _over
from kits.lacedkit.slats import _band, _rows, _shifted


def cab(name, m, x0, x1, y0, y1, z0, z1, front="slit", sides=("open", "open"), back="open", sill=None, roof="hatch", mat="paint", mats=None, cut=None, post="S",
        eye=None, far=False, **_):
    """The standard cab from y0 (its floor's top: lay a deck there, it brings none) to y1 (its skull's top), built like a helmet: a low skull of lames on forged bars, a brow over one long slit
    round its front, a breast of slats under the slit and a flaring skirt round its foot, belted. front, back, each of sides (at -x, at +x): slit
    (closed up to the slit), plain (the slit curtained with hide), open (the skirt to step over, open above it), none. eye: the slit's height over the
    floor (12 by default: a seated rider's eyes are 12 over the seat's point); sill: the skirt's top over the floor; roof: hatch or plain; mats {"skirt",
    "breast", "skull", "brow": material}: the skull and the brow are dark lames by default."""
    mats = mats or {}
    w, d, xm = x1 - x0, z1 - z0, (x0 + x1) / 2
    c = min(0.32 * w, 0.3 * d) if cut is None else cut
    rise = min(2.5, 0.15 * w)
    brow = y1 - rise - 0.9                      # the skull's foot, over the slit
    eye = y0 + (min(12.0, brow - y0 - 1.3) if eye is None else eye)
    low, foot = eye - 0.85, y0 - 1.2
    tall = (low - foot + LAP) / 2 if sill is None else y0 + sill - foot         # a row's height
    at = lambda x, z, y=0.0: V((x, y, z))  # noqa: E731
    kind = {"side0": sides[0], "front": front, "side1": sides[1], "back": back}
    piece = {"side0": [at(x0, z0), at(x0, z1 - c)], "side1": [at(x1, z1 - c), at(x1, z0)], "back": [at(x1, z0), at(x0, z0)],
             "front": [at(x0, z1 - c), at(x0 + 0.13 * c, z1 - 0.5 * c), at(x0 + 0.5 * c, z1 - 0.13 * c), at(x0 + c, z1), at(x1 - c, z1), at(x1 - 0.5 * c, z1 - 0.13 * c),
                       at(x1 - 0.13 * c, z1 - 0.5 * c), at(x1, z1 - c)]}

    def runs(wanted):
        """The plan's stretches whose sides are wanted, joined where they meet."""
        out = []
        for key, line in piece.items():
            if kind[key] in wanted:
                if out and (out[-1][-1] - line[0]).length < 1e-6:
                    out[-1] += line[1:]
                else:
                    out.append(list(line))
        if len(out) > 1 and (out[-1][-1] - out[0][0]).length < 1e-6:
            out[0] = out.pop() + out[0][1:]
        return out

    def outward(line):
        ns = [(b - a).cross(UP).normalized() for a, b in zip(line, line[1:])]
        return [ns[0]] + [(a + b).normalized() for a, b in zip(ns, ns[1:])] + [ns[-1]]
    s = Shape(name)
    for line in runs(("slit", "plain", "open")):
        _rows(s, m, [p + UP * foot for p in line], tall, mats.get("skirt", mat), 1, flare=1.5, far=far, base=0.2, lines=(0.27,), missing=0.0, ties=2)
    for line in runs(("slit", "plain")):
        up2 = foot + tall - LAP
        _rows(s, m, [p + UP * up2 for p in line], low - up2, mats.get("breast", mat), None if sill is not None else 1, far=far, base=0.75, lift=0.5, lines=(0.76,) if sill is None else (0.26, 0.74), missing=0.0)
        belt = _shifted(line, UP, 1.7)
        _band(s, m, [p + UP * (up2 + 1.1) for p in belt], outward(belt), UP, 1.7, stitch=not far)
        for e in (-0.42, 0.42):
            for i, j in ((0, 1), (-1, -2)):
                o = outward(belt)[i]
                s.stud(belt[i] + (belt[j] - belt[i]).normalized() * 0.8 + UP * (up2 + 1.1 + e) + o * 0.2, o, m["iron"], 0.29)
    for line in runs(("plain",)):
        q = [s.add([p + UP * y for p in _shifted(line, UP, 0.1)], 0.9) for y in (low - 0.6, brow + 0.4)]
        s.loft(q[0], q[1], m["hide"], closed=False)
        s.loft(q[1], q[0], m["hide"], 0.8, closed=False)
    # The brow: a broad plate round the front, over the slit and half of the sides.
    f = piece["front"]
    reach = 0.5 * (d - c)
    line = [at(x0, z1 - c - reach)] + f + [at(x1, z1 - c - reach)]
    ns, inner = outward(line), _shifted(line, UP, -0.35)
    outer = [p + n * (1.1 + 1.7 * max(0.0, n.z)) for p, n in zip(line, ns)]
    tip = [(n * 0.42 + UP).normalized() for n in ns]
    _lames(s, m, [[p + UP * (brow + 0.75) for p in inner], [p + UP * (brow - 0.8) for p in outer]], mats.get("brow", "lame"), 1, thick=0.6, lift=0.06, over=0.15, far=far, outs=[tip, tip], lining="board",
           crown=0.08)
    # The skull: arches from the back to the front, its lames looking both ways from the crown.
    n = max(3, round(d / 4.6))
    lines = []
    for i in range(n + 1):
        t = i / n
        z = z0 - 0.7 + (d + 1.0) * t
        q = max(0.0, (z - (z1 - c)) / c)
        half = w / 2 + 0.35 - 0.62 * c * min(1.0, q) ** 1.8
        k = 1 - 0.6 * max(0.0, (t - 0.4) / 0.6) ** 1.6 - 0.35 * max(0.0, (0.4 - t) / 0.4) ** 1.6
        lines.append(_arch(z, xm - half, xm + half, brow, rise * k, 8 if not far else 6, 0.5))
    outs, mid = _facing(lines), max(1, round(0.4 * n))
    for part, way in ((slice(mid, None), 1), (slice(None, mid + 1), -1)):
        _lames(s, m, lines[part], mats.get("skull", "lame"), way, outs=outs[part], lining="board", far=far, over=0.7, lift=0.5, thick=0.6, crown=0.0)
    for line, back_ in ((lines[-1], False), (lines[0], True)):
        s.new(0.85)
        s.cap(s.add(line, 0.8), m["board"] if back_ else _mat(m, mats.get("skull", "lame")), back=back_, holes=[])
    parts = [s.build()]
    parts += _over(f"{name}belt", m, lines[mid], outs[mid], (0, 0, 1), 0.36, 1.9)
    # The frame: posts, the rail under the skull, the slit's bars.
    k = SIZES.get(post, post)
    e = 0.5 * k + 0.15
    for i, (x, z) in enumerate(((x0 + e, z0 + e), (x1 - e, z0 + e), (x0 + e, z1 - c), (x1 - e, z1 - c))):
        parts += beam(f"{name}p{i}", m, (x, y0 - 0.6, z), (x, brow + 0.6, z), post, up=(1, 0, 0), ends="none")
        if kind["side0" if x < xm else "side1"] == "open" and i < 2 and not far:
            parts += grip(f"{name}g{i}", m, (x, y0 + 7.6, z), (x, y0 + 11.4, z), 0.66 * k)
    for i, x in enumerate((x0 + c + 0.2, x1 - c - 0.2)):
        parts += beam(f"{name}q{i}", m, (x, low - 1.5, z1 - e), (x, brow + 0.6, z1 - e), 0.95, up=(0, 0, 1), ends="none")
    for x in (x0 + e, x1 - e):
        parts += beam(f"{name}r{x}", m, (x, brow + 0.1, z0 - 0.9), (x, brow + 0.1, z1 - c + 1), post, ends="none" if far else "flat")
        if kind["side0" if x < xm else "side1"] == "open":
            parts += beam(f"{name}s{x}", m, (x, foot + tall - 0.7, z0), (x, foot + tall - 0.7, z1 - c), 0.95, ends="none")
            if not far:
                parts += knee(f"{name}k{x}", m, (x, brow - 0.5 * k + 0.1, z1 - c - 0.4 * k), (0, 0, -1), (0, -1, 0), 0.24 * (brow - y0), 0.8)
    parts += beam(f"{name}b", m, (x0 - 0.7, brow - 0.1, z0 + e), (x1 + 0.7, brow - 0.1, z0 + e), post, ends="none" if far else "flat")
    if roof == "hatch":
        i = max(0, mid - 1)
        z = (lines[i][0].z + lines[mid][0].z) / 2 - 0.5
        y = max(p.y for p in lines[i]) + 0.75
        parts += lid(f"{name}hatch", m, (xm, y, z), min(2.7, 0.2 * w))
    return parts


def lid(name, m, at, radius=2.7, up=(0, 1, 0), mat="iron"):
    """A round hatch lying on `at`: a thick plate like a guard plate on a rim, a bound grip across it."""
    s, r, mat = Shape(name, Frame(at, up, (0, 0, 1))), radius, _mat(m, mat)
    n = 12
    ring = lambda q, w, d=1.0: s.add([(q * math.cos(a), q * math.sin(a), w) for a in (math.tau * (i + 0.5) / n for i in range(n))], d)  # noqa: E731
    rows = [ring(1.12 * r, -0.7, 0.7), ring(1.12 * r, 0.12, 0.9), ring(1.0 * r, 0.14, 0.7), ring(1.0 * r, 0.5), ring(0.9 * r, 0.68), ring(0.55 * r, 0.74)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        s.loft(a, b, m["frame"] if i < 2 else mat, [_rng.uniform(1.0, 1.35) if i == 3 else 1.0 for _ in range(n)])
    s.cap(rows[-1], mat)
    for e in (-1, 1):
        s.bar(V((e * 0.5 * r, 0, 0.6)), V((e * 0.46 * r, 0, 1.35)), Vector((0.2, 0, 0)), Vector((0, 0.24, 0)), m["iron"])
    f = s.frame
    return [s.build()] + grip(f"{name}g", m, f.p(-0.56 * r, 0, 1.35), f.p(0.56 * r, 0, 1.35), 0.36, 4)


def cover(name, m, x0, x1, y, z0, z1, floor=None, depth=3.0, mat="lame", vents=True, post="S", far=False, mats=None):
    """The engine's cover with its top at y: a low vault of lames, lapping forward, strapped down, open below, on four posts down to floor (none without
    it); vents: a row of short slats hanging along both sides, gaps between them; its ends closed with bars over the dark."""
    w, l, foot = x1 - x0, z1 - z0, y - depth - 0.1
    n = max(2, round(l / 3.4))
    lines = [_arch(z0 + 0.3 + (l - 1.0) * i / n, x0, x1, foot, depth - 0.85, 8 if not far else 6, 0.6) for i in range(n + 1)]
    s, outs = Shape(name), _facing(lines)
    _lames(s, m, lines, mat, 1, outs=outs, lining="board", far=far, over=0.5, mats=mats)
    s.new()
    for line, back in ((lines[0], True), (lines[-1], False)):
        q = [p + Vector((0, 0, 0.5 if back else -0.5)) for p in line]
        s.cap(s.add(q, 0.8), m["hole"], back=back, holes=[])
        for i in range(1, 5):
            x = x0 + w * i / 5
            top = max(p.y for p in line) - (depth - 0.85) * abs(2 * i / 5 - 1) ** 3
            s.bar(V((x, foot, q[0].z + (-0.35 if back else 0.35))), V((x, top - 0.1, q[0].z + (-0.35 if back else 0.35))), Vector((0.28, 0, 0)), Vector((0, 0, 0.2)), m["frame"])
    if vents:
        for e in (-1, 1):
            ends = [V((x0 if e < 0 else x1, foot - 1.7, z)) for z in (z0 + 0.6, z1 - 0.6)]
            _rows(s, m, ends if e < 0 else ends[::-1], 3.0, "paint", 1, ties=False, far=far, wide=1.65, board=False, base=-0.05, lift=0.4, missing=0.0, roll=3.0)
    parts = [s.build()]
    for i in ((1, n - 1) if n > 4 else (n // 2,)):
        line = [a.lerp(b, 0.55) for a, b in zip(lines[i - 1], lines[i])]
        parts += _over(f"{name}strap{i}", m, line, outs[i], (0, 0, 1), 0.62, 1.5)
    k = SIZES.get(post, post)
    for e in (-1, 1):
        x = (x0 if e < 0 else x1) - e * 0.55 * k
        parts += beam(f"{name}b{e}", m, (x, foot - 0.2, z0 - 0.7), (x, foot - 0.2, z1 + 0.7), post, ends="none" if far else "flat")
        for z in (z0 + 0.9 * k, z1 - 0.9 * k) if floor is not None else ():
            parts += beam(f"{name}p{e}{z}", m, (x, floor, z), (x, foot - 0.2, z), post, up=(1, 0, 0), ends="none") + node(f"{name}n{e}{z}", m, (x, floor + 0.3, z), 0.9 * k, UP, (0, 0, 1), wedge=False)
    return parts


def crate(name, m, at, w=8.0, h=6.0, l=11.0, mat="other", yaw=0.0):
    """The works' chest standing on `at`: a leather box in a row of slats, a lid of lames, two straps over it."""
    a = math.radians(yaw)
    f = Frame(at, (0, 1, 0), (math.sin(a), 0, math.cos(a)))        # its right is the chest's -x, its up along the chest
    s, x, y, tall, up = Shape(name, f), w / 2 - 0.9, l / 2 - 0.9, 0.72 * h, Vector((0, 0, 1))
    path = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, 0)]
    _rows(s, m, path, tall, mat, 1, up=up, wide=1.9, ties=False, missing=0.0, base=0.3, lift=0.2)
    lines = []
    for i in range(5):
        v = -y - 0.5 + (2 * y + 1.0) * i / 4
        lines.append([V((p.x, v, p.y)) for p in _arch(0, -w / 2 + 0.1, w / 2 - 0.1, tall - 0.5, h - tall - 0.2, 6, 0.55)])
    outs = _facing(lines)
    _lames(s, m, lines, mat, 1, outs=outs, over=0.35, lift=0.3)
    for line, back in ((lines[0], True), (lines[-1], False)):
        s.cap(s.add(line, 0.8), m["board"], back=back, holes=[])
    parts = [s.build()]
    for i in (1, 3):
        t, e = Shape(f"{name}s{i}", f), w / 2 + 0.15
        v = lines[i][0].y
        pts = [V((e, v, 0.3)), V((e + 0.1, v, tall - 0.4))] + [p + o * 0.55 for p, o in zip(lines[i][1:-1], outs[i][1:-1])] + [V((-e - 0.1, v, tall - 0.4)), V((-e, v, 0.3))]
        ns = [V((1, 0, 0)), V((1, 0, 0.3)).normalized()] + outs[i][1:-1] + [V((-1, 0, 0.3)).normalized(), V((-1, 0, 0))]
        _band(t, m, pts, ns, Vector((0, 1, 0)), 1.2, stitch=False)
        parts.append(t.build())
    return parts


# --- hulls ----------------------------------------------------------------------------------------------------------------------------------

def section(half, bottom, top, chine=None):
    """The standard hull section's half outline [(x, y)], from its gunwale down to the middle of its bottom: an upright side and a round bilge; half: half
    the beam."""
    c = 0.5 * (top - bottom) if chine is None else chine
    c = min(c, 0.7 * half)
    return [(half, top), (half, bottom + c), (half - 0.12 * c, bottom + 0.5 * c), (half - 0.45 * c, bottom + 0.14 * c), (half - c, bottom), (0.0, bottom - 0.03 * c)]


def hull(name, m, sections, bow=(12.0, 0.36, 0.62), stern=(0.0, 1.0, 0.0), mat="paint", mats=None, thick=1.0, gunwale="auto", nodes=True, foredeck=True, afterdeck=False, x=0.0,
         bulwark=None, belly=None, far=False, sheer=0.0, inner="board", ties=None, **_):
    """A boat's body: sections (half outline, z0, length, count), equal sections from z0 forward; the outline as section makes it, from the gunwale down
    to x 0. Below the wale broad lames over ribs, lapping aft; above it slats hanging from the gunwale over the wale, strapped down where two sections meet.
    bow and stern: (length, how wide they end as a share, how far their foot rises as a share of the height), closing in lames like a shoulder guard to
    a blunt plate; a stern of no length is a flat transom. gunwale: the bar on its edge (None: none), nodes: guard plates on it; foredeck, afterdeck: a
    floor over the end pieces; bulwark: the slats' height (default half the side, 4.5 to 8), belly: the lames' finish;
    mats {section index, "bow", "stern": material} for slats from another boat; sheer: how much higher the bow's tip stands; x: its middle (a float);
    far: as panel's, for ships; ties: as panel's; left out, every joint of a boat up to 30 long, every second up to 60, every third of a longer one."""
    half, z0, length, count = sections
    top, low = half[0][1], min(p[1] for p in half)
    big = max(1.0, min(2.0, (top - low) / 12))
    gunwale = ("M" if big < 1.5 else "L") if gunwale == "auto" else gunwale
    bulwark = min(8.0, max(4.5, 0.52 * (top - low))) if bulwark is None else bulwark
    wale, mats, belly = top - bulwark, mats or {}, belly or "lame"
    z1 = z0 + length * count
    whole = length * count + bow[0] + stern[0]
    ties = (1 if whole <= 30 else 2 if whole <= 60 else 3) if ties is None else ties
    parts = []
    # The outline below the wale, from +x round to -x.
    under = [(half[0][0], wale)]
    for (xa, ya), (xb, yb) in zip(half, half[1:]):
        if yb < wale:
            if ya > wale:
                under[0] = (xa + (xb - xa) * (ya - wale) / (ya - yb), wale)
            under.append((xb, yb))
    under = under + [(-p[0], p[1]) for p in reversed(under[:-1])]
    k = max(1, round(length / (4.6 * big)))          # lames a section
    stations = [(z0 + length * i / k, 1.0, 0.0) for i in range(k * count + 1)]
    ends = {}
    for label, z, way, (far_, narrow, rise) in (("bow", z1, 1, bow), ("stern", z0, -1, stern)):
        n = max(2, round(far_ / (3.2 * big))) if far_ else 0
        ends[label] = [(z + way * far_ * i / n, 1 - (1 - narrow) * (i / n) ** 1.9, rise * (i / n) ** 1.7) for i in range(1, n + 1)]
    stations = ends["stern"][::-1] + stations + ends["bow"]

    lift = lambda z: sheer * max(0.0, (z - z1) / max(1e-6, bow[0])) ** 1.5 if sheer else 0.0  # noqa: E731

    def ring(z, narrow, rise, shrink=0.0):
        return [V((x + (abs(px) - shrink) * narrow * (1 if px >= 0 else -1), py + (wale - py) * rise + lift(z) + shrink * (1 if py < wale - 0.1 else 0), z)) for px, py in under]
    lines = [ring(*q) for q in stations]
    s = Shape(name)
    outs = _facing(lines)
    _lames(s, m, lines, belly, -1, outs=outs, far=far, thick=0.5 * big, lift=0.42 * big, over=0.6, lining=None)
    # Inside: the boards between the ribs, up to the gunwale.
    s.new()
    deep = [[V((p[0].x, top + lift(p[0].z), p[0].z))] + p + [V((p[-1].x, top + lift(p[0].z), p[-1].z))] for p in (ring(*q, shrink=thick) for q in stations)]
    idx = [s.add(line, 0.75) for line in deep]
    for a, b in zip(idx, idx[1:]):
        s.loft(a, b, _mat(m, inner), closed=False)
    for i in range(0, len(deep), 2):        # the ribs
        t, p = 0.4 * big, deep[i]
        rows = []
        for dz, dn in ((-t, 0.0), (-t, 0.7 * big), (t, 0.7 * big), (t, 0.0)):
            mid = V((x, top, p[0].z))
            rows.append(s.add([q + (mid - q).normalized() * dn + Vector((0, 0, dz)) for q in p], 0.9))
        s.new(_rng.uniform(0.9, 1.1))
        for a, b in zip(rows, rows[1:]):
            s.loft(a, b, m["frame"], closed=False)
    # The ends of the lames: blunt plates.
    for line, inner_line, way in ((lines[-1], deep[-1], 1), (lines[0], deep[0], -1)):
        s.new(0.95)
        out = [q + Vector((0, 0, 0.35 * way)) for q in line]
        s.cap(s.add(out, 0.92, 0.2), _mat(m, belly), back=way > 0, holes=[])
        a, b = s.add(line, 0.8), s.add(out, 0.9, 0.3)
        s.loft(*((a, b) if way < 0 else (b, a)), m["iron"], 1.0, closed=False)
        s.cap(s.add([V((q.x, q.y, q.z - 0.35 * way)) for q in inner_line], 0.7), _mat(m, inner), back=way < 0, holes=[])
    # The bulwark: slats round the whole boat, hanging from the gunwale over the wale.
    side = lambda e, q: V((x + e * half[0][0] * q[1], wale - 0.9 + lift(q[0]), q[0]))  # noqa: E731
    port, star = [side(-1, q) for q in stations], [side(1, q) for q in stations[::-1]]
    tall = bulwark + 0.9
    walls = [(port, None), (star, None), ([port[-1], star[0]], "bow"), ([star[-1], port[0]], "stern")]
    for line, label in walls:
        # Along the sides: one stretch a section, so that a section's slats can be another boat's.
        if label:
            _rows(s, m, line, tall, mats.get(label, mat), None, far=far, base=0.25 + 0.42 * big, ties=ties)
            continue
        cuts = [("stern", -1e9, z0), *[(i, z0 + length * i, z0 + length * (i + 1)) for i in range(count)], ("bow", z1, 1e9)]
        for key, a, b in cuts:
            piece = [p for p in line if a - 1e-6 <= p.z <= b + 1e-6]
            if len(piece) > 1:           # its ends a little inside the section, off the plane where the wale's bars meet
                piece = [piece[0].lerp(piece[1], 0.03), *piece[1:-1], piece[-1].lerp(piece[-2], 0.03)]
                _rows(s, m, piece, tall, mats.get(key, mat), None, far=far, base=0.25 + 0.42 * big, ties=ties)
    parts.append(s.build())
    # The wale under the slats' feet, the gunwale on their heads, straps where two sections meet.
    for e, line in ((-1, port), (1, star)):
        w = 0.8 * big
        for i, (a, b) in enumerate(zip(line, line[1:])):
            if (b - a).length > 0.5:
                o = (b - a).cross(UP).normalized()
                parts += beam(f"{name}w{e}{i}", m, a + o * 0.25 + UP * 0.5, b + o * 0.25 + UP * 0.5, w * 1.5, ends="none")
    if gunwale:
        k = SIZES.get(gunwale, gunwale)
        up = UP * (bulwark + 0.9 + 0.12 * k)
        for e, line in ((-1, port), (1, star), (0, [port[-1], star[0]]), (2, [star[-1], port[0]])):
            pts = [line[0]] + [q for p, q, r in zip(line, line[1:], line[2:]) if (q - p).normalized().dot((r - q).normalized()) < 0.9995] + [line[-1]]
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                o = (b - a).cross(UP).normalized() * (-0.25 * k)
                t = (b - a).normalized() * (0.7 if e in (0, 2) else 0.15)
                parts += beam(f"{name}g{e}{i}", m, a + up + o - t, b + up + o + t, gunwale, ends="flat" if e in (0, 2) and not far else "none")
        for e in (-1, 1):
            for i in range(count + 1):
                z = z0 + length * i
                at = V((x + e * (half[0][0] - 0.25 * k), top + 0.12 * k, z))
                if nodes and not far:
                    parts += node(f"{name}n{e}{i}", m, at, 0.72 * k, (0, 0, 1), UP, wedge=False)
                edge = x + e * (half[0][0] + 0.25 + 0.42 * big + THICK + 0.1)
                pts = [V((at.x - e * 0.62 * k, top + 0.05, z)), V((at.x - e * 0.4 * k, top + 0.62 * k, z)), V((at.x + e * 0.4 * k, top + 0.62 * k, z)), V((edge - e * 0.1, top - 0.6, z)), V((edge + e * 0.3, wale - 0.2, z)),
                       V((edge - e * 0.35, wale - 1.3, z))]
                ns = [V((-e, 0, 0)), V((-e * 0.6, 1, 0)).normalized(), V((e * 0.6, 1, 0)).normalized(), V((e, 0.2, 0)).normalized(), V((e, 0, 0)), V((e, -0.4, 0)).normalized()]
                if nodes:
                    q = Shape(f"{name}s{e}{i}")
                    _band(q, m, pts, ns, V((0, 0, 1)), 1.5 * big, stitch=False)
                    for dz in (-0.34 * big, 0.34 * big):
                        q.stud(pts[4] + V((e * 0.2, 0.7, dz)), V((e, 0, 0)), m["iron"], 0.27 * big)
                    parts.append(q.build())
    for label, on, way in (("bow", foredeck, 1), ("stern", afterdeck, -1)):
        if on and ends[label]:
            q = Shape(f"{name}{label}deck")
            plan = [(z1 if way > 0 else z0, 1.0, 0.0)] + ends[label]
            left, right = [V((x - (half[0][0] - 0.8) * n, top - 1.0 + lift(z), z)) for z, n, _r in plan], [V((x + (half[0][0] - 0.8) * n, top - 1.0 + lift(z), z)) for z, n, _r in plan]
            quarter = [[a.lerp(b, t) for t in (0, 0.25, 0.5, 0.75, 1)] for a, b in zip(left, right)]
            up = [[UP] * 5] * len(quarter)
            _lames(q, m, quarter, "deck", -1 if way > 0 else 1, outs=up, far=far, thick=0.35, lift=0.2, over=0.4, lining="board", crown=0.0)
            parts.append(q.build())
    return parts
