"""The Bear's hull with its shelves and lid, the shield, bow, hold and crew."""
import math

from kits import bargekit as wk
from kits.bargekit import RNG, STREAKS, V, _in, _mix, _mul, _off, bitts, casing, coaming, crate, Frame, helm, ladder, lamp, leaf, lever, Mould, roll, seat, stack
from vehicles.bear.form import (BAND, BED, BELT, BOW, BROWN, CEILING, CORNERS, FLOOR, FOOT, FOREDECK, FRONT, FUNNEL, FUNNEL_R, FUNNEL_TOP, GATE, HALF, HEMP, HOUSE, KEEL,
                                LAMP, LID, LID_HALF, LID_REAR, LID_TOP, PORT, RIM, ROUND, ROWS, SEATS, SHELF, SHELF_FRONT, SHELF_Y, SHIELD_HALF, SHIELD_LOW, SHIELD_TOP,
                                SILL, STEP, STERN, TOES, UNDER, Lines, row, skin, smooth, strake, stud, with_normals)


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
