"""Builds the Hog in Blender (headless) and writes the game meshes: a heavy half-track on the lines of the 1930s Kegresse cars, kept going with
whatever plate was at hand. A tall narrow engine house, open on its left, behind three slats under a length of girder that carries the one lamp;
a three-seat cab on four posts, a gate's plate and a piece of an ancient pod for its doors, a canvas stretched over bows for its roof (no
glass); a flat bed behind it that takes one of the attachments; a hull tub between the running gear. Its plates are made with hog_plates.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_hog.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>] [--stock]

--stock leaves out the meshes of the armour and the attachments.

Drawn as the Mule is (blendkit's tiled export). Writes madbeep_hog_body.mesh (the engine in its house is the installed one's own model), the
front wheel madbeep_hog_wheel.mesh, the running gears' body-fixed parts madbeep_hog_halftrack.mesh (front axle and mudguards, the rear track
units' frames, bogies and guards) and madbeep_hog_fulltrack.mesh (the long tracks' frames, arms and guards, a belly box), the tracks'
madbeep_hog_link.mesh, madbeep_hog_roadwheel.mesh, madbeep_hog_bogiewheel.mesh, madbeep_hog_sprocket.mesh and madbeep_hog_idler.mesh (the game
runs the belt round them), the armour's madbeep_hog_armour_scrap.mesh, madbeep_hog_armour_plates.mesh and madbeep_hog_armour_heavy.mesh, drawn
over the body with either gear, the attachments' madbeep_hog_cabin.mesh (a covered troop cabin) and madbeep_hog_guns.mesh (an open gun deck), and
madbeep_hog.material.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), its length centred on the
origin (the physics box's middle): the box is 24 by 10 by 62, the ground at rest at GROUND. The tracks run at +-TRACK_X, 4 wide, so the hull
below HULL_TOP stays within +-HULL_X. MadBeepMod's positions (Vehicles/Hog.cs) are the constants below. Blender gets (-x, z, y).
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
from hog_plates import Cloth, Yard, cham, game  # noqa: E402
from blendkit import (steering_wheel, suspension_frame, ARGS, ICON_DIR, OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled,
                      hull, icons_due, join, picture, reset, tiled_material, tube, write_tiled_materials)

GROUND = -9.0
# The front wheels: their radius and width, their hubs at rest (+-x, y, z).
WHEEL_RADIUS, WHEEL_WIDTH = 4.5, 3.0
WHEEL_X, WHEEL_Y, FRONT_Z = 10.5, -4.5, 23.0
# The tracks: their middle across, the belt's width, a link's thickness (the belt's line is its inner face) and length.
TRACK_X, TRACK_WIDTH, LINK_THICK, LINK_LENGTH = 10.5, 4.0, 0.6, 1.35
ROAD_RADIUS, BOGIE_RADIUS, SPROCKET_RADIUS, IDLER_RADIUS, TRACK_WHEEL_WIDTH = 2.4, 2.0, 3.0, 2.8, 3.0
# The hubs' height at rest of the full track's road wheels and of the half-track's smaller bogie wheels (their soles level).
ROAD_Y, BOGIE_Y = -6.0, -6.4
# The half-track's rear units: the sprocket and the idler (z, y), the two bogies' middles and their wheels (z, BOGIE_SPREAD ahead of and
# behind each middle), the belt's links.
HALF_SPROCKET, HALF_IDLER = (-3.5, -5.2), (-28.0, -5.2)
HALF_BOGIES, BOGIE_SPREAD, HALF_LINKS = (-11.0, -20.0), 2.2, 46
HALF_ROADS = tuple(z + d for z in HALF_BOGIES for d in (BOGIE_SPREAD, -BOGIE_SPREAD))
# The full track: the sprocket and the idler (z, y), the road wheels (z), the belt's links.
FULL_SPROCKET, FULL_IDLER = (26.5, -4.6), (-28.6, -5.2)
FULL_ROADS, FULL_LINKS = (17.0, 7.0, -3.0, -13.0, -23.0), 90
# The hull tub between the tracks: its half width, its bottom, the top of what must stay that narrow; narrower still under the bonnet (the
# half-track's springs stand beside it there).
HULL_X, HULL_BOTTOM, HULL_TOP, NOSE_X = 7.5, -4.6, -0.8, 4.5
# The bonnet: its top at the cowl, the slats' face, the cowl (the cab's front).
BONNET_Y, GRILLE_Z, COWL_Z = 11.0, 31.0, 14.0
# The cab: its back, its floor's top, the beltline (the windows' sills).
CAB_BACK, CAB_FLOOR, BELT_Y = -2.0, 2.0, 9.5
# The bench: the three riders across (the driver at -x), their hips along z, the cushions' top.
SEATS, SEAT_Z, SEAT_TOP = (-7.0, 0.0, 7.0), 6.6, 6.5
# The bed: its top, front and back, its half width.
BED_TOP, BED_FRONT, BED_BACK, BED_X = 2.0, -2.5, -30.5, 11.6
# The engine's place (MadBeepMod's mount): the middle of its underside, on its bearers across the chassis rails; the rails' middles across.
ENGINE, RAIL_X = (0.0, 0.0, 21.4), 5.4
# The cab's posts: their middles across, the front ones and the rear ones along.
POST_X, POST_Z, REAR_Z = 10.75, COWL_Z - 0.45, CAB_BACK + 0.75
# The headlamp's glass: MadBeepMod's light stands just ahead of it.
LAMP = (4.7, 14.7, 32.2)
# The exhaust stack before the cab's right post (-x, z), its tip's height over the cab's roof; the tip is cut back, its mouth STACK_BACK behind the
# stack.
STACK_X, STACK_Z, STACK_TOP = 9.5, 16.4, 22.5
STACK_BACK = 0.4
# The pockets for stakes along the deck's edge (z), by side.
STAKES = {1: (-5.2, -14.0, -27.4), -1: (-5.2, -13.0, -27.4)}
# The troop cabin: the riders' hips along (7.5 across), the top of its canvas and the bows under it.
CABIN_ROWS, CABIN_ROOF, CABIN_BOWS = (-8.0, -16.0, -24.0), 20.05, (-3.7, -12.4, -21.0, -29.4)
# The gun deck: its bench's riders' hips (the cab's seats across, facing back), the turrets' feet (+-x, y, z), the gunners' hips across and how far
# out their tubs reach.
DECK_SEAT_Z, TURRET, GUNNER_X, TUB_X = -6.0, (4.5, 10.3, -25.5), 9.5, 13.5


# --- the body -----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    y = Yard(parts.append, 4)
    tub(y, m)
    bonnet(y, m)
    face(y, m)
    lamp(y, m)
    cab(y, m)
    doors(y, m)
    inside(y, m)
    roof(y, m)
    bed(y, m)
    return parts


def tub(y, m):
    """The hull between the running gear: a tub from the tail to the cowl, a narrower sump box under the engine, the pan the cab and the bed
    stand on over the tracks, on heavy outriggers off the tub."""
    y.wedge("tub", [(x, h, z) for x in (-HULL_X, HULL_X) for (h, z) in ((HULL_BOTTOM, -27.5), (HULL_BOTTOM, COWL_Z - 2.0), (HULL_TOP, -30.0),
                                                                        (HULL_TOP, COWL_Z))], m["iron"], 0.35)
    y.wedge("sump", [(x, h, z) for x in (-NOSE_X, NOSE_X) for (h, z) in ((-3.6, COWL_Z - 2.5), (-3.6, 27.0), (HULL_TOP - 0.1, COWL_Z - 2.5),
                                                                         (HULL_TOP - 0.1, GRILLE_Z - 0.9))], m["black"], 0.3)
    y.block("pan", (-BED_X + 0.6, HULL_TOP + 1.0, BED_BACK + 0.4), (BED_X - 0.6, CAB_FLOOR - 0.9, COWL_Z - 0.1), m["black"], 0.1)
    for i, z in enumerate((-28.0, -19.5, -11.0, -2.5, 6.0)):
        y.block(f"outrigger{i}", (-BED_X + 0.4, HULL_TOP - 0.05, z - 0.7), (BED_X - 0.4, HULL_TOP + 1.05, z + 0.7), m["iron"], 0.2)
    for side in (-1, 1):
        y.wall(f"tub_patch{side}", "+x" if side > 0 else "-x", side * (HULL_X - 0.1), cham(2.6, -4.3, 10.4, -1.0, 0.9), 0.5, m["steel"], warp=0.1)
    # The tail: a hook block with its ring, the lamps deep in their boxes.
    y.block("hitch", (-1.6, -4.0, -31.2), (1.6, -1.1, -29.2), m["iron"], 0.35)
    y.pipe("pintle", [(-0.9, -2.5, -31.0), (-0.9, -2.7, -32.5), (0.9, -2.7, -32.5), (0.9, -2.5, -31.0)], 0.36, m["steel"], sides=6)
    for side in (-1, 1):
        y.block(f"tail_box{side}", (side * 6.2 - 1.2, -0.9, BED_BACK - 0.35), (side * 6.2 + 1.2, 1.0, BED_BACK + 0.4), m["black"], 0.2)
        y.block(f"tail{side}", (side * 6.2 - 0.7, -0.4, BED_BACK - 0.5), (side * 6.2 + 0.7, 0.4, BED_BACK), m["tail"], 0.08, worn=0.0)


def cover(y, name, side, mat, z0, z1, drop, dents=(), warp=0.05, edge=None, band=None):
    """One of the bonnet's two covers: a thick plate bent over the engine from the gap in the middle to down its side, its texture laid once over
    it. dents [(x, z, radius, depth)]; band is a material painted across it near its back end."""
    line = [(0.55, 9.5), (0.55, BONNET_Y), (2.5, BONNET_Y), (4.4, BONNET_Y), (5.7, BONNET_Y - 0.8), (7.0, BONNET_Y - 1.6), (7.0, BONNET_Y - 3.2)]
    reach = [0.0]
    for p, q in zip(line, line[1:]):
        reach.append(reach[-1] + math.dist(p, q))
    rows = []
    along = (0.0, 0.14, 0.27, 0.39, 0.52, 0.68, 0.84, 1.0)
    for j, part in enumerate(along):
        z = z0 + (z1 - z0) * part
        row = []
        for i, (x, h) in enumerate(line):
            h -= drop * part
            for dx, dz, r, depth in dents:
                t = math.hypot(x - dx, z - dz) / r
                if t < 1:
                    h -= depth * (1 - t * t) ** 2
            row.append((side * x, h + warp * math.sin(3.1 * i + 1.7 * j), z))
        rows.append(row)
    ob = y.rub(fk.grid(name, rows, mat, 0.55, outward=(side * 3.0, 0, (z0 + z1) / 2)), 0.2, shift=False, edge=edge, angle=40 if edge else 30)
    own = ob.data.attributes["uv_own"]
    if band:
        ob.data.materials.append(band)
        for p in ob.data.polygons:
            if p.material_index == 0 and along[1] < (game(p.center).z - z0) / (z1 - z0) < along[2]:
                p.material_index = len(ob.data.materials) - 1
    bare = {i for p in ob.data.polygons if edge and p.material_index == 1 for i in p.loop_indices}
    for loop in ob.data.loops:
        if loop.index in bare:
            own.data[loop.index].vector = (0.0, 0.0, 0.0)
            continue
        p = game(ob.data.vertices[loop.vertex_index].co)
        top = p.y + drop * (p.z - z0) / (z1 - z0)
        best = min(range(len(line) - 1), key=lambda i: _off(line[i], line[i + 1], (abs(p.x), top)))
        a, b = line[best], line[best + 1]
        k = max(0.0, min(1.0, ((abs(p.x) - a[0]) * (b[0] - a[0]) + (top - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2))
        own.data[loop.index].vector = (0.03 + 0.94 * (reach[best] + k * (reach[best + 1] - reach[best])) / reach[-1], 0.03 + 0.94 * (p.z - z0) / (z1 - z0), 1.0)
    return ob


def _off(a, b, p):
    """How far p is from the segment a b."""
    k = max(0.0, min(1.0, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2))
    return math.hypot(a[0] + (b[0] - a[0]) * k - p[0], a[1] + (b[1] - a[1]) * k - p[1])


def bonnet(y, m):
    """The engine's house: two chassis rails from the cowl to the nose with the two bearers the engine stands on across them, a roof of two bent
    covers strapped together over it. Its left side is open, an air bottle for the starter strapped to the cab's front behind it; on the right a
    plate the exhaust comes out through and a box of louvres. The exhaust goes back and up the cab's right post to over its roof, its tip cut back."""
    c, g = COWL_Z, GRILLE_Z
    ez = ENGINE[2]
    y.block("bay_floor", (-RAIL_X + 0.2, HULL_TOP - 0.15, c - 0.2), (RAIL_X - 0.2, HULL_TOP - 0.02, g - 1.4), m["pit"], 0)
    for side in (-1, 1):
        y.beam(f"rail{side}", [(side * RAIL_X, -0.35, c - 0.5), (side * RAIL_X, -0.35, g - 1.0)], (1.0, 1.4, 0.25), m["iron"], 0.14)
        y.bolts(f"bearer_bolts{side}", [(side * (RAIL_X + 0.5), -0.3, z) for z in (ez - 2.5, ez + 1.4)], (side, 0, 0), m["steel"], 0.36)
    for i, z in enumerate((ez - 2.5, ez + 1.4)):
        y.block(f"bearer{i}", (-RAIL_X + 0.3, -0.78, z - 0.6), (RAIL_X - 0.3, ENGINE[1], z + 0.6), m["steel"], 0.12)
    drop, back = 0.45, c + 1.7
    cover(y, "cover_right", -1, m["skin"], back, 29.9, drop, dents=((5.2, 27.6, 3.4, 0.9), (2.0, 18.2, 2.6, 0.35)), edge=m["steel"], band=m["white"])
    cover(y, "cover_left", 1, m["skin"], back + 0.1, 29.9, drop, dents=((3.4, 21.8, 3.8, 0.7),), edge=m["steel"])
    slope = -drop / (29.9 - back)
    top = lambda z: BONNET_Y + slope * (z - back)
    y.bolts("cover_bolts", [(x, top(z), z) for x, z in ((-3.9, 16.8), (-3.6, 28.7), (3.8, 16.9))], (0, 1, -slope), m["black"], 0.48, 0.32)
    patch = [(2.0, 24.4), (4.3, 23.8), (4.3, 27.8), (2.3, 27.7)]
    y.slab("cover_patch", (0, top(26.0) - 0.12, 26.0), (0, slope, 1), (1, 0, 0), [(z - 26.0, x) for x, z in patch], 0.42, m["steel"], 0.1)
    ring = patch + patch[:1]
    y.weld("cover_weld", [(x, top(z) + 0.06, z) for x, z in ring], m["steel"], 0.17)
    # Over the gap between them the bar they turn on, the radiator's filler, and two straps that hold them down.
    y.beam("ridge", [(0, top(back) + 0.05, back + 0.1), (0, top(29.6) + 0.05, 29.6)], (1.35, 0.6, 0.35), m["iron"], 0.12)
    y.turned("filler", (0, top(28.0) + 0.1, 28.0), (0, 1, 0), [(0, 1.0), (0.5, 1.0), (0.55, 1.25), (1.0, 1.25), (1.2, 0.9)], m["black"], 10)
    for z, sx in ((19.6, 1), (25.4, -1)):
        y.block(f"strap{z}", (-2.1, top(z) - 0.05, z - 0.55), (2.1, top(z) + 0.42, z + 0.55), m["iron"], 0.1)
        y.bolts(f"strap_bolts{z}", [(sx * 1.45, top(z) + 0.4, z), (-sx * 1.45, top(z) + 0.4, z)], (0, 1, 0), m["steel"], 0.34, 0.24)
    # The posts under the covers' edges and the rail between them.
    for side in (-1, 1):
        y.beam(f"bay_post{side}", [(side * 6.05, -0.6, back + 0.35), (side * 6.05, 8.5, back + 0.35)], (1.0, 0.9, 0.2), m["iron"], 0.12, up=(0, 0, 1))
        y.beam(f"bay_rail{side}", [(side * 6.1, 7.95, back + 0.1), (side * 6.1, 7.55, g - 1.2)], (0.7, 0.9, 0.2), m["iron"], 0.12)
    # The right side: the exhaust's plate, the louvre box.
    y.wall("side_back", "-x", -5.95, cham(back - 0.2, -0.7, 21.6, 8.3, 0), 0.6, m["steel"], warp=0.1)
    y.bolts("side_bolts", [(-6.6, h, z) for h, z in ((0.3, 16.4), (7.3, 16.6), (7.3, 20.4))], (-1, 0, 0), m["black"], 0.38)
    y.wall("vent", "-x", -5.9, cham(20.9, -0.6, 29.8, 8.0, 1.6), 1.25, m["iron"], bevel=0.22, holes=[cham(22.2, 0.8, 28.5, 6.6, 0.8)])
    for i, h in enumerate((0.9, 2.35, 3.8, 5.2)):
        za, sag = (22.0, 0.0) if i != 2 else (24.2, 0.55)
        y.wedge(f"louvre{i}", [(-px, h + dy - (sag if z < 26 else 0), z) for z in (za, 28.7) for px, dy in ((6.0, 0.95), (6.0, 1.35), (6.95, 0.0), (6.95, 0.42))], m["steel"], 0.08)
    y.bolts("vent_bolts", [(-7.15, h, z) for h, z in ((0.1, 27.0), (7.3, 23.2))], (-1, 0, 0), m["steel"], 0.36)
    x, z0 = -STACK_X, 18.9
    y.turned("flange", (-6.5, 4.5, z0), (-1, 0, 0), [(0, 1.5), (0.4, 1.5), (0.45, 1.05), (0.9, 1.05)], m["black"], 8)
    y.pipe("exhaust", [(-6.8, 4.5, z0), (x, 4.5, z0), (x, 4.5, STACK_Z), (x, STACK_TOP - 0.8, STACK_Z), (x, STACK_TOP, STACK_Z - STACK_BACK)], 0.78, m["burnt"], bend=1.5, sides=10)
    y.turned("exhaust_mouth", (x, STACK_TOP - 0.2, STACK_Z - STACK_BACK * 0.75), (0, 1, -STACK_BACK / 0.8), [(0, 0.6), (0.26, 0.6)], m["pit"], 10)
    y.turned("lagging", (x, 7.2, STACK_Z), (0, 1, 0), [(0, 0.78), (0.1, 1.06), (2.0, 1.12), (4.6, 1.04), (4.7, 0.78)], m["lagging"], 10)
    for h in (13.4, 18.2):
        y.turned(f"collar{h}", (x, h - 0.4, STACK_Z), (0, 1, 0), [(0, 0.78), (0.05, 1.1), (0.75, 1.1), (0.8, 0.78)], m["black"], 10)
        y.block(f"stack_arm{h}", (x - 0.85, h - 0.35, POST_Z + 0.5), (x + 0.1, h + 0.35, STACK_Z - 0.6), m["iron"], 0.1)
    # The air bottle on the left, on a shelf off the cab's front, its pipe into the bay.
    bx, bz = 9.3, c + 3.55
    y.block("bottle_shelf", (6.4, -0.75, c + 0.9), (11.3, -0.1, bz + 1.6), m["iron"], 0.15)
    y.turned("bottle", (bx, -0.1, bz), (0, 1, 0), [(0, 1.1), (0.25, 1.6), (0.8, 1.78), (5.1, 1.78), (5.7, 1.5), (6.1, 0.9), (6.3, 0.45), (6.9, 0.45)], m["rust"], 14)
    y.turned("bottle_valve", (bx, 6.6, bz), (0, 1, 0), [(0, 0.4), (0.05, 0.75), (0.5, 0.75), (0.55, 0.4)], m["steel"], 6)
    for h in (1.2, 4.1):
        y.turned(f"bottle_strap{h}", (bx, h, bz), (0, 1, 0), [(0, 1.6), (0.02, 1.96), (0.68, 1.96), (0.7, 1.6)], m["black"], 14)
        y.block(f"bottle_foot{h}", (bx - 1.0, h + 0.1, c + 0.6), (bx + 1.0, h + 0.6, bz - 1.3), m["black"], 0.08)
    y.pipe("bottle_pipe", [(bx, 6.4, bz + 0.4), (bx, 6.4, bz + 1.9), (7.4, 5.2, bz + 2.0), (6.0, 5.2, bz + 1.6)], 0.22, m["steel"], bend=0.6, sides=6)


def face(y, m):
    """The nose: a thick cut-cornered frame with three heavy slats across it like a shutter, the middle one beaten in, under a brow made of a length
    of girder that stands far out over them; a ram beam with a towing plate and a tine at each end, the left one broken off."""
    g = GRILLE_Z
    y.wall("frame", "+z", g - 1.4, cham(-7.2, -1.2, 7.2, 9.8, (1.9, 1.9, 0.5, 0.5)), 1.8, m["iron"], bevel=0.28, holes=[cham(-5.5, 0.35, 5.5, 8.9, (1.2, 1.2, 0.0, 0.0))])
    y.block("radiator", (-5.8, 0.0, g - 2.3), (5.8, 9.3, g - 1.8), m["works"], 0)
    for i, (mat, tilt, dents) in enumerate((("steel", 0.0, ()), ("iron", 0.05, ((-2.6, 1.1, 3.4, -0.75),)), ("steel", -0.03, ()))):
        y.slab(f"slat{i}", (0, 0.72 + 2.75 * i, g + 0.05), (1, tilt * 0.4, 0), (0, 1, -0.4), cham(-5.45, 0, 5.45, 2.35, 0), 0.75, m[mat], 0.16, warp=0.1, dents=dents)
        y.bolts(f"slat_bolts{i}", [(x, 2.1 + 2.75 * i + tilt * 0.4 * x, g + 0.26) for x in ((-4.7, 4.7) if i != 1 else (4.7,))], (0, 0.37, 0.93), m["black"], 0.4, 0.28)
    # The brow, on two wedges on the frame, its web stiffened over each and spliced where two lengths meet.
    by, bz = 11.0, g + 0.55
    y.girder("brow", (-8.7, by, bz), (8.3, by, bz), 3.0, 2.9, m["iron"], bevel=0.12)
    for x in (-5.0, 5.0):
        y.block(f"brow_foot{x}", (x - 1.1, 9.2, g - 0.9), (x + 1.1, 9.75, g + 1.5), m["steel"], 0.12)
        y.wedge(f"brow_web{x}", [(x + dx, h, z) for dx in (-0.3, 0.3) for h, z in ((by - 0.95, g + 0.7), (by + 0.95, g + 0.7), (by - 0.95, g + 1.95), (by + 0.95, g + 1.55))], m["iron"], 0.08)
    y.wall("splice", "+z", bz + 0.35, cham(-3.4, by - 0.72, 1.4, by + 0.72, 0.2), 0.4, m["steel"], 0.1)
    y.bolts("splice_bolts", [(x, by, bz + 0.75) for x in (-2.8, -1.5, -0.4, 0.8)], (0, 0, 1), m["black"], 0.4, 0.3)
    # The ram beam on two irons off the sump, the towing plate on it.
    y.beam("ram", [(-9.8, -2.5, g - 0.4), (-7.1, -2.3, g + 1.5), (7.1, -2.3, g + 1.5), (9.8, -2.5, g - 0.4)], (2.0, 2.7, 0.55), m["iron"], 0.22)
    for side in (-1, 1):
        y.block(f"ram_iron{side}", (side * 3.4 - 0.7, -3.2, 26.0), (side * 3.4 + 0.7, -1.5, g + 1.2), m["black"], 0.15)
    y.wall("tow_plate", "+z", g + 2.3, cham(-3.3, -4.2, 3.3, -0.5, 1.1), 0.8, m["black"], bevel=0.22, holes=[cham(-1.5, -2.8, 1.5, -1.8, 0.4)])
    # What pushes scrub and people aside of the wheels: a forged bar out of a shoe at each end, stayed off the ram and with a point welded on; the
    # left one is broken off.
    tine = ((6.7, -2.5, g + 1.9), (7.3, -2.9, g + 3.2), (8.6, -2.4, g + 4.1), (10.0, -0.9, g + 4.3))
    y.horn("tine_right", [(-px, h, z) for px, h, z in tine], (1.1, 1.05, 0.92, 0.72), m["iron"], sides=4, steps=2)
    y.horn("tine_point", [(-9.6, -1.4, g + 4.3), (-10.4, -0.3, g + 4.25), (-11.2, 1.6, g + 3.8)], (0.95, 0.8, 0.14), m["steel"], sides=4, steps=1)
    y.beam("tine_stay", [(-9.3, -1.7, g + 4.0), (-9.2, -2.0, g - 0.3)], (0.7, 0.7, 0.2), m["steel"], 0.1)
    y.horn("tine_left", tine[:3], (1.1, 1.05, 0.95), m["iron"], sides=4, steps=2, jag=0.4)
    for side in (-1, 1):
        y.block(f"shoe{side}", (min(side * 5.5, side * 8.0), -4.0, g + 1.0), (max(side * 5.5, side * 8.0), -0.75, g + 3.0), m["iron"], 0.35)
        y.bolts(f"shoe_bolts{side}", [(side * 6.75, -0.75, g + 2.0)], (0, 1, 0), m["steel"], 0.55, 0.4)


def lamp(y, m):
    """The one headlamp, in a deep bucket held in a fork on the brow, a plate over it against the sun and the sand (its glass where MadBeepMod's
    light stands)."""
    x, h, z = LAMP
    foot = 12.4
    y.block("lamp_foot", (x - 2.4, foot, z - 2.4), (x + 2.4, foot + 0.4, z - 0.6), m["steel"], 0.12)
    for side in (-1, 1):
        y.beam(f"lamp_fork{side}", [(x + side * 2.05, foot + 0.2, z - 1.5), (x + side * 2.05, h + 0.55, z - 1.5)], (0.45, 1.1, 0.3), m["iron"], 0.1, up=(0, 0, 1))
        y.bolts(f"lamp_pin{side}", [(x + side * 2.28, h, z - 1.5)], (side, 0, 0), m["steel"], 0.42, 0.3)
    y.turned("bucket", (x, h, z - 2.9), (0, 0, 1), [(0, 0.5), (0.3, 1.2), (1.5, 1.72), (2.4, 1.85), (3.05, 1.85), (3.05, 1.5), (2.6, 1.45)], m["black"], 16)
    y.turned("lamp", (x, h, z - 0.3), (0, 0, 1), [(0, 1.42), (0.12, 1.36), (0.24, 0.7)], m["glass"], 14)
    for dh in (-0.65, 0.0, 0.65):
        w = math.sqrt(1.7 ** 2 - dh ** 2)
        y.pipe(f"lamp_guard{dh}", [(x - w, h + dh, z + 0.05), (x - w * 0.8, h + dh, z + 0.45), (x + w * 0.8, h + dh, z + 0.45), (x + w, h + dh, z + 0.05)], 0.1, m["black"], sides=4, steps=1)
    y.slab("lamp_hood", (x, h + 1.8, z - 2.6), (0, -0.1, 1), (1, 0.06, 0), cham(0, -2.5, 4.3, 2.5, (0, 1.2, 1.2, 0)), 0.4, m["steel"], 0.14, warp=0.08)


def cab(y, m):
    """The cab's frame and shell: four square posts that stand on the sills and carry everything, the cowl beam bolted across the front ones, the
    roof's beams and rails held in the corners by gussets, the doors and the exhaust; a low shield on the cowl, a visor hung from the roof's front
    beam and propped out, a gap between them to look through; a back wall of lapped plates with a slit."""
    c, b, px = COWL_Z, CAB_BACK, POST_X
    y.block("cab_floor", (-10.9, CAB_FLOOR - 0.9, b + 0.4), (10.9, CAB_FLOOR, c - 0.1), m["iron"], 0.08)
    y.block("firewall", (-10.4, CAB_FLOOR - 0.5, c - 0.6), (10.4, BELT_Y, c), m["iron"], 0.1)
    y.beam("cowl", [(-11.7, 9.2, c + 0.95), (11.7, 9.2, c + 0.95)], (1.4, 1.9, 0.4), m["steel"], 0.2)
    y.bolts("cowl_bolts", [(sx * px, 9.2, c + 1.65) for sx in (-1, 1)], (0, 0, 1), m["black"], 0.55, 0.35)
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        y.beam(f"sill{side}", [(side * 11.3, 0.75, b - 0.4), (side * 11.3, 0.75, c + 0.7)], (1.5, 1.7, 0.35), m["steel"], 0.18)
        for tag, z, w in (("a", POST_Z, 1.4), ("b", REAR_Z, 1.3)):
            y.beam(f"{tag}_post{side}", [(side * px, 1.4, z), (side * px, 19.9, z)], (1.4, w, 0.25), m["iron"], 0.14, up=(0, 0, 1))
        y.beam(f"roof_rail{side}", [(side * px, 19.6, b + 0.3), (side * px, 19.6, c - 0.3)], (1.0, 1.0, 0.3), m["iron"], 0.12)
        for z, way in ((POST_Z, -1), (REAR_Z, 1)):
            corner = [(z - way * 0.65, 19.95), (z + way * 3.2, 19.95), (z + way * 3.2, 19.3), (z + way * 0.75, 16.6), (z - way * 0.65, 16.6)]
            y.wall(f"gusset{side}{way}", out, side * (px + 0.62), corner, 0.38, m["steel"], 0.1)
            y.bolts(f"gusset_bolts{side}{way}", [(side * (px + 1.0), h, z + way * dz) for h, dz in ((17.4, 0.0), (19.4, 0.0), (19.4, 2.4))], (side, 0, 0), m["black"], 0.3)
        # What one pulls oneself up by.
        y.pipe(f"grab{side}", [(side * (px + 0.6), 11.4, POST_Z), (side * (px + 1.5), 11.6, POST_Z), (side * (px + 1.5), 15.4, POST_Z), (side * (px + 0.6), 15.6, POST_Z)], 0.22, m["steel"], sides=6, steps=2)
    for z in (POST_Z, REAR_Z):
        y.beam(f"roof_beam{z}", [(-11.6, 19.6, z), (11.6, 19.6, z)], (1.1, 1.1, 0.3), m["iron"], 0.12)
    # The low shield on the cowl: a high plate before the passengers, a lower one before the driver.
    y.wall("shield_left", "+z", c + 0.4, cham(-0.9, 9.6, 9.9, 13.2, (0, 0, 1.6, 0.3)), 0.6, m["iron"], 0.14, warp=0.1, dents=[(2.4, 13.2, 3.0, -0.45)])
    y.wall("shield_right", "+z", c + 0.05, cham(-9.9, 9.6, 0.2, 11.5, (0, 0, 0.3, 0.9)), 0.55, m["steel"], 0.14, warp=0.08)
    y.bolts("shield_bolts", [(x, 10.6, c + 0.92) for x in (0.3, 8.9)] + [(-8.9, 10.5, c + 0.6)], (0, 0, 1), m["steel"], 0.36)
    # The visor, two lapped plates on straps over the beam, clear of the stack.
    lean = (0, 3.3, -1.35)
    y.slab("visor_left", (0, 16.3, c + 1.5), (1, 0, 0), lean, cham(-0.4, 0, 11.3, 3.6, (0.5, 1.5, 0, 0)), 0.5, m["skin"], warp=0.1, dents=[(11.3, 0, 3.6, 0.7)], edge=m["steel"])
    y.slab("visor_right", (0, 16.75, c + 0.95), (1, 0, 0), lean, cham(-8.0, 0, 0.9, 3.1, (0.9, 0.3, 0, 0)), 0.45, m["iron"], warp=0.08)
    for x, k in ((8.7, 0.5), (2.6, 0.5), (-5.6, 0.2)):
        y.slab(f"visor_strap{x}", (x, 17.75, c + 0.9 + k), (1, 0, 0), lean, cham(-0.55, -0.4, 0.55, 2.7, (0.25, 0.25, 0, 0)), 0.32 + (0.1 if x > 0 else 0.05), m["black"], 0.08)
        y.bolts(f"visor_bolt{x}", [(x, 18.0, c + 1.22 + k)], lean_out(lean), m["steel"], 0.3)
    y.beam("visor_prop", [(10.95, 16.9, c + 1.5), (px + 0.3, 14.4, POST_Z + 0.75)], (0.42, 0.42), m["black"], 0.08, up=(1, 0, 0))
    # The back wall, its face inside the bed's front end.
    y.wall("back_right", "-z", b + 0.45, cham(-11.0, 1.2, 2.2, 12.2, 0), 0.5, m["iron"], warp=0.05)
    y.wall("back_left", "-z", b + 0.15, cham(1.2, 1.2, 11.0, 12.0, (0, 0, 0, 1.4)), 0.5, m["steel"], warp=0.05)
    y.wall("back_top", "-z", b + 0.45, cham(-10.9, 13.7, 10.9, 19.2, 0), 0.5, m["skin"], warp=0.05)
    for side in (-1, 1):
        y.block(f"back_side{side}", (min(side * 5.4, side * 10.9), 11.8, b + 0.05), (max(side * 5.4, side * 10.9), 13.9, b + 0.5), m["iron"], 0.08)
    for h in (11.9, 13.5):
        y.block(f"slit_lip{h}", (-5.9, h, b - 0.42), (5.9, h + 0.6, b + 0.25), m["iron"], 0.12)
    y.beam("back_brace", [(-9.8, 2.0, b - 0.15), (-1.0, 11.4, b - 0.15)], (1.0, 0.45), m["steel"], 0.1, up=(0, 0, 1))
    y.bolts("back_bolts", [(1.9, h, b - 0.34) for h in (2.8, 9.0)] + [(-9.6, 14.7, b - 0.04)], (0, 0, -1), m["black"], 0.42, 0.2)


def lean_out(v):
    """What a slab lying along x and v faces."""
    k = math.hypot(v[1], v[2])
    return (0, -v[2] / k, v[1] / k)


def doors(y, m):
    """The doors, hung from the front posts, and the plates behind them they shut against: on the left a gate's plate with a slot and a slide bolt, on
    the right a pale ribbed piece of something ancient, a hide rolled over its edge for the driver's arm; a step under each."""
    b = CAB_BACK
    z0, z1 = 4.3, POST_Z - 0.85
    slot = cham(6.2, 6.2, 10.8, 7.5, 0.35)
    y.wall("door_left", "+x", 11.0, cham(z0, 1.6, z1, 9.9, (1.3, 0.9, 0.5, 1.9)), 0.95, m["ochre"], bevel=0.24, warp=0.08, dents=[(z0, 9.9, 4.4, 0.8)], holes=[slot], edge=m["steel"],
           fit=(0.05, 0.11, 0.92, 0.9))
    y.wall("door_lip", "+x", 11.9, cham(5.6, 5.6, 11.4, 8.1, 0.6), 0.4, m["iron"], holes=[cham(6.3, 6.3, 10.7, 7.4, 0.3)])
    for h in (2.6, 8.6):
        y.wall(f"hinge{h}", "+x", 11.88, cham(6.8, h, POST_Z + 0.1, h + 1.0, (0.4, 0, 0, 0.4)), 0.42, m["black"], 0.12)
        y.turned(f"knuckle{h}", (11.95, h - 0.3, POST_Z + 0.1), (0, 1, 0), [(0, 0.35), (0.02, 0.62), (1.58, 0.62), (1.6, 0.35)], m["iron"], 9)
        y.bolts(f"hinge_bolts{h}", [(12.29, h + 0.5, z) for z in (7.6, 11.6)], (1, 0, 0), m["steel"], 0.32)
    y.wall("quarter_left", "+x", 10.9, [(b, 1.5), (z0 - 0.15, 1.5), (z0 - 0.15, 9.2), (3.0, 11.6), (b, 11.9)], 0.7, m["steel"], warp=0.14)
    y.wall("quarter_patch", "+x", 11.5, cham(b + 0.6, 6.4, 1.7, 10.6, (0.9, 0.5, 1.4, 0.5)), 0.45, m["rust"], warp=0.08)
    y.bolts("quarter_bolts", [(11.92, h, z) for h, z in ((7.2, b + 1.4), (7.2, 0.9), (9.9, b + 1.4))], (1, 0, 0), m["steel"], 0.36)
    y.pipe("slide_bolt", [(12.35, 4.4, 1.6), (12.35, 4.4, 6.4)], 0.26, m["steel"], sides=6)
    y.pipe("slide_grip", [(12.35, 4.4, 2.6), (13.0, 4.2, 2.6)], 0.24, m["steel"], sides=6)
    for z, back in ((2.0, 11.5), (3.5, 11.5), (5.5, 11.88)):
        y.block(f"slide_staple{z}", (back, 3.95, z - 0.35), (12.75, 4.85, z + 0.35), m["black"], 0.12)
    pod = fk.Body([(3.6, 3.0, 0.4, 10.4, 2.2, -9.2), (6.2, 3.7, -0.1, 11.0, 2.2, -9.2), (10.2, 3.9, -0.2, 11.2, 2.2, -9.2), (13.9, 3.2, 0.3, 10.6, 2.2, -9.2)])
    y.rub(pod.skin("pod_back", m["ash"], 4.4, 8.4, 128, 230, 0.5, dz=1.6, da=11, torn=0.5, rng=y.rng), 0)
    y.rub(pod.skin("pod_front", m["ash"], 8.7, z1 - 0.3, 132, 230, 0.5, dz=1.6, da=11, torn=0.25, rng=y.rng), 0)
    for z in (4.4, 8.55, z1 - 0.35):
        y.rub(pod.rib(f"pod_rib{z}", m["iron"], z, 0.95, 0.6, 122, 236, da=12, edge=0), 0.16)
    y.rub(pod.stringer("pod_stringer", m["iron"], 176, 4.4, z1 - 0.4, 0.8, 0.42, dz=3, edge=0), 0.12)
    for h in (2.4, 7.9):
        y.block(f"pod_hinge{h}", (-12.45, h, z1 - 0.9), (-11.7, h + 0.95, POST_Z + 0.1), m["black"], 0.1)
        y.turned(f"pod_knuckle{h}", (-11.95, h - 0.3, POST_Z + 0.1), (0, 1, 0), [(0, 0.35), (0.02, 0.62), (1.53, 0.62), (1.55, 0.35)], m["iron"], 9)
    y.horn("arm_rest", [(-11.5, 10.3, 5.0), (-11.7, 10.45, 8.2), (-11.6, 10.3, 11.9)], (0.66, 0.74, 0.62), m["hide"], sides=8, steps=2, hollow=True)
    for z in (5.8, 10.6):
        y.turned(f"arm_tie{z}", (-11.65, 10.36, z - 0.2), (0, 0, 1), [(0, 0.6), (0.02, 0.84), (0.38, 0.84), (0.4, 0.6)], m["black"], 8)
    y.wall("quarter_right", "-x", -10.9, [(b, 1.5), (z0 - 0.15, 1.5), (z0 - 0.15, 9.8), (3.0, 12.2), (b, 11.2)], 0.7, m["iron"], warp=0.12)
    y.wall("quarter_strap", "-x", -11.5, cham(b + 0.3, 7.2, z0 + 0.3, 8.5, 0.3), 0.45, m["steel"], 0.12)
    y.bolts("strap_right", [(-11.94, 7.85, z) for z in (b + 1.1, 3.0)], (-1, 0, 0), m["black"], 0.38)
    for side in (-1, 1):
        y.block(f"step{side}", (min(side * 11.2, side * 13.7), -2.8, 5.0), (max(side * 11.2, side * 13.7), -2.0, 11.6), m["steel"] if side < 0 else m["timber"], 0.18)
        for z in (6.0, 10.5):
            y.beam(f"step_iron{side}{z}", [(side * 11.3, 0.4, z), (side * 12.2, -2.2, z)], (0.6, 0.45), m["black"], 0.08, up=(0, 0, 1))


def inside(y, m):
    """Inside: the dash with two gauges, the wheel and three pedals before the driver, the levers a half-track steers its brakes with, the bench of
    three under hides."""
    y.block("dash", (-10.1, BELT_Y - 2.3, COWL_Z - 2.3), (10.1, BELT_Y - 0.1, COWL_Z - 0.5), m["black"], 0.25)
    dx = SEATS[0]
    for i, x in enumerate((dx - 0.95, dx + 0.95)):
        y.turned(f"gauge{i}", (x, BELT_Y - 1.1, COWL_Z - 2.15), (0, 0, -1), [(0, 0.8), (0.3, 0.75), (0.32, 0.6)], m["steel"], 12)
    # The wheel where the driving pose holds it (MadBeepMod's driver's seat point).
    steering_wheel(y.add, (dx, CAB_FLOOR, SEAT_Z - 1.5), 2.1, 0.24, m["black"], m["black"], COWL_Z - 1.8, column_radius=0.3)
    for i, x in enumerate((dx - 1.6, dx + 0.2, dx + 1.7)):
        y.slab(f"pedal{i}", (x, CAB_FLOOR + 0.9, 12.1), (1, 0, 0), (0, 0.8, 0.6), cham(-0.6, 0, 0.6, 1.5, 0.15), 0.25, m["steel"], 0.06)
        y.pipe(f"pedal_arm{i}", [(x, CAB_FLOOR + 1.6, 12.6), (x, CAB_FLOOR + 2.8, 13.5)], 0.15, m["black"], sides=5)
    for i, x in enumerate((-3.6, -2.6)):
        y.pipe(f"lever{i}", [(x, CAB_FLOOR, 11.5), (x, CAB_FLOOR + 5.6, 10.6 - i * 0.6)], 0.17, m["steel"], sides=6)
        y.block(f"lever_knob{i}", (x - 0.32, CAB_FLOOR + 5.4, 10.3 - i * 0.6), (x + 0.32, CAB_FLOOR + 6.3, 10.9 - i * 0.6), m["hide"], 0.14)
    y.block("bench_base", (-10.6, CAB_FLOOR, SEAT_Z - 2.0), (10.6, SEAT_TOP - 1.1, SEAT_Z + 1.8), m["timber"], 0.12)
    for i, x in enumerate(SEATS):
        y.block(f"cushion{i}", (x - 3.3, SEAT_TOP - 1.2, SEAT_Z - 2.5), (x + 3.3, SEAT_TOP, SEAT_Z + 2.5), m["hide"], 0.5, worn=0.0)
    lean = (0, 6.3, -3.6)
    for i in range(3):
        y.slab(f"back_board{i}", (0, SEAT_TOP - 0.2 + 2.15 * i * 0.868, SEAT_Z - 2.7 - 2.15 * i * 0.496), (1, 0, 0), lean, cham(-10.0, 0, 10.0 - 0.5 * (i % 2), 2.0, 0.15), 0.6,
               m["timber"], 0.1)
    for i, (x0, x1) in enumerate(((-9.6, -4.0), (-2.6, 8.8))):
        y.tone(fk.canvas(f"throw{i}", [(x0, SEAT_TOP + 5.9, SEAT_Z - 5.4), (x1, SEAT_TOP + 6.0, SEAT_Z - 5.5), (x1 + 0.4, SEAT_TOP + 0.1, SEAT_Z - 1.75), (x0 - 0.3, SEAT_TOP + 0.3, SEAT_Z - 1.85)],
                         m["hide"], 0.0, 0.3, 6, 0.3, 0.3, seed=5 + i))


def roof(y, m):
    """The roof: a canvas sewn of three widths, stretched over three bows and lashed down, a hide sewn on where it tore; its sides, which can be let
    down, rolled up under the eaves; a roll of hides and one of canvas with two poles lashed over its rear bow."""
    b, c = CAB_BACK, COWL_Z
    bows = (REAR_Z, 6.2, POST_Z)
    for i, z in enumerate(bows):
        y.pipe(f"bow{i}", [(-11.1, 19.4, z), (-11.1, 19.9, z), (-9.0, 20.5, z), (9.0, 20.5, z), (11.1, 19.9, z), (11.1, 19.4, z)], 0.4, m["black"], bend=0.7, sides=7, steps=2)
    line = [(-12.35, 18.3), (-12.3, 19.5), (-11.5, 20.55), (-9.8, 21.2), (-5.0, 21.45), (0.0, 21.5), (5.0, 21.45), (9.8, 21.2), (11.5, 20.55), (12.3, 19.5), (12.35, 18.3)]
    creases = ((10.6, 12.9, 3.0, 9.6, 0.8, 0.34), (10.8, 7.0, 4.2, 9.6, 0.75, 0.26), (-10.6, 12.8, -3.8, 10.4, 0.85, 0.32), (-10.8, 7.0, -2.0, 9.4, 0.8, 0.28),
               (10.6, 5.5, 3.6, 2.6, 0.8, 0.32), (-10.8, 5.4, -3.4, 3.4, 0.8, 0.3), (10.2, -0.7, 5.2, 2.2, 0.7, 0.26), (-10.4, -0.7, -5.0, 1.8, 0.7, 0.26), (1.0, 13.0, 0.0, 9.2, 0.7, 0.2))
    cloth = Cloth(line, bows, 1.0, creases, gather=0.2, pitch=2.1, wrinkle=0.16, seed=2.0)
    zs = [(b - 0.55, 2.0), (b - 0.5, 1.0), (b - 0.25, 0.2)] + [b + 0.1 + (POST_Z + 0.35 - b) * j / 22 for j in range(23)] + [(POST_Z + 0.85, 0.15), (POST_Z + 1.1, 0.8), (POST_Z + 1.15, 1.5)]
    seams = (2.7, 8.6)
    cloth.sheet(y, "canvas", m["canvas"], zs, n=24, shade=lambda z: 0.9 if z < seams[0] else 1.0 if z < seams[1] else 0.8)
    for z in seams:
        cloth.seam(y, f"seam{z}", m["canvas"], z)
    s0, s1, zp = 1.6, 9.0, [8.9 + 0.62 * j for j in range(8)]
    cloth.sheet(y, "roof_patch", m["hide"], zp, s0, s1, 9, lift=0.2, thick=0.18, ragged=0.45)
    for i in range(18):   # its stitches
        t = i / 18 * 4
        k, side = t % 1, int(t)
        s, z, ds, dz = ((s0 + (s1 - s0) * k, zp[0], 0, 1), (s1, zp[0] + (zp[-1] - zp[0]) * k, 1, 0), (s1 + (s0 - s1) * k, zp[-1], 0, 1), (s0, zp[-1] + (zp[0] - zp[-1]) * k, 1, 0))[side]
        y.pipe(f"stitch{i}", [cloth.at(s - ds * 0.42, z - dz * 0.42, 0.26), cloth.at(s + ds * 0.42, z + dz * 0.42, 0.26)], 0.1, m["rope"], sides=4)
    for side in (-1, 1):
        x = side * 12.55
        y.horn(f"side_roll{side}", [(x, 18.0, b - 0.7), (x, 17.85, 2.0), (x + side * 0.05, 17.95, 7.0), (x, 17.85, 11.0), (x, 18.0, POST_Z + 1.2)], (0.62, 0.7, 0.66, 0.72, 0.6), m["canvas"], sides=9, steps=3,
               hollow=True, shade=(0.78, 0.85))
        for z in (-0.4, 4.6, 9.4, 13.2):
            y.turned(f"roll_strap{side}{z}", (x, 17.93, z - 0.25), (0, 0, 1), [(0, 0.6), (0.02, 0.84), (0.48, 0.84), (0.5, 0.6)], m["leather"], 9)
            y.beam(f"roll_hang{side}{z}", [(x - side * 0.1, 18.6, z), (side * 11.2, 19.6, z)], (0.5, 0.14), m["leather"], 0, up=(0, 1, 0))
        y.pipe(f"guy{side}", [(side * 12.5, 17.4, b + 0.1), (side * 11.9, 12.2, b + 0.5), (side * 11.4, 11.0, b + 0.5)], 0.15, m["rope"], sides=5, steps=1, bend=0.4)
    for i, x in enumerate((-9.2, -5.4, -1.2, 3.4, 7.6, 10.6)):   # the front hem's lashing round the beam
        y.pipe(f"lacing{i}", [(x, 20.3, POST_Z + 1.25), (x + 0.5, 19.2, POST_Z + 1.0), (x + 0.6, 18.9, POST_Z + 0.4)], 0.12, m["rope"], sides=5, steps=1, bend=0.3)
    # The bundle, lying on the rear bow.
    z0, top = b + 1.4, 21.3
    rng = y.rng
    y.horn("roll_hide", [(-4.6, top + 1.15, z0), (-1.0, top + 1.2, z0 + 0.1), (4.0, top + 1.1, z0 - 0.1), (8.9, top + 1.05, z0 + 0.1)], (1.15, 1.32, 1.25, 1.08), m["hide"], sides=16, steps=3, hollow=True)
    y.horn("roll_canvas", [(-2.6, top + 0.8, z0 + 2.0), (3.0, top + 0.85, z0 + 2.1), (10.2, top + 0.65, z0 + 2.0)], (0.8, 0.95, 0.78), m["canvas"], sides=13, steps=3, hollow=True, shade=(1.0, 1.05))
    for i, (h, dz, x0, x1) in enumerate(((2.25, 1.35, -8.2, 10.6), (2.0, 2.2, -6.4, 11.6))):
        y.pipe(f"pole{i}", [(x0, top + h, z0 + dz), (x1, top + h - 0.35, z0 + dz + 0.15)], 0.3, m["timber"], sides=6)
    for i, x in enumerate((-2.0, 3.2, 7.8)):
        w = rng.uniform(-0.2, 0.2)
        loop = [(x + w, top - 0.2, z0 + 0.6), (x, top + 0.4, z0 - 1.25), (x, top + 1.7, z0 - 1.25), (x, top + 2.6, z0 - 0.3), (x, top + 2.75, z0 + 1.6), (x, top + 1.7, z0 + 3.1), (x, top + 0.5, z0 + 3.1), (x + w, top - 0.2, z0 + 1.6)]
        y.pipe(f"lash{i}", loop, 0.16, m["rope"], bend=0.5, sides=5, steps=1)


def bed(y, m):
    """The flat bed behind the cab: heavy boards of different ages in a frame of spliced beams, a steel plate let in where two of them broke; along its
    sides pockets for stakes and rings to lash a load to."""
    rng = random.Random(9)
    x, i, half = -10.75, 0, 10.75
    while x < half - 0.6:
        w = min(rng.uniform(1.9, 2.7), half - x)
        if half - x - w < 1.2:
            w = half - x
        ends = (BED_FRONT - 0.1, BED_BACK + 0.55 + rng.uniform(0, 0.25))
        top = BED_TOP - rng.choice((0.0, 0.04, 0.1))
        spans = [ends] if not 2 <= i <= 4 else [(ends[0], -12.0), (-20.2, ends[1])]
        for k, (za, zb) in enumerate(spans):
            y.block(f"board{i}_{k}", (x + 0.07, BED_TOP - 1.0, zb), (x + w - 0.07, top, za), m["timber"], 0.1, worn=0.25, shade=(0.62, 1.0))
        if i == 2:
            left = x
        if i == 4:
            y.wall("bed_plate", "+y", BED_TOP - 0.9, cham(left + 0.1, -20.1, x + w - 0.1, -12.1, 0.0), 0.88, m["steel"], warp=0.03)
            y.bolts("bed_plate_bolts", [(px, BED_TOP, z) for px, z in ((left + 0.8, -19.3), (left + 0.8, -12.9), (x + w - 0.9, -12.9))], (0, 1, 0), m["black"], 0.36, 0.12)
        x += w
        i += 1
    for side in (-1, 1):
        at, h, out = side * 11.5, 1.3, "+x" if side > 0 else "-x"
        y.beam(f"edge_front{side}", [(at, h, BED_FRONT), (at, h, -17.4)], (1.3, 1.7, 0.3), m["iron"], 0.18)
        y.beam(f"edge_back{side}", [(at, h, -17.5), (at, h, -25.5), (at + side * 0.15, h - (0.25 if side > 0 else 0.05), BED_BACK)], (1.3, 1.7, 0.3), m["steel"], 0.18)
        y.wall(f"splice{side}", out, side * 12.05, cham(-19.6, 0.7, -15.4, 1.95, 0.25), 0.42, m["black"], 0.1)
        y.bolts(f"splice_bolts{side}", [(side * 12.45, h, z) for z in (-18.7, -16.3)], (side, 0, 0), m["steel"], 0.38)
        for z in STAKES[side]:
            y.block(f"pocket{side}{z}", (min(side * 12.0, side * 13.0), 0.3, z - 0.95), (max(side * 12.0, side * 13.0), 2.2, z + 0.95), m["iron"], 0.16)
            y.block(f"pocket_hole{side}{z}", (min(side * 12.15, side * 12.75), 2.1, z - 0.6), (max(side * 12.15, side * 12.75), 2.26, z + 0.6), m["pit"], 0)
        for z in (-9.4, -23.2):
            y.block(f"eye{side}{z}", (min(side * 12.05, side * 12.55), 0.95, z - 0.55), (max(side * 12.05, side * 12.55), 1.85, z + 0.55), m["black"], 0.14)
            y.ring(f"ring{side}{z}", (side * 12.75, 0.95, z), (side, 0.18, 0), 0.78, 0.2, m["steel"])
    y.beam("bed_end", [(-11.0, 1.25, BED_BACK + 0.15), (11.0, 1.25, BED_BACK + 0.15)], (1.1, 1.8, 0.3), m["iron"], 0.18)


# --- the running gears --------------------------------------------------------------------------------------------------------------------

def track_frame(m, add, side, sprocket, idler, roads, road_y, tag):
    """One track unit's frame inboard of its belt: a girder from the idler to the sprocket hung off the tub, an axle stub out to each wheel."""
    x0, x1 = sorted((side * 7.55, side * 8.3))
    back, front = min(idler[0], sprocket[0]), max(idler[0], sprocket[0])
    add(box(f"girder{tag}{side}", (x0, -5.7, back + 0.5), (x1, -4.5, front - 0.5), m["dark"], 0.08))
    for i, (z, y) in enumerate((sprocket, idler)):
        add(hull(f"horn{tag}{side}{i}", [(x, yy, zz) for x in (x0 - 0.07, x1 + 0.07) for (yy, zz) in ((-5.8, z - 1.6), (-5.8, z + 1.6), (y + 0.9, z - 0.9),
                                                                                         (y + 0.9, z + 0.9), (-2.4, z - 1.6), (-2.4, z + 1.6))],
                 m["steel"], 0.08))
        add(cylinder(f"stub{tag}{side}{i}", (side * 9.3, y, z), 0.55, 2.4, m["dark"], axis="x", segments=10, bevel=0.05))
    for i, z in enumerate(roads):
        add(cylinder(f"axle{tag}{side}{i}", (side * 9.3, road_y, z), 0.45, 2.4, m["dark"], axis="x", segments=10, bevel=0.05))
        add(box(f"drop{tag}{side}{i}", (x0 + 0.05, road_y - 0.6, z - 0.7), (x1 - 0.05, -5.6, z + 0.7), m["steel"], 0.06))
    n = max(2, int((front - back) / 9))
    for i in range(n + 1):
        z = back + 2.0 + i * (front - back - 4.0) / n
        add(tube(f"hang{tag}{side}{i}", [(side * 7.9, -4.6, z), (side * 7.9, HULL_TOP + 1.0, z)], 0.28, m["dark"]))


def build_halftrack(m):
    """The stock running gear's fixed parts: the forged front axle on two leaf springs with its tie rod and the mudguards over the front wheels (the
    left one bent, the right one a piece of a ribbed drum); each rear unit's frame, the cheek plates of its two bogies outside the road wheels and
    the yoke they hang from, and a guard of two lapped lengths over its track."""
    parts = []
    y = Yard(parts.append, 11)
    wy, z = WHEEL_Y, FRONT_Z
    y.beam("beam", [(-9.0, wy, z), (-5.0, wy - 0.25, z), (5.0, wy - 0.25, z), (9.0, wy, z)], (1.3, 1.4, 0.4), m["iron"], 0.18)
    y.pipe("tie_rod", [(-8.8, wy - 0.2, z - 1.9), (8.8, wy - 0.2, z - 1.9)], 0.26, m["steel"], sides=6)
    dark = {"dark": m["black"], "steel": m["iron"]}
    for side in (-1, 1):
        sx = side * 6.0
        for k, (half, dy) in enumerate(((4.8, 1.0), (3.6, 1.5), (2.3, 2.0))):
            y.block(f"leaf{side}{k}", (sx - 0.6, wy + dy - 0.46, z - half), (sx + 0.6, wy + dy, z + half), m["steel"], 0.08)
        y.block(f"clamp{side}", (sx - 0.8, wy + 0.3, z - 0.8), (sx + 0.8, wy + 2.4, z + 0.8), m["black"], 0.15)
        for end in (-1, 1):
            y.beam(f"hanger{side}{end}", [(sx, wy + 0.6, z + end * 4.6), (side * (NOSE_X - 0.1), -2.2, z + end * 4.6)], (0.7, 0.5), m["black"], 0.08)
        y.turned(f"knuckle{side}", (side * 8.9, wy - 0.95, z), (0, 1, 0), [(0, 0.5), (0.15, 0.8), (1.75, 0.8), (1.9, 0.5)], m["black"], 10)
        # The mudguard round the wheel, clear of it at the end of its spring (1.08 over its rest), a flat tail running back to the cab's step, two stays
        # to the chassis.
        r = WHEEL_RADIUS + 1.1
        x0, x1 = sorted((side * 8.2, side * 12.9))
        mat = m["steel"] if side > 0 else m["rust"]
        low = 34 if side > 0 else 22
        y.arch(f"fender{side}", x0, x1, z, wy, r, low, 152, 0.5, mat, dents=((low, 12.4, 3.4, 0.5),) if side > 0 else (), torn=0.0 if side > 0 else 0.9)
        rim = [math.radians(low + 4 + (150 - low - 4) * i / 8) for i in range(9)]
        y.beam(f"fender_lip{side}", [(side * 12.95, wy + (r + 0.12) * math.sin(a), z + (r + 0.12) * math.cos(a)) for a in rim[1 if side > 0 else 0:]], (0.5, 1.0, 0.3), m["iron"], 0.1,
               up=(side, 0, 0))
        if side < 0:
            for a in (40, 84, 128):
                t = math.radians(a)
                y.beam(f"fender_rib{a}", [(px, wy + (r + 0.62) * math.sin(t), z + (r + 0.62) * math.cos(t)) for px in (x0 + 0.3, x1 - 0.2)], (0.95, 0.5, 0.4), m["iron"], 0.1,
                       up=(0, math.sin(t), math.cos(t)))
        za, ya = z + r * math.cos(math.radians(150)), wy + r * math.sin(math.radians(150))
        y.wedge(f"fender_tail{side}", [(x, h, zz) for x in (x0 + 0.1, x1 - 0.1) for (h, zz) in ((ya - 0.1, za), (ya + 0.45, za - 0.1), (-2.0, COWL_Z + 0.6), (-1.45, COWL_Z + 0.5))], m["iron"], 0.12)
        for dz in (-2.5, 3.0):
            y.beam(f"fender_stay{side}{dz}", [(side * (RAIL_X + 0.4), -0.1, z + dz), (side * 8.6, wy + r * 0.92, z + dz * 0.6)], (0.55, 0.4), m["black"], 0.07, up=(0, 0, 1))
        track_frame(dark, parts.append, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, BOGIE_Y, "h")
        # Each bogie's cheek plate outside its two road wheels, forged with a boss at each hub and at its pivot.
        out, ox, by, w = "+x" if side > 0 else "-x", side * 12.62, BOGIE_Y, BOGIE_SPREAD
        for i, bz in enumerate(HALF_BOGIES):
            cheek = [(bz + dz, by + dy) for dz, dy in ((-3.5, -0.35), (-2.9, -1.0), (-1.5, -1.0), (-0.8, -0.35), (0.8, -0.35), (1.5, -1.0), (2.9, -1.0), (3.5, -0.35), (3.5, 0.3), (2.8, 0.95),
                                                       (1.3, 1.9), (-1.3, 1.9), (-2.8, 0.95), (-3.5, 0.3))]
            y.wall(f"bogie{side}{i}", out, ox, cheek, 0.62, m["iron"], bevel=0.2)
            for dz, dy, br in ((-w, 0, 0.72), (w, 0, 0.72), (0, 1.05, 0.62)):
                y.turned(f"boss{side}{i}{dz}", (ox + side * 0.55, by + dy, bz + dz), (side, 0, 0), [(0, br), (0.3, br), (0.45, br * 0.72)], m["steel"], 9)
        # The yoke the two bogies hang from, off the guard.
        mid = (HALF_BOGIES[0] + HALF_BOGIES[1]) / 2
        for i, bz in enumerate(HALF_BOGIES):
            y.beam(f"yoke{side}{i}", [(ox + side * 0.85, by + 1.0, bz), (ox + side * 0.75, -3.0, mid + (bz - mid) * 0.14)], (0.55, 0.95, 0.3), m["steel"], 0.12, up=(0, 1, 0.2))
        y.block(f"yoke_post{side}", (min(ox, ox + side * 1.2), -4.0, mid - 0.9), (max(ox, ox + side * 1.2), -0.9, mid + 0.9), m["black"], 0.2)
        # The guard: two lengths, one lapped over the other, each with its own turned down end; on the left the front one is torn short.
        x0, x1 = sorted((side * 8.3, side * 13.0))
        front, lap = (-1.0, -15.0) if side < 0 else (-5.6, -15.6)
        fore = cham(x0, lap - 0.8, x1, front, 0) if side < 0 else [(8.3, lap - 0.8), (13.0, lap - 0.8), (13.0, -7.0), (11.6, -6.1), (10.6, -7.4), (9.4, -5.4), (8.3, -6.4)]
        y.wall(f"guard_front{side}", "+y", -1.0, fore, 0.6, m["steel"] if side < 0 else m["skin"], warp=0.08, dents=[(x1 if side > 0 else x0, front - 5, 4.0, -0.45)])
        y.wall(f"guard_back{side}", "+y", -0.75, cham(x0 + 0.05, -30.1, x1 - 0.05, lap, 0), 0.6, m["iron"] if side < 0 else m["steel"], warp=0.08)
        y.bolts(f"guard_bolts{side}", [(side * 12.0, -0.15, lap - 0.55)], (0, 1, 0), m["black"], 0.38)
        y.wedge(f"guard_tail{side}", [(x, h, zz) for x in (x0 + 0.1, x1 - 0.1) for (h, zz) in ((-0.92, -29.9), (-0.32, -29.9), (-2.82, -31.6), (-2.32, -31.9))], m["iron"] if side < 0 else m["steel"], 0.12)
        if side < 0:
            y.wedge(f"guard_nose{side}", [(x, h, zz) for x in (x0, x1) for (h, zz) in ((-1.0, -1.1), (-0.4, -1.1), (-2.5, 0.7), (-2.05, 1.05))], m["steel"], 0.12)
        y.beam(f"guard_lip{side}", [(side * 13.0, -0.95, lap + 0.2 if side < 0 else -7.0), (side * 13.0, -0.95, -30.0)] if side > 0 else [(side * 13.0, -0.95, -1.2), (side * 13.0, -0.95, -30.0)],
               (0.55, 1.15, 0.2), m["iron"], 0.12)
    return parts


def build_fulltrack(m):
    """The full-track gear's fixed parts, in the half-track's manner: each long track's frame, a carrier along it outside its road wheels hung from
    the guard, a forged arm from it down to each hub; a guard of three lapped lengths that bends down over the sprocket, stayed to the chassis
    rail; a belly box and a sloped plate where the front axle was."""
    parts = []
    y = Yard(parts.append, 12)
    dark = {"dark": m["black"], "steel": m["iron"]}
    for side in (-1, 1):
        out, ox = "+x" if side > 0 else "-x", side * 12.62
        track_frame(dark, parts.append, side, FULL_SPROCKET, FULL_IDLER, FULL_ROADS, ROAD_Y, "f")
        carrier = -3.0
        for k, (za, zb, mat) in enumerate(((-25.4, -3.7, "iron"), (-3.5, 21.6, "iron"))):
            y.beam(f"carrier{side}{k}", [(side * 13.0, carrier, za), (side * 13.0, carrier, zb)], (0.6, 1.35, 0.25), m[mat], 0.14)
        y.wall(f"carrier_splice{side}", out, side * 13.3, cham(-5.6, carrier - 0.55, -1.6, carrier + 0.55, 0.2), 0.35, m["steel"], 0.1)
        y.bolts(f"carrier_bolts{side}", [(side * 13.65, carrier, z) for z in (-4.8, -2.4)], (side, 0, 0), m["black"], 0.36)
        for i, z in enumerate(FULL_ROADS):
            arm = [(z - 0.95, ROAD_Y - 0.1), (z - 0.6, ROAD_Y - 0.85), (z + 0.6, ROAD_Y - 0.85), (z + 1.0, ROAD_Y - 0.2), (z + 3.6, carrier - 0.75), (z + 3.75, carrier + 0.35), (z + 3.1, carrier + 0.75),
                   (z + 2.2, carrier + 0.45), (z - 0.4, ROAD_Y + 0.9)]
            y.wall(f"arm{side}{i}", out, ox, arm, 0.62, m["steel"] if i in (1, 4) else m["iron"], bevel=0.18)
            for h, dz, r in ((ROAD_Y, 0.0, 0.78), (carrier, 2.95, 0.66)):
                y.turned(f"arm_boss{side}{i}{dz}", (ox + side * (0.55 if dz == 0 else 0.95), h, z + dz), (side, 0, 0), [(0, r), (0.3, r), (0.45, r * 0.72)], m["steel"], 9)
        for i, z in enumerate((-24.4, -9.0, 5.6, 14.6, 20.8)):
            y.block(f"carrier_post{side}{i}", (min(ox + side * 0.05, ox + side * 0.75), carrier + 0.4, z - 0.55), (max(ox + side * 0.05, ox + side * 0.75), -0.5, z + 0.55), m["black"], 0.14)
        # The guard: three lengths, each lapped over the one ahead of it, the first bent down over the sprocket.
        x0, x1 = sorted((side * 8.3, side * 13.0))
        top = -0.85
        r = top - FULL_SPROCKET[1]
        y.arch(f"guard_nose{side}", x0, x1, FULL_SPROCKET[0], FULL_SPROCKET[1], r, 48, 90, 0.5, m["steel"] if side < 0 else m["iron"], steps=5)
        for k, (za, zb, mat, lap) in enumerate(((8.8, 26.6, "iron" if side > 0 else "steel", 0.0), (-10.4, 9.8, "steel" if side > 0 else "iron", 0.17), (-30.1, -9.4, "iron", 0.34))):
            y.wall(f"guard{side}{k}", "+y", top + lap - 0.02 * k, cham(x0 + 0.08 * k, za, x1 - 0.08 * k, zb, 0), 0.5, m[mat], warp=0.05, dents=[(x1 if side > 0 else x0, (za + zb) / 2, 4.0, -0.35)] if k == 0 else ())
            y.bolts(f"guard_bolts{side}{k}", [(side * 12.1, top + lap + 0.48, (za if k == 0 else zb) + (1.2 if k == 0 else -0.55))], (0, 1, 0), m["black"], 0.36)
        y.wedge(f"guard_tail{side}", [(x, h, z) for x in (x0 + 0.1, x1 - 0.1) for (h, z) in ((-0.92, -29.9), (-0.32, -29.9), (-2.82, -31.6), (-2.32, -31.9))], m["steel"], 0.12)
        y.beam(f"guard_lip{side}", [(side * 13.0, -0.85, 26.2), (side * 13.0, -0.85, -30.0)], (0.55, 1.15, 0.2), m["iron"], 0.12)
        for dz in (17.4, 25.6):
            y.beam(f"guard_stay{side}{dz}", [(side * (RAIL_X + 0.4), 0.0, dz), (side * 8.7, -0.5, dz)], (0.6, 0.45), m["black"], 0.08, up=(0, 0, 1))
    # Between them, under the engine: the belly box and the plate down its front, two lapped pieces with the big bolts that hold them.
    e = 7.3
    y.wedge("belly", [(x, h, z) for x in (-e, e) for (h, z) in ((-4.3, COWL_Z - 1.0), (-4.3, 26.4), (HULL_TOP - 0.3, COWL_Z - 1.0), (HULL_TOP - 0.3, 29.0))], m["iron"], 0.25)
    slope = (0, 3.3, 2.65)
    y.slab("glacis", (0, -4.35, 26.4), (1, 0, 0), slope, cham(-e, 0, 0.8, 4.2, (0.8, 0, 0, 0)), 0.5, m["steel"], 0.14, warp=0.06)
    y.slab("glacis_lap", (0, -4.35, 26.4), (1, 0, 0), slope, cham(0.2, 0.15, e, 4.35, (0, 0.8, 0, 0)), 0.72, m["iron"], 0.14, warp=0.06)
    return parts


def build_wheel(m):
    """The front wheel centred on the origin, its axle along x, the same on both faces: a heavy tyre with worn lugs on a dished rim, a forged six-cornered
    plate with its bolts over the hub."""
    parts = []
    y = Yard(parts.append, 21)
    half, r = WHEEL_WIDTH / 2, WHEEL_RADIUS
    y.turned("tyre", (0, 0, 0), (1, 0, 0), [(-half + 0.35, 2.85), (-half, 3.2), (-half, 3.75), (-half + 0.35, r - 0.32), (half - 0.35, r - 0.32), (half, 3.75), (half, 3.2), (half - 0.35, 2.85)],
             m["tyre"], 30)
    n = 15
    for i in range(n):
        for side in (-1, 1):
            a = math.tau * (i + (0.25 if side > 0 else -0.25)) / n
            pts = []
            for x, da in ((side * (half + 0.12), 0.0), (side * 0.12, 0.5 * side)):
                for t in (-0.3, 0.3):
                    for rr in (r - 0.42, r - 0.02 - (0.12 if abs(x) > 1 else 0)):
                        b = a + (da + t) / r
                        pts.append((x, math.cos(b) * rr, math.sin(b) * rr))
            y.wedge(f"lug{side}{i}", pts, m["tyre"], 0)
    for side in (-1, 1):
        y.turned(f"rim{side}", (0, 0, 0), (side, 0, 0), [(half - 0.75, 0.5), (half - 0.75, 1.9), (half - 0.45, 2.35), (half + 0.02, 2.5), (half + 0.12, 2.75), (half + 0.05, 3.0), (half - 0.4, 3.0)],
                 m["iron"], 24)
        hexagon = [(math.cos(math.tau * k / 6) * 1.95, math.sin(math.tau * k / 6) * 1.95) for k in range(6)]
        y.slab(f"plate{side}", (side * (half - 0.8), 0, 0), (0, 0, -side), (0, 1, 0), hexagon, 0.5, m["steel"], 0.14)
        y.bolts(f"nuts{side}", [(side * (half - 0.3), math.cos(math.tau * k / 3 + 0.52) * 1.38, math.sin(math.tau * k / 3 + 0.52) * 1.38) for k in range(3)], (side, 0, 0), m["black"], 0.4, 0.3)
        y.turned(f"hub{side}", (0, 0, 0), (side, 0, 0), [(half - 0.5, 0.85), (half + 0.15, 0.8), (half + 0.4, 0.5)], m["black"], 10)
    return parts


def rolled(m, name, radius, width, dish, mat, segments=20):
    """A track's wheel turned in one piece on the origin, its axle along x, the same from both sides: two broad rims with a gap for the belt's middle
    between them, dished in to a hub."""
    y = Yard([].append, 31)
    h = width / 2
    one = [(h + 0.05, 0.62), (h - 0.1, 0.9), (h - 0.3 - dish, 1.05), (h - 0.2 - dish, radius - 0.72), (h - 0.05, radius - 0.5), (h, radius - 0.16), (h - 0.16, radius), (0.62, radius), (0.42, radius - 0.2),
           (0.42, radius - 0.75)]
    profile = [(-t, r) for t, r in one] + [(t, r) for t, r in one[::-1]]
    return [y.turned(name, (0, 0, 0), (1, 0, 0), profile, mat, segments)]


def pits(m, name, radius, width, dish, holes, at, size):
    """The holes through a track wheel's dish, dark on both faces."""
    y = Yard([].append, 32)
    out = []
    for side in (-1, 1):
        for i in range(holes):
            a = math.tau * (i + 0.5) / holes
            out.append(y.turned(f"{name}_pit{side}{i}", (side * (width / 2 - 0.27 - dish), math.cos(a) * at, math.sin(a) * at), (side, 0, 0), [(0, size), (0.06, size * 0.96)], m["pit"], 7))
    return out


def build_bogiewheel(m):
    return rolled(m, "bogie", BOGIE_RADIUS, TRACK_WHEEL_WIDTH, 0.1, m["iron"], 18)


def build_roadwheel(m):
    return rolled(m, "road", ROAD_RADIUS, TRACK_WHEEL_WIDTH, 0.18, m["iron"], 20) + pits(m, "road", ROAD_RADIUS, TRACK_WHEEL_WIDTH, 0.18, 5, 1.32, 0.34)


def build_idler(m):
    return rolled(m, "idler", IDLER_RADIUS, TRACK_WHEEL_WIDTH, 0.25, m["iron"], 22) + pits(m, "idler", IDLER_RADIUS, TRACK_WHEEL_WIDTH, 0.25, 5, 1.55, 0.42)


def build_sprocket(m):
    """The sprocket: the idler's make with a ring of worn teeth between the belt's links on each rim."""
    parts = rolled(m, "sprocket", SPROCKET_RADIUS - 0.35, TRACK_WHEEL_WIDTH, 0.2, m["iron"], 22) + pits(m, "sprocket", SPROCKET_RADIUS, TRACK_WHEEL_WIDTH, 0.2, 6, 1.62, 0.4)
    y = Yard(parts.append, 33)
    n, r = 13, SPROCKET_RADIUS
    for i in range(n):
        a = math.tau * i / n
        for side in (-1, 1):
            pts = [(side * x, math.cos(a + t / rr) * rr, math.sin(a + t / rr) * rr) for x in (0.7, 1.3) for t, rr in ((-0.42, r - 0.55), (0.42, r - 0.55), (-0.2, r + 0.05), (0.2, r + 0.05))]
            y.wedge(f"tooth{side}{i}", pts, m["steel"], 0)
    return parts


def track_link(y, m, name, to):
    """A link of the belt, to(x, h, z) the game point of a point of it (across, outward from the belt's line, along it): a cast shoe, its ends cut away, a
    worn grouser standing on it, the hinge pin's ends at its sides."""
    half, k = TRACK_WIDTH / 2, LINK_LENGTH / 2
    y.wedge(f"{name}_shoe", [to(*p) for p in ((-half, 0.0, -k + 0.02), (half, 0.0, -k + 0.02), (-half, 0.0, k - 0.02), (half, 0.0, k - 0.02), (-half + 0.35, 0.4, -k + 0.1), (half - 0.35, 0.4, -k + 0.1),
                                               (-half + 0.35, 0.4, k - 0.1), (half - 0.35, 0.4, k - 0.1))], m["black"], 0.06, shade=(0.95, 1.0))
    y.wedge(f"{name}_grouser", [to(x * s, h, z) for s in (-1, 1) for x, h, z in ((half - 0.1, 0.25, -0.34), (half - 0.1, 0.25, 0.34), (half - 0.3, LINK_THICK, -0.2), (half - 0.3, LINK_THICK, 0.2))],
            m["steel"], 0.07, shade=(0.95, 1.0))
    y.tone(fk.pipe(f"{name}_pin", [to(-half - 0.1, 0.18, k - 0.1), to(half + 0.1, 0.18, k - 0.1)], 0.17, m["iron"], sides=5))


def build_link(m):
    """One link of the belt, its origin on the belt's line (its inner face), its outer face toward y."""
    parts = []
    track_link(Yard(parts.append, 41), m, "link", lambda x, h, z: (x, h, z))
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------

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


# --- the attachments ----------------------------------------------------------------------------------------------------------------------

def boards(y, name, way, back, spans, h0, h1, thick, mat, worn=0.25):
    """Old boards lying one on the other up a wall that faces way ("+x", "-x", "-z") from its back coordinate: spans is (a0, a1) along it, they fill
    h0 to h1, their ends uneven, their grain along them (the projection has it standing on a wall)."""
    n = max(1, round((h1 - h0) / 1.75))
    h = (h1 - h0) / n
    axis = "x" if way.endswith("z") else "z"
    out = -1 if way[0] == "-" else 1

    def lay(ob):
        own, tile = ob.data.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER"), mat["tile"]
        for p in ob.data.polygons:
            if abs(game(p.normal).y) < 0.7:
                for i in p.loop_indices:
                    q = game(ob.data.vertices[ob.data.loops[i].vertex_index].co)
                    own.data[i].vector = (q.y / tile, getattr(q, axis) / tile, 1.0)

    for i in range(n):
        a, b = spans[0] + y.rng.uniform(0, 0.25), spans[1] - y.rng.uniform(0, 0.25)
        face = back + out * (thick - y.rng.choice((0.0, 0.05, 0.1)))
        lo, hi = (min(back, face), h0 + h * i + 0.05), (max(back, face), h0 + h * (i + 1) - 0.05)
        corners = ((lo[0], lo[1], a), (hi[0], hi[1], b)) if axis == "z" else ((a, lo[1], lo[0]), (b, hi[1], hi[0]))
        y.rub(box(f"{name}{i}", *corners, mat, 0), 0.1, worn, (0.62, 1.0), lay=lay)


def stake(y, m, side, z, top):
    """A stake in one of the pockets of the deck's edge."""
    y.beam(f"stake{side}{z}", [(side * 12.45, 1.9, z), (side * 12.45, top, z)], (0.68, 1.28, 0.2), m["iron"], 0.1, up=(0, 0, 1))


def strap(y, m, name, side, x, z, h0, h1, bolts):
    """An iron strap up a side wall at |x|, bolted through it at these heights."""
    y.block(name, (min(side * x, side * (x + 0.22)), h0, z - 0.42), (max(side * x, side * (x + 0.22)), h1, z + 0.42), m["black"], 0.08)
    y.bolts(f"{name}_bolts", [(side * (x + 0.22), h, z) for h in bolts], (side, 0, 0), m["steel"], 0.32)


def build_cabin(m):
    """The troop cabin on the bed, built as the cab is: stakes in the pockets of the deck's edge and two posts at its end carry rails, bows and a canvas
    lashed over them; between them walls to the riders' shoulders of what was at hand, an open strip over them, the canvas sides rolled up in it (the last
    one on the right let down); a low gate and a step at the back; a bench along each side for three facing inward. The cab's back closes its front."""
    parts = []
    y = Yard(parts.append, 51)
    front, end, rail, wall = BED_FRONT - 0.65, BED_BACK + 0.35, 17.2, 12.4
    foot = BED_TOP + 0.2
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        for z in STAKES[side]:
            stake(y, m, side, z, rail + 0.4)
        y.beam(f"rail{side}", [(side * 11.7, rail, front + 0.1), (side * 11.7, rail, end)], (0.95, 1.0, 0.3), m["iron"], 0.12)
        y.beam(f"end_post{side}", [(side * 11.45, foot - 0.1, end), (side * 11.45, rail + 0.1, end)], (1.0, 1.0, 0.25), m["iron"], 0.12, up=(0, 0, 1))
        y.beam(f"door_post{side}", [(side * 3.3, foot - 0.1, end), (side * 3.3, CABIN_ROOF - 1.1, end)], (0.8, 0.8, 0.25), m["iron"], 0.1, up=(0, 0, 1))
        y.wall(f"wall_cap{side}", "+y", wall, cham(min(side * 11.3, side * 12.12), end + 0.5, max(side * 11.3, side * 12.12), front, 0), 0.35, m["steel"], 0.1)
        # The bench: a board on irons with hides on it, a board behind the riders' backs.
        x0, x1 = sorted((side * 5.4, side * 11.2))
        y.block(f"bench{side}", (x0, SEAT_TOP - 1.5, -28.9), (x1, SEAT_TOP - 0.95, -3.9), m["timber"], 0.1)
        for z in (-5.4, -12.0, -20.0, -27.2):
            y.beam(f"bench_leg{side}{z}", [(side * 6.4, BED_TOP - 0.05, z), (side * 6.4, SEAT_TOP - 1.4, z)], (0.6, 0.8, 0.2), m["black"], 0.08, up=(0, 0, 1))
        for i, z in enumerate(CABIN_ROWS):
            c0, c1 = sorted((side * 5.5, side * 10.3))
            y.block(f"cushion{side}{i}", (c0, SEAT_TOP - 1.0, z - 3.3), (c1, SEAT_TOP, z + 3.3), m["hide"], 0.4, worn=0.0)
        boards(y, f"backrest{side}", "-x" if side > 0 else "+x", side * 10.85, (-28.4, -4.2), SEAT_TOP + 1.3, SEAT_TOP + 5.0, 0.55, m["timber"])
        # A guy at each end of the tilt.
        for z, dz in ((front - 0.2, -0.9), (end + 0.3, 0.8)):
            y.pipe(f"guy{side}{z}", [(side * 13.05, 16.0, z), (side * 12.5, 13.4, z + dz), (side * 12.2, 12.6, z + dz)], 0.14, m["rope"], sides=5, steps=1, bend=0.3)
    # The left wall: a dull plate, boards under a strip of iron with a slit, a piece of the bonnet's old paint.
    y.wall("left_a", "+x", 11.5, cham(-9.7, foot, front - 0.05, wall, (0, 0, 1.3, 0)), 0.55, m["steel"], warp=0.1, dents=[(-6.0, 8.0, 4.0, -0.35)])
    y.bolts("left_a_bolts", [(12.03, h, front - 1.0) for h in (3.2, 10.2)], (1, 0, 0), m["black"], 0.36)
    boards(y, "left_b", "+x", 11.4, (-19.4, -9.6), foot, 9.2, 0.5, m["timber"])
    y.wall("left_slit", "+x", 11.55, cham(-19.5, 8.7, -9.5, wall, 0.0), 0.5, m["iron"], warp=0.05, holes=[cham(-18.6, 10.3, -15.1, 11.2, 0.25)])
    y.wall("left_c", "+x", 11.5, cham(end + 0.5, foot, -19.3, wall, (1.0, 0, 0, 0)), 0.55, m["skin"], warp=0.12, dents=[(-24.0, 6.0, 4.6, 0.45)], edge=m["steel"])
    y.wall("left_c_patch", "+x", 12.05, cham(-26.2, 3.1, -22.8, 6.4, (0.9, 0.5, 0.9, 0.5)), 0.4, m["rust"], warp=0.06)
    strap(y, m, "left_strap_a", 1, 12.0, -9.6, foot + 0.1, wall - 0.1, (3.4, 6.2, 11.0))
    strap(y, m, "left_strap_b", 1, 12.0, -19.4, foot + 0.1, wall - 0.1, (3.4, 6.2, 11.0))
    # The right wall: boards, the ochre plate with a slot in it, iron.
    boards(y, "right_a", "-x", -11.4, (-13.1, front - 0.05), foot, wall - 0.05, 0.5, m["timber"])
    strap(y, m, "right_strap", -1, 11.9, -8.2, foot + 0.1, wall - 0.1, (3.2, 6.6, 10.0))
    slot = cham(-20.0, 8.5, -15.6, 9.8, 0.35)
    y.wall("right_b", "-x", -11.45, cham(-22.6, foot, -13.0, wall + 0.0, (0, 0, 0, 1.6)), 0.6, m["ochre"], bevel=0.2, warp=0.08, dents=[(-22.6, 12.0, 4.0, 0.5)], holes=[slot], edge=m["steel"],
           fit=(0.05, 0.11, 0.92, 0.9))
    y.wall("right_b_lip", "-x", -12.0, cham(-20.6, 7.9, -15.0, 10.4, 0.6), 0.35, m["iron"], holes=[cham(-19.9, 8.6, -15.7, 9.7, 0.3)])
    y.wall("right_c", "-x", -11.5, cham(end + 0.5, foot, -22.5, wall, (1.0, 0, 0, 0)), 0.5, m["iron"], warp=0.12, dents=[(-26.0, 9.0, 4.0, -0.4)])
    y.wall("right_c_patch", "-x", -11.95, cham(-25.4, 3.0, -21.6, 7.6, 0.5), 0.42, m["steel"], warp=0.06)
    y.bolts("right_c_bolts", [(-12.38, h, z) for h, z in ((3.7, -24.7), (6.9, -24.7), (6.9, -22.3))], (-1, 0, 0), m["black"], 0.34)
    # The back: a plate either side of the doorway, a low gate in it, the flap rolled up over it, a step beside the hitch.
    y.wall("back_left", "-z", end + 0.25, cham(3.6, foot, 11.0, 9.6, (0, 0, 0, 1.8)), 0.5, m["steel"], warp=0.08)
    y.wall("back_right", "-z", end + 0.25, cham(-11.0, foot, -3.6, 8.6, (0, 0, 1.2, 0)), 0.5, m["iron"], warp=0.08)
    y.bolts("back_bolts", [(x, h, end - 0.25) for x, h in ((10.0, 3.3), (4.7, 3.3), (10.0, 8.4), (-4.6, 3.3), (-10.0, 7.6))], (0, 0, -1), m["black"], 0.36)
    boards(y, "gate", "-z", end + 0.2, (-2.85, 2.85), foot + 0.1, foot + 3.7, 0.5, m["timber"])
    for x in (-2.0, 2.0):
        y.block(f"gate_strap{x}", (x - 0.4, foot, end - 0.5), (x + 0.4, foot + 3.9, end - 0.28), m["black"], 0.08)
    y.horn("flap", [(-6.8, rail - 0.1, end - 0.7), (-2.0, rail - 0.35, end - 0.75), (3.0, rail - 0.3, end - 0.75), (6.9, rail - 0.1, end - 0.7)], (0.6, 0.74, 0.7, 0.58), m["canvas"], sides=9, steps=3, hollow=True,
           shade=(0.78, 0.85))
    for x in (-4.6, 0.2, 4.8):
        y.turned(f"flap_strap{x}", (x - 0.25, rail - 0.28, end - 0.74), (1, 0, 0), [(0, 0.6), (0.02, 0.88), (0.48, 0.88), (0.5, 0.6)], m["leather"], 9)
        y.beam(f"flap_hang{x}", [(x, rail + 0.2, end - 0.7), (x, rail + 2.1, end - 0.1)], (0.5, 0.14), m["leather"], 0, up=(0, 1, 0))
    y.block("step", (1.9, -3.4, BED_BACK - 1.8), (4.9, -2.8, BED_BACK - 0.35), m["timber"], 0.12)
    for x in (2.3, 4.5):
        y.beam(f"step_iron{x}", [(x, 0.6, BED_BACK + 0.0), (x, -3.0, BED_BACK - 0.9)], (0.45, 0.5), m["black"], 0.08, up=(0, 0, 1))
    # The tilt: three widths of canvas over four bows, two ropes across it, a hide where it tore.
    for i, z in enumerate(CABIN_BOWS):
        y.pipe(f"bow{i}", [(-11.7, rail + 0.2, z), (-11.7, 17.9, z), (-9.3, 18.75, z), (-4.6, 19.3, z), (4.6, 19.3, z), (9.3, 18.75, z), (11.7, 17.9, z), (11.7, rail + 0.2, z)], 0.36, m["black"], bend=1.0,
               sides=7, steps=2)
    half = [(0.0, CABIN_ROOF), (5.2, 19.85), (10.3, 19.1), (12.2, 18.35), (13.0, 17.3), (13.05, 16.1)]
    line = [(-x, h) for x, h in half[:0:-1]] + half
    creases = ((11.6, -4.2, 4.6, -8.2, 0.8, 0.34), (11.6, -13.4, 4.4, -9.6, 0.8, 0.3), (11.6, -14.6, 4.6, -18.0, 0.8, 0.32), (11.8, -27.6, 5.0, -23.4, 0.85, 0.34), (11.4, -28.6, 5.6, -29.8, 0.6, 0.2),
               (-11.6, -4.2, -4.8, -7.8, 0.8, 0.3), (-11.6, -12.6, -4.6, -9.4, 0.8, 0.32), (-11.6, -13.6, -4.4, -17.4, 0.85, 0.34), (-11.8, -27.0, -4.8, -24.0, 0.8, 0.3))
    cloth = Cloth(line, CABIN_BOWS, 1.05, creases, gather=0.2, pitch=2.2, wrinkle=0.16, seed=7.0)
    head = CABIN_BOWS[0] + 0.55
    zs = [(head + 0.2, 1.7), (head + 0.17, 0.9), (head, 0.15)] + [CABIN_BOWS[0] + 0.3 + (CABIN_BOWS[-1] - CABIN_BOWS[0] - 0.6) * j / 32 for j in range(33)]
    zs += [(CABIN_BOWS[-1] - 0.75, 0.15), (CABIN_BOWS[-1] - 1.0, 0.8), (CABIN_BOWS[-1] - 1.05, 1.5)]
    seams = (-10.9, -19.8)
    cloth.sheet(y, "tilt", m["canvas"], zs[::-1], n=24, shade=lambda z: 0.98 if z > seams[0] else 0.84 if z > seams[1] else 0.93)
    for z in seams:
        cloth.seam(y, f"tilt_seam{z}", m["canvas"], z)
    s0, s1, zp = -9.6, -3.4, [-27.9 + 0.62 * j for j in range(9)]
    cloth.sheet(y, "tilt_patch", m["hide"], zp, s0, s1, 8, lift=0.2, thick=0.18, ragged=0.45)
    for i in range(16):   # its stitches
        t = i / 16 * 4
        k, side = t % 1, int(t)
        s, z, ds, dz = ((s0 + (s1 - s0) * k, zp[0], 0, 1), (s1, zp[0] + (zp[-1] - zp[0]) * k, 1, 0), (s1 + (s0 - s1) * k, zp[-1], 0, 1), (s0, zp[-1] + (zp[0] - zp[-1]) * k, 1, 0))[side]
        y.pipe(f"tilt_stitch{i}", [cloth.at(s - ds * 0.42, z - dz * 0.42, 0.26), cloth.at(s + ds * 0.42, z + dz * 0.42, 0.26)], 0.1, m["rope"], sides=4)
    for z in (-7.6, -16.6, -24.6):
        n = 14
        y.pipe(f"tilt_rope{z}", [(-12.25, 15.4, z)] + [cloth.at(-cloth.half + 2 * cloth.half * i / n, z, 0.14) for i in range(n + 1)] + [(12.25, 15.4, z)], 0.15, m["rope"], bend=0.3, sides=4, steps=1)
    # The sides of canvas, rolled up between the stakes; the last on the right hangs down.
    for side, za, zb in ((1, -6.1, -13.1), (1, -14.9, -26.5), (-1, -6.1, -12.1)):
        zm, x = (za + zb) / 2, side * 12.3
        y.horn(f"curtain{side}{za}", [(x, 15.75, za), (x, 15.6, (za + zm) / 2), (x + side * 0.05, 15.7, zm), (x, 15.55, (zb + zm) / 2), (x, 15.75, zb)], (0.6, 0.7, 0.66, 0.72, 0.6), m["canvas"], sides=9, steps=3, hollow=True,
               shade=(0.78, 0.85))
        for z in (za - 1.2, zb + 1.2) if za - zb < 9 else (za - 1.2, zm, zb + 1.2):
            y.turned(f"curtain_strap{side}{z}", (x, 15.68, z - 0.25), (0, 0, 1), [(0, 0.6), (0.02, 0.86), (0.48, 0.86), (0.5, 0.6)], m["leather"], 9)
            y.beam(f"curtain_hang{side}{z}", [(x - side * 0.1, 16.3, z), (side * 11.9, 17.2, z)], (0.5, 0.14), m["leather"], 0, up=(0, 1, 0))
    y.tone(fk.canvas("curtain_down", [(-12.3, 16.9, -26.7), (-12.3, 16.9, -13.7), (-12.65, 12.0, -13.8), (-12.6, 11.7, -26.6)], m["canvas"], 0.0, 0.14, 9, 0.35, 0.5, seed=3), shade=(0.84, 0.88))
    return parts


def build_guns(m):
    """The gun deck: low walls of plates and boards between short stakes along the bed, a bench across its front for three facing back, a chest of
    ammunition; at the back two turret pedestals tied to each other, each gunner on a stool outboard of theirs in a tub hung out past the bed's side, the
    left one's shield the other half of the cab's pale door, the right one's an ochre plate; a chain across the gap between them."""
    parts = []
    y = Yard(parts.append, 52)
    tx, ty, tz = TURRET
    front, foot, wall = BED_FRONT - 0.65, BED_TOP + 0.2, BED_TOP + 4.3
    fore, aft, turn = tz + 4.6, tz - 4.4, 1.5   # the tubs' ends and how far their corners are cut
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        for z in STAKES[side][:2]:
            stake(y, m, side, z, wall + 0.5)
        y.beam(f"wall_rail{side}", [(side * 11.7, wall + 0.1, front + 0.05), (side * 11.7, wall + 0.1, fore + 0.2)], (0.95, 0.7, 0.3), m["iron"], 0.12)
        # The tub: a floor on two irons off the deck's edge, three plates round it.
        x0, x1 = sorted((side * 11.9, side * (TUB_X + 0.3)))
        y.block(f"tub_floor{side}", (x0, BED_TOP - 0.55, aft + 0.5), (x1, BED_TOP, fore - 0.5), m["black"], 0.1)
        for z in (aft + 1.0, fore - 1.0):
            y.beam(f"tub_iron{side}{z}", [(side * 11.2, -0.1, z), (side * (TUB_X + 0.1), BED_TOP - 0.7, z)], (0.6, 0.7, 0.2), m["steel"], 0.1, up=(0, 0, 1))
        for tag, za, zb, h, mat in (("fore", fore, fore - turn, 7.8, "iron"), ("aft", aft, aft + turn, 6.9, "steel")):
            a, b = (side * 11.35, za), (side * (TUB_X + 0.15), zb)
            if (side > 0) != (tag == "fore"):   # a slab faces to the right of its u, seen from above
                a, b = b, a
            y.slab(f"tub_{tag}{side}", (a[0], BED_TOP - 0.7, a[1]), (b[0] - a[0], 0, b[1] - a[1]), (0, 1, 0), cham(0, 0, math.dist(a, b), h - BED_TOP + 0.7, 0), 0.5, m[mat], warp=0.05)
        # The stool.
        gx = side * GUNNER_X
        y.turned(f"stool{side}", (gx, SEAT_TOP - 0.8, tz), (0, 1, 0), [(0, 1.5), (0.1, 1.75), (0.6, 1.75), (0.8, 1.45)], m["hide"], 12)
        y.turned(f"stool_post{side}", (gx, BED_TOP, tz), (0, 1, 0), [(0, 1.3), (0.3, 1.2), (0.45, 0.45), (3.75, 0.45)], m["black"], 9)
        # The pedestal: a bolted plate, a column with four fins, the ring the gun stands on.
        px = side * tx
        y.wall(f"plinth{side}", "+y", BED_TOP - 0.05, cham(px - 2.5, tz - 2.5, px + 2.5, tz + 2.5, 0.8), 0.5, m["iron"], 0.14)
        y.bolts(f"plinth_bolts{side}", [(px + ax * 1.95, BED_TOP + 0.45, tz + az * 1.95) for ax in (-1, 1) for az in (-1, 1)], (0, 1, 0), m["steel"], 0.36)
        y.turned(f"column{side}", (px, BED_TOP + 0.3, tz), (0, 1, 0), [(0, 1.05), (6.4, 0.9), (6.9, 1.7), (7.3, 1.7)], m["steel"], 12)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, s = math.cos(a), math.sin(a)
            y.wedge(f"fin{side}{i}", [(px + c * r - s * w, h, tz + s * r + c * w) for w in (-0.2, 0.2) for r, h in ((0.8, BED_TOP + 0.4), (2.3, BED_TOP + 0.4), (2.3, BED_TOP + 1.0), (0.8, BED_TOP + 4.8))], m["iron"], 0.08)
        y.turned(f"ring{side}", (px, ty - 0.7, tz), (0, 1, 0), [(0, 1.75), (0.1, 1.95), (0.6, 1.95), (0.7, 1.75)], m["iron"], 16)
        y.bolts(f"ring_bolts{side}", [(px + math.cos(math.tau * k / 6) * 1.5, ty, tz + math.sin(math.tau * k / 6) * 1.5) for k in range(6)], (0, 1, 0), m["steel"], 0.26, 0.1)
        y.turned(f"socket{side}", (px, ty, tz), (0, 1, 0), [(0, 0.85), (0.05, 0.85)], m["pit"], 10)
        # The tail plates, the hooks of the chain.
        a, b = sorted((side * 3.0, side * 11.6))
        y.wall(f"tail{side}", "-z", BED_BACK + 0.6, cham(a, foot, b, 6.6, (0, 0, 1.2 if side < 0 else 0, 1.2 if side > 0 else 0)), 0.5, m["steel"] if side < 0 else m["iron"], warp=0.06)
        y.bolts(f"tail_bolts{side}", [(side * x, h, BED_BACK + 0.1) for x, h in ((4.2, 3.2), (10.6, 3.2), (10.6, 5.7))], (0, 0, -1), m["black"], 0.36)
    y.beam("tie", [(-tx + 0.7, 5.6, tz), (tx - 0.7, 5.6, tz)], (0.9, 0.9, 0.3), m["iron"], 0.12)
    for i in range(11):
        t = i / 5 - 1
        y.ring(f"chain{i}", (3.35 * t, 4.5 + 1.2 * t * t, BED_BACK + 0.3), (0.25, 1, 0) if i % 2 else (0, 0.2, 1), 0.38, 0.12, m["steel"], points=8)
    # The tubs' shields.
    pod = fk.Body([(aft + 1.2, 4.0, 0.5, 9.6, 3.0, 9.8), (tz, 4.25, 0.2, 10.0, 3.0, 9.75), (fore - 1.2, 4.0, 0.4, 9.7, 3.0, 9.8)])
    za, zb = aft + 1.3, fore - 1.3
    y.rub(pod.skin("shield_pale", m["ash"], za, zb, -44, 44, 0.5, dz=1.6, da=11, torn=0.35, rng=y.rng), 0)
    for z in (za + 0.35, tz + 0.2, zb - 0.35):
        y.rub(pod.rib(f"shield_rib{z}", m["iron"], z, 0.95, 0.42, -47, 46, da=12, edge=0), 0.16)
    y.wall("shield_ochre", "-x", -TUB_X, cham(aft + turn - 0.2, 1.1, fore - turn + 0.2, 8.2, (0.6, 0.6, 1.2, 0.3)), 0.6, m["ochre"], bevel=0.2, warp=0.08, dents=[(tz + 2.0, 7.6, 3.4, 0.5)], edge=m["steel"],
           fit=(0.05, 0.11, 0.92, 0.9))
    y.wall("shield_bar", "-x", -TUB_X - 0.58, cham(aft + turn, 3.4, fore - turn, 4.4, 0.3), 0.35, m["black"], 0.1)
    y.bolts("shield_bolts", [(-TUB_X - 0.92, 3.9, z) for z in (aft + 2.2, tz, fore - 2.2)], (-1, 0, 0), m["steel"], 0.36)
    # The side walls: on the left boards and a plate, on the right a plate and boards.
    boards(y, "left_boards", "+x", 11.4, (-12.6, front - 0.05), foot, wall - 0.2, 0.5, m["timber"])
    y.wall("left_plate", "+x", 11.5, cham(fore + 0.1, foot, -12.5, wall - 0.05, 0.0), 0.55, m["skin"], warp=0.08, dents=[(-17.0, 5.0, 3.6, 0.35)], edge=m["steel"])
    strap(y, m, "left_strap", 1, 11.9, -9.0, foot + 0.1, wall - 0.3, (3.1, 5.2))
    y.wall("right_plate", "-x", -11.5, cham(-12.2, foot, front - 0.05, wall - 0.05, (0, 0, 0.9, 0)), 0.55, m["steel"], warp=0.08, dents=[(-7.0, 5.0, 3.6, -0.3)])
    boards(y, "right_boards", "-x", -11.4, (fore + 0.1, -12.1), foot, wall - 0.2, 0.5, m["timber"])
    strap(y, m, "right_strap", -1, 11.9, -17.2, foot + 0.1, wall - 0.3, (3.1, 5.2))
    # A canvas for the guns, rolled and tied along the left wall.
    y.horn("cover", [(12.75, wall - 0.1, -7.0), (12.8, wall - 0.3, -10.0), (12.75, wall - 0.15, -12.9)], (0.7, 0.85, 0.72), m["canvas"], sides=10, steps=3, hollow=True, shade=(0.9, 0.95))
    for z in (-8.2, -11.6):
        y.turned(f"cover_strap{z}", (12.76, wall - 0.22, z - 0.2), (0, 0, 1), [(0, 0.7), (0.02, 0.98), (0.38, 0.98), (0.4, 0.7)], m["leather"], 10)
    # The bench, its back to the cab.
    z = DECK_SEAT_Z
    boards(y, "bench_front", "-z", z - 1.7, (-10.2, 10.2), BED_TOP + 0.5, SEAT_TOP - 1.2, 0.5, m["timber"])
    y.block("bench_seat", (-10.4, SEAT_TOP - 1.4, z - 2.4), (10.4, SEAT_TOP - 0.9, z + 2.3), m["timber"], 0.1)
    for x in (-9.6, -3.5, 3.5, 9.6):
        y.block(f"bench_leg{x}", (x - 0.35, BED_TOP - 0.05, z - 1.7), (x + 0.35, SEAT_TOP - 1.3, z + 1.9), m["black"], 0.08)
        y.beam(f"back_post{x}", [(x, BED_TOP + 2.0, z + 2.55), (x, SEAT_TOP + 5.0, z + 2.85)], (0.7, 0.45, 0.2), m["iron"], 0.08, up=(0, 0, 1))
    for i, x in enumerate(SEATS):
        y.block(f"cushion{i}", (x - 3.3, SEAT_TOP - 1.0, z - 2.5), (x + 3.3, SEAT_TOP, z + 2.2), m["hide"], 0.4, worn=0.0)
    boards(y, "backrest", "-z", z + 2.75, (-10.3, 10.3), SEAT_TOP + 1.0, SEAT_TOP + 4.7, 0.5, m["timber"])
    y.tone(fk.canvas("throw", [(1.6, SEAT_TOP + 4.95, z + 2.9), (8.4, SEAT_TOP + 4.95, z + 2.9), (8.7, SEAT_TOP + 1.2, z + 1.9), (1.2, SEAT_TOP + 0.9, z + 1.9)], m["hide"], 0.0, 0.25, 6, 0.25, 0.3, seed=8))
    # The chest, roped down before the pedestals.
    y.block("chest", (-2.9, BED_TOP, -20.0), (2.4, BED_TOP + 2.5, -16.6), m["timber"], 0.14)
    y.block("chest_lid", (-3.05, BED_TOP + 2.45, -20.15), (2.55, BED_TOP + 2.95, -16.45), m["steel"], 0.12)
    for x in (-1.9, 1.4):
        y.block(f"chest_band{x}", (x - 0.35, BED_TOP + 0.05, -20.25), (x + 0.35, BED_TOP + 3.05, -16.35), m["black"], 0.08)
    y.pipe("chest_rope", [(-5.2, BED_TOP + 0.1, -18.3), (-3.15, BED_TOP + 2.95, -18.3), (2.65, BED_TOP + 2.95, -18.3), (4.8, BED_TOP + 0.1, -18.3)], 0.17, m["rope"], bend=0.4, sides=5, steps=1)
    return parts


# --- output -------------------------------------------------------------------------------------------------------------------------------

def show_tints(materials):
    """For the preview only: each material's colour times its tint (the game multiplies it in through the vertex colours)."""
    for mat in materials.values():
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        image = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*mat["tint"], 1.0)
        if image:
            links.new(image.outputs["Color"], mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = (0.6, 0.6, 0.6, 1.0)
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


VIEWS = (((64, 26, 78), ""), ((-68, 30, -74), "-rear"), ((-95, 4, 0), "-side"))


def render_setup():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 900
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=900, location=B((0, GROUND, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    scene.camera = cam


def render(path, views):
    scene = bpy.context.scene
    cam = scene.camera
    for eye, suffix in views:
        cam.location = B(eye)
        cam.rotation_euler = (B((0, 3, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def place(ob, at, turn=0.0):
    """A linked copy of ob at game point at, turned about the game's x (for the preview's belt)."""
    copy = ob.copy()
    copy.data = ob.data
    copy.location = B(at)
    copy.rotation_euler = (turn, 0, 0)
    bpy.context.collection.objects.link(copy)
    return copy


def belt_line(wheels, count):
    """count points evenly along the belt round wheels ((z, y, radius), any order round the loop), as the game runs it (the outer tangents
    and the arcs between them): each (z, y, outward (z, y))."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(wheels, wheels[1:] + wheels[:1]))
    if area < 0:
        wheels = wheels[::-1]

    def outside(a, b):
        wz, wy = b[0] - a[0], b[1] - a[1]
        apart = math.hypot(wz, wy)
        wz, wy = wz / apart, wy / apart
        lean = max(-1.0, min(1.0, (a[2] - b[2]) / apart))
        s = math.sqrt(1 - lean * lean)
        return (wz * lean + wy * s, wy * lean - wz * s)

    n = len(wheels)
    outs = [outside(wheels[i], wheels[(i + 1) % n]) for i in range(n)]
    pieces = []
    for i in range(n):
        a, b, o = wheels[i], wheels[(i + 1) % n], outs[i]
        p, q = (a[0] + o[0] * a[2], a[1] + o[1] * a[2]), (b[0] + o[0] * b[2], b[1] + o[1] * b[2])
        pieces.append(("line", math.dist(p, q), p, q, o))
        nxt = outs[(i + 1) % n]
        sweep = math.atan2(nxt[1], nxt[0]) - math.atan2(o[1], o[0])
        if sweep < 0:
            sweep += 2 * math.pi
        if sweep > 1.5 * math.pi:
            sweep = 0.0
        pieces.append(("arc", sweep * b[2], b, math.atan2(o[1], o[0]), None))
    total = sum(p[1] for p in pieces)
    points = []
    for k in range(count):
        s = total * k / count
        for kind, length, a, b, o in pieces:
            if s > length:
                s -= length
                continue
            if kind == "line":
                t = s / length if length else 0
                points.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, o))
            else:
                ang = b + s / a[2]
                points.append((a[0] + math.cos(ang) * a[2], a[1] + math.sin(ang) * a[2], (math.cos(ang), math.sin(ang))))
            break
    return points


def show_track(shown, gear, side, sprocket, idler, roads, road, links):
    """One side's track in a preview: its wheels where they stand at rest and the belt's links along its line."""
    x = side * TRACK_X
    shown.append(place(gear["madbeep_hog_sprocket"], (x, sprocket[1], sprocket[0])))
    shown.append(place(gear["madbeep_hog_idler"], (x, idler[1], idler[0])))
    mesh, road_y, radius = road
    wheels = [(sprocket[0], sprocket[1], SPROCKET_RADIUS)] + [(z, road_y, radius) for z in sorted(roads, reverse=sprocket[0] > idler[0])]
    wheels.append((idler[0], idler[1], IDLER_RADIUS))
    for z in roads:
        shown.append(place(gear[mesh], (x, road_y, z)))
    for z, y, (oz, oy) in belt_line(wheels, links):
        shown.append(place(gear["madbeep_hog_link"], (x, y, z), math.atan2(-oz, oy)))


def rolling(gear, full):
    """What a running gear rolls on, as the game places it: copies of its wheels and its belts' links at rest."""
    copies = []
    for side in (-1, 1):
        if full:
            show_track(copies, gear, side, FULL_SPROCKET, FULL_IDLER, FULL_ROADS, ("madbeep_hog_roadwheel", ROAD_Y, ROAD_RADIUS), FULL_LINKS)
        else:
            show_track(copies, gear, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, ("madbeep_hog_bogiewheel", BOGIE_Y, BOGIE_RADIUS), HALF_LINKS)
            copies.append(place(gear["madbeep_hog_wheel"], (side * WHEEL_X, WHEEL_Y, FRONT_Z)))
    return copies


def stock_materials():
    """What it is made of: near-black iron and dull steel; one old paint, a faded taupe, on the plates over the engine and the cab, and two odd pieces
    in what they came in (the ochre door, the pale one); timber, hide and canvas where people sit and load; plain dark slabs for the heavy plating."""
    look = {
        "iron": tiled_material("Iron", "wall02.dds", 17, "wall02_n.dds", rough=0.75, metal=0.4, tint=(1.0, 0.98, 0.97)),
        "black": tiled_material("Black", "wall02.dds", 13, "wall02_n.dds", rough=0.8, metal=0.3, tint=(0.67, 0.66, 0.66)),
        "steel": tiled_material("Dull", "basicGate.dds", 20, "basicGate_n.dds", rough=0.6, metal=0.5, tint=(0.44, 0.39, 0.375)),
        "slab": tiled_material("Slab", "Scratch_C_45.dds", 20, "Scratch_C_45_n.dds", rough=0.75, metal=0.4, tint=(0.262, 0.2395, 0.2195)),
        "skin": tiled_material("Skin", "BoneLoop_DIF_WHITE_HI.dds", 18, "Scratch_C_45_n.dds", rough=0.75, metal=0.2, tint=(0.50, 0.515, 0.53)),
        "rust": tiled_material("OldRust", "Corrosion_C_12.dds", 9, "Corrosion_C_12_n.dds", rough=0.85, metal=0.2, tint=(0.19, 0.15, 0.127)),
        "burnt": tiled_material("Burnt", "Corrosion_C_12.dds", 7, "Corrosion_C_12_n.dds", rough=0.85, metal=0.2, tint=(0.20, 0.17, 0.152)),
        "ochre": tiled_material("Ochre", "Scratch_C_13.dds", 14, "Scratch_C_13_n.dds", rough=0.85, metal=0.1, tint=(0.385, 0.30, 0.215)),
        "white": tiled_material("White", "Scratch_C_13.dds", 12, "Scratch_C_13_n.dds", rough=0.8, metal=0.1, tint=(0.49, 0.455, 0.40)),
        "ash": tiled_material("Ash", "Scratch_C_13.dds", 14, "Scratch_C_13_n.dds", rough=0.85, metal=0.1, tint=(0.50, 0.455, 0.395)),
        "works": tiled_material("Works", "RefineryStem_Panel_DIF_HI.dds", 11, "RefineryStem_Panel_NML_HI.dds", rough=0.8, metal=0.3, tint=(0.74, 0.70, 0.66)),
        "timber": tiled_material("Timber", "OldTimber_DIF.dds", 15, "OldTimber_NML.dds", rough=0.9, tint=(0.70, 0.67, 0.60)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 17, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.275, 0.27, 0.255)),
        "hide": tiled_material("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.9, tint=(0.53, 0.485, 0.52)),
        "leather": tiled_material("Strap", "leather.png", 5, own=True, rough=0.9, tint=(0.34, 0.36, 0.38)),
        "rope": tiled_material("Cord", "rope.png", 3, own=True, rough=0.9, tint=(0.40, 0.42, 0.46)),
        "lagging": tiled_material("Lagging", "rope.png", 3.6, own=True, rough=0.9, tint=(0.27, 0.27, 0.29)),
        "tyre": tiled_material("Tyre", "wall02.dds", 9, "wall02_n.dds", rough=0.95, tint=(0.59, 0.59, 0.61)),
        "pit": tiled_material("Pit", "wall02.dds", 9, None, rough=1.0, tint=(0.19, 0.175, 0.16)),
        "glass": tiled_material("Lamp", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.56, 0.51, 0.40)),
        "tail": tiled_material("TailLamp", "engine.png", 30, own=True, rough=0.6, bump=False, tint=(0.46, 0.20, 0.15)),
    }
    look["steel"]["band"] = (0.05, 0.93)   # a yellow edge under it
    return look


def soften(ob):
    """The baked shading and the parts' shades, a little lighter in the crevices than blendkit leaves them: the game's shadows are dark enough."""
    me = ob.data
    ao = me.color_attributes.get("ao")
    if ao:
        for c in ao.data:
            k = ((0.6 + 0.4 * c.color[0]) ** 0.6 - 0.6) / 0.4
            c.color = (k, k, k, 1.0)
    d = me.attributes.get("shade_delta")
    if d:
        for v in d.data:
            v.value = max(0.0, 1 + v.value) ** 0.6 - 1
    return ob


def dirt():
    """The dirt: darker toward the ground and in patches, rust come through the bonnet's paint and the heavy slabs, the canvas of the cab and the troop
    cabin rubbed pale over its bows and dark where water stands between them."""
    raw = fk.grime(GROUND, 9.0, dark=0.6, patch=0.22, size=8.0, seed=3.0)
    base = lambda p: raw(p) ** 0.6
    stained = fk.stain(base, spots=[((3.8, 11.0, 17.0), 1.6, 3.0), ((-3.9, 11.0, 17.0), 1.6, 3.0)], patches=0.16, size=6.5, colour=(0.80, 0.68, 0.58),
                       only=("Skin", "Slab"), seed=4.0)

    def fn(p, name):
        if name != "Canvas":
            return stained(p, name)
        k = base(p)
        cabin = p[2] < BED_FRONT
        if p[1] > (18.4 if cabin else 19.6):
            near = min(abs(p[2] - z) for z in (CABIN_BOWS if cabin else (REAR_Z, 6.2, POST_Z)))
            k *= 0.88 + 0.3 * math.exp(-(near / 1.1) ** 2)
        return k * 1.0, k * 0.985, k * 0.96
    return fn


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepHog"
    look = stock_materials()
    body = join("body", build_body(look))
    bake_vertex_ao(body)
    soften(body)
    soil = dirt()
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_hog_body.mesh"), soil)
    gear = {}
    for name, build in (("madbeep_hog_wheel", build_wheel), ("madbeep_hog_link", build_link), ("madbeep_hog_bogiewheel", build_bogiewheel),
                        ("madbeep_hog_sprocket", build_sprocket), ("madbeep_hog_idler", build_idler),
                        ("madbeep_hog_roadwheel", build_roadwheel)):
        ob = join(name, build(look))
        bake_vertex_ao(ob)
        soften(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"))
        gear[name] = ob
    extras = {}
    for name, build in (("madbeep_hog_halftrack", build_halftrack), ("madbeep_hog_fulltrack", build_fulltrack)):
        ob = join(name, build(look))
        bake_vertex_ao(ob)
        soften(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"), soil)
        extras[name] = ob
    for name, build in () if "--stock" in ARGS else (
            *((f"madbeep_hog_armour_{tier}", lambda m, tier=tier: build_armour(m, tier)) for tier in ("scrap", "plates", "heavy")), ("madbeep_hog_cabin", build_cabin), ("madbeep_hog_guns", build_guns)):
        ob = join(name, build(look))
        bake_vertex_ao(ob)
        soften(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"), soil)
        extras[name] = ob
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_hog.material"), prefix, used, OUT_DIR)

    if ICON_DIR:
        # The running gears' icons show them with their wheels and belts, which the game places itself.
        for name, full in (("halftrack", False), ("fulltrack", True)):
            whole = [place(extras["madbeep_hog_" + name], (0, 0, 0)), *rolling(gear, full)]
            for ob in whole:
                ob.data = ob.data.copy()
            icons_due(join(name, whole), f"madbeep_hog_{name}_rolling")

    if PICTURE:
        picture([body, extras["madbeep_hog_halftrack"]], PICTURE, rolling(gear, False), beneath=[suspension_frame([(FRONT_Z, WHEEL_X - WHEEL_WIDTH / 2, WHEEL_Y)])])

    if PREVIEW:
        # The stock half-track bare; with the scrap plates; with the armour plates and the gun deck; the full track with the heavy plating
        # and the troop cabin; the full track bare.
        show_tints(look)
        render_setup()
        for label, full, shown, views in (("", False, (), VIEWS), ("-scrap", False, ("armour_scrap",), VIEWS),
                                          ("-guns", False, ("armour_plates", "guns"), VIEWS),
                                          ("-full", True, ("armour_heavy", "cabin"), VIEWS), ("-full-bare", True, (), VIEWS[:1])):
            for ob in [*gear.values(), *extras.values()]:
                ob.hide_render = True
            for name in (("fulltrack" if full else "halftrack"), *shown):
                extras["madbeep_hog_" + name].hide_render = False
            copies = rolling(gear, full)
            for c in copies:
                c.hide_render = False
            render(PREVIEW.replace(".png", label + ".png"), views)
            for c in copies:
                bpy.data.objects.remove(c)


main()
