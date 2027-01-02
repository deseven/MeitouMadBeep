"""Builds the Dogfish in Blender (headless) and writes the game meshes: the barge yard's gunboat, the old river barge made small. One tub 22 m long, both its
ends a step higher than its low waist; across the waist THE GATE: a square painted house between two plated towers from rail to rail, a way through it on one
side, on the other the helmsman behind a slit, a roof to stand on, and out of the towers two poles with a bar between their tops; four round lookouts' tubs
half over the rails; planked decks at both ends, kept clear for what the bays take; two bent funnels at the stern's corners. The engine is under the skylight
behind the gate.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/dogfish/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Drawn with bargekit (the yard's parts); what the decks carry is in kits.py, the armour in armour.py, what they share in yard.py. Writes
madbeep_dogfish_body.mesh, madbeep_dogfish_rudder.mesh (its origin on its stock, RUDDER), madbeep_dogfish_doors.mesh, the attachments' and the armour's meshes in
the vehicle's space and madbeep_dogfish_body.material.

Game space: 10 units a metre, x across (+x port), y up, z forward, the origin in the middle of the physics box (50 by 24 by 220); the water is at y 2.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, picture, reset, tiled_material, write_tiled_materials  # noqa: E402
from kits import bargekit as wk  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from kits.bargekit import *  # noqa: E402,F403
from vehicles.dogfish.yard import *  # noqa: E402,F403
from vehicles.dogfish import armour  # noqa: E402
from vehicles.dogfish import kits  # noqa: E402

out = sys.argv[sys.argv.index("--") + 1:][1]
PREFIX = "madbeep_dogfish_"


# --- paint and dirt on finished parts ---------------------------------------------------------------------------------------------------------

def remade(ob, mat, where, tone=1.0):
    """Gives the faces of a part another material and tone; where(middle, normal) picks them, in game space."""
    me = ob.data
    if mat.name not in me.materials:
        me.materials.append(mat)
    slot, tones, own = me.materials.find(mat.name), me.attributes["tone"], me.attributes["uv_own"]
    for f in me.polygons:
        c, n = f.center, f.normal
        if where(V((-c.x, c.z, c.y)), V((-n.x, n.z, n.y))):
            f.material_index = slot
            for i in f.loop_indices:
                tones.data[i].vector = tones.data[i].vector * tone
                own.data[i].vector = (0, 0, 0)


# --- the gate ---------------------------------------------------------------------------------------------------------------------------------

def house_(m):
    """The house between the towers: walls with thick edges, the way through to port, the helmsman's room to starboard."""
    x, paint, trim = Mould("house"), m["house"], m["trim"]
    zb, zf, y0, hx = *HOUSE_Z, DECK - 0.1, HOUSE_X
    front, back, port, stbd = Frame((0, 0, zf), "+z"), Frame((0, 0, zb), "-z"), Frame((hx, 0, 0), "+x"), Frame((-hx, 0, 0), "-x")
    slab(x, front, (-hx, hx), (y0, EAVES), WALL, paint, [(*WAY, y0, WAY_HEAD), SLIT], trim, m["lining"])
    slab(x, back, (-hx, hx), (y0, EAVES), WALL, paint, [(-WAY[1], -WAY[0], y0, WAY_HEAD), (-DOOR[1], -DOOR[0], FLOOR, WAY_HEAD)], trim, m["lining"])
    slab(x, port, (-zf, -zb), (y0, EAVES), WALL, paint, inner=m["lining"])
    slab(x, stbd, (zb, zf), (y0, EAVES), WALL, paint, [(*SIDE_SLIT, SLIT[2], SLIT[3])], trim, m["lining"])
    part = WAY[0] - 0.05                                       # the wall between the room and the way
    slab(x, Frame((part, 0, 0), "+x"), (-zf + WALL, -zb - WALL), (y0, EAVES), WALL, m["lining"], inner=m["lining"], inside=0.75, tone=0.95, step=5.0)
    x.new().face([(-hx + WALL, FLOOR, zb + WALL), (part - WALL, FLOOR, zb + WALL), (part - WALL, FLOOR, zf - WALL), (-hx + WALL, FLOOR, zf - WALL)], m["deck"], None,
                 0.9, (0, 1, 0))
    x.new().face([(-hx + 0.5, EAVES - 0.03, zb + 0.5), (hx - 0.5, EAVES - 0.03, zb + 0.5), (hx - 0.5, EAVES - 0.03, zf - 0.5), (-hx + 0.5, EAVES - 0.03, zf - 0.5)],
                 m["lining"], None, 0.6, (0, -1, 0))
    # The iron it is held together with: angles up its corners, a band under the slits and one along the foot, the frames of its openings.
    for sx in (-1, 1):
        for z, w in ((zf, 1), (zb, -1)):
            x.bar((sx * (hx - 0.55), y0, z - w * 0.55), (sx * (hx - 0.55), EAVES, z - w * 0.55), 1.9, 1.9, trim, (0, 0, 1), tones=[0.85, 1.15])
            for i in range(6):
                y = y0 + 2.2 + (EAVES - y0 - 3.6) * i / 5
                x.rivet((sx * (hx - 0.5), y, z + w * 0.4), (0, 0, w), trim, 0.3, 1.35)
                x.rivet((sx * (hx + 0.4), y, z - w * 0.5), (sx, 0, 0), trim, 0.3, 1.35)
    sill = SLIT[2] - 1.0
    x.bar((-hx - 0.3, sill, zf + 0.3), (WAY[0] - 1.2, sill, zf + 0.3), 1.3, 1.5, trim, tones=[1.15, 1.15])
    x.bar((-hx - 0.3, sill, zb - 0.2), (-hx - 0.3, sill, zf + 0.3), 1.3, 1.5, trim, tones=[1.15, 1.15])
    for a, b, z, w in ((-hx - 0.1, WAY[0] - 1.0, zf, 1), (-hx - 0.1, WAY[0] - 1.0, zb, -1)):
        x.bar((a, DECK + 0.55, z + w * 0.35), (b, DECK + 0.55, z + w * 0.35), 1.0, 1.5, trim, tones=[0.95, 0.95])
    for z, w in ((zf, 1), (zb, -1)):
        for u in WAY:
            x.bar((u, y0, z + w * 0.15), (u, WAY_HEAD + 0.75, z + w * 0.15), 1.5, 1.7, trim, (0, 0, 1), tones=[0.85, 1.2])
        x.bar((WAY[0] - 0.75, WAY_HEAD + 0.6, z + w * 0.2), (WAY[1] + 0.75, WAY_HEAD + 0.6, z + w * 0.2), 1.9, 1.5, trim, tones=[1.2, 1.2])
        x.bar((WAY[0], DECK + 0.1, z), (WAY[1], DECK + 0.1, z), 1.6, 0.7, m["raw"], tones=[1.1, 1.1])
    for u in DOOR:
        x.bar((u, FLOOR - 0.4, zb - 0.1), (u, WAY_HEAD + 0.6, zb - 0.1), 1.1, 1.2, trim, (0, 0, 1), tones=[0.9, 1.2])
    x.bar((DOOR[0] - 0.5, WAY_HEAD + 0.5, zb - 0.1), (DOOR[1] + 0.5, WAY_HEAD + 0.5, zb - 0.1), 1.3, 1.1, trim, tones=[1.2, 1.2])
    # The brow over the slit on its brackets, the lip over the side's.
    a, b, y = SLIT[0] - 0.9, SLIT[1] + 0.9, SLIT[3] + 0.15
    x.loft([[(u, y + v, zf + w) for w, v in ((-0.1, 0.0), (2.5, -0.75), (2.7, -0.25), (0.6, 1.0), (-0.1, 1.0))] for u in (a, b)], trim, side=[0.6, 1.0, 1.3, 1.25, 1.0])
    for u in (a + 0.9, (a + b) / 2, b - 0.9):
        x.loft([[(u + e, y + v, zf + w) for w, v in ((-0.1, 1.0), (1.7, 0.5), (0.4, 1.3))] for e in (-0.35, 0.35)], trim, side=[1.2, 1.3, 1.0])
    x.bar((-hx - 0.45, SLIT[3] + 0.4, SIDE_SLIT[0] - 0.6), (-hx - 0.45, SLIT[3] + 0.4, SIDE_SLIT[1] + 0.6), 1.5, 0.9, trim, tones=[1.2, 1.2])
    return [rusted(x.done(), ("House",), 0.22, 8.0, y0, y0 + 9.0,
                   [((-9.5, 22.0, zf), 2.6, 9), ((1.0, 22.0, zf), 2.4, 7), ((8.0, EAVES, zf), 3.4, 4), ((-5.0, 11.0, zb), 4.0, 5), ((-hx, 22, 4.5), 3.0, 9),
                    ((-hx, 22, 12.5), 2.5, 7)])]


def roof(m):
    """The roof one stands on: painted plates inside a rolled rim, a pipe rail round it, the ladder up behind; what the watch keeps there."""
    x, paint, trim = Mould("roof"), m["house"], m["trim"]
    zb, zf = HOUSE_Z
    cz, w, d = (zb + zf) / 2, 2 * HOUSE_X + 2.4, zf - zb + 2.6
    f = Frame((0, EAVES - 0.1, cz), "+y", "+z")
    x.rect(f, w, d, [(0, -0.9), (0.15, 0), (1.0, 0), (1.55, -0.1), (1.75, -0.35), (1.75, -0.95), (1.2, -1.1)], trim, 1.7, 3,
           tones=[0.7, 0.95, 1.1, 1.25, 1.3, 1.2, 0.9], caps_mat=(None, paint), caps_tone=(1, 0.8))
    rows = [-d / 2 + 1.3, -d / 6 + 0.2, d / 6 - 0.2, d / 2 - 1.3]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        for u0, u1 in ((-w / 2 + 1.3, -0.08), (0.08, w / 2 - 1.3)):
            t = 1 + RNG.uniform(-0.07, 0.07)
            x.new()
            U, W = cuts(u0, u1, (), 3.2), cuts(a + 0.08, b - 0.08, (), 3.2)
            for p, q in zip(U, U[1:]):
                for r, s in zip(W, W[1:]):
                    x.face([f.p(p, r, 1.35), f.p(q, r, 1.35), f.p(q, s, 1.35), f.p(p, s, 1.35)], paint, None, t, (0, 1, 0))
    parts = [rusted(x.done(), ("House",), 0.30, 7.0, strength=0.75)]
    y, ex, z0, z1 = ROOF + 0.5, HOUSE_X + 0.35, zb - 0.6, zf + 0.6
    x = Mould("roof_rail")
    path = [(3.4, y, z0), (ex, y, z0), (ex, y, z1), (-ex, y, z1), (-ex, y, z0), (-1.0, y, z0)]
    up = V((0, 1, 0))
    x.pipe([V(p) + up * 5.6 for p in path], 0.42, trim, 6, 1.6, 2, tones=[1.2, 1.2])
    x.pipe([V(p) + up * 2.9 for p in path], 0.3, trim, 5, 1.6, 2, tones=[1.05, 1.05])
    for a, b in zip(path, path[1:]):
        n = max(1, round(math.dist(a, b) / 8.6))
        for i in range(n + (b == path[-1])):
            p = V(a).lerp(V(b), i / n)
            x.turned(p - up * 0.1, "+y", [(0, 0.95), (0.35, 0.95), (0.45, 0.42), (5.6, 0.42)], trim, 6, (False, True), tones=[0.8, 1.2, 1.0, 1.15])
    parts.append(x.done())
    return parts + windbreak(m, y, ex, z1)


def windbreak(m, y, ex, zf):
    """The watch's shelter: canvas laced to the rail before them and a little way aft, slack between the posts."""
    c, aft = 1.4, zf - 9.0
    line = [(-ex, aft), (-ex, (aft + zf - c) / 2), (-ex, zf - c)] + [(-ex + c + 2 * (ex - c) * i / 9, zf) for i in range(10)] + [(ex, zf - c), (ex, (aft + zf - c) / 2), (ex, aft)]
    n = len(line)
    way = [V((-1, 0, 0) if i < 3 else (1, 0, 0) if i > n - 4 else (0, 0, 1)) for i in range(n)]
    slack = [0.0 if i in (0, 2, 3, 6, 9, 12, 13, 15) else 0.5 for i in range(n)]
    rows = [[V((px, y + v - (0.35 * slack[i] if v > 5 else 0), pz)) + way[i] * (0.5 + g * (0.4 + slack[i])) for i, (px, pz) in enumerate(line)] for v,
            g in ((0.75, 0.1), (3.2, 0.9), (5.9, 0.0))]
    x = Mould("windbreak")
    for s, k in ((1, 1.0), (-1, 0.75)):
        x.new()
        for r, q in zip(rows, rows[1:]):
            for i in range(n - 1):
                a, b = (way[j] * (0.0 if s > 0 else -0.12) for j in (i, i + 1))
                t = k * RNG.uniform(0.92, 1.05)
                x.face([r[i] + a, r[i + 1] + b, q[i + 1] + b, q[i] + a], m["canvas"], None, (0.575 * t, 0.592 * t, 0.578 * t), (way[i] + way[i + 1]) * s)
    for i in range(n - 1):                                       # its lacing over the rail
        p, q = rows[2][i], rows[2][i + 1]
        d, e = (way[i] + way[i + 1]).normalized(), (q - p).normalized() * 0.16
        for t in (0.25, 0.75):
            at = p.lerp(q, t)
            x.loft([[at + e * w + d * u + V((0, v, 0)) for u, v in ((0.12, -0.9), (0.12, 0.1), (-1.05, 0.25), (-1.05, -0.1), (-0.1, -0.05),
                                                            (-0.1, -0.9))] for w in (-1, 1)], m["rope"], tones=[0.55, 0.55])
    return [x.done()]


def towers(m, tub):
    """The masts' feet: a plated tower each side of the house, from the deck to the poles' step, and a knee from it out to the rail."""
    parts = []
    for s in (-1, 1):
        x, trim = Mould("tower"), m["trim"]
        cx, cz = s * TOWER[0], TOWER[1]
        ys = cuts(DECK - 0.1, STEP, (), 1.8)
        corner = lambda y, i: V((cx + (1, -1, -1, 1)[i] * tower(y, 0), y, cz + (1, 1, -1, -1)[i] * tower(y, 1)))
        for i, out_ in enumerate(((0, 0, 1), (-1, 0, 0), (0, 0, -1), (1, 0, 0))):
            j, n = (i + 1) % 4, 6 if i % 2 else 4
            x.new()
            for a, b in zip(ys, ys[1:]):
                for k in range(n):
                    p, q = k / n, (k + 1) / n
                    at = lambda y, t: corner(y, i).lerp(corner(y, j), t)
                    x.face([at(a, p), at(a, q), at(b, q), at(b, p)], m["house"], None, 1.0, out_)
        for i in range(4):                                     # angles up its edges, a skirt, a strap half way
            j = (i + 1) % 4
            a, b = corner(ys[0], i), corner(STEP, i)
            x.bar(a, b, 1.3, 1.3, trim, (0, 0, 1), tones=[0.9, 1.2], w1=1.0, h1=1.0)
            for y, h in ((DECK + 0.55, 1.4), (19.2, 1.5)):
                p, q = corner(y, i), corner(y, j)
                n = V(((0, 0, 1), (-1, 0, 0), (0, 0, -1), (1, 0, 0))[i])
                x.bar(p + n * 0.2, q + n * 0.2, 0.9, h, trim, tones=[1.05, 1.05])
                if y > 10:
                    for k in range(4):
                        x.rivet(p.lerp(q, (k + 0.5) / 4) + n * 0.64, n, trim, 0.32, 1.35)
        # The step: a thick cap, a bolted collar with four knees, the wedges round the pole.
        x.box(Frame((cx, STEP - 0.25, cz), "+y", "+z"), 2 * HEAD[0] + 1.5, 2 * HEAD[1] + 1.5, 1.15, trim, 0.22, tone=1.12)
        x.turned((cx, STEP + 0.85, cz), "+y", [(0, 2.45), (0.5, 2.45), (0.6, 2.1), (3.0, 2.1), (3.05, 2.45), (3.75, 2.45), (3.9, 1.7)], trim, 12, (False, False),
                 tones=[0.85, 1.15, 1.0, 1.1, 1.2, 1.3, 1.0])
        for i in range(4):
            d = V((math.cos(math.tau * (i + 0.5) / 4), 0, math.sin(math.tau * (i + 0.5) / 4)))
            c = V((cx, STEP + 0.85, cz))
            e = d.cross(V((0, 1, 0)))
            x.loft([[c + d * u + V((0, v, 0)) + e * w for u, v in ((1.9, 0), (3.2, 0), (3.2, 0.5), (1.9, 2.6))] for w in (-0.3, 0.3)], trim, side=[1, 1.1, 1.25, 1.0])
        # The knee from it out to the rail: a plate with a flange along its edge, its foot over the rim.
        top, low = 23.5, tub.top(cz) + 0.35
        a, end = cx + s * (tower(top, 0) - 0.3), s * (tub.plan.half(cz) + tub.lean)
        bend = [(a + (end - a) * (1 - math.sin(t)), low + (top - low) * (1 - math.cos(t))) for t in (math.pi / 2 * i / 7 for i in range(8))]
        for (u0, v0), (u1, v1) in zip(bend, bend[1:]):
            for w, way in ((0.45, 1), (-0.45, -1)):
                x.new().face([(u0, v0, cz + w), (u1, v1, cz + w), (u1, DECK, cz + w), (u0 - s * 1.2 * (u0 == end), DECK, cz + w)], m["house"], None, 1.0, (0, 0, way))
        rings = []
        for i, (u, v) in enumerate(bend):
            p, q = bend[max(0, i - 1)], bend[min(7, i + 1)]
            n = V((-(q[1] - p[1]), q[0] - p[0], 0)).normalized()
            n = n if n.x * s > 0 or n.y > 0.9 else -n
            c = V((u, v, cz))
            rings.append([c + n * o + V((0, 0, w)) for o, w in ((-0.1, -1.9), (0.5, -1.9), (0.5, 1.9), (-0.1, 1.9))])
        x.loft(rings, trim, tones=[1.1] * 8)
        x.box(Frame((end, low - 0.55, cz), "+y", "+z"), 3.6, 6.4, 0.75, trim, 0.15, tone=1.15)
        for w in (-2.5, 2.5):
            for u in (-1.1, 1.1):
                x.bolt((end + u, low + 0.2, cz + w), "+y", m["iron"], 0.4)
        parts.append(rusted(x.done(), ("House",), 0.3, 8.0, low, top))
    return parts


def poles(m, tub):
    """The two poles, the bar between them in its clamps, the irons one climbs to it by, the stays: short, to the waist's rail, clear of the bays' guns."""
    x, trim, iron = Mould("poles"), m["pole"], m["iron"]
    z = TOWER[1]
    r = lambda y: 1.75 + (1.1 - 1.75) * (y - STEP) / (POLE_TOP - STEP)
    for s in (-1, 1):
        a = V((s * TOWER[0], STEP, z))
        ys = [STEP, 35, 40, 44.0, 44.05, 48.6, 48.65, 53.0, POLE_TOP]
        x.turned(a, "+y", [(y - STEP, r(y)) for y in ys], trim, 10, (False, True), mats=[None, None, None, None, m["accent"], None, None, None],
                 tones=[0.85, 0.95, 1.0, 1.0, 0.8, 0.8, 1.05, 1.05, 1.1])
        x.turned(V((s * TOWER[0], POLE_TOP, z)), "+y", [(-0.3, 1.5), (0.7, 1.5), (1.1, 0.8)], m["trim"], 10, tones=[1.0, 1.25, 1.25])
        # The clamp the bar lies in, the band the stays hang from.
        x.turned(V((s * TOWER[0], BAR - 1.3, z)), "+y", [(0, r(BAR)), (0.05, 1.85), (2.6, 1.85), (2.65, r(BAR))], m["trim"], 10, (False, False), tones=[0.8, 1.2, 1.2, 0.9])
        x.box(Frame((s * TOWER[0], BAR, z + 1.0), "+z"), 2.7, 3.0, 2.0, m["trim"], 0.25, tone=1.1)
        for q in STAYS:
            p = tub.rail(q, s)
            t, b = V((s * (TOWER[0] + 0.6), BAR - 2.6, z + (1.0 if q > z else -1.0))), p + V((0, 0.9, 0))
            x.pipe([t, b], 0.26, iron, 5, caps=(False, False), tones=[0.9, 0.9])
            d = (t - b).normalized()
            x.turned(b + d * 1.6, d, [(0, 0.3), (0.1, 0.52), (3.3, 0.52), (3.4, 0.3)], m["trim"], 7, (False, False), tones=[1, 1.3, 1.3, 1])     # a bottle screw
            x.box(Frame(p - V((0, 0.15, 0)), "+y", "+z"), 1.9, 3.4, 0.5, m["trim"], 0.12, tone=1.15)
            x.turned(p + V((s * 0.0, 1.0, -0.5)), "+z", [(0, 0.85), (1.0, 0.85)], m["trim"], 8, tones=[1.2, 1.2])
        x.turned(V((s * TOWER[0], BAR - 3.2, z)), "+y", [(0, r(BAR)), (0.05, 1.6), (1.1, 1.6), (1.15, r(BAR))], m["trim"], 10, (False, False), tones=[0.8, 1.2, 1.2, 0.9])
    x.pipe([(-BAR_X, BAR, z + 2.0), (BAR_X, BAR, z + 2.0)], 0.85, trim, 8, tones=[1.05, 1.05])
    for u in (-BAR_X, BAR_X):
        x.turned((u - 0.5, BAR, z + 2.0), "+x", [(0, 1.15), (1.0, 1.15)], m["trim"], 8, tones=[1.2, 1.2])
    for i in range(8):                                         # the climbing irons, on the port pole's inner side
        y = STEP + 6.4 + i * 2.5
        x.pipe([(TOWER[0] - r(y) + 0.2, y, z - 0.9), (TOWER[0] - r(y) - 1.5, y, z - 0.9), (TOWER[0] - r(y) - 1.5, y, z + 0.9), (TOWER[0] - r(y) + 0.2, y, z + 0.9)],
               0.2, iron, 4, 0.3, 1, caps=(False, False), tones=[1.2, 1.2])
    return [x.done()]


def hung(name, m, hinge, turn, w, h, thick, slot=None):
    """A leaf of a door on the hinge's point at its foot, standing open towards turn (degrees from ahead, to port)."""
    d = V((math.sin(math.radians(turn)), 0, math.cos(math.radians(turn))))
    return door(name, m, Frame(V(hinge) + d * w / 2, (d.z, 0, -d.x)), w, h, thick, slot=slot)


def room(m):
    """The helmsman's room: the seat, the wheel before a dash under the slit, the steps to its door."""
    parts = seat("helm_seat", m, HELM) + helm("helm", m, HELM, HOUSE_Z[1] - 3.0)
    x = Mould("dash")
    zf = HOUSE_Z[1] - WALL
    x.loft([[(u, v, w) for w, v in ((zf, FLOOR), (zf - 1.3, FLOOR), (zf - 1.9, 18.0), (zf - 2.3, 19.4), (zf, 20.6))] for u in (-9.6, 0.8)], m["house"],
           side=[0.5, 0.8, 1.0, 1.25, 1.0], tones=[0.9, 0.9])
    for u in (-1.2, 0.0):
        x.turned((u, 19.9, zf - 1.5), "+y", [(0, 0.5), (0.4, 0.5), (0.5, 0.2), (2.0, 0.2), (2.1, 0.42), (2.7, 0.42)], m["iron"], 7, tones=[1, 1.1, 1, 1, 1.2, 1.2])
    zb = HOUSE_Z[0]
    for y, z, end, w in ((DECK + 1.5, zb - 5.0, zb - 2.3, 6.7), (DECK + 3.0, zb - 2.6, zb - 0.3, 6.8)):          # the steps, the lower let into the upper
        cx = (DOOR[0] + DOOR[1]) / 2
        x.box(Frame((cx, DECK - 0.1, (z + end) / 2), "+y", "+z"), w, end - z, y - DECK, m["trim"], 0.18, tone=1.05)
        x.box(Frame((cx, y - 0.15, z + 1.25), "+y", "+z"), 6.2, 2.1, 0.32, m["plank"], 0.06, tone=1.2)
    return parts + [x.done()]


def doors(m):
    """The gate's two doors, standing open: the helmsman's, hinged at its outer post, against the wall's end; the way's, swung forward to port."""
    return (hung("room_door", m, (DOOR[0] - 0.4, FLOOR + 0.2, HOUSE_Z[0] - 0.9), 198, 5.8, 14.0, 0.8)
            + hung("way_gate", m, (WAY[1] + 0.9, DECK + 0.6, HOUSE_Z[1] + 1.2), 28, 6.6, 17.6, 1.0, (13.4, 14.8)))


# --- the lookouts -----------------------------------------------------------------------------------------------------------------------------

def pot(m, tub, z, s, yaw):
    """A lookout's tub, half over the rail: a riveted pot on two brackets, a rolled rim, a planked floor, a pipe rail round its outer side, open to the deck."""
    c, n, r = V((s * (tub.plan.half(z) - 0.2), 0, z)), 28, TUB_R
    x, paint, trim = Mould("pot"), m["house"], m["trim"]
    p = lambda i, q, y: c + V((s * math.cos(math.tau * i / n) * q, y, math.sin(math.tau * i / n) * q))
    door = lambda i: 11.5 < i + 0.5 < 16.5                       # five of its sides stand open towards the deck
    f, rim = TUB_FLOOR, TUB_RIM
    prof = [(2.4, f - 4.2, 0.75, paint), (4.9, f - 3.6, 0.8, paint), (6.0, f - 2.0, 0.9, paint),
            (6.15, f - 0.2, 0.95, trim), (6.5, f - 0.05, 1.05, trim), (6.5, f + 0.95, 1.2, trim),                       # the strap round it
            (6.2, f + 1.1, 0.95, paint), (6.3, f + 3.6, 1.0, paint),
            (6.45, rim - 1.25, 1.0, trim), (7.05, rim - 1.0, 1.0, trim), (7.3, rim - 0.35, 1.2, trim), (7.05, rim, 1.35, trim), (6.0, rim, 1.3, trim),
            (5.75, rim - 0.4, 1.1, trim), (5.75, rim - 1.2, 0.9, m["lining"]), (5.75, f - 0.2, 0.75, None)]              # its rim, its inside
    sill = 6
    x.new()
    for j, ((ra, ya, ta, mat), (rb, yb, tb, _)) in enumerate(zip(prof, prof[1:])):
        for i in range(n):
            if j >= sill and door(i):
                continue
            a = math.tau * (i + 0.5) / n
            x.face([p(i, ra, ya), p(i + 1, ra, ya), p(i + 1, rb, yb), p(i, rb, yb)], mat, None, [ta, ta, tb, tb], (s * math.cos(a) * (yb - ya), ra - rb, math.sin(a) * (yb - ya)))
    x.new().face([p(i, prof[0][0], prof[0][1]) for i in range(n)], paint, None, 0.7, (0, -1, 0))
    x.new().face([p(i, 5.77, f - 0.12) for i in range(n)], m["hole"], None, 0.5, (0, 1, 0))       # dark under the floor's planks
    for i in range(n):                                          # the open side's sill
        if door(i):
            x.face([p(i, 6.2, f + 1.1), p(i + 1, 6.2, f + 1.1), p(i + 1, 5.5, f + 0.05), p(i, 5.5, f + 0.05)], trim, None, 1.2, (0, 1, 0))
    for i, w in ((11, 1), (17, -1)):                            # posts at its edges, carrying the rail's ends
        a = c + V((s * math.cos(math.tau * i / n) * 6.35, 0, math.sin(math.tau * i / n) * 6.35))
        d = V((s * math.cos(math.tau * i / n), 0, math.sin(math.tau * i / n)))
        x.bar(a + V((0, f + 0.6, 0)), a + V((0, rim + 0.5, 0)), 1.5, 1.2, trim, d, tones=[0.95, 1.25])
    hoop_ = [c + V((s * math.cos(t) * 6.6, 0, math.sin(t) * 6.6)) for t in (math.tau * (17 + (28 + 11 - 17) * k / 20) / n for k in range(21))]
    up = V((0, 1, 0))
    x.pipe([hoop_[0] + up * rim] + [q + up * TUB_RAIL for q in hoop_] + [hoop_[-1] + up * rim], 0.42, trim, 6, 1.0, 1, tones=[1.15, 1.15])
    for k in (4, 8, 12, 16):
        x.turned(hoop_[k] + up * (rim - 0.2), "+y", [(0, 0.8), (0.55, 0.8), (0.65, 0.36), (TUB_RAIL - rim + 0.2, 0.36)], trim, 6, (False, False), tones=[0.9, 1.3, 1.0, 1.15])
    for i in range(0, n, 2):
        if not door(i) and not door(i - 1):
            x.rivet(p(i, 6.52, f + 0.45), p(i, 1, 0) - p(i, 0, 0), trim, 0.32, 1.4)
    for dz in (-3.0, 3.0):                                      # the brackets, from the strake out under it
        h = tub.plan.half(z + dz)
        shape = [(h - 0.4, f - 0.2), (h + 5.3, f - 0.2), (h + 5.3, f - 2.0), (h + 1.4, f - 5.4), (h - 0.4, f - 5.4)]
        x.loft([[(s * u, v, z + dz + w) for u, v in shape] for w in (-0.6, 0.6)], trim, side=[1.0, 1.15, 1.25, 1.1, 1.0])
    for q in (z - r - 0.2, z + r + 0.2):                        # collars where the bulwark's rim ends in it
        a, b = tub.rail(q - 0.8, s), tub.rail(q + 0.8, s)
        x.bar(a - V((0, 0.75, 0)), b - V((0, 0.75, 0)), 3.0, 2.3, trim, tones=[1.1, 1.1])
    parts = [rusted(x.done(), ("House",), 0.26, 6.0, f - 3.0, f + 3.4)]
    parts += planks(f"pot_floor{z:.0f}{s}", m, Plan(5.7, z - 5.7, z + 5.7, stern=5.7, bow=5.7, x=c.x), f, 1.9, 30.0, 1.05)
    a = math.radians(yaw) * s
    d = V((math.sin(a), 0, math.cos(a)))
    at = c - d * 2.7 + V((0, f, 0))                              # well back: the knees need the room before it
    parts += seat(f"seat{z:.0f}{s}", m, at, facing=d, width=4.6, height=5.4)
    print(f"LOOKOUT {'port' if s > 0 else 'stbd'} {z:.0f}: ({at.x:.2f}, {at.y:.2f}, {at.z:.2f}) yaw {yaw * s:.0f}")
    return parts


# --- the hull's plates ------------------------------------------------------------------------------------------------------------------------

# The seams of the raised bulwarks, along the hull (z) and across its ends (x); the lengths between them that show streaks in place of plates; the plate let in
# from another vessel (side, z from and to, shares of the bulwark's height from and to).
SEAMS, SEAMS_END = (59.0, 75.5, 92.0, -40.5, -57.0, -74.0, -91.0), (7.6, 7.6)
STREAKED = ((75.5, 92.0), (-74.0, -57.0))
PAINTED = ((1, 60.6, 73.6, 0.12, 0.96), (-1, -55.4, -42.4, 0.12, 0.96))


def plating(m, tub, ob):
    """The bulwarks' plates: the riveted plates of the barges' sheet on the raised ends (their streaks on some lengths), thick straps over the seams, a plate in
    the house's old paint; the rim of dark iron, the inside in old paint; a pale line where the water stands."""
    me = ob.data
    pts = tub.plan.points()
    run = [0.0]
    for a, b in zip(pts, pts[1:]):
        run.append(run[-1] + math.dist(a[:2], b[:2]))
    tone, own = me.attributes["tone"], me.attributes["uv_own"]
    game = lambda c: V((-c.x, c.z, c.y))
    tile = 36.0
    near = lambda p: min(range(len(pts)), key=lambda j: (pts[j][0] - p.x) ** 2 + (pts[j][1] - p.z) ** 2)
    for f in me.polygons:
        c, n = game(f.center), game(f.normal)
        belt = tub.belt + tub.up(c.z)
        high = tub.top(c.z) - belt
        outside = n.x * c.x > 0 if abs(n.x) > abs(n.z) else n.z * c.z > 0
        if abs(n.y) < 0.5 and outside and belt + 0.3 < c.y < tub.top(c.z) - 1.2 * tub.k:
            streaks = high > 7.0 and any(a < c.z < b for a, b in STREAKED)
            for i in f.loop_indices:
                p = game(me.vertices[me.loops[i].vertex_index].co)
                y = p.y - (tub.belt + tub.up(p.z))
                if not streaks:
                    own.data[i].vector = (run[near(p)] / tile + 0.13, PLATES[1] - min(0.33, max(0.0, y) / tile), 1.0)
                tone.data[i].vector = DUSTED * ((1.0 if high > 7.0 else 1.12) + 0.08 * min(1.0, y / 8))
        else:
            if n.y > 0.55 and abs(c.y - belt) < 0.8 and outside and abs(c.x) + abs(c.z) > 5:       # the strake's top: the sheet at its own scale, not drawn out
                for i in f.loop_indices:
                    p = game(me.vertices[me.loops[i].vertex_index].co)
                    own.data[i].vector = (run[near(p)] / tub.tile, STRAKE[0] + 0.004 + (0.0 if p.y < tub.belt + tub.up(p.z) else 0.014), 1.0)
            r = (1.28, 1.32, 1.32) if not outside or c.y > belt + 0.6 else UNDER if c.y < belt - 1.95 else (1.5, 1.55, 1.5)       # else the strake
            for i in f.loop_indices:
                t = tone.data[i].vector
                tone.data[i].vector = V((t.x * r[0], t.y * r[1], t.z * r[2]))
    remade(ob, m["trim"], lambda p, n: p.y > tub.top(p.z) - 1.2 * tub.k, 0.7)
    remade(ob, m["lining"], lambda p, n: DECK - 0.1 < p.y <= tub.top(p.z) - 1.2 * tub.k and (n.x * p.x < -0.3 * abs(p.x) or n.z * p.z < -0.3 * abs(p.z)), 0.95)
    # The straps over the seams, riveted.
    x = Mould("straps")
    for s in (1, -1):
        for z in SEAMS:
            (a, n), (b, _) = wall(tub, z, 0.0, s), wall(tub, z, 1.0, s)
            along = V((0, 1, 0)).cross(n)
            x.bar(a + n * 0.1, b + n * 0.1, 1.6, 0.66, m["trim"], n, tones=[1.0, 1.2])
            for i in range(5):
                for u in (-0.42, 0.42):
                    x.rivet(a.lerp(b, 0.1 + 0.2 * i) + n * 0.44 + along * u, n, m["trim"], 0.27, 1.4)
    for way, u in ((1, SEAMS_END[0]), (-1, SEAMS_END[1])):
        z = tub.plan.z1 if way > 0 else tub.plan.z0
        for s in (1, -1):
            lo, hi = tub.belt + tub.up(z) + 0.1, tub.top(z) - tub.k
            a, b = V((s * u, lo, z + way * 0.1)), V((s * u, hi, z + way * (tub.lean + 0.05)))
            x.bar(a, b, 1.6, 0.66, m["trim"], (0, 0, way), tones=[1.0, 1.2])
            for i in range(5):
                for e in (-0.42, 0.42):
                    x.rivet(a.lerp(b, 0.1 + 0.2 * i) + V((e, 0, way * 0.34)), (0, 0, way), m["trim"], 0.27, 1.4)
    out_ = [x.done()]
    x = Mould("painted")
    for s, z0, z1, t0, t1 in PAINTED:
        sheet(x, tub, s, z0, z1, t0, t1, m["house"], 0.38, tone=0.85)
        k = max(3, round((z1 - z0) / 1.9))
        for i in range(k + 1):
            z = z0 + 0.5 + (z1 - z0 - 1.0) * i / k
            for t in (t0 + 0.06, t1 - 0.06):
                a, n = wall(tub, z, t, s)
                x.rivet(a + n * 0.36, n, m["trim"], 0.3, 1.3)
    out_.append(rusted(x.done(), ("House",), 0.42, 5.0))
    # The water's line: a pale crust a hand over and under it, as far as the side stands upright there.
    x = Mould("crust")
    for s in (1, -1):
        zs = [-94.0 + 4.0 * i for i in range(46)]
        full = lambda z: max(0.0, min(1.0, (z + 94.0) / 14.0, (86.0 - z) / 14.0)) ** 0.7
        x.new()
        x.shift = (RNG.random(), 0.0)
        for a, b in zip(zs, zs[1:]):
            top = lambda z: 1.7 + full(z) * (1.75 + 0.22 * math.sin(z * 0.61) + 0.16 * math.sin(z * 1.7 + s))
            q = lambda z, y: tub.side(z, y, s).at + tub.side(z, y, s).out * 0.07
            x.face([q(a, 1.6 - 0.8 * full(a)), q(b, 1.6 - 0.8 * full(b)), q(b, top(b)), q(a, top(a))], m["accent"], None, [0.36, 0.36, 0.56, 0.56], (s, 0, 0))
    out_.append(x.done())
    return out_


def mark(m, tub):
    """The ship's own mark on her bow, brushed in white: the gate, two posts and a bar. Each stroke is a few streaks of the brush side by side."""
    x = Mould("mark")
    z = tub.plan.z1
    lo, hi = tub.belt + tub.up(z) + 0.6, tub.top(z) - 1.25 * tub.k
    high = hi - lo
    for (ua, va), (ub, vb), w, n, o in (((-3.9, 0.1), (-3.5, high - 1.0), 2.1, 5, 0.1), ((3.5, 0.4), (3.7, high - 0.9), 2.0, 5, 0.1),
                                        ((-6.1, high - 1.7), (6.2, high - 1.35), 2.2, 5, 0.16)):       # the bar over the posts
        f = lambda u, v: V((u, lo + v, z + tub.lean * (0.1 + 0.8 * v / high) + o))
        a, b = V((ua, va, 0)), V((ub, vb, 0))
        d = (b - a).normalized()
        side = V((-d.y, d.x, 0))
        for i in range(n):
            o0, o1 = w * (i / n - 0.5) + 0.012, w * ((i + 1) / n - 0.5) - 0.012
            p, q = a + d * RNG.uniform(-0.1, 0.55), b + d * RNG.uniform(-1.3, 0.3)
            t = RNG.uniform(0.86, 1.0)
            x.new()
            for j in range(3):
                r0, r1 = p.lerp(q, j / 3), p.lerp(q, (j + 1) / 3)
                k = 1 - 0.1 * j
                x.face([f(v.x, v.y) for v in (r0 + side * o0, r1 + side * o0, r1 + side * o1, r0 + side * o1)], m["white"], None,
                       [t * k, t * (k - 0.1), t * (k - 0.1), t * k], (0, 0, 1))
    return [x.done()]


# --- the decks --------------------------------------------------------------------------------------------------------------------------------

def raised(m, tub):
    """The raised decks: a planked field inside a kerb, the iron laid across it, lashing rings at its ends; knees along the bulwark; a grating over the room below."""
    parts = []
    for name, (plan, irons) in FIELDS.items():
        parts += planks(f"{name}_planks", m, plan, RAISED)
        x = Mould(f"{name}_irons")
        kerb(x, plan, RAISED, m["trim"])
        for z in irons:
            h = min(plan.half(z - 1.4), plan.half(z + 1.4)) - 0.55
            x.box(Frame((0, RAISED - 0.1, z), "+y", "+z"), 2 * h, 3.0, 0.24, m["trim"], 0.06, tone=0.95)
            for i in range(9):
                u = -h + 1.2 + (2 * h - 2.4) * i / 8
                for v in (-0.95, 0.95):
                    x.rivet((u, RAISED + 0.13, z + v), "+y", m["trim"], 0.36, 1.35)
            for s in (-1, 1):
                ring_(x, (s * (h - 2.4), RAISED + 0.18, z), m)
        parts.append(x.done())
    x = Mould("knees")
    for z in (57.5, 68.5, 80.0, 92.0, -39.5, -53.0, -66.5, -80.0, -91.0):
        for s in (1, -1):
            h, y = tub.plan.half(z) - 0.75, tub.top(z) - 1.7
            shape = [(h + 0.2, RAISED - 0.3), (h - 2.4, RAISED - 0.3), (h - 2.4, RAISED + 0.8), (h + 0.3, y), (h + 0.9, y)]
            x.loft([[(s * u, v, z + w) for u, v in shape] for w in (-0.5, 0.5)], m["trim"], side=[1.0, 1.1, 1.25, 1.1, 1.0])
    parts.append(x.done())
    x = Mould("gratings")
    for cx, cz, w, d in ((0.0, 88.4, 8.6, 7.4), (0.0, -51.0, 10.0, 8.0), (0.0, -86.2, 8.6, 8.0)):
        f = Frame((cx, RAISED, cz), "+y", "+z")
        x.new().face([f.p(u, v, 0.04) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], m["hole"], None, 0.6, (0, 1, 0))
        for u in (-w / 2, w / 2):
            x.bar(f.p(u, -d / 2 - 0.4, 0.1), f.p(u, d / 2 + 0.4, 0.1), 0.9, 0.5, m["trim"], tones=[1.2, 1.2])
        for v in (-d / 2, d / 2):
            x.bar(f.p(-w / 2, v, 0.1), f.p(w / 2, v, 0.1), 0.9, 0.5, m["trim"], tones=[1.2, 1.2])
        n = round(w / 1.25)
        for i in range(1, n):
            x.bar(f.p(-w / 2 + w * i / n, -d / 2, 0.1), f.p(-w / 2 + w * i / n, d / 2, 0.1), 0.45, 0.4, m["trim"], tones=[1.1, 1.1])
    return parts + [x.done()]


def waist(m, tub):
    """The waist: great plates; before the gate the hold's hatch, the winch and goods under canvas to starboard, the way kept free to port; behind it the engine's
    skylight and its vents."""
    x = Mould("waist_plates")
    room_ = 20.6
    for z0, z1, rows in ((HOUSE_Z[1] + 0.8, FORE - 0.8, 3), (AFT + 0.8, HOUSE_Z[0] - 0.8, 3)):
        for r in range(rows):
            for l, h in ((-room_, -7.1), (-6.9, 6.9), (7.1, room_)):
                a, b = z0 + (z1 - z0) * r / rows + 0.1, z0 + (z1 - z0) * (r + 1) / rows - 0.1
                x.box(Frame(((l + h) / 2, DECK - 0.05, (a + b) / 2), "+y", "+z"), h - l, b - a, 0.2, m["plate"], 0.07, (False, True), tone=1.0,
                      caps_tone=(1, RNG.uniform(0.9, 1.1)))
    parts = [x.done()]
    # The hold's hatch: a coaming, three lids of planks under iron straps, a ring on each.
    x0, x1, z0, z1, y, high = -10.4, 3.6, 26.6, 40.4, DECK, 1.9
    x = Mould("hatch")
    coaming(None, m, x0, x1, z0, z1, y, high, 1.1, x)
    for i in range(3):
        a, b = z0 + (z1 - z0) * i / 3 + 0.08, z0 + (z1 - z0) * (i + 1) / 3 - 0.08
        for j in range(5):
            l, h = x0 + (x1 - x0) * j / 5 + 0.05, x0 + (x1 - x0) * (j + 1) / 5 - 0.05
            q, t = RNG.choice(BOARDS), RNG.uniform(1.0, 1.25)
            x.new()
            x.shift = (0, RNG.random())
            x.face([(l, y + high - 0.1, a), (h, y + high - 0.1, a), (h, y + high - 0.1, b), (l, y + high - 0.1, b)], m["plank"],
                   [(q[0], a / 24), (q[1], a / 24), (q[1], b / 24), (q[0], b / 24)], t, (0, 1, 0))
        for u in (0.18, 0.82):
            px = x0 + (x1 - x0) * u
            x.bar((px, y + high, a), (px, y + high, b), 1.0, 0.36, m["trim"], tones=[1.15, 1.15])
        x.pipe([((x0 + x1) / 2 - 1.1, y + high - 0.1, (a + b) / 2), ((x0 + x1) / 2 - 1.1, y + high + 0.7, (a + b) / 2),
                ((x0 + x1) / 2 + 1.1, y + high + 0.7, (a + b) / 2), ((x0 + x1) / 2 + 1.1, y + high - 0.1, (a + b) / 2)], 0.2, m["iron"], 5, 0.4, 1, tones=[1.2, 1.2])
    parts.append(x.done())
    parts += winch(m, tub, -9.0, 21.9)
    parts += covered("goods", m, -19.8, -13.2, 26.6, 36.2, 5.4)
    parts += skylight(m)
    parts += [lit(q, 0.9) for q in drum("cistern", m, (-17.3, DECK + 3.7, -3.6), "+z", 2.9, 10.6, mat=m["frame"])]
    parts += timber("timber", m, 13.6, -12.6, 2.0)
    parts += bitts("bitts_port", m, (18.9, DECK, 22.4), size=1.35) + bitts("bitts_stbd", m, (-18.9, DECK, -14.6), size=1.35)
    # The steps to the raised decks, in line with the way through the gate; the ladder up to the roof; the one down the side to the water.
    parts += stairs("steps_fore", m, 8.1, FORE - 7.4, FORE - 0.2, 7.0) + stairs("steps_aft", m, 8.1, AFT + 7.4, AFT + 0.2, 7.0)
    parts += side_ladder(m, tub, 28.2, 1)
    x = Mould("roof_ladder")
    zb = HOUSE_Z[0] - 1.5
    for u in (-0.7, 3.1):
        x.pipe([(u, DECK, zb), (u, ROOF + 6.1, zb), (u, ROOF + 6.1, zb + 3.2), (u, ROOF + 0.4, zb + 3.2)], 0.38, m["trim"], 6, 1.5, 3, tones=[0.95, 1.2])
    for i in range(8):
        x.turned((-0.7, DECK + 2.2 + 2.72 * i, zb), "+x", [(0, 0.27), (3.8, 0.27)], m["iron"], 5, (False, False), tones=[1.2, 1.2])
    parts.append(x.done())
    # Low doors under the raised decks.
    for name, z, way in (("door_fore", FORE - 0.1, "-z"), ("door_aft", AFT + 0.1, "+z")):
        parts += leaf(name, m, Frame((-4.6, DECK + 0.4, z), way), 7.4, 6.6, 0.8, 1, mat=m["house"])
    return parts


def winch(m, tub, cx, cz):
    """The hand winch that hauls her off a bank: its rope runs over the starboard rail through a fairlead."""
    x, y, trim = Mould("winch"), DECK, m["trim"]
    x.box(Frame((cx, y - 0.05, cz), "+y", "+z"), 12.0, 5.2, 0.65, trim, 0.14)
    for s in (-1, 1):
        x.loft([[(cx + s * 4.3 + w, y + v, cz + u) for u, v in ((-2.3, 0.5), (2.3, 0.5), (1.0, 5.3), (-1.0, 5.3))] for w in (-0.5, 0.5)], m["house"], side=[1, 1.0, 1.15, 1.0])
        x.turned((cx + s * 4.3, y + 3.9, cz), (s, 0, 0), [(0.45, 1.0), (0.9, 1.0), (1.0, 0.6), (2.0, 0.6)], m["iron"], 9, (False, True), tones=[1, 1.2, 1.1, 1.1])
    x.turned((cx - 3.8, y + 3.9, cz), "+x", [(0, 2.7), (0.5, 2.7), (0.55, 1.75), (3.7, 1.95), (6.9, 1.75), (6.95, 2.7), (7.6, 2.7)], m["rope"], 14,
             mats=[trim, trim, None, None, trim, trim], tones=[1.0, 1.25, 0.55, 0.62, 0.55, 1.25, 1.1])
    for s, a in ((1, 0.7), (-1, 0.7 + math.pi)):               # the cranks
        p = V((cx + s * 6.2, y + 3.9, cz))
        q = p + V((0, math.sin(a) * 2.9, math.cos(a) * 2.9))
        x.bar(p, q, 0.5, 0.75, m["iron"], (1, 0, 0), tones=[1.1, 1.2])
        x.turned(q, (s, 0, 0), [(-0.2, 0.34), (2.4, 0.34)], m["wood"], 7, tones=[0.9, 1.1])
    end = tub.rail(cz, -1)
    x.box(Frame(end - V((0, 0.2, 0)), "+y", "+z"), 2.6, 4.6, 0.6, trim, 0.12)
    for w in (-1.3, 1.3):
        x.turned(end + V((0, 0.3, w)), "+y", [(0, 0.55), (2.4, 0.55), (2.5, 0.85), (2.9, 0.85)], trim, 8, (False, True), tones=[1, 1.1, 1.3, 1.3])
    x.pipe([(cx - 2.0, y + 5.7, cz), (end.x, end.y + 1.5, cz), (end.x - 2.4, end.y - 0.5, cz), (end.x - 2.0, 1.0, cz + 0.6)], 0.36, m["rope"], 6, 1.4, 2, tones=[0.7, 0.6])
    return [x.done()]


def skylight(m):
    """The engine's skylight behind the gate: a coaming with a ridge, barred lids sloping from it, one propped open; two mushroom vents beside it."""
    x, trim = Mould("skylight"), m["trim"]
    x0, x1, z0, z1, y = -8.6, 3.2, -24.0, -11.6, DECK
    for a, b, up in (((x0, z0), (x1, z0), 0), ((x0, z1), (x1, z1), 0), ((x0, z0), (x0, z1), 1), ((x1, z0), (x1, z1), 1)):
        x.bar((a[0] - (0.45 if not up else 0), y + 1.1, a[1]), (b[0] + (0.45 if not up else 0), y + 1.1, b[1]), 0.95, 2.6 - 0.05 * up, m["house"], tones=[0.95, 1.0])
        x.bar((a[0] - (0.7 if not up else 0), y + 2.5, a[1] + 0.1 * up), (b[0] + (0.7 if not up else 0), y + 2.5, b[1] - 0.1 * up), 1.5, 0.55 - 0.05 * up, trim,
              tones=[1.2, 1.2])
    cx, ridge, eave = (x0 + x1) / 2, y + 5.6, y + 2.75
    for z in (z0, z1):                                         # its gables
        x.loft([[(x0, eave, z + w), (x1, eave, z + w), (cx, ridge, z + w)] for w in (-0.45, 0.45)], m["house"])
    x.bar((cx, ridge, z0 - 0.6), (cx, ridge, z1 + 0.6), 1.5, 0.8, trim, tones=[1.2, 1.2])
    x.new().face([(x0, y + 2.3, z0), (x1, y + 2.3, z0), (x1, y + 2.3, z1), (x0, y + 2.3, z1)], m["hole"], None, 0.55, (0, 1, 0))
    mid = (z0 + z1) / 2
    for s in (-1, 1):
        for a, b, lift in ((z0 + 0.5, mid - 0.15, 0.0), (mid + 0.15, z1 - 0.5, 3.4 if s < 0 else 0.0)):
            hinge, foot = V((cx + s * 0.4, ridge + 0.1, 0)), V(((x1 if s > 0 else x0) + s * 0.4, eave + 0.45 + lift, 0))
            p = lambda t, z: hinge.lerp(foot, t) + V((0, 0, z))
            n = V((0, 1, 0))
            for z in (a + 0.4, b - 0.4):
                x.bar(p(0, z), p(1, z), 0.85, 0.6, trim, n, tones=[1.15, 1.15])
            for t in (0.05, 0.95):
                x.bar(p(t, a), p(t, b), 0.9, 0.62, trim, n, tones=[1.2, 1.2])
            for i in range(1, 5):
                z = a + (b - a) * i / 5
                x.bar(p(0.04, z), p(0.96, z), 0.55, 0.42, trim, n, tones=[1.0, 1.0])
            if lift:
                x.pipe([(foot.x + 0.8, eave, (a + b) / 2), (foot.x + 0.4, foot.y - 0.2, (a + b) / 2)], 0.2, m["iron"], 5)
    parts = [rusted(x.done(), ("House",), 0.45, 5.0)]
    x = Mould("vents")
    for px, pz in ((-12.6, -13.0), (-12.6, -20.0)):
        x.turned((px, y - 0.05, pz), "+y", [(0, 1.9), (0.4, 1.9), (0.5, 1.15), (4.0, 1.15), (4.05, 2.1), (4.4, 2.3), (4.9, 2.0), (5.4, 0.8)], m["house"], 12,
                 (False, True), caps_mat=(None, trim), mats=[trim, trim, None, trim, trim, trim, trim], tones=[0.8, 1.1, 0.9, 0.9, 0.7, 1.1, 1.25, 1.2])
    return parts + [rusted(x.done(), ("House",), 0.4, 4.0)]


def stairs(name, m, cx, z0, z1, width):
    """Steep steps from the waist (foot at z0) up to a raised deck (head at z1): two cheeks and planks between them."""
    x, a, b = Mould(name), V((cx, DECK, z0)), V((cx, RAISED, z1))
    for s in (-1, 1):
        x.bar(a + V((s * width / 2, 0.5, 0)), b + V((s * width / 2, -0.5, 0)), 0.8, 2.3, m["trim"], tones=[1.05, 1.15])
    for i in range(3):
        p = a.lerp(b, (i + 0.8) / 3.55)
        x.bar(p - V((width / 2 - 0.3, 0, 0)), p + V((width / 2 - 0.3, 0, 0)), 2.5, 0.6, m["wood"], tones=[0.62, 0.62])
    return [x.done()]


def side_ladder(m, tub, z, s):
    """The ladder one comes aboard by: from the water up the side, its rails bent over the rim down to the waist's deck."""
    x, r = Mould("side_ladder"), tub.rail(z, s)
    o, i = r.x + s * 2.3, r.x - s * 2.4
    for w in (-2.3, 2.3):
        x.pipe([(o, -1.6, z + w), (o, RAIL + 6.0, z + w), (i, RAIL + 6.0, z + w), (i, DECK, z + w)], 0.4, m["trim"], 7, 2.0, 4, tones=[0.9, 1.15])
        for y in (3.6, RAIL - 0.6):
            x.bar((o, y, z + w), (r.x - s * 0.6, y, z + w), 0.7, 0.7, m["trim"])
    for k in range(6):
        x.turned((o, -0.8 + 2.35 * k, z - 2.3), "+z", [(0, 0.3), (4.6, 0.3)], m["iron"], 6, (False, False), tones=[1.2, 1.2])
    return [x.done()]


def funnel(m, s):
    """A funnel at the stern's corner: a thick pipe bent back and out over a plated foot, two broad collars, black at its mouth. Prints where it ends."""
    x, iron, trim = Mould("funnel"), m["burnt"], m["trim"]
    at, r, o = V((s * FUNNEL[0], FUNNEL[1], FUNNEL[2])), FUNNEL_R, V((s * 0.35, 0, -1)).normalized()
    x.rect(Frame(at - V((0, 0.4, 0)), "+y", "+z"), 8.4, 8.4, [(0, 0), (2.6, 0), (2.9, -0.3)], m["house"], 1.6, 2, tones=[0.85, 1.0, 1.1], caps_mat=(None, trim))
    x.turned(at + V((0, 2.4, 0)), "+y", [(0, r + 1.15), (0.6, r + 1.15), (0.7, r + 0.75), (2.4, r + 0.1)], trim, 14, (False, False), tones=[0.9, 1.2, 1.1, 1.0])
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        x.bolt(at + V((math.cos(a) * (r + 0.72), 3.0, math.sin(a) * (r + 0.72))), "+y", m["iron"], 0.42)
    top = at + V((0, FUNNEL_H, 0))
    path = wk._bent([at + V((0, 2.0, 0)), at + V((0, 8.0, 0)), at + V((0, 13.0, 0)), top - V((0, r * 1.5, 0)), top + V((0, 0.9, 0)) + o * r * 1.75], r * 1.25, 3)
    path = [path[0]] + [p for p, q in zip(path[1:], path) if (p - q).length > 0.05]
    rings, dirs = wk._sweep(path, [r] * len(path), 14)
    long = [0.0]
    for a, b in zip(path, path[1:]):
        long.append(long[-1] + (b - a).length)
    tones = [wk._mix((0.62, 0.54, 0.50), wk.SOOT, min(1.0, max(0.0, (q / long[-1] - 0.35) / 0.55))) for q in long]
    d, c = dirs[-1], path[-1]
    lip = [[c + (p - c) * k + d * e for p in rings[-1]] for k, e in ((1.16, 0.05), (1.18, 0.75), (1.1, 0.95), (0.84, 0.9), (0.8, -r * 1.3))]
    x.loft(rings + lip, iron, (False, True), tones=tones + [wk.LIP, wk.LIP, wk.LIP, wk.SOOT, (0.08, 0.08, 0.08)], caps_mat=(None, trim), caps_tone=(1, 0.06))
    for h, w, g in ((7.6, 1.5, 0.45), (17.2, 2.3, 0.65)):       # the collars, the upper one held to the bulwark's rim
        x.turned(at + V((0, h, 0)), "+y", [(0, r), (0.06, r + g), (w, r + g), (w + 0.06, r)], trim, 14, (False, False), tones=[0.8, 1.1, 1.2, 0.9])
        x.box(Frame(at + V((-s * (r + g - 0.2), h + w / 2, 0)), (-s, 0, 0)), 1.6, w * 0.8, 0.9, trim, 0.15, tone=1.15)
    x.soot.append((c + d * r * 1.4, r * 4.5))
    mouth = c + d * 1.2
    print(f"EXHAUST ({mouth.x:.1f}f, {mouth.y:.1f}f, {mouth.z:.1f}f), ({d.x:.2f}f, {d.y:.2f}f, {d.z:.2f}f)")
    return [rusted(x.done(), ("House",), 0.5, 5.0)]


def windlass(m, tub, hawse):
    """The anchor's windlass at the bow, its chain over the deck to the hawse."""
    x, z, y = Mould("windlass"), 105.0, RAISED - 0.25
    x.box(Frame((0.6, y - 0.05, z), "+y", "+z"), 11.0, 4.6, 0.6, m["trim"], 0.12)
    for px in (-3.4, 3.0):
        x.loft([[(px + w, y + v, z + u) for u, v in ((-1.9, 0.4), (1.9, 0.4), (1.0, 3.6), (-1.0, 3.6))] for w in (-0.45, 0.45)], m["trim"], side=[1, 1.1, 1.3, 1.1])
    x.turned((-3.2, y + 2.5, z), "+x", [(0, 0.7), (0.4, 0.7), (0.5, 1.85), (0.9, 1.85), (1.0, 1.2), (5.0, 1.2), (5.1, 1.85), (5.5, 1.85), (5.6, 0.7), (6.6, 0.7),
                                        (6.7, 1.5), (7.0, 1.6), (7.5, 1.1), (8.0, 1.6), (8.3, 1.5), (8.4, 0.5)],
             m["iron"], 12, tones=[1, 1, 1, 1.3, 1, 1, 1, 1.3, 1, 1, 1, 1.3, 0.8, 1.3, 1.2, 1.2])
    x.bar((-4.2, y + 2.4, z), (-4.2, y + 5.8, z - 1.6), 0.5, 0.5, m["iron"])
    out_ = [x.done()]
    anchorkit.chain(out_.append, "chain", (hawse.x - 2.2, y + 0.7, hawse.z + 0.3), (4.4, y + 0.8, z - 1.0), "basic", m["iron"], 1.25)
    return out_


def coil(name, m, at, r=2.4, turns=3):
    x, at = Mould(name), V(at)
    for i in range(turns):
        q = r - 0.12 * i
        ring = [at + V((math.cos(math.tau * k / 14) * q, 0.35 + 0.62 * i, math.sin(math.tau * k / 14) * q)) for k in range(14)]
        rings = []
        for k, p in enumerate(ring):
            d = (p - at - V((0, 0.35 + 0.62 * i, 0))).normalized()
            rings.append([p + d * 0.42 * math.cos(math.tau * j / 6) + V((0, 0.42 * math.sin(math.tau * j / 6), 0)) for j in range(6)])
        x.loft(rings + [rings[0]], m["rope"], (False, False), shade=0.62)
    return [x.done()]


def anchor_pose(tub, z=90.0, y=16.4):
    """The anchor to port under the bow's rail, flat against the strake: where its chain leaves the bulwark, its turn, its shackle's place."""
    f = tub.side(z, y, 1)
    turn = anchorkit.frame(f.across, f.up)
    origin = anchorkit.clear("basic", turn, f.at + f.out * 0.8, 1.0, lambda p: (p - f.at).dot(f.out) - 0.25, f.out, gap=0.35)
    g = tub.side(z, y + 1.6, 1)
    return g.at + g.out * 0.35, turn, origin, g


def covered(name, m, x0, x1, z0, z1, h, ropes=2):
    """A stack of goods on the low deck under a canvas, roped down."""
    x, cx, cz = Mould(name), (x0 + x1) / 2, (z0 + z1) / 2
    f = Frame((cx, DECK, cz), "+y", "+z")
    outline = rrect(x1 - x0, z1 - z0, 1.6, 3)
    wave = [RNG.uniform(-0.5, 0.5) for _ in outline]

    def ring(y, g, w):
        out_ = []
        for (u, v), q in zip(outline, wave):
            r = math.hypot(u, v)
            out_.append(f.p(u + (g + q * w) * u / r, v + (g + q * w) * v / r, y + (0.5 * q + 0.1 if y < 0.5 else 0.35 * math.sin(u * 0.9 + v * 0.7) if y > h * 0.8 else 0)))
        return out_
    x.loft([ring(0.1, 0.9, 1.0), ring(h * 0.45, 0.25, 0.8), ring(h * 0.86, 0.0, 0.3), ring(h, -0.9, 0.0), ring(h + 0.45, -2.4, 0.0)], m["canvas"], (False, True),
           tones=[(0.50, 0.56, 0.57), (0.60, 0.67, 0.68), (0.66, 0.74, 0.75), (0.70, 0.78, 0.79), (0.66, 0.74, 0.75)], caps_tone=(1.0, (0.66, 0.74, 0.75)), wrap=False)
    half = (x1 - x0) / 2
    for i in range(ropes):
        z = z0 + (z1 - z0) * (i + 0.5) / ropes
        x.pipe([(cx - half - 1.3, DECK + 0.2, z), (cx - half - 0.6, DECK + h * 0.6, z), (cx - half + 0.4, DECK + h + 0.35, z), (cx, DECK + h + 0.95, z),
                (cx + half - 0.4, DECK + h + 0.35, z), (cx + half + 0.6, DECK + h * 0.6, z),
                (cx + half + 1.3, DECK + 0.2, z)], 0.26, m["rope"], 5, 0.8, 1, tones=[0.55, 0.55])
    return [x.done()]


def timber(name, m, x0, z0, z1):
    """Hewn beams for repairs, lashed on two bearers."""
    x = Mould(name)
    for z in (z0 + 2.2, z1 - 2.2):
        x.bar((x0 - 0.4, DECK + 0.4, z), (x0 + 6.4, DECK + 0.4, z), 1.0, 0.9, m["wood"], tones=[0.9, 0.9])
    for i, (u, v) in enumerate(((0.9, 1.7), (2.9, 1.75), (4.9, 1.65), (1.9, 3.35), (3.9, 3.4))):
        e, g = RNG.uniform(-0.9, 0.9), RNG.uniform(-0.12, 0.12)
        x.bar((x0 + u + g, DECK + v, z0 + e), (x0 + u - g, DECK + v, z1 + e), 1.75, 1.55, m["wood"], tones=[1.0 + 0.15 * g, 1.1 - 0.4 * g])
    for z in (z0 + 3.0, z1 - 3.0):
        x.pipe([(x0 - 0.2, DECK + 0.3, z), (x0 - 0.15, DECK + 2.6, z), (x0 + 1.0, DECK + 4.45, z), (x0 + 4.8, DECK + 4.5, z), (x0 + 6.0, DECK + 2.6, z),
                (x0 + 6.05, DECK + 0.3, z)], 0.24, m["rope"], 5, 0.5, 1, tones=[0.6, 0.6])
    return [x.done()]


def under_water(m, tub):
    """The skeg with the screw's shaft, and the mouths of the side thrusters' tunnels."""
    x = Mould("skeg")
    zs = (-58.0, -72.0, -86.0, -97.0)
    x.loft([[(-w, tub.low(z) + 0.6, z), (w, tub.low(z) + 0.6, z), (w * 0.8, -11.6 if z < -60 else -12.4, z), (-w * 0.8, -11.6 if z < -60 else -12.4, z)] for z,
            w in zip(zs, (0.3, 0.9, 1.0, 0.8))], m["patch"])
    x.turned((0, SCREW[1], -88.0), "-z", [(0, 1.6), (8.5, 1.4), (8.6, 0.8), (12.2, 0.8)], m["iron"], 10)
    for z in TUNNELS:
        for s in (-1, 1):
            f = tub.side(z, TUNNEL_Y, s)
            x.turned(f.at - f.out * 3.4, f.out, [(0, 4.2), (3.8, 4.1), (3.9, 3.6), (3.5, 3.4)], m["trim"], 18, (False, True), tones=[0.9, 1.1, 1.2, 0.5],
                     caps_mat=(None, m["hole"]))
            for u in (-1.2, 1.2):
                x.bar(f.p(u, -3.4, 0.3), f.p(u, 3.4, 0.3), 0.5, 0.5, m["iron"], f.out)
    return [x.done()]


def lights(m, tub):
    """The lamps and the navigation lights; prints their places."""
    from common.boatkit import sidelight, white_light
    parts = []
    add = parts.append
    z = TOWER[1] + 2.0
    parts += lamp("search", m, (0, BAR - 4.2, z + 1.2), "+z", (0, BAR - 0.3, z), 1.9)
    print(f"SEARCHLIGHT (0, {BAR - 4.2:.1f}f, {z + 2.6:.1f}f)")
    for s in (-1, 1):
        at = V((s * TOWER[0], 38.0, TOWER[1] + 3.9))
        parts += lamp(f"pole_lamp{s}", m, at, "+z", (s * TOWER[0], 38.0, TOWER[1] + 0.8), 1.4)
        x = Mould("collar")
        x.turned((s * TOWER[0], 37.2, TOWER[1]), "+y", [(0, 1.5), (0.05, 2.0), (1.55, 2.0), (1.6, 1.4)], m["trim"], 10, (False, False), tones=[0.9, 1.25, 1.25, 1.0])
        parts.append(x.done())
        print(f"POLE LAMP {tuple(round(c, 1) for c in at + V((0, 0, 1.2)))}")
    q = dict(m, dark=m["iron"], port=tiled_material("Port", "engine.png", 30, own=True, rough=0.3, bump=False, tint=(0.62, 0.11, 0.08)),
             starboard=tiled_material("Starboard", "engine.png", 30, own=True, rough=0.3, bump=False, tint=(0.10, 0.50, 0.24)),
             white=tiled_material("White", "engine.png", 30, own=True, rough=0.3, bump=False, tint=(0.86, 0.80, 0.68)))
    side = (21.6, 28.4, TOWER[1] + 0.6)                         # on a shelf out of each tower, high enough to see over the lookouts and the bow
    for s in (-1, 1):
        sidelight(add, f"side{s}", (s * side[0], *side[1:]), s, q, 26.2)
        x = Mould("shelf")
        x.box(Frame((s * 20.7, 25.6, TOWER[1] + 0.6), "+y", "+z"), 4.4, 3.4, 0.6, m["trim"], 0.12, tone=1.15)
        x.bar((s * 22.2, 25.6, TOWER[1] + 0.6), (s * 19.3, 22.6, TOWER[1] + 0.6), 0.9, 0.7, m["trim"])
        parts.append(x.done())
    white_light(add, "masthead", (0, BAR + 2.4, z + 0.2), 1, q, BAR + 0.4)
    white_light(add, "stern", (0, tub.top(-110) + 3.4, -111.4), -1, q, tub.top(-110) - 0.2)
    print(f"SIDE ({side[0]:.1f}f, {side[1]:.1f}f, {side[2]:.1f}f) MASTHEAD (0, {BAR + 2.4:.1f}f, {z + 0.2:.1f}f) STERN (0, {tub.top(-110) + 3.4:.1f}f, -111.4f)")
    return parts


def build(m):
    tub = hull_()
    # The low bulwark stops in the walls of the four tubs, so that none of it runs through them.
    gaps = [(q, z - TUB_R + 0.5, z + TUB_R - 0.5) for z, _ in TUBS for q in ("left", "right")]
    hull = tub.build("hull", m, decks=[(-110, AFT, RAISED - 0.25), (FORE, 110, RAISED - 0.25)], gaps=gaps, posts=False, patches=3, floor=m["plate"])
    hull += plating(m, tub, hull[0])
    parts = hull + house_(m) + roof(m) + towers(m, tub) + poles(m, tub) + room(m) + raised(m, tub) + waist(m, tub) + mark(m, tub)
    for z, yaw in TUBS:
        for s in (1, -1):
            parts += pot(m, tub, z, s, yaw)
    parts += roll("roof_roll", m, (-6.4, ROOF + 1.7, HOUSE_Z[1] - 2.2), "+x", 8.5, 1.3) + crate("roof_chest", m, (6.2, ROOF + 0.4, 11.6), (11.6, ROOF + 4.0, 15.4), m["wood"])
    for s in (-1, 1):
        parts += funnel(m, s)
        parts += bitts(f"bitts_bow{s}", m, (s * 19.3, RAISED - 0.25, 86.0), size=1.25) + bitts(f"bitts_stern{s}", m, (s * 19.6, RAISED - 0.25, -73.0), size=1.25)
    for z in (66.0, -48.0, -84.0):
        for s in (-1, 1):
            parts += fender(f"fender{z}{s}", m, tub.side(z, 4.6, s), 3.0, tub.rail(z, s))
    hawse, turn, origin, g = anchor_pose(tub)
    x = Mould("hawse")
    x.turned(g.at - g.out * 0.5, g.out, [(0, 1.7), (1.0, 1.6), (1.3, 1.25), (0.9, 0.8)], m["trim"], 12, (False, True), tones=[0.9, 1.1, 1.3, 0.5], caps_mat=(None, m["hole"]))
    parts.append(x.done())
    anchorkit.report("Dogfish", 0, "basic", 1.0, hawse, turn, origin)
    parts += windlass(m, tub, hawse) + coil("coil", m, (-12.0, RAISED - 0.25, 105.0))
    parts += under_water(m, tub) + lights(m, tub)
    print("SHEER " + ", ".join(f"new({z}, {tub.top(z):.1f}f)" for z in (-110, AFT - 4, AFT + 2, AFT + 8, FORE - 8, FORE - 2, FORE + 4, 110)))
    return parts, tub


def rudder(m):
    x = Mould("rudder")
    a, b, t = -108.4, -102.6, 0.55
    shape = [(a, -13.0), (b, -13.0), (b, -4.4), (a + 1.2, -4.4), (a, -6.0)]
    x.loft([[(w, y, z) for z, y in shape] for w in (-t, t)], m["patch"], side=[0.9, 1.1, 1.1, 1.1, 1.0])
    x.pipe([(0, -13.2, RUDDER[2]), (0, 1.0, RUDDER[2])], 0.8, m["iron"], 8)
    for y in (-11.4, -6.6):
        x.bar((0, y, a - 0.1), (0, y, b + 0.1), 1.6, 1.0, m["trim"], tones=[1.0, 1.0])
    return [x.done()]


for kind in ("meshes", "materials"):
    os.makedirs(f"{out}/{kind}", exist_ok=True)
reset()
reseed(7)
m = paints()
parts, tub = build(m)
used = finish("body", flattened(parts), f"{out}/meshes/madbeep_dogfish_body.mesh", PREFIX, low=0.0, high=16.0)
used += finish("rudder", moved(rudder(m), *(-c for c in RUDDER)), f"{out}/meshes/madbeep_dogfish_rudder.mesh", PREFIX, low=-14.0, high=8.0)
# The gate's open doors (the armour's plates have their own, shut), what the bays carry, the armour: each in the vessel's shade but not in one another's.
for name, make, low, high in (("doors", doors, 4.0, 16.0), ("aft_cabin", kits.cabin, 14.0, 26.0), ("aft_cargo", kits.cargo, 14.0, 24.0), ("aft_turrets", kits.triple, 14.0, 22.0),
                              ("fore_seats", kits.benches, 14.0, 22.0), ("fore_turrets", kits.twin, 14.0, 24.0),
                              ("aft_shields", lambda q: kits.shields(q, kits.AFT_GUNS), 14.0, 22.0), ("fore_shields", lambda q: kits.shields(q, kits.FORE_GUNS), 14.0, 24.0),
                              ("armour_scrap", lambda q: armour.scrap(q, tub), 4.0, 22.0), ("armour_plates", lambda q: armour.plates(q, tub), 4.0, 22.0)):
    reseed(11)
    used += finish(name, flattened(make(m)), f"{out}/meshes/madbeep_dogfish_{name}.mesh", PREFIX, low=low, high=high)
    bpy.data.objects[name].hide_render = True
write_tiled_materials(f"{out}/materials/madbeep_dogfish_body.material", PREFIX, used, out)
if PICTURE:
    picture([bpy.data.objects["body"], bpy.data.objects["doors"]], PICTURE)
