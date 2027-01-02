"""The hives' kit: nests that move. Daub is drawn tight over a few bent boughs, like a wet hide over tent poles, and dries there: a rough skin, hollow between
its boughs, pulled out into a BLUNT CROOKED HORN wherever one pushes from inside. The signs it is known by: that DRAWN SKIN, the ROUND MOUTH in a pinched rim
(the only kind of opening there is), POLES that go on past the skin, and WEBS of thread between horn, pole and edge. No box, no straight edge, no plate, no
rivet, no plank wall, no symmetry worth the name. Made by a people that all think alike and never measured anything: dry, light, brittle, and quite sound.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, bakes, lets the resin run and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
    from common.blendkit import reset, write_tiled_materials
    from kits.nestkit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("earth", "paper")                                                    # the daub's finish, and m["other"], the second one
    lumps = [ball((0, 8, -5), (9.5, 8, 13)),                                           # the fat body
             horn([(3, 13, -11), (5, 22, -14), (3, 27, -19)], 5, 2.0),                 # a crooked chimney
             horn([(-6, 9, -12), (-13, 11, -21)], 3.6, 1.6), horn([(7, 7, -11), (15, 6, -21)], 3.6, 1.5),        # two corners drawn out behind
             horn([(5, 7, 4), (10, 5, 18)], 3.4, 1.6), horn([(-5, 7, 4), (-9, 4, 19)], 3.4, 1.5)]                # and two in front
    parts = nest("body", m, lumps, [mouth((0, 11, 6), (0, 0.35, 1), 6.8, 12), mouth((3, 28, -20), (-0.3, 0.8, -0.6), 1.5, 4), mouth((9, 9, -5), "+x", 2.6, 5)], pull=9)
    parts += pole("p1", m, (-10, 9, -16), (-19, 19, -27), 1.3) + pole("p2", m, (4, 20, -13), (1, 38, -17), 1.2)      # they come out of the horns
    parts += web("w1", m, [(-12, 11, -19), (-18, 18, -26)], [(1, 14, -16), (3, 26, -18)], 6)                         # from the pole to the chimney
    parts += seat("driver", m, (0, 2.6, -1), floor=2) + helm("helm", m, (0, 2.6, -1), 8)                             # at the seat's point of the .cs
    parts += comb("comb", m, on(lumps, (-9, 8, -4), "-x"), 9, 6) + jar("jar", m, (7, 12.5, -9), 0.8)
    for s in (-1, 1):
        parts += pole(f"axle{s}", m, (s * 3, 0.5, 13), (s * 13, 0, 14), 1.6, 1.2) + pole(f"axle{s}b", m, (s * 3, 0.5, -15), (s * 13, 0, -16), 1.6, 1.2)
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)           # used + used2 + ... when there are several meshes

How it works: a lump is a distance (ball, capsule, horn, box, drum), the nest is all of them drawn together over a wide span (pull), skinned and thinned to a
number of triangles, its dirt worked out from hollows and rims. So nothing has to be cut, and lumps may overlap as they like. A mouth finds the skin by itself.
hull and cowl are thick shells along z for boats and hoods. A turned or lofted shape the kit lacks is made with Mould.
"""
import functools
import math
import os

import bpy
import numpy as np

from common.blendkit import TEX_DIR, tiled_material as T
from kits import castkit
from kits.mouldkit import *  # noqa: F401,F403
from kits.mouldkit import _axes, _bent, _dir, _mul, _sweep  # noqa: F401
from kits.castkit import *  # noqa: F401,F403
from kits.castkit import _join, _marks, _off, _sections, _sheet, _stone, _tone, _turn3, _waves  # noqa: F401


# --- the materials ------------------------------------------------------------------------------------------------------------------------

FINISHES = ("earth", "clay", "paper", "soot")
_TINT = {"earth": (0.212, 0.172, 0.148), "clay": (0.275, 0.236, 0.198), "paper": (0.362, 0.334, 0.293), "soot": (0.118, 0.103, 0.095),
         "ash": (0.318, 0.327, 0.336), "umber": (0.303, 0.313, 0.335), "basalt": (0.228, 0.241, 0.266)}
_SECOND = {"earth": "paper", "clay": "earth", "paper": "earth", "soot": "clay", "ash": "umber", "umber": "ash", "basalt": "ash"}


def _daub(size=1024):
    """The daub's texture, daub.png, made in art/textures when it isn't there: pale and neutral, so that a tint gives it any colour; clumps laid on by the
    handful, dry cracks, bits of straw. Its relief comes from its light and shade (blendkit makes the normal map)."""
    path = os.path.join(TEX_DIR, "daub.png")
    if not TEX_DIR or os.path.exists(path):
        return
    rng = np.random.default_rng(23)
    fx, fy = np.abs(np.fft.fftfreq(size) * size)[None, :], np.abs(np.fft.fftfreq(size) * size)[:, None]

    def band(slope, lo, hi, flat=1.0):
        f = np.sqrt((fx * flat) ** 2 + fy ** 2)
        amp = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -slope, 0)
        n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * amp).real
        return (n - n.mean()) / n.std()
    wide, clump, grain = band(1.3, 2, 9), band(0.95, 9, 100), band(0.35, 70, 300)
    lump = np.tanh(clump * 0.9)                                         # laid on by the handful: no direction, or it would swirl like wood on a twisted skin
    crack = np.clip(1 - np.abs(band(0.8, 6, 40)) * 11, 0, 1) * np.clip(band(1.0, 2, 8) - 0.55, 0, 1)
    pit = np.clip(-band(0.5, 24, 120) - 1.7, 0, 1)
    light = 1 + 0.045 * wide + 0.085 * lump - 0.10 * np.clip(-clump - 0.9, 0, 1) + 0.045 * grain - 0.30 * crack - 0.22 * pit
    straw = np.zeros((size, size))
    for _ in range(2300):
        x, y, a, l, v = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(0, math.pi), rng.uniform(8, 26), rng.choice((0.14, 0.11, -0.15))
        t = np.arange(0, l, 0.6)
        straw[(y + t * math.sin(a)).astype(int) % size, (x + t * math.cos(a)).astype(int) % size] = v
    rgb = (light + straw)[..., None] * np.array((0.70, 0.685, 0.66))
    image = bpy.data.images.new("daub", size, size, alpha=True)
    image.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((size, size, 1))], 2).astype(np.float32).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)


def _bough(size=1024):
    """The boughs' texture, bough.png, made in art/textures when it isn't there: grey bark, its fibres and cracks along v, knots here and there. An own one because
    the game's barks have no alpha: they would shine like wet in the game."""
    path = os.path.join(TEX_DIR, "bough.png")
    if not TEX_DIR or os.path.exists(path):
        return
    rng = np.random.default_rng(31)
    fx, fy = np.abs(np.fft.fftfreq(size) * size)[None, :], np.abs(np.fft.fftfreq(size) * size)[:, None]

    def band(slope, lo, hi, long=1.0):
        f = np.sqrt(fx ** 2 + (fy * long) ** 2)
        amp = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -slope, 0)
        n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * amp).real
        return (n - n.mean()) / n.std()
    wide, fibre, fine = band(1.1, 2, 10, 1.6), band(0.9, 9, 120, 9.0), band(0.3, 50, 300, 3.0)
    slit = np.clip(-band(0.8, 8, 70, 12.0) - 1.35, 0, 1.0)                  # long dark cracks
    ring = np.clip(np.roll(band(0.9, 3, 60, 0.22), 1, 0) - 1.5, 0, 1.0)      # scars across it
    side = np.clip(fibre - np.roll(fibre, 4, 1), -1.2, 1.2)
    light = 1 + 0.13 * wide + 0.07 * fibre + 0.06 * side + 0.055 * fine - 0.55 * slit - 0.22 * ring
    yy, xx = np.mgrid[0:size, 0:size]
    for _ in range(6):
        x, y, r = rng.uniform(0, size), rng.uniform(0, size), rng.uniform(16, 34)
        dx, dy = (xx - x + size / 2) % size - size / 2, ((yy - y + size / 2) % size - size / 2) / 1.9
        d = np.sqrt(dx ** 2 + dy ** 2) / r + 0.10 * fibre
        light *= 1 - 0.50 * np.exp(-(d * 1.9) ** 2) + 0.16 * np.exp(-((d - 1.0) / 0.30) ** 2)
    rgb = light[..., None] * np.array((0.605, 0.57, 0.545)) * (1 + np.clip(wide, -1.5, 1.5)[..., None] * np.array((-0.015, 0.0, 0.025)))
    image = bpy.data.images.new("bough", size, size, alpha=True)
    image.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((size, size, 1))], 2).astype(np.float32).ravel())
    image.filepath_raw, image.file_format = path, "PNG"
    image.save()
    bpy.data.images.remove(image)


def materials(paint="earth", other=None):
    """The hives' materials. paint is the daub's finish: "earth" (red-brown, the colour of their huts), "clay" (ochre brown), "paper" (chewed wood, pale grey
    fawn), "soot" (tarred, for what stands in the water or by the fire); other: the second one, for a few lumps (mat="other") or parts. wattle: twigs without
    daub, a dark straw brown; pole, thread, comb, skin: what the parts of those names are made of; iron: bought things, few; hole: the lining of a mouth."""
    _stone()
    _daub()
    _bough()
    daub = lambda name, tint, tile=44: T(name, "daub.png", tile, own=True, rough=0.98, tint=tint)
    iron = lambda name, tint, tile=23, rough=0.9: T(name, "relic_dark.png", tile, own=True, rough=rough, tint=tint)
    def aged(x, years):
        x["years"] = years
        return x
    second = other or _SECOND[paint]
    return {
        "paint": aged(daub("Cast", _TINT[paint]), paint), "other": aged(daub("Other", _TINT[second]), second),
        "accent": daub("Accent", (0.42, 0.39, 0.34), 13), "iron": aged(iron("Iron", (0.80, 0.78, 0.76)), "basalt"), "raw": aged(iron("Raw", (1.0, 1.0, 1.0)), "basalt"),
        "frame": daub("Frame", (0.215, 0.183, 0.158), 19),
        "wattle": T("Wattle", "Hive_Wattle_DIF.dds", 22, "Hive_Wattle_NML.dds", rough=0.98, tint=(1.0, 0.86, 0.82)),
        "deck": T("Deck", "OldTimber_DIF.dds", 17, "OldTimber_NML.dds", rough=0.95, tint=(0.60, 0.59, 0.565)),
        "pole": T("Pole", "bough.png", 15, own=True, rough=0.97, tint=(0.31, 0.283, 0.255)),
        "thread": daub("Thread", (0.385, 0.337, 0.292), 9), "comb": daub("Comb", (0.33, 0.256, 0.186), 14),
        "skin": T("Skin", "Tiling_Cloth_diffuse.dds", 17, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.60, 0.61, 0.60)),
        "hole": daub("Hole", (0.078, 0.065, 0.057), 24),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.80, 0.80, 0.78)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 13, "Leatheresque_NML.dds", rough=0.95, tint=(0.48, 0.47, 0.53)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.70, 0.82, 0.94)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.62, 0.68, 0.76)),
        "rope": T("Rope", "rope.png", 2, own=True, rough=0.95, tint=(0.58, 0.62, 0.70)),
        "rubber": T("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.62, 0.62, 0.62)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.80, 0.77, 0.70)),
    }


# --- the casting: soft lumps run into one another, given as distances and skinned as one body ------------------------------------------------

def _laid(P, N, tri, beside, tiles):
    """Each corner's place in the texture: laid on from the side its triangle looks to, a few triangles always together. The daub has no direction, so no seam
    shows, and on a twisted skin nothing is drawn out or swirls like wood."""
    face = N[tri].sum(1)
    side = np.abs(face).argmax(1)
    for _ in range(3):
        a, b, c = side[np.array(beside)].T
        side = np.where((a == b) | (a == c), a, np.where(b == c, b, side))
    p, s = P[tri], np.where(face[np.arange(len(tri)), side] < 0, -1, 1)[:, None]
    uv = np.stack([p[..., 0], p[..., 2]], 2)
    uv = np.where((side == 0)[:, None, None], np.stack([p[..., 2] * s, -p[..., 1]], 2), np.where((side == 2)[:, None, None], np.stack([-p[..., 0] * s, -p[..., 1]], 2), uv))
    return uv / tiles[:, None, None]


# The cast parts with the daub's texture laid on them, and the finish with little resin; the rest is castkit's.
_poured, casting = (functools.partial(f, lay=_laid) for f in (castkit._poured, castkit.casting))
cowl, hull = (functools.partial(f, lay=_laid, inside="frame") for f in (castkit.cowl, castkit.hull))
seat = functools.partial(castkit.seat, over=1.3)
finish = functools.partial(castkit.finish, runs=0.4, casts=("Cast", "Other"))


# --- the nest: daub drawn tight over bent poles -----------------------------------------------------------------------------------------------

def horn(points, r0, r1=None, wide=1.0, mat=None):
    """A lump: a round, tapering arm along a bent path of game points, r0 thick at its foot and r1 at its tip (default a third): what a pole pushes out of
    the skin. A nest's corners, spouts and crooked chimneys are made of these; end it in a mouth or let a pole stick out of it."""
    pts, r1 = [np.array(p, float) for p in points], r0 * 0.36 if r1 is None else r1
    path = [np.array(p) for p in _bent([V(p) for p in pts], 1e9, 5)] if len(pts) > 2 else pts
    lens = np.array([np.linalg.norm(b - a) for a, b in zip(path, path[1:])])
    at = np.concatenate([[0], np.cumsum(lens)])

    def fn(P):
        out = None
        for i, (a, b) in enumerate(zip(path, path[1:])):
            d = b - a
            t = np.clip((P - a) @ d / max(1e-6, float(d @ d)), 0, 1)
            v = P - a - t[:, None] * d
            if wide != 1:
                v = v * (1 / wide, 1, 1)
            e = np.sqrt((v ** 2).sum(1)) - (r0 + (r1 - r0) * (at[i] + t * lens[i]) / at[-1])
            out = e if out is None else np.minimum(out, e)
        return out
    m = np.array((wide, 1, 1)) * max(r0, r1)
    return Lump(fn, np.min(path, 0) - m, np.max(path, 0) + m, mat)


def mouth(at, out="+z", r=4.0, deep=7.0, lip=1.9, through=False, mat="hole"):
    """The nest's only kind of opening, given among its openings: a full round hole in a pinched, thumb-pressed rim. For a rider's hole r is 5 or more, for a
    window 2 to 3; two that share a wall are never the same size."""
    return opening(at, out, 2 * r, 2 * r, deep, lip, r, reach=5.0, mat=mat, through=through)


def nest(name, m, lumps, openings=(), pull=6.0, mat=None, uneven=0.32, bare=0.0, tris=None, detail=1.4, light=1.0):
    """The body: daub drawn over its lumps like a wet hide over tent poles, hollow between them and pulled out into a blunt horn at each. lumps: one to three
    fat ones (ball, capsule, box with a big r) and the horns; pull: how far the skin spans between them (4 on a bike to 16 on a ship: it fills everything
    between two lumps nearer to each other than that); bare: which share of it has lost its
    daub and shows the twigs (0; its patches have hard edges). openings: mouths."""
    return casting(name, m, lumps, openings, mat, pull, uneven, tris, detail, light, bare)


# --- poles, webs, comb, wings -------------------------------------------------------------------------------------------------------------------

def _crooked(a, b, bend, n=None):
    """A path from a to b with one slow bend and a little unrest, as a bough grows."""
    a, b = V(a), V(b)
    ex, ey, d = _axes(b - a)
    long = (b - a).length
    n = n or max(4, min(9, round(long / 6) + 2))
    k = RNG.uniform(0, math.tau)
    way = ex * math.cos(k) + ey * math.sin(k)
    return [a.lerp(b, i / n) + way * (bend * long * math.sin(math.pi * i / n)) + ((ex * RNG.uniform(-1, 1) + ey * RNG.uniform(-1, 1)) * bend * long * 0.16 if 0 < i < n else V((0, 0, 0))) for i in range(n + 1)]


def pole(name, m, a, b, r0=1.1, r1=None, bend=0.05, mat=None, sides=7, knots=True):
    """A crooked, tapering bough from a (thick) to b (thin, default half): the bones of everything here. It goes on past the skin and past the joint. bend: how
    far off straight, as a share of its length."""
    x, path, r1 = Mould(name), _crooked(a, b, bend), r0 * 0.5 if r1 is None else r1
    n = len(path) - 1
    radii = [(r0 + (r1 - r0) * i / n) * (RNG.uniform(1.08, 1.22) if knots and 0 < i < n and i % 2 else RNG.uniform(0.92, 1.0)) for i in range(n + 1)]
    rings, _ = _sweep(path, radii, sides)
    x.loft(rings, mat or m["pole"], tones=[_off(0.12) for _ in rings], caps_tone=(1.5, 1.5))
    return [x.done()]


def _strand(x, points, r, mat, tone=1.0):
    """A thread of three sides through points, thicker where it is stuck on."""
    k = len(points) - 1
    rings, _ = _sweep(points, [r * (1.7 if i in (0, k) else 1.0) for i in range(k + 1)], 3)
    x.loft(rings, mat, caps=(False, False), tones=[tone] * (k + 1))


def web(name, m, a, b, n=6, cross=3, sag=0.10, r=0.22, torn=0.12, mat=None):
    """Threads spanned from one edge to another: a and b are lists of game points (two or more each: along a pole, along a horn, on the skin with on()).
    n: threads from a to b, cross: how many short ones between two neighbours, sag: how far they hang, torn: which share of the short ones is missing. The
    hives' ornament and their rigging: between a horn and the pole beside it, under an edge, across a corner."""
    x, mat = Mould(name), mat or m["thread"]

    def along(points, t):
        pts = [V(p) for p in points]
        lens = [(q - p).length for p, q in zip(pts, pts[1:])]
        t = min(max(t, 0), 1) * sum(lens)
        for p, q, l in zip(pts, pts[1:], lens):
            if t <= l:
                return p.lerp(q, t / max(l, 1e-6))
            t -= l
        return pts[-1]
    rows = []
    for i in range(n):
        t = (i + (RNG.uniform(-0.28, 0.28) if 0 < i < n - 1 else 0)) / max(1, n - 1)
        p, q = along(a, t), along(b, min(1, max(0, t + RNG.uniform(-0.09, 0.09))))
        l = (q - p).length
        rows.append([p.lerp(q, k / 4) - V((0, 1, 0)) * (sag * l * 4 * (k / 4) * (1 - k / 4) * RNG.uniform(0.8, 1.2)) for k in range(5)])
        _strand(x, rows[-1], r * RNG.uniform(0.85, 1.3), mat, _off(0.12))
    on_ = lambda row, t: row[min(3, int(t * 4))].lerp(row[min(3, int(t * 4)) + 1], t * 4 - min(3, int(t * 4)))
    for u, v in zip(rows, rows[1:]):
        for k in range(cross):
            if RNG.random() < torn:
                continue
            t = (k + RNG.uniform(0.35, 1.0)) / (cross + 0.4)
            p, q = on_(u, t), on_(v, min(1, max(0, t + RNG.uniform(-0.16, 0.16))))
            _strand(x, [p, p.lerp(q, 0.5) - V((0, 0.06 * (q - p).length, 0)), q], r * RNG.uniform(0.6, 0.9), mat, _off(0.12))
    return [x.done()]


def fringe(name, m, points, length=4.0, every=1.4, r=0.2, mat=None):
    """Loose threads hanging from an edge (game points), no two as long as each other."""
    x, mat, pts = Mould(name), mat or m["thread"], [V(p) for p in points]
    for a, b in zip(pts, pts[1:]):
        k = max(1, round((b - a).length / every))
        for i in range(k):
            p, l = a.lerp(b, (i + RNG.uniform(0.1, 0.9)) / k), length * RNG.uniform(0.35, 1.15)
            s = V((RNG.uniform(-0.12, 0.12), 0, RNG.uniform(-0.12, 0.12))) * l
            rings, _ = _sweep([p + V((0, 0.3, 0)), p - V((0, l * 0.5, 0)) + s, p - V((0, l, 0)) + s * 0.4], [r * 1.6, r, r * 0.35], 3)
            x.loft(rings, mat, caps=(False, False), tones=[_off(0.15)] * 3)
    return [x.done()]


def ladder(name, m, top, foot, width=4.6, across=None, every=3.2):
    """Two crooked poles with sticks bound across, from top down to foot, the poles longer than the ladder: how one climbs in."""
    top, foot = V(top), V(foot)
    d = (foot - top).normalized()
    side = _dir(across) if across is not None else (V((0, 1, 0)).cross(d).normalized() if abs(d.y) < 0.97 else V((1, 0, 0)))
    parts, x, l = [], Mould(name), (foot - top).length
    for s in (-1, 1):
        parts += pole(f"{name}{s}", m, foot + side * s * width * 0.56, top + side * s * width * 0.44 - d * RNG.uniform(1.2, 3.0), 0.55, 0.38, 0.02, sides=6, knots=False)
    for i in range(max(2, round(l / every))):
        p = top + d * (l * (i + 0.6) / max(2, round(l / every)))
        w = side * (width * 0.62 * _off(0.08))
        t = V((0, RNG.uniform(-0.25, 0.25), 0))
        x.pipe([p - w - t, p + w + t], 0.34, m["pole"], 5, tones=[_off(0.15), _off(0.15)])
    return parts + [x.done()]


def comb(name, m, frame, w=9.0, h=7.0, r=1.15, deep=1.5, sealed=0.3, mat=None):
    """A patch of six-sided cells, w across and h up in an oval on a frame, uneven in height, some sealed with a lid: a store, a back rest, a honeycomb under an
    eave. One on a vehicle, two at most. About 34 triangles a cell."""
    x, mat, f = Mould(name), mat or m["comb"], frame
    x.soft = False
    dx, dy, j = r * 1.732, r * 1.5, 0
    v = -h / 2 + r
    while v <= h / 2 - r * 0.6:
        u = -w / 2 + r + (dx / 2 if j % 2 else 0)
        while u <= w / 2 - r * 0.6:
            q = (2 * u / w) ** 2 + (2 * v / h) ** 2
            if q < 1.0:
                e, tone = deep * (1.15 - 0.45 * q) * RNG.uniform(0.86, 1.12), _off(0.12)
                ring = lambda k, z: [f.p(u + k * math.sin(math.tau * i / 6), v + k * math.cos(math.tau * i / 6), z) for i in range(6)]
                if RNG.random() < sealed:
                    x.loft([ring(r * 0.97, -0.6), ring(r * 0.97, e), ring(r * 0.55, e + 0.35)], mat, (False, True), tones=[0.6, 1.0, 1.25], shade=tone, caps_tone=(1, 1.3))
                else:
                    x.loft([ring(r * 0.97, -0.6), ring(r * 0.97, e), ring(r * 0.74, e), ring(r * 0.70, e * 0.35)], mat, (False, True), tones=[0.6, 1.12, 1.12, 0.45], shade=tone, caps_mat=(None, m["hole"]))
            u += dx
        v += dy
        j += 1
    return [x.done()]


def wing(name, m, root, tip, chord=8.0, up="+y", veins=4, thick=0.5, spar=0.9, belly=0.25, torn=0.0, mat=None):
    """A thin stiff skin on a crooked bough with veins fanning back from it, scalloped between them like a flying ant's: a rotor's blade, a sail, a fin, an awning, a
    flap over a mouth. root, tip: the spar's ends; the skin lies behind it (to the left of root to tip seen from up); belly: how far it swells, as a share of
    the chord; torn: how ragged its hind edge is."""
    a, b, x = V(root), V(tip), Mould(name)
    ex, ey, d = _axes(b - a, up)
    long, n, mat = (b - a).length, veins * 3, mat or m["skin"]
    prof = lambda s: (0.34 + 0.66 * math.sin(math.pi * min(1, 0.12 + s * 0.86)) ** 0.7) * (1 if s < 0.9 else 1 - 2.6 * (s - 0.9))
    back = []
    for i in range(n + 1):
        s = i / n
        bite = 1 - 0.17 * abs(math.sin(math.pi * veins * s)) ** 0.7 * (0 if i in (0, n) else 1) - (torn * RNG.uniform(0, 0.5) if i % 3 else 0)
        back.append(max(0.08, prof(s) * bite) * chord)
    rings, tones = [], []
    for i, w in enumerate(back):
        o = a + d * (long * (0.06 + 0.94 * i / n))
        sw = ey * (belly * w * 0.5)
        rings.append([o + ey * thick / 2, o - ex * w * 0.5 + sw + ey * thick / 2, o - ex * w - ey * 0.02 + ey * thick * 0.25, o - ex * w - ey * thick * 0.25, o - ex * w * 0.5 + sw - ey * thick / 2, o - ey * thick / 2])
        tones.append(_off(0.05) * (0.9 if i % 3 == 0 else 1.05))
    x.loft(rings, mat, tones=tones, side=[1.0, 0.86, 0.7, 0.66, 0.7, 0.8])
    for k in range(1, veins):
        i = 3 * k
        o, e = a + d * (long * max(0.03, (i - 2.2) / n)), rings[i][2] + ey * thick * 0.3
        mid = (o + e) / 2 + ey * (belly * back[i] * 0.5 + thick * 0.45)
        r_, _ = _sweep([o + ey * thick * 0.4, mid, e - ex * 0.5], [spar * 0.42, spar * 0.32, spar * 0.16], 5)
        x.loft(r_, m["pole"], tones=[1.0, 1.1, 1.2])
    path = [a + d * (long * t) + ey * (0.012 * long * math.sin(math.pi * t * 2)) for t in (0, 0.2, 0.45, 0.7, 0.88, 1.0)]
    r_, _ = _sweep(path, [spar, spar * 1.12, spar * 0.9, spar * 0.8, spar * 0.62, spar * 0.34], 7)
    x.loft(r_, m["pole"], tones=[_off(0.1) for _ in r_])
    return [x.done()]


def guard(name, m, at, radius, width, a0=14.0, a1=166.0, mat=None, stay=None, thick=1.6):
    """The wheel's hood: a thick arch of daub, inside over the tread (radius: the tyre's; at: the wheel's middle); stay: the x of the body a pole runs back to."""
    x, c, mat, n = Mould(name), V(at), mat or m["paint"], 8
    r0, rings, tones = radius + 0.9, [], []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        o, w, t = V((0, math.sin(a), math.cos(a))), width / 2 * (0.8 if i in (0, n) else _off(0.07)), thick * _off(0.14) * (0.7 if i in (0, n) else 1)
        rings.append([c + V((u, 0, 0)) + o * (r0 + v) for u, v in ((-w, 0), (-w - 0.1, t * 0.5), (-w * 0.6, t), (0, t * 1.25), (w * 0.6, t), (w + 0.1, t * 0.5), (w, 0), (0, 0.15))])
        tones.append(_off(0.10))
    x.loft(rings, mat, tones=tones, side=[0.8, 1.05, 1.15, 1.15, 1.05, 0.8, 0.5, 0.5])
    parts = [x.done()]
    if stay is not None:
        top = c + V((math.copysign(width * 0.8, c.x - stay), radius + 0.9 + thick * 0.5, 0))
        parts += pole(f"{name}_arm", m, (stay, top.y - 1.0, top.z), top, 0.95, 0.7, 0.04)
    return parts


def deck(name, m, x0, x1, z0, z1, y, along="+z", mat=None, wide=3.0, thick=1.0):
    """A floor of split boughs laid side by side, flat side up at y, crooked, a finger's gap between them, no two as long; along: the way they lie. It needs a pole
    or two across underneath (pole)."""
    x, mat, z_ = Mould(name), mat or m["deck"], along in ("+z", "-z")
    (u0, u1), (v0, v1) = ((x0, x1), (z0, z1)) if z_ else ((z0, z1), (x0, x1))
    k = max(2, round((u1 - u0) / wide))
    wide, n = (u1 - u0) / k, max(2, min(7, round((v1 - v0) / 14)))
    at = lambda u, v, h: V((u, y + h, v)) if z_ else V((v, y + h, u))
    off = [0.0] * (n + 1)
    for i in range(k):
        e0, e1, last = v0 + RNG.uniform(-0.8, 0.5), v1 + RNG.uniform(-0.5, 0.8), off
        off = [RNG.uniform(-0.28, 0.28) * wide * 0.5 if i < k - 1 else 0.0 for _ in range(n + 1)]
        rings = []
        for j in range(n + 1):
            l, r = u0 + i * wide + last[j] + 0.09, u0 + (i + 1) * wide + off[j] - 0.09
            h, v, c = RNG.uniform(-0.09, 0.09), e0 + (e1 - e0) * j / n, (r - l) * 0.24
            rings.append([at(l, v, -thick), at(l, v, h - 0.32), at(l + c, v, h), at(r - c, v, h), at(r, v, h - 0.32), at(r, v, -thick)])
        x.loft(rings, mat, (True, True), tones=[_off(0.1) for _ in rings], side=[0.6, 0.85, 1.1, 0.85, 0.6, 0.4], skip=(5,), shade=_off(0.13), caps_tone=(1.3, 1.3))
    return [x.done()]


def rail(name, m, points, height=6.0, spacing=10.0, size=0.6):
    """Crooked posts with two slack ropes from one to the next, along game points (their feet)."""
    x, pts, up, tops = Mould(name), [V(p) for p in points], V((0, 1, 0)), []
    parts = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        tops += [a.lerp(b, i / n) for i in range(n + (b == pts[-1]))]
    lean = [V((RNG.uniform(-0.6, 0.6), 0, RNG.uniform(-0.6, 0.6))) for _ in tops]
    for i, (p, o) in enumerate(zip(tops, lean)):
        parts += pole(f"{name}{i}", m, p - up * 0.6, p + up * (height * RNG.uniform(1.0, 1.25)) + o, size, size * 0.7, 0.03, sides=6)
    for (p, o), (q, w) in zip(zip(tops, lean), zip(tops[1:], lean[1:])):
        for h in (0.55, 0.95):
            s, e = p + up * height * h + o * h, q + up * height * h + w * h
            x.pipe([s, s.lerp(e, 0.5) - up * 0.07 * (e - s).length, e], 0.24, m["rope"], 5, caps=(False, False))
    return parts + ([x.done()] if len(tops) > 1 else [])


def jar(name, m, at, size=1.0, mat=None):
    """A round clay jar with a lid of hide tied over it, standing on at, 4 high at size 1."""
    x, p = Mould(name), V(at)
    s = size
    x.turned(p, (RNG.uniform(-0.06, 0.06), 1, RNG.uniform(-0.06, 0.06)), [(0, 0.75 * s), (0.4 * s, 1.35 * s), (1.5 * s, 1.95 * s), (2.5 * s, 1.6 * s), (3.1 * s, 0.85 * s), (3.4 * s, 0.8 * s)], mat or m["other"], 9, tones=[0.6, 0.85, 1.0, 1.1, 0.8, 0.9])
    x.turned(p + V((0, 3.1 * s, 0)), "+y", [(0, 1.05 * s), (0.45 * s, 1.0 * s), (0.75 * s, 0.6 * s)], m["hide"], 9, (False, True), tones=[0.8, 1.05, 1.15])
    x.turned(p + V((0, 3.12 * s, 0)), "+y", [(0, 1.08 * s), (0.14 * s, 1.16 * s), (0.28 * s, 1.08 * s)], m["rope"], 9, (False, False), tones=[0.7, 1.05, 0.7])
    return [x.done()]
