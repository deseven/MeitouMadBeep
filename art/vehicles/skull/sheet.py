"""How the Skull's smith builds: sheets cut out of wrecks, bent over the hoops and over each other and riveted; flat irons bent round the body and
along the openings; bars drawn out thin. Everything is in the game's vehicle space (units of 10 cm) and returns Blender objects for blendkit.join.

    skin = Sheets(CORE, openings=[...])                                  on a formkit.Body, or on anything turned (Turned)
    skin.lay("belly", [(-130, -20), (-50, -20), (-48, 8), (-131, 9)], m["steel"])     corners (angle, z)
    skin.lay("flank", [...], m["blue"])                                  a later sheet lies on the earlier ones where they lap
    parts += skin.made(rivet=m["rivet"])
    parts += skin.flat("eye", ring, m["iron"], 1.1, 0.42, jamb=1.7)      a flat iron along a way over whatever lies there

A sheet is cut round the openings, its rust, its wear and the dirt in its seams are in TONES, by place, for the dirt function of the export.
"""
import math
import random

import bmesh
import numpy as np
from mathutils import Vector, noise
from mathutils.geometry import delaunay_2d_cdt

from common.blendkit import B, hull, mesh_object
from common.boatkit import own_uvs
from common.formkit import _frame, revolve

TONES = {}                                      # {spot(game point): factors of red, green and blue}
RUST = np.array((0.80, 0.56, 0.40))
BOLT = 0.3                                      # from this radius on a head has a flat top


def spot(p):
    return round(p[0], 2), round(p[1], 2), round(p[2], 2)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


# --- outlines in the plane -------------------------------------------------------------------------------------------------------------------

def signed(q, poly):
    """The distance of points q (n by 2) to a closed outline (m by 2), negative inside it."""
    a, e = poly, np.roll(poly, -1, axis=0) - poly
    w = q[:, None, :] - a[None]
    t = np.clip((w * e).sum(2) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
    near = np.sqrt(((w - e * t[..., None]) ** 2).sum(2)).min(1)
    y = q[:, None, 1]
    over = (a[:, 1] > y) != (a[:, 1] + e[:, 1] > y)
    x = a[:, 0] + (y - a[:, 1]) * e[:, 0] / np.where(np.abs(e[:, 1]) < 1e-12, 1e-12, e[:, 1])
    inside = ((q[:, None, 0] < x) & over).sum(1) % 2 == 1
    return np.where(inside, -near, near)


def along_(poly, step, closed=True):
    """The outline with points put in, none further apart than step."""
    out = []
    n = len(poly)
    for i in range(n if closed else n - 1):
        a, b = np.asarray(poly[i], float), np.asarray(poly[(i + 1) % n], float)
        k = max(1, math.ceil(float(np.linalg.norm(b - a)) / step))
        out += [a + (b - a) * j / k for j in range(k)]
    return np.array(out if closed else out + [np.asarray(poly[-1], float)])


def rounded(poly, r):
    """The outline's corners taken off by about r, as snips do it."""
    out = []
    n = len(poly)
    for i in range(n):
        a, p, b = (np.asarray(poly[k % n], float) for k in (i - 1, i, i + 1))
        u, v = a - p, b - p
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        k = min(r, 0.45 * lu, 0.45 * lv)
        if float(u @ v) / max(lu * lv, 1e-9) < -0.94:
            out.append(p)
        else:
            out += [p + u / lu * k, p + (u / lu + v / lv) * k * 0.3, p + v / lv * k]
    return np.array(out)


def sideways(poly):
    """The outward normal at each point of a closed outline (its corners' own: longer, so that an offset edge stays at its distance)."""
    d = np.roll(poly, -1, axis=0) - poly
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    n = np.stack([d[:, 1], -d[:, 0]], 1)
    if (poly[:, 0] * np.roll(poly[:, 1], -1) - np.roll(poly[:, 0], -1) * poly[:, 1]).sum() < 0:
        n = -n
    m = n + np.roll(n, 1, axis=0)
    m = m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
    return m / np.maximum((m * n).sum(1, keepdims=True), 0.45)


# --- surfaces -------------------------------------------------------------------------------------------------------------------------------

class Turned:
    """A turned surface about any axis, spoken to as formkit.Body is: z the way along the axis from at, a the angle round it (0 to the side of
    the axis that _frame calls u). profile: [(way, radius)]."""

    def __init__(self, at, axis, profile):
        self.c = Vector(at)
        self.u, self.v, self.w = _frame(axis)
        self.t, self.r = [p[0] for p in profile], [p[1] for p in profile]
        self.z0, self.z1 = self.t[0], self.t[-1]

    def radius(self, z):
        return float(np.interp(z, self.t, self.r))

    def _out(self, a):
        return self.u * math.cos(math.radians(a)) + self.v * math.sin(math.radians(a))

    def normal(self, z, a):
        e = 0.4
        slope = (self.radius(z + e) - self.radius(z - e)) / (2 * e)
        return (self._out(a) - self.w * slope).normalized()

    def at(self, z, a, lift=0.0):
        p = self.c + self.w * z + self._out(a) * self.radius(z)
        return tuple(p + self.normal(z, a) * lift) if lift else tuple(p)


# --- sheets -------------------------------------------------------------------------------------------------------------------------------------

class Sheet:
    made = True                                 # not only something that lies there (pad)


class Sheets:
    """Sheets on a surface (at, normal, z0, z1), each a patch of it: low off it where it lies on the hoops, thick, bent up over those laid
    before it over a way of ramp."""

    def __init__(self, surface, openings=(), low=0.25, thick=0.42, ramp=2.6, step=2.3, play=0.05):
        self.on, self.low, self.thick, self.ramp, self.step, self.play = surface, low, thick, ramp, step, play
        self.sheets, self._cache = [], {}
        dz = 0.4
        self.zs = np.linspace(surface.z0, surface.z1, max(2, int((surface.z1 - surface.z0) / dz) + 1))
        self.angles = np.arange(-270.0, 630.1, 4.0)
        once = int(360 / 4)
        rows = []
        for z in self.zs:
            p = np.array([surface.at(z, a) for a in self.angles[:once + 1]])
            d = np.linalg.norm(np.diff(p, axis=0), axis=1)
            rows.append(np.concatenate([[0], np.cumsum(np.tile(d, 3))[:len(self.angles) - 1]]))
        self.ways = np.array(rows)
        self.openings = [np.asarray(o, float) for o in openings]

    # The way round the surface in units, from angle to angle, and back.

    def way(self, az):
        """How far round (units, from the angle -270) points (angle, z) are."""
        az = np.asarray(az, float).reshape(-1, 2)
        i = np.clip((az[:, 1] - self.zs[0]) / (self.zs[1] - self.zs[0]), 0, len(self.zs) - 1.001)
        k = np.clip((az[:, 0] + 270.0) / 4.0, 0, len(self.angles) - 1.001)
        i0, k0 = i.astype(int), k.astype(int)
        ti, tk = i - i0, k - k0
        w = self.ways
        return (w[i0, k0] * (1 - ti) + w[i0 + 1, k0] * ti) * (1 - tk) + (w[i0, k0 + 1] * (1 - ti) + w[i0 + 1, k0 + 1] * ti) * tk

    def flat_of(self, az, mid):
        """Points (angle, z) laid flat: units round from the line at the angle mid, and z."""
        az = np.asarray(az, float).reshape(-1, 2)
        return np.stack([self.way(az) - self.way(np.stack([np.full(len(az), mid), az[:, 1]], 1)), az[:, 1]], 1)

    def bent(self, sz, mid):
        """The other way: points laid flat back to (angle, z)."""
        out = []
        for s, z in np.asarray(sz, float).reshape(-1, 2):
            i = min(max((z - self.zs[0]) / (self.zs[1] - self.zs[0]), 0), len(self.zs) - 1.001)
            row = self.ways[int(i)] * (1 - i % 1) + self.ways[int(i) + 1] * (i % 1)
            out.append((float(np.interp(s + np.interp(mid, self.angles, row), row, self.angles)), z))
        return np.array(out)

    # Laying.

    def lay(self, name, corners, mat, thick=None, low=None, ramp=None, round_=0.45, inside=None, shade=1.0, turn=0.0, dent=0.09, seed=0, held=True,
            waver=0.05, beads=(), hidden=1.6, tile=None, cut=True, stand=None, within=None, over=None, stiff=False, skirt=False, step=None):
        """Adds a sheet with these corners [(angle, z)] on top of those there. inside: the material of its back, when one can see it (within: only
        from that z on). shade: how bright it is among its like; turn: which way its texture runs (degrees); held: rivets along its free edges, or
        bolts (radius, height, spacing); beads: stiffening beads pressed into it [((angle, z), (angle, z), width, height)]; hidden: how far under
        the next sheet it still has faces; cut: whether the openings go through it, or its own ones; stand: how much further off it stands,
        everywhere or as a function of (angle, z) arrays; over: what it lies on: all that was laid before it, only what it "laps", or the numbers
        of those; stiff: it lies on their highest place and does not follow them; skirt: its edge is folded down all round to them; step: how
        wide its net is."""
        s = Sheet()
        s.name, s.mat, s.inside, s.shade, s.turn, s.dent, s.seed, s.held, s.hidden, s.within = name, mat, inside, shade, turn, dent, seed, held, hidden, within
        s.cut = self.openings if cut is True else [np.asarray(o, float) for o in cut or ()]
        s.stand = (lambda a, z: np.full(len(a), float(stand))) if isinstance(stand, (int, float)) else stand
        s.over, s.level, s.skirt, s.step = over, 0.0, skirt, step or self.step
        s.thick, s.low, s.ramp, s.tile = self.thick if thick is None else thick, self.low if low is None else low, self.ramp if ramp is None else ramp, tile or mat["tile"]
        s.mid = (min(c[0] for c in corners) + max(c[0] for c in corners)) / 2
        # Its edges follow the angles, as its neighbours' do: laid flat they are a little bowed.
        scale = np.array((0.19, 1.0))
        plan = along_(rounded(self.flat_of(along_(np.asarray(corners, float) * scale, 4.0) / scale, s.mid), round_), 1.9)
        if waver:       # cut by hand
            out = sideways(plan)
            plan = plan + out * np.array([[waver * 2 * noise.noise(Vector((p[0] * 0.55 + seed, p[1] * 0.55, 3.7)))] for p in plan])
        s.plan, s.outline = plan, self.bent(plan, s.mid)
        s.beads = [(self.flat_of([a, b], s.mid), w, h) for a, b, w, h in beads]
        self.sheets.append(s)
        if over == "laps":
            i = len(self.sheets) - 1
            s.over = [j for j in range(i) if self._near(i, j) and ((signed(plan, self._plan(i, j)) < 0).any() or (signed(self._plan(i, j), plan) < 0).any())]
        if stiff:
            lo, hi = plan.min(0), plan.max(0)
            net = np.array([(x, y) for x in np.arange(lo[0], hi[0], 0.8) for y in np.arange(lo[1], hi[1], 0.8)])
            s.level = float(self.lift(len(self.sheets) - 1, self.bent(np.concatenate([plan, net[signed(net, plan) < 0]]), s.mid), False).max())
        return s

    def under(self, name, corners):
        """The numbers of the sheets that one with these corners laps, without the one of that name: it goes under that."""
        self.lay("try", corners, {"tile": 1}, waver=0, over="laps")
        tried = self.sheets.pop()
        self._cache = {pair: plan for pair, plan in self._cache.items() if len(self.sheets) not in pair}
        return [j for j in tried.over if self.sheets[j].name != name]

    def grown(self, way, by):
        """A closed way (angle, z) moved out by that much."""
        mid = (min(a for a, _ in way) + max(a for a, _ in way)) / 2
        plan = self.flat_of(along_(np.asarray(way, float) * np.array((0.19, 1.0)), 2.0) / np.array((0.19, 1.0)), mid)
        return [tuple(q) for q in self.bent(plan + sideways(plan) * by, mid)]

    def pad(self, way, wide, thick, over):
        """Something of that thickness that lies there already (an iron, wide round the way), so that later sheets go over it and span what it
        frames; over: the numbers of the sheets it lies on."""
        s = self.lay("pad", self.grown(way, wide), {"tile": 1}, thick, round_=0.0, waver=0, held=False, over=over)
        s.made = False
        return s

    def _plan(self, i, j):
        """The outline of sheet j laid flat as sheet i is."""
        if (i, j) not in self._cache:
            a, b = self.sheets[i], self.sheets[j]
            turn = 360 * round((a.mid - b.mid) / 360)
            self._cache[i, j] = self.flat_of(b.outline + np.array((turn, 0)), a.mid) if i != j else a.plan
        return self._cache[i, j]

    def _near(self, i, j, room=0.0):
        a, b = self._plan(i, i), self._plan(i, j)
        return (a.min(0) - room < b.max(0)).all() and (b.min(0) - room < a.max(0)).all()

    def lift(self, i, az, stand=True):
        """How far the underside of sheet i stands off the surface at points (angle, z): over the sheets laid before it where it covers them,
        bent up to them on the way there; stand: with what it stands off them."""
        s = self.sheets[i]
        out = np.full(len(az), s.low)
        q = self.flat_of(az, s.mid)
        for j in range(i) if s.over is None else s.over:
            if not self._near(i, j, s.ramp):
                continue
            w = smooth(1 - np.maximum(signed(q, self._plan(i, j)), 0) / s.ramp)
            some = w > 0.001
            if some.any():
                up = self.lift(j, az[some] + np.array((360 * round((self.sheets[j].mid - s.mid) / 360), 0))) + self.sheets[j].thick + self.play
                out[some] = np.maximum(out[some], s.low + w[some] * (up - s.low))
        if not stand:
            return out
        out = np.maximum(out, s.level)
        return out if s.stand is None else out + s.stand(az[:, 0], az[:, 1])

    def top(self, az, room=0.25):
        """How far the outermost sheet's face stands off the surface at points (angle, z)."""
        az = np.asarray(az, float).reshape(-1, 2)
        out = np.full(len(az), self.low + self.thick)
        for i, s in enumerate(self.sheets):
            for turn in (-360, 0, 360):
                p = az + np.array((turn, 0))
                if (np.abs(p[:, 0] - s.mid) > 200).all():
                    continue
                on = (np.abs(p[:, 0] - s.mid) < 180) & (signed(self.flat_of(p, s.mid), s.plan) < room)
                if on.any():
                    out[on] = np.maximum(out[on], self.lift(i, p[on]) + s.thick)
        return out

    def bare(self, z0, z1, room=0.5, step=0.7, turns=(-90, 270)):
        """Places (angle, z) between z0 and z1 that no sheet covers with room to its edge and no opening leaves open: holes between the sheets."""
        az = np.array([(a, z) for z in np.arange(z0, z1, step) for a in np.arange(*turns, 3.0)])
        ok = np.zeros(len(az), bool)
        for turn in (-360, 0, 360):
            p = az + np.array((turn, 0))
            for o in self.openings:
                m = (o[:, 0].min() + o[:, 0].max()) / 2
                near = np.abs(p[:, 0] - m) < 150
                ok[near] |= signed(self.flat_of(p[near], m), self.flat_of(o, m)) < 0.3
            for s in self.sheets:
                near = np.abs(p[:, 0] - s.mid) < 180
                ok[near] |= signed(self.flat_of(p[near], s.mid), s.plan) < -room
        return az[~ok]

    # Making.

    def _press(self, s, q):
        """What the beads add."""
        out = np.zeros(len(q))
        for (a, b), w, h in s.beads:
            e = b - a
            t = np.clip(((q - a) @ e) / max(1e-9, float(e @ e)), 0, 1)
            d = np.linalg.norm(q - a - e * t[:, None], axis=1)
            out = np.maximum(out, h * smooth(1 - (d - 0.18 * w) / (0.32 * w)))
        return out

    def _capsule(self, a, b, r, n=3):
        """The outline round a line at distance r."""
        w = (b - a) / max(1e-9, float(np.linalg.norm(b - a)))
        side = np.array((-w[1], w[0]))
        out = []
        for c, k in ((b, 0), (a, 1)):
            for i in range(n + 1):
                t = math.pi * (0.5 - i / n) + math.pi * k
                out.append(c + (w * math.cos(t) + side * math.sin(t)) * r)
        return np.array(out)

    def made(self, rivet=None, edge=0.1, spacing=2.9, first=0):
        """All of it, or what was laid from the number first on: every sheet, and the rivets along the edges one sees."""
        parts, heads = [], {}
        for i, s in enumerate(self.sheets):
            if i < first or not s.made:
                continue
            radius, height, apart = s.held if isinstance(s.held, tuple) else (0.21, 0.13, spacing)
            ob, held = self._mesh(i, edge, apart)
            parts.append(ob)
            heads.setdefault((radius, height), []).extend(held)
        for (radius, height), spots in heads.items():
            if rivet is not None and spots:
                parts.append(rivets(f"rivets{radius}", spots, rivet, radius, height, top=0.6 * (radius >= BOLT)))
        return parts

    def _mesh(self, i, edge, spacing):
        s = self.sheets[i]
        own, step = s.plan, s.step
        rim = own - sideways(own) * edge
        lo, hi = own.min(0) - 1.0, own.max(0) + 1.0
        above = [k for k in range(i + 1, len(self.sheets)) if self._near(i, k)]
        lids = [self._plan(i, k) for k in above if self.sheets[k].stand is None]
        holes = []
        for o in s.cut:
            turn = 360 * round((s.mid - (o[:, 0].min() + o[:, 0].max()) / 2) / 360)
            h = self.flat_of(o + np.array((turn, 0)), s.mid)
            if (h.min(0) < hi).all() and (h.max(0) > lo).all():
                holes.append(h)
        points, edges = [], []

        def line(poly):
            n0 = len(points)
            points.extend(poly)
            edges.extend((n0 + k, n0 + (k + 1) % len(poly)) for k in range(len(poly)))
        line(rim)
        loops = [rim]
        for poly in holes + lids:
            poly = along_(poly, 2.0)
            keep = ((poly > lo - 1.5) & (poly < hi + 1.5)).all(1)
            n0 = len(points)
            points.extend(poly)
            edges.extend((n0 + k, n0 + (k + 1) % len(poly)) for k in range(len(poly)) if keep[k] or keep[(k + 1) % len(poly)])
            loops.append(poly)
        for (a, b), w, _ in s.beads:
            for r in (0.18 * w, 0.5 * w):
                loops.append(along_(self._capsule(a, b, r), 2.4))
                line(loops[-1])

        def free(q, room):
            """Which points lie on the sheet, room from its edge, and clear of the openings."""
            ok = signed(q, rim) < -room
            for h in holes:
                ok &= signed(q, h) > room
            return ok
        # A row of points beside each edge and each seam, so that the dirt there stays there; then a net of them.
        rows = [rim - sideways(rim) * 0.95]
        for poly in lids:
            poly = along_(poly, 2.2)
            rows.append(poly + sideways(poly) * 0.95)
        placed_ = np.array(points)
        extra = []
        for r in rows:
            r = r[free(r, 0.45)]
            for p in r:
                if np.min(np.sum((placed_ - p) ** 2, 1)) > 0.62 ** 2 and (not extra or np.min(np.sum((np.array(extra) - p) ** 2, 1)) > 0.9 ** 2):
                    extra.append(p)
        xs, ys = np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step * 0.87)
        net = np.array([(x + (step / 2 if k % 2 else 0), y) for k, y in enumerate(ys) for x in xs])
        net = net[free(net, 0.5 * step)]
        if len(net):
            ok = np.ones(len(net), bool)
            for poly in loops[1:]:
                ok &= np.abs(signed(net, poly)) > 0.5 * step
            if extra:
                ok &= np.array([np.min(np.sum((np.array(extra) - p) ** 2, 1)) > (0.55 * step) ** 2 for p in net])
            net = net[ok]
        everything = [Vector(map(float, p)) for p in points] + [Vector(map(float, p)) for p in extra] + [Vector(map(float, p)) for p in net]
        found, _, faces, *_ = delaunay_2d_cdt(everything, edges, [], 0, 1e-5, False)
        q = np.array([tuple(p) for p in found])
        tri = np.array([f for f in faces if len(f) == 3])
        c = q[tri].mean(1)
        keep = signed(c, rim) < 0
        for h in holes:
            keep &= signed(c, h) > 0
        for poly in lids:
            keep &= signed(c, poly) > -s.hidden
        tri, c = tri[keep], c[keep]

        used = np.unique(tri)
        az = np.zeros((len(q), 2))
        az[used] = self.bent(q[used], s.mid)
        lift = np.zeros(len(q))
        lift[used] = self.lift(i, az[used])
        inward = -signed(q, own)
        dents = np.array([s.dent * noise.noise(Vector((p[0] / 6.5 + s.seed * 1.7, p[1] / 6.5 + s.seed, 0.4))) * 2 for p in q]) * smooth((inward - 1.2) / 2.5)
        dents = dents * smooth(1 - (lift - s.low) / 0.3) + self._press(s, q)

        bm = bmesh.new()
        layer = bm.loops.layers.float_vector.new("uv_own")
        ct, st = math.cos(math.radians(s.turn)), math.sin(math.radians(s.turn))
        rng = random.Random(s.seed * 7 + i)
        du, dv = rng.random(), rng.random()
        tone = self._tones(i, q, own, holes, lids)
        tops, lows, where = {}, {}, {}
        for k in used:
            a, z = az[k]
            p = self.on.at(z, a, float(lift[k] + s.thick + dents[k]))
            TONES[spot(p)] = tuple(tone[k])
            tops[k] = bm.verts.new(B(p))
            where[k] = ((q[k][0] * ct + q[k][1] * st) / s.tile + du, (q[k][1] * ct - q[k][0] * st) / s.tile + dv)
            if s.inside is not None and (s.within is None or z > s.within - 2 * step):
                lows[k] = bm.verts.new(B(self.on.at(z, a, float(lift[k] + dents[k]))))
        count = {}
        flip = None
        for t in tri:
            t = list(t)
            if flip is None:
                a, z = az[t[0]]
                n = (tops[t[1]].co - tops[t[0]].co).cross(tops[t[2]].co - tops[t[0]].co)
                flip = n.dot(B(self.on.normal(z, a))) < 0
            if flip:
                t.reverse()
            f = bm.faces.new([tops[k] for k in t])
            f.smooth, f.material_index = True, 0
            for loop, k in zip(f.loops, t):
                loop[layer] = Vector((*where[k], 1.0))
            if all(k in lows for k in t):
                f = bm.faces.new([lows[k] for k in reversed(t)])
                f.smooth, f.material_index = True, 1
                for loop, k in zip(f.loops, reversed(t)):
                    loop[layer] = Vector((*where[k], 1.0))
            for k in range(3):
                e = (t[k], t[(k + 1) % 3])
                count[tuple(sorted(e))] = None if tuple(sorted(e)) in count else e
        # The rim: a narrow bevel and the sheet's thickness, or its folded edge, where its own edge is.
        on_rim = np.abs(signed(q, rim)) < 2e-3
        deep = np.zeros(len(q))
        if s.skirt:
            deep[used] = lift[used] - self.lift(i, az[used], False) + 0.12
        outs = {}

        def outer(k):
            if k not in outs:
                a, b = own, np.roll(own, -1, axis=0)
                e = b - a
                t = np.clip(((q[k] - a) * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
                near = a + e * t[:, None]
                n = near[np.argmin(((near - q[k]) ** 2).sum(1))]
                angle, z = self.bent([n], s.mid)[0]
                pts = [self.on.at(z, angle, float(lift[k] + h)) for h in (s.thick - edge, -deep[k])]
                for p in pts:
                    TONES[spot(p)] = tuple(tone[k])
                outs[k] = [bm.verts.new(B(p)) for p in pts]
            return outs[k]
        for e in count.values():
            if e is None or not (on_rim[e[0]] and on_rim[e[1]]):
                continue
            a, b = e
            (a1, a0), (b1, b0) = outer(a), outer(b)
            for quad in ((tops[b], tops[a], a1, b1), (b1, a1, a0, b0)):
                if len({v.index if v.index >= 0 else id(v) for v in quad}) < 4:
                    continue
                f = bm.faces.new(quad)
                f.smooth = False
                for x in f.edges:
                    x.smooth = False
                for loop in f.loops:
                    loop[layer] = Vector((0, 0, 0))
        ob = mesh_object(s.name, bm, s.mat)
        ob.data.materials.append(s.inside or s.mat)
        me = ob.data
        shift, delta = me.attributes.new("uv_shift", "FLOAT2", "FACE"), me.attributes.new("shade_delta", "FLOAT", "FACE")
        shift.data.foreach_set("vector", [0.0] * (2 * len(me.polygons)))
        delta.data.foreach_set("value", [s.shade - 1.0 if f.material_index != 1 else 0.0 for f in me.polygons])
        return ob, self._holds(i, own, holes, [self._plan(i, k) for k in above], spacing) if s.held else []

    def _tones(self, i, q, own, holes, lids):
        """Rust along its own edge, at the foot of the sheet that lies on it and beside the irons; the rest a little uneven."""
        s = self.sheets[i]
        rust = 0.8 * smooth(1 - np.maximum(-signed(q, own), 0) / 1.1)
        for poly in lids:
            rust = np.maximum(rust, smooth(1 - np.maximum(signed(q, poly), 0) / 1.3))
        for h in holes:
            rust = np.maximum(rust, 0.7 * smooth(1 - np.maximum(signed(q, h) - 1.0, 0) / 1.2))
        k = np.array([0.5 + 0.75 * noise.noise(Vector((p[0] * 0.33 + s.seed * 3.1, p[1] * 0.33, 1.9))) for p in q])
        wide = np.array([noise.noise(Vector((p[0] / 9 + s.seed, p[1] / 9, 5.5))) for p in q])
        rust = (rust * np.clip(0.30 + 0.85 * k, 0.15, 1))[:, None]
        return (1 - rust + RUST * rust) * (1 + 0.10 * wide)[:, None]

    def _holds(self, i, own, holes, lids, spacing):
        """Where its rivets sit: along its edge, but not where another sheet or an iron covers that."""
        s = self.sheets[i]
        line = along_(own - sideways(own) * 0.62, 0.3)
        ok = np.ones(len(line), bool)
        for h in holes:
            ok &= signed(line, h) > 1.6
        for poly in lids:
            ok &= signed(line, poly) > 0.45
        out, last = [], None
        walked = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
        for p, w, good in zip(line, walked, ok):
            if good and (last is None or w - last >= spacing):
                out.append(p)
                last = w
        if not out:
            return []
        az = self.bent(out, s.mid)
        lift = self.lift(i, az) + s.thick
        return [(self.on.at(z, a, float(h)), self.on.normal(z, a)) for (a, z), h in zip(az, lift)]

    # Irons on it.

    def flat(self, name, way, mat, width, thick, jamb=0.0, closed=True, nails=None, spacing=2.9, shift=0.0, step=1.3, stiff=1, head=0.24, hoop=False,
             sink=0.25):
        """A flat iron along a way [(angle, z)] over the sheets: width across, thick; its inner edge (the side the way turns to) on the way, or
        shift further in. jamb: a second leg of that depth down through the opening the way goes round. stiff: over how many steps it evens
        out what lies under it. head: its nails' radius. hoop: the way goes round the body, not round an opening: the iron lies on its +z side.
        sink: how deep its edges reach into what it lies on, so that no light comes through under it, but not through the lowest sheet. Returns its
        parts."""
        way = np.asarray(way, float)
        if hoop and closed:     # the last stretch goes on round, not back
            way = np.concatenate([way, way[:1] + np.array((math.copysign(360, way[1][0] - way[0][0]), 0))])
        az = along_(way * np.array((0.2, 1.0)), step, closed and not hoop) / np.array((0.2, 1.0))
        if hoop and closed:
            az = az[:-1]
        n = len(az)
        p0, nor = [Vector(self.on.at(z, a)) for a, z in az], [self.on.normal(z, a) for a, z in az]
        across = []
        middle = sum(p0, Vector()) / n
        for i in range(n):
            a, b = p0[(i - 1) % n] if closed or i else p0[i], p0[(i + 1) % n] if closed or i < n - 1 else p0[i]
            across.append((b - a).normalized().cross(nor[i]).normalized())
        if not hoop and sum(c.dot(middle - p) for c, p in zip(across, p0)) < 0:
            across = [-c for c in across]
        base = np.maximum.reduce([self.top(self.nearest([p - c * (width * e - shift) for p, c in zip(p0, across)], az)) for e in (0.1, 0.5, 0.95)])
        for _ in range(stiff):
            padded = np.concatenate([base[-1:], base, base[:1]]) if closed else np.concatenate([base[:1], base, base[-1:]])
            base = np.maximum(base, (padded[:-2] + padded[2:]) / 2)
        base = base + 0.03
        if jamb:
            profile = [(-width, -sink), (-width, thick), (shift + thick * 0.85, thick), (shift + thick * 0.85, -jamb), (shift, -jamb), (shift, -sink)]
        else:
            profile = [(-width + shift, -sink), (-width + shift, thick), (shift, thick), (shift, -sink)]
        rows = [[] for _ in profile]
        for i in range(n):
            a = (p0[i] - p0[i - 1]).normalized() if closed or i else None
            b = (p0[(i + 1) % n] - p0[i]).normalized() if closed or i < n - 1 else None
            wide = 1.0 if a is None or b is None else 1 / max(0.6, math.cos(0.5 * a.angle(b, 0.0)))
            for r, (x, y) in zip(rows, profile):
                up = max(base[i] - sink, min(base[i] - 0.25, self.low + 0.1)) if y == -sink else base[i] + y
                r.append(tuple(p0[i] + across[i] * (x * wide) + nor[i] * float(up)))
        parts = [band(name, rows, nor, mat, closed)]
        if nails is not None:
            walked = np.concatenate([[0], np.cumsum([(p0[(i + 1) % n] - p0[i]).length for i in range(n if closed else n - 1)])])
            count = max(2, round(walked[-1] / spacing))
            heads = []
            for k in range(count if closed else count + 1):
                w = walked[-1] * ((k + 0.5) / count if closed else 0.02 + 0.96 * k / count)
                i = min(int(np.searchsorted(walked, w, "right")) - 1, len(walked) - 2)
                t = (w - walked[i]) / max(1e-6, walked[i + 1] - walked[i])
                j = (i + 1) % n
                p = p0[i].lerp(p0[j], t) + across[i].lerp(across[j], t) * (shift - width * 0.5 if not jamb else -width * 0.5)
                nn = nor[i].lerp(nor[j], t).normalized()
                heads.append((tuple(p + nn * (thick + base[i] + (base[j] - base[i]) * t)), nn))
            parts.append(rivets(f"{name}_nails", heads, nails, head, 0.55 * head, top=0.6 * (head >= BOLT)))
        return parts

    def nearest(self, points, guess):
        """The places (angle, z) under game points, each near its guess."""
        out = []
        for p, (a, z) in zip(points, guess):
            p = Vector(p)
            for _ in range(4):
                q = Vector(self.on.at(z, a))
                da, dz = Vector(self.on.at(z, a + 1)) - q, Vector(self.on.at(min(z + 0.2, self.on.z1), a)) - Vector(self.on.at(max(z - 0.2, self.on.z0), a))
                d = p - q
                dz = dz / 0.4
                m = np.array([[da.dot(da), da.dot(dz)], [da.dot(dz), dz.dot(dz)]])
                try:
                    x = np.linalg.solve(m + np.eye(2) * 1e-6, np.array([d.dot(da), d.dot(dz)]))
                except np.linalg.LinAlgError:
                    break
                a, z = a + float(np.clip(x[0], -15, 15)), min(max(z + float(np.clip(x[1], -3, 3)), self.on.z0), self.on.z1)
            out.append((a, z))
        return np.array(out)


def rivets(name, spots, mat, radius=0.21, height=0.13, sides=5, top=0.0):
    """Heads at [(game point, game normal)] as one part, without the undersides nobody sees: a point over a ring, which its shading rounds, or with a
    flat top of the share top of their radius (bolts; six sides and a top near 1: nuts)."""
    bm = bmesh.new()
    for p, n in spots:
        u, v, w = _frame(n)
        ring = [(u * math.cos(math.tau * k / sides) - v * math.sin(math.tau * k / sides)) * radius for k in range(sides)]
        low = [bm.verts.new(B(Vector(p) - w * 0.03 + r)) for r in ring]
        high = [bm.verts.new(B(Vector(p) + w * height + r * top)) for r in (ring if top else ring[:1])]
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((low[k], low[j], high[j], high[k]) if top else (low[k], low[j], high[0])).smooth = True
        if top:
            bm.faces.new(high).smooth = True
    return mesh_object(name, bm, mat)


def band(name, rows, outs, mat, closed=False):
    """Rows of game points swept side by side into one skin: a flat iron without the face that lies on something. outs: the way it looks at each
    point of a row; its ends closed unless it is."""
    tile = mat["tile"]
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    n = len(rows[0])
    verts = [[bm.verts.new(B(p)) for p in row] for row in rows]
    p = [[Vector(q) for q in row] for row in rows]
    along = [0.0]
    for i in range(1, n + 1):
        along.append(along[-1] + (p[0][i % n] - p[0][i - 1]).length)
    across = [0.0]
    for a, b in zip(p, p[1:]):
        across.append(across[-1] + (b[0] - a[0]).length)
    # Which way round its faces look out: by the outermost of them.
    out = Vector(outs[0])
    a, b = max(zip(p, p[1:]), key=lambda two: (two[0][0] + two[1][0]).dot(out))
    turned = (a[1] - a[0]).cross(b[0] - a[0]).dot(out) < 0
    faces = []
    for j in range(len(rows) - 1):
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            faces.append(([verts[j][i], verts[j][k], verts[j + 1][k], verts[j + 1][i]],
                          [(along[i], across[j]), (along[i + 1], across[j]), (along[i + 1], across[j + 1]), (along[i], across[j + 1])]))
    if not closed:
        faces += [([row[0] for row in verts], None), ([row[-1] for row in reversed(verts)], None)]
    for corners, uv in faces:
        if turned:
            corners, uv = corners[::-1], uv and uv[::-1]
        f = bm.faces.new(corners)
        for loop, w in zip(f.loops, uv or [None] * len(corners)):
            loop[layer] = Vector((w[0] / tile, w[1] / tile, 1.0)) if w else Vector((0, 0, 0))
    return mesh_object(name, bm, mat)


# --- bars ---------------------------------------------------------------------------------------------------------------------------------------

def curve(points, n=6):
    """A smooth way through game points, n steps between two of them."""
    p = [np.asarray(q, float) for q in points]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                                    + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3)))
    return out + [tuple(p[-2])]


def thinned(points, by=0.05):
    """The numbers of those of a way's points that are enough: straight from one to the next it stays within by of the others."""
    p = [Vector(q) for q in points]
    some, j = [0], 0
    while j < len(p) - 1:
        i = j
        j += 1
        while j + 1 < len(p) and all((p[k] - p[i]).cross((p[j + 1] - p[i]).normalized()).length < by for k in range(i + 1, j + 1)):
            j += 1
        some.append(j)
    return some


def taper(name, a, b, r0, r1, mat, sides=6):
    """A bar thinner toward its end, its end cut slanting."""
    a, b = Vector(a), Vector(b)
    w = (b - a).normalized()
    u = w.cross(Vector((0.3, 0.9, 0.2))).normalized()
    v = w.cross(u)
    pts = [tuple(a + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r0) for k in range(sides)]
    pts += [tuple(b + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r1 + w * (0.8 * r1 * math.cos(math.tau * k / sides))) for k in range(sides)]
    return hull(name, pts, mat, 0)


def rod(name, a, b, r, mat, sides=8):
    """A round bar from a to b, its ends chamfered."""
    a, b = Vector(a), Vector(b)
    n = (b - a).length
    return revolve(name, tuple(a), tuple((b - a) / n), [(0, r * 0.8), (0.15, r), (n - 0.15, r), (n, r * 0.8)], mat, sides)


# --- any part ---------------------------------------------------------------------------------------------------------------------------------------

def lean(ob):
    """One chamfer an edge: a second is lost at this size."""
    for mod in ob.modifiers:
        if mod.type == "BEVEL":
            mod.segments = 1


def grain(ob, way):
    """A timber's boards along way: the projection lays them across whatever lies along z."""
    lean(ob)
    way, tile = np.array(way) / np.linalg.norm(way), ob.data.materials[0]["tile"]

    def rule(p, n):
        across = np.cross(way, n)
        k = np.linalg.norm(across)
        return None if k < 0.5 else (float(across @ p) / k / tile, float(way @ p) / tile)

    return own_uvs(ob, rule)
