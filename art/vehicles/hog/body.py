"""The Hog's body: tub, bonnet, face, cab, bed."""
import math
import random

from common import formkit as fk
from common.blendkit import steering_wheel
from kits.yardkit import cham, game
from vehicles.hog.form import (BED_BACK, BED_FRONT, BED_TOP, BED_X, BELT_Y, BONNET_Y, CAB_BACK, CAB_FLOOR, COWL_Z, ENGINE, GRILLE_Z, HULL_BOTTOM, HULL_TOP, HULL_X, LAMP,
                               NOSE_X, POST_X, POST_Z, RAIL_X, REAR_Z, SEAT_TOP, SEAT_Z, SEATS, STACK_BACK, STACK_TOP, STACK_X, STACK_Z, STAKES)
from vehicles.hog.plates import Cloth, Yard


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
    """The one headlamp, in a deep bucket held in a fork on the brow, a plate over it against the sun and the sand (its glass where Hog.cs's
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
    # The wheel where the driving pose holds it (Hog.cs's driver's seat point).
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
