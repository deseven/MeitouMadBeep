"""The Cod's anchor and winch, and what its bays take: nets and cargo, the bow's gun."""
import math
import random

import numpy as np
from mathutils import Vector

from common import formkit as fk
from common.blendkit import box, cylinder, hull, tube
from common.boatkit import crate, ring
from parts.boats import anchorkit
from vehicles.cod.plan import (ANCHOR_SCALE, ANCHOR_X, BOW, BOW_DECK, BOW_DECK_Z, DRUM_R, FLOOR, GUNNER_Z, HOOPS, HULL, ROLLER, ROLLER_R, SEAT_TOP, TURRET, WINCH,
                               grained, settled)
from vehicles.cod.shelter import arch, bag, cask


def anchor():
    """The grapnel stowed in its roller: its hawse, its turn and its ring's place (anchorkit.over_roller)."""
    return anchorkit.over_roller(ANCHOR_X, ROLLER, ROLLER_R, 2.4, math.radians(6), ANCHOR_SCALE)


def gear(name, centre, radius, width, teeth, mat):
    """A cog about an axis across x."""
    out = []
    for i in range(teeth):
        a = math.tau * i / teeth
        for da, r in ((-0.36, 0.0), (-0.2, 1.0), (0.2, 1.0), (0.36, 0.0)):
            rr = radius - 0.42 + 0.42 * r
            b = a + da * math.tau / teeth
            out.append((rr * math.cos(b), rr * math.sin(b)))
    return fk.prism(name, centre, (1, 0, 0), out, width / 2, mat)


def anchor_gear(m, add, rng):
    """The grapnel's gear: a winch off some wreck, two thick iron cheeks with a drum between them, its rope wound on, a big cog on it and a
    pinion with its crank; a roller between two iron cheeks on the bow plate's cap; and the rope from the drum to the stowed grapnel's ring."""
    x, y, z = WINCH
    rope = anchorkit.ROPE_RADIUS * ANCHOR_SCALE
    half = 1.75
    for k, side in enumerate((-1, 1)):
        px = x + side * half
        add(hull(f"winch_cheek{k}", [(px + dx, yy, zz) for dx in (-0.28, 0.28) for yy, zz in ((BOW_DECK - 0.1, z - 2.3), (BOW_DECK - 0.1, z + 2.3),
                                                                                              (y - 0.4, z + 1.5),
                 (y + 1.1, z + 0.75), (y + 1.1, z - 0.75), (y - 0.4, z - 1.5))], m["iron"], 0.12))
        add(fk.revolve(f"winch_boss{k}", (px + side * 0.2, y, z), (side, 0, 0), [(0.0, 0.85), (0.35, 0.8), (0.42, 0.3)], m["bare"], 12))
    add(box("winch_sill", (x - half - 0.7, BOW_DECK - 0.2, z - 2.6), (x + half + 0.7, BOW_DECK + 0.35, z + 2.6), m["beam"], 0.08))
    add(fk.revolve("winch_drum", (x - half + 0.2, y, z), (1, 0, 0), [(0.0, DRUM_R), (2 * half - 0.4, DRUM_R)], m["rusty"], 14))
    turns = 7
    for i in range(turns):
        add(ring(f"winch_rope{i}", (x + (i - (turns - 1) / 2) * 0.4, y, z), (1, 0, 0), DRUM_R + 0.14 + (0.1 if 1 < i < 5 else 0), 0.22, m["cord"], 12, 4))
    gx = x - half - 0.75
    add(gear("winch_cog", (gx, y, z), 2.35, 0.55, 18, m["bare"]))
    add(fk.revolve("winch_cog_hub", (gx - 0.45, y, z), (1, 0, 0), [(0.0, 0.5), (0.05, 0.9), (0.9, 0.9)], m["iron"], 12))
    add(fk.revolve("winch_guard", (gx - 0.55, y, z), (1, 0, 0), [(0.0, 2.75), (1.1, 2.75)], m["yellow"], 26, thickness=0.22, a0=40, a1=150))
    add(gear("winch_pinion", (gx, y + 1.35, z - 2.35), 0.85, 0.7, 8, m["iron"]))
    add(fk.pipe("winch_crank", [(x + half, y + 1.35, z - 2.35), (gx - 0.9, y + 1.35, z - 2.35), (gx - 0.95, y + 0.2, z - 4.1), (gx - 2.2, y + 0.2, z - 4.1)], 0.2,
                m["iron"], bend=0.3, sides=6, steps=2))
    for k, side in enumerate((-1, 1)):
        px = x + side * half
        add(hull(f"winch_arm{k}", [(px + dx, yy, zz) for dx in (-0.2, 0.2) for yy, zz in ((y - 0.6, z - 1.2), (y + 0.6, z - 0.9), (y + 1.85, z - 2.5),
                                                                                          (y + 0.9, z - 2.8))], m["iron"], 0.08))
    rx, ry, rz = ROLLER
    top = HULL.sheer(BOW) + 0.3
    for k, side in enumerate((-1, 1)):
        add(hull(f"roller_cheek{k}", [(rx + side * 0.82 + dx, yy, zz) for dx in (-0.2, 0.2) for yy, zz in ((top - 1.2, BOW - 1.6), (top - 1.2, rz + 1.2),
                 (ry - 0.2, rz + 1.15), (ry + 1.0, rz + 0.5), (ry + 0.95, rz - 0.6), (ry - 0.1, rz - 1.9))], m["iron"], 0.07))
    add(cylinder("roller", ROLLER, ROLLER_R, 1.2, m["beam"], axis="x", segments=12, bevel=0.06))
    add(fk.pipe("roller_pin", [(rx - 1.2, ry, rz), (rx + 1.2, ry, rz)], 0.2, m["bare"], sides=7))
    _, turn, ring_at = anchor()
    tied = Vector(ring_at) + turn @ Vector((0.0, -0.28 * ANCHOR_SCALE, 0.0))
    add(tube("anchor_rope", [(x, y + DRUM_R + 0.2, z + 0.1), tuple(tied)], rope, m["cord"]))


# The cargo's pole across the bare hoop, its height, and how many of the net's meshes go across and along.
NET_POLE, NET = 12.4, (8, 9)


def build_cargo(m):
    """The attachment's cargo: crates, casks and sacks on the bay's floor under one net, which hangs from a pole lashed across the bare hoop, lies
    over the load and is made fast along the right gunwale, to the ribs on the left and to the bow deck's edge."""
    rng, parts = random.Random(7), []
    add = parts.append
    # The load, and what of it the net lies on: (x0, x1, z0, z1, top).
    load = []

    def chest(name, x0, x1, z0, z1, y, top, mat):
        crate(add, name, (x0, y, z0), (x1, top, z1), m[mat], m["iron"], slat=0.42)
        load.append((x0, x1, z0, z1, top + 0.15))

    def barrel(name, x, z, r, h, y=FLOOR):
        cask(add, name, (x, y, z), r, h, m)
        load.append((x - r * 0.85, x + r * 0.85, z - r * 0.85, z + r * 0.85, y + h))

    def sack(name, x, y, z, size, mat, turn):
        bag(add, name, (x, y, z), size, m[mat], m["cord"], turn)
        load.append((x - 1.6, x + 1.6, z - 1.5, z + 1.5, y + size[2]))
    # Highest on the left, where the gap in the side shows it, and lower towards the bow.
    chest("chest0", 1.2, 7.0, 12.4, 17.6, FLOOR, 4.7, "strake")
    chest("chest1", -4.3, 0.7, 12.7, 17.2, FLOOR, 4.3, "beam")
    chest("chest2", 1.9, 6.3, 12.9, 17.1, 4.7, 8.1, "deck")
    chest("chest3", -2.9, 2.5, 18.7, 22.4, FLOOR, 3.4, "deck")
    barrel("barrel0", -6.4, 14.4, 1.75, 3.9)
    barrel("barrel1", 5.0, 20.0, 1.8, 4.1)
    barrel("barrel2", -5.1, 19.6, 1.55, 3.4)
    sacks = ((-1.75, 3.4, 20.5, (5.3, 3.0, 2.1), "sack", 84), (1.35, 3.4, 20.7, (5.2, 3.0, 1.9), "sack", -97),
             (-1.9, 4.3, 14.9, (5.4, 3.4, 2.0), "sack", 8), (-1.3, FLOOR, 24.9, (5.4, 3.4, 2.1), "pelt", 6),
             (3.9, FLOOR, 24.6, (4.6, 3.2, 2.0), "sack", 102), (-5.2, FLOOR, 23.7, (4.6, 3.0, 1.9), "sack", 76))
    for i, (x, y, z, size, mat, turn) in enumerate(sacks):
        sack(f"bag{i}", x, y, z, size, mat, turn)
    # The net's edges, then the net let down on the load between them.
    nu, nv, fine = *NET, 4
    us, vs = nu * fine + 1, nv * fine + 1
    zs = np.linspace(10.15, BOW_DECK_Z - 0.35, vs)
    right, left = np.array([HULL.beam(z) - 1.25 for z in zs]), np.array([HULL.beam(z) - 1.55 for z in zs])
    pole = arch(HOOPS[-1][0], 14.0).x - 0.9
    right[0] = left[0] = pole
    X = np.array([[-right[j] + (right[j] + left[j]) * i / (us - 1) for i in range(us)] for j in range(vs)])
    Z = np.repeat(zs[:, None], us, 1)
    over = np.full((vs, us), FLOOR + 0.2)
    for x0, x1, z0, z1, top in load:
        on = (X > x0 - 0.35) & (X < x1 + 0.35) & (Z > z0 - 0.35) & (Z < z1 + 0.35)
        over[on] = np.maximum(over[on], top + 0.16)
    Y = np.maximum(over, 7.0)
    edge = np.zeros_like(over, bool)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    Y[-1, :] = BOW_DECK + 0.2
    Y[:, 0] = Y[:, -1] = [HULL.sheer(z) + 0.55 for z in zs]
    Y[0, :] = NET_POLE - 0.35 - 0.25 * np.abs(np.sin(np.linspace(0, math.pi * nu, us)))
    # The way down from the pole to the gunwales at its ends.
    for j in range(1, fine + 1):
        k = 1 - j / (fine + 1)
        Y[j, 0] += (Y[0, 0] - Y[j, 0]) * k * k
        Y[j, -1] += (Y[0, -1] - Y[j, -1]) * k * k
    for _ in range(700):
        mean = Y.copy()
        mean[1:-1, 1:-1] = (Y[:-2, 1:-1] + Y[2:, 1:-1] + Y[1:-1, :-2] + Y[1:-1, 2:]) / 4 - 0.02
        Y = np.where(edge, Y, np.maximum(mean, over))

    def at(i, j):
        return (float(X[j, i]), float(Y[j, i]), float(Z[j, i]))
    strands = 0
    for way in (1, -1):
        for start in range(-nv, nu + 1) if way > 0 else range(0, nu + nv + 1):
            line = [(i, j) for j in range(vs) if 0 <= (i := start * fine + way * j) < us]
            if len(line) > fine:
                add(fk.pipe(f"net{strands}", [at(i, j) for i, j in line[::2] + ([line[-1]] if len(line) % 2 == 0 else [])], 0.13, m["cord"], bend=0.05, sides=4,
                            steps=1))
                strands += 1
    rim = [at(i, 0) for i in range(0, us, 2)] + [at(us - 1, j) for j in range(2, vs, 2)]
    rim += [at(i, vs - 1) for i in range(us - 3, -1, -2)] + [at(0, j) for j in range(vs - 3, 0, -2)]
    add(fk.sweep("net_rim", rim, [(math.cos(math.tau * q / 5) * 0.2, math.sin(math.tau * q / 5) * 0.2) for q in range(5)], m["cord"], closed=True,
                 up=(0.05, 1, 0.1)))
    z = HOOPS[-1][0] + 0.75
    add(grained(fk.pipe("net_pole", [(-pole - 1.2, NET_POLE, z), (pole + 1.2, NET_POLE + 0.1, z)], 0.36, m["beam"], sides=8), rng))
    for q, x in enumerate((-arch(HOOPS[-1][0], 14.0).x + 0.45, arch(HOOPS[-1][0], 14.0).x - 0.45)):
        for dy in (-0.2, 0.2):
            add(ring(f"net_lash{q}{dy}", (x, NET_POLE + dy, z - 0.35), (0.15 * dy, 1, 0.1), 0.95, 0.16, m["cord"], 10, 4))
    for i in range(0, us, fine):
        x, y, z_ = at(i, 0)
        add(ring(f"net_hang{i}", (x, NET_POLE + 0.02, z), (1, 0, 0), 0.48, 0.12, m["cord"], 8, 4))
    for q, j in enumerate(range(fine * 2, vs - 1, fine * 2)):
        # Hooks on the right gunwale, turns round the ribs' rope on the left.
        x, y, z_ = at(0, j)
        add(fk.pipe(f"net_hook{q}", [(x - 0.55, y - 0.25, z_), (x - 0.1, y - 0.25, z_), (x + 0.2, y + 0.1, z_), (x + 0.05, y + 0.4, z_), (x - 0.3, y + 0.35, z_)],
                    0.13, m["iron"], bend=0.25, sides=5, steps=1))
    return settled(parts)


def build_turret(m):
    """The attachment's gun pedestal in the middle of the bay: a squared post on crossed sills, braced and strapped with iron, the gun's foot on the
    plate on its head (TURRET); its gunner's stool ahead of it, a sawn cask under a hide; its chest on the right, long bolts in their rests on the
    left."""
    rng, parts = random.Random(31), []
    add = parts.append
    tx, ty, tz = TURRET
    add(grained(fk.bar("sill_along", (0, FLOOR + 0.48, tz - 4.6), (0, FLOOR + 0.48, tz + 2.5), 1.7, 1.24, m["beam"], edge=0.1), rng))
    add(grained(fk.bar("sill_across", (-4.6, FLOOR + 0.47, tz), (4.6, FLOOR + 0.47, tz), 1.7, 1.06, m["beam"], edge=0.1), rng))
    add(grained(fk.bar("post", (0, FLOOR + 0.3, tz), (0, ty - 0.45, tz), 2.5, 2.5, m["strake"], up=(0, 0, 1), edge=0.28), rng))
    for i, (dx, dz) in enumerate(((-4.0, 0), (4.0, 0), (0, -4.0), (0, 2.1))):
        way = Vector((dx, 0, dz)).normalized()
        foot, head = Vector((dx, FLOOR + 1.05, tz + dz)) - way * 0.3, Vector((0, ty - 2.5 if dz < 2 else 3.6, tz)) + way * 1.15
        add(grained(fk.bar(f"brace{i}", tuple(foot), tuple(head), 1.0, 0.95, m["beam"], up=(-way.z, 0, way.x), edge=0.1), rng))
    for i, y in enumerate((3.9, ty - 1.35)):
        add(box(f"band{i}", (-1.37, y - 0.38, tz - 1.37), (1.37, y + 0.38, tz + 1.37), m["iron"], 0.12))
        add(fk.bolts(f"band_bolts{i}", [((sx * 1.37, y, tz + dz), (sx, 0, 0)) for sx in (-1, 1) for dz in (-0.6, 0.6)], m["bare"], 0.2, 0.18))
    add(fk.revolve("head", (0, ty - 0.55, tz), (0, 1, 0), [(0.0, 1.6), (0.06, 2.15), (0.5, 2.15), (0.55, 1.9)], m["iron"], 18))
    add(fk.bolts("head_bolts", [((math.cos(a) * 1.78, ty - 0.02, tz + math.sin(a) * 1.78), (0, 1, 0)) for a in np.arange(0, 6.2, math.tau / 6)], m["bare"], 0.2,
                 0.16))
    for k, (x, z) in enumerate(((-4.1, tz), (4.1, tz), (0, tz - 4.1))):
        # Each sill's end strapped down to the floor.
        across = (0.45, 1.0) if x else (1.0, 0.45)
        add(box(f"sill_strap{k}", (x - across[0], FLOOR - 0.2, z - across[1]), (x + across[0], FLOOR + 1.14, z + across[1]), m["iron"], 0.08))
    cask(add, "stool", (0, FLOOR, GUNNER_Z), 1.85, SEAT_TOP - FLOOR - 0.3, m)
    add(fk.revolve("stool_hide", (0, SEAT_TOP - 0.62, GUNNER_Z), (0, 1, 0), [(0.0, 1.86), (0.36, 1.9), (0.62, 1.5), (0.66, 0.2)], m["pelt"], 12))
    crate(add, "bolt_chest", (-7.3, FLOOR, 16.6), (-4.9, 3.2, 23.8), m["strake"], m["iron"], slat=0.4)
    for i, (y, x) in enumerate(((1.62, 5.6), (1.62, 6.5), (2.35, 6.05))):
        a, b = (x, y, 13.4 + 0.3 * i), (x, y, 24.4 + 0.25 * i)
        add(grained(fk.pipe(f"bolt{i}", [a, b], 0.24, m["strake"], sides=6), rng))
        add(fk.revolve(f"bolt_head{i}", b, (0, 0, 1), [(-0.4, 0.3), (0.0, 0.42), (1.5, 0.05)], m["bare"], 6))
        add(hull(f"bolt_vanes{i}", [(x + dx, y + dy, a[2] + dz) for dx, dy in ((-0.6, 0), (0.6, 0), (0, 0.04), (0, -0.04)) for dz in (0.2, 1.9)], m["pelt"], 0))
    for i, z in enumerate((15.6, 22.2)):
        add(box(f"bolt_rest{i}", (4.9, FLOOR - 0.05, z - 0.45), (7.2, FLOOR + 0.8, z + 0.45), m["beam"], 0.08))
        for x in (5.0, 7.1):
            add(box(f"bolt_peg{i}{x}", (x - 0.2, FLOOR + 0.6, z - 0.3), (x + 0.2, FLOOR + 2.0, z + 0.3), m["beam"], 0.05))
    return settled(parts)
