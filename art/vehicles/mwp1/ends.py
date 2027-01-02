"""What stands out of the MWP1's torso (torso.py): the pilot's nose with its slit, the lamps beside it, the engine's door in the back, and the pelvis
under the bearing with the hips' housings.
"""
import math

from mathutils import Vector

from common import formkit as fk
from kits.yardkit import cham
from vehicles.loris.yard import faces
from vehicles.mwp1.form import FRAME_BACK, HIP_X, HIP_Y, HIP_Z, LAMP, SIDES, SILL, at, circle, rim, span

V = Vector
# The nose's side (z, y): from its foot at the torso round its keel and chin to its brow and back. Its front face slopes; a place on it is so far across,
# down from the brow, and out.
FOOT, KEEL, BROW, TOP = (12.6, -7.6), (15.1, -8.2), (15.1, 7.2), (12.6, 7.9)
DOWN = V((0, -13.0, 2.4)).normalized()
OUT = V((0, -DOWN.z, DOWN.y)) * -1
LONG = 13.1


def face(x, t, e):
    return tuple(V((x, BROW[1], BROW[0])) + DOWN * t + OUT * e)


def nose(y, m):
    """The pilot's nose: a frame of angle iron up its two front edges, on it a plate below and above that the thickest of all with the slit; over the slit a
    brow, and hung from that the shutter, propped open on two stays; a small slit low in each side and one in the chin, to see where the feet are set."""
    iron, ochre, bare = m["iron"], m["ochre"], m["bare"]
    chin = face(0, LONG, 0)[2], face(0, LONG, 0)[1]
    inner = lambda p, k=0.55: (p[0] - k, p[1] * 0.94)
    y.wedge("nose_core", [(s * 6.1, h, z) for s in SIDES for z, h in map(inner, (FOOT, KEEL, chin, BROW, TOP))], m["pit"], 0)
    for s in SIDES:
        y.wall(f"nose_side{s}", faces(s), s * 6.2, [FOOT, KEEL, chin, BROW, TOP], 0.7, ochre, 0.15, holes=[cham(13.85, -2.0, 15.2, -1.35, 0.15)], warp=0.03, cuts=4.5)
        y.iron(f"side_slit_hood{s}", [(s * 6.89, -1.02, 13.75), (s * 6.89, -1.1, 15.3)], (0, -1, 0), (s, 0, 0), iron, w=0.5, t=0.16, bevel=0.03)
        y.iron(f"nose_iron{s}", [face(s * 7.25, -0.1, 0.4), face(s * 7.25, LONG, 0.4)], (-s, 0, 0), tuple(-OUT), iron, w=1.4, t=0.38, bevel=0.1)
    low = [face(x, t, 1.0) for x, t in cham(-6.5, 5.55, 6.5, LONG + 0.1, (0, 0, 1.0, 1.0))]
    y.plate("nose_low", low, tuple(OUT), 0.6, ochre, 0.18, dents=[(face(2.6, 9.4, 1.0), 3.4, -0.4)], warp=0.05, cuts=3.3, lying=True)
    slit = [face(x, t, 1.4) for x, t in cham(-5.2, 2.85, 5.2, 4.45, 0.3)]
    y.plate("nose_high", [face(x, t, 1.4) for x, t in cham(-6.5, 0.25, 6.5, 5.65, (0.4, 0.4, 0.6, 0.6))], tuple(OUT), 1.0, ochre, 0.18, holes=[slit])
    y.bolts("nose_bolts", [face(s * 5.9, t, 1.0) for s in SIDES for t in (6.6, 9.0, 11.4)] + [face(x, LONG - 0.6, 1.0) for x in (-3.4, 0, 3.4)], tuple(OUT), iron, 0.38, 0.28)
    y.bolts("nose_high_bolts", [face(s * 5.9, t, 1.4) for s in SIDES for t in (1.3, 5.05)], tuple(OUT), iron, 0.42, 0.3)
    # The brow's iron, the shutter on its knuckles below it, the stays that hold it open.
    y.iron("brow", [face(-6.7, 1.0, 1.4), face(6.7, 1.0, 1.4)], tuple(DOWN), tuple(OUT), iron, w=1.0, t=0.26, bevel=0.07)
    pin, rise = V(face(0, 2.3, 1.72)), math.radians(22)
    way, up = V((0, math.sin(rise), math.cos(rise))), V((0, math.cos(rise), -math.sin(rise)))
    shutter = lambda x, d, h=0.2: tuple(pin + V((x, 0, 0)) + way * d + up * h)
    y.plate("shutter", [shutter(x, d) for x, d in cham(-5.6, 0.2, 5.6, 1.95, (0, 0, 0.45, 0.45))], tuple(up), 0.42, m["steel"], 0.12)
    y.turned("shutter_pin", tuple(pin - V((5.5, 0, 0))), (1, 0, 0), [(0, 0.16), (11.0, 0.16)], bare, 6)
    for x in (-4.3, 4.3):
        y.turned(f"shutter_knuckle{x}", tuple(pin + V((x - 0.9, 0, 0))), (1, 0, 0), [(0, 0.34), (1.8, 0.34)], iron, 8)
        y.plate(f"shutter_strap{x}", [shutter(x + a, d, 0.36) for a, d in cham(-0.45, 0.1, 0.45, 1.6, (0, 0, 0.2, 0.2))], tuple(up), 0.2, iron, 0.04)
    for s in SIDES:
        y.pipe(f"shutter_stay{s}", [shutter(s * 5.75, 1.35, 0), face(s * 6.05, 4.3, 1.45)], 0.13, bare, sides=6)
        y.turned(f"stay_eye{s}", face(s * 6.05, 4.3, 1.35), tuple(OUT), [(0, 0.3), (0.3, 0.3)], iron, 8)
    lid = [(x, h, z) for x, z, h in ((-7.1, 13.0, 8.4), (-7.1, 16.6, 7.5), (7.1, 16.6, 7.5), (7.1, 13.0, 8.4))]
    y.plate("nose_top", lid, (0, 1, 0.25), 0.62, ochre, 0.17, warp=0.03, cuts=3.3)
    y.bolts("nose_top_bolts", [(s * 6.3, 8.4 - 0.25 * (z - 13.0), z) for s in SIDES for z in (14.4, 15.9)], (0, 0.97, 0.24), iron, 0.36, 0.26)
    under = [(s * x, h, z) for s, x, h, z in ((-1, 6.98, KEEL[1] - 0.2, KEEL[0]), (1, 6.98, KEEL[1] - 0.2, KEEL[0]), (1, 6.98, chin[1] - 0.1, chin[0] + 0.5), (-1, 6.98, chin[1] - 0.1, chin[0] + 0.5))]
    along = lambda x, q: tuple(V((x, 0, 0)) + V((0, *under[0][1:])).lerp(V((0, *under[2][1:])), q))
    y.plate("chin", under, (0, -1, 1), 0.6, m["steel"], 0.14, holes=[[along(x, q) for x, q in ((-3.2, 0.45), (3.2, 0.45), (3.2, 0.68), (-3.2, 0.68))]])


def lamps(y, m):
    """The lamps either side of the nose: a deep bucket in a collar on the front plate, its glass behind three bars, an iron under it."""
    iron = m["iron"]
    x0, h, _ = LAMP
    for s in SIDES:
        x, z = s * x0, 13.45
        y.disc(f"lamp_foot{s}", (x, h, z), (0, 0, 1), 1.75, 0.3, iron, 0.06, 14)
        y.turned(f"lamp{s}", (x, h, z), (0, 0, 1), [(0, 1.1), (0.45, 1.45), (1.2, 1.55), (1.3, 1.45), (1.3, 1.25), (0.95, 1.2)], m["steel"], 18, caps=False)
        y.turned(f"lamp_glass{s}", (x, h, z + 0.84), (0, 0, 1), [(0, 1.36), (0.18, 1.1), (0.3, 0.5)], m["lens"], 16)
        for k in (-0.62, 0, 0.62):
            e = math.sqrt(1.5 ** 2 - k * k)
            y.pipe(f"lamp_bar{s}{k}", [(x + k, h - e, z + 1.1), (x + k, h - e * 0.8, z + 1.42), (x + k, h + e * 0.8, z + 1.42), (x + k, h + e, z + 1.1)], 0.1, iron, bend=0.3, sides=5, steps=1)
        y.flat(f"lamp_iron{s}", [(x, h - 2.9, z + 0.02), (x, h - 1.9, z + 0.12), (x, h - 1.55, z + 0.95)], (1, 0, 0), iron, w=1.0, t=0.22, bevel=0.05)
        y.bolts(f"lamp_bolt{s}", [(x, h - 2.45, z + 0.14)], (0, 0, 1), iron, 0.3, 0.2)


def engine_door(y, m):
    """The door the engine is lifted out by: two thick leaves on strap hinges at the outer side, louvres low in each with air behind them, a cover iron over
    the joint and two dogs across it."""
    iron, bare, d = m["iron"], m["bare"], 0.75
    for s in SIDES:
        spot = lambda x, h, out=d: at("back", s, x, h, out)
        x0, x1 = span(s, 13.45, 14.55)
        y.block(f"jamb{s}", (x0, SILL, FRAME_BACK - 0.5), (x1, 1.55, FRAME_BACK + 0.1), iron, 0.08)
        hole = [spot(a, h) for a, h in cham(1.5, -8.5, 8.9, -4.6, 0.5)]
        leaf = y.sheet(f"leaf{s}", "back", s, (0.1, 13.35), (SILL + 0.1, 1.45), (d, d), 0.7, m["steel"], cut=0.6, bevel=0.2, holes=[hole], cuts=4.4, dents=[(spot(6.0, -1.6), 3.4, -0.3)])
        y.plate(f"pit{s}", [spot(a, h, 0.0) for a, h in ((1.2, -8.8), (9.2, -8.8), (9.2, -4.3), (1.2, -4.3))], (0, 0, -1), 0.05, m["pit"], 0, lying=True)
        for i in range(4):
            h = -8.35 + 1.0 * i
            y.plate(f"slat{s}{i}", [spot(1.6, h, 1.15), spot(8.8, h, 1.15), spot(8.8, h + 1.0, 0.12), spot(1.6, h + 1.0, 0.12)], (0, 0.7, -0.7), 0.2, iron, 0.05)
        for i, h in enumerate((-7.3, -1.2)):
            y.turned(f"hinge{s}{i}", spot(13.75, h - 1.1, 0.95), (0, 1, 0), [(0, 0.42), (2.2, 0.42)], bare, 10)
            y.plate(f"hinge_strap{s}{i}", [spot(a, b, d + 0.28) for a, b in ((13.8, h - 0.65), (13.8, h + 0.65), (9.9, h + 0.45), (9.5, h), (9.9, h - 0.45))], (0, 0, -1), 0.3, iron, 0.07, lying=True)
            y.bolts(f"hinge_bolts{s}{i}", [spot(a, h, d + 0.28) for a in (12.6, 10.6)], (0, 0, -1), bare, 0.3, 0.2)
        y.grip(f"leaf_grip{s}", spot(11.3, -5.7), spot(11.3, -2.9), (0, 0, -0.55), bare, 0.18)
        y.rivets(f"leaf_rivets{s}", [(p, (0, 0, -1)) for p in rim(leaf, 2, 6)], iron, 0.27, 0.17)
    y.plate("leaf_cover", [(x, h, FRAME_BACK - d - 0.3) for x, h in ((-0.75, -9.0), (0.75, -9.0), (0.75, 1.3), (-0.75, 1.3))], (0, 0, -1), 0.32, iron, 0.08, lying=True)
    for i, h in enumerate((-6.1, -1.75)):
        z = FRAME_BACK - d - 0.3
        y.turned(f"dog{i}", (0, h, z), (0, 0, -1), [(0, 0.62), (0.25, 0.62), (0.32, 0.45)], bare, 10)
        y.beam(f"dog_bar{i}", [(-1.9, h - 0.35, z - 0.3), (1.9, h + 0.35, z - 0.3)], (0.3, 0.62, 0.3), bare, 0.06)


def housing(y, m, name, s, x, h, z, r=4.2):
    """A hip's round housing on the side s, from x out, round its axle at the height h and z: a drum of radius r with ribs on it and a bolted ring before the leg."""
    y.turned(f"{name}_housing", (s * x, h, z), (s, 0, 0), [(0, r), (1.9, r), (2.0, 4.75), (2.7, 4.75), (2.85, 4.6), (2.85, 2.0)], m["steel"], 24)
    y.rivets(f"{name}_bolts", [((s * (x + 2.85), h + a, z + b), (s, 0, 0)) for a, b in circle(4.15, 12, 0.5)], m["iron"], 0.3, 0.13, sides=6)
    for a in (40, 90, 140, 220, 320):
        q = V((0, math.sin(math.radians(a)), math.cos(math.radians(a))))
        side = V((0, math.cos(math.radians(a)), -math.sin(math.radians(a)))) * 0.25
        y.wedge(f"{name}_rib{a}", [tuple(V((s * (x + c), h, z)) + q * k + side * e) for c, k in ((0.2, r - 0.2), (2.1, r - 0.2), (2.1, 4.7), (0.7, r + 0.7)) for e in (-1, 1)], m["iron"], 0)


def pelvis(y, m):
    """The pelvis: the bearing the torso stands on, a box of plates under it with the hips' axle through, a round housing with its bolts at either end;
    on its front the tow cable on two cleats over the eye it is hooked to."""
    iron, z = m["iron"], -0.6
    y.turned("bearing_top", (0, -10.6, z), (0, -1, 0), [(0, 8.5), (1.35, 8.5)], m["black"], 28)
    y.turned("bearing", (0, -11.85, z), (0, -1, 0), [(0, 8.3), (0, 9.05), (0.75, 9.05), (0.9, 8.9), (0.9, 5.0)], iron, 28, caps=False)
    y.bolts("bearing_bolts", [(a, -11.85, b + z) for a, b in circle(8.72, 14, 0.5)], (0, 1, 0), m["bare"], 0.3, 0.25)
    y.wedge("pelvis_core", [(s * x, h, c) for s in SIDES for x, h, c in ((6.2, -12.5, -6.2), (6.2, -12.5, 5.5), (5.9, -20.0, 5.2), (5.9, -20.0, -6.2))], m["black"], 0)
    shape = cham(-6.5, -19.5, 6.5, -12.95, (1.7, 1.7, 0.4, 0.4))
    y.wall("pelvis_front", "+z", 5.3, shape, 0.9, m["skin"], 0.2, warp=0.05, cuts=3.3)
    y.wall("pelvis_back", "-z", -6.1, shape, 0.9, m["steel"], 0.2, warp=0.05, cuts=3.3, lying=True)
    for way, c in ((1, 6.2), (-1, -7.0)):
        y.bolts(f"pelvis_bolts{way}", [(s * x, h, c) for s in SIDES for x, h in ((5.6, -13.8), (5.6, -17.0))] + [(s * 3.9, -18.7, c) for s in SIDES], (0, 0, way), iron, 0.4, 0.28)
    y.block("pelvis_keel", (-5.7, -20.7, -6.6), (5.7, -19.7, 5.8), iron, 0.16)
    y.turned("hip_axle", (-HIP_X + 1.0, HIP_Y, HIP_Z), (1, 0, 0), [(0, 2.4), (2 * HIP_X - 2.0, 2.4)], m["bare"], 18)
    for s in SIDES:
        housing(y, m, f"hip{s}", s, 5.6, HIP_Y, HIP_Z)
    # The cable, and the eye.
    for s in SIDES:
        y.turned(f"cleat{s}", (s * 3.4, -15.6, 6.0), (0, 0, 1), [(0, 0.5), (1.2, 0.4)], iron, 8)
        y.beam(f"cleat_bar{s}", [(s * 3.4 - 0.9 * s, -15.6, 7.2), (s * 3.4 + 1.9 * s, -15.6, 7.2)], (0.5, 0.55, 0.3), iron, 0.08)
    for i in range(3):
        r, c = 0.72 + 0.5 * i, 6.5 + 0.12 * (i % 2)
        loop = [(k * 3.4 + k * r * math.cos(a), -15.6 + r * math.sin(a) * k, c) for k in (1, -1) for a in (math.radians(d) for d in (-80, -40, 0, 40, 80))]
        y.tone(fk.sweep(f"cable{i}", loop, circle(0.24, 6), m["rope"], closed=True, up=(0, 0, 1)), shade=(0.4, 0.52))
    y.tone(y.pipe("cable_end", [(-3.4, -17.3, 6.5), (-1.9, -17.5, 6.6), (-0.6, -18.1, 6.75)], 0.24, m["rope"], sides=6, steps=2), shade=(0.4, 0.52))
    y.wall("tow_eye", "+x", -0.4, [(5.0, -19.8), (6.2, -19.7), (7.0, -19.0), (7.2, -18.3), (6.7, -17.7), (5.0, -17.5)], 0.8, iron, 0.1, holes=[circle(0.52, 8, 0.5, (6.35, -18.6))])
    y.ring("tow_hook", (0, -18.3, 6.55), (0.3, 0.2, 1.0), 0.6, 0.16, m["bare"], 10)
