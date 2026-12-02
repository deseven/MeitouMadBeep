"""Builds the land barge in Blender (headless), bakes its textures and writes the game meshes.

    Blender -b --factory-startup --python build_dromedary.py -- <textures dir> <out dir> [--preview <png>] [--no-bake]

A 10 by 30 m flat-bed hull on five pairs of big wheels: a plank deck, a driver's cabin at the front in the middle, rusted metal sheets of uneven
height round the deck (open at the stern for the ramp, and onto a fenced turret pocket over each wheel), a ramp stowed in the hull under the
deck that slides out of a slot in the stern (its own mesh) and a gate closing the stern while it is stowed (its own mesh, sinking into the
stern). Output: meitou_dromedary_body, meitou_dromedary_wheel, meitou_dromedary_ramp and meitou_dromedary_gate (.mesh) and
meitou_dromedary.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the hull box is 100 by
20 by 300, the deck at y 10 inside the sheets, x +-46, z +-146; the wheels (radius 13, width 10) are mounted at x +-56, y -10, z 0 +-60 +-120;
the cabin box spans x -15..15, y 10..38, z 110..146, its door at the back; each wheel's pocket spans x 46..64 (mirrored on the left) and the
axle's z +-17 at the deck's height; the ramp is hinged at (0, 9.2, -150) (under the deck's planks: stowed, nothing of it shows through them),
92 wide (the deck's width) and 138 long, lying along -z from its hinge; the gate stands on the hinge line, 11.8 high, 2 thick.
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import OUT_DIR, PREVIEW, B, bake_vertex_ao, box, vary, cylinder, export_tiled, join, preview, reset, tiled_material, tube, write_tiled_materials

HALF_X, HALF_Z, DECK = 50.0, 150.0, 10.0
FENCE_X, FENCE_Z, FENCE_H = 47.5, 147.5, 11.0
GAP = 46.0   # the ramp spans the deck: no sheets across the stern
WHEEL_RADIUS, WHEEL_WIDTH, WHEEL_X, WHEEL_Y = 13.0, 10.0, 56.0, -10.0
DRIVE_Y = -12.5   # the differentials' middles under the hull (MadBeepMod's Drivetrain height)
AXLES = (-120.0, -60.0, 0.0, 60.0, 120.0)
CABIN = ((-15.0, DECK, 110.0), (15.0, 38.0, 146.0))
POCKET_X, POCKET_HALF_Z = 64.0, 17.0   # the pockets' outer edge (game x) and half length along z round each axle
POCKET_FENCE_X = POCKET_X + 0.75
RAMP_W, RAMP_L, RAMP_Y = 92.0, 138.0, 9.2
GATE_H, GATE_T = 11.8, 2.0
# The exhaust stacks: their z (behind the cabin's back corners), and their ends (+-x), pointing up and back (0, 2.5, -1.4): MadBeepMod's
# exhaust outlets.
STACK_Z = 113.0
EXHAUST_END = (18.5, 58.5, STACK_Z - 1.4)


def build_hull(m):
    """The hull: a steel box with a raked bow plate, ribs along and across its sides, the plank deck, the drivetrain under it (a differential
    on each axle's middle at DRIVE_Y, the game drawing the axles from there to the wheels, and the driveshaft) and mudguards."""
    parts = [box("hull", (-HALF_X, -10, -HALF_Z), (HALF_X, DECK - 0.4, HALF_Z), m["paint"], 0.6)]
    parts.append(box("deck", (-HALF_X + 0.5, DECK - 0.6, -HALF_Z + 0.5), (HALF_X - 0.5, DECK, HALF_Z - 0.5), m["wood"], 0.1))

    # Ribs along both sides and the bow, and across every 30 units.
    for y in (-5.0, 3.0):
        for side in (-1, 1):
            parts.append(tube(f"rib{side}{y}", [(side * (HALF_X + 0.3), y, -HALF_Z), (side * (HALF_X + 0.3), y, HALF_Z)], 0.6, m["steel"]))
    for i in range(11):
        z = -HALF_Z + 15 + 27 * i
        for side in (-1, 1):
            parts.append(box(f"post{side}{i}", (side * HALF_X - 0.6, -9.5, z - 0.8), (side * HALF_X + 0.6, DECK - 0.5, z + 0.8), m["steel"], 0.2))
    parts.append(box("bow", (-HALF_X + 2, -9, HALF_Z), (HALF_X - 2, DECK - 1, HALF_Z + 2), m["steel"], 0.5))
    parts.append(box("stern", (-HALF_X + 2, -9, -HALF_Z - 1.5), (HALF_X - 2, DECK - 3, -HALF_Z), m["steel"], 0.5))
    # The slot the stowed ramp slides out of, under the deck's edge.
    parts.append(box("slot", (-RAMP_W / 2 - 1.5, RAMP_Y - 3.0, -HALF_Z - 0.4), (RAMP_W / 2 + 1.5, DECK - 0.2, -HALF_Z + 0.1), m["engine"], 0.1))

    parts.append(tube("driveshaft", [(0, DRIVE_Y, max(AXLES)), (0, DRIVE_Y, min(AXLES))], 0.9, m["engine"]))
    # A differential under the hull on each axle, and over each wheel a pocket at the deck's height: a steel tray with a plank floor on two
    # braces.
    for z in AXLES:
        parts.append(cylinder(f"diff{z}", (0, DRIVE_Y, z), 3.0, 4.5, m["engine"], axis="z", segments=14, bevel=0.4))
        for side in (-1, 1):
            x0, x1 = sorted((side * HALF_X, side * POCKET_X))
            parts.append(box(f"tray{side}{z}", (x0, DECK - 4, z - POCKET_HALF_Z), (x1, DECK - 0.6, z + POCKET_HALF_Z), m["steel"], 0.3))
            parts.append(box(f"floor{side}{z}", (x0, DECK - 0.6, z - POCKET_HALF_Z + 0.5), (x1, DECK, z + POCKET_HALF_Z - 0.5), m["wood"], 0.1))
            b0, b1 = sorted((side * HALF_X, side * (POCKET_X - 2)))
            for dz in (-POCKET_HALF_Z + 2, POCKET_HALF_Z - 2):
                parts.append(box(f"brace{side}{z}{dz}", (b0, DECK - 6, z + dz - 0.8), (b1, DECK - 4, z + dz + 0.8), m["steel"], 0.2))
    return parts


def sheet(name, x0, z0, x1, z1, height, lean, mat, rib_mat, rng, shift=(0.0, 0.0)):
    """One rusted sheet standing on the deck from (x0, z0) to (x1, z1), moved by shift (game x, z): its height, a slight lean outward, and
    corrugation ribs on its outer face."""
    length = math.hypot(x1 - x0, z1 - z0)
    parts = [box(name, (-length / 2, 0, -0.25), (length / 2, height, 0.25), mat, 0.1)]
    for i in range(int(length // 2.6)):
        u = -length / 2 + 1.3 + 2.6 * i
        parts.append(box(f"{name}r{i}", (u - 0.35, 0.3, 0.2), (u + 0.35, height - 0.3, 0.55), rib_mat, 0.08))
    sheet_ob = join(name, parts)
    sheet_ob.location = B(((x0 + x1) / 2 + shift[0], DECK, (z0 + z1) / 2 + shift[1]))
    # Along the edge (game yaw), leaning outward a little, a slight twist of its own.
    yaw = math.atan2(x1 - x0, z1 - z0) - math.pi / 2
    sheet_ob.rotation_euler = (lean, rng.uniform(-0.02, 0.02), -yaw)
    vary(sheet_ob, rng)
    return sheet_ob


def pick(m, rng):
    """A sheet's metal: mostly red paint (two reds), now and then yellow paint, else bare steel (weathered panels or grey corrosion)."""
    roll = rng.random()
    if roll < 0.4:
        return m["paint"]
    if roll < 0.62:
        return m["paint2"]
    if roll < 0.7:
        return m["yellow"]
    return m["steel"] if roll < 0.87 else m["steel2"]


def grime(p):
    """The dirt on the barge (a vertex colour factor, 1 clean): darker toward the foot of what stands on the deck (its lowest metre), and
    toward the bottom of the hull."""
    x, y, z = p
    if y >= DECK - 0.5:
        return 0.72 + 0.28 * min(1.0, (y - DECK) / 10)
    return 0.78 + 0.22 * max(0.0, min(1.0, (y + 10) / 20))


def run(name, a, b, outward, m, rng):
    """Sheets of 14 to 24 units along the deck edge from a to b (game x, z), overlapping a little, each its own height, with a post at every
    joint; outward is the edge's outward side (+1 or -1, which way its sheets lean). Every other sheet stands a little off the line, so two
    overlapping ends never share a plane (they flickered against each other); the ribs are the sheet's own metal (corrugation, not a bar)."""
    parts = []
    (ax, az), (bx, bz) = a, b
    total = math.hypot(bx - ax, bz - az)
    done, i = 0.0, 0
    while done < total - 1:
        length = min(rng.uniform(14, 24), total - done)
        t0, t1 = done / total, min(1.0, (done + length + 1.2) / total)
        height = rng.uniform(11, 14.5)
        lean = outward * rng.uniform(0.02, 0.08)
        mat = pick(m, rng)
        off = 0.7 if i % 2 else 0.0
        shift = (-(bz - az) / total * off, (bx - ax) / total * off)
        parts.append(sheet(f"{name}{i}", ax + (bx - ax) * t0, az + (bz - az) * t0, ax + (bx - ax) * t1, az + (bz - az) * t1, height, lean, mat,
                           mat, rng, shift))
        px, pz = ax + (bx - ax) * t0, az + (bz - az) * t0
        parts.append(box(f"{name}p{i}", (px - 0.8, DECK, pz - 0.8), (px + 0.8, DECK + height + 0.6, pz + 0.8), m["engine"], 0.2))
        done += length
        i += 1
    return parts


def build_fence(m):
    """The bulwark round the deck: rusted metal sheets of uneven height on posts, open across the stern's gap for the ramp (the whole stern)."""
    rng = random.Random(7)
    x, z = FENCE_X, FENCE_Z
    parts = []
    # Along each side between the pockets, then round each pocket's outer side and ends.
    cuts = [-z] + [c for a in sorted(AXLES) for c in (a - POCKET_HALF_Z, a + POCKET_HALF_Z)] + [z]
    for i in range(0, len(cuts), 2):
        if cuts[i + 1] - cuts[i] > 1:
            parts += run(f"left{i}", (-x, cuts[i]), (-x, cuts[i + 1]), 1, m, rng)
            parts += run(f"right{i}", (x, cuts[i + 1]), (x, cuts[i]), 1, m, rng)
    for a in AXLES:
        for side in (-1, 1):
            px = side * POCKET_FENCE_X
            parts += run(f"pout{side}{a}", (px, a - POCKET_HALF_Z), (px, a + POCKET_HALF_Z), 1, m, rng)
            parts += run(f"pfront{side}{a}", (side * x, a + POCKET_HALF_Z), (px, a + POCKET_HALF_Z), 1, m, rng)
            parts += run(f"pback{side}{a}", (side * x, a - POCKET_HALF_Z), (px, a - POCKET_HALF_Z), 1, m, rng)
    parts += run("bow", (-x, z), (x, z), 1, m, rng)
    if GAP < x - 2:
        parts += run("sternl", (-x, -z), (-GAP, -z), 1, m, rng)
        parts += run("sternr", (GAP, -z), (x, -z), 1, m, rng)
    return parts


def build_cabin(m):
    """The driver's cabin at the front in the middle: walls, dark windows all round, a door at the back, a roof, and the diesel's two exhaust
    stacks at its back corners, up from the deck past the roof (clear of its overhang) in heat shields, held to the walls, their tops turned back
    (EXHAUST_END)."""
    (x0, y0, z0), (x1, y1, z1) = CABIN
    parts = [box("cabin", (x0, y0, z0), (x1, y1, z1), m["paint"], 0.4)]
    parts.append(box("roof", (x0 - 1.5, y1, z0 - 1.5), (x1 + 1.5, y1 + 1.2, z1 + 1.5), m["steel"], 0.3))
    glass = m["glass"]
    parts.append(box("win_front", (x0 + 3, y0 + 16, z1 - 0.2), (x1 - 3, y1 - 3, z1 + 0.3), glass, 0.1))
    parts.append(box("win_back", (x0 + 3, y0 + 17, z0 - 0.3), (x0 + 11, y1 - 3, z0 + 0.2), glass, 0.1))
    parts.append(box("win_right", (x1 - 0.2, y0 + 16, z0 + 5), (x1 + 0.3, y1 - 3, z1 - 5), glass, 0.1))
    parts.append(box("win_left", (x0 - 0.3, y0 + 16, z0 + 5), (x0 + 0.2, y1 - 3, z1 - 5), glass, 0.1))
    parts.append(box("door", (x1 - 13, y0 + 1, z0 - 0.4), (x1 - 3, y0 + 22, z0 + 0.1), m["steel"], 0.2))
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        parts.append(tube(f"stack{side}", [(x, y0, STACK_Z), (x, ey - 2.5, STACK_Z), (x, ey, ez)], 1.6, m["engine"], sides=12))
        parts.append(cylinder(f"shield{side}", (x, 31, STACK_Z), 2.1, 10, m["steel"], axis="y", segments=16, bevel=0.2))
        for y in (24.0, 37.0):
            wx0, wx1 = sorted((side * x1, side * (ex - 1.2)))
            parts.append(box(f"bracket{side}{y}", (wx0, y, STACK_Z - 0.4), (wx1, y + 1.0, STACK_Z + 0.4), m["steel"], 0.1))
    # Steps up the hull's left side, between the first two pockets.
    for i in range(4):
        y = -6 + 4.5 * i
        parts.append(box(f"step{i}", (-HALF_X - 3, y, 88), (-HALF_X, y + 0.8, 96), m["steel"], 0.1))
    return parts


def build_wheel(m):
    """One wheel centred on the origin, its axle along x: a tyre with tread blocks, two rims and a hub."""
    parts = [cylinder("tyre", (0, 0, 0), WHEEL_RADIUS - 0.8, WHEEL_WIDTH, m["rubber"], axis="x", segments=36, bevel=1.2)]
    for i in range(24):
        a = 2 * math.pi * i / 24
        block = box(f"tread{i}", (-WHEEL_WIDTH / 2 + 0.3, -1.0, -1.5), (WHEEL_WIDTH / 2 - 0.3, 1.0, 1.5), m["rubber"], 0.3)
        block.location = B((0, math.cos(a) * (WHEEL_RADIUS - 1.0), math.sin(a) * (WHEEL_RADIUS - 1.0)))
        block.rotation_euler = (-a, 0, 0)
        parts.append(block)
    for side in (-1, 1):
        parts.append(cylinder(f"rim{side}", (side * (WHEEL_WIDTH / 2 - 0.3), 0, 0), 7.5, 1.0, m["steel"], axis="x", segments=24, bevel=0.3))
        parts.append(cylinder(f"hub{side}", (side * (WHEEL_WIDTH / 2 + 0.2), 0, 0), 2.6, 1.2, m["engine"], axis="x", segments=12, bevel=0.2))
    return parts


def build_ramp(m):
    """The ramp's plate, its origin on its inner end's middle, lying flat along -z, RAMP_L long (drawn at its own length): a steel plate with
    side beams, cleats across and the pivot roller at its inner end; nothing of it rises more than 0.6 over its surface, so stowed under the
    deck's planks it stays hidden."""
    parts = [box("plate", (-RAMP_W / 2, -1.5, -RAMP_L), (RAMP_W / 2, 0, 0), m["steel"], 0.3)]
    for side in (-1, 1):
        parts.append(box(f"beam{side}", (side * RAMP_W / 2 - 1.2, -2.5, -RAMP_L), (side * RAMP_W / 2 + 1.2, 0.6, 0), m["paint"], 0.3))
    for i in range(int((RAMP_L - 6) // 8) + 1):
        z = -6 - 8 * i
        parts.append(box(f"cleat{i}", (-RAMP_W / 2 + 1.5, 0, z - 0.5), (RAMP_W / 2 - 1.5, 0.6, z + 0.5), m["steel"], 0.1))
    parts.append(cylinder("roller", (0, -1.0, -0.6), 1.0, RAMP_W - 3, m["engine"], axis="x", segments=12))
    return parts


def build_gate(m):
    """The stern gate, its origin at its bottom's middle, standing up: a steel frame round rusted sheets with ribs, as the bulwark's."""
    half = RAMP_W / 2
    parts = [box("gate_sheet", (-half + 0.6, 0.6, -0.35), (half - 0.6, GATE_H - 0.6, 0.35), m["paint2"], 0.1)]
    parts.append(box("gate_top", (-half, GATE_H - 0.9, -GATE_T / 2), (half, GATE_H, GATE_T / 2), m["steel"], 0.15))
    parts.append(box("gate_bottom", (-half, 0, -GATE_T / 2), (half, 0.9, GATE_T / 2), m["steel"], 0.15))
    for i in range(9):
        x = -half + 1.0 + i * (RAMP_W - 2.0) / 8
        parts.append(box(f"gate_post{i}", (x - 0.6, 0, -GATE_T / 2), (x + 0.6, GATE_H, GATE_T / 2), m["steel"], 0.15))
    for i in range(30):
        x = -half + 2.5 + i * (RAMP_W - 5.0) / 29
        parts.append(box(f"gate_rib{i}", (x - 0.3, 1.0, -0.6), (x + 0.3, GATE_H - 1.0, -0.35), m["paint2"], 0.05))
    return parts


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    # The game's building textures (with normal maps), tiled at a plausible size: red-painted sheet for the paint, weathered panels for the
    # steel and the dark parts, light plates tinted to worn boards for the deck; the tyres and the glass are the mod's own.
    m = {
        "paint": tiled_material("Paint", "horange1-cropped.dds", 20, "horange1-cropped_n.dds", rough=0.7, tint=(0.8, 0.7, 0.66)),
        "steel": tiled_material("Steel", "basicGate.dds", 20, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "wood": tiled_material("Deck", "ConcretePlates0097_23_M.dds", 40, "ConcretePlates0097_23_M_n.dds", rough=0.7, tint=(0.62, 0.56, 0.48)),
        "engine": tiled_material("Dark", "basicGate.dds", 15, "basicGate_n.dds", rough=0.5, metal=0.5, tint=(0.6, 0.6, 0.6)),
        "paint2": tiled_material("Paint2", "redpaintrust.dds", 20, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.42, 0.34)),
        "yellow": tiled_material("Yellow", "Severe_C_25.dds", 20, "Severe_C_25_n.dds", rough=0.7, tint=(0.8, 0.75, 0.68)),
        "steel2": tiled_material("Steel2", "Corrosion_C_12.dds", 20, "Corrosion_C_12_n.dds", rough=0.6, metal=0.5, tint=(0.7, 0.7, 0.7)),
        "rubber": tiled_material("Rubber", "rubber.png", 8, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False),
    }
    body = join("body", build_hull(m) + build_fence(m) + build_cabin(m))
    wheel = join("wheel", build_wheel(m))
    ramp = join("ramp", build_ramp(m))
    gate = join("gate", build_gate(m))
    used = []
    for ob, name in ((body, "meitou_dromedary_body"), (wheel, "meitou_dromedary_wheel"), (ramp, "meitou_dromedary_ramp"),
                     (gate, "meitou_dromedary_gate")):
        bake_vertex_ao(ob)
        used += export_tiled(ob, "MeitouDromedary", os.path.join(OUT_DIR, name + ".mesh"), grime if ob is not wheel else None)
    write_tiled_materials(os.path.join(OUT_DIR, "meitou_dromedary.material"), "MeitouDromedary", used, OUT_DIR)

    if PREVIEW:
        for z in AXLES:
            for x in (-WHEEL_X, WHEEL_X):
                w = wheel.copy()
                bpy.context.collection.objects.link(w)
                w.location = B((x, WHEEL_Y - 2, z))
        wheel.location = B((0, -200, 0))
        # Lowered at 15 degrees, the gate sunk.
        ramp.location = B((0, RAMP_Y, -HALF_Z))
        ramp.rotation_euler = (-0.26, 0, 0)
        gate.location = B((0, RAMP_Y - 16, -HALF_Z - GATE_T / 2))
        preview([body], PREVIEW, scale=8)


main()
