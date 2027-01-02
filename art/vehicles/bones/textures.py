"""Makes the Bones's two own textures, tiling both ways: textures/bones_bone.png (weathered bone, its grain down the picture: along a limb's way)
and textures/bones_pelt.png (a short-haired pelt, its hair lying down the picture). The game's own bone texture has no shininess in its alpha and
would shine as if it were wet. Run with Blender's Python (it needs numpy):

    Blender -b --factory-startup --python art/vehicles/bones/textures.py
"""
import os

import bpy
import numpy as np

SIZE = 1024
FU, FV = np.meshgrid(np.fft.fftfreq(SIZE) * SIZE, np.fft.fftfreq(SIZE) * SIZE)


def cloud(rng, across, down, fall=2.0, spread=0.2):
    """Noise that tiles, 0..1 (its middle at 0.5): about `across` blots over the width and `down` over the height, finer ones falling off with
    the power `fall`."""
    keep = 1 / (1 + np.sqrt((FU / across) ** 2 + (FV / down) ** 2) ** (fall * 1.5))
    keep[0, 0] = 0
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((SIZE, SIZE))) * keep))
    return np.clip(0.5 + n / n.std() * spread, 0, 1)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def bone(rng):
    clean, stain, old, deep = np.array((0.80, 0.765, 0.68)), np.array((0.56, 0.495, 0.40)), np.array((0.40, 0.37, 0.32)), np.array((0.28, 0.23, 0.18))
    brown = 0.85 * step(0.6 * cloud(rng, 4, 3) + 0.4 * cloud(rng, 11, 6), 0.40, 0.70)
    rgb = mix(clean, stain, brown)
    # Grey blotches where it lay in the open.
    grey = step(0.55 * cloud(rng, 13, 9, 1.6) + 0.45 * cloud(rng, 40, 26, 1.4), 0.42, 0.88) * step(cloud(rng, 3, 3), 0.34, 0.66)
    rgb = mix(rgb, old, 0.8 * grey)
    # Soft waves under a fine grain along the bone.
    light = (cloud(rng, 18, 7) - 0.5) * 0.20 + (cloud(rng, 90, 9, 1.3) - 0.5) * 0.18 + (cloud(rng, 230, 120, 1.0) - 0.5) * 0.12
    rgb = rgb * (1 + light)[..., None]
    # Long cracks where a drawn-out cloud crosses its middle, only in some places, and pores in clusters.
    crack = (1 - step(np.abs(cloud(rng, 9, 1.3, 1.9) - 0.5), 0.001, 0.0045)) * step(cloud(rng, 6, 3), 0.50, 0.60)
    pores = step(cloud(rng, 210, 150, 0.9), 0.82, 0.93) * step(cloud(rng, 7, 6), 0.48, 0.66)
    return mix(rgb, deep, np.clip(crack * 0.75 + pores * 0.7, 0, 1))


def pelt(rng):
    dark, mid, pale = np.array((0.135, 0.105, 0.082)), np.array((0.25, 0.195, 0.15)), np.array((0.43, 0.36, 0.28))
    # Locks of hair in clumps, single hairs in them, the coat's own patches under both.
    clump, hairs, coat = cloud(rng, 46, 11, 1.6), cloud(rng, 300, 26, 0.9), cloud(rng, 4, 3)
    t = 0.40 * clump + 0.38 * hairs + 0.30 * coat - 0.02
    rgb = mix(mix(dark, mid, step(t, 0.30, 0.56)), pale, step(t, 0.56, 0.82))
    return rgb * (0.80 + 0.40 * step(clump, 0.2, 0.6))[..., None]


def main():
    textures = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "textures"))
    for name, make, seed in (("bones_bone", bone, 7), ("bones_pelt", pelt, 3)):
        out = np.ones((SIZE, SIZE, 4), np.float32)
        out[..., :3] = np.clip(make(np.random.default_rng(seed)), 0, 1)
        print("mean", name, out[..., :3].mean(axis=(0, 1)).round(3))
        image = bpy.data.images.new(name, SIZE, SIZE)
        image.pixels[:] = out.ravel()
        image.filepath_raw = os.path.join(textures, f"{name}.png")
        image.file_format = "PNG"
        image.save()


main()
