"""Builds the land barge in Blender (headless) and writes the game meshes.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_dromedary.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>] [--fast]

A 10 by 30 m scrap-built desert crawler on five pairs of earthmover wheels: a steel hull with a raked bow and chamfered bilges, plated in
courses of mismatched sheets, a ram beam with two lamps and a radiator grille at the bow, tanks, lockers, drums and a ladder hung along its
sides between the wheels, a gusseted tray with a mud flap over each wheel (the turret pockets); a plank deck inside a bulwark of rusted
sheets of uneven height (open at the stern for the ramp); a wheelhouse of bare window frames at the front in the middle (the driver's chair,
wheel and console inside, a visor, searchlights, horns, a mast with a flag, a roof rack, a ladder, an awning over its door at the back) with
the diesel's casings and stacks at its back corners; a ramp stowed in the hull under the deck that slides out of a slot in the stern (its own
mesh) and a gate closing the stern while it is stowed (its own mesh, sinking into the stern). The picked parts have meshes of their own: the off-road and the balloon tyres' wheels, what the V16s and the V20s
add round the stacks, and the scrap plates and the armour plates (armourkit's tiers; drawn over the body, in the vehicle's space; a V12 or a smaller engine adds nothing). Output: madbeep_dromedary_body,
madbeep_dromedary_wheel, madbeep_dromedary_wheel_offroad, madbeep_dromedary_wheel_balloon, madbeep_dromedary_engine_v16, madbeep_dromedary_engine_v20,
madbeep_dromedary_ramp, madbeep_dromedary_gate, madbeep_dromedary_armour_scrap and madbeep_dromedary_armour_plates (.mesh) and madbeep_dromedary.material. --fast bakes a rough
ambient occlusion (for looking at previews only).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the hull box is 100 by
20 by 300, the deck at y 10 inside the sheets, x +-46, z +-146; the wheels (radius 13, width 10) are mounted at x +-56, y -10, z 0 +-60 +-120;
the cabin box spans x -15..15, y 10..38, z 110..146, its door at the back; each wheel's pocket spans x 46..64 (mirrored on the left) and the
axle's z +-17 at the deck's height; the ramp is hinged at (0, 9.2, -150) (under the deck's planks: stowed, nothing of it shows through them),
92 wide (the deck's width) and 138 long, lying along -z from its hinge; the gate stands on the hinge line, 11.8 high, 2 thick. The driver's
seat point is (0, 10, 130): the hips 4.5 over and 1.5 ahead of it, on the chair's cushion.
"""
import math
import os
import random
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (suspension_frame, ARGS, OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, vary, cylinder, export_tiled, hull, join, mesh_object, picture,
                      placed, reset, tiled_material, torus, tube, write_tiled_materials)
from boatkit import headlamp, house, rails, render, render_setup, show_tints
import armourkit as ak  # noqa: E402

HALF_X, HALF_Z, DECK = 50.0, 150.0, 10.0
FENCE_X, FENCE_Z = 47.5, 147.5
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
# The driver's chair: its cushion's top and middle (the seat point's hips).
SEAT_Y, SEAT_Z = DECK + 4.5, 131.5
# The bow lamps' glass (+-x) on the ram beam's brackets, and the searchlights' on the wheelhouse roof.
BOW_LAMP = (40.0, 3.5, 153.6)
ROOF_LAMP = (11.0, 40.6, 147.2)
FAST = "--fast" in ARGS


def lathe(name, profile, mat, segments=36, closed=False):
    """A solid of revolution round game x: profile is (radius, x) points (a radius of 0 is a point on the axis); closed joins its end to
    its start (a ring)."""
    bm = bmesh.new()
    rings = []
    for r, x in profile:
        if r < 1e-6:
            rings.append([bm.verts.new(B((x, 0, 0)))])
        else:
            rings.append([bm.verts.new(B((x, r * math.cos(2 * math.pi * i / segments), r * math.sin(2 * math.pi * i / segments))))
                          for i in range(segments)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for a, b in pairs:
        for i in range(segments):
            j = (i + 1) % segments
            face = []
            for v in (a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]):
                if v not in face:
                    face.append(v)
            if len(face) >= 3:
                bm.faces.new(face)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def slats(add, name, axis, at, way, lo, hi, y0, y1, mat, pitch=1.3):
    """Louvres on a face across axis ("x" or "z") at at, facing way (+1 or -1), from lo to hi along the other axis and y0 to y1: slanted
    slats over a dark back."""
    def p(a, y, out):
        return (at + way * out, y, a) if axis == "x" else (a, y, at + way * out)
    n = max(1, int((y1 - y0) / pitch))
    for i in range(n):
        y = y0 + (y1 - y0) * (i + 0.5) / n
        pts = [p(a, yy, out) for a in (lo, hi) for (yy, out) in ((y + 0.45, 0.0), (y + 0.3, 0.0), (y - 0.35, 0.7), (y - 0.5, 0.7))]
        add(hull(f"{name}{i}", pts, mat, 0))


def build_hull(m, rng):
    """The hull: a steel pontoon with a raked bow and chamfered bilges, plated in two courses of mismatched sheets, a rub rail and a pipe
    along each side, the plank deck with steel strips across it, the drivetrain under it (a differential on each axle's middle at DRIVE_Y,
    the game drawing the axles from there to the wheels, and the driveshaft)."""
    parts = []
    add = parts.append
    top = DECK - 0.4
    points = [(s * 44, -10, z) for s in (-1, 1) for z in (-141, 139)]
    points += [(s * HALF_X, -3, z) for s in (-1, 1) for z in (-HALF_Z, HALF_Z - 1)]
    points += [(s * HALF_X, top, z) for s in (-1, 1) for z in (-HALF_Z, HALF_Z)]
    add(hull("hull", points, m["plating"], 0.4))
    add(box("deck", (-HALF_X + 0.5, DECK - 0.6, -HALF_Z + 0.5), (HALF_X - 0.5, DECK, HALF_Z - 0.5), m["wood"], 0.1))
    # Steel strips across the deck over the frames, a chequer plate apron before the ramp.
    for i, z in enumerate((-90, -30, 30, 90)):
        add(box(f"strip{i}", (-FENCE_X + 1, DECK, z - 1.5), (FENCE_X - 1, DECK + 0.1, z + 1.5), m["steel"], 0))
    add(box("apron", (-GAP, DECK, -HALF_Z + 0.6), (GAP, DECK + 0.1, -HALF_Z + 9), m["plate"], 0))
    # Worn paint on the planks: a hazard line before the apron, a dashed centreline, bay corners; lashing rings along the edges.
    add(box("line_stern", (-GAP, DECK, -HALF_Z + 9.5), (GAP, DECK + 0.05, -HALF_Z + 11.5), m["yellow"], 0))
    for i in range(11):
        z = -120 + 20 * i
        add(box(f"centre{i}", (-0.6, DECK, z), (0.6, DECK + 0.05, z + 9), m["white"], 0))
    for i, z in enumerate((-60, 0, 60)):
        for side in (-1, 1):
            a, b = sorted((side * 30, side * 42))
            add(box(f"bay{i}{side}", (a, DECK, z - 0.5), (b, DECK + 0.05, z + 0.5), m["white"], 0))
    for i in range(10):
        for side in (-1, 1):
            add(torus(f"ring{i}{side}", (side * 44.2, DECK + 0.1, -135 + 27 * i + (13 if i > 4 else 0)), 0.9, 0.16, m["engine"], axis="y", segments=10))

    # The sides' plating: two courses of sheets of uneven length, a few left off.
    mats = [m["paint"], m["paint"], m["paint2"], m["paint2"], m["steel"], m["steel2"], m["yellow"], m["white"]]
    for side in (-1, 1):
        for c, (y0, y1) in enumerate(((-2.7, 2.6), (3.5, top - 0.1))):
            z = -HALF_Z + 0.6
            while z < HALF_Z - 2:
                length = min(rng.uniform(14, 32), HALF_Z - 1.2 - z)
                if rng.random() > 0.08:
                    a, b = sorted((side * HALF_X, side * (HALF_X + 0.25)))
                    sheet_ob = box(f"plate{side}{c}{z:.0f}", (a, y0, z), (b, y1, z + length), rng.choice(mats), 0)
                    vary(sheet_ob, rng, (0.8, 1.0))
                    add(sheet_ob)
                z += length + 0.4
        x0, x1 = sorted((side * HALF_X, side * (HALF_X + 0.9)))
        add(box(f"rub{side}", (x0, 2.7, -HALF_Z), (x1, 3.4, HALF_Z), m["steel"], 0.15))
        add(tube(f"pipe{side}", [(side * 49.2, -5.0, -HALF_Z + 4), (side * 49.2, -5.0, HALF_Z - 6)], 0.6, m["engine"], sides=8))
        add(tube(f"conduit{side}", [(side * 48.2, -6.3, -HALF_Z + 8), (side * 48.2, -6.3, HALF_Z - 10)], 0.3, m["steel"], sides=6))

    # The stern under the ramp's slot: a beam with buffers and tail lamps; the slot the stowed ramp slides out of, under the deck's edge.
    add(box("slot", (-RAMP_W / 2 - 1.5, RAMP_Y - 3.0, -HALF_Z - 0.4), (RAMP_W / 2 + 1.5, DECK - 0.2, -HALF_Z + 0.1), m["engine"], 0.1))
    add(box("stern", (-HALF_X + 1, -3, -HALF_Z - 1.2), (HALF_X - 1, RAMP_Y - 3.4, -HALF_Z), m["steel"], 0.3))
    for side in (-1, 1):
        a, b = sorted((side * 26, side * 44))
        add(box(f"buffer{side}", (a, -2.2, -HALF_Z - 3.2), (b, 3.2, -HALF_Z - 1.2), m["engine"], 0.5))
        add(box(f"hazard{side}", (a + 2, -1.2, -HALF_Z - 3.35), (b - 2, 2.2, -HALF_Z - 3.2), m["yellow"], 0))
        add(cylinder(f"tail{side}", (side * 48, 5.4, -HALF_Z - 0.3), 1.1, 0.6, m["tail"], axis="z", segments=12, bevel=0.1))
        add(torus(f"stern_eye{side}", (side * 20, -1.0, -HALF_Z - 1.8), 1.4, 0.4, m["engine"], axis="x", segments=12))

    # Under the hull: the driveshaft, a differential on each axle in a carrier beam across.
    add(tube("driveshaft", [(0, DRIVE_Y, max(AXLES)), (0, DRIVE_Y, min(AXLES))], 0.9, m["engine"]))
    for z in AXLES:
        add(cylinder(f"diff{z}", (0, DRIVE_Y, z), 3.0, 4.5, m["engine"], axis="z", segments=14, bevel=0.4))
        add(cylinder(f"diff_nose{z}", (0, DRIVE_Y, z), 1.6, 7.5, m["steel"], axis="z", segments=10, bevel=0.2))
        add(box(f"carrier{z}", (-44, -11.2, z - 2.2), (44, -9.8, z + 2.2), m["steel"], 0.2))
    return parts


def build_bow(m):
    """The bow: a radiator grille in the raked plate, a ram beam on struts with hazard blocks and tow eyes, a lamp on a bracket either side
    (BOW_LAMP)."""
    parts = []
    add = parts.append
    z = HALF_Z
    add(box("rad_back", (-17, -0.5, z - 0.2), (17, 7.6, z + 0.25), m["engine"], 0))
    slats(add, "rad", "z", z + 0.25, 1, -16.2, 16.2, 0.2, 7.0, m["steel"], 1.15)
    for i, (a, b, ya, yb) in enumerate(((-17.8, -16.4, -0.2, 7.3), (16.4, 17.8, -0.2, 7.3), (-17.8, 17.8, 7.3, 8.3), (-17.8, 17.8, -1.2, -0.2),
                                        (-0.6, 0.6, -0.2, 7.3))):
        add(box(f"rad_frame{i}", (a, ya, z + 0.1), (b, yb, z + 1.2), m["steel"], 0.15))
    # Sheets on the bow either side of the grille.
    for side in (-1, 1):
        a, b = sorted((side * 19, side * 33))
        add(box(f"bow_sheet{side}", (a, -0.6, z), (b, DECK - 0.6, z + 0.25), m["paint"] if side < 0 else m["paint2"], 0))
        a, b = sorted((side * 33.5, side * 49))
        add(box(f"bow_sheet_o{side}", (a, 0.4, z), (b, DECK - 0.6, z + 0.25), m["steel"] if side < 0 else m["yellow"], 0))
    # The ram beam.
    add(box("ram", (-47, -8.5, z + 2.5), (47, -2.5, z + 6.0), m["steel"], 0.6))
    add(box("ram_face", (-45, -7.6, z + 6.0), (45, -3.4, z + 6.5), m["engine"], 0.2))
    for i in range(9):
        x = -40 + 10 * i
        if i % 2 == 0:
            add(box(f"ram_hazard{i}", (x - 3.5, -7.2, z + 6.5), (x + 3.5, -3.8, z + 6.65), m["yellow"], 0))
    for side in (-1, 1):
        for k, x in enumerate((side * 14, side * 36)):
            add(hull(f"ram_strut{side}{k}", [(x + dx, y, zz) for dx in (-1.2, 1.2) for (y, zz) in ((-8, z + 2.6), (-3, z + 2.6), (-9, z - 9),
                                                                                                  (-2.8, z - 0.6))], m["engine"], 0.15))
        add(torus(f"tow{side}", (side * 25, -5.5, z + 7.3), 1.5, 0.45, m["engine"], axis="x", segments=12))
        # The lamp on a bracket over the beam's end.
        lx, ly, lz = side * BOW_LAMP[0], BOW_LAMP[1], BOW_LAMP[2]
        add(tube(f"lamp_post{side}", [(lx, -2.6, z + 4), (lx, ly - 2.4, z + 4), (lx, ly - 2.4, lz - 2.2)], 0.45, m["steel"], sides=6))
        add(box(f"lamp_yoke{side}", (lx - 0.5, ly - 2.6, lz - 3.0), (lx + 0.5, ly, lz - 1.6), m["steel"], 0.1))
        headlamp(add, f"bow_lamp{side}", (lx, ly, lz), m, radius=2.3)
        for k in (-1, 1):
            add(tube(f"lamp_guard{side}{k}", [(lx + k * 1.0, ly - 2.3, lz - 1.0), (lx + k * 1.0, ly - 2.3, lz + 0.7), (lx + k * 1.0, ly + 2.3, lz + 0.7),
                                              (lx + k * 1.0, ly + 2.3, lz - 1.0)], 0.14, m["engine"], sides=6))
    return parts


def build_pockets(m):
    """Over each wheel a pocket at the deck's height: a steel tray with a chequer plate floor on two gussets from the hull's side, a mud
    flap hung behind the wheel and a marker lamp under its lip."""
    parts = []
    add = parts.append
    for z in AXLES:
        for side in (-1, 1):
            x0, x1 = sorted((side * HALF_X, side * POCKET_X))
            add(box(f"tray{side}{z}", (x0, DECK - 4, z - POCKET_HALF_Z), (x1, DECK - 0.6, z + POCKET_HALF_Z), m["steel"], 0.3))
            add(box(f"floor{side}{z}", (x0, DECK - 0.6, z - POCKET_HALF_Z + 0.5), (x1, DECK, z + POCKET_HALF_Z - 0.5), m["plate"], 0.1))
            for k, dz in enumerate((-POCKET_HALF_Z + 1.2, POCKET_HALF_Z - 1.2)):
                gusset = [(side * x, y, z + dz + t) for t in (-0.6, 0.6) for (x, y) in ((HALF_X, DECK - 4), (POCKET_X - 1, DECK - 4),
                                                                                        (POCKET_X - 1, DECK - 5.2), (HALF_X, -4.5))]
                add(hull(f"gusset{side}{z}{k}", gusset, m["engine"], 0.1))
                a, b = sorted((side * HALF_X, side * (POCKET_X - 3)))
                add(box(f"gusset_flange{side}{z}{k}", (a, DECK - 4.7, z + dz - 1.2), (b, DECK - 4.0, z + dz + 1.2), m["steel"], 0))
            a, b = sorted((side * (HALF_X + 0.6), side * (POCKET_X - 1.6)))
            flap_z = z - POCKET_HALF_Z + 0.2
            add(box(f"flap{side}{z}", (a, -15.0, flap_z - 0.25), (b, DECK - 5.2, flap_z + 0.25), m["rubber"], 0.1))
            add(box(f"flap_bar{side}{z}", (a - 0.3, DECK - 6.2, flap_z - 0.5), (b + 0.3, DECK - 5.0, flap_z + 0.5), m["steel"], 0.1))
            add(cylinder(f"marker{side}{z}", (side * (POCKET_X + 0.1), DECK - 2.3, z + POCKET_HALF_Z - 3), 0.8, 0.5, m["amber"], axis="x",
                         segments=10, bevel=0.1))
    return parts


def build_gear(m):
    """What hangs on the hull's sides between the wheels: fuel tanks in straps, lockers, air bottles, drums on a shelf, sand boards and a
    shovel, and a ladder up the left side to the bulwark's top."""
    parts = []
    add = parts.append

    def shelf(name, side, z0, z1, y, out):
        a, b = sorted((side * HALF_X, side * (HALF_X + out)))
        add(box(f"{name}_shelf", (a, y - 0.6, z0), (b, y, z1), m["steel"], 0.1))
        for k, z in enumerate((z0 + 1.5, z1 - 1.5)):
            add(hull(f"{name}_bracket{k}", [(side * x, yy, z + t) for t in (-0.4, 0.4) for (x, yy) in ((HALF_X, y - 0.6), (HALF_X + out - 0.5, y - 0.6),
                                                                                                      (HALF_X, y - 5.0))], m["engine"], 0.05))

    def tank(name, side, z, length=21.0, r=4.3, mat="steel2"):
        x, y = side * (HALF_X + r + 1.0), -2.5
        add(cylinder(f"{name}", (x, y, z), r, length, m[mat], axis="z", segments=20, bevel=0.7))
        for k, dz in enumerate((-length * 0.3, length * 0.3)):
            add(torus(f"{name}_strap{k}", (x, y, z + dz), r + 0.05, 0.3, m["engine"], axis="z", segments=20))
            a, b = sorted((side * HALF_X, side * (HALF_X + r + 1.0)))
            add(box(f"{name}_cradle{k}", (a, y - r - 1.0, z + dz - 0.8), (b + r * 0.7 * (1 if side > 0 else 0) - r * 0.7 * (0 if side > 0 else 1),
                                                                        y - r - 0.2, z + dz + 0.8), m["engine"], 0.1))
        add(cylinder(f"{name}_cap", (x, y + r + 0.2, z + length * 0.36), 0.9, 0.8, m["yellow"], axis="y", segments=10, bevel=0.1))
        add(tube(f"{name}_line", [(x, y + r, z - length * 0.4), (x, y + r + 1.2, z - length * 0.4), (side * (HALF_X + 0.5), y + r + 1.2, z - length * 0.4)],
                 0.25, m["engine"], sides=6))

    def lockers(name, side, z, mats):
        shelf(name, side, z - 12.5, z + 12.5, -5.6, 7.5)
        for k, (z0, z1, mat) in enumerate(((z - 12, z - 0.4, mats[0]), (z + 0.4, z + 12, mats[1]))):
            a, b = sorted((side * (HALF_X + 0.4), side * (HALF_X + 7.2)))
            height = 7.0 if k else 8.2
            add(box(f"{name}_box{k}", (a, -5.6, z0), (b, -5.6 + height, z1), m[mat], 0.2))
            lid = side * (HALF_X + 7.35)
            add(box(f"{name}_door{k}", (min(lid, lid - side * 0.15), -4.8, z0 + 1.0), (max(lid, lid - side * 0.15), -5.6 + height - 0.8, z1 - 1.0),
                    m["steel"], 0))
            add(tube(f"{name}_handle{k}", [(lid, -2.2, (z0 + z1) / 2 - 1.2), (lid + side * 0.5, -2.2, (z0 + z1) / 2 - 1.2),
                                           (lid + side * 0.5, -2.2, (z0 + z1) / 2 + 1.2), (lid, -2.2, (z0 + z1) / 2 + 1.2)], 0.14, m["engine"], sides=6))

    def bottles(name, side, z):
        for k, y in enumerate((-4.5, 0.3)):
            x = side * (HALF_X + 2.6)
            add(cylinder(f"{name}{k}", (x, y, z), 2.1, 18, m["white"] if k else m["paint2"], axis="z", segments=14, bevel=0.6))
            for j, dz in enumerate((-6, 6)):
                add(torus(f"{name}{k}_strap{j}", (x, y, z + dz), 2.15, 0.2, m["engine"], axis="z", segments=14))
        add(tube(f"{name}_pipe", [(side * (HALF_X + 2.6), 0.3, z + 9), (side * (HALF_X + 2.6), 0.3, z + 11), (side * (HALF_X + 2.6), -4.5, z + 11),
                                  (side * (HALF_X + 2.6), -4.5, z + 9)], 0.3, m["steel"], sides=6))

    def drums(name, side, z):
        shelf(name, side, z - 12, z + 12, -5.6, 7.5)
        for k, (dz, mat) in enumerate(((-8, "paint2"), (0, "steel2"), (8, "yellow"))):
            x = side * (HALF_X + 3.9)
            add(cylinder(f"{name}{k}", (x, -1.1, z + dz), 3.1, 9.0, m[mat], axis="y", segments=16, bevel=0.3))
            for j, y in enumerate((-2.6, 0.4)):
                add(torus(f"{name}{k}_hoop{j}", (x, y, z + dz), 3.12, 0.18, m[mat], axis="y", segments=16))
        a = side * (HALF_X + 7.3)
        add(tube(f"{name}_bar", [(a, -5.6, z - 11.5), (a, 0.5, z - 11.5), (a, 0.5, z + 11.5), (a, -5.6, z + 11.5)], 0.25, m["steel"], sides=6))

    def boards(name, side, z):
        shelf(name, side, z - 12, z + 12, -6.2, 4.0)
        for k in range(3):
            a, b = sorted((side * (HALF_X + 0.5 + 1.0 * k), side * (HALF_X + 1.3 + 1.0 * k)))
            add(box(f"{name}{k}", (a, -6.2, z - 11 + k), (b, 1.5 - 0.8 * k, z + 10 - 1.5 * k), m["plate"] if k == 1 else m["wood"], 0.1))
        x = side * (HALF_X + 3.8)
        add(tube(f"{name}_shovel", [(x, -5.4, z - 9), (x, -5.4, z + 4)], 0.25, m["wood"], sides=6))
        add(hull(f"{name}_blade", [(x + dx, y, zz) for dx in (-0.12, 0.12) for (y, zz) in ((-6.0, z + 4), (-4.0, z + 4), (-5.8, z + 8.5), (-4.4, z + 8.5))],
                 m["engine"], 0.05))
        for k, dz in enumerate((-7, 6)):
            add(box(f"{name}_strap{k}", (min(side * HALF_X, side * (HALF_X + 3.6)), -6.0, z + dz - 0.4), (max(side * HALF_X, side * (HALF_X + 3.6)), 1.9,
                                                                                                         z + dz + 0.4), m["engine"], 0))

    tank("tank_r", 1, 90)
    lockers("lock_l", -1, 30, ("steel2", "paint"))
    bottles("air_r", 1, 30)
    drums("drum_l", -1, -30)
    lockers("lock_r", 1, -30, ("yellow", "steel"))
    tank("tank_l", -1, -90, mat="paint")
    boards("boards_r", 1, -90)
    # The ladder up the left side (z 90), from under the hull to the bulwark's top, with grab loops over it.
    x = -(HALF_X + 1.6)
    for k, z in enumerate((86.5, 93.5)):
        add(tube(f"ladder_rail{k}", [(x, -17, z), (x, 24.5, z), (x + 3.2, 26.0, z), (x + 5.0, 24.5, z)], 0.35, m["steel"], sides=6))
        for j, y in enumerate((-9, 4)):
            add(tube(f"ladder_stay{k}{j}", [(x, y, z), (-HALF_X, y, z)], 0.25, m["engine"], sides=6))
    for i in range(11):
        y = -15 + 3.6 * i
        add(tube(f"rung{i}", [(x, y, 86.5), (x, y, 93.5)], 0.25, m["steel"], sides=6))
    return parts


def sheet(name, x0, z0, x1, z1, height, lean, mat, kind, m, rng, shift=(0.0, 0.0)):
    """One sheet standing on the deck from (x0, z0) to (x1, z1), moved by shift (game x, z): its height, a slight lean outward; kind
    "ribbed" (corrugation ribs of its own metal on its outer face), "plain" (a plate), "boards" (planks across two rails) or "bars"
    (a gap closed by two pipes)."""
    length = math.hypot(x1 - x0, z1 - z0)
    parts = []
    if kind == "bars":
        for k, y in enumerate((height * 0.45, height * 0.85)):
            parts.append(box(f"{name}b{k}", (-length / 2, y - 0.35, -0.35), (length / 2, y + 0.35, 0.35), m["steel"], 0.1))
    elif kind == "boards":
        n = 4
        for k in range(n):
            y0 = 0.3 + (height - 0.3) * k / n
            parts.append(box(f"{name}w{k}", (-length / 2, y0, -0.3), (length / 2, y0 + (height - 0.3) / n - 0.35, 0.3), m["wood"], 0.08))
        for k, u in enumerate((-length * 0.3, length * 0.3)):
            parts.append(box(f"{name}c{k}", (u - 0.5, 0.2, 0.3), (u + 0.5, height - 0.2, 0.6), m["steel"], 0))
    else:
        parts.append(box(name, (-length / 2, 0, -0.25), (length / 2, height, 0.25), mat, 0.1))
        if kind == "ribbed":
            for i in range(int(length // 2.6)):
                u = -length / 2 + 1.3 + 2.6 * i
                parts.append(box(f"{name}r{i}", (u - 0.35, 0.3, 0.2), (u + 0.35, height - 0.3, 0.55), mat, 0))
        else:
            parts.append(box(f"{name}t", (-length / 2, height - 0.9, 0.25), (length / 2, height - 0.3, 0.6), m["steel"], 0))
    sheet_ob = join(name, parts)
    sheet_ob.location = B(((x0 + x1) / 2 + shift[0], DECK, (z0 + z1) / 2 + shift[1]))
    # Along the edge (game yaw), leaning outward a little, a slight twist of its own.
    yaw = math.atan2(x1 - x0, z1 - z0) - math.pi / 2
    sheet_ob.rotation_euler = (lean, rng.uniform(-0.02, 0.02), -yaw)
    vary(sheet_ob, rng)
    return sheet_ob


def pick(m, rng):
    """A sheet's metal and kind: mostly ribbed red paint (two reds), now and then yellow paint, bare steel (weathered panels or grey
    corrosion), white paint; some plain chequer plate, some boards, a rare gap closed by bars."""
    roll = rng.random()
    if roll < 0.06:
        return m["plate"], "plain"
    if roll < 0.13:
        return m["wood"], "boards"
    if roll < 0.16:
        return m["steel"], "bars"
    roll = rng.random()
    if roll < 0.36:
        return m["paint"], "ribbed"
    if roll < 0.58:
        return m["paint2"], "ribbed"
    if roll < 0.67:
        return m["yellow"], "ribbed"
    if roll < 0.75:
        return m["white"], "ribbed"
    return (m["steel"], "ribbed") if roll < 0.9 else (m["steel2"], "plain")


def grime(p):
    """The dirt on the barge (a vertex colour factor, 1 clean): darker toward the foot of what stands on the deck (its lowest metre), and
    toward the bottom of the hull."""
    x, y, z = p
    if y >= DECK - 0.5:
        return 0.72 + 0.28 * min(1.0, (y - DECK) / 10)
    return 0.7 + 0.3 * max(0.0, min(1.0, (y + 12) / 18))


def run(name, a, b, outward, m, rng, heights=(11, 14.5), first=True):
    """Sheets of 14 to 24 units along the deck edge from a to b (game x, z), overlapping a little, each its own height, with a capped post
    at every joint; outward is the edge's outward side (+1 or -1, which way its sheets lean). Every other sheet stands a little off the
    line, so two overlapping ends never share a plane (they flickered against each other); heights is the range of the sheets' heights; without first, no post at a (another run's stands
    there)."""
    parts = []
    (ax, az), (bx, bz) = a, b
    total = math.hypot(bx - ax, bz - az)
    done, i = 0.0, 0
    while done < total - 1:
        length = min(rng.uniform(14, 24), total - done)
        t0, t1 = done / total, min(1.0, (done + length + 1.2) / total)
        height = rng.uniform(*heights)
        lean = outward * rng.uniform(0.02, 0.08)
        mat, kind = pick(m, rng)
        off = 0.7 if i % 2 else 0.0
        shift = (-(bz - az) / total * off, (bx - ax) / total * off)
        parts.append(sheet(f"{name}{i}", ax + (bx - ax) * t0, az + (bz - az) * t0, ax + (bx - ax) * t1, az + (bz - az) * t1, height, lean, mat,
                           kind, m, rng, shift))
        px, pz = ax + (bx - ax) * t0, az + (bz - az) * t0
        if i or first:
            parts.append(box(f"{name}p{i}", (px - 0.8, DECK, pz - 0.8), (px + 0.8, DECK + height + 0.6, pz + 0.8), m["engine"], 0.2))
            parts.append(box(f"{name}cap{i}", (px - 1.1, DECK + height + 0.6, pz - 1.1), (px + 1.1, DECK + height + 1.0, pz + 1.1), m["steel"], 0))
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
            # The left runs start at the pockets' front corners, the right ones at their back corners: their posts stand there.
            parts += run(f"pfront{side}{a}", (side * x, a + POCKET_HALF_Z), (px, a + POCKET_HALF_Z), 1, m, rng, first=side > 0)
            parts += run(f"pback{side}{a}", (side * x, a - POCKET_HALF_Z), (px, a - POCKET_HALF_Z), 1, m, rng, first=side < 0)
    # Across the bow, lower before the wheelhouse: its windows' sills are 11 over the deck.
    ahead = CABIN[1][0] + 3
    parts += run("bowl", (-x, z), (-ahead, z), 1, m, rng)
    parts += run("bowm", (-ahead, z), (ahead, z), 1, m, rng, heights=(7, 9.5))
    parts += run("bowr", (ahead, z), (x, z), 1, m, rng)
    if GAP < x - 2:
        parts += run("sternl", (-x, -z), (-GAP, -z), 1, m, rng)
        parts += run("sternr", (GAP, -z), (x, -z), 1, m, rng)
    # A heavy post either side of the stern's opening, the gate's guides.
    for side in (-1, 1):
        a, b = sorted((side * (GAP + 0.3), side * (GAP + 2.7)))
        parts.append(box(f"gatepost{side}", (a, DECK, -HALF_Z + 0.2), (b, DECK + 14.5, -HALF_Z + 3.0), m["steel"], 0.3))
        parts.append(cylinder(f"gatelamp{side}", (side * (GAP + 1.5), DECK + 15.2, -HALF_Z + 1.6), 0.9, 1.2, m["amber"], axis="y", segments=10,
                              bevel=0.15))
    return parts


def build_cabin(m):
    """The wheelhouse at the front in the middle: bare window frames all round over a painted dado, a doorway at the back with its door
    swung open, the driver's chair, wheel and console inside; on the roof a visor, two searchlights (ROOF_LAMP), horns, a rack with a
    bundle and cans inside a rail, a mast with a flag and an aerial; a ladder up its left wall, an awning over the doorway; and the
    diesel's two casings with their exhaust stacks at its back corners, up past the roof in heat shields, held to the walls, their tops
    turned back (EXHAUST_END)."""
    (x0, y0, z0), (x1, y1, z1) = CABIN
    parts = []
    add = parts.append
    sill, head, top = y0 + 11.0, y0 + 23.0, y1 - 0.7
    house(add, "cab", x0, x1, z0, z1, y0, sill, head, top, 3, 3, m["white"], m["steel"], thick=0.8, door=(-4.9, 4.9), overhang=1.5)
    # The dado: painted sheets on the lower walls, a belt under the sills.
    for i, (a, b, mat) in enumerate(((x0, -4.9, "paint2"), (4.9, x1, "paint"))):
        add(box(f"dado_back{i}", (a, y0, z0 - 0.15), (b, y0 + 8.5, z0), m[mat], 0))
    add(box("dado_front", (x0, y0, z1), (x1, y0 + 8.5, z1 + 0.15), m["paint"], 0))
    for side in (-1, 1):
        a, b = sorted((side * x1, side * (x1 + 0.15)))
        add(box(f"dado_side{side}a", (a, y0, z0), (b, y0 + 8.5, z0 + 17), m["paint"] if side > 0 else m["yellow"], 0))
        add(box(f"dado_side{side}b", (a, y0, z0 + 17.4), (b, y0 + 8.5, z1), m["paint2"], 0))
    add(box("belt_f", (x0 - 0.3, sill - 0.9, z1), (x1 + 0.3, sill - 0.2, z1 + 0.4), m["steel"], 0.1))
    add(box("belt_b0", (x0 - 0.3, sill - 0.9, z0 - 0.4), (-5.0, sill - 0.2, z0), m["steel"], 0.1))
    add(box("belt_b1", (5.0, sill - 0.9, z0 - 0.4), (x1 + 0.3, sill - 0.2, z0), m["steel"], 0.1))
    for side in (-1, 1):
        a, b = sorted((side * x1, side * (x1 + 0.4)))
        add(box(f"belt_s{side}", (a, sill - 0.9, z0 - 0.3), (b, sill - 0.2, z1 + 0.3), m["steel"], 0.1))
    # The door, swung open against the back wall, on two hinges, with a porthole frame and a handle.
    add(box("door", (5.0, y0 + 0.4, z0 - 1.0), (13.6, head - 0.6, z0 - 0.5), m["steel2"], 0.1))
    add(torus("door_port", (9.3, y0 + 16, z0 - 1.05), 1.6, 0.25, m["steel"], axis="z", segments=14))
    add(tube("door_handle", [(12.2, y0 + 9, z0 - 1.0), (12.2, y0 + 9, z0 - 1.6), (12.2, y0 + 12, z0 - 1.6), (12.2, y0 + 12, z0 - 1.0)], 0.18,
             m["engine"], sides=6))
    for k, y in enumerate((y0 + 4, y0 + 18)):
        add(cylinder(f"door_hinge{k}", (4.9, y, z0 - 0.75), 0.35, 2.0, m["engine"], axis="y", segments=8, bevel=0.05))

    # Inside: a chequer plate floor, the chair on its pedestal, the console across the front with the wheel, levers and gauges, a locker.
    add(box("cab_floor", (x0 + 0.8, y0, z0 + 0.8), (x1 - 0.8, y0 + 0.12, z1 - 0.8), m["plate"], 0))
    add(cylinder("chair_post", (0, y0 + 1.8, SEAT_Z - 0.3), 1.0, 3.4, m["engine"], axis="y", segments=10, bevel=0.1))
    add(box("chair_pan", (-2.7, SEAT_Y - 1.1, SEAT_Z - 2.6), (2.7, SEAT_Y - 0.7, SEAT_Z + 2.4), m["steel"], 0.1))
    add(box("chair_cushion", (-2.6, SEAT_Y - 0.8, SEAT_Z - 2.5), (2.6, SEAT_Y, SEAT_Z + 2.4), m["leather"], 0.3))
    add(hull("chair_back", [(x, y, z) for x in (-2.6, 2.6) for (y, z) in ((SEAT_Y - 0.2, SEAT_Z - 2.6), (SEAT_Y + 7.5, SEAT_Z - 3.9),
                                                                           (SEAT_Y - 0.2, SEAT_Z - 1.8), (SEAT_Y + 7.5, SEAT_Z - 3.1))], m["leather"], 0.25))
    for side in (-1, 1):
        add(tube(f"chair_arm{side}", [(side * 2.9, SEAT_Y - 0.9, SEAT_Z - 2.8), (side * 2.9, SEAT_Y + 2.6, SEAT_Z - 3.2), (side * 2.9, SEAT_Y + 2.6, SEAT_Z + 1.5)],
                 0.2, m["engine"], sides=6))
    add(hull("console", [(x, y, z) for x in (-12.5, 12.5) for (y, z) in ((y0, 140.6), (y0 + 8.6, 140.6), (y0 + 10.4, 142.6), (y0 + 10.4, 145.1),
                                                                         (y0, 145.1))], m["steel"], 0.15))
    for i, x in enumerate((-9.5, -6.8, 6.8, 9.5)):
        add(cylinder(f"gauge{i}", (x, y0 + 9.5, 141.55), 0.9, 0.3, m["engine"], axis="z", segments=12, bevel=0.05))
    hub = (0, y0 + 10.6, 138.6)
    add(tube("column", [(0, y0 + 8.4, 141.0), hub], 0.3, m["engine"], sides=8))
    wheel = torus("helm", hub, 2.4, 0.22, m["engine"], axis="z", segments=20)
    wheel.rotation_euler = (math.radians(-60), 0, 0)
    add(wheel)
    for i in range(4):
        a = math.radians(45 + 90 * i)
        dx, dy = math.cos(a) * 2.3, math.sin(a) * 2.3
        add(tube(f"helm_spoke{i}", [hub, (dx, hub[1] + dy * 0.87, hub[2] - dy * 0.5)], 0.12, m["engine"], sides=6))
    for i, x in enumerate((4.2, 5.4)):
        add(tube(f"lever{i}", [(x, y0 + 8.6, 140.8), (x, y0 + 12.2 - i, 139.6)], 0.14, m["steel"], sides=6))
        add(cylinder(f"knob{i}", (x, y0 + 12.3 - i, 139.55), 0.35, 0.5, m["tail"], axis="y", segments=8, bevel=0.1))
    add(box("locker", (8.5, y0, z0 + 1.0), (14.0, y0 + 9.0, z0 + 12), m["steel2"], 0.2))
    add(box("chest", (-14.0, y0, z0 + 1.0), (-9.0, y0 + 4.0, z0 + 10), m["wood"], 0.2))

    # The roof: a visor over the front windows, the searchlights, two horns, a rack inside a rail with a bundle and two cans.
    roof = top + 0.7
    add(hull("visor", [(x, y, z) for x in (x0 - 1.0, x1 + 1.0) for (y, z) in ((roof - 0.1, z1 + 1.2), (roof - 0.45, z1 + 1.2), (roof - 3.0, z1 + 6.5),
                                                                             (roof - 3.3, z1 + 6.5))], m["paint2"], 0.05))
    for side in (-1, 1):
        add(tube(f"visor_stay{side}", [(side * 14.5, head + 0.6, z1 + 0.4), (side * 14.5, roof - 2.9, z1 + 6.0)], 0.18, m["engine"], sides=6))
        lx, ly, lz = side * ROOF_LAMP[0], ROOF_LAMP[1], ROOF_LAMP[2]
        add(cylinder(f"search_post{side}", (lx, roof + 0.5, lz - 1.6), 0.5, 1.0, m["engine"], axis="y", segments=8, bevel=0.1))
        add(tube(f"search_yoke{side}", [(lx - 2.2, ly, lz - 1.4), (lx - 2.2, roof + 1.0, lz - 1.4), (lx + 2.2, roof + 1.0, lz - 1.4), (lx + 2.2, ly, lz - 1.4)],
                 0.2, m["steel"], sides=6))
        headlamp(add, f"search{side}", (lx, ly, lz), m, radius=1.9)
        add(cylinder(f"horn_tube{side}", (side * 3.0, roof + 1.5, z1 - 5.5), 0.45, 6.0, m["yellow"], axis="z", segments=10, bevel=0.1))
        add(lathe_z(f"horn_bell{side}", (side * 3.0, roof + 1.5, z1 - 2.5), [(0.45, 0.0), (0.8, 1.6), (1.7, 3.0), (1.8, 3.0), (0.9, 1.5)], m["yellow"]))
        add(box(f"horn_foot{side}", (side * 3.0 - 0.4, roof, z1 - 6.5), (side * 3.0 + 0.4, roof + 1.2, z1 - 5.7), m["engine"], 0.05))
    rails(add, "roofrail", [(x0 - 0.5, roof, z0 + 22), (x0 - 0.5, roof, z0 - 0.5), (x1 + 0.5, roof, z0 - 0.5), (x1 + 0.5, roof, z0 + 22)], m, height=3.4,
          every=7.5)
    add(box("bundle", (-8.0, roof, z0 + 5), (5.0, roof + 3.4, z0 + 17), m["canvas"], 1.1))
    for k, z in enumerate((z0 + 8, z0 + 14)):
        add(tube(f"bundle_strap{k}", [(-8.3, roof, z), (-8.2, roof + 3.2, z), (-7.2, roof + 3.6, z), (4.2, roof + 3.6, z), (5.2, roof + 3.2, z),
                                      (5.3, roof, z)], 0.15, m["engine"], sides=6))
    for k, z in enumerate((z0 + 6.5, z0 + 10.2)):
        add(box(f"can{k}", (7.5, roof, z), (12.5, roof + 4.6, z + 3.0), m["paint"] if k else m["yellow"], 0.3))
        add(tube(f"can_handle{k}", [(9.0, roof + 4.6, z + 1.5), (9.0, roof + 5.2, z + 1.5), (11.0, roof + 5.2, z + 1.5), (11.0, roof + 4.6, z + 1.5)],
                 0.14, m["engine"], sides=6))
    # The mast at the roof's back left with a yard, stays and a flag; an aerial at the back right.
    mx, mz = -11.0, z0 + 2.5
    add(tube("mast", [(mx, roof, mz), (mx, roof + 24, mz)], 0.4, m["steel"], sides=8))
    add(tube("yard", [(mx - 4.5, roof + 18, mz), (mx + 4.5, roof + 18, mz)], 0.22, m["steel"], sides=6))
    add(tube("stay_a", [(mx, roof + 20, mz), (x0, roof, z0 + 20)], 0.07, m["engine"], sides=4))
    add(tube("stay_b", [(mx, roof + 20, mz), (2.0, roof, z0)], 0.07, m["engine"], sides=4))
    add(hull("flag", [(mx + 0.4, roof + 23.6, mz), (mx + 0.4, roof + 19.4, mz), (mx + 8.0, roof + 22.6, mz - 0.5), (mx + 8.0, roof + 19.9, mz - 0.5),
                      (mx + 0.4, roof + 23.6, mz - 0.12), (mx + 0.4, roof + 19.4, mz - 0.12), (mx + 8.0, roof + 22.6, mz - 0.62),
                      (mx + 8.0, roof + 19.9, mz - 0.62)], m["flag"], 0))
    add(cylinder("mast_lamp", (mx, roof + 24.5, mz), 0.7, 1.0, m["amber"], axis="y", segments=10, bevel=0.15))
    add(tube("aerial", [(12.5, roof, z0 + 2), (12.5, roof + 19, z0 + 1.2)], 0.1, m["engine"], sides=4))
    add(cylinder("aerial_base", (12.5, roof + 0.6, z0 + 2), 0.5, 1.2, m["engine"], axis="y", segments=8, bevel=0.1))

    # The ladder up the left wall to the roof.
    lx = x0 - 1.2
    for k, z in enumerate((z0 + 20, z0 + 24)):
        add(tube(f"cab_ladder{k}", [(lx, y0, z), (lx, roof + 3.0, z), (lx + 2.2, roof + 3.0, z), (lx + 2.2, roof, z)], 0.25, m["steel"], sides=6))
    for i in range(9):
        y = y0 + 2.5 + 3.0 * i
        add(tube(f"cab_rung{i}", [(lx, y, z0 + 20), (lx, y, z0 + 24)], 0.2, m["steel"], sides=6))

    # The awning over the doorway: canvas on a pipe frame stayed from the wall.
    ay0, ay1, az = top - 0.6, top - 3.6, z0 - 13
    add(hull("awning", [(x, y, z) for x in (-11.5, 11.5) for (y, z) in ((ay0, z0 - 0.2), (ay0 - 0.25, z0 - 0.2), (ay1, az), (ay1 - 0.25, az))],
             m["canvas"], 0.05))
    add(tube("awning_frame", [(-11.5, ay0 - 0.3, z0), (-11.5, ay1 - 0.3, az), (11.5, ay1 - 0.3, az), (11.5, ay0 - 0.3, z0)], 0.22, m["steel"], sides=6))
    for side in (-1, 1):
        add(tube(f"awning_stay{side}", [(side * 11.5, head - 5, z0), (side * 11.5, ay1 - 0.3, az)], 0.18, m["engine"], sides=6))

    # The diesel's casings on the deck at the back corners (louvred, a filler on top), the stacks up from them.
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        a, b = sorted((side * (x1 + 0.2), side * 22.5))
        add(box(f"casing{side}", (a, y0, STACK_Z - 5.5), (b, y0 + 9.0, STACK_Z + 9.0), m["steel2"], 0.3))
        add(box(f"casing_lid{side}", (a - 0.2, y0 + 9.0, STACK_Z - 5.8), (b + 0.3, y0 + 9.5, STACK_Z + 9.3), m["steel"], 0.1))
        slats(add, f"casing_louvre{side}", "x", side * 22.5, side, STACK_Z - 4.3, STACK_Z + 7.8, y0 + 1.6, y0 + 7.8, m["steel"])
        slats(add, f"casing_back{side}", "z", STACK_Z - 5.5, -1, a + 1.0, b - 1.0, y0 + 1.6, y0 + 7.8, m["steel"])
        add(cylinder(f"casing_cap{side}", (side * 19.5, y0 + 9.9, STACK_Z + 6.0), 0.9, 0.8, m["yellow"], axis="y", segments=10, bevel=0.1))
        add(tube(f"stack{side}", [(x, y0 + 9.3, STACK_Z), (x, ey - 2.5, STACK_Z), (x, ey, ez)], 1.6, m["engine"], sides=12))
        add(cylinder(f"stack_foot{side}", (x, y0 + 10.2, STACK_Z), 2.3, 1.4, m["steel"], axis="y", segments=14, bevel=0.2))
        add(cylinder(f"shield{side}", (x, 33, STACK_Z), 2.1, 12, m["steel"], axis="y", segments=16, bevel=0.2))
        for k, y in enumerate((29.0, 33.0, 37.0)):
            add(torus(f"shield_band{side}{k}", (x, y, STACK_Z), 2.15, 0.2, m["engine"], axis="y", segments=16))
        for y in (24.0, 41.0):
            wx0, wx1 = sorted((side * x1, side * (ex - 1.2)))
            add(box(f"bracket{side}{y}", (wx0, y, STACK_Z - 0.4), (wx1, y + 1.0, STACK_Z + 0.4), m["steel"], 0.1))
    return parts


def lathe_z(name, at, profile, mat, segments=14):
    """A solid of revolution round game z at the game point at: profile is (radius, z offset) points."""
    ob = lathe(name, profile, mat, segments, closed=True)
    ob.rotation_euler = (0, 0, -math.pi / 2)   # the lathe's game x becomes game z
    ob.location = B(at)
    return ob


def build_wheel(m):
    """One wheel centred on the origin, its axle along x: an earthmover's tyre (round shoulders, two rows of chevron lugs), a deep dished
    rim with a bolt circle and a hub reduction on each side."""
    r, w = WHEEL_RADIUS, WHEEL_WIDTH / 2
    tyre = [(7.7, -3.7), (9.6, -4.9), (11.4, -4.9), (12.2, -4.2), (12.45, -3.0), (12.45, 3.0), (12.2, 4.2), (11.4, 4.9), (9.6, 4.9), (7.7, 3.7)]
    parts = [lathe("tyre", tyre, m["rubber"], 40, closed=True)]
    lugs = 20
    for i in range(lugs):
        for row, side in enumerate((-1, 1)):
            a = 2 * math.pi * (i + 0.5 * row) / lugs
            # A chevron bar: each row sweeps back from the tread's middle to its shoulder.
            pts = []
            for u in (0.3, w - 0.3):
                for dt in (-0.95, 0.95):
                    for rr in (r - 1.1, r):
                        ang = a + (dt + 0.5 * u) / (r - 0.5)
                        pts.append((side * u, rr * math.cos(ang), rr * math.sin(ang)))
            parts.append(hull(f"lug{i}_{row}", pts, m["rubber"], 0.15))
    return parts + wheel_rim(m)


def wheel_rim(m):
    """The stock and the off-road tyres' wheel: a deep dished yellow rim with a bolt circle and a hub reduction on each side."""
    parts = []
    half = [(0.0, -4.4), (1.7, -4.4), (1.9, -3.4), (3.2, -3.2), (3.4, -2.0), (6.3, -1.4), (7.3, -3.7), (8.2, -4.1), (8.4, -3.5), (7.9, -2.6)]
    rim = half + [(rr, -x) for rr, x in reversed(half)]
    parts.append(lathe("rim", rim, m["yellow"], 32))
    for side in (-1, 1):
        parts.append(lathe("hubcap", [(0.0, side * 4.45), (1.2, side * 4.45), (1.2, side * 3.3), (0.0, side * 3.3)], m["engine"], 12))
        for i in range(10):
            a = 2 * math.pi * i / 10
            parts.append(cylinder(f"bolt{side}{i}", (side * 2.0, math.cos(a) * 4.9, math.sin(a) * 4.9), 0.42, 1.0, m["engine"], axis="x", segments=6,
                                  bevel=0))
        for i in range(5):
            a = 2 * math.pi * (i + 0.5) / 5
            parts.append(cylinder(f"hubbolt{side}{i}", (side * 3.35, math.cos(a) * 2.5, math.sin(a) * 2.5), 0.3, 0.5, m["engine"], axis="x",
                                  segments=6, bevel=0))
    return parts


def build_wheel_offroad(m):
    """The off-road tyres' wheel, the stock one's size and rim: a lower carcass under few deep square blocks with wide gaps between them (two
    staggered rows, each block running from the tread's middle over the shoulder and down the sidewall)."""
    r, w = WHEEL_RADIUS, WHEEL_WIDTH / 2
    tyre = [(7.7, -3.7), (9.4, -4.8), (10.3, -4.8), (10.8, -4.3), (11.0, -3.3), (11.0, 3.3), (10.8, 4.3), (10.3, 4.8), (9.4, 4.8), (7.7, 3.7)]
    parts = [lathe("tyre", tyre, m["rubber"], 40, closed=True)]
    blocks = 12
    for i in range(blocks):
        for row, side in enumerate((-1, 1)):
            a = 2 * math.pi * (i + 0.5 * row) / blocks
            pts = []
            # The block's face at the full radius, rounding over the shoulder, its foot sunk into the carcass.
            for u, top in ((-0.6, r - 0.3), (0.2, r), (3.8, r), (w - 0.05, r - 1.2)):
                for dt in (-1.7, 1.7):
                    for rr in (top, 10.2):
                        ang = a + (dt + 0.3 * u) / (r - 1)
                        pts.append((side * u, rr * math.cos(ang), rr * math.sin(ang)))
            parts.append(hull(f"block{i}_{row}", pts, m["rubber"], 0.25))
            # Its tail down the sidewall.
            ang = a + 0.3 * w / (r - 1)
            pts = [(side * u, rr * math.cos(ang + dt / rr), rr * math.sin(ang + dt / rr)) for u in (w - 1.0, w + 0.05) for rr in (9.4, 11.6)
                   for dt in (-1.2, 1.2)]
            parts.append(hull(f"side_block{i}_{row}", pts, m["rubber"], 0.15))
    return parts + wheel_rim(m)


def build_wheel_balloon(m):
    """The balloon tyres' wheel, the stock one's size: a fat low-pressure tyre, round from bead to bead, with shallow straight bars across
    its tread, on a small pale rim deep inside it."""
    r, w = WHEEL_RADIUS, WHEEL_WIDTH / 2
    tyre = [(5.4, -3.4), (6.6, -4.5), (8.6, -4.95), (10.6, -4.8), (11.9, -4.0), (12.55, -2.6), (12.7, -1.0), (12.7, 1.0), (12.55, 2.6), (11.9, 4.0),
            (10.6, 4.8), (8.6, 4.95), (6.6, 4.5), (5.4, 3.4)]
    parts = [lathe("tyre", tyre, m["rubber"], 40, closed=True)]
    bars = 14
    for i in range(bars):
        a = 2 * math.pi * i / bars
        pts = []
        for u, rr in ((-3.6, r - 0.75), (-2.2, r - 0.1), (2.2, r - 0.1), (3.6, r - 0.75)):
            for dt in (-1.25, 1.25):
                for inner in (1.0, 0.0):
                    ang = a + dt / r
                    pts.append((u, (rr - inner) * math.cos(ang), (rr - inner) * math.sin(ang)))
        parts.append(hull(f"bar{i}", pts, m["rubber"], 0.2))
    half = [(0.0, -3.0), (1.3, -3.0), (1.5, -2.1), (4.0, -1.8), (4.9, -3.0), (5.7, -3.3), (5.8, -2.8), (5.3, -2.2)]
    parts.append(lathe("rim", half + [(rr, -x) for rr, x in reversed(half)], m["white"], 28))
    for side in (-1, 1):
        for i in range(6):
            a = 2 * math.pi * i / 6
            parts.append(cylinder(f"bolt{side}{i}", (side * 2.1, math.cos(a) * 2.9, math.sin(a) * 2.9), 0.4, 0.8, m["engine"], axis="x", segments=6,
                                  bevel=0))
        parts.append(cylinder(f"valve{side}", (side * 3.0, 5.0, 0), 0.2, 1.4, m["engine"], axis="x", segments=6, bevel=0))
    return parts


def build_engine_v16(m):
    """What a V16 adds (in the vehicle's space, over the body): a second, shorter stack ahead of each of the two on its casing,
    tied to it by a clamp, a balance pipe across behind the wheelhouse, and a charge cooler on the deck against each wall with its pipes."""
    parts = []
    add = parts.append
    (x0, y0, z0), (x1, y1, z1) = CABIN
    ex = EXHAUST_END[0]
    z = STACK_Z + 6.4
    for side in (-1, 1):
        x = side * ex
        add(cylinder(f"twin_foot{side}", (x, y0 + 10.0, z), 1.9, 1.2, m["steel"], axis="y", segments=12, bevel=0.2))
        add(tube(f"twin_stack{side}", [(x, y0 + 9.5, z), (x, 44.0, z), (x, 46.5, z - 1.4)], 1.25, m["engine"], sides=12))
        add(cylinder(f"twin_shield{side}", (x, 31, z), 1.7, 9, m["steel2"], axis="y", segments=14, bevel=0.2))
        for k, y in enumerate((27.5, 34.5)):
            add(torus(f"twin_band{side}{k}", (x, y, z), 1.75, 0.18, m["engine"], axis="y", segments=14))
        add(box(f"twin_clamp{side}", (x - 0.5, 39.6, STACK_Z), (x + 0.5, 40.6, z), m["steel"], 0.1))
        wx0, wx1 = sorted((side * x1, side * (ex - 1.0)))
        add(box(f"twin_bracket{side}", (wx0, 36.0, z - 0.4), (wx1, 37.0, z + 0.4), m["steel"], 0.1))
        # The charge cooler: a finned box on the deck against the wall ahead of the casing, piped back into it.
        a, b = sorted((side * (x1 + 0.2), side * (x1 + 3.4)))
        add(box(f"cooler{side}", (a, y0, STACK_Z + 10.5), (b, y0 + 8.5, STACK_Z + 22), m["white"], 0.25))
        slats(add, f"cooler_fins{side}", "x", side * (x1 + 3.4), side, STACK_Z + 11.5, STACK_Z + 21, y0 + 1.2, y0 + 7.6, m["steel"], 0.9)
        px = side * (x1 + 1.8)
        add(tube(f"cooler_pipe{side}a", [(px, y0 + 8.5, STACK_Z + 12.5), (px, y0 + 11.5, STACK_Z + 12.5), (px, y0 + 11.5, STACK_Z + 8.0),
                                         (px, y0 + 9.4, STACK_Z + 8.0)], 0.55, m["yellow"], sides=8))
        add(tube(f"cooler_pipe{side}b", [(px, y0 + 8.5, STACK_Z + 19.5), (px, y0 + 13.0, STACK_Z + 19.5), (px, y0 + 13.0, STACK_Z + 9.2)], 0.4,
                 m["engine"], sides=8))
    add(tube("twin_balance", [(-ex, 34.8, STACK_Z - 1.6), (-ex, 34.8, STACK_Z - 3.2), (ex, 34.8, STACK_Z - 3.2), (ex, 34.8, STACK_Z - 1.6)], 0.6,
             m["engine"], sides=8))
    return parts


def build_engine_v20(m):
    """What a V20 adds (in the vehicle's space, over the body): a funnel casing round each stack from its engine casing up to
    under the stack's turned tip (the tips stay open: the smoke's outlets), banded, with a painted ring and a cowl, an air filter drum on
    each casing and a cowl ventilator on the deck against each wall."""
    parts = []
    add = parts.append
    (x0, y0, z0), (x1, y1, z1) = CABIN
    ex = EXHAUST_END[0]
    for side in (-1, 1):
        x = side * ex
        fa, fb = x - 3.4, x + 3.4
        za, zb = STACK_Z - 4.2, STACK_Z + 4.2
        add(box(f"funnel{side}", (fa, y0 + 9.5, za), (fb, 51.5, zb), m["white"], 1.3))
        add(box(f"funnel_base{side}", (fa - 0.4, y0 + 9.5, za - 0.4), (fb + 0.4, y0 + 11.5, zb + 0.4), m["steel"], 0.6))
        add(box(f"funnel_ring{side}", (fa - 0.12, 43.0, za - 0.12), (fb + 0.12, 48.0, zb + 0.12), m["paint2"], 1.3))
        add(box(f"funnel_cowl{side}", (fa - 0.5, 50.8, za - 0.5), (fb + 0.5, 52.2, zb + 0.5), m["engine"], 0.5))
        for k, y in enumerate((24.15, 33.0)):   # clear of the stack's wall bracket at 24
            add(box(f"funnel_band{side}{k}", (fa - 0.15, y, za - 0.15), (fb + 0.15, y + 0.7, zb + 0.15), m["steel"], 0.2))
        slats(add, f"funnel_louvre{side}", "x", fb if side > 0 else fa, side, STACK_Z - 2.6, STACK_Z + 2.6, 13.0 + y0, 19.0 + y0, m["steel"], 1.1)
        for k, y in enumerate((30.0, 38.0)):
            add(tube(f"funnel_rung{side}{k}", [(x - 1.2, y, za - 0.1), (x - 1.2, y, za - 0.8), (x + 1.2, y, za - 0.8), (x + 1.2, y, za - 0.1)], 0.14,
                     m["engine"], sides=6))
        # The air filter: a drum on a neck on the casing's top ahead of the funnel, under a cap.
        fz = STACK_Z + 6.6
        add(cylinder(f"filter_neck{side}", (side * 19.0, y0 + 10.2, fz), 0.9, 1.6, m["engine"], axis="y", segments=10, bevel=0.1))
        add(cylinder(f"filter{side}", (side * 19.0, y0 + 13.4, fz), 2.1, 5.0, m["yellow"], axis="y", segments=16, bevel=0.3))
        for k, y in enumerate((y0 + 12.0, y0 + 14.8)):
            add(torus(f"filter_band{side}{k}", (side * 19.0, y, fz), 2.13, 0.16, m["engine"], axis="y", segments=16))
        add(cylinder(f"filter_cap{side}", (side * 19.0, y0 + 16.3, fz), 2.5, 0.7, m["steel"], axis="y", segments=16, bevel=0.2))
        # The ventilator: a pipe up from the deck against the wall, its bell turned ahead.
        vx, vz = side * (x1 + 2.2), STACK_Z + 15
        add(cylinder(f"vent_foot{side}", (vx, y0 + 0.4, vz), 2.0, 0.8, m["steel"], axis="y", segments=12, bevel=0.15))
        add(tube(f"vent{side}", [(vx, y0, vz), (vx, y0 + 12.5, vz), (vx, y0 + 14.2, vz + 1.6)], 1.3, m["white"], sides=12))
        add(lathe_z(f"vent_bell{side}", (vx, y0 + 14.2, vz + 1.2), [(1.3, 0.0), (1.9, 1.6), (2.9, 2.8), (3.05, 2.8), (2.0, 1.4), (1.2, 0.2)],
                    m["paint2"], 16))
    return parts


def build_ramp(m):
    """The ramp's plate, its origin on its inner end's middle, lying flat along -z, RAMP_L long (drawn at its own length): a steel plate
    with chequer plate in its two wheel tracks, side beams with hazard paint, cleats across, stiffeners under it, a toe plate, hinge lugs and the pivot
    roller at its inner end; nothing of it rises more than 0.6 over its surface, so stowed under the deck's planks it stays hidden."""
    half = RAMP_W / 2
    parts = [box("plate", (-half, -1.5, -RAMP_L + 5), (half, 0, 0), m["steel"], 0.3)]
    parts.append(hull("toe", [(x, y, z) for x in (-half, half) for (y, z) in ((0, -RAMP_L + 5), (-1.5, -RAMP_L + 5), (-1.1, -RAMP_L), (-1.5, -RAMP_L))],
                      m["steel"], 0.1))
    # Tread plate only in the two wheel tracks (the texture is dark: over the whole plate it read as a black slab), light sheet between.
    for i, x in enumerate((-29.0, 29.0)):
        parts.append(box(f"tread{i}", (x - 9, 0, -RAMP_L + 6), (x + 9, 0.08, -2), m["plate"], 0))
    parts.append(box("tread_mid", (-18.5, 0, -RAMP_L + 6), (18.5, 0.06, -2), m["white"], 0))
    for side in (-1, 1):
        parts.append(box(f"beam{side}", (side * half - 1.2, -2.5, -RAMP_L + 4), (side * half + 1.2, 0.6, -0.1), m["paint"], 0.3))
        for i in range(8):
            z = -8 - 17 * i
            parts.append(box(f"mark{side}{i}", (side * half - 1.25, 0.6, z - 4), (side * half + 1.25, 0.68, z + 4), m["yellow"], 0))
    for i, x in enumerate((-36.0, -18.0, 0.0, 18.0, 36.0)):
        parts.append(box(f"stiff{i}", (x - 1.0, -2.5, -RAMP_L + 8), (x + 1.0, -1.5, -2), m["engine"], 0.1))
    for i in range(int((RAMP_L - 12) // 8) + 1):
        z = -6 - 8 * i
        parts.append(box(f"cleat{i}", (-half + 1.5, 0, z - 0.5), (half - 1.5, 0.6, z + 0.5), m["steel"], 0.1))
    parts.append(cylinder("roller", (0, -1.0, -0.6), 1.0, RAMP_W - 3, m["engine"], axis="x", segments=12))
    for i, x in enumerate((-40.0, -20.0, 20.0, 40.0)):
        parts.append(box(f"lug{i}", (x - 1.2, -2.3, -3.0), (x + 1.2, 0.3, 0.6), m["engine"], 0.2))
    return parts


def build_gate(m):
    """The stern gate, its origin at its bottom's middle, standing up: a steel frame round mismatched rusted sheets with ribs, as the
    bulwark's, diagonal braces on its outer face, lifting eyes on its top."""
    half = RAMP_W / 2
    parts = []
    mats = (m["paint2"], m["paint"], m["steel2"], m["paint2"], m["yellow"], m["paint"], m["white"], m["paint2"])
    bays = len(mats)
    step = (RAMP_W - 2.0) / bays
    for i, mat in enumerate(mats):
        x0, x1 = -half + 1.0 + i * step, -half + 1.0 + (i + 1) * step
        parts.append(box(f"gate_sheet{i}", (x0 + 0.5, 0.6, -0.35), (x1 - 0.5, GATE_H - 0.6, 0.35), mat, 0))
        for k in range(3):
            x = x0 + step * (k + 0.5) / 3
            parts.append(box(f"gate_rib{i}{k}", (x - 0.35, 1.0, -0.65), (x + 0.35, GATE_H - 1.0, -0.35), mat, 0))
        if i % 2 == 0:
            a, b = ((x0 + 0.8, 1.2), (x1 - 0.8, GATE_H - 1.2)) if i % 4 == 0 else ((x0 + 0.8, GATE_H - 1.2), (x1 - 0.8, 1.2))
            parts.append(tube(f"gate_brace{i}", [(a[0], a[1], -0.85), (b[0], b[1], -0.85)], 0.3, m["engine"], sides=6))
    parts.append(box("gate_top", (-half, GATE_H - 0.9, -GATE_T / 2), (half, GATE_H, GATE_T / 2), m["steel"], 0.15))
    parts.append(box("gate_bottom", (-half, 0, -GATE_T / 2), (half, 0.9, GATE_T / 2), m["steel"], 0.15))
    for i in range(bays + 1):
        x = -half + 1.0 + i * step
        parts.append(box(f"gate_post{i}", (x - 0.6, 0.9, -GATE_T / 2), (x + 0.6, GATE_H - 0.9, GATE_T / 2), m["steel"], 0.15))
    for i, x in enumerate((-30.0, 30.0)):
        parts.append(box(f"gate_hazard{i}", (x - 8, 3.5, -1.08), (x + 8, 8.0, -0.95), m["yellow"], 0))
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------

# Where the armour stands on the body: the hull's sides out of their sheets, the pockets' outer bulwarks and the bow's out of their sheets'
# outermost points, the wheelhouse's front and sides out of its belts (all measured on the body).
SIDE_PLATE_X, POCKET_PLATE_X, BOW_FENCE_Z, BOW_PLATE_Z = HALF_X + 0.25, 65.9, 148.75, HALF_Z + 0.25
CAB_FRONT_Z, CAB_SIDE_X = CABIN[1][2] + 0.4, CABIN[1][0] + 0.4
LADDER_Z = (85.0, 95.0)   # the ladder up the left side: left clear


def side_spans(side):
    """The hull side's stretches between the pockets (z0, z1), short of the trays, on side; the left one round the ladder."""
    cuts = [-HALF_Z + 1] + [c for a in sorted(AXLES) for c in (a - POCKET_HALF_Z - 0.5, a + POCKET_HALF_Z + 0.5)] + [HALF_Z - 1]
    spans = [(cuts[i], cuts[i + 1]) for i in range(0, len(cuts), 2)]
    if side < 0:
        spans = [p for a, b in spans for p in (((a, LADDER_Z[0]), (LADDER_Z[1], b)) if a < LADDER_Z[0] < b else ((a, b),))]
    return spans


def build_armour(m, tier):
    """The armour of tier (armourkit), on the bulwark's outside between the pockets (hung over the hull's top edge), the pockets' outer bulwarks (under their tops: the guns fire over them), the bow and the wheelhouse; the deck, the ramp, the
    gate, the stern, the wheels, the lamps and the ladder stay clear. The scrap plates are a guard of odd bars over the radiator, sheets on
    the bow's left, a few of the bulwark's stretches, two pockets and the wheelhouse's front windows' lower half; the armour plates guard the
    radiator with louvres and cover the bow either side of the lamps, the bow's bulwark, every stretch of the side bulwarks and every pocket,
    and the wheelhouse's front (a slit before the driver) and the front of its sides."""
    parts = []
    add = parts.append
    scrap = tier == "scrap"
    ak.grille(add, m, tier, "grille", ak.rect("z", HALF_Z + 1.25, (-16.4, -0.8), (16.4, 7.9)), "+z", 5 if scrap else 6, gap=0.1)
    # The bow either side of the grille, clear of the lamps' brackets.
    for side in (-1,) if scrap else (-1, 1):
        for k, (a, b, y0) in enumerate(((19.2, 36.8, -0.4), (43.2, 49.0, 0.6))):
            x0, x1 = sorted((side * a, side * b))
            ak.panel(add, m, tier, f"bow{side}_{k}", ak.rect("z", BOW_PLATE_Z, (x0, y0), (x1, 9.2)), "+z")
    # The bulwark's outside between the pockets, hung over the hull's top edge (its sheets stand in from the hull's side); long sections, or
    # the bolts would be too many for one mesh.
    top = 17.0 if scrap else 19.0
    for side in (-1, 1):
        x, out = side * SIDE_PLATE_X, "+x" if side > 0 else "-x"
        for z0, z1 in side_spans(side):
            if scrap and (side, round((z0 + z1) / 2)) not in ((1, 30), (1, 143), (-1, -90), (-1, -30)):
                continue
            ak.panel(add, m, tier, f"side{side}_{z0:.0f}", ak.rect("x", x, (DECK - 3.0, z0), (top, z1)), out, seams=13.0)
    # The pockets' outer bulwarks, from the deck to under their tops; the scrap plates on two of them. Their bolts are a submesh of their
    # own (a copy of the bolts' material): one would hold more vertices than 16-bit indices reach.
    m = dict(m, bolt=m["bolt_pockets"])
    for side in (-1, 1):
        x, out = side * POCKET_PLATE_X, "+x" if side > 0 else "-x"
        for z in AXLES:
            if scrap and (side, z) not in ((1, 60.0), (-1, -60.0)):
                continue
            ak.panel(add, m, tier, f"pocket{side}_{z:.0f}", ak.rect("x", x, (DECK + 0.3, z - POCKET_HALF_Z + 0.5), (top, z + POCKET_HALF_Z - 0.5)), out,
                     seams=17.0)
    m = dict(m, bolt=m["bolt_front"])
    if not scrap:
        # The bow's bulwark, lower before the wheelhouse.
        for k, (x0, x1, height) in enumerate(((-FENCE_X, -18.5, 20.0), (-18.0, 18.0, 16.5), (18.5, FENCE_X, 20.0))):
            ak.panel(add, m, tier, f"bow_fence{k}", ak.rect("z", BOW_FENCE_Z, (x0, DECK + 0.3), (x1, height)), "+z")
    # The wheelhouse's front over its windows (its lower half in scrap), a slit before the driver; the front of its sides.
    (cx0, _, _), (cx1, _, _) = CABIN
    sill = CABIN[0][1] + 11.0
    if scrap:
        ak.panel(add, m, tier, "cab_front", ak.rect("z", CAB_FRONT_Z, (cx0 - 0.2, sill - 0.2), (cx1 + 0.2, sill + 6.0)), "+z")
        ak.panel(add, m, tier, "cab_side", ak.rect("x", -CAB_SIDE_X, (sill - 0.2, 137.0), (sill + 6.0, CABIN[1][2] + 0.3)), "-x")
        return parts
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.05, side * (cx1 + 1.1)))
        ak.panel(add, m, tier, f"cab_front{side}", ak.rect("z", CAB_FRONT_Z, (x0, sill - 0.2), (x1, sill + 12.2)), "+z",
                 slit=((side * 7.5, sill + 6.0, CAB_FRONT_Z), 5.0))
        ak.panel(add, m, tier, f"cab_side{side}", ak.rect("x", side * CAB_SIDE_X, (sill - 0.2, 136.0), (sill + 12.2, CABIN[1][2] + 0.3)),
                 "+x" if side > 0 else "-x", slit=((side * CAB_SIDE_X, sill + 6.0, 141.0), 4.0))
    return parts


def render_preview(path, body, wheel, offroad, balloon, twin, ship, ramp, gate, armour):
    """EEVEE renders, the tints shown, the wheels placed, the ramp lowered at 15 degrees with the gate sunk: the stock machine's front
    and rear three-quarters and side, its wheelhouse from ahead and from behind, a wheel under its pocket and the bow; then the balloon
    tyres with a V20's parts, and a V16's; the off-road tyres under their pocket; the scrap plates on the stock machine, the armour
    plates on the off-road tyres (each from the front and rear three-quarters, the side, the wheelhouse and the bow from ahead)."""
    ground = WHEEL_Y - 2 - WHEEL_RADIUS
    cam = render_setup(None)
    bpy.ops.mesh.primitive_plane_add(size=6000, location=B((0, ground, 0)))
    wheels = []
    for z in AXLES:
        for x in (-WHEEL_X, WHEEL_X):
            w = wheel.copy()
            bpy.context.collection.objects.link(w)
            w.location = B((x, WHEEL_Y - 2, z))
            wheels.append(w)
    for ob in (wheel, offroad, balloon):
        ob.location = B((0, -400, 0))
    twin.hide_render = ship.hide_render = True
    for ob in armour.values():
        ob.hide_render = True
    ramp.location = B((0, RAMP_Y, -HALF_Z))
    ramp.rotation_euler = (-0.26, 0, 0)
    gate.location = B((0, RAMP_Y - 16, -HALF_Z - GATE_T / 2))
    whole = [("", (210, 120, 290)), ("-rear", (-230, 130, -330)), ("-side", (-330, 30, 20))]
    render(cam, path, whole, target=(0, 0, -20))
    render(cam, path, [("-cabin", (62, 62, 205))], target=(0, 30, 128))
    render(cam, path, [("-cabin-rear", (-55, 58, 52))], target=(0, 28, 118))
    render(cam, path, [("-wheel", (128, 6, 100))], target=(54, -4, 50))
    render(cam, path, [("-bow", (70, 6, 235))], target=(0, 6, 150))
    render(cam, path, [("-ramp", (-70, 60, -230))], target=(0, 0, -200))
    twin.hide_render = False
    render(cam, path, [("-twin", (-62, 62, 52))], target=(0, 30, 118))
    twin.hide_render, ship.hide_render = True, False
    for w in wheels:
        w.data = balloon.data
    render(cam, path, [("-ship", (-62, 62, 52))], target=(0, 30, 118))
    render(cam, path, [("-ship-front", (150, 70, 250))], target=(20, 5, 90))
    render(cam, path, [("-balloon", (128, 6, 100))], target=(54, -4, 50))
    ship.hide_render = True
    for w in wheels:
        w.data = offroad.data
    render(cam, path, [("-offroad", (128, 6, 100))], target=(54, -4, 50))
    for tier, tyres in (("scrap", wheel), ("plates", offroad)):
        for w in wheels:
            w.data = tyres.data
        for name, ob in armour.items():
            ob.hide_render = name != tier
        render(cam, path, [(f"-{tier}{suffix}", eye) for suffix, eye in whole], target=(0, 0, -20))
        render(cam, path, [(f"-{tier}-cabin", (62, 62, 205))], target=(0, 30, 128))
        render(cam, path, [(f"-{tier}-bow", (90, 25, 260))], target=(0, 6, 140))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    # The game's building textures (with normal maps), tiled at a plausible size: red-painted sheet for the paint, weathered panels for the
    # steel and the dark parts, riveted plating for the hull under its sheets, light plates tinted to worn boards for the deck, chequer
    # plate, cloth; the tyres, the leather and the lamps' glass are the mod's own.
    m = {
        "paint": tiled_material("Paint", "horange1-cropped.dds", 20, "horange1-cropped_n.dds", rough=0.7, tint=(0.8, 0.7, 0.66)),
        "steel": tiled_material("Steel", "basicGate.dds", 20, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "wood": tiled_material("Deck", "ConcretePlates0097_23_M.dds", 40, "ConcretePlates0097_23_M_n.dds", rough=0.7, tint=(0.62, 0.56, 0.48)),
        "engine": tiled_material("Dark", "basicGate.dds", 15, "basicGate_n.dds", rough=0.5, metal=0.5, tint=(0.45, 0.45, 0.45)),
        "paint2": tiled_material("Paint2", "redpaintrust.dds", 20, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.42, 0.34)),
        "yellow": tiled_material("Yellow", "Severe_C_25.dds", 20, "Severe_C_25_n.dds", rough=0.7, tint=(0.8, 0.75, 0.68)),
        "steel2": tiled_material("Steel2", "Corrosion_C_12.dds", 20, "Corrosion_C_12_n.dds", rough=0.6, metal=0.5, tint=(0.7, 0.7, 0.7)),
        "plating": tiled_material("Plating", "metalplates01.dds", 40, "metalplates01_n.dds", rough=0.7, metal=0.3, tint=(0.5, 0.46, 0.44)),
        "white": tiled_material("White", "Scratch_C_13.dds", 40, "Scratch_C_13_n.dds", rough=0.7, metal=0.3, tint=(0.8, 0.8, 0.76)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 4, rough=0.5, metal=0.6, tint=(1.0, 1.0, 0.96)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.66, 0.6, 0.48)),
        "flag": tiled_material("Flag", "Tiling_Cloth_diffuse.dds", 10, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.75, 0.3, 0.22)),
        "rubber": tiled_material("Rubber", "rubber.png", 8, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "leather": tiled_material("Leather", "leather.png", 8, own=True, rough=0.8),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False),
        "amber": tiled_material("Amber", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.7, 0.3)),
        "tail": tiled_material("Tail", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.25, 0.18)),
    }
    m["dark"] = m["engine"]   # boatkit's name for it
    m.update(ak.materials())
    for name in ("bolt_pockets", "bolt_front"):
        m[name] = m["bolt"].copy()
        m[name].name = "Armour" + "".join(w.title() for w in name.split("_"))
    body = join("body", build_hull(m, random.Random(11)) + build_bow(m) + build_pockets(m) + build_gear(m) + build_fence(m) + build_cabin(m))
    wheel = join("wheel", build_wheel(m))
    offroad = join("wheel_offroad", build_wheel_offroad(m))
    balloon = join("wheel_balloon", build_wheel_balloon(m))
    twin = join("engine_v16", build_engine_v16(m))
    ship = join("engine_v20", build_engine_v20(m))
    ramp = join("ramp", build_ramp(m))
    gate = join("gate", build_gate(m))
    armour = {tier: join(f"armour_{tier}", build_armour(m, tier)) for tier in ("scrap", "plates")}
    used = []
    for ob, name in ((body, "madbeep_dromedary_body"), (wheel, "madbeep_dromedary_wheel"), (offroad, "madbeep_dromedary_wheel_offroad"),
                     (balloon, "madbeep_dromedary_wheel_balloon"), (twin, "madbeep_dromedary_engine_v16"), (ship, "madbeep_dromedary_engine_v20"),
                     (ramp, "madbeep_dromedary_ramp"), (gate, "madbeep_dromedary_gate"),
                     *((ob, f"madbeep_dromedary_armour_{tier}") for tier, ob in armour.items())):
        bake_vertex_ao(ob, 4 if FAST else 48)
        used += export_tiled(ob, "MadBeepDromedary", os.path.join(OUT_DIR, name + ".mesh"), None if ob in (wheel, offroad, balloon) else grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_dromedary.material"), "MadBeepDromedary", used, OUT_DIR)

    if PICTURE:
        picture([body], PICTURE, [placed(gate, (0, RAMP_Y, -HALF_Z - GATE_T / 2))]
                + [placed(wheel, (x, WHEEL_Y - 2, z)) for z in AXLES for x in (-WHEEL_X, WHEEL_X)],
                beneath=[suspension_frame([(z, WHEEL_X - WHEEL_WIDTH / 2, WHEEL_Y) for z in AXLES])])

    if PREVIEW:
        show_tints({mat.name: mat for mat in m.values()})
        render_preview(PREVIEW, body, wheel, offroad, balloon, twin, ship, ramp, gate, armour)


main()
