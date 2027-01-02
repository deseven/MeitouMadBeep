"""The armourers' materials: lacquered and bare steel, silk, hide, wood."""
import os

import bpy
import numpy as np

from common import blendkit
from common.blendkit import tiled_material as T

PAINTS = ("steel", "black", "bone")
SWAPPED = {"steel": "black", "black": "steel", "bone": "steel"}
STEEL, LACQUER = "armour.png", "lacquer.png"       # made by the kit when they are missing
CHIPS = {"steel": 0, "black": 1, "bone": 3}         # places on a slat's rim where the lacquer is gone


def _steel_texture():
    """The kit's bare steel: the mod's scratched steel.png made lighter, calmer and less orange, written beside it when it is missing."""
    path = os.path.join(blendkit.TEX_DIR, STEEL)
    if not os.path.exists(path):
        src = bpy.data.images.load(os.path.join(blendkit.TEX_DIR, "steel.png"))
        w, h = src.size
        rgba = np.array(src.pixels[:], dtype=np.float32).reshape(h, w, 4)
        grey = rgba[..., :3].mean(axis=2, keepdims=True)
        away = grey - grey.mean()
        level = 0.43 + np.where(away > 0, 0.42 * away / (1 + 1.1 * away), 0.75 * away)          # the scuffs and the rust stand out less
        rgba[..., :3] = np.clip(level * (1 + 0.42 * (rgba[..., :3] / np.maximum(grey, 1e-3) - 1)), 0, 0.9)
        rgba[..., 3] = 1
        blendkit.write_png(path, rgba)
        bpy.data.images.remove(src)


def _lacquer_texture():
    """Old pale lacquer: chalky, crazed by the steel's scratches, with chips down to it; written beside armour.png when it is missing."""
    path = os.path.join(blendkit.TEX_DIR, LACQUER)
    if os.path.exists(path):
        return
    src = bpy.data.images.load(os.path.join(blendkit.TEX_DIR, STEEL))
    w, h = src.size
    rgba = np.array(src.pixels[:], dtype=np.float32).reshape(h, w, 4)
    noise = np.random.default_rng(7)
    r = np.hypot(np.fft.fftfreq(h)[:, None] * h, np.fft.fftfreq(w)[None] * w)

    def cloud(low, high):       # noise of low to high waves across the tile
        n = np.fft.ifft2(np.fft.fft2(noise.standard_normal((h, w))) * ((r >= low) & (r <= high)) / np.maximum(r, 1)).real
        return n / n.std()
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))  # noqa: E731
    grey = rgba[..., :3].mean(axis=2)
    chips = 0.95 * cloud(3, 34) + 0.3 * cloud(30, 160)
    bare, rim = ease((chips - 1.85) / 0.08), ease((chips - 1.5) / 0.35)
    chalk = np.clip(0.66 + 0.055 * cloud(1, 9) + 0.015 * cloud(20, 120) + 0.45 * np.minimum(grey - grey.mean(), 0.08), 0.35, 0.85) * (1 - 0.22 * rim)
    pale = chalk[..., None] * np.array((1.0, 0.985, 0.92), dtype=np.float32)
    rgba[..., :3] = pale + (0.85 * rgba[..., :3] - pale) * bare[..., None]
    blendkit.write_png(path, rgba)
    bpy.data.images.remove(src)


def materials(paint="steel", accent="ochre", tag=""):
    """The materials every part takes, by role: paint (steel: bare scratched steel with brown stains; black: lacquer worn to the steel; bone: old chalky
    lacquer, light grey with a trace of yellow, chipped down to the steel), lame (the dark finish of what is made of lames: black lacquer, on a black vehicle dark steel), other (the finish
    of a row taken from another vehicle), accent (dull ochre, or "bone"), mark (bone paint), edge (steel worn bare), frame (black forged bars), iron
    (rivets, guard plates), raw (bare metal), deck, wood, hide (cushions), strap, tie, board (the leather behind a row), cord, rope, canvas, rubber, hole
    (what lies in the dark), lamp (a lens). tag: put behind the materials' names, when one mesh has two finishes' sets."""
    _steel_texture()
    _lacquer_texture()

    def bare(name, tint, tile=17):
        return T(name + tag, STEEL, tile, own=True, rough=0.95, tint=tint)

    def dark(name, tint, tile=19):
        return T(name + tag, STEEL, tile, own=True, rough=0.95, tint=tint)

    def lacquer(name, tint, tile=20):
        return T(name + tag, LACQUER, tile, own=True, rough=0.95, tint=tint)

    def skin(name, tint, tile=7):
        return T(name + tag, "Leatheresque_DIF.dds", tile, "Leatheresque_NML.dds", rough=0.95, tint=tint)
    issue = {"steel": lambda n: bare(n, (0.61, 0.62, 0.63)), "black": lambda n: dark(n, (0.345, 0.34, 0.335)), "bone": lambda n: lacquer(n, (0.51, 0.50, 0.495))}
    out = {
        "paint": issue[paint]("Paint"), "other": issue[SWAPPED[paint]]("Other"),
        "lame": dark("Lame", (0.53, 0.525, 0.515)) if paint == "black" else issue["black"]("Lame"),
        "accent": lacquer("Accent", (0.33, 0.285, 0.215) if accent == "ochre" else (0.51, 0.50, 0.495)),
        "mark": lacquer("Mark", (0.47, 0.465, 0.455), 14),
        "edge": bare("Edge", (0.80, 0.80, 0.79), 9),
        "frame": dark("Frame", (0.345, 0.335, 0.315), 14), "iron": dark("Iron", (0.47, 0.455, 0.435), 10), "raw": bare("Raw", (0.58, 0.575, 0.56), 12),
        "deck": dark("Deck", (0.47, 0.47, 0.465)),
        "wood": T("Wood" + tag, "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.62, 0.62, 0.61)),
        "hide": skin("Hide", (0.41, 0.415, 0.48), 14),
        "strap": T("Strap" + tag, "Leatheresque_DIF.dds", 13, None, rough=0.95, tint=(0.24, 0.24, 0.29)),
        "tie": skin("Tie", (0.20, 0.18, 0.20), 9), "board": skin("Board", (0.21, 0.20, 0.22), 11),
        "canvas": T("Canvas" + tag, "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.52, 0.55, 0.58)),
        "rope": T("Rope" + tag, "rope.png", 3, own=True, rough=0.95, tint=(0.62, 0.70, 0.82)),
        "cord": T("Cord" + tag, "rope.png", 5, own=True, rough=0.95, tint=(0.40, 0.435, 0.51)),
        "rubber": T("Rubber" + tag, "rubber.png", 8, own=True, rough=0.9),
        "hole": T("Hole" + tag, "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.36, 0.34, 0.33)),
        "lamp": T("Lamp" + tag, "Scratch_C_82.dds", 9, None, rough=0.4, tint=(1.0, 0.92, 0.78)),
    }
    for key, chips in (("paint", CHIPS[paint]), ("other", CHIPS[SWAPPED[paint]]), ("accent", 3)):
        out[key]["chips"] = chips
    for key, pale in (("paint", paint == "bone"), ("accent", accent != "ochre")):
        out[key]["pale"] = pale
    return out


def _mat(m, mat):
    return m[mat] if isinstance(mat, str) else mat
