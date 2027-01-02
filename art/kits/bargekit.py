"""The standard parts of the barge yard: the shipwrights who still know how the old river barges were made, on land, on the water and in the air. Whatever they
build is a BARGE: a riveted tub of brown iron plate with round corners, flat below and raked up at its ends. The sign it is known by: THE ROUND-CORNERED TUB,
THE RUBBING STRAKE with its one bright worn line, THE BULWARK LEANING OUT under a FAT ROLLED RIM, and THE TWIN POLES out of a plated pyramid.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, wears, bakes and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
    from common.blendkit import reset, write_tiled_materials
    from kits.bargekit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("brown", "blue")                                       # the hull's iron and the houses' old paint
    plan = Plan(13, -30, 30, stern=6, bow=11, nip=(0.92, 0.86))          # seen from above: half width, stern, bow, the corners' radii, how far the ends narrow
    tub = Tub(plan, keel=-6, deck=1.0, rim=6.0, sheer=(1.0, 2.5))        # the heights of its bottom, its deck and its rim; how much the ends rise
    parts = tub.build("hull", m, wells=[(-7, 7, 2, 18, -4)], gaps=[("left", -14, -7)])      # an open hold, a gap in the bulwark to step in
    parts += house("house", m, -8, 8, -24, -10, 1.0, doors=[("front", 2, 7)])                # the wheelhouse over the seats' points (y 1.0)
    parts += seat("driver", m, (-3, 1, -19)) + helm("helm", m, (-3, 1, -19), -10.9)
    parts += twins("mast", m, (0, 1, 23), height=26, foot=(8, 5, 7), yard=11, lamp="+z", stays=[tub.rail(-2, 1), tub.rail(-2, -1)])
    parts += stack("stack", m, (6, 1, -27), 21, 1.2, "-z") + bitts("bitts", m, (9, 1, 12)) + fender("fender", m, tub.side(6, -1), 2.0, tub.rail(6))
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)           # used + used2 + ... when there are several meshes

On wheels the tub hangs over them: shelf() is the flat guard on brackets along its side, beam() its axles. In the air it is the same tub, lighter, under a
rotor or a bag. A shape the kit lacks is made in its manner with Mould and _skin, whose rows show the barges' sheet as their own hulls do.
"""
import functools
import math

from common.blendkit import tiled_material as T
from kits import platekit
from kits.mouldkit import *  # noqa: F401,F403
from kits.mouldkit import _axes, _bent, _dir, _mix, _mul, _sweep  # noqa: F401
from kits.platekit import *  # noqa: F401,F403
from kits.platekit import _off, _weather  # noqa: F401


# --- the pattern's measures -----------------------------------------------------------------------------------------------------------------
PITCH = 8.0                             # a panel's width
PLATE = 0.55                            # a shell's plate


# --- people's places ------------------------------------------------------------------------------------------------------------------------

def crate(name, m, lo, hi, mat=None):
    """The tool chest: a riveted box with a rolled lid and two clasps."""
    lo, hi, x, mat = V(lo), V(hi), Mould(name), mat or m["house"]
    c, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
    f = Frame((c.x, lo.y, c.z), "+y", "+z")
    x.rect(f, w, d, [(0, -0.1), (h * 0.7, 0), (h * 0.7, 0.2), (h * 0.9, 0.2), (h, -0.2)], mat, min(w, d) * 0.16, 1, tones=[0.8, 1.0, 1.2, 1.15, 1.1], caps_tone=(1, 0.95))
    for u in (-0.28, 0.28):
        x.box(Frame((c.x + u * w, lo.y + h * 0.68, hi.z + 0.1), "+z"), 0.9, 1.5, 0.35, m["iron"], 0.1)
    return [x.done()]


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

# The barges' sheet (Barge01) has bands across it: from which row to which (shares of the image from its top) a part is covered with.
PLATES, STRAKE, STREAKS, ROUGH = (0.645, 0.985), (0.576, 0.612), (0.448, 0.566), (0.006, 0.058)
SHARE = PLATES[1] - PLATES[0]


class Plan:
    """An outline seen from above with round corners. half: the half width; z0, z1: the stern and the bow; stern, bow: the corners' radii (as large as the half
    width: a round end); nip: what share of the half width is left at the stern and at the bow; x: its middle."""

    def __init__(self, half, z0, z1, stern=4.0, bow=6.0, nip=(1.0, 1.0), x=0.0, step=4.0):
        self.h, self.z0, self.z1, self.nip, self.x, self.step = half, z0, z1, nip, x, step
        self.rs, self.rb = min(stern, half * nip[0], (z1 - z0) / 2), min(bow, half * nip[1], (z1 - z0) / 2)

    def _wide(self, z):
        l, t = self.z1 - self.z0, 1.0
        for end, share, reach in ((self.z0 + l * 0.42 - z, self.nip[0], 0.42), (z - self.z1 + l * 0.48, self.nip[1], 0.48)):
            s = min(1.0, max(0.0, end / (l * reach)))
            t *= 1 - (1 - share) * s * s * (3 - 2 * s) if share != 1 else 1
        return self.h * t

    def half(self, z, inset=0.0):
        """The half width at z, inset units inside the edge."""
        h = self._wide(z) - inset
        for r, d in ((self.rs, self.z0 + self.rs - z), (self.rb, z - self.z1 + self.rb)):
            if d > 0:
                q = max(0.05, r - inset)
                h -= q - math.sqrt(max(0.0, q * q - min(d, q) ** 2))
        return max(0.0, h)

    def points(self, must=()):
        """The outline [(x, z, normal's x, normal's z)] from the stern's middle by the left side (+x), the bow and the right side back; must: [(side, at)] with side
        "left", "right" (at a z), "front", "back" (at an x from its middle): points it has to have, always on both sides."""
        zs, back, front = {abs(a) if s in ("front", "back") else a for s, a in must if s in ("left", "right")}, {abs(a) for s, a in must if s == "back"}, {abs(a) for s, a in must if s == "front"}
        rs, rb, n = self.rs, self.rb, 5 if max(self.rs, self.rb) < 5 else 7
        port = []

        def run(a, b, extra):
            k = max(1, math.ceil(abs(b - a) / self.step))
            pts = [a + (b - a) * i / k for i in range(k + 1)]
            for e in extra:
                if min(a, b) + 0.2 < e < max(a, b) - 0.2:
                    pts = [p for p in pts if abs(p - e) > 0.6 or p in (a, b)] + [e]
            return sorted(set(pts), reverse=b < a)
        port += [(x, self.z0) for x in run(0.0, max(0.0, self._wide(self.z0) - rs), back)]
        port += [(self.half(self.z0 + rs - rs * math.cos(math.pi / 2 * i / n)), self.z0 + rs - rs * math.cos(math.pi / 2 * i / n)) for i in range(1, n)]
        port += [(self.half(z), z) for z in run(self.z0 + rs, self.z1 - rb, zs)]
        port += [(self.half(self.z1 - rb + rb * math.sin(math.pi / 2 * i / n)), self.z1 - rb + rb * math.sin(math.pi / 2 * i / n)) for i in range(1, n)]
        port += [(x, self.z1) for x in run(max(0.0, self._wide(self.z1) - rb), 0.0, front)]
        pts = [p for i, p in enumerate(port) if i == 0 or math.dist(p, port[i - 1]) > 0.06]
        ring = pts + [(-x, z) for x, z in pts[-2:0:-1]]
        out = []
        for i, (x, z) in enumerate(ring):
            (xa, za), (xb, zb) = ring[i - 1], ring[(i + 1) % len(ring)]
            l = math.hypot(xb - xa, zb - za) or 1.0
            out.append((x + self.x, z, (zb - za) / l, -(xb - xa) / l))
        return out


def _run(pts):
    out = [0.0]
    for i in range(len(pts)):
        out.append(out[-1] + math.dist(pts[i][:2], pts[(i + 1) % len(pts)][:2]))
    return out


def _skin(x, pts, profile, tile, shade=1.0, skip=None):
    """A skin round an outline (Plan.points): profile [(out, y, tone, band of the span that follows or None, its material)], out and y numbers or functions of z, going
    up outside, over and down inside; skip(step, i): True leaves out that span between two points."""
    n, run = len(pts), _run(pts)
    val = lambda q, z: q(z) if callable(q) else q
    rings = [[V((px + nx * val(o, pz), val(y, pz), pz + nz * val(o, pz))) for px, pz, nx, nz in pts] for o, y, *_ in profile]
    x.new()
    x.shift = (RNG.random(), 0.0)
    for j in range(len(profile) - 1):
        band, mat, t0, t1 = profile[j][3], profile[j][4], _mul(profile[j][2], shade), _mul(profile[j + 1][2], shade)
        for i in range(n):
            if skip and skip(j, i):
                continue
            k = (i + 1) % n
            uv = None if band is None else [(run[i] / tile, band[0]), (run[i] / tile, band[1]), (run[i + 1] / tile, band[1]), (run[i + 1] / tile, band[0])]
            x.face([rings[j][i], rings[j + 1][i], rings[j + 1][k], rings[j][k]], mat, uv, [t0, t1, t1, t0])
    return rings


def _facet(x, a, b, c, d, mat, tile, band=PLATES, tones=(0.92, 1.05), u=None):
    """A quad of the barges' sheet: a, b its lower left and right corner seen from outside, c, d above b and a."""
    a, b, c, d = (V(p) for p in (a, b, c, d))
    keep, x.shift = x.shift, (RNG.random() if u is None else u, 0.0)
    w, e = (b - a).length / tile, ((d - a).dot((b - a).normalized())) / tile
    w2 = ((c - a).dot((b - a).normalized())) / tile
    x.face([a, b, c, d], mat, [(0, band[1]), (w, band[1]), (w2, band[0]), (e, band[0])], [tones[0], tones[0], tones[1], tones[1]])
    x.shift = keep


def _in(gap, p, q):
    """Whether the span between two outline points lies in a gap (side, from, to)."""
    side, a, b = gap
    mx, mz, nx, nz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2, (p[3] + q[3]) / 2
    if side in ("left", "right"):
        return nx * (1 if side == "left" else -1) > 0.6 and min(a, b) < mz < max(a, b)
    return nz * (1 if side == "front" else -1) > 0.6 and min(a, b) < mx < max(a, b)


def _musts(gaps, x=0.0):
    return [(s, q - (x if s in ("front", "back") else 0)) for s, a, b in gaps for q in (a, b)]


class Tub:
    """The barge's hull. keel, deck, rim: the heights of its flat bottom, its deck (or an open boat's floor) and its rim; belt: of the rubbing strake (default the
    deck's; an open boat with a low floor needs its own); lean: how far the bulwark leans out; chine: the bottom's round edge; rake: at the stern and at the bow
    (share of the length over which the bottom rises, share of the side's height it rises); sheer: how much strake and rim rise towards the stern and the bow;
    size: how thick rim and strake are (1 on a hull 14 high)."""

    def __init__(self, plan, keel, deck, rim, belt=None, lean=0.9, chine=None, rake=((0.24, 0.45), (0.3, 0.75)), sheer=(0.0, 0.0), size=None):
        self.plan, self.keel, self.deck, self.rim, self.belt, self.lean, self.rake, self.sheer = plan, keel, deck, rim, deck if belt is None else belt, lean, rake, sheer
        self.k = size or min(1.35, max(0.72, (rim - keel) / 14))
        self.tile = max(16.0, (self.belt - keel) / SHARE)
        self.chine = min(chine if chine is not None else (self.belt - keel) * 0.32, plan.rs * 0.85, plan.rb * 0.85)
        self.thick = 0.35 + 0.3 * self.k

    def _ends(self, z, stern, bow, power):
        l = self.plan.z1 - self.plan.z0
        s, b = max(0.0, self.plan.z0 + l * stern[0] - z) / (l * stern[0]), max(0.0, z - self.plan.z1 + l * bow[0]) / (l * bow[0])
        return stern[1] * min(1.0, s) ** power + bow[1] * min(1.0, b) ** power

    def low(self, z):
        """The bottom's height at z."""
        return self.keel + (self.belt - self.keel) * self._ends(z, *self.rake, 1.35)

    def up(self, z):
        return self._ends(z, (0.36, self.sheer[0]), (0.42, self.sheer[1]), 1.6)

    def top(self, z):
        """The rim's height at z."""
        return self.rim + self.up(z)

    def side(self, z, y, side=1, lift=0.0):
        """The Frame on its skin at z and height y, on the +x side (1) or the -x side (-1): for fenders, patches, lamps, steps, ports."""
        belt, h = self.belt + self.up(z), self.plan.half(z)
        q = self.lean * min(1.0, max(0.0, (y - belt) / max(0.1, self.top(z) - belt)))
        e = (self.plan.half(z + 0.5) - self.plan.half(z - 0.5))
        n = V((side, 0, -e)).normalized()
        return Frame(V((self.plan.x + side * h, y, z)) + n * (q + lift), n)

    def rail(self, z, side=1):
        """The point on the rim's middle at z: for stays, ropes, a lamp's foot, a gun's rest."""
        return V((self.plan.x + side * (self.plan.half(z) + self.lean), self.top(z), z))

    def inner(self, z, y=None):
        """The half width free inside at the deck."""
        return max(0.0, self.plan.half(z) - self.thick - 0.1)

    def build(self, name, m, wells=(), gaps=(), decks=(), mat=None, posts=True, floor=None, patches=0):
        """wells: open holds [(x0, x1, z0, z1, floor's height)] with a coaming; gaps: openings in the bulwark [(side, from, to)], side "left", "right" (from z to z),
        "front", "back" (from x to x), a post at each edge; decks: raised decks [(z0, z1, y)] over the main one, each with its bulkhead; floor: the deck's
        material (default m["panel"]); patches: plates riveted on its sides."""
        x, mat, k, plan, t = Mould(name), mat or m["hull"], self.k, self.plan, self.thick
        pts = plan.points(_musts(gaps, plan.x))
        run = _run(pts)
        c, lean, rh, rw, so, hb = self.chine, self.lean, 1.0 * k, 2.0 * k, 0.62 * k, 1.35 * k
        belt = lambda z: self.belt + self.up(z)
        row = lambda s: PLATES[1] - SHARE * s
        rise = lambda s: (lambda z: self.low(z) + (belt(z) - hb - self.low(z)) * s)
        a, b = min(0.3, c / max(1.0, self.belt - self.keel) * 0.35), min(0.55, c / max(1.0, self.belt - self.keel))
        trim = m["trim"]
        bare = self.rim - self.belt < 1.6 * k               # no bulwark: the rim sits on the strake
        prof = [(-c, self.low, 0.8, (row(0), row(a)), mat), (-c * 0.32, rise(a), 0.88, (row(a), row(b)), mat), (0.0, rise(b), 0.98, (row(b), row(1)), mat),
                (0.0, lambda z: belt(z) - hb, 0.92, (STRAKE[1], STRAKE[1] - 0.008), mat), (so, lambda z: belt(z) - hb * 0.72, 1.12, (STRAKE[1] - 0.008, STRAKE[0] + 0.004), mat),
                (so, lambda z: belt(z) - hb * 0.08, 1.4, (STRAKE[0] + 0.004, STRAKE[0]), mat), (0.0, lambda z: belt(z) + 0.05, 0.9, (STREAKS[1], STREAKS[0]), mat)]
        wall = len(prof) - 1
        if bare:
            prof[-1] = (lean * 0.4, lambda z: belt(z) + 0.05, 0.8, ROUGH[::-1], mat)
        prof += [(lean, lambda z: self.top(z) - rh, 0.95, (ROUGH[1], 0.05), mat), (lean + rw * 0.4, lambda z: self.top(z) - rh * 0.96, 1.0, (0.05, 0.042), mat),
                 (lean + rw * 0.5, lambda z: self.top(z) - rh * 0.4, 1.2, (0.042, 0.034), mat), (lean + rw * 0.33, self.top, 1.45, (0.034, 0.018), mat),
                 (lean - rw * 0.36, self.top, 1.4, (0.018, 0.012), mat), (lean - rw * 0.5, lambda z: self.top(z) - rh * 0.4, 1.1, (0.012, 0.006), mat),
                 (lean - max(t, rw * 0.42), lambda z: self.top(z) - rh * 0.96, 0.85, STREAKS, mat), (-t, self.deck - 0.05, 0.8, None, mat)]
        shut = lambda i: any(_in(g, pts[i], pts[(i + 1) % len(pts)]) for g in gaps)
        rings = _skin(x, pts, prof, self.tile, 1.0, (lambda j, i: j >= wall and shut(i)) if gaps else None)
        n = len(pts)
        for i in range(n):                                    # the sill of a gap
            if gaps and shut(i):
                e = (i + 1) % n
                x.face([rings[wall][i], rings[wall][e], rings[-1][e], rings[-1][i]], trim, None, 1.2, (0, 1, 0))
        x.new()
        x.shift = (RNG.random(), 0.0)
        for i in range(n // 2):                               # the bottom, its plates' seams across
            p, q, r, s = rings[0][i], rings[0][i + 1], rings[0][(n - i - 1) % n], rings[0][(n - i) % n]
            v = lambda o: PLATES[1] - SHARE * min(1.0, abs(o.x - plan.x) / max(1.0, plan.h))
            x.face([p, q, r, s], mat, [(o.z / self.tile, v(o)) for o in (p, q, r, s)], 0.72, (0, -1, 0))
        if posts:
            for g in gaps:
                for at in g[1:]:
                    i = min((i for i in range(n) if _near(g[0], pts[i])), key=lambda i: abs((pts[i][1] if g[0] in ("left", "right") else pts[i][0]) - at))
                    px, pz, nx, nz = pts[i]
                    y0, y1, w = self.deck - 0.2, self.top(pz) + 0.3 * k, 0.55 * k
                    q = lambda a, b, y, e: [V((px + nx * o - nz * u, y, pz + nz * o + nx * u)) for o, u in ((a + e, -w + e), (b - e, -w + e), (b - e, w - e), (a + e, w - e))]
                    lo, hi = (-t - 0.1, so * 0.8), (lean - rw * 0.56, lean + rw * 0.56)
                    x.loft([q(*lo, y0, 0), q(*lo, belt(pz), 0), q(*hi, self.top(pz) - rh, 0), q(*hi, y1 - 0.15, 0), q(*hi, y1, 0.15)], trim, tones=[0.8, 1.0, 1.05, 1.2, 1.3])
        parts = [x.done()]
        parts += deck(f"{name}_deck", m, self, self.deck, plan.z0, plan.z1, wells, floor)
        for i, (z0, z1, y) in enumerate(decks):
            parts += deck(f"{name}_deck{i}", m, self, y, max(z0, plan.z0), min(z1, plan.z1), [w for w in wells if z0 <= w[2] and w[3] <= z1], floor, bulkheads=(z0 > plan.z0 + 0.5, z1 < plan.z1 - 0.5))
        for i in range(patches):
            s, z = (-1, 1)[i % 2], plan.z0 + (plan.z1 - plan.z0) * (0.22 + 0.56 * RNG.random())
            y = self.low(z) + (self.belt - self.low(z)) * RNG.uniform(0.42, 0.58)
            parts += patch(f"{name}_patch{i}", m, self.side(z, y, s), RNG.uniform(4.0, 7.0) * k, (self.belt - self.low(z)) * 0.42)
        return parts


def _near(side, p):
    return {"left": p[2] > 0.6, "right": p[2] < -0.6, "front": p[3] > 0.6, "back": p[3] < -0.6}[side]


def deck(name, m, tub, y, z0, z1, wells=(), mat=None, bulkheads=(False, False)):
    """A deck in a tub (or in a Plan) from z0 to z1 with its top at y: the barges' great square plates; wells: holes with a coaming round them and walls down to their
    floor [(x0, x1, z0, z1, floor)]; bulkheads: plate below its stern's and its bow's edge down to the tub's own deck."""
    plan, inset, foot = (tub.plan, tub.thick - 0.1, tub.deck) if isinstance(tub, Tub) else (tub, 0.05, y - 1.0)
    x, mat = Mould(name), mat or m["panel"]
    zs = {z0 + 0.02, z1 - 0.02} | {p[1] for p in plan.points() if z0 < p[1] < z1} | {q for w in wells for q in w[2:4] if z0 < q < z1}
    zs = sorted(zs)
    zs = [z for i, z in enumerate(zs) if i == 0 or z - zs[i - 1] > 0.03]
    wide = lambda z: plan.half(z, inset)
    lean = lambda z: wide(z)
    x.new()
    for a, b in zip(zs, zs[1:]):
        mid, holes = (a + b) / 2, []
        for w in wells:
            if w[2] - 0.05 < mid < w[3] + 0.05:
                holes.append((w[0], w[1]))
        cuts = [None] + [q for h in sorted(holes) for q in h] + [None]
        for i in range(0, len(cuts), 2):
            l0, l1 = (plan.x - lean(a), plan.x - lean(b)) if cuts[i] is None else (cuts[i], cuts[i])
            r0, r1 = (plan.x + lean(a), plan.x + lean(b)) if cuts[i + 1] is None else (cuts[i + 1], cuts[i + 1])
            if r0 - l0 > 0.02 or r1 - l1 > 0.02:
                x.face([(l0, y, a), (r0, y, a), (r1, y, b), (l1, y, b)], mat, None, 1.0, (0, 1, 0))
    for x0, x1, za, zb, floor in wells:
        for p, q, out in (((x0, za), (x1, za), (0, 0, 1)), ((x0, zb), (x1, zb), (0, 0, -1)), ((x0, za), (x0, zb), (1, 0, 0)), ((x1, za), (x1, zb), (-1, 0, 0))):
            x.new()
            x.shift = (RNG.random(), 0.0)
            w = math.dist(p, q) / max(16.0, (y - floor) / SHARE)
            x.face([(p[0], floor, p[1]), (q[0], floor, q[1]), (q[0], y + 0.1, q[1]), (p[0], y + 0.1, p[1])], m["hull"], [(0, PLATES[1]), (w, PLATES[1]), (w, PLATES[0]), (0, PLATES[0])], [0.6, 0.6, 0.85, 0.85], out)
        x.new().face([(x0, floor, za), (x1, floor, za), (x1, floor, zb), (x0, floor, zb)], m["deck"], None, 0.8, (0, 1, 0))
        coaming(None, m, x0, x1, za, zb, y, mould=x)
    for on_, z, out in ((bulkheads[0], z0, -1), (bulkheads[1], z1, 1)):
        if on_ and y - foot > 0.4:
            h = lean(z)
            l, r = ((plan.x - h, z), (plan.x + h, z)) if out < 0 else ((plan.x + h, z), (plan.x - h, z))
            _facet(x, (r[0], foot - 0.1, z), (l[0], foot - 0.1, z), (l[0], y, z), (r[0], y, z), m["hull"], max(18.0, (y - foot) / SHARE), PLATES, (0.75, 1.0))
            x.bar((plan.x - h, y - 0.35, z + out * 0.2), (plan.x + h, y - 0.35, z + out * 0.2), 0.7, 0.95, m["trim"], tones=[1.2, 1.2])
    return [x.done()]


def coaming(name, m, x0, x1, z0, z1, y, high=1.1, wide=0.9, mould=None):
    """The raised lip round a hatch or a well."""
    x = mould or Mould(name)
    for (ax, az), (bx, bz), up in (((x0 - wide, z0 - wide / 2), (x1 + wide, z0 - wide / 2), 0), ((x0 - wide, z1 + wide / 2), (x1 + wide, z1 + wide / 2), 0),
                                   ((x0 - wide / 2, z0), (x0 - wide / 2, z1), 1), ((x1 + wide / 2, z0), (x1 + wide / 2, z1), 1)):
        a, b = V((ax, y + high / 2 - 0.1, az)), V((bx, y + high / 2 - 0.1, bz))
        x.bar(a, b, wide, high - 0.06 * up, m["trim"], tones=[1.2, 1.25])
    return [] if mould else [x.done()]


def hatch(name, m, x0, x1, z0, z1, y, high=1.3, leaves=2, along="x"):
    """A closed hatch: the coaming and its lid of plated leaves, each with a bar to lift it."""
    x = Mould(name)
    coaming(None, m, x0, x1, z0, z1, y, high, 0.9, x)
    for i in range(leaves):
        a, b = i / leaves, (i + 1) / leaves
        lo, hi = ((x0 + (x1 - x0) * a, z0), (x0 + (x1 - x0) * b, z1)) if along == "x" else ((x0, z0 + (z1 - z0) * a), (x1, z0 + (z1 - z0) * b))
        f = Frame(((lo[0] + hi[0]) / 2, y - 0.1, (lo[1] + hi[1]) / 2), "+y")
        w, d = hi[0] - lo[0], hi[1] - lo[1]
        x.box(f, w - 0.14, d - 0.14, high - 0.05 - RNG.uniform(0, 0.12), m["panel"], 0.16, tone=_off(0.08))
        x.bar(f.p(-w * 0.18, 0, high + 0.35), f.p(w * 0.18, 0, high + 0.35), 0.34, 0.34, m["iron"], tones=[1.2, 1.2])
        for s in (-1, 1):
            x.bar(f.p(s * w * 0.17, 0, high - 0.2), f.p(s * w * 0.17, 0, high + 0.4), 0.3, 0.3, m["iron"], (0, 0, 1))
    return [x.done()]


def patch(name, m, frame, w=5.0, h=4.0):
    """A plate riveted over a hole."""
    x, tone = Mould(name), _off(0.1) * 1.12
    x.rect(frame, w, h, [(-0.1, 0), (0.2, 0), (0.3, -0.12)], m["patch"], 0.4, 1, tones=[0.8, tone, tone], caps_tone=(1, tone))
    for i in range(max(2, round(w / 1.3))):
        for s in (-1, 1):
            x.rivet(frame.p(-w / 2 + 0.5 + (w - 1.0) * i / (max(2, round(w / 1.3)) - 1), s * (h / 2 - 0.45), 0.28), frame.out, m["patch"], RIVET * 0.85, 1.25)
    return [x.done()]


# --- what stands on the deck ------------------------------------------------------------------------------------------------------------------

def casing(name, m, x0, x1, y0, y1, z0, z1, r=1.8, mat=None, top=None, skirt=0.5, crown=0.5):
    """A plated casing with round corners: over an engine, for a tank, a locker, a lookout's stand: plates below a strake and a crowned lid."""
    x, mat, plan = Mould(name), mat or m["house"], Plan((x1 - x0) / 2, z0, z1, r, r, x=(x0 + x1) / 2, step=5)
    pts, tile = plan.points(), max(16.0, (y1 - y0) / SHARE)
    own = mat["ogre_diffuse"].startswith("Barge01")
    rows = (lambda a, b: (PLATES[1] - SHARE * a, PLATES[1] - SHARE * b)) if own else (lambda a, b: None)
    e = min(0.9, r * 0.5)
    prof = [(skirt, y0, 0.75, rows(0, 0.08), mat), (0.0, y0 + 0.9, 0.95, rows(0.08, 1), mat), (0.0, y1 - 1.5, 1.0, STRAKE[::-1] if own else None, mat if own else m["trim"]), (0.32, y1 - 1.4, 1.1, STRAKE[::-1] if own else None, mat if own else m["trim"]),
            (0.32, y1 - 0.75, 1.25, STRAKE[::-1] if own else None, mat if own else m["trim"]), (0.0, y1 - 0.65, 0.95, ROUGH if own else None, mat), (-0.12, y1 - 0.2, 1.1, ROUGH if own else None, mat), (-e, y1, 1.2, None, top or m["trim"])]
    rings = _skin(x, pts, prof, tile, _off(0.05))
    c = V((plan.x, y1 + crown, (z0 + z1) / 2))
    x.new()
    for i in range(len(pts)):
        x.face([rings[-1][i], rings[-1][(i + 1) % len(pts)], c], top or m["trim"], None, [1.15, 1.15, 1.0], (0, 1, 0))
    return [x.done()]


def house(name, m, x0, x1, z0, z1, floor, sill=6.8, head=14.6, r=1.5, doors=(), shut=(), mat=None, over=1.4, posts=7.5, rails=False, base=None):
    """The wheelhouse: a low plated wall with round corners, an open band all round on thick posts, a flat roof that juts out. floor: the seats' points' height; sill,
    head: how far over it the open band begins and ends (seated eyes are at 13.4, standing ones at 17.5: then head 19); doors: gaps in the wall [(side, from,
    to)], side "left", "right" (from z to z), "front", "back" (from x to x); shut: sides plated up to the roof; posts: at most how far apart; rails: a rail on
    the roof; base: how far down its wall goes (default the floor)."""
    x, mat, plan = Mould(name), mat or m["house"], Plan((x1 - x0) / 2, z0, z1, r, r, x=(x0 + x1) / 2, step=3.0)
    pts = plan.points(_musts(doors, plan.x))
    n, y0, ys, yh, t = len(pts), floor - 0.15 if base is None else base, floor + sill, floor + head, 0.75
    own = mat["ogre_diffuse"].startswith("Barge01")
    tile = max(16.0, (ys - y0) / SHARE)
    band = (lambda a, b: (PLATES[1] - SHARE * a, PLATES[1] - SHARE * b)) if own else (lambda a, b: None)
    open_ = lambda i: any(_in(d, pts[i], pts[(i + 1) % n]) for d in doors)
    prof = [(0.25, y0, 0.8, band(0, 0.1), mat), (0.0, y0 + 0.7, 0.95, band(0.1, 1), mat), (0.0, ys - 1.15, 1.0, None, m["trim"]), (0.45, ys - 1.0, 1.1, None, m["trim"]), (0.45, ys - 0.2, 1.3, None, m["trim"]),
            (0.25, ys, 1.4, None, m["trim"]), (-t, ys, 1.2, None, m["trim"]), (-t, ys - 1.15, 0.9, None, mat), (-t, floor, 0.7, None, mat)]
    _skin(x, pts, prof, tile, 1.0, lambda j, i: open_(i))
    x.new().face([V((px - nx * (t - 0.05), floor + 0.01, pz - nz * (t - 0.05))) for px, pz, nx, nz in pts], m["deck"], None, 0.85, (0, 1, 0))
    if shut:
        full = lambda i: any(_near(s, pts[i]) and _near(s, pts[(i + 1) % n]) for s in shut) and not open_(i)
        _skin(x, pts, [(0.0, ys - 0.1, 1.0, None, mat), (0.0, yh + 0.2, 1.05, None, mat), (-t * 0.8, yh + 0.2, 0.9, None, mat), (-t * 0.8, ys - 0.1, 0.75, None, mat)], tile, 1.0, lambda j, i: not full(i))
    spots, last = [], None
    for i in range(n):                                        # a post in every round corner, at every door's edge, and between them
        corner = 0.35 < abs(pts[i][2]) < 0.94 and abs(abs(pts[i][2]) - abs(pts[i][3])) < 0.35
        edge = open_(i) != open_(i - 1)
        if (corner and not any(math.dist(pts[i][:2], pts[q][:2]) < 2.2 for q in spots)) or edge:
            spots.append(i)
    for a, b in zip(sorted(spots), sorted(spots)[1:] + [sorted(spots)[0] + n] if spots else []):
        run = [q % n for q in range(a, b + 1)]
        length = sum(math.dist(pts[p][:2], pts[q][:2]) for p, q in zip(run, run[1:]))
        k = math.ceil(length / posts) - 1
        if any(open_(q) for q in run[:-1]):
            continue
        at = 0.0
        want = [length * (j + 1) / (k + 1) for j in range(k)]
        for p, q in zip(run, run[1:]):
            d = math.dist(pts[p][:2], pts[q][:2])
            while want and at + d >= want[0]:
                spots.append(p if want[0] - at < d / 2 else q)
                want.pop(0)
            at += d
    for i in sorted(set(spots)):
        px, pz, nx, nz = pts[i]
        door = open_(i) or open_(i - 1)
        f = Frame((px - nx * 0.38, floor if door else ys - 0.1, pz - nz * 0.38), "+y", (nx, 0, nz))
        x.box(f, 0.95, 0.95, yh - f.at.y + 0.1, m["trim"], 0.0, (False, False), tone=1.05 * _off(0.06))
    _skin(x, pts, [(-t, yh + 1.0, 0.7, None, mat), (-t, yh, 0.75, None, m["trim"]), (0.12, yh, 1.0, None, m["trim"]), (0.12, yh + 1.0, 0.95, None, mat)], tile)
    y = yh + 0.95
    rings = _skin(x, pts, [(over - 0.7, y, 0.7, None, m["trim"]), (over, y + 0.08, 0.95, None, m["trim"]), (over, y + 0.62, 1.2, None, m["trim"]), (over - 0.22, y + 0.8, 1.2, None, m["roof"]), (-min(r, 2.0), y + 1.05, 1.0, None, m["roof"])], tile)
    x.new().face(rings[-1], m["roof"], None, 1.0, (0, 1, 0))
    x.new().face(rings[0], mat, None, 0.6, (0, -1, 0))
    parts = [x.done()]
    if rails:
        e = 0.3
        parts += rail(f"{name}_rail", m, [(x0 + e, y + 0.8, z0 + e), (x0 + e, y + 0.8, z1 - e), (x1 - e, y + 0.8, z1 - e), (x1 - e, y + 0.8, z0 + e)], 5.2)
    return parts


def twins(name, m, at, height=30.0, foot=(9.0, 5.0, 9.0), apart=None, r=0.62, yard=13.0, lamp_=None, stays=(), lamp=None, mat=None, splay=0.0):
    """The barges' mast: two poles side by side (across) out of a plated pyramid, a yard across them, thin stays to the given points (tub.rail). foot: the pyramid's
    width, depth and height; height: of the poles over at; yard: its length; lamp: "+z", "-z" or "both": a lamp under it; splay: how much closer the poles
    stand at their tops."""
    x, at, (w, d, h), mat = Mould(name), V(at), foot, mat or m["hull"]
    apart, tile = apart or w * 0.56, max(16.0, h / SHARE)
    lo = [at + V((a * w / 2, -0.1, b * d / 2)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    hi = [at + V((a * w * 0.2, h, b * d * 0.42)) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    x.new()
    for i in range(4):
        j = (i + 1) % 4
        _facet(x, lo[j], lo[i], hi[i], hi[j], mat, tile, PLATES, (0.85, 1.1))
    x.box(Frame(at + V((0, h - 0.25, 0)), "+y", "+z"), w * 0.4 + 0.9, d * 0.84 + 0.9, 0.85, m["trim"], 0.18, tone=1.2)
    x.rect(Frame(at + V((0, -0.05, 0)), "+y", "+z"), w + 1.2, d + 1.2, [(0, 0), (0.35, 0), (0.45, -0.15)], m["trim"], 0.3, 1, tones=[0.8, 1.1, 1.2])
    top = at.y + height
    for s in (-1, 1):
        a = V((at.x + s * apart / 2, at.y + max(0.0, h * (1 - (apart / 2 - w * 0.2) / (w * 0.3))) - 0.6, at.z))
        b = V((at.x + s * (apart / 2 - splay), top, at.z))
        x.turned(a, b - a, [(0, r * 1.25), ((b - a).length * 0.5, r * 1.05), ((b - a).length, r * 0.85)], m["trim"], 8, (False, True), tones=[0.95, 1.05, 1.1])
        x.turned(a + (b - a).normalized() * 0.7, b - a, [(0, r * 1.3), (0.1, r * 1.75), (1.1, r * 1.75), (1.2, r * 1.3)], m["trim"], 8, (False, False), tones=[0.9, 1.25, 1.25, 0.9])
        for i, p in enumerate(stays):
            p = V(p)
            if (p.x - at.x) * s >= -0.5 and not (abs(p.x - at.x) < 0.5 and s < 0):
                x.pipe([b - V((0, 0.9, 0)), p], 0.17, m["iron"], 4, caps=(False, False))
                x.turned(p + V((0, -0.1, 0)), "+y", [(0, 0.42), (0.35, 0.42), (0.5, 0.2)], m["iron"], 6)
    y = top - max(1.6, height * 0.06)
    if yard:
        x.pipe([V((at.x - yard / 2, y, at.z + r * 1.1)), V((at.x + yard / 2, y, at.z + r * 1.1))], r * 0.72, m["trim"], 7, tones=[1.05, 1.05])
    parts = [x.done()]
    for i, way in enumerate({"both": ("+z", "-z"), None: ()}.get(lamp, (lamp,))):
        z = at.z + (1.9 if way == "+z" else -1.3)
        parts += globals()["lamp"](f"{name}_lamp{i}", m, (at.x, y - 1.9, z), way, (at.x, y - 0.3, at.z + r))
    return parts


def stack(name, m, at, height=14.0, r=1.2, out="-z", band=True, mat=None):
    """A barge's funnel: an upright pipe that bends over at its end (towards out), a thick band round it, its end burnt."""
    x, at, o, mat = Mould(name), V(at), _dir(out), mat or m["trim"]
    top = at + V((0, height, 0))
    path = _bent([at - V((0, 0.3, 0)), top - V((0, r * 2.2, 0)), top + o * r * 1.5], r * 1.2, 2)
    radii = [r] * len(path)
    rings, dirs = _sweep(path, radii, 10)
    tones = [0.95 - 0.5 * max(0.0, (i - 1) / (len(path) - 1)) for i in range(len(path))]
    d, c = dirs[-1], path[-1]
    lip = [[c + (p - c) * 0.76 for p in rings[-1]], [c + (p - c) * 0.72 - d * r * 1.6 for p in rings[-1]]]
    x.loft(rings + lip, mat, (False, True), tones=tones + [0.5, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
    x.turned(at - V((0, 0.05, 0)), "+y", [(0, r * 1.7), (0.4, r * 1.7), (0.5, r * 1.5)], m["trim"], 10, (False, True), tones=[0.8, 1.15, 1.2])
    if band:
        x.turned(at + V((0, height * 0.52, 0)), "+y", [(0, r), (0.05, r * 1.24), (1.1, r * 1.24), (1.15, r)], m["trim"], 10, (False, False), tones=[0.8, 1.25, 1.25, 0.9])
    x.soot.append((c + d * r * 1.5, r * 5))
    return [x.done()]


def trunk(name, m, at, w=3.2, d=3.2, height=8.0, out="-z", mat=None):
    """A square funnel of plate, its mouth cut slanting towards out."""
    x, at, o, mat = Mould(name), V(at), _dir(out), mat or m["house"]
    f = Frame(at, "+y", o)
    ring = lambda y, g, cut: [f.p(u, v, y - cut * v / d) for u, v in rrect(w + 2 * g, d + 2 * g, 0.5, 1)]
    s = d * 0.8
    x.loft([ring(-0.2, 0.3, 0), ring(0.6, 0.3, 0), ring(0.8, 0, 0), ring(height, 0, s), ring(height + 0.2, 0.22, s), ring(height + 0.7, 0.22, s), ring(height + 0.75, -0.3, s), ring(height - 2.2, -0.4, s)], mat, (False, True),
           mats=[m["trim"], m["trim"], None, None, m["trim"], m["trim"], m["hole"]], tones=[0.8, 1.0, 0.95, 0.75, 0.8, 0.9, 0.5, 0.2], caps_mat=(None, m["hole"]), caps_tone=(1, 0.4))
    x.soot.append((at + V((0, height + 1.5, 0)) + o * d, d * 2.0))
    return [x.done()]


def cowl(name, m, at, height=5.0, r=0.9, to="+z", mat=None):
    """A ship's ventilator: a pipe out of the deck that turns its wide mouth towards to."""
    x, at, o, mat = Mould(name), V(at), _dir(to), mat or m["house"]
    path = _bent([at - V((0, 0.2, 0)), at + V((0, height, 0)), at + V((0, height, 0)) + o * r * 1.9], r * 1.6, 3)
    radii = [r + (r * 0.95) * max(0.0, (i - 2) / (len(path) - 3)) ** 1.5 for i in range(len(path))]
    rings, dirs = _sweep(path, radii, 10)
    d, c = dirs[-1], path[-1]
    lip = [[c + (p - c) * 1.12 + d * 0.15 for p in rings[-1]], [c + (p - c) * 1.1 + d * 0.5 for p in rings[-1]], [c + (p - c) * 0.88 + d * 0.5 for p in rings[-1]], [c + (p - c) * 0.6 - d * r * 1.4 for p in rings[-1]]]
    x.loft(rings + lip, mat, (False, True), tones=[0.85] + [1.0] * (len(rings) - 1) + [1.2, 1.35, 1.1, 0.3], caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
    x.turned(at - V((0, 0.05, 0)), "+y", [(0, r * 1.6), (0.35, r * 1.6), (0.45, r * 1.4)], m["trim"], 10, (False, True), tones=[0.8, 1.15, 1.2])
    return [x.done()]


def bitts(name, m, at, along="+z", size=1.0):
    """A pair of mooring posts on their plate."""
    x, at, d = Mould(name), V(at), _dir(along)
    x.box(Frame(at - V((0, 0.05, 0)), "+y", d), 2.0 * size, 5.2 * size, 0.45 * size, m["trim"], 0.12)
    for s in (-1, 1):
        x.turned(at + d * s * 1.45 * size, "+y", [(0.3, 0.72 * size), (2.3 * size, 0.72 * size), (2.4 * size, 1.05 * size), (2.8 * size, 1.05 * size), (2.95 * size, 0.7 * size)], m["trim"], 9, (False, True), tones=[0.8, 1.05, 1.2, 1.3, 1.3])
    return [x.done()]


def fender(name, m, frame, r=2.2, rope=None):
    """An old tyre hung over the side for a fender: frame: tub.side(z, y, side); rope: the point it hangs from (tub.rail)."""
    x, f, q = Mould(name), frame, r * 0.36
    mid = f.p(0, 0, q * 0.9 + 0.1)
    rings = []
    for i in range(14):
        a = math.tau * i / 14
        c = f.across * math.cos(a) + f.up * math.sin(a)
        rings.append([mid + c * (r - q + q * math.cos(b) * 0.95) + f.out * q * math.sin(b) * 1.05 for b in (math.tau * (j + 0.5) / 6 for j in range(6))])
    x.loft(rings + [rings[0]], m["rubber"], (False, False), side=[1.0, 1.15, 1.2, 1.0, 0.8, 0.8])
    if rope is not None:
        x.pipe([mid + f.up * (r - q * 0.4), V(rope) + f.out * 0.9 - V((0, 0.4, 0)), V(rope)], 0.2, m["rope"], 5, 0.6)
    return [x.done()]


def shelf(name, m, side, wall, out, z0, z1, y, arms=None, drop=4.6, mat=None):
    """The Dromedary's flat guard along the hull's side over its wheels: a thick shelf with a turned-down edge on cut brackets. side: 1 the +x side, -1 the -x side;
    wall, out: how far from the middle it begins and ends; y: its top; arms: the brackets' z (default one near each end); drop: how far they reach down."""
    x, s, mat = Mould(name), 1 if side > 0 else -1, mat or m["trim"]
    a, b = sorted((s * (wall - 0.3), s * out))
    f = Frame(((a + b) / 2, y - 0.6, (z0 + z1) / 2), "+y", "+z")
    x.box(f, b - a, z1 - z0, 0.6, mat, 0.14, tone=1.12)
    x.bar((s * (out - 0.25), y - 0.95, z0), (s * (out - 0.25), y - 0.95, z1), 0.5, 1.5, mat, tones=[1.2, 1.2])
    for z in (z0 + 0.25, z1 - 0.25):
        x.bar((s * (wall - 0.2), y - 0.85, z), (s * (out - 0.45), y - 0.85, z), 0.5, 1.2, mat, tones=[1.0, 1.0])
    for z in arms if arms is not None else (z0 + 1.6, z1 - 1.6):
        shape = [(wall - 0.2, y - 0.5), (out - 0.6, y - 0.5), (out - 0.6, y - 1.6), (wall + (out - wall) * 0.3, y - drop), (wall - 0.2, y - drop)]
        x.loft([[(s * u, v, z + w) for u, v in shape] for w in (-0.35, 0.35)], mat, side=[1.0, 1.1, 1.2, 1.2, 1.0])
    return [x.done()]


def leaf(name, m, frame, w, h, thick=1.1, ribs=None, cleats=0, mat=None, inner=None):
    """A ramp, a gate or a door's leaf: frame is the middle of its lower edge on its inner side, out the way its outside looks: plates between ribs in a frame outside,
    chequer plate (cleats across it for hooves and wheels) inside."""
    x, f, mat, t = Mould(name), frame, mat or m["hull"], thick
    e = min(1.3, w * 0.08)
    _facet(x, f.p(-w / 2 + 0.2, 0.2, t * 0.55), f.p(w / 2 - 0.2, 0.2, t * 0.55), f.p(w / 2 - 0.2, h - 0.2, t * 0.55), f.p(-w / 2 + 0.2, h - 0.2, t * 0.55), mat, max(16.0, h / SHARE))
    x.new().face([f.p(-w / 2 + 0.2, 0.2, 0.2), f.p(-w / 2 + 0.2, h - 0.2, 0.2), f.p(w / 2 - 0.2, h - 0.2, 0.2), f.p(w / 2 - 0.2, 0.2, 0.2)], inner or m["deck"], None, 0.95, -f.out)
    for u in (-w / 2 + e / 2, w / 2 - e / 2):
        x.bar(f.p(u, 0, t / 2), f.p(u, h, t / 2), t, e, m["trim"], f.across, tones=[1.0, 1.15])
    for v in (e / 2, h - e / 2):
        x.bar(f.p(-w / 2 + e, v, t / 2), f.p(w / 2 - e, v, t / 2), t, e, m["trim"], f.up, tones=[1.1, 1.1])
    n = max(1, round(w / 6.5)) - 1 if ribs is None else ribs
    for i in range(n):
        u = -w / 2 + w * (i + 1) / (n + 1)
        x.bar(f.p(u, e, t * 0.75), f.p(u, h - e, t * 0.75), t * 0.55, 0.8, m["trim"], f.across, tones=[1.05, 1.15])
    for i in range(cleats):
        v = h * (i + 0.8) / (cleats + 0.6)
        x.bar(f.p(-w / 2 + e, v, 0.05), f.p(w / 2 - e, v, 0.05), 0.5, 0.6, m["iron"], f.up, tones=[1.2, 1.2])
    return [x.done()]


def rail(name, m, points, height=6.0, spacing=8.0, size=0.3, wires=2):
    """A barge's thin rail along game points (the stanchions' feet)."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            p = a.lerp(b, i / n)
            x.turned(p, up, [(0, size * 2.2), (0.25, size * 2.2), (0.3, size), (height, size)], m["trim"], 6, tones=[0.8, 1.15, 0.95, 1.1])
        for q in range(wires):
            t = 1 - q / wires
            x.pipe([a + up * height * t, a.lerp(b, 0.5) + up * (height * t - RNG.uniform(0, 0.2)), b + up * height * t], size * 0.85, m["trim"], 6, 1.0, 1, (True, True), tones=[1.15, 1.15])
    return [x.done()]


def ladder(name, m, a, b, width=4.4, out=None, step=2.7):
    """A ladder from a (its foot) to b: two stringers, round rungs; out: the way the climber's back looks (default +z)."""
    a, b, x = V(a), V(b), Mould(name)
    d, long = (b - a).normalized(), (b - a).length
    o = _dir(out or "+z")
    o = (o - d * o.dot(d)).normalized()
    u = d.cross(o)
    for k in (-1, 1):
        x.bar(a + u * k * width / 2, b + u * k * width / 2, 0.42, 0.75, m["trim"], o, tones=[1.0, 1.15])
    for i in range(max(1, round(long / step))):
        x.turned(a + d * long * (i + 0.5) / max(1, round(long / step)) - u * width / 2, u, [(0, 0.25), (width, 0.25)], m["iron"], 5, (False, False), tones=[1.2, 1.2])
    return [x.done()]


def materials(iron="brown", house="blue", tint=None):
    """The yard's materials. iron, the hulls' plate: "brown" (the barges' own), "umber" (less red, a dusty dark brown), "tar" (darker, for what lies in
    the water); house, the old paint on houses, casings, cowls and lids: "blue" (blue-grey, flaking to the rust), "sand", "bone", or
    "iron" (none, the hull's own plate)."""
    hull = tint or {"brown": (0.88, 0.97, 0.98), "umber": (0.79, 0.88, 0.96), "tar": (0.50, 0.62, 0.68)}[iron]
    sheet = lambda name, tile, k: T(name, "Barge01_DIF.dds", tile, "Barge01_NML.dds", rough=0.8, tint=tuple(k * q for q in hull))
    paints = {"blue": (0.385, 0.405, 0.415), "sand": (0.52, 0.45, 0.37), "bone": (0.66, 0.615, 0.545)}
    rust = lambda name, k, tile: T(name, "Corrosion_C_12.dds", tile, "Corrosion_C_12_n.dds", rough=0.85, tint=(0.375 * k, 0.315 * k, 0.285 * k))
    walls = sheet("House", 26, 1.05) if house == "iron" else T("House", "Scratch_C_13.dds", 26, "Scratch_C_13_n.dds", rough=0.9, tint=paints[house])
    return {
        "hull": sheet("Hull", 26, 1.0), "house": walls, "patch": rust("Patch", 0.82, 14), "trim": rust("Trim", 0.66, 11),
        "roof": T("Roof", "CraftPanel_DIF.dds", 34, "CraftPanel_NML.dds", rough=0.9, tint=(0.375, 0.34, 0.31)),
        "panel": T("Panel", "CraftPanel_DIF.dds", 40, "CraftPanel_NML.dds", rough=0.9, tint=(0.50, 0.415, 0.36)),
        "deck": T("Deck", "Diamondplate2.dds", 6, rough=0.85, tint=(0.52, 0.455, 0.405)),
        "iron": rust("Iron", 0.58, 9), "frame": rust("Frame", 0.7, 12), "raw": rust("Raw", 1.15, 9), "burnt": rust("Burnt", 1.0, 9),
        "paint": T("Paint", "Scratch_C_13.dds", 22, "Scratch_C_13_n.dds", rough=0.9, tint=paints.get(house, paints["blue"])),
        "accent": T("Accent", "Scratch_C_13.dds", 15, "Scratch_C_13_n.dds", rough=0.9, tint=(0.72, 0.67, 0.58)),
        "yellow": T("Yellow", "METAL0059.dds", 10, "METAL0059_n.dds", rough=0.9, tint=(0.60, 0.58, 0.56)),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.72, 0.72, 0.70)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.95, tint=(0.46, 0.42, 0.45)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.42, 0.50, 0.58)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.60, 0.62, 0.66)),
        "rope": T("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.66, 0.70, 0.80)),
        "rubber": T("Rubber", "Corrosion_C_12.dds", 6, "Corrosion_C_12_n.dds", rough=0.95, tint=(0.165, 0.158, 0.158)),
        "hole": T("Hole", "wall02.dds", 14, "wall02_n.dds", rough=0.95, tint=(0.30, 0.27, 0.26)),
        "glass": T("Glass", "steel.png", 40, own=True, rough=0.35, bump=False, tint=(0.36, 0.40, 0.41)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.92, 0.89, 0.83)),
    }


# --- all together ---------------------------------------------------------------------------------------------------------------------------
export = functools.partial(platekit.export, deep=lambda name: 0.42)       # dark in the folds


def finish(name, parts, path, prefix, low=None, high=None, samples=48, seed=0.0):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), varies, bakes and exports them as path, the materials
    named prefix + name; low..high: from which height to which the dirt of the ground fades (default the lower half). Soot settles round the
    exhausts' mouths and oil under the engines by themselves. Returns the materials used, for blendkit.write_tiled_materials (the lists of
    several meshes added up)."""
    body, low, high, soot, oil = worn(name, parts, RNG, samples, low, high)
    return export(body, prefix, path, _weather(low, high, seed, soot, oil))
