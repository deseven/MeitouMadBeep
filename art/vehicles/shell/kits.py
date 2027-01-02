"""What the Shell carries and wears, made as the boat is: a second hide slung between poles, crates of split sticks with their load roped down, a gun's
stand of three boughs, the tanks' keg, and the scrap armour: the beast's own scales laced to a pole beside the riders and on a hide hood over the bow.
Nothing here is let into the shell: it stands on the floor's poles, lies across the lip and is tied to the line rove through it.

Each function takes the materials (m) and the built shell (sh) and returns Blender objects in the vehicle's space."""
import math
import random

import bmesh
from mathutils import Vector

from common.blendkit import B, mesh_object
from common.formkit import capped, grid, prism, revolve, sweep
from vehicles.shell.hull import BIG, n3, on_big
from vehicles.shell.poles import carve, cords, hewn, lashing, pole, rope, through

# The front bench: its riders' seat points (Shell.cs's), a little closer together than the pair behind so that their outer feet clear the shell's
# side, and the pole under their knees (height, z, radius).
SEAT_X, SEAT_Y, SEAT_Z = 2.95, -2.5, 1.7
KNEES = (1.95, 5.0, 0.60)
# Where a gun's foot stands (Shell.cs's mount), and its gunner's seat point (x, z) on the floor.
GUN, GUNNER = Vector((0, 8.3, 4.5)), (0.0, 8.0)
KEG_R, KEG_L = 1.42, 4.2


def standing(at, turn):
    """Places in a thing that stands at at (its bottom's middle), turned by turn degrees: x across it, y up, z along it."""
    a = math.radians(turn)
    return lambda x, y, z: Vector((at[0] + x * math.cos(a) + z * math.sin(a), at[1] + y, at[2] - x * math.sin(a) + z * math.cos(a)))


def tied(name, m, sh, z, side, y, r, turns=3, thick=0.12):
    """Turns of cord over a pole lying across the lip at z, its middle at y, down round the line rove through the lip outside."""
    s, lines = sh.s_at(z, side), []
    low, _ = sh.wall(s, 1.45, True)
    for i in range(turns):
        x = max(abs(sh.outer_x(low.y, z, side)), abs(sh.lip(s).x) + 0.1) + 0.24 + 1.9 * thick * i
        d = r + 0.8 * thick
        lines.append([(side * x, y + b * d, z + a * d) for a, b in ((-1, 0), (-0.71, 0.71), (0, 1), (0.71, 0.71), (1, 0))] +
                     [(side * x, low.y + 0.25, z + 0.34), (side * x, low.y, z), (side * x, low.y + 0.25, z - 0.34)])
    return cords(name, lines, thick, m["cord"], sides=6, closed=True)


def crossed(name, m, over, r, under_y, half, turns=3, thick=0.12):
    """A square lashing where a pole along z (its middle at over, radius r) lies on a bar across: over the pole before and behind the bar, under the
    bar on either side of the pole. under_y is the bar's middle, half its half thickness along z and up."""
    x, y, z = over
    (hz, hy), lines = half, []
    arc = ((-1, 0), (-0.75, 0.75), (0, 1), (0.75, 0.75), (1, 0))
    for i in range(turns):
        o = 1.9 * thick * i
        d, e, q = hz + 1.0 * thick + o, r + 1.1 * thick + o, r + 0.8 * thick
        up, low = [(a * q, b * q) for a, b in arc], [(a * (hz + 0.8 * thick), b * (hy + 0.8 * thick)) for a, b in arc]
        lines.append([(x + a, y + b, z + d) for a, b in up] + [(x + e, under_y - b, z - a) for a, b in low] +
                     [(x - a, y + b, z - d) for a, b in up] + [(x - e, under_y - b, z + a) for a, b in low])
    return cords(name, lines, thick, m["cord"], sides=5, closed=True)


def knuckle(add, m, name, at, r, h, turn):
    """A great beast's vertebra stood on its end: the spool, two wings, the stump of the spine."""
    at = Vector(at)
    spool = [(0, r * 0.90), (0.12 * h, r), (0.32 * h, r * 0.76), (0.70 * h, r * 0.73), (0.88 * h, r), (h, r * 0.88)]
    add(revolve(name, at, (0.03, 1, 0.02), spool, m["bone"], segments=12))
    for k, (a, far) in enumerate(((0, 1.75), (180, 1.65), (95, 2.1))):
        w = math.radians(a + turn)
        out, side = Vector((math.cos(w), 0, math.sin(w))), Vector((-math.sin(w), 0, math.cos(w)))
        rows = []
        for o, tall, wide, dy in ((0.35, 0.40, 0.34, 0), (0.55, 0.30, 0.20, -0.02), (0.85, 0.36, 0.17, -0.08), (1.0, 0.20, 0.09, -0.10)):
            c = at + out * (r * far * o) + Vector((0, h * (0.52 + dy), 0))
            rows.append([c + side * (wide * r * math.cos(q)) + Vector((0, tall * r * math.sin(q), 0)) for q in (math.tau * i / 7 for i in range(7))])
        add(capped(f"{name}_wing{k}", rows, m["bone"]))


# --- the front bench ---------------------------------------------------------------------------------------------------------------------------

def seats(m, sh):
    """The bench for two: a pole across the lip, one under the knees on two of the beast's vertebrae, a hide slung from the one over the other."""
    parts = []
    add = parts.append
    bz, br = SEAT_Z - 1.35, 0.52
    y = max(sh.lip(sh.s_at(bz, side)).y for side in (-1, 1)) - 0.08 + br
    way = [(-9.5, y + 0.05, bz + 0.12), (-3, y - 0.04, bz - 0.05), (3, y, bz + 0.05), (9.3, y + 0.06, bz - 0.1)]
    add(pole("back_pole", way, br * 1.04, m["timber"], br * 0.94, sides=9, crook=0.06, seed=101))
    for side in (-1, 1):
        add(tied(f"back_tie{side}", m, sh, bz, side, y, br))
    ky, kz, kr = KNEES
    ends = [sh.inner_x(ky, kz, side) - side * 0.12 for side in (-1, 1)]
    way = [(ends[0], ky + 0.03, kz + 0.08), (0, ky - 0.03, kz), (ends[1], ky + 0.03, kz - 0.08)]
    add(pole("knee_pole", way, kr * 1.03, m["timber"], kr * 0.96, sides=9, crook=0.05, seed=103))
    for side in (-1, 1):
        x = side * 4.75
        knuckle(add, m, f"knuckle{side}", (x, 0.02, kz - side * 0.04), 0.88, ky - kr + 0.08, 30 if side > 0 else -160)
        add(lashing(f"knee_tie{side}", (x + side * 0.05, ky - 0.42, kz), (1, 0, 0), kr + 0.05, kr + 0.45, 4, 0.13, m["cord"], segments=12, square=2.6, seed=105 + side))
    add(sling("front_sling", m, y, bz, br))
    # Laced round the pole behind the backs.
    lines = []
    for k in range(9):
        x = -5.5 + 11.0 * k / 8
        lines.append([(x, y - 0.10, bz + br + 0.33), (x + 0.10, y + br + 0.32, bz + 0.12), (x + 0.24, y + 0.05, bz - br - 0.20), (x + 0.30, y - 0.62, bz - br * 0.7)])
    add(cords("front_lacing", lines, 0.10, m["cord"], sides=5))
    return parts


def sling(name, m, y, bz, br):
    """The hide: over the pole behind the backs, down under the riders and up over the pole at their knees, its edge hanging before it."""
    ky, kz, kr = KNEES
    y0, z0 = SEAT_Y + 4.5, SEAT_Z
    prof = [(y - 0.80, bz - br - 0.05), (y - 0.05, bz - br - 0.14), (y + br * 0.8, bz - br * 0.72), (y + br + 0.17, bz + 0.02), (y + br * 0.72, bz + br * 0.84),
            (y - 0.25, bz + br + 0.20), (y0 + 1.45, z0 - 0.60), (y0 + 0.38, z0 - 0.42), (y0 + 0.02, z0 + 0.12), (y0 - 0.06, z0 + 0.95), (y0 + 0.16, z0 + 1.9),
            (ky + kr * 0.95, kz - kr * 0.82), (ky + kr + 0.22, kz - 0.1), (ky + kr * 0.85, kz + kr * 0.97), (ky + 0.1, kz + kr + 0.22),
            (ky - 0.75, kz + kr + 0.18), (ky - 1.25, kz + kr + 0.10)]
    rows, n = [], 18
    for j, (yy, z) in enumerate(prof):
        v = j / (len(prof) - 1)
        reach = 6.1 - 0.30 * math.sin(3.4 * v + 0.2) - (0.55 if j > 13 else 0)
        row = []
        for i in range(n + 1):
            c = 2 * i / n - 1
            x = c * (reach + 0.34 * n3(v * 9 + 30, math.copysign(3, c), 0, 1.6))
            dip = -0.05 * math.cos(math.pi * x / SEAT_X) if 6 < j < 11 else 0
            drop = (j - 13) * (0.45 * n3(x + 20, 1, 0, 1.5) - 0.05) if j > 13 else -(1 - j) * 0.5 * n3(x + 50, 1, 0, 1.4) if j < 1 else 0
            row.append((x, yy + dip + drop + 0.05 * n3(x + 20, 5, z, 1.7), z + 0.05 * n3(x + 20, 2, yy, 1.3)))
        rows.append(row)
    return grid(name, rows, m["hide"], 0.15, outward=(0, -20, z0 + 3))


# --- the crates ---------------------------------------------------------------------------------------------------------------------------------

def crate(add, m, name, at, size, turn, seed, rows=4, lid=6):
    """A crate of split sticks laid up like a log hut's walls, tied at its corners, what is in it wrapped in hide; at: its bottom's middle."""
    rng, P, (w, h, d) = random.Random(seed), standing(at, turn), size
    t, k = h / rows, 0
    for i in range(rows):
        for lies_x in (True, False):
            y = (i + (0.25 if lies_x else 0.75)) * t
            for e in (-1, 1):
                off, o0, o1 = e * ((d if lies_x else w) / 2 - 0.25) + rng.uniform(-0.05, 0.05), rng.uniform(0, 0.28), rng.uniform(0, 0.28)
                half = (w if lies_x else d) / 2
                p, q = (P(-half - o0, y, off), P(half + o1, y, off)) if lies_x else (P(off, y, -half - o0), P(off, y, half + o1))
                wood = m["timber" if rng.random() < 0.7 else "wet"]
                add(hewn(f"{name}{k}", p, q, 0.50, t * 0.54, wood, segments=2, rough=0.10, seed=seed * 31 + k, chamfer=0.26))
                k += 1
    bale = [(x * (w / 2 - 0.55), z * (d / 2 - 0.55)) for x, z in ((-1, -0.75), (-0.8, -1), (0.8, -1), (1, -0.75), (1, 0.75), (0.8, 1), (-0.8, 1), (-1, 0.75))]
    add(capped(f"{name}_bale", [[P(x, y, z) for x, z in bale] for y in (0.10, h - 0.05)], m["hide"]))
    for i in range(lid):
        z = d * ((i + 0.5) / lid - 0.5)
        add(hewn(f"{name}_lid{i}", P(-w / 2 - rng.uniform(0.05, 0.3), h + 0.14, z), P(w / 2 + rng.uniform(0.05, 0.3), h + 0.14, z), d / lid * 0.90, 0.30,
                 m["timber" if rng.random() < 0.75 else "wet"], segments=2, rough=0.09, seed=seed * 37 + i, chamfer=0.3))
    along = P(0, 0, 1) - P(0, 0, 0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            corner = P(sx * (w / 2 - 0.22), h - 0.20 * t, sz * (d / 2 - 0.24))
            add(lashing(f"{name}_tie{sx}{sz}", corner, (0, 1, 0), 0.40, 0.40, 4, 0.10, m["cord"], up=along, segments=8, square=3.4, seed=seed + 2 * sx + sz))


def bundle(add, m, name, a, b, r, seed):
    """A hide rolled up and tied: its spiral shows at the ends."""
    a, b = Vector(a), Vector(b)
    w = (b - a).normalized()
    u = w.cross(Vector((0, 1, 0))).normalized()
    v, rows = u.cross(w), []
    for i in range(4):
        row = []
        for k in range(34):
            q = math.tau * k / 13
            rr = r * (0.26 + 0.74 * k / 33) * (1 + 0.05 * n3(k * 0.5, i, seed, 1.0))
            slip = 0.16 * n3(k * 0.4, i, seed + 5, 1.0) if i in (0, 3) else 0
            row.append(a + (b - a) * (i / 3) + w * slip + u * (rr * math.cos(q)) + v * (rr * 0.92 * math.sin(q)))
        rows.append(row)
    add(grid(name, rows, m["rawhide"], 0.12))
    for i, t in enumerate((0.2, 0.8)):
        add(lashing(f"{name}_tie{i}", a + (b - a) * t, w, r * 0.99, r * 0.93, 3, 0.10, m["cord"], segments=14, square=2, seed=seed + i))


def sack(add, m, name, at, r, h, lean, seed):
    """A hide sack tied at its neck."""
    rows = []
    for t, k in ((0, 0.62), (0.05, 0.90), (0.28, 1.04), (0.52, 0.96), (0.72, 0.66), (0.82, 0.30), (0.86, 0.27), (0.94, 0.46), (1.0, 0.50)):
        c = Vector(at) + Vector((lean[0] * t, h * t, lean[1] * t))
        fold = 0.10 if t < 0.75 else 0.22
        rows.append([c + Vector((math.cos(q), 0, math.sin(q))) * (r * k * (1 + fold * n3(math.cos(q) * 2, t * 5, math.sin(q) * 2 + seed, 1.0)))
                     for q in (math.tau * i / 14 for i in range(14))])
    add(capped(name, rows, m["rawhide"]))
    c = Vector(at) + Vector((lean[0], h, lean[1])) * 0.84
    add(lashing(f"{name}_tie", c, (lean[0], h, lean[1]), r * 0.27, r * 0.27, 3, 0.09, m["cord"], up=(0, 0, 1), segments=9, square=2, seed=seed))


def basket(add, m, name, at, r, h, seed):
    """A cane basket, coiled, with a lid on it."""
    prof, n = [], round(h / 0.46)
    for k in range(n):
        q = r * (0.82 + 0.20 * math.sin(math.pi * (0.12 + 0.70 * k / n)))
        prof += [(0.46 * k + 0.02, q - 0.09), (0.46 * k + 0.24, q + 0.08)]
    top = 0.46 * n
    q = prof[-1][1]
    prof += [(top + 0.02, q - 0.04), (top + 0.06, q + 0.16), (top + 0.28, q + 0.16), (top + 0.34, q * 0.80), (top + 0.52, q * 0.76), (top + 0.60, q * 0.45),
             (top + 0.76, q * 0.40), (top + 0.80, 0.16), (top + 1.02, 0.18)]
    add(revolve(name, at, (0.02, 1, 0.03), prof, m["cane"], segments=14))
    for k in range(3):
        w = math.tau * (k + 0.2 * seed) / 3
        p = Vector(at) + Vector((math.cos(w), 0, math.sin(w))) * (q + 0.17)
        add(cords(f"{name}_loop{k}", [[p + Vector((0, y, 0)) for y in (top - 0.75, top - 0.1, top + 0.42)]], 0.09, m["cord"], sides=5))


def cargo(m, sh):
    """The crates: two of split sticks, a lidded basket, a sack and a roll of hides, ropes over them from side to side."""
    parts = []
    add = parts.append
    crate(add, m, "crate_a", (-1.95, 0.02, 2.05), (5.8, 3.7, 4.7), 2, 7)
    crate(add, m, "crate_b", (-1.35, 0.02, 7.75), (4.5, 2.7, 4.0), -7, 9, rows=3, lid=5)
    basket(add, m, "creel", (3.55, 0.02, 1.7), 1.75, 2.75, 1)
    sack(add, m, "sack_a", (3.35, 0.0, 5.6), 1.55, 3.3, (-0.25, 0.1), 3)
    sack(add, m, "sack_b", (2.75, 0.0, 8.5), 1.15, 2.4, (0.35, -0.2), 8)
    bundle(add, m, "hides", (-4.7, 4.92, 1.55), (0.75, 4.92, 1.75), 0.86, 2)
    # From the line in the lip on one side over the load to the one on the other.
    ways = ((1.9, [(-5.2, 4.10, 1.75), (-4.1, 5.85, 1.62), (-2.0, 5.90, 1.66), (0.15, 5.84, 1.72), (1.3, 4.05, 1.8), (3.6, 3.98, 1.85), (5.4, 3.55, 1.9)], 1.6),
            (3.4, [(-5.1, 4.12, 3.5), (-2.0, 4.18, 3.55), (1.15, 4.10, 3.6), (3.3, 3.05, 4.6), (5.0, 2.95, 4.5)], 4.4),
            (7.6, [(-3.95, 3.10, 7.7), (-1.3, 3.18, 7.75), (1.2, 3.08, 7.7), (2.8, 2.55, 7.6), (4.6, 2.3, 7.4)], 7.2))
    for k, (za, mid, zb) in enumerate(ways):
        a, b = (sh.wall(sh.s_at(z, side), 1.0, False, 0.10)[0] for z, side in ((za, -1), (zb, 1)))
        add(rope(f"over{k}", [a, *mid, b], 0.13, m["cord"], step=1.1, sides=6))
        for i, p in enumerate((a, b)):
            add(lashing(f"over_knot{k}{i}", p, (1, 0.6 if i else -0.6, 0), 0.18, 0.18, 2, 0.11, m["cord"], segments=8, seed=k + i))
    return parts


# --- the gun's stand --------------------------------------------------------------------------------------------------------------------------

def turret(m, sh):
    """The gun's stand: three boughs from the floor into a round of wood, a gun's foot on its top; sticks between them, stays to the lip. Ahead of it the
    gunner's stool, beside it a chest of ammunition."""
    parts = []
    add = parts.append
    gx, top, gz = GUN
    add(revolve("round", (gx, top - 0.95, gz), (0, 1, 0), [(0, 1.22), (0.10, 1.34), (0.86, 1.42), (0.95, 1.33)], m["wet"], segments=18))
    add(revolve("round_hoop", (gx, top - 0.42, gz), (0, 1, 0), [(0, 1.46), (0.34, 1.48)], m["rust"], segments=18, thickness=0.10))
    # Planks under the feet spread the weight over the floor's poles.
    add(hewn("sole_a", (-4.7, 0.26, 6.05), (4.75, 0.26, 6.15), 1.25, 0.48, m["wet"], segments=5, seed=121))
    add(hewn("sole_b", (-1.9, 0.26, -0.45), (1.95, 0.26, -0.35), 1.25, 0.48, m["wet"], segments=3, seed=122))
    legs = [(Vector((x, top - 0.75, gz + z)), Vector((fx, 0.38, fz))) for x, z, fx, fz in ((-0.68, 0.25, -3.85, 6.1), (0.68, 0.25, 3.90, 6.15), (0.02, -0.65, 0.05, -0.4))]
    for k, (a, b) in enumerate(legs):
        add(pole(f"leg{k}", [a, a.lerp(b, 0.4), a.lerp(b, 0.75), b], 0.50, m["timber"], 0.58, sides=9, crook=0.09, seed=125 + k))
        add(lashing(f"leg_tie{k}", a.lerp(b, 0.085), b - a, 0.60, 0.60, 4, 0.13, m["rope"], up=(0, 0, 1), segments=10, square=2, seed=131 + k))

    def on(k, y):
        a, b = legs[k]
        return a.lerp(b, (a.y - y) / (a.y - b.y))
    for k, (i, j, y) in enumerate(((0, 1, 2.55), (1, 2, 3.0), (2, 0, 2.75))):
        p, q = on(i, y), on(j, y)
        out = (p - q).normalized()
        add(pole(f"brace{k}", [p + out * 0.75, p.lerp(q, 0.5), q - out * 0.75], 0.27, m["timber"], 0.24, sides=7, crook=0.06, seed=135 + k))
    for k in range(3):
        a, b = legs[k]
        add(lashing(f"brace_tie{k}", on(k, 2.78), b - a, 0.78, 0.78, 4, 0.12, m["cord"], up=(0, 0, 1), segments=10, square=2.4, seed=141 + k))
    # Stays from its head to the lip on either side.
    for side in (-1, 1):
        s = sh.s_at(4.4, side)
        low = sh.wall(s, 1.05, False, 0.10)[0]
        add(rope(f"stay{side}", [(side * 1.27, top - 1.25, gz), low], 0.13, m["cord"], step=1.5, sag=0.10))
        add(lashing(f"stay_knot{side}", low, (side, -0.8, 0), 0.18, 0.18, 2, 0.11, m["cord"], segments=8, seed=145))
    add(lashing("stay_wound", (gx, top - 1.27, gz), (0, 1, 0), 1.16, 1.16, 3, 0.13, m["cord"], up=(0, 0, 1), segments=16, square=2, seed=147))
    chest(add, m, "chest", (-4.05, 0.03, 1.9), (3.2, 2.0, 2.3), 6, 151)
    stool(add, m, "stool", (GUNNER[0], 0.0, GUNNER[1]), 4.5)
    return parts


def stool(add, m, name, at, top):
    """The stump of a great leg bone stood on its knuckle, a hide pad tied over it."""
    rows, h = [], top - 0.55
    for t, r in ((0, 1.10), (0.05, 1.26), (0.16, 1.22), (0.32, 0.86), (0.60, 0.74), (0.80, 0.84), (0.93, 1.02), (1.0, 0.98)):
        lobes = 0.13 * max(0.0, 1 - t / 0.3) + 0.05
        rows.append([Vector(at) + Vector((math.cos(q) * r * (1 + lobes * math.cos(2 * q + 0.6)), h * t, math.sin(q) * r * (1 + lobes * math.cos(3 * q))))
                     for q in (math.tau * i / 14 for i in range(14))])
    add(capped(name, rows, m["bone"]))
    rows = []
    for y, r in ((-0.85, 1.06), (-0.62, 1.22), (-0.32, 1.10), (-0.16, 1.28), (0.18, 1.50), (0.44, 1.40), (0.56, 1.02), (0.55, 0.45)):
        hang = 0.16 if y < -0.5 else 0
        rows.append([Vector(at) + Vector((math.cos(q) * r * (1 + 0.05 * math.sin(4 * q + y)), h + y + hang * n3(math.cos(q) * 2, y, math.sin(q) * 2, 1.0), math.sin(q) * r))
                     for q in (math.tau * i / 16 for i in range(16))])
    add(capped(f"{name}_pad", rows, m["hide"]))
    add(lashing(f"{name}_tie", Vector(at) + Vector((0, h - 0.30, 0)), (0, 1, 0), 1.10, 1.10, 2, 0.11, m["cord"], up=(0, 0, 1), segments=14, square=2, seed=155))


def chest(add, m, name, at, size, turn, seed):
    """A wooden chest with a board lid, two iron straps round it and rope handles; at: its bottom's middle."""
    (w, h, d), P, n = size, standing(at, turn), 3

    def board(what, a, b, wide, high, mat, k):
        add(hewn(f"{name}_{what}{k}", a, b, wide, high, mat, segments=1, rough=0.05, seed=seed + k, chamfer=0.12))
    for i in range(n):
        y = h * (i + 0.5) / n
        for e in (-1, 1):
            side, end = e * (d / 2 - 0.14), e * (w / 2 - 0.10)
            board("long", P(-w / 2, y, side), P(w / 2, y, side), 0.28, h / n * 0.95, m["timber"], 7 * i + e)
            board("end", P(end, y, -d / 2 + 0.26), P(end, y, d / 2 - 0.26), 0.26, h / n * 0.95, m["wet"], 9 * i + e)
    for i in range(3):
        z = d * ((i + 0.5) / 3 - 0.5)
        board("lid", P(-w / 2 - 0.14, h + 0.13, z), P(w / 2 + 0.14, h + 0.13, z), d / 3 * 0.96, 0.26, m["timber"], 40 + i)
    for x in (-w * 0.30, w * 0.30):
        way = [P(x, 0.0, -d / 2 - 0.05), P(x, h + 0.30, -d / 2 - 0.05), P(x, h + 0.30, d / 2 + 0.05), P(x, 0.0, d / 2 + 0.05)]
        add(sweep(f"{name}_strap{x:.1f}", way, [(-0.20, -0.04), (0.20, -0.04), (0.20, 0.04), (-0.20, 0.04)], m["rust"], up=P(1, 0, 0) - P(0, 0, 0)))
    for e in (-1, 1):
        x = e * (w / 2 + 0.04)
        grip = [P(x, h * 0.70, -0.5), P(x + e * 0.22, h * 0.52, -0.28), P(x + e * 0.24, h * 0.50, 0.28), P(x, h * 0.70, 0.5)]
        add(cords(f"{name}_grip{e}", [grip], 0.10, m["cord"], sides=5))


# --- the tanks ---------------------------------------------------------------------------------------------------------------------------------

def keg(m, at):
    """A tank: a keg hooped with iron, a rope round its belly, two wedges under it. The same turned about, so both bays draw it."""
    parts = []
    add = parts.append
    c, r, L = Vector(at), KEG_R, KEG_L
    ax = Vector((0, 0, 1))
    prof = [(-L / 2 + 0.16, r * 0.68), (-L / 2 + 0.16, r * 0.76), (-L / 2, r * 0.78), (-L / 2, r * 0.86), (-L * 0.26, r * 0.97), (0, r),
            (L * 0.26, r * 0.97), (L / 2, r * 0.86), (L / 2, r * 0.78), (L / 2 - 0.16, r * 0.76), (L / 2 - 0.16, r * 0.68)]
    add(revolve("keg", c, ax, prof, m["wet"], segments=16))
    for k, t in enumerate((-0.36, 0.34)):
        add(revolve(f"hoop{k}", c + ax * (L * t - 0.2), ax, [(0, r * 0.93 + 0.08), (0.4, r * 0.95 + 0.08)], m["rust"], segments=16, thickness=0.13))
    add(revolve("bung", c + Vector((0, r - 0.06, 0)), (0, 1, 0), [(0, 0.34), (0.32, 0.30)], m["timber"], segments=8))
    add(lashing("keg_strap", c + ax * -0.75, ax, r + 0.02, r + 0.02, 3, 0.13, m["rope"], segments=16, square=2.0, seed=95))
    for side in (-1, 1):
        a = c + Vector((side * 0.98, -r + 0.02, 0))
        rows = [[a + Vector((side * x, y, z)) for x, y in ((-0.42, 0.02), (0.50, 0.02), (0.50, 0.62), (0.30, 0.62))] for z in (-1.35, 1.35)]
        add(capped(f"wedge{side}", rows, m["timber"]))
    return parts


def hose(m, at, end):
    """A tank's hose, from its bung over the motor's pole to the block under the engine (end)."""
    c, side = Vector(at), math.copysign(1, at[0])
    way = [c + Vector((-side * x, KEG_R + y, z)) for x, y, z in ((0, 0.05, 0), (0.35, 0.62, -0.35), (1.25, 1.0, -1.6))] + [end + Vector((side * 0.30, 0.40, 3.7)), end]
    return rope(f"hose{side}", way, 0.15, m["pitch"], step=1.3, sides=6)


# --- the scrap armour --------------------------------------------------------------------------------------------------------------------------

def scute(name, place, w, h, c, mat, m, upright=True, thick=0.30, bulge=0.55, holes=(), seed=1):
    """One of the beast's scales of mat, w wide and h high: place(x, y, d) is the point x across, y up and d out from its middle. Its outline is the
    outermost ring of plate c of the horn's texture, its face a low hill round the plate's oldest spot, its back hollow and pale as the shell's
    inside; holes (x, y) are bored through. upright: the plate's length runs up it instead of across."""
    rng, at = random.Random(seed), BIG[c]
    # The outline: along each edge to the corner, over the cut corner, along the next.
    cut = 1 / 0.56 - 1
    ring = []
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        quarter = [(1, 0), (1, cut * 0.5), (1, cut), (cut, 1), (cut * 0.5, 1)]
        if sx * sy < 0:
            quarter = [(0, 1), (cut * 0.5, 1), (cut, 1), (1, cut), (1, cut * 0.5)]
        ring += [(sx * a, sy * b) for a, b in quarter]
    edge = [1 - 0.018 * rng.random() - (0.045 if rng.random() < 0.10 else 0) for _ in ring]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    uv = {}

    def vert(gx, gy, g, k, d):
        a = gx * g * (1 - at[0] if gx > 0 else at[0]) + at[0]
        b = gy * g * (1 - at[1] if gy > 0 else at[1]) + at[1]
        f = 1 - (1 - k) * g ** 3
        x, y = ((b - 0.5) * w, (0.5 - a) * h) if upright else ((a - 0.5) * w, (0.5 - b) * h)
        v = bm.verts.new(B(place(x * f, y * f, d)))
        a, b = min(1.0, max(0.0, a)), min(1.0, max(0.0, b))
        uv[v] = Vector((*on_big(c, a, b), 1.0)), Vector((0.137 * seed + 0.2 * a, (830 + 150 * b) / 1024, 1.0))
        return v
    rows = []
    for g, hill, under in ((0.28, 0.84, 0), (0.55, 0.60, 0), (0.80, 0.36, 0), (0.96, 0.20, 0), (1.0, 0.08, 0), (0.99, 0, 1), (0.80, 0.34, 1), (0.40, 0.72, 1)):
        d = bulge * hill - thick * under
        rows.append([vert(gx, gy, g, k, d + 0.05 * rng.uniform(-1, 1) * (g > 0.5)) for (gx, gy), k in zip(ring, edge)])
    first, last, n = vert(0, 0, 0, 1, bulge), vert(0, 0, 0, 1, bulge * 0.95 - thick), len(ring)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append(((first, rows[0][i], rows[0][j]), 0))
        faces.append(((last, rows[-1][j], rows[-1][i]), 1))
        for k, (p, q) in enumerate(zip(rows, rows[1:])):
            faces.append(((p[i], q[i], q[j], p[j]), int(k > 4)))
    for corners, back in faces:
        f = bm.faces.new(corners)
        f.smooth, f.material_index = True, back
        for loop in f.loops:
            loop[layer] = uv[loop.vert][back]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    ob.data.materials.append(m["hollow"])
    if holes:
        cutters, bore = [], [(0.20 * math.cos(math.tau * k / 7), 0.20 * math.sin(math.tau * k / 7)) for k in range(7)]
        for i, (x, y) in enumerate(holes):
            p, q = Vector(place(x, y, 0)), Vector(place(x, y, 1))
            cutters.append(prism(f"{name}_bore{i}", p + (q - p) * 0.2, q - p, bore, 1.2))
        carve(ob, cutters, m["pitch"])
    return ob


# The scales beside the riders, by side: the middle's z, width, height, the texture's plate, turn (degrees), how far over the pole.
RAIL_SCALES = {-1: ((-6.55, 4.4, 5.3, 0, 3, 0.10), (-9.85, 4.7, 5.7, 1, -2, 0.30), (-13.1, 4.2, 5.1, 2, 4, 0.05)),
               1: ((-7.5, 4.6, 5.5, 2, -5, 0.15), (-12.35, 4.4, 5.0, 3, 6, 0.10))}
# The bow's: how far off the middle (toward the port side), z, width, length, plate, turn.
HOOD_SCALES = ((0.10, 16.05, 5.3, 3.5, 2, 2), (-0.10, 18.95, 5.1, 3.6, 0, -3), (0.05, 21.75, 4.4, 3.1, 1, 2), (4.55, 17.0, 3.4, 3.5, 3, 5), (4.15, 20.45, 3.1, 3.2, 1, -4),
               (-4.6, 17.45, 3.5, 3.6, 1, -6), (-4.1, 20.9, 3.1, 3.0, 2, 4))
# Where the hood begins and ends.
HOOD = (14.4, 22.6)


def scrap(m, sh, dash, beam):
    """The scrap armour. Beside the riders a pole from the dash's end to the beam's, scales laced to it: three lapped ones on the driver's side, two on the
    passenger's. Over the bow a hide on two ribs, more scales on it. dash and beam: (z, middle's height, half thickness along z and up)."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        a, b = (Vector((side * 9.2, y + hy + 0.36, z)) for z, y, hz, hy in (dash, beam))
        way = (b - a).normalized()
        add(pole(f"rail{side}", [a - way * 1.2, a.lerp(b, 0.35), a.lerp(b, 0.7), b + way * 1.1], 0.36, m["timber"], 0.31, sides=8, crook=0.05, seed=161 + side))
        for part, at, (z, y, *half) in (("fore", a, dash), ("aft", b, beam)):
            add(crossed(f"rail_{part}{side}", m, at, 0.36, y, half))
        for k, (z, w, h, c, turn, lift) in enumerate(RAIL_SCALES[side]):
            on = a + way * ((z - a.z) / way.z)
            scale_on_rail(add, m, f"scale{side}{k}", on, way, side, w, h, c, turn, lift, 171 + 3 * k + side)
    hood(add, m, sh)
    return parts


def scale_on_rail(add, m, name, on, way, side, w, h, c, turn, lift, seed):
    """A scale laced to the pole beside the riders at on: hollow side in, a little proud of the next one with its aft end."""
    out, q = Vector((side, 0, 0)), math.radians(turn)
    fore, up = -way, Vector((side * 0.07, 1, 0)).normalized()
    mid = on + out * 0.34 + Vector((0, lift, 0))

    def place(x, y, d):
        x, y = x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q)
        return mid + fore * x + up * y + out * (d - x * x / 11 - 0.11 * x)
    pairs = [(e * w * 0.25, y) for e in (-1, 1) for y in (0.62, -0.62)]
    add(scute(name, place, w, h, c, m[f"scale{seed % 3}"], m, holes=pairs, seed=seed))
    # Two turns of cord a pair, round the pole behind.
    lines = []
    for e in (-1, 1):
        for i in (-0.10, 0.10):
            x = e * w * 0.25 + i
            hill = 0.36
            near = on + fore * x
            lines.append([place(x, 0.62, hill - 0.25), place(x, 0.50, hill + 0.12), place(x, -0.50, hill + 0.12), place(x, -0.62, hill - 0.25),
                          near - out * 0.20 - up * 0.50, near - out * 0.47, near - out * 0.20 + up * 0.50])
    add(cords(f"{name}_tie", lines, 0.11, m["cord"], sides=5, closed=True))


def hood(add, m, sh):
    """The hide over the bow: on two of the beast's ribs that stand inside the lip and a stick between them, its hems over the lip and held down by a stick
    in each; scales sewn on it, lapped as they grew."""
    z0, z1 = HOOD
    lips = {}

    def section(z):
        key = round(z, 3)
        if key not in lips:
            lips[key] = [(sh.s_at(z, side), sh.lip(sh.s_at(z, side))) for side in (-1, 1)]
        return lips[key]

    def top(z):
        return 8.15 - 0.35 * (z - z0) / (z1 - z0)

    def bow(z):
        """The arc from lip to lip at z: its middle, its radius, half its angle, how much higher its port end is."""
        (_, a), (_, b) = section(z)
        half, foot = (b.x - a.x) / 2 + 0.32, (a.y + b.y) / 2 + 0.2
        rise = top(z) - foot
        r = (half * half + rise * rise) / (2 * rise)
        return Vector(((a.x + b.x) / 2, top(z) - r, z)), r, math.asin(half / r), b.y - a.y

    def arch(u, z, lift=0.0):
        """The hide's place u of the way over from the starboard lip (0) to the port one (1), lift over it, and the way up from it."""
        c, r, wide, tilt = bow(z)
        n = Vector((math.sin((2 * u - 1) * wide), math.cos((2 * u - 1) * wide), 0))
        sag = 0.20 * math.sin(math.pi * (z - z0) / (z1 - z0)) * math.sin(math.pi * u)
        return c + n * (r + lift) + Vector((0, (u - 0.5) * tilt - sag, 0)), n
    # The ribs, their feet against the inside of the lip.
    for k, (z, r) in enumerate(((z0 + 0.45, 0.42), (z1 - 0.45, 0.34))):
        feet = [[sh.wall(section(z)[i][0], l, False, r + 0.12)[0] for l in (3.0, 1.9, 0.9)] for i in (0, 1)]
        over = [arch(u, z, -r - 0.05)[0] for u in (0.09, 0.22, 0.36, 0.5, 0.64, 0.78, 0.91)]
        way = through(feet[0] + over + feet[1][::-1], 1.0)
        add(pole(f"hood_rib{k}", way, r * 1.15, m["bone"], r * 0.8, sides=8, crook=0.05, rough=0.04, seed=181 + k, exact=True))
    ridge = [arch(0.5, z, -0.95 if z in (z0, z1) else -0.80)[0] for z in (z0, (z0 + z1) / 2, z1)]
    add(pole("hood_ridge", [ridge[0] - Vector((0, 0, 0.9)), ridge[1], ridge[2] + Vector((0, 0, 0.7))], 0.27, m["timber"], 0.22, sides=7, crook=0.05, seed=184))
    for k, p in enumerate((arch(0.5, z0 + 0.45, -0.62)[0], arch(0.5, z1 - 0.45, -0.58)[0])):
        add(lashing(f"hood_tie{k}", p, (0.7, 0, 0.7), 0.50, 0.56, 4, 0.10, m["cord"], segments=10, seed=185 + k))
    # The hide, from hem to hem.
    rows, n = [], 14
    for j in range(10):
        v = j / 9
        zz = z0 + (z1 - z0) * v
        row = []
        for i, l in ((0, 1.62), (0, 1.0), (0, 0.4)):
            row.append(hem(sh, section(zz)[i][0], l, zz))
        for i in range(n + 1):
            u = 0.015 + 0.97 * i / n
            edge = (0.55 * n3(u * 9, 4, 0, 1.0) * ((v < 0.05) - (v > 0.95))) if v < 0.05 or v > 0.95 else 0
            p, nn = arch(u, zz)
            row.append(p + nn * (0.07 * n3(u * 7, zz, 3, 1.5)) + Vector((0, 0, edge)))
        for i, l in ((1, 0.4), (1, 1.0), (1, 1.62)):
            row.append(hem(sh, section(zz)[i][0], l, zz))
        rows.append(row)
    add(grid("hood", rows, m["rawhide"], 0.14, outward=(0, 0, (z0 + z1) / 2)))
    # A stick in each hem, whipped to it, and two ropes from the one to the other over the hide.
    for i, side in enumerate((-1, 1)):
        way = [hem(sh, sh.s_at(z, side), 1.62, z, 0.42) for z in (z0 - 0.6, z0 + 2.2, z0 + 5.0, z1 - 0.2)]
        add(pole(f"hem_stick{side}", way, 0.23, m["timber"], 0.19, sides=7, crook=0.04, seed=191 + side))
        lines = []
        for k in range(9):
            z = z0 + 0.5 + (z1 - z0 - 1.2) * k / 8
            s = sh.s_at(z, side)
            c, up, nn = hem(sh, s, 1.62, z, 0.42), sh.inner(s, 1.6)[2], sh.wall(s, 1.62, True)[1]
            lines.append([c + (up * 0.34 + Vector((0, 0, 0.12))) * math.cos(w) + nn * (0.33 * math.sin(w)) for w in (math.tau * q / 6 for q in range(6))])
        add(cords(f"hem_whip{side}", lines, 0.085, m["cord"], sides=5, closed=True))
    for k, z in enumerate((z0 + 0.75, z1 - 1.0)):
        line = [hem(sh, sh.s_at(z, -1), l, z, 0.45) for l in (1.55, 0.7)]
        line += [arch(u, z, 0.12)[0] for u in (0.03, 0.12, 0.25, 0.38, 0.5, 0.62, 0.75, 0.88, 0.97)]
        line += [hem(sh, sh.s_at(z, 1), l, z, 0.45) for l in (0.7, 1.55)]
        add(rope(f"hood_rope{k}", line, 0.13, m["cord"], step=1.4, sides=6))
    # The scales, laid as they lay on the beast: a row down the middle, two to either side.
    def over(s, z):
        """How far over the arch at z lies s along it from its crown toward the port side."""
        _, r, wide, _ = bow(z)
        return min(0.99, max(0.01, 0.5 + s / (2 * r * wide)))
    for k, (s, z, w, h, c, turn) in enumerate(HOOD_SCALES):
        q = math.radians(turn)

        def place(x, y, d):
            x, y = x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q)
            zz = min(max(z + y, z0 - 0.5), z1 + 0.8)
            return arch(over(s + x, zz), zz, d + 0.40 - 0.09 * y)[0]
        spots = [(e * w * 0.27, h * 0.34) for e in (-1, 1)]
        add(scute(f"hood_scale{k}", place, w, h, c, m[f"scale{(k + k // 3) % 3}"], m, upright=False, bulge=0.62, holes=spots, seed=201 + k))
        lines = [[place(x + i, yy, d) for yy, d in ((y, 0.05), (y + 0.05, 0.42), (h * 0.5 + 0.10, 0.10), (h * 0.5 + 0.35, -0.55))] for x, y in spots for i in (-0.09, 0.09)]
        add(cords(f"hood_sewn{k}", lines, 0.10, m["cord"], sides=5))


def hem(sh, s, l, z, lift=0.30):
    """The hide's place outside the lip, l down from it, its edge uneven."""
    return sh.wall(s, l + (0.35 * n3(z, l, 8, 1.7) if l > 1.3 and lift == 0.30 else 0), True, lift)[0]
