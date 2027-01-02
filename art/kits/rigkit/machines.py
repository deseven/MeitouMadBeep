"""The hoist and the machines that stand on the deck."""
import math

from kits.mouldkit import V, _axes, _bent, _dir, _sweep, Frame
from kits.rigkit.base import RNG, _off, Mould
from kits.rigkit.bodies import _manhole
from kits.rigkit.lattice import mast


def _sheave(x, m, at, axis, r, wide, sides=14, mat=None):
    """A grooved pulley, its web dark."""
    x.turned(at, axis, [(-wide * 0.3, r * 0.3), (-wide * 0.3, r * 0.74), (-wide / 2, r * 0.78), (-wide / 2, r), (0, r * 0.84), (wide / 2, r), (wide / 2, r * 0.78), (wide * 0.3, r * 0.74), (wide * 0.3, r * 0.3)], mat or m["iron"], sides, (True, True),
             tones=[1.0, 0.7, 1.2, 1.5, 0.45, 1.5, 1.2, 0.7, 1.0])


def crown(name, m, at, r=2.6, n=2, axis="+x", up="+y", foot=None, eye=True, base=True, mat=None):
    """The crown block: n thick pulleys of radius r between cast cheeks on a base plate; at the middle of its foot (the mast's head), axis the way the pulleys' pin
    runs, up the way it stands (a leaning mast's own direction). It covers a head 4 to 6 wide. eye: the heavy eye over it. hook() hangs from the rim of its
    pulleys: its a is at + up * (r * 1.25 + 1), and from there r + 0.5 towards the side it hangs on."""
    x, at, u, d, mat = Mould(name), V(at), _dir(up), _dir(axis), mat or m["iron"]
    d = (d - u * d.dot(u)).normalized()
    e = u.cross(d)
    foot = r * 1.25 + 0.4 if foot is None else foot
    wide = r * 0.5 + 0.25
    c = at + u * (foot + 0.6)
    total = n * wide + (n + 1) * 0.55
    q = r * 1.12
    shape = [(-q * 1.05, -foot), (q * 1.05, -foot), (q * 1.02, -foot * 0.45), (q * 0.92, q * 0.42), (q * 0.5, q * 0.92), (-q * 0.5, q * 0.92), (-q * 0.92, q * 0.42), (-q * 1.02, -foot * 0.45)]
    for z in (-total / 2 + 0.28, total / 2 - 0.28):
        x.loft([[c + e * p + u * v + d * (z + k * 0.3) for p, v in shape] for k in (-1, 1)], mat, points=[1.0, 1.0, 1.15, 1.25, 1.35, 1.35, 1.25, 1.15])
        o = d * (1 if z > 0 else -1)
        x.turned(c + d * z + o * 0.28, o, [(0, r * 0.42), (0.35, r * 0.42), (0.4, r * 0.24), (0.85, r * 0.24)], m["raw"], 8, (False, True), tones=[0.8, 1.1, 0.8, 1.1])
        for p, v in ((-0.86, -0.7), (0.86, -0.7), (-0.55, 0.62), (0.55, 0.62)):
            x.rivet(c + e * p * r + u * (v * (foot if v < 0 else r)) + d * z + o * 0.3, o, m["flange"], 0.36, 1.4)
    for i in range(n):
        _sheave(x, m, c + d * (-total / 2 + 0.55 + wide / 2 + (wide + 0.55) * i), d, r, wide, 14, m["frame"])
    if base:
        x.box(Frame(at, u, e), total + 1.6, r * 2.9, 0.6, m["frame"], 0.14, tone=1.05)
    if eye:                                                                  # the heavy eye, thick as an arm
        hw, y0 = r * 0.72, r * 0.86
        path = [c + e * hw * p + u * (y0 + v * r) for p, v in ((-1, -0.1), (-0.94, 0.42), (-0.5, 0.86), (0.5, 0.86), (0.94, 0.42), (1, -0.1))]
        rings = []
        for i, p in enumerate(path):
            s = (path[min(i + 1, 5)] - path[max(i - 1, 0)]).normalized().cross(d)
            rings.append([p + s * f * 0.42 * (0.8 + r * 0.1) + d * g * (total * 0.36) for f, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        x.loft(rings, mat, points=[1.0, 1.35, 1.35, 1.0])
        for k in (-1, 1):
            x.bar(c + e * hw * k + u * (y0 - 0.4) - d * (total / 2 + 0.14), c + e * hw * k + u * (y0 - 0.4) + d * (total / 2 + 0.14), 1.1, 1.0, mat, u, tones=[1.1, 1.1])
    return [x.done()]


def hook(name, m, a, b, size=1.0, lines=4, spread=None, axis="+x", band=True):
    """The cables down from a (between the crown block's pulleys) to the big hook block whose hook ends at b: lines cables (2 or 4), spread apart at a (default a
    pulley's width), the block with its pulley between two cheeks and a band in dull ochre, a swivel, a forged hook as thick as an arm. size 1: block and
    hook are 9 high; axis: the way the block's pin runs."""
    a, b, x, k = V(a), V(b), Mould(name), size
    u = (a - b).normalized()
    d = _dir(axis)
    d = (d - u * d.dot(u)).normalized()
    e = u.cross(d)
    r = 1.75 * k
    c = b + u * 6.9 * k                                                      # the block's pin
    bend = [(0.0, 4.4, 0.42), (0.0, 3.3, 0.5), (0.25, 2.7, 0.62), (1.15, 1.95, 0.72), (1.25, 0.85, 0.8), (0.35, 0.1, 0.82), (-0.85, 0.25, 0.7), (-1.5, 1.15, 0.5), (-1.55, 1.95, 0.26)]
    rings, _ = _sweep([b + e * p * k + u * (q + 0.55) * k for p, q, _ in bend], [q * k for _, _, q in bend], 7, d)
    x.loft(rings, m["iron"], tones=[1.0, 1.0, 1.0, 1.05, 1.15, 1.35, 1.35, 1.1, 1.3])
    x.bar(b + e * -1.5 * k + u * 2.3 * k, b + e * 0.2 * k + u * 3.3 * k, 0.34 * k, 0.42 * k, m["raw"], d, tones=[1.0, 1.0])       # its latch
    x.turned(b + u * 4.6 * k, u, [(0, 0.62 * k), (0.2 * k, 0.95 * k), (0.9 * k, 0.95 * k), (1.1 * k, 0.55 * k)], m["raw"], 8, tones=[0.7, 1.05, 1.15, 1.0])
    shape = [(-0.55, -1.5), (0.55, -1.5), (1.02, -0.6), (1.05, 0.5), (0.62, 1.3), (-0.62, 1.3), (-1.05, 0.5), (-1.02, -0.6)]
    for s in (-1, 1):
        x.loft([[c + e * p * r * 1.12 + u * q * r + d * s * (0.62 + w) * k for p, q in shape] for w in (0.0, 0.55)], m["iron"], points=[1.0, 1.0, 1.2, 1.2, 1.3, 1.3, 1.2, 1.2])
        if band:
            x.new().face([c + e * p * r * 1.13 + u * q * r + d * s * (1.17 * k + 0.06) for p, q in ((-1.0, -0.42), (1.0, -0.42), (1.0, 0.42), (-1.0, 0.42))], m["accent"], None, [0.9, 1.1, 1.0, 0.85], d * s)
        x.turned(c + d * s * 1.15 * k, d * s, [(0, 0.62 * k), (0.4 * k, 0.55 * k), (0.42 * k, 0.32 * k), (0.75 * k, 0.32 * k)], m["raw"], 7, (False, True), tones=[0.8, 1.15, 0.9, 1.15])
        for p in (-0.5, 0.5):
            x.rivet(c + e * p * r - u * 1.05 * r + d * s * 1.17 * k, d * s, m["flange"], 0.3 * k, 1.35)
    _sheave(x, m, c, d, r * 1.02, 1.0 * k, 12, m["frame"])
    spread = 1.0 * k if spread is None else spread
    for i in range(lines):                                                   # the cables
        s, q = (1 if i % 2 else -1), (0.0 if lines < 3 else (0.24 if i < 2 else -0.24) * k)
        top, low = a + e * s * spread + d * q * 1.8, c + e * s * r * 0.88 + d * q
        x.turned(low, top - low, [(0, 0.17), ((top - low).length, 0.17)], m["cable"], 5, (False, False), tones=[1.0, 1.1])
    return [x.done()]


# --- the machines ---------------------------------------------------------------------------------------------------------------------------

def hoist(name, m, at, width=8.0, r=2.0, axis="+x", brake=True, chain=True):
    """The cable drum: at is the middle of its foot, axis the way it lies, width between its cheeks, r its cable's radius. A brake band with a lever of dull ochre at
    its left end, a chain from a pinion at its right one. Its cable comes off at the top: at + up * (3.1 r + 0.6)."""
    x, at, up, w = Mould(name), V(at), V((0, 1, 0)), _dir(axis)
    e = up.cross(w).normalized()
    R = r * 1.75
    c = at + up * (R + 0.75)
    ridges = max(3, round(width / 1.15))
    prof = [(-width / 2, r * 0.94)]
    for i in range(ridges):
        t = -width / 2 + width * (i + 0.5) / ridges
        prof += [(t - width / ridges * 0.32, r * 1.05), (t + width / ridges * 0.32, r * 1.05), (t + width / ridges * 0.5, r * 0.93)]
    x.turned(c, w, prof, m["cable"], 10, (False, False), tones=[0.6] + [1.25, 1.25, 0.6] * ridges)
    for k in (-1, 1):
        x.turned(c + w * k * (width / 2 + 0.3), w * k, [(-0.3, R * 0.9), (-0.3, R), (0.3, R), (0.42, R * 0.86), (0.2, R * 0.8), (0.2, r * 0.6), (1.3, r * 0.5)], m["iron"], 14, (True, True), tones=[0.8, 1.35, 1.4, 1.2, 0.7, 0.9, 1.2])
        p = at + w * k * (width / 2 + 1.7)
        x.loft([[p + e * a * r + up * b + w * k * q for a, b in ((-1.5, 0), (1.5, 0), (0.62, R + 0.9), (0.4, R + 1.6), (-0.4, R + 1.6), (-0.62, R + 0.9))] for q in (-0.3, 0.3)], m["frame"], points=[1.0, 1.0, 1.2, 1.4, 1.4, 1.2])
        x.turned(c + w * k * (width / 2 + 1.9), w * k, [(0, r * 0.5), (0.5, r * 0.5), (0.6, r * 0.3), (0.95, r * 0.3)], m["raw"], 7, (False, True), tones=[0.8, 1.2, 0.9, 1.2])
        x.box(Frame(p - up * 0.02, up, e), 1.7, r * 3.6, 0.45, m["frame"], 0.0, tone=1.15)
    if brake:
        k = c - w * (width / 2 - 0.55)
        x.turned(k, w, [(-0.6, R * 0.84), (-0.6, R * 0.98), (0.6, R * 0.98), (0.6, R * 0.84), (-0.6, R * 0.84)], m["lead"], 14, (False, False), tones=[0.7, 1.2, 1.2, 0.7, 0.7])
        x.box(Frame(k + e * R * 0.9, e, w), 1.4, 1.6, 0.8, m["raw"], 0.0, tone=1.0)
        foot = k + e * (R * 0.98 + 0.6)
        x.bar(foot - up * 0.4, foot + up * (R + 2.4) + e * 1.5, 0.42, 0.7, m["frame"], w, tones=[1.0, 1.3])
        x.bar(foot + up * (R + 1.5) + e * 1.27, foot + up * (R + 3.5) + e * 1.78, 0.6, 0.8, m["accent"], w, tones=[1.0, 1.1])
    if chain:
        q = width / 2 + 0.95
        big, small, r1, r2 = c + w * q, c + w * q - e * R * 1.75 - up * R * 0.35, R * 0.74, R * 0.32
        d = (small - big).normalized()
        side = w.cross(d)
        for p, rr in ((big, r1), (small, r2)):
            x.turned(p, w, [(-0.22, rr * 0.92), (-0.22, rr), (0.22, rr), (0.22, rr * 0.92)], m["raw"], 12, tones=[0.8, 1.0, 1.0, 0.8])
        for s in (-1, 1):
            a, b = big + side * s * (r1 + 0.12) + d * (r1 - r2) * 0.3, small + side * s * (r2 + 0.12) + d * (r1 - r2) * 0.1
            n = max(4, round((b - a).length / 0.75))
            for i in range(n):
                x.bar(a.lerp(b, (i + (0.05 if i % 2 else -0.2)) / n), a.lerp(b, (i + (0.95 if i % 2 else 1.2)) / n), *((0.62, 0.32) if i % 2 else (0.36, 0.2)), m["iron"], side, tones=[1.3, 1.3])
        x.turned(small - w * 0.2, w, [(0, 0.45), (1.6, 0.45)], m["raw"], 6)
        x.box(Frame(at - e * R * 1.75 + w * (width / 2 + 1.7), up, e), 1.0, 1.4, small.y - at.y + 0.6, m["frame"], 0.1, tone=1.0)
    x.oil.append((at, R * 2))
    return [x.done()]


def beam(name, m, at, length=28.0, height=16.0, tilt=10.0, facing="+z", crank=True, rod=True, size=None, mat=None):
    """THE WALKING BEAM of a pump: a thick girder rocking on a lattice post, the curved head at its facing end with its two cables and the polished rod, at the other
    two long arms down to the cranks with their counterweights on a cast gear case. at: the middle under the post, length over all, height of the
    pin, tilt: degrees its head is up."""
    at, up, fwd, mat = V(at), V((0, 1, 0)), _dir(facing), mat or m["frame"]
    side, a = up.cross(fwd), math.radians(tilt)
    pin = at + up * height
    k = length / 28 if size is None else size
    parts = mast(f"{name}_post", m, at, pin - up * 1.7 * k, height * 0.44, 3.4 * k, None, None, fwd, bent=False, patch=False)
    x = Mould(name)
    d, n = fwd * math.cos(a) + up * math.sin(a), up * math.cos(a) - fwd * math.sin(a)
    q = lambda t, v, u: pin + d * t + n * v + side * u
    x.box(Frame(pin - up * 1.8 * k, up, fwd), 3.8 * k, 3.6 * k, 0.6 * k, mat, 0.12, tone=1.1)       # the saddle
    for s in (-1, 1):
        x.loft([[pin + side * s * (1.5 + e) * k + fwd * u * k + up * v * k for u, v in ((-1.5, -1.3), (1.5, -1.3), (0.8, 0.7), (-0.8, 0.7))] for e in (0.0, 0.5)], m["iron"], points=[1, 1, 1.3, 1.3])
    x.turned(pin - side * 2.7 * k, side, [(0, 0.55 * k), (0.2, 0.75 * k), (5.2 * k, 0.75 * k), (5.4 * k, 0.55 * k)], m["raw"], 8, tones=[1.0, 1.2, 1.2, 1.0])
    R = length * 0.52
    for t0, t1, h0, h1 in ((-length * 0.44, 0, 1.7 * k, 3.1 * k), (0, R - 2.4 * k, 3.1 * k, 1.9 * k)):
        rings = []
        for t, h in ((t0, h0), (t1, h1)):
            w, f, b, v0 = 0.95 * k, 0.42 * k, 0.26 * k, 0.55 * k
            rings.append([q(t, v0 + v, u) for u, v in ((-w, -h / 2), (w, -h / 2), (w, -h / 2 + f), (b, -h / 2 + f), (b, h / 2 - f), (w, h / 2 - f), (w, h / 2), (-w, h / 2), (-w, h / 2 - f), (-b, h / 2 - f), (-b, -h / 2 + f), (-w, -h / 2 + f))])
        x.loft(rings, mat, points=[1.1, 1.1, 1.2, 0.7, 0.7, 1.2, 1.5, 1.5, 1.2, 0.7, 0.7, 1.2])
    for t in (-length * 0.22, length * 0.24):                                # stiffeners
        x.box(Frame(q(t, 0.55 * k, 0) - d * 0.15, d, n), 1.8 * k, 1.9 * k, 0.3, mat, 0.0, tone=1.1)
    lo, hi, steps = -0.46, 0.27, 7                                           # the head: an arc round the pin
    arc = [lo + (hi - lo) * i / (steps - 1) for i in range(steps)]
    out_ = [(R * math.cos(t), R * math.sin(t)) for t in arc]
    shape = out_ + [(R - 2.3 * k, R * math.sin(hi) * 0.86), (R - 4.4 * k, 1.5 * k), (R - 4.4 * k, -0.4 * k), (R - 2.2 * k, R * math.sin(lo) * 0.86)]
    x.loft([[q(t, v, u * k) for t, v in shape] for u in (-0.62, 0.62)], m["iron"], points=[1.2] * steps + [1.2, 0.9, 0.9, 1.1])
    rim = [[q((R + e * k) * math.cos(t), (R + e * k) * math.sin(t), u * k) for u, e in ((-1.1, 0.0), (1.1, 0.0), (1.1, 0.42), (-1.1, 0.42))] for t in arc]
    x.loft(rim, m["iron"], points=[0.9, 0.9, 1.5, 1.5])
    for t in (0.55, 0.85):
        for s in (-1, 1):
            x.rivet(q(R - 4.4 * k + 2.0 * k * t, 0.6 * k, s * 0.62 * k), side * s, m["raw"], 0.4 * k, 1.1)
    if rod:                                                                  # the bridle hangs where the arc's tangent is upright
        front = pin + fwd * (R + 0.55 * k)
        low = at.y + height * 0.36
        for u in (-0.75, 0.75):
            top = q((R + 0.55 * k) * math.cos(hi), (R + 0.55 * k) * math.sin(hi), u * k)
            x.pipe([top, front + side * u * k + up * 0.4, V((front.x, low, front.z)) + side * u * k], 0.2 * k, m["cable"], 5, 2.0, 2)
        foot = V((front.x, low, front.z))
        x.box(Frame(foot - up * 0.5 * k, up, fwd), 2.4 * k, 1.2 * k, 0.9 * k, m["accent"], 0.12, tone=1.0)
        x.pipe([foot + up * 1.4 * k, V((front.x, at.y, front.z))], 0.34 * k, m["raw"], 6)
    if crank:
        tail = q(-length * 0.42, 0.4 * k, 0)
        c = at - fwd * length * 0.40 + up * height * 0.36
        t = math.radians(200 - tilt * 6)
        o, r = fwd * math.cos(t) + up * math.sin(t), 2.9 * k
        x.turned(tail - side * 3.1 * k, side, [(0, 0.5 * k), (6.2 * k, 0.5 * k)], m["raw"], 7, tones=[1.1, 1.1])
        case = Frame(V((c.x, at.y, c.z)), up, fwd)
        x.rect(case, 3.6 * k, 5.6 * k, [(0, 0.5), (0.8, 0.5), (1.1, 0.0), (height * 0.36 + 1.2 * k, 0.0), (height * 0.36 + 1.8 * k, -0.7 * k)], m["iron"], 0.9 * k, 1, tones=[0.8, 1.2, 0.9, 1.1, 1.3])
        x.turned(c - side * 3.3 * k, side, [(0, 0.8 * k), (6.6 * k, 0.8 * k)], m["raw"], 8, tones=[1.0, 1.0])
        for s in (-1, 1):
            hub, e = c + side * s * 2.75 * k, side * s
            x.bar(hub - o * 0.8 * k, hub + o * (r + 0.8 * k), 0.9 * k, 1.5 * k, mat, e.cross(o), tones=[1.1, 1.3])
            p = o.cross(side)
            shape = [(0.6, -1.1), (-1.6, -2.3), (-4.1, -2.0), (-4.8, 0.0), (-4.1, 2.0), (-1.6, 2.3), (0.6, 1.1)]      # the weight, across from the pin
            x.loft([[hub + (o * u + p * v) * k + e * w * k for u, v in shape] for w in (0.1, 1.35)], m["iron"], points=[1.0, 1.2, 1.35, 1.4, 1.35, 1.2, 1.0])
            pinned = hub + o * r + e * 0.7 * k
            x.bar(pinned, tail + side * s * 3.45 * k, 0.55 * k, 0.95 * k, mat, fwd, tones=[1.1, 1.2])
            for z in (pinned, tail + side * s * 3.45 * k):
                x.turned(z - e * 0.1, e, [(0, 0.72 * k), (0.5 * k, 0.72 * k), (0.6 * k, 0.4 * k)], m["raw"], 7, (False, True), tones=[0.9, 1.2, 1.1])
        x.oil.append((c, 6 * k))
    return parts + [x.done()]


def pump(name, m, at, n=2, facing="+z", size=1.0, wheel="+x"):
    """A squat mud pump: a cast crankcase on a skid, n fluid ends before it with their capped valve pots, a rod in a fork to each, a flat pulley on the side wheel.
    at: the middle of its foot; about 7 wide (n=2), 11 long, 7 high at size 1."""
    at, fwd, up, k, x = V(at), _dir(facing), V((0, 1, 0)), size, Mould(name)
    f = Frame(at, fwd)
    side = f.across
    wide = (n * 2.9 + 1.2) * k
    p = lambda u, v, w: at + side * u * k + up * v * k + fwd * w * k
    for u in (-wide / 2 / k + 0.6, wide / 2 / k - 0.6):
        x.bar(p(u, 0.5, -5.2), p(u, 0.5, 6.2), 0.9 * k, 1.0 * k, m["frame"], tones=[1.2, 1.2])
    base = Frame(p(0, 0.9, -2.2), up, fwd)
    x.rect(base, wide, 5.6 * k, [(0, 0.35 * k), (0.6 * k, 0.35 * k), (0.8 * k, 0), (3.4 * k, 0), (4.9 * k, -0.9 * k), (5.2 * k, -1.7 * k)], m["iron"], 1.0 * k, 2, tones=[0.7, 1.15, 0.9, 1.05, 1.35, 1.3])
    _manhole(x, m, Frame(p(0, 6.0, -2.2), up, fwd), 1.15 * k, 0.3 * k, m["iron"], 6)
    for i in range(n):
        u = (i - (n - 1) / 2) * 2.9
        for s in (-0.75, 0.75):                                              # the fork over the rod
            x.bar(p(u + s, 2.4, 0.4), p(u + s, 2.4, 3.2), 0.4 * k, 0.8 * k, m["frame"], tones=[1.2, 1.2])
        x.turned(p(u, 2.4, 0.2), fwd, [(0, 0.42 * k), (1.5 * k, 0.42 * k), (1.5 * k, 0.75 * k), (2.1 * k, 0.75 * k), (2.1 * k, 0.36 * k), (3.3 * k, 0.36 * k)], m["raw"], 7, tones=[1.0, 1.1, 1.1, 1.2, 0.9, 1.0])
        x.rect(Frame(p(u, 0.9, 4.5), up, fwd), 2.5 * k, 3.0 * k, [(0, 0.1), (3.6 * k, 0), (4.0 * k, -0.3 * k)], m["lead"], 0.5 * k, 1, tones=[0.7, 1.05, 1.25])
        x.turned(p(u, 4.8, 4.5), up, [(0, 0.85 * k), (0.7 * k, 0.85 * k), (0.7 * k, 1.15 * k), (1.2 * k, 1.15 * k), (1.35 * k, 0.9 * k), (1.35 * k, 0.45 * k), (1.8 * k, 0.45 * k)], m["flange"], 8, (False, True), tones=[0.7, 0.8, 1.2, 1.5, 1.3, 1.0, 1.3])
        x.turned(p(u, 2.4, 5.9), fwd, [(0, 1.05 * k), (0.4 * k, 1.05 * k), (0.5 * k, 0.8 * k)], m["flange"], 8, (False, True), tones=[0.9, 1.4, 1.2])
    e = _dir(wheel)
    c = p(0, 3.9, -2.9) + e * (wide / 2 + 0.2)
    x.turned(c, e, [(0, 0.7 * k), (0.7 * k, 0.7 * k), (0.7 * k, 2.3 * k), (0.4 * k, 2.4 * k), (0.4 * k, 2.8 * k), (2.0 * k, 2.8 * k), (2.0 * k, 2.4 * k), (1.3 * k, 2.3 * k), (1.3 * k, 0.6 * k), (1.9 * k, 0.5 * k)], m["frame"], 12, (False, True), tones=[0.8, 0.8, 0.8, 1.0, 1.4, 1.4, 1.2, 0.7, 0.9, 1.3])
    x.oil.append((at, 8 * k))
    return [x.done()]


def flare(name, m, at, height=24.0, r=0.8, lean=(0.0, 0.0, -1.5), guys=(), burnt=True):
    """The exhaust: a tall thin stack from at (its foot flange) with a burnt cage round its mouth. lean: how far its mouth is off; guys: game points to which its
    cables run (two or three)."""
    x, at = Mould(name), V(at)
    top = at + V(lean) + V((0, height, 0))
    d = (top - at).normalized()
    x.turned(at, d, [(0, r * 2.2), (0.45, r * 2.2), (0.5, r * 1.15), (1.0, r)], m["flange"], 8, tones=[0.7, 1.3, 1.0, 0.9])
    n = (top - at).length
    x.turned(at, d, [(0.4, r), (n * 0.45, r), (n * 0.7, r), (n, r * 1.02), (n, r * 0.78), (n - 1.7, r * 0.78)], m["burnt"] if burnt else m["lead"], 8, (False, False), tones=[0.62, 0.7, (0.62, 0.52, 0.48), (0.25, 0.24, 0.24), 0.24, 0.15])
    x.flange(at + d * n * 0.42, d, r, m["flange"], 8, studs=5)
    c = top - d * r * 1.2
    x.turned(c, d, [(-0.5, r * 1.02), (-0.3, r * 1.9), (0.3, r * 1.9), (0.5, r * 1.02)], m["burnt"], 8, (False, False), tones=[0.4, 0.62, 0.62, 0.4])
    ex, ey, _ = _axes(d)
    for i in range(6):                                                       # the cage
        a = math.tau * i / 6
        o = ex * math.cos(a) + ey * math.sin(a)
        t = ey * math.cos(a) - ex * math.sin(a)
        pts = [(c + o * r * 1.7, 0.26), (c + o * r * 2.7 + d * r * 2.2, 0.26), (c + o * r * 1.9 + d * r * 4.6, 0.22)]
        x.loft([[p + t * u * w + o * v * w for u, v in ((-1.2, -0.7), (1.2, -0.7), (1.2, 0.7), (-1.2, 0.7))] for p, w in pts], m["burnt"], tones=[0.5, 0.42, 0.6])
    for t, q in ((2.2, 2.75), (4.5, 2.0)):
        x.turned(c + d * r * t, d, [(-0.24, r * q), (-0.24, r * q + 0.24), (0.24, r * q + 0.24), (0.24, r * q), (-0.24, r * q)], m["burnt"], 8, (False, False), tones=[0.3, 0.55, 0.6, 0.35, 0.3])
    x.turned(top - d * 1.5, d, [(0, r * 0.9), (0.02, r * 0.02)], m["hole"], 8, (False, False), tones=[0.3, 0.3])
    if guys:
        y = at + d * n * 0.74
        x.turned(y, d, [(-0.4, r), (-0.4, r + 0.3), (0.4, r + 0.3), (0.4, r)], m["frame"], 8, (False, False), tones=[0.8, 1.4, 1.4, 0.8])
        for g in guys:
            g = V(g)
            x.turned(y, g - y, [(0.5, 0.14), ((g - y).length, 0.14)], m["cable"], 5, (False, False), tones=[1.1, 1.1])
            x.turned(g + (y - g).normalized() * 1.2, y - g, [(0, 0.14), (0.2, 0.36), (1.9, 0.36), (2.1, 0.14)], m["raw"], 6, tones=[1.0, 1.0, 1.0, 1.0])
    x.soot.append((top + d * r * 3, r * 9))
    return [x.done()]


def lump(x, m, at, r):
    """A lump of coal, its foot buried, but for what a slope leaves of it."""
    ex, ey, w = _axes(V((RNG.uniform(-0.5, 0.5), 1, RNG.uniform(-0.5, 0.5))))
    turn = RNG.uniform(0, 6)
    ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / 5) + ey * math.sin(turn + math.tau * i / 5)) * r * g * RNG.uniform(0.75, 1.2) for i in range(5)]
    x.loft([ring(-0.35, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], m["coal"], shade=RNG.uniform(0.8, 1.75), caps_tone=(0.6, 1.25), wrap=False)


def bit(name, m, at, axis="-y", r=3.0, kind="cones", mat=None):
    """The drill bit, its shank at at, looking along axis, r its radius: "cones" (three toothed cones in their legs) or "tail" (a fishtail: two broad blades). About
    2.6 r long. Black with oil."""
    x, at, d, mat = Mould(name), V(at), _dir(axis), mat or m["iron"]
    ex, ey, _ = _axes(d)
    x.turned(at, d, [(0, r * 0.5), (r * 0.25, r * 0.58), (r * 0.55, r * 0.58), (r * 0.55, r * 0.42), (r * 0.8, r * 0.42), (r * 1.05, r * 0.72), (r * 1.4, r * 0.7), (r * 1.55, r * 0.3)], m["raw"], 9, tones=[0.9, 1.1, 1.2, 0.7, 0.8, 1.2, 0.9, 0.5])
    if kind == "tail":
        for s in (0, 1):
            o, q = (ex if s == 0 else ey), (ey if s == 0 else -ex)
            for k in (-1, 1):
                shape = [(0.12, 0.7, 0.16), (0.55, 0.95, 0.2), (1.0, 1.8, 0.16), (0.86, 2.45, 0.1), (0.1, 2.75, 0.1), (0.05, 1.2, 0.3)]
                x.loft([[at + d * v * r + o * k * u * r + q * (e * w + k * (v - 1) * 0.12) * r for u, v, w in shape] for e in (-1, 1)], mat, points=[0.9, 1.2, 1.45, 1.7, 1.7, 0.8])
        return [x.done()]
    for i in range(3):
        a = math.tau * i / 3 + 0.4
        o = ex * math.cos(a) + ey * math.sin(a)
        t = ey * math.cos(a) - ex * math.sin(a)
        x.loft([[at + d * v * r + o * u * r + t * w * z * r for u, w in ((0.30, -1), (0.98, -0.8), (0.98, 0.8), (0.30, 1))] for v, z in ((0.95, 0.30), (1.5, 0.34), (2.15, 0.26))], mat, points=[0.8, 1.35, 1.35, 0.8])
        c, w = at + d * r * 2.0 + o * r * 0.78, (d * 0.42 - o).normalized()     # a cone on its pin, its tip to the middle
        prof = [(-0.05, 0.40), (0.05, 0.62), (0.32, 0.60), (0.62, 0.40), (0.86, 0.12)]
        x.turned(c, w, [(u * r, v * r) for u, v in prof], mat, 9, tones=[0.6, 1.2, 1.0, 1.0, 1.3])
        fx, fy, w = _axes(w)
        for u, v, n, z in ((0.17, 0.60, 9, 0.21), (0.47, 0.49, 7, 0.18), (0.74, 0.25, 4, 0.15)):
            for j in range(n):
                b = math.tau * (j + 0.3 * z) / n
                g = fx * math.cos(b) + fy * math.sin(b)
                h = (g + w * 0.35).normalized()
                p, s = c + w * u * r + g * v * r * 0.97, g.cross(w)
                ring = [p + (s * k1 * 0.75 + w * k2) * z * r * 0.62 for k1, k2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                tip = p + h * z * r * 1.35
                x.new()
                for q in range(4):
                    x.face([ring[q], ring[(q + 1) % 4], tip], m["raw"], None, [0.6, 0.6, 1.5], ring[q] + ring[(q + 1) % 4] - p * 2 + h * 0.1)
    x.oil.append((at + d * r * 1.6, r * 2.2))
    return [x.done()]


def rods(name, m, a, b, n=6, r=0.62, rack=True, up="+y", mat=None):
    """Drill pipes stacked from a to b (the middle under the stack): n of them in layers, each with its thick joint at one end (turned about, one sticking out), in a
    rack of two forks."""
    a, b, x = V(a), V(b), Mould(name)
    d, u = (b - a).normalized(), _dir(up)
    u = (u - d * u.dot(d)).normalized()
    s, long = u.cross(d), (b - a).length
    row = max(2, math.ceil(math.sqrt(n * 1.6)))
    pitch, left, layer = r * 2.75, n, 0
    while left > 0:
        k = min(left, row - layer % 2)
        for i in range(k):
            c = s * (i - (k - 1) / 2) * pitch + u * (r * 1.4 + 0.5 + layer * r * 2.4)
            slip, way = RNG.uniform(-0.5, 0.5) + (1.6 if RNG.random() < 0.2 else 0), 1 if (i + layer) % 2 else -1
            p = (a if way > 0 else b) + c + d * slip
            x.turned(p, d * way, [(0, r * 0.7), (0, r * 1.32), (r * 3.0, r * 1.32), (r * 3.7, r), (long - 1.0, r), (long - 0.9, r * 0.7), (long, r * 0.62)], mat or m["lead"], 7, tones=[0.4, 1.1, 1.2, 0.9, 1.0, 0.8, 1.0], shade=_off(0.16))
        left, layer = left - k, layer + 1
    if rack:
        w, h = row * pitch / 2 + 0.35, layer * r * 2.4 + r + 1.0
        for t in (0.2, 0.8):
            c = a.lerp(b, t)
            x.bar(c - s * (w + 0.5) + u * 0.25, c + s * (w + 0.5) + u * 0.25, 0.9, 0.5, m["frame"], u, tones=[1.2, 1.2])
            for k in (-1, 1):
                x.bar(c + s * k * w, c + s * k * (w + 0.12) + u * h, 0.42, 0.9, m["frame"], s, tones=[1.0, 1.35])
    return [x.done()]


def hose(name, m, points, r=0.9, couplings=True):
    """A ribbed hose through game points (put a low point between its ends: it hangs), a clamped coupling at each end."""
    x = Mould(name)
    path = _bent([V(p) for p in points], 1e3, 5)
    at = [0.0]
    for a, b in zip(path, path[1:]):
        at.append(at[-1] + (b - a).length)
    n = max(3, round(at[-1] / (r * 1.5)))

    def spot(q):
        i = next((j for j in range(len(path) - 1) if q <= at[j + 1] + 1e-6), len(path) - 2)
        return path[i].lerp(path[i + 1], (q - at[i]) / max(1e-6, at[i + 1] - at[i]))
    line, radii, tones = [], [], []
    for i in range(n):
        for t, k, tone in ((0.12, 0.9, 1.1), (0.5, 1.06, 1.7)):
            line.append(spot(at[-1] * (i + t) / n)), radii.append(r * k), tones.append(tone)
    rings, _ = _sweep(line, radii, 8)
    x.loft(rings, m["oil"], tones=tones)
    if couplings:
        for p, q in ((path[0], path[1]), (path[-1], path[-2])):
            x.turned(p, q - p, [(-0.3, r * 0.9), (-0.3, r * 1.4), (0.5, r * 1.4), (0.55, r * 1.18), (1.7, r * 1.18), (1.7, r)], m["raw"], 6, (True, False), tones=[0.9, 1.1, 1.2, 0.8, 1.1, 0.8])
    return [x.done()]


def barrel(name, m, at, r=2.3, h=6.6, axis="+y", mat=None):
    """An oil barrel with its two rolled ribs, at the middle of its foot (axis "+y") or of one end."""
    x = Mould(name)
    x.turned(at, axis, [(0, r * 0.94), (0, r), (0.35, r), (0.4, r * 0.95), (h * 0.33 - 0.25, r * 0.95), (h * 0.33, r * 1.05), (h * 0.33 + 0.25, r * 0.95), (h * 0.67 - 0.25, r * 0.95), (h * 0.67, r * 1.05), (h * 0.67 + 0.25, r * 0.95), (h - 0.4, r * 0.95), (h - 0.35, r), (h, r), (h, r * 0.92), (h - 0.3, r * 0.9)],
             mat or m["other"], 12, shade=0.78, tones=[0.8, 1.2, 1.2, 0.8, 0.95, 1.3, 0.85, 0.95, 1.3, 0.85, 0.95, 1.2, 1.4, 1.2, 0.6], caps_tone=(1, 0.8), place=(RNG.random(), 0.2))
    ex, ey, w = _axes(axis)
    x.turned(V(at) + w * (h - 0.3) + ex * r * 0.55, w, [(0, 0.36), (0.3, 0.36)], m["raw"], 6, (False, True))
    return [x.done()]


def roll(name, m, at, axis="+x", length=7.0, radius=1.15, mat=None):
    """A bedroll (or a rolled canvas: mat=m["canvas"]) in two straps."""
    x, at = Mould(name), V(at)
    ex, ey, w = _axes(axis)
    rings = [[at + w * t * length + (ex * math.cos(math.tau * i / 9) + ey * math.sin(math.tau * i / 9) * 0.9) * radius * q * _off(0.04) for i in range(9)] for t, q in ((-0.5, 0.62), (-0.46, 0.94), (-0.28, 0.86), (0.0, 1.04), (0.28, 0.86), (0.46, 0.96), (0.5, 0.6))]
    x.loft(rings, mat or m["hide"], tones=[0.8, 1.05, 0.9, 1.05, 0.9, 1.05, 0.8])
    for t in (-0.28, 0.28):
        x.turned(at + w * t * length, w, [(-0.28, radius * 0.86), (-0.26, radius * 0.97), (0.26, radius * 0.97), (0.28, radius * 0.86)], m["leather"], 9, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    return [x.done()]
