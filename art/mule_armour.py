"""The Mule's armour (build_mule.py writes it), drawn over the body whatever stands on the frame behind the cab. Scrap: a hurdle of stakes before the
cooler and odd boards and sheets roped over what is hit first, with gaps everywhere. Plates: thick riveted ones fitted all round the stall and the
cab, slits left to look through, aprons ahead of the front wheels, skirts over the hind ones (a mesh of their own, which the balloon tyres' twins
have no room for). Both leave the engines, the steered wheels, the doors, the lamps and the flap on its stick their room."""
import math

import formkit as fk
import mule_parts as mp
from blendkit import box
from mule_plan import *  # noqa: F403

FORWARD = (0, 0, 1)
# Ahead of a front wheel turned as far as it goes, on the biggest tyres; outside the hind twins on any but the balloon ones.
APRON_Z, SKIRT_X = 32.45, 13.75


def pole_y(side):
    """The middle of the stall's pole on a side."""
    return (STALL_HIGH if side > 0 else STALL_LOW) - 0.85


def hang(m, add, name, side, z, x0, y0, x1, y1, r=0.13):
    """A rope round one of the stall's poles or the cab's eaves at (x0, y0) down through a hole at (x1, y1) in what it carries."""
    add(mp.wrap(f"{name}_turns", (side * x0, y0, z), Z, X, (0.55, 0.55), 2, r, m["rope"]))
    add(mp.rope(f"{name}_rope", [(side * (x0 + 0.62), y0, z), (side * x1, y1, z + 0.05), (side * (x1 - 0.25), y1 - 0.3, z)], r, m["rope"], bend=0.2, sides=5, steps=1))


# --- scrap ----------------------------------------------------------------------------------------------------------------------------------

def scrap(m):
    parts = []
    add = parts.append
    wood, beam, dark = m["timber"], m["beam"], m["dark"]
    # The hurdle: stakes nailed to the bumper's face, two rails lashed behind them, a sheet hung over the cooler's plate, stays to the stall's posts.
    z = NOSE_Z + 0.75
    stakes = ((-6.8, 10.6, -0.3), (-3.1, 11.9, 0.2), (-1.0, 11.2, -0.1), (1.0, 12.4, 0.25), (3.1, 11.6, -0.2), (6.3, 12.7, 0.2))
    for i, (x, top, lean) in enumerate(stakes):
        add(mp.pole(f"stake{i}", [(x - lean, -1.4, z), (x - lean * 0.2, 5.0, z + 0.1), (x + lean, top, z - 0.15)], 0.44, beam, bend=2.0, sides=7, steps=2))
        add(mp.nails(f"stake_nails{i}", [(x - lean, y, z + 0.42) for y in (-0.4, 0.8)], Z, dark, 0.2, 0.16))
    rails = ((5.4, -7.6, 7.3), (10.1, -7.9, 7.9))
    for k, (y, xa, xb) in enumerate(rails):
        add(mp.pole(f"stake_rail{k}", [(xa, y, z - 0.75), (0, y + 0.15, z - 0.7), (xb, y + 0.3, z - 0.75)], 0.36, beam, bend=2.0, sides=7, steps=2))
    for i, k in ((0, 0), (0, 1), (2, 1), (3, 0), (5, 0), (5, 1)):
        x, y = stakes[i][0], rails[k][0] + 0.15
        add(mp.wrap(f"stake_tie{i}{k}", (x, y, z - 0.35), Y, X, (0.45, 0.72), 3, 0.13, m["rope"], corners=8))
    for side in (-1, 1):
        y = rails[1][0] + (0.25 if side > 0 else 0.0)
        add(mp.pole(f"hurdle_stay{side}", [(side * 7.45, y, z - 0.4), (side * 8.05, y + 0.1, 36.5), (side * 8.2, y + (1.0 if side > 0 else -0.6), 33.0)], 0.32, beam, bend=1.5, sides=6))
        add(mp.wrap(f"stay_tie{side}", (side * 7.95, y + (0.9 if side > 0 else -0.5), 33.5), Y, X, (0.62, 0.6), 3, 0.12, m["rope"]))
    add(mp.sheet("hurdle_sheet", (1.3, 9.75, z + 0.95), X, (0.02, -1, 0), 5.0, 4.9, m["old"], 0.3, jag=0.2, warp=0.2))
    for x in (2.0, 5.5):
        add(mp.rope(f"hurdle_rope{x}", [(x, 9.2, z + 1.05), (x, 10.0, z + 0.75), (x, 10.75, z - 0.7), (x, 10.1, z - 1.25), (x, 9.6, z - 0.7)], 0.13, m["rope"], bend=0.3, sides=5, steps=1))
    # The stall's bare flank: a sheet on two ropes from its pole, two boards below; the engine still breathes and shows behind.
    add(mp.side_sheet("flank_sheet", 1, STALL_X + 1.6, 26.2, 33.4, 6.9, 12.7, m["dull"], jag=0.2, warp=0.16))
    for i, zz in enumerate((27.5, 32.2)):
        hang(m, add, f"flank{i}", 1, zz, STALL_X, pole_y(1), STALL_X + 1.68, 12.1)
    mp.side_boards(add, "flank_board", 1, STALL_X + 1.35, 18.9, 34.4, 4.95, 6.6, 1, wood, at=(19.4, 33.6), iron=dark, steps=3)
    # The doors, the driver's first: a leaf of boards on two battens; on the other a sheet; both roped to the eaves.
    mp.side_uprights(add, "driver_leaf", -1, 11.95, 9.6, 16.9, 3.5, 13.0, 4, wood, t=0.45, ragged=0.35, steps=2)
    for y in (5.2, 11.4):
        add(mp.timber(f"leaf_batten{y}", (-12.1, y, 9.2), (-12.1, y + 0.1, 17.2), 0.4, 0.95, beam, steps=1))
        add(mp.nails(f"leaf_nails{y}", [(-12.29, y + 0.05 + 0.2 * (-1) ** k, 10.4 + 1.9 * k) for k in range(4)], (-1, 0, 0), dark, 0.17, 0.12, 4))
    add(mp.side_sheet("passenger_sheet", 1, 11.8, 9.3, 15.9, 4.1, 11.3, m["dun"], jag=0.22, warp=0.18))
    for side, y, x in ((-1, 12.4, 11.9), (1, 10.8, 11.9)):
        for zz in (10.4, 15.6):
            add(mp.rope(f"door_rope{side}{zz}", [(side * (x - 0.6), y - 0.35, zz), (side * (x + 0.15), y, zz), (side * 11.45, y + 1.4, zz), (side * 10.0, 17.7, zz + 0.2), (side * 9.5, 18.1, zz + 0.2)], 0.13, m["rope"], bend=0.3, sides=5, steps=1))
    # Aprons ahead of the front tyres, hung from the mudguards on straps: a sheet, and boards.
    add(mp.sheet("apron_left", (7.3, 1.7, APRON_Z + 0.3), X, (0, -1, 0.02), 5.4, 5.9, m["rust"], 0.32, jag=0.22, warp=0.16))
    mp.planks(add, "apron_right", (-12.8, 1.9, APRON_Z + 0.35), DOWN, X, 6.2, 5.5, 3, wood, ragged=0.4, nailed=(0.9, 4.6), iron=dark, steps=1)
    add(mp.timber("apron_batten", (-13.0, -2.6, APRON_Z + 0.5), (-7.1, -2.7, APRON_Z + 0.5), 0.35, 0.9, beam, steps=1))
    for side in (-1, 1):
        for x in (8.5, 11.5):
            add(mp.flat(f"apron_strap{side}{x}", [(side * x, GUARD_TOP - 0.3, 30.75), (side * x, 1.95, 32.35), (side * x, 1.6, APRON_Z + 0.45), (side * x, 0.7, APRON_Z + 0.48)], 0.7, 0.18, dark, X))
    # The tanks behind the cab: a board and a sheet leaning on their irons.
    mp.side_boards(add, "tank_board", 1, 11.35, -9.0, 0.3, -1.4, 1.9, 2, wood, at=(-7.0, -1.4), iron=dark, steps=2)
    add(mp.side_sheet("tank_sheet", -1, 11.0, -7.9, -0.9, -2.2, 2.0, m["old"], jag=0.2, warp=0.14))
    for zz in (-7.0, -1.4):
        add(mp.flat(f"tank_strap{zz}", [(-9.6, 2.5, zz), (-11.15, 2.4, zz), (-11.2, 0.6, zz)], 0.6, 0.18, dark))
    return parts


# --- plates ---------------------------------------------------------------------------------------------------------------------------------

def clad(m, add, name, corner, across, down, w, h, mat="old", t=0.42, every=2.6, **more):
    """A thick plate from its top left corner (seen from outside), rivets all round its edge."""
    from mathutils import Vector as V
    add(mp.sheet(name, corner, across, down, w, h, m[mat], t, jag=0.05, warp=0.05, shade=(0.86, 1.0), **more))
    a, d = V(across).normalized(), V(down).normalized()
    out, c = d.cross(a), V(corner)
    nx, ny, e = max(1, round((w - 1) / every)), max(1, round((h - 1) / every)), 0.5
    spots = {(round(e + (w - 2 * e) * i / nx, 3), y) for i in range(nx + 1) for y in (e, h - e)} | {(x, round(e + (h - 2 * e) * i / ny, 3)) for i in range(ny + 1) for x in (e, w - e)}
    add(mp.nails(f"{name}_rivets", [tuple(c + a * x + d * y + out * 0.03) for x, y in sorted(spots)], tuple(out), m["steel"], 0.22, 0.16, 5))


def side_clad(m, add, name, side, x, z0, z1, bottom, top, mat="old", **more):
    clad(m, add, name, (side * x, top, z1 if side > 0 else z0), (0, 0, -side), DOWN, z1 - z0, top - bottom, mat, **more)


def plates(m):
    parts = []
    add = parts.append
    dark, steel = m["dark"], m["steel"]
    # Before the cooler a frame of angle iron on the bumper, slanted slats in it: the air comes through, a bolt does not.
    z = NOSE_Z + 0.7
    xs = (-7.5, 0.35, 8.0)
    for i, x in enumerate(xs):
        add(mp.angle(f"nose_post{i}", (x, -1.3, z - 0.1), (x, 13.0, z - 0.1), 1.0, 0.3, dark, up=Z, turn=(-1 if i == 2 else 1, 1)))
        add(mp.nails(f"nose_bolts{i}", [(x + (0.5 if i < 2 else -0.5), y, z + 0.25) for y in (-0.6, 0.7)], Z, steel, 0.26, 0.2))
    add(mp.flat("nose_top", [(xs[0] - 0.15, 13.0, z + 0.4), (xs[-1] + 0.15, 13.0, z + 0.4)], 1.3, 0.3, dark, Z))
    for k in range(5):
        for i, (xa, xb) in enumerate(zip(xs, xs[1:])):
            add(mp.sheet(f"nose_slat{k}{i}", (xa + 0.3, 12.65 - 2.2 * k, z + 0.25), X, (0, -0.86, 0.5), xb - xa - 0.6, 2.6, m["dull" if (k, i) in ((1, 0), (3, 1)) else "old"], 0.3, jag=0.04, warp=0.05, nx=3, ny=1, shade=(0.86, 1.0)))
    for side in (-1, 1):
        x = xs[0] + 0.3 if side < 0 else xs[-1] - 0.3
        add(mp.flat(f"nose_stay{side}", [(x, 12.4, z - 0.1), (x + side * 0.35, 11.8, 36.8), (side * 7.75, 9.6, 33.9)], 0.9, 0.26, dark, Y))
        # Its cheeks back to the stall's posts, beside the cooler.
        side_clad(m, add, f"nose_cheek{side}", side, 8.25 if side > 0 else 8.1, 34.0, NOSE_Z + 0.5, 4.9, 11.2 if side > 0 else 10.2, "dull" if side > 0 else "old")
    # The stall: both flanks closed, a gap for the air under the eaves; the roof carried on to the front.
    for k, (za, zb) in enumerate(((18.9, 26.4), (26.0, 34.3))):
        side_clad(m, add, f"flank_left{k}", 1, STALL_X + 1.5 + 0.2 * k, za, zb, 5.05, 12.8, "old")
        side_clad(m, add, f"flank_right{k}", -1, STALL_X + 2.0 + 0.2 * k, za, zb, 5.05, 10.4, "old")
    for zz in (20.6, 24.6, 28.2, 32.4):
        add(mp.flat(f"flank_hinge{zz}", [(STALL_X - 0.2, pole_y(1) + 0.62, zz), (STALL_X + 0.75, pole_y(1) + 0.5, zz), (STALL_X + 1.85, 12.9, zz), (STALL_X + 1.9, 11.3, zz)], 0.75, 0.22, dark))
        add(mp.flat(f"flank_hinge_right{zz}", [(-STALL_X - 0.9, pole_y(-1) + 0.2, zz), (-STALL_X - 2.3, 10.2, zz), (-STALL_X - 2.35, 8.9, zz)], 0.75, 0.22, dark))
    fall = (STALL_HIGH - STALL_LOW) / (2 * STALL_X)
    section = [(x, STALL_LOW + fall * (x + STALL_X) + 0.95) for x in (-8.6, -5.5, -2.5, 0.5, 3.5, 6.2)]
    add(mp.bent("stall_plate", [(-9.15, section[0][1] - 1.3), *section], 27.0, 33.8, m["old"], 0.42, crumple=0.05, jag=0.05))
    add(mp.nails("stall_plate_bolts", [(x, STALL_LOW + fall * (x + STALL_X) + 0.98, zz) for x in (-7.6, -2.6, 2.0, 5.7) for zz in (27.6, 33.2)], (-0.23, 1, 0), steel, 0.26, 0.2))
    for zz in (28.4, 32.6):
        for x in (-6.9, 6.0):
            y = STALL_LOW + fall * (x + STALL_X)
            add(box(f"stall_block{zz}{x}", (x - 0.35, y - 0.4, zz - 0.35), (x + 0.35, y + 0.6, zz + 0.35), dark, 0.0))
    # The cab ahead: plates beside the stall, a sill and a visor that leave a slit at the riders' eyes.
    f = CAB_FRONT + 0.75
    for side in (-1, 1):
        xa = 8.0 if side > 0 else -10.95
        clad(m, add, f"front{side}", (xa, 15.0 if side < 0 else 15.4, f), X, DOWN, 2.95, 11.2, "old")
    for name, xa, w, y in (("driver", -9.7, 7.4, 15.25), ("middle", -1.0, 5.2, 14.45)):
        clad(m, add, f"sill_{name}", (xa, 16.3, f + 0.35), X, DOWN, w, 16.3 - y + 0.9, "dull")
    add(mp.sheet("visor", (-10.2, 19.0, f + 0.15), X, (0, -0.86, 0.5), 14.7, 1.85, m["old"], 0.36, jag=0.04, warp=0.05, nx=6, ny=1))
    for x in (-9.2, -4.0, 1.2, 3.9):
        add(mp.flat(f"visor_strap{x}", [(x, 19.25, f - 0.5), (x, 19.15, f + 0.15), (x, 17.9, f + 0.95)], 0.6, 0.2, dark, X))
    # The doors up to the riders' shoulders (each opens with its door), the walls behind them.
    for side, top in ((-1, 15.3), (1, 14.3)):
        side_clad(m, add, f"door{side}", side, 11.85, 8.95, 17.7, 3.4, top, "old" if side < 0 else "dull", nx=4, ny=5)
        for y in (6.0, 11.6):
            add(mp.flat(f"door_strap{side}{y}", [(side * 10.9, y, 18.1), (side * 11.98, y, 17.8), (side * 12.0, y, 10.4)], 0.9, 0.22, dark, Y))
            add(mp.nails(f"door_bolts{side}{y}", [(side * 12.1, y, zz) for zz in (16.6, 14.2, 11.4)], (side, 0, 0), steel, 0.24, 0.18))
        side_clad(m, add, f"quarter{side}", side, 11.55, 1.9, 7.9, 3.3, 17.7, "old", nx=2, ny=6)
    for k, (x, w) in enumerate(((8.2, 8.0), (0.0, 8.2))):
        clad(m, add, f"back{k}", (x, 17.3, 1.12), (-1, 0, 0), DOWN, w, 12.9, ("dull", "old")[k], t=0.32, nx=3, ny=4)
    # Aprons ahead of the front wheels, plates over the tanks.
    for side in (-1, 1):
        xa = 6.9 if side > 0 else -13.1
        clad(m, add, f"apron{side}", (xa, 2.5, APRON_Z + 0.35), X, DOWN, 6.2, 7.4, "old", nx=3, ny=3)
        for x in (8.2, 11.8):
            add(mp.flat(f"apron_strap{side}{x}", [(side * x, GUARD_TOP - 0.3, 30.75), (side * x, 2.6, 32.1), (side * x, 2.35, APRON_Z + 0.5), (side * x, -3.6, APRON_Z + 0.52)], 0.85, 0.22, dark, X))
        side_clad(m, add, f"tank{side}", side, 11.35, -9.1, 0.5, -2.6, 2.6, "old" if side > 0 else "dull", nx=4, ny=2)
        for zz in (-7.0, -1.4):
            add(mp.flat(f"tank_strap{side}{zz}", [(side * 9.4, 2.95, zz), (side * 11.45, 2.85, zz), (side * 11.48, 1.2, zz)], 0.7, 0.2, dark))
    return parts


def skirts(m):
    """The plates' skirts: one on two irons off each rear mudguard, outside the hind twins."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        side_clad(m, add, f"skirt{side}", side, SKIRT_X + 0.42, REAR_Z - 6.6, REAR_Z + 6.4, -2.2, 3.3, "dull" if side > 0 else "old", nx=5, ny=2)
        # Between the bearers of whatever stands on the frame.
        for zz in (REAR_Z - 4.2, REAR_Z + 2.1):
            add(mp.flat(f"skirt_iron{side}{zz}", [(side * (REAR_GUARD_X - 1.6), REAR_GUARD_TOP + 0.55, zz), (side * (REAR_GUARD_X + 0.3), REAR_GUARD_TOP + 0.62, zz), (side * (SKIRT_X + 0.55), 3.1, zz), (side * (SKIRT_X + 0.56), -1.6, zz)], 0.85, 0.24, m["dark"]))
    return parts
