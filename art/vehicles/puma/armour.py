"""The Puma's armour, each tier a mesh over the finished car. Scrap is what whoever drives it hung on after the first raid: odd sheets, boards and bars
over what a bolt would hit first, no two sides alike, with gaps between. The plates are the smith's own work: cut to fit, lapped over the car's edges,
the cab closed to slits, the bed's walls raised to its riders' shoulders. Neither covers a headlamp or the bonnet's grate, and the front wheels keep the
room they need at full lock. What hangs over the rear wheels is a mesh of its own: the widest tyres stand out past it.
"""
import math

from mathutils import Vector as V

from common import formkit as fk
from kits.yardkit import cham
from vehicles.puma.form import BED_BACK, BED_TOP, BELT_Y, COWL_Z, FRONT_Z, HUB_Y, NOSE_Z, REAR_Z, SIDE_X, out, span

SIDES = (-1, 1)
# The windshield's outer plane, along its posts: a point low on it, the way up it and the way out of it.
FOOT = V((0, BELT_Y + 0.5, 6.28))
UP = V((0, 5.22, -5.7)).normalized()
OUT = V((0, -UP.z, UP.y))
# The bonnet's fall toward the nose.
FALL = -0.4 / (NOSE_Z - COWL_Z)


def screen(x, up, lift):
    """A game point on the windshield: up its posts, lift out of it."""
    return tuple(FOOT + V((x, 0, 0)) + UP * up + OUT * lift)


def bonnet(z, lift=0.0):
    """How high the bonnet's upper side is at z."""
    return BELT_Y + 0.34 + FALL * (z - COWL_Z) + lift


def ram(side, along, h, off=0.0):
    """A game point by the ram beam's bent end on that side: along it from where it bends, at the height h, off its face."""
    way, face = V((side * 2.05, 0, -0.56)).normalized(), V((side * 0.56, 0, 2.05)).normalized()
    return tuple(V((side * 7.6, h, NOSE_Z + 0.68)) + way * along + face * (0.68 + off))


def on_ram(y, name, side, off, outline, thick, mat, **k):
    """A plate along that end, its back off the beam's face, its outline (along, height)."""
    u = V((2.05, 0, -0.56 * side))
    y.slab(name, ram(side, 0, 0, off), u, (0, 1, 0), [(side * a, h) for a, h in outline], thick, mat, 0.1, **k)


def hood(y, name, at, n, wide, mat, reach, drop):
    """A strip over a slit in a plate that faces n, its upper edge's middle at the game point at: it stands reach out and falls by drop."""
    n = V(n).normalized()
    u = n.cross(V((0, 1, 0))).normalized()
    v = n * reach + n.cross(u) * drop
    y.slab(name, at, u, v, cham(-wide / 2, -0.12, wide / 2, v.length, (0, 0, 0.12, 0.12)), 0.2, mat, 0.05)


# --- scrap --------------------------------------------------------------------------------------------------------------------------------

def scrap(y, m):
    """A sheet hooked over the bonnet before the grille with a smaller one bolted onto it, a grid of bars before the driver and half a sheet beside it, a
    sheet over the driver's door and two boards over the other, a sheet hung over the ram beam before the right front tyre."""
    rust, steel, dark, iron = m["rust"], m["steel"], m["dark"], m["iron"]
    # Before the grille.
    y.wall("breast", "+z", NOSE_Z + 0.98, [(-4.5, -0.8), (3.8, -0.95), (4.5, -0.3), (4.3, 2.3), (3.5, 2.95), (-3.7, 2.75), (-4.6, 2.1)], 0.34, rust, 0.1, warp=0.12, dents=[(1.2, 0.9, 2.2, -0.35)])
    y.slab("breast_patch", (-2.75, 1.5, NOSE_Z + 1.3), (1, 0.13, 0), (-0.13, 1, 0), [(-1.35, -1.05), (1.15, -1.15), (1.35, 0.9), (0.7, 1.3), (-1.4, 1.15)], 0.24, m["plate"], 0.07, warp=0.06)
    y.bolts("patch_bolts", [(-2.75 + a - 0.13 * b, 1.5 + 0.13 * a + b, NOSE_Z + 1.54) for a, b in ((-0.95, -0.7), (0.85, -0.8), (-1.0, 0.8))], (0, 0, 1), dark, 0.24, 0.18)
    for x in (-0.6, 2.9):
        y.flat(f"breast_hook{x}", [(x, 0.7, NOSE_Z + 1.44), (x, 3.3, NOSE_Z + 1.42), (x, bonnet(NOSE_Z, 0.16), NOSE_Z + 0.5), (x, bonnet(17.0, 0.12), 17.0)], (1, 0, 0), steel, w=0.85, t=0.2)
        y.bolts(f"breast_bolts{x}", [(x, h, NOSE_Z + 1.53) for h in (1.2, 2.5)], (0, 0, 1), dark, 0.25, 0.18)
        y.bolts(f"breast_hook_bolts{x}", [(x, bonnet(z, 0.2), z) for z in (17.45, 18.5)], (0, 1, 0.03), dark, 0.25, 0.18)
        y.block(f"breast_foot{x}", (x - 0.4, -1.25, NOSE_Z + 0.35), (x + 0.4, -0.1, NOSE_Z + 1.02), dark, 0.07)
    # Before the driver a grid of bars, before the seat beside it a sheet as high as a chest.
    bar = 0.62
    for i, x in enumerate((-8.0, -6.45, -4.9, -3.4, -1.9, -0.55)):
        y.pipe(f"grid{i}", [screen(x + 0.05 * (i % 2), 0.05, bar), screen(x * 0.955, 6.55, bar)], 0.16, iron, sides=6)
    for i, up in enumerate((0.75, 3.05, 5.75)):
        y.flat(f"grid_band{i}", [screen(-8.75 + 0.045 * up, up, bar + 0.26), screen(0.25, up + 0.08 * (i - 1), bar + 0.26)], tuple(UP), steel, w=0.6, t=0.18)
    y.bolts("grid_bolts", [screen(x, up, bar + 0.35) for x in (-8.25, -0.2) for up in (0.75, 3.05, 5.75)], tuple(OUT), dark, 0.21, 0.16)
    y.slab("screen_sheet", screen(0, 0, 0.55), (1, 0, 0), UP, [(0.15, 0.1), (8.75, 0.1), (8.6, 3.0), (7.9, 3.9), (3.6, 4.3), (0.5, 4.1)], 0.3, rust, 0.09, warp=0.1, dents=[(4.6, 2.0, 2.3, -0.3)])
    y.bolts("sheet_bolts", [screen(x, up, 0.86) for x, up in ((8.05, 0.6), (8.0, 2.9), (0.9, 0.7), (0.95, 3.6))], tuple(OUT), dark, 0.25, 0.18)
    for name, x, up, lift in (("driver", -6.2, 5.2, bar + 0.4), ("driver2", -2.4, 5.2, bar + 0.4), ("other", 6.6, 3.0, 0.95)):
        y.flat(f"screen_hook_{name}", [screen(x, up, lift), screen(x, 7.05, lift), (x, 9.76, 0.95), (x, 9.76, -0.7)], (1, 0, 0), steel, w=0.7, t=0.18)
        y.bolts(f"screen_hook_bolts_{name}", [(x, 9.85, z) for z in (-0.25, 0.55)], (0, 1, 0), dark, 0.22, 0.16)
    for x in (-7.2, -1.2, 4.6):
        lift = bar if x < 0 else 0.5
        y.flat(f"screen_foot{x}", [screen(x, 1.3, lift - 0.1), screen(x, 0.0, lift - 0.1), (x, 4.0, 6.9), (x, 3.55, 7.24)], (1, 0, 0), dark, w=0.7, t=0.16)
    # The driver's door, clear of the hide on it; the other one's boards.
    x = SIDE_X + 0.42
    y.wall("door_sheet", "-x", -x, [(-3.6, 2.95), (3.2, 2.7), (3.55, 3.3), (2.5, 6.0), (1.7, 6.55), (0.5, 6.1), (-3.3, 6.35), (-3.75, 5.7)], 0.3, steel, 0.09, warp=0.1, dents=[(-0.6, 4.4, 2.2, -0.3)])
    for z, top in ((-2.75, 5.9), (1.75, 5.7)):
        y.flat(f"door_iron{z}", [(-SIDE_X - 0.14, 2.05, z), (-SIDE_X - 0.16, 2.9, z), (-x + 0.08, 3.25, z), (-x + 0.08, top, z)], (0, 0, 1), dark, w=0.75, t=0.18)
        y.bolts(f"door_bolts{z}", [(-x - 0.3, h, z) for h in (3.75, 5.35)] + [(-SIDE_X - 0.22, 2.42, z)], (-1, 0, 0), dark, 0.23, 0.17)
    for i, (h, z0, z1) in enumerate(((4.5, -3.95, 4.7), (6.2, -3.7, 3.0))):
        y.plank(f"door_board{i}", (x + 0.12, h, z0), (x + 0.12, h - 0.12 + 0.2 * i, z1), (0, 1, 0), 1.55, 0.36, m["timber"], 0.08, skew=(0.1, -0.15), shade=(0.75, 1.0))
    for z, top in ((-2.75, 6.8), (1.75, 6.75)):
        y.flat(f"board_iron{z}", [(SIDE_X + 0.14, 2.05, z), (SIDE_X + 0.16, 2.9, z), (x - 0.14, 3.3, z), (x - 0.14, top, z)], (0, 0, 1), dark, w=0.75, t=0.18)
        y.bolts(f"board_bolts{z}", [(x + 0.3, h, z) for h in (4.5, 6.2)] + [(SIDE_X + 0.22, 2.42, z)], (1, 0, 0), m["steel"], 0.23, 0.17)
    # Before the right front tyre, hung over the ram beam's end.
    on_ram(y, "tyre_sheet", -1, 0.05, [(2.7, -4.55), (-1.3, -4.9), (-1.8, -4.3), (-1.6, -2.1), (-1.0, -1.6), (2.4, -1.75), (2.9, -2.4)], 0.32, rust, warp=0.12, dents=[(-0.6, -3.4, 1.8, -0.3)])
    for a in (-0.75, 1.55):
        y.flat(f"tyre_strap{a}", [ram(-1, a, h, off) for h, off in ((-2.75, 0.5), (-1.45, 0.48), (-1.0, 0.0), (-1.0, -1.3), (-2.1, -1.5))], (1, 0, 0.27), steel, w=0.75, t=0.18)
        y.bolts(f"tyre_bolt{a}", [ram(-1, a, -2.35, 0.58)], (-0.26, 0, 0.96), dark, 0.25, 0.18)


def scrap_skirts(y, m):
    """Over the rear wheels, hung by rope from the bed's rings: a sheet with two holes on the left, two boards on battens on the right."""
    x, dark, cord = 10.78, m["dark"], m["cord"]
    y.wall("skirt_sheet", "+x", x, [(-20.7, -1.0), (-19.9, -1.8), (-12.6, -1.5), (-11.6, -0.6), (-11.8, 1.3), (-12.4, 1.75), (-20.3, 1.95), (-20.9, 1.2)], 0.3, m["rust"], 0.09, warp=0.12, dents=[(-15.4, 0.1, 2.4, -0.3)])
    for i, (h, z0, z1) in enumerate(((0.95, -20.6, -11.9), (-0.7, -20.2, -11.6))):
        y.plank(f"skirt_board{i}", (-x - 0.24, h, z0), (-x - 0.24, h + 0.1 - 0.2 * i, z1), (0, 1, 0), 1.55, 0.34, m["timber"], 0.08, skew=(0.12, -0.1), shade=(0.75, 1.0))
    for z, way in ((-19.0, 1), (-13.0, -1)):
        y.flat(f"skirt_batten{z}", [(-x, 1.65, z), (-x, -1.4, z)], (0, 0, 1), dark, w=0.7, t=0.16)
        y.bolts(f"skirt_nails{z}", [(-x - 0.41, h, z) for h in (0.95, -0.7)], (-1, 0, 0), dark, 0.2, 0.14)
        y.turned(f"skirt_hole{z}", (x + 0.27, 1.0, z - 0.05), (1, 0, 0), [(0, 0.3), (0.05, 0.3), (0.05, 0)], m["pit"], 8)
        # Through the sheet's hole; between the boards and up before the upper one.
        for s, far, loop in ((1, 0.0, ((x - 0.24, 1.5), (x + 0.1, 0.98), (x + 0.42, 1.36), (x + 0.22, 1.95))), (-1, 0.95, ((x - 0.1, 1.6), (x - 0.08, 0.2), (x + 0.3, 0.1), (x + 0.54, 0.3), (x + 0.54, 1.6), (x + 0.2, 2.0)))):
            points = [(9.68, 3.12, 0), (10.1, 2.4, far * 0.5), *((a, h, far) for a, h in loop), (9.86, 3.2, 0.1), (9.68, 3.12, 0)]
            y.cord(f"skirt_rope{s}{z}", [(s * a, h, z + way * dz + 0.08 * (i % 3) - 0.08) for i, (a, h, dz) in enumerate(points)], cord, 0.12, 5)


# --- plates -------------------------------------------------------------------------------------------------------------------------------

def plates(y, m):
    """The nose, the cab and the bed, each closed as far as it can be."""
    nose(y, m)
    cab(y, m)
    bed(y, m)


def nose(y, m):
    """A louvred plate before the grille's middle, hooked over the bonnet; the bonnet doubled either side of its box; a brow over either front wheel and a
    plate under the ram beam ahead of it."""
    slab, steel, dark = m["slab"], m["steel"], m["dark"]
    z, slots = NOSE_Z + 0.95, (-0.45, 0.75, 1.95)
    y.wall("breast", "+z", z, cham(-5.2, -1.05, 5.2, 3.2, (0.5, 0.5, 0.9, 0.9)), 0.45, slab, 0.13, holes=[cham(a, h, b, h + 0.5) for a, b in (span(s, 0.5, 4.5) for s in SIDES) for h in slots])
    y.block("breast_dark", (-4.7, -0.7, z - 0.1), (4.7, 2.7, z + 0.04), m["pit"], 0)
    for s in SIDES:
        for h in slots:
            hood(y, f"louvre{s}{h}", (s * 2.5, h + 0.62, z + 0.4), (0, 0, 1), 4.3, m["plate"], 0.5, 0.62)
        x = s * 2.9
        y.flat(f"breast_iron{s}", [(x, 2.75, z + 0.56), (x, 3.45, z + 0.54), (x, bonnet(NOSE_Z, 0.2), NOSE_Z + 0.45), (x, bonnet(17.4, 0.13), 17.4)], (1, 0, 0), steel, w=1.1, t=0.24)
        y.bolts(f"breast_bolts{s}", [(s * 4.75, h, z + 0.45) for h in (-0.45, 1.95)] + [(x, 2.95, z + 0.68)], (0, 0, 1), dark, 0.3, 0.2)
        y.bolts(f"breast_iron_bolts{s}", [(x, bonnet(zz, 0.24), zz) for zz in (17.85, 18.75)], (0, 1, 0.03), dark, 0.28, 0.18)
        y.block(f"breast_foot{s}", (s * 3.1 - 0.7, -1.3, NOSE_Z + 0.3), (s * 3.1 + 0.7, -0.2, z - 0.02), dark, 0.09)
        # The bonnet's double, in two pieces: the car's own plates lie one higher than the other.
        a, b = span(s, 4.15, 9.05)
        for name, z0, z1, lift, nose_cut, back in (("back", 7.75, 12.15, -0.2, 0.25, 0.7), ("front", 12.3, 18.2, 0.08, 0.9, 1.25)):
            cut = (0.25, nose_cut, 0.25, 0.25) if s < 0 else (0.25, 0.25, nose_cut, 0.25)
            y.slab(f"double_{name}{s}", (0, bonnet(z0, lift), z0), (0, FALL, 1), (1, 0, 0), cham(0, a, z1 - z0, b, cut), 0.4, slab, 0.12, warp=0.05)
            y.bolts(f"double_bolts_{name}{s}", [(s * xx, bonnet(zz, lift + 0.4), zz) for xx in (4.75, 8.4) for zz in (z0 + 0.7, z1 - back)], (0, 1, 0.03), dark, 0.3, 0.2)
        # The brow over the wheel.
        x0, x1 = span(s, SIDE_X - 0.1, SIDE_X + 1.25)
        y.arch(f"brow{s}", x0, x1, FRONT_Z, HUB_Y, 5.15, 22, 154, 0.36, slab, steps=7, across=1)
        for a in (45, 90, 135):
            c, d = math.cos(math.radians(a)), math.sin(math.radians(a))
            xa, xb = span(s, SIDE_X - 0.1, SIDE_X + 0.55)
            y.block(f"brow_ear{s}{a}", (xa, HUB_Y + 5.75 * d - 0.28, FRONT_Z + 5.75 * c - 0.45), (xb, HUB_Y + 5.75 * d + 0.12, FRONT_Z + 5.75 * c + 0.45), dark, 0.07)
        # The plate before it, hung under the ram beam's end by two irons bent over that.
        on_ram(y, f"apron{s}", s, -0.88, [(-1.8, -4.1), (-1.2, -4.75), (1.4, -4.75), (2.1, -4.0), (2.1, -2.7), (-1.8, -2.7)], 0.4, slab, warp=0.05)
        for a in (-1.0, 1.35):
            y.flat(f"apron_iron{s}{a}", [ram(s, a, h, off) for h, off in ((-1.0, -1.25), (-1.0, -0.12), (-1.4, 0.12), (-2.6, 0.12), (-3.05, -0.37), (-4.2, -0.37))], (1, 0, -0.27 * s), steel, w=0.95, t=0.22)
            y.bolts(f"apron_bolts{s}{a}", [ram(s, a, h, off) for h, off in ((-2.0, 0.23), (-3.65, -0.26))], (0.26 * s, 0, 0.96), dark, 0.3, 0.2)


def cab(y, m):
    """Two thick plates over the windshield, hooked over the roof, one on either door and one behind the back window, with slits to see through: a hood over
    each, and a lip under the front ones."""
    slab, plate, steel, dark, iron = m["slab"], m["plate"], m["steel"], m["dark"], m["iron"]
    lift, thick, eye = 0.5, 0.42, 3.55
    for s in SIDES:
        outline = [(s * a, b) for a, b in ((0.1, 0.1), (8.75, 0.1), (8.4, 6.35), (7.75, 7.0), (0.1, 7.0))]
        a, b = span(s, 1.7, 6.1)
        slit = cham(a, eye, b, eye + 0.52)
        y.slab(f"screen{s}", screen(0, 0, lift + (0.02 if s > 0 else 0)), (1, 0, 0), UP, outline, thick, slab if s < 0 else plate, 0.12, warp=0.04, holes=[slit])
        hood(y, f"screen_hood{s}", screen(s * 3.9, eye + 0.62, lift + thick - 0.03), OUT, 4.9, iron, 0.6, 0.3)
        y.flat(f"screen_lip{s}", [screen(s * 1.6, eye - 0.12, lift + thick + 0.07), screen(s * 6.2, eye - 0.12, lift + thick + 0.07)], tuple(UP), steel, w=0.3, t=0.16)
        y.bolts(f"screen_bolts{s}", [screen(s * x, up, lift + thick) for x, up in ((8.05, 0.65), (7.75, 5.9), (4.6, 0.65), (4.9, 6.4))], tuple(OUT), dark, 0.29, 0.2)
        for x in (3.0, 6.9):
            y.flat(f"screen_foot{s}{x}", [screen(s * x, 1.2, lift - 0.08), screen(s * x, -0.05, lift - 0.08), (s * x, 4.02, 6.85), (s * x, 3.5, 7.26)], (1, 0, 0), dark, w=0.8, t=0.18)
            y.flat(f"screen_hook{s}{x}", [screen(s * x, 5.4, lift + thick + 0.09), screen(s * x, 6.9, lift + thick + 0.09), (s * x, 9.78, 1.15), (s * x, 9.78, -0.5)], (1, 0, 0), steel, w=0.8, t=0.18)
            y.bolts(f"screen_hook_bolts{s}{x}", [(s * x, 9.87, z) for z in (-0.05, 0.65)] + [screen(s * x, 5.8, lift + thick + 0.18)], (0, 1, 0), dark, 0.24, 0.16)
    y.flat("screen_seam", [screen(0, 0.15, lift + thick + 0.1), screen(0, 6.95, lift + thick + 0.1)], (1, 0, 0), iron, w=1.0, t=0.2)
    y.bolts("seam_bolts", [screen(0, up, lift + thick + 0.2) for up in (0.7, 2.65, 4.6, 6.4)], tuple(OUT), dark, 0.26, 0.18)
    # The doors' plates lean in as the posts do.
    for s in SIDES:
        v = V((-s * 0.075, 1, 0)).normalized()
        u = V((0, 0, -s))
        x = SIDE_X + 0.42
        flip = lambda pts: [(-z * s, h) for z, h in pts][::1 if s < 0 else -1]
        hole = flip([(-1.6, 3.55), (2.0, 3.55), (2.0, 4.05), (-1.6, 4.05)])
        y.slab(f"window{s}", (s * x, 3.0, 0), u, v, flip([(-4.1, 0.0), (4.9, 0.0), (5.3, 0.45), (5.2, 1.1), (1.55, 4.8), (0.9, 5.15), (-4.1, 5.15)]), 0.4, slab if s < 0 else plate, 0.12, warp=0.04, holes=[hole])
        n = u.cross(v)
        on = lambda z, h, d=0.4: tuple(V((s * x, 3.0, z)) + v * h + n * d)
        hood(y, f"window_hood{s}", on(0.2, 4.15, 0.38), n, 4.1, iron, 0.42, 0.3)
        y.bolts(f"window_bolts{s}", [on(z, h) for z, h in ((-3.4, 0.55), (-3.4, 4.5), (0.6, 0.55), (4.2, 0.6))], tuple(n), dark, 0.29, 0.2)
        for z in (-2.75, 1.75):
            y.flat(f"window_iron{s}{z}", [(s * (SIDE_X + 0.16), 1.95, z), (s * (SIDE_X + 0.17), 2.95, z), (s * (x - 0.1), 3.35, z), (s * (x - 0.4), 7.4, z)], (0, 0, 1), dark, w=0.9, t=0.2)
            y.bolts(f"window_iron_bolts{s}{z}", [(s * (SIDE_X + 0.26), 2.45, z)], (s, 0, 0), steel, 0.24, 0.17)
    y.wall("back_window", "-z", -4.79, cham(-8.1, 4.6, 8.1, 7.75, 0.35), 0.28, slab, 0.09, warp=0.03, holes=[cham(a, 6.45, b, 6.9) for a, b in (span(s, 1.9, 5.7) for s in SIDES)])
    y.bolts("back_window_bolts", [(s * x, h, -5.07) for s in SIDES for x, h in ((7.4, 5.2), (7.4, 7.2), (0.9, 5.2))], (0, 0, -1), dark, 0.26, 0.1)


def bed(y, m):
    """The walls raised by three plates a side that stand on the bed's top iron, held by flat irons over its uprights, the tailgate by one across it."""
    slab, plate, steel, dark, iron = m["slab"], m["plate"], m["steel"], m["dark"], m["iron"]
    foot = BED_TOP + 0.42
    joints = (-5.15, REAR_Z + 5.05, REAR_Z - 5.05, BED_BACK + 0.15)      # over the bed's own uprights
    for s in SIDES:
        x = s * 8.96
        for i, (z0, z1, top, cut) in enumerate(((joints[1] + 0.02, -4.62, 8.1, (0, 0, 0.7, 0.3)), (joints[2] + 0.02, joints[1] - 0.02, 7.4, (0, 0, 0.3, 0.3)), (BED_BACK - 0.62, joints[2] - 0.02, 7.8, (0, 0, 0.3, 0.6)))):
            y.wall(f"wall{s}{i}", out(s), x, cham(z0, foot, z1, top, cut), 0.42, plate if i == 1 else slab, 0.12, warp=0.05)
        for i, z in enumerate(joints):
            a, b = span(s, 9.43, 9.72)
            y.block(f"wall_post{s}{i}", (a, 0.35, z - 0.5), (b, 7.15, z + 0.5), iron, 0.08)
            y.bolts(f"wall_bolts{s}{i}", [(s * 9.72, h, z) for h in (1.33, 3.1, 5.2, 6.6)], (s, 0, 0), steel, 0.28, 0.19)
    # The tailgate's reaches over the ends of the walls'.
    z = BED_BACK - 0.68
    y.wall("gate", "-z", z, cham(-9.38, 3.2, 9.38, 7.5, (0.3, 0.3, 0.7, 0.7)), 0.42, slab, 0.12, warp=0.03)
    for gx in (-6.2, 0.0, 6.2):
        y.wall(f"gate_strap{gx}", "-z", z - 0.4, cham(gx - 0.55, 3.45, gx + 0.55, 6.9, (0, 0, 0.35, 0.35)), 0.24, iron, 0.08)
        y.bolts(f"gate_bolts{gx}", [(gx, h, z - 0.64) for h in (3.95, 5.2, 6.4)], (0, 0, -1), steel, 0.28, 0.19)


def plate_skirts(y, m):
    """A plate over each rear wheel, bent out from the bed's wall and down to the hub's height, on three irons."""
    slab, steel, dark = m["slab"], m["steel"], m["dark"]
    for s in SIDES:
        rows = [(9.42, 3.02, -21.2, -10.8), (10.72, 2.72, -21.2, -10.8), (10.96, 2.3, -21.2, -10.8), (10.96, -0.5, -21.2, -10.8), (10.96, -1.6, -20.3, -11.7)]
        zs = lambda a, b: [a + (b - a) * t for t in (0, 0.25, 0.5, 0.75, 1)]
        y.rub(fk.grid(f"skirt{s}", [[(s * x, h, z) for z in zs(a, b)] for x, h, a, b in rows], slab, 0.36, outward=(s * 9.4, -2.0, REAR_Z)), 0.12)
        for z in (-20.0, REAR_Z, -12.0):
            y.flat(f"skirt_iron{s}{z}", [(s * 9.5, 3.7, z), (s * 9.55, 3.14, z), (s * 10.8, 2.84, z), (s * 11.06, 2.35, z), (s * 11.06, 0.6, z)], (0, 0, 1), steel, w=0.85, t=0.2)
            y.bolts(f"skirt_bolts{s}{z}", [(s * 11.16, h, z) for h in (1.0, 1.95)], (s, 0, 0), dark, 0.26, 0.18)
