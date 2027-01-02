"""The Geep's skin: what its plates are of and painted with, and the tub: heavy sheet on angle iron, a quarter before and a quarter behind each entry and a
plate lapped over both under it, an iron rim round all of it, over the entries an angle iron rubbed bright by whoever climbs in; the bulkhead and the cowl.
"""
import math

from common import formkit as fk
from common.blendkit import tiled_material
from kits.yardkit import cham
from vehicles.geep import form as gf
from vehicles.geep import fits
from vehicles.geep import top
from vehicles.geep.form import ARCH, BACK_Z, COWL_Z, FLOOR_Y, RIM_Y, SIDE_X, TOE_X, TOE_Y, arched, out
from vehicles.geep.front import BOLTS_X, BOLTS_Z, PATCH_BOLTS
from mathutils import Vector, noise

# What the four painted parts wear: a paint (below), how many units one tile of it covers, its tint. BARE is the same car without its red and its green.
PAINT = {
    "tub": ("scraped", 11, (0.50, 0.245, 0.178)),
    "bonnet": ("scraped", 12, (0.44, 0.435, 0.29)),
    "left": ("scraped", 14, (0.335, 0.253, 0.163)),
    "right": ("plain", 22, (0.28, 0.267, 0.248)),
}
BARE = {"tub": ("plain", 20, (0.262, 0.2395, 0.2195)), "bonnet": ("pale", 18, (0.50, 0.515, 0.53))}
# Its picture and the picture of its bumps: whole above its middle and scraped to the iron below; bleached; the iron itself.
PAINTS = {
    "scraped": ("Scratch_C_13.dds", "Scratch_C_13_n.dds"),
    "pale": ("BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_45_n.dds"),
    "plain": ("Scratch_C_45.dds", "Scratch_C_45_n.dds"),
}
NAMES = {"tub": "Tub", "bonnet": "Bonnet", "left": "Ochre", "right": "Sheet"}
# The tint that turns a scraped paint's picture into the iron under it.
IRON = (0.225, 0.21, 0.197)

# The line of the tub's rim from the cowl back (z, y): down to the entry, along it, up to the height of the load.
RIM = ((2.75, 2.2), (1.3, 0.66), (-4.4, 0.66), (-5.8, 1.96), (-6.6, RIM_Y + 0.06), (BACK_Z - 0.2, RIM_Y + 0.06))


def paint(bare=False):
    return PAINT | (BARE if bare else {})


def materials(bare=False):
    """Near-black iron for the frame, duller steel, timber, hide and cloth as the Puma's smith has them; and the four paints."""
    black = ("wall02.dds", "wall02_n.dds")
    mat = lambda name, pair, tile, tint, rough=0.8, metal=0.3: tiled_material(name, pair[0], tile, pair[1], rough=rough, metal=metal, tint=tint)
    made = {
        "iron": mat("Iron", black, 17, (1.0, 0.98, 0.97), 0.75, 0.4),
        "steel": mat("Dull", ("basicGate.dds", "basicGate_n.dds"), 20, (0.44, 0.39, 0.375), 0.6, 0.5),
        "burnt": mat("Burnt", ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds"), 7, (0.20, 0.17, 0.152), 0.85, 0.2),
        "pit": tiled_material("Pit", "wall02.dds", 9, None, rough=1.0, tint=(0.19, 0.175, 0.16)),
        "works": mat("Works", ("RefineryStem_Panel_DIF_HI.dds", "RefineryStem_Panel_NML_HI.dds"), 11, (0.62, 0.59, 0.56)),
        "timber": mat("Timber", ("OldTimber_DIF.dds", "OldTimber_NML.dds"), 15, (0.77, 0.73, 0.65), 0.9, 0.0),
        "hide": mat("Hide", ("Leatheresque_DIF.dds", "Leatheresque_NML.dds"), 11, (0.53, 0.485, 0.52), 0.9, 0.0),
        "canvas": mat("Cloth", ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"), 14, (0.55, 0.53, 0.48), 0.95, 0.0),
        "cord": tiled_material("Cord", "rope.png", 3, own=True, rough=0.95, tint=(0.37, 0.35, 0.34)),
        "glass": tiled_material("Lamp", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.58, 0.53, 0.42)),
    }
    for part, (kind, tile, tint) in paint(bare).items():
        made[part] = mat(NAMES[part], PAINTS[kind], tile, tint, 0.85, 0.15)
        made[part]["scraped"] = kind == "scraped"
    # The same in more or less light: what the sun doesn't reach may be paler than the fender. The tail lamp's red is the dirt's.
    for name, of, light in (("dark", "iron", 0.72), ("plate", "right", 1.43), ("slab", "right", 1.06), ("crate", "timber", 0.97), ("tilt", "canvas", 0.72),
        ("strap", "canvas", 0.58), ("tail", "glass", 0.8)):
        made[name] = gf.lit(made[of], light)
    made["steel"]["band"] = (0.03, 0.97)      # moss along its foot
    return made


# --- the dirt -------------------------------------------------------------------------------------------------------------------------------

# Rust comes through the bleached sheet round its bolts and at the fender's corners.
_spots = [((-x, 2.4, z), 0.95, 1.5) for x in BOLTS_X for z in BOLTS_Z] + [((x, 4.0, z), 0.7, 1.0) for x, z in PATCH_BOLTS] + [((-7.6, 0.1, 11.1), 1.5, 2.0),
    ((-4.5, 1.2, 10.8), 1.0, 2.0), ((-7.6, 1.6, 5.2), 1.3, 2.5)]
_spots += [((x, top.ROOF_Y + 0.5, z), 0.9, 1.0) for x, z in top.PATCH_BOLTS] + [(at, 0.75, 1.6) for at in fits.RUSTY]
_dust = fk.stain(fk.grime(-7.0, 4.0, dark=0.74, patch=0.2, size=8.0), spots=_spots, patches=0.14, size=4.5, colour=(0.74, 0.57, 0.45), only={"Sheet", "Dull"},
                 seed=2.0)
_ramp = lambda v, a, b: min(1.0, max(0.0, (v - a) / (b - a)))


def _rim(z):
    """How high the tub's rim is at z."""
    for (za, ya), (zb, yb) in zip(RIM, RIM[1:]):
        if zb <= z <= za:
            return ya + (yb - ya) * (za - z) / (za - zb)
    return 3.4 if z > 0 else RIM_Y


def _rubbed(p, name):
    """How much of a scraped paint is gone at a game point, 0 to 1: along the tub's foot, under the rims and where one climbs in, on the lid's folds and before
    its hinges, on the fender's edges and round its bolts; in patches."""
    x, h, z = p
    if h > 10.1:                    # the hardtop: its roof's edges, its walls' foot
        gone = max(0.6 * _ramp(abs(x), 5.6, 6.3), 0.7 * _ramp(z, 3.3, 4.1), 0.5 * _ramp(z, -6.5, -7.1))
    elif h > 3.3 and z < 2.5:
        gone = 0.7 * _ramp(h, 4.3, 3.4)
    elif name == "Tub":
        gone = max(0.9 * _ramp(h, -1.4, -2.6), 0.6 * _ramp(_rim(z) - h, 0.7, 0.1) if abs(x) > 5.5 or z < BACK_Z else 0.0)
    elif name == "Bonnet" and abs(x) < 5:
        gone = max(0.8 * _ramp(abs(x), 3.6, 4.4), 0.9 * _ramp(z, 8.9, 10.0), 0.7 * _ramp(z, 5.2, 4.6))
    elif name == "Bonnet":          # the plate behind the tools
        gone = max(0.9 * _ramp(h, -1.3, -2.3), 0.5 * _ramp(h, 0.1, 0.5))
    else:
        bolt = min(math.hypot(x - a, z - b) for a in BOLTS_X for b in BOLTS_Z)
        gone = max(0.6 * _ramp(bolt, 0.6, 0.2), 0.7 * _ramp(x, 7.3, 7.6), 0.8 * _ramp(z, 10.5, 11.1), 0.7 * _ramp(z, 4.9, 4.2))
    patch = 0.5 + 0.9 * noise.noise(Vector((p[0] / 2.6, p[1] / 2.6 + 9, p[2] / 2.6)))
    return min(1.0, max(0.0, gone * (0.55 + 0.9 * patch)))


def dirt(bare=False):
    """The dirt on everything, as the Puma's: darker toward the ground, rust in patches on the bleached paint and the steel; and the iron coming through the red
    and the green."""
    table = {NAMES[part]: tint for part, (kind, _, tint) in paint(bare).items() if kind == "scraped"}

    def fn(p, name):
        base = _dust(p, name)
        if name == "Lamp" and p[2] < 0:
            return tuple(b * c for b, c in zip(base, (1.0, 0.48, 0.42)))
        k = _rubbed(p, name) if name in table else 0.0
        return tuple(b * (1 + (i / t - 1) * k) for b, i, t in zip(base, IRON, table[name])) if k else base
    return fn


# --- the tub --------------------------------------------------------------------------------------------------------------------------------

def tub(y, m):
    """The open tub round the seat and the load."""
    red, iron, steel, dark = m["tub"], m["iron"], m["steel"], m["dark"]
    inner = SIDE_X - 0.36
    worn = lambda low=-2.6, v=0.94: {"edge": steel, "shade": (0.93, 1.0), "shift": y.scraped(red, low, v)}
    for s in (-1, 1):
        y.wall(f"quarter_front{s}", out(s), s * inner, [(3.42, -2.6), (COWL_Z + 0.02, -1.1), (COWL_Z + 0.02, 3.2), (2.9, 3.2), (2.6, 2.9), (2.6, 2.05), (1.35, 0.62),
               (0.6, 0.5), (0.6, -2.6)], 0.36, red, 0.1,
               warp=0.05, cuts=1.2, **worn())
        arch = arched(ARCH + 0.12, 6, 136, 7)
        y.wall(f"quarter_back{s}", out(s), s * inner, [(-3.3, 0.5), (-3.3, -2.6), *arch, (BACK_Z - 0.02, RIM_Y - 0.05), (-6.62, RIM_Y - 0.05), (-5.82, 1.86),
               (-4.45, 0.55)], 0.36, red, 0.1, warp=0.05, cuts=1.2, **worn())
        # The plate under the entry, lapped over both: one that was made for it, and on the right one put in later.
        plate = [(1.95, -2.3), (1.95, 1.0), (1.45, 0.55), (-4.5, 0.55), (-4.5, -0.35), (-4.25, -0.85), (-3.92, -1.5), (-3.68, -2.3)] if s > 0 else [(1.6, -2.3),
            (1.6, 0.55), (-4.35, 0.55), (-4.35, -0.55), (-3.95, -1.45), (-3.7, -2.3)]
        y.wall(f"entry_plate{s}", out(s), s * (SIDE_X + 0.01), plate, 0.3, red if s > 0 else m["bonnet"], 0.1, warp=0.06, cuts=1.2,
               dents=[(-0.6, -1.2, 2.2, -0.16)] if s > 0 else [(0.2, -1.3, 1.8, -0.14)],
               **(worn(-2.3, 0.9) if s > 0 else {"edge": steel, "shade": (1.25, 1.25), "shift": (0.55, 0.3)}))
        x = s * (SIDE_X + 0.31)
        y.bolts(f"lap_bolts{s}", [(x, h, z) for h, z in ((-1.9, 1.3), (-0.95, 1.3), (-0.3, 1.3), (-1.95, -3.3), (-1.2, -3.6), (-0.35, -4.1))], (s, 0, 0), dark, 0.2,
                0.14)
        y.beam(f"sill{s}", [(s * (SIDE_X - 0.1), -2.62, 3.3), (s * (SIDE_X - 0.1), -2.62, -3.62)], (0.72, 0.5, 0.3), iron, 0.09)
        y.beam(f"rim{s}", [(s * (SIDE_X - 0.1), h, z) for z, h in RIM], (0.72, 0.52, 0.42), iron, 0.1, worn=0.5)
        angle = [(s * a, b) for a, b in ((0, 0), (0, -0.66), (-0.18, -0.66), (-0.18, -0.2), (-1.1, -0.2), (-1.1, 0))]
        y.beam(f"entry_iron{s}", [(s * (SIDE_X + 0.52), 1.06, 0.95), (s * (SIDE_X + 0.52), 1.06, -4.2)], angle, steel, 0.07, worn=0.75, shade=(0.68, 0.72))
        y.bolts(f"entry_bolts{s}", [(s * (SIDE_X + 0.52), 0.72, z) for z in (0.55, -3.8)], (s, 0, 0), dark, 0.17, 0.12)
        y.beam(f"arch_iron{s}", [(s * (SIDE_X + 0.05), h, z) for z, h in arched(ARCH + 0.03, 7, 135, 7)], (0.18, 0.72), iron, 0.05, up=(1, 0, 0))
        for z, top, way in ((0.95, 0.5, -1), (-3.3, 0.5, 1), (-6.9, 2.6, -1)):
            y.iron(f"post{s}{z}", [(s * (inner - 0.01), FLOOR_Y - 0.1 if z > -5 else gf.WELL_TOP, z), (s * (inner - 0.01), top, z)], (-s, 0, 0), (0, 0, way), iron,
                   w=0.62, t=0.14)
        y.iron(f"corner{s}", [(s * (SIDE_X + 0.15), -0.42, BACK_Z - (0.37 if s > 0 else 0.66)), (s * (SIDE_X + 0.15), RIM_Y - 0.2,
               BACK_Z - (0.37 if s > 0 else 0.66))], (-s, 0, 0), (0, 0, 1), iron, w=0.85, t=0.16, bevel=0.05)
        y.bolts(f"corner_bolts{s}", [(s * (SIDE_X + 0.15), h, BACK_Z + (0.05 if s > 0 else -0.2)) for h in (0.1, 2.2)], (s, 0, 0), steel, 0.18, 0.12)
    # The back: two plates, the right one over the left, drawn in below where the wheels are.
    y.wall("back_left", "-z", BACK_Z + 0.05, [(-0.5, -2.55), (4.95, -2.55), (4.95, -0.6), (SIDE_X - 0.06, -0.3), (SIDE_X - 0.06, RIM_Y - 0.05),
           (-0.5, RIM_Y - 0.05)], 0.3, red, 0.09, warp=0.05, cuts=1.3, **worn())
    y.wall("back_right", "-z", BACK_Z - 0.26, [(-SIDE_X + 0.06, -0.3), (-4.95, -0.6), (-4.95, -2.55), (0.15, -2.55), (0.15, RIM_Y - 0.05),
           (-SIDE_X + 0.06, RIM_Y - 0.05)], 0.3, red, 0.09, warp=0.05, cuts=1.3, **worn())
    y.bolts("back_bolts", [(-0.22, h, BACK_Z - 0.56) for h in (-2.0, -0.4, 1.9)], (0, 0, -1), dark, 0.2, 0.14)
    y.beam("rim_back", [(SIDE_X + 0.2, RIM_Y + 0.07, BACK_Z - 0.28), (-SIDE_X - 0.2, RIM_Y + 0.07, BACK_Z - 0.28)], (0.74, 0.54, 0.42), iron, 0.1, worn=0.5)
    gf.wells(y, m["plate"])
    cowl(y, m)


def cowl(y, m):
    """The bulkhead behind the engine with the box for the toes let into it, and on it the cowl, its edge toward the driver an iron bar with the saddle of the
    steering column; before it the bar the bonnet's hinges are on."""
    red, iron, steel, half = m["tub"], m["iron"], m["steel"], SIDE_X - 0.2
    y.wall("bulkhead", "+z", COWL_Z - 0.3, [(-half, -1.15), (-half + 0.95, -2.5), (-TOE_X, -2.5), (-TOE_X, TOE_Y), (TOE_X, TOE_Y), (TOE_X, -2.5),
           (half - 0.95, -2.5), (half, -1.15), (half, 3.1), (-half, 3.1)], 0.3, red, 0.08,
           warp=0.03, cuts=1.2, edge=steel, shade=(0.93, 1.0), shift=y.scraped(red, -2.6))
    for s in (-1, 1):
        corner = ((half - 1.0, -2.55, COWL_Z - 0.02), (half + 0.02, -1.1, COWL_Z - 0.02), (half + 0.02, -2.55, 3.42))
        y.wedge(f"corner_plate{s}", [(s * (x - d * 0.12), h + d * 0.08, z - d * 0.14) for d in (0, 1) for x, h, z in corner], red, 0)
    y.wall("cowl", "+y", 3.18, cham(-SIDE_X - 0.1, 2.62, SIDE_X + 0.1, COWL_Z + 0.1, (0.1, 0.1, 0.3, 0.3)), 0.32, red, 0.1, warp=0.04, cuts=1.4, edge=steel,
           shade=(0.93, 1.0), shift=(0.3, 0.42))
    y.beam("rim_cowl", [(-SIDE_X - 0.2, 3.22, 2.55), (SIDE_X + 0.2, 3.22, 2.55)], (0.6, 0.66, 0.4), iron, 0.1, worn=0.5)
    y.bolts("cowl_bolts", [(s * x, 3.5, z) for s in (-1, 1) for x, z in ((5.6, 3.15), (5.6, 4.1))], (0, 1, 0), m["dark"], 0.2, 0.13)
    y.beam("hinge_bar", [(-4.35, 3.58, COWL_Z - 0.1), (4.35, 3.58, COWL_Z - 0.1)], (0.45, 0.4, 0.3), iron, 0.07)
    y.wedge("column_saddle", [(sx * x, h, z) for sx in (-1, 1) for x, h, z in ((0.55, 3.0, 2.2), (0.55, 3.0, 2.6), (0.55, 3.45, 2.2), (0.36, 3.86, 2.3),
            (0.36, 3.86, 2.75), (0.55, 3.5, 2.75))], m["dark"], 0.07)
    y.bolts("saddle_bolts", [(s * 0.72, 3.5, 2.6) for s in (-1, 1)], (0, 1, 0), steel, 0.14, 0.12)
