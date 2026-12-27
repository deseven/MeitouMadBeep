"""Builds the Dugong in Blender (headless) and writes the game meshes: a 14 by 40 m riveted steel barge, the Cetus' smaller sister after the
game's barge wrecks (BargeBoat01): a box hull with a flat bottom, round bilges and rounded ends, a raised rim all round, a flat well deck of
steel panels with its hatches' frames, a raised aft deck reached by two slopes along the sides carrying a plain two-storey wheelhouse, a
short mast amidships on a wedge-shaped foot, and at the square bow a ramp stowed under the deck behind a gate (their own meshes).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_dugong.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with the game's barge textures tiled (Barge01's bands and riveted plating over the hull and the rim, CraftPanel over the decks), ambient
occlusion and grime in the vertex colours. Writes madbeep_dugong_body.mesh, madbeep_dugong_ramp.mesh, madbeep_dugong_gate.mesh, the rudder's
madbeep_dugong_rudder.mesh (its origin on its stock, RUDDER) and madbeep_dugong.material, and prints the hull's displacement at its draft
(the chassis' mass comes from it). The screw is the fitted item's mesh (build_propellers.py), drawn turning on the shaft's end (SCREW);
--preview also renders the rudder hard over each way and the screw (-helm-*).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 140 by
32 by 400, floating 16 deep, so the water is at y 0 and the well deck at y 16 (DECK). In plan the hull is a rectangle HALF_X either side
with its corners rounded (BOW_R, STERN_R); its section is SECTION, squeezed up where the bottom rakes up at the ends (bottom). The rim
stands round the edge, its top RIM over the floor inside. The aft deck (AFT, z behind AFT_Z) is reached by a slope either side from SLOPE_Z,
between SLOPE_X and the rim. The wheelhouse's box is x +-HOUSE_X, z HOUSE_Z, its lower storey from the aft deck, the bridge's floor at
BRIDGE. The ramp is hinged at (0, RAMP_Y, 200), RAMP_W wide and RAMP_L long, lying along -z from its hinge in its own mesh (the game turns
it round to the bow); the gate stands on the hinge line, GATE_H high.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, picture, placed,
                      project, reset, steering_wheel, tiled_material, torus, tube, write_tiled_materials)
import anchorkit  # noqa: E402
from boatkit import (Lofted, export_part, fender, fitted_screw, headlamp, house, materials, own_uvs, rails, render, render_helm, render_setup, show_tiling,
                     show_tints, sidelight, taken, tunnel_port, views, white_light)

HALF_X, HALF_Z, BOTTOM, WATER, DECK = 69.0, 200.0, -16.0, 0.0, 16.0
BOW_R, STERN_R = 12.0, 20.0
# The half section at full beam from the keel's middle out and up to under the deck: flat bottom, round bilge, upright side.
SECTION = ((0.0, -16.0), (45.0, -16.0), (61.0, -8.0), (68.0, -5.0), (69.0, -1.0), (69.0, 15.0))
# The bottom rakes up from BOW_RAKE to y 4 at the bow (a landing craft's), from STERN_RAKE to y -2 at the stern.
BOW_RAKE, STERN_RAKE = 160.0, -170.0
RIM, RIM_IN, RIM_OUT = 10.0, 3.0, 1.0
AFT, AFT_Z, SLOPE_Z, SLOPE_X = 26.0, -130.0, -70.0, 36.0
HOUSE_X, HOUSE_Z, BRIDGE, HOUSE_TOP = 30.0, (-194.0, -150.0), 46.0, 66.0
RAMP_W, RAMP_L, RAMP_Y = 90.0, 140.0, 15.2
GATE_H, GATE_T = 11.8, 2.0
# The bow's opening in the rim, either side of the ramp.
GAP_X = RAMP_W / 2 + 1.5
# The mast's foot (its body box: x +-12, y 16..44, z +-5), its poles at +-POLE_X up to POLE_TOP, the yard across them at YARD.
FOOT_X, FOOT_TOP, FOOT_Z, POLE_X, POLE_TOP, YARD = 12.0, 44.0, 5.0, 7.0, 120.0, 114.0
# What MadBeepMod places, at the same points: the seats (Captain, Navigator, Lookout), the turret mounts (x, floor, z), the lamps' lenses,
# the stacks' ends and the navigation lights' lenses (red to port, +x).
SEATS = ((0.0, BRIDGE, -160.0), (-14.0, BRIDGE, -166.0), (14.0, BRIDGE, -166.0))
MOUNTS = tuple((s * x, y, z) for s in (-1, 1) for x, y, z in ((58.0, DECK, 175.0), (60.0, DECK, 100.0), (60.0, DECK, 20.0), (60.0, DECK, -60.0),
                                                                 (50.0, AFT, -185.0)))
FLOODS = ((0.0, 112.0, 3.0), (0.0, 112.0, -3.0))
RAMP_LAMP = (52.0, 31.0, 199.0)
EXHAUST_END = (26.0, 84.0, -195.2)
SIDELIGHT, MASTHEAD, STERN_LIGHT = (32.0, 54.0, -152.0), (0.0, 118.0, 0.0), (0.0, 38.5, -199.4)
# The screw's hub and its blades' length (the stock large one's: MadBeepMod's screw slot), and the rudder's stock a quarter of its chord behind
# its leading edge (MadBeepMod's rudder part turns about it).
SCREW, SCREW_RADIUS, RUDDER = (0.0, -11.5, -191.0), 5.0, (0.0, -10.0, -196.9)
# The anchors (anchorkit's heavy one at ANCHOR_SCALE), one in each side of the bow at ANCHOR_Z: hauled up a hawse pipe that runs up and
# inboard at the flukes' tilt from upright, so that the flukes lie upright against the side, their pin ANCHOR_PIN_Y high, the shackle
# coming up out of the deck pipe; the chain from there over the deck to a navel pipe (NAVEL, +-x) down to its locker. anchor(side): the
# hawse (where the chain leaves the hull), the turn, the stowed shackle's place and the deck pipe's.
ANCHOR_Z, ANCHOR_PIN_Y, ANCHOR_SCALE = 184.0, 5.0, 1.0
# The side thrusters' tunnels (the thruster slot's place, drawn whether a set is fitted or not): where the framework has them by default,
# 0.4 of the length from the middle and half the draft under the water, PORT_R the tunnel's radius (a large set's: as wide as the draft
# allows). Their mouths lie in the bilge, opened out along it as a tunnel through a round bilge is.
THRUSTER_Y, THRUSTER_Z, PORT_R = -8.0, 160.0, 5.6
NAVEL = (60.0, DECK, 193.0)


def beam(z):
    """The hull's half width in plan at z: HALF_X, its corners rounded."""
    d = max(0.0, z - (HALF_Z - BOW_R), (-HALF_Z + STERN_R) - z)
    r = BOW_R if z > 0 else STERN_R
    return HALF_X - r + math.sqrt(max(0.0, r * r - min(d, r) ** 2))


def bottom(z):
    """The keel's height at z: flat, raked up at both ends."""
    if z > BOW_RAKE:
        return BOTTOM + 20.0 * ((z - BOW_RAKE) / (HALF_Z - BOW_RAKE)) ** 1.2
    if z < STERN_RAKE:
        return BOTTOM + 14.0 * ((STERN_RAKE - z) / (STERN_RAKE + HALF_Z)) ** 1.3
    return BOTTOM


def section(z):
    """The half section at z (x, y) from the keel out: SECTION narrowed to the plan and squeezed up over the raked bottom."""
    w, lo, top = beam(z) / HALF_X, bottom(z), SECTION[-1][1]
    return [(x * w, lo + (y - BOTTOM) * (top - lo) / (top - BOTTOM)) for x, y in SECTION]


def stations():
    ends = [-HALF_Z + i * 0.5 for i in range(int(STERN_R * 2) + 1)] + [HALF_Z - BOW_R + i * 0.5 for i in range(int(BOW_R * 2) + 1)]
    rakes = [STERN_RAKE + (-HALF_Z + STERN_R - STERN_RAKE) * i / 6 for i in range(7)] + [BOW_RAKE + (HALF_Z - BOW_R - BOW_RAKE) * i / 8 for i in range(9)]
    middle = [STERN_RAKE + i * 10.0 for i in range(int((BOW_RAKE - STERN_RAKE) / 10) + 1)]
    return sorted({round(z, 3) for z in ends + rakes + middle})


def outline(inset):
    """The deck's edge in plan inset units in (along its normal), round from the bow's middle by port, the stern and starboard back: (x, z, nx, nz)."""
    pts = []
    def arc(cx, cz, r, a0, a1, n):
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            pts.append((cx + (r - inset) * math.cos(a), cz + (r - inset) * math.sin(a), math.cos(a), math.sin(a)))
    def side(x, za, zb):
        n = round(abs(zb - za) / 10)
        for i in range(1, n):
            pts.append((x - math.copysign(inset, x), za + (zb - za) * i / n, math.copysign(1.0, x), 0.0))
    arc(HALF_X - BOW_R, HALF_Z - BOW_R, BOW_R, math.pi / 2, 0, 12)
    side(HALF_X, HALF_Z - BOW_R, -HALF_Z + STERN_R)
    arc(HALF_X - STERN_R, -HALF_Z + STERN_R, STERN_R, 0, -math.pi / 2, 16)
    arc(-HALF_X + STERN_R, -HALF_Z + STERN_R, STERN_R, -math.pi / 2, -math.pi, 16)
    side(-HALF_X, -HALF_Z + STERN_R, HALF_Z - BOW_R)
    arc(-HALF_X + BOW_R, HALF_Z - BOW_R, BOW_R, math.pi, math.pi / 2, 12)
    return pts


HULL = Lofted(stations(), section)


def anchor(side):
    """The anchor stowed in the bow's side (1 port, -1 starboard): its hawse, its turn, its shackle's place, its deck pipe's top."""
    from mathutils import Vector
    s, c = math.sin(anchorkit.FLUKE_TILT), math.cos(anchorkit.FLUKE_TILT)
    up = Vector((-side * s, c, 0.0))
    turn = anchorkit.frame((0.0, 0.0, -side), up)
    pin = Vector((side * HALF_X, ANCHOR_PIN_Y, ANCHOR_Z))
    origin = pin - turn @ Vector((0.0, anchorkit.HEAVY_PIN * ANCHOR_SCALE, 0.0))
    # Clear of the side under the rim and of the rim's face over it.
    origin = anchorkit.clear("heavy", turn, origin, ANCHOR_SCALE, lambda p: side * p.x - (HALF_X if p.y < 12.4 else HALF_X + RIM_OUT),
                             (side, 0.0, 0.0))
    hawse = origin + up * ((side * origin.x - HALF_X) / s)
    deck = origin + up * ((DECK - origin.y) / c)
    return hawse, turn, origin, deck


def rim_top(z):
    """The rim's top at z: RIM over the well deck, rising along the slopes to RIM over the aft deck."""
    k = max(0.0, min(1.0, (SLOPE_Z - z) / (SLOPE_Z - AFT_Z)))
    return DECK + RIM + (AFT - DECK) * k


def shifted(ob, du, dv):
    """Marks every face of ob with an offset into its textures (blendkit.export_tiled's uv_shift): the barge's bands set at their heights."""
    shift = ob.data.attributes.new("uv_shift", "FLOAT2", "FACE")
    for i in range(len(ob.data.polygons)):
        shift.data[i].vector = (du, dv)
    return ob


# The barge's texture (Barge01) one tile every BAND units up the side, shifted so that its riveted plating covers the hull under the rim and
# its bands the rim, the rail's bright line just over the deck.
BAND, BAND_SHIFT = 80.0, 0.795
# The rows of that plating (parts of the image from its top); and the columns and rows of a pale block in the image that is no rust.
PLATING, PALE = (0.625, 1.0), ((0.0, 0.1), (0.29, 0.455))


def hull_uvs(p, n):
    """own_uvs' rule for the hull's skin: the plating at its height on the sides, to and fro over the bottom."""
    if abs(n[1]) > max(abs(n[0]), abs(n[2])):
        rows = PLATING[1] - PLATING[0]
        return p[0] / BAND, PLATING[0] + abs(p[2] / BAND % (2 * rows) - rows)
    u, v = project(p, n, BAND)
    return u, v + BAND_SHIFT


def without_pale(ob):
    """Keeps the barge texture's pale block off a part where it stands (its modifiers applied): a face that would show it is cut along the block's
    columns, and the piece between them shows the strip beside the block, mirrored."""
    tiles = [slot.material["tile"] if slot.material["ogre_diffuse"] == "Barge01_DIF.dds" else 0 for slot in ob.material_slots]
    if not any(tiles):
        return ob
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    shift = ob.data.attributes.get("uv_shift")
    shifts = [tuple(face.vector) for face in shift.data] if shift else [(0.0, 0.0)] * len(ob.data.polygons)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    layers = bm.loops.layers.float_vector
    own = layers.get("uv_own") or layers.new("uv_own")
    todo = [face for face in bm.faces if tiles[face.material_index]]
    for face in todo:
        n, (du, dv) = face.normal, shifts[face.index]
        for loop in face.loops:
            co = loop.vert.co
            u, v = loop[own].xy if loop[own].z else project((-co.x, co.z, co.y), (-n.x, n.z, n.y), tiles[face.material_index])
            loop[own] = (u + du, v + dv, 1.0)
    (left, right), (first, last) = PALE
    near, found = 1e-3, False
    while todo:
        face = todo.pop()
        us, vs, _ = zip(*(loop[own] for loop in face.loops))
        blocks = [k for k in range(math.floor(min(us)), math.ceil(max(us))) if min(us) < k + right - near and max(us) > k + left + near]
        if not blocks or not any(min(vs) < k + last and max(vs) > k + first for k in range(math.floor(min(vs)), math.ceil(max(vs)))):
            continue
        found = True
        edge = next((c for k in blocks for c in (k + left, k + right) if min(us) + near < c < max(us) - near), None)
        if edge is None:
            for loop in face.loops:
                u, v, _ = loop[own]
                loop[own] = (2 * (blocks[0] + right) - u, v, 1.0)
            continue
        # u runs along one axis of a projected face: the cut goes across it, where u is at the edge.
        a, b = (pick(face.loops, key=lambda loop: loop[own].x) for pick in (min, max))
        axis = 1 if abs(face.normal.x) >= max(abs(face.normal.y), abs(face.normal.z)) else 0
        at = a.vert.co[axis] + (b.vert.co[axis] - a.vert.co[axis]) * (edge - a[own].x) / (b[own].x - a[own].x)
        across = Vector((1.0 - axis, float(axis), 0.0))
        cut = bmesh.ops.bisect_plane(bm, geom=[face, *face.edges, *face.verts], dist=1e-4, plane_co=across * at, plane_no=across)
        todo += [piece for piece in cut["geom"] if isinstance(piece, bmesh.types.BMFace)]
    if found:
        bm.to_mesh(ob.data)
        if shift:
            ob.data.attributes.remove(ob.data.attributes["uv_shift"])
    bm.free()
    return ob


def build_hull(m):
    """The hull's skin lofted from section along the stations, closed at the ends (the decks cover its top)."""
    return own_uvs(HULL.shell("hull", m["barge"]), hull_uvs)


def swept(path, profile, mats):
    """A profile [(out, y)] swept along path [(x, z, nx, nz, top)] (out along the normal, y a function of the path point's top: a rim
    whose height changes along its run, which boatkit.sweep's fixed profile can't give), capped at both ends; each piece of the profile
    (from its point to the next) in the object's material of that index in mats."""
    bm = bmesh.new()
    rings = []
    for x, z, nx, nz, top in path:
        rings.append([bm.verts.new(B((x + nx * o, f(top), z + nz * o))) for o, f in profile])
    n = len(profile)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])).material_index = mats[k]
    bm.faces.new(rings[0]).material_index = 0
    bm.faces.new(rings[-1][::-1]).material_index = 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_rim(m):
    """The raised rim round the deck: a thick plated wall with a rounded rail on top, standing out a little from the hull as a rubbing band,
    open at the bow across the ramp's width; its top rises with the aft deck."""
    pts = outline(0.0)
    # From the opening's port side round by the stern to its starboard side.
    path = [(GAP_X, HALF_Z, 0.0, 1.0)] + [p for p in pts if not (p[1] > HALF_Z - 0.01 and abs(p[0]) < GAP_X)] + [(-GAP_X, HALF_Z, 0.0, 1.0)]
    path = [(x, z, nx, nz, rim_top(z)) for x, z, nx, nz in path]
    profile = [(0.0, lambda t: 12.4), (RIM_OUT, lambda t: 13.0), (RIM_OUT, lambda t: t - 1.2), (RIM_OUT - 0.3, lambda t: t - 0.4),
               (0.0, lambda t: t), (-RIM_IN + 0.8, lambda t: t), (-RIM_IN + 0.1, lambda t: t - 0.5), (-RIM_IN, lambda t: t - 1.2),
               (-RIM_IN, lambda t: DECK - 0.1)]
    # 0: plating; 1: the rail on its top.
    mats = [0, 0, 1, 1, 1, 1, 1, 0, 0]
    ob = mesh_object("rim", swept(path, profile, mats), m["barge"])
    ob.data.materials.append(m["rail"])
    return shifted(ob, 0.0, BAND_SHIFT)


def slab(name, z0, z1, inset, y0, y1, mat):
    """A slab of the deck's plan between z0 and z1, inset units in from the hull's edge, from y0 to y1."""
    zs = [z for z in stations() if z0 < z < z1]
    zs = [z0] + zs + [z1]
    pts = [(beam(z) - inset, z) for z in zs]
    pts = [p for p in pts if p[0] > 0.5]
    ring = [(x, z) for x, z in pts] + [(-x, z) for x, z in reversed(pts)]
    return hull(name, [(x, y, z) for x, z in ring for y in (y0, y1)], mat, 0.05)


def build_body(m):
    parts = []
    add = parts.append
    add(build_hull(m))
    add(build_rim(m))
    decks(m, add)
    hull_fittings(m, add)
    mast(m, add)
    wheelhouse(m, add)
    return [without_pale(ob) for ob in parts]


def decks(m, add, mounts=MOUNTS):
    """The well deck of steel panels with its hatches' frames, a plate at each of the turret mounts, the bow's slot the ramp slides out of,
    the raised aft deck and its front wall, the slopes up to it with cleats across, rails where a floor drops more than a step."""
    add(slab("deck", AFT_Z - 1.0, HALF_Z - 0.5, 1.5, 15.2, DECK, m["panel"]))
    add(slab("aft_deck", -HALF_Z + 0.5, AFT_Z, 1.5, AFT - 0.8, AFT, m["panel"]))
    add(box("aft_front", (-SLOPE_X, DECK - 0.1, AFT_Z - 1.6), (SLOPE_X, AFT - 0.4, AFT_Z - 0.4), m["barge"], 0.15))
    for i, x in enumerate((-24.0, 24.0)):
        add(box(f"aft_hatch{i}", (x - 5.0, DECK + 0.5, AFT_Z - 0.38), (x + 5.0, DECK + 8.5, AFT_Z), m["rail"], 0.1))
    for side in (-1, 1):
        xi, xo = side * SLOPE_X, side * (HALF_X - 1.8)
        a, b = sorted((xi, xo))
        add(hull(f"slope{side}", [(x, y, z) for x in (a, b) for y, z in ((DECK - 0.1, SLOPE_Z + 0.4), (DECK - 0.1, AFT_Z - 0.2),
                                                                             (AFT - 0.01, AFT_Z - 0.2))], m["panel"], 0.05))
        for i in range(7):
            z = SLOPE_Z - 4.0 - 8.0 * i
            y = DECK + (AFT - DECK) * (SLOPE_Z - z) / (SLOPE_Z - AFT_Z)
            add(box(f"cleat{side}{i}", (a + 1.0, y - 0.3, z - 0.4), (b - 3.0, y + 0.35, z + 0.4), m["steel"], 0.08))
        # The rail along the slope's inner side where it stands over a step above the well deck, and across the aft deck's front.
        z_step = SLOPE_Z - (SLOPE_Z - AFT_Z) * 3.0 / (AFT - DECK)
        rails(add, f"slope_rail{side}", [(side * (SLOPE_X + 0.4), AFT, AFT_Z - 0.4), (side * (SLOPE_X + 0.4), DECK + 3.0, z_step)], m, height=10.0,
              every=10.0, first=False)
    rails(add, "aft_rail", [(-SLOPE_X - 0.4, AFT, AFT_Z - 0.4), (SLOPE_X + 0.4, AFT, AFT_Z - 0.4)], m, height=10.0, every=9.0)
    # The hatches' frames on the well deck, flush steel strips (the deck is flat to drive on).
    for i, (x0, x1, z0, z1) in enumerate(((8.0, 50.0, 30.0, 150.0), (-50.0, -8.0, 30.0, 150.0), (8.0, 30.0, -110.0, -20.0),
                                          (-30.0, -8.0, -110.0, -20.0))):
        for k, (a, b, c, d) in enumerate(((x0, x1, z0, z0 + 1.2), (x0, x1, z1 - 1.2, z1), (x0, x0 + 1.2, z0 + 1.2, z1 - 1.2),
                                          (x1 - 1.2, x1, z0 + 1.2, z1 - 1.2))):
            add(box(f"hatch{i}_{k}", (a, DECK - 0.1, c), (b, DECK + 0.12, d), m["rail"], 0.03))
    for i, (x, y, z) in enumerate(mounts):
        add(cylinder(f"mount{i}", (x, y + 0.04, z), 4.0, 0.3, m["plate"], axis="y", segments=16, bevel=0.08))
        for k in range(6):
            a = math.pi / 3 * k
            add(cylinder(f"mount_bolt{i}_{k}", (x + 3.3 * math.sin(a), y + 0.25, z + 3.3 * math.cos(a)), 0.3, 0.3, m["steel"], axis="y", segments=6,
                         bevel=0.03))
    # The slot under the deck at the bow the ramp slides out of.
    add(box("slot", (-RAMP_W / 2 - 1.5, RAMP_Y - 3.0, HALF_Z - 0.6), (RAMP_W / 2 + 1.5, RAMP_Y - 0.1, HALF_Z + 0.3), m["dark"], 0.1))
    for side in (-1, 1):
        add(box(f"gap_post{side}", (side * GAP_X - 1.0, 12.4, HALF_Z - 3.4), (side * GAP_X + 1.0, DECK + RIM + 0.6, HALF_Z + 0.9), m["rail"], 0.2))


def bitts(add, name, x, y, z, m, along="z"):
    """A pair of mooring bitts on a base plate."""
    dx, dz = (0.0, 2.2) if along == "z" else (2.2, 0.0)
    add(box(f"{name}_base", (x - 2.0 - dx, y - 0.1, z - 2.0 - dz), (x + 2.0 + dx, y + 0.5, z + 2.0 + dz), m["rail"], 0.1))
    for k, s in enumerate((-1, 1)):
        add(cylinder(f"{name}_post{k}", (x + s * dx, y + 2.2, z + s * dz), 1.1, 4.0, m["rail"], axis="y", segments=12, bevel=0.15))
        add(cylinder(f"{name}_cap{k}", (x + s * dx, y + 4.3, z + s * dz), 1.5, 0.4, m["rail"], axis="y", segments=12, bevel=0.1))


def hull_fittings(m, add):
    """Old tyres hung over the sides for fenders, mooring bitts, patches on the plating, the side thrusters' tunnel mouths, the screw with its
    shaft bracket and the rudder, the lamps lighting the ramp from the bow's corners; the anchors' hawse pipes, the bolster plates their flukes lie on, the deck pipes
    and the chain over the deck to the navel pipes."""
    for side in (-1, 1):
        for i, z in enumerate((-150.0, -90.0, -30.0, 30.0, 90.0, 150.0)):
            fender(add, f"fender{side}{i}", (side * (HALF_X + 2.3), 7.0, z + 6.0 * side), dict(m, dark=m["rubber"]), radius=3.0)
        for i, (x, y, z) in enumerate(((62.0, DECK, 145.0), (62.0, DECK, -20.0), (62.0, AFT, -150.0))):
            bitts(add, f"bitts{side}{i}", side * x, y, z, m)
        bitts(add, f"bow_bitts{side}", side * 52.0, DECK, 191.0, m, along="x")
        for i, (z0, z1, y0, y1) in enumerate(((-120.0, -96.0, -3.0, 6.0), (40.0, 58.0, -2.0, 7.0), (110.0, 126.0, 1.0, 9.0))):
            zz0, zz1 = (z0, z1) if side > 0 else (-z1 + 30.0, -z0 + 30.0)
            add(hull(f"patch{side}{i}", [(side * (beam(z) + d), y, z) for z in (zz0, zz1) for y in (y0, y1) for d in (-0.2, 0.35)], m["patch"], 0.05))
        # A lamp on a post on each of the bow's corners of the rim, lighting the ramp.
        x, y, z = side * RAMP_LAMP[0], RAMP_LAMP[1], RAMP_LAMP[2]
        add(tube(f"ramp_lamp_post{side}", [(x, DECK + RIM - 0.2, z - 1.0), (x, y - 1.2, z - 1.0)], 0.35, m["dark"], sides=8))
        headlamp(add, f"ramp_lamp{side}", (x, y, z), m, radius=1.1)
        anchor_gear(m, add, side)
        for end, z in (("bow", THRUSTER_Z), ("stern", -THRUSTER_Z)):
            tunnel_port(add, f"thruster_{end}{side}", HULL.side, side, THRUSTER_Y, z, PORT_R, m)
    x, y, z = SCREW
    add(tube("shaft", [(0.0, y, -150.0), (0.0, y, z - 0.5)], 0.7, m["dark"]))
    add(box("shaft_bracket", (-0.4, y, z + 3.0), (0.4, bottom(z + 4.0) + 0.6, z + 5.0), m["dark"], 0.1))
    # The screw is the fitted item, drawn turning by MadBeepMod on the shaft's end; the rudder a part of its own turning on its stock.
    add(box("rudder", (-0.5, -15.0, -199.6), (0.5, bottom(-198.0) + 0.5, -196.0), m["dark"], 0.15))


def anchor_gear(m, add, side):
    """A side's anchor gear: the hawse pipe's mouth (a ring round its dark bore) where the shank goes in, the bolster plate behind the
    flukes, the deck pipe the shackle comes up out of, the chain from it to the navel pipe."""
    hawse, turn, origin, deck = anchor(side)
    up = turn.col[1]
    t = lambda p: tuple(p)
    add(tube(f"hawse_bore{side}", [t(hawse + up * 3.0), t(hawse - up * 0.75)], 1.6, m["dark"], sides=12))
    add(tube(f"hawse_ring{side}", [t(hawse + up * 1.0), t(hawse - up * 0.55)], 2.2, m["rail"], sides=14))
    least = min(side * p.x for p in anchorkit.placed(anchorkit.outer_points("heavy"), turn, origin, ANCHOR_SCALE))
    lo = min(p.y for p in anchorkit.placed(anchorkit.outer_points("heavy"), turn, origin, ANCHOR_SCALE)) - 0.6
    out = least - HALF_X - 0.15
    add(hull(f"bolster{side}", [(side * (beam(z) + d), y, z) for z in (ANCHOR_Z - 6.5, ANCHOR_Z, ANCHOR_Z + 5.0) for y in (lo, 12.2)
                                for d in (-0.2, out)], m["patch"], 0.1))
    add(tube(f"deck_pipe{side}", [t(deck - up * 1.0), t(deck + up * 0.7)], 2.0, m["rail"], sides=14))
    add(tube(f"deck_bore{side}", [t(deck - up * 0.5), t(deck + up * 0.8)], 1.5, m["dark"], sides=12))
    nx, ny, nz = NAVEL
    add(cylinder(f"navel{side}", (side * nx, ny + 0.35, nz), 1.7, 0.8, m["rail"], axis="y", segments=14, bevel=0.1))
    add(cylinder(f"navel_bore{side}", (side * nx, ny + 0.5, nz), 1.15, 0.7, m["dark"], axis="y", segments=12, bevel=0.0))
    anchorkit.chain(add, f"chain{side}", t(origin), (side * nx, ny + 0.8, nz), "heavy", m["dark"], ANCHOR_SCALE)


def mast(m, add):
    """The mast on its wedge-shaped foot amidships: two poles out of the foot's slanted faces, a yard across them carrying the masthead
    light and a floodlight each way, stays down to the rim."""
    add(hull("foot", [(x, y, z) for z in (-FOOT_Z, FOOT_Z) for x, y in ((-FOOT_X, DECK - 0.1), (FOOT_X, DECK - 0.1), (-3.0, FOOT_TOP),
                                                                         (3.0, FOOT_TOP))], m["barge"], 0.3))
    add(box("foot_cap", (-3.6, FOOT_TOP - 0.5, -FOOT_Z - 0.4), (3.6, FOOT_TOP + 0.4, FOOT_Z + 0.4), m["rail"], 0.15))
    rise = (FOOT_TOP - DECK) / (FOOT_X - 3.0)
    for side in (-1, 1):
        x = side * POLE_X
        y0 = DECK + (FOOT_X - POLE_X) * rise - 0.5
        add(tube(f"pole{side}", [(x, y0, 0.0), (x, POLE_TOP, 0.0)], 0.9, m["rail"], sides=10))
        add(cylinder(f"pole_cap{side}", (x, POLE_TOP + 0.3, 0.0), 1.1, 0.6, m["rail"], axis="y", segments=10, bevel=0.1))
        add(cylinder(f"pole_collar{side}", (x, y0 + 1.5, 0.0), 1.4, 1.4, m["rail"], axis="y", segments=10, bevel=0.1))
        for k, zr in enumerate((60.0, -25.0)):
            add(tube(f"stay{side}{k}", [(x, POLE_TOP - 1.0, 0.0), (side * (HALF_X - 1.6), DECK + RIM + 0.2, zr)], 0.18, m["dark"], sides=4))
        add(tube(f"shroud{side}", [(x, POLE_TOP - 1.0, 0.0), (side * 13.5, DECK + 0.5, 0.0)], 0.18, m["dark"], sides=4))
    add(tube("yard", [(-20.0, YARD, 0.0), (20.0, YARD, 0.0)], 0.6, m["rail"], sides=8))
    white_light(add, "masthead", MASTHEAD, 1, m, stand=YARD + 0.5)
    add(box("flood_bracket", (-0.5, FLOODS[0][1] + 0.8, -4.5), (0.5, YARD - 0.4, 4.5), m["dark"], 0.05))
    for i, (x, y, z) in enumerate(FLOODS):
        headlamp(add, f"flood{i}", (x, y, z), m, radius=1.0, way=1 if z > 0 else -1)


def chair(add, name, seat, m):
    """A bridge chair on a post for the seat's point: its cushion CUSHION over the point, the backrest just behind the poses' back line."""
    x, y, z = seat
    add(cylinder(f"{name}_post", (x, y + 2.1, z + 1.0), 0.5, 3.8, m["dark"], axis="y", segments=10, bevel=0.05))
    add(cylinder(f"{name}_foot", (x, y + 0.15, z + 1.0), 1.6, 0.3, m["dark"], axis="y", segments=12, bevel=0.05))
    add(box(f"{name}_seat", (x - 2.4, y + 3.7, z - 0.7), (x + 2.4, y + 4.5, z + 3.7), m["leather"], 0.25))
    add(hull(f"{name}_back", [(xx, yy, zz) for xx in (x - 2.4, x + 2.4) for (yy, zz) in ((y + 4.3, z - 0.6), (y + 10.2, z - 1.3),
                                                                                        (y + 4.3, z - 1.4), (y + 10.2, z - 2.1))], m["leather"], 0.2))


def wheelhouse(m, add):
    """The wheelhouse on the aft deck: a plated lower storey (a door ahead, portholes, a ladder up its back between the stacks) and the
    bridge on it, bare window frames all round under a flat roof with a rail; inside the captain's wheel on a pedestal, the navigator's
    chart table, three chairs; a sidelight on a bracket at each fore corner; the stern light on the rim behind; the stacks up its back
    corners to EXHAUST_END."""
    z0, z1 = HOUSE_Z
    add(box("house", (-HOUSE_X, AFT - 0.2, z0), (HOUSE_X, BRIDGE - 0.6, z1), m["barge"], 0.3))
    add(box("house_door", (-12.0, AFT, z1 - 0.1), (-5.0, AFT + 16.5, z1 + 0.3), m["rail"], 0.1))
    for side in (-1, 1):
        for i, z in enumerate((z0 + 11.0, z0 + 22.0, z0 + 33.0)):
            add(torus(f"porthole{side}{i}", (side * (HOUSE_X + 0.1), AFT + 12.0, z), 1.5, 0.35, m["rail"], axis="x", segments=14))
            add(cylinder(f"porthole_glass{side}{i}", (side * HOUSE_X, AFT + 12.0, z), 1.3, 0.3, m["glass"], axis="x", segments=14, bevel=0.02))
    for i, x in enumerate((8.0, 18.0)):
        add(torus(f"porthole_front{i}", (x, AFT + 12.0, z1 + 0.1), 1.5, 0.35, m["rail"], axis="z", segments=14))
        add(cylinder(f"porthole_front_glass{i}", (x, AFT + 12.0, z1), 1.3, 0.3, m["glass"], axis="z", segments=14, bevel=0.02))
    add(box("bridge_floor", (-HOUSE_X + 0.4, BRIDGE - 0.6, z0 + 0.4), (HOUSE_X - 0.4, BRIDGE, z1 - 0.4), m["plate"], 0.05))
    add(box("ledge", (-HOUSE_X - 1.0, BRIDGE - 1.2, z0 - 0.6), (HOUSE_X + 1.0, BRIDGE - 0.4, z1 + 1.0), m["rail"], 0.15))
    house(add, "bridge", -HOUSE_X, HOUSE_X, z0, z1, BRIDGE, BRIDGE + 8.0, BRIDGE + 17.0, HOUSE_TOP, 4, 3, m["barge"], m["rail"],
          door=(-3.5, 3.5), overhang=1.2)
    rails(add, "roof_rail", [(-HOUSE_X + 0.6, HOUSE_TOP + 0.7, z0 + 0.6), (-HOUSE_X + 0.6, HOUSE_TOP + 0.7, z1 - 0.6),
                             (HOUSE_X - 0.6, HOUSE_TOP + 0.7, z1 - 0.6), (HOUSE_X - 0.6, HOUSE_TOP + 0.7, z0 + 0.6)], m, height=7.0, every=10.0)
    add(cylinder("horn", (6.0, HOUSE_TOP + 2.2, z1 - 6.0), 0.9, 4.0, m["steel"], axis="z", segments=10, bevel=0.1))
    add(cylinder("horn_bell", (6.0, HOUSE_TOP + 2.2, z1 - 3.6), 1.6, 0.8, m["steel"], axis="z", segments=12, bevel=0.1))
    add(tube("horn_stand", [(6.0, HOUSE_TOP + 0.7, z1 - 6.0), (6.0, HOUSE_TOP + 1.6, z1 - 6.0)], 0.3, m["dark"], sides=6))
    # The ladder from the aft deck up the house's back to the bridge's back door.
    for side in (-1, 1):
        add(tube(f"ladder{side}", [(side * 2.0, AFT, z0 - 1.0), (side * 2.0, BRIDGE + 4.0, z0 - 1.0)], 0.22, m["steel"], sides=6))
    for i in range(9):
        add(tube(f"rung{i}", [(-2.0, AFT + 2.0 + 2.2 * i, z0 - 1.0), (2.0, AFT + 2.0 + 2.2 * i, z0 - 1.0)], 0.15, m["steel"], sides=6))
    # Inside: the wheel before the captain on a pedestal, the chart table before the navigator, a locker before the lookout.
    captain, navigator, lookout = SEATS
    add(box("pedestal", (-1.0, BRIDGE + 0.3, z1 - 2.6), (1.0, BRIDGE + 7.0, z1 - 0.8), m["rust"], 0.2))
    add(box("pedestal_foot", (-2.0, BRIDGE, z1 - 3.0), (2.0, BRIDGE + 0.6, z1 - 0.8), m["rust"], 0.1))
    steering_wheel(add, captain, 1.9, 0.22, m["post"], m["dark"], z1 - 1.7, column_radius=0.35, spokes=6, spoke_angle=0)
    nx, _, nz = navigator
    add(box("chart_table", (nx - 4.5, BRIDGE + 7.6, nz + 6.0), (nx + 4.5, BRIDGE + 8.2, nz + 11.0), m["post"], 0.1))
    add(box("chart_table_leg", (nx - 4.0, BRIDGE, nz + 9.5), (nx + 4.0, BRIDGE + 7.6, nz + 10.8), m["rust"], 0.1))
    lx, _, lz = lookout
    add(box("locker", (lx - 4.0, BRIDGE, lz + 12.0), (lx + 4.0, BRIDGE + 7.5, lz + 15.0), m["rust"], 0.15))
    for i, seat in enumerate(SEATS):
        chair(add, f"chair{i}", seat, m)
    for side in (-1, 1):
        x, y, z = SIDELIGHT
        a, b = sorted((side * HOUSE_X, side * (x + 1.6)))
        add(box(f"sidelight_bracket{side}", (a, y - 2.2, z - 1.6), (b, y - 1.4, z + 2.2), m["rail"], 0.08))
        sidelight(add, f"sidelight{side}", (side * x, y, z), side, m, y - 1.5)
    white_light(add, "stern_light", STERN_LIGHT, -1, m, stand=rim_top(-HALF_Z) - 0.1)
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        add(tube(f"stack{side}", [(side * ex, AFT - 0.5, z0), (side * ex, ey - 4.0, z0), (side * ex, ey, ez)], 2.0, m["rail"], sides=14))
        add(cylinder(f"stack_band{side}", (side * ex, HOUSE_TOP + 2.0, z0), 2.3, 1.4, m["rail"], axis="y", segments=14, bevel=0.1))


def build_ramp(m, length=RAMP_L):
    """The ramp's plate, its origin on its inner end's middle, lying flat along -z, length long: a plated deck with side beams, a chequer
    plate walkway and cleats across, a roller at the hinge."""
    parts = [box("plate", (-RAMP_W / 2, -1.5, -length), (RAMP_W / 2, -0.2, 0), m["barge"], 0.3)]
    add = parts.append
    add(box("tread", (-RAMP_W / 2 + 1.4, -0.25, -length + 0.5), (RAMP_W / 2 - 1.4, 0.0, -0.8), m["panel"], 0.05))
    for side in (-1, 1):
        add(box(f"beam{side}", (side * RAMP_W / 2 - 1.2, -2.5, -length - 0.1), (side * RAMP_W / 2 + 1.2, 0.6, 0.1), m["rail"], 0.3))
    for i in range(int((length - 6) // 8) + 1):
        z = -4 - 8 * i
        add(box(f"cleat{i}", (-RAMP_W / 2 + 1.5, 0, z - 0.5), (RAMP_W / 2 - 1.5, 0.5, z + 0.5), m["steel"], 0.1))
    add(cylinder("roller", (0, -1.0, -0.6), 1.0, RAMP_W - 3, m["dark"], axis="x", segments=12))
    return [without_pale(ob) for ob in parts]


def build_gate(m):
    """The gate, its origin on the middle of its foot: plated, GATE_H high across the ramp's width, framed, with the rim's rail on top."""
    half = RAMP_W / 2
    parts = [box("gate_sheet", (-half + 0.6, 0.6, -0.35), (half - 0.6, GATE_H - 0.6, 0.35), m["barge"], 0.1)]
    add = parts.append
    add(box("gate_top", (-half, GATE_H - 0.9, -GATE_T / 2), (half, GATE_H, GATE_T / 2), m["rail"], 0.3))
    add(box("gate_bottom", (-half, 0, -GATE_T / 2), (half, 0.9, GATE_T / 2), m["rail"], 0.15))
    for i in range(7):
        x = -half + 1.0 + i * (RAMP_W - 2.0) / 6
        add(box(f"gate_post{i}", (x - 0.6, 0.9, -GATE_T / 2), (x + 0.6, GATE_H - 0.9, GATE_T / 2), m["rail"], 0.15))
    return parts


def barge_materials():
    """The game's barge textures (BargeBoat01's), as the Cetus has them: Barge01's bands and riveted plating for the hull, the rim and the
    houses, CraftPanel's plates in the barge's rust red for the decks, a darker Barge01 for the rails, hatch frames and trim and a lighter
    one for patches; rusted iron for the ironwork and a chequer plate in its colour."""
    return {
        "barge": tiled_material("Barge", "Barge01_DIF.dds", BAND, "Barge01_NML.dds", rough=0.75, metal=0.3, tint=(1.0, 0.96, 0.92)),
        "panel": tiled_material("Panel", "CraftPanel_DIF.dds", 80, "CraftPanel_NML.dds", rough=0.8, metal=0.2, tint=(0.62, 0.42, 0.34)),
        "rail": tiled_material("Rail", "Barge01_DIF.dds", 40, "Barge01_NML.dds", rough=0.7, metal=0.3, tint=(0.8, 0.68, 0.62)),
        "patch": tiled_material("Patch", "Barge01_DIF.dds", 40, "Barge01_NML.dds", rough=0.7, metal=0.3, tint=(0.9, 0.78, 0.7)),
        "dark": tiled_material("Iron", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.36, 0.27, 0.23)),
        "steel": tiled_material("Ironwork", "Corrosion_C_12.dds", 8, "Corrosion_C_12_n.dds", rough=0.7, metal=0.5, tint=(0.55, 0.42, 0.36)),
        "plate": tiled_material("Chequer", "Diamondplate2.dds", 6, rough=0.6, metal=0.5, tint=(0.5, 0.4, 0.34)),
    }


def grime(p):
    """The dirt on the barge (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.66 + 0.34 * max(0.0, min(1.0, (p[1] - WATER + 1) / 7))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"displacement at the draft: {HULL.displacement(WATER):.1f} t")
    prefix = "MadBeepDugong"
    m = materials()
    m["rubber"] = m["dark"]
    m.update(barge_materials())
    parts = build_body(m)
    rudder = join("rudder", taken(parts, "rudder"))
    body = join("body", parts)
    ramp = join("ramp", build_ramp(m))
    gate = join("gate", build_gate(m))
    used = []
    for ob, name, dirt in ((body, "body", grime), (ramp, "ramp", None), (gate, "gate", None)):
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_dugong_{name}.mesh"), dirt)
    bake_vertex_ao(rudder)
    used += export_part(rudder, prefix, os.path.join(OUT_DIR, "madbeep_dugong_rudder.mesh"), RUDDER, grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_dugong.material"), prefix, used, OUT_DIR)
    for i, side in enumerate((1, -1)):
        hawse, turn, origin, _ = anchor(side)
        anchorkit.report("Dugong", i, "heavy", ANCHOR_SCALE, hawse, turn, origin)

    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, RAMP_Y, HALF_Z - RAMP_L), (0, 0, math.pi)), placed(gate, (0, RAMP_Y, HALF_Z + GATE_T / 2))])

    if PREVIEW:
        show_tints(m)
        show_tiling([body, ramp, gate, rudder])
        screw = fitted_screw("large-stock", SCREW, SCREW_RADIUS)
        # The ramp stowed under the deck (turned round to the bow), the gate up across the bow.
        ramp.location = B((0, RAMP_Y, HALF_Z - RAMP_L))
        ramp.rotation_euler = (0, 0, math.pi)
        gate.location = B((0, RAMP_Y, HALF_Z + GATE_T / 2))
        cam = render_setup(WATER, size=12000)
        for side in (1, -1):
            _, turn, origin, _ = anchor(side)
            anchorkit.show_stowed("heavy", anchorkit.materials(), turn, origin, ANCHOR_SCALE)
        render(cam, PREVIEW, [(s, eye) for s, eye in views(10.0)], target=(0, 20, 0))
        render(cam, PREVIEW, [("-anchor", (150, 30, 250)), ("-anchor-deck", (30, 60, 150))], target=(62, 10, 184))
        render(cam, PREVIEW, [("-house", (-110, 120, -60)), ("-top", (0, 900, 1))], target=(0, 40, -150))
        render(cam, PREVIEW, [("-deck", (-50, 70, 230))], target=(0, 20, 0))
        # Lowered: slid out and tilted down 13 degrees, the gate sunk.
        ramp.location = B((0, RAMP_Y, HALF_Z))
        ramp.rotation_euler = (math.radians(13), 0, math.pi)
        gate.location = B((0, RAMP_Y - 16.0, HALF_Z + GATE_T / 2))
        render(cam, PREVIEW, [("-ramp", (260, 160, 420))], target=(0, 10, 150))
        render_helm(cam, PREVIEW, [(rudder, rudder.matrix_world.copy(), RUDDER, None), (screw, screw.matrix_world.copy(), None, SCREW)],
                    (60, -45, -250), (0, -9, -193))


if __name__ == "__main__":
    main()
