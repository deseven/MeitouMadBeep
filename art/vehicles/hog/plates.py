"""What the Hog is plated with (build.py), over formkit: thick slabs with bent corners and slots, beams, girders, forged horns, bent
mudguards, rings and a canvas stretched over bows (Cloth). Every plate is bevelled with one flat facet that is rubbed brighter than its face, as
the game's own panels are, and gets its own place in its texture and its own shade.

    y = Yard(parts.append, seed=4)
    y.wall("door", "+x", 11.1, cham(4.6, 1.3, 13.4, 10.0, 1.2), 0.8, m["ochre"], holes=[cham(7, 7, 11, 8.2, 0.4)], dents=[(4.6, 10, 4, 0.6)])
    y.block("sill", (10.7, 0.1, -2.4), (12, 1.7, 14.2), m["steel"])
"""
import math

from mathutils import Vector, noise

from common import formkit as fk
from kits import yardkit
from kits.yardkit import game

V = Vector


class Yard(yardkit.Yard):
    """yardkit's, with girders and welds; a whole part keeps to the band of its first material, anywhere in it."""

    def banded(self, me, own, dv):
        band = me.materials[0].get("band")
        if band is not None:
            vs = [x.vector[1] for x in own.data if x.vector[2] > 0.5] if own is not None else []
            vs = vs or [-game(v.co).y / me.materials[0]["tile"] for v in me.vertices]
            room = band[1] - band[0] - (max(vs) - min(vs))
            if room > 0:
                dv = band[0] - min(vs) + room * self.rng.random()
        return dict.fromkeys(range(len(me.polygons)), dv)

    def girder(self, name, a, b, w, h, mat, web=0.8, flange=0.65, bevel=0.1, **k):
        """An I-beam between two game points, w across its flanges and h high."""
        x, y, s = w / 2, h / 2, web / 2
        profile = [(-x, -y), (x, -y), (x, flange - y), (s, flange - y), (s, y - flange), (x, y - flange), (x, y), (-x, y), (-x, y - flange), (-s, y - flange), (-s, flange - y), (-x, flange - y)]
        return self.rub(fk.sweep(name, [a, b], profile, mat), bevel, 0.4, angle=45, **k)

    def weld(self, name, points, mat, radius=0.15):
        """A lumpy weld bead along game points."""
        path = []
        for a, b in zip(points, points[1:]):
            n = max(1, round(math.dist(a, b) / 0.9))
            path += [tuple(V(a).lerp(V(b), i / n)) for i in range(n)]
        path.append(points[-1])
        return self.horn(name, path, [radius * self.rng.uniform(0.7, 1.35) for _ in path], mat, sides=5, steps=1)


class Cloth:
    """A cloth stretched over bows (at these z) and lashed down along its sides: line [(x, y)] is its section over a bow from hem to hem. It
    hangs by sag between the bows; creases [(s, z, s, z, width, height)] pull it from one place to another (s along the section from its
    middle), gather puckers it by that much toward its lashed hems."""

    def __init__(self, line, bows, sag, creases=(), gather=0.0, pitch=2.3, reach=4.5, wrinkle=0.1, seed=1.0):
        self.line, self.bows, self.sag, self.creases, self.gather, self.pitch, self.reach, self.wrinkle, self.seed = line, bows, sag, creases, gather, pitch, reach, wrinkle, seed
        self.lengths = [0.0]
        for p, q in zip(line, line[1:]):
            self.lengths.append(self.lengths[-1] + math.dist(p, q))
        self.half = self.lengths[-1] / 2
        self.wide = max(abs(p[0]) for p in line)

    def _section(self, s):
        s = max(0.0, min(2 * self.half, s + self.half))
        i = next(i for i in range(len(self.line) - 1) if s <= self.lengths[i + 1] + 1e-9)
        a, b = self.line[i], self.line[i + 1]
        f = (s - self.lengths[i]) / (self.lengths[i + 1] - self.lengths[i])
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f

    def at(self, s, z, lift=0.0, drop=0.0):
        """The game point s along the section from its middle and at z, lifted off the cloth, let down by drop (past the end bows)."""
        x, y = self._section(s)
        (xa, ya), (xb, yb) = self._section(s - 0.6), self._section(s + 0.6)
        n = V((ya - yb, xb - xa, 0)).normalized()
        for a, b in zip(self.bows, self.bows[1:]):
            if a <= z <= b:
                y -= self.sag * math.sin(math.pi * (z - a) / (b - a)) * max(0.0, 1 - (x / self.wide) ** 4)
        d = lift + self.wrinkle * noise.noise(V((s * 0.45 + self.seed, z * 0.4, self.seed * 2.3)))
        for s0, z0, s1, z1, width, height in self.creases:
            ds, dz = s1 - s0, z1 - z0
            long = math.hypot(ds, dz)
            t = ((s - s0) * ds + (z - z0) * dz) / long ** 2
            off = ((s - s0) * dz - (z - z0) * ds) / long / width
            fade = max(0.0, 1 - max(0.0, -t, t - 1) * long / 1.2) * (1 - 0.55 * min(1.0, max(0.0, t)))
            d += height * fade * (math.exp(-off * off) - 0.7 * math.exp(-(off - 1.35) ** 2))
        k = min(1.0, max(0.0, (abs(s) - self.half + self.reach) / self.reach)) ** 1.5
        d += self.gather * k * math.sin(math.tau * z / self.pitch + 1.3 * math.sin(z * 0.37 + self.seed) + (0 if s > 0 else 2.1))
        return tuple(V((x, y - drop, z)) + n * d)

    def sheet(self, yard, name, mat, zs, s0=None, s1=None, n=24, lift=0.0, thick=0.16, ragged=0.0, shade=None):
        """The cloth itself, or a patch on it: through zs (a z, or (z, how far it is let down there)) from s0 to s1, its rim uneven by ragged;
        shade(z) is a factor on its tone (widths of cloth of different age)."""
        s0, s1 = -self.half if s0 is None else s0, self.half if s1 is None else s1
        rows = []
        for j, z in enumerate(zs):
            z, drop = z if isinstance(z, tuple) else (z, 0.0)
            row = []
            for i in range(n + 1):
                s, zz = s0 + (s1 - s0) * i / n, z
                if ragged and i in (0, n):
                    s += ragged * noise.noise(V((self.seed, z * 0.9, i)))
                if ragged and j in (0, len(zs) - 1):
                    zz += ragged * noise.noise(V((s * 0.8, self.seed, j)))
                row.append(self.at(s, zz, lift, drop))
            rows.append(row)
        mid = [z[0] if isinstance(z, tuple) else z for z in zs]
        ob = yard.tone(fk.grid(name, rows, mat, thick, outward=(0, -60, sum(mid) / len(mid))), shade=(1.0, 1.0))
        if shade:
            tones = ob.data.attributes["shade_delta"].data
            for p in ob.data.polygons:
                tones[p.index].value = shade(game(p.center).z) - 1
        return ob

    def seam(self, yard, name, mat, z, n=26, width=0.62, high=0.15):
        """A flat seam across the cloth at z, where two widths of it are sewn over each other."""
        rows = [[self.at(-self.half + 2 * self.half * i / n, z + dz * width, h * high) for i in range(n + 1)] for dz, h in ((-0.5, -0.4), (-0.4, 1.0), (0.4, 1.0), (0.5, -0.4))]
        return yard.tone(fk.grid(name, rows, mat, 0, outward=(0, -60, z)), shade=(1.0, 1.0))
