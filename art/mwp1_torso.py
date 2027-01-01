"""The MWP1's torso (build_mwp1.py), as a yard with a crane puts one together: a girder round its foot, an upright at every corner and a deep one
behind each shoulder's joint, an angle iron round the roof; plates as thick as a hand is wide lie on that, the upper ones lapped over the lower, riveted
along their seams and bolted where they come off. On it the joints for the pods. What opens, is climbed or is hot is mwp1_fittings', the nose, the
engine's door and the pelvis are mwp1_ends'.
"""
import math

from mathutils import Vector

import formkit as fk
import mwp1_ends as ends
import mwp1_fittings as fittings
from hog_plates import cham
from mwp1_form import (CHEEK, FRAME_BACK, FRAME_X, POD_MOUNTS, SIDES, SILL, STACK_TIP, STACK_X, Yard, at, circle, corner, facing, rim, roof, span, weather)

V = Vector
# The bays of the side: behind the shoulder's upright and ahead of it, along z; the height where the upper plates lap over the lower ones.
BEHIND, AHEAD, LAP = (-12.85, -3.15), (1.15, 7.3), -0.9


def build_body(m):
    """The body's parts. Each group has a random stream of its own, so that a change in one leaves the others' stains where they are."""
    parts = []
    for i, build in enumerate((frame, sides, front, back, top, joints, fittings.hatch, fittings.climb, fittings.stacks, fittings.deck, ends.nose, ends.lamps, ends.engine_door,
                               ends.pelvis)):
        build(Yard(parts.append, 11 + i), m)
    return parts


def body_dirt():
    """Dust up to the sill, soot round the stacks' tips and on the roof behind them, rust running down from the seams and the joints, and what the feet
    throw up over the nose's lower plate."""
    tip, z = STACK_TIP
    soot = [((s * STACK_X, tip + 0.5, z), 4.6, 1.0) for s in SIDES] + [((s * STACK_X, 10.4, -12.2), 3.6, 0.6) for s in SIDES]
    rust = [((s * 16.2, LAP, z), 1.5, 7.0) for s in SIDES for z in (-10.5, -5.2)] + [((s * 16.5, 0.2, -1.0), 2.6, 9.0) for s in SIDES]
    return weather(-26.0, 4.0, 0.72, rust, soot, mud=(0.0, 3.0, 0.44), splashed=lambda p: p[2] > 15.5)


def frame(y, m):
    """What carries: a dark inside, the girder round the foot with its stiffeners, the floor's beams, the corners' uprights, the deep ones behind the
    shoulders, the angle iron round the roof's edge."""
    iron = m["iron"]
    y.wedge("core", [(s * x, h, z) for s in SIDES for x, z, up in ((15.0, -13.6, -0.3), (14.9, 7.9, -0.05), (10.2, 12.6, -0.05)) for h in (-10.7, roof(z, up))], m["black"], 0)
    ring = [(x, SILL - 1.1, z) for x, z in (corner("back", 0.15), corner("side", 0.15), corner("front", 0.15))]
    foot = [(-x, h, z) for x, h, z in ring] + ring[::-1]
    channel = [(-0.5, -1.1), (0.95, -1.1), (0.95, -0.7), (-0.05, -0.7), (-0.05, 0.7), (0.95, 0.7), (0.95, 1.1), (-0.5, 1.1)]
    y.rub(fk.sweep("sill", foot, channel, iron, closed=True), 0.1, 0.5, angle=45)
    # The floor's beams, round the bearing.
    for z, x in ((-11.9, 14.9), (10.3, 11.6)):
        y.block(f"floor_beam{z}", (-x, -11.5, z - 0.6), (x, -10.5, z + 0.6), iron, 0.12)
    for s in SIDES:
        x0, x1 = span(s, 11.0, 12.2)
        y.block(f"floor_joist{s}", (x0, -11.35, -11.5), (x1, -10.5, 8.6), iron, 0.12)
        x0, x1 = span(s, FRAME_X + 0.1, FRAME_X + 1.0)
        for z in (-12.9, -8.1, -3.0, 1.0, 5.2):
            y.block(f"sill_web{s}{z}", (x0, SILL - 1.85, z - 0.18), (x1, SILL - 0.35, z + 0.18), iron, 0)
        (x, z), legs = corner("back", 0.85), (1.8, 0.5)
        y.iron(f"post_back{s}", [(s * x, SILL, z), (s * x, roof(z, 0.5), z)], (-s, 0, 0), (0, 0, 1), iron, *legs, bevel=0.14)
        x, z = corner("side", 0.85)
        cheek = lambda d, q: (lambda p: (p[0], p[2]))(at("cheek", s, d / CHEEK, 0, q))
        y.post(f"post_side{s}", [(s * x, z - 1.3), (s * x, z), cheek(1.1, 0.85), cheek(1.1, 0), (s * (x - 0.9), z - 1.3)], SILL, lambda z: roof(z, 0.3), iron)
        x, z = corner("front", 0.85)
        y.post(f"post_front{s}", [cheek(CHEEK - 1.1, 0.85), (s * x, z), (s * (x - 1.1), z), (s * (x - 1.1), z - 0.9), cheek(CHEEK - 1.1, 0)], SILL, lambda z: roof(z, -0.05), iron)
        deep = [(-2.0, 0), (2.0, 0), (2.0, 1.6), (1.55, 1.6), (1.55, 0.5), (-1.55, 0.5), (-1.55, 1.6), (-2.0, 1.6)]
        y.rub(fk.sweep(f"post_joint{s}", [(s * FRAME_X, SILL, -1.0), (s * FRAME_X, roof(-1.0, 0.5), -1.0)], deep, iron, up=(s, 0, 0)), 0.12, 0.5, angle=45)
        y.bolts(f"post_bolts{s}", [(s * (FRAME_X + 0.5), h, -1.0 + d) for h in (-8.3, -5.9, -3.5) for d in (-0.85, 0.85)], (s, 0, 0), iron, 0.36, 0.26)
    edge = [(x, roof(z, up), z) for (x, z), up in ((corner("back", 1.0), 0.95), ((FRAME_X + 1.0, 7.0), 0.95), (corner("side", 0.88), 0.5), (corner("front", 0.88), 0.13))]
    path = [(-x, h, z) for x, h, z in edge] + edge[::-1]
    y.rub(fk.sweep("rail", path, [(0, 0), (-1.35, 0), (-1.35, -0.3), (-0.3, -0.3), (-0.3, -1.4), (0, -1.4)], iron, closed=True), 0.1, 0.6, angle=45)
    for s in SIDES:
        y.rivets(f"rail_rivets{s}", [((s * (FRAME_X + 1.0), roof(z, 0.2), z), (s, 0, 0)) for z in (-13.6, -11.2, -8.8, -6.4, -4.0, -1.0, 2.0, 4.4, 6.8)]
                 + [((s * (FRAME_X + 0.35), roof(z, 0.95), z), (0, 1, 0)) for z in (-12.4, -9.6, -6.8, -4.0, -1.2, 1.6, 4.3, 6.6)], iron, 0.28, 0.17)


def sides(y, m):
    """The sides: behind the shoulder two plates riveted, the upper lapped over the lower; ahead of it one high plate bolted on, for it comes off; the cut
    corner two lapped plates again."""
    line = lambda z: roof(z, 0.1)
    for s in SIDES:
        n = facing("side", s)
        low = y.sheet(f"side_low{s}", "side", s, BEHIND, (SILL, LAP + 0.9), (0.7, 0.7), 0.7, m["steel"], dents=[(at("side", s, -6.4, -6.2, 0.7), 3.4, -0.35)])
        high = y.sheet(f"side_high{s}", "side", s, BEHIND, (LAP - 0.4, line), (1.3, 0.75), 0.6, m["skin"], cut=(0.5, 0.5, 0, 0), dents=[(at("side", s, -5.0, 1.4, 1.0), 2.8, -0.22)])
        y.rivets(f"side_rivets{s}", [(p, n) for p in rim(high, 0, 7) + rim(high, 1, 6, ends=1.9)[1:] + rim(high, 3, 6, ends=1.9)[:-1] + rim(low, 1, 5, ends=1.1)[:-1]
                                     + rim(low, 3, 5, ends=1.1)[1:] + rim(low, 0, 6)], m["iron"], 0.27, 0.17)
        big = y.sheet(f"side_front{s}", "side", s, AHEAD, (SILL, line), (0.95, 0.85), 0.9, m["skin"], cut=(0.9, 0.9, 0, 0), bevel=0.2, dents=[(at("side", s, 6.0, -5.4, 0.9), 3.6, -0.4)])
        y.bolts(f"side_bolts{s}", rim(big, 1, 5, 0.75, 1.6) + rim(big, 3, 5, 0.75, 1.6), n, m["iron"], 0.42, 0.3)
        n = facing("cheek", s)
        part = (1.25 / CHEEK, 1 - 1.25 / CHEEK)
        slope = lambda t: roof(at("cheek", 1, t, 0, 0.7)[2], 0.1)
        low = y.sheet(f"cheek_low{s}", "cheek", s, part, (SILL, LAP - 2.1), (0.7, 0.7), 0.7, m["steel"])
        high = y.sheet(f"cheek_high{s}", "cheek", s, part, (LAP - 3.4, slope), (1.3, 0.75), 0.6, m["skin"], cut=(0.5, 0.5, 0, 0))
        y.rivets(f"cheek_rivets{s}", [(p, n) for p in rim(high, 0, 4) + rim(high, 1, 7, ends=1.9)[1:] + rim(high, 3, 7, ends=1.9)[:-1] + rim(low, 0, 4)], m["iron"], 0.27, 0.17)


def front(y, m):
    """The front beside the nose: a plate each, which the lamp is bolted to."""
    for s in SIDES:
        x = corner("front", 1.0)[0] - 1.25
        plate = y.sheet(f"front{s}", "front", s, (6.4, x), (SILL, roof(13.6, 0.0)), (0.75, 0.75), 0.75, m["steel"], cut=0.4)
        y.rivets(f"front_rivets{s}", [(p, (0, 0, 1)) for p in rim(plate, 1, 9)], m["iron"], 0.27, 0.17)


def back(y, m):
    """The back over the engine's door: the heavy beam from upright to upright that the joint hangs on, and a plate above it."""
    beam = [(-0.3, -2.4), (0.8, -2.4), (0.8, -1.9), (0.3, -1.9), (0.3, 1.9), (0.8, 1.9), (0.8, 2.4), (-0.3, 2.4)]
    y.rub(fk.sweep("back_beam", [(14.4, 4.0, FRAME_BACK), (-14.4, 4.0, FRAME_BACK)], beam, m["iron"]), 0.12, 0.5, angle=45)
    for s in SIDES:
        y.bolts(f"beam_bolts{s}", [(s * x, 4.0 + h, FRAME_BACK - 0.3) for x in (13.4, 11.7) for h in (-1.1, 1.1)], (0, 0, -1), m["iron"], 0.42, 0.3)
        x0, x1 = span(s, 7.9, 8.3)
        y.block(f"beam_web{s}", (x0, 2.2, FRAME_BACK - 0.75), (x1, 5.8, FRAME_BACK - 0.2), m["iron"], 0)
        plate = y.sheet(f"back_high{s}", "back", s, (0.15, 14.4), (6.55, 9.75), (0.7, 0.7), 0.7, m["skin"], cut=0.4)
        y.rivets(f"back_rivets{s}", [(p, (0, 0, -1)) for p in rim(plate, 0, 7) + rim(plate, 2, 7)], m["iron"], 0.27, 0.17)


def top(y, m):
    """The roof: a strip along its middle, sunk, with the hatch; a big plate either side of it lapped over that, over the engine's deck behind and over
    the slope before."""
    line = lambda z: 10.0 + (z + 14.0) / 22.0
    flat = lambda name, x, z, up, thick, mat, **k: y.plate(name, [(a, line(c) + up, c) for a, c in ((x[0], z[0]), (x[1], z[0]), (x[1], z[1]), (x[0], z[1]))], (0, 1, 0), thick, mat,
                                                           **{"bevel": 0.17, "lying": True, "cuts": 3.3, "warp": 0.04, **k})
    flat("deck", (-15.4, 15.4), (-14.2, -7.9), 0.0, 0.6, m["iron"])
    flat("deck_back", (-14.0, 14.0), (-14.1, -13.2), 0.6, 0.6, m["iron"], bevel=0, warp=0)
    flat("lane", (-5.1, 5.1), (-8.0, 8.4), 0.1, 0.6, m["steel"])
    for s in SIDES:
        x = span(s, 4.4, 15.0)
        flat(f"panel{s}", x, (-8.9, 8.5), 0.62, 0.6, m["skin"], dents=[((s * 11.5, line(3.4) + 0.62, 3.4), 3.2, -0.3)])
        y.block(f"panel_foot{s}", (x[0], 10.6, 8.05), (x[1], 11.07, 8.35), m["iron"], 0)
        flat(f"deck_edge{s}", span(s, 14.1, 15.2), (-14.0, -9.0), 0.6, 0.6, m["iron"], bevel=0, warp=0)
        up = lambda z: line(z) + 0.62
        y.rivets(f"panel_rivets{s}", [((s * 5.0, up(z), z), (0, 1, 0)) for z in (-7.9, -6.1, -4.3, -2.5, -0.7, 1.1, 2.9, 4.7, 6.5)]
                 + [((s * x, up(z), z), (0, 1, 0)) for z in (-8.3, 7.9) for x in (6.9, 8.8, 10.7, 12.6, 14.3)], m["iron"], 0.27, 0.17)
    y.bolts("lane_bolts", [(s * x, line(z) + 0.1, z) for s in SIDES for x in (1.3, 3.6) for z in (-7.1, 7.5)], (0, 1, 0), m["iron"], 0.4, 0.28)
    (bx, bz), (cx, cz) = corner("side", 0.3), corner("front", 0.3)
    y.plate("slope", [(x, roof(z, 0.05), z) for x, z in ((-15.5, 8.01), (-bx, bz), (-cx, cz), (cx, cz), (bx, bz), (15.5, 8.01))], (0, 1, 0), 0.6, m["steel"], 0.17, lying=True, cuts=3.3, warp=0.04)


def joint(y, m, name, centre, out, back, thick, rib):
    """A joint a pod hangs on, its outer face round centre, looking out: a doubled plate (back: how far its back lies behind that face) with eight thick
    bolts, ribs on it (from r, to r, how far behind the face their tops lie), and the flange with its bolts round a blind cap."""
    iron, c, w = m["iron"], V(centre), V(out)
    u, v, _ = fk._frame(out)
    face = thick - back
    y.slab(f"{name}_plate", tuple(c - w * back), v, u, circle(5.3, 8, 0.5), thick, iron, 0.2, worn=0.9, lying=True)
    y.heads(f"{name}_plate_bolts", tuple(c + w * face), out, 4.55, 8, iron, 0.46, 0.3)
    r0, r1, high = rib
    for i in range(8):
        a = math.tau * i / 8
        d, e = u * math.cos(a) + v * math.sin(a), u * -math.sin(a) + v * math.cos(a)
        y.wedge(f"{name}_rib{i}", [tuple(c + d * r + e * (k * 0.22) + w * h) for r, h in ((r0, face - 0.1), (r0, high), (r1, high), (4.8, face + 0.12), (4.8, face - 0.1)) for k in (-1, 1)],
                iron, 0)
    y.turned(f"{name}_barrel", tuple(c + w * (face - 0.1)), out, [(0, 3.15), (-face, 3.15)], iron, 20, caps=False)
    y.turned(f"{name}_flange", tuple(c - w * 0.8), out, [(0, 3.1), (0, 3.62), (0.62, 3.62), (0.8, 3.46), (0.8, 2.72), (0.3, 2.66)], m["steel"], 24, caps=False)
    y.heads(f"{name}_bolts", centre, out, 3.12, 10, iron, 0.33, 0.16)
    y.turned(f"{name}_cap", tuple(c - w * 0.55), out, [(0, 2.68), (0.35, 2.68), (0.55, 2.4), (0.68, 1.25), (0.9, 1.15), (0.98, 0.85)], m["steel"], 20)


def joints(y, m):
    """The three joints: on the uprights of the shoulders and on the back's beam."""
    for place, out, how in (("left", (1, 0, 0), (2.75, 1.0, (2.6, 3.5, -0.75))), ("right", (-1, 0, 0), (2.75, 1.0, (2.6, 3.5, -0.75))), ("back", (0, 0, -1), (1.0, 0.4, (3.5, 4.1, -0.3)))):
        joint(y, m, f"joint_{place}", POD_MOUNTS[place], out, *how)
