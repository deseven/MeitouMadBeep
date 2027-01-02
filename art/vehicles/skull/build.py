"""Builds the Skull in Blender (headless): a round-headed helicopter whose smith bent sheets out of wrecks over a light frame of hoops. The sheets
lie on each other like tiles, from the front back and from the top down, so that wind and rain run off them; every opening has a flat iron bent
round it: two sockets under a heavy brow, a small one between them, two at the temples, the ways in at the sides. A lamp stands behind the bars of
its mouth, the engine is shut into the narrow neck between two drums its exhausts leave through, and the tail is three rods held apart by iron
spacers. It stands on four slim sprung legs; plates under the open sides are its steps.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/skull/build.py -- <textures dir> <out dir>
        [--picture <png>] [--icons <dir>] [--only <name>,...]

Writes madbeep_skull_<name>.mesh: the body, the tail rotor, the rotor in both its lengths, and what is fitted (fits.py): the door guns'
stands, the cargo net and the armour, each stage with what closes the openings beside it, left and right; and madbeep_skull_skull.material
(materials MadBeepSkullSkull...). The measures are in form.py, how the smith works in sheet.py, the rotors in rotor.py. --only builds just
the meshes named.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, the origin at the middle of the physics
box, 24 by 18 by 60). Blender gets (-x, z, y).
"""
import math
import os
import random
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (ARGS, OUT_DIR, PICTURE, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, steering_wheel,  # noqa: E402
                             tiled_material, vary, write_tiled_materials)
from common.formkit import bolts, pipe, revolve, sweep  # noqa: E402
from vehicles.skull import fits as skull_fits  # noqa: E402
from vehicles.skull import iron  # noqa: E402
from vehicles.skull import rotor  # noqa: E402
from vehicles.skull import skin  # noqa: E402
from vehicles.skull.form import BENCH, COPILOT, FLOOR, GROUND_Y, LONGEST, PILOT, ROTOR_HUB, ROTOR_RADIUS, TAIL_HUB, TAIL_RADIUS, WALL, outside  # noqa: E402
from vehicles.skull.sheet import TONES, grain, lean, rod, spot  # noqa: E402


# --- the mast ---------------------------------------------------------------------------------------------------------------------------------

def mast(m, add):
    """On the cone: a bolted ring, the mast, the still half of the plate that tilts the blades on three struts."""
    hx, hy, hz = ROTOR_HUB
    add(revolve("mast_ring", (hx, 15.6, hz), (0, 1, 0), [(0, 3.9), (0.1, 4.35), (0.75, 4.35), (0.85, 3.2), (1.0, 2.5), (1.7, 2.1), (1.75, 1.35), (2.8, 1.35)], m["iron"], 16))
    add(bolts("mast_bolts", [((hx + 3.8 * math.sin(math.tau * k / 9), 16.3, hz + 3.8 * math.cos(math.tau * k / 9)), (0, 1, 0)) for k in range(9)], m["rivet"], 0.34, 0.45))
    y = hy + rotor.SWASH_Y - 0.42
    add(revolve("swash_still", (hx, y, hz), (0, 1, 0), [(-0.45, 2.7), (-0.4, 3.75), (0.05, 3.75), (0.1, 2.9)], m["iron"], 16))
    for k in range(3):
        a = math.radians(75 + 120 * k)
        add(rod(f"tilt{k}", (hx + 6.4 * math.sin(a), 13.6, hz + 6.4 * math.cos(a)), (hx + 3.35 * math.sin(a), y - 0.2, hz + 3.35 * math.cos(a)), 0.4, m["steel"], 7))


# --- the cabin -----------------------------------------------------------------------------------------------------------------------------------

def seat(m, add, name, at, tall):
    """A bucket of thick plate on a block, hide on it: its top 4.5 over the feet, its middle 1.5 ahead of them."""
    x, y, z = at
    top, mid = y + 4.5, z + 1.5
    add(box(f"cushion_{name}", (x - 2.2, top - 0.9, mid - 2.4), (x + 2.2, top, mid + 2.3), m["hide"], 0.35))
    add(box(f"seat_pan_{name}", (x - 2.7, top - 1.6, mid - 3.0), (x + 2.7, top - 0.8, mid + 2.5), m["steel"], 0.15))
    add(box(f"seat_block_{name}", (x - 1.6, y - 0.1, mid - 2.2), (x + 1.6, top - 1.5, mid + 1.4), m["iron"], 0.15))
    add(hull(f"seat_back_{name}", [(xx, yy, zz) for xx in (x - 2.1, x + 2.1) for yy, zz in ((top - 0.2, mid - 2.75), (top + tall - 0.6, mid - 3.85), (top - 0.2, mid - 1.75), (top + tall - 0.6, mid - 2.9))],
             m["hide"], 0.2))
    add(hull(f"seat_shell_{name}", [(x + s * w, yy, zz) for s in (-1, 1) for w, yy, zz in ((2.9, top - 1.4, mid - 3.4), (2.6, top + 0.62 * tall, mid - 4.3), (1.5, top + tall, mid - 4.75), (2.9, top - 1.4, mid - 2.8),
                                                                                             (2.6, top + 0.62 * tall, mid - 3.65), (1.5, top + tall, mid - 4.1))], m["iron"], 0.15))
    for t in (0.22, 0.58):
        z = mid - 3.4 - 1.45 * t
        add(box(f"seat_strap_{name}{t}", (x - 2.85, top - 0.3 + tall * t, z - 0.22), (x + 2.85, top + 0.6 + tall * t, z + 0.9), m["hide"], 0.1))


def inside(m, add):
    """Boards for a floor, the pilot's bucket, wheel and pedals in the middle of the head, a cabinet with the rotor's levers on their right, the
    co-pilot's bucket on their left, a plank to sit on across the back wall."""
    rng = random.Random(8)
    for z0, z1, n in ((WALL + 0.1, -4.95, 3), (-4.95, 9.35, 6), (9.35, 26.6, 7)):    # between the ways in the boards lie on the sills
        edges = [z0 + (z1 - z0) * (k + (rng.uniform(-0.12, 0.12) if 0 < k < n else 0)) / n for k in range(n + 1)]
        for z, end in zip(edges, edges[1:]):
            half = 10.55 if n == 6 else min(outside(z, FLOOR - 0.5), outside(end, FLOOR - 0.5)) + 0.05
            ob = box(f"plank{z:.1f}", (-half, FLOOR - 0.55, z), (half, FLOOR - rng.uniform(0, 0.05), end - 0.14), m["timber"], 0.0)
            vary(grain(ob, (1, 0, 0)), rng, (0.72, 1.0))
            add(ob)
    # What shows between them and past their ends.
    add(hull("under", [(e * (outside(z, FLOOR - 0.62) + 0.2), y, z) for z in np.linspace(WALL + 0.2, 26.4, 12) for e in (-1, 1) for y in (FLOOR - 0.75, FLOOR - 0.6)], m["soot"], 0.0))
    add(box("under_sills", (-10.4, FLOOR - 0.8, -4.7), (10.4, FLOOR - 0.65, 9.1), m["soot"], 0.0))
    px, py, pz = PILOT
    seat(m, add, "pilot", PILOT, 9.0)
    steering_wheel(add, PILOT, 1.95, 0.3, m["steel"], m["iron"], 26.0, 0.42, 4, m["steel"], 45, m["iron"])
    add(box("dash", (-3.4, -7.4, 25.6), (3.4, -0.9, 28.6), m["relief"], 0.3))
    add(box("dash_brow", (-3.8, -1.2, 25.2), (3.8, -0.3, 28.4), m["iron"], 0.2))
    for i, (gx, gy) in enumerate(((-2.2, -2.3), (2.2, -2.3), (-2.3, -4.4), (2.3, -4.4))):
        add(cylinder(f"dial{i}", (gx, gy, 25.5), 0.8, 0.5, m["steel"], axis="z", segments=8, bevel=0.0))
    for s in (-1, 1):
        add(hull(f"pedal{s}", [(px + s * 1.35 + e * 0.8, y, zz + o) for e in (-1, 1) for y, zz in ((FLOOR + 0.3, pz + 8.5), (FLOOR + 2.3, pz + 9.0)) for o in (0, 0.35)], m["steel"], 0.0))
    # A lever at the pilot's left hand, the cabinet on the right with more of them.
    add(pipe("lever", [(2.75, FLOOR, 19.4), (2.75, -1.8, 22.0)], 0.26, m["steel"], sides=6))
    add(cylinder("lever_knob", (2.75, -1.6, 22.1), 0.55, 1.2, m["iron"], axis="y", segments=8, bevel=0.0))
    add(box("works", (-9.2, FLOOR - 0.1, 11.2), (-5.4, -3.6, 20.2), m["relief"], 0.35))
    add(box("works_top", (-8.4, -3.8, 12.0), (-5.0, -2.6, 18.4), m["iron"], 0.25))
    for i, zz in enumerate((13.2, 14.9, 16.6)):
        add(pipe(f"switch{i}", [(-6.4, -2.7, zz), (-5.9 - 0.4 * i, 0.2, zz + 0.8 - 0.5 * i)], 0.2, m["steel"], sides=5))
    add(pipe("conduit", [(-7.4, -4.8, 19.6), (-7.2, -4.4, 23.2), (-2.9, -4.8, 26.8)], 0.5, m["iron"], sides=6, steps=2))
    seat(m, add, "copilot", COPILOT, 8.0)
    # The bench.
    top = FLOOR + 4.5
    add(grain(box("bench", (-9.8, top - 1.7, -11.6), (9.8, top - 0.75, -5.7), m["timber"], 0.12), (1, 0, 0)))
    for x in (-8.0, 0.0, 8.0):
        add(box(f"bench_leg{x}", (x - 0.7, FLOOR - 0.1, -10.8), (x + 0.7, top - 1.6, -7.0), m["iron"], 0.1))
    for k, (x, _, _) in enumerate(BENCH):
        pad = box(f"cushion_bench{k}", (x - 2.9, top - 0.85, -11.4), (x + 2.9, top, -6.0), m["hide"], 0.35)
        vary(pad, rng, (0.75, 1.0))
        add(pad)
    add(box("seat_bench_back", (-10.2, top + 0.8, -12.4), (10.2, top + 8.2, -10.3), m["hide"], 0.35))
    for x in (-5.2, 5.2):
        add(box(f"seat_bench_strap{x}", (x - 0.4, top - 0.2, -11.75), (x + 0.4, top + 8.45, -10.12), m["iron"], 0.0))
    # A hide rolled up under each door's lintel, let down against sand and rain.
    for s in (-1, 1):
        way = [(-4.1, 5.7), (-2.4, 6.75), (0.4, 7.0), (3.0, 7.1), (5.8, 7.05), (8.0, 6.1)]      # over a door gunner's head
        add(pipe(f"roll{s}", [(s * (11.35 + 0.1 * (k % 2)), y, z) for k, (z, y) in enumerate(way)], 0.72, m["hide"], bend=1.2, sides=7, steps=1))
        for z, y in ((-1.9, 6.85), (2.2, 7.08), (6.4, 6.9)):
            add(sweep(f"roll_tie{s}{z}", [(s * 11.4 + 0.86 * math.cos(math.tau * k / 8), y + 0.86 * math.sin(math.tau * k / 8), z) for k in range(8)], [(-0.12, -0.28), (0.12, -0.28), (0.12, 0.28), (-0.12, 0.28)],
                      m["rope"], closed=True, up=(0, 0, 1)))


# --- all of it ----------------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    for make in (skin.body, mast, iron.tail, iron.legs, iron.steps, inside):
        n = len(parts)
        make(m, add)
        for ob in parts[n:]:
            lean(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        print(f"  {make.__name__}: {sum(len(p.vertices) - 2 for ob in parts[n:] for p in ob.evaluated_get(dg).to_mesh().polygons)} triangles")
    check(parts)
    return parts


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def samples(ob):
    """Game points over ob's surface (before it is joined): its vertices and points along its edges."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.array([ob.matrix_world @ k.co for k in me.vertices], np.float32).reshape(-1, 3)
    e = np.array([k.vertices[:] for k in me.edges], int).reshape(-1, 2)
    ev.to_mesh_clear()
    n = min(24, int(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).max(initial=0) / 0.4) + 1)
    v = np.concatenate([v] + [v[e[:, 0]] + (v[e[:, 1]] - v[e[:, 0]]) * (k / n) for k in range(1, n)])
    return np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1)


# What a rider touches: the rest stays out of their space.
SEAT_PARTS = ("cushion", "seat", "steer", "column", "spoke", "pedal")


def check(parts):
    """Names what stands where it must not: in a seated rider's space (its trunk and head over the cushion, its legs ahead), in the rotors'
    way (the long blades' too), under the ground."""
    bad = {}
    for ob in parts:
        q = samples(ob)
        x, y, z = q.T
        if not ob.name.startswith(SEAT_PARTS):
            for i, (sx, sy, sz) in enumerate((PILOT, COPILOT, *BENCH)):
                body = (np.abs(x - sx) < 1.95) & (y > sy + 4.65) & (y < sy + 14.4) & (z > sz - 0.35) & (z < sz + 4.0)
                legs_ = (np.abs(x - sx) < 1.95) & (y > sy + 0.6) & (y < sy + 6.6) & (z > sz + 4.0) & (z < sz + 8.4)
                bad[ob.name, f"seat {i}"] = body | legs_
        r = np.hypot(x - ROTOR_HUB[0], z - ROTOR_HUB[2])
        bad[ob.name, "the rotor's way"] = (r < LONGEST + 1) & (y > ROTOR_HUB[1] - (1.5 if r.min() < 6 else 2.0))
        r = np.hypot(y - TAIL_HUB[1], z - TAIL_HUB[2])
        bad[ob.name, "the tail rotor's way"] = (np.abs(x - TAIL_HUB[0]) < 1.25) & (r > 2.6) & (r < TAIL_RADIUS + 0.25)
        bad[ob.name, "the ground"] = y < GROUND_Y - 0.05
        for key in [k for k in bad if k[0] == ob.name and isinstance(bad[k], np.ndarray)]:
            hit = q[bad.pop(key)]
            if len(hit):
                c = hit.mean(0)
                print(f"  CHECK {key[0]} in {key[1]}: {len(hit)} points about ({c[0]:.1f}, {c[1]:.1f}, {c[2]:.1f})")


def settle(ob):
    """Faces the smoothing turned against their own normals (folds a thinned out mesh keeps) shaded flat: the exporter refuses them."""
    me = ob.data
    for _ in range(4):
        normals = me.corner_normals
        bad = [f for f in me.polygons if f.use_smooth and min(f.normal.dot(normals[i].vector) for i in f.loop_indices) < 0.15]
        if not bad:
            return
        for f in bad:
            f.use_smooth = False
        me.update()


def shade_of(ob):
    """{a game point (spot): how much of the sky it sees, 0 to 1} of a mesh whose occlusion is baked (none in zcheck.py: nothing)."""
    me, light = ob.data, {}
    if "ao" not in me.color_attributes:
        return light
    ao = me.color_attributes["ao"].data
    for loop in me.loops:
        light.setdefault(loop.vertex_index, []).append(ao[loop.index].color[0])
    return {spot((-v.co.x, v.co.z, v.co.y)): sum(light[v.index]) / len(light[v.index]) for v in me.vertices if v.index in light}


def dirt(light, deep=0.38):
    """The dust from the ground up over all of it, and what lies deep darker than the bake alone has it, down to deep (the game's shade is
    bright: the sockets have to stay holes); on the sheets their own rust and dirt (sheet.TONES)."""
    def fn(p, name):
        at = spot(p)
        if name == "Glass":     # clean, and as bright at its rim as in its middle
            return 1 / (0.6 + 0.4 * light.get(at, 1.0))
        base = 0.72 + 0.28 * max(0.0, min(1.0, (p[1] + 15) / 9))
        base *= deep + (1 - deep) * min(1.0, 1.3 * light.get(at, 1.0))
        return tuple(base * t for t in TONES.get(at, (1.0, 1.0, 1.0)))
    return fn


def materials():
    t = tiled_material
    return {
        "skin": t("Skin", "BoneLoop_DIF_WHITE_HI.dds", 20, "Scratch_C_45_n.dds", tint=(0.362, 0.386, 0.405)),
        "brow": t("Brow", "BoneLoop_DIF_WHITE_HI.dds", 18, "Scratch_C_45_n.dds", tint=(0.308, 0.326, 0.342)),
        "blue": t("Blue", "Scratch_C_45.dds", 24, "Scratch_C_45_n.dds", tint=(0.235, 0.25, 0.265)),
        "taupe": t("Taupe", "Scratch_C_13.dds", 24, "Scratch_C_13_n.dds", tint=(0.27, 0.235, 0.215)),
        "ochre": t("Ochre", "Scratch_C_13.dds", 20, "Scratch_C_13_n.dds", tint=(0.25, 0.202, 0.165)),
        "blade": t("Blade", "BoneLoop_DIF_WHITE_HI.dds", 16, "Scratch_C_45_n.dds", tint=(0.33, 0.325, 0.32)),
        "tread": t("Tread", "Scratch_C_45.dds", 13, "Scratch_C_45_n.dds", tint=(0.215, 0.20, 0.185)),
        "rivet": t("Rivet", "BoneLoop_DIF.dds", 9, "BoneLoop_NML.dds", tint=(0.70, 0.78, 0.84)),
        "steel": t("Steel", "BoneLoop_DIF_WHITE_HI.dds", 12, "Scratch_C_45_n.dds", tint=(0.315, 0.32, 0.33)),
        "inner": t("Inner", "BoneLoop_DIF_WHITE_HI.dds", 18, "Scratch_C_45_n.dds", tint=(0.205, 0.20, 0.195)),
        "iron": t("Iron", "BoneLoop_DIF_WHITE_HI.dds", 14, "Scratch_C_45_n.dds", tint=(0.225, 0.21, 0.195)),
        "soot": t("Soot", "BoneLoop_DIF_WHITE_HI.dds", 22, None, tint=(0.065, 0.062, 0.06)),
        "armour": t("Armour", "armour.png", 24, own=True, rough=0.95, tint=(0.40, 0.385, 0.37)),
        "slab": t("Slab", "steel.png", 24, own=True, rough=0.9, tint=(0.40, 0.375, 0.35)),
        "sheet": t("Sheet", "armour.png", 15, own=True, rough=0.95, tint=(0.43, 0.362, 0.325)),
        "hide": t("Hide", "Leatheresque_DIF.dds", 16, "Leatheresque_NML.dds", tint=(0.39, 0.345, 0.345)),
        "timber": t("Timber", "OldTimber_DIF.dds", 14, "OldTimber_NML.dds", tint=(0.41, 0.36, 0.31)),
        "relief": t("Relief", "GreeblePanel01_DIF_HI.dds", 12, "GreeblePanel01_NML_HI.dds", tint=(1.0, 0.95, 0.9)),
        "rope": t("Rope", "Tiling_Cloth_diffuse.dds", 4, "Tiling_Cloth_normal.dds", tint=(0.20, 0.19, 0.175)),
        "sack": t("Sack", "Tiling_Cloth_diffuse.dds", 11, "Tiling_Cloth_normal.dds", tint=(0.40, 0.37, 0.33)),
        "glass": t("Glass", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.27, 0.255, 0.265)),
    }


ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else []


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepSkullSkull"
    m = materials()
    used, made = [], {}

    def write(name, parts):
        file = f"madbeep_skull_{name}.mesh"
        ob = made[name] = join(name, parts, angle=58, weighted=False)
        settle(ob)
        # What stands on the body lies in its shade too; everything else is baked alone.
        for other in made.values():
            other.hide_render = other is not ob and not (other.name == "body" and name.startswith(("turret", "cargo", "armour")))
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, file), dirt(shade_of(ob), 0.8 if name == "cargo" else 0.38)))
        print(f"{file}: {triangles(ob)} triangles")

    fits = {
        "body": lambda: build_body(m), "rotor": lambda: rotor.lifting(m, ROTOR_RADIUS), "tailrotor": lambda: rotor.tail(m, TAIL_RADIUS),
        "rotor_long": lambda: rotor.lifting(m, LONGEST),
        "turret_left": lambda: skull_fits.gun(m, 1), "turret_right": lambda: skull_fits.gun(m, -1), "cargo": lambda: skull_fits.cargo(m),
    }
    for stage in ("scrap", "plates", "heavy"):
        fits[f"armour_{stage}"] = lambda stage=stage: skull_fits.armour(m, stage)
        for s, name in ((1, "left"), (-1, "right")):
            fits[f"armour_{stage}_{name}"] = lambda stage=stage, s=s: skull_fits.door(m, stage, s)
    for name, make in fits.items():
        if not ONLY or name in ONLY:
            write(name, make())
    # With --only the rest's materials stay in the file: it holds them all.
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_skull_skull.material"), prefix, used if not ONLY else list(m.values()), OUT_DIR)
    if PICTURE:
        for ob in made.values():
            ob.hide_render = False
        picture([made["body"]], PICTURE, [placed(made["rotor"], ROTOR_HUB), placed(made["tailrotor"], TAIL_HUB)])


main()
