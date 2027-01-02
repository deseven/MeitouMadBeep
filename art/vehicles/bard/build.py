"""Builds the Bard in Blender (headless) from the armourers' standard parts (lacedkit, parts.py): a car to be armoured like a war beast. All of it
hangs on two forged rails as thick as a thigh, from the tail to over the front wheels, and on the thinner bar bent from one to the other round the
front. Stripped, as it comes, there is hide laced to them where the beast's skin would be: over the breast, along the footwell and the bed; two riders in
the open, the engine at their backs under a ribbed shell, then a low bed. Scrap plates hang a first row on the rails' hooks, slats and boards with gaps
between. The barding (the armor plates) covers it all: a breast of three broad boards from rail to rail, a skirt of slats whose hem rises over each
wheel, and round the riders two guards at their shoulders and a screen on the dash.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/bard/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes the meshes madbeep_bard_*.mesh (body; axles and axles_lifted, the suspensions at the wheels' rest height; awd and awd_shaft, what an AWD kit adds
under the engine; pipes_<engine>, each engine's way into the body's exhaust; armour_scrap, armour_plates; the bed's seats, cargo and turret) and
madbeep_bard_body.material.

The game's space: 10 units a metre, +x left, y up, z forward, the origin in the middle of the physics box; the ground at rest at y -7. What the code
shares with it (src/MadBeep/Vehicles/Bard.cs) is in the constants marked "Bard.cs".
"""
import math
import os
import sys
from functools import partial

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, picture, reset, suspension_frame, tiled_material as T, write_tiled_materials  # noqa: E402
from kits import lacedkit as wk  # noqa: E402
from kits.lacedkit import (UP, Frame, Shape, V, beam, crate, deck, drum, finish, lamp, materials, node, pipe, seat, seed, stack, wheel, _arch, _facing,  # noqa: E402
                           _over, _rows, _turned)
from vehicles.bard.parts import (bedroll, between, boards, bundle, cap, clamp, cushion, disc, eye, forged, hang, laced, leaves, ribbon, rnd, roll, sheet,  # noqa: E402
                                 slab, stretched, surface, tarp)

SIDES = (-1, 1)
FRONT_Z, REAR_Z, HUB = 16.0, -13.25, -3.0                      # Bard.cs: the wheels at rest, at x +-9.5 and +-8.9, radius 3.9 (their tyres 4.02)
LIFT = 1.0                                                     # Bard.cs: how much lower the off-road springs hold them (the lifted ones 0.8 more, on the same axles)
SEATS, SEAT_Y, SEAT_Z = (-3.6, 3.6), -3.2, 11.0                # Bard.cs: the seats' points, the driver at -x
LAMP = (4.3, -1.65, 23.5)                                      # Bard.cs: the left lens; the right one at -x
ENGINE = (0.0, -3.0, 2.9)                                      # Bard.cs: the bay's mount, the middle of an engine's foot
JOINT, FLANGE = (4.9, -0.9, -2.6), 0.55                        # the corner where each engine's own pipe ends, turned up; its flange that much over it
FUEL = (7.5, -1.75, -5.25)                                     # Bard.cs: the middle of the drum
STACK, STACK_TO, STACK_TALL = (7.85, 5.3, -2.7), (0, 0.98, -0.2), 5.7          # Bard.cs: the smoke leaves its top; a gun on the bed swings right over it
FLOOR = SEAT_Y + 2.45                                          # what the low poses' feet stand on
BED, BED_X, BED_FRONT, BED_BACK = 0.0, 6.0, -3.5, -21.9        # Bard.cs: the bed's floor, where the bay's kits stand
BENCHES, GUN = (-12.0, -15.7), (0.0, 8.3, -13.4)               # Bard.cs: the benches' seats along the bed, the second looking back; the gun's foot on its pedestal
RAIL, RAIL_X, TAIL, HEAD = 2.8, 7.85, -24.0, 17.4              # the two rails: their size, where they run and end
BOW, NOSE = 2.0, {0: 22.3, 2.6: 22.2, 5.0: 21.75, 7.0: 20.2, 7.8: 18.0, RAIL_X: 15.0}          # the bar round the front: its size, its line from above {x: z}
GEARS = (0.0, -1.9, -6.4)                                      # the back of the gears' case, where the shaft to the rear axle comes out
KNEE, KNEE_REACH = (0.0, -4.5, 5.8), 9.0                       # Bard.cs: the AWD's joint under the engine; how far ahead of it the front axle's lies
HANGERS = (10.4, 0.2, -8.7, -21.2)                             # where the frame's brackets carry the rails, and what the skirts hang on
STRAPS = (-3.9, 0.0, 3.9)                                      # the breast's straps over the bar round the front
ON = {}                                                        # surfaces of the body that the barding is strapped to


def rail_y(z):
    """The height of the rail's middle: it climbs a little to the tail."""
    return 4.05 - 0.028 * z


def nose(x, y=0.0, out=0.0):
    """A point over the middle of the bar round the front at x, y higher and out units further forward."""
    z = between(NOSE, abs(x))
    return x, 3.4 + 0.035 * (NOSE[0] - z) + y, z + out


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

def rail(m):
    """The two rails with a flat cap at the tail and a ferrule in front, out of which comes the bar round the front; the hooks the barding hangs on;
    cord where hands go."""
    p = []
    for s in SIDES:
        p += forged(f"rail{s}", m, [(s * RAIL_X, rail_y(z), z) for z in (TAIL, TAIL + 1.3, -18, -12, -6, 0, 6, 11.5, HEAD)], RAIL, mat="rail", ends=False)
        p += cap(f"railcap{s}", m, (s * RAIL_X, rail_y(TAIL), TAIL), (0, 0.028, -1), RAIL)
        p += clamp(f"ferrule{s}", m, (s * RAIL_X, rail_y(HEAD - 0.7), HEAD - 0.7), (0, -0.028, 1), RAIL, 1.9, (s, 0, 0), "iron", 0.34, 1.04)
        for z in HANGERS:
            at = (s * RAIL_X, rail_y(z), z)
            p += clamp(f"clamp{s}{z}", m, at, (0, -0.028, 1), RAIL, 1.6, (s, 0, 0), "iron", 0.3) + hook(f"hook{s}{z}", m, at, (s, 0, 0), (0, 0, 1))
        z = -15.0
        p += clamp(f"band{s}", m, (s * RAIL_X, rail_y(z), z), (0, -0.028, 1), RAIL, 1.6, (s, 0, 0)) + hook(f"hook{s}{z}", m, (s * RAIL_X, rail_y(z), z), (s, 0, 0), (0, 0, 1))
        p += wk.grip(f"hold{s}", m, (s * RAIL_X, rail_y(14.7), 14.7), (s * RAIL_X, rail_y(12.5), 12.5), 1.62, 3)
    xs = sorted(NOSE, reverse=True)
    p += forged("bow", m, [nose(x) for x in xs] + [nose(-x) for x in xs[-2::-1]], BOW, mat="rail", ends=False)
    for x in STRAPS:
        out = V((0.03 * x, 0, 1)).normalized()
        p += clamp(f"bowband{x}", m, nose(x), UP.cross(out), BOW, 1.5, out) + hook(f"bowhook{x}", m, nose(x, 0.1, -0.35), out, UP.cross(out))
    return p


def hook(name, m, at, out, along):
    at, out = V(at), V(out).normalized()
    pts = [at + out * a + UP * b for a, b in ((1.36, -0.2), (1.52, -1.0), (1.52, -1.75), (1.68, -2.2), (1.94, -2.15), (2.04, -1.65))]
    return forged(name, m, pts, 0.5, along, "raw", ends=False, taper=(1, 1.1, 1.1, 1, 0.9, 0.7))


def frame(m):
    """The two bars that lie over the axles, closer together between the front wheels; what lies across them; the brackets that carry the rail; the
    gears' case on a bar of its own behind the engine."""
    p = []
    for s in SIDES:
        p += forged(f"low{s}", m, [(s * 4.7, -2.1, -21.8), (s * 4.7, -2.1, -8), (s * 4.7, -2.1, 9.2), (s * 3.1, -2.1, 11.8), (s * 3.1, -2.1, 20.6)], 1.6, mat="frame", ends=False)
        for z in HANGERS:
            p += forged(f"hanger{s}{z}", m, [(s * 4.6, -2.1, z), (s * 6.3, -1.9, z), (s * 7.2, -0.7, z), (s * 7.55, rail_y(z) - 1.0, z)], 1.5, (0, 0, 1), "frame", ends=False)
    p += beam("nosebeam", m, (-5.7, -1.75, 20.7), (5.7, -1.75, 20.7), 1.9)
    for i, (z, x, y, size) in enumerate(((11.9, 5.4, -1.88, "S"), (-9.1, 5.2, -1.2, 1.0), (-16.6, 5.2, -1.2, 1.0), (-21.4, 7.4, -1.88, "S"))):      # the middle two clear of the drive
        p += beam(f"cross{i}", m, (-x, y, z), (x, y, z), size, ends="none")
    for z in (4.6, 0.9):          # the engine's bearers, hung under the bars
        p += beam(f"bearer{z}", m, (-5.6, ENGINE[1] - 0.5, z), (5.6, ENGINE[1] - 0.5, z), 1.1)
        for s in SIDES:
            p += clamp(f"bearerclamp{s}{z}", m, (s * 4.7, -2.45, z), (0, 0, 1), 2.0, 0.9, (s, 0, 0), "iron", 0.2)
    p += beam("casebar", m, (-5.4, -3.2, -5.4), (5.4, -3.2, -5.4), 1.1)
    q = Shape("gearcase", Frame((0, GEARS[1], GEARS[2]), (0, 0, 1)))
    _turned(q, [(0, 0.62), (0.3, 1.02), (1.9, 1.16), (2.1, 1.3), (2.45, 1.3), (2.6, 0.8)], [m["iron"], m["iron"], m["iron"], m["raw"], m["iron"]], 12)
    return p + [q.build()]


# --- where the riders sit -------------------------------------------------------------------------------------------------------------------

def tub(m):
    """The footwell: a floor of slats between hides laced to the rail, a hide apron from the dash bar to the rail over the riders' feet."""
    p = deck("floor", m, -5.8, 5.8, 8.7, 21.0, FLOOR, mat="paint", frame=None, pitch=6.2)
    p += slab("toes", m, (-5.2, 0.4, 20.9), (5.2, 0.4, 20.9), (0, 1.4, 0.2), (0, 0.03, -0.18), "deck")
    n = 18
    zs = [4.7 + 15.9 * k / n for k in range(n + 1)]
    for s in SIDES:
        x = lambda z: between({4.7: 7.1, 17.0: 6.9, 20.6: 6.1}, z)  # noqa: E731
        p += stretched(f"well{s}", m, [(s * x(z), 1.9, z) for z in zs], [(s * min(5.85, x(z)), -1.4, z) for z in zs], (s, 0, 0), [(s * (x(z) + 0.2), rail_y(z) - 1.0, z) for z in zs[::2]], 0.15)
    p += beam("dash", m, (-7.4, 4.05, 18.9), (7.4, 4.05, 18.9), "S", ends="none")
    us = [-1 + 2 * i / 10 for i in range(11)]
    rows = []
    for t in (0, 0.12, 0.4, 0.7, 1):
        row = []
        for u in us:
            a, b = V((6.5 * u, 4.35, 18.35)), V(nose(6.9 * u, 0.55))
            row.append(a.lerp(b, t) + UP * (0.55 * math.sin(math.pi * min(1, 0.18 + 0.82 * t)) ** 0.7))
        rows.append(row)
    p += sheet("apron", m, rows, (0, 1, 0))
    p += ribbon("apronhem", m, [V(q) + UP * 0.05 + V((0, 0, 0.35)) for q in rows[1]], (0, 1, -0.1), side=(0, 0, 1), width=1.2, rivets="both")
    return p


def crew(m):
    p = []
    for i, x in enumerate(SEATS):
        p += seat(f"seat{i}", m, (x, SEAT_Y, SEAT_Z), floor=2.45, width=4.6)
        for e in (-1, 1):
            p += slab(f"skid{i}{e}", m, (x + e * 1.6, FLOOR + 0.2, SEAT_Z - 0.6), (x + e * 1.6, FLOOR + 0.2, SEAT_Z + 3.8), (0.4, 0, 0), (0, 0.24, 0), "frame")
    p += wheel("helm", m, (SEATS[0], SEAT_Y, SEAT_Z), 18.8)
    for x, z in ((-0.55, 15.0), (0.55, 16.2)):         # the gears' lever and the brake's
        foot, top = V((x, FLOOR - 0.2, 16.4)), V((x, 5.2, z))
        p += beam(f"lever{x}", m, foot, top, 0.5, up=(0, 0, 1), ends="none", mat="raw")
        p += wk.grip(f"levergrip{x}", m, foot.lerp(top, 0.74), foot.lerp(top, 1.04), 0.46, 2)
    return p + slab("gate", m, (0, FLOOR + 0.2, 14.9), (0, FLOOR + 0.2, 17.7), (1.25, 0, 0), (0, 0.28, 0), "iron")


def breast(m):
    """The bare breast: a hide laced under the bar round the front and drawn down to the frame's foremost one, the lamps under it."""
    n = 14
    us = [-1 + 2 * k / n for k in range(n + 1)]
    foot = lambda x: (x, -1.35, 21.9 - 0.9 * abs(x / 5.9) ** 3)  # noqa: E731
    p = stretched("breast", m, [nose(6.5 * u, -0.75, 0.1) for u in us], [foot(5.9 * u) for u in us], (0, 0, 1), [nose(6.5 * u, -0.5) for u in us[::2]], 0.4, hem=1.2, dip=0.2)
    for x in STRAPS:          # it hangs in them
        a, b = V(nose(x, -0.4, 0.5)), V(foot(x)) + V((0, 0.1, 0.12))
        p += ribbon(f"breaststrap{x}", m, [a.lerp(b, t) + V((0, 0, 0.62 * math.sin(math.pi * t ** 0.8))) for t in (0, 0.2, 0.45, 0.75, 1)], (0, 0.05, 1), side=(1, 0, 0), width=1.5)
    start = wk._rng.getstate()
    for s in (-1, 1):         # a pair, worn alike
        wk._rng.setstate(start)
        p += lamp(f"lamp{s}", m, (s * LAMP[0], LAMP[1], LAMP[2]), (0, -0.05, 1), size=2.6, foot=0)
        p += node(f"lampplate{s}", m, (s * LAMP[0], LAMP[1], 21.65), 1.3, (0, 0, 1), wedge=False)
    return p


# --- the engine and the bed -----------------------------------------------------------------------------------------------------------------

CROUP = [(8.3, 5.75, 4.9, 9.3), (5.75, 5.95, 4.9, 9.45), (3.2, 6.0, 4.9, 9.1), (0.65, 5.9, 4.85, 8.3), (-1.9, 5.7, 4.8, 7.3)]      # the shell's ribs: z, half width, foot, top


def shell(m):
    """The ribbed shell over the engine, falling from the riders' shoulders to the bed, laced at its laps; it stands on two bars beside the rail."""
    lines = [_arch(z, -h, h, foot, top - foot, 12, 0.62) for z, h, foot, top in CROUP]
    p = wk.lames("croup", m, lines, "lame", way=1, thick=0.75, lift=0.45, over=0.6)
    s = Shape("croupend")
    s.cap(s.add([V((q.x, q.y, 8.35)) for q in lines[0]], 0.8), m["board"], back=False, holes=[])
    p.append(s.build())
    on, outs, spots = surface(p[:1]), _facing(lines), []
    ON["shell"] = on
    for i in (1, 2, 3):
        for k in (3, 9):
            spots.append((lines[i][k] + V((0, 0, -0.55)), (lines[i][k + 1] - lines[i][k - 1]).normalized(), V((0, 0, 1)), outs[i][k]))
    p += laced("crouplace", m, on, spots, 1.0)
    p += _over("croupstrap", m, [a.lerp(b, 0.42) for a, b in zip(lines[0], lines[1])], outs[0], (0, 0, 1), 0.85, 1.7)
    for e in SIDES:
        p += beam(f"croupbar{e}", m, (e * 5.5, 4.55, -1.5), (e * 5.5, 4.65, 8.6), "S")
        for z in (7.4, -0.7):
            p += beam(f"croupstay{e}{z}", m, (e * 5.2, 4.3, z), (e * 7.2, 4.0, z), 1.1, ends="none")
    return p


def bay(m):
    """What closes the engine in: the board at the riders' backs, the board before the bed with bars over the dark; the pipe its gas goes up to the stack
    on the rail by."""
    p = slab("bulkhead", m, (-6.1, 1.9, 8.45), (6.1, 1.9, 8.45), (0, 3.2, 0), (0, 0, 0.18), "board")
    p += slab("cooler", m, (0, -3.2, 8.1), (0, 4.4, 8.1), (4.3, 0, 0), (0, 0, 0.16), "raw", 0.6)
    for e in SIDES:
        p += beam(f"coolerside{e}", m, (e * 4.5, -3.6, 8.05), (e * 4.5, 4.7, 8.05), 0.95, up=(0, 0, 1), ends="none")
    p += slab("bedhead", m, (-6.0, 1.1, -3.32), (6.0, 1.1, -3.32), (0, 2.3, 0), (0, 0, 0.16), "deck", 0.9)
    p += beam("bedheadbar", m, (-6.3, 3.5, -3.65), (6.3, 3.5, -3.65), "S")
    for x in (-3.0, 0.0, 3.0):
        p += beam(f"grate{x}", m, (x, 3.6, -3.45), (x, 7.0 if x == 0 else 6.6, -2.2), 0.8, up=(0, 0, 1), ends="none")
    (x, y, z), (x1, y1, z1) = JOINT, STACK
    p.append(pipe("riser", [(x, y + FLANGE + 0.1, z), (x, y1 - 0.1, z), (x + 1.5, y1 + 1.35, z - 0.15), (x1, y1 + 1.5, z1 - 0.3)], 0.5, m["raw"], sides=8, steps=3))
    p += disc("riserflange", m, (x, y + FLANGE + 0.02, z), (0, 1, 0), 0.86, 0.18, bolts=4)
    p += slab("riserstay", m, (x, 3.6, z - 0.4), (x, 3.6, z - 0.9), (0.62, 0, 0), (0, 0.2, 0), "iron") + disc("riserband", m, (x, 3.3, z), (0, 1, 0), 0.62, 0.6, "raw", 8)
    p += slab("saddle", m, (RAIL_X, y1 + 0.1, z1 - 1.7), (RAIL_X, y1 - 0.1, z1 + 1.7), (1.35, 0, 0), (0, 0.35, 0), "iron")
    return p + stack("stack", m, STACK, STACK_TALL, STACK_TO, radius=0.72)


def bed(m):
    """The low bed: slats and one grating between two iron sills, rings to lash a load to, hides laced to the rail along its sides, open at the tail."""
    p = deck("bed", m, -BED_X, BED_X, BED_BACK, BED_FRONT, BED, ["plain", "plain", "plain", "grating"], mat="paint", frame=None)
    n = 24
    zs = [BED_FRONT + 0.2 - (BED_FRONT - BED_BACK) * k / n for k in range(n + 1)]
    for s in SIDES:
        p += stretched(f"side{s}", m, [(s * 6.8, rail_y(z) - 1.8, z) for z in zs], [(s * 6.3, BED - 0.8, z) for z in zs], (s, 0, 0), [(s * 7.1, rail_y(z) - 1.0, z) for z in zs[::2]], 0.3)
        for z in (-9.4, -15.6):          # its seams
            way = [(s * (6.88 - 0.5 * t + 0.3 * math.sin(math.pi * t ** 0.8)), rail_y(z) - 2.0 - (rail_y(z) - 1.2) * t, z) for t in (0, 0.36, 0.7, 1)]
            p += ribbon(f"seam{s}{z}", m, way, (s, 0.05, 0), side=(0, 0, 1), width=0.8, rivets=None)
        p += slab(f"sill{s}", m, (s * 5.88, BED + 0.2, BED_BACK - 0.1), (s * 5.88, BED + 0.2, BED_FRONT), (0.2, 0, 0), (0, 0.24, 0), "iron")
        for z in (-6.9, -15.1, -19.4):          # clear of the feet of who sits here
            p += eye(f"ring{s}{z}", m, (s * 5.25, BED, z), UP, (-s, 0, 0))
    p += slab("tailsill", m, (-5.7, BED + 0.02, BED_BACK - 0.05), (5.7, BED + 0.02, BED_BACK - 0.05), (0, 0.16, 0), (0, 0, 0.22), "iron")
    p += beam("tailbar", m, (-7.2, -0.95, -22.4), (7.2, -0.95, -22.4), 1.7)
    for s in SIDES:
        p += node(f"tailplate{s}", m, (s * 4.7, -0.95, -23.1), 1.3, (0, 0, -1), wedge=False)
    return p


def leather(name, m, s, z, way, width=1.4):
    """A leather over the rail, from which something hangs: way, below the rail's outer side, [(x, y, the way it faces there: x, y)] as on the left."""
    x, y = RAIL_X, rail_y(z)
    way = [(x - 0.9, y + 1.25, -0.4, 1), (x, y + 1.4, 0, 1), (x + 0.95, y + 1.15, 0.6, 0.8), (x + 1.55, y - 0.1, 1, 0.1)] + list(way)
    return ribbon(name, m, [(s * a, b, z) for a, b, *_ in way], [(s * c, d, 0) for *_, c, d in way], side=(0, 0, 1), width=width, deep=0.08, rivets="both")


def flanks(m):
    """What hangs on the rails outside of the frame: the fuel in its drum on the left, a bundle of the skirts' slats on the right, slung from them down to the
    frame's bars; a stirrup a side to climb in by; the bedroll on the shell."""
    x, y, z = FUEL
    p = drum("fuel", m, FUEL, (0, 0, 1), 1.95, 5.4, cradle=0)
    way = [(x + r * math.cos(a), y + r * math.sin(a), math.cos(a), math.sin(a)) for a, r in ((0, 2.52), (-0.55, 2.38), (-1.1, 2.15), (-1.6, 2.1), (-2.1, 2.1))]
    for w in (-1.62, 1.62):
        p += leather(f"fuelsling{w}", m, 1, z + w, way + [(5.1, -3.05, -0.4, -1)])
    p += bundle("spare", m, (-7.35, -2.35, -4.5), 6.4, columns=2, layers=4, mats=("paint", "paint", "other"))
    for w in (-1.73, 1.92):
        p += leather(f"bundlesling{w}", m, -1, -4.5 + w, [(9.55, 0.1, 1, 0.1), (9.52, -2.2, 1, -0.1), (9.1, -2.7, 0.6, -0.8), (7.4, -2.85, 0, -1), (5.1, -3.05, -0.2, -1)])
    for s in SIDES:
        z, x = 9.0, RAIL_X + 1.62
        p += leather(f"leather{s}", m, s, z, [(x, rail_y(z) - 2.0, 1, 0), (x, -2.2, 1, 0)])
        x *= s
        bow = [(x, y, z + w) for y, w in ((-4.7, -0.1), (-4.7, -1.45), (-3.7, -1.7), (-2.4, -0.9), (-2.05, 0), (-2.4, 0.9), (-3.7, 1.7), (-4.7, 1.45), (-4.7, 0.1))]
        p += forged(f"stirrup{s}", m, bow, 0.62, (1, 0, 0), ends=False)
        p += slab(f"tread{s}", m, (x, -4.7, z - 1.6), (x, -4.7, z + 1.6), (0.75, 0, 0), (0, 0.18, 0), "iron")
    return p + bedroll("roll", m, (-0.6, 9.55, -0.3), 4.2, 1.0)


# --- each engine's own pipe -----------------------------------------------------------------------------------------------------------------

OUTLETS = {"rattler": [(0.7, 0.75, -2.6)], "twin2": [(1.92, 0.75, -2.6), (-1.92, 0.75, -2.6)], "flattwin": [(2.6, 0.45, -2.6), (-2.6, 0.45, -2.6)],
           "thumper": [(2.0, 6.55, 3.2)], "four": [(-1.5, 0.5, -2.95)], "flat4": [(3.7, 0.75, 0.31), (-3.7, 0.75, -0.46)], "six": [(3.7, 0.75, 1.13), (-3.7, 0.75, 0.37)],
           "v6": [(3.4, 1.93, -2.53), (-3.4, 1.93, -2.53)], "v8": [(3.4, 1.93, -3.05), (-3.4, 1.93, -3.05)], "v10": [(3.4, 1.93, -3.58), (-3.4, 1.93, -3.58)],
           "v6d": [(4.02, 2.87, -2.9), (-4.02, 2.87, -2.9)], "v8d": [(4.02, 2.87, -3.55), (-4.02, 2.87, -3.55)], "v10d": [(4.02, 2.87, -4.2), (-4.02, 2.87, -4.2)]}
"""Where enginekit's engines let their gas out, in their own space (of the flat ones the foremost outlet a side): on the left first."""


def exhaust(m, engine):
    """The pipe one engine has in this bay, from its outlets to the flange under the body's: a V's down and back along either flank, the right one across
    behind it; a flat one's out of a log under each row of cylinders; a small one's by a can across the empty end of the bay."""
    p, (x, y, z), up = [], JOINT, (JOINT[0], JOINT[1] + FLANGE - 0.06, JOINT[2])

    def run(name, points, radius):
        p.append(pipe(name, points, radius, m["raw"], sides=8, steps=3))
    outs = [V(ENGINE) + V(q) for q in OUTLETS[engine]]
    if engine.startswith("v"):
        low, r = (-0.86, 0.42) if engine.endswith("d") else (-1.78, 0.4)          # a diesel's lie on the frame's bars, a petrol engine's inside of them
        for s, q in zip((1, -1), outs):
            p += disc(f"flange{s}", m, (q.x, q.y - 0.03, q.z), (0, -1, 0), r + 0.2, 0.16)
            way = [(q.x, q.y - 0.1, q.z), (q.x, low, q.z), (q.x, low, min(-1.75, q.z - 0.5))]
            run(f"bank{s}", way + ([(x - 0.5, y, z), (x, y, z), up] if s > 0 else [(q.x + 0.5, y, z), (x - 0.6, y, z)]), r)
    elif engine in ("flat4", "six"):
        for s, q in zip((1, -1), outs):
            log = [(s * 3.45, -2.6, q.z + 0.6), (s * 3.45, -2.6, -1.0)]
            run(f"log{s}", log + ([(3.7, y, z), (x, y, z), up] if s > 0 else [(-3.0, y, z), (x - 0.6, y, z)]), 0.4)
    elif engine == "thumper":
        run("down", [outs[0] - UP * 0.2, (2.0, 4.7, 6.1), (3.7, 4.7, 5.5), (3.7, 3.4, 3.6), (3.7, y, -1.6), (x, y, z), up], 0.36)
    else:
        for i, q in enumerate(outs):
            back = [(q.x, q.y, 0.1), (q.x, q.y, -1.2)] if engine != "four" else [q + V((0, 0.25, 0.06)), (q.x, -2.75, -0.35), (q.x, -2.4, -1.3)]
            run(f"way{i}", back + [(0.9 * q.x, y - 0.2, -2.35)], 0.34)
        c = Shape("can", Frame((-2.7, y, -2.42), (1, 0, 0)))
        _turned(c, [(0, 0.3), (0.35, 0.6), (0.55, 0.64), (0.75, 0.6), (4.75, 0.6), (4.95, 0.64), (5.15, 0.6), (5.6, 0.36)], [m["raw"], m["iron"], m["iron"], m["raw"], m["iron"], m["iron"], m["raw"]], 10)
        p.append(c.build())
        run("tail", [(2.6, y, -2.42), (3.6, y, -2.5), (x, y, z), up], 0.36)
    return p + disc("flange", m, (x, y + FLANGE - 0.18, z), (0, 1, 0), 0.86, 0.18)


# --- the running gear -----------------------------------------------------------------------------------------------------------------------

def axles(m, lift=0.0):
    """In front a forged axle that dips under the frame, on two leaf springs, its wheels on kingpins, a differential in its dip (the game draws a half
    shaft from there to either wheel); behind a straight one slung over its springs, driven by the shaft from the gears' case. Lifted, the front one hangs
    under blocks and the rear one's springs lie on top of it; the shackles reach far enough up the frame for longer springs, which hold the same axles
    lower still."""
    p, f, r, hub = [], FRONT_Z, REAR_Z, HUB - lift
    p += forged("front", m, [(-7.5, hub, f), (-6.4, hub - 0.05, f), (-5.7, hub - 0.5, f), (-4.9, hub - 1.15, f), (-3.6, hub - 1.25, f), (0, hub - 1.25, f),
                             (3.6, hub - 1.25, f), (4.9, hub - 1.15, f), (5.7, hub - 0.5, f), (6.4, hub - 0.05, f), (7.5, hub, f)], 1.9, (0, 0, 1), "raw", ends=False)
    p += beam("tierod", m, (-5.95, hub - 1.2, f - 1.9), (5.95, hub - 1.2, f - 1.9), 0.62, mat="raw", ends="none")          # under the AWD's shaft
    p += beam("rear", m, (-7.3, hub, r), (7.3, hub, r), "M", ends="none")
    for name, z, turned, belt in (("diff", r, [(-2.7, 1.1), (-1.5, 1.75), (-0.5, 2.0), (0.5, 2.0), (1.5, 1.75), (2.7, 1.1)], "lame"),
                                  ("frontdiff", f, [(-2.0, 0.6), (-1.75, 0.95), (-0.45, 1.3), (0.45, 1.3), (1.75, 0.95), (2.0, 0.6)], "raw")):
        q = Shape(name, Frame((0, hub, z), (1, 0, 0)))
        _turned(q, turned, [m["iron"], m["iron"], m[belt], m["iron"], m["iron"]], 12)
        p.append(q.build())
    p += beam("shaft", m, (GEARS[0], GEARS[1], GEARS[2] + 0.5), (0, hub, r + 1.8), 0.72, mat="raw", ends="none")
    p += disc("joint", m, (0, hub, r + 2.35), (0, 0.15, -1), 0.72, 0.5, "iron", 8)
    for s in SIDES:
        p += beam(f"pin{s}", m, (s * 6.75, hub - 1.35, f), (s * 6.75, hub + 1.35, f), 1.15, up=(1, 0, 0), ends="none", mat="iron")
        p += beam(f"arm{s}", m, (s * 6.75, hub - 0.9, f), (s * 5.8, hub - 1.2, f - 2.15), 0.75, ends="none", mat="iron")
        p += leaves(f"spring{s}", m, (s * 4.9, HUB + 0.55, f), 3.45, 0.55, count=3)
        if lift:
            p += slab(f"block{s}", m, (s * 4.9, hub - 0.4, f), (s * 4.9, HUB - 0.14, f), (0.62, 0, 0), (0, 0, 0.8), "iron")
        for z in (f - 3.45, f + 3.45):
            p += slab(f"link{s}{z}", m, (s * 4.12, HUB + 0.66, z), (s * 4.12, HUB + (1.95 if lift else 1.6), z), (0.14, 0, 0), (0, 0, 0.32), "iron")
        high = hub + 2.05 if lift else HUB - 1.35
        p += leaves(f"rearspring{s}", m, (s * 6.0, high, r), 4.3, 0.6 if lift else 0.95, count=4)
        for z in (r - 4.35, r + 4.35):      # what holds the rear springs' eyes to the frame's bars
            p += slab(f"shackle{s}{z}", m, (s * 5.2, HUB - (0.1 if lift else 0.55), z), (s * 5.2, HUB + (1.95 if lift else 1.5), z), (0.16, 0, 0), (0, 0, 0.5), "iron")
        p += node(f"hub{s}", m, (s * 6.6, hub, r), 1.7, (s, 0, 0))
        for z in (f, r):
            p += beam(f"stub{s}{z}", m, (s * 7.0, hub, z), (s * 8.4, hub, z), 0.95, ends="none", mat="raw")
    return p


def awd(m):
    """What an AWD kit adds under the body: a chain's case hung on the gears', and from it a shaft under the engine to a joint before it."""
    p = beam("midshaft", m, KNEE, (0, KNEE[1], -3.4), 0.66, mat="raw", ends="none") + disc("knee", m, V(KNEE) + V((0, 0, 0.3)), (0, 0, -1), 0.62, 0.6, "iron", 8)
    c = Shape("chaincase", Frame((0, 0, -4.8), (0, 0, 1)))
    c.new()
    ring = lambda k, w: c.add([(k * x, -3.15 + 2.0 * k * y, w) for x, y in ((-0.6, -1.0), (0.6, -1.0), (1, -0.75), (1, 0.75), (0.6, 1), (-0.6, 1), (-1, 0.75), (-1, -0.75))])  # noqa: E731
    r = [ring(0.9, 0), ring(1, 0.18), ring(1, 1.2), ring(0.9, 1.4)]
    c.cap(r[0], m["iron"], back=True)
    for x, y, k in zip(r, r[1:], (1.1, 1.0, 1.1)):
        c.loft(x, y, m["iron"], k)
    c.cap(r[-1], m["iron"])
    return p + [c.build()]


def awd_shaft(m):
    """The shaft from that joint, the origin, ahead to the front axle's differential: Bard.cs tilts it to the height the suspension holds the axle at."""
    return beam("frontshaft", m, (0, 0, 0), (0, 0, KNEE_REACH), 0.66, mat="raw", ends="none") + disc("frontjoint", m, (0, 0, KNEE_REACH + 0.35), (0, 0, -1), 0.7, 0.55, "iron", 8)


# --- a first row on the hooks ---------------------------------------------------------------------------------------------------------------

def scrap(m):
    """Scrap plates: what was at hand, hung over the rails by straps: a few slats laced together here and there, some boards laced one under the other on
    either side and at the breast, and a pair lashed upright at the driver's shoulder; gaps between them all."""
    p = []

    def loop(name, s, z, foot=0.4):          # over the rail, from what hangs to its inner side
        y = rail_y(z)
        return ribbon(name, m, [(s * 9.62, y + foot, z), (s * 9.25, y + 1.05, z), (s * 8.55, y + 1.42, z), (s * 7.1, y + 1.42, z), (s * 6.42, y + 0.7, z), (s * 6.36, y - 0.4, z)],
                      [(s, 0.3, 0), (s, 0.7, 0), (s * 0.2, 1, 0), (-s * 0.2, 1, 0), (-s, 0.4, 0), (-s, 0, 0)], side=(0, 0, 1), width=1.1, thick=0.16, stitch=False, rivets="first")
    for i, (s, z, n, length, lean, mats) in enumerate(((1, 0.4, 4, 6.0, 9, {1: "other"}), (1, -20.6, 3, 5.0, 12, {2: "other"}),
                                                       (-1, -4.2, 4, 5.8, 11, {0: "other"}), (-1, -20.8, 3, 5.2, 12, {1: "other"}))):
        w = 1.17 * n
        p += hang(f"scrap{i}", m, [(s * 9.2, rail_y(z) + 0.45, z + w), (s * 9.2, rail_y(z) + 0.45, z - w)], [lean] * 2, [length * rnd(0.97, 1.03), length], s, mats=mats, ties=1)
        for e in ((-0.62, 0.62) if n > 2 else (0,)):
            p += loop(f"scraploop{i}{e}", s, z + e * w)
    for i, (s, z, half, n, mats) in enumerate(((1, -7.7, 2.25, 2, {0: "other"}), (-1, 3.7, 2.7, 3, {1: "other"}))):
        y, side = rail_y(z) + 0.35, V((s, 0.1, 0)).normalized()
        lines = [[V((s * (9.5 + 0.13 * j), y - 1.55 * j + 0.09 * (i - 0.5) * k, z + half * (1 - k / 2))) for k in range(5)] for j in range(n + 1)]
        q, outs = boards(f"scrapboards{i}", m, lines, lambda p: V((0, p.y, p.z)), thick=0.6, lift=0.36, mats=mats)
        on = surface(q)
        p += q + laced(f"boardlace{i}", m, on, [(lines[j][k] - UP * 0.5, V((0, 0, 1)), -UP, outs[j][k]) for j in range(1, n) for k in (1, 3)], 0.95)
        for e in (-0.62, 0.62):
            at, over = V((s * 9.6, y - 0.25, z + e * half)), rail_y(z + e * half)
            p += ribbon(f"boardloop{i}{e}", m, [on(at - UP * 0.75, side), on(at, side), (s * 9.35, over + 1.2, at.z), (s * 8.55, over + 1.5, at.z), (s * 7.1, over + 1.5, at.z), (s * 6.42, over + 0.7, at.z), (s * 6.36, over - 0.4, at.z)],
                        [side, side, (s * 0.7, 0.7, 0), (s * 0.2, 1, 0), (-s * 0.2, 1, 0), (-s, 0.4, 0), (-s, 0, 0)], side=(0, 0, 1), width=1.1, thick=0.16, stitch=False, rivets="first")
    # at the breast, on two of the bar's hooks, clear of the lamps
    back = lambda x: 0.022 * x * x  # noqa: E731
    xs = [-1.7 + 7.0 * k / 5 for k in range(6)]
    q, _ = boards("scrapbreast", m, [[(x, y + 0.05 * x, z - back(x)) for x in xs] for y, z in ((3.3, 23.35), (1.75, 23.5), (0.2, 23.75))], lambda p: V((p.x * 0.3, p.y - 0.8, 14)), lift=0.42, mats={1: "other"})
    on, out = surface(q), V((0, 0.12, 1)).normalized()
    p += q + laced("scraplace", m, on, [(V((x, 1.6 + 0.05 * x, 23.5 - back(x))), -UP, V((1, 0, 0)), out) for x in (0.9, 3.3)], 1.0)
    for x in STRAPS[1:]:
        way = [V(nose(x, 0.3, -1.05)), V(nose(x, 1.12, -0.35)), V(nose(x, 0.75, 0.95)), on(V((x, 2.75, 23.4)), out) + out * 0.05, on(V((x, 2.0, 23.4)), out) + out * 0.05]
        p += ribbon(f"scrapstrap{x}", m, way, [(0, 0.8, -0.6), (0, 1, 0.1), (0, 0.8, 1), out, out], side=(1, 0, 0), width=1.4)
    # at the driver's shoulder
    lines = [[V((-(8.15 + 0.55 * j - 0.04 * (z - 10.6) ** 2), y - 0.24 * (z - 8) - 0.05 * j * z, z)) for z in (8.0, 9.3, 10.6, 11.9, 13.2)] for j, y in enumerate((8.9, 7.35, 5.9))]
    q, outs = boards("scrapguard", m, lines, lambda p: V((0, p.y, p.z)), thick=0.65, lift=0.36, mats={0: "other"})
    p += q + laced("guardlace", m, surface(q), [(lines[1][k] - UP * 0.5, V((0, 0, 1)), -UP, outs[1][k]) for k in (1, 3)], 0.95)
    for k in (0, 3):
        z = lines[0][k].z + 0.35
        foot = V((-8.2, rail_y(z) + 0.2, z))
        p += forged(f"stake{k}", m, [foot + V((-1.1, -1.6, 0)), foot + V((-1.05, 0.4, 0))] + [lines[j][k] + V((0.5, 0, 0.35)) for j in (2, 1, 0)], 0.85, (0, 0, 1), "iron", ends=False)
        for e in (-0.55, 0.05, 0.6):
            p += clamp(f"lash{k}{e}", m, (-RAIL_X, rail_y(z), z), (0, -0.028 + 0.16 * e, 1), RAIL, 0.36, (-1, 0, 0), "rope", 0.24, 1.28 if e == 0.05 else 1.2)
    return p


# --- the barding ----------------------------------------------------------------------------------------------------------------------------

BREAST = [(4.3, 23.4, -0.3, 4.25, 18.7), (2.9, 23.5, 0.2, 3.3, 18.9), (1.5, 23.65, 0.4, 2.35, 19.3), (0.1, 23.8, 0.6, 1.45, 19.8)]
"""The laps of the breast's boards from the top: y and z in the middle, how much further out they run at the corners, y and z where they meet the skirt."""


def breastplate(m):
    """Three rows of boards from rail to rail, hung from the bar round the front on two straps that run down over them: in each a broad board across and
    one bent round either corner, its end under the broad one and laced to it. The hem rises towards the wheels as the skirts' does."""
    back = lambda x: 0.022 * x * x  # noqa: E731
    p, _ = boards("breastplate", m, [[(5.7 * k / 4, y, z - back(5.7 * k / 4)) for k in range(-4, 5)] for y, z, *_ in BREAST], lambda p: V((p.x * 0.3, p.y - 0.8, 14)), lift=0.42)
    for s in SIDES:
        lines = []
        for y, z, out, y1, z1 in BREAST:
            a, b, c = V((4.8, 0, z - back(4.8) - 0.5)), V((8.8 + out, 0, z - 1.5 + 1.2 * min(0, out))), V((9.15 + out, 0, z1))
            line = []
            for i in range(6):
                q = i / 5
                w = a * (1 - q) ** 2 + b * (2 * q * (1 - q)) + c * q * q
                line.append((s * w.x, y + (y1 - y) * q ** 1.5, w.z))
            lines.append(line)
        p += boards(f"breastcorner{s}", m, lines, lambda p: V((0, p.y - 0.8, 12)), lift=0.42)[0]
    on, out = surface(p), V((0, 0.12, 1)).normalized()
    p += laced("breastlace", m, on, [(V((s * 5.75, (a[0] + b[0]) / 2 - 0.25, a[1] - back(5.75))), -UP, V((s, 0, -0.3)).normalized(), V((s * 0.3, 0.1, 1)).normalized())
                                     for a, b in zip(BREAST, BREAST[1:]) for s in SIDES], 1.0)
    for x in (STRAPS[0], STRAPS[-1]):
        way = [V(nose(x, 0.55, -1.0)), V(nose(x, 1.1, -0.2)), V((x, 4.75, BREAST[0][1] - back(x) + 0.35))]
        way += [on(V((x, y, BREAST[0][1])), out) + out * 0.05 for y in (4.1, 3.3, 2.55, 1.9, 1.15, 0.5, -0.2)]
        p += ribbon(f"breaststrap{x}", m, way, [(0, 0.8, -0.6), (0, 1, 0.1), (0, 1, 1)] + [out] * 7, side=(1, 0, 0), width=1.6)
    return p


HEM = {18.6: (24, 2.8), 16.0: (36, 2.75), 13.5: (32, 3.05), 12.1: (26, 3.8), 10.9: (18, 4.9), 9.0: (10, 7.0), -6.0: (9, 7.2), -7.9: (12, 6.4), -9.2: (18, 5.1), -10.5: (23, 4.2),
       -13.25: (25, 3.4), -16.0: (23, 4.3), -17.4: (19, 5.2), -20.0: (15, 5.5), -23.3: (12, 5.6)}
"""The skirt from the breast to the tail {z: how far it stands out, its length}: over a wheel its hem clears the widest tyre standing there, turned too."""


def skirts(m):
    p = []
    for s in SIDES:
        for name, z0, z1, mats in (("shoulder", 18.6, 11.0, {}), ("flank", 10.8, -8.0, {2: "other", 3: "other"} if s < 0 else {5: "other"}), ("crupper", -8.2, -23.3, {})):
            zs = [z0] + [z for z in sorted(HEM, reverse=True) if z1 < z < z0] + [z1]
            line = [(s * between({18.6: 9.1, 16.0: 9.4, 14.0: 9.45}, z), rail_y(z) + 0.75, z) for z in zs]
            p += hang(f"{name}{s}", m, line, [between(HEM, z)[0] for z in zs], [between(HEM, z)[1] for z in zs], s, mats=mats)
    return p + hang("tail", m, [(6.7, -0.3, -23.0), (-6.7, -0.3, -23.0)], [8, 8], [4.4, 4.4])


def guards(m):
    """At each rider's shoulder a guard of three boards, lined with hide, that falls from the shell's height towards the front. It stands on a rod along
    the rail, on which it folds down over the skirt to let the rider in, and is held up by a strap to the shell."""
    p, n = [], 6
    for s in SIDES:
        rod = lambda z: V((s * 8.45, rail_y(z) + 1.45, z))  # noqa: E731
        lines = []
        for j, (x, turn, front) in enumerate(((7.95, 0.052, 14.3), (8.5, 0.04, 14.8), (8.75, 0.018, 15.2), (8.8, 0.0, 15.5))):
            line = []
            for k in range(n + 1):
                z = 7.4 + (front - 7.4) * k / n
                foot, top = rail_y(z) + 1.55, 9.5 - 2.2 * ((z - 7.4) / 7.0) ** 1.7
                line.append(V((s * (x - turn * (z - 10.6) ** 2), top + (foot - top) * j / 3, z)))
            lines.append(line)
        q, outs = boards(f"guard{s}", m, lines, lambda p: V((0, p.y, p.z)), thick=0.65, lift=0.36, lining="skin")
        on, spots = surface(q), []
        p += q + roll(f"rim{s}", m, [a + o * 0.12 + UP * 0.05 for a, o in zip(lines[0], outs[0])], 0.27)
        for i in (1, 2):
            for k in (2, 5):          # clear of the strap at its back
                down = (lines[i + 1][k] - lines[i][k]).normalized()
                spots.append((lines[i][k] + down * 0.5, V((0, 0, 1)), down, outs[i][k]))
        p += laced(f"guardlace{s}", m, on, spots, 0.95)
        p += forged(f"rod{s}", m, [rod(7.5), rod(11.4), rod(15.4)], 0.6, mat="raw", ends=False)
        for k in (1, 5):          # its battens turn on the rod
            z = lines[3][k].z
            p += forged(f"batten{s}{k}", m, [rod(z) + UP * 0.1] + [lines[j][k] - outs[j][k] * 0.42 for j in (2, 1, 0)], 0.95, (0, 0, 1), "iron", ends=False)
            p += clamp(f"knuckle{s}{k}", m, rod(z), (0, 0, 1), 0.6, 1.0, (s, 0, 0), "iron", 0.2, 1.3)
        for z in (7.9, 11.4, 15.0):
            p += slab(f"bracket{s}{z}", m, (s * 7.9, rail_y(z) + 0.9, z), rod(z), (0, 0, 0.42), (0, 0.16, 0), "iron")
        side, over, shell = V((s, 0.12, 0)).normalized(), V((s * 0.25, 1, 0)).normalized(), ON["shell"]
        way = [on(V((s * 8.5, 7.7, 8.1)), side), on(V((s * 8.5, 8.8, 8.1)), side), V((s * 7.7, 9.85, 8.1))] + [shell(V((s * x, 9.8, 8.0)), over) + over * 0.3 for x in (3.8, 2.6)]
        p += ribbon(f"guardstrap{s}", m, way, [side, side, (s * 0.7, 1, 0), over, over], side=(0, 0, 1), width=1.25, deep=0.12)
    return p


def screen(m):
    """On the dash bar a low screen of two rows of boards, lined with hide, that leans back to the riders and ends under their shoulders; its rim falls to
    either side, and dips before the driver, for the road close ahead."""
    n = 14
    dip = lambda x: math.exp(-((x - SEATS[0]) / 1.9) ** 2)  # noqa: E731
    xs = [6.75 * (-1 + 2 * k / n) for k in range(n + 1)]
    lines = [[V((x, y - low * dip(x) - fall * abs(x / 6.75) ** 4, z - bend * x * x)) for x in xs]
             for y, low, fall, z, bend in ((7.6, 0.95, 1.65, 17.35, 0.026), (6.15, 0.4, 0.75, 18.1, 0.018), (4.75, 0.0, 0.0, 18.7, 0.008))]
    p, outs = boards("screen", m, lines, lambda p: V((p.x, p.y - 1.0, 8)), thick=0.6, lift=0.34, lining="skin")
    on = surface(p)
    ends = [[lines[j][k] + outs[j][k] * 0.1 + V((e * 0.05, 0, 0)) for j in (2, 1)] for k, e in ((0, -1), (-1, 1))]
    p += roll("screenrim", m, ends[0] + [a + o * 0.1 + UP * 0.05 for a, o in zip(lines[0], outs[0])] + ends[1][::-1], 0.26)
    p += laced("screenlace", m, on, [(lines[1][k] - UP * 0.42, V((1, 0, 0)), -UP, outs[1][k]) for k in (2, 6, 8, 12)], 0.9)
    for k in (1, 7, 13):
        x = xs[k]
        p += forged(f"screenstay{k}", m, [(x, 4.3, 18.6)] + [V((x, a[k].y - 0.1, a[k].z)) - o[k] * 0.4 for a, o in zip(lines[::-1], outs[::-1])], 0.8, (1, 0, 0), "iron", ends=False)
    return p


# --- what the bed takes ---------------------------------------------------------------------------------------------------------------------

def benches(m):
    """Two benches back to back across the bed, as on a dogcart, two riders on each: hide cushions on a board a hand's breadth over the floor, their backs of
    laced slats leaning on the same three stays; those who look back have their feet on a board over the tail bar."""
    p, mid = [], sum(BENCHES) / 2
    for i, z in enumerate(BENCHES):
        d = 1 if i == 0 else -1          # the way they look
        for x in SIDES:
            p += seat(f"bench{i}{x}", m, (3.2 * x, BED - 2.45, z), floor=2.45, width=4.9, yaw=180 * i, back=False)
        for x in (-5.5, 0.0, 5.5):
            p += slab(f"benchfoot{i}{x}", m, (0.99 * x, BED + 0.3, z + d * 4.3), (0.99 * x, BED + 0.3, mid), (0.31, 0, 0), (0, 0.25, 0), "frame")
        lean = V((0, 1, -0.0875 * d)).normalized()
        g = Frame((0, BED + 5.85, z - 0.72 * d), V((0, 0.0875, d)), lean)          # as the kit's own seat has its back
        b = Shape(f"benchback{i}", g)
        _rows(b, m, [(-5.75 + 0.07 * i, -4.9, -1.05), (5.75 - 0.07 * i, -4.9, -1.05)], 8.7, "paint", 1, wide=1.92, missing=0, swap=0, base=0.25, lift=0.0, lines=(0.36, 0.86), ties=2, dent=0.6, mats={})
        for x in SIDES:
            cushion(b, m, (3.2 * x, -0.9, -0.4), 2.3, 2.4, 0.68)
        p.append(b.build())
        p += ribbon(f"benchstrap{i}", m, [V(g.p(x, 2.55, 0.02)) for x in (-5.8, -2.0, 2.0, 5.8)], g.out, side=lean, width=1.3)
    for x in (-5.5, 0.0, 5.5):
        p += beam(f"benchstay{x}", m, (x, BED + 0.1, mid), (x, 8.9, mid), 0.85, up=(0, 0, 1), ends="none")
    p += slab("step", m, (-5.5, BED - 0.09, -23.1), (5.5, BED - 0.09, -23.1), (0, 0.09, 0), (0, 0, 1.1), "deck")
    return p + slab("stepedge", m, (-5.6, BED - 0.12, -24.2), (5.6, BED - 0.12, -24.2), (0, 0.2, 0), (0, 0, 0.12), "iron")


def racks(m):
    """Racks over the whole bed: six posts, a floor halfway up, chests under it and the load on it, the front half under a canvas, lashed down."""
    p, deckline = [], 4.4
    for x in (-5.35, 5.35):
        for z in (-4.9, -12.9, -20.9):
            p += beam(f"post{x}{z}", m, (x, BED + 0.1, z), (x, 7.7, z), 1.0, up=(0, 0, 1), ends="none") + disc(f"postfoot{x}{z}", m, (x, BED - 0.09, z), UP, 0.85, 0.28, n=8)
        for y, k in ((deckline - 1.0, 1.0), (7.5, 0.9)):
            p += beam(f"bar{x}{y}", m, (x, y, -21.6), (x, y, -4.2), k)
        p += wk.grip(f"barcord{x}", m, (x, 7.5, -18.0), (x, 7.5, -15.8), 0.56, 3)
    for z in (-4.9, -12.9, -20.9):
        p += beam(f"rackcross{z}", m, (-5.5, deckline - 1.05, z), (5.5, deckline - 1.05, z), 0.95, ends="none")
    p += deck("rack", m, -5.4, 5.4, -21.5, -4.3, deckline, "plain", mat="deck", frame=None)
    for i, (x, z, w, h, l, mat, yaw) in enumerate(((-2.65, -18.3, 4.8, 3.0, 5.4, "other", 2), (2.7, -18.0, 4.8, 3.0, 5.8, "paint", -3))):          # under it, seen from the tail
        p += crate(f"low{i}", m, (x, BED + 0.02, z), w, h, l, mat, yaw)
    p += crate("chest", m, (2.7, deckline + 0.02, -17.9), 4.8, 3.3, 5.6, "other", 2)
    p += drum("water", m, (0.1, deckline + 2.15, -12.8), (1, 0, 0), 1.75, 9.0, cradle=0.35)
    for i, (x, y, z, half, r) in enumerate(((-2.75, 1.15, -16.4, 2.1, 1.1), (-2.7, 1.15, -18.7, 2.2, 1.1), (-2.8, 3.0, -17.6, 2.0, 1.05), (-2.7, 1.1, -20.7, 2.1, 1.0))):
        p += bedroll(f"bale{i}", m, (x, deckline + y, z), half, r)
    load = tarp("load", m, (-4.7, 4.7), (-10.4, -4.5), lambda x, z: deckline + (4.3 if x < 0.3 else 3.4) - 0.5 * (z < -8.6), deckline + 0.9)
    on = surface(load)
    for i, z in enumerate((-6.1, -8.8)):          # its straps, from bar to bar
        way = [V((x, 7.4, z)) if abs(x) > 5 else on(V((x, 8.5, z)), UP) + UP * 0.06 for x in (-5.75, -4.25, -2.2, 0.3, 2.4, 4.25, 5.75)]
        p += ribbon(f"lash{i}", m, way, [(x, 5, 0) for x in (-9, -3, -0.5, 0, 0.5, 3, 9)], side=(0, 0, 1), width=1.0, thick=0.16, stitch=False)
    p += load
    return p


def pedestal(m):
    """The gun's pedestal over the rear axle, high enough to fire over the riders: a forged post braced four ways, a flat head any gun is bolted to, the
    gunner's seat before it on two arms from the post, so that nothing stands where the legs hang, and a chest of ammunition behind."""
    x, top, z = GUN
    p = disc("sole", m, (x, BED - 0.02, z), UP, 2.3, 0.4, n=12, bolts=6)
    p += forged("post", m, [(x, BED + 0.3, z), (x, 2.4, z), (x, 5.2, z), (x, top - 0.7, z)], 3.4, (0, 0, 1), "rail", ends=False, taper=(1.12, 1, 0.86, 0.8))
    for i, (a, b) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        foot = V((x + a * 3.5, BED + 0.35, z + b * 3.1))
        p += forged(f"brace{i}", m, [foot, foot.lerp(V((x + a * 0.9, 5.4, z + b * 0.9)), 0.5) + V((a * 0.18, 0.1, b * 0.18)), (x + a * 0.85, 5.5, z + b * 0.85)], 1.25, (a, 0, -b), "frame", ends=False)
        p += disc(f"bracefoot{i}", m, foot - UP * 0.37, UP, 0.95, 0.3, n=8)
    p += clamp("collar", m, (x, 5.3, z), UP, 3.3, 1.5, (0, 0, 1), "iron", 0.36, 1.0) + clamp("girdle", m, (x, 2.0, z), UP, 3.45, 1.4, (0, 0, 1), "strap", 0.26, 1.04)
    h = Shape("head", Frame((x, top - 1.1, z), UP, (0, 0, 1)))
    _turned(h, [(0, 1.35), (0.5, 1.45), (0.62, 1.95), (1.0, 1.95), (1.1, 1.8)], [m["iron"], m["iron"], m["raw"], m["iron"]], 12)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        h.stud(V((1.55 * math.cos(a), 1.55 * math.sin(a), 1.1)), V((0, 0, 1)), m["raw"], 0.2, 0.12)
    p.append(h.build())
    s = Shape("saddle", Frame((x, BED + 3.35, z + 3.7), UP, (0, 0, 1)))          # the cushion's top 4.5 over the floor, as the gunner's pose has it
    s.new()
    s.bar(V((0, -1.85, -0.2)), V((0, 1.75, -0.2)), V((2.2, 0, 0)), V((0, 0, 0.2)), m["frame"])
    cushion(s, m, (0, 0, 0), 2.15, 1.85, 1.15, straps=True)
    p.append(s.build())
    for e in SIDES:
        arm = [(x + e * 1.15, BED + h, z + w) for h, w in ((1.75, 1.0), (1.85, 2.3), (2.5, 3.6), (2.75, 5.0))]
        p += forged(f"saddlearm{e}", m, arm, 0.95, (0, 1, 0), "iron", ends=False)
    p += crate("ammunition", m, (3.9, BED + 0.02, z - 5.4), 3.6, 2.9, 5.2, "other", 0)
    return p + crate("tools", m, (-4.0, BED + 0.02, z - 5.7), 3.2, 2.2, 4.2, "deck", 4)


def tyre(m, x, z, r=4.02, w=2.94):
    """A stock tyre, for the window's picture alone: the game draws build_tyres.py's."""
    s = Shape(f"tyre{x}{z}", Frame((x, HUB, z), (1, 0, 0)))
    _turned(s, [(-w / 2, 2.5), (-w / 2, 0.9 * r), (-0.36 * w, r), (0.36 * w, r), (w / 2, 0.9 * r), (w / 2, 2.5)], m["rubber"], 24)
    return s.build()


def main():
    out = sys.argv[sys.argv.index("--") + 1:][1]
    reset()
    m, prefix = materials("steel"), "madbeep_bard_"
    m["lame"] = materials("black", tag="K")["lame"]          # the kit's dark steel: black lames on so much black iron would be one hole
    m["skin"] = T("Skin", "Leatheresque_DIF.dds", 21, "Leatheresque_NML.dds", rough=0.95, tint=(0.48, 0.465, 0.51))
    m["rail"] = T("FrameRail", "armour.png", 14, own=True, rough=0.95, tint=(0.44, 0.405, 0.37))
    # The kit's steel is cool; under a white sun it would be grey as concrete.
    for key, tint in (("paint", (0.54, 0.50, 0.45)), ("lame", (0.325, 0.303, 0.275)), ("rail", (0.40, 0.35, 0.30)), ("frame", (0.33, 0.305, 0.27)), ("iron", (0.44, 0.405, 0.36)), ("raw", (0.52, 0.485, 0.43)),
                      ("deck", (0.45, 0.43, 0.40)), ("wood", (0.57, 0.52, 0.45)), ("canvas", (0.46, 0.465, 0.46))):
        m[key]["tint"] = tint
    meshes = {"body": (rail, frame, tub, crew, breast, shell, bay, bed, flanks), "axles": (axles,), "axles_lifted": (partial(axles, lift=LIFT),), "awd": (awd,), "awd_shaft": (awd_shaft,),
              **{f"pipes_{e}": (partial(exhaust, engine=e),) for e in OUTLETS}, "armour_scrap": (scrap,), "armour_plates": (breastplate, skirts, guards, screen),
              "seats": (benches,), "cargo": (racks,), "turret": (pedestal,)}
    used = []
    for name, builds in meshes.items():
        seed(6)
        parts = []
        for build in builds:
            made = build(m)
            print(f"PART {name} {getattr(build, '__name__', name)}: {sum(len(q.vertices) - 2 for ob in made for q in ob.data.polygons)} triangles")
            parts += made
        ground = -7.0 if name != "awd_shaft" else -2.5          # as its own origin has it
        used += finish(name, parts, f"{out}/meshes/madbeep_bard_{name}.mesh", prefix, low=ground, high=ground + 8.5, dark=0.8)
    write_tiled_materials(f"{out}/materials/madbeep_bard_body.material", prefix, used, out)
    if PICTURE:
        picture([bpy.data.objects["body"], bpy.data.objects["axles"]], PICTURE, [tyre(m, s * x, z) for s in SIDES for x, z in ((9.5, FRONT_Z), (8.9, REAR_Z))],
                beneath=[suspension_frame([(FRONT_Z, 8.0, HUB), (REAR_Z, 7.4, HUB)])])


main()
