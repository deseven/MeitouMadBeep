"""What the Ox's bed takes in place of its own stakes, sides and chest: a covered bed, benches and a gun platform. All three are more of the dead
machines its cab comes from: cast skin with a thick rolled rim, iron ribs, and planks and hide where hands made the rest. They stand on the bed's own
floor (ox_salvage.floor) with their feet in its stake pockets.

build_ox.py exports build_cover, build_benches and build_guns. Units and places as in ox_salvage.py; Ox.cs has the benches' seats, the gunners' and
their guns' feet.
"""
import math
import os
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
from blendkit import box, cylinder  # noqa: E402
from formkit import bolts, cut, grid, pipe, prism, revolve, superellipse, sweep  # noqa: E402
from ox_salvage import BED_BACK, BED_TOP, STAKES, block, board, chips, collector, crested, grained, laid, lathe, lump, recast, stake_x  # noqa: E402

SKINS = ("pod", "rim", "inner")


def cast(name, rows, rolled, m, closed, spots=(), holes=(), lay=(0.0, 0.64)):
    """A piece of a pod's skin: a closed section's points swept along `rows` (one row a point of the section), the bands `rolled` (from, to) its worn
    rim; spots: flakes broken off it (chips), holes: cutters, lay: where its texture begins (laid)."""
    ob = fk._ring_solid(name, [*rows, rows[0]], m["pod"], closed, 0)
    along = len(rows[0]) - (0 if closed else 1)
    for k in SKINS[1:]:
        ob.data.materials.append(m[k])
    for f in ob.data.polygons:
        f.material_index = 1 if rolled[0] <= f.index // along < rolled[1] else 0
    cutters = [*([chips(name + "_chips", spots)] if spots else []), *holes]
    if cutters:
        cut(ob, *cutters, solver="MANIFOLD")
        recast(ob, m, SKINS)
    return laid(ob, *lay)


# --- the covered bed --------------------------------------------------------------------------------------------------------------------------

# The cover's section: half its width, where it begins to bend in, its top, its squareness.
VAULT = (12.35, 8.0, 20.4, 2.5)
RING_Z = -34.8


def vault(a, out=0.0):
    """The cover's outline (x, y) at angle a (0 the left side, 90 the top, 180 the right), moved out."""
    w, low, top, n = VAULT
    return superellipse(w + out, 2 * low - top - out, top + out, n, a)


def arch(out, n=24, foot=BED_TOP - 1.3):
    """The outline from the left stake pocket up over to the right one."""
    pts = [vault(180 * i / n, out) for i in range(n + 1)]
    return [(pts[0][0], foot), *pts, (pts[-1][0], foot)]


def crate(name, lo, hi, m, add, mat="wood2"):
    """A crate: a box in a frame of battens."""
    add(grained(block(name, lo, hi, m[mat], 0), 0))
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    for i, y in enumerate((y0 + 0.08, y1 - 0.82)):
        add(grained(block(f"{name}_rail{i}", (x0 - 0.08, y, z0 - 0.3), (x1 + 0.08, y + 0.9, z0 + 0.1), m["wood"], 0.06), 0))
    for i, x in enumerate((x0 - 0.16, x1 - 0.76)):
        add(block(f"{name}_post{i}", (x, y0 + 0.16, z0 - 0.45), (x + 0.92, y1 + 0.16, z0 - 0.1), m["wood"], 0.06))
    for i, z in enumerate((z0 + 0.1, z1 - 1.0)):
        add(grained(block(f"{name}_top{i}", (x0, y1 - 0.05, z), (x1, y1 + 0.3, z + 0.9), m["wood"], 0.06), 0))


def cask(name, x, z, foot, r, h, m, add):
    """A cask on its end: staves with a belly, three hoops."""
    add(revolve(name, (x, foot, z), (0, 1, 0), [(0, 0.05), (0, r * 0.84), (h * 0.25, r * 0.97), (h * 0.5, r), (h * 0.75, r * 0.97), (h, r * 0.84), (h, r * 0.76), (h - 0.35, r * 0.74), (h - 0.35, 0.05)],
                m["wood2"], 14))
    for t, k in ((0.1, 0.9), (0.5, 1.0), (0.9, 0.9)):
        add(lathe(f"{name}_hoop{t}", (x, foot + h * t, z), (0, 1, 0), [(-0.35, r * k - 0.12), (-0.35, r * k + 0.14), (0.35, r * k + 0.14), (0.35, r * k - 0.12)], m["iron"], 14))


def sack(name, p, r, long, along, m, add, mat="canvas"):
    """A full sack lying down."""
    add(revolve(name, p, along, [(0, 0.1), (0.1, r * 0.5), (long * 0.18, r * 0.92), (long * 0.5, r), (long * 0.8, r * 0.9), (long * 0.93, r * 0.45), (long * 0.97, r * 0.22), (long * 1.08, r * 0.34), (long * 1.1, 0.05)], m[mat], 10))


def build_cover(m):
    """Three iron ribs in the stake pockets and, last, a thick rim sawn off a pod, a hide stretched inside them; boards below it; the load shows behind."""
    parts = []
    add = collector(parts)
    n = 24
    for i, z in enumerate(STAKES[:3]):
        rows = [[(x, y, z + dz) for x, y in arch(out, n)] for dz, out in ((-0.7, -1.15), (0.7, -1.15), (0.7, -0.35), (0.4, 0), (-0.4, 0), (-0.7, -0.35))]
        add(crested(fk._ring_solid(f"rib{i}", [*rows, rows[0]], m["iron"], False, 0), 3, n + 2, m["worn"]))
    section = ((1.3, -1.5), (1.55, -0.7), (1.4, 0.1), (0.95, 0.65), (0.2, 0.9), (-0.7, 0.8), (-1.3, 0.4), (-1.65, -0.3), (-1.55, -1.0), (-1.0, -1.55), (0.1, -1.75))
    spots = []
    for a, length, deep in ((21, 2.6, 0.3), (47, 1.6, 0.42), (74, 3.2, 0.32), (113, 2.0, 0.4), (139, 3.0, 0.3), (160, 1.7, 0.4)):
        p, q, r = (Vector((*vault(a + d, 0.55), RING_Z - 0.8)) for d in (0, -3, 3))
        spots.append((p, r - q, Vector((p.x, p.y - 8, 0)).normalized() - Vector((0, 0, 0.6)), length, deep))
    add(cast("ring", [[(x, y, RING_Z + dz) for x, y in arch(out, n + 6)] for dz, out in section], (0, 11), m, False, spots))

    # The hide: slack between the ribs, its lower edges laced to the boards.
    low = 4.6
    zs = [STAKES[0] + (RING_Z - STAKES[0]) * i / 27 for i in range(28)]
    rows = []
    for z in zs:
        t = ((STAKES[0] - z) / 10.4) % 1.0
        row = []
        for i in range(29):
            a = low + (180 - 2 * low) * i / 28
            slack = 0.75 * math.sin(math.pi * t) ** 0.8 * (0.55 + 0.45 * math.sin(math.radians(a)))
            x, y = vault(a, -0.95 - slack + 0.12 * noise.noise(Vector((a * 0.06, z * 0.3, 2))))
            if i in (0, 28):
                y += 0.35 * math.sin(math.pi * ((z * 0.55) % 1.0))
            row.append((x, y, z))
        rows.append(row)
    add(grid("hide", rows, m["hide"], 0.22, outward=(0, 8, -19)))
    # Its front end, closed by the same hide.
    outline = [(-x, y) for x, y in arch(-1.3, 18, BED_TOP)]
    add(prism("hide_front", (0, 0, STAKES[0] - 0.45), (0, 0, 1), outline, 0.12, m["hide"]))
    for side in (-1, 1):
        lace = []
        for i in range(27):
            z = -4.6 - i * 1.13
            lace.append((stake_x(side, 9.0) - side * (0.75 if i % 2 else 0.62), 10.0 if i % 2 else 8.75, z))
        add(sweep(f"lace{side}", lace, [(-0.13, -0.13), (0.13, -0.13), (0.13, 0.13), (-0.13, 0.13)], m["rope"], up=(side, 0, 0)))
        board(f"cover_board{side}0", side, -1.8, -34.2, BED_TOP + 1.1, 2.1, m["wood"], add, 11.0 + side)
        board(f"cover_board{side}1", side, -1.8, -34.2, BED_TOP + 3.05, 1.7, m["wood2"], add, 14.0 + side)
    # The hide's rear flap rolled up under the rim, tied.
    add(pipe("flap", [(*vault(a, -2.2 - 0.12 * math.sin(a * 0.2)), RING_Z + 1.0) for a in range(28, 153, 8)], 0.75, m["hide"], bend=0.4, sides=8, steps=1))
    for a in (40, 72, 108, 140):
        (x, y), (xa, ya), (xb, yb) = vault(a, -2.1), vault(a - 2, -2.1), vault(a + 2, -2.1)
        add(lathe(f"flap_tie{a}", (x, y, RING_Z + 1.0), (xb - xa, yb - ya, 0), [(-0.15, 0.7), (-0.15, 1.02), (0.15, 1.02), (0.15, 0.7)], m["rope"], 10))
    # The tail board, on two straps.
    add(grained(block("cover_tail", (-10.4, BED_TOP - 0.1, BED_BACK - 0.35), (10.4, BED_TOP + 2.9, BED_BACK + 0.35), m["wood"]), 0))
    for x in (-6.2, 6.2):
        add(block(f"tail_strap{x}", (x - 0.55, BED_TOP - 0.5, BED_BACK - 0.55), (x + 0.55, BED_TOP + 2.7, BED_BACK - 0.3), m["iron"], 0.06))
        add(bolts(f"tail_strap_bolts{x}", [((x, BED_TOP + dy, BED_BACK - 0.55), (0, 0, -1)) for dy in (0.6, 2.1)], m["worn"], 0.24, 0.16))

    # The load, close-packed from the floor up to the hide's shoulders.
    t = BED_TOP
    crate("crate0", (1.4, t, -33.6), (9.6, t + 6.4, -26.4), m, add)
    crate("crate1", (1.9, t + 6.75, -32.4), (7.7, t + 10.3, -26.9), m, add, "wood")
    cask("cask0", -7.2, -30.9, t, 2.6, 7.6, m, add)
    cask("cask1", -1.7, -30.2, t, 2.6, 7.6, m, add)
    crate("crate2", (-9.9, t, -26.6), (0.6, t + 8.6, -18.6), m, add, "wood")
    for i, (x, y, z, along) in enumerate(((-7.7, t + 7.6, -31.6, (1, 0.05, 0.2)), (-5.6, t + 8.6, -25.2, (1, 0, -0.15)), (-6.6, t + 8.6, -21.6, (1, 0.04, 0.1)))):
        sack(f"sack{i}", (x, y + 1.4, z), 1.5, 5.4, along, m, add)
    return parts


# --- the benches ------------------------------------------------------------------------------------------------------------------------------

# The left settle's section (x, y): up its inside, round the rolled rim, down the outside; the riders' backs are at x 10.4.
SETTLE = ((8.7, 5.5), (9.9, 6.5), (10.7, 8.6), (11.0, 11.5), (11.15, 14.1), (11.25, 15.3), (11.6, 16.1), (12.2, 16.45), (12.85, 16.2), (13.1, 15.6), (12.85, 15.0), (12.2, 14.3), (11.95, 11.5),
          (11.65, 8.3), (10.6, 5.9), (9.3, 4.9))
SETTLE_ENDS = (-2.9, -34.0)
# The riders' middles along the settles.
PLACES = (-7.2, -14.6, -22.4, -29.8)
CUSHION = BED_TOP + 4.5


def build_benches(m):
    """Two settles along the bed's sides, each a length of pod's skin on its edge with a round port in its back, held by iron ribs from the stake
    pockets; a plank seat on iron feet before each, a cushion and a pad for each of the four riders; steps and a rope behind."""
    parts = []
    add = collector(parts)
    z0, z1 = SETTLE_ENDS
    zs = [z0, z0 - 0.25, z0 - 0.7, z0 - 1.5, z0 - 2.6, z0 - 4.2, -10, -13, -16, -18.5, -21, -24, -27, z1 + 4.2, z1 + 2.6, z1 + 1.5, z1 + 0.7, z1 + 0.25, z1]

    def height(z):
        """The settle's height at z as a share of its middle's: it rounds off to its ends."""
        d = min(1.0, max(0.0, min(z0 - z, z - z1) / 4.6))
        return 0.44 + 0.56 * (1 - (1 - d) ** 2.6) ** (1 / 2.6)
    for side in (-1, 1):
        rows = [[(side * x, BED_TOP + (y - BED_TOP) * height(z), z) for z in zs] for x, y in SETTLE]
        spots = [(Vector((side * 12.75, BED_TOP + (16.1 - BED_TOP) * height(z), z)), (0, 0, 1), (side * 0.7, 0.7, 0), length, deep)
                 for z, length, deep in (((-6.1, 2.8, 0.32), (-16.0, 1.7, 0.42), (-25.8, 3.2, 0.3), (-28.4, 1.4, 0.45)) if side < 0 else ((-9.2, 1.8, 0.4), (-12.4, 3.0, 0.3), (-23.7, 2.0, 0.4)))]
        circle = [(1.95 * math.cos(math.tau * i / 24), 1.95 * math.sin(math.tau * i / 24)) for i in range(24)]
        hole = prism("port_cut", (side * 11.5, 11.3, -18.5), (1, 0, 0), circle, 2.5)
        add(cast(f"settle{side}", rows, (4, 11), m, False, spots, [hole], (0.2 * side, 0.45)))
        add(lathe(f"settle_port{side}", (side * 11.45, 11.3, -18.5), (side, 0, 0), [(-0.75, 1.75), (0.45, 1.75), (0.8, 2.0), (0.9, 2.45), (0.7, 2.8), (0.2, 2.95), (-0.75, 2.9)], m["rim"], 22))
        for i, z in enumerate(STAKES):
            k = height(z)
            line = [(side * x, y0 + (y - y0) * k, z) for y0, (x, y) in ((BED_TOP, p) for p in ((12.05, 4.2), (12.1, 6.4), (12.35, 9.0), (12.55, 11.6), (12.8, 14.2)))]
            add(sweep(f"settle_rib{side}{i}", line, [(-0.65, -0.45), (0.65, -0.45), (0.65, 0.2), (0.35, 0.45), (-0.35, 0.45), (-0.65, 0.2)], m["iron"], up=(side, 0, 0)))
            add(bolts(f"settle_bolts{side}{i}", [((line[k][0] + side * 0.42, line[k][1], z), (side, 0, 0)) for k in (1, 3)], m["worn"], 0.3, 0.22))
        # The seat: two planks along on feet; cushions and pads.
        for i, (xa, xb) in enumerate(((5.9, 7.9), (8.0, 10.2))):
            add(grained(block(f"seat{side}{i}", (side * xa, CUSHION - 1.15, z0 - 1.2 - 0.3 * i), (side * xb, CUSHION - 0.5, z1 + 1.4 + 0.4 * i), m["wood"] if i else m["wood2"], 0.1), 2))
        for i, z in enumerate((-4.6, -10.9, -18.5, -26.1, -32.2)):
            add(lump(f"seat_foot{side}{i}", [(side * x, y, z + dz) for dz in (-0.4, 0.4) for x, y in ((6.2, CUSHION - 1.15), (10.2, CUSHION - 1.15), (10.0, BED_TOP), (8.2, BED_TOP))], m["iron"], 0.1))
        for i, z in enumerate(PLACES):
            z += 0.12 * ((i * 7) % 3 - 1)
            add(fk.bevel(box(f"cushion{side}{i}", (min(side * 5.8, side * 10.2), CUSHION - 0.5, z - 2.9), (max(side * 5.8, side * 10.2), CUSHION, z + 2.9), m["leather"], 0), 0.22, 2))
            add(fk.bevel(box(f"pad{side}{i}", (min(side * 10.45, side * 11.15), CUSHION + 2.2, z - 2.7), (max(side * 10.45, side * 11.15), CUSHION + 5.0, z + 2.7), m["leather"], 0), 0.22, 2))
    # The way in: two steps off the tail beam, a rope across, hooked on the settles' ends.
    for x in (-8.6, -4.0):
        add(sweep(f"way_in{x}", [(x, 1.2, -36.4), (x, 0.6, -38.2), (x, -3.4, -38.6)], [(-0.3, -0.25), (0.3, -0.25), (0.3, 0.25), (-0.3, 0.25)], m["iron"], up=(1, 0, 0)))
    for i, (y, z) in enumerate(((0.2, -38.3), (-3.4, -38.7))):
        add(grained(block(f"way_in_tread{i}", (-9.3, y - 0.3, z - 1.1), (-3.3, y + 0.3, z + 0.9), m["wood"]), 0))
    ends = [(side * 11.6, BED_TOP + 5.4, z1 + 0.5) for side in (-1, 1)]
    for side, p in zip((-1, 1), ends):
        add(lathe(f"rope_ring{side}", p, (0, 0.2, 1), [(-0.14, 0.4), (-0.14, 0.7), (0.14, 0.7), (0.14, 0.4)], m["worn"], 10))
    add(pipe("way_in_rope", [ends[0], (-5.6, BED_TOP + 3.9, z1 + 0.2), (1.5, BED_TOP + 3.6, z1 + 0.1), (7.2, BED_TOP + 4.3, z1 + 0.3), ends[1]], 0.2, m["rope"], bend=3, sides=5, steps=3))
    # A cask of water at the bed's head, lying in a cradle.
    r = 2.1
    add(revolve("water", (-3.3, BED_TOP + r + 0.5, -4.4), (1, 0, 0), [(0, 0.05), (0, r * 0.82), (1.6, r * 0.97), (3.3, r), (5.0, r * 0.97), (6.6, r * 0.82), (6.6, 0.05)], m["wood2"], 14))
    for dx, k in ((0.7, 0.93), (5.9, 0.93)):
        add(lathe(f"water_hoop{dx}", (-3.3 + dx, BED_TOP + r + 0.5, -4.4), (1, 0, 0), [(-0.35, r * k - 0.12), (-0.35, r * k + 0.16), (0.35, r * k + 0.16), (0.35, r * k - 0.12)], m["iron"], 14))
        add(grained(block(f"water_cradle{dx}", (-3.3 + dx + (0.9 if dx < 3 else -1.7), BED_TOP - 0.1, -6.4), (-3.3 + dx + (1.7 if dx < 3 else -0.9), BED_TOP + 1.2, -2.4), m["wood"]), 2))
    return parts


# --- the gun platform -------------------------------------------------------------------------------------------------------------------------

# The two nests: their middles, half length and half width on the bed's floor and from the gunner's floor up, the top of the parapet (the rear one's
# under the front gun's barrel).
NESTS = (((-9.9, 6.9, 10.5), (-9.9, 6.9, 10.9), 12.6), ((-30.2, 5.5, 9.4), (-31.45, 6.5, 10.3), 16.3))
# The gunners' floors and their guns' feet (8.3 over the floor, 3.5 behind the gunner's point): the front gun's muzzle stays behind the pod, the rear
# gun swings over the front one's tail.
GUNS = ((BED_TOP, -13.3), (10.5, -34.7))


def nest_at(k, a, y, out=0.0, n=2.7):
    """The point (x, z) of the k-th nest's outside at angle a and height y, moved out."""
    foot, top, _ = NESTS[k]
    t = min(1.0, max(0.0, (y - BED_TOP) / 4.6))
    z, long, wide = (p + (q - p) * t for p, q in zip(foot, top))
    return superellipse(wide + out, z - long - out, z + long + out, n, a)


def round_nest(name, k, section, mat, count=40):
    """A closed section [(out, y)] all the way round a nest."""
    rows = [[(x, y, z) for i in range(count) for x, z in (nest_at(k, 360 * i / count, y, out),)] for out, y in section]
    return fk._ring_solid(name, [*rows, rows[0]], mat, True, 0)


def nest(k, m, add):
    """A gunner's nest: ribs off a dead machine's shell set round on a sill, a dark skin behind them, their upper ends grasping the parapet: the sawn end
    of a pod with its band."""
    (mid, *_), y1, foot = NESTS[k][1], NESTS[k][2], BED_TOP
    add(round_nest(f"nest_sill{k}", k, ((-1.5, foot - 0.1), (0.2, foot - 0.1), (0.2, foot + 0.7), (-1.5, foot + 0.7)), m["iron"]))
    heights = (foot, foot + 4.6, y1 - 3.6)[0 if k else 1:]
    inner, outer = ([(out, y) for y in heights] for out in (-1.05, -0.6))
    add(round_nest(f"nest_skin{k}", k, [*inner, *outer[::-1]], m["dark"]))
    count = 24
    for i in range(count):
        a = 360 * (i + 0.5) / count
        (xa, za), (xb, zb) = nest_at(k, a - 1.5, y1), nest_at(k, a + 1.5, y1)
        out = Vector((zb - za, 0, xa - xb)).normalized()
        x, z = nest_at(k, a, y1)
        if out.dot(Vector((x, 0, z - mid))) < 0:
            out = -out
        line = [(nest_at(k, a, y, o), y) for o, y in ((-0.45, foot + 0.4), *(((-0.45, foot + 4.6),) if k else ()), (-0.4, y1 - 4.4), (0.25, y1 - 3.5), (0.45, y1 - 1.75))]
        ob = sweep(f"nest_rib{k}{i}", [(x, y, z) for (x, z), y in line], [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.25), (0.28, 0.5), (-0.28, 0.5), (-0.5, 0.25)], m["iron"], up=out)
        add(crested(ob, 3, len(line) - 1, m["worn"]))
    section = ((-1.15, y1 - 3.7), (-1.2, y1 - 0.25), (-1.0, y1), (-0.1, y1), (0.12, y1 - 0.25), (0.12, y1 - 1.0), (0.7, y1 - 1.15), (0.75, y1 - 1.6), (0.1, y1 - 1.75), (0.05, y1 - 3.7))
    spots = []
    for a, length, deep in (((24, 2.4, 0.4), (81, 3.2, 0.36), (133, 1.6, 0.5), (171, 2.8, 0.42), (214, 1.8, 0.5), (292, 3.0, 0.36)),
                            ((8, 1.7, 0.5), (62, 2.8, 0.4), (120, 2.0, 0.5), (187, 3.0, 0.4), (262, 2.2, 0.46), (331, 1.6, 0.5)))[k]:
        (x, z), (xa, za), (xb, zb) = nest_at(k, a, y1, 0.05), nest_at(k, a - 3, y1, 0.05), nest_at(k, a + 3, y1, 0.05)
        along = Vector((xb - xa, 0, zb - za)).normalized()
        away = Vector((x, 0, z - mid)).normalized()
        spots.append((Vector((x, y1 - 0.05, z)), along, away + Vector((0, 1, 0)), length, deep))
    add(cast(f"parapet{k}", [[(x, y, z) for i in range(48) for x, z in (nest_at(k, 7.5 * i, y1, out),)] for out, y in section], (2, 5), m, True, spots))


def build_guns(m):
    """Two nests one behind the other, the rear one high enough for its gun to turn over the front one's tail: in each a stool and a post for a gun; the
    rounds in a chest between them."""
    parts = []
    add = collector(parts)
    for k in range(2):
        nest(k, m, add)
    # The rear nest's floor: planks across from wall to wall.
    z, long, wide = NESTS[1][1]
    n = 7
    for i in range(n):
        za, zb = z - long + 1.0 + (2 * long - 2.0) * i / n, z - long + 1.0 + (2 * long - 2.0) * (i + 1) / n
        half = (wide - 1.2) * (1 - min(1.0, max(abs(za - z), abs(zb - z)) / (long - 0.4)) ** 2.7) ** (1 / 2.7)
        add(grained(block(f"nest_plank{i}", (-half, 9.7, za + 0.05), (half, GUNS[1][0] - 0.06 * (i % 2), zb - 0.05), m["wood" if i % 3 else "wood2"], 0.08), 0))
    for k, (floor, z) in enumerate(GUNS):
        # The gun's post.
        add(revolve(f"post{k}", (0, floor, z), (0, 1, 0), [(-0.1, 0.05), (-0.1, 2.0), (0.5, 2.0), (0.8, 1.15), (6.6, 0.85), (7.4, 1.0), (7.8, 1.55), (8.3, 1.55), (8.3, 0.05)], m["iron"], 16))
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, s = math.cos(a), math.sin(a)
            add(lump(f"post_web{k}{i}", [(c * r - s * w, y, z + s * r + c * w) for w in (-0.25, 0.25) for r, y in ((0.7, floor + 0.3), (2.0, floor + 0.3), (0.7, floor + 4.2))], m["iron"], 0))
        add(bolts(f"post_bolts{k}", [((1.7 * math.cos(math.tau * i / 4), floor + 0.5, z + 1.7 * math.sin(math.tau * i / 4)), (0, 1, 0)) for i in range(4)], m["worn"], 0.28, 0.25))
        # The gunner's stool.
        sz = z + 3.3
        add(revolve(f"stool{k}", (0, floor + 3.4, sz), (0, 1, 0), [(0, 0.05), (0, 1.7), (0.3, 1.95), (0.75, 1.95), (1.05, 1.6), (1.12, 0.05)], m["leather"], 16))
        add(cylinder(f"stool_plate{k}", (0, floor + 3.3, sz), 1.75, 0.3, m["iron"], axis="y", segments=14, bevel=0))
        add(cylinder(f"stool_stem{k}", (0, floor + 1.6, sz), 0.4, 3.4, m["worn"], axis="y", segments=8, bevel=0))
        add(cylinder(f"stool_foot{k}", (0, floor + 0.15, sz), 1.3, 0.3, m["iron"], axis="y", segments=12, bevel=0.08))
    # Clamps from the floor's edges over the nests' sills.
    for side in (-1, 1):
        for k, z in ((0, -8.4), (0, -11.4), (1, -28.8), (1, -31.6)):
            x = nest_at(k, 0, BED_TOP, 0.1)[0]
            add(sweep(f"clamp{side}{z}", [(side * 12.0, 4.0, z), (side * 12.0, 6.5, z), (side * (x - 0.9), 6.5, z)], [(-0.7, -0.25), (0.7, -0.25), (0.7, 0.25), (-0.7, 0.25)], m["worn"], up=(side, 0.5, 0), edge=0.06))
    # Between the nests: the rounds in an iron-bound chest that is the step to the rear one, spare bolts lashed on it.
    t = BED_TOP
    add(grained(block("rounds", (-7.4, t, -22.8), (4.2, t + 3.1, -18.4), m["wood2"]), 0))
    add(grained(block("rounds_lid", (-7.6, t + 3.15, -23.0), (4.4, t + 3.9, -18.2), m["wood"]), 0))
    for x in (-5.8, 2.6):
        add(block(f"rounds_band{x}", (x - 0.5, t + 0.1, -23.15), (x + 0.5, t + 4.05, -18.05), m["iron"], 0.08))
    for i, (y, z) in enumerate(((4.4, -19.5), (4.4, -20.5), (4.4, -21.5), (5.25, -20.0), (5.25, -21.0))):
        x0 = -6.4 + 0.5 * ((i * 3) % 4)
        add(pipe(f"spare{i}", [(x0, t + y, z), (x0 + 8.4, t + y, z)], 0.24, m["wood2"], sides=6))
        add(revolve(f"spare_head{i}", (x0 + 8.3, t + y, z), (1, 0, 0), [(0, 0.25), (0.2, 0.45), (2.2, 0.03)], m["worn"], 6))
    for x in (-4.2, 0.4):
        add(sweep(f"spare_tie{x}", [(x, t + 3.95, -19.05), (x, t + 5.0, -19.4), (x, t + 5.65, -20.1), (x, t + 5.65, -20.9), (x, t + 5.0, -21.6), (x, t + 3.95, -21.95)], [(-0.18, -0.1), (0.18, -0.1), (0.18, 0.12), (-0.18, 0.12)],
                  m["rope"], up=(1, 0, 0)))
    add(block("powder", (6.4, t, -22.2), (10.6, t + 3.3, -18.6), m["iron"], 0.15))
    add(pipe("powder_handle", [(7.4, t + 3.2, -20.4), (7.4, t + 4.2, -20.4), (9.6, t + 4.2, -20.4), (9.6, t + 3.2, -20.4)], 0.16, m["worn"], bend=0.4, sides=6, steps=2))
    return parts
