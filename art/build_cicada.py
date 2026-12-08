"""Builds the Cicada in Blender (headless) and writes the game meshes: an airship on the lines of the first rigid ones, cobbled from scrap. A
50 m gas bag of patched canvas over a frame of rings and girders, a keel girder under it, and hung from that on posts and wires a 5 by 16 m
plank platform on two skids, shaped to go through the air as a gondola is: a faired belly raked up to both ends and a round bow, the
pilot's cabin on it with windows all round its curve and a turtle-back roof (three chairs: the pilot's at the wheel, the co-pilot's and the navigator's behind), a ramp at its stern
(its own mesh), a fenced pocket for a turret at each corner. A propeller in a ring under the bag's stern, behind its engine pod, pushes it; a smaller one across under the bow turns it (each its
own mesh, drawn turning).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_cicada.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit's materials (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes
madbeep_cicada_body.mesh, _ramp, _propeller, _thruster, _thruster_big, _cells, _armour_scrap and
_armour_plates (armourkit's scrap and plates tiers), _fins, _engine_big (what a V8 or a V10 shows on the pod), _engine_second
(a second engine's blocks either side, with the first one's parts) and madbeep_cicada.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the platform's box is
50 by 6 by 160, its deck at y 3 inside x +-23, the skids' undersides at y -4.5; the cabin stands from z 52, full width to z 62 and round
from there to z 80 (half an ellipse; MadBeepMod's three boxes); the ramp is
hinged at (0, 3, -80), 30 wide and 22 long, lying along -z from its hinge in its own mesh; the pockets reach out to x +-39 round z 38 and -66;
the bag's middle is at (0, 88, 0), 45 in radius and 250 to each end.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, picture, reset,
                      tiled_material, torus, tube, write_tiled_materials)
from boatkit import headlamp, materials, propeller, rails, show_tints
import armourkit as ak  # noqa: E402

HALF_X, HALF_Z, DECK, BOTTOM, GROUND = 25.0, 80.0, 3.0, -3.0, -4.5
DECK_X = 23.0
CABIN_Z, CABIN_TOP = 52.0, 24.0
# The bow: full width as far as SHOULDER_Z, round from there to the platform's end (half an ellipse), drawn in BOW_SEGMENTS flat pieces.
SHOULDER_Z, BOW_SEGMENTS = 62.0, 12
RAMP_W, RAMP_L = 30.0, 22.0
# The pockets: their middles' z, their length and how far out they reach (MadBeepMod's pockets), and the turret nodes' x.
POCKETS, POCKET_L, POCKET_X, NODE_X = (38.0, -66.0), 20.0, 39.0, 34.0
# The feet of the pilot, the co-pilot and the navigator (MadBeepMod's seats): each cushion's middle 1.5 ahead, its top 4.5 over the floor.
SEATS = ((0.0, DECK, 66.0), (-13.0, DECK, 55.0), (13.0, DECK, 55.0))
# The skids' legs along them (the first and the last are MadBeepMod's).
LEGS = (-66.0, -24.0, 18.0, 58.0)
# The lamp on the cabin's front (its glass): MadBeepMod's light.
LAMP = (0.0, 6.0, 81.6)
# The bag: its middle, its radius, half its length and how many sides its rings have.
BAG, BAG_R, BAG_L, SIDES = (0.0, 88.0, 0.0), 45.0, 250.0, 20
# The keel girder under the bag: its two lower chords' x and y, its top chord's y and how far it runs each way.
KEEL_X, KEEL_Y, KEEL_TOP, KEEL_Z = 4.0, 39.0, 43.6, 206.0
# The propellers' hubs (MadBeepMod's rotors), their blades' radii and their rings'.
PROPELLER, PROPELLER_R, PROPELLER_RING = (0.0, 21.0, -190.0), 14.0, 16.2
THRUSTER, THRUSTER_R, THRUSTER_RING = (0.0, 27.0, 195.0), 9.0, 10.4
# The engine pod's pipe's end, pointing down and back (0.4, -0.5, -1): MadBeepMod's outlet.
EXHAUST_END = (5.5, 26.0, -172.0)
# Where the posts that carry the platform stand along it (not in a pocket's opening).
POSTS = (-79.0, -52.0, -18.0, 18.0, 56.0)
POST_TOP = 27.0


def bag_radius(z, radius=BAG_R, half=BAG_L):
    """The bag's radius at z: full along its middle, drawn in to a point at each end."""
    t = min(1.0, abs(z) / half)
    return radius * (1 - t ** 2.4) ** (1 / 2.4)


def loft(name, centre, radius, half, mat, sides=SIDES, stations=24):
    """A body of revolution along z round the game point centre (bag_radius of radius and half), closed at both ends."""
    cx, cy, cz = centre
    bm = bmesh.new()
    # Closer together toward the ends, where it curves.
    zs = [-half * math.cos(math.pi * i / stations) for i in range(1, stations)]
    rings = [[bm.verts.new(B((cx + math.sin(2 * math.pi * k / sides) * bag_radius(z, radius, half),
                              cy + math.cos(2 * math.pi * k / sides) * bag_radius(z, radius, half), cz + z))) for k in range(sides)] for z in zs]
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    for ring, z in ((rings[0], -half), (rings[-1], half)):
        tip = bm.verts.new(B((cx, cy, cz + z)))
        for k in range(sides):
            bm.faces.new((ring[k], ring[(k + 1) % sides], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def on_bag(angle, z, out=0.0):
    """The game point on the bag's skin at angle (radians from its top toward +x) and z, out units off it."""
    r = bag_radius(z) + out
    return (BAG[0] + math.sin(angle) * r, BAG[1] + math.cos(angle) * r, z)


def build_bag(m):
    """The bag: its skin, the rings and the girders of its frame showing through, sewn-on patches, a metal cap on its nose and a small
    rudder under its tail."""
    parts = [loft("bag", BAG, BAG_R, BAG_L, m["bag"])]
    add = parts.append
    for i, z in enumerate(range(-225, 226, 50)):
        r = bag_radius(z)
        add(torus(f"bag_ring{i}", (BAG[0], BAG[1], z), r + 0.15, 0.55, m["bag_dark"], axis="z", segments=SIDES))
    for k in range(0, SIDES, 2):
        a = 2 * math.pi * (k + 0.5) / SIDES
        add(tube(f"bag_girder{k}", [on_bag(a, z, 0.1) for z in range(-240, 241, 20)], 0.4, m["bag_dark"], sides=6))
    # Patches: a quad a little off the skin, between two rings.
    for i, (a, z, w, l, mat) in enumerate(((0.9, 60, 0.32, 34, "bag_patch"), (-1.2, -40, 0.4, 28, "bag_patch"), (2.1, 120, 0.3, 30, "canvas"),
                                           (-2.3, 20, 0.35, 40, "bag_patch"), (0.3, -130, 0.4, 26, "canvas"), (1.6, -90, 0.3, 36, "bag_patch"),
                                           (-0.6, 150, 0.36, 24, "canvas"), (-1.9, -160, 0.4, 22, "bag_patch"), (2.8, -30, 0.3, 30, "canvas"))):
        pts = [on_bag(a + da, z + dz, out) for da in (-w / 2, 0, w / 2) for dz in (-l / 2, l / 2) for out in (0.25, 0.6)]
        add(hull(f"bag_patch{i}", pts, m[mat], 0.0))
    add(hull("nose_cap", [on_bag(2 * math.pi * k / 10, 236, 1.2) for k in range(10)] + [(BAG[0], BAG[1], BAG_L + 2.5)], m["dark"], 0.3))
    add(hull("tail_cap", [on_bag(2 * math.pi * k / 10, -241, 0.4) for k in range(10)] + [(BAG[0], BAG[1], -BAG_L - 1.5)], m["rust"], 0.3))
    # The rudder: a canvas plate on a tube frame under the tail.
    fin = [(0, BAG[1] - bag_radius(-180) + 1, -180), (0, BAG[1] - bag_radius(-236) + 1, -236), (0, 48, -238), (0, 44, -200)]
    add(hull("rudder", [(x, y, z) for (_, y, z) in fin for x in (-0.25, 0.25)], m["bag_patch"], 0.05))
    add(tube("rudder_frame", fin + [fin[0]], 0.45, m["dark"], sides=6))
    return parts


def build_keel(m):
    """The keel girder under the bag: two lower chords and a top one laced together, hung from the bag's rings where the bag draws up
    toward its ends."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        add(tube(f"keel_chord{side}", [(side * KEEL_X, KEEL_Y, -KEEL_Z), (side * KEEL_X, KEEL_Y, KEEL_Z)], 0.6, m["steel"]))
    add(tube("keel_top", [(0, KEEL_TOP, -KEEL_Z), (0, KEEL_TOP, KEEL_Z)], 0.6, m["steel"]))
    step = 2 * KEEL_Z / 24
    for i in range(25):
        z = -KEEL_Z + step * i
        add(tube(f"keel_frame{i}", [(-KEEL_X, KEEL_Y, z), (KEEL_X, KEEL_Y, z), (0, KEEL_TOP, z), (-KEEL_X, KEEL_Y, z)], 0.3, m["dark"], sides=6))
        if i < 24:
            side = 1 if i % 2 else -1
            add(tube(f"keel_lace{i}", [(side * KEEL_X, KEEL_Y, z), (0, KEEL_TOP, z + step), (-side * KEEL_X, KEEL_Y, z + step)], 0.25, m["dark"], sides=6))
        # Hangers up to the bag where it has drawn away from the girder.
        under = BAG[1] - bag_radius(z)
        if under > KEEL_TOP + 2:
            for side in (-1, 1):
                add(tube(f"keel_hanger{i}{side}", [(0, KEEL_TOP, z), on_bag(math.pi - side * 0.35, z, -0.3)], 0.25, m["dark"], sides=6))
    return parts


def bow(half_x, reach, z0=SHOULDER_Z, segments=BOW_SEGMENTS):
    """The bow's curve in plan as (x, z) points from its left shoulder round to its right: half an ellipse half_x wide to each side and
    reach long ahead of z0."""
    return [(half_x * math.sin(a), z0 + reach * math.cos(a)) for a in (-math.pi / 2 + math.pi * i / segments for i in range(segments + 1))]


def build_platform(m):
    """The platform: a frame of beams under a plank deck, round at the bow, a faired belly of scrap sheet raked up to both
    ends, two skids on short legs under it, and the posts and wires it hangs by from the keel girder."""
    parts = [box("deck", (-DECK_X, DECK - 0.6, -HALF_Z + 0.4), (DECK_X, DECK, SHOULDER_Z), m["deck"], 0.1)]
    add = parts.append
    reach = HALF_Z - SHOULDER_Z
    outer, inner = bow(HALF_X, reach), bow(DECK_X, reach - 1.6)
    add(hull("deck_bow", [(x, y, z - (0.2 if n in (0, BOW_SEGMENTS) else 0)) for n, (x, z) in enumerate(inner) for y in (DECK - 0.55, DECK - 0.02)], m["deck"], 0.05))
    for n in range(BOW_SEGMENTS):
        add(hull(f"beam_bow{n}", [(x, y, z) for (x, z) in (outer[n], outer[n + 1], inner[n], inner[n + 1]) for y in (BOTTOM + 0.05, DECK + 0.25)],
                 m["plating"], 0.12))
    for side in (-1, 1):
        x0, x1 = sorted((side * DECK_X, side * HALF_X))
        add(box(f"beam{side}", (x0, BOTTOM, -HALF_Z), (x1, DECK + 0.3, SHOULDER_Z + 0.3), m["plating"], 0.25))
        # A skid with its ends turned up, on legs.
        sx = side * 20.0
        add(tube(f"skid{side}", [(sx, GROUND + 3.0, -76), (sx, GROUND + 0.6, -70), (sx, GROUND + 0.6, 56), (sx, GROUND + 3.0, 62)], 0.6, m["dark"]))
        for i, z in enumerate(LEGS):
            add(tube(f"skid_leg{side}{i}", [(sx, GROUND + 0.8, z), (sx, BOTTOM + 0.3, z)], 0.45, m["steel"], sides=6))
    add(box("stern_beam", (-DECK_X + 0.05, BOTTOM + 0.05, -HALF_Z), (DECK_X - 0.05, DECK - 0.1, -HALF_Z + 2.0), m["plating"], 0.25))
    # The belly: wide under the deck, narrow at its foot, raked up to the stern and, round as the bow, to the stem.
    top, foot = BOTTOM + 0.9, GROUND + 0.55
    add(hull("belly", [(x, top, z) for (x, z) in [(-DECK_X, -HALF_Z + 2.0), (DECK_X, -HALF_Z + 2.0)] + bow(DECK_X, reach - 1.7)]
             + [(x, foot, z) for (x, z) in [(-12.0, -58.0), (12.0, -58.0)] + bow(12.0, 20.0, 44.0, 8)], m["rust"], 0.3))
    add(tube("belly_keel", [(0, top - 0.2, -HALF_Z + 2.2), (0, foot - 0.15, -58.0), (0, foot - 0.15, 64.0), (0, BOTTOM - 0.2, HALF_Z - 1.0)], 0.4, m["dark"], sides=6))
    for i, z in enumerate((-40.0, 0.0, 40.0)):
        add(box(f"deck_strip{i}", (-DECK_X, DECK - 0.05, z - 0.6), (DECK_X, DECK + 0.12, z + 0.6), m["steel"], 0.04))
    for name, side, z0, z1, mat in (("side_a", 1, -30.0, -8.0, "rust"), ("side_b", 1, 6.0, 20.0, "red"), ("side_c", -1, -44.0, -28.0, "galv"),
                                    ("side_d", -1, -6.0, 22.0, "rust")):
        x0, x1 = sorted((side * (HALF_X - 0.1), side * (HALF_X + 0.25)))
        add(box(name, (x0, BOTTOM + 0.5, z0), (x1, DECK - 0.2, z1), m[mat], 0.05))
    # The posts: up from the frame, then in to the keel's lower chord; a wire across each pair and one along each side.
    for side in (-1, 1):
        x = side * (HALF_X - 1.0)
        tops = []
        for i, z in enumerate(POSTS):
            base = CABIN_TOP + 0.3 if z > CABIN_Z else DECK + 0.3
            add(tube(f"post{side}{i}", [(x, base, z), (x, POST_TOP, z), (side * KEEL_X, KEEL_Y, z)], 0.5, m["steel"]))
            tops.append((x, POST_TOP, z))
        add(tube(f"post_wire{side}", tops, 0.14, m["dark"], sides=6))
        for i, (a, b) in enumerate(zip(POSTS, POSTS[1:])):
            add(tube(f"stay{side}{i}", [(x, POST_TOP, a), (side * KEEL_X, KEEL_Y, (a + b) / 2), (x, POST_TOP, b)], 0.12, m["dark"], sides=6))
        # A stay from the keel down to the stem.
        add(tube(f"stem_stay{side}", [(side * 4.0, CABIN_TOP - 1.0, HALF_Z - 1.4), (side * KEEL_X, KEEL_Y, HALF_Z + 22.0)], 0.3, m["dark"], sides=6))
    return parts


def openings():
    """Where a side's fence is open (z from, z to): onto each pocket."""
    return sorted((z - POCKET_L / 2, z + POCKET_L / 2) for z in POCKETS)


def build_fence(m):
    """The guard rails: along both sides between the pockets' openings and up to the cabin, and across the stern either side of the ramp."""
    parts = []
    add = parts.append
    x = HALF_X - 1.0
    for side in (-1, 1):
        a = -HALF_Z + 1.0
        for i, (z0, z1) in enumerate(openings() + [(CABIN_Z, CABIN_Z)]):
            if z0 - a > 1.0:
                rails(add, f"rail{side}{i}", [(side * x, DECK + 0.3, a), (side * x, DECK + 0.3, z0)], m, every=11.0)
            a = z1
        rails(add, f"rail_stern{side}", [(side * x, DECK + 0.3, -HALF_Z + 1.0), (side * (RAMP_W / 2 + 1.0), DECK + 0.3, -HALF_Z + 1.0)], m,
              first=False)
    return parts


def build_pockets(m):
    """A pocket at each corner: a grating on two brackets off the platform's side, a rail round its three outer sides, and the ring a
    turret's foot stands on."""
    parts = []
    add = parts.append
    for i, z in enumerate(POCKETS):
        for side in (-1, 1):
            n = f"{i}{side}"
            x0, x1 = sorted((side * HALF_X, side * POCKET_X))
            add(box(f"pocket_floor{n}", (x0, DECK - 0.6, z - POCKET_L / 2), (x1, DECK, z + POCKET_L / 2), m["plate"], 0.1))
            for k, dz in enumerate((-POCKET_L / 2 + 1.5, POCKET_L / 2 - 1.5)):
                add(tube(f"pocket_bracket{n}{k}", [(side * (HALF_X - 0.5), BOTTOM + 0.5, z + dz), (side * (POCKET_X - 1.0), DECK - 0.6, z + dz)], 0.4, m["steel"],
                         sides=6))
                add(box(f"pocket_beam{n}{k}", (x0, DECK - 1.4, z + dz - 0.5), (x1, DECK - 0.55, z + dz + 0.5), m["steel"], 0.1))
            out = side * (POCKET_X - 0.8)
            rails(add, f"pocket_rail{n}", [(side * (HALF_X - 1.0), DECK, z - POCKET_L / 2 + 0.8), (out, DECK, z - POCKET_L / 2 + 0.8),
                                           (out, DECK, z + POCKET_L / 2 - 0.8), (side * (HALF_X - 1.0), DECK, z + POCKET_L / 2 - 0.8)], m, every=10.0)
            add(torus(f"pocket_node{n}", (side * NODE_X, DECK + 0.05, z), 2.6, 0.22, m["dark"], axis="y", segments=16))
    return parts


def chair(add, name, feet, m):
    """A chair for one whose feet are at the game point feet, facing ahead: its cushion's top 4.5 over the floor, its middle 1.5 ahead."""
    sx, sy, sz = feet
    add(cylinder(f"{name}_post", (sx, sy + 2.0, sz + 1.5), 0.6, 4.0, m["dark"], axis="y", segments=10, bevel=0.05))
    add(box(name, (sx - 2.4, sy + 3.7, sz - 0.6), (sx + 2.4, sy + 4.5, sz + 3.6), m["leather"], 0.25))
    add(hull(f"{name}_back", [(x, y, z) for x in (sx - 2.4, sx + 2.4) for (y, z) in ((sy + 4.3, sz - 0.4), (sy + 9.5, sz - 1.4), (sy + 4.3, sz - 1.2),
                                                                                    (sy + 9.5, sz - 2.2))], m["leather"], 0.2))


def cabin_wall(add, name, a, b, y0, y1, mat, thick=0.8, out=0.0):
    """A piece of the cabin's wall from the plan point a to b (x, z; its outer face out units outside that line), thick inward, from y0 to y1."""
    (ax, az), (bx, bz) = a, b
    length = math.hypot(bx - ax, bz - az)
    nx, nz = (bz - az) / length, -(bx - ax) / length
    # Inward is toward the cabin's middle.
    if nx * (0 - ax) + nz * (58.0 - az) < 0:
        nx, nz = -nx, -nz
    add(hull(name, [(px - nx * o, y, pz - nz * o) for (px, pz) in (a, b) for o in (out, out - thick) for y in (y0, y1)], mat, 0.08))


def build_cabin(m):
    """The pilot's cabin on the bow: bare window frames all round, its front round as the bow is, a turtle-back roof, a doorway in its
    back onto the deck; the pilot's chair at the wheel, the co-pilot's and the navigator's behind it, a chart table and a locker; the lamp
    on the stem."""
    parts = []
    add = parts.append
    sill, head = DECK + 8.0, DECK + 16.0
    back, shoulder = CABIN_Z + 0.02, SHOULDER_Z
    curve = bow(DECK_X, HALF_Z - 0.3 - shoulder)
    runs = [("back_l", (-DECK_X, back), (-4.5, back), 1), ("back_r", (4.5, back), (DECK_X, back), 1),
            ("side_l", (-DECK_X, back + 0.78), (-DECK_X, shoulder), 1), ("side_r", (DECK_X, back + 0.78), (DECK_X, shoulder), 1)]
    # Round the bow: a window in every piece of its curve, a post at each joint (the sides' last posts are the first and the last).
    runs += [(f"bow{n}", curve[n], curve[n + 1], 0) for n in range(BOW_SEGMENTS)]
    for name, a, b, panes in runs:
        cabin_wall(add, f"cabin_{name}_sill", a, b, DECK, sill, m["grey"])
        cabin_wall(add, f"cabin_{name}_head", a, b, head, CABIN_TOP, m["grey"])
        d = (b[0] - a[0], b[1] - a[1])
        n = math.hypot(*d)
        for i in ([0] if panes == 0 else range(panes + 1)):
            t = i / max(panes, 1)
            c = (a[0] + d[0] * t, a[1] + d[1] * t)
            if panes == 0 and name == "bow0":
                continue
            lo, hi = (c[0] - d[0] / n * 0.5, c[1] - d[1] / n * 0.5), (c[0] + d[0] / n * 0.5, c[1] + d[1] / n * 0.5)
            cabin_wall(add, f"cabin_{name}_post{i}", lo, hi, sill - 0.05, head + 0.05, m["steel"], thick=0.9, out=0.05)
    cabin_wall(add, "cabin_door_head", (-4.5, back), (4.5, back), head, CABIN_TOP, m["grey"])
    for i, x in enumerate((-4.5, 4.5)):
        cabin_wall(add, f"cabin_jamb{i}", (x - 0.5, back), (x + 0.5, back), DECK, head + 0.05, m["steel"], thick=0.9, out=0.05)
    # The roof: its edge a little over the walls, its back rising to a ridge that falls away to the stem.
    edge = [(-DECK_X - 1.0, back - 1.0), (DECK_X + 1.0, back - 1.0)] + bow(DECK_X + 1.0, HALF_Z + 0.7 - shoulder)
    add(hull("cabin_roof", [(x, y, z) for (x, z) in edge for y in (CABIN_TOP - 0.05, CABIN_TOP + 0.5)]
             + [(x, CABIN_TOP + 3.2, z) for (x, z) in [(-11.0, back + 2.0), (11.0, back + 2.0)] + bow(11.0, 6.0, shoulder - 1.0, 6)]
             + [(x, CABIN_TOP + 1.9, z) for (x, z) in bow(17.0, 12.5, shoulder, 8)], m["galv"], 0.3))
    for name, a, b, mat in (("cabin_patch_a", (-DECK_X, 54.5), (-DECK_X, 60.5), "rust"), ("cabin_patch_b", (DECK_X, 54.0), (DECK_X, 60.0), "red")):
        cabin_wall(add, name, a, b, DECK + 1.0, DECK + 7.0, m[mat], thick=0.3, out=0.25)
    for i, feet in enumerate(SEATS):
        chair(add, f"seat{i}", feet, m)
    hub = (0.0, DECK + 8.5, HALF_Z - 4.2)
    add(tube("column", [(0, DECK, HALF_Z - 2.8), hub], 0.4, m["dark"]))
    add(torus("wheel", hub, 2.4, 0.2, m["dark"], axis="z"))
    for i, (dx, dy) in enumerate(((0, 2.3), (2.0, -1.15), (-2.0, -1.15))):
        add(tube(f"spoke{i}", [hub, (dx, hub[1] + dy, hub[2])], 0.1, m["dark"]))
    # The navigator's chart table ahead of his chair, the co-pilot's locker ahead of his.
    add(box("table", (8.0, DECK + 7.0, 61.5), (18.0, DECK + 7.6, 66.0), m["crate"], 0.15))
    for i, (x, z) in enumerate(((9.0, 62.5), (17.0, 62.5), (9.0, 65.0), (17.0, 65.0))):
        add(tube(f"table_leg{i}", [(x, DECK, z), (x, DECK + 7.0, z)], 0.3, m["dark"], sides=6))
    add(box("locker", (-18.0, DECK, 62.0), (-9.0, DECK + 5.0, 66.0), m["galv"], 0.2))
    lx, ly, lz = LAMP
    add(box("lamp_bracket", (lx - 0.5, ly - 0.4, HALF_Z - 0.2), (lx + 0.5, ly + 0.4, lz - 1.6), m["dark"], 0.1))
    headlamp(add, "lamp", LAMP, m, radius=1.6)
    return parts


def ring(add, name, hub, radius, axis, m, stays):
    """A propeller's guard: a round frame about hub across axis ("x" or "z"), on stays from its rim to the game points stays."""
    add(torus(f"{name}_ring", hub, radius, 0.7, m["steel"], axis=axis, segments=24))
    add(torus(f"{name}_band", hub, radius + 0.1, 0.35, m["rust"], axis=axis, segments=24))
    for i, (angle, to) in enumerate(stays):
        off = (0.0, math.cos(angle) * radius, math.sin(angle) * radius) if axis == "x" else (math.sin(angle) * radius, math.cos(angle) * radius, 0.0)
        add(tube(f"{name}_stay{i}", [tuple(h + o for h, o in zip(hub, off)), to], 0.4, m["dark"], sides=6))


def build_drive(m):
    """The engine pod hung under the keel ahead of the stern propeller (its shaft through to the hub, its tank on top, its pipe out to
    EXHAUST_END), that propeller's ring, and the bow propeller's ring with its small motor."""
    parts = []
    add = parts.append
    px, py, pz = PROPELLER
    add(box("pod", (-5.0, py - 5.0, -178.0), (5.0, py + 6.0, -150.0), m["rust"], 0.6))
    add(box("pod_hatch", (-5.3, py - 2.0, -172.0), (5.3, py + 3.0, -158.0), m["plate"], 0.1))
    add(cylinder("pod_nose", (0, py, -147.5), 4.0, 5.0, m["grey"], axis="z", segments=14, bevel=0.5))
    add(cylinder("pod_tank", (0, py + 8.5, -164.0), 2.8, 16.0, m["red"], axis="z", segments=14, bevel=0.3))
    add(tube("pod_shaft", [(0, py, -178.0), (0, py, pz + 1.0)], 0.7, m["dark"]))
    for i, z in enumerate((-174.0, -154.0)):
        for side in (-1, 1):
            add(tube(f"pod_hanger{i}{side}", [(side * 4.0, py + 6.0, z), (side * KEEL_X, KEEL_Y, z)], 0.45, m["steel"], sides=6))
    ex, ey, ez = EXHAUST_END
    add(tube("pipe", [(5.0, py + 3.0, -160.0), (ex + 0.4, ey + 1.2, -164.0), EXHAUST_END], 0.8, m["dark"], sides=10))
    ring(add, "propeller", PROPELLER, PROPELLER_RING, "z", m,
         [(0.0, (0, KEEL_Y, pz)), (0.9, (KEEL_X, KEEL_Y, pz + 14)), (-0.9, (-KEEL_X, KEEL_Y, pz + 14)), (math.pi / 2, (5.0, py, -178.0)),
          (-math.pi / 2, (-5.0, py, -178.0)), (math.pi, (0, py - 5.0, -178.0))])
    tx, ty, tz = THRUSTER
    add(cylinder("thruster_motor", (0, ty, tz), 2.2, 6.0, m["rust"], axis="x", segments=12, bevel=0.3))
    add(tube("thruster_mount", [(0, ty + 2.0, tz), (0, KEEL_Y, tz)], 0.6, m["steel"]))
    ring(add, "thruster", THRUSTER, THRUSTER_RING, "x", m,
         [(0.7, (KEEL_X, KEEL_Y, tz + 8)), (-0.7, (KEEL_X, KEEL_Y, tz - 8)), (0.7, (-KEEL_X, KEEL_Y, tz + 8)), (-0.7, (-KEEL_X, KEEL_Y, tz - 8))])
    return parts


def build_propeller(m, radius, blades, name):
    """A propeller with its hub at the origin, its shaft along z."""
    parts = []
    propeller(parts.append, name, (0.0, 0.0, 0.0), radius, m, blades=blades)
    parts.append(cylinder(f"{name}_spinner", (0, 0, -radius * 0.2), radius * 0.2, radius * 0.5, m["rust"], axis="z", segments=10, bevel=0.3))
    return parts


def across(ob):
    """Turns a joined mesh built along z so that it lies along x."""
    ob.rotation_euler = (0, 0, math.pi / 2)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(rotation=True)
    return ob


def build_ramp(m):
    """The stern ramp, its origin on the hinge line's middle, lying flat along -z: a plate with side beams, chequer plate and cleats on its
    walking face and the hinge knuckle (the game makes it longer to reach the ground)."""
    parts = [box("plate", (-RAMP_W / 2, -1.2, -RAMP_L), (RAMP_W / 2, -0.2, 0), m["plating"], 0.3)]
    add = parts.append
    add(box("tread", (-RAMP_W / 2 + 1.2, -0.25, -RAMP_L + 0.4), (RAMP_W / 2 - 1.2, 0.0, -0.6), m["plate"], 0.05))
    for side in (-1, 1):
        add(box(f"beam{side}", (side * RAMP_W / 2 - 1.0, -2.0, -RAMP_L - 0.1), (side * RAMP_W / 2 + 1.0, 1.0, 0.1), m["steel"], 0.3))
    for i in range(5):
        z = -3 - 4 * i
        add(box(f"cleat{i}", (-RAMP_W / 2 + 1.5, 0, z - 0.4), (RAMP_W / 2 - 1.5, 0.5, z + 0.4), m["steel"], 0.1))
    add(cylinder("hinge", (0, -0.8, 0), 1.0, RAMP_W + 0.2, m["dark"], axis="x", segments=12))
    return parts


def build_cells(m):
    """The side cells: a slim gas cell lashed along each of the bag's flanks."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        centre = (side * (BAG_R + 9.0), BAG[1] - 14.0, 0.0)
        add(loft(f"cell{side}", centre, 12.0, 150.0, m["bag_patch"], sides=12, stations=14))
        for i, z in enumerate(range(-120, 121, 40)):
            r = bag_radius(z, 12.0, 150.0)
            add(torus(f"cell_band{side}{i}", (centre[0], centre[1], z), r + 0.2, 0.5, m["rope"], axis="z", segments=12))
            add(tube(f"cell_lash{side}{i}", [(centre[0], centre[1] + r, z), on_bag(side * 1.05, z, 0.2)], 0.3, m["rope"], sides=6))
            add(tube(f"cell_lash_low{side}{i}", [(centre[0], centre[1] - r, z), on_bag(side * 2.2, z, 0.2)], 0.3, m["rope"], sides=6))
    return parts


def build_armour(m, tier):
    """The armour of tier (armourkit), hung outside the guard rails on the frame's beams: the scrap plates are odd sheets along parts of
    the sides, on the left of the cabin and the right of the stern, and over the outer rails of the front right and the rear left pockets; the armour plates
    run along both sides between the pockets and up to the cabin, round each pocket's three outer sides, across the stern either side of
    the ramp and round the cabin under its windows (the bow's curve in pieces, clear of the lamp)."""
    parts = []
    add = parts.append
    # The plates stand on the beams' tops (y 3.3) outside the posts that carry the platform, up to under the rails' top wire; on the cabin
    # up to under its windows.
    lo, hi, sill = DECK + 0.35, DECK + 9.0, DECK + 7.6
    rail_x, cabin_x = HALF_X - 0.45, DECK_X + 0.25
    if tier == "scrap":
        for side, z0, z1, top in ((1, -44.0, -24.0, hi - 1.0), (1, 2.0, 22.0, hi - 2.5), (-1, -34.0, -8.0, hi - 1.8), (-1, 8.0, 20.0, hi - 0.6),
                                     (-1, -54.0, -42.0, hi - 2.2)):
            ak.panel(add, m, tier, f"side{side}_{int(z0)}", ak.rect("x", side * rail_x, (lo, z0), (top, z1)), "+x" if side > 0 else "-x")
        ak.panel(add, m, tier, "cabin", ak.rect("x", -cabin_x, (DECK + 0.6, 53.0), (sill - 0.4, 61.5)), "-x")
        ak.panel(add, m, tier, "stern", ak.rect("z", -HALF_Z + 0.45, (RAMP_W / 2 + 1.6, lo), (HALF_X - 0.6, hi - 2.0)), "-z")
        ak.panel(add, m, tier, "pocket", ak.rect("x", POCKET_X, (DECK - 1.2, POCKETS[0] - 7.0), (DECK + 6.0, POCKETS[0] + 6.0)), "+x")
        ak.panel(add, m, tier, "pocket_rear", ak.rect("x", -POCKET_X, (DECK - 1.0, POCKETS[1] - 4.0), (DECK + 5.0, POCKETS[1] + 8.5)), "-x")
        return parts
    (a0, a1), (b0, b1) = openings()
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        # Along the side between the pockets' openings and from the front one to the cabin; on the cabin's side.
        for i, (z0, z1, top) in enumerate(((-HALF_Z + 0.6, a0 - 0.05, hi), (a1 + 0.05, b0 - 0.05, hi), (b1 + 0.05, CABIN_Z - 0.1, sill))):
            ak.panel(add, m, tier, f"side{side}{i}", ak.rect("x", side * rail_x, (lo, z0), (top, z1)), out)
        ak.panel(add, m, tier, f"cabin{side}", ak.rect("x", side * cabin_x, (lo, CABIN_Z + 0.2), (sill, SHOULDER_Z - 0.05)), out)
        # Round each pocket: its outer side on the floor's edge, its ends from the platform's side out to that.
        for i, z in enumerate(POCKETS):
            ak.panel(add, m, tier, f"pocket{side}{i}", ak.rect("x", side * POCKET_X, (DECK - 1.4, z - POCKET_L / 2 + 0.05), (hi, z + POCKET_L / 2 - 0.05)), out)
            for k, way in enumerate((-1, 1)):
                x0, x1 = sorted((side * (HALF_X + 0.25), side * (POCKET_X - 0.05)))
                ak.panel(add, m, tier, f"pocket_end{side}{i}{k}", ak.rect("z", z + way * POCKET_L / 2, (x0, DECK - 1.4), (x1, hi)),
                         "+z" if way > 0 else "-z")
        # The stern from the ramp's side out to the corner.
        x0, x1 = sorted((side * (RAMP_W / 2 + 1.6), side * (HALF_X + 0.2)))
        ak.panel(add, m, tier, f"stern{side}", ak.rect("z", -HALF_Z + 0.45, (x0, lo), (x1, hi)), "-z")
    # The cabin's round front under its windows, a piece over each of the bow's just outside its wall; the lamp's bracket at the stem
    # left clear.
    clear = 2.6
    curve = bow(cabin_x, HALF_Z - SHOULDER_Z + 0.3)
    for n, (a, b) in enumerate(zip(curve, curve[1:])):
        if abs(a[0]) < clear and abs(b[0]) < clear:
            continue
        if abs(a[0]) < clear or abs(b[0]) < clear:
            p, q = (a, b) if abs(a[0]) < clear else (b, a)
            k = (abs(q[0]) - clear) / (abs(q[0]) - abs(p[0]))
            p = (q[0] + (p[0] - q[0]) * k, q[1] + (p[1] - q[1]) * k)
            a, b = (p, q) if abs(a[0]) < clear else (q, p)
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - SHOULDER_Z)
        ak.panel(add, m, tier, f"bow{n}", [(a[0], lo, a[1]), (b[0], lo, b[1]), (b[0], sill, b[1]), (a[0], sill, a[1])], (mid[0], 0, mid[1]))
    return parts


def build_fins(m):
    """The tail fins: four canvas plates on tube frames round the bag's tail, the lower one over the stock rudder."""
    parts = []
    add = parts.append
    for i, angle in enumerate((0.0, math.pi / 2, math.pi, -math.pi / 2)):
        s, c = math.sin(angle), math.cos(angle)

        def at(z, out, s=s, c=c):
            r = bag_radius(z) + out
            return (BAG[0] + s * r, BAG[1] + c * r, z)

        low = angle == math.pi
        frame = [at(-150, -1.0), at(-205, 30.0 if not low else 22.0), at(-246, 34.0 if not low else 26.0), at(-240, -1.0)]
        t = (c * 0.3, -s * 0.3)   # across the plate
        add(hull(f"fin{i}", [(x + k * t[0], y + k * t[1], z) for (x, y, z) in frame for k in (-1, 1)], m["canvas"], 0.05))
        add(tube(f"fin_frame{i}", frame + [frame[0]], 0.5, m["dark"], sides=6))
        add(tube(f"fin_rib{i}", [at(-205, -1.0), frame[1]], 0.6, m["dark"], sides=6))
    return parts


def build_engine(m, twin):
    """What a bigger engine shows on the pod: its radiator and air box; with twin, a second engine's block either side as well."""
    py = PROPELLER[1]
    parts = [box("radiator", (-4.4, py - 4.4, -145.2), (4.4, py + 5.4, -143.6), m["galv"], 0.2),
             cylinder("air_box", (0, py - 6.4, -160.0), 2.2, 10.0, m["dark"], axis="z", segments=12, bevel=0.3)]
    if twin:
        for side in (-1, 1):
            x0, x1 = sorted((side * 5.2, side * 9.5))
            parts.append(box(f"block{side}", (x0, py - 4.0, -176.0), (x1, py + 3.5, -153.0), m["rust"], 0.5))
            parts.append(box(f"block_head{side}", (x0 + 0.6, py + 3.5, -174.0), (x1 - 0.6, py + 5.0, -155.0), m["grey"], 0.2))
            parts.append(tube(f"block_pipe{side}", [(side * 9.5, py + 1.0, -158.0), (side * 10.6, py - 1.0, -166.0), (side * 10.8, py - 3.5, -178.0)], 0.7,
                              m["dark"], sides=8))
    return parts


def grime(p):
    """The dirt on the airship (a vertex colour factor, 1 clean): darker toward the ground, soot behind the engine pod and on the bag's
    underside over it."""
    low = 0.74 + 0.26 * max(0.0, min(1.0, (p[1] - GROUND) / 8))
    d = math.sqrt(p[0] ** 2 + (p[1] - 30) ** 2 * 0.4 + (min(max(p[2], -230.0), -165.0) - p[2]) ** 2)
    return low * (0.78 + 0.22 * max(0.0, min(1.0, (d - 4) / 22)))


def figure(n, at, mat):
    """A standing figure of boxes for the preview, its feet at the game point at: 17 tall."""
    x, y, z = at
    return join(f"figure{n}", [box(f"legs{n}", (x - 1.6, y, z - 1.0), (x + 1.6, y + 8.5, z + 1.0), mat, 0.3),
                               box(f"torso{n}", (x - 2.0, y + 8.5, z - 1.2), (x + 2.0, y + 14.5, z + 1.2), mat, 0.4),
                               box(f"head{n}", (x - 1.0, y + 14.8, z - 1.0), (x + 1.0, y + 17.2, z + 1.0), mat, 0.4)])


def placed(ob, at, turn=None):
    c = ob.copy()
    c.data = ob.data
    c.location = B(at)
    if turn:
        c.rotation_euler = turn
    bpy.context.collection.objects.link(c)
    return c


def render_preview(path, groups):
    """EEVEE renders, the tints shown: the stock ship from the front and rear three-quarters, the side, under the bow and the stern, the
    deck with figures on it, the platform with each tier of armour, and the ship with every upgrade (the armour plates)."""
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
    bpy.ops.mesh.primitive_plane_add(size=6000, location=B((0, GROUND, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.clip_end = 8000
    scene.camera = cam
    stock, full, people, scrap, plates = groups["stock"], groups["full"], groups["people"], groups["scrap"], groups["plates"]
    views = (
        ("", (330, 110, 430), (0, 55, 0), 34, stock + people),
        ("-rear", (-330, 120, -440), (0, 55, 0), 34, stock + people),
        ("-side", (-640, 40, 0), (0, 60, 0), 36, stock + people),
        ("-deck", (70, 42, -120), (0, 8, 10), 30, stock + people),
        ("-deck-top", (0, 40.9, -30), (0, 3, -29.9), 14, stock + people),
        ("-cabin", (-40, 22, 20), (0, 10, 66), 30, stock + people),
        ("-prow", (70, 30, 150), (0, 8, 60), 30, stock + people),
        ("-under", (90, -3, 40), (0, 0, 20), 30, stock),
        ("-stern", (-110, 20, -270), (0, 26, -170), 34, stock + people),
        ("-bow", (90, 12, 280), (0, 30, 180), 34, stock + people),
        ("-scrap", (100, 34, 125), (0, 4, 5), 28, scrap + people),
        ("-scrap-rear", (-100, 38, -130), (0, 4, -10), 28, scrap + people),
        ("-plates", (100, 34, 125), (0, 4, 5), 28, plates + people),
        ("-plates-rear", (-100, 38, -130), (0, 4, -10), 28, plates + people),
        ("-full", (330, 110, 430), (0, 55, 0), 34, full + people),
        ("-full-rear", (-300, 150, -460), (0, 60, -60), 34, full + people),
        ("-full-deck", (-95, 30, -40), (0, 8, 10), 30, full + people),
    )
    everything = set(stock + full + people + scrap + plates)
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
    prefix = "MadBeepCicada"
    m = materials()
    m["bag"] = tiled_material("Bag", "Tiling_Cloth_diffuse.dds", 16, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.8, 0.76, 0.62))
    m["bag_patch"] = tiled_material("BagPatch", "Tiling_Cloth_diffuse.dds", 9, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.62, 0.55, 0.4))
    m["bag_dark"] = tiled_material("BagDark", "Tiling_Cloth_diffuse.dds", 12, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.56, 0.53, 0.44))
    m.update(ak.materials())
    used = []

    def write(name, parts, dirt=grime):
        ob = join(name, parts, angle=50)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cicada_{name}.mesh"), dirt))
        return ob

    body = write("body", build_bag(m) + build_keel(m) + build_platform(m) + build_fence(m) + build_pockets(m) + build_cabin(m) + build_drive(m))
    ramp = write("ramp", build_ramp(m), None)
    prop = write("propeller", build_propeller(m, PROPELLER_R, 3, "propeller"), None)
    thruster = write("thruster", [across(join("thruster_z", build_propeller(m, THRUSTER_R, 3, "thruster")))], None)
    thruster_big = write("thruster_big", [across(join("thruster_big_z", build_propeller(m, THRUSTER_R + 0.6, 5, "thruster_big")))], None)
    cells = write("cells", build_cells(m))
    scrap = write("armour_scrap", build_armour(m, "scrap"))
    plates = write("armour_plates", build_armour(m, "plates"))
    fins = write("fins", build_fins(m))
    truck = write("engine_big", build_engine(m, False))
    twin = write("engine_second", build_engine(m, True))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cicada.material"), prefix, list(dict.fromkeys(used)), OUT_DIR)

    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, DECK, -HALF_Z), (math.pi / 2, 0, 0)), placed(prop, PROPELLER), placed(thruster, THRUSTER)])

    if PREVIEW:
        show_tints(m)
        skin = bpy.data.materials.new("figure")
        skin.use_nodes = True
        skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
        skin["tint"] = (1.0, 1.0, 1.0)
        people = [figure(i, at, skin) for i, at in enumerate(((8, DECK, -20), (-10, DECK, 10), (31, DECK, POCKETS[0] - 4), (-31, DECK, POCKETS[1] + 4),
                                                              (60, GROUND, -40)))]
        people += [figure(10 + i, (x, y, z + 1.5), skin) for i, (x, y, z) in enumerate(SEATS)]
        # The ramp raised at the stern, as it flies: up about its hinge.
        up = placed(ramp, (0, DECK, -HALF_Z), (math.pi / 2, 0, 0))
        shown = [body, up, placed(prop, PROPELLER)]
        groups = {"stock": shown + [placed(thruster, THRUSTER)],
                  "full": shown + [placed(thruster_big, THRUSTER), cells, plates, fins, twin],
                  "scrap": shown + [placed(thruster, THRUSTER), scrap], "plates": shown + [placed(thruster, THRUSTER), plates],
                  "people": people}
        for ob in (ramp, prop, thruster, thruster_big, truck):
            bpy.data.objects.remove(ob)
        render_preview(PREVIEW, groups)


main()
