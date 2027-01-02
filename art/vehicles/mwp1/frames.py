"""The frames that carry the MWP1's six and four legs (build.py), built up of plates as the torso's is: each hangs on the two-legged hips' axle, a
thick plate over either end of it, and reaches out from there fore and aft to the hips. Along its beams lie the rams that swing the legs (drive.py).
In the vehicle's space; MOVE takes them to the legs' mount.
"""
import math

from mathutils import Matrix, Vector

from common import formkit as fk
from kits.yardkit import cham
from vehicles.loris.yard import faces
from vehicles.mwp1 import guards
from vehicles.mwp1.drive import flange, hose, jack, pipe, valves
from vehicles.mwp1.ends import housing
from vehicles.mwp1.form import HIP_Y, HIP_Z, MOUNT, QUAD_FORE, QUAD_HIND, SIDES, SPIDER_ENDS, SPIDER_HIP, span

V = Vector
MOVE = Matrix.Translation((MOUNT[0], -MOUNT[2], -MOUNT[1]))
# Under the torso's floor: the top of what runs along and across there.
TOP = -11.65


def hangers(y, m, mat):
    """Either side a thick plate over the hip's housing that the axle's end goes through, bolted down by a cap; two plates from it to the pelvis, a flange
    above and below."""
    iron = m["iron"]
    for s in SIDES:
        y.wall(f"hanger{s}", faces(s), s * 9.5, cham(-6.6, -20.9, 4.6, TOP - 0.1, (1.9, 1.9, 0.5, 0.5)), 0.9, mat, 0.2, warp=0.04, cuts=3.3)
        y.turned(f"hanger_cap{s}", (s * 10.3, HIP_Y, HIP_Z), (s, 0, 0), [(0, 3.5), (0.15, 3.5), (0.25, 3.38), (0.25, 2.55), (0.5, 2.4), (0.55, 2.1)], m["steel"], 16)
        y.heads(f"hanger_bolts{s}", (s * 10.55, HIP_Y, HIP_Z), (s, 0, 0), 2.96, 6, iron, 0.34, 0.22)
        y.bolts(f"hanger_corners{s}", [(s * 10.4, h, z) for h, z in ((-13.0, 3.5), (-13.0, -5.5), (-18.4, 3.6), (-18.4, -5.6))], (s, 0, 0), iron, 0.42, 0.3)
        x0, x1 = span(s, 6.1, 9.7)
        for way, z in ((1, 3.85), (-1, -5.85)):
            y.wall(f"hanger_side{s}{way}", "+z" if way > 0 else "-z", z, [(x0, -19.6), (x1, -19.6), (x1, TOP - 0.3), (x0, TOP - 0.3)], 0.6, iron, 0)


# --- six legs -----------------------------------------------------------------------------------------------------------------------------------

# Which way each pair's sockets open (degrees from ahead): the middle of where its legs swing.
OPEN = {-1: 135.0, 0: 100.0, 1: 62.0}


def frame_spider(y, m, stage=None):
    """The spider legs' cradle: along either side a rail, across it fore and aft a beam of two webs, at their ends and at the rails' middles the round
    housings that lie on the hips' balls, and a strut from each of the beams' ends down to the pelvis. Before each rail four rams that turn the housings,
    two for the middle one; on each beam the valves with the pipes to its ends; over them the armour's stage (guards.py)."""
    iron, (hx, hy, hz) = m["iron"], SPIDER_HIP
    hangers(y, m, iron)
    z0, z1, foot = HIP_Z - hz, HIP_Z + hz, hy - 0.4
    for s in SIDES:
        y.wall(f"rail{s}", faces(s), s * 9.6, [(z0 - 1.4, foot), (z1 + 1.4, foot), (z1 + 1.4, TOP - 0.28), (z0 - 1.4, TOP - 0.28)], 0.6, iron, 0.08)
        x0, x1 = span(s, 8.7, 11.1)
        for name, h in (("top", TOP - 0.51), ("foot", foot - 0.42)):
            y.block(f"rail_{name}{s}", (x0, h, z0 - 1.5), (x1, h + 0.45, z1 + 1.5), iron, 0.1)
        for way in SIDES:
            if not guards.shut(stage):
                rail_rams(y, m, f"{s}{way}", s, way)
            if stage:
                guards.rail(y, m, f"{s}{way}", s, way, stage)
    for end, z in ((-1, z0), (1, z1)):
        for way in (1, -1):
            y.wall(f"beam{end}{way}", "+z" if way > 0 else "-z", z + way * 1.1, [(-10.7, foot + 0.05), (10.7, foot + 0.05), (10.7, TOP - 0.2), (-10.7, TOP - 0.2)], 0.5, iron, 0)
        if not guards.shut(stage):
            manifold(y, m, end, z + end * 1.6)
        if stage:
            guards.beam(y, m, end, z + end * 1.6, stage)
        y.bolts(f"beam_bolts{end}", [(s * x, h, z + end * 1.6) for s in SIDES for x in (8.5, 9.9) for h in (-12.9, -14.5)], (0, 0, end), iron, 0.4, 0.28)
        for name, h in (("top", TOP - 0.43), ("foot", foot - 0.35)):
            y.block(f"beam_{name}{end}", (-10.9, h, z - 2.0), (10.9, h + 0.45, z + 2.0), iron, 0.1)
        for s in SIDES:
            y.pipe(f"strut{end}{s}", [(s * 9.6, foot - 0.2, z - end * 2.0), (s * 6.3, -19.7, HIP_Z + end * 5.4)], 0.5, m["steel"], sides=8)
            if stage == "heavy":
                guards.gusset(y, m, end, s, z, foot)
            y.block(f"strut_foot{end}{s}", (min(s * 5.5, s * 6.7), -20.2, HIP_Z + end * 5.4 - 0.7), (max(s * 5.5, s * 6.7), -19.0, HIP_Z + end * 5.4 + 0.7), iron, 0.15)
    for end in SPIDER_ENDS:
        for s in SIDES:
            turret(y, m, f"turret{end}{s}", s * hx, hy, HIP_Z + end * hz, 90 - s * OPEN[end])


def rail_rams(y, m, name, s, way):
    """The two rams before a rail between its middle and its end (way +1 ahead, -1 behind), one over the other and the other way round: the lower one goes
    into the drum of the end's housing, the upper one past the hanger into the middle one's."""
    x, x0, x1 = s * 11.1, *span(s, 9.5, 11.9)
    for part, h, u, back, end, share in (("end", -14.62, 6.1, -0.45, 11.6, 0.56), ("mid", -12.97, 10.3, 0.45, 2.5, 0.43)):
        z, b = HIP_Z + way * u, HIP_Z + way * (u + back)
        y.block(f"rail_step_{part}{name}", (x0, h - 0.87, min(z, b)), (x1, h + 0.8, max(z, b)), m["steel"], 0.1)
        jack(y, m, f"rail_ram_{part}{name}", (x, h, z), (x, h, HIP_Z + way * end), 0.74, share, sides=10, light=(1.3, 1.45))


def manifold(y, m, end, z):
    """The valves in the middle of a beam's outer face z, and two pipes from them to either end."""
    valves(y, m, f"valves{end}", (0, -13.65, z - end * 0.05), (4.6, 2.3, 1.1), end, 4)
    c = z + end * 0.34
    for s in SIDES:
        for h in (-13.0, -14.3):
            pipe(y, m, f"beam_pipe{end}{s}{h}", [(s * 2.2, h, c), (s * 7.3, h, c), (s * 7.3, h, z - end * 0.2)], 0.27)
        x0, x1 = span(s, 4.6, 5.1)
        y.block(f"beam_clamp{end}{s}", (x0, -14.75, min(z, z + end * 0.72)), (x1, -12.55, max(z, z + end * 0.72)), m["iron"], 0.06)


def turret(y, m, name, x, h, z, way):
    """A hip's round housing over its ball: a drum's wall that leaves open the side the leg swings on, way degrees round (0 the left, 90 ahead), a band round
    its foot, and the thick crown the ball carries, cut back where the lifted leg comes up."""
    iron, steel = m["iron"], m["steel"]
    wall = lambda part, h0, h1, r, thick, mat, bevel, more: y.rub(fk.revolve(f"{name}_{part}", (x, 0, z), (0, 1, 0), [(h0, r), (h1, r)], mat, 20, thick, way + 70 - more, way + 290 + more), bevel, angle=40)
    wall("wall", h - 1.15, TOP - 0.5, 3.85, 0.8, steel, 0.1, 0)
    wall("band", h - 1.22, h - 0.45, 4.15, 0.4, iron, 0, 1)
    spot = lambda r, a: (x + r * math.cos(math.radians(way + a)), z + r * math.sin(math.radians(way + a)))
    chord = math.degrees(math.acos(1.3 / 4.1))
    rim = [spot(4.1, chord + (360 - 2 * chord) * i / 10) for i in range(11)]
    y.plate(f"{name}_crown", [(a, TOP + 0.1, b) for a, b in rim], (0, 1, 0), 0.75, m["skin"], 0.18)
    y.bolts(f"{name}_bolts", [(a, TOP + 0.1, b) for a, b in (spot(3.35, 102 + 52 * i) for i in range(4))], (0, 1, 0), iron, 0.4, 0.26)


# --- four legs ---------------------------------------------------------------------------------------------------------------------------------

def frame_quad(y, m, stage=None):
    """The quadruped legs' frame: a spine in two halves, each bolted to the pelvis by a thick foot: an I-beam up to the box round the axle with the hips'
    housings at its end. In its channels lie the rams that swing the legs, two for each hip, over and under the axle; over them the armour's stage
    (guards.py). A bumper closes it ahead, a plate behind; two stays hold the torso's front, two stops its back."""
    iron, steel = m["iron"], m["steel"]
    fz, hz, h0 = HIP_Z + QUAD_FORE[2], HIP_Z + QUAD_HIND[2], QUAD_FORE[1]
    hangers(y, m, m["skin"])
    for name, way, z0, z1, box in (("fore", 1, 7.7, fz + 3.1, fz - 4.0), ("hind", -1, -8.0, hz - 3.1, hz + 4.0)):
        lo, hi = min(z0, z1), max(z0, z1)
        level = lambda a, b, c=0.0: [(min(a, b), c - 19.35), (max(a, b), c - 19.35), (max(a, b), TOP - 0.28 - c), (min(a, b), TOP - 0.28 - c)]
        y.wall(f"{name}_web", "+x", -0.35, level(z0 - way * 0.1, z1 + way * 0.1), 0.7, iron, 0)
        y.block(f"{name}_top", (-5.2, TOP - 0.45, lo), (5.2, TOP, hi), iron, 0.1)
        y.block(f"{name}_under", (-5.2, -19.75, lo), (5.2, -19.3, hi), iron, 0.1)
        back = (6.25 if way > 0 else -6.9)
        y.block(f"{name}_foot", (-6.7, -19.9, min(back, z0)), (6.7, -12.9, max(back, z0)), steel, 0.25)
        for s in SIDES:
            y.wall(f"{name}_side{s}", faces(s), s * 4.0, level(box, z1 + way * 0.1), 0.6, iron, 0)
            y.wall(f"{name}_head{s}", "-z" if way > 0 else "+z", box, level(s * 0.3, s * 4.55, 0.07), 0.6, iron, 0)
            y.bolts(f"{name}_foot_bolts{s}", [(s * 6.12, h, z0) for h in (-13.9, -16.1, -18.3)], (0, 0, way), iron, 0.4, 0.3)
            if stage:
                guards.spine(y, m, name, s, z0, box - way * 0.6, stage)
            if guards.shut(stage):
                continue
            for k in SIDES:
                h, end = h0 + k * 1.65, box - way * 0.6
                jack(y, m, f"{name}_ram{s}{k}", (s * 2.65, h, z0), (s * 2.65, h, end), 1.16, 0.62, light=(1.5, 1.65))
                y.turned(f"{name}_gland{s}{k}", (s * 2.65, h, end), (0, 0, -way), [(0, 1.0), (0.3, 0.95), (0.34, 0.6)], iron, 10)
                at = z0 + (end - z0) * 0.62 - way * 0.4
                hose(y, m, f"{name}_hose{s}{k}", [(s * 4.35, h0 + k * 0.35, z0 - way * 0.1), (s * 4.35, h0 + k * 0.35, at), (s * 3.55, h0 + k * 1.0, at)], 0.27, 0.9)
            pipe(y, m, f"{name}_pipe{s}", [(s * 3.9, -18.65, z0 - way * 0.1), (s * 3.9, -18.65, end)], 0.27)
        if stage == "heavy":
            for s in SIDES:
                guards.corner(y, m, f"{name}_corner{s}", s, 4.75 if way > 0 else -6.75, 7.8 if way > 0 else -7.95)
    for s in SIDES if stage != "heavy" else ():     # the oil comes out of the hanger and into the fore half's foot
        flange(y, m, f"flange{s}", (s * 7.75, -14.7, 4.4), 1)
        for k in SIDES:
            hose(y, m, f"foot_hose{s}{k}", [(s * 7.75, -14.7 + k * 0.5, 4.5), (s * 7.75, -14.7 + k * 0.8, 5.35), (s * 6.1, -14.7 + k * 0.8, 5.5), (s * 6.1, -14.7 + k * 0.8, 6.4)], 0.29, 0.7)
    for name, (x, h, _), z in (("fore", QUAD_FORE, fz), ("hind", QUAD_HIND, hz)):
        y.turned(f"{name}_axle", (1 - x, h, z), (1, 0, 0), [(0, 2.2), (2 * x - 2, 2.2)], m["bare"], 18)
        for s in SIDES:
            housing(y, m, f"{name}{s}", s, x - 5.25, h, z, 3.6 if name == "fore" else 4.2)
    for s in SIDES:
        # The hind hips stand further out: a sleeve from the spine to each housing, four ribs along it.
        y.turned(f"sleeve{s}", (s * 4.5, QUAD_HIND[1], hz), (s, 0, 0), [(0, 3.3), (2.4, 3.3)], iron, 20)
        for a in range(45, 360, 90):
            q, r = V((0, math.sin(math.radians(a)), math.cos(math.radians(a)))), V((0, math.cos(math.radians(a)), -math.sin(math.radians(a)))) * 0.25
            y.wedge(f"sleeve_rib{s}{a}", [tuple(V((s * x, QUAD_HIND[1], hz)) + q * k + r * e) for x, k in ((4.45, 3.2), (6.9, 3.2), (6.9, 3.9), (4.45, 4.6)) for e in (-1, 1)], iron, 0)
        y.pipe(f"stay{s}", [(s * 4.8, -10.8, fz - 2.1), (s * 8.9, -6.5, 14.25)], 0.45, steel, sides=8)
        y.wall(f"stay_lug{s}", "+x", s * 4.8 - 0.3, [(fz - 3.0, TOP - 0.1), (fz - 1.2, TOP - 0.1), (fz - 1.5, -10.4), (fz - 2.1, -10.1), (fz - 2.7, -10.4)], 0.6, iron, 0.08)
        y.block(f"stay_foot{s}", (s * 8.9 - 0.9, -7.4, 13.4), (s * 8.9 + 0.9, -5.6, 13.8), iron, 0.08)
        y.turned(f"stay_eye{s}", (s * 8.9 - 0.5, -6.5, 14.25), (1, 0, 0), [(0, 0.65), (1.0, 0.65)], iron, 10)
        y.bolts(f"stay_bolts{s}", [(s * 8.9 + a, -6.5 + b, 13.8) for a in (-0.6, 0.6) for b in (-0.6, 0.6)], (0, 0, 1), iron, 0.24, 0.16)
        y.wall(f"stop{s}", "+x", s * 3.6 - 0.35, [(-15.05, TOP - 0.1), (-18.2, TOP - 0.1), (-17.9, -11.1), (-15.9, -9.5), (-15.05, -9.5)], 0.7, iron, 0.1)
    if stage == "heavy":
        guards.under_sill(y, m, TOP)
    end = cham(-5.6, -19.5, 5.6, TOP + 0.1, (1.3, 1.3, 0.6, 0.6))
    y.wall("bumper", "+z", fz + 3.0, end, 1.1, m["skin"], 0.22, warp=0.05, cuts=3.3)
    y.wall("tail", "-z", hz - 3.0, end, 1.0, steel, 0.22, warp=0.05, cuts=3.3)
    for way, z in ((1, fz + 4.1), (-1, hz - 4.0)):
        y.bolts(f"end_bolts{way}", [(s * x, h, z) for s in SIDES for x, h in ((4.7, -12.5), (4.7, -15.5), (3.9, -18.4))], (0, 0, way), iron, 0.44, 0.3)
    y.block("ring_staple", (-0.6, -14.2, fz + 4.0), (0.6, -13.6, fz + 4.52), iron, 0.08)
    y.ring("ring", (0, -14.95, fz + 4.26), (0, 0, 1), 0.95, 0.17, m["bare"], 12)
