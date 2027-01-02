"""What stands on the Biter's bed, each a kit of its own: two pews with small gate leaves for backs, two cages of bars full of cargo, a gun deck
over the rear wheels' boxes with a second, smaller gate across it that carries two guns. Space and names as in plan.py."""
import math
import random

from mathutils import Vector, noise

from common.blendkit import box, hull
from common.formkit import bolts, grid, revolve, sweep
from kits.gatekit import beam, corner_bolts, Face, hbeam, lashing, panel, rect, rod, worn
from vehicles.biter.ironwork import band, curve, hoop, portcullis, slot_window, strap_hinge, stripes
from vehicles.biter.plan import BENCH_X, BENCH_ZS, DECK, GUN_FLOOR, GUNS, SIDES, WELL, collector, side_face


def block(name, lo, hi, m, mat, edge=0.08):
    """A square block with plain worn edges."""
    return worn(hull(name, [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], m[mat], 0), m, width=edge)


def cloth(name, path, x0, x1, mat, seed, n=8, wave=0.16, thick=0.16, along_z=False):
    """A hide thrown over something: path [(y, z)] across it, from x0 to x1, its sides uneven; along_z: path [(y, x)], from z to z."""
    columns = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        line = []
        for j, (y, z) in enumerate(path):
            ripple = noise.noise(Vector((x * 0.55, j * 0.5, seed)))
            side = 0.45 * noise.noise(Vector((j * 0.6, seed, i // n * 5.0))) if i in (0, n) else 0
            hem = 1.1 * abs(noise.noise(Vector((x * 0.7, seed, 4.0)))) if j in (0, len(path) - 1) else 0
            p = (x + side, y + wave * ripple - hem, z + wave * ripple)
            line.append((p[2], p[1], p[0]) if along_z else p)
        columns.append(line)
    return grid(name, columns, mat, thick)


def sack(name, at, length, radius, m, mat="hide", turn=0.0, squash=0.72, seed=1):
    """A full sack lying at a game point, its long side turned from x by turn."""
    c, s = math.cos(turn), math.sin(turn)
    rows = []
    for j, (t, r) in enumerate(((-1.12, 0.3), (-1.0, 0.16), (-0.82, 0.72), (-0.4, 1.0), (0.2, 1.02), (0.7, 0.86), (0.95, 0.4), (1.0, 0.05))):
        row = []
        for i in range(11):
            a = math.tau * i / 11
            k = r * radius * (1 + 0.14 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, seed + t * 1.6))))
            along, across, up = t * length / 2, k * math.cos(a), max(-0.62 * radius, k * math.sin(a) * squash)
            row.append((at[0] + along * c - across * s, at[1] + up, at[2] + along * s + across * c))
        rows.append(row)
    return grid(name, rows, m[mat], 0, closed=True)


def crate(name, lo, hi, m, mat="timber", frame="timber", way=0):
    """A nailed crate, a frame of battens round each end; way: its long side along x (0) or z (2)."""
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    w, h, d = (hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2
    parts = [block(name, [a + 0.13 for a in lo], [b - 0.13 for b in hi], m, mat, 0.05)]
    for k in SIDES:
        at = list(mid)
        at[way] += k * ((d if way else w) - 0.6)
        parts += hoop(f"{name}_frame{k}", at, (0, 0, 1) if way else (1, 0, 0), 2 * (w if way else d) - 0.3, 2 * h - 0.3, m, 0.95, 0.15, frame, nuts=False)
    return parts


# --- the pews -----------------------------------------------------------------------------------------------------------------------------

def build_seats(m):
    """Two pews on the wheels' boxes, three riders on each facing in: three baulks for a seat, for backs small leaves nailed together of what boards
    the gate had left over, their old marks in no order, a pipe along the top to hold on to."""
    parts, add, _ = collector(21)
    rng = random.Random(5)
    top = DECK + 4.5
    pitch = BENCH_ZS[0] - BENCH_ZS[1]
    za, zb = BENCH_ZS[0] + pitch / 2, BENCH_ZS[2] - pitch / 2
    paints = {-1: ("blue", "blue", "taupe2", "blue", "timber", "taupe", "timber", "timber", "taupe", "taupe", "blue", "taupe2"),
              1: ("timber", "timber", "blue", "timber", "taupe2", "blue", "blue", "taupe2", "timber", "taupe", "timber", "timber")}
    wide = (za - zb) / 12
    for s in SIDES:
        # Leaning as a rider's back does; across it runs along z, ahead on the left.
        back = Face((s * (BENCH_X + 0.22), top, 0), (0, 0, s), (s * 0.17, 1, 0))
        for z in (za - 0.5, BENCH_ZS[0] - pitch / 2, BENCH_ZS[1] - pitch / 2, zb + 0.5):
            add(beam(f"leg{s}{z}", (s * 6.3, DECK - 0.05, z), (s * 6.3, top - 0.9, z), 0.7, 0.5, m, "iron", up=(1, 0, 0), edge=0.07))
            add(beam(f"bearer{s}{z}", (s * 5.95, top - 0.77, z), (s * 9.35, top - 0.77, z), 0.8, 0.5, m, "iron", edge=0.07))
            add(beam(f"iron{s}{z}", back.at(s * z, -1.0, -0.67), back.at(s * z, 4.35, -0.67), 0.8, 0.3, m, "iron", up=tuple(back.w), edge=0.06))
            if not WELL[0] < z < WELL[1]:
                add(beam(f"rear_leg{s}{z}", (s * 9.0, DECK - 0.05, z), (s * 9.0, top - 0.9, z), 0.7, 0.5, m, "iron", up=(1, 0, 0), edge=0))
        for k in range(3):
            x, j = s * (6.32 + 1.12 * k), rng.uniform(-0.2, 0.2)
            add(beam(f"seat{s}{k}", (x, top - 0.27, za + 0.1 + j), (x, top - 0.27, zb - 0.1 + j), 1.02, 0.5, m, "timber", edge=0.09))
        for k in range(12):
            u, high = s * (za - wide * (k + 0.5)), 3.85 + rng.uniform(-0.5, 0.2)
            shape = rect(u - wide / 2 + 0.05, u + wide / 2 - 0.05, -0.35, high, cuts=(0, 0, 0.8 if k % 5 == 1 else 0, 0.8 if k % 5 == 3 else 0))
            add(panel(f"slat{s}{k}", back, shape, 0.42, m, paints[s][k], border=0, edge=0.1))
            # The marks on the side one sees: the right pew's from outside, the left one's from the bed.
            if k in ((1, 2, 5, 8, 9) if s < 0 else (2, 5, 6, 9)):
                face, at = (back.turned(0.48), -u) if s < 0 else (Face(back.at(0, 0, 0.06), back.u, back.v), u)
                v, way = 1.2 + 1.3 * rng.random(), 1 if k % 2 else -1
                add(panel(f"mark{s}{k}", face, [(at - 0.63, v), (at + 0.63, v + 0.7 * way), (at + 0.63, v + 0.7 * way + 0.95), (at - 0.63, v + 0.95)], 0.14, m, "white", border=0, edge=0))
        for i, z in enumerate(BENCH_ZS):
            a, b = sorted((s * (z - pitch / 2 + 0.25), s * (z + pitch / 2 - 0.25)))
            for v in (0.55, 3.0):
                add(beam(f"ledge{s}{i}{v}", back.at(a, v, -0.56), back.at(b, v, -0.56), 0.28, 0.8, m, "iron", up=tuple(back.v), edge=0.06))
        add(rod(f"grab{s}", back.at(s * (za + 0.15), 4.3, -0.21), back.at(s * (zb - 0.15), 4.3, -0.21), 0.3, m["steel"], 8))
        # A hide over a rider's place.
        z0, z1, mat = (-18.0, -13.4, "hide") if s < 0 else (-23.7, -19.4, "leather")
        over = [back.at(0, v, c)[1::-1] for v, c in ((1.2, 0.17), (2.8, 0.15), (4.0, 0.15), (4.72, -0.2), (4.45, -0.68), (3.2, -0.86), (1.5, -0.86))]
        add(cloth(f"throw{s}", [(top - 0.7, s * 5.5), (top + 0.08, s * 5.75), (top + 0.06, s * 7.4), (top + 0.2, s * 8.65)] + over, z0, z1, m[mat], 4.0 + s, n=6, along_z=True))
    return parts


# --- the cages -----------------------------------------------------------------------------------------------------------------------------

def build_cargo(m):
    """Two cages one behind the other, square posts with bars and boards between them, open above; in them what a town's gate lets out in a day."""
    parts, add, more = collector(22)
    x, high = 7.75, 8.7
    for i, (za, zb, mat) in enumerate(((-7.1, -17.1, "blue"), (-17.95, -28.2, "taupe2"))):
        for s in SIDES:
            for z in (za, zb):
                add(beam(f"post{i}{s}{z}", (s * x, DECK - 0.05, z), (s * x, high + 0.45, z), 0.95, 0.95, m, mat, up=(0, 0, 1), edge=0.13))
            for y in (high, 4.6):
                add(beam(f"rail{i}{s}{y}", (s * x, y, za), (s * x, y, zb), 0.5, 0.75, m, mat if y == high else "iron", edge=0.08))
            face = side_face(s, x + 0.12, (za + zb) / 2)
            for k in range(3):
                u = (k - 1) * 2.55
                add(rod(f"bar{i}{s}{k}", face.at(u, DECK), face.at(u, high), 0.27, m["steel"], 7))
            # Boards across the lower half, the second cage's the other way round.
            for k in range(2):
                add(panel(f"side{i}{s}{k}", side_face(s, x + 0.72, (za + zb) / 2), rect(-5.0, 5.0, 0.75 + k * 1.95, 2.5 + k * 1.95), 0.4, m,
                          ("timber", "taupe") [k] if i else ("taupe", "timber")[k], border=0, edge=0.1))
        for z in (za, zb):
            add(beam(f"across{i}{z}", (-x, high, z), (x, high, z), 0.5, 0.75, m, mat, edge=0.08))
    # What closes the rear one: a piece of portcullis let down between its posts to the tail gate's top.
    grate = Face((0, 0, -28.75), (-1, 0, 0), (0, 1, 0))
    more(portcullis("rear", grate, (-5.4, -1.8, 1.8, 5.4), (6.0, 8.7), m, "steel", radius=0.3, joint=0.52, spike=0.0))
    # The front cage: two big crates, smaller ones on them, sacks; a hide over the right half and the rail, held down by two ropes.
    more(crate("crate0", (-7.0, DECK, -16.4), (-0.5, 5.5, -8.4), m, "timber", "taupe2", 2))
    more(crate("crate1", (0.3, DECK, -16.5), (6.9, 4.3, -10.2), m, "taupe2", "timber", 0))
    more(crate("crate2", (-6.6, 5.5, -15.8), (-3.05, 8.95, -9.2), m, "timber", "taupe2", 2))
    more(crate("crate3", (3.4, 4.3, -16.2), (6.9, 8.2, -11.2), m, "blue", "timber", 2))
    for k, (at, turn, mat) in enumerate((((1.6, 5.35, -12.0), 1.35, "hide"), ((1.9, 5.35, -14.7), 1.7, "leather"), ((1.4, 7.0, -13.3), 1.2, "hide"), ((3.6, 1.6, -8.5), 0.1, "hide"),
                                              ((5.0, 9.1, -13.6), 1.5, "hide"))):
        add(sack(f"sack{k}", at, 4.6, 1.5, m, mat, turn, seed=k * 3 + 1))
    over = [(6.0, -1.7), (8.2, -2.2), (9.3, -2.9), (9.45, -4.7), (9.35, -6.6), (9.35, -7.9), (8.7, -8.4), (6.3, -8.55)]
    add(cloth("cover", over, -16.7, -8.2, m["hide"], 6.0, n=9, wave=0.3, thick=0.2, along_z=True))
    # The rear one: drums with sacks on them, a long crate and on it a bundle of timber that looks out over the tail gate.
    for k, (cx, cz, mat) in enumerate(((-5.4, -20.5, "blue"), (-5.3, -25.4, "burnt"), (-0.95, -20.3, "taupe2"))):
        add(worn(revolve(f"drum{k}", (cx, DECK, cz), (0, 1, 0), [(0, 1.95), (2.0, 1.95), (2.15, 2.13), (2.35, 1.95), (4.2, 1.95), (4.35, 2.13), (4.55, 1.95), (6.5, 1.95), (6.55, 1.75), (6.35, 1.7)],
                         m[mat], 16), m, width=0.05))
        add(worn(revolve(f"bung{k}", (cx + 0.9, DECK + 6.35, cz + 0.5), (0, 1, 0), [(0, 0.42), (0.3, 0.42)], m["steel"], 8), m, width=0.05))
    more(crate("crate4", (1.6, DECK, -27.4), (7.0, 4.9, -18.8), m, "timber", "iron", 2))
    more(crate("crate5", (-2.7, DECK, -27.3), (1.2, 4.6, -23.0), m, "taupe", "timber", 0))
    for k, (at, turn, mat) in enumerate((((-0.8, 5.7, -25.1), 0.2, "hide"), ((-4.9, 8.0, -21.0), 0.5, "hide"), ((-1.6, 8.0, -20.6), 1.9, "leather"))):
        add(sack(f"sack_rear{k}", at, 4.7, 1.55, m, mat, turn, seed=31 + 4 * k))
    rng = random.Random(8)
    for k, (bx, by) in enumerate(((2.3, 5.45), (3.75, 5.5), (5.2, 5.45), (3.0, 6.55), (4.5, 6.6))):
        add(beam(f"baulk{k}", (bx, by, -18.6 + rng.uniform(-0.3, 0.6)), (bx + rng.uniform(-0.15, 0.15), by, -30.6 + rng.uniform(-0.9, 0.9)), 1.35, 1.0, m, "timber", edge=0.1))
    for z in (-20.6, -26.8):
        more(lashing(f"baulk_tie{z}", (3.75, 6.0, z), (0, 0, 1), 4.6, 2.3, m, 2, 0.2))
    # The ropes, over both rails.
    for z in (-10.6, -14.4):
        path = curve([(-8.75, 6.9, z), (-8.72, 8.7, z), (-7.9, 9.65, z), (-4.7, 9.75, z), (-2.7, 9.5, z), (0.6, 8.9, z), (5.0, 9.0 + (1.3 if z < -13 else 0), z),
                      (x - 0.1, high + 0.5, z), (x + 0.42, high + 0.2, z), (x + 0.45, high - 0.9, z)], 1.6)
        ring = [(0.15 * math.cos(math.tau * k / 5), 0.15 * math.sin(math.tau * k / 5)) for k in range(5)]
        add(sweep(f"net{z}", [tuple(p) for p in path], ring, m["rope"], up=(0, 0, 1)))
    return parts


# --- the gun deck -------------------------------------------------------------------------------------------------------------------------

def build_turret(m):
    """A floor over the wheels' boxes, planks either side of a ribbed walkway; across it a small gate, whose two posts stand on the bed and carry the
    guns over everything round them. Ahead of either post its gunner's stool; for cover the cab's wall, the tall leaf, a leaf on the right's rail
    and a low wall behind them."""
    parts, add, more = collector(23)
    gx, foot, gz = GUNS
    f = GUN_FLOOR
    left, right, za, zb = 9.45, -9.95, -6.95, -21.6
    # The floor's bearers, its legs ahead of the wheels' boxes and behind the guns.
    for s in SIDES:
        add(hbeam(f"bearer{s}", [(s * 7.25, f - 1.5, za - 0.2), (s * 7.25, f - 1.5, zb + 0.3)], 1.5, 1.7, m, "iron", flange=0.42, web=0.5, edge=0.1))
        for z in (-8.0, -21.0):
            add(beam(f"leg{s}{z}", (s * 7.25, DECK, z), (s * 7.25, f - 2.1, z), 1.3, 1.3, m, "iron", up=(0, 0, 1), edge=0.12))
        add(beam(f"outer{s}", ((left if s > 0 else right) - s * 0.3, f - 0.22, za), ((left if s > 0 else right) - s * 0.3, f - 0.22, zb), 0.6, 0.5, m, "steel", edge=0.08))
    for i, z in enumerate((za - 0.4, -11.0, -14.6, -18.6, zb + 0.35)):
        end = 7.9 if WELL[0] < z < WELL[1] else 9.1
        add(beam(f"joist{i}", (-end, f - 0.78, z), (end, f - 0.78, z), 0.9, 0.5, m, "iron", edge=0))
    rng = random.Random(9)
    for s in SIDES:
        x0, x1 = 2.35, (left if s > 0 else -right) - 0.62
        w = (x1 - x0) / 5
        for k in range(5):
            x = x0 + w * (k + 0.5)
            add(beam(f"plank{s}{k}", (s * x, f - 0.27 + rng.uniform(-0.06, 0), za + rng.uniform(-0.1, 0.1)), (s * x, f - 0.27, zb + rng.uniform(-0.1, 0.2)), w - 0.1, 0.5, m, "timber", edge=0.07))
    add(block("walk", (-2.25, f - 0.55, zb), (2.25, f - 0.22, za), m, "dark", 0))
    for i in range(14):
        z = za - 0.7 - i * 1.02
        add(beam(f"batten{i}", (-2.0, f - 0.13, z), (2.0, f - 0.13, z), 0.5, 0.28, m, "taupe", edge=0.07))
    add(hbeam("deck_end", [(right, f - 0.95, zb - 0.55), (left, f - 0.95, zb - 0.55)], 1.1, 1.9, m, "blue", flange=0.42, web=0.4, edge=0.12))
    # The small gate: its posts from the bed to the guns, shoes on the floor, the beam across with a hazard board, a knee either end.
    for s in SIDES:
        x = s * gx
        add(hbeam(f"gun_post{s}", [(x, DECK, gz), (x, foot - 0.95, gz)], 2.3, 2.3, m, "blue", up=(0, 0, 1), flange=0.58, web=0.7, edge=0.16))
        # Drawn in below, where the gunner's back is.
        add(worn(revolve(f"gun_flange{s}", (x, foot - 1.0, gz), (0, 1, 0), [(0, 1.2), (0.42, 1.26), (0.55, 1.75), (1.0, 1.75)], m["steel"], 18), m, width=0.1))
        add(bolts(f"gun_bolts{s}", [((x + 1.38 * math.cos(a), foot, gz + 1.38 * math.sin(a)), (0, 1, 0)) for a in (math.tau * (k + 0.5) / 6 for k in range(6))], m["iron"], 0.24, 0.2))
        more(hoop(f"gun_shoe{s}", (x, f + 0.45, gz), (0, 1, 0), 2.3, 2.3, m, 0.95, 0.4, "iron", up=(0, 0, 1), nuts=False))
        for k in SIDES:
            add(worn(hull(f"gun_knee{s}{k}", [(x + d, y, gz + k * e) for d in (-0.25, 0.25) for y, e in ((f - 0.15, 1.3), (f - 0.15, 3.1), (f + 0.5, 3.1), (f + 3.6, 1.3))], m["iron"], 0), m, width=0.08))
        add(beam(f"gun_strut{s}", (s * (gx - 1.0), 8.0, gz), (s * (gx - 3.4), 9.9, gz), 0.8, 0.8, m, "iron", edge=0.09))
        # The stool, a sprung post on a plate, its cushion where the gunner sits, a low back.
        z = gz + 3.5 + 1.5
        add(worn(revolve(f"stool_post{s}", (x, f, z - 0.7), (0, 1, 0), [(0, 1.4), (0.3, 1.4), (0.4, 0.6), (2.2, 0.6), (2.2, 0.42), (3.7, 0.42)], m["steel"], 12), m, width=0.06))
        add(box(f"stool{s}", (x - 1.75, f + 3.7, z - 1.7), (x + 1.75, f + 4.5, z + 1.4), m["leather"], 0.3))
        add(band(f"stool_iron{s}", [(x, f + 3.55, z + 0.9), (x, f + 3.55, z - 3.1), (x, f + 6.6, z - 3.49)], 0.9, 0.24, (1, 0, 0), m, "iron", edge=0))
        add(worn(hull(f"stool_back{s}", [(x + a, y, z - 2.87 - d - 0.13 * (y - f - 5.1)) for a in (-1.55, 1.55) for y in (f + 5.1, f + 7.1) for d in (0, 0.45)], m["leather"], 0), m, "leather", width=0.16))
    add(hbeam("gun_head", [(-gx + 1.0, 10.3, gz), (gx - 1.0, 10.3, gz)], 1.4, 1.7, m, "iron", flange=0.42, web=0.5, edge=0.11))
    for k in SIDES:
        board = Face((0, 10.3, gz + k * 0.95), (k, 0, 0), (0, 1, 0))
        shape = rect(-2.3, 2.3, -1.35, 1.35)
        add(panel(f"gun_board{k}", board, shape, 0.4, m, "dark", border=0, edge=0.1))
        more(stripes(f"gun_stripe{k}", board, rect(-2.12, 2.12, -1.17, 1.17), m, 0.92, 0.86, 0.9 * k))
        add(corner_bolts(f"gun_board_bolts{k}", board, shape, 0.32, m, radius=0.22, lift=0.1))
    # The ammunition's locker between the posts.
    more(crate("locker", (-2.6, f, gz - 3.6), (2.6, f + 3.1, gz - 0.9), m, "blue", "iron", 0))
    # The right side: a rail on three posts, a leaf hung on it beside the gunner's knee.
    rx = right + 0.2
    for z in (za - 0.35, -14.3, zb + 0.1):
        add(beam(f"rail_post{z}", (rx, f - 0.1, z), (rx, f + 6.3, z), 0.6, 0.7, m, "iron", up=(0, 0, 1), edge=0.09))
    for y in (f + 3.4, f + 6.35):
        add(rod(f"side_rail{y}", (rx, y, za - 0.1), (rx, y, zb), 0.3, m["steel"], 8))
    leaf = side_face(-1, -right + 0.37, -11.0)
    shape = rect(-3.75, 3.75, f + 2.15, f + 6.9, cuts=(0, 0, 0.9, 1.3))
    plate = panel("side_leaf", leaf, shape, 0.55, m, "taupe", field="taupe2", border=0.75, sink=0.18, slope=0.2, edge=0.14)
    lip = slot_window("side_slot", plate, leaf, (0.3, f + 4.7), 3.2, 0.85, m, lip=0.38, out=0.28, lift=-0.18)
    more([plate, lip])
    add(corner_bolts("side_bolts", leaf, shape, 0.4, m, radius=0.27))
    more(strap_hinge("side_hinge", leaf, (3.6, f + 3.1), 2.8, 1.1, m, 0.8, 0.26, 0.46, way=-1))
    # Behind: a low wall of two boards under a rail, either side of the ladder down to the bed.
    for i, (a, b) in enumerate(((rx, -1.75), (1.75, 8.0))):
        add(rod(f"back_rail{i}", (a, f + 4.9, zb), (b, f + 4.9, zb), 0.29, m["steel"], 8))
        for k in range(2):
            add(panel(f"back_board{i}{k}", Face(((a + b) / 2, f, zb - 0.42), (-1, 0, 0), (0, 1, 0)), rect(-(b - a) / 2 + 0.05 - 0.2 * k, (b - a) / 2 - 0.05, 0.75 + 1.95 * k, 2.6 + 1.95 * k), 0.4, m,
                      ("taupe", "timber", "timber", "blue")[2 * i + k], border=0, edge=0.1))
        add(bolts(f"back_bolts{i}", [((x, f + y, zb - 0.42), (0, 0, -1)) for x in (a + 0.4, b - 0.3) for y in (1.7, 3.6)], m["steel"], 0.26, 0.2))
        for x in ((b,) if a < 0 else (a, b)):
            add(beam(f"back_post{a}{x}", (x, f - 0.25, zb), (x, f + 5.0, zb), 0.65, 0.65, m, "iron", up=(0, 0, 1), edge=0.08))
    for s in SIDES:
        add(beam(f"ladder{s}", (s * 1.35, f + 0.1, zb - 1.0), (s * 1.35, DECK, zb - 2.9), 0.42, 0.75, m, "iron", up=(0, 0, 1), edge=0.07))
    for i in range(3):
        t = (i + 0.7) / 3.4
        y, z = f + (DECK - f) * t, zb - 1.0 - 1.9 * t
        add(beam(f"rung{i}", (-1.3, y, z), (1.3, y, z), 0.6, 0.3, m, "steel", edge=0.06))
    # On the bed behind it spare bolts for the big guns, tied up, and a crate.
    for k, (x, y) in enumerate(((-6.6, 0.8), (-5.9, 0.8), (-5.2, 0.8), (-6.25, 1.4), (-5.55, 1.4))):
        add(rod(f"bolt{k}", (x, y, -28.2), (x, y, -22.6), 0.25, m["bare" if k % 2 else "steel"], 6, point=0.9))
    for z in (-26.9, -24.3):
        more(hoop(f"bolt_tie{z}", (-5.9, 1.12, z), (0, 0, 1), 2.0, 1.2, m, 0.4, 0.1, "rope", cut=0.3, nuts=False))
    more(crate("spares", (2.6, DECK, -27.6), (6.9, 3.4, -23.4), m, "timber", "iron", 2))
    return parts
