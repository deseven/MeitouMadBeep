"""The engine-builders' measures and materials, the mould their parts are made in, and the finish."""
import functools
import math

from common import formkit as fk
from common.blendkit import tiled_material as T
from kits import platekit
from kits.mouldkit import _axes, _dir, _mul
from kits.platekit import ASH, HEAT, LIP, RNG, ROOT, SOOT, V, _weather, Frame, worn

Body = fk.Body          # Body(sections).at(z, angle), .normal(z, angle): where a shell's skin is (angle 0 the +x side, 90 the top), to bolt things on it


# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
PITCH = 8.0                             # a panel's width
PLATE = 0.55                            # a shell's plate
LAP = 0.42                              # how far every second course of a shell stands proud

FINISHES = ("slate", "soot", "cream", "ochre", "steel")
_PAINTS = {"slate": (0.372, 0.37, 0.358), "soot": (0.245, 0.24, 0.245), "cream": (0.70, 0.655, 0.58), "ochre": (0.60, 0.485, 0.345)}
_SECOND = {"slate": "cream", "soot": "ochre", "cream": "slate", "ochre": "soot", "steel": "soot"}


def materials(paint="slate", other=None):
    """The engine-builders' materials: black oily machinery and worn paint. paint is the shells' finish: "slate" (faded slate blue), "soot" (black),
    "cream" (dirty cream), "ochre" (dull ochre), all chipped to the dark metal, or "steel" (bare, scoured, light grey); other: the second one,
    for one or two parts taken from another machine (default: the one that goes with it)."""
    def shell(name, finish):
        if finish == "steel":
            return T(name, "greywall02.dds", 24, "BoneLoop_NML.dds", rough=0.7, tint=(0.56, 0.55, 0.52))
        return T(name, "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", rough=0.85, tint=_PAINTS[finish])
    oily = lambda name, k, tile=15: T(name, "steel.png", tile, own=True, rough=0.55, tint=(0.99 * k, 0.975 * k, 0.965 * k))
    cast = lambda name, tint, tile, rough=0.85: T(name, "BoneLoop_DIF_WHITE_HI.dds", tile, "BoneLoop_NML.dds", rough=rough, tint=tint)
    return {
        "paint": shell("Shell", paint), "other": shell("Other", other or _SECOND[paint]),
        "accent": T("Accent", "Scratch_C_13.dds", 15, "Scratch_C_13_n.dds", rough=0.9, tint=_PAINTS["soot" if paint == "cream" else "cream"]),
        "yellow": T("Yellow", "METAL0059.dds", 10, "METAL0059_n.dds", rough=0.9, tint=(0.60, 0.58, 0.56)),
        "iron": oily("Iron", 0.68), "frame": oily("Frame", 0.76, 18), "deck": oily("Deck", 0.70, 21),
        "alu": cast("Alu", (0.62, 0.69, 0.75), 11, 0.75), "raw": cast("Raw", (0.52, 0.595, 0.67), 9, 0.7), "burnt": cast("Burnt", (0.80, 0.89, 0.965), 9, 0.95),
        "mesh": T("Mesh", "metalstep.dds", 7, rough=0.9, tint=(0.74, 0.71, 0.68)), "core": T("Core", "metalstep.dds", 3.4, rough=0.95, tint=(0.50, 0.48, 0.46)),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.62, 0.62, 0.60)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.42, 0.385, 0.42)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.36, 0.48, 0.60)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.50, 0.53, 0.58)),
        "rope": T("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.43, 0.43, 0.45)),
        "rubber": T("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.62, 0.62, 0.62)),
        "hole": T("Hole", "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.34, 0.31, 0.30)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.35, bump=False, tint=(0.36, 0.40, 0.41)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.92, 0.89, 0.83)),
    }


# --- frames ---------------------------------------------------------------------------------------------------------------------------------

def on(body, z, angle, lift=LAP, up=None):
    """The Frame on the skin of a shell or a hull (its sections, or a Body) at z and angle: 0 the +x side, 90 the top, 180 the -x side, 270 the bottom.
    lift: over the low courses; every second one stands LAP proud, so with less a part may drown in the plate."""
    body = body if isinstance(body, fk.Body) else fk.Body(body)
    n = body.normal(z, angle)
    return Frame(body.at(z, angle, lift), n, up if up is not None else ((0, 1, 0) if abs(n.y) < 0.8 else (0, 0, 1)))


# --- the mould: every part here is made in one ----------------------------------------------------------------------------------------------

class Mould(platekit.Mould):
    """platekit's, with the exhaust stub."""

    def stub(self, at, out, m, length=4.0, r=0.85, back=(0, 0, -1), sweep=1.0, sides=8, flare=1.22, flange=True, tone=1.0, squash=0.82, root=ROOT):
        """The exhaust stub: out of a flange at at, swept towards back, wider at its mouth, which is cut slanting (square to out) and burnt. root:
        its tone where it begins (HEAT when it goes on from a pipe)."""
        at, o, bk = V(at), _dir(out), _dir(back)
        bk = (bk - o * bk.dot(o))
        bk = bk.normalized() if bk.length > 1e-3 else _axes(o)[0]
        end = (o + bk * sweep).normalized()
        path = [at, at + o * length * 0.34, at + o * length * 0.34 + end * length * 0.72]
        third = o.cross(bk).normalized()

        def ring(c, d, q, cut=0.0, shift=0.0):
            x = (bk - d * bk.dot(d)).normalized()
            pts = []
            for i in range(sides):
                a = math.tau * (i + 0.5) / sides
                e = x * math.cos(a) * q + third * math.sin(a) * q * squash
                p = c + e + d * shift
                p -= d * (e.dot(o) / max(0.45, d.dot(o))) * cut
                pts.append(p)
            return pts
        mid = (o + end).normalized()
        big = r * flare
        rings = [ring(path[0], o, r * 0.92), ring(path[1], mid, r), ring(path[1].lerp(path[2], 0.62), end, r * (1 + (flare - 1) * 0.62), 0.75),
                 ring(path[2], end, big, 1), ring(path[2], end, big * 0.76, 1), ring(path[2], end, big * 0.66, 1, -r * 1.5)]
        self.loft(rings, m["burnt"], (False, True), tones=[_mul(c, tone) for c in (root, HEAT, ASH, SOOT, LIP)] + [0.1], caps_mat=(None, m["hole"]), caps_tone=(1, 0.6))
        if flange:
            self.turned(at - o * 0.05, o, [(0, r * 1.5), (0.42, r * 1.5), (0.5, r * 1.36)], m["iron"], sides, (False, True), tones=[0.8, 1.1, 1.0])
        self.soot.append((path[2] + end * r * 2.2, r * 5.5))
        return path[2]


# --- all together ---------------------------------------------------------------------------------------------------------------------------
export = functools.partial(platekit.export, deep=lambda name: 0.34 if name.startswith(("Iron", "Frame")) else 0.52)       # dark in the folds


def finish(name, parts, path, prefix, low=None, high=None, samples=48, seed=0.0):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), varies, bakes and exports them as path, the materials
    named prefix + name; low..high: from which height to which the dirt of the ground fades (default the lower half). Soot settles round the
    exhausts' mouths and oil under the engines by themselves. Returns the materials used, for blendkit.write_tiled_materials (the lists of
    several meshes added up)."""
    body, low, high, soot, oil = worn(name, parts, RNG, samples, low, high)
    return export(body, prefix, path, _weather(low, high, seed, soot, oil))
