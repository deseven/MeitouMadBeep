"""The Biter's armour, three stages over the stock body, made of what the gate had left: scrap (loose sheets, boards and bars over what is hit
first), plates (short leaves that fit, on clips and angles) and heavy (the gate shut again: whole leaves round the cab, the engine, the wheels and
the bed). Space and names as in biter_plan.py.

What they keep clear of: the front tyres at full lock and full travel (up to y 4.45 with the widest ones, their outer faces at x 14.45), the
chains from the gate to the ram, the widest engine (half widths 5.4 up to y 8.5, 2.1 up to 10.1, from z 8.4 to 23.5), the steps, the guns over
y 12.2.
"""
import math

from blendkit import box, hull
from formkit import V, bolts, cut, revolve
from biter_gatekit import (Face, band, beam, corner_bolts, cutter, frame_rim, hoop, lashing, panel, portcullis, rect, ring, rod, slot_window, strap_hinge,
                           worn)
from biter_plan import DECK, DECK_BACK, EYES, G, RAIL_H, SIDES, UP, collector, rail_y, side_face


def between(s, a, b):
    """The upright outer face over the line from a to b, both (|x|, z), a the one further ahead (or further in, on a front): what lies d from a is
    at across s * d."""
    p, q = V((s * a[0], 0, a[1])), V((s * b[0], 0, b[1]))
    return Face(tuple(p), tuple((q - p) * s), (0, 1, 0))


def angles(name, spots, m, size=1.0):
    """Short angle irons between a plate and what carries it: [(point on the carrier, point on the plate)]."""
    return [beam(f"{name}{i}", a, b, size, 0.55, m, "iron", edge=0.07) for i, (a, b) in enumerate(spots)]


def tilted(face, at, degrees):
    """The same face with its origin at (across, up) and turned in its own plane."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return Face(face.at(*at), tuple(face.u * c + face.v * s), tuple(face.v * c - face.u * s))


def build_scrap(m):
    """Scrap: a torn bit of grating, a sheet and a board before the cooler, boards on the threshold before the right front tyre and a sheet before the
    left one, a tilted plate hung over the bar of either door, a sheet tied to the chain beside the engine, one over the bed's timber, flaps behind
    the rear wheels."""
    parts, add, more = collector(32)
    # Before the cooler: a crooked bar bolted on its frame, a bit of the grating on it, a torn sheet on two hooks, a board tied across the rams.
    add(beam("bar", (-4.7, 4.75, 25.75), (4.6, 4.1, 25.75), 0.6, 0.95, m, "iron", edge=0.1))
    add(bolts("bar_bolts", [((x, 4.43 - x * 0.07, 26.05), (0, 0, 1)) for x in (-4.1, 4.0)], m["steel"], 0.3, 0.24))
    more(portcullis("bit", tilted(Face((-2.55, 2.35, 26.6), (1, 0, 0), (0, 1, 0)), (0, 0), -9), (-0.85, 0.95), (-1.9, 0.3, 2.5), m, "steel", radius=0.3, joint=0.54, spike=0.9))
    sheet = tilted(Face((1.7, 2.3, 26.75), (1, 0, 0), (0, 1, 0)), (0, 0), 6)
    add(panel("sheet", sheet, [(-1.9, -2.4), (0.9, -2.6), (2.1, -1.5), (2.2, 2.5), (-1.7, 2.7)], 0.3, m, "taupe2", border=0, edge=0.09))
    for u in (-1.0, 1.5):
        x, y, _ = sheet.at(u, 2.2)
        add(band(f"sheet_hook{u}", [(x, 4.0, 26.4), (x, 5.15, 26.4), (x, 5.15, 25.4), (x, 4.85, 25.4)], 0.6, 0.16, (-1, 0, 0), m, "steel", edge=0))
    add(beam("board", (-7.6, 2.62, 29.15), (7.2, 2.5, 28.75), 1.75, 0.62, m, "timber", edge=0.12))
    for x in (-5.8, 5.7):
        more(lashing(f"board_tie{x}", (x, 2.56, 28.95 + 0.03 * x), (1, 0, -0.03), 1.75, 0.62, m, 4, 0.2))
    # Before the tyres: three boards on the threshold on the right, a sheet on the left.
    for i, (x, low, high, mat) in enumerate(((-8.55, -5.3, 0.1, "timber"), (-10.0, -5.7, 1.1, "taupe"), (-11.45, -5.2, -0.6, "timber"))):
        add(panel(f"guard{i}", Face((x, 0, 29.25), (1, 0, 0), (0.02 * (i - 1), 1, 0)), rect(-0.68, 0.68, low, high, cuts=(0, 0, 0.6 if i == 1 else 0, 0)), 0.45, m, mat, border=0, edge=0.09))
        add(bolts(f"guard_bolts{i}", [((x, y, 29.25), (0, 0, 1)) for y in (-4.2, -2.8)], m["steel"], 0.27, 0.2))
    add(beam("guard_strap", (-12.0, -1.7, 28.62), (-7.9, -1.4, 28.62), 0.34, 0.8, m, "iron", edge=0.06))
    left = tilted(Face((10.2, -2.6, 29.3), (1, 0, 0), (0, 1, 0)), (0, 0), -6)
    shape = [(-2.4, -2.7), (1.7, -2.7), (2.4, -1.6), (2.4, 2.0), (1.2, 3.1), (-2.4, 2.9)]
    add(panel("guard_sheet", left, shape, 0.36, m, "blue", border=0, edge=0.1))
    add(corner_bolts("guard_sheet_bolts", left, shape, 0.5, m, radius=0.28))
    for x in (8.9, 11.2):
        add(beam(f"guard_pack{x}", (x, -3.3, 28.6), (x, -3.3, 29.05), 1.1, 1.0, m, "iron", edge=0.06))
    # Over the doors: a quarter of a leaf on the driver's side, hooked over the drop bar, a board above it; a smaller sheet on the other.
    quarter = tilted(side_face(-1, 11.45, -1.2, 0.03), (0, 1.2), 6)
    shape = rect(-4.4, 4.2, -3.7, 3.9, cuts=(0, 0.9, 0, 0))
    plate = panel("quarter", quarter, shape, 0.55, m, "taupe", field="taupe2", border=0.95, sink=0.24, slope=0.26, edge=0.16)
    cut(plate, cutter("quarter_torn", quarter, [(1.6, 6.0), (1.9, 3.3), (2.7, 3.0), (3.0, 1.9), (3.7, 1.8), (6.5, 0.6), (6.5, 6.0)], m))
    add(plate)
    add(corner_bolts("quarter_bolts", quarter, shape, 0.5, m, radius=0.33, skip=(3,)))
    for k in range(2):
        add(panel(f"quarter_mark{k}", Face(quarter.at(0, 0, -0.19), quarter.u, quarter.v), [(-2.4 + 2.2 * k, -2.0), (-1.3 + 2.2 * k, -2.0), (0.2 + 2.2 * k, 0.6), (-0.9 + 2.2 * k, 0.6)],
                  0.06, m, "white", border=0, edge=0))
    small = tilted(side_face(1, 11.2, -2.7), (0, 1.9), 5)
    shape = [(-2.6, -2.4), (1.9, -2.4), (2.6, -1.5), (2.5, 2.6), (-2.6, 2.6)]
    add(panel("small", small, shape, 0.4, m, "iron", border=0, edge=0.12))
    add(corner_bolts("small_bolts", small, shape, 0.5, m, radius=0.3))
    for s, spots in ((-1, (-4.4, -1.3)), (1, (-4.4, -1.4))):
        for z in spots:
            x0, x1 = s * 9.72, s * (10.69 if s > 0 else 10.92)
            add(band(f"hook{s}{z}", [(x0, 4.1, z), (x0, 4.78, z), (x1, 4.78, z), (x1, 3.0, z)], 0.8, 0.2, (0, 0, -s), m, "steel", edge=0))
    add(beam("door_board", (-10.5, 7.2, -6.2), (-10.42, 7.75, 5.1), 0.45, 1.2, m, "timber", edge=0.1))
    add(bolts("door_board_bolts", [((-10.72, y, z), (-1, 0, 0)) for y, z in ((7.25, -5.5), (7.7, 4.4))], m["steel"], 0.33, 0.24))
    # Beside the engine on the right a sheet on the rail, tied to the chain.
    lean = Face((-6.75, 1.3, 18.3), (0, 0.05, 1), (-0.17, 1, 0))
    shape = [(-3.4, 0.0), (3.3, 0.0), (3.3, 2.3), (1.6, 3.6), (-2.6, 3.9), (-3.4, 3.0)]
    add(panel("flank", lean, shape, 0.32, m, "blue", border=0, edge=0.1))
    for z, y in ((16.6, 4.7), (19.4, 4.4)):
        add(rod(f"flank_tie{z}", (-7.25, y - 0.4, z), (-(11.4 - 5.35 * (z - 7.4) / 18.7), 10.2 - 6.8 * (z - 7.4) / 18.7 - 0.5, z + 0.1), 0.13, m["rope"], 5))
        add(ring(f"flank_knot{z}", (-7.25, y - 0.45, z), (0, 0.4, 1), 0.36, 0.13, m["rope"], 8, 5))
    # On the bed's timber a sheet on two bent irons, above the reach of the widest tyre.
    over = tilted(side_face(-1, 12.8, -15.6), (0, 7.05), -4)
    shape = [(-3.6, -2.6), (3.4, -2.6), (3.4, 2.0), (2.5, 2.9), (-3.6, 2.9)]
    add(panel("over", over, shape, 0.36, m, "taupe", border=0, edge=0.11))
    add(corner_bolts("over_bolts", over, shape, 0.5, m, radius=0.3))
    for z in (-17.6, -13.8):
        add(band(f"over_hook{z}", [(-10.1, 5.2, z), (-10.1, 6.12, z), (-12.4, 6.12, z), (-12.4, 8.6, z)], 0.8, 0.22, (0, 0, -1), m, "steel", edge=0))
    # Behind the rear wheels, on the beam across under the bed: two boards on the right, a sheet on the left.
    for i, (x, low) in enumerate(((-9.6, -6.3), (-11.2, -5.9))):
        add(panel(f"flap{i}", Face((x, 0, -26.4), (-1, 0, 0), (0, 1, 0)), rect(-0.74, 0.74, low, -1.9), 0.4, m, "timber" if i else "taupe2", border=0, edge=0.09))
    rear = tilted(Face((10.5, -3.9, -26.45), (-1, 0, 0), (0, 1, 0)), (0, 0), 5)
    shape = [(-1.9, -2.2), (1.9, -2.2), (1.9, 2.1), (-1.0, 2.1), (-1.9, 1.2)]
    add(panel("flap_sheet", rear, shape, 0.32, m, "iron", border=0, edge=0.09))
    add(bolts("flap_bolts", [((x, -2.55, -26.42), (0, 0, -1)) for x in (-9.6, -11.2, 9.6, 11.3)], m["steel"], 0.3, 0.24))
    return parts


def build_plates(m):
    """The plates: more of the gate's leaves. A buttress on either side from the gate's post down to the sill, under the doors' slits; a slotted leaf
    along either side of the engine, inside the chains; two short ones on the threshold before the front wheels and a piece of portcullis before
    the cooler; a shutter over the passenger's portcullis; two more on the bed's timber; a skirt over the tank and the chest."""
    parts, add, more = collector(31)
    for s in SIDES:
        # The buttress, clear of the door's hinges and bar, on a clip round the post and two ears on the sill.
        face = side_face(s, 11.85, 0, -0.03)
        outline = [(-s * z, y) for z, y in ((5.1, -3.5), (6.05, 7.5), (3.9, 7.5), (-5.7, 1.3), (-5.7, -3.5))]
        add(panel(f"buttress{s}", face, outline, 0.85, m, "taupe", field="taupe2" if s > 0 else "blue", border=1.15, sink=0.28, slope=0.3, edge=0.2))
        add(corner_bolts(f"buttress_bolts{s}", face, outline, 0.55, m, radius=0.36))
        for i, y in enumerate((-1.9, 5.3)):
            z0 = G(s * 11.3, y)[2]
            add(worn(box(f"clip_pack{s}{i}", (min(s * 11.2, s * 11.75), y - 0.5, z0 - 1.2), (max(s * 11.2, s * 11.75), y + 0.5, z0 + 1.1), m["iron"], 0.06), m))
            clip = side_face(s, 12.12 - (0.2 if i else 0.0), z0)
            add(panel(f"clip{s}{i}", clip, rect(-2.1, 2.1, y - 0.62, y + 0.62, 0.25), 0.4, m, "iron", border=0, edge=0.08))
            add(bolts(f"clip_bolts{s}{i}", [(clip.at(u, y), clip.w) for u in (-1.35, 0.0, 1.35)], m["steel"], 0.27, 0.2))
        for z in (-3.6, 1.2):
            add(beam(f"buttress_ear{s}{z}", (s * 10.4, -2.4, z), (s * 11.4, -2.4, z), 1.1, 0.7, m, "iron"))
        # The leaf by the engine, on three angles on the rail, a slot for its heat.
        flank = side_face(s, 7.05)
        line = [(-s * z, y) for z, y in ((13.0, 1.2), (13.0, 4.6), (14.3, 5.8), (18.4, 5.2), (22.0, 3.8), (25.7, 2.95), (25.7, 1.7))]
        plate = panel(f"flank{s}", flank, line, 0.5, m, "taupe" if s > 0 else "blue", border=0, edge=0.14)
        lip = slot_window(f"flank_slot{s}", plate, flank, (-s * 16.4, 3.5), 3.4, 0.9, m, lip=0.42, out=0.3, lift=-0.12)
        add(plate)
        add(lip)
        add(bolts(f"flank_bolts{s}", [(flank.at(-s * z, y), flank.w) for z, y in ((13.7, 1.95), (13.7, 4.6), (19.6, 2.1), (19.6, 4.2), (25.0, 2.4))], m["steel"], 0.3, 0.22))
        for i, z in enumerate((13.9, 19.6, 24.6)):
            y = rail_y(z) + RAIL_H / 2
            add(worn(hull(f"flank_angle{s}{i}", [(s * x, yy, z + b * 0.5) for b in SIDES for x, yy in ((5.2, y), (6.56, y), (6.56, y + 1.5), (6.25, y + 1.5), (5.2, y + 0.3))], m["iron"], 0.06), m))
        # The short one on the threshold, turned back outward.
        x0 = 10.35
        front = Face((s * x0, -3.5, 29.9), (1, 0, -0.32 * s), (0, 1, -0.06))
        shape = [(s * u, v) for u, v in ((-2.25, -1.9), (1.4, -1.9), (2.5, -0.6), (2.5, 4.0), (1.1, 5.5), (-2.25, 5.5))]
        add(panel(f"guard{s}", front, shape, 0.7, m, "taupe" if s < 0 else "blue", field="taupe2", border=0.7, sink=0.2, slope=0.2, edge=0.16))
        add(corner_bolts(f"guard_bolts{s}", front, shape, 0.42, m, radius=0.3))
        for u in (-1.2, 1.2):
            add(beam(f"guard_rib{s}{u}", front.at(u, -1.5, -0.95), front.at(u, 5.0, -0.95), 0.8, 0.5, m, "iron", up=tuple(front.w), edge=0.08))
        add(beam(f"guard_stay{s}", front.at(-s * 1.2, 4.2, -1.1), (s * 6.7, 0.3, 24.4), 0.6, 0.6, m, "iron", edge=0.08))
    # White marks on the left guard, half of an arrow that went on over the next leaf.
    front = Face((10.35, -3.5, 29.9), (1, 0, -0.32), (0, 1, -0.06))
    field = Face(front.at(0, 0, -0.13), front.u, front.v)
    for i in range(3):
        v = -0.65 + i * 1.45
        add(panel(f"guard_mark{i}", field, [(-1.1, v), (1.4, v + 0.8), (1.4, v + 1.6), (-1.1, v + 0.8)], 0.07, m, "white", border=0, edge=0))
    # The portcullis before the cooler, hung on a bar between the stubs.
    grate = Face((0, 0, 27.0), (1, 0, 0), (0, 1, 0))
    more(portcullis("guard_grate", grate, (-2.55, -0.85, 0.85, 2.55), (-0.6, 1.4, 3.4, 5.4), m, "steel", radius=0.32, joint=0.6, spike=1.5))
    for s in SIDES:
        for v in (-0.6, 1.4):
            add(rod(f"guard_bar{s}{v}", (s * 2.6, v, 27.0), (s * 4.4, v, 27.0), 0.27, m["iron"], 7))
        add(beam(f"grate_stay{s}", (s * 2.55, 5.3, 26.8), (s * 3.9, 4.9, 25.2), 0.55, 0.4, m, "iron", edge=0.06))
    # The shutter on the passenger's portcullis, hung over one of its bars.
    shut = Face(G(4.8, 0, 2.05), (8.0, 0, -0.55), UP)
    shape = rect(-3.7, 3.3, 2.5, 6.9, cuts=(0.9, 0, 0, 0.9))
    add(panel("shutter", shut, shape, 0.45, m, "taupe", field="taupe2", border=0.8, sink=0.18, slope=0.2, edge=0.12))
    add(corner_bolts("shutter_bolts", shut, shape, 0.4, m, radius=0.26))
    for u in (-2.4, 2.0):
        more([o for o in hoop(f"shutter_hook{u}", shut.at(u, 7.6, -0.4), tuple(shut.u), 1.0, 1.5, m, 0.7, 0.2, nuts=False)])
    # The two on the timber, each on a pair of straps over it.
    for i, (za, zb, high, mat, field_mat) in enumerate(((-8.3, -16.7, 9.5, "taupe", "taupe2"), (-17.3, -25.6, 8.8, "blue", None))):
        mid = (za + zb) / 2
        face = side_face(-1, 11.55, mid)
        half = (za - zb) / 2
        shape = rect(-half, half, 5.6, high, cuts=(0, 0, 1.3, 0) if i == 0 else (0, 0, 0, 1.6))
        add(panel(f"wale{i}", face, shape, 0.6, m, mat, field=field_mat, border=0.95 if field_mat else 0, sink=0.24, slope=0.26, edge=0.17))
        add(corner_bolts(f"wale_bolts{i}", face, shape, 0.5, m, radius=0.32))
        for u in ((-2.9, 0.3), (-0.4, 2.7))[i]:
            z = mid + u
            add(band(f"wale_strap{i}{u}", [(-11.55, 7.6, z), (-11.55, 6.12, z), (-12.3, 6.12, z), (-12.3, 4.5, z)], 0.8, 0.26, (0, 0, 1), m))
            add(beam(f"wale_leg{i}{u}", (-10.6, 5.7, z), (-10.6, high - 0.9, z), 0.6, 0.55, m, "iron", up=(1, 0, 0), edge=0.07))
    # The skirts under the bed's front corners.
    for s in SIDES:
        # Clear of the widest tyres, which come forward to z -11.1.
        face = side_face(s, 13.0, -8.75)
        shape = rect(-2.1, 2.1, -5.5, -0.4, cuts=(0.9, 0.9, 0, 0))
        add(panel(f"skirt{s}", face, shape, 0.4, m, "taupe2", border=0, edge=0.12))
        add(corner_bolts(f"skirt_bolts{s}", face, shape, 0.5, m, radius=0.28))
    return parts


def build_heavy(m):
    """Heavy: the gate shut again. A whole leaf over either door, a plate with a slit behind the passenger's grating, leaves either side of the engine
    with a strip of roof (its middle stays open), the gate's second wing before the ram with the ram's heads through it, plates over the front
    wheels, leaves round the rear ones, along the bed's right and on the tail gate."""
    parts, add, more = collector(33)
    around_cab(m, add, more)
    around_engine(m, add, more)
    before_ram(m, add, more)
    around_bed(m, add, more)
    return parts


def around_cab(m, add, more):
    """The leaves over the doors, hung on the gate's posts, and the plate behind the grating."""
    for s in SIDES:
        face = side_face(s, 12.35)
        outline = [(-s * z, y) for z, y in ((5.6, -3.6), (6.85, 10.4), (-5.1, 10.4), (-6.1, 9.4), (-6.1, -2.4), (-4.9, -3.6))]
        plate = panel(f"door{s}", face, outline, 0.9, m, "taupe" if s < 0 else "blue", field="taupe2", border=1.2, sink=0.3, slope=0.32, edge=0.2)
        lip = slot_window(f"door_slit{s}", plate, face, (-s * 0.2, EYES), 3.5, 0.9, m, lip=0.5, out=0.4)
        more([plate, lip])
        for y in (0.6, 6.4):
            more(strap_hinge(f"door_hinge{s}{y}", face, (-s * (5.45 + 0.09 * y), y), 7.4, 2.1, m, 1.3, 0.4, 0.75, way=s))
        add(ring(f"door_ring{s}", (s * 12.65, 3.7, -4.55), (1, 0, 0), 0.72, 0.17, m["steel"], 12, 5))
        more(angles(f"door_ear{s}", [((s * 10.4, -2.7, z), (s * 11.6, -2.7, z)) for z in (-4.0, 0.0, 3.4)], m, 1.2))
    # Behind the portcullis, so that it stands clear of the longest engine: the grating's face, a little further in.
    back = Face(G(4.8, 0, 1.03), (8.0, 0, -0.55), UP)
    plate = panel("grate_plate", back, rect(-3.95, 3.95, 6.7, 10.7), 0.4, m, "blue", border=0, edge=0.1)
    more([plate, slot_window("grate_slit", plate, back, (0, EYES + 0.05), 3.6, 0.9, m, lip=0.4, out=0.24, lift=-0.14)])


def around_engine(m, add, more):
    """The leaves beside the engine on the cradle's rails: by the gate one with a hole for the exhaust, ahead of it two on a common post, the first
    with a window for the heat; over them a strip that leans in. A plate over either front wheel, high enough for the widest tyre."""
    for s in SIDES:
        # By the gate, outside the knee and the flange of the pipe.
        neck = side_face(s, 7.1)
        outline = [(-s * z, y) for z, y in ((8.95, 2.0), (8.95, 8.5), (14.95, 8.5), (14.95, 2.0))]
        plate = panel(f"neck{s}", neck, outline, 0.55, m, "taupe2", border=0, edge=0.14)
        hole = [(-s * 11.0 + 1.95 * math.cos(math.tau * k / 12), 3.6 + 1.95 * math.sin(math.tau * k / 12)) for k in range(12)]
        cut(plate, cutter(f"neck_hole{s}", neck, hole, m, 1.2))
        add(plate)
        add(frame_rim(f"neck_rim{s}", neck, hole, 0.5, 0.26, m, lift=-0.1))
        add(corner_bolts(f"neck_bolts{s}", neck, outline, 0.6, m, radius=0.32))
        face = side_face(s, 6.35)
        first = [(-s * z, y) for z, y in ((15.25, 1.6), (15.25, 8.5), (19.35, 8.5), (19.35, 1.8))]
        second = [(-s * z, y) for z, y in ((19.85, 1.85), (19.85, 8.5), (20.6, 8.5), (22.7, 6.2), (24.0, 3.3), (24.0, 2.05))]
        plate = panel(f"shutter{s}", face, first, 0.5, m, "taupe" if s > 0 else "blue", border=0, edge=0.14)
        more([plate, slot_window(f"shutter_window{s}", plate, face, (-s * 17.3, 5.1), 2.7, 3.3, m, lip=0.42, out=0.3, cut_=0.4, lift=-0.14)])
        for k in range(3):
            y = 4.05 + k * 1.05
            add(beam(f"louvre{s}{k}", face.at(-s * 15.85, y, -0.3), face.at(-s * 18.75, y, -0.3), 0.85, 0.18, m, "steel", up=(s * 0.7, 0.71, 0), edge=0))
        plate = panel(f"wing{s}", face, second, 0.5, m, "blue" if s > 0 else "taupe", border=0, edge=0.14)
        more([plate, slot_window(f"wing_slot{s}", plate, face, (-s * 21.6, 3.5), 2.5, 0.8, m, lip=0.42, out=0.3, cut_=0.25, lift=-0.14)])
        add(rod(f"shutter_pin{s}", face.at(-s * 19.6, 1.3, 0.05), face.at(-s * 19.6, 8.9, 0.05), 0.34, m["steel"], 9))
        for y in (2.5, 7.6):
            for way, reach in ((1, 2.6), (-1, 2.2 if y < 5 else 1.4)):
                u, w = -s * 19.6, 0.5
                strip = [(u, y - w), (u + s * way * (reach - 0.6), y - w * 0.75), (u + s * way * reach, y), (u + s * way * (reach - 0.6), y + w * 0.75), (u, y + w)]
                add(panel(f"shutter_strap{s}{y}{way}", Face(face.at(0, 0, 0.24), face.u, face.v), strip, 0.28, m, "iron", border=0, edge=0.06))
            add(revolve(f"shutter_eye{s}{y}", face.at(-s * 19.6, y - 0.75, 0.05), tuple(face.v), [(0, 0.56), (1.5, 0.56)], m["iron"], 10))
        # The strip over them, bent in toward the middle.
        roof = Face((s * 6.35, 8.4, 0), (0, 0, -s), (-s * 2.1, 0.9, 0))
        for i, (za, zb) in enumerate(((9.0, 14.95), (15.2, 20.4))):
            strip = rect(min(-s * za, -s * zb), max(-s * za, -s * zb), 0, 2.3, cuts=((0, 0, 0.9, 0) if s < 0 else (0, 0, 0, 0.9)) if i else None)
            add(panel(f"roof{s}{i}", roof, strip, 0.4, m, "taupe" if i else "blue", border=0, edge=0.12))
            add(bolts(f"roof_bolts{s}{i}", [(roof.at(-s * z, 0.55), roof.w) for z in (za + 0.9, zb - 0.9)], m["steel"], 0.3, 0.22))
        for z in (14.6, 15.7):
            add(beam(f"roof_rib{s}{z}", (s * 5.95, 1.9, z), (s * 5.95, 8.2, z), 0.6, 0.45, m, "iron", up=(1, 0, 0), edge=0))
        # Over the wheel: a bent plate under the chain, stiffened on top, on two arms from the leaves.
        x = 11.5
        line = [(x, 1.9, 11.75), (x, 4.6, 14.0), (x, 4.6, 21.5), (x, 2.9, 24.3)]
        add(band(f"fender{s}", [(s * a, b, c) for a, b, c in line], 5.3, 0.42, (1, 0, 0), m, "taupe2", edge=0.12))
        for z in (14.35, 17.75, 21.15):
            add(beam(f"fender_rib{s}{z}", (s * 8.95, 5.16, z), (s * 14.05, 5.16, z), 0.75, 0.34, m, "iron", edge=0.08))
        for a, b in (((15.6, 3.6), (14.7, 4.4)), ((22.9, 2.6), (22.3, 3.9))):
            add(beam(f"fender_arm{s}{a}", (s * 6.2, a[1], a[0]), (s * 9.6, b[1], b[0]), 0.75, 0.6, m, "iron", edge=0.08))


def before_ram(m, add, more):
    """The second wing of the gate across the front, the ram's heads through two holes in it, a slot and louvres for the cooler's air; a shorter leaf
    swept back on either side before the tyres."""
    face = Face((0, 0, 31.25), (1, 0, 0), (0, 1, 0))
    mid = rail_y(28.0) - 0.05
    outline = rect(-9.2, 9.2, -3.7, 5.7, cuts=(0.8, 0.8, 1.7, 1.7))
    plate = panel("front", face, outline, 0.7, m, "taupe", border=0, edge=0.2)
    for s in SIDES:
        hole = [(p + s * 5.75, q + mid) for p, q in rect(-2.2, 2.2, -2.55, 2.55, 0.35)]
        cut(plate, cutter(f"front_hole{s}", face, hole, m))
        add(frame_rim(f"front_rim{s}", face, hole, 0.62, 0.36, m, lift=-0.1))
    more([slot_window("front_slot", plate, face, (0, 4.05), 10.4, 1.0, m, lip=0.5, out=0.34, lift=-0.18),
          slot_window("front_window", plate, face, (0, 0.35), 5.0, 4.0, m, lip=0.5, out=0.34, cut_=0.5, lift=-0.18)])
    add(plate)
    for k in range(4):
        y = -1.1 + k * 0.98
        add(beam(f"front_louvre{k}", (-2.55, y, 30.75), (2.55, y, 30.75), 1.0, 0.22, m, "steel", up=(0, 0.72, 0.69), edge=0.05))
    for x in (-3.4, 0, 3.4):
        add(rod(f"front_bar{x}", (x, 3.4, 30.85), (x, 4.7, 30.85), 0.26, m["steel"], 7))
    add(bolts("front_bolts", [((s * x, y, 31.25), (0, 0, 1)) for s in SIDES for x, y in ((8.5, -2.6), (8.5, 3.3), (6.9, 5.0), (3.2, -3.1))], m["steel"], 0.38, 0.26))
    for s in SIDES:
        # Its stays, back to the rails.
        add(beam(f"front_stay{s}", (s * 7.3, 3.2, 30.6), (s * 6.0, 1.7, 25.9), 0.9, 0.7, m, "iron", edge=0.09))
        side = between(s, (9.0, 31.0), (13.9, 27.9))
        run = 5.8
        outline = [(s * d, y) for d, y in ((0.0, -4.9), (run - 1.0, -4.9), (run, -3.9), (run, 1.6), (run - 1.6, 3.4), (0.0, 4.3))]
        add(panel(f"sweep{s}", side, outline, 0.65, m, "blue" if s > 0 else "taupe", field="taupe2" if s < 0 else None, border=0.95 if s < 0 else 0, sink=0.24, slope=0.26, edge=0.17))
        add(corner_bolts(f"sweep_bolts{s}", side, outline, 0.55, m, radius=0.34))
        add(beam(f"sweep_arm{s}", (s * 11.5, -3.5, 27.6), (s * 11.9, -3.2, 29.0), 1.3, 1.1, m, "iron", edge=0.1))
        add(beam(f"sweep_stay{s}", (s * 7.5, 1.4, 28.6), (s * 10.6, 1.7, 29.6), 0.8, 0.7, m, "iron", edge=0.09))
    # Half an arrow on the left one, white like the marks behind.
    side = between(1, (9.0, 31.0), (13.9, 27.9))
    for i in range(2):
        v = -2.9 + 2.3 * i
        add(panel(f"sweep_mark{i}", Face(side.at(0, 0, 0.05), side.u, side.v), [(1.0, v), (4.5, v + 1.5), (4.5, v + 2.7), (1.0, v + 1.2)], 0.08, m, "white", border=0, edge=0))


def around_bed(m, add, more):
    """The rear wheels between three leaves a side, wide enough for the widest tyre, closed above by a shelf; one along the timber on the right; one
    that stands on the tail gate."""
    wide, za, zb, low, top = 15.3, -11.3, -22.8, -3.3, 4.75
    for s in SIDES:
        front, back = between(s, (12.5, -6.35), (wide, za)), between(s, (wide, zb), (12.7, -28.9))
        a, b = math.dist((12.5, -6.35), (wide, za)), math.dist((wide, zb), (12.7, -28.9))
        shape = [(s * d, y) for d, y in ((0.0, -4.9), (a - 1.7, -4.9), (a, low), (a, top), (0.0, top))]
        add(panel(f"flare{s}", front, shape, 0.6, m, "blue" if s < 0 else "taupe", border=0, edge=0.16))
        add(corner_bolts(f"flare_bolts{s}", front, shape, 0.6, m, radius=0.34))
        mid = between(s, (wide, za), (wide, zb))
        shape = [(s * d, y) for d, y in ((0.0, low), (za - zb, low), (za - zb, top), (0.0, top))]
        add(panel(f"skirt{s}", mid, shape, 0.6, m, "taupe", field="taupe2", border=1.2, sink=0.3, slope=0.32, edge=0.2))
        shape = [(s * d, y) for d, y in ((0.0, low), (b, -2.2), (b, top), (0.0, top))]
        add(panel(f"tail_flare{s}", back, shape, 0.6, m, "taupe2" if s < 0 else "blue", border=0, edge=0.16))
        add(corner_bolts(f"tail_flare_bolts{s}", back, shape, 0.6, m, radius=0.34))
        for y in (-1.6, 2.9):
            more(strap_hinge(f"skirt_hinge{s}{y}", mid, (s * 0.1, y), 4.6, 1.7, m, 1.05, 0.32, 0.62, way=s))
        # The shelf, a lid on the leaves' edges, over the widest tyre.
        line = [(11.9, -6.2), (12.4, -6.2), (wide - 0.1, za + 0.05), (wide - 0.1, zb - 0.05), (12.6, -28.8), (11.9, -28.8)]
        deck = Face((0, top + 0.29, 0), (0, 0, 1), (1, 0, 0))
        add(panel(f"shelf{s}", deck, [(z, s * x) for x, z in line], 0.3, m, "iron", border=0, edge=0.09))
        for i, (x, y, z, out) in enumerate(((12.0, 2.3, za + 0.15, 14.8), (12.0, 2.3, zb - 0.15, 14.8), (11.9, -0.6, -9.0, 13.5), (11.9, -0.6, -26.6, 13.3))):
            add(beam(f"bracket{s}{i}", (s * x, y, z), (s * out, y, z), 0.8, 0.7, m, "iron", edge=0.09))
    # White marks on the right one, as on the leaf across from it.
    mid = between(-1, (wide, za), (wide, zb))
    field = Face(mid.at(0, 0, -0.25), mid.u, mid.v)
    y = (low + top) / 2
    for i in range(3):
        u = -9.5 + i * 2.5
        for k in SIDES:
            add(panel(f"skirt_mark{i}{k}", field, [(u, y), (u + 1.25, y), (u + 2.65, y + k * 1.75), (u + 1.4, y + k * 1.75)], 0.08, m, "white", border=0, edge=0))
    # Along the timber: a long leaf with two slots on three posts.
    leaf = side_face(-1, 11.8, -17.3, 0.04)
    outline = rect(-9.9, 9.9, 6.5, 11.4, cuts=(0, 0, 0, 1.9))
    plate = panel("right_leaf", leaf, outline, 0.85, m, "blue", field="taupe2", border=1.05, sink=0.28, slope=0.3, edge=0.2)
    for u in (-4.7, 4.3):
        add(slot_window(f"right_slot{u}", plate, leaf, (u, 9.0), 3.8, 0.95, m, lip=0.46, out=0.34))
    add(plate)
    add(corner_bolts("right_bolts", leaf, outline, 0.55, m, radius=0.36))
    for z in (-9.0, -17.3, -25.6):
        add(beam(f"right_post{z}", (-10.95, 5.8, z), (-11.1, 10.7, z), 0.6, 0.7, m, "iron", up=(0, 0, 1), edge=0.09))
    # On the tail gate, taller than it, a slot at a rider's eyes.
    a, b = V((0, DECK - 0.35, DECK_BACK - 0.55)), V((0, 5.6, DECK_BACK - 2.3))
    face = Face(tuple(a), (-1, 0, 0), tuple(b - a))
    face = Face(face.at(0, 0, 0.92), face.u, face.v)
    outline = rect(-6.5, 6.5, -0.2, 9.4, cuts=(0, 0, 1.6, 1.6))
    plate = panel("tail_leaf", face, outline, 0.55, m, "taupe", field="taupe2", border=1.2, sink=0.26, slope=0.28, edge=0.18)
    more([plate, slot_window("tail_slot", plate, face, (0, 7.2), 5.0, 0.95, m, lip=0.46, out=0.34)])
    for u in (-4.4, 4.4):
        add(beam(f"tail_brace{u}", face.at(u, 4.0, -0.75), face.at(u, 8.9, -0.75), 0.8, 0.4, m, "iron", up=tuple(face.w), edge=0.07))
