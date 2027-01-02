"""The Puma's body: a small pickup a smith made after one that had worn out, of what a smithy has. A frame of angle iron carries heavy plates cut by
hand and hammered flat, each lapped over the next and bolted down: the wings and the bonnet with its raised box, three slats between two deep lamps, a
ram beam below, two doors, a roof of two plates; the bed's sides are boards between irons. The measures and what lies under the plates are form.py's.
"""
import math

from common import formkit as fk
from common.blendkit import tiled_material
from kits.yardkit import cham, Yard
from vehicles.puma import form as pf
from vehicles.puma.form import (ARCH, BED_BACK, BED_FLOOR, BED_FRONT, BED_TOP, BELT_Y, CAB_BACK, COWL_Z, FRONT_Z, HUB_Y, LAMP, NOSE_Z, REAR_X, REAR_Z, ROOF_FRONT, ROOF_Y,
                                SIDE_X, SILL_Y, WELL_X, WHEEL_WIDTH, out, span)


def materials():
    """The smithy's: near-black iron for the frame, duller steel, one old bleached paint, one ochre, timber and hide."""
    black = ("wall02.dds", "wall02_n.dds")
    pale, scratched = ("BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_45_n.dds"), ("Scratch_C_13.dds", "Scratch_C_13_n.dds")
    mat = lambda name, pair, tile, tint, rough=0.8, metal=0.3: tiled_material(name, pair[0], tile, pair[1], rough=rough, metal=metal, tint=tint)
    made = {
        "iron": mat("Iron", black, 17, (1.0, 0.98, 0.97), 0.75, 0.4),
        "dark": mat("Dark", black, 13, (0.72, 0.70, 0.69)),
        "steel": mat("Dull", ("basicGate.dds", "basicGate_n.dds"), 20, (0.44, 0.39, 0.375), 0.6, 0.5),
        "slab": mat("Slab", ("Scratch_C_45.dds", "Scratch_C_45_n.dds"), 20, (0.262, 0.2395, 0.2195), 0.75, 0.4),
        "plate": mat("Plate", ("Scratch_C_45.dds", "Scratch_C_45_n.dds"), 22, (0.35, 0.335, 0.315), 0.75, 0.4),
        "skin": mat("Skin", pale, 18, (0.50, 0.515, 0.53), 0.75, 0.2),
        "ochre": mat("Ochre", scratched, 14, (0.385, 0.30, 0.215), 0.85, 0.1),
        "rust": mat("OldIron", ("BoneLoop_DIF.dds", "Corrosion_C_12_n.dds"), 21, (0.98, 0.97, 0.93), 0.85, 0.2),
        "dash": mat("Dash", black, 11, (0.85, 0.83, 0.82)),
        "burnt": mat("Burnt", ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds"), 7, (0.20, 0.17, 0.152), 0.85, 0.2),
        "pit": tiled_material("Pit", "wall02.dds", 9, None, rough=1.0, tint=(0.19, 0.175, 0.16)),
        "works": mat("Works", ("RefineryStem_Panel_DIF_HI.dds", "RefineryStem_Panel_NML_HI.dds"), 11, (0.62, 0.59, 0.56)),
        "timber": mat("Timber", ("OldTimber_DIF.dds", "OldTimber_NML.dds"), 15, (0.70, 0.67, 0.60), 0.9, 0.0),
        "hide": mat("Hide", ("Leatheresque_DIF.dds", "Leatheresque_NML.dds"), 11, (0.53, 0.485, 0.52), 0.9, 0.0),
        "glass": tiled_material("Lamp", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.58, 0.53, 0.42)),
        # The kits': the load's own wood, sacks and blankets, the straps, the rope.
        "crate": mat("Crate", ("OldTimber_DIF.dds", "OldTimber_NML.dds"), 15, (0.88, 0.77, 0.65), 0.9, 0.0),
        "canvas": mat("Canvas", ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"), 14, (0.50, 0.49, 0.46), 0.95, 0.0),
        "strap": mat("Strap", ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"), 5, (0.30, 0.27, 0.25), 0.9, 0.0),
        "cord": tiled_material("Cord", "rope.png", 3, own=True, rough=0.95, tint=(0.47, 0.475, 0.50)),
    }
    made["steel"]["band"] = (0.03, 0.97)      # moss along its foot
    return made


# The dirt on everything: darker toward the ground, rust in patches on the pale plates and the steel.
dirt = fk.stain(fk.grime(-7.0, 4.0, dark=0.74, patch=0.2, size=8.0), patches=0.12, size=6.5, colour=(0.80, 0.68, 0.58), only={"Skin", "Dull"}, seed=2.0)


def build_body(m):
    """The body's parts. What lies under the plates and the cab's inside have random streams of their own, so that a change there leaves every stain
    outside where it is."""
    parts = []
    low = Yard(parts.append, 3)
    pf.under(low, m)
    pf.bay(low, m)
    pf.floor(low, m)
    pf.inside(Yard(parts.append, 6, start=63), m)
    y = Yard(parts.append, 6, start=128)
    wings(y, m)
    bonnet(y, m)
    face(y, m)
    cab(y, m)
    doors(y, m)
    bed(y, m)
    tail(y, m)
    return parts


def wings(y, m):
    """The sides over the front wheels: a heavy plate each, its arch cut in straight cuts with a flat iron bent round it, hung from a rail along the
    bonnet and an angle iron up the nose's corner."""
    top = lambda z: BELT_Y - 0.55 - pf.drop(z)
    for side in (-1, 1):
        x = side * SIDE_X
        dents = [(17.7, 0.4, 2.6, -0.42), (8.2, 1.6, 2.4, -0.3)] if side > 0 else [(16.9, 2.2, 3.0, -0.45)]
        y.wall(f"wing{side}", out(side), side * (SIDE_X - 0.55), pf.arched(COWL_Z - 0.35, NOSE_Z - 0.3, top, FRONT_Z, r=ARCH + 0.1, steps=6, cut=0.9), 0.5, m["skin"] if side > 0 else m["plate"], 0.12, dents=dents,
               warp=0.1, edge=m["steel"] if side > 0 else None)
        r = ARCH + 0.05
        ring = [math.radians(180 * i / 6) for i in range(7)]
        path = [(side * (SIDE_X - 0.1), SILL_Y, FRONT_Z + r)] + [(side * (SIDE_X - 0.1), HUB_Y + r * math.sin(a), FRONT_Z + r * math.cos(a)) for a in ring[1:-1]] + [(side * (SIDE_X - 0.1), SILL_Y, FRONT_Z - r)]
        y.beam(f"arch_iron{side}", path, (0.24, 0.85), m["iron"], 0.06, up=(1, 0, 0))
        y.beam(f"rail{side}", [(x - side * 0.12, BELT_Y - 0.36, COWL_Z - 0.5), (x - side * 0.12, BELT_Y - 0.36 - 0.4, NOSE_Z - 0.1)], (0.62, 0.62, 0.2), m["iron"], 0.09)
        y.iron(f"nose_iron{side}", [(side * (SIDE_X + 0.12), -2.6, NOSE_Z + 0.02), (side * (SIDE_X + 0.12), 2.75, NOSE_Z + 0.02)], (0, 0, -1), (-side, 0, 0), m["iron"], w=1.05, t=0.24, bevel=0.06)
        y.bolts(f"nose_bolts{side}", [(side * (SIDE_X + 0.12), h, NOSE_Z - 0.6) for h in (-1.9, 0.2, 2.1)], (side, 0, 0), m["steel"], 0.27, 0.2)
        y.bolts(f"wing_bolts{side}", [(side * (SIDE_X - 0.05), 2.45 - pf.drop(z), z) for z in (7.4, 10.0, 14.2)], (side, 0, 0), m["dark"], 0.27, 0.2)


def bonnet(y, m):
    """The bonnet: two plates across the whole front, the front one lapped over the other and bolted; on them a low box over the engine under a lid,
    with a grate in it for the heat."""
    slope = -0.4 / (NOSE_Z - COWL_Z)
    at = lambda z: BELT_Y + 0.02 + slope * (z - COWL_Z)
    lie = lambda name, z0, z1, lift, outline, mat, **k: y.slab(name, (0, at(z0) + lift, z0), (0, slope, 1), (1, 0, 0), outline, 0.32, m[mat], 0.1, cuts=2.4, **k)
    lie("bonnet_back", 6.7, 13.3, -0.26, cham(0, -SIDE_X - 0.12, 6.6, SIDE_X + 0.12, 0), "plate", warp=0.09, dents=[(3.0, -6.4, 2.6, -0.32)])
    lie("bonnet_front", 12.3, 19.15, 0.0, cham(0, -SIDE_X - 0.16, 6.85, SIDE_X + 0.16, (0, 0.55, 0.55, 0)), "skin", warp=0.1, dents=[(4.6, 6.2, 3.0, -0.55), (2.0, -7.4, 2.2, -0.3)], edge=m["steel"])
    y.bolts("lap_bolts", [(x, at(12.85) + 0.3, 12.85) for x in (-8.2, -5.0, 5.0, 8.2)], (0, 1, -slope), m["dark"], 0.3, 0.2)
    y.bolts("nose_down", [(x, at(18.5) + 0.3, 18.5) for x in (-7.9, 7.9)], (0, 1, -slope), m["dark"], 0.3, 0.2)
    # The box.
    y.wedge("box", [(sx * x, at(z) + h, z) for sx in (-1, 1) for x, h, z in ((3.45, -0.1, 7.2), (3.45, -0.1, 17.1), (3.35, 0.6, 7.3), (3.35, 0.6, 16.8))], m["iron"], 0.1)
    lie("lid", 7.1, 17.0, 0.55, cham(0, -3.7, 9.9, 3.7, (0.2, 0.7, 0.7, 0.2)), "slab", warp=0.05, holes=[cham(1.9, -2.0, 7.0, 2.0, 0.15)])
    y.block("grate_pit", (-2.1, at(14) + 0.52, 8.9), (2.1, at(14) + 0.62, 14.2), m["pit"], 0)
    y.wall("grate_frame", "+y", at(11.5) + 0.8, cham(-2.35, 8.7, 2.35, 14.4, 0.25), 0.4, m["iron"], 0.1, holes=[cham(-1.8, 9.25, 1.8, 13.85, 0.1)])
    for i in range(6):
        z = 9.7 + 0.74 * i
        y.beam(f"grate{i}", [(-1.95, at(11.5) + 1.02, z), (1.95, at(11.5) + 1.02, z)], (0.24, 0.5), m["steel"], 0.05)
    y.bolts("grate_bolts", [(sx * 2.06, at(11.5) + 1.2, z) for sx in (-1, 1) for z in (9.05, 14.05)], (0, 1, 0), m["dark"], 0.2, 0.12)
    y.bolts("lid_bolts", [(sx * 3.1, at(z) + 0.86, z) for sx in (-1, 1) for z in (7.8, 15.9)], (0, 1, -slope), m["dark"], 0.3, 0.22)
    y.wedge("cowl", [(sx * 8.96, h, z) for sx in (-1, 1) for h, z in ((3.2, 6.05), (3.95, 6.1), (3.95, 6.85), (3.7, 7.15), (3.2, 7.15))], m["iron"], 0.12)


def face(y, m):
    """The nose: a thick frame with cut corners, three slats across it either side of a post, the middle one beaten in, a deep lamp at each end; a ram
    beam below in two shoes, a towing plate on it."""
    z = NOSE_Z
    y.wall("frame", "+z", z - 0.55, cham(-9.0, -1.5, 9.0, 3.05, (1.1, 1.1, 0.35, 0.35)), 1.0, m["iron"], 0.2, holes=[cham(-8.2, -0.78, 8.2, 2.36, (0.6, 0.6, 0, 0))])
    y.block("radiator", (-8.3, -0.9, z - 0.95), (8.3, 2.5, z - 0.7), m["works"], 0)
    lx, ly, lz = LAMP
    for side in (-1, 1):
        x = side * lx
        hole = [(x + 1.2 * math.cos(math.tau * i / 12), ly + 1.2 * math.sin(math.tau * i / 12)) for i in range(12)]
        x0, x1 = span(side, 5.3, 8.3)
        y.wall(f"lamp_plate{side}", "+z", z - 0.42, cham(x0, -0.85, x1, 2.42, 0), 0.4, m["steel"], 0.09, holes=[hole])
        y.turned(f"bucket{side}", (x, ly, z - 0.75), (0, 0, 1), [(0, 0.4), (0.15, 0.95), (0.7, 1.16), (1.42, 1.22), (1.42, 0.98), (1.15, 0.94)], m["dark"], 14)
        y.turned(f"lamp{side}", (x, ly, lz - 0.2), (0, 0, 1), [(0, 0.96), (0.1, 0.9), (0.19, 0.5)], m["glass"], 14)
        for dh in (-0.42, 0.0, 0.42):
            w = math.sqrt(1.12 ** 2 - dh ** 2)
            y.pipe(f"lamp_guard{side}{dh}", [(x - w, ly + dh, z + 0.6), (x - w * 0.8, ly + dh, z + 0.86), (x + w * 0.8, ly + dh, z + 0.86), (x + w, ly + dh, z + 0.6)], 0.09, m["dark"], sides=4, steps=1, bend=0.1)
        for i, (mat, dents) in enumerate((("iron", ()), ("steel", ((side * 2.6, 0.4, 2.2, -0.5),) if side > 0 else ()), ("iron", ()))):
            xa, xb = span(side, 0.2, 5.45)
            y.slab(f"slat{side}{i}", (0, -0.68 + 1.04 * i, z - 0.02), (1, 0, 0), (0, 1, -0.42), cham(xa, 0, xb, 0.98, 0), 0.34, m[mat], 0.09, warp=0.06, dents=dents)
            y.bolts(f"slat_bolts{side}{i}", [(side * 4.9, -0.2 + 1.04 * i, z + 0.16)], (0, 0.39, 0.92), m["dark"], 0.22, 0.16)
    y.beam("post", [(0, -0.9, z + 0.3), (0, 2.5, z + 0.3)], (0.8, 0.42, 0.25), m["iron"], 0.1, up=(0, 0, 1))
    y.beam("ram", [(-9.65, -2.1, z + 0.12), (-7.6, -1.98, z + 0.68), (7.6, -1.98, z + 0.68), (9.65, -2.1, z + 0.12)], (1.35, 1.7, 0.5), m["iron"], 0.2)
    for side in (-1, 1):
        x = side * pf.RAIL_X
        y.block(f"shoe{side}", (x - 0.65, -3.0, z - 1.3), (x + 0.65, -1.2, z + 0.4), m["dark"], 0.12)
        y.wall(f"shoe_strap{side}", "+z", z + 1.3, cham(x - 0.7, -2.95, x + 0.7, -1.05, 0.3), 0.26, m["steel"], 0.08)
        y.bolts(f"shoe_bolts{side}", [(x, h, z + 1.56) for h in (-2.5, -1.5)], (0, 0, 1), m["dark"], 0.28, 0.2)
    y.wall("tow_plate", "+z", z + 1.3, cham(-1.5, -3.1, 1.5, -1.1, 0.55), 0.42, m["dark"], 0.12, holes=[cham(-0.75, -2.6, 0.75, -2.05, 0.18)])


def cab(y, m):
    """The cab's frame: a sill beam each side, posts of angle iron up to an iron frame under the roof, held in the corners by gussets; two plates for
    the roof, lapped along its middle, and two behind the seats with the window between them. No glass."""
    b, c = CAB_BACK, COWL_Z
    for side in (-1, 1):
        y.beam(f"sill{side}", [(side * (SIDE_X - 0.05), SILL_Y + 0.02, b - 0.4), (side * (SIDE_X - 0.05), SILL_Y + 0.02, c - 0.1)], (0.9, 0.8, 0.25), m["iron"], 0.11)
        for tag, za, zb in (("a", c - 1.05, c - 0.2), ("b", b + 0.05, b + 0.7)):
            x0, x1 = span(side, SIDE_X - 1.3, SIDE_X - 0.6)
            y.block(f"jamb_{tag}{side}", (x0, SILL_Y, za), (x1, BELT_Y - 0.15, zb), m["dark"], 0.07)
        foot, head = (side * 8.95, BELT_Y + 0.1, c - 0.28), (side * 8.5, ROOF_Y - 0.28, ROOF_FRONT + 0.42)
        y.iron(f"a_post{side}", [foot, head], (-side, 0, 0), (0, -0.72, -0.69), m["iron"], w=0.92, t=0.24, bevel=0.06)
        y.iron(f"b_post{side}", [(side * 8.95, BELT_Y - 0.6, b - 0.05), (side * 8.6, ROOF_Y - 0.2, b - 0.05)], (-side, 0, 0), (0, 0, 1), m["iron"], w=1.25, t=0.26, bevel=0.06)
        # The gussets: over the door's two upper corners and at the screen's foot.
        gx = side * 8.42
        y.wall(f"gusset_b{side}", out(side), gx, [(b + 0.1, ROOF_Y - 2.3), (b + 0.9, ROOF_Y - 2.3), (b + 2.4, ROOF_Y - 0.8), (b + 2.4, ROOF_Y - 0.3), (b + 0.1, ROOF_Y - 0.3)], 0.34, m["steel"], 0.07)
        y.bolts(f"gusset_bolts{side}", [(gx + side * 0.34, h, z) for h, z in ((ROOF_Y - 1.8, b + 0.5), (ROOF_Y - 0.7, b + 0.5), (ROOF_Y - 0.6, b + 1.9))], (side, 0, 0), m["dark"], 0.2, 0.15)
        y.wall(f"gusset_a{side}", out(side), side * 8.72, [(c - 2.5, BELT_Y + 0.05), (c - 0.2, BELT_Y + 0.05), (c - 1.55, BELT_Y + 1.45), (c - 2.2, BELT_Y + 1.1)], 0.28, m["steel"], 0.07)
        y.bolts(f"gusset_a_bolts{side}", [(side * 9.0, BELT_Y + 0.45, c - z) for z in (1.0, 2.0)], (side, 0, 0), m["dark"], 0.19, 0.15)
        y.beam(f"roof_side{side}", [(side * 8.45, ROOF_Y - 0.42, b), (side * 8.45, ROOF_Y - 0.42, ROOF_FRONT + 0.3)], (0.5, 0.42, 0.2), m["iron"], 0.06)
    y.beam("screen_foot", [(-8.7, BELT_Y + 0.5, c - 0.7), (8.7, BELT_Y + 0.5, c - 0.7)], (0.6, 0.45, 0.2), m["iron"], 0.08)
    y.beam("screen_head", [(-8.6, ROOF_Y - 0.42, ROOF_FRONT + 0.2), (8.6, ROOF_Y - 0.42, ROOF_FRONT + 0.2)], (0.6, 0.5, 0.2), m["iron"], 0.08)
    y.flat("screen_post", [(0, BELT_Y + 0.4, c - 0.72), (0, ROOF_Y - 0.4, ROOF_FRONT + 0.22)], (1, 0, 0), m["iron"], 0.5, 0.2)
    lie = lambda name, lift, outline, mat, **k: y.slab(name, (0, ROOF_Y - 0.2 + lift, 0), (0, 0, 1), (1, 0, 0), outline, 0.28, m[mat], 0.09, cuts=2.2, **k)
    z0, z1 = b - 0.35, ROOF_FRONT + 0.5
    lie("roof_right", 0.0, cham(z0, -8.85, z1, 0.7, (0.4, 0.5, 0, 0)), "plate", warp=0.08, dents=[(-1.8, -4.4, 2.8, -0.3)])
    lie("roof_left", 0.22, cham(z0 + 0.08, -0.5, z1 + 0.12, 8.8, (0, 0, 0.6, 0.35)), "skin", warp=0.08, dents=[(-2.0, 5.0, 2.8, -0.34)], edge=m["steel"])
    y.bolts("roof_bolts", [(0.1, ROOF_Y + 0.3, z) for z in (z0 + 0.7, -1.8, z1 - 0.6)] + [(8.1, ROOF_Y + 0.3, z) for z in (z0 + 0.8, z1 - 0.7)] + [(-8.1, ROOF_Y + 0.08, z) for z in (z0 + 0.8, z1 - 0.7)], (0, 1, 0),
            m["dark"], 0.28, 0.18)
    y.wall("back_right", "-z", b + 0.02, cham(-8.8, SILL_Y, 1.4, BELT_Y + 1.6, 0), 0.34, m["slab"], 0.09, warp=0.06)
    y.wall("back_left", "-z", b - 0.24, cham(0.4, SILL_Y, 8.8, BELT_Y + 1.45, (0, 0, 0.9, 0)), 0.34, m["steel"], 0.09, warp=0.06)
    y.wall("back_top", "-z", b + 0.02, cham(-8.6, ROOF_Y - 1.7, 8.6, ROOF_Y - 0.3, (0.3, 0.3, 0, 0)), 0.34, m["slab"], 0.09, warp=0.05)
    y.bolts("back_bolts", [(0.9, h, b - 0.58) for h in (4.6,)] + [(x, ROOF_Y - 1.0, b - 0.32) for x in (-7.8, 7.8)], (0, 0, -1), m["dark"], 0.26, 0.18)
    for x in (-3.0, 3.0):
        y.flat(f"window_iron{x}", [(x, BELT_Y + 1.1, b - 0.45), (x, ROOF_Y - 1.2, b - 0.45)], (1, 0, 0), m["iron"], 0.7, 0.2)


def doors(y, m):
    """The doors, each one plate cut by hand on two long strap hinges, a slide bolt at its back; a hide rolled over the driver's for the arm."""
    b, c = CAB_BACK, COWL_Z
    for side in (-1, 1):
        z0, z1 = b + 0.3, c - 0.65
        mat, dents = ("ochre", [(1.0, 0.8, 3.6, -0.42)]) if side > 0 else ("skin", [(2.8, -0.8, 3.2, -0.4)])
        y.wall(f"door{side}", out(side), side * (SIDE_X - 0.55), cham(z0, SILL_Y + 0.55, z1, BELT_Y + 0.02, (0.6, 0.35, 0.15, 0.35)), 0.6, m[mat], 0.13, dents=dents, warp=0.09, edge=m["steel"])
        for h in (-1.9, 1.75):
            y.wall(f"hinge{side}{h}", out(side), side * (SIDE_X + 0.03), cham(z1 - 3.6, h, z1 + 0.3, h + 0.95, (0.35, 0, 0, 0.35)), 0.26, m["iron"], 0.08)
            y.turned(f"knuckle{side}{h}", (side * (SIDE_X + 0.12), h - 0.15, z1 + 0.42), (0, 1, 0), [(0, 0.22), (0.03, 0.4), (1.22, 0.4), (1.25, 0.22)], m["steel"], 9)
            y.bolts(f"hinge_bolts{side}{h}", [(side * (SIDE_X + 0.29), h + 0.47, z1 - dz) for dz in (0.7, 2.9)], (side, 0, 0), m["steel"], 0.25, 0.18)
        x = side * (SIDE_X + 0.34)
        y.pipe(f"bolt{side}", [(x, 1.55, b - 0.48), (x, 1.55, b + 2.2)], 0.19, m["steel"], sides=6)
        y.pipe(f"bolt_grip{side}", [(x, 1.55, b + 1.6), (x + side * 0.45, 1.35, b + 1.6)], 0.16, m["steel"], sides=6)
        for z in (b - 0.2, b + 0.85, b + 2.1):
            x0, x1 = span(side, SIDE_X - 0.05, SIDE_X + 0.62)
            y.block(f"bolt_staple{side}{z}", (x0, 1.22, z - 0.17), (x1, 1.9, z + 0.17), m["dark"], 0.07)
    y.horn("arm_rest", [(-SIDE_X + 0.25, BELT_Y + 0.16, -2.7), (-SIDE_X + 0.2, BELT_Y + 0.22, 0.4), (-SIDE_X + 0.25, BELT_Y + 0.16, 3.6)], (0.44, 0.5, 0.42), m["hide"], sides=8, steps=2, hollow=True)
    for z in (-2.0, 2.9):
        y.turned(f"arm_tie{z}", (-SIDE_X + 0.23, BELT_Y + 0.16, z - 0.12), (0, 0, 1), [(0, 0.42), (0.02, 0.54), (0.24, 0.54), (0.26, 0.42)], m["dark"], 8)


def bed(y, m):
    """The bed: boards between irons for its sides, an angle iron along their tops and their feet, a plate round each wheel under a guard; a floor of
    boards with a plate let in, a tailgate of boards on three straps."""
    b0, b1 = CAB_BACK - 0.42, BED_BACK - 0.45
    foot, rows, wide = SILL_Y + 0.1, 4, 1.77
    fore, aft = REAR_Z + ARCH + 0.55, REAR_Z - ARCH - 0.55     # where the wheel's plate begins and ends
    for side in (-1, 1):
        x = side * (SIDE_X - 0.22)
        for i in range(rows):
            h = foot + wide * (i + 0.5)
            spans = [(b0, fore - 0.35), (aft + 0.35, b1 + 0.05)] if i < 3 else [(b0, b1 + 0.05)]
            for k, (za, zb) in enumerate(spans):
                y.plank(f"side{side}{i}{k}", (x + side * 0.03 * (i % 2), h + y.rng.uniform(-0.04, 0.04), za), (x + side * 0.03 * (i % 2), h + y.rng.uniform(-0.04, 0.04), zb), (0, 1, 0), wide - 0.09, 0.42, m["timber"], 0.08,
                        shade=(0.7, 1.0))
        y.wall(f"wheel_plate{side}", out(side), side * (SIDE_X - 0.36), pf.arched(aft, fore, lambda z: 2.42, REAR_Z, r=ARCH + 0.05, steps=8), 0.4, m["plate"] if side > 0 else m["slab"], 0.1, warp=0.07)
        for i, z in enumerate((-5.15, fore, aft, b1 + 0.6)):
            x0, x1 = span(side, SIDE_X + 0.0, SIDE_X + 0.24)
            y.block(f"upright{side}{i}", (x0, SILL_Y - 0.1, z - 0.48), (x1, BED_TOP + 0.05, z + 0.48), m["iron"], 0.07)
            y.bolts(f"upright_bolts{side}{i}", [(side * (SIDE_X + 0.24), foot + wide * (k + 0.5), z) for k in range(rows)], (side, 0, 0), m["steel"], 0.24, 0.17)
            x0, x1 = span(side, SIDE_X - 0.85, SIDE_X - 0.42)
            y.block(f"inside{side}{i}", (x0, BED_FLOOR - 0.1, z - 0.36), (x1, BED_TOP, z + 0.36), m["dark"], 0.07)
        y.iron(f"top_iron{side}", [(side * (SIDE_X + 0.34), BED_TOP + 0.38, b0 + 0.05), (side * (SIDE_X + 0.34), BED_TOP + 0.38, b1 - 0.1)], (-side, 0, 0), (0, -1, 0), m["iron"], w=1.05, t=0.26, bevel=0.07)
        y.beam(f"foot_iron{side}", [(side * (SIDE_X - 0.05), SILL_Y - 0.05, b0), (side * (SIDE_X - 0.05), SILL_Y - 0.05, REAR_Z + ARCH + 0.1)], (0.75, 0.6, 0.2), m["iron"], 0.09)
        y.beam(f"foot_iron_back{side}", [(side * (SIDE_X - 0.05), SILL_Y - 0.05, REAR_Z - ARCH - 0.1), (side * (SIDE_X - 0.05), SILL_Y - 0.05, b1)], (0.75, 0.6, 0.2), m["iron"], 0.09)
        for i, z in enumerate((-8.0, -13.0, -19.0)):
            y.ring(f"tie{side}{i}", (side * (SIDE_X + 0.42), BED_TOP - 0.42, z), (side, 0.25, 0), 0.42, 0.11, m["steel"], points=10)
            x0, x1 = span(side, SIDE_X, SIDE_X + 0.45)
            y.block(f"tie_eye{side}{i}", (x0, BED_TOP - 0.2, z - 0.24), (x1, BED_TOP + 0.16, z + 0.24), m["dark"], 0.06)
        x0, x1 = span(side, SIDE_X - 0.05, REAR_X + WHEEL_WIDTH / 2 + 0.32)
        y.arch(f"guard{side}", x0, x1, REAR_Z, HUB_Y, ARCH + 0.1, 6, 174, 0.32, m["skin"] if side > 0 else m["iron"], steps=7, across=2, dents=((38, x1 if side > 0 else x0, 1.8, 0.35),), edge=m["steel"] if side > 0 else None)
    pf.wells(y, m["iron"])
    # Under the boards, but not in the wheels' houses.
    e, w, f, a = SIDE_X - 0.5, WELL_X + 0.3, REAR_Z + 4.6, REAR_Z - 4.6
    y.wall("bed_under", "+y", BED_FLOOR - 0.75, [(-e, b1 + 0.1), (e, b1 + 0.1), (e, a), (w, a), (w, f), (e, f), (e, CAB_BACK - 0.36), (-e, CAB_BACK - 0.36), (-e, f), (-w, f), (-w, a), (-e, a)], 0.22, m["dark"], 0.05)
    n, half = 7, SIDE_X - 0.5
    w = 2 * half / n
    behind = Yard(y.add, 5)     # a stream of their own too
    for i in range(n):
        x, z0, z1 = -half + w * (i + 0.5), BED_FRONT + 0.05, BED_BACK - 0.05
        # The middle ones stop at the plate, the outer ones at the wheels' boxes.
        spans = [(y, z0, -9.6), (y, -14.6, z1)] if i in (3, 4) else [(y, z0, f), (behind, a, z1)] if i in (0, n - 1) else [(y, z0, z1)]
        for k, (yard, za, zb) in enumerate(spans):
            yard.plank(f"floor{i}{k}", (x, BED_FLOOR - 0.27, za), (x, BED_FLOOR - 0.27, zb), (1, 0, 0), w - 0.12, 0.5, m["timber"], 0.08, shade=(0.7, 1.0))
    # Under the bed's front corners a post each: without it one sees the ground through the gap behind the doors.
    for side in (-1, 1):
        x0, x1 = span(side, SIDE_X - 1.1, SIDE_X - 0.58)
        behind.block(f"corner{side}", (x0, SILL_Y + 0.05, CAB_BACK - 1.1), (x1, BED_FLOOR - 0.6, CAB_BACK - 0.4), m["dark"], 0.06)
    y.wall("floor_plate", "+y", BED_FLOOR - 0.35, cham(-half + 3 * w + 0.05, -14.7, -half + 5 * w - 0.05, -9.5, 0), 0.36, m["plate"], 0.07, warp=0.04)
    y.bolts("floor_bolts", [(-half + k * w, BED_FLOOR + 0.01, z) for k in (3.25, 4.75) for z in (-14.2, -10.0)], (0, 1, 0), m["dark"], 0.22, 0.07)
    y.wall("headboard", "-z", CAB_BACK - 0.34, cham(-SIDE_X + 0.5, BED_FLOOR - 0.2, SIDE_X - 0.5, BED_TOP + 0.4, (0, 0, 0.6, 0.6)), 0.3, m["iron"], 0.09, warp=0.06)
    # The tailgate.
    z = BED_BACK - 0.24
    for i in range(4):
        h = SILL_Y + 0.75 + 1.68 * (i + 0.5)
        y.plank(f"gate{i}", (-SIDE_X + 0.55, h, z - 0.03 * (i % 2)), (SIDE_X - 0.55, h + y.rng.uniform(-0.05, 0.05), z - 0.03 * (i % 2)), (0, 1, 0), 1.6, 0.42, m["timber"], 0.08, shade=(0.7, 1.0))
    for i, x in enumerate((-6.2, 0.0, 6.2)):
        y.wall(f"gate_strap{i}", "-z", z - 0.22, cham(x - 0.5, SILL_Y + 0.55, x + 0.5, BED_TOP - 0.1, (0, 0, 0.3, 0.3)), 0.24, m["iron"], 0.07)
        y.turned(f"gate_knuckle{i}", (x - 0.7, SILL_Y + 0.6, z - 0.42), (1, 0, 0), [(0, 0.22), (0.03, 0.38), (1.37, 0.38), (1.4, 0.22)], m["steel"], 9)
        y.bolts(f"gate_bolts{i}", [(x, SILL_Y + 0.75 + 1.68 * (k + 0.5), z - 0.46) for k in range(4)], (0, 0, -1), m["steel"], 0.24, 0.17)
    y.beam("gate_bar", [(-SIDE_X - 0.1, BED_TOP - 1.35, z - 0.62), (SIDE_X + 0.1, BED_TOP - 1.35, z - 0.62)], (0.34, 0.6, 0.25), m["steel"], 0.08)
    for side in (-1, 1):
        x = side * (SIDE_X - 0.1)
        y.block(f"gate_hook{side}", (x - 0.3, BED_TOP - 1.85, z - 0.95), (x + 0.3, BED_TOP - 0.9, z - 0.15), m["dark"], 0.09)
    y.turned("filler", (SIDE_X + 0.0, 1.6, -7.8), (1, 0.12, 0), [(0, 0.66), (0.18, 0.66), (0.2, 0.46), (0.38, 0.46), (0.4, 0.56), (0.7, 0.56), (0.78, 0.3)], m["dark"], 8)


def tail(y, m):
    """The back: a beam under the tailgate, a hook block with its pintle."""
    z = BED_BACK - 1.05
    y.beam("tail_beam", [(-9.2, -2.45, z), (9.2, -2.45, z)], (0.95, 1.2, 0.35), m["iron"], 0.14)
    for side in (-1, 1):
        y.block(f"tail_iron{side}", (side * pf.RAIL_X - 0.58, -3.1, z + 0.3), (side * pf.RAIL_X + 0.58, -2.0, z + 1.2), m["dark"], 0.09)
        y.bolts(f"tail_bolts{side}", [(side * pf.RAIL_X, -2.45, z - 0.47)], (0, 0, -1), m["steel"], 0.3, 0.2)
    y.block("hitch", (-0.95, -3.4, z - 0.6), (0.95, -1.8, z + 0.2), m["dark"], 0.18)
    y.pipe("pintle", [(-0.5, -2.5, z - 0.5), (-0.5, -2.6, z - 1.15), (0.5, -2.6, z - 1.15), (0.5, -2.5, z - 0.5)], 0.19, m["steel"], bend=0.3, sides=6, steps=2)
