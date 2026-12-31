"""The Goby's scrap armour: plates from whatever lay about the yard, hung outside its rim on straps bent over it, two either side of the crew and one on each
shoulder of the bow: lengths cut from some barge's side, a locker's door, ribbed sheets, a bare one; and one before the helmsman, on the frame over the
console. Everything is in the game's vehicle space, as in goby_boat.py. The straps keep clear of the hull's frames, of both benches and of the winch's crank.
"""
import math
import os
import random
import sys
from functools import partial

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bargekit as bk  # noqa: E402
from bargekit import Frame  # noqa: E402
from goby_boat import CONSOLE_FRONT, CONSOLE_TOP, CONSOLE_X  # noqa: E402
from goby_plate import STRIPS, Iron, along, shell, spot  # noqa: E402

THICK = 0.2


def sheet(x, f, us, low, high, mat, strip, tones=None, inside=None, bend=None, dent=0.05, thick=THICK):
    """A plate on the frame f, its back on it: from us[0] to us[-1] across, low(u) and high(u) its lower and upper edge; bend(u, v): how far it stands out."""
    seed = bk.RNG.random() * 40
    bend = bend or (lambda u, v: 0.0)
    face, back = [], []
    for u in us:
        a, b = low(u), high(u)
        col = [a + (b - a) * k for k in (0, 0.33, 0.67, 1)]
        off = [bend(u, v) + dent * noise.noise(Vector((u * 0.5, v * 0.5, seed))) for v in col]
        face.append([f.p(u, v, o + thick) for v, o in zip(col, off)])
        back.append([f.p(u, v, o) for v, o in zip(col, off)])
    shell(x, face, back, mat, strip, tones or [0.95, 1.0, 1.0, 1.0], None, inside)


def across(w, n):
    return [-w / 2 + w * i / n for i in range(n + 1)]


def barge(x, m, f, w, h, rng, strips=(1, 2)):
    """A length cut out of a barge's side: two strakes, the upper one lapped over the lower, their rivets, a strap over a joint; one corner burnt off."""
    skin, iron, mid = m["skin"], m["rim"], h * 0.5
    us = [*across(w, 4)[:-1], w / 2 - 1.3, w / 2]
    cut = lambda u: 1.1 * max(0.0, (u - (w / 2 - 1.3)) / 1.3)  # noqa: E731
    sheet(x, f, us, lambda u: 0.0, lambda u: mid + 0.2, skin, STRIPS[strips[1]])
    g = f.moved(w=THICK)
    sheet(x, g, us, lambda u: mid - 0.25, lambda u: h - cut(u), skin, STRIPS[strips[0]])
    for q in range(round(w / 0.95)):
        u = -w / 2 + (q + 0.5) * w / round(w / 0.95)
        x.rivet(f.p(u, mid + 0.02, 2 * THICK), f.out, skin, 0.14, 1.3)
        if h - cut(u) - 0.35 > mid + 0.8:
            x.rivet(f.p(u, h - cut(u) - 0.35, 2 * THICK), f.out, skin, 0.14, 1.3)
    u = -w * 0.17
    x.bar(f.p(u, mid - 0.1, 2 * THICK + 0.08), f.p(u, h - 0.1, 2 * THICK + 0.08), 0.95, 0.2, iron, f.out, tones=[1.0, 1.1])
    for k in range(4):
        for s in (-0.28, 0.28):
            x.rivet(f.p(u + s, mid + 0.25 + (h - mid - 0.7) * k / 3, 2 * THICK + 0.18), f.out, iron, 0.12, 1.3)


def leaf(x, m, f, w, h, rng):
    """A locker's door: a painted leaf in a frame of flat iron, its hinges still on it, its handle."""
    paint, iron = m["leaf"], m["rim"]
    sheet(x, f, across(w, 4), lambda u: 0.0, lambda u: h, paint, STRIPS[0], [0.92, 1.0, 1.0, 1.05], (STRIPS[2], paint, 0.9), dent=0.03)
    t = THICK + 0.07
    for a, b in (((-w / 2 + 0.3, 0.3), (w / 2 - 0.3, 0.3)), ((-w / 2 + 0.3, h - 0.3), (w / 2 - 0.3, h - 0.3)), ((-w / 2 + 0.3, 0.6), (-w / 2 + 0.3, h - 0.6)), ((w / 2 - 0.3, 0.6), (w / 2 - 0.3, h - 0.6))):
        x.bar(f.p(*a, t), f.p(*b, t), 0.6, 0.16, iron, f.out, tones=[1.0, 1.1])
        n = max(2, round(math.dist(a, b) / 1.3))
        for k in range(n):
            q = (k + 0.5) / n
            x.rivet(f.p(a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q, t + 0.07), f.out, iron, 0.12, 1.3)
    for v in (h * 0.24, h * 0.76):
        x.bar(f.p(-w / 2 - 0.36, v, t + 0.14), f.p(-w / 2 + 2.0, v, t + 0.14), 0.62, 0.16, iron, f.out, tones=[1.2, 1.0])
        x.turned(f.p(-w / 2 - 0.4, v - 0.42, t + 0.06), f.up, [(0, 0.2), (0.84, 0.2)], iron, 8, tones=[1.0, 1.2])
    x.pipe([f.p(w / 2 - 1.3, h * 0.42, t), f.p(w / 2 - 1.3, h * 0.42, t + 0.45), f.p(w / 2 - 1.3, h * 0.6, t + 0.45), f.p(w / 2 - 1.3, h * 0.6, t)], 0.1, m["bare"], 6, 0.2)


def ribbed(x, m, f, w, h, rng):
    """A ribbed sheet with the last of its paint, two flat irons across it, its lower edge eaten away in places."""
    mat, iron, n = m["leaf"], m["rim"], max(4, round(w / 1.05))
    us, off = [], {}
    for i in range(n):
        for a, o in ((0.0, 0.0), (0.22, 0.34), (0.5, 0.34), (0.72, 0.0)):
            us.append(-w / 2 + (i + a) * w / n)
            off[us[-1]] = o
    us.append(w / 2)
    off[us[-1]] = 0.0
    eaten = {u: 0.35 * max(0.0, noise.noise(Vector((u * 0.7, 3.0, 9.0)))) for u in us}
    sheet(x, f, us, lambda u: eaten[u], lambda u: h, mat, STRIPS[2], [0.8, 1.0, 1.0, 1.1], (STRIPS[3], iron, 0.9), lambda u, v: off[u], 0.0, 0.12)
    for v in (h * 0.2, h * 0.82):
        x.bar(f.p(-w / 2 - 0.1, v, 0.53), f.p(w / 2 + 0.1, v, 0.53), 0.7, 0.15, iron, f.out, tones=[1.0, 1.1])
        for i in range(0, n, 2):
            x.rivet(f.p(-w / 2 + (i + 0.36) * w / n, v, 0.6), f.out, iron, 0.13, 1.3)


def bare(x, m, f, w, h, rng, cut=0.0, patch=(0.2, "leaf", 1)):
    """A bare sheet, its lower corner forward burnt off by cut, an angle iron along its head, a patch riveted on it: where across it (a share of its width),
    of what and with how much paint left (STRIPS)."""
    mat, iron = m["rusty"], m["rim"]
    us = [-w / 2, *([-w / 2 + 1.3] if cut else []), -w * 0.1, w * 0.2, w / 2]
    sheet(x, f, us, lambda u: cut * max(0.0, (-w / 2 + 1.3 - u) / 1.3), lambda u: h, mat, STRIPS[3], [0.85, 1.0, 1.05, 1.05], dent=0.07)
    x.bar(f.p(-w / 2 - 0.05, h - 0.32, THICK + 0.08), f.p(w / 2 + 0.05, h - 0.32, THICK + 0.08), 0.7, 0.17, iron, f.out, tones=[1.0, 1.1])
    x.bar(f.p(-w / 2 - 0.05, h + 0.05, 0.13), f.p(w / 2 + 0.05, h + 0.05, 0.13), 0.62, 0.15, iron, f.up, tones=[1.1, 1.2])
    n = round(w / 1.1)
    for i in range(n):
        x.rivet(f.p(-w / 2 + (i + 0.5) * w / n, h - 0.34, THICK + 0.16), f.out, iron, 0.13, 1.3)
    pw, ph = w * 0.34, h * 0.4
    g = Frame(f.p(w * patch[0], h * 0.13, THICK), f.out, f.up + f.across * 0.06)
    sheet(x, g, across(pw, 2), lambda u: 0.0, lambda u: ph, m[patch[1]], STRIPS[patch[2]], dent=0.0, thick=0.13)
    for u in (-pw / 2 + 0.25, 0.0, pw / 2 - 0.25):
        for v in (0.25, ph - 0.25):
            x.rivet(g.p(u, v, 0.13), g.out, iron, 0.12, 1.3)


def straps(x, m, f, us, rim, high, heads):
    """The straps it hangs on: up its back from the rim, over that and down inside, bolted through at both ends. rim: the rim's middle over the plate's foot;
    heads: where on the plate's face the bolts' heads lie, (up, out)."""
    iron, up = m["rim"], rim + 0.53
    for u in us:
        for a, b in (((rim + 0.45, -0.09), (high, -0.09)), ((up, -0.01), (up, -1.1)), ((up + 0.08, -1.05), (rim - 1.15, -1.0))):
            x.bar(f.p(u, *a), f.p(u, *b), 0.75, 0.16, iron, f.out if a[0] != b[0] else f.up, tones=[1.1, 1.1])
        x.turned(f.p(u, rim - 0.85, -0.7), -f.out, [(0.0, 0.15), (0.24, 0.15)], m["bare"], 6, (False, False))
        x.bolt(f.p(u, rim - 0.85, -1.06), -f.out, m["bare"], 0.17, 0.14)
        for v, w in heads:
            x.bolt(f.p(u, v, -0.15), -f.out, m["bare"], 0.15, 0.12)
            x.bolt(f.p(u, v, w), f.out, m["bare"], 0.17, 0.14)


def hung(side, z, w, low, high, turn=0.0):
    """The frame of a plate w wide whose middle hangs outside the rim at z, its foot low under the rim's middle and its head high over it (both along the hull's side);
    turn: how far it hangs askew, in degrees."""
    p, n = spot(along(z), 1.0, 0.05, side)
    up = (p - spot(along(z), 0.4, 0.05, side)[0]).normalized()
    up = (up - n * up.dot(n)).normalized()
    f = Frame(p + n * 0.5, n, up)
    a = math.radians(turn)
    f = Frame(f.at, n, f.up * math.cos(a) + f.across * math.sin(a))
    return f.moved(v=-low), low + high


def scrap(m):
    """The plates: two a side by the bench and the console, one a side on the bow, and the helmsman's."""
    rng, x = random.Random(5), Iron("scrap")
    bk.reseed(5)
    # Side, where (z), how wide, how far under and over the rim, how askew, what it is, where its straps are (z).
    for side, z, w, low, high, turn, make, at in (
            (-1, -12.5, 7.5, 2.95, 3.2, -0.8, leaf, (-15.4, -9.35)), (-1, -5.3, 6.4, 2.8, 2.3, 1.4, ribbed, (-6.8, -2.8)),
            (1, -12.6, 7.4, 2.95, 3.3, 1.0, barge, (-15.4, -9.4)), (1, -5.4, 6.3, 2.8, 2.35, -1.4, partial(bare, cut=1.0), (-6.8, -2.9)),
            (-1, 20.2, 6.4, 2.4, 2.75, -1.0, barge, (18.3, 22.4)), (1, 17.9, 6.0, 2.4, 2.8, 1.2, ribbed, (16.2, 20.35))):
        f, h = hung(side, z, w, low, high, turn)
        make(x, m, f, w, h, rng)
        top = low + min(high - 0.5, 2.3)
        heads = {barge: ((low + 0.8, 2 * THICK), (top - 0.4, 2 * THICK)), ribbed: ((h * 0.82, 0.6),), leaf: ((low + 0.8, THICK), (top - 0.4, THICK))}
        straps(x, m, f, [(zz - z) / f.across.z for zz in at], low, top, heads.get(make, ((low + 0.75, THICK), (h - 0.32, THICK + 0.16))))
    # The helmsman's: its foot on the lip of the console's lid, two hooks over the frame's top bar.
    lean = Vector((0, 4.04, -0.7)).normalized()
    out = Vector((0, 0.7, 4.04)).normalized()
    f = Frame((CONSOLE_X, CONSOLE_TOP - 1.3, CONSOLE_FRONT + 0.6), out, lean)
    bare(x, m, f, 5.8, 4.9, rng, patch=(-0.22, "rim", 3))
    for u in (-1.35, 1.35):
        for a, b in (((2.6, -0.09), (5.6, -0.09)), ((5.62, -0.02), (5.62, -1.62)), ((5.7, -1.55), (4.75, -1.55))):
            x.bar(f.p(u, *a), f.p(u, *b), 0.75, 0.16, m["rim"], f.out if a[0] != b[0] else f.up, tones=[1.1, 1.1])
        x.bolt(f.p(u, 3.2, THICK), f.out, m["bare"], 0.16, 0.13)
    return [x.done()]
