"""The Bones' frame: backbone and ribs, the tank, the saddle, the hind legs."""
import math
import random

import bpy
from mathutils import Vector, noise

from common.blendkit import cylinder, vary
from common.formkit import V, apply, bar, bolts, capped, cut, grid, lined, revolve
from vehicles.bones.form import (AXLE_Y, BEARER_Y, BEARERS, GUARD_R, HEAD_BACK, HOOK, KNEE, PEG, REAR_AXLE, REAR_BUMP, RNG, ROLL, ROLL_R, ROLL_X, SPINE, SPRING, crossing,
                                 fork_z, spring_at)
from vehicles.bones.frames import blob, cord, frames, fuse, hoop, limb, put, spline, wrap


def vertebra(name, mat, tall, wide, tris, seed):
    """A vertebra round the origin, its axis along z (+z toward the head), its back up: a waisted body, a blade tall units high leaning to the
    tail (0: a flat back, for under the saddle), two wings wide units out."""
    parts = [limb("body", [(0, 0, -0.5, 0.64, 0.58), (0, 0, -0.32, 0.55, 0.49), (0, 0, 0.0, 0.42, 0.40), (0, 0, 0.32, 0.55, 0.49), (0, 0, 0.5, 0.64, 0.58)], mat, 12, 2,
                  round_=0.12)]
    if tall > 0:
        parts += [limb("arch", [(0, 0.35, 0.12, 0.34, 0.36), (0, 0.75, -0.02, 0.24, 0.36)], mat, 8, 2, up=(0, 0, 1)),
                  limb("joints", [(0, 0.62, -0.5, 0.28, 0.15), (0, 0.66, 0.0, 0.32, 0.2), (0, 0.6, 0.48, 0.28, 0.15)], mat, 8, 2),
                  limb("blade", [(0, 0.6, 0.0, 0.17, 0.42), (0, 0.6 + tall * 0.5, -0.15, 0.11, 0.36), (0, 0.6 + tall, -0.40, 0.14, 0.33)], mat, 8, 3, up=(0, 0, 1), round_=0.3)]
    for s in (-1, 1):
        parts.append(limb("wing", [(s * 0.3, 0.2, 0.0, 0.3, 0.22), (s * (0.3 + wide * 0.6), 0.22, -0.1, 0.21, 0.14), (s * (0.4 + wide), 0.27, -0.24, 0.27, 0.16)], mat, 8, 3))
    return fuse(name, parts, mat, 0.08, tris, 2, 0.05, 0.5, seed)


def along_spine():
    """The backbone's way as (point, along to the head, up) by the length from the steering head."""
    pts = spline([(0, y, z) for y, z in SPINE], 14)
    fr = frames(pts)
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (V(b) - V(a)).length)

    def at(d):
        i = max(1, min(len(pts) - 1, next((k for k, l in enumerate(lengths) if l >= d), len(pts) - 1)))
        t = (d - lengths[i - 1]) / (lengths[i] - lengths[i - 1])
        return V(pts[i - 1]).lerp(V(pts[i]), t), -(fr[i - 1][0].lerp(fr[i][0], t)).normalized(), fr[i - 1][1].lerp(fr[i][1], t).normalized()
    return at, lengths[-1]


def backbone(m, add):
    """The vertebrae on their iron bar, one line from the steering head to the hook at the tail's end: blades on the neck and the tail, flat ones
    under the saddle. Returns the gaps between them as (z, the height of the back)."""
    b = m["bone"]
    neck = vertebra("neck_bone", b, 0.78, 0.48, 230, 1)
    flat = vertebra("flat", b, 0, 0.3, 50, 4)
    tall = vertebra("tall", b, 0.95, 0.5, 230, 6)
    small = vertebra("small", b, 0.9, 0.45, 160, 9)
    at, length = along_spine()
    d, gaps, tail = 1.0, [], [1.1, 1.2, 1.12, 1.0, 0.88]
    while d < length - 0.2:
        z = at(d)[0].z
        # The first one behind the saddle is short: the rider's back is before it.
        scale = 1.3 if z > 0.45 else 1.12 if z > -5.2 else tail.pop(0) if tail else 0.85
        kind = neck if z > 0.45 or z <= -5.2 and len(tail) == 4 else flat if z > -5.2 else tall if len(tail) > 1 else small
        p, along, up = at(d)
        side = up.cross(along)
        lean = RNG.uniform(-0.05, 0.05)
        ob = put(kind, p, side + up * lean, up - side * lean, along, scale * RNG.uniform(0.98, 1.02))
        apply(ob)
        vary(ob, RNG, (0.9, 1.0))
        add(ob)
        gap = at(d + 0.57 * scale)
        gaps.append((gap[0].z, gap[0].y + 0.92 * scale))
        d += 1.13 * scale
    for ob in (neck, flat, tall, small):
        bpy.data.objects.remove(ob)
    way = [tuple(at(length * i / 14)[0]) for i in range(15)]
    add(limb("bar", [(*p, 0.22) for p in way], m["iron"], 5, 1, round_=0.0))
    add(limb("hook", [(*way[-1], 0.22)] + [(0, y, z, r) for y, z, r in HOOK], m["iron"], 6, 2, round_=0.5))
    return gaps


def head(m, add):
    """The steering head: a forged tube with two collars, the cheeks that grip the first vertebrae, the braces down to the first ribs."""
    at = lambda y, x=0.0: (x, y, fork_z(y) - HEAD_BACK)
    add(limb("head", [(*at(1.98), 0.44), (*at(3.8), 0.44)], m["iron"], 10, 1, round_=0.0))
    for i, y in enumerate((2.12, 3.66)):
        add(hoop(f"collar{i}", at(y), V(at(3)) - V(at(1)), 0.47, 0.13, m["worn"], 10, 3))
    for side in (-1, 1):
        way = [at(3.2, side * 0.42), (side * 0.80, 3.26, 4.55), (side * 0.84, 3.14, 3.7)]
        add(limb(f"cheek{side}", [(*way[0], 0.12, 0.4), (*way[1], 0.12, 0.36), (*way[2], 0.12, 0.28)], m["iron"], 6, 1, up=(0, 1, 0.3), round_=0.25))
        add(bolts(f"cheek_bolts{side}", [((side * 0.9, 3.26, 4.45), (side, 0, 0)), ((side * 0.93, 3.17, 3.85), (side, 0, 0))], m["worn"], 0.2, 0.14))
        add(limb(f"brace{side}", [(*at(2.35, side * 0.35), 0.18), (side * 1.0, 2.05, 4.55, 0.18), (side * 1.62, 1.55, 4.05, 0.18)], m["iron"], 6, 1, round_=0.3))


# --- the ribs and the cradle --------------------------------------------------------------------------------------------------------------

# The left ribs from the backbone down (x, y, z, half width, half thickness): the one that carries, and the two open ones.
RIB_1 = [(0.42, 2.95, 3.72, 0.36, 0.30), (1.1, 2.85, 3.85, 0.40, 0.32), (1.75, 1.9, 3.86, 0.38, 0.30), (2.02, 0.5, 3.66, 0.35, 0.27), (2.05, -1.1, 3.36, 0.32, 0.25),
         (1.86, -2.5, 3.17, 0.31, 0.25), (1.5, -3.55, 3.1, 0.32, 0.26), (1.14, -4.35, 3.06, 0.33, 0.26), (0.98, -4.72, 3.04, 0.27, 0.22)]
RIB_2 = [(0.45, 2.45, 2.6, 0.34, 0.27), (1.05, 2.42, 2.66, 0.37, 0.26), (1.72, 1.8, 2.7, 0.35, 0.23), (2.05, 0.8, 2.62, 0.30, 0.20), (2.03, 0.12, 2.48, 0.25, 0.17), (1.9, -0.22, 2.38, 0.17, 0.13)]
RIB_3 = [(0.45, 1.82, 1.42, 0.33, 0.27), (1.0, 1.82, 1.46, 0.36, 0.25), (1.62, 1.35, 1.5, 0.34, 0.22), (1.95, 0.5, 1.45, 0.29, 0.19), (1.97, 0.05, 1.34, 0.24, 0.16), (1.86, -0.26, 1.26, 0.16, 0.12)]
# The left bough: its thin end ahead, along under the engine, to under the hind leg's knee.
BOUGH = [(1.66, -4.12, 3.62, 0.25), (1.68, -4.18, 2.6, 0.31), (1.70, -4.25, 0.6, 0.33), (1.71, -4.18, -1.5, 0.34), (1.79, -3.94, -2.75, 0.33), (1.84, -3.84, -3.4, 0.29)]


def ribs(m, add):
    for i, way in enumerate((RIB_1, RIB_2, RIB_3)):
        for s in (-1, 1):
            ob = limb(f"rib{i}{s}", [(s * x, y, z, a, b) for x, y, z, a, b in way], m["bone"] if i else m["old"], 6, 2, up=(0, 1, 0), rough=0.07, size=0.7, seed=s + 3 * i, round_=0.5)
            vary(ob, RNG, (0.88, 1.0))
            add(ob)


def cradle(m, add):
    """The two boughs, the first ribs lashed to their front ends, the hind legs' knees to their back ones; the two bearers slung under them."""
    for s in (-1, 1):
        ob = limb(f"bough{s}", [(s * x, y + RNG.uniform(-0.03, 0.03), z, r) for x, y, z, r in BOUGH], m["pole"], 7, 2, rough=0.10, size=0.9, seed=2.0 * s, round_=0.0)
        add(ob)
        # The stub of a cut branch.
        z = 1.3 if s > 0 else -0.6
        add(limb(f"knot{s}", [(s * 1.75, -4.1, z, 0.2), (s * 1.98, -3.84, z + 0.12, 0.15)], m["pole"], 7, 1, round_=0.0))
        for part in crossing(f"rib_tie{s}", (s * 1.21, -4.16, 3.08), (-s * 0.4, -0.9, 0), 0.26, (s * 1.68, -4.16, 3.08), (0, 0, 1), 0.31, m["raw"]):
            add(part)
        add(wrap(f"knee_tie{s}", (s * 1.88, -3.55, -3.08), (0, 0.2, -0.98), 0.54, m["raw"], 2, 0.25, 8, squash=1.2, rng=RNG))
    for i, z in enumerate(BEARERS):
        y = BEARER_Y - 0.26
        ends = 2.42 if i == 0 else 2.36
        ob = limb(f"bearer{i}", [(-ends, y - 0.02, z + 0.05, 0.24), (-1.2, y, z, 0.26), (0.3, y + 0.0, z + 0.03, 0.26), (1.4, y, z, 0.27), (ends + 0.08, y + 0.03, z - 0.04, 0.25)], m["pole"], 8, 1,
                  rough=0.05, size=0.7, seed=5.0 + i, round_=0.0)
        add(ob)
        for s in (-1, 1):
            for part in crossing(f"bearer_tie{i}{s}", (s * 1.69, -4.22, z), (0, 0, 1), 0.33, (s * 1.69, y, z), (1, 0, 0), 0.26, m["raw"]):
                add(part)


def pegs(m, add):
    """The rider's pegs: two short bones on the boughs, wound with hide."""
    x, y, z = PEG
    for s in (-1, 1):
        parts = [limb("shaft", [(s * 1.3, y - 0.05, z, 0.2), (s * 1.9, y, z, 0.17), (s * 3.0, y, z, 0.17)], m["bone"], 6, 1), blob("knuckle", (s * 3.16, y + 0.02, z), (0.22, 0.27, 0.27), m["bone"], sub=1)]
        for ob in parts:
            add(ob)
        add(wrap(f"peg_wrap{s}", (s * x, y, z), (1, 0, 0), 0.17, m["tar"], 2, 0.36, 7, rng=RNG))
        for part in crossing(f"peg_tie{s}", (s * 1.72, y - 0.02, z), (1, 0, 0), 0.2, (s * 1.72, -4.13, z), (0, 0, 1), 0.34, m["raw"], width=0.17):
            add(part)


# --- the tank -----------------------------------------------------------------------------------------------------------------------------

# The bag from its hind end: z, its middle's height, its half width and half height. SLINGS are the straps that carry it.
BAG = [(1.0, 1.02, 0.22, 0.2), (1.3, 1.0, 0.75, 0.42), (1.9, 1.08, 1.28, 0.72), (2.6, 1.28, 1.56, 0.96), (3.2, 1.5, 1.5, 1.04), (3.7, 1.68, 1.12, 0.86), (4.02, 1.82, 0.5, 0.42)]
SLINGS = (2.02, 3.22)


def bag_point(z, a, grow=0.0):
    """The skin of the tank's bag at z, a turns round it (0 the top, 0.25 the left side, 0.5 the belly)."""
    st = spline(BAG, 6)
    i = next((j for j in range(len(st) - 1) if st[j][0] <= z <= st[j + 1][0]), 0 if z < st[0][0] else len(st) - 2)
    t = min(1.0, max(0.0, (z - st[i][0]) / (st[i + 1][0] - st[i][0])))
    cy, rx, ry = (st[i][j] + (st[i + 1][j] - st[i][j]) * t for j in (1, 2, 3))
    c, d = math.cos(math.tau * a), math.sin(math.tau * a)
    x, y = d * rx * (1 - 0.10 * c), c * ry
    g = 1 - 0.08 * sum(math.exp(-((z - q) / 0.2) ** 2) for q in SLINGS)
    g *= 1 + 0.07 * noise.noise(Vector((d * 1.1, c * 1.1, z * 0.9)))
    g += grow / (math.hypot(x, y) + 1e-6)
    return (x * g, cy + y * g, z)


def tank(m, add, gaps):
    """The tank: a whole hide, tarred, sewn shut and slung under the neck, inside the ribs; its neck, corded and plugged, is the filler."""
    zs, n = [1.0, 1.15, 1.45, 1.85, 2.1, 2.6, 3.0, 3.25, 3.6, 3.85, 4.02], 16
    add(capped("bag", [[bag_point(z, k / n) for k in range(n)] for z in zs], m["tar"]))
    for s in (-1, 1):
        # The seam along its side, laced with thick thongs.
        a = 0.34 if s > 0 else 0.66
        add(limb(f"seam{s}", [(*bag_point(z, a, 0.03), 0.09, 0.13) for z in (1.25, 1.9, 2.6, 3.2, 3.8)], m["tar"], 4, 1, round_=0.0))
        for i in range(4):
            z, w = 1.6 + 0.58 * i + RNG.uniform(-0.06, 0.06), 0.05
            add(cord(f"stitch{s}{i}", [bag_point(z - 0.07, a - w, -0.03), bag_point(z, a, 0.19), bag_point(z + 0.07, a + w, -0.03)], 0.075, m["raw"], 4, 1))
    # The filler: the hide's neck between the first two ribs on the left, corded, a bone for a plug.
    add(limb("neck", [(1.05, 2.05, 3.22, 0.5), (1.42, 2.5, 3.26, 0.36), (1.6, 2.78, 3.28, 0.27), (1.72, 3.0, 3.3, 0.36)], m["tar"], 8, 2, rough=0.08, size=0.3))
    add(wrap("neck_tie", (1.6, 2.78, 3.28), (0.45, 0.85, 0.06), 0.28, m["raw"], 2, 0.13, 8, rng=RNG))
    add(limb("plug", [(1.7, 2.95, 3.3, 0.2), (1.82, 3.2, 3.32, 0.2), (1.92, 3.4, 3.34, 0.27)], m["bone"], 6, 1))
    # The slings: one broad strap each, round the bag and over the backbone between two vertebrae.
    for i, q in enumerate(SLINGS):
        z0, top = min(gaps, key=lambda g: abs(g[0] - q))
        ring = [(*bag_point(q, a, 0.05), 0.07, 0.2) for a in (0.09, 0.17, 0.25, 0.33, 0.41, 0.5, 0.59, 0.67, 0.75, 0.83, 0.91)]
        ring += [(-0.42, top - 0.1, z0, 0.07, 0.17), (0.0, top + 0.06, z0, 0.07, 0.15), (0.42, top - 0.1, z0, 0.07, 0.17)]
        add(limb(f"sling{i}", ring + [ring[0], ring[1]], m["raw"], 4, 1, up=(0, 0, 1), round_=0.0))


# --- the saddle ---------------------------------------------------------------------------------------------------------------------------

def pelt_point(u, z):
    """The pelt's top at u across (-1..1, 0 the ridge) and z: between the pommel and the cantle, under the thighs, its sides hanging behind the
    rider's legs."""
    at = lambda table: next((a + (b - a) * (z - za) / (zb - za) for (za, a), (zb, b) in zip(table, table[1:]) if za <= z <= zb), table[0][1] if z < table[0][0] else table[-1][1])
    top = at([(-5.2, 2.42), (-4.8, 2.12), (-4.2, 1.92), (-3.2, 1.76), (-2.3, 1.66), (-1.5, 1.62), (-0.6, 1.72)])
    thigh = at([(-5.2, 2.2), (-4.3, 1.78), (-3.3, 1.6), (-2.4, 1.28), (-0.6, 1.2)])
    out = at([(-5.2, 1.86), (-4.1, 2.02), (-3.0, 1.9), (-2.2, 1.66), (-0.6, 1.5)])
    low = at([(-5.2, 0.95), (-4.75, 0.25), (-4.3, -0.55), (-3.85, -0.7), (-3.4, -0.35), (-2.9, -0.45), (-2.4, -0.2), (-1.9, 0.12), (-1.2, 0.28), (-0.6, 0.62)])
    half = [(0.0, top + 0.05), (0.7, top), (1.2, thigh), (out - 0.1, thigh - 0.42), (out, (thigh + low) / 2), (out - 0.08, low)]
    k = min(0.9999, abs(u)) * 5
    i = int(k)
    x, y = (half[i][j] + (half[i + 1][j] - half[i][j]) * (k - i) for j in (0, 1))
    return (math.copysign(x, u) if u else 0.0, y, z)


def saddle(m, add):
    """A saddle of the old kind: a wooden tree (pommel, cantle, the two boards between them) and a short-haired pelt laid over it, laced to the
    cantle."""
    arch = lambda outline, z, thick, lean: capped("arch", [[(x, y, z + dz + (y - 1.5) * lean) for x, y in outline] for dz in (0.0, thick)], m["pole"])
    pommel = [(-1.05, 0.95), (-0.98, 1.4), (-0.6, 1.95), (-0.36, 2.42), (-0.2, 2.62), (0.2, 2.62), (0.36, 2.42), (0.6, 1.95), (0.98, 1.4), (1.05, 0.95), (0.72, 0.95), (0.55, 1.4), (0.0, 1.62), (-0.55, 1.4), (-0.72, 0.95)]
    cantle = [(-1.7, 1.2), (-1.72, 1.75), (-1.5, 2.4), (-0.95, 2.88), (0.0, 3.05), (0.95, 2.88), (1.5, 2.4), (1.72, 1.75), (1.7, 1.2), (1.2, 1.2), (1.05, 1.75), (0.7, 2.2), (0.0, 2.36), (-0.7, 2.2), (-1.05, 1.75), (-1.2, 1.2)]
    add(arch(pommel, -0.72, 0.36, 0.12))
    add(arch(cantle, -5.32, 0.32, -0.16))
    for s in (-1, 1):
        rows = [[(s * x, y, z) for x, y in ((0.72 + o, 1.5 + h), (1.45 + o, 0.98 + h), (1.38 + o, 0.86 + h), (0.65 + o, 1.38 + h))] for z, o, h in ((-0.62, -0.2, -0.2), (-2.0, -0.1, -0.12), (-3.4, 0.05, 0.05), (-4.4, 0.2, 0.25), (-5.35, 0.28, 0.5))]
        add(capped(f"tree_board{s}", rows, m["pole"]))
    zs = [-5.14, -4.8, -4.5, -4.2, -3.85, -3.5, -3.1, -2.7, -2.25, -1.8, -1.3, -0.72]
    us = [-1, -0.88, -0.72, -0.58, -0.42, -0.2, 0, 0.2, 0.42, 0.58, 0.72, 0.88, 1]
    rows = []
    for z in zs:
        row = []
        for u in us:
            x, y, zz = pelt_point(u, z)
            k = 0.05 * noise.noise(Vector((x * 1.4, y * 1.4, z * 1.4)))
            edge = max(0.0, abs(u) - 0.8) * 5
            row.append((x + math.copysign(k * (1 + 2 * edge), u or 1), y + k + edge * 0.14 * noise.noise(Vector((z * 2.6, u, 9.0))), zz))
        rows.append(row)
    # Turned, so that the hair runs down its sides.
    rows = [list(r) for r in zip(*rows)]
    add(lined(grid("pelt", rows, m["pelt"], 0.14, outward=(0, -1.5, -2.9), tile=m["pelt"]["tile"]), m["raw"], m["raw"]))
    for i, x in enumerate((-1.25, -0.75, -0.25, 0.25, 0.75, 1.25)):
        y = 2.36 - 0.2 * abs(x) ** 2 * 0.5
        add(cord(f"cantle_lace{i}", [(x, y - 0.32, -4.92), (x, y + 0.12, -5.0), (x * 1.02, y + 0.18, -5.24), (x * 1.02, y - 0.12, -5.44)], 0.075, m["raw"], 4, 1))


# --- the back -----------------------------------------------------------------------------------------------------------------------------

def hips(m, add):
    """The pelvis behind the saddle: the backbone's own bone, two wings, the sockets of the legs and the two prongs over the wheel."""
    b = m["old"]
    parts = [limb("sacrum", [(0, 1.45, -4.95, 0.55, 0.45), (0, 1.9, -5.6, 0.8, 0.5), (0, 2.5, -6.2, 0.5, 0.42)], b, 10, 3)]
    for s in (-1, 1):
        parts += [limb("neck", [(s * 0.3, 1.85, -5.5, 0.55), (s * 1.05, 1.6, -5.7, 0.42), (s * 1.52, 0.66, -5.85, 0.6)], b, 10, 3),
                  limb("wing", [(s * 0.95, 1.5, -5.7, 0.36, 0.3), (s * 1.42, 2.0, -5.8, 0.52, 0.2), (s * 1.72, 2.62, -5.95, 0.6, 0.16), (s * 1.82, 2.95, -6.0, 0.42, 0.14)], b, 10, 3, up=(s, 0, 0)),
                  limb("prong", [(s * 1.42, 0.65, -6.05, 0.42), (s * 1.38, 1.05, -6.7, 0.3), (s * 1.24, 1.55, -7.4, 0.29), (s * 1.1, 1.85, -7.75, 0.4)], b, 10, 3)]
    ob = fuse("hips", parts, b, 0.11, 520, 3, 0.07, 0.8, 5.0)
    add(ob)


def band(name, m, at, way, across, along):
    """An iron band round the mouth of a sleeve: its half widths across x and square to that."""
    return hoop(name, tuple(V(at) - V(way).normalized() * 0.03), tuple(way), along - 0.02, 0.08, m["iron"], 11, 3, (across - 0.02) / (along - 0.02))


def hind_legs(m, add):
    """What stands fast of the beast's crouching hind legs: the thighs from the pelvis down to the knees on the boughs' ends, and behind each a horn
    lashed under the pelvis, for the spring to slide in."""
    b = m["old"]
    x, y, z = KNEE
    for s in (-1, 1):
        thigh = [limb("shaft", [(s * 1.62, 0.35, -5.8, 0.5), (s * 1.77, -0.6, -5.22, 0.38), (s * 1.87, -1.7, -4.5, 0.34), (s * 1.9, -2.6, -3.92, 0.4), (s * x, -3.15, -3.55, 0.5)], b, 10, 4),
                 blob("ball", (s * 1.55, 0.42, -5.85), (0.55, 0.55, 0.55), b), blob("spur", (s * 2.0, 0.2, -5.95), (0.3, 0.45, 0.4), b),
                 blob("knuckle_a", (s * (x - 0.24), y + 0.12, z), (0.3, 0.46, 0.5), b), blob("knuckle_b", (s * (x + 0.24), y + 0.12, z), (0.3, 0.46, 0.5), b)]
        ob = fuse(f"thigh{s}", thigh, b, 0.1, 225, 3, 0.07, 0.6, 2.0 + s)
        vary(ob, RNG, (0.9, 1.0))
        add(ob)
        add(cylinder(f"knee_pin{s}", (s * (x + 0.02), y, z), 0.17, 1.3, m["iron"], axis="x", segments=8, bevel=0.0))
        add(cylinder(f"knee_nut{s}", (s * (x + 0.64), y, z), 0.32, 0.2, m["worn"], axis="x", segments=6, bevel=0.0))
        root, mouth = SPRING[3], SPRING[1]
        horn = [(*spring_at(root + (mouth - root) * t, s), r) for t, r in ((0, 0.38), (0.35, 0.43), (0.7, 0.47), (1.0, 0.51))]
        add(limb(f"spring_horn{s}", horn, m["horn"], 9, 3, rough=0.06, size=0.4, seed=2.0 + s, round_=0.0))
        end = V(spring_at(mouth, s))
        way = (end - V(spring_at(mouth + 2, s))).normalized()
        add(band(f"horn_mouth{s}", m, end, way, 0.5, 0.5))
        add(limb(f"horn_dark{s}", [(*end, 0.46), (*(end + way * 0.05), 0.46)], m["hole"], 9, 1, round_=0.0))
        add(wrap(f"horn_tie{s}", spring_at(47.5, s), V(spring_at(48.5, s)) - V(spring_at(46.5, s)), 0.42, m["raw"], 1, 0.4, 9, rng=RNG))
    # The hide boot over the joint the drive shaft swings in.
    add(limb("boot", [(-0.92, -2.79, -2.72, 0.27), (-0.92, -2.8, -2.95, 0.35), (-0.92, -2.8, -3.2, 0.35), (-0.93, -2.82, -3.42, 0.25)], m["tar"], 7, 2, round_=0.0))


def build_arm(m):
    """What goes down with the rear axle, swinging about the knees: the shins with their heels, the hock irons, the axle, the springs' stacks of hide
    discs on the heels, as long as the longest forks draw them out of their horns, and the drive shaft with its bevel box on the hub."""
    parts, rng = [], random.Random(6)
    add = parts.append
    b = m["old"]
    x, y, z = KNEE
    for s in (-1, 1):
        shin = [limb("shaft", [(s * x, y, z, 0.42), (s * 1.86, -3.37, -4.1, 0.33), (s * 1.78, -3.22, -5.2, 0.3), (s * 1.68, -3.1, -6.3, 0.4), (s * 1.62, -3.06, -6.9, 0.45)], b, 10, 4),
                limb("heel", [(s * 1.62, -2.92, -7.0, 0.42), (s * 1.63, -2.6, -7.42, 0.36), (s * 1.63, -2.36, -7.72, 0.4)], b, 8, 3)]
        ob = fuse(f"shin{s}", shin, b, 0.1, 205, 3, 0.07, 0.6, 6.0 + s)
        vary(ob, rng, (0.9, 1.0))
        add(ob)
        add(limb(f"hock_iron{s}", [(s * 1.69, -3.09, -6.4, 0.51), (s * 1.62, -3.09, -6.95, 0.52), (s * 1.62, -3.12, -7.32, 0.45), (s * 1.62, -3.12, -7.44, 0.3)], m["iron"], 8, 1, round_=0.0))
        add(cylinder(f"axle_nut{s}", (s * 2.16, AXLE_Y, REAR_AXLE[2]), 0.36, 0.22, m["worn"], axis="x", segments=6, bevel=0.0))
        low, high, n = SPRING[0], SPRING[2], 7
        discs = []
        for k in range(n):
            a, step, r = low + (high - low) * k / n, (high - low) / n, 0.42 - 0.08 * k / n + 0.02 * math.sin(k * 2.1 + s)
            discs += [(a + 0.02 * step, 0.28), (a + 0.2 * step, r), (a + 0.84 * step, r)] if k % 2 else [(a + 0.05 * step, 0.28), (a + 0.52 * step, r + 0.02)]
        add(limb(f"spring{s}", [(*spring_at(a, s), r) for a, r in [(low - 1, 0.4)] + discs + [(high, 0.29)]], m["tar"], 7, 1, round_=0.0))
        foot = V(spring_at(low, s))
        add(revolve(f"spring_foot{s}", tuple(foot), tuple(V(spring_at(low + 2, s)) - foot), [(-0.34, 0.24), (-0.12, 0.47), (0.03, 0.47)], m["iron"], 8))
    add(cylinder("rear_axle", REAR_AXLE, 0.2, 4.3, m["iron"], axis="x", segments=8, bevel=0.0))
    # Inside the right shin.
    add(limb("shaft", [(-0.92, -2.78, -2.75, 0.17), (-1.04, -3.08, -6.6, 0.17)], m["iron"], 7, 1, round_=0.0))
    add(cylinder("bevel_box", (-1.04, AXLE_Y, REAR_AXLE[2]), 0.62, 0.46, m["worn"], axis="x", segments=10, bevel=0.0))
    add(cylinder("bevel_neck", (-1.04, -3.07, -6.3), 0.27, 0.6, m["worn"], axis="z", segments=8, bevel=0.0))
    return parts


def on_arc(centre, x, r, a):
    """The game point at x across, r from a wheel's axle at centre, a degrees round it (0 ahead, 90 up)."""
    a = math.radians(a)
    return (centre[0] + x, centre[1] + r * math.sin(a), centre[2] + r * math.cos(a))


def over_wheel(centre, r, a0, a1):
    """The way of a shoulder blade bent over a wheel (see shoulder_blade): r from the axle's place centre, from a0 to a1 degrees round it."""
    return lambda x, t, lift: on_arc(centre, x, r + lift, a0 + (a1 - a0) * t)


def shoulder_blade(name, mat, place, wide, tris, seed, left=1, ridge=1.0, hole=None):
    """A shoulder blade. place(x, t, lift) gives the game point x across it, t of the way from its socket (0) to its broad edge (1), lift out of
    its face; wide is its half width at the edge. It is a left (1) or a right one (-1), so one border is straight and the other bulges; a high
    ridge divides its outer face, a corner is broken off, a crack runs in from the edge, and hole (across, along, size) is worn through its
    thin part."""
    widths = [(0.0, 0.40), (0.1, 0.30), (0.22, 0.36), (0.5, 0.68), (0.8, 0.96), (0.93, 1.0), (1.0, 0.9)]

    def width(t):
        t = min(1.0, max(0.0, t))
        i = next(k for k in range(len(widths) - 1) if widths[k][0] <= t <= widths[k + 1][0])
        (ta, a), (tb, b) = widths[i], widths[i + 1]
        return wide * (a + (b - a) * (t - ta) / (tb - ta))

    def at(u, t, lift=0.0):
        w = width(t)
        x = u * w * (1 + 0.08 * noise.noise(Vector((t * 5, u, seed)))) + left * 0.12 * wide * math.sin(math.pi * min(1.0, t))
        bite = 0.13 * max(0.0, u * left - 0.4) / 0.6 * max(0.0, t - 0.75) / 0.25      # the broken corner
        end = 0.03 * (1 + noise.noise(Vector((u * 2.6, seed, 1.0)))) if t > 0.99 else 0
        return place(x, t * (1 - 0.07 * u * left * t) + end - bite, lift - 0.34 * u * u * w / wide)
    n, out = 14, lambda t: (V(place(0, t, 1)) - V(place(0, t, 0))).normalized()
    plate = grid("plate", [[at(-1 + k / 4, i / n) for k in range(9)] for i in range(n + 1)], mat, 0.26, outward=place(0, 0.5, -3), even=False)
    line = [(0.02, 0.1), (0.1, 0.62), (0.28, 0.68), (0.55, 0.46), (0.88, 0.1)]
    parts = [plate, limb("ridge", [(*at(-0.18, t, h * 0.42 * ridge), 0.12, 0.1 + h * 0.6 * ridge) for t, h in line], mat, 8, 3, up=out(0)),
             limb("lip", [(*at(-0.18, t, h * 0.92 * ridge), 0.22, 0.13) for t, h in line[:4]], mat, 8, 3, up=out(0)),
             blob("socket", place(0, 0, 0.02), (0.6, 0.42, 0.42), mat)]
    for u in (-0.97, 0.97):
        parts.append(limb("border", [(*at(u, t, -0.05), 0.17) for t in (0.08, 0.3, 0.55, 0.74 if u * left > 0 else 0.95)], mat, 8, 3))
    ob = fuse(name, parts, mat, 0.105, tris, 2, 0.06, 0.6, seed)
    cuts = [limb("crack", [(*at(u, t), 0.05, 0.6) for u, t in ((0.12, 0.99), (0.2, 0.9), (0.12, 0.82), (0.24, 0.72))], mat, 4, 1, up=out(0.8), round_=0.0)]
    if hole:
        u, t, size = hole
        c, o = V(at(u, t)), out(t)
        x = (V(place(1, t, 0)) - V(place(0, t, 0))).normalized()
        y = o.cross(x)
        ring = [(size * (1 + 0.45 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, seed)))), a) for a in (math.tau * k / 9 for k in range(9))]
        rows = [[tuple(c + o * h + (x * math.cos(a) * 0.75 + y * math.sin(a) * 1.25) * q) for q, a in ring] for h in (-0.7, 0.7)]
        cuts.append(capped("hole", rows, mat))
    return cut(ob, *cuts, solver="MANIFOLD")


def rear_guard(m, add):
    """A shoulder blade over the rear wheel, its neck under an iron strap between the pelvis's prongs."""
    add(shoulder_blade("rear_blade", m["old"], over_wheel(REAR_BUMP, GUARD_R, 92, 150), 1.45, 340, 4.0, ridge=0.5, hole=(0.45, 0.72, 0.26)))
    add(bar("guard_strap", (-1.42, 1.98, -7.62), (1.42, 1.98, -7.62), 0.5, 0.16, m["iron"], up=(0, 1, -0.25), edge=0.03))
    for s in (-1, 1):
        add(wrap(f"guard_tie{s}", (s * 1.17, 1.72, -7.55), (0, 0.5, -0.87), 0.36, m["raw"], 2, 0.24, 8, rng=RNG))


def bedroll(m, add):
    """A blanket rolled up on the rear shoulder blade, two broad straps round it down to the pelvis."""
    cx, cy, cz = ROLL

    def turn(x, a, r):
        r *= (0.88 if abs(x) == 0.45 else 1.0) * (1 + 0.05 * noise.noise(Vector((x * 2, math.cos(a) * 1.2, math.sin(a) * 1.2))))
        return (cx + x * ROLL_X, cy + r * math.sin(a), cz + r * math.cos(a))
    lines = (-0.96, -0.82, -0.72, -0.57, -0.45, -0.33, 0.33, 0.45, 0.57, 0.72, 0.82, 0.96)
    rows = [[turn(x, math.tau * k / 12, ROLL_R * (0.96 if abs(x) == 0.96 else 1.0)) for k in range(12)] for x in lines]
    for i, (a, b) in enumerate(((0, 1), (1, 2), (2, 9), (9, 10), (10, 11))):
        add(grid(f"bedroll{i}", rows[a:b + 1], m["stripe" if i in (1, 3) else "cloth"], closed=True, outward=ROLL))
    for s in (-1, 1):
        add(revolve(f"roll_dark{s}", turn(s * 0.9, 0, 0), (s, 0, 0), [(0.0, ROLL_R * 0.95), (0.02, 0.02)], m["hole"], 12, caps=False))
        n = 18
        way = [(math.tau * (2.2 * i / n + 0.35) * s, 0.16 + (ROLL_R * 0.93 - 0.16) * i / n) for i in range(n + 1)]
        edge = [[(cx + x * ROLL_X * (1 + 0.03 * noise.noise(Vector((i * 0.4, s, 5)))), cy + r * math.sin(a), cz + r * math.cos(a)) for i, (a, r) in enumerate(way)] for x in (s * 0.9, s * 1.0)]
        add(grid(f"roll_edge{s}", edge, m["cloth"], 0.15, outward=ROLL, even=False))
    for s in (-1, 1):
        x = s * 0.45 * ROLL_X
        ring = [(x + 0.03 * math.sin(3 * a), cy + (ROLL_R * 0.93) * math.sin(a), cz + (ROLL_R * 0.93) * math.cos(a), 0.16, 0.07) for a in (math.tau * k / 9 for k in range(10))]
        add(limb(f"roll_strap{s}", ring, m["raw"], 4, 1, up=(0, 0, 1), round_=0.0))
        add(limb(f"roll_stay{s}", [(x, cy + 0.3, cz + ROLL_R * 0.95, 0.16, 0.07), (s * 1.1, 2.15, -7.4, 0.16, 0.07), (s * 1.22, 1.5, -7.1, 0.16, 0.07)], m["raw"], 5, 2, up=(0, 1, 1), round_=0.0))


def build_body(m):
    parts = []
    add = parts.append
    gaps = backbone(m, add)
    head(m, add)
    ribs(m, add)
    cradle(m, add)
    pegs(m, add)
    tank(m, add, gaps)
    saddle(m, add)
    hips(m, add)
    hind_legs(m, add)
    rear_guard(m, add)
    bedroll(m, add)
    return parts
