"""Builds the Biter in Blender (headless): a town's gate taken apart and driven away. The gate's frame, two square posts and a head beam with a
hazard board in each corner, is the front wall of a closed cab: before the driver one leaf with a slit, before the passenger a piece of the
portcullis. Ahead of it two heavy rails make an open cradle in which the engine stands on its bearers as it is; the stubs of two more posts end
them as a ram, held up by the gate's chains from the head beam's ends. The walkway behind is the load bed, a tall leaf of the gate on its left, a lashed timber on its
right, the ribbed ramp for a tail gate.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/biter/build.py -- art/textures mod [--no-ao] [--picture <png>] [--icons mod/icons]

Writes madbeep_biter_<name>.mesh and madbeep_biter_b.material: the body; axles (the stock suspension) and axles_lifted (the off-road and the long
springs'); airbox (what fills the cradle ahead of a short engine); the bed's kits seats, cargo and turret (bed.py); armour_scrap,
armour_plates and armour_heavy (armour.py). --picture draws the vehicle from above for its window, --icons the bed's kits. Parts come
from kits/gatekit.py and ironwork.py, the measures from plan.py.

Drawn in the vehicle's space (units of 10 cm; x across, +x the left, y up, z forward; the physics box 25 by 9 by 62 round the origin): the wheels
rest at (+-10.6, -3) and z 18 and -17, radius 4.84, the ground is at y -7.84. What the code places too: SEATS, the engines' underside BED (their
middles at z 14, the V12s' at 16.2), the lamps LAMP, the exhausts PIPE, the bed's floor DECK from z -5.9 to -29, the benches' riders BENCH_X and
BENCH_ZS, the guns GUNS over GUN_FLOOR.
"""
import math
import os
import random
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (ARGS, OUT_DIR, PICTURE, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, steering_wheel,  # noqa: E402
                             suspension_frame, tiled_material, vary, write_tiled_materials)
from common.formkit import V, bolts, cut, grid, grime, revolve, sweep  # noqa: E402
from kits.gatekit import ball, beam, corner_bolts, cutter, Face, hbeam, horn, lashing, panel, rect, rod, worn  # noqa: E402
from vehicles.biter.armour import build_heavy, build_plates, build_scrap  # noqa: E402
from vehicles.biter.bed import build_cargo, build_seats, build_turret  # noqa: E402
from vehicles.biter.ironwork import (chain, cross_lashing, cross_mark, curve, hoop, links, portcullis, post_cap, ring, slot_window, stirrup, strap_hinge,  # noqa: E402
                                     stripes)
from vehicles.biter.plan import (BED, CUSHION_Z, DECK, DECK_BACK, DECK_FRONT, EYES, FLOOR, FRONT_Z, G, HEAD_Y, HUB, LAMP, PIPE, POST_TOP, POST_X, RAIL_H,  # noqa: E402
                                 RAIL_W, RAIL_X, REAR_Z, RIBS, SEAT_TOP, SEATS, SIDES, STAY, TALL, TURN, UP, WELL, collector, rail_y, roof_y, side_face)

rng = random.Random(11)

# --- the frame ----------------------------------------------------------------------------------------------------------------------------

def frame(m, add):
    """The gate's sill beam, the deep sills either side of the crew, the rails under the bed and the beam that joins them."""
    add(hbeam("gate_foot", [(-8.9, -3.05, 6.0), (8.9, -3.05, 6.0)], 2.2, 2.1, m, flange=0.5, web=0.6, edge=0.13))
    for s in SIDES:
        add(hbeam(f"sill{s}", [(s * 9.7, -2.95, -6.0), (s * 9.7, -2.95, 5.0)], 1.8, 2.6, m, flange=0.5, web=0.55, edge=0.13))
        add(hbeam(f"bed_rail{s}", [(s * 5.0, -1.55, -5.6), (s * 5.0, -1.55, -28.6)], 1.6, 2.0, m, flange=0.46, web=0.5, edge=0.1))
        # The step under the door.
        add(worn(box(f"step{s}", (min(s * 10.1, s * 12.4), -5.75, -2.9), (max(s * 10.1, s * 12.4), -5.25, 1.7), m["timber"], 0.1), m, "bare"))
        for z in (-2.3, 1.1):
            add(beam(f"step_arm{s}{z}", (s * 10.4, -5.95, z), (s * 12.3, -5.95, z), 0.7, 0.42, m, "iron"))
            add(beam(f"step_hanger{s}{z}", (s * 10.55, -3.9, z), (s * 10.55, -6.0, z), 0.7, 0.5, m, "iron", up=(0, 0, 1)))
    add(beam("cross_mid", (-10.8, -2.55, -6.5), (10.8, -2.55, -6.5), 1.5, 2.4, m, edge=0.14))
    # The gearbox's case under the floor and the shaft back.
    add(worn(hull("gearbox", [(x, y, z) for z, k in ((5.0, 1.7), (-2.4, 1.2)) for x in (-k, k) for y in (-3.9, -1.9)], m["dark"], 0.2), m))


# --- the cradle -----------------------------------------------------------------------------------------------------------------------------

def cradle(m, add, more):
    """Two deep rails from the gate's foot to the ram with bars across under them, and on the bars the two timber baulks every engine stands on."""
    for s in SIDES:
        x = s * RAIL_X
        add(hbeam(f"cradle{s}", [(x, rail_y(7.3), 7.3), (x, rail_y(26.0), 26.0)], RAIL_W, RAIL_H, m, flange=0.5, web=0.55, edge=0.14))
        shoe = Face((x, rail_y(7.4), 7.95), (1, 0, 0), (0, 1, 0))
        add(panel(f"rail_shoe{s}", shoe, rect(-1.55, 1.55, -2.1, 2.1, 0.4), 0.6, m, "iron", border=0, edge=0.1))
        add(bolts(f"shoe_bolts{s}", [(shoe.at(a, b), (0, 0, 1)) for a in (-1.15, 1.15) for b in (-1.3, 0.0, 1.3)], m["steel"], 0.26, 0.24))
        for i, z in enumerate((11.2, 14.8, 21.6)):
            y = rail_y(z)
            add(box(f"stiff{s}{i}", (min(x + s * 0.2, x + s * 0.78), y - 1.2, z - 0.2), (max(x + s * 0.2, x + s * 0.78), y + 1.2, z + 0.2), m["steel"], 0))
    for i, z in enumerate((10.2, 14.6, 22.4)):
        y = rail_y(z) - RAIL_H / 2 - 0.42
        # The last two end short of the turned wheels.
        end = 7.2 if i == 0 else 6.7
        add(beam(f"bar{i}", (-end, y, z), (end, y, z), 1.2, 0.9, m, "iron", edge=0.13))
        add(bolts(f"bar_bolts{i}", [((s * (RAIL_X + d), y - 0.45, z), (0, -1, 0)) for s in SIDES for d in (-0.6, 0.6)], m["steel"], 0.24, 0.2))
        # Packing between the bar and the baulks, and the iron that holds them down.
        for s in SIDES:
            if i == 0:
                add(box(f"pack{s}", (s * 1.35 - 0.42, y + 0.3, z - 0.5), (s * 1.35 + 0.42, BED - 0.7, z + 0.5), m["steel"], 0.05))
            if i != 1:
                more(hoop(f"baulk_tie{i}{s}", (s * 1.35, BED - 0.5, z + 0.98), (0, 0, 1), 1.0, 0.92, m, 0.55, 0.12, "steel", nuts=False))
    for s in SIDES:
        add(beam(f"baulk{s}", (s * 1.35, BED - 0.47, 8.0), (s * 1.35, BED - 0.47, 23.4), 1.0, 0.92, m, "timber", edge=0.12))
    # The shaft out of the gate's wall that takes any engine's flywheel.
    add(worn(revolve("shaft_nose", (0, 1.4, 6.9), (0, 0, 1), [(0, 2.0), (0.5, 2.0), (0.55, 1.6), (1.2, 1.35), (1.25, 0.7), (4.6, 0.7), (4.65, 0.45)], m["steel"], 18), m, width=0.08))
    add(bolts("shaft_bolts", [((math.cos(a) * 1.75, 1.4 + math.sin(a) * 1.75, 7.4), (0, 0, 1)) for a in (math.tau * k / 8 for k in range(8))], m["iron"], 0.18, 0.14))


def knees(m, add, more):
    """The plate knees that hold the gate to the rails, the engine's outlets hidden behind them: out of each comes one short fat pipe over the wheel."""
    for s in SIDES:
        face = side_face(s, 6.42)
        outline = [(-s * z, y) for z, y in ((7.9, 0.6), (14.9, 0.9), (14.9, 2.1), (10.4, 7.5), (8.55, 7.9))]
        add(panel(f"knee{s}", face, outline, 0.55, m, "taupe", field="taupe2", border=0.62, sink=0.16, slope=0.16, edge=0.13))
        # The angle irons that hold it: along the rail's top and up the gate.
        add(beam(f"knee_foot{s}", (s * 6.3, rail_y(8.2) + RAIL_H / 2 + 0.16, 8.2), (s * 6.3, rail_y(15.0) + RAIL_H / 2 + 0.16, 15.0), 1.1, 0.36, m, "iron"))
        add(bolts(f"knee_bolts{s}", [((s * 6.72, rail_y(z) + RAIL_H / 2 + 0.34, z), (0, 1, 0)) for z in (9.0, 11.4, 13.8)], m["steel"], 0.24, 0.2))
        x, y, z = s * 6.42, 3.55, 11.0
        add(worn(revolve(f"pipe_flange{s}", (x - s * 0.1, y, z), (s, 0, 0), [(0, 1.62), (0.42, 1.62), (0.46, 1.2), (0.9, 1.15)], m["iron"], 20), m, width=0.07))
        add(bolts(f"pipe_bolts{s}", [((x + s * 0.32, y + math.sin(a) * 1.38, z + math.cos(a) * 1.38), (s, 0, 0)) for a in (math.tau * (k + 0.5) / 6 for k in range(6))],
                  m["steel"], 0.2, 0.18))
        px, py, pz = PIPE
        path = curve([(x - s * 0.4, y, z), (x + s * 0.9, y + 0.02, z), (s * 8.7, y + 0.55, z - 0.18), (s * px, py, pz)], 0.4)
        n = len(path) - 1
        add(horn(f"pipe{s}", path, [0.98 + 0.27 * (k / n) ** 2 for k in range(n + 1)], m["burnt"], 0.17, sides=16))
        # Its hanger from the post.
        add(beam(f"pipe_arm{s}", (s * 9.2, 5.6, 7.6), (s * 9.05, 5.3, 9.9), 0.5, 0.3, m, "iron"))


def cooler(m, add, more):
    """The cooler at the cradle's front end between two knees on the rails: a thick frame with louvres that stand open, its cap beside the middle."""
    face = Face((0, 3.15, 25.3), (1, 0, 0), (0, 1, 0))
    add(panel("cooler", face, rect(-4.45, 4.45, -2.75, 2.75, cuts=(0, 0, 1.3, 1.3)), 1.45, m, "blue", field="dark", border=0.72, sink=0.75, slope=0.04, edge=0.16))
    for i in range(5):
        y = -1.72 + i * 0.86
        w = 3.68 if i < 4 else 3.2
        add(beam(f"louvre{i}", face.at(-w, y, -0.12), face.at(w, y, -0.12), 0.95, 0.2, m, "steel", up=(0, 0.72, 0.69), edge=0.05))
    add(corner_bolts("cooler_bolts", face, rect(-4.45, 4.45, -2.75, 2.75, cuts=(0, 0, 1.3, 1.3)), 0.36, m, radius=0.25, apart=2.0))
    add(worn(revolve("cooler_neck", (-2.2, 5.75, 24.55), (0, 1, 0), [(0, 0.62), (0.45, 0.62), (0.5, 0.86), (0.95, 0.86), (1.0, 0.45), (1.2, 0.4)], m["steel"], 14), m, width=0.06))
    add(beam("cooler_bar", (-5.0, 0.05, 24.55), (5.0, 0.05, 24.55), 1.5, 0.9, m, "iron", edge=0.12))
    for s in SIDES:
        top = rail_y(24.5) + RAIL_H / 2
        add(worn(hull(f"cooler_knee{s}", [(s * x, y, z) for z in (24.2, 24.9) for x, y in ((4.3, top - 0.1), (6.4, top - 0.1), (6.4, top + 0.35), (4.75, 4.6), (4.3, 4.6))], m["iron"], 0.08), m))


def airbox(m, add, more):
    """What stands in the cradle ahead of an engine shorter than it: the duct that brings the cooler's air to its fan, and on it the header tank
    under two straps. In the vehicle's space."""
    n = 28
    rows = []
    # From a rounded rectangle at the cooler to a round mouth at the fan.
    for z, w, y0, y1, k in ((23.8, 4.0, 0.75, 5.5, 7.0), (23.1, 4.0, 0.75, 5.5, 7.0), (21.6, 3.7, 0.8, 5.7, 4.5), (19.9, 3.05, 1.0, 6.2, 2.6), (18.9, 2.75, 1.05, 6.4, 2.0), (18.35, 2.72, 1.05, 6.42, 2.0)):
        row = []
        for i in range(n):
            a = math.tau * i / n
            c, s = math.cos(a), math.sin(a)
            e = 2.0 / k
            row.append((w * math.copysign(abs(c) ** e, c), (y0 + y1) / 2 + (y1 - y0) / 2 * math.copysign(abs(s) ** e, s), z))
        rows.append(row)
    add(grid("duct", rows, m["taupe2"], 0.22, closed=True, outward=(0, 3.4, 21.5)))
    add(worn(revolve("duct_rim", (0, 3.73, 18.2), (0, 0, 1), [(0, 2.82), (0, 3.08), (0.6, 3.08), (0.6, 2.82), (0, 2.82)], m["iron"], 30, thickness=0), m))
    seam = [(x, y, 23.1) for x, y, _ in rows[1]]
    add(sweep("duct_band", [(x * 1.0, y, z) for x, y, z in seam], [(0.0, -0.4), (0.2, -0.4), (0.2, 0.4), (0.0, 0.4)], m["iron"], closed=True, up=(0, 0, 1), edge=0.05))
    # The tank across on two saddles.
    y, z = 7.0, 21.4
    add(worn(revolve("header", (-2.9, y, z), (1, 0, 0), [(0, 0.45), (0.15, 0.85), (0.45, 1.05), (5.35, 1.05), (5.65, 0.85), (5.8, 0.45)], m["blue"], 20), m, width=0.06))
    for x in (-1.9, 1.9):
        add(worn(revolve(f"header_strap{x}", (x - 0.3, y, z), (1, 0, 0), [(0, 1.15), (0.6, 1.15)], m["iron"], 20), m, width=0.05))
        add(worn(hull(f"saddle{x}", [(x + a, yy, z + b * k) for a in (-0.38, 0.38) for b in (-1, 1) for yy, k in ((5.0, 1.45), (6.3, 1.0))], m["iron"], 0.07), m))
    add(worn(revolve("header_cap", (0.6, y + 0.9, z), (0, 1, 0), [(0, 0.5), (0.35, 0.5), (0.4, 0.68), (0.75, 0.68)], m["steel"], 12), m, width=0.05))
    add(rod("header_pipe", (-2.2, y, 22.2), (-2.2, 5.9, 24.3), 0.24, m["steel"], 8))


# --- the ram ------------------------------------------------------------------------------------------------------------------------------

def ram(m, add, more):
    """The stubs of two of the gate's posts on the rails' ends, a forged head on each, and the gate's threshold hung across under them. A
    chain on either side holds it up: once round the head beam's end, shackled on itself, and down to the ram."""
    z0, z1, w, h = 25.5, 30.35, 3.5, 4.2
    y = rail_y(28.0) - 0.05
    for s in SIDES:
        x = s * RAIL_X
        add(hbeam(f"ram{s}", [(x, y, z0), (x, y, z1)], w, h, m, "blue", flange=0.85, web=1.0, edge=0.18))
        a, b = w / 2 + 0.18, h / 2 + 0.18
        pts = [(x + i * a, y + j * b, z) for i in SIDES for j in SIDES for z in (z1 - 0.1, z1 + 0.3)]
        pts += [(x + i * 0.75, y + b_, z1 + 1.75) for i in SIDES for b_ in (-1.7, 0.7)]
        add(worn(hull(f"ram_head{s}", pts, m["steel"], 0.2), m))
        more(hoop(f"ram_band{s}", (x, y, 30.02), (0, 0, 1), w, h, m, 0.42, 0.24, nuts=False))
        more(cross_lashing(f"ram_tie{s}", (x, 27.4), w, 2.7, y + h / 2, y - h / 2 - 2.77, m, 2, 0.28))
        # The chain's lug.
        lug = (x + s * 0.3, y + h / 2, 26.35)
        add(worn(hull(f"ram_lug{s}", [(lug[0] + a_, lug[1] + b_, lug[2] + c_) for a_ in (-0.3, 0.3) for b_, c in ((-0.1, 1.0), (1.0, 0.45)) for c_ in (-c, c)], m["iron"], 0.1), m))
        eye = (lug[0], lug[1] + 1.05, lug[2] - 0.25)
        add(ring(f"ram_ring{s}", eye, (1, 0, 0.0), 0.55, 0.17, m["steel"], 12, 6))
        top, foot = (V((s * p[0], *p[1:])) for p in STAY)
        add(chain(f"stay{s}", top, foot, m, "iron", pitch=1.36, wire=0.21, width=0.6, sag=0.35))
        mid, high = V(G(s * STAY[0][0], HEAD_Y, 0.15)), V(UP).normalized()
        ahead = V((1, 0, 0)).cross(high)
        start = math.atan2((top - mid).dot(high), (top - mid).dot(ahead))
        add(links(f"turn{s}", [mid + (ahead * math.cos(a) + high * math.sin(a)) * TURN for a in (start + math.tau * k / 8 for k in range(9))], m, "iron", 0.21, 0.6))
        add(ring(f"shackle{s}", top + (foot - top).normalized() * 0.45, (1, 0, 0), 0.62, 0.2, m["steel"], 12, 6))
    low = y - h / 2 - 1.42
    add(hbeam("threshold", [(-10.6, low, 27.4), (10.6, low, 27.4)], 2.7, 2.7, m, "iron", flange=0.62, web=0.7, edge=0.16))
    for s in SIDES:
        add(worn(hull(f"threshold_end{s}", [(s * a, low + b * k, 27.4 + c * k) for a, k in ((10.4, 1.5), (11.2, 1.5), (11.9, 0.9)) for b in SIDES for c in SIDES], m["steel"], 0.16), m))
    # A tow ring in its middle.
    add(worn(box("tow_plate", (-0.9, low - 1.0, 28.65), (0.9, low + 1.0, 29.05), m["steel"], 0.1), m))
    add(ring("tow_ring", (0, low - 0.5, 29.35), (0.25, 0.35, 1), 0.75, 0.2, m["iron"], 14, 6))


# --- the gate -----------------------------------------------------------------------------------------------------------------------------

def gate(m, add, more):
    """The gate's frame, the cab's front wall: posts of an H section that stand out over the head beam, a hazard board in each corner; the driver's
    leaf with its slit and the passenger's portcullis, both set ahead toward the middle."""
    for s in SIDES:
        add(hbeam(f"post{s}", [G(s * POST_X, -4.2), G(s * POST_X, POST_TOP[s])], 2.5, 2.5, m, "blue", up=(0, 0, 1), flange=0.62, web=0.75, edge=0.18))
        more(post_cap(f"post_cap{s}", G(s * POST_X, POST_TOP[s]), m, 3.05, 3.05, 0.45, up=UP))
        x, y, z = G(s * POST_X, -3.6)
        add(worn(hull(f"post_foot{s}", [(x + a, y + b, z + d) for b, a0, d0 in ((-0.9, 1.75, 1.85), (1.3, 1.75, 1.85), (2.1, 1.4, 1.4)) for a in (-a0, a0) for d in (-d0, d0)],
                      m["iron"], 0.2), m))
        add(bolts(f"foot_bolts{s}", [((x + a, y + 0.6 * b + 0.25, z + 1.85), (0, 0, 1)) for a in (-1.15, 1.15) for b in SIDES], m["steel"], 0.27, 0.22))
    add(hbeam("head", [G(-13.1, HEAD_Y, 0.15), G(13.0, HEAD_Y, 0.15)], 2.1, 2.3, m, "iron", up=UP, flange=0.56, web=0.65, edge=0.16))
    for s in SIDES:
        board = Face(G(s * 7.05, HEAD_Y + 0.05, 1.5), (1, 0, 0), UP)
        outline = rect(-1.95, 1.95, -1.7, 1.7)
        add(panel(f"board{s}", board, outline, 0.5, m, "blue" if s < 0 else "dark", border=0, edge=0.12))
        more(cross_mark("board_x", board, 0.0, 0.0, 1.85, 0.85, m) if s < 0 else stripes("board_s", board, rect(-1.75, 1.75, -1.5, 1.5), m, 0.92, 0.86, 0.9))
        add(corner_bolts(f"board_bolts{s}", board, outline, 0.34, m, radius=0.24, height=0.22, lift=0.1))
    # The driver's leaf, from the post to the middle a little further ahead, hung on the post.
    a, b = V((-8.95, 0, 0)), V((-0.7, 0, 0.55))
    x, y, z = G(-4.82, 0, 0.95)
    leaf = Face((x, y, z), tuple(b - a), UP)
    outline = rect(-4.1, 4.1, 1.4, 10.75, cuts=(0, 0, 0.0, 1.3))
    plate = panel("leaf", leaf, outline, 1.05, m, "taupe", field="taupe2", border=1.0, sink=0.28, slope=0.3, edge=0.2)
    lip = slot_window("leaf_slit", plate, leaf, (0.1, EYES), 4.9, 0.98, m, lip=0.52, out=0.4)
    add(plate)
    add(lip)
    add(corner_bolts("leaf_bolts", leaf, outline, 0.5, m, radius=0.32))
    more(strap_hinge("leaf_hinge", leaf, (-4.0, 6.4), 4.6, 1.9, m, 1.05))
    # The passenger's: the cab's wall with its opening, the portcullis before it.
    wall = Face(G(4.85, 0, 0.45), (1, 0, 0), UP)
    back = panel("grate_wall", wall, rect(-4.15, 4.15, 1.4, 10.75), 0.6, m, "iron", border=0, edge=0.1)
    cut(back, cutter("grate_hole", wall, [(p, q + EYES - 0.35) for p, q in rect(-2.7, 2.7, -1.25, 1.25, 0.3)], m))
    add(back)
    grate = Face(G(4.8, 0, 1.45), (8.0, 0, -0.55), UP)
    more(portcullis("grate", grate, (-3.4, -1.7, 0.0, 1.7, 3.4), (3.6, 5.8, 8.0, 10.2), m, "steel", radius=0.34, joint=0.64, spike=1.9))
    for i, v in enumerate((5.8, 10.2)):
        for u in (-3.4, 3.4):
            add(rod(f"grate_arm{i}{u}", grate.at(u, v), grate.at(u, v, -1.2), 0.3, m["iron"], 7))
    add(hbeam("mid_post", [G(0, -0.8, 0.75), G(0, 11.1, 0.75)], 1.5, 1.7, m, "iron", up=(0, 0, 1), flange=0.42, web=0.5, edge=0.13))
    # The wall under them, between the engine and the crew's feet.
    low = Face(G(0, 0, 0.35), (1, 0, 0), UP)
    add(panel("fire_wall", low, rect(-8.8, 8.8, -0.8, 1.9), 0.6, m, "iron", border=0, edge=0.1))
    lamps(m, add)


def lamps(m, add):
    """The two lamps, each a caged box with a hood on an arm out of its post."""
    y, z = LAMP[1:]
    for s in SIDES:
        x = s * LAMP[0]
        face = Face((x, y, z), (1, 0, 0), (0, 1, 0))
        add(panel(f"lamp{s}", face, rect(-1.35, 1.35, -1.2, 1.2, 0.35), 1.8, m, "iron", field="glow", border=0.32, sink=0.24, slope=0.06, edge=0.1))
        for dy in (-0.36, 0.36):
            add(beam(f"lamp_bar{s}{dy}", (x - 1.15, y + dy, z + 0.03), (x + 1.15, y + dy, z + 0.03), 0.18, 0.2, m, "dark", edge=0.03))
        add(worn(hull(f"lamp_hood{s}", [(x + a, y + 1.13 + b, z + c) for a in (-1.5, 1.5) for b, c in ((0.0, 0.7), (0.22, 0.7), (0.0, -1.9), (0.3, -1.9))], m["iron"], 0.06), m))
        add(beam(f"lamp_arm{s}", (s * 10.2, y - 0.1, G(0, y)[2] + 0.3), (x - s * 0.2, y - 0.1, z - 1.0), 0.9, 0.9, m, "iron"))


# --- the cab ------------------------------------------------------------------------------------------------------------------------------

def cab(m, add, more):
    """Closed all round: a leaf of the gate for a door on either side with a slit at the rider's eyes, corner posts behind, a plated roof on ribs, the
    back wall; in it two seats of bent plate, the wheel, pedals, levers."""
    add(box("floor", (-8.7, FLOOR - 0.3, -5.6), (8.7, FLOOR, 6.4), m["dark"], 0.05))
    for s in SIDES:
        face = side_face(s, 9.6, 0.25)
        outline = [(-s * (z - 0.25), y) for z, y in ((4.55, -1.5), (5.65, 10.75), (-3.9, 10.25), (-5.0, 9.3), (-5.0, 0.2), (-3.4, -1.5))]
        plate = panel(f"door{s}", face, outline, 0.95, m, "taupe", field="taupe2", border=1.0, sink=0.26, slope=0.28, edge=0.18)
        lip = slot_window(f"door_slit{s}", plate, face, (-s * (0.2 - 0.25), EYES), 3.5, 0.95, m, lip=0.46, out=0.36)
        add(plate)
        add(lip)
        for i, y in enumerate((1.3, 6.9)):
            more(strap_hinge(f"door_hinge{s}{i}", face, (-s * (4.75 - 0.25), y), 5.0 if i else 5.6, 1.8, m, 1.05, way=s))
        add(box(f"jamb{s}", (min(s * 8.3, s * 8.75), -1.6, -5.3), (max(s * 8.3, s * 8.75), 10.3, -2.9), m["iron"], 0.05))
        # The drop bar that shuts it, in two hooks.
        add(beam(f"door_bar{s}", face.at(s * 0.6, 4.15, 0.55), face.at(s * 5.7, 4.15, 0.55), 0.62, 0.95, m, "timber", up=(0, 1, 0), edge=0.1))
        for u in (1.5, 4.3):
            more([o for o in stirrup(f"door_hook{s}{u}", face.at(s * u, 4.15, 0.55), (0, 0, 1), 0.66, 0.62, -0.5, m, 0.5, 0.16)][:1])
        add(hbeam(f"back_post{s}", [(s * 9.45, -1.8, -5.55), (s * 9.45, 10.7, -5.55)], 1.5, 1.4, m, "iron", up=(0, 0, 1), flange=0.4, web=0.5, edge=0.12))
        add(beam(f"cant{s}", (s * 9.45, roof_y(-6.0) - 0.66, -6.0), (s * 9.45, roof_y(6.5) - 0.66, 6.5), 1.12, 0.6, m, "iron", edge=0.12))
    # The roof's two plates, lapped, and its ribs.
    for i, (x0, x1, z0, z1, drop, mat) in enumerate(((-10.35, 0.4, -6.7, 6.4, 0.08, "iron"), (-0.2, 10.35, -6.5, 6.25, 0.0, "taupe2"))):
        add(worn(hull(f"roof{i}", [(x, roof_y(z) - d, z) for x in (x0, x1) for z in (z0, z1) for d in (drop, 0.42 + drop)], m[mat], 0.1), m))
    for i, z in enumerate(RIBS):
        add(beam(f"rib{i}", (-10.1, roof_y(z) + 0.1, z), (10.1, roof_y(z) + 0.1, z), 0.95, 0.55, m, "iron", edge=0.12))
        add(bolts(f"rib_bolts{i}", [((x, roof_y(z) + 0.37, z), (0, 1, 0)) for x in (6.3, 9.3)], m["steel"], 0.26, 0.2))
    # The back wall.
    back = Face((0, 0, -6.0), (-1, 0, 0), (0, 1, 0))
    plate = panel("bulkhead", back, rect(-8.75, 8.75, -1.6, 10.4), 0.7, m, "taupe", field="taupe2", border=1.0, sink=0.22, slope=0.24, edge=0.14)
    lip = slot_window("back_slit", plate, back, (0, EYES), 4.4, 0.9, m, lip=0.44, out=0.32)
    add(plate)
    add(lip)
    for x in (-4.6, 4.6):
        add(beam(f"back_rib{x}", (x, 0.4, -6.2), (x, 10.2, -6.2), 1.0, 0.55, m, "iron", up=(0, 0, 1), edge=0.1))
    for i, (x, _, _) in enumerate(SEATS):
        seat(m, add, i, x)
    # The dash, a bar from wall to wall with what the driver needs hung on it.
    add(rod("dash", (-8.8, 5.0, 4.3), (8.8, 5.0, 4.3), 0.42, m["steel"], 10))
    dx = SEATS[0][0]
    add(worn(box("gauges", (dx - 1.7, 4.75, 4.0), (dx + 1.7, 6.25, 4.9), m["iron"], 0.16), m))
    for i, x in enumerate((dx - 0.8, dx + 0.8)):
        add(cylinder(f"gauge{i}", (x, 5.45, 3.97), 0.52, 0.16, m["steel"], axis="z", segments=14, bevel=0.03))
    steering_wheel(add, SEATS[0], 1.7, 0.2, m["edge"], m["dark"], 4.4, spokes=5, spoke_mat=m["steel"], boss_mat=m["iron"])
    for i, x in enumerate((-0.9, 0.5)):
        add(rod(f"lever{i}", (x, FLOOR, 0.9), (x + 0.1, 2.7 - i * 0.7, 1.7), 0.18, m["steel"], 7))
        add(ball(f"knob{i}", (x + 0.1, 2.9 - i * 0.7, 1.75), 0.4, m["leather"], detail=2))
    for i, x in enumerate((dx - 1.0, dx + 0.1, dx + 1.2)):
        add(beam(f"pedal{i}", (x, -0.9, 5.2), (x, 0.1, 5.75), 0.7, 0.2, m, "steel", up=(0, -0.4, 1), edge=0.05))


def seat(m, add, i, x):
    """A seat of a bent plate with hide over it: the cushion where the low poses sit, the back just behind them."""
    t, z = SEAT_TOP, CUSHION_Z
    add(worn(box(f"seat_box{i}", (x - 2.1, FLOOR, z - 2.1), (x + 2.1, t - 0.9, z + 1.7), m["iron"], 0.12), m))
    add(box(f"cushion{i}", (x - 2.45, t - 1.0, z - 2.3), (x + 2.45, t, z + 2.3), m["leather"], 0.4))
    add(hull(f"seat_back{i}", [(x + a, y, zz) for a in (-2.35, 2.35) for y, zz in ((t - 0.2, z - 2.5), (t + 5.6, z - 3.45), (t - 0.2, z - 1.7), (t + 5.6, z - 2.65))],
             m["leather"], 0.32))


# --- the hide -----------------------------------------------------------------------------------------------------------------------------

def hide(m, add, more):
    """The hide over the roof's right half and more: tied over the head beam at two places, its end hanging down there before the driver's leaf; its
    hem hangs over the right and the back edge, its left edge is stretched to the roof's side with ropes."""
    front, right = 6.4, -10.45
    crest = HEAD_Y + 1.42

    def top(x, z):
        roof = y = roof_y(z) + 0.12
        for r in RIBS:
            y = max(y, roof + 0.52 * math.exp(-((z - r) / 1.15) ** 2))
        if z > 3.6:
            t = min(1.0, (z - 3.6) / (front - 3.6))
            y += (crest - roof) * t * t * (3 - 2 * t)
        fold = noise.noise(Vector((x * 0.35, z * 0.45, 3.3)))
        return y + 0.1 + 0.2 * abs(fold) + 0.09 * math.sin(z * 2.3 + x * 0.8 + 3.0 * fold)

    def edge(z):
        return 4.6 + 1.1 * noise.noise(Vector((z * 0.35, 9.0, 2.0))) + 0.3 * noise.noise(Vector((z * 1.7, 4.0, 2.0)))

    rows, nv, nu, back = [], 22, 14, -6.95
    for j in range(nv + 4):
        z = front + (back - front) * min(1.0, j / nv)
        over = max(0, j - nv)
        row = []
        for i in range(-4, nu + 1):
            t = max(0, i) / nu
            x = right + (edge(z) - right) * t
            y = top(x, z)
            p = V((x, y, z))
            if i < 0:
                hang = 1.35 + 0.75 * noise.noise(Vector((z * 0.5, 3.0, 1.7))) + 0.3 * noise.noise(Vector((z * 1.9, 5.0, 4.1)))
                k = -i
                p.x -= (0, 0.32, 0.46, 0.42, 0.3)[k]
                p.y = min(y, roof_y(z) + 0.4) - (0, 0.18, 0.5, 0.5 + 0.4 * hang, 0.5 + 0.75 * hang)[k]
            if over:
                fall = 1.5 + 0.9 * noise.noise(Vector((x * 0.45, 7.0, 2.2)))
                p.z -= (0, 0.28, 0.36, 0.3)[over]
                p.y -= (0, 0.35, 0.4 + 0.5 * fall, 0.5 + fall)[over]
            row.append(tuple(p))
        rows.append(row)
    add(grid("hide", rows, m["hide"], 0.22, outward=(-2, -30, 0)))
    for k, (x0, x1, za, zb) in enumerate(((-8.6, -4.4, 1.9, -2.7), (-2.6, 1.6, -2.2, -5.5))):
        def spot(a, b):
            x = x0 + (x1 - x0) * a + 0.28 * math.sin(4 * b + k)
            z = za + (zb - za) * b + 0.25 * math.sin(3.5 * a + 2 * k)
            return V((x, top(x, z) + 0.12, z))
        add(grid(f"patch{k}", [[tuple(spot(a / 6, b / 6)) for a in range(7)] for b in range(7)], m["leather"], 0.14, outward=(0, -30, 0)))
        for n in range(6):
            f = (n + 0.5) / 6
            for i, (at, off) in enumerate((((f, 0.0), (0, -0.07)), ((f, 1.0), (0, 0.07)), ((0.0, f), (-0.07, 0)), ((1.0, f), (0.07, 0)))):
                p, q = spot(at[0] - off[0], at[1] - off[1]), spot(at[0] + off[0], at[1] + off[1])
                add(rod(f"stitch{k}{n}{i}", tuple(p + Vector((0, 0.06, 0))), tuple(q + Vector((0, 0.05, 0))), 0.09, m["rope"], 5))
    # Ropes from its left edge to the roof's.
    for i, z in enumerate((2.0, -2.6, -5.8)):
        x = edge(z) - 0.5
        a, b = V((x, top(x, z) + 0.12, z)), V((10.3, roof_y(z - 0.7) + 0.15, z - 0.7))
        add(rod(f"guy{i}", tuple(a), tuple(b), 0.13, m["rope"], 6))
        add(rod(f"guy_down{i}", tuple(b), (10.42, roof_y(z) - 0.9, z - 0.75), 0.13, m["rope"], 6))
        add(ball(f"knot{i}", tuple(a), 0.3, m["rope"], detail=1))
    # The end over the beam.
    columns = []
    for i in range(15):
        x = -4.6 + 4.7 * i / 14
        tied = math.exp(-((x + 2.7) / 0.8) ** 2)
        end = 10.35 + 0.8 * noise.noise(Vector((x * 0.9, 4.0, 8.0))) + 0.35 * noise.noise(Vector((x * 2.6, 1.0, 3.0)))
        path = [(6.0, top(x, 6.0) + 0.1), (6.5, crest + 0.16), (7.6, crest + 0.3), (8.6, crest + 0.12), (9.05 - 0.2 * tied, crest - 0.7), (9.35 - 0.5 * tied, crest - 1.5),
                (9.5 - 0.3 * tied, 11.4), (9.45, end)]
        line = curve([(x + (0.25 * noise.noise(Vector((3.0, 2.0, i * 0.9))) if j > 4 and i in (0, 14) else 0), y, z + (0.13 * math.sin(x * 3.1 + 0.8) * (j - 3) / 4 if j > 3 else 0))
                      for j, (z, y) in enumerate(path)], 99)
        columns.append([tuple(p) for p in line])
    add(grid("hide_end", columns, m["hide"], 0.22, outward=(-2, 11.5, 7.6)))
    more(lashing("lace0", G(-2.7, HEAD_Y + 0.14, 0.3), (1, 0.06, 0), 2.6, 2.75, m, 5, 0.2, up=UP, rng=rng))
    more(lashing("lace1", G(1.9, HEAD_Y, 0.15), (1, 0.06, 0), 2.16, 2.36, m, 5, 0.2, up=UP, rng=rng))


# --- the bed ------------------------------------------------------------------------------------------------------------------------------

def bed(m, add, more):
    """The gate's walkway: planks in a frame ahead, a grating behind them, thick edge beams, the wheels' boxes, two beams across under it standing out."""
    inner = 8.25
    z0, z1 = DECK_FRONT, DECK_BACK
    add(box("deck_under", (-inner, DECK - 1.05, z1), (inner, DECK - 0.5, z0 - 0.3), m["dark"], 0.05))
    wz0, wz1, top = WELL
    for s in SIDES:
        add(worn(box(f"deck_edge{s}", (s * (inner - 0.4) - 0.5, DECK - 0.55, z1), (s * (inner - 0.4) + 0.5, DECK + 0.04, z0 - 0.3), m["steel"], 0.1), m))
        for name, za, zb in (("f", z0 - 0.7, wz1), ("r", wz0, z1)):
            add(box(f"deck_outer{name}{s}", (min(s * 8.2, s * 11.2), DECK - 0.38, zb + 0.05), (max(s * 8.2, s * 11.2), DECK - 0.04, za - 0.05), m["dark"], 0.05))
            add(hbeam(f"deck_side{name}{s}", [(s * 11.5, DECK - 1.0, za), (s * 11.5, DECK - 1.0, zb)], 1.5, 2.1, m, "steel", flange=0.48, web=0.55, edge=0.14))
        # The wheel's box, open below, with a rib over its top.
        add(worn(box(f"well_top{s}", (min(s * inner, s * 12.2), top - 0.3, wz0), (max(s * inner, s * 12.2), top, wz1), m["iron"], 0.14), m))
        add(box(f"well_wall{s}", (min(s * (inner + 0.03), s * (inner + 0.4)), DECK - 0.8, wz0 + 0.1), (max(s * (inner + 0.03), s * (inner + 0.4)), top - 0.16, wz1 - 0.1), m["iron"], 0.08))
        for z in (wz0, wz1):
            add(worn(box(f"well_end{s}{z}", (min(s * (inner + 0.1), s * 12.1), DECK - 0.35, z - 0.22), (max(s * (inner + 0.1), s * 12.1), top - 0.1, z + 0.22), m["iron"], 0.07), m))
        for i, z in enumerate((-13.6, -17.0, -20.4)):
            add(box(f"well_rib{s}{i}", (min(s * inner, s * (inner - 0.3)), DECK, z - 0.4), (max(s * inner, s * (inner - 0.3)), top - 0.3, z + 0.4), m["steel"], 0))
    split = -17.4
    for i, z in enumerate((z0 - 0.65, split, z1 + 0.45)):
        add(worn(box(f"deck_bar{i}", (-inner + 0.9, DECK - 0.46, z - 0.5), (inner - 0.9, DECK - 0.01, z + 0.5), m["steel"], 0.1), m))
    for i, (z, mat) in enumerate(((-9.0, "timber"), (-25.4, "timber"))):
        add(beam(f"viga{i}", (-12.35, -2.5, z), (12.35, -2.5, z), 1.8, 1.7, m, mat, edge=0.2))
        for s in SIDES:
            more(stirrup(f"viga_tie{i}{s}", (s * 5.0, -1.55, z), (0, 0, 1), 1.6, 0.6, -1.85, m, 0.8, 0.2)[:1])
    n = 8
    w = 2 * (inner - 0.92) / n
    for i in range(n):
        x0 = -(inner - 0.92) + w * i
        add(box(f"plank{i}", (x0 + 0.06, DECK - 0.5, split + 0.45 + rng.uniform(0, 0.12)), (x0 + w - 0.06, DECK - 0.05 + rng.uniform(-0.1, 0.0), z0 - 1.1), m["timber"], 0))
    k = 13
    for i in range(k):
        z = split - 1.0 - (split - 1.0 - (z1 + 1.35)) * i / (k - 1)
        add(box(f"grate{i}", (-inner + 0.85, DECK - 0.44, z - 0.19), (inner - 0.85, DECK - 0.08, z + 0.19), m["iron"], 0))
    for x in (-3.6, 0, 3.6):
        add(box(f"grate_x{x}", (x - 0.22, DECK - 0.6, z1 + 0.8), (x + 0.22, DECK - 0.14, split - 0.4), m["iron"], 0))
    # Lashing rings.
    for s in SIDES:
        for z in (-8.4, -26.4):
            add(ring(f"lash{s}{z}", (s * (inner - 0.4), DECK + 0.2, z), (1, 0, 0), 0.42, 0.11, m["steel"], 10, 5))
    tall_side(m, add, more)
    low_side(m, add, more)
    # What hangs under its front corners: the tank on the left, a chest on the right.
    add(worn(revolve("tank", (10.35, -3.55, -11.0), (0, 0, 1), [(0, 0.6), (0.2, 1.25), (0.55, 1.62), (4.1, 1.62), (4.4, 1.25), (4.6, 0.6)], m["blue"], 20), m, width=0.08))
    for z in (-10.3, -7.8):
        add(worn(revolve(f"tank_strap{z}", (10.35, -3.55, z), (0, 0, 1), [(0, 1.78), (0.75, 1.78)], m["iron"], 20), m, width=0.06))
    add(worn(revolve("tank_cap", (11.55, -2.5, -9.1), (0.75, 0.66, 0), [(0, 0.5), (0.4, 0.5), (0.45, 0.66), (0.8, 0.66)], m["steel"], 12), m, width=0.05))
    add(worn(box("chest", (-12.1, -4.95, -11.0), (-8.5, -1.75, -7.1), m["timber"], 0.12), m, "bare"))
    for z in (-10.4, -7.9):
        more(hoop(f"chest_band{z}", (-10.3, -3.35, z), (0, 0, 1), 3.6, 3.2, m, 0.6, 0.12, nuts=False))


def tall_side(m, add, more):
    """The left: one leaf of the gate laid on its side on the wheel's box, hung by its two hinges on a round post, held by an H post at its other end.
    What is left of its white marks points backwards; one corner is torn off."""
    leaf, low, high, half = TALL, 4.1, 11.5, 9.7
    outline = rect(-half, half, low, high, cuts=(1.4, 1.9, 0, 1.9))
    plate = panel("tall", leaf, outline, 1.35, m, "taupe", field="taupe2", border=1.35, sink=0.4, slope=0.45, edge=0.24)
    centre = (-4.4, (low + high) / 2)
    torn = [(6.4, 12.6), (6.9, 11.1), (7.5, 10.8), (7.8, 9.9), (8.7, 9.75), (8.6, 9.0), (9.25, 8.7), (11.0, 8.1), (11.0, 12.6)]
    lip = slot_window("tall_slot", plate, leaf, centre, 5.8, 1.45, m, lip=0.62, out=0.52, lift=-0.36)
    cut(plate, cutter("tall_torn", leaf, torn, m))
    add(plate)
    add(lip)
    add(corner_bolts("tall_bolts", leaf, outline, 0.68, m, radius=0.4, apart=3.4, skip=(0, 1, 4, 5, 6)))
    field = Face(leaf.at(0, 0, -0.4), leaf.u, leaf.v)
    for i in range(3):
        x, y, w, h, d = 0.4 + i * 2.35, centre[1], 1.2, 1.65, 1.3
        for k in SIDES:
            mark = [(x, y), (x + w, y), (x + w + d, y + k * h), (x + d, y + k * h)]
            add(panel(f"mark{i}{k}", Face(field.at(0, 0, 0.05), field.u, field.v), mark, 0.08, m, "white", border=0, edge=0))
    # The hinge post and the two bands round it.
    add(rod("hinge_post", leaf.at(-10.65, -2.6, -0.65), leaf.at(-10.65, 12.3, -0.65), 0.8, m["iron"], 16))
    add(ball("hinge_top", leaf.at(-10.65, 12.3, -0.65), 1.0, m["dark"], squash=0.7))
    add(worn(revolve("hinge_foot", leaf.at(-10.65, -0.2, -0.65), tuple(leaf.v), [(0, 1.35), (0.5, 1.35), (0.9, 0.95)], m["iron"], 16), m, width=0.08))
    for i, v in enumerate((low + 0.8, high - 0.8)):
        add(worn(revolve(f"hinge{i}", leaf.at(-10.65, v - 0.75, -0.65), tuple(leaf.v), [(0, 0.78), (0, 1.25), (1.5, 1.25), (1.5, 0.78)], m["iron"], 18), m, width=0.1))
        strip = [(-10.2, v - 0.58), (-4.9, v - 0.48), (-3.8, v), (-4.9, v + 0.48), (-10.2, v + 0.58)]
        add(panel(f"band{i}", Face(leaf.at(0, 0, 0.36), leaf.u, leaf.v), strip, 0.4, m, "iron", border=0, edge=0.1))
        add(bolts(f"band_bolts{i}", [(leaf.at(u, v, 0.36), leaf.w) for u in (-8.4, -5.2)], m["steel"], 0.34, 0.24))
    # A baulk under it on the wheel's box, its ledges and brace behind, and the post at the far end.
    add(beam("tall_chock", (11.0, WELL[2] + 0.05, WELL[1] - 0.4), (11.0, WELL[2] + 0.05, WELL[0] + 0.4), 1.7, 0.45, m, "timber", edge=0.1))
    rear = leaf.turned(1.35)
    for i, v in enumerate((low + 1.2, high - 1.25)):
        add(beam(f"ledge{i}", rear.at(-6.6 if i else -9.3, v, 0.22), rear.at(9.3, v, 0.22), 0.55, 1.3, m, "iron", up=tuple(leaf.v), edge=0.13))
    add(beam("brace", rear.at(-6.0, low + 2.0, 0.12), rear.at(6.9, high - 2.0, 0.12), 0.5, 1.2, m, "iron", up=tuple(leaf.v), edge=0.13))
    add(hbeam("tall_post", [rear.at(-7.6, -2.2, 1.0), rear.at(-7.6, 9.2, 1.0)], 1.5, 1.5, m, "iron", up=tuple(rear.w), flange=0.42, web=0.5, edge=0.12))


def low_side(m, add, more):
    """The right: a heavy timber on two short posts, lashed on, longer than the bed."""
    x, y = -11.2, 5.05
    add(beam("timber", (x - 0.1, y + 0.1, -6.9), (x + 0.1, y - 0.1, -30.0), 1.95, 1.95, m, "timber", edge=0.22))
    for i, z in enumerate((-10.0, -24.2)):
        add(beam(f"timber_post{i}", (x, DECK - 1.6, z), (x, y - 0.6, z), 1.5, 1.5, m, "iron", up=(0, 0, 1), edge=0.14))
        more(lashing(f"timber_tie{i}", (x, y, z), (0, 0, 1), 1.95, 1.95, m, 6, 0.21, rng=rng))
    add(beam("timber_chock", (x, WELL[2] + 0.05, -15.5), (x, WELL[2] + 0.05, -18.5), 1.5, 0.45, m, "timber", edge=0.1))


def tail(m, add, more):
    """The gate's ribbed ramp folded up behind the bed, a curb along each side, held by a chain on either side."""
    a, b = V((0, DECK - 0.35, DECK_BACK - 0.55)), V((0, 5.6, DECK_BACK - 2.3))
    face = Face(tuple(a), (-1, 0, 0), tuple(b - a))
    run = (b - a).length
    add(panel("tail", face, rect(-7.7, 7.7, 0, run), 0.6, m, "dark", border=0, edge=0.12))
    for i in range(6):
        for k, lift in enumerate((0.1, -0.7)):
            add(beam(f"batten{i}{k}", face.at(-6.6, 0.75 + i * 0.95, lift), face.at(6.6, 0.75 + i * 0.95, lift), 0.6, 0.45, m, "taupe", up=tuple(face.w), edge=0.11))
    for s in SIDES:
        add(beam(f"tail_curb{s}", face.at(s * 7.3, -0.4, -0.2), face.at(s * 7.3, run + 0.35, -0.2), 1.35, 1.6, m, "taupe", up=tuple(face.w), edge=0.22))
    add(rod("tail_pin", (-9.2, DECK - 0.55, DECK_BACK - 0.35), (9.2, DECK - 0.55, DECK_BACK - 0.35), 0.42, m["steel"], 10))
    for s in SIDES:
        add(worn(revolve(f"tail_ear{s}", (s * 8.55 - 0.45, DECK - 0.55, DECK_BACK - 0.35), (1, 0, 0), [(0, 0.85), (0.9, 0.85)], m["iron"], 14), m, width=0.1))
        end = face.at(-s * 7.3, run - 0.6, -0.9)
        hook = (s * 10.3, 5.0 if s < 0 else 6.3, DECK_BACK + 2.4)
        add(chain(f"tail_chain{s}", hook, end, m, "iron", pitch=1.2, wire=0.18, width=0.5, sag=0.5))


def build_body(m):
    parts = []

    def add(ob):
        if ob.type == "MESH":
            vary(ob, rng, (0.88, 1.0))
        parts.append(ob)

    def more(obs):
        for ob in obs:
            add(ob)
    frame(m, add)
    for piece in (cradle, knees, cooler, ram, gate, cab, hide, bed, tail):
        piece(m, add, more)
    return parts


def build_airbox(m):
    parts, add, more = collector(12)
    airbox(m, add, more)
    return parts


def build_axles(m, lifted=False):
    """A suspension at its wheels' rest height: the differentials, packs of leaf springs under the rails, a shock by each wheel, the shaft between the axles (the
    game draws the axles from their middles to the wheels). The stock one's hubs are at y -3; the lifted one's at -4, on blocks under thicker packs, its
    hangers and ears so long that they still reach the frame when the long springs draw it 0.8 lower."""
    parts, add, _ = collector(13)
    hub, up = (HUB - 1.0, 1.0) if lifted else (HUB, 0.0)
    block = 0.75 if lifted else 0.0
    leaves = (4.2, 3.6, 2.9, 2.2, 1.5) if lifted else (4.2, 3.2, 2.2)
    for z in (FRONT_Z, REAR_Z):
        front = z > 0
        x = RAIL_X if front else 5.0
        add(revolve(f"diff{z}", (0, hub, z - 1.35), (0, 0, 1), [(0, 0.4), (0.1, 0.75), (0.6, 1.1), (2.0, 1.12), (2.5, 0.75), (2.7, 0.4)], m["dark"], 16))
        for s in SIDES:
            add(rod(f"tube{s}{z}", (s * 0.9, hub, z), (s * 7.4, hub, z), 0.62, m["iron"], 10))
            for i, reach in enumerate(leaves):
                path = [(s * x, hub + 0.62 + block - i * 0.24 + 0.55 * (t * reach / 4.2) ** 2, z + t * reach) for t in (-1, -0.5, 0, 0.5, 1)]
                add(sweep(f"leaf{s}{z}{i}", path, [(-0.6, -0.11), (0.6, -0.11), (0.6, 0.11), (-0.6, 0.11)], m["blue" if lifted and i % 2 else "iron"], edge=0.04))
            for d in (-4.0, 4.0):
                high = rail_y(z + d) - RAIL_H / 2 + 0.2 if front else -2.4
                add(beam(f"hanger{s}{z}{d}", (s * x, hub + 0.8 + block, z + d), (s * x, high + up, z + d), 0.8, 0.7, m, "iron", up=(0, 0, 1), edge=0.08))
            add(worn(box(f"clamp{s}{z}", (s * x - 0.75, hub - 0.8, z - 0.85), (s * x + 0.75, hub + 0.85 + block, z + 0.85), m["steel"], 0.14), m))
            top = (s * 7.15, 0.9, z - 1.3) if front else (s * 6.6, -1.2, z + 3.2)
            low = (s * 7.3, hub, z - 0.7) if front else (s * 7.0, hub, z + 0.7)
            if front:
                add(beam(f"shock_ear{s}", (s * 6.2, 1.0, z - 1.3), (s * 7.5, 1.0, z - 1.3), 1.1, 0.5, m, "iron", edge=0.08))
            add(rod(f"shock{s}{z}", top, low, 0.3, m["steel"], 8))
            add(rod(f"shock_can{s}{z}", tuple(V(top).lerp(V(low), -0.05)), tuple(V(top).lerp(V(low), 0.55)), 0.55, m["blue" if lifted else "iron"], 10))
            if lifted:
                # A radius arm from the frame's middle holds the axle that now stands further from it.
                away = -1 if front else 1
                add(rod(f"arm{s}{z}", (s * 7.0, hub - 0.35, z), (s * (x - 0.6), -2.0 if front else -2.3, z + away * 8.2), 0.32, m["iron"], 8))
    add(rod("shaft", (0, hub, FRONT_Z - 1.2), (0, hub, REAR_Z + 1.2), 0.4, m["dark"], 8))
    return parts


def materials():
    # The paint's texture is a brown grey (1, 0.89, 0.79 in the mean), which the tints allow for. Its own normal map is cracked like dry mud, so
    # it takes the pits of another.
    paint, pitted = "BoneLoop_DIF_WHITE_HI.dds", "Corrosion_C_12_n.dds"
    return {
        "taupe": tiled_material("Taupe", paint, 26, pitted, rough=0.8, tint=(0.66, 0.685, 0.71)),
        "taupe2": tiled_material("TaupeDark", paint, 21, pitted, rough=0.85, tint=(0.43, 0.445, 0.465)),
        "blue": tiled_material("Blue", paint, 22, pitted, rough=0.75, tint=(0.41, 0.515, 0.615)),
        "iron": tiled_material("Iron", "wall02.dds", 16, "wall02_n.dds", rough=0.6, tint=(1.12, 1.22, 1.30)),
        "dark": tiled_material("Dark", "wall02.dds", 12, "wall02_n.dds", rough=0.7, tint=(0.5, 0.5, 0.53)),
        "steel": tiled_material("Steel", paint, 15, pitted, rough=0.5, tint=(0.30, 0.335, 0.385)),
        "edge": tiled_material("Edge", "Scratch_C_13.dds", 7, "Scratch_C_13_n.dds", rough=0.5, tint=(0.50, 0.485, 0.455)),
        "bare": tiled_material("Bare", "Scratch_C_13.dds", 6, "Scratch_C_13_n.dds", rough=0.5, tint=(0.265, 0.255, 0.24)),
        "burnt": tiled_material("Burnt", "BoneLoop_DIF.dds", 11, pitted, rough=0.8, tint=(1.0, 1.0, 1.0)),
        "yellow": tiled_material("Yellow", "Severe_C_25.dds", 14, "Severe_C_25_n.dds", rough=0.7, tint=(0.55, 0.48, 0.34)),
        "white": tiled_material("White", paint, 13, pitted, rough=0.85, tint=(0.80, 0.85, 0.87)),
        "hide": tiled_material("Hide", "Leatheresque_DIF.dds", 20, "Leatheresque_NML.dds", rough=0.95, tint=(0.5, 0.5, 0.53)),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8, tint=(0.42, 0.57, 0.68)),
        "timber": tiled_material("Timber", "OldTimber_DIF.dds", 12, "OldTimber_NML.dds", rough=0.9, tint=(0.45, 0.44, 0.415)),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.42, 0.435, 0.46)),
        "glow": tiled_material("Lamp", "Severe_C_25.dds", 10, rough=0.4, tint=(0.9, 0.8, 0.55)),
    }


def stock_wheel(m):
    """The stock tyre in outline, for the picture of the vehicle's window alone: the game draws the real one."""
    return join("wheel", [cylinder("tyre", (0, 0, 0), 4.84, 3.36, m["dark"], bevel=0.4), cylinder("rim", (0, 0, 0), 2.6, 3.5, m["steel"], bevel=0.1)])


def stock_engine(m):
    """The stock V6 in outline, for the same picture: the cradle isn't empty in it."""
    parts = [box("block", (-1.5, 0, 10.9), (1.5, 3.6, 16.6), m["dark"], 0.1), cylinder("cleaner", (0, 5.4, 13.4), 1.5, 1.0, m["dark"], "y", 20, 0),
             box("pulley", (-1.2, 1.5, 16.6), (1.2, 3.5, 17.3), m["dark"], 0)]
    for s in SIDES:
        parts.append(hull(f"cover{s}", [(s * x, y, z) for z in (11.3, 16.4) for x, y in ((1.7, 4.4), (3.6, 3.0), (2.8, 1.8), (1.7, 2.8))], m["dark"], 0))
        parts += [box(f"manifold{s}", (min(s * 3.3, s * 3.9), 1.4, 11.6), (max(s * 3.3, s * 3.9), 2.2, 16.0), m["dark"], 0)]
    return join("engine", parts)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = materials()
    dirt = grime(-7.0, 4.0, dark=0.7, patch=0.2, size=8.0)
    used, made = [], {}
    for name, build in (("body", build_body), ("axles", build_axles), ("axles_lifted", lambda m: build_axles(m, True)), ("airbox", build_airbox),
                        ("seats", build_seats), ("cargo", build_cargo), ("turret", build_turret),
                        ("armour_scrap", build_scrap), ("armour_plates", build_plates), ("armour_heavy", build_heavy)):
        made[name] = ob = join(f"madbeep_biter_{name}", build(m))
        if "--no-ao" not in ARGS:
            bake_vertex_ao(ob)
        used += export_tiled(ob, "MadBeepBiterB", os.path.join(OUT_DIR, ob.name + ".mesh"), dirt)
        ob.hide_render = True
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_biter_b.material"), "MadBeepBiterB", used, OUT_DIR)
    if PICTURE:
        shown, wheel = [made["body"], made["airbox"], stock_engine(m)], stock_wheel(m)
        for ob in shown:
            ob.hide_render = False
        picture(shown, PICTURE, [placed(wheel, (s * 10.6, HUB, z)) for s in SIDES for z in (FRONT_Z, REAR_Z)],
                beneath=[suspension_frame([(z, 9.0, HUB) for z in (FRONT_Z, REAR_Z)])])


main()
