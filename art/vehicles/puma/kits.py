"""What the Puma's bed takes, in the manner of the car itself: angle iron bolted to the floor, boards between irons, a strap or a rope where one holds.
Two benches, racks with a load, a gun's pedestal with its gunner's seat. Between the boxes over the wheels the bed is 2 * WELL_X wide, before and behind
them as wide as its walls stand apart; each kit stands on the floor and leaves the walls, the headboard and the tailgate as they are.
"""
import math

from mathutils import Vector as V, noise

from common import formkit as fk
from kits.yardkit import cham
from vehicles.puma.form import BED_FLOOR, REAR_Z, WELL_TOP, WELL_X

# The riders' seat points along the car (the code's, SHIFT further back), and how far to either side of the middle they sit.
BENCH_Z, PLACES, BENCH_HALF = (-11.9, -21.1), (-3.35, 3.35), 5.45
# How high over its point a seat is and where its rider's back rests: art/poses/riders.py's CUSHION, BACK and BACK_LEAN over a low floor.
SEAT_POINT_Y = BED_FLOOR - 2.5
CUSHION = SEAT_POINT_Y + 4.5
# The top of the gun's pedestal, over the rear axle: the code's mount.
PEDESTAL_TOP = 6.8


def back(z, h):
    """Where the back of whoever sits at the seat point z is, at the height h."""
    return z - 0.42 - (h - CUSHION - 1.5) * math.tan(math.radians(5))


def foot(y, m, name, x, z, w=0.62):
    """A plate under an iron's foot, bolted to the floor."""
    y.block(name, (x - w, BED_FLOOR - 0.06, z - w), (x + w, BED_FLOOR + 0.1, z + w), m["dark"], 0.05)
    y.bolts(f"{name}_bolt", [(x + 0.34, BED_FLOOR + 0.1, z - 0.3), (x - 0.34, BED_FLOOR + 0.1, z + 0.3)], (0, 1, 0), m["steel"], 0.17, 0.12)


def hide_over(y, m, name, x, z, half, seat_top):
    """A hide thrown over a bench's place: down over its front, along the seat, up the back and over its top edge; its sides wavy as it was cut."""
    line = [(4.24, seat_top - 0.62), (4.22, seat_top - 0.1), (3.9, seat_top + 0.17), (2.4, seat_top + 0.2), (0.9, seat_top + 0.18), (0.12, seat_top + 0.32)]
    line = [(z + a, h) for a, h in line]
    line += [(back(z, h) - 0.02, h) for h in (2.5, 3.6, 5.0, 6.0)] + [(back(z, 6.4) - 0.3, 6.45), (back(z, 6.4) - 0.72, 6.4), (back(z, 6.0) - 0.92, 5.9), (back(z, 5.0) - 0.94, 5.1)]
    widths = [0.72, 0.86, 0.97, 1.0, 0.94, 0.9, 0.93, 0.96, 0.9, 0.86, 0.84, 0.82, 0.76, 0.6]
    rows = []
    for (zz, h), w in zip(line, widths):
        w0, w1 = (half * w * y.rng.uniform(0.9, 1.06) for _ in range(2))
        rows.append([(x - w0, h - 0.02, zz), (x - w0 * 0.5, h + 0.03, zz), (x + w1 * 0.1, h + 0.02, zz), (x + w1 * 0.55, h + 0.03, zz), (x + w1, h - 0.02, zz)])
    y.rub(fk.grid(name, rows, m["hide"], 0.17, outward=(x, -30, z - 14)), 0.05, worn=0.1)


def bench(y, m, name, z):
    """A bench for two looking ahead, its seat point at z: three frames of angle iron bolted to the floor, three boards on them behind a nose of flat iron, two
    boards up the back, which leans as the riders do, a hide strapped over each place, and over the back a pipe for the hands of whoever sits
    behind it."""
    iron, steel, timber = m["iron"], m["steel"], m["timber"]
    top = CUSHION - 0.36          # the boards' top; the hide is over it
    rail = 7.4
    post = lambda h: back(z, h) - 0.72
    for x in (-BENCH_HALF + 0.3, 0.0, BENCH_HALF - 0.3):
        s = 1 if x > 0 else -1
        y.iron(f"{name}_post{x}", [(x, BED_FLOOR + 0.05, post(BED_FLOOR)), (x, rail, post(rail))], (-s, 0, 0), (0, 0, -1), iron, w=0.85, t=0.2)
        y.iron(f"{name}_leg{x}", [(x, BED_FLOOR + 0.05, z + 3.5), (x, top - 0.52, z + 3.5)], (-s, 0, 0), (0, 0, -1), iron, w=0.8, t=0.2)
        y.iron(f"{name}_bearer{x}", [(x + s * 0.06, top - 0.43, z + 3.6), (x + s * 0.06, top - 0.43, post(top) + 0.02)], (-s, 0, 0), (0, -1, 0), iron, w=0.8, t=0.2)
        a, b = V((x - s * 0.3, 4.3, post(4.3) - 0.25)), V((x - s * 0.3, BED_FLOOR + 0.12, post(4.3) - 1.75))
        y.flat(f"{name}_brace{x}", [tuple(a), tuple(b)], (1, 0, 0), steel, w=0.7, t=0.18)
        foot(y, m, f"{name}_foot{x}", x - s * 0.35, z + 3.2)
        foot(y, m, f"{name}_foot_back{x}", x - s * 0.35, post(0) - 0.35)
        foot(y, m, f"{name}_foot_brace{x}", x - s * 0.3, b.z + 0.05, 0.5)
    for i, a in enumerate((0.44, 1.86, 3.28)):
        y.plank(f"{name}_seat{i}", (-BENCH_HALF + 0.05 * i, top - 0.21, z + a), (BENCH_HALF - 0.04 * i, top - 0.21, z + a), (0, 0, 1), 1.36, 0.42, timber)
    y.flat(f"{name}_nose", [(-BENCH_HALF - 0.03, top - 0.22, z + 4.04), (BENCH_HALF + 0.03, top - 0.22, z + 4.04)], (0, 1, 0), steel, w=0.5, t=0.13)
    y.bolts(f"{name}_nose_bolts", [(x, top - 0.22, z + 4.1) for x in (-5.0, 0.0, 5.0)], (0, 0, 1), m["dark"], 0.17, 0.12)
    lean = V((0, 1, -math.tan(math.radians(5)))).normalized()
    for i, h in enumerate((3.45, 5.25)):
        y.plank(f"{name}_back{i}", (-BENCH_HALF + 0.04 * i, h, post(h) + 0.24), (BENCH_HALF, h, post(h) + 0.24), lean, 1.66, 0.42, timber)
    y.bolts(f"{name}_back_bolts", [(x, h, post(h) + 0.46) for x in (-BENCH_HALF + 0.65, 0.35, BENCH_HALF - 0.65) for h in (3.45, 5.25)], (0, 0.09, 1), steel, 0.19, 0.1)
    y.pipe(f"{name}_rail", [(-BENCH_HALF + 0.1, rail - 0.25, post(rail) - 0.32), (BENCH_HALF - 0.1, rail - 0.25, post(rail) - 0.32)], 0.23, steel, sides=8)
    for x in PLACES:
        hide_over(y, m, f"{name}_hide{x}", x * 0.96, z, 1.95, top)
        # The strap round the top board that holds it.
        f = lambda h: back(z, h) + 0.05
        loop = [(4.5, f(4.5)), (6.15, f(6.15)), (6.56, f(6.4) - 0.3), (6.5, f(6.4) - 0.85), (6.0, f(6.0) - 1.05), (4.5, f(4.5) - 0.98), (4.32, f(4.4) - 0.5)]
        y.beam(f"{name}_strap{x}", [(x * 0.96, h, zz) for h, zz in loop] + [(x * 0.96, *loop[0])], (0.09, 0.5), m["strap"], 0, up=(1, 0, 0))


# --- what lies in the bed -----------------------------------------------------------------------------------------------------------------

def crate(y, m, name, lo, hi, rows, mat="crate", bands=(), handles=False, foot=None):
    """A chest of planks from lo to hi: rows boards up each side, a lid of boards along its longer way, an angle iron up each corner; bands: where along
    that way a flat iron goes over it, nailed; handles: a rope at each end to lift it by. Up to foot, where others hide it, it is plain."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    if foot:
        y.block(f"{name}_foot", (x0 + 0.06, y0, z0 + 0.06), (x1 - 0.06, foot, z1 - 0.06), m[mat], 0, shade=(0.6, 0.65))
        y0 = foot
    long = 0 if x1 - x0 > z1 - z0 else 2
    wood, iron, steel, t = m[mat], m["dark"], m["steel"], 0.26
    top = y1 - 0.3
    wide = (top - y0) / rows
    at = lambda a, h, c: (a, h, c) if long == 0 else (c, h, a)
    a0, a1, c0, c1 = (x0, x1, z0, z1) if long == 0 else (z0, z1, x0, x1)
    for i in range(rows):
        h = y0 + wide * (i + 0.5)
        for k, c in enumerate((c0 + t / 2, c1 - t / 2)):
            y.plank(f"{name}_long{k}{i}", at(a0 + 0.03 * (i % 2), h, c), at(a1 - 0.03 * (i % 2), h, c), (0, 1, 0), wide - 0.05, t, wood, 0.06)
        for k, a in enumerate((a0 + t / 2, a1 - t / 2)):
            y.plank(f"{name}_end{k}{i}", at(a, h, c0 + t), at(a, h, c1 - t), (0, 1, 0), wide - 0.05, t, wood, 0.06)
    n = max(2, round((c1 - c0) / 1.55))
    for i in range(n):
        c = c0 - 0.1 + (c1 - c0 + 0.2) * (i + 0.5) / n
        y.plank(f"{name}_lid{i}", at(a0 - 0.12 - 0.05 * (i % 2), y1 - 0.15, c), at(a1 + 0.12 + 0.05 * (i % 3), y1 - 0.15, c), at(0, 0, 1), (c1 - c0 + 0.2) / n - 0.06, 0.3, wood, 0.07, shade=(0.78, 1.0))
    for sx, x in ((1, x0 - 0.05), (-1, x1 + 0.05)):
        for sz, z in ((1, z0 - 0.05), (-1, z1 + 0.05)):
            y.iron(f"{name}_corner{sx}{sz}", [(x, y0, z), (x, top - 0.03, z)], (sx, 0, 0), (0, 0, sz), iron, w=0.62, t=0.11, bevel=0)
    for i, a in enumerate(bands):
        y.flat(f"{name}_band{i}", [at(a, y0 + 0.2, c0 - 0.07), at(a, y1 + 0.06, c0 - 0.16), at(a, y1 + 0.06, c1 + 0.16), at(a, y0 + 0.2, c1 + 0.07)], at(1, 0, 0), iron, w=0.55, t=0.12, bevel=0)
        y.bolts(f"{name}_nails{i}", [at(a, y1 + 0.12, c) for c in (c0 + 0.45, c1 - 0.45)], (0, 1, 0), steel, 0.14, 0.09)
    for k, (a, way) in enumerate(((a0, -1), (a1, 1)) if handles else ()):
        c, h = (c0 + c1) / 2, y0 + (top - y0) * 0.68
        y.cord(f"{name}_handle{k}", [at(a, h, c - 0.75), at(a + way * 0.22, h - 0.1, c - 0.72), at(a + way * 0.32, h - 0.55, c - 0.4), at(a + way * 0.32, h - 0.55, c + 0.4), at(a + way * 0.22, h - 0.1, c + 0.72), at(a, h, c + 0.75)],
               m["cord"], 0.13, 5)


def sack(y, m, name, at, half, wide, high, turn=0.0):
    """A filled sack lying at the middle of its underside: half its length without the neck, half its width, its height; turned about the upright
    (degrees). It is flat under its own weight and lumpy above, its neck tied with a cord."""
    profile = [(-1.0, 0.0), (-0.99, 0.45), (-0.9, 0.78), (-0.62, 0.97), (-0.15, 1.0), (0.35, 0.96), (0.72, 0.76), (0.94, 0.42), (1.05, 0.2), (1.16, 0.24), (1.3, 0.42), (1.31, 0.0)]
    rad = math.radians(turn)
    way, side = V((math.sin(rad), 0, math.cos(rad))), V((math.cos(rad), 0, -math.sin(rad)))
    seed = y.rng.random() * 40
    boxy = lambda v: math.copysign(abs(v) ** 0.8, v)
    rows = []
    for t, r in profile:
        row = []
        for k in range(12):
            c, s = boxy(math.cos(math.tau * k / 12)), boxy(math.sin(math.tau * k / 12))
            x, h = c * r * wide, (0.5 + 0.5 * s * r) * high
            if t > 1:
                h += 0.12 * high
            if r > 0.4:
                h += 0.12 * high * noise.noise(V((x * 0.7 + seed, t * 2.1, k * 0.4)))
            row.append(tuple(V(at) + side * x + way * t * half + V((0, max(h, 0.0) * (1 if s > -0.3 else 0.7), 0))))
        rows.append(row)
    y.tone(fk.capped(name, rows, m["canvas"]), shade=(0.8, 1.0))
    neck = [V(p) for p in rows[8]]
    mid = sum(neck, V()) / len(neck)
    y.cord(f"{name}_tie", [tuple(mid + (p - mid) * 1.25) for p in neck + neck[:2]], m["cord"], 0.09, 5)


def roll(y, m, name, a, b, r, straps):
    """A blanket rolled up from a to b, its ends showing the turns, buckled into straps at shares of its length."""
    a, b = V(a), V(b)
    n = (b - a).length
    y.turned(name, tuple(a), tuple(b - a), [(0.14, 0.0), (0.0, r * 0.3), (0.12, r * 0.48), (0.0, r * 0.7), (0.1, r * 0.9), (0.4, r), (n * 0.3, r * 1.03), (n * 0.6, r * 0.97), (n - 0.4, r), (n - 0.1, r * 0.9), (n, r * 0.7),
                                           (n - 0.12, r * 0.48), (n, r * 0.3), (n - 0.14, 0.0)], m["canvas"], 12, shade=(0.8, 0.95))
    for i, t in enumerate(straps):
        y.turned(f"{name}_strap{i}", tuple(a + (b - a) * t), tuple(b - a), [(-0.26, r * 0.96), (-0.24, r * 1.08), (0.24, r * 1.08), (0.26, r * 0.96)], m["strap"], 12)


def barrel(y, m, name, at, r, h):
    """A barrel standing at the game point at: twelve bellied staves, a head of boards set into them, four hoops."""
    x, y0, z = at
    belly = [(0.0, 0.84), (0.2, 0.95), (0.5, 1.0), (0.8, 0.95), (1.0, 0.84)]
    for i in range(12):
        a0, a1 = (math.tau * (i + d) / 12 for d in (0.03, 0.97))
        rows = [[(x + r * k * math.cos(a), y0 + h * t, z + r * k * math.sin(a)) for a in (a0, a1)] for t, k in belly]
        y.rub(fk.grid(f"{name}_stave{i}", rows, m["crate"], 0.2, outward=(x, y0 + h / 2, z)), 0, shade=(0.62, 0.95))
    y.turned(f"{name}_head", (x, y0 + 0.3, z), (0, 1, 0), [(0, r * 0.8), (h - 0.6, r * 0.78)], m["crate"], 12, shade=(0.7, 0.8))
    for t, k in ((0.05, 0.875), (0.27, 0.975), (0.73, 0.975), (0.95, 0.875)):
        y.turned(f"{name}_hoop{t}", (x, y0 + h * t - 0.2, z), (0, 1, 0), [(0, r * k - 0.1), (0, r * k + 0.05), (0.4, r * k + 0.05), (0.4, r * k - 0.1)], m["dark"], 16)


def net(y, m, load, xs, zs, rim):
    """A rope net drawn over the load and hooked to the racks at the height rim: load is the tops it lies on, [(x0, x1, z0, z1, height)]; its cords run
    along the xs and the zs, straight from one top to the next."""
    n, k = 4, 4
    fine = lambda v: [a + (b - a) * i / n for a, b in zip(v, v[1:]) for i in range(n)] + [v[-1]]
    fx, fz = fine(xs), fine(zs)
    under_ = [[max([h for x0, x1, z0, z1, h in load if x0 - 0.15 <= x <= x1 + 0.15 and z0 - 0.15 <= z <= z1 + 0.15], default=0.0) + 0.12 for z in fz] for x in fx]
    top = [[max(rim, under_[i][j]) if i in (0, len(fx) - 1) or j in (0, len(fz) - 1) else max(rim - 0.6, under_[i][j]) for j in range(len(fz))] for i in range(len(fx))]
    for _ in range(300):
        for i in range(1, len(fx) - 1):
            for j in range(1, len(fz) - 1):
                top[i][j] = max(under_[i][j], (top[i - 1][j] + top[i + 1][j] + top[i][j - 1] + top[i][j + 1]) / 4 - 0.004)
    step = n // 2
    for i in range(0, len(fx), n):
        edge = i in (0, len(fx) - 1)
        y.cord(f"net_along{i}", [(fx[i], top[i][j] + 0.02, fz[j]) for j in range(0, len(fz), step)], m["cord"], 0.14 if edge else 0.085, k)
    for j in range(0, len(fz), n):
        edge = j in (0, len(fz) - 1)
        y.cord(f"net_across{j}", [(fx[i], top[i][j] - 0.02, fz[j]) for i in range(0, len(fx), step)], m["cord"], 0.14 if edge else 0.085, k)


# --- the kits -----------------------------------------------------------------------------------------------------------------------------

def benches(y, m):
    """Four places on two benches, one behind the other, and what the travellers brought on the boxes over the wheels: a rolled blanket on
    one, a plank box and a sack on the other."""
    for i, z in enumerate(BENCH_Z):
        bench(y, m, f"bench{i}", z)
    x = -(WELL_X + 1.42)
    roll(y, m, "blanket", (x - 0.35, WELL_TOP + 0.86, -19.1), (x - 0.35, WELL_TOP + 0.86, -14.6), 0.9, (0.25, 0.75))
    x = WELL_X + 1.5
    crate(y, m, "box", (x - 1.15, WELL_TOP, -19.0), (x + 1.15, WELL_TOP + 1.9, -15.6), 2, bands=(-18.1, -16.5))
    sack(y, m, "bag", (x, WELL_TOP, -13.9), 1.15, 0.95, 1.6, turn=170)


def racks(y, m):
    """Stakes of angle iron inside the walls with boards along them as high as the cab's roof, a board and a rail before its back window, two loose
    boards in hooks over the tailgate; and what they hold, heaped to the top under a net: crates, barrels, sacks, a tent's canvas."""
    iron, steel, dark, timber = m["iron"], m["steel"], m["dark"], m["timber"]
    top, x = 8.75, 8.33
    stakes = ((-5.3, BED_FLOOR), (-11.0, BED_FLOOR), (-16.0, WELL_TOP), (-20.95, BED_FLOOR), (-24.35, BED_FLOOR))
    for s in (-1, 1):
        for i, (z, low) in enumerate(stakes):
            way = 1 if i == len(stakes) - 1 else -1
            y.iron(f"stake{s}{i}", [(s * x, low, z), (s * x, top, z)], (-s, 0, 0), (0, 0, way), iron, w=0.9, t=0.2)
            if i != 2:
                y.block(f"stake_clip{s}{i}", (min(s * 7.98, s * 8.28), 3.0, z + min(way * 0.2, way * 0.86)), (max(s * 7.98, s * 8.28), 3.75, z + max(way * 0.2, way * 0.86)), steel, 0.05)
            else:
                y.block(f"stake_foot{s}", (min(s * 7.2, s * 8.5), WELL_TOP - 0.08, z - 1.1), (max(s * 7.2, s * 8.5), WELL_TOP + 0.12, z + 0.35), dark, 0.05)
            y.bolts(f"stake_bolts{s}{i}", [(s * (x + 0.42), h, z + way * 0.42) for h in (5.15, 6.62, 8.05)], (s, 0, 0), steel, 0.2, 0.14)
        for i, h in enumerate((5.15, 6.62, 8.05)):
            d = 0.35 * y.rng.random()
            y.plank(f"rack{s}{i}", (s * (x + 0.23), h + 0.05 * (i % 2), -4.72 - d), (s * (x + 0.23), h, -24.62 - d * 0.6), (0, 1, 0), 1.3, 0.34, timber, 0.08, shade=(0.72, 1.0))
    y.plank("rack_front", (-x + 0.95, 5.35, -5.32), (x - 0.95, 5.35, -5.32), (0, 1, 0), 1.45, 0.3, timber, 0.07, shade=(0.72, 0.9))
    y.iron("rack_rail", [(-x + 0.08, top - 0.05, -5.57), (x - 0.08, top - 0.05, -5.57)], (0, 0, -1), (0, -1, 0), iron, w=0.85, t=0.2)
    for i, h in enumerate((5.1, 7.15)):
        y.plank(f"rack_back{i}", (-x - 0.25, h, -24.68), (x + 0.25, h + 0.06, -24.68), (0, 1, 0), 1.35, 0.34, timber, 0.08, shade=(0.72, 1.0))
        for s in (-1, 1):
            y.flat(f"rack_hook{s}{i}", [(s * 7.75, h + 0.72, -24.42), (s * 7.75, h - 0.78, -24.42), (s * 7.75, h - 0.78, -24.95), (s * 7.75, h - 0.1, -25.0)], (1, 0, 0), steel, w=0.7, t=0.14)
    # The load, the front first.
    crate(y, m, "big", (-7.2, BED_FLOOR, -11.0), (-0.35, 7.0, -6.2), 2, bands=(-5.7, -1.9), foot=3.8)
    sack(y, m, "sack0", (-3.9, 7.0, -9.6), 2.3, 1.25, 1.9, turn=84)
    sack(y, m, "sack1", (-3.5, 7.0, -7.35), 2.2, 1.2, 1.8, turn=-94)
    crate(y, m, "low", (0.2, BED_FLOOR, -10.9), (7.3, 4.9, -6.2), 1, foot=3.5)
    crate(y, m, "over", (0.9, 4.9, -10.5), (6.2, 9.1, -6.7), 3, mat="timber", bands=(2.1, 5.0), handles=True)
    crate(y, m, "mid0", (-5.3, BED_FLOOR, -16.6), (-0.2, 6.6, -11.6), 1, mat="timber", bands=(-4.2, -1.3), foot=5.0)
    crate(y, m, "mid1", (0.2, BED_FLOOR, -16.4), (5.3, 5.3, -11.7), 1, foot=3.8)
    for i, (sx, sy, sz, turn) in enumerate(((2.6, 5.3, -12.8, 88), (2.9, 5.3, -15.2, -86), (2.7, 6.9, -14.0, 96), (-6.9, 5.2, -13.4, 4), (-6.9, 5.2, -17.6, 176))):
        sack(y, m, f"sack{i + 2}", (sx, sy, sz), 2.05, 1.2, 1.75, turn=turn)
    y.block("sacks_under", (-8.1, WELL_TOP, -19.4), (-5.75, 5.22, -11.7), m["canvas"], 0.5, shade=(0.6, 0.65))
    crate(y, m, "long", (5.75, WELL_TOP, -19.6), (8.0, 6.2, -11.8), 1, mat="timber", bands=(-18.2, -13.2), foot=4.8)
    for i, bx in enumerate((-3.2, 1.0)):
        barrel(y, m, f"barrel{i}", (bx, BED_FLOOR, -18.9), 1.95, 7.9)
    crate(y, m, "tail0", (-7.4, BED_FLOOR, -24.2), (-0.3, 5.9, -21.4), 1, bands=(-5.9, -1.8), foot=4.4)
    crate(y, m, "tail1", (0.2, BED_FLOOR, -24.2), (7.4, 7.3, -21.4), 2, mat="timber", bands=(1.6, 6.0), foot=4.2)
    sack(y, m, "sack7", (-3.9, 5.9, -22.8), 2.3, 1.2, 1.9, turn=93)
    roll(y, m, "tent", (-5.0, 8.65, -18.9), (4.6, 8.65, -18.7), 1.15, (0.14, 0.5, 0.86))
    sack(y, m, "sack8", (4.2, 5.0, -19.2), 1.9, 1.15, 1.8, turn=6)
    y.block("sack8_under", (3.1, BED_FLOOR, -20.8), (5.4, 5.05, -17.0), m["canvas"], 0.4, shade=(0.6, 0.65))
    load = [(-7.2, -0.35, -11.0, -6.2, 7.1), (-6.3, -1.3, -10.6, -6.4, 8.75), (0.9, 6.2, -10.5, -6.7, 9.16), (-5.3, -0.2, -16.6, -11.6, 6.66), (0.7, 5.0, -15.6, -12.2, 8.5), (-7.9, -5.8, -19.4, -11.7, 6.9),
            (5.75, 8.0, -19.6, -11.8, 6.3), (-5.0, 4.6, -19.9, -17.8, 9.82), (-6.0, -1.8, -23.9, -21.7, 7.6), (0.2, 7.4, -24.2, -21.4, 7.4)]
    side = x - 0.98
    net(y, m, load, [-side + 2 * side * i / 7 for i in range(8)], [-5.75 - 18.35 * i / 8 for i in range(9)], top - 0.5)


def pedestal(y, m):
    """The stand for any gun, over the rear axle and high enough to fire over the roof and the gunner: four legs of angle iron drawn together under a thick
    plate, its lower half closed by plates, a door in the back one to the rounds in it, a strut to the box over either wheel. The gunner's seat is
    bolted to its foot, looking ahead; a chest of rounds stands by the tailgate, four iron cans are strapped onto a wheel's box."""
    iron, steel, dark, slab, z = m["iron"], m["steel"], m["dark"], m["slab"], REAR_Z
    low, high = BED_FLOOR + 0.05, PEDESTAL_TOP - 0.5
    kx, kz = 1.3 / (high - low), 1.1 / (high - low)
    at = lambda h, d=0.0: (2.8 + d - kx * (h - low), 2.6 + d - kz * (h - low))      # half its width and depth at the height h
    y.wall("base", "+y", BED_FLOOR - 0.1, cham(-3.5, z - 3.2, 3.5, z + 3.0, 0.7), 0.32, slab, 0.1, warp=0.03)
    y.bolts("base_bolts", [(sx * a, BED_FLOOR + 0.22, z + b) for sx in (-1, 1) for a, b in ((3.1, -1.9), (3.1, 1.7), (1.6, -2.95))], (0, 1, 0), dark, 0.27, 0.2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            (x0, z0), (x1, z1) = at(low), at(high)
            y.iron(f"leg{sx}{sz}", [(sx * x0, low, z + sz * z0), (sx * x1, high, z + sz * z1)], (-sx, 0, 0), (0, 0, -sz), iron, w=1.0, t=0.24, bevel=0.06)
    # The plates round its lower half, those at the sides lapped over the others.
    half = 3.55
    (x0, z0), (x1, z1) = at(low), at(low + half)
    front = lambda name, sz, outline, thick, mat, lift=0.0, **k: y.slab(name, (0, low, z + sz * (z0 + lift)), (sz, 0, 0), (0, 1, -sz * kz), outline, thick, m[mat], 0.09, **k)
    side = lambda name, sx, outline, thick, mat, lift=0.0, **k: y.slab(name, (sx * (x0 + lift), low, z), (0, 0, -sx), (-sx * kx, 1, 0), outline, thick, m[mat], 0.09, **k)
    front("plate_front", 1, [(-x0 - 0.02, 0.2), (x0 + 0.02, 0.2), (x1 + 0.02, half), (-x1 - 0.02, half)], 0.3, "slab", warp=0.04)
    front("plate_back", -1, [(-x0 - 0.02, 0.2), (x0 + 0.02, 0.2), (x1 + 0.02, half), (-x1 - 0.02, half)], 0.3, "slab", warp=0.04)
    for sx in (-1, 1):
        side(f"plate_side{sx}", sx, [(-z0 - 0.34, 0.12), (z0 + 0.34, 0.12), (z1 + 0.34, half + 0.15), (-z1 - 0.34, half + 0.15)], 0.32, "plate" if sx > 0 else "slab", warp=0.05)
        y.bolts(f"plate_bolts{sx}", [(sx * (at(h)[0] + 0.32), h, z + sz * (at(h)[1] - 0.3)) for sz in (-1, 1) for h in (low + 0.75, low + 3.1)], (sx, kx, 0), dark, 0.25, 0.18)
    front("door", -1, cham(-1.45, 0.65, 1.45, 3.15, 0.25), 0.26, "steel", lift=0.28, warp=0.03)
    for h in (1.1, 2.3):
        front(f"door_hinge{h}", -1, cham(-1.95, h, 0.5, h + 0.45, (0, 0.2, 0.2, 0)), 0.14, "iron", lift=0.52)
        zz = z - (at(low + h)[1] + 0.62)
        y.turned(f"door_pin{h}", (1.95, low + h - 0.08, zz), (0, 1, 0), [(0, 0.12), (0.02, 0.24), (0.6, 0.24), (0.62, 0.12)], steel, 8)
    y.pipe("door_latch", [(-0.95, low + 1.9, z - at(low + 1.9)[1] - 0.68), (-1.95, low + 1.9, z - at(low + 1.9)[1] - 0.68)], 0.15, dark, sides=6)
    # Above them it is open, a flat iron across each side.
    h0, h1 = low + half + 0.25, high - 0.25
    for sx in (-1, 1):
        (xa, za), (xb, zb) = at(h0, 0.08), at(h1, 0.08)
        y.flat(f"brace_side{sx}", [(sx * xa, h0, z - sx * za * 0.85), (sx * xb, h1, z + sx * zb * 0.8)], (0, 0.5, sx * 0.85), steel, w=0.7, t=0.18)
        y.flat(f"brace_end{sx}", [(-sx * xa * 0.85, h0, z + sx * za), (sx * xb * 0.8, h1, z + sx * zb)], (0, 0.5, 0), steel, w=0.7, t=0.18)
        # The strut to the box over the wheel, its foot bolted down.
        fx = WELL_X + 1.15
        y.beam(f"strut{sx}", [(sx * (at(5.0)[0] - 0.2), 5.0, z), (sx * fx, WELL_TOP + 0.1, z)], (0.62, 0.62, 0.25), iron, 0.09)
        y.block(f"strut_foot{sx}", (sx * fx - 0.75, WELL_TOP - 0.08, z - 0.95), (sx * fx + 0.75, WELL_TOP + 0.16, z + 0.95), dark, 0.06)
        y.bolts(f"strut_bolts{sx}", [(sx * fx, WELL_TOP + 0.16, z + b) for b in (-0.65, 0.65)], (0, 1, 0), steel, 0.2, 0.15)
        y.wall(f"strut_ear{sx}", "+z", z - 0.95, [(sx * 1.35, 4.2), (sx * 2.55, 4.2), (sx * 2.3, 5.4), (sx * 1.35, 5.6)][::sx], 0.2, steel, 0.05)
    y.wall("top_plate", "+y", high, cham(-2.7, z - 3.1, 2.7, z + 2.55, 0.85), 0.5, slab, 0.12)
    y.turned("boss", (0, PEDESTAL_TOP - 0.05, z), (0, 1, 0), [(0, 1.65), (0.12, 1.65)], iron, 20)
    y.turned("pin_hole", (0, PEDESTAL_TOP, z), (0, 1, 0), [(0, 0.6), (0.1, 0.6)], m["pit"], 12)
    y.bolts("top_bolts", [(sx * 2.25, PEDESTAL_TOP - 0.02, z + b) for sx in (-1, 1) for b in (-2.1, 1.6)], (0, 1, 0), steel, 0.27, 0.16)
    # The seat: two bearers from the stand's foot on two legs, boards over them, a back tied to the stand.
    sz, top = BENCH_Z[0], CUSHION - 0.36
    post = lambda h: back(sz, h) - 0.72
    for s in (-1, 1):
        x = s * 1.75
        y.iron(f"seat_bearer{s}", [(x + s * 0.06, top - 0.43, z + 2.9), (x + s * 0.06, top - 0.43, sz + 3.7)], (-s, 0, 0), (0, -1, 0), iron, w=0.8, t=0.2)
        y.iron(f"seat_leg{s}", [(x, BED_FLOOR + 0.05, sz + 3.3), (x, top - 0.52, sz + 3.3)], (-s, 0, 0), (0, 0, -1), iron, w=0.8, t=0.2)
        foot(y, m, f"seat_foot{s}", x - s * 0.3, sz + 3.0, 0.55)
        y.iron(f"seat_post{s}", [(x, top - 0.6, post(top - 0.6)), (x, 6.5, post(6.5))], (-s, 0, 0), (0, 0, -1), iron, w=0.8, t=0.2)
        y.flat(f"seat_tie{s}", [(x - s * 0.15, 4.0, post(4.0) - 0.3), (x - s * 0.15, 4.0, z + at(4.0)[1] - 0.1)], (0, 1, 0), steel, w=0.7, t=0.18)
    for i, a in enumerate((0.44, 1.86, 3.28)):
        y.plank(f"seat_board{i}", (-2.45 + 0.05 * i, top - 0.21, sz + a), (2.45, top - 0.21, sz + a), (0, 0, 1), 1.36, 0.42, m["timber"])
    lean = V((0, 1, -math.tan(math.radians(5)))).normalized()
    for i, h in enumerate((3.45, 5.25)):
        y.plank(f"seat_back{i}", (-2.4, h, post(h) + 0.24), (2.4 - 0.05 * i, h, post(h) + 0.24), lean, 1.66, 0.42, m["timber"])
    hide_over(y, m, "seat_hide", 0, sz, 1.95, top)
    # The rounds.
    crate(y, m, "rounds", (-7.3, BED_FLOOR, -24.2), (-2.3, 2.7, -21.2), 2, bands=(-6.2, -3.4), handles=True)
    for i in range(4):
        cz = -18.7 + 1.62 * i
        y.block(f"can{i}", (6.1, WELL_TOP, cz - 0.62), (8.1, WELL_TOP + 1.75, cz + 0.62), slab if i % 2 else m["plate"], 0.12)
        y.block(f"can_lid{i}", (6.02, WELL_TOP + 1.7, cz - 0.7), (8.18, WELL_TOP + 1.98, cz + 0.7), iron, 0.08)
        y.pipe(f"can_grip{i}", [(6.6, WELL_TOP + 1.95, cz), (6.65, WELL_TOP + 2.25, cz), (7.55, WELL_TOP + 2.25, cz), (7.6, WELL_TOP + 1.95, cz)], 0.08, steel, bend=0.12, sides=5, steps=1)
    y.flat("can_strap", [(7.1, WELL_TOP, -19.62), (7.1, WELL_TOP + 1.1, -19.5), (7.1, WELL_TOP + 1.1, -13.02), (7.1, WELL_TOP, -12.9)], (1, 0, 0), dark, w=0.5, t=0.12)
