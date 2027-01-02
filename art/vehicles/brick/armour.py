"""The Brick's armor, hung on the hooks its cab has for it: broken pieces of the town's gate over what is hit first (build_scrap), the gate's whole
leaves round the cab (build_plates), the gatehouse shut (build_heavy). Built by build.py; plan.py has the measures.
"""
import math
import random

from mathutils import Vector

from common.blendkit import box, hull
from common.formkit import V, bolts, cut, revolve, slit, sweep
from kits.gatekit import ball, beam, corner_bolts, cutter, Face, frame_rim, panel, rect, rod, worn
from vehicles.brick.ironwork import chain_along, mark, ring, studs, timber, wedge
from vehicles.brick.plan import (BEAM_Z, FLOOR, HATCH, HEAD, LID, LID_R, NOSE_Z, POST, POST_BACK, POST_FRONT, POST_X, ROOF_TOP, SIDES, SLIT, SLOT, SPLIT, along,
                                 back_face, collector, side_face)

rng = random.Random(47)
# The front leaf's face, the door leaves', the roof leaf's top.
FRONT, DOOR_X, LEAF_TOP = POST_FRONT + 1.75, 12.05, ROOF_TOP + 1.15


def hook(m, add, name, x, y, z, reach, long=1.5, wide=1.1):
    """A flat iron from a leaf's face at (x, y, z) up its head and back over what it hangs on, down behind that."""
    path = [(x, y - long, z), (x, y + 0.35, z), (x, y + 0.35, z - reach), (x, y - 0.55, z - reach)]
    add(worn(sweep(name, path, [(-0.16, -wide / 2), (0.16, -wide / 2), (0.16, wide / 2), (-0.16, wide / 2)], m["iron"], up=(1, 0, 0), edge=0.06), m))
    add(bolts(f"{name}_bolt", [((x, y - long * 0.55, z + 0.16), (0, 0, 1))], m["steel"], 0.3, 0.22))


# --- the gate's leaves ----------------------------------------------------------------------------------------------------------------------

def front_leaf(m, add, shut):
    """The front leaf, cut out round the lid, with the driver's slit under a shutter that is propped up (or hangs shut, with a narrow slot of its own);
    a second piece closes what is left under the yellow one."""
    w = POST_X - POST / 2 - 0.05
    front = Face((0, 0, FRONT), (1, 0, 0), (0, 1, 0))
    centre = LID.station(18.4)
    cy, r = (centre[1] + centre[2]) / 2, LID_R + 0.75

    def foot(x0, x1, n):
        return [(x0 + (x1 - x0) * i / n, cy + math.sqrt(r * r - (x0 + (x1 - x0) * i / n) ** 2)) for i in range(n + 1)]
    outline = [(-w, 19.2), (-w, 9.6)] + foot(-8.0, SPLIT - 0.25, 7) + [(SPLIT - 0.25, 19.2)]
    leaf = panel("front_leaf", front, outline, 0.88, m, "taupe", border=0, edge=0.16)
    mid, (lo, hi) = (-w + SPLIT - 0.25) / 2 + 0.05, (SLIT[0] + 0.15, SLIT[1] - 0.35)
    hole = [(x + mid, y + (lo + hi) / 2) for x, y in slit(9.3, hi - lo, 0.8, 3)]
    add(cut(leaf, cutter("slit_cut", front, hole, m)))
    if not shut:
        add(frame_rim("slit_lip", front, hole, 0.62, 0.42, m, "iron", 0.1, lift=-0.1))
    spots = ((-8.3, 18.75), (-8.3, 13.2), (1.5, 18.75), (-8.3, 10.4), (1.45, 15.15), (-3.4, 15.15), (-3.4, 18.8))
    add(bolts("front_bolts", [(front.at(x, y), (0, 0, 1)) for x, y in spots], m["steel"], 0.3, 0.22))
    second = [(SPLIT, 14.7), (SPLIT, foot(SPLIT, w, 1)[0][1])] + foot(SPLIT + 0.8, 8.0, 5) + [(w, 9.6), (w, 14.7)]
    add(panel("front_leaf2", Face(front.at(0, 0, -0.1), front.u, front.v), second, 0.75, m, "hull2", border=0, edge=0.14))
    hy, hz = 18.75, FRONT + 0.5
    for i, x in enumerate((-7.0, -3.1, 0.8)):
        add(worn(revolve(f"knuckle{i}", (x, hy, hz), (1, 0, 0), [(-0.75, 0.42), (0.75, 0.42)], m["steel"], 10), m, width=0.06))
    if shut:
        face = Face((0, 0, hz + 0.75), (1, 0, 0), (0, 1, 0))
        flap = panel("shutter", face, rect(-8.7, SPLIT - 0.4, 15.2, 18.75, cuts=(0.5, 0.5, 0, 0)), 0.75, m, "taupe", border=0, edge=0.14)
        peep = rect(-7.6, 0.8, 16.65, 17.2, cut=0.15)
        add(cut(flap, cutter("peep_cut", face, peep, m, 1.2)))
        for y in (16.4, 17.45):
            add(beam(f"peep_iron{y}", (-7.9, y, hz + 0.86), (1.1, y, hz + 0.86), 0.4, 0.42, m, "iron", edge=0.07))
        add(corner_bolts("shutter_bolts", face, rect(-8.7, SPLIT - 0.4, 15.2, 18.75), 0.5, m, "steel", 0.28, 0.2))
        return
    tilt = math.radians(11)
    out, up = Vector((0, -math.sin(tilt), math.cos(tilt))), Vector((0, math.cos(tilt), math.sin(tilt)))
    flap = Face(tuple(Vector((0, hy, hz)) + up * 0.45), (1, 0, 0), tuple(-out))
    add(panel("shutter", flap, rect(-8.6, SPLIT - 0.4, -4.0, -0.1, cuts=(1.2, 0.5, 0, 0)), 0.75, m, "taupe", "taupe2", border=0.6, sink=0.22, slope=0.2, edge=0.13))
    for i, x in enumerate((-8.2, SPLIT - 0.75)):
        a, b = Vector((x, SLIT[0] - 1.1, FRONT + 0.1)), Vector((x, hy, hz)) + out * 3.3
        add(rod(f"shutter_prop{i}", tuple(a), tuple(b), 0.2, m["dark"], 7))
        add(ball(f"shutter_foot{i}", tuple(a), 0.42, m["steel"], detail=1))


def door_leaves(m, add, more, barred):
    """A leaf on each door, hung on the hooks: a slot over the door's, a bar for a latch, on the left half of the gate's old sign; barred: a baulk in
    forged hooks across it and an iron over the slot that leaves only a slit."""
    for s in SIDES:
        x, face = DOOR_X, side_face(s, DOOR_X)
        a0, a1 = along(s, POST_BACK + POST / 2 + 0.15, POST_FRONT - POST / 2 - 0.15)
        cuts = (1.9, 0.9, 0.9, 0.9) if s > 0 else (0.9, 0.9, 0.9, 0.9)
        door = panel(f"door{s}", face, rect(a0, a1, 4.2, 17.9, cuts=cuts), 1.0, m, "taupe", "taupe2", border=1.0, sink=0.3, slope=0.3, edge=0.16)
        low, high, back, front = SLOT
        zc, yc = (back + front) / 2 * -s, (low + high) / 2
        slot = [(a + zc, b + yc) for a, b in slit(5.4, high - low + 0.05, 0.8, 3)]
        add(cut(door, cutter(f"slot_cut{s}", face, slot, m)))
        if barred:
            iron = panel(f"slot_iron{s}", Face(face.at(0, 0, 0.3), face.u, face.v), rect(zc - 3.5, zc + 3.5, low - 0.55, high + 0.45, cut=0.4), 0.6, m, "iron", border=0, edge=0.12)
            add(cut(iron, cutter(f"slot_slit{s}", face, rect(zc - 2.3, zc + 2.3, yc - 0.27, yc + 0.27), m)))
            add(bolts(f"slot_bolts{s}", [(face.at(zc + a, yc + b, 0.3), face.w) for a in (-3.0, 3.0) for b in (-0.75, 0.75)], m["steel"], 0.26, 0.2))
            y, bx = 13.3, x + 1.0
            add(timber(f"door_bar{s}", (s * bx, y, 3.0), (s * bx, y, 17.4), 1.35, 1.75, m, edge=0.17))
            for z in (5.7, 14.8):
                path = [(s * (x + 0.12), y + 1.75, z), (s * (x + 0.12), y - 1.05, z), (s * (bx + 0.85), y - 1.05, z), (s * (bx + 0.95), y + 0.55, z)]
                add(worn(sweep(f"bar_hook{s}{z}", path, [(-0.17, -0.55), (0.17, -0.55), (0.17, 0.55), (-0.17, 0.55)], m["iron"], up=(0, 0, 1), edge=0.06), m))
                add(bolts(f"bar_hook_bolt{s}{z}", [((s * (x + 0.29), y + 1.35, z), (s, 0, 0))], m["steel"], 0.28, 0.2))
        else:
            add(frame_rim(f"slot_lip{s}", face, slot, 0.6, 0.45, m, "iron", 0.09, lift=-0.3))
        for i, y in enumerate((6.2,) if barred else (6.2, 13.4)):
            pts = [(s * (x - 0.35 + d), y + h * k, z) for z, k in ((POST_FRONT - 1.27, 1.0), (POST_FRONT - 8.6, 0.62)) for h in (-0.75, 0.75) for d in (0.0, 0.72)]
            add(worn(hull(f"leaf_strap{s}{i}", pts, m["iron"], 0.09), m))
            add(bolts(f"leaf_bolts{s}{i}", [((s * (x + 0.37), y, POST_FRONT - z), (s, 0, 0)) for z in (2.6, 5.1, 7.6)], m["steel"], 0.28, 0.2))
        add(worn(box(f"leaf_latch{s}", (min(s * (x - 0.05), s * (x + 0.6)), 9.9, 5.0), (max(s * (x - 0.05), s * (x + 0.6)), 10.65, 8.6), m["steel"], 0.12), m))
        for z in (6.6, 14.0):     # The eyes it hangs by.
            add(ring(f"eye{s}{z}", (s * 11.7, 18.35, z), (0, 0, 1), 0.62, 0.2, m["steel"], 12, 5))
        if s > 0:
            inner = Face(face.at(0, 0, -0.3), face.u, face.v)
            for i in range(2):   # chevrons, the leaf cut through them
                z0 = 12.4 - 3.6 * i
                pts = [(-z0, 7.4), (-z0 + 1.7, 7.4), (-z0 + 3.6, 9.9), (-z0 + 1.7, 12.3), (-z0, 12.3), (-z0 + 1.9, 9.9)]
                more(mark(f"chevron{i}", inner, pts, m, rng))


def back_leaves(m, add, more):
    """The back: a wide leaf with a barred hatch and the rest of the sign turned on its side, a narrower one of another make, a strap over the joint."""
    w = POST_X - POST / 2 - 0.05
    back = back_face(POST_BACK - POST / 2 - 0.75)
    wide = panel("back_leaf", back, rect(-w, 2.4, 4.0, 19.2), 0.75, m, "taupe", "taupe2", border=0.95, sink=0.25, slope=0.3, edge=0.15)
    y0, step = FLOOR + 0.1, (HEAD[0] - FLOOR - 0.1) / 6
    hatch = [(a - 2.0, b + y0 + 4.5 * step) for a, b in slit(6.6, step, 0.4, 2)]
    add(cut(wide, cutter("hatch_cut", back, hatch, m)))
    add(frame_rim("hatch_lip", back, hatch, 0.6, 0.35, m, "iron", 0.09, lift=-0.28))
    add(panel("back_leaf2", Face(back.at(0, 0, -0.1), back.u, back.v), rect(2.65, w, 4.0, 19.2), 0.65, m, "hull2", border=0, edge=0.14))
    add(beam("back_strap", back.at(2.5, 4.0, 0.08), back.at(2.5, 19.2, 0.08), 1.3, 0.36, m, "iron", up=(0, 0, 1), edge=0.08))
    add(bolts("back_rivets", [(back.at(2.5, 4.8 + 1.75 * k, 0.26), (0, 0, -1)) for k in range(9)], m["steel"], 0.17, 0.12))
    more(mark("back_mark", Face(back.at(0, 0, -0.25), back.u, back.v), [(-7.6, 5.2), (-5.6, 5.2), (-2.4, 8.4), (0.9, 5.2), (1.1, 5.2), (1.1, 7.4), (-2.4, 11.0), (-7.9, 5.8)], m, rng))


def roof_leaf(m, add):
    """The roof's leaf, cut out at the posts and round the hatch."""
    top = Face((0, LEAF_TOP, 0), (1, 0, 0), (0, 0, -1))
    a, b, z0, z1, n0, n1 = 8.55, 12.0, 1.9, 19.6, POST_BACK + 1.7, POST_FRONT - 1.7
    outline = [(-a, -z1), (a, -z1), (a, -n1), (b, -n1), (b, -n0), (a, -n0), (a, -z0), (-a, -z0), (-a, -n0), (-b, -n0), (-b, -n1), (-a, -n1)]
    sheet = panel("roof_leaf", top, outline, 0.7, m, "taupe", "taupe2", border=0.9, sink=0.2, slope=0.25, edge=0.16)
    x0, x1, hz0, hz1 = HATCH
    add(cut(sheet, cutter("hatch_hole", top, rect(x0 - 0.6, x1 + 0.6, -hz1 - 0.6, -hz0 + 0.6), m, 1.5)))
    add(corner_bolts("roof_leaf_bolts", top, outline, 0.45, m, "steel", 0.3, 0.2, apart=3))


def front_irons(m, add):
    """The cheeks that close the front from wheel to wheel, and on the front posts the wedges the gate had against rams."""
    for s in SIDES:
        c0, c1 = sorted((s * 9.4, s * 12.4))
        cheek = Face((0, 0, BEAM_Z - 1.15), (1, 0, 0), (0, 1, 0))
        outline = rect(c0, c1, 1.45, 6.3, cuts=(0.3, 0.3, 1.6, 0.3) if s > 0 else (0.3, 0.3, 0.3, 1.6))
        add(panel(f"cheek{s}", cheek, outline, 0.8, m, "iron", border=0, edge=0.15))
        add(corner_bolts(f"cheek_bolts{s}", cheek, outline, 0.55, m, "steel", 0.3, 0.2))
        for y in (2.8, 5.0):
            add(beam(f"cheek_iron{s}{y}", (s * 8.9, y, NOSE_Z - 1.5), (s * 11.9, y, NOSE_Z - 1.5), 0.35, 0.8, m, "iron", edge=0.06))
    for i, (s, y, k) in enumerate(((-1, 14.6, 1.0), (1, 14.6, 1.0), (1, 10.6, 1.0), (-1, 10.6, 0.42))):
        add(wedge(f"wedge{i}", (s * POST_X, y, POST_FRONT + POST / 2), (0, 0.0, 1), 2.1 * k, 1.35, 1.7, m, "steel", drop=0.3, blunt=0.12 if k > 0.9 else 0.4))


def build_plates(m):
    parts = []
    add, more = collector(parts, rng)
    front_leaf(m, add, False)
    door_leaves(m, add, more, False)
    back_leaves(m, add, more)
    roof_leaf(m, add)
    front_irons(m, add)
    return parts


# --- the gatehouse shut ---------------------------------------------------------------------------------------------------------------------

def merlons(x0, x1, y0, y1, notch, deep):
    """A leaf's outline with its head cut into three merlons."""
    w = (x1 - x0 - 2 * notch) / 3
    out = [(x0, y0), (x1, y0), (x1, y1)]
    for k in (2, 1):
        right = x0 + k * (w + notch)
        out += [(right, y1), (right, y1 - deep), (right - notch, y1 - deep), (right - notch, y1)]
    return out + [(x0, y1)]


def build_heavy(m):
    """The plates' leaves, and shut what they leave open: the slits, the portcullis behind a sloped leaf with loopholes for the radiator's air, the
    engine's flanks behind shutters, the tanks' sides; battlements between the posts for who stands on the roof."""
    parts = []
    add, more = collector(parts, rng)
    front_leaf(m, add, True)
    door_leaves(m, add, more, True)
    back_leaves(m, add, more)
    roof_leaf(m, add)
    front_irons(m, add)

    # Before the portcullis: it stands in the hooks of the front beam's bar and hangs on the lintel.
    foot, head = V((0, 1.75, 42.15)), V((0, 12.5, 40.35))
    face = Face(tuple(foot), (1, 0, 0), tuple(head - foot))
    high = (head - foot).length
    outline = rect(-8.5, 8.5, 0, high, cuts=(1.0, 1.9, 1.1, 1.1))
    leaf = panel("nose_leaf", face, outline, 0.9, m, "taupe", "taupe2", border=1.0, sink=0.26, slope=0.3, edge=0.17)
    holes = [cutter(f"loop_cut{i}", face, rect(x - 0.42, x + 0.42, 3.1, 7.9, cut=0.3), m) for i, x in enumerate((-5.4, -2.7, 0.0, 2.7, 5.4))]
    add(cut(leaf, *holes))
    for i, v in enumerate((2.0, 9.0)):
        add(beam(f"nose_band{i}", face.at(-8.65, v, 0.12), face.at(8.65, v, 0.12), 1.25, 0.42, m, "iron", up=tuple(face.w), edge=0.09))
        add(bolts(f"nose_band_bolts{i}", [(face.at(x, v, 0.33), face.w) for x in (-7.6, -4.05, 0, 4.05, 7.6)], m["steel"], 0.33, 0.24))
    for x in (-5.4, 5.4):
        path = [face.at(x, high - 1.0, 0.16), face.at(x, high + 0.3, 0.16), (x, 12.25, 38.45), (x, 11.0, 38.3)]
        add(worn(sweep(f"nose_hook{x}", path, [(-0.17, -0.65), (0.17, -0.65), (0.17, 0.65), (-0.17, 0.65)], m["iron"], up=(1, 0, 0), edge=0.06), m))

    # Over the flanks: two shutters a side from the lid's rail to the wheel plates, loopholes in them.
    for s in SIDES:
        x = 8.5
        side = side_face(s, x)
        for i, (z0, z1) in enumerate(((19.2, 27.45), (27.65, 35.9))):
            h0, h1 = (9.75 - 0.65 * (z - 19.2) / 16.7 for z in (z0, z1))
            outline = [(z0, 5.85), (z1, 5.85), (z1, h1), (z0, h0)] if s < 0 else [(-z1, 5.85), (-z0, 5.85), (-z0, h0), (-z1, h1)]
            leaf = panel(f"flank{s}{i}", side, outline, 0.55, m, "hull2", border=0, edge=0.13)
            mid = (z0 + z1) / 2
            slots = [cutter(f"flank_cut{s}{i}{k}", side, rect(*along(s, mid + d - 0.35, mid + d + 0.35), 6.75, 8.6, cut=0.2), m) for k, d in enumerate((-2.0, 0.0, 2.0))]
            add(cut(leaf, *slots))
            for k, z in enumerate((z0 + 1.1, z1 - 1.1)):
                y = 9.75 - 0.65 * (z - 19.2) / 16.7
                path = [(s * (x + 0.14), 6.5, z), (s * (x + 0.14), y + 0.16, z), (s * 7.2, y + 0.16, z)]
                add(worn(sweep(f"flank_strap{s}{i}{k}", path, [(-0.14, -0.5), (0.14, -0.5), (0.14, 0.5), (-0.14, 0.5)], m["iron"], up=(0, 0, 1), edge=0.05), m))
                add(bolts(f"flank_bolts{s}{i}{k}", [((s * (x + 0.28), yy, z), (s, 0, 0)) for yy in (7.0, 8.7)], m["steel"], 0.25, 0.18))

    # The battlements on the roof's leaf, an angle iron along the foot of each.
    y0, y1 = LEAF_TOP - 0.15, LEAF_TOP + 2.35
    ends = ((Face((0, 0, POST_FRONT + 1.75), (1, 0, 0), (0, 1, 0)), -8.4, 8.4), (back_face(POST_BACK - 1.1), -8.4, 8.4),
            (side_face(1, 11.65), *along(1, 5.1, 15.45)), (side_face(-1, 11.65), *along(-1, 5.1, 15.45)))
    for i, (face, a, b) in enumerate(ends):
        long = b - a > 12
        add(panel(f"merlon{i}", face, merlons(a, b, y0, y1, 1.9 if long else 1.5, 1.2), 0.75, m, "taupe" if i else "hull2", border=0, edge=0.16))
        add(beam(f"merlon_foot{i}", face.at(a + 0.1, y0 + 0.5, 0.1), face.at(b - 0.1, y0 + 0.5, 0.1), 0.6, 0.3, m, "iron", up=tuple(face.w), edge=0.06))
        k = 3 if long else 2
        add(bolts(f"merlon_bolts{i}", [(face.at(a + (b - a) * (j + 0.5) / k, y0 + 0.5, 0.25), face.w) for j in range(k)], m["steel"], 0.24, 0.18))

    # The tanks' sides, on a rail from the frame's arm to the cab's bearer.
    for s in SIDES:
        x = 12.35
        add(beam(f"tank_rail{s}", (s * 11.45, 2.2, -11.2), (s * 11.45, 2.2, 2.6), 0.8, 0.9, m, "iron"))
        side = side_face(s, x)
        z0, z1 = (-8.75, 1.3) if s > 0 else (-9.9, 1.3)
        outline = rect(*along(s, z0, z1), -3.4, 2.3, cuts=(0.9, 0.9, 0.3, 0.3))
        add(panel(f"tank_leaf{s}", side, outline, 0.6, m, "hull2" if s < 0 else "taupe", border=0, edge=0.14))
        for k, z in enumerate((z0 + 1.6, z1 - 1.6)):
            path = [(s * (x + 0.14), -2.2, z), (s * (x + 0.14), 2.8, z), (s * 11.1, 2.8, z)]
            add(worn(sweep(f"tank_strap{s}{k}", path, [(-0.14, -0.6), (0.14, -0.6), (0.14, 0.6), (-0.14, 0.6)], m["iron"], up=(0, 0, 1), edge=0.05), m))
            add(bolts(f"tank_bolts{s}{k}", [((s * (x + 0.28), y, z), (s, 0, 0)) for y in (-1.6, 0.0, 1.6)], m["steel"], 0.26, 0.18))
    return parts


# --- scrap ----------------------------------------------------------------------------------------------------------------------------------

def turned(points, about, degrees):
    """An outline turned about a point."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(about[0] + (x - about[0]) * c - (y - about[1]) * s, about[1] + (x - about[0]) * s + (y - about[1]) * c) for x, y in points]


def build_scrap(m):
    """Pieces of the gate that broke, tied on where a shot does the most harm: half a leaf before the driver's half of the radiator, one on the driver's
    door and one on the roof over them, a length of grating on the other door, a sheet beside the left tank."""
    parts = []
    add, more = collector(parts, rng)
    face = Face((0, 0, 40.05), (1, 0, 0), (0, 1, 0))
    outline = [(-8.0, 3.3), (-5.6, 2.7), (-4.9, 3.4), (-2.3, 3.8), (-1.6, 5.2), (0.2, 5.9), (0.5, 11.2), (-0.6, 12.0), (-8.1, 12.2)]
    outline = turned(outline, (-4, 12), -3)
    add(panel("nose_piece", face, outline, 0.6, m, "taupe", border=0, edge=0.15))
    for x in (-6.7, -1.3):
        hook(m, add, f"nose_hook{x}", x, 11.75, 40.21, 1.95)
    add(beam("nose_iron", face.at(-7.7, 7.1, 0.12), face.at(0.2, 6.75, 0.12), 1.2, 0.4, m, "iron", up=(0, 0, 1), edge=0.08))
    add(bolts("nose_iron_bolts", [(face.at(x, y, 0.32), (0, 0, 1)) for x, y in ((-6.8, 7.06), (-3.7, 6.92), (-0.7, 6.8))], m["steel"], 0.3, 0.22))
    more(mark("nose_mark", face, turned([(-5.9, 8.3), (-4.6, 8.3), (-2.2, 10.2), (-1.2, 9.5), (-1.2, 11.0), (-2.4, 11.9), (-5.9, 9.4)], (-4, 12), -3), m, rng, under="taupe"))

    # The driver's door: hung askew from the hooks by two chains, the slot free over it.
    face = side_face(-1, 12.25)
    outline = turned([(4.6, 5.0), (12.6, 4.4), (14.9, 6.2), (14.9, 14.9), (5.5, 14.9), (4.6, 13.6)], (10, 10), -5)
    add(panel("door_piece", face, outline, 0.6, m, "hull2", border=0, edge=0.15))
    add(corner_bolts("door_piece_bolts", face, outline, 0.6, m, "steel", 0.28, 0.2))
    add(beam("door_piece_iron", face.at(5.3, 9.9, 0.12), face.at(14.4, 9.1, 0.12), 1.2, 0.4, m, "iron", up=(-1, 0, 0), edge=0.08))
    add(studs("door_iron_bolts", [(face.at(a, 9.9 - 0.088 * (a - 5.3), 0.32), face.w) for a in (6.3, 9.85, 13.4)], m["steel"], 0.3, 0.22))
    for z, y in ((6.6, 14.6), (14.0, 13.8)):
        add(chain_along(f"door_chain{z}", [(-11.75, 18.45, z), (-11.95, y, z), (-11.95, y - 0.9, z)], m, pitch=1.0, wire=0.15, width=0.4))

    # The other door: a length of old grating on its hooks.
    x = 11.95
    for i, z in enumerate((5.9, 8.2, 10.5, 12.8, 15.1)):
        y0 = (9.6, 8.7, 8.9, 10.6, 9.2)[i]
        add(beam(f"grate{i}", (x, y0, z), (x, 18.3 - 0.35 * (i % 2), z), 0.55, 0.42, m, "steel", up=(1, 0, 0), edge=0.07))
    for i, y in enumerate((10.4, 14.2, 17.95)):
        add(beam(f"grate_across{i}", (x + 0.36, y, 5.2), (x + 0.36, y + 0.12, 15.8), 0.7, 0.34, m, "dark", up=(1, 0, 0), edge=0.06))

    # The roof over the driver, broken off beside the hatch, two ropes over it.
    y = ROOF_TOP + 1.2
    face = Face((0, y, 0), (1, 0, 0), (0, 0, -1))
    outline = [(-11.9, -15.2), (-5.4, -15.9), (-3.9, -15.1), (-3.1, -12.3), (-1.4, -11.4), (-1.0, -7.9), (-2.3, -6.8), (-2.7, -5.1), (-11.7, -4.9)]
    add(panel("roof_piece", face, outline, 0.62, m, "taupe", border=0, edge=0.16))
    for i, z in enumerate((7.6, 12.6)):
        path = [(-10.9, 18.7, z), (-12.15, 19.4, z), (-12.15, y - 0.3, z + 0.1), (-11.7, y + 0.2, z + 0.1), (-2.2 + 0.4 * i, y + 0.2, z + 0.6), (-0.9, ROOF_TOP + 0.2, z + 0.7)]
        ring_ = [(0.2 * math.cos(math.tau * k / 6), 0.2 * math.sin(math.tau * k / 6)) for k in range(6)]
        add(sweep(f"roof_rope{i}", path, ring_, m["rope"], up=(0, 0, 1)))

    # Beside the left tank: a bent sheet on two irons.
    path = [(12.1, 1.75, -4.9), (12.25, 0.2, -4.9), (12.0, -2.4, -4.9), (11.5, -3.3, -4.9)]
    add(worn(sweep("tank_sheet", path, [(-0.18, -3.9), (0.18, -3.9), (0.18, 3.6), (-0.18, 3.6)], m["burnt"], up=(0, 0, 1), edge=0.07), m, "bare"))
    for z in (-7.4, -2.4):
        add(beam(f"tank_iron{z}", (10.6, 1.7, z), (12.35, 1.7, z), 0.8, 0.3, m, "iron", edge=0.05))
        add(bolts(f"tank_bolt{z}", [((12.42, 0.6, z), (1, 0, 0)), ((12.3, -1.8, z), (1, 0, 0))], m["steel"], 0.26, 0.2))
    return parts
