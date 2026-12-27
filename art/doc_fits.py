"""What is fitted to the Doc (build_doc.py exports it, in the vehicle's space): in the bay between the bulwarks the benches, a load of crates and
casks, or a harpooner's pulpit with a gun's pedestal; round the dock two stages of armour. All of it comes from the same wrecks as the boat:
planks and pipe, pieces cut from a white tank, the rusty ribbed skin of the other body.
"""
import math
import random

from mathutils import Matrix, Vector

from blendkit import box, cylinder, vary
from doc_base import (BEAMS, BEAM_TOP, FLOOR, RAIL_TOP, RAIL_X, RINGS, SHIELD_HOOP, SHIELD_LOW, SHIELD_TOP, back_plane, loop, rib_half, rope,
                      timber)
from formkit import bolts, capped, grid, lined, pipe, revolve, sweep

# The benches' riders (MadBeepMod's seats): their rows and how far off the middle they sit.
ROWS, BENCH_X = (5.2, -1.8), 3.0
# The gun's foot on its pedestal, and the pulpit's floor under its gunner (MadBeepMod's mount and DocPulpit): so far ahead that the longest
# barrel swings clear of the lamp, on boards that lie over the toe board and the forward timber and stand out over the water.
GUN, PULPIT = (0.6, 13.9, 10.1), 5.6


def crate(add, name, lo, hi, m, rng, rows=3, wood="timber", iron="iron", turn=0.0):
    """A crate: a course of boards for each of rows and a lid of boards, two iron bands round it; turned about its middle by turn degrees."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    lid = 0.42
    along = "z" if z1 - z0 > x1 - x0 else "x"
    step = (y1 - lid - y0) / rows
    parts = [timber(f"{name}{k}", (x0, y0 + k * step, z0), (x1, y0 + (k + 1) * step - 0.05, z1), m[wood], along, 0.07, 0.03, (0.62, 0.9),
                    rng) for k in range(rows)]
    n = 3
    for k in range(n):
        if along == "z":
            a, b = x0 - 0.08 + (x1 - x0 + 0.16) * k / n, x0 - 0.08 + (x1 - x0 + 0.16) * (k + 1) / n
            parts.append(timber(f"{name}_lid{k}", (a, y1 - lid, z0 - 0.08), (b - 0.06, y1, z1 + 0.08), m[wood], "z", 0.07, 0.02, (0.7, 1.0), rng))
        else:
            a, b = z0 - 0.08 + (z1 - z0 + 0.16) * k / n, z0 - 0.08 + (z1 - z0 + 0.16) * (k + 1) / n
            parts.append(timber(f"{name}_lid{k}", (x0 - 0.08, y1 - lid, a), (x1 + 0.08, y1, b - 0.06), m[wood], "x", 0.07, 0.02, (0.7, 1.0), rng))
    for k, t in enumerate((0.18, 0.82)):
        if along == "z":
            z = z0 + (z1 - z0) * t
            parts.append(box(f"{name}_band{k}", (x0 - 0.14, y0, z - 0.26), (x1 + 0.14, y1 + 0.06, z + 0.26), m[iron], 0.05))
        else:
            x = x0 + (x1 - x0) * t
            parts.append(box(f"{name}_band{k}", (x - 0.26, y0, z0 - 0.14), (x + 0.26, y1 + 0.06, z1 + 0.14), m[iron], 0.05))
    for ob in parts:
        if turn:
            turned(ob, ((x0 + x1) / 2, y0, (z0 + z1) / 2), (0, 1, 0), turn)
        add(ob)


def turned(ob, centre, axis, degrees):
    """The object turned about a game axis through a game point."""
    to = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))       # game to Blender axes
    c = to @ Vector(centre)
    # A mirrored frame turns the other way round.
    ob.data.transform(Matrix.Translation(c) @ Matrix.Rotation(-math.radians(degrees), 4, to @ Vector(axis)) @ Matrix.Translation(-c))
    return ob


def strap(name, path, width, thick, mat, up=(0, 0, 1), edge=0.05):
    """Flat iron along a path, its flat side across up."""
    return sweep(name, path, [(-thick / 2, -width / 2), (thick / 2, -width / 2), (thick / 2, width / 2), (-thick / 2, width / 2)], mat, up=up, edge=edge)


def cask(add, name, x, z, r, tall, m, rng, wood=True):
    """A cask of staves with iron hoops, or a steel drum with its two swages, standing on the deck."""
    if wood:
        profile = [(0.18, 0.0), (0.18, r * 0.8), (0.0, r * 0.82), (0.0, r * 0.88), (tall * 0.25, r * 0.98), (tall * 0.5, r), (tall * 0.75, r * 0.98),
                   (tall, r * 0.88), (tall, r * 0.8),
                   (tall - 0.2, r * 0.8), (tall - 0.2, 0.0)]
        ob = revolve(name, (x, FLOOR, z), (0, 1, 0), profile, m["timber"], 14)
        vary(ob, rng, (0.7, 0.9))
        add(ob)
        for k, t in enumerate((0.07, 0.3, 0.7, 0.93)):
            y, wide = tall * t, 0.34
            at = r * (0.88 + 0.12 * (1 - abs(2 * t - 1) ** 2))
            add(revolve(f"{name}_hoop{k}", (x, FLOOR + y - wide / 2, z), (0, 1, 0), [(0, at - 0.05), (0, at + 0.07), (wide, at + 0.07), (wide, at - 0.05)],
                        m["iron"], 14, caps=False))
        return
    profile = [(0.0, 0.0), (0.0, r), (0.2, r + 0.07), (0.35, r)]
    for t in (0.36, 0.68):
        profile += [(tall * t - 0.2, r), (tall * t, r + 0.13), (tall * t + 0.2, r)]
    profile += [(tall - 0.3, r), (tall - 0.12, r + 0.07), (tall, r), (tall, r * 0.92), (tall - 0.15, r * 0.88), (tall - 0.15, 0.0)]
    add(revolve(name, (x, FLOOR, z), (0, 1, 0), profile, m["steel"], 16))
    add(cylinder(f"{name}_bung", (x + r * 0.45, FLOOR + tall - 0.05, z), 0.3, 0.3, m["iron"], axis="y", segments=8, bevel=0.03))


def sack(add, name, at, size, yaw, m, rng, mat="canvas"):
    """A stuffed sack lying at at (its underside's middle), size (long, wide, high), its neck tied off at one end; it sags on what it lies on."""
    long, wide, high = size
    rows = []
    # Along it: how wide and how high, and how deep its cloth lies in folds (at the mouth).
    for t, w, h, folds in ((0.0, 0.3, 0.3, 0), (0.03, 0.6, 0.6, 0), (0.1, 0.84, 0.84, 0), (0.25, 0.98, 0.97, 0), (0.5, 1.0, 1.0, 0), (0.74, 0.93, 0.94, 0),
                           (0.86, 0.62, 0.68, 0.03),
                           (0.92, 0.24, 0.3, 0.12), (0.95, 0.13, 0.18, 0.1), (0.99, 0.24, 0.27, 0.25), (1.03, 0.3, 0.33, 0.4), (1.0, 0.1, 0.12, 0)):
        row = []
        for k in range(14):
            a, fold = math.tau * k / 14, 1 - folds * (k % 2)
            x = math.copysign(abs(math.cos(a)) ** 0.8, math.cos(a)) * wide / 2 * w * fold
            y = high / 2 + math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)) * high / 2 * h * fold
            y = max(0.0, y + 0.1 * math.sin(3 * a + 5 * t) * (0.2 < t < 0.9))
            row.append((x, y, (t - 0.5) * long))
        rows.append(row)
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    ob = capped(name, [[(at[0] + x * c + z * s, at[1] + y, at[2] - x * s + z * c) for x, y, z in row] for row in rows], m[mat])
    vary(ob, rng, (0.75, 1.0))
    add(ob)
    z = 0.45 * long
    add(rope(m, f"{name}_tie", [(at[0] + math.cos(a) * 0.11 * wide * c + z * s, at[1] + high / 2 + math.sin(a) * 0.14 * high,
                                 at[2] - math.cos(a) * 0.11 * wide * s + z * c)
                                for a in (math.tau * k / 6 for k in range(7))], 0.12, 5, 0.1, 1))


# --- the bay's kits ---------------------------------------------------------------------------------------------------------------------------

def benches(m):
    """Two benches across the bay for four people: planks on pipe frames whose after legs go up as the back's posts, a rail between them wrapped
    in hide where backs lean, a hide over the planks at each place, the frames made fast to the bulwarks' rings."""
    rng, parts = random.Random(5), []
    add = parts.append
    for r, z0 in enumerate(ROWS):
        top = FLOOR + 4.3
        for k, (a, b) in enumerate(((-0.25, 1.95), (2.05, 4.3))):
            add(timber(f"seat{r}{k}", (-4.75, top - 0.42, z0 + a), (4.75, top, z0 + b), m["timber"], "x", 0.09, 0.03, (0.75, 1.0), rng))
        for s in (-1, 1):
            x = s * 4.3
            add(pipe(f"frame{r}{s}", [(x, FLOOR, z0 + 3.6), (x, top - 0.68, z0 + 3.6), (x, top - 0.68, z0 - 0.55), (x, FLOOR + 8.85, z0 - 1.05)], 0.28,
                     m["pipe"], bend=0.9, steps=3))
            add(pipe(f"frame_leg{r}{s}", [(x, FLOOR, z0 + 0.9), (x, top - 0.6, z0 + 0.9)], 0.26, m["pipe"]))
            for z in (z0 + 3.6, z0 + 0.9):
                add(cylinder(f"frame_foot{r}{s}{z}", (x, FLOOR + 0.08, z), 0.56, 0.34, m["iron"], axis="y", segments=10, bevel=0.04))
        add(pipe(f"frame_mid{r}", [(0, FLOOR, z0 + 2.3), (0, top - 0.3, z0 + 2.3)], 0.3, m["pipe"]))
        add(cylinder(f"frame_foot{r}", (0, FLOOR + 0.08, z0 + 2.3), 0.62, 0.34, m["iron"], axis="y", segments=10, bevel=0.04))
        for y, radius in ((8.6, 0.3), (7.35, 0.18)):
            z = z0 - 0.55 - 0.5 * (FLOOR + y - top + 0.68) / (8.85 - 4.3 + 0.68)
            add(pipe(f"rail{r}{y}", [(-4.3, FLOOR + y, z), (4.3, FLOOR + y, z)], radius, m["pipe"]))
            if radius < 0.3:
                continue
            for s in (-1, 1):
                add(pipe(f"rail_wrap{r}{s}", [(s * (BENCH_X - 1.35), FLOOR + y, z), (s * (BENCH_X + 0.95), FLOOR + y, z)], 0.42, m["hide"]))
                for d in (-1.3, 0.9):
                    add(loop(f"rail_tie{r}{s}{d}", (s * (BENCH_X + d), FLOOR + y, z), 0.44, 0.09, m["rope"], "x", 10, 4))
        for s in (-1, 1):       # a hide over the planks, hanging over the front one
            x, wide = s * BENCH_X + rng.uniform(-0.1, 0.1), 1.6
            rows = []
            for z, y in ((-0.35, 4.4), (0.5, 4.47), (1.9, 4.47), (3.4, 4.45), (4.3, 4.38), (4.58, 4.05), (4.62, 3.1)):
                rows.append([(x + wide * u * (1 + 0.04 * math.sin(3 * z + 2 * s)), FLOOR + y + (0.1 * math.sin(4 * u + s) - 0.12 if y < 3.5 else -0.03 * u * u),
                              z0 + z) for u in (-1, -0.6, 0, 0.6, 1)])
            add(grid(f"hide{r}{s}", rows, m["hide" if (r + (s > 0)) % 2 else "canvas"], 0.16, outward=(x, FLOOR, z0 + 1.5)))
    # Each frame made fast to the ring beside it.
    for z, ring in ((ROWS[0] + 3.6, RINGS[2]), (ROWS[1] + 0.9, RINGS[0]), (ROWS[1] + 3.6, RINGS[1])):
        for s in (-1, 1):
            y = FLOOR + 0.75
            add(loop(f"lash{z}{s}", (s * 4.3, y, z), 0.38, 0.11, m["rope"], "y", 10, 4))
            add(loop(f"lash_up{z}{s}", (s * 4.3, y + 0.21, z), 0.38, 0.11, m["rope"], "y", 10, 4))
            add(rope(m, f"lash_line{z}{s}", [(s * 4.6, y + 0.1, z), (s * (RAIL_X - 0.7), FLOOR + 0.3, ring)], 0.11, 4))
    return parts


def cargo(m):
    """A load lashed down from ring to ring: crates of several sizes, a trunk and a bale on them, casks and a drum aft, sacks and a long box ahead;
    low enough to be seen over from the wheel."""
    rng, parts = random.Random(9), []
    add = parts.append
    f = FLOOR - 0.05        # a little into the deck, off its nails' heads
    crate(add, "crate_big", (-4.5, f, 3.0), (0.1, f + 4.7, 8.8), m, rng, 3)
    crate(add, "crate_low", (0.9, f, 2.9), (4.5, f + 3.3, 7.2), m, rng, 2, "beam", turn=2.5)
    crate(add, "crate_long", (-4.4, f, 9.7), (-0.5, f + 2.2, 12.3), m, rng, 1, "beam", turn=-3)
    # An iron trunk on the big crate.
    x0, x1, y0, y1, z0, z1 = -3.9, -0.8, f + 4.7, f + 6.7, 4.4, 8.0
    trunk = [box("trunk", (x0, y0, z0), (x1, y1 - 0.75, z1), m["steel"], 0.12),
             box("trunk_lid", (x0 - 0.1, y1 - 0.8, z0 - 0.1), (x1 + 0.1, y1, z1 + 0.1), m["steel"], 0.22)]
    for z in (z0 + 0.7, z1 - 0.7):
        trunk.append(box(f"trunk_band{z}", (x0 - 0.16, y0, z - 0.2), (x1 + 0.16, y1 + 0.05, z + 0.2), m["rib"], 0.05))
    trunk.append(box("trunk_hasp", (x1 + 0.05, y1 - 1.25, 5.95), (x1 + 0.28, y1 - 0.5, 6.45), m["iron"], 0.04))
    for ob in trunk:
        add(turned(ob, ((x0 + x1) / 2, y0, (z0 + z1) / 2), (0, 1, 0), 5))
    # A bale in canvas on the low one.
    rows, (cx, cy, cz) = [], (2.75, f + 3.3, 5.0)
    for t, k in ((-1.0, 0.72), (-0.93, 0.92), (-0.5, 1.0), (0.0, 0.93), (0.5, 1.0), (0.93, 0.92), (1.0, 0.72)):
        rows.append([(cx + 1.7 * t, cy + 1.15 + 1.15 * k * math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a)),
                      cz + 1.65 * k * math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)))
                     for a in (math.tau * (i + 0.5) / 12 for i in range(12))])
    add(capped("bale", rows, m["canvas"]))
    for t in (-0.0, -0.93, 0.93):
        add(rope(m, f"bale_tie{t}", [(cx + 1.7 * t, cy + 1.15 + 1.2 * (0.93 if not t else 0.95) * math.copysign(abs(math.sin(a)) ** 0.55, math.sin(a)),
                                      cz + 1.7 * (0.93 if not t else 0.95) * math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)))
                                     for a in (math.tau * (i + 0.5) / 12 for i in range(13))], 0.11, 4, 0.1, 1))
    cask(add, "cask", -2.95, 0.55, 1.75, 4.5, m, rng)
    cask(add, "drum", 0.75, 0.35, 1.55, 4.1, m, rng, wood=False)
    cask(add, "keg", 3.65, 0.2, 1.15, 2.9, m, rng)
    sack(add, "sack0", (2.05, f, 9.6), (4.4, 2.1, 1.5), 8, m, rng)
    sack(add, "sack1", (3.75, f, 10.1), (4.2, 1.9, 1.35), -4, m, rng)
    sack(add, "sack2", (2.8, f + 1.25, 9.9), (3.9, 2.0, 1.3), 84, m, rng)
    # The lashings: each from ring to ring over what lies between.
    ry = f + 0.55
    left, right = RAIL_X - 0.72, -(RAIL_X - 0.72)
    a, b, c = RINGS
    lines = [
        [(right, ry, c), (-4.72, f + 4.85, 6.9), (-4.05, f + 6.88, 6.6), (-0.6, f + 6.88, 6.2), (0.25, f + 4.95, 6.0), (1.1, f + 5.72, 5.8),
         (2.75, f + 5.75, 5.5), (4.55, f + 5.6, 5.2), (left, ry, b)],
        [(right, ry, b), (-4.72, f + 4.85, 3.7), (0.25, f + 4.95, 4.0), (1.0, f + 5.72, 4.3), (4.55, f + 5.6, 4.6), (left, ry, c)],
        [(right, ry, c), (-4.62, f + 2.35, 10.9), (-0.35, f + 2.35, 11.2), (1.6, f + 2.62, 10.4), (3.9, f + 2.62, 9.8), (4.72, f + 1.0, 9.4), (left, ry, c)],
    ]
    for k, line in enumerate(lines):
        add(rope(m, f"lash{k}", line, 0.14, 5, 0.3, 1))
    # One round the casks, hauled tight and made fast aft.
    ring = [(-2.95, 0.55, 1.95), (0.75, 0.35, 1.8), (3.65, 0.2, 1.35)]
    band = [(ring[0][0] + ring[0][2] * math.cos(t), ring[0][1] + ring[0][2] * math.sin(t)) for t in (math.radians(d) for d in (95, 130, 165, 200, 235, 265))]
    band += [(ring[2][0] + ring[2][2] * math.cos(t), ring[2][1] + ring[2][2] * math.sin(t)) for t in (math.radians(d) for d in (-85, -50, -10, 30, 70))]
    band.append((0.75, 2.12))
    for k in range(2):
        add(rope(m, f"girth{k}", [(x, f + 2.0 + 0.26 * k, z) for x, z in band + band[:1]], 0.12, 4, 0.2, 1))
    add(rope(m, "girth_end", [(-4.6, f + 2.1, -0.4), (right, ry, a)], 0.12, 4))
    return parts


def turret(m):
    """The gun's place: a pulpit of boards on two baulks that run from the bay over the toe board and the forward timber out over the water, a pipe rail
    round its front; on the baulks an old gas bottle set on end as the pedestal, stayed aft, its gunner's seat on an arm ahead of it, a chest
    for the ammunition beside it."""
    rng, parts = random.Random(7), []
    add = parts.append
    gx, gy, gz = GUN
    low = FLOOR + 0.9
    front = gz + 9.0
    for s in (-1, 1):
        x = gx + s * 1.95
        add(timber(f"baulk{s}", (x - 0.5, FLOOR - 0.02, gz - 6.2), (x + 0.5, low, front - 0.2), m["beam"], "z", 0.12, 0.03, (0.85, 1.0), rng))
        # Packed up on the timber, strapped down before and behind it.
        add(box(f"baulk_pack{s}", (x - 0.62, BEAM_TOP - 0.02, BEAMS[0] - 0.8), (x + 0.62, FLOOR + 0.02, BEAMS[0] + 0.8), m["iron"], 0.04))
        for z in (gz - 5.8, gz + 2.35):
            add(strap(f"baulk_strap{s}{z}", [(x - 0.95, FLOOR + 0.06, z), (x - 0.56, FLOOR + 0.08, z), (x - 0.56, low + 0.06, z), (x + 0.56, low + 0.06, z),
                                             (x + 0.56, FLOOR + 0.08, z), (x + 0.95, FLOOR + 0.06, z)],
                      0.6, 0.12, m["iron"]))
    n = 6
    back = gz + 2.85
    for k in range(n):
        a, b = back + (front - back) * k / n, back + (front - back) * (k + 1) / n
        half = 3.55 + rng.uniform(-0.15, 0.12) - (0.5 if k == n - 1 else 0)
        add(timber(f"board{k}", (gx - half, low, a + 0.04), (gx + half, PULPIT + rng.uniform(-0.02, 0.03), b - 0.04), m["timber"], "x", 0.07, 0.03, (0.72, 1.0),
                   rng))
        add(bolts(f"board_nails{k}", [((gx + s * 1.95, PULPIT + 0.02, (a + b) / 2 + d), (0, 1, 0)) for s in (-1, 1) for d in (-0.25, 0.25)], m["iron"], 0.16,
                  0.06, sides=4))
    # The rail round the front, waist high to one who sits.
    y, side, zr = PULPIT + 4.7, 3.62, front + 0.45
    add(pipe("rail", [(gx - side, low, back + 0.7), (gx - side, y, back + 1.6), (gx - side + 0.5, y, zr), (gx + side - 0.5, y, zr), (gx + side, y, back + 1.6),
                      (gx + side, low, back + 0.7)],
             0.28, m["pipe"], bend=1.2, steps=3))
    add(pipe("rail_low", [(gx - side + 0.12, PULPIT + 2.4, back + 2.5), (gx - side + 0.55, PULPIT + 2.4, zr - 0.15),
                          (gx + side - 0.55, PULPIT + 2.4, zr - 0.15), (gx + side - 0.12, PULPIT + 2.4, back + 2.5)],
             0.18, m["pipe"], bend=1.0, sides=6, steps=2))
    for s in (-1, 1):
        add(pipe(f"rail_post{s}", [(gx + s * 2.5, low, front - 0.35), (gx + s * 2.75, y, zr)], 0.24, m["pipe"], sides=6))
        add(pipe(f"rail_side{s}", [(gx + s * 3.3, low, back + 2.5), (gx + s * side, y, back + 2.7)], 0.2, m["pipe"], sides=6))
    # The bottle, its foot plate, its two iron bands, the plate on its neck.
    add(box("bottle_foot", (gx - 2.7, low - 0.02, gz - 2.1), (gx + 2.7, low + 0.26, gz + 2.1), m["iron"], 0.07))
    add(bolts("bottle_foot_bolts", [((gx + sx * 1.95, low + 0.26, gz + sz * 1.75), (0, 1, 0)) for sx in (-1, 1) for sz in (-1, 1)], m["rib"], 0.3, 0.24))
    base = low + 0.24
    tall = gy - base
    add(revolve("bottle", (gx, base, gz), (0, 1, 0), [(0, 1.6), (0.25, 1.78), (3.9, 1.78), (4.5, 1.64), (5.0, 1.32), (5.45, 0.95), (5.9, 0.82),
                                                      (tall - 0.4, 0.8)], m["shield"], 18))
    for k, h in enumerate((0.35, 2.75)):
        add(revolve(f"bottle_band{k}", (gx, base + h, gz), (0, 1, 0), [(0, 1.74), (0, 1.94), (0.6, 1.94), (0.6, 1.74)], m["iron"], 18, caps=False))
    add(revolve("bottle_collar", (gx, base + tall - 1.75, gz), (0, 1, 0), [(0, 0.78), (0, 1.08), (0.7, 1.08), (0.7, 0.78)], m["iron"], 12, caps=False))
    add(revolve("bottle_head", (gx, gy - 0.45, gz), (0, 1, 0), [(0, 0.0), (0, 1.0), (0.12, 1.45), (0.45, 1.45), (0.45, 0.0)], m["iron"], 16))
    for s in (-1, 1):
        foot = (gx + s * 1.95, low, gz - 4.6)
        add(pipe(f"stay{s}", [(gx + s * 0.55, base + tall - 1.4, gz - 0.65), foot], 0.27, m["pipe"]))
        add(box(f"stay_foot{s}", (foot[0] - 0.42, low - 0.02, foot[2] - 0.7), (foot[0] + 0.42, low + 0.16, foot[2] + 0.5), m["iron"], 0.04))
    # The seat: a pressed pan under a hide on an arm from the bottle's band.
    y = base + 3.05
    add(strap("seat_arm", [(gx, y, gz + 1.8), (gx, y + 0.1, gz + 2.7), (gx, PULPIT + 4.6, gz + 3.1)], 1.0, 0.28, m["iron"], up=(1, 0, 0)))
    add(box("seat_arm_foot", (gx - 0.75, y - 0.4, gz + 1.7), (gx + 0.75, y + 0.45, gz + 2.02), m["iron"], 0.05))
    rows = []
    for z, wide, h in ((1.55, 0.95, 5.22), (1.95, 1.5, 4.98), (2.7, 1.85, 4.78), (3.5, 1.9, 4.72), (4.2, 1.7, 4.68), (4.6, 1.2, 4.55)):
        rows.append([(gx + wide * u, PULPIT + h + 0.16 * u * u, gz + z) for u in (-1, -0.6, 0, 0.6, 1)])
    add(grid("seat_hide", rows, m["hide"], 0.22, outward=(gx, PULPIT, gz + 3)))
    # The ammunition: a chest lashed to the bulwark's ring; the harpoons' line coiled on the other side.
    crate(add, "chest", (-4.6, FLOOR, RINGS[1] + 0.9), (-2.1, FLOOR + 2.2, RINGS[2] - 0.6), m, rng, 1, "beam", "rib")
    add(rope(m, "chest_lash", [(-RAIL_X + 0.72, FLOOR + 0.5, RINGS[1]), (-4.75, FLOOR + 2.32, 4.4), (-1.95, FLOOR + 2.32, 5.0), (-1.95, FLOOR + 0.3, 5.2)],
             0.13, 5, 0.3, 1))
    for k in range(3):
        add(loop(f"coil{k}", (3.98 + 0.05 * math.sin(2 * k), FLOOR + 0.2 + 0.32 * k, 5.4), 0.72 - 0.05 * k, 0.2, m["rope"], "y", 12))
    return parts


# --- the armour -------------------------------------------------------------------------------------------------------------------------------

def shell(m, name, place, us, vs, mat, outward, rim="rib", inside="core", thickness=0.3):
    """A plate cut from a tank or a hull: place(u, v) its outside; rust on its cut edges and its inside."""
    return lined(grid(name, [[tuple(place(u, v)) for u in us] for v in vs], m[mat], thickness, outward=outward), m[inside], m[rim])


def spread(a, b, n):
    return [a + (b - a) * k / n for k in range(n + 1)]


def hung(side, x, bulge, y0, y1, za, zb, tilt=0.0, corner=0.0):
    """The outside of a plate that hangs or stands along a side of the boat (-1 the right, 1 the left): x out from the middle, bowed by bulge halfway
    up like the tank it was cut from, from y0 to y1 and from za to zb (u -1..1), tilted by tilt degrees in its own plane, its corners cut."""
    yc, zc = (y0 + y1) / 2, (za + zb) / 2
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))

    def place(u, v, lift=0.0):
        t = 2 * v - 1
        y, z = (y1 - y0) / 2 * t, (zb - za) / 2 * u * (1 - corner * max(0.0, (abs(t) - 0.7) / 0.3) ** 2)
        return Vector((side * (x + bulge * (1 - t * t) + lift), yc + y * c + z * s, zc + z * c - y * s))
    return place


def ribbed(m, add, name, place, us, vs, side, at):
    """The rusty body's skin with what still holds it: ribs up it at each u of at and a stringer along it."""
    add(shell(m, name, place, us, vs, "rust", (0, place(0, 0.5).y, place(0, 0.5).z)))
    for u in at:
        add(strap(f"{name}_rib{u}", [tuple(place(u, v, 0.18)) for v in vs], 0.7, 0.4, m["rib"], up=(0, 0, 1)))
    add(strap(f"{name}_stringer", [tuple(place(u, 0.62, 0.12)) for u in us], 0.5, 0.3, m["rib"], up=(0, 1, 0)))


def tie(m, add, name, at, axis="z", r=0.5):
    """A few turns of rope round something thin."""
    for k in (-0.12, 0.12):
        p = Vector(at)
        p["xyz".index(axis)] += k
        add(loop(f"{name}{k}", tuple(p), r, 0.11, m["rope"], axis, 10, 4))


def scrap(m):
    """The first stage: what lay about, hung where it is wanted and with gaps all round: a grating before the mate, a piece of white tank on the
    helmsman's rail and one of the ribbed skin on the mate's, and three more propped on the bulwarks, none of them straight."""
    parts = []
    add = parts.append
    # The grating, tied to the mate's bar.
    x0, x1, y0, y1 = 0.35, 5.75, 5.1, 12.7

    def flat(x, y, out=0.0):
        return Vector((x + 0.05 * (y - 9), y - 0.05 * (x - 3), -4.42 - 0.103 * (y - FLOOR) + out))
    for k, (a, b) in enumerate((((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)))):
        add(strap(f"grate_edge{k}", [tuple(flat(*a)), tuple(flat(*b))], 0.45, 0.4, m["rib"], up=(0, 0.1, 1)))
    for k in range(1, 8):
        x = x0 + (x1 - x0) * k / 8
        add(strap(f"grate_bar{k}", [tuple(flat(x, y0)), tuple(flat(x, y1))], 0.38, 0.17, m["iron"], up=(0, 0.1, 1), edge=0))
    for y in (7.6, 10.2):
        add(strap(f"grate_cross{y}", [tuple(flat(x0, y, -0.16)), tuple(flat(x1, y, -0.16))], 0.2, 0.4, m["iron"], up=(0, 0.1, 1), edge=0))
    for x, y in ((0.95, 7.6), (5.3, 7.4), (1.0, 11.0), (5.3, 10.9)):
        tie(m, add, f"grate_tie{x}{y}", (x, y, -4.78 - 0.103 * (y - FLOOR)), "y", 0.52)
    # The helmsman's side: a piece of white tank, hung on the rail by two hooks riveted to its inside.
    p = hung(-1, 6.75, 0.55, 5.6, 12.7, -13.3, -8.2, -5, 0.12)
    add(shell(m, "helm", p, spread(-1, 1, 4), spread(0, 1, 6), "shield", (0, 9, -10.7)))
    add(strap("helm_hoop", [tuple(p(u, 0.33, 0.1)) for u in spread(-1.02, 1.02, 4)], 0.8, 0.24, m["iron"], up=(0, 1, 0)))
    for z, y in ((-12.2, 12.0), (-9.6, 10.8)):
        u, low, high = (z + 10.75) / 2.55, (y - 7.4) / 7.1, (y - 5.6) / 7.1
        add(strap(f"helm_hook{z}", [(-5.55, y - 0.6, z), (-5.52, y + 0.42, z), tuple(p(u, high + 0.06, -0.62)), tuple(p(u, high - 0.03, -0.4)),
                                    tuple(p(u, low, -0.4))], 0.6, 0.16, m["iron"], up=(0, 0, 1)))
        add(bolts(f"helm_rivets{z}", [(tuple(p(u, v, 0.0)), (-1, 0, 0)) for v in (low + 0.03, high - 0.08)], m["iron"], 0.24, 0.12, sides=6))
    # The mate's: a piece of the ribbed skin, lower, tied to the rail's foot.
    p = hung(1, 6.65, 0.4, 5.0, 10.6, -13.0, -8.3, 6, 0.0)
    ribbed(m, add, "mate", p, spread(-1, 1, 3), spread(0, 1, 4), 1, (-0.55, 0.62))
    tie(m, add, "mate_tie0", (6.3, 9.95, -8.55), "y", 0.62)
    add(strap("mate_hook", [(5.5, 11.2, -12.2), (5.55, 12.35, -12.2), (6.5, 12.35, -12.2), (6.98, 11.6, -12.2), (7.1, 9.6, -12.2)], 0.6, 0.16, m["iron"],
              up=(0, 0, 1)))
    # Along the bay, on flat irons bolted to the bulwarks.
    props = []
    p = hung(1, 6.95, 0.6, 4.9, 10.4, 3.4, 10.4, -4, 0.15)
    add(shell(m, "bay_left", p, spread(-1, 1, 5), spread(0, 1, 5), "band", (0, 7.5, 7)))
    add(strap("bay_left_hoop", [tuple(p(0.45, v, 0.1)) for v in spread(-0.02, 1.02, 5)], 0.8, 0.24, m["rib"], up=(0, 0, 1)))
    props += [(1, p, -0.6), (1, p, 0.75)]
    p = hung(-1, 6.55, 0.4, 5.0, 9.8, -3.3, 2.0, 5, 0.0)
    ribbed(m, add, "bay_right", p, spread(-1, 1, 4), spread(0, 1, 4), -1, (-0.72, -0.13, 0.45))
    props += [(-1, p, -0.38), (-1, p, 0.13)]
    p = hung(-1, 6.5, 0.45, 5.0, 8.9, 5.3, 10.9, -5, 0.2)
    add(shell(m, "bay_front", p, spread(-1, 1, 4), spread(0, 1, 4), "shield", (0, 7, 8)))
    props += [(-1, p, -0.55), (-1, p, 0.6)]
    for k, (s, p, u) in enumerate(props):
        braced(m, add, f"prop{k}", s, p, u, 0.55)
    return parts


def braced(m, add, name, s, place, u, v):
    """A flat iron from the bulwark's top out to the inside of a plate at (u, v), bolted at both ends; clear of the bulwark's own bolts."""
    q = place(u, v, -0.38)
    z = q.z
    add(strap(name, [(s * (RAIL_X - 0.35), RAIL_TOP + 0.08, z), (s * (RAIL_X + 0.42), RAIL_TOP + 0.08, z), (q.x, q.y - 0.7, z), (q.x, q.y + 0.75, z)], 0.62,
              0.15, m["iron"], up=(0, 0, 1)))
    add(bolts(f"{name}_bolts", [((s * RAIL_X, RAIL_TOP + 0.14, z), (0, 1, 0)), (tuple(place(u, v - 0.1, 0.0)), (s, 0, 0))], m["rib"], 0.26, 0.2))


# The plates' top round the crew, level with the windbreak's hoop and up to the shoulders; the bay's.
TUB_TOP, BAY_TOP = FLOOR + 10.1, FLOOR + 6.3


def plates(m):
    """The second stage: shells fitted edge to edge, their hoops in one line with the windbreak's: a second windbreak before the mate, a tall bowed plate
    down either side of the crew and one behind the rib, to the shoulders; and along both sides of the bay a wall of three plates with a rolled
    rim. It stays open above: nobody is shut in."""
    parts = []
    add = parts.append
    hoop = SHIELD_LOW + (SHIELD_TOP - SHIELD_LOW) * SHIELD_HOOP

    def rimmed(name, points, radius=0.25):
        add(pipe(name, points, radius, m["iron"], bend=0.3, sides=6, steps=1))
    # Before the mate, ahead of the bar.
    xc, half = 3.05, 2.8

    def mate(u, v, lift=0.0):
        wide = half * (1 - max(0.0, (v - 0.78) / 0.22) ** 2.5 * 0.24)
        return Vector((xc + u * wide, SHIELD_LOW + (SHIELD_TOP - SHIELD_LOW) * v, -4.3 - 0.4 * u * u - 0.9 * v + lift))
    us, vs = spread(-1, 1, 6), (0.0, 0.2, 0.4, 0.6, 0.78, 0.88, 0.95, 1.0)
    add(shell(m, "mate", mate, us, vs, "band", (xc, 9, -40)))
    rimmed("mate_rim", ([tuple(mate(-1, v, -0.13)) for v in vs] + [tuple(mate(u, 1, -0.13)) for u in us[1:-1]]
                        + [tuple(mate(1, v, -0.13)) for v in reversed(vs)]))
    add(strap("mate_hoop", [tuple(mate(u, SHIELD_HOOP, 0.12)) for u in spread(-1.02, 1.02, 6)], 0.9, 0.26, m["rib"], up=(0, 1, 0)))
    add(bolts("mate_bolts", [(tuple(mate(u, v, 0.26 if v == SHIELD_HOOP else 0.02)), (0, 0.1, 1)) for u in (-0.8, 0.8) for v in (0.07, SHIELD_HOOP, 0.8)],
              m["iron"], 0.27, 0.2))
    # A cover strip over the seam to the windbreak.
    add(strap("seam", [(0.32, y, -4.42 - 0.9 * (y - SHIELD_LOW) / (SHIELD_TOP - SHIELD_LOW)) for y in (SHIELD_LOW + 0.1, SHIELD_TOP - 2.2)], 0.9, 0.22,
              m["iron"], up=(1, 0, 0)))
    # The sides: bowed out in plan round the rails and the helmsman's elbows; from the front plate's corner, on the right from behind the lamp's mast.
    for s, za, mat, iron in ((1, -5.55, "band", "rib"), (-1, -7.6, "shield", "iron")):
        zb = -14.4

        def tub(u, v, lift=0.0, s=s, za=za):
            z = za + (zb - za) * u
            y0, y1 = FLOOR + 0.15, TUB_TOP - 1.4 * max(0.0, 1 - u / 0.35) ** 2
            t = (z + 10.2) / 4.6
            return Vector((s * (7.15 - 0.62 * t * t + lift), y0 + (y1 - y0) * v, z))
        us, vs = spread(0, 1, 7), spread(0, 1, 3)
        name = "side_left" if s > 0 else "side_right"
        add(shell(m, name, tub, us, vs, mat, (0, 9, -10.5)))
        ends = [-0.01, *vs[1:]]
        rimmed(f"{name}_rim", ([tuple(tub(0, v, -0.13)) for v in ends] + [tuple(tub(u, 1, -0.13)) for u in us[1:]]
                               + [tuple(tub(1, v, -0.13)) for v in reversed(ends[:-1])]))
        level = [(hoop - (FLOOR + 0.15)) / (tub(u, 1).y - (FLOOR + 0.15)) for u in us]
        add(strap(f"{name}_hoop", [tuple(tub(u, v, 0.12)) for u, v in zip(us, level)], 0.9, 0.26, m[iron], up=(0, 1, 0)))
        add(bolts(f"{name}_bolts", [(tuple(tub(u, v, 0.26)), (s, 0, 0)) for u, v in ((us[1], level[1]), (us[4], level[4]), (us[6], level[6]))],
                  m["rib" if iron == "iron" else "iron"], 0.27, 0.2))
        # Held to the deck's edge and to the rib.
        for z in (-9.2, -11.3):
            q = tub((z - za) / (zb - za), 0.1, -0.3)
            add(strap(f"{name}_foot{z}", [(s * 5.0, FLOOR + 0.1, q.z), (s * 5.95, FLOOR + 0.1, q.z), (q.x, FLOOR + 0.35, q.z), (q.x, FLOOR + 1.9, q.z)], 0.7,
                      0.16, m["iron"], up=(0, 0, 1)))
        for y in (hoop, TUB_TOP - 1.4):
            q = tub(0.93, (y - FLOOR - 0.15) / (TUB_TOP - FLOOR - 0.15), -0.3)
            add(strap(f"{name}_arm{y}", [(q.x, y, q.z + 0.75), (q.x, y, q.z), (s * (rib_half(y) + 0.45), y, back_plane(y) - 0.1)], 0.6, 0.16, m["iron"],
                      up=(0, 1, 0)))
    # Behind the rib, over the drum and between the stays.
    def rear(u, v, lift=0.0):
        y = FLOOR + 3.95 + 5.75 * v
        half = min(rib_half(y) - 0.1, 3.55 + 1.6 * (1 - max(0.0, (y - FLOOR - 7.0) / 1.4)) if y > FLOOR + 7.0 else 5.1)
        return Vector((max(3.55, half) * u, y, back_plane(y) - 1.0 - lift))
    us, vs = spread(-1, 1, 6), (0.0, 0.25, 0.5, 0.62, 0.75, 0.9, 1.0)
    add(shell(m, "rear", rear, us, vs, "rust", (0, 9, 0)))
    add(strap("rear_hoop", [tuple(rear(u, (hoop - FLOOR - 3.95) / 5.75, 0.12)) for u in spread(-1.0, 1.0, 6)], 0.9, 0.26, m["rib"], up=(0, 1, 0)))
    add(bolts("rear_bolts", [(tuple(rear(u, v, 0.28 if v < 0.2 else 0.02)), (0, 0, -1)) for u in (-0.9, 0.9) for v in ((hoop - FLOOR - 3.95) / 5.75, 0.48)],
              m["iron"], 0.27, 0.2))
    for s in (-1, 1):
        for y in (FLOOR + 4.7, FLOOR + 6.6):
            add(cylinder(f"rear_stud{s}{y}", (s * 4.85, y, back_plane(y) - 0.62), 0.24, 0.9, m["iron"], axis="z", segments=8, bevel=0))
    # The bay's walls, clear of the boat hook on its left bulwark.
    joints = (-3.2, 2.0, 7.2, 12.4)
    for s, mat, iron in ((1, "band", "rib"), (-1, "shield", "iron")):
        name = "wall_left" if s > 0 else "wall_right"
        y0, y1 = FLOOR + 0.35, BAY_TOP
        whole = hung(s, 6.9, 0.55, y0, y1, joints[0], joints[-1])
        vs = spread(0, 1, 5)
        for k, (za, zb) in enumerate(zip(joints, joints[1:])):
            p = hung(s, 6.9, 0.55, y0, y1, za + 0.05, zb - 0.05)
            add(shell(m, f"{name}{k}", p, spread(-1, 1, 2), vs, "rust" if (s, k) == (1, 2) else mat, (0, 7.5, (za + zb) / 2)))
        ends = [(2 * z - joints[0] - joints[-1]) / (joints[-1] - joints[0]) for z in (joints[0] + 0.35, joints[1], joints[2], joints[-1] - 0.35)]
        for k, u in enumerate(ends):
            add(strap(f"{name}_hoop{k}", [tuple(whole(u, v, 0.12)) for v in spread(0, 1, 5)], 0.85, 0.26, m[iron], up=(0, 0, 1)))
        for k, z in enumerate((-0.6, 4.8, 9.7)):
            braced(m, add, f"{name}_brace{k}", s, whole, (2 * z - joints[0] - joints[-1]) / (joints[-1] - joints[0]), 0.45)
        rimmed(f"{name}_rim", [tuple(whole(u, 1, -0.13)) for u in (-1, 1)], 0.28)
        add(bolts(f"{name}_bolts", [(tuple(whole(u, v, 0.26)), (s, 0, 0)) for u in ends for v in (0.15, 0.85)], m["rib" if iron == "iron" else "iron"], 0.25,
                  0.18))
    return parts


# What build_doc.py exports, by the end of its mesh's name.
FITS = {"seats": benches, "cargo": cargo, "turret": turret, "armour_scrap": scrap, "armour_plates": plates}
