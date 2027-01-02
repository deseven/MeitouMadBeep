"""The Cod's armour: scrap lashed on, and the plates."""
import math
import random

import numpy as np
from mathutils import Vector

from common import formkit as fk
from common.blendkit import box
from common.boatkit import ring
from vehicles.cod.boat import PLATE
from vehicles.cod.plan import FLOOR, GAP, HOOP_BASE, HOOPS, HULL, TANK, TANK_R, forged, plain, plank, rimmed, settled, share, side_at, side_frame
from vehicles.cod.shelter import arch, lean


def hung_at(side, z, y, foot, out):
    """The outside of a sheet hung over the gunwale on side, out off its edge: upright from there up, below it leaning in towards the planking at
    its foot (a game y), a short one only a little: folded sharper than it is thick it couldn't be cut."""
    g, x = HULL.sheer(z), HULL.beam(z) + out
    if y < g:
        x += max((HULL.side(z, foot) + 0.95 - x) / (g - foot), -0.45) * (g - y)
    return Vector((side * x, y, z))


def sheet(add, name, m, mat, side, za, zb, foot, tops, dogs, out=1.0, thick=0.42, slot=0.45, rim="rusty"):
    """A sheet hung over the gunwale on side as the right flank's plate is, by iron dogs at the z of dogs: from foot (a game y) up to tops (its
    height over the gunwale from za to zb). slot: how far up from its foot to the gunwale the dogs' ends go in. Returns the slots' ends."""
    zs = np.linspace(za, zb, max(5, round((zb - za) / 1.7)))
    over = np.interp(zs, np.linspace(za, zb, len(tops)), tops)
    rows = [[tuple(hung_at(side, z, foot + (HULL.sheer(z) - foot) * t, foot, out)) for z in zs] for t in (0.0, 0.35, 0.7, 1.0)]
    rows += [[tuple(hung_at(side, z, HULL.sheer(z) + h * t, foot, out)) for z, h in zip(zs, over)] for t in (0.5, 1.0)]
    plate = fk.grid(name, rows, m[mat], thick, outward=(0, 3, (za + zb) / 2))
    if mat == "iron":
        plain(plate)
    plate = fk.crumple(rimmed(plate, m[rim]), 0.07, 2.4, za)
    places = [(z, foot + (HULL.sheer(z) - foot) * slot) for z in dogs]
    fk.cut(plate, *(fk.prism(f"{name}_slit{q}", tuple(hung_at(side, z, y, foot, out)), (side, 0.12, 0), fk.slit(2.3, 0.95, steps=2), 1.0)
                    for q, (z, y) in enumerate(places)), inside=m[rim])
    add(plate)
    for q, (z, y) in enumerate(places):
        dog(add, f"{name}_dog{q}", m, side, z, HULL.sheer(z) + float(np.interp(z, zs, over)), y, foot, out, thick)
    return [(tuple(hung_at(side, z + d, y - 0.4, foot, out)), 0.8, 2.4) for z, y in places for d in (-1.0, 1.0)]


def dog(add, name, m, side, z, top, slot, foot, out, thick):
    """An iron dog: its foot bolted on the gunwale, up inside a hung sheet, over its top and down the outside, its end turned into the slot."""
    g = HULL.sheer(z) + 0.6
    middle = abs(hung_at(side, z, top, foot, out).x) - thick / 2
    path = [(middle - 2.2, g), (middle - 0.62, g), (middle - 0.62, top - 0.1)] if top > g + 0.5 else [(middle - 2.2, g), (middle - 0.8, max(g, top + 0.2))]
    path += [(middle + math.cos(a) * 0.6, top - 0.05 + math.sin(a) * 0.62) for a in np.radians((150, 110, 70, 30))]
    for y in np.linspace(top - 0.5, slot + 0.55, 4):
        path.append((abs(hung_at(side, z, y, foot, out).x) + 0.25, y))
    x = abs(hung_at(side, z, slot, foot, out).x)
    path += [(x + 0.1, slot + 0.12), (x - thick - 0.35, slot)]
    add(forged(name, [(side * px, py, z) for px, py in path], [(1.15, 0.42)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.22))
    add(fk.bolts(f"{name}_bolts", [((side * (middle - 1.65), g + 0.2, z + dz), (0, 1, 0)) for dz in (-0.28, 0.28)], m["bare"], 0.2, 0.18))


def lashed(add, name, m, z, low, high, side=1, turns=2, width=0.34):
    """Turns of rope at z round two points of a frame's section: from (x, y) low to (x, y) high, its corners."""
    (x0, y0), (x1, y1) = low, high
    for t in range(turns):
        zz = z + (t - (turns - 1) / 2) * width
        path = [(side * x0, y0, zz), (side * x0, y1, zz + 0.1), (side * x1, y1, zz + 0.1), (side * x1, y0, zz)]
        add(fk.sweep(f"{name}{t}", path, [(math.cos(math.tau * q / 5) * 0.16, math.sin(math.tau * q / 5) * 0.16) for q in range(5)], m["cord"], closed=True,
                     up=(0, 0, 1)))


def screen_at(side, z, a, lift):
    """A point lift off the outside of the hoops at z, a degrees up round them from the gunwale on side."""
    p = arch(z, a if side > 0 else 180 - a, lift)
    p.z = z + lean(z) * max(0.0, p.y - HOOP_BASE) / 11
    return p


def build_scrap(m):
    """The scrap plates: a wreck's painted sheet hung over the right gunwale beside the helmsman and an iron one over the left beside the passengers,
    both by dogs; boards that don't match, lashed over the bare ribs, to the hoops on the right, over the hide, and to two stakes over the tank."""
    rng, parts = random.Random(41), []
    add = parts.append
    spots = sheet(add, "scrap_right", m, "skin", -1, -37.4, -27.6, 3.2, (2.1, 2.7, 2.7, 2.6, 1.7), (-35.2, -30.0))
    sheet(add, "scrap_left", m, "iron", 1, -17.0, -9.4, 1.4, (2.9, 3.1, 3.1, 2.2), (-15.3, -11.2))
    # Over the ribs, each a little askew; the ropes hold them to the ribs.
    for i, (za, zb, k0, k1, skew, mat) in enumerate(((9.6, 23.4, 0.665, 0.8, 0.03, "strake"), (15.8, 28.6, 0.85, 0.985, -0.03, "beam"))):
        rows = []
        for q in range(6):
            t = q / 5
            z, dk = za + (zb - za) * t, skew * (t - 0.5)
            rows.append([side_at(1, z, k0 + dk, 0.62), side_at(1, z, k1 + dk, 0.62), side_at(1, z, k1 + dk, 0.16), side_at(1, z, k0 + dk, 0.16)])
        add(plank(f"scrap_gap{i}", rows, m[mat], rng))
        for j in range(5):
            z = GAP[0] + 1.7 + j * (GAP[1] - GAP[0] - 3.4) / 4
            if za + 0.8 < z < zb - 0.8 and (i + j) % 2 == 0:
                dk = skew * ((z - za) / (zb - za) - 0.5)
                a, b = side_at(1, z, k0 + dk - 0.015, 0.82), side_at(1, z, k1 + dk + 0.015, -1.65)
                lashed(add, f"scrap_gap_rope{i}{j}", m, z, a[:2], (b[0], side_at(1, z, k1 + dk + 0.015, 0.82)[1]))
    # Along the hoops over the hide.
    for i, (za, zb, a0, a1, mat) in enumerate(((-22.0, -3.6, 5.2, 12.0, "deck"), (-15.0, 4.0, 13.8, 21.0, "beam"))):
        rows = []
        for z in np.linspace(za, zb, 6):
            rows.append([tuple(screen_at(-1, z, a, lift)) for a, lift in ((a0, 1.65), (a1, 1.55), (a1, 1.1), (a0, 1.2))])
        add(plank(f"scrap_board{i}", rows, m[mat], rng))
        for j, h in enumerate(HOOPS[:4]):
            if za + 0.5 < h[0] < zb - 0.5:
                p, q = screen_at(-1, h[0], a0 - 0.6, 1.85), screen_at(-1, h[0], a1 + 0.6, 0.75)
                lashed(add, f"scrap_board_rope{i}{j}", m, h[0] + 0.1, (-p.x, p.y), (-q.x, q.y), side=-1)
    # Over the tank.
    for i, z in enumerate((-41.8, -29.2)):
        x, y = HULL.beam(z), HULL.sheer(z) + 0.62
        add(forged(f"scrap_stake{i}", [(x - 1.3, y, z), (x + 0.4, y, z), (x + 0.85, y + 0.4, z), (x + 0.9, y + 3.1, z)], [(1.0, 0.44)] * 4, m["iron"],
                   side=(0, 0, 1), chamfer=0.22))
        add(fk.bolts(f"scrap_stake_bolts{i}", [((x - 0.8, y + 0.2, z + dz), (0, 1, 0)) for dz in (-0.25, 0.25)], m["bare"], 0.2, 0.18))
        lashed(add, f"scrap_stake_rope{i}", m, z, (x + 1.8, y + 0.55), (x + 0.55, y + 2.95), width=0.4)
    rows = []
    for z in np.linspace(-43.4, -27.4, 5):
        x, y = HULL.beam(z) + 1.2, HULL.sheer(z) + 0.62
        rows.append([(x + 0.45, y + 0.65, z), (x + 0.45, y + 2.85, z), (x, y + 2.85, z), (x, y + 0.65, z)])
    add(plank("scrap_tank_board", rows, m["beam"], rng))
    return settled(parts), spots


# The plates' screens along the shelter: the angles round the hoops (screen_at) of their boards' edges over the skirt that hangs outside the gunwale, the
# last pair above the slit on the left; how far off the hoops they lie: clear of the hide and its ties on the right.
SCREEN, SCREEN_LIFT = (3.5, 10.5, 17.8, 20.2, 28.6), {1: (0.55, 0.45, 0.4, 0.4, 0.4), -1: (1.5, 1.25, 1.15, 1.15, 1.0)}


def screen_edges(side, z):
    """The boards' edges at z from the skirt's foot outside the gunwale up, points on their inside."""
    foot = Vector((side * (HULL.beam(z) + 1.2), HULL.sheer(z) - 0.95, z))
    edges = [screen_at(side, z, a, lift) for a, lift in zip(SCREEN, SCREEN_LIFT[side])]
    return [foot, foot.lerp(edges[0], 0.5), *edges]


def screen_board(side, zs, low, high, out=0.0):
    """The rows (plank) of a lapped board of the screens over zs, between two of their edges: its foot standing out over the board below."""
    rows = []
    for z in zs:
        a, b = (screen_edges(side, z)[k] for k in (low, high))
        up = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
        n = Vector((up.y, -up.x, 0)) * (1 if up.y * side > 0 else -1)
        a = a - up * 0.22
        rows.append([tuple(a + n * (0.72 + out)), tuple(b + n * (0.46 + out)), tuple(b + n * (0.02 + out)), tuple(a + n * (0.28 + out))])
    return rows


def build_plates(m):
    """The armour plates: a fitted row along both sides. By the stern deck tall iron sheets over the gunwales, on dogs, the tank under them in a shell;
    along the shelter screens of lapped boards on iron stays from outside the gunwale up to the hide, a door in the left one and an iron plate in
    the right, and a breastwork across its front with the way through on the left; iron on the strakes under them; a hatch of boards over the bare
    ribs; a sheet on either side of the bow deck's edge."""
    rng, parts = random.Random(57), []
    add = parts.append
    # The stern.
    for i, (za, zb, dogs) in enumerate(((-43.7, -35.3, (-41.6, -37.2)), (-35.1, -26.2, (-32.8, -28.4)))):
        tops = [12.6 - HULL.sheer(z) for z in np.linspace(za, zb, 5)]
        sheet(add, f"plate_right{i}", m, "iron", -1, za, zb, 2.4, tops, dogs, slot=0.55)
    for i, (za, zb, dogs) in enumerate(((-43.7, -35.9, (-42.0, -37.6)), (-35.7, -26.2, (-33.6, -27.9)))):
        tops = [12.6 - HULL.sheer(z) for z in np.linspace(za, zb, 5)]
        sheet(add, f"plate_left{i}", m, "iron", 1, za, zb, 6.4, tops, dogs, out=1.7, slot=0.45)
    a, b = Vector(TANK[0]), Vector(TANK[1])
    way = (b - a).normalized()
    across = Vector((0, 1, 0)).cross(way).normalized()
    across = across if across.x > 0 else -across
    def round_tank(t, ang, out):
        """A point out off the tank's side, a share t along it and ang degrees up round it."""
        return a.lerp(b, t) + (across * math.cos(math.radians(ang)) + Vector((0, 1, 0)) * math.sin(math.radians(ang))) * (TANK_R + out)

    rows = [[tuple(round_tank(t, ang, 0.75)) for t in np.linspace(0.03, 0.99, 8)] for ang in range(-62, 63, 14)]
    add(fk.crumple(rimmed(plain(fk.grid("tank_shell", rows, m["iron"], 0.38, outward=tuple(a.lerp(b, 0.5)))), m["rusty"]), 0.06, 2.4, 1.0))
    # It hangs from the sheets over it by two straps, their ends turned in under its foot.
    for i, t in enumerate((0.13, 0.86)):
        z = a.lerp(b, t).z
        path = [hung_at(1, z, y, 6.4, 1.7) + Vector((0.22, 0, 0)) for y in (9.0, 7.6, 6.7)]
        path += [round_tank(t, ang, 1.0) for ang in (48, 28, 6, -16, -38, -58)] + [round_tank(t, -72, 0.55)]
        add(forged(f"tank_strap{i}", [(q.x, q.y, z) for q in path], [(1.05, 0.34)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.22))
        add(fk.bolts(f"tank_strap_bolts{i}", [((q.x + 0.15, q.y, z), (1, 0, 0)) for q in (path[0] - Vector((0, 0.45, 0)), path[1] - Vector((0, 0.2, 0)))], m["bare"],
                     0.26, 0.2))
    # The screens.
    ends = (HOOPS[0][0] - 1.6, HOOPS[3][0] + 1.2)
    joints = [h[0] for h in HOOPS[:4]]
    for side in (-1, 1):
        # On the left a slit under the top board.
        for k, (low, high) in enumerate(((0, 1), (1, 2), (2, 3), (3, 4), (5 if side > 0 else 4, 6))):
            first, last = (z + rng.uniform(-0.3, 0.3) for z in ends)
            between = joints[1:3] if side > 0 or k in (2, 3) else joints[1:2]
            if side < 0 and k < 2:
                last = PLATE[0] - 0.3       # from there on the ancient plate hangs
            cuts = [first, *between, last]
            for q, (za, zb) in enumerate(zip(cuts, cuts[1:])):
                door = side > 0 and q == 1 and k < 4
                if side < 0 and k in (2, 3) and q == 1:
                    continue        # the iron plate
                gap = 0.28 if door else 0.05
                zs = np.linspace(za + gap, zb - gap, max(2, round((zb - za) / 3.7) + 1))
                add(plank(f"screen{side}_{k}_{q}", screen_board(side, zs, low, high, 0.2 if door else 0.0), m["strake" if (k + q) % 3 else "beam"], rng, edge=0.07,
                          shade=(0.62, 0.84)))
        for i, h in enumerate(HOOPS[:4]):
            # The stays, from a foot under the skirt up over the boards; the right front one from over the ancient plate's rim.
            edges, path = screen_edges(side, h[0]), []
            for k, p in enumerate(edges):
                q = edges[min(k + 1, len(edges) - 1)] - edges[max(k - 1, 0)]
                up = Vector((q.x, q.y, 0)).normalized()
                n = Vector((up.y, -up.x, 0)) * (1 if up.y * side > 0 else -1)
                path.append(p + n * 0.88 - Vector((0, 0.35 if k == 0 else 0, 0)))
            low = 2 if side < 0 and i == 3 else 0
            add(forged(f"stay{side}_{i}", [tuple(p) for p in path[low:]], [(0.95, 0.36)] * (len(path) - low), m["iron"], side=(0, 0, 1), chamfer=0.2))
            add(fk.bolts(f"stay_bolts{side}_{i}", [(tuple(path[k] + Vector((side * 0.16, 0.05, 0))), (side, 0.25, 0)) for k in (1, 3, 6) if k >= low],
                         m["bare"], 0.24, 0.2))
    z0, z1 = joints[1] + 0.55, joints[2] - 0.55
    rows = [[tuple(Vector(r[c])) for r in screen_board(-1, np.linspace(z0, z1, 6), low, high)] for low, high, c in ((2, 3, 0), (2, 3, 1), (3, 4, 1))]
    plate = fk.crumple(rimmed(plain(fk.grid("screen_plate", rows, m["iron"], 0.4, outward=(0, 9, -9))), m["rusty"]), 0.06, 2.4, 3.0)
    add(plate)
    zs = (z0 + 0.6, (z0 + z1) / 2, z1 - 0.6)
    nails = [r[0] for r in screen_board(-1, zs, 2, 3)] + [r[1] for r in screen_board(-1, zs, 3, 4)]
    add(fk.bolts("screen_nails", [(tuple(Vector(p) + Vector((0, 0.45 if i < 3 else -0.45, 0))), (-1, 0.1, 0)) for i, p in enumerate(nails)], m["bare"], 0.28, 0.24))
    # The door's straps and its ring.
    for i, z in enumerate((joints[1] + 1.7, joints[2] - 1.7)):
        path = [r[c] for (low, high) in ((0, 1), (1, 2), (2, 3), (3, 4)) for r in screen_board(1, (z,), low, high, 0.36) for c in (0, 1)]
        add(forged(f"door_strap{i}", [path[0], path[2], path[4], path[6], path[7]], [(0.8, 0.26)] * 5, m["iron"], side=(0, 0, 1), chamfer=0.2))
    p = Vector(screen_board(1, ((joints[1] + joints[2]) / 2 - 1.2,), 2, 3, 0.3)[0][0]) + Vector((0.1, 0.5, 0))
    add(ring("door_ring", tuple(p), (1, 0.1, 0), 0.5, 0.12, m["bare"], 12, 5))
    # The breastwork, against the back of the shelter's front hoop.
    z = HOOPS[3][0] - 0.95
    for i, (y0, y1) in enumerate(((FLOOR + 0.05, 3.25), (3.35, 5.85), (5.95, 8.75), (8.85, 11.6))):
        xs = [-(HULL.half(z, (y0 + y1) / 2) - 0.25) if y1 < 6.5 else -9.5, -3.2, 3.6 + rng.uniform(-0.3, 0.25)]
        mat = "strake" if i % 2 else "beam"
        add(plank(f"breast{i}", [[(x, y0, z + 0.22), (x, y1, z + 0.22), (x, y1, z - 0.22), (x, y0, z - 0.22)] for x in xs], m[mat], rng, shade=(0.62, 0.84)))
    for i, x in enumerate((-3.4, 2.7)):
        add(box(f"breast_post{i}", (x - 0.45, FLOOR - 0.05, z - 1.05), (x + 0.45, 11.9, z - 0.2), m["beam"], 0.08))
        add(fk.bolts(f"breast_bolts{i}", [((x, y, z + 0.22), (0, 0, 1)) for y in (2.0, 4.7, 7.4, 10.2)], m["bare"], 0.26, 0.2))
    # On the strakes.
    for side, runs in ((-1, ((-25.9, -14.4), (-14.2, -4.2))), (1, ((-25.9, -14.4), (-14.2, -2.6), (-2.4, 9.4)))):
        for i, (za, zb) in enumerate(runs):
            zs = np.linspace(za, zb, 6)
            rows = [[tuple(side_at(side, z, share(z, 0.7) + (share(z, HULL.sheer(z) - 1.25) - share(z, 0.7)) * t, 0.98)) for z in zs] for t in (0.0, 0.5, 1.0)]
            add(fk.crumple(rimmed(plain(fk.grid(f"flank{side}_{i}", rows, m["iron"], 0.42, outward=(0, 2, (za + zb) / 2))), m["rusty"]), 0.06, 2.4, za))
            spots = []
            for zz in (za + 0.8, (za + zb) / 2, zb - 0.8):
                for t in (0.14, 0.86):
                    q, n, _, _ = side_frame(side, zz, share(zz, 0.7) + (share(zz, HULL.sheer(zz) - 1.25) - share(zz, 0.7)) * t, 0.98)
                    spots.append((tuple(q), tuple(n)))
            add(fk.bolts(f"flank_nails{side}_{i}", spots, m["bare"], 0.3, 0.22))
    # The hatch over the ribs: three lapped boards on straps that turn on pins in the strake under them, hooked over the ribs' rope.
    za, zb = GAP[0] + 0.35, GAP[1] - 0.35
    for i, (k0, k1) in enumerate(((0.585, 0.725), (0.71, 0.855), (0.84, 0.99))):
        zs = np.linspace(za, zb, 5)
        add(plank(f"hatch{i}", [[side_at(1, z, k0, 0.92), side_at(1, z, k1, 0.72), side_at(1, z, k1, 0.3), side_at(1, z, k0, 0.42)] for z in zs],
                  m["beam" if i == 1 else "strake"], rng, shade=(0.62, 0.84)))
    for i, z in enumerate((za + 2.6, (za + zb) / 2, zb - 2.6)):
        path = [side_at(1, z, k, o) for k, o in ((0.43, 0.6), (0.5, 0.85), (0.585, 1.05), (0.72, 1.02), (0.86, 1.0), (1.0, 0.92))]
        x, y, _ = path[-1]
        path += [(x - 0.25, y + 0.42, z), (x - 1.0, y + 0.5, z), (x - 1.35, y + 0.1, z)]
        add(forged(f"hatch_strap{i}", path, [(0.95, 0.3)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.2))
        x, y, _ = side_at(1, z, 0.43, 0.62)
        add(fk.pipe(f"hatch_pin{i}", [(x, y, z - 0.95), (x, y, z + 0.95)], 0.3, m["bare"], sides=7))
    # By the bow deck.
    sheet(add, "plate_fore_left", m, "iron", 1, 28.3, 35.6, 2.6, (1.9, 1.9, 1.6, 1.0), (30.8, 33.9))
    sheet(add, "plate_fore_right", m, "iron", -1, 29.9, 35.6, 2.6, (1.9, 1.7, 1.0), (32.6,))
    return settled(parts), []
