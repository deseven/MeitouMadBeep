"""Builds the Crab in Blender (headless): the armourers' works' gunboat (lacedkit: slats, lames, bars, straps, chests, lamp; kit.py: what it lacks). A broad
hull of dark lames tied with cord to one bar as its gunwale; a breastplate of lames closed over the bow, a well behind it; over the crew a low rounded back
of lames on four yokes, those over its front in bone lacquer, an open hatch over the helmsman; under its eaves a shutter in three of its six bays; over the
engine a lower back of lames down to the transom, with a grating and a stack. The guns stand in two collars: one of boards in the bow's well, one of lames on
a plate round a well in the back.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/crab/build.py -- <textures dir> <out dir>

Writes madbeep_crab_body.mesh, _tail (the rudder, its origin on its stock, RUDDER), _roofhatch (the lid over the back's well while no gun stands there); what
stands in the bow's well: _seats, _cargo, _turret; on the back: _roofgun, _roofcargo (over the lid); the armour, each stage whole: _armour_scrap,
_armour_plates, _armour_heavy; and madbeep_crab.material.

Units are the game's (10 to a metre; x across, +x the left, y up, z forward), the origin the middle of the physics box, 33 by 11 by 92; the water is
at y -0.5. Code and model go together: HELM, CREW, BENCH, RUDDER, SCREW, LAMP, GRAPNEL, the stack's end, the guns' feet and decks stand in Crab.cs too.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, picture, placed, reset, write_tiled_materials  # noqa: E402
from kits import lacedkit as K  # noqa: E402
from vehicles.crab import kit as C  # noqa: E402
from vehicles.crab.kit import ALONG, bent, collar, ease, eye, oval, rolled, saddle, shutter, tied  # noqa: E402
from kits.lacedkit import *  # noqa: E402,F403
from vehicles.crab.kit import finish  # noqa: E402,F811  (lacedkit's own writes one material a part)

OUT = sys.argv[sys.argv.index("--") + 1:][1]
FLOOR, STERN, BOW = 0.6, -46.0, 46.2
HELM, CREW = (0.0, 1.2, -0.5), ((-5.0, FLOOR, -24.5), (5.0, FLOOR, -24.5))
RUDDER, SCREW, SHAFT = (0.0, 3.0, -48.7), (0.0, -4.5, -44.4), (0.0, -3.2, -33.0)
LAMP, GRAPNEL = (-12.0, 14.2, 39.0), (12.0, 9.5, 38.0)
STACK, STACK_WAY, STACK_LONG = (-7.0, 12.0, -36.8), (-0.10, 1.0, -0.38), 8.4
YOKES = (-27.2, -15.2, -3.2, 8.8)                 # what carries the back, and a bay with a shutter a side between two of them
# The guns: their feet, the floors their gunners' feet stand on (8.3 under them), and the middles of the collars round them.
BOW_GUN, BOW_DECK, BOW_MID = (0.0, 13.0, 23.4), 4.7, 24.5
ROOF_GUN, ROOF_DECK, WELL, WELL_R = (0.0, 21.4, -12.0), 13.1, -9.2, 5.8
HATCH = (4.2, -2.4, 5.2)                          # over the helmsman: its half width, its back and its front
CREST = 17.0
FRONT, REAR = (-3.2, 1.0, 5.2, 8.5, 11.8), (-15.2, -18.6, -22.0, -25.3, -28.6)     # the back's lames before and behind the gun's plate
SHUTTER_X, LONG = 14.95, 10.2
rng = K._rng


# --- lines ----------------------------------------------------------------------------------------------------------------------------------

def half(z):
    """Half the beam between the hull lames' inner faces."""
    return (12.6 - 2.4 * ease((-z - 22) / 24, 1.9)) * max(0.0, 1 - ease((z - 10) / 37, 2.4)) ** 0.625


def top(z):
    """The gunwale."""
    return 5.6 + 1.4 * ease((-z - 22) / 24, 1.8) + 3.0 * ease((z - 10) / 36, 1.6)


def bottom(z):
    return -4.6 + 4.5 * ease((-z - 26) / 20, 1.8) + 7.0 * ease((z - 14) / 32, 1.7)


def ring(z, shrink=0.0):
    """The hull's section at z from its gunwale on +x round the bottom to the one on -x."""
    w, t, b = half(z) - shrink, top(z), bottom(z) + shrink
    c = min(0.5 * (t - b), 0.7 * w)
    side = [(1.05 * w, t), (w, b + c), (w - 0.12 * c, b + 0.5 * c), (w - 0.45 * c, b + 0.14 * c), (w - c, b), (0.0, b - 0.03 * c)]
    return [V((x, y, z)) for x, y in side + [(-x, y) for x, y in side[-2::-1]]]


def crown(z):
    """The breastplate's highest line."""
    return 11.8 - 1.9 * ease((z - 35) / 11.2, 1.7)


def breast(z, grow=0.0):
    w, y = 1.05 * half(z) - 0.8 + grow, top(z) + 0.4
    return K._arch(z, -w, w, y, crown(z) + grow - y, 10, 0.66)


def shell(z, grow=0.0):
    """The engine's back from the crew's to the transom."""
    w, y = 1.05 * half(z) - 0.9 + grow, top(z) + 0.4
    return K._arch(z, -w, w, y, 12.9 - 3.9 * ease((-z - 30) / 16, 1.7) + grow - y, 10, 0.66)


def fall(z):
    """How far the crew's back has come down from its crest."""
    return 2.3 * ((z + 5) / 15.6) ** 2 if z > -5 else 1.3 * ((-14 - z) / 14.6) ** 2 if z < -14 else 0.0


def wide(z):
    return 14.4 - 0.15 * fall(z)


def eave(z):
    return 12.3 - 0.4 * fall(z)


def back(x, z):
    """The crew's back's height at (x, z)."""
    c = min(1.0, abs(x) / wide(z)) ** 1.25
    return eave(z) + (CREST - fall(z) - eave(z)) * max(0.0, 1 - c * c) ** 0.4


ACROSS = (1, 0.985, 0.93, 0.83, 0.68, 0.5, 0.26)


def arc(z, inner=0.0, side=0, grow=0.0):
    """The back's line at z from +x to -x with the way it faces at each point; inner, side: only from the eave on that side in to x inner."""
    w = wide(z)
    xs = [w * q for q in ACROSS if w * q > inner + 0.3] + [inner]
    xs = xs + [-x for x in xs[::-1]][1 if inner == 0 else 0:] if side == 0 else xs if side > 0 else [-x for x in xs[::-1]]
    pts = [V((x, back(x, z), z)) for x in xs]
    outs = []
    for i, p in enumerate(pts):
        if abs(p.x) > 0.99 * w:
            outs.append(V((math.copysign(1, p.x), 0.25, 0)).normalized())
            continue
        a, b = V((p.x + 0.2, back(p.x + 0.2, z), 0)), V((p.x - 0.2, back(p.x - 0.2, z), 0))
        outs.append(V((b.y - a.y, a.x - b.x, 0)).normalized())
    return [p + o * grow for p, o in zip(pts, outs)], outs


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

STATIONS = [STERN + 5.6 * i for i in range(11)] + [15.2, 20.4, 25.4, 30.2, 34.6, 38.6, 42.0, 44.6, BOW]


def gunwale(e, z, out=0.0, up=0.0):
    return V((e * (1.05 * half(z) - 0.1 + out), top(z) + 0.35 + up, z))


def over_gunwale(name, m, e, z, cord=False):
    """What ties the gunwale's bar to a lame: a strap over it, or two turns of cord through the lame's head."""
    p = gunwale(e, z)
    x, y, edge = abs(p.x), p.y, abs(p.x) + 1.25
    pts = [(e * (x - 1.42), y - 0.3, z), (e * (x - 0.75), y + 1.22, z), (e * (x + 0.75), y + 1.22, z), (e * (edge + 0.15), y - 0.5, z)]
    pts.append((e * (edge - 0.75), y - 2.5, z) if cord else (e * (edge - 0.05), y - 3.4, z))
    ns = [V((-e, 0, 0)), V((-e * 0.6, 1, 0)).normalized(), V((e * 0.6, 1, 0)).normalized(), V((e, 0.2, 0)).normalized(), V((e, -0.3 * cord, 0)).normalized()]
    q = Shape(name)
    if cord:
        for dz in (-0.42, 0.42):
            K._band(q, m, [V(p) + ALONG * dz for p in pts], ns, ALONG, 0.72, 0.24, m["lace"], stitch=False, deep=0.2)
        return [q.build()]
    K._band(q, m, [V(p) for p in pts], ns, ALONG, 1.8, stitch=False)
    for dz in (-0.38, 0.38):
        q.stud(V(pts[-1]) + V((e * 0.2, 0.8, dz)), V((e, 0, 0)), m["iron"], 0.3)
    return [q.build()]


STRAPS = (-38.0, *YOKES, 20.5, 31.5)


def build_hull(m):
    """Broad lames over ribs from gunwale to gunwale, lapping aft, each tied with cord to the bar round them, closed at both ends by blunt plates."""
    s = Shape("hull")
    lines, deep = [ring(z) for z in STATIONS], [ring(z, 1.0 if z < 44 else 0.7) for z in STATIONS]
    K._lames(s, m, lines, "shell", -1, outs=K._facing(lines), thick=0.6, lift=0.5, over=0.7, mats={1: "worn", 4: "worn", 8: "worn", 11: "worn", 14: "worn"})
    s.new()
    idx = [s.add(line, 0.75) for line in deep]
    for a, b in zip(idx, idx[1:]):
        s.loft(a, b, m["board"], closed=False)
    for i in range(9, len(deep) - 3):          # the ribs, where one sees them: in the bow's well
        rows, p = [], deep[i]
        for dz, dn in ((-0.5, 0.0), (-0.5, 0.8), (0.5, 0.8), (0.5, 0.0)):
            mid = V((0, p[0].y, p[0].z))
            rows.append(s.add([q + (mid - q).normalized() * dn + V((0, 0, dz)) for q in p], 0.9))
        s.new(rng.uniform(0.9, 1.1))
        for a, b in zip(rows, rows[1:]):
            s.loft(a, b, m["frame"], closed=False)
    for line, inner, way in ((lines[-1] + breast(BOW)[::-1], deep[-1], 1), (lines[0] + shell(STERN)[::-1], deep[0], -1)):
        s.new(0.95)
        out = [q + V((0, 0, 0.5 * way)) for q in line]
        s.cap(s.add(out, 0.92, 0.2), m["shell"], back=way > 0, holes=[])
        a, b = s.add(line, 0.8), s.add(out, 0.9, 0.3)
        s.loft(*((a, b) if way < 0 else (b, a)), m["iron"], 1.0)
        s.cap(s.add([V((q.x, q.y, q.z - 0.3 * way)) for q in inner], 0.7), m["board"], back=way < 0, holes=[])
    parts = [s.build()]
    for e in (-1, 1):
        parts += bent(f"gunwale{e}", m, [gunwale(e, z) for z in [STERN - 0.9, *STATIONS[1:-1], BOW + 0.7]], 2.6)
        for z in STRAPS:
            parts += over_gunwale(f"strap{e}{z}", m, e, z)
        for a, b in zip(STATIONS[:16], STATIONS[1:]):
            z = (a + b) / 2
            if min(abs(z - q) for q in STRAPS) > 1.9:
                parts += over_gunwale(f"cord{e}{z}", m, e, z, cord=True)
    # The transom: an apron of boards under its bar, the rudder's two irons.
    w = 1.05 * half(STERN) - 0.6
    parts += skirt("apron", m, [(-w, top(STERN) - 0.4, STERN - 0.8), (w, top(STERN) - 0.4, STERN - 0.8)], 6.0, flare=0.4, inside=(0, 0, 0), ties=2, mat="sign")
    parts += beam("transom", m, (-w - 1.8, top(STERN) + 0.5, STERN - 0.3), (w + 1.8, top(STERN) + 0.5, STERN - 0.3), 2.4)
    for y in (0.4, 6.9):
        parts += beam(f"pintle{y}", m, (0, y, STERN - 0.4), (0, y, RUDDER[2] - 0.9), 1.5, up=(1, 0, 0), ends="none")
    parts += beam("shaft", m, SHAFT, (SCREW[0], SCREW[1], SCREW[2] + 0.2), 0.9, ends="none", mat="raw")
    parts += beam("bracket", m, (0, bottom(-42.2) - 0.8, -42.2), (0, -4.2, -42.2), 1.3, up=(0, 0, 1), ends="none") + node("bearing", m, (0, -4.25, -42.9), 0.95, (0, 0, -1), wedge=False)
    return parts


def build_breast(m):
    """The breastplate: lames from gunwale to gunwale lapping aft, a bar round its mouth and one down its middle over the nose; across it
    a yoke with the lamp on one end and the grapnel on the other."""
    s, zs = Shape("breast"), STATIONS[-5:]
    lines = [breast(z) for z in zs]
    outs = K._facing(lines)
    K._lames(s, m, lines, "shell", -1, outs=outs, lining="board", thick=0.6, lift=0.5, over=0.7, mats={1: "worn"})
    parts = [s.build()]
    parts += bent("mouth", m, breast(34.2, 0.5), 2.1, up=lambda p: (p.x, max(0.5, p.y - 5.5), 0))
    inside = V((0, 5.5, 38.0))
    stem = [(0, crown(z) + 1.5, z) for z in (34.6, 37.0, 40.5, 43.6)] + [(0, crown(46) + 1.1, 46.5), (0, 8.0, 47.4), (0, 4.6, 47.3), (0, bottom(46) - 0.2, 46.2)]
    stem += [(0, bottom(z) - 1.45, z) for z in (42.5, 36.0, 28.0)]
    parts += bent("stem", m, stem, 2.2, up=lambda p: (0, p.y - inside.y, p.z - inside.z if p.z > 44.0 else 0.0))
    y, z = GRAPNEL[1] + 1.3, GRAPNEL[2]
    parts += beam("bowyoke", m, (-13.6, y, z), (13.6, y, z), 2.1) + grip("catrope", m, (GRAPNEL[0] - 0.7, y, z), (GRAPNEL[0] + 0.7, y, z), 1.25, 2)
    for e in (-1, 1):
        parts += node(f"bowplate{e}", m, (e * 10.2, y, z), 1.9, (e, 0, 0))
    parts += lamp("lamp", m, LAMP, foot=0.9)
    return parts


# --- the crew's back ------------------------------------------------------------------------------------------------------------------------

def lame_rows(name, m, zs, way, mats=None, inner=0.0, side=0, thick=0.6, lift=0.45, over=0.75, mat="shell"):
    rows = [arc(z, inner, side) for z in zs]
    s = Shape(name)
    K._lames(s, m, [r[0] for r in rows], mat, way, outs=[r[1] for r in rows], lining="board", thick=thick, lift=lift, over=over, crown=0.0, mats=mats)
    return [s.build()], [r[0] for r in rows], [r[1] for r in rows]


def build_back(m):
    """The crew's back: boards lapping both ways from the gun's plate over the middle bay, tied in columns, on two long bars under its eaves and four yokes whose
    ends stand out behind guard plates; an open hatch over the helmsman."""
    x, z0, z1 = HATCH
    parts = []
    for e in (-1, 1):
        parts += lame_rows(f"front{e}", m, FRONT[:3], 1, inner=x, side=e, mat="sign")[0]
        parts += lame_rows(f"shoulder{e}", m, (-15.4, -11.2, -7.2, -3.0), 1, {1: "worn"}, inner=8.6, side=e, lift=0.1, thick=0.5, over=0.4)[0]
    parts += lame_rows("fore", m, FRONT[2:], 1, mat="sign")[0]
    rows = [arc(z) for z in FRONT]
    whole, ways, beside = [r[0] for r in rows], [r[1] for r in rows], (-10.6, -7.2, 7.2, 10.6)
    parts += tied("ties1", m, whole, ways, 1, beside) + tied("ties2", m, whole, ways, 2, beside) + tied("ties3", m, whole, ways, 3, (*beside, -3.6, 3.6))
    made, lines, outs = lame_rows("aft", m, REAR, 1, {1: "worn", 3: "sign"})
    parts += made
    for i in (1, 2, 3):
        parts += tied(f"aftties{i}", m, lines, outs, i, (-10.4, -5.2, 0.0, 5.2, 10.4), "lace")
    parts += saddle("plate", m, (0, WELL), WELL_R, (10.2, 6.9), back, lift=0.7, thick=0.8, mat="shell")
    y = lambda a, b, up=1.0: back(a, b) + up  # noqa: E731
    for e in (-1, 1):
        parts += bent(f"hatch{e}", m, [(e * x, y(x, z), z) for z in (z0 - 0.4, 0.3, 2.8, z1 + 0.5)], 1.2)
    for z in (z0, z1):
        parts += bent(f"hatchend{z}", m, [(q, y(q, z), z) for q in (-x - 0.4, 0, x + 0.4)], 1.2)
    # What carries it: none of the ribs stands in the helmsman's view.
    for e in (-1, 1):
        parts += bent(f"eave{e}", m, [(e * (wide(z) - 0.9), eave(z) - 0.8, z) for z in (-30.0, -27.2, -21, -15.2, -9, -3.2, 3, 8.8, 12.7)], 2.2)
    for i, z in enumerate(YOKES):
        y = eave(z) - 2.3
        parts += beam(f"yoke{i}", m, (-16.4, y, z), (16.4, y, z), 2.0)
        if i < 3:
            parts += bent(f"rib{i}", m, [p - V((0, 0.75, 0)) for p in arc(z)[0][2:-2]], 1.3, up=lambda p: (0.4 * p.x, 8, 0))
        for e in (-1, 1):
            foot, head = gunwale(e, z, 0, 1.0), V((e * (wide(z) - 1.0), eave(z) - 1.2, z))
            parts += beam(f"post{e}{i}", m, foot, head, 2.2, up=(0, 0, 1), ends="none") + node(f"plate{e}{i}", m, (e * 15.9, y, z), 1.95, (e, 0, 0))
    return parts


def build_front(m):
    """The wall before the helmsman: two rows of boards from the floor, a bar on them, over it the slit under the back's first lame."""
    parts = panel("wall", m, Frame((0, 6.1, 9.7)), 23.6, 11.0, "plain", rows=2, ties=2, mat="slat", mats={0: "slat"})
    parts += bent("sill", m, [(-13.6, 11.0, 9.7), (-7, 12.0, 10.0), (7, 12.0, 10.0), (13.6, 11.0, 9.7)], 1.7)
    return parts


def hung(side, i, **kw):
    """A shutter down in bay i on a side."""
    z = (YOKES[i] + YOKES[i + 1]) / 2
    e = eave(z)
    return dict(side=side, z0=z - LONG / 2, z1=z + LONG / 2, path=[(SHUTTER_X - 0.1, e - 0.9), (SHUTTER_X + 0.35, 8.4), (SHUTTER_X + 0.25, 2.7)], **kw)


STOCK = ((1, 2), (1, 0), (-1, 0))                # the shutters of a boat as it comes: side, bay counted from the stern
OTHERS = [(e, i) for e in (-1, 1) for i in range(3) if (e, i) not in STOCK]


def build_shutters(m):
    parts = []
    for e, i in STOCK:
        parts += shutter(f"shutter{e}{i}", m, **hung(e, i, last="accent" if i == 2 else "other"))
    for e, i in OTHERS:                         # a rod with its loops where none hangs
        z = (YOKES[i] + YOKES[i + 1]) / 2
        y = eave(z) - 1.9
        parts += beam(f"rod{e}{i}", m, (e * (SHUTTER_X - 0.6), y, z - 5.0), (e * (SHUTTER_X - 0.6), y, z + 5.0), 0.9)
    return parts


# --- the stern ------------------------------------------------------------------------------------------------------------------------------

def build_stern(m):
    """Over the engine a back of lames lapping aft, a grating in it, the stack, a spare shutter rolled up and strapped down."""
    zs = (-28.4, -32.2, -35.8, -39.4, -42.8, STERN)
    lines, s = [shell(z) for z in zs], Shape("shell")
    outs = K._facing(lines)
    K._lames(s, m, lines, "shell", 1, outs=outs, lining="board", thick=0.6, lift=0.5, over=0.7, crown=0.0, mats={1: "worn", 2: "slat", 4: "worn"})
    parts = [s.build()] + tied("shellties", m, lines, outs, 3, (-7.8, 7.8), "lace") + tied("shellties2", m, lines, outs, 4, (-7.8, -3.9, 0, 3.9, 7.8), "lace")
    parts += panel("grating", m, Frame((0, 13.45, -32.6), (0, 1, -0.11), (0, 0, 1)), 9.0, 6.8, "vent", mat="raw")
    parts += stack("stack", m, STACK, STACK_LONG, STACK_WAY, 0.95)
    y, z = max(p.y for p in shell(-41.2)) + 2.5, -41.2
    parts += rolled("spare", m, (-0.5 * LONG, y, z), (0.5 * LONG, y, z), 1.45)
    on = lambda q, x: max(p.y for p in shell(q)) + 1.0 - 0.018 * x * x  # noqa: E731
    for x in (-3.4, 3.4):
        run = [(4.0, 0.1), (2.7, 0.1), (2.35, 1.1), (2.05, 2.5), (1.2, 3.55), (0, 3.95), (-1.2, 3.55), (-2.05, 2.5), (-2.35, 1.1), (-2.7, 0.1), (-4.0, 0.0)]
        ways = [(0.1, 1), (0.6, 0.8), (1, 0.1), (1, 0.4), (0.7, 1), (0, 1), (-0.7, 1), (-1, 0.4), (-1, 0.1), (-0.6, 0.8), (-0.1, 1)]
        parts += strap(f"lash{x}", m, [(x, (on(z + q, x) if abs(q) > 2.5 else y - 2.0) + h, z + q) for q, h in run], [(0, h, q) for q, h in ways], 1.4, side=(1, 0, 0), rivets="both", stitch=False)
    return parts


def build_rudder(m):
    """The rudder, boards laced between two bars on its stock, a yoke on its head."""
    x, _, z = RUDDER
    s = Shape("blade")
    for i in range(3):
        K._slat(s, m, V((-0.45, 0.0 + 0.3 * i, z - 1.7 - 2.0 * i)), V((0, 0, 1)) * -1, UP, 2.1, 10.0 - 0.9 * i, m["slat"], thick=0.9, whole=True)
        if i:
            for y in (-2.6, 2.8):
                for e in (-1, 1):
                    K._cross(s, V((e * 0.62, y, z - 0.7 - 2.0 * i)), ALONG, UP, V((e, 0, 0)), m["lace"], 1.2)
    parts = [s.build()]
    for y in (-4.0, 4.0):
        for e in (-1, 1):
            parts += beam(f"band{y}{e}", m, (e * 0.75, y, z + 0.3), (e * 0.75, y + 0.3, z - 6.6), 0.9, up=(1, 0, 0))
    parts += beam("stock", m, (0, -5.0, z), (0, 9.6, z), 1.5, up=(0, 0, 1)) + beam("head", m, (-3.4, 8.8, z), (3.4, 8.8, z), 1.5) + grip("headgrip", m, (-0.9, 8.8, z), (0.9, 8.8, z), 0.95, 2)
    return parts


# --- inside ---------------------------------------------------------------------------------------------------------------------------------

def build_inside(m):
    """The floors, the wall before the engine, the helmsman's seat and wheel, the two chests the crew sits on, lashing rings in the bow's well."""
    parts = deck("floor", m, -10.2, 10.2, -27, 9.4, FLOOR, frame=None, far=True) + deck("well", m, -8.4, 8.4, 9.8, 33.6, FLOOR, frame=None)
    s, rows = Shape("bilge"), []
    for z in [-27 + 3.0 * i for i in range(23)]:
        line, y = ring(z, 0.8), FLOOR - 0.8
        a, b = next((p, q) for p, q in zip(line, line[1:]) if p.y >= y >= q.y) if bottom(z) + 0.8 < y else (None, None)
        if a:
            x = a.x + (b.x - a.x) * (a.y - y) / (a.y - b.y)
            rows.append(s.add([(x, y, z), (-x, y, z)], 0.7))
    for a, b in zip(rows, rows[1:]):
        s.face((a[0], a[1], b[1], b[0]), m["board"], 0.8)
    parts.append(s.build())
    parts += panel("bulkhead", m, Frame((0, 7.0, -28.0)), 24, 12.6, "plain", far=True, rows=2)
    parts += deck("duckboard", m, -3.4, 3.4, -2.6, 8.2, HELM[1], frame=None, thick=0.5) + seat("helm", m, HELM) + wheel("wheel", m, HELM, 9.6)
    for i, (x, y, z) in enumerate(CREW):
        parts += crate(f"chest{i}", m, (x, y, z + 1.6), 7.4, 4.68, 5.6)
    for i, (x, z) in enumerate(((-6.8, 13.0), (6.8, 13.0), (-6.8, 31.6), (6.8, 31.6))):
        parts += eye(f"eye{i}", m, (x, FLOOR, z))
    return parts


# --- the guns' places -----------------------------------------------------------------------------------------------------------------------

def pedestal(name, m, foot, floor):
    """What a gun's foot stands on, and ahead of it its gunner's stool on one leg, clear of their calves."""
    x, y, z = foot
    parts = beam(f"{name}post", m, (x, floor, z), (x, y - 0.3, z), 2.4, up=(0, 0, 1), ends="none")
    parts += node(f"{name}foot", m, (x, floor + 0.35, z), 2.3, UP, ALONG, wedge=False) + node(f"{name}head", m, (x, y - 0.36, z), 1.75, UP, ALONG, wedge=False)
    parts += grip(f"{name}grip", m, (x, floor + 2.4, z), (x, floor + 5.6, z), 1.5)
    s = Shape(f"{name}stool", Frame((x, floor, z + 4.0), UP, ALONG))
    s.new()
    K._turned(s, [(0.0, 1.4), (0.35, 1.4), (0.5, 0.65), (3.1, 0.6), (3.3, 1.9), (3.55, 2.1)], m["iron"], 10)
    s.new()
    K._turned(s, [(3.55, 2.15), (3.85, 2.4), (4.25, 2.35), (4.5, 1.9)], m["hide"], 12)
    return parts + [s.build()]


def build_roof_hatch(m):
    """The lid over the well in the back while nothing stands there: three lames in line with the back's on the gun's plate, a bar over each end of them, a handle."""
    on = lambda x, z, up=1.55: V((x, back(x, z) + up, z))  # noqa: E731
    way = lambda x, z: V((back(x - 0.2, z) - back(x + 0.2, z), 0.4, back(x, z - 0.2) - back(x, z + 0.2))).normalized()  # noqa: E731
    xs, zs = [7.8 * q for q in (1, 0.82, 0.58, 0.3, 0, -0.3, -0.58, -0.82, -1)], (-2.9, -7.1, -11.3, -15.2)
    s = Shape("lid")
    K._lames(s, m, [[on(x, z) for x in xs] for z in zs], "shell", 1, outs=[[way(x, z) for x in xs] for z in zs], thick=0.55, lift=0.4, over=0.5, crown=0.0, mats={1: "worn"})
    parts = [s.build()]
    for e in (-1, 1):
        parts += bent(f"lidbar{e}", m, [on(e * 7.7, z, 2.05) for z in (-2.3, -5, -9, -13, -15.9)], 1.7, up=way(e * 7.7, -9))
        for z in (-3.6, -14.6):
            parts += node(f"lidnut{e}{z}", m, on(e * 7.7, z, 2.6), 0.9, way(e * 7.7, -9), ALONG, wedge=False)
    return parts + bent("handle", m, [on(-1.8, -13.6, 1.8), on(-1.5, -13.6, 3.3), on(1.5, -13.6, 3.3), on(1.8, -13.6, 1.8)], 0.8, up=(0, 0, 1))


def build_bow_tub(m):
    """The bow's gun place: a floor on two bars from gunwale to gunwale, round it a collar of boards up to the gun's foot, open behind over a step."""
    x, y, z = BOW_GUN
    n = 20
    low, top_ = oval(0, BOW_MID, 9.7, 8.7, BOW_DECK - 0.6, n, math.tau / 40), oval(0, BOW_MID, 9.2, 8.5, y - 1.4, n, math.tau / 40)
    behind = [i for i in range(n) if math.sin(math.tau * (i + 1) / n) < -0.9]
    parts = collar("collar", m, low, top_, mat="slat", odd={2: "worn", 7: "worn", 12: "worn"}, gap=behind, heights=(0.3, 0.72), thick=0.65)
    parts += deck("deckmid", m, -3.4, 3.4, 17.0, 31.8, BOW_DECK, frame=None) + deck("deckl", m, 3.4, 6.7, 19.4, 29.6, BOW_DECK, frame=None) + deck("deckr", m, -6.7, -3.4, 19.4, 29.6, BOW_DECK, frame=None)
    for i, q in enumerate((19.6, 29.0)):
        w = 1.05 * half(q) - 1.2
        parts += beam(f"bearer{i}", m, (-w, BOW_DECK - 1.6, q), (w, BOW_DECK - 1.6, q), 2.0)
        for e in (-1, 1):
            parts += beam(f"leg{i}{e}", m, (e * 4.6, FLOOR + 0.2, q), (e * 4.6, BOW_DECK - 1.6, q), 1.6, up=(0, 0, 1), ends="none") + node(f"legfoot{i}{e}", m, (e * 4.6, FLOOR + 0.3, q), 1.5, UP, ALONG, wedge=False)
    parts += deck("step", m, -2.7, 2.7, 12.7, 15.6, 2.7, frame="S", pitch=3)
    parts += pedestal("bow", m, BOW_GUN, BOW_DECK) + crate("bolts", m, (-4.4, BOW_DECK, 20.6), 3.6, 3.2, 4.6)
    return parts


def build_roof_tub(m):
    """The back's gun place: a low collar of two lames on the plate, broader at its foot than at its rim, the gunner's floor hung into the well under it, a ladder over
    the shoulder to the way in at starboard."""
    x, y, z = ROOF_GUN
    n, way_in = 32, 0.27                       # the points round it, half the way in's angle
    turns = [math.pi + way_in + (math.tau - 2 * way_in) * i / n for i in range(n + 1)]

    def round_(rx, rz, high):
        return [V((rx * math.cos(a), high(rx * math.cos(a), WELL + rz * math.sin(a)), WELL + rz * math.sin(a))) for a in turns]
    foot, rim = lambda a, b: back(a, b) + 1.4, lambda a, b: y - 1.5  # noqa: E731
    lines = [round_(8.5, 6.4, rim), round_(9.5, 6.8, lambda a, b: 0.45 * rim(a, b) + 0.55 * foot(a, b)), round_(10.1, 7.0, foot)]
    outs = [[V((math.cos(a) / rx, 0.045, math.sin(a) / rz)).normalized() for a in turns] for rx, rz in ((8.5, 6.4), (9.5, 6.8), (10.1, 7.0))]
    s = Shape("collar")
    K._lames(s, m, lines, "slat", 1, outs=outs, lining="board", thick=0.6, lift=0.45, over=0.45, mats={1: "worn"})
    for i in range(3, n, 5):
        p, o, d = lines[1][i], outs[1][i], (lines[1][i + 1] - lines[1][i - 1]).normalized()
        for e in (-0.5, 0.5):
            K._band(s, m, [p + d * e + UP * q + o * h for q, h in ((1.15, 0.7), (-0.3, 1.12), (-0.55, 0.5), (-1.25, 0.55))], [o, o, (o - UP).normalized(), o], d, 0.66, 0.16, m["tie"], stitch=False, deep=0.12)
    parts = [s.build()] + bent("rim", m, [p + UP * 0.2 for p in lines[0]], 1.6)
    parts += bent("coaming", m, oval(0, WELL, WELL_R, WELL_R, lambda a, b: back(a, b) + 1.75, 24), 1.3, closed=True)
    parts += deck("basket", m, -4.0, 4.0, -13.8, -4.0, ROOF_DECK, frame=None)
    for a, b in ((-4.2, -12.6), (4.2, -12.6), (-4.2, -5.6), (4.2, -5.6)):
        parts += beam(f"hanger{a}{b}", m, (a, ROOF_DECK - 0.5, b), (a * 1.08, back(a, b) + 1.2, b), 0.9, up=(0, 0, 1))
    for b in (-12.6, -5.6):
        parts += beam(f"basketbar{b}", m, (-4.8, ROOF_DECK - 1.0, b), (4.8, ROOF_DECK - 1.0, b), 1.2)
    parts += pedestal("roof", m, ROOF_GUN, ROOF_DECK)
    # The ladder.
    rails = [(-16.7, 2.6), (-16.8, 8.0), (-16.4, 12.4), (-14.6, 15.9), (-11.7, 18.1), (-9.4, 18.8)]
    for e in (-1.7, 1.7):
        parts += bent(f"rail{e}", m, [(a, b, WELL + e) for a, b in rails], 0.95, up=lambda p: (-1, 0.2, 0) if p.y < 13 else (-0.5, 1, 0))
    for i, (a, b) in enumerate(((-16.75, 4.0), (-16.8, 6.6), (-16.75, 9.2), (-16.5, 11.8), (-15.2, 14.8), (-12.8, 17.3))):
        parts += beam(f"rung{i}", m, (a, b, WELL - 2.0), (a, b, WELL + 2.0), 0.8)
    return parts


# --- people and cargo -----------------------------------------------------------------------------------------------------------------------

BENCH, BENCH_ROWS = 9.15, (14.6, 21.6)            # the seats' points across and along, facing each other


def build_benches(m):
    """Four places in the bow's well, two and two face to face on lockers along its sides, with boards at their backs up to the shoulders."""
    parts, (z0, z1) = [], (10.9, 25.3)
    mid, long = (z0 + z1) / 2, z1 - z0
    for e in (-1, 1):
        s = Shape(f"locker{e}")
        for i in range(2):                         # its front, two boards along
            K._slat(s, m, V((e * 5.15, 1.55 + 1.75 * i, mid)), V((0, 1, 0)) * -e, ALONG, 1.95, long - 0.2 * i, m["other" if i else "slat"], thick=0.55, whole=True)
        for z in (z0 + 2.2, mid, z1 - 2.2):
            K._cross(s, V((e * 4.45, 2.45, z)), UP, ALONG, V((-e, 0, 0)), m["tie"], 1.3)
        parts += [s.build()] + deck(f"lid{e}", m, *sorted((e * 4.75, e * 9.9)), z0, z1, FLOOR + 3.45, frame=None)
        parts += panel(f"end{e}", m, Frame((e * 7.4, 2.25, z1 - 0.3), (0, 0, 1)), 4.7, 3.2, "plain", rows=1, ties=False, mat="slat")
        parts += panel(f"back{e}", m, Frame((e * (BENCH + 0.85), 7.75, mid), (e, 0, 0)), long, 7.3, "plain", rows=1, mat="slat")
        parts += beam(f"head{e}", m, (e * (BENCH + 1.2), 11.5, z0 - 0.2), (e * (BENCH + 1.2), 11.5, z1 + 0.5), 1.35)
        parts += beam(f"headpost{e}", m, (e * (BENCH + 1.2), FLOOR, z1 - 0.1), (e * (BENCH + 1.2), 11.4, z1 - 0.1), 1.35, up=(0, 0, 1), ends="none")
        for i, z in enumerate(BENCH_ROWS):
            parts += C.cushion(f"cushion{e}{i}", m, Frame((e * (BENCH - 1.85), FLOOR + 3.45, z), UP, (-e, 0, 0)), 5.4, 4.7)
            parts += C.cushion(f"pad{e}{i}", m, Frame((e * (BENCH + 0.85), 8.3, z), (-e, 0, 0)), 5.0, 4.8, 0.26)
        parts += grip(f"hold{e}", m, (e * (BENCH + 1.2), 11.5, mid - 1.3), (e * (BENCH + 1.2), 11.5, mid + 1.3), 0.85, 3)
    return parts


def build_racks(m):
    """Cargo in the bow's well, all of it under the slit's height: bars round it, two chests before the wall, a load under a sheet ahead of them."""
    parts, posts = [], (12.4, 21.0, 30.8)
    side = lambda e, z: e * min(10.0, half(z) - 1.9)  # noqa: E731
    for e in (-1, 1):
        for y in (5.0, 8.8):
            parts += bent(f"rackbar{e}{y}", m, [(side(e, z), y, z) for z in (10.9, 16.0, 21.0, 26.0, 31.4)], 1.25)
        for z in posts:
            parts += beam(f"rackpost{e}{z}", m, (side(e, z), FLOOR, z), (side(e, z), 9.4, z), 1.5, up=(0, 0, 1), ends="none") + node(f"rackfoot{e}{z}", m, (side(e, z) - e * 0.3, FLOOR + 0.2, z), 1.4, UP, ALONG, wedge=False)
    for y in (5.0, 8.8):
        parts += beam(f"rackend{y}", m, (-9.6, y, posts[-1] + 0.9), (9.6, y, posts[-1] + 0.9), 1.25)
    parts += crate("chest0", m, (-4.6, FLOOR, 15.6), 8.7, 6.9, 8.2, mat="slat") + crate("chest1", m, (4.6, FLOOR, 15.4), 8.6, 8.2, 7.8, mat="other")
    step = lambda u, v: 1.5 / (1 + math.exp(-14 * (u - 0.1))) - 0.9 / (1 + math.exp(-14 * (v - 0.35)))  # noqa: E731  (a crate more to port, a smaller one ahead)
    parts += C.bale("load", m, (0, FLOOR, 25.4), 16.4, 8.0, 10.6, step, along=(-0.27, 0.27))
    return parts


def build_roof_rack(m):
    """A low rack over the back's lid, on the lid's bars: a load under a sheet, and before it a rolled shutter lashed down."""
    parts, y = [], 20.7
    for i, z in enumerate((-15.0, -4.4)):
        parts += beam(f"rackyoke{i}", m, (-8.8, y - 1.15, z), (8.8, y - 1.15, z), 1.45)
        for e in (-1, 1):
            parts += beam(f"rackleg{e}{i}", m, (e * 7.7, back(7.7, z) + 2.4, z), (e * 7.7, y - 1.2, z), 1.5, up=(0, 0, 1), ends="none")
    parts += deck("rackfloor", m, -6.9, 6.9, -16.6, -2.4, y, frame=None)
    for e in (-1, 1):
        parts += beam(f"rackside{e}", m, (e * 7.5, y + 0.3, -17.4), (e * 7.5, y + 0.3, -1.8), 1.3)
    step = lambda u, v: -0.8 / (1 + math.exp(-16 * (u - 0.25)))  # noqa: E731
    parts += C.bale("roofload", m, (0, y, -11.6), 12.6, 3.3, 8.6, step, across=(-0.26, 0.26), along=())
    parts += rolled("roofroll", m, (-6.0, y + 1.65, -4.6), (6.0, y + 1.65, -4.6), 1.5)
    for x in (-3.9, 3.9):
        run = [(2.3, 0.1), (1.95, 1.1), (1.85, 2.5), (1.1, 3.5), (0, 3.85), (-1.1, 3.5), (-1.85, 2.5), (-1.95, 1.1), (-2.3, 0.1)]
        ways = [(1, 0.4), (1, 0.1), (1, 0.4), (0.7, 1), (0, 1), (-0.7, 1), (-1, 0.4), (-1, 0.1), (-1, 0.4)]
        parts += strap(f"rooflash{x}", m, [(x, y + h, q - 4.6) for q, h in run], [(0, h, q) for q, h in ways], 1.3, side=(1, 0, 0), rivets="both", stitch=False)
    return parts


# --- armour ---------------------------------------------------------------------------------------------------------------------------------

def flank(line, e, k, inner):
    """An arch's points on one side (e), its first k from the foot up and the one at x inner."""
    q = line if e > 0 else line[::-1]
    a, b = q[k - 1], q[k]
    return q[:k] + [a.lerp(b, (abs(a.x) - inner) / (abs(a.x) - abs(b.x)))]


def bulge(line, y):
    """The way an arch with its foot at y faces at each point."""
    w, h = max(abs(p.x) for p in line), max(p.y for p in line) - y
    return [V((p.x / w ** 2, max(0.0, p.y - y) / h ** 2, 0)).normalized() for p in line]


def shut(m, which):
    """Shutters let down in the bays (side, bay) named."""
    parts = []
    for e, i in which:
        parts += shutter(f"shutter{e}{i}", m, **hung(e, i, last="accent" if (e, i) == (-1, 2) else "other"))
    return parts


def beside(e, z, out):
    """x this far outside the gunwale's line on a side."""
    return e * (1.05 * half(z) + out)


def staybar(name, m, e, y, out, zs, size=1.4):
    """A bar over the gunwale on a side beside the bow's well, on stays: what boards standing there are tied to."""
    parts = bent(name, m, [(beside(e, z, out), y, z) for z in (11.2, 16.0, 20.6, 25.0, 29.2, 33.0)], size)
    for z in zs:
        parts += beam(f"{name}{z}", m, gunwale(e, z, -0.2, 1.0), (beside(e, z, out - 0.1), y - 0.2, z), 1.5, up=(0, 0, 1), ends="none")
    return parts


def build_scrap(m):
    """Two more shutters, which shut the port side; over both gunwales beside the bow's well long boards from other boats, no two alike, corded to stays."""
    parts = shut(m, ((-1, 2), (1, 1)))
    stays = (12.3, 22.0, 32.0)
    # What hangs there on each side: between which stays, in which row, of what.
    rows = {1: ((0, 0, "slat"), (1, 0, "worn"), (0, 1, "sign"), (1, 1, "raw")), -1: ((0, 0, "worn"), (1, 0, "slat"), (1, 1, "sign"))}
    for e, boards in rows.items():
        for z in stays:
            tall = max((6.9 if r else 4.1) for i, r, _ in boards if z in stays[i:i + 2])
            parts += beam(f"scrapstay{e}{z}", m, gunwale(e, z, -0.1, 0.8), (beside(e, z, 0.0), top(z) + tall, z), 1.5, up=(0, 0, 1), ends="none")
        s = Shape(f"scrap{e}")
        for i, row, mat in boards:
            at = lambda z, h: V((beside(e, z, 0.85), top(z) + 2.55 + 2.8 * row + h, z))  # noqa: B023,E731
            z0, z1 = stays[i] - (0.9 if i == 0 else 0.55), stays[i + 1] + (0.95 if i == 1 else 0.55)
            droop = 0.12 if (i + row) % 2 else -0.1
            a, b, out = at(z0, droop), at(z1, -droop), V((e, 0, 0))
            along = (b - a).normalized()
            up = (UP - along * along.y).normalized()
            K._slat(s, m, (a + b) / 2, up * e, along, 2.65, (b - a).length, m[mat], thick=0.6, whole=True, share=0.2)
            for j, z in enumerate(stays[i:i + 2]):
                p = a.lerp(b, ((z + (0.0 if i == j else 1.25 if i else -1.25)) - z0) / (z1 - z0))
                turn = [(-0.5, 1.5), (0.25, 1.52), (0.82, 1.15), (0.82, -1.15), (0.25, -1.52), (-0.5, -1.5)]
                ways = [UP, (out + UP).normalized(), (out * 2 + UP).normalized(), (out * 2 - UP).normalized(), (out - UP).normalized(), -UP]
                for q in (-0.4, 0.4):
                    K._band(s, m, [p + along * q + out * x + up * y for x, y in turn], ways, along, 0.7, 0.22, m["lace"], stitch=False, deep=0.2)
        parts += [s.build()]
    return parts


def build_bulwark(m):
    """Boards in two rows standing on both gunwales beside the bow's well, corded to a bar over their heads."""
    parts = []
    for e in (-1, 1):
        parts += skirt(f"bulwark{e}", m, [(beside(e, z, 0.6), 12.4, z) for z in (11.4, 16.0, 20.6, 25.0, 29.2, 33.2)], 8.6, rows=2, flare=1.3, inside=(0, 12.4, 22), mat="slat", ties=2)
        parts += staybar(f"bulwarkbar{e}", m, e, 12.2, 0.05, (14.6, 22.8, 30.4), 1.5)
        s = Shape(f"bulwarkcords{e}")
        for z in (13.0, 16.6, 20.2, 23.8, 27.4, 31.0):
            run = [(-0.95, 11.5), (-0.75, 13.1), (0.75, 13.3), (1.72, 12.4), (1.8, 10.3)]
            ways = [V((e * a, b, 0)).normalized() for a, b in ((-1, 0), (-0.6, 1), (0.6, 1), (1, 0.4), (1, 0.05))]
            for q in (-0.42, 0.42):
                K._band(s, m, [(beside(e, z + q, x), y, z + q) for x, y in run], ways, ALONG, 0.72, 0.24, m["lace"], stitch=False, deep=0.2)
        parts += [s.build()]
    return parts


def build_plates(m):
    """Every shutter down and the bulwark."""
    return shut(m, OTHERS) + build_bulwark(m)


def build_heavy(m):
    """What the plates have, and: before the slit a visor, which leaves the helmsman's own part of it; slats over the hatch, wide enough apart to see through; lames
    over the eaves, the breastplate and the engine's sides."""
    parts = build_plates(m)
    for e in (-1, 1):
        # The breastplate's second layer, either side of the stem, and the engine's.
        s = Shape(f"cheeks{e}")
        lines = [flank(breast(z, 1.1), e, 5, 1.8) for z in (35.2, 38.2, 41.0, 43.6)]
        outs = [bulge(q, top(q[0].z) + 0.4) for q in lines]
        K._lames(s, m, lines, "sign", -1, outs=outs, lining="board", thick=0.6, lift=0.45, over=0.6)
        parts += [s.build()]
        s = Shape(f"flank{e}")
        lines = [flank(shell(z, 1.0), e, 3, 9.2) for z in (-29.8, -33.6, -37.4, -41.2, -45.0)]
        outs = [bulge(q, top(q[0].z) + 0.4) for q in lines]
        K._lames(s, m, lines, "slat", 1, outs=outs, lining="board", thick=0.6, lift=0.45, over=0.6, mats={1: "worn"})
        parts += [s.build()]
        for i in range(3):
            if (e, i) == (-1, 1):               # the roof tub's ladder
                continue
            zs = [YOKES[i] + 1.2 + (YOKES[i + 1] - YOKES[i] - 2.4) * q / 4 for q in range(5)]
            at = lambda z, x, y: V((e * (wide(z) + x), eave(z) + y, z))  # noqa: B023,E731
            s = Shape(f"eavelame{e}{i}")
            lines = [[at(z, *q) for z in zs] for q in ((-2.0, back(wide(0) - 2.0, 0) - eave(0) + 1.2), (0.9, 1.6), (1.8, -0.8))]
            K._lames(s, m, lines, "shell", 1, outs=[[V((e * a, b, 0)).normalized()] * 5 for a, b in ((0.55, 1), (1, 0.75), (1, 0.35))], lining="board", thick=0.55, lift=0.3, over=0.5, crown=0.1, mats={1: "worn"})
            parts += [s.build()]
    # The visor, hung under the back's front edge.
    s, edge, z = Shape("visor"), lambda x: back(x, 11.4), 11.15  # noqa: E731
    for e in (-1, 1):
        for i, x in enumerate((6.4, 9.0, 11.6)):
            low, high = 10.4 - 0.2 * i, edge(x) - 0.15
            K._slat(s, m, V((e * x, (low + high) / 2, z)), V((1, 0, 0)), UP, 2.55, high - low, m["slat"])
            if i:
                K._cross(s, V((e * (x - 1.3), high - 1.4, z + 0.85)), V((1, 0, 0)), UP, ALONG, m["tie"], 1.2)
    # The hatch.
    x, z0, z1 = HATCH
    mid = (z0 + z1) / 2
    lie = V((0, back(0, z1) - back(0, z0), z1 - z0)).normalized()
    for a in (-3.8, -1.9, 0.0, 1.9, 3.8):
        K._slat(s, m, V((a, back(a, mid) + 1.75, mid)), V((-1, 0, 0)), lie, 1.15, z1 - z0 + 1.4, m["sign"], thick=0.5)
    parts.append(s.build())
    for z in (z0 + 0.7, z1 - 0.7):
        run = [(-6.0, 1.0), (-5.1, 1.5), (-4.2, 2.3), (4.2, 2.3), (5.1, 1.5), (6.0, 1.0)]
        parts += strap(f"hatchstrap{z}", m, [(a, back(a, z) + h, z) for a, h in run], [V((0.06 * a, 1, 0)).normalized() for a, _ in run], 1.1, side=(0, 0, 1), rivets="both", stitch=False)
    return parts


# --- all of it ------------------------------------------------------------------------------------------------------------------------------

reset()
seed(5)
m = materials("steel")
m["sign"] = materials("bone", tag="W")["paint"]              # bone lacquer: the lames over the front, by which a garrison's lookouts know its boats
m["shell"] = materials("black", tag="K")["lame"]             # the dark steel of the hull and the backs
m["worn"] = materials("black", tag="N")["lame"]              # the same, a lame here and there with its lacquer gone
m["slat"] = materials("steel", tag="S")["paint"]             # the shutters' and walls' paler steel
m["lace"] = materials("steel", tag="L")["cord"]              # new pale cord, where the kit's leather ties would vanish on the dark
# Dark and warm: the game's noon is bright and cool, and pale iron turns the bone's own grey in it.
for key, tint in (("shell", (0.29, 0.255, 0.215)), ("worn", (0.40, 0.355, 0.30)), ("slat", (0.36, 0.325, 0.28)), ("frame", (0.215, 0.19, 0.16)),
                  ("other", (0.23, 0.205, 0.175)), ("lame", (0.23, 0.205, 0.175)), ("iron", (0.27, 0.24, 0.20)), ("raw", (0.34, 0.305, 0.26)), ("deck", (0.27, 0.24, 0.205)),
                  ("edge", (0.48, 0.44, 0.385)), ("strap", (0.30, 0.30, 0.35)), ("board", (0.27, 0.26, 0.28)), ("lace", (0.37, 0.365, 0.36)), ("cord", (0.33, 0.33, 0.33)), ("sign", (0.475, 0.45, 0.405)),
                  ("paint", (0.36, 0.325, 0.28)), ("canvas", (0.37, 0.375, 0.37)), ("hide", (0.34, 0.33, 0.36))):
    m[key]["tint"] = tint
m["accent"]["chips"] = 0                                     # the one ochre slat: with its edges worn to the steel it wouldn't show
PREFIX, used = "madbeep_crab_", []
WANTED = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None


def write(name, make, **kw):
    if WANTED is None or name in WANTED:
        parts = make()
        print(f"{name}: {len(parts)} parts")
        used.extend(finish(name, parts, f"{OUT}/meshes/madbeep_crab_{name}.mesh", PREFIX, **{"low": -6.0, "high": 2.0, "dark": 0.8, **kw}))


write("body", lambda: build_hull(m) + build_breast(m) + build_back(m) + build_front(m) + build_shutters(m) + build_stern(m) + build_inside(m))
write("tail", lambda: moved(build_rudder(m), *(-c for c in RUDDER)), low=-6.0 - RUDDER[1], high=2.0 - RUDDER[1])
write("roofhatch", lambda: build_roof_hatch(m), low=0, high=4)
write("turret", lambda: build_bow_tub(m), low=-6, high=4)
write("roofgun", lambda: build_roof_tub(m), low=-6, high=4)
write("seats", lambda: build_benches(m), low=-1, high=4)
write("cargo", lambda: build_racks(m), low=-1, high=4)
write("roofcargo", lambda: build_roof_rack(m), low=14, high=22)
write("armour_scrap", lambda: build_scrap(m), low=-2, high=4)
write("armour_plates", lambda: build_plates(m), low=-2, high=4)
write("armour_heavy", lambda: build_heavy(m), low=-2, high=4)
if PICTURE:
    made = bpy.data.objects
    picture([made["body"], made["roofhatch"]], PICTURE, [placed(made["tail"], RUDDER)])
if WANTED is None:
    write_tiled_materials(f"{OUT}/materials/madbeep_crab.material", PREFIX, used, OUT)
