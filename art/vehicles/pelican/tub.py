"""The Pelican's hull: the lighter's sides, its hold, ropes and bow."""
import math

import bpy
from mathutils import Vector as V

from common.blendkit import tiled_material
from kits import bargekit as wk
from kits.bargekit import PLATES, RNG, bitts, fender, Frame, lamp, materials, Mould, Plan, Tub
from vehicles.pelican.form import (AFT_Z, BELT, BOW_LAMP, BOW_RISE, CALM, CROSS, FLOOR, GAUGE, HALF, HOLD, HOOK_Y, KEEL, LADDER_Z, PAINT, POST_TOP, POST_X, POST_Z, RIBS,
                                   RIM, SHEAVE, SHEAVE_R, SILL, STERN_RISE, TAR, TYRES, Z0, Z1, bulwark_tone, inner_tone, lit, plank, ramp, rubbed, sheet, side_tone,
                                   slope, spots, steps)


class Lighter(Tub):
    """The kit's tub with a line of its own (a short rise to the ramp, one long slope to the stern deck) and a bow open down to the ramp's hinge. Where the rim
    rises the bulwark has a second course of plates, lapped over the first at LAP."""
    LAP = 17.0

    def up(self, z):
        return BOW_RISE * slope(z, 45.0, 56.5, 3.0) + STERN_RISE * slope(-z, 9.0, 47.0, 6.0)

    def out(self, z, y):
        """How far the bulwark leans out at height y."""
        return self.lean * max(0.0, min(1.0, (y - self.belt) / max(0.1, self.top(z) - self.belt))) + (0.3 * min(1.0, self.up(z) / 1.5) if y > self.LAP + 0.02 else 0.0)

    def side(self, z, y, side=1, lift=0.0):
        n = V((side, 0, -(self.plan.half(z + 0.5) - self.plan.half(z - 0.5)))).normalized()
        return Frame(V((side * self.plan.half(z), y, z)) + n * (self.out(z, y) + lift), n)

    def within(self, z, y):
        """The bulwark's inside at height y: its half width there."""
        return self.plan.half(z) - self.thick + self.lean * max(0.0, min(1.0, (y - self.belt) / max(0.1, self.top(z) - self.belt)))

    def shell(self, m, gap):
        x, plan, t, k = Mould("hull"), self.plan, self.thick, self.k
        pts = plan.points([("front", gap)] + [("left", z) for z in (42.4, 44.4, 46.4, 48.6, 53.2, 55.2, 57.4)])
        n, run, c, lean, belt = len(pts), wk._run(pts), self.chine, self.lean, self.belt
        rh, rw, so, hb = 1.0 * k, 2.0 * k, 0.62 * k, 1.35 * k
        flat_ = belt - hb
        rise = lambda s: (lambda z: self.low(z) + (flat_ - self.low(z)) * s)
        level = lambda y, s: (lambda z: max(y, rise(s)(z)))
        under = lambda z: self.top(z) - rh                                               # the rim's underside
        lap = lambda z: min(self.LAP, under(z))
        b = c / (flat_ - self.keel)
        wall = lambda y, e=0.0: ((lambda z: self.out(z, y(z)) + e), y)
        inside = lambda y: ((lambda z: self.within(z, y(z)) - plan.half(z)), y)
        a = lambda y: (lambda z: y)
        rows = [((-c, self.low), "side"), ((-c * 0.32, rise(b * 0.35)), "side"), ((0.0, rise(b)), "side"), ((0.0, level(2.9, 0.40)), "side"),
                ((0.0, level(3.3, 0.42)), "side"), ((0.0, level(4.3, 0.45)), "side"), ((0.0, level(SILL, 0.48)), "side"),
                ((0.0, a(flat_)), "strake"), ((so * 0.8, a(belt - hb * 0.86)), "strake"), ((so, a(belt - hb * 0.6)), "strake"), ((so, a(belt - hb * 0.26)), "worn"),
                ((so * 0.66, a(belt)), "strake"), ((0.0, a(belt + 0.08)), "wall"),
                (wall(lambda z: belt + 1.4), "wall"), (wall(lambda z: belt + 4.4), "wall"), (wall(lap), "lap"),
                ((lambda z: self.out(z, lap(z) + 0.03), lambda z: lap(z)), "wall2"), (wall(lambda z: (lap(z) + under(z)) / 2 + 0.03), "wall2"), (wall(under), "under"),
                ((lean + rw * 0.4, lambda z: self.top(z) - rh * 0.98), "rim"), ((lean + rw * 0.53, lambda z: self.top(z) - rh * 0.5), "rim"),
                ((lean + rw * 0.36, lambda z: self.top(z) - rh * 0.05), "top"), ((lean - rw * 0.34, self.top), "rim"), ((lean - rw * 0.52, lambda z: self.top(z) - rh * 0.45), "rim"),
                ((lean - rw * 0.42, lambda z: self.top(z) - rh * 0.98), "under"), (inside(under), "inside2"), (inside(lap), "inside"), (inside(a(FLOOR + 5.6)), "inside"),
                (inside(a(FLOOR + 2.2)), "inside"), ((-t, a(FLOOR - 0.05)), None)]
        val = lambda q, z: q(z) if callable(q) else q
        rings = [[V((px + nx * val(o, pz), val(y, pz), pz + nz * val(o, pz))) for px, pz, nx, nz in pts] for (o, y), _ in rows]
        sill = 6                                            # the row at SILL
        shut = lambda i: wk._in(("front", -gap, gap), pts[i], pts[(i + 1) % n])
        tile = {"side": 43.0, "wall": 28.0, "wall2": 41.0, "inside": 40.0, "inside2": 41.0}
        calm = lambda y, k: CALM[1] - max(0.0, y) / tile[k]
        ups = {"side": lambda y: min(0.975, CALM[0] + (flat_ - y) / tile["side"]), "wall": lambda y: calm(y - belt, "wall"), "wall2": lambda y: calm(y - self.LAP, "wall2"),
               "inside": lambda y: calm(y - FLOOR, "inside"), "inside2": lambda y: calm(y - self.LAP, "inside2")}
        mats = {"side": m["hull"], "wall": m["hull"], "wall2": m["hull"], "inside": m["hull"], "inside2": m["hull"], "worn": m["raw"]}
        outside = lambda p: bulwark_tone(p, self.top(p.z))
        tones = {"side": side_tone, "wall": outside, "wall2": outside, "inside": inner_tone, "inside2": inner_tone, "strake": lambda p: 1.02 + 0.3 * (spots(p, 3.0, 2.0) - 0.5),
                 "worn": rubbed, "lap": lambda p: 1.0, "under": lambda p: 0.7,
                 "rim": lambda p: 0.98 + 0.4 * (spots(p, 3.0, 1.0) - 0.5), "top": lambda p: wk._mul((1.36, 1.34, 1.3), 0.78 + 0.45 * spots(p, 3.6, 5.0))}
        x.new()
        x.shift = (RNG.random(), 0.0)
        for j in range(len(rows) - 1):
            kind = rows[j][1]
            mat, tone, v, tl = mats.get(kind, m["trim"]), tones[kind], ups.get(kind), tile.get(kind)
            for i in range(n):
                e = (i + 1) % n
                if j >= sill and shut(i):
                    continue
                q = [rings[j][i], rings[j + 1][i], rings[j + 1][e], rings[j][e]]
                us = (run[i], run[i], run[i + 1], run[i + 1])
                x.face(q, mat, [(u / tl, v(p.y)) for u, p in zip(us, q)] if v else None, [tone(p) for p in q])
        for i in range(n):
            if shut(i):
                e = (i + 1) % n
                x.face([rings[sill][i], rings[sill][e], rings[-1][e], rings[-1][i]], m["trim"], None, 1.25, (0, 1, 0))
        x.new()
        x.shift = (RNG.random(), 0.0)
        for i in range(n // 2):                             # the bottom, scraped where it takes the beach
            q0 = [rings[0][w] for w in (i, i + 1, (n - i - 1) % n, (n - i) % n)]
            mid = [(q0[1] + q0[2]) / 2, (q0[0] + q0[3]) / 2]
            for q in ([q0[0], q0[1], mid[0], mid[1]], [mid[1], mid[0], q0[2], q0[3]]):
                x.face(q, m["hull"], [(o.z / 43.0, CALM[1] - 0.25 * min(1.0, abs(o.x) / plan.h)) for o in q], [wk._mul(TAR, 1.0 + 0.9 * ramp(10.0, 50.0, o.z)) for o in q], (0, -1, 0))
        return [x.done()]


def paints():
    """The kit's materials in this boat's tints: chosen for the game's noon, which bleaches wood, bright iron and canvas."""
    m = materials("brown", "bone", tint=(0.66, 0.88, 0.97))
    for name, tint in (("trim", (0.180, 0.152, 0.140)), ("raw", (0.270, 0.224, 0.200)), ("iron", (0.175, 0.148, 0.135)), ("patch", (0.225, 0.190, 0.170)), ("deck", (0.42, 0.365, 0.325)),
                       ("accent", (0.53, 0.475, 0.40)), ("canvas", (0.345, 0.335, 0.315)), ("rope", (0.41, 0.39, 0.375)), ("rubber", (0.165, 0.150, 0.145)), ("wood", (0.40, 0.35, 0.305)),
                       ("yellow", (0.36, 0.34, 0.33))):
        m[name]["tint"] = tint
    bpy.data.materials.remove(m["house"])
    m["house"] = tiled_material("House", "Scratch_C_82.dds", 32, rough=0.92, tint=PAINT)
    m["timber"] = tiled_material("Timber", "OldTimber_DIF.dds", 20, "OldTimber_NML.dds", rough=0.95, tint=(0.455, 0.412, 0.362))
    m["armour"] = tiled_material("Armour", "Corrosion_C_12.dds", 30, rough=0.88, tint=(0.212, 0.206, 0.210))
    m["scrap"] = tiled_material("Scrap", "Corrosion_C_12.dds", 15, "Corrosion_C_12_n.dds", rough=0.88, tint=(0.215, 0.182, 0.168))
    m["zinc"] = tiled_material("Zinc", "Scratch_C_82.dds", 32, rough=0.9, tint=(0.262, 0.262, 0.268))
    m["old"] = tiled_material("Old", "Scratch_C_82.dds", 32, rough=0.92, tint=(0.205, 0.216, 0.232))
    return m


def tub():
    plan = Plan(HALF, Z0, Z1, stern=12.0, bow=8.0, step=4.0)
    return Lighter(plan, KEEL, FLOOR, RIM, belt=BELT, rake=((0.26, 0.6), (0.2, 0.62)))


def ring(x, at, axis, r, bar, mat, tone=1.2, sides=7, up=None):
    """A ring of round iron."""
    ex, ey, _ = wk._axes(axis, up)
    path = [V(at) + (ex * math.cos(math.tau * i / sides) + ey * math.sin(math.tau * i / sides)) * r for i in range(sides)]
    rings, _ = wk._sweep(path + path[:2], [bar] * (sides + 2), 3)
    x.loft(rings[1:sides + 1] + [rings[1]], mat, (False, False), shade=tone)


def build_hold(m, t):
    """The hold: planks between irons, worn by wheels; the bulwarks' frames with a rubbing board, lashing rings and the hoisting ropes' eyes."""
    plan, inset, parts = t.plan, t.thick - 0.1, []
    x, zs = Mould("floor").new(), [AFT_Z - 1.2] + steps(AFT_Z + 2.0, 58.0, 24) + [59.5, 61.0, 62.5, 64.0, Z1 - 0.02]
    sheet(x, plan, inset, zs, (-1.0, 0.0, 1.0), FLOOR - 0.5, m["trim"], 0.4)
    edge = 17.6
    for s in (-1, 1):                                       # the margins' plates
        for za, zb in zip(zs, zs[1:]):
            q = [V((s * edge, FLOOR, za)), V((s * plan.half(za, inset), FLOOR, za)), V((s * plan.half(zb, inset), FLOOR, zb)), V((s * edge, FLOOR, zb))]
            if plan.half(zb, inset) > edge + 0.05:
                x.face(q, m["trim"], None, [0.86 + 0.5 * (spots(p, 3.0, 3.0) - 0.5) for p in q], (0, 1, 0))
    lip = 60.6                                              # the plate at the ramp, scraped bright by wheels
    lzs, lus = [lip, 62.0, 63.4, 64.8, Z1 - 0.02], (-1.0, -0.74, -0.6, -0.36, -0.22, 0.0, 0.22, 0.36, 0.6, 0.74, 1.0)
    sheet(x, plan, inset, lzs, lus, FLOOR + 0.06, m["deck"], lambda p: 0.55 + 0.4 * ramp(3.0, 1.2, abs(abs(p.x) - GAUGE)))
    parts.append(x.done())
    x = Mould("planks")
    fields = list(zip((AFT_Z - 1.0,) + tuple(z + 0.8 for z in CROSS), tuple(z - 0.8 for z in CROSS) + (lip - 0.1,)))
    for za, zb in fields:
        n = round((zb - za) / 2.45)
        for i in range(n):
            z, w = za + (zb - za) * (i + 0.5) / n, (zb - za) / n
            for s in (-1, 1):
                new, g, r = RNG.random(), GAUGE + RNG.uniform(-0.3, 0.3), RNG.uniform(1.1, 2.0)
                much = (0.0 if new > 0.88 else RNG.uniform(0.35, 1.0)) * ramp(AFT_Z + 4.0, AFT_Z + 16.0, z) * ramp(0.30, 0.55, spots((s * 9.0, 0.0, z), 13.0, 3.0))

                def worn(p):                                # where the wheels run: every board as wide and as brown as it took it
                    t = much * ramp(r, r * 0.5, abs(abs(p.x) - g))
                    return wk._mix((1.0, 1.0, 1.0), (0.80, 0.73, 0.66), t)
                plank(x, m["timber"], (s * 1.0, FLOOR, z), (s * (edge - 0.05), FLOOR, z), w - 0.16, 0.5, cuts=[g - 1.0 + c * r for c in (-1.0, -0.5, 0.5, 1.0)], tone=worn,
                      shade=1.16 if new > 0.95 else 0.84 if new < 0.05 else 1.0)
    parts.append(x.done())
    x = Mould("irons")
    x.bar((0, FLOOR - 0.2, AFT_Z - 1.0), (0, FLOOR - 0.2, lip), 1.9, 0.52, m["trim"], tones=[1.0, 1.1])
    for z in CROSS:
        for s in (-1, 1):
            x.bar((s * 0.95, FLOOR - 0.2, z), (s * edge, FLOOR - 0.2, z), 1.55, 0.54, m["trim"], tones=[1.05, 1.05])
            for u in (3.0, 14.2):                           # the lashing rings in the floor
                x.turned((s * u, FLOOR + 0.1, z), "+y", [(0.0, 1.05), (0.0, 0.62)], m["iron"], 8, (False, True), tones=[1.4, 0.9], caps_tone=(1, 0.35))
                ring(x, (s * u, FLOOR + 0.18, z), (0.12, 1, 0), 0.62, 0.16, m["raw"], 1.0)
    for s in (-1, 1):                                       # the frames
        for i, z in enumerate(RIBS):
            wall_, high, b = t.within(z, FLOOR), t.top(z) - 1.3, 0.55
            face = HOLD + 0.55
            q = lambda u, y: V((s * u, y, z))
            section = lambda u, v, y: [V((s * p, y, z + w)) for p, w in ((u, -b), (u, b), (v, b), (v, -b))]
            x.loft([section(face, wall_ + 0.05, FLOOR - 0.1), section(face, t.within(z, BELT) + 0.05, BELT), section(face + 0.1, t.within(z, high) + 0.05, high)],
                   m["trim"], tones=[0.8, 0.95, 1.02])
            x.bar(q(face - 0.02, FLOOR), q(face + 0.08, high + 0.06), 1.9, 0.36, m["trim"], (s, 0, 0), tones=[0.95, 1.2])
            x.box(Frame(q(face + 0.2, FLOOR - 0.02), "+y", "+z"), 1.0, 3.6, 0.4, m["trim"], 0.0, (False, True), tone=1.05)
            y = 14.9
            x.box(Frame(q(face - 0.02, y + 0.75), (-s, 0, 0)), 0.9, 0.9, 0.3, m["iron"], 0.0, (False, True), tone=1.2)
            ring(x, q(face - 0.3, y - 0.15), (s, 0, 0.12), 0.72, 0.17, m["raw"], 1.05, up=(0, 1, 0))
        for za, zb in ((AFT_Z + 0.2, -7.0), (-7.0, 39.5), (39.5, 58.0)):                              # the rubbing board that keeps wheels off the frames
            plank(x, m["timber"], (s * HOLD, 11.2, za + 0.06), (s * HOLD, 11.2, zb - 0.06), 2.3, 0.52, (-s, 0, 0), steps(0, zb - za, 8)[1:-1],
                  lambda p: 0.82 - 0.3 * ramp(0.5, 0.75, spots(p, 4.0, 6.0)))
    parts.append(x.done())
    return parts


def build_ropes(m, t):
    """The two hoisting ropes: out of the stern deck's bulkhead, forward under the rims through an eye on each frame, up over the posts' sheaves and down to the chains."""
    x = Mould("ropes")
    sx, sy, sz = SHEAVE
    groove = SHEAVE_R - 0.55
    for s in (-1, 1):
        at = lambda z: V((s * (HOLD + 1.25), min(t.top(z) - 3.0, 26.4), z))
        path = [V((s * (HOLD + 1.25), 14.6, AFT_Z - 0.4))] + [at(z) for z in RIBS[:-1]] + [at(47.5), at(52.0), V((s * 19.2, 27.3, 57.0)), V((s * 18.6, 28.6, 59.0))]
        for z in RIBS[:-1]:                                 # the eyes
            x.turned(at(z) - V((0, 0, 1.15)), "+z", [(0.0, 0.8), (2.3, 0.8)], m["iron"], 7, tones=[1.2, 1.2], caps_tone=(0.7, 0.7))
        over = [V((s * sx, sy + groove * math.sin(a), sz + groove * math.cos(a))) for a in (math.radians(q) for q in (138, 112, 86, 60, 34, 8))]
        x.pipe(path + over + [V((s * sx, sy - 1.5, sz + groove + 0.06))], 0.34, m["rope"], 5, 0.0, 1, tones=[0.6, 0.6])
        x.turned((s * (HOLD + 1.25), 14.6, AFT_Z - 0.6), "+z", [(0, 1.15), (0.8, 1.15), (0.95, 0.9), (0.95, 0.4)], m["trim"], 10, (False, False), tones=[0.9, 1.2, 1.3, 0.5])
        roll_ = V((s * 18.5, 27.6, 59.4))                   # the roller behind the post
        x.turned(roll_ - V((s * 1.0, 0, 0)), (s, 0, 0), [(0, 1.05), (0.25, 1.05), (0.5, 0.75), (1.5, 0.75), (1.75, 1.05), (2.0, 1.05)], m["raw"], 10, tones=[1.0, 1.1, 0.8, 0.8, 1.1, 1.0])
        for e in (-1.25, 1.25):
            x.bar(roll_ + V((s * e, 0.4, -0.3)), V((roll_.x + s * e, 26.4, 61.6)), 0.35, 1.9, m["trim"], tones=[1.1, 1.0])
        a, b = V((s * sx, sy - 1.3, sz + groove + 0.1)), V((s * sx, HOOK_Y + 0.4, 69.35))   # the chain
        links = 5
        for i in range(links):
            p, q = a.lerp(b, (i + 0.0) / links), a.lerp(b, (i + 1.0) / links)
            link(x, p, q, 0.42, 0.19, m["iron"], i % 2)
        x.pipe([b + V((0, 0.5, 0)), b + V((0, -0.35, 0)), b + V((0, -1.0, -0.15)), b + V((0, -1.25, -0.8)), b + V((0, -0.75, -1.25))], 0.27, m["raw"], 5, 0.5, 1, tones=[1.0, 1.25])
    return [x.done()]


def link(x, a, b, half, bar, mat, turned):
    """A chain's link from a to b, longer than the two by its bars."""
    a, b = V(a), V(b)
    ex, ey, d = wk._axes(b - a, (0, 0, 1))
    u, l = (ex if turned else ey), (b - a).length / 2 + bar
    mid = (a + b) / 2
    path = [mid + u * half * p + d * (l - half * 0.8) * q + d * half * 0.8 * r for p, q, r in
            ((1, -1, 0), (1, 1, 0), (0.62, 1, 0.8), (-0.62, 1, 0.8), (-1, 1, 0), (-1, -1, 0), (-0.62, -1, -0.8), (0.62, -1, -0.8))]
    rings, _ = wk._sweep(path + path[:2], [bar * 1.1] * 10, 3)
    x.loft(rings[1:9] + [rings[1]], mat, (False, False), shade=1.25)


def build_side(m, t):
    """The bulwarks' outside: straps over the plates' seams, tyres on ropes, the way aboard on the right, the bitts."""
    parts, x = [], Mould("straps")
    for s in (-1, 1):
        for z in (-54.0, -22.5, 8.5, 39.5):
            if s < 0 and z == 8.5:
                continue
            f, g = t.side(z, BELT + 0.2, s), t.side(z, t.top(z) - 1.5, s)
            x.bar(f.at + f.out * 0.12, g.at + g.out * 0.02, 1.7, 0.66, m["trim"], f.out, tones=[0.98, 1.08])
            for i in range(4):
                for u in (-0.5, 0.5):
                    x.rivet(f.at.lerp(g.at, 0.12 + 0.25 * i) + f.out * 0.40 + f.across * u, f.out, m["trim"], 0.3, 1.35)
    parts.append(x.done())
    for s, zs in TYRES.items():
        for z in zs:
            parts += lit(fender(f"fender{s}{z}", m, t.side(z, BELT - 1.7, s), 3.3, t.side(z, t.top(z) - 0.5, s).at), 1.05, m["rubber"])
    # The way aboard: rungs outside down to the water and inside to the floor, two bent rails over the rim to hold on to.
    x, s, w = Mould("ladder"), -1, 2.3
    top = t.top(LADDER_Z)
    o, i = t.side(LADDER_Z, top, s).at.x + s * 1.75, s * (HOLD + 0.5)
    for e in (-1, 1):
        z = LADDER_Z + e * w
        x.pipe([(o, 0.4, z), (o, top + 5.0, z), (i, top + 5.0, z), (i, FLOOR, z)], 0.34, m["trim"], 7, 2.4, 3, tones=[0.95, 1.25])
        x.bar((o, 6.2, z), (s * (t.plan.half(z) - 0.1), 6.2, z), 0.5, 0.7, m["trim"])
        x.box(Frame((i, FLOOR, z), "+y", "+z"), 0.9, 1.3, 0.35, m["trim"], 0.0)
    for y in (1.4, 4.2, 7.0, 11.4, 14.2, 17.0):
        x.turned((o, y, LADDER_Z - w), "+z", [(0, 0.27), (2 * w, 0.27)], m["raw"], 6, (False, False), tones=[1.0, 1.0])
    for y in (9.2, 13.6, 16.2):
        x.turned((i, y, LADDER_Z - w), "+z", [(0, 0.27), (2 * w, 0.27)], m["raw"], 6, (False, False), tones=[1.0, 1.0])
    x.box(Frame((s * (HALF + t.lean), top - 0.05, LADDER_Z), "+y", "+z"), 3.0, 2 * w - 0.5, 0.35, m["trim"], 0.1, tone=1.4)      # a tread on the rim
    lit(parts, 0.72, m["rope"])
    parts.append(x.done())
    for s in (-1, 1):
        parts += bitts(f"bitts{s}", m, t.rail(33.0, s) - V((s * 0.1, 0.05, 0)), "+z", 0.85)
        parts += bitts(f"bitts_aft{s}", m, t.rail(-57.5, s) - V((s * 0.1, 0.05, 0)), "+z", 0.85)
    x, c = Mould("mooring"), t.rail(33.0, -1) + V((0, 0.9, -1.25))                                                    # a line made fast on the right one
    for k in range(3):
        x.turned(c + V((0, 0.42 * k, 0)), "+y", [(-0.22, 0.95), (0.0, 1.3), (0.22, 0.95)], m["rope"], 9, (False, False), tones=[0.6, 0.72, 0.6])
    x.pipe([c + V((-0.9, 0.2, 0)), c + V((-1.9, -0.2, 0.3)), c + V((-2.0, -5.0, 0.5)), c + V((-1.9, -8.4, 0.9))], 0.24, m["rope"], 5, 0.8, tones=[0.7, 0.7])
    parts.append(x.done())
    return parts


def build_bow(m, t):
    """The two posts the ramp stands between, the hull's strake and rim carried round them, a cathead with the hoist's sheave on each."""
    parts, x = [], Mould("posts")
    (xa, xb), (za, zb), y0 = POST_X, POST_Z, SILL - 0.8
    g = lambda y: 0.6 * (y - y0) / (POST_TOP - y0)
    # On the inner face nothing may stand out into the ramp's opening: what lies under something else there goes back by deep.
    q = lambda y, s, e=0.0, deep=0.0: [V((s * u, y, w)) for u, w in ((xa + deep, za + g(y) - e), (xb - g(y) + e, za + g(y) - e), (xb - g(y) + e, zb - 0.5 * g(y) + e),
                                                                     (xa + deep, zb - 0.5 * g(y) + e))]
    for s in (-1, 1):
        ys = (y0, 3.3 + 4.0, 13.5, 21.0, POST_TOP)
        for lo, hi in zip(ys, ys[1:]):
            lo_, hi_ = q(lo, s, 0.0, 0.14), q(hi, s, 0.0, 0.14)
            for e in range(4):
                a, b, c, d = lo_[e], lo_[(e + 1) % 4], hi_[(e + 1) % 4], hi_[e]
                a, b, c, d = (a, b, c, d) if s < 0 else (b, a, d, c)
                wk._facet(x, a, b, c, d, m["hull"], 40.0, (PLATES[0] + 0.05, PLATES[1] - 0.08), tuple(wk._mul(bulwark_tone(p, POST_TOP + 2), 1.12) for p in (a, c)))
        for lo, hi, e, k in ((y0 - 0.1, y0 + 1.5, 0.35, 1.0), (BELT - 1.8, BELT, 0.45, 1.1), (18.6, 20.0, 0.25, 1.05), (27.65, 29.0, 0.55, 1.1)):   # the shoe, the strake, a band, the rim
            a, b = q(lo, s, e, 0.07), q(hi, s, e, 0.07)
            x.loft([a, b], m["trim"], tones=[0.9 * k, 1.12 * k], caps_tone=(0.8, 1.2))
            if lo == BELT - 1.8:                            # the worn line goes on round the post
                a, b = q(hi - 0.5, s, e + 0.05), q(hi + 0.04, s, e - 0.12)
                x.loft([a, b], m["raw"], tones=[1.05, 1.12])
        for i in range(8):
            y = y0 + 6.3 + 2.4 * i
            if abs(y - 19.3) > 1.2 and y < 27:
                for u in (xa + 0.45, xb - g(y) - 0.45):
                    x.rivet((s * u, y, zb - 0.5 * g(y)), "+z", m["hull"], 0.32, 1.7)
        # The cathead: the sheave stands high between two narrow cheeks on the post's cap and reaches out over the bow.
        sx, sy, sz = s * SHEAVE[0], SHEAVE[1], SHEAVE[2]
        x.box(Frame((s * (xa + xb) / 2, 28.95, sz - 1.9), "+y", "+z"), xb - xa + 0.1, 6.4, 0.75, m["trim"], 0.15, tone=1.15)
        cheek = ((-4.6, 29.5), (1.7, 29.5), (1.35, sy + 0.2), (0.8, sy + 1.15), (-0.2, sy + 1.4), (-1.1, sy + 0.9), (-1.7, sy - 0.4))
        for u in (-1.75, 1.05):
            x.loft([[V((sx + u + w, y, sz + z)) for z, y in cheek] for w in (0.0, 0.7)], m["trim"], side=[0.9, 1.2, 1.3, 1.35, 1.35, 1.2, 1.05], caps_tone=(1.1, 1.1))
        x.turned((sx - s * 1.85, sy, sz), (s, 0, 0), [(0, 0.9), (0.15, 0.9), (0.15, 0.6), (3.6, 0.6), (3.6, 1.05), (4.15, 1.05), (4.2, 0.6), (4.55, 0.55)], m["raw"], 8,
                 tones=[1.0, 1.0, 0.8, 0.8, 1.1, 1.25, 1.1, 1.2])
        for i in range(6):                                  # the depth marks: how deep it is before the ramp goes down
            y = 7.4 + 2.2 * i + (1.6 if i > 4 else 0)
            if i in (1,):
                continue
            x.box(Frame((s * 16.8, y + 3.4, zb - 0.5 * g(y + 3.4) - 0.03), "+z"), (1.8 if i % 2 else 1.05), 0.55, 0.09, m["accent"], 0.0, tone=0.62 * wk._off(0.15))
    for u in (-9.6, 0.0, 9.6):                              # the hinge's lugs on the sill, low enough for the lowered ramp to lie over them
        for e in (-1.7, 1.7):
            x.loft([[V((u + e + w, y, z)) for z, y in ((64.2, 4.6), (66.3, 4.6), (67.0, 5.3), (66.6, 6.0), (64.6, 6.6))] for w in (-0.4, 0.4)], m["trim"], side=[1.0, 1.1, 1.2, 1.2, 1.1])
    x.turned((-14.6, FLOOR - 1.35, 65.7), "+x", [(0, 0.5), (29.2, 0.5)], m["raw"], 8)
    parts.append(x.done())
    return parts + lamp("bow_lamp", m, BOW_LAMP, (-0.1, -0.25, 1), (18.2, 29.6, 63.4), 1.25)
