"""The MWP1's armour in its three stages (build_mwp1.py), from the yard that made its torso (mwp1_torso.py) and worn over it with every set of legs, so
nothing of it hangs under the sill; what goes over the legs is mwp1_guards.py's:

scrap     what lay about, bolted crooked on flat irons over what is hit first: the nose's low plate, the cut corners (one of them behind a length of a
          tracked wagon's track), the sides over the hips.
plates    a second skin a hand's width off the first, its seams where that one's are, cut out round the shoulders' joints: hooked over the roof's rail,
          bolted through spacers; the nose's low plate once more.
heavy     that skin up to the rail's top with an iron along the gap, a second plate on each plate, collars round the joints, plates on the roof and over
          its front edge, under the lamps, and a second shutter up over half the slit.

The hatch, the rungs, the lamps, the joints, the stacks, the filler and the engine's door stay free in all of them.
"""
import math

from mathutils import Vector

import mwp1_ends as ends
from hog_plates import cham
from mwp1_form import FRAME_FRONT, SIDES, Yard, at, circle, facing, roof, span, weather

V = Vector
TIERS = ("scrap", "plates", "heavy")
LOW = -8.7                          # the lowest edge, over the sill's girder
SKIN, THICK = 2.7, 0.6              # the second skin's outer face from the torso's frame, its plates' thickness
SECOND = 0.5                        # and how far the plates on it stand out from it (they reach a little into it: it is not quite flat)
JOINT, FLAT = (-1.0, 4.0), 5.35     # a shoulder's joint (z, y), and how far from it the eight sides of the hole for it are
REAR, AHEAD = {1: -8.45, -1: -13.3}, 8.55       # where the skin of the side ends: behind (on the left before the rungs), ahead


# --- the yard's ways with it --------------------------------------------------------------------------------------------------------------------

def spot(wall, s, a, h, out):
    """A point over the torso's wall (mwp1_form's at), so far out from its frame: on the cut corner ("cheek") a is measured from its middle toward the
    front; on the nose's front ("nose") a is across and h up from the middle of its slope."""
    if wall == "nose":
        return ends.face(a, ends.LONG / 2 - h, out)
    if wall == "cheek":
        p, q = (V(at(wall, s, k, h, out)) for k in (0, 1))
        return tuple((p + q) / 2 + (q - p).normalized() * a)
    return at(wall, s, a, h, out)


def away(wall, s):
    return tuple(ends.OUT) if wall == "nose" else facing(wall, s)


def hang(y, m, name, wall, s, outline, out, thick, mat, bolts=(), foot=None, dents=(), head=(0.42, 0.26), **k):
    """An armour plate with the outline [(a, h)], its outer face so far out, and its bolts; foot: how far out the wall is that the spacers under them
    stand on. dents: [(a, h, radius, depth)]."""
    n = away(wall, s)
    y.plate(name, [spot(wall, s, a, h, out) for a, h in outline], n, thick, mat, **{"bevel": 0.17, "cuts": 3.3, "warp": 0.05, **k},
            dents=[(spot(wall, s, a, h, out), r, deep) for a, h, r, deep in dents])
    y.bolts(f"{name}_bolts", [spot(wall, s, a, h, out) for a, h in bolts], n, m["iron"], *head)
    for i, (a, h) in enumerate(bolts if foot is not None else ()):
        y.turned(f"{name}_spacer{i}", spot(wall, s, a, h, foot), n, [(0, 0.42), (out - thick - foot + 0.05, 0.42)], m["iron"], 7)


def tilted(a, h, wide, tall, degrees, cut=0.0):
    """The outline of a plate that somebody put on by eye, its middle at (a, h); and where its corners' bolts are."""
    c, d = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    turn = lambda p: (a + p[0] * c - p[1] * d, h + p[0] * d + p[1] * c)
    w, t = wide / 2, tall / 2
    return [turn(p) for p in cham(-w, -t, w, t, cut)], [turn((i * (w - 0.75), j * (t - 0.75))) for i in (-1, 1) for j in (-1, 1)]


def strap(y, m, name, wall, s, a, b, out, wide=1.1):
    """A flat iron on the wall from a to b (along, height), its outer face so far out, with a bolt at each end."""
    d = (V(b) - V(a)).normalized()
    e = V((-d.y, d.x)) * wide / 2
    hang(y, m, name, wall, s, [tuple(V(p) + q) for p, q in ((a, -e), (b, -e), (b, e), (a, e))], out, 0.24, m["iron"],
         [tuple(V(a) + d * 0.55), tuple(V(b) - d * 0.55)], bevel=0.06, warp=0, head=(0.34, 0.24))


# --- scrap ------------------------------------------------------------------------------------------------------------------------------------

def scrap(y, m):
    steel, skin = m["steel"], m["skin"]
    for x in (-4.3, 4.3):
        strap(y, m, f"nose_strap{x}", "nose", 1, (x, -6.0), (x, 0.3), 1.3)
    outline, corners = tilted(0.7, -2.1, 9.8, 5.0, 4, (0, 1.3, 0.3, 0.3))
    hang(y, m, "nose_plate", "nose", 1, outline, 1.75, 0.45, steel, corners, dents=[(2.0, -2.6, 2.6, -0.3)])
    outline, corners = tilted(-3.3, -4.3, 5.6, 3.2, -6, 0.3)
    hang(y, m, "nose_patch", "nose", 1, outline, 2.1, 0.35, skin, corners[:2] + corners[2:3], warp=0.08)
    # The left corner: a long plate, off a hull with its old rivet holes along one edge; the right one: a length of track, hung from a flat iron.
    for s in SIDES:
        for h in (-6.6, 6.3) if s > 0 else (-6.9, 6.9):
            strap(y, m, f"corner_strap{s}{h}", "cheek", s, (-4.0, h), (4.0, h), 1.6)
    outline, corners = tilted(0.1, -0.2, 5.4, 14.6, 2.5, (0.3, 1.6, 0.3, 0.3))
    holes = [[spot("cheek", 1, a, h, 2.1) for a, h in circle(0.3, 6, 0.5, (2.15 - 0.1 * i, -4.6 + 2.3 * i))] for i in range(5)]
    hang(y, m, "corner_plate", "cheek", 1, outline, 2.1, 0.45, steel, corners, holes=holes, dents=[(-0.6, 2.2, 3.0, -0.35)])
    track(y, m, -1)
    # The sides over the hips: an old door on the left, its grip still on it; two pieces on the right; behind the right joint the biggest.
    for s, h in ((1, -7.9), (1, -2.9), (-1, -7.6), (-1, -3.2)):
        strap(y, m, f"hip_strap{s}{h}", "side", s, (-1.6, h), (8.2, h), 1.7 if s > 0 else 1.5)
    outline, corners = tilted(3.9, -5.3, 7.6, 6.2, -3, 0.5)
    hang(y, m, "door", "side", 1, outline, 2.2, 0.45, m["ochre"], corners, dents=[(5.0, -6.0, 2.4, -0.25)])
    p, q = (V(spot("side", 1, a, h, 2.2)) for a, h in ((1.6, -5.6), (4.0, -5.7)))
    y.grip("door_grip", p, q, (0.55, 0, 0), m["edge"], 0.17)
    outline, corners = tilted(1.3, -5.2, 5.2, 6.4, 4, (0.3, 0.3, 1.2, 0.3))
    hang(y, m, "hip_plate", "side", -1, outline, 2.0, 0.45, skin, corners, dents=[(1.0, -4.0, 2.2, -0.25)])
    outline, corners = tilted(5.6, -5.8, 5.0, 5.0, -5, 0.3)
    hang(y, m, "hip_patch", "side", -1, outline, 2.45, 0.4, m["burnt"], corners, shade=(1.5, 1.65))
    for z in (-12.2, -7.6):
        strap(y, m, f"flank_strap{z}", "side", -1, (z, -8.4), (z, 0.4), 1.75)
    outline, corners = tilted(-9.9, -4.1, 6.8, 6.6, 3, (1.4, 0.3, 0.3, 0.3))
    hang(y, m, "flank_plate", "side", -1, outline, 2.2, 0.45, steel, corners, dents=[(-9.0, -3.4, 2.8, -0.35)])


def track(y, m, s):
    """Six links of a track down the cut corner, pinned to each other, by two hooks on the flat iron over them."""
    steel, worn, out = m["steel"], m["edge"], 2.15
    for i in range(6):
        h = 5.0 - 2.15 * i
        hang(y, m, f"link{i}", "cheek", s, cham(-2.75, h - 0.92, 2.75, h + 0.92, 0.2), out, 0.5, steel, warp=0, cuts=9, bevel=0.1)
        for a in (-1.55, 1.55):
            hang(y, m, f"cleat{i}{a}", "cheek", s, cham(a - 0.95, h - 0.3, a + 0.95, h + 0.3), out + 0.35, 0.4, worn, warp=0, cuts=9, bevel=0.1, lying=True)
        hang(y, m, f"horn{i}", "cheek", s, cham(-0.28, h - 0.5, 0.28, h + 0.5), out + 0.6, 0.65, steel, warp=0, cuts=9, bevel=0.12, lying=True)
        y.turned(f"link_pin{i}", spot("cheek", s, -2.95, h + 1.07, out - 0.25), tuple(V(spot("cheek", s, 1, 0, 0)) - V(spot("cheek", s, 0, 0, 0))), [(0, 0.27), (5.9, 0.27)], worn, 6)
    for a in (-1.9, 1.9):
        y.flat(f"track_hook{a}", [spot("cheek", s, a, h, o) for h, o in ((7.6, 1.72), (6.3, 1.72), (5.75, 2.1), (5.8, 2.45), (6.3, 2.5))], tuple(V(spot("cheek", s, 1, 0, 0)) - V(spot("cheek", s, 0, 0, 0))),
               m["iron"], w=0.8, t=0.2, bevel=0.05)


# --- the second skin --------------------------------------------------------------------------------------------------------------------------

def skin_side(s, top, inset=0.0):
    """The three plates of a side as outlines, cut out round the joint: ahead of it, behind and under it, behind it above; inset: so much smaller all
    round, for what lies on them."""
    (z, h), i = JOINT, inset
    f = FLAT + i
    k = f * math.tan(math.pi / 8)
    a0, a1, b0, seam = 1.25 + i, AHEAD - i, REAR[s] + i, h - FLAT
    lean = lambda a: h - f - k + (a - z) if a > z else h - f - k - (a - z)          # the height on the hole's slanting edge below, at a
    ahead = [(a0, LOW + i), (a1 - 0.5, LOW + i), (a1, LOW + i + 0.5), (a1, top(a1) - i), (z + f, top(z + f) - i), (z + f, h - k), (a0, lean(a0))]
    low = [(b0, LOW + i), (0.85 - i, LOW + i), (0.85 - i, seam - i), (b0, seam - i)]
    foot = seam + 0.4 + i
    a = z - f + (h - k - foot) - 0.55        # the tail under the joint ends blunt
    high = [(b0, foot), (a, foot), (a, lean(a)), (z - f, h - k), (z - f, top(z - f) - i), (b0, top(b0) - i)]
    return ahead, low, high


def skin_corner(top, inset=0.0):
    """The two plates of a cut corner, the lower up to where the torso's upper one starts."""
    a0, a1, i = -4.4 + inset, 4.1 - inset, inset
    return cham(a0, LOW + i, a1, -4.5 - i, 0.4), [(a0, -4.1 + i), (a1, -4.1 + i), (a1, top(a1) - i), (a0, top(a0) - i)]


def crest(up):
    """The height of the roof's edge and so far over it, along a side and along a cut corner."""
    return lambda z: roof(min(z, 8.0), up), lambda a: roof(spot("cheek", 1, a, 0, 0.9)[2], up)


def plates(y, m, up=-0.2):
    """The second skin: up is how high over the roof's edge it reaches."""
    skin, steel = m["skin"], m["steel"]
    side, corner = crest(up)
    for s in SIDES:
        ahead, low, high = skin_side(s, side)
        b = REAR[s]
        hang(y, m, f"ahead{s}", "side", s, ahead, SKIN, THICK, skin, [(2.1, LOW + 0.9), (7.6, LOW + 1.1), (7.7, -1.0), (5.3, 3.0), (5.3, side(5.3) - 0.9), (7.7, side(7.7) - 0.9)], 0.8,
             [(6.0, -4.4, 3.4, -0.35)])
        hang(y, m, f"low{s}", "side", s, low, SKIN, THICK, steel, [(b + 0.9, LOW + 0.9), (0.0, LOW + 0.9), (b + 0.9, -2.2), (0.0, -2.2)] + ([(-6.4, LOW + 0.9), (-6.4, -2.2)] if s < 0 else []), 0.8,
             [(-4.6, -5.4, 2.8, -0.3)], shade=(1.0, 1.15))
        hang(y, m, f"high{s}", "side", s, high, SKIN, THICK, skin, [(b + 0.9, 0.0), (b + 0.9, side(b) - 0.9)] + ([(-7.3, 2.6), (-7.3, side(-7.3) - 0.9)] if s < 0 else []), 1.0)
        foot, head = skin_corner(corner)
        hang(y, m, f"corner_low{s}", "cheek", s, foot, SKIN, THICK, steel, [(a, h) for a in (-3.5, 3.2) for h in (LOW + 0.85, -5.35)], 0.7, shade=(1.0, 1.15))
        hang(y, m, f"corner_high{s}", "cheek", s, head, SKIN, THICK, skin, [(-3.5, -3.2), (3.2, -3.2), (-3.5, 2.8), (3.2, 2.8), (-3.5, corner(-3.5) - 1.0), (3.2, corner(3.2) - 1.0)], 0.9,
             [(0.5, 0.5, 2.8, -0.3)])
    hang(y, m, "nose", "nose", 1, cham(-6.7, -6.35, 6.7, 0.75, (1.0, 1.0, 0.5, 0.5)), 2.1, 0.5, m["ochre"], [(a, h) for a in (-6.05, 6.05) for h in (-4.5, -0.9)] + [(-2.4, -5.6), (2.4, -5.6)], 1.0,
         [(-2.2, -3.0, 2.8, -0.3)], shade=(1.05, 1.12))


def hooks(y, m, up=-0.2):
    """What the second skin hangs on: flat irons from its upper plates over the roof's rail, a bolt through each end."""
    side, corner = crest(up)
    for s in SIDES:
        for wall, a, top in [("side", a, side) for a in ((5.5, 7.5, -7.4) + ((-12.2,) if s < 0 else ()))] + [("cheek", a, corner) for a in (-2.4, 2.2)]:
            over = top(a) - up + (1.07 if wall == "side" else 0.72)
            along = V(spot(wall, s, 1, 0, 0)) - V(spot(wall, s, 0, 0, 0))
            y.flat(f"hook{s}{wall}{a}", [spot(wall, s, a, h, o) for h, o in ((top(a) - 2.1, SKIN + 0.16), (over, SKIN + 0.16), (over, 0.1))], tuple(along), m["iron"], w=1.25, t=0.3, bevel=0.07)
            y.bolts(f"hook_bolt{s}{wall}{a}", [spot(wall, s, a, top(a) - 1.5, SKIN + 0.31)], away(wall, s), m["edge"], 0.34, 0.24)
            y.bolts(f"hook_bolt_up{s}{wall}{a}", [spot(wall, s, a, over + 0.1, 0.6)], (0, 1, 0), m["edge"], 0.34, 0.1)


# --- heavy ------------------------------------------------------------------------------------------------------------------------------------

def heavy(y, m):
    skin, steel, iron = m["skin"], m["steel"], m["iron"]
    up, out, deep = 0.7, SKIN + SECOND, SECOND + 0.08
    plates(y, m, up)
    side, corner = crest(up)
    for s in SIDES:
        ahead, low, high = skin_side(s, side, 0.75)
        b = REAR[s]
        light = {"shade": (1.02, 1.18), "lying": True, "head": (0.4, 0.2)}
        hang(y, m, f"second_ahead{s}", "side", s, ahead, out, deep, skin, [(2.9, LOW + 1.6), (6.9, LOW + 1.8), (6.9, -2.4), (6.9, 4.0), (6.0, side(6.0) - 1.6)], dents=[(4.6, -4.9, 2.6, -0.3)], **light)
        hang(y, m, f"second_low{s}", "side", s, low, out, deep, skin, [(a, c) for a in (b + 1.6, -0.9) + ((-6.6,) if s < 0 else ()) for c in (LOW + 1.6, -2.9)], **light)
        if s < 0:       # on the left the rungs leave it no room
            hang(y, m, "second_high", "side", s, high, out, deep, skin, [(b + 1.6, 0.7), (b + 1.6, side(b) - 1.6), (-8.0, side(-8.0) - 1.6), (-8.0, 2.9)], **light)
        foot, head = skin_corner(corner, 0.75)
        hang(y, m, f"second_corner{s}", "cheek", s, [(-3.65, LOW + 0.9), (3.35, LOW + 0.9)] + head[2:], out, deep, skin,
             [(a, h) for a in (-2.85, 2.55) for h in (LOW + 1.7, -2.0, 3.6)] + [(a, corner(a) - 1.6) for a in (-2.85, 2.55)],
             dents=[(0.9, 0.9, 2.7, -0.34) if s > 0 else (-0.8, -4.4, 2.9, -0.34), (-1.4 * s, 6.2 * s - 1.5, 1.9, -0.22)], **{**light, "shade": (0.92, 1.0), "lying": False})       # it lies over a seam
        collar(y, m, s)
        # Over the joint the skin goes on to the rail; along the whole gap between the two an iron.
        hang(y, m, f"lintel{s}", "side", s, [(-6.1, 9.45), (4.1, 9.45), (4.1, side(4.1)), (-6.1, side(-6.1))], SKIN, THICK, steel, [(-4.9, 10.1), (2.9, 10.3)], 0.9)
        for name, wall, a0, a1, top in (("side", "side", b, AHEAD + 0.15, side), ("corner", "cheek", -4.35, 4.1, corner)):
            lid = [spot(wall, s, a, top(a) + 0.3, o) for a, o in ((a0, 1.0), (a1, 1.0), (a1, SKIN + 0.1), (a0, SKIN + 0.1))]
            y.plate(f"lid_{name}{s}", lid, (0, 1, 0), 0.3, iron, 0.08, cuts=6)
            y.bolts(f"lid_bolts_{name}{s}", [spot(wall, s, a0 + (a1 - a0) * (k + 0.5) / 4, top(a0 + (a1 - a0) * (k + 0.5) / 4) + 0.3, 2.0) for k in range(4)], (0, 1, 0), m["edge"], 0.3, 0.16)
        for wall, a, way, top in (("side", b + 0.15, -1, side), ("cheek", 3.95, 1, corner)):       # the gap's open ends, behind and by the lamp
            end = [spot(wall, s, a, h, o) for h, o in ((LOW + 0.1, 0.6), (LOW + 0.1, SKIN - THICK + 0.1), (top(a), SKIN - THICK + 0.1), (top(a), 0.6))]
            y.plate(f"end_{wall}{s}", end, (0, 0, way), 0.3, iron, 0, cuts=20)
        # The roof: a plate either side of the hatch. Under the lamp one more.
        x = span(s, 7.0, 14.3)
        y.plate(f"roof{s}", [(a, roof(c, 1.14), c) for a, c in cham(x[0], -2.3, x[1], 4.5, 0.5)], (0, 1, 0), 0.52, skin, 0.17, lying=True, cuts=3.3, warp=0.04, shade=(0.84, 0.92))
        y.bolts(f"roof_bolts{s}", [(s * a, roof(c, 1.14), c) for a in (7.9, 13.4) for c in (-1.4, 3.6)], (0, 1, 0), iron, 0.42, 0.26)
        hang(y, m, f"lamp_plate{s}", "front", s, cham(7.8, LOW, 11.1, -0.3, 0.4), 2.25, THICK, skin, [(a, h) for a in (8.6, 10.3) for h in (LOW + 0.9, -1.2)], 0.7, shade=(1.0, 1.1))
    brow(y, m)
    hang(y, m, "second_nose", "nose", 1, cham(-5.5, -4.95, 5.5, -0.1, (1.0, 1.0, 0.4, 0.4)), 2.5, 0.4, m["ochre"], [(a, h) for a in (-4.7, 4.7) for h in (-3.5, -0.9)], lying=True, head=(0.4, 0.2), shade=(1.05, 1.12))
    shutter(y, m)


def collar(y, m, s):
    """The thick ring round a shoulder's joint, on its ribs: eight-sided, over the edge of the hole in the skin, a bolt at each corner."""
    z, h = JOINT
    n = (s, 0, 0)
    ring = lambda r, k, start: [(s * (15.1 + 3.45), h + b, z + a) for a, b in circle(r, k, start)]
    y.plate(f"collar{s}", ring(6.05, 8, 0.5), n, 0.6, m["steel"], 0.2, holes=[ring(3.95, 16, 0.5)], cuts=20, shade=(1.0, 1.1))
    y.heads(f"collar_bolts{s}", (s * (15.1 + 3.45), h, z), n, 5.15, 8, m["iron"], 0.42, 0.24)


def brow(y, m):
    """A plate over the roof's slope, and one down over its front edge."""
    edge = lambda z, out: at("cheek", 1, (z - at("cheek", 1, 0, 0, out)[2]) / (at("cheek", 1, 1, 0, out)[2] - at("cheek", 1, 0, 0, out)[2]), 0, out)[0]
    rows = [(-14.9, 8.5), (-edge(9.2, 0.3), 9.2), (-edge(12.9, 0.3), 12.9)]
    y.plate("brow", [(x, roof(z, 0.75), z) for x, z in rows + [(-x, z) for x, z in rows[::-1]]], (0, 1, 0), 0.5, m["skin"], 0.17, lying=True, cuts=3.3, warp=0.04, shade=(0.86, 0.94))
    y.bolts("brow_bolts", [(s * x, roof(z, 0.75), z) for s in SIDES for x, z in ((13.4, 9.3), (5.0, 9.3), (9.8, 12.1), (3.4, 12.1))], (0, 1, 0.33), m["iron"], 0.42, 0.26)
    z = FRAME_FRONT + 1.5
    y.plate("brow_edge", [(x, h, z) for x, h in cham(-10.5, 8.75, 10.5, 9.95, 0.3)], (0, 0, 1), 0.55, m["skin"], 0.15, cuts=3.3, warp=0.03, shade=(1.0, 1.1))
    y.bolts("brow_edge_bolts", [(x, 9.35, z) for x in (-9.3, -5.6, -1.9, 1.9, 5.6, 9.3)], (0, 0, 1), m["iron"], 0.38, 0.24)


def shutter(y, m):
    """The second shutter: a plate that slides up over the lower half of the slit between two irons, with a bar to lift it by and a pin that holds it."""
    low, high, out = -0.55, 2.75, 2.0
    hang(y, m, "shutter_low", "nose", 1, cham(-5.0, low, 5.0, high, (0.2, 0.2, 0.4, 0.4)), out, 0.45, m["steel"], bevel=0.12, warp=0.02, shade=(1.0, 1.1))
    for s in SIDES:
        y.iron(f"shutter_guide{s}", [ends.face(s * 5.45, ends.LONG / 2 - h, 2.35) for h in (low + 0.1, high - 0.5)], (-s, 0, 0), tuple(-ends.OUT), m["iron"], w=0.9, t=0.22, bevel=0.05)
    y.grip("shutter_bar", ends.face(-1.9, ends.LONG / 2 - 1.6, out), ends.face(1.9, ends.LONG / 2 - 1.6, out), tuple(ends.OUT * 0.55), m["edge"], 0.17)


# --- what build_mwp1.py writes ------------------------------------------------------------------------------------------------------------------

def build(m, tier):
    """The parts of a stage, and the years on them: dust up to the sill, rust from under the joints, what the feet throw up on the nose."""
    parts = []
    y = Yard(parts.append, 81 + TIERS.index(tier))
    for make in {"scrap": (scrap,), "plates": (plates, hooks), "heavy": (heavy,)}[tier]:
        make(y, m)
    rust = [((s * 17.8, h, z), 1.3, 7.0) for s in SIDES for h, z in ((9.0, -7.3), (9.5, 5.4), (-2.0, -6.4), (-1.0, 7.7))]
    return parts, weather(-26.0, 4.0, 0.74, rust, mud=(0.0, 3.0, 0.44), splashed=lambda p: p[2] > 15.9)
