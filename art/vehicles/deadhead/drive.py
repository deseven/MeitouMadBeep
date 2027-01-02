"""What drives the Deadhead: the floor its front battery stands on, the tray for the one behind the cab and what holds them down, the socket they are
charged through and the lead for it, the cradle in the front axle and the gear case on the rear one, what comes with a motor, and what closes an axle
without one. build.py writes it; shell.py has the numbers the code has too.
"""
import math
import random

from mathutils import Vector

from common import formkit as fk
from common.blendkit import box, hull, vary
from common.formkit import V, bar, bolts, pipe, revolve, sweep
from vehicles.deadhead.shell import BATTERY, BED_Y, FRONT_Z, GIRDER_X, HUB_Y, MOTOR_Z, POT, REAR_Z, SECOND, block, grained

UP = Vector((0, 1, 0))
DOWN = 1.5                          # how far a motor's underside is under its shaft, which is as high as the hubs
LIES = {"light": 2.46, "medium": 2.79}  # how high over its underside a board across a battery lies
WALL = 11.6                         # the firewall's front
DUCT = 11.97                        # the front motor's cable goes up here, between the firewall and the floor's end
BOX = (1.1, 1.45, 2.85, 12.45)      # the box on the firewall the cables meet in: half width, bottom, top, front
LUG, EAR = (2.72, 1.75), 0.2         # the lug for the front battery's lead to the iron, from the battery: x, z; the lead ends this far beside a lug's middle
WEB = (1.83, -2.75)                 # where the other's lead goes into the girder, from the battery: its y and z
RISE = -8.5                         # the rear motor's cable goes up here, ahead of the bearer
GEAR, FLANGE = -1.86, -12.0         # the rear axle's gear case: its middle, x, and its flange's face, z


def cable(name, points, m, r=0.15, bend=0.5, sides=5, steps=1):
    return pipe(name, points, r, m["cable"], bend, sides, steps)


def hose(name, path, r, mat, sides=5):
    """A round cable through every point of path."""
    pts = [V(p) for p in path]
    u, rows = None, [[] for _ in range(sides)]
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u if u is not None else Vector((1, 0, 0)).cross(t))
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        for k, row in enumerate(rows):
            a = math.tau * k / sides
            row.append(tuple(p + (u * math.cos(a) + v * math.sin(a)) * r))
    return fk._ring_solid(name, rows + rows[:1], mat, False, 0)


def disc(r, n, z=0.0):
    """n points [(y, z)] round (0, z)."""
    return [(r * math.cos(a), z + r * math.sin(a)) for a in (math.tau * k / n for k in range(n))]


def chunk(name, lo, hi, mat, edge=0.06):
    """A box from lo to hi, its edges broken."""
    return fk.bevel(box(name, lo, hi, mat, 0), edge, 1) if edge else box(name, lo, hi, mat, 0)


def slab(name, outline, x0, x1, mat, edge=0.06):
    """The convex hull of an outline [(y, z)] from x0 to x1."""
    return fk.bevel(hull(name, [(x, y, z) for x in (x0, x1) for y, z in outline], mat, 0), edge, 1, 40)


# --- the batteries' places ---------------------------------------------------------------------------------------------------------------------

def rims(add, name, m, lo, hi, y):
    """Flat irons round a tray's boards (their top at y), from lo to hi (x, z)."""
    for x in (lo[0], hi[0]):
        add(bar(f"{name}_side{x}", (x, y + 0.01, lo[1] - 0.13), (x, y + 0.01, hi[1] + 0.13), 0.13, 0.74, m["iron"], edge=0.03))
    for z in (lo[1], hi[1]):
        add(bar(f"{name}_end{z}", (lo[0], y + 0.01, z), (hi[0], y + 0.01, z), 0.13, 0.62, m["iron"], edge=0.03))


def lug(add, name, m, at, along):
    """An iron ear bolted on a tray's rim, with a collar: where a battery's lead to the iron ends (deep enough for a battery that is a little lower)."""
    at, along = V(at), V(along)
    add(block(name, at, (along, UP, along.cross(UP)), (-0.42, -0.06, -0.22), (0.36, 0.07, 0.22), m["frame"], 0))
    add(bolts(f"{name}_bolt", [(tuple(at + along * 0.17 + UP * 0.07), (0, 1, 0))], m["iron"], 0.13, 0.1))
    add(revolve(f"{name}_collar", tuple(at - along * EAR), (0, 1, 0), [(0, 0.21), (0.38, 0.21), (0.42, 0.17)], m["iron"], 8))


def bay(m):
    """The raised floor in the waist, its rear end on the firewall, ahead on a baulk that stands on an iron between the girders: room for the front motor below
    it; behind it the box the cables meet in."""
    parts, rng = [], random.Random(21)
    add = parts.append
    iron, frame = m["iron"], m["frame"]
    bx, by, bz = BATTERY
    top, z0, z1, half = by - 0.03, bz - 4.78, bz + 4.78, 2.65
    add(bar("bay_bearer", (-3.7, -4.3, 18.35), (3.7, -4.3, 18.35), 1.0, 0.66, frame, edge=0.08))
    # Sawn out over the end of the band that comes from under the chin.
    notched = [(-2.3, -3.99), (1.0, -3.99), (1.0, -3.38), (2.3, -3.38), (2.3, top - 0.29), (-2.3, top - 0.29)]
    baulk = fk.bevel(fk.prism("bay_baulk", (0, 0, 18.35), (0, 0, 1), notched, 0.45, m["timber"]), 0.1, 1)
    vary(grained(baulk, (1, 0, 0), 14), rng, (0.8, 0.95))
    add(baulk)
    for s in (-1, 1):
        add(hull(f"bay_bracket{s}", [(s * 1.9 + dx, y, z) for dx in (-0.13, 0.13) for y, z in ((top - 0.28, WALL - 0.1), (top - 0.28, z0 + 0.35), (top - 0.55, z0 + 0.35), (top - 1.05, WALL - 0.1))], frame, 0))
    wide = 2 * half / 4
    for i in range(4):
        x = -half + wide * i
        plank = chunk(f"bay_plank{i}", (x + 0.04, top - 0.3, z0), (x + wide - 0.04, top, z1), m["timber"], 0.05)
        vary(grained(plank, (0, 0, 1), 14), rng, (0.72, 1.0))
        add(plank)
    rims(add, "bay", m, (-half - 0.07, z0 - 0.05), (half + 0.07, z1 + 0.05), top)
    lug(add, "bay_lug", m, (LUG[0], top + 0.38, bz + LUG[1]), (0, 0, 1))
    w, y0, y1, z = BOX
    add(chunk("loom_box", (-w, y0, WALL - 0.05), (w, y1, z - 0.14), m["plate"], 0.08))
    add(chunk("loom_lid", (-w - 0.1, y0 - 0.1, z - 0.15), (w + 0.1, y1 + 0.1, z), iron, 0.05))
    add(bolts("loom_bolts", [((s * (w - 0.12), y, z), (0, 0, 1)) for s in (-1, 1) for y in (y0 + 0.14, y1 - 0.14)], frame, 0.15, 0.1))
    add(revolve("duct", (0, by - 0.75, DUCT), (0, 1, 0), [(0, 0.36), (0.3, 0.36), (0.36, 0.27), (y0 - by + 0.8, 0.27)], frame, 8))
    add(chunk("duct_clip", (-0.62, -0.6, WALL - 0.02), (0.62, -0.25, DUCT + 0.34), frame, 0.04))
    return parts


def rack(m):
    """The tray under the bed behind the cab, hung on two straps from the girder and the bed's rail; where the battery's lead goes into the girder."""
    parts, rng = [], random.Random(22)
    add = parts.append
    bx, by, bz = SECOND
    top, half, long = by - 0.03, 1.62, 2.58
    for i in range(3):
        x, wide = bx - half + 2 * half / 3 * i, 2 * half / 3
        plank = chunk(f"rack_plank{i}", (x + 0.03, top - 0.26, bz - long), (x + wide - 0.03, top, bz + long), m["timber"], 0.05)
        vary(grained(plank, (0, 0, 1), 14), rng, (0.72, 1.0))
        add(plank)
    rims(add, "rack", m, (bx - half - 0.07, bz - long - 0.05), (bx + half + 0.07, bz + long + 0.05), top)
    lug(add, "rack_lug", m, (bx, top + 0.32, bz - long - 0.05), (1, 0, 0))
    low, in_, out = top - 0.45, bx - half - 0.22, bx + half + 0.22
    for z, girder in ((bz + 1.7, -3.3), (bz - 1.7, -2.45)):
        path = [(GIRDER_X + 0.83, girder, z), (GIRDER_X + 0.85, girder - 0.6, z), (in_, girder - 1.3, z), (in_, low, z), (out, low, z), (out, by + 2.5, z), (7.79, -1.7, z), (7.79, -1.33, z)]
        add(sweep(f"rack_strap{z}", path, [(-0.07, -0.24), (0.07, -0.24), (0.07, 0.24), (-0.07, 0.24)], m["frame"], up=(0, 0, 1)))
        add(bolts(f"rack_bolts{z}", [((7.86, -1.53, z), (1, 0, 0)), ((GIRDER_X + 0.9, girder - 0.3, z), (1, 0, 0))], m["iron"], 0.14, 0.12))
    at = (GIRDER_X + 0.2, by + WEB[0], bz + 1.2)
    add(revolve("rack_gland", at, (1, 0, 0), [(0, 0.3), (0.26, 0.3), (0.34, 0.2)], m["frame"], 8))
    return parts


def conduit(m):
    """The pipe the rear motor's cable goes up into: under the planks to the girder."""
    y = BED_Y - 1.0 - 0.28
    return [pipe("conduit", [(0, -2.7, RISE), (0, y, RISE), (GIRDER_X - 0.2, y, RISE)], 0.27, m["frame"], 0.3, 8, 2),
            revolve("conduit_end", (0, -2.78, RISE), (0, 1, 0), [(0, 0.36), (0.26, 0.36), (0.32, 0.28)], m["frame"], 8)]


def charging(m, rng):
    """The socket in the end of the stump's axle, under a flap that keeps the sand out, and the lead for it: coiled in the pot above, its plug over the rim."""
    parts = []
    add = parts.append
    iron, frame = m["iron"], m["frame"]
    c, out = V((-10.95, 2.5, -4.1)), Vector((-1, 0, 0))
    add(revolve("socket_ring", tuple(c), tuple(out), [(-0.1, 1.1), (0.3, 1.06), (0.4, 0.96), (0.4, 0.76), (0.24, 0.72)], frame, 14))
    tilt = math.radians(4)
    face, up = Vector((-math.cos(tilt), math.sin(tilt), 0)), Vector((math.sin(tilt), math.cos(tilt), 0))
    lid = c + Vector((-0.45, 0.02, 0))
    add(revolve("flap", tuple(lid), tuple(face), [(0, 0.92), (0.12, 0.92), (0.18, 0.83)], iron, 14))
    side = face.cross(up)
    add(fk.bevel(block("flap_hinge", lid, (side, up, face), (-0.4, 0.84, -0.14), (0.4, 1.14, 0.2), frame, 0), 0.05, 1))
    add(block("flap_tab", lid, (side, up, face), (-0.2, -1.1, 0.02), (0.2, -0.78, 0.13), iron, 0))
    add(fk.prism("sign", tuple(lid + face * 0.18), tuple(face), [(-0.44, -0.44), (0.44, -0.44), (0.44, 0.44), (-0.44, 0.44)], 0.03, m["sign"]))
    bolt = [(0.07, 0.38), (-0.20, -0.05), (-0.02, -0.05), (-0.07, -0.38), (0.20, 0.05), (0.02, 0.05)]
    add(fk.prism("sign_bolt", tuple(lid + face * 0.22), tuple(face), bolt, 0.03, m["dark"]))
    # The coil: one turn on the other in the pot's mouth, the last one over its rim.
    axis = Vector((0.0, 0.84, -0.54)).normalized()
    foot, (u, v, w) = V(POT) - axis * 5.4, fk._frame(tuple(axis))
    at = lambda r, a, t: foot + w * t + (u * math.cos(a) + v * math.sin(a)) * r
    path = [at(1.19 + rng.uniform(-0.05, 0.05), math.tau * k / 9, 3.72 + 0.34 * k / 9) for k in range(31)]
    path += [at(1.27, math.pi - 0.45, 5.15), at(1.25, math.pi - 0.2, 5.55), at(1.62, math.pi - 0.1, 5.84), at(2.14, math.pi, 5.86), at(2.56, math.pi, 5.66), at(2.72, math.pi, 5.2)]
    end = path[-1] + Vector((-0.02, -1.0, 0.0))
    add(hose("lead", [*path, end], 0.17, m["cable"]))
    add(revolve("plug", tuple(end + UP * 0.1), (0, -1, 0), [(0, 0.19), (0.1, 0.27), (0.62, 0.3), (0.66, 0.4), (1.0, 0.4), (1.06, 0.3)], frame, 10))
    return parts


def held(m, size, second=False):
    """What holds a battery of a size down, round the middle of its underside: a board across it near either end, each drawn down by two rods through the tray; and its
    leads, one to the box (the second's: into the girder), one to the iron. Their lower ends have room for a battery that is a little lower."""
    parts, rng = [], random.Random(23)
    add = parts.append
    half, y, far = 2.25 if size == "light" else 2.35, LIES[size], 0 if size == "light" else 3.05
    for z in (-far - 0.66, far + 0.66):
        board = chunk(f"held_board{z}", (-half - 0.36, y, z - 0.25), (half + 0.36, y + 0.34, z + 0.25), m["timber"], 0.05)
        vary(grained(board, (1, 0, 0), 14), rng, (0.78, 0.95))
        add(board)
        for s in (-1, 1):
            x = s * (half + 0.17)
            add(bar(f"held_rod{s}{z}", (x, -0.55, z), (x, y + 0.6, z), 0.15, 0.15, m["iron"], up=(0, 0, 1), edge=0))
            add(bolts(f"held_nut{s}{z}", [((x, y + 0.36, z), (0, 1, 0))], m["frame"], 0.2, 0.15))
    clamp = lambda x, z: [V((x, y - 0.02, z)), V((x, y + 0.5, z))]
    if second:                                                                              # its x runs to the rear, its z to the left
        ways = [clamp(-1.35, 0) + [(-1.33, y + 0.53, -0.55), (-1.25, y + 0.42, -1.55), (-1.2, WEB[0] + 0.03, -2.1), (-1.2, *WEB)],
                clamp(1.35, 0) + [(2.0, y + 0.44, 0), (2.5, y - 0.3, 0), (2.53, 1.3, -EAR / 2), (2.63, 0.62, -EAR)]]
    else:
        up, back, (lx, lz) = BOX[1] - BATTERY[1], DUCT + 0.08 - BATTERY[2], LUG
        over = [(-1.3, y + 0.5, -far - 0.7), (-0.8, y + 0.42, back + 0.5)] if far else [(-1.3, y + 0.56, -1.0), (-0.9, y - 0.2, -2.4), (-0.72, y - 0.35, -3.9)]
        ways = [clamp(-1.35, -far) + over + [(-0.7, up - 0.3, back), (-0.7, up + 0.55, back)],
                clamp(1.35, far) + ([(1.95, y + 0.46, far - 0.1), (2.66, y - 0.1, far - 0.7)] if far else [(2.0, y + 0.44, 0.03), (2.84, y, 0.08), (2.86, 1.75, 0.5)]) +
                [(lx + 0.05, 1.2, lz - EAR - 0.05), (lx, 0.68, lz - EAR)]]
    for i, way in enumerate(ways):
        add(revolve(f"held_cap{i}", tuple(V(way[0]) - UP * 0.1), (0, 1, 0), [(0, 0.30), (0.32, 0.29), (0.52, 0.17)], m["hide"], 8))
        add(cable(f"held_lead{i}", way, m, 0.13, 0.35))
    return parts


def wedges(m):
    """The boards that keep a light battery in the middle of the big one's place."""
    parts, rng = [], random.Random(24)
    for s in (-1, 1):
        pieces = [bar(f"wedge{s}", (-2.1, 0.27, s * 1.78), (2.1, 0.27, s * 1.78), 0.5, 0.56, m["timber"], edge=0.05)]
        pieces += [bar(f"wedge{s}{x}", (x, 0.22, s * 2.04), (x, 0.22, s * 4.76), 0.5, 0.46, m["timber"], edge=0.05) for x in (-1.7, 1.7)]
        for i, ob in enumerate(pieces):
            vary(grained(ob, (0, 0, 1) if i else (1, 0, 0), 14), rng, (0.72, 0.9))
            parts.append(ob)
    return parts


# --- the axles and their motors --------------------------------------------------------------------------------------------------------------------

def cradle(m, y):
    """The middle of the front axle, its hubs at y: two plates between the ends of its beam, two rails under a motor's feet from one to the other."""
    parts = []
    add = parts.append
    iron, frame = m["iron"], m["frame"]
    outline = [(-2.15, -1.2), (-1.85, -1.55), (0.45, -1.55), (1.15, -0.85), (1.15, 0.85), (0.45, 1.55), (-1.85, 1.55), (-2.15, 1.2)]
    for s in (-1, 1):
        add(slab(f"cradle_plate{s}", [(y + a, FRONT_Z + b) for a, b in outline], s * 2.07, s * 2.35, frame))
        add(bar(f"cradle_rail{s}", (-2.1, y - DOWN - 0.23, FRONT_Z + s * 1.25), (2.1, y - DOWN - 0.23, FRONT_Z + s * 1.25), 0.56, 0.44, iron, edge=0.05))
        add(revolve(f"cradle_bush{s}", (s * 2.3, y, FRONT_Z), (s, 0, 0), [(0, 0.72), (0.22, 0.68), (0.5, 0.46), (0.56, 0.3)], iron, 12))
    return parts


def front_cover(m):
    """What closes the front axle's cradle without a motor: a drum between its plates, for the ends of the two shafts."""
    y = HUB_Y
    return [revolve("cover", (-2.09, y, FRONT_Z), (1, 0, 0), [(0, 1.2), (0.24, 1.2), (0.3, 0.92), (3.88, 0.92), (3.94, 1.2), (4.18, 1.2)], m["iron"], 14),
            bolts("cover_bolts", [((s * 1.84, y + 1.06 * math.cos(a), FRONT_Z + 1.06 * math.sin(a)), (-s, 0, 0)) for s in (-1, 1) for a in (0.8, 2.35, 3.95, 5.5)], m["frame"], 0.13, 0.1)]


def motor_cap(m):
    """The cap over a motor's terminals."""
    return chunk("motor_cap", (-0.63, DOWN + 1.31, -0.38), (0.63, DOWN + 1.68, 0.38), m["hide"], 0.08)


def front_motor(m):
    """What comes with the front motor, round its mount: its feet are bolted to the cradle's rails; its cable, back under the batteries' floor and up into the
    duct (long enough for the lowest axle)."""
    z = DUCT - FRONT_Z
    return [motor_cap(m), cable("motor_cable", [(0, DOWN + 1.54, -0.3), (0, DOWN + 1.56, -1.2), (0, DOWN + 1.5, z), (0, DOWN + 3.7, z)], m, 0.16, 0.7)]


def gear(m, y):
    """The gear case on the rear axle beside its differential, to its flange; the hubs at y."""
    parts = []
    add = parts.append
    add(slab("gear_case", [(y + a, b) for a, b in disc(1.2, 12, REAR_Z)] + [(y + a, FLANGE - 0.15) for a in (-0.95, 0.95)], GEAR - 0.36, GEAR + 0.36, m["iron"], 0.1))
    add(bar("gear_flange", (GEAR, y, FLANGE - 0.2), (GEAR, y, FLANGE), 1.0, 2.24, m["frame"], edge=0.04))
    return parts


def flange(add, m, y, z):
    """The plate that is bolted on the gear case's flange, its back at z."""
    add(bar("flange", (GEAR, y, z + 0.02), (GEAR, y, z + 0.2), 1.0, 2.24, m["frame"], edge=0.04))
    add(bolts("flange_bolts", [((GEAR + dx, y + dy, z + 0.2), (0, 0, 1)) for dx in (-0.3, 0.3) for dy in (-0.97, 0.97)], m["iron"], 0.12, 0.1))


def rear_motor(m):
    """What hangs the rear motor on its axle, round its mount: two irons under its feet, bolted under the differential; the gear case between the two shafts;
    its cable, up into the conduit ahead (long enough for the lowest axle)."""
    parts = []
    add = parts.append
    iron, frame, axle, up = m["iron"], m["frame"], REAR_Z - MOTOR_Z, RISE - MOTOR_Z
    for x in (-1.02, 1.02):
        add(bar(f"arm{x}", (x, -0.14, axle - 1.0), (x, -0.14, 1.6), 0.56, 0.26, frame, edge=0.05))
        add(chunk(f"arm_pad{x}", (x - 0.24, -0.1, axle - 0.7), (x + 0.24, 0.6, axle + 0.4), iron, 0))
        add(bolts(f"arm_bolts{x}", [((x, -0.27, axle + dz), (0, -1, 0)) for dz in (-0.5, 0.2)], iron, 0.15, 0.12))
    back = FLANGE - MOTOR_Z
    flange(add, m, DOWN, back)
    add(slab("motor_gear", [(DOWN + a, b) for a, b in disc(0.86, 12)] + [(DOWN + a, back + 0.15) for a in (-0.84, 0.84)], GEAR - 0.32, GEAR + 0.32, iron, 0.1))
    add(revolve("motor_gear_cap", (GEAR - 0.3, DOWN, 0), (-1, 0, 0), [(0, 0.5), (0.14, 0.48), (0.2, 0.3)], frame, 10))
    add(motor_cap(m))
    add(cable("motor_cable", [(0, DOWN + 1.54, 0.3), (0, DOWN + 1.58, 0.9), (0, DOWN + 1.85, up), (0, DOWN + 3.9, up)], m, 0.16, 0.5))
    return parts


def rear_cover(m):
    """What closes the rear axle's gear case without a motor: a plate on its flange."""
    parts = []
    flange(parts.append, m, HUB_Y, FLANGE)
    parts.append(revolve("cover_boss", (GEAR, HUB_Y, FLANGE + 0.15), (0, 0, 1), [(0, 0.5), (0.18, 0.48), (0.26, 0.32)], m["iron"], 10))
    return parts
