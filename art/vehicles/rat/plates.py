"""What the Rat is knocked together from (build.py), over formkit: thick plates, angle and flat iron, planks, hewn baulks, hides and their
lacing. Every piece is bevelled with one flat facet that is rubbed brighter than its face, and gets its own place in its texture and its own shade.

    y = Yard(parts.append, seed=4)
    y.iron("rail", [(6.2, -2.4, 11.7), (6.2, -2.4, -22.9)], (1, 0, 0), (0, -1, 0), m["iron"])
    y.wall("side", "+x", 7.1, cham(-7.4, -2.8, 2.6, 2.6, 0.4), 0.3, m["worn"], dents=[(-3, 0, 2, 0.2)])
    y.plank("step", (8.2, -4, 1.5), (8.2, -4, 9), (1, 0, 0), 1.6, 0.35, m["timber"])
"""
from mathutils import Vector, noise

from common import formkit as fk
from kits import yardkit
from kits.yardkit import cham

V = Vector


class Yard(yardkit.Yard):
    """yardkit's, of thinner iron: finer edges, smaller bolts; and with hewn baulks, hides and lashings."""
    EDGE, BLOCK_EDGE, PLATE_EDGE, ARCH_EDGE = 0.08, 0.1, 0.07, 0.06
    WORN, SHADE, BOLT = 0.5, (0.84, 1.0), (0.2, 0.15)
    CUTS, WAVE, MENDS = 2.4, 5, False

    def baulk(self, name, path, wide, high, mat, cut=0.22, rough=0.05, steps=7, up=(0, 1, 0), **k):
        """A hewn baulk along game points, its corners taken off by cut (a share of its size) and its faces uneven by rough."""
        pts = [V(p) for p in path]
        lengths = [0.0]
        for p, q in zip(pts, pts[1:]):
            lengths.append(lengths[-1] + (q - p).length)
        seed = self.rng.random() * 40
        rows = []
        for j in range(steps + 1):
            s = lengths[-1] * j / steps
            i = next(i for i in range(len(pts) - 1) if s <= lengths[i + 1] + 1e-6)
            d = (pts[i + 1] - pts[i]).normalized()
            c = pts[i] + d * (s - lengths[i])
            side = d.cross(V(up)).normalized()
            top = side.cross(d)
            row = []
            for q, (x, y) in enumerate(cham(-wide / 2, -high / 2, wide / 2, high / 2, cut * min(wide, high))):
                push = 1 + (rough * 2 / min(wide, high)) * noise.noise(V((seed + q * 3.7, s * 0.45, seed))) * 1.8
                row.append(tuple(c + side * (x * push) + top * (y * push)))
            rows.append(row)
        return self.tone(fk.capped(name, rows, mat), **k)

    def skin(self, name, rows, mat, thick=0.15, up=(0, 1, 0), **k):
        """A hide or a cloth through rows of game points, its upper side toward up."""
        mid = sum((V(p) for row in rows for p in row), V()) / sum(len(row) for row in rows)
        return self.tone(fk.grid(name, rows, mat, thick, outward=tuple(mid - V(up) * 60), even=False), shade=(0.94, 1.0), **k)

    def lashing(self, name, centre, axis, half, turns, mat, radius=0.1, pitch=0.2):
        """Turns of cord round a square bar along the game axis, half its size each way (in the axes' order)."""
        k = "xyz".index(axis)
        a, b = [i for i in range(3) if i != k]
        points = []
        for i in range(turns * 4 + 1):
            c = list(centre)
            sa, sb = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i % 4]
            c[a] += sa * (half[0] + radius * 0.6)
            c[b] += sb * (half[1] + radius * 0.6)
            c[k] += (i / 4 - turns / 2) * pitch + self.rng.uniform(-0.03, 0.03)
            points.append(tuple(c))
        return self.cord(name, points, mat, radius)
