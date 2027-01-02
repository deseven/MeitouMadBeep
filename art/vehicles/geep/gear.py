"""The Geep's driver's place and the hoop behind it: a dash of plate under the cowl, the wheel on its column, three pedals, two levers in a gate, a hand brake;
the seat, hide laced into a pipe frame, over the tank; the hoop on two feet with its stays, a bar across it that keeps the load off the driver's back, grips of
cord where one pulls oneself in, the sun cover rolled up and tied under its top.
"""
import math

from common import formkit as fk
from common.blendkit import steering_wheel
from kits.yardkit import cham
from vehicles.geep import form as gf
from vehicles.geep.form import BACK_Z, FLOOR_Y, RIM_Y, SIDE_X

# Where the driver's back rests: the line of the driving pose's spine for the code's seat point (0, -4.5, -4.5).
back = lambda h: -4.98 - (h - 1.5) * math.tan(math.radians(5))
SEAT_HALF, SEAT_FRONT = 2.15, -0.72
HOOP_Z, HOOP_X, HOOP_Y = -6.15, 5.5, 9.6


def driver(y, m):
    """What the driver has before and beside them."""
    iron, steel, dark = m["iron"], m["steel"], m["dark"]
    y.wall("dash", "-z", 2.98, cham(-5.75, 1.3, 5.75, 3.1, (0.5, 0.5, 0, 0)), 0.22, m["plate"], 0.07, warp=0.03)
    y.beam("dash_lip", [(-5.3, 1.32, 2.8), (5.3, 1.32, 2.8)], (0.36, 0.3, 0.3), iron, 0.06)
    for i, (x, r) in enumerate(((-1.75, 0.58), (1.75, 0.58), (3.05, 0.42))):
        y.turned(f"gauge{i}", (x, 2.3, 2.8), (0, 0.12, -1), [(0, r), (0.24, r), (0.26, r * 0.78), (0.14, r * 0.74)], steel, 10)
        y.turned(f"gauge_face{i}", (x, 2.3, 2.72), (0, 0.12, -1), [(0, r * 0.76), (0.1, r * 0.72)], m["plate"], 10, shade=(0.75, 0.8))
        a = (2.3, 0.9, 1.9)[i]
        y.pipe(f"needle{i}", [(x - 0.2 * r * math.cos(a), 2.31 - 0.2 * r * math.sin(a), 2.6), (x + 0.62 * r * math.cos(a), 2.31 + 0.62 * r * math.sin(a), 2.61)],
               0.035, dark, sides=3)
    steering_wheel(y.add, (0, -4.5, -4.5), 1.6, 0.17, iron, iron, 2.5)
    # The pedals hang from the bulkhead, their plates at the soles' height.
    for i, x in enumerate((-2.05, -1.1, 1.55)):
        y.slab(f"pedal{i}", (x, FLOOR_Y + 0.35, 4.72), (1, 0, 0), (0, 0.9, 0.35), cham(-0.36, 0, 0.36, 0.95, 0.09), 0.14, steel, 0.04, worn=0.9)
        y.pipe(f"pedal_arm{i}", [(x, -1.1, 4.95), (x, -0.2, 5.1), (x, gf.TOE_Y - 0.1, 5.05)], 0.1, dark, bend=0.3, sides=5, steps=1)
    # The levers in their gate, a hand brake on a toothed plate.
    y.block("gate", (2.78, FLOOR_Y - 0.1, -0.35), (4.12, -1.62, 1.35), dark, 0.07)
    y.wall("gate_plate", "+y", -1.64, cham(2.7, -0.43, 4.2, 1.43, 0.14), 0.12, steel, 0.04, holes=[cham(3.02, -0.1, 3.2, 1.1, 0), cham(3.62, -0.1, 3.8, 1.1, 0)])
    for i, (x, h, lean) in enumerate(((3.11, 2.55, -0.55), (3.71, 1.95, 0.25))):
        y.pipe(f"lever{i}", [(x, -1.8, 0.5), (x, FLOOR_Y + h, 0.5 + lean)], 0.095, steel, sides=6)
        y.turned(f"lever_knob{i}", (x, FLOOR_Y + h - 0.1, 0.5 + lean), (0, 1, 0), [(0, 0.1), (0.12, 0.22), (0.34, 0.22), (0.46, 0.1)], m["timber"], 7)
    y.wall("brake_plate", "-x", -2.98, [(-1.0, FLOOR_Y - 0.1), (0.4, FLOOR_Y - 0.1), (0.25, -1.25), (-0.3, -0.95), (-0.85, -1.25)], 0.12, iron, 0.03)
    y.pipe("brake", [(-3.22, FLOOR_Y + 0.25, 0.1), (-3.22, -0.55, -1.25)], 0.11, steel, sides=6)
    y.pipe("brake_grip", [(-3.22, -0.84, -0.83), (-3.22, -0.38, -1.5)], 0.17, m["hide"], sides=7)


def seat(y, m):
    """The seat: a hide over boards on an iron frame, its front edge rolled down; the back a hide laced into a bent pipe. Under it the tank, its neck and cap on
    the left where one can get at it."""
    iron, steel, dark, hide, half = m["iron"], m["steel"], m["dark"], m["hide"], SEAT_HALF
    rear = back(0) - 0.25
    for s in (-1, 1):
        y.iron(f"seat_side{s}", [(s * (half + 0.08), -0.9, rear), (s * (half + 0.08), -0.9, SEAT_FRONT - 0.1)], (-s, 0, 0), (0, 1, 0), iron, w=0.55, t=0.13)
        for z in (rear + 0.35, SEAT_FRONT - 0.45):
            y.block(f"seat_leg{s}{z}", (s * (half - 0.15) - 0.2, FLOOR_Y - 0.1, z - 0.2), (s * (half - 0.15) + 0.2, -0.85, z + 0.2), dark, 0)
    y.block("seat_boards", (-half + 0.02, -0.8, rear + 0.1), (half - 0.02, -0.42, SEAT_FRONT - 0.15), m["timber"], 0.06)
    # The hide, from behind over the seat and down before it.
    line = ((rear + 0.05, -0.3), (rear + 0.3, -0.02), (-4.0, -0.05), (-2.9, -0.1), (-1.8, -0.06), (-1.05, 0.0), (SEAT_FRONT + 0.05, -0.12),
        (SEAT_FRONT + 0.2, -0.45), (SEAT_FRONT + 0.16, -0.95))
    rows = []
    for i, (z, h) in enumerate(line):
        w = half * (1.03 + 0.03 * math.sin(2.1 * i))
        rows.append([(-w, h - 0.3, z), (-w * 0.93, h - 0.03, z), (-w * 0.45, h + 0.02, z), (0.0, h, z), (w * 0.5, h + 0.02, z), (w * 0.94, h - 0.03, z),
                    (w, h - 0.32, z)])
    y.rub(fk.grid("cushion", rows, hide, 0.16, outward=(0, -6, -3)), 0.05, worn=0.1)
    # The back: its frame, the hide pressed in where a back has been, the lace.
    top, r = 5.55, 0.17
    frame = lambda h: back(h) - 0.18
    y.pipe("seat_frame", [(-half, -0.8, frame(-0.8)), (-half, top, frame(top)), (half, top, frame(top)), (half, -0.8, frame(-0.8))], r, steel, bend=0.8, sides=7,
           steps=3)
    heights, w = (0.15, 1.1, 2.1, 3.2, 4.3, 5.15), half - 0.42
    wide = (0.94, 1.0, 0.97, 1.0, 0.98, 0.9)
    skin = lambda x, h, out=0.0: (x, h, back(h) - 0.1 - 0.24 * max(0.0, 1 - (x / w) ** 2) * math.sin(math.pi * min(1.0, h / 5.2)) + out)
    y.rub(fk.grid("seat_hide", [[skin(w * k * t, h) for t in (-1, -0.6, -0.2, 0.2, 0.6, 1)] for h, k in zip(heights, wide)], hide, 0.12, outward=(0, 2.5, -20)),
          0.04, worn=0.1)
    for s in (-1, 1):
        lace = []
        for i in range(8):
            h = 0.3 + 0.67 * i
            lace += [skin(s * w * 0.91, h, -0.17), skin(s * w * 0.98, h + 0.03, 0.05), (s * (half + 0.18), h + 0.14, frame(h + 0.14) + 0.02),
                (s * (half + 0.03), h + 0.34, frame(h + 0.34) - 0.21)]
        y.cord(f"seat_lace{s}", lace, m["cord"], 0.055, 3)
    lace = []
    for i in range(6):
        x = -1.45 + 0.55 * i
        lace += [skin(x, 5.0, -0.17), skin(x, 5.0, 0.06), (x + 0.12, top + 0.18, frame(top)), (x + 0.3, top, frame(top) - 0.2)]
    y.cord("seat_lace_top", lace, m["cord"], 0.055, 3)
    y.block("tank", (-1.72, FLOOR_Y - 0.1, rear + 0.65), (1.72, -0.98, SEAT_FRONT - 0.75), m["burnt"], 0.16)
    y.pipe("filler", [(1.6, -1.35, -3.9), (2.5, -1.3, -3.9), (2.75, -0.95, -3.9)], 0.24, dark, bend=0.35, sides=7, steps=2)
    y.turned("filler_cap", (2.72, -1.0, -3.9), (0.55, 1, 0), [(0, 0.26), (0.04, 0.36), (0.24, 0.36), (0.3, 0.2)], steel, 8)


def hoop(y, m):
    """The hoop over the tub behind the driver."""
    iron, steel, dark, cord, z, x = m["iron"], m["steel"], m["dark"], m["cord"], HOOP_Z, HOOP_X
    foot = 0.98     # on the boxes over the wheels
    y.pipe("hoop", [(-x, foot, z), (-x, 7.2, z), (-4.3, HOOP_Y, z), (4.3, HOOP_Y, z), (x, 7.2, z), (x, foot, z)], 0.3, steel, bend=0.7, sides=9, steps=2)
    y.pipe("load_bar", [(-x, RIM_Y + 0.25, z), (x, RIM_Y + 0.25, z)], 0.19, steel, sides=7)
    for s in (-1, 1):
        y.slab(f"hoop_foot{s}", (s * (x - 0.15), foot - 0.02, z), (0, 0.55, -0.84), (1, 0, 0), cham(-0.6, -0.5, 0.6, 0.45, 0.1), 0.16, dark, 0.05)
        y.turned(f"load_bar_clamp{s}", (s * x, RIM_Y - 0.12, z), (0, 1, 0), [(0, 0.3), (0, 0.39), (0.74, 0.39), (0.74, 0.3)], dark, 9)
        y.wall(f"hoop_ear{s}", "+z", z - 0.1, [(s * (x + 0.2), RIM_Y - 0.9), (s * (SIDE_X + 0.1), RIM_Y - 0.9), (s * (SIDE_X + 0.1), RIM_Y + 0.15),
               (s * (x + 0.2), RIM_Y + 0.15)][::s], 0.18, dark, 0.04)
        y.wall(f"hoop_gusset{s}", "+z", z - 0.09, [(s * (x - 0.15), 5.9), (s * (x - 0.1), 7.2), (s * 4.25, HOOP_Y - 0.1), (s * 3.75, HOOP_Y - 0.15),
               (s * 3.95, 9.0)][::s], 0.18, iron, 0.04)
        y.bolts(f"gusset_bolts{s}", [(s * a, b, z + 0.09) for a, b in ((5.02, 6.9), (4.3, 8.75))], (0, 0, 1), dark, 0.14, 0.1)
        y.pipe(f"stay{s}", [(s * (x - 0.1), 6.3, z - 0.2), (s * (SIDE_X - 0.15), RIM_Y + 0.35, BACK_Z + 0.75)], 0.21, steel, sides=7)
        y.turned(f"stay_clamp{s}", (s * (x - 0.04), 5.9, z), (-s * 0.3, 1, 0), [(0, 0.3), (0, 0.38), (0.62, 0.38), (0.62, 0.3)], dark, 9)
        y.block(f"stay_foot{s}", (s * (SIDE_X - 0.12) - 0.34, RIM_Y + 0.28, BACK_Z + 0.3), (s * (SIDE_X - 0.12) + 0.34, RIM_Y + 0.46, BACK_Z + 1.35), dark, 0.05)
        y.bolts(f"stay_bolts{s}", [(s * (SIDE_X - 0.12), RIM_Y + 0.46, BACK_Z + d) for d in (0.45, 1.2)], (0, 1, 0), steel, 0.14, 0.1)
        y.wound(f"hoop_grip{s}", (s * x, 4.35, z), (0, 1, 0), (1, 0, 0), (0.28, 0.28), 7, 0.095, cord, corners=7, sides=4, pitch=0.185)
    # The sun cover, tied to the top bar ahead of it.
    zs, h, r = z + 0.63, HOOP_Y - 0.01, 0.07
    y.turned("sun_cover", (-3.55, h, zs), (1, 0, 0), [(0.1, 0.0), (0.0, 0.12), (0.08, 0.2), (0.0, 0.28), (0.16, 0.33), (1.6, 0.335), (2.9, 0.31), (4.3, 0.34),
             (5.9, 0.32), (6.94, 0.32), (7.1, 0.27), (7.02, 0.19), (7.1, 0.11), (7.0, 0.0)], m["canvas"], 9, shade=(0.8, 0.9))
    for i, cx in enumerate((-2.9, 0.1, 2.75)):
        # Twice round bar and cloth, tight.
        nip = lambda dx: (cx + dx, HOOP_Y - 0.2, z + 0.32)        # where both ends are
        way = [nip(-0.2)]
        for j in range(16):
            c, s = math.cos(math.radians(60 * (j % 4) - 90)), math.sin(math.radians(60 * (j % 4) - 90))
            far = 1 if j % 8 < 4 else -1
            at, big = ((h, zs), 0.33 + r) if far > 0 else ((HOOP_Y, z), 0.3 + r)
            way.append((cx + 0.022 * (j - 8), at[0] + far * 1.04 * big * s, at[1] + far * 1.04 * big * c))
        y.rope(f"sun_tie{i}", [*way, nip(0.2)], r, cord, bend=0, sides=4, steps=1)
