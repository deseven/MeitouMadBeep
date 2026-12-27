"""The hives' kit: nests that move. Daub is drawn tight over a few bent boughs, like a wet hide over tent poles, and dries there: a rough skin, hollow between
its boughs, pulled out into a BLUNT CROOKED HORN wherever one pushes from inside. The signs it is known by: that DRAWN SKIN, the ROUND MOUTH in a pinched rim
(the only kind of opening there is), POLES that go on past the skin, and WEBS of thread between horn, pole and edge. No box, no straight edge, no plate, no
rivet, no plank wall, no symmetry worth the name. Made by a people that all think alike and never measured anything: dry, light, brittle, and quite sound.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, bakes, lets the resin run and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from blendkit import reset, write_tiled_materials
    from nestkit import *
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
import math
import os
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

import formkit as fk
from blendkit import B, TEX_DIR, bake_vertex_ao, icons_due, join, mod_file, project, steering_wheel, tangents, tiled_material as T, vary, write_tiled_materials
from make_assets import mesh_file_multi

V = Vector
RNG = random.Random(11)

# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
LIP = 1.6                               # the double lip round an opening (its outer roll's thickness)
FILLET = 1.1                            # how far two lumps run into each other where they meet
CORNER = 0.32                           # a soft rectangle's corner, as a share of its smaller side
TILE = 46                               # units one tile of the castings' stone covers: bigger than the lump it is on


def reseed(n):
    """Starts the kit's own chance anew (undulation, dirt, shades), so that a build gives the same model every time."""
    RNG.seed(n)


FINISHES = ("earth", "clay", "paper", "soot")
_TINT = {"earth": (0.212, 0.172, 0.148), "clay": (0.275, 0.236, 0.198), "paper": (0.362, 0.334, 0.293), "soot": (0.118, 0.103, 0.095),
         "ash": (0.318, 0.327, 0.336), "umber": (0.303, 0.313, 0.335), "basalt": (0.228, 0.241, 0.266)}
# What the years left on a finish, as factors on its colour: in a groove; in a stain and below a lip; on an underside; in the middle of a run of rust; and
# how much lighter its worn shoulders and lips are.
YEARS = {"earth": ((0.42, 0.39, 0.37), (1.28, 1.20, 1.10), (0.62, 0.60, 0.58), (0.55, 0.50, 0.45), 1.42),
         "clay": ((0.40, 0.36, 0.33), (0.74, 0.68, 0.62), (0.60, 0.57, 0.54), (0.55, 0.47, 0.40), 1.22),
         "paper": ((0.40, 0.345, 0.29), (0.74, 0.655, 0.56), (0.60, 0.56, 0.52), (0.55, 0.455, 0.37), 1.12),
         "soot": ((0.45, 0.43, 0.41), (1.45, 1.27, 1.12), (0.68, 0.66, 0.64), (0.70, 0.66, 0.62), 1.65),
         "ash": ((0.30, 0.225, 0.175), (0.66, 0.51, 0.41), (0.60, 0.545, 0.50), (0.56, 0.37, 0.255), 1.12),
         "umber": ((0.38, 0.36, 0.345), (1.12, 0.80, 0.58), (0.58, 0.565, 0.55), (1.22, 0.74, 0.47), 1.95),
         "basalt": ((0.38, 0.37, 0.365), (1.0, 0.88, 0.78), (0.58, 0.57, 0.565), (1.10, 0.86, 0.70), 1.85)}
_SECOND = {"earth": "paper", "clay": "earth", "paper": "earth", "soot": "clay", "ash": "umber", "umber": "ash", "basalt": "ash"}


def _stone(size=1024):
    """The castings' two textures in art/textures, made when they aren't there: relic.png, calm grey-bone stone with small stains and shallow pits, and
    relic_dark.png, neutral cast iron, coarser pitted; no scratches, no print, no direction. The wide stains are vertex colours (_marks)."""
    for name, seed, base, contrast in (("relic.png", 7, (0.70, 0.683, 0.66), 1.0), ("relic_dark.png", 19, (0.255, 0.255, 0.255), 0.55)):
        path = os.path.join(TEX_DIR, name)
        if not TEX_DIR or os.path.exists(path):
            continue
        rng = np.random.default_rng(seed)
        fx, fy = np.abs(np.fft.fftfreq(size) * size)[None, :], np.abs(np.fft.fftfreq(size) * size)[:, None]

        def band(slope, lo, hi):
            f = np.sqrt(fx ** 2 + fy ** 2)
            amp = np.where((f >= lo) & (f <= hi), np.maximum(f, 1e-6) ** -slope, 0)
            n = np.fft.ifft2(np.fft.fft2(rng.standard_normal((size, size))) * amp).real
            return (n - n.mean()) / n.std()
        wide, patch, grain = band(1.2, 5, 16), band(1.1, 14, 60), band(0.4, 60, 240)
        if contrast == 1:
            pits = np.clip(-band(0.6, 14, 60) - 2.25, 0, 0.8)
            light = 1 + 0.024 * wide + 0.022 * patch + 0.012 * grain - 0.12 * pits
        else:
            pits = np.clip(-band(0.9, 24, 260) - 1.15 + 0.45 * band(1.0, 4, 14), 0, 1.2)
            light = 1 + 0.035 * wide + 0.045 * patch + 0.022 * grain - 0.17 * pits
        rgb = light[..., None] * np.array(base)
        if contrast == 1:
            rgb = rgb * (1 + np.clip(np.clip(0.30 * patch - 0.35 * wide - 0.35, 0, 1) * 0.45 + 0.4 * pits, 0, 1)[..., None] * np.array((-0.20, -0.31, -0.40)))
        image = bpy.data.images.new(name, size, size, alpha=True)
        image.pixels.foreach_set(np.concatenate([np.clip(rgb, 0, 1), np.ones((size, size, 1))], 2).astype(np.float32).ravel())
        image.filepath_raw, image.file_format = path, "PNG"
        image.save()
        bpy.data.images.remove(image)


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


# --- frames ---------------------------------------------------------------------------------------------------------------------------------
DIRS = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def _dir(d):
    """A direction, given by name or as a vector, as a vector one long."""
    return V(DIRS[d]) if isinstance(d, str) else V(d).normalized()


class Frame:
    """Where a flat part sits: the middle of its back, the way it faces (out) and its up, as game vectors or "+x", "-z" and so on; up defaults to
    y, for a part that faces up or down to z. across is to the right as seen from outside."""

    def __init__(self, at, out="+z", up=None):
        self.at, self.out = V(at), _dir(out)
        up = _dir(up) if up is not None else V((0, 1, 0)) if abs(self.out.y) < 0.9 else V((0, 0, 1))
        self.across = up.cross(self.out).normalized()
        self.up = self.out.cross(self.across).normalized()

    def p(self, u, v, w=0.0):
        """The game point u across, v up and w out from the middle."""
        return self.at + self.across * u + self.up * v + self.out * w

    def moved(self, u=0.0, v=0.0, w=0.0):
        return Frame(self.p(u, v, w), self.out, self.up)


def rrect(w, h, r=None, steps=2):
    """A soft rectangle: 4 * (steps + 1) points, counter-clockwise; steps 0: a square-cornered one."""
    if steps == 0:
        return [(w / 2, h / 2), (-w / 2, h / 2), (-w / 2, -h / 2), (w / 2, -h / 2)]
    r = min(w, h) * CORNER if r is None else max(0.0, min(r, w / 2, h / 2))
    out = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(steps + 1):
            a = math.radians(a0 + 90 * i / steps)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out


def _mul(a, b):
    """Two tones multiplied, each a number or three."""
    a, b = (a if isinstance(a, tuple) else (a, a, a)), (b if isinstance(b, tuple) else (b, b, b))
    return tuple(x * y for x, y in zip(a, b))


def _mix(a, b, t):
    """From tone a to tone b by t."""
    a, b = (a if isinstance(a, tuple) else (a, a, a)), (b if isinstance(b, tuple) else (b, b, b))
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _off(x=0.06):
    """A brightness a little off 1, by chance."""
    return 1 + RNG.uniform(-x, x)

DIRT, UNDER = YEARS["ash"][0], YEARS["ash"][2]


def _t(light=1.0, dirt=0.0):
    """A tone: its brightness, and how deep in dirt (0 to 1)."""
    return _mul(_mix(1.0, DIRT, dirt), light)


def _suit(tone, mat):
    """A turned part's tone in its material's own years: dark iron is worn much lighter at its lips and has grey grooves, not brown ones."""
    if mat.get("years", "ash") == "ash":
        return tone
    l = sum(tone) / 3
    return (min(1.12 * l ** 3, 1.9),) * 3 if l > 1 else tuple(1.12 * (l + (t - l) * 0.18) for t in tone)


# --- the mould: the turned, lofted and squared parts are made in one -------------------------------------------------------------------------

class Mould:
    """One part in the making: faces with their materials, texture places and tones (a factor on the colour, 1 the material's own)."""

    def __init__(self, name):
        self.name, self.points, self.index, self.faces, self.piece = name, [], {}, [], 0
        self.soft = True            # faces made while it is set are shaded round; off for what has true edges (rods, boards)
        self.shift = (0.0, 0.0)

    def new(self):
        self.piece += 1
        self.shift = (RNG.random(), RNG.random())
        return self

    def _vertex(self, p):
        key = (self.piece, round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if key not in self.index:
            self.index[key] = len(self.points)
            self.points.append(V(p))
        return self.index[key]

    def face(self, points, mat, uvs=None, tones=1.0, out=None):
        """A face of game points, counter-clockwise from outside (or towards out); tones: one for all, or a list with one a corner."""
        points = [V(p) for p in points]
        tones = list(tones) if isinstance(tones, list) else [tones] * len(points)
        if out is not None:
            n = sum((points[i].cross(points[(i + 1) % len(points)]) for i in range(len(points))), V((0, 0, 0)))
            if n.dot(V(out)) < 0:
                points, uvs, tones = points[::-1], uvs[::-1] if uvs else None, tones[::-1]
        ids = [self._vertex(p) for p in points]
        keep = [i for i in range(len(ids)) if ids[i] != ids[i - 1]]
        if len({ids[i] for i in keep}) < 3:
            return
        self.faces.append(([ids[i] for i in keep], mat, [uvs[i] for i in keep] if uvs else None, [_mul(tones[i], 1.0) for i in keep], self.shift, self.soft))

    def loft(self, rings, mat, caps=(True, True), tones=None, mats=None, side=None, skip=(), shade=1.0, caps_mat=(None, None), caps_tone=(1.0, 1.0), closed=True, wrap=True):
        """A solid through rings of game points (the same count in each). tones: one a ring; mats: one a span between two rings (None the main
        one); side: a tone a side; skip: sides left out; closed: whether each ring closes."""
        n = len(rings[0])
        rings = [[V(p) for p in r] for r in rings]
        span = n if closed else n - 1
        corner = lambda j, i: (rings[j][i], rings[j][(i + 1) % n], rings[j + 1][(i + 1) % n], rings[j + 1][i])
        volume, o = 0.0, sum(rings[0], V((0, 0, 0))) / n
        for j in range(len(rings) - 1):
            for i in range(n):
                a, b, c, d = (p - o for p in corner(j, i))
                volume += a.dot(b.cross(c)) + a.dot(c.cross(d))
        for r, way in ((rings[0], -1), (rings[-1], 1)):
            for i in range(1, n - 1):
                volume += way * (r[0] - o).dot((r[i] - o).cross(r[i + 1] - o))
        flip = volume < 0
        self.new()
        wide = max(rings, key=lambda r: sum((r[i] - r[i - 1]).length for i in range(n)))
        us = [0.0]
        for i in range(n):
            us.append(us[-1] + (wide[(i + 1) % n] - wide[i]).length)
        vs = [0.0]
        for a, b in zip(rings, rings[1:]):
            vs.append(vs[-1] + sum((q - p).length for p, q in zip(a, b)) / n)
        tones = tones or [1.0] * len(rings)
        for j in range(len(rings) - 1):
            mt = mats[j] if mats and mats[j] is not None else mat
            k = 1 / mt["tile"]
            for i in range(span):
                if i in skip:
                    continue
                pts = list(corner(j, i))
                uv = [(us[i] * k, vs[j] * k), (us[i + 1] * k, vs[j] * k), (us[i + 1] * k, vs[j + 1] * k), (us[i] * k, vs[j + 1] * k)]
                t0, t1 = (_mul(_mul(tones[q], shade), side[i] if side else 1.0) for q in (j, j + 1))
                ts = [t0, t0, t1, t1]
                if flip:
                    pts, uv, ts = pts[::-1], uv[::-1], ts[::-1]
                self.face(pts, mt, uv if wrap else None, ts)
        for on_, r, back, cm, ct in ((caps[0], rings[0], True, caps_mat[0], caps_tone[0]), (caps[1], rings[-1], False, caps_mat[1], caps_tone[1])):
            if on_ and (cm or mat).get("ogre_diffuse", "").startswith("HarpoonLight"):       # the lens, once over the whole face
                mid, keep = sum(r, V((0, 0, 0))) / n, self.shift
                e = [(r[0] - mid), (r[n // 4] - mid)]
                uv = [(0.435 + 0.41 * (q - mid).dot(e[0]) / e[0].length_squared, 0.565 - 0.41 * (q - mid).dot(e[1]) / e[1].length_squared) for q in r]
                self.shift = (0.0, 0.0)
                self.face(r[::-1] if back != flip else r, cm or mat, uv[::-1] if back != flip else uv, _mul(ct, shade))
                self.shift = keep
            elif on_:
                self.face(r[::-1] if back != flip else r, cm or mat, None, _mul(ct, shade))
        return self

    # simple shapes
    def turned(self, at, axis, profile, mat, sides=10, caps=(True, True), up=None, start=0.0, **k):
        """A turned part: profile [(along the axis, radius)]."""
        at = V(at)
        ex, ey, w = _axes(axis, up)
        rings = [[at + w * t + (ex * math.cos(start + math.tau * i / sides) + ey * math.sin(start + math.tau * i / sides)) * max(r, 1e-3) for i in range(sides)] for t, r in profile]
        return self.loft(rings, mat, caps, **k)

    def outline(self, f, shape, steps, mat, caps=(False, True), **k):
        """An outline [(across, up)] lofted out of a frame: steps [(out, grow, or a function of it)]; grow moves every point away from the middle."""
        def ring(w, g):
            out = []
            for x, y in shape:
                q = math.hypot(x, y) or 1.0
                out.append(f.p(x + g * x / q, y + g * y / q, w))
            return out
        return self.loft([ring(w, g) for w, g in steps], mat, caps, **k)

    def rect(self, f, w, h, steps, mat, r=None, corner=None, caps=(False, True), u=0.0, v=0.0, **k):
        """A rounded rectangle lofted out of a frame: steps [(out, grow)]."""
        r = min(w, h) * CORNER if r is None else r
        corner = (3 if min(w, h) > 5.2 else 2) if corner is None else corner
        return self.loft([[f.p(x + u, y + v, d) for x, y in rrect(w + 2 * g, h + 2 * g, max(0.05, r + g), corner)] for d, g in steps], mat, caps, **k)

    def box(self, f, w, h, d, mat, bevel=0.14, caps=(True, True), z=0.0, u=0.0, v=0.0, tone=1.0, **k):
        """A squared block on a frame, d thick, its front edges taken off."""
        ring = lambda e, g: [f.p(u + x, v + y, z + e) for x, y in ((w / 2 - g, -h / 2 + g), (w / 2 - g, h / 2 - g), (-w / 2 + g, h / 2 - g), (-w / 2 + g, -h / 2 + g))]
        steps = [ring(0, 0), ring(d - bevel, 0), ring(d, bevel)] if bevel else [ring(0, 0), ring(d, 0)]
        return self.loft(steps, mat, caps, tones=[tone, tone, _mul(tone, 1.18)][:len(steps)], **k)

    def bar(self, a, b, w, h, mat, up=(0, 1, 0), caps=(True, True), tones=None, w1=None, h1=None):
        """A squared bar between two points; w1 and h1: its far end's section."""
        a, b = V(a), V(b)
        ex, ey, _ = _axes(b - a, up)
        ring = lambda o, x, y: [o + ex * p * x / 2 + ey * q * y / 2 for p, q in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
        return self.loft([ring(a, w, h), ring(b, w1 or w, h1 or h)], mat, caps, tones=tones)

    def pipe(self, points, r, mat, sides=8, bend=None, steps=2, caps=(True, True), tones=None):
        """A thick rod through points with its corners bent; r: one, or one a ring of the bent path."""
        path = _bent([V(p) for p in points], (r if not isinstance(r, (list, tuple)) else r[0]) * 2.2 if bend is None else bend, steps)
        rings, _ = _sweep(path, r if isinstance(r, (list, tuple)) else [r] * len(path), sides)
        if tones is None or len(tones) != len(rings):
            a, b = (tones[0], tones[-1]) if tones else (1.0, 1.0)
            tones = [_mix(a, b, i / max(1, len(rings) - 1)) for i in range(len(rings))]
        return self.loft(rings, mat, caps, tones=tones)

    def done(self):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata([B(p) for p in self.points], [], [f[0] for f in self.faces])
        slots = {}
        for f in self.faces:
            if f[1].name not in slots:
                slots[f[1].name] = len(slots)
                me.materials.append(f[1])
        own, tone = me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER"), me.attributes.new("tone", "FLOAT_VECTOR", "CORNER")
        delta, shift = me.attributes.new("shade_delta", "FLOAT", "FACE"), me.attributes.new("uv_shift", "FLOAT2", "FACE")
        for poly, (_, mat, uvs, tones, move, _) in zip(me.polygons, self.faces):
            poly.material_index, shift.data[poly.index].vector, poly.use_smooth = slots[mat.name], move, True
            for k, loop in enumerate(poly.loop_indices):
                tone.data[loop].vector = _suit(tones[k], mat)
                if uvs:
                    own.data[loop].vector = (*uvs[k], 1.0)
        around, flats = [V((0, 0, 0)) for _ in self.points], []
        for f in self.faces:
            pts = [self.points[i] for i in f[0]]
            n = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), V((0, 0, 0)))
            flats.append(n.normalized())
            for k, i in enumerate(f[0]):
                a, b = pts[k - 1] - pts[k], pts[(k + 1) % len(pts)] - pts[k]
                around[i] += flats[-1] * (a.angle(b, 0.0) if a.length > 1e-6 and b.length > 1e-6 else 0.0)
        round_ = me.attributes.new("own_normal", "FLOAT_VECTOR", "CORNER")
        for poly, f, n in zip(me.polygons, self.faces, flats):
            if f[5]:
                for loop, i in zip(poly.loop_indices, f[0]):
                    v = around[i].normalized()
                    round_.data[loop].vector = B(v if v.dot(n) > 0.28 else n)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        return ob


def _axes(axis, up=None):
    """Two directions square to axis (the first across, the second as near to up as can be) and axis itself, of length one."""
    w = _dir(axis)
    up = _dir(up) if up is not None else V((0, 1, 0)) if abs(w.y) < 0.95 else V((0, 0, 1))
    ex = up.cross(w)
    ex = ex.normalized() if ex.length > 1e-4 else V((1, 0, 0))
    return ex, w.cross(ex).normalized(), w


def _bent(pts, bend, steps=2):
    """A path with its corners bent, in steps short pieces each."""
    path = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, p, b = pts[i - 1], pts[i], pts[i + 1]
        r = min(bend, (a - p).length * 0.48, (b - p).length * 0.48)
        s, e = p + (a - p).normalized() * r, p + (b - p).normalized() * r
        path += [s.lerp(p, t).lerp(p.lerp(e, t), t) for t in (k / steps for k in range(steps + 1))]
    return path + [pts[-1]]


def _sweep(path, radii, sides, up=None):
    """Rings round a path (no twist), and the way at each."""
    d = (path[1] - path[0]).normalized()
    u, _, _ = _axes(d, up)
    rings, dirs = [], []
    for i, p in enumerate(path):
        a = (path[min(i + 1, len(path) - 1)] - p)
        b = (p - path[max(i - 1, 0)])
        t = (a.normalized() if a.length > 1e-6 else V((0, 0, 0))) + (b.normalized() if b.length > 1e-6 else V((0, 0, 0)))
        t = t.normalized() if t.length > 1e-6 else d
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rings.append([p + (u * math.cos(math.tau * (k + 0.5) / sides) + v * math.sin(math.tau * (k + 0.5) / sides)) * radii[i] for k in range(sides)])
        dirs.append(t)
    return rings, dirs



# --- the casting: soft lumps run into one another, given as distances and skinned as one body ------------------------------------------------

class Lump:
    """One lump of a casting: how far game points (an array, one a row) are from its skin, negative inside, and the box it lies in. mat: the key
    of its material in the dictionary, None the casting's own."""

    def __init__(self, fn, lo, hi, mat=None):
        self.fn, self.lo, self.hi, self.mat = fn, np.minimum(lo, hi), np.maximum(lo, hi), mat

    def __call__(self, P):
        return self.fn(P)


def _turn3(turn):
    """The axes of a turn (nose up, nose to the left, roll; degrees) as the columns of an array."""
    p, y, r = (math.radians(a) for a in turn)
    return np.array(Matrix.Rotation(y, 3, "Y") @ Matrix.Rotation(-p, 3, "X") @ Matrix.Rotation(r, 3, "Z"))


def box(at, size, turn=(0, 0, 0), r=None, taper=0.0, mat=None):
    """A lump: a block of size (across, up, along) round its middle at, turned (nose up, nose left, roll), its shoulders r round (default a third
    of its smallest side); taper: by which share its front end is smaller (one, or across and up)."""
    c, h, R = np.array(at, float), np.array(size, float) / 2, _turn3(turn)
    r = min(h) * 2 / 3 if r is None else min(r, min(h) * 0.98)
    tx, ty = taper if isinstance(taper, (tuple, list)) else (taper, taper)

    def fn(P):
        q = (P - c) @ R
        if tx or ty:
            k = np.clip(q[:, 2] / h[2] * 0.5 + 0.5, 0, 1)
            q = q / np.stack([1 - tx * k, 1 - ty * k, np.ones(len(k))], 1)
        e = np.abs(q) - (h - r)
        return np.sqrt((np.maximum(e, 0) ** 2).sum(1)) + np.minimum(e.max(1), 0) - r
    x = np.abs(R) @ (h * (1 / max(0.2, 1 - min(0, tx)), 1 / max(0.2, 1 - min(0, ty)), 1) if min(tx, ty) >= 0 else h * (1 - min(0, tx), 1 - min(0, ty), 1))
    return Lump(fn, c - x, c + x, mat)


def capsule(a, b, r, r1=None, wide=1.0, mat=None):
    """A lump: a round-ended body from a to b (the middles of its ends), r thick at a and r1 at b; wide: how much wider than high it is."""
    a, b = np.array(a, float), np.array(b, float)
    d, r1 = b - a, r if r1 is None else r1
    long = max(1e-6, float(d @ d))
    w = d / math.sqrt(long)
    side = np.cross((0, 1, 0), w) if abs(w[1]) < 0.95 else np.array((1.0, 0, 0))
    side = side / np.linalg.norm(side)

    def fn(P):
        q = P - a
        t = np.clip(q @ d / long, 0, 1)
        v = q - t[:, None] * d
        if wide != 1:
            v = v - np.outer(v @ side, side) * (1 - 1 / wide)
        return np.sqrt((v ** 2).sum(1)) - (r + (r1 - r) * t)
    m = max(r, r1) * max(1.0, wide)
    return Lump(fn, np.minimum(a, b) - m, np.maximum(a, b) + m, mat)


def drum(at, axis, r, length, soft=None, r1=None, mat=None):
    """A lump: a drum round its middle at, its rims soft (default a third of its smaller measure); r1: its radius at the far end."""
    c, w, r1 = np.array(at, float), np.array(_dir(axis)), r if r1 is None else r1
    s = min(r, r1, length / 2) * 0.62 if soft is None else min(soft, min(r, r1, length / 2) * 0.98)

    def fn(P):
        q = P - c
        t = q @ w
        rho = np.sqrt(np.maximum((q ** 2).sum(1) - t ** 2, 0))
        e0, e1 = rho - (r + (r1 - r) * np.clip(t / length + 0.5, 0, 1) - s), np.abs(t) - (length / 2 - s)
        return np.hypot(np.maximum(e0, 0), np.maximum(e1, 0)) + np.minimum(np.maximum(e0, e1), 0) - s
    x = np.abs(w) * length / 2 + np.sqrt(np.maximum(0, 1 - w ** 2)) * max(r, r1)
    return Lump(fn, c - x, c + x, mat)


def ball(at, r, mat=None):
    """A lump: a ball, or with three radii an egg."""
    c, k = np.array(at, float), np.array(r if isinstance(r, (tuple, list)) else (r, r, r), float)

    def fn(P):
        q = P - c
        k0, k1 = np.sqrt(((q / k) ** 2).sum(1)), np.sqrt(((q / k ** 2) ** 2).sum(1))
        return np.maximum(k0 * (k0 - 1) / np.maximum(k1, 1e-6), -min(k))
    return Lump(fn, c - k, c + k, mat)


def beads(points, r0, r1=None, n=None, mat=None):
    """A lump: a beaded limb poured into the body; n swellings a stretch (default by its thickness)."""
    pts, r1 = [np.array(p, float) for p in points], r0 if r1 is None else r1
    lens = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    at = np.concatenate([[0], np.cumsum(lens)])

    def fn(P):
        out = None
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            q, d = P - a, b - a
            t = np.clip(q @ d / max(1e-6, lens[i] ** 2), 0, 1)
            r = r0 + (r1 - r0) * (at[i] + t * lens[i]) / at[-1]
            c = n or max(1, round(lens[i] / (2.9 * (r0 + r1) / 2)))
            e = np.sqrt(((q - t[:, None] * d) ** 2).sum(1)) - r * (0.85 + 0.21 * np.abs(np.sin(math.pi * t * c)) ** 0.7)
            out = e if out is None else np.minimum(out, e)
        return out
    m = max(r0, r1) * 1.1
    return Lump(fn, np.min(pts, 0) - m, np.max(pts, 0) + m, mat)


class opening:
    """A hole in a casting: a cockpit, a doorway, a bay, a slot, an eye. at: about where its mouth is (it finds the skin itself, up to 7 units off),
    out: the way it faces, w by h its mouth, deep: how far down its floor lies, lip: how thick the roll round it is (1.2 to 2.5); r: its corners
    (default soft, a full round with r=w / 2), up: its upright, reach: how far over the mouth it cuts lumps that stand in the way; mat: its
    lining's key; through: no floor."""

    def __init__(self, at, out="+y", w=12.0, h=12.0, deep=8.0, lip=LIP, r=None, up=None, reach=4.0, mat="hole", through=False):
        self.f, self.w, self.h, self.deep, self.lip, self.mat, self.reach, self.through = Frame(at, out, up), w, h, deep, lip, mat, reach, through
        self.r = min(w, h) * CORNER if r is None else min(r, w / 2, h / 2)

    def settle(self, body):
        o, n = np.array(self.f.at), np.array(self.f.out)
        t = np.arange(7, -7, -0.1)
        inside = np.nonzero(body(o + t[:, None] * n) < 0)[0]
        shift = float(t[inside[0]]) if len(inside) and inside[0] > 0 else 0.0
        self.o, self.a, self.u, self.n_ = o + n * shift, np.array(self.f.across), np.array(self.f.up), n
        return self

    def flat(self, P):
        """How far out of the mouth's outline a point is, and how far over the mouth."""
        q = P - self.o
        e0, e1 = np.abs(q @ self.a) - (self.w / 2 - self.r), np.abs(q @ self.u) - (self.h / 2 - self.r)
        return np.hypot(np.maximum(e0, 0), np.maximum(e1, 0)) + np.minimum(np.maximum(e0, e1), 0) - self.r, q @ self.n_

    def box(self):
        c = [self.o + self.a * i * (self.w / 2 + self.lip * 1.6) + self.u * j * (self.h / 2 + self.lip * 1.6) + self.n_ * k for i in (-1, 1) for j in (-1, 1) for k in (-self.deep - 1.4, self.lip)]
        return np.min(c, 0), np.max(c, 0)


class field(opening):
    """A quiet thing for a calm surface, given among a casting's openings: a shallow recessed field of w by h, sunk by deep, in one thick lip (about at,
    facing out; it follows the curve of the lump)."""

    def __init__(self, at, out="+y", w=9.0, h=6.0, deep=0.8, lip=1.0, r=None, up=None):
        super().__init__(at, out, w, h, deep, lip, r, up, mat=None)


class holes(field):
    """A quiet thing for a calm surface, given among a casting's openings: a row of n round blind holes of radius r at a pitch along the direction along,
    its middle about at, facing out."""

    def __init__(self, at, out="+y", n=4, r=1.0, pitch=None, along="+z", deep=None, lip=0.7):
        self.n, self.pitch = n, pitch or r * 3.1
        out_, along_ = _dir(out), _dir(along)
        super().__init__(at, out, (n - 1) * self.pitch + 2 * r, 2 * r, deep or r * 1.5, lip, r, along_.cross(out_) * -1 if abs(along_.dot(out_)) < 0.9 else None)

    def flat(self, P):
        q = P - self.o
        u, v = q @ self.a, q @ self.u
        k = np.clip(np.round(u / self.pitch + (self.n - 1) / 2), 0, self.n - 1) - (self.n - 1) / 2
        return np.hypot(u - k * self.pitch, v) - self.r, q @ self.n_


def step(lump, at=0.0, width=5.0, high=0.7, axis="+z", mat=None):
    """A quiet thing for a calm surface, given among a casting's lumps: a broad step of that width running round a lump (one of the others), its middle
    at that game coordinate on axis, standing high out of it."""
    w = np.array(_dir(axis))
    i = int(np.argmax(np.abs(w)))
    e = high * 0.6

    def fn(P):
        a, b = lump(P) - high, np.abs(P[:, i] - at) - width / 2
        return np.minimum(np.maximum(a, b), -e) + np.hypot(np.maximum(a + e, 0), np.maximum(b + e, 0))
    lo, hi = lump.lo - high, lump.hi + high
    lo[i], hi[i] = max(lo[i], at - width / 2), min(hi[i], at + width / 2)
    l = Lump(fn, lo, hi, mat or lump.mat)
    l.crisp = True
    return l


def _join(a, b, k):
    """Two distances run together with a fillet of k."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.minimum(a, b) - h * h * k * 0.25


def _waves(seed, size, n=8):
    """A slow unevenness of about -1 to 1, its waves about size long."""
    rng = np.random.default_rng(seed)
    k = rng.normal(size=(n, 3))
    k = k / np.linalg.norm(k, axis=1, keepdims=True) * (math.tau / size) * rng.uniform(0.6, 1.5, (n, 1))
    ph = rng.uniform(0, math.tau, n)
    return lambda P: np.sin(P @ k.T + ph).sum(1) / math.sqrt(n)


def on(body, at, out="+y", straight=False):
    """The Frame on a body's skin, to set an eye, a bell, a lamp on it: body is a casting's list of lumps, or the sections of a cowl; the skin is looked
    for from outside through the game point at, along out. It faces the way the skin does there (straight: the way out says)."""
    if isinstance(body, (tuple, list)) and not isinstance(body[0], Lump):
        fn = _sections(body)[0]
    else:
        lumps = list(body) if isinstance(body, (tuple, list)) else [body]
        fn = lambda P: np.min([l(P) for l in lumps], 0)
    o, n = np.array(V(at)), np.array(_dir(out))
    t = np.arange(30, -30, -0.1)
    inside = np.nonzero(fn(o + t[:, None] * n) < 0)[0]
    p = o + n * (float(t[inside[0]]) if len(inside) else 0.0)
    g = V(_slope(fn, p[None])[0])
    return Frame(p, out if straight or g.length < 1e-3 else g.normalized())


def _grid(field, lo, hi, cell):
    """A field's values on a grid of cells from lo to hi."""
    lo = np.asarray(lo, float)
    n = np.ceil((np.asarray(hi, float) - lo) / cell).astype(int) + 1
    axes = [lo[i] + cell * np.arange(n[i]) for i in range(3)]
    F = np.empty(n)
    yz = np.stack(np.meshgrid(axes[1], axes[2], indexing="ij"), -1).reshape(-1, 2)
    step = max(1, 250000 // len(yz))
    for i in range(0, n[0], step):
        xs = axes[0][i:i + step]
        P = np.empty((len(xs) * len(yz), 3))
        P[:, 0], P[:, 1:] = np.repeat(xs, len(yz)), np.tile(yz, (len(xs), 1))
        F[i:i + step] = field(P).reshape(len(xs), n[1], n[2])
    return F


def _nets(F, lo, cell):
    """The skin where F is nought, as points and quads facing out (surface nets)."""
    inside, dims = F < 0, np.array(F.shape)
    corners = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    count = np.zeros(dims - 1, np.int8)
    for c in corners:
        count += inside[c[0]:dims[0] - 1 + c[0], c[1]:dims[1] - 1 + c[1], c[2]:dims[2] - 1 + c[2]]
    active = (count > 0) & (count < 8)
    cells, index = np.argwhere(active), np.full(active.shape, -1, np.int64)
    index[active] = np.arange(len(cells))
    pos, seen = np.zeros((len(cells), 3)), np.zeros(len(cells))
    get = lambda c: F[cells[:, 0] + c[0], cells[:, 1] + c[1], cells[:, 2] + c[2]]
    for a in corners:
        for ax in range(3):
            if a[ax]:
                continue
            b = a.copy()
            b[ax] = 1
            fa, fb = get(a), get(b)
            cross = (fa < 0) != (fb < 0)
            t = fa[cross] / (fa[cross] - fb[cross])
            pos[cross] += a + t[:, None] * (b - a)
            seen[cross] += 1
    points, quads = np.asarray(lo) + cell * (cells + pos / seen[:, None]), []
    for ax in range(3):
        u, v = np.eye(3, dtype=int)[(ax + 1) % 3], np.eye(3, dtype=int)[(ax + 2) % 3]
        a, b = np.take(inside, range(dims[ax] - 1), ax), np.take(inside, range(1, dims[ax]), ax)
        e = np.argwhere(a != b)
        e = e[(e[:, (ax + 1) % 3] > 0) & (e[:, (ax + 2) % 3] > 0) & (e[:, (ax + 1) % 3] < dims[(ax + 1) % 3] - 1) & (e[:, (ax + 2) % 3] < dims[(ax + 2) % 3] - 1)]
        q = np.stack([index[tuple((e - u - v).T)], index[tuple((e - v).T)], index[tuple(e.T)], index[tuple((e - u).T)]], 1)
        out = a[tuple(e.T)]
        quads.append(np.where(out[:, None], q, q[:, ::-1]))
    return points, np.concatenate(quads)


def _slope(field, P, e=0.12):
    """Which way a field rises fastest at some points, and how fast."""
    g = np.stack([field(P + d) - field(P - d) for d in np.eye(3) * e], 1) / (2 * e)
    return g


def _settle(field, P, reach, rounds=3):
    """The points moved onto the skin."""
    for _ in range(rounds):
        g = _slope(field, P)
        P = P - g * np.clip(field(P) / np.maximum((g ** 2).sum(1), 0.15), -reach, reach)[:, None]
    return P


def _marks(field, P, N, waves):
    """What the years did to a casting at its points, each from 0 to 1: groove, stain, run (below a lip), under (an underside), worn (a shoulder or a lip,
    by how the skin bends away around it); and slow, its light otherwise."""
    fold = sum(w * np.clip(1 - field(P + N * h) / h, 0, 1) for h, w in ((0.5, 0.22), (1.1, 0.32), (2.3, 0.28), (4.6, 0.18)))
    a = np.cross(N, np.where(np.abs(N[:, 1:2]) < 0.8, np.array(((0, 1.0, 0),)), np.array(((1.0, 0, 0),))))
    a = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6)
    b = np.cross(N, a)
    bend = sum(field(P + t * h) / h for h in (1.1, 2.8) for t in (a, -a, b, -b)) / 8
    up = np.array((0, 1.0, 0)) - N * N[:, 1:2]
    steep = np.sqrt((up ** 2).sum(1))
    up = up / np.maximum(steep, 1e-6)[:, None]
    run = np.zeros(len(P))
    for s in (1.0, 2.1, 3.4, 5.0, 7.0):
        Q = P + up * s
        Q = Q - N * field(Q)[:, None]
        run = np.maximum(run, np.clip(1 - field(Q + N * 0.9) / 0.9, 0, 1) * (1 - s / 9))
    drip = np.clip(0.55 + 0.75 * waves[1](P * (1, 0.09, 1)), 0, 1)
    return {"groove": np.clip(fold * 3.0 - 0.13, 0, 1), "stain": np.clip(0.9 * waves[3](P) - 0.15, 0, 1), "under": np.clip(-N[:, 1], 0, 1) * 0.75,
            "run": np.clip(run * 1.7 * drip * np.clip((steep - 0.25) / 0.4, 0, 1), 0, 0.9),
            "worn": np.clip((bend - 0.05) / 0.12, 0, 1) * np.clip(0.85 + 0.35 * waves[1](P), 0.35, 1) * np.clip((N[:, 1] + 0.6) / 0.6, 0, 1),
            "slow": 1 + 0.10 * np.clip(N[:, 1], 0, 1) + 0.09 * waves[2](P)}


def _tone(marks, finish, light=1.0):
    """The colours those marks make on a finish, as factors."""
    groove, stain, under, _, worn = YEARS[finish]
    spots = marks["stain"] * 0.55 if finish in ("ash", "paper", "clay") else np.clip((marks["stain"] - 0.35) * 1.7, 0, 0.9)
    c = np.ones((len(spots), 3)) * (light * marks["slow"] * (1 + (worn - 1) * marks["worn"]))[:, None]
    for amount, tone in ((spots, stain), (marks["under"], under), (marks["run"], stain), (marks["groove"], groove)):
        c = c * (1 + amount[:, None] * (np.array(tone) - 1))
    return c


def _thin(points, faces, count, name="thin"):
    """The mesh collapsed to about count triangles."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(points))
    me.vertices.foreach_set("co", np.asarray(points, np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, faces.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    mod = ob.modifiers.new("thin", "DECIMATE")
    mod.ratio, mod.use_collapse_triangulate = min(1.0, count / (len(faces) * (faces.shape[1] - 2))), True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    done.calc_loop_triangles()
    P = np.empty(len(done.vertices) * 3, np.float32)
    done.vertices.foreach_get("co", P)
    tri = np.empty(len(done.loop_triangles) * 3, np.int32)
    done.loop_triangles.foreach_get("vertices", tri)
    bpy.data.objects.remove(ob)
    for x in (me, done):
        bpy.data.meshes.remove(x)
    return P.reshape(-1, 3).astype(float), tri.reshape(-1, 3)


def _turned(P, N, tri):
    """The triangles with an edge turned wherever two of them follow the skin better the other way: the thinning leaves a few folded over at the lips."""
    tri, at, up = [tuple(t) for t in tri.tolist()], [V(p) for p in P], [V(n) for n in N]

    def fit(a, b, c):
        n = (at[b] - at[a]).cross(at[c] - at[a])
        return n.normalized().dot((up[a] + up[b] + up[c]).normalized()) if n.length > 1e-7 else -1.0
    score, edge = [fit(*t) for t in tri], {(t[k], t[(k + 1) % 3]): i for i, t in enumerate(tri) for k in range(3)}
    for _ in range(5):
        done = True
        for i in [i for i, q in enumerate(score) if q < 0.86]:
            best = None
            for k in range(3):
                a, b, c = tri[i][k], tri[i][(k + 1) % 3], tri[i][(k + 2) % 3]
                j = edge.get((b, a))
                if j is None or j == i or edge.get((a, b)) != i:        # an open edge, or one that more than two triangles share
                    continue
                d = next((v for v in tri[j] if v not in (a, b)), c)
                if d == c or (c, d) in edge or (d, c) in edge:
                    continue
                q = min(fit(c, a, d), fit(d, b, c))
                if q > min(score[i], score[j]) + 0.04 and (best is None or q > best[0]):
                    best = q, j, a, b, c, d
            if best:
                _, j, a, b, c, d = best
                del edge[a, b], edge[b, a]
                tri[i], tri[j], done = (c, a, d), (d, b, c), False
                for h in (i, j):
                    score[h] = fit(*tri[h])
                    edge.update({(tri[h][k], tri[h][(k + 1) % 3]): h for k in range(3)})
        if done:
            break
    return np.array(tri)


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


def _poured(name, field, lo, hi, tris, dress, cell=None, seed=None, light=1.0, fine=100, relief=0.8, owner=None, tops=None, shapes=None):
    """A field skinned as one object of about tris triangles: dress(P of the corners, of the middles) gives each triangle's material."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    cell = cell or float(np.clip(np.prod(hi - lo) ** (1 / 3) / fine, 0.16, 1.0))
    lo, hi = lo - cell * 2.5, hi + cell * 2.5
    seed = RNG.randrange(1 << 30) if seed is None else seed
    waves = [_waves(seed + i, s) for i, s in enumerate((13, 3.0, 21, 8.0))]
    P, Q = _nets(_grid(field, lo, hi, cell), lo, cell)
    if not len(P):
        raise ValueError(f"{name}: nothing to cast, its lumps are empty")
    P = _settle(field, P, cell, 1)
    unit = lambda g: g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    N = unit(_slope(field, P))
    # The dirt laid on as a relief: the thinning keeps corners where a shade ends, too.
    shade = np.clip(_tone(_marks(field, P, N, waves), "umber").mean(1) - 1, -0.7, 0.3)
    P, tri = _thin(P + N * (shade * relief)[:, None], Q, tris)
    P = _settle(field, P, 1.2, 4)
    N = unit(_slope(field, P))
    tri = _turned(P, N, tri)
    ends = np.concatenate([tri, tri[:, ::-1]], 0)

    def around(v):
        """The mean of each point's neighbours."""
        more, many = np.zeros_like(v), np.zeros(len(P))
        for k in range(3):
            np.add.at(more, ends[:, k], v[ends[:, (k + 1) % 3]])
            np.add.at(many, ends[:, k], 1)
        return more / np.maximum(many, 1)[:, None]
    for _ in range(12):                 # and what is folded still is drawn flat
        turn = unit(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]))
        bad = (turn * unit(N[tri].sum(1))).sum(1) < 0.35
        if not bad.any():
            break
        hit = np.unique(tri[bad])
        P[hit] = 0.45 * P[hit] + 0.55 * around(P)[hit]
        P = _settle(field, P, 0.5, 2)
        N = unit(_slope(field, P))
    tri = _turned(P, N, tri)
    marks = _marks(field, P, N, waves)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1).tolist(), [], tri.tolist())
    mats = dress(P, tri)
    kinds, tone = np.array([x.get("years", "ash") for x in mats]), np.empty((len(tri), 3, 3))
    for kind in set(kinds.tolist()):
        c = _tone(marks, kind, light)
        tone[kinds == kind] = (0.68 * c + 0.32 * around(c))[tri[kinds == kind]]        # once smoothed over the neighbours
    slots = {}
    for x in mats:
        if x.name not in slots:
            slots[x.name] = len(slots)
            me.materials.append(x)
    me.polygons.foreach_set("material_index", np.array([slots[x.name] for x in mats], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
    mid = P[tri].mean(1)
    own = owner(mid) if owner else np.zeros(len(tri), int)
    beside = {(t[k], t[(k + 1) % 3]): i for i, t in enumerate(tri.tolist()) for k in range(3)}
    beside = [[beside.get((t[(k + 1) % 3], t[k]), i) for k in range(3)] for i, t in enumerate(tri.tolist())]
    for _ in range(4):                  # a triangle goes with the lump of the ones beside it, so that the texture breaks along one line
        a, b, c = own[np.array(beside)].T
        own = np.where((a == b) | (a == c), a, np.where(b == c, b, own))
    shapes = shapes or [field]
    faces = np.stack([np.where((f(P) < -1.5)[:, None], N, unit(_slope(f, P))) for f in shapes])
    uv = _laid(P, N, tri, beside, np.array([x["tile"] for x in mats], float))
    me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", np.concatenate([uv, np.ones(uv.shape[:2] + (1,))], 2).astype(np.float32).ravel())
    me.attributes.new("tone", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", tone.astype(np.float32).ravel())
    me.attributes.new("own_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", np.stack([-N[:, 0], N[:, 2], N[:, 1]], 1)[tri.ravel()].astype(np.float32).ravel())
    me.attributes.new("shade_delta", "FLOAT", "FACE")
    me.attributes.new("uv_shift", "FLOAT2", "FACE").data.foreach_set("vector", np.tile(np.array((RNG.random(), RNG.random()), np.float32), len(tri)))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def casting(name, m, lumps, openings=(), mat=None, fillet=FILLET, uneven=0.10, tris=None, detail=1.0, light=1.0, bare=0.0):
    """One body cast in one piece: lumps (box, capsule, drum, ball, beads) run into one another, brown in the grooves where they meet, and openings
    cut into it with a double lip and a dark lining. It can't fail: lumps may overlap or touch as they like, an opening finds the skin by itself
    and gets a floor where the body is too shallow. fillet: how softly lumps meet; uneven: how far the skin wavers;
    tris: how many triangles (default by the lumps and openings, times detail); light: a factor on its colour."""
    lumps, mat = list(lumps), mat or m["paint"]
    seed = RNG.randrange(1 << 30)
    waver, order = _waves(seed, 11), sorted(lumps, key=lambda l: -float(np.prod(l.hi - l.lo)))

    def body(P):
        d = order[0](P)
        for l in order[1:]:
            d = _join(d, l(P), 0.25 if getattr(l, "crisp", False) else fillet)
        return d + uneven * waver(P)
    cuts = [o.settle(body) for o in openings]

    def dist(P):
        skin = d = body(P)
        for o in cuts:
            e, w = o.flat(P)
            if isinstance(o, field):
                d = np.maximum(d, -np.maximum(np.maximum(e, -(skin + o.deep)), np.abs(w) - 9))
                d = _join(d, np.maximum(np.hypot(e - o.lip * 0.45, skin + o.lip * 0.12) - o.lip / 2, np.abs(w) - 9), 0.35)
                continue
            R, low = o.lip / 2, -(w + max(o.deep * 0.85, o.lip * 2.5))
            well = e if o.through else np.maximum(e, -(w + o.deep))
            if not o.through:
                d = np.minimum(d, np.maximum(well - 0.8, w + o.lip * 1.2))
            d = np.maximum(d, -np.maximum(well, w - o.reach))
            d = _join(d, np.maximum(np.hypot(e - R * 0.75, skin - R * 0.25) - R, low), 0.6)
            d = _join(d, np.maximum(np.hypot(e + R * 0.10, skin + R * 1.55) - R * 0.66, low), 0.2)
        return d
    lo, hi = np.min([l.lo for l in lumps], 0), np.max([l.hi for l in lumps], 0)
    for o in cuts:
        a, b = o.box()
        lo, hi = np.minimum(lo, a), np.maximum(hi, b)
    lo, hi = lo - uneven * 2 - 0.3, hi + uneven * 2 + 0.3

    def dress(P, tri):
        mid = P[tri].mean(1)
        out = [mat] * len(tri)
        if any(l.mat for l in lumps):
            near = np.argmin([l(mid) for l in lumps], 0)
            out = [m[lumps[i].mat] if lumps[i].mat else mat for i in near]
        skin = body(mid)
        if bare > 0:
            patch = _waves(seed + 9, 15)(mid * (1, 1.6, 1)) + 0.45 * _waves(seed + 10, 5)(mid)
            for i in np.nonzero(patch > np.quantile(patch, 1 - bare))[0]:
                out[i] = m["wattle"]
        for o in [o for o in cuts if not isinstance(o, field)]:
            e, w = o.flat(mid)
            for i in np.nonzero((e < 0.45) & (skin < -o.lip * 0.95) & (w > -o.deep - 0.6))[0]:
                out[i] = m[o.mat]
        return out
    count = tris or int(detail * (260 * len(lumps) + sum((250 * getattr(o, "n", 1) if isinstance(o, field) else 540) + 4 * (o.w + o.h) for o in cuts)))
    return [_poured(name, dist, lo, hi, count, dress, seed=seed, light=light, owner=lambda P: np.argmin([l(P) for l in lumps], 0), tops=[l.hi[1] for l in lumps], shapes=lumps)]


def _sections(sections, open_top=False):
    """The field of a body along z from its sections [(z, half width, bottom, top, squareness)], its ends rounded off."""
    s = np.array(sorted([(tuple(q) + (2.6,))[:5] for q in sections]), float)
    if open_top:
        s[:, 3] = 2 * s[:, 3] - s[:, 2]
    z0, z1 = s[0, 0], s[-1, 0]

    def fn(P):
        z = np.clip(P[:, 2], z0, z1)
        w, y0, y1, n = (np.interp(z, s[:, 0], s[:, i]) for i in (1, 2, 3, 4))
        h, yc = np.maximum((y1 - y0) / 2, 0.05), (y0 + y1) / 2
        x, y = np.abs(P[:, 0]) / w + 1e-5, np.abs(P[:, 1] - yc) / h + 1e-5
        k = (x ** n + y ** n) ** (1 / n)
        g = np.hypot(x ** (n - 1) / w, y ** (n - 1) / h) * k ** (1 - n)
        d = np.maximum((k - 1) / np.maximum(g, 1e-6), -np.minimum(w, h))
        e = np.maximum(P[:, 2] - z1, z0 - P[:, 2])
        r = np.minimum(w, h) * 0.55
        return np.minimum(np.maximum(d, e), -r) + np.hypot(np.maximum(d + r, 0), np.maximum(e + r, 0))
    w = s[:, 1].max()
    return fn, np.array((-w, s[:, 2].min(), z0)), np.array((w, s[:, 3].max(), z1)), s


def cowl(name, m, sections, open="-z", level=None, thick=1.4, lip=2.0, floor=None, mat=None, inside="frame", tris=None, light=1.0, uneven=0.10, extra=()):
    """One smooth thick-walled shell like a drop, open on one side, its edge a roll as thick as an arm is wide. sections: [(z, half width, bottom, top,
    squareness)], as many as its shape needs (squareness 2 round, 3 a soft box; its ends round themselves off); open: the side it is open to
    ("+y" a tub, "-y" a hood, "-z", "+x"); level: the game coordinate on that axis where it is cut (default: the middle of its extent, for z its
    end); floor: the height of a floor in it; inside: its lining's key; extra: lumps poured onto its outside."""
    mat, axis, seed = mat or m["paint"], np.array(_dir(open)), RNG.randrange(1 << 30)
    fn, lo, hi, s = _sections(sections)
    i, waver = int(np.argmax(np.abs(axis))), _waves(seed, 14)
    if level is None:
        level = (lo[i] + hi[i]) / 2 if i != 2 else (hi[2] if axis[2] > 0 else lo[2]) - axis[2] * thick * 2.5
    return [_shell(name, m, fn, lo, hi, lambda P: (P[:, i] - level) * axis[i], thick, lip, floor, mat, inside, tris or int(700 + 13 * (hi[2] - lo[2])), light, uneven, waver, seed, extra)]


def _shell(name, m, fn, lo, hi, cut, thick, lip, floor, mat, inside, tris, light, uneven, waver, seed, extra=()):
    """What cowl and hull have in common: a thick wall along the shape fn, cut open by cut, a roll round its edge."""
    def outer(P):
        d = fn(P)
        for l in extra:
            d = _join(d, l(P), FILLET)
        return d + uneven * waver(P)

    def dist(P):
        s, c = outer(P), cut(P)
        inner = fn(P) + thick
        d = np.maximum(s, -inner)
        if floor is not None:
            d = np.minimum(d, np.maximum(inner - 0.3, np.abs(P[:, 1] - floor + 0.5) - 0.5))
        d = np.maximum(d, c)
        return _join(d, np.hypot(s + lip * 0.12, c + lip * 0.1) - lip / 2, 0.8)

    def dress(P, tri):
        mid = P[tri].mean(1)
        deep = (fn(mid) < -thick * 0.55) & (cut(mid) < -lip * 0.35)
        return [m[inside] if q else mat for q in deep]
    for l in extra:
        lo, hi = np.minimum(lo, l.lo), np.maximum(hi, l.hi)
    return _poured(name, dist, lo - lip * 0.6 - 0.4, hi + lip * 0.6 + 0.4, tris, dress, seed=seed, light=light, shapes=[fn])


def hull(name, m, sections, deck_y=None, thick=1.5, lip=2.4, mat=None, inside="frame", tris=None, light=1.0, uneven=0.12, extra=()):
    """A boat's body in one pour, a deep thick trough: sections [(z, half width, keel y, gunwale y, squareness)] from stern to bow, both ends round
    themselves off (a small last section gives a snout, a full one a blunt end); its gunwale one fat roll; deck_y: a floor at that height;
    extra: lumps poured onto it (a brow at the bow, bosses, feet)."""
    mat, seed = mat or m["paint"], RNG.randrange(1 << 30)
    fn, lo, hi, s = _sections(sections, True)
    top = np.array(sorted([(tuple(q) + (2.6,))[:5] for q in sections]), float)
    hi[1] = top[:, 3].max()
    cut = lambda P: P[:, 1] - np.interp(P[:, 2], top[:, 0], top[:, 3])
    return [_shell(name, m, fn, lo, hi, cut, thick, lip, deck_y, mat, inside, tris or int(900 + 14 * (hi[2] - lo[2])), light, uneven, _waves(seed, 16), seed, extra)]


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


# --- turned and lofted parts ------------------------------------------------------------------------------------------------------------------

def _round(x, at, axis, r, profile, mat, sides=12, length=None, caps=(True, True), **k):
    """A turned piece from a profile of (along, radius, tone), in shares of length and r."""
    n = r if length is None else length
    return x.turned(at, axis, [(t * n, q * r) for t, q, _ in profile], mat, sides, caps, tones=[c for _, _, c in profile], start=RNG.uniform(0, 1), **k)


BALL = [(-1.0, 0.13, _t(1.08)), (-0.90, 0.46, _t(1.10)), (-0.69, 0.735, _t(1.02, 0.1)), (-0.61, 0.70, _t(0.8, 0.9)), (-0.53, 0.84, _t(1.0, 0.2)), (0.0, 1.0, _t(1.04, 0.08)),
        (0.53, 0.84, _t(1.0, 0.2)), (0.61, 0.70, _t(0.8, 0.9)), (0.69, 0.735, _t(1.02, 0.1)), (0.90, 0.46, _t(1.10)), (1.0, 0.13, _t(1.08))]


BELL = [(0.0, 0.50, _t(0.9)), (0.05, 0.66, _t(1.08)), (0.17, 0.68, _t(1.05)), (0.22, 0.58, _t(0.9, 0.8)), (0.52, 0.64, _t(1.0, 0.12)), (0.74, 0.78, _t(0.95, 0.5)), (0.80, 0.90, _t(1.05, 0.1)), (0.92, 1.03, _t(1.18)), (1.0, 0.97, _t(1.28)),
        (0.97, 0.82, _t(1.0, 0.25)), (0.74, 0.60, _t(0.8, 0.7)), (0.40, 0.42, _t(0.45, 1.0))]


EYE = [(-0.12, 1.02, _t(0.8, 0.8)), (0.20, 1.0, _t(1.05, 0.12)), (0.36, 0.89, _t(1.2)), (0.40, 0.76, _t(1.24)), (0.28, 0.63, _t(0.8, 0.85)), (0.30, 0.54, _t(1.08)), (0.20, 0.44, _t(0.95, 0.4)), (-0.10, 0.36, _t(0.45, 1.0))]


# --- people's places ------------------------------------------------------------------------------------------------------------------------

def _sheet(x, stations, half, mat, across, thick=0.28, n=7, wild=0.35, seed=0, tones=None):
    """A thick sheet of hide or cloth along stations [(point, the way its face looks)], half its width to each side of them, its edges ragged."""
    rng = random.Random(seed)
    rings = []
    for i, (p, out) in enumerate(stations):
        p, out = V(p), V(out).normalized()
        l, r = half * (1 + rng.uniform(-wild, wild) * 0.4), half * (1 + rng.uniform(-wild, wild) * 0.4)
        end = i in (0, len(stations) - 1)
        way = (V(stations[min(i + 1, len(stations) - 1)][0]) - V(stations[max(i - 1, 0)][0])).normalized() * (1 if i else -1)
        top = []
        for k in range(n):
            u = 1 - 2 * k / (n - 1)
            sag = -0.5 * max(0, abs(u) - 0.72) / 0.28
            top.append(p + across * u * (l if u > 0 else r) + out * (thick + sag + rng.uniform(-0.05, 0.07)) + (way * rng.uniform(-0.1, 0.9) * wild if end else V((0, 0, 0))))
        rings.append(top + [q - out * thick for q in top[::-1]])
    side = [1.1] + [_off(0.08) for _ in range(n - 2)] + [1.1] + [0.6] * n
    x.loft(rings, mat, tones=tones or [_off(0.08) for _ in rings], side=side)


def seat(name, m, at, floor=None, width=6.4, back=True, height=7.6, facing=(0, 0, 1), mat=None, hide=True):
    """The place of the rider whose seat's point (the vehicle's file) is at: a soft cast cup on a swelling foot, a hide thrown over it, the top of
    the cushion 4.5 over at. floor: the height its foot stands on (default the seat's point); back: whether it has one."""
    at, fwd, x, mat = V(at), _dir(facing), Mould(name), mat or m["frame"]
    f, up, base = Frame(at, fwd), V((0, 1, 0)), 0.0 if floor is None else floor - at.y
    pan = Frame(f.p(0, 2.5, 1.9), up, fwd)
    if 2.6 - base > 0.4:
        h = 2.7 - base
        x.turned(f.p(0, base, 1.7), up, [(0, 2.2), (h * 0.16, 2.3), (h * 0.34, 1.6), (h * 0.62, 1.75), (h * 0.8, 1.5), (h, 1.9)], mat, 9, (False, False), tones=[_t(0.8, 0.5), 1.1, _t(0.85, 0.6), 1.05, _t(0.85, 0.6), 0.9])
    x.rect(pan, width, 6.2, [(-0.5, -1.4), (0.1, -0.2), (0.9, 0.05), (1.55, -0.3), (1.65, -0.9)], mat, None, 2, (True, True), tones=[_t(0.7, 0.4), 1.0, 1.1, 1.22, _t(1.0, 0.3)], caps_tone=(0.7, _t(0.8, 0.5)))
    lean = math.radians(8)
    u, rear = up * math.cos(lean) - fwd * math.sin(lean), -(fwd * math.cos(lean) + up * math.sin(lean))
    if back:
        b = Frame(f.p(0, 3.2, -0.85) + u * (height / 2), rear, u)
        x.rect(b, width, height, [(-0.3, -1.0), (-0.1, -0.25), (0.75, 0.05), (1.35, -0.35), (1.5, -1.2)], mat, width * 0.42, 3, (True, True), tones=[_t(0.95, 0.4), 1.2, 1.1, 1.0, 0.95], caps_tone=(_t(0.8, 0.5), 0.95))
    if hide:
        st = [(f.p(0, 2.4, 5.6), fwd), (f.p(0, 3.9, 5.25), fwd * 0.7 + up * 0.7), (f.p(0, 4.22, 3.6), up), (f.p(0, 4.16, 1.2), up)]
        if back:
            o = f.p(0, 3.2, -0.85) + fwd * 0.32
            st += [(o + u * 1.7, fwd * 0.8 + up * 0.5), (o + u * height * 0.55, -rear), (o + u * (height - 0.3), -rear * 0.8 + u * 0.6), (o + u * (height + 0.12) + rear * 1.3, u), (o + u * (height - 1.0) + rear * 2.0, rear), (o + u * (height - 3.4) + rear * 2.05, rear)]
        else:
            st += [(f.p(0, 4.05, -1.0), up), (f.p(0, 2.6, -1.7), -fwd)]
        _sheet(x, st, width * 0.46, m["hide"], f.across, 0.3, 6, seed=RNG.random())
    return [x.done()]


def helm(name, m, seat, dash_z, radius=2.0):
    """The steering wheel where the driving poses hold it, for the driver whose seat's point is seat, on a column from the dash at dash_z."""
    parts = []
    steering_wheel(parts.append, tuple(seat), radius, 0.32, m["leather"], m["iron"], dash_z, column_radius=0.42, spokes=3, spoke_mat=m["iron"], spoke_angle=90, boss_mat=m["raw"])
    return parts


def lever(name, m, at, lean=(0.0, 5.0, 1.0)):
    """A hand lever out of a small cast boss at at, its grip bound with cord, lean from its foot."""
    x, a, l = Mould(name), V(at), V(lean)
    _round(x, a, l, 1.1, [(-0.2, 1.1, _t(0.8, 0.6)), (0.3, 1.05, 1.1), (0.6, 0.7, 1.2), (0.65, 0.4, _t(0.7, 0.8))], m["frame"], 9)
    x.pipe([a, a + l], 0.3, m["iron"], 6)
    x.turned(a + l * 0.72, l, [(0, 0.34), (0.1, 0.5), (l.length * 0.26, 0.5), (l.length * 0.3, 0.3)], m["rope"], 7)
    return [x.done()]


def lamp(name, m, at, along="+z", mount=None, size=1.0, mat=None):
    """The lamp: an eye with a light in it, at the middle of that light; mount: a game point its arm runs back to, None: a swelling foot below it,
    "none": nothing."""
    x, f, r = Mould(name), Frame(at, along), 1.5 * size
    prof = [(-1.5, 0.45, _t(0.9, 0.3)), (-1.1, 0.85, 1.05), (-0.3, 1.0, _t(1.0, 0.1)), (0.05, 1.08, 1.15), (0.30, 1.0, 1.25), (0.26, 0.82, _t(1.0, 0.3)), (-0.02, 0.72, _t(0.6, 0.8))]
    x.turned(f.at, f.out, [(t * r, q * r) for t, q, _ in prof], mat or m["frame"], 10, tones=[c for _, _, c in prof], caps_mat=(None, m["lamp"]))
    if mount is None:
        x.turned(f.p(0, -r * 2.1, -r * 0.5), f.up, [(0, r * 0.8), (r * 0.25, r * 0.85), (r * 0.5, r * 0.4), (r * 0.9, r * 0.5), (r * 1.3, r * 0.4)], m["iron"], 8, tones=[_t(0.8, 0.5), 1.1, _t(0.8, 0.5), 1.1, 0.9])
    elif not isinstance(mount, str):
        x.pipe([V(mount), f.p(0, 0, -r * 1.2)], 0.5 * size, m["iron"], 7)
    return [x.done()]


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


# --- what its people hang on it ----------------------------------------------------------------------------------------------------------

def graft(name, m, kind, at, out="+y", size=1.0, axis="+x", length=None, r=None, up=None):
    """What people of today put on it, a handful on a vehicle: "hide" (a saddle over a shoulder: at its top, falling to both sides along axis, length over
    all), "lash" (turns of rope round a limb of radius r at at along axis), "board" (a plank to step on: the middle of its top, along axis), "sack" (at:
    where it stands), "roll" (a bedroll along axis, at its middle), "lantern" (hanging from at), "rag" (a strip of cloth hanging from at, its face
    to out)."""
    x, p, w = Mould(name), V(at), _dir(axis)
    if kind == "hide":
        l, o = (length or 9.0) / 2, _dir(out)
        drop = (r or 3.0)
        side = o.cross(w).normalized()
        st = [(p - w * l - o * drop, -w), (p - w * l * 0.92 - o * drop * 0.35, -w * 0.8 + o * 0.5), (p - w * l * 0.62, o), (p, o), (p + w * l * 0.62, o), (p + w * l * 0.92 - o * drop * 0.35, w * 0.8 + o * 0.5), (p + w * l - o * drop, w)]
        _sheet(x, st, 3.2 * size, m["hide"], side, 0.3, 6, 0.5, seed=RNG.random())
    elif kind == "lash":
        r, n = r or 2.0, 4
        for i in range(n):
            t = (i - (n - 1) / 2) * 0.62 * size
            q = (r + 0.12) * _off(0.02)
            x.turned(p + w * t, (w + V((RNG.uniform(-0.05, 0.05), RNG.uniform(-0.05, 0.05), RNG.uniform(-0.05, 0.05)))), [(-0.33 * size, q - 0.1), (-0.12 * size, q + 0.22 * size), (0.12 * size, q + 0.22 * size), (0.33 * size, q - 0.1)], m["rope"], 11, (False, False), tones=[0.55, _off(0.1) * 1.05, _off(0.1) * 1.05, 0.55])
        ex, ey, _ = _axes(w)
        x.pipe([p + ex * r, p + ex * (r + 0.5) - V((0, 1, 0)) * 1.4 * size, p + ex * (r + 0.3) - V((0, 1, 0)) * 2.6 * size], 0.2 * size, m["rope"], 5)
    elif kind == "board":
        l, f = length or 12.0, Frame(p, out, w)
        x.soft = False
        x.rect(f, 3.2 * size, l, [(-0.9, 0), (-0.12, 0), (0, -0.14)], m["wood"], 0.06, 0, (True, True), tones=[0.7, 1.0, 1.15])
        for s in (-1, 1):
            x.rect(f.moved(0, s * l * 0.36, -1.55), 2.6 * size, 1.4, [(0, 0), (0.7, 0)], m["wood"], 0.05, 0, (True, True), tones=[0.6, 0.7])
    elif kind == "sack":
        s = 2.3 * size
        prof = [(0.0, 0.72, 0.6), (0.25, 1.0, 0.95), (0.75, 1.08, 1.05), (1.25, 0.86, 1.0), (1.55, 0.42, 0.8), (1.64, 0.26, 0.55), (1.84, 0.46, 1.1), (1.92, 0.2, 0.9)]
        rings = [[p + V((RNG.uniform(-0.1, 0.1) + math.cos(math.tau * i / 9) * q * s * _off(0.07), t * s, math.sin(math.tau * i / 9) * q * s * 0.86 * _off(0.07))) for i in range(9)] for t, q, _ in prof]
        x.loft(rings, m["canvas"], tones=[c for _, _, c in prof])
        x.turned(p + V((0, 1.56 * s, 0)), "+y", [(0, 0.36 * s), (0.18, 0.42 * s), (0.36, 0.34 * s)], m["rope"], 8, (False, False), tones=[0.7, 1.05, 0.7])
    elif kind == "roll":
        l, q = length or 8.0, (r or 1.3)
        ex, ey, _ = _axes(w)
        rings = [[p + w * t * l + (ex * math.cos(math.tau * i / 9) + ey * math.sin(math.tau * i / 9) * 0.9) * q * k * _off(0.04) for i in range(9)] for t, k in ((-0.5, 0.6), (-0.46, 0.94), (-0.28, 0.84), (0.0, 1.05), (0.28, 0.84), (0.46, 0.96), (0.5, 0.6))]
        x.loft(rings, m["hide"], tones=[0.7, 1.05, 0.85, 1.05, 0.85, 1.05, 0.7])
        for t in (-0.28, 0.28):
            x.turned(p + w * t * l, w, [(-0.4, q * 0.86), (-0.2, q * 1.0), (0.2, q * 1.0), (0.4, q * 0.86)], m["rope"], 9, (False, False), tones=[0.6, 1.0, 1.0, 0.6])
    elif kind == "lantern":
        s = size
        x.pipe([p + V((0, 0.2, 0)), p - V((0, 1.2 * s, 0))], 0.12, m["iron"], 5)
        q = p - V((0, 3.6 * s, 0))
        x.turned(q, "+y", [(0, 0.8 * s), (0.3 * s, 0.9 * s), (0.5 * s, 0.62 * s)], m["iron"], 8, tones=[0.8, 1.1, 0.8])
        x.turned(q, "+y", [(0.45 * s, 0.58 * s), (1.1 * s, 0.7 * s), (1.75 * s, 0.55 * s)], m["accent"], 8, tones=[0.9, 1.15, 0.9])
        x.turned(q, "+y", [(1.7 * s, 0.62 * s), (1.9 * s, 0.92 * s), (2.3 * s, 0.5 * s), (2.6 * s, 0.2 * s)], m["iron"], 8, tones=[0.8, 1.1, 1.1, 0.9])
    elif kind == "rag":
        l, o = length or 5.0, _dir(out)
        side = V((0, 1, 0)).cross(o).normalized() if abs(o.y) < 0.9 else V((1, 0, 0))
        st = [(p + o * 0.12 * math.sin(i * 1.7) - V((0, l * i / 4, 0)), o) for i in range(5)]
        _sheet(x, st, 1.3 * size, m["canvas"], side, 0.16, 4, 0.7, seed=RNG.random())
    else:
        raise ValueError(f"graft: {kind}?")
    return [x.done()]


# --- all together ---------------------------------------------------------------------------------------------------------------------------

def moved(parts, x=0.0, y=0.0, z=0.0, turn=0.0):
    """The parts moved by game units, after a turn about the vehicle's upright axis (degrees, to the left): a group built round the origin."""
    parts = flat(parts)
    for ob in parts:
        ob.matrix_world = Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ ob.matrix_world
    return parts


def flat(parts):
    """A list of parts without the lists in it."""
    out = []
    for p in parts:
        out.extend(flat(p)) if isinstance(p, (list, tuple)) else out.append(p)
    return out




SAND = (1.03, 1.0, 0.94)      # the colour of the dust, as a share of its brightness
CLEAN = ("Lamp",)


def _weather(low, high, seed):
    """How the desert lies on a point: its game place, its normal and its material's name to a factor each of red, green and blue."""
    def fn(p, n, name):
        if name.startswith(CLEAN):
            return 1.0, 1.0, 1.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / 13 + seed, p[1] / 13, p[2] / 13)))
        up = max(0.0, n[1] - 0.35) / 0.65
        base = (0.76 + 0.24 * t) * (1.05 - 0.20 * k) * (1 + 0.12 * up * (0.3 + 0.8 * k))
        dust = min(1.0, up * (0.3 + 0.7 * k) + (1 - t) * 0.5)
        return tuple(base * (1 + (d - 1) * dust) for d in SAND)
    return fn


def _runs(points, tris, corners, normals, places, wet, lit, rust, amount, rng):
    """Runs of rust under what is dark: narrow tongues on the skin below lips and grooves, cut along the skin's own triangles, rust in their middle and
    exactly the skin at their edges. points, tris: the skin; corners, normals, places: a colour, a normal and a place in the texture for each corner; wet: how
    dark a corner of a casting is (0 none), lit: how much sky it sees; rust: a triangle's colour in the middle of a run. Returns
    [(three (point, normal, uv, colour), the triangle under them)]."""
    tree = BVHTree.FromPolygons([tuple(p) for p in points], [tuple(int(i) for i in t) for t in tris])
    starts = np.argwhere((wet > 0.42) & (lit > 0.40))
    if not len(starts) or amount <= 0:
        return []
    at = [[V(points[i]) for i in t] for t in tris]
    across = [(b - a).cross(c - a) for a, b, c in at]

    def share(p, i, n):
        """A point's weights in a triangle of the skin, seen along n."""
        a, b, c = at[i]
        big = max(across[i].dot(n), 1e-9)
        return (c - b).cross(p - b).dot(n) / big, (a - c).cross(p - c).dot(n) / big, (b - a).cross(p - a).dot(n) / big

    def lay(shape, n):
        """A triangle [(point, how rusty)] cut along the triangles of the skin under it. Returns how much of it (seen along n) found no skin."""
        size = lambda a, b, c: abs((b - a).cross(c - a).dot(n))  # noqa: E731
        mid, bare = (shape[0][0] + shape[1][0] + shape[2][0]) / 3, size(*(p for p, _ in shape))
        for _, _, i, _ in tree.find_nearest_range(mid, max((p - mid).length for p, _ in shape)):
            if across[i].length < 1e-3 or across[i].normalized().dot(n) < 0.3 or not wet[i].max() > 0:
                continue
            poly = [(*share(p, i, n), f) for p, f in shape]
            for k in range(3):
                cutted = []
                for u, v in zip(poly[-1:] + poly[:-1], poly):
                    if (u[k] >= 0) != (v[k] >= 0):
                        t = u[k] / (u[k] - v[k])
                        cutted.append(tuple(x + (y - x) * t for x, y in zip(u, v)))
                    if v[k] >= 0:
                        cutted.append(v)
                poly = cutted
                if len(poly) < 3:
                    break
            if len(poly) < 3:
                continue
            made = []
            for *w, f in poly:
                nn = sum((V(normals[i][j]) * w[j] for j in range(3)), V((0, 0, 0))).normalized()
                colour = sum(corners[i][j] * w[j] for j in range(3)) * (1 + (np.array(rust[i]) - 1) * f)
                made.append((sum((at[i][j] * w[j] for j in range(3)), V((0, 0, 0))) + nn * (0.004 + 0.021 * min(1.0, f * 4)), nn, tuple(sum(places[i][j][k] * w[j] for j in range(3)) for k in (0, 1)), colour))
            for j in range(1, len(made) - 1):
                tri = (made[0], made[j], made[j + 1])
                x = (tri[1][0] - tri[0][0]).cross(tri[2][0] - tri[0][0])
                bare -= size(*(p for p, *_ in tri))
                if x.length > 1e-5:
                    out.append((tri if x.dot(tri[0][1] + tri[1][1] + tri[2][1]) > 0 else tri[::-1], i))
        return max(bare, 0.0)
    area = np.array([n.length / 2 for n in across])
    count = int(min(700, amount * area[wet.max(1) > 0].sum() / 130))
    out, taken, lines = [], [], np.empty((0, 4))
    for _ in range(count * 6):
        if len(taken) >= count:
            break
        t, c = starts[rng.randrange(len(starts))]
        p = at[t][c].lerp(at[t][(c + 1) % 3], rng.random() * 0.6) + V((rng.uniform(-0.6, 0.6), 0, rng.uniform(-0.6, 0.6)))
        if any((p - q).length < 1.1 for q in taken[-160:]):
            continue
        long, wide, deep = rng.choice((3.5, 5.0, 7.0, 10.0, 14.0)) * rng.uniform(0.8, 1.2), rng.uniform(0.8, 2.2), rng.uniform(0.6, 1.0)
        steps = max(6, round(long / 1.6))
        way, q = [], p
        while len(way) <= steps:
            q, _, i, _ = tree.find_nearest(q)
            w = share(q, i, across[i])
            n = sum((V(normals[i][j]) * w[j] for j in range(3)), V((0, 0, 0))).normalized()
            down = V((0, -1, 0)) - n * -n.y
            if down.length < 0.45 or n.y < -0.55 or not wet[i].max() > 0 or (way and way[-1][1].dot(n) < 0.5):
                break
            way.append((q, n, n.cross(down).normalized()))
            q = q + down.normalized() * (long / steps)
        while len(way) > 2 and (way[1][0] - way[0][0]).normalized().dot((way[2][0] - way[1][0]).normalized()) < 0.9:       # it starts below a bend, not as a hook
            way.pop(0)
        face = None
        while len(way) > 2:             # seen along one direction, so that its pieces meet at the skin's edges
            face = sum((n for _, n, _ in way), V((0, 0, 0))).normalized()
            if min(n.dot(face) for _, n, _ in way) > 0.6:
                break
            way.pop()
        if len(way) < 4 or (way[-1][0] - way[0][0]).length < 1.8 * wide:      # cut short it would be a patch, not a tongue
            continue
        # Two of them never lie over each other: they would be two faces in one plane.
        line = np.array([(*a[0].lerp(b[0], k / 3), wide * 0.6) for a, b in zip(way, way[1:]) for k in range(1, 4)] + [(*way[0][0], wide * 0.6)])
        if (np.linalg.norm(line[:, None, :3] - lines[None, :, :3], axis=2) < line[:, None, 3] + lines[None, :, 3] + 0.1).any():
            continue
        rows = []
        for j, (q, n, side) in enumerate(way):
            t = j / (len(way) - 1)
            w = wide * min(1.0, t * 5) * (1 - t) ** 0.6 * (1 + 0.2 * math.sin(t * long * 0.77 + long)) / 2
            f = deep * min(1.0, t * 4) * (1 - t ** 2) ** 0.7
            rows.append([(q - side * w, 0.0), (q, f), (q + side * w, 0.0)])
        before, bare = len(out), 0.0
        for j, (a, b) in enumerate(zip(rows, rows[1:])):
            for k in (0, 1):
                if j + 2 < len(rows):
                    bare += lay((a[k], b[k], b[k + 1]), face)
                if j:
                    bare += lay((a[k], b[k + 1], a[k + 1]), face)
        if bare > 0.12 * wide * long:           # half of it would hang over an edge or lie on skin turned away: a rag, not a run
            del out[before:]
            continue
        lines = np.concatenate([lines, line])
        taken.append(p)
    return out


CASTS = ("Cast", "Other")


def export(ob, prefix, path, weather, runs=1.0):
    """blendkit.export_tiled with the kit's tones, the castings' own normals and a weather that knows which way a face looks."""
    me = ob.data
    me.calc_loop_triangles()
    normals, ao = [c.vector for c in me.corner_normals], me.color_attributes.get("ao")
    shifts, deltas, own, tones, smooth = (me.attributes.get(k) for k in ("uv_shift", "shade_delta", "uv_own", "tone", "own_normal"))
    groups, skin, shades, turns, wet, sky, places = {}, [], [], [], [], [], []
    names = [slot.material.name for slot in ob.material_slots]
    casts = [n.startswith(CASTS) for n in names]

    def add(name, p, nn, uv, rgb):
        verts, idx, index = groups.setdefault(name, ([], [], {}))
        colour = tuple(int(round(255 * min(1.0, max(0.0, c)))) for c in rgb) + (255,)
        key = (*(round(c, 4) for c in p), *(round(c, 3) for c in nn), *(round(c, 5) for c in uv), colour)
        if key not in index:
            index[key] = len(verts)
            verts.append((tuple(p), tuple(nn), uv, colour))
        idx.append(index[key])
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        name = mat.name
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        ns = [V(smooth.data[i].vector) if smooth is not None and V(smooth.data[i].vector).length > 0.5 else normals[i] for i in tri.loops]
        over = sum(ns, V()).dot(fn) <= 0.02
        shift = shifts.data[tri.polygon_index].vector if shifts is not None else (0.0, 0.0)
        delta = deltas.data[tri.polygon_index].value if deltas is not None else 0.0
        rgbs, nns, dark, seen, uvs = [], [], [], [], []
        for loop, own_n in zip(tri.loops, ns):
            co, n = me.vertices[me.loops[loop].vertex_index].co, fn if over else own_n
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = tuple(own.data[loop].vector[:2]) if own is not None and own.data[loop].vector[2] > 0.5 else project(p, face, mat["tile"])
            uv = (uv[0] + shift[0], uv[1] + shift[1])
            lit = 1.0 if ao is None or name.startswith(CLEAN) else ao.data[loop].color[0]
            tone = tuple(tones.data[loop].vector) if tones is not None else (1, 1, 1)
            tone = tone if sum(tone) > 1e-4 else (1, 1, 1)
            rgb = [(0.42 + 0.58 * lit) * (1 + delta) * t * d * k for t, d, k in zip(mat["tint"], weather(p, nn, name), tone)]
            add(name, p, nn, uv, rgb)
            rgbs.append(rgb)
            nns.append(nn)
            seen.append(lit)
            uvs.append(uv)
            dark.append((1.001 - min(1.0, lit * sum(tone) / 3)) if casts[tri.material_index] else 0.0)
        skin.append(tuple(me.loops[i].vertex_index for i in tri.loops))
        shades.append(rgbs)
        turns.append(nns)
        wet.append(dark)
        sky.append(seen)
        places.append(uvs)
    if runs > 0 and any(casts):
        points = np.array([(-v.co.x, v.co.z, v.co.y) for v in me.vertices])
        skin, years = np.array(skin), [YEARS[slot.material.get("years", "ash")][3] for slot in ob.material_slots]
        rusts = [years[t.material_index] for t in me.loop_triangles]
        for corners, i in _runs(points, skin, np.array(shades), turns, places, np.array(wet), np.array(sky), rusts, runs, random.Random(5)):
            for p, nn, uv, rgb in corners:
                add(names[me.loop_triangles[i].material_index], p, nn, uv, rgb)
    subs = []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        subs.append((prefix + name, tangents(verts, idx), idx))
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(subs))
    print(f"wrote {path}: {sum(len(i) for _, _, i in subs) // 3} triangles in {len(subs)} materials, {len(me.loop_triangles)} without the runs")
    icons_due(ob, path)
    return [bpy.data.materials[name] for name in groups]


def _even(ob):
    """The baked shadow made one value a vertex, shared by the smooth faces round it, and smoothed once over its neighbours."""
    me = ob.data
    ao, smooth, count = me.color_attributes.get("ao"), me.attributes.get("own_normal"), len(me.loops)
    if smooth is None or ao is None:        # zcheck.py leaves the bake out
        return
    c, at, n = np.empty(count * 4, np.float32), np.empty(count, np.int32), np.empty(count * 3, np.float32)
    ao.data.foreach_get("color", c)
    me.loops.foreach_get("vertex_index", at)
    smooth.data.foreach_get("vector", n)
    c, n = c.reshape(-1, 4), n.reshape(-1, 3)
    start, total = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", start)
    me.polygons.foreach_get("loop_total", total)
    first, long = np.repeat(start, total), np.repeat(total, total)
    after = first + (np.arange(count) - first + 1) % long
    round_ = (n ** 2).sum(1) > 0.25
    _, group = np.unique(np.column_stack([at, np.round(n * 2).astype(int)]), axis=0, return_inverse=True)
    group = group.ravel()
    v = np.bincount(group, c[:, 0]) / np.bincount(group)
    more, many = np.bincount(group, v[group[after]], len(v)), np.bincount(group, minlength=len(v))
    more, many = more + np.bincount(group[after], v[group], len(v)), many + np.bincount(group[after], minlength=len(v))
    near = more / np.maximum(many, 1)
    v = np.maximum(0.6 * v + 0.4 * near, 0.72 * near)          # a lone dark point is a fold of the thinned skin, not a shadow
    c[round_, :3] = v[group][round_][:, None]
    ao.data.foreach_set("color", c.ravel())


def finish(name, parts, path, prefix, low=None, high=None, samples=48, seed=0.0, runs=0.4):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), bakes their shadows on each other and exports them as
    path, the materials named prefix + name; low..high: from which height to which the dust of the ground fades (default the lower half); runs: how
    many dark tongues of resin run down below lips and grooves (0 none; each about 24 triangles). Returns the materials used, for blendkit.write_tiled_materials (the lists of several meshes added up)."""
    parts = flat(parts)
    bpy.context.view_layer.update()
    for ob in parts:
        if ob.type != "MESH" or ob.data.attributes.get("shade_delta") is None:
            fk.apply(ob)
            vary(ob, RNG, (0.88, 1.0))
        smooth = ob.data.attributes.get("own_normal")
        if smooth is not None and ob.matrix_world.to_quaternion().angle > 1e-5:        # the castings' own normals turn with them
            v = np.empty(len(smooth.data) * 3, np.float32)
            smooth.data.foreach_get("vector", v)
            smooth.data.foreach_set("vector", (v.reshape(-1, 3) @ np.array(ob.matrix_world.to_quaternion().to_matrix()).T).astype(np.float32).ravel())
    body = join(name, parts, 55)
    bake_vertex_ao(body, samples)
    _even(body)
    ys = [v.co.z for v in body.data.vertices]
    low, high = min(ys) if low is None else low, min(ys) + 0.5 * (max(ys) - min(ys)) if high is None else high
    return export(body, prefix, path, _weather(low, high, seed), runs)
