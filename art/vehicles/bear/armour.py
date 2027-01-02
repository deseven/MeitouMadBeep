"""The Bear's armour: scrap, plates, heavy plates."""
import math

from kits.bargekit import RNG, V, _mul, _off, Frame, Mould
from vehicles.bear.form import BELT, BROWN, FOREDECK, FRONT, HEMP, HOUSE, LID_HALF, LID_TOP, RIM, ROADS, ROUND, ROWS, SHELF_Y, SHIELD_HALF, STEP, slab, stud
from vehicles.bear.gear import shoe
from vehicles.bear.hold import JOINTS, upright
from vehicles.bear.tub import framed, Girth


def bowline(h):
    """The line on the bulwark's rail from the strongbox's left post round the bow to its right one: 0 at the bow's middle, + to the driver's side."""
    return Girth([p for p in h.plan.points([HOUSE + 1.2, 24.5, 28.0]) if p[1] >= HOUSE + 1.19], lambda z: h.out(z, RIM))


def rolled(x, m, g, stops, y, e0, e1, tone=1.0):
    """A rolled iron rim along the upper edge y (a height, or a function of the place) of plates that stand e0 to e1 out of the line g, over the places stops."""
    line = [(e0 - 0.1, -0.25), (e0 - 0.32, 0.1), (e0 - 0.05, 0.46), (e1 + 0.05, 0.46), (e1 + 0.34, 0.1), (e1 + 0.12, -0.25)]
    x.loft([[g.at(d)[0]((y(d) if callable(y) else y) + v, e) for e, v in line] for d in stops], m["trim"], side=[1.0, 1.45, 1.85, 1.4, 1.0, 0.7], shade=tone)


def aprons(x, m):
    """Breastworks along the shelves: between the strongbox's posts, up from the strake and in to its sill over the chest, three plates a side, a bent strap on each joint."""
    ends = (STEP + 1.5, 5.3, 12.3, HOUSE - 1.0)
    shape = [(15.25, BELT - 0.1), (15.25, 5.0), (12.72, 8.62), (12.2, 8.62)]
    for s in (-1, 1):
        for a, b in zip(ends, ends[1:]):
            tone, o, run = _mul(BROWN, 1.08 * _off(0.06)), RNG.random(), 0.0
            for (xa, ya), (xb, yb), own in zip(shape, shape[1:], (1, 1, 0)):
                long = math.dist((xa, ya), (xb, yb))
                rows = [ROWS[1] - r / 25 for r in (run, run + long)]
                x.new()
                x.shift = (o, 0.0)
                x.face([(s * xa, ya, a), (s * xa, ya, b), (s * xb, yb, b), (s * xb, yb, a)], m["hull"] if own else m["trim"],
                       [(a / 25, rows[0]), (b / 25, rows[0]), (b / 25, rows[1]), (a / 25, rows[1])] if own else None, tone if own else 1.5, (s, 0.6, 0))
                run += long
        for z in (ends[0], ends[-1]):
            x.new().face([(s * px, py, z) for px, py in shape + [(11.3, 8.62), (11.3, BELT - 0.1)]], m["trim"], None, 1.1, (0, 0, -1 if z < 0 else 1))
        for z in (ends[0] + 0.75, *ends[1:-1], ends[-1] - 0.75):
            (xa, ya), (xb, yb), (xc, yc) = shape[:3]
            u = V((s * (yc - yb), xb - xc, 0)).normalized()
            x.bar((s * (xa + 0.16), ya - 0.1, z), (s * (xb + 0.16), yb + 0.05, z), 1.5, 0.42, m["trim"], (s, 0, 0), tones=[1.05, 1.2])
            x.bar(V((s * xb, yb, z)) + u * 0.16, V((s * (xc + 0.05), yc + 0.05, z)) + u * 0.16, 1.5, 0.42, m["trim"], u, tones=[1.2, 1.35])
            x.bolt((s * (xa + 0.36), 3.7, z), (s, 0, 0), m["trim"], 0.4, 0.34, 1.35)
            for t in (0.2, 0.82):
                x.bolt(V((s * xb, yb, z)).lerp(V((s * xc, yc, z)), t) + u * 0.36, u, m["trim"], 0.4, 0.34, 1.35)


def skirts(x, m, low):
    """Skirts hung from the strake, one to a road wheel and as wide as they stand apart, down to low; the side ladders stay free."""
    for s in (-1, 1):
        at = lambda a, b, w: V((s * (15.42 + w), b, a))
        for z in ROADS:
            a, b = z - 4.95, z + 4.95
            a, b = -4.5 if z == ROADS[2] else a, -10.0 if z == ROADS[3] else b + 1.9 if z == ROADS[0] else b
            c = 1.3
            slab(x, m, at, [(a, 1.32), (a, low + c), (a + c, low), (b - c * (2.4 if z == ROADS[0] else 1), low), (b, low + c * (2.4 if z == ROADS[0] else 1)), (b, 1.32)], 0.45, tone=1.12 * _off(0.06), edge=1.45)
            for q in (a + 1.7, b - 1.7):
                x.box(Frame((s * 15.8, -0.9, q), (s, 0, 0), (0, 1, 0)), 1.2, 3.1, 0.4, m["trim"], 0.12, (False, True), v=1.55, tone=1.2)
                for y in (-0.3, 1.3):
                    x.bolt((s * 16.18, y, q), (s, 0, 0), m["trim"], 0.36, 0.3, 1.4)


def scrap(m, h, long):
    """Scrap plates: whatever lay about the yard, hung over the bulwark, leant on the strongbox and tied to the strake: no two alike, gaps between them. The one before the band
    covers the middle seat and the passenger's and has a rough slot for them; the driver's half stays open."""
    x, g, trim, raw = Mould("scrap"), bowline(h), m["trim"], m["raw"]

    def hung(d, w, y0, y1, turn, mat, tone, cut=(0.0, 0.0, 0.0, 0.0), hooks=(-0.3, 0.3)):
        """A plate over the bulwark: at d, w wide, from y0 to y1, askew by turn degrees, its corners cut; two straps bent over the rail carry it."""
        on, n = g.at(d)
        c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        f = Frame(on(y1, 1.12), n, V((0, c, 0)) + V((n.z, 0, -n.x)) * k)
        l = y1 - y0
        a, b, c_, e = cut
        shape = [(-w / 2 + a, -l), (w / 2 - b, -l), (w / 2, -l + b), (w / 2, -c_), (w / 2 - c_, 0), (-w / 2 + e, 0), (-w / 2, -e), (-w / 2, -l + a)]
        slab(x, m, f.p, [q for i, q in enumerate(shape) if math.dist(q, shape[i - 1]) > 0.02], 0.42, mat, tone=tone, edge=1.5)
        for u in hooks:
            q = f.p(u * w, RIM + 0.35 - y1, 0.0)
            x.bar(q, q - n * 2.6, 1.0, 0.36, trim, tones=[1.35, 1.35])
            x.bar(q - n * 2.45 + V((0, 0.15, 0)), q - n * 2.45 - V((0, 1.6, 0)), 1.0, 0.36, trim, n, tones=[1.3, 1.1])
            for v in (0.0, -1.1):
                x.bolt(q + f.up * v + n * 0.42, n, raw, 0.4, 0.3, 1.3)

    rust = m["patch"]
    hung(-1.3, 8.2, 0.6, 7.9, 2.5, None, 1.25, (0.0, 1.6, 0.0, 0.0))
    hung(-10.4, 6.4, 1.9, 9.4, -4.0, m["house"], 0.7, (0.0, 0.0, 1.4, 0.0))
    hung(13.4, 5.8, 1.0, 8.6, 3.5, rust, 1.35, (1.1, 0.0, 0.0, 1.8))
    # Before the band, on two struts of angle iron that stand on the foredeck.
    f = Frame((3.95, 6.0, 29.35), (0, 0.13, 1))
    framed(x, lambda u, v, t: f.p(u + 0.03 * v, v + 0.02 * u, t), 3.55, 0.0, 6.1, 2.6, 4.15, 4.8, 0.45, rust, trim, 1.2)
    for u in (-2.5, 2.5):
        x.bar((f.at.x - u, FOREDECK - 0.05, 29.75), f.p(u, 5.4, -0.2), 0.8, 0.8, trim, (0, 0, 1), tones=[1.0, 1.2])
        for v in (0.8, 5.2):
            x.bolt(f.p(u, v, 0.45), f.out, raw, 0.4, 0.32, 1.3)
    # On the shelves: an old door on the right; the belt's spare links over the sill and a plate off a deckhouse on the left.
    f = Frame((-14.35, SHELF_Y, 9.3), (-1, 0.26, 0), (0.26, 1, 0))
    for i in range(6):
        x.box(f.moved(-4.6 + 1.84 * i, 3.1 + RNG.uniform(-0.12, 0.12), -0.2), 1.74, 6.2, 0.5 + RNG.uniform(0, 0.08), m["plank"], 0.08, tone=_mul((0.80, 0.68, 0.56), _off(0.14)))
    for v in (1.2, 5.0):
        x.box(f.moved(0, v, 0.34), 10.8, 0.95, 0.3, trim, 0.1, tone=1.25)
        for u in (-4.6, -0.9, 2.8, 4.7):
            x.bolt(f.p(u, v, 0.62), f.out, raw, 0.34, 0.28, 1.25)
    y, lean = V((-0.2, 0.98, 0)), V((0.98, 0.2, 0))                    # up the leaning strip, and out of it
    for i in range(3):
        o = V((13.75, SHELF_Y + 1.25, 15.4)) + y * long * i
        shoe(x, m, long, lambda a, b, c: o + V((0, 0, a)) + lean * b + y * c, 1.25)
    f = Frame((14.3, SHELF_Y, 1.2), (1, 0.26, 0), (-0.26, 1, 0))
    slab(x, m, f.p, [(-3.6, 0), (3.6, 0), (3.6, 4.2), (2.4, 6.0), (-3.6, 6.0)], 0.42, m["house"], tone=0.78, edge=1.4)
    x.turned(f.p(-0.9, 3.4, 0.42), f.out, [(0, 1.5), (0.25, 1.5), (0.3, 1.1)], trim, 12, (False, False), tones=[1.0, 1.3, 1.1])
    x.turned(f.p(-0.9, 3.4, 0.43), f.out, [(0, 1.15), (0.03, 1.15)], m["hole"], 12, (False, True), caps_tone=(1, 0.4))
    # Tied to the strake before the wheels.
    for s, z, w, y0, turn, mat, tone in ((-1, 19.6, 9.0, -5.2, 2.0, None, 1.2), (-1, -17.5, 6.6, -4.4, -3.0, rust, 1.25), (1, 13.0, 7.4, -4.9, -2.5, rust, 1.3), (1, -19.0, 8.4, -4.6, 2.5, None, 1.25)):
        c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        f = Frame((s * 15.75, 0.75, z), (s, 0, 0), (0, c, k))
        slab(x, m, f.p, [(-w / 2, y0), (w / 2 - 1.2, y0), (w / 2, y0 + 1.2), (w / 2, 0), (-w / 2, 0)], 0.42, mat, tone=tone, edge=1.5)
        for u in (-w * 0.34, w * 0.34):
            q = f.p(u, -0.6, 0.5)
            x.pipe([q, V((q.x + s * 0.3, BELT - 0.6, q.z)), V((s * 15.5, BELT + 0.35, q.z)), V((s * 14.7, SHELF_Y + 0.2, q.z + 0.2))], 0.2, m["rope"], 5, 0.4, tones=[_mul(HEMP, 1.1)] * 2)
    return [x.done()]


def plates(m, h):
    """Fitted plates: the bulwark carried up round the bow to the crew's shoulders, cut low before the driver, breastworks along the shelves to the strongbox's sill, skirts over
    the belts' upper run."""
    x, g = Mould("plates"), bowline(h)
    foot, high, low, (n0, n1), slope = RIM - 0.1, 9.7, 8.05, (0.8, 8.8), 1.3
    top = lambda d: high - (high - low) * min(1.0, max(0.0, min(d - n0 + slope, n1 + slope - d) / slope))
    joints = (-17.0, -11.0, -5.2, n0 - slope, n1 + slope, 17.0)
    ends = (-g.end, *joints, g.end)
    for a, b in zip(ends, ends[1:]):
        for c, d in ((n0 - slope, n0), (n0, n1), (n1, n1 + slope)) if a == n0 - slope else ((a, b),):
            g.plate(x, m, c, d, foot, top, 0.3, 0.9, tone=1.1 * _off(0.05) if a != n0 - slope else 1.1, sheet=(0.3, foot, 24.0) if a == n0 - slope else None)
    for d in joints:
        g.strap(x, m, d, foot, high - 0.1, 0.9, (foot + 1.0, high - 0.9))
        g.seam(x, m, d, foot + 0.6, high - 0.6, 0.9)
    for d in (-g.end + 0.75, g.end - 0.75):
        g.strap(x, m, d, foot, high - 0.1, 0.9, (foot + 1.0, high - 0.9))
    rolled(x, m, g, sorted({*g.stops(-g.end, g.end), n0 - slope, n0, n1, n1 + slope}), top, 0.3, 0.9)
    aprons(x, m)
    skirts(x, m, -3.5)
    return [x.done()]


def heavy(m, h):
    """Heavy plating: the bow walled in from the bulwark's rail to the lid's height and roofed over to the shield, a slit with a hood before the driver, its shutter slid down, and
    one at each side for the ports; plates with slits over the strongbox's sides, the hold's sides raised to the lid's edge, skirts down over the road wheels."""
    x, g, trim = Mould("heavy"), bowline(h), m["trim"]
    foot, sill, brow, head, e0, e1 = RIM - 0.1, 9.0, 11.0, 15.2, 0.3, 0.9
    slit, port = (0.8, 8.4), (18.6, 20.8)
    joints = (-16.9, -11.4, -5.9, -0.5, 9.7, 16.9)
    ends, tile = (-g.end, *joints, g.end), (head - sill) / (ROWS[1] - ROWS[0])
    for a, b in zip(ends, ends[1:]):
        g.plate(x, m, a, b, foot, sill, e0, e1 + 0.1, tone=1.05 * _off(0.05))
        tone, sheet = 1.1 * _off(0.05), (RNG.random(), sill, tile)
        holes = [(c, d, lo, hi) for c, d, lo, hi in ((*slit, sill, brow), (*port, 9.95, 11.35), (-port[1], -port[0], 9.95, 11.35)) if a < c and d < b]
        for c, d, lo, hi in holes:
            pieces = [(a, c, sill, head), (d, b, sill, head), (c, d, hi, head)] + ([(c, d, sill, lo)] if lo > sill else [])
            for p, q, u, v in pieces:
                g.plate(x, m, p, q, u, v, e0, e1, tone=tone, sheet=sheet)
        if not holes:
            g.plate(x, m, a, b, sill, head, e0, e1, tone=tone, sheet=sheet)
    for d in joints:
        g.strap(x, m, d, foot, head, e1 + 0.05, (foot + 1.2, 10.6, head - 1.2))
        g.seam(x, m, d, sill + 0.6, head - 0.7, e1)
    for d in (-g.end + 0.75, g.end - 0.75):
        g.strap(x, m, d, foot, head, e1 + 0.05, (foot + 1.2, head - 1.2))
    n = 38
    for i in range(n):                                    # the upper course riveted on over the lower one
        d = -g.end + 1.0 + (2 * g.end - 2.0) * i / (n - 1)
        if all(abs(d - j) > 1.0 for j in joints) and not slit[0] - 0.6 < d < slit[1] + 0.6:
            on, out = g.at(d)
            stud(x, m, on(sill - 0.4, e1 + 0.1), out)
    rolled(x, m, g, g.stops(-g.end, g.end), head, e0, e1)
    # The hoods; the driver's shutter down between its guides.
    for (a, b), low, up, far in ((slit, sill, brow, 2.1), (port, 9.95, 11.35, 1.3), ((-port[1], -port[0]), 9.95, 11.35, 1.3)):
        a, b = a - 0.35, b + 0.35
        hood = lambda d: [g.at(d)[0](y, e) for y, e in ((up + 1.3, e1 - 0.05), (up + 0.3, e1 + far), (up - 0.08, e1 + far - 0.05), (up + 0.8, e1 - 0.05))]
        x.loft([hood(d) for d in g.stops(a, b)], trim, side=[1.35, 1.5, 0.7, 0.8])
        for d, w in ((a, 0.3), (b, -0.3)):
            x.loft([[g.at(d + q)[0](y, e) for y, e in ((up + 1.2, e1 - 0.05), (up + 0.25, e1 + far - 0.05), (up - 0.3, e1 + far - 0.1), (low - 0.1, e1 + 0.35), (low - 0.1, e1 - 0.05))] for q in (0.0, w)], trim, shade=1.15)
        g.plate(x, m, a, b, low - 0.45, low, e0 - 0.3, e1 + 0.5, trim, 1.1, 1.35)
    for d in (slit[0] - 0.2, slit[1] + 0.2):
        g.strap(x, m, d, foot + 0.25, sill, e1 + 0.2, (), 0.7)
    g.plate(x, m, slit[0] + 0.1, slit[1] - 0.1, foot + 0.3, sill - 0.5, e1 + 0.12, e1 + 0.5, m["house"], 0.8)
    on, out = g.at((slit[0] + slit[1]) / 2)
    x.pipe([on(7.4, e1 + 0.45), on(7.4, e1 + 0.95), on(8.0, e1 + 0.95), on(8.0, e1 + 0.45)][::-1], 0.18, m["raw"], 5, 0.2)
    # The roof from the wall back to the shield's round corners, a notch in it for the band's shutter.
    y, back, half = LID_TOP - 0.3, 28.9, 6.9
    flat = lambda pts: x.face(pts, m["hull"], [(p[0] / 26, ROWS[0] + 0.01 + (p[2] - 24.4) / 48) for p in pts], _mul(BROWN, 1.05), (0, 1, 0))
    edge = [g.at(d)[0](y, e0 + 0.05) for d in g.stops(-g.end, g.end)]
    x.new()
    x.shift = (0.37, 0.0)
    for p, q in zip(edge, edge[1:]):
        if min(p.z, q.z) < back < max(p.z, q.z):              # the plate that crosses the notch's line
            c = p.lerp(q, (back - p.z) / (q.z - p.z))
            p, q = (c, q) if q.z > p.z else (p, c)
        if min(p.z, q.z) >= back - 0.01:
            flat([(p.x, y, p.z), (q.x, y, q.z), (q.x, y, back), (p.x, y, back)])
    inner = lambda z: half if z > 27.3 else SHIELD_HALF - ROUND + math.sqrt((ROUND + 0.95) ** 2 - (z - FRONT + ROUND) ** 2)
    for s in (-1, 1):
        reach = lambda z: h.plan.half(z) + h.out(z, RIM) + e0 + 0.05
        zs = (24.5, 25.4, 26.3, 27.29, 27.31, back)
        for a, b in zip(zs, zs[1:]):
            flat([(s * inner(a), y, a), (s * reach(a), y, a), (s * reach(b), y, b), (s * inner(b), y, b)])
        x.bar((s * half, y + 0.12, 27.2), (s * half, y + 0.12, g.at(0)[0](0, e0).z - 0.9), 1.4, 0.42, trim, tones=[1.3, 1.3])
        x.bar((s * 10.3, y - 0.2, 24.5), (s * (reach(24.5) + 0.1), y - 0.2, 24.5), 0.6, 0.8, trim, tones=[1.2, 1.2])
    x.bar((-half, y - 0.1, back), (half, y - 0.1, back), 0.9, 0.9, trim, tones=[1.35, 1.35])
    x.bar((0, y + 0.12, back + 0.4), (0, y + 0.12, g.at(0)[0](0, e0).z), 1.4, 0.42, trim, tones=[1.3, 1.3])
    # The strongbox's sides: the breastworks and, hung from the lid's edge down over the sill, two long plates with a slit each.
    aprons(x, m)
    for s in (-1, 1):
        for a, b in ((STEP + 1.5, 8.4), (10.2, HOUSE - 1.1)):
            f = Frame((s * (LID_HALF + 0.05), 8.45, (a + b) / 2), (s, 0, 0), (0, 1, 0))
            framed(x, f.p, (b - a) / 2, 0.0, 3.9, (b - a) / 2 - 1.9, 1.75, 2.3, 0.45, m["hull"], trim, 1.1, True)
            for u in (-(b - a) / 2 + 1.6, (b - a) / 2 - 1.6):
                x.box(f.moved(u, 2.75, 0.42), 1.1, 1.9, 0.32, trim, 0.1, (False, True), tone=1.25)
                x.turned(f.p(u - 0.7, 3.95, 0.3), f.across, [(0, 0.42), (1.4, 0.42)], trim, 8, tones=[1.25, 1.25])
    # The hold's sides, open at the gate.
    u, gate, top = upright(h, STEP - 1.4), 7.3, 11.3
    for s in (-1, 1):
        for a, b in zip((gate, *JOINTS), (*JOINTS, u.end)):
            u.plate(x, m, *sorted((s * a, s * b)), foot, top, e0, e1, tone=1.1 * _off(0.05))
        for d in JOINTS:
            u.strap(x, m, s * d, foot, top, e1, (foot + 1.0, top - 0.9))
            u.seam(x, m, s * d, foot + 0.6, top - 0.6, e1)
        rolled(x, m, u, u.stops(*sorted((s * (gate - 0.3), s * u.end))), top, e0, e1)
        on, n = u.at(s * gate)
        x.bar(on(foot, 0.6), on(top + 0.75, 0.6), 1.3, 1.5, trim, n, tones=[1.1, 1.35])
    skirts(x, m, -7.1)
    return [x.done()]
