"""The Halo's parts besides its body, which build.py writes: the pipes from each engine to its horn, what its bay takes and the scrap armour, all
more of the same pod: slices of its skin, its frames, planks and hide.

The engines are the shared ones as they are (build_engines.py), so they get no meshes here, only their places (ENGINES). The bay's floor is at y -2, its
ribs' tops at -1.88, between the hoop and the bulkhead; its attachments never stand there together.
"""
import math
import random

from mathutils import Vector

from common import formkit as fk
from common.blendkit import box, hull, vary
from poses import riders
from vehicles.halo.form import BED_Y, FLOOR_Y, HOOP_R, NOSE_Y, REAR, V, adder, along, block, hoop_at, hoop_axes, nose_at, octagon, plank, ring, sheet

# The gun's foot over the hoop's crown, the top of the ring under it, and its gunner's point behind the hoop (Halo.cs's bay slot). The foot stands
# 0.8 over the ring: at a machine gun's steepest tilts its breech clears the ring and its barrel the arm's hose.
GUN, RING_Y, GUNNER = (0.0, 14.4, -4.6), 13.6, (0.0, -1.5, -11.6)


# --- the engines' places and pipes --------------------------------------------------------------------------------------------------------

# Where each light engine stands (the middle of its underside, and how it is turned about y; Halo.cs's OnBearers): on the two bearers, its front
# close to the bulkhead; the thumper, which is twice as long as the smallest, across them.
ENGINES = {"rattler": ((0, BED_Y, -17.5), 0), "twin2": ((0, BED_Y, -17.5), 0), "flattwin": ((0, BED_Y, -17.5), 0), "thumper": ((0, BED_Y, -18.2), 90),
           "four": ((0, BED_Y, -18.9), 0), "flat4": ((0, BED_Y, -18.5), 0), "six": ((0, BED_Y, -19.3), 0)}
# The foot of the riser that every engine's pipes meet in, on the left behind it, the horn's throat, its way and its length (Halo.cs's exhaust is
# at its mouth).
RISER, THROAT, HORN, HORN_LONG = (4.65, -0.8, -20.9), (4.95, 2.5, -20.5), (0.22, 0.42, -0.88), 3.7


def _pipes(engine):
    """An engine's pipes from its ports (enginekit's) to the riser: [(points, radius)], the first one into it."""
    (_, y, z), _ = ENGINES[engine]
    rx, ry, rz = RISER
    if engine == "rattler":
        return [([(0.7, y + 0.75, z - 2.4), (0.7, y + 0.75, -21.1), (rx - 0.6, ry, -21.2), RISER], 0.36)]
    if engine in ("twin2", "flattwin"):
        x, py = (1.92, y + 0.75) if engine == "twin2" else (2.6, y + 0.5)
        return [([(-x, py, z - 2.4), (-x, py, -21.1), (rx - 0.6, ry, -21.2), RISER], 0.34), ([(x, py, z - 2.4), (x, py, -21.15)], 0.34)]
    if engine == "four":
        return [([(-1.5, y + 0.5, z - 2.8), (-1.5, y + 0.55, -22.45), (3.4, y + 0.7, -22.3), RISER], 0.38)]
    # The flat aero engines: a log under each side's stubs, the right one round behind.
    front, back = (z + 0.9, z - 2.9) if engine == "flat4" else (z + 1.7, z - 3.6)
    left = [(3.95, y + 0.6, front), (3.95, y + 0.6, -20.0), RISER]
    right = [(-3.95, y + 0.6, front - 0.7), (-3.95, y + 0.6, back + 0.3), (-3.1, y + 0.6, back - 0.3), (2.6, y + 0.62, back - 0.3), (rx - 0.2, ry, min(back + 1.0, -21.4)), RISER]
    out = [(right, 0.36), (left, 0.36)]
    if engine == "six":
        out.append(([(3.7, y + 0.75, z - 2.17), (4.5, ry, -21.2)], 0.24))
    return out


# The engines that breathe out of the horn; the thumper has a stack of its own.
PIPES = [name for name in ENGINES if name != "thumper"]


def build_exhaust(m, engine):
    """An engine's pipes and the horn they end in, some small rocket's nozzle: a riser behind the engine's left, clamped to the guard rail, and the bell
    on it, pointing back and up, with a stay."""
    parts = []

    def add(ob):
        if ob.data.attributes.get("shade_delta") is None:
            fk.apply(ob)
            vary(ob, rng, (0.9, 1.0))
        parts.append(ob)

    rng = random.Random(5)
    for i, (points, radius) in enumerate(_pipes(engine)):
        add(fk.pipe(f"pipe{i}", points, radius, m["pipe"], bend=0.9, sides=8, steps=3))
        x, y, z = points[0]
        add(fk.revolve(f"sleeve{i}", (x, y, z - 0.25), (0, 0, 1), [(0, radius), (0.05, radius + 0.14), (0.5, radius + 0.14), (0.55, radius)], m["steel"], 10))
    way = Vector(HORN).normalized()
    throat = Vector(THROAT)
    add(fk.pipe("riser", [RISER, (RISER[0], 1.4, RISER[2]), THROAT, tuple(throat + way * 0.6)], 0.46, m["pipe"], bend=1.1, sides=10, steps=4))
    add(fk.revolve("riser_foot", (RISER[0], RISER[1] - 0.5, RISER[2]), (0, 1, 0), [(0, 0.35), (0.1, 0.62), (1.0, 0.62), (1.15, 0.46)], m["steel"], 12))
    add(fk.lined(fk.bell("horn", tuple(throat + way * 0.3), tuple(way), 0.6, 1.55, HORN_LONG - 0.3, m["rust"], 0.3, 0.75, 20), m["pipe"], m["steel"]))
    for i, (t, r, w) in enumerate(((0.35, 0.92, 0.4), (HORN_LONG - 0.42, 1.68, 0.36))):
        profile = [(0, r - 0.35), (0, r - 0.05), (0.06, r), (w - 0.06, r), (w, r - 0.05), (w, r - 0.35), (0, r - 0.35)]
        add(fk.revolve(f"horn_band{i}", tuple(throat + way * t), tuple(way), profile, m["steel"], 20, caps=False))
    # A clamp from the guard rail round the riser, and a stay from the rail's back up to the horn.
    add(hull("riser_clamp", [(x, y, z) for x in (4.0, 5.3) for y in (-1.6, -0.95) for z in (-21.6, -20.4)], m["iron"], 0.12))
    mouth = throat + way * (HORN_LONG * 0.62)
    add(fk.pipe("horn_stay", [(4.0, -1.7, -21.7), (4.6, 0.6, -22.4), tuple(mouth - Vector((0, 1.15, 0)))], 0.15, m["iron"], bend=0.8, sides=6))
    return parts


# --- the bay's attachments ----------------------------------------------------------------------------------------------------------------

def _stay(side):
    """The body's stay on that side, from the hoop's shoulder to the bulkhead's foot (build.py's hoop)."""
    return V(hoop_at(90 - side * 62, HOOP_R - 0.7, -0.7)), V((side * 6.5, -1.5, -14.1))


def build_gunmount(m):
    """The gun mount: a small one of the pod's frames laid flat on the great hoop's crown, a plate in it and on that the turntable for the gun's foot. It
    rests on the arm's yoke and on a block on each shoulder of the hoop, and two braces hold it from behind on the hoop's stays. The gunner sits behind the
    hoop on a trestle, the back against a slab of the pod's skin, the feet on planks, and turns the ring by a wheel on a column, its shaft going up to a
    pinion."""
    parts, rng = [], random.Random(21)
    add = adder(parts, rng)
    (x, gun_y, z), y = GUN, RING_Y
    out_r, under = 3.4, y - 0.62
    add(ring("gun_ring", (x, under, z), (0, 1, 0), 2.85, out_r, 0.7, m["forged"], 28, 0.13))
    add(fk.prism("gun_plate", (x, y - 0.13, z), (0, 1, 0), [(2.95 * math.cos(t), 2.95 * math.sin(t)) for t in (math.tau * k / 28 for k in range(28))], 0.13, m["steel"]))
    add(fk.bolts("gun_plate_bolts", [((x + 2.4 * math.cos(t), y, z + 2.4 * math.sin(t)), (0, 1, 0)) for t in (math.tau * (k + 0.5) / 10 for k in range(10))], m["iron"], 0.22, 0.16))
    h = gun_y - y + 0.05
    add(fk.revolve("gun_table", (x, y - 0.05, z), (0, 1, 0), [(0, 2.0), (0.2, 2.0), (0.26, 1.72), (h - 0.27, 1.4), (h - 0.25, 1.62), (h - 0.05, 1.62), (h, 1.5)], m["iron"], 20))
    for i, (dx, dz) in enumerate(((2.9, 0.42), (0.42, 2.9))):
        add(box(f"gun_cross{i}", (x - dx, under + 0.05 * i, z - dz), (x + dx, y - 0.24 + 0.04 * i, z + dz), m["iron"], 0.08))
    # On the yoke and on the hoop's shoulders.
    add(block("gun_saddle", (0, 12.78, z), (2.2, 0.62, 1.8), m["iron"], chamfer=0.12))
    for side in (-1, 1):
        a = 90 - side * 17
        out, way, axis = hoop_axes(a)
        foot = V(hoop_at(a, HOOP_R - 0.2))
        add(fk.bevel(hull(f"gun_block{side}", [tuple(foot + way * (u * 0.55) + axis * (w * 0.62)) for u in (-1, 1) for w in (-1, 1)]
                          + [(x + side * px, under + 0.05, z + dz) for px in (2.35, 3.3) for dz in (-0.75, 0.75)], m["iron"], 0), 0.1, 1))
        add(fk.bolts(f"gun_block_bolts{side}", [(tuple(foot + axis * 0.62 + V((side * 0.12, 0.45, 0))), tuple(axis)), (tuple(foot - axis * 0.62 + V((side * 0.12, 0.45, 0))), tuple(-axis))],
                     m["steel"], 0.24, 0.2))
        # A brace down to the stay.
        top, (s0, s1) = V((side * 2.15, under + 0.12, z - 2.35)), _stay(side)
        low = s0.lerp(s1, 0.33)
        add(block(f"gun_lug{side}", top, (0.9, 0.7, 0.9), m["iron"], chamfer=0.12))
        add(fk.pipe(f"gun_brace{side}", [tuple(top), tuple(low)], 0.29, m["steel"], sides=8))
        way = (s1 - s0).normalized()
        across = way.cross(V((side, 0, 0))).normalized()
        add(block(f"gun_clamp{side}", low, (1.0, 1.05, 1.0), m["iron"], (way, across, way.cross(across)), 0.13))
        add(fk.bolts(f"gun_clamp_bolts{side}", [(tuple(low + way * d + across * 0.52), tuple(across)) for d in (-0.28, 0.28)], m["steel"], 0.17, 0.14))
    # The wheel, its box and the shaft up to the pinion under the ring.
    hub, normal, up = (V(p) for p in riders.wheel(GUNNER, 1.7))
    left = V((1, 0, 0))
    add(fk.sweep("train_wheel", [tuple(hub + left * (1.7 * math.cos(t)) + up * (1.7 * math.sin(t))) for t in (math.tau * k / 24 for k in range(24))], octagon(0.34, 0.34, 0.1), m["steel"],
                 closed=True, up=tuple(normal)))
    for k in range(5):
        t = math.tau * k / 5 - math.pi / 2
        add(fk.bar(f"train_spoke{k}", tuple(hub), tuple(hub + left * (1.62 * math.cos(t)) + up * (1.62 * math.sin(t))), 0.3, 0.16, m["steel"], up=tuple(normal), edge=0))
    add(fk.revolve("train_hub", tuple(hub - normal * 0.3), tuple(normal), [(0, 0.42), (0.5, 0.42), (0.62, 0.28)], m["iron"], 10))
    add(fk.revolve("train_grip", tuple(hub - up * 1.7 + normal * 0.1), tuple(normal), [(0, 0.12), (0.12, 0.24), (0.8, 0.27), (0.95, 0.16)], m["timber"], 8))
    gear = hub - normal * 1.35
    add(fk.pipe("train_axle", [tuple(hub), tuple(gear)], 0.2, m["steel"], sides=6))
    add(block("train_box", gear, (1.25, 1.4, 1.3), m["iron"], chamfer=0.2))
    add(fk.pipe("train_shaft", [(0, gear.y + 0.5, gear.z), (0, under - 0.02, gear.z)], 0.17, m["steel"], sides=6))
    add(fk.revolve("train_pinion", (0, under - 0.42, gear.z), (0, 1, 0), [(0, 0.35), (0.06, 0.55), (0.36, 0.55), (0.42, 0.35)], m["iron"], 12))
    add(fk.pipe("train_column", [(0, gear.y - 0.5, gear.z), (0, FLOOR_Y + 0.2, -5.05)], 0.27, m["iron"], sides=8))
    add(block("train_foot", (0, FLOOR_Y + 0.15, -5.05), (1.5, 0.5, 1.3), m["iron"], chamfer=0.12))
    # The planks under the gunner's feet, on the floor's ribs, the column between them.
    fy = GUNNER[1]
    for i, (z0, z1) in enumerate(((-7.3, -5.95), (-4.55, -3.4), (-3.33, -2.2))):
        w = 2.95 + (0.12, -0.1, 0.06)[i]
        add(plank(f"foot_plank{i}", (-w, FLOOR_Y + 0.1, z0), (w, fy, z1), m["timber"], 0, rng, 0.07))
        add(fk.bolts(f"foot_bolts{i}", [((s * (w - 0.4), fy, (z0 + z1) / 2), (0, 1, 0)) for s in (-1, 1)], m["iron"], 0.18, 0.1))
    _gunner_seat(m, add, rng)
    _rounds_box(m, add, rng)
    return parts


def _gunner_seat(m, add, rng):
    x, y, z = GUNNER
    top = y + 4.5
    for side in (-1, 1):
        s = x + side * 1.95
        add(fk.bar(f"seat_rail{side}", (s, top - 1.05, z - 0.75), (s, top - 1.05, z + 3.7), 0.4, 0.5, m["iron"]))
        for name, (z1, z0) in (("front", (z + 3.2, -9.6)), ("back", (z - 0.45, -12.2))):
            add(fk.bar(f"seat_leg_{name}{side}", (s, top - 1.1, z1), (side * 2.6, FLOOR_Y + 0.1, z0), 0.36, 0.5, m["iron"], up=(side, 0, 0)))
            add(block(f"seat_foot_{name}{side}", (side * 2.7, FLOOR_Y + 0.2, z0), (1.3, 0.24, 1.0), m["iron"], chamfer=0.06))
    for i, zz in enumerate((-9.25, -12.12)):
        add(fk.bar(f"seat_tie{i}", (-2.35, 0.2, zz), (2.35, 0.2, zz), 0.3, 0.36, m["iron"]))
    add(plank("seat_board", (x - 2.2, top - 0.85, z - 0.55), (x + 2.2, top - 0.6, z + 3.85), m["timber"], 0, rng))
    add(box("seat_cushion", (x - 2.1, top - 0.66, z - 0.4), (x + 2.1, top, z + 3.7), m["hide_dark"], 0.3))
    # The back: a slab of the pod's skin bent round the gunner, on an iron up its middle, hide laced over its front.
    lean, r = math.tan(math.radians(5)), 3.7
    line = lambda h: z - 0.42 - (h - top - 1.5) * lean

    def at(a, h, d=0.0):
        t = math.radians(a)
        return x + (r + d) * math.sin(t), h, line(h) - 0.62 + r - (r + d) * math.cos(t)
    us = [-47 + 94 * k / 12 for k in range(13)]
    tops = (4.2, 5.0, 5.5, 6.1, 6.35, 6.6, 6.7, 6.55, 6.65, 6.2, 5.3, 5.2, 4.0)
    skin = sheet("seat_shell", at, us, lambda a: (top - 0.7, top + tops[min(12, round((a + 47) / 94 * 12))]), 6, m["paint"], 0.0, (x, top + 3, z + 4))
    fk.crumple(skin, 0.1, 3.0, 13.0)
    fk._solid(skin, 0.32)
    add(fk.lined(skin, m["inner"], m["rust"]))
    pad = sheet("seat_pad", lambda a, h: at(a, h, -0.38 - 0.1 * math.cos(math.radians(a * 2.4))), [-31 + 62 * k / 6 for k in range(7)], lambda a: (top + 0.15, top + 5.3 - 0.4 * abs(a / 31) ** 3), 4,
                m["hide"], 0.42, (x, top + 3, z + 4))
    add(fk.bevel(pad, 0.12, 2))
    iron = [at(0, h, 0.12) for h in (top - 1.2, top + 1, top + 3, top + 5, top + 6.3)]
    add(fk.sweep("seat_iron", iron, [(-0.42, -0.02), (0.42, -0.02), (0.42, 0.16), (0.16, 0.2), (0.16, 0.62), (-0.16, 0.62), (-0.16, 0.2), (-0.42, 0.16)], m["iron"], up=(0, 0, -1)))
    add(fk.bolts("seat_iron_bolts", [((s * 0.3, h, at(0, h, 0.28)[2]), (0, 0, -1)) for h in (top + 0.6, top + 2.6, top + 4.6) for s in (-1, 1)], m["steel"], 0.13, 0.1))
    for side in (-1, 1):
        add(fk.pipe(f"seat_prop{side}", [(side * 0.3, top + 2.4, at(0, top + 2.4, 0.5)[2]), (side * 1.5, 2.75, -14.62)], 0.2, m["iron"], sides=6))
        add(block(f"seat_prop_foot{side}", (side * 1.5, 2.9, -14.62), (0.9, 0.4, 0.7), m["iron"], chamfer=0.08))


def _rounds_box(m, add, rng):
    """The gun's box on the floor at the gunner's left: planks in two iron straps, a hide strap over its lid."""
    x0, x1, y0, y1, z0, z1 = 3.7, 6.15, FLOOR_Y + 0.13, 0.35, -11.9, -8.2
    h = (y1 - y0) / 2
    for i in range(2):
        add(plank(f"rounds_side{i}", (x0, y0 + h * i + 0.01, z0), (x1, y0 + h * (i + 1) - 0.01, z1), m["timber"], 2, rng))
    add(plank("rounds_lid", (x0 - 0.1, y1, z0 - 0.1), (x1 + 0.1, y1 + 0.24, z1 + 0.1), m["timber"], 2, rng))
    for i, zz in enumerate((z0 + 0.7, z1 - 0.7)):
        for name, lo, hi in (("in", (x0 - 0.09, y0, zz - 0.22), (x0 + 0.02, y1 - 0.02, zz + 0.22)), ("out", (x1 - 0.02, y0, zz - 0.22), (x1 + 0.09, y1 - 0.02, zz + 0.22)),
                             ("top", (x0 - 0.14, y1 + 0.03, zz - 0.2), (x1 + 0.14, y1 + 0.3, zz + 0.2))):
            add(box(f"rounds_strap_{name}{i}", lo, hi, m["iron"], 0.03))
    add(block("rounds_hasp", (x0 - 0.12, y1 - 0.1, (z0 + z1) / 2), (0.16, 0.7, 0.5), m["steel"], chamfer=0.04))


def build_seats(m):
    """The bench: a wide slice of the pod's skin bent round two people like a sofa's back, on three of the pod's ribs that stand on the floor, a roll of
    hide along its edge; planks before it on two trestles, hides on both."""
    parts, rng = [], random.Random(22)
    add = adder(parts, rng)
    r, zc, lean = 7.0, -4.45, math.tan(math.radians(5))

    def at(a, y, d=0.0):
        t = math.radians(a)
        return (r + d) * math.sin(t), y, zc - (r + d) * math.cos(t) - (y - 1.5) * lean

    tops = [(-66, 1.9), (-58, 2.5), (-50, 4.2), (-42, 5.6), (-34, 6.2), (-26, 6.45), (-18, 6.4), (-10, 6.1), (-2, 6.0), (6, 6.1), (14, 6.35), (22, 6.5), (30, 6.4), (37, 6.1), (44, 5.0), (51, 3.9), (58, 2.4), (66, 1.7)]
    top = dict(tops)
    skin = sheet("bench_shell", at, [a for a, _ in tops], lambda a: (-1.1, top[a]), 6, m["paint"], 0.0, (0, 3, zc))
    # Its hollow side is the pod's inside.
    fk.crumple(skin, 0.1, 3.5, 17.0)
    fk._solid(skin, 0.34)
    add(fk.lined(skin, m["inner"], m["rust"]))
    add(fk.pipe("bench_roll", [at(a, top[a] + 0.02, -0.12) for a in (-42, -34, -26, -18, -10, -2, 6, 14, 22, 30, 37)], 0.42, m["hide"], bend=0.5, sides=8, steps=2))
    for i, a in enumerate((-38, -22, -6, 10, 26, 34)):
        x, y, z = at(a, 6.1 if abs(a) > 30 else 6.3, -0.12)
        way = V(at(a + 2, 0)) - V(at(a - 2, 0))
        add(ring(f"bench_tie{i}", tuple(V((x, y, z)) - way.normalized() * 0.1), tuple(way), 0.38, 0.52, 0.2, m["cord"], 8, 0.03))
    for i, a in enumerate((-40, 2, 41)):
        t = math.radians(a)
        path = [at(a, y, 0.02) for y in (FLOOR_Y + 0.05, 0.0, 2.0, 4.0, 5.7)]
        add(fk.sweep(f"bench_rib{i}", path, [(-0.42, -0.04), (0.42, -0.04), (0.42, 0.16), (0.16, 0.2), (0.16, 0.66), (-0.16, 0.66), (-0.16, 0.2), (-0.42, 0.16)], m["iron"], up=(math.sin(t), 0, -math.cos(t))))
        x, _, z = at(a, 0, 0.3)
        add(block(f"bench_rib_foot{i}", (x, FLOOR_Y + 0.14, z + 0.05), (1.5, 0.3, 1.5), m["iron"], ((math.cos(t), 0, math.sin(t)), (0, 1, 0), (-math.sin(t), 0, math.cos(t))), 0.08))
        add(fk.bolts(f"bench_rib_bolts{i}", [(at(a + da, y, 0.2), (math.sin(t), 0, -math.cos(t))) for y in (0.6, 2.8, 5.0) for da in (-2.4, 2.4)], m["steel"], 0.15, 0.1))
    # The planks on their trestles, and the hides.
    for i, (z0, z1, half) in enumerate(((-7.35, -6.3, 5.85), (-8.45, -7.42, 5.6), (-9.6, -8.52, 4.9))):
        k = (0.08, -0.06, 0.1)[i]
        add(plank(f"bench_plank{i}", (-half + k, -1.02, z0), (half + k, -0.62, z1), m["timber"], 0, rng))
    for side in (-1, 1):
        x = side * 3.4
        for name, z0, z1 in (("front", -6.75, -7.0), ("back", -9.3, -9.6)):
            add(fk.bar(f"bench_leg_{name}{side}", (x, -1.05, z0), (x, FLOOR_Y + 0.12, z1), 1.3, 0.3, m["iron"], up=(0, 0, 1)))
        add(fk.bar(f"bench_rail{side}", (x, -1.18, -6.35), (x, -1.18, -9.75), 0.9, 0.3, m["iron"]))
        x = side * 3.1
        add(box(f"bench_cushion{side}", (x - 2.35, -0.66, -9.75), (x + 2.35, 0.0, -6.15), m["hide_dark"], 0.27))
        mid = side * 28
        pad = sheet(f"bench_pad{side}", lambda a, y: at(a, y, -0.52 - 0.12 * math.cos(math.radians((a - mid) * 5))), [mid - 17 + 34 * k / 6 for k in range(7)],
                    lambda a: (0.1, 5.35 - 0.5 * abs((a - mid) / 17) ** 3), 4, m["hide"], 0.42, (0, 3, zc))
        add(fk.bevel(pad, 0.12, 2))
    return parts


def build_cargo(m):
    """The trunk: a chest of planks in iron straps across the bay on two baulks, its barrel lid a slice of the pod's skin on two of its ribs, two ropes over
    it to the floor's rings."""
    parts, rng = [], random.Random(23)
    add = adder(parts, rng)
    half, z0, z1, y0, y1 = 5.75, -12.75, -5.95, -1.2, 2.3
    zm, deep = (z0 + z1) / 2, (z1 - z0) / 2
    rise = 2.05
    r = (deep * deep + rise * rise) / (2 * rise)
    a1 = math.degrees(math.asin(deep / r))

    def lid(x, a, d=0.0):
        t = math.radians(a)
        return x, y1 + rise - r + (r + d) * math.cos(t), zm + (r + d) * math.sin(t)

    for side in (-1, 1):
        add(plank(f"chest_baulk{side}", (side * 3.6 - 0.55, FLOOR_Y + 0.12, z0 + 0.3), (side * 3.6 + 0.55, y0, z1 - 0.3), m["timber"], 2, rng, 0.08))
    add(box("chest_bottom", (-half + 0.1, y0 + 0.08, z0 + 0.1), (half - 0.1, y0 + 0.34, z1 - 0.1), m["timber"], 0))
    n = 4
    h = (y1 - y0) / n
    for i in range(n):
        lo, hi = y0 + h * i + 0.02, y0 + h * (i + 1) - 0.02
        for name, a, b in (("front", (-half, lo, z1 - 0.32), (half, hi, z1 + rng.uniform(-0.03, 0.03))), ("back", (-half, lo, z0 + rng.uniform(-0.03, 0.03)), (half, hi, z0 + 0.32)),
                           ("left", (half - 0.32, lo, z0 + 0.33), (half + rng.uniform(-0.03, 0.03), hi, z1 - 0.33)), ("right", (-half + rng.uniform(-0.03, 0.03), lo, z0 + 0.33), (-half + 0.32, hi, z1 - 0.33))):
            add(plank(f"chest_{name}{i}", a, b, m["timber"], 0 if name in ("front", "back") else 2, rng))
    # The lid: its two ends of plank, the skin over them, ribs that go on down the front and the back as straps.
    ends = [(-a1 + 2 * a1 * k / 10) for k in range(11)]
    for side in (-1, 1):
        add(fk.prism(f"lid_end{side}", (side * (half - 0.22), 0, 0), (1, 0, 0), [(-z, y) for _, y, z in (lid(0, a, -0.1) for a in ends)], 0.2, m["timber"]))
    us = [-half - 0.2 + (2 * half + 0.4) * k / 10 for k in range(11)]
    torn = [0.0, 1.2, 0.4, 0.0, 0.0, 0.7, 0.0, 0.0, 1.5, 0.3, 0.0]
    skin = fk.grid("lid", [[lid(x, -a1 - 2.0 + torn[k] + (2 * a1 + 4.0 - torn[k] * 1.4) * j / 9, 0.3) for k, x in enumerate(us)] for j in range(10)], m["paint"], outward=(0, y1 - 3, zm))
    fk.crumple(skin, 0.08, 3.0, 23.0)
    fk._solid(skin, 0.3)
    add(fk.lined(skin, m["inner"], m["rust"]))
    strap = [(-0.45, -0.04), (0.45, -0.04), (0.45, 0.1), (0.3, 0.18), (-0.3, 0.18), (-0.45, 0.1)]
    for i, x in enumerate((-3.6, 0.0, 3.6)):
        path = [lid(x, a, 0.32) for a in ends]
        add(fk.sweep(f"lid_rib{i}", path, strap, m["iron"], up=(0, 1, 0)))
        for name, z, s in (("front", z1, 1), ("back", z0, -1)):
            add(box(f"chest_strap_{name}{i}", (x - 0.4, y0 - 0.02, min(z - s * 0.05, z + s * 0.13)), (x + 0.4, y1 - 0.12, max(z - s * 0.05, z + s * 0.13)), m["iron"], 0.04))
            add(fk.bolts(f"chest_nails_{name}{i}", [((x, y, z + s * 0.13), (0, 0, s)) for y in (y0 + 0.5, y0 + 1.6, y0 + 2.7)], m["steel"], 0.15, 0.1))
        add(fk.bolts(f"lid_bolts{i}", [(lid(x, a, 0.5), (0, math.cos(math.radians(a)), math.sin(math.radians(a)))) for a in (-0.72 * a1, -0.25 * a1, 0.25 * a1, 0.72 * a1)], m["steel"], 0.15, 0.1))
    for sx in (-1, 1):
        for name, z, s in (("front", z1, 1), ("back", z0, -1)):
            x = sx * half
            add(hull(f"chest_corner_{name}{sx}", [(x + sx * 0.12 - sx * dx, y, z + s * 0.12 - s * dz) for y in (y0 - 0.02, y1 - 0.1) for dx, dz in ((0, 0), (0.95, 0), (0, 0.95))], m["iron"], 0.03))
        # A rope through each end for a handle.
        add(fk.pipe(f"chest_handle{sx}", [(sx * (half - 0.05), 1.15, zm - 1.0), (sx * (half + 0.45), 0.75, zm - 0.6), (sx * (half + 0.5), 0.55, zm), (sx * (half + 0.45), 0.75, zm + 0.6), (sx * (half - 0.05), 1.15, zm + 1.0)],
                    0.16, m["cord"], bend=0.4, sides=6, steps=2))
    for i, x in enumerate((-1.9, 1.9)):
        add(fk.sweep(f"chest_hasp{i}", [lid(x, a1 - 24, 0.35), lid(x, a1 - 12, 0.36), lid(x, a1 + 1, 0.4), (x, y1 - 0.35, z1 + 0.16), (x, y1 - 1.15, z1 + 0.12)],
                     [(-0.36, -0.07), (0.36, -0.07), (0.36, 0.07), (-0.36, 0.07)], m["steel"], up=(0, 0.7, 0.7)))
        add(fk.pipe(f"chest_pin{i}", [(x - 0.6, y1 - 0.8, z1 + 0.26), (x + 0.6, y1 - 0.8, z1 + 0.26)], 0.11, m["iron"], sides=6))
    # Two ropes over it from ring to ring.
    for side in (-1, 1):
        x = side * 4.85
        over = [lid(x, a, 0.42) for a in (-a1, -0.6 * a1, -0.2 * a1, 0.2 * a1, 0.6 * a1, a1)]
        path = [(side * 6.15, FLOOR_Y + 0.4, -12.95), (x + side * 0.05, y1 - 0.2, z0 - 0.2), *over, (x + side * 0.05, y1 - 0.2, z1 + 0.2), (side * 6.15, FLOOR_Y + 0.4, -3.75)]
        add(fk.pipe(f"lash{side}", path, 0.17, m["cord"], bend=0.35, sides=6, steps=2))
        for name, zz, d in (("front", -3.8, -0.35), ("back", -12.95, 0.3)):
            add(block(f"lash_knot_{name}{side}", (side * 6.1, FLOOR_Y + 0.55, zz + d * 0.4), (0.5, 0.45, 0.6), m["cord"], chamfer=0.12))
    return parts


# --- the scrap armour ---------------------------------------------------------------------------------------------------------------------

def _shell(m, add, name, at, spots, low, seed, mat="paint", rows=5, thickness=0.34, inside=(0, 0, 0), slit=None, step=4.0):
    """A piece of the pod's skin over at(u, v): from low to the line through spots (u, v), hammered, its cut edges rusty; no column wider than step."""
    line, top = along(*spots)
    us = [line[0]]
    for u in line[1:]:
        n, last = max(1, math.ceil((u - us[-1]) / step)), us[-1]
        us += [last + (u - last) * k / n for k in range(1, n + 1)]
    skin = sheet(name, at, us, lambda u: (low(u) if callable(low) else low, top(u)), rows, m[mat], 0.0, inside)
    fk.crumple(skin, 0.11, 3.2, seed)
    fk._solid(skin, thickness)
    fk.lined(skin, m["inner"], m["rust"])
    if slit is not None:
        fk.cut(skin, slit)
    add(skin)


def build_armour_scrap(m):
    """The scrap armour, all of it more pieces of the pod: a visor in two halves on the nose's collar with a slit for the driver, a door over the hole in the
    dome, a shell at each rider's side and a skirt below the driver's (ahead of the shells one still climbs in), and shells over the hind wheels."""
    parts, rng = [], random.Random(24)
    add = adder(parts, rng)
    _visor(m, add)
    _door(m, add)
    _sides(m, add)
    _wheel_shells(m, add)
    return parts


def _visor(m, add):
    rise, back = 3.7, 2.7
    n = math.hypot(rise, back)

    def at(a, t, d=0.0):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        r = 7.72 + rise * t + d * back / n
        return r * c, NOSE_Y + r * s, 11.75 - back * t + d * rise / n

    def way(a):
        return V((math.cos(math.radians(a)) * back, math.sin(math.radians(a)) * back, rise)).normalized()

    x, y = -4.0, 7.9
    a = 90 + math.degrees(math.atan2(-x, y - NOSE_Y))
    t = (math.hypot(x, y - NOSE_Y) - 7.72) / rise
    slot = fk.prism("visor_slit", at(a, t), tuple(way(a)), fk.slit(2.8, 0.62, 0.8, 2), 1.2)
    _shell(m, add, "visor_right", at, ((100, 0.98), (102.2, 1.1), (117, 1.16), (118.2, 1.02), (125.5, 1.0), (127, 0.8), (134.5, 0.68), (136, 0.47), (145, 0.4), (148.5, 0.08)), 0.0, 31.0, inside=(0, 6, -20), slit=slot)
    _shell(m, add, "visor_left", at, ((32.5, 0.06), (36, 0.36), (45, 0.5), (48, 0.71), (57.5, 0.76), (59, 0.63), (62, 0.66), (63, 0.8), (75, 0.86), (79.5, 0.66)), 0.0, 33.0, inside=(0, 6, -20))
    flat = [(-0.42, -0.1), (0.42, -0.1), (0.42, 0.1), (-0.42, 0.1)]
    for i, (a, end) in enumerate(((101.7, 0.98), (128, 0.68), (72, 0.72), (47, 0.46))):
        path = [at(a, t, -0.47) for t in (-0.12, 0.3 * end, 0.65 * end, end)]
        add(fk.sweep(f"visor_iron{i}", path, flat, m["iron"], up=tuple(way(a))))
        add(fk.bolts(f"visor_bolts{i}", [(at(a, t, 0.0), tuple(way(a))) for t in (0.12, 0.5 * end, 0.94 * end)], m["steel"], 0.2, 0.15))


def _door(m, add):
    lift = 0.74
    at = lambda z, a, d=0.0: nose_at(z, a, lift + d)[0]
    _shell(m, add, "locker_door", at, ((13.45, 146), (14.1, 151.5), (17.6, 153.5), (18.5, 147)), 121.5, 37.0, rows=6, thickness=0.3, inside=(0, NOSE_Y, 15.5), step=0.9)
    for i, z in enumerate((14.7, 17.35)):
        path = [nose_at(z, a, d)[0] for a, d in ((109, 0.1), (114, 0.12), (118.5, 0.3), (122, lift + 0.08), (130, lift + 0.08), (139, lift + 0.08))]
        add(fk.sweep(f"door_strap{i}", path, [(-0.09, -0.4), (0.09, -0.4), (0.09, 0.4), (-0.09, 0.4)], m["iron"], up=(0, 0, 1)))
        p, _ = nose_at(z, 119.5, 0.5)
        add(fk.revolve(f"door_pin{i}", (p[0], p[1], z - 0.55), (0, 0, 1), [(0, 0.14), (0.05, 0.24), (1.05, 0.24), (1.1, 0.14)], m["steel"], 8))
        add(fk.bolts(f"door_bolts{i}", [(at(z, a, 0.15), tuple(nose_at(z, a)[1])) for a in (125, 135)] + [(nose_at(z, 111, 0.18)[0], tuple(nose_at(z, 111)[1]))], m["steel"], 0.17, 0.12))
    p, n = nose_at(16.1, 149, lift + 0.1)
    add(block("door_hasp", p, (1.1, 0.22, 1.5), m["steel"], ((0, 0, 1), n, V((0, 0, 1)).cross(n)), 0.06))


def _sides(m, add):
    """The shells at the riders' sides: outside the strap on the driver's, lapped over the flank's ribs on the passenger's."""
    def at(side, lift):
        def fn(z, a, d=0.0):
            k = 8.1 + lift + d - 0.022 * max(0.0, z)
            return side * k * math.cos(math.radians(a)), 0.3 + k * math.sin(math.radians(a)), z
        return fn

    right, left = at(-1, 0.98), at(1, 0.86)
    _shell(m, add, "side_right", right, ((-0.2, 23), (0.5, 28), (2.6, 29), (3.0, 25), (4.1, 24), (4.7, 15), (5.3, 12)), -14.5, 41.0, rows=6, inside=(0, 0.3, 3), step=0.8)
    _shell(m, add, "skirt_right", right, ((4.9, -4.5), (5.3, -2.6), (8.2, -2.0), (8.6, -4.0), (10.5, -4.6), (10.9, -6.5)), -17.5, 43.0, rows=3, inside=(0, 0.3, 8), mat="inner", step=1.0)
    _shell(m, add, "side_left", left, ((2.2, 22), (2.8, 26), (5.4, 27), (5.9, 22), (6.9, 20.5), (7.5, 9)), -7, 47.0, rows=6, inside=(0, 0.3, 5), step=0.8)
    flat = [(-0.36, -0.12), (0.36, -0.12), (0.36, 0.12), (-0.36, 0.12)]
    for i, (fn, z, a0, a1) in enumerate(((right, 1.0, -19.5, 23), (right, 4.1, -19.5, 15), (right, 9.6, -19.5, -7), (left, 3.2, -4, 21), (left, 6.4, -4, 16))):
        k = max(2, round((a1 - a0) / 8))
        side = -1 if fn is right else 1
        add(fk.sweep(f"side_iron{i}", [fn(z, a0 + (a1 - a0) * j / k, -0.47) for j in range(k + 1)], flat, m["iron"], up=(side, 0, 0)))
        spots = (-12, 2, 17) if (i, side) == (0, -1) else (-12, 2, 11) if i == 1 else (-14, -9) if i == 2 else (-2, 8, 17) if i == 3 else (-2, 11)
        add(fk.bolts(f"side_bolts{i}", [(fn(z, a), (side * math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for a in spots], m["steel"], 0.21, 0.15))
    # The driver's irons stand on the sill.
    for z in (1.0, 4.1, 9.6):
        add(fk.bar(f"side_foot{z}", (-7.7, -2.6, z), (-8.78, -2.52, z), 0.84, 0.36, m["iron"]))


def _wheel_shells(m, add):
    """Over the right hind wheel two shells lapped behind its middle, under irons that leave their hollow side to a wide tyre; on the left a piece before
    and one behind the guard."""
    y0, z0, r = -2.85, REAR[1], 6.05

    def at(side, lift):
        def fn(x, a, d=0.0):
            # The outer edge is beaten down.
            down = 0.0 if x <= 11.4 else 0.25 * ((x - 11.4) / 1.2) ** 2
            k = r + lift + d - down
            return side * x, y0 + k * math.sin(math.radians(a)), z0 + k * math.cos(math.radians(a))
        return fn

    def piece(name, side, lift, a0, a1, seed, mat="paint", jag=1.4):
        jags = random.Random(seed)
        xs = (8.7, 9.4, 10.1, 10.8, 11.4, 12.0, 12.6)
        line = [(x, a1 + jags.uniform(-jag, jag)) for x in xs]
        ends = {x: a0 + jags.uniform(-jag, jag) for x in xs}
        _shell(m, add, name, at(side, lift), line, lambda x: ends[x], seed, mat, max(4, round((a1 - a0) / 9)), inside=(side * 10.4, y0, z0))

    piece("wheel_right_front", -1, 0.4, 26, 97, 51)
    piece("wheel_right_back", -1, 0.76, 88, 154, 53, "inner")
    piece("wheel_left_front", 1, 0.5, 19, 53, 57)
    piece("wheel_left_back", 1, 0.5, 131, 160, 59)
    fr, bk = at(-1, 0.4), at(-1, 0.76)
    for name, fn, a, foot, knee in (("front", fr, 78, (-7.4, 0.35, -15.2), (-7.7, 1.9, -15.6)), ("back", bk, 128, (-5.3, -1.75, -20.4), (-6.6, 0.3, -20.9))):
        out = (0, math.sin(math.radians(a)), math.cos(math.radians(a)))
        add(fk.sweep(f"wheel_iron_{name}", [foot, knee, fn(8.35, a, -0.2), fn(8.6, a, 0.12), fn(10.0, a, 0.12), fn(11.4, a, 0.12), fn(12.2, a, 0.12)],
                     [(-0.1, -0.36), (0.1, -0.36), (0.1, 0.36), (-0.1, 0.36)], m["iron"], up=(0, out[2], -out[1])))
        add(fk.bolts(f"wheel_bolts_{name}", [(fn(x, a, 0.22), out) for x in (9.3, 11.3)], m["steel"], 0.2, 0.13))
    # The front shell's low end is held at its inner edge only: a wide tyre fills it.
    add(fk.pipe("wheel_iron_low", [(-7.15, -1.8, -13.6), (-7.75, -1.0, -12.6), fr(8.85, 35, 0.12)], 0.22, m["iron"], bend=0.6, sides=6))
    add(fk.bolts("wheel_bolts_low", [(fr(9.05, 36, 0.02), (0, 0.6, 0.8))], m["steel"], 0.22, 0.14))
    lf = at(1, 0.5)
    for a in (47.5, 136.5):
        add(fk.bolts(f"wheel_laps{a}", [(lf(x, a, 0.02), (0, math.sin(math.radians(a)), math.cos(math.radians(a)))) for x in (9.3, 10.5, 11.6)], m["steel"], 0.22, 0.14))
    add(fk.bolts("wheel_lap", [(bk(x, 92.5, 0.02), (0, 1, -0.04)) for x in (9.3, 10.5, 11.6)], m["steel"], 0.22, 0.14))
