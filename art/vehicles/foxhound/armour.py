"""The Foxhound's scrap armour (build.py): a few pieces of thick plate beaten to shape over what is hit first. Two shields on the frame's
down tubes stand before the rider's legs, the left one cut from an old bottle like the tank, its paint still on, the right one from the
mudguards' plate; a third piece lies over the tank between its hoops; and a keeled one over the front mudguard comes down on both sides of the
tyre and turns with the fork.

Units, axes and origin as in build.py. The shields stand between the engines' cylinders and the front wheel at its full turn.
"""
import math

from common import formkit as fk
from common.blendkit import tiled_material
from vehicles.foxhound.bike import BOTTLE_Y, FRONT_AXLE, GUARD_LIFT, bottle_r, on_arc


def materials():
    """The bottle's paint and its band as they are on a piece that lay about for years: duller than on the tank."""
    return {
        "scrap_paint": tiled_material("ScrapPaint", "Scratch_C_13.dds", 7, "Scratch_C_13_n.dds", rough=0.85, tint=(0.42, 0.40, 0.36)),
        "scrap_band": tiled_material("ScrapBand", "Severe_C_25.dds", 9, "Severe_C_25_n.dds", rough=0.85, tint=(0.40, 0.345, 0.30)),
    }


def shield_z(x):
    """How far ahead the leg shields stand x off the middle: before the down tubes, bent back outwards."""
    return 3.96 - 0.1 * (abs(x) - 1.4) ** 2


def leg_shield(name, side, rows, mat, seed):
    """A leg shield through rows (its height at the inner and at the outer edge, the two edges off the middle), beaten uneven."""
    points = []
    for y0, y1, x0, x1 in rows:
        points.append([(side * (x0 + (x1 - x0) * k / 5), y0 + (y1 - y0) * k / 5, shield_z(x0 + (x1 - x0) * k / 5)) for k in range(6)])
    return fk.crumple(fk.grid(name, points, mat, 0.19, outward=(side * 2.8, -1.2, -9)), 0.1, 1.1, seed)


def build_armour_scrap(m):
    """The pieces on the body: the leg shields and the tank's plate."""
    parts = []
    add = parts.append
    # The left one: a strip of the bottle's band runs across it, between the fourth and the fifth row.
    left = leg_shield("shield_left", 1, ((-3.3, -2.75, 1.78, 3.1), (-2.75, -2.05, 1.72, 3.86), (-1.7, -1.05, 1.7, 4.0), (-0.98, -0.36, 1.7, 4.02), (-0.36, 0.24, 1.7, 3.98),
                                         (0.4, 0.86, 1.72, 3.86), (0.98, 1.2, 1.8, 3.3)), m["scrap_paint"], 4)
    left.data.materials.append(m["scrap_band"])
    for f in left.data.polygons:
        x, y = -f.center.x, f.center.z   # Blender's axes: the game's x turned round, its y up
        if -0.98 + 0.27 * (x - 1.7) < y < -0.36 + 0.26 * (x - 1.7):
            f.material_index = 1
    add(left)
    add(leg_shield("shield_right", -1, ((-3.3, -3.12, 1.74, 3.74), (-2.6, -2.5, 1.7, 3.96), (-1.6, -1.6, 1.7, 4.02), (-0.6, -0.6, 1.7, 4.0), (0.4, 0.2, 1.7, 3.94), (1.12, 0.52, 1.76, 3.42)), m["sheet"], 9))
    # A smaller piece bolted over a hole in the right one.
    patch = [(-2.35, 2.35, 3.72), (-1.75, 2.28, 3.78), (-1.1, 2.4, 3.66)]
    add(fk.crumple(fk.grid("shield_patch", [[(-(x0 + (x1 - x0) * k / 2), y + 0.12 * k, shield_z(x0 + (x1 - x0) * k / 2) + 0.12) for k in range(3)] for y, x0, x1 in patch], m["iron"], 0.12,
                           outward=(-2.8, -1.7, -9)), 0.05, 1.0, 2))
    add(fk.bolts("patch_bolts", [((-x, y, shield_z(x) + 0.13), (-0.2, 0, 1)) for x, y in ((2.55, -2.12), (3.45, -1.95), (2.62, -1.3), (3.42, -1.1))], m["bare"], 0.12, 0.09))
    # Two flat irons from the down tube hold each; the upper right one passes under the eye a sidecar's strut is pinned to.
    for side in (-1, 1):
        for i, (y, tube_x, tube_z) in enumerate(((0.12, 0.98, 4.3) if side > 0 else (-0.62, 1.28, 3.97), (-2.72, 1.44, 3.58))):
            add(fk.bar(f"shield_iron{side}{i}", (side * (tube_x - 0.25), y, tube_z), (side * 3.0, y, shield_z(3.0) - 0.22), 0.12, 0.4, m["iron"], edge=0.0))
            add(fk.bolts(f"shield_bolts{side}{i}", [((side * x, y, shield_z(x) + 0.04), (0.2 * side, 0, 1)) for x in ((2.5, 2.92) if side < 0 and i == 0 else (2.05, 2.85))], m["bare"], 0.17, 0.12))
    # The tank's plate, from its cut end to the filler.
    rows = []
    for z in (0.25, 0.8, 1.35, 1.9, 2.45, 2.98):
        r = bottle_r(z) + 0.24
        rows.append([(r * math.cos(math.radians(a)), BOTTLE_Y + r * math.sin(math.radians(a)), z) for a in (28, 46, 64, 82, 100, 118, 136, 152)])
    add(fk.crumple(fk.grid("tank_plate", rows, m["sheet"], 0.15, outward=(0, -3, 1.5)), 0.07, 0.9, 8))
    out = lambda a: (math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
    add(fk.bolts("tank_plate_bolts", [(((bottle_r(z) + 0.26) * out(a)[0], BOTTLE_Y + (bottle_r(z) + 0.26) * out(a)[1], z), out(a)) for z in (0.8, 2.9) for a in (36, 90, 144)], m["bare"], 0.13, 0.1))
    return parts


def build_armour_scrap_fork(m):
    """The piece on the fork's legs, modelled in place: beaten into a keel down its middle, narrow at its lower end, its sides down over the tyre, wide
    at the top where the tyre turns out under it, bolted through the mudguard."""
    parts = []
    add = parts.append
    over = (0.0, FRONT_AXLE[1] + GUARD_LIFT, FRONT_AXLE[2])
    # Degrees round the wheel, the keel's radius and its height over the flanks, half width, how deep the sides come down.
    rows = []
    for a, r, keel, half, deep in ((8, 4.5, 0.08, 0.76, 0.3), (17, 4.58, 0.2, 1.15, 0.7), (28, 4.56, 0.28, 1.33, 1.2), (40, 4.5, 0.3, 1.38, 1.4), (52, 4.44, 0.28, 1.42, 1.3), (62, 4.38, 0.24, 1.37, 0.85),
                                   (70, 4.33, 0.18, 1.22, 0.45)):
        side = [(half, r - keel - 0.14 - deep), (half - 0.02, r - keel - 0.14 - deep * 0.45), (half - 0.16, r - keel - 0.08), (half * 0.5, r - keel * 0.62)]
        rows.append([on_arc(over, -x, rr, a) for x, rr in side] + [on_arc(over, 0.0, r, a)] + [on_arc(over, x, rr, a) for x, rr in side[::-1]])
    add(fk.crumple(fk.grid("wheel_plate", rows, m["iron"], 0.17, outward=over), 0.07, 1.1, 5))
    out = lambda a: (0, math.sin(math.radians(a)), math.cos(math.radians(a)))
    add(fk.bolts("wheel_plate_bolts", [(on_arc(over, dx, 4.27, a), out(a)) for a in (30, 63) for dx in (-0.78, 0.78)], m["bare"], 0.18, 0.13))
    return parts
