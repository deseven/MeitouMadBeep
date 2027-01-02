"""The Furnace's armour: scrap with a cabin, plates, heavy plates."""
import math

from kits import dieselkit as wk
from kits.dieselkit import _dir, _off, Frame, Mould
from vehicles.furnace.form import BARREL, BRACKETS, CAB_X, CHEST, PIPE_X, RIM, SEATS, V, WAIST, apart, dish, ringed


def laid(x, put, w, h, mat, thick=0.5, r=1.0, turn=0.0, tone=1.0, bolts=(0, 0), bolt=None):
    """A plate with round corners on a surface, whose points put(u, v, lift) gives; turn tilts it there; bolts: how many along its width and its height,
    round its edge (of the material bolt, or rivets of its own)."""
    c, s, q = math.cos(turn), math.sin(turn), 1 / mat["tile"]
    at = lambda u, v, e: V(put(u * c - v * s, u * s + v * c, e))
    nu, mid = max(2, math.ceil(w / 3.0)), max(1, math.ceil((h - 2 * r) / 3.0))
    corner = [(r * (1 - math.cos(t)), r * (1 - math.sin(t))) for t in (0.0, 0.52, 1.05, math.pi / 2)]
    rows = [(-h / 2 + a, b) for a, b in corner] + [(-h / 2 + r + (h - 2 * r) * k / mid, 0.0) for k in range(1, mid)] + [(h / 2 - a, b) for a, b in corner[::-1]]
    flat_ = lambda inset: [[((w / 2 - inset - b * (1 - inset / r)) * (2 * i / nu - 1), v * (1 - 2 * inset / h)) for i in range(nu + 1)] for v, b in rows]
    loop = lambda g: g[0] + [row[-1] for row in g[1:]] + g[-1][-2::-1] + [row[0] for row in g[-2:0:-1]]
    outer, inner = flat_(0.0), flat_(0.15)
    x.loft([[at(u, v, e) for u, v in loop(g)] for g, e in ((outer, 0.0), (outer, thick - 0.16), (inner, thick))], mat, (False, False), tones=[0.85, 1.25, 1.2], shade=tone)
    x.new()
    for g, e, k in ((inner, thick, 1), (outer, 0.0, -1)):
        for ra, rb in zip(g, g[1:]):
            for i in range(nu):
                uv = (ra[i], ra[i + 1], rb[i + 1], rb[i])
                pts = [at(u, v, e) for u, v in uv]
                n = (at(*uv[0], e + 1) - pts[0]) * k
                x.face(pts, mat, [(u * q, v * q) for u, v in uv], [wk._wear(p, n) * tone for p in pts] if k > 0 else 0.7 * tone, n)
    spots = [(-w / 2 + 0.85 + (w - 1.7) * i / max(1, bolts[0] - 1), t * (h / 2 - 0.85)) for i in range(bolts[0]) for t in (-1, 1)]
    spots += [(t * (w / 2 - 0.85), -h / 2 + 0.85 + (h - 1.7) * i / (bolts[1] - 1)) for i in range(1, bolts[1] - 1) for t in (-1, 1)]
    for u, v in spots:
        p = at(u, v, thick)
        n = (at(u, v, thick + 1) - p).normalized()
        if bolt:
            x.bolt(p - n * 0.05, n, bolt, 0.42, 0.42)
        else:
            x.rivet(p, n, mat, tone=1.3 * tone)


def slab(x, points, out, thick, mat, tone=1.0, bevel=0.18, rivets=()):
    """A plate cut to an outline of game points, thick towards out; rivets: the edges (by their first corner) that have a line of them."""
    pts, o = [V(p) for p in points], _dir(out)
    c = sum(pts, V((0, 0, 0))) / len(pts)
    x.loft([pts, [p + o * (thick - bevel) for p in pts], [p + o * thick + (c - p).normalized() * bevel * 1.4 for p in pts]], mat, tones=[0.85, 1.25, 1.1], shade=tone)
    for i in rivets:
        a, b = pts[i], pts[(i + 1) % len(pts)]
        d, l = (b - a).normalized(), (b - a).length
        inward = o.cross(d) * (1 if o.cross(d).dot(c - a) > 0 else -1)
        n = max(2, round((l - 1.6) / 1.9) + 1)
        for k in range(n):
            x.rivet(a + d * (0.8 + (l - 1.6) * k / (n - 1)) + inward * 0.75 + o * thick, o, mat, tone=1.3 * tone)


def on_barrel(z, a, lift):
    """Where a plate laid on the barrel round (z, angle) has its points: u along it, v round it."""
    w = BARREL.station(z)[0]
    return lambda u, v, e: BARREL.at(z + u, a + math.degrees(v / w), lift + e)


def on_side(s, at_x, y, z, lean=0.0):
    """The same for an upright plate on a side: u along the vehicle, v up; lean: how far in it goes a unit of height."""
    return lambda u, v, e: V((s * (at_x + e - lean * v), y + v, z + u))


def hook(x, m, s, z, reach, low):
    """A flat iron hook over the lip of the board above the hind wheels, down to low at reach."""
    path = [(12.95, 4.55), (13.0, 5.45), (13.9, 5.5), (reach, 5.1), (reach, low)]
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        x.bar((s * xa, ya, z), (s * xb, yb, z), 0.28, 0.9, m["frame"], (0, 0, 1))


def armour_scrap(m, lid, grey):
    """Loose plates, no two alike: on the flanks, before the crew's sides (an old boiler's lid before the driver) and the driver's face, and hung on hooks
    over the hind wheels."""
    x, black, raw = Mould("scrap"), m["paint"], m["raw"]
    for z, a, w, h, mat, turn in ((19.2, 12, 5.2, 8.0, black, 0.05), (26.0, 1.5, 7.2, 5.2, grey, -0.05), (19.1, 164, 5.0, 9.4, grey, -0.05), (25.7, 176, 7.6, 5.4, black, 0.06)):
        laid(x, on_barrel(z, a, 1.0), w, h, mat, 0.5, 1.0, turn, _off(0.1), (2, 2), raw)
        for u in (-w / 2 + 0.85, w / 2 - 0.85):      # its stand-offs
            for v in (-h / 2 + 0.85, h / 2 - 0.85):
                q = (z + u * math.cos(turn) - v * math.sin(turn), a + math.degrees((v * math.cos(turn) + u * math.sin(turn)) / BARREL.station(z)[0]))
                x.turned(BARREL.at(*q, 0.0), BARREL.normal(*q), [(0, 0.45), (1.05, 0.45)], m["frame"], 6, (False, False))
    # The crew's right side: the lid, bolted to the roof's post by two irons.
    at = V((-10.55, 16.0, 0.75))
    x.turned(at, "-x", [(-0.35, 3.0), (-0.35, 3.35), (0.25, 3.35), (0.4, 3.2), (0.4, 2.7)], m["iron"], 28, (False, False), tones=[0.7, 0.9, 1.2, 1.2, 1.0])
    x.new().face([at + V((0.3, math.sin(a) * 3.1, math.cos(a) * 3.1)) for a in (math.tau * i / 28 for i in range(28))], m["iron"], None, 0.7, (1, 0, 0))
    dish(x, at, (0, 0, 1), [(0.3, 2.85), (0.75, 2.6), (1.1, 2.0), (1.1, 1.7), (1.35, 1.45), (1.5, 0.7)], lid, [0.8, 1.15, 1.1, 0.85, 1.1, 1.0], (0.3, 0.62), 28)
    for y in (14.4, 17.7):
        x.bar((-10.0, y, -3.4), (-10.0, y, 2.6), 0.9, 0.35, m["frame"], (1, 0, 0))
        x.bolt((-10.2, y, -2.85), "-x", raw, 0.42)
    # Its left side: a plate on two irons.
    laid(x, on_side(1, 10.25, 16.3, 1.5), 7.4, 6.2, grey, 0.5, 1.0, 0.05, 0.9, (2, 2), raw)
    for y in (14.6, 18.0):
        x.bar((10.0, y, -3.4), (10.0, y, 4.2), 0.9, 0.35, m["frame"], (1, 0, 0))
        x.bolt((10.2, y, -2.85), "+x", raw, 0.42)
    # Before the driver: a plate with a slit, on two stays off the barrel's end.
    lean = math.radians(9)
    f = Frame((-6.0, 21.2, 8.15), (0, math.sin(lean), math.cos(lean)), (0, math.cos(lean), -math.sin(lean)))
    laid(x, lambda u, v, e: f.p(u, v, e), 6.4, 5.6, black, 0.45, 1.0, 0.03, 1.1, (2, 2), raw)
    wk._visor(x, m, f.moved(v=1.2, w=0.1), 3.6, 1.0, 1.5, m["iron"], False)
    for u in (-2.2, 2.0):
        x.bar((-6.0 + u, 15.4 if u < 0 else 17.0, 8.35), f.p(u, 0.4, -0.1), 0.8, 0.35, m["frame"], (0, 0, 1))
    # Over the hind wheels.
    for s, z, y, w, h, mat, turn in ((1, -8.9, 1.3, 7.0, 5.6, black, 0.05), (1, -20.6, 1.0, 7.8, 5.0, grey, -0.05), (-1, -9.3, 1.2, 7.6, 5.2, grey, -0.05), (-1, -20.8, 1.2, 6.8, 6.0, black, 0.06)):
        laid(x, on_side(s, 14.95, y, z), w, h, mat, 0.45, 0.9, turn, _off(0.1))
        for u in (-w * 0.3, w * 0.3):
            hook(x, m, s, z + u, 14.86, y + h / 2 - 1.6)
            x.bolt((s * 15.35, y + h / 2 - 1.1, z + u), (s, 0, 0), raw, 0.42)
    return [x.done()]


def cabin(x, m, mat, door, t, brow):
    """The crew closed in: plates t thick from the barrel's shoulders and the tub's rim up to the roof, a visor before each of the three, one a side and one
    behind, the door (of the material door) over the ladder; a pipe up every corner."""
    w, raw = CAB_X, m["raw"]
    side = lambda s, points: [(s * w, y, z) for z, y in points]
    slab(x, side(1, [(-3.9, 12.1), (3.6, 12.1), (5.5, 13.1), (7.0, 15.4), (8.0, 18.2), (8.0, 19.2), (6.2, 26.4), (-3.9, 24.5)]), "+x", t, mat, 1.0, rivets=(0, 5, 7))
    slab(x, side(-1, [(-3.9, 12.3), (1.8, 12.3), (1.8, 25.5), (-3.9, 24.5)]), "-x", t, mat, 0.95, rivets=(1, 3))
    slab(x, side(-1, [(6.55, 10.6), (7.3, 12.3), (8.0, 14.6), (8.0, 19.2), (6.55, 24.7)]), "-x", t, mat)
    slab(x, side(-1, [(3.4, 9.95), (6.3, 9.95), (6.3, 12.2), (3.4, 12.2)]), "-x", t, mat)
    # The door: hinged behind, a handle ahead.
    laid(x, on_side(-1, w, 19.0, 4.2), 4.4, 13.0, door, t, 0.9)
    for y in (14.6, 23.6):
        x.turned((-w - t - 0.1, y - 0.8, 1.95), "+y", [(0, 0.4), (1.6, 0.4)], raw, 7)
        x.bar((-w - t, y, 2.0), (-w - t, y, 4.4), 0.9, 0.3, m["iron"], (1, 0, 0))
    x.pipe([(-w - t, 16.2, 5.6), (-w - t - 0.8, 16.4, 5.6), (-w - t - 0.8, 18.6, 5.6), (-w - t, 18.8, 5.6)], 0.24, raw, 6, 0.4)
    # Ahead: round the barrel's shoulders, then leaning back to the roof's edge.
    half, _, y1, n, _ = BARREL.station(8.0)
    half += 0.3
    foot = lambda px: max(12.4, WAIST + (y1 - WAIST + 0.3) * max(0.0, 1 - (abs(px) / half) ** n) ** (1 / n))
    xs = [-w, -9.9, -9.3, -8.4, -7.2, -5.6, -3.6, -1.4, 1.4, 3.6, 5.6, 7.2, 8.4, 9.3, 9.9, w]
    x.loft([[V((px, py, pz)) for py, pz in ((foot(px), 8.05), (19.25, 8.05), (19.25, 8.05 + t), (foot(px), 8.05 + t))] for px in xs], mat, side=[0.7, 1.0, 1.0, 1.2])
    lean = math.atan2(1.8, 7.2)
    out, along = V((0, math.sin(lean), math.cos(lean))), V((0, math.cos(lean), -math.sin(lean)))
    slab(x, [(-w, 19.2, 8.0), (w, 19.2, 8.0), (w, 26.4, 6.2), (-w, 26.4, 6.2)], out, t, mat, 1.05, rivets=(0, 2))
    for sx in SEATS:
        wk._visor(x, m, Frame(V((sx, 22.5, 7.18)) + out * (t - 0.35), out, along), 3.3, 1.0, brow, m["iron"])
    wk._visor(x, m, Frame((w + t - 0.35, 22.0, 1.4), "+x"), 3.4, 1.0, brow, m["iron"])
    wk._visor(x, m, Frame((-w - t + 0.35, 22.0, 4.2), "-x"), 2.2, 1.0, brow, m["iron"])
    wk._visor(x, m, Frame((-w - t + 0.35, 21.6, -1.2), "-x"), 2.4, 1.0, brow, m["iron"])
    x.box(Frame((0, 26.1, 5.25), "+y", "+z"), 2 * w, 2.3, 0.32, mat, 0.1)      # from its top back under the roof's edge
    slab(x, [(w, 21.1, -3.45), (-w, 21.1, -3.45), (-w, 24.6, -3.45), (w, 24.6, -3.45)], "-z", t, mat, rivets=(1, 3))
    wk._visor(x, m, Frame((0, 22.7, -3.45 - t + 0.35), "-z"), 5.0, 0.9, brow * 0.8, m["iron"])
    r = 0.42 + t * 0.25
    for sx in (-1, 1):
        e = sx * (w + t * 0.5)
        x.pipe([(e, 12.23 if sx < 0 else 12.3, -3.7 - t * 0.3), (e, 24.5, -3.7 - t * 0.3)], r, m["frame"], 8)      # a little below the plate's foot
        x.pipe([(e, 14.8 if sx < 0 else 16.8, 8.0 + t * 0.4), (e, 19.3, 8.0 + t * 0.4), (e, 26.5, 6.15 + t * 0.4)], r, m["frame"], 8, 0.8, 1)


def arms(x, m, to):
    """What the plate before the steam engine hangs on, out to it at to: an arm over the engine from the girder, one from the end of each bracket under it."""
    x.bar((-5.8, -0.85, BRACKETS[0]), (to, -0.85, BRACKETS[0]), 0.6, 0.6, m["frame"])
    for z, e in zip(BRACKETS, (-0.4, -1.1)):
        x.bar((-11.6, -5.05, z), (to, -3.0, z + e), 0.6, 0.5, m["frame"])


def armour_plates(m, lid, grey):
    """Fitted plates: the crew closed in, a second skin on the barrel's flanks, cheeks on the boards over the front wheels, skirts over the hind ones, a
    plate before the feed tank and one before the steam engine. The door over the ladder is off another machine."""
    x, black, raw = Mould("plates"), m["paint"], m["raw"]
    cabin(x, m, black, lid, 0.5, 1.7)
    for z, a, w, h in ((18.95, 11, 4.9, 8.4), (25.95, 2, 7.7, 5.4), (18.95, 163, 4.9, 10.4), (25.95, 178, 7.7, 5.4)):
        laid(x, on_barrel(z, a, 0.4), w, h, black, 0.6, 1.1, 0.0, _off(0.05), (2, max(3, round(h / 2))))
    for s in (-1, 1):
        laid(x, on_side(s, 13.3, 6.9, 22.0, 0.14), 13.2, 4.8, black, 0.5, 1.5, 0.0, 1.0, (7, 2))
        for i, (z, w) in enumerate(((-10.35, 10.7), (-21.4, 11.0))):
            laid(x, on_side(s, 14.9, 0.5, z), w, 8.6, grey if (i == 0) == (s > 0) else black, 0.5, 2.2, 0.0, _off(0.06), (5, 2))
        for z in (-6.6, -15.0, -16.7, -25.4):
            x.bar((s * 13.4, 4.9, z), (s * 15.0, 4.2, z), 1.0, 0.45, m["frame"], (0, 1, 0))
            x.bolt((s * 15.4, 3.6, z), (s, 0, 0), raw, 0.45)
    laid(x, on_side(1, 13.05, 1.0, 11.25), 5.4, 9.0, black, 0.5, 1.2, 0.0, 1.1, (2, 4))
    laid(x, on_side(-1, 14.3, -0.7, 9.6), 6.4, 7.0, grey, 0.5, 1.6, 0.0, 1.0, (2, 3), raw)
    with apart(24):
        arms(x, m, -14.35)
    return [x.done()]


def armour_heavy(m, lid, grey):
    """Closed round: the crew's place in plate twice as thick under a roof of plate, a second ring round the barrel's nose, open before the pale door,
    casings on the flanks and over the pipe, sponsons on the front boards, walls along the bed and skirts below them; a plough under the bumper."""
    x, black, iron, dark = Mould("heavy"), m["paint"], m["iron"], m["frame"]
    cabin(x, m, black, lid, 1.0, 2.5)
    # The roof, on the sheets and the tarp, a hatch in it.
    lift = lambda z: 24.6 + 2.1 * (z + 6.0) / 10.9 + 1.35
    top = lambda u, v, e: V((0.5 + u, lift(-0.2 + v) + e, -0.2 + v))
    edge = [(0.0, -7.0), (10.6, -7.0), (12.0, -6.4), (12.6, -5.0), (12.6, 5.0), (12.0, 6.4), (10.6, 7.0), (0.0, 7.0), (-10.6, 7.0), (-12.0, 6.4), (-12.6, 5.0), (-12.6, -5.0), (-12.0, -6.4), (-10.6, -7.0)]
    brim = lambda k, e: [top(u * k, v * (1 - (1 - k) * 1.8), e) for u, v in edge]
    x.loft([brim(0.955, -2.0), brim(1.0, -2.0), brim(1.0, 0.45), brim(0.985, 0.8), brim(0.955, 0.95)], black, (False, True), tones=[0.7, 1.15, 1.2, 1.3, 1.05])
    x.loft([brim(0.955, -2.0), brim(0.955, -0.2)], black, (False, True), shade=0.6)
    for u, v in [(u, v) for u in (-10.4, -5.2, 0.0, 5.2, 10.4) for v in (-5.6, 5.6)] + [(-11.0, 0.0), (11.0, 0.0)]:
        x.bolt(top(u, v, 0.9), "+y", dark, 0.5, 0.42)
    c = top(-5.6, 0.4, 0.8)
    x.turned(c, (0, 1, -0.19), [(0, 2.7), (0.4, 2.7), (0.45, 2.45), (0.75, 2.45), (1.0, 2.1), (1.1, 1.2)], iron, 16, (False, True), tones=[0.8, 1.15, 0.9, 1.1, 1.2, 1.1])
    for u in (-0.9, 0.9):
        x.bar(c + V((u, 0.5, -2.9)), c + V((u, 1.3, -0.4)), 0.6, 0.45, m["frame"])
    # The second ring round the nose, outside the hood; its lower ends come down to the bumper.
    rings = []
    for a in range(-20, 201, 10):
        k = 1 - (abs(a - 90) / 110) ** 2.6
        front, inner = 34.8 + 1.7 * k, 1.05 if 12 < a < 168 else 0.35
        p = lambda z, e: V(BARREL.at(min(z, RIM), a)) + V(BARREL.normal(RIM, a)) * e + V((0, 0, max(0.0, z - RIM)))
        rings.append([p(25.6, inner + 0.1), p(25.6, 2.0), p(26.1, 2.3), p(30.2, 2.4), p(front - 0.6, 2.5), p(front, 2.1), p(front, 1.35), p(front - 0.6, inner + 0.05), p(30.2, inner + 0.05)])
    x.loft(rings, black, side=[0.8, 1.2, 1.05, 1.05, 1.25, 1.35, 1.2, 0.6, 0.5], caps_tone=(1.2, 1.2))
    for a in range(-15, 196, 10):
        for z in (26.7, 27.7):
            x.rivet(BARREL.at(z, a, 2.32), BARREL.normal(z, a), black, tone=1.3)
    for a in (55, 125):                             # its lifting eyes
        q, n = V(BARREL.at(29.5, a, 2.3)), BARREL.normal(29.5, a)
        ringed(x, q + n * 0.7, (0, 0, 1), 0.8, 0.26, dark, 6, 10)
    for s in (-1, 1):
        slab(x, [(s * 11.35, 5.6, 29.7), (s * 11.35, 5.6, 34.7), (s * 11.35, -1.2, 34.7), (s * 11.35, -2.9, 33.4), (s * 11.35, -2.9, 29.7)], (s, 0, 0), 0.9, black, rivets=(1, 4))
    # The flanks: casings on bolts.
    for z, a, w, h in ((20.8, 11, 8.9, 7.6), (20.8, 146, 8.9, 16.8), (11.6, 42, 5.0, 8.0)):
        laid(x, on_barrel(z, a, 1.0), w, h, black, 1.0, 1.5, 0.0, _off(0.05), (4 if w > 6 else 2, max(3, round(h / 2.4))), dark)
    # The pipe's guard, in two shells.
    for y0, y1 in ((3.4, 7.5), (8.1, 12.4)):
        arc = [math.radians(q) for q in range(72, 289, 18)]
        ring = lambda y, r: [V((PIPE_X + math.cos(q) * r, y, CHEST[1] + math.sin(q) * r)) for q in arc]
        x.loft([ring(y, 2.45) + ring(y, r)[::-1] for y, r in ((y0, 2.95), (y1 - 0.3, 2.95), (y1, 2.7))], black, tones=[0.9, 1.1, 1.25])
        x.loft([ring(y1 - 0.9, 1.3) + ring(y1 - 0.9, 2.6)[::-1], ring(y1 - 0.4, 1.3) + ring(y1 - 0.4, 2.6)[::-1]], iron, tones=[0.8, 1.0])
        for q in range(108, 253, 36):
            for y in (y0 + 0.8, y1 - 0.8):
                d = V((math.cos(math.radians(q)), 0, math.sin(math.radians(q))))
                x.rivet(V((PIPE_X, y, CHEST[1])) + d * 2.95, d, black, tone=1.3)
    laid(x, on_side(-1, 14.4, -1.0, 9.7), 7.0, 8.0, black, 0.9, 1.6, 0.0, 1.0, (3, 3), dark)
    with apart(24):
        arms(x, m, -14.45)
    laid(x, on_side(1, 13.1, 0.8, 11.25), 5.6, 10.6, black, 0.9, 1.4, 0.0, 1.1, (2, 4), dark)
    for s in (-1, 1):
        # The sponson on the front board, closed at its ends.
        laid(x, on_side(s, 14.0, 7.5, 22.0, 0.24), 14.2, 6.6, black, 0.9, 1.4, 0.0, 1.0, (4, 2), dark)
        for z, way in ((15.4, -1), (28.6, 1)):
            slab(x, [(s * 10.6, 5.2, z), (s * 14.5, 4.6, z), (s * 13.3, 10.2, z), (s * 11.4, 10.2, z)], (0, 0, way), 0.6, black)
        # The bed's wall, on the board's lip, and the skirts hung under it.
        laid(x, on_side(s, 14.0, 7.3, -17.7), 25.0, 5.8, black, 0.9, 1.3, 0.0, 1.0, (7, 2), dark)
        for z in (-6.8, -17.7, -28.6):
            x.bar((s * 13.4, 4.9, z), (s * 14.4, 5.6, z), 1.4, 0.8, m["frame"], (0, 1, 0))
        for i in range(4):
            z = -8.3 - 6.25 * i
            laid(x, on_side(s, 14.95, -0.6, z), 5.95, 9.6, grey if i % 2 else black, 0.6, 1.3, 0.0, _off(0.07), (2, 2), dark)
            for u in (-1.7, 1.7):
                x.turned((s * 15.3, 4.35, z + u - 0.7), "+z", [(0, 0.45), (1.4, 0.45)], m["frame"], 7)
    # The barrel's rear end, either side of the fire door.
    for s in (-1, 1):
        slab(x, [(s * 5.6, 5.3, -4.25), (s * 9.5, 5.3, -4.25), (s * 9.5, 11.0, -4.25), (s * 7.6, 15.0, -4.25), (s * 5.6, 15.6, -4.25)], "-z", 0.7, black, rivets=(1,))
    # The plough.
    shape = ((-2.75, 34.2), (-4.4, 33.2), (-5.9, 31.6), (-6.2, 31.9), (-4.7, 33.7), (-2.9, 35.0))
    x.loft([[V((px, y, z - dz)) for y, z in shape] for px, dz in ((-10.6, 1.6), (-8.0, 0.5), (0.0, 0.0), (8.0, 0.5), (10.6, 1.6))], black, side=[0.7, 0.7, 1.25, 1.1, 1.1, 1.0])
    for px in (-6.5, 6.5):
        x.bar((px, -2.6, 33.4), (px, -5.0, 32.4), 1.0, 0.8, m["frame"], (1, 0, 0))
    return [x.done()]
