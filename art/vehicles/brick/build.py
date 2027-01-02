"""Builds the Brick in Blender (headless): a hauler that a town's smith made of the town's old gate. The cab is a small gatehouse: four posts with
their caps stand out over its roof, baulks lie in the posts' grooves for its front and back walls, a door of the same baulks hangs on either side,
and a hatch leads to the roof. In front stands the gate's portcullis in its own two posts, behind the bar that once held the gate shut; the engine
stands in the open behind it, under a length of a barge's side for a lid.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/brick/build.py -- <textures dir> <out dir> [--no-ao] [--picture <png>]
        [--icons <dir>]

Writes the body, the stock and the off-road suspension (madbeep_brick_body, _axles, _axles_lifted.mesh), what the bare frame carries (_deck), the
bodies that take its place (_cargo, _bus, _turrets; bodies.py), the armor (_armour_scrap, _armour_plates, _armour_heavy; armour.py) and
madbeep_brick_b.material. Parts come from kits/gatekit.py and ironwork.py, measures from plan.py.

The wheels rest at (+-10, -3, 26) and, twins, (+-9, -3, -18). The bodies' bearers lie on the girders at RAIL_TOP from z 0.6 back, so everything of
the body's mesh there stays below it. An engine stands at ENGINE, up to 9.4 wide, 9.5 high and 10.3 long.
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (ARGS, OUT_DIR, PICTURE, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, steering_wheel,  # noqa: E402
                             suspension_frame, tiled_material, write_tiled_materials)
from common.formkit import V, bolts, crumple, cut, grime, pipe, prism, revolve, slit, sweep  # noqa: E402
from kits.gatekit import ball, beam, corner_bolts, cutter, Face, frame_rim, hbeam, horn, lashing, panel, rect, rod, worn  # noqa: E402
from vehicles.brick.armour import build_heavy, build_plates, build_scrap  # noqa: E402
from vehicles.brick.bodies import build_bed, build_box, build_deck, build_guns, tyre  # noqa: E402
from vehicles.brick.ironwork import chain_along, chipped, curtain, curved_mark, hang, hatch, plate_washers, post_cap, ring, timber  # noqa: E402
from vehicles.brick.plan import (BEAM_H, BEAM_Y, BEAM_Z, EAVE, ENGINE, EXHAUST_END, FLOOR, FRONT_Z, HATCH, HEAD, HUB, LAMP, LAPS, LID, LID_R, NOSE_TOP,  # noqa: E402
                                 NOSE_X, NOSE_Z, POST, POST_BACK, POST_FRONT, POST_TOPS, POST_X, RAIL_LOW, RAIL_TOP, RAIL_X, REAR_Z, ROOF_TOP, SEAT_TOP, SEAT_Z, SEATS,
                                 SIDES, SLIT, SLOT, SPLIT, TAIL_Z, along, collector, side_face)

rng = random.Random(23)


def uneven(k):
    return rng.uniform(-k, k)


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

def frame(m, add, more):
    """Two deep girders with holes through their webs, what ties them, and the arms that carry the bodies' sides."""
    mid, high = (RAIL_LOW + RAIL_TOP) / 2, RAIL_TOP - RAIL_LOW
    round_ = [(1.0 * math.cos(math.tau * (k + 0.5) / 8), 1.0 * math.sin(math.tau * (k + 0.5) / 8)) for k in range(8)]
    holes = [-34.6, -32.0, -29.4, -25.0, -22.0, -19.0, -16.0, -13.3, -7.6, -4.6, -1.6]
    for s in SIDES:
        rail = hbeam(f"rail{s}", [(s * RAIL_X, mid, 36.7), (s * RAIL_X, mid, TAIL_Z + 1.0)], 1.9, high, m, "iron", flange=0.52, web=0.6, edge=0.12)
        add(cut(rail, *[prism(f"hole{s}{i}", (s * RAIL_X, mid, z), (1, 0, 0), round_, 1.0, m["dark"]) for i, z in enumerate(holes)]))
        for i, z in enumerate((-27.4, -10.7, 1.2, 11.5)):
            add(box(f"stiff{s}{i}", (min(s * (RAIL_X + 0.25), s * (RAIL_X + 0.9)), RAIL_LOW + 0.4, z - 0.2), (max(s * (RAIL_X + 0.25), s * (RAIL_X + 0.9)), RAIL_TOP - 0.4, z + 0.2),
                    m["dark"], 0))
    w = RAIL_X - 0.25
    for i, z in enumerate((-27.4, -10.7, 1.2, 11.5, 33.0)):
        add(beam(f"cross{i}", (-w, 1.2, z), (w, 1.2, z), 1.5, 2.1, m, "iron"))
    add(pipe("cross_pipe", [(-w, 1.5, REAR_Z - 1.0), (w, 1.5, REAR_Z - 1.0)], 0.75, m["steel"], sides=10))
    # The two bearers an engine stands on.
    for i, dz in enumerate((-2.4, 0.9)):
        add(beam(f"engine_bearer{i}", (-w, ENGINE[1] - 0.75, ENGINE[2] + dz), (w, ENGINE[1] - 0.75, ENGINE[2] + dz), 1.4, 1.5, m, "steel"))
    # The arms out to the bodies' sides.
    for s in SIDES:
        for i, z in enumerate((-27.4, -10.7)):
            pts = [(s * x, y, z + d) for x, y in ((RAIL_X + 0.3, RAIL_TOP - 0.07), (RAIL_X + 0.3, 0.0), (11.4, RAIL_TOP - 0.07), (11.4, 1.9)) for d in (-0.65, 0.65)]
            add(worn(hull(f"arm{s}{i}", pts, m["iron"], 0.1), m))
        # Hides against the stones behind the rear wheels.
        top, low = [(s * 6.2, 1.7, -28.0), (s * 11.3, 2.1, -28.0)], [(s * 6.4, -5.0, -28.5), (s * 11.2, -4.6 - 0.5 * (s > 0), -28.5)]
        add(curtain(f"flap{s}", top, low, (0, 0, -1), m["hide"], folds=2, depth=0.22, cols=8, rows=4, thickness=0.16, seed=5 + s, ragged=0.7))
        add(beam(f"flap_bar{s}", (s * 5.9, 1.75, -28.25), (s * 11.5, 2.15, -28.25), 0.35, 0.7, m, "dark", edge=0.06))


def tail(m, add, more):
    """The heavy timber across the frame's end: shod at its ends, held to each girder by a forged strap that goes round it and forward along the
    web, bolted through."""
    y, z, high, deep = 0.95, TAIL_Z, 3.8, 2.5
    back = z - deep / 2
    add(timber("tail", (-11.7, y, z), (11.7, y, z), deep, high, m, edge=0.26))
    for s in SIDES:
        x = s * 11.2
        add(worn(box(f"tail_shoe{s}", (min(x - 0.75, x + 0.75), y - high / 2 - 0.2, back - 0.2), (max(x - 0.75, x + 0.75), y + high / 2 + 0.2, z + deep / 2 + 0.2), m["steel"], 0.12), m))
        add(bolts(f"tail_shoe_nails{s}", [((x, y + d, back - 0.2), (0, 0, -1)) for d in (-1.2, 0, 1.2)], m["dark"], 0.22, 0.18))
        # The strap's jaw round the timber and its tongue on the girder's web.
        gx = s * RAIL_X
        jaw = [(gx, y + high / 2 + 0.14, z + 3.6), (gx, y + high / 2 + 0.14, back - 0.14), (gx, y - high / 2 - 0.14, back - 0.14), (gx, y - high / 2 - 0.14, z + 2.6)]
        add(worn(sweep(f"tail_strap{s}", jaw, [(-0.18, -0.85), (0.18, -0.85), (0.18, 0.85), (-0.18, 0.85)], m["iron"], up=(1, 0, 0), edge=0.07), m))
        more(plate_washers(f"tail_plate{s}", [((gx, y + 0.95, back - 0.3), (0, 0, -1)), ((gx, y - 0.95, back - 0.3), (0, 0, -1))], m, 0.58))
        more(plate_washers(f"tail_top{s}", [((gx, y + high / 2 + 0.3, z + 0.1), (0, 1, 0))], m, 0.55))
    # The towing eye on its plate, a bight of chain beside it.
    add(worn(box("tow_plate", (-1.7, y - 1.5, back - 0.35), (1.7, y + 1.5, back + 0.05), m["iron"], 0.14), m))
    add(bolts("tow_bolts", [((a * 1.2, y + b * 1.0, back - 0.35), (0, 0, -1)) for a in SIDES for b in SIDES], m["steel"], 0.27, 0.22))
    add(ring("tow_eye", (0, y - 0.1, back - 1.0), (1, 0, 0), 0.95, 0.3, m["steel"], 14, 6))
    add(chain_along("tail_chain", hang((6.4, y - 0.4, back - 0.25), (10.0, y - 0.4, back - 0.25), 2.9), m))


def under(m, add, more):
    """What hangs between the cab and the rear wheels: the two tanks, the steps, the exhaust."""
    # The right tank: a length of a barge's pipe with domed ends, in two straps.
    c, r = (-8.45, -0.45, -4.3), 2.2
    add(worn(revolve("tank", c, (0, 0, 1), [(-4.9, 0.4), (-4.75, 1.2), (-4.2, 1.85), (-3.7, r), (-3.65, r + 0.18), (-3.2, r + 0.18), (-3.15, r), (3.15, r), (3.2, r + 0.18), (3.65, r + 0.18), (3.7, r),
                                            (4.2, 1.85), (4.75, 1.2), (4.9, 0.4)], m["hull2"], 14), m, "bare"))
    for dz in (-1.7, 1.7):
        z = c[2] + dz
        loop = [(c[0] + math.cos(a) * (r + 0.02), c[1] + math.sin(a) * (r + 0.02), z) for a in (math.radians(d) for d in range(200, -31, -23))]
        add(sweep(f"tank_strap{dz}", loop, [(0.0, -0.4), (0.18, -0.4), (0.18, 0.4), (0.0, 0.4)], m["dark"], up=(0, 0, 1)))
        add(beam(f"tank_arm{dz}", (-RAIL_X - 0.2, 1.9, z), (-7.6, 1.9, z), 0.8, 0.5, m, "dark"))
    # The left one: a box of riveted plate.
    x0, x1, y0, y1, z0, z1 = 6.5, 11.1, -2.9, 1.5, -9.2, -0.4
    add(worn(box("box_tank", (x0, y0, z0), (x1, y1, z1), m["hull2"], 0.5), m, "bare"))
    for i, z in enumerate((z0 + 1.5, z1 - 1.5)):
        path = [(x0 - 0.1, y1 + 0.1, z), (x1 + 0.1, y1 + 0.1, z), (x1 + 0.1, y0 - 0.1, z), (x0 - 0.1, y0 - 0.1, z)]
        add(worn(sweep(f"box_strap{i}", path, [(-0.12, -0.45), (0.12, -0.45), (0.12, 0.45), (-0.12, 0.45)], m["iron"], up=(0, 0, 1), edge=0.05), m))
        add(beam(f"box_arm{i}", (RAIL_X + 0.4, 0.4, z), (x0 + 0.2, 0.4, z), 0.8, 1.2, m, "dark"))
    for i, (x, y, z, lean) in enumerate(((c[0] - 0.7, c[1] + 1.9, c[2], -0.3), (9.7, y1 - 0.1, -4.8, 0.0))):
        add(worn(revolve(f"filler{i}", (x, y, z), (lean, 1, 0), [(0, 0.55), (0.6, 0.55), (0.63, 0.85), (1.05, 0.85), (1.12, 0.5)], m["steel"], 10), m))
        add(box(f"filler_grip{i}", (x + lean * 1.2 - 0.6, y + 1.05, z - 0.14), (x + lean * 1.2 + 0.6, y + 1.4, z + 0.14), m["dark"], 0.05))
    # A baulk along each side to climb in by, on brackets under the posts, and a tread hung below it in a bent iron.
    for s in SIDES:
        x = 11.75
        add(timber(f"board{s}", (s * x, -0.2, 2.2), (s * x, -0.2, 17.6), 2.5, 1.15, m, edge=0.2))
        for z in (POST_BACK, POST_FRONT - 0.9):
            pts = [(s * a, y, z + d) for a, y in ((RAIL_X + 0.8, 0.9), (RAIL_X + 0.8, -0.7), (12.6, -0.78), (12.6, -1.25), (RAIL_X + 0.8, -1.9)) for d in (-0.55, 0.55)]
            add(worn(hull(f"board_arm{s}{z}", pts, m["iron"], 0.08), m))
            add(beam(f"board_strap{s}{z}", (s * 10.4, 0.48, z), (s * 13.1, 0.48, z), 1.2, 0.24, m, "iron", edge=0.06))
            add(bolts(f"board_bolts{s}{z}", [((s * a, 0.6, z), (0, 1, 0)) for a in (11.1, 12.4)], m["steel"], 0.3, 0.22))
        za, zb = 7.4, 13.2
        path = [(s * (x + 0.75), -0.7, za), (s * (x + 0.95), -4.9, za), (s * (x + 0.95), -4.9, zb), (s * (x + 0.75), -0.7, zb)]
        add(worn(sweep(f"step_iron{s}", path, [(-0.17, -0.55), (0.17, -0.55), (0.17, 0.55), (-0.17, 0.55)], m["iron"], up=(1, 0, 0), edge=0.05), m))
        add(timber(f"step{s}", (s * (x + 0.6), -4.4, za + 0.2), (s * (x + 0.6), -4.4, zb - 0.2), 2.0, 0.7, m, edge=0.12))
    # The exhaust: a fat length of pipe that any engine's left manifold dips into, down behind the front wheel, a muffler under the door, out ahead of
    # the rear wheel.
    ex, ey, ez = EXHAUST_END
    add(pipe("exhaust", [(3.85, 4.75, 22.0), (3.95, 4.75, 20.6), (6.7, 4.7, 19.2), (6.7, 3.6, 18.95), (6.7, -2.55, 18.85), (6.7, -2.55, 0.4), (5.95, -2.55, -1.0), (5.95, -2.5, -8.9),
                         (7.2, -2.2, -9.95), (ex - 0.4, ey + 0.1, ez)], 0.55, m["burnt"], bend=1.5, sides=8))
    add(revolve("collector", (3.85, 4.75, 22.95), (0, 0, 1), [(-1.35, 0.55), (-1.1, 0.8), (1.2, 0.8), (1.35, 0.5)], m["burnt"], 10))
    add(worn(revolve("muffler", (6.7, -2.55, 8.6), (0, 0, 1), [(-4.1, 0.5), (-3.9, 1.0), (-3.5, 1.3), (-1.3, 1.3), (-1.25, 1.45), (-0.8, 1.45), (-0.75, 1.3), (3.5, 1.3), (3.9, 1.0), (4.1, 0.5)], m["burnt"], 12), m, "bare", 0.05))
    add(horn("exhaust_tip", [(ex - 1.0, ey + 0.15, ez), (ex, ey, ez)], [0.66, 0.78], m["burnt"], 0.14, sides=10))


# --- the front ------------------------------------------------------------------------------------------------------------------------------

def nose(m, add, more):
    """The front: a deep beam from wheel to wheel and before it, in two forged hooks, the bar that held the gate shut; on it the portcullis in the
    grooves of its posts, hanging on its pins a hand over the beam, a radiator behind its bars, under the lid's edge."""
    top = BEAM_Y + BEAM_H
    add(hbeam("front_beam", [(-12.3, BEAM_Y, BEAM_Z), (12.3, BEAM_Y, BEAM_Z)], 2.9, 2 * BEAM_H, m, "iron", flange=0.6, web=0.8, edge=0.15))
    for i, x in enumerate((-11.95, -RAIL_X, RAIL_X, 11.95)):
        add(box(f"beam_web{i}", (x - 0.24, BEAM_Y - BEAM_H + 0.4, BEAM_Z - 1.3), (x + 0.24, BEAM_Y + BEAM_H - 0.4, BEAM_Z + 1.3), m["dark"], 0))
    # The bar in its hooks.
    y, z = BEAM_Y + 0.05, 41.0
    add(timber("bar", (-11.4, y - 0.08, z), (11.4, y + 0.08, z), 2.3, 2.7, m, edge=0.24))
    for s in SIDES:
        x = s * 10.75
        add(worn(box(f"bar_shoe{s}", (min(x - 0.8, x + 0.8), y - 1.52, z - 1.32), (max(x - 0.8, x + 0.8), y + 1.52, z + 1.32), m["steel"], 0.12), m))
        add(bolts(f"bar_nails{s}", [((x, y + d, z + 1.32), (0, 0, 1)) for d in (-0.8, 0.8)], m["dark"], 0.24, 0.18))
        hx = s * 6.3
        hook = [(hx, y + 1.7, 39.68), (hx, y - 1.65, 39.68), (hx, y - 1.75, 42.15), (hx, y + 1.15, 42.5), (hx, y + 1.95, 43.0)]
        add(worn(sweep(f"bar_hook{s}", hook, [(-0.27, -0.95), (0.27, -0.95), (0.27, 0.95), (-0.27, 0.95)], m["iron"], up=(1, 0, 0), edge=0.09), m))
        add(bolts(f"hook_bolts{s}", [((hx, y + 1.38, 39.95), (0, 0, 1)), ((hx, y - 0.3, 42.62), (0, 0, 1))], m["steel"], 0.33, 0.24))
    # The posts, their grooves inward.
    for s in SIDES:
        x, high = s * NOSE_X, NOSE_TOP - 0.45 * (s > 0)
        add(hbeam(f"nose_post{s}", [(x, top - 0.1, NOSE_Z), (x, high, NOSE_Z)], 2.0, 2.3, m, "iron", up=(0, 0, 1), flange=0.44, web=0.5, edge=0.12))
        more(post_cap(f"nose_cap{s}", x, NOSE_Z, high, 2.0, 2.3, m, 0.8))
        foot = [(x + a * 1.45, top - 0.05, NOSE_Z + b * 1.7) for a in SIDES for b in SIDES] + [(x + a * 1.15, top + 1.3, NOSE_Z + b * 1.3) for a in SIDES for b in SIDES]
        add(worn(hull(f"nose_foot{s}", foot, m["dark"], 0.1), m))
        # The pin the portcullis hangs on, through post and stile, its ring in front.
        add(rod(f"pin{s}", (x - s * 0.62, 5.2, NOSE_Z - 1.5), (x - s * 0.62, 5.2, NOSE_Z + 1.75), 0.3, m["steel"], 8))
        add(ring(f"pin_ring{s}", (x - s * 0.62, 4.55, NOSE_Z + 1.6), (0.15, 0, 1), 0.62, 0.14, m["steel"], 12, 5))
    # The lintel: a thick plate before the posts, a bar behind them, the portcullis runs up between.
    lintel = Face((0, 0, NOSE_Z + 1.75), (1, 0, 0), (0, 1, 0))
    outline = rect(-9.35, 9.35, 9.95, 11.65, cuts=(0.5, 0.5, 0.35, 0.35))
    add(panel("lintel", lintel, outline, 0.7, m, "iron", border=0, edge=0.13))
    add(bolts("lintel_bolts", [(lintel.at(x, yy), (0, 0, 1)) for x in (-8.75, -7.85, 7.85, 8.75) for yy in (10.4, 11.2)], m["steel"], 0.27, 0.2))
    add(beam("lintel_back", (-7.4, 10.7, NOSE_Z - 1.05), (7.4, 10.7, NOSE_Z - 1.05), 0.5, 1.5, m, "iron"))
    # The portcullis: thick bars, forged to points below, riveted to crossbars behind; one was rammed.
    bars, across = [-5.65, -3.39, -1.13, 1.13, 3.39, 5.65], (3.9, 6.6, 9.3)
    low, high = top + 0.75, 12.6
    for s in SIDES:
        add(beam(f"stile{s}", (s * 7.45, low + 0.35, NOSE_Z), (s * 7.45, high - 0.12, NOSE_Z), 0.95, 1.05, m, "steel", up=(0, 0, 1)))
    for i, x in enumerate(bars):
        z, w = NOSE_Z + 0.2, 0.42
        path = [(x, low + 0.9, z), (x, high, z)] if i != 4 else [(x, low + 0.9, z), (x + 0.1, 5.0, z + 0.1), (x + 0.6, 6.7, z + 0.75), (x + 0.15, 8.3, z + 0.15), (x, 9.3, z), (x, high, z)]
        add(worn(sweep(f"bar{i}", path, [(-w, -w), (w, -w), (w, w), (-w, w)], m["steel"], up=(0, 0, 1), edge=0.1), m))
        add(worn(hull(f"point{i}", [(x + a * w, low + 0.92, z + b * w) for a in SIDES for b in SIDES] + [(x + a * 0.14, low - 0.1, z + b * 0.14) for a in SIDES for b in SIDES], m["steel"], 0.05), m))
    for j, yy in enumerate(across):
        add(beam(f"crossbar{j}", (-7.5, yy, NOSE_Z - 0.42), (7.5, yy, NOSE_Z - 0.42), 0.42, 0.85, m, "dark", edge=0.07))
        add(bolts(f"rivets{j}", [((x, yy, NOSE_Z + 0.62), (0, 0, 1)) for i, x in enumerate(bars) if (i, j) != (4, 1)], m["bare"], 0.24, 0.16))
    add(beam("top_rail", (-8.0, high + 0.1, NOSE_Z), (8.0, high + 0.1, NOSE_Z), 1.38, 0.8, m, "steel", edge=0.12))
    # The radiator behind it, its filler reaching up before the lid.
    add(box("core", (-6.2, top + 0.6, 34.5), (6.2, 8.7, 35.5), m["grille"], 0.0))
    for s in SIDES:
        add(worn(box(f"core_tank{s}", (min(s * 6.1, s * 7.1), top + 0.3, 34.2), (max(s * 6.1, s * 7.1), 8.1, 35.8), m["steel"], 0.2), m))
    add(worn(box("core_top", (-6.4, 8.5, 34.1), (6.4, 9.35, 35.9), m["steel"], 0.2), m))
    add(revolve("cowl", (0, 5.4, 34.5), (0, 0, -1), [(0, 3.5), (1.2, 3.3), (1.2, 3.05), (0, 3.05)], m["dark"], 18, caps=False))
    # A barge's bollard on the beam's left end, the towing chain made fast on it.
    x, z = 10.9, BEAM_Z
    add(worn(revolve("bollard", (x, top, z), (0, 1, 0), [(-0.05, 1.15), (0.3, 1.15), (0.45, 0.8), (1.75, 0.72), (1.95, 1.12), (2.3, 1.12), (2.5, 0.8), (2.55, 0.1)], m["steel"], 12), m, width=0.06))
    path = [(x + 1.12 * math.cos(a), top + 0.55 + 0.42 * a / math.tau, z + 1.12 * math.sin(a)) for a in (math.pi - math.tau * k / 9 for k in range(-1, 17))]
    path += [(x - 1.4, top + 0.25, z + 1.3), (x - 2.3, top + 0.1, z + 1.75), (x - 2.55, top - 1.2, 42.7), (x - 2.55, -4.1, 42.75)]
    path = [p for p in path if p[2] < 41.0] + [(x - 2.4, top + 0.2, 40.9), (x - 2.5, top - 0.1, 42.35), (x - 2.5, BEAM_Y - 1.0, 42.6), (x - 2.5, -4.0, 42.6)]
    add(chain_along("beam_chain", path, m, "steel", pitch=1.2, wire=0.18, width=0.48))
    hx, hz = x - 2.5, 42.6
    add(worn(sweep("hook", [(hx, -3.9, hz), (hx, -4.7, hz), (hx + 0.4, -5.3, hz), (hx + 1.05, -5.2, hz), (hx + 1.25, -4.55, hz)], [(-0.2, -0.2), (0.2, -0.2), (0.2, 0.2), (-0.2, 0.2)], m["steel"], up=(0, 0, 1), edge=0.05), m))


def lamps(m, add, more):
    """A lamp on either side of the gate, on an arm off its post with a strut under it: a deep bucket with its glass behind bars."""
    r, (y, z) = 0.86, LAMP[1:]
    for s in SIDES:
        x = s * LAMP[0]
        add(beam(f"lamp_arm{s}", (s * (NOSE_X + 0.9), y + 0.1, NOSE_Z), (x - s * 0.6, y + 0.1, NOSE_Z), 0.8, 0.9, m, "iron"))
        add(beam(f"lamp_strut{s}", (s * (NOSE_X + 0.8), y - 2.9, NOSE_Z), (x - s * 0.3, y - 1.3, NOSE_Z), 0.5, 0.7, m, "iron"))
        profile = [(-2.7, 0.3), (-2.6, 0.9), (-1.9, 1.5), (-1.3, 1.85), (-1.25, 2.2), (-0.95, 2.2), (-0.9, 1.95), (-0.3, 2.0), (-0.25, 2.3), (0.15, 2.3), (0.15, 1.8), (-0.1, 1.7)]
        add(worn(revolve(f"lamp_bucket{s}", (x, y, z), (0, 0, 1), [(a, b * r) for a, b in profile], m["steel"], 14), m))
        add(revolve(f"lamp_glass{s}", (x, y, z), (0, 0, 1), [(-0.3, 1.8 * r), (-0.05, 1.7 * r), (0.15, 1.1 * r), (0.22, 0.02)], m["glow"], 16))
        for i, dx in enumerate((-1.05 * r, 0.0, 1.05 * r)):
            h = math.sqrt((2.15 * r) ** 2 - dx ** 2)
            add(pipe(f"lamp_bar{s}{i}", [(x + dx, y - h, z - 0.1), (x + dx, y - h * 0.8, z + 0.7), (x + dx, y + h * 0.8, z + 0.7), (x + dx, y + h, z - 0.1)], 0.15, m["dark"], sides=6, steps=2))
        add(pipe(f"lamp_bar_across{s}", [(x - 2.1 * r, y, z), (x - 1.7 * r, y, z + 0.9), (x + 1.7 * r, y, z + 0.9), (x + 2.1 * r, y, z)], 0.15, m["dark"], sides=6, steps=2))


def lid(m, add, more):
    """The lid over the engine: two plates of a barge's side, hinged like a gate's leaf on two long straps along the right, resting on a rail along
    the left, where a prop holds it up; under it both flanks are open. A white arrow on it, worn, for whoever stands on the wall."""
    a0, a1 = EAVE
    plates = []
    for i, (z0, z1, lift) in enumerate(LAPS):
        ob = LID.skin(f"plate{i}", m[("hull", "hull")[i]], z0, z1, a0, a1, 0.5, lift, dz=2.5, da=6.0, edge=0.12)
        plates.append(add(worn(ob, m, "bare")))
    spots = [(27.5, a0 + 3.5 + (a1 - a0 - 7) * i / 10) for i in range(11)]
    add(LID.bolts("lap_rivets", m["bare"], spots, 0.2, 0.46))
    # What the lid closes on: bands at both ends, an angle iron along each edge.
    add(worn(LID.rib("band_front", m["iron"], 35.6, 1.0, 0.5, a0 - 1, a1 + 1, 0.3, 6, 0.1), m))
    add(worn(LID.rib("band_back", m["iron"], 18.75, 1.0, 0.5, a0 - 1, a1 + 1, 0.0, 6, 0.1), m))
    for i, a in enumerate((a0 + 1.2, a1 - 1.2)):
        add(worn(LID.stringer(f"edge{i}", m["iron"], a, 19.2, 35.2, 0.75, 0.4, 0.28, dz=4), m))
    # The rails under its edges, from the nose's posts to the cab.
    for s in SIDES:
        a = a0 if s > 0 else a1
        path = [tuple(V(LID.at(z, a)) + V((-s * 0.15, -0.95, 0))) for z in (17.9, 24.0, 30.0, 36.4)]
        add(worn(sweep(f"eave{s}", path, [(-0.45, -0.5), (0.45, -0.5), (0.45, 0.5), (-0.45, 0.5)], m["iron"], edge=0.1), m))
    # The barge's own ribs, bare on the inside.
    for z in (22.4, 32.2):
        add(LID.rib(f"rib{z}", m["dark"], z, 0.7, 0.5, a0 + 1, a1 - 1, -1.0, 8, 0))
    # The strap hinges, from the right.
    for i, (z, lift) in enumerate(((20.4, 0.0), (33.9, 0.3))):
        add(worn(LID.rib(f"strap{i}", m["iron"], z, 1.35, 0.36, 102, a1 + 1.5, lift, 6, 0.08), m))
        end, n = LID.at(z, 101.5, lift), LID.normal(z, 101.5)
        add(worn(revolve(f"strap_end{i}", end, tuple(n), [(0.0, 1.05), (0.37, 1.05)], m["iron"], 14), m, width=0.07))
        add(LID.bolts(f"strap_bolts{i}", m["steel"], [(z, a) for a in (101.5, 112, 121.5, 131)], 0.32, 0.6 + lift))
        a, b = V(LID.at(z - 1.3, a1 + 2.0, 0.15 + lift)), V(LID.at(z + 1.3, a1 + 2.0, 0.15 + lift))
        profile = [(-1.5, 0.35), (-1.4, 0.62), (-0.55, 0.62), (-0.5, 0.45), (-0.45, 0.62), (0.45, 0.62), (0.5, 0.45), (0.55, 0.62), (1.4, 0.62), (1.5, 0.35)]
        add(revolve(f"knuckle{i}", tuple((a + b) / 2), tuple(b - a), profile, m["steel"], 10))
    # On the left the handle, a hasp by each end, and the prop from its eye down to the wheel plate's iron.
    h = [LID.at(z, a0 + 4.0, lift) for z, lift in ((25.2, 0.0), (25.3, 1.0), (28.6, 1.2), (28.7, 0.3))]
    add(pipe("handle", h, 0.24, m["steel"], bend=0.5, sides=7))
    for i, (z, lift) in enumerate(((20.4, 0.28), (34.0, 0.55))):
        p, q = V(LID.at(z, a0 + 6, lift + 0.35)), V(LID.at(z, a0 - 1, lift + 0.35))
        add(worn(sweep(f"hasp{i}", [tuple(p), tuple(q), tuple(q - Vector((0.15, 1.3, 0)))], [(-0.55, -0.12), (0.55, -0.12), (0.55, 0.12), (-0.55, 0.12)], m["steel"], up=(1, 0.6, 0), edge=0.05), m))
    a, b = V(LID.at(32.4, a0, 0.2)) + V((0.55, -0.2, 0)), V((7.35, 4.5, 30.3))
    add(rod("prop", tuple(a), tuple(b), 0.24, m["steel"], 8))
    add(ring("prop_eye", tuple(a + V((0, 0.15, 0))), (0, 0.25, 1), 0.5, 0.18, m["steel"], 10, 5))
    # The arrow: its point toward the nose, its arms down to both eaves.
    k = LID_R * math.pi / 180
    reach = (90 - a0 - 3.4) * k
    tip, back, width = 33.2, 8.4, 3.7
    for s in SIDES:
        arm = [(tip, 0.0), (tip - back, s * reach), (tip - back - width, s * reach), (tip - width, 0.0)]
        more([curved_mark(f"arrow{s}", LID, chipped(arm, rng, 1.1, 0.16), LAPS, m["white"], k, 0.05)])
        for i, (t, w, long) in enumerate(((0.2, 0.35, 0.3), (0.55, 0.7, 0.42), (0.86, 0.3, 0.36))):   # Where it flaked off down to the plate.
            z, x = tip - back * t - width * w, s * reach * (t + 0.08 * s)
            spot = [(z + long * math.cos(math.tau * j / 9) * rng.uniform(0.6, 1), x + 0.6 * long * math.sin(math.tau * j / 9) * rng.uniform(0.6, 1)) for j in range(9)]
            more([curved_mark(f"flake{s}{i}", LID, spot, LAPS, m["hull"], k, 0.09)])


def wheel_plates(m, add, more):
    """Over the front wheels: a barge's plate bent twice on the right; on the left, where it was lost, planks on two irons."""
    t = 0.7
    path = [(-10.05, 1.4, 34.0), (-10.05, 4.9, 31.2), (-10.05, 4.9, 22.0), (-10.05, 2.6, 19.4)]
    add(worn(sweep("fender_plate", path, [(-2.35, -t / 2), (2.35, -t / 2), (2.35, t / 2), (-2.35, t / 2)], m["hull2"], edge=0.12), m, "bare"))
    face = Face((-10.05, 5.25, 26.6), (1, 0, 0), (0, 0, -1))
    add(corner_bolts("fender_bolts", face, rect(-2.3, 2.3, -4.3, 4.3), 0.6, m, "steel", 0.28, 0.2))
    for z in (22.6, 30.4):
        add(beam(f"fender_arm{z}", (-RAIL_X - 0.6, 2.65, z), (-9.4, 4.45, z), 0.8, 0.5, m, "dark"))
        add(worn(sweep(f"plank_iron{z}", [(RAIL_X + 0.6, 2.75, z), (7.4, 4.22, z), (12.35, 4.32, z)], [(-0.5, -0.24), (0.5, -0.24), (0.5, 0.24), (-0.5, 0.24)], m["iron"], edge=0.06), m))
    x = 7.45
    for i, (w, z0, z1) in enumerate(((1.6, 19.2, 33.6), (1.75, 18.9, 32.7), (1.6, 19.4, 34.0))):
        high = 0.9 + 0.08 * (i % 2)
        add(timber(f"plank{i}", (x + w / 2 - 0.05, 4.56 + high / 2, z0), (x + w / 2 - 0.05, 4.56 + high / 2, z1), w - 0.1, high, m))
        x += w + 0.03
    for z in (22.6, 30.4):
        add(worn(box(f"plank_strap{z}", (7.35, 5.42, z - 0.45), (12.4, 5.72, z + 0.45), m["iron"], 0.06), m))
        add(bolts(f"plank_bolts{z}", [((xx, 5.72, z), (0, 1, 0)) for xx in (8.2, 9.9, 11.6)], m["steel"], 0.28, 0.2))


# --- the cab --------------------------------------------------------------------------------------------------------------------------------

def posts(m, add, more):
    """The gate's four posts from the frame to over the roof, and what ties them into a house: bearers and sills below, head beams above."""
    for (s, end), top in POST_TOPS.items():
        x, z = s * POST_X, POST_FRONT if end else POST_BACK
        add(hbeam(f"post{s}{end}", [(x, 1.2 if end else 0.6, z), (x, top, z)], POST, POST, m, "iron", up=(0, 0, 1), flange=0.52, web=0.65, edge=0.15))
        if (s, end) != (1, 0):
            more(post_cap(f"cap{s}{end}", x, z, top, POST, POST, m))
        else:
            # The one that lost its cap: the rope a load was once lashed to it with.
            more(lashing("stub", (x, top - 0.75, z), (0, 1, 0), POST, POST, m, 3, 0.18, up=(0, 0, 1), rng=rng))
    w = POST_X - POST / 2 + 0.02
    for end, z in ((0, POST_BACK), (1, POST_FRONT)):
        add(beam(f"bearer{end}", (-11.0, 1.75, z), (11.0, 1.75, z), 1.7, 2.2, m, "iron", edge=0.14))
        add(beam(f"head{end}", (-w, sum(HEAD) / 2, z), (w, sum(HEAD) / 2, z), 1.5, HEAD[1] - HEAD[0], m, "iron", edge=0.12))
    for s in SIDES:
        add(beam(f"sill{s}", (s * POST_X, 3.3, POST_BACK + POST / 2), (s * POST_X, 3.3, POST_FRONT - POST / 2), 1.8, 1.5, m, "iron", edge=0.14))
        add(beam(f"side_head{s}", (s * POST_X, sum(HEAD) / 2, POST_BACK + POST / 2), (s * POST_X, sum(HEAD) / 2, POST_FRONT - POST / 2), 1.6, HEAD[1] - HEAD[0], m, "iron", edge=0.12))
        # The hooks the gate's leaves hang on.
        for z in (6.6, 14.0):
            hook = [(s * 10.8, 18.15, z), (s * 11.25, 18.0, z), (s * 11.75, 18.25, z), (s * 11.85, 18.95, z)]
            add(worn(sweep(f"leaf_hook{s}{z}", hook, [(-0.22, -0.42), (0.22, -0.42), (0.22, 0.42), (-0.22, 0.42)], m["steel"], up=(0, 0, 1), edge=0.06), m))
    # Rungs in the right back post's groove, up to the roof.
    for i in range(6):
        y = 5.4 + 2.7 * i
        add(pipe(f"rung{i}", [(-POST_X - 0.95, y, POST_BACK - 0.8), (-POST_X - 0.95, y, POST_BACK + 0.8)], 0.19, m["steel"], sides=6))


def walls(m, add, more):
    """Timbers in the posts' grooves for the front and the back wall, over an iron plate behind the engine; the slit under the front head beam, the
    yellow shutter over the passenger's end of it; a barred window in the back."""
    w, z = POST_X - 0.42, POST_FRONT
    add(worn(box("front_low", (-w + 0.6, FLOOR - 0.9, z - 0.35), (w - 0.6, 11.0, z + 0.35), m["hull2"], 0.1), m, "bare"))
    for i, (y0, y1) in enumerate(((11.0, 13.35), (13.4, 15.72))):
        add(timber(f"front_log{i}", (-w, (y0 + y1) / 2, z + uneven(0.06)), (w, (y0 + y1) / 2, z + uneven(0.06)), 1.15, y1 - y0, m, edge=0.18))
    inner = POST_X - POST / 2 - 0.03
    add(beam("slit_sill", (-inner, SLIT[0] - 0.15, z + 0.12), (inner, SLIT[0] - 0.15, z + 0.12), 1.8, 0.5, m, "iron", edge=0.1))
    add(beam("slit_post", (SPLIT - 0.35, SLIT[0], z + 0.1), (SPLIT - 0.35, HEAD[0], z + 0.1), 0.9, 1.5, m, "iron", up=(0, 0, 1), edge=0.09))
    # A visor of angle iron over it.
    add(worn(sweep("visor", [(0.15 - inner, SLIT[1], z + 0.1), (SPLIT - 0.8, SLIT[1], z + 0.1)], [(-0.75, 0.0), (1.5, -0.4), (1.5, -0.05), (-0.4, 0.35), (-0.4, 0.75), (-0.75, 0.75)], m["iron"], edge=0.07), m))
    # Two bands down over the front timbers, the hooks for the front leaf on them.
    for x in (-7.2, 0.6):
        add(beam(f"front_band{x}", (x, 13.6, z + 0.72), (x, SLIT[0] - 0.42, z + 0.72), 1.1, 0.26, m, "iron", up=(0, 0, 1), edge=0.05))
        add(bolts(f"front_band_bolts{x}", [((x, y, z + 0.85), (0, 0, 1)) for y in (13.95, 14.95)], m["steel"], 0.27, 0.2))
    # The yellow shutter: a gate's small door, shut for good, with a slot to peep through.
    shut = Face((0, 0, z + 1.5), (1, 0, 0), (0, 1, 0))
    outline = rect(SPLIT + 0.15, 8.7, 14.95, 18.85, cuts=(0.4, 1.1, 0.25, 0.25))
    leaf = panel("shut_leaf", shut, outline, 0.7, m, "yellow", border=0.0, edge=0.13)
    peep = [(5.6 + a, 17.05 + b) for a, b in slit(3.6, 0.9, 0.7, 3)]
    add(cut(leaf, cutter("peep_cut", shut, peep, m, 0.9)))
    add(corner_bolts("shut_bolts", shut, outline, 0.6, m, "dark", 0.3, 0.2))
    add(beam("shut_bar", (SPLIT + 0.4, 15.65, z + 1.68), (8.45, 15.65, z + 1.68), 0.34, 0.6, m, "dark", edge=0.06))
    for x in (3.9, 7.3):
        add(worn(revolve(f"shut_hinge{x}", (x, 18.95, z + 1.25), (1, 0, 0), [(-0.75, 0.42), (0.75, 0.42)], m["steel"], 10), m, width=0.06))

    z, n = POST_BACK, 6
    step = (HEAD[0] - FLOOR - 0.1) / n
    for i in range(n):
        y = FLOOR + 0.1 + step * (i + 0.5)
        spans = ((-w, w),) if i != 4 else ((-w, -1.6), (5.6, w))
        for k, (x0, x1) in enumerate(spans):
            add(timber(f"back_log{i}{k}", (x0, y, z + uneven(0.06)), (x1, y, z + uneven(0.06)), 1.15, step - 0.06, m, edge=0.17))
    y0 = FLOOR + 0.1 + step * 4
    window = Face((0, 0, z - 0.62), (-1, 0, 0), (0, 1, 0))
    add(frame_rim("window", window, rect(-5.6, 1.6, y0, y0 + step), 0.6, 0.4, m, "iron", 0.08, lift=-0.05))
    for i in range(5):
        x = -0.6 + 1.3 * i
        add(pipe(f"window_bar{i}", [(x, y0 - 0.1, z - 0.2), (x, y0 + step + 0.1, z - 0.2)], 0.22, m["steel"], sides=7))
    for x in (-7.0, 7.6):
        add(beam(f"back_band{x}", (x, FLOOR + 0.3, z - 0.72), (x, HEAD[0] - 0.1, z - 0.72), 1.1, 0.26, m, "iron", up=(0, 0, 1), edge=0.05))
        add(bolts(f"back_band_bolts{x}", [((x, FLOOR + 0.1 + step * (k + 0.5), z - 0.85), (0, 0, -1)) for k in range(n)], m["steel"], 0.27, 0.2))


def doors(m, add, more):
    """A door on either side, of the same baulks as the walls, bolted to two upright irons and hung on the front post by two short arms; a slot in
    it under an iron lip, a bar for a latch at its back. The right one has been mended with a sheet."""
    y0, y1 = FLOOR + 0.15, HEAD[0] - 0.12
    z0, z1 = POST_BACK + POST / 2 + 0.12, POST_FRONT - POST / 2 - 0.12
    low, high, back, front = SLOT
    step = (low - y0) / 4
    for s in SIDES:
        x = s * 9.9
        rows = [(z0, z1, y0 + step * i, y0 + step * (i + 1)) for i in range(4)] + [(z0, back, low, y1), (front, z1, low, y1)]
        for i, (a, b, p, q) in enumerate(rows):
            add(timber(f"door{s}{i}", (x + s * uneven(0.05), (p + q) / 2, a), (x + s * uneven(0.05), (p + q) / 2, b), 1.05, q - p - 0.06, m, edge=0.17))
        add(worn(box(f"slot_top{s}", (min(s * 9.4, s * 10.4), high, back), (max(s * 9.4, s * 10.4), y1, front), m["iron"], 0.08), m))
        face = side_face(s, 10.45)
        add(frame_rim(f"slot_lip{s}", face, rect(*along(s, back, front), low, high), 0.6, 0.5, m, "iron", 0.09, lift=-0.05))
        for i, z in enumerate((6.35, 14.45)):
            add(beam(f"door_iron{s}{i}", (s * 10.6, y0 + 0.1, z), (s * 10.6, y1 - 0.1, z), 1.2, 0.36, m, "iron", up=(s, 0, 0), edge=0.07))
            add(bolts(f"door_bolts{s}{i}", [((s * 10.78, y0 + step * (k + 0.5), z), (s, 0, 0)) for k in range(4)] + [((s * 10.78, 17.2, z), (s, 0, 0))], m["steel"], 0.3, 0.22))
        for i, y in enumerate((y0 + step, y0 + step * 3 + 0.1)):
            add(worn(hull(f"door_arm{s}{i}", [(s * (10.72 + d), y + h * k, z) for z, k in ((z1 + 0.1, 1.0), (13.2, 0.75)) for h in (-0.7, 0.7) for d in (0.0, 0.4)], m["steel"], 0.08), m))
            add(revolve(f"door_pin{s}{i}", (s * 10.95, y, z1 + 0.1), (0, 1, 0), [(-1.2, 0.5), (-1.1, 0.62), (1.1, 0.62), (1.2, 0.5)], m["steel"], 8))
        add(worn(box(f"latch{s}", (min(s * 10.62, s * 11.02), 10.0, z0 - 0.8), (max(s * 10.62, s * 11.02), 10.8, z0 + 3.6), m["steel"], 0.1), m))
        for z in (z0 + 0.5, z0 + 2.8):
            add(beam(f"latch_keep{s}{z}", (s * 10.8, 9.65, z), (s * 10.8, 11.15, z), 0.6, 0.8, m, "iron", up=(s, 0, 0), edge=0.08))
        if s < 0:
            sheet = Face(face.at(0, 0, 0.16), face.u, face.v)
            outline = rect(7.2, 13.6, y0 + 0.5, y0 + 0.5 + 4.6, cuts=(0.3, 1.1, 0.4, 0.4))
            add(panel("mend", sheet, outline, 0.2, m, "hull2", border=0, edge=0.06))
            add(corner_bolts("mend_nails", sheet, outline, 0.5, m, "bare", 0.22, 0.16, apart=1.5))


def roof(m, add, more):
    """The roof: boards from eave to eave between the posts under two flat irons, and the hatch in it: a coaming, a pressed lid on two hinges."""
    y0, y1 = HEAD[1], ROOF_TOP
    x0, x1, hz0, hz1 = HATCH
    edges = [-8.75, -5.8, -2.85, 0.1, 2.95, 5.8, 8.75]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        back, front = 1.9 + uneven(0.3), 19.4 + uneven(0.35)
        for k, (p, q) in enumerate(((back, front),) if i not in (3, 4) else ((back, hz0), (hz1, front))):
            add(timber(f"roof{i}{k}", ((a + b) / 2, (y0 + y1) / 2 + uneven(0.05), p), ((a + b) / 2, (y0 + y1) / 2 + uneven(0.05), q), b - a - 0.07, y1 - y0, m))
    for s in SIDES:
        add(timber(f"roof_side{s}", (s * 10.35, (y0 + y1) / 2, POST_BACK + 1.35 + abs(uneven(0.1))), (s * 10.35, (y0 + y1) / 2, POST_FRONT - 1.35), 3.1, y1 - y0, m))
    for i, z in enumerate((5.75, 14.9)):
        add(beam(f"roof_iron{i}", (-11.75, y1 + 0.13, z), (11.75, y1 + 0.13, z), 1.05, 0.26, m, "iron", edge=0.06))
        add(bolts(f"roof_bolts{i}", [((x, y1 + 0.26, z), (0, 1, 0)) for x in (-10.4, -7.3, -4.3, -1.4, 1.5, 4.4, 7.3, 10.4)], m["steel"], 0.28, 0.2))
    more(hatch("hatch", x0, x1, hz0, hz1, y1, m))


def inside(m, add, more):
    """The floor, the bench, the dash and the driver's things."""
    add(box("floor", (-POST_X + 0.6, FLOOR - 0.7, POST_BACK + 0.6), (POST_X - 0.6, FLOOR, POST_FRONT - 0.6), m["timber"], 0.05))
    add(worn(box("bench", (-9.2, FLOOR - 0.05, SEAT_Z - 2.2), (9.2, SEAT_TOP - 1.15, SEAT_Z + 1.9), m["timber"], 0.12), m, "timber_end"))
    for i, x in enumerate(SEATS):
        add(crumple(box(f"cushion{i}", (x - 2.85, SEAT_TOP - 1.2, SEAT_Z - 2.4), (x + 2.85, SEAT_TOP, SEAT_Z + 2.4), m["hide"], 0.4), 0.07, 1.6, i * 3.1))
        add(hull(f"back{i}", [(xx, y, z) for xx in (x - 2.8, x + 2.8) for y, z in ((SEAT_TOP - 0.3, SEAT_Z - 2.85), (SEAT_TOP + 5.9, SEAT_Z - 3.45), (SEAT_TOP - 0.3, SEAT_Z - 1.85),
                                                                                  (SEAT_TOP + 5.9, SEAT_Z - 2.45))], m["hide"], 0.4))
    add(timber("back_rail", (-9.1, SEAT_TOP + 1.6, SEAT_Z - 3.6), (9.1, SEAT_TOP + 1.6, SEAT_Z - 3.6), 0.8, 1.2, m, edge=0.1))
    for s in SIDES:
        add(beam(f"back_post{s}", (s * 8.6, FLOOR, SEAT_Z - 3.9), (s * 8.6, SEAT_TOP + 5.2, SEAT_Z - 4.2), 0.8, 0.8, m, "dark", up=(0, 0, 1)))
    add(worn(box("dash", (-8.7, 10.2, 15.3), (8.7, 11.7, POST_FRONT - 0.65), m["dark"], 0.16), m))
    dx = SEATS[0]
    for i, (x, r) in enumerate(((dx - 1.3, 0.62), (dx + 0.3, 0.78), (dx + 2.0, 0.55))):
        add(revolve(f"gauge{i}", (x, 11.75, 15.85), (0, 0.75, -0.66), [(-0.5, r), (0.25, r), (0.3, r - 0.14), (0.18, r - 0.16)], m["steel"], 12))
    steering_wheel(add, (dx, FLOOR, SEAT_Z - 1.5), 2.2, 0.24, m["dark"], m["dark"], 15.6, column_radius=0.28, spokes=3)
    add(pipe("gear", [(-2.6, FLOOR, 13.2), (-2.7, FLOOR + 3.2, 13.0), (-2.9, FLOOR + 6.0, 12.4)], 0.17, m["steel"], sides=7))
    add(ball("knob", (-2.9, FLOOR + 6.2, 12.35), 0.46, m["hide"], detail=1))


def build_body(m):
    parts = []
    add, more = collector(parts, rng)
    for build in (frame, tail, under, nose, lamps, lid, wheel_plates, posts, walls, doors, roof, inside):
        build(m, add, more)
    return parts


# --- the axles -------------------------------------------------------------------------------------------------------------------------------

def build_axles(m, lift=0.0):
    """A suspension: a differential at each axle at the wheels' rest height (the game draws the drive axles from their middles to the wheels), the
    driveshafts from a transfer box, a leaf spring pack under each girder at each axle with its hangers, a shock by each wheel; lift lower for
    the off-road one, on longer packs."""
    parts = []
    add, more = collector(parts, rng)
    y = HUB - lift
    for z in (FRONT_Z, REAR_Z):
        add(worn(revolve(f"diff{z}", (0.0, y, z), (0, 0, 1), [(-1.7, 0.6), (-1.5, 1.2), (-0.7, 1.75), (0.7, 1.75), (1.5, 1.2), (1.7, 0.6)], m["iron"], 14), m, width=0.1))
        add(cylinder(f"housing{z}", (0.0, y, z), 0.95, 2 * RAIL_X + 2.0, m["dark"], axis="x", segments=12, bevel=0.1))
        for s in SIDES:
            for k, (half, dy) in enumerate(((5.0, -0.55), (4.0, -1.0), (2.9, -1.45), (1.8, -1.9))[:4 if lift else 3]):
                add(box(f"leaf{s}{z}{k}", (s * RAIL_X - 0.55, y + dy - 0.42, z - half), (s * RAIL_X + 0.55, y + dy, z + half), m["steel"], 0))
            add(worn(box(f"clamp{s}{z}", (s * RAIL_X - 0.75, y - 2.1 - 0.4 * (lift > 0), z - 0.8), (s * RAIL_X + 0.75, y + 1.1, z + 0.8), m["iron"], 0.1), m))
            for end in SIDES:
                add(beam(f"hanger{s}{z}{end}", (s * RAIL_X, y - 1.0, z + end * 4.8), (s * RAIL_X, RAIL_LOW + 0.3, z + end * 5.0), 0.8, 0.5, m, "dark", up=(0, 0, 1)))
            tx, bx = (RAIL_X + 1.3, RAIL_X + 1.7) if z == FRONT_Z else (RAIL_X - 1.0, RAIL_X - 1.5)
            top, low = Vector((s * tx, 2.65, z - 1.6)), Vector((s * bx, y, z - 0.9))
            add(pipe(f"shock{s}{z}", [tuple(top.lerp(low, 0.4)), tuple(low)], 0.27, m["steel"], sides=7))
            add(pipe(f"shock_body{s}{z}", [tuple(top), tuple(top.lerp(low, 0.55))], 0.48, m["dark"], sides=9))
    tz = 4.0
    add(worn(box("transfer", (-1.5, HUB + 0.1, tz - 1.7), (1.5, 1.0, tz + 1.7), m["iron"], 0.15), m))
    add(beam("transfer_beam", (0.3 - RAIL_X, 0.75, tz), (RAIL_X - 0.3, 0.75, tz), 0.9, 0.7, m, "dark"))
    for name, a, b, r in (("front", (0, HUB + 0.8, tz + 1.6), (0, y, FRONT_Z - 1.4), 0.42), ("rear", (0, HUB + 0.8, tz - 1.6), (0, y, REAR_Z + 1.4), 0.5),
                          ("in", (0, 4.2, ENGINE[2] - 3.4), (0, HUB + 1.2, tz + 1.4), 0.5)):
        add(pipe(f"shaft_{name}", [a, b], r, m["steel"], sides=8))
    return parts


# --- output ---------------------------------------------------------------------------------------------------------------------------------

def materials():
    # The paint is one texture of a warm grey (its mean 0.46, 0.40, 0.35); its own normal map is cracked like dry mud, so it takes the scratches
    # of another.
    paint, scratched = "BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_13_n.dds"
    t = tiled_material
    return {
        "taupe": t("Leaf", paint, 27, scratched, rough=0.8, tint=(0.80, 0.83, 0.80)),
        "taupe2": t("LeafField", paint, 22, scratched, rough=0.85, tint=(0.71, 0.735, 0.71)),
        "hull": t("Hull", paint, 24, "Corrosion_C_12_n.dds", rough=0.6, tint=(0.735, 0.775, 0.79)),
        "hull2": t("HullLap", paint, 19, "Corrosion_C_12_n.dds", rough=0.6, tint=(0.69, 0.735, 0.775)),
        "iron": t("Iron", "Scratch_C_13.dds", 15, scratched, rough=0.6, tint=(0.315, 0.275, 0.235)),
        "dark": t("Dark", "wall02.dds", 12, "wall02_n.dds", rough=0.7),
        "steel": t("Steel", "Scratch_C_13.dds", 8, rough=0.5, tint=(0.365, 0.33, 0.295)),
        "edge": t("Edge", "Scratch_C_13.dds", 7, scratched, rough=0.5, tint=(0.52, 0.47, 0.405)),
        "bare": t("Bare", "Scratch_C_13.dds", 6, scratched, rough=0.5, tint=(0.43, 0.395, 0.35)),
        "burnt": t("Burnt", paint, 11, scratched, rough=0.8, tint=(0.47, 0.415, 0.375)),
        "yellow": t("Yellow", "Severe_C_25.dds", 15, "Severe_C_25_n.dds", rough=0.7, tint=(0.72, 0.65, 0.80)),
        "white": t("White", "Scratch_C_82.dds", 17, scratched, rough=0.9, tint=(0.80, 0.80, 0.80)),
        "canvas": t("Canvas", "Tiling_Cloth_diffuse.dds", 15, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.60, 0.585, 0.54)),
        "hide": t("Hide", "Leatheresque_DIF.dds", 20, "Leatheresque_NML.dds", rough=0.95, tint=(0.73, 0.72, 0.8)),
        "timber": t("Timber", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.9, tint=(0.70, 0.62, 0.535)),
        "timber_end": t("TimberEnd", "OldTimber_DIF.dds", 9, "OldTimber_NML.dds", rough=0.9, tint=(0.79, 0.705, 0.615)),
        "rope": t("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.5, 0.52, 0.56)),
        "grille": t("Core", "metalstep.dds", 5, rough=0.8, tint=(0.32, 0.32, 0.32)),
        "glow": t("Lens", "Scratch_C_45.dds", 30, rough=0.4, bump=False, tint=(0.98, 0.88, 0.64)),
        # The stock tyres' own (build_tyres.py), for the spare one.
        "rubber": t("Rubber", "rubber.png", 7, own=True, rough=0.95, tint=(0.72, 0.68, 0.63)),
        "sidewall": t("Sidewall", "basicGate.dds", 8.5, "basicGate_n.dds", rough=0.95, tint=(0.185, 0.153, 0.142)),
        "rim": t("Rim", "armour.png", 7.4, own=True, rough=0.95, tint=(0.56, 0.48, 0.41)),
    }


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = materials()
    dirt = grime(-7.0, 5.0, dark=0.6, patch=0.34, size=8.0)
    used, objects = [], {}
    for name, build in (("body", build_body), ("axles", build_axles), ("axles_lifted", lambda m: build_axles(m, 1.5)), ("deck", build_deck), ("cargo", build_bed), ("bus", build_box),
                        ("turrets", build_guns), ("armour_scrap", build_scrap), ("armour_plates", build_plates), ("armour_heavy", build_heavy)):
        ob = objects[name] = join(f"madbeep_brick_{name}", build(m))
        if "--no-ao" not in ARGS:
            bake_vertex_ao(ob)
        used += export_tiled(ob, "MadBeepBrickB", os.path.join(OUT_DIR, f"madbeep_brick_{name}.mesh"), dirt)
        ob.hide_render = True       # or it would shade what is baked after it
        ob.data.calc_loop_triangles()
        print(f"TRIANGLES {name}: {len(ob.data.loop_triangles)}")
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_brick_b.material"), "MadBeepBrickB", used, OUT_DIR)
    if PICTURE:
        front, twin = (join(name, tyre(name, (0, 0, 0), (1, 0, 0), m, wide)) for name, wide in (("front_wheel", 1.85), ("twin_wheel", 1.45)))
        wheels = [placed(front, (s * 10, HUB, FRONT_Z)) for s in SIDES] + [placed(twin, (s * (9 + d), HUB, REAR_Z)) for s in SIDES for d in (-1.7, 1.7)]
        stock = [objects["body"], objects["deck"]]
        for ob in stock:
            ob.hide_render = False
        picture(stock, PICTURE, wheels, beneath=[suspension_frame([(FRONT_Z, 8.1, HUB), (REAR_Z, 5.8, HUB)])])


main()
