"""Builds the Scabbard in Blender (headless): the armourers' heavy motorcycle, made of the parts of lacedkit. Its backbone is one long flat bar in bone
lacquer, like a blade in its scabbard: the steering pin goes through its front end, the engine hangs under it in a cradle, the tank lies laced over it, the
rider sits in its hollow, and behind a guard plate it sweeps up over the rear wheel, bound like a hilt. Everything else is dark iron and leather.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/scabbard/build.py -- <textures dir> <out dir>

Writes madbeep_scabbard_body.mesh, _gears.mesh (the gearbox behind the engine, for the engines that leave room for it), _fork.mesh (what turns about the steering
pin, modelled in place), _guard.mesh (the front guard, which turns with the wheel itself), _legs.mesh and _arm.mesh (the fork's lower legs and the swing arm, which
follow the wheels down when the forks are longer), what parts.py makes (the armour, the sidecars for the right side and mirrored for the left) and
madbeep_scabbard.material. The engine is no part of the body: it stands on the cradle's two bearers at BASE.

The measures are kit.py's, and Scabbard.cs has the same: the wheels at FRONT and REAR, the fork turning about steer(), the seat at SEAT, whose pose lays
the palms on GRIP and the soles on PEG, the lamp at LAMP, the pipes' ends at PIPE_END.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
import bpy  # noqa: E402
from common.blendkit import PICTURE, join, picture, reset, write_tiled_materials  # noqa: E402
from kits import lacedkit as wk  # noqa: E402
from kits.lacedkit import Frame, Shape, V, beam, finish, grip, lamp, node, seed  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from vehicles.scabbard.kit import *  # noqa: E402,F403
from vehicles.scabbard import parts as scabbard_parts  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1:][1]
PREFIX = "MadBeepScabbard"


# --- the bar --------------------------------------------------------------------------------------------------------------------------------

def bar(m):
    s = Shape("bar")
    s.new(1.0)
    n = 24
    zs = [TAIL + 1.2 + (NOSE - TAIL - 1.6) * i / n for i in range(n + 1)]
    rings = []
    for z in zs:
        r = s.add([p + X * wk._rng.uniform(-0.02, 0.02) for p in around(z)])
        for k, q in enumerate(r):
            s.uv[q] = (z, 0.75 * k)
        rings.append(r)
    for a, b in zip(rings, rings[1:]):
        mats = [m["bar"]] * 8
        for k in (0, 6, 2, 4):          # its corners, worn by hands and straps
            if wk._rng.random() < 0.28:
                mats[k] = m["edge"]
        s.loft(a, b, mats, [wk._rng.uniform(0.7, 0.85) if q is m["edge"] else wk._rng.uniform(0.94, 1.04) for q in mats])
    # Its ends: an iron shoe each, the one behind cut slanting like a blade's tip.
    for z0, d, way, slant in ((TAIL + 1.6, -1.9, -1, 0.95), (NOSE - 0.8, 1.0, 1, 0.0)):
        s.new(1.0)
        idx = []
        for share, size, more, low in ((0.0, 1.0, 0.02, 0.0), (0.0, 1.0, 0.13, 0.0), (0.1, 1.0, 0.17, 0.0), (0.18, 1.0, 0.09, 0.0), (0.45, 0.98, 0.09, 0.1), (0.75, 0.9, 0.07, 0.55), (0.93, 0.72, 0.05, 0.9), (1.0, 0.5, 0.02, 1.0)):
            z, tip = z0 + share * d, spine(z0 + share * d)[1] * (-way)
            idx.append(s.add([q + tip * (slant * low * (0.5 - 0.5 * v)) for q, (_, v) in zip(around(z, size, more), OVAL)]))
        for i, (a, b) in enumerate(zip(idx, idx[1:])):
            s.loft(*((a, b) if way > 0 else (b, a)), m["iron"], 1.2 if i in (0, 2) else 1.0)
        s.cap(idx[-1], m["iron"], back=way < 0)
    parts = [s.build()]
    p, t, up = spine(steer(3.45))
    for e in (-1, 1):                   # the eye the steering pin goes through
        parts += node(f"eye{e}", m, p + up * (e * 0.84), 0.92, up * e, t, wedge=False)
    return parts


def bound(name, m, first, turns, out=0.08, mat="light"):
    """Cord wound round the bar: so many turns from the first one back (in thirds of a unit along the bar, a turn of the rope texture)."""
    s = Shape(name)
    s.new(1.0).shift = (wk._rng.random(), 0.0)
    rings = []
    for i in range(2 * turns + 1):
        z = first / 3 - (2 * turns - i) / 6
        pts = around(z, 1.0, out if i % 2 else 0.35 * out)
        pts.append(pts[0])
        r, way = s.add(pts, 1.0 if i % 2 else 0.8), 0.0
        for k, q in enumerate(r):
            way += (pts[k] - pts[k - 1]).length if k else 0.0
            s.uv[q] = (way, z)
        rings.append(r)
    for a, b in zip(rings, rings[1:]):
        s.loft(a, b, m[mat], closed=False)
    s.cap(rings[0][:-1], m[mat], 0.8, back=True)
    s.cap(rings[-1][:-1], m[mat], 0.8)
    return [s.build()]


def hilt(m, z0, z1, turns):
    """The bar bound from z0 to z1 like a hilt, two pairs of leather laces wound against each other over the lacquer, behind a small guard plate."""
    s, n = Shape("hilt"), round(8 * turns)
    for way in (1, -1):
        for start in (0, 4):
            s.new(wk._rng.uniform(0.85, 1.1))
            pts = []
            for i in range(n + 1):
                z, k, over = z0 + (z1 - z0) * i / n, (start + way * i + (way < 0)) % 8, 0.02 if way > 0 else 0.1
                a, b = around(z)[k], around(z, 1.0, 1.0)[k]
                o = (b - a).normalized()
                pts.append((a + o * over, o))
            lace(s, m, pts, 0.38, 0.09, deep=0.05 if way > 0 else 0.13)
    for z in (z0, z1):
        ring = [(a + (b - a).normalized() * 0.09, (b - a).normalized()) for a, b in zip(around(z), around(z, 1.0, 1.0))]
        lace(s, m, ring + ring[:1], 0.42, 0.12, closed=True, deep=0.14)
    p, t, up = spine(z1 + 0.42)
    g = Shape("guardplate", Frame(p, t, up))
    g.new(1.0)
    slab(g, [(x, y) for x, y in disc_line(1.42, 16, 0.05)], -0.17, 0.17, m["iron"], cut=0.1)
    return [s.build(), g.build()]


#       across, up from the bar's middle: from the right foot over the ridge to the left one
TANK = [(-0.40, 0.70), (-0.86, 0.42), (-1.02, 0.62), (-1.05, 1.02), (-0.92, 1.50), (-0.62, 1.80), (-0.13, 1.90), (0.0, 1.82), (0.13, 1.90), (0.62, 1.80), (0.92, 1.50), (1.05, 1.02), (1.02, 0.62), (0.86, 0.42),
        (0.40, 0.70)]


def tank_at(z, u, v, more=0.0):
    """A point of the tank's section at z, more out: drawn in at both ends, slimmer between the knees."""
    t = (2.2 - z) / 3.85
    end = max(0.0, 1 - min(t, 0.8 * (1 - t)) * 6) ** 2
    p, _, up = spine(z)
    side, high = (1.85 - 0.95 * max(0.0, (t - 0.55) / 0.45)) * (1 - 0.18 * end * (t < 0.5)), (1 - 0.14 * t) * (1 - 0.18 * end)
    return p + X * (u * side + math.copysign(more, u) * (abs(u) > 0.2)) + up * (0.7 + (v - 0.7) * high + (more if v > 1.2 else 0.0))


def tank(m):
    """The tank: two halves of dark lacquered plate that lie on the bar like a pack on its beast and leave its sides free, laced to each other along their
    ridge, a strap before and behind that goes round the bar."""
    s = Shape("tank")
    s.new(1.0)
    zs = [2.2 - 3.85 * i / 10 for i in range(11)]
    idx = [s.add([tank_at(z, u, v) for u, v in TANK], 0.95) for z in zs]
    for a, b in zip(idx, idx[1:]):
        s.loft(b, a, m["paint"])
    s.cap(idx[0], m["paint"], 0.9, holes=[])
    s.cap(idx[-1], m["paint"], 0.9, back=True, holes=[])
    shell = solid(s.build())
    met = surface(shell)
    on = lambda x, z: met(V((x, 9, z)), -Y) or V((x, 3.5, z))  # noqa: E731
    c = Shape("tanklace")
    n = 7
    for way in (-1, 1):
        c.new(1.0)
        pts = []
        for i in range(n):
            z, side = 1.05 - 1.72 * i / (n - 1), way * (-1) ** i
            for f in (0.0, 0.5) if i < n - 1 else (0.0,):
                x, zz = side * 0.46 * (1 - 2 * f), z - 1.72 / (n - 1) * f
                pts.append((on(x, zz) + Y * (0.02 + (0.09 if f and way > 0 else 0.0)), (Y + X * (0.35 * x)).normalized()))
        lace(c, m, pts, 0.2, 0.09, mat=m["light"])
        for i in range(n):
            q = on(way * 0.52, 1.05 - 1.72 * i / (n - 1))
            c.stud(q + Y * 0.02, (Y + X * (0.3 * way)).normalized(), m["raw"], 0.15, n=5)
    parts = [shell, c.build()]
    for i, z in enumerate((1.5, -1.12)):
        p, t, up = spine(z)
        w0, h0 = thick(z)
        ring = [tank_at(z, u, v, 0.03) for u, v in TANK[2:-2]] + [p + X * (u * (w0 + 0.05)) + up * (v * (h0 + 0.05)) for u, v in ((1, 0.35), (1, -0.5), (0.5, -1), (-0.5, -1), (-1, -0.5), (-1, 0.35))]
        mid = p + up * 0.6
        outs = [(q - mid).normalized() for q in ring]
        parts += band(f"tankstrap{i}", m, ring, outs, 0.7, t, rivet=2 if i else 8)
    p, t, up = spine(0.55)
    parts += node("filler", m, tank_at(0.55, 0.78, 1.72), 0.52, (X * 0.9 + up).normalized(), t)
    return parts


#      z, half width, top over the bar's, droop at its sides
SEATS = [(SEAT[2] + z, w, top, droop) for z, w, top, droop in (
    (-2.76, 1.1, 0.7, 0.3), (-2.59, 1.38, 0.92, 0.46), (-2.14, 1.5, 0.74, 0.58), (-1.54, 1.52, 0.55, 0.62), (-0.84, 1.45, 0.46, 0.64), (-0.04, 1.28, 0.44, 0.62), (0.76, 1.05, 0.44, 0.56),
    (1.36, 0.95, 0.5, 0.5), (1.8, 0.86, 0.48, 0.45), (2.1, 0.7, 0.3, 0.35))]


def seat_line(z, more=0.0):
    """The seat's section at z, from its right edge over the top to its left one: points and the way they face."""
    a, b = next((p, q) for p, q in zip(SEATS, SEATS[1:]) if z <= q[0] + 1e-6)
    t = (z - a[0]) / (b[0] - a[0])
    w, top, droop = (u + (v - u) * t for u, v in zip(a[1:], b[1:]))
    p, _, up = spine(z)
    q = p + up * (thick(z)[1] - 0.02)
    line = [(-0.72, -droop - 0.1), (-0.98, -droop - 0.02), (-1.02, -droop + 0.16), (-0.9, top - 0.34), (-0.58, top - 0.1), (0, top), (0.58, top - 0.1), (0.9, top - 0.34), (1.02, -droop + 0.16), (0.98, -droop - 0.02), (0.72, -droop - 0.1)]
    outs = [(X * (u * w) + up * (v + 0.35)).normalized() for u, v in line]
    return [q + X * (u * w) + up * v + o * more for (u, v), o in zip(line, outs)], outs


def saddle(m):
    """A hide seat laid over the bar's hollow under two straps, a long hide flap hanging from it on either side between the rider's leg and the machine, behind
    it a low back of three boards laced to leather."""
    s = Shape("saddle")
    s.new(1.0)
    idx = [s.add(seat_line(z)[0]) for z, *_ in SEATS]
    for a, b in zip(idx, idx[1:]):
        s.loft(b, a, m["hide"], closed=True)
    s.cap(idx[0], m["hide"], back=True)
    s.cap(idx[-1], m["hide"])
    parts = [s.build()]
    for i, z in enumerate((SEAT[2] - 1.5, SEAT[2] + 0.7)):
        pts, outs = seat_line(z, 0.0)
        parts += band(f"girth{i}", m, pts[1:-1], outs[1:-1], 0.72, spine(z)[1], closed=False)
    for e in (-1, 1):                   # its lower edge round, a stitched border
        f = Shape(f"flap{e}")
        f.new(0.95)
        cols = []
        for z, drop in ((-2.05, 1.7), (-1.7, 2.7), (-0.95, 3.15), (-0.1, 3.2), (0.6, 2.8), (1.05, 1.9)):
            q, _ = seat_line(SEAT[2] + z)
            root = q[8 if e > 0 else 2]
            cols.append([V((e * (abs(root.x) - 0.1 + (1.62 - abs(root.x) + 0.1) * math.sin(1.5 * k / 4) + wk._rng.uniform(-0.03, 0.02)), root.y - drop * k / 4, SEAT[2] + z - 0.06 * k)) for k in range(5)])
        outer = [f.add([p + X * (e * 0.08) for p in c]) for c in cols]
        inner = [f.add([p - X * (e * 0.08) for p in c], 0.7) for c in cols]
        for rows, way in ((outer, e > 0), (inner, e < 0)):
            for a, b in zip(rows, rows[1:]):
                f.loft(*((b, a) if way else (a, b)), m["hide"], closed=False)
        rim = [c[0] for c in outer] + outer[-1][1:] + [c[-1] for c in outer[-2::-1]] + outer[0][-2:0:-1], [c[0] for c in inner] + inner[-1][1:] + [c[-1] for c in inner[-2::-1]] + inner[0][-2:0:-1]
        f.loft(*(rim if e > 0 else rim[::-1]), m["strap"], 1.1)
        parts.append(solid(f.build()))
    # The back, leaning, on two bars that grip the bar.
    parts += rest("seatback", m, spine(SEAT[2] - 2.99)[0] + Y * 0.72 + Z * 0.05, 1.6, 2.9, 0.3, "bone", pad=0.5)
    return parts


# --- what hangs from it ---------------------------------------------------------------------------------------------------------------------

PIVOT = V((0, -2.75, -3.9))


def frame(m):
    """The cradle the engine stands in: a gate of two down bars before it with a round forged loop a side to hang leather and boards on, two rails under it
    with two bearers across, the posts to the swing arm's pivot; the upper halves of its struts, the pegs, the stand."""
    parts = []
    top = spine(GATE)[0]
    parts += node("gatehead", m, top - Y * 0.86, 1.15, Y, Z, wedge=False)
    for e in (-1, 1):
        parts += flat(f"down{e}", m, curve([(e * 0.45, top.y - 0.75, GATE + 0.05), (e * 1.3, 0.55, GATE), (e * 1.62, -1.4, GATE - 0.02), (e * 1.6, -4.2, GATE - 0.1), (e * 1.3, -5.28, GATE - 0.75)], 3), 0.8, 0.46, across=(0, 0, 1))
        parts += flat(f"rail{e}", m, curve([(e * 1.25, -5.33, GATE - 0.5), (e * 1.2, -5.33, 2.0), (e * 1.2, -5.33, -1.6), (e * 1.3, -4.6, -3.2), (e * 1.36, PIVOT.y - 0.2, PIVOT.z)], 3), 0.42, 0.62)
        # The loop: out below the bar, down before the cylinders, back in to the rail.
        parts += rod(f"loop{e}", m, [(e * 0.9, 0.62, GATE), (e * 2.4, 0.3, GATE - 0.02), (e * 3.86, -0.5, GATE - 0.1), (e * 3.9, -3.6, GATE - 0.25), (e * 3.0, -4.95, GATE - 0.35), (e * 1.3, -5.1, GATE - 0.45)], 0.28, "frame", 7, 3)
        a = spine(SEAT[2] + 0.3)[0]
        parts += flat(f"post{e}", m, [(e * 0.88, a.y + 0.3, SEAT[2] + 0.55), (e * 1.05, -0.7, SEAT[2] + 0.4), (e * 1.3, PIVOT.y - 0.3, PIVOT.z)], 1.3, 0.5)
        parts += node(f"pivot{e}", m, (e * 1.46, PIVOT.y, PIVOT.z), 0.92, (e, 0, 0), (0, 1, 0.5 * e), wedge=False)
        parts += strut(f"strut{e}", m, *strut_eyes(e))
    parts += beam("strutbar", m, (-2.35, spine(-6.2)[0].y, -6.2), (2.35, spine(-6.2)[0].y, -6.2), 0.72, ends="flat")
    for i, z in enumerate((0.35, 2.75)):
        parts += beam(f"bearer{i}", m, (-2.0, -5.31, z), (2.0, -5.31, z), 0.62, up=(0, 0, 1))
    x, y, z = PEG
    for e in (-1, 1):
        parts += beam(f"peg{e}", m, (e * 1.5, y, z), (e * 3.45, y, z), 0.8)
        parts += [grip(f"pegcord{e}", dict(m, cord=m["light"]), (e * 1.85, y, z), (e * 3.2, y, z), 0.41, 4)[0]]
        parts += flat(f"pegstay{e}", m, [(e * 1.56, PIVOT.y - 0.1, PIVOT.z + 0.1), (e * 1.6, y, z)], 0.75, 0.34)
    parts += flat("stand", m, [(1.72, -5.5, 2.6), (1.76, -5.5, 0.0), (1.72, -5.5, -1.9)], 0.42, 0.3)           # folded back under the left rail
    return parts


def strut_eyes(e):
    """A rear strut's eyes: on the cross bar at the backbone and on the swing arm."""
    return V((e * 2.02, spine(-6.2)[0].y, -6.2)), V((e * 2.12, -2.62, -7.75))


def arm(m):
    """The swing arm with the rear axle, the shaft's bevel box and the struts' lower eyes, whose rods slide in the coils: a mesh of its own that Scabbard.cs turns
    down about PIVOT for the longer forks."""
    parts = []
    for e in (-1, 1):
        parts += flat(f"arm{e}", m, curve([(e * 1.42, PIVOT.y, PIVOT.z - 0.15), (e * 1.62, PIVOT.y + 0.1, -5.1), (e * 1.76, PIVOT.y + 0.1, -6.4), (e * 1.76, AXLE, REAR)], 3), [1.6, 1.6, 1.55, 1.5, 1.45, 1.4, 1.35, 1.3, 1.25, 1.2], 0.48)
        parts += node(f"axle{e}", m, (e * 2.05, AXLE, REAR), 0.86, (e, 0, 0), (0, 0.6, 1), wedge=False)
        top, foot = strut_eyes(e)
        s = Shape(f"strutfoot{e}", Frame(foot, top - foot, X))
        wk._turned(s, [(-0.4, 0.42), (0.2, 0.42), (0.3, 0.27), (1.5, 0.27)], m["frame"], 8)
        parts.append(s.build())
    parts += beam("axle", m, (-2.1, AXLE, REAR), (2.1, AXLE, REAR), 0.7, ends="none")
    s = Shape("bevel", Frame((-1.3, AXLE, REAR), -X, Y))
    s.new(1.0)
    wk._turned(s, [(0.0, 1.0), (0.1, 1.15), (0.62, 1.1), (0.75, 0.8)], m["iron"], 12)
    return parts + [s.build()]


def strut(name, m, top, foot):
    """A sprung strut's upper half: a thick coil between two cups, an eye at its top; its rod is the swing arm's."""
    d = (foot - top).length
    s = Shape(name, Frame(top, foot - top, X))
    s.new(1.0)
    wk._turned(s, [(-0.42, 0.34), (-0.36, 0.5), (0.4, 0.5), (0.5, 0.28), (0.8, 0.28)], m["frame"], 8)
    profile, n = [(0.55, 0.36), (0.62, 0.5)], 6
    a, b = 0.72, d - 0.65
    for i in range(n):
        w = a + (b - a) * i / n
        step = (b - a) / n
        profile += [(w, 0.36), (w + 0.25 * step, 0.5), (w + 0.6 * step, 0.5), (w + 0.85 * step, 0.36)]
    profile += [(b, 0.36), (b + 0.06, 0.52), (b + 0.3, 0.52), (b + 0.4, 0.3)]
    wk._turned(s, profile, m["iron"], 8)
    return [s.build()]


def gears(m):
    """The gearbox between the posts, that the engine is bolted to: a mesh of its own, for the longest engine has its place."""
    s = Shape("gears", Frame((-1.2, -3.05, -3.05), X, Y))
    s.new(1.0)
    wk._turned(s, [(0.0, 0.95), (0.12, 1.15), (2.28, 1.15), (2.4, 0.95)], [m["iron"], m["raw"], m["iron"]], 12)
    return [s.build()] + beam("gearshaft", m, (0, -3.05, -2.2), (0, -3.05, -1.5), 1.5, ends="none", mat="iron")


def machinery(m):
    """What belongs to the chassis: under the engine's tail a collector for whatever exhausts it has, from it a short pipe a side, bound with cord, to a
    silencer of lames."""
    x, y, z = PIPE_END
    parts = rod("collector", m, [(-2.35, -4.74, -2.62), (2.35, -4.74, -2.62)], 0.4, "iron", 8, 1)
    for e in (-1, 1):
        parts += rod(f"pipe{e}", m, [(e * 2.56, -4.76, -1.3), (e * 2.52, -4.76, -2.2), (e * x, y - 0.12, -3.4), (e * x, y, z + 2.6)], 0.3, "raw", 8, 3)
        parts += node(f"flange{e}", m, (e * 2.56, -4.76, -1.3), 0.38, Z, Y, wedge=False)
        parts += [grip(f"wrap{e}", dict(m, cord=m["light"]), (e * x, y - 0.12, -3.4), (e * x, y, z + 2.75), 0.41, 3)[0]]
        s = Shape(f"silencer{e}", Frame((e * x, y, z + 2.75), (0, 0.02, -1), Y))
        s.new(1.0)
        rings = [wk._circle(9, 0.56, w) for w in (0.0, 0.8, 1.6, 2.3)]
        wk._lames(s, m, rings, "lame", 1, closed=True, thick=0.16, lift=0.14, over=0.18, outs=[[V((p.x, p.y, 0)).normalized() for p in r] for r in rings])
        wk._turned(s, [(-0.3, 0.34), (0.0, 0.62), (2.4, 0.5)], m["frame"], 9)
        ring = lambda q, w: s.add([(a, b, w - 0.55 * b) for a, b in wk._round(9, q)])  # noqa: E731
        r = [ring(0.4, 2.2), ring(0.4, 2.8), ring(0.28, 2.8), ring(0.26, 2.3)]
        for a, b, mat in zip(r, r[1:], ("frame", "raw", "hole")):
            s.loft(a, b, m[mat])
        s.cap(r[-1], m["hole"], 0.6)
        parts.append(s.build())
    return parts


def leathers(m):
    """A stitched hide apron on either loop, before the rider's shins, hung by two straps from its upper bar."""
    parts = []
    for e in (-1, 1):
        s = Shape(f"apron{e}")
        s.new(0.95)
        cols = []
        for x, drop in ((1.35, 2.5), (1.95, 2.9), (2.6, 3.0), (3.2, 2.8), (3.66, 2.3)):
            head = 0.62 - 0.36 * (x - 0.9) - 0.09 * max(0.0, x - 2.4) ** 2
            cols.append([V((e * (x + 0.03 * k), head - 0.42 - drop * k / 4, GATE + 0.12 - 0.05 * k + 0.12 * math.sin(2.2 * x + k))) for k in range(5)])
        front = [s.add([p + Z * 0.08 for p in c]) for c in cols]
        back = [s.add([p - Z * 0.08 for p in c], 0.7) for c in cols]
        for a, b in zip(front, front[1:]):
            s.loft(a, b, m["hide"], closed=False)
        for a, b in zip(back, back[1:]):
            s.loft(b, a, m["hide"], closed=False)
        rim = [[c[0] for c in f] + f[-1][1:] + [c[-1] for c in f[-2::-1]] + f[0][-2:0:-1] for f in (front, back)]
        s.loft(*rim, m["strap"], 1.1)
        parts.append(solid(s.build()))
        for i in (1, 3):
            c = cols[i]
            q = c[0] + Y * 0.42
            pts = [c[1] + Z * 0.13, c[0] + Z * 0.13, q + Z * 0.33 + Y * 0.12, q + Y * 0.36, q - Z * 0.33 + Y * 0.1, c[0] - Z * 0.13]
            outs = [Z, Z, (Z + Y * 0.4).normalized(), Y, (-Z + Y * 0.4).normalized(), -Z]
            parts += band(f"hanger{e}{i}", m, pts, outs, 0.5, X, closed=False)
    return parts


def body(m):
    parts = bar(m) + bound("neckcord", m, 17, 3) + hilt(m, -12.05, -9.72, 2.5) + tank(m) + saddle(m) + frame(m) + machinery(m) + leathers(m)
    a = (101, 126, 150)
    parts += shoulder("rearguard", m, (0, AXLE, REAR), a, (1.7, 1.85, 1.9), [clear(q) + 0.22 for q in a], 4.0, NARROW, columns=(0.23, 0.69), cord=m["light"], skins={1: "bone"}, wide=0.2, thick_=0.26, lift=0.18, knots=True)
    for e in (-1, 1):                   # held from the struts' upper eyes, for the axle goes up and down
        parts += flat(f"rearstay{e}", m, [(e * 2.2, spine(-6.2)[0].y - 0.1, -6.5), V((e * 1.95, AXLE, REAR)) + ray(116) * (clear(116) - 0.05), V((e * 1.86, AXLE, REAR)) + ray(134) * (clear(134) - 0.25)], 0.6, 0.28)
    return parts


# --- what turns with the fork -----------------------------------------------------------------------------------------------------------------

def shoulders(y):
    """How far out the fork's legs stand at the height y: wider over the wheel, which stays upright when the raked fork turns."""
    t = min(1.0, max(0.0, (y - AXLE) / 4.6))
    return 2.45 + 0.42 * t


def fork(m):
    """In place: two thick blades between two yokes on the steering pin, that reach down into the sleeves of the lower legs; two long arms back to cord-bound
    grips, the lamp."""
    parts = []
    up = V((0, 1, -RAKE)).normalized()
    for e in (-1, 1):
        ys = (-2.5, -1.2, 0.6, 2.4, 3.9, 5.05)
        parts += flat(f"leg{e}", m, curve([(e * shoulders(y), y, leg(y)) for y in ys], 2), [1.2, 1.3] + [1.35] * 6 + [1.4, 1.3, 1.2], 0.66)
    for name, y, half, t in (("lowyoke", 2.35, 3.4, 0.6), ("topyoke", 4.72, 3.35, 0.6)):
        s = Shape(name, Frame((0, y, steer(y) + 0.28), up, Z))
        s.new(1.0)
        nose = 2.3 if name == "lowyoke" else 1.2         # the lower one carries the lamp
        slab(s, [(-half, -0.5), (-half + 0.45, -0.95), (half - 0.45, -0.95), (half, -0.5), (half, 0.55), (half - 0.5, 1.02), (0.6, nose), (-0.6, nose), (-half + 0.5, 1.02), (-half, 0.55)], -t / 2, t / 2, m["iron"])
        parts.append(s.build())
    s = Shape("pin", Frame((0, 2.05, steer(2.05)), up, Z))
    wk._turned(s, [(0.0, 0.5), (0.25, 0.68), (0.3, 0.42), (3.12, 0.42), (3.17, 0.8), (3.42, 0.72)], m["raw"], 8)
    parts.append(s.build())
    # The bars: an arm a side from the yoke's end back round the rider's hand, the grip turned in.
    x, y, z = GRIP
    for e in (-1, 1):
        parts += rod(f"bars{e}", m, [(e * v[0], v[1], v[2]) for v in ((2.45, 4.75, leg(4.75) + 0.1), (2.6, 5.3, leg(5.3) - 0.1), (3.35, 5.3, 4.6), (3.5, y + 0.02, z + 0.02), (x - 0.95, y, z))], 0.3, "frame", 7, 3)
        parts += [grip(f"grip{e}", dict(m, cord=m["light"]), (e * (x - 0.8), y, z), (e * (x + 0.8), y, z), 0.38, 6)[0]]
        parts += node(f"gripend{e}", m, (e * (x - 0.98), y, z), 0.5, (e, 0, 0), Y, wedge=False)
    parts += lamp("lamp", m, LAMP, (0, -0.1, 1), 2.25, 0.5, (0, -1, -0.1), m["bone"])
    return parts


def legs(m):
    """The fork's lower legs, in place: an iron sleeve a side with a leather gaiter over its mouth, the hubs and the axle. A mesh of its own, which turns with
    the fork and which Scabbard.cs sets lower for the longer forks."""
    parts = []
    for e in (-1, 1):
        low = [(e * shoulders(y), y, leg(y)) for y in (AXLE + 0.1, -2.0, -0.55)]
        parts += flat(f"sleeve{e}", m, low, [1.5, 1.75, 1.7], 0.95, mat="iron", rim="raw")
        parts += gaiter(f"gaiter{e}", m, V((e * shoulders(-0.5), -0.5, leg(-0.5))), V((e * shoulders(1.35), 1.35, leg(1.35))))
        parts += node(f"hub{e}", m, (e * 2.98, AXLE, FRONT), 0.86, (e, 0, 0), V((0, 1, -RAKE)).normalized(), wedge=False)
        s = Shape(f"drum{e}", Frame((e * 0.75, AXLE, FRONT), (e, 0, 0), Y))
        wk._turned(s, [(0.0, 0.85), (0.1, 1.0), (0.85, 1.0), (1.0, 0.7), (1.15, 0.6)], m["iron"], 10)
        parts.append(s.build())
    return parts + beam("frontaxle", m, (-3.1, AXLE, FRONT), (3.1, AXLE, FRONT), 0.7, ends="none")


def guard(m):
    """The front wheel's guard and its stays: two bone lames, laced. A mesh of its own that turns upright as the tyre does, not leaning as the fork: so it
    can lie close to the one between the legs of the other."""
    a = (91, 66, 41)
    parts = shoulder("frontguard", m, (0, AXLE, FRONT), a, (1.6, 1.68, 1.68), [clear(q) + 0.22 for q in a], 4.0, NARROW, mat=m["bone"], columns=(0.23, 0.69), wide=0.2, thick_=0.26, lift=0.18, knots=True)
    for e in (-1, 1):
        for q in (54, 82):
            parts += flat(f"frontstay{e}{q}", m, [(e * 1.52, AXLE + 0.1, FRONT + (0.35 if q < 60 else 0.05)), V((e * 1.52, AXLE, FRONT)) + ray(q) * (clear(q) - 0.5)], 0.5, 0.18)
    return parts


def gaiter(name, m, a, b):
    """Leather bellows over a leg from a to b."""
    d = (b - a)
    s = Shape(name, Frame(a, d, Z))
    s.new(1.0)
    n, rings = 5, []
    for i in range(2 * n + 1):
        k, w = 1.0 if i % 2 else 0.84, d.length * i / (2 * n)
        rings.append(s.add([(0.56 * k * u, 0.86 * k * v, w) for u, v in wk._round(10)], 1.0 if i % 2 else 0.7))
    s.cap(rings[0], m["strap"], back=True)
    for p, q in zip(rings, rings[1:]):
        s.loft(p, q, m["strap"], 1.25)
    s.cap(rings[-1], m["strap"])
    return [solid(s.build())]


def tyre(m, z):
    """A stock tyre, for the window's picture alone: the game draws build_tyres.py's."""
    s, w = Shape(f"tyre{z}", Frame((0, AXLE, z), X)), WIDE / 2
    wk._turned(s, [(-w, 2.2), (-w, 0.9 * RADIUS), (-0.7 * w, RADIUS), (0.7 * w, RADIUS), (w, 0.9 * RADIUS), (w, 2.2)], m["rubber"], 24)
    return s.build()


def main():
    reset()
    m = materials()
    used, made = [], {}

    def write(name, parts, low=-6.5, high=2.0):
        nonlocal used
        used += finish(name, parts, f"{OUT}/meshes/madbeep_scabbard_{name}.mesh", PREFIX, low, high)
        made[name] = bpy.data.objects[name]
        print(f"SCABBARD: {name}: {sum(len(p.vertices) - 2 for p in made[name].data.polygons)} triangles")

    def hide(*names):
        for n in names:                  # drawn at other times: throws no shade on what follows
            made[n].hide_render = True
    seed(5)
    write("body", body(m))
    write("gears", gears(m))
    write("arm", arm(m))
    seed(6)
    write("legs", legs(m))
    write("fork", fork(m))
    seed(4)
    write("guard", guard(m))
    scabbard_parts.make(m, write, hide)
    write_tiled_materials(f"{OUT}/materials/madbeep_scabbard.material", PREFIX, used, OUT)
    if PICTURE:                         # with its stock engine where Scabbard.cs has it
        engine = []
        ek.build(ek.Place(engine.append, ek.materials(), (0, BASE, 2.4)), "flattwin")
        picture([made[n] for n in ("body", "gears", "arm", "legs", "fork", "guard")] + [join("engine", engine)], PICTURE, [tyre(m, FRONT), tyre(m, REAR)])


if __name__ == "__main__":
    main()
