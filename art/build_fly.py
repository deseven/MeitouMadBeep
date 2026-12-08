"""Builds the Fly in Blender (headless) and writes the game meshes: a one-seat helicopter cobbled together from scrap on the lines of the
first practical ones: an open lattice of welded, mismatched steel tubes, the pilot on a bare seat out in the open at the front, a flat-four
engine behind him under the rotor mast (a belt up to the mast's gearbox), a scrap drum for a fuel tank, a long open triangular tail boom
rising to a small tail rotor, small barrow wheels on struts. No cabin and no skin: a canvas screen behind the seat, a chequer plate under the
feet, a patch plate on the frame, wire braces.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_fly.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Geep is (blendkit's tiled export): the game's building textures and their normal maps tiled over the parts, ambient occlusion
and grime in the vertex colours; the tyres and the seat are the Rat's own rubber and leather (art/textures). Writes madbeep_fly_body.mesh,
madbeep_fly_rotor.mesh, madbeep_fly_rotor_long.mesh, madbeep_fly_tailrotor.mesh, madbeep_fly_wheel.mesh, madbeep_fly_wheel_small.mesh,
madbeep_fly_bracing.mesh (an upgrade drawn over the body) and madbeep_fly.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the left, y up, z forward, origin at the physics box's middle): the box
is 16 by 16 by 78, the ground at rest at y -11.2. The game puts the main rotor's hub at ROTOR_HUB, the tail rotor's at TAIL_HUB (its disc
on the +x side of the boom), and each wheel between its mount and 2 below it (1.2 below at rest): every leg ends in a fork or a slide that
reads with the wheel anywhere in that travel. The seat's cushion has its top at SEAT_Y and its middle at SEAT_Z; the space PILOT is kept for
the seated pilot (checked on every build, as are the rotors' discs). Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, tiled_material,
                      torus, tube, write_tiled_materials)

GROUND_Y = -11.2
ROTOR_HUB, ROTOR_RADIUS, ROTOR_RADIUS_LONG = (0.0, 14.0, 13.0), 42.0, 48.0
# The blades rise this much toward their tips: a flat disc of the long blades would cut through the tail rotor's (which reaches y 15 from
# z -39.3 to -32.7, the long blades z -35 at y 14).
CONE = math.radians(2.2)
TAIL_HUB, TAIL_RADIUS = (2.0, 9.0, -36.0), 6.0
MAIN_MOUNT, NOSE_MOUNT, TAIL_MOUNT = (11.0, -8.0, 11.0), (0.0, -8.8, 35.0), (0.0, -8.8, -22.0)
WHEEL = (2.0, 1.2)
WHEEL_SMALL = (1.2, 0.8)
WHEEL_REST = 1.2
# The exhaust's open end and the way it points (MadBeepMod's exhaust outlet).
EXHAUST_END, EXHAUST_DIR = (3.5, 1.0, 0.0), (1.0, 0.3, -1.0)
# The seat: its cushion's top, its middle along z and half its width.
SEAT_Y, SEAT_Z, SEAT_HALF = -3.0, 23.0, 2.3
# The seated pilot's space (lo, hi): only the parts named in PILOT_PARTS stand in it.
PILOT = ((-3.5, -8.0, 19.0), (3.5, 9.0, 31.0))
PILOT_PARTS = ("seat", "cushion", "foot", "stick", "floor")
# The main frame: its sides' x, the keel's y, its back, the upright behind the seat, the upright between, and the keel's front end.
SIDE, KEEL, BACK, MID, WALL, FRONT = 4.5, -8.0, -4.0, 6.0, 17.0, 30.0
MAST_Z = 13.0
# The tail boom's frames: z, half the width between the two top tubes, their y, the bottom tube's y.
BOOM = [(BACK, 4.5, 7.2, 0.0), (-13.0, 3.0, 7.8, 2.2), (-22.0, 1.9, 8.4, 4.4), (-30.0, 1.0, 9.0, 6.3), (-38.0, 0.35, 9.6, 8.2)]
R_MAIN, R_LIGHT = 0.28, 0.2


def top(z):
    """The top tubes' height over the main frame at z."""
    return 7.2 + 0.8 * (z - BACK) / (WALL - BACK)


def pipe(name, points, radius, mat, res=2):
    """A tube with res rings of its round (0: four-sided, for wires and thin rods)."""
    ob = tube(name, points, radius, mat)
    ob.data.bevel_resolution = res
    return ob


def wire(name, a, b, mat):
    return pipe(name, [a, b], 0.06, mat, 0)


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def sleeve(name, a, b, t0, t1, radius, mat):
    """A weld patch: a short sleeve round the tube from a to b, between t0 and t1 of its length."""
    return pipe(name, [lerp(a, b, t0), lerp(a, b, t1)], radius, mat)


def plate(add, name, lo, hi, mat, axis):
    """A scrap plate from game corners lo..hi welded on, a rivet near each corner on its face across axis ("x", "y" or "z")."""
    add(box(name, lo, hi, mat, 0.04))
    k = "xyz".index(axis)
    face = hi[k] if hi[k] >= 0 else lo[k]
    others = [i for i in range(3) if i != k]
    for n, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = [0.0, 0.0, 0.0]
        p[k] = face
        for i, pick in zip(others, (a, b)):
            p[i] = lo[i] + 0.35 if pick == 0 else hi[i] - 0.35
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.12, 0.12, mat, axis=axis, segments=6, bevel=0.0))


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    frame(m, add)
    nose(m, add)
    boom(m, add)
    gear(m, add)
    engine(m, add)
    mast(m, add)
    tank(m, add)
    cockpit(m, add)
    load(m, add)
    return parts


def frame(m, add):
    """The main frame: two side trusses (keel and top tubes, three uprights, diagonals; ahead of the seat's upright one tube slanting down to
    the keel's front beside the pilot) and the tubes across them. The tubes are whatever was found: rusted, painted, bare."""
    for side in (-1, 1):
        x = side * SIDE
        other = side > 0
        add(pipe(f"keel{side}", [(x, KEEL, BACK), (x, KEEL, FRONT)], R_MAIN, m["rust"]))
        add(pipe(f"top{side}", [(x, top(BACK), BACK), (x, top(WALL), WALL)], R_MAIN, m["paint" if other else "rust"]))
        add(pipe(f"post_back{side}", [(x, KEEL, BACK), (x, top(BACK), BACK)], R_MAIN, m["steel" if other else "rust"]))
        add(pipe(f"post_mid{side}", [(x, KEEL, MID), (x, top(MID), MID)], R_LIGHT, m["rust" if other else "paint"]))
        add(pipe(f"post_wall{side}", [(x, KEEL, WALL), (x, top(WALL), WALL)], R_MAIN, m["rust"]))
        add(pipe(f"diag_a{side}", [(x, KEEL, BACK), (x, top(MID), MID)], R_LIGHT, m["steel"]))
        add(pipe(f"diag_b{side}", [(x, KEEL, WALL), (x, top(MID), MID)], R_LIGHT, m["rust" if other else "steel"]))
        add(pipe(f"slant{side}", [(x, top(WALL), WALL), (x, KEEL, FRONT)], R_MAIN, m["steel" if other else "paint"]))
        # The rail the tank's cradle sits on.
        add(pipe(f"rail{side}", [(x, 3.5, BACK), (x, 3.5, MID)], R_LIGHT, m["dark"]))
        # A wire across the open bay beside the pilot, from the keel under the seat's upright to the slanting tube.
        add(wire(f"bay_wire{side}", (x, KEEL, WALL + 0.3), (x, -1.8, 25.0), m["dark"]))
    for i, (y, z, r, mat) in enumerate(((KEEL - 0.1, BACK, R_MAIN, "rust"), (KEEL - 0.1, 3.5, R_LIGHT, "steel"), (KEEL - 0.1, 9.5, R_LIGHT, "rust"),
                                        (KEEL - 0.1, WALL, R_MAIN, "steel"), (KEEL - 0.1, 21.0, R_LIGHT, "rust"), (KEEL - 0.1, 25.0, R_LIGHT, "rust"),
                                        (KEEL - 0.1, FRONT, R_MAIN, "paint"), (0.0, BACK, R_MAIN, "steel"), (top(BACK), BACK, R_MAIN, "rust"),
                                        (top(MID), MID, R_LIGHT, "steel"), (top(MAST_Z), MAST_Z, R_MAIN, "dark"), (top(WALL), WALL, R_MAIN, "rust"),
                                        (0.0, WALL, R_LIGHT, "paint"))):
        # The ones under the seat are part of it (they lie along the pilot space's floor).
        name = "seat_cross" if z in (21.0, 25.0) else "floor_cross" if z == FRONT else "cross"
        add(pipe(f"{name}{i}", [(-SIDE, y, z), (SIDE, y, z)], r, m[mat]))
    # Wires crossed over the back and over the top's rear bay.
    add(wire("back_wire0", (-SIDE, 0.0, BACK), (SIDE, top(BACK), BACK), m["dark"]))
    add(wire("back_wire1", (SIDE, 0.0, BACK), (-SIDE, top(BACK), BACK), m["dark"]))
    add(wire("back_wire2", (-SIDE, KEEL, BACK), (SIDE, 0.0, BACK), m["dark"]))
    add(wire("back_wire3", (SIDE, KEEL, BACK), (-SIDE, 0.0, BACK), m["dark"]))
    # Weld patches: sleeves over the joints that broke once, and a plate over the left rear bay's lower corner.
    add(sleeve("weld0", (SIDE, KEEL, BACK), (SIDE, KEEL, FRONT), 0.52, 0.58, R_MAIN + 0.09, m["patch"]))
    add(sleeve("weld1", (-SIDE, KEEL, BACK), (-SIDE, KEEL, FRONT), 0.2, 0.25, R_MAIN + 0.09, m["steel"]))
    add(sleeve("weld2", (-SIDE, top(WALL), WALL), (-SIDE, KEEL, FRONT), 0.4, 0.5, R_MAIN + 0.09, m["rust"]))
    add(sleeve("weld3", (SIDE, top(BACK), BACK), (SIDE, top(WALL), WALL), 0.3, 0.36, R_MAIN + 0.09, m["rust"]))
    plate(add, "side_patch", (-SIDE - 0.36, -7.6, BACK + 0.5), (-SIDE - 0.26, -2.6, 2.6), m["salvage"], "x")
    plate(add, "side_patch2", (SIDE + 0.26, 3.9, 7.0), (SIDE + 0.36, 7.2, 11.0), m["patch"], "x")


def nose(m, add):
    """The nose outrigger: the keel tubes drawn together ahead of the pilot's feet to a bumper bar, a tube from each slanting side tube bent
    in to it, and the nose wheel's fork under the bar across them."""
    nz, ny = 37.0, -6.8
    for side in (-1, 1):
        add(pipe(f"nose_keel{side}", [(side * SIDE, KEEL, FRONT), (side * 0.9, ny, nz)], R_LIGHT + 0.03, m["rust" if side < 0 else "steel"]))
        add(pipe(f"nose_upper{side}", [(side * SIDE, -4.3, 27.0), (side * 4.05, -5.4, 31.6), (side * 0.9, ny + 0.1, nz)], R_LIGHT, m["steel" if side < 0 else "rust"]))
    add(pipe("nose_bar", [(-1.3, ny, nz), (1.3, ny, nz)], R_MAIN, m["dark"]))
    fork(m, add, "nose_fork", NOSE_MOUNT, WHEEL_SMALL, 1.95, KEEL + 1.2 * 5 / 7)


def fork(m, add, name, mount, wheel, half, y):
    """A wheel's fork under a tube across at height y (half its length): two legs down either side of the wheel, long enough to hold its
    axle anywhere in its travel."""
    radius, width = wheel
    x, _, z = mount
    add(pipe(f"{name}_cross", [(x - half, y, z), (x + half, y, z)], R_LIGHT, m["steel"]))
    leg = width / 2 + 0.28
    for side in (-1, 1):
        add(box(f"{name}_leg{side}", (x + side * leg - 0.09, mount[1] - 1.4, z - 0.3), (x + side * leg + 0.09, y, z + 0.3), m["dark"], 0.0))


def boom(m, add):
    """The tail boom: an open triangular lattice (two top tubes, one bottom tube, a frame and diagonals each bay) from the main frame's back
    to the tail rotor's gearbox, the tail rotor's shaft along its top."""
    tops = {side: [(side * w, yt, z) for z, w, yt, _ in BOOM] for side in (-1, 1)}
    bottom = [(0.0, yb, z) for z, _, _, yb in BOOM]
    add(pipe("boom_bottom", bottom, R_MAIN, m["rust"]))
    add(pipe("boom_top-1", tops[-1], R_LIGHT + 0.03, m["steel"]))
    add(pipe("boom_top1", tops[1], R_LIGHT + 0.03, m["rust"]))
    mats = ("rust", "steel", "paint", "rust", "dark")
    for i in range(1, len(BOOM)):
        r = 0.16 if i < 3 else 0.13
        for side in (-1, 1):
            add(pipe(f"boom_frame{i}{side}", [tops[side][i], bottom[i]], r, m[mats[i]]))
            add(pipe(f"boom_diag{i}{side}", [tops[side][i - 1], bottom[i]], r, m[mats[(i + (side > 0)) % 5]]))
        add(pipe(f"boom_cross{i}", [tops[-1][i], tops[1][i]], r, m["steel"]))
        add(wire(f"boom_wire{i}", tops[-1 if i % 2 else 1][i - 1], tops[1 if i % 2 else -1][i], m["dark"]))
    add(sleeve("boom_weld0", bottom[1], bottom[2], 0.35, 0.5, R_MAIN + 0.09, m["patch"]))
    add(sleeve("boom_weld1", tops[-1][2], tops[-1][3], 0.2, 0.36, R_LIGHT + 0.11, m["rust"]))
    # The tail rotor's gearbox on a bracket on the right top tube, its stub shaft out to the rotor's hub, and the shaft from the mast.
    gx, gy, gz = TAIL_HUB[0] - 1.0, TAIL_HUB[1], TAIL_HUB[2]
    add(box("tail_gearbox", (gx - 0.65, gy - 0.6, gz - 0.7), (gx + 0.55, gy + 0.6, gz + 0.7), m["dark"], 0.12))
    add(cylinder("tail_stub", (gx + 0.6, gy, gz), 0.2, 0.3, m["steel"], axis="x", segments=8, bevel=0.0))
    add(box("tail_bracket", (-0.5, gy - 0.9, gz - 0.9), (gx - 0.5, gy - 0.6, gz + 0.9), m["rust"], 0.0))
    add(pipe("tail_shaft", [(0.0, 9.0, MAST_Z - 0.6), (0.0, 7.75, BACK), (gx - 0.1, gy, gz + 0.7)], 0.11, m["steel"], 0))
    for i, (z, _, yt, _) in enumerate(BOOM[1:4]):
        t = (BACK - z) / (BACK - gz - 0.7)
        p = lerp((0.0, 7.75, BACK), (gx - 0.1, gy, gz + 0.7), t)
        add(box(f"shaft_bearing{i}", (p[0] - 0.3, yt - 0.2, z - 0.25), (p[0] + 0.3, p[1] + 0.3, z + 0.25), m["dark"], 0.0))
    add(box("tail_end", (-0.5, 8.0, -38.3), (0.5, 9.8, -37.9), m["patch"], 0.04))


def gear(m, add):
    """The landing gear's legs. Each main wheel on a leg out from the frame (a V from the keel, a strut down from the rail) with a slide
    plate beside the wheel; the tail wheel in a fork on a long strut under the boom, braced to the frame's back."""
    mx, my, mz = MAIN_MOUNT
    for side in (-1, 1):
        lx = side * (mx - WHEEL[1] / 2 - 0.6)
        add(pipe(f"leg{side}", [(lx, -5.3, mz), (lx, my - 2.2, mz)], 0.26, m["steel" if side < 0 else "rust"]))
        add(pipe(f"leg_fore{side}", [(side * SIDE, KEEL, WALL), (lx, my - 0.2, mz)], R_LIGHT, m["rust"]))
        add(pipe(f"leg_aft{side}", [(side * SIDE, KEEL, MID), (lx, my - 0.2, mz)], R_LIGHT, m["steel" if side < 0 else "paint"]))
        add(pipe(f"leg_upper{side}", [(side * SIDE, 3.5, MID), (lx, -5.4, mz)], R_LIGHT, m["rust" if side < 0 else "steel"]))
        add(wire(f"leg_wire{side}", (side * SIDE, top(WALL), WALL), (lx, -5.6, mz), m["dark"]))
        px = side * (mx - WHEEL[1] / 2 - 0.26)
        add(box(f"leg_slide{side}", (min(px, lx), my - 2.4, mz - 0.45), (max(px, lx), my + 0.5, mz + 0.45), m["dark"], 0.0))
    tx, ty, tz = TAIL_MOUNT
    crown = ty + WHEEL_SMALL[0] + 0.45
    boom_y = 4.4
    add(pipe("tail_strut", [(0, boom_y, tz), (0, crown, tz)], 0.24, m["steel"]))
    fork(m, add, "tail_fork", TAIL_MOUNT, WHEEL_SMALL, 0.9, crown)
    for side in (-1, 1):
        add(pipe(f"tail_brace{side}", [(side * SIDE, KEEL, BACK), (side * 0.3, crown + 0.6, tz + 0.2)], 0.16, m["rust" if side < 0 else "steel"]))
        add(wire(f"tail_wire{side}", (side * 3.0, 7.8, -13.0), (side * 0.2, crown + 1.0, tz), m["dark"]))
    add(sleeve("tail_weld", (0, boom_y, tz), (0, crown, tz), 0.5, 0.62, 0.33, m["rust"]))


def engine(m, add):
    """The engine in the open behind the seat: an air-cooled flat four on bearers over the keel, its flywheel forward with a belt up to the
    gearbox under the mast, a pot of an air filter on top, the exhaust along the right bank and out through the frame's side."""
    add(box("crankcase", (-1.6, -6.0, 2.5), (1.6, -2.6, 10.6), m["dark"], 0.25))
    add(box("sump", (-1.2, -6.8, 3.4), (1.2, -6.0, 9.6), m["rust"], 0.15))
    for z in (3.5, 9.5):
        for side in (-1, 1):
            add(pipe(f"bearer{z}{side}", [(side * 1.5, -6.0, z), (side * 2.6, KEEL - 0.1, z)], R_LIGHT, m["steel"]))
    for side in (-1, 1):
        for z in (4.6, 8.4):
            add(cylinder(f"cyl{side}{z}", (side * 2.5, -4.3, z), 0.9, 1.9, m["steel"], axis="x", segments=10, bevel=0.0))
            for i in range(4):
                add(cylinder(f"fin{side}{z}{i}", (side * (1.85 + 0.4 * i), -4.3, z), 1.25, 0.12, m["dark"], axis="x", segments=10, bevel=0.0))
            add(box(f"head{side}{z}", (min(side * 3.2, side * 3.55), -5.2, z - 0.9), (max(side * 3.2, side * 3.55), -3.4, z + 0.9), m["dark"], 0.08))
    add(cylinder("air_filter", (0.0, -1.9, 5.0), 1.0, 1.3, m["patch"], axis="y", segments=12, bevel=0.15))
    add(box("magneto", (-1.1, -2.6, 7.6), (0.3, -1.6, 9.4), m["steel"], 0.1))
    for i, z in enumerate((4.6, 8.4)):
        for side in (-1, 1):
            add(wire(f"lead{i}{side}", (-0.4, -1.7, 8.5), (side * 3.3, -3.4, z), m["dark"]))
    # The flywheel on the crankshaft's front end, the pulley on the gearbox over it, the belt's two runs.
    fz = 11.2
    add(cylinder("flywheel", (0.0, -3.8, fz), 2.3, 0.6, m["dark"], axis="z", segments=18, bevel=0.1))
    add(cylinder("crank_end", (0.0, -3.8, fz), 0.5, 1.4, m["steel"], axis="z", segments=8, bevel=0.0))
    add(cylinder("pulley", (0.0, 0.5, fz), 1.2, 0.6, m["steel"], axis="z", segments=14, bevel=0.1))
    for side in (-1, 1):
        add(hull(f"belt{side}", [(x, y, z) for z in (fz - 0.22, fz + 0.22) for (x, y) in ((side * 2.3, -3.6), (side * 2.42, -3.55),
                                                                                         (side * 1.2, 0.7), (side * 1.32, 0.75))], m["rubber"], 0.0))
    # The gearbox turning the drive up the mast, hung from the seat's upright.
    add(box("gearbox", (-1.3, -1.0, fz + 0.4), (1.3, 2.0, 14.6), m["dark"], 0.25))
    plate(add, "gearbox_lid", (-1.0, -0.6, 14.56), (1.0, 1.6, 14.7), m["rust"], "z")
    for side in (-1, 1):
        add(pipe(f"gearbox_stay{side}", [(side * 1.2, 1.2, 14.4), (side * SIDE, 0.0, WALL)], R_LIGHT, m["steel"]))
        add(pipe(f"gearbox_leg{side}", [(side * 1.2, -0.8, 14.4), (side * SIDE, KEEL, WALL)], R_LIGHT, m["rust"]))
    # The exhaust: a stub from each right cylinder into a pipe back along the bank, up and out to EXHAUST_END along EXHAUST_DIR.
    length = math.sqrt(sum(c * c for c in EXHAUST_DIR))
    before = tuple(EXHAUST_END[k] - 2.4 * EXHAUST_DIR[k] / length for k in range(3))
    # Short of the tip's end: their caps would share a plane.
    add(pipe("exhaust", [(3.3, -5.6, 9.6), (3.3, -5.7, 4.2), (2.7, -3.6, 2.2), before, lerp(before, EXHAUST_END, 0.9)], 0.34, m["rust"], 2))
    add(sleeve("exhaust_tip", before, EXHAUST_END, 0.55, 1.0, 0.42, m["dark"]))
    for z in (4.6, 8.4):
        add(pipe(f"exhaust_stub{z}", [(3.3, -5.1, z), (3.3, -5.7, z - 0.2)], 0.25, m["rust"]))


def mast(m, add):
    """The rotor mast from the gearbox up through a bearing on the frame's top to just under the rotor's hub, held by four tubes to the
    top's corners; the swash plate under the hub with its push rods."""
    hx, hy, hz = ROTOR_HUB
    add(cylinder("mast", (hx, (2.0 + hy - 0.5) / 2, hz), 0.42, hy - 0.5 - 2.0, m["steel"], axis="y", segments=10, bevel=0.0))
    add(box("mast_bearing", (-1.0, top(hz) - 0.35, hz - 1.0), (1.0, top(hz) + 0.45, hz + 1.0), m["dark"], 0.1))
    add(cylinder("shaft_box", (hx, 9.0, hz), 0.9, 1.0, m["rust"], axis="y", segments=10, bevel=0.1))
    add(cylinder("mast_collar", (hx, 11.3, hz), 0.7, 0.5, m["dark"], axis="y", segments=10, bevel=0.0))
    for side in (-1, 1):
        add(pipe(f"mast_fore{side}", [(hx, 11.3, hz), (side * SIDE, top(WALL), WALL)], R_LIGHT, m["steel" if side < 0 else "rust"]))
        add(pipe(f"mast_aft{side}", [(hx, 11.3, hz), (side * SIDE, top(MID), MID)], R_LIGHT, m["rust" if side < 0 else "paint"]))
    add(cylinder("swash", (hx, 12.25, hz), 1.1, 0.25, m["dark"], axis="y", segments=12, bevel=0.0))
    for i, (dx, dz) in enumerate(((0.9, 0.0), (-0.45, 0.78), (-0.45, -0.78))):
        add(pipe(f"push_rod{i}", [(hx + dx, 12.2, hz + dz), (hx + dx * 1.1, 9.4, hz + dz * 1.1)], 0.07, m["steel"], 0))


def tank(m, add):
    """The fuel tank: a scrap drum on its side in a cradle over the engine's back, strapped down, its line down to the engine."""
    c = (0.0, 5.7, 4.0)
    add(cylinder("tank", c, 2.0, 5.0, m["paint"], axis="z", segments=16, bevel=0.15))
    for z in (2.4, 4.0, 5.6):
        add(cylinder(f"tank_band{z}", (c[0], c[1], z), 2.07, 0.22, m["rust" if z != 4.0 else "paint"], axis="z", segments=16, bevel=0.0))
    for z in (2.9, 5.1):
        add(pipe(f"tank_cradle{z}", [(-SIDE, 3.5, z), (SIDE, 3.5, z)], R_LIGHT, m["steel"]))
        add(torus(f"tank_strap{z}", (c[0], c[1], z), 2.1, 0.07, m["dark"], axis="z", segments=14))
    add(cylinder("tank_cap", (0.0, 7.75, 5.4), 0.4, 0.3, m["steel"], axis="y", segments=8, bevel=0.0))
    plate(add, "tank_patch", (-0.9, 7.62, 2.2), (0.9, 7.76, 4.2), m["patch"], "y")
    add(pipe("fuel_line", [(0.6, 3.8, 6.2), (0.9, 1.0, 6.4), (0.5, -1.3, 5.4)], 0.08, m["dark"], 0))


def cockpit(m, add):
    """The pilot's place: the seat on four legs over a chequer plate, a canvas screen on the upright behind it, the foot bar, the stick
    between the knees, the pitch lever at the left and one gauge on the right."""
    z0, z1 = SEAT_Z - SEAT_HALF, SEAT_Z + SEAT_HALF
    add(box("floor", (-3.4, KEEL + 0.12, 18.6), (3.4, KEEL + 0.26, FRONT + 0.4), m["plate"], 0.04))
    plate(add, "floor_patch", (-3.0, KEEL + 0.24, 26.2), (-0.6, KEEL + 0.34, 29.0), m["rust"], "y")
    add(box("cushion", (-SEAT_HALF, SEAT_Y - 1.0, z0), (SEAT_HALF, SEAT_Y, z1), m["leather"], 0.3))
    add(box("seat_pan", (-SEAT_HALF, SEAT_Y - 1.25, z0 - 0.3), (SEAT_HALF, SEAT_Y - 0.95, z1), m["rust"], 0.04))
    for side in (-1, 1):
        x = side * (SEAT_HALF - 0.2)
        add(pipe(f"seat_leg_a{side}", [(x, SEAT_Y - 1.1, z0 + 0.2), (x, KEEL, 21.0)], 0.16, m["steel"]))
        add(pipe(f"seat_leg_b{side}", [(x, SEAT_Y - 1.1, z1 - 0.2), (x, KEEL, 25.0)], 0.16, m["steel"]))
        add(wire(f"seat_wire{side}", (x, SEAT_Y - 1.1, z1 - 0.2), (x, KEEL, 21.0), m["dark"]))
        # The back's frame, leaning, propped from the upright behind.
        add(pipe(f"seat_back_tube{side}", [(x, SEAT_Y - 1.1, z0 - 0.15), (x, 1.9, z0 - 1.25)], 0.16, m["steel"]))
        add(pipe(f"seat_prop{side}", [(x, 1.2, z0 - 1.1), (x, 0.0, WALL)], 0.13, m["rust"]))
    back = [(x, y, z) for x in (-SEAT_HALF + 0.1, SEAT_HALF - 0.1) for (y, z) in ((SEAT_Y - 0.1, z0 - 0.35), (1.6, z0 - 1.15),
                                                                                  (SEAT_Y - 0.1, z0 + 0.25), (1.6, z0 - 0.6))]
    add(hull("seat_back", back, m["leather"], 0.15))
    # The canvas screen laced to the upright behind the seat, between the middle tube across and the top; a patch sewn on.
    add(box("screen", (-SIDE + 0.35, 0.3, WALL - 0.08), (SIDE - 0.35, top(WALL) - 0.3, WALL + 0.08), m["canvas"], 0.0))
    add(box("screen_patch", (0.8, 2.4, WALL + 0.06), (3.2, 5.2, WALL + 0.14), m["tarp"], 0.0))
    for i in range(5):
        x = -SIDE + 0.35 + (2 * SIDE - 0.7) * i / 4
        add(wire(f"lace_top{i}", (x, top(WALL) - 0.3, WALL), (x + 0.3, top(WALL), WALL), m["dark"]))
        add(wire(f"lace_bottom{i}", (x, 0.3, WALL), (x - 0.3, 0.0, WALL), m["dark"]))
    # The foot bar on two posts off the floor's front tube.
    add(pipe("foot_bar", [(-3.1, -6.9, 29.5), (3.1, -6.9, 29.5)], 0.18, m["steel"]))
    for side in (-1, 1):
        add(pipe(f"foot_post{side}", [(side * 2.7, -6.9, 29.5), (side * 2.7, KEEL, FRONT)], 0.13, m["rust"]))
    # The stick between the knees, its rod back under the seat; the pitch lever outside the left thigh.
    add(pipe("stick", [(0.0, KEEL + 0.2, 27.0), (0.0, -2.2, 26.3)], 0.13, m["steel"]))
    add(pipe("stick_grip", [(0.0, -2.4, 26.32), (0.0, -1.1, 26.18)], 0.2, m["rubber"]))
    add(box("stick_foot", (-0.4, KEEL + 0.2, 26.6), (0.4, KEEL + 0.6, 27.4), m["dark"], 0.0))
    add(wire("stick_rod", (0.0, KEEL + 0.45, 26.7), (0.0, KEEL + 0.45, 18.7), m["dark"]))
    add(pipe("lever", [(-4.0, -6.6, 20.6), (-4.0, -2.4, 25.2)], 0.13, m["steel"]))
    add(pipe("lever_grip", [(-4.0, -2.9, 24.65), (-4.0, -2.2, 25.42)], 0.2, m["rubber"]))
    add(pipe("lever_pivot", [(-SIDE, -6.6, 20.6), (-3.7, -6.6, 20.6)], 0.16, m["dark"]))
    add(pipe("lever_post", [(-SIDE, KEEL, 20.6), (-SIDE, -6.4, 20.6)], 0.16, m["dark"]))
    add(cylinder("gauge", (4.3, -1.3, 24.9), 0.6, 0.5, m["dark"], axis="z", segments=10, bevel=0.0))
    add(cylinder("gauge_face", (4.3, -1.3, 24.62), 0.48, 0.08, m["steel"], axis="z", segments=10, bevel=0.0))


def load(m, add):
    """What it carries (its inventory) on a shelf plate over the keel behind the engine: a scrap box and a rolled tarp, strapped."""
    add(box("shelf", (-SIDE + 0.2, KEEL + 0.12, BACK + 0.2), (SIDE - 0.2, KEEL + 0.26, 1.8), m["salvage"], 0.04))
    add(box("crate", (-3.9, KEEL + 0.26, BACK + 0.6), (-1.0, -5.4, 1.0), m["patch"], 0.1))
    add(pipe("crate_handle", [(-2.9, -5.4, -1.5), (-2.9, -5.0, -1.5), (-2.0, -5.0, -1.5), (-2.0, -5.4, -1.5)], 0.08, m["dark"], 0))
    add(cylinder("roll", (1.7, -6.85, -1.4), 0.9, 4.4, m["canvas"], axis="x", segments=12, bevel=0.25))
    for x in (0.4, 3.0):
        add(torus(f"roll_strap{x}", (x, -6.85, -1.4), 0.93, 0.06, m["dark"], axis="x", segments=12))


# --- the rotors ---------------------------------------------------------------------------------------------------------------------------

def turn(p, a):
    """Game point p turned by a about +y (a point on +z goes toward +x)."""
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


def build_rotor(m, radius, chord):
    """The main rotor about its hub, turning about +y: three plank blades (one of another sheet, each patched somewhere else) rising CONE
    toward their tips, their roots clamped to the hub's arms, a stay rod from the king post over the hub down to each."""
    parts = [cylinder("hub", (0, 0, 0), 1.1, 1.0, m["dark"], axis="y", segments=12, bevel=0.1),
             cylinder("king_post", (0, 1.3, 0), 0.3, 2.4, m["steel"], axis="y", segments=8, bevel=0.0),
             cylinder("hub_cap", (0, 2.5, 0), 0.5, 0.25, m["rust"], axis="y", segments=8, bevel=0.0)]
    add = parts.append
    rise = math.tan(CONE)
    sheets = ("blade", "blade", "blade_odd")
    patches = ((0.42, 0.56, "rust"), (0.66, 0.74, "patch"), (0.3, 0.4, "blade"))
    for i in range(3):
        a = 2 * math.pi * i / 3

        def at(r, c, dy, a=a):
            return turn((c, r * rise + dy, r), a)

        def plank(name, r0, r1, c0, c1, t, mat, proud=0.0):
            # Thick at the leading edge (-c), thin at the trailing one; proud: how far a sheet over the blade stands off its faces.
            pts = [at(r, s * c, e * (proud + (t / 2 if s < 0 else t / 5))) for r, c in ((r0, c0 / 2), (r1, c1 / 2)) for s in (-1, 1) for e in (-1, 1)]
            add(hull(name, pts, m[mat], 0.0))

        add(pipe(f"arm{i}", [at(0.6, 0, 0), at(6.0, 0, 0)], 0.32, m["steel"]))
        plank(f"blade{i}", 3.6, radius, chord, chord * 0.78, 0.26, sheets[i])
        plank(f"grip{i}", 3.2, 6.2, chord * 0.7, chord * 0.7, 0.42, "dark")
        t0, t1, mat = patches[i]
        ca = chord * (1 - 0.22 * t0) + 0.16
        plank(f"blade_patch{i}", radius * t0, radius * t1, ca, ca, 0.26, mat, 0.05)
        plank(f"tip{i}", radius - 1.6, radius + 0.08, chord * 0.8 + 0.16, chord * 0.78 + 0.16, 0.26, "rust" if i != 2 else "steel", 0.05)
        add(pipe(f"stay{i}", [(0, 2.3, 0), at(radius * 0.3, 0, 0.1)], 0.07, m["dark"], 0))
        add(pipe(f"drag_stay{i}", [turn((0.9, 0.3, -0.6), a), at(radius * 0.2, chord * 0.3, 0.1)], 0.06, m["dark"], 0))
    return parts


def build_tail_rotor(m):
    """The tail rotor about its hub, turning about x: two short blades in the y-z plane."""
    parts = [cylinder("hub", (0, 0, 0), 0.5, 0.6, m["dark"], axis="x", segments=10, bevel=0.0),
             cylinder("nut", (0.35, 0, 0), 0.22, 0.2, m["steel"], axis="x", segments=6, bevel=0.0)]
    for i, (s, mat) in enumerate(((1, "blade"), (-1, "blade_odd"))):
        parts.append(pipe(f"arm{i}", [(0, 0, 0), (0, s * 1.6, 0)], 0.16, m["steel"]))
        pts = [(e * (0.07 if c * s < 0 else 0.03), s * r, c * w) for r, w in ((1.2, 0.6), (TAIL_RADIUS, 0.45)) for c in (-1, 1) for e in (-1, 1)]
        parts.append(hull(f"blade{i}", pts, m[mat], 0.0))
        pts = [(e * 0.1, s * r, c * 0.5) for r in (TAIL_RADIUS - 0.9, TAIL_RADIUS + 0.06) for c in (-1, 1) for e in (-1, 1)]
        parts.append(hull(f"tip{i}", pts, m["rust"], 0.0))
    return parts


# --- the wheels ---------------------------------------------------------------------------------------------------------------------------

def build_wheel(m, wheel):
    """A barrow wheel centred on the origin, its axle along x: a smooth tyre on a steel disc, a hub and an axle stub each side."""
    radius, width = wheel
    k = radius / 2.0
    parts = [cylinder("tyre", (0, 0, 0), radius, width, m["rubber"], axis="x", segments=18, bevel=0.32 * k)]
    for side in (-1, 1):
        parts.append(cylinder(f"disc{side}", (side * (width / 2 + 0.08 - 0.15 * k), 0, 0), radius * 0.62, 0.3 * k, m["steel" if side > 0 else "rust"],
                              axis="x", segments=12, bevel=0.06 * k))
        parts.append(cylinder(f"hub{side}", (side * (width / 2 + 0.07), 0, 0), radius * 0.2, 0.2, m["dark"], axis="x", segments=8, bevel=0.0))
    return parts


# --- the bracing (an upgrade over the body) -----------------------------------------------------------------------------------------------

def build_bracing(m):
    """Added reinforcement in another steel: a second diagonal across each bay of the main frame's sides (outside the first), one beside
    the pilot, diagonals along the boom's top and sides, a skid plate under the keel from the engine to the seat, gussets at the mast's
    foot and the frame's corners."""
    parts = []
    add = parts.append
    b = m["brace"]
    for side in (-1, 1):
        x = side * (SIDE + 0.42)
        add(pipe(f"x_a{side}", [(x, top(BACK), BACK), (x, KEEL, MID)], R_LIGHT, b))
        add(pipe(f"x_b{side}", [(x, KEEL, MID), (x, top(WALL), WALL)], R_LIGHT, b))
        add(pipe(f"x_c{side}", [(x, KEEL, WALL), (x, 0.0, 23.5)], R_LIGHT, b))
        for name, p in (("a", (BACK, top(BACK))), ("b", (MID, KEEL)), ("c", (WALL, top(WALL))), ("d", (WALL, KEEL))):
            z, y = p
            s = 1 if y < 0 else -1
            add(hull(f"gusset_{name}{side}", [(xx, yy, zz) for xx in (x - 0.5, x - 0.38) for (yy, zz) in ((y - s * 0.06, z - 1.5), (y - s * 0.06, z + 1.5), (y + s * 1.6, z))], b, 0.0))
        # Along the boom: the diagonals the other way in the first three bays.
        for i in range(1, 4):
            z0, w0, _, yb0 = BOOM[i - 1]
            z1, w1, yt1, _ = BOOM[i]
            off = 0.3
            add(pipe(f"boom_x{i}{side}", [(side * off, yb0 - 0.1, z0), (side * (w1 + 0.25), yt1, z1)], 0.14, b))
    for i in range(1, 4):
        z0, w0, yt0, _ = BOOM[i - 1]
        z1, w1, yt1, _ = BOOM[i]
        s = -1 if i % 2 else 1
        add(pipe(f"boom_top_x{i}", [(s * w0, yt0 + 0.3, z0), (-s * w1, yt1 + 0.3, z1)], 0.14, b))
    add(box("skid", (-SIDE + 0.3, KEEL - 0.55, 0.0), (SIDE - 0.3, KEEL - 0.4, 27.0), b, 0.04))
    for i, z in enumerate((2.0, 13.5, 25.0)):
        add(box(f"skid_rib{i}", (-SIDE - 0.3, KEEL - 0.7, z - 0.4), (SIDE + 0.3, KEEL - 0.55, z + 0.4), b, 0.0))
    add(hull("skid_lip", [(x, y, z) for x in (-SIDE + 0.3, SIDE - 0.3) for (y, z) in ((KEEL - 0.55, 27.0), (KEEL - 0.4, 27.0), (KEEL - 0.2, 28.6),
                                                                                      (KEEL - 0.06, 28.6))], b, 0.0))
    # Gussets at the mast's foot: four fins from the bearing up the mast, and a collar.
    hz, y0 = MAST_Z, top(MAST_Z) + 0.45
    for i, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        px, pz = dz * 0.07, dx * 0.07
        pts = [(sx * px + ox, y, sz * pz + oz) for sx, sz in ((1, 1), (-1, -1))
               for (ox, y, oz) in ((dx * 0.4, y0, hz + dz * 0.4), (dx * 2.6, y0, hz + dz * 2.6), (dx * 0.4, y0 + 2.4, hz + dz * 0.4))]
        add(hull(f"mast_gusset{i}", pts, b, 0.0))
    add(cylinder("mast_sleeve", (0.0, y0 + 1.0, hz), 0.62, 1.2, b, axis="y", segments=10, bevel=0.0))
    add(box("mast_plate", (-2.7, y0 - 0.12, hz - 2.7), (2.7, y0 + 0.08, hz + 2.7), b, 0.0))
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


def check(parts, what):
    """Names what stands where it must not: in the pilot's space, in the main rotor's disc, in the tail rotor's, under the ground."""
    bpy.context.view_layer.update()
    (x0, y0, z0), (x1, y1, z1) = PILOT
    e = 0.05
    bad = {}
    for ob in parts:
        for (x, y, z) in samples(ob):
            if x0 + e < x < x1 - e and y0 + e < y < y1 - e and z0 + e < z < z1 - e and not ob.name.startswith(PILOT_PARTS):
                bad.setdefault((ob.name, "pilot's space"), (x, y, z))
            if y > 12.5 and not ob.name.startswith("mast"):
                bad.setdefault((ob.name, "rotor's disc"), (x, y, z))
            if y > ROTOR_HUB[1] - 0.45:
                bad.setdefault((ob.name, "over the mast's top"), (x, y, z))
            if abs(x - TAIL_HUB[0]) < 0.45 and math.hypot(y - TAIL_HUB[1], z - TAIL_HUB[2]) < TAIL_RADIUS + 0.4 and ob.name != "tail_stub":
                bad.setdefault((ob.name, "tail rotor's disc"), (x, y, z))
            if y < GROUND_Y + 0.5:
                bad.setdefault((ob.name, "ground"), (x, y, z))
    for (name, where), p in sorted(bad.items()):
        print(f"CHECK {what}: {name} in the {where} at ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})")
    print(f"CHECK {what}: {len(bad)} problems")


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def grime(p):
    """The dirt on the Fly (a vertex colour factor, 1 clean): darker toward the ground, soot round the engine and the exhaust."""
    low = 0.74 + 0.26 * max(0.0, min(1.0, (p[1] + 9) / 9))
    d = math.sqrt((p[0] - 1.5) ** 2 + (p[1] + 3) ** 2 + (p[2] - 6) ** 2)
    return low * (0.82 + 0.18 * max(0.0, min(1.0, (d - 3) / 5)))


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


def pilot_dummy():
    """A seated figure of boxes for the preview: hips on the cushion, feet toward the foot bar, head at about y 6."""
    mat = bpy.data.materials.new("dummy")
    mat.diffuse_color = (0.8, 0.6, 0.2, 1)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
    parts = [box("torso", (-1.9, SEAT_Y, 20.9), (1.9, 3.8, 23.2), mat, 0.4), box("head", (-1.0, 4.2, 21.0), (1.0, 6.8, 23.0), mat, 0.5)]
    for side in (-1, 1):
        x = side * 1.1
        parts.append(hull(f"thigh{side}", [(x + dx, y, z) for dx in (-0.7, 0.7) for (y, z) in ((SEAT_Y, 22.5), (SEAT_Y + 1.5, 22.5), (-3.2, 27.2), (-1.8, 27.6))], mat, 0.2))
        parts.append(hull(f"shin{side}", [(x + dx, y, z) for dx in (-0.6, 0.6) for (y, z) in ((-3.2, 26.6), (-1.9, 27.7), (-7.5, 27.6), (-7.5, 28.8))], mat, 0.2))
        parts.append(box(f"foot{side}", (x - 0.6, -7.6, 27.6), (x + 0.6, -6.9, 29.9), mat, 0.2))
        parts.append(hull(f"arm{side}", [(side * 2.2 + dx, y, z) for dx in (-0.5, 0.5) for (y, z) in ((3.4, 21.5), (2.4, 22.6), (-1.6, 24.4), (-0.8, 25.4))], mat, 0.2))
    return join("pilot", parts)


def render_preview(path, groups):
    """EEVEE renders, the tints shown: the stock machine from the front and rear three-quarter, the side and the top, the cockpit with a
    seated dummy, and the upgrades (long rotor, bracing) from the front and under the rear."""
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
    bpy.ops.mesh.primitive_plane_add(size=900, location=B((0, GROUND_Y, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.clip_end = 2000
    scene.camera = cam
    stock, upgrade, pilot = groups["stock"], groups["upgrade"], groups["pilot"]
    views = (
        ("", (48, 22, 78), (0, 3, 6), 34, stock),
        ("-rear", (-52, 24, -74), (0, 3, -4), 34, stock),
        ("-side", (-120, 4, 0), (0, 2, 0), 40, stock),
        ("-top", (0, 150, 0.01), (0, 0, 0), 40, stock),
        ("-cockpit", (20, 8, 44), (0, -1, 18), 40, stock + pilot),
        ("-engine", (22, 10, -16), (0, 0, 8), 40, stock),
        ("-tail", (26, 16, -52), (0, 6, -30), 40, stock),
        ("-upgrade", (48, 22, 78), (0, 3, 6), 34, upgrade),
        ("-upgrade-under", (-30, -6, -8), (0, -2, 8), 32, upgrade),
    )
    everything = set(stock + upgrade + pilot)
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
    prefix = "MadBeepFly"
    m = {
        "paint": tiled_material("Paint", "horange1-cropped.dds", 12, "horange1-cropped_n.dds", rough=0.7, tint=(0.85, 0.75, 0.7)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.8, 0.8, 0.75)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.74, 0.5, 0.37)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.5, 0.42)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.6, 0.62, 0.62)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.45, 0.45, 0.45)),
        "brace": tiled_material("Brace", "basicGate.dds", 7, "basicGate_n.dds", rough=0.45, metal=0.6, tint=(0.82, 0.9, 1.0)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "blade": tiled_material("Blade", "Severe_C_01.dds", 9, rough=0.65, tint=(0.72, 0.74, 0.66)),
        "blade_odd": tiled_material("BladeOdd", "horange1-cropped.dds", 9, "horange1-cropped_n.dds", rough=0.7, tint=(0.8, 0.66, 0.6)),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.9, 0.82, 0.68)),
        "tarp": tiled_material("Tarp", "Tiling_Cloth_diffuse.dds", 10, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.6, 0.55, 0.45)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
    }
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

    body = write("body", build_body(m), "madbeep_fly_body.mesh", grime, "body")
    bracing = write("bracing", build_bracing(m), "madbeep_fly_bracing.mesh", grime, "bracing")
    rotor = write("rotor", build_rotor(m, ROTOR_RADIUS, 2.6), "madbeep_fly_rotor.mesh")
    rotor_long = write("rotor_long", build_rotor(m, ROTOR_RADIUS_LONG, 3.0), "madbeep_fly_rotor_long.mesh")
    tail_rotor = write("tail_rotor", build_tail_rotor(m), "madbeep_fly_tailrotor.mesh")
    wheel = write("wheel", build_wheel(m, WHEEL), "madbeep_fly_wheel.mesh")
    wheel_small = write("wheel_small", build_wheel(m, WHEEL_SMALL), "madbeep_fly_wheel_small.mesh")
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_fly.material"), prefix, used, OUT_DIR)

    def fitted():
        rest = lambda p: (p[0], p[1] - WHEEL_REST, p[2])
        mx, my, mz = MAIN_MOUNT
        return [placed(tail_rotor, TAIL_HUB), placed(wheel, rest(MAIN_MOUNT)), placed(wheel, rest((-mx, my, mz))),
                placed(wheel_small, rest(NOSE_MOUNT)), placed(wheel_small, rest(TAIL_MOUNT))]

    if PICTURE:
        picture([body], PICTURE, fitted() + [placed(rotor, ROTOR_HUB)])

    if PREVIEW:
        show_tints(m)
        common = [body] + fitted()
        groups = {"stock": common + [placed(rotor, ROTOR_HUB)], "upgrade": common + [placed(rotor_long, ROTOR_HUB), bracing],
                  "pilot": [pilot_dummy()]}
        for ob in (rotor, rotor_long, tail_rotor, wheel, wheel_small):
            bpy.data.objects.remove(ob)
        render_preview(PREVIEW, groups)


main()
