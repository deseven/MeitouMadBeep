"""The castings' measures, chance and years, the mould of the turned, lofted and squared parts, and the outlines they are turned by."""
import os
import random

import bpy
import numpy as np

from common.blendkit import B, TEX_DIR
from kits import mouldkit
from kits.mouldkit import V, _mix, _mul

RNG = random.Random(11)

LIP = 1.6                               # the double lip round an opening (its outer roll's thickness)
FILLET = 1.1                            # how far two lumps run into each other where they meet
CORNER = 0.32                           # a soft rectangle's corner, as a share of its smaller side
TILE = 46                               # units one tile of the castings' stone covers: bigger than the lump it is on


def reseed(n):
    """Starts the kit's own chance anew (undulation, dirt, shades), so that a build gives the same model every time."""
    RNG.seed(n)


# A finish's years: what settled in its grooves, what ran down from them, its underside, the colour of its runs, and how much paler the brows are rubbed.
YEARS = {"earth": ((0.42, 0.39, 0.37), (1.28, 1.20, 1.10), (0.62, 0.60, 0.58), (0.55, 0.50, 0.45), 1.42),
         "clay": ((0.40, 0.36, 0.33), (0.74, 0.68, 0.62), (0.60, 0.57, 0.54), (0.55, 0.47, 0.40), 1.22),
         "paper": ((0.40, 0.345, 0.29), (0.74, 0.655, 0.56), (0.60, 0.56, 0.52), (0.55, 0.455, 0.37), 1.12),
         "soot": ((0.45, 0.43, 0.41), (1.45, 1.27, 1.12), (0.68, 0.66, 0.64), (0.70, 0.66, 0.62), 1.65),
         "ash": ((0.30, 0.225, 0.175), (0.66, 0.51, 0.41), (0.60, 0.545, 0.50), (0.56, 0.37, 0.255), 1.12),
         "umber": ((0.38, 0.36, 0.345), (1.12, 0.80, 0.58), (0.58, 0.565, 0.55), (1.22, 0.74, 0.47), 1.95),
         "basalt": ((0.38, 0.37, 0.365), (1.0, 0.88, 0.78), (0.58, 0.57, 0.565), (1.10, 0.86, 0.70), 1.85)}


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


def rrect(w, h, r=None, steps=2):
    """A soft rectangle: 4 * (steps + 1) points, counter-clockwise; steps 0: a square-cornered one."""
    return mouldkit.rrect(w, h, r, steps, CORNER)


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


class Mould(mouldkit.Mould):
    """mouldkit's, for the turned, lofted and squared parts: its faces take their material's years, and are shaded round."""
    rng, corner, suit = RNG, CORNER, staticmethod(_suit)

    def __init__(self, name):
        super().__init__(name)
        self.soft = True            # faces made while it is set are shaded round; off for what has true edges (rods, boards)
        self.round = []             # whether each face is

    def face(self, points, mat, uvs=None, tones=1.0, out=None):
        before = len(self.faces)
        super().face(points, mat, uvs, tones, out)
        self.round += [self.soft] * (len(self.faces) - before)

    def done(self):
        ob = super().done()
        me = ob.data
        around, flats = [V((0, 0, 0)) for _ in self.points], []
        for f in self.faces:
            pts = [self.points[i] for i in f[0]]
            n = sum((pts[i].cross(pts[(i + 1) % len(pts)]) for i in range(len(pts))), V((0, 0, 0)))
            flats.append(n.normalized())
            for k, i in enumerate(f[0]):
                a, b = pts[k - 1] - pts[k], pts[(k + 1) % len(pts)] - pts[k]
                around[i] += flats[-1] * (a.angle(b, 0.0) if a.length > 1e-6 and b.length > 1e-6 else 0.0)
        round_ = me.attributes.new("own_normal", "FLOAT_VECTOR", "CORNER")
        for poly, f, n, soft in zip(me.polygons, self.faces, flats, self.round):
            if soft:
                for loop, i in zip(poly.loop_indices, f[0]):
                    v = around[i].normalized()
                    round_.data[loop].vector = B(v if v.dot(n) > 0.28 else n)
        return ob


# --- turned parts' outlines ----------------------------------------------------------------------------------------------------------------

def _round(x, at, axis, r, profile, mat, sides=12, length=None, caps=(True, True), **k):
    """A turned piece from a profile of (along, radius, tone), in shares of length and r."""
    n = r if length is None else length
    return x.turned(at, axis, [(t * n, q * r) for t, q, _ in profile], mat, sides, caps, tones=[c for _, _, c in profile], start=RNG.uniform(0, 1), **k)


BALL = [(-1.0, 0.13, _t(1.08)), (-0.90, 0.46, _t(1.10)), (-0.69, 0.735, _t(1.02, 0.1)), (-0.61, 0.70, _t(0.8, 0.9)), (-0.53, 0.84, _t(1.0, 0.2)), (0.0, 1.0, _t(1.04, 0.08)),
        (0.53, 0.84, _t(1.0, 0.2)), (0.61, 0.70, _t(0.8, 0.9)), (0.69, 0.735, _t(1.02, 0.1)), (0.90, 0.46, _t(1.10)), (1.0, 0.13, _t(1.08))]
BELL = [(0.0, 0.50, _t(0.9)), (0.05, 0.66, _t(1.08)), (0.17, 0.68, _t(1.05)), (0.22, 0.58, _t(0.9, 0.8)), (0.52, 0.64, _t(1.0, 0.12)), (0.74, 0.78, _t(0.95, 0.5)), (0.80, 0.90, _t(1.05, 0.1)), (0.92, 1.03, _t(1.18)), (1.0, 0.97, _t(1.28)),
        (0.97, 0.82, _t(1.0, 0.25)), (0.74, 0.60, _t(0.8, 0.7)), (0.40, 0.42, _t(0.45, 1.0))]

EYE = [(-0.12, 1.02, _t(0.8, 0.8)), (0.20, 1.0, _t(1.05, 0.12)), (0.36, 0.89, _t(1.2)), (0.40, 0.76, _t(1.24)), (0.28, 0.63, _t(0.8, 0.85)), (0.30, 0.54, _t(1.08)), (0.20, 0.44, _t(0.95, 0.4)), (-0.10, 0.36, _t(0.45, 1.0))]
