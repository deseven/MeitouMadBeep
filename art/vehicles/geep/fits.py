"""What the Geep wears over its stock fit: what shows of its two flat engines, pipes out of the bonnet's sides and an air inlet on the lid; and its scrap
armour, what its owner bolted on after the first raid: odd plates, iron and bleached, over the radiator, in the lower half of each entry and behind the seat.
"""
from kits.yardkit import cham
from vehicles.geep.form import NOSE_Z, span
from vehicles.geep.gear import HOOP_X, HOOP_Y, HOOP_Z

# The flat engines' pipes, out of the bonnet's sides over the fenders at these z, each engine's three or two a side: the code's exhausts are at their mouths (x, y).
PIPES = {"six": (5.7, 7.0, 8.3), "flat4": (6.35, 7.65)}
MOUTH_X, MOUTH_Y = 6.5, 3.25
# The bolts through the bleached plates of the scrap, where rust runs from.
RUSTY = [(s * 1.75, h, NOSE_Z + 1.6) for s in (-1, 1) for h in (1.75, 2.45)] + [(-7.3, 1.6, -3.45), (-7.3, 1.6, -1.4)]
RUSTY += [(x, h, HOOP_Z) for x in (-3.7, 3.6) for h in (5.6, 6.85)]
# The lid's top, where nothing of the folded windscreen lies over it: between its bar and its side, behind its head.
LID_Y, BAY_X = 3.88, 2.6


# --- the engines ----------------------------------------------------------------------------------------------------------------------------

def six(y, m):
    """The flat six's (and the six's it shares them with): three pipes a side, a box of sheet over the hole in the lid, open ahead behind three bars."""
    pipes(y, m, PIPES["six"])
    iron, steel, dark, sheet, x0, x1 = m["iron"], m["steel"], m["dark"], m["right"], BAY_X - 0.74, BAY_X + 0.74
    y.block("inlet_foot", (BAY_X - 1.1, LID_Y - 0.16, 6.35), (BAY_X + 1.1, LID_Y + 0.11, 8.36), iron, 0.05)
    for x in (x0, x1):
        y.wall(f"inlet_side{x}", "+x", x - 0.06, [(8.2, LID_Y), (8.3, LID_Y + 1.1), (7.55, LID_Y + 1.14), (6.5, LID_Y + 0.5), (6.5, LID_Y)], 0.12, sheet, 0.03)
    y.flat("inlet_top", [(BAY_X, h, z) for h, z in ((LID_Y + 1.14, 8.42), (LID_Y + 1.2, 7.55), (LID_Y + 0.52, 6.44), (LID_Y + 0.05, 6.44))], (1, 0, 0), sheet,
           w=x1 - x0 + 0.3, t=0.12, bevel=0.04)
    y.wedge("inlet_throat", [(x, h, z) for x in (x0 + 0.03, x1 - 0.03) for h, z in ((LID_Y, 6.6), (LID_Y, 7.8), (LID_Y + 1.12, 7.6), (LID_Y + 1.12, 7.8),
            (LID_Y + 0.5, 6.6))], m["pit"], 0)
    for d in (-0.37, 0.0, 0.37):
        y.pipe(f"inlet_bar{d}", [(BAY_X + d, LID_Y, 8.12), (BAY_X + d, LID_Y + 1.12, 8.2)], 0.08, steel, sides=5)
    y.bolts("inlet_bolts", [(x, LID_Y + 0.11, z) for x in (x0 - 0.2, x1 + 0.2) for z in (6.6, 8.1)], (0, 1, 0), dark, 0.11, 0.08)


def flat4(y, m):
    """The flat-four's: two pipes a side, on the lid a pot with a cap, under whose rim it draws its air."""
    pipes(y, m, PIPES["flat4"])
    at = (BAY_X, LID_Y, 7.5)
    y.turned("pot_foot", at, (0, 1, 0), [(-0.1, 0.82), (0.08, 0.82), (0.12, 0.76), (0.12, 0.5)], m["iron"], 14)
    y.turned("pot", at, (0, 1, 0), [(0.05, 0.6), (0.72, 0.6), (0.78, 0.5), (1.0, 0.5)], m["right"], 14)
    y.turned("pot_band", at, (0, 1, 0), [(0.3, 0.6), (0.3, 0.65), (0.5, 0.65), (0.5, 0.6)], m["dark"], 14)
    y.turned("pot_cap", at, (0, 1, 0), [(0.94, 0.45), (0.84, 0.86), (0.9, 0.93), (1.02, 0.93), (1.18, 0.66), (1.24, 0.2), (1.24, 0.0)], m["steel"], 14)
    y.turned("pot_nut", (at[0], LID_Y + 1.22, at[2]), (0, 1, 0), [(0, 0.16), (0.14, 0.16), (0.16, 0.07), (0.3, 0.07), (0.3, 0.0)], m["dark"], 6)


def pipes(y, m, zs):
    """The stubs: out of a plate bolted over the louvres, each in a flange, with a collar round its burnt mouth; over them, on two arms, a flat iron that keeps
    sleeves off."""
    iron, steel, dark, burnt, h = m["iron"], m["steel"], m["dark"], m["burnt"], 3.06
    for s in (-1, 1):
        a, b = span(-s, 4.95, 9.02)
        y.slab(f"pipe_plate{s}", (s * 4.485, 2.58, 0), (0, 0, -s), (-s * 0.136, 1, 0), cham(a, 0, b, 1.12, 0.14), 0.16, m["slab"], 0.05, warp=0.02)
        y.bolts(f"pipe_plate_bolts{s}", [(s * (4.64 - 0.136 * d), 2.58 + d, z) for z, d in ((5.15, 0.9), (8.82, 0.9))], (s, 0.136, 0), dark, 0.13, 0.1)
        for i, z in enumerate(zs):
            y.turned(f"flange{s}{i}", (s * 4.54, h, z + 0.11), (s, 0.136, 0), [(0, 0.44), (0.16, 0.44), (0.18, 0.4), (0.18, 0.3)], steel, 10)
            way = (s * 1.6, 0.5, -0.3)
            back = lambda k: tuple(c - k * d for c, d in zip((s * MOUTH_X, MOUTH_Y, z), way))
            y.pipe(f"stub{s}{i}", [(s * 4.5, h, z + 0.11), (s * 5.8, h, z + 0.11), back(0.2)], 0.3, burnt, bend=0.3, sides=9, steps=2, shade=(1.7, 1.8))
            y.turned(f"stub_collar{s}{i}", back(0.27), way, [(0, 0.28), (0, 0.38), (0.46, 0.41), (0.46, 0.32), (0.1, 0.3)], burnt, 10, shade=(1.0, 1.1))
            y.turned(f"stub_mouth{s}{i}", back(0.21), way, [(0, 0.31), (0.05, 0.31)], m["pit"], 9)
        z0, z1 = zs[0] - 0.48, zs[-1] + 0.62
        y.flat(f"pipe_guard{s}", [(s * 4.42, 3.51, z1), (s * 5.3, 3.51, z1), (s * 5.3, 3.51, z0), (s * 4.42, 3.51, z0)], (0, 1, 0), iron, w=0.28, t=0.12)


# --- the scrap ------------------------------------------------------------------------------------------------------------------------------

def before_radiator(y, m):
    """Two plates standing off from the radiator's bars, so that it still gets its air between them: an iron one on two feet on the bumper, a bleached one
    before it, hooked over the iron across the face."""
    iron, steel, dark, z = m["iron"], m["steel"], m["dark"], NOSE_Z + 0.98
    y.wall("nose_low", "+z", z, [(-3.25, -0.5), (-2.8, -0.93), (2.9, -0.85), (3.35, -0.4), (3.3, 1.1), (2.9, 1.42), (-2.95, 1.5), (-3.3, 1.15)], 0.26, m["slab"],
           0.08, warp=0.04, cuts=1.4, dents=[(0.9, 0.2, 1.3, -0.14)], edge=steel, shade=(0.62, 0.66))
    y.wall("nose_high", "+z", z + 0.42, [(-2.45, 1.15), (2.0, 0.95), (2.45, 1.35), (2.5, 2.95), (2.1, 3.35), (-2.15, 3.2), (-2.5, 2.85)], 0.24, m["right"], 0.08,
           warp=0.04, cuts=0.6, edge=steel, shade=(0.95, 1.0))
    for s in (-1, 1):
        x = s * 1.0
        # The hook: over the face's iron between two bars, down behind the plate.
        y.flat(f"nose_hook{s}", [(x, 0.2, z - 0.42), (x, 1.06, z - 0.42), (x, 1.06, z - 0.08), (x, 0.3, z - 0.08)], (1, 0, 0), dark, w=0.4, t=0.12, bevel=0)
        y.bolts(f"nose_bolts{s}", [(x, 0.5, z + 0.26)], (0, 0, 1), dark, 0.18, 0.13)
        y.flat(f"nose_arm{s}", [(s * 1.75, 0.3, z + 0.34), (s * 1.75, 2.6, z + 0.34)], (1, 0, 0), iron, w=0.5, t=0.14)
        y.bolts(f"nose_arm_bolts{s}", [(s * 1.75, 0.7, z + 0.41), (s * 1.75, 1.75, z + 0.66), (s * 1.75, 2.45, z + 0.66)], (0, 0, 1), dark, 0.17, 0.12)
        y.flat(f"nose_foot{s}", [(s * 2.05, 0.05, z + 0.33), (s * 2.05, -1.33, z + 0.33), (s * 2.05, -1.33, z + 0.95)], (1, 0, 0), iron, w=0.5, t=0.14)
        y.bolts(f"nose_foot_bolts{s}", [(s * 2.05, -0.3, z + 0.4)], (0, 0, 1), steel, 0.16, 0.12)
        y.bolts(f"nose_bumper_bolts{s}", [(s * 2.05, -1.26, z + 0.72)], (0, 1, 0), steel, 0.14, 0.1)


def at_entries(y, m):
    """A plate standing in the lower half of each entry, over the tools and low enough to step across: on the left one of iron, cut slanting; on the right a
    long iron one and a bleached one lapped over it. Each on two flat irons bolted to the tub under the rim and bent out round the iron on it."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    for s, z, top in ((1, -3.05, 2.35), (1, -0.55, 1.8), (-1, -3.45, 1.55), (-1, -0.3, 1.4)):
        y.flat(f"entry_arm{s}{z}", [(s * 6.58, -0.3, z), (s * 6.58, 0.16, z), (s * 6.81, 0.42, z), (s * 6.81, top, z)], (0, 0, 1), iron, w=0.5, t=0.13)
        y.bolts(f"entry_arm_bolts{s}{z}", [(s * 6.64, -0.08, z)], (s, 0, 0), steel, 0.15, 0.11)
    y.wall("entry_left", "+x", 6.875, [(-4.75, 0.5), (-4.5, 0.25), (0.45, 0.3), (0.62, 0.6), (0.5, 1.6), (0.1, 2.0), (-3.9, 3.15), (-4.65, 2.95)], 0.26, m["slab"],
           0.08, warp=0.05, cuts=1.4, dents=[(-1.6, 1.1, 1.5, -0.13)], edge=steel, shade=(0.62, 0.66))
    y.bolts("entry_left_bolts", [(7.135, h, z) for z in (-3.05, -0.55) for h in (0.75, 1.55)], (1, 0, 0), dark, 0.18, 0.13)
    y.wall("entry_right", "-x", -6.875, [(-4.35, 0.85), (-3.9, 0.45), (0.75, 0.38), (0.95, 0.65), (0.85, 1.6), (-4.2, 1.72)], 0.24, m["slab"], 0.08, warp=0.05,
           cuts=1.4, edge=steel, shade=(0.62, 0.66))
    y.wall("entry_right_over", "-x", -7.115, [(-4.45, 1.3), (-0.9, 1.2), (-0.6, 1.45), (-1.1, 2.7), (-1.5, 2.95), (-4.1, 3.15), (-4.5, 2.8)], 0.24, m["right"], 0.08,
           warp=0.05, cuts=0.6, edge=steel, shade=(0.95, 1.0))
    y.bolts("entry_right_bolts", [(-7.115, 0.85, -3.45), (-7.115, 0.85, -0.3), (-7.355, 1.6, -3.45), (-7.355, 1.6, -1.4)], (-1, 0, 0), dark, 0.18, 0.13)


def behind_seat(y, m):
    """Two plates between the hoop's legs behind the driver's back and head, a gap between them to look back through: each bolted to flat irons that run from
    leg to leg behind it and are bent round them."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    leg = lambda h: HOOP_X if h < 7.2 else HOOP_X - (h - 7.2) * (HOOP_X - 4.3) / (HOOP_Y - 7.2)
    near = HOOP_Z - 0.355
    for h in (5.6, 6.85, 8.15):
        x = leg(h)
        y.flat(f"back_iron{h}", [(-x - 0.35, h, HOOP_Z + 0.2), (-x - 0.37, h, HOOP_Z - 0.2), (-x - 0.1, h, near), (x + 0.1, h, near), (x + 0.37, h, HOOP_Z - 0.2),
               (x + 0.35, h, HOOP_Z + 0.2)], (0, 1, 0), iron, w=0.33, t=0.1)
    y.wall("seat_low", "+z", near + 0.05, [(-4.3, 3.95), (4.1, 3.8), (4.55, 4.25), (4.45, 6.7), (3.95, 7.25), (-4.2, 7.15), (-4.6, 6.65)], 0.2, m["right"], 0.08,
           warp=0.02, cuts=0.8, dents=[(-1.4, 5.6, 1.6, 0.13)], edge=steel, shade=(0.95, 1.0))
    y.wall("seat_high", "+z", near + 0.05, [(-2.6, 7.65), (2.3, 7.5), (2.75, 7.9), (2.6, 8.75), (2.2, 9.0), (-2.5, 8.9), (-2.75, 8.5)], 0.24, m["slab"], 0.08,
           warp=0.02, cuts=1.4, edge=steel, shade=(0.62, 0.66))
    for h, xs in ((5.6, (-3.7, 3.6)), (6.85, (-3.7, 3.6)), (8.15, (-2.1, 2.05))):
        for way in (-1, 1):
            y.bolts(f"seat_bolts{h}{way}", [(x, h, near + (0.25 if way > 0 and h < 8 else 0.29 if way > 0 else -0.05)) for x in xs], (0, 0, way), dark, 0.16,
                    0.12 if way > 0 else 0.04)
