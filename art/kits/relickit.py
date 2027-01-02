"""The Ancients' castings: machines of the lost empire that still run, whole. Each is ONE BODY POURED IN ONE PIECE, heavy, soft-shouldered and strange, for
a purpose nobody remembers; people of today found a place in it to sit. The signs it is known by: THE SOFT DOUBLE LIP round every opening, THE BEADED
LIMB, and ONE FAT COIL OF OLD COPPER, dark and low, found at the second look. No plate, no seam, no rivet, no strap that holds halves together, no
face (no eyes in pairs, no slot under holes), no thrusters, no glow. Dark is the rule: "umber" or "basalt" for the body, "ash" for one or two parts or not at all.

Units are the game's (10 to a metre, x across with +x the left, y up, z forward). Every function returns a list of Blender objects; add them up and
give them to finish, which joins, bakes, lets the rust run and exports them. A small vehicle:

    import os, sys
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
    from common.blendkit import reset, write_tiled_materials
    from kits.relickit import *
    textures, out = sys.argv[sys.argv.index("--") + 1:][:2]
    reset(); reseed(4)
    m = materials("umber", "ash")                                                      # the body's finish, and m["other"], the second one
    keel = box((0, 4, 0), (17, 11, 40), taper=(0.25, 0.1))                             # middle, size (across, up, along); narrower in front
    lumps = [keel, drum((0, 5, -14), "+x", 7, 24), box((6.5, 9.5, 3), (8, 9, 20), (0, 0, 6)), capsule((-8, 7, -6), (-7, 6, 13), 3.4), step(keel, 14, 4)]
    parts = casting("body", m, lumps, [                                                # one body; an opening finds the skin by itself
        opening((-0.5, 10, 0), "+y", 11, 13, 7.5, 2.0),                                # the cockpit: 11 across, 13 long, 7.5 deep, a lip 2 thick
        opening((9, 11, 12), "+z", 5, 1.4, 4, 1.2), field((11, 10, 2), "+x", 11, 4.5), # a slot; quiet things for calm faces: a field,
        holes((0, 5, -21), "-z", 4, 1.2, along="+x")])                                 # a row of blind holes, a step round a lump (above)
    for s in (-1, 1):
        parts += limb(f"axle{s}", m, [(s * 6, 1, 13), (s * 15, 0, 14)], 2.6, 2.0, joints=("ball", "disc"))
        parts += guard(f"guard{s}", m, (s * 15, -2, 14), 5.6, 5, stay=s * 8)           # over the wheel round (15, -2, 14)
    parts += bell("bell", m, (-6, 10.5, -14), (-0.2, 1, -0.15), 3.2, 7.5)              # one, upwards: two at the back would be thrusters
    parts += seat("driver", m, (-0.5, 0.6, -2.5), floor=2) + helm("helm", m, (-0.5, 0.6, -2.5), 5)   # at the seat's point of the .cs
    parts += winding("heart", m, (0, -2.4, -1), "+z", 4, 13, up="-y", frame=0)         # the only copper, half in the belly
    parts += eye("eye", m, on(lumps, (-12, 6, -14), "-x"), 2.6) + graft("roll", m, "roll", (6.4, 15.2, 2), axis="+z")    # on(): where the skin is
    used = finish("body", parts, f"{out}/meshes/madbeep_x_body.mesh", "madbeep_x_")
    write_tiled_materials(f"{out}/materials/madbeep_x_body.material", "madbeep_x_", used, out)           # used + used2 + ... when there are several meshes

How it works: a lump is a distance (box, capsule, drum, ball, beads, step), the body is all of them run together, skinned and thinned to a number of triangles,
its dirt worked out from the grooves and lips themselves. So nothing has to be cut, and lumps may overlap as they like. materials() makes its two stone
textures (relic.png, relic_dark.png) in art/textures when they aren't there. A turned or lofted shape the kit lacks is made with Mould.
"""
import functools
import math
import random

from common.blendkit import tiled_material as T
from kits import castkit
from kits.mouldkit import *  # noqa: F401,F403
from kits.mouldkit import _axes, _sweep  # noqa: F401
from kits.castkit import *  # noqa: F401,F403
from kits.castkit import _join, _off, _poured, _round, _runs, _sections, _sheet, _stone, _t, _waves  # noqa: F401


# --- the materials ------------------------------------------------------------------------------------------------------------------------

FINISHES = ("ash", "umber", "basalt")
_TINT = {"ash": (0.318, 0.327, 0.336), "umber": (0.303, 0.313, 0.335), "basalt": (0.228, 0.241, 0.266)}
_SECOND = {"ash": "umber", "umber": "ash", "basalt": "ash"}


def materials(paint="ash", other=None):
    """The Ancients' materials. paint is the casting's finish: "ash" (pale grey bone, brown in every groove), "umber" (dark brown-grey iron),
    "basalt" (black-grey); other: the second one, for a second body or one part of it (default: the one that goes with it). iron: shoes, rods,
    hubs, always darker than the body; copper: the winding and nothing else; hole: the lining of what is deep; the rest is for the grafts."""
    _stone()
    cast = lambda name, tint, tile=TILE, rough=0.95: T(name, "relic.png", tile, own=True, rough=rough, tint=tint)
    iron = lambda name, tint, tile=TILE, rough=0.9: T(name, "relic_dark.png", tile, own=True, rough=rough, tint=tint)
    def aged(x, years):
        x["years"] = years
        return x
    body = lambda name, finish: aged((cast if finish == "ash" else iron)(name, _TINT[finish]), finish)
    return {
        "paint": body("Cast", paint), "other": body("Other", other or _SECOND[paint]),
        "accent": cast("Accent", (0.36, 0.355, 0.34), 17), "iron": aged(iron("Iron", (0.21, 0.214, 0.22), 23), "basalt"), "frame": aged(iron("Frame", (0.264, 0.266, 0.273), 30), "umber"),
        "raw": aged(iron("Raw", (0.546, 0.55, 0.553), 23), "basalt"), "deck": aged(iron("Deck", (0.37, 0.375, 0.385), 40), "basalt"), "copper": cast("Copper", (0.168, 0.099, 0.060), 11),
        "hole": iron("Hole", (0.22, 0.225, 0.235), 23),
        "wood": T("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.50, 0.51, 0.51)),
        "hide": T("Hide", "Leatheresque_DIF.dds", 13, "Leatheresque_NML.dds", rough=0.95, tint=(0.30, 0.290, 0.33)),
        "leather": T("Leather", "leather.png", 9, own=True, rough=0.75, tint=(0.50, 0.60, 0.70)),
        "canvas": T("Canvas", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.40, 0.44, 0.50)),
        "rope": T("Rope", "rope.png", 2, own=True, rough=0.95, tint=(0.34, 0.36, 0.40)),
        "rubber": T("Rubber", "rubber.png", 5, own=True, rough=0.95, tint=(0.62, 0.62, 0.62)),
        "lamp": T("Lamp", "HarpoonLight_DIF.dds", 1, rough=0.4, tint=(0.80, 0.77, 0.70)),
    }


# --- turned and lofted parts ------------------------------------------------------------------------------------------------------------------

def limb(name, m, points, r0=2.2, r1=None, beads=None, joints="ball", big=1.5, mat=None, sides=9):
    """The beaded limb: swellings one after another along game points, r0 thick at the first and r1 at the last, a joint at every point: "ball" (its
    flat cheeks across the limb), "disc" (a thick flat one), None, or a list with one a point; big: a joint's radius over the limb's; beads: how
    many swellings a stretch (default by its thickness). A frame, a boom, a leg, a skid."""
    x, pts, mat, r1 = Mould(name), [V(p) for p in points], mat or m["paint"], r0 if r1 is None else r1
    lens = [(b - a).length for a, b in zip(pts, pts[1:])]
    total = max(1e-6, sum(lens))
    joints = list(joints) if isinstance(joints, (list, tuple)) else [joints] * len(pts)
    bend = V((0, 0, 0))
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        bend += (b - a).cross(c - b)
    run = 0.0
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d, n = (b - a).normalized(), beads or max(1, round(lens[i] / (2.9 * (r0 + r1) / 2)))
        prof = []
        for k in range(n):
            for t, q, c in ((0.0, 0.85, _t(0.8, 0.8)), (0.15, 0.97, _t(1.0, 0.3)), (0.60, 1.06, _t(1.10)), (0.88, 0.99, _t(1.0, 0.15))):
                s = (k + t) / n
                r = r0 + (r1 - r0) * (run + s * lens[i]) / total
                prof.append((s * lens[i], q * r * _off(0.025), c))
        prof.append((lens[i], 0.85 * (r0 + (r1 - r0) * (run + lens[i]) / total), _t(0.8, 0.8)))
        x.turned(a, d, [(t, q) for t, q, _ in prof], mat, sides, (True, True), tones=[c for _, _, c in prof], start=RNG.uniform(0, 1))
        run += lens[i]
    run = 0.0
    for i, p in enumerate(pts):
        r = (r0 + (r1 - r0) * run / total) * big
        run += lens[i] if i < len(lens) else 0
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        axis = bend.normalized() if bend.length > 1e-3 else _axes(d)[0]
        if joints[i] == "ball":
            _round(x, p, axis, r, BALL, mat, 9)
        elif joints[i] == "disc":
            _round(x, p, axis, r * 1.12, [(-0.56, 0.74, _t(1.1)), (-0.48, 0.92, _t(1.14)), (-0.3, 1.0, _t(1.05)), (0.3, 1.0, _t(1.05)), (0.48, 0.92, _t(1.14)), (0.56, 0.74, _t(1.1))], mat, 12)
    return [x.done()]


def finger(name, m, a, b, w=6.0, t=2.4, up="+y", mat=None, taper=0.72, trough=0.4):
    """A long flat thick arm from a to b, w wide and t thick at a, a little narrower at b (taper), its ends round, a shallow trough along its back
    (up says where that is). A frame's side, an arm, a leg, a skid, a rotor's arm."""
    x, a, b, mat = Mould(name), V(a), V(b), mat or m["paint"]
    ex, ey, d = _axes(b - a, up)
    long = (b - a).length
    q = min(t * 0.36, w * 0.2)

    def ring(s, kw, kt):
        ww, tt = w / 2 * kw, t / 2 * kt
        e, c = min(q, ww * 0.6, tt * 0.7), trough * tt * min(1, kw * 1.2)
        shape = [(ww, -tt + e), (ww, tt - e), (ww - e, tt), (ww * 0.50, tt), (ww * 0.34, tt - c), (-ww * 0.34, tt - c), (-ww * 0.50, tt), (-ww + e, tt), (-ww, tt - e), (-ww, -tt + e), (-ww + e, -tt), (ww - e, -tt)]
        return [a + d * s + ex * u + ey * v for u, v in shape]
    e = min(w * 0.42, long * 0.2)
    st = [(-e * 0.55, 0.50, 0.62, 0.95), (-e * 0.25, 0.80, 0.9, 1.08), (e * 0.35, 1.0, 1.0, 1.0)]
    st += [(long * f, 1 - (1 - taper) * f, 1 - (1 - taper) * 0.5 * f, _off(0.05)) for f in (0.36, 0.68)]
    k, z = taper, 1 - (1 - taper) * 0.5
    st += [(long - e * 0.35, k, z, 1.0), (long + e * 0.2, k * 0.82, z * 0.9, 1.08), (long + e * 0.5, k * 0.50, z * 0.62, 0.95)]
    side = [1.0, 1.16, 1.14, _t(1, 0.25), _t(0.9, 0.55), _t(1, 0.25), 1.14, 1.16, 1.0, _t(0.95, 0.25), UNDER, _t(0.95, 0.25)]
    x.loft([ring(s, p, r) for s, p, r, _ in st], mat, tones=[c for _, _, _, c in st], side=side)
    return [x.done()]


def _bell(x, m, at, axis, r, length, mat, sides=12):
    """One bell into a mould: its outside, the lip and the dark throat."""
    _round(x, at, axis, r, BELL, mat, sides, length, caps_mat=(None, m["hole"]), caps_tone=(0.8, 0.6))


def bell(name, m, at, axis="+z", r=4.0, length=9.0, mat=None, sides=12):
    """A bell: a collar, a waist and a flaring mouth with a fat rolled lip r wide, its throat dark; at: the middle of its back, axis: the way it opens."""
    x = Mould(name)
    _bell(x, m, at, axis, r, length, mat or m["paint"], sides)
    return [x.done()]


def bells(name, m, at, axis="+z", r=3.0, length=7.0, n=4, up=None, mat=None, block="frame", step=2.15):
    """Two, three or four bells out of one soft block: at is the middle of the block's back, r and length are one bell's."""
    x, f, mat = Mould(name), Frame(at, axis, up), mat or m["paint"]
    s = r * step / 2
    spots = {1: [(0, 0)], 2: [(-s, 0), (s, 0)], 3: [(-s, -s * 0.7), (s, -s * 0.7), (0, s * 0.95)], 4: [(-s, -s), (s, -s), (s, s), (-s, s)]}[n]
    w, h = max(abs(u) for u, _ in spots) * 2 + r * 1.75, max(abs(v) for _, v in spots) * 2 + r * 1.75
    x.rect(f, w, h, [(0, -r * 0.45), (length * 0.10, 0), (length * 0.34, 0), (length * 0.42, -r * 0.18), (length * 0.45, -r * 0.5)], m[block] if isinstance(block, str) else block, None, 2, (True, True),
           tones=[0.8, 1.05, 1.1, 1.2, _t(0.9, 0.5)], caps_tone=(0.8, _t(0.8, 0.8)))
    for i, (u, v) in enumerate(spots):
        k = _off(0.05)
        _bell(x, m, f.p(u, v, length * 0.30), f.out, r * k, length * 0.70, mat, 12)
    return [x.done()]


def discs(name, m, at, axis="+x", stack=((3.0, 1.2), (5.0, 1.8), (2.4, 2.2)), mat=None, mats=None, sides=14, soft=0.34):
    """Thick discs and hubs on one axle, one after another from at along axis: stack [(radius, thickness)], a negative radius an empty stretch of axle;
    mats: a key each. A joint, a rotor's head, a wheel's arm, the foot of a post."""
    x, f, s = Mould(name), Frame(at, axis), 0.0
    small = min(abs(r) for r, _ in stack) * 0.5
    x.turned(f.p(0, 0, 0.1), f.out, [(0, small), (sum(t for _, t in stack) - 0.2, small)], m["iron"], 8, tones=[0.8, 0.8])
    for i, (r, t) in enumerate(stack):
        if r > 0:
            e = min(t * soft, r * 0.4)
            mt = m[mats[i]] if mats and mats[i] else mat or m["paint"]
            x.turned(f.p(0, 0, s), f.out, [(0, r - e), (e * 0.35, r - e * 0.35), (e, r), (t - e, r), (t - e * 0.35, r - e * 0.35), (t, r - e)], mt, sides if r > 2 else 9,
                     tones=[_t(0.95, 0.45), _t(1.05, 0.1), 1.08, 1.08, _t(1.18), _t(1.1, 0.1)], start=RNG.uniform(0, 1), caps_tone=(_t(0.9, 0.5), _t(1.02, 0.12)))
        s += t
    return [x.done()]


def rods(name, m, a, b, n=9, r=0.8, spread=4.0, square=True, uneven=0.45, socket=True, up=None, mat=None, seed=None):
    """A bundle of n straight thick rods from a to b out of one soft socket, square or round, of unequal length (uneven: by how much the shortest falls
    short) and thickness; spread: the bundle's radius."""
    x, a, b, rng = Mould(name), V(a), V(b), random.Random(RNG.random() if seed is None else seed)
    f, long, mat = Frame(a, b - a, up), (b - a).length, mat or m["iron"]
    if socket:
        x.rect(f, spread * 2.5, spread * 2.5, [(-spread * 0.45, -spread * 0.3), (-spread * 0.2, 0), (spread * 0.35, 0), (spread * 0.6, -spread * 0.22), (spread * 0.55, -spread * 0.5)], m["paint"] if socket is True else m[socket], None, 2, (True, True),
               tones=[0.8, 1.05, 1.1, 1.2, _t(0.8, 0.7)], caps_tone=(0.8, _t(0.6, 1)))
    for i in range(n):
        ang, d = i * 2.39996 + 0.4, spread * 0.92 * math.sqrt((i + 0.5) / n)
        q, l = r * rng.uniform(0.72, 1.35), long * (1 - uneven * rng.random() ** 1.3)
        u, v = math.cos(ang) * d, math.sin(ang) * d
        x.soft = False
        if square:
            w, h = q * rng.uniform(1.5, 2.2), q * rng.uniform(1.3, 1.8)
            x.rect(Frame(f.p(u, v), f.out, f.up), w, h, [(0, 0), (l - q * 0.5, 0), (l, -q * 0.3)], mat, 0.05, 0, tones=[_t(0.6, 0.6), _t(1.0), 1.25])
        else:
            x.turned(f.p(u, v), f.out, [(0, q), (l - q * 0.5, q), (l, q * 0.6)], mat, 7, (False, True), tones=[_t(0.6, 0.6), _t(1.0), 1.25])
    return [x.done()]


def winding(name, m, at, axis="+x", r=5.0, length=11.0, frame=2, up=None, mat=None, strands=9):
    """The heart: two fat saddles of old wire bent over an iron drum, one down each flank with the drum's dark back between them, the strands running
    along them, held between two cast cheeks. at: its middle, axis: the drum's, r: the cheeks' radius, length: over the cheeks; frame: bars from cheek
    to cheek under it (0 to 2); up: where its open back looks. It is dark and greasy: put it low, between limbs or in a bay, never on show."""
    x, mat, f = Mould(name), mat or m["frame"], Frame(at, axis, up)
    half, cheek = length / 2, length * 0.17
    x.turned(f.at, f.out, [(-half * 0.8, r * 0.60), (half * 0.8, r * 0.60)], m["iron"], 12, (False, False), tones=[_t(0.75, 0.3)] * 2)
    wide = half - cheek * 0.80
    for flank in (24, 156):
        way, rings = 1 if flank < 90 else -1, []
        spans = ((-62, 0.62, 0.45, 0.72), (-40, 0.93, 0.8, 0.96), (-10, 1.08, 1.0, 1.0), (22, 1.08, 1.0, 1.0), (48, 0.94, 0.8, 0.95), (66, 0.64, 0.45, 0.70))
        for j, (a, rho, fat, w) in enumerate(spans):
            a = math.radians(flank + way * a)
            o, ring = f.across * math.cos(a) + f.up * math.sin(a), []
            for i in range(strands * 2 + 1):                    # over its back: a strand's crest, the gap beside it
                u = -1 + i / strands
                crest = (1 - abs(u) ** 3.2) * 0.30 * fat - (0.0 if i % 2 else 0.055)
                ring.append(f.at + o * r * (rho - 0.26 * fat + crest * 0.85 + RNG.uniform(-0.012, 0.012)) + f.out * wide * w * (u + RNG.uniform(-0.3, 0.3) / strands * (abs(u) < 0.95)))
            ring += [f.at + o * r * (rho - 0.62 * fat) + f.out * wide * w * u for u in (0.7, -0.7)]
            rings.append(ring)
        hue = [RNG.choice((0.55, 0.72, 0.9, 1.0, 1.1, 1.25)) for _ in range(strands)]
        x.loft(rings, m["copper"], tones=[_t(0.5, 0.7), _t(0.8, 0.35), _t(1.0, 0.1), 1.05, _t(0.85, 0.3), _t(0.5, 0.7)],
               side=[_t(hue[i // 2], 0.12) if i % 2 else _t(0.42, 0.75) for i in range(strands * 2 + 1)] + [_t(0.3, 0.9)] * 2)
    for s in (-1, 1):
        e = cheek * 0.4
        x.turned(f.p(0, 0, s * (half - cheek)), f.out * s, [(0, r * 0.90), (e * 0.8, r * 1.0), (cheek - e, r * 0.99), (cheek, r * 0.84), (cheek * 1.02, r * 0.52), (cheek * 0.84, r * 0.46), (cheek * 1.12, r * 0.38), (cheek * 1.5, r * 0.20)], mat, 12, (True, True),
                 tones=[_t(0.7, 0.5), 1.0, 1.08, 1.12, _t(1.0, 0.2), _t(0.7, 0.9), 1.05, 1.15])
    for a in {0: [], 1: [270], 2: [238, 302]}[frame]:
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        g = Frame(f.p(c * r * 0.92, s * r * 0.92), f.across * c + f.up * s, f.out)
        x.rect(g, r * 0.62, length * 1.02, [(-r * 0.14, 0), (r * 0.16, 0), (r * 0.26, -r * 0.1)], mat, r * 0.14, 1, (True, True), tones=[_t(0.8, 0.5), 1.0, 1.08])
    return [x.done()]


def vanes(name, m, frame, w=10.0, h=8.0, thick=0.8, pitch=2.0, broken=0.25, rim=True, mat=None, seed=None):
    """A lattice of thick bars in a Frame like a comb with teeth gone: upright bars at the pitch, two crossing ones, some broken short (broken: which
    share); rim: a soft bar round it. A floor, a guard, a grille."""
    x, f, mat, rng = Mould(name), frame, mat or m["iron"], random.Random(RNG.random() if seed is None else seed)
    x.soft, n = False, max(2, round(w / pitch))
    for i in range(n):
        u = -w / 2 + w * (i + 0.5) / n
        lo, hi = -h / 2, h / 2
        if rng.random() < broken:
            lo, hi = (lo, hi - h * rng.uniform(0.35, 0.62)) if rng.random() < 0.6 else (lo + h * rng.uniform(0.35, 0.62), hi)
        x.rect(f.moved(u, (lo + hi) / 2, 0), thick, hi - lo, [(0, 0), (thick * 0.8, 0), (thick, -thick * 0.18)], mat, 0.02, 0, (True, True), tones=[0.75, 1.0, 1.25])
    for v in (-h * 0.2, h * 0.2):
        x.rect(f.moved(0, v, -thick * 0.35), w, thick * 0.9, [(0, 0), (thick * 0.9, 0)], mat, 0.02, 0, (True, True), tones=[0.7, 0.95])
    if rim:
        t = thick * 1.7
        for u, v, a, b in ((0, -h / 2, w + t, t), (0, h / 2, w + t, t), (-w / 2, 0, t, h), (w / 2, 0, t, h)):
            x.rect(f.moved(u, v, -thick * 0.5), a, b, [(0, 0), (thick * 1.6, 0), (thick * 2.0, -thick * 0.4)], m["frame"], t * 0.3, 1, (True, True), tones=[_t(0.8, 0.4), 1.05, 1.25])
    return [x.done()]


def petal(name, m, root, tip, width=12.0, up="+y", cup=0.15, thick=1.0, stalk=1.3, mat=None, bend=0.12):
    """A big thick curved dish on a stalk from root to tip, hollow on the side up looks to; cup: how hollow, bend: how much it curls up along its length.
    A fin, a roof, a shade."""
    x, a, b, mat = Mould(name), V(root), V(tip), mat or m["paint"]
    ex, ey, d = _axes(b - a, up)
    long = (b - a).length
    plan = [(0.17, 0.26), (0.22, 0.52), (0.33, 0.80), (0.50, 0.98), (0.68, 1.0), (0.84, 0.84), (0.95, 0.52), (1.0, 0.24)]
    rings, tones = [], []
    for s, k in plan:
        w, rise = width / 2 * k, long * bend * (s - 0.2) ** 2 * 1.6
        q = thick * (0.8 + 0.4 * k)
        top = [(u, cup * w * u * u) for u in (1.0, 0.72, 0.36, 0.0, -0.36, -0.72, -1.0)]
        lop = lambda u: u * (1.0 + (0.16 * math.sin(s * 5.2) if u > 0 else -0.12 * math.sin(s * 6.5 + 0.6)))
        ring = [a + d * long * s + ex * lop(u) * w + ey * (v + rise) for u, v in top]
        ring += [a + d * long * s + ex * lop(u) * w * 0.98 + ey * (cup * w * u * u + rise - q * (1.0 if abs(u) < 0.9 else 0.75)) for u in (-0.96, -0.5, 0.0, 0.5, 0.96)]
        rings.append(ring)
        tones.append(_off(0.05))
    side = [1.22, _t(1.02, 0.1), _t(0.95, 0.25), _t(0.92, 0.35), _t(0.95, 0.25), _t(1.02, 0.1), 1.22, 1.1, UNDER, UNDER, UNDER, 1.1]
    x.loft(rings, mat, tones=tones, side=side)
    x.turned(a, d, [(0, stalk * 1.25), (long * 0.03, stalk * 1.35), (long * 0.07, stalk), (long * 0.20, stalk * 0.95), (long * 0.30, stalk * 0.5)], m["iron"], 9, tones=[0.8, 1.15, _t(0.9, 0.3), 1.0, 0.8])
    return [x.done()]


def terrace(name, m, at, rx, rz, thick=1.8, drips=5, mat=None, sides=22, seed=None, rim=True):
    """A thick oval plate with a fat round rim and a flat top one can walk on, whose height is at's y; its underside draws in, a few drips hang from
    its edge."""
    x, c, mat, rng = Mould(name), V(at), mat or m["paint"], random.Random(RNG.random() if seed is None else seed)
    w = [1 + 0.035 * math.sin(2 * math.tau * i / sides + 1.1) + rng.uniform(-0.02, 0.02) for i in range(sides)]
    t, small = thick, min(rx, rz)
    ring = lambda y, k, g=0.0: [c + V((math.cos(math.tau * i / sides) * ((rx + g) * k * w[i]), y, math.sin(math.tau * i / sides) * ((rz + g) * k * w[i]))) for i in range(sides)]
    e = min(0.09, 1.1 / small)
    prof = [(-1.9 * t, 0.46, _t(0.55, 0.6)), (-1.35 * t, 0.80, _t(0.62, 0.55)), (-0.85 * t, 0.95, _t(0.8, 0.45)), (-0.30 * t, 1.0, _t(1.05, 0.05))]
    prof += [(0.10 * t, 0.985, 1.22), (0.16 * t, 1 - e, 1.25), (0.02 * t, 1 - e * 1.75, _t(0.9, 0.6)), (0.0, 1 - e * 3.4, _t(1.0, 0.15))] if rim else [(-0.05 * t, 0.985, 1.18), (0.0, 1 - e, 1.12)]
    x.loft([ring(y, k) for y, k, _ in prof], mat, tones=[q for _, _, q in prof], caps_mat=(None, m["deck"]), caps_tone=(0.6, 1.15))
    for i in range(drips):
        a = math.tau * (i + rng.uniform(0.1, 0.9)) / drips
        p, l = c + V((math.cos(a) * rx * 0.93, -0.72 * t, math.sin(a) * rz * 0.93)), t * rng.uniform(1.1, 2.6)
        r = t * rng.uniform(0.36, 0.58)
        x.turned(p, (rng.uniform(-0.05, 0.05), -1, rng.uniform(-0.05, 0.05)), [(-0.2, r * 1.5), (l * 0.18, r), (l * 0.65, r * 0.62), (l, r * 0.2)], mat, 6, (False, True), tones=[_t(0.8, 0.4), _t(0.85, 0.4), _t(0.8, 0.5), 0.7])
    return [x.done()]


def eye(name, m, frame, r=2.6, mat=None, sides=12):
    """A deep round mouth with its double lip, standing out of a wall by 0.4 r (out of a casting: an opening with w = h = 2 r and r = w / 2 is deeper)."""
    x = Mould(name)
    _round(x, frame.at, frame.out, r, EYE, mat or m["paint"], sides, caps=(False, True), caps_mat=(None, m["hole"]), caps_tone=(1, 0.55), up=frame.up)
    return [x.done()]


def slot(name, m, frame, w=8.0, h=1.4, lip=1.1, mat=None, deep=0.5):
    """A narrow deep slit in a thick double lip to look out of, w by h its clear opening; it stands lip out of a wall."""
    x, mat, z = Mould(name), mat or m["paint"], lip
    x.rect(frame, w, h, [(-0.3, lip * 1.55), (z * 0.55, lip * 1.5), (z * 0.95, lip * 1.05), (z, lip * 0.75), (z * 0.62, lip * 0.42), (z * 0.66, lip * 0.12), (z * 0.4, 0), (z * 0.05 - deep * 0.2, 0)], mat, min(w, h) / 2, 3, (False, True),
           tones=[_t(0.8, 0.8), _t(1.05, 0.12), 1.2, 1.24, _t(0.8, 0.85), 1.05, _t(0.9, 0.5), _t(0.45, 1.0)], caps_mat=(None, m["hole"]), caps_tone=(1, 0.5))
    return [x.done()]


# --- wheels' guards, floors, rails, boats' and rotors' parts ----------------------------------------------------------------------------------

def guard(name, m, at, radius, width, a0=14.0, a1=166.0, mat=None, stay=None, thick=2.0):
    """The wheel's hood: one thick soft arch, inside over the tread (radius: the tyre's; at: the wheel's middle), its ends fat rolls; stay: the x of the
    body a beaded arm runs back to."""
    x, c, mat = Mould(name), V(at), mat or m["paint"]
    r0, n = radius + 0.9, 8
    rings, tones = [], []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        o, w = V((0, math.sin(a), math.cos(a))), width / 2
        k = 1.32 if i in (0, n) else 0.90 if i in (1, n - 1) else 1.08 if i == n // 2 else 1.0
        w, t = w * (1.08 if i in (0, n) else 1.0), thick * k
        q = min(t * 0.6, w * 0.4)
        shape = [(-w, 0), (-w - 0.15, t * 0.45), (-w + q, t), (-w * 0.35, t * 1.18), (w * 0.35, t * 1.18), (w - q, t), (w + 0.15, t * 0.45), (w, 0), (w * 0.4, 0.1), (-w * 0.4, 0.1)]
        rings.append([c + V((u, 0, 0)) + o * (r0 + v - (0.35 if i in (0, n) else 0)) for u, v in shape])
        tones.append(1.12 if i in (0, n) else _t(0.9, 0.45) if i in (1, n - 1) else _off(0.05))
    x.loft(rings, mat, tones=tones, side=[_t(1, 0.3), 1.0, 1.14, 1.16, 1.16, 1.14, 1.0, _t(1, 0.3), _t(0.6, 0.6), _t(0.6, 0.6)])
    parts = [x.done()]
    if stay is not None:
        top = c + V((0, radius + 0.9 + thick * 0.4, 0))
        parts += limb(f"{name}_arm", m, [(stay, top.y - 1.2, top.z), tuple(top + V((math.copysign(width * 0.3, stay - c.x), 0, 0)))], thick * 0.9, thick * 0.7, joints=("ball", None), big=1.35, mat=mat, sides=8)
    return parts


def deck(name, m, x0, x1, z0, z1, y, mat=None, thick=1.6, cells=None, **_):
    """A floor cast in slabs, its top at y: soft-edged slabs side by side with a groove of dirt between them; cells: how many across and along
    (default one every 14 units)."""
    x, mat = Mould(name), mat or m["deck"]
    x.soft = False
    nx, nz = cells or (max(1, round((x1 - x0) / 14)), max(1, round((z1 - z0) / 14)))
    wx, wz = (x1 - x0) / nx, (z1 - z0) / nz
    for i in range(nx):
        for k in range(nz):
            f = Frame((x0 + wx * (i + 0.5), y - thick, z0 + wz * (k + 0.5)), "+y")
            e, tone = 0.35, _off(0.08)
            x.rect(f, wx - 0.1, wz - 0.1, [(0, -0.5), (thick * 0.35, 0), (thick - e, 0), (thick, -e), (thick, -e - 0.9)], mat, min(wx, wz) * 0.12, 1, (True, True), tones=[UNDER, _t(0.9, 0.3), _t(1.0, 0.2), 1.2, 1.02], shade=tone, caps_tone=(UNDER, 1.0))
    return [x.done()]


def rail(name, m, points, height=6.0, spacing=10.0, size=0.5):
    """Beaded posts with one thick bar through their heads, along game points (their feet)."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            p, s = a.lerp(b, i / n), size
            x.turned(p, up, [(0, s * 2.4), (0.5, s * 2.3), (0.9, s * 1.1), (height * 0.45, s * 1.5), (height * 0.62, s * 1.0), (height - s * 1.6, s * 1.2), (height - s * 0.8, s * 1.9), (height + s * 0.8, s * 1.9), (height + s * 1.5, s * 0.9)], m["frame"], 7,
                     tones=[0.8, 1.1, _t(0.8, 0.6), 1.05, _t(0.8, 0.6), _t(0.9, 0.3), 1.15, 1.2, 1.2])
        x.pipe([a + up * height, b + up * height], size, m["iron"], 7, caps=(False, False))
    return [x.done()]


def blade(name, m, root, tip, chord, up="+y", thick=1.0, mat=None):
    """A rotor's blade from root to tip: long, flat, thick and round at its end, a shallow trough along its back, held in a beaded root."""
    a, b, x, mat = V(root), V(tip), Mould(name), mat or m["paint"]
    ex, ey, d = _axes(b - a, up)
    long = (b - a).length
    shape = ((0.5, 0.0), (0.40, 0.42), (0.12, 0.5), (0.02, 0.24), (-0.22, 0.22), (-0.32, 0.40), (-0.5, 0.08), (-0.5, -0.12), (-0.2, -0.36), (0.36, -0.42))
    ring = lambda s, c, k: [a + d * s + ex * u * c + ey * v * thick * k for u, v in shape]
    st = [(0.10, 0.30, 1.5), (0.17, 0.62, 1.3), (0.24, 1.0, 1.1), (0.55, 1.0, 1.0), (0.86, 0.94, 0.9), (0.95, 0.80, 0.85), (0.99, 0.50, 0.7), (1.0, 0.25, 0.4)]
    x.loft([ring(long * s, chord * c, k) for s, c, k in st], mat, tones=[0.9, 1.05, 1.0, _off(0.06), _off(0.06), 1.1, 1.15, 1.1], side=[1.25, 1.12, _t(1, 0.3), _t(0.9, 0.55), _t(1, 0.3), 1.1, 1.1, UNDER, UNDER, 1.0])
    s = min(chord * 0.32, thick * 1.5)
    x.turned(a, d, [(0, s * 0.85), (long * 0.015, s), (long * 0.045, s * 1.05), (long * 0.055, s * 0.8), (long * 0.075, s), (long * 0.11, s * 1.02), (long * 0.125, s * 0.78), (long * 0.18, s * 0.7)], m["iron"], 9, tones=[0.9, 1.1, 1.15, _t(0.8, 0.6), 1.05, 1.15, _t(0.8, 0.6), 0.9])
    return [x.done()]


def mark(name, m, frame, kind="bars", w=8.0, h=8.0, mat=None, lift=0.09):
    """A broad brush's worn strokes in bone paint on a flat face at frame: "bars" (two across), "bar", "stripe" (one down). On a round one it drowns."""
    x, f, mat = Mould(name), frame, mat or m["accent"]
    spans = {"bars": [(-0.42, 0.42, -0.15, -0.04), (-0.38, 0.44, 0.05, 0.16)], "bar": [(-0.42, 0.42, -0.07, 0.07)], "stripe": [(-0.09, 0.09, -0.44, 0.44)]}[kind]
    for u0, u1, v0, v1 in spans:
        long, n = kind != "stripe", 6
        for i in range(n):
            if RNG.random() < 0.10:
                continue
            j = lambda k=0.12: RNG.uniform(-k, k)
            a, b, c, d = ((u0 + (u1 - u0) * i / n) * w, (u0 + (u1 - u0) * (i + 1) / n) * w, v0 * h, v1 * h) if long else (u0 * w, u1 * w, (v0 + (v1 - v0) * i / n) * h, (v0 + (v1 - v0) * (i + 1) / n) * h)
            x.new().face([f.p(a, c + j(), lift), f.p(b, c + j(), lift), f.p(b, d + j(), lift), f.p(a, d + j(), lift)], mat, None, _off(0.12), f.out)
    return [x.done()]


# --- all together ---------------------------------------------------------------------------------------------------------------------------

finish = functools.partial(castkit.finish, casts=("Cast", "Other", "Frame", "Iron"))
