"""The Cod's hull with what it is built on: planks, ribs, the ancient plate, the tank, the stern with its long-tail, the bow."""
import math
import random

import numpy as np
from mathutils import Vector

from common import formkit as fk
from common.blendkit import box, hull
from common.boatkit import ring, shaded, smooth_path
from vehicles.cod.gear import anchor_gear
from vehicles.cod.plan import (BOW, BOW_DECK, BOW_DECK_Z, FLOOR, GAP, GAP_K, GEARBOX, GRIP, HELM_Z, HULL, LAMP, PIVOT, SEAT_TOP, SHAFT_END, SHAFT_START, STERN,
                               STERN_DECK_Z, TANK, TANK_R, deck, forged, grained, plain, plank, rimmed, settled, share, side_at, side_frame)
from vehicles.cod.shelter import midships, shelter


def planking(m, add, rng):
    """The sides in five heavy strakes a side, each lapped over the one below and in two or three lengths, over a flat bottom; on the left
    the upper two stop short of the gap."""
    n = 5
    for side in (-1, 1):
        for i in range(n):
            joints = [STERN, *sorted(z + rng.uniform(-3, 3) for z in ((-14.0, 21.0), (-25.0, 6.0), (-6.0, 30.0), (-19.0, 13.0), (-2.0,))[(i + (side > 0)) % n]), BOW]
            spans = list(zip(joints, joints[1:]))
            broken = side > 0 and i / n >= GAP_K - 1e-6
            if broken:
                a, b = GAP[0] + (1.4 if i == n - 1 else 0.0), GAP[1] - (0.6 if i == n - 1 else 0.0)
                spans = [(za, min(zb, a)) for za, zb in spans if za < a - 2] + [(max(za, b), zb) for za, zb in spans if zb > b + 2]
            for j, (za, zb) in enumerate(spans):
                low, high, off = 0.46 + rng.uniform(-0.07, 0.07), 0.05 + rng.uniform(-0.05, 0.05), rng.uniform(-0.008, 0.008)
                count = max(2, math.ceil((zb - za) / 4.0))
                rows = []
                for q in range(count + 1):
                    z = za + 0.05 + (zb - za - 0.1) * q / count
                    # A break is splintered: the board's upper edge goes on past its lower one or falls short of it.
                    z_low = z_high = z
                    if broken and (q == count and abs(zb - a) < 0.2 or q == 0 and abs(za - b) < 0.2):
                        z_low, z_high = z + rng.uniform(-1.1, 0.4), z + rng.uniform(-0.3, 1.2)
                    k0, k1 = i / n - 0.012 + off, (i + 1) / n + off
                    # The laps' insides lie at two depths, or they would fight.
                    inside = -0.6 if i % 2 else -0.55
                    rows.append((side_at(side, z_low, k0, low), side_at(side, z_high, k1, high), side_at(side, z_high, k1, inside),
                                 side_at(side, z_low, k0, inside)))
                add(plank(f"strake{side}_{i}_{j}", rows, m["strake"], rng))
    rows = [[(x * HULL.beam(z) * HULL.flat, HULL.bottom(z), z) for x in (1.0, 0.0, -1.0)] for z in HULL.zs()]
    add(fk.grid("bottom", rows, m["strake"], 0.6, outward=(0, 40, 0)))


def build_body(m):
    rng = random.Random(11)
    parts = []
    add = parts.append
    planking(m, add, rng)
    # The transom is cut down under the shaft, clear of it and its stay however the engine swings, a sill along its top.
    top, pts = HULL.sheer(STERN) - 2.3, []
    for z in (STERN + 0.08, STERN + 0.9):
        pts += [(s * (HULL.side(z, top) - 0.3), top, z) for s in (-1, 1)]
        pts += [((xo + xi) / 2, (yo + yi) / 2, z) for (xo, yo), (xi, yi) in list(zip(HULL.outer(z), HULL.inner(z)[::-1]))[1:4]]
    add(hull("transom", pts, m["strake"], 0.08))
    w, y = HULL.side(STERN + 0.5, top) - 0.3, top - 0.28
    add(grained(fk.bar("stern_sill", (-w, y, STERN + 0.5), (w, y, STERN + 0.5), 1.7, 1.15, m["beam"], edge=0.12), rng))
    add(HULL.transom("bow", BOW, m["strake"], thick=0.9))
    deck(add, "floor", STERN_DECK_Z, BOW_DECK_Z, FLOOR, m["deck"], rng)
    deck(add, "stern_deck", STERN + 0.8, STERN_DECK_Z, SEAT_TOP, m["deck"], rng)
    deck(add, "bow_deck", BOW_DECK_Z, BOW - 0.8, BOW_DECK, m["deck"], rng)
    # Each a little under its deck, past the floor boards' end.
    for name, za, zb, top in (("stern_bulkhead", STERN_DECK_Z - 0.05, STERN_DECK_Z + 0.4, SEAT_TOP),
                              ("bow_bulkhead", BOW_DECK_Z - 0.4, BOW_DECK_Z + 0.05, BOW_DECK)):
        w = HULL.half(za, FLOOR) - 0.3
        add(box(name, (-w, FLOOR - 0.3, za), (w, top - 0.3, zb), m["beam"], 0.05))
    for side in (-1, 1):
        # The gunwale: a squared timber on the top strakes, broken off at the gap; inside the bow's plate only its inner half.
        wide = [(-1.0, -0.45), (0.6, -0.55), (0.6, 0.2), (0.35, 0.4), (-1.0, 0.36)]
        runs = [(STERN + 0.1, 36.4, wide), (36.4, BOW - 0.4, [(-1.0, -0.45), (0.0, -0.5), (0.0, 0.36), (-1.0, 0.36)])]
        if side > 0:
            runs = [(STERN + 0.1, GAP[0] + 0.9, wide), (GAP[1] - 0.2, 36.4, wide), runs[1]]
        for q, (za, zb, profile) in enumerate(runs):
            zs = np.linspace(za, zb, max(2, round((zb - za) / 3.4)))
            path = [(side * HULL.beam(z), HULL.sheer(z), z) for z in (zs if side < 0 else zs[::-1])]
            add(grained(fk.sweep(f"gunwale{side}{q}", path, profile, m["beam"], edge=0.0), rng))
    ribs(m, add, rng)
    ancient_plate(m, add, rng)
    fuel_tank(m, add, rng)
    shelter(m, add, rng)
    midships(m, add, rng)
    stern(m, add, rng)
    bow(m, add, rng)
    return settled(parts)


def ribs(m, add, rng):
    """The left flank's gap: the wreck's ribs the boat is built round, bare between the broken strakes, some standing over the gunwale,
    with ropes strung along them."""
    zs = [GAP[0] + 1.7 + i * (GAP[1] - GAP[0] - 3.4) / 4 for i in range(5)]
    heads = []
    for i, z in enumerate(zs):
        over = (1.1, 2.3, 0.5, 1.8, 2.6)[i]
        ks = [0.2, 0.4, 0.6, 0.8, 1.0]
        path = [side_at(1, z, k, -0.65 - 0.25 * math.sin(math.pi * k)) for k in ks]
        x, y, _ = path[-1]
        path += [(x + 0.12, y + over * 0.6, z + 0.1), (x - 0.1, y + over, z + 0.25)]
        add(forged(f"rib{i}", path, [(1.2, 1.05)] * (len(path) - 2) + [(1.1, 0.95), (0.95, 0.75)], m["hoop"], side=(0, 0, 1), chamfer=0.2))
        heads.append((x + 0.1, y + min(over, 1.0) * 0.45, z))
    def run(points, sag):
        out = []
        for a, b in zip(points, points[1:]):
            out += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 4 * sag * t * (1 - t), a[2] + (b[2] - a[2]) * t) for t in (0.0, 0.33, 0.67)]
        return out + [points[-1]]
    ends = [side_at(1, z, 1.0, 0.3) for z in (GAP[0] - 1.2, GAP[1] + 1.4)]
    line = [(ends[0][0], ends[0][1] + 0.3, ends[0][2]), *((x + 0.5, y, z) for x, y, z in heads), (ends[1][0], ends[1][1] + 0.3, ends[1][2])]
    add(fk.pipe("gap_rope0", run(line, 0.35), 0.2, m["cord"], bend=0.3, sides=5, steps=1))
    for i, (x, y, z) in enumerate(heads):
        add(ring(f"gap_turn{i}", (x - 0.02, y, z + 0.05), (-0.05, 1, 0), 0.86, 0.19, m["cord"], 8, 4))
    add(fk.pipe("gap_rope1", run([side_at(1, z, 0.8, -0.1) for z in zs], 0.3), 0.17, m["cord"], bend=0.3, sides=5, steps=1))
    for i, z in enumerate((zs[0], zs[-1])):
        x, y, _ = side_at(1, z, 0.8, -0.85)
        add(ring(f"gap_end{i}", (x, y, z), (-0.05, 1, 0), 0.88, 0.19, m["cord"], 8, 4))


def plate_at(z, t, out=0.0):
    """The outside of the ancient plate on the right flank at z, t 0 at its foot, 1 at the gunwale, over 1 above it (out off it): an arc from
    the planking under the water over the gunwale, curling in above it."""
    low, top = Vector(side_at(1, z, share(z, -2.4), 0.5)), Vector((HULL.beam(z) + 0.75, HULL.sheer(z) + 0.1, z))
    chord = top - low
    n = Vector((chord.y, -chord.x, 0)).normalized()
    p = low + chord * t + n * (4 * 1.0 * t * (1 - t) * (1.0 if t < 1 else 0.85) + out)
    return (-p.x, p.y, p.z)


# The plate's ends, its rim's height over the gunwale from the aft end to the fore one (its own rolled rim, then where it was torn off), how many
# of these the rim covers, and its three slots (z, t).
PLATE = (-3.0, 29.0)
PLATE_TOPS = [0.7, 2.0, 2.5, *[2.6] * 14, 2.5, 2.35, 1.75, 1.6, 1.05, 1.0, 0.6, 0.45, 0.2]
PLATE_RIM, PLATE_SLOTS, PLATE_HEIGHT = 18, [(z, 0.7) for z in (0.8, 8.2, 15.6)], HULL.sheer(10) + 2.5


def ancient_plate(m, add, rng):
    """One curved piece of a wreck's skin over the right flank, from under the water to well over the gunwale, its paint still on: thick, with its
    own rolled rim along the top until where it was torn off. It hangs by its own slots: three iron dogs, bolted on the gunwale, go over the
    rim and down into them; its foot and its ends are nailed to the strakes."""
    za, zb = PLATE
    at, columns, tops = plate_at, len(PLATE_TOPS), PLATE_TOPS

    def over(z):
        return float(np.interp(z, np.linspace(za, zb, columns), tops))
    rows = []
    for t in (0.0, 0.14, 0.28, 0.42, 0.56, 0.7, 0.84, 1.0):
        a, b = za + 1.4 * (1 - t), zb - 2.6 * (1 - t)
        rows.append([at(a + (b - a) * i / (columns - 1), t) for i in range(columns)])
    for f in (0.4, 0.75, 1.0):
        rows.append([at(za + (zb - za) * i / (columns - 1), 1 + f * tops[i] / PLATE_HEIGHT) for i in range(columns)])
    skin = rimmed(fk.grid("skin", rows, m["skin"], 0.95, outward=(0, 2, 13)), m["rusty"])

    def out(z, t, lift=0.0):
        a, b = Vector(at(z, t, lift)), Vector(at(z, t, lift + 1.0))
        return tuple(a), tuple((b - a).normalized())
    fk.cut(skin, *(fk.prism(f"skin_slit{q}", *out(z, t, -0.4), fk.slit(3.2, 1.15), 1.3) for q, (z, t) in enumerate(PLATE_SLOTS)), inside=m["rusty"])
    add(skin)
    add(fk.bolts("skin_nails", [out(zz, t) for zz in (za + 1.0, zb - 1.5) for t in (0.34, 0.56, 0.78)], m["iron"], 0.34, 0.26))
    rim = [at(za + (zb - za) * i / (columns - 1), 1 + tops[i] / PLATE_HEIGHT, -0.45) for i in range(PLATE_RIM)]
    add(fk.pipe("skin_rim", [tuple(Vector(rim[0]) - Vector((0, 0.5, 0.1))), *rim, tuple(Vector(rim[-1]) + Vector((0, -0.2, 0.7)))], 0.68, m["skin"], bend=0.3,
                sides=9, steps=1))
    for q, (z, t) in enumerate(PLATE_SLOTS):
        # Behind the slot the dark between the plate and the strakes.
        add(fk.prism(f"skin_dark{q}", *out(z, t, -0.95), fk.slit(3.4, 1.35), 0.06, m["hole"]))
        # The dog: a foot on the gunwale, over the rim and down the outside, its end turned into the slot.
        x, y = HULL.beam(z), HULL.sheer(z) + 0.55
        c = Vector(at(z, 1 + over(z) / PLATE_HEIGHT, -0.45))
        path = [(1.5 - x, y, z), (0.25 - x, y, z), (min(0.25 - x, c.x + 1.0), y + 0.9, z)]
        path += [tuple(c + Vector((-math.cos(a) * 0.95, math.sin(a) * 0.95, 0))) for a in np.radians((165, 125, 90, 55, 20))]
        path += [at(z, u, 0.24) for u in (0.97, 0.86, t + 0.045)] + [at(z, t + 0.015, -0.1), at(z, t + 0.005, -0.9)]
        add(forged(f"skin_dog{q}", path, [(1.35, 0.46)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.22))
        add(fk.bolts(f"skin_dog_bolt{q}", [((0.95 - x, y + 0.2, z + dz), (0, 1, 0)) for dz in (-0.32, 0.32)], m["bare"], 0.22, 0.22))
    for q, z in enumerate((-1.2, 4.5, 11.9, 19.4)):
        x, y = HULL.beam(z), HULL.sheer(z) + 0.36
        px, py, _ = at(z, 1 + 0.72 * over(z) / PLATE_HEIGHT, -0.9)
        add(hull(f"skin_knee{q}", [(xx, yy, z + dz) for dz in (-0.3, 0.3) for xx, yy in ((0.95 - x, y - 0.1), (-x - 0.2, y - 0.1), (px, py), (px + 0.5, py))],
                 m["iron"], 0.06))


def fuel_tank(m, add, rng):
    """A drum with round ends slung from the left quarter in two iron bands hooked over the gunwale, chocks between it and the strakes, a hose
    from its cap over to the engine's post: the fuel, and a weight against the plate on the other side."""
    a, b = Vector(TANK[0]), Vector(TANK[1])
    way, length, r = (b - a).normalized(), (b - a).length, TANK_R
    dome = [(0.0, 0.35), (0.1, 0.95), (0.4, 1.4), (0.85, 1.7), (1.4, r)]
    profile = [*dome]
    for t in (length * 0.36, length * 0.64):    # its two welded seams
        profile += [(t - 0.2, r), (t - 0.1, r + 0.1), (t + 0.1, r + 0.1), (t + 0.2, r)]
    profile += [(length - t, q) for t, q in dome[::-1]]
    add(shaded(fk.crumple(fk.revolve("tank", TANK[0], way, profile, m["skin"], 20), 0.07, 3.0, 4.0), 0.88))
    for q, t in enumerate((3.4, length - 3.4)):
        c = a + way * t
        add(fk.revolve(f"tank_band{q}", tuple(c - way * 0.6), way, [(0.0, r - 0.2), (0.0, r + 0.24), (1.2, r + 0.24), (1.2, r - 0.2)], m["iron"], 20))
        x, y, z = HULL.beam(c.z), HULL.sheer(c.z), c.z
        add(forged(f"tank_hook{q}", [(c.x - 0.75, c.y + r - 0.05, z), (x + 0.74, y - 0.9, z), (x + 0.72, y + 0.2, z), (x + 0.45, y + 0.66, z),
                                     (x - 1.0, y + 0.62, z), (x - 1.42, y + 0.1, z), (x - 1.4, y - 1.4, z)],
                   [(1.2, 0.42)] * 7, m["iron"], side=(0, 0, 1), chamfer=0.2))
        side = HULL.side(z, c.y)
        chock = ((side - 0.2, c.y - 1.7), (side + 0.1, c.y + 0.9), (c.x - r * 0.62, c.y - 1.55), (c.x - r + 0.25, c.y + 0.5))
        add(hull(f"tank_chock{q}", [(xx, yy, z + dz) for dz in (-0.75, 0.75) for xx, yy in chock], m["beam"], 0.08))
    cap = a + way * (length * 0.5) + Vector((0, r - 0.12, 0))
    add(fk.revolve("tank_cap", tuple(cap), (0, 1, 0), [(0.0, 0.75), (0.5, 0.75), (0.55, 0.95), (0.95, 0.95), (1.05, 0.4)], m["iron"], 10))
    gx, gy = HULL.beam(cap.z), HULL.sheer(cap.z)
    # Its hose to the post, on the axis the long-tail swings about, so that it stays where it is.
    add(fk.pipe("fuel_hose", [tuple(cap + Vector((-0.6, 0.5, 0))), (gx + 0.86, gy + 1.05, cap.z - 0.2), (gx - 1.4, gy + 1.0, cap.z - 0.8),
                              (gx - 2.4, SEAT_TOP + 0.3, cap.z - 1.4),
                              (2.6, SEAT_TOP + 0.3, PIVOT[2] + 2.2), (1.0, SEAT_TOP + 1.7, PIVOT[2] + 0.9)], 0.24, m["iron"], bend=1.2, sides=6, steps=3))


# --- the stern: the long-tail ---------------------------------------------------------------------------------------------------------------

def stern(m, add, rng):
    """The helmsman's deck: a seat on its edge with a board at the back, and behind it the long-tail on its post, which stands on a beam from
    side to side. The long-tail (tail_*) is a part of its own that swings about the post's upright through PIVOT: a bed that takes any light
    engine as it is, the gearbox at its back end, the long shaft over the transom down to the screw (the fitted item, drawn turning by
    the game on the shaft's end, SCREW, its shaft dipping SHAFT_RAKE aft, and swung with it), and the tiller, forward past the helmsman's right
    side to a cross bar at their hands."""
    add(box("helm_mat", (-2.8, SEAT_TOP - 0.05, HELM_Z - 1.7), (2.8, SEAT_TOP + 0.2, HELM_Z + 1.5), m["pelt"], 0.1))
    # The seat's back, just behind the pose's (riders.BACK 1.5 over the cushion, leaning back 5 degrees).
    def back(x, y, d):
        return (x, y, HELM_Z - 1.5 - 0.47 - (y - 6.6) * math.tan(math.radians(5)) - d)
    add(plank("helm_back0", [[back(x, 6.3, 0.0), back(x, 8.35, 0.0), back(x, 8.35, 0.5), back(x, 6.3, 0.5)] for x in (-2.5, 0.0, 2.6)], m["strake"], rng))
    add(plank("helm_back1", [[back(x, 8.5, 0.0), back(x, 10.5 + dy, 0.0), back(x, 10.5 + dy, 0.5), back(x, 8.5, 0.5)]
                             for x, dy in ((-2.65, -0.15), (0.0, 0.0), (2.6, 0.1))], m["strake"], rng))
    # The right one further in: the tiller passes it hard over.
    for k, x in enumerate((-1.45, 1.8)):
        add(hull(f"helm_post{k}", [(x + dx, *back(x, y, d)[1:]) for dx in (-0.42, 0.42)
                                   for y, d in ((SEAT_TOP - 0.2, 0.45), (SEAT_TOP - 0.2, 1.45), (10.2, 0.45), (10.2, 1.05))], m["beam"], 0.08))
    px, py, pz = PIVOT
    # The post: a beam let into the sides, a cast foot on it, and the lower of the two plates it turns on.
    w = HULL.half(pz, SEAT_TOP + 0.6) - 0.1
    add(grained(fk.bar("post_beam", (-w, SEAT_TOP + 0.6, pz), (w, SEAT_TOP + 0.6, pz), 2.9, 1.4, m["beam"], edge=0.14), rng))
    add(fk.revolve("post", (0, SEAT_TOP + 1.2, pz), (0, 1, 0), [(0.0, 1.95), (0.42, 1.95), (0.5, 1.4), (0.8, 1.2), (1.05, 1.2), (1.1, 1.85), (1.45, 1.85),
                                                                (1.5, 1.2)], m["iron"], 16))
    add(fk.bolts("post_bolts", [((math.cos(a) * 1.62, SEAT_TOP + 1.6, pz + math.sin(a) * 1.62), (0, 1, 0)) for a in np.arange(0.4, 6.6, math.tau / 6)][:6],
                 m["bare"], 0.22, 0.24))
    add(fk.revolve("tail_plate", (0, SEAT_TOP + 2.71, pz), (0, 1, 0), [(0.0, 1.2), (0.0, 1.85), (0.36, 1.85), (0.36, 1.2)], m["bare"], 16))
    # The bed: two bearers and the plate on them.
    for k, x in enumerate((-1.4, 1.4)):
        add(fk.bar(f"tail_rail{k}", (x, py - 0.62, pz - 5.5), (x, py - 0.62, pz + 4.7), 0.75, 0.8, m["iron"], edge=0.1))
    add(box("tail_saddle", (-1.45, py - 0.88, pz - 1.7), (1.45, py - 0.4, pz + 1.7), m["iron"], 0.08))
    add(box("tail_bed", (-1.9, py - 0.25, pz - 3.6), (1.9, py, pz + 4.6), m["bare"], 0.06))
    add(box("tail_tie", (-1.9, py - 0.95, pz + 3.75), (1.9, py - 0.3, pz + 4.45), m["iron"], 0.08))
    # The gearbox: a cast housing the engine's driving end stands against, the shaft's boss low on its back.
    gz = pz + GEARBOX
    case = fk.Body([(gz - 2.0, 1.05, py + 0.45, py + 2.75, 2.4), (gz - 1.55, 1.42, py + 0.1, py + 3.9, 3.2), (gz - 0.42, 1.5, py - 0.05, py + 4.25, 3.4),
                    (gz, 1.5, py - 0.05, py + 4.25, 3.4)])
    add(case.solid("tail_gearbox", m["iron"], dz=0.7, da=15))
    add(case.rib("tail_gearbox_flange", m["bare"], gz - 0.35, 0.42, 0.2, da=15, edge=0))
    add(fk.bolts("tail_gearbox_bolts", [(case.at(gz - 0.35, a, 0.2), case.normal(gz - 0.35, a)) for a in (22, 58, 122, 158)], m["bare"], 0.2, 0.18))
    # The shaft in its tube, from the gearbox over the transom down into the water, its bearings on it.
    s0, s1 = Vector(SHAFT_START), Vector(SHAFT_END)
    add(fk.pipe("tail_shaft", [tuple(s0.lerp(s1, 0.42)), SHAFT_END], 0.34, m["bare"], sides=8))
    add(fk.pipe("tail_tube", [tuple(s0.lerp(s1, -0.04)), tuple(s0.lerp(s1, 0.55))], 0.58, m["iron"], sides=9))
    add(fk.revolve("tail_boss", tuple(s0.lerp(s1, -0.03)), s1 - s0, [(-0.6, 0.6), (-0.5, 1.15), (0.5, 1.05), (1.1, 0.8), (1.15, 0.5)], m["iron"], 12))
    for k, t in enumerate((0.3, 0.55, 0.93)):
        add(fk.revolve(f"tail_bearing{k}", tuple(s0.lerp(s1, t)), s1 - s0, [(-0.4, 0.3), (-0.4, 0.84), (0.4, 0.84), (0.4, 0.3)], m["bare"], 10))
    add(fk.pipe("tail_stay", [tuple(s0.lerp(s1, 0.3)), tuple(s0.lerp(s1, 0.6) - Vector((0, 1.6, 0))), tuple(s0.lerp(s1, 0.93))], 0.24, m["iron"], bend=0.8, sides=6))
    add(hull("tail_skeg", [(x, y, z) for x in (-0.16, 0.16) for (y, z) in ((-3.0, STERN - 15.6), (-5.2, STERN - 18.6), (-5.0, STERN - 20.0),
                                                                         (-3.3, STERN - 18.8))], m["iron"], 0.04))
    # The tiller: bolted along the right bearer, out round the helmsman and in to the bar at their hands, long enough to keep hold of hard over.
    gy, gz = GRIP
    add(fk.pipe("tail_tiller", [(-1.98, py - 0.6, pz + 1.0), (-1.98, py - 0.6, pz + 4.9), (-6.35, py + 0.8, pz + 8.3), (-6.35, gy, gz), (2.9, gy, gz)], 0.32,
                m["iron"], bend=1.5, sides=8, steps=3))
    add(fk.bolts("tail_tiller_bolts", [((-2.28, py - 0.6, pz + dz), (-1, 0, 0)) for dz in (1.5, 3.6)], m["iron"], 0.2, 0.2))
    add(fk.pipe("tail_grip", [(-2.9, gy, gz), (3.0, gy, gz)], 0.42, m["pelt"], sides=8))
    for i in range(3):
        add(ring(f"coil{i}", (-5.2, SEAT_TOP + 0.24 + 0.4 * i, -36.2), (0, 1, 0), 1.6 - 0.12 * i, 0.24, m["cord"], 12, 4))


def build_bearers(m):
    """Two uprights with a foot on the long-tail's bed and a pad on top, under the lugs on the sides of an aero engine's case."""
    parts = []
    for s in (-1, 1):
        parts.append(hull(f"bearer{s}", [(s * x, y, z) for x0, x1, y, w in ((1.1, 1.62, 0.1, 0.8), (0.86, 1.34, 2.3, 0.42)) for x in (x0, x1) for z in (-w, w)],
                          m["iron"], 0.06))
        parts.append(box(f"bearer_foot{s}", (min(s * 0.8, s * 1.88), -0.02, -1.15), (max(s * 0.8, s * 1.88), 0.24, 1.15), m["iron"], 0.05))
        parts.append(box(f"bearer_pad{s}", (min(s * 0.72, s * 1.46), 2.2, -0.55), (max(s * 0.72, s * 1.46), 2.42, 0.55), m["bare"], 0.05))
        parts.append(fk.bolts(f"bearer_bolts{s}", [((s * 1.36, 0.24, z), (0, 1, 0)) for z in (-0.95, 0.95)], m["bare"], 0.17, 0.16))
    parts.append(fk.bar("bearer_tie", (-1.2, 0.75, 0), (1.2, 0.75, 0), 0.4, 0.4, m["iron"], up=(0, 0, 1), edge=0.05))
    return settled(parts)


# --- the bow --------------------------------------------------------------------------------------------------------------------------------

# The bow's forged plate: where it ends on the sides (at its foot and at the gunwale), how far off the planking its outside lies, and its hawse
# slot on the right side (z, a share of the side's height, its length and height).
NOSE_FROM, NOSE_OUT, HAWSE = (38.2, 35.9), 0.66, (39.6, 0.8, 2.7, 1.15)


def nose(z_from, k, d, r=1.5):
    """The bow plate's plan at a share k of the bow's height, d off the planking: along the left side from z_from, round the corner (radius r) and
    over to the right one."""
    pts = []
    for q in range(6):
        z = z_from + (43.6 - z_from) * q / 5
        x, y, _ = side_at(1, z, k, d)
        pts.append((x, y, z))
    x, y, _ = side_at(1, BOW, k, d)
    front = BOW + 0.25 + d
    for q in range(1, 5):
        a = math.radians(90 * q / 4)
        pts.append((x - r + r * math.cos(a), y, front - r + r * math.sin(a)))
    pts += [((x - r) * 0.5, y, front), (0.0, y, front)]
    return pts + [(-px, py, pz) for px, py, pz in pts[-2::-1]]


def bow(m, add, rng):
    """The bow: one forged plate bent round the square end and nailed to the strakes, a flat iron capping it and the bulwark; a hawse slot in it
    on the right, where the mooring line goes out from its post; the hook of some ancient crane for a stem, its point over the deck with the
    lantern under it; the grapnel's winch and its roller; a net rolled up on the deck."""
    ks = [0.05, 0.24, 0.43, 0.62, 0.81, 1.0]
    rows = [nose(NOSE_FROM[0] + (NOSE_FROM[1] - NOSE_FROM[0]) * k, k, NOSE_OUT) for k in ks]
    cast = fk.crumple(fk.grid("nose", rows, m["iron"], 0.6, outward=(0, 6, 38)), 0.09, 2.2, 3.0)
    z, k, wide, high = HAWSE
    p, n, way, rise = side_frame(-1, z, k, NOSE_OUT)
    plain(cast)
    fk.cut(cast, hull("hawse_cut", [tuple(p + way * u * (wide / 2 - 0.1) + rise * v * (high / 2 - 0.05) + n * d)
                                    for u, v in ((-1, -0.5), (-0.75, -1), (0.75, -1), (1, -0.5), (1, 0.5), (0.75, 1), (-0.75, 1),
                                                 (-1, 0.5)) for d in (-1.2, 1.0)], m["iron"], 0))
    add(cast)
    # Its lip, a bar forged round the slot; the dark behind it; and the slot's inner mouth in the bulwark over the deck.
    oval = [p + way * u + rise * v for u, v in fk.slit(wide + 0.25, high + 0.2, 1.0, 3)]
    round_ = [(math.cos(math.tau * q / 6) * 0.3, math.sin(math.tau * q / 6) * 0.3) for q in range(6)]
    add(fk.sweep("hawse_lip", [tuple(q + n * 0.02) for q in oval], round_, m["bare"], closed=True, up=tuple(n)))
    add(hull("hawse_dark", [tuple(q + n * d) for q in oval for d in (-0.5, -0.42)], m["hole"], 0))
    add(fk.sweep("hawse_lip_in", [tuple(q - n * 1.32) for q in oval], round_, m["iron"], closed=True, up=tuple(n)))
    add(hull("hawse_dark_in", [tuple(q - n * d) for q in oval for d in (1.3, 1.36)], m["hole"], 0))
    # The flat iron along its top, over the bulwark's edge.
    lip = [(x, HULL.sheer(min(z, BOW)) + 0.5, z) for x, _, z in rows[-1]]
    add(fk.sweep("nose_cap", lip, [(-0.28, -0.2), (1.35, -0.2), (1.35, 0.14), (1.2, 0.2), (-0.16, 0.2), (-0.28, 0.08)], m["iron"], edge=0.0))
    for side in (-1, 1):
        spots = []
        for k in (0.14, 0.34, 0.54, 0.74, 0.92):
            q, nn, _, _ = side_frame(side, NOSE_FROM[0] + (NOSE_FROM[1] - NOSE_FROM[0]) * k + 0.75, k, NOSE_OUT)
            spots.append((tuple(q), tuple(nn)))
        add(fk.bolts(f"nose_nails{side}", spots, m["bare"], 0.34, 0.24))
    # The stem: a crane's hook, thickest where the load hung, drawn out to its point.
    path = smooth_path([(0, 1.0, 41.8), (0, 1.7, 44.6), (0, 3.6, 46.5), (0, 7.0, 47.0), (0, 10.6, 47.2), (0, 13.4, 47.1), (0, 15.7, 46.0), (0, 16.8, 44.3),
                        (0, 16.3, 42.6), (0, 14.9, 41.7), (0, 13.6, 41.9)], 3)
    n_, sizes = len(path) - 1, []
    for i in range(n_ + 1):
        t = i / n_
        sizes.append((float(np.interp(t, (0, 0.45, 0.66, 0.85, 1), (2.1, 2.1, 2.3, 1.7, 0.7))),
                      float(np.interp(t, (0, 0.45, 0.66, 0.85, 1), (2.0, 2.2, 2.9, 1.9, 0.7)))))
    add(forged("stem", path, sizes, m["rusty"], chamfer=0.28))
    for q, (y, z) in enumerate(((4.7, 46.75), (8.6, 47.05))):
        # Two iron straps round it, their ears bolted through the plate.
        add(hull(f"stem_strap{q}", [(x, yy, zz) for yy in (y - 0.55, y + 0.55) for x, zz in ((-1.35, z + 1.3), (1.35, z + 1.3), (-1.6, z + 0.9), (1.6, z + 0.9),
                                                                                             (-1.6, z - 1.2), (1.6, z - 1.2))], m["iron"], 0.12))
        add(box(f"stem_ear{q}", (-3.1, y - 0.5, BOW + 0.7), (3.1, y + 0.5, BOW + 1.3), m["iron"], 0.12))
        add(fk.bolts(f"stem_bolts{q}", [((x, y, BOW + 1.3), (0, 0, 1)) for x in (-2.45, 2.45)], m["bare"], 0.28, 0.24))
    lamp(m, add)
    # The mooring post, its line out through the hawse slot, an eye in its end.
    px, pz = -3.5, HAWSE[0]
    add(grained(fk.bar("bitt", (px, BOW_DECK - 0.2, pz), (px, BOW_DECK + 2.9, pz), 1.15, 1.15, m["beam"], up=(0, 0, 1), edge=0.14), rng))
    add(fk.pipe("bitt_bar", [(px, BOW_DECK + 2.05, pz - 1.4), (px, BOW_DECK + 2.05, pz + 1.4)], 0.3, m["iron"], sides=7))
    for i in range(3):
        add(ring(f"mooring{i}", (px, BOW_DECK + 0.5 + 0.42 * i, pz), (0.1, 1, 0.06 * (i - 1)), 0.98, 0.22, m["cord"], 12, 4))
    inside, outside = p - n * 1.4, p + n * 0.35
    hang = [tuple(p + n * (0.5 + d) - rise * h + way * -w_) for d, h, w_ in ((0.12, 1.5, 0.1), (0.1, 3.4, 0.35))]
    add(fk.pipe("mooring_line", [(px - 0.9, BOW_DECK + 1.3, pz + 0.3), tuple(inside), tuple(outside), *hang], 0.24, m["cord"], bend=0.6, sides=6, steps=2))
    eye = Vector(hang[-1]) - rise * 0.85
    add(ring("mooring_eye", tuple(eye), tuple(n), 0.75, 0.24, m["cord"], 12, 5))
    # A net rolled up along the bulwark.
    a, b = Vector((-5.6, BOW_DECK + 0.95, 31.2)), Vector((-4.9, BOW_DECK + 0.9, 37.0))
    roll = []
    for q in range(9):
        c, r = a.lerp(b, q / 8), (0.5 if q in (0, 8) else 0.92 if q % 2 else 1.02)
        roll.append([tuple(c + Vector((math.cos(math.tau * k / 10) * r, math.sin(math.tau * k / 10) * r * 0.88, 0))) for k in range(10)])
    add(fk.capped("net_roll", roll, m["cord"], 4.0))
    for q, t in enumerate((0.2, 0.75)):
        add(ring(f"net_tie{q}", tuple(a.lerp(b, t)), (0.12, 0, 1), 1.04, 0.15, m["pelt"], 10, 4))
    anchor_gear(m, add, rng)


def lamp(m, add):
    """The lantern on a chain link under the stem's hook: an amber glass in an iron cage under a hat."""
    x, y, z = LAMP
    add(fk.revolve("lamp_glass", (x, y - 0.95, z), (0, 1, 0), [(0.0, 0.55), (0.15, 0.72), (1.6, 0.72), (1.8, 0.5)], m["amber"], 10))
    add(fk.revolve("lamp_foot", (x, y - 1.25, z), (0, 1, 0), [(0.0, 0.7), (0.05, 0.98), (0.35, 0.98), (0.4, 0.6)], m["iron"], 10))
    add(fk.revolve("lamp_hat", (x, y + 0.8, z), (0, 1, 0), [(0.0, 0.8), (0.0, 1.15), (0.18, 1.12), (0.62, 0.45), (0.95, 0.4), (1.0, 0.2)], m["iron"], 10))
    for q in range(4):
        a = math.tau * (q + 0.5) / 4
        add(fk.bar(f"lamp_bar{q}", (x + math.cos(a) * 0.86, y - 0.95, z + math.sin(a) * 0.86), (x + math.cos(a) * 0.86, y + 0.9, z + math.sin(a) * 0.86), 0.2, 0.2,
                   m["iron"], up=(1, 0, 0.01), edge=0.0))
    add(fk.pipe("lamp_hang", [(x, y + 1.7, z), (x, 16.0, z + 0.05)], 0.12, m["iron"], sides=5))
