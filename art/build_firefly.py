"""Builds the Firefly in Blender (headless) and writes the game meshes: a blunt riveted barrel and two deep rings hung on one beam that lies
across over it, as two buckets hang from a yoke. The barrel is a few large painted plates between equal hoops (firefly_look), its bow a dome
under an open gallery of ribs for the pilot, a motor in the hub of either ring, its batteries under a hooped hood on the beam's middle
and in a box along either sill; one climbs in through two doorways a side.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_firefly.py -- <textures dir> <out dir>

Drawn as the other vehicles are (the game's textures and their normal maps, tiled, ambient occlusion and the weather in the vertex colours).
Writes, all as madbeep_firefly_<name>.mesh: the body; rotor and rotor_long with their mirror images (..._right: the two turn against each
other); the gunners' places turret_left and turret_right; the cargo net's loads cargo (ahead of the hood) and cargo_aft (behind it, and the
crates in the hull); armour_scrap, armour_plates and armour_heavy, each with a piece of its own for the front doorways (..._left, ..._right),
and armour_guard_left and armour_guard_right, which take that piece's place where a gunner sits; and madbeep_firefly_rings.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the middle of the physics box,
24 by 18 by 60): the ground at rest at GROUND_Y. Everything goes by the hoops, PITCH apart: the beam lies midway between two of them, the
legs stand on two, a doorway takes the whole space between two. A ring's own angles run from 0 (outward) over 90 (forward) to 180 (the
barrel) on both sides, so left and right are mirror images; the barrel's run from 0 (+x) over 90 (its top) to 270 (the keel).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import firefly_look as look  # noqa: E402
import formkit as fk  # noqa: E402
from blendkit import B, OUT_DIR, PICTURE, bake_vertex_ao, box, hull, join, picture, placed, project, reset, tiled_material, write_tiled_materials  # noqa: E402
from firefly_look import HOOP, along, gate, girder, hoop, hoop_rivets, panel, rivets, round_body, shade  # noqa: E402
from formkit import Body, bar, bolts, cut, pipe, prism, revolve, sweep  # noqa: E402

GROUND_Y = -15.0
FLOOR = -8.0
PITCH = 12.0
HOOPS = tuple(38.0 - PITCH * i for i in range(7))
# The seams between the plates: under the doorways' sills and over their heads.
SILL_Y, SHOULDER_Y = -7.2, 7.8
# The rings: their axes, the plane their rotors turn in, the wall's inside and outside, the lip's roll (its middle's radius and height, its own
# radius), the lower edge.
RING_X, RING_Z, ROTOR_Y = 30.5, -4.0, 10.4
LINER_R, WALL_R = 14.8, 18.1
LIP_R, LIP_Y, LIP = 17.2, 14.1, 2.5
RING_FOOT = 4.6
# The blades' reach: the stock ones leave a hand's breadth to the wall, the long ones fill the ring.
BLADES, LONG_BLADES = 12.6, 14.3
# The beam: its middle's height.
BEAM_Y = 15.6
# The seats (MadBeep's Firefly.cs): the pilot, the pair behind the front doorways, the pair behind the rear ones.
PILOT = (0.0, FLOOR, 33.5)
FRONT_PAIR, REAR_PAIR = (3.3, 4.0), (3.4, -27.0)
# The feet: their x and z (Firefly.cs's FireflySkids). The left battery's box: its middle and half its size (the battery's mount is on its floor).
FOOT_X, FEET = 13.5, (14.0, -22.0)
BOX, BOX_HALF = (12.25, -8.35, -4.0), (2.6, 1.95, 4.9)

# The barrel: z, half width, bottom, top, squareness.
HULL = Body([
    (50.4, 4.9, -8.5, 1.1, 2.0), (48.4, 7.2, -9.9, 2.9, 2.0), (45.0, 8.7, -10.6, 3.8, 2.1), (38.0, 10.5, -10.9, 8.8, 2.2),
    (32.0, 10.9, -11.0, 10.1, 2.3), (26.0, 10.9, -11.0, 10.6, 2.3), (14.0, 10.7, -11.0, 10.7, 2.3), (2.0, 10.4, -10.9, 10.7, 2.3),
    (-10.0, 10.0, -10.7, 10.7, 2.3), (-22.0, 9.2, -10.0, 10.5, 2.3), (-34.0, 6.9, -6.4, 9.8, 2.2), (-45.0, 4.2, -1.0, 8.4, 2.0),
    (-48.0, 3.6, 0.4, 7.7, 2.0)])
# The batteries' hood on its back: its foot is inside the barrel's roof.
HOOD = Body([
    (10.6, 4.4, 9.0, 17.2, 2.6), (9.0, 5.8, 7.5, 18.8, 2.6), (5.0, 6.9, 6.0, 20.2, 2.7), (-4.0, 7.2, 6.0, 20.6, 2.7), (-13.0, 6.9, 6.0, 20.2, 2.7),
    (-17.0, 5.8, 7.5, 18.8, 2.6), (-18.6, 4.4, 9.0, 17.2, 2.6)])

rng = random.Random(41)
V = fk.V


def lerp(a, b, t):
    return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))


def block(name, lo, hi, mat, ch=0.25):
    """A box with one flat chamfer round every edge."""
    ob = box(name, lo, hi, mat, 0)
    return fk.bevel(ob, ch, 1, 30) if ch else ob


def slab(name, points, mat, ch=0.2):
    """A convex lump over game points with one flat chamfer."""
    ob = hull(name, points, mat, 0)
    return fk.bevel(ob, ch, 1, 30) if ch else ob


def painted(ob, tone=(0.94, 1.05)):
    return shade(gate(ob, rng), rng.uniform(*tone))


def laid(ob, u, v):
    """Lays its material's picture on each face of ob from (u, v) on (shares of the picture), for a field that must not get the picture's edge."""
    fk.apply(ob)
    me = ob.data
    own = me.attributes.get("uv_own") or me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    for f in me.polygons:
        n = (-f.normal.x, f.normal.z, f.normal.y)
        at = [project((-c.x, c.z, c.y), n, me.materials[0]["tile"]) for c in (me.vertices[me.loops[i].vertex_index].co for i in f.loop_indices)]
        du, dv = u - min(a for a, _ in at), v - min(b for _, b in at)
        for i, (a, b) in zip(f.loop_indices, at):
            own.data[i].vector = (a + du, b + dv, 1.0)
    return ob


def angle(body, z, y, side):
    """The angle at which body's section at z is at height y, on the side of +x (1) or -x (-1)."""
    _, y0, y1, n, _ = body.station(z)
    t = max(-1.0, min(1.0, (y - (y0 + y1) / 2) / ((y1 - y0) / 2)))
    a = math.degrees(math.asin(math.copysign(abs(t) ** (n / 2), t)))
    return a if side > 0 else 180 - a


def half_width(body, z, y):
    w, y0, y1, n, _ = body.station(z)
    t = abs((y - (y0 + y1) / 2) / ((y1 - y0) / 2))
    return w * (1 - t ** n) ** (1 / n) if t < 1 else 0.0


def roof(z, x):
    """The barrel's height over the point x beside its middle."""
    w, y0, y1, n, _ = HULL.station(z)
    return (y0 + y1) / 2 + (y1 - y0) / 2 * (1 - (abs(x) / w) ** n) ** (1 / n)


def sill(z):
    """The lower seam's height: level under the doorways, rising with the tail's belly."""
    return max(SILL_Y, HULL.station(z)[1] + 3.0)


def shoulder(z):
    return min(SHOULDER_Y, HULL.station(z)[2] - 2.2)


def skin(body, z, a):
    """A frame on body's skin at z and angle a: at(s, u, v) goes s ahead, u round it (on the left side up, on the top to the right), v out of it."""
    p, n = V(body.at(z, a)), V(body.normal(z, a)).normalized()
    ahead = (V((0, 0, 1)) - n * n.z).normalized()
    round_ = ahead.cross(n)
    return lambda s, u, v: tuple(p + ahead * s + round_ * u + n * v)


def sign(name, m, add, at, half):
    """The yellow plate that warns of the current, on the plane at(across, up, out)."""
    add(slab(name, [at(a * half, b * half, v) for a in (-1, 1) for b in (-1, 1) for v in (0, 0.06)], m["label"], 0))
    for e in (-1, 1):
        add(slab(f"{name}_flash{e}", [at(e * a * half * 0.8, e * b * half * 0.8, v) for a, b in ((0.16, 1.0), (-0.52, -0.08), (0.1, 0.1)) for v in (-0.05, 0.13)], m["iron"], 0))


def cable(name, m, points, bend=0.9, r=0.3):
    return pipe(name, points, r, m["cable"], bend=bend, sides=6, steps=2)


def gland(name, m, at, out, r=0.5):
    """The brass nut a cable goes through a wall by."""
    return revolve(name, at, out, [(-0.15, r * 1.25), (0.2, r * 1.25), (0.25, r), (0.55, r * 0.9), (0.6, 0.3)], m["steel"], 8)


# --- the barrel ---------------------------------------------------------------------------------------------------------------------------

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


# --- the rings ----------------------------------------------------------------------------------------------------------------------------

def rp(side, r, y, a):
    """The point at radius r, height y and angle a of a side's ring."""
    t = math.radians(a)
    return (side * (RING_X + r * math.cos(t)), y, RING_Z + r * math.sin(t))


def rn(side, a, up=0.0):
    """The direction outward from a ring's axis at angle a, tilted up."""
    t = math.radians(a)
    return tuple(V((side * math.cos(t), up, math.sin(t))).normalized())


STRAPS = tuple(range(0, 360, 45))


def ring(m, add, side):
    """One ring: a fat rolled lip on eight plates of wall between eight straps that end under it, a hoop round its foot, a smooth wall inside."""
    n = f"r{side}"
    n_seg = 48
    lip = [(LIP_R + LIP * math.cos(math.radians(a)), LIP_Y + LIP * math.sin(math.radians(a))) for a in range(-70, 206, 25)]
    # Rolled in quarters, their joints under the struts' shoes.
    for q in range(4):
        rows = [[rp(side, r, y, 90 * q + 90 * i / 12) for i in range(13)] for r, y in lip]
        add(painted(fk.grid(f"{n}lip{q}", rows, m["paint"], 0, outward=(side * RING_X, 2, RING_Z)), (0.88, 0.94)))
    for k, a0 in enumerate(STRAPS):
        def wall(u, v, a0=a0):
            return rp(side, WALL_R + 0.25 - 0.4 * v, 12.4 - 6.4 * v, a0 + 45 * u)
        add(panel(f"{n}wall{k}", wall, (0, 0.17, 0.5, 0.83, 1), 3, m["paint"], rng, 0, (side * RING_X, 9, RING_Z)))
    way = [(lambda u, v, a=360 * i / n_seg: rp(side, WALL_R - 0.2 + v, RING_FOOT + 1.4 + u, a)) for i in range(n_seg)]
    add(hoop(n + "foot", way, m["iron"]))
    add(rivets(n + "foot_rivets", hoop_rivets(way, pitch=5.0), m["iron"]))
    # The wall inside and the ring's underside.
    ways = [i / n_seg for i in range(n_seg + 1)]
    inner = ((WALL_R, RING_FOOT), (LINER_R + 0.5, RING_FOOT), (LINER_R, RING_FOOT + 0.6), (LINER_R, 9.4), (LINER_R, LIP_Y + 0.4))
    rows = [[rp(side, r, y, 360 * i / n_seg) for i in range(n_seg)] for r, y in inner]
    ob = fk.grid(n + "liner", rows, m["steel"], 0, closed=True, outward=(side * RING_X, 60, RING_Z))
    turn_in(ob, side)
    add(ob)
    for a in STRAPS:
        path = [(WALL_R - 0.1, 6.2, 0.0), (WALL_R + 0.1, 9.0, 0.0), (WALL_R + 0.15, 10.9, 0.0), (LIP_R + LIP * 0.62, LIP_Y - LIP * 0.76, -30.0)]
        pts = [rp(side, r, y, a) for r, y, _ in path]
        ns = [V(rn(side, a)) * math.cos(math.radians(t)) + V((0, math.sin(math.radians(t)), 0)) for _, _, t in path]
        t = math.radians(a)
        way = along(pts, ns, (-side * math.sin(t), 0, math.cos(t)))
        add(hoop(f"{n}strap{a}", way, m["iron"], closed=False, scale=0.8))
        add(rivets(f"{n}strap_rivets{a}", hoop_rivets(way, closed=False, scale=0.8, pitch=2.6, keep=lambda p: p.y > 7.2), m["iron"]))


def turn_in(ob, side):
    """Turns a ring's inner surface so that it faces its axis and its underside down."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        x, y, z = -c.x, c.z, c.y
        want = Vector((side * RING_X - x, 0, RING_Z - z)).normalized() if y > RING_FOOT + 0.1 else Vector((0, -1, 0))
        n = Vector((-f.normal.x, f.normal.z, f.normal.y))
        if n.dot(want) < 0:
            f.normal_flip()
    bm.to_mesh(ob.data)
    bm.free()


# --- the beam -----------------------------------------------------------------------------------------------------------------------------

def beam(m, add):
    """The beam across from hub to hub, deepest at its root in the batteries' hood, a flange on the hood either side; in each ring three equal
    struts go on from the hub to the lip, and a motor stands in their middle with the rotor under it."""
    for side in (-1, 1):
        n = f"b{side}"
        stops = [((side * x, y, RING_Z), w, h) for x, y, w, h in ((4.0, 15.4, 8.4, 6.6), (10.0, 15.5, 7.6, 5.8), (RING_X, BEAM_Y, 4.6, 4.0))]
        add(girder(n, stops, (0, 0, 1), (0, 1, 0), m["iron"], 0.55))
        # Its cover plate, riveted on.
        pts = [(side * 6.4, 18.55, RING_Z), (side * 10.0, 18.4, RING_Z), (side * (RING_X - 3.6), 17.75, RING_Z)]
        way = along(pts, [(0, 1, 0)] * 3, (0, 0, 1))
        add(hoop(f"{n}cover", way, m["iron"], closed=False))
        add(rivets(f"{n}cover_rivets", hoop_rivets(way, closed=False), m["iron"]))
        # The flange where it leaves the hood.
        flange = [(z, y) for z, y in ((-5.6, -3.1), (-4.6, -4.1), (4.6, -4.1), (5.6, -3.1), (5.6, 3.1), (4.6, 4.1), (-4.6, 4.1), (-5.6, 3.1))]
        add(prism(f"{n}flange", (side * 7.7, 15.4, RING_Z), (side, 0, 0), flange, 0.7, m["iron"]))
        add(rivets(f"{n}flange_bolts", [((side * 8.4, 15.4 + y, RING_Z + z), (side, 0, 0)) for z in (-4.7, 4.7) for y in (-2.4, 0, 2.4)], m["steel"], 0.5, 0.45, 6))
        for a in (0, 90, 270):
            t = math.radians(a)
            across = (-side * math.sin(t), 0, math.cos(t))
            add(girder(f"{n}strut{a}", [(rp(side, 2.0, BEAM_Y - 0.1, a), 3.4, 3.2), (rp(side, LIP_R - 0.4, BEAM_Y + 0.2, a), 2.6, 2.4)], across, (0, 1, 0), m["iron"], 0.4))
            foot = V(rp(side, LIP_R, LIP_Y + LIP + 0.5, a))
            out = V(rn(side, a))
            add(slab(f"{n}shoe{a}", [tuple(foot + V(across) * (e * w) + out * r + V((0, y, 0))) for e in (-1, 1) for w, r, y in ((2.1, -1.9, 0), (2.1, 1.9, -0.4), (1.7, -1.6, 1.2), (1.7, 1.4, 1.0))]
                     + [tuple(foot + V(across) * (e * 2.1) + out * r + V((0, -1.4, 0))) for e in (-1, 1) for r in (-1.9, 1.9)], m["iron"], 0.25))
            add(rivets(f"{n}shoe_bolts{a}", [(tuple(foot + V(across) * (e * 1.15) + out * 0.2 + V((0, 1.05, 0))), (0, 1, 0)) for e in (-1, 1)], m["steel"], 0.45, 0.45, 6))
        motor_case(m, add, side)
        # The lugs that hold the ring's foot to the barrel's two middle hoops, so that it can't swing.
        for z in (HOOPS[3], HOOPS[4]):
            x0 = half_width(HULL, z, 5.6) - 0.3
            x1 = RING_X - math.sqrt(WALL_R ** 2 - (z - RING_Z) ** 2) + 0.4
            add(block(f"{n}lug{z}", (min(side * x0, side * x1), 4.7, z - 1.3), (max(side * x0, side * x1), 7.3, z + 1.3), m["iron"], 0.35))


def motor_case(m, add, side):
    """What a rotor's motor is in, upright: a cast case, its flange on the beam's and the struts' backs, ribs on it for cooling and on its end bell, a cap
    on the bearing. Its terminals are in a box between the beam and the strut ahead, its cable lies along the beam's front to the hood."""
    n, (x, y, z) = f"b{side}", (side * RING_X, 12.3, RING_Z)
    bell = [(5.8, 3.7), (7.0, 3.2), (7.7, 2.0), (7.9, 0.6)]
    add(revolve(f"{n}case", (x, y, z), (0, 1, 0), [(0, 1.6), (0.1, 2.6), (1.0, 3.6), (4.6, 3.8), (4.7, 4.5), (5.7, 4.5), *bell], m["iron"], 18))
    add(rivets(f"{n}case_bolts", [((x + 4.15 * math.cos(b), 18.0, z + 4.15 * math.sin(b)), (0, 1, 0)) for b in (math.tau * (k + 0.5) / 8 for k in range(8))], m["steel"], 0.42, 0.4, 6))

    def rib(name, a, half, points):
        """A rib square to the case: points [(radius, height)], half its thickness."""
        t = V(rn(side, a)).cross(V((0, 1, 0))) * half
        add(hull(name, [tuple(V(rp(side, r, h, a)) + t * e) for r, h in points for e in (-1, 1)], m["iron"], 0))
    # None at 180, where the beam's cover plate ends at the bell.
    for a in (0, 45, 90, 135, 225, 270, 315):
        rib(f"{n}bell_rib{a}", a, 0.24, [(1.2, y + 7.6), (1.2, y + 8.1), *((r + 0.26, y + h + 0.22) for h, r in bell[2::-1]), (3.9, y + 5.6)])
    for a in (32, 45, 58, 228, 241, 302, 315, 328):
        rib(f"{n}case_rib{a}", a, 0.18, [(3.5, y + 1.3), (3.5, y + 4.72), (4.3, y + 4.72), (4.3, y + 1.9)])
    add(revolve(f"{n}case_cap", (x, y, z), (0, 1, 0), [(7.6, 1.5), (8.3, 1.45), (8.5, 1.2), (8.55, 0.3)], m["steel"], 12))
    # Its place in the corner: the beam's front face is 2.65 from its middle there, the case's side 3.8 from its axis.
    inner, outer, low, high = RING_X - 1.9, RING_X - 4.6, 14.0, 16.5
    add(block(f"{n}terminals", (min(side * inner, side * outer), low, z + 2.75), (max(side * inner, side * outer), high, z + 5.2), m["iron"], 0.18))
    lid = [(side * (RING_X - 3.35) + e * 1.1, h, z + 4.1 + q * 0.95) for e in (-1, 1) for q in (-1, 1) for h in (high - 0.05, high + 0.25)]
    add(slab(f"{n}terminal_lid", lid, m["steel"], 0.08))
    sign(f"{n}sign", m, add, lambda a, b, v: (side * (RING_X - 3.35) - a, high + 0.25 + v, z + 4.1 + b), 0.7)

    def front(d, h, out=0.35):
        """A point before the beam's front face, d from the vehicle's middle and h up."""
        return side * d, h, z + 3.8 - 1.5 * (d - 10.0) / (RING_X - 10.0) + out
    # Over the ring's lip, which comes up to 16.6 through the beam.
    way = [front(8.5, 16.6, 0.62), front(10.3, 17.05), front(16.8, 17.0), front(22.4, 16.4)]
    add(gland(f"{n}gland", m, way[0], (side, 0, 0), 0.45))
    add(cable(f"{n}cable", m, [*way, front(RING_X - 6.2, 16.0), (side * (RING_X - 5.3), 15.4, z + 3.6), (side * (RING_X - 4.5), 15.35, z + 3.9)]))
    add(gland(f"{n}terminal_gland", m, (side * (RING_X - 4.6), 15.35, z + 3.9), (-side, 0, 0), 0.45))
    cleat = ((-0.95, -0.4), (0.5, -0.4), (0.5, 0.2), (0.25, 0.42), (-0.25, 0.42), (-0.5, 0.2), (-0.95, -0.2))
    for d, c in enumerate(V(p) for p in way[1:]):
        add(slab(f"{n}cleat{d}", [tuple(c + V((e * 0.35, h, q))) for e in (-1, 1) for h, q in cleat], m["iron"], 0))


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


def clip(outline, low, high):
    """The part of an outline [(across, up)] between two heights."""
    for keep, edge in ((lambda h: h >= low, low), (lambda h: h <= high, high)):
        out = []
        for (b0, h0), (b1, h1) in zip(outline, outline[1:] + outline[:1]):
            if keep(h0):
                out.append((b0, h0))
            if keep(h0) != keep(h1):
                out.append((b0 + (b1 - b0) * (edge - h0) / (h1 - h0), edge))
        outline = out
    return outline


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


# --- the gunners' places --------------------------------------------------------------------------------------------------------------------

# Where a door gun's foot stands and its gunner sits, on the left (Firefly.cs): in the front doorway, as over the rear one's sill the ring hangs too low for
# a gun.
GUN, GUNNER = (21.0, -0.8, 20.0), (7.2, -7.4, 20.0)


def flat(name, m, across, up, x, side, thick, corner, tone=(0.90, 0.97)):
    """An upright plate of hull paint along the hull at x: across its z from and to, up its y from and to, its corners cut, its outer face at x."""
    (z0, z1), (y0, y1) = across, up
    e = corner / (y1 - y0)

    def at(u, v):
        c = corner * max(0.0, 1 - min(v, 1 - v) / e)
        return side * x, y1 - (y1 - y0) * v, z0 + c + (z1 - z0 - 2 * c) * u
    return panel(name, at, 2, (0, e, 1 - e, 1), m["paint"], rng, thick, (0, 0, (z0 + z1) / 2), m["steel"], tone=tone)


def door_gun(m, side):
    """A gunner's place in a front doorway: a seat over the ammunition's chest, a foot board on the step's irons, an apron before the legs, and one spar
    off the rail under the sill that carries the gun's post."""
    parts = []
    add = parts.append
    gz, floor = GUN[2], GUNNER[1]

    def p(x, y, z=gz):
        return side * x, y, z

    add(slab("gun_shoe", [p(x, y, gz + e) for e in (-3.0, 3.0) for x, y in ((8.3, -5.95), (10.6, -6.35), (10.9, -10.4), (6.6, -10.9))], m["iron"], 0.4))
    add(rivets("gun_shoe_bolts", [(p(10.8, y, gz + e), (side, 0, 0)) for y in (-7.6, -9.5) for e in (-2.2, 2.2)], m["steel"], 0.5, 0.45, 6))
    add(girder("spar", [(p(9.5, -9.45), 4.4, 2.1), (p(22.9, -9.35), 2.8, 1.9)], (0, 0, 1), (0, 1, 0), m["iron"], 0.4))
    add(revolve("post", p(GUN[0], -8.6), (0, 1, 0), [(0, 2.2), (0.7, 2.2), (0.9, 1.55), (5.6, 1.35), (6.6, 1.55), (7.0, 2.35), (7.8, 2.35)], m["iron"], 14))
    add(slab("gusset", [p(x, y, gz + e) for e in (-0.35, 0.35) for x, y in ((18.3, -8.5), (20.2, -8.5), (20.2, -3.6), (19.6, -3.6))], m["iron"], 0))
    # The foot board: two bearers on from the step's irons, two planks along the hull.
    for z in (17.6, 23.2):
        add(box(f"bearer{z}", p(11.0, -8.75, z - 0.6), p(17.0, -8.3, z + 0.6), m["iron"], 0))
    for k, x in enumerate((11.4, 14.1)):
        add(shade(block(f"foot_plank{k}", p(x, -8.3, gz - 3.6), p(x + 2.5, floor, gz + 3.6), m["timber"], 0.15), rng.uniform(0.85, 1.05)))
    for z in (17.6, 23.2):
        add(box(f"upright{z}", p(16.6, -8.5, z - 0.5), p(16.95, -4.0, z + 0.4), m["iron"], 0))
    add(flat("apron", m, (gz - 3.7, gz + 3.7), (-9.1, -3.6), 17.5, side, 0.6, 1.3))
    add(rivets("apron_rivets", [(p(17.5, y, z), (side, 0, 0)) for z in (17.6, 22.4) for y in (-4.8, -7.9)], m["iron"]))
    # The seat: a plank out over the sill on the ammunition's chest, hide on it and behind.
    x, y = GUNNER[0], floor + 4.5
    add(shade(block("gun_seat", p(4.4, y - 1.9, gz - 2.8), p(x + 4.0, y - 1.0, gz + 2.8), m["timber"], 0.15), 0.95))
    add(block("gun_pad", p(x - 0.9, y - 1.1, gz - 2.5), p(x + 4.0, y, gz + 2.5), m["hide"], 0.35))
    add(block("gun_chest", p(3.4, FLOOR - 0.1, gz - 2.7), p(x + 1.2, y - 1.9, gz + 2.7), m["steel"], 0.2))
    for z in (-1.7, 1.7):
        add(box(f"gun_chest_band{z}", p(3.25, FLOOR, gz + z - 0.4), p(x + 1.35, y - 1.75, gz + z + 0.4), m["iron"], 0))
    for z in (-2.2, 2.2):
        add(bar(f"gun_back_post{z}", p(x - 1.4, y - 1.5, gz + z), p(x - 1.8, y + 7.2, gz + z), 0.7, 0.5, m["iron"], up=(1, 0, 0), edge=0))
    add(slab("gun_back", [p(xx, yy, gz + e) for e in (-2.5, 2.5) for xx, yy in ((x - 0.55, y + 0.8), (x - 1.05, y + 0.8), (x - 0.85, y + 7.0), (x - 1.35, y + 7.0))], m["hide"], 0.2))
    return parts


# --- the load on the roof -----------------------------------------------------------------------------------------------------------------

def drape(height, xs, ss):
    """A net pulled taut over height(x, s): the lowest surface over it that is convex along x and along s, on the grid of xs and ss."""
    def pulled(ts, hs):
        top = []
        for t, h in zip(ts, hs):
            while len(top) > 1 and (top[-1][1] - top[-2][1]) * (t - top[-2][0]) <= (h - top[-2][1]) * (top[-1][0] - top[-2][0]):
                top.pop()
            top.append((t, h))
        out, i = [], 0
        for t in ts:
            while i < len(top) - 2 and t > top[i + 1][0]:
                i += 1
            (t0, h0), (t1, h1) = top[i], top[i + 1]
            out.append(h0 + (h1 - h0) * (t - t0) / (t1 - t0))
        return out
    net = [[height(x, s) for s in ss] for x in xs]
    for _ in range(10):
        net = [pulled(ss, row) for row in net]
        net = [list(row) for row in zip(*(pulled(xs, col) for col in zip(*net)))]
    return net


def load(m, name, front, back, reach, things):
    """A load on the barrel's roof between its hoops at front and back: two bearers over the hoops, crates and sacks on them under a sheet of canvas, and
    a rope net over that, down to a rail on either side, reach from the middle. things: ("crate", x0, x1, s0, s1, foot, height) and ("sack", x, s, half
    width, half length, foot, height), s ahead from the bay's middle."""
    parts = []
    add = parts.append
    a, b = V((0, roof(back, 0) + 1.3, back)), V((0, roof(front, 0) + 1.3, front))
    t, mid, half = (b - a).normalized(), (a + b) / 2, (front - back) / 2
    n = V((0, t.z, -t.y))

    def on(x, h, s):
        return tuple(mid + V((x, 0, 0)) + n * h + t * s)

    def lump(nm, x0, x1, h0, h1, s0, s1, mat, ch):
        return slab(nm, [on(x, h, s) for x in (x0, x1) for h in (h0, h1) for s in (s0, s1)], mat, ch)

    ends = {}
    for side in (-1, 1):
        add(shade(lump(f"{name}_bearer{side}", side * 2.8 - 0.8, side * 2.8 + 0.8, -0.2, 0.7, -half - 0.6, half + 0.6, m["timber"], 0.12), 0.8))
        ends[side] = [(side * reach, roof(z, reach) + 1.75, z) for z in (back, front)]
        add(pipe(f"{name}_rail{side}", [lerp(*ends[side], -0.1), lerp(*ends[side], 1.1)], 0.42, m["iron"], sides=6))
        for k, (x, y, z) in enumerate(ends[side]):
            add(block(f"{name}_saddle{side}{k}", (x - 0.8, y - 1.5, z - 0.9), (x + 0.8, y + 0.55, z + 0.9), m["iron"], 0.2))
    tops = []
    for k, (kind, *q) in enumerate(things):
        nm = f"{name}_{kind}{k}"
        if kind == "crate":
            x0, x1, s0, s1, h0, h1 = q
            add(shade(lump(nm, x0, x1, h0, h1, s0, s1, m["timber"], 0.12), rng.uniform(0.9, 1.1)))
            for e in (0.16, 0.84):
                x = x0 + (x1 - x0) * e
                add(hull(nm + f"band{e}", [on(x + d, h, s) for d in (-0.35, 0.35) for h in (h0 + 0.15, h1 + 0.1) for s in (s0 - 0.1, s1 + 0.1)], m["iron"], 0))
            tops.append(lambda x, s, q=q: q[5] + 0.1 if q[0] <= x <= q[1] and q[2] <= s <= q[3] else -9)
        else:
            cx, cs, wx, ws, h0, h1 = q

            def skin(i, j):
                lat, lon = math.pi * (j / 6 - 0.5), math.tau * i / 12
                c = math.cos(lat) ** 0.6 if j not in (0, 6) else 0.0
                x, s = (math.copysign(abs(f) ** 0.7, f) * c for f in (math.cos(lon), math.sin(lon)))
                return on(cx + wx * x, (h0 + h1) / 2 + (h1 - h0) / 2 * math.sin(lat), cs + ws * s)
            add(shade(fk.capped(nm, [[skin(i, j) for i in range(12)] for j in range(7)], m["canvas"]), rng.uniform(1.1, 1.3)))
            tops.append(lambda x, s, q=q: q[5] - (q[5] - q[4]) * 0.4 * r if (r := ((x - q[0]) / q[2]) ** 4 + ((s - q[1]) / q[3]) ** 4) < 1 else -9)

    # What the net hangs over, pulled taut; at its foot are the rails and the hoops ahead and behind.
    nx, ns = 36, 32
    xs, ss = [-reach + 2 * reach * i / nx for i in range(nx + 1)], [-half + 2 * half * j / ns for j in range(ns + 1)]

    def height(x, s):
        if abs(x) > reach - 0.01:
            return (V(lerp(*ends[1], (s + half) / (2 * half))) - mid).dot(n) + 0.3
        z = (mid + t * s).z
        skin = (V((x, roof(z, x), z)) - mid).dot(n)
        return max(skin + (1.5 if abs(s) > half - 0.01 else 0.3), *(top(x, s) + 0.2 for top in tops))
    net = drape(height, xs, ss)

    # The sheet under it ends in a hem over the crates' feet and leaves their ends open.
    s0, s1 = min(q[3] for q in things if q[0] == "crate") + 0.15, max(q[4] for q in things if q[0] == "crate") - 0.15
    rows = []
    for k in range(9):
        s = s0 + (s1 - s0) * k / 8
        j = min(range(ns + 1), key=lambda j: abs(ss[j] - s))
        way = clip([(x, net[i][j]) for i, x in enumerate(xs)], 1.9 + 0.2 * math.sin(1.7 * k), 99)
        far = [0.0]
        for (x0, h0), (x1, h1) in zip(way, way[1:]):
            far.append(far[-1] + math.hypot(x1 - x0, h1 - h0))
        row = []
        for e in range(15):
            i = next(i for i in range(1, len(far)) if far[-1] * e / 14 <= far[i] + 1e-6)
            row.append(on(*lerp((*way[i - 1], s), (*way[i], s), (far[-1] * e / 14 - far[i - 1]) / max(1e-6, far[i] - far[i - 1]))))
        rows.append(row)
    add(shade(fk.grid(f"{name}_sheet", rows, m["canvas"], 0.16, outward=on(0, 0, 0)), 1.15))

    def rope(nm, pts):
        keep = [pts[0]] + [q for o, q, r in zip(pts, pts[1:], pts[2:]) if (V(q) - V(o)).normalized().cross((V(r) - V(q)).normalized()).length > 0.03] + [pts[-1]]
        add(pipe(nm, keep, 0.19, m["rope"], bend=0.4, sides=6, steps=1))
    for j in (0, 5, 11, 16, 21, 27, 32):
        rope(f"{name}_rope_across{j}", [on(x, net[i][j] + 0.1, ss[j]) for i, x in enumerate(xs)])
    for i in range(3, nx, 6):
        rope(f"{name}_rope_along{i}", [on(xs[i], net[i][j] + 0.1, s) for j, s in enumerate(ss)])
    return parts


# The cargo net's loads on the roof, one ahead of the hood and one behind it, so that they balance about the rotors: their hoops, their rails' reach, and what lies
# there.
LOADS = {
    "cargo": (HOOPS[0], HOOPS[1], 6.6, (
        ("crate", -5.3, -0.1, -4.9, 0.4, 0.7, 4.1), ("crate", 0.2, 5.3, -4.9, -0.2, 0.7, 3.6), ("crate", -5.0, 0.9, 0.7, 4.9, 0.7, 3.1),
        ("sack", 3.2, 2.5, 2.2, 2.5, 0.7, 3.2))),
    "cargo_aft": (HOOPS[5], HOOPS[6], 5.4, (
        ("crate", -4.5, 1.2, -0.6, 4.6, 0.7, 4.3), ("crate", 1.5, 4.4, 0.2, 4.6, 0.7, 3.5), ("crate", -1.2, 4.2, -4.8, -0.9, 0.7, 3.2),
        ("sack", -2.9, -2.8, 1.7, 2.1, 0.7, 3.3))),
}


def hold(m):
    """The cargo net's crates in the closed bay under the batteries' hood, between the front pair's backs and the rear doorways."""
    parts = []
    for k, (x0, x1, y0, y1, z0, z1) in enumerate(((-6.5, -0.2, FLOOR, -2.4, -9.0, 0.6), (0.2, 6.5, FLOOR, -2.4, -9.0, 0.6), (-6.6, 2.0, -2.4, 1.6, -8.2, -1.4))):
        parts.append(shade(block(f"hold_crate{k}", (x0, y0, z0), (x1, y1, z1), m["timber"], 0.15), rng.uniform(0.85, 1.05)))
        for z in (z0 + 1.6, z1 - 1.6):
            parts.append(box(f"hold_band{k}{z}", (x0 - 0.1, y0 + 0.15, z - 0.35), (x1 + 0.1, y1 + 0.1, z + 0.35), m["iron"], 0))
    return parts


# --- armour -------------------------------------------------------------------------------------------------------------------------------

# How high the armour lies over the skin: on the doorways' frames, on the gallery's ribs.
ON_FRAME, ON_RIBS = 0.8, 1.0
# The shutters over the gallery: between which angles.
SHUTTERS = ((19.5, 64.5), (67.5, 112.5), (115.5, 160.5))


def band(name, m, spots, scale=0.62, pitch=2.8):
    """A strap over the barrel through spots [(z, angle, lift over the skin)], and its rivets."""
    pts, ns = [V(HULL.at(*spot)) for spot in spots], [HULL.normal(z, a) for z, a, _ in spots]
    d = (pts[-1] - pts[0]).normalized()
    way = [(lambda u, v, p=p, n=n, t=n.cross(d).normalized(): tuple(p + t * u + n * v)) for p, n in zip(pts, ns)]
    return [hoop(name, way, m["iron"], closed=False, scale=scale, under=True),
            rivets(name + "_rivets", hoop_rivets(way, closed=False, scale=scale, pitch=pitch), m["iron"])]


def over(z0, z1, lift, back=1.25):
    """The z and lift of a strap from the hoop at z1 to the one at z0 that lies lift over the skin between them and ends on their backs."""
    e = 1 if z1 > z0 else -1
    return [(z1 + 0.5 * e, back), (z1 - 0.5 * e, back), (z1 - 1.5 * e, lift), ((z0 + z1) / 2, lift), (z0 + 1.5 * e, lift), (z0 + 0.5 * e, back), (z0 - 0.5 * e, back)]


def leaf(name, m, zs, ys, side, lift, thick, corner=1.6, mat="paint", tone=(0.86, 0.93)):
    """An armour plate over the barrel's side, zs and ys its ends, its corners cut, its inner face lift over the skin."""
    (z0, z1), (y0, y1) = zs, ys
    e = corner / (y1 - y0)

    def at(u, v):
        c = corner * max(0.0, 1 - min(v, 1 - v) / e)
        z = z0 + c + (z1 - z0 - 2 * c) * u
        return HULL.at(z, angle(HULL, z, y1 - (y1 - y0) * v, side), lift + thick)
    return panel(name, at, 3, (0, e, 0.34, 0.5, 0.66, 1 - e, 1), m[mat], rng, thick, (0, 0, (z0 + z1) / 2), m["steel"], tone=tone)


def leaf_bolts(name, m, zs, ys, side, lift, inset=1.1):
    spots = [(z, y) for z in (zs[0] + inset, zs[1] - inset) for y in (ys[0] + 2.3, sum(ys) / 2, ys[1] - 2.3)]
    spots = [(z, angle(HULL, z, y, side)) for z, y in spots]
    return rivets(name, [(HULL.at(z, a, lift), HULL.normal(z, a)) for z, a in spots], m["steel"], 0.5, 0.42, 6)


def half_door(m, i, side):
    """Scrap: one plate over a doorway's lower half, strapped to the hoops on either side."""
    z0, z1 = HOOPS[i + 1], HOOPS[i]
    parts = [leaf(f"half{i}{side}", m, (z0 + 1.4, z1 - 1.4), (-6.9, 0.8), side, ON_FRAME, 0.7, 1.1)]
    for k, y in enumerate((-1.7, -5.3)):
        parts += band(f"half_strap{i}{side}{k}", m, [(z, angle(HULL, z, y, side), h) for z, h in over(z0, z1, ON_FRAME + 0.7)])
    return parts


def door(m, i, side, heavy=False):
    """A whole door in a doorway, on two long hinges off the hoop before it, with a port to shoot from (the heavy one: a slit) and a handle."""
    n = f"door{i}{side}"
    zs, ys, zm = (HOOPS[i + 1] + 1.4, HOOPS[i] - 1.4), (-7.0, 8.3), (HOOPS[i] + HOOPS[i + 1]) / 2
    thick = 1.2 if heavy else 0.75
    top = ON_FRAME + thick
    w, y0, y1 = (2.3, 3.0, 3.8) if heavy else (1.9, 2.3, 3.8)
    plate = leaf(n, m, zs, ys, side, ON_FRAME, thick, 2.4)
    slot = [(zm + z, y) for z, y in ((w, y0), (w, y1), (-w, y1), (-w, y0))]
    # The cut's ends lie a little behind the port's frame, not flush with it.
    cutter = prism(n + "cut", (side * 10, (y0 + y1) / 2, zm), (1, 0, 0), [((z - zm) * 1.04, y - (y0 + y1) / 2) for z, y in slot], 6)
    parts = [cut(plate, cutter, inside=m["steel"]), rim(n + "port", slot, side, m["iron"], ((-0.05, -0.5), (-0.05, 0.5), (0.7, 0.5), (0.85, -0.2)), top)]
    for k, y in enumerate((5.6, -4.4)):
        far = zs[0] + (1.4 if heavy else 2.8)
        parts += band(f"{n}hinge{k}", m, [(z, angle(HULL, z, y, side), h) for z, h in ((HOOPS[i] + 0.5, 1.25), (HOOPS[i] - 0.5, 1.25), (zs[1] - 0.2, top), (zm, top), (far, top))], 0.72 if heavy else 0.62)
        a = angle(HULL, zs[1] - 0.1, y, side)
        c, t = V(HULL.at(zs[1] + 0.1, a, top + 0.35)), HULL.normal(zm, a).cross(V((0, 0, 1))).normalized()
        parts.append(revolve(f"{n}knuckle{k}", tuple(c), tuple(t), [(-1.3, 0.55), (-1.3, 0.72), (1.3, 0.72), (1.3, 0.55)], m["iron"], 8))
    z = zs[0] + 1.5
    grip = [V(HULL.at(z, angle(HULL, z, y, side), top + e)) for y, e in ((-1.9, 0.0), (-1.7, 0.95), (0.6, 0.95), (0.8, 0.0))]
    parts.append(pipe(n + "handle", [tuple(p) for p in grip], 0.27, m["steel"], bend=0.4, sides=6, steps=1))
    return parts


def shutter(m, k, heavy=False):
    """A shutter over one of the gallery's three openings: propped open on a stay over the pilot's view; the heavy one lies closed and leaves a slit along the
    bow's hoop."""
    a0, a1 = SHUTTERS[k]
    n, am = f"shutter{k}", (a0 + a1) / 2
    z0, z1, up, thick = (39.0, 42.9, 0.0, 1.0) if heavy else (39.0, 44.3, 2.4, 0.7)
    lift = ON_RIBS + thick

    def at(u, v):
        c = 0.0 if heavy else 5.0 * max(0.0, (v - 0.75) * 4)
        return HULL.at(z0 + (z1 - z0) * v, a0 + c + (a1 - a0 - 2 * c) * u, lift + up * v)
    parts = [panel(n, at, 5, 3 if heavy else (0, 0.4, 0.75, 1), m["paint"], rng, thick, (0, -2, 38), m["steel"], tone=(0.88, 0.94))]
    if not heavy:
        parts.append(bar(n + "stay", HULL.at(BOW_HOOP - 0.2, am, 1.0), tuple(V(at(0.5, 0.86)) - HULL.normal(43, am) * thick), 0.7, 0.45, m["iron"], up=(0, 0, 1), edge=0))
    return parts


def shutters(m, heavy=False):
    """The gallery's shutters under one long hinge; the heavy ones have a brow along their lower edge as well."""
    parts = [part for k in range(3) for part in shutter(m, k, heavy)]
    for name, z, lift in (("hinge", 39.35, ON_RIBS + (1.1 if heavy else 0.8)), *((("brow", 42.6, ON_RIBS + 1.0),) if heavy else ())):
        parts += band("shutter_" + name, m, [(z, SHUTTERS[0][0] + (SHUTTERS[-1][1] - SHUTTERS[0][0]) * i / 16, lift) for i in range(17)], 0.62, 3.0)
    return parts


def guard(m, side):
    """What armour gives a gunner in the place of a door: a tub round the legs up to the gun's swing, on the apron, and a hood off the doorway's head."""
    parts = []
    gz = GUN[2]
    x0, x1, z0, z1, y0, y1 = 11.0, 18.6, gz - 4.6, gz + 4.6, -9.4, 0.7

    def p(x, y, z):
        return side * x, y, z

    c = 2.0
    way = [(x0, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0, z1)]
    long = [0.0]
    for (xa, za), (xb, zb) in zip(way, way[1:]):
        long.append(long[-1] + math.hypot(xb - xa, zb - za))
    us = [q / long[-1] for q in long]
    parts.append(panel("tub", lambda u, v: p(way[us.index(u)][0], y1 - (y1 - y0) * v, way[us.index(u)][1]), us, 4, m["paint"], rng, 0.7, p(13, -4, gz), m["steel"], tone=(0.88, 0.94)))
    parts.append(sweep("tub_rim", [p(max(x, x0 + 0.2), y1, z) for x, z in way], [(-0.65, -0.5), (0.65, -0.5), (0.65, 0.35), (-0.65, 0.35)], m["iron"], edge=0))
    parts.append(rivets("tub_bolts", [(p(x1, y, z), (side, 0, 0)) for y in (-1.2, -4.3, -7.6) for z in (z0 + c + 0.8, z1 - c - 0.8)], m["steel"], 0.5, 0.42, 6))
    # The hood: a roof plate sloping out from under the rolled curtain, two cheeks down to where the gun swings.
    h0, h1, zz = (8.3, 9.6), (15.4, 7.2), (gz - 4.4, gz + 4.4)

    def brow(u, v):
        x, y = lerp((*h0, 0), (*h1, 0), min(1.0, v / 0.8))[:2]
        if v > 0.8:
            x, y = x + 0.5, y - 1.5
        return p(x, y, zz[0] + (zz[1] - zz[0]) * u)
    parts.append(panel("brow", brow, 3, (0, 0.4, 0.8, 1), m["paint"], rng, 0.7, p(9, 0, gz), m["steel"], tone=(0.90, 0.96)))
    for e, z in ((-1, zz[0] + 0.05), (1, zz[1] - 0.05)):
        parts.append(slab(f"brow_cheek{e}", [p(x, y, z + d) for d in (0.0, -e * 0.6) for x, y in ((8.6, 9.0), (15.2, 6.7), (15.7, 5.5), (11.0, 4.6), (9.6, 5.2))], m["steel"], 0))
        parts += [rivets(f"brow_bolts{e}", [(p(x, y, z), (0, 0, e)) for x, y in ((10.3, 6.2), (13.2, 6.3))], m["steel"], 0.5, 0.42, 6)]
        way = along([p(8.6, 9.75, z - e * 1.2), p(15.3, 7.45, z - e * 1.2)], [(side * 0.33, 0.94, 0)] * 2, (0, 0, 1))
        parts += [hoop(f"brow_strap{e}", way, m["iron"], closed=False, scale=0.62), rivets(f"brow_rivets{e}", hoop_rivets(way, closed=False, scale=0.62, pitch=2.4), m["iron"])]
    return parts


def box_shell(m, side, r, thick, zs, ends, tone):
    """A plate bent round the outside of a battery's box, its inner face r over it, from x = ends[0] over the lid to ends[1] under the floor."""
    way = round_box(side, r + thick, *ends)
    far = [0.0]
    for (xa, ya, _), (xb, yb, _) in zip(way, way[1:]):
        far.append(far[-1] + math.hypot(xb - xa, yb - ya))
    down = [f / far[-1] for f in far]

    def at(u, v):
        px, py, _ = way[down.index(v)]
        return px, py, zs[0] + (zs[1] - zs[0]) * u
    return panel(f"box_shell{side}", at, 2, down, m["paint"], rng, thick, (side * BOX[0], BOX[1], sum(zs) / 2), m["steel"], tone=tone)


def scrap(m):
    """Scrap plates: a few whole sheets under straps where it is hit first: the gallery's sides, the doorways' lower halves (the front
    ones apart, as a gun may stand there), the batteries on the sills."""
    parts = []
    for side in (-1, 1):
        parts += half_door(m, 4, side)
        a0, a1 = (19.5, 48.0) if side > 0 else (160.5, 132.0)
        parts.append(panel(f"bow_sheet{side}", lambda u, v, a0=a0, a1=a1: HULL.at(39.0 + 5.1 * v, a0 + (a1 - a0) * u, ON_RIBS + 0.7), 4, 3, m["paint"], rng, 0.7, (0, -2, 38), m["steel"],
                           tone=(0.86, 0.93)))
        parts += band(f"bow_strap{side}", m, [(z, (a0 + a1) / 2, h) for z, h in over(HOOPS[0], BOW_HOOP, ON_RIBS + 0.7)], pitch=2.2)
        parts.append(box_shell(m, side, BUCKLE, 0.7, (BOX[2] - 4.6, BOX[2] + 4.6), (11.9, 11.9), (0.84, 0.90)))
        for k, z in enumerate(STRAP_Z):
            # Its ends come down on the box's own straps.
            near = round_box(side, 0.75, 10.7, 10.7)
            way = [near[0], *round_box(side, BUCKLE + 0.7, 11.7, 11.7), near[-1]]
            way = along([(px, py, z) for px, py, _ in way], [n for _, _, n in way], (0, 0, 1))
            parts += [hoop(f"shell_strap{side}{k}", way, m["iron"], closed=False, scale=0.62, under=True),
                      rivets(f"shell_rivets{side}{k}", hoop_rivets(way, closed=False, scale=0.62), m["iron"])]
    return parts


# The barrel's closed bays that get a second skin on their sides, and how far down and up it goes.
BAYS, BAY_YS = (0, 2, 5), (-3.4, 6.5)


def armour_plates(m):
    """Armor plates: doors in the doorways, shutters propped over the gallery, a second skin bolted on between the hoops."""
    parts = []
    for side in (-1, 1):
        parts += door(m, 4, side)
        for i in BAYS:
            zs = (HOOPS[i + 1] + 1.9, HOOPS[i] - 1.9)
            parts += [leaf(f"skin{i}{side}", m, zs, BAY_YS, side, 0.15, 0.85), leaf_bolts(f"skin_bolts{i}{side}", m, zs, BAY_YS, side, 1.0)]
    return parts + shutters(m)


def heavy(m):
    """Heavy plating: everything closed. Slabs that stand over the hoops' backs, slits for windows, a shell on the bow, belts round the rings, caps on
    the hood and plates round the batteries' boxes."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        parts += door(m, 4, side, True)
        for i in (*BAYS, 3):
            zs, ys = (HOOPS[i + 1] + 0.95, HOOPS[i] - 0.95), (BAY_YS[0], 4.0 if i == 3 else BAY_YS[1])
            parts += [leaf(f"slab{i}{side}", m, zs, ys, side, 0.65, 1.3), leaf_bolts(f"slab_bolts{i}{side}", m, zs, ys, side, 1.95, 1.3)]
        # The belts, all round but where the barrel is.
        for k in range(6):
            a0 = -135 + 45 * k

            def belt(u, v, a0=a0):
                c = 1.4 * max(0.0, 1 - min(v, 1 - v) * 5)
                return rp(side, 20.3 - 0.25 * max(0.0, 1 - min(v, 1 - v) * 5), 12.2 - 6.6 * v, a0 + 0.8 + c * 3 + (43.4 - c * 6) * u)
            add(panel(f"belt{side}{k}", belt, 4, (0, 0.2, 0.8, 1), m["paint"], rng, 0.95, (side * RING_X, 9, RING_Z), m["steel"], tone=(0.86, 0.93)))
            spots = [(a0 + 45 * t, y) for t in (0.13, 0.5, 0.87) for y in (10.5, 7.3)]
            add(rivets(f"belt_bolts{side}{k}", [(rp(side, 20.3, y, a), rn(side, a)) for a, y in spots], m["steel"], 0.5, 0.42, 6))
        # Between the barrel's hoops, and clear of the hinge on the one behind.
        add(box_shell(m, side, BUCKLE, 1.1, (BOX[2] - 5.45, BOX[2] + 5.45), (11.4, 10.9), (0.84, 0.90)))
        add(rivets(f"box_shell_bolts{side}", [((side * (BOX[0] + BOX_HALF[0] + BUCKLE + 1.1), BOX[1] + dy, BOX[2] + dz), (side, 0, 0)) for dz in (-4.4, 4.4) for dy in (-1.1, 1.1)],
                   m["steel"], 0.5, 0.42, 6))
        for e in (-1, 1):
            way = [(px, py) for px, py, _ in round_box(side, BUCKLE + 0.5, 11.4, 10.3)]
            add(slab(f"box_cheek{side}{e}", [(px, py, BOX[2] + e * d) for px, py in way for d in (5.1, 5.35)], m["steel"], 0))
    parts += shutters(m, True)
    # The bow: slabs under the gallery, a shell over the dome round the lamp's collar, two bars before the lamp.
    for k, (a0, a1) in enumerate(((166, 230), (238, 302), (310, 374))):
        add(panel(f"chin{k}", lambda u, v, a0=a0, a1=a1: HULL.at(39.9 + 3.3 * v, a0 + (a1 - a0) * u, 1.6), 6, 2, m["paint"], rng, 1.0, (0, -2, 38), m["steel"], tone=(0.84, 0.90)))
    rows = [[HULL.at(z, 360 * i / 32, 1.2) for i in range(32)] for z in (46.7, 47.6, 48.5, 49.3)]
    add(painted(fk.lined(fk.grid("bow_shell", rows, m["paint"], 0.9, closed=True, outward=(0, -3.5, 40)), m["steel"], m["steel"]), (0.88, 0.92)))
    add(rivets("bow_shell_bolts", [(HULL.at(47.7, a, 1.2), HULL.normal(47.7, a)) for a in range(15, 375, 30)], m["steel"], 0.5, 0.42, 6))
    c, way = V(SNOUT), V(SNOUT_WAY).normalized()
    for y in (-1.5, 1.5):
        add(bar(f"lamp_bar{y}", tuple(c + way * 1.95 + V((-4.4, y, 0))), tuple(c + way * 1.95 + V((4.4, y, 0))), 0.55, 0.6, m["iron"], edge=0))
    # The roof: between the shoulders ahead and behind, between the rolled curtains over the front doorways.
    for i in (0, 1, 5):
        z0, z1 = HOOPS[i + 1] + 1.8, HOOPS[i] - 1.8

        def top(u, v, i=i, z0=z0, z1=z1):
            z = z0 + (z1 - z0) * u
            a = 72 if i == 1 else angle(HULL, z, shoulder(z) + 0.9, 1)
            return HULL.at(z, a + (180 - 2 * a) * v, 1.15)
        add(panel(f"roof_slab{i}", top, 2, 6, m["paint"], rng, 0.8, (0, 0, (z0 + z1) / 2), m["steel"], tone=(0.90, 0.96)))
        add(rivets(f"roof_bolts{i}", [(top(u, v), HULL.normal(z0 + (z1 - z0) * u, 90)) for u in (0.14, 0.86) for v in (0.1, 0.5, 0.9)], m["steel"], 0.5, 0.42, 6))
    # The hood: a cap over each of its plates, the middle one on the hatch between its hinges and its clasps; three bars before either of its ends.
    for i, (z0, z1, a, lift) in enumerate(((3.8, 8.7, 14, 1.05), (HATCH[0] + 1.6, HATCH[1] - 2.1, 60, 1.6), (-16.8, -11.8, 14, 1.05))):
        add(panel(f"cap{i}", lambda u, v, z0=z0, z1=z1, a=a, lift=lift: HOOD.at(z0 + (z1 - z0) * u, a + (180 - 2 * a) * v, lift), 2, 10 if a < 60 else 5, m["paint"], rng, 0.8,
                  (0, 12, (z0 + z1) / 2), m["steel"], tone=(0.90, 0.96)))
        add(rivets(f"cap_bolts{i}", [(HOOD.at(z0 + (z1 - z0) * u, b, lift), HOOD.normal(z0 + (z1 - z0) * u, b)) for u in (0.18, 0.82) for b in ((30, 62, 118, 150) if a < 60 else (75, 105))],
                   m["steel"], 0.5, 0.42, 6))
    for name, z, way in (("mouth", 11.2, -1), ("tail", -19.2, 1)):
        for x, y in ((-3.1, 18.0), (0.0, 18.7), (3.1, 18.0)):
            add(girder(f"{name}_bar{x}", [((x, 9.8, z), 1.3, 1.0), ((x, y, z + 0.2 * way), 1.3, 1.0)], (1, 0, 0), (0, 0, 1), m["iron"], 0.25))
    return parts


# --- the rotors ---------------------------------------------------------------------------------------------------------------------------

def build_rotor(m, turn, reach):
    """A rotor about its hub: five broad blades on a boss. turn 1 is the left one, which goes from ahead (+z) towards the left (+x); -1 its mirror
    image. A blade's thick rounded edge goes ahead and stands higher, the thin one trails."""
    parts = [revolve("boss", (0, -1.7, 0), (0, 1, 0), [(0, 1.4), (0.3, 2.6), (2.4, 2.9), (3.1, 2.3), (3.6, 1.6)], m["iron"], 14)]
    section = ((0.40, -0.30), (0.46, 0.02), (0.38, 0.34), (0.08, 0.40), (-0.54, 0.08), (-0.54, -0.06), (0.10, -0.26))
    for i in range(5):
        a = math.tau * i / 5
        rows = [[] for _ in section]
        for r, chord, pitch in ((2.2, 3.0, 36), (4.6, 5.2, 30), (reach * 0.72, 6.4, 22), (reach, 5.6, 17)):
            p = math.radians(pitch)
            for row, (c, t) in zip(rows, section):
                c, t = c * chord, t * (1.35 - 0.5 * r / reach)
                ahead, y = c * math.cos(p) - t * math.sin(p), c * math.sin(p) + t * math.cos(p)
                row.append((r * math.cos(a) + turn * ahead * math.sin(a), y, r * math.sin(a) - turn * ahead * math.cos(a)))
        rows.append(rows[0])
        parts.append(shade(fk._ring_solid(f"blade{i}", rows, m["steel"], False, 0), rng.uniform(0.92, 1.05)))
    return parts


def standing(p):
    """Where water stands on the paint (0 to 1): over the rails under the plates, on the roof along the hood's foot, on the rings' lower hoops."""
    x, y, z = abs(p[0]), p[1], p[2]
    if x > 11.5 and z > -36:
        return max(0.0, 1 - (y - RING_FOOT - 2.6) / 1.6)
    foot = max(0.0, 1 - abs(x - 7.6) / 2.2) if y > 7 and -20 < z < 11 and x > 5 else 0.0
    rail = max(0.0, 1 - abs(y - sill(z) - 0.6) / 2.4) if -44 < z < 45 else 0.0
    return max(foot, rail)


# --- the whole ----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    barrel(m, add)
    bow(m, add)
    for side in (-1, 1):
        ring(m, add, side)
    beam(m, add)
    hood(m, add)
    crew(m, add)
    boxes(m, add)
    charging(m, add)
    feet(m, add)
    tail(m, add)
    return parts


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepFireflyRings"
    m = look.materials()
    m["rope"] = tiled_material("Rope", "Tiling_Cloth_diffuse.dds", 6, "Tiling_Cloth_normal.dds", tint=(0.40, 0.40, 0.41))
    m["cable"] = tiled_material("Cable", "rope.png", 0.9, own=True, rough=0.9, tint=(0.15, 0.143, 0.138))
    m["label"] = tiled_material("Label", "Scratch_C_82.dds", 5, tint=(0.475, 0.42, 0.315))
    used, made = [], []

    def write(name, parts, file, dirt=None, angle=50):
        ob = join(name, parts, angle=angle)
        # The body shades what is on it, the other parts don't: the stages of armour, the loads and the guns lie in one another's places.
        for other in made[1:]:
            other.hide_render = True
        bake_vertex_ao(ob, 32)
        for other in made[1:]:
            other.hide_render = False
        made.append(ob)
        used.extend(look.export(ob, prefix, os.path.join(OUT_DIR, file), dirt))
        print(f"{file}: {triangles(ob)} triangles")
        return ob

    parts = build_body(m)
    if "--count" in sys.argv:
        count(parts)
    body = write("body", parts, "madbeep_firefly_body.mesh", look.weather(GROUND_Y, standing))
    rotors = [write(name, build_rotor(m, turn, reach), f"madbeep_firefly_{name}.mesh") for name, turn, reach in (
        ("rotor", 1, BLADES), ("rotor_right", -1, BLADES), ("rotor_long", 1, LONG_BLADES), ("rotor_long_right", -1, LONG_BLADES))]
    if PICTURE:
        picture([body], PICTURE, [placed(rotor, (side * RING_X, ROTOR_Y, RING_Z)) for rotor, side in zip(rotors, (1, -1))])
    dirt = look.weather(GROUND_Y)
    for side, name in ((1, "left"), (-1, "right")):
        write("turret_" + name, door_gun(m, side), f"madbeep_firefly_turret_{name}.mesh", dirt)
    for name, (front, back, reach, things) in LOADS.items():
        write(name, load(m, name, front, back, reach, things) + (hold(m) if name == "cargo_aft" else []), f"madbeep_firefly_{name}.mesh", dirt, 65)
    # The front doorways' armour is apart: a gunner there has a guard in the place of the stage's own door.
    for stage, make in (("scrap", scrap), ("plates", armour_plates), ("heavy", heavy)):
        write("armour_" + stage, make(m), f"madbeep_firefly_armour_{stage}.mesh", dirt)
        for side, name in ((1, "left"), (-1, "right")):
            write(f"armour_{stage}_{name}", half_door(m, 1, side) if stage == "scrap" else door(m, 1, side, stage == "heavy"), f"madbeep_firefly_armour_{stage}_{name}.mesh", dirt)
    for side, name in ((1, "left"), (-1, "right")):
        write("armour_guard_" + name, guard(m, side), f"madbeep_firefly_armour_guard_{name}.mesh", dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_firefly_rings.material"), prefix, used, OUT_DIR)


def count(parts):
    """Prints how many triangles each kind of part takes."""
    dg = bpy.context.evaluated_depsgraph_get()
    total = {}
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        key = ob.name.rstrip("0123456789.-_")
        total[key] = total.get(key, 0) + sum(len(p.vertices) - 2 for p in me.polygons)
    print("COUNT " + ", ".join(f"{k} {v}" for k, v in sorted(total.items(), key=lambda kv: -kv[1])))


main()
