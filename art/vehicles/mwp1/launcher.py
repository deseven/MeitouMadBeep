"""The MWP1's rocket launcher and a rocket of its, which build_guns.py writes with the other guns: of the walker's own irons and plates and in its paints
(madbeep_mwp1.material). src/MadBeep/Components/Launchers.cs has its figures. Made from the back joint (the origin; x across, y up, z ahead, so it stands
toward -z): a locker of plates in a frame of angle iron with the loader's door behind, in it the well the launcher sinks into, a deck over that with an
eight-sided opening and a hatch of two leaves. In the opening the lift's table with the bright race on it that the fork turns on, in the fork the box of
twenty tubes.
"""
import math

from mathutils import Matrix

from common.blendkit import placed
from kits.yardkit import cham
from vehicles.mwp1.form import SIDES, circle, span, weather, write
from vehicles.mwp1.legs import arc, made
from vehicles.mwp1.pods import coupling

# The turntable's middle in the back mount's space, the trunnions over it, the tubes' x and y in the box and their mouths ahead of the trunnions.
LAUNCHER_TURNTABLE = (0.0, 8.6, -7.5)
LAUNCHER_ELBOW = 4.7
LAUNCHER_TUBES = [(x, y) for y in (1.65, 0.55, -0.55, -1.65) for x in (-2.4, -1.2, 0.0, 1.2, 2.4)]
LAUNCHER_MOUTH = 9.1
# The tube box's half height (its bands) and the frame's floor (its runners' underside, the well's floor).
LAUNCHER_BOX_HALF = 2.3
LAUNCHER_FLOOR = (-6.7, -6.1)
# The well the launcher sinks into when it puts itself away (Launchers.cs's Stow): how far it sinks; the deck's eight-sided opening round the turntable
# (its sides LAUNCHER_WELL from the middle); the hatch's two leaves over it: their hinges (across and up from the turntable's middle, along z) and
# their half length along z.
LAUNCHER_DEPTH = 14.1
LAUNCHER_WELL = 4.6
LAUNCHER_HINGE = (6.0, 0.185)
LAUNCHER_HATCH = 4.8
TAIL = -3.05            # the tubes' open ends behind the trunnions


def frame(y, m):
    """The locker on the joint: angle irons at its corners, round its foot and about its middle, plates between them, the deck on top."""
    iron, steel, worn = m["iron"], m["steel"], m["edge"]
    (_, top, mid), (low, floor) = LAUNCHER_TURNTABLE, LAUNCHER_FLOOR
    under, fore, aft = top - 0.55, -1.15, -12.65        # the deck's underside, the frame's two faces along
    eight = lambda r: [(x, mid + z) for x, z in circle(r / math.cos(math.pi / 8), 8, 0.5)]
    coupling(y, m, (0, 0, -1))
    for s in SIDES:
        y.block(f"hanger{s}", (s * 3.6 - 0.55, low + 0.1, fore - 0.05), (s * 3.6 + 0.55, 7.9, -0.3), iron, 0.12)
        for z, way in ((fore, -1), (aft, 1)):
            y.iron(f"post{s}{way}", [(s * 5.45, low + 0.3, z), (s * 5.45, under, z)], (-s, 0, 0), (0, 0, way), iron, w=1.15, t=0.3, bevel=0.08)
        y.iron(f"foot{s}", [(s * 5.53, low + 0.2, aft), (s * 5.53, low + 0.2, fore + 0.08)], (-s, 0, 0), (0, 1, 0), iron, w=1.1, t=0.3, bevel=0.08)
        x = span(s, 5.1, 5.5)
        y.block(f"belt{s}", (x[0], -1.5, aft + 1.1), (x[1], -0.55, fore - 1.1), iron, 0.08)
        way = "+x" if s > 0 else "-x"
        y.wall(f"side_low{s}", way, s * 4.8, cham(aft + 0.5, low + 0.7, fore - 0.5, -1.3, 0.1), 0.35, steel, 0, warp=0.04, cuts=3.3, lying=True)
        y.wall(f"side_high{s}", way, s * 4.8, cham(aft + 0.5, -0.8, fore - 0.5, under, 0.1), 0.35, m["skin"], 0, warp=0.04, cuts=3.3, lying=True)
        y.rivets(f"side_rivets{s}", [((s * 5.45, h, z), (s, 0, 0)) for z in (fore - 0.6, aft + 0.6) for h in (-5.0, -2.9, 0.8, 3.0, 5.2, 7.3)]
                 + [((s * 5.5, -1.02, z), (s, 0, 0)) for z in (-3.1, -5.3, -7.5, -9.7, -11.3)], worn, 0.24, 0.1)
        y.block(f"runner{s}", (s * 3.4 - 0.5, low, aft + 0.5), (s * 3.4 + 0.5, low + 0.4, fore - 0.5), iron, 0.08)
        # What the lift's table runs on, and the brackets that hold the hatch's pins.
        x = span(s, 4.5, 4.78)
        y.block(f"lift_rail{s}", (x[0], floor, mid - 0.45), (x[1], under, mid + 0.45), worn, 0)
        hinge = s * LAUNCHER_HINGE[0], top + LAUNCHER_HINGE[1]
        for t in SIDES:
            z = mid + t * (LAUNCHER_HATCH + 0.25)
            y.wall(f"hatch_lug{s}{t}", "+z", z - 0.18, [(s * 5.2, under - 0.3), (s * 5.95, under - 0.3), (s * 6.3, hinge[1] - 0.25), (s * 6.3, hinge[1] + 0.15), (s * 6.1, hinge[1] + 0.33),
                                                      (s * 5.85, hinge[1] + 0.33), (s * 5.2, top - 0.05)], 0.36, iron, 0.05)
            y.turned(f"hatch_pin{s}{t}", (*hinge, z), (0, 0, t), [(0, 0.17), (0.28, 0.17)], worn, 6)
    y.iron("foot_back", [(-5.58, low + 0.15, aft - 0.08), (5.58, low + 0.15, aft - 0.08)], (0, 0, 1), (0, 1, 0), iron, w=1.1, t=0.3, bevel=0.08)
    y.plate("floor", [(x, floor - 0.3, z) for x, z in cham(-5.3, aft + 0.2, 5.3, fore - 0.2, 0.1)], (0, -1, 0), 0.3, steel, 0)
    y.wall("front", "+z", fore - 0.6, cham(-5.3, low + 0.6, 5.3, under, 0.1), 0.35, iron, 0, lying=True)
    y.wall("well", "+y", floor - 0.1, [(x, z) for x, z in ((-4.8, -12.3), (4.8, -12.3), (4.8, -1.7), (-4.8, -1.7))], under - floor + 0.1, m["pit"], 0, holes=[eight(LAUNCHER_WELL + 0.12)])
    y.wall("deck", "+y", under, cham(-5.72, -12.9, 5.72, -0.9, 0.5), top - under, steel, 0.12, holes=[eight(LAUNCHER_WELL)])
    for s in SIDES:
        y.wall(f"lug{s}", "+x", s * 4.3 - 0.22, [(-2.55, top - 0.1), (-2.2, top + 0.42), (-2.0, top + 0.6), (-1.5, top + 0.6), (-1.3, top + 0.42), (-0.95, top - 0.1)], 0.44, iron, 0.035,
               holes=[circle(0.18, 6, 0.5, (-1.75, top + 0.32))])
    y.bolts("deck_bolts", [(x, top, -1.75) for x in (-5.2, -2.9, -1.0, 1.0, 2.9, 5.2)], (0, 1, 0), iron, 0.3, 0.18)
    loader(y, m, aft, under)
    lift(y, m)


def loader(y, m, z, top):
    """The frame's back at z, which the rockets are put in by: a door on two strap hinges with a bolt across to the post, a lip over it against the rain, a
    step under it and a grip beside it for who stands there; over it a plate."""
    iron, worn, low, f = m["iron"], m["edge"], LAUNCHER_FLOOR[0], z - 0.05       # f: the door's face
    y.wall("back", "-z", z + 0.34, cham(-5.3, low + 0.6, 5.3, top, 0.1), 0.15, iron, 0, lying=True)
    y.wall("back_high", "-z", z + 0.2, cham(-4.2, 5.3, 4.2, top - 0.15, 0.3), 0.3, m["skin"], 0.1, lying=True)
    y.bolts("back_bolts", [(x, h, z - 0.1) for x in (-3.6, 3.6) for h in (5.85, 7.35)], (0, 0, -1), iron, 0.3, 0.2)
    y.wall("door", "-z", z + 0.2, cham(-3.9, -5.3, 3.75, 4.55, 0.55), 0.25, m["ochre"], 0.1, warp=0.04, cuts=3.3, dents=[(1.2, -3.6, 2.6, -0.17)], lying=True)
    y.iron("door_lip", [(-4.15, 5.2, z + 0.25), (4.15, 5.2, z + 0.25)], (0, 0, -1), (0, -1, 0), iron, w=0.72, t=0.2, bevel=0.05)
    for h in (-3.5, 2.8):
        y.turned(f"door_hinge{h}", (4.05, h - 0.9, f - 0.05), (0, 1, 0), [(0, 0.34), (1.8, 0.34)], worn, 8)
        y.plate(f"door_strap{h}", [(4.1, h - 0.5, f - 0.21), (4.1, h + 0.5, f - 0.21), (-0.9, h + 0.36, f - 0.21), (-1.4, h, f - 0.21), (-0.9, h - 0.36, f - 0.21)], (0, 0, -1), 0.24, iron, 0.06, lying=True)
        y.rivets(f"door_strap_bolts{h}", [((x, h, f - 0.21), (0, 0, -1)) for x in (2.6, 0.9, -0.6)], worn, 0.26, 0.14, sides=6)
    y.rivets("door_rivets", [((x, h, f), (0, 0, -1)) for x in (-3.35, 3.2) for h in (-4.6, -1.9, -0.6, 0.7, 4.0)] + [((x, h, f), (0, 0, -1)) for h in (-4.75, 4.0) for x in (-1.6, 1.4)], iron, 0.2, 0.1)
    y.turned("bolt_boss", (-2.3, -0.5, f), (0, 0, -1), [(0, 0.6), (0.24, 0.6), (0.3, 0.42)], iron, 10)
    y.beam("bolt_bar", [(-1.3, -0.35, f - 0.27), (-4.9, -0.6, f - 0.27)], (0.28, 0.6, 0.3), worn, 0.05)
    y.block("bolt_keep", (-5.0, -1.15, f - 0.19), (-4.45, 0.1, z + 0.05), iron, 0.06)
    y.grip("door_grip", (-4.85, 1.2, z), (-4.85, 4.0, z), (0, 0, -0.34), worn, 0.14)
    y.grip("step", (-2.4, low + 0.7, z + 0.1), (2.4, low + 0.7, z + 0.1), (0, 0, -0.4), worn, 0.17)


def lift(y, m):
    """On the frame's right the lift's gearbox with its motor, the crank to wind it by hand and the cable to it; on its left the rod the tubes are swabbed
    with, in two clips."""
    iron, steel, worn = m["iron"], m["steel"], m["edge"]
    y.block("gearbox", (-5.8, -5.6, -10.2), (-5.1, -2.5, -7.0), iron, 0.16)
    y.bolts("gearbox_bolts", [(-5.8, h, z) for h in (-5.1, -3.0) for z in (-9.7, -7.5)], (-1, 0, 0), worn, 0.24, 0.12)
    y.turned("motor", (-5.75, -4.2, -7.1), (0, 0, 1), [(0, 0.45), (0.3, 0.45), (0.3, 0.68), (2.6, 0.68), (2.75, 0.55), (3.0, 0.3)], steel, 14)
    y.turned("crank_boss", (-5.75, -4.7, -8.7), (-1, 0, 0), [(0, 0.5), (0.25, 0.5), (0.33, 0.25), (0.42, 0.25)], steel, 10)
    y.beam("crank", [(-6.1, -4.9, -8.7), (-6.1, -2.7, -8.7)], (0.5, 0.2, 0.2), iron, 0.04, up=(1, 0, 0))
    y.turned("crank_handle", (-6.05, -2.95, -8.7), (-1, 0, 0), [(0, 0.17), (0.42, 0.17)], worn, 6)
    y.pipe("cable", [(-5.75, -4.2, -4.2), (-5.75, -4.2, -2.4), (-5.7, -3.6, -0.75), (-3.6, -2.9, -0.6)], 0.16, m["pit"], bend=0.7, sides=6, steps=2)
    y.pipe("rod", [(5.72, -3.7, -11.3), (5.72, -3.7, -2.6)], 0.15, worn, sides=6)
    y.turned("swab", (5.72, -3.7, -4.3), (0, 0, 1), [(0, 0.2), (0.15, 0.4), (1.9, 0.4), (2.05, 0.2)], m["pit"], 8)
    for z in (-10.4, -6.2):
        y.block(f"rod_clip{z}", (5.1, -4.05, z - 0.25), (5.95, -3.35, z + 0.25), iron, 0.06)


def turntable(y, m):
    """What turns (the origin its middle, in the deck's opening): the lift's table that fills the opening, the bright race on it, the disc with the fork up to
    the trunnions; on its left the motor that tilts the box by the toothed quarter on it, behind it the loader, lower than the box's back in every tilt."""
    iron, steel, worn, e = m["iron"], m["steel"], m["edge"], LAUNCHER_ELBOW
    y.turned("table", (0, -0.4, 0), (0, 1, 0), [(0, 4.3), (0.08, 4.43), (0.38, 4.43), (0.48, 4.33)], steel, 28)
    y.rivets("table_bolts", [((x, 0.08, z), (0, 1, 0)) for x, z in circle(4.18, 16, 0.5)], iron, 0.13, 0.07, sides=6)
    y.turned("race", (0, 0, 0), (0, 1, 0), [(0, 3.92), (0.22, 3.92), (0.3, 3.82), (0.34, 3.7)], worn, 28, caps=False)
    y.turned("disc", (0, 0.28, 0), (0, 1, 0), [(0, 3.65), (0.0, 3.98), (0.2, 3.98), (0.3, 3.86)], iron, 28)
    y.heads("disc_bolts", (0, 0.57, 0), (0, 1, 0), 3.5, 12, steel, 0.22, 0.1)
    y.turned("hub", (0, 0.5, 0), (0, 1, 0), [(0, 1.3), (0.12, 1.3), (0.18, 1.1)], steel, 16)
    for s in SIDES:
        way = "+x" if s > 0 else "-x"
        cheek = [(2.1, 0.5), (1.85, 1.7)] + arc(0, e, 0.9, -12, 192, 8) + [(-1.85, 1.7), (-2.1, 0.5)]
        y.wall(f"cheek{s}", way, s * 3.14, cheek, 0.26, iron, 0.07, holes=[circle(0.78, 8, 0.5, (0, 2.2))])
        y.iron(f"cheek_foot{s}", [(s * 3.39, 0.58, -1.75), (s * 3.39, 0.58, 1.75)], (s, 0, 0), (0, 1, 0), iron, w=0.6, t=0.16, bevel=0.04)
        for z in (-1.35, 1.35):
            y.wedge(f"cheek_web{s}{z}", [(s * (3.38 + d), h, z + k) for d, h in ((0, 0.7), (0.5, 0.7), (0, 2.1)) for k in (-0.1, 0.1)], iron, 0)
        x = 3.38 if s < 0 else 3.6        # over the trunnion's end, on the left over the hub of the toothed quarter
        y.turned(f"bearing{s}", (s * x, e, 0), (s, 0, 0), [(0, 0.8), (0.16, 0.8), (0.28, 0.65), (0.32, 0.3)], steel, 14)
        y.heads(f"bearing_bolts{s}", (s * (x + 0.24), e, 0), (s, 0, 0), 0.52, 5, iron, 0.15, 0.12)
    # The tilting gear, and the lead that fires the rockets up the other cheek.
    y.block("tilt_gearbox", (3.55, 0.74, -1.1), (4.2, 1.75, 0.95), steel, 0.1)
    y.turned("tilt_motor", (3.85, 1.25, 0.9), (0, 0, 1), [(0, 0.4), (0.95, 0.4), (1.07, 0.28)], steel, 10)
    y.wall("pinion_lug", "+x", 3.76, [(-0.65, 1.6), (0.65, 1.6), (0.35, 2.65), (-0.35, 2.65)], 0.18, iron, 0)
    y.turned("pinion", (3.39, e - 2.44, 0), (1, 0, 0), [(0, 0.46), (0.37, 0.46)], worn, 9)
    y.pipe("lead", [(-1.2, 0.6, 1.9), (-2.7, 0.75, 2.3), (-3.6, 1.1, 1.95), (-3.6, e - 1.2, 0.95), (-3.6, e - 0.35, 0.2)], 0.11, m["pit"], bend=0.5, sides=5, steps=2)
    y.block("loader", (-1.6, 0.5, -4.35), (1.6, 1.45, -3.3), iron, 0.12)
    y.block("loader_cover", (-1.3, 1.4, -4.25), (1.3, 1.62, -3.42), steel, 0.06)
    for s in SIDES:
        y.turned(f"loader_ram{s}", (s * 0.75, 1.93, -4.32), (0, 0, 1), [(0, 0.3), (0.7, 0.3), (0.7, 0.16), (1.02, 0.16)], worn, 8)


def tubes(y, m):
    """The box of twenty tubes (the origin on its trunnions): held together by three irons round them, dull ochre plates on its sides, a rocket's nose a
    hand deep in each mouth; behind, bars down the open ends that keep the rockets in when it stands up. On the left trunnion the toothed quarter."""
    iron, steel, worn, pit, h = m["iron"], m["steel"], m["edge"], m["pit"], LAUNCHER_BOX_HALF
    y.block("core", (-2.92, -2.1, TAIL + 0.5), (2.92, 1.6, LAUNCHER_MOUTH - 1.5), pit, 0)
    for i, (x, v) in enumerate(LAUNCHER_TUBES):
        back = TAIL + 0.45 if v == LAUNCHER_TUBES[0][1] else LAUNCHER_MOUTH - 1.6       # only the upper row is seen along its way
        y.turned(f"tube{i}", (x, v, back), (0, 0, 1), [(0, 0.5), (LAUNCHER_MOUTH - back, 0.5), (LAUNCHER_MOUTH - back, 0.41), (LAUNCHER_MOUTH - back - 1.9, 0.41)], steel, 12, caps=False, shade=(1.0, 1.25))
        y.turned(f"bore{i}", (x, v, LAUNCHER_MOUTH - 1.85), (0, 0, 1), [(0, 0.42), (0.02, 0.1)], pit, 8)
        y.turned(f"nose{i}", (x, v, LAUNCHER_MOUTH - 1.6), (0, 0, 1), [(0, 0.34), (0.5, 0.3), (1.35, 0.07)], worn, 8, shade=(1.4, 1.7))
        y.turned(f"end{i}", (x, v, TAIL + 0.55), (0, 0, -1), [(0, 0.5), (0.55, 0.5), (0.55, 0.4)], steel, 8, caps=False)
        y.turned(f"vent{i}", (x, v, TAIL + 0.05), (0, 0, -1), [(0, 0.48), (0.02, 0.1)], pit, 8)
    for i, (z, deep) in enumerate(((-2.5, 0.7), (2.45, 0.7), (7.35, 0.85))):
        y.wall(f"band{i}", "+z", z, cham(-3.1, -h, 3.1, h, 0.25), deep, iron, 0.06, holes=[cham(-2.93, -h + 0.22, 2.93, h - 0.22, 0.2)])
        if i:       # the last one passes close inside the fork
            y.rivets(f"band_bolts{i}", [((s * 3.1, v, z + deep / 2), (s, 0, 0)) for s in SIDES for v in (-1.5, 1.5)], worn, 0.2, 0.08, sides=6)
    for s in SIDES:
        for i, (z0, z1) in enumerate(((-1.75, 2.4), (3.2, 7.3))):
            y.wall(f"side{s}{i}", "+x" if s > 0 else "-x", s * 2.9, cham(z0, -h + 0.15, z1, h - 0.3, 0.2), 0.15, m["ochre"], 0.05)
            y.rivets(f"side_rivets{s}{i}", [((s * 3.05, v, z), (s, 0, 0)) for v in (-1.65, 1.5) for z in (z0 + 0.5, z1 - 0.5)], iron, 0.17, 0.06)
        y.turned(f"stub{s}", (s * 3.0, 0, 0), (s, 0, 0), [(0, 1.05), (0.1, 1.05), (0.12, 0.55), (0.45, 0.55)], steel, 14)
    for i, (z0, z1) in enumerate(((-1.8, 2.45), (3.15, 7.35))):
        y.plate(f"belly{i}", [(x, -h + 0.05, z) for x, z in ((-2.9, z0), (2.9, z0), (2.9, z1), (-2.9, z1))], (0, -1, 0), 0.2, steel, 0, lying=True)
    for x in (-1.8, -0.6, 0.6, 1.8):
        y.block(f"tail_bar{x}", (x - 0.3, -h + 0.1, TAIL - 0.1), (x + 0.3, h - 0.1, TAIL + 0.06), iron, 0)
    y.rivets("tail_bolts", [((x, v, TAIL - 0.1), (0, 0, -1)) for x in (-1.8, -0.6, 0.6, 1.8) for v in (-1.1, 1.1)], worn, 0.16, 0.08)
    # The toothed quarter the box is tilted by: from straight down, where the pinion is at level, round to behind, where it is when the box stands up.
    a0, a1, n = -76, -196, 13
    teeth = [p for i in range(n) for r, k in ((1.84, 0.0), (2.02, 0.28), (2.02, 0.55), (1.84, 0.83)) for p in (arc(0, 0, r, a0 + (a1 - a0) * (i + k) / n, 0, 1)[0],)]
    y.wall("quarter", "+x", 3.42, teeth + arc(0, 0, 0.9, 150, -50, 6), 0.2, worn, 0)
    y.wedge("sight", [(x, v, z) for x in (-2.9, -1.5) for v, z in ((h - 0.1, 8.1), (h - 0.1, 6.3), (h + 0.4, 8.15), (h + 0.43, 6.6))], iron, 0.07)
    y.plate("sight_glass", [(x, v, 8.18) for x, v in ((-2.7, h + 0.02), (-1.7, h + 0.02), (-1.7, h + 0.33), (-2.7, h + 0.33))], (0, 0, 1), 0.05, pit, 0, lying=True)


def leaf(y, m, side):
    """A leaf of the hatch over the well as it lies shut (side 1 the left one, over +x), its origin on its hinge: a plate from the middle of the opening out
    to two knuckles on straps, stiffened along its free edge on the underside, which shows when it hangs open beside the frame; an iron on the left one
    covers the gap between them."""
    iron, worn, h = m["iron"], m["edge"], LAUNCHER_HATCH
    plate = lambda name, a, b, z0, z1, top, thick, mat, bevel, cut=0.0, **k: y.wall(name, "+y", top - thick, cham(min(-side * a, -side * b), z0, max(-side * a, -side * b), z1, cut), thick, mat, bevel, **k)
    plate("plate", 0.42, LAUNCHER_HINGE[0] - 0.02, -h, h, 0.13, 0.3, m["skin"], 0.09, 0.12, warp=0.02, cuts=3.3)
    for z in (-3.0, 3.0):
        y.turned(f"knuckle{z}", (0, 0, z - 0.95), (0, 0, 1), [(0, 0.26), (1.9, 0.26)], worn, 8)
        plate(f"strap{z}", 0.1, 4.3, z - 0.42, z + 0.42, 0.25, 0.14, iron, 0.04)
        y.rivets(f"strap_rivets{z}", [((-side * x, 0.25, z), (0, 1, 0)) for x in (1.1, 2.5, 3.9)], worn, 0.2, 0.06, sides=6)
        x = span(-side, 3.3, 5.0)
        y.block(f"rib{z}", (x[0], -0.25, 1.1 * z - 0.3), (x[1], -0.1, 1.1 * z + 0.3), iron, 0.04)
    x = span(-side, 4.9, 5.55)
    y.block("edge_rib", (x[0], -0.27, -4.1), (x[1], -0.1, 4.1), iron, 0.04)
    y.pipe("pin", [(0, 0, -h + 0.05), (0, 0, h - 0.05)], 0.12, worn, sides=6)
    if side > 0:
        plate("seam", LAUNCHER_HINGE[0] - 0.75, LAUNCHER_HINGE[0] + 0.2, -h + 0.2, h - 0.2, 0.23, 0.12, iron, 0.03)
    y.rivets("plate_rivets", [((-side * x, 0.13, t * (h - 0.35)), (0, 1, 0)) for t in SIDES for x in (1.0, 2.6, 4.2)], iron, 0.17, 0.07)


def rocket(y, m):
    """A rocket in flight along +z (its origin its middle): a dull body with a worn band, a nose, four fins and the nozzle behind."""
    iron, steel = m["iron"], m["steel"]
    y.turned("body", (0, 0, -4.3), (0, 0, 1), [(0, 0.4), (7.6, 0.4), (8.1, 0.36), (8.7, 0.25), (9.3, 0.06)], steel, 12)
    y.turned("band", (0, 0, 1.9), (0, 0, 1), [(0, 0.43), (0.7, 0.43)], m["ochre"], 12)
    y.turned("nozzle", (0, 0, -4.3), (0, 0, -1), [(0, 0.22), (0.6, 0.32)], iron, 10)
    for k in range(4):
        c, q = round(math.cos(math.pi / 2 * k)), round(math.sin(math.pi / 2 * k))
        y.wedge(f"fin{k}", [(c * r - q * t, q * r + c * t, z) for r, z in ((0.35, -2.7), (0.35, -4.4), (1.0, -3.7), (1.0, -4.5)) for t in (-0.05, 0.05)], iron, 0)


# --- written ----------------------------------------------------------------------------------------------------------------------------------

def build(m):
    """Writes the launcher's meshes and the rocket's; returns {the mesh's name: its object}."""
    done, stem = {}, "madbeep_"
    fired = lambda *spots: weather(-9.0, 3.0, 0.82, soot=spots, seed=42.0)
    for name, parts, dirt in (("mwp1_launcher", frame, fired(((0, 8.8, -7.5), 7.5, 0.5))), ("launcher_turret", turntable, fired(((0, 0.5, 0), 5.0, 0.4))),
                              ("launcher_tubes", tubes, fired(((1.5, 0, 9.3), 3.6, 0.9), ((-1.5, 0, 9.3), 3.6, 0.9), ((0, 0, -3.3), 3.6, 0.95))),
                              ("launcher_hatch_left", lambda y, m: leaf(y, m, 1), fired()), ("launcher_hatch_right", lambda y, m: leaf(y, m, -1), fired())):
        done[name], _ = write(name, made(parts, 71 + len(done), m), dirt, stem=stem)
    # The item: all of it with the launcher out and the hatch open, standing on its foot.
    (x, top, z), (hx, hy) = LAUNCHER_TURNTABLE, LAUNCHER_HINGE
    at = {"mwp1_launcher": Matrix.Identity(4), "launcher_turret": Matrix.Translation((x, top, z)), "launcher_tubes": Matrix.Translation((x, top + LAUNCHER_ELBOW, z))}
    at |= {f"launcher_hatch_{side}": Matrix.Translation((x + s * hx, top + hy, z)) @ Matrix.Rotation(s * math.pi / 2, 4, "Z") for side, s in (("left", 1), ("right", -1))}
    flip, pieces = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1))), []
    for name, game in at.items():
        piece = placed(done[name], (0, 0, 0))
        piece.data = piece.data.copy()
        piece.data.transform(flip @ Matrix.Translation((0, -LAUNCHER_FLOOR[0], -z)) @ game @ flip)
        pieces.append(piece)
    done["pod_launcher"], _ = write("pod_launcher", pieces, fired(), stem=stem)
    done["rocket"], _ = write("rocket", made(rocket, 79, m), None, stem=stem)
    return done
