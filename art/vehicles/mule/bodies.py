"""The Mule's attachments (build.py writes them): what stands on its bare frame behind the cab, out of the same hewn beams, boards, sheets and
canvas. Every one brings its own sleepers, bearers and floor (base) and leaves the frame, the rear guards and the stovepipe their room."""
import math

from mathutils import Vector, noise

from common import formkit as fk
from common.blendkit import box, cylinder, hull, torus
from vehicles.mule import parts as mp
from vehicles.mule.plan import *  # noqa: F403

AHEAD, BACK, RIGHT = (0, 0, 1), (0, 0, -1), (-1, 0, 0)
# The bearers' middles along z of what has no better places for them; posts stand on them.
STATIONS = tuple(BED_FRONT - 1.3 - 9.35 * i for i in range(5))
# The walls' outer face, the posts' middles behind them.
SIDE_X, POSTS_X = 11.95, 10.95


def base(m, add, bearers=STATIONS, held=(0, 1, 3, 4)):
    """What an attachment stands on: two hewn sleepers on the frame's rails, bearers across them, clear over the rear guards and showing their ends on
    either side, iron stirrups that hold them down to the rails, and a floor of boards (top at BED_TOP)."""
    for side in (-1, 1):
        add(mp.timber(f"sleeper{side}", (side * RAIL_X, RAIL_TOP + 0.4, BED_FRONT - 0.4), (side * RAIL_X, RAIL_TOP + 0.4, BED_BACK + 0.2), 1.25, 1.0, m["beam"], steps=4))
        x = side * (RAIL_X + 0.78)
        for i in held:
            z = bearers[i]
            add(mp.flat(f"stirrup{side}{i}", [(x, 0.9, z - 0.95), (x, 4.9, z - 0.95), (x, 4.9, z + 0.95), (x, 0.9, z + 0.95)], 0.6, 0.2, m["dark"], X))
            add(box(f"stirrup_foot{side}{i}", (x - 0.4, 0.95, z - 1.25), (x + 0.4, 1.25, z + 1.25), m["dark"], 0.0))
    for i, z in enumerate(bearers):
        add(mp.timber(f"bearer{i}", (-12.2, RAIL_TOP + 1.22, z), (12.2, RAIL_TOP + 1.22, z), 1.3, 1.0, m["beam"], ends=0.2, steps=4))
    mp.planks(add, "floor", (BED_X - 0.4, BED_TOP, BED_FRONT - 0.15), BACK, RIGHT, BED_FRONT - BED_BACK - 0.75, 2 * BED_X - 0.8, 9, m["timber"], t=0.8, ragged=0.1, rough=0.015, steps=3)


def rows_at(at, us, vs):
    return [[at(u, v) for u in us] for v in vs]


def spread(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


# --- the covered bed ------------------------------------------------------------------------------------------------------------------------

def ridge_y(z):
    """The tent's ridge pole's top: crooked, a little lower in its middle."""
    return 21.35 + 0.0016 * (z + 19) ** 2 + 0.12 * math.sin(z * 0.33)


def tent(side_s, z, lift=0.0):
    """The tent's outer face over the bed: side_s from 1 (the left hem) over 0 (the ridge) to -1 (the right hem), at z. It hangs through between the
    rafters and falls straight from the eaves to its hem outside the side boards."""
    s, side = abs(side_s), 1 if side_s >= 0 else -1
    top = ridge_y(z)
    way = ((0.0, 0.0, top + 0.45), (0.17, 3.2, top - 1.35), (0.34, 6.2, 18.1), (0.51, 9.1, 16.35), (0.64, 11.3, 15.15), (0.70, 11.95, 14.3), (0.85, 12.3, 11.6), (1.0, 12.35, 8.7))
    k = next(i for i in range(len(way) - 1) if s <= way[i + 1][0] + 1e-9)
    t = (s - way[k][0]) / (way[k + 1][0] - way[k][0])
    x, y = (way[k][i] + (way[k + 1][i] - way[k][i]) * t for i in (1, 2))
    bay = (STATIONS[0] - z) / 9.35
    slack = max(0.0, 1 - (2 * (bay - math.floor(bay)) - 1) ** 2) if 0 < bay < 4 else 0.0
    slope = math.sin(math.pi * min(1.0, s / 0.64))
    rough = noise.noise(Vector((side_s * 3.1, z * 0.3, 2.0)))
    y += -slack * (0.12 + 0.62 * slope) + 0.16 * rough + lift
    if s > 0.64:
        wall = (s - 0.64) / 0.36
        x += -0.30 * slack * math.sin(math.pi * wall) + 0.16 * wall * math.sin(z * 1.45 + 3 * noise.noise(Vector((z * 0.2, side, 5)))) + lift
        y += wall * 0.45 * noise.noise(Vector((z * 0.35, side * 3.0, 7.0)))
    return side * x, y, z


def covered_bed(m):
    """The covered bed: boards nailed on stakes, over them a tent of four widths sewn together, laid over a ridge pole on crossed rafters and roped
    down; its back rolled up halfway over a tailgate held by a bar."""
    parts = []
    add = parts.append
    base(m, add)
    wood, beam = m["timber"], m["beam"]
    eaves = 14.15
    for side in (-1, 1):
        for i, z in enumerate(STATIONS):
            add(mp.timber(f"stake{side}{i}", (side * POSTS_X, 4.4, z), (side * (POSTS_X + 0.05), eaves - 0.2, z), 1.05, 1.05, beam, up=Z))
            head = (side * -1.1, ridge_y(z) + 0.62, z) if i in (0, 4) else (side * 0.1, ridge_y(z) - 0.1, z)
            dz = {0: 0.5, 4: -0.95}.get(i, 0.0) + side * 0.2
            add(mp.pole(f"rafter{side}{i}", [(side * 11.2, eaves + 0.25, z + dz), (side * 5.8, 17.7, z + dz), (head[0], head[1], z + dz)], 0.3, beam, bend=2.0, sides=6, steps=2))
        add(mp.pole(f"eaves{side}", [(side * 11.1, eaves + 0.1, 0.6), (side * 11.2, eaves + 0.15, -12.0), (side * 11.05, eaves, -26.0), (side * 11.15, eaves + 0.1, -40.1)], 0.36, beam, bend=3.0, sides=6))
        mp.side_boards(add, f"side{side}", side, SIDE_X, BED_BACK + 0.1, BED_FRONT - 0.1, 4.95, 10.1, 3, wood, at=STATIONS, iron=m["dark"], steps=4, ragged=0.35)
    add(mp.pole("ridge", [(0, ridge_y(0) - 0.4, 0.9), (0.15, ridge_y(-13) - 0.4, -13.0), (-0.1, ridge_y(-27) - 0.4, -27.0), (0, ridge_y(-39) - 0.4, -40.9)], 0.42, beam, bend=3.0, sides=7))
    # The tent, one width a bay, every other one sewn over its neighbours.
    cuts = [0.45, STATIONS[1] + 0.5, STATIONS[2] - 0.6, STATIONS[3] + 0.3, BED_BACK - 0.55]
    us = [1.0, 0.92, 0.85, 0.77, 0.70, 0.64, 0.51, 0.34, 0.17]
    us = us + [0.0] + [-u for u in reversed(us)]
    for i, (z1, z0) in enumerate(zip(cuts, cuts[1:])):
        lap = 0.35 if i % 2 else 0.0
        vs = spread(z1 + (lap if i else 0.0), z0 - (lap if i < 3 else 0.0), 6)
        width = fk.grid(f"tent{i}", rows_at(lambda u, z: tent(u, z, 0.1 * (i % 2)), us, vs), m["cloth" if i != 2 else "canvas"], 0.14, outward=(0, 6, (z0 + z1) / 2))
        add(mp.shaded(width, 0.84, 1.0))
    # Patches, and the ropes over it from the pegs in the side boards.
    for k, (u0, u1, z0, z1) in enumerate(((0.30, 0.52, -14.6, -11.2), (-0.26, -0.44, -33.5, -30.6))):
        add(fk.grid(f"tent_patch{k}", rows_at(lambda u, z: tent(u, z, 0.22), spread(u0, u1, 3), spread(z0, z1, 4)), m["canvas"], 0.05, outward=(0, 6, (z0 + z1) / 2)))
    for i, z in enumerate((STATIONS[1], STATIONS[2], STATIONS[3])):
        over = [tent(u, z + 0.25 * math.sin(4 * u + i), 0.24) for u in (0.98, 0.85, 0.70, 0.64, 0.51, 0.34, 0.17, 0.0, -0.17, -0.34, -0.51, -0.64, -0.70, -0.85, -0.98)]
        add(mp.rope(f"tent_rope{i}", [(12.2, 6.7, z + 0.4), *over, (-12.2, 6.7, z - 0.4)], 0.13, m["rope"], bend=0.3, sides=5, steps=1))
        for side in (-1, 1):
            add(mp.timber(f"peg{side}{i}", (side * 11.7, 6.6, z + side * 0.4), (side * 12.75, 6.75, z + side * 0.4), 0.42, 0.42, beam, steps=1))
    # Ahead a plain end behind a headboard; behind the gable's cloth and the flap rolled up under it, tied to the eaves.
    mp.planks(add, "head", (-11.3, 4.95, BED_FRONT - 0.05), X, Y, 22.6, 5.2, 3, wood, t=0.4, nailed=(0.6, 11.3, 22.0), iron=m["dark"], steps=3)
    def gable(z, low, name, mat):
        def at(u, v):
            y = low + (ridge_y(z) + 0.1 - low) * v
            half = 11.6 if y < 14.6 else 11.6 * (ridge_y(z) + 0.3 - y) / (ridge_y(z) + 0.3 - 14.6)
            return u * half, y, z + 0.25 * noise.noise(Vector((u * 3, v * 2, z)))
        add(fk.grid(name, rows_at(at, spread(-1, 1, 6), [0, 0.45, 0.62, 0.8, 1.0] if low < 12 else spread(0, 1, 4)), mat, 0.12, outward=(0, 14, -19)))
    gable(0.0, 9.4, "tent_front", m["cloth"])
    gable(BED_BACK + 0.35, 14.2, "tent_back", m["cloth"])
    rows, n = [], 12
    for k in range(n + 1):
        u = k / n
        x = -10.7 + 21.4 * u
        tied = min(abs(x - b) for b in (-7.2, 0.2, 7.0))
        r = 0.86 * (1 - 0.15 * math.exp(-(tied / 0.7) ** 2)) * (0.9 if k in (0, n) else 1.0)
        y = 13.7 - 0.35 * math.sin(math.pi * u) - 0.12 * math.sin(u * 11)
        rows.append([(x, y + r * math.sin(a) * (1 + 0.1 * noise.noise(Vector((a, u * 6, 1)))), BED_BACK - 0.35 + r * math.cos(a)) for a in (math.tau * i / 10 for i in range(10))])
    add(fk.capped("flap", rows, m["canvas"]))
    for i, x in enumerate((-7.2, 0.2, 7.0)):
        add(mp.wrap(f"flap_tie{i}", (x, 13.75 - 0.35 * math.sin(math.pi * (x + 10.7) / 21.4), BED_BACK - 0.35), X, Y, (0.80, 0.80), 3, 0.11, m["rope"], corners=8))
    # The tailgate: boards on two irons, a bar through loops across it.
    z = BED_BACK - 0.15
    mp.planks(add, "tailgate", (11.2, 5.1, z), RIGHT, Y, 22.4, 4.9, 3, wood, nailed=(2.8, 19.6), iron=m["dark"], steps=3)
    for x in (-8.4, 8.4):
        add(mp.flat(f"gate_iron{x}", [(x, 4.6, z - 0.12), (x, 10.1, z - 0.12)], 0.85, 0.2, m["dark"], X))
        add(mp.flat(f"gate_loop{x}", [(x, 7.0, z - 0.1), (x, 7.0, z - 1.15), (x, 8.5, z - 1.15), (x, 8.5, z - 0.1)], 0.7, 0.18, m["dark"], X))
    add(mp.pole("gate_bar", [(-11.9, 7.75, z - 0.65), (0, 7.85, z - 0.7), (11.7, 7.7, z - 0.6)], 0.4, beam, sides=7))
    return parts


# --- the passenger box ----------------------------------------------------------------------------------------------------------------------

def bench(m, add, name, x, z):
    """A seat for one looking ahead: two boards on edge, a seat board, a cushion (its middle at (x, z), its top 4.5 over the floor), two boards at its
    back. Its legs stand forward and its back is thin: the feet of the one behind reach under it, their knees to its stiles."""
    top, wood = BED_TOP + 4.5, m["timber"]
    for dx in (-2.15, 2.15):
        add(mp.timber(f"{name}_side{dx}", (x + dx, BED_TOP - 0.05, z + 0.3), (x + dx * 0.97, top - 1.1, z), 0.45, 2.0, wood, up=Z, steps=1))
        add(mp.timber(f"{name}_stile{dx}", (x + dx, top - 1.0, z - 2.15), (x + dx, top + 5.9, z - 2.9), 0.6, 0.34, wood, up=Z, steps=1))
    add(mp.timber(f"{name}_board", (x - 2.6, top - 0.85, z - 0.2), (x + 2.6, top - 0.85, z - 0.2), 4.0, 0.5, wood, steps=1))
    add(hull(f"{name}_cushion", [(x + sx * a, y, z + sz * b) for sx in (-1, 1) for sz in (-1, 1) for (y, a, b) in ((top - 0.65, 2.3, 1.95), (top - 0.2, 2.45, 2.1), (top, 2.1, 1.75))], m["hide"], 0.0))
    for k, y in enumerate((top + 2.2, top + 4.7)):
        add(mp.timber(f"{name}_back{k}", (x - 2.75, y, z - 2.0 - 0.107 * (y - top)), (x + 2.75, y, z - 2.0 - 0.107 * (y - top)), 0.3, 1.9, wood, up=(0, 1, -0.107), steps=1))


def roof_section(lift=0.0):
    """The passenger box's roof over x: low arched, its edges bent down a little."""
    out = []
    for x in (-12.5, -11.6, -8.6, -5.4, -2.0, 2.0, 5.4, 8.6, 11.6, 12.5):
        y = 22.15 - 1.35 * (x / 11.6) ** 2 - (0.5 if abs(x) > 12 else 0.0)
        out.append((x, y + lift))
    return out


def passenger_box(m):
    """The passenger box: a long hut like the cab: hewn posts on the bearers, walls of boards and lapped sheets to the riders' chests, a pole along the
    openings over them that holds them in, shutters on sticks and rolled canvas for the weather, a low arched roof of lapped sheets under two poles
    roped down; inside a seat either side of the aisle in each of five rows; the doorway behind, two steps under it."""
    parts = []
    add = parts.append
    base(m, add)
    wood, beam, dark = m["timber"], m["beam"], m["dark"]
    sill, head = 11.6, 20.0
    z0, z1 = BED_BACK + 0.1, BED_FRONT - 0.35
    for side in (-1, 1):
        # Flat ones: the riders' shoulders pass them by a finger.
        for i, z in enumerate(STATIONS):
            add(mp.timber(f"post{side}{i}", (side * (POSTS_X + 0.06), 4.4, z), (side * (POSTS_X + 0.06), head - 0.4, z), 0.88, 1.15, beam, up=Z, rough=0.03, steps=2))
        add(mp.timber(f"header{side}", (side * POSTS_X, head + 0.05, 0.95), (side * POSTS_X, head, -39.4), 1.25, 1.1, beam, steps=4))
        add(mp.timber(f"ledge{side}", (side * 11.45, sill + 0.25, 0.6), (side * 11.45, sill + 0.2, -39.0), 1.5, 0.65, beam, steps=4))
        add(mp.pole(f"guard_pole{side}", [(side * 11.75, 15.0, 0.7), (side * 11.85, 15.2, -13.0), (side * 11.7, 14.9, -26.0), (side * 11.8, 15.1, -39.2)], 0.3, beam, bend=3.0, sides=6))
        for i in (0, 2, 4):
            add(mp.wrap(f"guard_tie{side}{i}", (side * 11.3, 15.05, STATIONS[i]), Y, X, (0.85, 0.62), 3, 0.12, m["rope"]))
    # The walls, no two bays the same.
    a, b, c = (STATIONS[1] - 0.5, STATIONS[2] - 0.5, STATIONS[3] + 0.5)
    mp.side_boards(add, "wall_left0", 1, SIDE_X, a, z1, 4.9, sill, 4, wood, at=STATIONS[:2], iron=dark, steps=2)
    add(mp.side_sheet("wall_left1", 1, SIDE_X + 0.38, b - 0.1, a + 0.7, 4.7, sill + 0.1, m["old"], t=0.35, warp=0.05, nx=4, ny=3))
    mp.side_boards(add, "wall_left2", 1, SIDE_X, z0, b + 0.3, 4.9, sill, 4, wood, at=STATIONS[2:], iron=dark, steps=3)
    mp.side_boards(add, "wall_right0", -1, SIDE_X, b, z1, 4.9, sill, 4, wood, at=STATIONS[:3], iron=dark, steps=3)
    add(mp.side_sheet("wall_right1", -1, SIDE_X + 0.38, STATIONS[3] - 0.6, b + 0.7, 4.7, sill + 0.05, m["dun"], t=0.35, warp=0.05, nx=4, ny=3))
    mp.side_uprights(add, "wall_right2", -1, SIDE_X, z0, STATIONS[3] - 0.2, 4.7, sill, 5, wood, at=(6.0, 10.8), iron=dark, steps=1)
    add(mp.nails("sheet_nails", [(SIDE_X + 0.4, y, z) for y in (5.6, 8.2, 10.8) for z in (a - 0.2, STATIONS[2] + 0.4)], X, dark, 0.2, 0.14))
    add(mp.nails("sheet_nails2", [(-SIDE_X - 0.4, y, z) for y in (5.6, 8.2, 10.8) for z in (STATIONS[2] - 0.4, STATIONS[3] + 0.2)], (-1, 0, 0), dark, 0.2, 0.14))
    # The ends' planks reach up under the roof's arch, the outer ones less far.
    for k, (x, top, w, n) in enumerate(((-12.05, 19.9, 4.6, 2), (-7.45, 21.1, 14.9, 4), (7.45, 19.9, 4.6, 2))):
        mp.planks(add, f"front{k}", (x, top, BED_FRONT - 0.05), DOWN, X, top - 4.9, w, n, wood, t=0.4, steps=1, nailed=(top - 19.4, top - 11.9), iron=dark)
    # Behind: boards either side of the doorway, its posts, the beam over it, a curtain tied to one of them.
    for k, (x, top, w) in enumerate(((11.85, 19.9, 4.3), (7.55, 21.1, 4.15), (-3.4, 21.1, 4.15), (-7.55, 19.9, 4.3))):
        mp.planks(add, f"back{k}", (x, top, BED_BACK - 0.05), DOWN, RIGHT, top - 5.1, w, 2, wood, steps=2, nailed=(top - 19.4, top - 12.0), iron=dark)
    for side in (-1, 1):
        add(mp.timber(f"jamb{side}", (side * 3.45, 5.0, BED_BACK + 0.35), (side * 3.45, head, BED_BACK + 0.35), 0.95, 1.0, beam, up=Z, steps=2))
    add(mp.timber("lintel", (-11.9, head - 0.2, BED_BACK + 0.35), (11.9, head - 0.1, BED_BACK + 0.35), 1.1, 1.2, beam, steps=3))
    rows = []
    for y, r in ((19.0, 1.15), (16.5, 1.05), (13.2, 0.7), (12.4, 0.62), (11.6, 0.78), (9.0, 1.0), (7.2, 1.12)):
        rows.append([(2.55 + 0.5 * (y > 13) + r * 1.15 * math.cos(q) * (1 + 0.16 * math.sin(5 * q + y)), y, BED_BACK - 0.15 + r * 0.7 * math.sin(q) * (1 + 0.16 * math.cos(4 * q + y))) for q in (math.tau * i / 11 for i in range(11))])
    add(fk.capped("curtain", rows, m["canvas"]))
    add(mp.wrap("curtain_tie", (2.65, 12.4, BED_BACK - 0.15), Y, X, (0.62, 0.42), 3, 0.11, m["rope"], corners=8))
    for k, (y, z) in enumerate(((2.45, -1.35), (-0.95, -2.3))):
        add(mp.timber(f"door_step{k}", (-3.2, y, BED_BACK + z), (3.2, y, BED_BACK + z), 1.9, 0.6, wood, steps=1))
    for x in (-2.7, 2.7):
        add(mp.flat(f"door_iron{x}", [(x, 4.3, BED_BACK + 0.6), (x, 4.2, BED_BACK - 0.35), (x, 2.05, BED_BACK - 0.5), (x, 2.05, BED_BACK - 2.3), (x, -1.35, BED_BACK - 2.7), (x, -1.35, BED_BACK - 1.4)], 0.6, 0.22, dark, X))
    # The roof: sheets lapped from the front back (the stovepipe stands before the first), held down by two poles along it that are roped to the
    # headers.
    cuts = (0.0, -7.4, -15.6, -23.4, -31.6, -39.7)
    for i, (za, zb) in enumerate(zip(cuts, cuts[1:])):
        add(mp.bent(f"roof{i}", roof_section(0.18 * (i % 2)), zb - 0.5, za + 0.5, m[("old", "dun", "old", "old", "dun")[i]], 0.32, crumple=0.12, nz=3))
    for side in (-1, 1):
        y = 22.15 - 1.35 * (6.6 / 11.6) ** 2 + 0.62
        add(mp.pole(f"roof_pole{side}", [(side * 6.4, y, 1.7), (side * 6.8, y + 0.1, -12.0), (side * 6.5, y, -26.0), (side * 6.9, y + 0.05, -40.2)], 0.36, beam, bend=3.0, sides=6))
    for i, z in enumerate((-4.6, -19.6, -34.4)):
        way = [(12.1, 19.9, z), (12.65, 20.4, z + 0.2), (7.4, 22.35, z), (6.6, 22.75, z), (5.6, 22.35, z), (-5.6, 22.35, z + 0.3), (-6.6, 22.75, z + 0.3), (-7.4, 22.35, z + 0.3), (-12.65, 20.4, z), (-12.1, 19.9, z)]
        add(mp.rope(f"roof_rope{i}", way, 0.13, m["rope"], bend=0.4, sides=5, steps=1))
    for i, z in enumerate(STATIONS):
        for side in (-1, 1):
            add(mp.pole(f"rafter{side}{i}", [(side * 11.3, 20.55, z), (0, 21.45, z)], 0.32, beam, sides=6))
    # For the weather: on either side a shutter on a stick, a canvas rolled up under the eaves, one let halfway down.
    turn = math.radians(38)
    for side, za, zb in ((1, STATIONS[1] - 0.8, STATIONS[2] + 0.8), (-1, STATIONS[2] - 0.8, STATIONS[3] + 0.8)):
        s, c = math.sin(turn), math.cos(turn)
        hx, hy = 11.75, 19.35
        corner = (side * hx, hy, zb if side > 0 else za)
        mp.planks(add, f"shutter{side}", corner, (0, 0, side), (side * s, -c, 0), za - zb, 4.9, 3, wood, t=0.42, ragged=0.15, steps=1)
        for z in (za - 1.4, zb + 1.4):
            add(mp.flat(f"shutter_iron{side}{z}", [(side * (hx - 0.4), hy + 0.35, z), (side * (hx + 0.12), hy + 0.12, z), (side * (hx + 4.4 * s + 0.1), hy - 4.4 * c + 0.12, z)], 0.65, 0.2, dark))
        z = (za + zb) / 2
        add(mp.pole(f"shutter_stick{side}", [(side * 11.5, sill + 0.5, z + 0.5), (side * (hx + 4.3 * s - 0.2), hy - 4.3 * c - 0.2, z)], 0.24, beam, sides=5))
    for name, side, za, zb in (("roll0", -1, 0.0, -8.6), ("roll1", 1, -20.6, -27.6), ("roll2", -1, -30.2, -37.4)):
        rows = [[(side * 12.05 + 0.62 * math.cos(q) * (1 + 0.1 * math.sin(3 * q + k)), 18.75 - 0.1 * math.sin(math.pi * k / 6) + 0.66 * math.sin(q), za + (zb - za) * k / 6) for q in (math.tau * i / 8 for i in range(8))] for k in range(7)]
        add(mp.shaded(fk.capped(name, rows, m["canvas"]), 0.8, 1.0))
        for z in (za - 1.6, zb + 1.6):
            add(mp.wrap(f"{name}_tie{z}", (side * 11.95, 18.75, z), Z, X, (0.72, 0.72), 2, 0.1, m["rope"], corners=8))
    blind = lambda u, v: (12.05 + 0.18 * math.sin(u * 14) * v + 0.25 * noise.noise(Vector((u * 4, v * 3, 3))), 19.2 - 5.0 * v + 0.15 * math.sin(u * 7), -29.4 - 8.0 * u)
    add(fk.grid("blind", rows_at(blind, spread(0, 1, 7), spread(0, 1, 4)), m["cloth"], 0.1, outward=(0, 16, -33)))
    add(mp.pole("blind_bar", [(12.1, 14.15, -29.0), (12.1, 14.2, -37.9)], 0.24, beam, sides=5))
    # Inside: the seats, and rope loops to hold on by on a pole under the ridge.
    for row, z in enumerate(BUS_ROWS):
        for i, x in enumerate((-BUS_X, BUS_X)):
            bench(m, add, f"seat{row}{i}", x, z)
    add(mp.pole("ridge", [(0, 21.35, 0.2), (0.1, 21.3, -19.0), (0, 21.35, -38.6)], 0.3, beam, sides=6))
    for i, z in enumerate((-6.5, -14.5, -22.0, -30.0)):
        add(mp.rope(f"loop{i}", [(0.3, 21.2, z), (0.75, 19.4, z + 0.1), (0.35, 18.3, z), (-0.35, 18.3, z), (-0.7, 19.4, z - 0.1), (-0.3, 21.2, z)], 0.12, m["rope"], bend=0.4, sides=4, steps=1))
    return parts


# --- the gun platform -----------------------------------------------------------------------------------------------------------------------

def gun_platform(m):
    """The gun platform: a stockade of hewn planks in iron bands that steps up toward the back with its three floors, so each gunner sits behind it to
    the waist and every gun swings clear over it, the front one over the cab's side of it too; for each a post hewn out of a trunk with an iron
    head for the gun, and a stump with a cushion before it; a gap in the back with a ladder up to it."""
    parts = []
    add = parts.append
    ends = (0.45, TIERS[0][2], TIERS[1][2], BED_BACK + 0.1)
    bearers = (-0.7, -6.6, TIERS[0][2], -19.2, TIERS[1][2], -31.8, -38.1)
    base(m, add, bearers, held=(0, 2, 4, 6))
    wood, beam, dark = m["timber"], m["beam"], m["dark"]
    tops = (13.3, 14.5, 15.7)
    for side in (-1, 1):
        for i, top in enumerate(tops):
            za, zb = ends[i], ends[i + 1]
            mp.side_uprights(add, f"logs{side}{i}", side, SIDE_X, zb, za, 4.75, top, 6, beam if i == 1 else wood, t=0.95, ragged=0.32, gap=0.05, rough=0.045, shade=(0.70, 1.0), steps=2)
            for k, y in enumerate((6.9, top - 2.0)):
                x = side * (SIDE_X + 0.05)
                add(mp.flat(f"band{side}{i}{k}", [(x, y, za + (0.1 if i == 0 else -0.05)), (x, y - 0.05, (za + zb) / 2), (x, y, zb + (0.05 if i < 2 else -0.1))], 0.85, 0.2, dark, Y))
                add(mp.nails(f"band_nails{side}{i}{k}", [(side * (SIDE_X + 0.15), y, za - 1.1 - 2.17 * j) for j in range(6)], (side, 0, 0), m["steel"], 0.2, 0.15, 5))
    # Thinner ahead: the first gunner's toes reach to it.
    mp.planks(add, "logs_front", (-11.6, tops[0], BED_FRONT), DOWN, X, 8.5, 23.2, 8, wood, t=0.6, ragged=0.3, rough=0.045, steps=1)
    for name, x1, w, n, top in (("left", 11.6, 9.1, 4, tops[2]), ("gap", 2.5, 5.0, 2, 11.2), ("right", -2.5, 9.1, 4, tops[2] + 0.2)):
        mp.planks(add, f"logs_back_{name}", (x1, top, BED_BACK), DOWN, RIGHT, top - 4.75, w, n, wood, t=0.95, ragged=0.3, rough=0.045, steps=2, shade=(0.70, 1.0))
    for k, (y, x) in enumerate(((6.9, 11.95), (13.7, 11.95))):
        for side in (-1, 1):
            add(mp.flat(f"band_back{side}{k}", [(side * x, y, BED_BACK - 0.05), (side * 2.6, y, BED_BACK - 0.05)], 0.85, 0.2, dark, Y))
    add(mp.flat("band_back", [(2.5, 9.6, BED_BACK - 0.05), (-2.5, 9.6, BED_BACK - 0.05)], 0.85, 0.2, dark, Y))
    # The upper floors: boards across on their own beams, a hewn edge at each step up.
    for i in (1, 2):
        y, za, zb = TIERS[i]
        zb = max(zb, BED_BACK + 0.9)
        mp.planks(add, f"floor{i}", (-11.0, y, za - 0.1), X, BACK, 22.0, za - zb, 6, wood, t=0.6, ragged=0.05, rough=0.015, steps=1)
        add(mp.timber(f"edge{i}", (-10.95, y - 0.42, za + 0.1), (10.95, y - 0.42, za + 0.1), 0.9, 0.9, beam, steps=2))
        mp.planks(add, f"riser{i}", (-10.9, TIERS[i - 1][0], za + 0.3), X, Y, 21.8, 1.9, 1, wood, t=0.4, steps=1)
    # Each gun's post and its gunner's stump.
    for i, ((y, _, _), gz) in enumerate(zip(TIERS, GUNNER_ZS)):
        tz, ty = gz - 1.5 - TURRET_BEHIND, y + TURRET_UP
        add(mp.timber(f"gun_post{i}", (0, y - 0.1, tz), (0, ty - 0.5, tz), 2.7, 2.7, beam, up=Z, chamfer=0.75, taper=0.16, steps=3, shade=(0.85, 1.0)))
        for a in (45, 135, 225, 315):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            add(mp.timber(f"gun_brace{i}{a}", (3.1 * c, y - 0.05, tz + 3.1 * s), (1.0 * c, y + 4.2, tz + 1.0 * s), 0.8, 0.8, beam, up=(-s, 0, c), steps=1))
        for k, (dy, r) in enumerate(((4.6, 1.42), (6.9, 1.32))):
            add(fk.revolve(f"gun_band{i}{k}", (0, y + dy, tz), Y, [(-0.35, r - 0.2), (-0.35, r + 0.08), (0.35, r + 0.05), (0.35, r - 0.2)], dark, segments=12))
        add(fk.revolve(f"gun_head{i}", (0, ty, tz), Y, [(-0.75, 0.6), (-0.7, 1.7), (-0.42, 2.0), (-0.08, 2.0), (0.0, 1.85)], m["steel"], segments=16))
        add(mp.nails(f"gun_bolts{i}", [(1.45 * math.cos(math.radians(a)), ty - 0.02, tz + 1.45 * math.sin(math.radians(a))) for a in range(30, 390, 60)], Y, dark, 0.24, 0.16))
        add(fk.revolve(f"stump{i}", (0, y - 0.05, gz), Y, [(0.0, 1.85), (0.5, 1.65), (3.7, 1.6), (3.9, 1.5)], m["staves"], segments=12))
        add(fk.revolve(f"stump_cushion{i}", (0, y + 3.8, gz), Y, [(0.0, 1.6), (0.15, 1.8), (0.5, 1.8), (0.7, 1.5)], m["hide"], segments=12))
    # A chest for what they shoot on the lowest and the highest floor.
    for i, (x, z, y) in enumerate(((7.9, -7.6, TIERS[0][0]), (-7.9, -33.6, TIERS[2][0]))):
        chest(m, add, f"chest{i}", x, y, z)
    # The ladder: two poles with rungs lashed on, into the gap.
    for side in (-1, 1):
        add(mp.pole(f"ladder{side}", [(side * 1.75, -2.6, BED_BACK - 3.4), (side * 1.7, 4.5, BED_BACK - 2.0), (side * 1.65, 13.4, BED_BACK - 0.55)], 0.32, beam, sides=6))
    for k in range(6):
        y = -1.0 + 2.25 * k
        z = BED_BACK - 3.4 + 2.85 * (y + 2.6) / 16.0
        add(mp.pole(f"rung{k}", [(-2.5, y, z - 0.35), (2.5, y + 0.1, z - 0.35)], 0.24, beam, sides=5))
    for side in (-1, 1):
        for k in (0, 5):
            y = -1.0 + 2.25 * k
            add(mp.wrap(f"rung_tie{side}{k}", (side * 1.7, y + 0.05, BED_BACK - 3.4 + 2.85 * (y + 2.6) / 16.0 - 0.15), Y, X, (0.4, 0.5), 3, 0.1, m["rope"]))
    add(mp.rope("gap_rope", [(3.0, 14.6, BED_BACK - 0.2), (1.2, 13.9, BED_BACK - 0.3), (-1.0, 13.8, BED_BACK - 0.3), (-3.0, 14.7, BED_BACK - 0.2)], 0.16, m["rope"], bend=1.0, sides=5))
    return parts


def chest(m, add, name, x, y, z):
    """A chest of boards in two irons, its long side along z, its foot on y."""
    w, h, l = 3.4, 2.5, 6.6
    for side in (-1, 1):
        for k in range(2):
            add(mp.timber(f"{name}_side{side}{k}", (x + side * (w / 2 - 0.2), y + 0.62 + 1.2 * k, z - l / 2), (x + side * (w / 2 - 0.2), y + 0.62 + 1.2 * k, z + l / 2), 0.4, 1.17, m["timber"], steps=1, shade=(0.72, 0.95)))
        add(mp.timber(f"{name}_end{side}", (x - w / 2 + 0.3, y + 1.22, z + side * (l / 2 - 0.4)), (x + w / 2 - 0.3, y + 1.22, z + side * (l / 2 - 0.4)), 0.4, 2.3, m["timber"], steps=1))
    for k in (-1, 1):
        add(mp.timber(f"{name}_lid{k}", (x + k * 0.92, y + h + 0.15, z - l / 2 - 0.2), (x + k * 0.92, y + h + 0.15, z + l / 2 + 0.2), 1.8, 0.4, m["timber"], steps=1, shade=(0.8, 1.0)))
    for dz in (-2.0, 2.0):
        e = w / 2 + 0.1
        add(mp.flat(f"{name}_iron{dz}", [(x - e, y + 0.2, z + dz), (x - e - 0.1, y + h + 0.42, z + dz), (x + e + 0.1, y + h + 0.42, z + dz), (x + e, y + 0.2, z + dz)], 0.7, 0.18, m["dark"]))


# --- the fuel tank --------------------------------------------------------------------------------------------------------------------------

def shell(angle, grow=0.0):
    """The point (x, y) of the vessel's section at an angle (degrees, 0 its underside, 90 its left side), grown outward."""
    a = math.radians(angle)
    return (VESSEL_X + grow) * math.sin(a), VESSEL_AT - (VESSEL_Y + grow) * math.cos(a)


def fuel_tank(m):
    """The fuel tank: an oval vessel of five courses of plate riveted over one another, lying in hewn saddles under iron straps, between the posts and
    poles of a corral; planks to walk on along its back, a manhole with its lid, a ladder; low behind the outlet with its cock and a coil of hose."""
    parts = []
    add = parts.append
    saddles = (-4.4, -14.6, -24.8, -35.0)
    base(m, add, (-1.0, *saddles[1:3], -37.9, -8.6), held=(0, 1, 2, 3))
    wood, beam, dark = m["timber"], m["beam"], m["dark"]
    z0, z1 = VESSEL_Z
    n = 30

    def loop(z, grow, seed=0.0):
        out = []
        for k in range(n):
            x, y = shell(360 * k / n, grow + 0.09 * noise.noise(Vector((k * 0.5, z * 0.4, seed))))
            out.append((x, y, z))
        return out

    cuts = spread(z1 - 0.8, z0 + 0.8, 5)
    for i, (za, zb) in enumerate(zip(cuts, cuts[1:])):
        over = i % 2 == 1
        a, b, g = za + (0.55 if over else 0.0), zb - (0.55 if over else 0.0), 0.14 if over else -0.06
        course = fk.capped(f"course{i}", [loop(a, -0.5), loop(a, g), loop((a * 2 + b) / 3, g, i), loop((a + b * 2) / 3, g, i), loop(b, g), loop(b, -0.5)], m[("old", "old", "dun", "old", "old")[i]])
        add(mp.shaded(course, 0.85, 1.0))
        if over:
            for k, z in enumerate((a - 0.32, b + 0.32)):
                add(fk.bolts(f"rivets{i}{k}", [((*shell(q, 0.14), z), (math.sin(math.radians(q)), -math.cos(math.radians(q)), 0)) for q in range(60, 301, 12)], m["steel"], 0.2, 0.14, 5))
    for name, a, b in (("head_front", z1 - 0.9, z1), ("head_back", z0 + 0.9, z0)):
        d = 1 if b > a else -1
        add(fk.capped(name, [loop(a, -0.1), loop(b - 0.45 * d, -0.25), loop(b - 0.12 * d, -0.9), loop(b, -1.8)], m["old"]))
    # A patch over a leak.
    add(fk.grid("tank_patch", [[(*shell(q, 0.22), z) for q in spread(68, 104, 4)] for z in spread(-22.8, -17.2, 3)], m["rust"], 0.16, outward=(0, VESSEL_AT, -20)))
    add(fk.bolts("patch_rivets", [((*shell(q, 0.22), z), (math.sin(math.radians(q)), -math.cos(math.radians(q)), 0)) for q, z in ((71, -22.4), (71, -20), (71, -17.6), (101, -22.4), (101, -20), (101, -17.6), (86, -22.4), (86, -17.6))], m["steel"], 0.2, 0.14, 5))
    # Its saddles: a beam across with a block cut to its curve on either end, a strap over its back.
    for i, z in enumerate(saddles):
        add(mp.timber(f"saddle{i}", (-9.9, BED_TOP + 0.55, z), (9.9, BED_TOP + 0.55, z), 1.7, 1.3, beam, steps=2))
        for side in (-1, 1):
            curve = [shell(q, -0.3) for q in (35, 48, 60, 70)]
            pts = [(side * x, y) for x, y in curve] + [(side * 9.7, curve[-1][1]), (side * 9.7, BED_TOP + 1.0), (side * 4.6, BED_TOP + 1.0)]
            add(hull(f"block{i}{side}", [(x, y, z + dz) for x, y in pts for dz in (-0.7, 0.7)], beam, 0.0))
        add(mp.flat(f"strap{i}", [(*shell(q, 0.32), z) for q in spread(66, 294, 14)], 1.0, 0.2, dark))
        add(mp.nails(f"strap_bolts{i}", [(side * 9.2, 10.4, z) for side in (-1, 1)], Y, m["steel"], 0.35, 0.5))
    # The corral round it: posts on the bearers, a board low down, two poles along either side.
    posts = (-1.0, -14.6, -24.8, -37.9)
    for side in (-1, 1):
        for i, z in enumerate(posts):
            add(mp.timber(f"post{side}{i}", (side * POSTS_X, 4.4, z), (side * POSTS_X, 16.0 + 0.3 * math.sin(i * 2 + side), z), 1.05, 1.05, beam, up=Z, steps=2))
        mp.side_boards(add, f"side{side}", side, SIDE_X, BED_BACK + 0.1, BED_FRONT - 0.2, 4.95, 6.9, 1, wood, at=posts, iron=dark, steps=3)
        for k, y in enumerate((10.2, 14.4)):
            add(mp.pole(f"rail{side}{k}", [(side * 11.75, y, 0.6), (side * 11.9, y + 0.2, -13.0), (side * 11.7, y - 0.05, -26.0), (side * 11.8, y + 0.1, -39.6)], 0.36, beam, bend=3.0, sides=6))
            for i in (0, 3):
                add(mp.wrap(f"rail_tie{side}{k}{i}", (side * 11.35, y + 0.05, posts[i]), Y, X, (0.9, 0.6), 3, 0.13, m["rope"]))
            add(mp.nails(f"rail_nails{side}{k}", [(side * 12.15, y + 0.05, posts[i]) for i in (1, 2)], (side, 0, 0), dark, 0.22, 0.16))
    # On its back.
    top = VESSEL_AT + VESSEL_Y
    mp.planks(add, "walk", (1.9, top + 0.95, -10.0), BACK, RIGHT, 26.6, 3.8, 2, wood, t=0.45, nailed=(4.6, 14.8, 25.0), iron=dark, steps=3)
    add(fk.revolve("manhole", (0, top - 0.5, -6.3 + 0.2), Y, [(0.0, 2.2), (0.55, 2.1), (1.3, 2.1), (1.3, 1.6)], m["iron"], segments=18))
    add(fk.revolve("manhole_lid", (0, top + 0.75, -6.1), (0.04, 1, 0.03), [(0.0, 2.45), (0.35, 2.45), (0.55, 1.9), (0.6, 0.2)], m["old"], segments=18))
    add(mp.nails("manhole_bolts", [(2.1 * math.cos(math.radians(q)), top + 1.12, -6.1 + 2.1 * math.sin(math.radians(q))) for q in range(0, 360, 60)], Y, m["steel"], 0.26, 0.22))
    add(mp.timber("lid_grip", (-1.3, top + 1.65, -6.1), (1.3, top + 1.65, -6.1), 0.45, 0.45, wood, steps=1))
    add(fk.pipe("vent", [(3.6, top - 0.9, -3.2), (3.6, top + 1.0, -3.2), (3.6, top + 1.2, -4.4)], 0.3, dark, bend=0.6, sides=6, steps=2))
    # Behind: the ladder, the outlet, its cock and the hose.
    for dx in (-1.4, 1.4):
        add(mp.pole(f"ladder{dx}", [(4.9 + dx, -1.6, BED_BACK - 1.9), (4.9 + dx * 0.95, 9.0, BED_BACK - 0.9), (4.9 + dx * 0.9, 18.7, BED_BACK + 0.2)], 0.3, beam, sides=6))
    for k in range(7):
        y = -0.2 + 2.6 * k
        add(mp.pole(f"rung{k}", [(2.9, y, BED_BACK - 2.1 + 2.1 * (y + 1.6) / 20.3), (6.9, y + 0.1, BED_BACK - 2.1 + 2.1 * (y + 1.6) / 20.3)], 0.22, beam, sides=5))
    y = VESSEL_AT - VESSEL_Y + 1.7
    add(fk.pipe("outlet", [(-2.2, y, z0 + 0.4), (-2.2, y, BED_BACK - 1.5), (-2.2, y - 3.4, BED_BACK - 1.6)], 0.45, m["steel"], bend=0.7, sides=8, steps=3))
    add(cylinder("cock", (-2.2, y, BED_BACK - 0.5), 0.8, 0.9, dark, axis="z", segments=10, bevel=0.0))
    add(mp.flat("cock_lever", [(-2.2, y + 0.7, BED_BACK - 0.5), (-2.2, y + 1.25, BED_BACK - 0.5), (-3.9, y + 1.5, BED_BACK - 0.6)], 0.4, 0.2, dark))
    add(mp.timber("hose_peg", (-7.2, 10.6, BED_BACK + 0.9), (-7.2, 10.8, BED_BACK - 1.5), 0.7, 0.7, beam, steps=1))
    for k in range(3):
        add(torus(f"hose{k}", (-7.2 + 0.1 * k, 8.75 - 0.15 * k, BED_BACK - 0.15 - 0.5 * k), 1.9 + 0.06 * k, 0.3, m["hose"], axis="z", segments=16))
    add(box("hose_board", (-9.6, 10.0, BED_BACK + 0.35), (-4.8, 11.4, BED_BACK + 0.8), wood, 0.0))
    return parts
