"""Builds the Firefly in Blender (headless) and writes the game meshes: a utility helicopter cobbled together from scrap on the lines of
the single-rotor troop carrier of the 1960s: a blunt dark nose under bare windshield frames (no glass anywhere), two seats in front, an
open cabin behind them with a sling bench across its back wall and no doors, a V12 in the open on the back behind the rotor's gearbox, a
long tapering tail boom with a swept fin and a small rotor at its top, two skids on arched cross tubes. A two-bladed rotor with a
stabiliser bar. The skin is mismatched sheet, patched and riveted.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_firefly.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Fly is (blendkit's tiled export): only the game's building textures and their normal maps, tiled, ambient occlusion and
grime in the vertex colours. Writes madbeep_firefly_body.mesh, madbeep_firefly_rotor.mesh, madbeep_firefly_rotor_long.mesh,
madbeep_firefly_tailrotor.mesh, the attachments' meshes (madbeep_firefly_turret_left.mesh, madbeep_firefly_turret_right.mesh,
madbeep_firefly_cargo.mesh), the armour's madbeep_firefly_armour_scrap.mesh, madbeep_firefly_armour_plates.mesh and
madbeep_firefly_armour_heavy.mesh (armourkit's three tiers) and madbeep_firefly.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the middle of the physics
box of the cabin, 24 by 18 by 60): the ground at rest at GROUND_Y, the main rotor's hub at ROTOR_HUB, the tail rotor's at TAIL_HUB (its
disc on the left of the fin). SEATS are the seats' places as the game has them (a sitting character's feet; its hips 4.5 above and 1.5
ahead): the space of each is kept clear (checked on every build, as are the rotors' discs and the ground). Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, tiled_material, torus,
                      tube, write_tiled_materials)
import armourkit as ak  # noqa: E402

GROUND_Y = -15.0
ROTOR_HUB, ROTOR_RADIUS, ROTOR_RADIUS_LONG = (0.0, 20.0, -4.0), 67.0, 73.0
CONE = math.radians(2.2)
TAIL_HUB, TAIL_RADIUS = (2.8, 22.0, -99.5), 12.0
# The cabin: half its width, the floor's top, the belly, the ceiling, the roof's top; its back wall, the door posts behind the front
# seats, the windshield's foot and the nose's tip (z).
HALF, FLOOR, BELLY, CEIL, ROOF = 12.0, -8.0, -9.4, 7.6, 8.6
WALL, POST, COWL, NOSE = -12.0, 10.0, 23.0, 31.0
# The skids' tubes: their x, their middle's y, and the cross tubes' z.
SKID_X, SKID_Y, CROSS = 13.5, -14.5, (10.0, -11.0)
# The seats (MadBeepMod): the two in front, the bench's three, and the gunners' beside the cabin's open sides.
FRONT_SEATS = ((-6.0, FLOOR, 12.5), (6.0, FLOOR, 12.5))
BENCH_SEATS = ((-7.0, FLOOR, -9.5), (0.0, FLOOR, -9.5), (7.0, FLOOR, -9.5))
GUNNER_X, GUNNER_Z = 9.0, 1.5
# A turret's foot (MadBeepMod's turret seats), on a pylon outside the cabin's open side.
TURRET_X, TURRET_Y, TURRET_Z = 19.0, FLOOR, 3.0
# The exhausts' open ends (one a bank) and the way the left one points (MadBeepMod's exhaust outlets).
EXHAUST_END, EXHAUST_DIR = (4.6, 11.4, -33.0), (0.25, 0.35, -1.0)
# The lamp under the nose (MadBeepMod's light).
LAMP = (0.0, -10.6, 25.5)
SEAT_PARTS = ("seat", "cushion", "stick", "pedal", "floor", "lever", "console", "screen_wire")
R_MAIN, R_LIGHT = 0.4, 0.26


def pipe(name, points, radius, mat, res=2):
    """A tube with res rings of its round (0: four-sided, for wires and thin rods)."""
    ob = tube(name, points, radius, mat)
    ob.data.bevel_resolution = res
    return ob


def wire(name, a, b, mat):
    return pipe(name, [a, b], 0.07, mat, 0)


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def plate(add, name, lo, hi, mat, axis):
    """A scrap plate from game corners lo..hi riveted on, a rivet near each corner on its face across axis ("x", "y" or "z")."""
    add(box(name, lo, hi, mat, 0.04))
    k = "xyz".index(axis)
    face = hi[k] if hi[k] >= 0 else lo[k]
    others = [i for i in range(3) if i != k]
    for n, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = [0.0, 0.0, 0.0]
        p[k] = face
        for i, pick in zip(others, (a, b)):
            p[i] = lo[i] + 0.5 if pick == 0 else hi[i] - 0.5
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.16, 0.16, mat, axis=axis, segments=6, bevel=0.0))


def ring(w, y0, y1, c):
    """A fuselage section: a rectangle of half width w from y0 to y1, its corners cut by c."""
    return [(-w + c, y0), (w - c, y0), (w, y0 + c), (w, y1 - c), (w - c, y1), (-w + c, y1), (-w, y1 - c), (-w, y0 + c)]


def loft(add, name, sections, mats, bevel=0.12):
    """A skin over sections (z, ring): one sheet between each two, of mats in turn (a seam where they meet)."""
    for i in range(len(sections) - 1):
        (z0, r0), (z1, r1) = sections[i], sections[i + 1]
        add(hull(f"{name}{i}", [(x, y, z0) for x, y in r0] + [(x, y, z1) for x, y in r1], mats[i % len(mats)], bevel))


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    cabin(m, add)
    nose(m, add)
    rear(m, add)
    tail(m, add)
    engine(m, add)
    mast(m, add)
    skids(m, add)
    cockpit(m, add)
    bench(m, add)
    return parts


def cabin(m, add):
    """The cabin's shell: a chequer floor on the belly's skin, the roof, the back wall, a post either side behind the front seats, a low
    door of another sheet beside each front seat under an open window, a panel with a bare window frame at the back of each open side,
    and the windshield's frames."""
    add(box("belly", (-HALF, BELLY, WALL - 1), (HALF, FLOOR - 0.3, COWL), m["olive"], 0.3))
    add(box("floor", (-HALF + 0.2, FLOOR - 0.3, WALL - 0.05), (HALF - 0.2, FLOOR, COWL - 0.4), m["plate"], 0.04))
    add(box("roof", (-HALF, CEIL, WALL - 1), (HALF, ROOF, 17.0), m["olive"], 0.35))
    plate(add, "roof_patch0", (-10.5, ROOF - 0.05, 4.0), (-3.0, ROOF + 0.1, 13.5), m["salvage"], "y")
    plate(add, "roof_patch1", (4.5, ROOF - 0.05, -8.0), (11.0, ROOF + 0.1, 1.0), m["patch"], "y")
    add(box("backwall", (-HALF + 0.15, BELLY + 0.15, WALL - 0.8), (HALF - 0.15, ROOF - 0.15, WALL), m["salvage"], 0.1))
    for side in (-1, 1):
        left = side > 0

        def across(inner, proud):
            """A side member's x from inner to proud outside the belly's and the roof's flanks (flush, they would share their plane)."""
            return sorted((side * inner, side * (HALF + proud)))

        # The posts stand proud of the sheets, the sheets of the belly.
        (x0, x1), (p0, p1), (q0, q1) = across(HALF - 0.6, 0.06), across(HALF - 0.8, 0.12), across(HALF - 0.7, 0.12)
        add(box(f"post{side}", (p0, BELLY + 0.12, POST - 0.7), (p1, ROOF - 0.06, POST + 0.7), m["rust"], 0.1))
        # The front door's lower half, of another machine's sheet on the left.
        add(box(f"door{side}", (x0, BELLY + 0.2, POST + 0.7), (x1, -2.4, COWL - 0.05), m["paint" if left else "olive"], 0.15))
        add(pipe(f"door_rail{side}", [(side * (HALF - 0.4), -2.3, POST + 0.7), (side * (HALF - 0.4), -2.3, COWL)], 0.3, m["steel"]))
        plate(add, f"door_patch{side}", (min(side * HALF, side * (HALF + 0.12)), -8.6, 12.5 + 2 * left),
              (max(side * HALF, side * (HALF + 0.12)), -4.8, 17.5 + 2 * left), m["rust" if left else "patch"], "x")
        # The panel at the back of the open side, a bare window frame in it.
        add(box(f"quarter_low{side}", (x0, BELLY + 0.2, WALL), (x1, -1.0, -6.4), m["olive" if left else "salvage"], 0.12))
        add(box(f"quarter_top{side}", (x0, 5.0, WALL), (x1, CEIL, -6.4), m["olive"], 0.12))
        add(box(f"quarter_post{side}", (q0, BELLY + 0.12, -7.0), (q1, ROOF - 0.06, -6.2), m["rust"], 0.08))
        # The roof's edge over the open side: the rail a door once ran on.
        add(pipe(f"roof_rail{side}", [(side * (HALF + 0.1), CEIL - 0.1, WALL), (side * (HALF + 0.1), CEIL - 0.1, POST + 0.6)], 0.28, m["dark"]))
        # A grab strap's bar under the roof, inside the opening.
        add(pipe(f"grab{side}", [(side * (HALF - 1.5), CEIL - 0.9, -5.0), (side * (HALF - 1.5), CEIL - 0.9, 8.5)], 0.14, m["steel"], 1))
        for z in (-5.0, 8.5):
            add(pipe(f"grab_end{side}{z}", [(side * (HALF - 1.5), CEIL - 0.9, z), (side * (HALF - 1.5), CEIL, z)], 0.14, m["steel"], 1))
        # The windshield's corner post, from the door's front up and back to the roof.
        add(pipe(f"screen_post{side}", [(side * (HALF - 0.45), -2.3, COWL - 0.1), (side * (HALF - 0.45), ROOF - 0.5, 17.0)], 0.42, m["rust" if left else "steel"]))
    add(pipe("screen_top", [(-HALF + 0.45, ROOF - 0.5, 17.0), (HALF - 0.45, ROOF - 0.5, 17.0)], 0.4, m["steel"]))
    add(pipe("screen_foot", [(-HALF + 0.45, -1.3, COWL + 0.1), (HALF - 0.45, -1.3, COWL + 0.1)], 0.36, m["rust"]))
    add(pipe("screen_mid", [(0.0, -1.3, COWL + 0.1), (0.0, ROOF - 0.5, 17.0)], 0.36, m["dark"]))
    # A bar across each empty pane, wired on where the glass was.
    add(wire("screen_wire0", (-HALF + 0.5, 3.2, 20.2), (0.0, 3.6, 19.95), m["dark"]))
    add(wire("screen_wire1", (HALF - 0.5, 3.6, 19.95), (0.0, 3.2, 20.2), m["dark"]))
    # The quilted lining of the back wall over the bench.
    add(box("quilt", (-10.8, -2.6, WALL), (10.8, 6.6, WALL + 0.18), m["tarp"], 0.0))
    plate(add, "wall_patch", (2.0, 0.5, WALL + 0.15), (7.5, 4.5, WALL + 0.3), m["canvas"], "z")


def nose(m, add):
    """The nose: a blunt cap of dark sheet ahead of the windshield's foot, a hood over the instrument panel, the lamp under it, a bent
    rod of an aerial on its tip."""
    sections = [(COWL - 0.4, ring(HALF, BELLY, -1.3, 1.6)), (27.5, ring(10.2, -9.1, -2.0, 2.2)), (NOSE, ring(5.5, -7.8, -3.4, 1.6))]
    loft(add, "nose", sections, (m["olive"], m["dark"]), 0.35)
    add(box("nose_band", (-HALF - 0.1, BELLY - 0.1, COWL - 0.9), (HALF + 0.1, -1.2, COWL - 0.3), m["rust"], 0.08))
    add(box("hood", (-9.5, -1.4, 21.0), (9.5, 0.2, COWL + 0.3), m["dark"], 0.3))
    add(box("panel", (-8.5, -5.2, 21.7), (8.5, -1.3, 22.65), m["dark"], 0.1))
    for i, (x, y, r) in enumerate(((-6.6, -2.7, 0.75), (-4.8, -2.7, 0.75), (-6.6, -4.2, 0.55), (-4.8, -4.2, 0.55), (-2.6, -3.2, 0.9),
                                   (5.0, -2.8, 0.75), (6.9, -2.8, 0.6), (5.9, -4.3, 0.55))):
        add(cylinder(f"gauge{i}", (x, y, 21.66), r, 0.16, m["steel" if i % 3 else "patch"], axis="z", segments=10, bevel=0.0))
    plate(add, "panel_patch", (0.4, -4.8, 21.56), (3.4, -2.0, 21.72), m["rust"], "z")
    # The lamp in a bucket under the nose, on a strap.
    lx, ly, lz = LAMP
    add(cylinder("lamp", (lx, ly, lz - 0.9), 1.3, 1.8, m["dark"], axis="z", segments=14, bevel=0.2))
    add(cylinder("lamp_face", (lx, ly, lz + 0.02), 1.05, 0.12, m["steel"], axis="z", segments=14, bevel=0.0))
    add(box("lamp_strap", (lx - 0.4, ly + 1.0, lz - 1.5), (lx + 0.4, BELLY + 0.3, lz - 0.5), m["rust"], 0.0))
    add(pipe("aerial", [(2.2, -3.6, NOSE - 1.2), (2.2, -1.0, NOSE + 0.6), (2.6, 3.6, NOSE + 1.6)], 0.09, m["dark"], 0))


def rear(m, add):
    """The fuselage behind the cabin, drawn in to the tail boom's root; the boom, its seams banded; a strut either side from the
    fuselage's flank to the boom (it broke once); the tail rotor's shaft in bearings along its top."""
    sections = [(WALL - 1, ring(HALF, BELLY, ROOF, 1.6)), (-22.0, ring(8.6, -6.6, 8.2, 1.6)), (-32.0, ring(3.4, 0.4, 7.2, 1.0)),
                (-62.0, ring(2.5, 3.2, 7.7, 0.8)), (-93.0, ring(1.5, 5.4, 8.2, 0.5))]
    loft(add, "skin", sections, (m["olive"], m["salvage"], m["olive"], m["salvage"]), 0.15)
    add(box("boom_band0", (-3.55, 0.3, -32.5), (3.55, 7.35, -31.5), m["rust"], 0.1))
    add(box("boom_band1", (-2.65, 3.1, -62.4), (2.65, 7.85, -61.6), m["patch"], 0.1))
    add(box("boom_band2", (-1.65, 5.3, -93.2), (1.65, 8.3, -92.4), m["rust"], 0.06))
    plate(add, "boom_patch", (2.75, 3.6, -52.0), (2.95, 6.6, -43.0), m["paint"], "x")
    plate(add, "flank_patch", (-HALF - 0.1, -5.0, -12.9), (-HALF + 0.2, 3.0, -12.2), m["patch"], "x")
    for side in (-1, 1):
        add(pipe(f"boom_strut{side}", [(side * 7.4, -5.6, -21.0), (side * 2.6, 3.4, -57.0)], 0.3, m["steel" if side < 0 else "rust"]))
        add(box(f"strut_foot{side}", (side * 7.6 - 0.5, -6.3, -22.06), (side * 7.6 + 0.5, -4.9, -20.0), m["dark"], 0.1))
    shaft = [(0.0, 8.0, -31.0), (0.0, 8.2, -62.0), (0.0, 8.55, -91.0)]
    add(pipe("tail_shaft", shaft, 0.2, m["steel"], 1))
    for i, t in enumerate((0.05, 0.5, 0.95)):
        p = lerp(shaft[0], shaft[1], t)
        q = lerp(shaft[1], shaft[2], t)
        for j, c in enumerate((p, q)):
            add(box(f"shaft_bearing{i}{j}", (c[0] - 0.5, c[1] - 0.6, c[2] - 0.35), (c[0] + 0.5, c[1] + 0.35, c[2] + 0.35), m["dark"], 0.0))


def fin_edges(y):
    """The fin's leading and trailing edges' z at height y."""
    t = (y - 5.6) / 19.4
    return -84.0 - 13.0 * t, -93.5 - 9.5 * t


def tail(m, add):
    """The tail: a stabiliser either side of the boom (one of another sheet), a swept fin with a patched tip, the tail rotor's gearbox
    at its top on the left with the shaft up its leading edge, and a sprung skid under it."""
    for side in (-1, 1):
        pts = [(side * x, 5.7 + e * t, z) for x, t, z0, z1 in ((2.2, 0.3, -72.5, -64.0), (11.0, 0.16, -71.5, -66.0))
               for z in (z0, z1) for e in (-1, 1)]
        add(hull(f"stabiliser{side}", pts, m["olive" if side < 0 else "paint"], 0.05))
        add(wire(f"stabiliser_wire{side}", (side * 8.5, 5.9, -68.0), (side * 0.6, 12.0, -88.5), m["dark"]))

    def slab(name, y0, y1, half, mat, grow=0.0):
        pts = [(s * half, y, z + e * grow) for y in (y0, y1) for z, e in zip(fin_edges(y), (1, -1)) for s in (-1, 1)]
        add(hull(name, pts, mat, 0.05))

    slab("fin", 5.6, 25.0, 0.55, m["olive"])
    slab("fin_tip", 20.6, 25.1, 0.68, m["patch"], 0.07)
    slab("fin_foot", 5.5, 9.0, 0.72, m["rust"], 0.07)
    hx, hy, hz = TAIL_HUB
    add(box("tail_gearbox", (0.3, hy - 1.0, hz - 1.1), (hx - 0.9, hy + 1.0, hz + 1.1), m["dark"], 0.15))
    add(cylinder("tail_stub", (hx - 0.6, hy, hz), 0.3, 0.7, m["steel"], axis="x", segments=8, bevel=0.0))
    add(pipe("fin_shaft", [(0.0, 8.55, -91.0), (0.7, 9.4, fin_edges(9.4)[0] + 0.3), (0.9, hy, hz + 1.0)], 0.2, m["steel"], 1))
    add(pipe("tail_skid", [(0.0, 5.8, -88.0), (0.0, 1.6, -97.0), (0.0, 1.3, -99.5)], 0.3, m["steel"]))
    add(pipe("tail_skid_stay", [(0.0, 5.6, -92.5), (0.0, 3.2, -93.6)], 0.2, m["rust"]))


def engine(m, add):
    """The V12 in the open on the fuselage's back behind the gearbox: its crankcase on a bed, a bank either side under a valve cover,
    six stubs a bank into a pipe that runs back to EXHAUST_END, an air box between the banks, a cooler across its back."""
    z0, z1 = -27.0, -10.5
    add(box("engine_bed", (-3.2, 7.0, z0 - 1.0), (3.2, 8.5, z1 + 0.5), m["rust"], 0.2))
    add(box("crankcase", (-2.0, 8.4, z0), (2.0, 11.0, z1), m["dark"], 0.3))
    for side in (-1, 1):
        add(hull(f"bank{side}", [(side * x, y, z) for z in (z0 + 0.6, z1 - 0.6) for x, y in ((1.0, 10.9), (2.5, 9.5), (4.5, 11.9), (3.0, 13.2))],
                 m["steel"], 0.15))
        add(hull(f"valve_cover{side}", [(side * x, y, z) for z in (z0 + 0.9, z1 - 0.9) for x, y in ((3.05, 13.3), (4.55, 12.0), (5.0, 12.6), (3.6, 13.8))],
                 m["patch"], 0.12))
        collector = side * 5.3
        for i in range(6):
            z = z0 + 1.9 + i * (z1 - z0 - 3.8) / 5
            add(pipe(f"stub{side}{i}", [(side * 3.9, 11.0, z), (collector, 10.3, z - 0.7)], 0.3, m["rust"], 1))
        ex, ey, ez = side * EXHAUST_END[0], EXHAUST_END[1], EXHAUST_END[2]
        length = math.sqrt(sum(c * c for c in EXHAUST_DIR))
        before = (ex - 2.6 * side * EXHAUST_DIR[0] / length, ey - 2.6 * EXHAUST_DIR[1] / length, ez - 2.6 * EXHAUST_DIR[2] / length)
        # Short of the tip's end: their caps would share a plane.
        add(pipe(f"exhaust{side}", [(collector, 10.3, z1 - 1.6), (collector, 10.3, z0 - 0.5), before, lerp(before, (ex, ey, ez), 0.9)], 0.5,
                 m["rust"]))
        add(pipe(f"exhaust_tip{side}", [lerp(before, (ex, ey, ez), 0.5), (ex, ey, ez)], 0.62, m["dark"]))
    add(box("air_box", (-0.95, 12.0, z0 + 2.5), (0.95, 13.5, z1 - 1.5), m["steel"], 0.2))
    add(cylinder("air_filter", (0.0, 14.0, z1 - 4.0), 1.2, 1.0, m["paint"], axis="y", segments=12, bevel=0.15))
    add(box("cooler", (-4.2, 8.0, z0 - 2.6), (4.2, 12.4, z0 - 1.4), m["dark"], 0.1))
    add(box("cooler_frame", (-4.5, 7.6, z0 - 2.3), (4.5, 12.8, z0 - 1.7), m["rust"], 0.05))
    for side in (-1, 1):
        add(pipe(f"hose{side}", [(side * 3.4, 12.0, z0 - 1.5), (side * 2.6, 12.6, z0 + 0.4), (side * 1.6, 11.2, z0 + 0.8)], 0.26, m["dark"], 1))
    # A drum for more fuel, strapped across the fuselage's back behind the cooler.
    add(cylinder("drum", (0.0, 9.3, -35.5), 2.3, 6.4, m["paint"], axis="x", segments=14, bevel=0.15))
    for x in (-2.0, 2.0):
        add(torus(f"drum_strap{x}", (x, 9.3, -35.5), 2.36, 0.09, m["dark"], axis="x", segments=14))
    add(box("drum_cradle", (-3.0, 6.6, -37.0), (3.0, 7.6, -34.0), m["rust"], 0.1))


def mast(m, add):
    """The rotor's gearbox on the roof under a cowl open at the back, the mast up to just under the hub, the swash plate and its rods,
    and the shaft from the engine."""
    hx, hy, hz = ROTOR_HUB
    base = [(x, ROOF - 0.1, z) for x in (-4.6, 4.6) for z in (-9.6, 3.0)]
    crown = [(x, 12.6, z) for x in (-3.0, 3.0) for z in (-8.6, 0.0)]
    add(hull("cowl", base + crown, m["olive"], 0.3))
    plate(add, "cowl_patch", (-2.4, 12.55, -7.6), (0.6, 12.7, -5.6), m["salvage"], "y")
    for side in (-1, 1):
        add(box(f"cowl_vent{side}", (min(side * 4.2, side * 4.45), 9.6, -7.5), (max(side * 4.2, side * 4.45), 11.6, -2.0), m["dark"], 0.0))
    add(cylinder("engine_shaft", (0.0, 9.8, -10.0), 0.5, 1.4, m["steel"], axis="z", segments=8, bevel=0.0))
    add(cylinder("mast", (hx, (12.4 + hy - 0.75) / 2, hz), 0.6, hy - 0.75 - 12.4, m["steel"], axis="y", segments=10, bevel=0.0))
    add(cylinder("mast_foot", (hx, 12.9, hz), 1.5, 0.8, m["dark"], axis="y", segments=12, bevel=0.1))
    add(cylinder("mast_swash", (hx, 15.6, hz), 1.7, 0.4, m["dark"], axis="y", segments=12, bevel=0.0))
    add(cylinder("mast_collar", (hx, 16.0, hz), 0.95, 0.5, m["rust"], axis="y", segments=10, bevel=0.0))
    for i, (dx, dz) in enumerate(((1.4, 0.0), (-0.7, 1.2), (-0.7, -1.2))):
        add(pipe(f"mast_rod{i}", [(hx + dx, 15.5, hz + dz), (hx + dx * 1.3, 12.7, hz + dz * 1.3)], 0.1, m["steel"], 0))
    add(pipe("mast_scissor", [(hx + 0.9, 16.2, hz), (hx + 1.9, 17.3, hz), (hx + 0.7, 18.4, hz)], 0.12, m["dark"], 0))


def skids(m, add):
    """The landing gear: a skid tube either side, turned up at the front, on two cross tubes arched down from the belly; a step on each
    side's front leg."""
    for side in (-1, 1):
        x = side * SKID_X
        add(pipe(f"skid{side}", [(x, -11.9, 21.0), (x, -13.6, 18.8), (x, SKID_Y, 15.8), (x, SKID_Y, -24.0), (x, SKID_Y + 0.5, -25.6)], 0.5,
                 m["dark" if side < 0 else "rust"]))
        for i, z in enumerate((14.0, -22.0)):
            add(box(f"skid_shoe{side}{i}", (x - 0.75, SKID_Y - 0.48, z - 2.5), (x + 0.75, SKID_Y - 0.2, z + 2.5), m["steel"], 0.0))
        add(box(f"step{side}", (min(x, side * 11.4), -12.0, CROSS[0] + 0.6), (max(x, side * 11.4), -11.75, CROSS[0] + 3.6), m["plate"], 0.0))
    for i, z in enumerate(CROSS):
        add(pipe(f"skid_cross{i}", [(-SKID_X, SKID_Y + 0.35, z), (-11.6, -10.8, z), (-7.0, BELLY - 0.35, z), (7.0, BELLY - 0.35, z),
                                    (11.6, -10.8, z), (SKID_X, SKID_Y + 0.35, z)], 0.45, m["steel" if i else "rust"]))
        for side in (-1, 1):
            add(box(f"skid_saddle{i}{side}", (side * 6.0 - 1.0, BELLY - 0.9, z - 0.8), (side * 6.0 + 1.0, BELLY + 0.1, z + 0.8), m["dark"], 0.05))


def seat(m, add, name, at):
    """A front seat at the game seat place at: a steel bucket on a box, a canvas cushion (its top 4.5 over the feet, its middle 1.5
    ahead) and back, a plate wing either side of the shoulders."""
    x, y, z = at
    top, mid = y + 4.5, z + 1.5
    add(box(f"cushion_{name}", (x - 2.3, top - 1.0, mid - 2.3), (x + 2.3, top, mid + 2.3), m["canvas"], 0.3))
    add(box(f"seat_pan_{name}", (x - 2.5, top - 1.3, mid - 2.7), (x + 2.5, top - 0.95, mid + 2.3), m["steel"], 0.05))
    add(box(f"seat_box_{name}", (x - 1.9, y, mid - 2.1), (x + 1.9, top - 1.3, mid + 1.2), m["rust"], 0.08))
    back = [(xx, yy, zz) for xx in (x - 2.3, x + 2.3) for (yy, zz) in ((top - 0.2, mid - 2.75), (top + 8.2, mid - 3.9),
                                                                         (top - 0.2, mid - 2.2), (top + 8.2, mid - 3.35))]
    add(hull(f"seat_back_{name}", back, m["canvas"], 0.15))
    shell = [(xx, yy, zz) for xx in (x - 2.5, x + 2.5) for (yy, zz) in ((top - 1.2, mid - 2.95), (top + 8.6, mid - 4.15),
                                                                          (top - 1.2, mid - 2.75), (top + 8.6, mid - 3.9))]
    add(hull(f"seat_shell_{name}", shell, m["steel"], 0.05))
    for side in (-1, 1):
        x0, x1 = sorted((x + side * 2.5, x + side * 2.68))
        add(hull(f"seat_wing_{name}{side}", [(xx, yy, zz) for xx in (x0, x1) for (yy, zz) in ((top + 2.0, mid - 3.3), (top + 7.6, mid - 4.0),
                                                                                                 (top + 2.6, mid - 1.4), (top + 7.2, mid - 2.4))],
                 m["dark"], 0.0))


def cockpit(m, add):
    """The two front seats, a console between them, and for each a stick between the knees, a lever at the left of the cushion and two
    pedals under the panel."""
    for name, at in zip(("right", "left"), FRONT_SEATS):
        seat(m, add, name, at)
        x, y, z = at
        add(pipe(f"stick_{name}", [(x, FLOOR, z + 6.0), (x, y + 6.2, z + 5.2)], 0.14, m["steel"], 1))
        add(pipe(f"stick_grip_{name}", [(x, y + 6.0, z + 5.22), (x, y + 7.4, z + 5.05)], 0.22, m["dark"], 1))
        add(pipe(f"lever_{name}", [(x + 3.0, FLOOR + 0.4, z - 0.6), (x + 3.0, y + 5.2, z + 3.8)], 0.14, m["steel"], 1))
        add(pipe(f"lever_grip_{name}", [(x + 3.0, y + 4.6, z + 3.27), (x + 3.0, y + 5.5, z + 4.07)], 0.22, m["dark"], 1))
        for side in (-1, 1):
            add(box(f"pedal_{name}{side}", (x + side * 1.3 - 0.6, FLOOR + 0.5, z + 8.6), (x + side * 1.3 + 0.6, FLOOR + 2.2, z + 8.85), m["plate"], 0.0))
            add(pipe(f"pedal_arm_{name}{side}", [(x + side * 1.3, FLOOR, z + 9.0), (x + side * 1.3, FLOOR + 1.4, z + 8.8)], 0.11, m["dark"], 0))
    add(box("console", (-1.6, FLOOR, 13.5), (1.6, -4.2, 21.8), m["dark"], 0.2))
    plate(add, "console_top", (-1.3, -4.25, 15.0), (1.3, -4.1, 20.5), m["rust"], "y")
    for i, z in enumerate((16.0, 17.6, 19.2)):
        add(pipe(f"console_switch{i}", [(-0.5 + 0.5 * i, -4.1, z), (-0.5 + 0.5 * i, -3.3, z + 0.3)], 0.09, m["steel"], 0))


def bench(m, add):
    """The sling bench across the back wall: canvas laced over a tube frame, its top 4.5 over the floor, on four legs."""
    top, z0, z1 = FLOOR + 4.5, -10.3, -5.7
    add(box("cushion_bench", (-10.6, top - 0.35, z0), (10.6, top, z1), m["canvas"], 0.12))
    for z in (z0, z1):
        add(pipe(f"seat_bench_rail{z}", [(-10.8, top - 0.3, z), (10.8, top - 0.3, z)], 0.24, m["steel"]))
    for i, x in enumerate((-10.6, -3.5, 3.5, 10.6)):
        add(pipe(f"seat_bench_leg{i}", [(x, top - 0.3, z1), (x, FLOOR, z1 + 0.6)], 0.2, m["rust" if i % 2 else "steel"]))
        add(pipe(f"seat_bench_stay{i}", [(x, top - 0.3, z1), (x, FLOOR + 0.2, WALL + 0.3)], 0.14, m["dark"], 1))
    add(box("seat_bench_back", (-10.6, top + 0.6, WALL + 0.18), (10.6, top + 7.6, WALL + 0.5), m["canvas"], 0.1))
    for i in range(8):
        x = -10.0 + 20.0 * i / 7
        add(wire(f"seat_bench_lace{i}", (x, top + 7.6, WALL + 0.4), (x + 0.4, top + 8.6, WALL + 0.2), m["dark"]))


# --- the attachments ----------------------------------------------------------------------------------------------------------------------

def build_turret(m, side):
    """A side's gun: a pylon of welded tube outside the cabin's open side (side 1: the left, +x) up to the turret's foot, braced down to
    the skid, a splinter plate ahead of it, the gunner's stool at the cabin's edge and an ammunition box by it."""
    parts = []
    add = parts.append
    fx, fy, fz = side * TURRET_X, TURRET_Y, TURRET_Z
    gx, gz = side * GUNNER_X, GUNNER_Z + 1.5
    top = FLOOR + 4.5
    add(box("cushion_gunner", (gx - 2.1, top - 0.9, gz - 2.1), (gx + 2.1, top, gz + 2.1), m["canvas"], 0.3))
    add(box("seat_gunner_pan", (gx - 2.2, top - 1.15, gz - 2.2), (gx + 2.2, top - 0.85, gz + 2.2), m["rust"], 0.04))
    add(cylinder("seat_gunner_post", (gx, (FLOOR + 0.1 + top - 1.1) / 2, gz), 0.5, top - 1.2 - FLOOR, m["steel"], axis="y", segments=8, bevel=0.0))
    add(cylinder("seat_gunner_foot", (gx, FLOOR + 0.12, gz), 1.6, 0.24, m["dark"], axis="y", segments=10, bevel=0.0))
    add(pipe("seat_gunner_back", [(gx - 1.9, top - 1.0, gz - 2.1), (gx - 1.9, top + 5.2, gz - 2.9), (gx + 1.9, top + 5.2, gz - 2.9),
                                  (gx + 1.9, top - 1.0, gz - 2.1)], 0.2, m["steel"]))
    add(box("seat_gunner_sling", (gx - 1.8, top + 1.6, gz - 2.95), (gx + 1.8, top + 5.0, gz - 2.65), m["tarp"], 0.05))
    # The pylon: a deck level with the cabin's floor outside the open side (the turret's foot at its middle, the gun's legs on it),
    # on two arms out from the belly's edge and one across under its middle, a stay up from the skid.
    under = fy - 0.75
    for i, z in enumerate((fz - 4.2, fz + 4.2)):
        add(pipe(f"pylon_arm{i}", [(side * (HALF - 0.3), under, z), (fx + side * 3.4, under, z * 0.75 + fz * 0.25)], R_MAIN, m["rust" if i else "steel"]))
    add(pipe("pylon_mid", [(side * (HALF - 0.3), under, fz), (fx + side * 4.4, under, fz)], R_LIGHT, m["dark"]))
    add(cylinder("pylon_deck", (fx, fy - 0.2, fz), 4.6, 0.4, m["plate"], axis="y", segments=12, bevel=0.0))
    x0, x1 = sorted((side * (HALF - 0.2), fx))
    add(box("pylon_bridge", (x0, fy - 0.46, fz - 3.2), (x1, fy - 0.06, fz + 3.2), m["plate"], 0.0))
    add(pipe("pylon_stay", [(side * SKID_X, SKID_Y + 0.4, fz), (fx + side * 1.5, under, fz)], R_LIGHT, m["steel"]))
    # The splinter plate, on the deck's outer edge ahead.
    x0, x1 = sorted((fx - side * 1.5, fx + side * 4.4))
    add(box("pylon_shield", (x0, fy - 0.6, fz + 4.3), (x1, fy + 4.6, fz + 4.55), m["armour"], 0.05))
    x0, x1 = sorted((side * 7.0, side * 11.6))
    add(box("ammo", (x0, FLOOR, gz + 4.6), (x1, FLOOR + 2.4, gz + 7.0), m["patch"], 0.1))
    add(pipe("ammo_handle", [(side * 8.4, FLOOR + 2.4, gz + 5.8), (side * 8.4, FLOOR + 2.9, gz + 5.8), (side * 10.2, FLOOR + 2.9, gz + 5.8),
                             (side * 10.2, FLOOR + 2.4, gz + 5.8)], 0.09, m["dark"], 0))
    return parts


def build_cargo(m):
    """The cargo bay's load: crates, a drum and a roll stacked down the cabin's middle between the gunners' places, lashed to rings in
    the floor; two fuel cans strapped on the back panel either side, a long box lashed on the roof."""
    parts = []
    add = parts.append

    def crate(name, lo, hi, mat):
        add(box(name, lo, hi, mat, 0.08))
        for i, z in enumerate((lo[2] + 0.5, hi[2] - 0.5)):
            add(box(f"{name}_band{i}", (lo[0] - 0.08, lo[1] + 0.05, z - 0.25), (hi[0] + 0.08, hi[1] + 0.08, z + 0.25), m["dark"], 0.0))

    crate("crate0", (-4.4, FLOOR, 0.2), (0.2, FLOOR + 4.2, 5.4), m["crate"])
    crate("crate1", (0.5, FLOOR, 0.4), (4.4, FLOOR + 3.4, 4.6), m["patch"])
    crate("crate2", (-4.2, FLOOR, 5.8), (4.2, FLOOR + 3.0, 10.4), m["salvage"])
    crate("crate3", (-3.8, FLOOR + 4.2, 0.6), (-0.2, FLOOR + 7.0, 4.6), m["crate"])
    add(cylinder("drum", (2.5, FLOOR + 3.4 + 2.6, 2.5), 1.7, 5.2, m["paint"], axis="y", segments=12, bevel=0.15))
    add(cylinder("roll", (0.0, FLOOR + 3.0 + 1.3, 8.0), 1.3, 8.0, m["canvas"], axis="x", segments=12, bevel=0.3))
    for x in (-2.5, 2.5):
        add(torus(f"roll_strap{x}", (x, FLOOR + 4.3, 8.0), 1.34, 0.07, m["dark"], axis="x", segments=12))
    for i, (a, b) in enumerate((((-4.9, FLOOR, 0.0), (-2.0, FLOOR + 7.05, 2.6)), ((4.9, FLOOR, 0.0), (2.5, FLOOR + 8.65, 2.5)),
                                ((-4.9, FLOOR, 10.8), (-2.0, FLOOR + 7.05, 2.6)), ((4.9, FLOOR, 10.8), (2.5, FLOOR + 8.65, 2.5)),
                                ((-4.9, FLOOR, 5.6), (0.0, FLOOR + 5.65, 8.0)), ((4.9, FLOOR, 5.6), (0.0, FLOOR + 5.65, 8.0)))):
        add(wire(f"lash{i}", a, b, m["dark"]))
        add(torus(f"lash_ring{i}", (a[0], FLOOR + 0.1, a[2]), 0.35, 0.08, m["steel"], axis="y", segments=8))
    for side in (-1, 1):
        x0, x1 = sorted((side * (HALF + 0.1), side * (HALF + 1.7)))
        add(box(f"can{side}", (x0, -8.4, -11.4), (x1, -3.6, -7.6), m["paint" if side < 0 else "olive"], 0.25))
        add(box(f"can_cap{side}", (x0 + 0.4, -3.6, -9.0), (x1 - 0.4, -3.1, -8.0), m["dark"], 0.05))
        add(box(f"can_strap{side}", (x0 - 0.05, -6.4, -11.5), (x1 + 0.08, -5.9, -7.5), m["dark"], 0.0))
        add(box(f"can_shelf{side}", (x0, -8.7, -11.6), (x1 + 0.1, -8.4, -7.4), m["rust"], 0.0))
    crate("roof_box", (-9.5, ROOF, 12.0), (-5.0, ROOF + 2.0, 16.0), m["crate"])
    add(cylinder("roof_roll", (-7.2, ROOF + 1.0, 9.8), 1.0, 5.0, m["tarp"], axis="x", segments=10, bevel=0.25))
    return parts


def windshield(f0, f1, x0, x1):
    """The outline of a part of the windshield over its frames' tubes: across from x0 to x1, from f0 to f1 of the way from its foot up to
    its top."""
    def at(x, f):
        # The frames' plane from the foot's tube up to the top's, set out by their radius along its normal (0, 0.545, 0.839).
        return (x, -1.3 + 9.4 * f + 0.23, COWL + 0.1 - 6.1 * f + 0.35)
    return [at(x0, f0), at(x1, f0), at(x1, f1), at(x0, f1)]


def build_armour(m, tier):
    """The armour of tier (armourkit), clear of the cabin's open sides (the door guns' pylons, the gunners, the way in), the cargo bay
    and the fuel cans on the back panels, the rotor's gearbox and the rotors. The scrap plates are a sheet over the nose's front, the
    windshield's lower part, the left front door and the engine's right side; the armour plates cover the nose's front and cheeks, both
    front doors, the whole windshield (a slit before each front seat), the belly before and behind the skids' front cross tube, both of
    the engine's sides, and guard its cooler with louvres; the heavy plating covers all of that thicker, and the front doors' open
    windows (slits), the open side's back panels above the fuel cans, and the fuselage's flanks behind the cabin."""
    parts = []
    add = parts.append
    ak.panel(add, m, tier, "nose", [(x, y, NOSE) for x, y in ring(5.0, -7.4, -3.8, 1.3)], "+z")
    if tier == "scrap":
        ak.panel(add, m, tier, "windshield", windshield(0.2, 0.48, -11.4, 11.4), (0, 0.545, 0.839))
    else:
        for side in (-1, 1):
            x0, x1 = sorted((side * 0.45, side * 11.6))
            slit = (windshield(0.62, 0.62, side * 6.0, side * 6.0)[0], 4.0)
            ak.panel(add, m, tier, f"windshield{side}", windshield(0.2, 0.93, x0, x1), (0, 0.545, 0.839), slit=slit)
    for side in (1,) if tier == "scrap" else (-1, 1):
        out = "+x" if side > 0 else "-x"
        # The front door's lower half, the rail along its top left showing.
        ak.panel(add, m, tier, f"door{side}", ak.rect("x", side * 12.22, (-9.0, 11.0), (-2.7, 21.9)), out)
        if tier == "scrap":
            continue
        # The nose's cheek, canted in as the nose narrows.
        cheek = [(side * (12.0 - (z - 22.6) * 0.3673), y, z) for z, y in ((23.2, -7.4), (23.2, -3.4), (27.2, -4.4), (27.2, -6.7))]
        ak.panel(add, m, tier, f"cheek{side}", cheek, out)
    # The engine's sides on the fuselage's back, outside the exhausts, their feet let into the skin.
    for side in (-1,) if tier == "scrap" else (-1, 1):
        x = side * 6.2
        ak.panel(add, m, tier, f"engine{side}", [(x, 8.1, -22.0), (x, 8.5, -11.0), (x, 13.6, -11.0), (x, 13.6, -22.0)],
                 "+x" if side > 0 else "-x")
    if tier == "scrap":
        return parts
    ak.grille(add, m, tier, "cooler", ak.rect("z", -29.65, (-3.2, 8.6), (3.2, 12.2)), "-z", 3)
    # The belly, either side of the skids' front cross tube.
    for i, (z0, z1) in enumerate(((-10.0, 9.0), (11.0, 22.0))):
        ak.panel(add, m, tier, f"belly{i}", ak.rect("y", BELLY, (-HALF + 0.8, z0), (HALF - 0.8, z1)), "-y")
    if tier != "heavy":
        return parts
    for side in (-1, 1):
        x, out = side * 12.2, "+x" if side > 0 else "-x"
        # Over the front door's open window, on the post, the door's rail and the windshield's post.
        ak.panel(add, m, tier, f"window{side}", [(x, -2.55, 11.0), (x, -2.55, 22.0), (x, 6.8, 17.3), (x, 6.8, 11.0)], out,
                 slit=((x, 4.6, 13.6), 3.4), seams=12.0)
        # The open side's back panel and its bare window frame, above the fuel cans.
        ak.panel(add, m, tier, f"quarter{side}", ak.rect("x", x, (-2.7, -11.8), (6.9, -6.6)), out)
        # The fuselage's flank behind the cabin, drawn in toward the boom.
        flank = [(side * (12.0 - (z + 13.0) * 3.4 / 9.0), y, z) for z, y in ((-13.6, -7.2), (-13.6, 6.6), (-20.6, 6.3), (-20.6, -5.1))]
        ak.panel(add, m, tier, f"flank{side}", flank, out)
    return parts


# --- the rotors ---------------------------------------------------------------------------------------------------------------------------

def turn(p, a):
    """Game point p turned by a about +y (a point on +z goes toward +x)."""
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def build_rotor(m, radius, chord):
    """The main rotor about its hub, turning about +y: two broad plank blades (of two sheets, each patched somewhere else) rising CONE
    toward their tips, their roots in grips on a yoke, and across them over the hub the stabiliser bar with a weight at each end."""
    parts = [box("yoke", (-1.3, -0.6, -3.4), (1.3, 0.6, 3.4), m["dark"], 0.2),
             cylinder("hub_nut", (0, 0.9, 0), 0.9, 0.7, m["steel"], axis="y", segments=8, bevel=0.0),
             cylinder("bar_post", (0, 1.8, 0), 0.35, 1.4, m["steel"], axis="y", segments=8, bevel=0.0),
             pipe("bar", [(-13.0, 2.4, 0.0), (13.0, 2.4, 0.0)], 0.24, m["steel"]),
             box("bar_block", (-0.9, 2.0, -0.6), (0.9, 2.8, 0.6), m["rust"], 0.1)]
    add = parts.append
    for side in (-1, 1):
        add(cylinder(f"bar_weight{side}", (side * 12.6, 2.4, 0), 0.8, 2.6, m["dark"], axis="x", segments=10, bevel=0.15))
    rise = math.tan(CONE)
    sheets = ("blade", "blade_odd")
    patches = ((0.4, 0.5, "rust"), (0.62, 0.7, "patch"))
    for i in range(2):
        a = math.pi * i

        def at(r, c, dy, a=a):
            return turn((c, r * rise + dy, r), a)

        def plank(name, r0, r1, c0, c1, t, mat, proud=0.0):
            # Thick at the leading edge (-c), thin at the trailing one; proud: how far a sheet over the blade stands off its faces.
            pts = [at(r, s * c, e * (proud + (t / 2 if s < 0 else t / 5))) for r, c in ((r0, c0 / 2), (r1, c1 / 2)) for s in (-1, 1) for e in (-1, 1)]
            add(hull(name, pts, m[mat], 0.0))

        add(pipe(f"arm{i}", [at(2.0, 0, 0), at(8.5, 0, 0)], 0.45, m["steel"]))
        plank(f"blade{i}", 5.5, radius, chord, chord * 0.92, 0.5, sheets[i])
        plank(f"grip{i}", 4.6, 9.5, chord * 0.75, chord * 0.75, 0.8, "dark")
        t0, t1, mat = patches[i]
        plank(f"blade_patch{i}", radius * t0, radius * t1, chord + 0.16, chord + 0.16, 0.5, mat, 0.06)
        plank(f"tip{i}", radius - 2.6, radius + 0.08, chord * 0.93 + 0.16, chord * 0.92 + 0.16, 0.5, "rust" if i else "steel", 0.06)
        add(pipe(f"drag_stay{i}", [turn((1.2, 0.2, -1.0), a), at(radius * 0.16, chord * 0.42, 0.1)], 0.1, m["dark"], 0))
        add(pipe(f"bar_link{i}", [turn((7.0, 2.3, 0.0), a), at(7.5, chord * 0.3, 0.4)], 0.08, m["steel"], 0))
    return parts


def build_tail_rotor(m):
    """The tail rotor about its hub, turning about x: two blades in the y-z plane."""
    parts = [cylinder("hub", (0, 0, 0), 0.8, 0.9, m["dark"], axis="x", segments=10, bevel=0.0),
             cylinder("nut", (0.5, 0, 0), 0.35, 0.3, m["steel"], axis="x", segments=6, bevel=0.0)]
    for i, (s, mat) in enumerate(((1, "blade"), (-1, "blade_odd"))):
        parts.append(pipe(f"arm{i}", [(0, 0, 0), (0, s * 3.0, 0)], 0.26, m["steel"]))
        pts = [(e * (0.14 if c * s < 0 else 0.05), s * r, c * w) for r, w in ((2.2, 1.1), (TAIL_RADIUS, 0.95)) for c in (-1, 1) for e in (-1, 1)]
        parts.append(hull(f"blade{i}", pts, m[mat], 0.0))
        pts = [(e * 0.18, s * r, c * 1.0) for r in (TAIL_RADIUS - 1.6, TAIL_RADIUS + 0.06) for c in (-1, 1) for e in (-1, 1)]
        parts.append(hull(f"tip{i}", pts, m["rust"], 0.0))
    return parts


# --- checks -------------------------------------------------------------------------------------------------------------------------------

def samples(ob):
    """Game points over ob's surface (before it is joined): its vertices and points along its edges."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ob.matrix_world
    vs = [mw @ v.co for v in me.vertices]
    out = [(-v.x, v.z, v.y) for v in vs]
    for e in me.edges:
        a, b = vs[e.vertices[0]], vs[e.vertices[1]]
        n = min(40, int((a - b).length / 0.4))
        for i in range(1, n):
            v = a.lerp(b, i / n)
            out.append((-v.x, v.z, v.y))
    ev.to_mesh_clear()
    return out


def seat_spaces():
    """Each seated character's space (lo, hi): its trunk and head over the cushion, its legs ahead."""
    gunners = [(s * GUNNER_X, FLOOR, GUNNER_Z) for s in (-1, 1)]
    return [((x - 2.0, y + 4.6, z - 0.4), (x + 2.0, y + 14.4, z + 8.4)) for x, y, z in (*FRONT_SEATS, *BENCH_SEATS, *gunners)]


def check(parts, what):
    """Names what stands where it must not: in a seated character's space, in the main rotor's disc, in the tail rotor's, under the
    ground."""
    bpy.context.view_layer.update()
    spaces = seat_spaces()
    e = 0.05
    bad = {}
    for ob in parts:
        for (x, y, z) in samples(ob):
            if not ob.name.startswith(SEAT_PARTS):
                for (x0, y0, z0), (x1, y1, z1) in spaces:
                    if x0 + e < x < x1 - e and y0 + e < y < y1 - e and z0 + e < z < z1 - e:
                        bad.setdefault((ob.name, "seat's space"), (x, y, z))
            if y > ROTOR_HUB[1] - 1.6 and z > -80 and not ob.name.startswith("mast"):
                bad.setdefault((ob.name, "rotor's disc"), (x, y, z))
            if y > ROTOR_HUB[1] - 0.7 and z > -80:
                bad.setdefault((ob.name, "over the mast's top"), (x, y, z))
            if abs(x - TAIL_HUB[0]) < 0.6 and math.hypot(y - TAIL_HUB[1], z - TAIL_HUB[2]) < TAIL_RADIUS + 0.4 and ob.name != "tail_stub":
                bad.setdefault((ob.name, "tail rotor's disc"), (x, y, z))
            if y < GROUND_Y - 0.02:
                bad.setdefault((ob.name, "ground"), (x, y, z))
    for (name, where), p in sorted(bad.items()):
        print(f"CHECK {what}: {name} in the {where} at ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})")
    print(f"CHECK {what}: {len(bad)} problems")


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def grime(p):
    """The dirt on the Firefly (a vertex colour factor, 1 clean): darker toward the ground, soot round the engine and back along the
    boom's top from the exhausts."""
    low = 0.76 + 0.24 * max(0.0, min(1.0, (p[1] + 14) / 10))
    d = math.sqrt(p[0] ** 2 + (p[1] - 10) ** 2 + (min(max(p[2], -44.0), -14.0) - p[2]) ** 2 * 0.3)
    return low * (0.8 + 0.2 * max(0.0, min(1.0, (d - 3) / 6)))


# --- preview ------------------------------------------------------------------------------------------------------------------------------

def show_tints(materials):
    """For the preview only: each material's colour times its tint (the game multiplies it in through the vertex colours)."""
    for mat in materials.values():
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        image = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*mat["tint"], 1.0)
        if image:
            links.new(image.outputs["Color"], mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = (0.6, 0.6, 0.6, 1.0)
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


def placed(ob, at):
    c = ob.copy()
    c.data = ob.data
    c.location = B(at)
    bpy.context.collection.objects.link(c)
    return c


def dummy(n, at, mat):
    """A seated figure of boxes for the preview at the game seat place at: hips on the cushion, feet ahead, head about 14 over the feet."""
    x, y, z = at
    parts = [box(f"torso{n}", (x - 1.9, y + 4.5, z - 0.6), (x + 1.9, y + 11.3, z + 1.7), mat, 0.4),
             box(f"head{n}", (x - 1.0, y + 11.7, z - 0.5), (x + 1.0, y + 14.3, z + 1.5), mat, 0.5)]
    for side in (-1, 1):
        sx = x + side * 1.1
        parts.append(hull(f"thigh{n}{side}", [(sx + dx, y + yy, z + zz) for dx in (-0.7, 0.7) for (yy, zz) in ((4.5, 1.0), (6.0, 1.0), (4.3, 5.7), (5.7, 6.1))], mat, 0.2))
        parts.append(hull(f"shin{n}{side}", [(sx + dx, y + yy, z + zz) for dx in (-0.6, 0.6) for (yy, zz) in ((4.3, 5.1), (5.6, 6.2), (0.0, 6.1), (0.0, 7.3))], mat, 0.2))
        parts.append(box(f"foot{n}{side}", (sx - 0.6, y, z + 6.1), (sx + 0.6, y + 0.7, z + 8.4), mat, 0.2))
    return join(f"rider{n}", parts)


def render_preview(path, groups):
    """EEVEE renders, the tints shown: the stock machine from the front and rear three-quarter, the side, the top and the front, the
    cabin with seated dummies, the engine, the tail, all the attachments with the upgrades (the heavy plating), and each armour tier
    alone from the front, the rear, the left with riders and under the front."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1400, 950
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=1500, location=B((0, GROUND_Y, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.clip_end = 4000
    scene.camera = cam
    stock, full, riders = groups["stock"], groups["full"], groups["riders"]
    tiers = [(tier, groups[tier]) for tier in ("scrap", "plates", "heavy")]
    views = (
        ("", (95, 40, 120), (0, 2, -25), 34, stock),
        ("-rear", (-95, 45, -190), (0, 4, -35), 34, stock),
        ("-side", (-230, 6, -35), (0, 4, -35), 40, stock),
        ("-top", (0, 300, -34.99), (0, 0, -35), 40, stock),
        ("-front", (0, 4, 150), (0, 2, 0), 40, stock),
        ("-cabin", (-52, 10, 30), (0, -2, 2), 40, stock + riders),
        ("-cockpit", (10, 9, 56), (0, -2, 14), 40, stock + riders),
        ("-engine", (40, 34, -52), (0, 9, -18), 40, stock),
        ("-tail", (60, 30, -135), (0, 12, -92), 40, stock),
        ("-full", (95, 40, 120), (0, 2, -25), 34, full),
        ("-full-left", (70, 12, 30), (0, -2, 0), 40, full + riders),
        ("-full-right", (-70, 12, 12), (0, -2, 0), 40, full + riders),
        ("-full-under", (-60, -9, 50), (0, -4, 0), 36, full),
        *[view for tier, shown in tiers for view in (
            (f"-{tier}", (95, 40, 120), (0, 2, -25), 34, shown),
            (f"-{tier}-rear", (-80, 40, -110), (0, 4, -15), 36, shown),
            (f"-{tier}-left", (70, 12, 30), (0, -2, 0), 40, shown + riders),
            (f"-{tier}-under", (-60, -9, 50), (0, -4, 0), 36, shown),
        )],
    )
    everything = set(stock + full + riders + [ob for _, shown in tiers for ob in shown])
    for suffix, eye, target, lens, shown in views:
        for ob in everything:
            ob.hide_render = ob not in shown
        cam.data.lens = lens
        cam.location = B(eye)
        cam.rotation_euler = (B(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepFirefly"
    m = {
        "olive": tiled_material("Olive", "Severe_C_01.dds", 14, rough=0.7, tint=(0.52, 0.56, 0.38)),
        "paint": tiled_material("Paint", "horange1-cropped.dds", 14, "horange1-cropped_n.dds", rough=0.7, tint=(0.85, 0.75, 0.7)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.8, 0.8, 0.75)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 12, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.52, 0.36, 0.28)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 12, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.5, 0.42)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.6, 0.62, 0.62)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.36, 0.36, 0.36)),
        "armour": tiled_material("Armour", "Corrosion_C_12.dds", 14, "Corrosion_C_12_n.dds", rough=0.7, metal=0.5, tint=(0.5, 0.5, 0.48)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "blade": tiled_material("Blade", "Severe_C_01.dds", 9, rough=0.65, tint=(0.4, 0.42, 0.36)),
        "blade_odd": tiled_material("BladeOdd", "Scratch_C_13.dds", 20, "Scratch_C_13_n.dds", rough=0.7, metal=0.3, tint=(0.6, 0.62, 0.6)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.9, 0.82, 0.68)),
        "tarp": tiled_material("Tarp", "Tiling_Cloth_diffuse.dds", 10, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.55, 0.52, 0.4)),
        "crate": tiled_material("Crate", "ConcretePlates0097_23_M.dds", 12, "ConcretePlates0097_23_M_n.dds", rough=0.8, tint=(0.85, 0.7, 0.5)),
    }
    m.update(ak.materials())
    used = []

    def write(name, parts, file, dirt=None, what=None):
        if what:
            check(parts, what)
        # Tubes round, plate edges sharp: smooth only up to 62 degrees, the normals as they are.
        ob = join(name, parts, angle=62, weighted=False)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, file), dirt))
        print(f"{file}: {triangles(ob)} triangles")
        return ob

    body = write("body", build_body(m), "madbeep_firefly_body.mesh", grime, "body")
    left = write("turret_left", build_turret(m, 1), "madbeep_firefly_turret_left.mesh", grime, "left turret")
    right = write("turret_right", build_turret(m, -1), "madbeep_firefly_turret_right.mesh", grime, "right turret")
    cargo = write("cargo", build_cargo(m), "madbeep_firefly_cargo.mesh", grime, "cargo")
    armour = {tier: write(f"armour_{tier}", build_armour(m, tier), f"madbeep_firefly_armour_{tier}.mesh", grime, f"{tier} armour")
              for tier in ak.TIERS}
    rotor = write("rotor", build_rotor(m, ROTOR_RADIUS, 5.0), "madbeep_firefly_rotor.mesh")
    rotor_long = write("rotor_long", build_rotor(m, ROTOR_RADIUS_LONG, 5.4), "madbeep_firefly_rotor_long.mesh")
    tail_rotor = write("tail_rotor", build_tail_rotor(m), "madbeep_firefly_tailrotor.mesh")
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_firefly.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([body], PICTURE, [placed(tail_rotor, TAIL_HUB), placed(rotor, ROTOR_HUB)])

    if PREVIEW:
        show_tints(m)
        skin = bpy.data.materials.new("dummy")
        skin.use_nodes = True
        skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
        skin["tint"] = (1.0, 1.0, 1.0)
        seats = [*FRONT_SEATS, *BENCH_SEATS, (GUNNER_X, FLOOR, GUNNER_Z), (-GUNNER_X, FLOOR, GUNNER_Z)]
        tail = placed(tail_rotor, TAIL_HUB)
        hub = placed(rotor, ROTOR_HUB)
        groups = {"stock": [body, tail, hub],
                  "full": [body, tail, placed(rotor_long, ROTOR_HUB), left, right, cargo, armour["heavy"]],
                  **{tier: [body, tail, hub, ob] for tier, ob in armour.items()},
                  "riders": [dummy(i, at, skin) for i, at in enumerate(seats)]}
        for ob in (rotor, rotor_long, tail_rotor):
            bpy.data.objects.remove(ob)
        render_preview(PREVIEW, groups)


main()
