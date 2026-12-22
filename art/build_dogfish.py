"""Builds the Dogfish in Blender (headless) and writes the game meshes: a 22 m steel corvette on the lines of the wartime escort ones, much
smaller and simpler, patched from scrap. A raised forecastle, the bridge at its break (bare window frames, a wing with a lookout's seat
and a sidelight either side, a searchlight and a mast with lanterns on its roof), the engine casing and a raked funnel behind it, a low
main deck aft. Two attachment points: the main deck aft and the forecastle.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_dogfish.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes madbeep_dogfish_body.mesh,
the aft point's madbeep_dogfish_aft_cabin.mesh (a crew cabin of ten seats), madbeep_dogfish_aft_cargo.mesh (crates and drums under a derrick)
and madbeep_dogfish_aft_turrets.mesh (three gun tubs: one each side, one at the stern), the fore point's madbeep_dogfish_fore_seats.mesh (two
benches of three) and madbeep_dogfish_fore_turrets.mesh (two gun tubs, the rear one on a bandstand), the armour's
madbeep_dogfish_armour_scrap.mesh and madbeep_dogfish_armour_plates.mesh (armourkit's two lighter tiers), the rudder's
madbeep_dogfish_rudder.mesh (its origin on its stock, RUDDER) and madbeep_dogfish.material. The screw is the fitted item's mesh
(build_propellers.py), drawn turning on the shaft's end (SCREW); --preview also renders the rudder hard over each way and the screw (-helm-*).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 50 by
24 by 220, floating 14 deep, so the water is at y 2. The main deck's top is at DECK, the forecastle's and the bridge's floor at FC, from
BREAK forward. Whoever sits has their seat's top 4.5 over their floor: MadBeepMod's seats are their feet, 1.5 behind the seats' middles
given here (HELM, BRIDGE_BENCH, WING, CABIN_ROWS, FORE_ROWS; 1.2 in the cabin, whose backs stand upright); a turret's foot is 8.3 over its gunner's feet and 3.5 behind them the way
it faces (AFT_TURRETS, FORE_TURRETS: the foot, the gunner's floor, the yaw).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, torus, tube,
                      write_tiled_materials)
from boatkit import (Hull, bench, crate, ease, export_part, fender, fitted_screw, headlamp, house, lantern, materials, rails, render, render_helm,
                     render_setup, show_tints, sidelight, stool, taken, tunnel_port, turret_tub, views, white_light)
import anchorkit  # noqa: E402
import armourkit as ak  # noqa: E402

STERN, BOW, BOTTOM, WATER = -110.0, 110.0, -12.0, 2.0
DECK, FC, BREAK = 11.5, 18.6, 40.0
SEAT = 4.5
# The bridge: its walls, its windows' sill and head, its roof's underside.
BRIDGE = (-14.0, 14.0, 8.0, BREAK)
SILL, HEAD, BRIDGE_TOP = FC + 8.4, FC + 15.4, FC + 18.5
# Seats' middles (x, z): the helm, the bench at the bridge's back, the wings' lookouts (+-x).
HELM, BRIDGE_BENCH, WING = (0.0, 29.5), ((-7.0, 13.5), (7.0, 13.5)), (19.5, 28.5)
# The aft cabin: its walls, its rows' middles along z, its seats' x (+-).
CABIN, CABIN_ROWS, CABIN_X = (-13.0, 13.0, -86.0, -30.0), (-36.8, -46.0, -56.0, -66.0, -76.0), 7.0
# The forecastle benches' middles along z and their seats across.
FORE_ROWS, FORE_X = (56.0, 66.0), (-6.0, 0.0, 6.0)
# The turrets: the foot (x, y, z), the gunner's floor, the yaw (0 ahead, pi/2 toward +x).
BANDSTAND = FC + 5.0
AFT_TURRETS = (((14.0, DECK + 8.3, -52.0), DECK, math.pi / 2), ((-14.0, DECK + 8.3, -52.0), DECK, -math.pi / 2),
               ((0.0, DECK + 8.3, -90.0), DECK, math.pi))
FORE_TURRETS = (((0.0, BANDSTAND + 8.3, 62.0), BANDSTAND, 0.0), ((0.0, FC + 8.3, 86.0), FC, 0.0))
# The searchlight's glass on the bridge roof and the bow lamps' (+-x): MadBeepMod's lights.
SEARCHLIGHT, BOW_LAMP = (0.0, BRIDGE_TOP + 3.6, 38.0), (5.0, 25.2, 98.6)
# The sidelights' lenses on the wings' fore outer rail posts (+-x: red to port, +x; green to starboard): MadBeepMod's navigation lights stand
# just outside them.
SIDELIGHT = (24.2, FC + 10.0, 37.6)
# The white lights' lenses on the centre line: the masthead light on the mast's fore side over the yard, shining ahead, and the stern light on
# the stern rail, shining astern: MadBeepMod's navigation lights stand just ahead of and astern of them.
MASTHEAD, STERN_LIGHT = (0.0, 64.0, 14.1), (0.0, 22.0, STERN + 1.2)
# The funnel's top, pointing up and a little back (0, 1, -0.2): MadBeepMod's outlet.
EXHAUST_END = (0.0, 45.5, -11.6)
# The screw's hub and its blades' length (the stock large one's: MadBeepMod's screw slot), and the rudder's stock a quarter of its chord behind
# its leading edge, at its top (MadBeepMod's rudder part turns about it).
SCREW, SCREW_RADIUS, RUDDER = (0.0, -9.4, -101.0), 3.6, (0.0, -3.6, -104.6)
# The anchor (anchorkit's light one at scale 1) on the port bow: its shackle hangs at the hull's side ANCHOR_Y high at ANCHOR_Z, under its
# hawse in the forecastle's bulwark, the anchor flat against the side (anchor(): the hawse and the stowed pose, printed).
ANCHOR_Z, ANCHOR_Y, ANCHOR_SCALE = 99.0, 17.6, 1.0
# The windlass' gypsy the chain runs to, on its port end.
GYPSY = (3.4, FC + 1.6, 101.0)
# The side thrusters' tunnels (the thruster slot's place, drawn whether a set is fitted or not): where the framework has them by default,
# 0.4 of the length from the middle and half the draft under the water, PORT_R the tunnel's radius (a medium set's on the stock engine).
THRUSTER_Y, THRUSTER_Z, PORT_R = -5.0, 88.0, 3.75


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


HULL = Hull(
    STERN, BOW,
    beam=lambda z: 25.0 - 8.0 * ease((-z - 70) / 40) - 23.5 * ease((z - 30) / 80, 1.8),
    bottom=lambda z: BOTTOM + 8.0 * ease((-z - 70) / 40) + 2.0 * ease((z - 60) / 50),
    sheer=lambda z: 12.0 + 7.0 * smooth((z - 38) / 4) + 4.0 * ease((z - 42) / 68),
    flat=0.6, vee=2.0, thick=0.8, stations=45)


def surface(z, y):
    """The port side's outside at (z, y) and its outward normal."""
    from mathutils import Vector
    e = 0.05
    dz = (HULL.side(z + e, y) - HULL.side(z - e, y)) / (2 * e)
    dy = (HULL.side(z, y + e) - HULL.side(z, y - e)) / (2 * e)
    return Vector((HULL.side(z, y), y, z)), Vector((1.0, -dy, -dz)).normalized(), Vector((dy, 1.0, 0.0)), Vector((dz, 0.0, 1.0))


def anchor():
    """The anchor stowed: its hawse (the lip's middle, where the chain leaves the hull), its turn (its shank down the side, its stock
    along it) and its shackle's place, clear of the side; and the side's normal there."""
    at, n, up, along = surface(ANCHOR_Z, ANCHOR_Y)
    turn = anchorkit.frame(along, up)
    origin = anchorkit.clear("basic", turn, at + n * 0.8, ANCHOR_SCALE, lambda p: (p - at).dot(n), n, gap=0.35)
    lip, ln, _, _ = surface(ANCHOR_Z, ANCHOR_Y + 1.4)
    return lip + ln * 0.35, turn, origin, ln


def gunner(turret):
    """A turret's gunner: where the stool's middle is (x, floor, z)."""
    (x, _, z), floor, yaw = turret
    return (x + 3.5 * math.sin(yaw), floor, z + 3.5 * math.cos(yaw) + 1.5)


def build_body(m):
    parts = []
    add = parts.append
    add(HULL.shell("hull", m["plating"], m["grey"], m["steel"]))
    add(HULL.transom("transom", STERN, m["plating"], thick=1.0))
    add(HULL.transom("stem", BOW, m["steel"], thick=1.2))
    parts.extend(HULL.boards("main_deck", STERN + 1.0, BREAK, DECK, m["deck"], thick=0.6))
    parts.extend(HULL.boards("forecastle", BREAK, BOW - 1.5, FC, m["galv"], thick=0.6))
    w = HULL.half(BREAK, DECK)
    add(box("break", (-w, DECK - 0.4, BREAK - 0.2), (w, FC - 0.3, BREAK + 0.8), m["grey"], 0.1))
    hull_fittings(m, add)
    bridge(m, add)
    casing(m, add)
    foredeck(m, add)
    return parts


def hull_fittings(m, add):
    """On the hull: a rubbing strake, scrap plates, portholes along the forecastle, the anchor's hawse in the port bulwark and the plate it
    lies on, old tyres for fenders, the main deck's rails with the stern light, the side thrusters' tunnel mouths, the rudder and the screw."""
    for side in (-1, 1):
        add(tube(f"strake{side}", [(side * (HULL.side(z, 8.0) + 0.3), 8.0, z) for z in HULL.zs() if z <= 84], 0.5, m["steel"]))
        for i, z in enumerate((50.0, 60.0, 70.0, 80.0)):
            add(cylinder(f"port{side}{i}", (side * (HULL.side(z, 15.0) + 0.05), 15.0, z), 0.9, 0.3, m["dark"], axis="x", segments=12, bevel=0.05))
        for i, z in enumerate((-80.0, -30.0, 20.0)):
            fender(add, f"fender{side}{i}", (side * (HULL.side(z, 6.5) + 1.7), 6.5, z), m, radius=2.8)
        rail = [(side * (HULL.beam(z) - 1.2), 12.0, z) for z in HULL.zs() if z <= BREAK - 2]
        rails(add, f"rail{side}", rail, m, height=8.0, every=15.0)
    w = HULL.beam(STERN) - 1.2
    rails(add, "rail_stern", [(-w, 12.0, STERN + 1.2), (w, 12.0, STERN + 1.2)], m, height=8.0, every=11.0)
    white_light(add, "stern_light", STERN_LIGHT, -1, m, stand=20.0)
    # The hawse: a pipe through the bulwark from the forecastle out over the anchor, its lip ringed; the anchor's bed on the side under it.
    hawse, _, _, n = anchor()
    inner = (HULL.half(ANCHOR_Z, FC + 0.9) - 0.3, FC + 0.9, ANCHOR_Z)
    add(tube("hawse_pipe", [inner, tuple(hawse + n * 0.1)], 0.55, m["dark"], sides=10))
    add(tube("hawse_lip", [tuple(hawse - n * 0.45), tuple(hawse)], 0.85, m["steel"], sides=12))
    add(HULL.plate("anchor_bed", 1, ANCHOR_Z - 7.5, ANCHOR_Z + 7.0, 3.4, ANCHOR_Y + 0.6, m["plating"], proud=0.2))
    add(HULL.plate("patch_a", 1, -48.0, -30.0, 3.0, 10.0, m["rust"], proud=0.3))
    add(HULL.plate("patch_b", 1, 44.0, 58.0, 6.0, 12.5, m["red"], proud=0.3))
    add(HULL.plate("patch_c", -1, -86.0, -70.0, 4.0, 10.5, m["red"], proud=0.3))
    add(HULL.plate("patch_d", -1, 6.0, 26.0, 2.5, 9.0, m["rust"], proud=0.3))
    add(HULL.plate("patch_e", -1, 66.0, 76.0, 8.0, 16.0, m["galv"], proud=0.3))
    for side in (-1, 1):
        for end, z in (("bow", THRUSTER_Z), ("stern", -THRUSTER_Z)):
            tunnel_port(add, f"thruster_{end}{side}", HULL.side, side, THRUSTER_Y, z, PORT_R, m, bars=2)
    # The screw is the fitted item, drawn turning by MadBeepMod on the shaft's end; the rudder a part of its own turning on its stock.
    x, y, z = SCREW
    add(tube("shaft", [(0, -9.0, -84.0), (x, y, z + 0.5)], 0.5, m["dark"]))
    add(box("rudder", (-0.3, -13.0, -108.0), (0.3, -3.6, -103.5), m["dark"], 0.12))
    add(box("skeg", (-0.4, -14.0, -96.0), (0.4, -11.0, -60.0), m["dark"], 0.15))


def bridge(m, add):
    """The bridge at the forecastle's break: a deckhouse from the main deck up to the forecastle's level, on it the wheelhouse (bare window
    frames, its door at the back) with the helm, the helmsman's chair and a bench; a wing either side with a lookout's chair; on the roof the
    searchlight, the horns and the mast."""
    x0, x1, z0, z1 = BRIDGE
    add(box("bridge_base", (x0, DECK - 0.3, z0), (x1, FC, z1 - 0.06), m["grey"], 0.2))
    add(box("bridge_door", (-2.6, DECK, z0 - 0.15), (2.6, FC - 0.8, z0 + 0.1), m["galv"], 0.06))
    for side in (-1, 1):
        add(cylinder(f"base_port{side}", (side * (x1 + 0.05), DECK + 4.2, 26.0), 0.9, 0.3, m["dark"], axis="x", segments=12, bevel=0.05))
    house(add, "bridge", x0, x1, z0, z1, FC, SILL, HEAD, BRIDGE_TOP, 3, 3, m["grey"], m["galv"], door=(-3.0, 3.0))
    # The helm: the wheel on its pedestal, the engine telegraph beside it, the helmsman's chair, the bench across the back.
    hub = (0.0, FC + 8.6, 35.4)
    add(box("helm_stand", (-1.2, FC, 35.6), (1.2, FC + 7.6, 37.4), m["rust"], 0.2))
    add(torus("wheel", hub, 2.6, 0.22, m["post"], axis="z"))
    for i in range(2):
        a = math.pi / 4 + math.pi / 2 * i
        add(tube(f"spoke{i}", [(-math.cos(a) * 3.1, hub[1] - math.sin(a) * 3.1, hub[2]), (math.cos(a) * 3.1, hub[1] + math.sin(a) * 3.1, hub[2])],
                 0.1, m["post"]))
    add(cylinder("telegraph", (4.6, FC + 6.4, 36.2), 1.1, 0.8, m["steel"], axis="x", segments=14, bevel=0.1))
    add(tube("telegraph_post", [(4.6, FC, 36.2), (4.6, FC + 5.6, 36.2)], 0.4, m["dark"]))
    chair(add, "helm_chair", HELM[0], HELM[1], FC, m)
    bench(add, "bridge_bench", -11.5, 11.5, FC + SEAT, BRIDGE_BENCH[0][1], FC, m, cushion=m["leather"])
    for side in (-1, 1):
        # The wing: a platform on brackets off the bridge's side, railed, with the lookout's chair.
        a, b = sorted((side * x1, side * 24.6))
        add(box(f"wing{side}", (a, FC - 0.6, 20.0), (b, FC, 38.0), m["plate"], 0.08))
        for i, z in enumerate((22.0, 36.0)):
            add(tube(f"wing_brace{side}{i}", [(side * 24.0, FC - 0.5, z), (side * (x1 + 0.2), DECK + 2.0, z)], 0.3, m["steel"]))
        edge = [(side * x1, FC, 20.4), (side * 24.2, FC, 20.4), (side * 24.2, FC, 37.6)]
        rails(add, f"wing_rail{side}", edge, m, height=8.0, every=9.0)
        # Inside the rail, clear of its stanchions' and wires' faces.
        add(box(f"wing_dodger{side}", (side * 23.78 - 0.15, FC - 0.05, 30.0), (side * 23.78 + 0.15, FC + 8.0, 37.6), m["canvas"], 0.05))
        chair(add, f"wing_chair{side}", side * WING[0], WING[1], FC, m)
        sidelight(add, f"sidelight{side}", (side * SIDELIGHT[0], SIDELIGHT[1], SIDELIGHT[2]), side, m, FC + 8.0)
        add(torus(f"lifering{side}", (side * (x1 + 0.5), FC + 5.0, 14.0), 2.0, 0.5, m["red"], axis="x", segments=16))
    roof(m, add)


def chair(add, name, x, z, floor, m):
    """A seat on a pedestal, its cushion's middle at (x, z) and its top 4.5 over the floor, a back behind it."""
    top = floor + SEAT
    add(cylinder(f"{name}_post", (x, floor + 2.0, z), 0.5, 4.0, m["dark"], axis="y", segments=10, bevel=0.05))
    add(box(f"{name}_seat", (x - 2.3, top - 0.8, z - 2.2), (x + 2.3, top, z + 2.2), m["leather"], 0.25))
    add(hull(f"{name}_back", [(xx, y, zz) for xx in (x - 2.3, x + 2.3) for (y, zz) in ((top - 0.2, z - 2.0), (top + 5.2, z - 3.0),
                                                                                    (top - 0.2, z - 2.8), (top + 5.2, z - 3.8))], m["leather"], 0.2))


def roof(m, add):
    """On the bridge's roof: the searchlight on its stand, two horns, the mast with its yard, a lantern under each yard arm and stays down to
    the rails, the masthead light over the yard, a pennant at its top."""
    top = BRIDGE_TOP + 0.7
    sx, sy, sz = SEARCHLIGHT
    add(tube("search_stand", [(0, top, sz - 1.6), (0, sy - 1.2, sz - 1.6)], 0.5, m["dark"]))
    add(tube("search_yoke", [(-2.2, sy + 0.2, sz - 1.4), (-2.2, sy - 1.6, sz - 1.6), (2.2, sy - 1.6, sz - 1.6), (2.2, sy + 0.2, sz - 1.4)], 0.25,
             m["steel"]))
    headlamp(add, "search", SEARCHLIGHT, m, radius=1.9)
    for i, x in enumerate((-8.0, -6.0)):
        add(tube(f"horn{i}", [(x, top + 1.2, 30.0), (x, top + 1.2, 36.0 + i)], 0.35, m["steel"]))
        add(cylinder(f"horn_bell{i}", (x, top + 1.2, 36.6 + i), 0.9, 1.2, m["steel"], axis="z", segments=12, bevel=0.2))
        add(tube(f"horn_stay{i}", [(x, top, 32.0), (x, top + 1.0, 32.0)], 0.2, m["dark"]))
    mz, peak, yard = 14.0, 68.0, 58.0
    add(tube("mast", [(0, top, mz), (0, peak, mz - 2.0)], 0.7, m["post"]))
    add(tube("yard", [(-9.0, yard, mz - 1.6), (9.0, yard, mz - 1.6)], 0.35, m["post"]))
    add(cylinder("nest", (0, 51.0, mz - 1.2), 2.6, 3.0, m["galv"], axis="y", segments=12, bevel=0.2))
    for side in (-1, 1):
        add(tube(f"stay{side}", [(side * 0.5, yard + 4.0, mz - 1.7), (side * 13.4, top, mz - 5.0)], 0.1, m["rope"], sides=6))
        add(tube(f"lamp_cord{side}", [(side * 8.0, yard, mz - 1.6), (side * 8.0, yard - 2.6, mz - 1.6)], 0.05, m["dark"]))
        lantern(add, f"yard_lamp{side}", (side * 8.0, yard - 4.2, mz - 1.6), m, radius=1.0, height=2.2)
    white_light(add, "masthead", MASTHEAD, 1, m)
    add(tube("forestay", [(0, peak - 2.0, mz - 1.9), (0, FC + 4.0, 104.0)], 0.1, m["rope"], sides=6))
    add(hull("pennant", [(0.0, y, z) for (y, z) in ((peak - 0.6, mz - 2.6), (peak - 4.2, mz - 2.6), (peak - 2.6, mz - 11.0))]
             + [(0.12, y, z) for (y, z) in ((peak - 0.6, mz - 2.6), (peak - 4.2, mz - 2.6), (peak - 2.6, mz - 11.0))], m["red"], 0.0))


def casing(m, add):
    """Behind the bridge: the engine casing with its skylights, the raked funnel (its top EXHAUST_END) and a cowl vent either side of it."""
    add(box("casing", (-10.0, DECK - 0.3, -22.0), (10.0, 21.0, 6.0), m["grey"], 0.3))
    for i, z in enumerate((-18.0, 0.0)):
        add(hull(f"skylight{i}", [(x, y, zz) for zz in (z - 2.6, z + 2.6) for (x, y) in ((-4.0, 21.0), (4.0, 21.0), (-2.6, 22.6), (2.6, 22.6))],
                 m["galv"], 0.1))
    ex, ey, ez = EXHAUST_END
    add(tube("funnel", [(0, 20.6, -6.6), (0, ey - 0.6, ez + 0.2)], 5.0, m["grey"], sides=20))
    add(tube("funnel_cap", [(0, ey - 3.4, ez + 0.75), (0, ey, ez + 0.1)], 5.3, m["dark"], sides=20))
    add(tube("funnel_band", [(0, 33.0, -9.0), (0, 34.6, -9.3)], 5.2, m["red"], sides=20))
    for side in (-1, 1):
        add(tube(f"funnel_stay{side}", [(side * 3.6, 38.0, -10.0), (side * 9.6, 21.0, -19.0)], 0.1, m["dark"], sides=6))
        add(tube(f"vent{side}", [(side * 7.0, 21.0, 2.6), (side * 7.0, 27.6, 2.6), (side * 7.0, 28.6, 3.6), (side * 7.0, 28.6, 5.0)], 1.5,
                 m["grey"], sides=12))
        add(torus(f"vent_mouth{side}", (side * 7.0, 28.6, 5.1), 1.7, 0.3, m["dark"], axis="z", segments=14))
    add(box("locker", (-9.0, DECK, -27.0), (-2.0, DECK + 4.0, -23.0), m["galv"], 0.2))


def foredeck(m, add):
    """At the bow: the lamps on their stalks, the windlass with a gypsy on its port end and the anchor's chain from it to the hawse, the
    jackstaff."""
    lx, ly, lz = BOW_LAMP
    for side in (-1, 1):
        add(tube(f"bow_stalk{side}", [(side * lx, FC, lz - 1.2), (side * lx, ly, lz - 1.2)], 0.3, m["dark"]))
        headlamp(add, f"bow_lamp{side}", (side * lx, ly, lz), m, radius=1.2)
    add(cylinder("windlass", (0, FC + 1.6, 101.0), 1.5, 4.4, m["rust"], axis="x", segments=12, bevel=0.15))
    for side in (-1, 1):
        add(box(f"windlass_cheek{side}", (side * 2.4 - 0.3, FC, 99.6), (side * 2.4 + 0.3, FC + 3.0, 102.4), m["dark"], 0.1))
    gx, gy, gz = GYPSY
    add(cylinder("gypsy_axle", (2.85, gy, gz), 0.45, 0.6, m["steel"], axis="x", segments=10, bevel=0.05))
    add(cylinder("gypsy", GYPSY, 1.4, 0.9, m["dark"], axis="x", segments=12, bevel=0.15))
    width = 0.9 * ANCHOR_SCALE / 2
    anchorkit.chain(add, "chain", (HULL.half(ANCHOR_Z, FC) - 0.8, FC + width, ANCHOR_Z + 0.3), (gx, FC + width, gz - 0.8), "basic",
                    m["dark"], ANCHOR_SCALE)
    add(tube("jackstaff", [(0, FC, 105.0), (0, FC + 12.0, 106.0)], 0.2, m["post"]))


def bed(add, name, x0, x1, z0, z1, floor, mat):
    """A thin plate an attachment stands on."""
    add(box(name, (x0, floor - 0.1, z0), (x1, floor + 0.25, z1), mat, 0.05))


def build_aft_cabin(m):
    """The aft point's crew cabin: a deckhouse of bare window frames, its door at the back, ten seats in five rows either side of an aisle; a
    rolled awning and two crates lashed on its roof."""
    parts = []
    add = parts.append
    x0, x1, z0, z1 = CABIN
    top = DECK + 18.5
    house(add, "cabin", x0, x1, z0, z1, DECK, DECK + 8.4, DECK + 15.4, top, 2, 5, m["galv"], m["grey"], door=(-3.0, 3.0))
    bed(add, "cabin_floor", x0 + 0.4, x1 - 0.4, z0 + 0.4, z1 - 0.4, DECK, m["plate"])
    for r, z in enumerate(CABIN_ROWS):
        for side in (-1, 1):
            a, b = sorted((side * 2.6, side * 11.8))
            bench(add, f"cabin_seat{r}{side}", a, b, DECK + SEAT, z, DECK, m, depth=3.4, cushion=m["leather"])
            add(box(f"cabin_back{r}{side}", (a, DECK + SEAT, z - 2.3), (b, DECK + SEAT + 4.6, z - 1.8), m["post"], 0.1))
    crate(add, "roof_crate_a", (-9.0, top + 0.7, -70.0), (-2.0, top + 4.5, -62.0), m["crate"], m["dark"])
    crate(add, "roof_crate_b", (1.0, top + 0.7, -56.0), (8.0, top + 4.0, -49.0), m["crate"], m["steel"])
    add(cylinder("roof_roll", (0, top + 1.6, -38.0), 0.9, 18.0, m["canvas"], axis="x", segments=12, bevel=0.2))
    for i, z in enumerate((-66.0, -52.5)):
        add(tube(f"roof_lash{i}", [(-12.0, top + 0.7, z), (-9.4, top + 4.7, z), (8.4, top + 4.4, z), (12.0, top + 0.7, z)], 0.12, m["rope"]))
    return parts


def build_aft_cargo(m):
    """The aft point's cargo: crates in stacks, drums, sacks under a tarp, all lashed down, and a derrick at the casing's back to lift them."""
    parts = []
    add = parts.append
    crate(add, "crate_a", (-16.0, DECK, -46.0), (-4.0, DECK + 9.0, -32.0), m["crate"], m["dark"])
    crate(add, "crate_b", (-2.0, DECK, -47.0), (9.0, DECK + 7.5, -34.0), m["crate"], m["steel"])
    crate(add, "crate_c", (-15.0, DECK + 9.0, -44.0), (-6.0, DECK + 15.0, -34.0), m["crate"], m["post"])
    crate(add, "crate_d", (-17.0, DECK, -66.0), (-3.0, DECK + 8.0, -50.0), m["crate"], m["post"])
    crate(add, "crate_e", (-1.0, DECK, -64.0), (12.0, DECK + 10.0, -51.0), m["crate"], m["dark"])
    crate(add, "crate_f", (0.5, DECK + 10.0, -62.0), (9.5, DECK + 15.5, -53.0), m["crate"], m["steel"])
    add(box("tarp_pile", (-14.0, DECK, -88.0), (12.0, DECK + 8.5, -70.0), m["canvas"], 2.0))
    for i, (x, z) in enumerate(((13.5, -43.0), (16.0, -37.5), (17.0, -49.0), (15.0, -67.0), (-12.0, -94.0), (-6.0, -95.0))):
        add(cylinder(f"drum{i}", (x, DECK + 4.5, z), 3.0, 9.0, m["red"] if i % 2 else m["rust"], axis="y", segments=14, bevel=0.3))
    add(box("sacks", (2.0, DECK, -96.0), (12.0, DECK + 3.6, -90.0), m["mat"], 1.0))
    for i, z in enumerate((-82.0, -76.0)):
        add(tube(f"tarp_lash{i}", [(-15.0, DECK, z), (-14.2, DECK + 8.0, z), (-11.0, DECK + 8.8, z), (9.0, DECK + 8.8, z), (12.2, DECK + 8.0, z),
                                   (13.0, DECK, z)], 0.14, m["rope"]))
    for i, z in enumerate((-60.0, -40.0)):
        add(tube(f"lash{i}", [(-18.0, DECK, z), (-17.4, DECK + 8.6, z), (-15.4, DECK + 15.4 if i else DECK + 8.4, z), (-6.0, DECK + 15.4 if i else
                              DECK + 8.4, z), (0.0, DECK + 15.9 if not i else DECK + 7.9, z), (9.8, DECK + 15.9 if not i else DECK + 7.9, z),
                              (12.6, DECK + 9.0 if not i else DECK + 7.0, z), (13.4 if not i else 10.0, DECK, z)], 0.14, m["rope"]))
    # The derrick: a post at the casing's back and a boom over the deck, its tackle hanging.
    add(tube("derrick_post", [(0, DECK, -26.0), (0, DECK + 30.0, -26.0)], 0.9, m["post"]))
    add(tube("derrick_boom", [(0, DECK + 6.0, -27.0), (0, DECK + 24.0, -70.0)], 0.6, m["post"]))
    add(tube("derrick_lift", [(0, DECK + 29.5, -26.4), (0, DECK + 24.2, -69.6)], 0.1, m["rope"], sides=6))
    add(tube("derrick_fall", [(0, DECK + 23.6, -68.0), (0, DECK + 17.6, -68.0)], 0.1, m["rope"], sides=6))
    add(box("derrick_hook", (-0.5, DECK + 16.2, -68.5), (0.5, DECK + 17.6, -67.5), m["dark"], 0.2))
    return parts


def tubs(add, name, turrets, m, radius):
    """A gun tub and its gunner's stool for each turret, the tub's way in behind the gunner's back."""
    for i, turret in enumerate(turrets):
        (x, y, z), floor, yaw = turret
        turret_tub(add, f"{name}{i}", (x, y, z), floor, m, radius=radius, gap=yaw + math.pi)
        gx, _, gz = gunner(turret)
        stool(add, f"{name}{i}_stool", (gx, floor, gz), floor + SEAT, m)


def build_aft_turrets(m):
    """The aft point's three gun tubs on the main deck: one each side facing out, one at the stern facing astern; ammunition lockers between
    them."""
    parts = []
    add = parts.append
    tubs(add, "aft_tub", AFT_TURRETS, m, 7.4)
    for i, (z, mat) in enumerate(((-36.0, "galv"), (-70.0, "rust"), (-76.0, "red"))):
        add(box(f"ammo{i}", (-4.5, DECK, z - 2.6), (4.5, DECK + 4.0, z + 2.6), m[mat], 0.2))
        add(tube(f"ammo_handle{i}", [(-1.5, DECK + 4.0, z), (-1.5, DECK + 4.7, z), (1.5, DECK + 4.7, z), (1.5, DECK + 4.0, z)], 0.12, m["dark"]))
    return parts


def build_fore_seats(m):
    """The fore point's two benches of three on the forecastle, facing ahead, a rail behind each for a back."""
    parts = []
    add = parts.append
    for r, z in enumerate(FORE_ROWS):
        bench(add, f"fore_bench{r}", -9.6, 9.6, FC + SEAT, z, FC, m, depth=3.6, cushion=m["leather"])
        add(tube(f"fore_back{r}", [(-9.4, FC, z - 2.2), (-9.4, FC + SEAT + 4.6, z - 2.8), (9.4, FC + SEAT + 4.6, z - 2.8), (9.4, FC, z - 2.2)],
                 0.3, m["steel"]))
        add(box(f"fore_pad{r}", (-8.6, FC + SEAT + 1.2, z - 3.0), (8.6, FC + SEAT + 4.2, z - 2.5), m["leather"], 0.15))
    return parts


def build_fore_turrets(m):
    """The fore point's two gun tubs on the forecastle, both facing ahead: one near the bow, one behind it on a bandstand, to fire over it."""
    parts = []
    add = parts.append
    (bx, _, bz), _, _ = FORE_TURRETS[0]
    add(cylinder("bandstand", (bx, (FC + BANDSTAND) / 2 - 0.05, bz + 2.0), 10.5, BANDSTAND - FC - 0.1, m["grey"], axis="y", segments=20, bevel=0.2))
    add(cylinder("bandstand_top", (bx, BANDSTAND - 0.1, bz + 2.0), 10.2, 0.25, m["plate"], axis="y", segments=20, bevel=0.05))
    for i in range(3):
        add(box(f"bandstand_step{i}", (-3.0, FC + 1.6 * i, bz - 9.2 - 1.6 * (2 - i)), (3.0, FC + 1.6 * (i + 1), bz - 8.2), m["plate"], 0.05))
    (x, y, z), floor, yaw = FORE_TURRETS[0]
    turret_tub(add, "fore_tub0", (x, y, z + 2.0 - 2.0), floor, m, radius=7.6, gap=yaw + math.pi)
    gx, _, gz = gunner(FORE_TURRETS[0])
    stool(add, "fore_tub0_stool", (gx, floor, gz), floor + SEAT, m)
    (x, y, z), floor, yaw = FORE_TURRETS[1]
    turret_tub(add, "fore_tub1", (x, y, z + 1.5), floor, m, radius=6.6, gap=yaw + math.pi)
    gx, _, gz = gunner(FORE_TURRETS[1])
    stool(add, "fore_tub1_stool", (gx, floor, gz), floor + SEAT, m)
    return parts


def belt(add, m, tier, name, side, z0, z1, y0, y1, gap):
    """A plate of tier on the hull's side (1 or -1) from z0 to z1 and y0 to y1, on stand-offs about every 10 along it, clear of the strake."""
    outline = [(side * HULL.side(z, y), y, z) for z, y in ((z0, y0), (z1, y0), (z1, y1), (z0, y1))]
    n = max(1, round((z1 - z0) / 10))
    zs = [z0 + 1.5 + (z1 - z0 - 3.0) * i / n for i in range(n + 1)]
    brackets = [(side * HULL.side(z, y), y, z) for z in zs for y in (y0 + 1.2, y1 - 1.0)]
    ak.panel(add, m, tier, name, outline, "+x" if side > 0 else "-x", gap=gap, brackets=brackets, seams=21.0)


def build_armour(m, tier):
    """The armour of tier (armourkit), clear of the main deck aft and the forecastle (their attachments' places), the wings and the
    doors: the scrap plates are odd sheets over the wheelhouse's front up to half its windows, over its right side's lower part and the
    left side of the bridge's base, and on stand-offs over two stretches of the hull's sides amidships; the armour plates cover the
    wheelhouse's front and sides whole (a slit over each window, the side's back part over the life ring only from its windows up), the
    bridge base's sides between the wings' braces, and a belt on stand-offs along both sides of the hull from the water line to the
    sheer, between the fenders, from the stern's taper to under the forecastle's ports."""
    parts = []
    add = parts.append
    x0, x1, z0, z1 = BRIDGE
    mid = (SILL + HEAD) / 2
    top = BRIDGE_TOP - 0.06
    # The hull's sides on stand-offs over the strake and the patches: 0.9 off the plating, between the fenders.
    gap = 0.9
    if tier == "scrap":
        belt(add, m, tier, "belt_r", 1, -74.0, -36.0, 4.0, 11.6, gap)
        belt(add, m, tier, "belt_l", -1, -24.0, 14.0, 3.0, 11.2, gap)
        ak.panel(add, m, tier, "front", ak.rect("z", z1, (-12.5, FC + 1.0), (12.5, mid)), "+z")
        ak.panel(add, m, tier, "side_r", ak.rect("x", x1, (FC + 0.1, 21.0), (SILL + 2.0, 39.4)), "+x")
        ak.panel(add, m, tier, "base_l", ak.rect("x", x0, (DECK + 0.3, 8.6), (FC - 0.8, 21.2)), "-x")
        return parts
    for side in (-1, 1):
        s = "rl"[side > 0]
        # Aft, where the hull narrows to the stern, in short facets; then the straight run, the bridge and the forecastle under its ports.
        for i, (a, b) in enumerate(((-105.0, -98.0), (-98.0, -91.0), (-91.0, -84.5))):
            belt(add, m, tier, f"belt_aft{s}{i}", side, a, b, 3.0, 12.0, gap)
        belt(add, m, tier, f"belt_a{s}", side, -75.5, -34.5, 3.0, 12.0, gap)
        belt(add, m, tier, f"belt_b{s}", side, -25.5, 15.5, 3.0, 12.0, gap)
        belt(add, m, tier, f"belt_c{s}", side, 24.5, 38.0, 3.0, 12.0, gap)
        for i, (a, b) in enumerate(((40.0, 52.0), (52.0, 64.0), (64.0, 76.0))):
            belt(add, m, tier, f"belt_fc{s}{i}", side, a, b, 3.0, 13.6, gap)
        # The wheelhouse's side ahead of the life ring and clear of the wing rail's post, slit over its windows; behind, from the windows up.
        x, out = side * x1, "+x" if side > 0 else "-x"
        ak.panel(add, m, tier, f"side{s}", ak.rect("x", x, (FC + 0.1, 20.8), (top, 39.6)), out, slit=((x, mid, 30.2), 6.0))
        ak.panel(add, m, tier, f"side_back{s}", ak.rect("x", x, (26.6, 8.4), (top, 20.6)), out, slit=((x, mid, 14.5), 3.0))
        # The base's sides under the wing, between its braces.
        for i, (a, b) in enumerate(((8.4, 21.4), (22.6, 35.4), (36.6, 39.8))):
            ak.panel(add, m, tier, f"base{s}{i}", ak.rect("x", x, (DECK + 0.2, a), (FC - 0.8, b)), out)
    # The front under the roof's overhang, a panel and a slit to each of its three windows.
    for i, (a, b) in enumerate(((-13.9, -4.75), (-4.65, 4.65), (4.75, 13.9))):
        ak.panel(add, m, tier, f"front{i}", ak.rect("z", z1, (a, FC + 0.1), (b, top)), "+z", slit=(((a + b) / 2, mid, z1), 4.0))
    return parts


def grime(p):
    """The dirt on the ship (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.66 + 0.34 * max(0.0, min(1.0, (p[1] - WATER + 1) / 7))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepDogfish"
    m = materials()
    m.update(ak.materials())
    builds = (("body", build_body), ("aft_cabin", build_aft_cabin), ("aft_cargo", build_aft_cargo), ("aft_turrets", build_aft_turrets),
              ("fore_seats", build_fore_seats), ("fore_turrets", build_fore_turrets), ("armour_scrap", lambda m: build_armour(m, "scrap")),
              ("armour_plates", lambda m: build_armour(m, "plates")))
    used, objects = [], {}
    for name, build in builds:
        parts = build(m)
        if name == "body":
            rudder = join("rudder", taken(parts, "rudder"))
            bake_vertex_ao(rudder)
            used += export_part(rudder, prefix, os.path.join(OUT_DIR, "madbeep_dogfish_rudder.mesh"), RUDDER, grime)
        ob = objects[name] = join(name, parts)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_dogfish_{name}.mesh"), grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_dogfish.material"), prefix, used, OUT_DIR)
    hawse, turn, origin, _ = anchor()
    anchorkit.report("Dogfish", 0, "basic", ANCHOR_SCALE, hawse, turn, origin)

    if PICTURE:
        picture([objects["body"]], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        extras = [name for name, _ in builds[1:]]

        def show(names):
            for name in extras:
                objects[name].hide_render = name not in names

        show(())
        screw = fitted_screw("large-stock", SCREW, SCREW_RADIUS)
        _, turn, origin, _ = anchor()
        anchorkit.show_stowed("basic", anchorkit.materials(), turn, origin, ANCHOR_SCALE)
        render(cam, PREVIEW, views(5.6), target=(0, 18, 0))
        render(cam, PREVIEW, [("-anchor", (55, 24, 140))], target=(8, 12, 95))
        render(cam, PREVIEW, [("-anchor-deck", (-6, 46, 80))], target=(4, 19, 99))
        render_helm(cam, PREVIEW, [(rudder, rudder.matrix_world.copy(), RUDDER, None), (screw, screw.matrix_world.copy(), None, SCREW)],
                    (45, -30, -160), (0, -8, -102))
        for suffix, names in (("-a", ("aft_cabin", "fore_seats")), ("-b", ("aft_cargo", "fore_turrets")), ("-c", ("aft_turrets",))):
            show(names)
            render(cam, PREVIEW, [(suffix, (120, 110, 150)), (suffix + "-rear", (-110, 100, -190))], target=(0, 18, 0))
        # The armour: the scrap plates alone; the armour plates with the gun tubs fore and aft, to show them clear.
        for suffix, names in (("-scrap", ("armour_scrap",)), ("-plates", ("armour_plates", "aft_turrets", "fore_turrets"))):
            show(names)
            render(cam, PREVIEW, [(suffix + s, eye) for s, eye in views(5.6)], target=(0, 18, 0))


main()
