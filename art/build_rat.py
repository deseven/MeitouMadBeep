"""Builds the Rat in Blender (headless) and writes the game meshes: a dune buggy welded from tube and scrap sheet. Two bucket seats side by
side (the wheel on the driver's side, -x) in a roll cage under a scrap roof, a short bonnet over the fuel tank with two bucket headlamps on
stalks, cycle fenders on stays, and behind the seats an empty bay for an attachment (the vehicle's Attachments: a trunk, two more seats, a
turret), closed at the back by a bulkhead; behind that, in the open, the picked engine (any light one: the two-strokes upright on their crankcase, the
flat ones laid fore and aft, the four and the thumper set across) with an expansion chamber along each side, the spare wheel, a fuel can and the battery.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_rat.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the Geep is (blendkit's tiled export): the game's building textures and their normal maps tiled over the parts, ambient occlusion
and grime in the vertex colours; the seats' leather and the tyres are the mod's own textures (art/textures), with normal maps made from them.
Writes madbeep_rat_body.mesh, the engines' madbeep_rat_engine_<id>.mesh (ENGINES; exactly one is shown on the body), the wheels'
madbeep_rat_wheel.mesh (front) and madbeep_rat_wheel_rear.mesh and the sand tyres' madbeep_rat_wheel_paddle.mesh and
madbeep_rat_wheel_rear_paddle.mesh, the attachments' madbeep_rat_seats.mesh (the second row) and madbeep_rat_gunmount.mesh
(the gunner's seat in the bay and the armoured housing over the engine, the turret's foot), the scrap plates' madbeep_rat_armour_scrap.mesh
(made with armourkit) and madbeep_rat.material. --preview renders it (EEVEE, the tints shown) from four sides, the cockpit with seated
dummies, the engine, each attachment and the scrap plates (-scrap).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 18 by 6
by 44, the front wheels (radius 3.3, 2.4 wide) at (+-7.6, -3.7, 16), the rear ones (radius 4.2, 3.4 wide) at (+-9.4, -2.8, -16), so the ground at
rest is at y -7. The cabin runs from the dash (z 12) to the hoop
(z -1.5), the bay from the hoop to the bulkhead (z -14.4) over the floor (y -2), 15 across. Blender gets (-x, z, y).
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (suspension_frame, OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, picture, reset,
                      tiled_material, torus, tube, write_tiled_materials)
import armourkit as ak  # noqa: E402
import enginekit as ek  # noqa: E402

# Small narrow wheels on a narrow front track, big fat ones on a wider rear track (MadBeepMod's wheels: +-x, their hubs' height at rest, +-z;
# radius, width, the rim's radius). The ground at rest is at GROUND_Y under both.
GROUND_Y, WHEEL_Z = -7.0, 16.0
FRONT_X, FRONT_RADIUS, FRONT_WIDTH, FRONT_RIM = 7.6, 3.3, 2.4, 2.0
REAR_X, REAR_RADIUS, REAR_WIDTH, REAR_RIM = 9.4, 4.2, 3.4, 2.6
FRONT_Y, REAR_Y = GROUND_Y + FRONT_RADIUS, GROUND_Y + REAR_RADIUS
# The cabin's half width at the lower rails.
CABIN_X = 7.6
# The seats' middles across (x) and the driver's: two side by side with the driver at -x; the front cushions' middle along z, their tops
# at y 0 (MadBeepMod's seat points are 4.5 under and 1.5 behind a cushion's middle).
SEATS, DRIVER_X = [-3.4, 3.4], -3.4
SEAT_HALF, SEAT_Z = 2.6, 3.9
FLOOR_Y = -2.0
# The cabin: the dash's back, the hoop; the bay behind it to the bulkhead's face; the attachments' cushions' middle and the top of the
# turret's housing (MadBeepMod's attachments sit there).
DASH_Z, HOOP_Z, BAY_BACK = 12.0, -1.5, -14.4
BAY_SEAT_Z, HOUSING_TOP = -8.0, 8.2
# The headlamps on the bonnet: their buckets' middle; their glass is at z 17 (MadBeepMod's lights stand just ahead of it).
LAMP_X, LAMP_Y, LAMP_Z = 5.0, 2.6, 16.5
# The stingers' ends (+-x), pointing up and back (0, 1.4, -1): MadBeepMod's exhaust outlets.
EXHAUST_END = (7.0, 6.6, -23.4)
# The differentials' middles' height under the floor at the wheels' z: the game draws the drive axles from there to the wheels
# (MadBeepMod's Drivetrain height).
DRIVE_Y = -3.9
# The engine's crank and cylinders along z.
ENGINE_Z = -17.4
NOSE_Z = 20.5
# Where enginekit's four and thumper stand across the bay (the middle of their undersides, on the gearbox; the thumper to the right of the
# middle, its flywheels clear of the turret housing's legs).
FOUR_AT, THUMPER_AT = (0.0, -1.2, -17.6), (1.0, -1.2, -17.6)
# The meshes of the engines the Rat shows (madbeep_rat_engine_<id>.mesh): every light engine.
ENGINES = ("rattler", "twin2", "flattwin", "thumper", "four", "flat4", "six")


# --- helpers ------------------------------------------------------------------------------------------------------------------------------

def bonnet(z):
    """The nose's top at z: it falls from the dash to the nose's front."""
    return 1.8 - 2.0 * (z - DASH_Z) / (NOSE_Z - DASH_Z)


def nose_half(z):
    """Half the nose's width at z: it narrows toward its front, between the front wheels."""
    return 6.9 - 2.5 * (z - DASH_Z) / (NOSE_Z - DASH_Z)


def slab(name, quad, thickness, mat, bevel=0.05):
    """A plate whose top face is the game points of quad, thickness downward."""
    return hull(name, [p for q in quad for p in (q, (q[0], q[1] - thickness, q[2]))], mat, bevel)


def plate(add, name, lo, hi, mat, axis):
    """A scrap plate from game corners lo..hi welded on, a rivet near each corner on its face across axis ("x", "y" or "z")."""
    add(box(name, lo, hi, mat, 0.05))
    k = "xyz".index(axis)
    face = hi[k] if hi[k] >= 0 else lo[k]
    others = [i for i in range(3) if i != k]
    for n, (a, b) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):
        p = [0.0, 0.0, 0.0]
        p[k] = face
        for i, pick in zip(others, (a, b)):
            p[i] = lo[i] + 0.35 if pick == 0 else hi[i] - 0.35
        add(cylinder(f"{name}_rivet{n}", tuple(p), 0.13, 0.14, mat, axis=axis, segments=6, bevel=0.0))


def frustum(name, centre, r_low, r_high, depth, mat, axis="z", segments=14):
    """A cone's slice along a game axis: r_low at its low end (-axis), r_high at its high end."""
    bm = bmesh.new()
    # Blender's cone runs along its z: game y as it is; turned to game z its far end comes at -z.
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


def blocks(add, name, mat, axis, centre, r0, r1, count, rows, half_angle, bevel=0.0):
    """Tread blocks round a tyre: rows of (h0, h1, phase) along the axis, count blocks each from radius r0 to r1."""
    for row, (h0, h1, phase) in enumerate(rows):
        for i in range(count):
            a = 2 * math.pi * (i + phase) / count
            pts = [spin_point(axis, centre, h, r, a + da) for h in (h0, h1) for da in (-half_angle, half_angle) for r in (r0, r1)]
            add(hull(f"{name}{row}_{i}", pts, mat, bevel))


def arc(add, name, side, x0, x1, cz, cy, r, a0, a1, mat, thickness=0.25, steps=10):
    """A fender's curved plate across x0..x1 (|x|, on side), round the wheel at (cz, cy) at radius r from a0 to a1 degrees (0 ahead, 90 up)."""
    xa, xb = sorted((side * x0, side * x1))
    bm = bmesh.new()
    rings = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        rings.append([bm.verts.new(B((x, cy + rr * math.sin(a), cz + rr * math.cos(a)))) for (x, rr) in
                      ((xa, r), (xb, r), (xb, r + thickness), (xa, r + thickness))])
    for p, q in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add(mesh_object(name, bm, mat))


def on_arc(side, x, cz, cy, r, a):
    a = math.radians(a)
    return (side * x, cy + r * math.sin(a), cz + r * math.cos(a))


# --- the buggy ----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    frame(m, add)
    floor(m, add)
    cage(m, add)
    nose(m, add)
    fenders(m, add)
    cockpit(m, add)
    bay(m, add)
    engine(m, add)
    exhaust(m, add)
    rear(m, add)
    roof(m, add)
    load(m, add)
    return parts


def frame(m, add):
    """The lower rails (wide under the cabin, drawn in between the wheels at both ends), the differentials with the driveshaft between
    them, a skid plate under the front one, and at each wheel the arms and a coil-over (drawn at rest: they do not follow the wheel)."""
    c = CABIN_X
    for side in (-1, 1):
        add(tube(f"rail{side}", [(side * 4.2, -1.7, NOSE_Z + 0.6), (side * 4.4, -1.9, 19.0), (side * 6.7, -2, DASH_Z + 0.3), (side * c, -2, 10.0),
                                 (side * c, -2, -9.0), (side * 6.9, -2, -11.5), (side * 6.9, -2, BAY_BACK), (side * 5.5, -2, -16.6),
                                 (side * 5.5, -2, -20.5)], 0.45, m["steel"]))
    add(tube("rail_back", [(-5.5, -2, -20.5), (5.5, -2, -20.5)], 0.45, m["steel"]))
    add(tube("rail_front", [(-4.2, -1.7, NOSE_Z + 0.6), (4.2, -1.7, NOSE_Z + 0.6)], 0.4, m["steel"]))
    for i, z in enumerate((-8.0, 4.0)):
        add(box(f"cross{i}", (-c, -3.0, z - 0.5), (c, -2.4, z + 0.5), m["dark"], 0.1))
    for z in (WHEEL_Z, -WHEEL_Z):
        add(cylinder(f"diff{z}", (0, DRIVE_Y, z), 1.1, 1.6, m["engine"], axis="z", segments=14, bevel=0.2))
        add(cylinder(f"diff_cover{z}", (0, DRIVE_Y, z - 0.9), 0.75, 0.4, m["dark"], axis="z", segments=10, bevel=0.1))
    add(tube("driveshaft", [(0, DRIVE_Y, WHEEL_Z - 0.8), (0, DRIVE_Y, -WHEEL_Z + 0.8)], 0.3, m["engine"]))
    add(cylinder("joint", (0, DRIVE_Y, 1.0), 0.5, 1.2, m["dark"], axis="z", segments=10, bevel=0.1))
    # The skid plate: down from the nose under the front differential.
    skid = [(21.6, -1.4), (18.4, -5.1), (13.6, -5.1), (12.2, -3.2)]
    for i, ((z0, y0), (z1, y1)) in enumerate(zip(skid, skid[1:])):
        add(slab(f"skid{i}", [(-2.4, y0, z0), (2.4, y0, z0), (2.4, y1, z1), (-2.4, y1, z1)], 0.2, m["plate"], 0.04))
    front, rear = FRONT_X - FRONT_WIDTH / 2 - 0.2, REAR_X - REAR_WIDTH / 2 - 0.25
    for side in (-1, 1):
        # Front: a lower wishbone and a coil-over from the nose's frame.
        hub = (side * front, FRONT_Y - 0.2, WHEEL_Z)
        for i, (x, z) in enumerate(((5.0, 14.2), (4.6, 17.8))):
            add(tube(f"arm{side}{i}", [(side * x, -2.4, z), hub], 0.22, m["dark"], sides=6))
        coilover(add, f"shock_f{side}", (side * 5.3, 0.6, WHEEL_Z), (side * (front - 0.1), FRONT_Y + 0.4, WHEEL_Z), m)
        # Rear: a trailing arm from the rail and a coil-over from the engine's cradle.
        add(tube(f"trail{side}", [(side * 7.0, -2.3, -11.3), (side * rear, REAR_Y - 0.1, -WHEEL_Z)], 0.24, m["dark"], sides=6))
        coilover(add, f"shock_r{side}", (side * 5.8, 2.2, -16.4), (side * (rear - 0.05), REAR_Y + 0.3, -16.1), m)
        add(tube(f"shock_post{side}", [(side * 5.5, -2, -16.8), (side * 5.8, 2.4, -16.5)], 0.3, m["steel"], sides=6))


def coilover(add, name, top, bottom, m):
    """A damper from top to bottom with its spring round the middle."""
    lerp = lambda t: tuple(a + (b - a) * t for a, b in zip(top, bottom))
    add(tube(f"{name}_rod", [top, bottom], 0.16, m["steel"], sides=6))
    add(tube(f"{name}_spring", [lerp(0.12), lerp(0.8)], 0.42, m["patch"], sides=8))
    add(tube(f"{name}_body", [lerp(-0.02), lerp(0.22)], 0.3, m["dark"], sides=8))


def floor(m, add):
    """The chequer-plate floor from the dash to the engine, a foot well sunk into it before each front seat (the riders' feet rest under the
    floor's level) with the driveshaft's tunnel between them, and the firewall."""
    add(box("floor", (-7.2, -2.4, BAY_BACK - 0.3), (7.2, FLOOR_Y, 7.6), m["plate"], 0.05))
    add(box("floor_back", (-5.8, -2.4, -18.94), (5.8, FLOOR_Y, BAY_BACK - 0.3), m["plate"], 0.05))
    add(box("tunnel", (-0.8, -2.4, 7.6), (0.8, FLOOR_Y, DASH_Z), m["plate"], 0.05))
    for side in (-1, 1):
        x0, x1 = sorted((side * 0.8, side * 6.3))
        add(box(f"sill{side}", (min(side * 6.3, side * 7.2), -2.4, 7.6), (max(side * 6.3, side * 7.2), FLOOR_Y, DASH_Z), m["plate"], 0.05))
        add(box(f"well_floor{side}", (x0 + 0.05, -4.84, 7.6), (x1 - 0.05, -4.65, DASH_Z), m["dark"], 0.05))
        add(box(f"well_back{side}", (x0, -4.9, 7.5), (x1, -2.2, 7.7), m["dark"], 0.04))
        add(box(f"well_front{side}", (x0, -4.9, DASH_Z - 0.1), (x1, -2.2, DASH_Z + 0.1), m["dark"], 0.04))
        for k, x in enumerate((x0, x1)):
            add(box(f"well_side{side}{k}", (x - 0.1, -4.9, 7.6), (x + 0.1, -2.2, DASH_Z), m["dark"], 0.04))
    add(box("firewall", (-6.8, -2.2, DASH_Z), (6.8, 1.75, DASH_Z + 0.35), m["paint"], 0.08))


def cage(m, add):
    """The roll cage: the main hoop behind the seats with a harness bar and gussets, the A-pillars, the roof bars, the stays down to the
    back, a door bar and a brace on each side with a scrap panel welded in under it, a nerf bar flaring out toward the wide rear."""
    t, c = m["steel"], CABIN_X
    add(tube("hoop", [(-c, -2, HOOP_Z + 0.5), (-6.8, 8, HOOP_Z), (-5.5, 10.5, HOOP_Z), (5.5, 10.5, HOOP_Z), (6.8, 8, HOOP_Z), (c, -2, HOOP_Z + 0.5)], 0.5, t))
    add(tube("harness_bar", [(-7.0, 6.0, HOOP_Z), (7.0, 6.0, HOOP_Z)], 0.35, t))
    for side in (-1, 1):
        add(tube(f"hoop_brace{side}", [(side * 7.3, 1.6, HOOP_Z + 0.3), (0, 6.0, HOOP_Z)], 0.3, t))
        add(tube(f"pillar{side}", [(side * c, -2, DASH_Z), (side * 6.8, 4, 10), (side * 5.5, 10, 6)], 0.45, t))
        add(tube(f"roof{side}", [(side * 5.5, 10.5, HOOP_Z), (side * 5.5, 10, 6)], 0.45, t))
        add(tube(f"stay{side}", [(side * 5.5, 10.5, HOOP_Z), (side * 6.6, 0, -20), (side * 5.5, -2, -20.5)], 0.4, t))
        # The hoop's gusset in its corner.
        add(hull(f"gusset{side}", [(side * x, y, z) for z in (HOOP_Z - 0.08, HOOP_Z + 0.08) for (x, y) in ((5.5, 10.4), (3.6, 10.4), (6.6, 8.3))],
                 m["rust"], 0.0))
        # The door bar, bowed out, and a V of braces under it down to the rail.
        add(tube(f"door_bar{side}", [(side * 6.95, 2.5, 10.5), (side * c, 2.7, 5.0), (side * 7.25, 2.5, HOOP_Z + 0.3)], 0.38,
                 m["tube_red"] if side > 0 else t))
        add(tube(f"door_v{side}a", [(side * c, -2, 5.0), (side * 7.3, 2.4, HOOP_Z + 0.4)], 0.28, t, sides=6))
        add(tube(f"door_v{side}b", [(side * c, -2, 5.0), (side * 7.05, 2.4, 10.3)], 0.28, t, sides=6))
        nerf = [(side * 7.8, -2.4, 11.2), (side * 8.0, -3.5, 9.6), (side * 9.0, -3.5, -8.6), (side * 7.4, -2.4, -10.6)]
        add(tube(f"nerf{side}", nerf, 0.32, t))
        for k, z in enumerate((6.0, 0.0, -6.0)):
            add(tube(f"nerf_strut{side}{k}", [(side * c, -2.2, z), (side * (8.0 + (9.6 - z) / 18.2), -3.5, z)], 0.2, t))
    add(tube("roof_front", [(-5.5, 10, 6), (5.5, 10, 6)], 0.45, t))
    add(tube("roof_mid", [(-5.5, 10.25, 2.2), (5.5, 10.25, 2.2)], 0.3, t, sides=6))
    # The sill panels beside the seats: each of another sheet.
    plate(add, "skirt-1", (-c - 0.45, -2.3, -0.4), (-c - 0.3, 0.9, 9.6), m["patch"], "x")
    plate(add, "skirt1", (c + 0.3, -2.3, -0.4), (c + 0.45, 0.9, 9.6), m["salvage"], "x")
    plate(add, "skirt_patch", (c + 0.42, -1.6, 2.0), (c + 0.55, 0.3, 5.4), m["rust"], "x")


def nose(m, add):
    """The short nose ahead of the dash: a wedge of sheet over the fuel tank, its lid strapped down, the filler through it, the two
    headlamps on stalks, a mesh grille, the bull bar with a winch and tow hooks."""
    z0, z1 = DASH_Z + 0.3, NOSE_Z
    h0, h1 = nose_half(z0), nose_half(z1)
    add(hull("nose", [(s * h, y, z) for z, h in ((z0, h0), (z1, h1)) for s in (-1, 1) for y in (-2.1, bonnet(z) - 0.15)], m["paint"], 0.2))
    # The lid, of another car, a patch on it, a hinge along its back and two straps over its front.
    lid = lambda x0, x1, za, zb, lift: [(x0, bonnet(za) + lift, za), (x1, bonnet(za) + lift, za), (x1, bonnet(zb) + lift, zb), (x0, bonnet(zb) + lift, zb)]
    add(slab("lid", lid(-h1 - 0.4, h1 + 0.4, z0 + 0.7, z1 - 0.5, 0.05), 0.2, m["salvage"], 0.06))
    add(slab("lid_patch", lid(0.6, 4.0, 13.4, 15.6, 0.14), 0.1, m["rust"], 0.03))
    for i, (x, z) in enumerate(((0.95, 13.75), (3.65, 13.75), (0.95, 15.25), (3.65, 15.25))):
        add(cylinder(f"lid_rivet{i}", (x, bonnet(z) + 0.14, z), 0.13, 0.14, m["rust"], axis="y", segments=6, bevel=0.0))
    add(tube("lid_hinge", [(-h1, bonnet(z0 + 0.7) + 0.1, z0 + 0.7), (h1, bonnet(z0 + 0.7) + 0.1, z0 + 0.7)], 0.14, m["steel"], sides=6))
    for side in (-1, 1):
        x = side * 2.6
        add(slab(f"strap{side}", lid(x - 0.3, x + 0.3, 17.6, z1 + 0.1, 0.12), 0.08, m["leather_dark"], 0.02))
        add(box(f"buckle{side}", (x - 0.4, bonnet(18.6) + 0.1, 18.4), (x + 0.4, bonnet(18.6) + 0.26, 18.9), m["steel"], 0.03))
    add(cylinder("filler", (-2.6, bonnet(14.4) + 0.3, 14.4), 0.55, 0.6, m["steel"], axis="y", segments=12, bevel=0.08))
    add(cylinder("filler_cap", (-2.6, bonnet(14.4) + 0.65, 14.4), 0.7, 0.25, m["patch"], axis="y", segments=12, bevel=0.06))
    # The nose's sides: a patch on the left, louvres cut in the right.
    hz = lambda z: nose_half(z)
    add(hull("nose_patch", [(-hz(z) - d, y, z) for z in (14.0, 17.4) for d in (-0.05, 0.12) for y in (-1.6, bonnet(z) - 0.8)], m["rust"], 0.03))
    for i in range(4):
        z = 13.6 + 0.9 * i
        add(hull(f"louvre{i}", [(hz(zz) + d, y, zz) for zz in (z, z + 0.5) for (d, y) in ((0.0, -1.2), (0.0, 0.2), (0.22, -1.2))], m["dark"], 0.0))
    # The front: a dark mesh panel behind bars, a number plate.
    add(box("grille", (-h1 + 0.5, -1.9, z1 - 0.05), (h1 - 0.5, -0.55, z1 + 0.12), m["dark"], 0.03))
    for i in range(7):
        x = -3.6 + 1.2 * i
        add(box(f"grille_bar{i}", (x - 0.1, -1.9, z1 + 0.1), (x + 0.1, -0.55, z1 + 0.25), m["steel"], 0.0))
    add(box("number", (0.9, -1.75, z1 + 0.24), (3.5, -0.75, z1 + 0.32), m["salvage"], 0.0))
    for side in (-1, 1):
        headlamp(f"headlamp{side}", side * LAMP_X, m, add)

    # The bull bar: a tube across on two stays, a hoop over it, a winch between the stays, a hook on each side.
    bz = 22.0
    add(tube("bumper", [(-7.4, -1.0, bz - 1.0), (-6.6, -1.2, bz), (6.6, -1.2, bz), (7.4, -1.0, bz - 1.0)], 0.55, m["steel"]))
    add(tube("bull_hoop", [(-4.4, -1.2, bz), (-4.2, 0.9, bz - 0.5), (4.2, 0.9, bz - 0.5), (4.4, -1.2, bz)], 0.32, m["steel"]))
    for side in (-1, 1):
        add(tube(f"bumper_stay{side}", [(side * 4.2, -1.2, bz), (side * 4.25, -1.7, NOSE_Z + 0.4)], 0.4, m["steel"], sides=6))
        add(torus(f"hook{side}", (side * 5.8, -1.9, bz + 0.1), 0.5, 0.13, m["dark"], axis="x", segments=10))
        add(box(f"winch_cheek{side}", (side * 1.9 - 0.15, -1.9, NOSE_Z + 0.3), (side * 1.9 + 0.15, -0.4, bz - 0.4), m["dark"], 0.04))
    add(cylinder("winch", (0, -1.15, NOSE_Z + 0.95), 0.55, 3.6, m["rope"], axis="x", segments=12, bevel=0.05))
    add(tube("winch_line", [(0.4, -1.3, NOSE_Z + 1.4), (0.6, -1.9, bz + 0.3)], 0.07, m["rope"], sides=4))
    add(torus("winch_hook", (0.6, -2.2, bz + 0.3), 0.3, 0.1, m["dark"], axis="x", segments=8))


def headlamp(name, x, m, add):
    """A bucket headlamp on a stalk on the bonnet at x: a foot on the bonnet, the stalk up to a yoke holding the bucket by its sides on two
    bolts, a ring round the glass."""
    y, z = LAMP_Y, LAMP_Z
    top = bonnet(z) + 0.05
    add(cylinder(f"{name}_foot", (x, top + 0.1, z), 0.6, 0.4, m["steel"], axis="y", segments=10, bevel=0.1))
    add(tube(f"{name}_stalk", [(x, top, z), (x, y - 0.6, z)], 0.18, m["steel"], sides=6))
    add(tube(f"{name}_yoke", [(x - 1.15, y, z), (x - 1.15, y - 0.6, z), (x + 1.15, y - 0.6, z), (x + 1.15, y, z)], 0.12, m["steel"], sides=6))
    for side in (-1, 1):
        add(cylinder(f"{name}_bolt{side}", (x + side * 1.15, y, z), 0.2, 0.3, m["engine"], axis="x", segments=6, bevel=0.0))
    add(cylinder(f"{name}_bucket", (x, y, z - 0.2), 1.0, 1.3, m["engine"], axis="z", segments=18, bevel=0.15))
    add(frustum(f"{name}_back", (x, y, z - 1.15), 0.45, 0.95, 0.7, m["engine"], axis="z", segments=14))
    add(torus(f"{name}_ring", (x, y, z + 0.45), 0.95, 0.14, m["steel"], axis="z", segments=18))
    add(cylinder(f"{name}_glass", (x, y, z + 0.42), 0.88, 0.12, m["glass"], axis="z", segments=18, bevel=0.02))


def fenders(m, add):
    """A cycle fender over each wheel, each of its own sheet, on tube stays: small narrow ones at the front, big wide ones over the fat
    rear tyres with a mud flap behind each."""
    sheets = {(-1, 1): m["salvage"], (1, 1): m["paint"], (-1, -1): m["paint"], (1, -1): m["patch"]}
    f0, f1, fr = FRONT_X - FRONT_WIDTH / 2 + 0.1, FRONT_X + FRONT_WIDTH / 2 + 0.2, FRONT_RADIUS + 1.3
    r0, r1, rr = REAR_X - REAR_WIDTH / 2 + 0.2, REAR_X + REAR_WIDTH / 2 + 0.2, REAR_RADIUS + 1.3
    for side in (-1, 1):
        fa = lambda x, a: on_arc(side, x, WHEEL_Z, FRONT_Y, fr - 0.1, a)
        ra = lambda x, a: on_arc(side, x, -WHEEL_Z, REAR_Y, rr - 0.1, a)
        arc(add, f"fender_f{side}", side, f0, f1, WHEEL_Z, FRONT_Y, fr, 20, 165, sheets[(side, 1)])
        add(tube(f"fstay_a{side}", [(side * nose_half(18.3), -0.6, 18.3), fa(f0 + 0.05, 58)], 0.16, m["steel"], sides=6))
        add(tube(f"fstay_b{side}", [(side * nose_half(13.2), 0.4, 13.2), fa(f0 + 0.05, 128)], 0.16, m["steel"], sides=6))
        add(tube(f"fstay_c{side}", [fa(f0 + 0.05, 128), fa(f1 - 0.1, 128)], 0.14, m["steel"], sides=6))
        arc(add, f"fender_r{side}", side, r0, r1, -WHEEL_Z, REAR_Y, rr, 15, 160, sheets[(side, -1)])
        add(tube(f"rstay_a{side}", [(side * 7.3, 2.5, -11.4), ra(r0 + 0.05, 50)], 0.16, m["steel"], sides=6))
        add(tube(f"rstay_b{side}", [(side * 6.5, 0.4, -19.2), ra(r0 + 0.05, 140)], 0.16, m["steel"], sides=6))
        add(tube(f"rstay_c{side}", [ra(r0 + 0.05, 140), ra(r1 - 0.1, 140)], 0.14, m["steel"], sides=6))
        add(tube(f"rstay_d{side}", [ra(r0 + 0.05, 50), ra(r1 - 0.1, 50)], 0.14, m["steel"], sides=6))
        x, y, z = on_arc(1, r0 + 0.2, -WHEEL_Z, REAR_Y, rr, 160)
        add(hull(f"flap{side}", [(side * xx, yy, zz) for xx in (x, r1 - 0.2) for (yy, zz) in ((y, z), (y, z - 0.12), (y - 2.6, z - 0.5), (y - 2.6, z - 0.62))],
                 m["rubber_flat"], 0.0))


def seat(name, x, z, m, add, anchor=None):
    """A bucket seat whose cushion's middle is at (x, z): the cushion's top at y 0 with a bolster along each edge, on a tube frame; a
    winged back leaning back with a headrest, a tube loop behind it; with anchor (the z of a bar behind it at y 6) two harness straps
    from the bar over the back down to the cushion."""
    h = SEAT_HALF
    for side in (-1, 1):
        add(tube(f"{name}_runner{side}", [(x + side * (h - 0.7), FLOOR_Y, z + 2.0), (x + side * (h - 0.7), -1.25, z + 1.6),
                                          (x + side * (h - 0.7), -1.25, z - 1.8), (x + side * (h - 0.7), FLOOR_Y, z - 2.2)], 0.18, m["steel"], sides=6))
        b0, b1 = sorted((x + side * (h - 0.75), x + side * h))
        add(box(f"{name}_bolster{side}", (b0, -0.9, z - 2.2), (b1, 0.7, z + 2.2), m["leather"], 0.3))
        add(hull(f"{name}_wing{side}", [(xx, y, zz) for xx in (b0, b1) for (y, zz) in ((0.4, z - 2.3), (0.4, z - 1.1), (5.6, z - 3.3), (5.0, z - 2.4))],
                 m["leather"], 0.2))
    add(box(f"{name}_pan", (x - h + 0.2, -1.3, z - 2.3), (x + h - 0.2, -0.95, z + 2.3), m["dark"], 0.05))
    add(box(f"{name}_cushion", (x - h + 0.6, -1.0, z - 2.3), (x + h - 0.6, 0.0, z + 2.3), m["leather"], 0.3))
    back = [(x + dx, y, zz) for dx in (-h + 0.3, h - 0.3) for (y, zz) in ((-0.2, z - 2.9), (7.0, z - 4.1), (-0.2, z - 2.2), (7.0, z - 3.4))]
    add(hull(f"{name}_back", back, m["leather"], 0.25))
    head = [(x + dx, y, zz) for dx in (-1.4, 1.4) for (y, zz) in ((6.8, z - 4.05), (8.8, z - 4.35), (6.8, z - 3.4), (8.8, z - 3.75))]
    add(hull(f"{name}_head", head, m["leather_dark"], 0.3))
    add(tube(f"{name}_loop", [(x - h + 0.5, -1.2, z - 2.8), (x - h + 0.5, 7.0, z - 4.2), (x + h - 0.5, 7.0, z - 4.2), (x + h - 0.5, -1.2, z - 2.8)],
             0.16, m["steel"], sides=6))
    if anchor is not None:
        for side in (-1, 1):
            sx = x + side * 0.95
            add(tube(f"{name}_belt{side}", [(sx, 6.0, anchor + 0.3), (sx, 7.15, z - 3.75), (sx, 3.5, z - 2.72), (sx, 0.15, z - 2.15)], 0.1,
                     m["leather_dark"], sides=4))


def cockpit(m, add):
    """The dash with its gauges and switches, the steering wheel before the driver, the pedals in his foot well, the gear lever and the
    hand brake between the seats, a grab bar before the passenger, a mirror on each pillar, and the two seats."""
    add(box("dash", (-6.6, 1.7, DASH_Z - 0.9), (6.6, 3.5, DASH_Z + 0.2), m["steel"], 0.2))
    add(slab("cowl", [(-6.7, 3.5, DASH_Z - 0.6), (6.7, 3.5, DASH_Z - 0.6), (6.6, bonnet(DASH_Z + 1.0) + 0.1, DASH_Z + 1.0),
                      (-6.6, bonnet(DASH_Z + 1.0) + 0.1, DASH_Z + 1.0)], 0.25, m["paint"], 0.08))
    for i, (x, r) in enumerate(((-4.7, 0.55), (-2.3, 0.55), (-1.0, 0.32), (-5.8, 0.32))):
        add(cylinder(f"gauge{i}", (x, 2.7, DASH_Z - 0.92), r, 0.14, m["dark"], axis="z", segments=12, bevel=0.03))
        add(cylinder(f"gauge_glass{i}", (x, 2.7, DASH_Z - 1.0), r - 0.1, 0.05, m["glass"], axis="z", segments=12, bevel=0.0))
    plate(add, "switches", (0.2, 2.0, DASH_Z - 1.02), (2.4, 3.2, DASH_Z - 0.88), m["salvage"], "z")
    for i in range(3):
        add(tube(f"switch{i}", [(0.75 + 0.55 * i, 2.6, DASH_Z - 1.0), (0.75 + 0.55 * i, 2.85, DASH_Z - 1.35)], 0.07, m["steel"], sides=4))
    add(tube("grab", [(3.6, 2.6, DASH_Z - 0.9), (3.6, 2.6, DASH_Z - 1.5), (6.0, 2.6, DASH_Z - 1.5), (6.0, 2.6, DASH_Z - 0.9)], 0.13, m["steel"], sides=6))
    # The wheel's rim leans its top toward the nose (its plane's normal is (0, 0.57, -0.82): up and back to the driver); the column comes
    # up to its hub along that normal from under the dash.
    hub = (DRIVER_X, 3.8, 9.2)
    add(tube("column", [(DRIVER_X, hub[1] - 2.6 * 0.57, hub[2] + 2.6 * 0.82), hub], 0.22, m["dark"], sides=6))
    steer = torus("steer", hub, 1.7, 0.2, m["leather_dark"], axis="z", segments=20)
    steer.rotation_euler = (math.radians(55), 0, 0)
    add(steer)
    for i in range(3):
        a = math.radians(90 + 120 * i)
        dx, dy = math.cos(a) * 1.6, math.sin(a) * 1.6
        add(tube(f"spoke{i}", [hub, (DRIVER_X + dx, hub[1] + dy * 0.82, hub[2] + dy * 0.57)], 0.09, m["steel"], sides=4))
    add(cylinder("steer_boss", hub, 0.4, 0.3, m["steel"], axis="z", segments=8, bevel=0.05))
    for i, x in enumerate((-4.6, -3.4, -2.0)):
        add(tube(f"pedal_arm{i}", [(DRIVER_X + (x - DRIVER_X), 1.6, DASH_Z - 0.3), (x, -2.9, DASH_Z - 0.7)], 0.08, m["dark"], sides=4))
        add(box(f"pedal{i}", (x - 0.4, -3.6, DASH_Z - 0.95), (x + 0.4, -2.6, DASH_Z - 0.75), m["plate"], 0.03))
    add(box("shift_gate", (-0.7, FLOOR_Y, 5.6), (0.7, -1.5, 7.4), m["dark"], 0.1))
    add(tube("shift", [(0, -1.6, 6.5), (0.1, 1.3, 7.0)], 0.1, m["steel"], sides=6))
    add(cylinder("shift_knob", (0.1, 1.5, 7.03), 0.32, 0.5, m["patch"], axis="y", segments=8, bevel=0.12))
    add(tube("handbrake", [(0.2, -1.9, 2.4), (0.2, -0.6, 3.6), (0.2, 0.4, 5.0)], 0.1, m["dark"], sides=6))
    for side in (-1, 1):
        add(tube(f"mirror_arm{side}", [(side * 6.9, 3.3, 10.4), (side * 8.3, 4.0, 10.6)], 0.09, m["steel"], sides=4))
        add(box(f"mirror{side}", (side * 8.3 - 0.7, 3.6, 10.5), (side * 8.3 + 0.7, 4.6, 10.72), m["dark"], 0.06))
        add(box(f"mirror_glass{side}", (side * 8.3 - 0.6, 3.7, 10.45), (side * 8.3 + 0.6, 4.5, 10.52), m["glass"], 0.0))
    for i, x in enumerate(SEATS):
        seat(f"front{i}", x, SEAT_Z, m, add, anchor=HOOP_Z)


def bay(m, add):
    """The bay behind the seats, empty for the attachment: a rail along each side from the hoop to the bulkhead (inside the rear tyres),
    a scrap panel under each, the bulkhead before the engine with a patch on it."""
    for side in (-1, 1):
        add(tube(f"bay_rail{side}", [(side * 7.3, 2.5, HOOP_Z + 0.2), (side * 7.3, 2.5, BAY_BACK - 0.2), (side * 7.0, 2.9, BAY_BACK - 0.3)], 0.35, m["steel"]))
        x0, x1 = sorted((side * 7.2, side * 7.38))
        plate(add, f"bay_side{side}", (x0, -2.2, BAY_BACK), (x1, 2.3, HOOP_Z - 0.6), m["salvage"] if side < 0 else m["patch"], "x")
        add(tube(f"bay_post{side}", [(side * 7.3, -2, -8.0), (side * 7.3, 2.5, -8.0)], 0.25, m["steel"], sides=6))
    add(box("bulkhead", (-7.2, FLOOR_Y, BAY_BACK - 0.3), (7.2, 3.0, BAY_BACK), m["steel"], 0.08))
    add(tube("bulkhead_top", [(-7.26, 3.0, BAY_BACK - 0.15), (7.26, 3.0, BAY_BACK - 0.15)], 0.3, m["steel"], sides=6))
    plate(add, "bulkhead_patch", (-5.6, -1.2, BAY_BACK - 0.02), (-1.2, 2.0, BAY_BACK + 0.1), m["rust"], "z")


def engine(m, add):
    """What every engine shares, behind the bulkhead: the gearbox over the rear differential, the coil on the bulkhead and the fuel line
    along it. The engine itself is the picked engine's own mesh (ENGINES)."""
    z = ENGINE_Z
    add(box("gearbox", (-1.5, -3.5, z - 1.6), (1.5, -1.2, z + 2.6), m["engine"], 0.3))
    add(box("coil", (-1.0, 3.1, BAY_BACK - 0.9), (1.0, 4.0, BAY_BACK - 0.3), m["dark"], 0.1))
    add(tube("fuel_run", [(-6.5, 2.8, BAY_BACK - 0.6), (6.5, 2.8, BAY_BACK - 0.6)], 0.06, m["rubber_flat"], sides=4))


def crankcase(add, m):
    """The two-strokes' crankcase across on the gearbox: the sump, the drum, the deck the cylinders stand on, the fan's cowl on its left
    and the clutch's cover with the kick lever on its right."""
    z = ENGINE_Z
    add(box("sump", (-2.34, -2.0, z - 1.7), (2.34, 0.2, z + 1.7), m["engine"], 0.3))
    add(cylinder("crankcase", (0, 0.3, z), 1.7, 4.8, m["engine"], axis="x", segments=16, bevel=0.25))
    add(box("deck", (-2.3, 1.3, z - 1.25), (2.3, 1.9, z + 1.25), m["engine"], 0.1))
    add(cylinder("fan_cowl", (-2.8, 0.3, z), 2.0, 0.7, m["steel"], axis="x", segments=18, bevel=0.15))
    add(cylinder("fan_hub", (-3.2, 0.3, z), 0.6, 0.3, m["dark"], axis="x", segments=8, bevel=0.05))
    for i in range(6):
        a = math.radians(60 * i)
        add(box(f"fan_slot{i}", (-3.2, 0.3 + 1.2 * math.cos(a) - 0.25, z + 1.2 * math.sin(a) - 0.25),
                (-3.12, 0.3 + 1.2 * math.cos(a) + 0.25, z + 1.2 * math.sin(a) + 0.25), m["dark"], 0.0))
    add(cylinder("clutch", (2.75, 0.3, z), 1.4, 0.7, m["steel"], axis="x", segments=14, bevel=0.2))
    add(tube("kick", [(3.1, 0.3, z), (3.5, 0.6, z - 0.4), (3.6, 2.6, z - 1.0), (4.3, 2.6, z - 1.0)], 0.12, m["steel"], sides=6))


def headers(add, m):
    """The two-strokes' headers: out of each cylinder's back (x +-1.25), under the turret's housing and out to the chamber on its side."""
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        add(tube(f"header{side}", [(side * 1.25, 2.8, ENGINE_Z - 1.0), (side * 1.6, 2.6, ENGINE_Z - 1.6), (side * 4.6, 2.5, ENGINE_Z - 1.2),
                                   (side * 6.4, 3.6, ENGINE_Z - 0.4), (side * ex, 4.8, ENGINE_Z)], 0.42, m["pipe"]))


def risers(add, m, ends):
    """Pipes from the engine's outlets (one each side: (x, y, z), the left first) up to the chamber on that side."""
    ex = EXHAUST_END[0]
    for side, (x, y, z) in zip((-1, 1), ends):
        add(tube(f"riser{side}", [(x, y, z), (side * max(abs(x) + 0.6, 4.8), 2.2, ENGINE_Z - 1.3), (side * 6.4, 3.6, ENGINE_Z - 0.4),
                                  (side * ex, 4.8, ENGINE_Z)], 0.38, m["pipe"]))


def barrel(add, m, name, x, half, top, lead=True):
    """An air-cooled cylinder at x across on the crankcase's deck: the barrel in its fins (half wide and deep), its finned head up to
    top, and with lead the plug in the head with its lead to the coil."""
    z = ENGINE_Z
    add(cylinder(f"{name}_barrel", (x, (1.5 + top) / 2, z), half - 0.3, top - 1.7, m["engine"], axis="y", segments=12, bevel=0.0))
    count = int((top - 2.5) / 0.4)
    for i in range(count):
        y = 1.9 + 0.4 * i
        add(box(f"{name}_fin{i}", (x - half, y, z - half - 0.15), (x + half, y + 0.12, z + half + 0.15), m["fins"], 0.0))
    add(box(f"{name}_head", (x - half + 0.05, top - 0.75, z - half), (x + half - 0.05, top - 0.35, z + half), m["fins"], 0.08))
    for i in range(5):
        fz = z - (half - 0.2) + (half - 0.2) / 2 * i
        add(box(f"{name}_head_fin{i}", (x - half + 0.05, top - 0.35, fz - 0.07), (x + half - 0.05, top, fz + 0.07), m["fins"], 0.0))
    if lead:
        add(cylinder(f"{name}_plug", (x, top + 0.15, z), 0.16, 0.7, m["glass"], axis="y", segments=6, bevel=0.0))
        add(tube(f"{name}_lead", [(x, top + 0.45, z), (x * 0.8, top + 0.65, z + 1.2), (0.5 if x >= 0 else -0.5, 3.6, BAY_BACK - 0.6)], 0.07,
                 m["rubber_flat"], sides=4))


def carb(add, m, name, x, z, size=1.0):
    """A carburettor on a cylinder's front at x, its pod filter toward the bulkhead."""
    add(box(f"{name}_carb", (x - 0.45 * size, 2.5, z), (x + 0.45 * size, 2.5 + size, z + 0.7), m["steel"], 0.1))
    add(cylinder(f"{name}_bowl", (x, 2.2, z + 0.35), 0.35 * size, 0.6, m["steel"], axis="y", segments=8, bevel=0.05))
    add(frustum(f"{name}_filter", (x, 2.5 + size / 2, z + 1.1), 0.5 * size, 0.75 * size, 0.8, m["patch"], axis="z", segments=12))
    add(tube(f"{name}_fuel", [(x, 2.5 + size, z + 0.4), (x, 3.3 + size, z + 1.0), (x + (2.0 if x >= 0 else -2.0), 2.8, BAY_BACK - 0.6)], 0.06,
             m["rubber_flat"], sides=4))


def build_single(m):
    """The Rattler single: one big finned cylinder in the crankcase's middle, one big carburettor, and a forked manifold from its back to
    the two headers."""
    parts = []
    add = parts.append
    crankcase(add, m)
    barrel(add, m, "single", 0.0, 1.6, 5.4)
    carb(add, m, "single", 0.0, ENGINE_Z + 1.75, 1.3)
    for side in (-1, 1):
        add(tube(f"fork{side}", [(0, 3.2, ENGINE_Z - 1.5), (side * 0.9, 3.0, ENGINE_Z - 2.0), (side * 1.6, 2.6, ENGINE_Z - 1.6)], 0.36, m["pipe"], sides=6))
    headers(add, m)
    return parts


def build_twin(m):
    """The Twin 2-stroke: two finned cylinders side by side, a carburettor with a pod filter before each."""
    parts = []
    add = parts.append
    crankcase(add, m)
    for side in (-1, 1):
        barrel(add, m, f"twin{side}", side * 1.25, 1.15, 5.35)
        carb(add, m, f"twin{side}", side * 1.25, ENGINE_Z + 1.3)
    headers(add, m)
    return parts


# The flat engines' cylinders lie fore and aft of a crank across (as the old flat twins of motorcycles): their axis's height, the pairs'
# places across, and how far a head reaches from the crank.
FLAT_Y, FLAT_PAIRS, FLAT_REACH = 0.9, {"flattwin": (0.0,), "flat4": (-1.15, 1.15), "six": (-2.3, 0.0, 2.3)}, 2.55


def build_flat(m, engine):
    """A flat engine (engine "flattwin", "flat4" or "six") laid fore and aft: a crankcase drum across on a sump on the gearbox, for each pair
    a cylinder ahead and one behind in fins (square on the twin, round on the aero ones), their heads with valve covers; the twin has a
    carburettor with its pod filter on top of the case, the aero ones an intake log along the case's top with one carburettor and a
    magneto at each end. A downpipe from each head into a ring of pipe round the engine, which rises to the chamber on each side."""
    parts = []
    add = parts.append
    xs = FLAT_PAIRS[engine]
    aero = engine != "flattwin"
    z, y = ENGINE_Z, FLAT_Y
    span = max(abs(x) for x in xs) + 1.25
    add(box("flat_sump", (-1.4, -1.25, z - 1.3), (1.4, y - 0.2, z + 1.3), m["engine"], 0.2))
    add(cylinder("flat_case", (0, y, z), 1.25, 2 * span, m["engine"], axis="x", segments=16, bevel=0.2))
    for side in (-1, 1):
        add(cylinder(f"flat_cover{side}", (side * (span + 0.15), y, z), 0.85, 0.4, m["steel"] if side < 0 else m["dark"], axis="x", segments=12, bevel=0.08))
    fin = 0.95 if aero else 1.0
    for i, x in enumerate(xs):
        for dirn in (-1, 1):
            name = f"flat{i}{dirn}"
            c0 = z + dirn * 1.0
            add(cylinder(f"{name}_barrel", (x, y, z + dirn * 1.6), 0.6, 1.4, m["engine"], axis="z", segments=12, bevel=0.0))
            for k in range(5):
                fz = z + dirn * (1.05 + 0.26 * k)
                if aero:
                    add(cylinder(f"{name}_fin{k}", (x, y, fz), fin, 0.09, m["fins"], axis="z", segments=14, bevel=0.0))
                else:
                    add(box(f"{name}_fin{k}", (x - fin, y - fin, fz - 0.05), (x + fin, y + fin, fz + 0.05), m["fins"], 0.0))
            h0, h1 = sorted((z + dirn * 2.35, z + dirn * FLAT_REACH))
            add(box(f"{name}_head", (x - 0.85, y - 0.85, h0), (x + 0.85, y + 0.95, h1), m["fins"] if aero else m["engine"], 0.1))
            add(box(f"{name}_cover", (x - 0.55, y + 0.85, h0 + 0.05), (x + 0.55, y + 1.25, h1 - 0.05), m["patch"] if (i + dirn) % 2 else m["steel"], 0.1))
            add(cylinder(f"{name}_plug", (x + 0.6, y + 1.05, (h0 + h1) / 2), 0.13, 0.5, m["glass"], axis="y", segments=6, bevel=0.0))
            add(tube(f"{name}_down", [(x, y - 0.7, (h0 + h1) / 2), (x, -0.5 if dirn > 0 else -0.2, (h0 + h1) / 2)], 0.26, m["pipe"], sides=8))
    # The ring: a collector under the front heads and one under the back heads, joined round the ends.
    zf, zb = z + 2.45, z - 2.45
    add(tube("ring_front", [(-span - 0.2, -0.4, zf - 0.2), (-span + 0.4, -0.5, zf), (span - 0.4, -0.5, zf), (span + 0.2, -0.4, zf - 0.2)], 0.28, m["pipe"]))
    add(tube("ring_back", [(-span - 0.2, -0.2, zb + 0.2), (-span + 0.4, -0.2, zb), (span - 0.4, -0.2, zb), (span + 0.2, -0.2, zb + 0.2)], 0.28, m["pipe"]))
    for side in (-1, 1):
        add(tube(f"ring_side{side}", [(side * (span + 0.2), -0.4, zf - 0.2), (side * (span + 0.2), -0.2, zb + 0.2)], 0.28, m["pipe"]))
    risers(add, m, [(-span - 0.2, -0.3, zb + 0.6), (span + 0.2, -0.3, zb + 0.6)])
    if aero:
        add(cylinder("intake_log", (0, y + 1.55, z), 0.35, 2 * span - 1.2, m["steel"], axis="x", segments=10, bevel=0.03))
        for i, x in enumerate(xs):
            for dirn in (-1, 1):
                add(tube(f"intake{i}{dirn}", [(x - 0.4, y + 1.55, z), (x - 0.4, y + 1.4, z + dirn * 1.9)], 0.15, m["steel"], sides=6))
        carb(add, m, "flat", 0.4, z + 0.4, 0.9)
        for side in (-1, 1):
            add(tube(f"magneto{side}", [(side * (span - 0.6), y + 1.0, z - 0.6), (side * (span - 0.3), y + 2.0, z - 0.9)], 0.38, m["dark"] if side < 0 else m["patch"], sides=10))
    else:
        carb(add, m, "flat", 0.0, z + 0.2, 1.0)
    return parts


def build_kit(m, engine, at, turn):
    """An engine of enginekit's (the four and the thumper), set across the bay on the gearbox, its outlets piped up to the chambers."""
    parts = []
    ek.build(ek.Place(parts.append, m, at, turn, engine), engine)
    return parts


def build_four(m):
    """The inline four set across, its fan to the right, its manifolds toward the bulkhead: a pipe from each end of its log up to the
    chamber on that side."""
    parts = build_kit(m, "four", FOUR_AT, 90)
    x0, y, z = FOUR_AT
    # The log runs across at the bulkhead's side (the four's left, turned); its back end turns down at the left.
    risers(parts.append, m, [(x0 - 3.1, y + 0.7, z + 1.5), (x0 + 2.4, y + 3.0, z + 1.65)])
    parts.append(tube("four_join", [(x0 + 1.6, y + 3.0, z + 1.65), (x0 + 2.5, y + 3.0, z + 1.65)], 0.38, m["pipe"]))
    return parts


def build_thumper(m):
    """The hot-bulb single set across, its bulb to the right, its flywheels fore and aft of the crank on the left; its own silencer stands
    up behind it (the chambers stay dry)."""
    return build_kit(m, "thumper", THUMPER_AT, 90)


def exhaust(m, add):
    """The exhaust: an expansion chamber along each side (a cone, a belly, a cone; each engine's mesh brings its pipes to their fronts), a
    stinger out of its back turned up and back; its end is EXHAUST_END, MadBeepMod's exhaust outlets."""
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        add(frustum(f"diffuser{side}", (x, 4.8, -18.1), 1.1, 0.42, 1.6, m["pipe"], axis="z"))
        add(cylinder(f"belly{side}", (x, 4.8, -19.8), 1.1, 1.8, m["pipe"], axis="z", segments=14, bevel=0.0))
        add(frustum(f"baffle{side}", (x, 4.8, -21.2), 0.3, 1.1, 1.0, m["pipe"], axis="z"))
        add(tube(f"stinger{side}", [(x, 4.8, -21.6), (x, 5.2, ez + 1.0), (x, ey, ez)], 0.3, m["steel"]))
        add(tube(f"hanger{side}", [(x, 3.8, -19.6), (x, 0.7, -19.4)], 0.1, m["steel"], sides=4))


def rear(m, add):
    """The back: the spare wheel (a front one) on a carrier of two posts and a bar with the tail lamps at its ends, the fuel can in its bracket on the
    right, the battery in its tray on the left."""
    cz = -21.6
    for side in (-1, 1):
        add(tube(f"carrier{side}", [(side * 2.4, -2, -20.5), (side * 2.4, 3.3, -20.75), (side * 0.9, 3.5, -20.75)], 0.28, m["steel"], sides=6))
        add(cylinder(f"tail{side}", (side * 6.2, 3.1, -20.95), 0.42, 0.3, m["tail"], axis="z", segments=10, bevel=0.05))
        add(cylinder(f"tail_cup{side}", (side * 6.2, 3.1, -20.75), 0.5, 0.3, m["dark"], axis="z", segments=10, bevel=0.05))
    add(tube("carrier_bar", [(-6.5, 3.1, -20.6), (6.5, 3.1, -20.6)], 0.2, m["steel"], sides=6))
    spare = (0, 3.5, cz)
    add(lathe("spare_tyre", tyre_profile(FRONT_WIDTH, FRONT_RADIUS - 0.28, FRONT_RIM), m["rubber"], axis="z", centre=spare))
    add(lathe("spare_rim", rim_profile(FRONT_WIDTH, FRONT_RIM), m["rim"], axis="z", centre=spare, segments=18))
    blocks(add, "spare_tread", m["rubber"], "z", spare, FRONT_RADIUS - 0.4, FRONT_RADIUS, 16, knob_rows(FRONT_WIDTH, 2), 0.12)
    add(cylinder("spare_nut", (0, 3.5, cz - 0.6), 0.45, 0.5, m["steel"], axis="z", segments=6, bevel=0.05))
    # The fuel can: a pressed X on its back, three handles, a spout cap, a strap round it.
    add(box("can", (4.0, -1.8, -22.2), (6.7, 2.4, -20.8), m["patch"], 0.25))
    add(box("can_tray", (3.8, -2.1, -22.4), (6.9, -1.7, -20.5), m["dark"], 0.05))
    for i, x in enumerate((4.7, 5.35, 6.0)):
        add(tube(f"can_handle{i}", [(x, 2.4, -22.0), (x, 2.9, -21.8), (x, 2.9, -21.2), (x, 2.4, -21.0)], 0.08, m["patch"], sides=4))
    add(cylinder("can_cap", (4.4, 2.6, -21.5), 0.3, 0.4, m["steel"], axis="y", segments=8, bevel=0.05))
    add(box("can_strap", (3.95, 0.2, -22.27), (6.75, 0.7, -20.75), m["leather_dark"], 0.03))
    for i, (a, b) in enumerate((((4.4, -1.2), (6.3, 1.8)), ((6.3, -1.2), (4.4, 1.8)))):
        add(tube(f"can_x{i}", [(a[0], a[1], -22.22), (b[0], b[1], -22.22)], 0.09, m["patch"], sides=4))
    add(box("battery", (-6.6, -1.8, -22.0), (-4.0, 0.3, -20.8), m["dark"], 0.12))
    add(box("battery_tray", (-6.8, -2.1, -22.2), (-3.8, -1.7, -20.5), m["steel"], 0.05))
    for i, x in enumerate((-6.0, -4.6)):
        add(cylinder(f"terminal{i}", (x, 0.45, -21.4), 0.16, 0.3, m["steel"], axis="y", segments=6, bevel=0.0))
    add(tube("battery_lead", [(-4.6, 0.55, -21.4), (-3.6, 0.9, -20.4), (-2.8, 0.4, -19.2)], 0.07, m["rubber_flat"], sides=4))
    add(box("battery_strap", (-5.5, -1.85, -22.05), (-5.1, 0.36, -20.75), m["leather_dark"], 0.02))


def roof(m, add):
    """The roof: two scrap sheets over the bars, a bar of four spot lamps above the windshield's place, a whip aerial with a rag on it."""
    plate(add, "roof_sheet", (-5.9, 10.5, HOOP_Z - 0.4), (5.9, 10.68, 3.0), m["rust"], "y")
    plate(add, "roof_sheet2", (-5.9, 10.3, 2.6), (5.9, 10.5, 6.5), m["salvage"], "y")
    plate(add, "roof_patch", (1.4, 10.66, -0.4), (4.6, 10.78, 2.2), m["patch"], "y")
    add(tube("lightbar", [(-4.9, 11.5, 6.3), (4.9, 11.5, 6.3)], 0.2, m["steel"], sides=6))
    for side in (-1, 1):
        add(tube(f"lightbar_post{side}", [(side * 4.9, 10.2, 6.1), (side * 4.9, 11.5, 6.3)], 0.2, m["steel"], sides=6))
    for i, x in enumerate((-3.6, -1.2, 1.2, 3.6)):
        add(cylinder(f"spot{i}", (x, 11.5, 6.5), 0.8, 0.9, m["engine"], axis="z", segments=12, bevel=0.12))
        add(cylinder(f"spot_glass{i}", (x, 11.5, 6.97), 0.68, 0.1, m["glass"], axis="z", segments=12, bevel=0.0))
    add(cylinder("aerial_foot", (-6.75, 8.4, HOOP_Z - 0.5), 0.25, 0.9, m["dark"], axis="y", segments=6, bevel=0.0))
    add(tube("aerial", [(-6.75, 8.6, HOOP_Z - 0.5), (-7.0, 15.0, HOOP_Z - 1.2), (-7.2, 20.0, HOOP_Z - 2.6)], 0.06, m["steel"], sides=4))
    add(hull("rag", [(-7.15 + d, y, zz) for d in (0.0, 0.05) for (y, zz) in ((19.4, HOOP_Z - 2.45), (18.2, HOOP_Z - 2.1), (18.9, HOOP_Z - 4.4))], m["patch"], 0.0))


def load(m, add):
    """What is lashed on: a bedroll on the roof, a sand ladder of chequer plate on the right door bar, a shovel along the left sill."""
    add(cylinder("bedroll", (-1.6, 11.45, 0.6), 0.8, 6.4, m["canvas"], axis="x", segments=12, bevel=0.25))
    for i, x in enumerate((-3.8, 0.6)):
        add(torus(f"bedroll_strap{i}", (x, 11.45, 0.6), 0.82, 0.07, m["leather_dark"], axis="x", segments=12))
    add(box("ladder", (8.1, 0.6, 0.4), (8.32, 3.3, 9.4), m["perforated"], 0.04))
    for i, z in enumerate((1.0, 8.8)):
        add(box(f"ladder_strap{i}", (7.2, 2.2, z - 0.2), (8.4, 3.4, z + 0.2), m["leather_dark"], 0.03))
    add(tube("shovel_handle", [(-8.35, -0.3, 1.6), (-8.35, -0.3, 8.6)], 0.13, m["wood"], sides=6))
    add(hull("shovel_blade", [(x, y, z) for x in (-8.25, -8.42) for (y, z) in ((-1.2, 1.6), (0.6, 1.6), (-0.9, -0.5), (0.3, -0.5))], m["dark"], 0.04))
    for i, z in enumerate((2.6, 7.6)):
        add(box(f"shovel_clip{i}", (-8.55, -0.6, z - 0.15), (-8.0, 0.0, z + 0.15), m["steel"], 0.02))


# --- armour -------------------------------------------------------------------------------------------------------------------------------

def build_armour_scrap(m):
    """The scrap plates (armourkit's scrap tier), low and clear of the seats, the bay and the wheels: a shield welded into the bull bar,
    sheets over the sill panels beside the seats (on stand-offs over the shovel on the left, under the sand ladder on the right) and over
    the bay's sides outside its rails."""
    parts = []
    add = parts.append
    # The bull bar's shield: on the bumper's top and the hoop's front, leaning back, under the headlamps' beams.
    lean = lambda y: 22.55 - (y + 0.9) * 0.7 / 2.05
    ak.panel(add, m, "scrap", "bull", [(x, y, lean(y)) for x, y in ((-4.0, -0.8), (4.0, -0.8), (4.0, 1.1), (-4.0, 1.1))], "+z")
    c = CABIN_X
    ak.panel(add, m, "scrap", "sill_r", ak.rect("x", c + 0.55, (-2.2, 0.0), (0.4, 9.2)), "+x")
    ak.panel(add, m, "scrap", "sill_l", ak.rect("x", -c - 0.45, (-2.2, 0.0), (0.6, 9.2)), "-x", gap=0.65,
             brackets=[(-c - 0.45, -1.85, 0.5), (-c - 0.45, -1.85, 8.8), (-c - 0.45, 0.4, 5.0)])
    # The bay's sides: over its posts, under its rails, ahead of the rear tyres and their fenders.
    for side, name in ((1, "bay_r"), (-1, "bay_left")):
        ak.panel(add, m, "scrap", name, ak.rect("x", side * 7.6, (-1.4, -10.2), (1.9, -2.3)), "+x" if side > 0 else "-x")
    return parts


# --- attachments --------------------------------------------------------------------------------------------------------------------------

def build_seats(m):
    """The second row in the bay (the 2 seats attachment): two seats like the front ones, their cushions' middles at BAY_SEAT_Z."""
    parts = []
    for i, x in enumerate(SEATS):
        seat(f"rear{i}", x, BAY_SEAT_Z, m, parts.append)
    return parts


def build_gunmount(m):
    """The turret attachment's own pieces: the gunner's seat in the middle of the bay and an armoured housing over the engine on four
    posts, from the bulkhead back to the spare wheel, its top (HOUSING_TOP) the turret's foot; the turret's stem below its foot is buried
    in it, as in a wall. Plates of several sheets bolted over a frame, a slit in each side, a quiver of bolts on its right."""
    parts = []
    add = parts.append
    seat("gunner", 0.0, BAY_SEAT_Z, m, add)
    x, y0, y1, z0, z1 = 5.2, 3.5, HOUSING_TOP, -20.3, BAY_BACK
    add(box("housing", (-x + 0.1, y0 + 0.05, z0 + 0.1), (x - 0.1, y1 - 0.1, z1 - 0.1), m["dark"], 0.1))
    add(box("housing_top", (-x - 0.2, y1 - 0.25, z0 - 0.2), (x + 0.2, y1, z1), m["plate"], 0.06))
    for side in (-1, 1):
        a, b = sorted((side * (x - 0.05), side * (x + 0.12)))
        plate(add, f"armour_a{side}", (a, y0 - 0.5, z0), (b, y1 - 0.4, -17.6), m["dark_plate"] if side < 0 else m["steel"], "x")
        plate(add, f"armour_b{side}", (a, y0, -17.4), (b, y1 - 0.4, z1 - 0.1), m["salvage"] if side < 0 else m["patch"], "x")
        add(box(f"slit{side}", (side * (x + 0.14) - 0.04, 6.0, -16.6), (side * (x + 0.14) + 0.04, 6.4, -15.0), m["dark"], 0.0))
        for k, z in enumerate((z0 + 0.3, z1 - 0.6)):
            add(box(f"leg{side}{k}", (side * 4.9 - 0.25, FLOOR_Y, z - 0.25), (side * 4.9 + 0.25, y0 + 0.2, z + 0.25), m["steel"], 0.05))
    plate(add, "armour_back", (-x, y0 + 0.4, z0 - 0.15), (x, y1 - 0.4, z0 + 0.02), m["rust"], "z")
    plate(add, "armour_back2", (-3.0, y0 + 1.2, z0 - 0.27), (1.6, y1 - 1.0, z0 - 0.13), m["patch"], "z")
    plate(add, "armour_front", (-x, y0, z1 - 0.12), (x, y1 - 0.4, z1 + 0.05), m["steel"], "z")
    add(cylinder("ring", (0, y1 + 0.06, -17.2), 1.9, 0.14, m["steel"], axis="y", segments=16, bevel=0.03))
    add(box("quiver", (x + 0.1, 4.6, -19.6), (x + 1.3, 7.4, -18.2), m["leather"], 0.15))
    for i, (dx, dz) in enumerate(((0.35, -19.3), (0.8, -18.9), (0.5, -18.5), (1.0, -19.4))):
        add(tube(f"bolt{i}", [(x + dx, 7.2, dz), (x + dx, 8.5, dz - 0.1)], 0.07, m["wood"], sides=4))
    return parts


# --- wheels -------------------------------------------------------------------------------------------------------------------------------

def tyre_profile(width, r, rim):
    h = width / 2
    return [(rim - 0.2, -h + 0.35), (rim + 0.05, -h), (r - 0.5, -h), (r, -h + 0.5), (r, h - 0.5), (r - 0.5, h), (rim + 0.05, h), (rim - 0.2, h - 0.35)]


def rim_profile(width, rim, dish=None):
    """A steel wheel of radius rim: the lips at the tyre's beads, dished in to the centre's flat on both faces; with dish the centre's
    outer face (+x) is that far inside the wheel's middle (a deep dish on a wide wheel) and its inner face 0.5 behind it."""
    h, k = width / 2 - 0.25, rim / 2.5
    if dish is None:
        return [(0.02, 0.45), (1.15 * k, 0.45), (2.0 * k, 0.6), (rim - 0.2, h - 0.05), (rim, h), (rim, -h), (rim - 0.2, -h + 0.05), (2.0 * k, -0.6),
                (1.15 * k, -0.45), (0.02, -0.45)]
    return [(0.02, -dish), (1.15 * k, -dish), (1.9 * k, -dish + 0.25), (rim - 0.2, h - 0.05), (rim, h), (rim, -h), (rim - 0.2, -h + 0.05),
            (1.9 * k, -dish - 0.75), (1.15 * k, -dish - 0.5), (0.02, -dish - 0.5)]


def knob_rows(width, rows):
    """Rows of knobs across a tyre's width, every other one half a pitch round."""
    h = width / 2 - 0.1
    step = 2 * h / rows
    return [(-h + step * i + 0.12, -h + step * (i + 1) - 0.12, 0.5 * (i % 2)) for i in range(rows)]


def wheel_centre(add, m, rim, face, back):
    """The rim's centre: five holes through it, and on its outer face (at face along x; back is its inner face) five nuts and a cap, a
    plain cap on the inner face."""
    k = rim / 2.5
    for i in range(5):
        a = 2 * math.pi * i / 5
        add(cylinder(f"hole{i}", ((face + back) / 2, 1.6 * k * math.cos(a), 1.6 * k * math.sin(a)), 0.34 * k, face - back + 0.12, m["dark"], axis="x",
                     segments=8, bevel=0.0))
        b = a + math.pi / 5
        add(cylinder(f"nut{i}", (face + 0.05, 0.75 * k * math.cos(b), 0.75 * k * math.sin(b)), 0.17, 0.3, m["steel"], axis="x", segments=6, bevel=0.0))
    add(cylinder("cap", (face + 0.1, 0, 0), 0.42 * k, 0.5, m["dark"], axis="x", segments=8, bevel=0.08))
    add(cylinder("cap_back", (back - 0.1, 0, 0), 0.6 * k, 0.4, m["dark"], axis="x", segments=8, bevel=0.08))


def build_wheel(m, rear, paddle):
    """One wheel centred on the origin, its axle along x, drawn as the +x one (its nuts and, at the rear, its deep dish outward). Stock: a
    tyre with staggered rows of knobs (two on the narrow front one, three on the fat rear one). The sand tyres (paddle): at the front a
    smooth tyre with three ribs round it, at the rear a smooth carcass with ten cupped paddles across it."""
    radius, width, rim = (REAR_RADIUS, REAR_WIDTH, REAR_RIM) if rear else (FRONT_RADIUS, FRONT_WIDTH, FRONT_RIM)
    h = width / 2
    parts = []
    add = parts.append
    if not paddle:
        add(lathe("tyre", tyre_profile(width, radius - 0.3, rim), m["rubber"], segments=28))
        blocks(add, "knob", m["rubber"], "x", (0, 0, 0), radius - 0.42, radius, 18 if rear else 16, knob_rows(width, 3 if rear else 2),
               0.105 if rear else 0.12)
    elif not rear:
        add(lathe("tyre", tyre_profile(width, radius - 0.22, rim), m["rubber_smooth"], segments=28))
        for i, x in enumerate((-0.65, 0.0, 0.65)):
            add(lathe(f"rib{i}", [(radius - 0.3, x - 0.2), (radius, x - 0.09), (radius, x + 0.09), (radius - 0.3, x + 0.2)], m["rubber_smooth"],
                      segments=28))
    else:
        carcass = radius - 0.8
        add(lathe("tyre", tyre_profile(width, carcass, rim), m["rubber_smooth"], segments=28))
        for i in range(10):
            a = 2 * math.pi * i / 10
            # Each paddle is two halves meeting in the tyre's middle, their outer ends swept round: a cup that throws the sand back.
            for k, (ha, hb) in enumerate(((-h + 0.05, 0.0), (0.0, h - 0.05))):
                pts = []
                for hh in (ha, hb):
                    sweep = 0.0 if hh == 0.0 else 0.14
                    pts += [spin_point("x", (0, 0, 0), hh, carcass - 0.1, a + sweep + d) for d in (-0.1, 0.1)]
                    pts += [spin_point("x", (0, 0, 0), hh, radius, a + sweep + d) for d in (0.02, 0.07)]
                add(hull(f"paddle{i}_{k}", pts, m["rubber_smooth"], 0.03))
    add(lathe("rim", rim_profile(width, rim, 0.5 if rear else None), m["rim"], segments=20))
    if rear:
        wheel_centre(add, m, rim, -0.5, -1.0)
    else:
        wheel_centre(add, m, rim, 0.45, -0.45)
    return parts


# --- shading, previews --------------------------------------------------------------------------------------------------------------------

def grime(p):
    """The dirt on the buggy (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.72 + 0.28 * max(0.0, min(1.0, (p[1] + 4) / 8))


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
    """EEVEE renders, the tints shown: the stock buggy (the single, stock tyres) from the front and rear three-quarter, the side, the top,
    the front and the back, the cockpit with seated dummies, each engine (and from above), the six with the sand tyres, each attachment,
    and the scrap plates."""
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
    bpy.ops.mesh.primitive_plane_add(size=600, location=B((0, GROUND_Y, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    g = groups
    base = [g["body"]] + g["wheels"]
    stock, riders = base + g["rattler"], g["riders"]
    engine_view = ((20, 15, -40), (0, 2, -17), 40)
    views = (
        ("", (38, 22, 50), (0, 0, 0), 40, stock),
        ("-rear", (-40, 24, -48), (0, 1, -2), 40, stock),
        ("-side", (-70, 5, 0), (0, 1, 0), 40, stock),
        ("-top", (0, 80, 0.01), (0, 0, 0), 40, stock),
        ("-front", (0, 6, 62), (0, 1, 0), 40, stock),
        ("-back", (6, 10, -60), (0, 1, 0), 40, stock),
        ("-cockpit", (-22, 16, 16), (0, 2, 5), 40, stock + riders),
        ("-dash", (2, 9, -6), (-2, 2, 12), 28, stock),
        *((f"-engine-{name}", *engine_view, base + g[name]) for name in ENGINES),
        *((f"-engine-{name}-top", (-14, 26, -30), (0, 3, -17), 60, [g["body"]] + g[name]) for name in ENGINES),
        ("-paddles", (-40, 24, -48), (0, 1, -2), 40, [g["body"]] + g["paddles"] + g["six"]),
        ("-under", (-36, -4.5, 36), (0, -3, 4), 40, stock),
        ("-seats", (-30, 22, -34), (0, 2, -6), 40, stock + g["seats"] + riders + g["rear_riders"]),
        ("-gunmount", (-30, 22, -40), (0, 3, -10), 40, base + g["thumper"] + g["gunmount"] + g["gunner"]),
        ("-gunmount-four", (-30, 22, -40), (0, 3, -10), 40, base + g["four"] + g["gunmount"] + g["gunner"]),
        ("-scrap", (38, 22, 50), (0, 0, 0), 40, stock + g["armour_scrap"]),
        ("-scrap-rear", (-40, 24, -48), (0, 1, -2), 40, stock + g["armour_scrap"]),
        ("-scrap-front", (-30, 8, 50), (0, 0, 4), 40, stock + g["armour_scrap"]),
        ("-scrap-riders", (-22, 16, 16), (0, 2, 5), 40, stock + riders + g["armour_scrap"]),
        ("-scrap-gunmount", (-30, 22, -40), (0, 3, -10), 40, base + g["twin2"] + g["gunmount"] + g["gunner"] + g["armour_scrap"]),
    )
    everything = {ob for group in groups.values() for ob in (group if isinstance(group, list) else [group])}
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
    prefix = "MadBeepRat"
    gate = ("basicGate.dds", "basicGate_n.dds")
    m = {
        "paint": tiled_material("Paint", "horange1-cropped.dds", 12, "horange1-cropped_n.dds", rough=0.7, tint=(0.85, 0.75, 0.7)),
        "salvage": tiled_material("Salvage", "Severe_C_01.dds", 12, rough=0.7, tint=(0.8, 0.8, 0.75)),
        "rust": tiled_material("Rust", "Corrosion_C_33.dds", 10, rough=0.8, metal=0.4, tint=(1.0, 0.92, 0.85)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.5, 0.42)),
        "steel": tiled_material("Steel", gate[0], 8, gate[1], rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "tube_red": tiled_material("TubeRed", "redpaintrust.dds", 8, "redpaintrust_n.dds", rough=0.7, tint=(0.7, 0.42, 0.36)),
        "rim": tiled_material("Rim", gate[0], 5, gate[1], rough=0.5, metal=0.6, tint=(0.8, 0.8, 0.76)),
        "engine": tiled_material("Engine", gate[0], 6, gate[1], rough=0.5, metal=0.5, tint=(0.5, 0.5, 0.5)),
        "fins": tiled_material("Fins", gate[0], 4, gate[1], rough=0.45, metal=0.7, tint=(0.66, 0.66, 0.64)),
        "dark": tiled_material("Dark", gate[0], 6, gate[1], rough=0.55, metal=0.5, tint=(0.36, 0.36, 0.36)),
        # Burnt pipe: the red paint's rust, browned (Corrosion_C_33's alpha shines like chrome on a round pipe in the game).
        "pipe": tiled_material("Pipe", "redpaintrust.dds", 6, "redpaintrust_n.dds", rough=0.7, metal=0.4, tint=(0.62, 0.44, 0.32)),
        "dark_plate": tiled_material("DarkPlate", "metalplates01.dds", 10, "metalplates01_n.dds", rough=0.6, metal=0.5, tint=(0.5, 0.5, 0.48)),
        "perforated": tiled_material("Perforated", "metalstep.dds", 3, rough=0.5, metal=0.6, tint=(0.62, 0.62, 0.58)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.9, 0.82, 0.68)),
        "rope": tiled_material("Rope", "Tiling_Cloth_diffuse.dds", 3, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.62, 0.56, 0.46)),
        "wood": tiled_material("Wood", "Tiling_Cloth_diffuse.dds", 6, "Tiling_Cloth_normal.dds", rough=0.85, tint=(0.62, 0.45, 0.3)),
        "rubber": tiled_material("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "rubber_smooth": tiled_material("Sand", "basicGate.dds", 6, "basicGate_n.dds", rough=0.95, tint=(0.2, 0.2, 0.2)),
        "rubber_flat": tiled_material("Hose", gate[0], 6, gate[1], rough=0.9, tint=(0.16, 0.16, 0.16)),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "leather_dark": tiled_material("Strap", "Tiling_Cloth_diffuse.dds", 4, "Tiling_Cloth_normal.dds", rough=0.85, tint=(0.3, 0.24, 0.2)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.75, 0.75, 0.68)),
        "tail": tiled_material("Tail", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.25, 0.18)),
    }
    m.update(ak.materials())
    m.update(ek.materials())
    used = []

    def write(name, parts, file, dirt=None):
        ob = join(name, parts)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, file), dirt))
        return ob

    body = write("body", build_body(m), "madbeep_rat_body.mesh", grime)
    builds = {"rattler": build_single, "twin2": build_twin, "flattwin": lambda m: build_flat(m, "flattwin"), "thumper": build_thumper,
              "four": build_four, "flat4": lambda m: build_flat(m, "flat4"), "six": lambda m: build_flat(m, "six")}
    engines = {name: write(name, builds[name](m), f"madbeep_rat_engine_{name}.mesh", grime) for name in ENGINES}
    wheels = {(rear, paddle): write(f"wheel{rear}{paddle}", build_wheel(m, rear, paddle),
                                    f"madbeep_rat_wheel{'_rear' if rear else ''}{'_paddle' if paddle else ''}.mesh")
              for rear in (False, True) for paddle in (False, True)}
    seats = write("seats", build_seats(m), "madbeep_rat_seats.mesh", grime)
    gunmount = write("gunmount", build_gunmount(m), "madbeep_rat_gunmount.mesh", grime)
    armour = write("armour_scrap", build_armour_scrap(m), "madbeep_rat_armour_scrap.mesh", grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_rat.material"), prefix, used, OUT_DIR)

    def four(paddle):
        out = []
        for rear, x, y, z in ((False, FRONT_X, FRONT_Y, WHEEL_Z), (True, REAR_X, REAR_Y, -WHEEL_Z)):
            out.append(placed(wheels[(rear, paddle)], (x, y, z)))
            left = placed(wheels[(rear, paddle)], (-x, y, z))
            left.rotation_euler = (0, 0, math.pi)
            out.append(left)
        return out

    if PICTURE:
        picture([body, engines["twin2"]], PICTURE, four(False),
                beneath=[suspension_frame([(WHEEL_Z, FRONT_X - FRONT_WIDTH / 2, FRONT_Y), (-WHEEL_Z, REAR_X - REAR_WIDTH / 2, REAR_Y)])])

    if PREVIEW:
        show_tints(m)
        stock_wheels, paddle_wheels = four(False), four(True)
        for ob in wheels.values():
            bpy.data.objects.remove(ob)
        grey = bpy.data.materials.new("dummy")
        grey.diffuse_color = (0.5, 0.55, 0.6, 1)
        seat_point = lambda x, z: (x, -4.5, z - 1.5)
        groups = {
            "body": body, "wheels": stock_wheels, "paddles": paddle_wheels,
            **{name: [ob] for name, ob in engines.items()},
            "riders": [dummy(i, seat_point(x, SEAT_Z), grey) for i, x in enumerate(SEATS)],
            "seats": [seats],
            "rear_riders": [dummy(2 + i, seat_point(x, BAY_SEAT_Z), grey) for i, x in enumerate(SEATS)],
            "gunmount": [gunmount],
            "gunner": [dummy(4, seat_point(0.0, BAY_SEAT_Z), grey)],
            "armour_scrap": [armour],
        }
        render_preview(PREVIEW, groups)


main()
