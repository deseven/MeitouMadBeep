"""How the years lie on a rig, and the finish."""
import functools
import math

from mathutils import noise
from mathutils.bvhtree import BVHTree

from kits import platekit
from kits.mouldkit import V
from kits.platekit import CLEAN, worn
from kits.rigkit.base import RNG

DUST = (1.06, 1.0, 0.90)      # the colour of the dust, as a share of its brightness
DUSTY = {"Frame": 0.65, "Iron": 0.5, "Deck": 0.5, "Flange": 0.4, "Lead": 0.3, "Cable": 0.4, "Tank": 0.0, "Second": 0.0, "Sheet": 0.12, "Oil": 0.35}      # how much lies on an upper face


def _weather(low, high, seed, soot, oil):
    """How the years lie on a point: its game place, its normal and its material's name to a factor each of red, green and blue."""
    def fn(p, n, name):
        if name.startswith(CLEAN):
            return 1.0, 1.0, 1.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / 11 + seed, p[1] / 11, p[2] / 11)))
        fine = 0.5 + 0.5 * noise.noise(V((p[0] / 3.4 + seed, p[1] / 6.0, p[2] / 3.4)))
        base = (0.76 + 0.24 * t) * (1.08 - 0.30 * k) * (1.05 - 0.2 * fine)
        up = max(0.0, n[1] - 0.25) / 0.75
        much = next((v for q, v in DUSTY.items() if name.startswith(q)), 0.24)
        dust = min(1.0, up * (0.45 + 0.7 * k) + (1 - t) * 0.4)
        base *= 1 + much * up * (0.45 + 0.65 * k) - 0.16 * max(0.0, -n[1])
        c = [base * (1 + (d - 1) * dust) for d in DUST]
        if not name.startswith("Burnt"):
            s = 0.0
            for x, y, z, r in soot:
                q = 1 - math.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) / r
                s = max(s, q) if q > 0 else s
            c = [v * (1 - 0.62 * min(1.0, s * 1.5)) for v in c]
        o = 0.0
        for x, y, z, r in oil:                                               # it runs down: more below the spot than over it
            dy = p[1] - y
            q = 1 - math.sqrt((p[0] - x) ** 2 + (dy * (1.5 if dy > 0 else 0.6)) ** 2 + (p[2] - z) ** 2) / r
            o = max(o, q) if q > 0 else o
        o = min(1.0, o * 1.5) * (0.35 + 0.8 * fine)
        return tuple(v * (1 - w * min(1.0, o)) for v, w in zip(c, (0.40, 0.44, 0.48)))
    return fn


def _open_shade(ob, reach=10.0, rays=20):
    """The baked shade sits only in a face's corners, and those of a long bar or pipe are buried in its joints: it would be black over its whole length. So every
    corner of a long face also looks round from a little way along the edge, and the lighter value counts."""
    me = ob.data
    if "ao" not in me.color_attributes:                                      # zcheck.py leaves the bake out
        return
    ao, normals = me.color_attributes["ao"], [c.vector.copy() for c in me.corner_normals]
    co = [v.co.copy() for v in me.vertices]
    tree = BVHTree.FromPolygons(co, [tuple(p.vertices) for p in me.polygons])
    turn = math.pi * (3 - math.sqrt(5))
    fan = [(math.sqrt((i + 0.5) / rays) * math.cos(i * turn), math.sqrt((i + 0.5) / rays) * math.sin(i * turn), math.sqrt(1 - (i + 0.5) / rays)) for i in range(rays)]
    seen = {}

    def light(p, n):
        ex = n.orthogonal().normalized()
        ey = n.cross(ex)
        o = p + n * 0.05
        return sum(tree.ray_cast(o, ex * a + ey * b + n * c, reach)[0] is None for a, b, c in fan) / rays
    for poly in me.polygons:
        ids, loops = poly.vertices, poly.loop_indices
        count, mid = len(ids), poly.center
        for k in range(count):
            here = co[ids[k]]
            old = ao.data[loops[k]].color[0]
            far = max((co[ids[(k + 1) % count]], co[ids[k - 1]]), key=lambda q: (q - here).length_squared)
            length = (far - here).length
            if old > 0.8 or length < 2.4:
                continue
            n = normals[loops[k]]
            key = (ids[k], round(far.x, 2), round(far.y, 2), round(far.z, 2), round(n.x, 1), round(n.y, 1), round(n.z, 1))
            if key not in seen:
                inset = (mid - here).normalized() * 0.1
                seen[key] = max(light(here.lerp(far, 0.22) + inset, n) * 0.95, light(here.lerp(far, 0.45) + inset, n) * 0.9)
            if seen[key] > old:
                v = seen[key]
                ao.data[loops[k]].color = (v, v, v, 1.0)


export = functools.partial(platekit.export, deep=lambda name: 0.4)


def finish(name, parts, path, prefix, low=None, high=None, samples=48, seed=0.0):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), varies, bakes and exports them as path, the materials
    named prefix + name; low..high: from which height to which the dirt of the ground fades (default the lower half). Soot settles round the
    flare's mouth and oil under flanges and valves by themselves. Returns the materials used, for blendkit.write_tiled_materials (the lists of
    several meshes added up)."""
    body, low, high, soot, oil = worn(name, parts, RNG, samples, low, high)
    _open_shade(body)
    return export(body, prefix, path, _weather(low, high, seed, soot, oil))
