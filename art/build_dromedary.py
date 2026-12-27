"""Builds the Dromedary in Blender (headless) and writes the game meshes: a Dugong (build_dugong.py) taken out of the water and made into a land
barge that drives stern first.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_dromedary.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

The hull, its rim, its decks and the wheelhouse are the Dugong's own parts, made by its script and turned half round (ship); the bridge on the
house is turned back again to look over what is the front now. What makes it a land vehicle is built here: an arch cut into the hull's side for
each of its ten earthmover wheels (arched_hull); five frames across under the flat bottom, their legs standing in the arches, tied together by
two girders with the drive shaft between them (running_gear); plate guards welded over the wheels along the sides (guards); a ram beam with the
headlamps and a winch before two radiators at the front (front); a beam under the ramp, the ramp's lamps and the stern light at the back
(rear); what is stowed on the sides between the arches (sides); the mast, cut short and put up on the wheelhouse's roof with its floodlights and
the masthead light, a plate over the place it stood in (roof). The screw, the rudder, the thrusters and the anchors are gone.

Writes madbeep_dromedary_body.mesh, madbeep_dromedary_ramp.mesh (the Dugong's plate with a length welded on, since this deck stands higher),
madbeep_dromedary_armour_scrap.mesh and madbeep_dromedary_armour_plates.mesh (armourkit's tiers, drawn over the body) and
madbeep_dromedary.material. The gate is the Dugong's mesh. The game draws the tyres with build_tyres.py's shared models: they are made here
only for the picture and the preview.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the hull is the
Dugong's, 140 by 32 by 400, its old stern to the front. The wheels (WHEEL_R, WHEEL_W) stand at x +-WHEEL_X on the AXLES, their hubs at HUB_Y at
rest on the stock springs; an arch (WELL_X, ARCH) has room for every tyre that fits at the top of its travel, and for the steered ones at full lock.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import armourkit as ak  # noqa: E402
import build_dugong as dugong  # noqa: E402
import build_tyres  # noqa: E402
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, picture, placed, reset,  # noqa: E402
                      suspension_frame, tiled_material, torus, tube, write_tiled_materials)
from boatkit import fender, headlamp, materials, own_uvs, render, render_setup, show_tiling, show_tints, taken, white_light  # noqa: E402

HALF_X, HALF_Z, DECK, FORE = dugong.HALF_X, dugong.HALF_Z, dugong.DECK, dugong.AFT
AXLES = (140.0, 70.0, 0.0, -70.0, -140.0)
WHEEL_R, WHEEL_W, WHEEL_X, HUB_Y = 20.0, 14.0, 67.0, -18.4
GROUND = HUB_Y - WHEEL_R
# An arch: how far in from the side it is cut, and its edge from the top down (z off the axle, y), mirrored: straight torch cuts.
WELL_X, ARCH = 49.0, ((13.5, 12.2), (26.0, -3.0))
# The frames' legs' outer face (clear of the steered wheels' inner faces at full lock) and underside, and where the drive shaft runs (MadBeepMod's
# Drivetrain height: the half shafts to the hubs are the game's).
FRAME_X, FRAME_Y, SHAFT_Y = 55.0, -22.0, -19.0
# The wheel guards' outer edge, how low they come down either side of a wheel, how wide the band along their edge is, and where they end.
GUARD_X, GUARD_LOW, BAND, END_Z = 78.0, -6.0, 2.4, 169.0
# From the Dugong's wheelhouse, facing its bow, to the same place at the other end, facing the new front.
HOUSE_SHIFT = -sum(dugong.HOUSE_Z)
# What MadBeepMod places, at the same points: the turret mounts (x, floor, z; mirrored on the right), the lamps' lenses, the stacks' ends and
# the navigation lights' lenses. The mounts stand 4 in from the rim's inner face: as far out as a harpoon gun's foot goes.
MOUNTS = tuple((s * x, y, z) for s in (1, -1) for x, y, z in ((62.0, DECK, 45.0), (62.0, DECK, -15.0), (62.0, DECK, -72.0), (62.0, DECK, -127.0),
                                                               (62.0, FORE, 163.0), (58.2, FORE, 189.2), (55.0, DECK, -193.0)))
HEADLAMP, RAMP_LAMP = (50.0, 3.6, 208.0), (46.5, 31.0, -199.6)
YARD, MAST_X, MAST_Z = 88.0, 7.0, 160.0
FLOODS = ((0.0, YARD - 2.4, MAST_Z + 3.0), (0.0, YARD - 2.4, MAST_Z - 3.0))
SIDELIGHT = (dugong.SIDELIGHT[0], dugong.SIDELIGHT[1], dugong.SIDELIGHT[2] + HOUSE_SHIFT)
MASTHEAD, STERN_LIGHT = (0.0, YARD + 4.0, MAST_Z), (64.4, 31.0, -195.4)
SEATS = tuple((x, y, z + HOUSE_SHIFT) for x, y, z in dugong.SEATS)
EXHAUST_END = (dugong.EXHAUST_END[0], dugong.EXHAUST_END[1], dugong.EXHAUST_END[2] + HOUSE_SHIFT)
RAMP_L, RAMP_Y = 175.0, dugong.RAMP_Y
LADDER_Z = -35.0
# How much bigger than a car's its armour's bolts and welds are drawn (the scrap plates' welds stay thinner than their sheets, the bolts'
# tops between the sheets' faces).
ARMOUR_SCALE = {"scrap": 7 / 3, "plates": 3.0}


def bottom(z):
    """The keel's height at z: the Dugong's, turned."""
    return dugong.bottom(-z)


# --- what is left of the ship -------------------------------------------------------------------------------------------------------------

def moved(parts, matrix):
    for ob in parts:
        ob.matrix_basis = matrix @ ob.matrix_basis
    return parts


def dropped(parts):
    for ob in parts:
        bpy.data.objects.remove(ob)


def arched_hull(m):
    """The Dugong's hull with the arches cut out of its sides, each a box of plate open outward and down."""
    ob = dugong.HULL.shell("hull", m["barge"])
    # Its top is closed for the cut only: the decks cover it.
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    edge = [(26.0, FRAME_Y - 20.0)] + list(ARCH[::-1])
    tool = join("arches", [hull(f"arch{i}{side}", [(side * x, y, z + k * dz) for x in (WELL_X, HALF_X + 20.0) for dz, y in edge for k in (-1, 1)], m["patch"], 0.0)
                           for i, z in enumerate(AXLES) for side in (-1, 1)], weighted=False)
    cut = ob.modifiers.new("arches", "BOOLEAN")
    cut.object, cut.operation, cut.solver, cut.material_mode = tool, "DIFFERENCE", "EXACT", "TRANSFER"
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(tool)
    top = dugong.SECTION[-1][1]
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z > top - 0.01 for v in f.verts)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()

    def uvs(p, n):
        # An arch's top is one face, too long for the bottom's to and fro: the plating once along it.
        axle = min(AXLES, key=lambda z: abs(z - p[2]))
        return (p[0] / dugong.BAND, dugong.PLATING[0] + (p[2] - axle + 15.0) / dugong.BAND) if p[1] > 10.0 and n[1] < -0.9 else dugong.hull_uvs(p, n)
    return own_uvs(ob, uvs)


def ship(m):
    """The Dugong's parts, by the names its script gives them: the hull with the arches cut into it, the rim, the decks and the lower storey of
    the house (its door to the well deck) turned half round; the bridge, its ladder, its sidelights and the stacks moved to the new front, still
    facing ahead."""
    aft = [arched_hull(m), dugong.build_rim(m)]
    dugong.decks(m, aft.append, [(-x, y, -z) for x, y, z in MOUNTS])
    fittings, house = [], []
    dugong.hull_fittings(m, fittings.append)
    dugong.wheelhouse(m, house.append)
    aft += taken(fittings, "bitts") + taken(house, "house", "porthole")
    dropped(fittings + taken(house, "stern_light"))
    return moved(aft, Matrix.Rotation(math.pi, 4, "Z")) + moved(house, Matrix.Translation(B((0.0, 0.0, HOUSE_SHIFT))))


# --- the land barge -----------------------------------------------------------------------------------------------------------------------

def web(name, outline, a, b, mat, bevel=0.2, along="z"):
    """A plate cut to outline (points in order round it, hollows allowed), from a to b along an axis: game (x, y) points along z, (z, y) along x."""
    bm = bmesh.new()
    rings = [[bm.verts.new(B((u, y, c) if along == "z" else (c, y, u))) for u, y in outline] for c in (a, b)]
    bm.faces.new(rings[0])
    bm.faces.new(rings[1][::-1])
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((rings[0][i], rings[1][i], rings[1][j], rings[0][j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    mod = ob.modifiers.new("bevel", "BEVEL")
    mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return ob


def running_gear(m, add):
    """The frames across under the hull, a leg up in each arch with its struts, the girders and the drive shaft."""
    half = [(0.0, FRAME_Y), (FRAME_X - 5.0, FRAME_Y), (FRAME_X, FRAME_Y + 5.0), (FRAME_X, ARCH[0][1] + 0.1), (WELL_X - 0.1, ARCH[0][1] + 0.1),
            (WELL_X - 0.1, -13.9), (45.0, dugong.BOTTOM + 0.1)]
    outline = half + [(-x, y) for x, y in reversed(half[1:])]
    for i, z in enumerate(AXLES):
        add(web(f"frame{i}", outline, z - 4.0, z + 4.0, m["frame"], 0.35))
        add(cylinder(f"diff{i}", (0.0, SHAFT_Y, z), 2.9, 13.0, m["frame"], axis="z", segments=18, bevel=0.8))
        for side in (-1, 1):
            for k, way in enumerate((-1, 1)):
                # A hydraulic strut before and behind the leg: its cylinder up, its rod down to a bracket on the leg.
                x, dz = side * 52.0, way * 5.8
                add(tube(f"strut{i}{side}{k}", [(x, 10.4, z + dz), (x, -2.0, z + dz)], 1.2, m["cylinder"], sides=12))
                add(tube(f"strut_rod{i}{side}{k}", [(x, -1.8, z + dz), (x, -12.6, z + dz)], 0.65, m["steel"], sides=8))
                a, b = sorted((z + way * 3.8, z + way * 7.3))
                for name, y0, y1 in (("foot", -14.4, -12.2), ("head", 10.0, ARCH[0][1] + 0.1)):
                    xa, xb = sorted((side * 50.0, side * 54.0))
                    add(box(f"strut_{name}{i}{side}{k}", (xa, y0, a), (xb, y1, b), m["frame"], 0.2))
            for k, (y, dz) in enumerate(((1.0, -2.6), (1.0, 2.6), (6.0, -2.6), (6.0, 2.6))):
                add(cylinder(f"bolt{i}{side}{k}", (side * (FRAME_X + 0.15), y, z + dz), 0.6, 0.5, m["steel"], axis="x", segments=6, bevel=0.06))
    for side in (-1, 1):
        x0, x1 = side * 30.0 - 3.0, side * 30.0 + 3.0
        add(box(f"girder{side}", (x0, -21.0, -161.0), (x1, -15.8, 171.0), m["frame"], 0.3))
        # Rising along the raked ends to the ram beam and the beam under the ramp.
        for end, (za, zb, lo, hi) in (("fore", (170.0, 203.5, -8.4, -3.0)), ("aft", (-160.0, -196.0, -4.6, 0.0))):
            add(hull(f"girder_{end}{side}", [(x, y, z) for x in (x0 + 0.1, x1 - 0.1) for y, z in ((-20.9, za), (-15.9, za), (lo, zb), (hi, zb))],
                     m["frame"], 0.3))
    add(tube("shaft", [(0.0, SHAFT_Y, 130.0), (0.0, SHAFT_Y, AXLES[-1])], 1.1, m["steel"], sides=12))
    add(box("transfer", (-7.0, -22.4, 118.0), (7.0, -15.8, 131.0), m["frame"], 0.6))
    # The old stern tube, a blank flange on it.
    y, z = dugong.SCREW[1], -dugong.SCREW[2]
    add(cylinder("stern_tube", (0.0, y, z - 12.0), 1.7, 14.0, m["dark"], axis="z", segments=14, bevel=0.2))
    add(cylinder("stern_blank", (0.0, y, z - 4.6), 2.6, 0.8, m["steel"], axis="z", segments=14, bevel=0.15))


def guard_spans():
    """The wheel guards' lengths along a side, one a wheel: the axle, from, to; a joint between two, a gap where the ladder goes up."""
    spans = []
    for z in AXLES:
        ends = []
        for way in (-1, 1):
            joint = z + way * (AXLES[0] - AXLES[1]) / 2
            ends.append(way * END_Z if abs(joint) > END_Z else joint - way * (3.8 if joint == LADDER_Z else 0.15))
        spans.append((z, *ends))
    return spans


def beside(t):
    """The slanted edge of an arch moved out by t (z off the axle, y): where it meets the height of the arch's top, and its lower corner."""
    (za, ya), (zb, yb) = ARCH
    slope = (yb - ya) / (zb - za)
    rise = t * math.hypot(1.0, slope)
    return (za - rise / slope, ya), (zb + t, ya + rise + slope * (zb + t - za))


def guards(m, add):
    """Over the wheels, welded to the hull under the rim: a shelf of plate along each side, running out into the hull's corners at its ends, with a
    flare of plate down either side of each arch and a band along the edge of it all; a mud flap behind the last wheel."""
    (za, ya), (zb, yb) = ARCH
    # The plates' inner faces lie a hair behind the cut's edge: no two faces share a plane.
    inner, plate, band = beside(0.08), beside(0.98), beside(BAND)
    for side in (-1, 1):
        x0, x1 = sorted((side * (HALF_X - 0.4), side * (GUARD_X - 0.9)))
        for i, (z, lo, hi) in enumerate(guard_spans()):
            add(box(f"guard{side}{i}", (x0, ya + 0.08, lo), (x1, ya + 1.0, hi), m["frame"], 0.1))
            down = [band[0], band[1], (zb + BAND, GUARD_LOW), (zb, GUARD_LOW), (zb, yb), (za, ya)]
            outline = [(lo, ya + BAND), (hi, ya + BAND), (hi, ya)] + [(z + dz, y) for dz, y in down] + [(z - dz, y) for dz, y in down[::-1]] + [(lo, ya)]
            add(web(f"guard_band{side}{i}", outline, side * (GUARD_X - 1.0), side * GUARD_X, m["frame"], 0.15, along="x"))
            for k in (-1, 1):
                for name, corners in (("flare", (*inner, *plate)), ("flare_foot", (inner[1], plate[1], (inner[1][0], GUARD_LOW + 0.05), (plate[1][0], GUARD_LOW + 0.05)))):
                    add(hull(f"{name}{side}{i}{k}", [(x, y, z + k * dz) for x in (x0, x1) for dz, y in corners], m["frame"], 0.05))
        for way in (-1, 1):
            # Its end, run out to the hull, within its band.
            points = ((HALF_X - 0.4, END_Z - 0.1), (GUARD_X - 0.4, END_Z - 0.2), (HALF_X - 0.4, END_Z + 10.5))
            add(hull(f"guard_end{side}{way}", [(side * x, y, way * z) for x, z in points for y in (ya + 0.2, ya + 0.9)], m["frame"], 0.08))
            points = ((GUARD_X - 0.05, END_Z - 0.2), (HALF_X - 0.4, END_Z + 11.0))
            add(hull(f"guard_end_band{side}{way}", [(side * (x + dx), y, way * z) for x, z in points for dx in (-0.9, 0.0)
                                                    for y in (ya, ya + BAND - 0.1)], m["frame"], 0.1))
        z = -AXLES[0] - zb - 1.4
        a, b = sorted((side * 60.0, side * (GUARD_X - 1.4)))
        add(box(f"flap{side}", (a, -27.0, z - 0.25), (b, GUARD_LOW + 3.0, z + 0.25), m["rubber"], 0.08))
        add(box(f"flap_weight{side}", (a + 0.4, -27.4, z - 0.5), (b - 0.4, -25.4, z + 0.5), m["steel"], 0.1))
        add(box(f"flap_clamp{side}", (a - 0.3, GUARD_LOW + 1.6, z - 0.5), (b + 0.3, GUARD_LOW + 3.2, z + 0.5), m["steel"], 0.1))


def front(m, add):
    """The ram beam on the girders' ends with its worn stripes, the headlamps, the winch and the tow hooks; the radiators on the old stern."""
    add(box("ram", (-58.0, -8.6, 201.6), (58.0, -0.6, 207.4), m["frame"], 0.6))
    for side in (-1, 1):
        for k in range(4):
            x = 38.0 + 5.0 * k
            add(hull(f"stripe{side}{k}", [(side * (x + dx + lean), y, z) for y, lean in ((-7.9, 0.0), (-1.3, 3.0)) for dx in (0.0, 2.4)
                                          for z in (207.0, 207.52)], m["yellow"], 0.0))
        x, y, z = side * HEADLAMP[0], HEADLAMP[1], HEADLAMP[2]
        headlamp(add, f"headlamp{side}", (x, y, z), m, radius=2.0)
        add(box(f"headlamp_foot{side}", (x - 0.8, -0.8, z - 2.6), (x + 0.8, y - 1.7, z - 0.8), m["steel"], 0.1))
        add(torus(f"hook{side}", (side * 24.0, -5.2, 208.2), 1.5, 0.45, m["steel"], axis="x", segments=16))
        # A radiator: its louvres in a frame.
        x0, x1 = sorted((side * 10.0, side * 44.0))
        add(box(f"radiator{side}", (x0 + 0.6, 1.0, 199.6), (x1 - 0.6, 11.6, 200.6), m["hole"], 0.0))
        for k, (a, b, c, d) in enumerate(((x0, x1, 0.4, 1.6), (x0, x1, 11.0, 12.2), (x0, x0 + 1.4, 1.5, 11.1), (x1 - 1.4, x1, 1.5, 11.1),
                                          ((x0 + x1) / 2 - 0.7, (x0 + x1) / 2 + 0.7, 1.5, 11.1))):
            add(box(f"radiator_frame{side}{k}", (a, c, 199.7), (b, d, 202.0), m["frame"], 0.15))
        for k in range(7):
            y = 2.4 + 1.25 * k
            add(hull(f"louvre{side}{k}", [(x, y + dy, z) for x in (x0 + 1.2, x1 - 1.2) for dy, z in ((0.75, 200.5), (0.6, 200.5), (-0.35, 201.6), (-0.5, 201.6))],
                     m["steel"], 0.0))
    # The winch on the ram beam's middle, its hook hung over the front.
    add(box("winch_base", (-7.6, -0.8, 202.4), (7.6, 0.1, 206.8), m["steel"], 0.15))
    add(cylinder("winch_drum", (-1.4, 2.4, 204.6), 1.7, 8.6, m["dark"], axis="x", segments=18, bevel=0.1))
    for k, x in enumerate((-6.0, 3.2)):
        add(cylinder(f"winch_flange{k}", (x, 2.4, 204.6), 2.4, 0.6, m["steel"], axis="x", segments=18, bevel=0.1))
    add(box("winch_motor", (3.6, 0.0, 202.8), (7.2, 4.4, 206.4), m["frame"], 0.4))
    add(tube("winch_line", [(-1.4, 4.0, 205.0), (-1.4, 0.6, 207.9), (-1.4, -4.2, 208.0)], 0.3, m["dark"], sides=6))
    add(torus("winch_hook", (-1.4, -5.4, 208.0), 1.0, 0.3, m["steel"], axis="z", segments=14))


def rear(m, add):
    """The beam under the ramp with its hitch, a lamp on each of the opening's posts lighting the ramp, the stern light on the left corner of
    the rim."""
    add(box("rear_beam", (-57.0, -5.0, -199.0), (57.0, 0.2, -194.0), m["frame"], 0.4))
    add(box("hitch", (-4.0, -4.6, -201.6), (4.0, -0.4, -198.6), m["steel"], 0.3))
    add(torus("hitch_eye", (0.0, -2.5, -203.0), 1.6, 0.5, m["steel"], axis="y", segments=16))
    x, y, z = RAMP_LAMP
    for side in (-1, 1):
        add(tube(f"ramp_lamp_post{side}", [(side * x, DECK + dugong.RIM + 0.4, z + 1.0), (side * x, y - 1.0, z + 1.0)], 0.35, m["dark"], sides=8))
        headlamp(add, f"ramp_lamp{side}", (side * x, y, z), m, radius=1.1, way=-1)
    white_light(add, "stern_light", STERN_LIGHT, -1, m, stand=DECK + dugong.RIM - 0.2)


def sides(m, add):
    """Between the arches: a ladder up each side through a gap in the guard, hooked over the rim, an old tyre left hanging, a locker and a rack of
    two drums."""
    for side in (-1, 1):
        for k, dz in enumerate((-2.4, 2.4)):
            z = LADDER_Z + dz
            add(tube(f"side_ladder{side}{k}", [(side * x, y, z) for x, y in ((72.8, -30.0), (72.8, 28.6), (70.6, 31.0), (68.0, 31.0), (65.4, 28.6), (65.4, DECK - 0.1))],
                     0.32, m["steel"], sides=6))
            for i, y in enumerate((-0.6, 10.5)):
                a, b = sorted((side * (HALF_X - 0.4), side * 72.8))
                add(box(f"side_ladder_stay{side}{k}{i}", (a, y - 0.35, z - 0.35), (b, y + 0.35, z + 0.35), m["steel"], 0.05))
        for i in range(17):
            y = -28.4 + 3.3 * i
            add(tube(f"side_rung{side}{i}", [(side * 72.8, y, LADDER_Z - 2.4), (side * 72.8, y, LADDER_Z + 2.4)], 0.22, m["steel"], sides=6))
        fender(add, f"fender{side}", (side * (HALF_X + 2.3), 4.6, 35.0), dict(m, dark=m["rubber"]), radius=3.0)
        z = side * 105.0
        a, b = sorted((side * (HALF_X - 0.2), side * 75.6))
        add(box(f"locker{side}", (a, -1.0, z - 7.4), (b, 7.4, z + 7.4), m["patch"], 0.3))
        a, b = sorted((side * (HALF_X - 0.2), side * 76.2))
        add(box(f"locker_lid{side}", (a, 7.2, z - 7.9), (b, 8.0, z + 7.9), m["frame"], 0.15))
        for k, dz in enumerate((-3.6, 3.6)):
            a, b = sorted((side * 75.4, side * 75.95))
            add(box(f"locker_door{side}{k}", (a, -0.2, z + dz - 3.3), (b, 6.6, z + dz + 3.3), m["patch"], 0.12))
            a, b = sorted((side * 75.8, side * 76.5))
            add(box(f"locker_latch{side}{k}", (a, 2.4, z + dz * 0.2 - 0.3), (b, 4.4, z + dz * 0.2 + 0.3), m["steel"], 0.06))
        z = -z
        for k, dz in enumerate((-3.4, 3.4)):
            x, y = side * 72.8, 3.4
            add(cylinder(f"drum{side}{k}", (x, y, z + dz), 3.0, 8.8, m["drum"], axis="y", segments=20, bevel=0.25))
            for i, d in enumerate((-1.5, 1.5)):
                add(torus(f"drum_hoop{side}{k}{i}", (x, y + d, z + dz), 3.0, 0.16, m["drum"], axis="y", segments=20))
        a, b = sorted((side * (HALF_X - 1.0), side * 76.4))
        add(box(f"drum_rack{side}", (a, -2.0, z - 7.0), (b, -1.0, z + 7.0), m["frame"], 0.15))
        a, b = sorted((side * 75.9, side * 76.4))
        add(box(f"drum_bar{side}", (a, 4.2, z - 7.0), (b, 5.0, z + 7.0), m["frame"], 0.1))
        for k in (-1, 1):
            add(box(f"drum_post{side}{k}", (a + 0.08, -1.2, z + k * 6.7 - 0.3), (b - 0.08, 4.75, z + k * 6.7 + 0.3), m["frame"], 0.1))
            xa, xb = sorted((side * (HALF_X - 0.2), side * 76.3))
            add(box(f"drum_side{side}{k}", (xa, 4.25, z + k * 6.7 - 0.25), (xb, 4.95, z + k * 6.7 + 0.25), m["frame"], 0.1))


def roof(m, add):
    """The mast's two poles, cut short, on the wheelhouse's roof: the yard across them with the masthead light and a floodlight each way, stays
    to the roof's corners; the plate over the hole its foot left in the well deck."""
    top = dugong.HOUSE_TOP + 0.7
    add(box("mast_step", (-MAST_X - 3.0, top - 0.1, MAST_Z - 2.6), (MAST_X + 3.0, top + 0.6, MAST_Z + 2.6), m["rail"], 0.15))
    for side in (-1, 1):
        x = side * MAST_X
        add(tube(f"pole{side}", [(x, top, MAST_Z), (x, YARD + 5.0, MAST_Z)], 0.9, m["rail"], sides=10))
        add(cylinder(f"pole_cap{side}", (x, YARD + 5.3, MAST_Z), 1.1, 0.6, m["rail"], axis="y", segments=10, bevel=0.1))
        add(cylinder(f"pole_collar{side}", (x, top + 1.2, MAST_Z), 1.4, 1.4, m["rail"], axis="y", segments=10, bevel=0.1))
        for k, z in enumerate((151.0, 193.0)):
            add(tube(f"stay{side}{k}", [(x, YARD + 3.6, MAST_Z), (side * 29.4, top, z)], 0.16, m["dark"], sides=4))
    add(tube("yard", [(-18.0, YARD, MAST_Z), (18.0, YARD, MAST_Z)], 0.6, m["rail"], sides=8))
    white_light(add, "masthead", MASTHEAD, 1, m, stand=YARD + 0.5)
    add(box("flood_bracket", (-0.5, FLOODS[0][1] + 0.8, MAST_Z - 4.5), (0.5, YARD - 0.4, MAST_Z + 4.5), m["dark"], 0.05))
    for i, (x, y, z) in enumerate(FLOODS):
        headlamp(add, f"flood{i}", (x, y, z), m, radius=1.0, way=1 if z > MAST_Z else -1)
    fx, fz = dugong.FOOT_X + 2.5, dugong.FOOT_Z + 2.5
    add(box("mast_patch", (-fx, DECK - 0.1, -fz), (fx, DECK + 0.14, fz), m["patch"], 0.05))
    for i, (x, z) in enumerate([(sx * (fx - 1.0), k * 3.0) for sx in (-1, 1) for k in (-2, 0, 2)] + [(k * 4.5, sz * (fz - 1.0)) for sz in (-1, 1) for k in (-2, 0, 2)]):
        add(cylinder(f"patch_bolt{i}", (x, DECK + 0.2, z), 0.4, 0.3, m["steel"], axis="y", segments=6, bevel=0.04))


def build_ramp(m):
    """The Dugong's ramp with a length welded on at its end: fishplates over the joint on the side beams, a seam across the plate."""
    parts = dugong.build_ramp(m, RAMP_L)
    add = parts.append
    z = -dugong.RAMP_L
    for side in (-1, 1):
        x = side * (dugong.RAMP_W / 2)
        for k, face in enumerate((-1.35, 1.35)):
            add(box(f"fishplate{side}{k}", (x + face - 0.2, -2.2, z - 7.0), (x + face + 0.2, 0.3, z + 7.0), m["steel"], 0.06))
    add(box("seam", (-dugong.RAMP_W / 2 + 1.5, -0.1, z - 0.9), (dugong.RAMP_W / 2 - 1.5, 0.14, z + 0.9), m["frame"], 0.05))
    return parts


# --- armour -------------------------------------------------------------------------------------------------------------------------------

def build_armour(m, tier):
    """The armour of tier (armourkit): plates hung from the wheel guards' edge, on the rim along the deck and round the wheelhouse, over the bridge's
    windows with slits, louvres before the radiators; the scrap plates cover some of it. The decks, the ramp and the lamps stay clear."""
    parts = []
    add = parts.append
    scrap, scale = tier == "scrap", ARMOUR_SCALE[tier]
    rim = dugong.RIM + DECK
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        # Down to just over the widest tyres' tops at rest.
        for i, (_, z0, z1) in enumerate(guard_spans()):
            if scrap and (side, i) not in ((1, 1), (1, 4), (-1, 0), (-1, 3)):
                continue
            ak.panel(add, m, tier, f"skirt{side}{i}", ak.rect("x", side * (GUARD_X + 0.1), (7.0, z0 + 1.0), (ARCH[0][1] + BAND - 0.4, z1 - 1.0)), out, seams=22.0,
                     scale=scale)
        for i, (z0, z1, top) in enumerate(((-182.0, -132.0, rim), (-130.0, -80.0, rim), (-78.0, -28.0, rim), (-26.0, 24.0, rim), (26.0, 68.0, rim),
                                           (132.0, 178.0, rim + FORE - DECK))):
            if scrap and (side, i) not in ((1, 0), (1, 3), (1, 5), (-1, 1), (-1, 2), (-1, 4)):
                continue
            ak.panel(add, m, tier, f"rim{side}{i}", ak.rect("x", side * (HALF_X + dugong.RIM_OUT + 0.1), (ARCH[0][1] + BAND + 0.6, z0), (top - 1.6, z1)), out, seams=25.0,
                     scale=scale)
        x0, x1 = sorted((side * 9.4, side * 44.6))
        if not scrap or side > 0:
            ak.grille(add, m, tier, f"radiator_guard{side}", ak.rect("z", 202.1, (x0, 0.6), (x1, 12.0)), "+z", 5 if scrap else 7, scale=scale)
    z, x = dugong.HOUSE_Z[1] + HOUSE_SHIFT, dugong.HOUSE_X
    sill, head = dugong.BRIDGE + 7.6, dugong.BRIDGE + 17.4
    if scrap:
        ak.panel(add, m, tier, "bridge_front", ak.rect("z", z + 0.1, (-x + 1.0, sill - 5.0), (-x + 24.0, head - 4.0)), "+z", scale=scale)
        ak.panel(add, m, tier, "bridge_side", ak.rect("x", x + 0.1, (sill - 5.0, z - 30.0), (head - 4.0, z - 8.0)), "+x", scale=scale)
        return parts
    for side in (-1, 1):
        a, b = sorted((side * 0.2, side * (x - 0.6)))
        ak.panel(add, m, tier, f"bridge_front{side}", ak.rect("z", z + 0.1, (a, sill), (b, head)), "+z", slit=((side * 9.0, sill + 5.6, z + 0.1), 11.0), seams=16.0,
                 scale=scale)
        ak.panel(add, m, tier, f"bridge_side{side}", ak.rect("x", side * (x + 0.1), (sill, z - 43.0), (head, z - 6.0)), "+x" if side > 0 else "-x",
                 slit=((side * (x + 0.1), sill + 5.6, z - 16.0), 8.0), seams=16.0, scale=scale)
    return parts


# --- the picture and the preview ----------------------------------------------------------------------------------------------------------

def tyre():
    """The stock tyre as the game draws it (build_tyres.py's all-terrain one at this vehicle's size), its outer face toward +x."""
    m = {key: tiled_material("Shown" + key.title(), "basicGate.dds", 6, "basicGate_n.dds", rough=rough, tint=tint) for key, rough, tint in (
        ("rubber", 0.95, (0.22, 0.22, 0.22)), ("smooth", 0.95, (0.16, 0.16, 0.155)), ("dark", 0.55, (0.4, 0.4, 0.4)), ("steel", 0.5, (0.75, 0.77, 0.75)),
        ("patch", 0.7, (0.6, 0.36, 0.3)))}
    ob = join("tyre", build_tyres.build_allterrain(m))
    ob.data.transform(Matrix.Diagonal((WHEEL_W / build_tyres.MODEL, WHEEL_R / build_tyres.MODEL, WHEEL_R / build_tyres.MODEL, 1.0)))
    return ob, m


def wheels(ob, steer=0.0):
    """The ten wheels placed, the left ones turned round (the model's outer face is +x, the game's left), the front two pairs steered."""
    return [placed(ob, (side * WHEEL_X, HUB_Y, z), (0.0, 0.0, (0.0 if side > 0 else math.pi) + (-steer if z > 30.0 else 0.0))) for z in AXLES for side in (-1, 1)]


def render_preview(path, body, ramp, gate, armour):
    """EEVEE renders on sand, the wheels placed: the ramp up; its lowered, the front wheels steered; each armour tier."""
    cam = render_setup(GROUND, size=12000)
    sand = bpy.data.materials["water"].node_tree.nodes["Principled BSDF"]
    sand.inputs["Base Color"].default_value, sand.inputs["Roughness"].default_value = (0.42, 0.34, 0.24, 1.0), 0.95
    for ob in armour.values():
        ob.hide_render = True
    ramp.location, gate.location = B((0, RAMP_Y, -HALF_Z + RAMP_L)), B((0, RAMP_Y, -HALF_Z - dugong.GATE_T / 2))
    whole = [("", (330, 190, 430)), ("-rear", (-340, 210, -420)), ("-side", (-520, 40, 10))]
    render(cam, path, whole + [("-game", (330, 420, -60)), ("-top", (0, 900, 1))], target=(0, 0, 0))
    render(cam, path, [("-front", (40, 0, 420)), ("-corner", (190, 40, 300))], target=(20, 0, 170))
    render(cam, path, [("-house", (-90, 100, 60))], target=(0, 45, 170))
    render(cam, path, [("-under", (150, -32, 150))], target=(20, -14, 60))
    render(cam, path, [("-gear", (170, 60, 30))], target=(75, 0, 90))
    render(cam, path, [("-bridge", (0, 62, 150))], target=(0, 52, 194))
    for tier in armour:
        for name, ob in armour.items():
            ob.hide_render = name != tier
        render(cam, path, [(f"-{tier}{suffix}", eye) for suffix, eye in whole[:2]], target=(0, 0, 0))
    for ob in armour.values():
        ob.hide_render = True
    # Lowered: slid out and tilted to the ground, the hull kneeling (MadBeepMod's ramp), the gate sunk.
    ramp.location, gate.location = B((0, RAMP_Y, -HALF_Z)), B((0, RAMP_Y - 16.0, -HALF_Z - dugong.GATE_T / 2))
    ramp.rotation_euler = (math.asin((RAMP_Y - GROUND) / RAMP_L), 0, 0)
    render(cam, path, [("-ramp", (-260, 120, -470))], target=(0, 0, -200))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepDromedary"
    m = materials()
    m["rubber"] = tiled_material("Rubber", "basicGate.dds", 6, "basicGate_n.dds", rough=0.95, tint=(0.18, 0.18, 0.175))
    m.update(dugong.barge_materials())
    # What was welded on for the land: a greyer steel than the barge's rust, and a worn yellow.
    m["frame"] = tiled_material("Frame", "Corrosion_C_12.dds", 24, "Corrosion_C_12_n.dds", rough=0.75, metal=0.45, tint=(0.36, 0.3, 0.27))
    m["drum"] = tiled_material("Drum", "redpaintrust.dds", 12, "redpaintrust_n.dds", rough=0.7, tint=(0.7, 0.42, 0.34))
    m["cylinder"] = tiled_material("Cylinder", "Severe_C_25.dds", 20, "Severe_C_25_n.dds", rough=0.6, tint=(0.8, 0.72, 0.6))
    m["yellow"] = tiled_material("Yellow", "Severe_C_25.dds", 20, "Severe_C_25_n.dds", rough=0.7, tint=(0.85, 0.8, 0.7))
    m.update(ak.materials())
    parts = ship(m)
    for build in (running_gear, guards, front, rear, sides, roof):
        build(m, parts.append)
    parts = [dugong.without_pale(ob) for ob in parts]
    body, ramp = join("body", parts), join("ramp", build_ramp(m))
    armour = {tier: join(f"armour_{tier}", build_armour(m, tier)) for tier in ("scrap", "plates")}
    used = []
    for ob, name, dirt in ((body, "body", dugong.grime), (ramp, "ramp", None), *((ob, f"armour_{tier}", None) for tier, ob in armour.items())):
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_dromedary_{name}.mesh"), dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_dromedary.material"), prefix, used, OUT_DIR)

    if PICTURE or PREVIEW:
        gate = join("gate", dugong.build_gate(m))
        wheel, tyre_materials = tyre()
    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, RAMP_Y, -HALF_Z + RAMP_L)), placed(gate, (0, RAMP_Y, -HALF_Z - dugong.GATE_T / 2))] + wheels(wheel),
                beneath=[suspension_frame([(z, WHEEL_X - WHEEL_W / 2, HUB_Y) for z in AXLES])])
    if PREVIEW:
        show_tints({mat.name: mat for mat in (*m.values(), *tyre_materials.values())})
        show_tiling([body, ramp, gate, wheel, *armour.values()])
        wheels(wheel, steer=0.5)
        wheel.hide_render = True
        render_preview(PREVIEW, body, ramp, gate, armour)


if __name__ == "__main__":
    main()
