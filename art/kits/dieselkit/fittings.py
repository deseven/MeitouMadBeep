"""Small things bolted on: visors, gauges, searchlights, chests."""
import math

from kits.dieselkit.base import Mould
from kits.mouldkit import rrect
from kits.platekit import RNG, V, _light, Frame


def _visor(x, m, f, w, h, depth, mat, plate=True):
    if plate:
        x.rect(f, w + 2.0, h + 2.2, [(-1.2, 0), (0.42, 0), (0.55, -0.16)], mat, None, None, tones=[0.8, 1.1, 1.0], v=0.25)
    x.new().face([f.p(u, v, 0.63) for u, v in rrect(w, h, h * 0.45, 2)], m["hole"], None, 0.55, f.out)
    top = h / 2
    side = [(top - 0.02, 0.4), (top - 0.12, depth - 0.25), (top + 0.12, depth), (top + 0.62, depth * 0.86), (top + 1.05, 0.4)]
    rings = []
    for u, k in ((-w / 2 - 0.85, 0.42), (-w / 2 - 0.35, 0.86), (-w * 0.22, 1.0), (w * 0.22, 1.0), (w / 2 + 0.35, 0.86), (w / 2 + 0.85, 0.42)):
        drop = (1 - k) * 0.55
        rings.append([f.p(u, v - drop, 0.4 + (e - 0.4) * k) for v, e in side])
    x.loft(rings, mat, side=[0.6, 1.2, 1.3, 1.1, 1.0])
    x.bar(f.p(-w / 2 - 0.3, -top - 0.16, 0.72), f.p(w / 2 + 0.3, -top - 0.16, 0.72), 0.3, 0.55, mat, f.up, tones=[1.15, 1.15])
    for u in (-w / 2 - 0.55, w / 2 + 0.55):
        x.rivet(f.p(u, -top - 0.35, 0.52), f.out, mat)


def visor(name, m, frame, w=7.0, h=1.1, depth=2.0, mat=None):
    """The viewing slit: a dark slot under a heavy cast brow, on its own bolted plate; it goes on a panel, a cab or a shell (on())."""
    x = Mould(name)
    _visor(x, m, frame, w, h, depth, mat or m["iron"])
    return [x.done()]


def gauges(name, m, at, facing="-z", n=3, r=0.95, up=None):
    """A cluster of dials in a cast plate, looking towards facing: one bigger, its needle in the dull yellow."""
    x, f = Mould(name), Frame(at, facing, up)
    sizes = [r * (1.25 if i == n // 2 else 0.9) for i in range(n)]
    wide = sum(s * 2.35 for s in sizes)
    x.rect(f, wide + 0.7, r * 3.3, [(-0.5, 0), (0.25, 0), (0.42, -0.2)], m["iron"], None, 2, (True, True), tones=[0.8, 1.15, 1.0])
    u = -wide / 2
    for i, s in enumerate(sizes):
        u += s * 1.175
        p = f.p(u, 0, 0.4)
        x.turned(p, f.out, [(0, s), (0.36, s), (0.42, s * 0.84), (0.2, s * 0.8)], m["raw"], 9, (False, True), tones=[0.8, 1.2, 1.1, 0.6], caps_mat=(None, m["accent"]), caps_tone=(1, 0.85))
        a = RNG.uniform(0.3, 2.8)
        d, e = f.across * math.cos(a) + f.up * math.sin(a), f.up * math.cos(a) - f.across * math.sin(a)
        c = p + f.out * 0.27
        x.new().face([c - e * s * 0.13 - d * s * 0.2, c - e * s * 0.02 + d * s * 0.68, c + e * s * 0.13 - d * s * 0.2], m["yellow"] if i == n // 2 else m["hole"], None, 0.8, f.out)
        u += s * 1.175
    return [x.done()]


def search(name, m, at, along="+z", r=2.0, foot=1.5, mat=None):
    """The searchlight: at is the middle of its drum, along the way it shines; it hangs in a fork on a post foot units high."""
    f, x, mat = Frame(at, along), Mould(name), mat or m["iron"]
    _light(x, m, f, r, mat, 2)
    up = V((0, 1, 0))
    s, base = f.across, V(at) - up * r * 1.55
    x.pipe([V(at) + s * r * 1.32 + up * r * 0.22, base + s * r * 1.32, base - s * r * 1.32, V(at) - s * r * 1.32 + up * r * 0.22], r * 0.2, m["frame"], 6, r * 0.7, 2)
    for k in (-1, 1):
        x.turned(V(at) + s * k * r * 0.95, s * k, [(0, r * 0.3), (r * 0.62, r * 0.3), (r * 0.66, r * 0.2)], m["raw"], 7, (False, True))
    x.turned(base - up * (foot + r * 0.1), up, [(0, r * 0.62), (0.35, r * 0.62), (0.45, r * 0.3), (foot + r * 0.12, r * 0.3)], m["frame"], 8, tones=[0.8, 1.1, 0.9, 1.0])
    return [x.done()]


def crate(name, m, lo, hi, mat=None):
    """The tool chest: a riveted box with a rolled lid and two clasps."""
    lo, hi, x, mat = V(lo), V(hi), Mould(name), mat or m["other"]
    c, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
    f = Frame((c.x, lo.y, c.z), "+y", "+z")
    x.rect(f, w, d, [(0, -0.1), (h * 0.7, 0), (h * 0.7, 0.2), (h * 0.9, 0.2), (h, -0.2)], mat, min(w, d) * 0.16, 1, tones=[0.8, 1.0, 1.2, 1.15, 1.1], caps_tone=(1, 0.95))
    for u in (-0.28, 0.28):
        x.box(Frame((c.x + u * w, lo.y + h * 0.68, hi.z + 0.1), "+z"), 0.9, 1.5, 0.35, m["iron"], 0.1)
    return [x.done()]
