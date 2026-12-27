"""Builds the Nodder of the drillers (Blender, headless) and writes its meshes: a well's pump on wheels. Two deep lattice girders carry everything: two
seats in the open between them behind the front axle, a trestle of rolled beams that straddles the engine, and rocking on it a walking beam that reaches
forward over the riders and hangs its curved head before them, its hook and the pump's rod under it; behind the engine the gear case and the cranks. On
the right one pale tank, whose line runs over the twin wheels to the flare; behind, a free bed of gratings.
The parts are rigkit's (the drillers' kit); the pump is made in nodder_pump.py, what the bed takes and the armour in nodder_kits.py, the measures of all are
nodder_plan.py's.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/build_nodder.py -- art/textures mod [--picture <png>] [--icons mod/icons]

Writes madbeep_nodder_body.mesh; _axles.mesh, _axles_lifted.mesh and _axles_long.mesh (the three suspensions at the wheels' rest height); the pump's moving parts
_beam.mesh, _cranks.mesh, _rods.mesh and _bridle.mesh; the bed's kits _seats.mesh, _cargo.mesh and _turret.mesh; _armour_scrap.mesh, _armour_plates.mesh and
_armour_skirts.mesh; and madbeep_nodder_body.material.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import enginekit as ek  # noqa: E402
import nodder_kits as kits  # noqa: E402
import nodder_pump as well  # noqa: E402
import rigkit as wk  # noqa: E402
from blendkit import PICTURE, join, picture, reset, suspension_frame, write_tiled_materials  # noqa: E402
from build_poses import wheel  # noqa: E402
from rigkit import *  # noqa: E402,F403
from nodder_plan import *  # noqa: E402,F403


# --- the frame --------------------------------------------------------------------------------------------------------------------------------

def tee(x, m, c, k, stations):
    """A girder's chord through stations (y, z) at x c: a heavy tee iron, its stem towards the girder's middle (k: 1 the upper one, -1 the lower)."""
    t, th, web, stem = CHORD
    shape = [(-t / 2, 0), (t / 2, 0), (t / 2, -th), (web, -th), (web, -stem), (-web, -stem), (-web, -th), (-t / 2, -th)]
    x.loft([[V((c + u, y + v * k, z)) for u, v in shape] for y, z in stations], m["frame"], tones=[wk._off(0.09) for _ in stations], points=[1.0, 1.0, 1.25, 0.8, 1.0, 1.0, 0.8, 1.25])


def side(m, s):
    """One of the two girders that carry everything: two heavy tee irons, the lower one rising behind the axle, a post at both ends of each open bay, and in the
    others one big X of broad flat bars, a bolt at each end and one where they cross. Under the axles the lower one is open: the suspension brings what closes it.
    s: 1 the left one, -1 the right one, where one bar is a length of pipe."""
    x, c, w = Mould(f"girder{s}"), s * GIRDER_X, X * s
    _, th, web, _ = CHORD
    tee(x, m, c, 1, [(TOP, z) for z in NODES])
    tee(x, m, c, -1, [(LOW + RISE, NODES[0]), (LOW, NODES[1]), (LOW, NODES[1] + STUB)])
    tee(x, m, c, -1, [(LOW, NODES[2] - STUB), *((LOW, z) for z in NODES[3:6]), (LOW, NODES[6] + STUB)])
    tee(x, m, c, -1, [(LOW, NODES[7] - STUB), (LOW, NODES[7])])
    lo, hi, tail = LOW + th, TOP - th, LOW + th + RISE
    for i in (0, 1, 2, 5, 6, 7):                                                 # the posts
        z = NODES[i] + (0.55 if i == 0 else -0.55 if i == 7 else 0.0)
        x.bar((c, (lo if i else tail - 0.2) - 0.05, z), (c, hi + 0.05, z), 1.2, 1.2, m["frame"], "+z", (False, False), tones=[1.05, 1.15])
    bar, thick = 1.15, 0.3
    for i in range(7):
        z0, z1, mid = NODES[i], NODES[i + 1], (NODES[i] + NODES[i + 1]) / 2
        if i in (1, 5, 6):                                                       # an axle goes through, or a rider: a knee in each upper corner
            for z, k in ((z0, 1), (z1, -1)):
                plate(x, m["frame"], [V((c, hi, z)) + w * (web + 0.36), V((c, hi, z + k * 2.0)) + w * (web + 0.36), V((c, hi - 0.7, z + k * 2.0)) + w * (web + 0.36), V((c, hi - 2.0, z + k * 0.75)) + w * (web + 0.36), V((c, hi - 2.0, z)) + w * (web + 0.36)],
                      w, 0.2, [V((c, hi - 0.55, z + k * 0.65)) + w * (web + 0.36)], 0.0, 1.15, m["raw"], 0.3)
            continue
        for j, k in ((0, 0), (1, 1)):                                            # both bars on the outside, one over the other
            p, q = V((c, (lo if i else tail) + 0.45 if j == 0 else hi - 0.45, z0 + 0.35)), V((c, hi - 0.45 if j == 0 else lo + 0.45, z1 - 0.35))
            o = w * (web + thick * k)
            if s < 0 and i == 2 and j == 0:
                x.pipe([p + o + w * 0.45, q + o + w * 0.45], 0.5, m["lead"], 8, tones=[0.95, 1.05])
                continue
            bow = (Y * 0.6 - Z * 0.4 + w * 0.5) * 0.45 if (s, i, j) == (1, 4, 1) else None                  # and one got a knock
            wk._flat(x, p, q, w, bar, thick, web + thick * k, m["frame"], 1.25 if k else 1.05, bow, (True, True))
            d = (q - p).normalized()
            for e, f in ((p, d), (q, -d)):
                nut(x, e + f * 0.62 + w * (web + thick * (k + 1)), w, m["raw"], 0.42, 0.28)
        if not (s < 0 and i == 2):
            share = 0.5 if i else (hi - tail - 0.9) / (2 * hi - tail - lo - 1.8)                               # where they cross
            x.bolt(V((c, hi - 0.45 + (lo - hi + 0.9) * share, z0 + 0.35 + (z1 - z0 - 0.7) * share)) + w * (web + 2 * thick), w, m["raw"], 0.5, 0.34)
    return [x.done()]


def frame(m):
    """The girders and what lies across them: the beams of the trestle, those under the engine, the seats and the feet."""
    parts = side(m, 1) + side(m, -1)
    x = Mould("across")
    y = (TOP + FOOT_Y) / 2 - 0.03
    for z, node in zip(FOOT_Z, (NODES[5], NODES[3])):                            # the trestle's: out to its left feet, and on the right under the tank's bearer
        ibeam(x, m["frame"], (-11.4, y, z), (PUMP_X + FOOT_X + 1.3, y, z), Y, 1.9, FOOT_Y - TOP + 0.06, tone=1.12)
        for a, b in ((8.9, 0.0), (-9.9, -1.05)):                                 # what stands outside the girders is propped from their nearest joints
            s = math.copysign(1, a)
            x.bar((a, TOP + b, z), (s * (GIRDER_X + 0.75), LOW + 0.55, node), 0.95, 0.8, m["frame"], "+z", (False, False), tones=[1.15, 1.0])
            x.box(Frame((s * (GIRDER_X + 0.4), LOW + 0.3, node), "+y", "+z"), 1.7, 1.6, 0.36, m["frame"], 0.0, tone=1.15)
        for s in (-1, 1):
            nut(x, (s * GIRDER_X + s * 0.45, TOP + 0.3, z + 0.6), "+y", m["raw"], 0.28, 0.22)
    ibeam(x, m["frame"], (-10.3, TOP - 0.55, FOOT_Z[1] - 0.9), (-10.3, TOP - 0.55, FOOT_Z[0] + 0.9), Y, 1.7, 1.1, tone=1.12)
    for u in (-1.15, 1.15):                                                      # two bearers for whichever engine it gets, hung between the trestle's beams
        ibeam(x, m["frame"], (ENGINE.x + u, ENGINE.y - 0.5, FOOT_Z[1] - 0.7), (ENGINE.x + u, ENGINE.y - 0.5, FOOT_Z[0] + 0.7), Y, 1.0, 1.0, f=0.26, e=0.18, tone=1.2)
        for z in FOOT_Z:
            for v in (-0.62, 0.62):
                x.box(Frame((ENGINE.x + u + v, TOP + 0.05, z), (math.copysign(1, v), 0, 0), "+y"), 1.2, 2.9, 0.16, m["frame"], 0.0, tone=1.1)
    ibeam(x, m["frame"], (-GIRDER_X, TOP - 0.6, FRONT[1]), (GIRDER_X, TOP - 0.6, FRONT[1]), Y, 1.7, 0.9, tone=1.1)          # the front spring's middle is clamped under this
    for z, h in ((SEAT_Z - 0.5, 1.0), (SEAT_Z + 4.2, 1.0)):                       # the seats lie on these
        ibeam(x, m["frame"], (-GIRDER_X, SEAT_Y + 2.7 - h / 2, z), (GIRDER_X, SEAT_Y + 2.7 - h / 2, z), Y, 0.9, h, f=0.22, e=0.16)
    for z in (SEAT_Z + 6.6, SEAT_Z + 9.1):                                       # and the feet's gratings on these
        x.box(Frame((0, FLOOR - 1.02, z), "-y", "+z"), 2 * GIRDER_X, 0.8, 0.22, m["frame"], 0.0, tone=1.1)
    parts.append(x.done())
    return parts


def nose(m):
    """The front sill, a heavy channel with slots burnt through it, and what the crew has there for a bumper: a drill pipe lying in two forged hooks."""
    x, z, y0, y1, half = Mould("sill"), Z1 + 0.05, LOW + 0.35, LOW + 4.1, 6.85
    for y, k in ((y0, 1), (y1, -1)):                                             # its flanges look back
        x.box(Frame((0, y, z - 0.4), (0, -k, 0), "+z"), 2 * half, 1.45, 0.42, m["frame"], 0.0, z=-0.42, tone=1.05)
    n, mid, high = 4, (y0 + y1) / 2, y1 - y0
    wide = 2 * half / n
    for i in range(n):
        c = -half + wide * (i + 0.5)
        hole, cell = [(u, v + 0.75) for u, v in rrect(wide - 1.4, 1.35, 0.62, 2)], []
        for j, (u, v) in enumerate(hole):
            su, sv = math.copysign(wide / 2, u), math.copysign(high / 2, v - 0.75)
            cell.append((su, sv) if j % 3 == 1 else (su, v) if (j % 3 == 0) == (j // 3 in (0, 2)) else (u, sv))
        for w, o in ((0.42, 1), (0.0, -1)):
            x.new()
            for j in range(12):
                a, b, d, e = hole[j], hole[(j + 1) % 12], cell[(j + 1) % 12], cell[j]
                x.face([V((c + p[0], mid + p[1], z + w)) for p in (a, b, d, e)], m["frame"], None, [1.3, 1.3, 1.0, 1.0], Z * o)
        for j in range(12):
            a, b = hole[j], hole[(j + 1) % 12]
            x.face([V((c + p[0], mid + p[1], z + w)) for p, w in ((a, 0.0), (b, 0.0), (b, 0.42), (a, 0.42))], m["frame"], None, 1.3, V((-(a[0] + b[0]), 1.5 - a[1] - b[1], 0)))
    for s in (-1, 1):
        x.box(Frame((s * half, mid, z + 0.21), X * s, "+y"), 0.5, high + 0.08, 0.16, m["frame"], 0.0, z=-0.1, tone=1.3)
        for v in (-0.9, 0.9):                                                    # it is bolted on the girders' end posts
            nut(x, (s * GIRDER_X, mid + v * 1.25, z + 0.42), "+z", m["raw"], 0.36, 0.26)
    parts = [x.done()]
    x, r, c = Mould("drillpipe"), 0.74, V((0, -3.05, Z1 + 1.95))
    x.turned(c - X * 6.6, X, [(0, r), (4.2, r), (9.0, r), (13.2, r)], m["lead"], 10, (False, False), tones=[0.8, 1.0, 0.9, 0.8])
    x.turned(c - X * 9.3, X, [(0, 0.62), (0.05, 0.86), (0.35, 1.2), (2.2, 1.2), (2.75, r)], m["flange"], 10, (True, False), tones=[0.6, 1.0, 1.35, 1.1, 0.85], caps_tone=(0.35, 1))           # its joints, a box and a pin
    x.turned(c + X * 6.55, X, [(0, r), (0.55, 1.16), (2.3, 1.16), (2.3, 0.8), (3.1, 0.62)], m["flange"], 10, (False, True), tones=[0.85, 1.1, 1.3, 1.5, 1.6], caps_tone=(1, 0.5))
    for e in (0.55, 1.05, 1.55):                                                 # where the tongs bit
        x.turned(c - X * (9.3 - e), X, [(-0.09, 1.25), (0.09, 1.25)], m["raw"], 10, (False, False), tones=[1.2, 1.2])
    parts.append(x.done())
    x = Mould("crooks")
    for s in (-1, 1):
        o = c + X * s * 5.95
        turn = [math.radians(a) for a in (205, 230, 255, 280, 305, 330, 355, 378, 392)]
        path = [V((o.x, y0 + 0.75, z + 0.3)), V((o.x, y0 + 0.62, z + 0.75))] + [o + V((0, math.sin(a), math.cos(a))) * (r + 0.42 + (0.18 if i == len(turn) - 1 else 0)) for i, a in enumerate(turn)]
        width = [1.7, 1.45] + [1.15] * 7 + [1.0, 0.7]
        rings = []
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            k, h = d.cross(X).normalized(), (0.36 if i < len(path) - 1 else 0.2)
            rings.append([p + X * u * width[i] / 2 + k * v * h for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        x.loft(rings, m["iron"], points=[1.3, 1.3, 1.25, 1.25], tones=[1.1] * len(rings))
        x.box(Frame((o.x, y0 + 0.95, z + 0.4), "+z", "+y"), 2.1, 1.5, 0.3, m["iron"], 0.1, tone=1.2)
        for u in (-0.7, 0.7):
            nut(x, (o.x + u, y0 + 1.35, z + 0.7), "+z", m["raw"], 0.28, 0.2)
        keep = [o + V((0, math.sin(a), math.cos(a))) * (r + 0.1) for a in (math.radians(b) for b in (24, 50, 78, 106, 134, 160))] + [V((o.x, y1 + 0.05, z + 0.2))]       # a strap over it, so that it stays there
        x.loft([[p + X * u * 0.42 + (V((0, 0.13, 0)) if i == len(keep) - 1 else (p - o).normalized() * 0.13) * v for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for i, p in enumerate(keep)], m["flange"], points=[0.8, 0.8, 1.3, 1.3])
    parts.append(x.done())
    return parts


# --- the riders' place --------------------------------------------------------------------------------------------------------------------------

def riders(m):
    """The open place between the girders: two seats, the grating for the feet, the bar over the feet that carries the wheel's column and the lamp, a step on each side."""
    parts = []
    for i, s in enumerate((-1, 1)):
        parts += seat(f"seat{i}", m, (s * SEAT_X, SEAT_Y, SEAT_Z), SEAT_Y + 2.7, 4.6, height=5.6)
        parts += grating(f"feet{i}", m, min(0.05 * s, 5.1 * s), max(0.05 * s, 5.1 * s), SEAT_Z + 6.0, SEAT_Z + 9.35, FLOOR, under=False)
    z, y = SEAT_Z + 9.6, 1.0
    x = Mould("bar")
    x.pipe([(-GIRDER_X, TOP, z), (-GIRDER_X, y, z), (GIRDER_X, y, z), (GIRDER_X, TOP, z)], 0.52, m["lead"], 8, 1.3, 3, tones=[1.0, 1.0])
    for s in (-1, 1):
        x.turned((s * GIRDER_X, TOP - 0.02, z), "+y", [(0, 0.98), (0.35, 0.98), (0.45, 0.7)], m["flange"], 8, tones=[0.8, 1.2, 1.1])
    parts += helm("helm", m, (-SEAT_X, SEAT_Y, SEAT_Z), z)
    hub, way, _ = wheel((-SEAT_X, SEAT_Y, SEAT_Z), 2.0)
    nut(x, V(hub) - V(way) * ((z - hub[2]) / -way[2]), -V(way), m["raw"], 0.62, 0.3)        # its column is screwed down under the bar
    parts.append(x.done())
    parts += lever("gear", m, (0, SEAT_Y + 2.7, SEAT_Z + 4.2), (0.0, 5.0, -0.8))
    x = Mould("steps")
    for s in (-1, 1):
        x.pipe([(s * 6.0, -1.5, 13.0), (s * 8.0, -3.6, 13.0), (s * 8.0, -3.6, 16.0), (s * 6.0, -1.5, 16.0)], 0.36, m["lead"], 6, 0.6, 1, tones=[1.1, 1.1])
    parts.append(x.done())
    parts += lamp("lamp", m, (GIRDER_X - 0.6, y + 2.0, z + 0.4), "+z", None, 0.85)
    return parts


def cooler(m):
    """The engine's radiator between the seats and the engine: a core in an iron frame, its header with the filler on top."""
    x, z = Mould("cooler"), FOOT_Z[0] - 0.15
    x0, x1, y0, y1 = PUMP_X - 3.4, PUMP_X + 3.4, FOOT_Y, FOOT_Y + 4.5
    c = V((PUMP_X, (y0 + y1) / 2, z))
    x.box(Frame(c - Z * 0.3, "+z"), x1 - x0 - 0.5, y1 - y0 - 0.4, 0.6, m["iron"], 0.0, tone=0.75)
    n = 11
    for i in range(n):                                                           # its tubes, before and behind
        u = x0 + 0.5 + (x1 - x0 - 1.0) * i / (n - 1)
        x.box(Frame((u, c.y, z - 0.42), "+z"), 0.26, y1 - y0 - 0.5, 0.84, m["raw"], 0.0, tone=0.95)
    for u in (x0, x1):
        x.box(Frame((u, c.y + 0.1, z - 0.55), "+z"), 0.55, y1 - y0 + 0.2, 1.1, m["frame"], 0.12, tone=1.25)
    x.turned((x0 - 0.1, y1 + 0.25, z), X, [(0, 0.5), (0.12, 0.72), (x1 - x0 + 0.08, 0.72), (x1 - x0 + 0.2, 0.5)], m["lead"], 10, tones=[1.0, 1.05, 1.1, 1.0])
    x.turned((PUMP_X + 2.1, y1 + 0.85, z), "+y", [(0, 0.42), (0.3, 0.42), (0.3, 0.6), (0.6, 0.6), (0.7, 0.4)], m["flange"], 8, (False, True), tones=[0.8, 0.9, 1.1, 1.3, 1.2])
    return [x.done()]


# --- the tank and its line ----------------------------------------------------------------------------------------------------------------------

def vessel_(m):
    """The upright tank: the kit's wall, its own hoop and lid held by dogs, and the two straps that hold it down on the bearer outside the girder."""
    c, r, h = TANK, TANK_R, TANK_H
    parts = tank("tank", m, c, r, h, lid="flat", hoops=0, runs=5, hatch=(-0.75, 0, 0.66), glass=None, vent=False)
    x, top = Mould("lid"), c + Y * (h + 0.4)
    ex, ey, _ = wk._axes(Y)
    lock = V((-0.15, 0, 0.99))                                                   # the hoop's, clear of the manhole and the line
    wk._hoop(x, m, c, Y, 3.2, r, 16, lug=math.atan2(lock.dot(ey), lock.dot(ex)))
    x.turned(top, "+y", [(0, r + 0.72), (0.5, r + 0.72), (0.62, r + 0.5), (0.95, r * 0.86), (1.25, r * 0.55), (1.38, r * 0.2)], m["paint"], 16, (True, True), tones=[0.75, 1.15, 1.0, 0.92, 0.85, 0.7], place=(0.3, 0.12))
    for i in range(6):                                                           # the dogs
        a = math.tau * (i + 0.5) / 6
        o = V((math.cos(a), 0, math.sin(a)))
        x.box(Frame(top + o * (r + 0.2) + Y * 0.55, "+y", o), 0.9, 1.5, 0.34, m["frame"], 0.0, tone=1.15)
        x.turned(top + o * (r + 0.88) - Y * 1.1, "+y", [(0, 0.26), (1.75, 0.26)], m["raw"], 5, (False, False), tones=[0.9, 1.1])
        nut(x, top + o * (r + 0.88) + Y * 0.85, "+y", m["raw"], 0.46, 0.36)
        x.box(Frame(top + o * (r - 0.1) - Y * 1.15, o, "+y"), 0.95, 0.6, 1.35, m["frame"], 0.0, tone=1.1)
    f = V((-0.72, 0, 0.69))                                                      # the filler, on the side one gets to
    g = top + f * r * 0.55 + Y * 0.95
    x.turned(g, "+y", [(-0.3, 1.0), (0.45, 1.0), (0.45, 1.22), (0.8, 1.22), (0.95, 0.95)], m["accent"], 10, (False, True), tones=[0.6, 0.8, 1.15, 1.25, 1.1])
    x.bar(g + Y * 1.1 - Z * 1.1, g + Y * 1.1 + Z * 1.1, 0.34, 0.34, m["raw"], tones=[1.2, 1.2])
    e = top - f * r * 0.42 + Y * 0.9                                              # and the eye to lift it off by
    x.pipe([e - X * 0.6, e - X * 0.6 + Y * 1.0, e + X * 0.6 + Y * 1.0, e + X * 0.6], 0.17, m["raw"], 6, 0.5, 2, tones=[1.0, 1.2])
    parts.append(x.done())
    x = Mould("straps")
    for z in (-2.05, 2.05):                                                      # two flat straps over the shoulder of the foot, down on the bearer
        a = math.asin(z / r)
        o = V((-math.cos(a), 0, math.sin(a)))
        along = V((o.z, 0, -o.x))
        w = [(h * 0.5 + 0.7, r + 0.05), (h * 0.5 - 0.2, r + 0.36), (1.3, r + 0.12), (0.72, r + 0.85), (0.1, r + 1.0)]
        for (y0, d0), (y1, d1) in zip(w, w[1:]):
            p, q = c + o * d0 + Y * y0, c + o * d1 + Y * y1
            k = (q - p).normalized().cross(along).normalized()
            k = k if k.dot(o) > 0 else -k
            x.loft([[e_ + along * u * 0.55 + k * v * 0.24 for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for e_ in (p, q)], m["frame"], points=[0.9, 0.9, 1.45, 1.45])
        x.box(Frame(c + o * (r + 1.0) + Y * 0.02, "+y", o), 1.3, 1.1, 0.3, m["frame"], 0.08, tone=1.2)
        nut(x, c + o * (r + 1.05) + Y * 0.32, "+y", m["raw"], 0.34, 0.3)
        nut(x, c + o * (r + 0.3) + Y * (h * 0.5 + 0.25), o, m["raw"], 0.34, 0.24)
    parts.append(x.done())
    return parts


def pipes(m):
    """The tank's line: out of the tank, through the valve, along the bed over the twin wheels as its rail, up into the flare; the engine's breath joins it from below."""
    px, py, z = LINE_X, LINE_Y, BED_Z0 + 1.6
    parts = pipe("line", m, [(px, py, TANK.z - 3.0), (px, py, z), (px, py + 2.2, z)], 0.95, (0.17,), bend=1.8)
    parts += valve("tap", m, (px, py, -3.6), "+z", 0.95)
    parts += pipe("breath", m, [(ENGINE.x - 3.2, -2.6, -1.6), (-4.4, -2.6, -1.6), (-4.4, -2.6, -8.2), (px, -2.6, -8.2), (px, py, -8.2)], 0.55, (0.93,), bend=1.7, sides=6)
    parts += flare("flare", m, (px, py + 2.2, z), 2.6, 0.7, (-0.1, 0, -0.35))
    x = Mould("stays")
    for q in (-10.4, -19.6):
        wk._band(x, m, V((px, py, q)), "+z", 0.95, mat=m["iron"])
        x.bar((px, py - 1.0, q), (-BED_X - 0.1, BED_Y - 0.5, q), 0.9, 1.0, m["frame"], (0, 0, 1), tones=[1.2, 1.1])
    x.bar((px, py - 0.6, z), (px + 0.9, TOP - 0.3, z - 0.6), 0.95, 1.1, m["frame"], (0, 0, 1), tones=[1.2, 1.1])
    parts += bundle("tarp", m, (px - 0.1, py + 1.75, -15.0), 7.6, 1.0, (-2.4, 2.0), m["canvas"], ((px, py), 0.95))      # the bed's cover
    return parts + [x.done()]


# --- the bed ------------------------------------------------------------------------------------------------------------------------------------

def bed(m):
    """The free bed: gratings one sees the ground through in a kerb of angle iron, plates at its corners, a ring at each to lash to."""
    parts, n = [], 2
    wx, wz = BED_X, (BED_Z1 - BED_Z0) / n
    for i in range(2):
        for k in range(n):
            a, b = -BED_X + wx * i, BED_Z0 + wz * k
            parts += grating(f"bed{i}{k}", m, a + 0.05, a + wx - 0.05, b + 0.05, b + wz - 0.05, BED_Y, under=False)
    x = Mould("kerb")
    y0, y1, t = BED_Y - 1.02, BED_Y + 0.5, 0.42
    for s in (-1, 1):
        x.box(Frame((s * BED_X, (y0 + y1) / 2, (BED_Z0 + BED_Z1) / 2), X * s, "+y"), BED_Z1 - BED_Z0 + 2 * t, y1 - y0, t, m["frame"], 0.12, tone=1.15)
    for z, s in ((BED_Z0, -1), (BED_Z1, 1)):
        x.box(Frame((0, (y0 + y1) / 2, z), Z * s, "+y"), 2 * BED_X, y1 - y0, t, m["frame"], 0.12, tone=1.15)
    for s in (-1, 1):
        for z, k in ((BED_Z0 - t, 1), (BED_Z1 + t, -1)):
            o = X * s
            c = V((s * (BED_X + t), y0, z))
            plate(x, m["frame"], [c, c + Z * k * 2.6, c + Z * k * 2.6 + Y * 0.7, c + Z * k * 0.9 + Y * 1.75, c + Y * 1.75], o, 0.2, [c + Z * k * 0.55 + Y * 0.6, c + Z * k * 1.9 + Y * 0.4], 0.0, 1.3, m["raw"], 0.26)
        for z, e in ((BED_Z0 + 4.4, 0.0), (BED_Z1 + t - 1.24, 0.2)):              # the rings, the front ones on the corners' plates: clear of the twins as they spring in
            c = V((s * (BED_X + t + e), BED_Y - 0.15, z))
            x.box(Frame(c, X * s, "+y"), 0.9, 0.8, 0.2, m["raw"], 0.0, tone=1.1)
            ring = [[c + V((s * 0.32 + e * 0.12, 0, 0)) + V((0, math.sin(a), math.cos(a))) * (0.5 + f * 0.12) - Y * 0.38 for e, f in ((-1, 0), (0, 1), (1, 0), (0, -1))] for a in (math.tau * i / 8 for i in range(9))]
            x.loft(ring, m["raw"], (False, False), tones=[1.2] * 9)
    ibeam(x, m["frame"], (-9.8, TOP - 0.85, BED_Z0 + 0.2), (8.4, TOP - 0.85, BED_Z0 + 0.2), Y, 1.4, 1.35, tone=1.2)                # the tail's beam, the flare's foot on its end
    for u in (-0.45, 0.45):                                                      # and the jaw to tow by
        x.box(Frame((0, TOP - 0.75 + u, BED_Z0 - 0.4), "-z", "+y"), 1.7, 0.3, 1.5, m["iron"], 0.1, tone=1.3)
    x.turned((0, TOP - 1.7, BED_Z0 - 1.35), "+y", [(0, 0.26), (1.9, 0.26), (1.9, 0.5), (2.15, 0.5)], m["raw"], 7, tones=[1.1, 1.1, 1.1, 1.3])
    parts.append(x.done())
    return parts


# --- the running gear ---------------------------------------------------------------------------------------------------------------------------

def leaves(x, m, mid, along, half, rise, n=4, wide=1.0):
    """A pack of leaf springs whose middle is at mid (its underside), its ends rise higher."""
    a = V(along)
    b = a.cross(Y)
    for i in range(n):
        q, t = half * (1 - 0.2 * i), 0.24
        rings = []
        for k in range(5):
            s = -1 + 2 * k / 4
            h = rise * (s * q / half) ** 2 + t * (n - 1 - i) if rise > 0 else rise * (s * q / half) ** 2 - t * (n - 1 - i)
            rings.append([mid + a * s * q + b * u * wide / 2 + Y * (h + v) for u, v in ((-1, 0.0), (1, 0.0), (1, t * 0.86), (-1, t * 0.86))])
        x.loft(rings, m["iron"], points=[0.9, 0.9, 1.4, 1.4], tones=[wk._off(0.08) * 1.15 for _ in rings])
    x.box(Frame(mid - Y * (0.12 if rise > 0 else 0.9), "+y", a), wide + 0.5, 1.5, 0.24 * n + 0.3, m["frame"], 0.1, tone=1.2)


def axles(m, drop=0.0):
    """The suspension: the axles through the girders' open bays on their leaf springs, the rear one with its gear, the shaft to it from under the engine; and
    the lower chord's pieces under both. drop: how much lower than the stock one's the hubs are: the springs are more bent by it, the rear ones on longer
    shackles, and the chord's pieces hang on irons bolted to the posts."""
    x, hub = Mould("axles"), HUB_Y - drop
    wx, z = FRONT
    x.turned((-wx + 1.7, hub, z), X, [(0, 0.95), (0.7, 0.95), (0.8, 0.5), (2 * wx - 4.2, 0.5), (2 * wx - 4.1, 0.95), (2 * wx - 3.4, 0.95)], m["iron"], 8, tones=[1.1, 1.2, 1.0, 1.0, 1.2, 1.1])
    for s in (-1, 1):                                                            # the steering's knuckles and their arms
        x.turned((s * (wx - 1.75), hub - 1.15, z), "+y", [(0, 0.5), (0.1, 0.62), (2.2, 0.62), (2.3, 0.5)], m["raw"], 8, tones=[1.0, 1.1, 1.1, 1.2])
        x.bar((s * (wx - 1.75), hub - 0.6, z), (s * (wx - 2.75), hub - 0.6, z - 2.1), 0.5, 0.45, m["raw"], tones=[1.1, 1.1])
    x.turned((-wx + 2.5, hub - 0.6, z - 2.0), X, [(0, 0.25), (2 * wx - 5.0, 0.25)], m["raw"], 6, start=math.pi / 6, tones=[1.2, 1.2])
    leaves(x, m, V((0, HUB_Y + 1.75, z)), X, 7.4, -1.05 - drop)                   # one across, its middle under the frame, its ends on the axle
    for s in (-1, 1):
        x.box(Frame((s * 7.2, hub + 0.35, z), "+y", X), 1.1, 0.7, 0.75, m["raw"], 0.08, tone=1.1)
    wx, z = REAR
    x.turned((0, hub, z), "+z", [(-1.7, 0.7), (-1.25, 1.4), (-0.1, 1.65), (0.5, 1.4), (0.9, 0.75), (1.6, 0.6)], m["iron"], 10, tones=[0.9, 1.15, 1.2, 1.15, 0.9, 1.0])
    x.turned((-wx + 2.4, hub, z), X, [(0, 1.05), (0.5, 1.05), (0.6, 0.62), (2 * wx - 5.4, 0.62), (2 * wx - 5.3, 1.05), (2 * wx - 4.8, 1.05)], m["iron"], 8, tones=[1.1, 1.2, 1.0, 1.0, 1.2, 1.1])
    rise = 0.95 + 0.5 * drop
    for s in (-1, 1):
        leaves(x, m, V((s * 4.5, hub + 0.62, z)), Z, 3.55, rise, 4, 0.95)
        for k in (-1, 1):                                                        # its shackles, on a bracket at the open bay's posts
            low = V((s * 4.5, hub + 0.62 + rise + 0.24 * 3 + 0.1, z + k * 3.35))
            p = V((low.x, HUB_Y + 0.62 + 0.95 + 0.24 * 3 + 0.1, low.z))
            x.box(Frame(p + V((s * 0.9, -0.1, 0)), X * -s, "+y"), 0.7, 1.5, 1.7, m["frame"], 0.0, tone=1.15)
            x.turned(p + X * (s * 0.8), X * -s, [(0, 0.3), (1.8, 0.3)], m["raw"], 6)
            if drop:
                for u in (-0.6, 0.6):
                    x.bar(p + V((u, -0.5, 0)), low + V((u, -0.32, 0)), 0.2, 0.6, m["raw"], "+z", (False, True), tones=[1.2, 1.0])
                x.turned(low + X * (s * 0.8), X * -s, [(0, 0.28), (1.7, 0.28)], m["raw"], 6)
        for a, b in ((NODES[1], NODES[2]), (NODES[6], NODES[7] - 0.55)):            # the chord's piece, between the posts' faces when it hangs
            c = s * GIRDER_X
            if not drop:
                tee(x, m, c, -1, [(LOW, a + STUB), (LOW, NODES[2] - STUB if a < 0 else NODES[7] - STUB)])
                continue
            tee(x, m, c, -1, [(LOW - drop, a + 0.65), (LOW - drop, b - 0.65)])
            for e, k in ((a + 0.6, 1), (b - 0.6, -1)):
                x.bar((c, LOW + 1.3, e + k * 0.22), (c, LOW - drop + 0.1, e + k * 0.22), 1.3, 0.44, m["frame"], "+z", tones=[1.15, 1.05])
                for h in (0.3, 0.95):
                    nut(x, (c, LOW + h, e + k * 0.44), Z * k, m["raw"], 0.32, 0.22)
    x.pipe([(0, hub, z + 1.2), (0, hub - 0.1 + drop * 0.4, z + 9.4), (ENGINE.x * 0.4, HUB_Y + 0.4, -2.4)], 0.42, m["raw"], 8, tones=[1.1, 1.1])
    return [x.done()]


def stock(m):
    """The stock engine and tyres, for the picture: the game draws them from their slots."""
    x, engine, hub = Mould("wheels"), [], HUB_Y
    ek.build(ek.Place(engine.append, ek.materials(), tuple(ENGINE), tag="picture_engine"), "v6")
    for (at, z), places, w in ((FRONT, (0.07,), 1.36), (REAR, (-1.09, 1.31), 1.12)):                       # the rear ones are twins
        for s in (-1, 1):
            for e in places:
                x.turned((s * (at + e), hub, z), X, [(-w, WHEEL_R * 0.6), (-w, WHEEL_R * 0.9), (-w * 0.7, WHEEL_R), (w * 0.7, WHEEL_R), (w, WHEEL_R * 0.9), (w, WHEEL_R * 0.6)], m["iron"], 24)
    return [x.done(), join("picture_engine", engine)]


def main():
    out = sys.argv[sys.argv.index("--") + 1:][1]
    reset()
    m, prefix, used = finishes(), "madbeep_nodder_rig_", []
    reseed(5)
    beam = well.walking(m)
    parts = well.post(m) + well.gears(m) + well.gland(m) + frame(m) + nose(m) + riders(m) + cooler(m) + pipes(m) + bed(m)
    reseed(27)                                                                   # the tank's own: its paint is light on the sides one sees
    parts += vessel_(m)
    meshes = [("body", parts), ("axles", axles(m)), ("axles_lifted", axles(m, 1.0)), ("axles_long", axles(m, 1.8)), ("beam", beam), ("cranks", well.cranks(m)), ("rods", well.rods(m)), ("bridle", well.bridle(m)),
              ("seats", kits.benches(m)), ("cargo", kits.racks(m)), ("turret", kits.wellhead(m)), ("armour_scrap", kits.scrap(m)), ("armour_plates", kits.plates(m)), ("armour_skirts", kits.skirts(m))]
    for name, made in meshes:
        used += finish(name, made, f"{out}/meshes/madbeep_nodder_{name}.mesh", prefix, low=-6.7, high=2.0)
    write_tiled_materials(f"{out}/materials/madbeep_nodder_body.material", prefix, used, out)
    if PICTURE:
        picture([bpy.data.objects[n] for n in ("body", "axles", "beam", "cranks", "rods", "bridle")], PICTURE, stock(m),
                beneath=[suspension_frame([(z, x - 1.3, HUB_Y) for x, z in (FRONT, (REAR[0] - 1.0, REAR[1]))])])


main()
