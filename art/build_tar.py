"""Builds the Tar in Blender (headless): a hives' cargo boat. A broad belly of tarred skin drawn over a few ribs and laced to a stem, its bow pulled up into
one crooked horn with the lantern on its end; one long open hold with a floor for two loads, one behind the other; behind it a short hood of pale hide over a
bent bough and a crossed pair, and the helmsman on a raised floor in the stern. The motor one buys stands in the open on a cradle that turns on a stump behind
them, its long tail bound to a bough.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_tar.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_tar_body.mesh and madbeep_tar_tail.mesh (the cradle with its shaft and tiller, its origin at PIVOT); madbeep_tar_stores_bow.mesh and
_stores_waist.mesh, what of its own stores stands in a bay as long as that is empty; what a bay takes, each made round its own middle: madbeep_tar_seats.mesh
(two thwarts for four) and madbeep_tar_cargo.mesh (a load under a net); madbeep_tar_armour_scrap.mesh; and madbeep_tar_body.material.

Units are the game's (10 to a metre; x across, +x the left, y up, z forward, the origin in the middle of the physics box, 28 by 9 by 94). The water is at
y -0.5, the floor at FLOOR. Whoever sits has their feet on it and the seat's top 4.5 over it. HELM, THWART_Z, PIVOT, MOTOR, SCREW, LAMP and GRAPNEL are Tar.cs's
too, as are the places of the bays and of those who sit on their thwarts.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nestkit as K  # noqa: E402
from blendkit import B, PICTURE, picture, reset, write_tiled_materials  # noqa: E402
from nestkit import *  # noqa: E402,F403
from tar_cradle import (Cast, Ribs, Skin, binding, board, bough, cord, curve, cut_down, drape, framed, goods, hold, leaning, net, painted, patch, shape,  # noqa: E402
                        shield, sling, stays, through)

OUT = sys.argv[sys.argv.index("--") + 1:][1]
V = Vector
FLOOR = 0.6
DECK = 3.2                                  # the helmsman's floor: high enough that they look over the crew and through the hood
HELM, THWART_Z, SEAT_X = (0.0, DECK, -34.2), -20.6, 4.5
PIVOT, MOTOR, SCREW = (0.0, 8.4, -44.0), (0.0, 10.7, -42.5), (0.0, -3.1, -66.0)
LAMP = (-0.9, 17.4, 45.7)
GRAPNEL = (-11.5, 8.0, 27.6)

# --- the hull -----------------------------------------------------------------------------------------------------------------------------------
# From stern to bow: half its width, its bottom, the top of the closed cocoon (the rail lies about 2 lower), each as it is on a rib.
WIDE = curve([(-47, 5.4), (-42, 8.8), (-35, 11.8), (-25, 13.4), (-8, 13.9), (6, 13.7), (16, 12.9), (23.5, 10.8), (28.5, 7.9), (33, 5.0), (37, 2.8)], 2.4)
KEEL = curve([(-48, 3.0), (-43, -0.8), (-35, -3.6), (-25, -4.3), (0, -4.35), (12, -4.1), (19.5, -3.2), (25.2, -1.4), (30, 1.4), (33.8, 4.6), (37.4, 8.8)], 2.4)
TOP = curve([(-47, 5.4), (-38, 5.8), (-28, 7.9), (-14, 7.5), (0, 6.9), (9, 7.3), (17, 8.5), (24, 10.3), (31, 12.4), (39, 14.4)], 2.4)
# A rib that holds the skin hard, and between two of those one that only creases it.
RIBS = Ribs((-48.0, 0.6), (-37.8, 0.8), (-27.5, 1.0), (-16.5, 1.0), (-7.0, 0.45), (3.0, 1.0), (13.4, 0.5), (22.6, 1.0), (29.2, 0.95), (34.8, 0.9), (40.0, 0.4))
STERN, BOW_END = -37.4, 30.0                # the hold's ends


def wide(z):
    return WIDE(z) - np.interp(z, (16, 26), (1.25, 1.9)) * RIBS.sag(z)


def edge(z, side):
    """How far out the hold's edge lies there."""
    t = np.clip(np.abs((np.asarray(z, float) - (STERN + BOW_END) / 2) / ((BOW_END - STERN) / 2)), 0, 1)
    return side * (wide(z) * 0.855 * (1 - t ** 4.4) ** (1 / 4.4) + 0.22 * np.sin(np.asarray(z) * 0.31 + side))


def mouth_line():
    """The hold's edge from above, closed."""
    t = np.sin(np.linspace(-math.pi / 2, math.pi / 2, 60))
    z = (STERN + BOW_END) / 2 + (BOW_END - STERN) / 2 * t
    return [(float(edge(q, 1)), float(q)) for q in z] + [(float(edge(q, -1)), float(q)) for q in z[::-1][1:-1]]


def floor_at(z):
    return np.maximum(KEEL(z) + 1.2, FLOOR - 0.35)


# The horns, each as (path, how thick at its foot, at its tip), and the boughs in them that go on past the skin.
HORN = [(0, 6.2, 19), (0.2, 9.0, 28), (0.6, 12.5, 34.8), (1.9, 17.0, 37.7), (2.3, 21.2, 39.0)], 4.1, 1.7
QUARTER = [(5.4, 3.6, -33), (8.4, 6.2, -38.5), (9.6, 8.4, -41.6), (9.6, 10.4, -43.6)], 4.0, 1.7
SPRIT = [(2.2, 23.4, 40.4), (1.5, 24.5, 42.7), (-0.2, 24.5, 44.9), (-1.2, 23.9, 46.4)]
STAFF = [(10.0, 13.2, -45.2), (10.9, 16.0, -46.4)]


def tip(h, back=0.0):
    """The end of a horn, back from it along its last stretch, and the way it points."""
    a, b = V(h[0][-2]), V(h[0][-1])
    d = (b - a).normalized()
    return b - d * back, d


def hull_paint():
    """The tarred skin's years: worn pale over the ribs, dust on the rim and the horns, a salt line over the water with the wet under it."""
    slow, fine = K._waves(5, 9), K._waves(6, 2.6)

    def paint(P, N, finish):
        x, y, z = P.T
        into = np.stack([x, z - np.clip(z, STERN + 9, BOW_END - 9)], 1)
        into = into / np.maximum(np.linalg.norm(into, axis=1, keepdims=True), 1e-6)
        inside = np.clip(-3 * (N[:, 0] * into[:, 0] + N[:, 2] * into[:, 1]), 0, 1) * (y > 0) * (z > STERN - 2) * (z < BOW_END + 1.5)
        out = np.clip(N[:, 0] * np.sign(x) * 3 + 0.4, 0, 1)
        mix = lambda c, k, tone: c * (1 + np.clip(k, 0, 1)[:, None] * (np.array(tone) - 1))
        c = np.ones((len(P), 3))
        rib = RIBS.crest(leaning(z, y), 0.62) * np.clip(0.7 + 0.5 * slow(P), 0.15, 1) * np.clip((y - 0.2) / 1.2, 0, 1) * np.clip((TOP(z) + 1.5 - y) / 3, 0, 1)
        c = mix(c, rib * out, (2.4, 2.06, 1.78))
        c = mix(c, np.clip((N[:, 1] - 0.45) / 0.4, 0, 1) * np.clip((y - 2.6) / 1.2, 0, 1) * np.clip(0.75 + 0.35 * slow(P), 0.25, 1), (2.2, 2.06, 1.88))
        t = y - 0.45 - 0.22 * fine(P) - 0.2 * slow(P)
        c = mix(c, np.exp(-(t / 0.26) ** 2) * out, (3.0, 2.95, 2.8))
        c = mix(c, np.clip(-t / 0.5, 0, 1) * out, (0.72, 0.72, 0.74))
        # The lining is pale from the rim down; what of the tarred skin rolls in over it is as pale, so that no edge shows between them.
        return np.minimum(mix(c, inside, (2.9, 2.75, 2.5)), (3.2, 3.05, 2.8)) if finish == "soot" else mix(np.ones((len(P), 3)), np.clip(1 - (TOP(z) - 3.7 - y) / 1.7, 0, 1), (0.72, 0.72, 0.72))
    return paint


def build_hull(m):
    zs = [-47.0 + 0.8 * i for i in range(108)]
    lumps = [shape([(z, float(wide(z)), float(KEEL(z) + 0.4 * RIBS.sag(z)), float(TOP(z) - 1.3 * RIBS.sag(z)), float(np.interp(z, (12, 28, 36), (2.45, 1.95, 1.62)))) for z in zs if z <= 36]),
             *(horn(*h) for h in (HORN, QUARTER)),
             horn([(0, 1.5, PIVOT[2]), (0, PIVOT[1] - 1.5, PIVOT[2])], 3.6, 2.2)]              # the motor's stump
    well = hold(mouth_line(), 4.6, floor_at, lip=2.6, mat="inner", in_=0.1)
    # The rim behind the helmsman lies low, so that the motor's cradle swings over it.
    room = lambda P: 0.85 * (P[:, 1] - 7.3 - 0.3 * np.maximum(np.abs(P[:, 0]) - 4.8, 0) ** 2 - 0.9 * np.maximum(-40.2 - P[:, 2], 0) ** 2 - 0.5 * np.maximum(P[:, 2] + 33, 0) ** 2)
    with painted(hull_paint(), 0.4), cut_down(room):
        return nest("hull", m, lumps, [well], pull=5.5, tris=10500, uneven=0.2)


# --- the hood -----------------------------------------------------------------------------------------------------------------------------------
# Its boughs' places along it, and its outline, corner by corner: (along, round from the ridge, to the right positive).
ARCH, CROSS = -25.2, -17.6
CORNERS = {"fl": (-9.8, -17.7), "fr": (-10.8, 17.9), "rr": (-28.6, 17.6), "rl": (-29.8, -17.3)}
EDGES = [[CORNERS["fl"], (-14.4, -13.4), (-16.6, -7.4), (-16.5, 0.0), (-17.0, 6.4), (-15.4, 12.8), CORNERS["fr"]],
         [CORNERS["fr"], (-16.6, 14.6), (-20.8, 12.8), (-25.2, 14.4), CORNERS["rr"]],
         [CORNERS["rr"], (-26.2, 12.6), (-25.9, 6.0), (-26.6, 0.0), (-26.1, -6.4), (-26.8, -12.4), CORNERS["rl"]],
         [CORNERS["rl"], (-25.8, -14.2), (-20.8, -12.4), (-16.0, -14.2), CORNERS["fl"]]]


def hood():
    line = [tuple(p) for e in EDGES for p in through(e, 7)[:-1]]
    return Skin(curve([(-33, 11.8), (-25.2, 12.5), (-21.2, 11.7), (-17, 12.6), (-9, 12.6)], 1.3), curve([(-33, 15.6), (-25.2, 16.6), (-21.2, 15.2), (-17, 17.8), (-9, 18.0)], 1.3),
                curve([(-34, 2.2), (-24, 2.0), (-17, 1.5), (-9, 1.45)], 2.0), (-9.4, -0.386), line, thick=0.75, lip=1.3, ribs=[(ARCH, 0.6), (CROSS, 0.6)])


class Boat(Cast):
    """The poured hull, as something to set the rest on."""

    def wall(self, z, y, side, deep=0.0):
        """The hold's inner side there, deep in it."""
        return self((0, y, z), (side, 0, 0), deep)

    def rail(self, z, side, up=0.0):
        """The top of the rail there."""
        return self((float(edge(z, side)) + side * 1.0, 24.0, z), (0, -1, 0)) + V((0, up, 0))


def build_body(m, hull, wood):
    """All that is always there but the motor's cradle: the hull with its ribs, floors and stem, the hood, people's places, the horns' boughs with what hangs from
    them, and the stores out of the bays' way."""
    parts, wall, rail = list(hull), wood.wall, wood.rail
    # The ribs, bare inside the hold, their heads coming out of the peaks they have drawn the rail up to.
    for i, (z, r0) in enumerate(((-7.0, 0.72), (3.0, 1.05), (13.4, 0.72), (23.4, 1.0))):
        for s in (-1, 1):
            low, mid = wall(z, 0.9, s, -0.2), wall(z, 2.8, s, -0.35)
            r = rail(z, s)
            top = r + (V((s * 0.6, 1.9 * K._off(0.25), 0.03 * z)) if r0 > 0.9 else V((-s * 0.3, -0.25, 0)))
            parts += bough(f"rib{i}{s}", m, [low - V((s * 1.2, 0.9, 0)), low, mid, V((r.x - s * 0.55, r.y - 0.7, r.z)), top], r0, r0 * 0.64, 2, 6, wild=0.05, tone=1.15)
    # The floor, a mat of split boughs under each load and one for the crew, on sticks from side to side; the yoke between the two loads.
    for name, x, z0, z1 in (("aft", 7.6, -27.0, -18.4), ("waist", 9.7, -17.2, 2.0), ("fore", 8.2, 4.0, 23.2)):
        parts += deck(name, m, -x, x, z0, z1, FLOOR, "+z", wide=2.7, thick=0.7)
    parts += deck("stern", m, -7.6, 7.6, -37.4, -26.0, DECK, "+z", wide=2.9, thick=0.8)
    parts += bough("stern_sill", m, [wall(-26.4, 2.2, 1, 0.9), (4, DECK - 1.35, -26.2), (-4, DECK - 1.25, -26.5), wall(-26.4, 2.2, -1, 0.9)], 0.95, 0.85, 3)
    for i, (z, y) in enumerate(((-17.8, 0.42), (3.0, -0.1), (24.6, 0.1))):          # low where the feet of those on the thwarts come to them
        parts += bough(f"sill{i}", m, [wall(z, 0.7, 1, 0.8), (6, y + 0.1, z), (-6, y + 0.05, z), wall(z, 0.7, -1, 0.8)], 0.8, 0.7, 2, 6, wild=0.05)
    parts += bough("yoke", m, [wall(3.0, 3.6, 1, 1.2), (4.0, 3.4, 3.3), (-4.0, 3.3, 2.9), wall(3.0, 3.7, -1, 1.2)], 0.95, 0.8, 3)
    for s in (-1, 1):
        parts += binding(f"yoke_tie{s}", m, wall(3.0, 3.6, s, -1.3), (1, 0, 0), 1.05, 4)
    # The hood on its boughs: one bent over from rail to rail, two that cross at the front and go on.
    skin = hood()
    def smoked(P, N, _):
        """Dirt at the hem and down the corners, a rubbed line over each bough."""
        q, t, _ = skin._place(P)
        o, slow = -skin.outline(q, t), K._waves(9, 5)(P)
        dark = np.clip(1 - o / 2.6, 0, 1) * np.clip(0.6 + 0.5 * slow, 0, 1) * 0.75
        low = np.clip((11 - P[:, 1]) / 4, 0, 1) * 0.8
        rub = np.exp(-(np.minimum(np.abs(q - ARCH), np.abs(q - CROSS)) / 0.5) ** 2) * np.clip(0.6 + 0.6 * slow, 0, 1)
        return (1 - 0.42 * np.maximum(dark, low) + 0.22 * rub)[:, None] * np.array(((1.0, 1.0, 1.0),))
    with painted(smoked):
        cloth = skin.pour("hood", m, 4600, "hood", "hoodin", uneven=0.2)
    parts += cloth
    cloth = Cast(cloth)
    l, r = (rail(ARCH, s) for s in (1, -1))
    parts += bough("arch", m, [wall(ARCH, 2.0, 1, -0.2), l + V((-0.4, -0.6, 0)), *(skin.at(ARCH, s, -1.25) for s in (-15.2, -11, -6, 0, 6, 11, 15.2)), r + V((0.4, -0.6, 0)), wall(ARCH, 2.0, -1, -0.2)], 1.15, 0.95, 2)
    apex, cross = skin.at(CROSS + 0.4, 0, 0.7), []
    for i, s in enumerate((1, -1)):
        q = CROSS - 0.7 + 0.8 * i
        arch = [skin.at(q, -s * u, -1.2) for u in (15.4, 11.5, 8.0, 5.4)]
        over = apex + V((s * 0.2, 0, 1.2 * i - 0.6))
        z = -16.4 + 0.8 * i
        cross += bough(f"fore{i}", m, [wall(z, 2.0, s, -0.2), rail(z, s) + V((-s * 0.4, -0.6, 0)), *arch, over, over + (over - arch[-1]).normalized() * (4.6 - 1.2 * i)], 1.25, 0.6, 2, wild=0.05)
    parts += cross + binding("fore_tie", m, apex + V((0, 0.05, 0)), (0, 1, 0.3), 1.45, 3, 0.5, up=(0, 0, 1), on=Cast(cross))
    x = Mould("stays")
    for i, c in enumerate(CORNERS.values()):
        side, aft = math.copysign(1, -c[1]), 1 if c[0] > -20 else -1
        neck, end = skin.finger(c, 2.4), skin.finger(c, 0.9)
        out = (skin.finger(c, 1.5, 1.0) - skin.finger(c, 1.5)).normalized()
        foot = rail(end.z + 2.6 * aft, side)
        parts += bough(f"peg{i}", m, [foot + V((-side * 0.2, -1.2, 0)), foot, foot + V((side * 0.1, 1.5, aft * 0.7))], 0.6, 0.45, 2, 6, wild=0.02)
        x.pipe([skin.finger(c, 1.6) + out * 1.05, end + out * 0.7, foot + V((0, 0.85, aft * 0.2))], 0.22, m["rope"], 5, tones=[0.7, 0.7])
        parts += binding(f"peg_tie{i}", m, foot + V((0, 0.8, aft * 0.3)), (0, 1, 0.3 * aft), 0.62, 2, 0.4, sides=7)
        parts += binding(f"corner_tie{i}", m, skin.finger(c, 1.9), end - neck, 0.85, 2, 0.42, squash=1.3, up=out, on=cloth)
    for e in EDGES[0], EDGES[2]:
        for t in skin.hem([p for p in through(e, 7) if abs(p[1]) < 14.4], 1.25, 0.42):
            cord(x, t, 0.085, m["rope"], 0.95, 4)
    parts.append(x.done())
    # The boughs in the horns come out of them, the skin bound round each; the lantern and the grapnel hang from their ends.
    for name, h, on_, r0, r1, back in (("sprit", HORN, SPRIT, 1.35, 0.6, 5), ("staff", QUARTER, STAFF, 1.2, 0.55, 2.4)):
        e, d = tip(h)
        parts += bough(name, m, [tip(h, back)[0], e, *on_], r0, r1) + binding(f"{name}_tie", m, e - d * 0.7, d, h[2] + 0.3, 4, 0.6, on=wood)
    # The grapnel's yard, a bough right across the bow and out over the rail.
    over, end = rail(26.6, -1, 0.5), V((-12.1, 11.2, 27.7))
    yard = bough("yard", m, [wall(25.4, 6.6, 1, 0.9), (3.0, 7.6, 25.6), (-3.0, 8.9, 26.1), over, end], 1.0, 0.72, 3)
    parts += yard + binding("yard_tie", m, over + V((0.5, 0, 0)), end - over, 1.15, 4, 0.5, on=Cast(yard + hull))
    parts += binding("yard_end", m, V((GRAPNEL[0], 11.0, GRAPNEL[2])), end - over, 0.85, 3, 0.4, on=Cast(yard))
    x = Mould("lines")
    e, g = V(LAMP) + V((0, 2.9, 0)), V(GRAPNEL)
    x.pipe([(e.x, 24.1, e.z), e], 0.16, m["rope"], 5, tones=[0.7, 0.7])
    x.pipe([g - V((0, 0.5, 0)), g + V((0, 3.0, 0))], 0.2, m["rope"], 5, tones=[0.7, 0.7])
    parts.append(x.done())
    parts += graft("lantern", m, "lantern", tuple(e), size=1.1)
    # People's places, sacks on boughs: the helmsman's, and two under the hood.
    x0, y0, z0 = HELM
    parts += goods("helm_sack", m, (x0, y0 - 0.1, z0 + 1.8), (6.4, 4.65, 5.6), 0, mat=m["hide"], seed=31) + goods("helm_roll", m, (x0, y0 + 6.3, z0 - 1.55), (6.0, 2.5, 1.8), 0, mat=m["hide"], seed=32)
    for s in (-1, 1):
        parts += bough(f"helm_post{s}", m, [(s * 2.5, y0 - 0.3, z0 - 1.5), (s * 2.55, y0 + 4.5, z0 - 1.7), (s * 2.45, y0 + 9.6, z0 - 2.2)], 0.6, 0.42, 2, 6, wild=0.03)
    z0 = THWART_Z
    for i, dz in enumerate((0.0, 3.3)):
        parts += bough(f"thwart{i}", m, [wall(z0 + dz, 3.1, 1, 0.9), (4, 2.95, z0 + dz + 0.1), (-4, 3.0, z0 + dz - 0.1), wall(z0 + dz, 3.1, -1, 0.9)], 0.95, 0.85, 3)
    for i, u in enumerate((7.5, 0.1, -7.5)):
        parts += bough(f"back_post{i}", m, [(u, FLOOR - 0.4, z0 - 1.6), (u * 1.01, 4.6, z0 - 1.7), (u * 0.99, 9.2, z0 - 2.0)], 0.62, 0.45, 2, 6, wild=0.03)
    parts += bough("back", m, [(8.6, 8.0, z0 - 1.95), (4, 8.35, z0 - 2.0), (-4, 8.2, z0 - 1.9), (-8.6, 8.1, z0 - 2.0)], 0.6, 0.5, 3, 6)
    for s in (-1, 1):
        parts += goods(f"cushion{s}", m, (s * SEAT_X, 3.75, z0 + 1.7), (5.8, 1.4, 5.6), 0, mat=m["hide"], seed=33 + s) + goods(f"back_roll{s}", m, (s * 3.9, 6.0, z0 - 1.55), (5.6, 2.5, 1.6), 0, mat=m["hide"], seed=36 + s)
    # Its own stores: jars in the nook under the horn and beside the helmsman, and a net of bundles outside the starboard quarter (build_stores has the rest).
    big = m["other"]
    parts += jar("big0", m, (3.0, FLOOR - 0.1, 26.4), 1.45, big) + jar("big1", m, (-2.0, FLOOR - 0.1, 26.0), 1.1, m["jar"])
    parts += jar("aft0", m, (6.4, DECK, -28.6), 1.0, big) + goods("aft1", m, (-6.2, DECK, -29.0), (5.0, 2.8, 3.2), 78, seed=11)
    load = goods("net0", m, (-11.2, 2.7, -41.4), (4.6, 3.2, 3.2), 74, seed=21) + goods("net1", m, (-12.0, 2.4, -36.8), (4.8, 3.5, 3.2), 95, mat=m["hide"], seed=22)
    parts += load
    parts += net("net", m, Cast(load + hull), -1, [-44.2, -42.4, -40.4, -38.8, -36.8, -34.6], (5.7, 1.4), across=(4.8, 3.7, 2.6))
    # A piece sewn on where it was holed, and the tank's neck in the stern's skin with a hose to the motor.
    parts += patch("patch0", m, wood, (-24, 2.7, -1.6), (1, 0.05, 0), (7.6, 4.2), m["hoodin"], seed=4) + patch("patch1", m, wood, (24, 2.4, 12.6), (-1, 0.05, 0), (6.0, 3.6), m["hoodin"], seed=9)
    x, f = Mould("filler"), wood((-5.4, 20, -40.6), (0, -1, 0))
    for rings, mat, tones in (([(0, 1.5), (0.7, 1.35), (0.9, 0.95), (1.5, 0.95)], "iron", [0.3, 0.42, 0.3, 0.32]), ([(1.3, 1.02), (1.7, 1.16), (2.1, 1.02), (2.35, 0.5)], "hide", [0.7, 0.95, 1.05, 1.1]),
                              ([(1.42, 1.1), (1.58, 1.26), (1.74, 1.14)], "rope", [0.5, 0.8, 0.5])):
        x.turned(f - V((0, 0.5, 0)), (-0.12, 1, 0), rings, m[mat], 10, (False, mat == "hide"), tones=tones)
    x.pipe([f + V((0.7, 0.7, -0.2)), f + V((2.0, 1.0, -0.8)), f + V((3.0, 0.7, -2.2)), (-1.6, PIVOT[1] - 0.9, PIVOT[2] + 0.6)], 0.24, m["rubber"], 6)
    parts.append(x.done())
    # The stem: a bough bent from under the keel up into the horn's binding, the skin laced to it.
    lean_x = lambda y: float(np.interp(y, (8, 12.5, 17, 21.2), (0, 0.6, 1.9, 2.3)))
    ahead = lambda y, dx=0.0, deep=0.0: wood((lean_x(y) + dx, y, 60), (0, 0, -1), deep)
    ys = [1.0, 4.2, 7.4, 10.6, 14.0, 17.4, 19.6]
    parts += bough("stem", m, [wood((0, -20, z), (0, 1, 0), 0.35) for z in (17.0, 21.5, 26.0)] + [ahead(y, 0, 0.12 + 0.25 * (y > 18)) for y in ys], 0.85, 0.62, 3, 7, wild=0.05, tone=1.2)
    x = Mould("lacing")
    for i, y in enumerate(np.arange(0.4, 17.0, 1.75)):
        s, y = 1 if i % 2 else -1, y + K.RNG.uniform(-0.2, 0.2)
        cord(x, [ahead(y - 0.75, -s * 1.45, 0.15), ahead(y - 0.45, -s * 0.95, -0.1), ahead(y - 0.2, -s * 0.5) + V((0, 0, 0.75)), ahead(y + 0.2, s * 0.5) + V((0, 0, 0.75)), ahead(y + 0.45, s * 0.95, -0.1), ahead(y + 0.75, s * 1.45, 0.15)], 0.11, m["rope"], 0.6)
    parts.append(x.done())
    # Lines from the horn's nape down to the rail.
    spine = [tuple(wood(V(p) + V((0, 1.0, -9.0)), (0, -0.1, 1), 0.4)) for p in ((0.8, 14.2, 35.2), (1.9, 17.4, 37.6), (2.2, 19.9, 38.4))]
    parts += stays("harp_l", m, spine, [rail(z, 1) for z in (27.4, 24.8, 21.6)], 4, 2) + stays("harp_r", m, spine[:2], [rail(z, -1) for z in (24.0, 21.2)], 3, 2)
    return parts


def build_stores(m, wood):
    """What of its own stores stands along the ribs in each bay's room, as long as the bay is empty."""
    big, clay, room = m["other"], m["jar"], {"bow": [], "waist": []}
    for i, (bay, z, k, mat) in enumerate((("bow", 17.6, 0.95, big), ("bow", 9.8, 1.05, clay), ("bow", 6.4, 0.75, big), ("waist", -11.6, 0.95, clay))):
        room[bay] += jar(f"side{i}", m, (wood.wall(z, 1.6, 1).x - 2.1 * k, FLOOR, z), k, mat)
    for i, (bay, s, z, l) in enumerate((("waist", 1, -1.6, 5.6), ("bow", -1, 8.4, 6.0), ("waist", -1, -11.6, 5.0))):
        room[bay] += goods(f"side_goods{i}", m, (wood.wall(z, 1.6, s).x - s * 1.5, FLOOR, z), (l, 2.3, 2.6), 90, mat=m["hide"] if i == 1 else None, seed=i + 5)
    room["bow"] += jar("nook_jar", m, (6.0, FLOOR, 22.0), 0.8, clay) + goods("nook", m, (-5.6, FLOOR, 23.0), (4.2, 2.4, 2.8), 60, seed=3)
    return room


# --- what a bay takes, made round its middle, for either of them ----------------------------------------------------------------------------------

def build_thwarts(m):
    """Two thwarts for two each: a hide slung over two bars that stand on posts of their own; the hind posts go on up and carry a pole to lean on."""
    parts, y = [], FLOOR + 3.5
    for i, (z, end, post) in enumerate(((-5.5, 8.7, 7.5), (2.5, 7.9, 7.1))):
        bars, wood = [(y, z + 0.15), (y + 0.05, z + 3.35)], []
        for k, (h, w) in enumerate(bars):
            wood += bough(f"bar{i}{k}", m, [(end, h - 0.08, w - 0.1), (3, h, w + 0.08), (-3, h - 0.04, w - 0.08), (-end, h, w + 0.1)], 0.84, 0.74, 3, wild=0.05)
        for j, x in enumerate((post, 0.1, -post)):
            wood += bough(f"hind{i}{j}", m, [(x, FLOOR - 0.3, z - 1.0), (x * 1.01, y, z - 1.12), (x * 0.99, 9.3 + 0.4 * (j == 1), z - 1.75)], 0.56, 0.4, 2, 6, wild=0.03)
            wood += bough(f"fore{i}{j}", m, [(x * 1.02, FLOOR - 0.3, z + 3.9), (x, y - 0.3, z + 3.4)], 0.55, 0.5, 2, 6, wild=0.03)
        wood += bough(f"lean{i}", m, [(end - 0.2, 8.2, z - 1.0), (3, 8.55, z - 1.05), (-3, 8.4, z - 1.0), (0.2 - end, 8.35, z - 1.05)], 0.44, 0.36, 3, 6, wild=0.04)
        on = Cast(wood)
        for j, x in enumerate((post, 0.1, -post)):
            parts += binding(f"tie{i}{j}", m, (x, y, z - 0.45), (1, 1 if j % 2 else -1, 0), 1.35, 3, 0.4, squash=0.9, up=(0, 0, 1), on=on, sides=8)
            parts += binding(f"lean_tie{i}{j}", m, (x * 0.995, 8.45, z - 1.3), (1, -1 if j % 2 else 1, 0), 0.8, 3, 0.34, squash=0.75, up=(0, 0, 1), on=on, sides=8)
        parts += wood + sling(f"hide{i}", m, -6.7, 6.8, bars, 0.84, m["hide"] if i else m["hoodin"])
    return parts


HEAP = curve([(-7.2, 8.4), (0, 8.2), (7.2, 7.4)], 2.0)                    # how wide a load may lie


def build_cargo(m):
    """A bay full of goods: sacks, a roll of hides and jars three deep on a hurdle of boughs, a net drawn over them and tied down to it all round."""
    a, b, parts = -7.1, 7.1, []
    for s in (-1, 1):
        parts += bough(f"skid{s}", m, [(s * (float(HEAP(z)) + 0.1), FLOOR + 0.6, z) for z in (a - 0.1, -2.4, 2.4, b + 0.4)], 0.72, 0.6, 3, wild=0.05)
    for i, z in enumerate((a + 0.5, -2.4, 2.4, b)):
        parts += bough(f"rung{i}", m, [(float(HEAP(z)) + 1.0, FLOOR + 0.9, z), (0, FLOOR + 0.55, z + 0.1), (-float(HEAP(z)) - 1.0, FLOOR + 0.95, z)], 0.6, 0.52, 3, 6, wild=0.05)
    y, pale, dark, load = FLOOR + 0.9, m["canvas"], m["hide"], []
    for i, (x, h, z, size, turn, mat) in enumerate((
            (-4.2, 0, -4.4, (7.6, 4.2, 5.0), 5, pale), (3.7, 0, -4.5, (7.8, 4.0, 5.0), -7, dark), (-4.8, 0, 0.2, (6.8, 4.1, 4.9), 8, dark), (1.2, 0, 0.2, (5.8, 4.4, 5.2), -4, pale),
            (-3.6, 0, 4.7, (7.0, 4.0, 4.8), -6, pale), (3.5, 0, 4.6, (6.8, 4.1, 4.8), 8, dark),
            (-3.6, 3.6, -3.0, (7.0, 3.7, 4.8), 20, dark), (3.7, 3.5, -3.2, (6.8, 3.8, 4.7), -16, pale), (3.3, 3.6, 2.6, (6.8, 3.6, 4.8), 12, dark),
            (0.2, 6.6, -2.0, (6.6, 3.4, 4.6), 36, pale), (1.4, 6.5, 2.2, (5.4, 2.9, 4.0), -28, dark))):
        load += goods(f"load{i}", m, (x, y + h, z), size, turn, mat=mat, seed=40 + i)
    load += jar("load_jar0", m, (6.3, y, 0.1), 1.2, m["jar"]) + jar("load_jar1", m, (-6.3, y + 3.5, 1.2), 0.8, m["other"])
    load += graft("load_roll", m, "roll", (-3.0, y + 5.2, 2.6), axis=(0.2, 0.0, 1), length=8.2, r=1.75)
    us, zs = [-1, -0.7, -0.36, 0.0, 0.34, 0.68, 1], [a, -5.0, -2.6, -0.1, 2.5, 5.0, b]
    parts += load + drape("net", m, Cast(load), lambda z: float(HEAP(z)), us, zs, FLOOR + 1.45)
    for i, (x, z, across) in enumerate(((1, -5.0, 1), (1, -0.1, 1), (1, 5.0, 1), (-1, -4.6, 1), (-1, 0.6, 1), (-1, 5.2, 1), (0.45, a + 0.5, 0), (-0.5, a + 0.5, 0), (0.4, b, 0), (-0.45, b, 0))):
        parts += binding(f"lash{i}", m, (x * float(HEAP(z)), FLOOR + 1.0, z), (0, 0, 1) if across else (1, 0, 0), 0.95, 3, 0.4, sides=7)
    return parts


# --- armour ---------------------------------------------------------------------------------------------------------------------------------------

def build_scrap(m, wood):
    """What its people hang on it when they expect arrows: hides laced into frames, split boughs on end and a few shields, along the rail with gaps to climb in
    through. They stand beside the helmsman, the motor and those who sit in the bays."""
    parts, rail, timber = [], wood.rail, m["deck"]

    def hide(name, side, z0, z1, top, mat, lean=0.5):
        """A framed hide standing in the rail."""
        f = [rail(z, side) + V((-side * 0.7, -1.6, 0)) for z in (z0, z1)]
        t = [V((p.x + side * lean, top + d, p.z + e)) for p, d, e in zip(f, (0.35, -0.25), (-0.3, 0.3))]
        return framed(name, m, f, t, (side, 0.12, 0), mat, low=0.26)

    def screen(name, side, z0, z1, tops):
        """Split boughs on end along the rail, laced to two bars on their inner side."""
        x, got, e, o, step = Mould(name), [], V((0, 0, 1)), V((side, 0.1, 0)).normalized(), (z1 - z0) / len(tops)
        heights = (1.2, 3.8)
        for i, top in enumerate(tops):
            z = z0 + step * (i + 0.5)
            a = rail(z, side) + V((side * (0.35 + 0.22 * (i % 2)), -0.7, 0))
            b, w = V((a.x + side * 0.55, top, z + (0.2 if i % 2 else -0.15))), step * K.RNG.uniform(0.98, 1.1)
            board(x, a, b, w, 0.5, o, timber, 0.78)
            for h in heights:
                c, t = a.lerp(b, (h + 0.7) / (b.y - a.y)), 0.22 if i % 2 else -0.22
                cord(x, [c + e * u * (w / 2 + 0.1) + o * v + V((0, t * u, 0)) for u, v in ((-1, -0.7), (-1, 0.35), (-0.55, 0.64), (0.55, 0.64), (1, 0.35), (1, -0.7))], 0.13, m["rope"], 0.75, 4)
        got.append(x.done())
        for j, h in enumerate(heights):
            a, b = (rail(z, side) + V((side * 0.1 * h, h, 0)) for z in (z0, z1))
            a, b = a - (b - a).normalized() * 0.7, b + (b - a).normalized() * 0.7
            got += bough(f"{name}_bar{j}", m, [a, a.lerp(b, 0.5) + V((-side * 0.05, 0.1, 0)), b], 0.42, 0.36, 3, 6, wild=0.04)
        for j, z in enumerate((z0 + 0.9, z1 - 0.9)):
            r = rail(z, side)
            got += bough(f"{name}_prop{j}", m, [r + V((-side * 1.7, -2.6, 0)), r + V((-side * 0.9, -0.6, 0)), r + V((-side * 0.2, 4.9, 0))], 0.5, 0.38, 2, 6, wild=0.04)
        return got

    def hung(name, side, z, up, size, mat, tilt=0.0, turn=0.0):
        """A shield tied to the rail outside."""
        r = rail(z, side)
        return shield(name, m, r + V((side * 1.2, up, 0)), (side, 0.2, turn), (0, 1, tilt), size, mat, hang=[r + V((-side * 0.4, -0.2, d)) for d in (-0.8, 0.8)])
    pale, brown, dark = m["hood"], m["hide"], m["hoodin"]
    parts += framed("motor", m, [(-6.8, 4.0, -47.0), (-7.3, 4.2, -41.3)], [(-8.2, 13.6, -47.4), (-8.5, 13.0, -41.2)], (-1, 0.1, -0.1), brown, low=0.2)
    parts += hide("helm_r", -1, -36.2, -30.2, 10.5, pale, 2.0) + hung("hood_r", -1, -19.8, 1.4, (4.8, 7.8), dark, 0.16)
    parts += screen("waist_r", -1, -6.8, 2.6, (11.2, 12.0, 11.0, 11.8, 11.1, 11.9)) + hung("mid_r", -1, 4.4, 2.2, (4.8, 8.0), pale, -0.16) + hide("bow_r", -1, 7.6, 16.4, 12.4, brown)
    parts += shield("staff", m, (11.9, 13.0, -44.9), (1, 0.1, -0.35), (0.2, 0.9, -0.4), (4.6, 7.8), dark, hang=[(10.2, 13.6, -45.3), (10.6, 14.6, -45.8)])
    parts += screen("helm_l", 1, -36.4, -29.8, (13.9, 14.6, 13.4, 14.1)) + hide("waist_l", 1, -5.6, 3.4, 11.6, pale)
    parts += hung("mid_l", 1, 5.4, 2.2, (4.8, 8.0), brown, 0.14) + screen("bow_l", 1, 7.6, 16.0, (11.8, 12.6, 11.6, 12.5, 12.0))
    return parts


# --- the motor's cradle ---------------------------------------------------------------------------------------------------------------------------

def build_tail(m):
    """What swings on the stump: an iron pin in a collar, a cradle of two boughs for whichever motor is bought, the long shaft bound to a bough, and the tiller, a
    bent bough round the helmsman's right side to before their hands. Its grip is bent about the pin, so that it stays in their hands as it swings."""
    p, e = V(PIVOT), V(MOTOR)
    x = Mould("pin")
    dull = lambda *t: [0.8 * k for k in t]          # the kit's bare iron is nearly white in the sun
    x.turned(p - V((0, 1.7, 0)), "+y", [(0.45, 2.5), (0.65, 2.95), (1.35, 2.95), (1.55, 2.4), (1.75, 1.6), (2.2, 1.5)], m["iron"], 12, tones=dull(0.6, 0.85, 1.0, 0.8, 0.6, 0.7))
    # The housing behind the motor, between its flywheels when it has them, and the shaft out of it.
    a, b = e + V((0, 2.0, -3.0)), V(SCREW)
    d = (b - a).normalized()
    long = (b - a).length
    x.turned(a, d, [(0, 1.1), (0.2, 1.35), (1.7, 1.35), (2.1, 1.05), (4.4, 0.95), (4.8, 0.45), (long, 0.42)], m["raw"], 9, tones=dull(0.5, 0.72, 0.8, 0.56, 0.66, 0.8, 1.1))
    parts = [x.done()]
    top = e.y - 0.1
    for s in (-1, 1):
        parts += bough(f"bearer{s}", m, [(s * 1.5, top - 0.72, e.z - 4.9), (s * 1.42, top - 0.66, e.z), (s * 1.5, top - 0.7, e.z + 5.0)], 0.78, 0.68, 2, 7, wild=0.02, knots=0.03)
    parts += bough("bolster", m, [(3.5, p.y + 0.75, p.z - 0.1), (0, p.y + 0.95, p.z + 0.2), (-3.6, p.y + 0.8, p.z + 0.3)], 1.0, 0.85, 3, 7, knots=0.05)
    parts += bough("front_stick", m, [(3.0, top - 1.4, e.z + 4.0), (0, top - 1.45, e.z + 4.1), (-3.1, top - 1.4, e.z + 3.9)], 0.55, 0.48, 2, 6)
    for s in (-1, 1):
        parts += binding(f"front_tie{s}", m, (s * 1.45, top - 1.0, e.z + 4.05), (0, 0, 1), 1.15, 3, 0.45, squash=0.8, sides=8)
        parts += binding(f"bolster_tie{s}", m, (s * 1.45, top - 1.1, p.z + 0.2), (1, 0, 0), 1.35, 3, 0.45, squash=0.95, sides=8)
    n = V((0, -d.z, d.y))           # over the shaft
    n = n if n.y > 0 else -n
    parts += bough("tailpole", m, [a + d * 2.6 - n * 1.5, a + d * 6 + n * 0.9, a + d * long * 0.6 + n * 1.3, b - d * 2.6 + n * 1.0], 1.15, 0.6, 3, wild=0.05)
    for i, t in enumerate((0.36, 0.60, 0.86)):
        parts += binding(f"bind{i}", m, a + d * long * t + n * 0.6, d, 1.55 - 0.4 * t, 4, up=n, squash=0.72)
    # The tiller.
    y, z = HELM[1] + 10.4, HELM[2] + 5.0
    r = z - p.z
    grip = [(r * math.sin(math.radians(k)), y, p.z + r * math.cos(math.radians(k))) for k in (-18, -12, -6, 0, 6, 12, 19)]
    parts += bough("tiller", m, [(-1.4, top - 1.0, e.z + 2.6), (-4.4, top - 0.2, e.z + 3.9), (-7.4, y - 1.2, z - 7.2), (-8.6, y - 0.1, z - 4.2), (-7.6, y + 0.1, z - 1.7), *grip], 0.62, 0.36, 3, 6, wild=0.03, knots=0.08)
    for s in (-1, 1):
        parts += binding(f"grip{s}", m, (s * 1.6, y, z - 0.05), (1, 0, -0.1 * s), 0.46, 4, 0.42, sides=8)
    return parts


def main():
    reset()
    reseed(7)
    m = materials("soot", "clay")
    daub = lambda name, tint, tile, years: aged(T(name, "daub.png", tile, own=True, rough=0.98, tint=tint), years)

    def aged(mat, years):
        mat["years"] = years
        return mat
    m["paint"]["tint"] = (0.086, 0.077, 0.071)         # tar: nearly black between the ribs
    m["inner"] = daub("Inner", (0.40, 0.350, 0.292), 30, "clay")
    m["jar"] = daub("Jar", (0.285, 0.255, 0.22), 9, "clay")
    m["iron"]["tint"], m["raw"]["tint"] = (0.78, 0.72, 0.64), (0.98, 0.91, 0.82)
    m["canvas"]["tint"] = (0.38, 0.39, 0.395)
    m["deck"]["tint"] = (0.70, 0.64, 0.56)
    m["hood"], m["hoodin"] = aged(T("Hood", "Leatheresque_DIF.dds", 21, "Leatheresque_NML.dds", rough=0.95, tint=(0.58, 0.575, 0.635)), "clay"), daub("Hoodin", (0.27, 0.24, 0.205), 30, "clay")
    hull = build_hull(m)
    boat = Boat(hull)
    body, tail, stores = build_body(m, hull, boat), build_tail(m), build_stores(m, boat)
    used = []

    def write(name, parts, low, high):
        used.extend(finish(name, parts, f"{OUT}/meshes/madbeep_tar_{name}.mesh", "madbeep_tar_", low=low, high=high))
    write("tail", moved(tail, *(-c for c in PIVOT)), -13.0, -6.0)
    write("body", body, -4.0, 3.0)
    for bay in ("bow", "waist"):
        write(f"stores_{bay}", stores[bay], -4.0, 3.0)
    write("seats", build_thwarts(m), -4.0, 3.0)
    write("cargo", build_cargo(m), -4.0, 3.0)
    write("armour_scrap", build_scrap(m, boat), -4.0, 3.0)
    write_tiled_materials(f"{OUT}/materials/madbeep_tar_body.material", "madbeep_tar_", used, OUT)
    if PICTURE:
        swung = bpy.data.objects["tail"].copy()
        swung.location = B(PIVOT)
        picture([bpy.data.objects[n] for n in ("body", "stores_bow", "stores_waist")], PICTURE, [swung])

main()
