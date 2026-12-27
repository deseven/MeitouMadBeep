"""Builds the Pelican in Blender (headless) and writes the game meshes: the barge yard's landing boat, the Dugong's little sister. A short, deep,
round-cornered tub of brown plate with its bow cut out: that piece, with the hull's own strake and rolled rim, hangs between two heavy posts as the ramp.
The rim runs low along the open hold and rises to both ends. The ramp's two hoisting ropes come up out of the stern deck, run forward under the rims through
the frames and go over a great sheave on each post, where a short chain holds the ramp; so nothing crosses the hold, and with the ramp down the chains hang
from the posts (the game draws a lowered ramp longer, so what hangs on it belongs to the hull). On the stern deck a wheelhouse made for a bigger boat stands
from bulwark to bulwark, with a way through it to the kedge anchor, a funnel at either back corner, and before it the yard's twin poles over the ramp's winch.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_pelican.py -- <textures dir> <out dir>

Writes madbeep_pelican_body.mesh; the parts that move: _ramp (its origin on the hinge line's middle, lying along -z), _rudder (its origin on its stock,
RUDDER), _drum and _sheave (their axles through their origins along x: DRUM, SHEAVE; they turn with the ramp); the armour: _armour_scrap, _armour_plates and
_armour_plates_ramp (the shield on the ramp, its origin on the hinge, standing as on the closed ramp); madbeep_pelican_yard.material; with --picture <file> the
picture from above for the vehicle's window.

Game space (10 to a metre; x across, +x the left, y up, z forward): the physics box is 44 by 14 by 130, floating 9 deep: the water is at y 2. The hold is
free over its floor at y 7 for x +-19 and z -47..62, and between the posts for x +-15; the ramp is hinged at (0, 7, 65), 30 wide and 22 long.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import OUT_DIR, PICTURE, bake_vertex_ao, join, picture, placed, reset, tiled_material, write_tiled_materials
import bargekit as wk
from bargekit import *
import anchorkit
from mathutils import Euler, Vector as V, noise

PREFIX = "MadBeepPelicanYard"
KEEL, FLOOR = -7.0, 7.0                                     # the water is at 2
HALF, Z0, Z1 = 21.0, -72.0, 66.0
BELT, RIM = 9.5, 18.5                                       # the strake lies level; the rim rises by up(z) towards the ends
BOW_RISE, STERN_RISE = 10.5, 6.0
AFT, AFT_Z = 17.0, -47.0                                    # the stern deck: its height, its front edge
RAMP_W, RAMP_L, HINGE = 30.0, 22.0, (0.0, FLOOR, 65.0)
CLOSED = (-math.pi / 2, 0, math.pi)                         # Blender's turn that stands the ramp up on its hinge
SILL = 5.4                                                  # the lip under the ramp
HOLD = 19.05                                                # nothing stands further in than this over the hold's floor
RIBS = (-38.0, -22.5, -7.0, 8.5, 24.0, 39.5, 54.5)          # the bulwark's frames
CROSS = (-22.5, 8.5, 39.5)                                  # the irons across the floor
PAINT = (0.245, 0.262, 0.282)                                # the house's: an old blue-grey
HOUSE = (-19.4, 19.4, -66.6, -51.2)                         # from bulwark to bulwark
DOOR, BACK = (9.4, 14.6), (4.6, 9.8)                        # the way through it: in its front and in its back, from x to x
SEAT = (0.0, 20.4, -61.4)                                   # the coxswain's point (Pelican.cs)
MAST_Z, MAST_TOP, POLE_X = -49.1, 49.0, 4.6
POST_X, POST_Z, POST_TOP = (15.1, 18.7), (61.2, 68.2), 29.8
SHEAVE, SHEAVE_R = (16.9, 32.9, 66.5), 2.75                 # on each post (Pelican.cs)
DRUM = (0.0, 27.2, MAST_Z)                                  # the winch's (Pelican.cs)
HOOK_Y = 26.4                                               # where the chains hold the closed ramp
STACK = (13.2, -67.4, 46.5)                                 # x, z, top
YARD_LAMP, BOW_LAMP = (0.0, 43.4, -48.2), (21.0, 32.0, 66.0)  # their lenses (Pelican.cs)
SCREW, RUDDER = (0.0, -5.2, -61.5), (0.0, -0.6, -65.4)      # Pelican.cs
ROLLER, ROLLER_R = (-6.0, 25.7, -74.4), 0.85                # the kedge anchor's
LADDER_Z = 0.75                                             # the way aboard, over the right bulwark
TYRES = {-1: (-30.0, 25.0), 1: (-36.0, 17.0)}               # along each side
GAUGE = 8.4                                                 # where the wheels run
BOARDS = ((0.535, 0.645), (0.665, 0.755), (0.78, 0.885), (0.04, 0.17))  # the timber texture's sound boards, from u to u


# --- wear -----------------------------------------------------------------------------------------------------------------------------------

def spots(p, size, seed=0.0, tall=1.0):
    """Blotches of about size, 0 to 1; tall: how much longer they are upright."""
    return 0.5 + 0.5 * noise.noise(V((p[0] / size + seed, p[1] / size / tall, p[2] / size + seed * 0.7)))


def ramp(a, b, q):
    """0 at a, 1 at b, eased."""
    t = max(0.0, min(1.0, (q - a) / (b - a)))
    return t * t * (3 - 2 * t)


TAR, CRUST, RUN = (0.50, 0.50, 0.50), (1.42, 1.36, 1.24), (0.66, 0.565, 0.50)
CALM = (0.69, 0.945)                                        # the rows of the barges' sheet between its orange edges: plain brown plates
BARE = (0.46, 0.35, 0.275)                                  # the paint gone, down to the rusty iron


def side_tone(p):
    """The tub's side: tarred under the water, a pale crust where it ends, rust running down from the strake."""
    k = 1.16 + 0.22 * (spots(p, 7.0, 3.0) - 0.5)
    if p.y < 3.1:
        return wk._mul(TAR, k * (0.86 + 0.5 * ramp(0.55, 0.8, spots(p, 6.0, 9.0))))
    run = ramp(0.52, 0.74, spots(p, 2.6, 5.0, 7.0)) * ramp(3.4, 7.8, p.y)
    c = wk._mix((k, k, k), wk._mul(RUN, k), run)
    return wk._mix(c, wk._mul(CRUST, 0.8 + 0.5 * spots(p, 3.0, 1.0)), 0.75 * ramp(4.3, 3.3, p.y))


def bulwark_tone(p, top):
    """The bulwark's outside: dusty plate, rust running down from under the rim."""
    k = 1.02 + 0.26 * (spots(p, 8.0, 6.0) - 0.5)
    run = ramp(0.5, 0.72, spots(p, 2.4, 2.0, 8.0)) * ramp(top - 8.0, top - 1.5, p.y)
    return wk._mix((k, k, k), wk._mul(RUN, k), run)


def inner_tone(p):
    """Its inside: scraped by loads to a man's hips, dark under the rim, dust at its foot."""
    h = p.y - FLOOR
    k = 1.36 + 0.4 * (spots(p, 6.0, 4.0) - 0.5) - 0.2 * ramp(7.0, 12.0, h)
    scrape = 0.4 * ramp(0.55, 0.75, spots((p.x, p.y * 3.0, p.z), 5.0, 7.0)) * ramp(8.0, 4.0, h)
    return wk._mul((1.0, 1.0, 1.0), k + scrape)


def rubbed(p):
    """The strake's edge, scraped along quays."""
    return wk._mul((1.18, 1.13, 1.06), 0.62 + 0.75 * spots(p, 4.0, 8.0))


def painted(p, low, seed=0.0, k=1.0, foot=2.4):
    """Old paint: sound in the middle of a wall, gone at its foot and in patches."""
    gone = 0.95 * ramp(foot, 0.0, p.y - low) ** 1.4 + 0.85 * ramp(0.60, 0.76, spots(p, 5.0, 11.0 + seed)) + 0.5 * ramp(0.60, 0.76, spots(p, 2.6, 17.0 + seed, 3.0))
    c = k * (1.0 + 0.24 * (spots(p, 7.0, 13.0 + seed) - 0.5))
    return wk._mix((c, c, c), wk._mul(BARE, k), min(1.0, gone))


def slope(z, a, b, r):
    """0 before a, 1 past b, a straight line between them, its two bends rounded over r to either side."""
    bend = lambda q: 0.0 if q < -r else q if q > r else (q + r) ** 2 / (4 * r)
    return (bend(z - a) - bend(z - b)) / (b - a)


def lit(parts, k, *only):
    """The parts with their tones times k (a number or one each for red, green and blue); only: just the faces of these materials."""
    names = {e.name for e in only}
    for ob in flat(parts):
        tone, mats = ob.data.attributes["tone"].data, [e.name for e in ob.data.materials]
        for face in ob.data.polygons:
            if not names or mats[face.material_index] in names:
                for i in face.loop_indices:
                    tone[i].vector = wk._mul(tuple(tone[i].vector), k)
    return parts


def plank(x, mat, a, b, w, thick=0.5, up=(0, 1, 0), cuts=(), tone=None, shade=1.0, board=None, ends=False):
    """A board from a to b (the middle line of its top), its grain along it; cuts: how far from a its top is divided, for tone(point) to change along it;
    ends: whether its sawn ends are seen."""
    a, b, up = V(a), V(b), V(up).normalized()
    long, d = (b - a).length, (b - a).normalized()
    e = up.cross(d).normalized() * (w / 2)
    u0, u1 = board or RNG.choice(BOARDS)
    u0, u1 = (u1, u0) if RNG.random() < 0.5 else (u0, u1)
    s, v0, k = [0.0, *[c for c in cuts if 0.3 < c < long - 0.3], long], RNG.random(), shade * wk._off(0.07)
    x.new()
    x.shift = (0.0, 0.0)
    tops = []
    for q in s:
        p = a + d * q
        tops.append((p, wk._mul(tone(p) if tone else 1.0, k), v0 + q / mat["tile"]))
    for (p, c, v), (q, f, g) in zip(tops, tops[1:]):
        x.face([p - e, p + e, q + e, q - e], mat, [(u0, v), (u1, v), (u1, g), (u0, g)], [c, c, f, f], up)
    for o in (-1, 1):
        p, q = a + e * o, b + e * o
        x.face([p, q, q - up * thick, p - up * thick], mat, [(u0, v0), (u0, v0 + long / mat["tile"]), (u1, v0 + long / mat["tile"]), (u1, v0)], 0.4 * k, e * o)
    for p, way in ((a, -d), (b, d)) if ends else ():
        x.face([p - e, p + e, p + e - up * thick, p - e - up * thick], mat, [(u0, v0), (u1, v0), (u1, v0 + thick / mat["tile"]), (u0, v0 + thick / mat["tile"])], 0.7 * k, way)


def sheet(x, plan, inset, zs, us, y, mat, tone, uv=None, out=(0, 1, 0)):
    """A level face inside an outline (Plan) between the heights along: zs, and us as shares of the half width; y a number or a function of the point."""
    high = y if callable(y) else (lambda q: y)
    at = lambda u, z: (lambda q: V((q.x, high(q), q.z)))(V((plan.x + u * plan.half(z, inset), 0.0, z)))
    for za, zb in zip(zs, zs[1:]):
        for ua, ub in zip(us, us[1:]):
            q = [at(ua, za), at(ub, za), at(ub, zb), at(ua, zb)]
            x.face(q, mat, [uv(e) for e in q] if uv else None, [tone(e) for e in q] if callable(tone) else tone, out)


def steps(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


# --- the tub --------------------------------------------------------------------------------------------------------------------------------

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


# --- the stern ------------------------------------------------------------------------------------------------------------------------------

def build_bulkhead(m, t):
    """The stern deck's front, set back under the deck's edge so that nothing stands into the hold: the two doors to the engines, the ladder."""
    parts = wk.deck("aft", m, t, AFT, Z0, AFT_Z, bulkheads=(False, False))
    lit(parts, (0.98, 1.06, 1.08))
    x, h, back = Mould("bulkhead"), t.plan.half(AFT_Z, t.thick - 0.1), AFT_Z - 1.15
    for xa, xb in ((-h, -h / 3), (-h / 3, h / 3), (h / 3, h)):
        wk._facet(x, (xa, FLOOR - 0.1, back), (xb, FLOOR - 0.1, back), (xb, AFT, back), (xa, AFT, back), m["hull"], 40.0, PLATES, (1.45, 1.25), u=xa / 40.0)
    x.box(Frame((0, AFT - 0.5, AFT_Z - 0.75), "+z"), 2 * h + 0.5, 1.1, 0.75, m["trim"], 0.18, tone=1.2)
    for u in (-17.0, -3.2, 9.0, 16.2):
        x.box(Frame((u, (FLOOR + AFT) / 2 - 0.6, back - 0.05), "+z"), 0.9, AFT - FLOOR - 1.0, 1.05, m["trim"], 0.12, tone=1.0)
    parts.append(x.done())
    for i, u in enumerate((-10.1, 2.9)):
        parts += lit(leaf(f"engine_door{i}", m, Frame((u, FLOOR + 0.5, back + 0.1), "+z"), 9.8, 8.3, 0.7, ribs=1, mat=m["hull"]), 1.55, m["hull"])
        x = Mould(f"dogs{i}")
        x.bar((u - 2.4, FLOOR + 4.7, AFT_Z - 0.37), (u + 2.4, FLOOR + 4.7, AFT_Z - 0.37), 0.5, 0.8, m["raw"], tones=[1.0, 1.0])
        x.turned((u, FLOOR + 4.7, AFT_Z - 0.6), "+z", [(0, 0.7), (0.4, 0.7), (0.55, 0.4)], m["raw"], 8)
        for e in (-4.9, 4.9):
            for y in (2.0, 6.6):
                x.turned((u + e, FLOOR + y, AFT_Z - 0.45), "+y", [(0, 0.4), (1.5, 0.4)], m["iron"], 7, tones=[1.2, 1.2])
        parts.append(x.done())
    x = Mould("ladder_aft")
    for e in (-1, 1):
        u = 12.6 + e * 2.2
        x.pipe([(u, FLOOR, AFT_Z - 0.4), (u, AFT + 6.6, AFT_Z - 0.4), (u, AFT + 6.6, AFT_Z - 2.6), (u, AFT, AFT_Z - 2.6)], 0.36, m["trim"], 7, 1.5, 3, tones=[0.95, 1.25])
    for i in range(4):
        x.turned((12.6 - 2.2, FLOOR + 1.6 + 2.05 * i, AFT_Z - 0.4), "+x", [(0, 0.27), (4.4, 0.27)], m["raw"], 6, (False, False), tones=[1.0, 1.0])
    parts.append(x.done())
    return parts


def build_house(m, t):
    """The wheelhouse in its one old paint, with its helm and its funnels: its floor is high enough for the coxswain to look over the closed ramp."""
    x0, x1, z0, z1 = HOUSE
    floor, sill, head, r, thick = SEAT[1], SEAT[1] + 6.8, SEAT[1] + 14.6, 4.0, 0.8
    plan = Plan(x1, z0, z1, r, r, step=3.2)
    doors = [("front", *DOOR), ("back", *BACK)]
    pts = plan.points([("front", 2.9), ("front", 4.4), ("front", DOOR[0]), ("front", DOOR[1]), ("back", BACK[0]), ("back", BACK[1])])
    room = lambda o, y, px, nz: o * (0.35 if 0 < o < 1 and y <= sill and nz > 0.9 and abs(px) < 3.0 else 1.0)      # the sill's rail makes room for the winch
    n, x, paint = len(pts), Mould("house"), m["house"]
    gap = lambda i: any(wk._in(d, pts[i], pts[(i + 1) % n]) for d in doors)

    def skin(rows, skip=None, round_=pts):
        """rows: [(out, y, material of the span that follows, tone)]; tone: a number or a function of the point."""
        rings = [[V((px + nx * room(o, y, px, nz), y, pz + nz * room(o, y, px, nz))) for px, pz, nx, nz in round_] for o, y, *_ in rows]
        x.new()
        for j in range(len(rows) - 1):
            mat, tone = rows[j][2], rows[j][3]
            for i in range(len(round_)):
                if skip and skip(i):
                    continue
                e = (i + 1) % len(round_)
                q = [rings[j][i], rings[j + 1][i], rings[j + 1][e], rings[j][e]]
                x.face(q, mat, None, [tone(p) for p in q] if callable(tone) else tone)

    old = lambda p: painted(p, AFT, k=1.04)
    shade = lambda p: painted(p, floor, 4.0, 0.66, 1.2)
    skin([(0.0, y, paint, old) for y in (AFT - 0.1, AFT + 1.0, AFT + 2.4, AFT + 4.6, AFT + 6.8, sill - 1.5)] + [(0.0, sill - 1.3, m["trim"], 0.8)], gap)
    skin([(0.0, sill - 1.35, m["trim"], 0.85), (0.75, sill - 1.2, m["trim"], 1.05), (0.95, sill - 0.55, m["trim"], 1.25), (0.6, sill, m["trim"], 1.32), (-thick, sill, m["trim"], 0.9),
          (-thick, sill - 0.6, paint, shade), (-thick, floor, paint, shade)], gap)
    x.new().face([V((px - nx * (thick - 0.05), floor + 0.01, pz - nz * (thick - 0.05))) for px, pz, nx, nz in pts], m["deck"], None, 0.8, (0, 1, 0))
    for (side, a, b), z, s in zip(doors, (z1, z0), (1, -1)):                                     # each door's frame, step and sill
        for u in (a, b):
            e = 0.45 if u == a else -0.45
            x.box(Frame((u - e, floor - 3.4, z - s * 0.36), "+y", (0, 0, s)), 1.1, 1.5, head - floor + 3.5, m["trim"], 0.0, (False, False), tone=1.1)
        for y, za, zb, w in ((AFT + 1.7, -0.8, 1.9, b - a - 0.7), (floor - 0.06, -0.9, -0.05, b - a - 0.84)):
            x.box(Frame(((a + b) / 2, AFT - 0.1, z + s * (za + zb) / 2), "+y", "+z"), w, zb - za, y - AFT + 0.1, m["trim"], 0.12, tone=1.15)
    leaf_ = Frame((DOOR[0] - 0.35 - 2.55, floor + 0.2, z1 + 0.2), "+z")                          # the front door's leaf, hooked back against the wall
    x.box(leaf_, 4.9, 7.4, 0.4, paint, 0.0, (False, False), v=3.7, tone=0.7)
    vs, own = (0.0, 0.8, 2.6, 5.0, 6.8, 7.4), lambda p: wk._mix(painted(p, floor + 0.2, 9.0, 0.98, 1.6), BARE, 0.8 * ramp(floor + 6.6, floor + 7.6, p.y))
    x.new()
    for va, vb in zip(vs, vs[1:]):
        for ua, ub in ((-2.45, 0.0), (0.0, 2.45)):
            q = [leaf_.p(ua, va, 0.4), leaf_.p(ub, va, 0.4), leaf_.p(ub, vb, 0.4), leaf_.p(ua, vb, 0.4)]
            x.face(q, paint, None, [own(p) for p in q], leaf_.out)
    for v in (1.7, 5.7):                                    # its two hinges
        x.bar(leaf_.p(2.5, v, 0.5), leaf_.p(-1.2, v, 0.5), 0.7, 0.26, m["trim"], leaf_.out, tones=[1.2, 1.0])

    def post(px, pz, nx, nz, w):                            # its paint gone at its foot and its head
        f = Frame((px - nx * 0.42, sill - 0.1, pz - nz * 0.42), "+y", (nx, 0, nz))
        ys = (0.0, 0.7 + 0.8 * RNG.random(), 5.2 + 1.2 * RNG.random(), head - sill + 0.2)
        x.loft([[f.p(u * w / 2, v * 0.625, y) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for y in ys], paint, (False, False),
               tones=[wk._mul(BARE, 0.95), 0.95 * wk._off(0.05), 0.92, wk._mul(BARE, 1.2)])
    for want in ((-11.4, z1), (-4.9, z1), (4.4, z1), (-9.6, z0), (-1.8, z0), (15.0, z0)):        # the roof's posts, and one in every round corner
        i = min(range(n), key=lambda q: math.dist(pts[q][:2], want))
        px, pz, nx, nz = pts[i]
        post(px, pz, nx, nz, 1.25)
    for sx in (-1, 1):
        for sz in (-1, 1):
            i = min(range(n), key=lambda q: abs(pts[q][2] - sx * 0.707) + abs(pts[q][3] - sz * 0.707))
            px, pz, nx, nz = pts[i]
            post(px, pz, nx, nz, 1.7)
    skin([(-thick, head + 0.9, paint, 0.5), (-thick, head, m["trim"], 0.8), (0.14, head, paint, 0.8), (0.14, head + 0.9, None, 1.0)])
    over, roof = 2.2, head + 2.0                                                                  # the roof: a deep edge in the house's paint, a rolled lip, plates trodden bare
    lid = Plan(x1 + over, z0 - over, z1 + over, r + over, r + over, step=3.2)
    edge = lid.points()
    drips = lambda p: ramp(0.52, 0.74, spots(p, 2.8, 31.0, 6.0))
    fascia = lambda p: wk._mix(painted(p, head - 5.0, 7.0), BARE, min(1.0, 0.75 * ramp(roof - 1.2, roof - 0.3, p.y) + 0.8 * drips(p)))
    skin([(-over - thick, head + 0.55, paint, 0.42), (0.0, head + 0.45, paint, fascia), (0.0, head + 1.0, paint, fascia), (0.0, roof - 0.42, m["trim"], 1.0), (0.34, roof - 0.32, m["trim"], 1.25),
          (0.2, roof + 0.1, m["trim"], 1.32), (-0.75, roof + 0.1, m["trim"], 0.9), (-0.8, roof - 0.5, None, 1.0)], None, edge)
    zs = [lid.z0 + 0.62, lid.z0 + 1.6, lid.z0 + 3.0, lid.z0 + 5.0] + steps(lid.z0 + 7.4, lid.z1 - 7.4, 2) + [lid.z1 - 5.0, lid.z1 - 3.0, lid.z1 - 1.6, lid.z1 - 0.62]

    def tread(p):
        gone = 0.8 * ramp(0.58, 0.76, spots(p, 6.0, 21.0)) + 0.35 * ramp(9.5, 5.0, abs(p.x) + 0.8 * abs(p.z - (z0 + z1) / 2))
        k = 0.96 * (1.0 + 0.3 * (spots(p, 3.0, 23.0) - 0.5))
        return wk._mix((k, k, k), wk._mul(BARE, 1.1), min(0.92, gone))
    crown = lambda q: roof - 0.12 + 0.3 * (1 - (q.x / 22.0) ** 2) * (1 - ((q.z - (z0 + z1) / 2) / ((z1 - z0) / 2 + over - 0.62)) ** 4)          # level with the lip all round
    sheet(x, lid, 0.6, zs, steps(-1.0, 1.0, 14), crown, paint, tread)
    parts = [x.done()]
    parts += seat("cox", m, SEAT) + helm("helm", m, SEAT, z1 - 1.2)
    x = Mould("inside")
    x.box(Frame((-1.0, floor, z1 - 1.3), "+y", "+z"), 9.0, 0.9, 6.4, paint, 0.15, tone=0.62)                  # the dash
    x.box(Frame((-4.6, floor, SEAT[2] + 3.6), "+y", "+z"), 1.8, 4.0, 5.4, m["iron"], 0.15)
    for u, k in ((1.9, 0.62), (-2.2, 0.8)):
        x.turned((u, floor + 6.4, z1 - 1.3), "+y", [(0, k), (0.5, k), (0.62, k * 0.8)], m["raw"], 10, caps_mat=(None, m["accent"]), caps_tone=(1, 0.7))
    parts.append(x.done())
    for i, z in enumerate((2.2, 5.0)):
        parts += lever(f"lever{i}", m, (-4.6, floor + 5.4, SEAT[2] + z), (0.1, 3.6, 0.9 - i * 1.6))
    sx, sz, top = STACK
    for s in (-1, 1):
        parts += lit(stack(f"stack{s}", m, (s * sx, AFT, sz), top - AFT, 2.1, "-z", band=False), 1.2)
        x = Mould(f"collar{s}")
        x.turned((s * sx, roof - 1.7, sz), "+y", [(0, 2.1), (0.05, 3.0), (2.4, 3.0), (2.5, 2.1)], m["trim"], 12, (False, False), tones=[0.8, 1.05, 1.25, 1.1])
        x.turned((s * sx, 41.2, sz), "+y", [(0, 2.05), (0.05, 2.3), (1.5, 2.3), (1.55, 2.05)], m["accent"], 12, (False, False), tones=[0.5, 0.66, 0.66, 0.6])
        parts.append(x.done())
    e, y = 0.6, roof - 0.05
    parts += rail("roof_rail", m, [(x0 + e, y, z0 + e), (x0 + e, y, z1 - e), (x1 - e, y, z1 - e), (x1 - e, y, z0 + e)], 4.0, 10.0, size=0.36)
    parts += lit(roll("awning", m, (-0.6, y + 1.7, z0 + 3.2), "+x", 21.0, 1.7, m["canvas"]), 1.0, m["canvas"])
    parts += lit(crate("chest", m, (-15.4, y - 0.1, z1 - 8.0), (-10.0, y + 3.2, z1 - 2.2), m["wood"]), 0.8)
    return parts


def build_mast(m, t):
    """The twin poles out of their plated foot with the ramp's winch on it, a yard across them, a shroud to either rim, the lamp under the yard."""
    parts = twins("mast", m, (0, AFT, MAST_Z), MAST_TOP - AFT, foot=(16.0, 2.9, 7.4), apart=POLE_X * 2, r=1.0, yard=26.0)
    lit(parts, 1.6, m["hull"])
    x, y = Mould("hoist"), AFT + 7.4 + 0.6
    axle = V(DRUM)
    for s in (-1, 1):
        x.loft([[V((s * u, y - 0.1 + a, MAST_Z + b)) for a, b in ((0, -1.7), (0, 1.7), (2.4, 1.1), (3.1, 0.5), (3.1, -0.5), (2.4, -1.1))] for u in (2.55, 3.2)], m["trim"])
        x.turned((s * POLE_X, SEAT[1] + 14.6 + 0.5, MAST_Z), "+y", [(0, 1.0), (0.05, 1.75), (1.8, 1.75), (1.85, 1.0)], m["trim"], 10, (False, False),
                 tones=[0.8, 1.15, 1.25, 0.9])              # the roof holds the poles
        x.turned((s * POLE_X, MAST_TOP - 0.1, MAST_Z), "+y", [(0, 1.15), (0.5, 1.15), (0.9, 0.7)], m["trim"], 10, tones=[1.0, 1.2, 1.3])
        x.turned((s * POLE_X, MAST_TOP - 4.6, MAST_Z), "+y", [(0, 0.8), (0.05, 1.12), (1.3, 1.12), (1.35, 0.8)], m["accent"], 10, (False, False), tones=[0.5, 0.66, 0.66, 0.6])
        foot, high = t.rail(MAST_Z - 0.6, s), V((s * 12.2, MAST_TOP - 2.2, MAST_Z + 0.9))
        x.pipe([high, foot], 0.22, m["iron"], 5)
        x.turned(foot - V((0, 0.1, 0)), "+y", [(0, 0.75), (0.5, 0.75), (0.8, 0.4)], m["trim"], 8)
        low = foot.lerp(high, 0.12)
        x.turned(low, high - foot, [(0, 0.24), (0.1, 0.44), (2.0, 0.44), (2.1, 0.24)], m["raw"], 7)                # a rigging screw
    x.turned(axle - V((4.0, 0, 0)), "+x", [(0, 0.42), (8.0, 0.42)], m["raw"], 8)
    x.pipe([axle + V((-3.7, 0, 0)), axle + V((-3.7, 2.0, 1.4)), axle + V((-5.6, 2.0, 1.4))], 0.3, m["raw"], 6, 0.3)       # the crank
    for s in (-1, 1):                                       # the ropes go down into the foot
        x.pipe([axle + V((s * 1.1, -1.2, -0.9)), V((s * 1.1, y - 0.4, MAST_Z - 0.9))], 0.32, m["rope"], 6, tones=[0.7, 0.7])
    parts.append(x.done())
    return parts + lamp("yard_lamp", m, YARD_LAMP, (0, -0.35, 1), (0, MAST_TOP - 2.6, MAST_Z + 0.9), 1.7)


def build_aft(m, t):
    """On the stern deck and the stern: the engine room's ventilator, an oil drum, the kedge anchor's gear, the skeg and the shaft."""
    parts = cowl("cowl", m, (-12.4, AFT, -50.0), 6.2, 1.05, (0.8, 0, 0.6), m["trim"])
    x = Mould("oil")                                        # a drum of oil
    x.turned((-16.7, AFT, -49.4), "+y", [(0, 1.9), (0.15, 2.05), (1.9, 2.0), (2.0, 2.2), (2.3, 2.2), (2.4, 2.0), (3.9, 2.0), (4.0, 2.2), (4.3, 2.2), (4.4, 2.0), (6.0, 2.05), (6.15, 1.9),
             (6.0, 1.8)], m["patch"], 12, (False, True),
             tones=[0.7, 0.9, 1.0, 1.2, 1.25, 1.0, 1.0, 1.2, 1.25, 1.0, 1.1, 1.4, 0.9], caps_tone=(1, 1.0))
    parts.append(x.done())
    x, (rx, ry, rz) = Mould("kedge"), ROLLER
    y = t.top(Z0) - 0.1
    for s in (-1, 1):
        x.bar((rx + s * 1.5, y + 0.6, Z0 + 1.0), (rx + s * 1.5, ry + 0.2, rz - 0.6), 0.55, 1.7, m["trim"], tones=[1.1, 1.2])
        x.box(Frame((rx + s * 2.1, y, Z0 - 0.6), "+y", "+z"), 0.55, 2.6, 3.3, m["trim"], 0.12)
    x.turned((rx - 1.3, ry, rz), "+x", [(0, ROLLER_R), (0.4, ROLLER_R * 0.8), (2.2, ROLLER_R * 0.8), (2.6, ROLLER_R)], m["raw"], 10)
    x.turned((rx - 1.8, y + 1.9, Z0 - 0.6), "+x", [(0, 1.5), (0.3, 1.5), (0.3, 0.9), (3.3, 0.9), (3.3, 1.5), (3.6, 1.5)], m["iron"], 12)
    x.pipe([(rx + 2.4, y + 1.9, Z0 - 0.6), (rx + 3.2, y + 1.9, Z0 - 0.6), (rx + 3.2, y + 3.6, Z0 - 0.2), (rx + 4.4, y + 3.6, Z0 - 0.2)], 0.24, m["raw"], 6)
    sx, sy, sz = SCREW
    x.turned((sx, sy, sz + 0.4), "+z", [(0, 0.6), (0.8, 0.95), (3.0, 0.95), (3.1, 0.6), (18, 0.6)], m["iron"], 8, tones=[1.2] * 5)
    zs = (-57.6, -52.0, -44.0, -36.0)
    x.loft([[V((w, t.low(z) + 0.5, z)), V((-w, t.low(z) + 0.5, z)), V((-w * 0.8, min(t.low(z), lo), z)), V((w * 0.8, min(t.low(z), lo), z))]
            for z, w, lo in zip(zs, (0.7, 0.9, 0.9, 0.4), (-6.6, -7.2, -7.3, -7.1))], m["trim"], tones=[0.7] * 4)
    parts.append(x.done())
    x = Mould("runners")                                    # what it takes the beach on
    for u in (-12.0, 0.0, 12.0):
        zs = steps(-30.0, 60.0, 15)
        for a, b in zip(zs, zs[1:]):
            x.bar((u, t.low(a) - 0.1, a), (u, t.low(b) - 0.1, b), 1.5, 0.9, m["trim"], caps=(a == zs[0], b == zs[-1]), tones=[0.6 + 0.6 * ramp(0, 45, a), 0.6 + 0.6 * ramp(0, 45, b)])
    parts.append(x.done())
    links = []
    anchorkit.chain(links.append, "kedge_chain", (rx, y + 3.0, Z0 - 0.7), (rx, ry + ROLLER_R + 0.3, rz), "basic", m["iron"], 0.75)
    return parts + links


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

RIM_LINE, BOW_LINE = 23.0, 34.0                             # the plates' raised bulwark: to a man's shoulders along the hold, over his head by the posts
LOOPHOLE = (46.0, 50.5), (24.2, 25.6)                       # in the plates by the posts: along, up
SIGHT = (31.7, 33.3)                                        # the shutters' slits, before the coxswain's eyes


def slab(x, front, outs, thick, mat, tone, uv=None, skip=None, back=True, edge=1.25, sunk={}):
    """A bent plate: front: rows of points from low to high, outs: which way every column looks; tone(point); uv(row, column) in units; skip(row, column): the
    holes; back: whether its inside is seen; sunk: the rows that end in something else, where the bake is too dark for the whole plate, and by how much."""
    n, w = len(front) - 1, len(front[0]) - 1
    rear = [[p - o * thick for p, o in zip(row, outs)] for row in front]
    there = lambda j, i: 0 <= j < n and 0 <= i < w and not (skip and skip(j, i))
    x.new()
    for j in range(n):
        for i in range(w):
            if not there(j, i):
                continue
            ids, out = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)), outs[i] + outs[i + 1]
            f, b = [front[p][q] for p, q in ids], [rear[p][q] for p, q in ids]
            c = [wk._mul(tone(e), sunk.get(p, 1.0)) for e, (p, _) in zip(f, ids)]
            t = [tuple(v / mat["tile"] for v in uv(p, q)) for p, q in ids] if uv else None
            x.face(f, mat, t, c, out)
            if back:
                x.face(b, mat, t, [wk._mul(q, 0.85) for q in c], -out)
            mid = sum(f, V()) / 4
            for k, (p, q) in enumerate(((j - 1, i), (j, i + 1), (j + 1, i), (j, i - 1))):
                if not there(p, q):
                    d = (k + 1) % 4
                    x.face([f[k], f[d], b[d], b[k]], mat, None, [wk._mul(c[k], edge), wk._mul(c[d], edge), c[d], c[k]], (f[k] + f[d]) / 2 - mid)


def spread(a, b, step, *must):
    """Places from a to b no more than step apart, with those of must between them."""
    marks = [a, *sorted(q for q in must if a + 0.05 < q < b - 0.05), b]
    return [p + (q - p) * i / n for p, q in zip(marks, marks[1:]) for n in (max(1, math.ceil((q - p) / step - 1e-6)),) for i in range(n)] + [b]


def forged(seed):
    """An armour plate: dark bare iron, no two quite alike, browned here and there."""
    own = 0.9 + 0.2 * (seed * 0.37 % 1.0)
    def tone(p):
        k = own + 0.3 * (spots(p, 8.0, 40.0 + seed) - 0.5)
        return wk._mix((k, k, k), wk._mul((1.18, 0.90, 0.74), k), 0.8 * ramp(0.45, 0.75, spots(p, 7.0, 47.0 + seed)))
    return tone


def around(q):
    """The wheelhouse's wall, q units along it from the middle of its front, + to the left: (x, z, the way it looks)."""
    x1, z0, z1, r = HOUSE[1], HOUSE[2], HOUSE[3], 4.0
    s, q, a, c = (1 if q >= 0 else -1), abs(q), x1 - r, math.pi / 2 * r
    for long, at in ((a, lambda q: (q, z1, 0.0, 1.0)), (c, lambda q: (a + r * math.sin(q / r), z1 - r + r * math.cos(q / r), math.sin(q / r), math.cos(q / r))),
                     (z1 - z0 - 2 * r, lambda q: (x1, z1 - r - q, 1.0, 0.0)), (c, lambda q: (a + r * math.cos(q / r), z0 + r - r * math.sin(q / r), math.cos(q / r), -math.sin(q / r))),
                     (a, lambda q: (a - q, z0, 0.0, -1.0))):
        if q <= long:
            break
        q -= long
    px, pz, nx, nz = at(q)
    return px * s, pz, V((nx * s, 0, nz))


def shutter(x, a, b, y0, y1, mat, lift=0.8, seed=0.0):
    """A window's shutter from a to b along the wheelhouse's wall, a slit across it."""
    qs = spread(a, b, 2.0, a + 1.0, b - 1.0)
    wall = [around(q) for q in qs]
    ys = (y0, SIGHT[0], SIGHT[1], y1)
    slab(x, [[V((px, y, pz)) + n * lift for px, pz, n in wall] for y in ys], [n for *_, n in wall], 0.5, mat, forged(seed), lambda j, i: (qs[i], ys[j]), lambda j, i: j == 1 and 0 < i < len(qs) - 2)
    for i in (0, len(qs) - 1):                              # two straps, bent up under the roof
        px, pz, n = around(qs[i] + (1.0 if i == 0 else -1.0) * min(1.6, (b - a) / 4))
        x.bar(V((px, y0 + 0.9, pz)) + n * (lift + 0.1), V((px, y1 + 0.2, pz)) + n * (lift + 0.1), 0.9, 0.3, mat, n, tones=[1.25, 1.4])
        for y in (y0 + 1.5, SIGHT[1] + 1.0):
            x.rivet(V((px, y, pz)) + n * (lift + 0.25), n, mat, 0.34, 1.5)


def side_belt(m, t, s):
    """One side's belt: riveted plates along the bulwark, every second one lapped over its neighbours, with room for the tyres' ropes between them."""
    x, mat, low, high = Mould(f"belt{s}"), m["armour"], BELT + 0.35, lambda z: t.top(z) - 1.4
    ys = lambda z, e: (low - e, low + 0.45 * (high(z) - low), high(z) + e)
    joints = (-57.0, -46.5, -36.0, -25.5, -14.5, -4.0, 6.5, 17.0, 28.0, 38.5, 48.0, 58.5) if s > 0 else (-57.0, -43.5, -30.0, -18.0, -6.5, 8.0, 16.5, 25.0, 36.5, 48.0, 58.5)
    for i, (za, zb) in enumerate(zip(joints, joints[1:])):
        lift, lap, more, seed = (1.1, 1.45)[i % 2], 0.35 * (i % 2), 0.07 * (i % 2), RNG.uniform(0, 9)
        za, zb = za + (0.6 if za in TYRES[s] else -lap), zb - (0.6 if zb in TYRES[s] else -lap)
        zs = spread(za, zb, 4.0, za + 0.7, zb - 0.7)
        slab(x, [[t.side(z, ys(z, more)[j], s, lift).at for z in zs] for j in range(3)], [t.side(z, low, s).out for z in zs], lift + 0.02, mat, forged(seed),
             lambda j, i: (zs[i], ys(zs[i], more)[j]), back=False)
        for z in (za + 0.75, zb - 0.75):
            for j in range(5):
                f = t.side(z, low + 0.8 + (high(z) - low - 1.6) * j / 4, s, lift)
                x.rivet(f.at, f.out, mat, 0.36, 1.55)
    return x.done()


def breastworks(m, t, s):
    """One side's plates on the rim, with gaps before the ladder and the bitts: posts at their ends, knees between; the one at the bow slants up to its height
    and has a loophole."""
    x, mat = Mould(f"breastwork{s}"), m["armour"]
    line = lambda z: RIM_LINE if z < 30 else 18.9 + (BOW_LINE - 18.9) * slope(z, 36.9, 45.6, 1.2)
    for za, zb in ((-31.0, -1.2), (-0.9, 29.4), (36.9, 60.2)) if s > 0 else ((-31.0, -3.4), (4.9, 29.4), (36.9, 60.2)):
        seed, bow = RNG.uniform(0, 9), za > 30
        zs = spread(za, zb, 3.2, *((38.5, 41.0, 43.5, 44.6, *LOOPHOLE[0]) if bow else ()))
        foot = [t.side(z, BELT, s) for z in zs]
        sit = lambda i, y: foot[i].at + foot[i].out * (1.95 + 0.07 * (y - t.top(zs[i]))) + V((0, y - BELT, 0))
        between = lambda y, e: lambda z: min(max(y, t.top(z) + e), line(z) + e - 0.2)                 # a row at y, or where the plate is still or already there
        heights = [lambda z: t.top(z) - 0.1, *((between(LOOPHOLE[1][0], 0.0), between(LOOPHOLE[1][1], 0.1)) if bow else ()), line]
        rows = [[sit(i, y(z)) for i, z in enumerate(zs)] for y in heights]
        slab(x, rows, [f.out for f in foot], 0.6, mat, forged(seed), lambda j, i: (zs[i], rows[j][i].y),
             (lambda j, i: j == 1 and LOOPHOLE[0][0] - 0.1 < zs[i] < LOOPHOLE[0][1] - 0.1) if bow else None, sunk={0: 1.3, len(rows) - 1: 2.0})
        top = [rows[-1][i] - foot[i].out * 0.3 for i in range(len(zs))]
        past = lambda p, q: p + (p - q).normalized() * 0.07
        x.pipe([past(top[0], top[1]), *top[1:-1], past(top[-1], top[-2])], 0.45, m["trim"], 6, 0.0, 1, tones=[1.25, 1.25])
        for i in (len(zs) - 1,) if bow else (0, len(zs) - 1):
            if line(zs[i]) - t.top(zs[i]) > 2:
                less = 0.0 if i else 0.07                   # where two of them meet, one stands a little inside the other
                x.bar(rows[0][i] - foot[i].out * 0.3, top[i] - V((0, less, 0)), 1.1, 1.2 - 2 * less, m["trim"], foot[i].out, tones=[1.0, 1.25])
        for i in range(1, len(zs) - 1, 3):
            h = min(4.0, line(zs[i]) - t.top(zs[i]) - 0.5)
            if h > 1.5:
                a, b = rows[0][i] - foot[i].out * 0.6, foot[i].at + foot[i].out * 0.05
                b.y = a.y
                x.loft([[a + V((0, 0, w)), b + V((0, 0, w)), b + V((0, 0.5, w)), a + V((0, h, w))] for w in (-0.22, 0.22)], m["trim"], tones=[1.1, 1.1])
    return x.done()


def build_plates(m, t):
    """The yard's fitted armour: a belt along the bulwark, breastworks on its rim (to the shoulders along the hold, over a man's head by the posts), a shutter
    with a slit before every window of the wheelhouse. Nothing of it stands over the hold."""
    parts = [side(m, t, s) for s in (-1, 1) for side in (side_belt, breastworks)]
    x, mat = Mould("shutters"), m["armour"]
    for i, (a, b, y0) in enumerate(((-4.8, 4.2, 27.3), (4.7, 9.0, 28.4), (15.1, 21.3, 27.3), (21.7, 29.0, 27.3), (29.4, 34.8, 27.3), (46.8, 50.4, 27.3),
                                    (-11.2, -5.2, 27.3), (-21.3, -11.6, 27.3), (-29.0, -21.7, 27.3), (-34.8, -29.4, 27.3), (-50.6, -41.8, 27.3))):
        shutter(x, a, b, y0, 35.2, mat, seed=i * 1.7)
    shutter(x, DOOR[0] + 0.15, DOOR[1] - 0.15, SEAT[1] + 0.2, 34.9, mat, -0.25, 5.0)                    # the door's
    return parts + [x.done()]


def build_ramp_plate(m):
    """The fitted armour's shield on the ramp's outside, over its straps and below the ears its chains hold it by. It stands as on the closed ramp, its origin on
    the hinge's middle (Pelican.cs turns it with the ramp)."""
    x, mat = Mould("ramp_plate"), m["armour"]
    v0, v1 = 3.3, 16.5
    for i, (a, b, d, more) in enumerate(((-14.2, -4.6, 3.0, 0.0), (4.6, 14.2, 3.0, 0.0), (-5.0, 5.0, 3.35, 0.07))):
        us, vs = spread(a, b, 3.4), (v0 - more, v0 + 4.4, v0 + 8.8, v1 + more)
        slab(x, [[V((u, v, d)) for u in us] for v in vs], [V((0, 0, 1))] * len(us), 0.7, mat, forged(20.0 + i), lambda j, k: (us[k], vs[j]))
        for u in (a + 0.8, b - 0.8):
            for j in range(6):
                x.rivet((u, v0 + 0.8 + (v1 - v0 - 1.6) * j / 5, d), "+z", mat, 0.38, 1.55)
    for v in (v0 + 0.5, v1 - 0.5):
        x.bar((-14.0, v, 2.35), (14.0, v, 2.35), 0.9, 0.5, m["trim"], (0, 1, 0))
    return [x.done()]


def hung(x, m, t, s, z, w, low, high, kind, tilt=0.0):
    """One piece of the scrap: hung outside the bulwark by two bent irons over the rim, w wide round z, from low to high."""
    f = t.side(z, BELT, s)
    c, k = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    mid = (low + high) / 2
    spot = lambda u, y, d=0.0: f.at + f.across * (u * c - (y - mid) * k) + f.out * (2.75 + d) + V((0, mid + u * k + (y - mid) * c - BELT, 0))
    piece(x, m, kind, spot, f.out, f.across, w, low, high)
    for u in (-w * 0.32, w * 0.32):                         # the irons
        rim = t.top(z + (f.across.z * u))
        a = [spot(u, rim - 2.2, 0.36), spot(u, rim + 0.45, 0.32), f.at + f.across * u + f.out * -0.35 + V((0, rim + 0.4 - BELT, 0)), f.at + f.across * u + f.out * -0.4 + V((0, rim - 1.5 - BELT, 0))]
        for p, q in zip(a, a[1:]):
            up = f.out if abs((q - p).normalized().y) > 0.6 else (0, 1, 0)
            x.bar(p, q, 1.1, 0.32, m["trim"], up, tones=[1.2, 1.3])


def piece(x, m, kind, spot, out, across, w, low, high):
    """A piece of scrap in its own plane: spot(across, height, out) -> point."""
    h, mid, seed = high - low, (low + high) / 2, RNG.uniform(0, 30)
    us, ys = spread(-w / 2, w / 2, 3.2), spread(low, high, 3.2)
    grid = lambda us, ys, d=lambda u: 0.0: [[spot(u, y, d(u)) for u in us] for y in ys]
    if kind == "sheet":                                     # corrugated
        us = [-w / 2 + w * i / round(w / 0.75) for i in range(round(w / 0.75) + 1)]
        tone = lambda p: painted(p, low - 1.0, seed, 0.95, 0.5)
        slab(x, grid(us, (low, mid, high), lambda u: 0.32 * math.cos(math.pi * (u + w / 2) / 0.75)), [out] * len(us), 0.12, m["zinc"], tone, back=True)
    elif kind == "boards":
        n = round(w / 2.6)
        for i in range(n):
            u, cut = -w / 2 + w * (i + 0.5) / n, RNG.uniform(-0.9, 0.5)
            plank(x, m["timber"], spot(u, low + cut * 0.6), spot(u, high + cut), w / n - 0.2, 0.55, out, shade=RNG.uniform(0.62, 0.95), ends=True)
            plank(x, m["timber"], spot(u, low + cut * 0.6, -0.55), spot(u, high + cut, -0.55), w / n - 0.06, 0.1, -out, shade=0.6)
        for y in (low + h * 0.2, low + h * 0.72):
            x.bar(spot(-w / 2 + 0.2, y, 0.22), spot(w / 2 - 0.2, y, 0.22), 1.1, 0.4, m["trim"], out, tones=[1.2, 1.2])
    elif kind == "door":                                    # a lorry's, its window empty
        cols, rows = spread(-w / 2, w / 2, 3.2, -w / 2 + 1.5, w / 2 - 1.5), [low, low + h * 0.3, high - 5.0, high - 1.2, high]
        slab(x, grid(cols, rows), [out] * len(cols), 0.6, m["old"], lambda p: painted(p, low, seed, 0.95, 3.0), skip=lambda j, i: j == 2 and 0 < i < len(cols) - 2)
        x.bar(spot(w / 2 - 3.2, high - 6.0, 0.45), spot(w / 2 - 1.2, high - 6.0, 0.45), 0.5, 0.4, m["raw"], out)
    elif kind == "end":                                     # a boiler's end
        x.turned(spot(0, mid, -0.5), out, [(0.0, h / 2), (0.5, h / 2), (0.95, h / 2 - 0.5), (1.5, h * 0.3), (1.7, 0.6)], m["raw"], 16, tones=[0.7, 0.9, 1.0, 0.95, 0.9],
                 caps_tone=(0.6, 0.9))
        for i in range(12):
            a = math.tau * i / 12
            x.rivet(spot((h / 2 - 0.85) * math.cos(a), mid + (h / 2 - 0.85) * math.sin(a), 0.68), out, m["raw"], 0.34, 1.5)
    else:                                                   # a hull's plate, burnt out where it was convenient
        edge = lambda u, y: spot(u, y - (1.6 * ramp(w * 0.1, w * 0.5, u) if y > high - 0.1 else 0.0) + (0.9 * math.sin(u * 1.7 + seed) if y < low + 0.1 else 0.0))
        slab(x, [[edge(u, y) for u in us] for y in ys], [out] * len(us), 0.5, m["scrap"], lambda p: 0.8 + 0.5 * spots(p, 4.0, seed), lambda j, i: (us[i] + seed, ys[j]))
        for u in (-w / 2 + 0.8, w / 2 - 0.8):
            for j in range(4):
                x.rivet(spot(u, low + 1.2 + (h - 3.6) * j / 3), out, m["scrap"], 0.34, 1.5)


def build_scrap(m, t):
    """The scrap: whatever the yard had, hung over the bulwark on bent irons and from the wheelhouse's roof, no two pieces alike, clear of the ladder, the tyres,
    the bitts and the coxswain's view ahead."""
    x = Mould("scrap")
    for s, z, w, low, high, kind, tilt in (
            (1, -25.5, 13.5, 11.2, 23.4, "sheet", 1.5), (1, -8.5, 11.0, 9.6, 24.2, "door", -2.0), (1, 5.0, 11.5, 10.0, 21.4, "plate", 2.5), (1, 23.6, 11.4, 9.4, 20.8, "end", 0.0),
            (1, 43.0, 13.0, 10.2, 25.5, "boards", -2.5), (-1, -40.0, 12.0, 11.0, 24.2, "plate", -2.0), (-1, -18.0, 14.5, 10.4, 22.6, "boards", 1.5),
            (-1, 11.6, 13.0, 11.6, 23.8, "sheet", -2.5), (-1, 43.5, 11.5, 9.6, 25.0, "door", 2.0)):
        hung(x, m, t, s, z, w, low, high, kind, tilt)
    lip = 2.95                                              # from the roof's lip: one before the house, one over the windows of either side
    for q, w, low, high, kind in ((-10.8, 9.6, 25.2, 36.4, "plate"), (25.4, 9.5, 27.6, 36.6, "boards"), (-25.4, 9.0, 27.2, 36.8, "sheet")):
        px, pz, n = around(q)
        along = V((n.z, 0, -n.x))
        spot = lambda u, y, d=0.0: V((px, y, pz)) + along * u + n * (lip + d)
        piece(x, m, kind, spot, n, along, w, low, high)
        for u in (-w * 0.33, w * 0.33):
            x.bar(spot(u, high - 1.6, 0.3), spot(u, 37.75, 0.2), 1.0, 0.32, m["trim"], n, tones=[1.2, 1.3])
            x.bar(spot(u, 37.6, 0.2), spot(u, 37.45, -1.7), 1.0, 0.32, m["trim"], (0, 1, 0), tones=[1.2, 1.2])
    return [x.done()]


# --- what moves -----------------------------------------------------------------------------------------------------------------------------

def build_ramp(m, t):
    """The ramp: a piece of the hull between two edge beams, the hull's strake and rim across it, planks inside. Its outside looks down (-y), its foot at z 0."""
    x, w, k = Mould("ramp"), RAMP_W / 2, t.k
    belt, top = BELT - FLOOR, RAMP_L
    rh, rw, so, hb = 1.0 * k, 2.0 * k, 0.62 * k, 1.35 * k
    o, lean = 1.0, 0.9
    p = lambda u, v, d: V((u, -d, -v))
    where = lambda u, v, d: V((u, FLOOR + v, HINGE[2] + d))                                      # where it is when it stands, for its wear
    lap = 17.0 - FLOOR
    out = lambda v: o + lean * (v - belt) / (top - belt)
    rows = [(o, 0.2, "hull"), (o, belt - hb, "trim"), (o + so * 0.8, belt - hb * 0.86, "trim"), (o + so, belt - hb * 0.6, "trim"),
            (o + so, belt - hb * 0.26, "raw"), (o + so * 0.66, belt, "trim"), (o, belt + 0.08, "hull"), (out(belt + 1.4), belt + 1.4, "hull"), (out(belt + 4.4), belt + 4.4, "hull"),
            (out(lap), lap, "trim"), (out(lap) + 0.3, lap, "hull"), (out(15.4) + 0.3, 15.4, "hull"), (o + lean + 0.3, top - rh, "trim"),
            (o + lean + rw * 0.4, top - rh * 0.98, "trim"), (o + lean + rw * 0.53, top - rh * 0.5, "trim"), (o + lean + rw * 0.38, top - rh * 0.08, "top"),
            (o + lean + rw * 0.1, top, "top"), (0.0, top, None)]
    us = steps(-w, w, 12)
    x.new()
    x.shift = (RNG.random(), 0.0)
    for (d0, v0, kind), (d1, v1, _) in zip(rows, rows[1:]):
        base, tl = (-3.4, 43.0) if v1 < belt else (belt, 28.0) if v1 <= lap else (lap, 41.0)
        row = lambda v: CALM[1] - (v - base) / tl

        def tone(q):
            e = V((q.x, FLOOR - q.z, HINGE[2] - q.y))
            return {"hull": lambda: bulwark_tone(e, 29.0), "raw": lambda: rubbed(e),
                    "top": lambda: wk._mul((1.36, 1.34, 1.3), 0.78 + 0.45 * spots(e, 3.6, 5.0)), "trim": lambda: 1.02}[kind]()
        for a, b in zip(us, us[1:]):
            q = [p(a, v0, d0), p(b, v0, d0), p(b, v1, d1), p(a, v1, d1)]
            x.face(q, m["trim" if kind == "top" else kind], [(a / tl, row(v0)), (b / tl, row(v0)), (b / tl, row(v1)), (a / tl, row(v1))] if kind == "hull" else None, [tone(e) for e in q],
                   (0, v0 - v1, d1 - d0))
    for s in (-1, 1):
        x.new().face([p(s * w, v, d) for d, v, *_ in rows] + [p(s * w, 0.2, 0.0)], m["trim"], None, 1.0, (s, 0, 0))
        x.bar(p(s * (w - 0.73), 0.1, 0.9), p(s * (w - 0.73), top - 0.1, 0.9), 1.32, 2.2, m["trim"], (0, 1, 0), tones=[1.0, 1.15])
        # The ear: a forged bar that lies on the ramp and reaches out before the post, where the chain's hook takes its eye.
        v = HOOK_Y - FLOOR - 1.0
        x.bar(p(s * 9.8, v, 2.9), p(s * 18.0, v, 3.7), 1.7, 1.1, m["trim"], (0, 0, -1), tones=[1.05, 1.25])
        for u in (10.8, 13.8):
            x.box(Frame(p(s * u, v, 1.6), "-y", "-z"), 1.5, 2.8, 1.9, m["trim"], 0.15, tone=1.1)
            for e in (-0.95, 0.95):
                x.bolt(p(s * u, v + e, 3.45), "-y", m["raw"], 0.42)
        ring(x, p(s * 16.9, v + 0.75, 4.15), (1, 0, 0), 0.75, 0.24, m["raw"], 1.2)
    n = 9
    wide = (2 * w - 2.8) / n
    for i in range(n):
        u = -w + 1.4 + wide * (i + 0.5)
        dark = ramp(3.4, 1.4, abs(abs(u) - GAUGE))
        plank(x, m["timber"], p(u, 0.3, 0.0), p(u, top - 0.5, 0.0), wide - 0.15, 0.6, cuts=steps(0, top, 5)[1:-1],
              tone=lambda q: wk._mix((1.03, 1.03, 1.03), (0.87, 0.80, 0.735), dark * (0.5 + 0.5 * spots(q, 5.0, 2.0))))
    x.new().face([p(-w, 0.2, 0.0), p(w, 0.2, 0.0), p(w, 0.2, o), p(-w, 0.2, o)], m["trim"], None, 0.7, (0, 0, 1))
    x.new().face([p(-w, 0.2, 0.55), p(w, 0.2, 0.55), p(w, top - 0.1, 0.55), p(-w, top - 0.1, 0.55)], m["trim"], None, 0.35, (0, 1, 0))      # behind the planks' gaps
    x.bar(p(-w + 0.15, top - 0.63, 0.1), p(w - 0.15, top - 0.63, 0.1), 0.9, 0.8, m["trim"], (0, 1, 0), tones=[1.1, 1.1])    # the irons over the planks' ends and across them
    for i in range(6):
        v = 2.4 + 3.4 * i
        x.bar(p(-w + 1.5, v, -0.1), p(w - 1.5, v, -0.1), 0.85, 0.5, m["iron"], (0, 1, 0), tones=[1.35, 1.35])
    for u in (-9.6, 0.0, 9.6):                              # the hinges' straps, up over the strake
        x.loft([[p(u + e * a, v, d) for e, d in ((-1, o - 0.1), (1, o - 0.1), (1, h), (-1, h))] for v, a, h in
                ((-0.7, 1.15, 1.9), (0.2, 1.15, 2.25), (2.9, 1.1, 2.3), (3.7, 1.0, 1.85), (9.0, 0.85, 1.95), (14.2, 0.7, 2.1), (15.6, 0.95, 2.1), (16.3, 0.45, 2.1))],
               m["trim"], tones=[1.0, 1.05, 1.15, 1.0, 1.05, 1.1, 1.25, 1.2])
        for v, h in ((5.2, 1.88), (8.6, 1.95), (12.0, 2.03), (15.2, 2.1)):
            x.bolt(p(u, v, h), "-y", m["raw"], 0.44)
    return [x.done()]


def build_rudder(m):
    x = Mould("rudder")
    _, y, z = RUDDER
    x.box(Frame((-0.35, -3.9, z - 1.1), "+x", "+y"), 4.6, 6.0, 0.7, m["iron"], 0.12, tone=0.85)
    for v in (-5.6, -2.4):
        x.box(Frame((-0.5, v, z - 1.0), "+x", "+y"), 5.2, 0.9, 1.0, m["iron"], 0.1, tone=0.92)
    x.turned((0, -7.1, z), "+y", [(0, 0.6), (9.6, 0.6)], m["iron"], 8, tones=[0.85, 0.85])
    return [x.done()]


def build_drum(m):
    """The winch's drum with its rope and its gear wheel, round its axle."""
    x = Mould("winch_drum")
    for s in (-1, 1):
        x.turned((s * 1.95, 0, 0), (s, 0, 0), [(0, 1.7), (0.1, 1.82), (0.42, 1.82), (0.5, 1.7)], m["raw"], 14, tones=[0.7, 0.75, 0.75, 0.7], caps_tone=(0.6, 0.7))
        for i in range(4):
            a = math.tau * i / 4 + 0.4
            x.box(Frame((s * 2.44, 1.1 * math.sin(a), 1.1 * math.cos(a)), (s, 0, 0), (0, math.sin(a), math.cos(a))), 0.5, 1.0, 0.14, m["trim"], 0.0, (False, True), tone=0.72)
    x.turned((-1.95, 0, 0), "+x", [(q * 3.9 / 10, 1.3 + 0.16 * (q % 2)) for q in range(11)], m["rope"], 11, tones=[0.55] * 11)
    return [x.done()]


def build_sheave(m):
    """A post's sheave round its pin: a cast wheel, deep in its groove, with holes between its spokes."""
    x, r = Mould("sheave_wheel"), SHEAVE_R
    x.turned((-0.85, 0, 0), "+x", [(0, r), (0.4, r), (0.72, r - 0.72), (0.98, r - 0.72), (1.3, r), (1.7, r)], m["raw"], 16, tones=[0.75, 0.8, 0.5, 0.5, 0.8, 0.75], caps_tone=(0.75, 0.75))
    for s in (-1, 1):
        x.turned((s * 0.8, 0, 0), (s, 0, 0), [(0, 1.05), (0.24, 1.0)], m["trim"], 9, (False, True), tones=[0.6, 0.7], caps_tone=(1, 0.7))
        for i in range(5):
            a = math.tau * i / 5
            d = V((0, math.sin(a), math.cos(a)))
            x.turned(V((s * 0.84, 0, 0)) + d * 1.62, (s, 0, 0), [(0, 0.46), (0.08, 0.46)], m["hole"], 5, (False, True), tones=[0.5, 0.5], caps_tone=(1, 0.45))
    return [x.done()]


def alone(*shown):
    """What is baked next is shaded by these objects only, not by all that was built before it."""
    for ob in bpy.data.objects:
        ob.hide_render = ob.name not in shown


def moving(name, parts, at, turn=(0.0, 0.0, 0.0), beside=()):
    """A part the game moves, modelled round its own origin and written as madbeep_pelican_<name>.mesh, weathered where it stands in the boat. at: its origin
    there; turn: Blender's; beside: what shades it there (nothing for what turns full circles). Returns the materials used."""
    ob = join(name, flat(parts), 50)
    ob.location, ob.rotation_euler = wk.B(at), turn
    alone(ob.name, *beside)
    bake_vertex_ao(ob)
    turned, weather = Euler(turn).to_matrix(), wk._weather(-8.0, 12.0, 0.0, [], [])
    there = lambda p: (lambda q: V((-q.x, q.z, q.y)))(turned @ wk.B(p))
    return wk.export(ob, PREFIX, f"{OUT_DIR}/madbeep_pelican_{name}.mesh", lambda p, n, mat: weather(there(p) + V(at), there(n), mat))


def main():
    reset()
    reseed(7)
    m = paints()
    t = tub()
    parts = t.shell(m, 16.0) + build_hold(m, t) + build_ropes(m, t) + build_side(m, t) + build_bow(m, t) + build_bulkhead(m, t) + build_house(m, t) + build_mast(m, t) + build_aft(m, t)
    used = finish("body", parts, f"{OUT_DIR}/madbeep_pelican_body.mesh", PREFIX, low=-8.0, high=12.0)
    used += moving("ramp", build_ramp(m, t), HINGE, CLOSED, ("body",))
    used += moving("rudder", moved(build_rudder(m), -RUDDER[0], -RUDDER[1], -RUDDER[2]), RUDDER, beside=("body",))
    used += moving("drum", build_drum(m), DRUM)
    used += moving("sheave", build_sheave(m), SHEAVE)
    alone("body")
    used += finish("armour_scrap", build_scrap(m, t), f"{OUT_DIR}/madbeep_pelican_armour_scrap.mesh", PREFIX, low=-8.0, high=12.0)
    alone("body")
    used += finish("armour_plates", build_plates(m, t), f"{OUT_DIR}/madbeep_pelican_armour_plates.mesh", PREFIX, low=-8.0, high=12.0)
    used += moving("armour_plates_ramp", build_ramp_plate(m), HINGE, beside=("body", "ramp"))
    write_tiled_materials(f"{OUT_DIR}/madbeep_pelican_yard.material", PREFIX, used, OUT_DIR)
    if PICTURE:
        alone("body", "ramp", "drum", "sheave")
        body, ramp_, drum, sheave = (bpy.data.objects[name] for name in ("body", "ramp", "drum", "sheave"))
        planks = bmesh.new()                                # without the hold's planks: their joints would be all one saw
        planks.from_mesh(body.data)
        bmesh.ops.delete(planks, geom=[f for f in planks.faces if body.data.materials[f.material_index].name == m["timber"].name], context="FACES")
        planks.to_mesh(body.data)
        picture([body], PICTURE, [placed(ramp_, HINGE, CLOSED), placed(drum, DRUM), *(placed(sheave, (s * SHEAVE[0], *SHEAVE[1:])) for s in (1, -1))])


main()
