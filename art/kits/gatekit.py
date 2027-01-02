"""What a town's gates are made of, for the vehicles built of them (the Biter, the Brick), on top of formkit and blendkit: thick bevelled panels with a pressed-in
field, beams of an H section, rods, horns, rope lashings, and the flat places (Face) they are laid out on. Game space as in formkit. Every bevel can carry a paler
material of its own (worn): the bare metal at a plate's edges that all of the game's own machines show.
"""
import math
import random

import bmesh
from mathutils import Vector

from common.blendkit import B, mesh_object
from common.formkit import V, _ring_solid, bevel, bolts, cut, grid, sweep


def worn(ob, m, edge=None, width=None):
    """Gives ob's bevels (its bevel modifiers) the worn material: the pale "edge" on painted plates, "bare" on dark steel. width adds a bevel
    when there is none."""
    if width:
        bevel(ob, width, 1, 30)
    edge = edge or ("bare" if ob.data.materials[0] in (m["iron"], m["dark"], m["steel"]) else "edge")
    ob.data.materials.append(m[edge])
    for mod in ob.modifiers:
        if mod.type == "BEVEL":
            mod.material = len(ob.data.materials) - 1
    return ob


class Face:
    """A flat place in game space: from o along u and v (v is squared to u), facing u x v."""

    def __init__(self, o, u, v):
        self.o, self.u = V(o), V(u).normalized()
        self.w = self.u.cross(V(v)).normalized()
        self.v = self.w.cross(self.u)

    @staticmethod
    def through(o, a, b):
        """The face with its origin at o, u toward a and v on b's side."""
        return Face(o, V(a) - V(o), V(b) - V(o))

    def at(self, a, b, c=0.0):
        return tuple(self.o + self.u * a + self.v * b + self.w * c)

    def flat(self, p):
        """A game point's (across, up) on the face."""
        d = V(p) - self.o
        return d.dot(self.u), d.dot(self.v)

    def turned(self, back):
        """The same place seen from behind, back units further in."""
        return Face(self.at(0, 0, -back), -self.u, self.v)


def rect(w0, w1, h0, h1, cut=0.0, cuts=None):
    """A rectangle's outline with its corners cut off: cut for all, or cuts (low u low v, high u low v, high high, low high)."""
    a, b, c, d = cuts or (cut,) * 4
    pts = []
    for (x, y), k, (first, second) in (((w0, h0), a, ((0, 1), (1, 0))), ((w1, h0), b, ((-1, 0), (0, 1))), ((w1, h1), c, ((0, -1), (-1, 0))),
                                       ((w0, h1), d, ((1, 0), (0, -1)))):
        if k:
            pts += [(x + first[0] * k, y + first[1] * k), (x + second[0] * k, y + second[1] * k)]
        else:
            pts.append((x, y))
    return pts


def area(outline):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1])) / 2


def shrink(outline, d):
    """The outline moved in by d, its corners mitred."""
    pts = [Vector(p) for p in (outline if area(outline) > 0 else outline[::-1])]
    out = []
    for i, p in enumerate(pts):
        e0, e1 = (p - pts[i - 1]).normalized(), (pts[(i + 1) % len(pts)] - p).normalized()
        n0, n1 = Vector((-e0.y, e0.x)), Vector((-e1.y, e1.x))
        k = n0 + n1
        out.append(tuple(p + k * (d / max(0.35, k.dot(n0)))))
    return out


def panel(name, face, outline, thick, m, mat="taupe", field=None, border=0.8, sink=0.24, slope=0.24, edge=0.13):
    """A gate panel: its outline [(across, up)] on face, thick behind it; with a border its middle is pressed in by sink over a slope, in the
    material field when there is one. Its edges are worn."""
    outline = list(outline if area(outline) > 0 else outline[::-1])
    if border:
        # An edge shorter than what the border takes off its two corners folds over.
        inner = shrink(outline, border + slope)
        for (a, b), (c, d) in zip(zip(outline, outline[1:] + outline[:1]), zip(inner, inner[1:] + inner[:1])):
            if (Vector(b) - Vector(a)).dot(Vector(d) - Vector(c)) <= 0.02:
                print(f"FOLD: panel {name}: the border folds over at the edge {a} to {b}: left flat")
                border = 0
                break
    bm = bmesh.new()
    front = [bm.verts.new(B(face.at(a, b))) for a, b in outline]
    rear = [bm.verts.new(B(face.at(a, b, -thick))) for a, b in outline]
    f = bm.faces.new(front)
    bm.faces.new(rear[::-1])
    n = len(outline)
    for i in range(n):
        k = (i + 1) % n
        bm.faces.new((front[k], front[i], rear[i], rear[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if border:
        bmesh.ops.inset_region(bm, faces=[f], thickness=border, use_even_offset=True)
        walls = bmesh.ops.inset_region(bm, faces=[f], thickness=slope, depth=-sink, use_even_offset=True)["faces"]
        if field:
            f.material_index = 1
            for w in walls:
                w.material_index = 1
    ob = mesh_object(name, bm, m[mat])
    if field:
        ob.data.materials.append(m[field])
    if edge:
        worn(ob, m, width=edge)
    return ob


def cutter(name, face, outline, m, depth=2.5):
    """A closed prism through a face, for formkit.cut: outline [(across, up)] on it, depth to both sides."""
    return panel(name, Face(face.at(0, 0, depth), face.u, face.v), outline, 2 * depth, m, "dark", border=0, edge=0)


def corner_bolts(name, face, outline, inset, m, mat="steel", radius=0.32, height=0.22, lift=0.0, apart=2.2, skip=()):
    """One heavy bolt head by each corner of a panel; of corners closer than apart only the first gets one."""
    spots = []
    for i, p in enumerate(shrink(outline, inset)):
        if i not in skip and all(math.dist(p, q) >= apart for q in spots):
            spots.append(p)
    return bolts(name, [(face.at(a, b, lift), face.w) for a, b in spots], m[mat], radius, height)


def frame_rim(name, face, outline, width, height, m, mat="iron", edge=0.09, lift=0.0):
    """A raised rim along an outline on a face: a slit's lip, a hatch's frame. width across the rim, height off the face."""
    outline = outline if area(outline) > 0 else outline[::-1]
    path = [face.at(a, b, lift) for a, b in outline]
    w = width / 2
    return worn(sweep(name, path, [(-w, -height * 0.4), (w, -height * 0.4), (w, height), (-w, height)], m[mat], closed=True, up=tuple(face.w), edge=edge), m)


def beam(name, a, b, width, height, m, mat="iron", up=(0, 1, 0), edge=0.11):
    """A square beam between two game points with worn edges."""
    w, h = width / 2, height / 2
    return worn(sweep(name, [a, b], [(-w, -h), (w, -h), (w, h), (-w, h)], m[mat], up=up, edge=edge), m)


def hbeam(name, path, width, height, m, mat="iron", up=(0, 1, 0), flange=0.34, web=0.34, edge=0.08):
    """A gate's beam of an H section along game points: its two flanges width wide, square to up, height from outside to outside."""
    w, h, s = width / 2, height / 2, web / 2
    t = flange
    profile = [(-w, -h), (w, -h), (w, -h + t), (s, -h + t), (s, h - t), (w, h - t), (w, h), (-w, h), (-w, h - t), (-s, h - t), (-s, -h + t), (-w, -h + t)]
    return worn(sweep(name, path, profile, m[mat], up=up, edge=edge), m)


def ball(name, at, radius, mat, squash=1.0, detail=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=radius)
    for v in bm.verts:
        v.co = B(at) + Vector((v.co.x, v.co.y, v.co.z * squash))
    return mesh_object(name, bm, mat)


def rod(name, a, b, radius, mat, sides=8, point=0.0):
    """A round bar between two game points, its far end drawn out to a point over that length."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    u = d.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
    v = d.cross(u)
    stations = [(a, radius), (b, radius)] if not point else [(a, radius), (b - d * point, radius), (b - d * point * 0.98, radius * 1.7), (b, 0.03)]
    rows = [[tuple(p + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r) for p, r in stations] for k in range(sides)]
    rows.append(rows[0])
    return _ring_solid(name, rows, mat, False, 0)


def clip(poly, inside, cross):
    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        if inside(p):
            out.append(p)
        if inside(p) != inside(q):
            out.append(cross(p, q))
    return out


def clip_convex(poly, outline):
    """poly cut down to the convex outline (both [(across, up)])."""
    outline = outline if area(outline) > 0 else outline[::-1]
    for a, b in zip(outline, outline[1:] + outline[:1]):
        def side(p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

        def cross(p, q):
            t = side(p) / (side(p) - side(q))
            return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        poly = clip(poly, lambda p: side(p) >= 0, cross)
        if len(poly) < 3:
            return []
    return poly


def lashing(name, at, axis, width, height, m, turns=3, wire=0.13, up=(0, 1, 0), mat="rope", rng=None):
    """Turns of rope round a beam of width by height at a game point, its length along axis."""
    rng = rng or random.Random(4)
    d = V(axis).normalized()
    side = d.cross(V(up)).normalized()
    top = side.cross(d).normalized()
    parts = []
    for i in range(turns):
        c = V(at) + d * ((i - (turns - 1) / 2) * wire * 1.8)
        w, h = width / 2 + wire, height / 2 + wire
        tilt = rng.uniform(-0.12, 0.12)
        path = [c + side * x + top * y + d * (tilt * x / w) for x, y in ((-w, -h * 0.75), (-w * 0.75, -h), (w * 0.75, -h), (w, -h * 0.75), (w, h * 0.75),
                                                                      (w * 0.75, h), (-w * 0.75, h), (-w, h * 0.75))]
        ring = [(wire * math.cos(math.tau * k / 6), wire * math.sin(math.tau * k / 6)) for k in range(6)]
        parts.append(sweep(f"{name}{i}", [tuple(p) for p in path], ring, m[mat], closed=True, up=tuple(d)))
    return parts


def horn(name, path, radii, mat, thickness=0.12, squash=1.0, sides=12, up=(0, 1, 0)):
    """A round pipe of changing radius along game points, open at both ends: an exhaust stub, a funnel. squash flattens it
    along up."""
    path = [V(p) for p in path]
    d = (path[1] - path[0]).normalized()
    u = d.cross(V(up))
    u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
    rows = []
    for i, p in enumerate(path):
        t = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        t.normalize()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rows.append([tuple(p + (u * math.cos(math.tau * k / sides) + v * (math.sin(math.tau * k / sides) * squash)) * radii[i]) for k in range(sides)])
    # Facing outward: the winding is known here, so the rows' order settles it instead of a guess from a middle point.
    ob = grid(name, rows, mat, 0, closed=True)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.faces.ensure_lookup_table()
    f = bm.faces[0]
    f.normal_update()
    if f.normal.dot(f.calc_center_median() - B(path[0])) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    if thickness:
        mod = ob.modifiers.new("solid", "SOLIDIFY")
        mod.thickness, mod.offset, mod.use_even_offset = thickness, -1.0, True
    return ob
