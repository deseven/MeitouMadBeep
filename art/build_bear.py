"""Builds the Bear in Blender (headless) and writes its meshes: a small landing barge of the barge yard set down between two full-length tracks. One riveted tub
of brown plate, flat below and raked up at its bow, its foot down between the belts; the yard's thick strake runs round its bow and on along the edges of the broad
shelves over the tracks. Amidships the tub is a strongbox: walls to the crew's chins and over them a deep square-cut lid in old pale paint, a slit left between the
two; ahead of it a round-cornered shield of the tub's plate with a band right across it for the crew's eyes and a port at each side, their shutters thrown up. Behind it
the tub goes on as an open hold with a gate in its stern, before it as a low foredeck, so that they see the ground ahead of the bow.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_bear.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Made of the barge yard's parts (bargekit.py) and, what that kit lacks, in its manner. Writes madbeep_bear_body.mesh; the running gear's madbeep_bear_fulltrack.mesh (the
frames, the struts under the shelves, the axles) and what turns or runs in it: madbeep_bear_sprocket, _roadwheel, _idler, _roller and _link.mesh; what the hold takes:
madbeep_bear_hold, _cabin and _guns.mesh; the armour's stages: madbeep_bear_armour_scrap, _plates and _heavy.mesh; and madbeep_bear_barge.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), the ground at GROUND. Vehicles/Bear.cs has the seats, the
lamps, the funnel's mouth, the wheels, the belts and the boxes at the constants below.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bargekit as wk  # noqa: E402
from blendkit import OUT_DIR, PICTURE, picture, placed, reset, suspension_frame, tiled_material, write_tiled_materials  # noqa: E402
from bargekit import *  # noqa: E402,F401,F403
from bargekit import RNG, STREAKS, Frame, Mould, Plan, V, _in, _mix, _mul, _off, _run  # noqa: E402

PREFIX = "madbeep_bear_barge_"
GROUND = -9.0
# The tracks: their middles across, half a belt's width, how thick a link is; the road wheels along, their hubs' height at rest and radius; the sprocket, the idler and
# the rollers under the upper run (along, up; back to front) and their radii; the sprocket's teeth and a belt's links, so many that one link is one tooth long.
TRACK_X, BELT_HALF, SOLE = 11.9, 2.5, 0.6
ROADS, ROAD_Y, ROAD_R = (19.0, 8.5, -2.0, -12.5, -23.0), -5.5, 2.9
SPROCKET, SPROCKET_R, TEETH = (28.2, -3.0), 3.5, 9
IDLER, IDLER_R = (-29.47, -3.4), 3.2
ROLLERS, ROLLER_R = ((-11.5, -0.75), (8.5, -0.45)), 1.0
LINKS = 56
# The tub: half its width at the strake, its stern and bow, its corners' radii; half its foot's width between the belts; its bottom, the strake's lower edge and top.
HALF, STERN, BOW, CORNERS, FOOT = 11.15, -32.3, 34.5, (4.2, 6.2), 8.9
KEEL, UNDER, BELT = -5.2, 1.4, 3.0
# Its rim at the hold and the bow, and beside the crew; where it steps up (the strongbox's rear wall) and down again (the shield's rear edge).
RIM, SILL, STEP, HOUSE = 6.5, 8.9, -3.2, 20.2
# The shelves over the tracks: how far out, their front end, their top.
SHELF, SHELF_FRONT, SHELF_Y = 15.0, 30.6, 2.4
# The decks: the crew's floor (their seats' points' height), the hold's, the foredeck's. How far ahead the crew's floor goes, over the raked bottom.
FLOOR, BED, FOREDECK, TOES = -2.6, 2.0, 3.6, 27.4
SEATS = ((-5.7, 18.6), (0.0, 17.2), (5.7, 18.6))                # across, along
# The lid's lower edge, its ceiling and its top; half its width, its rear end.
LID, CEILING, LID_TOP, LID_HALF, LID_REAR = 11.4, 13.95, 14.4, 12.9, STEP - 2.3
# The shield: half its width, its front, its corners' radius, its lower and upper edge; the band in it (from, to across; its heights).
SHIELD_HALF, FRONT, ROUND, SHIELD_LOW, SHIELD_TOP = 9.6, 26.4, 2.9, 3.4, 15.2
BAND = (-6.6, 6.6, 8.9, 12.4)
PORT = (10.9, 13.4, 11.6)                                      # the ports at its sides: from, to round it from its middle; their upper edge
FUNNEL, FUNNEL_TOP, FUNNEL_R = (-6.2, 3.0), 23.0, 1.75          # across, along
LAMP = (8.0, 17.2, 26.6)
GATE = 6.2                                                      # half the stern gap's width

BROWN, ROWS = (0.90, 1.0, 0.98), (0.70, 0.955)                  # the barges' sheet, less red than the kit's umber: a tone, and its plates' rows without the orange ones
HEMP = (0.50, 0.45, 0.38)                                       # a rope grey with dust


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def row(s):
    """The sheet's row a share s up a plate."""
    return ROWS[1] - (ROWS[1] - ROWS[0]) * s


# --- outlines and skins ----------------------------------------------------------------------------------------------------------------------

class Lines(Plan):
    """The kit's outline with finer corners, and points where they are asked for: zs along its sides, xs across its stern."""

    def points(self, zs=(), xs=()):
        rs, rb, n, port = self.rs, self.rb, 7, []

        def run(a, b, extra=()):
            k = max(1, math.ceil(abs(b - a) / self.step))
            pts = [a + (b - a) * i / k for i in range(k + 1)]
            for e in extra:
                if min(a, b) + 0.1 < e < max(a, b) - 0.1:
                    pts = [p for p in pts if abs(p - e) > 0.9 or p in (a, b) or p in extra] + [e]
            return sorted(set(pts), reverse=b < a)
        turn = lambda i: math.pi / 2 * i / n
        port += [(x, self.z0) for x in run(0.0, self.h - rs, xs)]
        port += [(self.half(self.z0 + rs - rs * math.cos(turn(i))), self.z0 + rs - rs * math.cos(turn(i))) for i in range(1, n)]
        port += [(self.half(z), z) for z in run(self.z0 + rs, self.z1 - rb, zs)]
        port += [(self.half(self.z1 - rb + rb * math.sin(turn(i))), self.z1 - rb + rb * math.sin(turn(i))) for i in range(1, n)]
        port += [(x, self.z1) for x in run(self.h - rb, 0.0)]
        port = [p for i, p in enumerate(port) if i == 0 or math.dist(p, port[i - 1]) > 0.06]
        return with_normals(port + [(-x, z) for x, z in port[-2:0:-1]])


def with_normals(ring, closed=True):
    """(x, z) round an outline, on the +x side forwards, to (x, z, normal's x, normal's z)."""
    out, n = [], len(ring)
    for i, (x, z) in enumerate(ring):
        (xa, za), (xb, zb) = (ring[i - 1], ring[(i + 1) % n]) if closed else (ring[max(0, i - 1)], ring[min(n - 1, i + 1)])
        l = math.hypot(xb - xa, zb - za) or 1.0
        out.append((x, z, (zb - za) / l, -(xb - xa) / l))
    return out


def skin(x, pts, profile, tile, skip=None, closed=True):
    """A skin along an outline: profile [(a function of the outline's point to a game point, its tone, the rows of the sheet the span that follows shows (from, to; or a
    function of the height; None: laid on by its material's tile), its material)]; skip(step, i): leaves out that span. Returns the rings."""
    n, run = len(pts), _run(pts)
    val = lambda q, p: q(p) if callable(q) else q
    rings = [[V(on(p)) for p in pts] for on, *_ in profile]
    x.new()
    x.shift = (RNG.random(), 0.0)
    for j in range(len(profile) - 1):
        band, mat, tone = profile[j][2], profile[j][3], lambda r, i: val(profile[r][1], pts[i])
        for i in range(n if closed else n - 1):
            if skip and skip(j, i):
                continue
            k = (i + 1) % n
            corners = [rings[j][i], rings[j + 1][i], rings[j + 1][k], rings[j][k]]
            rows = None if band is None else [band(c.y) for c in corners] if callable(band) else (band[0], band[1], band[1], band[0])
            uv = None if band is None else [(run[q] / tile, v) for q, v in zip((i, i, i + 1, i + 1), rows)]
            x.face(corners, mat, uv, [tone(j, i), tone(j + 1, i), tone(j + 1, k), tone(j, k)])
    return rings


def strake(m, at):
    """The rubbing strake's profile from its lower edge up: rolled iron, worn bright along its face. at(e, y): a point e out of the outline at height y."""
    so, trim, worn = 0.8, m["trim"], m["worn"]
    return [(at(0.0, UNDER), 0.8, None, trim), (at(so * 0.8, UNDER + 0.18), 1.0, None, trim), (at(so, UNDER + 0.42), 1.15, None, worn), (at(so, BELT - 0.42), 1.0, None, trim),
            (at(so * 0.75, BELT - 0.12), 1.35, None, trim)]


def grown(shape, d):
    """An outline [(a, b)] with every edge moved out by d (in by -d)."""
    area, out, n = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(shape, shape[1:] + shape[:1])), [], len(shape)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = shape[i - 1], shape[i], shape[(i + 1) % n]
        u, v = V((bx - ax, by - ay, 0)).normalized(), V((cx - bx, cy - by, 0)).normalized()
        q = V((u.y + v.y, -u.x - v.x, 0)) * (1 if area > 0 else -1)
        q = q * (d / max(0.35, q.length_squared / 2))
        out.append((bx + q.x, by + q.y))
    return out


def slab(x, m, at, shape, depth, mat=None, tile=25.0, tone=1.0, edge=1.3, bevel=0.14):
    """A thick plate cut to an outline shape [(a, b)]: at(a, b, w) its game point, w out of its back; the sheet on its face (or mat), bare edges."""
    inner = grown(shape, -bevel)
    x.loft([[at(a, b, w) for a, b in ring] for ring, w in ((shape, 0.0), (shape, depth - bevel), (inner, depth))], m["trim"], (True, False), tones=[0.7, edge * 0.85, edge])
    low, out = min(b for _, b in shape), at(0, 0, 1) - at(0, 0, 0)
    tile = max(tile, (max(b for _, b in shape) - low) / (ROWS[1] - ROWS[0]))
    x.new()
    x.shift = (RNG.random(), 0.0)
    x.face([at(a, b, depth) for a, b in inner], mat or m["hull"], None if mat else [(a / tile, ROWS[1] - (b - low) / tile) for a, b in inner], tone if mat else _mul(BROWN, tone), out)


def stud(x, m, at, out, tone=1.35):
    """A rivet in the tub's sheet, coloured by a calm spot of it."""
    (ex, ey, w), r, at = wk._axes(out), wk.RIVET, V(at)
    x.piece += 1
    x.shift = (0.0, 0.0)
    ring = [at - w * 0.04 + (ex * math.cos(a) + ey * math.sin(a)) * r for a in (math.tau * (i + RNG.random() * 0.1) / 5 for i in range(5))]
    for i in range(5):
        x.face([ring[i], ring[(i + 1) % 5], at + w * r * 0.46], m["hull"], [(0.40, 0.752), (0.41, 0.752), (0.405, 0.758)], [_mul(BROWN, tone * k) for k in (0.65, 0.65, 1.2)], w)


# --- the hull --------------------------------------------------------------------------------------------------------------------------------

class Hull:
    """The tub: over the strake walls round the hold, the strongbox and the foredeck, below it a foot between the belts, its bottom cut by a sloping plane at both ends."""

    def __init__(self):
        self.t, self.tile, self.gaps = 0.65, 24.0, [("back", -GATE, GATE)]
        self.plan = Lines(HALF, STERN, BOW, *CORNERS, step=4.4)
        self.pts = self.plan.points([STEP - 0.3, STEP + 0.3, HOUSE + 0.4, HOUSE + 1.0, 24.0, 26.4], (GATE,))

    def raked(self, z):
        """The height of the sloping planes that cut its bottom."""
        return max(KEEL, KEEL + (z - 23.6) * (UNDER - KEEL) / (BOW - 23.6), KEEL + (-25.0 - z) * (UNDER - KEEL) / (-25.0 - STERN))

    def top(self, z):
        return RIM + (SILL - RIM) * min(1.0, max(0.0, (z - STEP + 0.3) / 0.6)) * (1 - min(1.0, max(0.0, (z - HOUSE - 0.4) / 0.6)))

    def out(self, z, y):
        """How far its wall leans out at a height: the bulwark at the bow the most."""
        return max(0.0, y - BELT) * (0.045 + 0.2 * smooth((z - 22) / 9) + 0.09 * smooth((-26 - z) / 5))

    def on(self, p, y, e=0.0):
        """The point on its wall over the outline's point p at height y, e out of it."""
        o = self.out(p[1], y) + e
        return V((p[0] + p[2] * o, y, p[1] + p[3] * o))

    def rail(self, z, side=1):
        return V((side * (HALF + self.out(z, self.top(z))), self.top(z), z))

    def build(self, m):
        x, mat, trim, t, pts = Mould("hull"), m["hull"], m["trim"], self.t, self.pts
        n, rh, rw = len(pts), 1.05, 2.0
        val = lambda q, p: q(p[1]) if callable(q) else q

        def wall(e, y):
            return lambda p: self.on(p, val(y, p), e)

        def foot(inset, y, k):
            """A line of its foot: the outline drawn in between the belts, the raked planes cutting it."""
            return lambda p: V((math.copysign(min(abs(p[0]), FOOT - inset), p[0]), min(UNDER - 0.05 * (3 - k), max(y, self.raked(p[1]) + 0.03 * k)), p[1]))

        mud = _mul(BROWN, (1.2, 1.44, 1.8))

        def caked(fn):                                      # dried mud and sand some way up its foot, all over its bottom
            return lambda p: _mix(mud, BROWN, smooth((fn(p).y + 4.6) / 3.4))
        a, b = STREAKS
        plates = lambda y: ROWS[1] - (y - BELT) / self.tile
        low = [foot(0.9, KEEL, 0), foot(0.0, KEEL + 1.0, 1), foot(0.0, UNDER - 0.35, 2)]
        prof = [(low[0], caked(low[0]), (row(0), row(0.2)), mat), (low[1], caked(low[1]), (row(0.2), row(1)), mat), (low[2], caked(low[2]), (b, b - 0.05), mat)]
        prof += strake(m, wall)
        wall_ = len(prof)
        tan = lambda k: _mul((0.97, 1.0, 0.98), k)
        prof += [(wall(0.0, BELT), _mul(BROWN, 0.9), plates, mat), (wall(0.0, lambda z: self.top(z) - rh), _mul(BROWN, 1.08), None, trim),
                 (wall(rw * 0.40, lambda z: self.top(z) - rh * 0.96), tan(0.95), None, trim), (wall(rw * 0.5, lambda z: self.top(z) - rh * 0.4), tan(1.15), None, trim),
                 (wall(rw * 0.33, self.top), tan(1.42), None, trim), (wall(-rw * 0.36, self.top), tan(1.35), None, trim),
                 (wall(-rw * 0.5, lambda z: self.top(z) - rh * 0.4), tan(1.1), None, trim), (wall(-t, lambda z: self.top(z) - rh * 0.96), _mul(BROWN, 0.95), (b, a), mat),
                 (wall(-t, lambda z: (BED if z < STEP else UNDER + 0.3 if z < HOUSE + 0.7 else FOREDECK) - 0.1), _mul(BROWN, 0.85), None, mat)]
        shut = lambda i: any(_in(g, pts[i], pts[(i + 1) % n]) for g in self.gaps)
        rings = skin(x, pts, prof, self.tile, lambda j, i: j >= wall_ and shut(i))
        for i in range(n):                                   # the gate's sill
            if shut(i):
                e = (i + 1) % n
                x.face([rings[wall_][i], rings[wall_][e], self.on(pts[e], BED + 0.05, -t), self.on(pts[i], BED + 0.05, -t)], trim, None, 1.2, (0, 1, 0))
        x.new()
        x.shift = (RNG.random(), 0.0)
        for i in range(n // 2):                              # the bottom: four rows of plates along it
            p, q, r, s = rings[0][i], rings[0][i + 1], rings[0][(n - i - 1) % n], rings[0][(n - i) % n]
            for k in range(4 if q.z - p.z > 0.02 else 0):
                corners = [p.lerp(s, k / 4), q.lerp(r, k / 4), q.lerp(r, (k + 1) / 4), p.lerp(s, (k + 1) / 4)]
                x.face(corners, mat, [(o.z / self.tile, row(0.72 * e)) for o, e in zip(corners, (0, 0, 1, 1))], mud, (0, -1, 0))
        return [x.done()]

    def deck(self, x, y, z0, z1, mat, tone=1.0, e=None):
        """A deck at y from z0 to z1, e out of its walls."""
        pts = self.plan.points([z0, z1], (GATE,))
        run = [p for p in pts[:len(pts) // 2 + 1] if z0 - 0.02 <= p[1] <= z1 + 0.02]
        e = -self.t + 0.1 if e is None else e
        x.new()
        for p, q in zip(run, run[1:]):
            a, b = self.on(p, y, e), self.on(q, y, e)
            x.face([a, b, V((-b.x, b.y, b.z)), V((-a.x, a.y, a.z))], mat, None, tone, (0, 1, 0))


# --- the body -------------------------------------------------------------------------------------------------------------------------------

def body(m, h):
    return h.build(m) + shelves(m, h) + inside(m, h) + lid(m) + shield(m, h) + bow(m, h) + hold(m, h) + crew(m)


def dimmed(parts, tone):
    """The kit's parts with their colour multiplied by tone."""
    for ob in parts:
        for d in ob.data.attributes["tone"].data:
            d.vector = _mul(tuple(d.vector), tone)
    return parts


def pane(x, p, q, y0, y1, out, mat, tones=(0.9, 1.1)):
    """An upright sheet from p to q (x, z), y0 to y1, looking out (x, z)."""
    x.new().face([V((p[0], y0, p[1])), V((q[0], y0, q[1])), V((q[0], y1, q[1])), V((p[0], y1, p[1]))], mat, None, [tones[0], tones[0], tones[1], tones[1]], (out[0], 0, out[1]))


def shelves(m, h):
    """The flat guards over the tracks: a thick shelf, the strake along its edge from the tub's stern round to its bow."""
    x, n = Mould("shelves"), 6
    rf, rb = 4.4, 3.6
    arc = lambda cx, cz, r, a0, a1: [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    path = [(HALF - CORNERS[0] + 0.1, STERN)] + arc(SHELF - rb, STERN + rb, rb, -90, 0) + [(SHELF, z) for z in (-20.0, -10.0, 0.0, 10.0, 19.0)] + arc(SHELF - rf, SHELF_FRONT - rf, rf, 0, 90)
    for s in (1, -1):
        way = [(s * px, pz) for px, pz in path][::s]
        pts = with_normals(way, False)
        prof = strake(m, lambda e, y: lambda p: V((p[0] + p[2] * e, y, p[1] + p[3] * e)))
        prof += [(lambda p: V((p[0], BELT, p[1])), 1.35, None, m["trim"]), (lambda p: V((p[0] - p[2] * 0.35, BELT - 0.05, p[1] - p[3] * 0.35)), 1.1, None, m["trim"]), (lambda p: V((p[0] - p[2] * 0.4, SHELF_Y - 0.05, p[1] - p[3] * 0.4)), 0.8, None, m["trim"])]
        skin(x, pts, prof, h.tile, None, False)
        side = sorted({(abs(px), pz) for px, pz in way}, key=lambda q: (q[1], q[0]))
        for y, up, tone, mat in ((SHELF_Y, 1, 1.0, m["shelf"]), (UNDER + 0.1, -1, 0.6, m["trim"])):
            x.new()
            for (xa, za), (xb, zb) in zip(side, side[1:]):
                if zb - za > 0.01:
                    ia, ib = (h.plan.half(max(STERN + 0.01, z)) - 0.3 for z in (za, zb))
                    x.face([(s * xa, y, za), (s * xb, y, zb), (s * ib, y, zb), (s * ia, y, za)], mat, None, tone, (0, up, 0))
    parts = [x.done()]
    # What lies on them: the hold's cover rolled up on the right one, the tool chest on the left one; the tanks' filler caps.
    parts += dimmed(roll("cover", m, (-13.45, SHELF_Y + 0.95, -17.4), "+z", 13.0, 1.0, m["canvas"]), (0.66, 0.60, 0.50))
    parts += dimmed(crate("chest", m, (12.35, SHELF_Y - 0.05, 5.4), (14.75, SHELF_Y + 2.3, 11.4), m["blue"]), 0.9)
    x = Mould("fillers")
    for s in (-1, 1):
        x.turned((s * 13.4, SHELF_Y - 0.05, -5.6), "+y", [(0, 1.15), (0.3, 1.15), (0.35, 0.75), (0.9, 0.75), (0.95, 0.95), (1.45, 0.95), (1.55, 0.7)], m["raw"], 10, (False, True), tones=[0.8, 1.1, 0.9, 0.9, 1.1, 1.3, 1.2])
        # A ladder down between the struts, off the shelf's edge.
        for z in (-9.0, -5.5):
            x.bar((s * 15.75, UNDER + 0.7, z), (s * 15.6, -5.6, z), 0.4, 0.8, m["trim"], (0, 0, 1), tones=[1.0, 1.25])
        for y in (-0.9, -3.1, -5.3):
            x.box(Frame((s * 15.65, y, -7.25), "+y"), 0.95, 3.5, 0.32, m["trim"], 0.08, tone=1.25)
    return parts + [x.done()]


def inside(m, h):
    """Inside the strongbox: the crew's floor down in the foot, the ledges over the belts, the walls round them; behind them the engine room, from the partition to the rear
    wall: 2 m wide, 1.6 m long and 1.6 m high, with the funnel over it. A steam engine's boiler would stand here, its fire door to the hold's doorway."""
    x, w, lining = Mould("inside"), HALF - h.t, m["lining"]
    foot, ledge, wall, rear = FOOT - 0.35, UNDER + 0.35, 13.2, STEP + 0.35
    x.new().face([(-foot, FLOOR, rear), (foot, FLOOR, rear), (foot, FLOOR, TOES), (-foot, FLOOR, TOES)], m["deck"], None, 0.9, (0, 1, 0))
    for s in (-1, 1):
        pane(x, (s * foot, rear), (s * foot, TOES), FLOOR, ledge, (-s, 0), lining, (0.8, 0.9))
        x.new().face([(s * foot, ledge, rear), (s * w, ledge, rear), (s * w, ledge, TOES), (s * foot, ledge, TOES)], m["trim"], None, 0.9, (0, 1, 0))
        x.bar((s * foot, ledge - 0.2, wall), (s * foot, ledge - 0.2, TOES), 0.5, 0.6, m["trim"], tones=[1.1, 1.1])
    pane(x, (-w, TOES), (w, TOES), FLOOR, FOREDECK, (0, -1), lining, (0.8, 0.9))
    # Old paint on what stands behind the crew, or nobody would see them from outside.
    # The partition, a doorway in it on the left, one behind the other with the rear wall's.
    door = (3.2, 7.8)
    for x0, x1, y0 in ((-w, -foot, ledge), (-foot, door[0], FLOOR), (door[1], w, ledge), (door[0], door[1], CEILING - 1.8)):
        pane(x, (x0, wall), (x1, wall), y0, CEILING, (0, 1), m["house"], (1.0, 1.35))
    # The rear wall towards the hold, in the lid's paint, open over its sill like the sides.
    for x0, x1 in ((-w, door[0]), (door[1], w)):
        pane(x, (x0, STEP - 0.35), (x1, STEP - 0.35), BED - 0.1, SILL - 0.4, (0, -1), m["house"], (0.8, 1.1))
        pane(x, (x0, rear), (x1, rear), FLOOR, SILL - 0.4, (0, 1), lining, (0.8, 0.9))
        x.bar((x0, SILL - 0.55, STEP), (x1, SILL - 0.55, STEP), 1.5, 1.1, m["trim"], tones=[1.2, 1.2])
    pane(x, (door[0], rear), (door[1], rear), FLOOR, BED, (0, 1), lining, (0.8, 0.9))
    for q in door:
        x.bar((q, BED - 0.1, STEP), (q, CEILING + 0.1, STEP), 1.2, 1.5, m["trim"], (0, 0, 1), tones=[1.0, 1.2])
    x.box(Frame((-5.0, SILL - 0.1, STEP), "+y", "+z"), 1.8, 1.4, CEILING - SILL + 0.2, m["trim"], 0.0, (False, False), tone=1.08)
    for s in (-1, 1):
        # The strongbox's posts: the thick ones of the step from the shelf up under the lid, short ones in the slit.
        ring = lambda y, g=0.0: [V((s * (HALF + 0.2) + s * u * (1.3 - g), y, STEP + v * (1.35 - g))) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        x.loft([ring(SHELF_Y - 0.1), ring(LID + 0.3)], m["trim"], (False, False), tones=[0.9, 1.15])
        for y in (3.6, 5.6, 7.6, 9.6):
            x.bolt((s * (HALF + 1.5), y, STEP), (s, 0, 0), m["trim"], 0.42, 0.36, 1.4)
        x.bar(h.on((s * HALF, 9.3, s, 0), BELT + 0.1, 0.12), h.on((s * HALF, 9.3, s, 0), SILL - 0.9, 0.12), 1.5, 0.42, m["trim"], (s, 0, 0), tones=[1.0, 1.15])
        for y in (4.3, 6.1, 7.9):
            x.bolt(h.on((s * HALF, 9.3, s, 0), y, 0.32), (s, 0, 0), m["trim"], 0.4, 0.34, 1.35)
        for z in (4.6, 12.9):
            x.box(Frame((s * (HALF - 0.4), SILL - 0.15, z), "+y", (s, 0, 0)), 2.0, 1.5, CEILING - SILL + 0.2, m["trim"], 0.0, (False, False), tone=1.08 * _off(0.06))
    return [x.done()]


def scuttle(name, m, at, size):
    """A hatch: a thick lid in the yard's blue on two hinges behind, a grip to pull; at: the middle of its coaming's foot."""
    x, (hx, y, hz) = Mould(name), at
    coaming(None, m, hx - size / 2, hx + size / 2, hz - size / 2, hz + size / 2, y, 1.0, 0.8, x)
    x.rect(Frame((hx, y + 0.8, hz), "+y"), size + 1.0, size + 1.0, [(0, 0), (0.75, 0), (1.0, -0.3)], m["blue"], 0.9, 2, tones=[0.6, 0.9, 1.0], caps_tone=(1, 1.0))
    for s in (-1, 1):
        x.box(Frame((hx + s * 2.0, y + 1.7, hz - 0.35), "+y"), 0.95, size + 0.9, 0.35, m["trim"], 0.1, tone=1.25)
        x.turned((hx + s * 2.0 - 0.7, y + 1.35, hz - size / 2 - 0.75), "+x", [(0, 0.5), (1.4, 0.5)], m["trim"], 8, tones=[1.1, 1.1])
    x.pipe([(hx + 2.0, y + 1.95, hz + 0.9), (hx + 2.0, y + 2.8, hz + 0.9), (hx + 2.0, y + 2.8, hz + 2.7), (hx + 2.0, y + 1.95, hz + 2.7)], 0.19, m["raw"], 6, 0.3)
    return [x.done()]


def lid(m):
    """The lid: a deep square-cut cap over the whole strongbox, let in behind the shield, in old pale paint: plates on it, flat straps across that are bent down over its
    edges; the crew's hatch, the funnel and the engine room's grating in it."""
    x, paint, trim = Mould("lid"), m["house"], m["trim"]
    w, z0, z1, y0, y1 = LID_HALF, LID_REAR, HOUSE + 0.6, LID, LID_TOP
    edge = [(-0.75, y0), (-0.1, y0), (0, y0 + 0.15), (0, y1 - 0.4), (-0.4, y1), (-1.9, y1), (-0.75, CEILING)]
    side = [1.1, 1.35, 0.95, 1.2, 1.05, 0.6, 0.7]
    x.loft([[V((s * (w + a), y, z - k * a)) for a, y in edge] for s, z, k in ((1, z1, 0), (1, z0, 1), (-1, z0, 1), (-1, z1, 0))], paint, side=side)
    q, ahead = w - 1.8, FRONT + 0.05
    x.new().face([(-q, y1 - 0.25, z0 + 1.8), (q, y1 - 0.25, z0 + 1.8), (q, y1 - 0.25, HOUSE), (-q, y1 - 0.25, HOUSE)], trim, None, 0.7, (0, 1, 0))
    x.new().face([(-q, CEILING, z0 + 0.7), (q, CEILING, z0 + 0.7), (q, CEILING, HOUSE), (-q, CEILING, HOUSE)], m["lining"], None, 0.75, (0, -1, 0))
    nose = [(SHIELD_HALF + 0.05, HOUSE), (SHIELD_HALF + 0.05, FRONT - ROUND)] + [(SHIELD_HALF - ROUND + (ROUND + 0.05) * math.cos(a), FRONT - ROUND + (ROUND + 0.05) * math.sin(a)) for a in (math.pi / 8 * i for i in range(1, 5))]
    for y, up, mat, tone in ((y1 - 0.25, 1, trim, 0.7), (CEILING, -1, m["lining"], 0.75)):
        x.new().face([V((px, y, pz)) for px, pz in nose] + [V((-px, y, pz)) for px, pz in nose[::-1]], mat, None, tone, (0, up, 0))
    # Its plates, a seam along the middle and at the straps; the one round the funnel bare, no paint lasts there.
    bars = (z0 + 1.1, 9.3, HOUSE - 0.2)
    for i, (xa, xb) in enumerate(((-w + 1.0, -0.14), (0.14, w - 1.0))):
        for j, (za, zb) in enumerate(zip(bars, bars[1:])):
            f = Frame(((xa + xb) / 2, y1 - 0.28, (za + zb) / 2 + (0.35 if j else 0)), "+y")
            x.box(f, xb - xa, zb - za - 0.7, 0.42, m["patch"] if (i, j) == (0, 0) else paint, 0.14, (False, True), shade=(1.25 if (i, j) == (0, 0) else 1.0) * _off(0.06))
        o = -1 if i == 0 else 1
        shape = [(0.14, HOUSE + 0.45), (SHIELD_HALF - 0.12, HOUSE + 0.45)] + [(a - 0.17, b - 0.17) for a, b in nose[1:]] + [(0.14, ahead - 0.17)]
        x.loft([[V((o * px, y, pz)) for px, pz in shape] for y in (y1 - 0.28, y1 + 0.02)], paint, (False, True), shade=_off(0.06))
    for z in bars:                                                       # the straps, over the edge and down it
        x.box(Frame((0, y1 - 0.02, z), "+y"), 2 * (w + 0.36), 1.5, 0.48, trim, 0.13, (False, True), tone=1.12)
        for s in (-1, 1):
            f = Frame((s * (w - 0.04), y0 + 0.35, z), (s, 0, 0), (0, 1, 0))
            x.box(f, 1.5, y1 - y0 - 0.1, 0.42, trim, 0.13, (False, True), v=(y1 - y0 - 0.1) / 2, tone=1.12)
            x.bolt(f.p(0, 0.75, 0.42), (s, 0, 0), trim, 0.46, 0.36, 1.35)
    parts = [x.done()]
    parts += scuttle("hatch", m, (4.6, y1 + 0.15, 14.9), 6.2)
    # The grating the engine room breathes through: thick slats in a low frame, dark below them.
    x, (gx, gz, gw, gl) = Mould("grating"), (6.3, 2.7, 7.6, 6.6)
    f = Frame((gx, y1 + 0.1, gz), "+y")
    for u, v, a_, b_ in ((0, gl / 2, gw + 1.0, 0.9), (0, -gl / 2, gw + 1.0, 0.9), (gw / 2, 0, 0.9, gl - 0.9), (-gw / 2, 0, 0.9, gl - 0.9)):
        x.box(f.moved(u, v), a_, b_, 0.62, trim, 0.13, (False, True), tone=1.15)
    x.new().face([f.p(u, v, 0.13) for u, v in ((-gw / 2, -gl / 2), (gw / 2, -gl / 2), (gw / 2, gl / 2), (-gw / 2, gl / 2))], m["hole"], None, 0.35, (0, 1, 0))
    for i in range(6):
        z = gz - gl / 2 + 0.45 + (gl - 0.9) * (i + 0.5) / 6
        x.bar((gx - gw / 2 + 0.4, y1 + 0.42, z), (gx + gw / 2 - 0.4, y1 + 0.42, z), 0.62, 0.2, m["iron"], (0, 1, -0.55), (False, False), tones=[1.15, 1.15])
    parts.append(x.done())
    parts += stack("funnel", m, (FUNNEL[0], y1 + 0.15, FUNNEL[1]), FUNNEL_TOP - y1 - 0.15, FUNNEL_R, "-z")
    start = RNG.getstate()
    for s in (-1, 1):                                                    # a pair, worn alike
        RNG.setstate(start)
        parts += lamp(f"lamp{s}", m, (s * LAMP[0], LAMP[1], LAMP[2]), "+z", (s * LAMP[0], y1 + 0.1, LAMP[2] - 2.6), 1.15)
    return parts


# --- the shield ------------------------------------------------------------------------------------------------------------------------------

class Girth:
    """An upright line of plates unrolled: places d units along it from its middle, + to the right (the driver's side) on one that runs round the front."""

    def __init__(self, pts, lean=None):
        """pts: its outline [(x, z, normal's x, normal's z)] from the left round the front to the right, or the same way round elsewhere; lean(z): how far out of it it stands."""
        self.pts, self.far, self.lean = pts, [0.0], lean or (lambda z: 0.0)
        for p, q in zip(pts, pts[1:]):
            self.far.append(self.far[-1] + math.dist(p[:2], q[:2]))
        self.end = self.far[-1] / 2

    def at(self, d):
        """A function of height and lift to its point at d, and its normal there."""
        d = min(self.far[-1] - 1e-4, max(1e-4, d + self.end))
        k = next(k for k in range(len(self.pts) - 1) if self.far[k] <= d <= self.far[k + 1])
        t, p, q = (d - self.far[k]) / (self.far[k + 1] - self.far[k]), self.pts[k], self.pts[k + 1]
        c = [u + (v - u) * t for u, v in zip(p, q)]
        n, o = V((c[2], 0, c[3])).normalized(), self.lean(c[1])
        return (lambda y, e: V((c[0], y, c[1])) + n * (o + e)), n

    def stops(self, d0, d1):
        """The places from d0 to d1 where it bends, with both ends."""
        return [d0] + [f - self.end for f in self.far if d0 + 0.3 < f - self.end < d1 - 0.3] + [d1]

    def plate(self, x, m, d0, d1, lo, hi, e0, e1, mat=None, tone=1.0, edge=1.3, sheet=None):
        """A thick plate on it from d0 to d1 and lo to hi (heights, or functions of the place), e0 to e1 out of it, its edges bare: the tub's riveted sheet, or mat. sheet: which
        piece of the tub's sheet: (shift along it, the height of its lower edge, its tile), for a plate made of several."""
        val = lambda q, d: q(d) if callable(q) else q
        ds, own, tone = self.stops(d0, d1), mat is None, _mul(BROWN, tone) if mat is None else tone
        tall = max(val(hi, d) - val(lo, d) for d in ds)
        rows, (o, base, tile) = max(1, round(tall / 3)), sheet or (RNG.random(), None, max(24.0, tall / (ROWS[1] - ROWS[0])))
        mat = mat or m["hull"]

        def ring(d):
            a, b = val(lo, d), val(hi, d)
            return a, [(a, e0), (a, e1 - 0.14)] + [(a + 0.16 + (b - a - 0.32) * i / rows, e1) for i in range(rows + 1)] + [(b, e1 - 0.14), (b, e0)]
        spans = [(0.7, 0.8, 0), (0.85 * edge, 0.92 * edge, 0)] + [(tone, tone, 1)] * rows + [(1.03 * edge, 1.07 * edge, 0), (1.07 * edge, 0.92 * edge, 0), (_mul(tone, 0.75), _mul(tone, 0.75), 1)]
        x.new()
        x.shift = (0.0, 0.0)
        for a, b in zip(ds, ds[1:]):
            (la, p), (lb, q), fa, fb = ring(a), ring(b), self.at(a)[0], self.at(b)[0]
            for k, (t0, t1, face) in enumerate(spans):
                f = (k + 1) % len(spans)
                uv = [(o + d / tile, ROWS[1] - (r[i][0] - (l if base is None else base)) / tile) for d, r, l, i in ((a, p, la, k), (a, p, la, f), (b, q, lb, f), (b, q, lb, k))] if face and own else None
                x.face([fa(*p[k]), fa(*p[f]), fb(*q[f]), fb(*q[k])], mat if face else m["trim"], uv, [t0, t1, t1, t0])
        for d, sgn in ((d0, 1), (d1, -1)):
            on, n = self.at(d)
            x.face([on(*c) for c in ring(d)[1]], m["trim"], None, 0.95 * edge, V((n.z, 0, -n.x)) * sgn)

    def strap(self, x, m, d, lo, hi, e, ys=(), wide=1.5):
        """A flat bar up it at d over a joint of its plates, bolted at the heights ys."""
        on, n = self.at(d)
        x.bar(on(lo, e + 0.14), on(hi, e + 0.14), wide, 0.5, m["trim"], n, tones=[1.0, 1.2])
        for y in ys:
            x.bolt(on(y, e + 0.38), n, m["trim"], 0.4, 0.34, 1.35)

    def seam(self, x, m, d, lo, hi, e, sides=(-1, 1), off=1.25, apart=1.15):
        """The rivets along a joint of its plates at d, a row on each of its sides."""
        for s in sides:
            on, n = self.at(d + s * off)
            for i in range(k := max(2, round((hi - lo) / apart))):
                stud(x, m, on(lo + (hi - lo) * i / (k - 1), e), n)


def shield(m, h):
    """The front of the strongbox, standing in the tub and up past the lid: thick plates of the tub's own sheet, a round one at each corner; between them the band the crew
    looks through, behind each corner a port to look out to the side; one thick sill under all three, the shutters, in the lid's paint, thrown up over them; the thick posts at
    its rear edges, which carry the lid."""
    x, g, paint, trim = Mould("shield"), Girth([p for p in Lines(SHIELD_HALF, -20, FRONT, 4, ROUND, step=3.2).points([HOUSE]) if p[1] >= HOUSE - 0.01]), m["house"], m["trim"]
    (d0, d1, lo, hi), (p0, p1, high), e = BAND, PORT, 0.8
    for s in (-1, 1):
        for a, b, y0, y1 in ((d1 + 0.05, p0, SHIELD_LOW, SHIELD_TOP), (p0, g.end, SHIELD_LOW, lo - 0.3), (p0, g.end, high + 0.3, SHIELD_TOP)):
            g.plate(x, m, *sorted((s * a, s * b)), y0, y1, -0.05, e, tone=1.05 * _off(0.05))
        g.plate(x, m, *sorted((s * (p0 - 0.3), s * g.end)), high, high + 0.6, -0.3, e + 0.5, trim, 1.1, 1.3)
    for y0, y1 in ((SHIELD_LOW, lo - 0.3), (hi + 0.3, SHIELD_TOP)):
        g.plate(x, m, d0 - 0.03, d1 + 0.03, y0, y1, -0.05, e - 0.02, tone=1.1 * _off(0.05))
    for d in (d0 - 0.1, d1 + 0.1):
        g.strap(x, m, d, SHIELD_LOW + 0.1, SHIELD_TOP - 0.1, e, (7.5, 13.9))
        g.seam(x, m, d, lo + 0.7, SHIELD_TOP - 0.7, e, (math.copysign(1, d),))
    g.plate(x, m, -p1 - 0.2, p1 + 0.2, lo - 0.85, lo, -0.35, e + 0.75, trim, 1.1, 1.4)
    g.plate(x, m, d0 - 0.1, d1 + 0.1, hi, hi + 0.75, -0.35, e + 0.75, trim, 1.1, 1.3)
    # The shutters, thrown up and back against the shield, a slit in each for when it is down: a long leaf on three hinges, a small one over each port.
    port = FRONT - ROUND - (p0 + p1) / 2 + SHIELD_HALF - ROUND + ROUND * math.pi / 2
    for mid, out, along, half, tall, hole, slit, turn, hinges in (
            (V((-(d0 + d1) / 2, hi + 0.55, FRONT + e + 1.0)), V((0, 0, 1)), V((1, 0, 0)), (d1 - d0) / 2 - 0.25, 3.25, (d1 - d0) / 2 - 1.75, (1.75, 2.2), 168, (-4.75, 0.0, 4.75)),
            (V((SHIELD_HALF + e + 0.8, high + 0.4, port)), V((1, 0, 0)), V((0, 0, 1)), 1.1, 2.3, 0.72, (1.2, 1.55), 172, (0.0,)),
            (V((-SHIELD_HALF - e - 0.8, high + 0.4, port)), V((-1, 0, 0)), V((0, 0, 1)), 1.1, 2.3, 0.72, (1.2, 1.55), 172, (0.0,))):
        c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        way, face = V((0, -c, 0)) + out * k, V((0, k, 0)) + out * c
        at = lambda u, v, t: mid + along * u + way * (v + 0.35) + face * t
        framed(x, at, half, 0.0, tall, hole, *slit, 0.45, paint, trim)
        for u in hinges:
            x.turned(mid + along * (u - 0.65), along, [(0, 0.42), (1.3, 0.42)], trim, 8, tones=[1.2, 1.2])
            x.bar(at(u, -0.4, 0.5), at(u, slit[0] - 0.3, 0.5), 0.9, 0.3, trim, face, tones=[1.2, 1.2])
    for s in (-1, 1):                                                    # the bar down its rear edge
        bar = lambda y, k=0.0: [V((s * u, y, HOUSE + z)) for u, z in ((SHIELD_HALF - 0.02, k - 0.9), (LID_HALF + 0.45 - k, k - 0.9), (LID_HALF + 0.45 - k, 1.15 - k), (SHIELD_HALF - 0.02, 1.15 - k))]
        x.loft([bar(SHELF_Y - 0.1), bar(SHIELD_TOP + 0.1), bar(SHIELD_TOP + 0.28, 0.17)], trim, tones=[0.95, 1.15, 1.35])
        for y in (3.6, 5.6, 7.6, 9.6):
            x.bolt((s * (LID_HALF + 0.43), y, HOUSE + 0.12), (s, 0, 0), trim, 0.42, 0.36, 1.4)
        for y, wide in ((3.1, 0.85), (4.5, 0.85), (5.9, 0.85), (7.3, 0.85), (8.7, 1.6)):
            depth_mark(x, m, V((s * (LID_HALF + 0.2 - wide / 2), y, HOUSE + 1.15)), "+z", wide)
    return [x.done()]


def depth_mark(x, m, at, out, wide):
    """One of the depth marks, on the posts of the shield and of the gate: how deep the water is she wades through, the long one just at the slits' sill."""
    x.box(Frame(at, out), wide, 0.5, 0.06, m["accent"], 0.0, (False, True), tone=0.66 * _off(0.15))


def framed(x, at, half, v0, v1, hole, h0, h1, t, mat, edge, tone=1.0, sheet=False):
    """A plate t thick with a slot in it: at(u, v, w) its game point; u to +-half, v from v0 to v1, the slot to +-hole from h0 to h1; sheet: of the tub's riveted sheet."""
    outer, inner = [(-half, v0), (half, v0), (half, v1), (-half, v1)], [(-hole, h0), (hole, h0), (hole, h1), (-hole, h1)]
    tile, tone = max(24.0, (v1 - v0) / (ROWS[1] - ROWS[0])), _mul(BROWN, tone) if sheet else tone
    for w, way in ((0.0, -1), (t, 1)):
        n = (at(0, 0, 1) - at(0, 0, 0)) * way
        x.new()
        x.shift = (RNG.random(), 0.0 if sheet else RNG.random())
        for i in range(4):
            j = (i + 1) % 4
            corners = [outer[i], outer[j], inner[j], inner[i]]
            x.face([at(*c, w) for c in corners], mat, [(u / tile, ROWS[1] - (v - v0) / tile) for u, v in corners] if sheet else None, tone, n)
    for ring, sgn in ((outer, 1), (inner, -1)):
        cu, cv = 0.0, (ring[0][1] + ring[2][1]) / 2
        for i in range(4):
            (a, b), (c, d) = ring[i], ring[(i + 1) % 4]
            out = (at((a + c) / 2 - cu, (b + d) / 2 - cv, 0) - at(0, 0, 0)) * sgn
            x.new().face([at(a, b, 0), at(c, d, 0), at(c, d, t), at(a, b, t)], edge, None, 1.3 if sgn > 0 else 0.8, out)


# --- bow, hold, crew -------------------------------------------------------------------------------------------------------------------------

def bow(m, h):
    """The foredeck with its bitts and a coiled warp; three runners up the raked bottom, to slide up a beach on; an old tyre for a fender."""
    x = Mould("foredeck")
    h.deck(x, FOREDECK, 24.0, BOW, m["panel"], 0.95)
    for rx in (-5.4, 0.0, 5.4):
        at = [(z, h.raked(z) + 0.12) for z in (20.5, 23.6, 33.0, BOW - 0.1)]
        x.loft([[V((rx + u, y + v, z + w)) for u, v, w in ((-0.62, 0, 0), (0.62, 0, 0), (0.45, -0.75, 0.35), (-0.45, -0.75, 0.35))] for z, y in at], m["trim"], side=[0.8, 1.1, 1.5, 1.1], tones=[0.9, 1.0, 1.1, 1.1])
    bx, bz, k, y0 = 4.2, 30.8, 1.0, FOREDECK
    for i in range(4):                                    # the warp made fast on the bitts
        y, r, a = y0 + 0.9 + 0.46 * i, 0.72 * k + 0.26, 1.45 * k
        loop = [V((bx + sx * a + r * math.cos(t), y + 0.12 * math.sin(3 * t + i), bz + r * math.sin(t))) for sx, t0 in ((1, -90), (-1, 90)) for t in (math.radians(t0 + 180 * q / 6) for q in range(7))]
        x.pipe(loop + loop[:1], 0.26, m["rope"], 5, 0.0, tones=[_mul(HEMP, _off(0.1))] * 2)
    at = V((-3.6, y0 + 0.28, 30.6))
    for r, lift, n in ((2.35, 0, 18), (1.9, 0.04, 16), (1.45, 0.02, 14), (2.15, 0.42, 18), (1.7, 0.45, 16)):
        ring = [at + V((r * math.cos(a), lift + 0.05 * math.sin(3 * a + r), r * 0.94 * math.sin(a))) for a in (math.tau * i / n for i in range(n))]
        x.pipe(ring + ring[:1], 0.25, m["rope"], 5, 0.0, tones=[_mul(HEMP, _off(0.1))] * 2)
    parts = [x.done()] + bitts("bitts", m, (bx, y0, bz), "+x", k)
    hook = V((-6.3, RIM + 0.05, BOW + 0.6))
    return parts + tyre("fender", m, V((-6.3, 1.9, BOW + 1.95)), V((-0.22, -0.1, 1)), 2.8, 1.1, hook)


def tyre(name, m, at, out, r, half, hook):
    """An old tyre hung for a fender: round and thick, a rope through it up to hook."""
    x, (ex, ey, w) = Mould(name), wk._axes(out)
    shape = [(-half * 0.8, r * 0.58), (-half, r * 0.72), (-half * 0.92, r * 0.92), (-half * 0.6, r), (half * 0.6, r), (half * 0.92, r * 0.92), (half, r * 0.72), (half * 0.8, r * 0.58), (half * 0.3, r * 0.66), (-half * 0.3, r * 0.66)]
    rings = []
    for i in range(20):
        a = math.tau * i / 20
        rings.append([at + (ex * math.cos(a) + ey * math.sin(a)) * q + w * o for o, q in shape])
    dust = (2.0, 1.8, 1.55)
    x.loft(rings + rings[:1], m["rubber"], (False, False), side=[_mul(dust, k) for k in (0.9, 1.0, 0.8, 0.7, 0.8, 1.0, 0.9, 0.5, 0.4, 0.5)])
    for i in range(20):                                   # what is left of its tread
        a = math.tau * (i + 0.5) / 20
        d, t = ex * math.cos(a) + ey * math.sin(a), ey * math.cos(a) - ex * math.sin(a)
        x.loft([[at + w * o + d * q + t * e for o, q in ((-half * 0.75, r - 0.1), (half * 0.75, r - 0.1), (half * 0.6, r + 0.16), (-half * 0.6, r + 0.16))] for e in (-0.26, 0.26)], m["rubber"], shade=_mul(dust, 0.85 * _off(0.1)))
    low = at + ey * r * 0.78
    for s in (-1, 1):
        way = [low - ey * 0.5, low + w * half * 1.12, low + ey * (r * 0.3) + w * half * 0.6] if s > 0 else [low - ey * 0.5, low - w * half * 1.1]
        x.pipe(way + [hook + ex * s * 0.28], 0.26, m["rope"], 5, 0.5, tones=[HEMP, HEMP])
    return [x.done()]


def hold(m, h):
    """The hold: planks between iron bars with rings to lash a load to, flat frames up its walls, the gate in the stern, the door and a ladder up to the lid."""
    x, w, front = Mould("hold"), HALF - h.t, STEP - 0.4
    h.deck(x, BED - 0.12, STERN, STEP + 0.3, m["trim"], 0.6)
    bars = [STERN + 1.1, -25.6, -18.6, -11.6, front - 0.6]
    for z in bars:
        half = min(w, h.plan.half(z) - h.t) - 0.05
        x.box(Frame((0, BED - 0.2, z), "+y"), 2 * half, 1.0, 0.32, m["trim"], 0.1, (False, True), tone=1.2)
        if z in bars[1:-1]:
            for s in (-1, 1):
                c = V((s * (half - 1.4), BED + 0.15, z))
                x.pipe([c + V((0.62 * math.cos(a), 0.05 + 0.1 * math.sin(a), 0.62 * math.sin(a))) for a in (math.tau * i / 8 for i in range(9))], 0.13, m["raw"], 5, 0.0, caps=(False, False))
    n = 10
    for za, zb in zip(bars, bars[1:]):
        for i in range(n):
            px, wide = -w + 2 * w * (i + 0.5) / n, 2 * w / n - 0.12
            reach = min(h.plan.half(za + 0.6), h.plan.half(zb)) - h.t - abs(px) - wide / 2
            a = za + 0.52 + max(0.0, -reach) * 1.1
            x.box(Frame((px, BED - 0.28, (a + zb - 0.52) / 2), "+y"), wide, zb - 0.52 - a, 0.28 - RNG.uniform(0, 0.05), m["plank"], 0.0, (False, True), shade=_off(0.14))
    for z in bars[1:-1]:
        for s in (-1, 1):
            x.bar((s * (HALF - h.t - 0.12), BED, z), (s * (HALF - h.t - 0.05), RIM - 0.7, z), 1.3, 0.35, m["trim"], (s, 0, 0), tones=[0.95, 1.2])
    for s in (-1, 1):                                     # the gate's posts, from under the strake to over the rim
        ring = lambda y, a, b, g=0.0: [V((s * GATE + u * (0.85 - g), y, STERN - v)) for u, v in ((-1, a + g), (1, a + g), (1, b - g), (-1, b - g))]
        x.loft([ring(UNDER - 0.6, -0.4, 0.5), ring(UNDER, -0.6, 1.1), ring(RIM + 0.35, -1.1, 1.45), ring(RIM + 0.6, -1.1, 1.45, 0.2)], m["trim"], tones=[0.8, 1.0, 1.25, 1.4])
        for y in (1.7, 3.1, 4.5, 5.9):
            depth_mark(x, m, V((s * GATE, y, STERN - 1.12 - 0.064 * (y - UNDER))), "-z", 0.85)
    gate, door = Frame((0, BED + 0.1, STERN + 0.45), "-z"), Frame((5.5, BED + 0.15, STEP - 0.95), "-z")
    parts = [x.done()]
    for name, f, wide, high, t, cols, mat in (("gate", gate, 2 * GATE - 1.8, RIM - BED - 0.2, 1.0, 2, m["house"]), ("door", door, 4.4, 8.6, 0.6, 1, m["blue"])):
        x = Mould(f"{name}_paint")
        for i in range(cols):                             # its painted plates
            x.box(f, wide / cols - 0.7, high - 0.7, t * 0.2, mat, 0.0, (False, True), t * 0.5, (i - (cols - 1) / 2) * wide / cols, high / 2, shade=1.4 if cols > 1 else 1.1)
        parts += [x.done()] + leaf(name, m, f, wide, high, t, 0 if cols == 1 else None)
    return parts + ladder("ladder", m, (-0.6, BED, STEP - 1.5), (-0.6, LID_TOP + 1.2, LID_REAR - 0.9), 3.4, "-z")


def crew(m):
    """What the crew has: three seats, the wheel and the levers before the dash; behind the partition the engine under its casing, up to the funnel."""
    parts = []
    for i, (sx, sz) in enumerate(SEATS):
        parts += seat(f"seat{i}", m, (sx, FLOOR, sz), width=5.0)
    dx, dz = SEATS[0]
    parts += helm("helm", m, (dx, FLOOR, dz), dz + 7.4)
    x, w = Mould("dash"), HALF - 1.0
    x.bar((-w, FOREDECK - 0.7, TOES - 0.8), (w, FOREDECK - 0.7, TOES - 0.8), 1.6, 1.6, m["trim"], tones=[0.9, 0.9])
    parts.append(x.done())
    parts += casing("engine", m, -7.4, 2.2, FLOOR, CEILING - 0.4, STEP + 1.4, 11.0, 1.6, m["patch"])
    for i in (0, 1):                                      # a side's brake each, one behind the other between the driver's legs and the next one's
        parts += lever(f"lever{i}", m, (dx + 2.75, FLOOR + 0.1, dz + 6.9 - 2.3 * i), (0, 5.4, -0.9))
    return parts


# --- what the hold takes ---------------------------------------------------------------------------------------------------------------------

def sack(x, at, long, wide, tall, turn, mat, tone):
    """A full sack on its side, tied at one end: at: the middle of its underside; turn: the way it lies (degrees, from across towards the bow)."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    along, over, rings = V((c, 0, s)), V((-s, 0, c)), []
    for t, k in ((-0.5, 0.35), (-0.46, 0.74), (-0.28, 0.98), (0.02, 1.0), (0.3, 0.94), (0.42, 0.66), (0.465, 0.24), (0.54, 0.42)):
        ring = [(math.cos(a), math.sin(a)) for a in (math.tau * (i + 0.5) / 8 for i in range(8))]
        rings.append([V(at) + along * t * long + over * u * wide / 2 * k + V((0, max(0.0, tall * (0.5 + 0.5 * v * (0.55 + 0.45 * k))), 0)) for u, v in ring])
    x.loft(rings, mat, tones=[0.7, 0.95, 1.0, 1.05, 1.0, 0.85, 0.6, 1.0], shade=tone)


def case(x, m, lo, hi, tone=1.0):
    """A packing case of boards in a frame of battens, iron at its corners."""
    lo, hi, wood, brown = V(lo), V(hi), m["plank"], _mul((0.80, 0.68, 0.56), tone)
    c, d = (lo + hi) / 2, hi - lo
    x.box(Frame((c.x, lo.y, c.z), "+y", "+z"), d.x - 0.5, d.z - 0.5, d.y - 0.25, wood, 0.0, (False, True), shade=brown)
    t, pale = 0.5, _mul(brown, 1.28)
    for sx in (-1, 1):
        for sz in (-1, 1):
            px, pz = c.x + sx * (d.x - 1.0) / 2, c.z + sz * (d.z - 1.0) / 2
            x.bar((px, lo.y, pz), (px, hi.y - 0.02, pz), 1.0, 1.0, wood, (0, 0, 1), tones=[_mul(pale, 0.8), pale])
            x.box(Frame((px, hi.y - 0.35, pz), "+y", "+z"), 1.3, 1.3, 0.45, m["trim"], 0.12, (False, True), tone=1.15)
    for sz in (-1, 1):
        for y in (lo.y + t, hi.y - t):
            x.bar((lo.x + 0.9, y, c.z + sz * (d.z - 0.7) / 2), (hi.x - 0.9, y, c.z + sz * (d.z - 0.7) / 2), 0.7, 0.95, wood, tones=[pale, pale])
    for sx in (-1, 1):
        for y in (lo.y + t, hi.y - t):
            x.bar((c.x + sx * (d.x - 0.7) / 2, y, lo.z + 0.9), (c.x + sx * (d.x - 0.7) / 2, y, hi.z - 0.9), 0.7, 0.95, wood, tones=[pale, pale])


def keg(x, m, at, r, tall, mat, tone=1.0):
    """An upright drum with two hoops, its bung in the sunk lid; at: the middle of its foot."""
    lines = [(0.0, r * 0.95), (0.18, r), (0.31, r), (0.32, r + 0.16), (0.36, r + 0.16), (0.37, r), (0.64, r), (0.65, r + 0.16), (0.69, r + 0.16), (0.70, r), (0.98, r), (1.0, r * 0.95), (1.0, r * 0.88), (0.965, r * 0.86)]
    x.turned(at, "+y", [(t * tall, q) for t, q in lines], mat, 16, (False, True), tones=[0.7, 0.85, 0.9, 1.15, 1.2, 0.9, 0.95, 1.2, 1.25, 1.0, 1.05, 1.35, 1.2, 0.8], shade=tone)
    x.turned(V(at) + V((r * 0.5, tall * 0.965, 0.3)), "+y", [(0, 0.42), (0.3, 0.42), (0.36, 0.3)], m["raw"], 7, (False, True))


def cargo(m, h):
    """The hold full, an aisle left before the strongbox's door and the ladder: cases, a row of drums, and sacks heaped in the stern under a net, all lashed down to the rings
    in its floor."""
    x, y0 = Mould("load"), BED + 0.02
    case(x, m, (-8.5, y0, -15.0), (-1.0, y0 + 7.4, -8.5))
    case(x, m, (-0.4, y0, -14.7), (4.7, y0 + 5.3, -9.1), 0.86)
    case(x, m, (0.0, y0 + 5.3, -13.8), (4.1, y0 + 8.0, -10.0), 1.1)
    parts = dimmed(crate("locker", m, (5.3, y0, -14.6), (8.6, y0 + 4.2, -8.9), m["house"]), 0.85)
    for px, mat, tone in ((-5.7, m["patch"], 1.0), (0.0, m["house"], 0.72), (5.7, m["patch"], 1.25)):
        keg(x, m, (px, y0, -18.4 + RNG.uniform(-0.2, 0.2)), 2.7, 8.0, mat, tone)
    # The sacks: a heap round the hold's stern, higher in the middle.
    tan = lambda: _mul((0.70, 0.62, 0.50), _off(0.12))
    heap = lambda px, pz: 8.6 - 0.032 * px * px - 0.055 * (pz + 26.0) ** 2
    low = [(px, pz) for pz in (-23.0, -26.2, -29.3) for px in (-6.9, -2.3, 2.3, 6.9)]
    for px, pz in low:
        px *= 0.86 if pz < -29 else 1.0
        sack(x, (px, heap(px, pz) - 4.3, pz), 4.9, 3.5, 2.5, RNG.uniform(-9, 9) + (180 if px > 0 else 0), m["canvas"], tan())
    for px, pz, turn in ((-4.8, -24.2, 8), (0.1, -23.8, 184), (4.9, -24.4, 170), (-4.4, -27.8, 96), (0.4, -27.4, 5), (4.6, -27.9, 262)):
        sack(x, (px, heap(px, pz) - 2.5, pz), 4.8, 3.6, 2.6, turn, m["canvas"], tan())
    parts.append(x.done())
    x = Mould("lashings")
    over = lambda px, pz: max(BED + 0.5, heap(px, pz) + 0.32) if abs(px) < 8.6 else BED + 0.3
    n = 11
    for i in range(9):                                    # the net's ropes along the hold and across it
        px = -8.4 + 16.8 * i / 8
        half = 0.0 if abs(px) < 7 else 1.6
        x.pipe([(px + 0.12 * math.sin(3 * j + i), over(px, pz) + 0.05 * math.sin(5 * j), pz) for j, pz in enumerate(-21.4 - (9.3 - half) * q / n for q in range(n + 1))], 0.13, m["rope"], 4, 0.0, tones=[_mul(HEMP, _off(0.1))] * 2)
    for i in range(6):
        pz = -21.6 - 8.9 * i / 5
        wide = 8.6 if pz > -29 else 7.6
        x.pipe([(-wide + 2 * wide * q / n, over(-wide + 2 * wide * q / n, pz) + 0.05 * math.sin(4 * q + i), pz + 0.12 * math.sin(3 * q + i)) for q in range(n + 1)], 0.13, m["rope"], 4, 0.0, tones=[_mul(HEMP, _off(0.1))] * 2)
    for z, line in ((-11.6, [(-8.75, y0 + 7.0), (-8.2, y0 + 7.55), (-1.2, y0 + 7.55), (0.1, y0 + 8.1), (4.0, y0 + 8.15), (8.45, y0 + 4.45), (8.8, y0 + 3.8)]), (-18.6, [(-8.5, y0 + 7.6), (-7.6, y0 + 8.15), (7.6, y0 + 8.15), (8.5, y0 + 7.6)]),
                    (-25.6, [(px, over(px, -25.6) + 0.1) for px in (-8.3, -6, -3, 0, 3, 6, 8.3)])):
        x.pipe([(-9.05, BED + 0.45, z), *((px, y, z) for px, y in line), (9.05, BED + 0.45, z)], 0.2, m["rope"], 5, 0.3, tones=[_mul(HEMP, 1.15)] * 2)
    return parts + [x.done()]


def upright(h, front):
    """The line on the hold's rail from the strongbox round the stern: 0 at the stern's middle, + to the left; front: where it ends."""
    ring = h.plan.points([front])
    half = len(ring) // 2
    return Girth([p for p in ring[half:] if p[1] <= front + 0.01] + [p for p in ring[:half + 1] if p[1] <= front + 0.01], lambda z: h.out(z, RIM))


JOINTS = (12.2, 20.4, 28.6)                                     # the places of the joints on that line, on both its sides


def walls(x, m, g, foot, head, gap=0.0):
    """Walls of the tub's plate on the hold's rail, up from the inner half of it: a strap on every joint, bolted; gap: half a doorway's width in the stern."""
    ends = (gap, *JOINTS, g.end) if gap else (-JOINTS[0], *JOINTS, g.end)
    for s in (-1, 1):
        for a, b in zip(ends, ends[1:]) if s > 0 or gap else zip(ends[1:], ends[2:]):
            g.plate(x, m, *sorted((s * a, s * b)), foot, head, -0.55, 0.1, tone=1.08 * _off(0.05))
        for d in JOINTS:
            g.strap(x, m, s * d, foot + 0.05, head, 0.1, (foot + 1.0, (foot + head) / 2, head - 1.0))
            g.seam(x, m, s * d, foot + 0.6, head - 0.6, 0.1)


def across(x, m, x0, x1, z, lo, hi):
    """A wall of the tub's plate straight across from x0 to x1 (to the left)."""
    w = (x1 - x0) / 2
    Girth([(x1, z, 0, 1), (x0, z, 0, 1)]).plate(x, m, -w, w, lo, hi, -0.25, 0.25, tone=1.05)


def cabin(m, h):
    """The troop cabin: the tub's walls carried up from the hold's rail, and over them the strongbox's lid once more, a head higher, for the riders sit on the hold's floor;
    loopholes under its edge, a door in the stern over the gate, a ladder up to it."""
    front, door, top = LID_REAR + 0.5, 2.8, 18.8
    x, g, foot, head, trim, paint = Mould("cabin"), upright(h, front), RIM - 0.05, 17.1, m["trim"], m["house"]
    walls(x, m, g, foot, head, door)
    w = h.plan.half(-10.0) + h.out(-10.0, RIM)
    across(x, m, 0.1 - w, w - 0.1, front - 0.18, LID_TOP - 0.1, head)         # its face a little ahead of the side walls' ends
    # The roof, made as the strongbox's lid: a deep edge round it, plates let in, straps across where the walls' joints are.
    line = [(-0.7, head), (0.6, head), (0.72, head + 0.14), (0.72, top - 0.38), (0.36, top), (-0.95, top), (-0.95, top - 0.35)]
    ds = [g.end + 1.0, *reversed(g.stops(1.7 - g.end, g.end - 1.7)), -g.end - 1.0]
    ends = lambda d, e, y: V((math.copysign(g.at(d)[0](0, e).x, d), y, front - (0.0 if e > 0.5 else 0.36 if e > -0.9 else 0.95))) if abs(d) > g.end else g.at(d)[0](y, e)
    x.loft([[ends(d, e, y) for d in ds] for e, y in line], paint, (True, True), tones=[0.5, 0.8, 0.72, 0.85, 0.8, 0.7, 0.5], caps_mat=(m["lining"], trim), caps_tone=(0.7, 0.55))
    zs = [-28.1 + d - 13.55 for d in JOINTS[1:]]
    for z in zs:
        x.box(Frame((0, top - 0.05, z), "+y"), 2 * (w + 1.2), 1.5, 0.45, trim, 0.13, (False, True), tone=1.12)
        for s in (-1, 1):
            f = Frame((s * (w + 0.85), head + 0.2, z), (s, 0, 0), (0, 1, 0))
            x.box(f, 1.5, top - head - 0.1, 0.42, trim, 0.13, (False, True), v=(top - head - 0.1) / 2, tone=1.12)
            x.bolt(f.p(0, 0.8, 0.42), (s, 0, 0), trim, 0.46, 0.36, 1.35)
    reach = lambda z: h.plan.half(z) + h.out(z, RIM) - 1.2
    for i, (za, zb) in enumerate(((STERN - 0.45 + 1.25, zs[0] - 0.95), (zs[0] + 0.95, zs[1] - 0.95), (zs[1] + 0.95, front - 1.1))):
        for o in (-1, 1):
            run = [za] if i else [za + 0.05, za + 0.4, za + 1.0, za + 1.9, za + 3.2]
            side = [(reach(max(STERN + 0.5, z - 0.35)) if i == 0 else reach(z), z) for z in run + [zb]]
            shape = [(0.14, za), *side, (0.14, zb)]
            bare = (i, o) == (1, 1)
            x.loft([[V((o * px, y, pz)) for px, pz in shape] for y in (top - 0.34, top + 0.04)], m["patch"] if bare else paint, (False, True), shade=(1.1 if bare else 0.72) * _off(0.09))
    # A loophole in every plate of its sides, behind a leaf with a slit.
    for s in (-1, 1):
        for d in (16.3, 24.5, 32.6):
            on, n = g.at(s * d)
            f = Frame(on(13.0, 0.1), n, (0, 1, 0))
            x.box(f, 3.0, 2.6, 0.12, m["hole"], 0.0, (False, True), v=1.3)
            framed(x, lambda u, v, t: f.p(u, v, t + 0.12), 1.75, 0.0, 2.6, 1.1, 1.15, 1.6, 0.4, paint, trim, 0.8)
            x.turned(f.p(-1.4, 2.75, 0.35), f.across, [(0, 0.36), (2.8, 0.36)], trim, 7, tones=[1.2, 1.2])
    parts = [x.done()]
    # The door, a frame round it, a drip board over it.
    x, z = Mould("door"), g.at(0)[0](0, 0).z
    for s in (-1, 1):
        x.bar((s * (door + 0.1), foot - 0.06, z - 0.05), (s * (door + 0.1), 15.6, z - 0.05), 1.0, 1.0, trim, (0, 0, 1), tones=[1.0, 1.2])
    x.bar((-door - 0.6, 15.5, z - 0.25), (door + 0.6, 15.5, z - 0.25), 1.5, 0.8, trim, tones=[1.25, 1.25])
    f = Frame((0, foot + 0.05, z + 0.25), "-z")
    x.box(f, 2 * door - 0.9, 8.6, 0.55, m["blue"], 0.15, (False, True), v=4.3, shade=1.05)
    for y in (1.6, 6.9):
        x.box(f.moved(-0.4, y, 0.5), 3.9, 0.9, 0.25, trim, 0.08, (False, True), tone=1.25)
        x.turned(f.p(-door + 0.35, y - 0.6, 0.45), "+y", [(0, 0.4), (1.2, 0.4)], trim, 7, tones=[1.2, 1.2])
    x.box(f.moved(0, 4.9, 0.55), 2.2, 0.55, 0.05, m["hole"], 0.0, (False, True), tone=0.4)
    x.pipe([f.p(1.5, 3.1, 0.5), f.p(1.5, 3.1, 1.1), f.p(1.5, 4.5, 1.1), f.p(1.5, 4.5, 0.5)], 0.2, m["raw"], 6, 0.3)
    parts.append(x.done())
    parts += ladder("steps", m, (0, -6.4, STERN - 1.75), (0, RIM + 0.9, STERN - 1.35), 4.0, "-z")
    x = Mould("benches")
    for s in (-1, 1):
        x.bar((s * 8.7, BED + 4.2, front - 0.8), (s * 8.7, BED + 4.2, STERN + 1.6), 3.8, 0.5, m["plank"], tones=[0.8, 0.8])
        for z in (-8.0, -15.0, -22.0, -28.5):
            x.bar((s * 9.3, BED, z), (s * 9.3, BED + 4.1, z), 0.6, 1.4, trim, (0, 0, 1))
    return parts + [x.done()] + scuttle("cabin_hatch", m, (4.4, top - 0.1, zs[0] - 3.9), 5.4)


# The gunners' feet; each gun's foot stands on its pedestal 3.5 behind them and 8.3 over the deck: the left one looks ahead, past the funnel, the right one back.
GUNDECK, GUNNERS = 6.5, ((5.0, -15.75, 1), (-5.0, -22.75, -1))


def gundeck(m, h):
    """The gun deck: a deck laid on the hold's rail, so high that the guns swing over the strongbox's lid; round it a parapet of the tub's plate as high as the lid; across its
    middle a bulkhead that carries the pedestals. One comes up out of the strongbox's door by the well left before the deck."""
    x, g, foot, head, trim, iron = Mould("gundeck"), upright(h, STEP - 1.4), RIM - 0.05, 13.7, m["trim"], m["iron"]
    y, front, mid = GUNDECK, -7.0, (GUNNERS[0][1] + GUNNERS[1][1]) / 2
    walls(x, m, g, foot, head)
    ds = g.stops(-g.end, g.end)
    rail_ = [(-0.75, head - 0.1), (-0.95, head + 0.3), (-0.6, head + 0.65), (0.15, head + 0.65), (0.5, head + 0.3), (0.3, head - 0.1)]
    x.loft([[g.at(d)[0](v, e) for e, v in rail_] for d in ds], trim, (True, True), side=[1.0, 1.45, 1.9, 1.5, 1.0, 0.7])
    h.deck(x, y, STERN, front, m["deck"], 0.95, -0.72)
    half = h.plan.half(front) - 0.6
    x.bar((-half, y - 0.55, front), (half, y - 0.55, front), 0.7, 1.15, trim, tones=[1.2, 1.2])
    pane(x, (-half, front), (half, front), BED, y - 1.0, (0, 1), m["lining"], (0.7, 0.9))
    for s in (-1, 1):                                     # the bulkhead, a passage in its middle
        across(x, m, *sorted((s * 1.7, s * half)), mid, y - 0.05, y + 4.55)
        x.bar((s * 1.7, y + 4.6, mid), (s * half, y + 4.6, mid), 1.0, 0.5, trim, tones=[1.25, 1.25])
        x.bar((s * 1.7, y, mid), (s * 1.7, y + 5.0, mid), 0.7, 1.1, trim, (0, 0, 1), tones=[1.0, 1.2])
    for px, pz, way in GUNNERS:
        gz = pz - 3.5 * way
        x.turned((px, y - 0.05, gz), "+y", [(0, 2.5), (0.45, 2.5), (0.6, 2.1), (4.2, 1.6), (6.9, 1.3), (7.3, 1.35), (7.7, 1.55), (8.35, 1.55)], iron, 12, (False, True), tones=[0.8, 1.15, 0.9, 1.0, 1.05, 1.1, 1.2, 1.35], start=math.pi / 12)
        for k in range(6):
            a = math.tau * (k + 0.5) / 6
            x.bolt((px + 2.3 * math.cos(a), y + 0.4, gz + 2.3 * math.sin(a)), "+y", m["raw"], 0.24, 0.22, 1.2)
        # The gunner's saddle, on an arm of the pedestal.
        x.bar((px, y + 3.7, gz + way), (px, y + 3.7, pz + way * 0.4), 1.0, 0.8, trim, tones=[1.0, 1.2])
        f = Frame((px, y + 4.1, pz - way * 0.4), "+y", (0, 0, way))
        x.rect(f, 4.6, 2.9, [(0, -0.4), (0.3, 0), (0.55, 0)], iron, 0.8, 2, tones=[0.8, 1.1, 1.2])
        x.rect(f, 4.3, 2.6, [(0.5, 0), (0.75, 0), (0.9, -0.35)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.15], caps_tone=(1, 1.1))
    parts = [x.done()]
    for i, (lo, hi) in enumerate((((-10.3, y, -16.2), (-6.0, y + 4.4, -8.6)), ((6.0, y, -30.2), (10.3, y + 4.4, -22.4)))):
        parts += dimmed(crate(f"rounds{i}", m, lo, hi, m["house"]), 0.8)
    return parts


# --- the armour ------------------------------------------------------------------------------------------------------------------------------

def bowline(h):
    """The line on the bulwark's rail from the strongbox's left post round the bow to its right one: 0 at the bow's middle, + to the driver's side."""
    return Girth([p for p in h.plan.points([HOUSE + 1.2, 24.5, 28.0]) if p[1] >= HOUSE + 1.19], lambda z: h.out(z, RIM))


def rolled(x, m, g, stops, y, e0, e1, tone=1.0):
    """A rolled iron rim along the upper edge y (a height, or a function of the place) of plates that stand e0 to e1 out of the line g, over the places stops."""
    line = [(e0 - 0.1, -0.25), (e0 - 0.32, 0.1), (e0 - 0.05, 0.46), (e1 + 0.05, 0.46), (e1 + 0.34, 0.1), (e1 + 0.12, -0.25)]
    x.loft([[g.at(d)[0]((y(d) if callable(y) else y) + v, e) for e, v in line] for d in stops], m["trim"], side=[1.0, 1.45, 1.85, 1.4, 1.0, 0.7], shade=tone)


def aprons(x, m):
    """Breastworks along the shelves: between the strongbox's posts, up from the strake and in to its sill over the chest, three plates a side, a bent strap on each joint."""
    ends = (STEP + 1.5, 5.3, 12.3, HOUSE - 1.0)
    shape = [(15.25, BELT - 0.1), (15.25, 5.0), (12.72, 8.62), (12.2, 8.62)]
    for s in (-1, 1):
        for a, b in zip(ends, ends[1:]):
            tone, o, run = _mul(BROWN, 1.08 * _off(0.06)), RNG.random(), 0.0
            for (xa, ya), (xb, yb), own in zip(shape, shape[1:], (1, 1, 0)):
                long = math.dist((xa, ya), (xb, yb))
                rows = [ROWS[1] - r / 25 for r in (run, run + long)]
                x.new()
                x.shift = (o, 0.0)
                x.face([(s * xa, ya, a), (s * xa, ya, b), (s * xb, yb, b), (s * xb, yb, a)], m["hull"] if own else m["trim"],
                       [(a / 25, rows[0]), (b / 25, rows[0]), (b / 25, rows[1]), (a / 25, rows[1])] if own else None, tone if own else 1.5, (s, 0.6, 0))
                run += long
        for z in (ends[0], ends[-1]):
            x.new().face([(s * px, py, z) for px, py in shape + [(11.3, 8.62), (11.3, BELT - 0.1)]], m["trim"], None, 1.1, (0, 0, -1 if z < 0 else 1))
        for z in (ends[0] + 0.75, *ends[1:-1], ends[-1] - 0.75):
            (xa, ya), (xb, yb), (xc, yc) = shape[:3]
            u = V((s * (yc - yb), xb - xc, 0)).normalized()
            x.bar((s * (xa + 0.16), ya - 0.1, z), (s * (xb + 0.16), yb + 0.05, z), 1.5, 0.42, m["trim"], (s, 0, 0), tones=[1.05, 1.2])
            x.bar(V((s * xb, yb, z)) + u * 0.16, V((s * (xc + 0.05), yc + 0.05, z)) + u * 0.16, 1.5, 0.42, m["trim"], u, tones=[1.2, 1.35])
            x.bolt((s * (xa + 0.36), 3.7, z), (s, 0, 0), m["trim"], 0.4, 0.34, 1.35)
            for t in (0.2, 0.82):
                x.bolt(V((s * xb, yb, z)).lerp(V((s * xc, yc, z)), t) + u * 0.36, u, m["trim"], 0.4, 0.34, 1.35)


def skirts(x, m, low):
    """Skirts hung from the strake, one to a road wheel and as wide as they stand apart, down to low; the side ladders stay free."""
    for s in (-1, 1):
        at = lambda a, b, w: V((s * (15.42 + w), b, a))
        for z in ROADS:
            a, b = z - 4.95, z + 4.95
            a, b = -4.5 if z == ROADS[2] else a, -10.0 if z == ROADS[3] else b + 1.9 if z == ROADS[0] else b
            c = 1.3
            slab(x, m, at, [(a, 1.32), (a, low + c), (a + c, low), (b - c * (2.4 if z == ROADS[0] else 1), low), (b, low + c * (2.4 if z == ROADS[0] else 1)), (b, 1.32)], 0.45, tone=1.12 * _off(0.06), edge=1.45)
            for q in (a + 1.7, b - 1.7):
                x.box(Frame((s * 15.8, -0.9, q), (s, 0, 0), (0, 1, 0)), 1.2, 3.1, 0.4, m["trim"], 0.12, (False, True), v=1.55, tone=1.2)
                for y in (-0.3, 1.3):
                    x.bolt((s * 16.18, y, q), (s, 0, 0), m["trim"], 0.36, 0.3, 1.4)


def scrap(m, h, long):
    """Scrap plates: whatever lay about the yard, hung over the bulwark, leant on the strongbox and tied to the strake: no two alike, gaps between them. The one before the band
    covers the middle seat and the passenger's and has a rough slot for them; the driver's half stays open."""
    x, g, trim, raw = Mould("scrap"), bowline(h), m["trim"], m["raw"]

    def hung(d, w, y0, y1, turn, mat, tone, cut=(0.0, 0.0, 0.0, 0.0), hooks=(-0.3, 0.3)):
        """A plate over the bulwark: at d, w wide, from y0 to y1, askew by turn degrees, its corners cut; two straps bent over the rail carry it."""
        on, n = g.at(d)
        c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        f = Frame(on(y1, 1.12), n, V((0, c, 0)) + V((n.z, 0, -n.x)) * k)
        l = y1 - y0
        a, b, c_, e = cut
        shape = [(-w / 2 + a, -l), (w / 2 - b, -l), (w / 2, -l + b), (w / 2, -c_), (w / 2 - c_, 0), (-w / 2 + e, 0), (-w / 2, -e), (-w / 2, -l + a)]
        slab(x, m, f.p, [q for i, q in enumerate(shape) if math.dist(q, shape[i - 1]) > 0.02], 0.42, mat, tone=tone, edge=1.5)
        for u in hooks:
            q = f.p(u * w, RIM + 0.35 - y1, 0.0)
            x.bar(q, q - n * 2.6, 1.0, 0.36, trim, tones=[1.35, 1.35])
            x.bar(q - n * 2.45 + V((0, 0.15, 0)), q - n * 2.45 - V((0, 1.6, 0)), 1.0, 0.36, trim, n, tones=[1.3, 1.1])
            for v in (0.0, -1.1):
                x.bolt(q + f.up * v + n * 0.42, n, raw, 0.4, 0.3, 1.3)

    rust = m["patch"]
    hung(-1.3, 8.2, 0.6, 7.9, 2.5, None, 1.25, (0.0, 1.6, 0.0, 0.0))
    hung(-10.4, 6.4, 1.9, 9.4, -4.0, m["house"], 0.7, (0.0, 0.0, 1.4, 0.0))
    hung(13.4, 5.8, 1.0, 8.6, 3.5, rust, 1.35, (1.1, 0.0, 0.0, 1.8))
    # Before the band, on two struts of angle iron that stand on the foredeck.
    f = Frame((3.95, 6.0, 29.35), (0, 0.13, 1))
    framed(x, lambda u, v, t: f.p(u + 0.03 * v, v + 0.02 * u, t), 3.55, 0.0, 6.1, 2.6, 4.15, 4.8, 0.45, rust, trim, 1.2)
    for u in (-2.5, 2.5):
        x.bar((f.at.x - u, FOREDECK - 0.05, 29.75), f.p(u, 5.4, -0.2), 0.8, 0.8, trim, (0, 0, 1), tones=[1.0, 1.2])
        for v in (0.8, 5.2):
            x.bolt(f.p(u, v, 0.45), f.out, raw, 0.4, 0.32, 1.3)
    # On the shelves: an old door on the right; the belt's spare links over the sill and a plate off a deckhouse on the left.
    f = Frame((-14.35, SHELF_Y, 9.3), (-1, 0.26, 0), (0.26, 1, 0))
    for i in range(6):
        x.box(f.moved(-4.6 + 1.84 * i, 3.1 + RNG.uniform(-0.12, 0.12), -0.2), 1.74, 6.2, 0.5 + RNG.uniform(0, 0.08), m["plank"], 0.08, tone=_mul((0.80, 0.68, 0.56), _off(0.14)))
    for v in (1.2, 5.0):
        x.box(f.moved(0, v, 0.34), 10.8, 0.95, 0.3, trim, 0.1, tone=1.25)
        for u in (-4.6, -0.9, 2.8, 4.7):
            x.bolt(f.p(u, v, 0.62), f.out, raw, 0.34, 0.28, 1.25)
    y, lean = V((-0.2, 0.98, 0)), V((0.98, 0.2, 0))                    # up the leaning strip, and out of it
    for i in range(3):
        o = V((13.75, SHELF_Y + 1.25, 15.4)) + y * long * i
        shoe(x, m, long, lambda a, b, c: o + V((0, 0, a)) + lean * b + y * c, 1.25)
    f = Frame((14.3, SHELF_Y, 1.2), (1, 0.26, 0), (-0.26, 1, 0))
    slab(x, m, f.p, [(-3.6, 0), (3.6, 0), (3.6, 4.2), (2.4, 6.0), (-3.6, 6.0)], 0.42, m["house"], tone=0.78, edge=1.4)
    x.turned(f.p(-0.9, 3.4, 0.42), f.out, [(0, 1.5), (0.25, 1.5), (0.3, 1.1)], trim, 12, (False, False), tones=[1.0, 1.3, 1.1])
    x.turned(f.p(-0.9, 3.4, 0.43), f.out, [(0, 1.15), (0.03, 1.15)], m["hole"], 12, (False, True), caps_tone=(1, 0.4))
    # Tied to the strake before the wheels.
    for s, z, w, y0, turn, mat, tone in ((-1, 19.6, 9.0, -5.2, 2.0, None, 1.2), (-1, -17.5, 6.6, -4.4, -3.0, rust, 1.25), (1, 13.0, 7.4, -4.9, -2.5, rust, 1.3), (1, -19.0, 8.4, -4.6, 2.5, None, 1.25)):
        c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        f = Frame((s * 15.75, 0.75, z), (s, 0, 0), (0, c, k))
        slab(x, m, f.p, [(-w / 2, y0), (w / 2 - 1.2, y0), (w / 2, y0 + 1.2), (w / 2, 0), (-w / 2, 0)], 0.42, mat, tone=tone, edge=1.5)
        for u in (-w * 0.34, w * 0.34):
            q = f.p(u, -0.6, 0.5)
            x.pipe([q, V((q.x + s * 0.3, BELT - 0.6, q.z)), V((s * 15.5, BELT + 0.35, q.z)), V((s * 14.7, SHELF_Y + 0.2, q.z + 0.2))], 0.2, m["rope"], 5, 0.4, tones=[_mul(HEMP, 1.1)] * 2)
    return [x.done()]


def plates(m, h):
    """Fitted plates: the bulwark carried up round the bow to the crew's shoulders, cut low before the driver, breastworks along the shelves to the strongbox's sill, skirts over
    the belts' upper run."""
    x, g = Mould("plates"), bowline(h)
    foot, high, low, (n0, n1), slope = RIM - 0.1, 9.7, 8.05, (0.8, 8.8), 1.3
    top = lambda d: high - (high - low) * min(1.0, max(0.0, min(d - n0 + slope, n1 + slope - d) / slope))
    joints = (-17.0, -11.0, -5.2, n0 - slope, n1 + slope, 17.0)
    ends = (-g.end, *joints, g.end)
    for a, b in zip(ends, ends[1:]):
        for c, d in ((n0 - slope, n0), (n0, n1), (n1, n1 + slope)) if a == n0 - slope else ((a, b),):
            g.plate(x, m, c, d, foot, top, 0.3, 0.9, tone=1.1 * _off(0.05) if a != n0 - slope else 1.1, sheet=(0.3, foot, 24.0) if a == n0 - slope else None)
    for d in joints:
        g.strap(x, m, d, foot, high - 0.1, 0.9, (foot + 1.0, high - 0.9))
        g.seam(x, m, d, foot + 0.6, high - 0.6, 0.9)
    for d in (-g.end + 0.75, g.end - 0.75):
        g.strap(x, m, d, foot, high - 0.1, 0.9, (foot + 1.0, high - 0.9))
    rolled(x, m, g, sorted({*g.stops(-g.end, g.end), n0 - slope, n0, n1, n1 + slope}), top, 0.3, 0.9)
    aprons(x, m)
    skirts(x, m, -3.5)
    return [x.done()]


def heavy(m, h):
    """Heavy plating: the bow walled in from the bulwark's rail to the lid's height and roofed over to the shield, a slit with a hood before the driver, its shutter slid down, and
    one at each side for the ports; plates with slits over the strongbox's sides, the hold's sides raised to the lid's edge, skirts down over the road wheels."""
    x, g, trim = Mould("heavy"), bowline(h), m["trim"]
    foot, sill, brow, head, e0, e1 = RIM - 0.1, 9.0, 11.0, 15.2, 0.3, 0.9
    slit, port = (0.8, 8.4), (18.6, 20.8)
    joints = (-16.9, -11.4, -5.9, -0.5, 9.7, 16.9)
    ends, tile = (-g.end, *joints, g.end), (head - sill) / (ROWS[1] - ROWS[0])
    for a, b in zip(ends, ends[1:]):
        g.plate(x, m, a, b, foot, sill, e0, e1 + 0.1, tone=1.05 * _off(0.05))
        tone, sheet = 1.1 * _off(0.05), (RNG.random(), sill, tile)
        holes = [(c, d, lo, hi) for c, d, lo, hi in ((*slit, sill, brow), (*port, 9.95, 11.35), (-port[1], -port[0], 9.95, 11.35)) if a < c and d < b]
        for c, d, lo, hi in holes:
            pieces = [(a, c, sill, head), (d, b, sill, head), (c, d, hi, head)] + ([(c, d, sill, lo)] if lo > sill else [])
            for p, q, u, v in pieces:
                g.plate(x, m, p, q, u, v, e0, e1, tone=tone, sheet=sheet)
        if not holes:
            g.plate(x, m, a, b, sill, head, e0, e1, tone=tone, sheet=sheet)
    for d in joints:
        g.strap(x, m, d, foot, head, e1 + 0.05, (foot + 1.2, 10.6, head - 1.2))
        g.seam(x, m, d, sill + 0.6, head - 0.7, e1)
    for d in (-g.end + 0.75, g.end - 0.75):
        g.strap(x, m, d, foot, head, e1 + 0.05, (foot + 1.2, head - 1.2))
    n = 38
    for i in range(n):                                    # the upper course riveted on over the lower one
        d = -g.end + 1.0 + (2 * g.end - 2.0) * i / (n - 1)
        if all(abs(d - j) > 1.0 for j in joints) and not slit[0] - 0.6 < d < slit[1] + 0.6:
            on, out = g.at(d)
            stud(x, m, on(sill - 0.4, e1 + 0.1), out)
    rolled(x, m, g, g.stops(-g.end, g.end), head, e0, e1)
    # The hoods; the driver's shutter down between its guides.
    for (a, b), low, up, far in ((slit, sill, brow, 2.1), (port, 9.95, 11.35, 1.3), ((-port[1], -port[0]), 9.95, 11.35, 1.3)):
        a, b = a - 0.35, b + 0.35
        hood = lambda d: [g.at(d)[0](y, e) for y, e in ((up + 1.3, e1 - 0.05), (up + 0.3, e1 + far), (up - 0.08, e1 + far - 0.05), (up + 0.8, e1 - 0.05))]
        x.loft([hood(d) for d in g.stops(a, b)], trim, side=[1.35, 1.5, 0.7, 0.8])
        for d, w in ((a, 0.3), (b, -0.3)):
            x.loft([[g.at(d + q)[0](y, e) for y, e in ((up + 1.2, e1 - 0.05), (up + 0.25, e1 + far - 0.05), (up - 0.3, e1 + far - 0.1), (low - 0.1, e1 + 0.35), (low - 0.1, e1 - 0.05))] for q in (0.0, w)], trim, shade=1.15)
        g.plate(x, m, a, b, low - 0.45, low, e0 - 0.3, e1 + 0.5, trim, 1.1, 1.35)
    for d in (slit[0] - 0.2, slit[1] + 0.2):
        g.strap(x, m, d, foot + 0.25, sill, e1 + 0.2, (), 0.7)
    g.plate(x, m, slit[0] + 0.1, slit[1] - 0.1, foot + 0.3, sill - 0.5, e1 + 0.12, e1 + 0.5, m["house"], 0.8)
    on, out = g.at((slit[0] + slit[1]) / 2)
    x.pipe([on(7.4, e1 + 0.45), on(7.4, e1 + 0.95), on(8.0, e1 + 0.95), on(8.0, e1 + 0.45)][::-1], 0.18, m["raw"], 5, 0.2)
    # The roof from the wall back to the shield's round corners, a notch in it for the band's shutter.
    y, back, half = LID_TOP - 0.3, 28.9, 6.9
    flat = lambda pts: x.face(pts, m["hull"], [(p[0] / 26, ROWS[0] + 0.01 + (p[2] - 24.4) / 48) for p in pts], _mul(BROWN, 1.05), (0, 1, 0))
    edge = [g.at(d)[0](y, e0 + 0.05) for d in g.stops(-g.end, g.end)]
    x.new()
    x.shift = (0.37, 0.0)
    for p, q in zip(edge, edge[1:]):
        if min(p.z, q.z) < back < max(p.z, q.z):              # the plate that crosses the notch's line
            c = p.lerp(q, (back - p.z) / (q.z - p.z))
            p, q = (c, q) if q.z > p.z else (p, c)
        if min(p.z, q.z) >= back - 0.01:
            flat([(p.x, y, p.z), (q.x, y, q.z), (q.x, y, back), (p.x, y, back)])
    inner = lambda z: half if z > 27.3 else SHIELD_HALF - ROUND + math.sqrt((ROUND + 0.95) ** 2 - (z - FRONT + ROUND) ** 2)
    for s in (-1, 1):
        reach = lambda z: h.plan.half(z) + h.out(z, RIM) + e0 + 0.05
        zs = (24.5, 25.4, 26.3, 27.29, 27.31, back)
        for a, b in zip(zs, zs[1:]):
            flat([(s * inner(a), y, a), (s * reach(a), y, a), (s * reach(b), y, b), (s * inner(b), y, b)])
        x.bar((s * half, y + 0.12, 27.2), (s * half, y + 0.12, g.at(0)[0](0, e0).z - 0.9), 1.4, 0.42, trim, tones=[1.3, 1.3])
        x.bar((s * 10.3, y - 0.2, 24.5), (s * (reach(24.5) + 0.1), y - 0.2, 24.5), 0.6, 0.8, trim, tones=[1.2, 1.2])
    x.bar((-half, y - 0.1, back), (half, y - 0.1, back), 0.9, 0.9, trim, tones=[1.35, 1.35])
    x.bar((0, y + 0.12, back + 0.4), (0, y + 0.12, g.at(0)[0](0, e0).z), 1.4, 0.42, trim, tones=[1.3, 1.3])
    # The strongbox's sides: the breastworks and, hung from the lid's edge down over the sill, two long plates with a slit each.
    aprons(x, m)
    for s in (-1, 1):
        for a, b in ((STEP + 1.5, 8.4), (10.2, HOUSE - 1.1)):
            f = Frame((s * (LID_HALF + 0.05), 8.45, (a + b) / 2), (s, 0, 0), (0, 1, 0))
            framed(x, f.p, (b - a) / 2, 0.0, 3.9, (b - a) / 2 - 1.9, 1.75, 2.3, 0.45, m["hull"], trim, 1.1, True)
            for u in (-(b - a) / 2 + 1.6, (b - a) / 2 - 1.6):
                x.box(f.moved(u, 2.75, 0.42), 1.1, 1.9, 0.32, trim, 0.1, (False, True), tone=1.25)
                x.turned(f.p(u - 0.7, 3.95, 0.3), f.across, [(0, 0.42), (1.4, 0.42)], trim, 8, tones=[1.25, 1.25])
    # The hold's sides, open at the gate.
    u, gate, top = upright(h, STEP - 1.4), 7.3, 11.3
    for s in (-1, 1):
        for a, b in zip((gate, *JOINTS), (*JOINTS, u.end)):
            u.plate(x, m, *sorted((s * a, s * b)), foot, top, e0, e1, tone=1.1 * _off(0.05))
        for d in JOINTS:
            u.strap(x, m, s * d, foot, top, e1, (foot + 1.0, top - 0.9))
            u.seam(x, m, s * d, foot + 0.6, top - 0.6, e1)
        rolled(x, m, u, u.stops(*sorted((s * (gate - 0.3), s * u.end))), top, e0, e1)
        on, n = u.at(s * gate)
        x.bar(on(foot, 0.6), on(top + 0.75, 0.6), 1.3, 1.5, trim, n, tones=[1.1, 1.35])
    skirts(x, m, -7.1)
    return [x.done()]


# --- the running gear -------------------------------------------------------------------------------------------------------------------------

def belt(wheels, n):
    """The line the game runs a belt along (the framework's TrackBelt): round wheels [(z, y, radius)] in the code's order. Its length, and its n links' places at rest
    [(z, y, the outside's z, the outside's y)]."""
    if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(wheels, wheels[1:] + wheels[:1])) < 0:
        wheels = wheels[::-1]
    count, runs, length, places = len(wheels), [], 0.0, []

    def outside(a, b):
        apart = math.dist(a[:2], b[:2])
        dz, dy, lean = (b[0] - a[0]) / apart, (b[1] - a[1]) / apart, (a[2] - b[2]) / apart
        q = math.sqrt(1 - lean * lean)
        return dz * lean + dy * q, dy * lean - dz * q
    outs = [outside(wheels[i], wheels[(i + 1) % count]) for i in range(count)]
    for i, o in enumerate(outs):
        a, b, turn = wheels[i], wheels[(i + 1) % count], outs[(i + 1) % count]
        p, q = [(w[0] + o[0] * w[2], w[1] + o[1] * w[2]) for w in (a, b)]
        runs.append((length, math.dist(p, q), lambda s, p=p, q=q, o=o, l=math.dist(p, q): (p[0] + (q[0] - p[0]) * s / l, p[1] + (q[1] - p[1]) * s / l, *o)))
        length += math.dist(p, q)
        t0 = math.atan2(o[1], o[0])
        sweep = (math.atan2(turn[1], turn[0]) - t0) % math.tau
        if 0 < sweep <= 1.5 * math.pi:
            runs.append((length, sweep * b[2], lambda s, b=b, t0=t0: (b[0] + b[2] * math.cos(t0 + s / b[2]), b[1] + b[2] * math.sin(t0 + s / b[2]), math.cos(t0 + s / b[2]), math.sin(t0 + s / b[2]))))
            length += sweep * b[2]
    for i in range(n):
        s = i * length / n
        start, _, at = next(r for r in runs if s < r[0] + r[1])
        places.append(at(s - start))
    return length, places


def fulltrack(m, h):
    """The running gear's fixed parts, a side: outside the belt a girder of plate, a panel to a wheel with an arch over it, straps on its joints that go on up as the shelf's
    struts, its ends round the sprocket's and the idler's bearings; the axles, which stand in the tub's own sides."""
    x, trim, iron = Mould("gear"), m["trim"], m["iron"]
    back, top, pitch = TRACK_X + 2.05, -0.55, ROADS[0] - ROADS[1]
    for s in (-1, 1):
        at = lambda a, b, w: V((s * (back + w), b, a))
        arch = lambda z: [(z + a, b) for a, b in ((3.3, -6.7), (3.0, -5.2), (2.0, -4.15), (-2.0, -4.15), (-3.0, -5.2), (-3.3, -6.7))]
        round_ = lambda c, r, a0, a1, n=5: [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        for i, z in enumerate(ROADS):
            ahead, behind = z + pitch / 2 - 0.03, z - pitch / 2 + 0.03
            shape = [(ahead, top), (ahead, -6.7)] + arch(z) + [(behind, -6.7), (behind, top)]
            if z == ROADS[0]:                                       # up to the sprocket
                shape = round_(SPROCKET, 1.7, 80, -100) + [(24.6, -5.9), (22.9, -6.4)] + arch(z)[1:] + [(behind, -6.7), (behind, top), (25.0, top)]
            elif z == ROADS[-1]:                                    # and back to the idler
                shape = [(ahead, top), (ahead, -6.7)] + arch(z)[:-1] + [(z - 3.6, -5.7)] + round_(IDLER, 1.7, 280, 100) + [(-27.0, top)]
            slab(x, m, at, shape, 0.6, tone=1.12 * _off(0.05), edge=1.45)
        for z in [q + pitch / 2 for q in ROADS[1:]] + [24.9, -27.3]:
            lower = -6.3 if -26 < z < 24 else -3.6 if z > 0 else -2.6
            f = Frame((s * (back + 0.58), lower, z), (s, 0, 0), (0, 1, 0))
            x.box(f, 1.5, UNDER + 0.1 - lower, 0.42, trim, 0.12, (False, True), v=(UNDER + 0.1 - lower) / 2, tone=1.2)
            x.loft([[f.p(u, v - lower, w) for u, v in ((-1.9, UNDER + 0.15), (-1.9, 0.75), (-0.7, -0.35), (0.7, -0.35), (1.9, 0.75), (1.9, UNDER + 0.15))] for w in (0.02, 0.5)], trim, (False, True), shade=1.15)
            for y in ((lower + 0.7, -1.3) if lower > -5 else (-5.6, -3.4, -1.3)):
                x.bolt(f.p(0, y - lower, 0.42), (s, 0, 0), trim, 0.42, 0.36, 1.45)
        for (z, y), r in ((SPROCKET, 1.35), (IDLER, 1.25)):
            x.turned((s * (back + 0.5), y, z), (s, 0, 0), [(0, r), (0.5, r), (0.62, r * 0.86), (0.62, r * 0.55), (1.0, r * 0.5), (1.1, r * 0.3)], iron, 12, (False, True), tones=[0.8, 1.2, 1.45, 1.1, 1.3, 1.4])
            for i in range(5):
                a = math.tau * (i + 0.5) / 5
                x.bolt((s * (back + 1.1), y + math.cos(a) * r * 0.72, z + math.sin(a) * r * 0.72), (s, 0, 0), m["raw"], 0.2, 0.2, 1.2)
            x.turned((s * (FOOT - 0.2), y, z), (s, 0, 0), [(0, 2.3), (0.55, 2.3), (0.7, 1.0), (back - FOOT + 0.3, 1.0)], iron, 12, (False, False), tones=[0.9, 1.0, 0.9, 0.9])
        for z in ROADS:
            x.turned((s * (FOOT - 0.2), ROAD_Y, z), (s, 0, 0), [(0, 1.5), (0.5, 1.5), (0.6, 0.7), (4.6, 0.7)], iron, 9, (False, False), tones=[0.9, 1.0, 0.9, 0.9])
        for z, y in ROLLERS:
            x.turned((s * (FOOT - 0.2), y, z), (s, 0, 0), [(0, 0.4), (back - FOOT + 0.3, 0.4)], iron, 6, (False, False))
    return [x.done()]


def track_wheel(m, name, r, spokes, holes=0, start=0.0, teeth=0, sides=20):
    """A track's wheel round the origin, its axle along x, the same from both sides: two thick cast discs with a groove between them for the links' horns, a rim the belt has
    worn bright, ribs from hub to rim or holes between them; the sprocket's teeth from start round (radians from the top, forwards)."""
    x, mat, raw = Mould(name), m["cast"], m["worn"]
    tread = r if not teeth else r - 0.12
    for s in (-1, 1):
        x.turned((0, 0, 0), (s, 0, 0), [(0.42, r * 0.55), (0.42, tread), (1.55, tread), (1.75, tread - 0.2), (1.75, r * 0.82), (1.15, r * 0.76), (1.05, r * 0.44), (1.5, r * 0.38), (1.85, r * 0.27), (1.9, r * 0.12)], mat, sides, (False, True),
                 mats=[None, raw, raw] + [None] * 6, tones=[0.5, 0.75, 0.75, 1.3, 1.25, 0.75, 0.7, 1.1, 1.35, 1.25])
        for i in range(spokes):
            a = start + math.tau * i / spokes
            d = V((0, math.cos(a), math.sin(a)))
            x.bar(V((s * 1.15, 0, 0)) + d * r * 0.34, V((s * 1.25, 0, 0)) + d * r * 0.82, 0.62, 0.7, mat, (1, 0, 0), (False, False), tones=[1.25, 1.2], w1=0.9)
        for i in range(holes):
            a = start + math.tau * (i + 0.5) / holes
            x.turned((s * 1.0, math.cos(a) * r * 0.6, math.sin(a) * r * 0.6), (s, 0, 0), [(0, r * 0.13), (0.14, r * 0.13)], m["hole"], 7, (False, True), caps_tone=(1, 0.4))
        for i in range(teeth):                            # between the links, so that each one pushes
            a = start + math.tau * i / teeth
            d, t = V((0, math.cos(a), math.sin(a))), V((0, -math.sin(a), math.cos(a)))
            x.loft([[V((s * px, 0, 0)) + d * q + t * e for q, e in ((r - 0.4, -0.62), (r + 0.1, -0.5), (r + 0.6, -0.2), (r + 0.6, 0.2), (r + 0.1, 0.5), (r - 0.4, 0.62))] for px in (0.7, 1.45)], mat, shade=1.15)
    x.turned((-0.5, 0, 0), "+x", [(0, r * 0.5), (1.0, r * 0.5)], mat, 12, (False, False), tones=[0.5, 0.5])
    return [x.done()]


def roller(m):
    x, r = Mould("roller"), ROLLER_R
    for s in (-1, 1):
        x.turned((0, 0, 0), (s, 0, 0), [(0.0, r * 0.5), (0.45, r * 0.5), (0.45, r), (1.6, r), (1.7, r * 0.8), (1.7, r * 0.3)], m["cast"], 10, (False, True), tones=[0.6, 0.6, 1.0, 1.2, 1.2, 1.0])
    return [x.done()]


def shoe(x, m, long, at, tone=1.0):
    """One link of the belt, long units from pin to pin; at: from its own place (its origin on the belt's line, the belt's inner face; its outer face towards y) to the game's:
    a broad flat cast shoe, a low grouser across it, a horn inside that runs between the wheels' discs, the pin's ends."""
    w, a = BELT_HALF, long / 2 - 0.09
    sole = [(-a, 0.0), (a, 0.0), (a, 0.40), (0.52, 0.44), (0.34, SOLE + 0.08), (-0.30, SOLE + 0.08), (-0.56, 0.44), (-a, 0.40)]
    x.loft([[at(px, y, z) for z, y in sole] for px in (-w, w)], m["steel"], side=[0.8, 1.05, 1.3, 1.5, 2.1, 1.5, 1.3, 1.05], shade=tone)
    x.loft([[at(px * k, y, pz * k) for px, pz in ((-0.28, -0.5), (0.28, -0.5), (0.28, 0.5), (-0.28, 0.5))] for k, y in ((1.0, 0.05), (0.45, -0.95))], m["steel"], (False, True), tones=[0.9, 1.4], shade=tone)
    for s in (-1, 1):
        x.loft([[at(s * px, 0.22 + u, long / 2 + v) for u, v in ((-0.26, 0), (0, 0.26), (0.26, 0), (0, -0.26))] for px in (w - 0.1, w + 0.16)], m["raw"], (False, True), tones=[0.9, 1.2])


def link(m, long):
    x = Mould("link")
    shoe(x, m, long, lambda *p: V(p))
    return [x.done()]


# --- all together ---------------------------------------------------------------------------------------------------------------------------

def paints():
    """The yard's materials, and the Bear's own: the strake's worn iron, cast wheels, the hold's planks, its dark shelves, what the strongbox is lined with, and the blue of
    everything that opens."""
    m = materials("umber", "bone")
    T, rust = tiled_material, ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds")
    m["house"] = T("House", "Scratch_C_82.dds", 27, rough=0.9, bump=False, tint=(0.50, 0.452, 0.418))
    m["worn"] = T("Worn", rust[0], 9, rust[1], rough=0.7, tint=(0.52, 0.47, 0.41))
    m["steel"] = T("Steel", rust[0], 9, rust[1], rough=0.8, tint=(0.235, 0.217, 0.218))
    m["cast"] = T("Cast", rust[0], 10, rust[1], rough=0.85, tint=(0.40, 0.36, 0.33))
    m["plank"] = T("Plank", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.62, 0.61, 0.60))
    m["shelf"] = T("Shelf", "Diamondplate2.dds", 6, rough=0.9, tint=(0.62, 0.50, 0.40))
    m["lining"] = T("Lining", rust[0], 14, rust[1], rough=0.9, tint=(0.34, 0.30, 0.27))
    m["blue"] = T("Blue", "Scratch_C_13.dds", 22, "Scratch_C_13_n.dds", rough=0.9, tint=(0.33, 0.345, 0.365))
    return m


def main():
    reset()
    reseed(7)
    m, h = paints(), Hull()
    out = lambda n: f"{OUT_DIR}/meshes/madbeep_bear_{n}.mesh"
    # The belt as Bear.cs has it; where a joint between two links stands on the sprocket, a tooth goes.
    length, places = belt([(*SPROCKET, SPROCKET_R)] + [(z, ROAD_Y, ROAD_R) for z in ROADS] + [(*IDLER, IDLER_R)] + [(*c, ROLLER_R) for c in ROLLERS], LINKS)
    on = [math.atan2(oz, oy) for z, y, oz, oy in places if abs(math.dist((z, y), SPROCKET) - SPROCKET_R) < 0.01]
    print(f"belt {length:.3f} long, a link {length / LINKS:.3f}, a tooth {math.tau * SPROCKET_R / TEETH:.3f}, {len(on)} links on the sprocket")
    tooth = on[len(on) // 2] + math.pi / TEETH
    used = finish("body", body(m, h), out("body"), PREFIX, GROUND, 6.0)
    used += finish("fulltrack", fulltrack(m, h), out("fulltrack"), PREFIX, GROUND, 4.0)
    for name, part in (("hold", cargo), ("cabin", cabin), ("guns", gundeck)):
        used += finish(name, part(m, h), out(name), PREFIX, GROUND, 6.0)
    for name, parts in (("scrap", scrap(m, h, length / LINKS)), ("plates", plates(m, h)), ("heavy", heavy(m, h))):
        used += finish(f"armour_{name}", parts, out(f"armour_{name}"), PREFIX, GROUND, 6.0)
    for name, parts in (("sprocket", track_wheel(m, "sprocket", SPROCKET_R, TEETH, 0, tooth, TEETH, 18)), ("roadwheel", track_wheel(m, "road", ROAD_R, 0, 5)), ("idler", track_wheel(m, "idler", IDLER_R, 6)),
                        ("roller", roller(m)), ("link", link(m, length / LINKS))):
        used += finish(name, parts, out(name), PREFIX, -40, -30)
    write_tiled_materials(f"{OUT_DIR}/materials/madbeep_bear_barge.material", PREFIX, used, OUT_DIR)
    if PICTURE:                                           # the belts' ends that look out before and behind the shelves, and the first axle, which nothing shows
        made = bpy.data.objects
        ends = [placed(made["link"], (s * TRACK_X, y, z), (-math.atan2(oz, oy), 0, 0)) for s in (-1, 1) for z, y, oz, oy in places if not -31 < z < 29]
        picture([made["body"], made["fulltrack"]], PICTURE, ends, beneath=[suspension_frame([(ROADS[0], FOOT, ROAD_Y)])])


main()
