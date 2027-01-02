"""Builds the Cetus in Blender (headless) and writes the game meshes: a 90 by 28 m riveted steel barge after the game's own barge wrecks,
whole and working. A flat-bottomed hull with raked ends and rounded corners, a heavy rounded bulwark all round, a well deck amidships
between a raised fore deck (rising a little toward the bow) and an aft deck, each reached up a slope either side; a transverse mast
structure amidships with two poles, a yard and shrouds; the bridge house on the aft deck with its stacks; a wide telescoping ramp either
side amidships, stowed under the deck behind a gate that sinks into the hull side (their own meshes).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/cetus/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit, the game's barge textures tiled as the wrecks have them (Barge01's riveted plating and bands on the hull, the bulwark and
the house; CraftPanel on the decks), ambient occlusion and grime in the vertex colours. Writes madbeep_cetus_hull.mesh, _deck, _house and
_mast (the body in four parts: each stays under the 65,535 vertices a mesh takes and is culled on its own), madbeep_cetus_ramp_outer.mesh,
madbeep_cetus_ramp_inner.mesh, madbeep_cetus_gate.mesh, the rudders'
madbeep_cetus_rudder.mesh (its origin on its stock, RUDDER_*) and madbeep_cetus.material, and prints the hull's displacement at its draft.
The screws are the fitted items' meshes (build_propellers.py), drawn turning on the shafts' ends (SCREW_*); --preview also renders the
rudders hard over each way and the screws (-helm-*).

Geometry is in the game's vehicle space (units of 10 cm; x across, +x port, y up, z forward, origin at the physics box's middle): the box is
280 by 55 by 906, floating 32 deep, so the water is at y 4.5 (WATER) and the well deck's top at y 27.5 (DECK). The decks are as
Cetus.cs gives them (FORE_*, AFT_*, the slopes); the ramps are hinged at (+-HINGE_X, HINGE_Y, 0), RAMP_W wide and RAMP_L long, each mesh lying
along -z from its hinge-side end (the game turns them to their side).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, steering_wheel,  # noqa: E402
                             tiled_material, torus, tube, write_tiled_materials)
from common.boatkit import (Lofted, export_part, fender, fitted_screw, headlamp, materials, own_uvs, rails, render, render_helm, render_setup, show_tiling,  # noqa: E402
                            show_tints, sidelight, sweep, taken, tunnel_port, white_light, window_wall)
from parts.boats import anchorkit  # noqa: E402

HALF_X, HALF_Z, KEEL, DECK, WATER = 140.0, 453.0, -27.5, 27.5, 4.5
SIDE = 139.0          # the hull's side amidships
RIM = 12.0            # the bulwark over the deck's edge
FORE_Z0, FORE_Z1, FORE_AFT, FORE_FORE = 200.0, 430.0, 40.0, 52.0
AFT_Z1, AFT_FLOOR = -262.0, 40.0
SLOPE_X0, SLOPE_X1 = 76.0, 136.0
FORE_SLOPE, AFT_SLOPE = (125.0, 200.0), (-262.0, -187.0)
# The plan's rounded corners: the side runs straight to BOW_Z / STERN_Z, then round a quarter circle to the end.
BOW_Z, BOW_R, STERN_Z, STERN_R = 413.0, 40.0, -423.0, 30.0
# The bottom is flat from STERN_FLAT to BOW_FLAT, raked up to BOW_TOP and STERN_TOP at the ends.
BOW_FLAT, STERN_FLAT, BOW_TOP, STERN_TOP = 348.0, -372.0, 16.5, 15.5
RAMP_W, RAMP_L, OUTER_L, OVERLAP, DROP = 150.0, 160.0, 88.0, 8.0, 1.8
PLATE_T = 1.5
HINGE_X, HINGE_Y = 137.0, 26.5
GAP = 78.5            # the bulwark's gap at the ramps (the opening's 75 and a guide post)
GATE_H, GATE_T, GATE_SINK = 13.0, 1.8, 14.0
# The mast structure: the pedestal (its body box x +-25, y 27.5..60.5, z +-6), the poles at +-POLE_X up to POLE_TOP, the yard at YARD_Y.
POLE_X, POLE_TOP, YARD_Y = 18.0, 175.0, 170.0
# The bridge house (its body box x +-50, y 40..94, z -355..-285 with the stacks), the bridge's floor and the seats' row.
HOUSE = (-50.0, 50.0, -345.0, -285.0)
BRIDGE, HOUSE_TOP, SEAT_Z = 66.0, 94.0, -298.0
SEATS_X = (0.0, -16.0, 16.0, -32.0, 32.0)
# What the code places (Cetus.cs): lamps, navigation lights, exhausts, screws.
MASTHEAD, AFTER_MASTHEAD, STERN_LIGHT = (0.0, 177.0, 1.0), (0.0, 225.0, -318.0), (0.0, 46.2, -454.4)
SIDELIGHT = (51.0, 78.0, -290.0)
FLOODS = (((0.0, 168.0, 3.0), (0.0, -0.8, 1.0)), ((0.0, 168.0, -3.0), (0.0, -0.8, -1.0)))
SEARCHLIGHT = (0.0, 97.0, -290.0)
RAMP_LAMP = ((128.0, 50.0, 82.0), (1.0, -0.5, -0.4))
STACK_X, STACK_TOP, STACK_Z = 30.0, 115.0, -350.0
SCREW_X, SCREW_Y, SCREW_Z = 50.0, -17.0, -432.0
# The turret nodes (x, z) at the bulwark (Cetus.cs), port side's and the stern's.
MOUNTS = ((134.0, 100.0), (134.0, -100.0), (134.0, 290.0), (123.7, 437.7), (82.0, 448.0), (134.0, -300.0), (126.7, -440.7), (0.0, -448.0))
# The screws' blades' length (the stock large one's: Cetus.cs's screw slots) and the rudders' stocks (+-SCREW_X, RUDDER_Y, RUDDER_Z), in
# the middle of their chord (Cetus.cs's rudder parts turn about them).
SCREW_RADIUS, RUDDER_Y, RUDDER_Z = 11.0, -6.0, -444.5
# The Barge01 atlas' bands (rows from the image's top): the riveted plating, the corrugated plate, the rail strip.
PLATING, CORRUGATED, STRIP = (0.62, 1.0), (0.44, 0.565), (0.575, 0.605)
TILE = 100.0
# The anchors (anchorkit's heavy one at ANCHOR_SCALE) in the bow's face either side (+-ANCHOR_X): hauled up a hawse pipe that runs up and
# aft at the flukes' tilt from upright, so that the flukes lie upright against the face, their pin ANCHOR_PIN_Y high; the pipe comes out on
# the fore deck, its chain from there to the windlass' gypsy (GYPSY_X). anchor(side): the hawse (where the chain leaves the hull), the turn,
# the stowed shackle's place and the deck pipe's.
ANCHOR_X, ANCHOR_PIN_Y, ANCHOR_SCALE, GYPSY_X = 62.0, 24.0, 1.4, 13.5
# The side thrusters' tunnels (the thruster slot's place, drawn whether a set is fitted or not): where the framework has them by default,
# 0.4 of the length from the middle and half the draft under the water, PORT_R the tunnel's radius (a large set's on the stock engines).
# Their mouths lie in the bilge, opened out along it as a tunnel through a round bilge is.
THRUSTER_Y, THRUSTER_Z, PORT_R = -11.5, 362.4, 7.0


def beam(z):
    """The hull's half width at z (its side, in plan)."""
    if z > BOW_Z:
        return SIDE - BOW_R + math.sqrt(max(0.0, BOW_R ** 2 - (z - BOW_Z) ** 2))
    if z < STERN_Z:
        return SIDE - STERN_R + math.sqrt(max(0.0, STERN_R ** 2 - (z - STERN_Z) ** 2))
    return SIDE


def bottom(z):
    if z > BOW_FLAT:
        return KEEL + (BOW_TOP - KEEL) * ((z - BOW_FLAT) / (HALF_Z - BOW_FLAT)) ** 1.15
    if z < STERN_FLAT:
        return KEEL + (STERN_TOP - KEEL) * ((STERN_FLAT - z) / (STERN_FLAT + HALF_Z)) ** 1.15
    return KEEL


# The deck's edge along the hull (the top of its side): the aft deck, down its slopes, the well, up the fore slopes and the fore deck's rise.
SHEER = [(-HALF_Z, AFT_FLOOR), (AFT_SLOPE[0], AFT_FLOOR), (AFT_SLOPE[1], DECK), (FORE_SLOPE[0], DECK), (FORE_SLOPE[1], FORE_AFT),
         (FORE_Z1, FORE_FORE), (HALF_Z, FORE_FORE)]


def sheer(z):
    for (z0, y0), (z1, y1) in zip(SHEER, SHEER[1:]):
        if z <= z1:
            return y0 + (y1 - y0) * max(0.0, (z - z0)) / (z1 - z0)
    return SHEER[-1][1]


def fore_floor(z):
    return FORE_AFT + (FORE_FORE - FORE_AFT) * min(1.0, max(0.0, (z - FORE_Z0) / (FORE_Z1 - FORE_Z0)))


def section(z):
    """The outside's right half at z: the flat bottom, the bilge, the side up to the deck's edge."""
    b, lo, top = beam(z), bottom(z), sheer(z)
    knuckle = lo + 19.0
    return [(0.0, lo), (b - 49.0, lo), (b - 17.0, lo + 14.0), (b - 2.0, lo + 17.8), (b, knuckle)] + [
        (b, knuckle + (top - knuckle) * f) for f in (0.25, 0.5, 0.75, 1.0)]


def stations():
    zs = {-HALF_Z, HALF_Z, STERN_FLAT, BOW_FLAT} | {z for z, _ in SHEER}
    zs |= {STERN_Z + STERN_R * math.sin(-math.pi / 2 * i / 10) for i in range(11)}
    zs |= {BOW_Z + BOW_R * math.sin(math.pi / 2 * i / 10) for i in range(11)}
    zs |= {STERN_FLAT + (STERN_Z - STERN_FLAT) * i / 6 for i in range(7)} | {BOW_FLAT + (BOW_Z - BOW_FLAT) * i / 6 for i in range(7)}
    zs |= {float(z) for z in range(-360, 341, 20)}
    zs = sorted(zs)
    kept = [zs[0]]
    for z in zs[1:-1]:
        if z - kept[-1] > 0.5 and zs[-1] - z > 0.5:
            kept.append(z)
    return kept + [zs[-1]]


HULL = Lofted(stations(), section)


def anchor(side):
    """The anchor stowed in the bow's face (side 1 port, -1 starboard): its hawse, its turn, its shackle's place, its deck pipe's top."""
    s, c = math.sin(anchorkit.FLUKE_TILT), math.cos(anchorkit.FLUKE_TILT)
    up = Vector((0.0, c, -s))
    turn = anchorkit.frame((1.0, 0.0, 0.0), up)
    pin = Vector((side * ANCHOR_X, ANCHOR_PIN_Y, HALF_Z))
    origin = pin - turn @ Vector((0.0, anchorkit.HEAVY_PIN * ANCHOR_SCALE, 0.0))
    # Clear of the face's plating (the bulwark's plate stands 0.15 proud of it).
    origin = anchorkit.clear("heavy", turn, origin, ANCHOR_SCALE, lambda p: p.z - (HALF_Z + 0.15), (0.0, 0.0, 1.0))
    hawse = origin + up * ((origin.z - HALF_Z) / s)
    deck = origin + up * ((FORE_FORE - origin.y) / c)
    return hawse, turn, origin, deck


def band(top_y, rows=PLATING, tile=TILE, bottom_y=None):
    """own_uvs' rule laying a band of the Barge01 atlas over walls: rows[0] at top_y, down the image as the wall goes down (tile units a
    whole image, or the band stretched to reach bottom_y); floors and roofs keep the projection."""
    scale = (rows[1] - rows[0]) / (top_y - bottom_y) if bottom_y is not None else 1.0 / tile

    def rule(p, n):
        if abs(n[1]) > max(abs(n[0]), abs(n[2])):
            return None
        u = p[2] if abs(n[0]) > abs(n[2]) else p[0]
        return u / tile, rows[0] + (top_y - p[1]) * scale
    return rule


def shell_band(p, n):
    """own_uvs' rule for the hull's shell, which keeps it off the atlas' other things: band(DECK), over the well deck's height the rail strip and
    the corrugated plate above PLATING, drawn out where the deck's edge stands higher than they reach; the bottom in PLATING to and fro."""
    uv = band(DECK)(p, n)
    if uv is None:
        return p[0] / TILE, PLATING[0] + 0.02 + abs((p[2] / TILE) % 0.68 - 0.34)
    if p[1] <= DECK:
        return uv
    return uv[0], PLATING[0] - (p[1] - DECK) * min(1.0 / TILE, (PLATING[0] - CORRUGATED[0]) / max(0.1, sheer(p[2]) - DECK))


def banded(add, rule):
    """An add that gives each part rule's own UVs first."""
    return lambda ob: add(own_uvs(ob, rule))


def plan_slab(name, z0, z1, half, top, base, mats, count=None):
    """A slab over the plan from z0 to z1: half(z) wide either side, its top at top(z) and its bottom at base; the hull's stations between
    (count more if given). Its top is mats[0], its sides and ends mats[1]."""
    import bmesh
    from common.blendkit import mesh_object
    zs = sorted({z0, z1} | {z for z in HULL.zs if z0 < z < z1} | ({z0 + (z1 - z0) * i / count for i in range(count + 1)} if count else set()))
    bm = bmesh.new()
    rings = [[bm.verts.new(B(p)) for p in ((-half(z), top(z), z), (half(z), top(z), z), (half(z), base, z), (-half(z), base, z))] for z in zs]
    for a, b in zip(rings, rings[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k])).material_index = 0 if k == 0 else 1
    bm.faces.new(rings[0][::-1]).material_index = 1
    bm.faces.new(rings[-1]).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mats[0])
    ob.data.materials.append(mats[1])
    return ob


def rim_path(bow, gap=GAP):
    """The run of the bulwark in plan as (x, y, z, nx, nz), its base at the deck's edge (sheer) and the outward way across it: round the bow
    from the port side's gap to the starboard side's (bow), or round the stern from the starboard side's to the port side's; points on
    the sides every 20 and at each change of the sheer, every 9 degrees round a corner, every 20 across an end."""
    def straight(side, za, zb):
        lo, hi = min(za, zb), max(za, zb)
        zs = {za, zb} | {z for z, _ in SHEER if lo < z < hi} | {float(z) for z in range(-460, 461, 20) if lo < z < hi}
        return [(side * SIDE, z, float(side), 0.0) for z in sorted(zs, reverse=za > zb)]

    def corner(cx, cz, r, a0, a1):
        return [(cx + r * math.cos(a), cz + r * math.sin(a), math.cos(a), math.sin(a)) for a in (a0 + (a1 - a0) * i / 10 for i in range(11))]

    def across(z, x0, x1, nz):
        n = max(2, round(abs(x1 - x0) / 20) + 1)
        return [(x0 + (x1 - x0) * i / (n - 1), z, 0.0, nz) for i in range(n)]

    if bow:
        c = SIDE - BOW_R
        pts = (straight(1, gap, BOW_Z) + corner(c, BOW_Z, BOW_R, 0.0, math.pi / 2) + across(HALF_Z, c, -c, 1.0)
               + corner(-c, BOW_Z, BOW_R, math.pi / 2, math.pi) + straight(-1, BOW_Z, gap))
    else:
        c = SIDE - STERN_R
        pts = (straight(-1, -gap, STERN_Z) + corner(-c, STERN_Z, STERN_R, math.pi, 1.5 * math.pi) + across(-HALF_Z, -c, c, -1.0)
               + corner(c, STERN_Z, STERN_R, 1.5 * math.pi, 2 * math.pi) + straight(1, STERN_Z, -gap))
    clean = []
    for p in pts:
        if not clean or math.dist((p[0], p[1]), (clean[-1][0], clean[-1][1])) > 0.3:
            clean.append(p)
    return [(x, sheer(z), z, nx, nz) for x, z, nx, nz in clean]


def build_hull(m):
    """The hull: its plating (the atlas' riveted band down from the well deck's edge, bands over it where the sheer rises), the bulwark and
    its rounded cap rail round both ends with a gap either side for the ramps and a guide post at each end of a gap, the slots the ramps
    slide out of, old tyres hung as fenders, the side thrusters' tunnel mouths, the anchors' hawse pipes in the bow's face with the bolster plates their flukes lie on, the two screws on their shafts under the raked stern and a rudder
    behind each."""
    parts = []
    add = parts.append
    shell = HULL.shell("hull", m["barge"])
    add(own_uvs(shell, shell_band))
    # The bulwark: plating from 1 under the deck's edge to under the cap rail, the cap rail (the atlas' rail strip) over it.
    plate = [(-0.15, -1.0), (-0.15, RIM - 1.8), (1.1, RIM - 1.8), (1.1, -1.0)]
    cap = [(0.45 + 1.6 * math.cos(a), RIM - 1.5 + 1.5 * math.sin(a)) for a in (2 * math.pi * i / 14 for i in range(14))]
    plate_uv = lambda s, d, h: (s / TILE, CORRUGATED[0] + (RIM - 1.8 - h) / (RIM - 0.8) * (CORRUGATED[1] - CORRUGATED[0]))
    cap_uv = lambda s, d, h: (s / TILE, STRIP[0] + (h - RIM + 3.0) / 3.0 * (STRIP[1] - STRIP[0]))
    # Each run's ends lie inside the gaps' guide posts, a little apart so that no two end faces share a plane.
    for name, bow in (("bow", True), ("stern", False)):
        path = rim_path(bow, GAP - 0.8)
        add(sweep(f"bulwark_{name}", path, plate, m["barge"], plate_uv))
        add(sweep(f"cap_{name}", rim_path(bow, GAP - 1.2), cap, m["barge"], cap_uv))
        # The waterway along the deck's edge inside it, a dark iron strip as the wrecks show.
        add(sweep(f"waterway_{name}", rim_path(bow, GAP - 0.4), [(1.0, -0.1), (5.0, -0.1), (5.0, 0.12), (1.0, 0.12)], m["dark"]))
        # Knees inside the bulwark every 4 m, none where a turret stands.
        for i, (x, y, z, nx, nz) in enumerate(path[1:-1]):
            if i % 2 or any(math.dist((abs(x), z), mount) < 9.0 for mount in MOUNTS):
                continue
            ix, iz = x - nx * 0.9, z - nz * 0.9
            add(hull(f"knee_{name}{i}", [(ix - nx * dd + nz * t, yy, iz - nz * dd - nx * t) for t in (-0.3, 0.3) for dd, yy in
                                         ((0.0, y), (0.0, y + RIM - 3.0), (3.5, y))], m["dark"], 0.05))
    for side in (-1, 1):
        for k, z in enumerate((-GAP + 1.75, GAP - 1.75)):
            # The guide posts the gate sinks between, and the slot under the deck's edge the ramp slides out of.
            x0, x1 = sorted((side * (SIDE - 3.4), side * (SIDE + 0.6)))
            add(box(f"post{side}{k}", (x0, DECK - 4.0, z - 1.75), (x1, DECK + RIM + 0.6, z + 1.75), m["steel"], 0.25))
        x0, x1 = sorted((side * (SIDE - 14.0), side * (SIDE + 0.3)))
        add(box(f"slot{side}", (x0, 21.0, -76.0), (x1, 26.6, 76.0), m["dark"], 0.1))
        x0, x1 = sorted((side * (SIDE - 3.0), side * (SIDE + 0.4)))
        add(box(f"sill{side}", (x0, 26.6, -75.0), (x1, DECK + 0.1, 75.0), m["steel"], 0.15))
        for i, z in enumerate((-350.0, -250.0, -150.0, 150.0, 250.0, 350.0)):
            fender(add, f"fender{side}{i}", (side * (beam(z) + 2.4), 17.0, z), m, radius=3.6)
        for end, z in (("bow", THRUSTER_Z), ("stern", -THRUSTER_Z)):
            tunnel_port(add, f"thruster_{end}{side}", HULL.side, side, THRUSTER_Y, z, PORT_R, m)
        # The screw on its shaft out of the raked bottom, an A bracket holding it, the rudder behind it.
        x = side * SCREW_X
        add(tube(f"shaft{side}", [(x, SCREW_Y, -392.0), (x, SCREW_Y, SCREW_Z + 1.5)], 0.9, m["dark"]))
        for k in (-1, 1):
            add(tube(f"bracket{side}{k}", [(x + k * 8.0, bottom(-420.0) + 2.0, -420.0), (x, SCREW_Y, -424.0)], 0.6, m["steel"]))
        # The screw is the fitted item, drawn turning by the game on the shaft's end; the rudder a part of its own turning on its stock (both
        # sides drawn with the port one's mesh).
        add(box(f"rudder{side}", (x - 0.6, -26.0, -449.0), (x + 0.6, bottom(-445.0) + 1.0, -440.0), m["barge"], 0.2))
        add(tube(f"rudder_stock{side}", [(x, -6.0, RUDDER_Z), (x, bottom(RUDDER_Z) + 3.0, RUDDER_Z)], 0.7, m["dark"]))
        # The hawse pipe's mouth in the bow's face (a ring round its dark bore) the anchor's shank goes into, the bolster plate behind its
        # flukes (anchor(): the anchor itself is its own mesh, drawn stowed there by the game).
        hawse, turn, origin, _ = anchor(side)
        up = turn.col[1]
        add(tube(f"hawse_bore{side}", [tuple(hawse + up * 4.0), tuple(hawse - up * 1.0)], 2.3, m["dark"], sides=14))
        add(tube(f"hawse_ring{side}", [tuple(hawse + up * 1.4), tuple(hawse - up * 0.75)], 3.1, m["steel"], sides=16))
        pts = anchorkit.placed(anchorkit.outer_points("heavy"), turn, origin, ANCHOR_SCALE)
        out, lo, hi = min(p.z for p in pts) - 0.15, min(p.y for p in pts) - 1.0, max(p.y for p in pts) + 1.0
        add(box(f"bolster{side}", (side * ANCHOR_X - 9.5, lo, HALF_Z - 0.3), (side * ANCHOR_X + 9.5, hi, out), m["barge"], 0.2))
    return parts


def build_deck(m):
    """The decks: the well's plating, the raised fore deck (its top rising 1.2 m toward the bow) and aft deck as blocks on it with a
    bulkhead toward the well, the slopes up to them along the bulwark, rails where a drop is more than a step, the hatches' coamings in the
    well, bollards, mushroom vents, the windlass with the anchors' chains from its gypsies to their deck pipes and a jack staff at the bow, the ensign
    staff at the stern beside the gun there and the stern light on the hull's face under it, and the lamps lighting the ramps."""
    parts = []
    add = parts.append
    deck = [m["panel"], m["barge"]]
    add(box("well", (-SIDE + 0.1, 26.8, AFT_Z1 + 1.0), (SIDE - 0.1, DECK, FORE_Z0 - 1.0), m["panel"], 0.0))
    # The raised decks end at the hull's last stations: nearer the ends their corners would stand out through its round ones.
    add(own_uvs(plan_slab("fore_deck", FORE_Z0, HULL.zs[-2], lambda z: beam(z) - 0.1, fore_floor, 26.8, deck), band(DECK)))
    add(own_uvs(plan_slab("aft_deck", HULL.zs[1], AFT_Z1, lambda z: beam(z) - 0.1, lambda z: AFT_FLOOR, 26.8, deck), band(DECK)))
    for side in (-1, 1):
        x0, x1 = side * SLOPE_X0, side * (SIDE - 1.15)
        for name, (za, zb), (ya, yb) in (("fore", FORE_SLOPE, (DECK, FORE_AFT)), ("aft", AFT_SLOPE, (AFT_FLOOR, DECK))):
            pts = [(x, y, z) for x in (x0, x1) for (y, z) in ((ya, za), (yb, zb), (26.9, za), (26.9, zb))]
            add(own_uvs(hull(f"slope_{name}{side}", pts, m["panel"], 0.0), band(DECK)))
            # Anti-slip bars across the slope.
            for i in range(1, 9):
                t = i / 9
                z, y = za + (zb - za) * t, ya + (yb - ya) * t
                add(box(f"cleat_{name}{side}{i}", (min(x0, x1) + 2.0, y - 0.2, z - 0.4), (max(x0, x1) - 2.0, y + 0.35, z + 0.4), m["steel"], 0.1))
        # Rails: along the slope's inner side where it stands over a step above the well, and along the raised decks' edges toward it.
        fz = FORE_SLOPE[0] + (FORE_SLOPE[1] - FORE_SLOPE[0]) * 3.0 / (FORE_AFT - DECK)
        az = AFT_SLOPE[1] - (AFT_SLOPE[1] - AFT_SLOPE[0]) * 3.0 / (AFT_FLOOR - DECK)
        rails(add, f"fore_slope_rail{side}", [(side * (SLOPE_X0 + 0.6), DECK + 3.0, fz), (side * (SLOPE_X0 + 0.6), FORE_AFT, FORE_Z0 + 0.6)], m,
              height=10.0, every=12.0, last=False)
        rails(add, f"aft_slope_rail{side}", [(side * (SLOPE_X0 + 0.6), DECK + 3.0, az), (side * (SLOPE_X0 + 0.6), AFT_FLOOR, AFT_Z1 - 0.6)], m,
              height=10.0, every=12.0, last=False)
    rails(add, "fore_edge_rail", [(-SLOPE_X0 - 0.6, FORE_AFT, FORE_Z0 + 0.6), (SLOPE_X0 + 0.6, FORE_AFT, FORE_Z0 + 0.6)], m, height=10.0, every=12.0)
    rails(add, "aft_edge_rail", [(-SLOPE_X0 - 0.6, AFT_FLOOR, AFT_Z1 - 0.6), (SLOPE_X0 + 0.6, AFT_FLOOR, AFT_Z1 - 0.6)], m, height=10.0, every=12.0)
    # The hatches' coamings, flush enough to drive over: two hatches either side of the mast, fore and aft.
    for i, (za, zb) in enumerate(((18.0, 112.0), (-112.0, -18.0), (-235.0, -130.0), (130.0, 190.0))):
        for k, (xa, xb) in enumerate(((-66.0, -6.0), (6.0, 66.0))):
            if i >= 2 and k == 0:
                xa, xb = -66.0, 66.0
            elif i >= 2:
                continue
            for j, (lo, hi) in enumerate((((xa, DECK - 0.1, za), (xb, DECK + 0.35, za + 1.6)), ((xa, DECK - 0.1, zb - 1.6), (xb, DECK + 0.35, zb)),
                                          ((xa, DECK - 0.1, za + 1.6), (xa + 1.6, DECK + 0.35, zb - 1.6)),
                                          ((xb - 1.6, DECK - 0.1, za + 1.6), (xb, DECK + 0.35, zb - 1.6)))):
                add(box(f"coaming{i}{k}{j}", lo, hi, m["dark"], 0.1))
    for side in (-1, 1):
        for i, (z, y) in enumerate(((-150.0, DECK), (230.0, fore_floor(230.0)), (340.0, fore_floor(340.0)), (-360.0, AFT_FLOOR),
                                    (-405.0, AFT_FLOOR))):
            x = side * 126.0
            bollard(add, f"bollard{side}{i}", x, y, z, m)
        for i, (x, z) in enumerate(((70.0, -385.0), (70.0, 360.0))):
            y = AFT_FLOOR if z < 0 else fore_floor(z)
            add(tube(f"vent{side}{i}", [(side * x, y - 0.5, z), (side * x, y + 7.0, z), (side * x, y + 9.0, z + 2.5)], 1.4, m["red"], sides=12))
            add(cylinder(f"vent_cowl{side}{i}", (side * x, y + 9.2, z + 3.6), 2.2, 1.6, m["red"], axis="z", segments=14, bevel=0.3))
        # The lamp lighting the ramp from just fore of its opening, on a post.
        (lx, ly, lz), d = RAMP_LAMP
        add(tube(f"ramp_lamp_post{side}", [(side * lx, DECK, lz), (side * lx, ly - 1.8, lz), (side * (lx - 1.0), ly - 1.0, lz + 0.4)], 0.45, m["dark"]))
        lamp(add, f"ramp_lamp{side}", (side * lx, ly, lz), (side * d[0], d[1], d[2]), m, 1.3)
    # The windlass at the bow, its chains to the hawses.
    wy = FORE_FORE
    add(box("windlass_bed", (-20.0, wy - 0.2, 432.0), (20.0, wy + 2.0, 442.0), m["dark"], 0.3))
    add(cylinder("windlass_barrel", (0.0, wy + 5.0, 437.0), 3.0, 22.0, m["red"], axis="x", segments=16, bevel=0.3))
    for side in (-1, 1):
        add(cylinder(f"gypsy{side}", (side * GYPSY_X, wy + 5.0, 437.0), 4.0, 3.0, m["dark"], axis="x", segments=16, bevel=0.3))
        add(box(f"windlass_cheek{side}", (side * 11.0 - 0.8, wy, 433.0), (side * 11.0 + 0.8, wy + 8.0, 441.0), m["steel"], 0.2))
        _, turn, _, deck = anchor(side)
        up = turn.col[1]
        add(tube(f"deck_pipe{side}", [tuple(deck - up * 1.2), tuple(deck + up * 1.0)], 3.0, m["steel"], sides=16))
        add(tube(f"deck_bore{side}", [tuple(deck - up * 0.6), tuple(deck + up * 1.1)], 2.3, m["dark"], sides=14))
        lift = 0.72 * ANCHOR_SCALE
        anchorkit.chain(add, f"chain{side}", (deck.x - side * 1.5, wy + lift, deck.z), (side * (GYPSY_X + 2.0), wy + lift, 437.0), "heavy",
                        m["dark"], ANCHOR_SCALE)
    add(tube("jack_staff", [(0.0, wy + 11.0, 448.5), (0.0, wy + 38.0, 448.5)], 0.35, m["post"]))
    add(tube("ensign_staff", [(-40.0, AFT_FLOOR, -449.6), (-40.0, AFT_FLOOR + 45.0, -449.6)], 0.4, m["post"]))
    add(hull("ensign", [(x, y, -449.6 + dz) for dz in (-0.06, 0.06) for (x, y) in ((-40.4, AFT_FLOOR + 44.0), (-40.4, AFT_FLOOR + 33.0),
                                                                                  (-60.0, AFT_FLOOR + 44.0), (-60.0, AFT_FLOOR + 33.0))],
             m["red"], 0.0))
    white_light(add, "stern_light", STERN_LIGHT, -1, m)
    return parts


def bollard(add, name, x, y, z, m):
    """A double bollard on its base plate, its posts along z."""
    add(box(f"{name}_base", (x - 2.6, y - 0.2, z - 6.0), (x + 2.6, y + 0.8, z + 6.0), m["dark"], 0.3))
    for k in (-1, 1):
        add(cylinder(f"{name}_post{k}", (x, y + 3.0, z + k * 3.2), 1.8, 4.6, m["dark"], axis="y", segments=14, bevel=0.2))
        add(cylinder(f"{name}_cap{k}", (x, y + 5.5, z + k * 3.2), 2.3, 0.6, m["dark"], axis="y", segments=14, bevel=0.15))


def lamp(add, name, at, way, m, radius):
    """A floodlight: a bucket behind its glass, the glass's middle at the game point at, facing the direction way."""
    n = Vector(way).normalized()
    p = Vector(at)
    add(tube(f"{name}_bucket", [tuple(p - n * 2.2), tuple(p - n * 0.15)], radius, m["dark"], sides=14))
    add(tube(f"{name}_glass", [tuple(p - n * 0.2), tuple(p + n * 0.05)], radius * 0.85, m["glass"], sides=14))
    add(tube(f"{name}_rim", [tuple(p - n * 0.3), tuple(p - n * 0.05)], radius * 1.1, m["steel"], sides=14))


def build_mast(m):
    """The mast structure amidships: the pedestal (a wedge across the deck), two poles up from its slopes, a crosstree and the yard over
    them, the masthead light on a post over the yard's middle and the two floodlights under it, the shrouds down to the bulwarks with their
    turnbuckles, and rungs up the starboard pole."""
    parts = []
    add = banded(parts.append, band(60.5, PLATING, 70.0, DECK))
    add(hull("pedestal", [(x, y, z) for z in (-6.0, 6.0) for (x, y) in ((-25.0, DECK - 0.3), (25.0, DECK - 0.3), (-7.0, 60.5), (7.0, 60.5))],
             m["barge"], 0.5))
    add = parts.append
    add(box("pedestal_cap", (-8.0, 60.0, -6.6), (8.0, 61.0, 6.6), m["dark"], 0.2))
    for k in (-1, 1):
        add(box(f"pedestal_foot{k}", (-26.0, DECK - 0.1, k * 5.4), (26.0, DECK + 1.0, k * 7.2), m["dark"], 0.2))
    for side in (-1, 1):
        x = side * POLE_X
        add(tube(f"pole{side}", [(x, 36.0, 0.0), (x, 120.0, 0.0)], 2.0, m["dark"], sides=14))
        add(tube(f"pole_top{side}", [(x, 119.5, 0.0), (x, POLE_TOP, 0.0)], 1.4, m["dark"], sides=12))
        add(cylinder(f"pole_collar{side}", (x, 120.0, 0.0), 2.4, 2.0, m["steel"], axis="y", segments=14, bevel=0.2))
        add(cylinder(f"pole_cap{side}", (x, POLE_TOP + 0.4, 0.0), 1.8, 0.8, m["steel"], axis="y", segments=12, bevel=0.2))
        # The shrouds: from under the yard to the bulwark's cap fore and aft of the ramps' openings.
        for k in (-1, 1):
            z = k * 140.0
            foot = (side * (SIDE - 1.0), sheer(z) + RIM - 0.6, z)
            add(tube(f"shroud{side}{k}", [(x, YARD_Y - 3.0, 0.0), foot], 0.22, m["steel"], sides=6))
            add(cylinder(f"turnbuckle{side}{k}", tuple(f + (t - f) * 0.04 for f, t in zip(foot, (x, YARD_Y - 3.0, 0.0))), 0.6, 3.0, m["dark"],
                         axis="y", segments=8, bevel=0.1))
    add(tube("crosstree", [(-POLE_X, 118.0, 0.0), (POLE_X, 118.0, 0.0)], 0.9, m["dark"]))
    add(tube("yard", [(-40.0, YARD_Y, 0.0), (40.0, YARD_Y, 0.0)], 1.1, m["dark"]))
    for side in (-1, 1):
        add(tube(f"yard_lift{side}", [(side * POLE_X, POLE_TOP - 1.0, 0.0), (side * 38.0, YARD_Y + 0.6, 0.0)], 0.18, m["steel"], sides=6))
        add(tube(f"brace{side}", [(side * POLE_X, 64.0, 0.0), (side * 3.0, 116.0, 0.0)], 0.6, m["dark"]))
    for i in range(14):
        y = 66.0 + 7.0 * i
        add(tube(f"rung{i}", [(-POLE_X - 1.6, y, -1.2), (-POLE_X - 3.6, y, -1.2), (-POLE_X - 3.6, y, 1.2), (-POLE_X - 1.6, y, 1.2)], 0.22,
                 m["steel"], sides=6))
    add(tube("masthead_post", [(0.0, YARD_Y + 1.0, -0.8), (0.0, MASTHEAD[1] - 0.95, -0.8), (0.0, MASTHEAD[1] - 0.95, MASTHEAD[2])], 0.3, m["dark"]))
    white_light(add, "masthead", MASTHEAD, 1, m)
    for i, (at, way) in enumerate(FLOODS):
        add(tube(f"flood_hanger{i}", [(0.0, YARD_Y - 1.0, at[2] * 0.4), (at[0], at[1] + 0.8, at[2] * 0.6)], 0.25, m["dark"]))
        lamp(add, f"flood{i}", at, way, m, 1.2)
    return parts


def build_house(m):
    """The bridge house on the aft deck: its lower storey with a door and portholes, the bridge over it (bare window frames all round) with
    its floor, a console under the fore windows, five chairs in a row (the captain's at the wheel in the middle), the sidelights on brackets
    off its sides; on the roof a rail, the searchlight and the after mast with its light; the stacks behind it, and a ladder up its side."""
    x0, x1, z0, z1 = HOUSE
    parts = []
    lower = banded(parts.append, band(BRIDGE, PLATING, 70.0))
    lower(box("house_lower", (x0, AFT_FLOOR - 0.3, z0), (x1, BRIDGE - 0.2, z1), m["barge"], 0.3))
    add = parts.append
    add(box("house_floor", (x0 + 0.5, BRIDGE - 0.25, z0 + 0.5), (x1 - 0.5, BRIDGE, z1 - 0.5), m["post"], 0.05))
    add(box("house_door", (-5.0, AFT_FLOOR, z1 - 0.1), (5.0, AFT_FLOOR + 21.0, z1 + 0.3), m["galv"], 0.1))
    for i, y in enumerate((AFT_FLOOR + 2.0, AFT_FLOOR + 10.5, AFT_FLOOR + 19.0)):
        add(box(f"door_bar{i}", (-5.2, y, z1 + 0.3), (5.2, y + 0.8, z1 + 0.6), m["steel"], 0.05))
    for side in (-1, 1):
        for i, z in enumerate((-335.0, -315.0, -295.0)):
            add(cylinder(f"porthole{side}{i}", (side * (x1 + 0.15), AFT_FLOOR + 15.0, z), 2.0, 0.6, m["dark"], axis="x", segments=14, bevel=0.15))
            add(torus(f"porthole_ring{side}{i}", (side * (x1 + 0.45), AFT_FLOOR + 15.0, z), 2.1, 0.3, m["steel"], axis="x", segments=14))
    upper = banded(parts.append, band(HOUSE_TOP, PLATING, 70.0))
    sill, head = BRIDGE + 10.0, BRIDGE + 23.0
    window_wall(upper, "front", "x", z1 - 0.4, x0, x1, BRIDGE, sill, head, HOUSE_TOP, 6, m["barge"], 0.8)
    window_wall(upper, "back", "x", z0 + 0.4, x0, x1, BRIDGE, sill, head, HOUSE_TOP, 6, m["barge"], 0.8, door=(-5.0, 5.0))
    for side, x in ((0, x0 + 0.4), (1, x1 - 0.4)):
        window_wall(upper, f"side{side}", "z", x, z0, z1, BRIDGE, sill, head, HOUSE_TOP, 4, m["barge"], 0.8, trim=0.8)
    add(box("roof", (x0 - 1.5, HOUSE_TOP, z0 - 1.5), (x1 + 1.5, HOUSE_TOP + 1.0, z1 + 1.5), m["dark"], 0.2))
    roof = HOUSE_TOP + 1.0
    edge = [(x0 - 0.5, roof, z0 - 0.5), (x0 - 0.5, roof, z1 + 0.5), (x1 + 0.5, roof, z1 + 0.5), (x1 + 0.5, roof, z0 - 0.5), (x0 - 0.5, roof, z0 - 0.5)]
    rails(add, "roof_rail", edge, m, height=8.0, every=12.0, last=False)
    # Inside: the console under the fore windows, the instruments on it, the chairs.
    add(box("console", (-42.0, BRIDGE, z1 - 5.0), (42.0, BRIDGE + 8.5, z1 - 0.8), m["dark"], 0.3))
    add(box("console_top", (-42.4, BRIDGE + 8.5, z1 - 5.4), (42.4, BRIDGE + 9.1, z1 - 0.8), m["dark"], 0.1))
    steering_wheel(add, (0.0, BRIDGE, SEAT_Z), 2.6, 0.25, m["post"], m["dark"], z1 - 5.0, column_radius=0.35, spokes=6, spoke_mat=m["post"])
    add(cylinder("telegraph", (-16.0, BRIDGE + 11.5, z1 - 3.0), 1.4, 1.0, m["steel"], axis="x", segments=14, bevel=0.1))
    add(tube("telegraph_post", [(-16.0, BRIDGE + 9.0, z1 - 3.0), (-16.0, BRIDGE + 10.2, z1 - 3.0)], 0.5, m["dark"]))
    add(box("chart", (11.0, BRIDGE + 9.1, z1 - 5.2), (21.0, BRIDGE + 9.25, z1 - 1.0), m["canvas"], 0.0))
    add(cylinder("compass", (6.0, BRIDGE + 10.0, z1 - 3.0), 1.0, 1.6, m["steel"], axis="y", segments=12, bevel=0.2))
    add(cylinder("signal_lamp", (32.0, BRIDGE + 10.8, z1 - 3.0), 1.3, 2.4, m["dark"], axis="z", segments=12, bevel=0.2))
    add(cylinder("voice_pipe", (-6.0, BRIDGE + 10.5, z1 - 3.0), 0.6, 2.8, m["steel"], axis="y", segments=10, bevel=0.1))
    for i, x in enumerate(SEATS_X):
        chair(add, f"chair{i}", x, SEAT_Z + 1.5, BRIDGE, m)
    for side in (-1, 1):
        sx, sy, sz = SIDELIGHT
        a, b = sorted((side * x1, side * (sx + 1.4)))
        add(box(f"sidelight_shelf{side}", (a, sy - 2.6, sz - 2.0), (b, sy - 2.0, sz + 2.0), m["dark"], 0.05))
        sidelight(add, f"sidelight{side}", (side * sx, sy, sz), side, m, sy - 2.0)
        add(torus(f"lifering{side}", (side * (x1 + 0.6), AFT_FLOOR + 13.0, z0 + 18.0), 2.4, 0.6, m["red"], axis="x", segments=16))
    # The ladder up the starboard side to the roof.
    for k in (-1, 1):
        add(tube(f"ladder{k}", [(x0 - 1.2, AFT_FLOOR, -330.0 + k * 2.0), (x0 - 1.2, roof + 4.0, -330.0 + k * 2.0)], 0.25, m["steel"], sides=6))
    for i in range(18):
        add(tube(f"ladder_rung{i}", [(x0 - 1.2, AFT_FLOOR + 3.0 + 3.0 * i, -332.0), (x0 - 1.2, AFT_FLOOR + 3.0 + 3.0 * i, -328.0)], 0.15, m["steel"],
                 sides=6))
    # The searchlight at the roof's fore edge.
    sx, sy, sz = SEARCHLIGHT
    add(tube("search_stand", [(sx, roof, sz - 1.8), (sx, sy - 1.6, sz - 1.8)], 0.6, m["dark"]))
    add(tube("search_yoke", [(-2.6, sy + 0.2, sz - 1.5), (-2.6, sy - 1.8, sz - 1.8), (2.6, sy - 1.8, sz - 1.8), (2.6, sy + 0.2, sz - 1.5)], 0.3,
             m["steel"]))
    headlamp(add, "search", SEARCHLIGHT, m, radius=1.9)
    # The after mast behind the searchlight, its light higher than the masthead light amidships, a short yard and stays to the roof.
    mx, my, mz = AFTER_MASTHEAD
    pole = mz - 2.5
    add(tube("after_mast", [(0.0, roof - 0.5, pole), (0.0, my + 6.0, pole)], 0.9, m["dark"], sides=12))
    add(tube("after_yard", [(-12.0, my - 14.0, pole + 0.9), (12.0, my - 14.0, pole + 0.9)], 0.45, m["dark"]))
    add(tube("after_bracket", [(0.0, my - 1.4, pole + 0.6), (0.0, my - 1.4, mz)], 0.3, m["dark"]))
    white_light(add, "after_masthead", AFTER_MASTHEAD, 1, m)
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        add(tube(f"after_stay{dx}{dz}", [(0.0, my - 3.0, pole), (dx * (x1 - 3.0), roof + 0.3, pole + dz * 22.0)], 0.15, m["steel"], sides=6))
    # The stacks behind the house, banded and stayed to its back.
    for side in (-1, 1):
        x = side * STACK_X
        add(tube(f"stack{side}", [(x, AFT_FLOOR - 0.5, STACK_Z), (x, STACK_TOP, STACK_Z)], 3.2, m["dark"], sides=16))
        add(cylinder(f"stack_lip{side}", (x, STACK_TOP - 0.9, STACK_Z), 3.7, 1.2, m["rust"], axis="y", segments=16, bevel=0.2))
        for k, y in enumerate((60.0, 92.0)):
            add(cylinder(f"stack_band{side}{k}", (x, y, STACK_Z), 3.5, 1.4, m["red"], axis="y", segments=16, bevel=0.15))
            add(tube(f"stack_stay{side}{k}", [(x, y, STACK_Z + 3.0), (x, y, z0 + 0.2)], 0.4, m["steel"], sides=6))
    return parts


def chair(add, name, x, z, floor, m):
    """A bridge chair on a pedestal, its cushion's middle at (x, z) and its top 4.5 over the floor, a back behind it."""
    top = floor + 4.5
    add(cylinder(f"{name}_post", (x, floor + 2.2, z), 0.5, 4.0, m["dark"], axis="y", segments=10, bevel=0.05))
    add(cylinder(f"{name}_foot", (x, floor + 0.15, z), 1.6, 0.3, m["dark"], axis="y", segments=12, bevel=0.05))
    add(box(f"{name}_seat", (x - 2.3, top - 0.8, z - 2.2), (x + 2.3, top, z + 2.2), m["leather"], 0.25))
    add(hull(f"{name}_back", [(xx, y, zz) for xx in (x - 2.3, x + 2.3) for (y, zz) in ((top - 0.2, z - 2.0), (top + 5.2, z - 3.0),
                                                                                    (top - 0.2, z - 2.8), (top + 5.2, z - 3.8))], m["leather"], 0.2))


def build_ramp(m, length, width, kerbs):
    """A ramp section, its origin on its hinge-side end's middle at its walking face, lying flat along -z: a plate PLATE_T thick, chequer
    plate on top, cleats across it, side kerbs (kerbs) and a bevelled toe at its free end."""
    half = width / 2
    parts = [box("plate", (-half, -PLATE_T, -length + 1.5), (half, -0.15, 0.0), m["barge"], 0.2)]
    add = parts.append
    add(hull("toe", [(x, y, z) for x in (-half, half) for (y, z) in ((-0.15, -length + 1.5), (-PLATE_T, -length + 1.5), (-0.6, -length))],
             m["steel"], 0.1))
    add(box("tread", (-half + 2.0, -0.2, -length + 2.0), (half - 2.0, 0.0, -0.5), m["chequer"], 0.05))
    for i in range(int((length - 6) // 6) + 1):
        z = -3.0 - 6.0 * i
        add(box(f"cleat{i}", (-half + 2.2, -0.05, z - 0.4), (half - 2.2, 0.3, z + 0.4), m["steel"], 0.08))
    if kerbs:
        for side in (-1, 1):
            add(box(f"kerb{side}", (side * half - 1.0, -PLATE_T + 0.1, -length + 0.5), (side * half + 0.6, 0.75, -0.2), m["steel"], 0.2))
    return parts


def build_gate(m):
    """The gate, its origin on the middle of its foot: a riveted sheet RAMP_W across and GATE_H high, framed, under a rounded cap rail as the
    bulwark's."""
    half = RAMP_W / 2
    t = GATE_T / 2
    parts = []
    add = banded(parts.append, band(GATE_H - 1.8, CORRUGATED, bottom_y=0.0))
    add(box("gate_sheet", (-half + 0.6, 0.5, -t + 0.2), (half - 0.6, GATE_H - 1.8, t - 0.2), m["barge"], 0.1))
    add = parts.append
    add(box("gate_foot", (-half, 0.0, -t), (half, 1.0, t), m["steel"], 0.15))
    add(tube("gate_cap", [(-half, GATE_H - 1.0, 0.0), (half, GATE_H - 1.0, 0.0)], 1.0, m["dark"], sides=12))
    for i in range(11):
        x = -half + 1.0 + i * (RAMP_W - 2.0) / 10
        add(box(f"gate_rib{i}", (x - 0.5, 0.9, -t), (x + 0.5, GATE_H - 2.6, t), m["steel"], 0.12))
    return parts


def grime(p):
    """The dirt on the barge (a vertex colour factor, 1 clean): darker at and under the water line, a little toward the keel."""
    return 0.62 + 0.38 * max(0.0, min(1.0, (p[1] - WATER + 1) / 8))


def game_matrix(rotation, at):
    """A Blender world matrix for a game-space rotation (3x3, rows) and position."""
    c = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    r = c @ Matrix(rotation) @ c.inverted()
    m = r.to_4x4()
    m.translation = B(at)
    return m


def yaw(side):
    """The turn from a back ramp's frame to a side ramp's (port, +1: its -z to +x)."""
    return Matrix(((0, 0, -1), (0, 1, 0), (1, 0, 0))) if side > 0 else Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0)))


def tilt(a):
    """A turn about the hinge's line (x) tilting a back ramp's plate down by a (radians)."""
    return Matrix(((1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))))


def pose_ramp(side, t, fitted, outer, inner, gate):
    """Places a ramp's copies as the game draws them at deploy fraction t (0 up .. 1 down, fitted the angle it tilts to): the gate sinks
    over the first 0.15, the plate slides out to 0.6, then tilts."""
    hinge = Vector((side * HINGE_X, HINGE_Y, 0.0))
    sunk = min(1.0, t / 0.15)
    e = RAMP_L * min(1.0, max(0.0, (t - 0.15) / 0.45))
    a = fitted * min(1.0, max(0.0, (t - 0.6) / 0.4))
    inner_l = RAMP_L - OUTER_L + OVERLAP
    o = (e - OUTER_L, e)
    i = (e - inner_l, e) if e <= inner_l else (0.0, inner_l)
    turn = yaw(side) @ tilt(a)
    outer.matrix_world = game_matrix(turn, hinge + turn @ Vector((0.0, 0.0, -o[0])))
    inner.matrix_world = game_matrix(turn, hinge + turn @ Vector((0.0, -DROP, -i[0])))
    gate.matrix_world = game_matrix(yaw(side), hinge + yaw(side) @ Vector((0.0, -GATE_SINK * sunk, -1.0)))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepCetus"
    m = materials()
    m["barge"] = tiled_material("Barge", "Barge01_DIF.dds", TILE, "Barge01_NML.dds", rough=0.75, metal=0.3, tint=(1.0, 0.96, 0.92))
    m["panel"] = tiled_material("Panel", "CraftPanel_DIF.dds", 80, "CraftPanel_NML.dds", rough=0.8, metal=0.2, tint=(0.58, 0.36, 0.25))
    # Rusted iron for the fittings in place of boatkit's clean steel (its helpers' rails, lights, fenders and screws take these too).
    m["dark"] = tiled_material("Iron", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.26, 0.19, 0.16))
    m["steel"] = tiled_material("Ironwork", "Corrosion_C_12.dds", 8, "Corrosion_C_12_n.dds", rough=0.7, metal=0.5, tint=(0.4, 0.3, 0.26))
    m["chequer"] = tiled_material("Chequer", "Diamondplate2.dds", 6, rough=0.6, metal=0.5, tint=(0.5, 0.4, 0.34))
    print(f"displacement at the draft (water y {WATER}): {HULL.displacement(WATER):.1f} m3; "
          f"waterline {HULL.zs[0]}..{HULL.zs[-1]}")
    builds = (("hull", build_hull, grime), ("deck", build_deck, None), ("house", build_house, None), ("mast", build_mast, None),
              ("ramp_outer", lambda m: build_ramp(m, OUTER_L, RAMP_W, True), None),
              ("ramp_inner", lambda m: build_ramp(m, RAMP_L - OUTER_L + OVERLAP, RAMP_W - 4.0, False), None), ("gate", build_gate, None))
    used, objects = [], {}
    rudders = {}
    for name, build, dirt in builds:
        parts = build(m)
        if name == "hull":
            for side in (1, -1):
                rudders[side] = join(f"rudder{side}", taken(parts, f"rudder{side}", f"rudder_stock{side}"))
            bake_vertex_ao(rudders[1])
            used += export_part(rudders[1], prefix, os.path.join(OUT_DIR, "madbeep_cetus_rudder.mesh"), (SCREW_X, RUDDER_Y, RUDDER_Z), grime)
        ob = objects[name] = join(name, parts)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cetus_{name}.mesh"), dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cetus.material"), prefix, used, OUT_DIR)
    for i, side in enumerate((1, -1)):
        hawse, turn, origin, _ = anchor(side)
        anchorkit.report("Cetus", i, "heavy", ANCHOR_SCALE, hawse, turn, origin)
    body = [objects[n] for n in ("hull", "deck", "house", "mast")]
    ramps = {}
    for side in (-1, 1):
        ramps[side] = tuple(objects[n].copy() for n in ("ramp_outer", "ramp_inner", "gate"))
        for ob in ramps[side]:
            bpy.context.collection.objects.link(ob)
        pose_ramp(side, 0.0, 0.0, *ramps[side])
    for n in ("ramp_outer", "ramp_inner", "gate"):
        objects[n].hide_render = True

    if PICTURE:
        gates = [ramps[s][2] for s in (-1, 1)]
        for s in (-1, 1):
            for ob in ramps[s][:2]:
                bpy.data.objects.remove(ob)
        picture(body + gates, PICTURE)
        return

    if PREVIEW:
        show_tints(m)
        show_tiling(list(objects.values()) + list(rudders.values()))
        cam = render_setup(WATER, size=30000)
        cam.data.clip_end = 20000
        for side in (1, -1):
            _, turn, origin, _ = anchor(side)
            anchorkit.show_stowed("heavy", anchorkit.materials(), turn, origin, ANCHOR_SCALE)
        render(cam, PREVIEW, [("-anchor", (160, 40, 560)), ("-anchor-deck", (0, 110, 380))], target=(40, 35, 445))
        afloat = math.radians(11.5)
        moving = []
        for side in (1, -1):
            screw = fitted_screw("large-stock", (side * SCREW_X, SCREW_Y, SCREW_Z), SCREW_RADIUS)
            moving += [(rudders[side], rudders[side].matrix_world.copy(), (side * SCREW_X, RUDDER_Y, RUDDER_Z), None),
                       (screw, screw.matrix_world.copy(), None, (side * SCREW_X, SCREW_Y, SCREW_Z))]
        render_helm(cam, PREVIEW, moving, (160, -110, -560), (0, -12, -438))
        render(cam, PREVIEW, [("", (520, 330, 680)), ("-rear", (-560, 360, -640)), ("-side", (-900, 90, 30)),
                              ("-top", (1, 1400, 0)), ("-deck", (160, 120, -150)), ("-bow", (60, 150, 620))], target=(0, 30, 0))
        render(cam, PREVIEW, [("-bridge", (-120, 140, -200)), ("-inside", (0, 84, -330))], target=(0, 75, -300))
        for label, port, starboard in (("-a", 1.0, 0.35), ("-b", 0.1, 0.8), ("-c", 0.5, 1.0)):
            pose_ramp(1, port, afloat, *ramps[1])
            pose_ramp(-1, starboard, afloat, *ramps[-1])
            render(cam, PREVIEW, [(label, (420, 160, 300)), (label + "-s", (-420, 160, -300))], target=(0, 20, 0))


main()
