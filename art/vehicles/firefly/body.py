"""The Firefly's barrel, bow and hood, the crew's seats, the batteries, the feet and the tail."""
import math
import random

from common import formkit as fk
from common.blendkit import B, box, hull
from common.formkit import bar, clip, cut, pipe, prism, revolve, sweep
from vehicles.firefly.form import (BOX, BOX_HALF, FEET, FLOOR, FOOT_X, FRONT_PAIR, GROUND_Y, HOOD, HOOPS, HULL, PILOT, REAR_PAIR, SHOULDER_Y, SILL_Y, V, angle, block,
                                   cable, gland, half_width, laid, lerp, painted, rng, roof, shoulder, sign, sill, skin, slab)
from vehicles.firefly.look import along, girder, hoop, hoop_rivets, panel, rivets, round_body, shade

# How a plate's cells lie across: narrow ones beside the hoops, for the dirt that gathers there.
EDGED = (0.0, 0.14, 0.5, 0.86, 1.0)


def side_plate(name, m, z0, z1, side):
    def at(u, v):
        z = z0 + (z1 - z0) * u
        a0, a1 = angle(HULL, z, shoulder(z), side), angle(HULL, z, sill(z), side)
        return HULL.at(z, a0 + (a1 - a0) * v)
    return panel(name, at, EDGED, 7, m["paint"], rng, 0.8, (0, 0, (z0 + z1) / 2), m["steel"])


def roof_plate(name, m, z0, z1):
    def at(u, v):
        z = z0 + (z1 - z0) * u
        a0, a1 = angle(HULL, z, shoulder(z) - 0.7, -1), angle(HULL, z, shoulder(z) - 0.7, 1)
        return HULL.at(z, a0 + (a1 - a0) * v, 0.3)
    return panel(name, at, EDGED, 8, m["paint"], rng, 0.9, (0, 0, (z0 + z1) / 2), m["steel"])


def lap_rivets(name, m, z0, z1, side):
    """The row that holds a roof plate's edge down on the side plate under it."""
    out = []
    for k in range(4):
        z = z0 + (z1 - z0) * (0.17 + 0.22 * k)
        a = angle(HULL, z, shoulder(z), side)
        out.append((HULL.at(z, a, 0.3), tuple(HULL.normal(z, a))))
    return rivets(name, out, m["iron"], 0.3, 0.26)


def belly_plate(name, m, z0, z1):
    def at(u, v):
        z = z0 + (z1 - z0) * u
        a0, a1 = angle(HULL, z, sill(z), -1), 360 + angle(HULL, z, sill(z), 1)
        return HULL.at(z, a0 + (a1 - a0) * v)
    return panel(name, at, 2, 8, m["paint"], rng, 0.8, (0, 0, (z0 + z1) / 2), m["steel"], tone=(0.86, 0.95))


# The doorways: the bays between the hoops that have one on either side.
DOORS = (1, 4)


def doorway(m, add, i, side):
    """The opening of a whole bay with its corners filled: an iron frame round it, a rounded outline."""
    z1, z0 = HOOPS[i] - 1.5, HOOPS[i + 1] + 1.5
    low, high = sill(z0) + 0.5, SHOULDER_Y + 0.2
    r = 2.6
    outline = []
    for cz, cy, a0 in ((z1 - r, high - r, 0), (z0 + r, high - r, 90), (z0 + r, low + r, 180), (z1 - r, low + r, 270)):
        outline += [(cz + r * math.cos(math.radians(a0 + 30 * k)), cy + r * math.sin(math.radians(a0 + 30 * k))) for k in range(4)]
    plate = side_plate(f"door{i}{side}", m, HOOPS[i + 1] + 1.0, HOOPS[i] - 1.0, side)
    # The cutter along x: prism's across is -z for +x and +z for -x, so the outline is mirrored to match.
    zm, ym = (z0 + z1) / 2, (low + high) / 2
    cutter = prism(f"cut{i}{side}", (side * 10, ym, zm), (1, 0, 0), [(z - zm, y - ym) for z, y in outline], 6)
    add(cut(plate, cutter, inside=m["steel"]))
    add(rim(f"doorframe{i}{side}", outline, side, m["iron"], ((-0.35, -1.0), (-0.35, 0.75), (0.9, 0.75), (0.9, -0.1))))


def rim(name, outline, side, mat, section, lift=0.0):
    """The frame of an opening in the barrel's side: outline [(z, y)], section [(outward from the opening, over the skin)]."""
    way = []
    for z, y in outline:
        a = angle(HULL, z, y, side)
        way.append((HULL.at(z, a, lift), HULL.normal(z, a)))
    rows = [[] for _ in section]
    n = len(way)
    for k, (p, nn) in enumerate(way):
        d = (V(way[(k + 1) % n][0]) - V(way[k - 1][0])).normalized()
        out = nn.cross(d).normalized() * side
        for row, (u, v) in zip(rows, section):
            row.append(tuple(V(p) + out * u + nn * v))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, True, 0)


def barrel(m, add):
    for i, z in enumerate(HOOPS):
        way = round_body(HULL, z)
        # Between two plates one looks up at its underside from within.
        add(hoop(f"hoop{i}", way, m["iron"], under=True))
        add(rivets(f"hoop_rivets{i}", hoop_rivets(way, keep=lambda p: p.y > -9.5 and not (abs(p.x) < 6 and p.y > 9 and -19 < p.z < 10)), m["iron"]))
    for i in range(6):
        z0, z1 = HOOPS[i + 1] + 1.0, HOOPS[i] - 1.0
        # A hair longer than the side plates they lap over, so that their ends don't lie in one plane.
        add(roof_plate(f"roof{i}", m, z0 - 0.06, z1 + 0.06))
        add(belly_plate(f"belly{i}", m, z0 - 0.06, z1 + 0.06))
        for side in (-1, 1):
            if i in DOORS:
                doorway(m, add, i, side)
                curtain(m, add, i, side)
            else:
                add(side_plate(f"side{i}{side}", m, z0, z1, side))
                add(lap_rivets(f"lap{i}{side}", m, z0, z1, side))
    # The rails along the seams under the doorways, from the bow's hoop to the tail's.
    for side in (-1, 1):
        zs = [38 - 6 * k for k in range(13)]
        pts = [HULL.at(z, angle(HULL, z, sill(z), side)) for z in zs]
        ns = [HULL.normal(z, angle(HULL, z, sill(z), side)) for z in zs]
        way = along(pts, ns, (0, 1, 0))
        add(hoop(f"rail{side}", way, m["iron"], closed=False, scale=0.8))
    # The floor, planks laid across.
    z, i = -29.0, 0
    while z < 41:
        w = rng.uniform(2.2, 2.8)
        x = max(2.0, half_width(HULL, z + w / 2, FLOOR) - 0.7)
        add(shade(box(f"plank{i}", (-x, FLOOR - 0.8, z), (x, FLOOR - rng.uniform(0, 0.1), z + w - 0.14), m["timber"], 0), rng.uniform(0.8, 1.05)))
        z, i = z + w, i + 1


def curtain(m, add, i, side):
    """A sheet of canvas rolled up over a doorway, tied with two hides: let down it keeps the sand out."""
    zs = (HOOPS[i] - 1.7, HOOPS[i + 1] + 1.7)
    zm = sum(zs) / 2
    a = angle(HULL, zm, 9.35, side)
    c0, c1 = (V(HULL.at(z, a, 0.75)) for z in zs)
    d = c1 - c0
    add(shade(revolve(f"curtain{i}{side}", tuple(c0), tuple(d), [(0, 0.5), (0.1, 0.95), (0.9, 1.12), (d.length / 2, 1.0), (d.length - 0.9, 1.12), (d.length - 0.1, 0.95), (d.length, 0.5)], m["canvas"], 9), rng.uniform(0.9, 1.05)))
    for k, t in enumerate((0.24, 0.76)):
        add(revolve(f"curtain_tie{i}{side}{k}", tuple(c0 + d * t), tuple(d), [(-0.4, 1.0), (-0.4, 1.24), (0.4, 1.24), (0.4, 1.0)], m["hide"], 9, caps=False))


# --- the bow ------------------------------------------------------------------------------------------------------------------------------

# The bow's own hoop, smaller than the barrel's: between the two the pilot looks out, over the dome before it. The ribs there, the arc they
# leave open and the collar at the dome's tip.
BOW_HOOP = 45.0
BOW_RIBS = (18, 66, 114, 162, 234, 306)
SNOUT, SNOUT_WAY, SNOUT_R = (0.0, -3.7, 50.0), (0.0, -0.08, 1.0), 4.7


def bow(m, add):
    """Before the first hoop the barrel steps down to a smaller one: painted plates below, above them the open gallery the pilot looks through,
    six ribs over both; then a dome in one piece with the lamp in the collar at its tip."""
    for k, (a0, a1) in enumerate(((162, 234), (234, 306), (306, 378))):
        add(panel(f"bow{k}", lambda u, v, a0=a0, a1=a1: HULL.at(38.8 + 5.4 * u, a0 + (a1 - a0) * v), 3, 6, m["paint"], rng, 0.9, (0, -2, 38), m["steel"]))
    for a in BOW_RIBS:
        # Flattened ends, riveted down on the two hoops' flanges.
        zs = (38.7, 39.9, 41.5, 43.1, 44.3)
        side = V(HULL.at(41.5, a + 2)) - V(HULL.at(41.5, a - 2))
        way = along([HULL.at(z, a) for z in zs], [HULL.normal(z, a) for z in zs], side)
        way = [(lambda u, v, at=at, k=k: at(u, v * k if v > 0.5 else v)) for at, k in zip(way, (0.75, 1, 1, 1, 0.75))]
        add(hoop(f"bow_rib{a}", way, m["iron"], closed=False, scale=0.72, under=True))
    way = round_body(HULL, BOW_HOOP, steps=32)
    add(hoop("bow_hoop", way, m["iron"], under=True))
    add(rivets("bow_hoop_rivets", hoop_rivets(way), m["iron"]))
    add(panel("bow_dome", lambda u, v: HULL.at(45.6 + 4.8 * v, 270 - 360 * u), 32, 4, m["paint"], rng, 0, (0, -3.5, 40), tone=(1.0, 1.0)))
    way, r = V(SNOUT_WAY).normalized(), SNOUT_R
    add(revolve("collar", SNOUT, tuple(way), [(-0.9, r - 0.2), (-0.4, r + 0.5), (0.7, r + 0.6), (1.4, r + 0.2), (1.7, r - 0.5), (1.5, r - 1.1), (-0.2, r - 1.3)],
                m["iron"], 24, caps=False))
    add(revolve("collar_floor", SNOUT, tuple(way), [(-0.3, r - 1.0), (0.0, r - 1.6), (0.1, 1.0)], m["steel"], 18))
    c = V(SNOUT) + way * 0.1
    add(revolve("lamp", tuple(c - way * 0.55), tuple(way), [(0, 1.3), (0.6, 1.9), (1.65, 2.2), (2.05, 2.2), (2.15, 1.8)], m["iron"], 14))
    add(revolve("lamp_face", tuple(c + way * 1.3), tuple(way), [(0, 1.9), (0.3, 1.4), (0.4, 0.4)], m["lens"], 12))


# --- the batteries' hood -------------------------------------------------------------------------------------------------------------------

def over_hood(z, n):
    """The hood's section at z in n steps, [(point, normal)]: from the barrel's roof straight up, over in an arc and straight down on the +x side."""
    w = HOOD.station(z)[0]
    foot = roof(z, w) - 0.5
    arc = [180 - 180 * i / (n - 2) for i in range(n - 1)]
    return [((-w, foot, z), (-1, 0, 0)), *((HOOD.at(z, a), tuple(HOOD.normal(z, a))) for a in arc), ((w, foot, z), (1, 0, 0))]


def hood(m, add):
    """The batteries' hood: three painted plates on the barrel's roof under the same hoops, slats in both its ends, for the air that cools what is in it,
    and between the hoops the hatch one reaches it by."""
    for i, (z0, z1) in enumerate(((3.0, 9.6), (-9.0, 1.0), (-17.6, -11.0))):
        def at(u, v, z0=z0, z1=z1):
            return over_hood(z0 + (z1 - z0) * u, 12)[round(12 * v)][0]
        add(panel(f"hood{i}", at, EDGED if i == 1 else 4, 12, m["paint"], rng, 0.8, (0, 12, (z0 + z1) / 2), m["steel"], tone=(0.98, 1.04)))
    for i, z in enumerate((HOOPS[3], HOOPS[4])):
        way = along(*zip(*over_hood(z, 22)), (0, 0, 1))
        # A hair narrower than the barrel's hoops they stand on, whose sides would lie in theirs.
        add(hoop(f"hood_hoop{i}", way, m["iron"], closed=False, scale=0.95))
        add(rivets(f"hood_rivets{i}", hoop_rivets(way, closed=False, scale=0.95, keep=lambda p: p.y > 12), m["iron"]))
    hatch(m, add)
    # The ends: a rim round each, a wall behind it and the slats before that.
    for name, z, way in (("mouth", 9.6, 1), ("tail", -17.6, -1)):
        loop = [p for p, _ in over_hood(z, 18)][::-1]
        for k in (0, -1):
            loop[k] = (loop[k][0], loop[k][1] - 0.9, z)
        add(sweep(f"hood_{name}", loop, [(-0.9, -0.8), (0.9, -0.8), (0.9, 0.5), (0.5, 0.8), (-0.5, 0.8), (-0.9, 0.5)], m["iron"], up=(0, 0, way), edge=0))
        rows = [p for p, _ in over_hood(z - 0.5 * way, 18)]
        add(slab(f"hood_{name}_back", [tuple(V(p) * 1.0 + V((0, 0, e))) for p in rows for e in (-0.5 * way, 0)], m["steel"], 0))
        for k in range(4):
            # Behind they are over the ties of the rolled curtains.
            y = (11.2 if way > 0 else 11.4) + 1.65 * k
            w = half_width(HOOD, z - 0.2 * way, max(13.2, y + 1.0)) - 0.4
            add(hull(f"{name}_slat{k}", [(e * w, y + yy, z + zz * way) for e in (-1, 1) for yy, zz in ((-0.2, 0.9), (0.15, 1.1), (1.0, -0.4), (0.6, -0.5))], m["iron"], 0))


# The hatch's ends along the hood's middle plate, and its edge's angle.
HATCH, HATCH_A = (-7.5, -0.5), 54


def hatch(m, add):
    """A lid in the hood's top over the heavy battery, which goes in and out across it, on an iron frame: two hinges ahead, so that the wind holds it
    down, two clasps behind."""
    own = random.Random(3)
    z0, z1 = HATCH

    def over(lift, more, corner):
        def at(u, v):
            a = HATCH_A - more * 8
            c = corner * max(0.0, 1 - min(v, 1 - v) * 10)
            return HOOD.at(z0 - more + c + (z1 - z0 + 2 * more - 2 * c) * u, a + (180 - 2 * a) * v, lift)
        return at
    rows = (0, 0.1, 0.24, 0.41, 0.59, 0.76, 0.9, 1)
    add(panel("hatch_frame", over(0.22, 0.45, 0.5), 1, rows, m["iron"], own, 0.3, (0, 12, -4)))
    add(panel("hatch", over(0.6, 0.0, 0.6), 2, rows, m["paint"], own, 0.5, (0, 12, -4), m["steel"], tone=(0.98, 1.02)))
    for k, a in enumerate((68, 112)):
        at = skin(HOOD, z1 + 0.1, a)
        add(slab(f"hatch_leaf{k}", [at(s, u, v) for u in (-0.75, 0.75) for s, v in ((-1.9, 0.5), (-1.9, 0.8), (-0.2, 0.9), (-0.2, 0.5))], m["iron"], 0))
        add(revolve(f"hatch_hinge{k}", at(0.15, -1.0, 0.62), tuple(V(at(0, 1, 0)) - V(at(0, 0, 0))), [(0, 0.42), (2.0, 0.42)], m["steel"], 8))
        at = skin(HOOD, z0 - 0.1, a)
        add(slab(f"hatch_clasp{k}", [at(s, u, v) for u in (-0.5, 0.5) for s, v in ((1.3, 0.5), (1.3, 0.95), (-0.8, 0.75), (-0.8, 0.1))], m["steel"], 0.08))
        add(slab(f"hatch_keeper{k}", [at(s, u, v) for u in (-0.8, 0.8) for s, v in ((0.9, 0.5), (0.9, 1.1), (0.4, 1.1), (0.4, 0.5))], m["iron"], 0))
    at = skin(HOOD, z0 + 1.6, 90)
    sign("hatch_sign", m, add, lambda a, b, v: at(b, -a, 0.6 + v), 0.8)


# --- crew ---------------------------------------------------------------------------------------------------------------------------------

def crew(m, add):
    """Where people sit: the pilot's seat and its two levers, one a ring; two benches of a thick plank under hide, a sling of hide behind."""
    x, y, z = PILOT
    add(block("pilot_box", (-2.2, FLOOR, z + 0.0), (2.2, y + 3.4, z + 3.6), m["iron"], 0.2))
    add(block("pilot_pad", (-2.6, y + 3.3, z - 0.6), (2.6, y + 4.5, z + 4.2), m["hide"], 0.35))
    add(slab("pilot_back", [(e * 2.6, y + yy, z + zz) for e in (-1, 1) for yy, zz in ((3.6, -0.55), (11.5, -1.05), (3.6, -1.3), (11.5, -1.9))], m["hide"], 0.25))
    for side in (-1, 1):
        way = [(side * 0.35, FLOOR, z + 7.2), (side * 0.4, y + 6.8, z + 6.2), (side * 1.5, y + 9.2, z + 5.2), (side * 1.65, y + 11.4, z + 4.9)]
        add(pipe(f"lever{side}", way, 0.27, m["steel"], sides=6, steps=2))
        add(pipe(f"lever_grip{side}", [lerp(way[2], way[3], 0.15), lerp(way[2], way[3], 1.05)], 0.42, m["hide"], sides=6))
    for name, z in (("front", FRONT_PAIR[1]), ("rear", REAR_PAIR[1])):
        w = min(8.2, half_width(HULL, z, y + 3.0) - 1.4)
        add(block(f"bench_{name}", (-w, y + 2.7, z - 0.4), (w, y + 3.9, z + 4.4), m["timber"], 0.15))
        add(block(f"bench_pad_{name}", (-w + 0.5, y + 3.8, z - 0.2), (w - 0.5, y + 4.5, z + 4.2), m["hide"], 0.25))
        for e in (-1, 1):
            add(box(f"bench_leg_{name}{e}", (e * (w - 1.6) - 0.5, FLOOR, z + 0.4), (e * (w - 1.6) + 0.5, y + 2.8, z + 3.2), m["timber"], 0))
        back = [(-w + 0.4, y + 5.4, z - 0.6), (w - 0.4, y + 5.4, z - 0.6), (w - 0.4, y + 11.6, z - 1.2), (-w + 0.4, y + 11.6, z - 1.2)]
        add(slab(f"bench_back_{name}", [(p[0], p[1], p[2] - e) for p in back for e in (0, 0.5)], m["hide"], 0.15))


# --- the batteries on the sills, the lead they are charged by --------------------------------------------------------------------------------

def round_box(side, r, top, bottom):
    """The way round the outside of a side's battery box, r over it: [(x, y, normal)] from x = top on its lid, down its face and under it to x = bottom."""
    (x, y, _), (w, h, _) = BOX, BOX_HALF
    c = 0.25
    way = [(top, y + h + r, 90)]
    for e, arc in ((1, (90, 60, 30, 0)), (-1, (0, -30, -60, -90))):
        way += [(x + w - c + (r + c) * math.cos(math.radians(a)), y + e * (h - c) + (r + c) * math.sin(math.radians(a)), a) for a in arc]
    return [(side * px, py, (side * math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for px, py, a in (*way, (bottom, y - h - r, -90))]


# Where the boxes' straps lie, and how far their buckles stand out from the box: armour goes over them.
STRAP_Z, BUCKLE = (BOX[2] - 2.9, BOX[2] + 2.9), 0.98


def boxes(m, add):
    """A battery's box along either sill under the ring: a lid on it, and two straps round both off the barrel's side and back to its belly, each with a
    buckle. The cable goes up into the barrel."""
    (x, y, z), (w, h, deep) = BOX, BOX_HALF
    for side in (-1, 1):
        def lump(name, x0, x1, y0, y1, z0, z1, mat, ch):
            return block(f"{name}{side}", (min(side * x0, side * x1), y0, z0), (max(side * x0, side * x1), y1, z1), mat, ch)
        add(shade(lump("box", x - w + 0.15, x + w - 0.15, y - h, y + h - 0.3, z - deep, z + deep, m["steel"], 0.2), rng.uniform(0.8, 0.95)))
        add(shade(lump("box_lid", x - w, x + w, y + h - 0.85, y + h, z - deep - 0.15, z + deep + 0.15, m["iron"], 0.2), 1.1))
        for k, zz in enumerate(STRAP_Z):
            upper = [(HULL.at(zz, a), HULL.normal(zz, a)) for a in (angle(HULL, zz, yy, side) for yy in (-3.9, -4.9))]
            lower = [(HULL.at(zz, a), HULL.normal(zz, a)) for a in (angle(HULL, zz, yy, side) for yy in (-9.4, -9.9))]
            mid = [((px, py, zz), n) for px, py, n in round_box(side, 0, x - w + 0.9, x - w + 0.5)]
            way = along(*zip(*upper, *mid, *lower), (0, 0, 1))
            add(hoop(f"box_strap{side}{k}", way, m["iron"], closed=False, scale=0.55, under=True))
            add(rivets(f"box_strap_bolts{side}{k}", [(way[j](0, 0.7), n) for j, (_, n) in ((0, upper[0]), (-1, lower[1]))], m["steel"], 0.4, 0.4, 6))
            add(lump(f"box_buckle{k}", x + w + 0.5, x + w + 0.94, y - 0.1, y + 1.1, zz - 0.7, zz + 0.7, m["steel"], 0.1))
            add(lump(f"box_lever{k}", x + w + 0.69, x + w + 0.88, y - 1.4, y, zz - 0.28, zz + 0.28, m["steel"], 0))
        sign(f"box_sign{side}", m, add, lambda a, b, v: (side * (x + w - 0.15 + v), y - 0.25 + b, z - side * a), 0.85)
        # The cable: out of the lid, into the barrel's side.
        a = angle(HULL, z, -4.5, side)
        wall = skin(HULL, z, a)
        add(gland(f"box_gland{side}", m, (side * (x - w + 0.95), y + h, z), (0, 1, 0), 0.45))
        add(gland(f"box_wall_gland{side}", m, wall(0, 0, 0), tuple(HULL.normal(z, a)), 0.45))
        add(cable(f"box_cable{side}", m, [(side * (x - w + 0.95), y + h + 0.3, z), (side * (x - w + 0.95), y + h + 1.5, z), wall(0, 0, 0.3)], 0.8))


def charging(m, add):
    """The socket for the charging lead low on the left side ahead of the doorway, a flap over it, and the lead beside it, coiled on a peg and tied down to
    the sill's rail with a hide."""
    at = skin(HULL, 33.6, angle(HULL, 33.6, -4.75, 1))
    n = tuple(V(at(0, 0, 1)) - V(at(0, 0, 0)))
    add(revolve("socket", at(0, 0, 0), n, [(-0.3, 1.15), (0.2, 1.15), (0.3, 0.95), (0.5, 0.95)], m["iron"], 14))
    add(revolve("socket_flap", at(0, 0, 0.5), n, [(0, 1.02), (0.14, 1.02), (0.24, 0.9)], m["steel"], 14))
    add(slab("socket_hinge", [at(s, u, v) for s in (-0.5, 0.5) for u, v in ((0.85, 0.1), (1.25, 0.1), (1.25, 0.75), (0.85, 0.75))], m["iron"], 0))
    add(slab("socket_tab", [at(s, u, v) for s in (-0.22, 0.22) for u, v in ((-0.9, 0.55), (-1.2, 0.55), (-1.2, 0.72), (-0.9, 0.72))], m["steel"], 0))
    sign("socket_sign", m, add, lambda a, b, v: at(-a, b, 0.72 + v), 0.55)

    r = 1.02
    at = skin(HULL, 30.5, angle(HULL, 30.5, -5.15, 1))
    n = tuple(V(at(0, 0, 1)) - V(at(0, 0, 0)))
    add(pipe("lead_peg", [at(0, r - 0.42, -0.2), at(0, r - 0.42, 1.55), at(0, r + 0.1, 1.6)], 0.15, m["steel"], bend=0.3, sides=6, steps=1))
    turns = [(-0.36, -0.1), (-0.32, 0.1), (-0.1, 0.28), (0.1, 0.28), (0.32, 0.1), (0.36, -0.1), (0.2, -0.28), (-0.2, -0.28), (-0.36, -0.1)]
    coil = revolve("lead", at(0, 0, 0.85), n, [(v, r + q) for v, q in turns], m["cable"], 18, caps=False)
    # The texture's strands, three times as thick, are its turns.
    for loop in coil.data.attributes["uv_own"].data:
        loop.vector = (loop.vector[0] / 3, loop.vector[1] / 3, 1.0)
    add(coil)
    add(slab("lead_tie", [at(s, u, v) for s in (-0.32, 0.32) for u in (-r - 0.37, -r + 0.37) for v in (0.28, 1.3)], m["hide"], 0.12))
    add(cable("lead_end", m, [at(-r + 0.05, 0.5, 0.92), at(-r - 0.12, -0.5, 1.1), at(-r - 0.2, -1.1, 1.32)], 0.5, 0.17))
    add(revolve("lead_plug", at(-r - 0.2, -1.0, 1.32), tuple(V(at(0, -1, 0)) - V(at(0, 0, 0))),
                [(0, 0.22), (0.1, 0.31), (0.65, 0.31), (0.7, 0.4), (1.0, 0.4), (1.02, 0.27), (1.35, 0.25)], m["iron"], 8))


# --- what it stands on, and its tail --------------------------------------------------------------------------------------------------------

def feet(m, add):
    """Four legs on two of the hoops, each a shoe, a thick sleeve with the bare rod in it and a round pad, a brace from under the belly, and a
    plank to climb up by."""
    for side in (-1, 1):
        for i, z in enumerate(FEET):
            hip = V((side * (half_width(HULL, z, -6.0) + 0.6), -6.0, z))
            foot = V((side * FOOT_X, -13.6, z))
            d = foot - hip
            add(block(f"leg_shoe{side}{i}", (min(hip.x - side * 1.0, hip.x + side * 1.5), -8.2, z - 2.3), (max(hip.x - side * 1.0, hip.x + side * 1.5), -3.9, z + 2.3), m["iron"], 0.5))
            add(revolve(f"leg{side}{i}", tuple(hip), tuple(d), [(0, 1.9), (d.length * 0.58, 1.9), (d.length * 0.60, 2.3), (d.length * 0.72, 2.3), (d.length * 0.74, 1.6)], m["iron"], 12))
            add(revolve(f"leg_rod{side}{i}", tuple(hip + d * 0.7), tuple(d), [(0, 1.2), (d.length * 0.3, 1.2)], m["steel"], 10))
            add(revolve(f"pad{side}{i}", (side * FOOT_X, GROUND_Y + 0.02, z), (0, 1, 0), [(0, 3.8), (0.7, 4.0), (1.2, 3.4), (1.7, 2.2), (2.5, 1.8), (2.7, 0.9)], m["iron"], 18))
            add(bar(f"leg_brace{side}{i}", (side * 6.6, HULL.at(z, 270 + side * 38)[1] - 0.6, z), tuple(hip + d * 0.62), 1.6, 1.3, m["iron"], up=(0, 1, 0), edge=0))
            z0, z1 = z + 2.4, z + 10.4
            add(shade(block(f"step{side}{i}", (side * 12.6 - 1.7, -11.6, z0), (side * 12.6 + 1.7, -10.6, z1), m["timber"], 0.18), rng.uniform(0.85, 1.05)))
            for zz in (z0 + 1.2, z1 - 1.2):
                a = angle(HULL, zz, SILL_Y, side)
                pts = [HULL.at(zz, a, 0.9), (side * 14.0, -8.6, zz), (side * 14.0, -11.9, zz), (side * 11.2, -11.9, zz)]
                add(sweep(f"step_iron{side}{i}{zz}", pts, [(-0.6, -0.2), (0.6, -0.2), (0.6, 0.2), (-0.6, 0.2)], m["iron"], up=(0, 0.01, 1), edge=0))


# A fin's outline, back from its post and up from the bar it stands on; its bands; the ochre field on it (the vehicle's one bright mark).
FIN = ((0.0, -5.6), (8.6, -5.2), (11.8, -1.2), (12.2, 8.0), (10.0, 18.6), (8.2, 20.6), (0.0, 21.2))
FIN_BANDS = (1.6, 12.4)
MARK = (15.2, 18.0)


def tail(m, add):
    """The barrel's end: a cone of four plates into a collar with a lid, a bar across it and a whole fin on a post at each end."""
    z0, z1 = -47.0, HOOPS[-1] - 1.0
    for k in range(4):
        def at(u, v, k=k):
            return HULL.at(z0 + (z1 - z0) * u, 135 - 90 * k - 90 * v if k % 2 == 0 else 135 - 90 * k - 90 * v)
        add(panel(f"cone{k}", at, 4, 4, m["paint"], rng, 0.8, (0, 4.5, -40), m["steel"]))
    way = round_body(HULL, -46.6, steps=24)
    add(hoop("tail_hoop", way, m["iron"], scale=0.8))
    add(revolve("tail_lid", (0, HULL.station(-47)[1] / 2 + HULL.station(-47)[2] / 2, -47.0), (0, 0, -1), [(-0.5, 3.9), (0.9, 3.9), (1.5, 3.2), (1.8, 0.8)], m["steel"], 18))
    y, z = 5.2, -41.6
    for side in (-1, 1):
        add(girder(f"tailbar{side}", [((side * 1.0, y, z), 5.4, 3.4), ((side * 12.4, y + 0.6, z), 4.2, 2.6)], (0, 0, 1), (0, 1, 0), m["iron"], 0.4))
        x = half_width(HULL, z, y) + 0.5
        add(prism(f"tailflange{side}", (side * x, y, z), (side, 0, 0), [(a, b) for a, b in ((-3.6, -1.9), (-2.8, -2.7), (2.8, -2.7), (3.6, -1.9), (3.6, 1.9), (2.8, 2.7), (-2.8, 2.7), (-3.6, 1.9))], 0.5, m["iron"]))
        up, back = V((side * 0.16, 1, -0.26)).normalized(), V((side * 0.02, 0.0, -1)).normalized()
        out = back.cross(up).normalized() * side
        origin = V((side * 12.4, y + 0.6, z + 2.6))

        def spot(b, h, o=0.0):
            return tuple(origin + back * b + up * h + out * o)
        for k, (low, high, mat) in enumerate(((-9, MARK[0], "paint"), (MARK[0], MARK[1], "ochre"), (MARK[1], 30, "paint"))):
            fin = prism(f"fin{side}{k}", (0, 0, 0), (1, 0, 0), clip(list(FIN), low, high), 0.6, m[mat])
            for v in fin.data.vertices:
                gx, gy, gz = -v.co.x, v.co.z, v.co.y
                v.co = B(spot(-gz, gy, gx))
            add(painted(fin) if mat == "paint" else laid(fin, 0.11, 0.42 + 0.12 * side))
        # Its post, and a band over each face from the post back.
        add(girder(f"post{side}", [(spot(-0.2, h), w, d) for h, w, d in ((-6.4, 1.9, 2.2), (3.0, 2.3, 3.0), (21.6, 1.7, 2.0))], tuple(out), tuple(back), m["iron"], 0.35))
        for k, h in enumerate(FIN_BANDS):
            for o in (-1, 1):
                way = along([spot(0.6, h, o * 0.6), spot(12.0 if k == 0 else 11.2, h, o * 0.6)], [tuple(out * o)] * 2, tuple(up))
                add(hoop(f"finband{side}{k}{o}", way, m["iron"], closed=False, scale=0.7))
                add(rivets(f"finband_rivets{side}{k}{o}", hoop_rivets(way, closed=False, scale=0.7), m["iron"]))
