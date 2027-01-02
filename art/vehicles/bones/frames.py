"""Bone, horn, hide and lashings for the Bones: what a hunter has on the kill and in the hut, beside formkit's plates
and blendkit's boxes. Everything takes game points (units of 10 cm; x across, y up, z forward) and returns Blender objects for blendkit.join.

A bone is a limb (a tube of changing, uneven section through points) or several of them fused: melted into one closed skin and thinned out to
a number of triangles, so that a knob, a blade or a socket grows out of the shaft instead of sticking in it.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

from common.blendkit import B, mesh_object
from common.formkit import V, apply, capped, grid

TO_BLENDER = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))


def spline(points, steps=4):
    """A smooth curve (Catmull-Rom) through tuples of any one length."""
    pts = [tuple(float(c) for c in p) for p in points]
    first, last = tuple(2 * a - b for a, b in zip(pts[0], pts[1])), tuple(2 * a - b for a, b in zip(pts[-1], pts[-2]))
    row = [first] + pts + [last]
    out = []
    for i in range(1, len(row) - 2):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - 3 * c + d - a) * t ** 3)
                             for a, b, c, d in zip(*row[i - 1:i + 3])))
    return out + [pts[-1]]


def frames(pts, up=(0, 1, 0)):
    """(along, up, side) at every point of a way, carried along it without a twist; up is only a hint for the first."""
    pts = [V(p) for p in pts]
    out, u = [], V(up)
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = u - t * u.dot(t)
        u = u.normalized() if u.length > 1e-4 else t.orthogonal().normalized()
        out.append((t, u, u.cross(t).normalized()))
    return out


def limb(name, stations, mat, sides=8, steps=4, up=(0, 1, 0), rough=0.0, size=0.8, seed=0.0, round_=0.6, tile=None):
    """A closed tube through stations (x, y, z, radius[, radius along up]) with rounded ends, its skin uneven by rough at a grain of size: a
    bone's shaft, a horn, a rib, a strand. round_ is how far an end bulges, in radii (0 cuts it off)."""
    st = spline([(*s[:3], s[3], s[4] if len(s) > 4 else s[3]) for s in stations], steps)
    fr = frames([s[:3] for s in st], up)
    rings = [(V(s[:3]), max(0.01, s[3]), max(0.01, s[4]), f) for s, f in zip(st, fr)]
    if round_:
        for end, way in ((0, -1), (-1, 1)):
            p, a, b, f = rings[end]
            r = min(a, b) * round_
            extra = [(p + f[0] * (way * r * k), a * s, b * s, f) for k, s in ((0.62, 0.78), (1.0, 0.35))]
            rings = extra[::-1] + rings if end == 0 else rings + extra
    rows = []
    for p, a, b, (t, u, v) in rings:
        row = []
        for k in range(sides):
            c, s = math.cos(math.tau * k / sides), math.sin(math.tau * k / sides)
            q = p + v * (c * a) + u * (s * b)
            if rough:
                q += (v * c + u * s) * (noise.noise(q / size + Vector((seed, seed * 1.7, 3.1))) * rough)
            row.append(tuple(q))
        rows.append(row)
    return capped(name, rows, mat, tile)


def blob(name, centre, radii, mat, axes=None, sub=2):
    """An ellipsoid with its half axes radii along axes (three game directions; default x, y, z)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    ax = [V(a).normalized() for a in axes] if axes else [Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))]
    for v in bm.verts:
        c = v.co.copy()
        v.co = B(V(centre) + ax[0] * (c.x * radii[0]) + ax[1] * (c.y * radii[1]) + ax[2] * (c.z * radii[2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def hoop(name, centre, axis, radius, minor, mat, segments=14, sides=6, squash=1.0):
    """A ring round a game direction: a socket's rim, a band."""
    t = V(axis).normalized()
    u = Vector((0, 1, 0)) - t * t.y
    u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
    v = t.cross(u)
    bm = bmesh.new()
    rings = []
    for i in range(segments):
        a = math.tau * i / segments
        d = u * math.cos(a) + v * (math.sin(a) * squash)
        rings.append([bm.verts.new(B(V(centre) + d * radius + (d * math.cos(b) + t * math.sin(b)) * minor)) for b in (math.tau * k / sides for k in range(sides))])
    for i in range(segments):
        p, q = rings[i], rings[(i + 1) % segments]
        for k in range(sides):
            bm.faces.new((p[k], p[(k + 1) % sides], q[(k + 1) % sides], q[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def fuse(name, parts, mat, voxel=0.12, tris=1500, smooth=4, rough=0.0, size=0.5, seed=0.0):
    """Melts closed parts into one closed skin at a grain of voxel, rounds the joints (smooth passes), makes it uneven and thins it to about
    tris triangles."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    if len(parts) > 1:
        bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    mod = ob.modifiers.new("melt", "REMESH")
    mod.mode, mod.voxel_size, mod.use_smooth_shade = "VOXEL", voxel, True
    if smooth:
        mod = ob.modifiers.new("round", "SMOOTH")
        mod.factor, mod.iterations = 0.5, smooth
    apply(ob)
    me = ob.data
    if rough:
        for v in me.vertices:
            v.co += v.normal * (noise.noise(v.co / size + Vector((seed, 2.3 * seed, 0.7))) * rough
                                + noise.noise(v.co / (size * 0.35) + Vector((7, seed, 1.7))) * rough * 0.35)
    mod = ob.modifiers.new("thin", "DECIMATE")
    mod.ratio = min(1.0, tris / max(1, sum(len(f.vertices) - 2 for f in me.polygons)))
    apply(ob)
    me = ob.data
    me.materials.clear()
    me.materials.append(mat)
    for f in me.polygons:
        f.material_index, f.use_smooth = 0, True
    return ob


def drop(ob, start, way):
    """The game point where a ray from start along way meets ob's skin (start if it misses)."""
    hit, at, _, _ = ob.ray_cast(B(start), B(way))
    return (-at.x, at.z, at.y) if hit else tuple(start)


def put(ob, at, side, up, along, scale=1.0, copy=True):
    """ob (modelled round the origin) at a game point, its x, y and z turned to side, up and along; a copy with its own mesh by default."""
    if copy:
        ob = ob.copy()
        ob.data = ob.data.copy()
        bpy.context.collection.objects.link(ob)
    turn = Matrix((V(side).normalized(), V(up).normalized(), V(along).normalized())).transposed()
    ob.matrix_world = Matrix.Translation(B(at)) @ (TO_BLENDER @ turn @ TO_BLENDER.transposed()).to_4x4() @ Matrix.Diagonal((scale, scale, scale, 1))
    return ob


def wrap(name, centre, axis, radius, mat, turns=3, width=0.24, segments=9, squash=1.0, rng=None, up=(0, 1, 0), thick=0.09):
    """A lashing: turns of a strip of hide, width across, side by side round a joint, each a little askew; squash is its section's second axis
    (along up) over radius."""
    rng = rng or random.Random(len(name))
    t = V(axis).normalized()
    u = V(up) - t * V(up).dot(t)
    u = u.normalized() if u.length > 1e-3 else t.orthogonal().normalized()
    v = u.cross(t)
    rows = []

    def ring(h, r, lean, roll):
        rows.append([tuple(V(centre) + t * (h + lean * math.cos(a + roll)) + v * (math.cos(a) * r) + u * (math.sin(a) * (r - radius + radius * squash)))
                     for a in (math.tau * k / segments for k in range(segments))])
    for i in range(turns):
        h, r, lean, roll = (i - turns / 2) * width, radius + thick * rng.uniform(0.8, 1.5), rng.uniform(0.04, 0.09), rng.uniform(0, math.tau)
        ring(h, radius - 0.03, lean if not i else lean * 0.5, roll)
        ring(h + 0.14 * width, r, lean, roll)
        ring(h + 0.84 * width, r + rng.uniform(-0.02, 0.03), lean, roll)
    ring(turns / 2 * width, radius - 0.05, lean, roll)
    return grid(name, rows, mat, closed=True)


def cord(name, points, radius, mat, sides=5, steps=3):
    """A rope, a sinew or a thong through points."""
    return limb(name, [(*p, radius) for p in points], mat, sides, steps, round_=0.0)
