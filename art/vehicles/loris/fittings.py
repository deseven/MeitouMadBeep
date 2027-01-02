"""What goes onto the Loris (build.py): the bodies for its bare frame (a cargo deck, benches, a gun platform, a fuel tank) and its two stages of armour,
made as the truck is, of painted sheet, boards, channel and angle iron.

Every body stands on the same bed: two timbers on the frame's rails, channels across them over the frame's arms, a floor of boards in an edge of
channel, a rail under it to tie ropes to. Its floor is at DECK; the seats and the guns stand where Loris.cs has them.
"""
import math

from mathutils import noise

from common import formkit as fk
from kits.yardkit import cham
from vehicles.loris.yard import BOW, FORE as FOREDECK, RAIL_X, SIDES, TOP, WALL, V, faces, flap, row

# A body's floor, its front and its tail, half its width.
DECK, FORE, AFT, HALF = 5.5, -0.7, -39.2, 11.75
# The channels under the floor: three on the frame's arms, the others clear of the rear tyres, which spring up between the fourth and the fifth.
ARMS, BEARERS = (-6.2, -14.4, -36.4), (-1.7, -6.2, -14.4, -19.8, -29.2, -36.4)
# The riders' places on the benches (Loris.cs has the same), +- across and along.
BENCH_X, BENCH_Z = 3.9, (-5.9, -12.2, -19.0, -25.3)
# The guns: where along the vehicle each stands and its gunner's floor; its foot is GUN_UP over that (Loris.cs has the same).
GUNS, GUN_UP = ((-12.0, 12.5), (-29.2, DECK)), 8.3


# --- what the bodies share --------------------------------------------------------------------------------------------------------------------

def bed(y, m, lanes=range(8), start=FORE - 0.4):
    """What every body stands on. lanes: which of its eight boards run through from start; the others lie only at the tail."""
    iron, small, paint, edge = m["beam"], m["iron"], m["sheet"], HALF - 0.42
    for s in SIDES:
        y.block(f"runner{s}", (s * RAIL_X - 0.95, TOP, AFT + 0.5), (s * RAIL_X + 0.95, 3.97, FORE - 0.3), m["board"], 0)
        y.block(f"edge{s}", (min(s * edge, s * HALF), 4.82, AFT), (max(s * edge, s * HALF), 6.0, FORE), paint, 0.09, worn=0.4)
        for z in ARMS:
            y.block(f"pad{s}{z}", (min(s * 8.0, s * 9.0), TOP - 0.03, z - 0.8), (max(s * 8.0, s * 9.0), 3.97, z + 0.8), m["board"], 0)
        y.rivets(f"edge_rivets{s}", [((s * HALF, h, z), (s, 0, 0)) for z in BEARERS for h in (5.15, 5.7)], small, 0.24, 0.14, 4)
        y.pipe(f"rope_rail{s}", [(s * 12.15, 5.4, FORE - 1.0), (s * 12.15, 5.4, AFT + 1.0)], 0.17, m["bare"], sides=6)
        for z in (-2.6, -9.9, -17.0, -24.5, -32.2, -37.4):
            y.block(f"rail_lug{s}{z}", (min(s * 11.55, s * 12.15), 5.17, z - 0.3), (max(s * 11.55, s * 12.15), 5.63, z + 0.3), small, 0)
    for z in BEARERS:
        y.block(f"bearer{z}", (-11.5, 3.95, z - 0.55), (11.5, 5.02, z + 0.55), iron, 0)
    for name, z in (("fore", FORE), ("aft", AFT + 0.42)):
        y.block(name, (-edge, 4.82, z - 0.42), (edge, 6.0, z), paint, 0.09, worn=0.4)
    wide = 2 * edge / 8
    for i in range(8):
        x, joint = -edge + wide * (i + 0.5), {1: -19.8, 3: -29.2, 6: -14.4}.get(i)
        a, b = (start if i in lanes else -33.4), AFT + 0.42
        for k, (p, q) in enumerate(((a, joint + 0.03), (joint - 0.03, b)) if joint and a > joint else ((a, b),)):
            y.plank(f"deck{i}{k}", (x, DECK - 0.25, p), (x, DECK - 0.25, q), (1, 0, 0), wide - 0.07, 0.5, m["board"], 0.07)


def post(y, m, name, x, z, top, wide=0.9):
    """A stake of channel iron on the bed's edge at the side of x."""
    s = 1 if x > 0 else -1
    y.block(name, (min(x - s * 0.72, x), 4.9, z - wide / 2), (max(x - s * 0.72, x), top, z + wide / 2), m["beam"], 0.09)


def side(y, m, s, z0, z1, top, kind="sheet", dents=(), mat="sheet"):
    """A drop side between two stakes, of sheet or of boards, hinged on the bed's edge by two straps, a rail of flat iron on its top."""
    x, name = HALF - 0.48, f"{s}{z0}"
    if kind == "boards":
        n = 3
        for i in range(n):
            wide = (top - 6.06) / n
            h = 6.06 + wide * (i + 0.5)
            y.plank(f"side_board{name}{i}", (s * (x + 0.15), h, z0), (s * (x + 0.15), h, z1), (0, 1, 0), wide - 0.07, 0.36, m["board"], 0.07)
    else:
        y.wall(f"side{name}", faces(s), s * x, [(z0, 6.06), (z1, 6.06), (z1, top), (z0, top)], 0.3, m[mat], 0.08, dents=dents, worn=0.4)
    y.block(f"side_rail{name}", (min(s * (x - 0.12), s * (x + 0.46)), top - 0.05, z0), (max(s * (x - 0.12), s * (x + 0.46)), top + 0.3, z1), m["iron"], 0.07)
    for z in (z0 + (z1 - z0) * 0.2, z0 + (z1 - z0) * 0.8):
        y.flat(f"side_strap{name}{z:.0f}", [(s * (HALF + 0.09), 5.0, z), (s * (HALF + 0.09), 6.1, z), (s * (x + 0.42), 6.3, z), (s * (x + 0.42), top - 0.1, z)], (0, 0, 1), m["iron"], w=0.85, t=0.2,
               bevel=0)


def tailgate(y, m, top):
    """The tail's drop board, painted as the cab's doors are."""
    back = AFT + 0.42
    y.wall("gate", "-z", back, [(-11.0, 6.06), (11.0, 6.06), (11.0, top), (-11.0, top)], 0.32, m["ochre"], 0.09, worn=0.35)
    y.block("gate_rail", (-11.0, top - 0.05, back - 0.46), (11.0, top + 0.3, back + 0.12), m["iron"], 0.07)
    for x in (-7.6, 0.0, 7.6):
        y.flat(f"gate_strap{x}", [(x, 5.0, AFT - 0.09), (x, 6.1, AFT - 0.09), (x, 6.3, back - 0.42), (x, top - 0.1, back - 0.42)], (1, 0, 0), m["iron"], w=0.95, t=0.2, bevel=0)
        y.rivets(f"gate_rivets{x}", [((x, h, back - 0.52), (0, 0, -1)) for h in (top - 0.8, (top + 6.6) / 2, 6.9)], m["bare"], 0.2, 0.13)


def steps(y, m, s, z):
    """Two steps hung from the bed's edge."""
    for d in (-1.4, 1.4):
        y.flat(f"step_iron{s}{z}{d}", [(s * (HALF + 0.1), 5.9, z + d), (s * (HALF + 0.1), -3.7, z + d), (s * (HALF + 1.4), -3.7, z + d)], (0, 0, 1), m["iron"], w=0.85, t=0.24)
    for h in (-3.4, 0.9):
        y.plank(f"step{s}{z}{h}", (s * (HALF + 0.86), h, z - 1.9), (s * (HALF + 0.86), h, z + 1.9), (1, 0, 0), 1.5, 0.42, m["board"], 0.07)


def crate(y, m, name, at, w, h, d, turn=0.0, mat="board"):
    """A crate w wide, h high and d along on the middle of its foot, turned by degrees: its boards within battens, two bands of flat iron; without the
    undersides, on which it stands."""
    a, b, c = w / 2, d / 2, m["billet" if mat == "board" else "board"]
    lump = lambda part, lo, hi, mat, bevel=0, **k: y.without(y.lump(f"{name}_{part}", at, turn, lo, hi, mat, bevel, **k), lambda p, n: n.y < -0.9)
    lump("box", (-a, 0, -b), (a, h, b), m[mat], 0.09, worn=0.25, shade=(0.8, 0.95))
    for lo, hi in ((0.1, 0.85), (h - 0.95, h - 0.2)):
        lump(f"belt{lo:.1f}", (-a - 0.18, lo, -b - 0.18), (a + 0.18, hi, b + 0.18), c)
    for p in SIDES:
        for q in SIDES:
            lump(f"corner{p}{q}", (p * a - 0.42 - p * 0.2, 0.05, q * b - 0.42 - q * 0.2), (p * a + 0.42 - p * 0.2, h - 0.12, q * b + 0.42 - q * 0.2), c)
        lump(f"band{p}", (-a - 0.26, 0.02, p * d * 0.24 - 0.28), (a + 0.26, h + 0.08, p * d * 0.24 + 0.28), m["iron"])


def barrel(y, m, name, at, r=2.15, h=6.3):
    """A wooden barrel in two hoops standing on at."""
    y.turned(name, at, (0, 1, 0), [(0, r * 0.85), (h * 0.25, r * 0.965), (h * 0.5, r), (h * 0.75, r * 0.965), (h, r * 0.85), (h, r * 0.75), (h - 0.3, r * 0.73)], m["board"], 12, shade=(0.8, 1.0))
    for i, t in enumerate((0.16, 0.78)):
        q = r * (0.86 + 0.14 * math.sin(math.pi * (t + 0.03)))
        y.turned(f"{name}_hoop{i}", at, (0, 1, 0), [(h * t, q - 0.1), (h * t, q + 0.09), (h * t + 0.6, q + 0.09), (h * t + 0.6, q - 0.1)], m["iron"], 12, caps=False)


def sack(y, m, name, at, w=4.6, h=2.1, d=3.0, turn=0.0):
    """A full sack lying on at, its ends sewn up."""
    c, q, seed = math.cos(math.radians(turn)), math.sin(math.radians(turn)), y.rng.random() * 50
    rows = []
    for t, k in ((-1.0, 0.36), (-0.82, 0.84), (-0.05, 1.04), (0.8, 0.82), (1.0, 0.36)):
        ring = []
        for i in range(12):
            a = math.tau * i / 12
            p, o = math.copysign(abs(math.cos(a)) ** 0.88, math.cos(a)) * d / 2 * k, math.copysign(abs(math.sin(a)) ** 0.88, math.sin(a)) * h / 2 * k
            bump = 1 + 0.16 * noise.noise(V((t * 1.7 + seed, p * 0.5, o * 0.6)))
            u = t * w / 2
            o = max(-h / 2, o * bump) * (0.62 if abs(t) == 1 else 1)
            ring.append((at[0] + u * c + p * bump * q, at[1] + h / 2 + o - (0.25 if abs(t) == 1 else 0), at[2] - u * q + p * bump * c))
        rows.append(ring)
    return y.tone(fk.capped(name, rows, m["canvas"]), shade=(0.78, 1.0))


def rope(y, m, name, points, r=0.15):
    return y.cord(name, points, m["rope"], r, 5)


# --- the cargo deck ---------------------------------------------------------------------------------------------------------------------------

def heap(y, m, z0, z1, line, seed):
    """Goods under a tarpaulin from z0 to z1: line [(x, y)] is its outline at its fullest from the left foot over the top to the right one; its ends slope
    in, the cloth sinks between what stands under it. Returns the function that gives a point on it."""
    n, high = 9, max(p[1] for p in line)

    def at(i, k, out=0.0):
        t = i / (n - 1)
        end = min(1.0, min(t, 1 - t) * 4 + 0.36)
        x, h = line[k]
        sag = 0.4 * math.sin(math.pi * 3 * t) ** 2
        p = V((x * (0.94 + 0.06 * end), DECK + (h - DECK) * end - (sag if h > DECK + 3 else 0), z0 + (z1 - z0) * (0.02 + 0.96 * t)))
        if 0 < k < len(line) - 1:
            p += V((0.3 * noise.noise(p * 0.31 + V((seed, 0, 0))), 0.5 * noise.noise(p * 0.27 + V((0, seed, 0))), 0.35 * noise.noise(p * 0.3)))
        c = V((0, DECK + 3, p.z))
        return p + (p - c).normalized() * out
    rows = [[tuple(at(i, k)) for k in range(len(line))] for i in range(n)]
    for i, way in ((0, -1), (-1, 1)):                                        # its ends hang round, not cut off
        c = V((0, DECK, rows[i][0][2]))
        end = [tuple(c + (V(p) - c) * 0.72 + V((0, 0, way * 0.6))) for p in rows[i]]
        rows = [end] + rows if i == 0 else rows + [end]
    y.tone(fk.capped("heap", rows, m["canvas"]), shade=(0.95, 1.0))
    return at


def cargo(y, m):
    """The cargo deck: drop sides of sheet between stakes, one mended with boards, a wall of sheet that keeps the load off the boiler, a tailgate. On it goods
    under a tarpaulin, barrels, sacks, crates and a stack of iron plates, all roped down."""
    bed(y, m)
    top, stakes = 10.7, (-1.2, -13.9, -26.35, -38.7)
    for s in SIDES:
        for z in stakes:
            post(y, m, f"stake{s}{z}", s * (HALF + 0.12), z, 13.7 if z == stakes[0] else top + 0.5)
        for i, (b, a) in enumerate(zip(stakes, stakes[1:])):
            a, b, boards = a + 0.52, b - 0.52, (s, i) == (-1, 1)
            dents = [(-34.0, 8.6, 2.6, -0.5)] if (s, i) == (1, 2) else [(-6.0, 8.0, 2.8, 0.45)] if (s, i) == (-1, 0) else ()
            side(y, m, s, a, b, top, "boards" if boards else "sheet", dents)
    tailgate(y, m, top)
    y.wall("headboard", "+z", FORE - 0.75, [(-11.0, 6.0), (11.0, 6.0), (11.0, 13.4), (-11.0, 13.4)], 0.3, m["sheet"], 0.08, worn=0.4)
    y.block("headboard_rail", (-11.1, 13.3, FORE - 0.95), (11.1, 13.75, FORE - 0.3), m["iron"], 0.08)
    for x in (-5.6, 5.6):
        y.block(f"headboard_iron{x}", (x - 0.45, 5.2, FORE - 0.5), (x + 0.45, 13.4, FORE - 0.1), m["iron"], 0)
    # The load.
    at = heap(y, m, -15.4, -2.0, [(10.6, DECK), (10.5, 10.6), (9.6, 11.7), (4.3, 12.2), (3.3, 12.7), (2.5, 15.0), (1.4, 15.7), (-7.8, 15.3), (-9.6, 14.4), (-10.6, 12.0), (-10.7, DECK)], 3.0)
    over = lambda s: [(s * 12.2, 5.5), (s * 11.95, top + 0.45)]
    for i in (2, 4, 6):
        line = [at(i, k, 0.13) for k in range(1, 10)]
        rope(y, m, f"heap_rope{i}", [(x, h, line[0].z) for x, h in over(1)] + line + [(x, h, line[-1].z) for x, h in over(-1)[::-1]])
    for i, (x, z) in enumerate(((8.9, -18.3), (4.2, -18.0), (8.7, -23.1))):
        barrel(y, m, f"barrel{i}", (x, DECK - 0.03, z))
    for i, (x, h, z, turn) in enumerate(((-8.6, 0, -18.0, 4), (-3.8, 0, -17.7, -7), (-8.4, 0, -21.4, -5), (-3.4, 0, -21.1, 9), (-8.7, 0, -24.9, 6), (-3.7, 0, -24.4, -4), (-6.2, 1.85, -19.7, 78), (-5.7, 1.85, -23.3, 6))):
        sack(y, m, f"sack{i}", (x, DECK - 0.05 + h, z), turn=turn)
    crate(y, m, "big", (-6.3, DECK - 0.02, -32.6), 8.2, 6.0, 7.6, 3)
    crate(y, m, "small", (-6.9, DECK + 6.05, -32.1), 5.2, 3.0, 4.6, -11)
    crate(y, m, "low", (2.4, DECK - 0.02, -33.4), 6.2, 4.3, 6.0, -5)
    for i in range(5):
        y.lump(f"plate{i}", (8.6 + 0.12 * (i % 3), DECK + 0.52 * i, -32.8 + 0.3 * ((i * 2) % 3)), (2, -1, 3, 0, -2)[i], (-2.2, 0, -4.2), (2.2, 0.46, 4.2), m["bare" if i % 2 else "iron"], 0.07)
    rope(y, m, "crate_rope", [(x, h, -32.4) for x, h in over(1)] + [(5.6, 10.1, -32.7), (-0.8, 10.0, -32.7), (-2.0, 11.7, -32.4), (-4.1, 14.7, -32.2), (-9.5, 14.7, -32.2)] + [(x, h, -32.4) for x, h in over(-1)[::-1]])


# --- the benches --------------------------------------------------------------------------------------------------------------------------------

def benches(y, m):
    """The benches: two of them back to back down the middle, their riders looking out over the sides, lockers under the seats and a long chest between the
    backs; steps behind the rear wheels, and at the tail the travellers' water and boxes."""
    bed(y, m)
    paint, small, seat = m["sheet"], m["iron"], DECK + 4.45
    z0, z1 = BENCH_Z[-1] - 3.15, BENCH_Z[0] + 3.15
    y.block("seat_box", (-6.75, DECK - 0.02, z0), (6.75, seat - 0.95, z1), m["pit"], 0)
    for z, f in ((z0, "-z"), (z1, "+z")):                                    # an end wall closes the seats and the chest
        y.wall(f"bench_end{z:.0f}", f, z, [(-7.05, DECK), (7.05, DECK), (7.7, seat - 0.45), (3.5, seat - 0.3), (2.85, 15.9), (-2.85, 15.9), (-3.5, seat - 0.3), (-7.7, seat - 0.45)], 0.3, paint, 0.08, worn=0.4)
    for s in SIDES:
        for i, z in enumerate(BENCH_Z):
            y.wall(f"locker{s}{z}", faces(s), s * 6.75, [(z - 2.95, DECK + 0.2), (z + 2.95, DECK + 0.2), (z + 2.95, seat - 1.05), (z - 2.95, seat - 1.05)], 0.25, paint, 0.07, worn=0.4)
            y.block(f"locker_latch{s}{z}", (min(s * 7.0, s * 7.25), seat - 1.75, z - 0.45), (max(s * 7.0, s * 7.25), seat - 1.3, z + 0.45), m["bare"], 0)
            y.block(f"cushion{s}{z}", (min(s * 2.95, s * 8.15), seat - 0.52, z - 2.6), (max(s * 2.95, s * 8.15), seat, z + 2.6), m["hide"], 0.2, worn=0.2)
        for x in (4.3, 6.9):
            y.plank(f"seat{s}{x}", (s * x, seat - 0.72, z0 - 0.25), (s * x, seat - 0.72, z1 + 0.25), (1, 0, 0), 2.5, 0.4, m["board"], 0.07)
        for h, k in ((seat + 1.8, 0.0), (seat + 4.7, 0.16)):                 # the backs lean a little
            y.plank(f"back{s}{h:.0f}", (s * (BENCH_X - 0.95 - k), h, z0), (s * (BENCH_X - 0.95 - k), h, z1), (s * -0.06, 1, 0), 2.6, 0.42, m["board"], 0.08)
        for z in (z0 - 0.3, (z0 + z1) / 2, z1 + 0.3):                      # to hold on to
            y.flat(f"arm{s}{z:.0f}", [(s * 2.9, seat + 3.6, z), (s * 6.8, seat + 3.6, z), (s * 7.85, seat + 2.5, z), (s * 7.85, seat - 0.8, z)], (0, 0, 1), m["bare"], w=0.75, t=0.3, bevel=0.06)
        steps(y, m, s, -34.0)
        y.plank(f"chest_lid{s}", (s * 1.45, 16.1, z0 - 0.35), (s * 1.45, 16.1, z1 + 0.35), (1, 0, 0), 2.8, 0.42, m["board"], 0.08)
    for z in (-7.2, -15.6, -24.0):
        y.flat(f"chest_iron{z}", [(-2.95, 15.2, z), (-2.95, 16.4, z), (2.95, 16.4, z), (2.95, 15.2, z)], (0, 0, 1), small, w=0.85, t=0.18, bevel=0)
    # What the travellers take along.
    for i, (z, x) in enumerate(((-11.3, 0.1), (-20.0, -0.15))):
        y.horn(f"roll{i}", [(x - 2.5, 17.2, z + 0.1), (x, 17.3, z), (x + 2.5, 17.2, z - 0.1)], (0.82, 0.98, 0.86), m["canvas"], sides=11, steps=2, hollow=True, shade=(0.7, 0.85))
        for d in (-1.4, 1.4):
            y.ring(f"roll_tie{i}{d}", (x + d, 17.27, z - d * 0.04), (1, 0, -0.04), 0.98, 0.12, m["rope"], 11)
    tailgate(y, m, 8.9)
    crate(y, m, "box", (-3.4, DECK - 0.02, -34.2), 5.6, 4.0, 6.0, 4)
    barrel(y, m, "water", (2.9, DECK - 0.03, -33.4))
    sack(y, m, "bundle", (-3.5, DECK + 3.95, -34.0), turn=80)
    sack(y, m, "bundle_low", (3.4, DECK - 0.05, -37.1), turn=3)


# --- the gun platform --------------------------------------------------------------------------------------------------------------------------

def pedestal(y, m, name, floor, z):
    """A gun's foot GUN_UP over its gunner's floor: a column on a base plate, four gussets, a flange the gun is bolted to."""
    top, iron = floor + GUN_UP, m["beam"]
    y.block(f"{name}_base", (-2.3, floor - 0.05, z - 2.3), (2.3, floor + 0.4, z + 2.3), iron, 0.1)
    y.turned(f"{name}_column", (0, floor + 0.3, z), (0, 1, 0), [(0, 1.05), (GUN_UP - 0.75, 1.05)], m["iron"], 12)
    y.turned(f"{name}_head", (0, top - 0.5, z), (0, 1, 0), [(0, 1.1), (0.05, 1.85), (0.5, 1.85)], iron, 14)
    for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        f = lambda r, h: (a * r, floor + h, z + b * r)
        y.plate(f"{name}_gusset{a}{b}", [f(0.9, 0.35), f(2.15, 0.35), f(2.15, 0.9), f(1.25, 3.6), f(0.9, 3.6)], (b, 0, a), 0.3, iron, 0)
    y.bolts(f"{name}_bolts", [(math.cos(k) * 1.45, top, z + math.sin(k) * 1.45) for k in (math.pi / 4 + math.pi / 2 * i for i in range(4))], (0, 1, 0), m["bare"], 0.22, 0.12)


def stool(y, m, name, floor, z):
    """The gunner's stool, its cushion's top 4.6 over the floor."""
    y.turned(f"{name}_post", (0, floor - 0.02, z), (0, 1, 0), [(0, 1.5), (0.3, 1.5), (0.35, 0.45), (3.9, 0.45)], m["iron"], 8)
    y.block(f"{name}_seat", (-2.05, floor + 3.7, z - 1.75), (2.05, floor + 4.1, z + 1.75), m["board"], 0.08)
    y.block(f"{name}_cushion", (-1.95, floor + 4.05, z - 1.65), (1.95, floor + 4.6, z + 1.65), m["hide"], 0.22, worn=0.2)


def guns(y, m):
    """The gun platform: the front gun on the roof of the ammunition store, high enough to shoot over the boiler, behind a breastwork of sheet; the rear one on
    the deck at the tail behind high drop sides, its gunner looking back. Between them crates of rounds and a rack of harpoons."""
    bed(y, m)
    (gz0, floor0), (gz1, floor1) = GUNS
    paint, iron, small, w, a, b = m["sheet"], m["beam"], m["iron"], 6.8, gz0 - 4.2, -2.35
    # The store: sheet on corner irons, its doors to the deck, vents under its roof.
    y.block("store_dark", (-w + 0.3, DECK - 0.02, a + 0.3), (w - 0.3, floor0 - 0.6, b - 0.3), m["pit"], 0)
    for s in SIDES:
        y.wall(f"store_side{s}", faces(s), s * (w - 0.3), [(a + 0.1, DECK), (b - 0.1, DECK), (b - 0.1, floor0 - 0.85), (a + 0.1, floor0 - 0.85)], 0.3, paint, 0.08, worn=0.4,
               holes=[cham(z, 10.9, z + 2.4, 11.45, 0.15) for z in (-13.6, -9.9, -6.2)], dents=[(-11.0, 8.2, 3.0, -0.4)] if s < 0 else ())
        for z, way in ((a, 1), (b, -1)):
            y.iron(f"store_corner{s}{z:.0f}", [(s * (w + 0.12), DECK - 0.05, z - 0.12 * way), (s * (w + 0.12), floor0 - 0.65, z - 0.12 * way)], (-s, 0, 0), (0, 0, way), iron, w=1.1, t=0.24)
            y.rivets(f"store_rivets{s}{z:.0f}", [((s * (w + 0.12), h, z + 0.42 * way), (s, 0, 0)) for h in (6.2, 7.6, 9.0, 10.4, 11.8)], small, 0.22, 0.14, 4)
    y.block("store_front", (-w + 0.1, DECK - 0.1, b - 0.3), (w - 0.1, floor0 - 0.78, b), paint, 0)
    y.block("store_back", (-w + 0.1, DECK - 0.1, a), (w - 0.1, floor0 - 0.78, a + 0.3), paint, 0)
    for x0, x1 in ((-6.0, -2.05), (-1.95, 2.0)):
        y.wall(f"store_door{x0}", "-z", a, [(x0, DECK + 0.35), (x1, DECK + 0.35), (x1, 11.9), (x0, 11.9)], 0.3, m["ochre"], 0.09, worn=0.35)
        for h in (7.0, 10.6):
            u, v = (x0 - 0.25, x1 - 0.9) if x0 < -3 else (x1 + 0.25, x0 + 0.9)
            y.flat(f"store_hinge{x0}{h}", [(u, h, a - 0.4), (v, h, a - 0.4)], (0, 1, 0), small, w=0.85, t=0.2, bevel=0)
    y.block("store_bar", (-3.6, 8.5, a - 0.62), (-0.4, 9.1, a - 0.3), m["bare"], 0.08)
    # Its roof, the front gunner's floor.
    y.block("roof_frame", (-w - 0.35, floor0 - 0.9, a - 0.35), (w + 0.35, floor0 - 0.35, b + 0.35), iron, 0.08)
    y.block("roof_tread", (-w - 0.5, floor0 - 0.37, a - 0.5), (w + 0.5, floor0, b + 0.5), m["tread"], 0.07)
    plan = [(w + 0.15, a + 5.2), (w + 0.15, b - 1.6), (w - 1.5, b + 0.1), (-w + 1.5, b + 0.1), (-w - 0.15, b - 1.6), (-w - 0.15, a + 5.2)]
    # No higher, or a gun's tail strikes it when the gun aims high.
    high = floor0 + 4.3
    y.bent("breast", [[(x, h, z) for x, z in plan] for h in (floor0 - 0.03, floor0 + 2.1, high)], paint, 0.3, (0, floor0 + 2, a), 0.08, [((-w, floor0 + 2.4, -5.6), 2.2, 0.4, (1, 0, 0))], worn=0.4)
    y.beam("breast_rail", [(x, high, z) for x, z in plan], (0.72, 0.5, 0), small, 0.08)
    for i, (p, q) in enumerate(zip(plan, plan[1:])):
        way = (V((q[0], 0, q[1])) - V((p[0], 0, p[1]))).normalized().cross(V((0, 1, 0)))
        y.rivets(f"breast_rivets{i}", [(p_, way * (1 if way.dot(V((p[0] + q[0], 0, p[1] + q[1] + 24))) > 0 else -1)) for p_ in row((p[0] * 0.93 + q[0] * 0.07, floor0 + 0.45, p[1] * 0.93 + q[1] * 0.07),
                 (p[0] * 0.07 + q[0] * 0.93, floor0 + 0.45, p[1] * 0.07 + q[1] * 0.93), 7 if i == 2 else 4 if i in (0, 4) else 2)], small, 0.2, 0.14)
    pedestal(y, m, "front", floor0, gz0)
    stool(y, m, "front_stool", floor0, gz0 + 3.7)
    for x in (3.0, 5.9):                                                     # the ladder up to it
        y.block(f"ladder{x}", (x - 0.2, DECK, a - 1.35), (x + 0.2, floor0 + 0.1, a - 0.85), small, 0.05)
    for i in range(5):
        y.pipe(f"rung{i}", [(3.0, DECK + 1.5 + 1.52 * i, a - 1.1), (5.9, DECK + 1.5 + 1.52 * i, a - 1.1)], 0.19, m["bare"], sides=6)
    # The rear gun behind its sides.
    pedestal(y, m, "rear", floor1, gz1)
    stool(y, m, "rear_stool", floor1, gz1 - 3.7)
    top = 11.6
    for s in SIDES:
        for z in (-22.8, -30.75, -38.7):
            post(y, m, f"stake{s}{z}", s * (HALF + 0.12), z, top + 0.45)
        side(y, m, s, -30.23, -23.32, top, dents=[(-27.0, 9.4, 2.6, 0.4)] if s > 0 else ())
        side(y, m, s, -38.23, -31.27, top, dents=[(-35.4, 8.2, 2.4, -0.45)] if s < 0 else ())
        steps(y, m, s, -15.4)
    tailgate(y, m, 10.4)
    # The rounds and the harpoons.
    crate(y, m, "rounds", (2.9, DECK - 0.02, -20.4), 5.0, 2.7, 3.6, 5)
    crate(y, m, "rounds_top", (3.2, DECK + 2.72, -20.3), 3.8, 2.0, 3.0, -8)
    for z in (-18.4, -27.4):
        y.wall(f"rack{z}", "+z", z - 0.2, [(-10.9, DECK), (-7.4, DECK), (-7.4, DECK + 2.6), (-7.9, DECK + 2.6), (-7.9, DECK + 0.9), (-10.4, DECK + 0.9), (-10.4, DECK + 2.6), (-10.9, DECK + 2.6)], 0.4, m["board"], 0)
    for i in range(6):
        x, h = -9.9 + 0.75 * (i % 3) + (0.3 if i > 2 else 0), DECK + 1.15 + 0.6 * (i // 3)
        y.turned(f"harpoon{i}", (x, h, -28.9 + 0.35 * (i % 2)), (0, 0, 1), [(0, 0.22), (10.6, 0.22), (10.7, 0.42), (12.2, 0.04)], m["bare"], 5)


# --- the fuel tank ---------------------------------------------------------------------------------------------------------------------------------

# Its section, an oval: half its width, half its height, its middle's height; its length without the domed ends.
OVAL_W, OVAL_H, OVAL_Y, TANK = 8.6, 5.75, 12.35, (-32.4, -4.6)


def oval(a, k=1.0, more=0.0):
    """A point (x, y) of the tank's section at a degrees (0 its left, 90 its top), k its size and more its thickness over that."""
    c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
    return c * (OVAL_W * k + more), OVAL_Y + q * (OVAL_H * k + more)


def tanker(y, m):
    """The fuel tank: riveted sheets in four courses, an oval on three saddles, strapped down, behind an iron that keeps the boiler's heat and sparks off; a
    manhole with a hinged lid, boards along its back to walk on, a ladder and one cock at its tail, the hose on the bed beside it. Its shell takes up
    about 4,650 l: what it holds is LorisTankerLitres in src/MadBeep/Components/Attachments.cs."""
    bed(y, m, lanes=(0, 1, 6, 7))
    tin, iron, small, bare, (z0, z1) = m["sheet"], m["beam"], m["iron"], m["bare"], TANK
    n = 32
    ring = lambda z, k=1.0, more=0.0: [(*oval(360 * i / n, k, more), z) for i in range(n)]
    # The sheets lap over one another, every other course outside.
    cuts = [z0 + (z1 - z0) * i / 4 for i in range(5)]
    rows = [ring(z0 - 1.55, 0.02), ring(z0 - 1.35, 0.45), ring(z0 - 0.85, 0.8), ring(z0 - 0.3, 0.965)]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        more = 0.16 if i in (0, 3) else 0.0
        rows += [ring(a, 1, more), ring((a + b) / 2, 1, more), ring(b, 1, more)]
    rows += [ring(z1 + 0.3, 0.965), ring(z1 + 0.85, 0.8), ring(z1 + 1.35, 0.45), ring(z1 + 1.55, 0.02)]
    y.tone(fk.capped("vessel", rows, tin), shade=(1.0, 1.0))
    for z in (cuts[0] + 0.55, cuts[1] - 0.5, cuts[2], cuts[3] + 0.5, cuts[4] - 0.55):
        more = 0.16 if z < cuts[1] or z > cuts[3] else 0.0
        if z == cuts[2]:                                                     # a strap over the middle joint
            y.tone(fk.grid("joint", [ring(z - 0.75, 1, 0.02), ring(z - 0.75, 1, 0.2), ring(z + 0.75, 1, 0.2), ring(z + 0.75, 1, 0.02)], tin, closed=True, outward=(0, OVAL_Y, z)), shade=(0.9, 0.9))
        spots = [(a, d) for a in range(-22, 203, 14) for d in ((-0.42, 0.42) if z == cuts[2] else (0,))]
        y.rivets(f"tank_rivets{z:.0f}", [((*oval(a, 1, 0.2 if z == cuts[2] else more), z + d), (math.cos(math.radians(a)) / OVAL_W, math.sin(math.radians(a)) / OVAL_H, 0)) for a, d in spots], small, 0.21, 0.14)
    y.wall("fire_wall", "+z", FORE - 0.75, cham(-9.6, 6.0, 9.6, 15.4, (0, 0, 1.6, 1.6)), 0.3, m["burnt"], 0.08, dents=[(4.0, 10.0, 3.6, -0.35)])
    for x in (-6.2, 6.2):
        y.block(f"fire_wall_iron{x}", (x - 0.45, 5.2, FORE - 0.5), (x + 0.45, 15.0, FORE - 0.1), small, 0)
    # The saddles, and two straps down to them.
    for z in (-28.9, -18.5, -8.1):
        under = [(x, h - 0.02) for x, h in (oval(a) for a in range(-34, -147, -14))]
        y.wall(f"saddle{z}", "+z", z - 0.6, [(-7.9, DECK - 0.1), (7.9, DECK - 0.1), (7.9, DECK + 1.6)] + under + [(-7.9, DECK + 1.6)], 1.2, m["board"], 0.08)
    for z in (-28.9, -8.1):
        y.flat(f"tank_strap{z}", [(7.85, DECK + 1.0, z)] + [(*oval(a, 1, 0.26), z) for a in range(-28, 209, 14)] + [(-7.85, DECK + 1.0, z)], (0, 0, 1), small, w=1.0, t=0.2, bevel=0)
    # The manhole.
    hatch, top = -12.0, OVAL_Y + OVAL_H
    y.turned("manhole", (0, top - 0.5, hatch), (0, 1, 0), [(0, 2.1), (1.3, 2.1), (1.3, 2.45), (1.6, 2.45)], tin, 16)
    y.turned("manhole_lid", (0, top + 1.1, hatch), (0, 1, 0), [(0, 2.4), (0.3, 2.4), (0.55, 1.4), (0.62, 0)], iron, 16)
    y.block("manhole_hinge", (-0.8, top + 0.75, hatch + 2.1), (0.8, top + 1.5, hatch + 3.0), small, 0.08)
    y.flat("manhole_dog", [(0, top + 1.0, hatch - 3.0), (0, top + 1.85, hatch - 2.6), (0, top + 1.85, hatch + 2.2)], (1, 0, 0), bare, w=0.7, t=0.22)
    # Boards along its back, a ladder up to them.
    for z in (-29.6, -22.6, -15.9):
        y.block(f"walk_bearer{z}", (-1.9, top - 0.25, z - 0.3), (1.9, top + 0.3, z + 0.3), small, 0)
    for x in SIDES:
        y.plank(f"walk{x}", (x * 0.95, top + 0.5, -31.6), (x * 0.95, top + 0.5, -14.9), (1, 0, 0), 1.75, 0.4, m["board"], 0.07)
    for x in (3.2, 6.1):
        y.flat(f"ladder{x}", [(x, DECK - 0.1, -35.6), (x, oval(90 - x * 7.5)[1] + 1.9, -34.6), (x, oval(90 - x * 7.5)[1] + 1.9, -31.4), (x, oval(90 - x * 7.5)[1] - 0.05, -31.2)], (1, 0, 0), small, w=0.6, t=0.3, bevel=0.05)
    for i in range(6):
        h = DECK + 1.6 + 1.75 * i
        z = -35.6 + (h - DECK) / 13.6
        y.pipe(f"rung{i}", [(3.2, h, z), (6.1, h, z)], 0.19, bare, sides=6)
    # The cock at the bottom of its end, turned by a lever, and the hose, laid in loops on the bed.
    x, h = -3.4, 8.3
    y.turned("outlet", (x, h, z0 - 0.9), (0, 0, -1), [(0, 1.25), (0.35, 1.25), (0.35, 0.6), (1.6, 0.6), (1.6, 0.95), (3.0, 0.95), (3.0, 0.6), (3.6, 0.6), (3.6, 0.85), (4.1, 0.85), (4.1, 0.5)], small, 10)
    y.flat("lever", [(x, h + 0.8, z0 - 3.2), (x, h + 1.35, z0 - 3.2), (x - 2.6, h + 1.7, z0 - 3.2)], (0, 0, 1), bare, w=0.5, t=0.2)
    line, z = [(x, h, z0 - 4.9), (x - 0.1, h - 0.5, z0 - 5.6), (x - 1.4, h - 1.9, z0 - 5.75), (-6.6, DECK + 0.5, -37.6)], -27.0
    for i in range(27):
        a = math.tau * (i / 11 - 0.25)
        c, q = math.cos(a), math.sin(a)
        line.append((-9.75 + 1.25 * c, DECK + 0.5 + 0.07 * i, z + math.copysign(abs(q) ** 0.8, q) * 8.6))
    y.cord("hose", line, m["hose"], 0.42, 7)
    a, b = V(line[-2]), V(line[-1])
    y.turned("nozzle", tuple(b), tuple(b - a), [(-0.3, 0.55), (0.5, 0.55), (0.5, 0.34), (2.2, 0.3)], bare, 8)


BODIES = {"cargo": cargo, "seats": benches, "turrets": guns, "tanker": tanker}


# --- the armour ----------------------------------------------------------------------------------------------------------------------------------

# How high the crew's eyes are: the slits' lower and upper edge.
SLIT = (17.1, 18.75)


def screen(x, h, out=0.0):
    """A point on the face of the windscreen's corner posts, which lean back, at x and the height h, out before it (build.py's cab). What closes the
    windscreen stands behind that face: the bow gun's barrel passes close before it."""
    return x, h, WALL + 0.28 - (h - 12.9) * 0.1431 + out


def bolted(y, m, name, corners, out, thick=0.4, holes=(), mat="steel", step=4.3, inset=0.62, bolts=True):
    """An armour plate by the corners of its outer face (convex, in order), a bolt every step along its edges."""
    y.plate(name, corners, out, thick, m[mat], 0.1, holes=holes, worn=0.35, shade=(0.86, 1.0))
    if not bolts:
        return
    pts, spots = [V(p) for p in corners], []
    mid, n = sum(pts, V()) / len(pts), (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized()
    n = n if n.dot(V(out)) > 0 else -n
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k, inward = max(1, round((b - a).length / step)), n.cross(b - a).normalized()
        inward = inward if inward.dot(mid - a) > 0 else -inward
        spots += [(a.lerp(b, (i + 0.5) / k) + inward * inset, n) for i in range(k)]
    y.rivets(f"{name}_bolts", spots, m["iron"], 0.3, 0.17, 4)


def jacket(y, m, name, h0, h1, a0, a1, mat="steel", r=5.75, bolts=True):
    """A plate bent round the boiler from a0 to a1 degrees (0 the left, 90 ahead)."""
    y.shell(name, 0.0, 7.2, r, h0, h1, a0, a1, 0.4, m[mat], 0.09, 28, 1, worn=0.35)
    if bolts:
        n = max(2, round((a1 - a0) / 28))
        way = [math.radians(a0 + (a1 - a0) * (i + 0.5) / n) for i in range(n)]
        y.rivets(f"{name}_bolts", [((math.cos(a) * r, h, 7.2 + math.sin(a) * r), (math.cos(a), 0, math.sin(a))) for a in way for h in (h0 + 0.7, h1 - 0.7)], m["iron"], 0.3, 0.17, 4)


def breastwork(y, m):
    """Plates round the deck, as high as the bow gunner's chest: before its front edge, across the corners behind the lamps' glass and along both sides, but
    for the gaps beside the cab where one steps up. An angle iron runs along their upper edge, knees on the boards hold them."""
    iron, low, top, thick = m["iron"], FOREDECK, 9.0, 0.4
    ax, az, bx, bz, end = 8.75, BOW + 0.02 + thick, 12.4 + thick, 37.3, 26.4         # the corners' outer edges ahead and beside, the sides' ends
    bolted(y, m, "breast_front", [(-ax, 5.35, az), (ax, 5.35, az), (ax, top, az), (-ax, top, az)], (0, 0, 1), thick, step=3.4, inset=0.45)
    y.iron("breast_rim", [(-ax + 0.1, top - 0.1, az - thick), (ax - 0.1, top - 0.1, az - thick)], (0, -1, 0), (0, 0, -1), iron, w=0.6, t=0.2)
    for x in (-7.4, -2.6, 3.9):
        y.wedge(f"breast_knee{x}", [(x + a, h, z) for a in (-0.15, 0.15) for h, z in ((low - 0.02, az - thick - 1.05), (low - 0.02, az - thick), (top - 0.72, az - thick), (top - 0.72, az - thick - 0.3))], iron, 0)
    for s in SIDES:
        # Over the lamp.
        name, n = f"{s}", V((s * (az - bz), 0, bx - ax)).normalized()
        bolted(y, m, f"breast_corner{name}", [(s * ax, 6.65, az), (s * bx, 6.65, bz), (s * bx, top, bz), (s * ax, top, az)], tuple(n), thick, step=5.0, inset=0.45)
        y.iron(f"breast_rim_corner{name}", [tuple(V((s * x, top - 0.14, z)) - n * (thick + 0.02)) for x, z in ((ax + 0.1, az - 0.1), (bx - 0.1, bz + 0.1))], (0, -1, 0), tuple(-n), iron, w=0.6, t=0.2)
        # Beside the deck: down over its edge where that is deep, over the mudguard behind it.
        y.wall(f"breast_side{name}", faces(s), s * (bx - thick), [(end, 5.55), (32.3, 5.55), (33.9, 4.35), (bz, 4.35), (bz, top), (end + 1.1, top), (end, top - 1.2)], thick, m["steel"], 0.1, worn=0.35)
        y.rivets(f"breast_side_bolts{name}", [((s * bx, h, z), (s, 0, 0)) for z, h in ((27.5, 5.95), (30.9, 5.95), (34.3, 4.95), (36.7, 4.95), (27.9, 8.5), (31.0, 8.5), (34.0, 8.5), (36.7, 8.5))], iron, 0.3, 0.17, 4)
        y.iron(f"breast_rim_side{name}", [(s * (bx - thick), top - 0.1, end + 1.2), (s * (bx - thick), top - 0.1, bz - 0.1)], (0, -1, 0), (-s, 0, 0), iron, w=0.6, t=0.2)
        for z in (27.5, 34.0, 36.7):
            y.wedge(f"breast_knee{name}{z}", [(x, h, z + a) for a in (-0.15, 0.15) for h, x in ((low - 0.02, s * (bx - thick - 1.05)), (low - 0.02, s * (bx - thick)), (top - 0.72, s * (bx - thick)), (top - 0.72, s * (bx - thick - 0.3)))], iron, 0)


def plates(y, m):
    """The second stage: steel plates fitted all round. The crew is closed in, with slits at their eyes, the doors still doors and the flaps still flaps; the
    bow gunner has a breastwork; plates over the roof, round the boiler (the gauge and the fire door left free), before both tanks."""
    iron, (a, b) = m["iron"], SLIT
    breastwork(y, m)
    for s in SIDES:
        name, out = f"{s}", (s, 0, 0)
        at = lambda z, h, x: (s * x, h, z)
        # The front below the windscreen: a plate round the flap and one on it, over its straps.
        y.wall(f"wall_plate{name}", "+z", WALL - 0.02, [(s * 0.72, 7.05), (s * 3.42, 7.05), (s * 3.42, 11.2), (s * 9.7, 11.2), (s * 9.7, 12.06), (s * 0.72, 12.06)], 0.4, m["steel"], 0.1, worn=0.35)
        y.rivets(f"wall_plate_bolts{name}", [((s * x, h, WALL + 0.38), (0, 0, 1)) for x, h in ((1.25, 7.6), (2.9, 7.6), (1.25, 9.5), (2.9, 9.5), (1.25, 11.55), (3.9, 11.63), (6.5, 11.63), (9.1, 11.63))], iron, 0.27, 0.15, 4)
        on = flap(s)
        face = V(on(0, 0, 1)) - V(on(0, 0, 0))
        y.plate(f"flap_plate{name}", [on(s * x, d, 0.74) for x, d in ((3.95, 0.45), (8.45, 0.45), (8.45, 2.3), (3.95, 2.3))], tuple(face), 0.32, m["steel"], 0.09, worn=0.35)
        y.rivets(f"flap_plate_bolts{name}", [(on(s * x, d, 0.74), tuple(face)) for x in (4.45, 7.95) for d in (0.9, 1.85)], iron, 0.27, 0.15, 4)
        # The windscreen: a slit on either side of the middle post, irons along its edges.
        y.plate(f"screen_plate{name}", [screen(s * x, h, -0.3) for x, h in ((0.52, 13.16), (11.1, 13.16), (11.1, 19.8), (0.52, 19.8))], (0, 0, 1), 0.36, m["steel"], 0.1, worn=0.35, shade=(0.86, 1.0),
                holes=[[screen(s * x, h, -0.3) for x, h in ((1.5, a), (9.8, a), (9.8, b), (1.5, b))]])
        y.rivets(f"screen_plate_bolts{name}", [(screen(s * x, h, -0.3), (0, 0, 1)) for x, h in ((1.15, 14.1), (1.15, 15.9), (3.6, 13.8), (6.3, 13.8), (9.0, 13.8), (3.6, 19.35), (7.8, 19.35))]
                 + [(screen(s * 10.85, h), (0, 0, 1)) for h in (14.3, 16.6, 18.7)], iron, 0.3, 0.17, 4)
        for h in (a - 0.2, b + 0.2):
            y.beam(f"screen_lip{name}{h:.0f}", [screen(s * 1.2, h, -0.23), screen(s * 10.1, h, -0.23)], (0.5, 0.28, 0), iron, 0)
        # The door: one plate below its handle, one over its opening, which clears the roof's rim as it swings; ahead of it two strips on the cab's side.
        bolted(y, m, f"door_plate{name}", [at(15.2, 4.3, 11.95), at(19.0, 4.3, 11.95), at(20.6, 5.9, 11.95), at(20.6, 9.0, 11.95), at(15.2, 9.0, 11.95)], out, 0.36)
        bolted(y, m, f"door_top{name}", [at(14.9, 11.6, 12.1), at(21.1, 11.6, 12.1), at(21.1, 19.05, 12.1), at(14.9, 19.05, 12.1)], out, holes=[[at(z, h, 12.1) for z, h in ((16.0, a), (20.0, a), (20.0, 18.3), (16.0, 18.3))]])
        bolted(y, m, f"side_top{name}", [at(21.4, 11.9, 12.1), at(23.3, 11.9, 12.1), at(23.3, 12.9, 12.1), at(22.35, 19.6, 12.1), at(21.4, 19.6, 12.1)], out, bolts=False)
        bolted(y, m, f"side_low{name}", [at(21.8, 7.25, 11.75), at(23.2, 7.25, 11.75), at(23.2, 10.35, 11.75), at(21.8, 10.35, 11.75)], out, 0.4, bolts=False)
        y.rivets(f"side_bolts{name}", [((s * 12.1, h, z), out) for h, z in ((12.5, 22.3), (14.7, 22.2), (16.9, 22.0), (19.1, 21.9))] + [((s * 11.75, h, 22.5), out) for h in (7.9, 9.7)], iron, 0.3, 0.17, 4)
        for h in (a - 0.2, 18.5):
            y.block(f"door_lip{name}{h:.0f}", (min(s * 11.95, s * 12.4), h - 0.14, 15.7), (max(s * 11.95, s * 12.4), h + 0.14, 20.3), iron, 0)
        # Behind the crew, beside the iron that keeps the heat off.
        bolted(y, m, f"back_plate{name}", [(s * 5.4, 12.2, 12.95), (s * 11.35, 12.2, 12.95), (s * 11.35, 19.7, 12.95), (s * 5.4, 19.7, 12.95)], (0, 0, -1),
               holes=[[(s * x, h, 12.95) for x, h in ((6.7, a), (10.0, a), (10.0, b), (6.7, b))]])
        # The roof.
        bolted(y, m, f"roof_plate{name}", [(s * 0.35, 21.4, 13.3), (s * 11.7, 21.4, 13.3), (s * 11.7, 21.4, 23.5), (s * 0.35, 21.4, 23.5)], (0, 1, 0), 0.42)
    for z in (14.6, 18.4, 22.2):
        y.block(f"roof_batten{z}", (-11.4, 20.56, z - 0.5), (11.4, 21.0, z + 0.5), iron, 0)
    # The boiler between its bands, but for the steam pipe and what the cab covers.
    for name, h0, h1, a0, a1 in (("upper_left", 16.25, 20.85, -92, 47), ("upper_right", 16.25, 20.85, 133, 236), ("lower_left", 11.05, 14.95, -92, -6), ("lower_right", 11.05, 14.95, 133, 236)):
        jacket(y, m, f"jacket_{name}", h0, h1, a0, a1)
    # The feed water beside the boiler, its glass left free; the tank below the platform, its bent pipe left free.
    bolted(y, m, "feed_plate", [(-12.5, 3.5, 3.0), (-12.5, 3.5, 11.15), (-12.5, 10.4, 11.15), (-12.5, 10.4, 3.0)], (-1, 0, 0))
    bolted(y, m, "feed_back_plate", [(-11.5, 3.5, 1.75), (-6.4, 3.5, 1.75), (-6.4, 10.4, 1.75), (-11.5, 10.4, 1.75)], (0, 0, -1))
    y.wall("low_plate", "+x", 11.85, [(1.5, -3.7), (8.5, -3.7), (8.5, 1.5), (6.6, 1.5), (6.6, -1.1), (3.5, -1.1), (3.5, 1.5), (1.5, 1.5)], 0.38, m["steel"], 0.1, worn=0.35)
    y.rivets("low_plate_bolts", [((12.23, h, z), (1, 0, 0)) for z in (2.4, 7.6) for h in (0.8, -2.9)], iron, 0.27, 0.17)


def grating(y, m, name, middle, u, v, wide, high, bars, thick=0.5):
    """A grating about its middle, wide along u and high along v: upright bars in a frame of flat iron."""
    c, u, v = V(middle), V(u).normalized(), V(v).normalized()
    n = u.cross(v)
    edge = lambda a, b, w, t=thick: y.beam(f"{name}{a[0]:.1f}{a[1]:.1f}{b[0]:.1f}{b[1]:.1f}", [tuple(c + u * p + v * q) for p, q in (a, b)], (w, t, 0), m["iron"], 0.05 if w > 0.5 else 0, up=tuple(n))
    a, b = wide / 2, high / 2
    for q in (-b + 0.35, b - 0.35):
        edge((-a, q), (a, q), 0.7)
    for p in (-a + 0.35, a - 0.35):
        edge((p, -b + 0.7), (p, b - 0.7), 0.7)
    for i in range(bars):
        p = -a + 0.7 + (wide - 1.4) * (i + 0.5) / bars
        edge((p, -b + 0.6), (p, b - 0.6), 0.42, thick - 0.14)


def barricade(y, m):
    """What was put up at the edge of the deck: two odd sheets before its front, boards on the right, a sheet and a board on the left, on stakes of flat iron
    bent over onto the boards."""
    iron, low, feet = m["iron"], FOREDECK, []
    stake = lambda name, foot, x, z, top, side: y.flat(name, [foot, (x, low + 0.1, z), (x, top, z)], side, iron, w=0.8, t=0.18, bevel=0)
    z = BOW - 0.1
    for x, top in ((-7.4, 8.5), (-2.4, 8.0), (2.5, 7.7), (5.9, 7.5)):
        stake(f"stake_front{x}", (x, low + 0.1, z - 1.0), x, z, top, (1, 0, 0))
        feet.append((x, low + 0.19, z - 0.6))
    z = BOW + 0.3
    y.plate("edge_tin", [(-8.6, 5.5, z), (-1.3, 5.3, z), (-1.0, 8.3, z), (-8.3, 8.9, z)], (0, 0, 1), 0.24, m["tank"], 0.08, dents=[((-4.6, 7.0, z), 2.6, 0.35)], worn=0.35)
    y.plate("edge_sheet", [(-1.6, 5.7, z + 0.24), (8.0, 5.5, z + 0.24), (8.3, 7.7, z + 0.24), (-1.5, 8.05, z + 0.24)], (0, 0, 1), 0.22, m["roof"], 0.07, dents=[((4.4, 6.7, z + 0.24), 1.8, -0.2)], worn=0.35)
    y.rivets("edge_bolts", [((x, h, z), (0, 0, 1)) for x, h in ((-7.4, 8.1), (-7.4, 6.0), (-2.4, 7.7), (-4.9, 5.85))] + [((x, h, z + 0.24), (0, 0, 1)) for x, h in ((2.5, 7.3), (2.5, 6.1), (5.9, 7.2), (5.9, 6.0))], iron, 0.27, 0.17)
    for s, places in ((-1, ((27.6, 9.0), (32.0, 9.2), (36.4, 9.3))), (1, ((27.4, 8.6), (33.9, 8.8), (36.7, 7.9)))):
        for z, top in places:
            stake(f"stake{s}{z}", (s * 11.2, low + 0.1, z), s * 12.28, z, top, (0, 0, 1))
            feet.append((s * 11.6, low + 0.19, z))
    y.rivets("stake_bolts", [(p, (0, 1, 0)) for p in feet], iron, 0.24, 0.15)
    for i, (h, z0, z1) in enumerate(((7.15, 26.7, 36.9), (8.75, 27.0, 37.6))):
        y.plank(f"edge_board{i}", (-12.56, h, z0), (-12.56, h + 0.12, z1), (0, 1, 0), 1.45, 0.36, m["board"], 0.08)
    y.plate("edge_left", [(12.6, h, z) for z, h in ((26.8, 6.0), (34.6, 5.8), (34.9, 8.7), (27.1, 9.0))], (1, 0, 0), 0.22, m["tank"], 0.07, dents=[((12.6, 7.4, 30.4), 2.2, 0.3)], worn=0.35)
    y.plank("edge_board_left", (12.8, 7.2, 33.0), (12.8, 7.0, 37.5), (0, 1, 0), 1.6, 0.36, m["board"], 0.08)
    y.rivets("edge_bolts_side", [((12.6, h, z), (1, 0, 0)) for z, h in ((27.5, 6.6), (27.5, 8.3))] + [((12.98, 7.1, z), (1, 0, 0)) for z in (33.9, 36.7)]
             + [((-12.74, h, z), (-1, 0, 0)) for z in (27.6, 32.0, 36.4) for h in (7.2, 8.8)], iron, 0.27, 0.17)


def scrap(y, m):
    """The first stage: what was to be had, hung and tied before what is hit first, gaps everywhere: gratings in the windscreen, odd sheets on the wall below
    it and at the edge of the deck, sheets and boards up to the crew's shoulders, boards on the roof, two halves of a drum tied round the boiler,
    boards before the feed water."""
    iron, bare = m["iron"], m["bare"]
    barricade(y, m)
    # The windscreen: a grating before the driver, half a one before the others, both behind the posts and tied to them.
    lean = (0, 1, -0.1431)
    grating(y, m, "screen_grate", screen(-5.85, 16.29, -0.54), (1, 0, 0), lean, 10.5, 6.35, 7, 0.46)
    grating(y, m, "screen_low_grate", screen(5.85, 14.91, -0.54), (1, 0, 0), lean, 10.5, 3.6, 8, 0.46)
    for x, h in ((-10.85, 14.6), (-10.85, 18.6), (10.85, 14.0), (10.85, 16.1)):
        ring = [(0.75, 0.1), (0.75, -0.75), (-0.0, -0.95), (-0.75, -0.75), (-0.75, 0.1), (0.0, 0.18)]
        y.cord(f"screen_tie{x}{h}", [screen(x + p, h + 0.12 * (i % 2), o) for i, (p, o) in enumerate(ring + ring[:1])], m["rope"], 0.15, 5)
    # The wall below it: a tin sheet riveted onto the passengers' flap, its grip in a hole, a darker one beside the driver's.
    z = WALL + 0.88
    y.plate("wall_tin", [(3.1, 7.1, z), (9.2, 6.8, z), (9.4, 10.4, z), (3.3, 10.7, z)], (0, 0, 1), 0.22, m["tank"], 0.08, dents=[((6.2, 9.7, z), 1.5, 0.16)],
            holes=[[(x, h, z) for x, h in cham(5.2, 7.75, 7.2, 8.6, 0.2)]], worn=0.35)
    y.plate("wall_sheet", [(-3.3, 7.0, WALL + 0.24), (-0.8, 7.1, WALL + 0.24), (-0.8, 11.9, WALL + 0.24), (-3.4, 11.7, WALL + 0.24)], (0, 0, 1), 0.22, m["roof"], 0.07, worn=0.35)
    ends = [(x, h) for x in (4.05, 8.35) for h in (8.0, 10.2)]
    for x, h in ends:
        y.block(f"wall_foot{x}{h}", (x - 0.25, h - 0.25, WALL + 0.32), (x + 0.25, h + 0.25, z - 0.2), iron, 0)
    y.rivets("wall_bolts", [((x, h, z), (0, 0, 1)) for x, h in ends] + [((x, h, WALL + 0.24), (0, 0, 1)) for x, h in ((-2.9, 7.5), (-1.25, 7.5), (-1.25, 11.4), (-2.9, 11.3))], iron, 0.27, 0.17)
    # The doors: a sheet to the driver's shoulders, a smaller one over its corner; boards on the other side.
    y.plate("door_sheet", [(-11.95, h, z) for z, h in ((14.6, 10.95), (21.0, 10.75), (21.2, 15.2), (18.0, 15.7), (14.4, 15.4))], (-1, 0, 0), 0.24, m["tank"], 0.08, dents=[((-11.95, 13.2, 16.6), 2.2, 0.3)], worn=0.35)
    y.plate("door_patch", [(-12.18, h, z) for z, h in ((17.2, 12.0), (21.2, 12.3), (20.9, 16.4), (17.4, 16.1))], (-1, 0, 0), 0.22, m["roof"], 0.07, worn=0.35)
    y.rivets("door_sheet_bolts", [((-11.95, h, z), (-1, 0, 0)) for z, h in ((15.2, 11.6), (18.0, 11.5), (20.4, 11.4), (15.1, 14.8))] + [((-12.18, h, z), (-1, 0, 0)) for z, h in ((17.9, 12.7), (20.5, 12.9), (18.0, 15.5), (20.3, 15.7))], iron, 0.27, 0.17)
    for i, (h, z0, z1) in enumerate(((13.9, 14.3, 21.1), (15.75, 13.9, 20.8))):
        y.plank(f"door_board{i}", (11.8, h, z0), (11.8, h + 0.15, z1), (0, 1, 0), 1.6, 0.36, m["board"], 0.08)
    for z in (15.4, 19.9):
        y.flat(f"door_batten{z}", [(12.08, 9.6, z), (12.08, 16.6, z)], (0, 0, 1), iron, w=0.8, t=0.18, bevel=0)
    # Behind the crew.
    for s in SIDES:
        for i, h in enumerate((14.0, 16.6)):
            y.plank(f"back_board{s}{i}", (s * 5.3, h, 13.0), (s * 11.5, h + 0.2 * s, 13.0), (0, 1, 0), 1.75, 0.36, m["board"], 0.08)
    # The roof: boards over the driver on two battens, a sheet beside them.
    for z in (14.8, 21.8):
        y.block(f"roof_batten{z}", (-11.9, 20.56, z - 0.45), (-0.7, 21.0, z + 0.45), iron, 0)
    for i in range(5):
        x = -10.7 + 2.2 * i
        y.plank(f"roof_board{i}", (x, 21.2, 13.4 + 0.5 * ((i * 3) % 4) / 3), (x + 0.1, 21.2, 23.7 - 0.7 * ((i * 2) % 3) / 2), (1, 0, 0), 1.95, 0.42, m["board"], 0.08)
    y.wall("roof_sheet", "+y", 20.82, [(0.4, 13.8), (9.8, 13.4), (10.1, 22.8), (0.7, 23.3)], 0.24, m["roof"], 0.08, dents=[(5.0, 18.2, 3.0, 0.3)], worn=0.35)
    y.rivets("roof_sheet_bolts", [((x, 21.06, z), (0, 1, 0)) for x, z in ((1.2, 14.4), (9.1, 14.1), (9.4, 22.1), (1.3, 22.6))], iron, 0.27, 0.17)
    # Round the boiler.
    jacket(y, m, "half_left", 15.0, 21.6, -88, 24, "sheet", 5.95, False)
    jacket(y, m, "half_right", 11.2, 20.4, 140, 234, "tank", 6.25, False)
    for i, (h, a0, a1, r) in enumerate(((16.4, -96, 32, 6.08), (20.2, -96, 32, 6.08), (12.6, 132, 240, 6.38), (19.0, 132, 240, 6.38))):
        way = [math.radians(a0 + (a1 - a0) * k / 8) for k in range(9)]
        rope(y, m, f"boiler_rope{i}", [(math.cos(a) * (r if 0 < k < 8 else 5.3), h + 0.15 * math.sin(2.3 * k), 7.2 + math.sin(a) * (r if 0 < k < 8 else 5.3)) for k, a in enumerate(way)], 0.17)
    # Before the feed water, hung over its edge.
    for i in range(4):
        z = 3.5 + 2.25 * i
        y.plank(f"feed_board{i}", (-12.35, 3.5, z), (-12.35, 10.2 + 0.6 * (i % 2), z), (0, 0, 1), 2.05, 0.4, m["board"], 0.08)
    for h in (5.0, 9.2):
        y.flat(f"feed_iron{h}", [(-12.63, h, 2.6), (-12.63, h, 11.4)], (0, 1, 0), iron, w=0.8, t=0.16, bevel=0)
    # The tank below the platform.
    y.plate("low_sheet", [(12.25, h, z) for z, h in ((1.7, -3.6), (8.3, -3.4), (8.4, -0.9), (1.6, -1.2))], (1, 0, 0), 0.22, m["roof"], 0.07, worn=0.35)
    for z in (2.4, 7.7):
        y.flat(f"low_iron{z}", [(12.1, 2.4, z), (12.1, 0.9, z), (12.37, -0.6, z), (12.37, -3.2, z)], (0, 0, 1), iron, w=0.7, t=0.16, bevel=0)


ARMOUR = {"scrap": scrap, "plates": plates}
