"""The Geep's front: the bonnet, a lid bent from one plate on two strap hinges with louvres in its sides; on it, folded down, the windscreen's frame; the face,
four square bars on edge let into a heavy frame before the radiator, a deep lamp either side; the two fenders on their irons; the bumper, a channel beam with
the tow rope wound round it.
"""
import math

from common import formkit as fk
from kits.yardkit import cham
from vehicles.geep.form import COWL_Z, LAMP, NOSE_Z, RAIL_X, out, span

# The bolts through either fender into its struts, and those of the lid's patch.
BOLTS_X, BOLTS_Z = (4.72, 7.0), (6.5, 9.1)
PATCH_BOLTS = ((-3.5, 6.85), (-1.95, 6.7), (-2.0, 8.0), (-3.5, 7.9))


def bonnet(y, m):
    """The lid: one plate folded down at both sides, louvres let into the folds, a strap hinge either side of the middle on the bar behind it, a hasp over a
    staple at either side before; a plate riveted over the place where it once burnt through."""
    green, iron, steel, dark = m["bonnet"], m["iron"], m["steel"], m["dark"]
    zs = (NOSE_Z + 0.08, 8.85, 7.75, 6.65, 5.6, COWL_Z + 0.16)
    shape = ((4.45, 2.68), (4.38, 3.2), (4.3, 3.78), (3.0, 3.87), (1.5, 3.91))
    line = [(-x, h) for x, h in shape] + [(0.0, 3.92)] + [(x, h) for x, h in shape[::-1]]
    jolt = lambda x, z: 0.05 * math.sin(1.7 * x + 0.9 * z) * math.cos(0.8 * x - 1.3 * z) - 0.16 * max(0.0, 1 - math.hypot(x - 2.3, z - 8.2) / 1.7) ** 2
    lid = fk.grid("bonnet", [[(x, h + (jolt(x, z) if abs(x) < 4 else 0.0), z) for x, h in line] for z in zs], green, 0.27, outward=(0, 0, 7))
    z0, z1, h0, h1 = 5.25, 8.75, 2.96, 3.5
    fk.cut(lid, *(fk.prism(f"louvre_cut{s}", (s * 4.4, (h0 + h1) / 2, (z0 + z1) / 2), (1, 0, 0), cham(-(z1 - z0) / 2, -(h1 - h0) / 2, (z1 - z0) / 2, (h1 - h0) / 2,
           0.08), 0.6, green) for s in (-1, 1)))
    y.rub(lid, 0.11, edge=steel, shift=(0.35, 0.58))
    for s in (-1, 1):
        y.block(f"louvre_pit{s}", (min(s * 3.9, s * 4.0), h0 - 0.1, z0 - 0.1), (max(s * 3.9, s * 4.0), h1 + 0.1, z1 + 0.1), m["pit"], 0)
        for i in range(6):
            z = z0 + 0.36 + (z1 - z0 - 0.62) * i / 5
            y.beam(f"louvre{s}{i}", [(s * 4.34, h0 - 0.05, z), (s * 4.28, h1 + 0.05, z)], (0.08, 0.52), iron, 0, up=(s * 0.62, 0, -0.78), shade=(0.9, 1.0))
        y.wall(f"hasp{s}", out(s), s * 4.47, cham(9.1, 2.34, 9.58, 3.3, 0.12), 0.13, iron, 0.04)
        y.bolts(f"hasp_bolts{s}", [(s * 4.6, 3.05, 9.34)], (s, 0, 0), steel, 0.13, 0.1)
        x0, x1 = span(s, 4.05, 4.82)
        y.block(f"staple{s}", (x0, 2.42, 9.26), (x1, 2.62, 9.42), dark, 0.04)
        y.pipe(f"peg{s}", [(s * 4.7, 2.33, 9.34), (s * 4.7, 2.88, 9.34)], 0.08, steel, sides=5)
        y.wall(f"strap_hinge{s}", "+y", 3.9, cham(s * 2.55 - 0.32, COWL_Z + 0.12, s * 2.55 + 0.32, 6.3, (0, 0, 0.24, 0.24)), 0.16, iron, 0.05)
        y.turned(f"hinge_knuckle{s}", (s * 2.55 - 0.5, 3.86, COWL_Z + 0.03), (1, 0, 0), [(0, 0.12), (0.02, 0.22), (0.98, 0.22), (1.0, 0.12)], steel, 8)
        y.bolts(f"hinge_bolts{s}", [(s * 2.55, 4.05, z) for z in (5.1, 5.95)], (0, 1, 0), steel, 0.15, 0.09)
    y.wall("bonnet_patch", "+y", 3.88, cham(-3.8, 6.42, -1.68, 8.32, (0.3, 0.1, 0.35, 0.1)), 0.14, m["plate"], 0.05, warp=0.02, cuts=0.7)
    y.bolts("patch_bolts", [(x, 4.01, z) for x, z in PATCH_BOLTS], (0, 1, 0), dark, 0.12, 0.08)


# The windscreen's frame: its pins' middle (y, z); how far from them its sill and its head are; half its width; how far over it its irons' corners lie.
PINS, SILL, HEAD, SCREEN_X, CORNER = (4.33, COWL_Z - 0.07), 0.39, 4.72, 4.08, 0.13


def ears(y, m):
    """What the windscreen turns on, folded or stood up: either side a pin through two ears on the cowl, a ring to draw it by."""
    for s in (-1, 1):
        for d in (3.5, 4.1):
            y.wall(f"screen_ear{s}{d}", "+x", s * d if s > 0 else s * d - 0.15, [(COWL_Z - 0.45, 3.45), (COWL_Z + 0.12, 3.45), (COWL_Z + 0.12, 3.9),
                   (COWL_Z + 0.3, 4.1), (COWL_Z + 0.3, 4.3), (COWL_Z + 0.12, 4.58), (COWL_Z - 0.25, 4.58), (COWL_Z - 0.45, 4.3)], 0.15, m["dark"], 0.04)
        y.pipe(f"screen_pin{s}", [(s * 3.38, *PINS), (s * 4.42, *PINS)], 0.12, m["steel"], sides=6)
        y.ring(f"screen_pin_ring{s}", (s * 4.38, PINS[0] - 0.19, PINS[1]), (1, 0, 0), 0.19, 0.045, m["steel"], points=5)


def frame(y, m, turn):
    """The windscreen's frame, turned up from the bonnet on its pins by so many degrees: angle iron with two bars before the driver's face instead of glass.
    Gives where a point of it is: x, how far from the pins, how high over their plane."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    along, over = (0, n, c), (0, c, -n)
    at = lambda x, a, o: (x, PINS[0] + a * n + o * c, PINS[1] + a * c - o * n)
    x, w, low = SCREEN_X, 0.36, -CORNER
    for s in (-1, 1):
        y.iron(f"screen_side{s}", [at(s * x, SILL, low), at(s * x, HEAD, low)], (-s, 0, 0), over, iron, w=w, t=0.15)
        y.flat(f"screen_bar{s}", [at(s * 1.35, SILL + 0.1, low + 0.24), at(s * 1.35, HEAD - 0.1, low + 0.24)], (1, 0, 0), steel, w=0.3, t=0.15)
        y.bolts(f"screen_bolts{s}", [at(s * 1.35, a, low + 0.31) for a in (SILL + 0.22, HEAD - 0.22)], over, dark, 0.11, 0.08)
        y.wedge(f"screen_foot{s}", [at(s * b, a, o) for b in (3.76, 4.0) for a in (-0.21, SILL + 0.5) for o in (low - 0.05, low + 0.3)], iron, 0.06)
    for name, a, way in (("head", HEAD, -1), ("sill", SILL, 1)):
        y.iron(f"screen_{name}", [at(0.1 - x, a, low + 0.04), at(x - 0.1, a, low + 0.04)], tuple(way * k for k in along), over, iron, w=w, t=0.15)
    return at


def screen(y, m):
    """The windscreen folded down on the bonnet: its frame's head on two blocks of wood, a strap over it."""
    frame(y, m, 0)
    dark, z1 = m["dark"], PINS[1] + HEAD
    for s in (-1, 1):
        y.plank(f"screen_block{s}", (s * 3.05, 4.04, z1 - 0.3), (s * 3.95, 4.04, z1 - 0.3), (0, 0, 1), 0.7, 0.32, m["timber"], 0.05)
    y.beam("screen_strap", [(0.0, h, z) for h, z in ((3.95, NOSE_Z - 0.1), (4.28, z1 + 0.25), (4.62, z1 + 0.06), (4.62, z1 - 0.1), (4.3, z1 - 0.45), (3.98, 7.9))],
           (0.07, 0.46), m["strap"], 0, up=(1, 0, 0))
    for z in (NOSE_Z - 0.1, 7.9):
        y.flat(f"strap_staple{z}", [(-0.36, 3.86, z), (-0.36, 4.02, z), (0.36, 4.02, z), (0.36, 3.86, z)], (0, 0, 1), dark, w=0.2, t=0.07, bevel=0)


def face(y, m):
    """The face: before the radiator four heavy square bars set on edge, let into the frame above and below and through its top, one flat iron bent over them
    from side to side; each lamp deep in a collar behind three thin bars; the radiator's cap on top."""
    z, iron, steel, dark = NOSE_Z, m["iron"], m["steel"], m["dark"]
    lx, ly, lz = LAMP
    round_ = [(0.8 * math.cos(math.tau * (i + 0.5) / 12), 0.8 * math.sin(math.tau * (i + 0.5) / 12)) for i in range(12)]
    low, high, half = -1.1, 3.3, 2.5
    plate = y.wall("face", "+z", z - 0.12, cham(-4.5, -1.68, 4.5, 3.82, (0.5, 0.5, 0.75, 0.75)), 0.58, iron, 0.13,
                   holes=[cham(-half, low, half, high, (0.1, 0.1, 0.4, 0.4))])
    fk.cut(plate, *(fk.prism(f"lamp_cut{s}", (s * lx, ly, z), (0, 0, 1), round_, 2, iron) for s in (-1, 1)))
    y.block("radiator", (-2.75, -1.3, z - 0.35), (2.75, 3.45, z - 0.1), m["works"], 0)
    r = 0.3
    for i in range(4):
        x = -1.5 + i
        y.beam(f"bar{i}", [(x, low - 0.42, z + 0.34), (x, 4.0 - 0.03 * (i % 3), z + 0.34)], [(r, 0), (0, r), (-r, 0), (0, -r)], steel, 0, up=(0, 0, 1),
               shade=(0.8, 1.0))
    belt = [(-4.25, 0.56), (-2.5, 0.56), (-2.1, 0.74), (2.1, 0.74), (2.5, 0.56), (4.25, 0.56)]
    y.flat("belt", [(x, 0.55, z + d) for x, d in belt], (0, 1, 0), iron, w=0.56, t=0.2, bevel=0.06)
    y.bolts("belt_bolts", [(s * x, 0.55, z + 0.65) for s in (-1, 1) for x in (3.95, 2.95)], (0, 0, 1), steel, 0.19, 0.13)
    y.bolts("face_bolts", [(s * 3.5, -1.2, z + 0.46) for s in (-1, 1)], (0, 0, 1), dark, 0.22, 0.15)
    for s in (-1, 1):
        x = s * lx
        y.turned(f"collar{s}", (x, ly, z + 0.1), (0, 0, 1), [(0, 0.5), (0, 0.9), (0.84, 0.92), (0.9, 0.86), (0.9, 0.76), (0.3, 0.72)], dark, 14)
        y.turned(f"lamp{s}", (x, ly, lz - 0.2), (0, 0, 1), [(0, 0.73), (0.1, 0.68), (0.2, 0.36)], m["glass"], 12)
        for dx in (-0.4, 0.0, 0.4):
            h = math.sqrt(0.86 ** 2 - dx ** 2)
            y.pipe(f"lamp_bar{s}{dx}", [(x + dx, ly - h, z + 0.9), (x + dx, ly - h * 0.8, z + 1.1), (x + dx, ly + h * 0.8, z + 1.1), (x + dx, ly + h, z + 0.9)],
                   0.07, steel, sides=4, steps=1, bend=0.1)
    y.turned("radiator_cap", (-2.3, 3.78, z + 0.36), (0, 1, 0), [(0, 0.24), (0.14, 0.24), (0.15, 0.35), (0.38, 0.35), (0.44, 0.24)], steel, 8)


def fenders(y, m):
    """The fenders, standing free: each one plate bent down before and behind the wheel, its outer edge turned down, cut out round the tub's corner; it lies on
    an angle iron along the engine's house and on two struts from there. The left is ochre, the right bleached."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    # The way over the wheel: z, height, where the plate begins across.
    way = ((11.2, -0.38, 4.42), (10.62, 1.55, 4.42), (10.1, 1.98, 4.42), (9.65, 2.2, 4.36), (9.1, 2.36, 4.3), (8.5, 2.41, 4.3), (7.4, 2.42, 4.3), (6.95, 2.41, 4.3),
        (6.5, 2.39, 4.3), (5.85, 2.33, 4.3), (5.05, 1.42, 4.3), (4.56, 0.3, 4.3), (4.5, 0.16, 6.34), (3.98, -1.05, 6.34))
    dent = lambda s, x, z: -0.14 * max(0.0, 1 - math.hypot(x - (6.6 if s > 0 else 5.6), (z - (9.4 if s > 0 else 8.2)) * 0.8) / 1.9)

    def top(s, x, z):
        """The plate's height over its flat part."""
        for (za, ha, _), (zb, hb, _) in zip(way, way[1:]):
            if zb <= z <= za:
                return ha + (hb - ha) * (za - z) / (za - zb) + dent(s, x, z)

    for s in (-1, 1):
        mat = m["left"] if s > 0 else m["right"]
        rows = []
        for j, (z, h, x0) in enumerate(way):
            a, b = way[max(j - 1, 0)], way[min(j + 1, len(way) - 1)]
            dz, dh = b[0] - a[0], b[1] - a[1]
            k = math.hypot(dz, dh)
            nz, nh = dh / k, -dz / k        # out of the plate, away from the wheel
            xs = [x0 + (7.55 - x0) * t for t in (0.0, 0.13, 0.33, 0.66, 0.83, 1.0)]
            row = [(s * x, h + nh * dent(s, x, z), z + nz * dent(s, x, z)) for x in xs]
            row.append((s * 7.68, h - nh * 0.42, z - nz * 0.42))
            rows.append(row)
        # Scraped at its front, where the stones hit it; whole on top.
        y.rub(fk.grid(f"fender{s}", rows, mat, 0.28, outward=(s * 5.6, -3, 7.6)), 0.09, edge=steel, angle=50, shift=(0.67, 0.68) if s > 0 else (0.5, 0.72))
        y.iron(f"fender_iron{s}", [(s * 4.11, 1.98, 5.95), (s * 4.11, 1.98, 9.75)], (s, 0, 0), (0, 1, 0), iron, w=0.6, t=0.13)
        for z in BOLTS_Z:
            y.flat(f"fender_strut{s}{z}", [(s * 4.2, 0.35, z), (s * 4.2, 0.85, z), (s * 7.05, 1.92, z), (s * 7.3, 2.06, z)], (0, 0, 1), iron, w=0.55, t=0.17)
            y.bolts(f"strut_bolts{s}{z}", [(s * x, top(s, x, z) - 0.03, z) for x in BOLTS_X], (0, 1, 0), dark, 0.19, 0.16)


def bumper(y, m):
    """The bumper: a channel beam with its open side ahead, closed at its ends, on two irons on the rails' ends, two bolts through it into each; the tow rope
    wound round its middle, a hook at one end for it and a shackle at the other. It stands far enough ahead for the widest tyre at full lock."""
    z, h, iron, steel, dark = NOSE_Z + 1.65, -2.0, m["iron"], m["steel"], m["dark"]
    channel = [(-0.14, -0.6), (0.36, -0.6), (0.36, -0.38), (0.06, -0.38), (0.06, 0.38), (0.36, 0.38), (0.36, 0.6), (-0.14, 0.6)]
    y.beam("bumper", [(-7.78, h, z), (7.78, h, z)], channel, iron, 0.08, worn=0.6)
    for s in (-1, 1):
        x = s * RAIL_X
        y.wedge(f"horn{s}", [(x + d, v, w) for d in (-0.47, 0.47) for v, w in ((-3.5, NOSE_Z - 0.3), (-2.62, NOSE_Z - 0.3), (-3.1, z - 0.1), (-1.5, z - 0.1),
                (-1.5, z - 0.5))], dark, 0.07)
        y.bolts(f"bumper_bolts{s}", [(x + d, h, z + 0.06) for d in (-0.24, 0.24)], (0, 0, 1), steel, 0.19, 0.16)
        y.wall(f"bumper_eye_plate{s}", "+z", z + 0.05, cham(s * 5.6 - 0.5, h - 0.36, s * 5.6 + 0.5, h + 0.36, 0.1), 0.14, dark, 0.04)
        y.wall(f"bumper_end{s}", out(s), s * 7.58, cham(z, h - 0.42, z + 0.42, h + 0.42, (0, 0.12, 0.12, 0)), 0.14, dark, 0.04)
    y.pipe("hook", [(5.6, h + 0.12, z), (5.6, h + 0.14, z + 0.5), (5.6, h - 0.16, z + 0.78), (5.6, h - 0.5, z + 0.62), (5.6, h - 0.52, z + 0.38)], 0.13, steel,
           bend=0.25, sides=6, steps=2)
    y.pipe("shackle", [(-5.86, h + 0.1, z), (-5.86, h + 0.05, z + 0.5), (-5.86, h - 0.55, z + 0.72), (-5.34, h - 0.55, z + 0.72), (-5.34, h + 0.05, z + 0.5),
           (-5.34, h + 0.1, z)], 0.12, steel, bend=0.25, sides=6, steps=2)
    y.pipe("shackle_pin", [(-6.05, h + 0.06, z + 0.3), (-5.15, h + 0.06, z + 0.3)], 0.1, dark, sides=5)
    # Seven turns, both ends drawn through the hollow of the beam under them.
    r, turns, pitch = 0.2, 7, 0.46
    way = []
    for i in range(4 * turns):
        side, deep = ((1, -1), (-1, -1), (-1, 1), (1, 1))[i % 4]
        way.append((-0.1 + (i / 4 - turns / 2) * pitch + 0.05 * math.sin(2.3 * i), h + deep * (0.6 + r), z + 0.11 + side * (0.25 + r)))
    head, tail = ((-0.8, h, z + 0.2), (-1.62, h, z + 0.24), (-1.76, h - 0.25, z + 0.57)), ((1.52, h + 0.25, z + 0.57), (1.4, h, z + 0.24), (0.6, h, z + 0.2))
    y.rope("tow_rope", [*head, *way, *tail], r, m["cord"], bend=0.3, sides=6, steps=1)
