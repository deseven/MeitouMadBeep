"""The MWP1's spider legs (build_mwp1.py), made as the others are (mwp1_legs.py) but for two joints: the hip has to turn every way and so has the ankle,
so the thigh begins with a ball that lies in the cradle's socket and the shin ends in one that lies in the foot's. The knee bends outward: the bones'
fronts, +z, are the thigh's top and the shin's outside.
"""
import math

from mathutils import Vector

import mwp1_guards as guards
from mwp1_form import SIDES, SPIDER_ANKLE, SPIDER_SHIN, SPIDER_SOLE, SPIDER_THIGH, circle
from mwp1_legs import apron, arc, bark, fork, girder, held, on

V = Vector


def ball(y, name, h, r, mat, segments, rings):
    """A ball round the middle at the height h."""
    y.turned(name, (0, h - r, 0), (0, 1, 0), [(r - r * math.cos(math.pi * i / rings), max(0.03, r * math.sin(math.pi * i / rings))) for i in range(rings + 1)], mat, segments, caps=False)


def thigh(y, m, stage=None):
    """The short thigh, from its ball at the hip out to its knee SPIDER_THIGH along its -y: a forged neck, low enough to clear the torso's girder and the
    armour over that when the leg lifts, then the girder, plated on top, its ram under it inside the knee's bend."""
    iron, k = m["iron"], -SPIDER_THIGH
    ball(y, "hip_ball", 0, 2.85, m["bare"], 12, 8)
    y.wedge("neck", [(s * x, h, z) for s in SIDES for x, h, z in ((1.35, -1.5, -1.5), (1.35, -1.5, 1.0), (1.75, -5.2, -2.2), (1.75, -5.2, 1.15))], iron, 0.3)
    y.wedge("neck_root", [(s * x, h, z) for s in SIDES for x, h, z in ((1.7, -4.3, -2.0), (1.7, -4.3, 0.9), (2.35, -7.2, -3.0), (2.35, -7.0, 1.85), (2.35, -8.4, -3.0), (2.35, -8.4, 2.6))], iron, 0.2)
    cheek = [(-2.3, -5.4), (-2.75, -6.8), (-2.75, -9.0), (-2.2, -9.0), (-1.6, -8.0), (1.7, -8.0), (2.2, -9.6), (2.75, -9.6), (2.75, -8.4), (1.85, -7.0), (1.3, -5.4)]
    plates = [(-8.7, 3.2, 3.65, 1.9), (-10.2, 3.35, 4.2, 2.2), (-12.6, 3.45, 4.4, 2.4)], [(-11.6, 3.15, 3.8, 1.6), (-14.2, 3.1, 3.6, 1.6), (k + 3.5, 2.85, 3.25, 1.4)]
    girder(y, m, k, cheek, -8.9, (-8.6, -6.8), plates, ((-9.5, -11.5), (-15.4,)), (-11.3,), -7.4, stage, root=2.6, lean=(0.05, -1.1), r=1.0, share=0.58)


def shin(y, m, stage=None):
    """The long shin, from its knee steeply down to its ankle SPIDER_SHIN under it: the knee's fork with two plates on either side and
    two down its outside, the lower ones lapped under the upper, that taper to the ankle's ball; the ram that holds the ankle down its inside, a hood over the
    knee."""
    iron, a = m["iron"], -SPIDER_SHIN
    web = arc(0, 0, 3.05, -25, 205, 7) + [(-3.1, -4.6), (-3.3, -7.2), (-4.52, -8.1), (-4.59, -9.1), (-3.2, -10.9), (-3.0, -13.0), (3.1, -13.0), (3.5, -9.5), (3.1, -4.6)]
    high = [(-4.4, 3.75, -3.2, 2.9), (-7.4, 3.9, -3.6, 3.6), (-11.0, 3.85, -3.6, 3.9), (-15.0, 3.45, -3.2, 3.6), (-18.8, 3.05, -2.75, 3.15)]
    low = [(-17.4, 2.8, -2.5, 2.95), (-22.5, 2.35, -2.05, 2.5), (-27.0, 1.95, -1.65, 2.05), (-30.8, 1.6, -1.25, 1.6)]
    for s in SIDES:
        bark(y, m, f"calf_low{s}", s, low, [(-20.6, 0.2), (-28.6, 0.15)], 0.6)
    fork(y, m, web, high, [(-5.9, -2.7), (-5.9, 2.5), (-17.2, -2.1), (-17.2, 2.5)], stage)
    y.wedge("box", [(s * x, h, z) for s in SIDES for x, h, z in ((2.5, -6.0, -2.3), (2.5, -6.0, 2.3), (1.15, -31.8, -1.0), (1.15, -31.8, 1.2))], iron, 0.2)
    y.turned("neck", (0, a + 2.6, 0), (0, -1, 0), [(0, 1.55), (0.5, 1.55), (0.6, 1.1), (1.6, 0.95)], m["steel"], 10)
    ball(y, "ankle_ball", a, 1.85, m["bare"], 12, 6)
    under, over = [(-13.9, 2.6, 3.9, 1.4), (-17.5, 2.6, 4.05, 1.5), (-25.0, 2.0, 3.1, 1.3)], [(-4.2, 2.9, 3.55, 0.9), (-6.3, 3.0, 4.3, 1.2), (-10.8, 3.25, 5.0, 1.6), (-15.4, 3.05, 4.75, 1.6)]
    for i, (plate, hs) in enumerate(((under, (-17.4, -22.9)), (over, (-7.9, -13.8)))):
        apron(y, f"shin_plate{i}", plate, m["bone"], 0.65)
        y.bolts(f"shin_bolts{i}", [(s * on(plate, h, 1) * 0.55, h, on(plate, h)) for h in hs for s in SIDES], (0, 0, 1), iron, 0.4, 0.28)
    hood = [(-4.5, 3.35, 4.35, 1.65), (-1.6, 3.6, 4.85, 2.1), (1.4, 3.6, 4.5, 1.9), (3.9, 3.35, 3.1, 1.9), (5.3, 2.7, 1.4, 1.0)]
    apron(y, "hood", hood, m["steel"], 0.7)
    if stage == "heavy":        # a second hood in the place of the lug
        guards.end(y, m, "shin_plate_end", under[-1], 1.2)
        second = [(-3.7, 2.6, 4.95, 0.9), (-1.6, 2.9, 5.35, 0.95), (1.4, 2.9, 5.0, 0.95), (3.5, 2.6, 3.75, 0.95)]
        apron(y, "hood_second", second, m["steel"], 0.5)
        y.bolts("hood_second_bolts", [(s * 1.6, h, on(second, h)) for s in SIDES for h in (0.6, -2.7)], (0, 0, 1), iron, 0.4, 0.26)
    else:       # the lug the leg is hung on a crane by, along the hood's ridge
        y.bolts("hood_bolts", [(s * 2.1, h, on(hood, h)) for s in SIDES for h in (0.9, -3.0)], (0, 0, 1), iron, 0.42, 0.3)
        y.wall("lug", "+x", -0.4, [(0.9, 4.9), (2.9, 3.4), (4.3, 1.2), (5.0, 1.3), (4.5, 3.3), (2.9, 5.7), (1.9, 6.4), (1.0, 6.2)], 0.8, iron, 0.12, holes=[circle(0.5, 6, 0.5, (1.95, 5.35))])
    held(y, m, (-8.5, -4.1), (-21.2, -3.5), web + [(-2.1, -19.0), (-1.7, -23.0)], high, stage)


def foot(y, m):
    """The foot under the ankle's ball: a round iron sole with the socket on it, a ring bolted over that, and three claws of bone on straps, tipped with
    iron, one of them the way the leg leans. All within SPIDER_SOLE across, SPIDER_ANKLE under the ankle."""
    iron, steel, bone, b, far = m["iron"], m["steel"], m["bone"], -SPIDER_ANKLE, SPIDER_SOLE / 2
    y.turned("sole", (0, b, 0), (0, 1, 0), [(0, 3.1), (0.3, 3.5), (1.1, 3.5), (1.4, 3.2)], iron, 14)
    y.turned("socket", (0, b + 1.2, 0), (0, 1, 0), [(0, 3.0), (0.4, 2.75), (1.3, 2.45), (1.3, 2.75), (1.75, 2.75), (1.85, 2.6), (1.85, 1.9), (0.9, 1.6)], steel, 14, caps=False)
    y.heads("socket_bolts", (0, b + 3.0, 0), (0, 1, 0), 2.28, 6, iron, 0.26, 0.2)
    for i in range(3):
        c, q = math.cos(math.tau * i / 3), math.sin(math.tau * i / 3)
        turn = lambda x, h, r: (x * c + r * q, h, r * c - x * q)
        y.wedge(f"claw{i}", [turn(s * x, h, r) for s in SIDES for x, h, r in ((1.1, b + 0.4, 2.2), (1.0, b + 2.1, 2.5), (0.95, b + 1.95, 3.3), (0.95, b + 0.4, 3.6), (0.6, b + 0.35, far - 0.2), (0.55, b + 1.0, far - 0.25))], bone, 0.16)
        y.wedge(f"claw_tip{i}", [turn(s * x, h, r) for s in SIDES for x, h, r in ((0.95, b, 3.5), (0.9, b + 1.3, 3.75), (0.55, b, far), (0.45, b + 0.75, far))], iron, 0.1)
        y.bolts(f"claw_bolts{i}", [turn(0, b + 2.05, 2.95)], (0, 1, 0), iron, 0.34, 0.22)
