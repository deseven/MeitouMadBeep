"""Builds the Dugong in Blender (headless) and writes the game meshes: a 12 by 40 m carrier barge, loosely after the first aircraft
carriers (a collier with a deck built over it). A low steel pontoon hull with raked ends, on it a lattice of columns and braces carrying a
wide plank deck; five armoured gun pockets hanging off each side; at the stern a tall tower with the wheelhouse on top under a tiered roof,
a stack at each of its back corners; at the bow a long ramp stowed under the deck behind a gate (their own meshes).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_dugong.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes madbeep_dugong_body.mesh,
madbeep_dugong_ramp.mesh, madbeep_dugong_gate.mesh, the armour's madbeep_dugong_armour_scrap.mesh and madbeep_dugong_armour_plates.mesh
(armourkit's two lighter tiers) and madbeep_dugong.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 120 by
32 by 400, floating 16 deep, so the water is at y 0 and the deck's top at y 16 (DECK). The deck people walk on is x +-DECK_X, z +-196; a
pocket hangs off it at each POCKET_Z either side, out to POCKET_OUT, POCKET_HALF either way along z. The tower's box is x +-15, y 16..60,
z -198..-172, the wheelhouse's floor at CABIN (the helmsman's chair there, its middle at z HELM_Z). The ramp is hinged at (0, RAMP_Y, 200),
RAMP_W wide and RAMP_L long, lying along -z from its hinge in its own mesh (the game turns it round to the bow); the gate stands on the
hinge line, GATE_H high.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, torus, tube,
                      write_tiled_materials)
from boatkit import Hull, crate, ease, fender, house, materials, propeller, rails, render, render_setup, show_tints, sidelight, views, white_light
import armourkit as ak  # noqa: E402

HALF_X, HALF_Z, BOTTOM, WATER = 60.0, 200.0, -16.0, 0.0
HULL_TOP, DECK, DECK_X = 6.0, 16.0, 54.0
POCKET_Z, POCKET_OUT, POCKET_HALF = (-150.0, -90.0, -30.0, 30.0, 90.0), 70.0, 15.0
TOWER = (-15.0, 15.0, -198.0, -172.0)
CABIN, HELM_Z = 40.0, -183.5
RAMP_W, RAMP_L, RAMP_Y = 90.0, 140.0, 15.2
GATE_H, GATE_T = 11.8, 2.0
# The columns' rows across and their stations along the hull.
COLUMN_X, COLUMN_Z = (-50.0, -17.0, 17.0, 50.0), tuple(-180.0 + 40.0 * i for i in range(10))
# The stacks' tops at the tower's back corners (+-x), pointing up and back (0, 1, -0.3): MadBeepMod's outlets.
EXHAUST_END = (12.0, 72.0, -198.6)
# The sidelights' lenses on the gallery rail's fore outer posts (+-x: red to port, +x; green to starboard): MadBeepMod's navigation lights
# stand just outside them.
SIDELIGHT = (19.6, CABIN + 10.0, -167.4)
# The white lights' lenses on the centre line: the masthead light on the roof's finial, shining ahead, and the stern light on the deck behind
# the tower, shining astern: MadBeepMod's navigation lights stand just ahead of and astern of them.
MASTHEAD, STERN_LIGHT = (0.0, 73.0, -183.5), (0.0, DECK + 3.0, -199.2)

HULL = Hull(
    -HALF_Z, HALF_Z,
    beam=lambda z: HALF_X - 6.0 * ease((z - 150) / 50) - 4.0 * ease((-z - 170) / 30),
    bottom=lambda z: BOTTOM + 14.0 * ease((z - 140) / 60) + 8.0 * ease((-z - 170) / 30),
    sheer=lambda z: HULL_TOP,
    flat=0.92, thick=1.0, stations=41)


def build_body(m):
    parts = []
    add = parts.append
    add(HULL.shell("hull", m["plating"], m["grey"], m["steel"]))
    add(HULL.transom("transom", -HALF_Z, m["plating"], thick=1.2))
    add(HULL.transom("bow", HALF_Z, m["plating"], thick=1.2))
    parts.extend(HULL.boards("pontoon", -HALF_Z + 1.2, HALF_Z - 1.2, HULL_TOP - 0.5, m["galv"], thick=0.8))
    hull_fittings(m, add)
    lattice(m, add)
    deck(m, add)
    pockets(m, add)
    tower(m, add)
    return parts


def hull_fittings(m, add):
    """On the hull: a rubbing strake, scrap plates, old tyres for fenders, the rudders and the two screws; on the pontoon's top under the
    deck, the engine's house under the tower and a few drums and crates."""
    for side in (-1, 1):
        add(tube(f"strake{side}", [(side * (HULL.side(z, 3.0) + 0.4), 3.0, z) for z in HULL.zs()], 0.7, m["steel"]))
        for i, z in enumerate((-160.0, -100.0, -40.0, 20.0, 80.0, 140.0)):
            fender(add, f"fender{side}{i}", (side * (HULL.side(z, 2.0) + 2.0), 2.0, z + 12.0 * side), m, radius=3.2)
        add(tube(f"shaft{side}", [(side * 24.0, -12.0, -150.0), (side * 24.0, -12.6, -186.0)], 0.7, m["dark"]))
        propeller(add, f"screw{side}", (side * 24.0, -12.6, -187.0), 5.0, m, blades=4)
        add(box(f"rudder{side}", (side * 24.0 - 0.4, -17.0, -197.0), (side * 24.0 + 0.4, -6.0, -190.5), m["dark"], 0.15))
    for name, side, z0, z1, y0, y1, mat in (("patch_a", 1, -120.0, -92.0, -6.0, 4.0, "rust"), ("patch_b", 1, 40.0, 62.0, -3.0, 5.0, "red"),
                                            ("patch_c", -1, -60.0, -36.0, -5.0, 4.5, "red"), ("patch_d", -1, 96.0, 124.0, -2.0, 5.0, "rust"),
                                            ("patch_e", -1, -170.0, -150.0, -1.0, 5.0, "galv"), ("patch_f", 1, 120.0, 140.0, -1.0, 5.0, "galv")):
        add(HULL.plate(name, side, z0, z1, y0, y1, m[mat], proud=0.35))
    add(box("engine_house", (-22.0, HULL_TOP - 0.55, -196.1), (22.0, DECK - 1.0, -150.0), m["grey"], 0.3))
    for i, (x, z) in enumerate(((-36.0, -120.0), (-30.0, -114.0), (34.0, -60.0), (-34.0, 60.0), (30.0, 100.0), (36.0, 104.0))):
        add(cylinder(f"drum{i}", (x, HULL_TOP + 4.0, z), 3.0, 9.0, m["red"] if i % 2 else m["rust"], axis="y", segments=12, bevel=0.3))
    crate(add, "crate_a", (26.0, HULL_TOP - 0.5, -8.0), (40.0, HULL_TOP + 7.0, 8.0), m["crate"], m["dark"])
    crate(add, "crate_b", (-40.0, HULL_TOP - 0.5, -20.0), (-28.0, HULL_TOP + 6.0, -6.0), m["crate"], m["post"])


def lattice(m, add):
    """The structure that carries the deck: columns in four rows, a girder across at each station and along each row, and crossed braces
    between the columns of the outer rows."""
    lo, hi = HULL_TOP - 0.5, 12.0
    for i, z in enumerate(COLUMN_Z):
        for k, x in enumerate(COLUMN_X):
            add(tube(f"column{i}_{k}", [(x, lo, z), (x, hi, z)], 1.0, m["steel"]))
        add(box(f"cross{i}", (-56.0, hi, z - 1.0), (56.0, hi + 1.4, z + 1.0), m["rust"], 0.15))
    for k, x in enumerate(COLUMN_X):
        add(box(f"girder{k}", (x - 0.9, hi + 0.1, -HALF_Z + 4.0), (x + 0.9, hi + 1.5, HALF_Z - 4.0), m["steel"], 0.15))
    for side in (-1, 1):
        x = side * 50.0
        for i, (za, zb) in enumerate(zip(COLUMN_Z, COLUMN_Z[1:])):
            add(tube(f"brace_a{side}{i}", [(x, lo + 0.5, za), (x, hi - 0.3, zb)], 0.45, m["dark"], sides=6))
            add(tube(f"brace_b{side}{i}", [(x, hi - 0.3, za), (x, lo + 0.5, zb)], 0.45, m["dark"], sides=6))
        # Short posts up from the girders to the deck's edge beam.
        for i, z in enumerate(COLUMN_Z):
            add(tube(f"knee{side}{i}", [(x, hi + 1.2, z), (side * 57.0, RAMP_Y - 0.4, z)], 0.5, m["steel"], sides=6))


def deck(m, add):
    """The plank deck over everything, its steel edge beams, the rails along its sides between the pockets and across its ends (the bow's
    open across the ramp's width, where the gate stands), and lane stripes of steel strip."""
    add(box("planks", (-58.0, RAMP_Y, -HALF_Z), (58.0, DECK, HALF_Z), m["deck"], 0.1))
    for side in (-1, 1):
        a, b = sorted((side * 57.2, side * 58.6))
        add(box(f"edge{side}", (a, RAMP_Y - 1.2, -HALF_Z - 0.1), (b, DECK + 0.3, HALF_Z + 0.1), m["steel"], 0.15))
        ends = [-HALF_Z + 1.0] + [z + s * POCKET_HALF for z in POCKET_Z for s in (-1, 1)] + [HALF_Z - 1.0]
        for i in range(0, len(ends), 2):
            rails(add, f"rail{side}{i}", [(side * 57.4, DECK, ends[i]), (side * 57.4, DECK, ends[i + 1])], m, height=10.0, every=12.0)
        rails(add, f"bow_rail{side}", [(side * (RAMP_W / 2 + 0.6), DECK, HALF_Z - 1.0), (side * 57.4, DECK, HALF_Z - 1.0)], m, height=10.0,
              every=6.0, last=False)
        rails(add, f"stern_rail{side}", [(side * 16.0, DECK, -HALF_Z + 1.0), (side * 57.4, DECK, -HALF_Z + 1.0)], m, height=10.0, every=10.0, last=False)
        for i, z in enumerate(range(-140, 181, 40)):
            add(box(f"stripe{side}{i}", (side * 20.0 - 0.6, DECK - 0.05, z - 9.0), (side * 20.0 + 0.6, DECK + 0.08, z + 9.0), m["paint"], 0.02))
    # The slot the ramp slides out of, under the planks at the bow.
    add(box("slot", (-RAMP_W / 2 - 1.5, RAMP_Y - 3.0, HALF_Z - 0.1), (RAMP_W / 2 + 1.5, RAMP_Y - 0.1, HALF_Z + 0.4), m["dark"], 0.1))


def pockets(m, add):
    """The gun pockets hanging off the deck's sides: a slab level with the deck on two brackets down to the hull, armour plates round its
    three outer sides, lower than a turret's barrel."""
    for side in (-1, 1):
        for i, z in enumerate(POCKET_Z):
            a, b = sorted((side * 58.0, side * POCKET_OUT))
            add(box(f"pocket{side}{i}", (a, DECK - 4.0, z - POCKET_HALF), (b, DECK, z + POCKET_HALF), m["grey"], 0.2))
            add(box(f"pocket_floor{side}{i}", (a + 0.4, DECK - 0.05, z - POCKET_HALF + 0.4), (b - 0.4, DECK + 0.12, z + POCKET_HALF - 0.4), m["plate"],
                    0.03))
            outer = side * POCKET_OUT
            o0, o1 = sorted((outer - side * 1.5, outer))
            add(box(f"armour_out{side}{i}", (o0, DECK, z - POCKET_HALF), (o1, DECK + 7.0, z + POCKET_HALF), m["rust"] if i % 2 else m["grey"], 0.15))
            for k, s in enumerate((-1, 1)):
                z0, z1 = sorted((z + s * POCKET_HALF, z + s * (POCKET_HALF - 1.5)))
                e0, e1 = sorted((side * 58.0, outer - side * 1.5))   # up to the outer plate's inside
                add(box(f"armour_end{side}{i}{k}", (e0, DECK, z0), (e1, DECK + 7.0, z1), m["grey"], 0.15))
                add(tube(f"bracket{side}{i}{k}", [(side * (POCKET_OUT - 2.0), DECK - 3.8, z + s * 10.0), (side * (HULL.beam(z) - 0.3), 3.0, z + s * 10.0)],
                         0.6, m["steel"], sides=6))


def tower(m, add):
    """The tower at the stern: a plated base with a door onto the deck and a ladder up its front, the wheelhouse on top (bare window frames,
    the wheel and the helmsman's chair) in a railed gallery with a sidelight at each fore corner, a tiered roof with upturned corners and
    a finial carrying the masthead light, a mast, the stern light on the deck behind it, and a stack up each back corner to EXHAUST_END."""
    x0, x1, z0, z1 = TOWER
    add(box("tower_base", (x0, DECK, z0), (x1, CABIN - 0.4, z1), m["grey"], 0.3))
    add(box("tower_door", (-3.0, DECK, z1 - 0.1), (3.0, DECK + 16.0, z1 + 0.2), m["galv"], 0.08))
    for side in (-1, 1):
        add(tube(f"ladder{side}", [(8.0 + side * 1.6, DECK, z1 + 0.8), (8.0 + side * 1.6, CABIN + 1.0, z1 + 0.8)], 0.2, m["steel"], sides=6))
        add(box(f"tower_patch{side}", (min(side * x1, side * (x1 + 0.3)), DECK + 6.0 + 4.0 * side, z0 + 5.0),
                (max(side * x1, side * (x1 + 0.3)), DECK + 18.0 + 4.0 * side, z0 + 17.0), m["rust"] if side > 0 else m["red"], 0.05))
    for i in range(12):
        add(tube(f"rung{i}", [(6.4, DECK + 2.0 + 2.0 * i, z1 + 0.8), (9.6, DECK + 2.0 + 2.0 * i, z1 + 0.8)], 0.14, m["steel"], sides=6))
    # A gallery round the wheelhouse.
    add(box("gallery", (x0 - 5.0, CABIN - 0.8, z0 - 2.0), (x1 + 5.0, CABIN, z1 + 5.0), m["plate"], 0.1))
    ring = [(x0 - 4.6, CABIN, z0 - 1.6), (x0 - 4.6, CABIN, z1 + 4.6), (x1 + 4.6, CABIN, z1 + 4.6), (x1 + 4.6, CABIN, z0 - 1.6)]
    rails(add, "gallery_rail", ring, m, height=8.0, every=9.0)
    for side in (-1, 1):
        sidelight(add, f"sidelight{side}", (side * SIDELIGHT[0], SIDELIGHT[1], SIDELIGHT[2]), side, m, CABIN + 8.0)
    top = CABIN + 18.5
    house(add, "wheelhouse", x0, x1, z0, z1, CABIN, CABIN + 8.4, CABIN + 15.4, top, 3, 2, m["grey"], m["galv"], door=(-3.0, 3.0), overhang=0.6)
    hub = (0.0, CABIN + 8.6, z1 - 4.6)
    add(box("helm_stand", (-1.2, CABIN, z1 - 4.4), (1.2, CABIN + 7.6, z1 - 2.6), m["rust"], 0.2))
    add(torus("wheel", hub, 2.8, 0.24, m["post"], axis="z"))
    for i in range(2):
        a = math.pi / 4 + math.pi / 2 * i
        add(tube(f"spoke{i}", [(-math.cos(a) * 3.3, hub[1] - math.sin(a) * 3.3, hub[2]), (math.cos(a) * 3.3, hub[1] + math.sin(a) * 3.3, hub[2])],
                 0.11, m["post"]))
    add(cylinder("chair_post", (0, CABIN + 2.0, HELM_Z), 0.5, 4.0, m["dark"], axis="y", segments=10, bevel=0.05))
    add(box("chair_seat", (-2.4, CABIN + 3.7, HELM_Z - 2.2), (2.4, CABIN + 4.5, HELM_Z + 2.2), m["leather"], 0.25))
    add(hull("chair_back", [(x, y, z) for x in (-2.4, 2.4) for (y, z) in ((CABIN + 4.3, HELM_Z - 2.0), (CABIN + 9.7, HELM_Z - 3.0),
                                                                        (CABIN + 4.3, HELM_Z - 2.8), (CABIN + 9.7, HELM_Z - 3.8))], m["leather"], 0.2))
    # The roof: two tiers, each a shallow pyramid on eaves turned up at the corners.
    tier(add, "roof_low", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 14.0, z1 - z0 + 14.0, top + 0.7, 5.0, m["red"], m["post"])
    tier(add, "roof_high", (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 - 6.0, z1 - z0 - 6.0, top + 6.6, 5.0, m["red"], m["post"])
    peak = top + 11.6
    add(tube("finial", [(0, peak, (z0 + z1) / 2), (0, peak + 5.0, (z0 + z1) / 2)], 0.35, m["steel"]))
    add(cylinder("finial_ball", (0, peak + 5.4, (z0 + z1) / 2), 0.9, 1.2, m["steel"], axis="y", segments=10, bevel=0.3))
    white_light(add, "masthead", MASTHEAD, 1, m)
    white_light(add, "stern_light", STERN_LIGHT, -1, m, stand=DECK)
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        add(tube(f"stack{side}", [(side * ex, DECK - 2.0, z0 - 1.6), (side * ex, ey - 2.2, z0 - 1.6), (side * ex, ey, ez)], 2.2, m["dark"], sides=14))
        add(cylinder(f"stack_band{side}", (side * ex, CABIN + 12.0, z0 - 1.6), 2.5, 1.4, m["steel"], axis="y", segments=14, bevel=0.1))
        add(tube(f"stack_clamp{side}", [(side * ex, CABIN + 2.0, z0 - 1.0), (side * ex, CABIN + 2.0, z0 + 0.4)], 0.4, m["steel"], sides=6))


def tier(add, name, cx, cz, width, depth, y, rise, mat, trim):
    """One tier of the roof: a pyramid of rise over a width by depth rectangle at y, a ridge pole down each hip that runs on past the corner
    and turns up."""
    hw, hd = width / 2, depth / 2
    corners = [(cx + sx * hw, y, cz + sz * hd) for sx in (-1, 1) for sz in (-1, 1)]
    add(hull(f"{name}_slab", corners + [(x, y + 0.6, z) for x, _, z in corners] + [(cx, y + rise, cz - hd * 0.25), (cx, y + rise, cz + hd * 0.25)],
             mat, 0.1))
    for i, (x, _, z) in enumerate(corners):
        sx, sz = (1 if x > cx else -1), (1 if z > cz else -1)
        add(tube(f"{name}_hip{i}", [(cx, y + rise + 0.2, cz + sz * hd * 0.25), (x, y + 0.8, z), (x + sx * 2.0, y + 1.6, z + sz * 2.0),
                                    (x + sx * 3.2, y + 3.4, z + sz * 3.2)], 0.45, trim, sides=6))
    add(tube(f"{name}_ridge", [(cx, y + rise + 0.2, cz - hd * 0.25), (cx, y + rise + 0.2, cz + hd * 0.25)], 0.5, trim, sides=6))


def build_ramp(m):
    """The ramp's plate, its origin on its inner end's middle, lying flat along -z, RAMP_L long (drawn at its own length): a plate with side
    beams, chequer plate and cleats on its walking face, a roller at the hinge."""
    parts = [box("plate", (-RAMP_W / 2, -1.5, -RAMP_L), (RAMP_W / 2, -0.2, 0), m["plating"], 0.3)]
    add = parts.append
    add(box("tread", (-RAMP_W / 2 + 1.4, -0.25, -RAMP_L + 0.5), (RAMP_W / 2 - 1.4, 0.0, -0.8), m["plate"], 0.05))
    for side in (-1, 1):
        add(box(f"beam{side}", (side * RAMP_W / 2 - 1.2, -2.5, -RAMP_L - 0.1), (side * RAMP_W / 2 + 1.2, 0.6, 0.1), m["steel"], 0.3))
    for i in range(int((RAMP_L - 6) // 8) + 1):
        z = -4 - 8 * i
        add(box(f"cleat{i}", (-RAMP_W / 2 + 1.5, 0, z - 0.5), (RAMP_W / 2 - 1.5, 0.5, z + 0.5), m["steel"], 0.1))
    add(cylinder("roller", (0, -1.0, -0.6), 1.0, RAMP_W - 3, m["dark"], axis="x", segments=12))
    return parts


def build_gate(m):
    """The gate, its origin on the middle of its foot: a framed sheet GATE_H high across the ramp's width."""
    half = RAMP_W / 2
    parts = [box("gate_sheet", (-half + 0.6, 0.6, -0.35), (half - 0.6, GATE_H - 0.6, 0.35), m["red"], 0.1)]
    add = parts.append
    add(box("gate_top", (-half, GATE_H - 0.9, -GATE_T / 2), (half, GATE_H, GATE_T / 2), m["steel"], 0.15))
    add(box("gate_bottom", (-half, 0, -GATE_T / 2), (half, 0.9, GATE_T / 2), m["steel"], 0.15))
    for i in range(9):
        x = -half + 1.0 + i * (RAMP_W - 2.0) / 8
        add(box(f"gate_post{i}", (x - 0.6, 0.9, -GATE_T / 2), (x + 0.6, GATE_H - 0.9, GATE_T / 2), m["steel"], 0.15))
    return parts


def curtain(add, m, tier, name, side, z0, z1, top):
    """A plate of tier closing the lattice on side (1 or -1) from z0 to z1: from the hull's gunwale up to top, leaning in to the deck's edge
    beam (at 14, under it)."""
    x0, x1 = HULL.beam(0.0), 58.65
    xt = x0 + (x1 - x0) * (top - HULL_TOP - 0.05) / (14.0 - HULL_TOP - 0.05)
    outline = [(side * x0, HULL_TOP + 0.05, z0), (side * x0, HULL_TOP + 0.05, z1), (side * xt, top, z1), (side * xt, top, z0)]
    ak.panel(add, m, tier, name, outline, "+x" if side > 0 else "-x", seams=0)


def build_armour(m, tier):
    """The armour of tier (armourkit), clear of the deck, the bow's ramp and gate, the gun pockets (the turrets' places), the tower's
    door, ladder and stacks: the scrap plates are odd sheets over the lattice's open sides in a few bays between the pockets, over the
    tower's sides' lower part and the wheelhouse's front up to half its windows; the armour plates close the lattice's sides between the
    pockets along the whole straight of the hull, cover the tower's base all round but its door, ladder and stacks, and the
    wheelhouse's sides, front and back (a slit over each window)."""
    parts = []
    add = parts.append
    x0, x1, z0, z1 = TOWER
    mid = (CABIN + 8.4 + CABIN + 15.4) / 2
    top = CABIN + 17.5
    if tier == "scrap":
        for side, bays in ((1, (-120.0, 0.0, 120.0)), (-1, (-60.0, 0.0, 60.0))):
            for i, c in enumerate(bays):
                curtain(add, m, tier, f"bay{side}{i}", side, c - 14.0, c + 14.0, 13.6)
        for side in (-1, 1):
            ak.panel(add, m, tier, f"tower{side}", ak.rect("x", side * x1, (DECK + 0.1, z0 + 1.0), (DECK + 12.0 + 3.0 * side, z1 - 1.5)),
                     "+x" if side > 0 else "-x")
        ak.panel(add, m, tier, "house_front", ak.rect("z", z1, (-13.6, CABIN + 1.3), (13.6, mid)), "+z")
        return parts
    # The lattice's sides between the pockets, from the stern's taper to the bow's (under a pocket its own floor and plates stand over it).
    for side in (-1, 1):
        ends = [-170.0] + [z + s * (POCKET_HALF + 0.1) for z in POCKET_Z for s in (-1, 1)] + [150.0]
        for i in range(0, len(ends), 2):
            curtain(add, m, tier, f"curtain{side}{i // 2}", side, ends[i], ends[i + 1], 14.0)
    # The tower's base: its sides; its front either side of the door and beside the ladder; its back between the stacks.
    for side in (-1, 1):
        x, out = side * x1, "+x" if side > 0 else "-x"
        ak.panel(add, m, tier, f"base{side}", ak.rect("x", x, (DECK + 0.1, z0 + 0.4), (CABIN - 0.9, z1 - 0.4)), out, seams=0)
        ak.panel(add, m, tier, f"wheelhouse{side}", ak.rect("x", x, (CABIN + 0.1, z0 + 0.4), (top, z1 - 0.4)), out,
                 slit=((x, mid, (z0 + z1) / 2), 8.0), seams=0)
    for i, (a, b) in enumerate(((-14.6, -3.7), (3.7, 5.9), (10.2, 14.6))):
        ak.panel(add, m, tier, f"base_front{i}", ak.rect("z", z1, (a, DECK + 0.1), (b, CABIN - 0.9)), "+z", seams=0)
    for i, (a, b) in enumerate(((-9.4, -3.7), (3.7, 9.4))):
        ak.panel(add, m, tier, f"base_back{i}", ak.rect("z", z0, (a, DECK + 0.1), (b, CABIN - 0.9)), "-z", seams=0)
        ak.panel(add, m, tier, f"wheelhouse_back{i}", ak.rect("z", z0, (a, CABIN + 0.1), (b, top)), "-z", slit=(((a + b) / 2, mid, z0), 2.6), seams=0)
    # The wheelhouse's front over the ladder's top: a panel and a slit to each of its three windows.
    for i, (a, b) in enumerate(((-14.6, -5.05), (-4.95, 4.95), (5.05, 14.6))):
        ak.panel(add, m, tier, f"wheelhouse_front{i}", ak.rect("z", z1, (a, CABIN + 1.3), (b, top)), "+z", slit=(((a + b) / 2, mid, z1), 4.0), seams=0)
    return parts


def grime(p):
    """The dirt on the barge (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.66 + 0.34 * max(0.0, min(1.0, (p[1] - WATER + 1) / 7))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepDugong"
    m = materials()
    m.update(ak.materials())
    body = join("body", build_body(m))
    ramp = join("ramp", build_ramp(m))
    gate = join("gate", build_gate(m))
    armour = {tier: join(f"armour_{tier}", build_armour(m, tier)) for tier in ("scrap", "plates")}
    used = []
    for ob, name, dirt in ((body, "body", grime), (ramp, "ramp", None), (gate, "gate", None), (armour["scrap"], "armour_scrap", grime),
                           (armour["plates"], "armour_plates", grime)):
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_dugong_{name}.mesh"), dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_dugong.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, RAMP_Y, HALF_Z - RAMP_L), (0, 0, math.pi)), placed(gate, (0, RAMP_Y, HALF_Z + GATE_T / 2))])

    if PREVIEW:
        show_tints(m)
        # The ramp stowed under the deck (turned round to the bow), the gate up across the bow.
        ramp.location = B((0, RAMP_Y, HALF_Z - RAMP_L))
        ramp.rotation_euler = (0, 0, math.pi)
        gate.location = B((0, RAMP_Y, HALF_Z + GATE_T / 2))
        cam = render_setup(WATER, size=12000)
        # Bare, then with each tier of armour.
        for label, shown in (("", None), ("-scrap", "scrap"), ("-plates", "plates")):
            for tier, ob in armour.items():
                ob.hide_render = tier != shown
            render(cam, PREVIEW, [(label + s, eye) for s, eye in views(10.0)], target=(0, 20, 0))
            render(cam, PREVIEW, [(label + "-tower", (-90, 110, -90))], target=(0, 45, -185))


main()
