"""Builds the Pelican in Blender (headless) and writes the game meshes: a flat-bottomed 4.4 by 13 m landing craft after the D-day LCVP,
patched together from scrap plating. A hull with a raked forefoot, a plank well deck between high ribbed sides, the coxswain's open armoured
station across the stern under a canvas awning (vision slits, the engine's hatch and its stack beside it), a lamp on each bow post, old tyres
for fenders, a bow ramp (its own mesh, drawn turned about the hinge), and astern the kedge anchor's winch and roller (the anchor is its own
mesh, build_anchors.py's, drawn hanging from the roller by the game).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_pelican.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes madbeep_pelican_body.mesh,
madbeep_pelican_ramp.mesh, the armour's madbeep_pelican_armour_scrap.mesh and madbeep_pelican_armour_plates.mesh (armourkit's scrap and plates
tiers), the rudder's madbeep_pelican_rudder.mesh (its origin on its stock, RUDDER) and madbeep_pelican.material. The screw is the fitted item's
mesh (build_propellers.py), drawn turning on the shaft's end (SCREW); --preview also renders the rudder hard over each way and the screw
(-helm-*).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the hull box is 44 by
14 by 130, floating 9 deep, so the water is at y 2; the deck at y 7 inside the sides, x +-19, z +-62; the station's box spans x -20..20,
y 7..27, z -63..-47 (the coxswain sits in it); the ramp is hinged at (0, 7, 65), 30 wide and 22 long, lying along -z from its hinge in its
own mesh (the game turns it round to the bow).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, torus, tube,
                      write_tiled_materials)
from boatkit import export_part, fender, fitted_screw, headlamp, materials, render, render_helm, render_setup, show_tints, taken, views
import anchorkit  # noqa: E402
import armourkit as ak  # noqa: E402

HALF_X, HALF_Z, DECK, BOTTOM, WATER = 22.0, 65.0, 7.0, -7.0, 2.0
SIDE_IN, SIDE_TOP = 19.0, 23.0
STATION = ((-20.0, DECK, -63.0), (20.0, 27.0, -47.0))
# The station's walls' top (the coxswain looks over it) and the awning over it.
WALL_TOP, AWNING = 21.0, 31.0
RAMP_W, RAMP_L = 30.0, 22.0
# The bow posts' lamps (+-x, y, z of their glass): MadBeepMod's lights.
LAMP = (20.5, 29.0, 64.4)
# The ribs' outer face and the fenders' middles along the sides (the right side's 3 ahead, the left's 3 astern).
RIB_OUT, FENDERS = HALF_X + 0.6, (-36.0, 4.0, 40.0)
# The stack's end at the station's right back corner, pointing up and back (0, 1, -0.6): MadBeepMod's outlet.
EXHAUST_END = (16.0, 38.0, -62.4)
# The screw's hub and its blades' length (the stock large one's: MadBeepMod's screw slot), and the rudder's stock a quarter of its chord behind
# its leading edge, at the blade's top (MadBeepMod's rudder part turns about it).
SCREW, SCREW_RADIUS, RUDDER = (0.0, BOTTOM - 1.7, -HALF_Z + 2.0), 2.3, (0.0, BOTTOM + 0.6, -HALF_Z + 0.2)
# The kedge anchor (anchorkit's light one, ANCHOR_SCALE) astern, as the landing craft carried theirs to haul off a beach (the bow is the
# ramp's): its chain from a winch on the transom's top (WINCH) over a roller on a bracket out over the stern (ROLLER, its radius), the anchor
# hanging from it upright, its flukes across the stern clear of the transom's armour. HAWSE is where the chain leaves the roller downward,
# ANCHOR_AT the stowed shackle's place under it (the turn is none: the anchor's own axes are the craft's).
ANCHOR_SCALE, ANCHOR_X = 0.75, -12.0
WINCH, ROLLER, ROLLER_R = (ANCHOR_X, 24.4, -63.9), (ANCHOR_X, 24.4, -66.7), 0.85
HAWSE = (ANCHOR_X, ROLLER[1], ROLLER[2] - ROLLER_R)
ANCHOR_AT = (ANCHOR_X, ROLLER[1] - 1.0, HAWSE[2])


def build_hull(m):
    """The hull: a flat bottom rising to the bow in a raked forefoot under the ramp, a rubbing strake, the plank deck, skegs and the screw."""
    lo, hi = BOTTOM, DECK - 0.4
    points = [(x, lo, z) for x in (-HALF_X + 1, HALF_X - 1) for z in (-HALF_Z + 2, HALF_Z - 16)]
    points += [(x, hi, z) for x in (-HALF_X, HALF_X) for z in (-HALF_Z, HALF_Z)]
    parts = [hull("hull", points, m["plating"], 0.5)]
    add = parts.append
    add(box("deck", (-SIDE_IN, DECK - 0.6, -HALF_Z + 2), (SIDE_IN, DECK, HALF_Z - 1), m["deck"], 0.1))
    for i, z in enumerate((-30.0, 0.0, 30.0)):
        add(box(f"deck_strip{i}", (-SIDE_IN, DECK - 0.05, z - 0.6), (SIDE_IN, DECK + 0.12, z + 0.6), m["steel"], 0.04))
    for side in (-1, 1):
        add(tube(f"strake{side}", [(side * (HALF_X + 0.4), 3.5, -HALF_Z), (side * (HALF_X + 0.4), 3.5, HALF_Z - 7)], 0.7, m["steel"]))
        add(box(f"skeg{side}", (side * 8 - 0.6, BOTTOM - 2.5, -HALF_Z + 2), (side * 8 + 0.6, BOTTOM, -HALF_Z + 30), m["dark"], 0.2))
    # The screw is the fitted item, drawn turning by MadBeepMod on the shaft's end; the rudder a part of its own turning on its stock, which
    # goes up into the raked stern.
    x, y, z = SCREW
    add(tube("shaft", [(0, BOTTOM + 0.5, -HALF_Z + 14), (x, y + 0.1, z + 0.4)], 0.35, m["dark"]))
    add(box("rudder", (-0.25, BOTTOM - 4.2, -HALF_Z - 1.6), (0.25, BOTTOM + 0.6, -HALF_Z + 0.8), m["dark"], 0.1))
    x, y, z = RUDDER
    add(tube("rudder_stock", [(x, y - 0.4, z), (x, DECK, z)], 0.35, m["dark"]))
    return parts


def build_sides(m):
    """The high sides along both flanks and across the stern, ribbed outside, with scrap plates over their holes and old tyres hung on them;
    the bow posts either side of the ramp, a lamp on each."""
    parts = []
    add = parts.append
    lx, ly, lz = LAMP
    for side in (-1, 1):
        x0, x1 = sorted((side * SIDE_IN, side * HALF_X))
        add(box(f"side{side}", (x0, DECK - 0.5, -HALF_Z), (x1, SIDE_TOP, HALF_Z), m["plating"], 0.4))
        add(box(f"cap{side}", (x0 - 0.3, SIDE_TOP, -HALF_Z), (x1 + 0.3, SIDE_TOP + 0.8, HALF_Z), m["steel"], 0.2))
        for i in range(8):   # not over the raked forefoot
            z = -HALF_Z + 8 + 14.5 * i
            add(box(f"rib{side}{i}", (side * HALF_X - 0.6, BOTTOM + 3, z - 0.7), (side * HALF_X + 0.6, SIDE_TOP, z + 0.7), m["steel"], 0.2))
        # The post stands a little proud of the side it ends.
        bx0, bx1 = sorted((side * RAMP_W / 2, side * (HALF_X + 0.1)))
        add(box(f"bow{side}", (bx0, DECK - 0.45, HALF_Z - 3), (bx1, SIDE_TOP + 4, HALF_Z + 0.1), m["plating"], 0.4))
        add(tube(f"lamp_stalk{side}", [(side * lx, SIDE_TOP + 4, HALF_Z - 1.5), (side * lx, ly, HALF_Z - 1.5)], 0.3, m["dark"]))
        headlamp(add, f"lamp{side}", (side * lx, ly, lz), m, radius=1.3)
        for i, z in enumerate(FENDERS):
            fender(add, f"fender{side}{i}", (side * (HALF_X + 1.6), 6.0, z + side * 3), m, radius=2.6)
    for name, side, z0, z1, y0, y1, mat in (("patch_a", 1, -20.0, -6.0, 9.0, 19.0, "rust"), ("patch_b", 1, 22.0, 31.0, 12.0, 21.0, "red"),
                                            ("patch_c", -1, -44.0, -34.0, 10.0, 20.0, "red"), ("patch_d", -1, 8.0, 22.0, 8.0, 16.0, "rust"),
                                            ("patch_e", -1, 38.0, 46.0, 13.0, 21.0, "galv")):
        x0, x1 = sorted((side * (HALF_X - 0.1), side * (HALF_X + 0.25)))
        add(box(name, (x0, y0, z0), (x1, y1, z1), m[mat], 0.05))
    # Inside the sides' ends, tops and outsides.
    add(box("transom", (-HALF_X + 0.1, DECK - 0.45, -HALF_Z + 0.1), (HALF_X - 0.1, SIDE_TOP - 0.1, -HALF_Z + 2), m["plating"], 0.4))
    return parts


def build_kedge(m):
    """The kedge anchor's gear on the transom's top: the winch's drum between two cheeks with a crank, the bracket's two plates out over
    the stern carrying the roller, and the chain from the drum over it."""
    parts = []
    add = parts.append
    x, y, z = WINCH
    top = SIDE_TOP - 0.1
    for k, side in enumerate((-1, 1)):
        add(box(f"winch_cheek{k}", (x + side * 1.9 - 0.25, top - 0.05, z - 1.3), (x + side * 1.9 + 0.25, y + 1.5, z + 1.1), m["dark"], 0.08))
        add(box(f"roller_arm{k}", (x + side * 1.4 - 0.2, top - 0.05, ROLLER[2] - 0.75), (x + side * 1.4 + 0.2, y + 0.8, z - 1.3), m["steel"],
                0.06))
    add(cylinder("winch_drum", WINCH, 1.0, 3.3, m["rust"], axis="x", segments=12, bevel=0.1))
    add(cylinder("winch_axle", WINCH, 0.3, 5.2, m["dark"], axis="x", segments=8, bevel=0.03))
    add(tube("winch_crank", [(x - 2.6, y, z), (x - 2.6, y + 1.6, z + 0.4), (x - 3.4, y + 1.6, z + 0.4)], 0.18, m["dark"], sides=6))
    add(cylinder("roller", ROLLER, ROLLER_R, 2.4, m["dark"], axis="x", segments=12, bevel=0.1))
    add(cylinder("roller_pin", ROLLER, 0.25, 3.3, m["steel"], axis="x", segments=8, bevel=0.03))
    lift = 0.45 * ANCHOR_SCALE
    anchorkit.chain(add, "kedge_chain", (x, y + 1.0 + lift, z), (x, ROLLER[1] + ROLLER_R + lift, ROLLER[2]), "basic", m["dark"], ANCHOR_SCALE)
    return parts


def build_station(m):
    """The coxswain's station across the stern, open on top: armoured walls with vision slits round where he stands (a doorway onto the well
    deck in the front wall's middle), the wheel, the engine's hatch on its right with the stack behind it, and a canvas awning on four posts."""
    (x0, y0, z0), (x1, y1, z1) = STATION
    parts = []
    add = parts.append
    for side in (-1, 1):
        a, b = sorted((side * 5.0, side * x1))
        add(box(f"front{side}", (a, y0, z1 - 1.2), (b, WALL_TOP, z1), m["grey"], 0.25))
        add(box(f"slit{side}", (side * 12.5 - 3.5, WALL_TOP - 5.0, z1 - 0.15), (side * 12.5 + 3.5, WALL_TOP - 3.6, z1 + 0.12), m["dark"], 0.05))
        # Inside the front and the back wall at the corners.
        wa, wb = sorted((side * (x1 - 1.2), side * (x1 - 0.08)))
        add(box(f"wall{side}", (wa, y0 - 0.05, z0 + 0.08), (wb, WALL_TOP - 0.08, z1 - 0.08), m["grey"], 0.25))
        add(tube(f"post_f{side}", [(side * (x1 - 0.6), WALL_TOP, z1 - 0.6), (side * (x1 - 0.6), AWNING, z1 - 0.6)], 0.35, m["steel"]))
        add(tube(f"post_b{side}", [(side * (x1 - 0.6), WALL_TOP, z0 + 0.6), (side * (x1 - 0.6), AWNING - 1.5, z0 + 0.6)], 0.35, m["steel"]))
    add(box("back", (x0, y0, z0), (x1, WALL_TOP, z0 + 1.2), m["grey"], 0.25))
    add(hull("awning", [(x, y, z) for x in (x0 - 1.0, x1 + 1.0) for (y, z) in ((AWNING, z1 + 1.5), (AWNING + 0.4, z1 + 1.5),
                                                                              (AWNING - 1.5, z0 - 1.0), (AWNING - 1.1, z0 - 1.0))],
             m["canvas"], 0.1))
    for i, z in enumerate((z1 - 0.6, z0 + 0.6)):
        y = AWNING - 0.2 if i == 0 else AWNING - 1.7
        add(tube(f"awning_bar{i}", [(x0 + 0.6, y, z), (x1 - 0.6, y, z)], 0.28, m["steel"]))
    # The coxswain's seat on its pedestal (its cushion's top 4.5 over the deck, its middle at z -54.5: MadBeepMod's seat) and the wheel on
    # its column ahead of it.
    add(cylinder("seat_post", (0, y0 + 2.0, -54.5), 0.6, 4.0, m["dark"], axis="y", segments=10, bevel=0.05))
    add(box("seat", (-2.4, y0 + 3.7, -56.6), (2.4, y0 + 4.5, -52.4), m["leather"], 0.25))
    add(hull("seat_back", [(x, y, z) for x in (-2.4, 2.4) for (y, z) in ((y0 + 4.3, -56.4), (y0 + 9.5, -57.4), (y0 + 4.3, -57.2), (y0 + 9.5, -58.2))],
             m["leather"], 0.2))
    hub = (0.0, 15.5, z1 - 3.0)
    add(tube("column", [(0, y0, z1 - 2.0), hub], 0.4, m["dark"]))
    add(torus("wheel", hub, 2.4, 0.2, m["dark"], axis="z"))
    for i, (dx, dy) in enumerate(((0, 2.3), (2.0, -1.15), (-2.0, -1.15))):
        add(tube(f"spoke{i}", [hub, (dx, hub[1] + dy, hub[2])], 0.1, m["dark"]))
    # The engine under a hatch on the right, its stack up the back corner to EXHAUST_END; a fuel drum and a locker on the left.
    add(box("engine", (8.0, y0, z0 + 1.2), (x1 - 1.2, y0 + 8.0, z1 - 1.2), m["rust"], 0.3))
    add(box("engine_hatch", (9.0, y0 + 8.0, z0 + 2.4), (x1 - 2.4, y0 + 8.6, z1 - 2.6), m["plate"], 0.1))
    ex, ey, ez = EXHAUST_END
    add(tube("stack", [(ex, y0 + 7.9, z0 + 3.0), (ex, ey - 2.4, z0 + 3.0), EXHAUST_END], 1.1, m["dark"], sides=12))
    add(cylinder("stack_band", (ex, WALL_TOP + 3.0, z0 + 3.0), 1.4, 1.0, m["steel"], axis="y", segments=12, bevel=0.1))
    add(cylinder("drum", (-14.0, y0 + 4.5, z0 + 5.0), 3.0, 9.0, m["red"], axis="y", segments=14, bevel=0.3))
    add(box("locker", (-18.6, y0, z0 + 9.0), (-9.5, y0 + 5.0, z1 - 1.4), m["galv"], 0.2))
    return parts


def build_ramp(m):
    """The bow ramp, its origin on the hinge line's middle, lying flat along -z: a plate with side beams, chequer plate and cleats on its
    walking face and the hinge knuckle (the game turns it round to the bow and makes it longer to reach the bed or the shore)."""
    parts = [box("plate", (-RAMP_W / 2, -1.5, -RAMP_L), (RAMP_W / 2, -0.2, 0), m["plating"], 0.3)]
    add = parts.append
    add(box("tread", (-RAMP_W / 2 + 1.2, -0.25, -RAMP_L + 0.4), (RAMP_W / 2 - 1.2, 0.0, -0.6), m["plate"], 0.05))
    for side in (-1, 1):
        add(box(f"beam{side}", (side * RAMP_W / 2 - 1.2, -2.5, -RAMP_L - 0.1), (side * RAMP_W / 2 + 1.2, 1.2, 0.1), m["steel"], 0.3))
    for i in range(5):
        z = -3 - 4 * i
        add(box(f"cleat{i}", (-RAMP_W / 2 + 1.5, 0, z - 0.4), (RAMP_W / 2 - 1.5, 0.5, z + 0.4), m["steel"], 0.1))
    for i in range(3):
        z = -4 - 7 * i
        add(box(f"brace{i}", (-RAMP_W / 2 + 1, -2.6, z - 0.6), (RAMP_W / 2 - 1, -1.5, z + 0.6), m["steel"], 0.2))
    add(cylinder("hinge", (0, -0.8, 0), 1.2, RAMP_W + 0.2, m["dark"], axis="x", segments=12))
    return parts


def build_armour(m, tier):
    """The armour of tier (armourkit) on the outsides of the sides above the water line, standing on their ribs, and round the station:
    the scrap plates are odd sheets on parts of both sides between the fenders, on the transom's left and under the station's right slit;
    the armour plates are a band along each side from the fenders' ropes to under the cap with panels between the fenders under it, the
    transom, and the station's front wall either side of its doorway with a slit over each of its own."""
    parts = []
    add = parts.append
    # The sides' outer face (the ribs stand 0.6 proud of it): the plates stand just off the ribs, on stand-offs off the side between them.
    gap = RIB_OUT - HALF_X + ak.GAP
    bays = [-HALF_Z + 8 + 14.5 * i + 7.25 for i in range(7)] + [55.0]

    def side_panel(side, name, z0, z1, y0, y1):
        x = side * HALF_X
        held = [(x, y, z) for z in bays if z0 + 0.8 < z < z1 - 0.8 for y in (y0 + 1.2, y1 - 1.2)]
        # Sections a rib's pitch long: the armour plates' default would pass a mesh's 16-bit indices in bolts alone.
        ak.panel(add, m, tier, f"{name}{side}", ak.rect("x", x, (y0, z0), (y1, z1)), "+x" if side > 0 else "-x", gap=gap, brackets=held or None,
                 seams=14.5)

    (x0, y0, z0), (x1, y1, z1) = STATION
    if tier == "scrap":
        for side, z0_, z1_, lo, hi in ((1, -60.0, -40.0, 5.0, 16.0), (1, -26.0, -4.0, 9.0, 21.0), (1, 14.0, 34.0, 6.0, 18.0),
                                       (-1, -30.0, -8.0, 6.0, 17.0), (-1, 8.0, 28.0, 11.0, 21.0), (-1, 44.0, 58.0, 5.0, 15.0)):
            side_panel(side, f"side{int(z0_)}_", z0_, z1_, lo, hi)
        ak.panel(add, m, tier, "transom", ak.rect("z", -HALF_Z, (-20.0, 8.0), (-6.0, 18.0)), "-z")
        ak.panel(add, m, tier, "station", ak.rect("z", z1, (6.0, DECK + 0.5), (17.0, 15.0)), "+z")
        return parts
    for side in (-1, 1):
        # The band from over the fenders' ropes to under the cap, the length of the side.
        side_panel(side, "band", -HALF_Z + 0.5, HALF_Z - 0.5, 13.3, SIDE_TOP - 0.4)
        # Under it, between the fenders (each 3.6 round its middle), short of the forefoot's rake.
        ends = [-HALF_Z + 0.5] + [e for z in FENDERS for e in (z + side * 3 - 4.0, z + side * 3 + 4.0)] + [HALF_Z - 5.0]
        for i in range(0, len(ends), 2):
            side_panel(side, f"low{i}_", ends[i], ends[i + 1], 4.6, 12.9)
        # The station's front wall either side of its doorway, a slit over each of its own.
        xa, xb = sorted((side * 5.6, side * (SIDE_IN - 0.4)))
        ak.panel(add, m, tier, f"station{side}", ak.rect("z", z1, (xa, DECK + 0.4), (xb, WALL_TOP - 0.4)), "+z",
                 slit=((side * 12.5, WALL_TOP - 4.3, z1), 7.0))
    # The transom, its ends over the sides' bands.
    ak.panel(add, m, tier, "transom", ak.rect("z", -HALF_Z, (-RIB_OUT - 0.65, DECK), (RIB_OUT + 0.65, SIDE_TOP - 0.4)), "-z")
    return parts


def grime(p):
    """The dirt on the craft (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.68 + 0.32 * max(0.0, min(1.0, (p[1] - WATER + 1) / 6))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepPelican"
    m = materials()
    m.update(ak.materials())
    parts = build_hull(m) + build_sides(m) + build_station(m) + build_kedge(m)
    rudder = join("rudder", taken(parts, "rudder"))
    body = join("body", parts)
    ramp = join("ramp", build_ramp(m))
    armour = {tier: join(f"armour_{tier}", build_armour(m, tier)) for tier in ("scrap", "plates")}
    used = []
    for ob, name, dirt in ((body, "body", grime), (ramp, "ramp", None), *((ob, f"armour_{tier}", grime) for tier, ob in armour.items())):
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_pelican_{name}.mesh"), dirt)
    bake_vertex_ao(rudder)
    used += export_part(rudder, prefix, os.path.join(OUT_DIR, "madbeep_pelican_rudder.mesh"), RUDDER, grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_pelican.material"), prefix, used, OUT_DIR)
    turn = anchorkit.frame((1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    anchorkit.report("Pelican", 0, "basic", ANCHOR_SCALE, HAWSE, turn, ANCHOR_AT)

    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, DECK, HALF_Z), (-1.5708, 0, 3.1416))])

    if PREVIEW:
        show_tints(m)
        # The ramp raised at the bow, as it sails: turned round, then up about its hinge.
        ramp.location = B((0, DECK, HALF_Z))
        ramp.rotation_euler = (-1.5708, 0, 3.1416)
        cam = render_setup(WATER)
        anchorkit.show_stowed("basic", anchorkit.materials(), turn, ANCHOR_AT, ANCHOR_SCALE)
        # Bare, then with each tier of armour.
        for label, shown in (("", None), ("-scrap", "scrap"), ("-plates", "plates")):
            for tier, ob in armour.items():
                ob.hide_render = tier != shown
            path = PREVIEW.replace(".png", label + ".png")
            render(cam, path, views(3.4), target=(0, 10, 0))
            render(cam, path, [("-station", (-30, 70, -20)), ("-kedge", (-40, 34, -110))], target=(0, 14, -55))
        for ob in armour.values():
            ob.hide_render = True
        screw = fitted_screw("large-stock", SCREW, SCREW_RADIUS)
        render_helm(cam, PREVIEW, [(rudder, rudder.matrix_world.copy(), RUDDER, None), (screw, screw.matrix_world.copy(), None, SCREW)],
                    (28, -22, -100), (0, -8, -63))


main()
