"""Builds the Foxhound in Blender (headless) and writes the game meshes: a boxer-twin motorcycle of the wartime kind put together from
scrap. A tube frame with a plunger rear end, a fuel tank of another machine with a patch riveted on, a sprung solo saddle, fenders of two
different sheets hugging spoked wheels, a small rack over the rear one, the shaft drive on the right, two low exhaust pipes (a fishtail on
the left, a cut can on the right), and a telescopic fork with a big headlamp and wide swept bars. On its right (-x) goes a sidecar: a tube
chassis with its wheel under a fender, carrying a passenger's tub with the spare wheel on its tail, a gunner's armoured tub with a
pedestal for a turret, or a cargo box.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_foxhound.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit's materials and a few of its own (the game's building textures tiled, ambient occlusion and grime in the vertex
colours). Writes madbeep_foxhound_body.mesh, madbeep_foxhound_fork.mesh (what turns with the steering, modelled in place),
madbeep_foxhound_wheel.mesh and madbeep_foxhound_wheel_knobby.mesh (each centred on its axle, which runs along x), the engines'
madbeep_foxhound_engine_500, _750 and _blown.mesh (the cylinders on the body's crankcase: exactly one is shown), the sidecar's
madbeep_foxhound_sidecar.mesh (its chassis) and what rides on it, madbeep_foxhound_tub.mesh, madbeep_foxhound_gun.mesh and
madbeep_foxhound_cargo.mesh, the scrap plates' madbeep_foxhound_armour_scrap.mesh (on the body) and
madbeep_foxhound_armour_scrap_fork.mesh (the headlamp's guard, modelled in place: it turns with the fork), made with armourkit, and
madbeep_foxhound.material. --preview renders the bike from four sides, with a seated dummy, each engine, each sidecar and the scrap
plates (-scrap).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle; -x is the
vehicle's right): the box is 6 by 7 by 20, the ground at GROUND. MadBeepMod has the wheels at FRONT_AXLE, REAR_AXLE and SIDE_AXLE with
RADIUS, the fork turning about the vertical through FRONT_AXLE, the rider on the saddle (SADDLE) with the hands on the grips (GRIP) and
the feet on the pegs (PEG), the lamp at LAMP, the exhausts' ends at EXHAUST_END, the passenger on the tub's seat (CUSHION_TOP, feet at
PASSENGER_FEET), the gunner on the bench (BENCH) under the turret's foot (TURRET).
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, picture, reset,
                      tiled_material, torus, tube, write_tiled_materials)
from boatkit import crate, materials, show_tints
import armourkit as ak  # noqa: E402

GROUND = -6.5
RADIUS, RIM, TYRE, TYRE_KNOBBY = 3.4, 2.5, 1.3, 1.6
FRONT_AXLE, REAR_AXLE, SIDE_AXLE = (0.0, -3.1, 7.4), (0.0, -3.1, -7.0), (-11.0, -3.1, -4.5)
AXLE_Y = FRONT_AXLE[1]
# The saddle's top and middle; the grips' middles (+-x); the pegs' (+-x).
SADDLE = (0.0, 1.7, -2.5)
GRIP = (3.3, 4.6, 3.0)
PEG = (2.8, -3.3, -1.0)
# The headlamp's glass, facing +z.
LAMP, LAMP_RADIUS = (0.0, 3.4, 8.0), 0.9
# The tank: its ends along z, its top, its half width.
TANK_Z0, TANK_Z1, TANK_TOP, TANK_HALF = 0.0, 5.5, 3.4, 1.5
# The crankcase's middle; the cylinders lie along x through CYLINDER (y, z) and end at +-REACH.
CRANKCASE = (0.0, -1.8, 1.0)
CYLINDER = (-1.8, 1.5)
REACH_500, REACH_750 = 2.9, 3.6
# The pipes' ends (+-x), pointing back.
EXHAUST_END = (2.0, -3.6, -9.8)
# The fork's legs (+-FORK_X) run from the front axle up and back to FORK_TOP (y, z); the steering head (in the body) stands HEAD_BACK
# behind their line.
FORK_X, FORK_TOP, HEAD_BACK = 1.3, (4.0, 5.5), 0.5
# The sidecar's tub: its middle across, its half width, its ends, its floor's top and its rim.
TUB_X, TUB_HALF, TUB_BACK, TUB_FRONT, TUB_FLOOR, TUB_RIM = -7.0, 2.4, -9.5, 8.5, -3.6, 0.6
# The passenger's seat in it: the cushion's top and ends along z, the backrest's face at the cushion and its top; the passenger's feet
# point (the legs go down through the floor into a well under the tub, WELL_BOTTOM deep).
CUSHION_TOP, CUSHION_Z, BACKREST_Z, BACKREST_TOP = -0.9, (-6.4, -2.6), -6.9, 3.2
PASSENGER_FEET, WELL_BOTTOM = (TUB_X, -5.4, -6.0), -5.55
# The spare wheel upright on the tub's tail, its axle along z.
SPARE = (TUB_X, -0.6, -10.25)
# The gunner's tub: the bench's top and middle, the feet, the top of the pedestal's ring.
BENCH, GUNNER_FEET, TURRET = (TUB_X, 1.1, -0.5), (TUB_X, -3.4, -2.0), (TUB_X, 4.9, -5.5)
# The cargo box: across, along, up.
CARGO_X, CARGO_Z, CARGO_TOP = (-9.6, -4.6), (-9.0, 7.0), 1.2
# The chassis' rails' height under the tub.
RAIL_Y = -4.1


# --- helpers ------------------------------------------------------------------------------------------------------------------------------

def frustum(name, centre, r_low, r_high, depth, mat, axis="z", segments=14):
    """A cone's slice along a game axis: r_low at its low end (-axis), r_high at its high end."""
    bm = bmesh.new()
    r1, r2 = (r_low, r_high) if axis == "y" else (r_high, r_low)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r1, radius2=r2, depth=depth)
    ob = mesh_object(name, bm, mat)
    ob.location = B(centre)
    ob.rotation_euler = {"y": (0, 0, 0), "z": (math.pi / 2, 0, 0)}[axis]
    return ob


def spin_point(axis, centre, h, r, a):
    cx, cy, cz = centre
    if axis == "x":
        return (cx + h, cy + r * math.cos(a), cz + r * math.sin(a))
    return (cx + r * math.cos(a), cy + r * math.sin(a), cz + h)


def lathe(name, profile, mat, axis="x", centre=(0, 0, 0), segments=24):
    """A closed profile of (radius, height along the axis) turned round a game axis through centre."""
    bm = bmesh.new()
    rings = [[bm.verts.new(B(spin_point(axis, centre, h, r, 2 * math.pi * i / segments))) for (r, h) in profile] for i in range(segments)]
    n = len(profile)
    for i in range(segments):
        a, b = rings[i], rings[(i + 1) % segments]
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def blocks(add, name, mat, axis, centre, r0, r1, count, rows, half_angle):
    """Tread blocks round a tyre: rows of (h0, h1, phase) along the axis, count blocks each from radius r0 to r1."""
    for row, (h0, h1, phase) in enumerate(rows):
        for i in range(count):
            a = 2 * math.pi * (i + phase) / count
            pts = [spin_point(axis, centre, h, r, a + da) for h in (h0, h1) for da in (-half_angle, half_angle) for r in (r0, r1)]
            add(hull(f"{name}{row}_{i}", pts, mat, 0.0))


def loft(name, rings, mats, caps=True, index=None):
    """A skin through rings of game points (each a closed loop of the same count), its ends closed with caps; index(k) picks the
    material of the faces from a ring's point k to the next."""
    bm = bmesh.new()
    vs = [[bm.verts.new(B(p)) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for k in range(n):
            face = bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
            if index:
                face.material_index = index(k)
    if caps:
        bm.faces.new(vs[0])
        bm.faces.new(vs[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mats = mats if isinstance(mats, (list, tuple)) else [mats]
    ob = mesh_object(name, bm, mats[0])
    for mat in mats[1:]:
        ob.data.materials.append(mat)
    return ob


def on_arc(centre, x, r, a):
    """The game point at x across, r from a wheel's axle at centre, a degrees round it (0 ahead, 90 up)."""
    a = math.radians(a)
    return (x, centre[1] + r * math.sin(a), centre[2] + r * math.cos(a))


def mudguard(name, centre, r, a0, a1, half, mat, steps=14):
    """A fender round the wheel at centre from a0 to a1 degrees (0 ahead, 90 up): a crowned sheet, r at its shoulders, with skirts down
    its edges."""
    cx = centre[0]
    section = [(-half, r - 0.42), (-0.72 * half, r), (0.0, r + 0.08), (0.72 * half, r), (half, r - 0.42),
               (half - 0.07, r - 0.42), (0.72 * half - 0.03, r - 0.08), (0.0, r), (-0.72 * half + 0.03, r - 0.08), (-half + 0.07, r - 0.42)]
    rings = [[on_arc(centre, cx + dx, rr, a0 + (a1 - a0) * i / steps) for dx, rr in section] for i in range(steps + 1)]
    return loft(name, rings, mat)


def spring(add, name, x, y0, y1, z, radius, mat, coils=3):
    for i in range(coils):
        add(torus(f"{name}{i}", (x, y0 + (y1 - y0) * (i + 0.5) / coils, z), radius, 0.07, mat, axis="y", segments=10))


def plate(add, name, lo, hi, mat, axis):
    """A scrap plate from game corners lo..hi, a rivet near each corner on its face across axis (the face away from the origin's side)."""
    add(box(name, lo, hi, mat, 0.03))
    k = "xyz".index(axis)
    face = hi[k] if abs(hi[k]) >= abs(lo[k]) else lo[k]
    others = [i for i in range(3) if i != k]
    for n, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = [0.0, 0.0, 0.0]
        p[k] = face
        for i, pick in zip(others, (a, b)):
            p[i] = lo[i] + 0.25 if pick == 0 else hi[i] - 0.25
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.1, 0.12, mat, axis=axis, segments=6, bevel=0.0))


def fork_z(y):
    """The fork legs' line: z at the height y."""
    return FRONT_AXLE[2] - (y - AXLE_Y) * (FRONT_AXLE[2] - FORK_TOP[1]) / (FORK_TOP[0] - AXLE_Y)


# --- the tank -----------------------------------------------------------------------------------------------------------------------------

# z, half width, bottom, top.
TANK = [(TANK_Z0, 0.75, 1.75, 2.95), (0.35, 1.25, 1.4, 3.3), (1.3, TANK_HALF, 1.25, TANK_TOP), (3.4, TANK_HALF, 1.35, TANK_TOP),
        (4.6, 1.15, 1.6, 3.25), (TANK_Z1, 0.6, 1.95, 2.9)]


def tank_at(z):
    for (z0, *a), (z1, *b) in zip(TANK, TANK[1:]):
        if z <= z1:
            k = max(0.0, (z - z0) / (z1 - z0))
            return [p + (q - p) * k for p, q in zip(a, b)]
    return list(TANK[-1][1:])


def tank_point(z, a, grow=0.0):
    """The tank's skin at z, a degrees round its section (0 at +x, 90 on top), grow outside it."""
    w, lo, hi = tank_at(z)
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    bend = lambda v: math.copysign(abs(v) ** 0.55, v)
    return (bend(c) * (w + grow), (lo + hi) / 2 + bend(s) * ((hi - lo) / 2 + grow), z)


def tank_ring(z, grow=0.0, count=14):
    return [tank_point(z, 360 * k / count, grow) for k in range(count)]


def tank_patch(name, z0, z1, a0, a1, mat, side=1, proud=0.07):
    """A sheet lying on the tank from z0 to z1 and a0 to a1 degrees (mirrored for side -1)."""
    pts = [tank_point(z0 + (z1 - z0) * i / 2, a0 + (a1 - a0) * j / 3, g) for i in range(3) for j in range(4) for g in (-0.06, proud)]
    return hull(name, [(side * x, y, z) for x, y, z in pts], mat, 0.0)


# --- the bike -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    frame(m, add)
    tank(m, add)
    saddle(m, add)
    rear(m, add)
    crankcase(m, add)
    drive(m, add)
    exhaust(m, add)
    controls(m, add)
    return parts


# Where the frame's tubes meet (|x|, y, z): under the saddle's back, at the lower rails' back, the plungers.
SEAT_NODE, LOW_NODE, PLUNGER_X = (1.0, 0.4, -3.5), (1.1, -4.1, -3.3), 1.45


def frame(m, add):
    """A duplex tube frame: the steering head, two top tubes under the tank to the saddle's back, two down tubes round the crankcase's front
    into the lower rails, the seat tubes, and stays to the plungers the rear axle rides in."""
    t = m["dark"]
    head = lambda y: (0.0, y, fork_z(y) - HEAD_BACK)
    add(tube("head", [head(0.85), head(3.75)], 0.42, m["steel"], sides=10))
    add(hull("head_gusset", [(s * 0.2, y, fork_z(y) - HEAD_BACK - d) for s in (-1, 1) for (y, d) in ((1.2, 0.2), (2.9, 0.2), (1.9, 1.5))], m["rust"], 0.0))
    for side in (-1, 1):
        s = lambda p: (side * p[0], p[1], p[2])
        add(tube(f"top{side}", [(side * 0.35, 2.3, head(2.3)[2] + 0.05), (side * 0.8, 1.15, 0.3), s(SEAT_NODE)], 0.22, t))
        add(tube(f"down{side}", [(side * 0.4, 1.3, head(1.3)[2]), (side * 1.1, -1.2, 3.6), (side * 1.1, -3.7, 3.0), (side * 1.1, -4.1, 2.5), s(LOW_NODE)], 0.22, t))
        add(tube(f"seat_tube{side}", [s(SEAT_NODE), s(LOW_NODE)], 0.22, t))
        add(tube(f"stay{side}", [s(SEAT_NODE), (side * PLUNGER_X, -1.5, REAR_AXLE[2])], 0.2, t))
        add(tube(f"chain_stay{side}", [s(LOW_NODE), (side * PLUNGER_X, -4.6, REAR_AXLE[2])], 0.2, t))
        # The plunger: a post between the stays' ends with a spring box over and under the axle's lug.
        px = side * PLUNGER_X
        add(cylinder(f"plunger{side}", (px, -3.05, REAR_AXLE[2]), 0.2, 3.3, m["steel"], axis="y", segments=8, bevel=0.0))
        add(cylinder(f"plunger_top{side}", (px, -2.1, REAR_AXLE[2]), 0.3, 1.1, m["rust"] if side > 0 else m["dark"], axis="y", segments=10, bevel=0.05))
        add(cylinder(f"plunger_low{side}", (px, -4.1, REAR_AXLE[2]), 0.3, 0.9, m["dark"], axis="y", segments=10, bevel=0.05))
        add(box(f"lug{side}", (px - 0.2, AXLE_Y - 0.32, REAR_AXLE[2] - 0.38), (px + 0.2, AXLE_Y + 0.32, REAR_AXLE[2] + 0.38), m["steel"], 0.06))
    add(tube("seat_bar", [(-SEAT_NODE[0], SEAT_NODE[1], SEAT_NODE[2]), SEAT_NODE], 0.2, t))
    add(tube("low_bar", [(-LOW_NODE[0], LOW_NODE[1], LOW_NODE[2]), LOW_NODE], 0.2, t))
    add(tube("rear_axle", [(-1.8, AXLE_Y, REAR_AXLE[2]), (1.8, AXLE_Y, REAR_AXLE[2])], 0.15, m["steel"], sides=6))
    # A break in the left down tube splinted with a rod and wire.
    add(tube("splint", [(1.36, -0.2, 3.92), (1.36, -2.4, 3.38)], 0.09, m["steel"], sides=4))
    for i, y in enumerate((-0.6, -1.3, -2.0)):
        k = (y + 1.2) / -2.5
        add(torus(f"splint_wire{i}", (1.2, y, 3.6 - 0.6 * k + 0.05), 0.3, 0.05, m["rope"], axis="y", segments=8))
    # The side stand folded up along the left rail.
    add(tube("stand", [(1.25, -4.2, 1.2), (1.5, -4.35, 0.9), (1.55, -4.4, -2.2)], 0.12, m["steel"], sides=6))
    add(box("stand_foot", (1.35, -4.5, -2.7), (1.95, -4.3, -2.1), m["rust"], 0.03))


def tank(m, add):
    """The fuel tank over the top tubes: of another machine (its paint), a rust sheet riveted over a hole, a strap holding it down, rubber
    knee pads, the filler cap, and the hand gear lever on its right."""
    zs = [z for z, *_ in TANK]
    zs = sorted(set(zs + [0.8, 2.3, 4.0, 5.1]))
    add(loft("tank", [tank_ring(z) for z in zs], m["olive"]))
    add(loft("tank_strap", [tank_ring(z, 0.05) for z in (2.25, 2.6)], m["strap"]))
    add(box("strap_buckle", (-0.25, TANK_TOP + 0.02, 2.2), (0.25, TANK_TOP + 0.16, 2.65), m["steel"], 0.03))
    add(tank_patch("tank_sheet", 3.0, 4.3, 18, 78, m["rust"]))
    for i, (z, a) in enumerate(((3.15, 26), (4.15, 26), (3.15, 70), (4.15, 70))):
        add(cylinder(f"tank_rivet{i}", tank_point(z, a, 0.08), 0.09, 0.12, m["steel"], axis="y" if a > 45 else "x", segments=6, bevel=0.0))
    for side in (-1, 1):
        add(tank_patch(f"knee{side}", 0.55, 1.9, -32, 30, m["hose"], side))
    add(cylinder("filler", (0.0, tank_at(4.0)[2] + 0.1, 4.0), 0.36, 0.35, m["steel"], axis="y", segments=10, bevel=0.06))
    add(cylinder("filler_cap", (0.0, tank_at(4.0)[2] + 0.3, 4.0), 0.45, 0.16, m["red"], axis="y", segments=10, bevel=0.04))
    add(box("shift_gate", (-1.72, 1.6, 2.75), (-1.4, 2.5, 3.5), m["steel"], 0.04))
    add(tube("shift", [(-1.7, 1.9, 3.1), (-1.95, 3.0, 2.7)], 0.08, m["steel"], sides=4))
    add(cylinder("shift_knob", (-1.97, 3.1, 2.66), 0.2, 0.34, m["dark"], axis="y", segments=8, bevel=0.06))
    # Brackets down to the top tubes at both ends.
    add(box("tank_lug_back", (-0.95, 0.95, 0.15), (0.95, 1.5, 0.6), m["dark"], 0.05))


def saddle(m, add):
    """The sprung solo saddle: a leather seat on a steel pan, hinged at its nose on the top tubes, on two coil springs at its back."""
    x, y, z = SADDLE
    outline = [(0.45, z + 1.8, y - 0.12), (1.2, z + 0.5, y), (1.45, z - 1.0, y), (0.95, z - 1.8, y + 0.1)]
    add(hull("saddle", [(s * w, yy - d, zz) for (w, zz, yy) in outline for s in (-1, 1) for d in (0.0, 0.6)], m["leather"], 0.2))
    add(hull("saddle_pan", [(s * (w - 0.12), yy - d, zz + (0.1 if zz < z else -0.1)) for (w, zz, yy) in outline for s in (-1, 1) for d in (0.5, 0.68)], m["dark"], 0.0))
    add(box("saddle_hinge", (-0.95, 0.85, z + 1.45), (0.95, y - 0.55, z + 1.85), m["steel"], 0.05))
    for side in (-1, 1):
        spring(add, f"saddle_spring{side}", side * 0.85, SEAT_NODE[1] + 0.1, y - 0.62, z - 1.05, 0.3, m["steel"])
    add(plate_patch("saddle_patch", m["hide"]))


def plate_patch(name, mat):
    """A hide patch sewn over the saddle's left side."""
    x, y, z = SADDLE
    return hull(name, [(xx, y + d, zz) for (xx, zz) in ((0.25, z + 0.3), (1.15, z + 0.2), (1.3, z - 0.9), (0.3, z - 1.1)) for d in (-0.1, 0.05)], mat, 0.0)


def rear(m, add):
    """The rear fender of galvanised sheet with a patch, a small tube rack over it with a bedroll, a number plate under its end, and the
    toolbox hung on the left stay."""
    add(mudguard("rear_fender", REAR_AXLE, RADIUS + 0.35, 35, 182, 0.95, m["galv"]))
    add(mudguard("rear_fender_patch", REAR_AXLE, RADIUS + 0.41, 118, 146, 0.8, m["red"], steps=4))
    add(hull("tail_plate", [(s * 0.7, y, z + d) for s in (-1, 1) for (y, z) in ((-2.4, -10.72), (-1.35, -10.36)) for d in (0.0, -0.12)], m["paint"], 0.0))
    y = 1.2
    add(tube("rack", [(1.15, y, -6.3), (1.15, y, -10.1), (-1.15, y, -10.1), (-1.15, y, -6.3), (1.15, y, -6.3)], 0.12, m["steel"], sides=6))
    for i, x in enumerate((-0.5, 0.5)):
        add(box(f"rack_slat{i}", (x - 0.22, y - 0.04, -10.1), (x + 0.22, y + 0.06, -6.3), m["rust"], 0.0))
    for side in (-1, 1):
        add(tube(f"rack_leg_a{side}", [(side * 1.15, y, -9.5), (side * PLUNGER_X, -1.55, REAR_AXLE[2])], 0.1, m["steel"], sides=6))
        add(tube(f"rack_leg_b{side}", [(side * 1.15, y, -6.4), (side * 1.23, -0.58, -5.3)], 0.1, m["steel"], sides=6))
    add(cylinder("bedroll", (0.0, y + 0.62, -8.3), 0.55, 2.7, m["canvas"], axis="x", segments=10, bevel=0.15))
    for i, x in enumerate((-0.8, 0.8)):
        add(torus(f"bedroll_strap{i}", (x, y + 0.62, -8.3), 0.57, 0.06, m["strap"], axis="x", segments=10))
    add(box("toolbox", (1.2, -1.25, -6.3), (2.1, 0.05, -4.1), m["red"], 0.08))
    add(box("toolbox_lid", (1.15, 0.0, -6.36), (2.16, 0.2, -4.04), m["rust"], 0.04))
    add(box("toolbox_strap", (1.1, -1.3, -5.4), (2.21, 0.26, -5.05), m["strap"], 0.02))


def crankcase(m, add):
    """The engine's lower half and the gearbox behind it (the cylinders are the picked engine's own mesh): the crankcase with its front
    cover and a finned sump between the rails, the gearbox with the kick starter on its left and an air filter can on its top."""
    x, y, z = CRANKCASE
    e = m["engine"]
    add(cylinder("case", (0, y, z - 0.05), 1.62, 3.7, e, axis="z", segments=14, bevel=0.3))
    add(box("case_low", (-1.3, y - 1.7, z - 1.75), (1.3, y - 0.4, z + 1.65), e, 0.25))
    add(box("case_top", (-0.75, y + 1.2, z - 1.5), (0.75, y + 1.72, z + 1.5), e, 0.12))
    add(cylinder("case_front", (0, y, z + 1.85), 1.15, 0.3, m["steel"], axis="z", segments=14, bevel=0.08))
    for i in range(5):
        a = math.radians(72 * i + 20)
        add(cylinder(f"case_bolt{i}", (0.95 * math.cos(a), y + 0.95 * math.sin(a), z + 2.0), 0.1, 0.12, m["dark"], axis="z", segments=6, bevel=0.0))
    add(box("sump", (-0.82, y - 2.45, z - 1.6), (0.82, y - 1.6, z + 1.5), e, 0.12))
    for i in range(6):
        fz = z - 1.3 + 0.52 * i
        add(box(f"sump_fin{i}", (-0.9, y - 2.5, fz - 0.06), (0.9, y - 1.75, fz + 0.06), m["fins"], 0.0))
    add(box("gearbox", (-1.1, y - 1.5, z - 4.1), (1.1, y + 0.9, z - 1.7), e, 0.3))
    add(cylinder("gear_cover", (1.12, y - 0.5, z - 2.9), 0.85, 0.3, m["steel"], axis="x", segments=12, bevel=0.06))
    add(tube("kick", [(1.2, y - 0.5, z - 2.9), (1.6, y - 0.5, z - 2.9), (1.75, y + 1.0, z - 3.9), (2.35, y + 1.0, z - 3.9)], 0.1, m["steel"], sides=6))
    add(cylinder("filter", (0.0, y + 1.35, z - 2.9), 0.75, 0.9, m["rust"], axis="y", segments=12, bevel=0.1))
    add(cylinder("filter_lid", (0.0, y + 1.86, z - 2.9), 0.82, 0.14, m["dark"], axis="y", segments=12, bevel=0.03))
    plate(add, "gear_plate", (-1.22, y - 1.2, z - 3.8), (-1.08, y + 0.5, z - 2.0), m["red"], "x")


def drive(m, add):
    """The shaft drive on the right: a joint boot at the gearbox, the shaft's tube back to the bevel box and the round final drive housing
    at the rear hub."""
    x, y, z = -1.15, AXLE_Y, REAR_AXLE[2]
    add(cylinder("shaft_boot", (x, y, -3.4), 0.4, 0.8, m["hose"], axis="z", segments=10, bevel=0.1))
    add(tube("shaft", [(x, y, -3.2), (x, y, z + 0.6)], 0.24, m["steel"], sides=8))
    add(cylinder("bevel_box", (x, y, z + 0.95), 0.5, 1.1, m["engine"], axis="z", segments=10, bevel=0.1))
    add(cylinder("final_drive", (-0.93, y, z), 1.0, 0.66, m["engine"], axis="x", segments=14, bevel=0.12))
    add(cylinder("final_cap", (-1.3, y, z), 0.5, 0.2, m["steel"], axis="x", segments=8, bevel=0.04))


def exhaust(m, add):
    """Two low pipes from under the cylinders back along the rails to the rear axle's height (the engines' headers run into their front
    ends): the left one ends in a fishtail, the right one in a can of another make cut off square; their ends are MadBeepMod's outlets."""
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        run = [(x, -3.9, 3.0), (x, -3.9, -4.5), (x, ey, -6.5)]
        add(torus(f"pipe_clamp{side}", (x, -3.9, 2.9), 0.28, 0.07, m["steel"], axis="z", segments=10))
        add(tube(f"pipe_hanger{side}", [(x, ey + 0.1, -7.6), (side * PLUNGER_X, -4.4, REAR_AXLE[2] - 0.1)], 0.07, m["steel"], sides=4))
        if side > 0:
            add(tube(f"pipe{side}", run + [(x, ey, -8.2)], 0.26, m["pipe"]))
            tail = [(x + dx * w, ey + dy * h, z) for (z, w, h) in ((-8.1, 0.26, 0.26), (-9.84, 0.13, 0.62)) for dx in (-1, 1) for dy in (-1, 1)]
            add(hull(f"fishtail{side}", tail, m["rust"], 0.0))
            add(box(f"outlet{side}", (x - 0.06, ey - 0.5, -9.88), (x + 0.06, ey + 0.5, -9.7), m["black"], 0.0))
        else:
            add(tube(f"pipe{side}", run + [(x, ey, -7.7)], 0.26, m["pipe"]))
            add(cylinder(f"can{side}", (x, ey, -8.6), 0.42, 1.9, m["galv"], axis="z", segments=10, bevel=0.06))
            add(torus(f"can_band{side}", (x, ey, -8.3), 0.43, 0.06, m["rope"], axis="z", segments=10))
            add(tube(f"stub{side}", [(x, ey, -9.4), (x, ey, ez)], 0.24, m["rust"]))
            add(cylinder(f"outlet{side}", (x, ey, ez + 0.02), 0.17, 0.12, m["black"], axis="z", segments=8, bevel=0.0))


def controls(m, add):
    """The foot pegs on a bar under the gearbox, the brake pedal by the right one."""
    x, y, z = PEG
    add(tube("peg_bar", [(-x + 0.4, y, z), (x - 0.4, y, z)], 0.14, m["steel"], sides=6))
    for side in (-1, 1):
        add(cylinder(f"peg{side}", (side * x, y, z), 0.24, 1.0, m["rubber"], axis="x", segments=8, bevel=0.05))
        add(tube(f"peg_drop{side}", [(side * 1.1, RAIL_Y, z), (side * 1.3, y, z)], 0.12, m["steel"], sides=6))
    add(tube("brake", [(-1.4, -3.5, z - 1.7), (-2.3, -3.3, z - 1.2), (-2.6, -3.0, z + 0.9)], 0.08, m["steel"], sides=4))
    add(box("brake_pad", (-3.0, -3.08, z + 0.7), (-2.4, -2.94, z + 1.3), m["rust"], 0.0))


# --- the fork -----------------------------------------------------------------------------------------------------------------------------

def build_fork(m):
    """What turns with the steering, in place: the telescopic legs from the front axle to the yokes, the fender on its tube stays with a
    number plate along its top, the headlamp on two ears, the bars with their grips and levers."""
    parts = []
    add = parts.append
    ax, ay, az = FRONT_AXLE
    lx, ly, lz = LAMP
    at = lambda side, y, dz=0.0: (side * FORK_X, y, fork_z(y) + dz)
    for side in (-1, 1):
        add(tube(f"slider{side}", [at(side, ay - 0.35), at(side, 0.2)], 0.3, m["dark"] if side > 0 else m["rust"], sides=8))
        add(tube(f"gaiter{side}", [at(side, 0.1), at(side, 1.0)], 0.4, m["hose"], sides=8))
        for i, y in enumerate((0.25, 0.5, 0.75)):
            ring = torus(f"gaiter_rib{side}{i}", at(side, y), 0.41, 0.07, m["hose"], axis="y", segments=8)
            add(ring)
        add(tube(f"shroud{side}", [at(side, 0.95), at(side, FORK_TOP[0])], 0.34, m["olive"] if side > 0 else m["galv"], sides=8))
        add(cylinder(f"axle_nut{side}", (side * (FORK_X + 0.4), ay, az), 0.24, 0.3, m["steel"], axis="x", segments=6, bevel=0.0))
        # The headlamp's ear from the leg's shroud.
        add(hull(f"ear{side}", [(side * x, ly + dy, z) for (x, z, h) in ((FORK_X - 0.05, fork_z(ly), 0.5), (FORK_X + 0.07, fork_z(ly), 0.5),
                                                                        (0.78, lz - 1.2, 0.22), (0.92, lz - 1.2, 0.22)) for dy in (-h, h)], m["dark"], 0.0))
    add(tube("axle", [(-FORK_X - 0.45, ay, az), (FORK_X + 0.45, ay, az)], 0.15, m["steel"], sides=6))
    for name, y, mat in (("yoke_low", 0.95, m["steel"]), ("yoke_top", 3.72, m["dark"])):
        zc = fork_z(y + 0.14)
        add(hull(name, [(s * (FORK_X + 0.42), yy, zz) for s in (-1, 1) for yy in (y, y + 0.28) for zz in (zc - HEAD_BACK - 0.5, zc + 0.42)], mat, 0.08))
    add(cylinder("head_nut", (0, 4.08, fork_z(4.08) - HEAD_BACK), 0.3, 0.2, m["steel"], axis="y", segments=6, bevel=0.0))

    # The fender of red sheet, a looped stay from the axle round its front end and one round its back, a bracket up to the lower yoke.
    r = RADIUS + 0.35
    add(mudguard("fender", FRONT_AXLE, r, 28, 155, 0.95, m["red"]))
    for name, a in (("stay_front", 36), ("stay_back", 146)):
        edge = on_arc(FRONT_AXLE, 1.02, r - 0.2, a)
        over = on_arc(FRONT_AXLE, 0.72, r + 0.1, a)
        mirror = lambda p: (-p[0], p[1], p[2])
        add(tube(name, [(FORK_X - 0.05, ay, az), edge, over, mirror(over), mirror(edge), (-FORK_X + 0.05, ay, az)], 0.09, m["steel"], sides=6))
    top = on_arc(FRONT_AXLE, 0.0, r, 104)
    add(box("fender_bracket", (-0.5, top[1] - 0.1, top[2] - 0.25), (0.5, 1.05, top[2] + 0.25), m["steel"], 0.04))
    a, b = on_arc(FRONT_AXLE, 0.0, r, 78), on_arc(FRONT_AXLE, 0.0, r, 40)
    add(hull("number", [(s * 0.05, p[1] + dy, p[2]) for s in (-1, 1) for p, lift in ((a, 0.75), (b, 0.85)) for dy in (-0.25, lift)], m["paint"], 0.0))

    # The headlamp: a bucket close ahead of the legs, a ring round the glass, a peak over it.
    add(cylinder("lamp_bucket", (lx, ly, lz - 0.6), LAMP_RADIUS + 0.06, 1.1, m["dark"], axis="z", segments=14, bevel=0.08))
    add(frustum("lamp_back", (lx, ly, lz - 1.5), 0.5, LAMP_RADIUS + 0.03, 0.9, m["dark"], axis="z", segments=14))
    add(torus("lamp_ring", (lx, ly, lz - 0.08), LAMP_RADIUS + 0.02, 0.1, m["steel"], axis="z", segments=14))
    add(cylinder("lamp_glass", (lx, ly, lz - 0.05), LAMP_RADIUS - 0.06, 0.1, m["glass"], axis="z", segments=14, bevel=0.0))
    peak = [(lx + (LAMP_RADIUS + g) * math.sin(t), ly + (LAMP_RADIUS + g) * math.cos(t), z) for t in (-0.7, -0.25, 0.25, 0.7) for g in (0.04, 0.11)
            for z in (lz - 0.4, lz + 0.3)]
    add(hull("lamp_peak", peak, m["rust"], 0.0))

    # The bars: two risers on the top yoke, a tube swept wide and back to the grips, a lever outside each.
    gx, gy, gz = GRIP
    for side in (-1, 1):
        add(tube(f"riser{side}", [(side * 0.8, 3.95, fork_z(3.95) - 0.2), (side * 0.8, gy - 0.1, 5.3)], 0.14, m["steel"], sides=6))
        end, start = (side * (gx + 0.1), gy, gz - 0.62), (side * (gx - 0.1), gy, gz + 0.62)
        add(tube(f"grip{side}", [end, start], 0.21, m["rubber"] if side > 0 else m["strap"], sides=8))
        perch = (side * (gx - 0.25), gy + 0.02, gz + 1.05)
        add(cylinder(f"perch{side}", perch, 0.2, 0.3, m["dark"], axis="z", segments=6, bevel=0.0))
        add(tube(f"lever{side}", [perch, (side * (gx + 0.25), gy - 0.02, gz + 0.9), (side * (gx + 0.62), gy - 0.1, gz - 0.35)], 0.06, m["steel"], sides=4))
    add(tube("bars", [(-gx - 0.08, gy, gz - 0.5), (-gx + 0.12, gy, gz + 0.9), (-2.45, gy + 0.08, 4.7), (-1.0, gy - 0.1, 5.3), (1.0, gy - 0.1, 5.3),
                      (2.45, gy + 0.08, 4.7), (gx - 0.12, gy, gz + 0.9), (gx + 0.08, gy, gz - 0.5)], 0.13, m["steel"], sides=8))
    add(tube("cable", [(gx - 0.25, gy, gz + 1.2), (2.0, 3.6, 6.0), (FORK_X + 0.2, 1.6, fork_z(1.6) + 0.45), (FORK_X + 0.25, -1.6, fork_z(-1.6) + 0.4)],
             0.045, m["hose"], sides=4))
    return parts


# --- the engines --------------------------------------------------------------------------------------------------------------------------

def cylinders(add, m, big, carbs=True):
    """The two opposed cylinders along x through CYLINDER: a barrel in square fins, a head, the valve cover (the big engine's has two
    domes), a plug with its lead, the header from the head's front down into the body's pipe, and with carbs a carburettor behind each
    head with its hose to the filter can on the gearbox."""
    cy, cz = CYLINDER
    fin, half, head0, head1 = (1.2, 1.05, 2.7, 3.15) if big else (0.9, 0.8, 2.2, 2.6)
    fins = [1.6 + 0.24 * i for i in range(5 if big else 3)]
    xc = (head0 + head1) / 2
    for side in (-1, 1):
        s = lambda x0, x1: tuple(sorted((side * x0, side * x1)))
        add(cylinder(f"barrel{side}", (side * (1.4 + head0) / 2, cy, cz), 0.62 if big else 0.54, head0 - 1.35, m["engine"], axis="x", segments=10, bevel=0.0))
        for i, x in enumerate(fins):
            x0, x1 = s(x, x + 0.08)
            add(box(f"fin{side}{i}", (x0, cy - fin, cz - fin), (x1, cy + fin, cz + fin), m["fins"], 0.0))
        x0, x1 = s(head0, head1)
        add(box(f"head{side}", (x0, cy - half, cz - half), (x1, cy + half, cz + half), m["engine"], 0.12))
        if big:
            for i, x in enumerate((2.82, 3.0)):
                x0, x1 = s(x, x + 0.08)
                add(box(f"head_fin{side}{i}", (x0, cy - fin, cz - fin), (x1, cy + fin, cz + fin), m["fins"], 0.0))
            for i, dz in enumerate((-0.52, 0.52)):
                add(cylinder(f"cover{side}{i}", (side * 3.34, cy, cz + dz), 0.5, 0.5, m["steel"] if side > 0 else m["rust"], axis="x", segments=10, bevel=0.14))
            x0, x1 = s(2.95, 3.42)
            add(box(f"cover_band{side}", (x0, cy - 0.22, cz - 0.7), (x1, cy + 0.22, cz + 0.7), m["dark"], 0.05))
        else:
            x0, x1 = s(head1 - 0.05, REACH_500)
            add(box(f"cover{side}", (x0, cy - 0.6, cz - 0.6), (x1, cy + 0.6, cz + 0.6), m["steel"] if side > 0 else m["rust"], 0.14))
        add(cylinder(f"plug{side}", (side * xc, cy + half + 0.15, cz), 0.1, 0.4, m["glass"], axis="y", segments=6, bevel=0.0))
        add(tube(f"lead{side}", [(side * xc, cy + half + 0.33, cz), (side * 1.8, cy + half + 0.75, cz - 0.3), (side * 0.7, -0.15, CRANKCASE[2])], 0.05,
                 m["hose"], sides=4))
        front = cz + half
        add(tube(f"header{side}", [(side * xc, cy - 0.3, front - 0.15), (side * xc, cy - 0.4, front + 0.5), (side * (xc - 0.15), -3.25, front + 0.9),
                                   (side * EXHAUST_END[0], -3.9, 3.35), (side * EXHAUST_END[0], -3.9, 2.6)], 0.28 if big else 0.22, m["pipe"]))
        if carbs:
            zb = cz - fin
            add(tube(f"inlet{side}", [(side * xc, cy + 0.35, cz - half + 0.1), (side * xc, cy + 0.6, zb - 0.25)], 0.2, m["steel"], sides=6))
            add(box(f"carb{side}", (side * xc - 0.3, cy + 0.2, zb - 0.8), (side * xc + 0.3, cy + 1.05, zb - 0.2), m["steel"], 0.06))
            add(cylinder(f"carb_bowl{side}", (side * xc, cy + 0.02, zb - 0.5), 0.26, 0.45, m["rust"], axis="y", segments=8, bevel=0.04))
            add(cylinder(f"carb_slide{side}", (side * xc, cy + 1.25, zb - 0.5), 0.18, 0.45, m["steel"], axis="y", segments=6, bevel=0.0))
            add(tube(f"carb_hose{side}", [(side * xc, cy + 0.65, zb - 0.75), (side * 1.55, -0.75, -0.9), (side * 0.55, -0.3, -1.75)], 0.14, m["hose"], sides=6))


def build_500(m):
    """The 500: small short cylinders, ending at +-REACH_500."""
    parts = []
    cylinders(parts.append, m, False)
    return parts


def build_750(m):
    """The 750: big finned cylinders with domed valve covers, ending at +-REACH_750."""
    parts = []
    cylinders(parts.append, m, True)
    return parts


def build_blown(m):
    """The blown 750: its cylinders without their carburettors, fed by a scrap blower on the crankcase under the tank (a ribbed case
    along z on a foot, belted from a pulley on the crankcase's front) through a pipe to each head; the blower breathes through one
    carburettor and a pod filter at its back."""
    parts = []
    add = parts.append
    cylinders(add, m, True, carbs=False)
    cy, cz = CYLINDER
    y, z0, z1 = 0.5, 0.45, 2.7
    add(cylinder("blower", (0, y, (z0 + z1) / 2), 0.6, z1 - z0, m["blower"], axis="z", segments=12, bevel=0.06))
    for i in range(5):
        z = z0 + 0.3 + 0.42 * i
        add(box(f"blower_rib{i}", (-0.68, y - 0.68, z - 0.05), (0.68, y + 0.68, z + 0.05), m["fins"], 0.0))
    add(box("blower_foot", (-0.5, CRANKCASE[1] + 1.5, z0 + 0.3), (0.5, y - 0.3, z1 - 0.3), m["rust"], 0.04))
    for side in (-1, 1):
        add(tube(f"runner{side}", [(side * 0.45, y, 1.3), (side * 1.9, y - 0.1, 1.3), (side * 2.92, cy + 1.6, cz), (side * 2.92, cy + 0.95, cz)], 0.22,
                 m["steel"] if side > 0 else m["pipe"]))
        add(torus(f"runner_clamp{side}", (side * 1.6, y - 0.08, 1.3), 0.24, 0.06, m["rope"], axis="x", segments=8))
    # The drive: a pulley on the blower's shaft and one on the crank ahead of the front cover, a belt round both.
    pz, crank = 3.2, CRANKCASE[1]
    add(tube("blower_shaft", [(0, y, z1 - 0.1), (0, y, pz + 0.14)], 0.12, m["steel"], sides=6))
    add(tube("crank_shaft", [(0, crank, 2.9), (0, crank, pz + 0.14)], 0.14, m["steel"], sides=6))
    add(cylinder("blower_pulley", (0, y, pz), 0.38, 0.2, m["steel"], axis="z", segments=10, bevel=0.03))
    add(cylinder("crank_pulley", (0, crank, pz), 0.6, 0.2, m["steel"], axis="z", segments=10, bevel=0.03))
    for i, side in enumerate((-1, 1)):
        add(hull(f"belt{i}", [(side * (r + d), yy, pz + dz) for (yy, r) in ((crank, 0.6), (y, 0.38)) for d in (0.0, 0.07) for dz in (-0.07, 0.07)],
                 m["hose"], 0.0))
    # The carburettor and its filter behind the blower.
    add(box("blown_carb", (-0.3, y - 0.3, z0 - 0.65), (0.3, y + 0.45, z0 + 0.1), m["steel"], 0.06))
    add(cylinder("blown_bowl", (0.0, y - 0.45, z0 - 0.3), 0.24, 0.4, m["rust"], axis="y", segments=8, bevel=0.04))
    add(frustum("blown_filter", (0.0, y + 0.1, z0 - 1.05), 0.5, 0.34, 0.8, m["red"], axis="z", segments=10))
    return parts


# --- the wheels ---------------------------------------------------------------------------------------------------------------------------

def build_wheel(m, knobby, centre=(0, 0, 0), axis="x", tag=""):
    """A spoked wheel, its axle along a game axis through centre: a drum brake on its high side, a flange on the other, twenty laced
    spokes to a steel rim. The road tyre has three ribs round it; the knobby one a row of blocks down its middle and lugs wrapped over its
    shoulders."""
    parts = []
    add = parts.append
    width = TYRE_KNOBBY if knobby else TYRE
    h, r = width / 2, RADIUS - (0.3 if knobby else 0.05)
    half = [(RIM - 0.12, -0.42), (RIM + 0.12, -h * 0.92), (r - 0.5, -h), (r - 0.18, -h * 0.78), (r - 0.03, -h * 0.42)]
    add(lathe(f"{tag}tyre", half + [(r, 0.0)] + [(rr, -hh) for rr, hh in reversed(half)], m["rubber"], axis, centre, 24))
    if knobby:
        blocks(add, f"{tag}knob", m["rubber"], axis, centre, r - 0.06, RADIUS, 20, [(-0.24, 0.24, 0.0)], 0.085)
        blocks(add, f"{tag}lug", m["rubber"], axis, centre, RADIUS - 0.8, RADIUS - 0.1, 20, [(-h + 0.03, -0.34, 0.5), (0.34, h - 0.03, 0.5)], 0.085)
    else:
        for i, (x, top) in enumerate(((-0.32, RADIUS - 0.04), (0.0, RADIUS), (0.32, RADIUS - 0.04))):
            add(lathe(f"{tag}rib{i}", [(r - 0.08, x - 0.13), (top, x - 0.08), (top, x + 0.08), (r - 0.08, x + 0.13)], m["rubber"], axis, centre, 24))
    rim = [(RIM + 0.14, -0.5), (RIM + 0.14, -0.4), (RIM - 0.08, -0.3), (RIM - 0.08, 0.3), (RIM + 0.14, 0.4), (RIM + 0.14, 0.5), (RIM - 0.2, 0.45),
           (RIM - 0.28, 0.25), (RIM - 0.28, -0.25), (RIM - 0.2, -0.45)]
    add(lathe(f"{tag}rim", rim, m["rim"], axis, centre, 20))
    along = lambda d: spin_point(axis, centre, d, 0.0, 0.0)
    add(cylinder(f"{tag}hub", centre, 0.32, 1.24, m["dark"], axis=axis, segments=8, bevel=0.0))
    add(cylinder(f"{tag}drum", along(0.26), 1.0, 0.5, m["engine"], axis=axis, segments=14, bevel=0.08))
    add(cylinder(f"{tag}drum_plate", along(0.33), 0.72, 0.5, m["dark"], axis=axis, segments=12, bevel=0.03))
    add(cylinder(f"{tag}flange", along(-0.44), 0.55, 0.1, m["engine"], axis=axis, segments=10, bevel=0.0))
    for i in range(10):
        a = 2 * math.pi * i / 10
        lace = 0.4 if i % 2 else -0.4
        add(tube(f"{tag}spoke_a{i}", [spin_point(axis, centre, 0.44, 0.94, a), spin_point(axis, centre, 0.12, RIM - 0.2, a + lace)], 0.045, m["steel"], sides=4))
        b = a + math.pi / 10
        add(tube(f"{tag}spoke_b{i}", [spin_point(axis, centre, -0.44, 0.5, b), spin_point(axis, centre, -0.12, RIM - 0.2, b - lace * 1.3)], 0.045,
                 m["steel"], sides=4))
    return parts


# --- the sidecar --------------------------------------------------------------------------------------------------------------------------

def build_sidecar(m):
    """The sidecar's chassis: a loop of tube under the tub with two cross tubes, joined to the bike's frame by two low struts that pass
    under its right pipe to the lower rail and two raised ones (to the right down tube and to the frame under the saddle's back); a
    trailing arm and a cross tube carry the wheel's stub axle, and a fender of rusty sheet stands over the wheel on two stays."""
    parts = []
    add = parts.append
    t, y = m["dark"], RAIL_Y
    x0, x1 = TUB_X + 2.0, TUB_X - 2.2
    add(tube("loop", [(x0, y, -8.5), (x0, y, 5.3), (x0 - 0.6, y, 6.0), (x1 + 0.6, y, 6.0), (x1, y, 5.3), (x1, y, -8.5), (x0, y, -8.5)], 0.25, t))
    for i, z in enumerate((2.3, -3.0)):
        add(tube(f"cross{i}", [(x1, y, z), (x0, y, z), (-3.0, y - 0.35, z), (-1.0, y - 0.25, z)], 0.19, m["steel"]))
        add(cylinder(f"clamp{i}", (-1.1, y - 0.1, z), 0.36, 0.5, m["rust"], axis="z", segments=8, bevel=0.04))
    ax, ay, az = SIDE_AXLE
    add(tube("axle_cross", [(x0, y, az), (x1, y, az), (x1 - 0.75, ay, az), (ax - 0.85, ay, az)], 0.2, m["steel"]))
    add(tube("arm", [(x1, y, -0.8), (x1 - 0.75, ay, az)], 0.22, t))
    add(cylinder("axle_cap", (ax - 0.85, ay, az), 0.3, 0.24, m["rust"], axis="x", segments=6, bevel=0.0))
    spring(add, "side_spring", x1 - 0.72, ay + 0.3, ay + 1.9, az, 0.3, m["steel"], coils=4)
    add(tube("spring_post", [(x1 - 0.72, ay, az), (x1 - 0.72, ay + 2.1, az)], 0.12, m["dark"], sides=6))
    # The raised struts: out from the loop's inner rail, then up to the bike's frame.
    add(tube("strut_front", [(x0, y, 5.2), (-4.15, y + 0.15, 5.4), (-1.0, 0.3, 4.65)], 0.18, m["steel"]))
    add(tube("strut_back", [(x0, y, -4.6), (-4.15, y + 0.15, -4.5), (-SEAT_NODE[0] - 0.1, SEAT_NODE[1] - 0.15, SEAT_NODE[2] - 0.15)], 0.18, m["steel"]))
    for i, at in enumerate(((-1.0, 0.3, 4.65), (-1.1, 0.25, -3.65))):
        add(torus(f"strut_wire{i}", at, 0.3, 0.07, m["rope"], axis="y", segments=8))
    # The fender and its stays; a step of chequer plate between the bike and the tub.
    r = RADIUS + 0.35
    add(mudguard("side_fender", SIDE_AXLE, r, 18, 172, 1.0, m["rust"]))
    add(mudguard("side_fender_patch", SIDE_AXLE, r + 0.06, 60, 92, 0.85, m["galv"], steps=4))
    for i, a in enumerate((42, 138)):
        foot = on_arc(SIDE_AXLE, ax + 1.02, r - 0.3, a)
        add(tube(f"fender_stay{i}", [(x1, y, foot[2]), (ax + 1.05, y + 0.2, foot[2]), foot, on_arc(SIDE_AXLE, ax + 0.7, r + 0.1, a),
                                     on_arc(SIDE_AXLE, ax - 0.7, r + 0.1, a)], 0.1, m["steel"], sides=6))
    add(box("step", (-4.2, y + 0.2, -1.6), (-2.5, y + 0.34, 1.2), m["plate"], 0.03))
    for i, z in enumerate((-1.2, 0.8)):
        add(tube(f"step_arm{i}", [(x0, y, z), (-2.6, y + 0.12, z)], 0.12, m["steel"], sides=6))
    return parts


def tub_beam(z):
    """The tub's half width, bottom and rim at z: straight sides drawn in a little at the tail, a nose tapering round and up."""
    if z > 2.0:
        s = min(1.0, (z - 2.0) / (TUB_FRONT - 0.1 - 2.0))
        return max(0.45, TUB_HALF * math.sqrt(max(0.0, 1 - s * s))), TUB_FLOOR - 0.2 + 2.2 * s ** 2.2, TUB_RIM - 1.2 * s * s
    if z < -8.0:
        s = (-8.0 - z) / 1.5
        return TUB_HALF - 0.5 * s * s, TUB_FLOOR - 0.2 + 0.6 * s * s, TUB_RIM
    return TUB_HALF, TUB_FLOOR - 0.2, TUB_RIM


def tub_u(z, inset=0.0):
    """The tub's section at z from the +x rim round the bottom to the -x one (inset: that far inside the skin)."""
    b, lo, hi = tub_beam(z)
    b, lo = b - inset, lo + inset
    c1, c2, h1, h2 = min(0.3, b * 0.15), min(1.0, b * 0.45), min(1.0, (hi - lo) * 0.4), min(0.3, (hi - lo) * 0.12)
    half = [(b, hi), (b, lo + h1), (b - c1, lo + h2), (b - c2, lo)]
    return [(TUB_X + x, y, z) for x, y in half] + [(TUB_X - x, y, z) for x, y in reversed(half)]


TUB_STATIONS = [TUB_BACK, -9.0, -8.5, -8.0, -5.0, -1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 7.6, 8.1, TUB_FRONT - 0.1]
DECK_BACK = 2.3


def deck_ring(z):
    b, _, hi = tub_beam(z)
    bb, y0, crown = b + 0.06, hi - 0.3, 0.1 + 0.55 * b / TUB_HALF
    top = [(bb, y0), (bb, hi + 0.1), (0.6 * bb, hi + 0.1 + 0.75 * crown), (0.0, hi + 0.1 + crown), (-0.6 * bb, hi + 0.1 + 0.75 * crown), (-bb, hi + 0.1),
           (-bb, y0)]
    under = [(-bb + 0.1, y0), (-bb + 0.1, hi + 0.02), (-0.6 * bb, hi + 0.75 * crown), (0.0, hi + crown), (0.6 * bb, hi + 0.75 * crown), (bb - 0.1, hi + 0.02),
             (bb - 0.1, y0)]
    return [(TUB_X + x, y, z) for x, y in top + under]


def tub_shell(add, m, skin, lining, deck):
    """The boat: a skin of sheet 0.15 thick (skin outside, lining inside) open on top, closed at the tail by a board and at the nose by a
    steel cup, a crowned deck of another sheet over the nose from DECK_BACK, and the floor's boards."""
    t = 0.15
    rings = [tub_u(z) + tub_u(z, t)[::-1] for z in TUB_STATIONS]
    add(loft("tub", rings, [skin, lining], index=lambda k: 0 if k < 7 else 1))
    mid = lambda z: [tuple((a + b) / 2 for a, b in zip(p, q)) for p, q in zip(tub_u(z), tub_u(z, t))]
    add(hull("tub_tail", [(x, min(y, TUB_RIM - 0.06), z) for z in (TUB_BACK + 0.06, TUB_BACK + 0.22) for x, y, _ in mid(z)], skin, 0.0))
    zs = [DECK_BACK] + [z for z in TUB_STATIONS if z > DECK_BACK + 0.2]
    add(loft("deck", [deck_ring(z) for z in zs], deck))
    tip = TUB_STATIONS[-1]
    cup = [(TUB_X, sum(tub_beam(tip)[1:]) / 2 + 0.2, TUB_FRONT)]
    for z in (tip - 0.4, tip - 0.02):
        b, lo, hi = tub_beam(z)
        cup += [(TUB_X + sx * (b + 0.12), y, z) for sx in (-1, 1) for y in (lo + 0.5, hi + 0.15)] + [(TUB_X, lo - 0.06, z), (TUB_X, hi + 0.42, z)]
    add(hull("tub_nose", cup, m["steel"], 0.0))
    add(box("tub_floor", (TUB_X - TUB_HALF + 0.5, TUB_FLOOR - 0.12, -8.1), (TUB_X + TUB_HALF - 0.5, TUB_FLOOR, 3.4), m["deck"], 0.03))


def build_tub(m):
    """The passenger's tub: the boat in olive sheet with a grey deck, a raised seat (a plank box under a leather cushion) with a tall backrest stayed
    from the deck over the tail, a foot well of scrap sheet under the floor for the passenger's shins, a padded rim, a grab rail on the deck's edge and one on the outer side, a patch or two, and
    the spare wheel upright on the tail, bolted through its hub and lashed with rope."""
    parts = []
    add = parts.append
    tub_shell(add, m, m["olive"], m["paint"], m["grey"])
    x0, x1 = TUB_X - TUB_HALF, TUB_X + TUB_HALF
    # The seat: a plank box on the floor under a leather cushion, a tall backrest leaning on two stays from the tail's deck.
    za, zb = CUSHION_Z
    add(box("seat_base", (x0 + 0.55, TUB_FLOOR - 0.05, za + 0.15), (x1 - 0.55, CUSHION_TOP - 0.45, zb - 0.15), m["crate"], 0.05))
    add(box("seat_edge", (x0 + 0.45, CUSHION_TOP - 1.0, zb - 0.3), (x1 - 0.45, CUSHION_TOP - 0.4, zb - 0.08), m["post"], 0.04))
    add(box("cushion", (x0 + 0.35, CUSHION_TOP - 0.55, za), (x1 - 0.35, CUSHION_TOP, zb), m["leather"], 0.2))
    lean = 0.5
    back = [(x, y, z) for x in (x0 + 0.45, x1 - 0.45) for (y, z) in ((CUSHION_TOP - 0.4, BACKREST_Z), (BACKREST_TOP, BACKREST_Z - lean),
                                                                   (CUSHION_TOP - 0.4, BACKREST_Z - 0.5), (BACKREST_TOP, BACKREST_Z - lean - 0.5))]
    add(hull("backrest", back, m["leather"], 0.18))
    add(box("backrest_board", (x0 + 0.6, CUSHION_TOP - 0.2, BACKREST_Z - 0.75), (x1 - 0.6, TUB_RIM + 0.3, BACKREST_Z - 0.45), m["post"], 0.04))
    for side in (-1, 1):
        add(tube(f"backrest_stay{side}", [(TUB_X + side * 1.9, BACKREST_TOP - 0.5, BACKREST_Z - lean - 0.4), (TUB_X + side * 1.95, TUB_RIM + 0.05, TUB_BACK + 0.25)],
                 0.12, m["steel"], sides=6))
    add(box("tail_deck", (x0 - 0.08, TUB_RIM - 0.12, TUB_BACK - 0.06), (x1 + 0.08, TUB_RIM + 0.1, BACKREST_Z - 0.6), m["rust"], 0.04))
    # The foot well under the floor: a box of scrap sheet hiding the passenger's shins.
    add(box("well", (TUB_X - 1.6, WELL_BOTTOM, -6.9), (TUB_X + 1.6, TUB_FLOOR - 0.1, -3.3), m["rust"], 0.1))
    plate(add, "well_patch", (TUB_X - 1.74, WELL_BOTTOM + 0.3, -6.2), (TUB_X - 1.57, -4.5, -4.0), m["galv"], "x")
    for side, x in ((-1, x0 + 0.07), (1, x1 - 0.07)):
        add(tube(f"coaming{side}", [(x, TUB_RIM, BACKREST_Z - 0.6), (x, TUB_RIM, DECK_BACK + 0.1)], 0.16, m["strap"], sides=6))
    add(tube("grab", [(x0 + 0.4, TUB_RIM, DECK_BACK + 0.4), (x0 + 0.6, TUB_RIM + 1.3, DECK_BACK - 0.1), (x1 - 0.6, TUB_RIM + 1.3, DECK_BACK - 0.1),
                      (x1 - 0.4, TUB_RIM, DECK_BACK + 0.4)], 0.12, m["steel"], sides=6))
    add(tube("side_rail", [(x0 - 0.05, TUB_RIM - 0.9, -1.0), (x0 - 0.3, TUB_RIM - 0.6, -1.4), (x0 - 0.3, TUB_RIM - 0.6, -5.2), (x0 - 0.05, TUB_RIM - 0.9, -5.6)],
             0.1, m["steel"], sides=6))
    plate(add, "tub_patch", (x0 - 0.1, -2.6, -3.4), (x0 + 0.04, -0.7, -0.4), m["rust"], "x")
    plate(add, "tub_patch2", (x1 - 0.04, -2.9, -7.6), (x1 + 0.1, -1.4, -5.6), m["galv"], "x")
    add(box("nose_strap", (TUB_X - 0.2, tub_beam(5.0)[2] + 0.3, 4.2), (TUB_X + 0.2, tub_beam(5.0)[2] + 0.82, 4.6), m["steel"], 0.03))
    # The spare.
    sx, sy, sz = SPARE
    parts.extend(build_wheel(m, False, SPARE, "z", "spare_"))
    add(tube("spare_bolt", [(sx, sy, TUB_BACK + 0.1), (sx, sy, sz - 0.86)], 0.14, m["steel"], sides=6))
    add(cylinder("spare_nut", (sx, sy, sz - 0.7), 0.45, 0.16, m["rust"], axis="z", segments=6, bevel=0.0))
    for i, dx in enumerate((-1.3, 1.3)):
        top = sy + math.sqrt(RADIUS ** 2 - dx ** 2)
        add(tube(f"spare_rope{i}", [(sx + dx, TUB_RIM + 0.1, TUB_BACK + 0.9), (sx + dx, top + 0.06, sz + 0.55), (sx + dx, top + 0.06, sz - 0.55),
                                    (sx + dx * 0.25, sy + 0.3, sz - 0.72)], 0.08, m["rope"], sides=4))
    return parts


def build_gun(m):
    """The gunner's tub: the boat in riveted plating under a rusty deck, scrap armour standing proud of its sides and nose and over its
    rim, a bench across it on two boards (the gunner faces the tail), and behind the bench a braced column up to the ring the turret's
    foot stands on; a quiver of bolts on the bike's side."""
    parts = []
    add = parts.append
    tub_shell(add, m, m["plating"], m["paint"], m["rust"])
    x0, x1 = TUB_X - TUB_HALF, TUB_X + TUB_HALF
    sheets = [m["grey"], m["rust"], m["plate"], m["galv"], m["red"]]
    spans = ((-9.3, -5.5, 1.7, -2.6), (-5.35, -1.6, 2.0, -3.0), (-1.45, 2.2, 1.6, -2.4), (2.35, 4.6, 1.1, -1.9), (4.75, 6.6, 0.6, -1.2))
    for side in (-1, 1):
        for i, (za, zb, top, low) in enumerate(spans):
            pts = [(TUB_X + side * (tub_beam(z)[0] + d), y, z) for z in (za, zb) for d in (0.08, 0.22)
                   for y in (max(low, tub_beam(z)[1] + 0.9), top - (0.25 if (z == zb) == (i % 2 == 0) else 0.0))]
            add(hull(f"armour{side}{i}", pts, sheets[(i + (side > 0) * 2) % len(sheets)], 0.0))
            for k, z in enumerate((za + 0.3, zb - 0.3)):
                add(cylinder(f"armour_bolt{side}{i}{k}", (TUB_X + side * (tub_beam(z)[0] + 0.22), top - 0.55, z), 0.12, 0.14, m["steel"], axis="x", segments=6,
                             bevel=0.0))
    prow = [(TUB_X + s * (tub_beam(z)[0] + g), y, z + g) for (z, ya, yb) in ((6.75, -1.3, 0.3), (TUB_FRONT - 0.25, -1.5, -0.2)) for s in (-1, 1) for g in (0.1, 0.24)
            for y in (ya, yb)]
    add(hull("prow", prow, m["dark"], 0.0))
    add(box("tail_deck", (x0 - 0.08, TUB_RIM - 0.12, TUB_BACK - 0.06), (x1 + 0.08, TUB_RIM + 0.1, -7.6), m["plate"], 0.04))
    # The bench.
    bx, by, bz = BENCH
    add(box("bench_board", (x0 - 0.05, by - 0.5, bz - 1.05), (x1 + 0.05, by - 0.28, bz + 1.05), m["post"], 0.04))
    add(box("bench", (x0 + 0.25, by - 0.32, bz - 1.0), (x1 - 0.25, by, bz + 1.0), m["leather"], 0.12))
    for i, x in enumerate((x0 + 0.5, x1 - 0.8)):
        add(box(f"bench_leg{i}", (x, TUB_FLOOR - 0.05, bz - 0.8), (x + 0.3, by - 0.45, bz + 0.8), m["wood"], 0.04))
    add(box("foot_plate", (TUB_X - 1.5, TUB_FLOOR - 0.04, GUNNER_FEET[2] - 1.9), (TUB_X + 1.5, TUB_FLOOR + 0.07, GUNNER_FEET[2] + 0.6), m["plate"], 0.02))
    # The pedestal.
    tx, ty, tz = TURRET
    add(cylinder("column", (tx, (TUB_FLOOR + ty) / 2 - 0.15, tz), 0.45, ty - TUB_FLOOR - 0.3, m["rust"], axis="y", segments=10, bevel=0.0))
    add(cylinder("column_foot", (tx, TUB_FLOOR + 0.12, tz), 1.0, 0.3, m["plate"], axis="y", segments=10, bevel=0.04))
    add(cylinder("column_sleeve", (tx, 1.2, tz), 0.56, 0.9, m["steel"], axis="y", segments=10, bevel=0.05))
    add(cylinder("ring", (tx, ty - 0.2, tz), 1.15, 0.4, m["steel"], axis="y", segments=14, bevel=0.06))
    add(frustum("ring_neck", (tx, ty - 0.75, tz), 0.5, 1.0, 0.7, m["dark"], axis="y", segments=10))
    for i, (x, z) in enumerate(((x0 + 0.1, -8.2), (x1 - 0.1, -8.2), (x0 + 0.1, -3.4), (x1 - 0.1, -3.4))):
        add(tube(f"brace{i}", [(tx, 1.3, tz), (x, TUB_RIM, z)], 0.13, m["steel"], sides=6))
    add(box("quiver", (x1 + 0.24, -1.2, -8.6), (x1 + 0.95, 1.3, -7.5), m["leather"], 0.1))
    for i, (dx, z) in enumerate(((0.45, -8.3), (0.7, -7.9), (0.5, -7.75))):
        add(tube(f"bolt{i}", [(x1 + dx, 1.1, z), (x1 + dx + 0.03, 2.3, z - 0.1)], 0.06, m["wood"], sides=4))
    return parts


def build_cargo(m):
    """The cargo box in the tub's place: plank sides on corner posts over a board floor, one side's planks replaced by a galvanised
    sheet, a tarp over the load held by two straps, a jerrycan and a sack roped on top, a shovel on the outer side."""
    parts = []
    add = parts.append
    (x0, x1), (z0, z1) = CARGO_X, CARGO_Z
    lo, wall = TUB_FLOOR - 0.2, 0.75
    add(box("box_floor", (x0 + 0.1, lo, z0 + 0.1), (x1 - 0.1, TUB_FLOOR, z1 - 0.1), m["deck"], 0.03))
    rows = ((TUB_FLOOR - 0.1, -2.2), (-2.08, -0.75), (-0.63, wall))
    for i, (ya, yb) in enumerate(rows):
        add(box(f"plank_out{i}", (x0, ya, z0 + 0.12), (x0 + 0.22, yb, z1 - 0.12), m["wood"] if i != 1 else m["crate"], 0.04))
        add(box(f"plank_back{i}", (x0 + 0.12, ya, z0), (x1 - 0.12, yb, z0 + 0.22), m["crate"] if i != 2 else m["wood"], 0.04))
        add(box(f"plank_front{i}", (x0 + 0.12, ya, z1 - 0.22), (x1 - 0.12, yb, z1), m["wood"], 0.04))
        if i != 1:
            add(box(f"plank_in{i}", (x1 - 0.22, ya, z0 + 0.12), (x1, yb, z1 - 0.12), m["wood"], 0.04))
    add(box("sheet_in", (x1 - 0.12, -2.3, z0 + 0.5), (x1 + 0.04, -0.5, z1 - 0.5), m["galv"], 0.02))
    for i, (x, z) in enumerate(((x0, z0), (x0, z1), (x1, z0), (x1, z1), (x0, -1.0), (x1, -1.0))):
        sx, sz = (1 if x == x0 else -1), (1 if z == z0 else -1 if z == z1 else 0)
        a, b = sorted((x - sx * 0.09, x + sx * 0.42))
        c, d = (z - 0.25, z + 0.25) if sz == 0 else sorted((z - sz * 0.07, z + sz * 0.42))
        add(box(f"box_post{i}", (a, lo - 0.05, c), (b, wall + 0.12, d), m["post"], 0.05))
    plate(add, "box_patch", (x0 - 0.1, -2.9, 2.2), (x0 + 0.04, -1.2, 5.2), m["rust"], "x")
    # The load under its tarp.
    add(box("tarp", (x0 + 0.05, wall - 0.5, z0 + 0.05), (x1 - 0.05, CARGO_TOP, z1 - 0.05), m["canvas"], 0.3))
    add(box("tarp_hump", (x0 + 0.7, CARGO_TOP - 0.3, -2.2), (x1 - 0.8, CARGO_TOP + 0.45, 2.6), m["canvas"], 0.4))
    for i, z in enumerate((-5.6, 4.4)):
        add(box(f"box_strap{i}", (x0 - 0.14, -1.6, z - 0.2), (x1 + 0.14, CARGO_TOP + 0.05, z + 0.2), m["strap"], 0.03))
        add(box(f"box_buckle{i}", (x0 + 1.0, CARGO_TOP + 0.03, z - 0.28), (x0 + 1.5, CARGO_TOP + 0.13, z + 0.28), m["steel"], 0.02))
    cx = (x0 + x1) / 2
    add(box("can", (cx - 1.9, CARGO_TOP - 0.05, -8.3), (cx - 0.5, CARGO_TOP + 2.3, -5.9), m["red"], 0.2))
    for i, z in enumerate((-7.7, -7.1, -6.5)):
        add(tube(f"can_handle{i}", [(cx - 1.55, CARGO_TOP + 2.25, z), (cx - 1.45, CARGO_TOP + 2.6, z), (cx - 0.95, CARGO_TOP + 2.6, z), (cx - 0.85, CARGO_TOP + 2.25, z)],
                 0.07, m["red"], sides=4))
    add(cylinder("can_cap", (cx - 1.2, CARGO_TOP + 2.4, -8.0), 0.22, 0.3, m["steel"], axis="y", segments=8, bevel=0.03))
    add(box("sack", (cx - 0.2, CARGO_TOP - 0.1, -8.4), (cx + 2.0, CARGO_TOP + 1.3, -6.0), m["mat"], 0.5))
    add(tube("load_rope", [(x0 - 0.05, -0.2, -7.2), (x0 + 0.05, CARGO_TOP + 0.1, -7.2), (cx - 1.92, CARGO_TOP + 0.4, -7.2), (cx - 1.92, CARGO_TOP + 2.36, -7.2),
                           (cx - 0.48, CARGO_TOP + 2.36, -7.2), (cx - 0.2, CARGO_TOP + 1.36, -7.2), (cx + 1.9, CARGO_TOP + 1.36, -7.2),
                           (x1 - 0.05, CARGO_TOP + 0.1, -7.2), (x1 + 0.05, -0.2, -7.2)], 0.08, m["rope"], sides=4))
    crate(add, "small_crate", (cx - 1.6, CARGO_TOP - 0.05, 4.9), (cx + 1.0, CARGO_TOP + 1.3, 6.5), m["crate"], m["dark"], slat=0.2)
    return parts


# --- armour -------------------------------------------------------------------------------------------------------------------------------

def build_armour_scrap(m):
    """The scrap plates on the body (armourkit's scrap tier), small and clear of the rider's knees and feet, the fork's sweep and the
    sidecar's struts: a sheet on each side of the tank ahead of the knees (behind the gear lever on the right), one over the toolbox on
    the left and one over the shaft drive on the right."""
    parts = []
    add = parts.append
    ak.panel(add, m, "scrap", "tank_l", ak.rect("x", 1.5, (1.7, 2.0), (2.8, 3.5)), "+x")
    ak.panel(add, m, "scrap", "tank_r", [(-1.45, 1.8, 3.7), (-1.45, 2.9, 3.7), (-1.18, 2.9, 4.7), (-1.18, 1.8, 4.7)], "-x")
    ak.panel(add, m, "scrap", "toolbox", ak.rect("x", 2.21, (-1.4, -6.5), (0.3, -4.3)), "+x")
    ak.panel(add, m, "scrap", "shaft", ak.rect("x", -1.68, (-3.2, -6.4), (-2.2, -3.8)), "-x")
    return parts


def build_armour_scrap_fork(m):
    """The scrap headlamp guard, on the fork: odd bars welded across the lamp's face on two uprights resting on its ring."""
    parts = []
    lx, ly, lz = LAMP
    ak.grille(parts.append, m, "scrap", "lamp_guard", ak.rect("z", lz - 0.12, (-0.9, ly - 0.95), (0.9, ly + 0.9)), "+z", 3)
    return parts


# --- shading, previews --------------------------------------------------------------------------------------------------------------------

def grime(p):
    """The dirt (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.74 + 0.26 * max(0.0, min(1.0, (p[1] - GROUND - 1.0) / 5))


def placed(ob, at):
    c = ob.copy()
    c.location = B(at)
    bpy.context.collection.objects.link(c)
    return c


def figure(name, mat, torso, head, limbs):
    """A figure of boxes and tubes for the preview: the torso from its hips to its neck, the head's middle, and its limbs' joints."""
    hx, hy, hz = head
    parts = [tube(f"{name}_torso", list(torso), 1.35, mat, sides=8), box(f"{name}_head", (hx - 1.0, hy - 1.2, hz - 1.1), (hx + 1.0, hy + 1.2, hz + 1.1), mat, 0.4)]
    parts += [tube(f"{name}_limb{i}", list(limb), 0.55, mat, sides=8) for i, limb in enumerate(limbs)]
    return join(name, parts)


def riders(mat):
    """The rider on the saddle (the head's top about 9 over it), the passenger on the tub's seat, the gunner on the bench facing back."""
    sx, sy, sz = SADDLE
    limbs = []
    for side in (-1, 1):
        limbs.append([(side * 1.9, sy + 5.6, sz + 1.0), (side * 3.0, sy + 3.6, sz + 3.0), (side * GRIP[0], GRIP[1] + 0.3, GRIP[2])])
        limbs.append([(side * 1.0, sy + 0.7, sz + 0.2), (side * 2.2, sy - 0.3, sz + 3.6), (side * PEG[0], PEG[1] + 0.6, PEG[2])])
    rider = figure("rider", mat, [(0, sy + 0.8, sz - 0.2), (0, sy + 6.0, sz + 0.9)], (0, sy + 7.8, sz + 1.3), limbs)
    px, py, pz = TUB_X, CUSHION_TOP, PASSENGER_FEET[2] + 1.5
    limbs = []
    for side in (-1, 1):
        limbs.append([(px + side * 1.9, py + 5.6, pz - 0.9), (px + side * 2.0, py + 3.2, pz - 0.2), (px + side * 1.1, py + 1.5, pz + 1.4)])
        limbs.append([(px + side * 1.2, py + 0.6, pz - 0.3), (px + side * 1.2, py + 0.6, pz + 1.9), (px + side * 1.2, PASSENGER_FEET[1] + 0.5, pz - 0.5)])
    passenger = figure("passenger", mat, [(px, py + 0.8, pz - 0.8), (px, py + 6.0, pz - 1.1)], (px, py + 7.8, pz - 1.1), limbs)
    gx, gy, gz = BENCH
    limbs = []
    for side in (-1, 1):
        limbs.append([(gx + side * 1.9, gy + 5.6, gz), (gx + side * 2.0, gy + 3.6, gz - 2.0), (gx + side * 0.9, TURRET[1] + 0.6, TURRET[2] + 1.6)])
        limbs.append([(gx + side * 1.0, gy + 0.6, gz - 0.2), (gx + side * 1.0, gy + 0.5, gz - 3.4), (gx + side * 1.0, GUNNER_FEET[1] + 0.5, gz - 3.0)])
    gunner = figure("gunner", mat, [(gx, gy + 0.8, gz + 0.2), (gx, gy + 6.0, gz)], (gx, gy + 7.8, gz - 0.2), limbs)
    return rider, passenger, gunner


def render_preview(path, groups):
    """EEVEE renders, the tints shown: the bike alone (the 750, road tyres) from its left side, the front and rear three-quarters, the top
    and its right side, with the rider, each engine close up, the knobby tyres, each sidecar from the front and the rear, and the scrap
    plates."""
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
    bpy.ops.mesh.primitive_plane_add(size=600, location=B((0, GROUND, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    g = groups
    bare = [g["body"], g["fork"]]
    bike = bare + g["wheels"] + [g["750"]]
    side = [g["sidecar"], g["side_wheel"]]
    engine = ((13, 3, 13), (0, -1.2, 0.8), 50)
    front, back, target = (-26, 12, 26), (-22, 13, -30), (-5, -1, 0)
    views = (
        ("", (48, 0, 0.2), (0, -0.8, 0.2), 60, bike),
        ("-front", (17, 7, 27), (0, -1, 0.5), 50, bike),
        ("-rear", (19, 9, -26), (0, -1, -0.5), 50, bike),
        ("-top", (0.01, 44, 0), (0, 0, 0), 50, bike),
        ("-right", (-48, 0, 0.2), (0, -0.8, 0.2), 60, bike),
        ("-head-on", (0, 2, 40), (0, -0.5, 0), 60, bike),
        ("-rider", (30, 7, 20), (0, 2, -0.5), 50, bike + [g["rider"]]),
        ("-rider-side", (48, 2, 0.2), (0, 2, 0), 50, bike + [g["rider"]]),
        ("-engine-500", *engine, bare + g["wheels"] + [g["500"]]),
        ("-engine-750", *engine, bike),
        ("-engine-blown", *engine, bare + g["wheels"] + [g["blown"]]),
        ("-blown-right", (-14, 4, 12), (0, -1.0, 0.8), 50, bare + g["wheels"] + [g["blown"]]),
        ("-knobby", (17, 7, 27), (0, -1, 0.5), 50, bare + g["knobby"] + [g["500"]]),
        ("-chassis", front, target, 50, bike + side),
        ("-tub", front, target, 50, bike + side + [g["tub"]]),
        ("-tub-rear", back, target, 50, bike + side + [g["tub"]]),
        ("-tub-top", (-4, 46, 0.01), (-4.5, 0, 0), 50, bike + side + [g["tub"]]),
        ("-tub-riders", (-30, 9, 16), (-4, 1, -1), 50, bike + side + [g["tub"], g["rider"], g["passenger"]]),
        ("-gun", front, target, 50, bike + side + [g["gun"]]),
        ("-gun-rear", back, target, 50, bike + side + [g["gun"]]),
        ("-gun-riders", (-32, 12, -16), (-4, 2, -1), 50, bike + side + [g["gun"], g["rider"], g["gunner"]]),
        ("-cargo", front, target, 50, bike + side + [g["cargo"]]),
        ("-cargo-rear", back, target, 50, bike + side + [g["cargo"]]),
        ("-under", (-20, -4.5, 24), (-4, -3, 0), 50, bike + side + [g["tub"]]),
        ("-scrap", (17, 7, 27), (0, -1, 0.5), 50, bike + g["armour_scrap"]),
        ("-scrap-rear", (19, 9, -26), (0, -1, -0.5), 50, bike + g["armour_scrap"]),
        ("-scrap-right", (-48, 0, 0.2), (0, -0.8, 0.2), 60, bike + g["armour_scrap"]),
        ("-scrap-rider", (30, 7, 20), (0, 2, -0.5), 50, bike + [g["rider"]] + g["armour_scrap"]),
        ("-scrap-gun", front, target, 50, bike + side + [g["gun"], g["rider"], g["gunner"]] + g["armour_scrap"]),
    )
    everything = {ob for group in groups.values() for ob in (group if isinstance(group, list) else [group])}
    for suffix, eye, at, lens, shown in views:
        for ob in everything:
            ob.hide_render = ob not in shown
        cam.data.lens = lens
        cam.location = B(eye)
        cam.rotation_euler = (B(at) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepFoxhound"
    gate = ("basicGate.dds", "basicGate_n.dds")
    m = materials()
    m.update({
        "olive": tiled_material("Olive", "Severe_C_01.dds", 12, rough=0.7, tint=(0.6, 0.6, 0.42)),
        "engine": tiled_material("Engine", gate[0], 6, gate[1], rough=0.5, metal=0.5, tint=(0.5, 0.5, 0.5)),
        "fins": tiled_material("Fins", gate[0], 4, gate[1], rough=0.45, metal=0.7, tint=(0.66, 0.66, 0.64)),
        "blower": tiled_material("Blower", gate[0], 4, gate[1], rough=0.4, metal=0.7, tint=(0.8, 0.8, 0.78)),
        "rim": tiled_material("Rim", gate[0], 5, gate[1], rough=0.5, metal=0.6, tint=(0.62, 0.6, 0.55)),
        # Burnt pipe: the red paint's rust, browned (as the Rat's).
        "pipe": tiled_material("Pipe", "redpaintrust.dds", 6, "redpaintrust_n.dds", rough=0.7, metal=0.4, tint=(0.62, 0.44, 0.32)),
        "hose": tiled_material("Hose", gate[0], 6, gate[1], rough=0.9, tint=(0.16, 0.16, 0.16)),
        "black": tiled_material("Black", gate[0], 6, gate[1], rough=0.95, tint=(0.05, 0.05, 0.05)),
        "strap": tiled_material("Strap", "Tiling_Cloth_diffuse.dds", 4, "Tiling_Cloth_normal.dds", rough=0.85, tint=(0.3, 0.24, 0.2)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "hide": tiled_material("Hide", "hide.png", 6, own=True, rough=0.9),
    })
    m.update(ak.materials())
    used = []

    def write(name, parts, dirt=grime):
        ob = join(name, parts)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_foxhound_{name}.mesh"), dirt))
        return ob

    obs = {name: write(name, build(m)) for name, build in (
        ("body", build_body), ("fork", build_fork), ("engine_500", build_500), ("engine_750", build_750), ("engine_blown", build_blown),
        ("sidecar", build_sidecar), ("tub", build_tub), ("gun", build_gun), ("cargo", build_cargo),
        ("armour_scrap", build_armour_scrap), ("armour_scrap_fork", build_armour_scrap_fork))}
    wheel = write("wheel", build_wheel(m, False), None)
    knobby = write("wheel_knobby", build_wheel(m, True), None)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_foxhound.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([obs["body"], obs["fork"], obs["engine_500"]], PICTURE, [placed(wheel, FRONT_AXLE), placed(wheel, REAR_AXLE)])

    if PREVIEW:
        show_tints(m)
        grey = bpy.data.materials.new("dummy")
        grey.use_nodes = True
        grey.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
        rider, passenger, gunner = riders(grey)
        groups = {
            "body": obs["body"], "fork": obs["fork"], "500": obs["engine_500"], "750": obs["engine_750"], "blown": obs["engine_blown"],
            "wheels": [placed(wheel, FRONT_AXLE), placed(wheel, REAR_AXLE)], "knobby": [placed(knobby, FRONT_AXLE), placed(knobby, REAR_AXLE)],
            "sidecar": obs["sidecar"], "side_wheel": placed(wheel, SIDE_AXLE), "tub": obs["tub"], "gun": obs["gun"], "cargo": obs["cargo"],
            "rider": rider, "passenger": passenger, "gunner": gunner,
            "armour_scrap": [obs["armour_scrap"], obs["armour_scrap_fork"]],
        }
        for ob in (wheel, knobby):
            bpy.data.objects.remove(ob)
        render_preview(PREVIEW, groups)


main()
