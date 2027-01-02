"""Builds what a vehicle with a boiler carries, as items, in Blender (headless) and writes their meshes and icons: water tanks and carbon bunkers.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/tanks/build_steamstores.py -- art/textures mod [--icons mod/icons] [--only <part of a name>] [--quick]

Writes madbeep_water_<type>_<tier>.mesh, madbeep_carbon_<type>_<tier>.mesh and madbeep_steamstores.material. --only leaves the material script alone; --quick
bakes roughly. Nothing of this is drawn on a vehicle, so the sizes are the fuel tanks' (build_tanks.py); rivets and plates grow less than the tier.

Water is kept in riveted sheet with a hatch on top, a gauge glass and a hose's coupling:
    stock       an upright cistern with rounded corners on two timbers.
    enlarged    an oval barrel lying along x, strapped down on a frame.
    longrange   a saddle tank: it lies over whatever there is, a leg hanging down on each side.
Carbon lies heaped in an open box with a shovel in it:
    stock       a hopper of plate on four legs, its chute in front.
    enlarged    a box of boards between iron posts, its chute at the end.
    longrange   two low bins of plate side by side, tied together.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import ARGS, OUT_DIR, reset, write_tiled_materials  # noqa: E402
from parts import partskit as pk  # noqa: E402
from parts.partskit import RNG, X, Y, Z, Frame, Part, V, rrect  # noqa: E402

ONLY = ARGS[ARGS.index("--only") + 1] if "--only" in ARGS else ""
SAMPLES = 12 if "--quick" in ARGS else 96

TIERS = {"light": 1.0, "medium": 1.5, "heavy": 2.55}
SIZES = {"stock": (4.5, 3.67, 3.19), "enlarged": (5.95, 3.72, 3.32), "longrange": (5.5, 2.9, 5.32)}      # the light tier's


class Store(Part):
    """A tank or a bunker in the making: s scales its shape to the tier, k its plates, bolts and fittings."""

    def __init__(self, s, m):
        super().__init__("store")
        self.s, self.k, self.m = s, s ** 0.62, m

    def rivets(self, points, out, gap=0.42, r=0.065, mat="raw", close=False):
        """A row of rivets along a line; out: the way they stand, or a function of the point."""
        pts = [V(p) for p in points] + ([V(points[0])] if close else [])
        gap, r = gap * self.k, r * self.k
        for a, b in zip(pts, pts[1:]):
            n = max(1, round((b - a).length / gap))
            for i in range(n):
                p = a.lerp(b, (i + 0.5) / n)
                self.dome(p, out(p) if callable(out) else out, self.m[mat], r)

    def hatch(self, at, r, high, top):
        """A manhole: its neck, a dished lid with its hinge and the dogs that hold it, a handle that reaches up to top."""
        k, m, at = self.k, self.m, V(at)
        self.spun(at, Y, [(-0.3 * k, r), (high, r)], [(0.7, 1.05)], m["iron"], 14)
        self.spun(at, Y, [(high, r * 0.9), (high, r + 0.11 * k), (high + 0.09 * k, r + 0.11 * k), (high + 0.11 * k, r + 0.06 * k), (high + 0.2 * k, r * 0.55), (high + 0.21 * k, 0.1)],
                  [0.6, 0.9, 1.3, (0.85, 1.0), 1.0], m["sheet2"], 14)
        for i in range(5):
            a = math.radians(20 + 72 * i)
            self.nut(at + V((math.cos(a) * (r + 0.02 * k), high + 0.09 * k, math.sin(a) * (r + 0.02 * k))), Y, m["brass"], 0.085 * k, 0.1 * k)
        y = at.y + high + 0.15 * k
        for s in (-1, 1):
            self.bar(V((at.x + s * r * 0.42, y, at.z)), V((at.x + s * r * 0.42, top - 0.04 * k, at.z)), 0.09 * k, 0.09 * k, m["iron"], Z, (False, False))
        self.beam((at.x - r * 0.42 - 0.06 * k, top - 0.055 * k, at.z), (at.x + r * 0.42 + 0.06 * k, top - 0.055 * k, at.z), 0.11 * k, 0.11 * k, m["iron"], c=0.025 * k)

    def gauge(self, f, low, high, level=0.55, back=0.0):
        """A gauge glass on a frame: a cock at each end, the glass between two guards; level: how full it stands; back: how far its cocks reach behind the frame."""
        k, m = self.k, self.m
        for v in (low, high):
            self.block(f, 0.26 * k, 0.2 * k, 0.17 * k + back, m["brass"], 0.03 * k, v=v, z=-back)
        mid, w = low + (high - low) * level, 0.085 * k
        glass = lambda v: f.p(0, v, 0.1 * k)
        for a, b, tone in ((low, mid, (0.50, 0.62, 0.70)), (mid, high, (1.25, 1.28, 1.25))):
            self.spun(glass(a), f.up, [(0, 0.06 * k), (b - a, 0.06 * k)], [tone], m["glass"], 6)
        for u in (-1, 1):
            self.bar(f.p(u * w * 1.25, low, 0.12 * k), f.p(u * w * 1.25, high, 0.12 * k), 0.035 * k, 0.035 * k, m["brass"], f.out, (False, False), tones=[1.0, 1.2])

    def rib(self, points, wide, high, tones):
        """A flat iron on edge down a wall and round its bend, wide along x, high off the wall."""
        pts = [V(p) for p in points]
        way = [(b - a).normalized() for a, b in zip(pts, pts[1:])]
        rings = []
        for i, p in enumerate(pts):
            d = (way[max(0, i - 1)] + way[min(i, len(way) - 1)]).normalized()
            n = d.cross(X).normalized() * (high / 2 / d.dot(way[min(i, len(way) - 1)]))
            rings.append([p + X * (wide / 2 * a) + n * b for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        self.loft(rings, self.m["iron"], tones=tones)

    def coupling(self, at, out, far, r=0.17):
        """A hose's coupling, far long: a flange on the sheet, the stub and its brass nut."""
        k, m, r = self.k, self.m, r * self.k
        self.spun(at, out, [(-0.05 * k, r * 1.9), (0.07 * k, r * 1.9), (0.08 * k, r)], [1.0, 1.3], m["iron"], 10)
        self.spun(at, out, [(0.05 * k, r), (far * 0.55, r), (far * 0.55, r * 1.5), (far - 0.03 * k, r * 1.5), (far, r * 1.35), (far, r * 0.85), (far * 0.7, r * 0.8)], [0.9, 1.1, 1.0, 1.4, 1.2, (0.7, 0.3)], m["brass"], 8)

    def coil(self, peg, out, r, room):
        """A hose hung over a peg in three loops, each of a size of its own; room: how far it may stand out."""
        f, n, q = Frame(peg, out), 12, room / 5
        pts = []
        for i, (g, lean) in enumerate(((1.0, 0.07), (0.80, -0.08), (0.91, 0.02))):
            for j in range(n):
                a = math.pi / 2 + math.tau * j / n
                pts.append(f.p((math.cos(a) * g + lean * (1 - math.sin(a))) * r, (math.sin(a) - 1) * g * 1.15 * r, q * (1 + i + j / n)))
        pts += [f.p(0, 0, 4 * q), f.p(-0.3 * r, -0.3 * r, 4 * q), f.p(-0.42 * r, -1.25 * r, 3.9 * q)]
        rings, _ = pk._sweep(pts, [q] * len(pts), 5)
        self.loft(rings, self.m["hose"], (False, True), tones=[RNG.uniform(0.8, 1.15) for _ in rings])
        self.block(f, 0.2 * self.k, 0.2 * self.k, room, self.m["iron"], 0.03 * self.k, v=-0.1 * self.k - q * 0.6)

    def drop(self, f, h, pale=True):
        """A drop painted on, h high: what is inside."""
        mat, tone = ("label", (0.90, 1.07, 1.58)) if pale else ("dark", 0.75)
        round_ = [(0.62 * math.cos(math.radians(a)), 0.62 * math.sin(math.radians(a)) - 0.38) for a in range(150, 391, 30)]
        self.new().face([f.p(a * h / 2, b * h / 2, 0.02) for a, b in [(0, 1)] + round_], self.m[mat], None, tone, f.out)

    def coal(self, x0, x1, z0, z1, edge, top, seed=0.0, nx=8, nz=6, lumps=36, size=0.3):
        """Coal heaped in a box: edge its height along the sides, top in the middle."""
        m, k = self.m["coal"], self.k
        nx, nz = round(nx * (self.s / k) ** 0.8), round(nz * (self.s / k) ** 0.8)

        def high(u, v):
            swell = math.sin(math.pi * u) ** 0.6 * math.sin(math.pi * v) ** 0.6
            return edge + (top - edge) * swell * (0.86 + 0.2 * math.sin(5.1 * u + seed) * math.cos(4.3 * v + seed))
        put = lambda u, v: V((x0 + (x1 - x0) * u, high(u, v), z0 + (z1 - z0) * v))
        self.new()
        rough = [[put(i / nx, j / nz) + V((RNG.uniform(-1, 1), RNG.uniform(-0.6, 0.6), RNG.uniform(-1, 1))) * 0.17 * k * (0 < i < nx and 0 < j < nz) for j in range(nz + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(nz):
                a, b, c, d = rough[i][j], rough[i][j + 1], rough[i + 1][j + 1], rough[i + 1][j]
                for tri in ((a, b, c), (a, c, d)) if RNG.random() < 0.5 else ((a, b, d), (b, c, d)):
                    self.new().face(tri, m, None, RNG.uniform(0.45, 1.15), Y)                            # facets, not a dune
        for _ in range(round(lumps * (self.s / k) ** 1.2)):
            u, v, r = RNG.uniform(0.05, 0.95), RNG.uniform(0.07, 0.93), size * k * RNG.uniform(0.6, 1.25)
            self.lump(put(u, v), r)

    def lump(self, at, r):
        """A lump of coal, its foot buried."""
        lean = V((RNG.uniform(-0.5, 0.5), 1, RNG.uniform(-0.5, 0.5))).normalized()
        ex, ey, w = pk._axes(lean)
        turn, n = RNG.uniform(0, 6), 5
        ring = lambda t, g: [at + w * t * r + (ex * math.cos(turn + math.tau * i / n) + ey * math.sin(turn + math.tau * i / n)) * r * g * RNG.uniform(0.75, 1.2) for i in range(n)]
        self.loft([ring(-0.35, 0.95), ring(0.28, 0.95), ring(0.62, 0.5)], self.m["coal"], (False, True), shade=RNG.uniform(0.8, 1.75), caps_tone=(1, 1.25), wrap=False)

    def shovel(self, foot, grip, wide=0.5):
        """A shovel stuck in by its blade, its grip up."""
        k, m, a, b = self.k, self.m, V(foot), V(grip)
        d = (b - a).normalized()
        side, _, _ = pk._axes(d, Y)
        face = d.cross(side).normalized()
        self.spun(a + d * 0.5 * k, d, [(0, 0.065 * k), ((b - a).length - 0.5 * k, 0.055 * k)], [(0.65, 0.8)], m["boards"], 6)
        self.beam(b - side * 0.22 * k, b + side * 0.22 * k, 0.1 * k, 0.1 * k, m["boards"], up=face, c=0.03 * k, tone=0.7, worn=1.2)
        for s in (-1, 1):
            self.bar(b - d * 0.3 * k, b + side * s * 0.18 * k, 0.06 * k, 0.05 * k, m["boards"], face, (False, False), tones=[0.7, 0.7])
        w = wide * k
        ring = lambda t, g, bow: [a + d * t * k + side * u * w * g + face * (bow * (u * u * 4) + e) * k for u, e in ((-0.5, 0), (0, 0), (0.5, 0), (0.5, 0.05), (0, 0.05), (-0.5, 0.05))]
        self.loft([ring(-0.45, 0.8, 0.1), ring(0.3, 1.0, 0.12), ring(0.45, 0.35, 0.05), ring(0.75, 0.2, 0.0)], m["iron"], tones=[1.3, 1.1, 1.2, 1.0])


def inset(shape, d):
    """An outline (counter-clockwise) moved inward by d, corner by corner."""
    out, n = [], len(shape)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = shape[i - 1], shape[i], shape[(i + 1) % n]
        u, v = math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)
        n0, n1 = (-(by - ay) / u, (bx - ax) / u), (-(cy - by) / v, (cx - bx) / v)
        k = d / max(0.25, 1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append((bx + (n0[0] + n1[0]) * k, by + (n0[1] + n1[1]) * k))
    return out


# --- water ----------------------------------------------------------------------------------------------------------------------------------

def water_stock(x):
    s, k, m = x.s, x.k, x.m
    top, half, front = 3.67 * s, 2.25 * s - 0.33 * k, 1.595 * s - 0.17 * k    # the gauge stands before the sheet, the hose beside it
    back = -1.595 * s + 0.106 * k                                            # its bands and their rivets
    mid, deep = (front + back) / 2, (front - back) / 2
    sill, lid = 0.36 * k, top - 0.69 * k
    for z in (mid - deep * 0.62, mid + deep * 0.62):
        x.beam((-half * 0.96, sill / 2, z), (half * 0.96, sill / 2, z), 0.46 * k, sill, m["boards"], c=0.04 * k)
    ring = lambda y, g, r=0.5: [V((u, y, mid + v)) for u, v in rrect(2 * (half + g), 2 * (deep + g), r * s + g, 3)]
    e = 0.05 * k
    x.steps(m["sheet"], [ring(y, 0) for y in (sill + 0.05 * k, sill + 0.5 * k, lid - 0.42 * k, lid)], [(0.8, 0.92), (0.92, 1.04), (1.04, 0.95)], (False, False))
    for low, high in ((sill - 0.02, sill + 0.26 * k), (lid - 0.2 * k, lid + 0.07 * k)):
        x.steps(m["iron"], [ring(low, 0.07 * k - e), ring(low + e, 0.07 * k), ring(high - e, 0.07 * k), ring(high, 0.07 * k - e)], [1.1, 1.0, 1.35], (low < s, False), (0.8, 1.0))
        around = ring((low + high) / 2, 0.065 * k)
        x.rivets(around[1:] + around[:2], lambda p: V((0 if abs(p.x) < half - 0.4 * s else p.x - math.copysign(half - 0.5 * s, p.x), 0, 0 if abs(p.z - mid) < deep - 0.4 * s else p.z - mid - math.copysign(deep - 0.5 * s, p.z - mid))), 0.5)
    for z, out in ((front, 1), (back, -1)):                                  # a lapped seam up the front and the back
        f, long = Frame((-0.35 * s, (sill + lid + 0.06 * k) / 2, z), (0, 0, out)), lid - sill - 0.52 * k
        x.block(f, 0.42 * k, long, 0.05 * k, m["sheet"], 0.015 * k, tone=1.1)
        for u in (-0.12, 0.12):
            x.rivets([f.p(u * k, -long / 2 + 0.06 * k, 0.05 * k), f.p(u * k, long / 2 - 0.06 * k, 0.05 * k)], f.out, 0.34)
    x.steps(m["sheet"], [ring(lid - 0.1 * k, 0), ring(lid + 0.065 * k, 0.03 * k)], [1.0], (False, True), (1.0, 1.04))
    x.hatch((-0.55 * s, lid + 0.06 * k, mid), 0.58 * s, 0.24 * k, top)
    x.spun((1.15 * s, lid + 0.04 * k, mid - 0.35 * s), Y, [(0, 0.2 * k), (0.2 * k, 0.2 * k), (0.22 * k, 0.27 * k), (0.34 * k, 0.27 * k), (0.38 * k, 0.2 * k)], [0.9, 1.2, 1.0, 1.4], m["brass"], 8, (False, True))
    x.gauge(Frame((1.2 * s, 0, front), "+z"), 0.95 * s, 2.45 * s)
    x.drop(Frame((0.42 * s, 1.85 * s, front), "+z"), 0.95 * s)
    x.coupling((half, 0.85 * s, mid + 0.55 * s), X, 2.25 * s - half)
    x.coil((half - 0.01, 2.62 * s, mid - 0.32 * s), X, 0.60 * s, 0.33 * k)
    for z in (mid - 0.5 * s, mid + 0.5 * s):                                 # a handle at the other end
        x.block(Frame((-half, 2.1 * s, z), "-x"), 0.2 * k, 0.3 * k, 0.1 * k, m["iron"], 0.03 * k)
    x.cable([(-half - 0.05 * k, 2.1 * s, mid - 0.5 * s), (-2.25 * s + 0.07 * k, 2.02 * s, mid - 0.5 * s), (-2.25 * s + 0.07 * k, 2.02 * s, mid + 0.5 * s), (-half - 0.05 * k, 2.1 * s, mid + 0.5 * s)], 0.07 * k, m["iron"], 6, bend=0.16 * k)


def water_enlarged(x):
    s, k, m = x.s, x.k, x.m
    top, n = 3.72 * s, 4
    cy, hy, hz, far = (4.12 * s - 0.72 * k) / 2, (3.32 * s - 0.72 * k) / 2, 1.66 * s - 0.19 * k, 2.975 * s - 0.375 * k
    oval = rrect(2 * hz, 2 * hy, 1.02 * s, n)
    ring = lambda d, g: [V((d, cy + v * (1 + g / math.hypot(u, v)), u * (1 + g / math.hypot(u, v)))) for u, v in oval]
    beside, between = 1.72 * s - 0.42 * k, (far + 1.72 * s - 0.03 * k) / 2       # bare sheet on both sides of a strap
    x.steps(m["sheet"], [ring(d, 0) for d in (-far, -between, -beside, -0.8 * s, 0.9 * s, beside, between, far)], [0.95, 0.95, 0.95, 1.05, 0.92, 0.92, 0.92], (False, False))
    for q in (-1, 1):                                                        # dished ends let into their rims
        x.steps(m["iron"], [ring(q * (far - 0.2 * k), 0), ring(q * (far - 0.2 * k), 0.06 * k), ring(q * far, 0.06 * k), ring(q * (far - 0.04 * k), -0.1 * k)], [1.3, 1.0, 1.2], (False, False))
        x.steps(m["sheet2"], [ring(q * (far - 0.03 * k), -0.05 * k), ring(q * (far + 0.06 * s), -0.3 * s), ring(q * (far + 0.14 * s), -0.75 * s)], [(0.9, 1.05), (1.05, 1.1)], (False, True))
        rim = ring(q * (far - 0.1 * k), 0.055 * k)
        x.rivets(rim, lambda p: V((0, p.y - cy, p.z)), 0.6, close=True)
    for at in (-0.8 * s, 0.9 * s):                                           # the laps of its three rings
        for w in (-0.09, 0.09):
            x.rivets([p for p in ring(at + w * k, 0.0) if p.y > 0.55 * s], lambda p: V((0, p.y - cy, p.z)), 0.6)
    for at in (-1.72 * s, 1.72 * s):                                         # straps and the chocks under them
        x.steps(m["iron"], [ring(at - 0.17 * k, -0.01), ring(at - 0.17 * k, 0.05 * k), ring(at + 0.17 * k, 0.05 * k), ring(at + 0.17 * k, -0.01)], [1.3, 1.05, 1.3], (False, False))
        for q in (-1, 1):
            x.prism([(q * 0.35 * s, 0.25 * k), (q * 1.35 * s, 0.25 * k), (q * 1.35 * s, 0.95 * s), (q * 1.05 * s, 0.66 * s), (q * 0.35 * s, 0.5 * s)], (at, 0, 0), X, 0.42 * k, m["boards"], e=0.03 * k)
            x.beam((at, 0.2 * k, q * (hz + 0.08 * k)), (at, cy, q * (hz + 0.08 * k)), 0.14 * k, 0.1 * k, m["iron"], up=X, c=0.02 * k)
            x.nut((at, cy, q * (hz + 0.08 * k)), Y, m["raw"], 0.11 * k)
    for q in (-1, 1):
        x.beam((-2.55 * s, 0.16 * k, q * 1.2 * s), (2.55 * s, 0.16 * k, q * 1.2 * s), 0.4 * k, 0.32 * k, m["iron"], c=0.04 * k)
    for at in (-2.35 * s, -1.72 * s, 1.72 * s, 2.35 * s):
        x.beam((at, 0.15 * k, -1.2 * s), (at, 0.15 * k, 1.2 * s), 0.3 * k, 0.26 * k, m["iron"], c=0.04 * k, tone=0.9)
    x.hatch((-0.05 * s, cy + hy - 0.02 * s, 0), 0.60 * s, 0.3 * k, top)
    x.gauge(Frame((2.975 * s - 0.17 * k, 0, -0.42 * s), "+x"), 1.05 * s, 2.4 * s, 0.7, 0.16 * s)
    x.drop(Frame((far + 0.14 * s, cy, 0.3 * s), "+x"), 0.85 * s, False)
    x.spun((-2.975 * s, cy, 0), X, [(0, 0.3 * s), (0.05 * k, 0.33 * s), (0.4 * s, 0.33 * s)], [1.3, 1.0], m["iron"], 10, (True, False))
    f = V((0.9 * s, 0.62 * s, 1.1 * s))                                      # the tap below, ahead
    x.pipe([f - V((0, -0.3 * s, 0.35 * s)), f, f + V((0, 0, 1.66 * s - f.z - 0.42 * k))], 0.13 * k, m["brass"], 8, bend=0.2 * k)
    x.coupling((f.x, f.y, 1.66 * s - 0.42 * k), Z, 0.42 * k, 0.15)
    x.spun((f.x, f.y + 0.1 * k, 1.66 * s - 0.5 * k), Y, [(0, 0.05 * k), (0.28 * k, 0.05 * k), (0.28 * k, 0.2 * k), (0.34 * k, 0.2 * k)], [1.0, 1.1, 1.3], m["brass"], 8, (False, True))


def water_longrange(x):
    s, k, m = x.s, x.k, x.m
    top, far, foot, out = 2.9 * s, 2.75 * s - 0.29 * k, 0.14 * k, 2.66 * s - 0.06 * k
    back = top - 0.48 * k                                                     # the height of its back
    right = [(1.02, 0.0), (out / s, 0.0)] + [(u, v * back / (2.42 * s)) for u, v in ((out / s, 1.55), (out / s - 0.16, 2.0), (2.05, 2.28), (1.2, 2.42))]
    shape = [(u * s, max(v * s, foot)) for u, v in right] + [(-u * s, max(v * s, foot)) for u, v in right[::-1]] + [(-1.02 * s, 0.85 * s), (-0.72 * s, 1.22 * s), (0.72 * s, 1.22 * s), (1.02 * s, 0.85 * s)]
    ring = lambda d, g=0.0: [V((d, v, u)) for u, v in (inset(shape, g) if g else shape)]
    t, rim = 0.07 * k, 0.24 * k
    ends = (far - 0.02, (far - rim + 1.35 * s + 0.17 * k) / 2, 1.35 * s - 0.4 * k, 0.02)      # bare sheet on both sides of a strap
    x.steps(m["sheet"], [ring(d, t) for d in [-e for e in ends] + list(ends[::-1])], [1.0, 1.0, 1.0, 1.0, 0.94, 0.94, 0.94], (False, False))
    for q in (-1, 1):                                                        # the end plates stand back in their rims
        x.steps(m["iron"], [ring(q * (far - rim), t), ring(q * (far - rim), 0.0), ring(q * far, 0.0), ring(q * far, t * 1.5), ring(q * (far - 0.09 * k), t * 1.5)], [1.3, 1.0, 1.4, 0.7], (False, False))
        x.steps(m["sheet"], [ring(q * (far - 0.12 * k), t), ring(q * (far - 0.085 * k), t * 1.2), ring(q * (far - 0.08 * k), 0.3 * k)], [0.8, (0.85, 1.05)], (False, True), (1.0, 1.05))
        line = ring(q * (far - rim / 2), 0.0)[1:11]
        x.rivets(line, lambda p: V((0, max(0, p.y - 1.6 * s), p.z if abs(p.z) > 1.9 * s else 0.15 * p.z)), 0.46)
    for z in (-1.8, 1.8):                                                    # what it stands on
        x.beam((-far * 0.9, foot * 0.6, z * s), (far * 0.9, foot * 0.6, z * s), 0.9 * s, foot * 1.2, m["boards"], c=0.03 * k)
    for at in (-1.35 * s, 1.35 * s):                                         # two straps over it
        outer, inner, w = ring(0, -0.015 * k)[1:11], ring(0, t * 0.9)[1:11], 0.17 * k
        x.loft([[V((at + e, p.y, p.z)) for p, e in ((a, -w), (a, w), (b, w), (b, -w))] for a, b in zip(outer, inner)], m["iron"], (False, False), tones=[1.0] * len(outer), side=[1.05, 1.35, 0.7, 1.35])
        for q in (-1, 1):
            x.nut((at, 0.42 * s, q * (out + 0.01 * k)), (0, 0, q), m["raw"], 0.12 * k, 0.05 * k)
    for w in (-0.1, 0.1):                                                    # the lap in the middle
        x.rivets([V((w * k, p.y, p.z)) for p in ring(0, t * 0.95)[2:10]], lambda p: V((0, max(0, p.y - 1.6 * s), p.z if abs(p.z) > 1.9 * s else 0.15 * p.z)), 0.5)
    x.hatch((-0.1 * s, back - 0.06 * k, 0), 0.62 * s, 0.14 * k, top)
    x.gauge(Frame((far - 0.08 * k, 0, 1.42 * s), "+x"), 0.5 * s, 1.75 * s, 0.6)
    x.drop(Frame((far - 0.08 * k, 1.15 * s, 2.02 * s), "+x"), 0.85 * s)
    x.coupling((far - 0.09 * k, 0.55 * s, -1.85 * s), X, 2.75 * s - far + 0.09 * k, 0.2)
    for z in (-1.75, 1.75):
        x.cable([(-far + 0.06 * k, 1.5 * s, (z - 0.35) * s), (-2.75 * s + 0.07 * k, 1.44 * s, (z - 0.35) * s), (-2.75 * s + 0.07 * k, 1.44 * s, (z + 0.35) * s), (-far + 0.06 * k, 1.5 * s, (z + 0.35) * s)], 0.07 * k, m["iron"], 6, bend=0.16 * k)


# --- carbon ---------------------------------------------------------------------------------------------------------------------------------

def carbon_stock(x):
    s, k, m = x.s, x.k, x.m
    rim, t, hx, hz = 2.72 * s, 0.09 * k, 2.25 * s - 0.136 * k, 1.535 * s - 0.136 * k      # the hopper's rim, inside its angle iron
    skin = m["umber"]
    shape = lambda a, b, y, c=0.3: [V((u, y, v - 0.06 * s)) for u, v in ((a, -b + c * s), (a, b - c * s), (a - c * s, b), (-a + c * s, b), (-a, b - c * s), (-a, -b + c * s), (-a + c * s, -b), (a - c * s, -b))]
    x.crisp(skin, [shape(1.15 * s, 0.62 * s, 0.62 * s), shape(hx, hz, 1.75 * s), shape(hx, hz, rim - 0.4 * k), shape(hx, hz, rim)], [(0.85, 1.0), 1.06, 1.06], (True, False), (0.7, 1))
    g = 0.1 * k
    x.steps(m["iron"], [shape(hx, hz, rim - 0.24 * k), shape(hx + g, hz + g, rim - 0.24 * k), shape(hx + g, hz + g, rim), shape(hx - t, hz - t, rim), shape(hx - t, hz - t, rim - 0.2 * k)],
            [1.0, 1.0, 1.35, 0.8], (False, False))
    line = shape(hx + g, hz + g, rim - 0.12 * k)
    x.rivets(line, lambda p: V((p.x if abs(p.x) > 1.95 * s else 0, 0, (p.z + 0.06 * s) if abs(p.z + 0.06 * s) > 1.25 * s else 0)), 0.46, close=True)
    for q in (-1, 1):                                                        # ribs down the sides
        for u in (-0.95, 0.95):
            wall = q * (hz + 0.02 * s) - 0.06 * s
            x.rib([(u * s, rim - 0.1 * k, wall), (u * s, 1.75 * s, wall), (u * 0.75 * s, 0.7 * s, q * 0.68 * s - 0.06 * s)], 0.14 * k, 0.2 * k, [1.15, 1.0, 0.85])
    for u in (-1, 1):                                                        # four legs, tied at the foot
        for q in (-1, 1):
            a = V((u * 1.72 * s, 0, q * 1.22 * s - 0.06 * s))
            x.beam(a + Y * 0.02, a + Y * 1.9 * s, 0.24 * k, 0.24 * k, m["iron"], up=Z, c=0.03 * k)
            x.slab(Frame(a, "+y", "+z"), 0.5 * k, 0.5 * k, 0.1 * k, m["iron"], 0.02 * k, back=False)
        x.beam((u * 1.72 * s, 0.35 * s, -1.28 * s), (u * 1.72 * s, 0.35 * s, 1.16 * s), 0.12 * k, 0.2 * k, m["iron"], c=0.02 * k)
    x.beam((-1.72 * s, 0.35 * s, -1.28 * s), (1.72 * s, 0.35 * s, -1.28 * s), 0.12 * k, 0.2 * k, m["iron"], c=0.02 * k)
    chute(x, Frame((0, 1.02 * s, 0.84 * s), "+z"), 0.95 * s, 1.595 * s - 0.84 * s, 0.5 * s)
    x.coal(-hx + 0.06 * s, hx - 0.06 * s, -hz - 0.03 * s, hz - 0.1 * s, rim - 0.12 * k, 3.36 * s, lumps=34, size=0.27)
    x.shovel((0.75 * s, 2.85 * s, -0.35 * s), (1.5 * s, 3.67 * s - 0.052 * k, -0.95 * s))


def chute(x, f, wide, far, drop, gate=True):
    """A chute on a frame: a sloping trough, coal in it, under a gate that slides up between two guides."""
    k, m, h, t = x.k, x.m, wide / 2, 0.06 * x.k
    a, b = -drop * 0.1, -drop
    for s in (-1, 1):                                                        # its cheeks
        x.loft([[f.p(s * h + w, v, d) for d, v in ((-0.1 * k, a - 0.1 * k), (far, b), (far, b + 0.18 * k), (0.1 * k, a + wide * 0.42), (-0.1 * k, a + wide * 0.42))] for w in (-t / 2, t / 2)], m["iron"], tones=[1.1, 1.1], caps_tone=(1.05, 1.05))
    x.loft([[f.p(u, v + w, d) for u in (-h, h)] + [f.p(u, v + w - t, d) for u in (h, -h)] for d, v, w in ((-0.1 * k, a, 0), (far, b, 0))], m["iron"], tones=[0.8, 1.15])
    for _ in range(5):
        q = RNG.uniform(0.1, 0.62)
        x.lump(f.p(RNG.uniform(-0.75, 0.75) * h, a + (b - a) * q + 0.04 * k, far * q), 0.17 * k * RNG.uniform(0.8, 1.2))
    if gate:
        high = wide * 0.95
        x.block(f, wide * 0.94, high, 0.09 * k, m["iron"], 0.025 * k, tone=1.1, v=a + wide * 0.32 + high / 2)
        for s in (-1, 1):
            x.beam(f.p(s * h, a, 0.06 * k), f.p(s * h, a + high * 1.35, 0.06 * k), 0.14 * k, 0.16 * k, m["iron"], up=f.out, c=0.025 * k)
        x.beam(f.p(-h * 0.45, a + high * 1.05, 0.16 * k), f.p(h * 0.45, a + high * 1.05, 0.16 * k), 0.1 * k, 0.1 * k, m["iron"], c=0.025 * k, worn=1.6)


def carbon_enlarged(x):
    s, k, m = x.s, x.k, x.m
    wood, iron = m["boards"], m["iron"]
    hx, hz, low, rim = 2.56 * s, 1.66 * s - 0.127 * k, 0.42 * k, 2.80 * s
    for u in (-1.95, 0, 1.95):
        x.beam((u * s, 0.16 * k, -1.6 * s), (u * s, 0.16 * k, 1.6 * s), 0.46 * k, 0.32 * k, wood, c=0.04 * k, tone=0.9)
    n = 4
    step = (rim - low) / n
    for i in range(n):                                                       # boards, each a little out of line
        y = low + step * (i + 0.5)
        for q in (-1, 1):
            o = RNG.uniform(-0.03, 0.03) * k
            x.block(Frame((RNG.uniform(-0.05, 0.05) * s, y, q * (hz - 0.14 * k) + o), (0, 0, q)), 2 * hx - 0.1 * k, step - 0.05 * k, 0.14 * k, wood, 0.03 * k, tone=RNG.uniform(0.82, 1.1), grain=True)
            o = RNG.uniform(-0.03, 0.03) * k
            if not (q > 0 and i < 2):
                x.block(Frame((q * (hx - 0.14 * k) + o, y, 0), (q, 0, 0)), 2 * hz - 0.3 * k, step - 0.05 * k, 0.14 * k, wood, 0.03 * k, tone=RNG.uniform(0.82, 1.1), grain=True)
            elif q > 0:
                for z in (-1, 1):
                    x.block(Frame((hx - 0.14 * k + o, y, z * (hz * 0.7 - 0.075 * k)), (1, 0, 0)), hz * 0.6 - 0.15 * k, step - 0.05 * k, 0.14 * k, wood, 0.03 * k, tone=RNG.uniform(0.82, 1.1), grain=True)
    x.steps(m["dark"], [[V((u * (hx - 0.13 * k), y, v * (hz - 0.13 * k))) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for y in (low, rim - 0.02 * k)], [0.55], (True, False))
    x.lining(wood, [[V((u * (hx - d * k), rim - y * k, v * (hz - d * k))) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for d, y in ((0.1, 0.01), (0.175, 0.01), (0.175, 0.3))], [0.9, (0.8, 0.5)])
    t, w = 0.08 * k, 0.5 * k
    for u in (-1, 1):                                                        # iron corners and stakes, bolted through every board
        for q in (-1, 1):
            a, b = u * (hx + t), q * (hz + t)
            shape = [(a, b), (a, b - q * w), (a - u * t, b - q * w), (a - u * t, b - q * t), (a - u * w, b - q * t), (a - u * w, b)]
            x.loft([[V((p, y, r)) for p, r in shape] for y in (low - 0.12 * k, rim + 0.06 * k)], iron, tones=[0.95, 1.2], side=[1.0, 1.35, 1.0, 1.0, 1.35, 1.0])
            for i in range(n):
                y = low + step * (i + 0.5)
                x.dome((a, y, b - q * w * 0.6), (u, 0, 0), m["raw"], 0.085 * k)
                x.dome((a - u * w * 0.6, y, b), (0, 0, q), m["raw"], 0.085 * k)
            x.block(Frame((u * 0.95 * s, (rim + 0.1 * k) / 2, q * (hz - 0.01 * k)), (0, 0, q)), 0.34 * k, rim - 0.02 * k, t * 1.2, iron, 0.02 * k, back=True)
            for i in range(n):
                x.dome((u * 0.95 * s, low + step * (i + 0.5), q * (hz - 0.01 * k + t * 1.2)), (0, 0, q), m["raw"], 0.085 * k)
    chute(x, Frame((hx - 0.02 * k, 0.98 * s, 0), "+x"), 1.15 * s, 2.975 * s - hx + 0.02 * k, 0.45 * s)
    x.coal(-hx + 0.15 * k, hx - 0.15 * k, -hz + 0.15 * k, hz - 0.15 * k, rim - 0.16 * k, 3.38 * s, 1.7, 9, 6, 40, 0.27)
    x.shovel((-0.9 * s, 2.95 * s, 0.1 * s), (-1.75 * s, 3.72 * s - 0.053 * k, -0.75 * s))
    for z in (-0.55, 0.55):
        x.block(Frame((-hx - 0.02 * k, 1.9 * s, z * s), "-x"), 0.2 * k, 0.3 * k, 0.1 * k, iron, 0.03 * k)
    x.cable([(-hx - 0.05 * k, 1.9 * s, -0.55 * s), (-2.975 * s + 0.07 * k, 1.84 * s, -0.55 * s), (-2.975 * s + 0.07 * k, 1.84 * s, 0.55 * s), (-hx - 0.05 * k, 1.9 * s, 0.55 * s)], 0.07 * k, iron, 6, bend=0.16 * k)


def carbon_longrange(x):
    s, k, m = x.s, x.k, x.m
    iron, skin = m["iron"], m["slate"]
    far, rim, low, t = 2.56 * s, 2.02 * s, 0.34 * k, 0.09 * k
    for u in (-1.55, 1.55):
        x.beam((u * s, 0.17 * k, -2.5 * s), (u * s, 0.17 * k, 2.5 * s), 0.5 * k, 0.34 * k, m["boards"], c=0.04 * k, tone=0.95)
    for q in (-1, 1):
        box = lambda y, a, out, in_: [V((u * a, y, q * v)) for u, v in ((1, in_), (1, out), (-1, out), (-1, in_))]
        o, i = 2.66 * s - 0.15 * k, 0.34 * s
        x.crisp(skin, [box(low, far - 0.35 * s, 1.95 * s, i), box(1.05 * s, far, o, i), box(rim - 0.36 * k, far, o, i), box(rim, far, o, i)], [(0.8, 0.95), 1.05, 1.05], (True, False), (0.7, 1))
        g = 0.08 * k
        x.steps(iron, [box(rim - 0.22 * k, far, o, i), box(rim - 0.22 * k, far + g, o + g, i - g), box(rim, far + g, o + g, i - g), box(rim, far - t, o - t, i + t), box(rim - 0.2 * k, far - t, o - t, i + t)], [1.0, 1.0, 1.35, 0.8], (False, False))
        y = rim - 0.11 * k
        x.rivets([(-far, y, q * (o + g)), (far, y, q * (o + g))], (0, 0, q), 0.5)
        for u in (-1, 1):
            x.rivets([(u * (far + g), y, q * i), (u * (far + g), y, q * o)], (u, 0, 0), 0.5)
        for u in (-1.55, 0, 1.55):                                           # ribs up the outer side
            x.rib([(u * s, rim - 0.15 * k, q * (o + 0.03 * k)), (u * s, 1.05 * s, q * (o + 0.03 * k)), (u * s, low, q * (1.95 * s + 0.03 * k))], 0.12 * k, 0.24 * k, [1.15, 1.0, 0.85])
        z0, z1 = sorted((q * (i + t), q * (o - t)))
        x.coal(-far + t, far - t, z0, z1, rim - 0.12 * k, 2.46 * s, 2.3 * q, 9, 4, 24, 0.27)
    for u in (-1.55, 1.55):                                                  # bridged by two flats and a board to walk on
        x.slab(Frame((u * s, rim + 0.0, 0), "+y", "+z"), 0.5 * k, 1.3 * s, 0.1 * k, iron, 0.02 * k, back=False)
        for q in (-1, 1):
            x.nut((u * s, rim + 0.1 * k, q * 0.48 * s), Y, m["raw"], 0.12 * k)
    x.block(Frame((0, rim + 0.09 * k, 0), "+y", "+z"), 2 * far - 0.3 * s, 0.56 * s, 0.12 * k, m["boards"], 0.03 * k, tone=0.8, grain=True)
    x.shovel((0.3 * s, 2.25 * s, 1.5 * s), (1.5 * s, 2.9 * s - 0.054 * k, 0.9 * s))
    for u in (-1, 1):
        for z in (-1.4, 1.4):
            x.block(Frame((u * (far - 0.01), 1.45 * s, z * s), (u, 0, 0)), 0.9 * s, 0.2 * k, 2.75 * s - far + 0.01, iron, 0.03 * k)


MAKERS = {"water": {"stock": water_stock, "enlarged": water_enlarged, "longrange": water_longrange},
          "carbon": {"stock": carbon_stock, "enlarged": carbon_enlarged, "longrange": carbon_longrange}}


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT_DIR}/{folder}", exist_ok=True)
    reset()
    m, used, n = pk.materials(), [], 0
    for group, makers in MAKERS.items():
        for kind, make in makers.items():
            for tier, s in TIERS.items():
                n += 1
                name = f"{group}_{kind}_{tier}"
                if ONLY not in name:
                    continue
                pk.reseed(40 + n)
                x = Store(s, m)
                make(x)
                used += pk.finish(name, [x.done()], f"{OUT_DIR}/meshes/madbeep_{name}.mesh", "MadBeepStore", tuple(round(v * s, 3) for v in SIZES[kind]), SAMPLES, seed=2.9 * n)
    if not ONLY:
        write_tiled_materials(f"{OUT_DIR}/materials/madbeep_steamstores.material", "MadBeepStore", used, OUT_DIR)


main()
