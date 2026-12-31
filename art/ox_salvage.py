"""The Ox's stock look: a short, high hauler whose cab is a pod sawn off one of the ancients' rings and laid across the frame, over the front axle.
Its right end is the pod's own flared mouth (the driver's door, half closed with boards), its left end the raw saw cut. Ahead of it a ribbed shell
off another machine stands on four feet over the engine, its flanks open, so the engine shows as it is; ahead of that, on two arms, the bumper: a
length of a giant's gear rack. Behind the pod a plank bed between stakes, with a chest at its head.

build_ox.py exports what is made here: build_body (pod, shell, rack, frame, the bed's floor), build_bed (stakes, sides and chest, drawn while no
body is fitted) and build_axles (each suspension's).

Game points: units of 10 cm, x across (+x the vehicle's left, the driver at -6), y up, z forward, the origin in the middle of the physics box
(24 x 10 x 74). Ox.cs has the same places: the wheels, seats, lamps, exhaust, engine mount and tanks.
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
from blendkit import B, box, cylinder, hull, mesh_object, steering_wheel, tiled_material, vary  # noqa: E402
from formkit import bar, bolts, cut, grid, pipe, prism, revolve, slit, superellipse, sweep  # noqa: E402

# The wheels: across, along, their hubs' height at rest, how much lower the lifted axles hold them.
WHEEL_X, REAR_X, FRONT_Z, REAR_Z, HUB_Y, LIFT = 10.0, 8.9, 16.0, -16.0, -3.0, 1.5
RAIL_X, RAIL_TOP, NOSE_Z, TAIL_Z = 4.6, 3.0, 33.0, -36.0
# The pod: its axis' height and z, its half depth and half height, its section's squareness; the seats' floor.
MID, PZ, PW, PH, ROUND, FLOOR = 13.8, 10.2, 9.0, 9.3, 2.4, 6.7
SEATS, SEAT_Z, SEAT_TOP = (-6.0, 0.0, 6.0), 8.2, FLOOR + 4.5
# Its openings in the skin: x of their middle, from where to where round the pod (degrees), half their width, their squareness (2: round).
WINDOW = (-3.0, 75, 171, 6.4, 3.0)
PORT = (0.6, -2, 28, 2.4, 2.1)
# The engine's mount (the middle of its underside), on two bearers between the rails.
ENGINE = (0.0, 0.9, 24.6)
LAMP = (8.6, 3.9, 36.0)
STACK = (10.6, 21.4, -0.2)
BED_TOP, BED_FRONT, BED_BACK, BED_X = 5.5, -1.6, -36.0, 11.4
# The chest's back, and the middle of the spare wheel leaning on it.
CHEST_BACK, SPARE = -9.6, (-4.2, 10.3, -11.9)

rng = random.Random(11)


def materials():
    # Names of their own: Blender would number the second of a kind.
    t = tiled_material
    return {
        "pod": t("Pod", "Scratch_C_45.dds", 25, "Scratch_C_45_n.dds", tint=(0.56, 0.495, 0.43)),
        "rim": t("PodRim", "Scratch_C_45.dds", 17, "Scratch_C_45_n.dds", tint=(0.76, 0.68, 0.585)),
        "raw": t("PodRaw", "relic_dark.png", 15, own=True, rough=0.9, tint=(0.95, 0.84, 0.75)),
        "inner": t("PodInner", "Scratch_C_45.dds", 21, "Scratch_C_45_n.dds", tint=(0.56, 0.475, 0.40)),
        "iron": t("Iron", "relic_dark.png", 19, own=True, rough=0.9, tint=(0.585, 0.55, 0.515)),
        "worn": t("WornIron", "relic_dark.png", 19, own=True, rough=0.9, tint=(0.93, 0.885, 0.835)),
        "dark": t("DarkIron", "relic_dark.png", 17, own=True, rough=0.9, tint=(0.385, 0.365, 0.35)),
        "wood": t("BedWood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", tint=(1.0, 0.97, 0.88)),
        "wood2": t("BedWoodDark", "OldTimber_DIF.dds", 12, "OldTimber_NML.dds", tint=(0.70, 0.67, 0.61)),
        "grating": t("OxGrating", "metalstep.dds", 4, tint=(0.30, 0.285, 0.27)),
        "leather": t("OxCushion", "leather.png", 6, own=True, rough=0.8, tint=(0.44, 0.49, 0.52)),
        "canvas": t("OxCanvas", "Tiling_Cloth_diffuse.dds", 11, "Tiling_Cloth_normal.dds", tint=(0.40, 0.395, 0.385)),
        "hide": t("OxHide", "Tiling_Cloth_diffuse.dds", 14, "Tiling_Cloth_normal.dds", tint=(0.55, 0.545, 0.53)),
        "rope": t("OxRope", "rope.png", 3, own=True, rough=0.9, tint=(0.56, 0.60, 0.68)),
        "yellow": t("OxYellow", "Severe_C_25.dds", 13, "Severe_C_25_n.dds", tint=(0.80, 0.70, 0.62)),
        "lens": t("OxLens", "Scratch_C_45.dds", 30, rough=0.3, bump=False, tint=(1.0, 0.86, 0.58)),
    }


# --- helpers --------------------------------------------------------------------------------------------------------------------------------

def collector(parts, shade=(0.86, 1.0)):
    """An `add` that gives every mesh its own place in its texture and a shade of its own."""
    def add(ob):
        for o in ob if isinstance(ob, (list, tuple)) else (ob,):
            if o.type == "MESH" and o.data.attributes.get("uv_shift") is None:
                vary(o, rng, shade)
            parts.append(o)
        return ob
    return add


def block(name, lo, hi, mat, edge=0.12):
    """A box with one plain chamfer."""
    ob = box(name, [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)], mat, 0)
    return fk.bevel(ob, edge, 1) if edge else ob


def lump(name, points, mat, edge=0.12):
    """The hull of game points with one plain chamfer."""
    ob = hull(name, points, mat, 0)
    return fk.bevel(ob, edge, 1) if edge else ob


def lathe(name, centre, axis, loop, mat, segments=24):
    """A closed profile [(along, radius)] turned round an axis: a ring, a strap, a lamp's rim."""
    u, v, w = fk._frame(axis)
    c = Vector(centre)
    rows = [[tuple(c + w * t + (u * math.cos(math.tau * k / segments) + v * math.sin(math.tau * k / segments)) * r) for k in range(segments)]
            for t, r in [*loop, loop[0]]]
    return grid(name, rows, mat, closed=True)


def crested(ob, band, along, mat):
    """The band-th side of a swept part (along: its faces a side) in another material: a rib's crest worn bare."""
    ob.data.materials.append(mat)
    for f in ob.data.polygons:
        if band * along <= f.index < (band + 1) * along:
            f.material_index = 1
    return ob


def laid(ob, u, v):
    """The place of ob's texture chosen (in tiles) instead of left to chance: the pod's skin has a band of moss 0.38 to 0.62 down its texture."""
    vary(ob, rng, (0.94, 1.0))
    for shift in ob.data.attributes["uv_shift"].data:
        shift.vector = (u, v)
    return ob


def grained(ob, axis):
    """The wood's grain (the texture's v) along a game axis (0 across, 2 along the vehicle) on every side but the ends: the projection has it upright
    on boards that stand on edge."""
    me = ob.data
    own = me.attributes.get("uv_own") or me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    for f in me.polygons:
        n = f.normal
        n, tile = (abs(n.x), abs(n.z), abs(n.y)), me.materials[f.material_index]["tile"]
        other = max((k for k in range(3) if k != axis), key=lambda k: n[k])
        across = next(k for k in range(3) if k not in (axis, other))
        for i in f.loop_indices:
            co = me.vertices[me.loops[i].vertex_index].co
            p = (-co.x, co.z, co.y)
            own.data[i].vector = (p[across] / tile, p[axis] / tile, 1.0) if n[axis] < 0.8 else (0, 0, 0)
    return ob


def wavy(a, b, n, sway, seed):
    """n points from a to b, straying by up to sway across and up: a hewn board's middle line."""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, i / (n - 1)) + Vector((0.3 * noise.noise(Vector((seed, i * 0.7, 1))), noise.noise(Vector((seed, i * 0.7, 9))), 0)) * sway * (0 < i < n - 1)
            for i in range(n)]


# --- the pod --------------------------------------------------------------------------------------------------------------------------------

def at(x, a, lift=0.0, k=1.0, slant=0.0, n=ROUND):
    """The point of the pod's outside at x and angle a (0 behind, 90 the top, 180 ahead), lifted off it, its section scaled by k; slant leans
    the section's top toward +x."""
    deep, y = superellipse(PW * k + lift, MID - PH * k - lift, MID + PH * k + lift, n, a)
    return x + slant * (y - MID) / PH, y, PZ - deep


def half_depth(y, k=1.0):
    """Half the pod's depth at height y."""
    t = min(1.0, abs(y - MID) / (PH * k))
    return PW * k * (1 - t ** ROUND) ** (1 / ROUND)


STEP = 5
ANGLES = [STEP * i for i in range(360 // STEP)]


def _round():
    """The way round the pod's outside [(length, angle)] from 60 degrees under its back."""
    line, last = [(0.0, -60.0)], at(0, -60)
    for i in range(1, 541):
        p = at(0, -60 + i / 2)
        line.append((line[-1][0] + math.hypot(p[1] - last[1], p[2] - last[2]), -60 + i / 2))
        last = p
    return line


_ROUND = _round()


def way(a):
    """How far round the pod's skin angle a is."""
    return next(s for s, b in _ROUND if b >= a)


def angle(s):
    """The angle that far round the pod's skin."""
    i = next(k for k, (t, _) in enumerate(_ROUND) if t >= s)
    (s0, a0), (s1, a1) = _ROUND[i - 1], _ROUND[i]
    return a0 + (a1 - a0) * (s - s0) / (s1 - s0)


# The skin from the sawn end (left) to the mouth's rolled lip and back along the inside: x, the section's scale, slant.
SKIN = [(12.0, 1, -1.2), (10.8, 1, -0.9), (9.4, 1, -0.4), (8, 1, 0), (6.5, 1, 0), (5, 1, 0), (3.4, 1, 0), (1.8, 1, 0), (0.2, 1, 0), (-1.4, 1, 0), (-3, 1, 0), (-4.6, 1, 0),
        (-6.2, 1, 0), (-7.8, 1, 0), (-9.2, 1, 0), (-10.0, 1.012, 0.35), (-10.6, 1.045, 0.75), (-11.1, 1.092, 1.1), (-11.6, 1.132, 1.35), (-12.2, 1.155, 1.5), (-12.75, 1.148, 1.6),
        (-13.15, 1.112, 1.6), (-13.3, 1.06, 1.6), (-13.15, 1.012, 1.6), (-12.65, 0.972, 1.5), (-11.8, 0.938, 1.25), (-10.8, 0.908, 0.8), (-9.6, 0.886, 0.3), (-8, 0.88, 0),
        (-5, 0.88, 0), (-2, 0.88, 0), (1, 0.88, 0), (4, 0.88, 0), (7, 0.88, 0), (9.4, 0.88, -0.4), (10.8, 0.88, -0.9), (12.0, 0.88, -1.2)]
RIM = (17, 25)


def opening(place, grow=0.0, count=44):
    """The outline of an opening in the skin (WINDOW, PORT) grown by `grow`, as [(x, angle)], its points at equal distances."""
    x, a0, a1, w, n = place
    s, h = (way(a0) + way(a1)) / 2, (way(a1) - way(a0)) / 2 + grow
    w += grow
    fine = []
    for i in range(720):
        c, d = math.cos(math.tau * i / 720), math.sin(math.tau * i / 720)
        fine.append((w * math.copysign(abs(c) ** (2 / n), c), h * math.copysign(abs(d) ** (2 / n), d)))
    along = [0.0]
    for p, q in zip(fine, [*fine[1:], fine[0]]):
        along.append(along[-1] + math.dist(p, q))
    out, k = [], 0
    for i in range(count):
        want = along[-1] * i / count
        while along[k + 1] < want:
            k += 1
        t, p, q = (want - along[k]) / (along[k + 1] - along[k]), fine[k], fine[(k + 1) % 720]
        out.append((x + p[0] + (q[0] - p[0]) * t, angle(s + p[1] + (q[1] - p[1]) * t)))
    return out


def cutter(name, outline):
    """What takes the pod's skin out inside an outline [(x, angle)]."""
    ring, bm = {}, bmesh.new()
    for key, k in (("in", 0.5), ("out", 1.7)):
        ring[key] = [bm.verts.new(B((x, MID + (at(x, a)[1] - MID) * k, PZ + (at(x, a)[2] - PZ) * k))) for x, a in outline]
    n = len(outline)
    for i in range(n):
        bm.faces.new((ring["in"][i], ring["in"][(i + 1) % n], ring["out"][(i + 1) % n], ring["out"][i]))
    for tri in tessellate_polygon([[Vector((x, a / 6.2, 0)) for x, a in outline]]):
        for key in ring:
            bm.faces.new([ring[key][i] for i in tri])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mat = bpy.data.materials.get("cutter") or bpy.data.materials.new("cutter")
    mat["tile"] = 10
    return mesh_object(name, bm, mat)


def chips(name, spots):
    """Shallow flakes to break off a cast edge: spots [(game point on it, the edge's direction, outward, length, depth)]."""
    bm = bmesh.new()
    jag = random.Random(4)
    for p, along, out, length, deep in spots:
        along, out = Vector(along).normalized(), Vector(out).normalized()
        side = along.cross(out)
        c = Vector(p) + out * (0.9 - deep)
        for v in bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)["verts"]:
            q = c + along * v.co.x * length / 2 * jag.uniform(0.7, 1.2) + out * v.co.y * 0.9 * jag.uniform(0.8, 1.1) + side * v.co.z * 1.1 * jag.uniform(0.7, 1.2)
            v.co = B(q)
    mat = bpy.data.materials.get("cutter") or bpy.data.materials.new("cutter")
    mat["tile"] = 10
    return mesh_object(name, bm, mat)


def recast(ob, m, names):
    """After a cut: the materials in their order again, and on what the cutters left (it has none of the skin's own UVs) the third: the casting under its
    worn surface."""
    me = ob.data
    slots = [mat.name for mat in me.materials]
    own = me.attributes["uv_own"]
    index = [(slots[f.material_index], all(own.data[i].vector[2] < 0.5 for i in f.loop_indices)) for f in me.polygons]
    me.materials.clear()
    for k in names:
        me.materials.append(m[k])
    for f, (slot, bare) in zip(me.polygons, index):
        f.material_index = 2 if bare else next((i for i, k in enumerate(names) if m[k].name == slot), 0)
    return ob


def lip(name, place, profile, mat):
    """A cast lip round an opening: its profile [(outward from the edge, off the skin)] all the way round."""
    rows = [[at(x, a, lift) for x, a in opening(place, grow)] for grow, lift in profile]
    return grid(name, [*rows, rows[0]], mat, closed=True)


def hoop(name, x0, x1, low, high, mat, a0=0.0, a1=360.0, n=ROUND, edge=0.16, step=7.5):
    """A band round the pod from x0 to x1, from low to high over its outside; its outer edge squarer (n) than the pod."""
    whole = abs(a1 - a0) >= 359.9
    count = int(round(abs(a1 - a0) / step))
    angles = [a0 + (a1 - a0) * i / count for i in range(count if whole else count + 1)]
    rows = [[at(x, a, lift, n=sq) for a in angles] for x, lift, sq in ((x0, low, ROUND), (x0, high, n), (x1, high, n), (x1, low, ROUND))]
    return fk._ring_solid(name, [*rows, rows[0]], mat, whole, edge)


def pod(m, add):
    """The pod's shell: one calm casting with a rolled lip, a wide opening ahead barred by its own ribs, a round port behind."""
    rows = []
    for j, (x, k, slant) in enumerate(SKIN):
        rough = 0.35 if x == 12.0 else 0.05
        row = []
        for a in ANGLES:
            # The lip flares less below, over the front wheel.
            p = at(x, a, 0, 1 + (k - 1) * (1 - 0.45 * max(0.0, -math.sin(math.radians(a))) ** 2) if k > 1 else k, slant)
            c, s = math.cos(math.radians(a)) * 3, math.sin(math.radians(a)) * 3
            row.append((p[0] + rough * noise.noise(Vector((c, s, 5))), p[1] + 0.07 * noise.noise(Vector((c, s, x * 0.4))), p[2]))
        rows.append(row)
    shell = grid("pod", [*rows, rows[0]], m["pod"], closed=True, outward=(-1, MID, PZ))
    bm = bmesh.new()
    bm.from_mesh(shell.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(shell.data)
    bm.free()
    names = ("pod", "rim", "inner", "raw")
    me = shell.data
    me.materials.clear()
    for k in names:
        me.materials.append(m[k])
    for f in me.polygons:
        band = f.index // len(ANGLES)
        f.material_index = 0 if band < RIM[0] else 1 if band < RIM[1] else 2 if band < len(SKIN) - 1 else 3
    broken = ([], [])
    for x, k, slant, spots in ((-12.4, 1.15, 1.52, ((22, 2.6, 0.32), (63, 1.7, 0.4), (71, 3.4, 0.3), (118, 2.2, 0.3), (141, 1.5, 0.42), (204, 3.0, 0.34), (246, 1.8, 0.3), (322, 2.8, 0.4))),
                               (12.0, 1.0, -1.2, ((38, 2.4, 0.5), (105, 3.0, 0.45), (128, 1.6, 0.6), (172, 2.6, 0.5), (232, 2.4, 0.55)))):
        for a, length, deep in spots:
            p, q, r = (Vector(at(x, a + d, 0, k, slant)) for d in (0, -3, 3))
            broken[0].append((p, r - q, (r - q).cross(Vector((1, 0, 0))), length, deep))
            broken[1].append((p + (r - q).normalized() * length * 0.38 + Vector((0.5, 0, 0)), r - q, (r - q).cross(Vector((1, 0, 0))), length * 0.7, deep * 0.8))
    cut(shell, cutter("window", opening(WINDOW)), cutter("port", opening(PORT)), chips("chips", broken[0]), chips("flakes", broken[1]), solver="MANIFOLD")
    recast(shell, m, names)
    # The texture lies so that its patch of moss falls into the opening and under the belly.
    vary(shell, rng, (1.0, 1.0))
    for f, shift in zip(me.polygons, me.attributes["uv_shift"].data):
        if f.material_index < 2:
            shift.vector = ((-0.513, 0.021 + 0.48), (0.1, 0.30))[f.material_index]
    add(shell)

    add(lip("window_lip", WINDOW, [(-0.12, -1.15), (-0.12, 0.45), (0.06, 0.8), (0.4, 1.0), (0.8, 0.95), (1.12, 0.65), (1.3, 0.2), (1.3, -0.3)], m["rim"]))
    add(lip("port_lip", PORT, [(-0.1, -1.15), (-0.1, 0.45), (0.1, 0.75), (0.45, 0.85), (0.8, 0.65), (1.0, 0.2), (1.0, -0.3)], m["rim"]))
    # The pod's own ribs, laid bare in the opening: the driver looks out between the first and the lip.
    for i, x in enumerate((-4.4, -0.6)):
        add(hoop(f"rib{i}", x - 0.5, x + 0.5, -1.5, -0.25, m["iron"], 66, 181, edge=0.12))
    y, z = at(0, 124, -0.95)[1:]
    add(bar("stringer", (-9.9, y, z), (4.0, y, z), 0.8, 0.6, m["iron"], up=(0, y - MID, z - PZ)))
    add(bar("port_bar", at(PORT[0], -4, -0.6), at(PORT[0], 30, -0.6), 0.6, 0.6, m["iron"], up=(0, 0, 1)))
    # The band at the sawn end, where it was held in the ring, and the ancients' swollen boxes on its right shoulder, behind.
    add(hoop("collar", 6.9, 9.1, -0.3, 0.75, m["pod"], n=3.2, edge=0.35))
    for i, (x0, x1, a0, a1, high) in enumerate(((-8.2, -3.5, 34, 62, 1.7), (-2.9, 0.8, 42, 60, 1.2))):
        add(fk.bevel(hoop(f"swell{i}", x0, x1, -0.5, high, m["pod"], a0, a1, edge=0, step=5), 0.75, 3, 40))


def mouth_boards(name, side, x, k, slant, top, edges, mats, add, thick=0.55):
    """Boards standing in the pod's end at x, cut to the curve inside it, up to `top`; edges: their joints along z."""
    for i, (za, zb) in enumerate(zip(edges, edges[1:])):
        za, zb = za + 0.05, zb - 0.05
        y1 = top + rng.uniform(-0.25, 0.25)
        low = [(z, MID - PH * k * (1 - min(1.0, abs(z - PZ) / (PW * k)) ** ROUND) ** (1 / ROUND)) for z in (za, (za + zb) / 2, zb)]
        out = 0.12 * (i % 2)
        pts = [(x + side * (d + out) + slant * (y - MID) / PH, y, z) for z, y in [*low, (za, y1), (zb, y1)] for d in (0, thick)]
        add(lump(f"{name}{i}", pts, mats[i % len(mats)], 0.08))


def closed_over(name, side, x, lean, m, add):
    """What keeps the riders in over a mouth's door or wall: a bowed bar at their chests, and a hide rolled up on a rail under the mouth's top. x: where
    they hang at the pod's middle height, lean: how far the top is out of that."""
    def spot(y):
        return x + lean * (y - MID) / PH, y, half_depth(y, 0.905)
    bx, y, half = spot(MID + 2.4)
    add(sweep(f"{name}_bar", [(bx + side * 0.55 * (1 - (t / 4) ** 2), y, PZ + half * t / 4) for t in range(-4, 5, 2)], [(-0.45, -0.25), (0.45, -0.25), (0.45, 0.25), (-0.45, 0.25)],
              m["iron"], up=(side, 0, 0), edge=0.08))
    for end in (-1, 1):
        add(block(f"{name}_lug{end}", (bx - 0.45, y - 0.75, PZ + end * (half - 0.7)), (bx + 0.45, y + 0.75, PZ + end * (half + 0.4)), m["iron"]))
    rx, y, half = spot(MID + 7.0)
    rx -= side * 0.5
    add(pipe(f"{name}_rail", [(rx, y + 0.45, PZ - half - 0.2), (rx, y + 0.45, PZ + half + 0.2)], 0.22, m["iron"], sides=6))
    # Two layers' ends show at each end; it sags between its ties and is pinched under them.
    long = 2 * half - 0.8
    for i, (t0, t1, dy, k) in enumerate(((0.0, 0.94, 0.0, 1.0), (0.05, 1.0, -0.2, 0.86))):
        turned = [(t, r) for t, r in ((0, 0.55), (0.03, 0.68), (0.2, 0.62), (0.36, 0.76), (0.5, 0.8), (0.66, 0.72), (0.78, 0.6), (0.93, 0.7), (1, 0.56)) if t0 <= t <= t1]
        turned = [(turned[0][0], 0.05), *turned, (turned[-1][0], 0.05)]
        add(revolve(f"{name}_hide{i}", (rx, y - 0.25 + dy, PZ - long / 2), (0, 0, 1), [(long * t, r * k) for t, r in turned], m["hide"], 10))
    for t in (0.2, 0.78):
        add(lathe(f"{name}_tie{t}", (rx, y - 0.25, PZ + long * (t - 0.5)), (0, 0, 1), [(-0.14, 0.72), (-0.14, 1.08), (0.14, 1.08), (0.14, 0.72)], m["rope"], 10))


def cab(m, add):
    """Inside the pod: the floor, the bench of three, the driver's console, wheel, stick and pedals; the half door in the mouth, the wall in the
    sawn end, what closes both over them; the steps."""
    add(block("cab_floor", (-10.4, FLOOR - 0.7, 4.8), (10.6, FLOOR, 15.6), m["wood2"], 0))
    add(block("bench_base", (-9.5, FLOOR, SEAT_Z - 1.9), (9.3, SEAT_TOP - 1.2, SEAT_Z + 1.7), m["iron"]))
    for i, x in enumerate(SEATS):
        add(fk.bevel(box(f"cushion{i}", (x - 2.85, SEAT_TOP - 1.2, SEAT_Z - 2.4), (x + 2.85, SEAT_TOP, SEAT_Z + 2.4), m["leather"], 0), 0.35, 2))
        add(fk.bevel(hull(f"back{i}", [(xx, y, z) for xx in (x - 2.85, x + 2.85) for y, z in ((SEAT_TOP - 0.3, SEAT_Z - 2.8), (SEAT_TOP + 6.0, SEAT_Z - 3.4),
                                                                                               (SEAT_TOP - 0.3, SEAT_Z - 1.8), (SEAT_TOP + 6.0, SEAT_Z - 2.4))],
                          m["leather"], 0), 0.35, 2))
    dx = SEATS[0]
    add(lump("console", [(x, y, z) for x in (dx - 3.1, dx + 3.1) for y, z in ((11.0, 18.0), (11.0, 15.8), (13.4, 15.3), (15.0, 16.3), (15.0, 18.2))], m["dark"], 0.2))
    for i, (x, r) in enumerate(((dx - 1.6, 0.7), (dx + 1.7, 0.55))):
        add(cylinder(f"gauge{i}", (x, 14.1, 15.8), r, 0.7, m["worn"], axis="z", segments=12, bevel=0))
        add(cylinder(f"dial{i}", (x, 14.1, 15.44), r - 0.15, 0.1, m["lens"], axis="z", segments=10, bevel=0))
    steering_wheel(add, (dx, FLOOR, SEAT_Z - 1.5), 2.2, 0.24, m["worn"], m["iron"], 16.0, column_radius=0.3, spokes=3)
    add(pipe("gear", [(-3.0, FLOOR, 12.6), (-3.0, FLOOR + 3.4, 12.4), (-2.9, FLOOR + 6.0, 11.4)], 0.18, m["iron"], sides=6))
    add(cylinder("knob", (-2.9, FLOOR + 6.3, 11.3), 0.42, 0.7, m["yellow"], axis="y", segments=8, bevel=0.12))
    for i, x in enumerate((dx - 1.2, dx + 0.2, dx + 1.5)):
        add(block(f"pedal{i}", (x - 0.45, FLOOR + 0.5, 13.8), (x + 0.45, FLOOR + 1.6, 14.1), m["worn"], 0))

    # The half door in the mouth: boards on an iron strap and a rail, a ring to pull it by; the wall in the sawn end, an upright over it.
    top, slant = MID - 0.6, 0.9
    x = -11.0
    mouth_boards("door", -1, x, 0.905, slant, top, [PZ - 7.9, PZ - 5.0, PZ - 2.3, PZ + 0.2, PZ + 2.9, PZ + 5.4, PZ + 7.9], (m["wood"], m["wood2"], m["wood"]), add)
    for i, (y, h) in enumerate(((top - 0.2, 1.0), (top - 4.3, 0.8))):
        half = half_depth(y, 0.905) - 0.25
        xx = x - 0.75 + slant * (y - MID) / PH
        add(bar(f"door_strap{i}", (xx, y, PZ - half), (xx, y, PZ + half), h, 0.35, m["iron"], up=(-1, 0, 0)))
        add(bolts(f"door_bolts{i}", [((xx - 0.17, y, PZ + half * t), (-1, 0, 0)) for t in (-0.85, -0.45, 0, 0.45, 0.85)], m["worn"], 0.24, 0.16))
    add(lathe("door_ring", (x - 1.15, top - 1.3, PZ - 4.3), (1, 0, 0), [(-0.14, 0.55), (-0.14, 0.85), (0.14, 0.85), (0.14, 0.55)], m["worn"], 10))
    mouth_boards("end", 1, 9.7, 0.895, -0.5, MID - 0.8, [PZ - 7.9, PZ - 3.4, PZ + 1.2, PZ + 7.9], (m["iron"], m["wood2"], m["iron"]), add, 0.5)
    y = MID - 1.0
    half = half_depth(y, 0.895) - 0.2
    add(bar("end_rail", (10.5, y, PZ - half), (10.5, y, PZ + half), 1.0, 0.4, m["iron"], up=(1, 0, 0)))
    add(bar("end_bar", (10.0, MID - 1.5, PZ + 2.2), (9.5, MID + 6.8, PZ + 2.2), 0.8, 0.6, m["iron"], up=(1, 0, 0)))
    closed_over("mouth", -1, -11.4, 0.9, m, add)
    closed_over("end", 1, 10.35, -0.5, m, add)

    # The steps behind the front wheels, on brackets off the frame.
    for side in (-1, 1):
        for z in (3.4, 8.2):
            add(sweep(f"step{side}{z}", [(side * (RAIL_X + 0.4), 2.0, z), (side * 11.0, 1.3, z), (side * 11.4, -0.6, z), (side * 11.4, -4.4, z)],
                      [(-0.35, -0.3), (0.35, -0.3), (0.35, 0.3), (-0.35, 0.3)], m["iron"], up=(0, 0, 1)))
        for i, y in enumerate((-0.2, -4.4)):
            add(grained(block(f"tread{side}{i}", (side * 9.9, y - 0.35, 2.8), (side * 13.0, y + 0.35, 8.8), m["wood"]), 2))


# --- the ribbed shell over the engine ---------------------------------------------------------------------------------------------------------

# Its crest from its front foot up and over to the pod (y, z), in its middle; toward its sides it falls and draws back.
CREST = ((1.8, 31.7), (4.2, 33.2), (7.0, 33.8), (9.7, 33.0), (11.8, 31.0), (13.1, 28.0), (13.7, 24.4), (13.8, 20.0))
CHEEK = 7.3


def _crest():
    """The crest as a fine line [(share of its length, y, z)]."""
    pts = [Vector((y, z)) for y, z in CREST]
    pts = [2 * pts[0] - pts[1], *pts, 2 * pts[-1] - pts[-2]]
    line = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1:i + 3]
        for k in range(8):
            t = k / 8
            line.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    line.append(pts[-2])
    along = [0.0]
    for a, b in zip(line, line[1:]):
        along.append(along[-1] + (b - a).length)
    return [(s / along[-1], p) for s, p in zip(along, line)]


_LINE = _crest()


def shell_at(x, t, lift=0.0):
    """The point of the shell's crest at x and share t of its way (0 its front foot, 1 the pod), lifted off it."""
    t = min(1.0, max(0.0, t))
    i = next(k for k in range(len(_LINE) - 1) if t <= _LINE[k + 1][0] + 1e-9)
    (sa, a), (sb, b) = _LINE[i], _LINE[i + 1]
    p, d = a.lerp(b, (t - sa) / (sb - sa)), (b - a).normalized()
    off = min(1.0, abs(x) / CHEEK)
    y, z = p.x - d.y * lift, p.y + d.x * lift
    ahead, up = min(1.0, max(0.0, (z - 21) / 12)), min(1.0, max(0.0, (y - 3) / 10))
    return x, y - 1.9 * off ** 2.4 * up, z - 2.7 * off ** 2.2 * ahead


def shell_rib(name, x, half, depth, m, t0=0.0, t1=0.985, n=19):
    ts = [t0 + (t1 - t0) * i / (n - 1) for i in range(n)]
    profile = ((-half, -depth), (half, -depth), (half, -0.32), (half * 0.55, 0), (-half * 0.55, 0), (-half, -0.32))
    rows = [[shell_at(x + px, t, py) for t in ts] for px, py in profile]
    ob = fk._ring_solid(name, [*rows, rows[0]], m["iron"], False, 0)
    return crested(ob, 3, n - 1, m["worn"])


def shell(m, add):
    """Seven thick ribs over a skin, on a sill ahead and two legs behind; the radiator stands behind them, the flanks stay open."""
    for i in range(7):
        x = CHEEK * (i / 3 - 1)
        outer = i in (0, 6)
        add(shell_rib(f"shell_rib{i}", x, 0.85 if outer else 0.6, 2.0 if outer else 1.6, m))
    ts = [0.40 + 0.585 * i / 9 for i in range(10)]
    xs = [CHEEK * (i / 6 - 1) for i in range(13)]
    add(grid("shell_skin", [[shell_at(x, t, -0.8) for x in xs] for t in ts], m["iron"], 0.5, outward=(0, 5, 24)))
    # A strap under the ribs along the skin's front edge.
    xs = [CHEEK * 0.98 * (i / 6 - 1) for i in range(13)]
    rows = [[shell_at(x, t, lift) for x in xs] for t, lift in ((0.375, -1.25), (0.375, -0.7), (0.42, -0.7), (0.42, -1.25))]
    add(fk._ring_solid("shell_strap", [*rows, rows[0]], m["iron"], False, 0))
    # The band across its rear end and the legs down to the frame.
    xs = [-8.3 + 16.6 * i / 12 for i in range(13)]
    rows = [[shell_at(x, t, lift) for x in xs] for t, lift in ((1.0, -1.5), (1.0, 0.55), (0.925, 0.55), (0.925, -1.5))]
    add(fk._ring_solid("shell_band", [*rows, rows[0]], m["iron"], False, 0.14))
    add(bolts("shell_band_bolts", [(shell_at(x, 0.962, 0.55), (0, 1, 0)) for x in (-6.1, -3.65, -1.2, 1.2, 3.65, 6.1)], m["worn"], 0.32, 0.25))
    for side in (-1, 1):
        add(sweep(f"shell_leg{side}", [(side * 7.7, 12.3, 20.6), (side * 7.6, 7.0, 20.4), (side * 5.9, 3.6, 20.0), (side * 5.4, 0.4, 19.8)],
                  [(-0.75, -0.5), (0.75, -0.5), (0.75, 0.5), (-0.75, 0.5)], m["iron"], up=(side, 0.2, 0), edge=0.12))
        add(bolts(f"shell_leg_bolts{side}", [((side * 6.0, y, z), (side, 0, 0)) for y, z in ((2.3, 19.6), (1.0, 20.0))], m["worn"], 0.3, 0.25))
    # The sill under the ribs' front ends, on the rails.
    xs = [-8.2 + 16.4 * i / 10 for i in range(11)]
    rows = [[(x, y, shell_at(x, 0.0)[2] + dz) for x in xs] for y, dz in ((0.7, 0.35), (2.3, 0.35), (2.3, -2.3), (0.7, -2.3))]
    add(fk._ring_solid("shell_sill", [*rows, rows[0]], m["iron"], False, 0.16))
    # The radiator behind the ribs, its header and cap.
    add(block("radiator", (-4.0, 3.2, 29.9), (4.0, 8.8, 30.9), m["grating"], 0))
    for i, (y0, y1) in enumerate(((2.3, 3.3), (8.7, 9.9))):
        add(block(f"header{i}", (-4.2, y0, 29.7), (4.2, y1, 31.0 - 0.5 * (1 - i)), m["dark"], 0.2))
    # What the engine stands on.
    for i, z in enumerate((ENGINE[2] - 2.0, ENGINE[2] + 2.0)):
        add(block(f"bearer_engine{i}", (-RAIL_X, ENGINE[1] - 1.1, z - 0.55), (RAIL_X, ENGINE[1], z + 0.55), m["iron"]))


# --- the rack ahead, the frame, what hangs on it ------------------------------------------------------------------------------------------------

RACK_Y, RACK_Z = -0.6, 36.4


def rack(m, add):
    """The bumper: a length of gear rack as long as the vehicle is wide, its teeth ahead, one of them gone, pinned to two arms off the frame."""
    y, z = RACK_Y, RACK_Z
    profile = ((-2.0, -0.8), (-1.3, -1.4), (1.3, -1.4), (2.0, -0.8), (2.0, 0.9), (-2.0, 0.9))
    ends = ((-13.4, -0.6), (12.6, 0.0))
    add(lump("rack", [(x + lean * dy / 2.0, y + dy, z + dz) for x, lean in ends for dy, dz in profile], m["iron"], 0.14))
    n = 9
    for i in range(n):
        x = -11.8 + 23.2 * i / (n - 1)
        if i == 6:
            # The missing one's stump.
            add(lump("tooth_stump", [(x + dx, y + dy, z + dz) for dx, dy, dz in ((-1.0, -1.9, 0.8), (1.0, -1.9, 0.8), (1.0, 1.9, 0.8), (-1.0, 1.9, 0.8), (-0.7, -1.4, 1.35), (0.6, 0.3, 1.1), (-0.8, 1.2, 1.0))],
                     m["worn"], 0))
            continue
        ob = lump(f"tooth{i}", [(x + sx * w, y + sy * h, z + dz) for sx in (-1, 1) for sy in (-1, 1) for w, h, dz in ((1.05, 1.95, 0.8), (0.62, 1.75, 2.4))], m["iron"], 0.1)
        ob.data.materials.append(m["worn"])
        for f in ob.data.polygons:
            f.material_index = 1 if f.normal.y > 0.7 else 0       # Blender's y is ahead: the tips are worn bare
        add(ob)
    for side in (-1, 1):
        x = side * RAIL_X
        # The arm: off the rail's end, down a little, into a boss between two ears of the rack; the pin through them.
        add(lump(f"arm{side}", [(x + dx, yy, zz) for dx in (-1.1, 1.1) for yy, zz in ((-0.4, 30.6), (2.9, 30.6), (2.6, 33.2), (-0.8, 33.2), (0.7, 35.0), (-1.7, 35.0))], m["iron"], 0.18))
        add(cylinder(f"boss{side}", (x, y, 34.6), 1.35, 2.6, m["iron"], axis="y", segments=14, bevel=0.15))
        for yy in (-1.65, 1.65):
            add(lump(f"ear{side}{yy}", [(x + dx, y + yy + dy, zz) for dy in (-0.3, 0.3) for dx, zz in ((-1.7, 35.8), (1.7, 35.8), (-1.3, 34.0), (1.3, 34.0), (-0.6, 33.4), (0.6, 33.4))], m["iron"], 0.1))
        add(cylinder(f"pin{side}", (x, y + 0.2, 34.6), 0.62, 5.0, m["worn"], axis="y", segments=10, bevel=0.15))
    # The two lamps, each on a bracket off the rack: deep buckets with two bars across.
    ly, lz = LAMP[1:]
    for side in (-1, 1):
        lx = side * LAMP[0]
        at = (lx, ly, lz)
        add(sweep(f"lamp_post{side}", [(lx, y + 1.2, z - 0.2), (lx, ly - 2.2, z - 0.4), (lx, ly - 1.2, lz - 0.9)], [(-0.5, -0.35), (0.5, -0.35), (0.5, 0.35), (-0.5, 0.35)], m["iron"], up=(1, 0, 0), edge=0.08))
        add(revolve(f"lamp{side}", at, (0, -0.06, 1), [(-2.2, 0.05), (-2.2, 0.9), (-1.6, 1.5), (-0.4, 1.85), (0.9, 1.85), (0.9, 0.1)], m["iron"], 18))
        add(lathe(f"lamp_rim{side}", at, (0, -0.06, 1), [(0.5, 1.55), (0.5, 2.15), (1.2, 2.15), (1.4, 1.9), (1.4, 1.55)], m["worn"], 18))
        add(revolve(f"lamp_lens{side}", at, (0, -0.06, 1), [(0.85, 1.6), (1.1, 1.3), (1.2, 0.6), (1.22, 0.05)], m["lens"], 16))
        for dx in (-0.6, 0.6):
            add(bar(f"lamp_bar{side}{dx}", (lx + dx, ly - 1.8, lz + 1.55), (lx + dx, ly + 1.7, lz + 1.35), 0.32, 0.3, m["iron"], up=(0, 0, 1), edge=0))


def girders(m, add):
    """The frame's rails: a riveted girder with holes in its web on the right, a lattice girder on the left, what holds them apart."""
    z0, z1 = TAIL_Z + 0.4, NOSE_Z
    x = -RAIL_X
    web = box("girder_web", (x - 0.25, 0.4, z0), (x + 0.25, RAIL_TOP - 0.4, z1), m["iron"], 0)
    cut(web, *[prism(f"hole{i}", (x, 1.5, z), (1, 0, 0), slit(2.4, 1.2, 0.95, 2), 1.0) for i, z in enumerate((-32, -27, -22, -11, -6, 24, 29))])
    add(web)
    for y in (0.0, RAIL_TOP - 0.5):
        add(block(f"girder_flange{y}", (x - 0.95, y, z0), (x + 0.95, y + 0.5, z1), m["iron"], 0.1))
    x = RAIL_X
    for y in (0.0, RAIL_TOP - 0.7):
        add(block(f"lattice_chord{y}", (x - 0.6, y, z0), (x + 0.6, y + 0.7, z1), m["iron"], 0.12))
    n = 20
    for i in range(n):
        za, zb = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        ya, yb = (0.5, RAIL_TOP - 0.5) if i % 2 else (RAIL_TOP - 0.5, 0.5)
        add(bar(f"lattice{i}", (x, ya, za), (x, yb, zb), 0.5 if i % 2 else 0.42, 0.5, m["iron"], edge=0))
    for i, z in enumerate((-6.0, -25.0)):
        add(block(f"cross{i}", (-RAIL_X, 0.6, z - 0.5), (RAIL_X, 2.4, z + 0.5), m["iron"], 0))
    # The cradle: forged saddles between the rails and the pod.
    for side in (-1, 1):
        for z, lean in ((PZ - 6.2, 1), (PZ + 6.2, -1)):
            x = side * RAIL_X
            add(lump(f"saddle{side}{z}", [(xx, y, zz) for xx in (x - 1.4, x + 1.4) for y, zz in
                                          ((0.2, z - 1.5), (0.2, z + 1.5), (3.2, z - 1.7), (3.2, z + 1.7), (8.2, z - lean * 1.2), (7.0, z + lean * 0.6))], m["iron"], 0.25))
            add(bolts(f"saddle_bolts{side}{z}", [((x + side * 1.4, 1.7, z + dz), (side, 0, 0)) for dz in (-0.9, 0.9)], m["worn"], 0.34, 0.25))


def hung(m, add):
    """What hangs on the frame: the two tanks, the chest behind the left one, the stack, the tail beam."""
    # Right: a capsule in two straps.
    c, r, half = (-8.7, -1.1, -4.4), 2.3, 4.9
    dome = [(-half, 0.05), (-half + 0.15, 0.9), (-half + 0.6, 1.6), (-half + 1.4, 2.1), (-half + 2.2, r)]
    add(revolve("tank", c, (0, 0, 1), dome + [(-t, q) for t, q in reversed(dome)], m["pod"], 20))
    for dz in (-2.4, 2.4):
        add(lathe(f"tank_strap{dz}", (c[0], c[1], c[2] + dz), (0, 0, 1), [(-0.4, r - 0.05), (-0.4, r + 0.3), (0.4, r + 0.3), (0.4, r - 0.05)], m["iron"], 20))
        add(block(f"tank_hanger{dz}", (-9.2, 0.8, c[2] + dz - 0.3), (-RAIL_X, 1.9, c[2] + dz + 0.3), m["iron"], 0))
    add(cylinder("tank_cap", (c[0] - 1.0, c[1] + 2.3, c[2]), 0.6, 0.8, m["yellow"], axis="y", segments=10, bevel=0.12))
    # Left: a drum lying across, a chest behind it.
    x0, y, z = 5.9, -1.0, -1.4
    add(revolve("drum", (x0, y, z), (1, 0, 0), [(0, 0.05), (0, 1.9), (0.3, 2.2), (5.1, 2.2), (5.4, 1.95), (5.2, 1.85), (5.2, 0.05)], m["iron"], 18))
    for t in (1.2, 4.0):
        add(lathe(f"drum_strap{t}", (x0 + t, y, z), (1, 0, 0), [(-0.35, 2.15), (-0.35, 2.5), (0.35, 2.5), (0.35, 2.15)], m["dark"], 18))
    add(cylinder("drum_cap", (x0 + 5.4, y + 1.0, z + 0.3), 0.5, 0.6, m["yellow"], axis="x", segments=10, bevel=0.1))
    add(block("drum_hanger", (RAIL_X, 1.0, z - 1.6), (x0 + 4.6, 1.9, z + 1.6), m["iron"], 0))
    add(grained(block("locker", (6.0, -3.2, -9.4), (11.2, 1.6, -4.4), m["wood"]), 2))
    for zz in (-8.6, -5.2):
        add(block(f"locker_band{zz}", (5.8, -3.4, zz - 0.4), (11.4, 1.8, zz + 0.4), m["iron"], 0.08))
    # The stack up behind the pod's left end, out of the frame, held to the pod by two straps: short and wide, with a mouth like the pod's.
    x, top, z = STACK
    add(pipe("stack", [(5.4, -0.4, 3.0), (x, -0.4, 1.4), (x, 1.8, z), (x, top - 2.6, z)], 1.0, m["iron"], bend=1.8, sides=14, steps=4))
    add(lathe("stack_mouth", (x, top - 3.4, z), (0, 1, 0), [(0, 1.0), (0, 1.15), (1.2, 1.2), (2.2, 1.45), (2.9, 1.9), (3.3, 2.05), (3.55, 1.95), (3.5, 1.7), (2.6, 1.25), (1.2, 0.8)], m["iron"], 16))
    add(revolve("stack_shield", (x, 7.6, z), (0, 1, 0), [(0, 1.4), (7.4, 1.4)], m["grating"], 14, thickness=0.15))
    for yy in (8.6, 14.2):
        add(lathe(f"stack_clamp{yy}", (x, yy, z), (0, 1, 0), [(-0.4, 1.3), (-0.4, 1.7), (0.4, 1.7), (0.4, 1.3)], m["iron"], 14))
        add(block(f"stack_stay{yy}", (x - 0.45, yy - 0.35, z + 1.4), (x + 0.45, yy + 0.35, PZ - half_depth(yy, 0.95)), m["iron"], 0))
    # The tail: a forged beam with a hook and a lamp.
    add(lump("tail", [(x, y, z) for x, k in ((-11.6, 0.7), (-9.6, 1), (9.6, 1), (11.6, 0.7)) for y in (1.4 - 1.8 * k, 1.4 + 1.5 * k) for z in (TAIL_Z - 0.9, TAIL_Z + 1.0)], m["iron"], 0.25))
    add(lathe("ring", (0, -0.5, TAIL_Z - 1.6), (1, 0, 0), [(-0.32, 0.8), (-0.32, 1.3), (0.32, 1.3), (0.32, 0.8)], m["worn"], 12))
    add(block("hook", (-0.9, 0.3, TAIL_Z - 2.1), (0.9, 2.0, TAIL_Z - 0.7), m["iron"], 0.2))
    add(cylinder("tail_lamp", (9.2, 1.5, TAIL_Z - 1.1), 0.75, 0.7, m["lens"], axis="z", segments=12, bevel=0.15))

def floor(m, add):
    """The bed's floor, there whatever stands on it: planks along on bearers across, an iron edge with a pocket for each stake."""
    for i, z in enumerate((-2.6, -7.4, -12.2, -19.8, -27.4, -35.0)):
        add(grained(block(f"bearer{i}", (-BED_X + 0.3, RAIL_TOP, z - 0.75), (BED_X - 0.3, BED_TOP - 1.0, z + 0.75), m["wood2"], 0.1), 0))
    n = 8
    w = 2 * (BED_X - 0.3) / n
    for i in range(n):
        x = -BED_X + 0.3 + i * w
        joint = (-24.6, -13.0, -20.4, -28.6, -12.0, -23.0, -16.4, -27.0)[i]
        for k, (za, zb) in enumerate(((BED_FRONT, joint + 0.08), (joint - 0.08, BED_BACK - rng.uniform(-0.4, 0.8)))):
            dy = rng.uniform(-0.14, 0.0)
            add(block(f"plank{i}{k}", (x + 0.08, BED_TOP - 1.0 + dy, zb), (x + w - 0.08, BED_TOP + dy, za), m["wood"] if (i + k) % 3 else m["wood2"], 0.1))
    for side in (-1, 1):
        add(block(f"edge{side}", (side * (BED_X - 0.15), BED_TOP - 1.5, BED_BACK + 0.2), (side * (BED_X + 0.35), BED_TOP + 0.3, BED_FRONT - 0.2), m["iron"], 0.1))
        for i, z in enumerate(STAKES):
            add(block(f"pocket{side}{i}", (side * (BED_X + 0.3), BED_TOP - 1.7, z - 1.15), (side * (BED_X + 1.0), BED_TOP + 0.1, z + 1.15), m["iron"], 0.12))


STAKES = (-3.4, -13.8, -24.2, -34.6)


def build_body(m):
    parts = []
    add = collector(parts)
    pod(m, add)
    cab(m, add)
    shell(m, add)
    rack(m, add)
    girders(m, add)
    hung(m, add)
    floor(m, add)
    return parts


# --- the open bed -----------------------------------------------------------------------------------------------------------------------------

def stake_x(side, y):
    """The stakes' middle across at height y: they lean out."""
    return side * (BED_X + 0.65 + 0.1 * (y - BED_TOP))


def board(name, side, z0, z1, y, h, mat, add, seed, out=0.0):
    """A hewn board along the bed's side, inside the stakes, a little out of true."""
    n = 5
    mid = wavy((0, y, z0), (0, y + rng.uniform(-0.15, 0.15), z1), n, 0.35, seed)
    rows = []
    for dy, dx in ((-h / 2, -0.35), (h / 2, -0.35), (h / 2, 0.35), (-h / 2, 0.35)):
        rows.append([(stake_x(side, p.y + dy) - side * (1.05 - out) + side * dx, p.y + dy * (1 + 0.12 * noise.noise(Vector((seed, i, 3)))), p.z) for i, p in enumerate(mid)])
    add(grained(fk._ring_solid(name, [*rows, rows[0]], mat, False, 0.1), 2))


def build_bed(m):
    """The bed while no body is fitted: four stakes a side, boards and one plate of the pod's skin between them, the right side's middle open for
    loading; a chest across its head, and a rail of hooks along the left side."""
    parts = []
    add = collector(parts)
    t = BED_TOP
    for side in (-1, 1):
        for i, z in enumerate(STAKES):
            top = t + (6.6, 7.4, 6.2, 7.0)[(i + (side > 0)) % 4]
            add(bar(f"stake{side}{i}", (stake_x(side, t - 1.5), t - 1.5, z), (stake_x(side, top), top, z), 1.35, 1.25, m["wood2"], up=(0, 0, 1), edge=0.14))
    # Left: a low board all along, a second one over its front half, the pod's own skin in the bay behind it.
    board("board_l0", 1, -1.4, -19.6, t + 1.35, 2.0, m["wood"], add, 1.0)
    board("board_l1", 1, -18.4, -36.4, t + 1.25, 1.9, m["wood2"], add, 2.0, 0.1)
    board("board_l2", 1, -1.8, -25.2, t + 3.7, 1.8, m["wood2"], add, 3.0)
    x = stake_x(1, t + 3)
    outline = ((t + 2.4, -25.0), (t + 5.2, -25.3), (t + 6.1, -27.6), (t + 5.9, -31.8), (t + 5.0, -34.0), (t + 2.3, -34.3))
    add(lump("skin_plate", [(x - 0.75 + d, y, z) for y, z in outline for d in (-0.35, 0.35)], m["pod"], 0.14))
    # Right: boards in the first and the last bay, a rope across the middle one.
    board("board_r0", -1, -1.4, -14.6, t + 1.35, 2.0, m["wood2"], add, 4.0)
    board("board_r1", -1, -1.8, -14.2, t + 3.7, 1.9, m["wood"], add, 5.0)
    board("board_r2", -1, -23.0, -36.6, t + 1.3, 2.0, m["wood"], add, 6.0)
    board("board_r3", -1, -23.4, -35.4, t + 3.6, 1.8, m["wood2"], add, 7.0)
    x = stake_x(-1, t + 3.4)
    add(pipe("gap_rope", [(x, t + 3.6, -13.6), (x, t + 2.6, -18.6), (x, t + 3.4, -24.2)], 0.2, m["rope"], bend=3, sides=5, steps=3))
    # The tail board.
    add(grained(block("tail_board", (-BED_X + 0.6, t - 0.1, BED_BACK + 0.1), (BED_X - 0.6, t + 2.1, BED_BACK + 0.9), m["wood"]), 0))
    # The chest: a trunk as wide as the bed between the boards, two domed lids of slats, iron over them and round its corners.
    x1, z0, z1, h = 9.7, CHEST_BACK, BED_FRONT - 0.6, 5.0
    for i, (ya, yb) in enumerate(((-0.05, 2.45), (2.55, h))):
        add(grained(block(f"chest{i}", (-x1 + 0.1 * i, t + ya, z0 + 0.08 * i), (x1 - 0.1 * i, t + yb, z1), m["wood2" if i else "wood"], 0.12), 0))
    arc = [(t + h - 0.1 + 1.9 * math.sin(math.pi * i / 5) ** 0.8, (z0 + z1) / 2 + ((z1 - z0) / 2 + 0.25) * math.cos(math.pi * i / 5)) for i in range(6)]
    for i, (xa, xb) in enumerate(((-x1 - 0.2, -0.15), (0.15, x1 + 0.2))):
        for k, ((ya, za), (yb, zb)) in enumerate(zip(arc, arc[1:])):
            yc, zc = t + h - 0.6, (z0 + z1) / 2
            slat = [(x, y + (yc - y) * d, z + (zc - z) * d) for x in (xa, xb) for y, z in ((ya, za - 0.04), (yb, zb + 0.04)) for d in (0, 0.16)]
            add(grained(lump(f"lid{i}{k}", slat, m["wood"] if (i + k) % 2 else m["wood2"], 0.06), 0))
        for k, x in enumerate((xa + 1.7, xb - 1.7)):
            strap = [(x, t + h - 2.6, z0 - 0.3), (x, arc[-1][0], arc[-1][1] - 0.05), *((x, y + 0.08, z) for y, z in reversed(arc[1:-1])), (x, arc[0][0], arc[0][1] + 0.05)]
            add(sweep(f"lid_strap{i}{k}", strap, [(-0.5, -0.1), (0.5, -0.1), (0.5, 0.16), (-0.5, 0.16)], m["iron"], up=(0, 1, 0.02)))
        add(block(f"hasp{i}", ((xa + xb) / 2 - 0.6, t + h - 1.6, z0 - 0.35), ((xa + xb) / 2 + 0.6, t + h + 0.1, z0 - 0.02), m["worn"], 0.1))
    for x in (-x1, x1):
        add(block(f"chest_corner{x}", (x - 0.8, t, z0 - 0.15), (x + 0.15 * (1 if x > 0 else -1), t + h - 0.3, z0 + 0.9) if x > 0 else (x - 0.15, t + h - 0.3, z0 + 0.9), m["iron"], 0.08))
    # Two lashings round the spare wheel that leans on it (the code draws the wheel), tied to the chest's straps.
    cx, cy, cz = SPARE
    for i, a in enumerate((-38, 38)):
        c = Vector((cx + 3.9 * math.sin(math.radians(a)), cy + 3.9 * math.cos(math.radians(a)), cz))
        out = Vector((math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
        loop = [c + out * r + Vector((0, 0, d)) for r, d in ((1.15, 1.2), (1.25, 0), (1.15, -1.2), (0.4, -2.0), (-0.9, -1.9), (-1.2, 0), (-0.9, 1.9), (0.4, 2.0), (1.15, 1.2))]
        add(pipe(f"lashing{i}", loop, 0.2, m["rope"], bend=0.5, sides=5, steps=1))
    # The rail of hooks along the left stakes, with what hangs there.
    y = t + 6.0
    x = stake_x(1, y) - 0.9
    add(pipe("hook_rail", [(x, y, -2.4), (x, y, -25.0)], 0.35, m["iron"], sides=7))
    for i, z in enumerate((-11.6, -15.4, -18.0, -21.8)):
        add(pipe(f"hook{i}", [(x, y + 0.45, z), (x - 0.55, y + 0.1, z), (x - 0.55, y - 0.9, z), (x - 1.0, y - 0.9, z), (x - 1.0, y - 0.4, z)], 0.14, m["worn"], bend=0.3, sides=5, steps=1))
    for i, (z, r, mat) in enumerate(((-11.6, 1.5, m["canvas"]), (-21.8, 1.35, m["canvas"]))):
        add(revolve(f"sack{i}", (x - 1.3, y - 1.0, z), (0, -1, 0), [(0, 0.35), (0.35, 0.3), (0.8, r * 0.75), (1.8, r), (3.0, r * 0.95), (3.6, r * 0.5), (3.7, 0.05)], mat, 10))
    for k in range(3):
        add(lathe(f"coil{k}", (x - 0.9 - 0.32 * k, y - 2.0 - 0.1 * k, -16.7), (1, 0, 0.1 * k), [(-0.2, 1.1), (-0.2, 1.5), (0.2, 1.5), (0.2, 1.1)], m["rope"], 14))
    return parts


# --- the axles --------------------------------------------------------------------------------------------------------------------------------

def build_axles(m, lifted):
    """A suspension: each axle's differential and housing at the wheels' rest height, a spring pack under each rail with its hangers, a damper by each
    wheel, the transfer box and the shafts, the front pair's track rod. The lifted one sits LIFT lower, on blocks, with a second damper."""
    parts = []
    add = collector(parts)
    y = HUB_Y - (LIFT if lifted else 0.0)
    for z in (FRONT_Z, REAR_Z):
        add(revolve(f"diff{z}", (0, y, z - 1.7), (0, 0, 1), [(0, 0.6), (0.3, 1.2), (1.1, 1.75), (2.3, 1.75), (3.1, 1.2), (3.4, 0.6)], m["iron"], 14))
        add(cylinder(f"housing{z}", (0, y, z), 0.85, 2 * RAIL_X + 3.2, m["iron"], axis="x", segments=10, bevel=0))
        for side in (-1, 1):
            for k, (half, dy) in enumerate(((4.4, 0.95), (3.2, 1.35), (2.0, 1.75))):
                add(block(f"leaf{side}{z}{k}", (side * RAIL_X - 0.5, y - dy - 0.42, z - half), (side * RAIL_X + 0.5, y - dy, z + half), m["dark" if k % 2 else "iron"], 0.05))
            add(block(f"clip{side}{z}", (side * RAIL_X - 0.75, y - 2.3, z - 0.7), (side * RAIL_X + 0.75, y + 1.0, z + 0.7), m["dark"], 0.1))
            for end in (-1, 1):
                add(bar(f"hanger{side}{z}{end}", (side * RAIL_X, y - 1.2, z + end * 4.2), (side * RAIL_X, 0.3, z + end * 4.7), 0.5, 0.9, m["iron"], up=(0, 0, 1), edge=0))
            if lifted:
                add(block(f"block{side}{z}", (side * RAIL_X - 0.55, y + 0.9, z - 1.2), (side * RAIL_X + 0.55, 0.0, z + 1.2), m["worn"], 0.05))
            for dz in (1.7, -1.7) if lifted else (1.7,):
                tx, bx = (RAIL_X + 1.1, RAIL_X + 2.0) if z == FRONT_Z else (RAIL_X - 1.1, RAIL_X - 1.6)
                top, low = Vector((side * tx, 2.2, z + dz)), Vector((side * bx, y - 0.4, z + dz * 0.7))
                add(pipe(f"damper{side}{z}{dz}", [top.lerp(low, 0.3), low], 0.28, m["worn"], sides=7))
                add(pipe(f"damper_body{side}{z}{dz}", [top, top.lerp(low, 0.55)], 0.5, m["dark"], sides=8))
    add(bar("track_rod", (-6.2, y - 0.2, FRONT_Z - 2.6), (6.2, y - 0.2, FRONT_Z - 2.6), 0.5, 0.5, m["worn"], edge=0))
    tz = 0.5
    add(block("transfer", (-1.5, y + 0.4, tz - 1.7), (1.5, 1.2, tz + 1.7), m["iron"], 0.2))
    add(pipe("shaft_front", [(0, y + 0.8, tz + 1.6), (0, y, FRONT_Z - 1.6)], 0.42, m["dark"], sides=8))
    add(pipe("shaft_rear", [(0, y + 0.8, tz - 1.6), (0, y, REAR_Z + 1.6)], 0.45, m["dark"], sides=8))
    add(pipe("shaft_in", [(0, 2.4, ENGINE[2] - 4.0), (0, y + 2.6, tz + 1.4)], 0.45, m["dark"], sides=8))
    return parts


# --- dirt ---------------------------------------------------------------------------------------------------------------------------------------

_GRIME = fk.grime(-8, 11, dark=0.62, patch=0.16, size=11.0, seed=3.0)
# Rust that runs down the pod: x, the angle it starts at, its half width, its length.
_RUNS = [(at(x, a), w, length) for x, a, w, length in ((-7.6, 172, 0.9, 6), (2.4, 174, 1.1, 7.5), (-1.4, 175, 0.7, 3.5), (8.0, 118, 1.0, 11), (0.0, 357, 1.0, 6), (2.2, 358, 0.7, 4),
                                                       (-6.4, 33, 1.2, 8), (-9.8, 128, 0.8, 7), (8.4, 20, 1.1, 9))]


def dirt(p, name):
    """The share of light a point gives back in red, green and blue: dirt from the ground up on everything; on the pod also what the rain washed down
    it and rust in runs under its openings."""
    base = _GRIME(p)
    if name not in ("Pod", "PodRim"):
        return base, base, base
    wash = noise.noise(Vector((p[0] * 0.55, p[1] * 0.07 + 3, p[2] * 0.55)))
    base *= 1 - 0.26 * max(0.0, wash)
    k = 0.0
    for c, w, length in _RUNS:
        down = c[1] - p[1]
        if abs(p[2] - c[2]) < 5 and -0.6 < down < length:
            fade = 1 - max(0.0, down) / length
            k = max(k, fade * (1 - abs(p[0] - c[0]) / (w * (0.55 + 0.45 * fade))))
    return base * (1 - 0.12 * k), base * (1 - 0.30 * k), base * (1 - 0.44 * k)
