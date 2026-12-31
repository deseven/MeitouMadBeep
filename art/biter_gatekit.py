"""What a town's gates are made of, for the gate-built Biter (build_biter.py), on top of formkit and blendkit: thick bevelled panels with a
pressed-in field, beams of an H section, a portcullis, hazard boards, chains, rope lashings, strap hinges, lipped slots. Game space as in
formkit. Every bevel can carry a paler material of its own (worn): the bare metal at a plate's edges that all of the game's own machines show.
"""
import math
import random

import bmesh
from mathutils import Vector

from blendkit import B, hull, mesh_object
from formkit import V, _ring_solid, bevel, bolts, cut, grid, revolve, sweep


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


def portcullis(name, face, us, vs, m, mat="iron", radius=0.24, joint=0.46, spike=1.3, skip=()):
    """A gate's grating on a face: round bars up at us and across at vs, a forged ball at every crossing, the upright bars' lower ends drawn
    out to spikes below the lowest crossbar; skip leaves out crossings' upright pieces by (column, row)."""
    parts = []
    for i, u in enumerate(us):
        for j in range(len(vs) - 1):
            if (i, j) not in skip:
                parts.append(rod(f"{name}u{i}{j}", face.at(u, vs[j]), face.at(u, vs[j + 1]), radius, m[mat], 7))
        if spike:
            parts.append(rod(f"{name}s{i}", face.at(u, vs[0]), face.at(u, vs[0] - spike), radius * 0.9, m[mat], 7, point=spike * 0.75))
    for j, v in enumerate(vs):
        parts.append(rod(f"{name}v{j}", face.at(us[0], v), face.at(us[-1], v), radius, m[mat], 7))
    for i, u in enumerate(us):
        for j, v in enumerate(vs):
            parts.append(ball(f"{name}b{i}{j}", face.at(u, v), joint, m["steel"], detail=1))
    return parts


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


def stripes(name, face, outline, m, width=0.9, gap=0.8, slant=0.8, mat="yellow", lift=0.05, start=0.0):
    """Painted slanting stripes on a face within a convex outline, a hair proud of it."""
    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
    h = max(ys) - min(ys)
    parts, x, i = [], min(xs) - h * slant + start, 0
    while x < max(xs):
        band = [(x, min(ys)), (x + width, min(ys)), (x + width + h * slant, max(ys)), (x + h * slant, max(ys))]
        poly = clip_convex(band, outline)
        if len(poly) >= 3 and area(poly) > 0.05:
            parts.append(panel(f"{name}{i}", Face(face.at(0, 0, lift), face.u, face.v), poly, lift + 0.03, m, mat, border=0, edge=0))
            i += 1
        x += width + gap
    return parts


def cross_mark(name, face, cx, cy, size, width, m, mat="yellow", lift=0.05):
    """A painted X."""
    parts = []
    for i, a in enumerate((45, 135)):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        k = size * (1.0 if i == 0 else 0.92)
        out = [(cx + c * p - s * q, cy + s * p + c * q) for p, q in ((-k, -width / 2), (k, -width / 2), (k, width / 2), (-k, width / 2))]
        parts.append(panel(f"{name}{i}", Face(face.at(0, 0, lift + 0.06 * i), face.u, face.v), out, lift + 0.03 + 0.1 * i, m, mat, border=0, edge=0))
    return parts


def chain(name, a, b, m, mat="steel", pitch=0.72, wire=0.1, width=0.3, sag=0.0):
    """A chain between two game points."""
    a, b = V(a), V(b)
    n = max(2, round((b - a).length / pitch))
    return links(name, [a.lerp(b, i / n) - Vector((0, sag * 4 * (i / n) * (1 - i / n), 0)) for i in range(n + 1)], m, mat, wire, width)


def links(name, pts, m, mat, wire, width):
    """A chain's links from each game point to the next, by turns flat and upright."""
    bm = bmesh.new()
    for i in range(len(pts) - 1):
        p, q = pts[i], pts[i + 1]
        d = (q - p).normalized()
        s = d.cross(Vector((0, 1, 0)))
        s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0))
        t = d.cross(s)
        across = (s + t).normalized() if i % 2 else (s - t).normalized()
        normal = d.cross(across)
        half = (q - p).length / 2 + wire * 1.6
        mid = (p + q) / 2
        ring = []
        for x, y in ((-1, -0.55), (-0.6, -1), (0.6, -1), (1, -0.55), (1, 0.55), (0.6, 1), (-0.6, 1), (-1, 0.55)):
            c = mid + d * (x * (half - wire)) + across * (y * width)
            o = (d * x * 0.8 + across * y).normalized()
            ring.append([bm.verts.new(B(c + o * (wire * u) + normal * (wire * v))) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))])
        for j in range(8):
            r0, r1 = ring[j], ring[(j + 1) % 8]
            for k in range(4):
                bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, m[mat])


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


def cross_lashing(name, at, width, depth, top, low, m, turns=2, wire=0.2, mat="rope", sides=6):
    """Rope that ties a beam along z to one across under it, at (x, z): over the upper beam (width wide, its top at height top), down its sides
    ahead of and behind the lower one (depth deep, its bottom at height low) and through under that."""
    parts = []
    for i in range(turns):
        w, d = width / 2 + wire, depth / 2 + wire * (1 + 1.85 * i)
        u, t, b, c = w - wire * 1.85 * i, top + wire, low - wire, 0.22
        half = [(-w + c, t, d), (w - c, t, d), (w, t - c, d), (w, b + 0.5, d), (u, b, d - c), (u, b, -d + c), (w, b + 0.5, -d), (w, t - c, -d)]
        path = [V((at[0] + x, y, at[1] + z)) for x, y, z in half + [(-x, y, -z) for x, y, z in half]]
        path += path[:2]
        side = Vector((0, 0, 1))
        rows = [[] for _ in range(sides)]
        for j, p in enumerate(path):
            along = (path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)]).normalized()
            side = (side - along * side.dot(along)).normalized()
            up = along.cross(side)
            for k in range(sides):
                rows[k].append(tuple(p + (side * math.cos(math.tau * k / sides) + up * math.sin(math.tau * k / sides)) * wire))
        parts.append(_ring_solid(f"{name}{i}", rows + [rows[0]], m[mat], False, 0))
    return parts


def curve(points, step=0.3):
    """Points along a smooth line through game points (Catmull-Rom), about step apart."""
    pts = [V(p) for p in points]
    pts = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1:i + 3]
        n = max(2, round((p2 - p1).length / step))
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-2])
    return out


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


def _square(axis, up):
    """The across and up directions square to an axis: across x up is the axis."""
    d = V(axis).normalized()
    top = (V(up) - d * V(up).dot(d)).normalized()
    return top.cross(d).normalized(), top, d


def band(name, path, width, thick, axis, m, mat="iron", closed=False, edge=0.05):
    """A flat iron band along game points that lie in one plane square to axis, width along axis, thick to the outer side of a path that runs
    counter-clockwise seen against axis."""
    w = width / 2
    return worn(sweep(name, path, [(0, -w), (thick, -w), (thick, w), (0, w)], m[mat], closed=closed, up=axis, edge=edge), m)


def hoop(name, at, axis, width, height, m, wide=0.8, thick=0.24, mat="iron", up=(0, 1, 0), cut=0.0, nuts=True):
    """An iron band round a beam of width by height at a game point, its length along axis; nuts puts a bolted lug with two heads on its top."""
    side, top, d = _square(axis, up)
    w, h = width / 2 + 0.02, height / 2 + 0.02
    corners = rect(-w, w, -h, h, cut) if cut else [(-w, -h), (w, -h), (w, h), (-w, h)]
    parts = [band(name, [tuple(V(at) + side * a + top * b) for a, b in corners], wide, thick, tuple(d), m, mat, True)]
    if nuts:
        parts.append(bolts(name + "_nuts", [(tuple(V(at) + side * (a * w * 0.55) + top * (h + thick)), tuple(top)) for a in (-1, 1)], m["steel"], 0.27, 0.24))
    return parts


def stirrup(name, at, axis, width, high, low, m, wide=0.8, thick=0.3, mat="iron"):
    """A U of flat iron that hangs one beam under another: from high over at down either side to low under it and across, its upper ends bolted."""
    side, top, d = _square(axis, (0, 1, 0))
    w = width / 2 + 0.02
    path = [V(at) - side * w + top * high, V(at) - side * w + top * low, V(at) + side * w + top * low, V(at) + side * w + top * high]
    parts = [band(name, [tuple(p) for p in path], wide, thick, tuple(d), m, mat)]
    spots = [(tuple(V(at) + side * (a * (w + thick)) + top * (high - 0.45 - 0.8 * k)), tuple(side * a)) for a in (-1, 1) for k in range(2)]
    spots += [(tuple(V(at) + side * (a * w * 0.6) + top * (low - thick)), tuple(-top)) for a in (-1, 1)]
    parts.append(bolts(name + "_bolts", spots, m["steel"], 0.24, 0.2))
    return parts


def post_cap(name, at, m, width=3.1, deep=3.1, high=0.5, up=(0, 1, 0), mat="iron", front=(0, 0, 1)):
    """A thick plate that closes a post's top, with a smaller one on it."""
    side, _, _ = _square(front, up)
    t = V(up).normalized()
    f = side.cross(t).normalized()

    def block(n, w, d, y0, y1, taper):
        pts = [V(at) + side * (a * (w / 2 - k)) + f * (b * (d / 2 - k)) + t * y for y, k in ((y0, 0.0), (y1, taper)) for a in (-1, 1) for b in (-1, 1)]
        return worn(hull(f"{name}{n}", [tuple(p) for p in pts], m[mat], 0.1), m)
    return [block("a", width, deep, 0.0, high, 0.1), block("b", width * 0.62, deep * 0.62, high - 0.02, high + 0.34, 0.22)]


def ring(name, centre, axis, radius, wire, mat, sides=14, thick=6):
    """A closed ring of round bar about an axis."""
    side, top, d = _square(axis, (0, 1, 0) if abs(V(axis).normalized().y) < 0.9 else (0, 0, 1))
    path = [tuple(V(centre) + side * (math.cos(math.tau * k / sides) * radius) + top * (math.sin(math.tau * k / sides) * radius)) for k in range(sides)]
    return sweep(name, path, [(wire * math.cos(math.tau * k / thick), wire * math.sin(math.tau * k / thick)) for k in range(thick)], mat, closed=True, up=tuple(d))


def strap_hinge(name, face, pin, reach, high, m, width=1.0, thick=0.34, knuckle=0.62, mat="iron", heads=2, way=1):
    """A gate's strap hinge on a face: a long band from the pin at (across, up) reach far along way, narrowing to a point, bolted through, and the
    barrel it turns on, high along the face's up."""
    a, b = pin
    w = width / 2
    out = [(a, b - w), (a + way * (reach - 0.9), b - w * 0.72), (a + way * reach, b), (a + way * (reach - 0.9), b + w * 0.72), (a, b + w)]
    parts = [panel(name, Face(face.at(0, 0, thick), face.u, face.v), out, thick + 0.05, m, mat, border=0, edge=0.08)]
    parts.append(worn(revolve(name + "_pin", face.at(a, b - high / 2, thick * 0.3), tuple(face.v), [(0, knuckle), (high, knuckle)], m[mat], 12), m, width=0.1))
    parts.append(bolts(name + "_bolts", [(face.at(a + way * reach * (0.34 + 0.4 * k), b, thick), face.w) for k in range(heads)], m["steel"], 0.28, 0.2))
    return parts


def slot_window(name, plate, face, centre, width, height, m, lip=0.5, out=0.44, cut_=0.32, mat="iron", lift=-0.24):
    """Cuts a lipped slot through a panel; returns the lip."""
    x, y = centre
    cut(plate, cutter(name + "_cut", face, [(p + x, q + y) for p, q in rect(-width / 2, width / 2, -height / 2, height / 2, cut_)], m))
    grow = lip * 0.4
    return frame_rim(name + "_lip", face, [(p + x, q + y) for p, q in rect(-width / 2 - grow, width / 2 + grow, -height / 2 - grow, height / 2 + grow, cut_ + 0.1)],
                     lip, out, m, mat, lift=lift, edge=0.1)
