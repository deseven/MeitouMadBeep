"""The Cicada's gondola (build_cicada.py draws the bag in its net): a deck of planks on the stripped ribs of some ancient wing, clinging to a long
pole under the bag with six thin jointed legs, as an insect clings to a branch; the thin shell of a capsule at its bow for a cabin, a hide laced
over the quarter it has lost; rails of rope, a slatted pocket for a turret at each corner; the engines bare on two beams under the pole's stern, held
as the deck is.

Game vehicle space (units of 10 cm; x across, y up, z forward). What the code measures by (MadBeepMod's Cicada): the deck at y 3 inside x +-23,
the ramp's hinge at (0, 3, -80), the pockets' openings z 28 to 48 and -76 to -56 out to x +-39, the seats, the lamp, the engines' mounts, the
tanks, the exhaust.
"""
import math
import os
import random

import bmesh
import numpy as np
from mathutils import Vector, noise

import formkit as fk
from blendkit import TEX_DIR, B, cylinder, hull, mesh_object, steering_wheel, tiled_material, vary, write_png

DECK, GROUND = 3.0, -4.5
# The pockets: their middles' z, half their length, the turret nodes' x.
POCKETS, POCKET_H, NODE_X = (38.0, -66.0), 10.0, 34.0
# The seats' points (MadBeepMod's): the pilot, the co-pilot, the navigator.
SEATS = ((0.0, DECK, 66.0), (-13.0, DECK, 55.0), (13.0, DECK, 55.0))
# The lamp's glass on its stalk off the bow (MadBeepMod's light).
LAMP = (13.0, 5.4, 85.0)
# The legs on each side: the z of the foot on the deck's edge, of the knee and of the claws on the pole.
LEGS = ((52.0, 57.5, 84.0), (-2.0, -3.0, -6.0), (-51.0, -55.0, -95.0))
FOOT, KNEE = (26.6, 1.7), (32.4, 24.0)
# The thin rim round the deck: its half width and height, and its way round the bow (the left half).
RIM_X, RIM_Y, RIM_R = 26.4, 1.45, 0.5
BOW = ((RIM_X, 50.0), (25.9, 58.0), (23.4, 67.0), (18.2, 75.4), (10.2, 81.6), (0.0, 84.2))
# The cross ribs' z, and the two spars' x.
RIBS, SPAR_X = (52.0, 27.0, -2.0, -28.0, -51.0, -77.0), 21.2
RAMP_W, RAMP_L = 30.0, 22.0
# The rails' posts along each side.
POSTS = (27.4, 13.0, -13.4, -27.6, -41.6, -55.4)
# An engine's mount on the right (the left one mirrors it): MadBeepMod's; how high its crank lies over it; the chains' plane.
ENGINE, CRANK, CHAIN_Z = (-8.8, 18.3, -166.0), 2.7, -176.0
# A fuel drum's middle on the left: MadBeepMod's tanks.
TANK = (4.4, 33.2, -139.0)

class Capsule(fk.Body):
    """The capsule's outline: below its widest it drops more squarely to the deck, ahead of its nose, so that the two at its sides have room for their
    feet."""

    def _raw(self, z, angle):
        w, y0, y1, n, dx = self.station(z)
        if math.sin(math.radians(angle)) < 0:
            n += low_corner(z)
        x, y = fk.superellipse(max(w, 1e-4), y0, max(y1, y0 + 1e-4), n, angle)
        return Vector((x + dx, y, z))


def low_corner(z):
    return 0.9 * max(0.0, min(1.0, (69.0 - z) / 6.0))


# The capsule: (z, half width, bottom, top, squareness).
POD = Capsule([(49.6, 17.0, 1.0, 21.2, 2.6), (56.0, 18.7, 0.6, 22.6, 2.6), (63.0, 18.9, 0.6, 22.9, 2.6), (70.0, 17.2, 0.8, 21.7, 2.5),
               (75.5, 13.8, 1.4, 18.9, 2.4), (79.6, 9.0, 2.9, 14.8, 2.3), (81.7, 5.2, 4.7, 11.9, 2.2), (82.7, 2.4, 6.5, 10.0, 2.0),
               (83.05, 0.05, 8.2, 8.3, 2.0)])
PORT = (18.6, 13.0, 59.0)       # the left look-out's middle
WINDOW = (11.4, 14.7, 6.2)      # the opening ahead of the pilot: half its width, its middle's height, how high it is


def crazed(n=512, cells=620):
    """The capsule's skin in art/textures, made when it isn't there: an old pale glaze, crazed in patches and browned along those cracks, calm between."""
    path = os.path.join(TEX_DIR, "crazed.png")
    if os.path.exists(path):
        return
    rng = np.random.default_rng(21)
    y, x = (np.mgrid[0:n, 0:n] / n).astype(np.float32)

    def clouds(most, waves=26):     # a soft field about 0 that repeats with the tile
        out = np.zeros_like(x)
        for _ in range(waves):
            a, b = rng.integers(-most, most + 1, 2)
            out += np.sin(math.tau * (a * x + b * y) + rng.uniform(0, math.tau)) / (1 + 0.5 * math.hypot(a, b))
        return out / out.std()

    seeds = rng.random((cells, 2))
    points = np.concatenate([seeds + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]).astype(np.float32)
    points = points[(points > -0.2).all(axis=1) & (points < 1.2).all(axis=1)]
    u, v, gap = x + 0.006 * clouds(9), y + 0.006 * clouds(9), np.empty_like(x)
    for r in range(0, n, 32):       # how much farther the second nearest seed is than the nearest: 0 on the cracks between their cells
        d = (u[r:r + 32, :, None] - points[:, 0]) ** 2 + (v[r:r + 32, :, None] - points[:, 1]) ** 2
        near = np.sqrt(np.partition(d, 1, axis=-1)[..., :2])
        gap[r:r + 32] = np.abs(near[..., 1] - near[..., 0])
    worn = np.clip(0.4 * clouds(3) + 0.2, 0, 1)
    crack = np.clip(1.2 - gap / 0.0026, 0, 1) * (0.06 + 0.5 * worn)
    brown = (np.clip(1 - gap / 0.012, 0, 1) * 0.6 + 0.4) * worn
    tone = 0.72 + 0.018 * clouds(6) + 0.012 * rng.standard_normal((n, n))
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(tone[..., None] * np.array((1.0, 0.975, 0.94)) * (1 - 0.6 * crack)[...,
            None] * (1 - brown[..., None] * np.array((0.13, 0.19, 0.27))), 0, 1)
    write_png(path, rgba)


def materials():
    """The gondola's materials: pale worn paint for what is left of the ancient machine, dark forged iron for what carries it,
    weathered timber, old hemp, sailcloth and a darker, oiled cloth."""
    crazed()
    t = tiled_material
    white, white_n = "BoneLoop_DIF_WHITE_HI.dds", "BoneLoop_NML.dds"
    return {
        "g_shell": t("GShell", "crazed.png", 24, own=True, rough=0.9, tint=(0.62, 0.585, 0.52)),
        "g_spar": t("GSpar", white, 22, white_n, rough=0.8, tint=(0.60, 0.605, 0.595)),
        "g_iron": t("GIron", white, 18, white_n, rough=0.65, tint=(0.31, 0.295, 0.275)),
        "g_steel": t("GSteel", white, 14, white_n, rough=0.6, tint=(0.45, 0.43, 0.405)),
        "g_flake": t("GFlake", "Vast_Clutter_SKin_DIF.dds", 40, "Vast_Clutter_SKin_NML.dds", rough=0.8, tint=(0.58, 0.57, 0.60)),
        "g_rust": t("GRust", "BoneLoop_DIF.dds", 14, white_n, rough=0.75, tint=(0.95, 0.92, 0.92)),
        "g_inside": t("GInside", "METAL0059.dds", 22, "METAL0059_n.dds", rough=0.85, tint=(0.17, 0.16, 0.155)),
        "g_plank": t("GPlank", "OldTimber_DIF.dds", 20, "OldTimber_NML.dds", rough=0.85, tint=(0.92, 0.80, 0.66)),
        "g_pole": t("GPole", "bough.png", 26, own=True, rough=0.97, tint=(0.52, 0.44, 0.355)),
        "g_yellow": t("GYellow", "Severe_C_25.dds", 14, "Severe_C_25_n.dds", rough=0.75, tint=(0.84, 0.67, 0.47)),
        "g_canvas": t("GCanvas", "Tiling_Cloth_diffuse.dds", 30, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.60, 0.565, 0.48)),
        "g_hide": t("GHide", "Tiling_Cloth_diffuse.dds", 23, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.45, 0.42, 0.39)),
        "g_rope": t("GRope", "rope.png", 9, own=True, rough=0.95, tint=(0.52, 0.51, 0.52)),
        "g_glass": t("GGlass", "Scratch_C_82.dds", 12, rough=0.3, bump=False, tint=(0.88, 0.82, 0.68)),
        "g_dark": t("GDark", white, 14, white_n, rough=0.9, tint=(0.14, 0.135, 0.135)),
        # What the cutters leave: raw metal (formkit's cutters take the material of this name).
        "g_cut": t("cutter", "BoneLoop_DIF.dds", 14, white_n, rough=0.8, tint=(1.0, 0.9, 0.85)),
    }


# --- forms ----------------------------------------------------------------------------------------------------------------------------------

def V(p):
    return Vector(p)


def smooth(stations, per=4):
    """More stations through the given ones: the points on a curve through them, the sizes eased from one to the next."""
    st, out = [tuple(s) for s in stations], []
    p = [V(s[:3]) for s in st]
    t = [0.0]
    for a, b in zip(p, p[1:]):
        t.append(t[-1] + max(1e-6, (b - a).length))
    slope = [(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]) / (t[min(i + 1, len(p) - 1)] - t[max(i - 1, 0)]) for i in range(len(p))]
    for i in range(len(st) - 1):
        h = t[i + 1] - t[i]
        for j in range(per):
            k = j / per
            k2, k3 = k * k, k ** 3
            q = p[i] * (2 * k3 - 3 * k2 + 1) + slope[i] * h * (k3 - 2 * k2 + k) + p[i + 1] * (3 * k2 - 2 * k3) + slope[i + 1] * h * (k3 - k2)
            e = k * k * (3 - 2 * k)
            out.append((*q, *(a + (b - a) * e for a, b in zip(st[i][3:], st[i + 1][3:]))))
    out.append(st[-1])
    return out


def loft(name, stations, mat, ref=(0, 1, 0), count=8, chamfer=0.2, flat=False, tile=None):
    """A forged bar of rounded square section: stations (x, y, z, a, b, n), a its half size across ref, b its half size along ref, n its squareness
    (2 round, 4 and more a box with round corners); its ends chamfered. flat keeps the sections upright along a path that climbs."""
    pts = [V(s[:3]) for s in stations]
    rows = []
    for i, s in enumerate(stations):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        if flat:
            d.y = 0
        d.normalize()
        v = V(ref) - d * V(ref).dot(d)
        v.normalize()
        u = d.cross(v)
        a, b, n = s[3], s[4], s[5]
        e = 2.0 / n

        def ring(c, a, b):
            out = []
            for k in range(count):
                w = math.tau * (k + 0.5) / count
                co, si = math.cos(w), math.sin(w)
                out.append(tuple(c + u * (a * math.copysign(abs(co) ** e, co)) + v * (b * math.copysign(abs(si) ** e, si))))
            return out

        cut = min(chamfer, a * 0.5, b * 0.5)
        if i == 0 and chamfer:
            rows += [ring(pts[i], a - cut, b - cut), ring(pts[i] + d * cut, a, b)]
        elif i == len(pts) - 1 and chamfer:
            rows += [ring(pts[i] - d * cut, a, b), ring(pts[i], a - cut, b - cut)]
        else:
            rows.append(ring(pts[i], a, b))
    return fk.capped(name, rows, mat, tile)


def collar(name, at, along, a, b, n, length, mat, ref=(0, 1, 0), chamfer=0.12, count=10):
    """A short band round a bar of that section at the game point at."""
    p, d = V(at), V(along).normalized()
    return loft(name, [(*(p - d * length / 2), a, b, n), (*(p + d * length / 2), a, b, n)], mat, ref, count, chamfer)


def turned(name, centre, axis, profile, mat, segments=22, a0=0.0, a1=360.0, edge=0.0):
    """A thick ring: a closed profile [(distance along axis, radius)] turned round the axis through centre."""
    u, v, w = fk._frame(axis)
    whole = abs(a1 - a0) >= 359.9
    n = segments if whole else max(3, int(segments * abs(a1 - a0) / 360))
    angles = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n if whole else n + 1)]
    rows = [[tuple(V(centre) + w * t + (u * math.cos(a) + v * math.sin(a)) * r) for a in angles] for t, r in profile]
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, whole, edge)


def line(name, points, radius, mat, sides=5, closed=False):
    """A thin round bar or a rope through game points, as many of them as its curve needs; radius a number or one for each point."""
    pts = [V(p) for p in points]
    n = len(pts)
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * n
    u, rows = None, [[] for _ in range(sides)]
    for i, p in enumerate(pts):
        a, b = (pts[i - 1], pts[(i + 1) % n]) if closed else (pts[max(i - 1, 0)], pts[min(i + 1, n - 1)])
        t = (b - a).normalized()
        if u is None:
            u = t.cross(Vector((0, 1, 0)))
            u = u if u.length > 1e-3 else Vector((1, 0, 0))
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        for k in range(sides):
            w = math.tau * k / sides
            rows[k].append(tuple(p + (u * math.cos(w) + v * math.sin(w)) * radii[i]))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, closed, 0)


# The upright rope in rope.png: the part of the texture's width it takes.
STRAND = (0.084, 0.162)


def twist(name, points, radius, mat, sides=5, closed=False, shade=1.0):
    """A rope through game points: line's shape, one laid rope of the texture wrapped once round it, its strands running on along it."""
    ob = line(name, points, radius, mat, sides, closed)
    me, own = ob.data, ob.data.attributes["uv_own"]
    tile, r = mat["tile"], radius if not isinstance(radius, (list, tuple)) else max(radius)
    wide = STRAND[1] - STRAND[0]
    round_ = 2 * sides * r * math.sin(math.pi / sides)
    for f in me.polygons:
        if len(f.loop_indices) != 4:
            continue
        uv = [own.data[i].vector.copy() for i in f.loop_indices]
        k = round(min(v[1] for v in uv) * tile / (round_ / sides))
        low = min(v[1] for v in uv)
        for i, v in zip(f.loop_indices, uv):
            side = k + (1 if v[1] > low + 1e-6 else 0)
            own.data[i].vector = (STRAND[0] + wide * side / sides, v[0] * tile * wide / round_, 1.0)
    delta = me.attributes.new("shade_delta", "FLOAT", "FACE")
    for i in range(len(me.polygons)):
        delta.data[i].value = shade - 1
    return ob


def hang(a, b, sag, n=6):
    """The points of a rope from a to b that hangs through by sag."""
    a, b = V(a), V(b)
    return [tuple(a.lerp(b, i / n) - Vector((0, 4 * sag * (i / n) * (1 - i / n), 0))) for i in range(n + 1)]


def panel(name, corners, thick, mat, bevel=0.1):
    """A plate over four (or more) game corners in order round, thick to both sides of them by half."""
    p = [V(c) for c in corners]
    n = (p[1] - p[0]).cross(p[2] - p[0]).normalized() * (thick / 2)
    return hull(name, [tuple(q + n * k) for q in p for k in (-1, 1)], mat, bevel)


def board(name, a, b, width, thick, mat, up=(0, 1, 0), edge=0.1):
    """A plank from a to b, its top along up, the timber's grain running along it."""
    ob = fk.bar(name, a, b, width, thick, mat, up=up, edge=edge)
    fk.apply(ob)
    me, tile = ob.data, mat["tile"]
    own = me.attributes["uv_own"]
    along = (B(b) - B(a)).normalized()
    top = B(up).normalized()
    side = along.cross(top).normalized()
    for f in me.polygons:
        across = side if abs(f.normal.dot(side)) < 0.7 else top
        end = abs(f.normal.dot(along)) > 0.7
        for loop in f.loop_indices:
            co = me.vertices[me.loops[loop].vertex_index].co
            own.data[loop].vector = (co.dot(side) / tile, co.dot(top) / tile, 1.0) if end else (co.dot(across) / tile, co.dot(along) / tile, 1.0)
    return ob


def pierced(name, origin, s, t, bays, thick, mat, n=8):
    """A plate with a hole through each bay, as the ancients lightened their ribs: from origin along s and up t, bays [(s from, s to, (bottom, top)
    at the first, (bottom, top) at the other, the hole's half length and half height, or None)]."""
    o, s, t = V(origin), V(s).normalized(), V(t).normalized()
    out_of, k = s.cross(t) * (thick / 2), n // 4
    bm = bmesh.new()

    def point(a, b, side):
        return bm.verts.new(B(o + s * a + t * b + out_of * side))

    for i, (s0, s1, (lo0, hi0), (lo1, hi1), hole) in enumerate(bays):
        c = [(s0, lo0), (s1, lo1), (s1, hi1), (s0, hi0)]
        edge = [(c[e][0] + (c[(e + 1) % 4][0] - c[e][0]) * j / k, c[e][1] + (c[(e + 1) % 4][1] - c[e][1]) * j / k) for e in range(4) for j in range(k)]
        outer, inner = {}, {}
        for side in (-1, 1):
            outer[side] = [point(a, b, side) for a, b in edge]
            if hole:
                cs, ct = (s0 + s1) / 2, (lo0 + hi0 + lo1 + hi1) / 4
                inner[side] = [point(cs + hole[0] * math.cos(math.radians(225) + math.tau * j / n),
                        ct + hole[1] * math.sin(math.radians(225) + math.tau * j / n), side)
                               for j in range(n)]
                for j in range(n):
                    bm.faces.new((outer[side][j], outer[side][(j + 1) % n], inner[side][(j + 1) % n], inner[side][j]))
            else:
                bm.faces.new(outer[side])
        for j in range(n):
            q = (j + 1) % n
            wall = j // k
            if wall in (0, 2) or wall == 1 and i == len(bays) - 1 or wall == 3 and i == 0:
                bm.faces.new((outer[-1][j], outer[-1][q], outer[1][q], outer[1][j]))
            if hole:
                bm.faces.new((inner[-1][j], inner[-1][q], inner[1][q], inner[1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def sheet(name, first, last, mat, sag=0.0, down=(0, -1, 0), rows=6, ripple=0.3, thick=0.16, seed=1, laces=0, scallop=0.0, ragged=0.0, outward=None):
    """A cloth between two lines of as many game points: it bellies by sag along down, a little uneven; between laces (that many along each line)
    its hem draws back by scallop; ragged frays the last line."""
    a, b = [V(p) for p in first], [V(p) for p in last]
    n, d = len(a) - 1, V(down)
    rng, out = random.Random(seed), []
    for j in range(rows + 1):
        v, row = j / rows, []
        for i, (p, q) in enumerate(zip(a, b)):
            u, x = i / n, p.lerp(q, v)
            if laces and j in (0, rows):
                f = (u * laces) % 1.0
                x += (q - p).normalized() * ((1 if j == 0 else -1) * scallop * (4 * f * (1 - f)) ** 0.7)
            if ragged and j == rows:
                x += (p - q).normalized() * ragged * rng.random()
            swing = noise.noise(Vector((u * 7 + seed, v * 1.6, seed * 3.1))) * min(1.0, 4 * v if laces else 0.4 + 2 * v)
            row.append(tuple(x + d * (sag * 16 * u * (1 - u) * v * (1 - v) + ripple * swing)))
        out.append(row)
    return fk.grid(name, out, mat, thick, outward=outward)


def wrapped(ob, z0=62.0, radius=19.0):
    """The plate with its texture wrapped round an upright axis at z0 (laid on from above where it faces up): along its own strips it would run
    together at a nose, and laid on from the front and the sides it would show an edge at the nose's shoulders."""
    me, tile = ob.data, ob.data.materials[0]["tile"]
    own = me.attributes["uv_own"]
    for f in me.polygons:
        for i in f.loop_indices:
            q = me.vertices[me.loops[i].vertex_index].co       # (-x, z, y)
            uv = (-q.x, q.y) if abs(f.normal.z) > 0.86 else (math.atan2(-q.x, q.y - z0) * radius, -q.z * 1.15)
            own.data[i].vector = (uv[0] / tile, uv[1] / tile, 1.0)
    return ob


def whole(ob, share=0.12):
    """The object without the crumbs a cut left loose: only what is joined and at least that share of its biggest piece."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    left, pieces = set(bm.faces), []
    while left:
        stack, piece = [left.pop()], []
        while stack:
            f = stack.pop()
            piece.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:
                        left.discard(g)
                        stack.append(g)
        pieces.append((sum(f.calc_area() for f in piece), piece))
    top = max((a for a, _ in pieces), default=0)
    crumbs = [f for a, piece in pieces if a < top * share for f in piece]
    if crumbs:
        bmesh.ops.delete(bm, geom=crumbs, context="FACES")
        bm.to_mesh(ob.data)
    bm.free()
    return ob


class Kit:
    """The parts as they are made: add takes one, or a list; odd parts of one material get their own place in its texture and their own shade."""

    def __init__(self, m, seed):
        self.m, self.parts, self.rng = m, [], random.Random(seed)

    def add(self, part, shade=None):
        for p in part if isinstance(part, list) else [part]:
            for mod in p.modifiers:
                if mod.type == "BEVEL":
                    mod.segments = 1        # a chamfer is enough: the weighted normals round it
            if shade:
                vary(p, self.rng, shade)
            self.parts.append(p)
        return part

    def bolts(self, name, spots, mat="g_steel", radius=0.3, height=0.22):
        self.parts.append(fk.bolts(name, spots, self.m[mat], radius, height, 5))

    def rope(self, name, points, radius=0.2, sides=5):
        return self.add(twist(name, points, radius, self.m["g_rope"], sides, shade=self.rng.uniform(0.85, 1.0)))

    def lash(self, name, at, along, radius, length=1.0):
        """A few turns of rope round something."""
        p, d = V(at), V(along).normalized()
        st = [(*(p + d * length * k), radius, radius, 2) for k in (-0.5, 0.5)]
        small = radius < 0.9
        return self.add(loft(name, st, self.m["g_rope"], (0, 1, 0) if abs(d.y) < 0.8 else (1, 0, 0), 7 if small else 8, 0 if small else 0.15,
                tile=6), (0.82, 1.0))


# --- the pole and the legs ------------------------------------------------------------------------------------------------------------------

def pole(z):
    """The pole's height and its radius at z: it bends up a little and thins toward its ends."""
    k = abs(z) / 206.0
    return 40.0 + 2.8 * k ** 3, 1.3 - 0.45 * k * k


def build_pole(g):
    """The pole the gondola clings to: lengths of old mast scarfed one into the next, an iron sleeve or a lashing over each joint."""
    zs = [-206 + 412 * i / 32 for i in range(33)]
    st = [(0.12 * math.sin(z * 0.05), pole(z)[0], z, pole(z)[1], pole(z)[1], 2.0) for z in zs]
    g.add(loft("pole", st, g.m["g_pole"], count=10, chamfer=0.4))
    for i, z in enumerate((-126.0, -42.0, 38.0, 105.0)):
        y, r = pole(z)
        g.add(collar(f"pole_sleeve{i}", (0, y, z), (0, 0, 1), r + 0.28, r + 0.28, 2, 5.0, g.m["g_iron"], count=10), (0.85, 1.0))
    for z in (-205.0, 205.0):
        y, r = pole(z)
        g.add(collar(f"pole_end{int(z)}", (0, y, z), (0, 0, 1), r + 0.25, r + 0.25, 2, 1.6, g.m["g_iron"], count=10))


def leg_lines(s, z0, zk, zc, foot=FOOT, knee=KNEE):
    """A leg on side s from its foot at z0 over its knee at zk to its claws at zc: the lower part's stations, and the upper one's."""
    (xf, yf), (xk, yk) = foot, knee
    yc, rc = pole(zc)

    def low(k, out, up):
        return s * (xf + (xk - xf) * out), yf + (yk - yf) * up, z0 + (zk - z0) * k

    def high(k, over, up):
        return s * (xk + (rc + 1.3 - xk) * over), yk + (yc - 0.1 - yk) * up, zk + (zc - zk) * k

    lower = smooth([(*low(0.0, 0.0, 0.0), 0.4, 0.48, 3), (*low(0.3, 0.42, 0.3), 0.62, 0.84, 3), (*low(0.72, 0.86, 0.72), 0.56, 0.72, 3),
            (*low(1.0, 1.0, 1.0), 0.5, 0.62, 3)], 3)
    upper = smooth([(*high(0.0, 0.0, 0.0), 0.52, 0.64, 3), (*high(0.13, 0.11, 0.38), 0.74, 1.1, 3), (*high(0.4, 0.38, 0.72), 0.62, 0.86, 3),
                    (*high(0.72, 0.70, 0.94), 0.48, 0.58, 3), (*high(1.0, 1.0, 1.0), 0.34, 0.4, 3)], 3)
    return lower, upper


def claw(g, name, s, zc):
    """Two hooked toes over the pole and a thumb under it."""
    y, r = pole(zc)
    for k, (dz, a0, a1, way) in enumerate(((-0.95, -14, 205, 1), (0.95, -14, 205, 1), (0.0, 14, 150, -1))):
        pts, radii = [], []
        for i in range(8):
            a = math.radians(a0 + (a1 - a0) * i / 7)
            big = r + 0.32 + (0.8 * (1 - i / 7) ** 3 if i < 4 else 0)
            pts.append((s * math.cos(a) * big, y + way * math.sin(a) * big, zc + dz * (0.55 + 0.45 * min(1, i / 2))))
            radii.append(0.36 * (1 - i / 7) ** 0.5 + 0.1)
        g.add(line(f"{name}_toe{k}", pts, radii, g.m["g_iron"], 6), (0.85, 1.0))


def knee_joint(g, name, at, along=(0, 0, 1), size=1.0):
    """A small joint: two round cheeks and the pin through them, the leg's two parts between."""
    c, w = V(at), V(along).normalized()
    for k, side in enumerate((-1, 1)):
        g.add(fk.revolve(f"{name}_cheek{k}", tuple(c + w * side * 0.95 * size), tuple(w * side),
                [(0, 1.75 * size), (0.42 * size, 1.75 * size), (0.6 * size, 1.45 * size)], g.m["g_steel"], 12), (0.85, 1.0))
        g.add(collar(f"{name}_pin{k}", tuple(c + w * side * 1.8 * size), tuple(w), 0.75 * size, 0.75 * size, 2, 0.7 * size, g.m["g_iron"], count=6))
    g.add(collar(f"{name}_eye", tuple(c), tuple(w), 1.45 * size, 1.45 * size, 2, 1.9 * size, g.m["g_iron"], count=12))


def build_legs(g):
    m, add = g.m, g.add
    along = (0, 0, 1)
    for i, (z0, zk, zc) in enumerate(LEGS):
        for s in (-1, 1):
            n = f"{i}{s}"
            z1 = zc + s * 2.2         # the two of a pair hold on side by side
            lower, upper = leg_lines(s, z0, zk, z1)
            add(loft(f"leg{n}", lower, m["g_iron"], along), (0.85, 1.0))
            # The foot: pinned between two lugs on the rib's end.
            for k, side in enumerate((-1, 1)):
                add(hull(f"foot_lug{n}{k}", [(s * x, y, z0 + side * z) for x,
                        y in ((24.6, 0.4), (27.9, 0.6), (28.0, 2.4), (26.9, 3.1), (25.4, 2.6)) for z in (0.85, 1.35)], m["g_steel"], 0.1),
                                (0.85, 1.0))
            add(collar(f"foot_pin{n}", (s * FOOT[0], FOOT[1], z0), along, 0.55, 0.55, 2, 3.4, m["g_iron"], count=6))
            add(collar(f"leg_band{n}", lower[6][:3], V(lower[7][:3]) - V(lower[6][:3]), lower[6][3] + 0.13, lower[6][4] + 0.13, 3, 0.8,
                    m["g_steel"], along, count=8))
            knee = (s * KNEE[0], KNEE[1], zk)
            knee_joint(g, f"knee{n}", knee, size=0.76)
            if i == 1 and s < 0:
                # Its upper part broke off by the knee: a length of crane jib does its work.
                stump = loft(f"stump{n}", upper[:4], m["g_iron"], along, 8, 0.1)
                add(stump, (0.85, 1.0))
                a, b = V(upper[2][:3]), V((s * 3.2, pole(z1)[0] - 0.4, z1))
                for p in fk.truss("jib", a, b, 1.9, 2.1, 8, 0.25, 0.14, m["g_yellow"], brace_mat=m["g_steel"], taper=0.62, sides=5):
                    add(p)
                for k, t in enumerate((0.03, 0.1)):
                    c = a.lerp(b, t)
                    g.lash(f"jib_lash{k}", tuple(c), b - a, 1.6, 0.9)
            else:
                add(loft(f"arm{n}", upper, m["g_iron"], along), (0.85, 1.0))
                for k, j in enumerate((4, 9)):
                    a, b = V(upper[j][:3]), V(upper[j + 1][:3])
                    add(collar(f"arm_band{n}{k}", tuple(a), b - a, upper[j][3] + 0.13, upper[j][4] + 0.13, 3, 0.7, m["g_steel"], along, count=8))
            claw(g, f"claw{n}", s, z1)
    # Pegs up one leg, for whoever has to get to the pole and the net.
    lower, upper = leg_lines(1, *LEGS[1][:2], LEGS[1][2] + 2.2)
    for i, j in enumerate((2, 3, 5, 6, 8)):
        p, side = V(lower[j][:3]), -1 if i % 2 else 1
        add(line(f"peg{i}", [tuple(p), tuple(p + Vector((0, 0.1, side * 2.9)))], 0.24, m["g_steel"], 5))
    for i, j in enumerate((2, 3, 4, 5, 6, 7)):
        p, side = V(upper[j][:3]), -1 if i % 2 else 1
        add(line(f"peg_up{i}", [tuple(p), tuple(p + Vector((0, 0.1, side * 2.7)))], 0.24, m["g_steel"], 5))


# --- the deck -------------------------------------------------------------------------------------------------------------------------------

def rim_line(per=4):
    """The rim's way round the bow, from the left side to the right one: (x, z)."""
    half = [(p[0], p[1]) for p in smooth([(x, z, 0.0) for x, z in BOW], per)]
    return half + [(-x, z) for x, z in half[-2::-1]]


def rim_at(z):
    """The rim's half width at z."""
    if z <= BOW[0][1]:
        return RIM_X
    pts = rim_line()
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        if za <= z <= zb and zb > za:
            return xa + (xb - xa) * (z - za) / (zb - za)
    return 0.0


def rim_y(z):
    return RIM_Y + 1.3 * max(0.0, (z - 56.0) / 28.0) ** 2


def rib_low(x):
    """A cross rib's underside at x: deep in the middle, thin at its ends."""
    return 0.75 - 2.3 * (1 - (x / 27.0) ** 2)


def build_frame(g):
    """What the deck lies on: two pierced spars, six pierced ribs across them, a thin rim round their ends, two runners on struts below."""
    m, add = g.m, g.add
    top = 2.02
    for s in (-1, 1):
        z0, z1, step = -78.4, 65.6, 4.8
        bays = [(z0 + step * i, z0 + step * (i + 1), (-0.95, 1.9), (-0.95, 1.9), (1.25, 0.95)) for i in range(round((z1 - z0) / step))]
        add(pierced(f"spar{s}", (s * SPAR_X, 0, 0), (0, 0, 1), (0, 1, 0), bays, 0.42, m["g_spar"]), (0.9, 1.0))
        add(fk.bar(f"spar_foot{s}", (s * SPAR_X, -1.0, z0 - 0.1), (s * SPAR_X, -1.0, z1 + 0.1), 1.7, 0.4, m["g_spar"], edge=0.08))
        add(fk.bar(f"spar_head{s}", (s * SPAR_X, 1.85, z0 - 0.1), (s * SPAR_X, 1.85, z1 + 0.1), 1.7, 0.36, m["g_spar"], edge=0.08))
    for i, z in enumerate(RIBS):
        xs = [-26.6 + 53.2 * k / 12 for k in range(13)]
        bays = [(a, b, (rib_low(a), top - 0.06), (rib_low(b), top - 0.06), (1.3, 0.31 * (top - (rib_low(a) + rib_low(b)) / 2))) for a,
                b in zip(xs, xs[1:])]
        add(pierced(f"rib{i}", (0, 0, z), (1, 0, 0), (0, 1, 0), bays, 0.42, m["g_spar"]), (0.88, 1.0))
        add(line(f"rib_foot{i}", [(x, rib_low(x), z) for x in xs[::2]], 0.42, m["g_spar"], 6), (0.9, 1.0))
    # Two light stringers between them, under the middle of the planks.
    for i, x in enumerate((-7.6, 7.6)):
        add(fk.bar(f"stringer{i}", (x, 1.45, -78.4), (x, 1.45, 76.0), 0.9, 1.1, m["g_plank"], edge=0.1), (0.75, 0.9))
    # The rim: a thin pipe right round, clear of the planks' ends.
    side = [(RIM_X, z) for z in (30.0, 0.0, -30.0, -60.0, -75.0)] + [(25.6, -78.0), (23.4, -79.0)]
    bow = rim_line()
    path = bow + [(-x, z) for x, z in side] + [(x, z) for x, z in side[::-1]]
    add(line("rim", [(x, rim_y(z), z) for x, z in path], RIM_R, m["g_iron"], 6, closed=True))
    # Runners like a sledge's on pairs of struts.
    for s in (-1, 1):
        add(loft(f"runner{s}", [(s * 20.0, y, z, 0.8, 0.5, 4) for y, z in ((-2.3, -77), (-3.3, -74), (-3.95, -70), (-3.95, 54), (-3.6, 58.5),
                (-2.4, 63), (-0.9, 66))],
                 m["g_iron"], flat=True))
        for i, z in enumerate((-64.5, -39.5, -14.5, 12.5, 40.0)):
            for k in (-1, 1):
                add(line(f"strut{s}{i}{k}", [(s * 20.0, -3.6, z + k * 0.7), (s * SPAR_X, -0.9, z + k * 5.2)], 0.34, m["g_iron"], 5))
            add(collar(f"strut_shoe{s}{i}", (s * 20.0, -3.7, z), (0, 0, 1), 1.0, 0.66, 4, 2.6, m["g_steel"], count=8))


def build_planks(g):
    """The deck: planks across it, no two alike, their ends short of the rim."""
    m, add, rng = g.m, g.add, g.rng
    z, i = -79.5, 0
    while z < 80.5:
        w = rng.uniform(2.7, 3.9)
        zm = z + w / 2
        most = 23.2 if any(abs(zm - p) < POCKET_H + 2 for p in POCKETS) else rim_at(zm + 1.5) - 1.9
        a, b = (min(23.1 + rng.uniform(0, 1.5), most) for _ in range(2))
        if a > 3:
            drop = rng.uniform(0, 0.08)
            add(board(f"plank{i}", (-a, 2.55 - drop, zm), (b, 2.55 - drop, zm), w, 0.9, m["g_plank"]), (0.72, 1.0))
        z += w + rng.uniform(0.28, 0.5)
        i += 1
    # The hinge's lugs, and the beam they are on.
    add(fk.bar("stern_beam", (-19.0, 0.9, -78.6), (19.0, 0.9, -78.6), 1.3, 1.5, m["g_iron"], edge=0.15))
    for k, x in enumerate((-14.4, -7.6, 7.6, 14.4)):
        add(hull(f"hinge_lug{k}", [(x + dx, y, z) for dx in (-0.6, 0.6) for y,
                z in ((2.7, -78.6), (2.7, -80.1), (1.4, -80.8), (0.3, -79.2), (0.3, -78.2))], m["g_iron"], 0.12))


def post_x(y):
    """How far out a rail's post is at y: they lean."""
    return RIM_X + 0.9 * (y - RIM_Y + 0.3) / (DECK + 9.6 - RIM_Y + 0.3)


def build_rails(g):
    """Posts on the rim with two ropes between them, a cloth laced on here and there."""
    m, add = g.m, g.add

    def post(name, x, z, high=9.6, lean=0.9):
        s = 1 if x > 0 else -1
        a, b = V((x, RIM_Y - 0.3, z)), V((x + s * lean, DECK + high, z))
        add(line(name, [tuple(a), tuple(b)], [0.42, 0.3], m["g_iron"], 6), (0.85, 1.0))
        add(collar(name + "_foot", (x, RIM_Y + 0.25, z), (0, 1, 0), 0.72, 0.72, 2, 1.7, m["g_steel"], (0, 0, 1), count=6))
        return [tuple(a.lerp(b, t)) for t in (0.52, 0.97)]

    def ropes(name, posts, sags=(0.7, 0.9)):
        for k in range(2):
            pts = []
            for p, q in zip(posts, posts[1:]):
                d = (V(q[k]) - V(p[k])).length
                pts += hang(p[k], q[k], sags[k] * d / 16, 5)[:-1]
            g.rope(f"{name}{k}", pts + [posts[-1][k]], 0.21)
            for j, p in enumerate(posts):
                g.lash(f"{name}_tie{k}{j}", p[k], (0, 1, 0), 0.52, 0.55)

    runs = {}
    for s in (-1, 1):
        runs[s] = [post(f"post{s}{i}", s * RIM_X, z, 9.6 + 0.5 * noise.noise(Vector((i * 1.7, s, 0)))) for i,
                z in enumerate(POSTS)]
        ropes(f"rail{s}", runs[s])
        # The stern: from the pocket's end round to the ramp.
        stern = [post(f"post_stern{s}{i}", s * x, z, 9.4, lean) for i, (x, z, lean) in enumerate(((RIM_X, -76.6, 0.6), (17.6, -78.9, 0.1)))]
        ropes(f"rail_stern{s}", stern)
    # What is laced on: between the ropes of two posts, down to the planks.
    for name, s, i, mat, low in (("a", 1, 3, "g_hide", 1.4), ("b", -1, 2, "g_canvas", 0.8)):
        p, q = runs[s][i], runs[s][i + 1]
        n = 12
        upper = [V(x) + Vector((s * 0.25, -0.1, 0)) for x in hang(V(p[1]).lerp(V(q[1]), 0.05), V(p[1]).lerp(V(q[1]), 0.95), 0.75, n)]
        lower = [V((s * (RIM_X + 0.7), DECK + low, u.z)) for u in upper]
        add(sheet(f"rail_cloth_{name}", upper, lower, m[mat], 0.7, (s, 0, 0), 5, 0.35, 0.16, 3 + i, 5, 0.35, 0.8, (0, 7, upper[n // 2].z)),
                (0.9, 1.0))


def build_pockets(g):
    """A slatted floor out over the rim at each corner on two pierced brackets, posts and ropes round it."""
    m, add = g.m, g.add
    for i, z in enumerate(POCKETS):
        for s in (-1, 1):
            n = f"{i}{s}"
            for k, (x, w, half) in enumerate(((24.9, 3.0, 9.8), (28.3, 3.1, 9.8), (31.7, 3.0, 9.8), (35.0, 2.9, 9.5), (37.9, 2.4, 7.2))):
                add(board(f"slat{n}{k}", (s * x, 2.56, z - half), (s * x, 2.56, z + half), w, 0.86, m["g_plank"]), (0.74, 1.0))
            for k, dz in enumerate((-6.6, 6.6)):
                xs, lo = (21.6, 26.0, 30.4, 34.6, 38.9), (-1.0, -0.9, -0.2, 0.6, 1.2)
                bays = [(xs[j], xs[j + 1], (lo[j], 2.08), (lo[j + 1], 2.08),
                        (1.35, 0.3 * (2.08 - (lo[j] + lo[j + 1]) / 2)) if j < 3 else None) for j in range(4)]
                add(pierced(f"bracket{n}{k}", (0, 0, z + dz), (s, 0, 0), (0, 1, 0), bays, 0.42, m["g_spar"]), (0.88, 1.0))
                add(line(f"bracket_foot{n}{k}", [(s * x, y, z + dz) for x, y in zip(xs, lo)], 0.36, m["g_spar"], 5))
            # The edge: a thin pipe round the three sides, its outer corners cut off.
            edge = [(26.0, -10.3), (36.0, -10.3), (39.3, -7.2), (39.3, 7.2), (36.0, 10.3), (26.0, 10.3)]
            add(line(f"pocket_edge{n}", [(s * x, 1.9, z + dz) for x, dz in edge], 0.4, m["g_iron"], 6))
            add(turned(f"pocket_node{n}", (s * NODE_X, DECK, z), (0, 1, 0), [(-0.1, 2.2), (-0.1, 2.9), (0.2, 2.8), (0.2, 2.3)], m["g_iron"], 14))
            tops = []
            for k, (x, dz) in enumerate(((27.2, -10.2), (37.7, -8.9), (37.7, 8.9), (27.2, 10.2))):
                p, q = V((s * x, 1.6, z + dz)), V((s * (x + 0.7), DECK + 8.8, z + dz * 1.05))
                add(line(f"pocket_post{n}{k}", [tuple(p), tuple(q)], [0.42, 0.3], m["g_iron"], 6), (0.85, 1.0))
                tops.append([tuple(p.lerp(q, t)) for t in (0.52, 0.97)])
            for k in range(2):
                pts = []
                for p, q in zip(tops, tops[1:]):
                    pts += hang(p[k], q[k], 0.05 * (V(q[k]) - V(p[k])).length, 4)[:-1]
                g.rope(f"pocket_rope{n}{k}", pts + [tops[-1][k]], 0.21)
                for j, p in enumerate(tops):
                    g.lash(f"pocket_tie{n}{k}{j}", p[k], (0, 1, 0), 0.52, 0.55)
            # Something to stand behind: oiled cloth on two, sailcloth on another, one with nothing.
            mat = {(0, 1): "g_canvas", (0, -1): "g_hide", (1, -1): "g_hide"}.get((i, s))
            if mat:
                a, b = V(tops[1][1]), V(tops[2][1])
                upper = [V(x) + Vector((s * 0.25, -0.1, 0)) for x in hang(a.lerp(b, 0.04), a.lerp(b, 0.96), 0.7, 12)]
                lower = [V((s * 38.9, DECK + 0.2, u.z * 0.96 + z * 0.04)) for u in upper]
                add(sheet(f"pocket_cloth{n}", upper, lower, m[mat], 0.8, (s, 0, 0), 5, 0.4, 0.16, 11 + i + s, 5, 0.35, 0.9, (s * 30, 7, z)),
                        (0.9, 1.0))


def build_rigging(g):
    """The ropes that take the deck's weight beside the legs: from each knee to the rim, from the legs' upper parts to the stern's corners, from the
    pole's fore end to the bow. All of them stay out of the deck's room."""
    for s in (-1, 1):
        for i, (_, zk, _) in enumerate(LEGS):
            top = (s * (KNEE[0] - 0.3), KNEE[1] - 1.6, zk)
            for k, z in enumerate(((66.0, 73.0), (-23.0, -12.0, 8.5, 20.0), (-44.0, -34.0))[i]):
                x = rim_at(z)
                g.rope(f"stay{i}{s}{k}", [top, (s * x, rim_y(z), z)], 0.19)
                g.lash(f"stay_tie{i}{s}{k}", (s * x, rim_y(z), z), (0, 0, 1), 0.78, 0.8)
            g.lash(f"stay_head{i}{s}", (s * KNEE[0], KNEE[1] - 1.7, zk - 0.02), (0, 1, 0), 0.95, 0.8)
        # The front pocket's outer corner. The rear one has none: a gun there swings as far as the leg.
        g.rope(f"stay_pocket{s}", [(s * (KNEE[0] - 0.2), KNEE[1] - 1.8, LEGS[0][1]), (s * 37.6, 2.2, 47.4)], 0.19)
        # The stern's corners hang from the rear legs, beside the ramp's way.
        _, upper = leg_lines(s, *LEGS[2][:2], LEGS[2][2] + s * 2.2)
        p = min(upper, key=lambda u: abs(u[2] + 79.0))
        g.rope(f"stay_stern{s}", [p[:3], (s * 25.4, 1.6, -78.0)], 0.21)
        g.lash(f"stay_stern_head{s}", p[:3], (s * -20, 8, -24), 1.0, 0.9)
        # The bow.
        g.rope(f"stay_bow{s}", [(s * 0.6, pole(116)[0] - 0.6, 116.0), (s * 10.4, rim_y(81.6), 81.6)], 0.21)
        g.lash(f"stay_bow_tie{s}", (s * 10.4, rim_y(81.6), 81.6), (s * -8, 0, 5), 0.8, 0.9)
    g.lash("stay_bow_head", (0, pole(116)[0], 116.0), (0, 0, 1), pole(116)[1] + 0.3, 1.8)


# --- the capsule ----------------------------------------------------------------------------------------------------------------------------

def nose(x, y):
    """The z of the capsule's front at x and y."""
    lo, hi = 60.0, POD.z1
    for _ in range(40):
        z = (lo + hi) / 2
        w, y0, y1, n, _dx = POD.station(z)
        if (abs(x) / w) ** n + (abs(y - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** n < 1:
            lo = z
        else:
            hi = z
    return (lo + hi) / 2


# The capsule's frames behind its seam, and its open end's outline (POD's at z 49.6).
FRAMES, SEAM, DOME = (50.9, 55.8, 60.8), 65.6, 71.0


def end_x(y):
    """The half width of the capsule's open end at y."""
    w, y0, y1, n, _dx = POD.station(49.6)
    n += low_corner(49.6) * (2 * y < y0 + y1)
    return w * max(0.0, 1 - abs((2 * y - y0 - y1) / (y1 - y0)) ** n) ** (1 / n)


def end_y(x, up=1):
    """The top (or the bottom) of the capsule's open end at x."""
    w, y0, y1, n, _dx = POD.station(49.6)
    n += low_corner(49.6) * (up < 0)
    return (y0 + y1) / 2 + up * (y1 - y0) / 2 * max(0.0, 1 - abs(x / w) ** n) ** (1 / n)


def build_pod(g):
    import bpy
    m, add, rng = g.m, g.add, g.rng
    # One thin shell: two courses of plates, the rear one's right quarter gone, and a pressed nose.
    arcs = (-46, 57), (57, 123), (123, 226)
    front = [fk.prism("window", (0, WINDOW[1], 82), (0, 0, 1), fk.slit(2 * WINDOW[0], WINDOW[2], 0.3), 14)]
    left = [fk.prism("port", PORT, (1, 0, 0), [(4.7 * math.cos(math.tau * k / 20), 4.7 * math.sin(math.tau * k / 20)) for k in range(20)], 6)]
    lined = dict(inside=m["g_inside"], rim=m["g_rust"])
    for i, (z0, z1) in enumerate(((50.0, SEAM), (SEAM, DOME))):
        for k, (a0, a1) in enumerate(arcs):
            if (i, k) == (0, 2):
                continue
            p = POD.skin(f"shell{i}{k}", m["g_shell"], z0 + 0.12, z1 - 0.12, a0 + 0.35, a1 - 0.35, 0.5, rng.uniform(-0.05, 0.1), dz=2.4, da=7.4,
                    **lined)
            add(whole(fk.cut(p, *left, keep=True)) if (i, k) == (0, 0) else p, (0.9, 1.0))
    # The nose's rings lie closer together toward its end.
    rings = (DOME + 0.12, 73.0, 74.8, 76.4, 77.8, 79.1, 80.2, 81.2, 82.0, 82.55, 82.87, 83.0, 83.04)
    rows = [[POD.at(z, 360 * k / 32, 0.04) for k in range(32)] for z in rings] + [[(0.0, 8.25, POD.z1 + 0.04)] * 32]
    nose_shell = fk.lined(fk.grid("nose", rows, m["g_shell"], 0.45, closed=True, outward=(0, 9, 76)), **lined)
    whole(fk.cut(nose_shell, *front, keep=True))
    add(wrapped(nose_shell), (0.9, 1.0))
    for tool in front + left:
        bpy.data.objects.remove(tool)
    # Its ribs and stringers, thin.
    for i, z in enumerate(FRAMES + (SEAM, DOME)):
        add(POD.rib(f"pod_rib{i}", m["g_iron"], z, 0.75, 0.7, -46 if i < 4 else 8, 226 if i < 4 else 172, -1.25, 9, 0.08), (0.85, 1.0))
    # Straps over the seams, and a rolled lip at its open end.
    add(POD.rib("pod_strap", m["g_iron"], SEAM, 1.1, 0.32, -44, 224, 0.05, 7, 0.08), (0.85, 1.0))
    add(POD.rib("pod_lip", m["g_iron"], 50.3, 1.0, 1.1, -46, 226, -0.75, 7, 0.15), (0.9, 1.0))
    g.bolts("pod_bolts", [(POD.at(SEAM, a, 0.36), POD.normal(SEAM, a)) for a in (-20, 12, 40, 72, 108, 150, 180, 206)], radius=0.26, height=0.18)
    pod_hide(g)
    pod_end(g)
    # The window ahead of the pilot: a lip over it, a sill, two bars, all lying on the shell.
    half, mid, high = WINDOW
    for name, y, a, b, reach in (("lip", mid + high / 2 + 0.15, 0.7, 0.26, half + 0.4), ("sill", mid - high / 2 - 0.1, 0.5, 0.26, half + 0.1)):
        st = [(x, y, nose(x, y) + 0.1, a, b, 4) for x in (reach * math.sin(math.pi / 2 * (k - 6) / 6) for k in range(13))]
        add(loft(name, st, m["g_iron"], flat=True), (0.9, 1.0))
    for k, x in enumerate((-4.3, 3.9)):
        ys = [mid + (high + 0.4) * (i / 5 - 0.5) for i in range(6)]
        add(line(f"window_bar{k}", [(x, y, nose(x, y) - 0.35) for y in ys], 0.33, m["g_iron"], 6), (0.9, 1.0))
    # One sheet of other iron, bolted on low on its right.
    add(POD.skin("nose_patch", m["g_steel"], 70.4, 77.8, 181, 216, 0.22, 0.32, dz=1.9, da=7), (0.9, 1.0))
    spots = ((71.0, 183.5), (71.0, 198), (71.0, 213), (74.2, 183.5), (74.2, 213.5), (77.2, 184), (77.2, 198), (77.2, 213))
    g.bolts("nose_patch_bolts", [(POD.at(z, a, 0.36), POD.normal(z, a)) for z, a in spots], "g_iron", 0.27, 0.18)
    # The left look-out: a ring let into the shell, flaked paint over rust, a cross of iron in it.
    ax = (1, 0.0, 0.03)
    add(turned("port_ring", PORT, ax, [(-0.9, 4.5), (-0.9, 5.7), (0.5, 5.9), (1.1, 5.5), (1.1, 4.8), (0.4, 4.4)], m["g_flake"], 24, edge=0.08))
    g.bolts("port_bolts", [((PORT[0] + 0.95, PORT[1] + 5.15 * math.sin(math.tau * k / 8), PORT[2] + 5.15 * math.cos(math.tau * k / 8)),
            ax) for k in range(8)], radius=0.26)
    for k, (dy, dz) in enumerate(((4.6, 0.0), (0.0, 4.6))):
        add(line(f"port_bar{k}", [(PORT[0] + 0.1 + 0.3 * k, PORT[1] + w * dy, PORT[2] + w * dz) for w in (-1, 1)], 0.3, m["g_iron"], 6))
    # On its roof a roll of sailcloth under two lashings.
    rolled(g, "roof_roll", (-7.6, 23.6, 56.2), (6.8, 23.9, 55.0), 1.35, "g_canvas", 2)


def pod_hide(g):
    """What stands in for the capsule's missing quarter: a hide drawn taut over its ribs, laced to the roof's plate, held under an iron strip at either
    end."""
    m, add = g.m, g.add
    z0, z1, laces, ribs = 49.9, 64.95, 6, (49.9,) + FRAMES[1:] + (64.95,)

    def lift(z, a):
        i = max(k for k in range(len(ribs) - 1) if ribs[k] <= z + 1e-6)
        t = (z - ribs[i]) / (ribs[i + 1] - ribs[i])
        held = min(1.0, abs(a - 122.0) / 9)
        skirt = min(1.0, max(0.0, (a - 196.0) / 16))        # it stands off a little at the deck
        return 0.42 + 0.3 * skirt - 1.15 * (4 * t * (1 - t)) ** 0.65 * held * (1 - skirt) + 0.1 * noise.noise(Vector((z * 0.5, a * 0.09, 3)))

    rows = []
    for i in range(16):
        row = []
        for j in range(25):
            t = j / 24
            hem = 121.0 + 2.0 * (4 * (t * laces % 1.0) * (1 - t * laces % 1.0)) ** 0.7
            a = hem + (226.5 - hem) * i / 15
            z = z0 + (z1 - z0) * t
            row.append(POD.at(z, a, lift(z, a)))
        rows.append(row)
    add(fk.grid("pod_hide", rows, m["g_hide"], 0.2, outward=(0, 11, 58)), (0.92, 1.0))
    for k, (z, w) in enumerate(((50.4, 0.9), (64.4, 0.9))):
        add(POD.rib(f"pod_strip{k}", m["g_iron"], z, w, 0.22, 122.5, 225, 0.42, 7, 0.06), (0.85, 1.0))
    g.bolts("pod_strip_bolts", [(POD.at(z, a, 0.62), POD.normal(z, a)) for z in (50.4, 64.4) for a in (127, 146, 165, 184, 203, 220)], radius=0.24,
            height=0.16)
    pitch = (z1 - z0) / laces
    cord, eyes = [], []
    for k in range(laces + 1):
        cord.append(POD.at(z0 + pitch * k, 122.6, 0.55))
        if k < laces:
            cord.append(POD.at(z0 + pitch * (k + 0.5), 116.6, 0.32))
            eyes.append((POD.at(z0 + pitch * (k + 0.5), 116.6, 0.08), POD.normal(60, 116.6)))
    g.rope("pod_lace", cord, 0.17, 4)
    g.bolts("pod_eyes", eyes, "g_iron", 0.34, 0.16)


def pod_end(g):
    """The capsule's open end, closed: boards to a sitting head's height either side of a doorway, a hide laced into the lip over them, a curtain in the
    doorway."""
    m, add, rng = g.m, g.add, g.rng
    door, sill, lintel = 5.3, 13.2, 17.4
    for s in (-1, 1):
        # The doorway's posts, from the deck to the lip, and the rail the boards are nailed to.
        add(loft(f"door_post{s}", [(s * door, DECK - 0.1, 49.0, 0.55, 0.55, 2), (s * door, 12.0, 49.05, 0.5, 0.5, 2),
                (s * (door + 0.1), end_y(door) - 0.2, 49.2, 0.42, 0.42, 2)], m["g_pole"], (0, 0, 1), 7, 0.1), (0.85, 1.0))
        add(board(f"door_rail{s}", (s * (door - 0.5), 11.4, 48.95), (s * (end_x(11.4) - 0.2), 11.4, 48.95), 1.4, 0.45, m["g_plank"], (0, 0, -1)),
                (0.8, 1.0))
        x = door + 0.2
        for k, w in enumerate((2.5, 2.1, 2.7, 2.3, 1.9)):
            x1 = min(x + w, 16.75)
            top = sill + rng.uniform(-0.5, 0.4)
            lo = [max(DECK + 0.05, end_y(q, -1) + 0.1) for q in (x, x1)]
            hi = [min(top + rng.uniform(-0.15, 0.15), end_y(q) - 0.1) for q in (x, x1)]
            add(panel(f"end_board{s}{k}", [(s * x, lo[0], 49.45), (s * x1, lo[1], 49.45), (s * x1, hi[1], 49.45), (s * x, hi[0], 49.45)], 0.42,
                    m["g_plank"], 0.07), (0.72, 1.0))
            x = x1 + 0.12
        g.bolts(f"end_nails{s}", [((s * q, 11.4 + dy, 48.75), (0, 0, -1)) for q, dy in ((7.0, 0.3), (9.2, -0.3), (11.5, 0.3), (14.0, -0.2))],
                "g_dark", 0.2, 0.12)
    # The hide: three pieces of one sheet, over the boards' tops and over the doorway.
    for k, (xa, xb, low) in enumerate(((-16.4, -door, sill - 1.6), (-door, door, lintel - 0.9), (door, 16.4, sill - 1.6))):
        rows = []
        for j in range(5):
            row = []
            for i in range(9):
                x = xa + (xb - xa) * i / 8
                hi = end_y(x) - 0.35
                y = low + (max(hi, low + 0.3) - low) * j / 4
                t = 4 * (i / 8) * (1 - i / 8)
                row.append((x, y, 49.02 - 0.3 * t * (4 * j / 4 * (1 - j / 4) + 0.5) - 0.14 * noise.noise(Vector((x * 0.4, y * 0.4, 5)))))
            rows.append(row)
        add(fk.grid(f"end_hide{k}", rows, m["g_hide"], 0.18, outward=(0, 12, 60)), (0.92, 1.0))
    # Its lacing round the lip.
    for k, a in enumerate(range(22, 160, 11)):
        p, q = V(POD.at(49.7, a, -1.5)), V(POD.at(50.1, a + 3.0, 0.45))
        g.rope(f"end_lace{k}", [(p.x, p.y, 48.8), (*(q * 0.75 + p * 0.25).to_tuple()[:2], 49.3), tuple(q)], 0.16, 4)
    # The curtain on its pole, not quite drawn.
    add(loft("curtain_pole", [(x, lintel + 0.02 * x, 48.6, 0.34, 0.34, 2) for x in (-door - 0.9, 0.0, door + 0.9)], m["g_pole"], (0, 0, 1), 6, 0.08),
            (0.85, 1.0))
    hem = [(door - 0.2 - (2 * door - 0.9) * i / 14, lintel - 0.25, 48.55 - 0.35 * math.sin(i * 1.9)) for i in range(15)]
    foot = [(x + 0.35 * math.sin(i * 0.9), DECK + 0.5 + 0.3 * math.sin(i * 0.7), z - 0.3 * math.sin(i * 1.9 + 0.6)) for i,
            (x, _, z) in enumerate(hem)]
    add(sheet("curtain", hem, foot, m["g_canvas"], 0.0, (0, 0, -1), 5, 0.25, 0.18, 4, 7, 0.25, 0.3, (0, 12, 60)), (0.9, 1.0))
    for i in range(0, 15, 2):
        x, _, _ = hem[i]
        add(line(f"curtain_ring{i}", [(x, lintel - 0.5, 48.6), (x, lintel - 0.35, 48.15), (x, lintel + 0.5, 48.6), (x, lintel - 0.35, 49.0)], 0.11,
                m["g_iron"], 4, closed=True))


def rolled(g, name, a, b, radius, mat, straps=3):
    """A rolled cloth or hide between two game points, lashed: its body a little uneven, its ends drawn in."""
    m, a, b = g.m, V(a), V(b)
    st = []
    for i in range(9):
        k = i / 8
        r = radius * (1 + 0.09 * noise.noise(Vector((i * 0.9, radius * 40, 6)))) * (0.84 if i in (0, 8) else 1)
        st.append((*a.lerp(b, k), r, r * 0.92, 2.2))
    g.add(loft(name, st, m[mat], (0, 1, 0) if abs((b - a).normalized().y) < 0.8 else (1, 0, 0), 10, 0.25), (0.85, 1.0))
    for i in range(straps):
        g.lash(f"{name}_strap{i}", tuple(a.lerp(b, (i + 0.6) / (straps + 0.2))), b - a, radius * 1.05, 0.5)


def build_seats(g):
    """Three chairs of hide slung in a pipe frame, the pilot's behind a wheel at a small panel."""
    m, add = g.m, g.add
    for i, (sx, sy, sz) in enumerate(SEATS):
        n = f"seat{i}"
        # The sling: the cushion's line, then up the back.
        prof = [(4.35, 3.8), (4.5, 3.2), (4.42, 1.4), (4.45, 0.0), (5.0, -0.72), (7.4, -1.05), (10.6, -1.5)]
        rows = [[(sx - 2.5 + 5.0 * k / 4, sy + y - 0.12 * (1 - (k / 2 - 1) ** 2), sz + z) for k in range(5)] for y, z in prof]
        add(fk.grid(n, rows, m["g_hide"], 0.3, outward=(sx, sy + 9, sz + 5)), (0.85, 1.0))
        for s in (-1, 1):
            x = sx + s * 2.75
            foot = sx + s * (1.9 if s * sx > 0 else 2.75)       # clear of the shell, which draws in there
            add(line(f"{n}_side{s}", [(x, sy + 4.2, sz + 4.0), (x, sy + 4.15, sz - 0.2), (x, sy + 5.0, sz - 1.0), (x, sy + 11.0, sz - 1.8)], 0.26,
                    m["g_iron"], 6))
            add(line(f"{n}_leg{s}", [(foot, sy - 0.1, sz + 3.2), (x, sy + 4.2, sz - 0.4)], 0.24, m["g_iron"], 5))
            add(line(f"{n}_legb{s}", [(foot, sy - 0.1, sz - 0.9), (x, sy + 4.2, sz + 3.4)], 0.24, m["g_iron"], 5))
        for k, (y, z) in enumerate(((4.15, 3.95), (10.9, -1.8))):
            add(line(f"{n}_cross{k}", [(sx - 2.75, sy + y, sz + z), (sx + 2.75, sy + y, sz + z)], 0.24, m["g_iron"], 5))
    # The panel under the slit, on two legs; the wheel's column, levers.
    add(hull("panel", [(x, y, z) for y, z in ((7.4, 75.4), (10.3, 74.8), (10.7, 77.0), (7.8, 77.4)) for x in (-7.4, 7.4)], m["g_spar"], 0.25))
    for s in (-1, 1):
        add(line(f"panel_leg{s}", [(s * 5.6, 2.8, 74.6), (s * 5.8, 8.2, 76.2)], 0.3, m["g_iron"], 5))
    steering_wheel(add, SEATS[0], 2.3, 0.28, m["g_iron"], m["g_steel"], 75.4, 0.3, 4)
    for i, (x, tip) in enumerate(((-5.4, 1.5), (-6.4, -0.8), (5.6, 0.6))):
        add(line(f"lever{i}", [(x, 9.5, 75.0), (x, 13.2, 74.0 - tip)], 0.2, m["g_steel"], 5))
        add(cylinder(f"lever_knob{i}", (x, 13.4, 73.9 - tip), 0.42, 0.9, m["g_hide"], axis="y", segments=8, bevel=0.15))


def lamp(g):
    """The lamp on a stalk off the bow's rim, a bucket under a hood."""
    m, add = g.m, g.add
    x, y, z = LAMP
    add(fk.revolve("lamp_bucket", (x, y, z - 3.0), (0, 0, 1), [(0, 0.7), (0.4, 1.3), (2.0, 1.65), (3.0, 1.75)], m["g_iron"], 14))
    add(turned("lamp_ring", (x, y, z), (0, 0, 1), [(-0.7, 1.6), (-0.7, 2.0), (0.3, 2.0), (0.3, 1.5)], m["g_steel"], 14))
    add(cylinder("lamp_glass", (x, y, z - 0.05), 1.55, 0.25, m["g_glass"], axis="z", segments=14, bevel=0.04))
    foot = min(rim_line(), key=lambda p: abs(p[0] - x + 0.4))
    add(line("lamp_stalk", [p[:3] for p in smooth([(foot[0], rim_y(foot[1]), foot[1]), (x + 0.5, 2.6, z - 1.4), (x, y - 1.2, z - 2.0)], 3)], 0.32,
            m["g_iron"], 6))


# --- the drive ------------------------------------------------------------------------------------------------------------------------------

def chain(g, name, a, ra, b, rb, z):
    """A chain round two wheels in the plane z: a thin band, the tangents outside."""
    m = g.m
    (xa, ya), (xb, yb) = a, b
    d = math.hypot(xb - xa, yb - ya)
    way, lean = math.atan2(yb - ya, xb - xa), math.acos((ra - rb) / d)
    pts = []
    for (cx, cy), r, w0, w1 in (((xa, ya), ra, way + lean, way + math.tau - lean), ((xb, yb), rb, way - lean, way + lean)):
        for k in range(9):
            w = w0 + (w1 - w0) * k / 8
            pts.append((cx + math.cos(w) * r, cy + math.sin(w) * r, z))
    g.add(fk.sweep(name, pts, [(-0.14, -0.45), (0.14, -0.45), (0.14, 0.45), (-0.14, 0.45)], m["g_dark"], closed=True, up=(0, 0, 1)))


def build_drive(g, propeller, exhaust):
    """The engines' place: two pierced beams hung from the pole by four thin legs, an engine bare on either end of them (the slots draw those), a chain
    from each to the propeller's shaft in the middle; two fuel drums slung from the pole ahead of them."""
    m, add = g.m, g.add
    px, py, pz = propeller
    ex, ey, ez = ENGINE
    reach, along = 15.2, (0, 0, 1)
    beams = (ez - 1.7, ez + 1.7)
    for i, z in enumerate(beams):
        xs = [-reach + 2 * reach * k / 8 for k in range(9)]
        bays = [(a, b, (ey - 2.25, ey - 0.2), (ey - 2.25, ey - 0.2), (1.2, 0.66)) for a, b in zip(xs, xs[1:])]
        add(pierced(f"beam{i}", (0, 0, z), (1, 0, 0), (0, 1, 0), bays, 0.4, m["g_spar"]), (0.9, 1.0))
        add(fk.bar(f"beam_head{i}", (-reach - 0.1, ey - 0.2, z), (reach + 0.1, ey - 0.2, z), 1.5, 0.4, m["g_spar"], edge=0.08))
        add(fk.bar(f"beam_foot{i}", (-reach - 0.1, ey - 2.25, z), (reach + 0.1, ey - 2.25, z), 1.2, 0.35, m["g_spar"], edge=0.08))
        for s in (-1, 1):
            way = 1 if i else -1
            zk, zc = z + way * 3.0, z + way * 13.0
            lower, upper = leg_lines(s, z, zk, zc + s * 1.4, (reach - 0.3, ey - 1.2), (18.4, ey + 10.0))
            add(loft(f"drive_leg{i}{s}", [(*p[:3], p[3] * 0.85, p[4] * 0.85, 3) for p in lower], m["g_iron"], along, 6), (0.85, 1.0))
            add(loft(f"drive_arm{i}{s}", [(*p[:3], p[3] * 0.85, p[4] * 0.85, 3) for p in upper], m["g_iron"], along, 6), (0.85, 1.0))
            knee_joint(g, f"drive_knee{i}{s}", (s * 18.4, ey + 10.0, zk), size=0.6)
            claw(g, f"drive_claw{i}{s}", s, zc + s * 1.4)
            add(collar(f"drive_pin{i}{s}", (s * (reach - 0.3), ey - 1.2, z), along, 0.6, 0.6, 2, 1.9, m["g_steel"], count=6))
    for s in (-1, 1):
        add(line(f"beam_tie{s}", [(s * 3.2, ey - 1.9, beams[0]), (s * 3.2, ey - 1.9, beams[1])], 0.3, m["g_iron"], 5))
        add(line(f"beam_tie_out{s}", [(s * (reach - 1.4), ey - 1.9, beams[0]), (s * (reach - 1.4), ey - 1.9, beams[1])], 0.3, m["g_iron"], 5))
    # The shaft in its two bearings, the wheel on it that both chains turn, and a small wheel behind each engine.
    add(line("shaft", [(px, py, pz + 0.8), (px, py, ez - 0.6)], 0.62, m["g_steel"], 8))
    for i, z in enumerate((CHAIN_Z + 3.4, CHAIN_Z - 3.4)):
        add(collar(f"bearing{i}", (px, py, z), along, 1.35, 1.35, 3, 1.4, m["g_iron"], count=10))
    zb = beams[0]
    for s in (-1, 1):
        add(line(f"shaft_post{s}", [(s * 3.0, ey - 0.6, zb), (px + s * 0.7, py - 0.8, CHAIN_Z + 3.4)], 0.42, m["g_iron"], 5))
        add(line(f"shaft_stay{s}", [(s * 7.0, ey - 1.6, zb), (px + s * 0.7, py - 1.0, CHAIN_Z - 3.4)], 0.36, m["g_iron"], 5))
    crank = ey + CRANK
    for i, (dz, s) in enumerate(((0.7, -1), (-0.7, 1))):
        z = CHAIN_Z + dz
        for name, at, r in (("wheel", (px, py), 3.5), ("pinion", (s * -ex, crank), 1.9)):
            add(turned(f"{name}{i}", (*at, z), along, [(-0.22, r * 0.72), (-0.22, r - 0.1), (0.22, r - 0.1), (0.22, r * 0.72)], m["g_steel"], 18))
            add(collar(f"{name}_hub{i}", (*at, z), along, r * 0.3, r * 0.3, 2, 1.1, m["g_iron"], count=8))
            for k in range(4):
                w = math.tau * (k + 0.5) / 4
                add(line(f"{name}_spoke{i}{k}", [(*at, z), (at[0] + math.cos(w) * r * 0.8, at[1] + math.sin(w) * r * 0.8, z)], 0.2, m["g_iron"], 4))
        chain(g, f"chain{i}", (px, py), 3.5, (s * -ex, crank), 1.9, z)
        # The pinion's own short shaft, a coupling's flange where an engine takes hold of it, and the strut that carries it.
        x = s * -ex
        add(line(f"pinion_shaft{i}", [(x, crank, z - 0.8), (x, crank, ez - 3.4)], 0.42, m["g_steel"], 8))
        add(collar(f"coupling{i}", (x, crank, ez - 5.6), along, 1.15, 1.15, 2, 0.5, m["g_iron"], count=10))
        add(collar(f"pinion_bearing{i}", (x, crank, ez - 7.4), along, 0.85, 0.85, 3, 0.9, m["g_iron"], count=8))
        for k in (-1, 1):
            add(line(f"pinion_strut{i}{k}", [(x + k * 2.2, ey - 1.6, zb), (x + k * 0.4, crank - 0.6, ez - 7.4)], 0.3, m["g_iron"], 5))
    # The right engine's exhaust: a pipe along each of its sides under the manifolds' ends, the inner one across to the outer, then out and back.
    x0, y0, z0 = ex - 3.85, ey + 1.95, ez - 2.1
    ox, oy, oz = exhaust
    add(fk.pipe("exhaust", [(x0, y0, z0), (x0, y0, ez - 6.2), (ox + 0.9, oy + 0.9, oz + 2.0), (ox, oy, oz)], 0.62, m["g_rust"], bend=1.6, sides=8,
            steps=3))
    add(fk.pipe("exhaust_cross", [(ex + 3.85, y0, z0), (ex + 3.85, y0, ez - 4.6), (ex + 2.4, ey - 1.0, ez - 5.4), (x0 + 0.4, ey - 1.0, ez - 5.8),
            (x0 - 0.1, y0 - 0.3, ez - 6.6)], 0.5, m["g_rust"],
                bend=1.4, sides=7, steps=3))
    # The fuel: a small drum either side of the pole in two straps, a hose down to the engines.
    tx, ty, tz = TANK
    for s in (-1, 1):
        add(cylinder(f"drum{s}", (s * tx, ty, tz), 2.1, 10.5, m["g_spar" if s < 0 else "g_iron"], axis="z", segments=14, bevel=0.45), (0.85, 1.0))
        for k, dz in enumerate((-3.4, 3.4)):
            yk, r = pole(tz + dz)
            add(line(f"drum_strap{s}{k}", [(s * tx + 2.2 * math.cos(math.radians(w)), ty + 2.2 * math.sin(math.radians(w)),
                    tz + dz) for w in range(0, 360, 30)], 0.17, m["g_iron"], 4, closed=True))
            add(line(f"drum_hanger{s}{k}", [(s * (tx - 0.8), ty + 2.0, tz + dz), (s * 0.7, yk - 0.8, tz + dz)], 0.2, m["g_iron"], 5))
        hose = smooth([(s * tx, ty - 1.4, tz - 5.0), (s * tx, ty - 3.0, tz - 7.4), (s * (tx + 1.4), ey + 9.0, ez + 12.0),
                (s * (tx + 2.2), ey - 1.0, ez + 5.0), (s * (tx + 2.2), ey - 1.3, ez + 1.9)], 4)
        add(line(f"hose{s}", [p[:3] for p in hose], 0.24, m["g_dark"], 5))
        add(cylinder(f"fuel_cock{s}", (s * (tx + 2.2), ey - 1.1, ez + 2.2), 0.55, 1.5, m["g_steel"], axis="y", segments=8, bevel=0.12))


def ring(g, name, hub, radius, axis, stays):
    """A propeller's guard: a thin hoop about hub across axis ("x" or "z"); its stays run from an angle on it (radians from the top) to the game points
    given."""
    m, add = g.m, g.add
    ax = (1, 0, 0) if axis == "x" else (0, 0, 1)
    d = 0.62 * (radius / 16.2) ** 0.5
    add(turned(f"{name}_ring", hub, ax, [(-d, radius - 0.2), (-d, radius + 0.2), (d, radius + 0.2), (d, radius - 0.2)], m["g_spar"], 36, edge=0))
    for i, (angle, to) in enumerate(stays):
        off = Vector((0.0, math.cos(angle), math.sin(angle))) if axis == "x" else Vector((math.sin(angle), math.cos(angle), 0.0))
        p = V(hub) + off * radius
        add(collar(f"{name}_strap{i}", tuple(p), V(ax).cross(off), 0.42, d + 0.16, 5, 1.3, m["g_iron"], ax, 0.1, 8))
        add(line(f"{name}_stay{i}", [tuple(p + off * 0.15), to], 0.3, m["g_iron"], 5))


def build_rings(m, propeller, propeller_ring, thruster, thruster_ring):
    """The pole, the stern propeller's hoop, and the bow propeller's with its small motor."""
    g = Kit(m, 31)
    m, add = g.m, g.add
    build_pole(g)
    px, py, pz = propeller
    ex, ey, ez = ENGINE
    yk = pole(pz)[0]
    ring(g, "propeller", propeller, propeller_ring, "z",
         [(0.0, (0, yk, pz)), (0.62, (0.4, pole(pz + 10)[0], pz + 10)), (-0.62, (-0.4, pole(pz + 10)[0], pz + 10)),
             (math.pi / 2 + 0.25, (15.0, ey - 1.2, ez - 1.8)),
          (-math.pi / 2 - 0.25, (-15.0, ey - 1.2, ez - 1.8)), (math.pi, (0, ey - 2.2, ez - 1.8))])
    # Three thin spokes ahead of the blades to the shaft's rear bearing.
    for i, angle in enumerate((math.pi / 2 + 0.25, -math.pi / 2 - 0.25, 0.0)):
        off = Vector((math.sin(angle), math.cos(angle), 0))
        add(line(f"propeller_spoke{i}", [tuple(V(propeller) + off * propeller_ring), (off.x * 0.9, py + off.y * 0.9, CHAIN_Z - 3.4)], 0.26,
                m["g_iron"], 5))
    tx, ty, tz = thruster
    yt = pole(tz)[0]
    add(cylinder("thruster_motor", (0, ty, tz), 1.7, 4.6, m["g_steel"], axis="x", segments=14, bevel=0.4))
    for s in (-1, 1):
        add(collar(f"thruster_band{s}", (s * 1.4, ty, tz), (1, 0, 0), 1.95, 1.95, 2, 0.6, m["g_iron"], count=14))
        add(line(f"thruster_mount{s}", [(0, ty + 0.8, tz + s * 1.2), (0, yt - 0.4, tz + s * 5.0)], 0.42, m["g_iron"], 6))
    ring(g, "thruster", thruster, thruster_ring, "x", [(0.0, (0, yt, tz)), (0.75, (0, pole(tz + 9)[0], tz + 9)),
            (-0.75, (0, pole(tz - 11)[0], tz - 11))])
    return g.parts


def build_propeller(m, radius, blades, name):
    """A propeller with its hub at the origin, its shaft along z: long slim blades, a painted band round each tip. Turning from +x toward +y it pushes
    toward +z: each blade's thick edge goes ahead and lies forward."""
    g = Kit(m, 37)
    m, add = g.m, g.add
    k = radius / 14.0

    def section(r, chord, thick, twist, a):
        out, ahead = Vector((math.sin(a), math.cos(a), 0)), Vector((-math.cos(a), math.sin(a), 0))
        t = math.radians(twist)
        c, n = ahead * math.cos(t) + Vector((0, 0, math.sin(t))), ahead * -math.sin(t) + Vector((0, 0, math.cos(t)))
        rows = []
        for i in range(10):
            w = math.tau * (i + 0.5) / 10
            x = math.cos(w)
            rows.append(tuple(out * r + c * (chord / 2 * x) + n * (thick / 2 * math.sin(w) * (0.72 + 0.4 * x))))
        return rows

    shape = [(1.3, 1.3, 1.1, 56), (3.2, 1.9, 0.85, 48), (6.0, 2.9, 0.66, 38), (9.0, 2.9, 0.52, 30), (11.8, 2.3, 0.42, 25), (12.7, 2.0, 0.38, 24)]
    tip = [(12.7, 2.06, 0.44, 24), (13.5, 1.6, 0.36, 23), (13.95, 0.9, 0.26, 22)]
    for i in range(blades):
        a = math.tau * i / blades
        for part, st, mat in (("blade", shape, "g_pole"), ("tip", tip, "g_yellow")):
            add(fk.capped(f"{name}_{part}{i}", [section(r * k, c * k, t * k ** 0.5, w, a) for r, c, t, w in st], m[mat]))
        out = Vector((math.sin(a), math.cos(a), 0))
        add(collar(f"{name}_root{i}", tuple(out * 2.2 * k), out, 0.95 * k, 0.95 * k, 2.4, 0.7 * k, m["g_iron"], (0, 0, 1), 0.12, 10))
    add(fk.revolve(f"{name}_hub", (0, 0, 0), (0, 0, 1), [(-2.6 * k, 0.4), (-2.3 * k, 1.0 * k), (-1.2 * k, 1.6 * k), (1.1 * k, 1.7 * k),
            (1.6 * k, 1.2 * k)], m["g_iron"], 14))
    return g.parts


def build(m, propeller, exhaust):
    g = Kit(m, 11)
    build_frame(g)
    build_planks(g)
    build_legs(g)
    build_rails(g)
    build_pockets(g)
    build_rigging(g)
    build_pod(g)
    build_seats(g)
    lamp(g)
    build_drive(g, propeller, exhaust)
    return g.parts


def build_ramp(m):
    """The ramp, its origin on the hinge line's middle, lying flat along -z: planks with gaps between them on two pierced rails (the game makes it
    longer to reach the ground)."""
    g = Kit(m, 23)
    m, add = g.m, g.add
    w, l = RAMP_W / 2, RAMP_L
    for s in (-1, 1):
        x = s * (w - 0.6)
        step = (l - 0.6) / 5
        bays = [(0.3 + step * i, 0.3 + step * (i + 1), (-1.9, -0.75), (-1.9, -0.75), (1.35, 0.36)) for i in range(5)]
        add(pierced(f"rail{s}", (x, 0, 0), (0, 0, -1), (0, 1, 0), bays, 0.42, m["g_spar"]))
        add(fk.bar(f"rail_foot{s}", (x, -1.95, -0.2), (x, -1.95, -l + 0.2), 1.4, 0.36, m["g_spar"], edge=0.08))
        add(fk.bar(f"beam{s}", (s * 5.2, -1.3, -0.6), (s * 5.2, -1.3, -l + 0.8), 0.9, 1.1, m["g_iron"], edge=0.12))
        for k, x in enumerate((11.0, 4.2)):
            add(cylinder(f"knuckle{s}{k}", (s * x, -0.7, 0), 0.7, 3.4, m["g_steel"], axis="x", segments=10, bevel=0.15))
    z = -0.5
    for i, d in enumerate((2.7, 3.1, 2.5, 2.9, 2.6, 3.0, 2.4)):
        add(board(f"plank{i}", (-w, -0.42, z - d / 2), (w, -0.42, z - d / 2), d - 0.42, 0.78, m["g_plank"]), (0.74, 1.0))
        z -= d
    add(fk.bar("tip", (-w - 0.3, -0.75, -l + 0.65), (w + 0.3, -0.75, -l + 0.65), 1.3, 1.5, m["g_yellow"], edge=0.18))
    for s in (-1, 1):
        g.lash(f"tip_lash{s}", (s * 11.0, -0.75, -l + 0.65), (1, 0, 0), 1.05, 1.6)
    return g.parts
