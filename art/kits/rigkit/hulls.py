"""What goes round a vehicle: hulls, guards, sheets, blades and marks."""
import math

from common import formkit as fk
from kits.mouldkit import V, _dir
from kits.rigkit.base import PITCH, RNG, _off, Mould
from kits.rigkit.bodies import _hoop, _Round
from kits.rigkit.decks import deck


def sheet(name, m, corners, sag=0.9, lace=True, patch=True, seed=1, mat=None):
    """A windbreak of oily canvas between four game corners (in order round), laced to whatever stands there: a rope end through its hem every two and a half units."""
    c = [V(p) for p in corners]
    parts = [fk.canvas(name, corners, mat or m["canvas"], sag, 0.16, 7, 0.4, 0.0, seed)]
    x, mid = Mould(f"{name}_laces"), sum(c, V((0, 0, 0))) / 4
    n = (c[1] - c[0]).cross(c[3] - c[0]).normalized()
    if lace:
        for a, b in zip(c, c[1:] + c[:1]):
            k = max(2, round((b - a).length / 2.6))
            for i in range(k):
                p = a.lerp(b, i / k)
                o = (p - mid).normalized()
                x.bar(p - o * 0.6 + n * 0.16, p + o * 0.5 + n * RNG.uniform(-0.1, 0.1), 0.26, 0.2, m["rope"], n, tones=[0.8, 0.7])
    if patch:
        e, f = (c[1] - c[0]) * 0.13, (c[3] - c[0]) * 0.13
        p = c[0].lerp(c[2], 0.36)
        for w in (0.3, -0.3):
            x.new().face([p + e * u + f * v + n * w - V((0, sag * 0.86, 0)) for u, v in ((-1, -1), (1.1, -0.9), (0.9, 1), (-1, 1.1))], m["hide"], None, 0.9, n * w)
    return parts + ([x.done()] if x.faces else [])


def guard(name, m, at, radius, width, a0=14.0, a1=166.0, mat=None, stay=None):
    """The mudguard: a length of corrugated sheet bent round the wheel whose middle is at (its axle across); radius: its inner side over the tread; a0..a1: from where to
    where, degrees from ahead over the top; stay: the x of the body's side, to which two flat bars run."""
    x, at, mat = Mould(name), V(at), mat or m["sheet"]
    n, k = max(5, round((a1 - a0) / 15)), max(4, round(width / 1.5) * 2)
    us, thick, tile = [-width / 2 + width * i / k for i in range(k + 1)], 0.16, 1 / mat["tile"]
    q = lambda a, u, e: at + V((u, math.sin(math.radians(a)) * (radius + e), math.cos(math.radians(a)) * (radius + e)))
    turns = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
    lift = lambda i: 0.34 if i % 2 else 0.0
    x.new()
    for a, b in zip(turns, turns[1:]):
        o = q((a + b) / 2, 0, 0) - at
        for i in range(k):
            uv = [(us[j] * tile, c * radius * 0.01745 * tile) for j, c in ((i, a), (i + 1, a), (i + 1, b), (i, b))]
            for e, way in ((thick, 1), (0.0, -1)):
                x.face([q(a, us[i], lift(i) + e), q(a, us[i + 1], lift(i + 1) + e), q(b, us[i + 1], lift(i + 1) + e), q(b, us[i], lift(i) + e)], mat, uv, [(1.2 if (j % 2 == 1) == (way > 0) else 0.65) for j in (i, i + 1, i + 1, i)], o * way)
        for i, way in ((0, -1), (k, 1)):
            x.face([q(a, us[i], lift(i)), q(b, us[i], lift(i)), q(b, us[i], lift(i) + thick), q(a, us[i], lift(i) + thick)], mat, None, 1.4, (way, 0, 0))
    for a, way in ((a0, -1), (a1, 1)):
        o = (q(a + 1, 0, 0) - q(a, 0, 0)) * way
        for i in range(k):
            x.face([q(a, us[i], lift(i)), q(a, us[i + 1], lift(i + 1)), q(a, us[i + 1], lift(i + 1) + thick), q(a, us[i], lift(i) + thick)], mat, None, 1.4, o)
    for f in (0.24, 0.76):                                                   # two straps over it, and the bars to the body
        a = a0 + (a1 - a0) * f
        o = (q(a, 0, 0) - at).normalized()
        x.bar(q(a, -width / 2 - 0.15, 0.68), q(a, width / 2 + 0.15, 0.68), 0.9, 0.26, m["frame"], o, tones=[1.3, 1.3])
        for u in (-0.36, 0.36):
            x.rivet(q(a, u * width, 0.8), o, m["raw"], 0.3, 1.1)
        if stay is not None:
            way = math.copysign(1, stay - at.x)
            p = q(a, way * width * 0.5, 0.6)
            x.bar(p - V((way * 0.6, 0, 0)), V((stay + way * 0.3, p.y - 0.5, p.z)), 0.8, 0.5, m["frame"], o, tones=[1.1, 1.0])
    return [x.done()]


def hull(name, m, sections, bow="cone", stern="dome", deck_y=None, mat=None, tar=True, pipes=2, ties=None, grate=True, rail_=None):
    """A boat's body of two fat closed pipes (pipes=1: a single one) from the stern forward, tied together by cross beams under a deck of gratings. sections, as in the
    other kits: [(z, half width, keel y, gunwale y)]; a pipe is as thick as the hull is deep there. The belly is tarred (tar). bow and stern: "cone" (a nose
    drawn up, reaching about 2.2 of its radius further), "dome", "flat" (a blind flange), None. deck_y: the gratings' top (default 1.9 over the pipes); ties: how many
    cross beams; grate=False leaves the floor out."""
    st = sorted(tuple(s[:4]) for s in sections)
    mat, parts, centres = mat or m["paint"], [], []
    z0, z1 = st[0][0], st[-1][0]
    sides = 16
    for way in ((-1, 1) if pipes == 2 else (0,)):
        x = Mould(f"{name}_pipe{way}")
        spots = []
        for z, half, keel, top in st:
            r = (top - keel) / 2
            spots.append((z, way * (half - r), (keel + top) / 2, r))
        if len(spots) == 2:
            a, b = spots
            spots = [a, tuple((p + q) / 2 for p, q in zip(a, b)), b]
        first = 0
        z, cx, cy, r = spots[0]
        if stern == "dome":
            spots = [(z - e * r, cx, cy + f * r, k * r) for e, k, f in ((0.62, 0.24, 0.06), (0.52, 0.6, 0.05), (0.32, 0.88, 0.02))] + spots
            first = 3
        z, cx, cy, r = spots[-1]
        if bow == "cone":
            spots += [(z + e * r, cx, cy + f * r, k * r) for e, k, f in ((0.8, 0.9, 0.09), (1.5, 0.64, 0.33), (2.0, 0.32, 0.62), (2.2, 0.16, 0.76))]
        elif bow == "dome":
            spots += [(z + e * r, cx, cy + f * r, k * r) for e, k, f in ((0.32, 0.88, 0.02), (0.52, 0.6, 0.05), (0.62, 0.24, 0.06))]
        rings = [[V((cx_ + math.sin(math.tau * i / sides) * r_, cy_ + math.cos(math.tau * i / sides) * r_, z_)) for i in range(sides)] for z_, cx_, cy_, r_ in spots]
        big = max(s[3] for s in spots)
        zs, off = [s[0] for s in spots], RNG.random()

        def places(u, v, zs=zs, off=off):
            j = min(len(zs) - 2, max(0, int(v)))
            t = (u % sides) / sides
            return off + (zs[j] + (zs[j + 1] - zs[j]) * (v - j)) / 24, 0.9 - (t if t <= 0.5 else 1 - t) * 1.72
        g = _Round(rings, places, [1.0] * len(rings))
        runs = []
        for i in range(2):
            v0 = first + 0.3 + i * (len(st) - 1 or 1) * 0.8 + RNG.uniform(0, 0.3)
            force = [max(0.0, 1 - min(j, sides - j) / RNG.randint(3, 6)) for j in range(sides)]
            runs.append(("u", v0, 0.05, force))
        g.wall(x, mat, runs, (range(sides // 2 - 4, sides // 2 + 4), m["oil"]) if tar else None)
        for q, k in ((0, stern), (-1, bow)):
            f = -1 if q == 0 else 1
            z, cx_, cy_, r_ = spots[q]
            if k in ("dome", "cone"):
                x.new().face(rings[q], mat, None, 1.0, (0, 0, f))
            elif k == "flat":
                x.turned((cx_, cy_, z), (0, 0, f), [(-0.8, r_ * 0.98), (-0.8, r_ + 0.7), (-0.06, r_ + 0.7), (0.0, r_ + 0.5), (0.06, r_ + 0.7), (0.7, r_ + 0.7), (0.9, r_ + 0.45)], m["flange"], sides, (False, True), tones=[0.6, 1.3, 1.0, 0.4, 1.0, 1.4, 1.1])
        if bow == "cone":                                                    # a ring to tow it by
            z, cx_, cy_, r_ = spots[-1]
            x.turned((cx_, cy_, z - 0.2), (0, 0.45, 1), [(0, r_ * 1.35), (0.7, r_ * 1.35), (0.8, r_ * 0.7), (1.6, r_ * 0.6)], m["flange"], 8, tones=[0.8, 1.4, 1.0, 1.3])
        body = [s for s in spots if z0 - 1e-6 <= s[0] <= z1 + 1e-6]

        def where(z, body=body):
            for a, b in zip(body, body[1:]):
                if z <= b[0] + 1e-6:
                    t = (z - a[0]) / max(1e-6, b[0] - a[0])
                    return tuple(p + (q - p) * t for p, q in zip(a, b))
            return body[-1]
        n = max(1, round((z1 - z0) / 14))
        for i in range(n + 1):                                               # hoops, a flange pair where the lengths meet
            z, cx_, cy_, r_ = where(z0 + (z1 - z0) * i / n)
            if 0 < i < n and i % 2:
                x.flange((cx_, cy_, z), "+z", r_, m["flange"], sides, studs=12)
            elif not (i == 0 and stern == "flat") and not (i == n and bow == "flat"):
                _hoop(x, m, V((cx_, cy_, 0)), V((0, 0, 1)), z, r_, sides)
        centres.append(where)
        parts.append(x.done())
    top = max(s[3] for s in st)
    deck_y = top + 1.9 if deck_y is None else deck_y
    if pipes == 2:
        x, n = Mould(f"{name}_ties"), ties or max(2, round((z1 - z0) / 9))
        for i in range(n):
            z = z0 + (z1 - z0) * (0.06 + 0.88 * i / max(1, n - 1))
            half = [c(z) for c in centres]
            y = deck_y - 1.55
            w = abs(half[0][1]) + half[0][3] * 0.55
            x.loft([[V((s * w, y + v, z + u)) for u, v in ((-0.7, -0.75), (0.7, -0.75), (0.7, -0.45), (0.18, -0.45), (0.18, 0.4), (0.7, 0.4), (0.7, 0.6), (-0.7, 0.6))] for s in (-1, 0, 1)], m["frame"], points=[0.8, 0.8, 1.2, 0.7, 0.7, 1.2, 1.4, 1.4])
            for _, cx_, cy_, r_ in half:                                      # each sits on a saddle on its pipe
                a, h = r_ * 0.62, cy_ + r_
                if y - 0.7 > cy_ + r_ * 0.7:
                    x.loft([[V((cx_ + u, v, z + e)) for u, v in ((-a, h - 0.25 * r_), (-a * 0.5, h - 0.05 * r_), (a * 0.5, h - 0.05 * r_), (a, h - 0.25 * r_), (a * 0.8, y - 0.6), (-a * 0.8, y - 0.6))] for e in (-0.8, 0.8)], m["frame"], side=[0.8, 0.8, 0.8, 1.1, 1.2, 1.1])
        parts.append(x.done())
    if grate:
        half = min(s[1] for s in st) - 0.4 if pipes == 2 else min(s[1] for s in st) * 0.7
        parts += deck(f"{name}_deck", m, -half, half, z0, z1, deck_y, beams=None)
    return parts


def blade(name, m, root, tip, chord, up="+y", thick=0.8, mat=None, stripe=True):
    """A rotor's blade from root to tip: a drill pipe as its spar, bolted on at a flange, a skin of heavy sheet folded round it and strapped, the edge ahead (to the left
    of the way out, seen from up) worn bright, a band in dull ochre near its tip."""
    a, b, n, x, mat = V(root), V(tip), _dir(up), Mould(name), mat or m["lead"]
    d, long = (b - a).normalized(), (b - a).length
    lead = n.cross(d).normalized()
    r = min(0.62, thick * 0.72)
    x.turned(a, d, [(0, r * 1.7), (0.5, r * 1.7), (0.55, r * 1.15), (long * 0.24, r)], m["lead"], 8, tones=[0.9, 1.3, 0.9, 1.1])
    for i in range(5):
        q = math.tau * i / 5
        x.rivet(a + d * 0.5 + (n * math.cos(q) + lead * math.sin(q)) * r * 1.42, d, m["raw"], 0.26, 1.2)
    shape = ((0.5, -0.05), (0.36, 0.5), (0.02, 0.5), (-0.5, 0.1), (-0.5, -0.1), (0.02, -0.46), (0.36, -0.48))
    ring = lambda t, c, k=1.0: [a + d * long * t + lead * u * c + n * v * thick * k for u, v in shape]
    s = [(0.13, 0.62), (0.2, 1.0), (0.55, 1.0), (0.84, 0.97), (0.9, 0.96), (1.0, 0.9)]
    acc = m["accent"] if stripe else None
    x.loft([ring(t, chord * c) for t, c in s], mat, mats=[None, None, None, acc, None], points=[1.7, 1.15, 0.95, 1.2, 1.1, 0.8, 1.0], tones=[0.9, 1.0, _off(0.08), 1.0, 1.0, 1.1])
    for t in (0.17, 0.34, 0.52, 0.70):                                       # straps round it
        c = chord * (1.0 if t > 0.19 else 0.86)
        x.loft([ring(t + e / long, c * 1.02 + 0.1, 1.0 + 0.24 / thick) for e in (-0.45, 0.45)], m["frame"], (True, True), points=[1.6, 1.3, 1.1, 1.3, 1.1, 0.9, 1.0])
        for u in (0.2, -0.16):
            x.rivet(a + d * long * t + lead * u * c + n * (thick * 0.62 if u > 0 else (thick + 0.24) * 0.362), n, m["raw"], 0.28, 1.2)
    return [x.done()]


def mark(name, m, frame, kind="bars", w=PITCH, h=8.0, mat=None, lift=0.1):
    """A worn painted mark w by h on a flat part, lift over the frame (0.55 on a corrugated sheet): "bars" (two across it), "bar", "stripe" (down it), "tally" (four strokes
    and one across: how drillers count wells)."""
    x, f, mat = Mould(name), frame, mat or m["accent"]
    spans = {"bars": [(-0.42, 0.42, -0.14, -0.04), (-0.42, 0.42, 0.04, 0.14)], "bar": [(-0.42, 0.42, -0.07, 0.07)], "stripe": [(-0.09, 0.09, -0.44, 0.44)],
             "tally": [(-0.3 + 0.17 * i, -0.24 + 0.17 * i, -0.28 + 0.02 * i, 0.26 + 0.015 * i) for i in range(4)]}[kind]
    j = lambda: RNG.uniform(-0.08, 0.08)
    for u0, u1, v0, v1 in spans:
        across = (u1 - u0) * w > (v1 - v0) * h
        for i in range(4):
            if kind != "tally" and RNG.random() < 0.12:
                continue
            t0, t1 = i / 4, (i + 1) / 4
            a, b, c, d = (u0 + (u1 - u0) * t0, u0 + (u1 - u0) * t1, v0, v1) if across else (u0, u1, v0 + (v1 - v0) * t0, v0 + (v1 - v0) * t1)
            x.new().face([f.p(a * w, c * h + j(), lift), f.p(b * w, c * h + j(), lift), f.p(b * w, d * h + j(), lift), f.p(a * w, d * h + j(), lift)], mat, None, _off(0.14), f.out)
    if kind == "tally":
        x.new().face([f.p(u * w, v * h, lift + 0.03) for u, v in ((-0.38, -0.2), (-0.36, -0.26), (0.36, 0.16), (0.34, 0.22))], mat, None, 1.0, f.out)
    return [x.done()]
