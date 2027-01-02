"""The Hog's armour: scrap, fitted plates, heavy plates."""
import math

from common import formkit as fk
from kits.yardkit import cham
from vehicles.hog.form import CAB_BACK, COWL_Z, GRILLE_Z
from vehicles.hog.gears import track_link
from vehicles.hog.plates import Yard


def build_armour(m, tier):
    """The armour of tier, over the stock body and outside of both running gears: scrap_plates, fitted_plates or heavy_plates."""
    parts = []
    {"scrap": scrap_plates, "plates": fitted_plates, "heavy": heavy_plates}[tier](Yard(parts.append, {"scrap": 61, "plates": 62, "heavy": 63}[tier]), m)
    return parts


def scrap_plates(y, m):
    """The scrap plates: what lay about over what is hit first, with gaps everywhere: a strip of old track and a rusty sheet hung from the brow before the
    slats, a bar bent round each front wheel with the end of a tank hanging from the left one and boards from the right one, an odd sheet leaned on
    each door, one before the driver."""
    g, c = GRILLE_Z, COWL_Z
    y.pipe("track_rod", [(0.3, 9.15, g + 1.55), (5.7, 9.05, g + 1.55)], 0.24, m["black"], sides=6)
    for x in (0.7, 5.3):
        y.beam(f"track_hook{x}", [(x, 9.0, g + 1.55), (x, 9.9, g + 1.2)], (0.5, 0.3), m["steel"], 0.06, up=(0, 0, 1))
    for i in range(5):
        turn, at = 0.05 * (-1) ** i, (3.0 + 0.1 * (i % 2), 8.35 - 1.42 * i, g + 1.35 + 0.05 * (i % 2))
        track_link(y, m, f"old_link{i}", lambda x, h, z, at=at, t=turn: (at[0] + x * math.cos(t), at[1] - z + x * math.sin(t), at[2] + h))
    lean = math.radians(-7)
    y.slab("sheet_nose", (-3.0, 4.9, g + 1.25), (math.cos(lean), math.sin(lean), 0), (-math.sin(lean), math.cos(lean), 0), cham(-2.75, -3.3, 2.75, 3.4, (0.9, 0.3, 0.3, 1.5)), 0.42, m["rust"], warp=0.12,
           dents=[(0.6, -1.0, 3.0, 0.5)])
    for x, h in ((-5.0, 8.6), (-1.0, 8.2)):
        y.beam(f"sheet_hook{x}", [(x, h - 1.0, g + 1.82), (x, h + 1.3, g + 1.75)], (0.6, 0.24), m["black"], 0.06, up=(0, 0, 1))
        y.bolts(f"sheet_bolt{x}", [(x, h - 0.6, g + 1.95)], (0, 0, 1), m["steel"], 0.34)
    # The bars, clear of the turned wheels and over either gear's mudguards, from the sill to the nose's frame.
    for side in (-1, 1):
        y.pipe(f"bar{side}", [(side * 11.4, 0.9, c + 0.6), (side * 13.4, 2.3, 17.2), (side * 14.3, 2.6, 21.0), (side * 14.3, 2.6, 25.6), (side * 12.6, 2.3, 28.6), (side * 7.1, 1.4, 30.5)], 0.36, m["black"], bend=2.2,
               sides=7, steps=3)
    y.turned("tank_end", (14.15, -1.7, 23.0), (1, 0.03, 0), [(0, 3.75), (0.18, 3.8), (0.4, 3.5), (0.62, 2.5), (0.72, 1.2)], m["rust"], 20)
    y.turned("tank_spout", (14.8, -1.7, 23.0), (1, 0.03, 0), [(0, 0.75), (0.3, 0.75), (0.32, 0.5)], m["black"], 8)
    for z, h in ((21.0, 1.0), (25.0, 1.0)):
        y.beam(f"tank_strap{z}", [(14.65, 2.75, z), (14.72, h - 1.0, z + (23.0 - z) * 0.2)], (0.7, 0.2), m["black"], 0.05, up=(1, 0, 0))
        y.bolts(f"tank_bolt{z}", [(14.78, h - 0.6, z + (23.0 - z) * 0.17)], (1, 0, 0), m["steel"], 0.32)
    for i, (za, zb, h0, h1) in enumerate(((19.5, 21.6, -3.9, 2.0), (21.7, 23.9, -4.7, 1.7), (24.0, 26.2, -4.2, 2.1))):
        y.block(f"tyre_board{i}", (-14.75, h0, za), (-14.2, h1, zb), m["timber"], 0.1, worn=0.25, shade=(0.7, 1.0))
    for h, tilt in ((0.7, 0.1), (-2.9, -0.15)):
        y.beam(f"tyre_batten{h}", [(-14.86, h - tilt, 19.3), (-14.86, h + tilt, 26.5)], (0.26, 0.85), m["black"], 0.06, up=(0, 1, 0))
        y.bolts(f"tyre_bolts{h}", [(-14.98, h + tilt * (z - 22.9) / 3.6, z) for z in (20.5, 22.8, 25.1)], (-1, 0, 0), m["steel"], 0.32)
    for z in (20.6, 25.0):
        y.beam(f"tyre_hook{z}", [(-14.98, 0.6, z), (-14.86, 2.7, z), (-14.3, 3.05, z)], (0.6, 0.2), m["steel"], 0.05, up=(-0.7, 0.7, 0))
    # The doors' sheets, leaned in over the riders' shoulders: a piece of a bonnet, a piece of a wavy roof.
    lean = lambda side, x, h, z, up, out=0.0: (side * (x - 0.2 * up + out), h + up + 0.2 * out, z)
    x, h = 13.45, 8.0
    y.slab("door_sheet", (-x, h, 0), (0, 0, 1), (0.2, 1, 0), cham(4.0, 0, 11.8, 6.1, (0.3, 0.3, 1.6, 0.5)), 0.42, m["skin"], warp=0.12, dents=[(11.8, 6.1, 3.4, -0.5)], edge=m["steel"])
    for z in (5.2, 10.4):
        y.beam(f"door_iron{z}", [lean(-1, x, h, z, -0.9, -0.15), lean(-1, x, h, z, 3.8, -0.15)], (0.6, 0.3), m["black"], 0.06, up=(-1, 0.2, 0))
        y.bolts(f"door_bolt{z}", [lean(-1, x, h, z, 1.0, 0.42)], (-1, 0.2, 0), m["black"], 0.36)
    x, h, n = 12.95, 8.2, 36
    rows = []
    for up in (0.0, 1.3, 2.6, 3.9, 5.2):
        rows.append([lean(1, x, h, 2.4 + 7.8 * i / n + 0.05 * up, up * (1 + (0.05 * math.sin(i * 0.9) + (0.12 if 8 < i < 17 else 0.0) if up > 5 else 0.0)), 0.24 * math.sin(math.tau * i / 6) + 0.05 * up * (i / n) ** 3)
                     for i in range(n + 1)])
    y.tone(fk.grid("roof_sheet", rows, m["steel"], 0.12, outward=(0, h, 6.0)), shade=(0.9, 0.9))
    for up in (0.9, 4.0):
        y.beam(f"roof_batten{up}", [lean(1, x, h, 2.6, up, 0.36), lean(1, x, h, 10.0, up, 0.42)], (0.25, 0.7), m["black"], 0.06)
        y.bolts(f"roof_bolts{up}", [lean(1, x, h, z, up, 0.5) for z in (3.9, 8.8)], (1, 0.2, 0), m["steel"], 0.32)
    for z in (3.9, 8.8):
        y.beam(f"roof_iron{z}", [lean(1, x, h, z, -1.0, -0.4), lean(1, x, h, z, 4.4, -0.4)], (0.6, 0.3), m["black"], 0.06, up=(1, 0.2, 0))
    y.slab("sheet_driver", (-4.9, 10.1, c + 0.85), (1, 0.05, 0), (-0.05, 1, 0), cham(-3.1, 0, 3.0, 4.2, (0, 0, 0.5, 1.3)), 0.42, m["iron"], warp=0.1, dents=[(3.0, 4.2, 2.6, -0.5)])
    y.bolts("sheet_driver_bolts", [(x, 10.9, c + 1.25) for x in (-7.0, -2.7)], (0, 0, 1), m["steel"], 0.34)


def fitted_plates(y, m):
    """The armour plates: one set cut to fit, in the bonnet's paint: a slotted plate before the slats, a shutter of louvres over the engine's open side,
    plates that close the lower half of the cab's openings all round, skirts over the front wheels and the tracks' upper runs."""
    g, c, paint, bare = GRILLE_Z, COWL_Z, m["skin"], m["steel"]
    y.wall("nose", "+z", g + 1.25, cham(-6.9, -0.3, 6.9, 9.35, (1.9, 1.9, 0.4, 0.4)), 0.5, paint, warp=0.03, holes=[cham(-5.2, h, 5.2, h + 0.8, 0.3) for h in (1.5, 3.45, 5.4, 7.35)], edge=bare)
    corners = [(sx * 6.1, h) for sx in (-1, 1) for h in (2.6, 8.7)]
    for x, h in corners:
        y.block(f"nose_foot{x}{h}", (x - 0.45, h - 0.45, g + 0.3), (x + 0.45, h + 0.45, g + 1.3), m["black"], 0.08)
    y.bolts("nose_bolts", [(x, h, g + 1.75) for x, h in corners], (0, 0, 1), m["black"], 0.44, 0.3)
    # The shutter, hung on the bay's rail.
    y.wall("shutter", "+x", 6.75, cham(20.0, 0.3, 29.4, 7.7, 0.6), 0.5, paint, holes=[cham(21.1, 1.3, 28.3, 6.7, 0.35)], edge=bare)
    for i in range(5):
        h = 1.35 + 1.08 * i
        y.wedge(f"shutter_louvre{i}", [(px, h + dy, z) for z in (21.0, 28.4) for px, dy in ((6.55, 0.95), (6.55, 1.25), (7.45, 0.0), (7.45, 0.3))], bare, 0.06)
    for z in (21.6, 27.8):
        y.block(f"shutter_hinge{z}", (6.2, 7.2, z - 0.7), (7.45, 7.75, z + 0.7), m["black"], 0.1)
    y.pipe("shutter_grip", [(7.2, 0.8, 23.8), (7.7, 0.8, 23.8), (7.7, 0.8, 25.6), (7.2, 0.8, 25.6)], 0.16, m["black"], bend=0.3, sides=6, steps=2)
    # The cab: before its front, over the doors' edges.
    for tag, x0, x1, cut in (("left", 0.2, 10.3, (0, 0, 0.9, 0)), ("right", -8.2, 0.0, (0, 0, 0, 0.9))):
        y.wall(f"front_{tag}", "+z", c + 1.2, cham(x0, 10.25, x1, 14.1, cut), 0.45, paint, warp=0.04, edge=bare)
        y.bolts(f"front_bolts_{tag}", [(x, 11.2, c + 1.65) for x in (x0 + 1.1, x1 - 1.1)], (0, 0, 1), m["black"], 0.38)
    for x in (-6.6, -1.0, 1.4, 9.0):
        y.block(f"front_foot{x}", (x - 0.4, 10.0, c + 0.75), (x + 0.4, 12.4, c + 1.25), m["black"], 0.08)
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        for tag, z0, z1, cut in (("door", 4.2, 12.8, (0, 0, 0, 0)), ("quarter", -0.55, 4.05, (0, 0, 0, 1.6))):
            y.wall(f"side_{tag}{side}", out, side * 10.42, cham(z0, 9.3, z1, 14.1, cut), 0.42, paint, warp=0.04, edge=bare)
            y.bolts(f"side_bolts{tag}{side}", [(side * 10.84, 13.0, z) for z in ((z0 + 1.2, z1 - 1.2) if tag == "door" else (z1 - 1.1,))], (side, 0, 0), m["black"], 0.36)
        y.beam(f"side_lip{side}", [(side * 10.63, 14.15, 4.25), (side * 10.63, 14.15, 12.75)], (0.75, 0.4, 0.3), bare, 0.08)
        # The front wheel's skirt on two arms over the mudguard, clear of the turned wheel; three over the track, hung from the deck's edge.
        y.wall(f"wheel_skirt{side}", out, side * 14.15, [(18.6, -0.9), (20.0, -2.9), (26.2, -2.9), (27.8, -0.9), (27.4, 1.5), (26.4, 2.4), (19.8, 2.4), (18.6, 1.6)], 0.4, paint, warp=0.04, edge=bare)
        for tag, path in (("fore", [(side * 7.1, 1.6, 30.4), (side * 11.4, 2.2, 28.2), (side * 14.2, 2.0, 26.0)]), ("aft", [(side * 11.4, 1.0, c + 0.5), (side * 12.4, 2.0, 17.0), (side * 14.2, 2.0, 20.2)])):
            y.beam(f"skirt_arm{side}{tag}", path, (0.4, 0.8, 0.2), m["black"], 0.08)
        y.bolts(f"skirt_bolts{side}", [(side * 14.55, 1.75, z) for z in (20.4, 25.8)], (side, 0, 0), m["black"], 0.36)
        for i, (z0, z1) in enumerate(((-29.6, -21.2), (-20.9, -12.5), (-12.2, -3.6))):
            cut = (1.4 if i == 0 else 0.4, 1.4 if i == 2 else 0.4, 0.3, 0.3)
            y.wall(f"track_skirt{side}{i}", out, side * 14.15, cham(z0, -2.6, z1, 0.9, cut), 0.4, paint, warp=0.05, edge=bare)
        hangers(y, m, side, (-25.2, -20.2, -11.2, -7.3), 14.55)


def hangers(y, m, side, zs, face):
    """The irons a side's track skirts hang from, off the deck's edge between its pockets and rings, bolted through the skirts' outer face."""
    for z in zs:
        y.beam(f"hanger{side}{z}", [(side * 12.0, 0.75, z), (side * 14.2, 0.2, z)], (0.8, 0.55, 0.2), m["black"], 0.08)
    y.bolts(f"hanger_bolts{side}", [(side * face, 0.2, z) for z in zs], (side, 0, 0), m["black"], 0.4, 0.28)


def heavy_plates(y, m):
    """The heavy plating: the Hog closed up in slabs that stand off it and make it a size larger: a second skin like a plough before the slats, slabs down
    the bonnet's shoulders and its sides (the left with a hatch), the air bottle boxed in, the cab shut but for slits, a steel lid with a hatch strapped
    down over its canvas, skirts over wheels and tracks. The steps stay free."""
    g, c, iron, bare, black = GRILLE_Z, COWL_Z, m["slab"], m["steel"], m["black"]
    slot = lambda x0, x1: [cham(x0, h, x1, h + 0.85, 0.3) for h in (1.7, 3.8, 5.9, 8.0)]
    long = math.hypot(7.7, 1.5)
    y.slab("nose_left", (0, 0, g + 3.7), (7.7, 0, -1.5), (0, 1, 0), cham(0, -0.2, long, 10.3, (0, 1.8, 0.6, 0)), 0.8, iron, 0.2, warp=0.05, holes=slot(1.4, 6.4))
    y.slab("nose_right", (-7.7, 0, g + 2.2), (7.7, 0, 1.5), (0, 1, 0), cham(0, -0.2, long, 10.3, (1.8, 0, 0, 0.6)), 0.8, iron, 0.2, warp=0.05, holes=slot(long - 6.4, long - 1.4))
    y.beam("nose_ridge", [(0, -0.3, g + 4.55), (0, 10.5, g + 4.55)], (1.3, 0.8, 0.5), bare, 0.2, up=(0, 0, 1))
    for side in (-1, 1):
        for h in (0.8, 9.3):
            y.block(f"nose_foot{side}{h}", (side * 6.2 - 0.6, h - 0.5, g + 0.35), (side * 6.2 + 0.6, h + 0.5, g + 2.5), black, 0.12)
        y.bolts(f"nose_bolts{side}", [(side * 7.0, h, g + 3.13) for h in (2.4, 5.0, 9.4)], (side * 0.19, 0, 0.98), bare, 0.42, 0.3)
    slope = -0.45 / 14.2
    # The bonnet's shoulders and flanks.
    y.slab("shoulder_left", (7.95, 9.1, 16.4), (-3.4, 2.35, 0), (0, slope, 1), cham(0, 0, 4.1, 13.4, (0, 0.5, 0.5, 0)), 0.7, iron, 0.2, warp=0.05)
    y.slab("shoulder_right", (-4.55, 11.45, 16.4), (-3.4, -2.35, 0), (0, slope, 1), cham(0, 0, 4.1, 13.4, (0.5, 0, 0, 0.5)), 0.7, iron, 0.2, warp=0.05)
    for side in (-1, 1):
        y.bolts(f"shoulder_bolts{side}", [(side * 6.65, 10.75 + slope * (z - 16.4), z) for z in (17.6, 23.0, 28.4)], (side * 0.57, 0.82, 0), bare, 0.42, 0.3)
    y.wall("flank_left", "+x", 7.3, cham(20.8, 0.8, 30.9, 8.3, (0.3, 0.6, 0.6, 0.3)), 0.7, iron, 0.2, warp=0.05)
    y.wall("flank_hatch", "+x", 8.0, cham(22.6, 2.0, 28.0, 6.8, 0.9), 0.4, bare, 0.14)
    for z in (23.6, 27.0):
        y.block(f"flank_hinge{z}", (7.95, 6.5, z - 0.5), (8.55, 7.4, z + 0.5), black, 0.12)
    y.pipe("flank_grip", [(8.4, 3.0, 24.5), (8.9, 3.0, 24.5), (8.9, 3.0, 26.1), (8.4, 3.0, 26.1)], 0.17, black, bend=0.3, sides=6, steps=2)
    y.wall("flank_right", "-x", -7.7, cham(20.9, 1.9, 30.9, 8.3, (0.3, 0.6, 0.6, 0.3)), 0.65, iron, 0.2, warp=0.05, dents=[(26.0, 5.0, 3.6, -0.4)])
    y.bolts("flank_bolts", [(-8.35, h, z) for h, z in ((3.0, 22.0), (3.0, 29.8), (7.2, 22.0), (7.2, 29.8))], (-1, 0, 0), bare, 0.42, 0.3)
    y.bolts("flank_bolts_left", [(8.0, h, z) for h, z in ((1.9, 21.6), (1.9, 29.9), (7.4, 21.6), (7.4, 29.9))], (1, 0, 0), bare, 0.42, 0.3)
    # The bottle's box, over the mudguard.
    y.wall("box_side", "+x", 11.75, [(c + 0.9, -0.5), (17.6, -0.5), (20.4, 1.3), (20.4, 7.2), (19.6, 7.9), (c + 0.9, 7.9)], 0.6, bare, 0.18, warp=0.05)
    y.slab("box_front", (7.8, 0, 21.05), (4.4, 0, -0.75), (0, 1, 0), cham(0, 1.9, 4.45, 7.6, (0, 0, 0.6, 0.3)), 0.55, iron, 0.16)
    y.bolts("box_bolts", [(12.35, h, z) for h, z in ((1.0, 16.0), (6.8, 16.0), (6.4, 19.4))], (1, 0, 0), black, 0.42, 0.3)
    # The cab's front, its slits hooded.
    zf = c + 2.0
    slits = ((-7.5, -3.3), (3.2, 7.4))
    y.wall("front", "+z", zf, cham(-8.2, 10.3, 11.0, 16.2, (0.4, 0.4, 0.2, 0.2)), 0.65, iron, 0.2, warp=0.04, holes=[cham(a, 14.1, b, 15.0, 0.2) for a, b in slits])
    for a, b in slits:
        y.wedge(f"slit_hood{a}", [(x, h, z) for x in (a - 0.5, b + 0.5) for h, z in ((15.15, zf + 0.6), (15.85, zf + 0.6), (15.15, zf + 1.4), (15.4, zf + 1.4))], bare, 0.1)
    y.bolts("front_bolts", [(x, h, zf + 0.65) for x, h in ((-7.2, 11.3), (-0.6, 11.3), (0.9, 11.3), (10.0, 11.3), (9.6, 15.3), (0.0, 15.3))], (0, 0, 1), bare, 0.42, 0.3)
    for x in (-6.4, 0.2, 8.4):
        y.block(f"front_foot{x}", (x - 0.7, 9.5, c + 1.5), (x + 0.7, 10.8, zf + 0.1), black, 0.12)
    y.slab("front_corner", (11.05, 0, 16.5), (2.05, 0, -2.45), (0, 1, 0), cham(0, 10.6, 3.2, 16.2, (0.3, 0.3, 0.5, 0.5)), 0.6, iron, 0.18)
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        low, high = (13.0, 12.35) if side > 0 else (13.8, 12.55)
        # A side's slabs: the door's lower one, the upper one with its slit, the one behind them.
        y.wall(f"door_low{side}", out, side * low, cham(4.25, 1.9, 12.95, 10.2, (0.9, 0.9, 0.4, 0.4)), 0.6, iron, 0.2, warp=0.05, dents=[(8.0, 5.0, 3.6, -0.35)] if side < 0 else ())
        y.wall(f"door_high{side}", out, side * high, cham(4.25, 10.4, 12.95, 16.8, (0, 0, 0.9, 0.4)), 0.6, iron, 0.2, warp=0.04, holes=[cham(6.4, 14.1, 10.6, 15.0, 0.2)])
        y.wedge(f"door_hood{side}", [(side * x, h, z) for z in (5.9, 11.1) for x, h in ((high + 0.55, 15.15), (high + 0.55, 15.9), (high + 1.4, 15.15), (high + 1.4, 15.45))], bare, 0.1)
        y.wall(f"quarter{side}", out, side * 13.1, cham(CAB_BACK + 0.1, 1.9, 4.05, 16.8, (0.9, 0, 0.4, 0.9)), 0.6, bare if side > 0 else iron, 0.2, warp=0.05)
        y.bolts(f"door_bolts{side}", [(side * (low + 0.6), h, z) for h, z in ((3.2, 5.6), (3.2, 11.6), (9.0, 5.6), (9.0, 11.6))], (side, 0, 0), bare, 0.42, 0.3)
        y.bolts(f"high_bolts{side}", [(side * (high + 0.6), h, z) for h, z in ((11.5, 5.5), (11.5, 11.7))], (side, 0, 0), bare, 0.42, 0.3)
        y.bolts(f"quarter_bolts{side}", [(side * 13.7, h, z) for h, z in ((3.2, -0.6), (9.4, -0.6), (15.4, -0.4), (3.2, 2.9), (15.4, 2.9))], (side, 0, 0), black, 0.42, 0.3)
        for h, z in ((3.0, -1.2), (10.4, -1.2), (15.6, -1.2), (15.8, 12.6), (3.4, 12.4)):
            y.block(f"side_foot{side}{h}{z}", (min(side * 11.3, side * (low if z > 5 else 13.15)), h - 0.5, z - 0.5), (max(side * 11.3, side * ((high if h > 10 else low) if z > 5 else 13.15)), h + 0.5, z + 0.5), black, 0.12)
        # The lid's straps, round the canvas to the slabs under it.
        for z in (5.0, 12.6):
            y.beam(f"lid_strap{side}{z}", [(side * (9.2 if side > 0 else 8.0), 22.35, z), (side * 10.6, 22.0, z), (side * 13.0, 20.4, z), (side * 13.75, 18.6, z), (side * (high + 0.75), 16.2, z)], (0.3, 0.9, 0.2), black, 0.06, up=(0, 0, 1))
        # The skirts: over the front wheel, closed on top and round its front, and in three lengths over the track.
        y.wall(f"wheel_skirt{side}", out, side * 14.15, [(17.4, -2.4), (18.8, -4.3), (27.0, -4.3), (29.3, -1.6), (28.7, 1.6), (27.4, 2.6), (18.6, 2.6), (17.4, 1.4)], 0.65, iron, 0.2, warp=0.05)
        y.turned(f"hub_cover{side}", (side * 14.75, -1.0, 23.0), (side, 0, 0), [(0, 2.2), (0.25, 2.2), (0.4, 1.95), (0.4, 1.0)], bare, 12)
        y.bolts(f"hub_bolts{side}", [(side * 15.13, -1.0 + math.sin(math.tau * k / 5) * 1.5, 23.0 + math.cos(math.tau * k / 5) * 1.5) for k in range(5)], (side, 0, 0), black, 0.3)
        y.wall(f"wheel_top{side}", "+y", 2.05, cham(min(side * 8.6, side * 14.2), 21.7 if side > 0 else 18.8, max(side * 8.6, side * 14.2), 27.4, 0.0), 0.5, bare if side > 0 else iron, 0.16, warp=0.05)
        a, b = (side * 8.4, g + 0.2), (side * 14.35, 28.9)
        if side < 0:
            a, b = b, a
        y.slab(f"wheel_nose{side}", (a[0], -0.8, a[1]), (b[0] - a[0], 0, b[1] - a[1]), (0, 1, 0), cham(0, 0, math.dist(a, b), 3.4, 0.3), 0.6, iron, 0.18)
        for tag, path in (("fore", [(side * 7.1, 1.4, 30.3), (side * 9.0, 1.6, 29.4)]), ("aft", [(side * 11.4, 1.0, c + 0.5), (side * 13.0, 1.6, 17.0), (side * 14.2, 1.6, 18.8)])):
            y.beam(f"skirt_arm{side}{tag}", path, (0.6, 0.9, 0.2), black, 0.1)
        for i, (z0, z1, mat) in enumerate(((-30.4, -21.0, iron), (-20.8, -11.6, bare if side < 0 else iron), (-11.4, -1.0, iron))):
            cut = (2.0 if i == 0 else 0.3, 2.2 if i == 2 else 0.3, 0.6, 0.6)
            y.wall(f"track_skirt{side}{i}", out, side * 14.15, cham(z0, -4.6, z1, 0.9, cut), 0.6, mat, 0.2, warp=0.06)
        for z in (-20.9, -11.5):
            y.block(f"skirt_joint{side}{z}", (min(side * 14.7, side * 14.95), -3.9, z - 0.55), (max(side * 14.7, side * 14.95), 0.5, z + 0.55), black, 0.08)
        hangers(y, m, side, (-24.9, -19.8, -7.3, -3.6), 14.75)
    # The lid, on three battens over the canvas.
    for z in (4.9, 9.0, 13.1):
        y.beam(f"lid_batten{z}", [(-8.4, 21.7, z), (9.7, 21.7, z)], (0.8, 0.6, 0.2), black, 0.1)
    y.wall("lid_left", "+y", 21.95, cham(0.55, 4.0, 10.0, 14.0, (0.2, 1.2, 1.2, 0.2)), 0.55, iron, 0.18, warp=0.05)
    y.wall("lid_right", "+y", 21.95, cham(-8.7, 4.0, 0.3, 14.0, (1.2, 0.2, 0.2, 1.2)), 0.55, iron, 0.18, warp=0.05)
    y.turned("hatch", (-4.3, 22.5, 9.2), (0, 1, 0), [(0, 2.7), (0.35, 2.7), (0.6, 2.4), (0.75, 1.2)], bare, 14)
    y.block("hatch_hinge", (-5.2, 22.4, 11.5), (-3.4, 23.1, 12.6), black, 0.12)
    y.pipe("hatch_grip", [(-5.0, 23.0, 7.9), (-5.0, 23.6, 7.9), (-3.6, 23.6, 7.9), (-3.6, 23.0, 7.9)], 0.17, black, bend=0.3, sides=6, steps=2)
    y.bolts("lid_bolts", [(x, 22.5, z) for x, z in ((1.8, 5.2), (8.8, 5.2), (1.8, 12.8), (8.8, 12.8), (-7.5, 5.2), (-7.5, 12.8))], (0, 1, 0), bare, 0.42, 0.3)
