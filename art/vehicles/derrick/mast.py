"""The Derrick's mast: its four legs, where they are at any place along it, and what is bolted to them (channels, X's, joint plates, posts, feet).

A drilling mast of square section that lies on its side: its foot is the front, its crown the tail's end. The two upper legs are sawn off behind the pilots'
heads, the two lower ones go on under their floor. Used by build.py; the materials are rigkit's and two of this file (paint).
"""

from mathutils import geometry

from common.blendkit import tiled_material
from kits import rigkit as wk
from kits.rigkit import Frame, V, _axes, _dir, _mix, _mul, _off

FRONT, BACK = 34.0, -86.0                                                    # the lower legs' ends
CUT = 12.4                                                                   # where the upper legs are sawn off
PORTAL, POST, AFT = 10.6, -9.2, -43.0                                        # the mouth's frame, the posts behind the bench, the engine bay's end
TAIL = (AFT, -66.0, BACK)                                                    # the tail's two bays
FORE, HOLD = -6.0, -3.4                                                      # the pilots' floor and the hold's
NODES = (PORTAL, POST, *TAIL)
UP = V((0, 1, 0))


def share(z):
    return (FRONT - z) / (FRONT - BACK)


def half(z):
    """Half the mast's width at z."""
    return (23.2 - 15.6 * share(z)) / 2


def low(z):
    return -9.8 + 18.4 * share(z)


def high(z):
    return 12.6 + 3.4 * share(z)


def iron(z):
    """How wide the legs' angle irons are."""
    return 2.7 - 0.95 * share(z)


def corner(z, sx, sy):
    """The outer edge of the leg on the side sx (1 the left), sy (1 the top)."""
    return V((sx * half(z), high(z) if sy > 0 else low(z), z))


SIDE = {"+x": ((1, -1), (1, 1)), "-x": ((-1, -1), (-1, 1)), "+y": ((-1, 1), (1, 1)), "-y": ((-1, -1), (1, -1))}      # a face's two legs


def _out(way):
    a, b = SIDE[way]
    n = (corner(BACK, *a) - corner(FRONT, *a)).cross(corner(0, *b) - corner(0, *a)).normalized()
    return n if n.dot(_dir(way)) > 0 else -n


NORMAL = {way: _out(way) for way in SIDE}


def spot(z, way, q, e=None):
    """A place on a face: on its leg q (0 the lower or right one), e in from the leg's edge (default the middle of its iron)."""
    a, b = (corner(z, *c) for c in SIDE[way][::-1 if q else 1])
    return a + (b - a).normalized() * (iron(z) * 0.5 if e is None else e)


def paint(m):
    """The two irons of this mast: the legs in a pale paint worn through at their edges and joints, the braces bare and dark; and the paint of the tanks and
    of the armour's plates without the kit's deep scratches, which look like stone on a wall this low."""
    m["shell"] = tiled_material("Shell", "greywall02.dds", 24, "wallbasic01_n_HI.dds", rough=0.85, tint=(0.575, 0.54, 0.465))
    m["plate"] = tiled_material("Plate", "greywall02.dds", 20, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.35, 0.335, 0.31))
    m["leg"] = tiled_material("FramePaint", "greywall02.dds", 13, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.405, 0.374, 0.326))
    m["brace"] = tiled_material("FrameBrace", "greywall02.dds", 13, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.285, 0.268, 0.25))
    return m


RUST = (0.66, 0.585, 0.515)


def leg(x, m, sx, sy, z0, z1):
    """One leg: a heavy angle iron, its paint gone at the joints."""
    n = max(2, round((z0 - z1) / 4.2))
    rings, tones = [], []
    ox, oy, th = V((sx, 0, 0)), V((0, sy, 0)), 0.66
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        s, c = iron(z), corner(z, sx, sy)
        rings.append([c + q for q in (V((0, 0, 0)), -ox * s, -ox * s - oy * th, -ox * th - oy * th, -ox * th - oy * s, -oy * s)])
        worn = max(0.0, 1 - min(abs(z - k) for k in (*NODES, z0)) / 4.5)
        tones.append(_mul(_mix(1.0, RUST, 0.85 * worn), _off(0.10)))
    x.loft(rings, m["leg"], tones=tones, points=[1.42, 1.18, 1.0, 0.62, 1.0, 1.18])


def channel(x, p, q, n, w, d, mat, lift=0.0, tone=1.0, caps=(True, True)):
    """A rolled channel from p to q, its back on a face of normal n, its two lips outwards."""
    p, q = V(p), V(q)
    side, t, e = n.cross(q - p).normalized(), 0.28, 0.34
    shape = ((-w / 2, 0), (w / 2, 0), (w / 2, d), (w / 2 - e, d), (w / 2 - e, t), (-w / 2 + e, t), (-w / 2 + e, d), (-w / 2, d))
    x.loft([[p.lerp(q, k) + side * u + n * (lift + v) for u, v in shape] for k in (0.0, 0.33, 0.66, 1.0)], mat, caps,
           tones=[tone * _off(0.1) for _ in range(4)], points=[0.85, 0.85, 1.3, 1.3, 0.8, 0.8, 1.3, 1.3])


def cross(x, m, z0, z1, way, w=1.7, d=0.62, r=0.36):
    """The big X of a bay between z0 and z1: one bar through, the other in two halves, a plate bolted over the middle."""
    n, e = NORMAL[way], 1.0
    a0, a1, b0, b1 = spot(z0 - e, way, 0), spot(z1 + e, way, 1), spot(z0 - e, way, 1), spot(z1 + e, way, 0)
    c = sum(geometry.intersect_line_line(a0, a1, b0, b1), V((0, 0, 0))) / 2
    u, v = (a1 - a0).normalized(), (b1 - b0).normalized()
    k = 0.5 * w / u.cross(v).length + 0.05
    channel(x, a0, a1, n, w, d, m["brace"])
    channel(x, b0, c - v * k, n, w, d, m["brace"])
    channel(x, c + v * k, b1, n, w, d, m["brace"])
    f = Frame(c + n * (d - 0.02), n, (u + v) if abs((u + v).normalized().dot(n)) < 0.5 else u)
    s = w * 0.98
    x.outline(f, ((s, -0.5 * s), (s, 0.5 * s), (0.5 * s, s * 1.15), (-0.5 * s, s * 1.15), (-s, 0.5 * s), (-s, -0.5 * s), (-0.5 * s, -s * 1.15), (0.5 * s, -s * 1.15)),
              [(0, 0), (0.28, 0), (0.38, -0.1)], m["brace"], tones=[1.0, 1.15, 1.35])
    for g in (-1, 1):
        for h in (-1, 1):
            x.bolt(f.p(g * s * 0.52, h * s * 0.6, 0.36), n, m["iron"], r, tone=1.5)


def joint(x, m, z, way, q, size=1.0, r=0.42, bolts=5, height=0.92):
    """The plate bolted over a joint, thick enough to hold the braces' ends under it."""
    s, n = iron(z) * size, NORMAL[way]
    c, o = corner(z, *SIDE[way][q]), corner(z, *SIDE[way][1 - q])
    along = (corner(z - 1, *SIDE[way][q]) - c).normalized()
    f = Frame(c, n, along)
    k = 1 if f.across.dot(o - c) > 0 else -1
    a, b = 1.45 * s, 1.62 * s
    shape = [(-0.05, -a), (0.5 * b, -a), (b, -0.42 * a), (b, 0.42 * a), (0.5 * b, a), (-0.05, a)]
    mid = f.moved(k * b * 0.45)
    x.outline(mid, [(k * (u - b * 0.45), v) for u, v in shape], [(0.03, 0), (height - 0.14, 0), (height, -0.14)], m["brace"], tones=[0.85, 1.1, 1.35])
    for u, v in ((0.27, -0.68), (0.27, 0.68), (0.27, 0.0), (0.76, -0.2), (0.76, 0.2))[:bolts]:
        x.bolt(f.p(k * u * b, v * a, height - 0.02), n, m["iron"], r, tone=1.5)


def block(x, a, b, w, h, mat, up=UP, tone=1.0, bevel=0.12):
    """A thick squared member between two points, its edges taken off: w across, h along up."""
    a, b = V(a), V(b)
    ex, ey, _ = _axes(b - a, up)
    e = bevel
    shape = ((-w / 2 + e, -h / 2), (w / 2 - e, -h / 2), (w / 2, -h / 2 + e), (w / 2, h / 2 - e), (w / 2 - e, h / 2), (-w / 2 + e, h / 2), (-w / 2, h / 2 - e), (-w / 2, -h / 2 + e))
    x.loft([[a.lerp(b, t) + ex * u + ey * v for u, v in shape] for t in (0.0, 0.5, 1.0)], mat, tones=[tone * _off(0.08) for _ in range(3)], points=[1.0, 1.0, 1.15, 1.3, 1.3, 1.3, 1.3, 1.15])


def ibeam(x, a, b, w, h, mat, up=UP, tone=1.0):
    """A rolled beam between two points, its middle line on them: w its flanges' width, h its height."""
    a, b = V(a), V(b)
    ex, ey, _ = _axes(b - a, up)
    f, e = 0.22 + h * 0.08, 0.18 + w * 0.05
    shape = ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + f), (e, -h / 2 + f), (e, h / 2 - f), (w / 2, h / 2 - f), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, h / 2 - f), (-e, h / 2 - f), (-e, -h / 2 + f), (-w / 2, -h / 2 + f))
    x.loft([[p + ex * u + ey * v for u, v in shape] for p in (a, b)], mat, points=[1.0, 1.0, 1.15, 0.75, 0.75, 1.15, 1.4, 1.4, 1.15, 0.75, 0.75, 1.15], shade=tone)


def knee(x, m, c, u, v, size, thick=0.5, mat=None, r=0.36):
    """The plate in a corner where two members meet: c the corner, u and v the ways along them, both faces bolted."""
    c, u, v = V(c), _dir(u), _dir(v)
    n = u.cross(v).normalized()
    x.loft([[c + u * p * size + v * q * size + n * w for p, q in ((0, 0), (1, 0), (1, 0.16), (0.16, 1), (0, 1))] for w in (-thick / 2, thick / 2)], mat or m["brace"], points=[1.0, 1.2, 1.35, 1.35, 1.2], shade=1.1)
    for p, q in ((0.78, 0.1), (0.4, 0.12), (0.12, 0.4), (0.1, 0.78)):
        for w in (-1, 1):
            x.bolt(c + u * p * size + v * q * size + n * w * thick / 2, n * w, m["iron"], r, tone=1.5)


def foot(x, m, z, sx, sy, lift=0.0):
    """The plate the mast once stood on, under a leg's sawn end: thick, two ribs, four bolts."""
    s = iron(z)
    f = Frame(corner(z, sx, sy) - V((sx * s * 0.5, sy * s * 0.5 - lift, 0.25)), "+z", "+y")
    x.box(f, 5.2, 5.2, 1.0, m["leg"], 0.2, tone=RUST)
    for u, v in ((sx, 0), (0, sy)):
        w, n = V((u, v, 0)), V((abs(v), abs(u), 0))
        c = f.p(0, 0, 0.05) + w * s * 0.5
        x.loft([[c + n * e + w * p - f.out * q for p, q in ((-0.1, 0.0), (1.25, 0.0), (0.12, 3.6), (-0.1, 3.6))] for e in (-0.25, 0.25)], m["leg"], points=[1.0, 1.2, 1.3, 1.0], shade=RUST)
    for u in (-1, 1):
        for v in (-1, 1):
            x.bolt(f.p(u * 1.8, v * 1.8, 0.98), "+z", m["iron"], 0.55, 0.6, 1.5)
    return f


def lattice(m):
    """The whole of it but the feet: legs, frames, X's and plates."""
    x = wk.Mould("legs")
    for sx in (-1, 1):
        leg(x, m, sx, -1, FRONT, BACK)
        leg(x, m, sx, 1, CUT, BACK)
    parts, x = [x.done()], wk.Mould("frames")
    for sx, way in ((1, "+x"), (-1, "-x")):
        for z, mat, w in ((PORTAL, "leg", 2.4), (POST, "brace", 2.0), (AFT, "brace", 1.7), (BACK + 0.9, "brace", 1.4)):       # posts between the legs
            s = iron(z)
            d = 1.7 if z > AFT else 1.3
            block(x, (sx * (half(z) - d / 2 - 0.06), low(z) + s * 0.5, z), (sx * (half(z) - d / 2 - 0.06), high(z) - s * 0.5, z), w, d, m[mat], (sx, 0, 0))
    for z, h, mat in ((PORTAL, 2.0, "leg"), (AFT, 1.4, "brace"), (TAIL[1], 1.4, "brace"), (BACK + 0.9, 1.3, "brace")):      # beams between the upper legs
        block(x, (half(z) - iron(z) * 0.5, high(z) - h / 2 - 0.06, z), (-half(z) + iron(z) * 0.5, high(z) - h / 2 - 0.06, z), 2.4 if z == PORTAL else 1.6, h, m[mat])
    for z in (TAIL[1], BACK + 0.9):                                          # and between the lower ones
        block(x, (half(z) - 0.8, low(z) + 0.7, z), (-half(z) + 0.8, low(z) + 0.7, z), 1.5, 1.3, m["brace"])
    for s in (-1, 1):                                                        # the mouth's corners
        knee(x, m, (s * (half(PORTAL) - 1.75), high(PORTAL) - 2.05, PORTAL), (-s, 0, 0), "-y", 3.4, 0.6, m["leg"])
        for z, k in ((PORTAL - 1.15, -1), (POST + 0.95, 1)):
            knee(x, m, (s * (half(z) - 0.95), high(z) - iron(z), z), (0, 0, k), "-y", 3.6, 0.55)
    parts.append(x.done())
    x = wk.Mould("braces")
    for way in ("+x", "-x"):
        for z0, z1, w in ((POST, AFT, 1.9), (TAIL[0], TAIL[1], 1.8), (TAIL[1], TAIL[2], 1.6)):
            cross(x, m, z0, z1, way, w)
        s = 1 if way == "+x" else -1                                         # the mouth's side is one bar of such an X
        channel(x, spot(31.2, way, 0), corner(PORTAL + 1.9, s, 1) - UP * 2.3, NORMAL[way], 1.9, 0.62, m["brace"])
        joint(x, m, 31.0, way, 0, 0.92)
        for z in NODES[:-1]:
            for q in (0, 1):
                joint(x, m, z, way, q, 0.92 if z > AFT else 0.84)
        for q in (0, 1):
            joint(x, m, BACK + 1.5, way, q, 0.72, 0.36, 3)
    return parts + [x.done()]
