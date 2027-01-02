"""The Cicada's gondola: its measures and materials."""
import math
import os

import numpy as np
from mathutils import Vector

from common import formkit as fk
from common.blendkit import TEX_DIR, tiled_material, write_png

DECK, GROUND = 3.0, -4.5
# The pockets: their middles' z, half their length, the turret nodes' x.
POCKETS, POCKET_H, NODE_X = (38.0, -66.0), 10.0, 34.0
# The seats' points (Cicada.cs's): the pilot, the co-pilot, the navigator.
SEATS = ((0.0, DECK, 66.0), (-13.0, DECK, 55.0), (13.0, DECK, 55.0))
# The lamp's glass on its stalk off the bow (Cicada.cs's light).
LAMP = (13.0, 5.4, 85.0)
# The legs on each side: the z of the foot on the deck's edge, of the knee and of the claws on the pole.
LEGS = ((52.0, 57.5, 84.0), (-2.0, -3.0, -6.0), (-51.0, -55.0, -95.0))
FOOT, KNEE = (26.6, 1.7), (32.4, 24.0)
# The thin rim round the deck: its half width and height, and its way round the bow (the left half).
RIM_X, RIM_Y, RIM_R = 26.4, 1.45, 0.5
BOW = ((RIM_X, 50.0), (25.9, 58.0), (23.4, 67.0), (18.2, 75.4), (10.2, 81.6), (0.0, 84.2))
# The cross ribs' z, and the two spars' x.
RIBS, SPAR_X = (52.0, 27.0, -2.0, -28.0, -51.0, -77.0), 21.2
RAMP_W, RAMP_L = 30.0, 22.0
# The rails' posts along each side.
POSTS = (27.4, 13.0, -13.4, -27.6, -41.6, -55.4)
# An engine's mount on the right (the left one mirrors it): Cicada.cs's; how high its crank lies over it; the chains' plane.
ENGINE, CRANK, CHAIN_Z = (-8.8, 18.3, -166.0), 2.7, -176.0
# A fuel drum's middle on the left: Cicada.cs's tanks.
TANK = (4.4, 33.2, -139.0)


class Capsule(fk.Body):
    """The capsule's outline: below its widest it drops more squarely to the deck, ahead of its nose, so that the two at its sides have room for their
    feet."""

    def _raw(self, z, angle):
        w, y0, y1, n, dx = self.station(z)
        if math.sin(math.radians(angle)) < 0:
            n += low_corner(z)
        x, y = fk.superellipse(max(w, 1e-4), y0, max(y1, y0 + 1e-4), n, angle)
        return Vector((x + dx, y, z))


def low_corner(z):
    return 0.9 * max(0.0, min(1.0, (69.0 - z) / 6.0))


# The capsule: (z, half width, bottom, top, squareness).
POD = Capsule([(49.6, 17.0, 1.0, 21.2, 2.6), (56.0, 18.7, 0.6, 22.6, 2.6), (63.0, 18.9, 0.6, 22.9, 2.6), (70.0, 17.2, 0.8, 21.7, 2.5),
               (75.5, 13.8, 1.4, 18.9, 2.4), (79.6, 9.0, 2.9, 14.8, 2.3), (81.7, 5.2, 4.7, 11.9, 2.2), (82.7, 2.4, 6.5, 10.0, 2.0),
               (83.05, 0.05, 8.2, 8.3, 2.0)])
PORT = (18.6, 13.0, 59.0)       # the left look-out's middle
WINDOW = (11.4, 14.7, 6.2)      # the opening ahead of the pilot: half its width, its middle's height, how high it is


def crazed(n=512, cells=620):
    """The capsule's skin in art/textures, made when it isn't there: an old pale glaze, crazed in patches and browned along those cracks, calm between."""
    path = os.path.join(TEX_DIR, "crazed.png")
    if os.path.exists(path):
        return
    rng = np.random.default_rng(21)
    y, x = (np.mgrid[0:n, 0:n] / n).astype(np.float32)

    def clouds(most, waves=26):     # a soft field about 0 that repeats with the tile
        out = np.zeros_like(x)
        for _ in range(waves):
            a, b = rng.integers(-most, most + 1, 2)
            out += np.sin(math.tau * (a * x + b * y) + rng.uniform(0, math.tau)) / (1 + 0.5 * math.hypot(a, b))
        return out / out.std()

    seeds = rng.random((cells, 2))
    points = np.concatenate([seeds + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]).astype(np.float32)
    points = points[(points > -0.2).all(axis=1) & (points < 1.2).all(axis=1)]
    u, v, gap = x + 0.006 * clouds(9), y + 0.006 * clouds(9), np.empty_like(x)
    for r in range(0, n, 32):       # how much farther the second nearest seed is than the nearest: 0 on the cracks between their cells
        d = (u[r:r + 32, :, None] - points[:, 0]) ** 2 + (v[r:r + 32, :, None] - points[:, 1]) ** 2
        near = np.sqrt(np.partition(d, 1, axis=-1)[..., :2])
        gap[r:r + 32] = np.abs(near[..., 1] - near[..., 0])
    worn = np.clip(0.4 * clouds(3) + 0.2, 0, 1)
    crack = np.clip(1.2 - gap / 0.0026, 0, 1) * (0.06 + 0.5 * worn)
    brown = (np.clip(1 - gap / 0.012, 0, 1) * 0.6 + 0.4) * worn
    tone = 0.72 + 0.018 * clouds(6) + 0.012 * rng.standard_normal((n, n))
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(tone[..., None] * np.array((1.0, 0.975, 0.94)) * (1 - 0.6 * crack)[...,
            None] * (1 - brown[..., None] * np.array((0.13, 0.19, 0.27))), 0, 1)
    write_png(path, rgba)


def materials():
    """The gondola's materials: pale worn paint for what is left of the ancient machine, dark forged iron for what carries it,
    weathered timber, old hemp, sailcloth and a darker, oiled cloth."""
    crazed()
    t = tiled_material
    white, white_n = "BoneLoop_DIF_WHITE_HI.dds", "BoneLoop_NML.dds"
    return {
        "g_shell": t("GShell", "crazed.png", 24, own=True, rough=0.9, tint=(0.62, 0.585, 0.52)),
        "g_spar": t("GSpar", white, 22, white_n, rough=0.8, tint=(0.60, 0.605, 0.595)),
        "g_iron": t("GIron", white, 18, white_n, rough=0.65, tint=(0.31, 0.295, 0.275)),
        "g_steel": t("GSteel", white, 14, white_n, rough=0.6, tint=(0.45, 0.43, 0.405)),
        "g_flake": t("GFlake", "Vast_Clutter_SKin_DIF.dds", 40, "Vast_Clutter_SKin_NML.dds", rough=0.8, tint=(0.58, 0.57, 0.60)),
        "g_rust": t("GRust", "BoneLoop_DIF.dds", 14, white_n, rough=0.75, tint=(0.95, 0.92, 0.92)),
        "g_inside": t("GInside", "METAL0059.dds", 22, "METAL0059_n.dds", rough=0.85, tint=(0.17, 0.16, 0.155)),
        "g_plank": t("GPlank", "OldTimber_DIF.dds", 20, "OldTimber_NML.dds", rough=0.85, tint=(0.92, 0.80, 0.66)),
        "g_pole": t("GPole", "bough.png", 26, own=True, rough=0.97, tint=(0.52, 0.44, 0.355)),
        "g_yellow": t("GYellow", "Severe_C_25.dds", 14, "Severe_C_25_n.dds", rough=0.75, tint=(0.84, 0.67, 0.47)),
        "g_canvas": t("GCanvas", "Tiling_Cloth_diffuse.dds", 30, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.60, 0.565, 0.48)),
        "g_hide": t("GHide", "Tiling_Cloth_diffuse.dds", 23, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.45, 0.42, 0.39)),
        "g_rope": t("GRope", "rope.png", 9, own=True, rough=0.95, tint=(0.52, 0.51, 0.52)),
        "g_glass": t("GGlass", "Scratch_C_82.dds", 12, rough=0.3, bump=False, tint=(0.88, 0.82, 0.68)),
        "g_dark": t("GDark", white, 14, white_n, rough=0.9, tint=(0.14, 0.135, 0.135)),
        # What the cutters leave: raw metal (formkit's cutters take the material of this name).
        "g_cut": t("cutter", "BoneLoop_DIF.dds", 14, white_n, rough=0.8, tint=(1.0, 0.9, 0.85)),
    }
