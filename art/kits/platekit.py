"""What the yards that build of riveted plate share, whatever they build (bargekit, dieselkit): rivets and flanges, small castings, people's places, drums, and how
the years lie on a finished mesh. rigkit takes the finish from here.
"""
import math
import random

import bpy
from mathutils import noise

from common import formkit as fk
from common.blendkit import B, bake_vertex_ao, icons_due, join, mod_file, project, steering_wheel, tangents, vary
from common.ogre_mesh import mesh_file_multi
from kits import mouldkit
from kits.mouldkit import Frame, V, _axes, _dir, _mul, flat

RNG = random.Random(11)

S, M, L = 1.4, 2.2, 3.2                 # the beams' sections
SIZES = {"S": S, "M": M, "L": L}
RIVET = 0.28                            # a rivet's radius
# An exhaust from its root to its mouth: black where it leaves the head, browned by the heat, a pale ashy band, black with soot; and its lip.
ROOT, HEAT, ASH, SOOT, LIP = (0.27, 0.27, 0.28), (0.40, 0.34, 0.315), (0.90, 0.89, 0.89), (0.15, 0.15, 0.16), (0.40, 0.385, 0.38)


def reseed(n):
    """Starts the kit's own chance anew (dents, shades), so that a build gives the same model every time."""
    RNG.seed(n)


def _off(x=0.06):
    return 1 + RNG.uniform(-x, x)


def _size(size):
    return SIZES[size] if isinstance(size, str) else float(size)


class Mould(mouldkit.Mould):
    """mouldkit's, with the yards' rivets and flanges."""
    rng = RNG

    def rivet(self, at, out, mat, r=RIVET, tone=1.16):
        at, (ex, ey, w) = V(at), _axes(out)
        self.piece += 1
        s = RNG.uniform(0, 1.5)
        ring = [at - w * 0.04 + (ex * math.cos(s + math.tau / 5 * i) + ey * math.sin(s + math.tau / 5 * i)) * r for i in range(5)]
        for i in range(5):
            self.face([ring[i], ring[(i + 1) % 5], at + w * r * 0.46], mat, None, [_mul(tone, 0.62), _mul(tone, 0.62), _mul(tone, 1.18)], w)

    def flange(self, at, axis, r, mat, sides=8, tone=1.0, thick=None, bolts=0):
        """The pair of thick flanges round a pipe of radius r, its middle at at."""
        t, big = (thick or max(0.34, r * 0.42)), r * 1.45 + 0.12
        self.turned(at, axis, [(-t, r * 0.98), (-t, big), (-0.06, big), (0.0, big * 0.9), (0.06, big), (t, big), (t, r * 0.98)], mat, sides, (False, False),
                    tones=[0.8, 1.12, 1.0, 0.6, 1.0, 1.12, 0.8], shade=tone)
        if bolts:
            ex, ey, w = _axes(axis)
            for i in range(bolts):
                a = math.tau * (i + 0.5) / bolts
                self.bolt(V(at) + w * t + (ex * math.cos(a) + ey * math.sin(a)) * (r * 1.22 + 0.06), w, mat, max(0.16, r * 0.17))
        return self


def pipe(name, m, points, radius=0.8, mat=None, flanges=(0.0, 1.0), hot=False, sides=9, bend=None):
    """A thick pipe through game points with bent corners; flanges: the shares of its length where a pair of thick flanges sits; hot: it is an
    exhaust (burnt)."""
    x = Mould(name)
    x.pipe(points, radius, mat or (m["burnt"] if hot else m["iron"]), sides, bend, 3, tones=[ROOT, HEAT] if hot else [_off(0.1), _off(0.1)], flanges=flanges, fmat=m["iron"], ftone=1.05)
    return [x.done()]


def beam(name, m, a, b, size="M", up=(0, 1, 0), ends=(True, True), mat=None):
    """The standard beam, a rolled steel section with thick end plates: size "S", "M", "L" (1.4, 2.2, 3.2) or a number."""
    s, a, b, mat, x = _size(size), V(a), V(b), mat or m["frame"], Mould(name)
    side, top, d = _axes(b - a, up)
    w, f, t = s * 0.42, s * 0.24, s * 0.15
    shape = [(-w, -s / 2), (w, -s / 2), (w, -s / 2 + f), (t, -s / 2 + f), (t, s / 2 - f), (w, s / 2 - f), (w, s / 2), (-w, s / 2), (-w, s / 2 - f), (-t, s / 2 - f), (-t, -s / 2 + f), (-w, -s / 2 + f)]
    tones = [0.85, 1.2, 0.9, 0.85, 0.9, 1.2, 1.05, 1.2, 0.9, 0.85, 0.9, 1.2]
    x.loft([[p + side * u + top * v for u, v in shape] for p in (a, a.lerp(b, 0.45), b)], mat, (not ends[0], not ends[1]), side=tones, tones=[1.0, _off(0.08), 1.0])
    for on_, p, k in ((ends[0], a, -1), (ends[1], b, 1)):
        if on_:
            x.box(Frame(p - d * k * 0.3, d * k, top), s * 0.98, s * 1.14, 0.36, mat, 0.1, (True, True))
    return [x.done()]


def knee(name, m, corner, along, up, size="M", mat=None):
    """The gusset in a corner: a thick plate with a cut throat, riveted. corner is where the two beams' faces meet, along and up the ways they run."""
    s, u, v, c = _size(size), _dir(along), _dir(up), V(corner)
    n, r, x = u.cross(v), _size(size) * 2.2, Mould(name)
    shape = [(0, 0), (r, 0), (r, s * 0.4), (s * 0.4, r), (0, r)]
    x.loft([[c + u * a + v * b + n * w for a, b in shape] for w in (-0.24, 0.24)], mat or m["frame"], side=[1, 1.2, 1.25, 1.2, 1])
    for a, b in ((r * 0.8, s * 0.28), (r * 0.42, s * 0.3), (s * 0.3, r * 0.78), (s * 0.3, r * 0.45)):
        for w in (-1, 1):
            x.rivet(c + u * a + v * b + n * w * 0.24, n * w, mat or m["frame"])
    return [x.done()]


# --- small castings and people's places ----------------------------------------------------------------------------------------------------

def port(name, m, frame, r=1.7, bolts=6, mat=None):
    """A porthole: thick dark glass deep in a bolted cast ring."""
    x, f, mat = Mould(name), frame, mat or m["iron"]
    x.turned(f.at, f.out, [(-1.2, r * 1.5), (0.4, r * 1.5), (0.6, r * 1.38), (0.6, r * 1.1), (0.12, r * 0.98)], mat, 12, (False, True), up=f.up, tones=[0.8, 1.1, 1.25, 1.2, 0.6], caps_mat=(None, m["glass"]))
    for i in range(bolts):
        a = math.tau * (i + 0.5) / bolts
        x.rivet(f.p(math.cos(a) * r * 1.25, math.sin(a) * r * 1.25, 0.58), f.out, mat, RIVET * 0.95, 1.3)
    return [x.done()]


def _light(x, m, f, r, mat, bars=0):
    x.turned(f.at, f.out, [(-r * 1.35, r * 0.3), (-r * 1.2, r * 0.72), (-r * 0.55, r * 0.98), (r * 0.3, r), (r * 0.34, r * 1.2), (r * 0.66, r * 1.2), (r * 0.78, r * 1.06), (r * 0.42, r * 0.92)], mat, 12, (True, True), up=f.up,
             tones=[0.9, 1.0, 1.05, 0.95, 1.05, 1.2, 1.3, 0.6], caps_mat=(None, m["lamp"]))
    for i in range(bars):
        u = r * (-0.42 + 0.84 * i / max(1, bars - 1)) if bars > 1 else 0.0
        v = math.sqrt(max(0.1, (r * 1.08) ** 2 - u * u))
        x.bar(f.p(u, -v, r * 0.72), f.p(u, v, r * 0.72), r * 0.16, r * 0.16, mat, f.out, tones=[1.1, 1.1])


def lamp(name, m, at, along="+z", mount=None, size=1.0, mat=None):
    """The lamp, a small searchlight behind two bars: at is the middle of its light; mount: a game point its arm runs back to; None: a short foot
    below it; "none": nothing."""
    f, x, r = Frame(at, along), Mould(name), 1.15 * size
    _light(x, m, f.moved(w=-r * 0.5), r, mat or m["iron"], 2)
    if mount is None:
        x.turned(f.p(0, -r * 1.9, -r * 0.6), f.up, [(0, r * 0.7), (0.3, r * 0.7), (0.36, r * 0.34), (r, r * 0.34)], m["frame"], 7, tones=[0.8, 1.1, 0.9, 0.9])
    elif not isinstance(mount, str):
        x.pipe([V(mount), f.p(0, 0, -r * 1.5)], 0.34 * size + 0.1, m["frame"], 6)
    return [x.done()]


def lever(name, m, at, lean=(0.0, 5.0, 1.0)):
    """A hand lever out of a slotted quadrant at at, its knob in dull yellow, lean from its foot."""
    x, a, l = Mould(name), V(at), V(lean)
    x.box(Frame(a, l, (0, 0, 1)), 0.9, 2.2, 0.5, m["iron"], 0.12, (True, True))
    x.pipe([a, a + l], 0.17, m["raw"], 5)
    x.turned(a + l * 0.94, l, [(0, 0.2), (0.25, 0.46), (0.75, 0.46), (1.0, 0.2)], m["yellow"], 7)
    return [x.done()]


def helm(name, m, seat, dash_z, radius=2.0):
    """The steering wheel where the driving poses hold it, for the driver whose seat's point is seat, on a column from the dash at dash_z."""
    parts = []
    steering_wheel(parts.append, tuple(seat), radius, 0.26, m["leather"], m["frame"], dash_z, column_radius=0.36, spokes=3, spoke_mat=m["raw"], spoke_angle=90, boss_mat=m["raw"])
    return parts


def _lip(x, f, w, h, z, mat, wide=0.55, high=0.26, tone=1.2):
    """The rolled rim round a rounded rectangle."""
    x.rect(f, w, h, [(z - 0.1, 0.0), (z + high, -0.1), (z + high, -wide + 0.12), (z - 0.1, -wide)], mat, None, None, (False, False), tones=[0.9, tone, tone, 0.8])


def seat(name, m, at, floor=None, width=5.6, back=True, height=7.0, facing=(0, 0, 1), mat=None):
    """The pressed bucket of the rider whose seat's point (the vehicle's file) is at: the cushion's top 4.5 over it, a black leather pad on a rounded
    steel back. floor: the height its foot stands on (default the seat's point; at most 3 over it, for the low poses)."""
    at, fwd, x, mat = V(at), _dir(facing), Mould(name), mat or m["iron"]
    f, up, base = Frame(at, fwd), V((0, 1, 0)), 0.0 if floor is None else floor - at.y
    pan = Frame(f.p(0, 3.1, 2.05), up, fwd)
    if 3.1 - base > 0.3:
        x.turned(f.p(0, base, 1.8), up, [(0, 1.9), (0.35, 1.9), (0.5, 0.95), (3.2 - base, 0.8)], m["frame"], 8, (False, False), tones=[0.8, 1.1, 0.9, 0.9])
    x.rect(pan, width, 5.5, [(-0.35, -1.0), (0.1, 0), (0.85, 0), (0.85, -0.3)], mat, None, None, (True, False), tones=[0.7, 0.95, 1.25, 1.0])
    x.rect(pan, width - 0.6, 4.9, [(0.5, 0), (1.12, 0), (1.42, -0.5)], m["leather"], None, 2, tones=[0.7, 1.05, 1.15], caps_tone=(1, 1.1))
    if back:
        lean = math.radians(5)
        u, rear = up * math.cos(lean) - fwd * math.sin(lean), -(fwd * math.cos(lean) + up * math.sin(lean))
        b = Frame(f.p(0, 6.0, -0.75) + u * (4.5 - 6.0 - 0.6 + height / 2), rear, u)
        x.rect(b, width, height, [(-0.15, 0), (0.4, 0), (0.6, -0.3)], mat, None, None, tones=[1.25, 1.1, 1.0])
        _lip(x, Frame(b.p(0, 0, 0.1), -b.out, u), width, height, 0.0, mat, 0.5, 0.3, 1.3)
        inner = Frame(b.p(0, 0, -0.08), -b.out, u)
        n, hh = 3, height - 1.4
        for i in range(n):
            x.rect(inner, width - 1.3, hh / n - 0.08, [(0, 0), (0.24, 0), (0.42, -0.24)], m["leather"], 0.5, 1, tones=[0.6, 1.05, 1.15], v=-hh / 2 + hh * (i + 0.5) / n)
    return [x.done()]


def drum(name, m, at, axis="+z", radius=3.4, length=9.0, cradle=True, mat=None, cap=True):
    """A riveted cistern for fuel or oil with dished ends, its middle at at, lying (axis x or z) in two saddles or standing (axis y)."""
    x, at, w, mat, R, h = Mould(name), V(at), _dir(axis), mat or m["paint"], radius, length / 2
    ex, ey, w = _axes(w)
    dirt = _off(0.06)
    x.turned(at, w, [(-h - 0.02 * R, R * 0.3), (-h + 0.12 * R, R * 0.78), (-h + 0.36 * R, R * 0.99), (0, R * 1.0), (h - 0.36 * R, R * 0.99), (h - 0.12 * R, R * 0.78), (h + 0.02 * R, R * 0.3)], mat, 14, tones=[0.95, 1.1, 1.1, _off(0.06), 1.1, 1.1, 0.95], shade=dirt)
    for t in (-h + 0.62 * R, h - 0.62 * R):
        b, g = 0.95 if R > 2.4 else 0.75, 0.22
        x.turned(at + w * t, w, [(-b, R * 0.97), (-b * 0.9, R + g), (b * 0.9, R + g), (b, R * 0.97)], mat, 14, (False, False), tones=[0.8, 1.25, 1.25, 0.8], shade=dirt)
        n = max(8, round(math.tau * R / 1.9))
        for i in range(n):
            for s in (-1, 1):
                a = math.tau * (i + 0.25 * s) / n
                d = ex * math.cos(a) + ey * math.sin(a)
                if d.y < -0.6 and abs(w.y) < 0.5:
                    continue
                x.rivet(at + w * (t + s * b * 0.45) + d * (R + g) * 0.99, d, mat, RIVET * 0.9, 1.3 * dirt)
    lying = abs(w.y) < 0.5
    if cap:
        top = V((0, 1, 0)) if lying else w
        x.turned(at + top * (R * 0.95 if lying else h - 0.06 * R), top, [(0, 0.95), (0.4, 0.95), (0.45, 0.7), (0.9, 0.7), (1.0, 0.5)], m["raw"], 8, (False, True), tones=[0.8, 1.1, 0.8, 1.1, 1.1])
    if cradle:
        for t in (-h * 0.42, h * 0.42):
            if lying:
                e = w.cross(V((0, 1, 0))).normalized()
                side = [(-1.05, -1.3), (1.05, -1.3), (0.92, -0.5), (0.6, -0.8), (-0.6, -0.8), (-0.92, -0.5)]
                x.loft([[at + w * (t + z) + e * u * R + V((0, v * R, 0)) for u, v in side] for z in (-0.4, 0.4)], m["frame"], side=[0.8, 1.1, 1.2, 0.8, 1.2, 1.1])
            else:
                parts_foot = at - w * (h + 0.1)
                x.bar(parts_foot + V((-R * 1.05, 0, t)), parts_foot + V((R * 1.05, 0, t)), 1.1, 1.1, m["frame"])
    return [x.done()]


def roll(name, m, at, axis="+x", length=7.0, radius=1.15, mat=None):
    """A bedroll (or a rolled tarp: mat=m["canvas"]) in two straps."""
    x, at = Mould(name), V(at)
    ex, ey, w = _axes(axis)
    rings = []
    for t, q in ((-0.5, 0.62), (-0.46, 0.94), (-0.28, 0.86), (0.0, 1.04), (0.28, 0.86), (0.46, 0.96), (0.5, 0.6)):
        rings.append([at + w * t * length + (ex * math.cos(math.tau * i / 9) + ey * math.sin(math.tau * i / 9) * 0.9) * radius * q * _off(0.04) for i in range(9)])
    x.loft(rings, mat or m["hide"], tones=[0.8, 1.05, 0.9, 1.05, 0.9, 1.05, 0.8])
    for t in (-0.28, 0.28):
        x.turned(at + w * t * length, w, [(-0.28, radius * 0.86), (-0.26, radius * 0.97), (0.26, radius * 0.97), (0.28, radius * 0.86)], m["leather"], 9, (False, False), tones=[0.8, 1.3, 1.3, 0.8])
    return [x.done()]


def tarp(name, m, corners, sag=1.0, mat=None, ropes=True, seed=1):
    """A canvas between four game corners (in order round), sagging, its corners tied with rope ends."""
    ob = fk.canvas(name, corners, mat or m["canvas"], sag, 0.16, 7, 0.35, 0.0, seed)
    x, c = Mould(f"{name}_ropes"), sum((V(p) for p in corners), V((0, 0, 0))) / 4
    if ropes:
        for p in corners:
            d = (V(p) - c).normalized()
            x.pipe([V(p) - d * 0.5, V(p) + d * 0.9 + V((0, -0.5, 0))], 0.16, m["rope"], 5)
        return [ob, x.done()]
    return [ob]


def blade(name, m, root, tip, chord, up="+y", thick=0.75, mat=None, stripe=True):
    """A rotor's blade from root to tip: a hollow steel blade, riveted along its spar, its leading edge (to the left of the way out, seen from up) worn
    bright, in a forged fork at its root."""
    a, b, n, x, mat = V(root), V(tip), _dir(up), Mould(name), mat or m["paint"]
    d = (b - a).normalized()
    lead, length = n.cross(d).normalized(), (b - a).length
    outline = ((0.5, 0.0), (0.32, 0.5), (-0.1, 0.42), (-0.5, 0.06), (-0.5, -0.06), (-0.1, -0.36), (0.32, -0.42))
    ring = lambda t, c, k: [a + d * t + lead * u * c + n * v * thick * k for u, v in outline]
    s = [0.12, 0.2, 0.55, 0.80, 0.84, 0.88, 0.92, 1.0]
    c = [0.55, 1.0, 1.0, 0.97, 0.96, 0.95, 0.94, 0.88]
    acc = m["accent"] if stripe else None
    x.loft([ring(length * t, chord * q, 1.25 if i == 0 else 1.0) for i, (t, q) in enumerate(zip(s, c))], mat, side=[1.35, 1.08, 1.0, 1.1, 0.9, 0.9, 1.3], mats=[None, None, None, acc, None, acc, None], tones=[0.9, 1.0, _off(0.08), 1.0, 1.0, 1.0, 1.0, 1.1])
    num = max(4, round(length * 0.72 / 2.6))
    for i in range(num):
        t = length * (0.23 + 0.55 * (i + 0.5) / num)
        for u in (0.3, 0.16):
            x.rivet(a + d * (t + (0.5 if u < 0.2 else 0)) + lead * chord * u + n * thick * (0.5 if u > 0.2 else 0.47), n, mat, RIVET * 0.9, 1.25)
    box_ = lambda t, u, v: [a + d * t + lead * p * u + n * q * v for p, q in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
    x.loft([box_(0, chord * 0.2, thick * 0.62), box_(length * 0.1, chord * 0.24, thick * 0.7), box_(length * 0.17, chord * 0.42, thick * 0.66), box_(length * 0.21, chord * 0.42, thick * 0.6)], m["iron"], tones=[1.0, 1.0, 1.1, 1.2])
    for t in (0.13, 0.18):
        for u in (-0.22, 0.22):
            x.bolt(a + d * length * t + lead * chord * u * (0.7 if t < 0.15 else 1.0) + n * thick * 0.66, n, m["raw"], 0.3)
    return [x.done()]


# --- the finish ----------------------------------------------------------------------------------------------------------------------------

DUST = (1.05, 1.0, 0.91)      # the colour of the dust, as a share of its brightness
CLEAN = ("Lamp", "Glass")


def _weather(low, high, seed, soot, oil):
    """How the years lie on a point: its game place, its normal and its material's name to a factor each of red, green and blue."""
    def fn(p, n, name):
        if name.startswith(CLEAN):
            return 1.0, 1.0, 1.0
        t = min(1.0, max(0.0, (p[1] - low) / max(1e-6, high - low))) ** 0.6
        k = 0.5 + 0.5 * noise.noise(V((p[0] / 11 + seed, p[1] / 11, p[2] / 11)))
        fine = 0.5 + 0.5 * noise.noise(V((p[0] / 3.4 + seed, p[1] / 6.0, p[2] / 3.4)))
        base = (0.72 + 0.28 * t) * (1.08 - 0.34 * k) * (1.05 - 0.2 * fine)
        up = max(0.0, n[1] - 0.3) / 0.7
        dust = min(1.0, up * (0.35 + 0.7 * k) + (1 - t) * 0.4)
        base *= 1 + 0.24 * up * (0.3 + 0.8 * k) - 0.16 * max(0.0, -n[1])
        c = [base * (1 + (d - 1) * dust) for d in DUST]
        if not name.startswith("Burnt"):
            s = 0.0
            for x, y, z, r in soot:
                q = 1 - math.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) / r
                s = max(s, q) if q > 0 else s
            c = [v * (1 - 0.62 * min(1.0, s * 1.5)) for v in c]
        o = 0.0
        for x, y, z, r in oil:
            q = 1 - math.sqrt((p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2) / r
            o = max(o, q) if q > 0 else o
        o = min(1.0, o * 1.5) * (0.5 + 0.7 * fine)
        return tuple(v * (1 - w * min(1.0, o)) for v, w in zip(c, (0.42, 0.46, 0.50)))
    return fn


def export(ob, prefix, path, weather, deep):
    """blendkit.export_tiled with the kit's tones and a weather that knows which way a face looks; deep: how light the deepest
    fold of a material is (a function of its name). Returns the materials used."""
    me = ob.data
    me.calc_loop_triangles()
    normals, ao = [c.vector for c in me.corner_normals], me.color_attributes.get("ao")
    shifts, deltas, own, tones = (me.attributes.get(k) for k in ("uv_shift", "shade_delta", "uv_own", "tone"))
    groups = {}
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat.name, ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        over = sum((normals[i] for i in tri.loops), V()).dot(fn) <= 0.02
        for loop in tri.loops:
            co, n = me.vertices[me.loops[loop].vertex_index].co, fn if over else normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = tuple(own.data[loop].vector[:2]) if own is not None and own.data[loop].vector[2] > 0.5 else project(p, face, mat["tile"])
            if shifts is not None:
                uv = tuple(a + b for a, b in zip(uv, shifts.data[tri.polygon_index].vector))
            fold = deep(mat.name)
            shade = (1.0 if ao is None or mat.name.startswith(CLEAN) else fold + (1 - fold) * ao.data[loop].color[0]) * (1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0))
            tone = tuple(tones.data[loop].vector) if tones is not None else (1, 1, 1)
            tone = tone if sum(tone) > 1e-4 else (1, 1, 1)
            colour = tuple(int(round(255 * min(1.0, max(0.0, shade * t * d * k)))) for t, d, k in zip(mat["tint"], weather(p, nn, mat.name), tone)) + (255,)
            key = (*(round(c, 4) for c in p), *(round(c, 3) for c in nn), *(round(c, 5) for c in uv), colour)
            if key not in index:
                index[key] = len(verts)
                verts.append((p, nn, uv, colour))
            idx.append(index[key])
    subs = []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        subs.append((prefix + name, tangents(verts, idx), idx))
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(subs))
    print(f"wrote {path}: {len(me.loop_triangles)} triangles in {len(subs)} materials")
    icons_due(ob, path)
    return [bpy.data.materials[name] for name in groups]


def worn(name, parts, rng, samples, low=None, high=None):
    """Joins the parts (lists in lists are fine, and so are objects of formkit and blendkit), varies and bakes them: the object, the heights between which the dirt of the
    ground fades, and the spots of soot and oil [(x, y, z, radius)] their moulds have."""
    parts = flat(parts)
    bpy.context.view_layer.update()
    spots = {"soot": [], "oil": []}
    for ob in parts:
        if ob.type != "MESH" or ob.data.attributes.get("shade_delta") is None:
            fk.apply(ob)
            vary(ob, rng, (0.84, 1.0))
        for kind, found in spots.items():
            v = list(ob.get(kind, ()))
            for i in range(0, len(v), 4):
                q = ob.matrix_world @ B(v[i:i + 3])
                found.append((-q.x, q.z, q.y, v[i + 3]))
    body = join(name, parts, 50)
    bake_vertex_ao(body, samples)
    ys = [v.co.z for v in body.data.vertices]
    low, high = min(ys) if low is None else low, min(ys) + 0.5 * (max(ys) - min(ys)) if high is None else high
    return body, low, high, spots["soot"], spots["oil"]
