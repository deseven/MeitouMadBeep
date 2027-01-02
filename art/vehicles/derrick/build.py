"""Builds the drillers' Derrick in Blender (headless) and writes its meshes: one tapering lattice mast, 12 m long, that lies on its side and flies
(mast.py). Its foot is the front: on a floor of grating between the two lower legs sit the pilots, before the wide frame of the mouth where the two
upper legs are sawn off; behind them, a step higher, the hold with a bench across its back; over the bench the pale header tank stands on the upper legs and
the rotor turns on its lid. Then the engine in the open lattice on two bearers, threaded on one shaft: ahead of it the gears with the column up through the
tank, behind it the radiator and the tail shaft. The cable drum lies in the mast's back; its cable runs to the sheaves of the crown at the thin end,
where the tail rotor turns in a square frame. A pale tank on each flank, with the skids under them.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/derrick/build.py -- <textures dir> <out dir>

Writes madbeep_derrick_<name>.mesh for the body, the fan, the rotors (rotor, rotor_long, tailrotor) and what is fitted to it (fits.py: turret_left,
turret_right, cargo, armour_scrap, armour_plates), and their materials (madbeep_derrick_rig.material); --picture the one from above for its window.

Units are the game's (10 to a metre; x across, +x the left, y up, z forward), the origin in the middle of the physics box (24 by 18 by 60). The places
below are Derrick.cs's too: change both.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, picture, placed, reset, write_tiled_materials  # noqa: E402
from kits import rigkit as wk  # noqa: E402
from vehicles.derrick import fits  # noqa: E402
from vehicles.derrick import mast as dm  # noqa: E402
from kits.rigkit import *  # noqa: E402
from vehicles.derrick.mast import AFT, BACK, CUT, FORE, FRONT, HOLD, PORTAL, RUST, UP, block, channel, half, high, ibeam, iron, knee, low  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1:][1]
PREFIX = "madbeep_derrick_rig_"

GROUND = -16.0                                                               # the skids' undersides
PILOT, MATE, BENCH = V((-4.9, FORE, 20)), V((4.9, FORE, 20)), V((0, HOLD, -5.5))
HUB, REACH, REACH_LONG, CONE = V((0, 22.6, -10.5)), 67.0, 73.0, math.radians(1.6)
TANK, TANK_R, TANK_H = V((0, 13.95, -10.5)), 7.4, 4.0                         # the header tank, on the upper legs
ENGINE = V((0, 1.2, -26.5))                                                  # the middle of its underside, on the bearers
SHAFT = 5.1                                                                  # the height of the shaft through it: a V12's
FAN = V((0, 10.2, -41.4))
DRUM = V((0, 16.0, -51.0))
CROWN = V((0, 15.8, -82.2))                                                  # the sheaves' pin
TAIL, TAIL_REACH = V((2.3, 12.4, -97.2)), 7.2
LAMP = V((5.6, -1.7, 34.6))
SKID, FLANK_Y, FLANK_R = 12.2, -10.2, 3.5                                    # the flank tanks
X = V((1, 0, 0))


# --- the front ------------------------------------------------------------------------------------------------------------------------------

def feet(m):
    """The four plates the mast once stood on: two ahead of the pilots' floor, two behind their heads."""
    x, parts = Mould("feet"), []
    for sx in (-1, 1):
        dm.foot(x, m, FRONT, sx, -1, 0.45)
        f = dm.foot(x, m, CUT, sx, 1)
        if sx > 0:                                                           # the wells its crew has drilled
            parts += mark("tally", m, f.moved(w=1.0), "tally", 4.2, 4.8, m["other"], 0.05)
    return parts + [x.done()]


def fore(m):
    """The pilots' floor, their seats, the rail, the panel, the helm."""
    parts = deck("fore", m, -8.6, 8.6, 16.2, 32.8, FORE, beams=None)
    x = Mould("fore_sills")
    for z in (31.9, 24.3, 16.9):
        w = half(z) - 0.75
        ibeam(x, (-w, FORE - 1.7, z), (w, FORE - 1.7, z), 1.5, 1.4, m["brace"], tone=1.1)
    rail_y, side = FORE + 7.4, 9.7
    for y, r in ((rail_y, 0.5), (FORE + 3.9, 0.36)):                         # from the mouth's one side bar round the front to the other
        z = 31.2 - (y + 7.6) * 1.0
        x.pipe([(-half(z) + 0.5, y, z), (-side, y, 33.2), (side, y, 33.2), (half(z) - 0.5, y, z)], r, m["lead"], 8, 2.4, 3, tones=[1.0, 1.0])
        for s in (-1, 1):                                                    # a socket on the bar's back
            x.box(Frame((s * (half(z) + 0.05), y, z), (-s, 0, 0), UP), 2.0, r * 2 + 0.5, 1.25, m["brace"], 0.12, tone=1.2)
    for u in (-9.0, 0.0, 9.0):
        x.turned((u, FORE - 0.2, 33.2), UP, [(0, 0.85), (0.5, 0.85), (0.6, 0.45), (7.6, 0.45)], m["lead"], 7, tones=[0.8, 1.2, 0.95, 1.1])
    x.pipe([(-8.6, FORE + 1.0, 28.6), (8.6, FORE + 1.0, 28.6)], 0.36, m["raw"], 6)              # the foot rail
    for u in (-8.2, 0.0, 8.2):
        x.box(Frame((u, FORE - 0.1, 28.6), UP), 0.9, 0.7, 1.1, m["brace"], 0.0)
    parts.append(x.done())
    parts += seat("pilot", m, PILOT) + seat("mate", m, MATE)
    parts += panel_(m) + lever("collective", m, (-0.9, FORE, 22.4), (0, 5.4, -1.6)) + lever("brake", m, (0.9, FORE, 23.2), (0, 5.0, 0.8))
    return parts + lamp("lamp", m, tuple(LAMP), (0, -0.35, 1), (LAMP.x, FORE + 3.9, 33.2), 1.15)


def panel_(m):
    """The pilot's panel over the rail: a plate with three gauges, their cans and pipes behind it, a valve wheel at each hand, the helm's column out of
    its foot."""
    from poses.riders import wheel
    x, f = Mould("panel"), Frame((PILOT.x + 0.3, 1.3, 30.1), (0, 0.45, -0.89), (0, 0.89, 0.45))
    x.rect(f, 7.8, 4.4, [(0.1, -0.15), (0.2, 0), (0.7, 0), (0.85, -0.15)], m["other"], 0.7, 2, (True, True), tones=[0.95, 1.1, 1.15, 1.3])
    x.pipe([f.p(-2.9, -1.55, -0.5), f.p(2.9, -1.55, -0.5)], 0.3, m["raw"], 6)
    for u, v, r in ((0.0, 0.35, 1.4), (-2.4, 0.8, 0.8), (2.4, 0.8, 0.8)):
        x.turned(f.p(u, v, 0.7), f.out, [(0, r), (0.42, r), (0.42, r * 0.8), (0.2, r * 0.78)], m["iron"], 12, (False, True), tones=[0.8, 1.6, 1.2, 1.0], caps_mat=(None, m["glass"]), caps_tone=(1, 2.0))
        x.bar(f.p(u - r * 0.1, v - r * 0.1, 0.95), f.p(u + r * 0.5, v + r * 0.35, 0.95), 0.1, 0.06, m["iron"], f.out)
        x.turned(f.p(u, v, 0.12), -f.out, [(0, r), (0.2, r), (0.25, r * 0.86), (1.1, r * 0.86), (1.25, r * 0.7)], m["iron"], 10, (False, True), tones=[0.9, 1.3, 0.9, 1.1, 1.4])
        x.pipe([f.p(u, v - r * 0.8, -0.5), f.p(u, -1.55, -0.5)], 0.24, m["raw"], 5)
    for s in (-1, 1):                                                        # the pipes it reads, up through the floor, a valve in each
        p = f.p(s * 2.9, -1.3, -0.5)
        x.pipe([(p.x, FORE - 1.4, p.z + 0.4), (p.x, p.y - 1.2, p.z + 0.4), p], 0.5, m["lead"], 8, 1.2, 2)
        x.turned((p.x, FORE - 0.05, p.z + 0.4), UP, [(0, 1.05), (0.35, 1.05), (0.4, 0.6)], m["flange"], 8, (False, False), tones=[0.8, 1.3, 1.0])
        wk._handwheel(x, m, f.p(s * 2.8, -1.15, 1.5), f.out, 1.05)
        x.turned(f.p(s * 2.8, -1.15, 0.7), f.out, [(0, 0.55), (0.5, 0.5), (0.5, 0.24), (0.95, 0.24)], m["lead"], 7, (False, False), tones=[0.9, 1.1, 0.9, 1.0])
    hub, n, _ = wheel(tuple(PILOT), 2.0)
    foot_ = V(hub) - V(n) * ((29.6 - hub[2]) / -n[2])
    x.pipe([(foot_.x, FORE, 30.4), (foot_.x, foot_.y - 0.4, 30.4), foot_ + V(n) * -0.1], 0.6, m["lead"], 8, 1.6, 3)
    return helm("helm", m, tuple(PILOT), 29.6) + [x.done()]


# --- the hold -------------------------------------------------------------------------------------------------------------------------------

def hold(m):
    """The hold's floor, a step higher and free, with the bench across its back."""
    parts = deck("hold_a", m, -7.7, 7.7, 4.0, 15.6, HOLD, beams=None) + deck("hold_b", m, -6.5, 6.5, -7.6, 4.0, HOLD, beams=None)
    x = Mould("hold_sills")
    channel(x, (-8.4, FORE + 1.2, 15.9), (8.4, FORE + 1.2, 15.9), V((0, 0, 1)), 2.7, 0.5, m["leg"])      # the step's riser
    for z in (13.6, 4.0, -6.6):
        w = half(z) - 0.8
        ibeam(x, (-w, HOLD - 1.65, z), (w, HOLD - 1.65, z), 1.4, 1.3, m["brace"], tone=1.05)
    parts.append(x.done())
    return parts + bench(m)


def bench(m):
    """A bench for three: a plank of sheet on two bent pipes, hide cushions strapped on, its back a rail with three more."""
    x, f = Mould("bench"), Frame(BENCH, "+z")
    for s in (-1, 1):
        x.pipe([f.p(s * 5.2, 0, 4.4), f.p(s * 5.2, 3.2, 4.4), f.p(s * 5.2, 3.2, -1.0), f.p(s * 5.2, 9.6, -1.6)], 0.42, m["lead"], 7, 1.0, 2)
        x.pipe([f.p(s * 5.2, 0, -0.6), f.p(s * 5.2, 3.2, -0.6)], 0.4, m["lead"], 6)
        for w in (4.4, -0.6):
            x.box(Frame(f.p(s * 5.2, 0, w), UP), 1.6, 1.6, 0.3, m["brace"], 0.0, tone=1.2)
    pan = Frame(f.p(0, 3.2, 1.9), UP, "+z")
    x.box(pan, 15.9, 5.4, 0.5, m["brace"], 0.12, (True, True), tone=1.1)
    lean = math.atan(0.09)
    u, out = UP * math.cos(lean) - f.out * math.sin(lean), f.out * math.cos(lean) + UP * math.sin(lean)
    for i in (-1, 0, 1):
        x.rect(Frame(pan.p(i * 5.3, 0), UP, "+z"), 4.9, 5.0, [(0.4, 0), (1.0, 0.1), (1.3, -0.35)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2], caps_tone=(1, 1.1))
        x.box(Frame(pan.p(i * 5.3, 0), UP, "+z"), 5.2, 0.6, 1.05, m["leather"], 0.0, (False, True), z=0.32, v=0.9, tone=0.9)
        c = f.p(i * 5.3, 7.4, -1.38)
        x.rect(Frame(c - out * 0.14, out, u), 4.8, 3.9, [(0, 0), (0.42, 0.08), (0.68, -0.3)], m["hide"], 0.6, 1, (True, True), tones=[0.6, 1.05, 1.15])
    for y in (6.2, 8.6):
        c = f.p(0, y, -1.5 - 0.09 * (y - 7.4))
        x.box(Frame(c - out * 0.42, out, u), 15.9, 0.9, 0.36, m["brace"], 0.0, (True, True), tone=1.2)
    return [x.done()]


# --- the tank the rotor stands on -----------------------------------------------------------------------------------------------------------

def header(m):
    """The pale header tank across the upper legs, ribbed for the rotor's weight, the bearing on its lid, its belly over the bench."""
    x = Mould("tank_beams")
    for z in (TANK.z + 7.9, TANK.z - 7.9):
        w = half(z) - iron(z) * 0.5
        ibeam(x, (-w, high(z) - 0.85, z), (w, high(z) - 0.85, z), 1.8, 1.6, m["brace"], tone=1.1)
    parts = [x.done()]
    reseed(31)
    parts += tank("header", m, TANK, TANK_R, TANK_H, hoops=0, ribs=0, hatch=(0.26, 0, 0.97), glass=None, runs=2, vent=False, mat=m["shell"])
    x = Mould("tank_ribs")
    for i in range(6):                                                       # on from the lid's bars, down the wall to the ring
        a = math.tau * (i + 0.25) / 6
        o = V((-math.cos(a), 0, math.sin(a)))
        x.bar(TANK + o * (TANK_R + 0.3) + UP * 0.4, TANK + o * (TANK_R + 0.3) + UP * (TANK_H + 0.75), 1.0, 0.75, m["frame"], o, tones=[1.1, 1.3])
        x.bar(TANK + o * (TANK_R + 0.72) + UP * (TANK_H + 0.42), TANK + o * TANK_R * 0.6 + UP * (TANK_H + 1.45), 1.0, 0.5, m["frame"], UP, tones=[1.3, 1.2])
        x.bolt(TANK + o * (TANK_R + 0.66) + UP * 1.3, o, m["raw"], 0.32)
        x.bolt(TANK + o * (TANK_R + 0.66) + UP * (TANK_H - 0.5), o, m["raw"], 0.32)
    x.turned(TANK + UP * 0.02, -UP, [(0, 6.1), (0.7, 5.9), (1.3, 4.6), (1.6, 1.8)], m["shell"], 16, (False, True), tones=[0.7, 0.75, 0.7, 0.6])
    top = TANK.y + TANK_H + 0.55 + TANK_R * 0.24
    x.turned((0, top - 0.5, TANK.z), UP, [(0, 2.5), (0.7, 2.5), (0.8, 2.1), (1.5, 1.75), (HUB.y - top - 0.75, 1.65), (HUB.y - top - 0.65, 1.2)], m["iron"], 12, (False, True), tones=[0.9, 1.35, 1.0, 1.1, 1.5, 1.2])
    for i in range(6):
        a = math.tau * (i + 0.75) / 6
        x.bolt((math.cos(a) * 2.15, top + 0.2, TANK.z + math.sin(a) * 2.15), UP, m["raw"], 0.3)
    return parts + [x.done()]


def gears(m):
    """The rotor's gears behind the bench, the column from them up into the tank, the shaft they sit on."""
    x, z = Mould("gears"), HUB.z
    ibeam(x, (-half(z) + 1.4, -1.6, z), (half(z) - 1.4, -1.6, z), 2.6, 1.4, m["brace"], tone=1.05)
    f = Frame((0, -0.9, z), UP)
    x.rect(f, 5.6, 4.6, [(0, 0.7), (0.7, 0.7), (0.9, 0), (8.0, 0), (8.9, -0.6), (9.2, -1.1)], m["iron"], 1.2, 2, tones=[0.9, 1.3, 1.0, 1.15, 1.45, 1.35])
    for u in (-1, 1):
        for v in (-1, 1):
            x.bolt(f.p(u * 2.9, v * 2.4, 0.7), UP, m["raw"], 0.4)
    x.turned((0, 8.0, z), UP, [(0, 2.1), (0.6, 2.1), (0.65, 1.35), (4.0, 1.35), (4.1, 2.0), (4.7, 2.0)], m["lead"], 10, tones=[0.9, 1.3, 0.95, 1.0, 1.0, 1.2])
    for s in (-1, 1):                                                        # its bearing's caps
        x.turned((s * 2.75, SHAFT, z), (s, 0, 0), [(0, 2.0), (0.4, 2.0), (0.45, 1.5), (0.8, 1.4)], m["iron"], 12, (False, True), tones=[0.9, 1.4, 1.0, 1.3])
        for i in range(5):
            a = math.tau * i / 5
            x.rivet((s * 3.15, SHAFT + math.cos(a) * 1.75, z + math.sin(a) * 1.75), (s, 0, 0), m["raw"], 0.26, 1.3)
    # the shaft: through whatever engine is on the bearers to the radiator's bearing
    x.turned((0, SHAFT, z - 2.2), "-z", [(0, 1.7), (0.7, 1.7), (0.75, 0.7), (1.6, 0.7), (1.6, 1.35), (2.2, 1.35), (2.2, 0.62), (z - 2.2 - FAN.z + 0.4, 0.62)], m["raw"], 10, tones=[0.9, 1.3, 0.8, 0.8, 1.3, 1.3, 0.9, 1.0])
    return [x.done()]


# --- the engine's bay -----------------------------------------------------------------------------------------------------------------------

def bay(m):
    """Two bearers for any engine, the beams that carry them, behind them the radiator between two posts."""
    x = Mould("bearers")
    for s in (-1, 1):
        ibeam(x, (s * 1.55, ENGINE.y - 0.7, -13.4), (s * 1.55, ENGINE.y - 0.7, -41.6), 1.4, 1.4, m["leg"])
    for z in (-15.6, -38.4):
        w = half(z)
        ibeam(x, (-w + 0.3, ENGINE.y - 2.1, z), (w - 0.3, ENGINE.y - 2.1, z), 1.8, 1.4, m["brace"], tone=1.05)
        for s in (-1, 1):
            if z < -30:                                                      # there the legs have risen: it hangs under them
                x.box(Frame((s * (w - 0.02), 0, z), (s, 0, 0)), 2.2, low(z) + 1.7 - (ENGINE.y - 2.9), 0.5, m["brace"], 0.1, v=(low(z) + 1.7 + ENGINE.y - 2.9) / 2, tone=1.1)
                for y in (ENGINE.y - 2.1, low(z) + 0.9):
                    for d in (-0.6, 0.6):
                        x.bolt((s * (w + 0.46), y, z + d), (s, 0, 0), m["iron"], 0.34, tone=1.5)
    parts = [x.done()]
    x, z = Mould("radiator"), AFT + 0.2
    f = Frame((0, 10.2, z), "+z")
    x.box(f, 10.2, 6.6, 1.0, m["hole"], 0.0, (True, True), tone=1.5)
    for i in range(13):                                                      # its fins
        u = -4.8 + 9.6 * i / 12
        for o in (1.0, -0.14):
            x.box(f, 0.22, 6.4, 0.14, m["flange"], 0.0, (True, True), z=o, u=u, tone=1.7)
    for v in (-3.7, 3.3):                                                   # its tanks
        x.rect(f.moved(v=v, w=-0.5), 10.8, 1.5, [(0, -0.15), (0.15, 0), (1.85, 0), (2.0, -0.15)], m["other"], 0.5, 1, (True, True), tones=[0.9, 1.05, 1.05, 1.2])
    for s in (-1, 1):
        block(x, (s * 5.4, 6.0, z + 0.5), (s * 5.4, 14.4, z + 0.5), 0.9, 2.0, m["leg"], "+z")
    x.turned((-2.6, 14.1, z + 1.0), UP, [(0, 0.55), (0.6, 0.55), (0.65, 0.75), (1.1, 0.75), (1.2, 0.5)], m["raw"], 8, (False, True), tones=[0.8, 0.9, 1.1, 1.3, 1.2])
    x.turned((FAN.x, FAN.y, z + 1.0), "+z", [(0, 3.35), (0, 3.6), (1.1, 3.6), (1.1, 3.35), (0, 3.35)], m["brace"], 18, (False, False), tones=[1.0, 1.1, 1.4, 1.2, 0.7])     # the fan's shroud
    x.bar((-5.0, FAN.y, z + 1.2), (-3.5, FAN.y, z + 1.2), 0.8, 0.3, m["brace"])
    x.bar((3.5, FAN.y, z + 1.2), (5.0, FAN.y, z + 1.2), 0.8, 0.3, m["brace"])
    # the shaft's bearing under it, the belt up to the fan
    ibeam(x, (-half(AFT) + 1.3, SHAFT - 1.9, AFT + 0.6), (half(AFT) - 1.3, SHAFT - 1.9, AFT + 0.6), 1.6, 1.3, m["brace"], tone=1.05)
    x.rect(Frame((0, SHAFT - 1.3, AFT + 0.6), UP), 3.4, 1.6, [(0, 0), (0.5, 0), (0.7, -0.3), (2.0, -0.45), (2.5, -0.8)], m["iron"], 0.4, 1, tones=[0.8, 1.2, 1.0, 1.1, 1.4])
    x.turned((0, SHAFT, FAN.z + 0.3), "+z", [(0, 1.15), (0.1, 1.15), (0.3, 1.0), (0.5, 1.15), (0.6, 1.15)], m["raw"], 10, tones=[1.1, 1.3, 0.7, 1.3, 1.1])
    for s in (-1, 1):
        x.bar((s * 1.05, SHAFT, FAN.z + 0.6), (s * 0.75, FAN.y, FAN.z + 0.6), 0.16, 0.42, m["rubber"], "+z")
    return parts + [x.done()]


def fan(m):
    """The radiator's fan about its hub, looking ahead; it turns with the engine."""
    x = Mould("fan")
    x.turned((0, 0, -0.3), "+z", [(0, 0.95), (0.5, 0.95), (0.55, 0.6), (0.7, 0.75), (1.1, 0.75), (1.15, 0.4)], m["raw"], 10, tones=[0.9, 1.2, 0.8, 1.2, 1.2, 1.3])
    for i in range(6):
        a = math.tau * i / 6
        o, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        x.loft([[o * r + t * (u * w) + V((0, 0, 1)) * (u * w * 0.42 + e) for u, e in ((-1, -0.06), (1, -0.06), (1, 0.06), (-1, 0.06))] for r, w in ((0.7, 0.42), (1.6, 0.8), (3.05, 0.95))], m["sheet"], tones=[0.9, 1.1, 1.2])
    return [x.done()]


# --- the tail -------------------------------------------------------------------------------------------------------------------------------

def drum(m):
    """The cable drum in the mast's back, its bearings on the upper legs, and the cable from it to the crown's sheaves."""
    x, w, r, big = Mould("drum"), 3.55, 2.75, 3.95
    ridges = 7
    prof = [(-w, r * 0.94)]
    for i in range(ridges):
        t = -w + 2 * w * (i + 0.5) / ridges
        prof += [(t - 0.34, r * 1.04), (t + 0.34, r * 1.04), (t + 0.5, r * 0.93)]
    x.turned(DRUM, "+x", prof, m["cable"], 14, (False, False), tones=[0.9] + [1.9, 1.9, 0.9] * ridges)
    for s in (-1, 1):
        x.turned(DRUM + X * s * w, (s, 0, 0), [(0, r * 0.8), (0, big), (0.62, big), (0.74, big - 0.12), (0.74, big - 0.75), (0.4, big - 0.85), (0.4, 1.35), (0.9, 1.2), (1.5, 1.1)], m["leg"], 18, (False, True), tones=[0.6, 1.2, 1.35, 1.35, 1.1, 0.75, 0.85, 1.2, 1.2])
        for i in range(6):                                                   # the cheeks' ribs
            a = math.tau * i / 6
            o = V((0, math.cos(a), math.sin(a)))
            x.bar(DRUM + X * s * (w + 0.52) + o * 1.1, DRUM + X * s * (w + 0.52) + o * (big - 0.6), 0.5, 0.3, m["leg"], (s, 0, 0), (False, False), tones=[1.2, 1.2])
        at = DRUM + X * s * (half(DRUM.z) - 1.05)
        x.turned(DRUM + X * s * (w + 0.8), (s, 0, 0), [(0, 0.7), (half(DRUM.z) - w - 0.3, 0.7), (half(DRUM.z) - w - 0.2, 0.5)], m["raw"], 8, tones=[1.0, 1.0, 1.3])
        base = high(DRUM.z) - DRUM.y                                         # a pillow block on the leg
        x.rect(Frame(at + UP * (base - 0.02), UP, "+z"), 1.5, 4.4, [(0, 0), (0.45, 0), (0.55, -0.1)], m["iron"], 0.2, 1, tones=[0.9, 1.4, 1.5])
        x.turned(at - X * 0.65, "+x", [(0, 1.25), (0.1, 1.35), (1.2, 1.35), (1.3, 1.25)], m["iron"], 10, tones=[1.0, 1.4, 1.4, 1.0])
        for d in (-1.65, 1.65):
            x.bolt(at + UP * (base + 0.5) + V((0, 0, d)), UP, m["raw"], 0.38)
    for s in (-1, 1):                                                        # over the crown and down to a clamp on its last beam
        a, b = DRUM + V((s * 1.0, r + 0.1, -0.2)), CROWN + V((s * 1.0, 2.86, 0.2))
        x.turned(a, b - a, [(0, 0.24), ((b - a).length, 0.24)], m["cable"], 6, (False, False), tones=[1.7, 1.7])
        turns = [CROWN + V((s * 1.0, 2.86 * math.cos(q), -2.86 * math.sin(q))) for q in (0.0, 0.4, 0.8, 1.2, 1.57)]
        x.pipe(turns + [V((s * 1.0, low(BACK) + 1.6, CROWN.z - 2.9))], 0.24, m["cable"], 6, 0.0, 1, tones=[1.7, 1.7])
        x.box(Frame((s * 1.0, low(BACK) + 1.4, CROWN.z - 2.9), UP), 1.0, 1.0, 1.2, m["raw"], 0.1)
    return [x.done()]


def crown(m):
    """The crown block at the mast's thin end: two sheaves in three cheeks, half out of its back."""
    x, r = Mould("crown"), 3.1
    for s in (-1, 1):
        x.turned(CROWN + X * s * 1.0, "+x", [(-0.32, r * 0.3), (-0.32, r * 0.72), (-0.5, r * 0.78), (-0.5, r), (-0.12, r * 0.9), (0.12, r * 0.9), (0.5, r), (0.5, r * 0.78), (0.32, r * 0.72), (0.32, r * 0.3)], m["accent"], 18,
                 tones=[1.0, 0.8, 1.2, 1.5, 0.6, 0.6, 1.5, 1.2, 0.8, 1.0])
    for u in (-1.95, 0.0, 1.95):
        y = high(CROWN.z) - 1.9 - CROWN.y
        shape = ((-2.6, y), (2.6, y), (1.5, 0.9), (0.7, 1.5), (-0.7, 1.5), (-1.5, 0.9))
        x.loft([[CROWN + V((u + e, v, -d)) for d, v in shape] for e in (-0.24, 0.24)], m["leg"], points=[1.0, 1.0, 1.2, 1.35, 1.35, 1.2])
    x.turned(CROWN - X * 2.75, "+x", [(0, 0.6), (0.1, 0.75), (5.4, 0.75), (5.5, 0.6)], m["raw"], 8, tones=[1.2, 1.2, 1.2, 1.2])
    for d in (-2.0, 2.0):                                                    # what carries the cheeks, from leg to leg
        z = CROWN.z + d
        block(x, (-half(z) + 0.7, high(z) - 1.5, z), (half(z) - 0.7, high(z) - 1.5, z), 1.3, 1.1, m["brace"])
    return [x.done()]


def tail(m):
    """The tail shaft, a string of drill pipe; past the crown a square frame round the tail rotor, a beam through it with the gears."""
    x = Mould("tail_shaft")
    a, b = V((0, SHAFT, AFT + 0.2)), V((0, TAIL.y, BACK - 0.6))
    d, n = (b - a).normalized(), (b - a).length
    prof = [(0, 1.1), (1.0, 1.1), (1.1, 0.72)]
    for i in range(1, 4):
        s = n * i / 4
        prof += [(s - 1.9, 0.72), (s - 1.5, 1.1), (s + 1.5, 1.1), (s + 1.9, 0.72)]
    x.turned(a, d, prof + [(n, 0.72)], m["lead"], 8)
    parts, x = [x.done()], Mould("tail_frame")
    c, e, wide, thick = V((TAIL.x * 0.5, TAIL.y, TAIL.z)), TAIL_REACH + 0.9, 3.2, 1.0
    for way, along in (((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)), ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))):
        o, t = V(way), V(along)
        long = e + (thick if way[1] else 0)
        shape = ((-wide / 2, 0), (wide / 2, 0), (wide / 2, thick), (wide / 2 - 0.36, thick), (wide / 2 - 0.36, 0.34), (-wide / 2 + 0.36, 0.34), (-wide / 2 + 0.36, thick), (-wide / 2, thick))
        x.loft([[c + o * (e + v) + t * k * long + X * u for u, v in shape] for k in (-1, -0.33, 0.33, 1)], m["leg"], tones=[RUST, 1.05, 0.95, RUST], points=[1.0, 1.0, 1.35, 1.35, 0.8, 0.8, 1.35, 1.35])
    for sy in (-1, 1):
        for sz in (-1, 1):
            k = c + V((0, sy * e, sz * e))
            for u in (-wide / 2 + 0.1, wide / 2 - 0.1):
                knee(x, m, k + X * u, (0, -sy, 0), (0, 0, -sz), 3.0, 0.34, m["brace"], 0.28)
    y = TAIL.y
    block(x, (0, y, BACK - 0.4), (0, y, c.z - e - 0.3), 1.7, 2.0, m["leg"])   # the beam, from the mast's last frame to the far side
    x.box(Frame((0, y, BACK + 0.1), "-z"), 2 * half(BACK) - 0.8, 6.4, 0.9, m["brace"], 0.14, (True, True), tone=1.1)
    for u in (-1, 1):
        for v in (-1, 1):
            x.bolt((u * 2.6, y + v * 2.3, BACK - 0.78), "-z", m["iron"], 0.42, tone=1.5)
    for v in (-1, 1):
        channel(x, (0, y + v * 2.6, BACK - 0.6), (0, y + v * (e - 0.4), c.z + e + 0.1), V((1, 0, 0)), 1.3, 0.6, m["brace"], -0.3)
    x.rect(Frame((-1.2, y, TAIL.z), "+x"), 3.6, 3.6, [(0, -0.3), (0.3, 0), (2.2, 0), (2.5, -0.4)], m["iron"], 0.8, 2, (True, True), tones=[1.0, 1.2, 1.2, 1.4])
    x.turned((1.2, y, TAIL.z), "+x", [(0, 1.1), (0.5, 0.95), (0.55, 0.6), (0.9, 0.6)], m["raw"], 8, (False, True), tones=[1.0, 1.2, 0.9, 1.0])
    return parts + [x.done()]


# --- what it stands on ----------------------------------------------------------------------------------------------------------------------

def flanks(m):
    """The two long tanks and the skid under each, hung from a beam ahead and a bent pipe behind, both across under the lower legs."""
    parts = []
    for s in (-1, 1):
        n = "left" if s > 0 else "right"
        reseed(380 if s > 0 else 206)                                        # these put a calm part of the texture on the ends: its marks make faces of them
        parts += vessel(f"tank_{n}", m, (s * SKID, FLANK_Y, 11.4), (s * SKID, FLANK_Y, -28.6), FLANK_R, hoops=2, saddles=2, foot=0.62, hatch=0.70, runs=3, mat=m["shell"])
        y = GROUND + 0.95
        toe = V((s * SKID, y + 3.0, 22.0))
        parts += pipe(f"skid_{n}", m, [(s * SKID, y + 1.3, -37.5), (s * SKID, y, -33), (s * SKID, y, 15.5), toe], 0.95, (), bend=3.2)
        x = Mould(f"skid_end_{n}")
        x.flange(toe, toe - V((s * SKID, y, 15.5)), 0.95, m["flange"], 8, blind=True)
        parts.append(x.done())
    x = Mould("carriers")
    z = 5.6
    ibeam(x, (-SKID - 1.6, low(z) - 0.7, z), (SKID + 1.6, low(z) - 0.7, z), 2.2, 1.4, m["leg"])
    for s in (-1, 1):
        for zz, y in ((z, low(z) - 1.4), (-25.0, -5.2)):                     # a strap round the tank, a seat on it
            x.turned((s * SKID, FLANK_Y, zz), "+z", [(-0.8, FLANK_R * 0.99), (-0.75, FLANK_R + 0.32), (0.75, FLANK_R + 0.32), (0.8, FLANK_R * 0.99)], m["brace"], 16, (False, False), tones=[0.7, 1.3, 1.3, 0.8])
            x.box(Frame((s * SKID, FLANK_Y + FLANK_R - 0.2, zz), UP, "+z"), 3.4, 2.6, y - FLANK_Y - FLANK_R + 0.25, m["brace"], 0.0, tone=1.1)
            for u in (-1.2, 1.2):
                if zz < 0:
                    x.bolt((s * SKID + u * 1.05, y + 0.42, zz + 0.85), UP, m["iron"], 0.36, tone=1.5), x.bolt((s * SKID + u * 1.05, y + 0.42, zz - 0.85), UP, m["iron"], 0.36, tone=1.5)
                else:
                    x.bolt((s * SKID + u, low(z) + 0.0, zz), UP, m["iron"], 0.38, tone=1.5)
    z, r = -25.0, 1.15
    y = low(z) - r + 0.05
    x.pipe([(SKID, -5.3, z), (SKID, y - 1.0, z), (half(z) + 1.4, y, z), (-half(z) - 1.4, y, z), (-SKID, y - 1.0, z), (-SKID, -5.3, z)], r, m["lead"], 10, 2.6, 3)
    for s in (-1, 1):
        x.turned((s * SKID, -5.25, z), UP, [(0, 1.95), (0.5, 1.95), (0.55, 1.25)], m["flange"], 10, tones=[0.8, 1.3, 1.0])
        p = V((s * (half(z) - 1.1), low(z) - r, z))                          # clamped under the leg
        x.box(Frame(p + UP * r * 0.2, "-y", "+z"), 2.2, 2.0, r * 1.45, m["brace"], 0.15, (True, True), tone=1.15)
    return parts + [x.done()]


def steps(m):
    """The way up into the hold on each side: a rung on the tank, a grating over it."""
    parts = []
    for s in (-1, 1):
        n, y = "left" if s > 0 else "right", FLANK_Y + FLANK_R + 1.2
        x0, x1 = sorted((s * 9.7, s * 15.6))
        parts += grating(f"step_{n}", m, x0, x1, 6.9, 11.6, y, along="x")
        x = Mould(f"rung_{n}")
        for zz in (7.5, 11.0):
            x.box(Frame((s * SKID, FLANK_Y + FLANK_R - 0.3, zz), UP, "+z"), 4.0, 0.5, y - 0.9 - FLANK_Y - FLANK_R + 0.3, m["brace"], 0.0)
        a = FLANK_Y - 1.4
        x.pipe([(s * (SKID + 3.0), a, 7.4), (s * (SKID + 5.0), a, 7.4), (s * (SKID + 5.0), a, 11.1), (s * (SKID + 3.0), a, 11.1)], 0.36, m["raw"], 6, 0.8, 2)
        parts.append(x.done())
    return parts


def riser(m):
    """The oil goes up from the left tank into the header tank: one thick pipe with its valve at a man's height."""
    x, z = Mould("inlet"), -16.0
    p, q, high_ = V((SKID, FLANK_Y + FLANK_R - 0.4, z)), V((11.0, 0, z)), TANK.y + 2.3
    o = V((q.x, 0, z - TANK.z)).normalized()
    wall = V((TANK.x, high_, TANK.z)) + o * TANK_R
    parts = pipe("riser", m, [p, V((p.x, -4.2, z)), V((q.x, -1.8, z)), V((q.x, high_, z)), wall - o * 0.6], 1.1, (0.0,), bend=2.6)
    x.turned(wall - o * 0.3, o, [(0, 1.85), (0.7, 1.85), (0.8, 1.35), (1.2, 1.2)], m["flange"], 8, (False, False), tones=[0.8, 1.2, 1.1, 1.0])
    x.box(Frame((half(z) - 0.1, high(z) - 1.2, z), "+x"), 1.6, 1.6, 11.0 - half(z), m["brace"], 0.0)       # held to the leg
    return parts + valve("riser_valve", m, V((q.x, 4.4, z)), "+y", 1.1, "+x", 2.4) + [x.done()]


def shade(m):
    """The sunshade for the noon halt, rolled up on the mouth's beam."""
    x, a, b, r = Mould("shade"), V((-5.6, high(PORTAL) + 1.0, PORTAL)), V((6.2, high(PORTAL) + 1.0, PORTAL)), 1.1
    d, n = (b - a).normalized(), (b - a).length
    ties, rings, tones = (0.16, 0.52, 0.86), [], []
    spots = sorted({0.0: 0.86, 0.03: 1.0, 0.97: 1.0, 1.0: 0.86, 0.34: 1.07, 0.69: 1.05, **{t: 0.8 for t in ties}}.items())
    for i, (t, k) in enumerate(spots):
        c = a + d * n * t - UP * r * (1 - k) * 0.9
        rings.append([c + (UP * math.cos(q) + V((0, 0, 1)) * math.sin(q)) * r * k * (1 + 0.05 * math.sin(3 * q + i * 1.7)) for q in (math.tau * u / 10 for u in range(10))])
        tones.append(0.72 if k < 0.84 else 1.02)
    x.loft(rings, m["canvas"], tones=tones, caps_tone=(0.6, 0.6))
    for t in ties:
        x.turned(a + d * (n * t - 0.25) - UP * 0.2, d, [(0, r * 0.86), (0.05, r * 0.98), (0.45, r * 0.98), (0.5, r * 0.86)], m["rope"], 10, (False, False), tones=[0.6, 0.9, 0.9, 0.6])
    return [x.done()]


def body(m):
    parts = dm.lattice(m) + feet(m) + fore(m) + hold(m) + header(m) + gears(m) + bay(m)
    return parts + drum(m) + crown(m) + tail(m) + flanks(m) + steps(m) + riser(m) + shade(m)


# --- the rotors -----------------------------------------------------------------------------------------------------------------------------

BLADES = 4


def blade_(x, m, o, root, tip, chord, up, thick, straps, pitch=0.0, band=None):
    """A blade out along o from root to tip: a drill pipe as its thick edge, which goes ahead (up x o), a skin of sheet folded round it and drawn out thin
    behind; straps: the shares of its length where a plate is bolted round it."""
    lead = up.cross(o).normalized()
    lead, n = lead * math.cos(pitch) + up * math.sin(pitch), up * math.cos(pitch) - lead * math.sin(pitch)
    r, long = thick / 2, tip - root
    nose = [(chord * 0.5 - r + r * math.sin(a), r * math.cos(a)) for a in (0.0, 0.7, 1.35, 1.79, 2.44, math.pi)]
    shape = nose + [(-0.02 * chord, -r * 0.82), (-0.5 * chord, -0.13), (-0.5 * chord, 0.1), (-0.02 * chord, r * 0.86)]
    points = [1.15, 1.35, 1.5, 1.45, 1.2, 0.95, 0.85, 1.1, 1.3, 1.0]
    ring = lambda s, g=0.0: [o * s + lead * (u + (g if u > 0 else -g)) + n * (v + (g if v > 0 else -g)) for u, v in shape]
    spans = [root, root + 0.02 * long, root + 0.34 * long, root + 0.7 * long] + ([root + band[0] * long, root + band[1] * long] if band else []) + [tip]
    mats = [None] * (len(spans) - 1)
    if band:
        mats[-2] = m["accent"]
    x.loft([ring(s) for s in spans], m["sheet"], mats=mats, points=points, tones=[0.9] + [_off_(0.07) for _ in spans[2:]] + [1.15])
    for t in straps:
        s = root + t * long
        x.loft([ring(s + e, 0.16) for e in (-0.5, 0.5)], m["iron"], points=points, shade=1.15)
        for u in (0.22, -0.2):
            for k in (-1, 1):
                x.rivet(o * s + lead * chord * u + n * k * (r * (0.9 if u > 0 else 0.62) + 0.16), n * k, m["raw"], 0.3, 1.3)
    return lead, n


def _off_(e):
    return wk._off(e)


def rotor(m, reach, chord):
    """The rotor about its hub: a wellhead's cross with a blind lid, in each of its four mouths a flanged stub, a blade clamped to it between two plates."""
    x = Mould("cross")
    x.turned((0, -1.9, 0), UP, [(0, 1.0), (0.9, 1.0), (0.95, 1.7), (1.2, 2.05), (2.6, 2.05), (2.9, 1.7), (2.9, 2.1), (3.4, 2.1), (3.5, 1.9)], m["iron"], 12, tones=[0.8, 0.9, 1.0, 1.15, 1.1, 0.9, 1.4, 1.5, 1.4])
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        x.bolt((math.cos(a) * 1.7, 1.5, math.sin(a) * 1.7), UP, m["raw"], 0.34)
    x.turned((0, 1.5, 0), UP, [(0, 0.7), (0.7, 0.7), (0.8, 0.5)], m["raw"], 6, (False, True), tones=[0.9, 1.2, 1.3])
    pitch = math.radians(7)
    for i in range(BLADES):
        a = math.radians(360 / BLADES * i)
        o = V((math.sin(a), 0, math.cos(a)))
        way = (o * math.cos(CONE) + UP * math.sin(CONE)).normalized()
        x.turned(way * 1.4, way, [(0, 1.4), (1.8, 1.15), (2.6, 1.15)], m["iron"], 8, tones=[0.8, 1.0, 1.1])
        x.flange(way * 4.2, way, 1.05, m["flange"], 10, studs=6)
        x.turned(way * 4.3, way, [(0, 1.0), (6.4, 1.0)], m["lead"], 8, tones=[1.0, 1.1])
        lead, n = blade_(x, m, way, 9.2, reach, chord, UP, 1.5, (0.17, 0.45, 0.72), pitch, (0.86, 0.93))
        side = way.cross(UP).normalized() * -1
        for k in (-1, 1):                                                    # the two plates of its clamp
            at = [(5.6, 1.5, 0.92), (8.6, 2.0, 0.86), (12.6, chord * 0.92, 0.84)]
            rings = []
            for s, w, h in at:
                t = min(1.0, max(0.0, (s - 6.5) / 5))
                u, v = side.lerp(lead, t).normalized(), UP.lerp(n, t).normalized()
                rings.append([way * s + u * (p * w * 0.5) + v * k * (h + q) for p, q in ((-1, 0), (1, 0), (1, 0.34), (-1, 0.34))])
            x.loft(rings, m["iron"], tones=[1.05, 1.1, 1.2], points=[0.9, 0.9, 1.25, 1.25])
            for s, w, t in ((6.6, 0.0, 0.1), (10.2, 0.8, 0.8), (10.2, -0.8, 0.8), (11.8, 1.5, 1.0), (11.8, -1.2, 1.0)):
                u, v = side.lerp(lead, t).normalized(), UP.lerp(n, t).normalized()
                x.bolt(way * s + u * w + v * k * 1.18, v * k, m["raw"], 0.34)
    return [x.done()]


def tail_rotor(m):
    """The tail rotor about its hub, turning about x: a small cross with four short blades."""
    x = Mould("tail_cross")
    x.turned((-0.7, 0, 0), "+x", [(0, 1.2), (0.2, 1.45), (1.3, 1.45), (1.4, 1.0), (1.9, 0.9)], m["iron"], 10, tones=[0.8, 1.0, 1.2, 1.4, 1.5])
    for i in range(4):
        a = math.radians(45 + 90 * i)
        o = V((0, math.cos(a), math.sin(a)))
        x.turned(o * 0.9, o, [(0, 0.75), (1.7, 0.62), (1.7, 0.95), (2.2, 0.95), (2.2, 0.55), (3.4, 0.55)], m["lead"], 8, tones=[0.8, 1.0, 1.2, 1.3, 1.0, 1.0])
        blade_(x, m, o, 2.9, TAIL_REACH, 2.9, X, 0.8, (0.16,), math.radians(9), (0.72, 0.9))
    return [x.done()]


def main():
    reset()
    reseed(7)
    m, used = dm.paint(materials("cream", "lead")), []

    def write(name, parts, *dirt):
        used.extend(finish(name, parts, f"{OUT}/meshes/madbeep_derrick_{name}.mesh", PREFIX, *dirt))

    write("body", body(m))
    write("fan", fan(m), -40, -30)
    write("rotor", rotor(m, REACH, 5.8), -40, -30)
    write("rotor_long", rotor(m, REACH_LONG, 6.2), -40, -30)
    write("tailrotor", tail_rotor(m), -40, -30)
    write("turret_left", fits.outrigger(m, 1), GROUND, 2)
    write("turret_right", fits.outrigger(m, -1), GROUND, 2)
    write("cargo", fits.load(m), HOLD - 8, HOLD + 6)
    write("armour_scrap", fits.scrap(m), GROUND, 2)
    write("armour_plates", fits.plates(m), GROUND, 2)
    write_tiled_materials(f"{OUT}/materials/madbeep_derrick_rig.material", PREFIX, used, OUT)
    if PICTURE:                                                              # its blades across, clear of the pilots and of the drum
        made = bpy.data.objects
        picture([made["body"]], PICTURE, [placed(made["rotor"], HUB, (0, 0, math.pi / 4)), placed(made["tailrotor"], TAIL)])


main()
