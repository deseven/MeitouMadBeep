"""Builds the Pangolin in Blender (headless) and writes its game meshes: an assault carrier beaten and hewn by hand on four big wheels. A frame of forged
rails, dropped between the axles; over it one hunched back of hewn boards under iron bows, from a low snout over the engine to a hump over three riders,
plated with scales; behind them a low platform of thick boards between two forged haunches over the hind wheels, and on each side a grown knee of timber
that brings the hump's back down into the platform's rim.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_pangolin.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_pangolin_body.mesh, the suspensions' madbeep_pangolin_axles.mesh, _axles_offroad.mesh and _axles_long.mesh, the armour's
madbeep_pangolin_armour_scrap.mesh, _armour_plates.mesh and _armour_heavy.mesh (pangolin_hide.py), what the bed takes, madbeep_pangolin_cabin.mesh and
_guns.mesh (pangolin_beds.py), and madbeep_pangolin.material.

The game's vehicle space: units of 10 cm; x across, -x the driver's side, y up, z forward, the origin in the middle of the physics box (24 by 10 by 62),
the ground at rest at GROUND. Vehicles/Pangolin.cs has the same positions.
"""
import math
import os
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
import pangolin_running as run  # noqa: E402
from blendkit import OUT_DIR, PICTURE, bake_vertex_ao, export_tiled, join, picture, reset, steering_wheel, tiled_material, write_tiled_materials  # noqa: E402
from pangolin_beds import build_cabin, build_guns  # noqa: E402
from pangolin_hide import build_heavy, build_plates, build_scrap  # noqa: E402
from pangolin_scales import Smith, Wall, worn_coat  # noqa: E402
from pangolin_shape import (  # noqa: E402
    BED_BACK, BED_FRONT, BED_SIDE, BED_TOP, BENCH, CHIMNEY, EYE, FEET, FLOOR, GROUND, HAUNCH_R, HAUNCH_X, HAUNCH_Y, LANTERN, RIM_X, RIM_Z, SEAT_Z, SEATS, SNOUT_ROWS,
    flank_at, knee_at, lay, rear_wall, rim_at, shield, sided, yard)

V = Vector

# The bonnet's plates of another metal: by row, which one in it.
ODD = {0: (1, "rust"), 1: (3, "bronze"), 3: (0, "rust")}


def materials():
    """Beaten iron in three shades, two plates of other metal, timber of two ages, hide, horn; no paint but the shield's."""
    iron = lambda name, tile, tint: tiled_material(name, "armour.png", tile, own=True, rough=0.8, metal=0.3, tint=tint)      # noqa: E731
    timber = lambda name, tint: tiled_material(name, "OldTimber_DIF.dds", 24, "OldTimber_NML.dds", rough=0.9, tint=tint)       # noqa: E731
    hide = lambda name, tile, tint: tiled_material(name, "Leatheresque_DIF.dds", tile, "Leatheresque_NML.dds", rough=0.95, tint=tint)     # noqa: E731
    return {
        "iron": iron("Iron", 24, (0.40, 0.355, 0.31)),
        "steel": iron("Steel", 28, (0.52, 0.475, 0.43)),
        "dusk": iron("Dusk", 19, (0.33, 0.27, 0.22)),
        "black": iron("Black", 15, (0.27, 0.24, 0.215)),
        "edge": iron("Rim", 15, (0.24, 0.195, 0.16)),
        "worn": tiled_material("Worn", "relic.png", 9, own=True, rough=0.95, metal=0.4, tint=(0.40, 0.375, 0.34)),
        "rust": iron("Rust", 17, (0.345, 0.25, 0.185)),
        "bronze": iron("Bronze", 26, (0.46, 0.365, 0.245)),
        "timber": timber("Timber", (0.60, 0.54, 0.47)),
        "deck": timber("Deck", (0.80, 0.735, 0.645)),
        "hide": hide("Hide", 13, (0.50, 0.455, 0.425)),
        "pelt": hide("Pelt", 10, (0.46, 0.38, 0.34)),
        "strap": hide("Strap", 7, (0.33, 0.27, 0.24)),
        "horn": tiled_material("Horn", "Scratch_C_82.dds", 12, None, rough=0.8, tint=(0.56, 0.515, 0.44)),
        "bone": tiled_material("Bone", "Scratch_C_82.dds", 9, None, rough=0.8, tint=(0.54, 0.49, 0.42)),
        "rope": tiled_material("Cord", "rope.png", 3, own=True, rough=0.9, tint=(0.46, 0.44, 0.41)),
        "pipe": tiled_material("Pipe", "BoneLoop_DIF.dds", 13, "BoneLoop_NML.dds", rough=0.9, tint=(0.86, 0.86, 0.88)),
        "pit": tiled_material("Pit", "wall02.dds", 9, None, rough=1.0, tint=(0.5, 0.5, 0.5)),
        "lamp": tiled_material("Lamp", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.80, 0.71, 0.54)),
        "paint": tiled_material("Paint", "Scratch_C_82.dds", 9, None, rough=0.9, tint=(0.56, 0.53, 0.475)),
    }


# --- the shells ---------------------------------------------------------------------------------------------------------------------------

def snout(y, m):
    """The bonnet: tapering boards over iron bows from the look-out to the snout, wide enough to roof the front wheels, and scales over the engine."""
    shell = y.snout
    end = shell.long
    y.boards("snout_board", shell, 0.0, end - 0.3, (-1, -0.83, -0.66, -0.5, 0.0, 0.5, 0.66, 0.83, 1), m["timber"])
    for side in (-1, 1):
        for q in (1.4, 7.4, 13.0, end - 1.0):
            far = shell.reach(q)
            y.bow(f"snout_bow{side}{q}", shell, q, side * 0.40 * far, side * (far + 0.35), 1.2, 0.6, m["black"], rivets=2.6)
        y.log(f"snout_eave{side}", [tuple(shell.at(q, side * (shell.reach(q) + 0.1), -0.55)) for q in (-0.4, 4.0, 8.0, 12.0, 15.5, end + 0.3)], 1.3, 1.5, m["timber"], step=9)
        # What closes the engine's bay beside the wheels, clear of them at full lock.
        bay = Wall(lambda q, s, side=side: (side * (5.75 + 0.44 * s), -1.7 + s, 14.85 + q), (side, 0, 0))
        for k, (low, high, far) in enumerate(((0.0, 2.7, 15.6), (2.7, 5.4, 12.8), (5.4, 6.8, 10.0), (6.8, 8.2, 7.4))):     # as the roof falls
            y.boards(f"bay{side}{k}", bay, 0.0, far, (low, high), m["timber"], thick=0.5, fan=False, ragged=0.1, shade=(0.55, 0.7))
    mats = ("iron", "iron", "steel", "dusk")
    for i, (q, long, cover, rise, spans, own) in enumerate(SNOUT_ROWS):
        row = sided(spans[:own])
        if i == 0:
            row.append((-1.7, 1.7, "steel"))
        if i in ODD:
            row[ODD[i][0]] = (*row[ODD[i][0]], ODD[i][1])
        lay(y, m, f"snout{i}_", shell, row, q, long, cover, mats, rise=rise)
    for i, (q, long, w, rise, mat) in enumerate(((9.5, 6.6, 4.0, 0.10, "iron"), (4.7, 7.0, 4.5, 0.13, "steel"), (-0.6, 7.4, 5.0, 0.16, "iron"))):
        y.scale(f"snout_ridge{i}", shell, q, 0.0, w, long, m[mat], 2.2, lift=1.45, rise=rise, keel=0.65, dome=0.2, tip=0.34, blunt=1.7, rivets=((-0.6, 0.55, 0.4), (0.6, 0.55, 0.4)))
    # The look-out's sill, over the last row's upper edges.
    r = shell.reach(0) - 0.4
    y.bow("sill", shell, 0.1, -r, r, 1.9, 0.75, m["black"], lift=1.45, rivets=3.4)
    y.bow("sill_low", shell, -0.35, -r, r, 1.1, 1.5, m["black"], lift=0.0)


def hump(y, m):
    """The hump over the riders: the same boards and bows, standing on four posts, one great slab over its crown and three scales for a brow."""
    shell = y.hump
    end = shell.long
    y.boards("hump_board", shell, 0.0, end, (-1, -0.85, -0.7, -0.55, -0.4, 0.0, 0.4, 0.55, 0.7, 0.85, 1), m["timber"])
    for q in (6.2, 12.2, end - 0.7):
        for side in (-1, 1):
            y.bow(f"hump_bow{q}{side}", shell, q, side * 0.37 * shell.reach(q), side * (shell.reach(q) + 0.4), 1.25, 0.62, m["black"], rivets=2.7)
    lay(y, m, "brow", shell, [(-2.5, 2.5, "steel"), (2.5, 7.3, "iron"), (-7.3, -2.5, "dusk")], 11.0, 7.6, 1.9, ("iron",), rise=0.02, hem=0.2)
    edge = [(-0.88, 0.2), (-0.9, 0.52), (-0.86, 0.84), (-0.3, 0.9), (0.32, 0.91), (0.86, 0.83), (0.9, 0.5), (0.88, 0.18)]
    y.scale("slab", shell, 0.7, 0.0, 15.2, 12.0, m["iron"], 1.0, rise=0.075, thick=0.72, dome=0.3, tip=0.07, blunt=5.0, beat=0.24, edge=0.3, hem=0.75, rivets=[(u, v, 0.5) for u, v in edge])
    y.bow("crown_band", shell, 0.55, -shell.reach(0) - 0.3, shell.reach(0) + 0.3, 2.3, 0.8, m["black"], lift=1.35, rivets=3.2, size=0.46)
    y.bow("crown_low", shell, 0.3, -shell.reach(0) - 0.2, shell.reach(0) + 0.2, 1.4, 1.4, m["black"])
    for side in (-1, 1):
        y.log(f"hump_eave{side}", [tuple(shell.at(q, side * (shell.reach(q) + 0.05), -0.5)) for q in (-0.5, 4.5, 9.0, 13.0, end + 0.2)], 1.3, 1.4, m["timber"], step=9)
        top = shell.at(end - 0.8, side * (shell.reach(end - 0.8) - 0.3), -0.9)
        y.log(f"post_front{side}", [(side * 12.2, -3.0, 14.0), tuple(top)], 1.5, 1.5, m["timber"], up=(0, 0, 1), step=20)
        y.log(f"post_back{side}", [(side * 12.2, -3.0, 0.3), (side * 12.3, 10.2, 0.2)], 1.6, 1.6, m["timber"], up=(0, 0, 1), step=20)
        # Braces that round off the opening beside the riders.
        for tag, z, far, h in (("fore", 13.6, 10.6, 6.6), ("aft", 1.1, 4.3, 7.0)):
            foot, q = (side * 12.35, h, z), far + 0.3
            y.log(f"brace_{tag}{side}", [foot, tuple(shell.at(q, side * (shell.reach(q) - 0.3), -0.75))], 1.0, 1.2, m["timber"], up=(1, 0, 0), step=20)
        top = shell.at(end - 0.9, side * 3.5, -0.8)
        y.beam(f"post_slit{side}", [(side * 3.5, 8.6, 14.1), tuple(top)], (0.8, 0.8, 0.2), m["black"], 0.1, up=(0, 0, 1))


def back(y, m):
    """The hump's fall to the bed: the same boards and an iron band at their end, a low wall of upright boards under them, the engine's chimney through them."""
    shell = y.rump
    end = shell.long
    y.boards("rump_board", shell, 0.0, end, (-1, -0.85, -0.7, -0.55, -0.4, 0.0, 0.4, 0.55, 0.7, 0.85, 1), m["timber"], ragged=0.15)
    r = shell.reach(end) + 0.35
    y.bow("rump_band", shell, end - 0.9, -r, r, 1.5, 0.66, m["black"], rivets=2.9)
    for side in (-1, 1):
        y.log(f"rump_eave{side}", [tuple(shell.at(q, side * (shell.reach(q) + 0.05), -0.5)) for q in (-0.2, end * 0.5, end + 0.1)], 1.3, 1.4, m["timber"], step=9)
        y.log(f"post_rump{side}", [(side * 11.8, -0.6, -4.05), (side * 11.8, 7.3, -4.05)], 1.5, 1.5, m["timber"], up=(0, 0, 1), step=20)
    wall = rear_wall(y)
    cuts = (-12.2, -9.3, -6.3, -3.2, 0.0, 3.1, 6.2, 9.4, 12.2)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        x = max(abs(a), abs(b)) - 0.3
        high = shell.at(end, min(x / 12.4, 0.97) * shell.reach(end)).y - 0.5
        y.boards(f"back{k}_", wall, 10.4 - high, 8.9, (a, b), m["timber"], fan=False, ragged=0.1, dq=5)
    y.bow("back_bar", wall, 5.0, -12.0, 12.0, 1.3, 0.5, m["black"], step=6, rivets=3.0)
    x, top, z = CHIMNEY
    d = V((0, 1, -0.12)).normalized()
    foot = V((x, 9.0, z + 0.12 * (top - 9.0)))
    long = (top - 9.0) / d.y
    y.turned("chimney", tuple(foot), tuple(d), [(0, 1.45), (long * 0.33, 1.45), (long * 0.34, 2.1), (long * 0.42, 2.1), (long * 0.43, 1.35), (long * 0.7, 1.3), (long * 0.71, 1.62), (long * 0.78, 1.62), (long * 0.79, 1.2),
                                                                 (long - 1.7, 1.15), (long - 1.5, 1.5), (long, 1.6), (long + 0.02, 1.2), (long - 0.9, 1.05)], m["pipe"], 14)
    y.turned("chimney_hole", tuple(foot + d * (long - 0.8)), tuple(d), [(0, 1.02), (0.1, 1.0)], m["pit"], 10)
    held = foot + d * (long * 0.745)
    for side in (-1, 1):
        y.beam(f"chimney_stay{side}", [tuple(held + V((side * 1.5, 0, 0.3))), tuple(y.hump.at(0.6, side * 4.6, 1.9))], (0.4, 0.7), m["black"], 0.07)


# --- the riders -------------------------------------------------------------------------------------------------------------------------------

def cab(y, m):
    """The riders' sides: a half door of three boards under two hinge irons between the hump's posts, a rolled hide on it for the elbow, a stirrup."""
    for side in (-1, 1):
        y.log(f"sill_log{side}", [(side * 12.3, -3.7, -0.7), (side * 12.3, -3.7, 14.9)], 1.7, 1.9, m["timber"], step=8)
        door = Wall(lambda q, s, side=side: (side * 12.75, -2.6 + s, 13.1 - q), (side, 0, 0))
        y.boards(f"door{side}", door, 0.0, 12.0, (0.0, 2.35, 4.7, 7.1), m["timber"], fan=False, ragged=0.15, dq=6)
        for q in (2.2, 9.7):
            y.bow(f"door_iron{side}{q}", door, q, 0.3, 6.9, 1.2, 0.45, m["black"], step=7, rivets=2.3)
        y.pipe(f"door_ring{side}", [tuple(door.at(q, s, h)) for q, s, h in ((6.2, 5.2, 0.0), (6.2, 5.2, 0.6), (6.7, 4.0, 0.6), (5.7, 4.0, 0.6), (6.1, 5.2, 0.6))], 0.16, m["black"], sides=5)
        # Behind the riders' shoulders.
        y.boards(f"cheek{side}", door, 9.7, 12.2, (7.1, 9.9, 12.9), m["timber"], fan=False, ragged=0.0, dq=6)
        y.horn(f"sill_roll{side}", [(side * 12.6, 5.1, 3.6), (side * 12.7, 5.15, 7.0), (side * 12.65, 5.1, 10.0), (side * 12.6, 5.1, 13.0)], [0.8, 0.95, 0.9, 0.8], m["hide"], sides=9, steps=2, hollow=True)
        for z in (5.0, 8.4, 11.6):
            y.turned(f"sill_cord{side}{z}", (side * 12.65, 5.12, z - 0.25), (0, 0, 1), [(0, 0.85), (0.12, 1.1), (0.4, 1.1), (0.52, 0.85)], m["rope"], 9)
        y.pipe(f"step{side}", [(side * 12.9, -3.9, 4.6), (side * 13.4, -6.6, 4.6), (side * 13.4, -6.6, 9.4), (side * 12.9, -3.9, 9.4)], 0.36, m["black"], sides=6)


def crew(y, m):
    """Where the riders sit: a boarded floor, a wall ahead of their feet under the look-out, a bench of hewn logs under hides, the wheel, two levers."""
    for i in range(8):
        x = -10.4 + 2.97 * i
        y.log(f"floor{i}", [(x, FLOOR - 0.42, 0.4), (x, FLOOR - 0.42, 14.2)], 2.85, 0.84, m["timber"], rough=0.0, cut=0.1, step=20)
    wall = Wall(lambda q, s: (s, -2.6 + q, 14.5), (0, 0, -1))
    y.boards("fire", wall, 0.0, 10.7, (-12.0, -7.9, -3.5, 0.0, 3.5, 7.9, 12.0), m["timber"], fan=False, dq=12, ragged=0.0, thick=0.6)
    y.log("bench_front", [(-11.6, BENCH - 1.1, 8.4), (11.6, BENCH - 1.1, 8.4)], 1.5, 1.5, m["timber"], step=12)
    y.log("bench_mid", [(-11.6, BENCH - 1.0, 6.6), (11.6, BENCH - 1.0, 6.6)], 1.9, 1.4, m["timber"], step=12)
    y.log("bench_back", [(-11.6, BENCH - 1.0, 4.8), (11.6, BENCH - 1.0, 4.8)], 1.6, 1.4, m["timber"], step=12)
    for x in (-10.4, -3.2, 3.2, 10.4):
        y.log(f"bench_leg{x}", [(x, FLOOR, 6.6), (x, BENCH - 1.5, 6.6)], 1.6, 3.6, m["timber"], up=(0, 0, 1), step=9)
    for i, (x, mat) in enumerate(zip(SEATS, (m["hide"], m["pelt"], m["hide"]))):
        w = 3.0
        zs = [9.7, 9.15, 7.8, 6.2, 4.9, 4.3, 4.15, 4.1, 3.8, 3.25, 2.65, 2.5]        # over the front log and the bar behind their backs
        hs = [BENCH + h for h in (-2.0, -0.2, -0.02, -0.02, 0.05, 1.4, 3.4, 5.0, 5.6, 5.72, 5.45, 4.0)]
        rows = []
        for j, (z, h) in enumerate(zip(zs, hs)):
            ragged = 0.35 if j in (0, len(zs) - 1) else 0.0
            rows.append([(x + w * (k / 2) * y.rng.uniform(0.94, 1.08), h + y.rng.uniform(-ragged, ragged), z + 0.12 * math.sin(k * 2 + j)) for k in range(-2, 3)])
        y.put(fk.grid(f"seat_hide{i}", rows, mat, 0.35, outward=(x, BENCH - 4, 0.0)), shade=(0.85, 1.0))
    y.log("back_bar", [(-11.8, BENCH + 5.0, 3.3), (11.8, BENCH + 5.0, 3.3)], 0.9, 0.9, m["timber"], step=12)
    y.log("back_low", [(-11.8, BENCH + 1.6, 3.3), (11.8, BENCH + 1.6, 3.3)], 0.8, 0.9, m["timber"], step=12)
    for x in (-11.1, 11.1):
        y.log(f"back_post{x}", [(x, FLOOR, 2.4), (x, BENCH + 6.6, 2.4)], 1.2, 1.1, m["timber"], up=(0, 0, 1), step=12)
    dx = SEATS[0]
    steering_wheel(y.add, (dx, FLOOR, SEAT_Z), 1.9, 0.25, m["strap"], m["black"], 14.2, column_radius=0.36, spoke_mat=m["black"], boss_mat=m["black"])
    for i, x in enumerate((-3.6, -2.7)):
        y.pipe(f"lever{i}", [(x, FLOOR, 12.2), (x, FLOOR + 5.4, 11.0 - i * 0.7)], 0.2, m["black"], sides=6)
        y.turned(f"lever_knob{i}", (x, FLOOR + 5.2, 11.05 - i * 0.7), (0, 1, 0), [(0, 0.3), (0.2, 0.48), (0.8, 0.46), (1.1, 0.2)], m["bone"], 8)


# --- the bed ----------------------------------------------------------------------------------------------------------------------------------

def arc(side, r, x):
    """The game point at an angle (degrees: 0 ahead, 90 up) round a hind wheel's haunch."""
    def at(a):
        t = math.radians(a)
        return (side * x, HAUNCH_Y + r * math.sin(t), run.REAR_Z + r * math.cos(t))
    return at


def bed(y, m):
    """The platform: boards as thick as an arm along it on the frame's cross-beams, a forged haunch over each hind wheel; along each side a hewn log for a
    rim, lying on the haunch and on low walls of upright boards ahead of it and behind."""
    inner = HAUNCH_X[0] - 0.15
    edges = [-inner + 2 * inner * k / 6 for k in range(7)]
    for k, (a, b) in enumerate(zip(edges, edges[1:])):
        h = BED_TOP - y.rng.uniform(0.0, 0.1)
        y.log(f"board{k}", [((a + b) / 2, h - 0.55, BED_FRONT + 0.3), ((a + b) / 2, h - 0.55, BED_BACK - y.rng.uniform(-0.2, 0.3))], b - a - 0.18, 1.1, m["deck"], rough=0.03, cut=0.12, step=9.5, shade=(0.78, 1.0))
    for side in (-1, 1):
        for tag, z0, z1 in (("fore", BED_FRONT + 0.3, -11.3), ("aft", -24.7, BED_BACK)):
            for k, (a, b) in enumerate(((inner, 10.4), (10.4, BED_SIDE))):
                x = side * (a + b) / 2
                y.log(f"{tag}{side}{k}", [(x, BED_TOP - 0.55, z0), (x, BED_TOP - 0.55, z1)], b - a - 0.18, 1.1, m["deck"], rough=0.03, cut=0.12, step=9, shade=(0.78, 1.0))
        rim(y, m, side)
        knee(y, m, side)
        haunch(y, m, side)
    for z, far in ((-13.4, inner - 0.2), (-19.0, inner - 0.2), (-28.6, 10.6)):
        y.band(f"bed_strap{z}", [(-far, BED_TOP, z), (0, BED_TOP + 0.02, z), (far, BED_TOP, z)], [(0, 1, 0)] * 3, 1.1, 0.2, m["black"], 0.06)
        y.spots += [((x, BED_TOP + 0.18, z), (0, 1, 0), 0.36) for x in ((a + b) / 2 for a, b in zip(edges, edges[1:]))]
    for x, z in ((-9.4, -8.0), (9.4, -8.0), (-9.4, -26.6), (9.4, -26.6)):
        ring(y, m, f"ring{x}{z}", (x, BED_TOP, z), 1.05)
    for x, z in FEET:
        # A forged foot let into the boards.
        y.turned(f"foot{x}", (x, BED_TOP - 0.05, z), (0, 1, 0), [(0, 2.75), (0.12, 2.75), (0.2, 2.6), (0.21, 1.45), (0.33, 1.3), (0.33, 0.95), (0.08, 0.85), (0.08, 0.02)], m["dusk"], 18)
        y.spots += [((x + 2.1 * math.cos(math.tau * (k + 0.5) / 6), BED_TOP + 0.13, z + 2.1 * math.sin(math.tau * (k + 0.5) / 6)), (0, 1, 0), 0.3) for k in range(6)]


def rim(y, m, side):
    """One side's rim: the log, the boards that carry it, the irons that bind it to them and to the bed."""
    zs = [RIM_Z[0] + (RIM_Z[1] - RIM_Z[0]) * k / 9 for k in range(10)]
    y.log(f"rim{side}", [(side * RIM_X, rim_at(z), z) for z in zs], 2.2, 2.3, m["timber"], rough=0.06, cut=0.22, step=5)
    wall = Wall(lambda q, s, side=side: (side * 12.88, -0.85 + q, s), (side, 0, 0))
    for tag, cuts in (("fore", (-11.7, -9.5, -7.2, -5.1, -2.9, -0.45)), ("aft", (-31.6, -29.6, -27.4, -24.9))):
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            z = (a + b) / 2
            top = knee_at(z)[0].y - 0.5 if -8.4 < z < RIM_Z[0] else flank_at(z)
            y.boards(f"wall_{tag}{side}{k}", wall, 0.0, top + 0.85, (a, b), m["timber"], thick=0.85, fan=False, ragged=0.08, dq=9)
    for k, (a, b) in enumerate(((-12.8, -11.7), (-14.1, -12.8), (-15.7, -14.1), (-21.9, -20.3), (-23.2, -21.9), (-24.9, -23.2))):     # cut to the haunch
        foot = HAUNCH_Y + math.sqrt(max(0.0, (HAUNCH_R + (0.9 if a > run.REAR_Z else 0.4)) ** 2 - ((a + b) / 2 - run.REAR_Z) ** 2))
        y.boards(f"wall_over{side}{k}", wall, foot + 0.75, rim_at((a + b) / 2) + 0.2, (a, b), m["timber"], thick=0.85, fan=False, ragged=0.03, dq=9)
    for z in (-6.0, -11.0, -25.9, -30.7):
        h = rim_at(z) + 1.18
        if -12 < z < -9:                # over the knee's end too
            p, t, _ = knee_at(z)
            h = p.y + t / 2 + 0.2
        y.beam(f"rim_iron{side}{z}", [(side * 10.75, BED_TOP, z), (side * 10.75, h, z), (side * 13.25, h, z), (side * 13.25, -1.1, z)], (0.34, 1.25), m["black"], 0.08, up=(0, 0, 1))
        y.spots += [((side * 13.42, k, z), (side, 0, 0), 0.4) for k in (h - 1.2, 3.4, 0.3)]


def knee(y, m, side):
    """A grown knee of timber from the hump's hind bow down into the rim: strapped to the bow, held to the boards and the rim by irons, the gap
    between it and the rim boarded."""
    zs = [-0.7, -1.6, -2.4, -3.2, -4.1, -5.0, -6.0, -7.0, -8.1, -9.2, -10.3, -11.5, -12.9, -14.4]
    path = [knee_at(z, side) for z in zs]
    y.log(f"knee{side}", [tuple(p) for p, _, _ in path], 1.55, 2.4, m["timber"], rough=0.04, cut=0.2, step=9, worn=0.3, high=[t / 2.4 for _, t, _ in path], shade=(0.9, 1.0))
    top = [(tuple(p + up * (t / 2)), tuple(up)) for p, t, up in (knee_at(z, side) for z in (-0.9, -1.8, -2.8, -3.9, -5.0))]
    y.band(f"knee_strap{side}", [p for p, _ in top], [u for _, u in top], 1.15, 0.36, m["black"], 0.08)
    y.spots += [(tuple(p + up * (t / 2 + 0.36)), tuple(up), 0.4) for p, t, up in (knee_at(z, side) for z in (-1.6, -3.1, -4.6))]
    for z, low in ((-6.4, -1.9), (-9.4, -2.2)):
        p, t, up = knee_at(z, side)
        a, b = p + up * (t / 2 + 0.17), p + up * low
        y.beam(f"knee_iron{side}{z}", [tuple(b - V((side * 0.95, 0, 0))), tuple(a - V((side * 0.95, 0, 0))), tuple(a + V((side * 0.95, 0, 0))), tuple(b + V((side * 0.95, 0, 0)))], (0.34, 1.2), m["black"], 0.08, up=tuple(up.cross(V((1, 0, 0)))))
        y.spots.append((tuple(p + V((side * 1.12, 0, 0))), (side, 0, 0), 0.4))


def ring(y, m, name, at, r):
    """A lashing ring lying on the bed in its staple."""
    x, h, z = at
    pts = [(x + r * math.cos(math.tau * k / 10), h + 0.28 + 0.12 * math.sin(math.tau * k / 10), z + r * math.sin(math.tau * k / 10)) for k in range(11)]
    y.pipe(name, pts, 0.2, m["steel"], bend=0.3, sides=5, steps=1)
    y.beam(f"{name}_staple", [(x + r - 0.45, h, z - 0.4), (x + r - 0.45, h + 0.62, z - 0.4), (x + r - 0.45, h + 0.62, z + 0.4), (x + r - 0.45, h, z + 0.4)], (0.4, 0.3), m["black"], 0.05, up=(1, 0, 0))


def haunch(y, m, side):
    """The guard over a hind wheel, two bent plates lapped at the top inside a rolled rim, closed toward the bed."""
    x0, x1 = sorted(side * x for x in HAUNCH_X)
    z = run.REAR_Z
    y.arch(f"haunch_aft{side}", x0, x1, z, HAUNCH_Y, HAUNCH_R, 80, 167, 0.5, m["dusk"], steps=9, across=4, dents=[(120, side * 11.6, 2.6, 0.35)])
    y.arch(f"haunch_fore{side}", x0, x1, z, HAUNCH_Y, HAUNCH_R + 0.52, 13, 97, 0.5, m["iron"], steps=9, across=4, dents=[(48, side * 10.4, 2.4, 0.4)])
    for a, r, far in ((90.5, HAUNCH_R + 1.04, 11.0), (30, HAUNCH_R + 1.04, HAUNCH_X[1] - 0.1), (150, HAUNCH_R + 0.52, HAUNCH_X[1] - 0.1)):
        p, q = arc(side, r, HAUNCH_X[0] + 0.1)(a), arc(side, r, far)(a)
        t = math.radians(a)
        y.band(f"haunch_strap{side}{a}", [p, q], [(0, math.sin(t), math.cos(t))] * 2, 1.5, 0.36, m["black"], 0.08)
        y.spots += [(tuple(V(p).lerp(V(q), k) + V((0, math.sin(t), math.cos(t))) * 0.34), (0, math.sin(t), math.cos(t)), 0.4) for k in (0.15, 0.5, 0.85)]
    y.pipe(f"haunch_rim{side}", [arc(side, HAUNCH_R + (0.75 if a < 92 else 0.25), HAUNCH_X[1])(a) for a in (13, 30, 50, 70, 90, 96, 110, 130, 150, 167)], 0.42, m["black"], bend=1.0, sides=7, steps=2)
    face = [arc(side, HAUNCH_R + 0.3, 0)(a) for a in range(34, 147, 14)]
    ys = [(p[2], p[1]) for p in face]
    y.slab(f"haunch_side{side}", (side * (HAUNCH_X[0] + 0.05), 0, 0), (0, 0, side), (0, 1, 0), [(side * zz, h) for zz, h in ys], 0.45, m["dusk"], 0.08)


def tanks(y, m):
    """The fuel: a riveted drum on each side under the bed, in two irons hung from its beams, a filler ahead."""
    for side in (-1, 1):
        x, h = side * 10.5, -2.95
        y.turned(f"tank{side}", (x, h, -9.9), (0, 0, 1), [(0, 1.5), (0.02, 1.95), (0.35, 2.12), (3.9, 2.3), (7.45, 2.12), (7.8, 1.95), (7.82, 1.5)], m["dusk"], 16)
        for z in (-9.3, -6.3, -3.0):
            y.turned(f"tank_hoop{side}{z}", (x, h, z), (0, 0, 1), [(0, 2.1), (0.05, 2.42), (0.65, 2.42), (0.7, 2.1)], m["black"], 16)
        y.beam(f"tank_iron{side}", [(x - 1.9, -0.4, -5.0), (x - 2.55, h, -5.0), (x - 1.8, h - 1.95, -5.0), (x, h - 2.65, -5.0), (x + 1.8, h - 1.95, -5.0), (x + 2.55, h, -5.0), (x + 1.9, -0.4, -5.0)], (0.35, 1.2), m["black"], 0.07, up=(0, 0, 1))
        y.turned(f"tank_cap{side}", (x + side * 1.4, h + 1.4, -3.5), (side * 0.7, 0.7, 0), [(0, 0.62), (0.75, 0.62), (0.8, 0.85), (1.2, 0.85), (1.3, 0.6)], m["steel"], 9)


def tail(y, m):
    """The hind end: a hewn beam under two irons, a step to climb by on each side, the pin and the chain for what it drags."""
    z = BED_BACK - 1.25
    y.log("tail_beam", [(-13.3, 0.85, z), (13.2, 0.8, z)], 2.1, 2.5, m["timber"], step=5)
    for x in (-run.RAIL_X, run.RAIL_X):
        y.beam(f"tail_iron{x}", [(x, -1.7, z + 1.1), (x, -1.7, z - 1.25), (x, 2.25, z - 1.25), (x, 2.25, z + 2.2)], (0.4, 1.4), m["black"], 0.08, up=(1, 0, 0))
        y.spots += [((x, h, z - 1.42), (0, 0, -1), 0.42) for h in (-0.6, 1.3)]
    for x in (-9.2, 9.2):
        y.pipe(f"tail_step{x}", [(x - 1.9, 0.2, z - 1.0), (x - 1.9, -5.2, z - 1.5), (x + 1.9, -5.2, z - 1.5), (x + 1.9, 0.2, z - 1.0)], 0.36, m["black"], sides=6)
        y.beam(f"tail_rung{x}", [(x - 1.9, -2.3, z - 1.25), (x + 1.9, -2.3, z - 1.25)], (0.9, 0.35), m["black"], 0.06)
    y.pipe("pintle", [(-0.9, 0.4, z - 0.9), (-0.9, 0.2, z - 2.4), (0.9, 0.2, z - 2.4), (0.9, 0.4, z - 0.9)], 0.4, m["black"], sides=7)
    chain(y, "tow_chain", (run.RAIL_X, 0.5, z - 1.7), (-run.RAIL_X, 0.5, z - 1.7), 3.2, m["dusk"])


def chain(y, name, a, b, sag, mat, long=1.9, r=0.21):
    """A forged chain hung from a to b, sagging by sag in its middle, every other link turned on edge."""
    a, b = V(a), V(b)
    at = lambda t: a.lerp(b, t) - V((0, 4 * sag * t * (1 - t), 0))      # noqa: E731
    fine = [at(i / 200) for i in range(201)]
    way = [0.0]
    for p, q in zip(fine, fine[1:]):
        way.append(way[-1] + (q - p).length)
    n = max(2, round(way[-1] / (long - 3.0 * r)))
    for i in range(n):
        k = min(range(201), key=lambda j: abs(way[j] - way[-1] * (i + 0.5) / n))
        d = (fine[min(k + 1, 200)] - fine[max(k - 1, 0)]).normalized()
        side = d.cross(V((0, 0.2, 1) if abs(d.y) > 0.8 else (0, 1, 0.1))).normalized()
        flat = side if i % 2 else d.cross(side)
        flat = (flat + d.cross(flat) * y.rng.uniform(-0.25, 0.25)).normalized()
        up = d.cross(flat)
        half, wide, rows = long / 2 - r, long * 0.31, []
        for j in range(9):
            t = math.tau * j / 8
            c, si = math.cos(t), math.sin(t)
            mid = fine[k] + d * (math.copysign(abs(c) ** 0.7, c) * half) + flat * (si * wide)
            out = (d * c + flat * si).normalized()
            rows.append([tuple(mid + (out * math.cos(math.tau * e / 4) + up * math.sin(math.tau * e / 4)) * r) for e in range(4)])
        y.put(fk.grid(f"{name}{i}", rows, mat, closed=True), shade=(0.8, 1.0))


# --- what it carries --------------------------------------------------------------------------------------------------------------------------

def trophies(y, m):
    """The shield on its left flank, held off the rim by two irons."""
    claws = [((-0.74, 0.30), (-0.50, -0.10), (-0.10, -0.78), 0.075), ((-0.42, 0.76), (0.10, 0.20), (0.36, -0.76), 0.095), ((0.16, 0.80), (0.56, 0.34), (0.78, -0.22), 0.075)]
    shield(y, m, "shield", (14.95, 3.2, -6.5), (1.0, 0.10, 0.0), 4.2, m["deck"], slashes=claws)
    for z in (-8.1, -4.9):
        y.beam(f"shield_iron{z}", [(12.8, 4.6, z), (14.8, 4.4, z)], (0.6, 0.9), m["black"], 0.08)


def prow(y, m):
    """The front: a hewn ram under iron bands on the frame's ends, a low tusk in a collar at each end of it, bars before the engine's cooler over it."""
    y.log("ram", [(-12.6, -2.6, 31.7), (-5.0, -2.7, 32.4), (5.0, -2.7, 32.5), (12.7, -2.5, 31.8)], 3.3, 3.5, m["timber"], rough=0.12, cut=0.2, step=4)
    for x, z in ((-11.4, 31.8), (-run.RAIL_X, 32.4), (run.RAIL_X, 32.5), (11.5, 31.9)):
        y.beam(f"ram_band{x}", [(x, -0.82, z - 1.8), (x, -0.82, z + 1.85), (x, -4.6, z + 1.85), (x, -4.6, z - 1.8), (x, -0.82, z - 1.8)], (0.36, 1.4), m["black"], 0.08, up=(1, 0, 0))
        y.spots += [((x, h, z + 2.0), (0, 0, 1), 0.44) for h in (-1.7, -3.7)]
    for side in (-1, 1):
        path = [(side * 8.6, -2.8, 33.0), (side * 9.9, -3.1, 35.0), (side * 11.6, -2.3, 36.5), (side * 12.9, -0.2, 37.0), (side * 13.2, 2.2, 36.6), (side * 12.8, 4.4, 35.6)]
        horn(y, m, f"tusk{side}", path, [1.6, 1.58, 1.36, 1.02, 0.60, 0.07])
        d = (V(path[1]) - V(path[0])).normalized()
        y.turned(f"collar{side}", tuple(V(path[0]) - d * 0.6), tuple(d), [(0, 1.8), (0.3, 2.3), (1.5, 2.25), (1.9, 2.0)], m["dusk"], 11)
    y.block("cooler", (-7.6, -0.9, 28.9), (7.6, 2.2, 29.5), m["pit"], 0)
    y.log("shelf", [(-9.6, -1.32, 29.9), (9.6, -1.32, 29.9)], 2.7, 0.8, m["timber"], rough=0.04, cut=0.14, step=7, shade=(0.6, 0.75))
    for i in range(7):
        x = -6.6 + 2.2 * i
        y.beam(f"grille{i}", [(x, -1.2, 30.3), (x, 1.9, 30.1)], (0.62, 0.5), m["black"], 0.08, up=(0, 0, 1))


def horn(y, m, name, path, radii, sides=12):
    """A beast's tusk, ringed toward its root."""
    pts, rad = [], []
    n = (len(path) - 1) * 3
    for i in range(n + 1):
        t = i / 3
        k = min(int(t), len(path) - 2)
        p0, p1, p2, p3 = (V(path[min(max(k + d, 0), len(path) - 1)]) for d in (-1, 0, 1, 2))
        f = t - k
        pts.append(tuple(0.5 * (2 * p1 + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3)))
        r = radii[k] + (radii[k + 1] - radii[k]) * f
        rad.append(r * (1 + 0.08 * (1 if i % 2 else -1) * max(0.0, 1 - i / (0.72 * n))))
    y.horn(name, pts, rad, m["horn"], sides=sides, steps=2)


def lamps(y, m):
    """One big lamp in the left end of the look-out, a lantern on a crook at the ram's right end."""
    x, h, z = EYE
    y.turned("eye", (x, h, z - 2.2), (0, 0, 1), [(0, 0.5), (0.3, 1.15), (1.8, 1.45), (2.2, 1.5), (2.45, 1.4)], m["dusk"], 13)
    y.turned("eye_glass", (x, h, z), (0, 0, 1), [(0, 1.2), (0.3, 1.1), (0.42, 0.5)], m["lamp"], 13)
    y.beam("eye_arm", [(x - 0.2, 6.6, z - 2.6), (x, h - 1.0, z - 1.3)], (0.8, 0.8), m["black"], 0.08, up=(0, 0, 1))
    x, h, z = LANTERN
    y.turned("lantern", (x, h - 1.1, z), (0, 1, 0), [(0, 0.85), (0.25, 0.95), (0.3, 0.72), (1.8, 0.72), (1.85, 1.0), (2.3, 0.6), (2.6, 0.25)], m["dusk"], 9)
    y.turned("lantern_glass", (x, h - 0.8, z), (0, 1, 0), [(0, 0.8), (1.5, 0.8)], m["lamp"], 9)
    for i in range(5):
        a = math.tau * (i + 0.25) / 5
        c, si = math.cos(a), math.sin(a)
        y.beam(f"lantern_bar{i}", [(x + 0.86 * c, h - 0.95, z + 0.86 * si), (x + 0.92 * c, h - 0.05, z + 0.92 * si), (x + 0.8 * c, h + 0.95, z + 0.8 * si)], (0.2, 0.26), m["black"], 0.04, up=(c, 0, si))
    y.pipe("crook", [(-11.9, -1.0, 31.4), (-11.9, 4.6, 31.6), (-13.2, 5.6, 32.4), (x, 4.4, z), (x, h + 1.4, z)], 0.3, m["black"], bend=1.4, sides=6)


def build_body(m):
    y, parts = yard(m, 5)
    run.under_frame(y, m)
    for part in (bed, tail, tanks, snout, hump, back, cab, crew, prow, trophies, lamps):
        part(y, m)
    y.drive("rivets", m["iron"])
    return parts


# ----------------------------------------------------------------------------------------------------------------------------------------------

def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepPangolin"
    m = materials()
    dirt = fk.grime(GROUND, 5.0, dark=0.62, patch=0.16, size=8.0, seed=3.0)
    rusty = fk.stain(dirt, patches=0.16, size=6.5, colour=(0.92, 0.74, 0.60), only={"Iron", "Steel", "Dusk"}, seed=2.0)

    def coat(p, name):
        """The dirt on a point of that material; the tusks dark at the root and pale toward the point."""
        if name != "Horn":
            return rusty(p, name)
        t = min(1.0, max(0.0, (p[2] - 33.0) / 7.0 + (p[1] + 3.6) / 9.0))
        k = (0.34 + 0.58 * t ** 0.9) * (1 + 0.1 * noise.noise(V((p[0] * 1.3, p[1] * 0.6, p[2] * 1.3))))
        return k, k * (0.80 + 0.17 * t), k * (0.62 + 0.32 * t)

    used = []

    def write(name, parts):
        ob = join(name, parts)
        bake_vertex_ao(ob, 32)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_pangolin_{name}.mesh"), worn_coat(ob, coat)))
        return ob

    body, stock = write("body", build_body(m)), None
    for name, lift in (("axles", 0.0), ("axles_offroad", 1.2), ("axles_long", 2.4)):
        parts = []
        run.build_axles(Smith(parts.append, 11, m["edge"], m["worn"]), m, lift)
        axles = write(name, parts)
        axles.hide_render = True
        stock = stock or axles
    # The body shades each of them, and none shades another.
    for name, build in (("armour_scrap", build_scrap), ("armour_plates", build_plates), ("armour_heavy", build_heavy), ("cabin", build_cabin), ("guns", build_guns)):
        write(name, build(m)).hide_render = True
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_pangolin.material"), prefix, used, OUT_DIR)
    if PICTURE:
        stock.hide_render = False
        picture([body, stock], PICTURE, wheels(m))


def wheels(m):
    """Plain wheels where the stock ones stand, for the picture alone."""
    parts = []
    y = Smith(parts.append, 1, m["edge"], m["worn"])
    for side in (-1, 1):
        for z in (run.FRONT_Z, run.REAR_Z):
            y.turned(f"wheel{side}{z}", (side * 8.5, -3.7, z), (side, 0, 0), [(0, 0.1), (0, 5.2), (0.4, 5.66), (3.8, 5.66), (4.2, 5.2), (4.2, 0.1)], m["pit"], 28)
    return parts


main()
