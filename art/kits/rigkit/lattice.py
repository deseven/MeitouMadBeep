"""Masts, trusses and struts of angle iron, and what holds their corners."""
import math

from kits.mouldkit import V, _axes, _dir, Frame
from kits.rigkit.base import RNG, _clamp, _off, _size, Mould

# The tones of an angle iron's outline: its corner worn bright, its edges lighter, its hollow dark.
_ANGLE = (1.75, 1.3, 1.0, 0.55, 1.0, 1.3)


def _flat(x, p, q, n, w, t, lift, mat, tone=1.0, bow=None, caps=(False, False)):
    """A flat bar from p to q on a face of normal n, from lift to lift + t over it; bow: how its middle is bent (a vector)."""
    p, q = V(p), V(q)
    side = n.cross(q - p).normalized()
    pts = [p, q] if bow is None else [p, p.lerp(q, 0.30) + bow * 0.72, p.lerp(q, 0.58) + bow, q]
    x.loft([[c + side * u * w / 2 + n * (lift + v * t) for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for c in pts], mat, caps, side=[0.7, 1.15, 1.0, 1.15], points=[0.9, 0.9, 1.2, 1.2], shade=tone * _off(0.09))


def _angle(x, a, b, ox, oy, s, th, mat, cuts=(), caps=(True, True), tone=1.0, s1=None):
    """An angle iron from a to b, its corner on that line, ox and oy the ways its corner looks; cuts: shares of its length with an own shade; s1: its width at b."""
    a, b, s1 = V(a), V(b), s1 or s
    shape = lambda q: [V((0, 0, 0)), -ox * q, -ox * q - oy * th, -ox * th - oy * th, -ox * th - oy * q, -oy * q]
    at = [0.0, *cuts, 1.0]
    x.loft([[a.lerp(b, t) + q for q in shape(s + (s1 - s) * t)] for t in at], mat, caps, tones=[_off(0.12) * tone for _ in at], points=_ANGLE)


def _gusset(x, c, u, d, n, s, lo, hi, high, mat, bolts=3, nut=None, tone=1.0):
    """The plate over a joint: c on the leg's corner, u inwards, d along the leg, n outwards; it runs lo down and hi up the leg, high over the face."""
    k = _off(0.08)
    shape = [(-0.02, -lo * k), (-0.02, hi * k), (1.42 * s, hi * 0.42), (1.42 * s, -lo * 0.42)]
    x.loft([[c + u * p + d * q + n * w for p, q in shape] for w in (0.05, high)], mat, points=[1.25, 1.25, 1.05, 1.05], shade=tone * _off(0.08))
    spots = [(0.5 * s, hi * 0.56), (0.5 * s, -lo * 0.56), (1.1 * s, (hi - lo) * 0.2)]
    for p, q in ([z for z in spots if abs(z[1]) > 0.1 or lo * hi > 0] if bolts > 2 else spots[:2] if lo * hi > 0 else spots[(0 if hi > lo else 1):][:1]):
        x.rivet(c + u * p + d * q + n * high, n, nut or mat, 0.22 + s * 0.09, 1.7)


class Mast:
    """Where a mast is, for bolting things to it: the same a, b, wa, wb, bays and up as mast() got. levels: the shares of its length where its bays end."""

    def __init__(self, a, b, wa, wb=None, bays=None, up=None):
        self.a, self.b, self.wa, self.wb = V(a), V(b), wa, wa if wb is None else wb
        self.ex, self.ey, self.d = _axes(self.b - self.a, up)
        self.length = (self.b - self.a).length
        self.even = abs(self.wa - self.wb) < 0.02 * max(self.wa, self.wb)
        mean = self.wa if self.even else (self.wa - self.wb) / math.log(self.wa / self.wb)
        self.bays = n = bays or max(1, round(self.length / mean / 1.12))
        self.levels = [i / n if self.even else (self.wa * (self.wb / self.wa) ** (i / n) - self.wa) / (self.wb - self.wa) for i in range(n + 1)]
        self.ways = ((self.ex, self.ey), (self.ey, -self.ex), (-self.ex, -self.ey), (-self.ey, self.ex))      # a side's outward way and its across

    def width(self, t):
        return self.wa + (self.wb - self.wa) * t

    def middle(self, t):
        """The game point in the middle of the mast at a share t of its length."""
        return self.a.lerp(self.b, t)

    def side(self, way):
        """The number of the side that looks nearest to way ("+z", a vector, or its number)."""
        return way if isinstance(way, int) else max(range(4), key=lambda k: self.ways[k][0].dot(_dir(way)))

    def corner(self, t, k, q):
        """The corner at t of side k, q -1 or 1: the left or the right one along its across."""
        n, u = self.ways[k]
        return self.middle(t) + (n + u * q) * self.width(t) / 2

    def on(self, t, way):
        """The Frame on a side's middle at t, looking out, its up along the mast."""
        k = self.side(way)
        n, u = self.ways[k]
        d = (self.middle(1) + n * self.wb / 2 - self.middle(0) - n * self.wa / 2).normalized()
        return Frame(self.middle(t) + n * self.width(t) / 2, (n - d * n.dot(d)).normalized(), d)


def mast(name, m, a, b, wa, wb=None, bays=None, size=None, up=None, brace="x", open=(), bent=True, patch=True, feet=True, head=True, bolts=2, mat=None):
    """THE part of this kit: a tapering lattice mast of square section from a to b (its middle line), wa and wb wide there. Four legs of heavy angle iron,
    one big X of flat bar to a bay and side whose bars cross with a gap (brace="single": one bar, turning about from bay to bay), gussets bolted over
    the joints, a frame at each end (feet, head; feet also puts a plate under each leg). bays: default as long as the mast is wide there, so they get
    shorter with the taper. size: the legs' width, "S", "M", "L" or a number (default from wa). up: the way one side looks (default +z upright, +y lying).
    open: what stays without bracing, a list of sides ("+z"), bays (0 at a) or (bay, side) pairs. bent, patch: one bar bent, and one replaced by a pipe with
    its splint: True (anywhere), (bay, side) or False. Mast(a, b, wa, wb, bays, up) says where its sides and joints are."""
    g = Mast(a, b, wa, wb, bays, up)
    x, mat = Mould(name), mat or m["frame"]
    s = _size(size) if size is not None else _clamp(0.085 * max(g.wa, g.wb) + 0.42, 0.9, 1.7)
    thin = lambda t: s * (0.52 + 0.48 * g.width(t) / max(g.wa, g.wb))         # the irons get lighter with the taper
    th, bw, bt = 0.14 + s * 0.2, max(0.6, s * 0.64), 0.14 + s * 0.12
    left_out = set()
    for q in ([open] if isinstance(open, (str, int)) else open):
        if isinstance(q, tuple) and len(q) == 2 and not isinstance(q[0], float):
            left_out.add((q[0] % g.bays, g.side(q[1])))
        elif isinstance(q, int):
            left_out.update((q % g.bays, k) for k in range(4))
        else:
            left_out.update((i, g.side(q)) for i in range(g.bays))
    free = [(i, k) for i in range(g.bays) for k in range(4) if (i, k) not in left_out]
    pick = lambda v: (v[0] % g.bays, g.side(v[1])) if isinstance(v, (tuple, list)) else (free.pop(RNG.randrange(len(free))) if v and len(free) > 3 else None)
    bent, patch = pick(bent), pick(patch)
    for k in range(4):                                                        # the legs
        ox, oy = g.ways[k]
        _angle(x, g.corner(0, k, 1), g.corner(1, k, 1), ox, oy, thin(0), th, mat, g.levels[1:-1], s1=thin(1))
    for k in range(4):
        n, u = g.ways[k]
        f = g.on(0.5, k)
        nf, d = f.out, f.up
        high = bt + 0.16 + s * 0.06
        for i in range(g.bays):
            if (i, k) in left_out:
                continue
            t0, t1 = g.levels[i], g.levels[i + 1]
            e = min(s * 0.85, (t1 - t0) * g.length * 0.16)
            spot = lambda t, q, w: g.corner(t, k, q) - u * q * thin(t) * 0.62 + d * w
            pairs = [(spot(t0, -1, e), spot(t1, 1, -e)), (spot(t0, 1, e), spot(t1, -1, -e))]
            for j, (p, q) in enumerate(pairs):
                if brace == "single" and j != (i + k) % 2:
                    continue
                lift = 0.0 if j == 0 else -th - bt
                if patch == (i, k) and j == 0:                                # a length of pipe in the bar's place, strapped on
                    r = bw * 0.52
                    x.pipe([p + nf * (r + bt), q + nf * (r + bt)], r, m["lead"], 7, tones=[0.9, 1.05])
                    for c in (p.lerp(q, 0.09), p.lerp(q, 0.91)):
                        x.turned(c + nf * (r + bt), q - p, [(-0.45, r * 1.0), (-0.42, r * 1.28), (0.42, r * 1.28), (0.45, r * 1.0)], m["flange"], 7, (False, False), tones=[0.7, 1.3, 1.3, 0.7])
                    continue
                bow = (u * (-0.45 if j else 0.5) + d * 0.5 + nf * (0.5 if j == 0 else -0.4)) * (q - p).length * 0.075 if bent == (i, k) and j == 0 else None
                _flat(x, p, q, nf, max(0.6, bw * thin((t0 + t1) / 2) / s), bt, lift, mat, 1.0, bow)
        for i, t in enumerate(g.levels):                                      # the gussets
            for q in (-1, 1):
                z = thin(t)
                lo = min(1.25 * z, (t - g.levels[i - 1]) * g.length * 0.2) if i and (i - 1, k) not in left_out else 0.0
                hi = min(1.25 * z, (g.levels[i + 1] - t) * g.length * 0.2) if i < g.bays and (i, k) not in left_out else 0.0
                if lo or hi:
                    _gusset(x, g.corner(t, k, q), -u * q, d, nf, z, max(lo, 0.4 * z), max(hi, 0.4 * z), high, mat, bolts)
    if patch:                                                                 # the splint on the leg beside it
        i, k = patch
        n, u = g.ways[k]
        t = (g.levels[i] + g.levels[i + 1]) / 2
        c, d = g.corner(t, k, 1), (g.corner(1, k, 1) - g.corner(0, k, 1)).normalized()
        h = min(2.3 * s, (g.levels[i + 1] - g.levels[i]) * g.length * 0.3)
        x.loft([[c + d * w + q for q in (n * 0.2 + u * 0.2, n * 0.2 - u * s * 1.05, -u * s * 1.05, V((0, 0, 0)), -n * s * 1.05, -n * s * 1.05 + u * 0.2)] for w in (-h, h)], mat, points=[1.3, 1.05, 0.9, 0.8, 0.9, 1.05], shade=1.2)
        for w in (-0.62, 0.62):
            x.rivet(c + d * h * w - u * s * 0.5 + n * 0.2, n, m["flange"], 0.32, 1.4)
            x.rivet(c + d * h * w - n * s * 0.5 + u * 0.2, u, m["flange"], 0.32, 1.4)
    for t, on_, way in ((0.0, feet, 1), (1.0, head, -1)):                     # the frames at its ends
        if not on_:
            continue
        tall, lip = s * (1.15 if way > 0 else 1.45), 0.44 + s * 0.18          # its lips stand over the gussets
        for k in range(4):
            f = g.on(t, k)
            w = g.width(t) / 2 + 0.12
            c = f.at + f.up * way * (tall / 2 if way < 0 else tall / 2 + 0.25)
            hw = w + (0.32 if k % 2 else 0.0)
            rings = [[c + f.across * z * hw + f.up * v * tall / 2 + f.out * o for v, o in ((-1, -0.12), (1, -0.12), (1, lip), (0.62, lip), (0.5, 0.26), (-0.5, 0.26), (-0.62, lip), (-1, lip))] for z in (-1, 1)]
            x.loft(rings, mat, points=[0.7, 0.8, 1.35, 1.2, 0.8, 0.75, 1.1, 1.3], shade=_off(0.08))
    if feet:
        for k in range(4):
            c = g.corner(0, k, 1)
            ox, oy = g.ways[k]
            f = Frame(c - (ox + oy) * s * 0.42 - g.d * 0.35, g.d, ox)
            x.box(f, s * 2.6, s * 2.6, 0.5, mat, 0.12, tone=1.0)
            for p, q in ((-0.95, 0.95), (0.95, -0.95), (0.95, 0.95)):
                x.rivet(f.p(p * s, q * s, 0.5), g.d, mat, 0.38, 1.7)
    return [x.done()]


def truss(name, m, a, b, h, bays=None, size=None, up="+y", brace="x", prong=(0.0, 0.0), posts=True, open=(), patch=False, bolts=2, mat=None):
    """A flat lattice girder from a to b (its middle line), h high over all: two heavy tee irons and one X to a bay, a bar on each side of their webs, gussets
    on both faces, a post at each end. For a chassis, a keel, a rack. prong: how far the chords stick out past the end posts at a and b (a fork, a buffer).
    open: bays without bracing (an axle or a pipe goes through). patch: a bay whose one bar is a pipe."""
    a, b = V(a), V(b)
    side, top, d = _axes(b - a, up)
    x, mat, n = Mould(name), mat or m["frame"], (b - a).length
    s = _size(size) if size is not None else _clamp(h * 0.16 + 0.3, 0.85, 1.7)
    th, web, bw, bt = 0.14 + s * 0.2, 0.12 + s * 0.12, max(0.6, s * 0.64), 0.12 + s * 0.1
    bays = bays or max(1, round(n / (h * 1.1)))
    for k in (-1, 1):
        y = top * k * h / 2
        shape = [(-s * 0.7, 0), (s * 0.7, 0), (s * 0.7, -th), (web, -th), (web, -s), (-web, -s), (-web, -th), (-s * 0.7, -th)]
        at = [a - d * prong[0]] + [a.lerp(b, i / bays) for i in range(0 if prong[0] else 1, bays + (1 if prong[1] else 0))] + [b + d * prong[1]]
        x.loft([[p + y + side * u + top * v * k for u, v in shape] for p in at], mat, tones=[_off(0.1) for _ in at], points=[1.3, 1.3, 1.2, 0.65, 0.95, 0.95, 0.65, 1.2])
    lo, hi = -h / 2 + th, h / 2 - th
    e = s * 0.8
    for i in range(bays):
        if i in open:
            continue
        p0, p1 = a.lerp(b, i / bays), a.lerp(b, (i + 1) / bays)
        for j, k in ((0, 1), (1, -1)):
            if brace == "single" and j != i % 2:
                continue
            ya, yb = (lo + s * 0.4, hi - s * 0.4) if j == 0 else (hi - s * 0.4, lo + s * 0.4)
            p, q = p0 + top * ya + d * e, p1 + top * yb - d * e
            if patch is not False and patch is not None and i == (0 if patch is True else patch) and j == 0:
                x.pipe([p + side * (web + bw * 0.55), q + side * (web + bw * 0.55)], bw * 0.5, m["lead"], 7, tones=[0.95, 1.05])
                continue
            _flat(x, p, q, side * k, bw, bt, web, mat)
    for i in range(bays + 1):
        c = a.lerp(b, i / bays)
        left, right = i > 0 and i - 1 not in open, i < bays and i not in open
        if not (left or right):
            continue
        for k in (-1, 1):
            for z in (-1, 1):
                _gusset(x, c + top * k * (h / 2 - th) + side * z * 0.0, top * -k, d, side * z, s * 0.9, 1.3 * s if left else 0.5 * s, 1.3 * s if right else 0.5 * s, web + bt + 0.1 + s * 0.05, mat, bolts)
    if posts:
        for p, k in ((a, 1), (b, -1)):
            x.box(Frame(p - d * k * 0.32, d * k, top), s * 1.5, h * 1.02, 0.55, mat, 0.12, tone=1.05)
            for v in (-0.32, 0.32):
                x.rivet(p + top * v * h - d * k * 0.34, -d * k, m["flange"], 0.34, 1.35)
    return [x.done()]


def strut(name, m, a, b, size="M", out=("+x", "+y"), kind="angle", ends=True, mat=None):
    """A single member from a to b with a plate at each end: "angle" (an angle iron whose corner looks to the two ways of out), "flat" (a flat bar on edge), "pipe"."""
    s, a, b, x = _size(size), V(a), V(b), Mould(name)
    mat = mat or m["lead" if kind == "pipe" else "frame"]
    d = (b - a).normalized()
    ox = _dir(out[0])
    ox = (ox - d * ox.dot(d)).normalized()
    oy = _dir(out[1])
    oy = oy - d * oy.dot(d) - ox * oy.dot(ox)
    oy = oy.normalized() if oy.length > 1e-3 else d.cross(ox)
    if kind == "angle":
        _angle(x, a + (ox + oy) * s * 0.35, b + (ox + oy) * s * 0.35, ox, oy, s, 0.14 + s * 0.2, mat, (0.5,))
    elif kind == "pipe":
        x.pipe([a, b], s * 0.42, mat, 8, tones=[_off(0.08), _off(0.08)])
    else:
        _flat(x, a, b, ox, max(0.6, s * 0.8), 0.3 + s * 0.08, -0.2, mat, caps=(True, True))
    if ends:
        for p, k in ((a, 1), (b, -1)):
            x.box(Frame(p - d * k * 0.18, d * k, oy), s * 1.5, s * 1.5, 0.36, mat, 0.1, tone=1.05)
            for u in (-1, 1):
                x.rivet(p + d * k * 0.18 + (ox - oy) * u * s * 0.5, d * k, m["flange"], 0.28, 1.35)
    return [x.done()]


def knee(name, m, corner, along, up, size="M", mat=None):
    """The gusset in a corner where two members meet: a thick plate with a cut throat, three bolts a side."""
    s, u, v, c = _size(size), _dir(along), _dir(up), V(corner)
    n, r, x = u.cross(v), _size(size) * 3.0, Mould(name)
    x.loft([[c + u * p + v * q + n * w for p, q in ((-0.3 * s, -0.3 * s), (r, -0.3 * s), (r, s * 0.5), (s * 0.5, r), (-0.3 * s, r))] for w in (-0.24, 0.24)], mat or m["frame"], points=[1.0, 1.2, 1.2, 1.2, 1.2])
    for p, q in ((r * 0.78, s * 0.15), (s * 0.3, s * 0.3), (s * 0.15, r * 0.78)):
        for w in (-1, 1):
            x.rivet(c + u * p + v * q + n * w * 0.24, n * w, m["flange"], 0.32, 1.35)
    return [x.done()]
