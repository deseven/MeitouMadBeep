"""Builds the Cod in Blender (headless) and writes the game meshes: a 9 m plank sampan, a common workhorse. Upswept square ends, an arched
straw-mat canopy on posts amidships over a thwart for two, a helmsman's deck at the stern with a scrap engine on a pivot driving a long
shaft over the transom (a long-tail), a lantern on a bamboo pole and a timber windlass for the grapnel at the bow, a sculling oar lashed
along the side.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_cod.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes madbeep_cod_body.mesh,
the attachments' madbeep_cod_seats.mesh (two thwarts ahead of the canopy), madbeep_cod_cargo.mesh (crates, sacks and baskets under a net) and
madbeep_cod_turret.mesh (a pedestal and its gunner's stool), the armour's madbeep_cod_armour_scrap.mesh and madbeep_cod_armour_plates.mesh
(armourkit's tiers), the long-tail's madbeep_cod_tail.mesh (the engine on its post with its shaft and tiller, its origin on the post,
PIVOT) and madbeep_cod.material. The screw is the fitted item's mesh (build_propellers.py), drawn turning on the shaft's end (SCREW) and swung
with the long-tail; --preview also renders it swung hard over each way (-helm-*). The grapnel is build_anchors.py's mesh drawn at
ANCHOR_SCALE, drawn by the game in its roller (anchor(): its hawse and stowed pose, printed); --preview renders it there (-anchor).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 24 by 8
by 90, floating 3.5 deep, so the water is at y -0.5 (the floor is over it with a full load too, or the water would show inside). The floor's
top is at FLOOR; whoever sits has their feet on it and their seat's top at SEAT_TOP: the helmsman on the stern deck's edge (HELM_Z), two on
the thwart under the canopy (THWART_Z), the attachment's on its thwarts (ROWS) or its stool (GUNNER_Z, the turret's foot at TURRET).
MadBeepMod's seats are 4.5 under and 1.5 behind those.
"""
import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anchorkit  # noqa: E402
import armourkit as ak  # noqa: E402
from blendkit import (OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, torus, tube,
                      write_tiled_materials)
from boatkit import Hull, bench, crate, ease, export_part, fitted_screw, lantern, materials, render, render_helm, render_setup, show_tints, taken, views

STERN, BOW, BOTTOM, WATER = -45.0, 45.0, -4.0, -0.5
FLOOR, SEAT_TOP = 0.6, 5.1
# The stern deck (the helmsman sits on its front edge) and the bow deck.
STERN_DECK_Z, BOW_DECK, BOW_DECK_Z = -28.0, 6.5, 30.0
HELM_Z, THWART_Z, ROWS, SEAT_X = -29.5, -12.0, (15.0, 23.0), 4.5
# The canopy: its ends, its posts' x, its eaves and how high its arch rises over them.
CANOPY_BACK, CANOPY_FRONT, POST_X, EAVE, RISE = -20.0, 8.0, 10.3, 14.5, 4.5
# The turret attachment: the stool's middle, and the turret's foot on the pedestal.
GUNNER_Z, TURRET = 21.5, (0.0, 8.9, 16.5)
# The lantern's middle, on the bow pole: MadBeepMod's light.
LAMP = (0.0, 13.4, 43.2)
# The exhaust's end over the engine, pointing up and back (0, 1, -1): MadBeepMod's outlet.
EXHAUST_END = (3.2, 18.4, -41.8)
# The engine's pivot on the stern deck (MadBeepMod's long-tail part swings about the upright through it).
PIVOT = (0.0, 9.6, -40.0)
# The long shaft from the engine's back down into the water, the screw's hub on its line just past its end and its blades' length (the stock
# small one's: MadBeepMod's screw slot), and how far the shaft dips aft (radians).
SHAFT_START, SHAFT_END = (0.0, PIVOT[1] + 1.6, PIVOT[2] - 3.4), (0.0, -3.0, STERN - 19.0)
SHAFT_RAKE = math.atan2(SHAFT_START[1] - SHAFT_END[1], SHAFT_START[2] - SHAFT_END[2])
SCREW, SCREW_RADIUS = (0.0, SHAFT_END[1] - 0.2 * math.sin(SHAFT_RAKE), SHAFT_END[2] - 0.2 * math.cos(SHAFT_RAKE)), 1.5
# The share of the rudder's angle the long-tail swings by: its tiller swings across the helmsman's front (MadBeepMod's).
TAIL_SHARE = 0.6
# The grapnel (anchorkit's, ANCHOR_SCALE) on the port side of the bow, clear of the lantern's pole and the mooring bitt: its rope from a
# timber windlass on the bow deck (WINCH, the drum's middle) over a roller on a bracket on the bow's top (ROLLER, its radius), the grapnel
# stowed in the roller, its shank over it and its tines out past the bow (anchorkit.over_roller), held in by the rope.
ANCHOR_SCALE, ANCHOR_X = 1.4, 3.0
WINCH, DRUM_R, ROLLER, ROLLER_R = (ANCHOR_X, 9.3, 36.5), 0.5, (ANCHOR_X, 10.95, 45.3), 0.55

HULL = Hull(
    STERN, BOW,
    beam=lambda z: 12.0 - 5.0 * ease((-z - 5) / 40) - 7.0 * ease((z + 5) / 50),
    bottom=lambda z: BOTTOM + 4.5 * ease((-z - 14) / 31) + 6.5 * ease((z - 12) / 33),
    sheer=lambda z: 5.5 + 4.0 * ease(-z / 45) + 5.0 * ease(z / 45),
    flat=0.7, thick=0.6, stations=31)


def build_body(m):
    parts = []
    add = parts.append
    add(HULL.shell("hull", m["hull"], m["wood"]))
    add(HULL.transom("transom", STERN, m["hull"], thick=0.8))
    add(HULL.transom("bow", BOW, m["hull"], thick=0.8))
    parts.extend(HULL.boards("floor", STERN_DECK_Z, BOW_DECK_Z, FLOOR, m["deck"]))
    parts.extend(HULL.boards("stern_deck", STERN + 0.8, STERN_DECK_Z, SEAT_TOP, m["deck"]))
    parts.extend(HULL.boards("bow_deck", BOW_DECK_Z, BOW - 0.8, BOW_DECK, m["deck"]))
    # Each a little under its deck, past the floor boards' end.
    for name, za, zb, top in (("stern_bulkhead", STERN_DECK_Z - 0.05, STERN_DECK_Z + 0.4, SEAT_TOP),
                              ("bow_bulkhead", BOW_DECK_Z - 0.4, BOW_DECK_Z + 0.05, BOW_DECK)):
        w = HULL.half(za, FLOOR) - 0.3
        add(box(name, (-w, FLOOR - 0.3, za), (w, top - 0.3, zb), m["post"], 0.05))
    for side in (-1, 1):
        add(HULL.rail(f"strake{side}", m["post"], 0.4, side=side, lift=-0.2, inset=-0.2))
        # The eye painted either side of the bow.
        x = side * (HULL.side(39.0, 6.5) + 0.05)
        add(cylinder(f"eye{side}", (x, 6.5, 39.0), 1.5, 0.25, m["mat"], axis="x", segments=14, bevel=0.03))
        add(cylinder(f"pupil{side}", (x + side * 0.1, 6.5, 39.3), 0.6, 0.25, m["dark"], axis="x", segments=10, bevel=0.03))
    add(HULL.plate("patch_r", 1, -8.0, 4.0, -2.4, 2.0, m["rust"]))
    add(HULL.plate("patch_l", -1, 14.0, 22.0, -1.0, 3.0, m["red"]))
    add(HULL.plate("patch_l2", -1, -34.0, -27.0, 0.0, 4.0, m["rust"]))
    canopy(m, add)
    midships(m, add)
    stern(m, add)
    bow(m, add)
    return parts


def arch(x):
    """The canopy's height at x."""
    return EAVE + RISE * math.cos(math.pi / 2 * min(1.0, abs(x) / (POST_X + 1.4)))


def canopy(m, add):
    """The arched canopy amidships: posts from the floor, eave beams, bamboo ribs and purlins, the straw mat over them and poles lashed on
    top to hold it down."""
    edge = POST_X + 1.4
    zs = (CANOPY_BACK, (CANOPY_BACK + CANOPY_FRONT) / 2, CANOPY_FRONT)
    xs = [edge * (i / 6 - 1) for i in range(13)]
    for i, z in enumerate(zs):
        for side in (-1, 1):
            add(tube(f"post{i}{side}", [(side * POST_X, FLOOR, z), (side * POST_X, arch(POST_X), z)], 0.38, m["post"]))
        add(tube(f"rib{i}", [(x, arch(x) - 0.25, z) for x in xs], 0.28, m["bamboo"]))
    for side in (-1, 1):
        add(tube(f"eave{side}", [(side * POST_X, arch(POST_X) - 0.3, CANOPY_BACK - 1.0), (side * POST_X, arch(POST_X) - 0.3, CANOPY_FRONT + 1.0)],
                 0.3, m["bamboo"]))
        add(tube(f"rail{side}", [(side * POST_X, 9.5, CANOPY_BACK), (side * POST_X, 9.5, CANOPY_FRONT)], 0.22, m["bamboo"]))
    for i, (xa, xb) in enumerate(zip(xs, xs[1:])):
        pts = [(x, arch(x) + dy, z) for x in (xa, xb) for dy in (0.0, 0.3) for z in (CANOPY_BACK - 1.5, CANOPY_FRONT + 1.5)]
        add(hull(f"mat{i}", pts, m["mat"], 0.03))
    for i, x in enumerate((-8.0, -3.0, 3.0, 8.0)):
        add(tube(f"batten{i}", [(x, arch(x) + 0.5, CANOPY_BACK - 2.2), (x, arch(x) + 0.5, CANOPY_FRONT + 2.2)], 0.2, m["bamboo"]))


def midships(m, add):
    """Under the canopy: the thwart for two, and what the boat carries of its own (baskets, a crate, a sack) at the canopy's front."""
    w = HULL.half(THWART_Z, SEAT_TOP) - 0.4
    bench(add, "thwart", -w, w, SEAT_TOP, THWART_Z, FLOOR, m)
    for i, x in enumerate((-SEAT_X, SEAT_X)):
        add(box(f"pad{i}", (x - 2.2, SEAT_TOP - 0.05, THWART_Z - 1.6), (x + 2.2, SEAT_TOP + 0.2, THWART_Z + 1.6), m["mat"], 0.08))
    for i, (x, z, r, h) in enumerate(((-7.0, 3.0, 1.9, 3.0), (-6.4, -1.4, 1.5, 2.4), (7.2, 4.2, 1.7, 2.6))):
        add(cylinder(f"basket{i}", (x, FLOOR + h / 2, z), r, h, m["mat"], axis="y", segments=12, bevel=0.2))
        add(torus(f"basket_rim{i}", (x, FLOOR + h, z), r, 0.14, m["bamboo"], axis="y", segments=12))
    crate(add, "box", (4.6, FLOOR, -3.4), (8.8, 3.6, 1.2), m["crate"], m["post"])
    add(box("sack", (-3.0, FLOOR, 3.0), (2.4, 2.0, 6.6), m["canvas"], 0.7))
    # The sculling oar lashed along the right gunwale.
    oar = [(HULL.beam(z) + 0.9, HULL.sheer(z) + 0.3, z) for z in (-34.0, -20.0, -4.0, 12.0)]
    add(tube("oar", oar, 0.22, m["bamboo"]))
    (x0, y0, z0), (x1, y1, z1) = oar[0], oar[1]
    add(hull("oar_blade", [(x, y0 + dy, z) for x in (x0 - 0.12, x0 + 0.12) for (dy, z) in ((-0.9, z0 - 9.0), (0.9, z0 - 9.0), (-0.3, z0), (0.3, z0))],
             m["post"], 0.03))
    for i, z in enumerate((-20.0, 12.0)):
        add(torus(f"oar_lash{i}", (HULL.beam(z) + 0.9, HULL.sheer(z) + 0.3, z), 0.4, 0.1, m["rope"], axis="z", segments=10))


def stern(m, add):
    """The helmsman's deck: the engine on its pivot post with the long shaft over the transom down to the screw, the tiller forward to the
    helmsman's hand, the exhaust turned up and back to EXHAUST_END, a fuel drum; the helmsman's mat on the deck's edge. All on the post
    is the long-tail (tail_*), a part of its own that swings about the post's upright through PIVOT; the screw is the fitted item, drawn turning
    by MadBeepMod on the shaft's end (SCREW, its shaft dipping SHAFT_RAKE aft) and swung with it."""
    add(box("helm_mat", (-2.6, SEAT_TOP - 0.05, HELM_Z - 2.0), (2.6, SEAT_TOP + 0.2, HELM_Z + 1.4), m["mat"], 0.08))
    px, py, pz = PIVOT
    add(tube("pivot", [(0, SEAT_TOP + 0.1, pz), PIVOT], 0.55, m["dark"]))
    add(box("pivot_foot", (-1.6, SEAT_TOP, pz - 1.6), (1.6, SEAT_TOP + 0.4, pz + 1.6), m["steel"], 0.08))
    add(box("tail_cradle", (-1.4, py, pz - 3.6), (1.4, py + 0.5, pz + 3.6), m["steel"], 0.08))
    add(box("tail_block", (-2.0, py + 0.5, pz - 3.4), (2.0, py + 4.3, pz + 3.2), m["rust"], 0.3))
    add(box("tail_head", (-1.6, py + 4.2, pz - 2.8), (1.6, py + 5.2, pz + 2.6), m["steel"], 0.2))
    add(cylinder("tail_flywheel", (0, py + 2.2, pz + 3.6), 1.9, 0.7, m["steel"], axis="z", segments=18, bevel=0.1))
    add(box("tail_tank", (-1.5, py + 5.2, pz - 0.6), (1.5, py + 6.6, pz + 2.4), m["red"], 0.3))
    ex, ey, ez = EXHAUST_END
    add(tube("tail_exhaust", [(2.0, py + 3.4, pz - 1.0), (ex, py + 3.4, pz - 1.0), (ex, ey - 1.2, ez + 1.2), EXHAUST_END], 0.34, m["dark"]))
    add(cylinder("tail_muffler", (ex, py + 6.0, pz - 1.0), 0.65, 2.6, m["rust"], axis="y", segments=10, bevel=0.1))
    # The shaft in its tube, from the engine's back over the transom down into the water.
    add(tube("tail_shaft", [SHAFT_START, SHAFT_END], 0.3, m["steel"]))
    add(tube("tail_stay", [(0, py + 0.2, pz - 3.4), (0, 2.6, STERN - 10.0), (0, 1.3, STERN - 12.0)], 0.14, m["dark"]))
    add(hull("tail_skeg", [(x, y, z) for x in (-0.08, 0.08) for (y, z) in ((-3.0, STERN - 16.0), (-5.2, STERN - 18.6), (-5.0, STERN - 20.0),
                                                                         (-3.3, STERN - 18.8))], m["dark"], 0.02))
    add(tube("tail_tiller", [(-1.2, py + 3.0, pz + 3.2), (-3.4, py + 1.4, HELM_Z + 0.6), (-3.4, py + 1.4, HELM_Z + 3.0)], 0.16, m["steel"]))
    add(cylinder("tail_grip", (-3.4, py + 1.4, HELM_Z + 3.4), 0.26, 1.6, m["rope"], axis="z", segments=8, bevel=0.03))
    add(cylinder("drum", (4.4, SEAT_TOP + 2.0, -35.0), 1.5, 4.0, m["rust"], axis="y", segments=14, bevel=0.15))
    # The fuel hose from the drum to the engine's tank over the post.
    add(tube("fuel_line", [(4.4, SEAT_TOP + 4.0, -35.6), (3.2, py + 5.0, -37.0), (0.4, py + 6.0, pz + 0.8)], 0.09, m["dark"]))
    for i in range(3):
        add(torus(f"coil{i}", (-4.6, SEAT_TOP + 0.2 + 0.32 * i, -36.5), 1.5 - 0.1 * i, 0.18, m["rope"], axis="y", segments=14))


def anchor():
    """The grapnel stowed in its roller: its hawse, its turn and its ring's place (anchorkit.over_roller)."""
    return anchorkit.over_roller(ANCHOR_X, ROLLER, ROLLER_R, 2.4, math.radians(6), ANCHOR_SCALE)


def anchor_gear(m, add):
    """The grapnel's gear: a windlass of two timber posts on the bow deck with a wooden drum between them, its rope wound on, an iron crank and
    a pawl; a roller between two iron cheeks on a strap over the bow's top; and the rope from the drum to the stowed grapnel's ring."""
    x, y, z = WINCH
    rope = anchorkit.ROPE_RADIUS * ANCHOR_SCALE
    for k, side in enumerate((-1, 1)):
        px = x + side * 1.05
        add(box(f"windlass_post{k}", (px - 0.3, BOW_DECK - 0.2, z - 0.45), (px + 0.3, y + 1.0, z + 0.45), m["post"], 0.08))
        add(tube(f"windlass_knee{k}", [(px, BOW_DECK, z - 1.6), (px, y - 0.6, z - 0.4)], 0.16, m["post"], sides=6))
    add(box("windlass_sill", (x - 1.5, BOW_DECK - 0.1, z - 0.6), (x + 1.5, BOW_DECK + 0.25, z + 0.6), m["post"], 0.05))
    add(cylinder("windlass_drum", WINCH, DRUM_R, 1.55, m["post"], axis="x", segments=12, bevel=0.05))
    add(cylinder("windlass_axle", WINCH, 0.14, 3.3, m["dark"], axis="x", segments=8, bevel=0.02))
    anchorkit.rope_drum(add, "windlass_rope", WINCH, DRUM_R, 1.3, m["rope"], rope=rope)
    add(tube("windlass_crank", [(x + 1.45, y, z), (x + 1.55, y + 1.2, z - 0.3), (x + 2.1, y + 1.2, z - 0.3)], 0.09, m["dark"], sides=6))
    add(cylinder("windlass_grip", (x + 2.15, y + 1.2, z - 0.3), 0.15, 0.7, m["post"], axis="x", segments=8, bevel=0.03))
    add(cylinder("windlass_ratchet", (x - 1.45, y, z), 0.6, 0.14, m["rust"], axis="x", segments=10, bevel=0.0))
    add(tube("windlass_pawl", [(x - 1.5, y + 1.0, z - 0.35), (x - 1.5, y + 0.55, z - 0.05)], 0.07, m["dark"], sides=6))
    rx, ry, rz = ROLLER
    top = HULL.sheer(BOW - 0.8) - 0.08
    add(box("roller_strap", (rx - 0.7, top - 0.05, BOW - 1.2), (rx + 0.7, top + 0.15, BOW + 0.15), m["rust"], 0.03))
    add(box("roller_strap_face", (rx - 0.7, top - 2.4, BOW - 0.05), (rx + 0.7, top, BOW + 0.15), m["rust"], 0.03))
    for k, side in enumerate((-1, 1)):
        add(cylinder(f"roller_bolt{k}", (rx + side * 0.4, top - 1.8, BOW + 0.17), 0.12, 0.12, m["dark"], axis="z", segments=6, bevel=0.0))
        add(hull(f"roller_cheek{k}", [(rx + side * 0.55 + dx, yy, zz) for dx in (-0.08, 0.08) for yy, zz in ((top + 0.02, BOW - 1.1),
                 (top + 0.02, rz + 0.4), (ry - 0.7, rz + 0.6), (ry + 0.95, rz + 0.3), (ry + 0.8, BOW - 0.7))], m["dark"], 0.02))
    add(cylinder("roller", ROLLER, ROLLER_R, 1.05, m["post"], axis="x", segments=12, bevel=0.06))
    add(cylinder("roller_pin", ROLLER, 0.13, 1.6, m["dark"], axis="x", segments=8, bevel=0.02))
    _, turn, ring = anchor()
    tied = Vector(ring) + turn @ Vector((0.0, -0.28 * ANCHOR_SCALE, 0.0))
    add(tube("anchor_rope", [(x, y + DRUM_R + 4 * rope, z + 0.1), tuple(tied)], rope, m["rope"]))


def bow(m, add):
    """The bow deck: the lantern on a bamboo pole leaning ahead, a mooring post with a coil of line by it, the grapnel's gear."""
    lx, ly, lz = LAMP
    add(tube("pole", [(0, BOW_DECK, 38.0), (0, ly + 2.2, lz - 2.4), (0, ly + 2.8, lz + 0.2)], 0.24, m["bamboo"]))
    add(tube("pole_stay", [(0, BOW_DECK, 34.5), (0, ly - 1.0, lz - 3.4)], 0.12, m["bamboo"]))
    add(tube("lamp_hang", [(0, ly + 2.75, lz), (0, ly + 1.7, lz)], 0.05, m["dark"]))
    lantern(add, "lamp", LAMP, m, radius=1.0, height=2.2)
    add(tube("bitt", [(-2.6, BOW_DECK, 41.5), (-2.6, BOW_DECK + 2.0, 41.5)], 0.4, m["post"]))
    add(tube("bitt_bar", [(-3.6, BOW_DECK + 1.4, 41.5), (-1.6, BOW_DECK + 1.4, 41.5)], 0.2, m["post"]))
    for i in range(2):
        add(torus(f"mooring_line{i}", (-3.2, BOW_DECK + 0.2 + 0.3 * i, 37.0), 1.2, 0.16, m["rope"], axis="y", segments=12))
    anchor_gear(m, add)


def build_seats(m):
    """The attachment's two thwarts between the canopy and the bow deck, a mat for each of their four riders."""
    parts = []
    add = parts.append
    for r, z in enumerate(ROWS):
        w = HULL.half(z, SEAT_TOP) - 0.4
        bench(add, f"row{r}", -w, w, SEAT_TOP, z, FLOOR, m)
        for i, x in enumerate((-SEAT_X + 0.5, SEAT_X - 0.5)):
            add(box(f"row{r}_pad{i}", (x - 2.0, SEAT_TOP - 0.05, z - 1.6), (x + 2.0, SEAT_TOP + 0.2, z + 1.6), m["mat"], 0.08))
    return parts


def build_cargo(m):
    """The attachment's cargo between the canopy and the bow deck: crates in two layers, sacks and baskets, under a rope net."""
    parts = []
    add = parts.append
    crate(add, "crate_a", (-7.6, FLOOR, 11.0), (-0.6, 4.6, 18.4), m["crate"], m["post"])
    crate(add, "crate_b", (0.4, FLOOR, 11.4), (7.4, 4.2, 17.6), m["crate"], m["dark"])
    crate(add, "crate_c", (-6.4, FLOOR, 19.4), (0.2, 4.0, 25.6), m["crate"], m["steel"])
    crate(add, "crate_d", (-5.0, 4.6, 12.0), (1.6, 8.0, 17.6), m["crate"], m["post"])
    add(box("sack_a", (1.2, FLOOR, 18.6), (6.6, 2.4, 22.4), m["canvas"], 0.8))
    add(box("sack_b", (1.6, 2.2, 19.0), (6.2, 4.4, 22.0), m["mat"], 0.8))
    add(box("sack_c", (1.0, FLOOR, 23.2), (5.6, 2.2, 26.6), m["canvas"], 0.8))
    add(cylinder("basket", (-2.6, FLOOR + 1.5, 27.6), 1.6, 3.0, m["mat"], axis="y", segments=12, bevel=0.2))
    add(box("bundle", (2.4, 4.2, 12.0), (7.0, 6.2, 17.0), m["canvas"], 0.8))
    for i, z in enumerate((13.4, 16.4)):
        add(tube(f"lash{i}", [(-8.0, FLOOR, z), (-7.8, 4.8, z), (-5.2, 4.9, z), (-5.1, 8.15, z), (1.7, 8.15, z), (2.2, 6.4, z), (7.2, 6.3, z),
                              (7.7, 4.0, z), (7.8, FLOOR, z)], 0.11, m["rope"]))
    add(tube("lash_c", [(-6.7, FLOOR, 22.4), (-6.6, 4.15, 22.4), (0.4, 4.15, 22.4), (1.4, 4.5, 20.6), (6.4, 4.5, 20.6), (6.9, FLOOR, 20.6)],
             0.11, m["rope"]))
    return parts


def build_turret(m):
    """The attachment's turret pedestal ahead of the canopy (the turret's foot on its ring at TURRET), braced to the floor, the gunner's
    stool ahead of it and a scrap plate across the bow deck's edge."""
    parts = []
    add = parts.append
    tx, ty, tz = TURRET
    add(box("base", (-3.0, FLOOR, tz - 3.0), (3.0, FLOOR + 0.5, tz + 3.0), m["plate"], 0.08))
    add(cylinder("column", (0, (FLOOR + ty) / 2, tz), 1.3, ty - FLOOR - 0.4, m["rust"], axis="y", segments=12, bevel=0.1))
    add(cylinder("ring", (0, ty - 0.25, tz), 2.2, 0.5, m["steel"], axis="y", segments=16, bevel=0.1))
    for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        add(tube(f"brace{i}", [(dx * 2.6, FLOOR + 0.4, tz + dz * 2.6), (dx * 0.9, ty - 1.6, tz + dz * 0.9)], 0.2, m["dark"]))
    add(cylinder("stool_leg", (0, (FLOOR + SEAT_TOP) / 2, GUNNER_Z), 0.4, SEAT_TOP - FLOOR - 0.4, m["dark"], axis="y", segments=10, bevel=0.05))
    add(cylinder("stool", (0, SEAT_TOP - 0.3, GUNNER_Z), 1.8, 0.6, m["leather"], axis="y", segments=14, bevel=0.2))
    add(box("stool_foot", (-1.6, FLOOR, GUNNER_Z - 1.6), (1.6, FLOOR + 0.3, GUNNER_Z + 1.6), m["steel"], 0.06))
    for i, x in enumerate((-5.2, 5.2)):
        add(box(f"ammo{i}", (x - 1.4, FLOOR, tz + 1.0), (x + 1.4, FLOOR + 2.2, tz + 5.0), m["red"] if i else m["paint"], 0.1))
    w = HULL.half(BOW_DECK_Z, BOW_DECK + 2) - 0.2
    add(box("shield", (-w, BOW_DECK - 0.5, BOW_DECK_Z - 0.2), (w, BOW_DECK + 3.4, BOW_DECK_Z + 0.2), m["rust"], 0.08))
    return parts


def side_panel(add, m, tier, name, side, za, zb, ya, below, level=False):
    """A plate on the planking's outside on side (1 or -1) from za to zb, from ya up to below under the sheer (level: its top level, below
    the sheer's lowest there). The planking curves both ways: the plate's plane is fitted to it over the area and moved out until it only
    touches it, so short plates stand at most about 2 cm off it."""
    def top(z):
        return min(HULL.sheer(za), HULL.sheer(zb)) - below if level else HULL.sheer(z) - below
    pts = np.array([(1.0, y, z) for z in np.linspace(za, zb, 9) for y in np.linspace(ya, top(z), 9)])
    xs = np.array([HULL.side(z, y) for _, y, z in pts])
    c, *_ = np.linalg.lstsq(pts, xs, rcond=None)
    c[0] += (xs - pts @ c).max()
    outline = [(side * (c[0] + c[1] * y + c[2] * z), y, z) for z, y in ((za, ya), (zb, ya), (zb, top(zb)), (za, top(za)))]
    ak.panel(add, m, tier, name, outline, "+x" if side > 0 else "-x")


def bulwark(add, m, tier, name, side, za, zb, rise):
    """A plate standing on the gunwale's top on side from za to zb, let into it and rising rise over the sheer; its back over the planking's
    inside, inboard of the strake and the oar."""
    def at(z, y):
        # The chord between the ends: the gunwale curves in plan.
        k = (z - za) / (zb - za)
        return (side * ((HULL.beam(za) * (1 - k) + HULL.beam(zb) * k) - 0.62), y, z)
    outline = [at(za, HULL.sheer(za) - 0.25), at(zb, HULL.sheer(zb) - 0.25), at(zb, HULL.sheer(zb) + rise), at(za, HULL.sheer(za) + rise)]
    ak.panel(add, m, tier, name, outline, "+x" if side > 0 else "-x")


def build_armour(m, tier):
    """The armour of tier (armourkit), all of it outboard, the floor left clear: the scrap plates are a few sheets on the sides above the water line
    and a low wall on the gunwale beside the helmsman (the tiller's side, a short one on the other); the armour plates are a row of
    panels along both sides from the stern deck to the bow deck and walls on both gunwales the length of the stern deck."""
    parts = []
    add = parts.append
    if tier == "scrap":
        # Level tops and narrow pieces of wall: overlapping scrap sheets cut by one slanted edge would share its plane.
        for name, side, za, zb in (("side_l", -1, -25.0, -13.0), ("side_l2", -1, 3.0, 13.0), ("side_r", 1, -17.0, -5.0),
                                   ("side_r_fore", 1, 12.0, 22.0)):
            side_panel(add, m, tier, name, side, za, zb, 0.8, 0.9, level=True)
        for name, side, za, zb in (("bulwark_l", -1, -37.0, -27.0), ("bulwark_r", 1, -34.0, -28.8)):
            n = round((zb - za) / 2.5)
            for i in range(n):
                a, b = za + (zb - za) * i / n, za + (zb - za) * (i + 1) / n
                bulwark(add, m, tier, f"{name}{i}", side, a + 0.05, b - 0.05, 3.0)
        return parts
    edges = np.linspace(-38.0, 30.0, 9)
    for side in (-1, 1):
        for i, (za, zb) in enumerate(zip(edges, edges[1:])):
            side_panel(add, m, tier, f"side{side}_{i}", side, za + 0.06, zb - 0.06, 0.8, 0.8)
        for i, (za, zb) in enumerate(((-43.5, -37.5), (-37.4, -31.4), (-31.3, -25.3))):
            bulwark(add, m, tier, f"bulwark{side}_{i}", side, za, zb, 3.5)
    return parts


def grime(p):
    """The dirt on the boat (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.7 + 0.3 * max(0.0, min(1.0, (p[1] - WATER + 0.5) / 3))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepCod"
    m = materials()
    m.update(ak.materials())
    used, objects = [], {}
    extras = ("seats", "cargo", "turret")
    tiers = ("scrap", "plates")
    body = build_body(m)
    tail = join("tail", taken(body, "tail_"))
    bake_vertex_ao(tail)
    used += export_part(tail, prefix, os.path.join(OUT_DIR, "madbeep_cod_tail.mesh"), PIVOT, grime)
    for name, parts in (("body", body), ("seats", build_seats(m)), ("cargo", build_cargo(m)), ("turret", build_turret(m)),
                        *((f"armour_{tier}", build_armour(m, tier)) for tier in tiers)):
        ob = objects[name] = join(name, parts)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cod_{name}.mesh"), grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cod.material"), prefix, used, OUT_DIR)
    hawse, turn, ring = anchor()
    anchorkit.report("Cod", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)

    if PICTURE:
        picture([objects["body"], tail], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        for name in (*extras, *(f"armour_{tier}" for tier in tiers)):
            objects[name].hide_render = True
        render(cam, PREVIEW, views(2.4), target=(0, 4, 0))
        for name in extras:
            objects[name].hide_render = False
            render(cam, PREVIEW, [(f"-{name}", (30, 40, 62))], target=(0, 4, 16))
            objects[name].hide_render = True
        # Each armour tier alone.
        for tier in tiers:
            objects[f"armour_{tier}"].hide_render = False
            render(cam, PREVIEW.replace(".png", f"-{tier}.png"), views(2.4), target=(0, 4, 0))
            objects[f"armour_{tier}"].hide_render = True
        _, turn, ring = anchor()
        grapnel = anchorkit.show_stowed("grapnel", anchorkit.materials(), turn, ring, ANCHOR_SCALE)
        render(cam, PREVIEW, [("-anchor", (22, 20, 62)), ("-anchor-deck", (-8, 22, 26))], target=(3, 9, 41))
        grapnel.hide_render = True
        # The long-tail swung by the helm as MadBeepMod swings it (MadBeepMod.CodSwing of the rudder's angle).
        screw = fitted_screw("stock", SCREW, SCREW_RADIUS, SHAFT_RAKE)
        render_helm(cam, PREVIEW, [(tail, tail.matrix_world.copy(), PIVOT, None), (screw, screw.matrix_world.copy(), PIVOT, None)],
                    (40, 30, -95), (0, 2, -50), hard=35.0 * TAIL_SHARE)


main()
