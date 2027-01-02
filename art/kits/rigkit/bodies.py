"""The full bodies: riveted tanks and vessels."""
import math

from mathutils import noise

from kits.mouldkit import V, _axes, _dir, Frame
from kits.rigkit.base import RNG, _clamp, Mould


class _Round:
    """A round wall in rings, with its texture's places and its tones, so that a run of oil can lie on it."""

    def __init__(self, rings, places, tones):
        self.rings, self.places, self.tones, self.n = rings, places, tones, len(rings[0])       # places: a function of (u, v) to a texture place

    def _pair(self, v):
        j = min(len(self.rings) - 2, max(0, int(v)))
        return j, v - j

    def at(self, u, v):
        j, t = self._pair(v)
        i, s = math.floor(u), u - math.floor(u)
        p = [self.rings[a][(i + b) % self.n] for a, b in ((j, 0), (j, 1), (j + 1, 0), (j + 1, 1))]
        c = (sum(self.rings[j], V((0, 0, 0))) / self.n).lerp(sum(self.rings[j + 1], V((0, 0, 0))) / self.n, t)
        q = p[0].lerp(p[1], s).lerp(p[2].lerp(p[3], s), t)
        return q, (q - c).normalized()

    def tone(self, v):
        j, t = self._pair(v)
        return self.tones[j] + (self.tones[j + 1] - self.tones[j]) * t

    def wall(self, x, mat, runs=(), below=None, dark=0.15):
        """Its faces. runs: black runs of oil in its paint, soft at their edges: (along, at, half width, [how strong at each ring or column]) with along "v" (down
        the wall, over the column at) or "u" (round it, at the place at between two rings). below: (columns, material), tar on some of its sides."""
        cols, rows = {float(i): {} for i in range(self.n + 1)}, {float(j): {} for j in range(len(self.rings))}
        for along, at, half, force in runs:
            grid, turns = (cols, (at, at - self.n, at + self.n)) if along == "v" else (rows, (at,))
            for c in turns:
                for q in (c - half, c, c + half):
                    if 0 <= q <= (self.n if along == "v" else len(self.rings) - 1):
                        grid.setdefault(round(q, 4), {})
                if round(c, 4) in grid:
                    grid[round(c, 4)] = {i: max(k, grid[round(c, 4)].get(i, 0)) for i, k in enumerate(force)}
        x.new().shift = (0.0, 0.0)
        us, vs, tar = sorted(cols), sorted(rows), set(below[0]) if below else ()

        def tone(u, v):
            k = cols[u].get(v, 0.0) if v == int(v) else 0.0
            k = max(k, rows[v].get(u % self.n, 0.0) if u == int(u) else 0.0)
            return self.tone(v) * (1 - k * (1 - dark))
        spots = {(u, v): (self.at(u, v)[0], self.places(u, v), tone(u, v)) for u in us for v in vs}
        for a, b in zip(us, us[1:]):
            mt = below[1] if int(a) % self.n in tar else mat
            for c, d in zip(vs, vs[1:]):
                q = [spots[k] for k in ((a, c), (b, c), (b, d), (a, d))]
                x.face([k[0] for k in q], mt, [k[1] for k in q], [k[2] for k in q], self.at((a + b) / 2, (c + d) / 2)[1])


def _hoop(x, m, at, w, t, r, sides, mat=None, wide=0.55, high=0.32, lug=None, start=0.0):
    ex, ey, w = _axes(w)
    x.turned(at + w * t, w, [(-wide, r * 0.99), (-wide * 0.8, r + high), (wide * 0.8, r + high), (wide, r * 0.99)], mat or m["frame"], sides, (False, False), tones=[0.6, 1.25, 1.25, 0.8], start=start)
    if lug is not None:
        o = ex * math.cos(lug) + ey * math.sin(lug)
        c = o.cross(w)
        for k in (-1, 1):
            x.box(Frame(at + w * t + o * (r + 0.1) + c * k * 0.55, o, w), 0.5, wide * 2.3, 1.15, mat or m["frame"], 0.0, tone=1.15)
        x.turned(at + w * t + o * (r + 0.75) - c * 1.2, c, [(0, 0.24), (2.4, 0.24)], m["raw"], 5)


def _manhole(x, m, f, r, neck=0.7, mat=None, bolts=6, handle=True):
    """A bolted lid on a neck."""
    x.turned(f.at, f.out, [(-0.6, r * 0.9), (neck, r * 0.9), (neck, r * 1.22), (neck + 0.3, r * 1.22), (neck + 0.36, r * 1.18), (neck + 0.62, r * 1.16), (neck + 0.8, r * 0.8)], mat or m["flange"], 10, (False, True), up=f.up, tones=[0.6, 0.7, 1.0, 1.25, 0.5, 1.25, 1.2])
    for i in range(bolts):
        a = math.tau * (i + 0.5) / bolts
        x.rivet(f.p(math.cos(a) * r * 0.98, math.sin(a) * r * 0.98, neck + 0.7), f.out, m["raw"], 0.26, 1.2)
    if handle:
        x.bar(f.p(-r * 0.4, 0, neck + 1.05), f.p(r * 0.4, 0, neck + 1.05), 0.28, 0.28, m["raw"], f.out, tones=[1.0, 1.0])
        for k in (-1, 1):
            x.bar(f.p(k * r * 0.3, 0, neck + 0.7), f.p(k * r * 0.3, 0, neck + 1.0), 0.24, 0.24, m["raw"], f.up, (False, False), tones=[0.7, 0.9])


def tank(name, m, at, r=7.0, h=16.0, lid="cone", hoops=2, ribs=2, hatch="+z", glass="-x", runs=7, band=False, foot=True, vent=True, sides=16, mat=None):
    """The upright round tank, the pale full body of every vehicle here: at the middle of its foot, r its radius (5 to 14), h the height of its wall. lid: a
    shallow "cone" (with radial bars), a "dome" or "flat"; hoops round its middle, ribs pressed under its lid; hatch: the way its lower manhole and the lid's
    look (None: only the lid's); glass: the way its sight glass looks (None: none); runs: how many black runs of oil come down from the lid; band: a band in dull ochre."""
    x, at, w, mat = Mould(name), V(at), V((0, 1, 0)), mat or m["paint"]
    ex, ey, _ = _axes(w)
    way = lambda d: math.atan2(_dir(d).dot(ey), _dir(d).dot(ex))
    seed = RNG.uniform(0, 60)
    top = h - (0.9 * ribs + 0.8 if ribs else 0.0)                           # where the pressed ribs begin
    levels = [0.0, top * 0.36, top * 0.72, top] + ([h] if ribs else [])
    ring = lambda t, q: [at + w * t + (ex * math.cos(math.tau * i / sides) + ey * math.sin(math.tau * i / sides)) * q * (1 + 0.016 * noise.noise(V((i * 0.9, t * 0.21, seed))) * (0.0 if t in (0.0, h) else 1.0)) for i in range(sides)]
    tall = max(19.0, h * 1.03)
    rep = max(1, round(math.tau * r / 22))
    off = RNG.random()

    def places(u, v):
        j = min(len(levels) - 2, max(0, int(v)))
        return off + u / sides * rep, 1.0 - (h - levels[j] - (levels[j + 1] - levels[j]) * (v - j)) / tall
    tones = [0.72, 1.0, 1.05, 0.92] + ([0.62] if ribs else [])
    g = _Round([ring(t, r) for t in levels], places, tones)
    used, down = [], []
    hot = way(hatch) / math.tau * sides if hatch else 0.0
    for i in range(runs):                                                    # most of them come from under the lid's manhole
        for _ in range(20):
            u = round(hot + RNG.gauss(0, 2.4)) % sides if i < runs * 0.6 else RNG.randrange(sides)
            if u not in used:
                break
        used.append(u)
        end = 0 if i == 0 else RNG.choice((0, 1, 1, 2, 2))                    # the ring where it fades out
        last = len(levels) - 1
        down.append(("v", u, RNG.uniform(0.12, 0.44), [0.0 if j <= end else 0.5 + 0.5 * (j - end) / (last - end) for j in range(last + 1)]))
    g.wall(x, mat, down)
    for i in range(ribs):                                                    # ribs pressed into the sheet
        t = top + 0.55 + 0.95 * i
        x.turned(at, w, [(t - 0.42, r * 0.985), (t - 0.12, r + 0.34), (t + 0.12, r + 0.34), (t + 0.42, r * 0.985)], mat, sides, (False, False), tones=[0.45, 0.85, 0.95, 0.5], shade=0.86, place=(off, 0.35))
    for i in range(hoops):
        _hoop(x, m, at, w, top * ((i + 0.62) / (hoops + 0.12) if hoops > 1 else 0.5), r, sides, lug=way(glass or "-x") + 0.7 + i * 0.12)
    if band:
        t = top * 0.52 if hoops != 1 else top * 0.72
        x.turned(at, w, [(t - 0.9, r * 1.012 + 0.03), (t + 0.9, r * 1.012 + 0.03)], m["accent"], sides, (False, False), tones=[0.95, 1.05])
    if foot:
        x.turned(at, w, [(-0.05, r + 0.75), (0.45, r + 0.75), (0.6, r + 0.55), (0.6, r * 0.98)], m["frame"], sides, (True, False), tones=[0.7, 1.1, 1.35, 0.7])
    rise = {"cone": r * 0.24, "dome": r * 0.34, "flat": 0.25}[lid]
    prof = [(h - 0.55, r * 0.98), (h - 0.5, r + 0.5), (h + 0.35, r + 0.55), (h + 0.55, r + 0.3)]
    prof += {"cone": [(h + 0.55 + rise, r * 0.2)], "dome": [(h + 0.55 + rise * 0.52, r * 0.78), (h + 0.55 + rise * 0.88, r * 0.46), (h + 0.55 + rise, r * 0.16)], "flat": [(h + 0.8, r * 0.5)]}[lid]
    x.turned(at, w, prof, mat, sides, (False, True), tones=[0.45, 0.95, 1.08, 0.88] + {"cone": [0.6], "dome": [0.8, 0.72, 0.6], "flat": [0.66]}[lid], place=(RNG.random(), 0.12))
    high = lambda q: h + 0.55 + (rise * (1 - (q - 0.2 * r) / (0.8 * r)) if lid == "cone" else rise * (1 - (q / r) ** 2) if lid == "dome" else 0.2)
    if lid == "cone":
        for i in range(6):
            a = math.tau * (i + 0.25) / 6
            o = ex * math.cos(a) + ey * math.sin(a)
            x.bar(at + w * (high(r * 0.24) + 0.02) + o * r * 0.24, at + w * (high(r) - 0.02) + o * (r + 0.1), 0.62, 0.5, m["frame"], w, tones=[1.1, 1.25])
    a = way(hatch) if hatch else 0.8
    o = ex * math.cos(a) + ey * math.sin(a)
    q = r * 0.5
    _manhole(x, m, Frame(at + w * (high(q) - 0.25) + o * q, (w + o * (0.2 if lid == "cone" else 0.1)).normalized(), o), _clamp(r * 0.24, 1.1, 2.4), 0.75)
    if vent:                                                                 # a bent breather
        o2 = -(ex * math.cos(a + 0.5) + ey * math.sin(a + 0.5))
        p = at + w * high(r * 0.55) + o2 * r * 0.55
        x.pipe([p - w * 0.4, p + w * 2.6, p + w * 2.6 + o2 * 1.6, p + w * 1.5 + o2 * 1.7], 0.42, m["lead"], 7, 0.8, 2, tones=[0.8, 1.1])
    if hatch:
        _manhole(x, m, Frame(at + w * max(2.6, h * 0.2) + o * r * 0.97, o), _clamp(r * 0.26, 1.2, 2.3), 0.55, bolts=8)
    if glass:
        o = _dir(glass)
        f = Frame(at + o * r * 0.98 + w * top * 0.5, o)
        half = min(top * 0.34, 6.0)
        x.pipe([f.p(0, -half, 0.9), f.p(0, -half * 0.1, 0.9)], 0.42, m["oil"], 6)
        x.pipe([f.p(0, -half * 0.1, 0.9), f.p(0, half, 0.9)], 0.40, m["glass"], 6, tones=[1.6, 1.6])
        for v in (-half, half):
            x.turned(f.p(0, v, -0.2), o, [(0, 0.55), (0.75, 0.55), (0.75, 0.78), (1.5, 0.78), (1.65, 0.5)], m["lead"], 6, (False, True), tones=[0.7, 0.9, 1.1, 1.2, 1.1])
        for u in (-0.85, 0.85):
            x.bar(f.p(u, -half - 0.6, 1.35), f.p(u, half + 0.6, 1.35), 0.34, 0.3, m["frame"], o, tones=[1.2, 1.2])
        for v in (-half * 0.55, half * 0.55):
            x.bar(f.p(-1.0, v, 1.44), f.p(1.0, v, 1.44), 0.34, 0.26, m["frame"], o, tones=[1.2, 1.2])
    return [x.done()]


def vessel(name, m, a, b, r=5.0, hoops=1, saddles=2, down="-y", hatch=0.5, runs=3, band=False, ends=("dome", "dome"), stub=None, foot=1.6, tar=0, sides=16, mat=None):
    """The same body lying: from a to b (its straight wall, the domed ends reach about r / 2 further), a studded ring at each end, hoops between, saddles standing
    foot below it (0: none), a manhole on top at a share hatch of its length (None: none), dark runs down its sides. ends: "dome", "flange" (a flat bolted
    lid) or "open" (goes on into another part). stub: "a" or "b", a short flanged pipe out of that end. tar: how many of its sixteen sides are tarred on each half of
    its belly (5: up to the waterline of a float)."""
    a, b, x, mat = V(a), V(b), Mould(name), mat or m["paint"]
    w, long = (b - a).normalized(), (b - a).length
    up = -_dir(down)
    up = (up - w * up.dot(w)).normalized()
    ex = up.cross(w)                                                         # angle 0 the top, half a turn the belly
    seed = RNG.uniform(0, 60)
    cap = [(0.34, 0.88), (0.52, 0.62), (0.60, 0.26)]
    prof = ([(-e * r, k * r) for e, k in cap[::-1]] if ends[0] == "dome" else []) + [(0.0, r), (long * 0.5, r), (long, r)] + ([(long + e * r, k * r) for e, k in cap] if ends[1] == "dome" else [])
    first = 3 if ends[0] == "dome" else 0
    ring = lambda t, q: [a + w * t + (up * math.cos(math.tau * i / sides) + ex * math.sin(math.tau * i / sides)) * q * (1 + (0.014 * noise.noise(V((i * 0.9, t * 0.2, seed))) if 0 < t < long else 0)) for i in range(sides)]
    tall = math.pi * r / 0.9
    wide = _clamp(tall, 13, 30)
    arc = [0.0]
    for p, q in zip(prof, prof[1:]):
        arc.append(arc[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    off = RNG.random()

    def places(u, v):
        j = min(len(prof) - 2, max(0, int(v)))
        turn = (u % sides) / sides
        turn = turn if turn <= 0.5 else 1 - turn
        return off + (arc[j] + (arc[j + 1] - arc[j]) * (v - j)) / wide, 0.9 - turn * 2 * 0.86
    g = _Round([ring(t, q) for t, q in prof], places, [1.0 if 0 <= t <= long else 0.94 for t, _ in prof])
    round_ = []
    for i in range(runs):                                                    # runs from its top line down both sides
        v0 = first + (i + RNG.uniform(0.2, 0.8)) * 2 / max(1, runs)
        v0 += 0.12 if abs(v0 - first - 1) < 0.1 else 0.0
        left, right = (RNG.randint(1, sides // 2 - 1) for _ in range(2))
        force = [max(1 - j / left if j <= sides / 2 else 0.0, 1 - (sides - j) / right if j > sides / 2 else 0.0, 0.0) for j in range(sides)]
        round_.append(("u", v0, RNG.uniform(0.035, 0.075) * min(1.6, 24 / long), [min(1.0, k * 1.6) for k in force]))
    g.wall(x, mat, round_, (range(sides // 2 - tar, sides // 2 + tar), m["oil"]) if tar else None)
    for q, k in ((0, ends[0]), (-1, ends[1])):
        way_ = -1 if q == 0 else 1
        if k == "dome":                                                      # its middle, clear of the picture's dark foot: it looked like a hole
            mid = sum(g.rings[q], V((0, 0, 0))) / sides
            x.new().shift = (0.0, 0.0)
            x.face(g.rings[q], mat, [(off + (p - mid).dot(ex) / wide, 0.5 + (p - mid).dot(up) / wide) for p in g.rings[q]], 0.9, w * way_)
        elif k == "flange":
            x.turned(a if q == 0 else b, w * way_, [(-0.7, r * 0.98), (-0.7, r + 0.9), (-0.08, r + 0.9), (0.0, r + 0.7), (0.08, r + 0.9), (0.7, r + 0.9), (0.85, r + 0.7)], m["flange"], sides, (False, True), tones=[0.6, 1.2, 1.0, 0.4, 1.0, 1.25, 1.2])
            for i in range(10):
                t = math.tau * (i + 0.5) / 10
                x.rivet((a if q == 0 else b) + (up * math.cos(t) + ex * math.sin(t)) * (r + 0.42) + w * way_ * 0.85, w * way_, m["raw"], 0.36, 1.2)
    for t, k in ((0.0, ends[0]), (long, ends[1])):
        if k == "dome":
            e = 0.75 / r                                                     # its outer edge goes down onto the dome, or one sees through under it
            low = r * ((1 - 0.12 * e / 0.34 if e < 0.34 else 0.88 - 0.26 * (e - 0.34) / 0.18) - 0.03)
            x.turned(a + w * t, w, [(-0.75, r * 0.985 if t else low), (-0.7, r + 0.26), (0.7, r + 0.26), (0.75, low if t else r * 0.985)], m["flange"], sides, (False, False), tones=[0.6, 1.25, 1.25, 0.6])
            for i in range(12):
                q = math.tau * (i + 0.5) / 12
                o = up * math.cos(q) + ex * math.sin(q)
                x.rivet(a + w * t + o * (r + 0.2), o, m["raw"], 0.3, 1.1)
    for i in range(hoops):
        _hoop(x, m, a, w, long * (i + 1) / (hoops + 1), r, sides)
    if band:
        x.turned(a + w * long * 0.25, w, [(-0.9, r * 1.012 + 0.03), (0.9, r * 1.012 + 0.03)], m["accent"], sides, (False, False), tones=[1.0, 1.0])
    if hatch is not None:
        _manhole(x, m, Frame(a + w * long * hatch + up * r * 0.97, up, w), _clamp(r * 0.3, 1.1, 2.2), 0.7)
    for i in range(saddles):
        t = long * (0.5 if saddles == 1 else 0.16 + 0.68 * i / (saddles - 1))
        c = a + w * t
        arc_ = [c - up * r * math.cos(q) * 1.0 + ex * r * math.sin(q) for q in (0.95, 0.5, 0.0, -0.5, -0.95)]
        base = [c - up * (r + foot) + ex * r * 0.98 * k for k in (-1, 1)]
        x.loft([[p + w * z for p in arc_ + base] for z in (-0.75, 0.75)], m["frame"], side=[0.8, 0.8, 0.8, 0.8, 1.15, 0.8, 1.15])
        x.box(Frame(c - up * (r + foot) - up * 0.02, -up, w), r * 2.25, 2.6, 0.4, m["frame"], 0.0, tone=1.1)
    if stub:
        p, d = (a - w * r * 0.55, -w) if stub == "a" else (b + w * r * 0.55, w)
        x.turned(p, d, [(0, r * 0.3 + 0.2), (1.6, r * 0.24 + 0.2)], m["lead"], 8, tones=[0.8, 1.0])
        x.flange(p + d * 1.7, d, r * 0.24 + 0.2, m["flange"], 8, blind=True)
    return [x.done()]
