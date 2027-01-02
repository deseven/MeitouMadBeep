"""Makes the Goby's own textures, tiling both ways (own=True in blendkit.tiled_material): boards or strips of plate side by side across the picture, what
runs along them down it. The left edge of each is its lower one on the boat.

    Blender -b --factory-startup --python art/vehicles/goby/textures.py -- <name>...

wood: bare boards, worn smooth, no nails in them. plate: strips of the barges' brown iron with what is left of one pale old coat of paint on them, each
with less of it. Run with Blender's Python (it needs numpy).
"""
import os
import sys

import bpy
import numpy as np

SIZE, BOARDS = 1024, 4
FU, FV = np.meshgrid(np.fft.fftfreq(SIZE) * SIZE, np.fft.fftfreq(SIZE) * SIZE)
# Which board a pixel is on, how far across it (0..1), and how far down the picture (0..1).
BOARD = (np.arange(SIZE) * BOARDS // SIZE)[None, :].repeat(SIZE, 0)
S = ((np.arange(SIZE) + 0.5) / SIZE * BOARDS % 1.0)[None, :].repeat(SIZE, 0)
V = ((np.arange(SIZE) + 0.5) / SIZE)[:, None].repeat(SIZE, 1)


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


def save(name, rgb):
    out = np.ones((SIZE, SIZE, 4), np.float32)
    out[..., :3] = np.clip(rgb, 0, 1)
    print(name, "mean", rgb.mean(axis=(0, 1)).round(3), "each", [rgb[BOARD == k].mean(axis=0).round(2).tolist() for k in range(BOARDS)])
    image = bpy.data.images.new(name, SIZE, SIZE)
    image.pixels[:] = out.ravel()
    image.filepath_raw = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "textures", f"goby_{name}.png"))
    image.file_format = "PNG"
    image.save()


# --- wood -----------------------------------------------------------------------------------------------------------------------------------

def rings(rng):
    """The year rings as the saw met them on each board, 0 just after a winter to 1 before the next: arches where it ran near the rings' own way, lines
    where it cut across them; and the knots' darkness."""
    r, dark = np.zeros((SIZE, SIZE)), np.zeros((SIZE, SIZE))
    drift = (cloud(rng, 5, 1.6, 2.4) - 0.5) * 0.22 + (cloud(rng, 16, 3, 2.0) - 0.5) * 0.07
    #         the pith's place across, how deep under the board, how that changes along it, knots (across, along, size)
    for k, (cx, h0, h1, h2, knots) in enumerate(((0.42, 0.50, 0.085, 0.02, ((0.72, 0.31, 0.075),)), (1.55, 0.35, 0.04, 0.01, ()),
                                                (0.60, 0.62, 0.075, 0.035, ((0.30, 0.74, 0.06),)), (-0.45, 0.45, 0.05, 0.02, ((0.55, 0.50, 0.055),)))):
        on = BOARD == k
        p = rng.uniform(0, 2 * np.pi, 4)
        x = S - cx - 0.10 * np.sin(2 * np.pi * V + p[0]) - 0.03 * np.sin(4 * np.pi * V + p[1])
        h = h0 + h1 * np.sin(2 * np.pi * V + p[2]) + h2 * np.sin(4 * np.pi * V + p[3])
        out = np.sqrt(x ** 2 + h ** 2) + drift * 0.55
        for a, b, size in knots:
            dv = (V - b + 0.5) % 1.0 - 0.5
            d2 = ((S - a) / size) ** 2 + (dv / (size * 0.36)) ** 2
            out = out + 0.13 * np.exp(-d2 * 0.42)
            dark = np.where(on, np.maximum(dark, np.exp(-(d2 * 1.5) ** 2)), dark)
        r = np.where(on, out, r)
    return (r / 0.040) % 1.0, dark


def checks(rng, count=34):
    """Cracks along the grain, open in their middle and running out to nothing."""
    out, sway = np.zeros((SIZE, SIZE)), (cloud(rng, 5, 5, 2.2) - 0.5) * 0.05
    for i in range(count):
        at, down, long, wide = (i % BOARDS + rng.uniform(0.08, 0.92)) / BOARDS, rng.random(), rng.uniform(0.05, 0.24), rng.uniform(0.6, 1.7)
        t = np.clip(np.abs((V - down + 0.5) % 1.0 - 0.5) / long * 2, 0, 1)
        off = np.abs((BOARD + S) / BOARDS + sway - at) * SIZE
        out = np.maximum(out, (1 - step(off, wide * (1 - t * t) - 0.5, wide * (1 - t * t) + 0.5)) * (t < 1) * (1 - 0.6 * t))
    return out


def boards(rng):
    """Bare boards: the rings' pale spring and dark winter wood, fine fibres, long checks, greyed in patches where the weather gets to them."""
    ring, knot = rings(rng)
    fibre = 0.55 * cloud(rng, 260, 5, 0.9) + 0.45 * cloud(rng, 420, 20, 0.7)
    late = step(ring, 0.30, 0.86) * (1 - step(ring, 0.90, 1.0)) * (0.55 + 0.9 * (cloud(rng, 24, 4, 1.4) - 0.2))
    spring, winter, grey = np.array((0.665, 0.565, 0.455)), np.array((0.435, 0.335, 0.245)), np.array((0.615, 0.585, 0.545))
    rgb = mix(np.broadcast_to(spring, (SIZE, SIZE, 3)), winter, np.clip(late, 0, 1) * 0.72)
    weather = step(0.6 * cloud(rng, 7, 3, 1.6) + 0.4 * cloud(rng, 40, 7, 1.2), 0.36, 0.68)
    rgb = mix(rgb, grey * (0.86 + 0.14 * (1 - late))[..., None], 0.62 * weather)
    rgb = rgb * (0.80 + 0.40 * fibre)[..., None] * (0.90 + 0.20 * cloud(rng, 6, 3, 1.8))[..., None]
    rgb = mix(rgb, np.array((0.23, 0.165, 0.12)), 0.85 * knot)
    # Long checks, and the wear of each board's edges.
    rgb = mix(rgb, np.array((0.16, 0.125, 0.095)), 0.8 * checks(rng))
    rim = np.minimum(S, 1 - S)
    return rgb * (0.80 + 0.20 * step(rim + 0.03 * (cloud(rng, 40, 12) - 0.5), 0.004, 0.035))[..., None] * np.array((1.0, 0.94, 1.03, 0.90))[BOARD][..., None]


def wood():
    save("wood", boards(np.random.default_rng(7)))


# --- the barge yard's plate -----------------------------------------------------------------------------------------------------------------

def plate():
    """Rolled iron under a brown skin, and on the first strips what is left of a pale paint: gone first at the lower edge, where the boat lies alongside, and
    at the upper one, where hands and ropes go over it; rust washed down out of what is bare."""
    rng = np.random.default_rng(21)
    dark, brown, dusty = np.array((0.212, 0.168, 0.140)), np.array((0.300, 0.238, 0.195)), np.array((0.375, 0.318, 0.268))
    t = 0.42 * cloud(rng, 9, 6, 1.7) + 0.36 * cloud(rng, 36, 24, 1.3) + 0.22 * cloud(rng, 190, 190, 0.9)
    iron = mix(mix(dark, brown, step(t, 0.34, 0.50)), dusty, 0.8 * step(t, 0.50, 0.72))
    rust = step(0.6 * cloud(rng, 70, 60, 1.4) + 0.4 * cloud(rng, 14, 11, 1.5), 0.58, 0.72)
    iron = mix(iron, np.array((0.36, 0.245, 0.178)), 0.45 * rust)
    # Down the plate the wet's runs, along it the rolls' marks and scratches; pits.
    runs = 0.6 * step(cloud(rng, 5, 130, 1.1), 0.50, 0.80) + 0.4 * step(cloud(rng, 5, 48, 1.4), 0.46, 0.72)
    iron = iron * (1.05 - 0.27 * runs * step(cloud(rng, 9, 8), 0.30, 0.58))[..., None] * (1 + 0.05 * (cloud(rng, 230, 7, 1.0) - 0.5))[..., None]
    scratch = 1 - step(np.abs(cloud(rng, 90, 3, 1.5) - 0.5), 0.0008, 0.0034)
    iron = mix(iron, np.array((0.47, 0.385, 0.33)), 0.45 * scratch * step(cloud(rng, 12, 9), 0.50, 0.66))
    iron = mix(iron, dark * 0.62, 0.6 * step(cloud(rng, 260, 260, 0.7), 0.80, 0.90))
    # The paint: how far each strip has gone, and where.
    gone = np.array((0.02, 0.10, 0.235, 0.9))[BOARD]
    edge = 0.26 * (1 - step(S, 0.02, 0.24)) + 0.18 * step(S, 0.80, 0.99)
    patch = 0.62 * cloud(rng, 10, 5, 2.0) + 0.28 * cloud(rng, 34, 22, 1.8) + 0.10 * cloud(rng, 150, 110, 1.2)
    worn = patch + gone + edge * (0.5 + 1.0 * (cloud(rng, 6, 9) - 0.5))
    bare = step(worn, 0.600, 0.614)
    bone, chalk, dull = np.array((0.605, 0.512, 0.434)), np.array((0.680, 0.596, 0.518)), np.array((0.505, 0.420, 0.350))
    tone = 0.5 + 0.6 * (0.5 * cloud(rng, 8, 5, 1.7) + 0.5 * cloud(rng, 44, 34, 1.4) - 0.5)
    coat = mix(mix(dull, bone, step(tone, 0.28, 0.5)), chalk, 0.7 * step(tone, 0.5, 0.78))
    coat = coat * (1 + 0.08 * (cloud(rng, 200, 200, 0.9) - 0.5))[..., None]
    wash = np.maximum(step(worn, 0.47, 0.60) * step(cloud(rng, 34, 30, 1.3), 0.38, 0.70), 0.9 * step(cloud(rng, 5, 95, 1.2), 0.52, 0.80) * step(worn, 0.36, 0.56))
    coat = mix(coat, np.array((0.40, 0.305, 0.235)), 0.62 * wash)
    under = iron * (0.76 + 0.24 * step(worn, 0.614, 0.66))[..., None]
    save("plate", mix(coat, under, bare))


MAKES = {"wood": wood, "plate": plate}
for name in sys.argv[sys.argv.index("--") + 1:]:
    MAKES[name]()
