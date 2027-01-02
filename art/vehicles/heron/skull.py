"""The Heron's prow: a great wading bird's skull tied on the stem's head, its lower jaw hung under the beak. Bone is made of limbs (tubes of
changing section through points) melted into one closed skin, so that a brow or a cheekbone grows out of the skull instead of sticking in it.
Everything takes game points and returns Blender objects for blendkit.join.
"""
import math

import bpy
from mathutils import Vector, noise

from common import formkit as fk

V = Vector


def spline(points, steps):
    """A smooth curve (Catmull-Rom) through tuples of any one length."""
    pts = [tuple(float(c) for c in p) for p in points]
    row = [tuple(2 * a - b for a, b in zip(pts[0], pts[1]))] + pts + [tuple(2 * a - b for a, b in zip(pts[-1], pts[-2]))]
    out = []
    for a, b, c, d in zip(row, row[1:], row[2:], row[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - 3 * r + s - p) * t ** 3)
                             for p, q, r, s in zip(a, b, c, d)))
    return out + [pts[-1]]


def limb(name, stations, mat, sides=8, steps=3, up=(0, 1, 0), blunt=0.6):
    """A closed tube through stations (x, y, z, half width[, half height along up]); blunt is how far its ends bulge, in radii (0: cut off)."""
    st = spline([(*s[:3], s[3], s[4] if len(s) > 4 else s[3]) for s in stations], steps)
    pts, u, rings = [V(s[:3]) for s in st], V(up), []
    for i, s in enumerate(st):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = u - t * u.dot(t)
        u = u.normalized() if u.length > 1e-4 else t.orthogonal().normalized()
        rings.append((pts[i], max(0.02, s[3]), max(0.02, s[4]), t, u))
    if blunt:
        for end, back in ((0, -1), (-1, 1)):
            p, a, b, t, u = rings[end]
            r = min(a, b) * blunt
            more = [(p + t * (back * r * k), a * s, b * s, t, u) for k, s in ((0.62, 0.78), (1.0, 0.35))]
            rings = more[::-1] + rings if end == 0 else rings + more
    rows = []
    for p, a, b, t, u in rings:
        v = u.cross(t)
        rows.append([tuple(p + v * (math.cos(math.tau * k / sides) * a) + u * (math.sin(math.tau * k / sides) * b)) for k in range(sides)])
    return fk.capped(name, rows, mat)


def fuse(name, parts, mat, grain, triangles, rough=0.0, size=1.0, seed=0.0, smooth=2):
    """Closed parts melted into one skin at a grain (units), its joints rounded, uneven by rough at a size, thinned out to about triangles."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    melt = ob.modifiers.new("melt", "REMESH")
    melt.mode, melt.voxel_size, melt.use_smooth_shade = "VOXEL", grain, True
    ease = ob.modifiers.new("round", "SMOOTH")
    ease.factor, ease.iterations = 0.5, smooth
    fk.apply(ob)
    for v in ob.data.vertices if rough else ():
        v.co += v.normal * rough * (noise.noise(v.co / size + V((seed, 2 * seed, 0.7))) + 0.35 * noise.noise(v.co / (size * 0.35) + V((7, seed, 1.7))))
    thin = ob.modifiers.new("thin", "DECIMATE")
    thin.ratio = min(1.0, triangles / max(1, sum(len(f.vertices) - 2 for f in ob.data.polygons)))
    fk.apply(ob)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        f.material_index, f.use_smooth = 0, True
    return ob


class Skull:
    """The skull with the back of its head at a game point, its beak ahead and dipping by dip degrees. point(s, x, h) is the place s ahead along
    it, x to its left and h over its line."""
    LENGTH = 17.8

    def __init__(self, back, dip):
        a = math.radians(dip)
        self.back, self.on, self.up = V(back), V((0, -math.sin(a), math.cos(a))), V((0, math.cos(a), math.sin(a)))

    def point(self, s, x=0.0, h=0.0):
        return tuple(self.back + self.on * s + self.up * h + V((x, 0, 0)))

    def build(self, bone, hole):
        p, up = self.point, tuple(self.up)
        # How far ahead, half as wide, and from how far under its line to how far over it.
        line = [(0.1, 1.0, -1.0, 0.8), (0.9, 2.0, -1.7, 1.75), (2.3, 2.55, -2.2, 2.45), (3.7, 2.3, -2.1, 2.55), (5.0, 1.75, -1.55, 2.2), (6.3, 1.4, -1.15, 1.6),
                (7.7, 1.25, -0.95, 1.15), (9.8, 1.02, -0.8, 0.9), (12.6, 0.74, -0.64, 0.62), (15.4, 0.44, -0.5, 0.3), (17.4, 0.2, -0.42, -0.06)]
        parts = [limb("case", [(*p(s, 0, (lo + hi) / 2), w, (hi - lo) / 2) for s, w, lo, hi in line], bone, 16, 3, up)]
        parts.append(limb("crest", [(*p(0.5, 0, 1.2), 0.3), (*p(1.7, 0, 2.35), 0.34), (*p(3.4, 0, 2.6), 0.3)], bone))
        for side in (-1, 1):
            parts += [
                limb("brow", [(*p(2.9, side * 2.2, 1.35), 0.4), (*p(4.3, side * 2.12, 1.95), 0.46), (*p(5.8, side * 1.7, 1.6), 0.42), (*p(7.2, side * 1.2, 0.8), 0.25)], bone),
                limb("temple", [(*p(3.1, side * 2.35, 1.3), 0.4), (*p(3.25, side * 2.45, -0.2), 0.36), (*p(3.1, side * 2.2, -1.7), 0.45)], bone),
                limb("cheek", [(*p(2.9, side * 2.1, -1.95), 0.42), (*p(4.7, side * 1.95, -1.6), 0.3), (*p(6.6, side * 1.4, -1.0), 0.28), (*p(8.4, side * 0.95, -0.7), 0.2)], bone),
            ]
        head = fuse("skull", parts, bone, 0.15, 1900, 0.13, 1.5, 3.0)
        cuts = []
        for side in (-1, 1):
            cuts.append(limb("socket", [(*p(4.75, side * 0.42, 0.1), 0.85), (*p(4.72, side * 1.2, 0.12), 1.2), (*p(4.68, side * 2.0, 0.15), 1.3), (*p(4.6, side * 3.4, 0.2), 1.42)], bone, 14, 2, blunt=0.0))
            cuts.append(limb("nostril", [(*p(8.0, side * 0.95, 0.3), 0.5, 0.14), (*p(9.2, side * 0.95, 0.22), 0.5, 0.24), (*p(10.9, side * 0.85, 0.1), 0.5, 0.1)], bone, 8, 2, up, 0.0))
        crack = [(1.2, 0.5), (1.9, 0.85), (2.5, 0.6), (3.2, 1.0), (3.8, 0.75)]
        cuts.append(limb("crack", [(*p(s, x, 2.6), 0.1 - 0.012 * i, 0.55) for i, (s, x) in enumerate(crack)], bone, 4, 1, up, 0.0))
        fk.cut(head, *cuts, inside=hole, solver="MANIFOLD")
        rami = [limb("jaw", [(*p(3.0, side * 1.95, -2.75), 0.3, 0.5), (*p(4.6, side * 1.75, -2.5), 0.24, 0.52), (*p(7.4, side * 1.2, -1.95), 0.2, 0.42), (*p(10.4, side * 0.62, -1.42), 0.2, 0.32),
                             (*p(13.0, side * 0.2, -1.12), 0.22, 0.26), (*p(16.2, 0, -0.86), 0.16, 0.16)], bone, 8, 3, up) for side in (-1, 1)]
        return [head, fuse("jaw", rami, bone, 0.13, 560, 0.08, 1.2, 5.0)]
