"""What the Geep carries, all of it held by something: behind the driver a bundle under a tilt, a chest of boards and an iron one on the boxes over the wheels,
a rolled tarp, roped down from the back rim to the hoop's bar; on the back the spare wheel under one big nut and the fuel can in a cradle; along the sides
shovel, axe and water skin, a step under each entry and a strap across it.
"""
import math

from common import formkit as fk
from kits.yardkit import cham
from vehicles.geep.form import BACK_Z, FLOOR_Y, RIM_Y, SIDE_X, WELL_TOP, WHEEL_RADIUS, WHEEL_WIDTH, span
from vehicles.geep.gear import HOOP_Z
from vehicles.mule import parts as mp
from vehicles.puma import kits
from mathutils import Vector as V, noise

ROLL = (3.5, -8.65, 0.8)        # the tarp's middle (y, z) and its radius


def load(y, m):
    """What lies behind the driver, and its ropes."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    # The bundle: flat on the floor, lumpy above, pressed in where the ropes go over it.
    ropes, seed = (-2.0, 1.75), 3.7
    rows = []
    for i in range(11):
        x = -3.6 + 0.72 * i
        k = 1 - 0.16 * max(0.0, abs(x) - 2.9)
        row = []
        for a in range(14):
            c, s = math.cos(math.tau * a / 14), math.sin(math.tau * a / 14)
            c, s = math.copysign(abs(c) ** 0.55, c), math.copysign(abs(s) ** 0.55, s)
            z, h = -8.35 + 1.78 * k * c, 0.3 + 2.35 * k * s
            n = noise.noise(V((x * 0.55 + seed, h * 0.5, z * 0.6)))
            if s > -0.5:
                h += 0.34 * n - (0.16 if min(abs(x - r) for r in ropes) < 0.4 and s > 0 else 0.0)
                z += 0.2 * n * (1 if c > 0 else -1)
            row.append((x, max(h, FLOOR_Y - 0.05), z))
        rows.append(row)
    y.tone(fk.capped("bundle", rows, m["tilt"]), shade=(0.85, 0.95))
    # The chests on the boxes over the wheels.
    kits.crate(y, m, "chest", (-5.48, WELL_TOP, BACK_Z + 0.32), (-3.84, 3.15, -7.14), 2, bands=(-9.35, -7.8), handles=False)
    x0, x1, z0, z1 = 3.84, 5.5, BACK_Z + 0.4, -7.14
    y.block("iron_chest", (x0, WELL_TOP - 0.02, z0), (x1, 2.95, z1), m["plate"], 0.09)
    y.block("iron_lid", (x0 - 0.07, 2.9, z0 - 0.07), (x1 + 0.07, 3.2, z1 + 0.07), m["slab"], 0.1)
    for z in (z0 + 0.7, z1 - 0.85):
        y.flat(f"chest_strap{z}", [(x1 + 0.1, 2.0, z), (x1 + 0.1, 3.24, z), (x0 - 0.1, 3.24, z), (x0 - 0.1, 2.0, z)], (0, 0, 1), iron, w=0.34, t=0.08, bevel=0)
    y.turned("top_roll", (-3.5, *ROLL[:2]), (1, 0, 0), [(0.14, 0.0), (0.0, 0.24), (0.12, 0.4), (0.0, 0.56), (0.12, 0.74), (0.45, 0.8), (1.5, 0.79), (1.75, 0.84),
             (3.2, 0.8), (4.9, 0.85), (5.25, 0.79), (6.6, 0.82), (6.9, 0.74), (7.0, 0.56), (6.86, 0.4), (7.0, 0.24),
                                                     (6.86, 0.0)], m["canvas"], 12, shade=(0.84, 0.95))
    for i, x in enumerate((-2.7, -0.15, 2.55)):
        y.turned(f"roll_strap{i}", (x, *ROLL[:2]), (1, 0, 0), [(-0.2, 0.78), (-0.18, 0.9), (0.18, 0.9), (0.2, 0.78)], m["strap"], 12)
    # The ropes: each from a ring on the back's rim over what is there, round the hoop's bar.
    rim_z, rim_top, bar_y, r = BACK_Z - 0.28, RIM_Y + 0.34, RIM_Y + 0.25, 0.085
    over_roll = mp.ring((ROLL[1], ROLL[0]), ROLL[2] + 0.06 + r, 14)
    for i, (x, tops) in enumerate(((-4.7, [(z0 - 0.1, 3.3), (z1 + 0.05, 3.3)]), (ropes[0], over_roll), (ropes[1], over_roll),
        (4.6, [(z0 - 0.1, 3.36), (z1 + 0.1, 3.36)]))):
        way = mp.taut((rim_z + 0.32, rim_top + 0.1), (HOOP_Z, bar_y + 0.19 + r), tops)
        y.rope(f"load_rope{i}", [(x, h, z) for z, h in way], r, m["cord"], bend=0.12, sides=5, steps=1)
        y.wound(f"load_knot{i}", (x, bar_y, HOOP_Z), (1, 0, 0), (0, 1, 0), (0.17, 0.17), 2, r, m["cord"], corners=5, sides=3)
        y.ring(f"load_ring{i}", (x, rim_top + 0.09, rim_z + 0.14), (0, 1, 0.1), 0.22, 0.06, steel, points=7)
        y.block(f"load_eye{i}", (x - 0.14, rim_top - 0.04, rim_z - 0.16), (x + 0.14, rim_top + 0.22, rim_z + 0.02), dark, 0.04)


def spare(y, m):
    """The spare wheel on the left half of the back: a stud in a square foot, a cross iron over the disc and one big nut."""
    steel, dark, rubber, x, h, r = m["steel"], m["dark"], m["rubber"], 2.6, 0.8, WHEEL_RADIUS - 0.2
    near, k = BACK_Z - 0.67, 0.9        # a narrower tyre than the car's own
    far = near - WHEEL_WIDTH * k
    y.wall("spare_foot", "-z", BACK_Z - 0.24, cham(x - 1.1, h - 1.1, x + 1.1, h + 1.1, 0.3), 0.2, dark, 0.05)
    tyre = [(0.3, 1.75), (0.06, 1.95), (0.0, 2.25), (0.12, r - 0.3), (0.4, r - 0.1), (1.6, r - 0.1), (1.88, r - 0.3), (2.0, 2.25), (1.94, 1.95), (1.7, 1.75)]
    y.tone(fk.revolve("spare_tyre", (x, h, near), (0, 0, -1), [(d * k, a) for d, a in tyre], rubber, 24, caps=False))
    lugs = []
    for i in range(20):
        for row, side in enumerate((-1, 1)):
            a = math.tau * (i + 0.5 * row) / 20
            e, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            mid = V((x, h, near - k))
            at = lambda rr, along, deep: tuple(mid + e * rr + t * along + V((0, 0, -deep * k * side)))
            w, lean = 0.26, 0.16
            lugs.append([at(rr, da, d) for rr, da, d in ((r - 0.14, -w - lean, 0.06), (r - 0.14, w - lean, 0.06), (r + 0.02, -w * 0.8 - lean, 0.06),
                        (r + 0.02, w * 0.8 - lean, 0.06), (r - 0.14, -w + lean, 0.86), (r - 0.14, w + lean, 0.86), (r + 0.02, -w * 0.8 + lean, 0.8),
                                                    (r + 0.02, w * 0.8 + lean, 0.8), (r - 0.42, -w + lean, 1.02), (r - 0.42, w + lean, 1.02))])
    for i, points in enumerate(lugs):
        y.wedge(f"lug{i}", points, rubber, 0, shade=(0.85, 1.0))
    y.turned("spare_rim", (x, h, near - 0.25), (0, 0, -1), [(d * k, a) for d, a in ((0, 1.8), (1.6, 1.84), (1.68, 1.94), (1.76, 1.84), (1.55, 1.66), (1.2, 1.55),
             (1.0, 1.2), (1.12, 0.7), (1.12, 0.4))], m["plate"], 18)
    y.pipe("spare_stud", [(x, h, BACK_Z - 0.4), (x, h, far + 0.02)], 0.26, dark, sides=8)
    y.beam("spare_iron", [(x - 1.5, h + 0.55, far + 0.4), (x + 1.5, h - 0.55, far + 0.4)], (0.2, 0.75, 0.0), m["iron"], 0.06)
    y.bolts("spare_nut", [(x, h, far + 0.31)], (0, 0, -1), steel, 0.55, 0.36)


def can(y, m):
    """The fuel can: two halves joined in a seam all round, one grip and a cap; it stands in two bent irons, a strap round it."""
    iron, steel, x0, x1, z0, z1 = m["iron"], m["steel"], -5.58, -3.22, BACK_Z - 2.06, BACK_Z - 0.7
    mid = (z0 + z1) / 2
    y.block("can", (x0, -1.72, z0), (x1, 3.35, z1), m["slab"], 0.22)
    y.block("can_seam", (x0 - 0.11, -1.8, mid - 0.06), (x1 + 0.11, 3.46, mid + 0.06), m["plate"], 0.03)
    y.turned("can_cap", (x0 + 0.55, 3.3, mid - 0.02), (0, 1, 0), [(0, 0.27), (0.22, 0.27), (0.24, 0.38), (0.48, 0.38), (0.53, 0.25)], steel, 8)
    y.pipe("can_grip", [(x0 + 1.15, 3.3, mid), (x0 + 1.15, 3.85, mid), (x1 - 0.3, 3.85, mid), (x1 - 0.3, 3.3, mid)], 0.11, steel, bend=0.2, sides=6, steps=2)
    for x in (x0 + 0.45, x1 - 0.45):
        y.flat(f"cradle{x}", [(x, -0.9, z1 + 0.06), (x, -1.86, z1 + 0.06), (x, -1.86, z0 - 0.1), (x, -0.75, z0 - 0.1)], (1, 0, 0), iron, w=0.5, t=0.14)
        y.bolts(f"cradle_bolt{x}", [(x, -1.2, z1)], (0, 0, -1), steel, 0.14, 0.1)
    y.beam("can_strap", [(x1 + 0.3, 1.5, z1 + 0.05), (x1 + 0.16, 1.5, z0 + 0.1), (x1 - 0.1, 1.5, z0 - 0.09), (x0 + 0.1, 1.5, z0 - 0.09), (x0 - 0.16, 1.5, z0 + 0.1),
           (x0 - 0.3, 1.5, z1 + 0.05)], (0.08, 0.42), m["strap"], 0)
    y.block("can_buckle", (x0 + 0.5, 1.22, z0 - 0.2), (x0 + 0.95, 1.78, z0 - 0.1), steel, 0.03)


def tail(y, m):
    """The back's low end: a beam on the rails with the hitch, and the one tail lamp, caged."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    z = BACK_Z - 0.72
    y.beam("tail_beam", [(-3.6, -3.02, z), (3.6, -3.02, z)], (0.62, 0.86, 0.35), iron, 0.1)
    y.bolts("tail_bolts", [(s * 3.0 + d, -3.02, z - 0.3) for s in (-1, 1) for d in (-0.24, 0.24)], (0, 0, -1), steel, 0.17, 0.13)
    for d in (-0.34, 0.2):
        y.wall(f"hitch{d}", "+y", -3.02 + d, [(-0.7, z - 0.1), (0.7, z - 0.1), (0.42, z - 1.05), (-0.42, z - 1.05)], 0.16, dark, 0.04)
    y.pipe("hitch_pin", [(0, -3.55, z - 0.72), (0, -2.5, z - 0.72)], 0.13, steel, sides=6)
    y.ring("hitch_ring", (0, -2.42, z - 0.72), (1, 0, 0), 0.17, 0.05, steel, points=7)
    x, h, near = 5.55, 1.85, BACK_Z - 0.25
    y.turned("tail_lamp", (x, h, near), (0, 0, -1), [(0, 0.42), (0.5, 0.44), (0.5, 0.34), (0.3, 0.3)], dark, 10)
    y.turned("tail_glass", (x, h, near - 0.28), (0, 0, -1), [(0, 0.33), (0.1, 0.3)], m["tail"], 8)
    for d in (-0.17, 0.17):
        y.pipe(f"tail_bar{d}", [(x + d, h - 0.38, near - 0.46), (x + d, h - 0.3, near - 0.62), (x + d, h + 0.3, near - 0.62), (x + d, h + 0.38, near - 0.46)], 0.05,
               steel, sides=4, steps=1, bend=0.06)


def sides(y, m):
    """What hangs along the sides: a grip on each rear quarter to heave the car out of the sand by, the skin of water on the left one; shovel and axe on two
    hooked irons on the right; the steps in their hangers, the straps across the entries."""
    iron, steel, dark, hide = m["iron"], m["steel"], m["dark"], m["hide"]
    for s in (-1, 1):
        x = s * (SIDE_X + 0.42)
        y.pipe(f"grip{s}", [(s * SIDE_X, 2.3, -9.95), (x, 2.3, -9.95), (x, 2.3, -7.95), (s * SIDE_X, 2.3, -7.95)], 0.12, steel, bend=0.2, sides=6, steps=2,
               shade=(0.95, 1.0))
        for z in (-9.95, -7.95):
            x0, x1 = span(s, SIDE_X - 0.05, SIDE_X + 0.1)
            y.block(f"grip_foot{s}{z}", (x0, 2.0, z - 0.24), (x1, 2.6, z + 0.24), dark, 0.04)
        # The step: a board in two irons from the sill.
        y.plank(f"step{s}", (s * (SIDE_X + 0.86), -3.33, -2.75), (s * (SIDE_X + 0.86), -3.33, 0.72), (1, 0, 0), 1.2, 0.32, m["timber"], 0.07)
        for z in (-2.3, 0.25):
            y.flat(f"step_iron{s}{z}", [(s * (SIDE_X + 0.1), -2.45, z), (s * (SIDE_X + 0.1), -2.95, z), (s * (SIDE_X + 0.3), -3.57, z),
                   (s * (SIDE_X + 1.53), -3.57, z), (s * (SIDE_X + 1.53), -3.2, z)], (0, 0, 1), iron, w=0.46, t=0.14)
        strap = [(2.3, 2.35), (1.72, 1.5), (-0.1, 1.3), (-2.2, 1.28), (-4.0, 1.55), (-5.55, 2.35)]
        y.beam(f"entry_strap{s}", [(s * (SIDE_X - 0.15), h, z) for z, h in strap], (0.07, 0.34), m["strap"], 0, up=(0, 1, 0))
        for (z, h), (za, ha) in ((strap[0], strap[1]), (strap[-1], strap[-2])):
            y.ring(f"strap_ring{s}{z}", (s * (SIDE_X - 0.15), h, z), (0, ha - h, za - z), 0.24, 0.06, steel, points=7)
    # The skin: hung by its neck and its tail from the grip.
    x, z = SIDE_X + 0.62, -8.95
    shape = ((0.5, 0.2, 0.3), (0.62, 0.34, 0.6), (0.95, 0.44, 0.78), (1.35, 0.42, 0.74), (1.7, 0.28, 0.5), (1.9, 0.14, 0.18), (2.02, 0.13, 0.15), (2.16, 0.17, 0.22))
    lean = lambda h: 0.14 * max(0.0, 1.5 - h)        # off the arch's iron
    rows = [[(x + lean(h) + a * math.cos(math.tau * i / 10), h + 0.05 * math.sin(3 * i), z + b * math.sin(math.tau * i / 10)) for i in range(10)] for h, a,
        b in shape]
    y.tone(fk.capped("water_skin", rows, hide), shade=(0.95, 1.0))
    y.cord("skin_tie", [(x + 0.18 * math.cos(math.tau * i / 6), 1.96, z + 0.2 * math.sin(math.tau * i / 6)) for i in range(8)], m["cord"], 0.06, 4)
    for dz in (-0.62, 0.62):
        y.cord(f"skin_cord{dz}", [(x, 1.0, z + dz * 1.1), (x - 0.06, 2.42, z + dz * 0.9), (x - 0.34, 2.36, z + dz * 0.9), (x - 0.1, 1.2, z + dz * 1.08)], m["cord"],
               0.05, 4)
    # Shovel and axe.
    x = -(SIDE_X + 0.72)
    y.add(mp.pole("shovel_handle", [(x, -0.62, -3.15), (x, -0.58, 0.2), (x, -0.6, 2.35)], 0.13, m["timber"], sides=6, steps=1))
    y.pipe("shovel_grip", [(x, -0.95, 2.4), (x, -0.25, 2.4)], 0.12, m["timber"], sides=6)
    rows = [[(x + 0.02 + 0.16 * (1 - (t / w) ** 2 if w else 0), -0.62 + t, z) for t in (-w, -w * 0.5, 0.0, w * 0.5, w)] for z,
        w in ((-2.95, 0.42), (-3.1, 0.64), (-3.9, 0.66), (-4.5, 0.5), (-4.85, 0.2))]
    y.rub(fk.grid("shovel_blade", rows, steel, 0.09, outward=(x - 9, -0.6, -4)), 0, worn=0.4)
    y.turned("shovel_socket", (x, -0.62, -3.3), (0, 0, 1), [(0, 0.1), (0.05, 0.17), (0.85, 0.18), (0.9, 0.14)], steel, 7)
    y.add(mp.pole("axe_handle", [(x, -1.5, -2.75), (x, -1.46, -0.6), (x, -1.5, 1.55)], 0.115, m["timber"], sides=6, steps=1))
    y.wedge("axe_head", [(x + d * k, h, z) for d in (-1, 1) for k, h, z in ((0.17, -1.2, 0.95), (0.17, -1.2, 1.5), (0.17, -1.78, 0.95), (0.17, -1.78, 1.5),
            (0.02, -2.25, 0.68), (0.02, -2.25, 1.72))], steel, 0.03, worn=0.8)
    for z in (-2.1, 0.35):
        y.wall(f"tool_iron{z}", "-x", -(SIDE_X + 0.3), cham(z - 0.24, -1.95, z + 0.24, -0.1, 0.1), 0.12, iron, 0.04)
        for h in (-0.62, -1.5):
            y.flat(f"tool_hook{z}{h}", [(x + 0.36, h - 0.2, z), (x, h - 0.2, z), (x - 0.22, h - 0.06, z), (x - 0.22, h + 0.2, z)], (0, 0, 1), iron, w=0.32, t=0.1,
                   bevel=0)
    y.beam("tool_strap", [(x + 0.4, 0.0, -0.9), (x - 0.02, -0.38, -0.9), (x - 0.2, -0.62, -0.9), (x - 0.18, -1.5, -0.9), (x, -1.72, -0.9), (x + 0.4, -1.95, -0.9)],
           (0.07, 0.36), m["strap"], 0, up=(0, 0, 1))
