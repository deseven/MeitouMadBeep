"""The Geep's hardtop, drawn in the folded windscreen's place: the windscreen's frame stood up on its pins between two posts, and over it a strip of plate where
it is too short; a roof of two plates lapped and bolted onto a frame of angle iron, which hangs down all round under their edge, so that the rain drips off it,
and rests on the hoop, a third, bleached one bolted over them; behind the hoop a wall of two plates with a barred window; a plate each side behind the entry.
The entries stay open.
"""
import math

from kits.yardkit import cham
from vehicles.geep.form import COWL_Z, out, span
from vehicles.geep.front import HEAD, SILL, frame
from vehicles.geep.gear import HOOP_X, HOOP_Y, HOOP_Z

# The roof's irons: their upper side, over a helmet; the outer faces of those along the sides, before and behind. How far the windscreen leans back.
ROOF_Y, ROOF_X, FRONT, BACK = 10.18, 6.0, 3.58, -7.0
LEAN = 8
# Where the two plates overlap, and how thick they are.
LAP, THICK = (-3.95, -3.4), 0.28
# The bolts through the bleached plate on the roof.
PATCH_BOLTS = ((1.45, -1.85), (4.95, -1.9), (4.85, 1.5), (1.5, 1.65))
# The wall's face toward the driver; the window in it: half its width, its sill, its head.
WALL, WINDOW = -6.6, (2.35, 5.7, 8.5)


def windscreen(y, m):
    """The frame on its pins, a strip under its sill and one over its head, and a post of angle iron on either end of the cowl."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    at = frame(y, m, 90 + LEAN)
    y.wall("screen_strip", "+z", 4.03, cham(-3.42, 3.77, 3.42, at(0, SILL, 0)[1] + 0.02, (0.1, 0.1, 0, 0)), 0.14, m["slab"], 0.04, warp=0.02)
    foot, head = at(0, 0, 0), at(0, 1, 0)
    up, ahead = tuple(b - a for a, b in zip(foot, head)), tuple(a - b for a, b in zip(foot, at(0, 0, 1)))
    low = HEAD - 0.42
    y.slab("brow", at(0, low, -0.1), (1, 0, 0), up, cham(-5.72, 0, 5.72, 1.52, (0.45, 0.3, 0, 0)), 0.24, m["tub"], 0.09, warp=0.04, cuts=1.5, edge=steel,
           shade=(0.82, 0.84), shift=(0.1, 0.55))
    y.bolts("brow_bolts", [at(x, a, -0.35) for x, a in ((-3.6, low + 0.24), (3.6, low + 0.24), (-5.1, low + 1.18), (-1.7, low + 1.18), (1.7, low + 1.18),
            (5.1, low + 1.18))], ahead, dark, 0.2, 0.14)
    for s in (-1, 1):
        x, z = s * (ROOF_X - 0.16), COWL_Z - 0.1
        y.iron(f"post{s}", [(x, 3.6, z), (x, ROOF_Y - 0.17, FRONT + 0.04)], (-s, 0, 0), (0, 0, -1), iron, w=0.52, t=0.15)
        a, b = span(s, 5.16, 6.22)
        y.wall(f"post_foot{s}", "+y", 3.3, cham(a, 3.45, b, COWL_Z + 0.04, 0.12), 0.4, dark, 0.05)
        y.bolts(f"post_bolts{s}", [(s * 6.02, 3.7, d) for d in (3.68, 4.2)], (0, 1, 0), steel, 0.14, 0.11)


def roof(y, m):
    """The irons, two blocks under them on the hoop with a strap round both, and the plates: the back one lapped over the front one, a bleached one over that."""
    iron, steel, dark, red, inner = m["iron"], m["steel"], m["dark"], m["tub"], ROOF_X - 0.47
    for s in (-1, 1):
        y.iron(f"roof_side{s}", [(s * ROOF_X, ROOF_Y, BACK), (s * ROOF_X, ROOF_Y, FRONT)], (-s, 0, 0), (0, -1, 0), iron, w=0.45, t=0.15)
        y.bolts(f"roof_side_bolts{s}", [(s * ROOF_X, ROOF_Y - 0.28, 3.3)], (s, 0, 0), steel, 0.15, 0.1)
        x = s * 3.68
        y.block(f"saddle{s}", (x - 0.3, HOOP_Y + 0.2, HOOP_Z - 0.3), (x + 0.3, ROOF_Y - 0.01, HOOP_Z + 0.27), m["timber"], 0.05)
        under = [(HOOP_Y - 0.37 * math.sin(math.radians(a)), HOOP_Z - 0.37 * math.cos(math.radians(a))) for a in (0, 45, 90, 135, 180)]
        y.flat(f"saddle_strap{s}", [(x, h, z) for h, z in ((HOOP_Y + 0.5, HOOP_Z - 0.37), *under, (HOOP_Y + 0.5, HOOP_Z + 0.37))], (1, 0, 0), dark, w=0.3, t=0.1,
               bevel=0)
    for name, z, way, half in (("front", FRONT, -1, 5.3), ("back", BACK, 1, inner), ("mid", 0.25, 1, inner), ("lap", LAP[0] - 0.1, 1, inner)):
        y.iron(f"roof_{name}", [(-half, ROOF_Y, z), (half, ROOF_Y, z)], (0, 0, way), (0, -1, 0), iron, w=0.45, t=0.15)
    over, rise = ROOF_X + 0.38, THICK + 0.02
    y.wall("roof_plate", "+y", ROOF_Y, cham(-over, LAP[0], over, FRONT + 0.55, (0, 0, 0.55, 0.4)), THICK, red, 0.1, warp=0.03, cuts=1.6,
           dents=[(-3.1, 0.4, 2.4, -0.14)], edge=steel, shade=(0.74, 0.76), shift=(0.1, 0.42))
    long = LAP[1] - BACK + 0.2
    slope = rise / long
    y.slab("roof_back", (0, ROOF_Y, BACK - 0.2), (0, slope, 1), (1, 0, 0), cham(0, -over, long, over, (0.45, 0.1, 0.1, 0.5)), THICK, red, 0.1, warp=0.03, cuts=1.6,
           edge=steel, shade=(0.66, 0.68), shift=(0.45, 0.2))
    top = lambda z: ROOF_Y + THICK + (slope * (z - BACK + 0.2) if z < LAP[1] else 0.0)
    y.wall("roof_patch", "+y", top(0) - 0.02, [(1.0, -2.3), (5.1, -2.45), (5.55, -1.9), (5.4, 1.75), (4.9, 2.1), (1.25, 2.2), (0.85, 1.7)], 0.24, m["right"], 0.08,
           warp=0.03, cuts=0.8, edge=steel, shade=(1.0, 1.0))
    y.bolts("patch_bolts", [(x, top(0) + 0.22, z) for x, z in PATCH_BOLTS], (0, 1, 0), dark, 0.2, 0.14)
    y.bolts("lap_bolts", [(x, top(z), z) for x, z in ((-5.4, -3.7), (-1.9, -3.7), (1.9, -3.7), (5.4, -3.7), (-5.7, -6.7), (5.7, -6.7), (-5.7, 3.2), (5.7, 3.2))],
            (0, 1, 0), dark, 0.22, 0.15)


def wall(y, m):
    """The wall behind the hoop, over the load: two plates, a flat iron over their seam, a frame of flat iron with three bars in the window; it hangs on the
    roof's back iron and is strapped to the hoop's legs, cut in where the hoop's stays pass it."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    half, low, high = WINDOW
    for s in (-1, 1):
        outline = [(s * x, h) for x, h in ((5.0, 3.85), (0.02, 3.85), (0.02, low), (half, low), (half, high), (0.02, high), (0.02, ROOF_Y - 0.18),
            (5.83, ROOF_Y - 0.18), (5.83, 6.9), (5.0, 6.65))]
        mat = m["tub"] if s < 0 else m["bonnet"]
        y.wall(f"back{s}", "-z", WALL, outline, 0.25, mat, 0.08, warp=0.03, cuts=1.5, edge=steel, shade=(0.88, 0.92), shift=y.scraped(mat, 3.85, 0.95))
        y.bolts(f"back_bolts{s}", [(s * x, ROOF_Y - 0.32, BACK) for x in (1.5, 4.9)], (0, 0, -1), steel, 0.17, 0.12)
        h = 5.27
        y.flat(f"back_strap{s}", [(s * 3.7, h, WALL - 0.31), (s * 5.04, h, WALL - 0.31), (s * 5.9, h, HOOP_Z - 0.3), (s * 5.92, h, HOOP_Z + 0.25),
               (s * HOOP_X, h, HOOP_Z + 0.4)], (0, 1, 0), iron, w=0.3, t=0.1)
        y.bolts(f"back_strap_bolts{s}", [(s * x, h, WALL - 0.36) for x in (4.0, 4.75)], (0, 0, -1), dark, 0.12, 0.1)
    y.flat("back_seam", [(0, 3.95, WALL - 0.32), (0, low - 0.38, WALL - 0.32)], (1, 0, 0), iron, w=0.85, t=0.12)
    y.bolts("back_seam_bolts", [(d, h, WALL - 0.38) for d in (-0.24, 0.24) for h in (4.25, 5.05)], (0, 0, -1), dark, 0.14, 0.1)
    y.wall("window", "-z", WALL - 0.26, cham(-half - 0.35, low - 0.35, half + 0.35, high + 0.35, 0.22), 0.14, iron, 0.05,
           holes=[cham(0.14 - half, low + 0.14, half - 0.14, high - 0.14, 0)])
    y.bolts("window_bolts", [(s * (half + 0.12), h, WALL - 0.4) for s in (-1, 1) for h in (low - 0.1, high + 0.1)], (0, 0, -1), dark, 0.14, 0.1)
    for x in (-1.15, 0.0, 1.15):
        y.pipe(f"window_bar{x}", [(x, low - 0.2, WALL - 0.1), (x, high + 0.2, WALL - 0.1)], 0.13, steel, sides=6)


def quarters(y, m):
    """The plates between the hoop and the entries: each stands on the tub's rim, bolted to the roof's side iron and to a foot on the rim; its top follows the
    roof's back plate."""
    for s in (-1, 1):
        mat, x = m["tub"] if s > 0 else m["bonnet"], ROOF_X + 0.02
        y.wall(f"quarter{s}", out(s), s * x, [(BACK + 0.04, 3.28), (-6.5, 3.28), (-6.3, 3.08), (-6.03, 3.08), (-5.97, 2.76), (-5.72, 2.78), (LAP[0] - 0.02, 9.1),
               (LAP[0] - 0.02, ROOF_Y + 0.2), (BACK + 0.04, ROOF_Y - 0.02)], 0.24, mat, 0.08, warp=0.03, cuts=1.5, edge=m["steel"],
               shade=(0.84, 0.87), shift=y.scraped(mat, 3.28, 0.95))
        y.iron(f"quarter_foot{s}", [(s * (x - 0.01), 3.24, BACK + 0.1), (s * (x - 0.01), 3.24, -6.55)], (0, 1, 0), (-s, 0, 0), m["dark"], w=0.5, t=0.12)
        y.bolts(f"quarter_bolts{s}", [(s * (x + 0.24), h, z) for z, h in ((-6.75, 3.56), (-6.6, ROOF_Y - 0.33), (-4.3, ROOF_Y - 0.33), (-6.1, 5.3))], (s, 0, 0),
                m["dark"], 0.18, 0.13)
