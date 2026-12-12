"""Builds the fuel tanks as items in Blender (headless) and writes their meshes: each type at each size.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_tanks.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials, the game's textures tiled over the parts, ambient occlusion in the vertex colours). Writes
madbeep_tank_<type>_<size>.mesh for every type of KINDS and size of SIZES (the light size's model scaled by the size's scale, its origin
the middle of its underside) and madbeep_tanks.material (the materials MadBeepTank<name>). --preview renders each beside a standing figure
(path with -<type>_<size>) and all of them in a row (path), as build_engines does; --icons draws their icons (icons.py:
madbeep-tank-<type>-<size>.png at the size's footprint).

The types (x across, y up, z along; units of 10 cm, the light size's: 30, 40 and 45 l):
    stock       a plain welded drum lying along x on two cradle feet: rolled ribs, the filler cap on top, the outlet's stub low at one end.
    enlarged    a longer drum held down on a base frame by two straps with their bolts, the cap and a float gauge on top.
    longrange   a saddle tank: two drums side by side bridged by a bent plate over them, a crossover hose under, a cap on each.

Each size's scale is about the cube root of its capacity's (1, 3.3, 17 times): 1, 1.5 and 2.55.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit as ek  # noqa: E402
from blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, tint_for_render, write_tiled_materials  # noqa: E402
from build_engines import render_preview  # noqa: E402
from build_upgrades import settle  # noqa: E402

SIZES = {"light": 1.0, "medium": 1.5, "heavy": 2.55}


def cap(P, name, at, r=0.32):
    P.cyl(f"{name}_neck", at, r * 0.75, 0.4, "ek_steel", segments=10, bevel=0.03)
    P.cyl(f"{name}_cap", (at[0], at[1] + 0.25, at[2]), r, 0.18, "ek_chrome", segments=10, bevel=0.04)
    P.box(f"{name}_grip", (at[0] - r * 0.85, at[1] + 0.3, at[2] - 0.05), (at[0] + r * 0.85, at[1] + 0.42, at[2] + 0.05), "ek_chrome", 0.02)


def stock(P):
    r, half, cy = 1.55, 2.0, 1.75
    P.cyl("drum", (0, cy, 0), r, 2 * half, "ek_red", axis="x", segments=18, bevel=0.12)
    for i, x in enumerate((-half + 0.25, -0.65, 0.65, half - 0.25)):
        ek.ring(P, f"rib{i}", (x, cy, 0), r - 0.1, r + 0.07, 0.14, "x", "ek_dark", 18)
    P.box("rust", (-1.1, cy + 0.6, r * 0.62), (-0.2, cy + 1.2, r * 0.78), "ek_rust", 0.02)
    cap(P, "fill", (0.9, cy + r - 0.05, 0.0))
    P.cyl("outlet", (-half - 0.12, cy - 0.9, 0.0), 0.16, 0.4, "ek_steel", axis="x", segments=8, bevel=0.02)
    P.cyl("outlet_tap", (-half - 0.4, cy - 0.9, 0.0), 0.22, 0.2, "ek_dark", axis="x", segments=6, bevel=0.0)
    for i, x in enumerate((-1.3, 1.3)):
        P.hull(f"foot{i}", [(x + dx, y, z) for dx in (-0.2, 0.2) for y, z in ((0.0, -1.3), (0.0, 1.3), (cy - 0.6, -1.0), (cy - 0.6, 1.0))],
               "ek_dark", 0.03)


def enlarged(P):
    r, half, cy = 1.5, 2.75, 1.85
    P.box("frame", (-half + 0.1, 0.0, -1.35), (half - 0.1, 0.22, 1.35), "ek_dark", 0.04)
    for i, x in enumerate((-half + 0.6, half - 0.6)):
        P.hull(f"cradle{i}", [(x + dx, y, z) for dx in (-0.25, 0.25) for y, z in ((0.15, -1.2), (0.15, 1.2), (cy - 0.55, -1.0), (cy - 0.55, 1.0))],
               "ek_steel", 0.03)
    P.cyl("drum", (0, cy, 0), r, 2 * half, "ek_green", axis="x", segments=18, bevel=0.15)
    P.cyl("end_l", (-half - 0.04, cy, 0), r * 0.7, 0.1, "ek_dark", axis="x", segments=14, bevel=0.02)
    P.cyl("end_r", (half + 0.04, cy, 0), r * 0.7, 0.1, "ek_dark", axis="x", segments=14, bevel=0.02)
    for i, x in enumerate((-1.2, 1.2)):
        # The strap over the drum down to the frame either side, its bolts through the frame.
        pts = [(x, cy + (r + 0.06) * math.sin(a), (r + 0.06) * math.cos(a)) for a in [math.pi * k / 10 for k in range(11)]]
        P.tube(f"strap{i}", [(x, 0.22, r + 0.06)] + pts + [(x, 0.22, -r - 0.06)], 0.08, "ek_hose", sides=4)
        ek.bolts(P, f"strap_bolt{i}", [(x, 0.28, z) for z in (-r - 0.06, r + 0.06)], "y", 0.1, 0.14)
    P.box("rust", (0.3, cy + 0.5, r * 0.65), (1.0, cy + 1.0, r * 0.82), "ek_rust", 0.02)
    cap(P, "fill", (-1.95, cy + r - 0.05, 0.0))
    P.cyl("gauge", (0.0, cy + r + 0.02, 0.0), 0.3, 0.2, "ek_alloy", segments=12, bevel=0.03)
    P.cyl("gauge_glass", (0.0, cy + r + 0.13, 0.0), 0.22, 0.06, "ek_water", segments=12, bevel=0.0)
    P.tube("outlet", [(half - 0.3, cy - r + 0.2, 0.4), (half + 0.1, cy - r + 0.1, 0.7), (half + 0.3, 0.6, 0.9)], 0.09, "ek_hose", sides=6)


def longrange(P):
    r, half, cy, gap = 1.15, 2.75, 1.35, 1.45
    for i, z in enumerate((-gap, gap)):
        P.cyl(f"drum{i}", (0, cy, z), r, 2 * half, "ek_red" if i == 0 else "ek_green", axis="x", segments=16, bevel=0.12)
        for j, x in enumerate((-half + 0.3, half - 0.3)):
            ek.ring(P, f"rib{i}_{j}", (x, cy, z), r - 0.1, r + 0.06, 0.14, "x", "ek_dark", 16)
        cap(P, f"fill{i}", (-1.6, cy + r - 0.05, z), 0.28)
        P.hull(f"skid{i}", [(x, y, z + dz) for x in (-half + 0.1, half - 0.1) for y in (0.0, cy - 0.85) for dz in (-0.35, 0.35)], "ek_dark", 0.03)
    # The saddle: a bent plate over both drums.
    steps = 9
    top = [(gap * math.cos(math.pi * k / steps), cy + r + 0.05 + 0.25 * math.sin(math.pi * k / steps)) for k in range(steps + 1)]
    for k in range(steps):
        (z0, y0), (z1, y1) = top[k], top[k + 1]
        P.hull(f"saddle{k}", [(x, y + dy, z) for x in (-1.0, 0.6) for (z, y) in ((z0, y0), (z1, y1)) for dy in (0.0, 0.1)], "ek_steel", 0.0)
    ek.bolts(P, "saddle_bolt", [(x, cy + r + 0.15, z) for x in (-0.8, 0.4) for z in (-gap, gap)], "y", 0.08, 0.12)
    P.tube("crossover", [(half - 0.5, cy - r + 0.3, -gap + 0.5), (half - 0.5, 0.25, -gap + 0.9), (half - 0.5, 0.25, gap - 0.9),
                         (half - 0.5, cy - r + 0.3, gap - 0.5)], 0.12, "ek_hose", sides=6)
    P.cyl("tap", (half - 0.5, 0.25, 0.0), 0.2, 0.4, "ek_alloy", axis="z", segments=8, bevel=0.02)


KINDS = {"stock": stock, "enlarged": enlarged, "longrange": longrange}


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    used, items = [], []
    for size, scale in SIZES.items():
        for kind, build in KINDS.items():
            name = f"{kind}_{size}"
            parts = []
            build(ek.Place(parts.append, m, tag=name))
            ob = join(name, parts)
            settle(ob, scale)
            bake_vertex_ao(ob)
            used.extend(export_tiled(ob, "MadBeepTank", os.path.join(OUT_DIR, f"madbeep_tank_{name}.mesh")))
            items.append((name, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_tanks.material"), "MadBeepTank", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
