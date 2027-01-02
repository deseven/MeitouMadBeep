"""The rigs' measures, materials and chance, and the mould their parts are made in."""
import math
import random

from common.blendkit import tiled_material as T
from kits import mouldkit
from kits.mouldkit import V, _axes, _mul

RNG = random.Random(11)


# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
S, M, L = 1.0, 1.35, 1.8                # the angle irons' widths
SIZES = {"S": S, "M": M, "L": L}
PITCH = 8.0                             # a grating's and a sheet's width
RIVET = 0.28                            # a bolt's radius


def reseed(n):
    """Starts the kit's own chance anew (dents, shades, which bar is bent), so that a build gives the same model every time."""
    RNG.seed(n)


FINISHES = ("sand", "lead", "cream")
_PAINTS = {"sand": (0.47, 0.447, 0.40), "lead": (0.345, 0.335, 0.312), "cream": (0.575, 0.54, 0.465)}
_SECOND = {"sand": "lead", "lead": "cream", "cream": "lead"}


def materials(paint="sand", other=None):
    """The drillers' materials. paint is the tanks' finish: "sand" (pale warm grey), "lead" (mid grey), "cream" (faded bone); other: the second one, for a
    part taken from another rig (default: the one that goes with it). The rest is the same on every vehicle: frame (the lattice, black-brown iron),
    iron (castings), lead (pipes and valve bodies), flange (brown), accent (dull ochre: valve wheels, one band), sheet (corrugated iron), deck, oil."""
    tank = lambda name, k: T(name, "greywall02.dds", 24, "Scratch_C_13_n.dds", rough=0.85, tint=_PAINTS[k])
    bone = lambda name, tint, tile, rough=0.85: T(name, "BoneLoop_DIF_WHITE_HI.dds", tile, None, rough=rough, tint=tint)
    return {
        "paint": tank("Tank", paint), "other": tank("Second", other or _SECOND[paint]),
        "frame": T("Frame", "greywall02.dds", 13, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.250, 0.237, 0.222)), "iron": bone("Iron", (0.25, 0.262, 0.28), 9, 0.7),
        "lead": bone("Lead", (0.47, 0.515, 0.55), 12, 0.75), "flange": bone("Flange", (0.275, 0.255, 0.24), 9), "raw": bone("Raw", (0.40, 0.445, 0.485), 8, 0.75),
        "burnt": bone("Burnt", (0.52, 0.55, 0.58), 9, 0.95),
        "accent": T("Accent", "Scratch_C_13.dds", 9, "Scratch_C_13_n.dds", rough=0.9, tint=(0.335, 0.285, 0.215)),
        "sheet": T("Sheet", "basicGate.dds", 19, "basicGate_n.dds", rough=0.9, tint=(0.385, 0.36, 0.385)),
        "deck": bone("Deck", (0.36, 0.37, 0.385), 9), "oil": T("Oil", "wall02.dds", 9, "wall02_n.dds", rough=0.8, tint=(0.30, 0.275, 0.27)),
        "cable": T("Cable", "rope.png", 2.4, own=True, rough=0.9, tint=(0.20, 0.215, 0.245)),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.72, 0.72, 0.70)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.42, 0.42, 0.49)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.8, tint=(0.62, 0.78, 0.92)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.38, 0.40, 0.42)),
        "rope": T("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.60, 0.66, 0.76)),
        "rubber": T("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.60, 0.59, 0.58)),
        "hole": T("Hole", "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.34, 0.31, 0.30)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.7, bump=False, tint=(0.42, 0.38, 0.33)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.92, 0.89, 0.83)),
    }


# --- frames ---------------------------------------------------------------------------------------------------------------------------------

def _off(x=0.06):
    return 1 + RNG.uniform(-x, x)


# --- the mould: every part here is made in one ----------------------------------------------------------------------------------------------

def _size(size):
    return SIZES[size] if isinstance(size, str) else float(size)


def _clamp(x, lo, hi):
    return max(lo, min(hi, x))


class Mould(mouldkit.Mould):
    """mouldkit's, with the drillers' bolts and flange pairs; the lattice's texture runs along its bars."""
    rng = RNG

    def rivet(self, at, out, mat, r=RIVET, tone=1.16):
        at, (ex, ey, w) = V(at), _axes(out)
        self.piece += 1
        s = RNG.uniform(0, 1.5)
        ring = [at - w * 0.04 + (ex * math.cos(s + math.tau / 4 * i) + ey * math.sin(s + math.tau / 4 * i)) * r for i in range(4)]
        for i in range(4):
            self.face([ring[i], ring[(i + 1) % 4], at + w * r * 0.40], mat, None, [_mul(tone, 0.6), _mul(tone, 0.6), _mul(tone, 1.3)], w)

    def flange(self, at, axis, r, mat, sides=8, tone=1.0, studs=6, blind=False, nut=None):
        """The bolted pair of thick discs round a pipe of radius r, its middle at at; studs: how many bolts; blind: the last one closed (a lid)."""
        t, big = max(0.3, r * 0.32), r * 1.42 + 0.42
        prof = [(-t, r * 0.96), (-t, big), (-0.07, big), (0.0, big * 0.88), (0.07, big), (t, big), (t, r * 0.5 if blind else r * 0.96)]
        self.turned(at, axis, prof, mat, sides, (False, blind), tones=[0.75, 1.3, 1.05, 0.35, 1.05, 1.35, 0.95], shade=tone)
        ex, ey, w = _axes(axis)
        for i in range(studs):
            a = math.tau * (i + 0.5) / studs
            p = (ex * math.cos(a) + ey * math.sin(a)) * (r + big) * 0.5
            for k in (-1, 1):
                self.rivet(V(at) + p + w * k * t, w * k, nut or mat, max(0.2, (big - r) * 0.34), 1.35 * tone)
        return self

    @staticmethod
    def _along(points, uvs, move, tile):
        """The lattice's texture runs along the bars, clear of its picture's dark foot: it would show as a hard step across them."""
        if uvs:
            uvs = [(v + move[1], u + move[0]) for u, v in uvs]
        else:
            d = max((b - a for a, b in zip(points, points[1:] + points[:1])), key=lambda e: e.length).normalized()
            n = max(((points[i - 1] - points[i]).cross(points[(i + 1) % len(points)] - points[i]) for i in range(len(points))), key=lambda e: e.length).normalized()
            e = n.cross(d)
            uvs = [(p.dot(d) / tile + move[0], p.dot(e) / tile + move[1]) for p in points]
        low, high = min(v for _, v in uvs), max(v for _, v in uvs)
        start = 0.16 + (low % 1.0) * max(0.0, 0.8 - (high - low))
        return [(u, v - low + start) for u, v in uvs]

    def lie(self, ids, mat, uvs, move):
        if not mat.name.startswith("Frame"):
            return uvs, move
        return self._along([self.points[i] for i in ids], uvs, move, mat["tile"]), (0.0, 0.0)
