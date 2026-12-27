"""What the Brick is built of (build_brick.py, brick_bodies.py, brick_armour.py), on top of formkit and blendkit: thick bevelled gate panels with a
pressed-in field, beams of an H section, squared timbers, capped posts, hatches, wedges, chains, rope lashings, chipped painted marks, hides.
Game space as in formkit. Every bevel can carry a paler material of its own (worn): the bare metal at a plate's edges that all of the game's own
machines show.
"""
import math
import random

import bmesh
from mathutils import Vector

from blendkit import B, box, hull, mesh_object
from formkit import V, _ring_solid, bevel, bolts, grid, pipe, revolve, sweep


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


def wedge(name, at, out, length, width, height, m, mat="iron", up=(0, 1, 0), drop=0.35, blunt=0.12):
    """A gate's spike: a four-sided wedge of a wide foot, its point drop of the height below the middle."""
    w = V(out).normalized()
    side = w.cross(V(up)).normalized()
    top = side.cross(w).normalized()
    at = V(at) - w * 0.15
    foot = [at + side * (a * width / 2) + top * (b * height / 2) for a in (-1, 1) for b in (-1, 1)]
    tip = at + w * length - top * (height * drop)
    return worn(hull(name, [tuple(p) for p in foot] + [tuple(tip + side * (a * blunt) + top * (b * blunt)) for a in (-1, 1) for b in (-1, 1)], m[mat], 0.07), m)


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
    """A round pipe of changing radius along game points, open at both ends: an exhaust stub, a funnel, a ribbed hose. squash flattens it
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


def spread(ob, face, us, vs):
    """Splits a panel's front along lines across at us and up at vs. The baked shade sits in a mesh's corners: a wide panel between posts would
    take its edges' shade all over."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    w = B(face.w).normalized()
    for co, no in [(face.at(u, 0), face.u) for u in us] + [(face.at(0, v), face.v) for v in vs]:
        front = [f for f in bm.faces if f.normal.dot(w) > 0.95]
        geom = front + list({e for f in front for e in f.edges}) + list({v for f in front for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-4, plane_co=B(co), plane_no=B(no))
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def studs(name, spots, mat, radius=0.28, height=0.2, sides=5):
    """Bolt heads at [(game point, game normal)] like formkit's bolts, without their hidden undersides."""
    bm = bmesh.new()
    for p, n in spots:
        w = V(n).normalized()
        u = w.cross(Vector((0, 1, 0)))
        u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
        v = w.cross(u)
        low, high = ([bm.verts.new(B(V(p) + w * h + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r)) for k in range(sides)]
                     for h, r in ((-0.05, radius), (height, radius * 0.8)))
        faces = [bm.faces.new((low[k], low[(k + 1) % sides], high[(k + 1) % sides], high[k])) for k in range(sides)] + [bm.faces.new(high)]
        for f in faces:
            f.normal_update()
            if f.normal.dot(f.calc_center_median() - B(V(p) - w * radius)) < 0:
                f.normal_flip()
    return mesh_object(name, bm, mat)


def grained(ob):
    """Turns a swept part's own UVs a quarter, so that a texture of upright boards (OldTimber) runs along it."""
    layer = ob.data.attributes["uv_own"]
    for loop in layer.data:
        u, v, own = loop.vector
        loop.vector = (v, u, own)
    return ob


def timber(name, a, b, width, height, m, up=(0, 1, 0), edge=0.13):
    """A squared timber between two game points, its grain along it, its edges and corners paler."""
    w, h = width / 2, height / 2
    return worn(grained(sweep(name, [a, b], [(-w, -h), (w, -h), (w, h), (-w, h)], m["timber"], up=up, edge=edge)), m, "timber_end")


def chain_along(name, points, m, mat="iron", pitch=1.05, wire=0.16, width=0.42):
    """A chain lying along game points (a loop round a beam, a hanging bight), a link every pitch, by turns flat and upright."""
    pts = [V(p) for p in points]
    along = [0.0]
    for a, b in zip(pts, pts[1:]):
        along.append(along[-1] + (b - a).length)

    def at(d):
        for k in range(len(pts) - 1):
            if d <= along[k + 1] or k == len(pts) - 2:
                return pts[k].lerp(pts[k + 1], (d - along[k]) / max(1e-6, along[k + 1] - along[k]))
    n = max(2, round(along[-1] / pitch))
    knots = [at(along[-1] * i / n) for i in range(n + 1)]
    bm = bmesh.new()
    for i in range(n):
        p, q = knots[i], knots[i + 1]
        if (q - p).length < 0.2:
            continue
        d = (q - p).normalized()
        s = d.cross(Vector((0, 1, 0)))
        s = s.normalized() if s.length > 1e-2 else Vector((1, 0, 0))
        t = d.cross(s)
        across = (s + t).normalized() if i % 2 else (s - t).normalized()
        normal = d.cross(across)
        half, mid = (q - p).length / 2 + wire * 1.5, (p + q) / 2
        ring = []
        for x, y in ((-1, 0), (-0.55, -1), (0.55, -1), (1, 0), (0.55, 1), (-0.55, 1)):
            c = mid + d * (x * (half - wire)) + across * (y * width)
            o = (d * x * 0.8 + across * y).normalized()
            ring.append([bm.verts.new(B(c + o * (wire * u) + normal * (wire * v))) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))])
        for j in range(6):
            r0, r1 = ring[j], ring[(j + 1) % 6]
            for k in range(4):
                bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, m[mat])


def hang(a, b, sag, n=9):
    """Points of something slack between two game points."""
    a, b = V(a), V(b)
    return [tuple(a.lerp(b, i / n) - Vector((0, sag * 4 * (i / n) * (1 - i / n), 0))) for i in range(n + 1)]


def ring(name, centre, axis, radius, wire, mat, steps=16, sides=5, lift=0.0):
    """A hoop of round stuff (rope, wire) round an axis."""
    w = V(axis).normalized()
    u = w.cross(Vector((0, 1, 0)))
    u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
    v = u.cross(w)
    path = [tuple(V(centre) + (u * math.cos(math.tau * k / steps) + v * math.sin(math.tau * k / steps)) * radius + w * (lift * math.sin(math.tau * k / steps))) for k in range(steps)]
    return sweep(name, path, [(wire * math.cos(math.tau * k / sides), wire * math.sin(math.tau * k / sides)) for k in range(sides)], mat, closed=True, up=tuple(w))


def chipped(outline, rng, step=0.7, jag=0.2):
    """An outline with its edges worn in: a point about every step, moved in by up to jag."""
    outline = outline if area(outline) > 0 else outline[::-1]
    out = []
    for p, q in zip(outline, outline[1:] + outline[:1]):
        d = Vector(q) - Vector(p)
        n = max(1, round(d.length / step))
        inward = Vector((-d.y, d.x)).normalized()
        for i in range(n):
            k = rng.random() ** 2 * jag if i else 0.0
            out.append(tuple(Vector(p) + d * (i / n) + inward * k))
    return out


def mark(name, face, outline, m, rng, mat="white", lift=0.035, jag=0.24, flakes=3, under="taupe2"):
    """A faded painted mark on a face, chipped at its edges, a hair proud of it; flakes: how many spots of it are gone down to the material
    under it."""
    edge = chipped(outline, rng, 0.6, jag)
    parts = [panel(name, Face(face.at(0, 0, lift), face.u, face.v), edge, lift + 0.05, m, mat, border=0, edge=0)]
    gone = []
    for i in range(flakes):
        # Between a point of the rim and the one across from it, longer than wide.
        a = rng.randrange(len(edge))
        b = min((j for j in range(len(edge)) if min((j - a) % len(edge), (a - j) % len(edge)) > len(edge) // 5), key=lambda j: math.dist(edge[a], edge[j]))
        x, y = (edge[a][j] + (edge[b][j] - edge[a][j]) * rng.uniform(0.35, 0.65) for j in (0, 1))
        long, turn, n = rng.uniform(0.25, 0.5), rng.uniform(0, math.pi), 7
        if any(math.dist((x, y), other) < 1.1 for other in gone):
            continue
        gone.append((x, y))
        spot = []
        for j in range(n):
            r, w = rng.uniform(0.6, 1.0), math.tau * j / n
            u, v = math.cos(w) * long * r, math.sin(w) * long * r * 0.45
            spot.append((x + u * math.cos(turn) - v * math.sin(turn), y + u * math.sin(turn) + v * math.cos(turn)))
        parts.append(panel(f"{name}_flake{i}", Face(face.at(0, 0, lift + 0.05), face.u, face.v), spot, 0.07, m, under, border=0, edge=0))
    return parts


def curtain(name, top, bottom, out, mat, folds=5, depth=0.5, tie=None, pinch=0.75, cols=30, rows=12, thickness=0.13, seed=1, ragged=0.3):
    """A hide hung from a line top (two game points) down to the line bottom, in folds toward out (a direction); tie = (share down, game point)
    gathers it to a point there by pinch."""
    rng = random.Random(seed)
    a, b, c, d, o = V(top[0]), V(top[1]), V(bottom[0]), V(bottom[1]), V(out).normalized()
    phase = [rng.uniform(-0.5, 0.5) for _ in range(cols + 1)]
    lines = []
    for j in range(rows + 1):
        t, line = j / rows, []
        for i in range(cols + 1):
            s = i / cols
            p = a.lerp(b, s).lerp(c.lerp(d, s), t)
            k = 0.0
            if tie:
                k = pinch * math.exp(-((t - tie[0]) / 0.2) ** 2)
                p = p.lerp(V(tie[1]), k)
            p = p + o * (depth * (0.35 + 0.65 * t) * (1 - 0.7 * k) * (0.55 + math.sin(math.tau * folds * s + phase[i] * 0.6)))
            if ragged and j == rows:
                p = p + Vector((0, ragged * rng.random(), 0))
            line.append(tuple(p))
        lines.append(line)
    mid = (a + b + c + d) / 4
    return grid(name, lines, mat, thickness, outward=tuple(mid - o * 60))


def hoop(name, x, y, z, w, d, high, thick, m, mat="steel", edge=0.05):
    """An iron band round an upright post of w by d."""
    a, b = w / 2 + thick / 2, d / 2 + thick / 2
    path = [(x - a, y, z - b), (x + a, y, z - b), (x + a, y, z + b), (x - a, y, z + b)]
    t, h = thick / 2, high / 2
    return worn(sweep(name, path, [(-t, -h), (t, -h), (t, h), (-t, h)], m[mat], closed=True, edge=edge), m)


def post_cap(name, x, z, top, w, d, m, high=1.0):
    """A gate post's cap: a forged slab that sheds the rain, a hipped lump on it with a nut on the bolt that goes down into the post, and the band
    that holds the post's flanges together under it."""
    a, b = w / 2 + 0.38, d / 2 + 0.38
    foot = [(x + i * (a - 0.3), top + 0.52, z + j * (b - 0.3)) for i in (-1, 1) for j in (-1, 1)]
    peak = [(x + i * 0.5, top + 0.52 + high * 0.75, z + j * 0.5) for i in (-1, 1) for j in (-1, 1)]
    return [
        worn(box(f"{name}_slab", (x - a, top - 0.05, z - b), (x + a, top + 0.55, z + b), m["steel"], 0.16), m),
        worn(hull(f"{name}_hip", foot + peak, m["iron"], 0.09), m),
        bolts(f"{name}_nut", [((x, top + 0.5 + high * 0.75, z), (0, 1, 0))], m["steel"], 0.42, 0.32),
        hoop(f"{name}_band", x, top - 1.05, z, w, d, 0.75, 0.24, m),
        bolts(f"{name}_pins", [((x + s * (w / 2 + 0.24), top - 1.05, z), (s, 0, 0)) for s in (-1, 1)] + [((x, top - 1.05, z + s * (d / 2 + 0.24)), (0, 0, s)) for s in (-1, 1)],
              m["dark"], 0.24, 0.18),
    ]


def plate_washers(name, spots, m, size=0.62, thick=0.2, bolt=0.3, high=0.28):
    """Square washers under heavy nuts at [(game point, game normal)]: what holds timber."""
    plates = []
    for i, (p, n) in enumerate(spots):
        n = V(n).normalized()
        u = n.cross(Vector((0, 1, 0)))
        u = u.normalized() if u.length > 1e-3 else Vector((1, 0, 0))
        face = Face(tuple(V(p) + n * thick), tuple(u), tuple(n.cross(u)))
        plates.append(panel(f"{name}{i}", face, rect(-size, size, -size, size), thick + 0.05, m, "iron", border=0, edge=0.05))
    return plates + [bolts(f"{name}_nuts", [(tuple(V(p) + V(n).normalized() * thick), n) for p, n in spots], m["steel"], bolt, high)]


def hatch(name, x0, x1, z0, z1, y, m, turned=False):
    """A hatch in a roof of height y over the hole x0..x1, z0..z1: a coaming, a pressed lid on two strap hinges, a grip; its hinges behind, or ahead
    when turned."""
    f, zh, zg = (-1, z1, z0) if turned else (1, z0, z1)          # f: from the hinges to the grip.
    rim = [(x0 - 0.1, y + 0.5, z0 - 0.1), (x1 + 0.1, y + 0.5, z0 - 0.1), (x1 + 0.1, y + 0.5, z1 + 0.1), (x0 - 0.1, y + 0.5, z1 + 0.1)]
    parts = [worn(sweep(f"{name}_coaming", rim, [(-0.35, -1.3), (0.35, -1.3), (0.35, 0.75), (-0.35, 0.75)], m["iron"], closed=True, edge=0.1), m)]
    top = y + 1.3
    outline = rect(x0 - 0.75, x1 + 0.75, -z1 - 0.75, -z0 + 0.75, cuts=(0, 0, 1.0, 1.0) if turned else (1.0, 1.0, 0, 0))
    parts.append(panel(f"{name}_lid", Face((0, top + 0.7, 0), (1, 0, 0), (0, 0, -1)), outline, 0.7, m, "steel", "dark", border=0.85, sink=0.22, slope=0.22, edge=0.15))
    for i, x in enumerate((x0 + 0.8, x1 - 0.8)):
        parts.append(beam(f"{name}_strap{i}", (x, top + 0.84, zh - f * 1.3), (x, top + 0.84, zg - f * 1.6), 1.0, 0.3, m, "iron", edge=0.06))
        parts.append(bolts(f"{name}_bolts{i}", [((x, top + 0.99, z), (0, 1, 0)) for z in (zh + f * 0.1, zg - f * 2.2)], m["steel"], 0.27, 0.2))
        parts.append(worn(revolve(f"{name}_hinge{i}", (x, top + 0.6, zh - f * 1.3), (1, 0, 0), [(-0.75, 0.5), (0.75, 0.5)], m["steel"], 10), m, width=0.06))
    x = (x0 + x1) / 2
    parts.append(pipe(f"{name}_grip", [(x + d, top + h, zg - f * 0.6) for d, h in ((-1.2, 0.6), (-1.2, 1.5), (1.2, 1.5), (1.2, 0.6))], 0.22, m["steel"], bend=0.4, sides=7))
    return parts


def curved_mark(name, body, outline, plates, mat, scale, lift=0.06, step=6.0):
    """A painted mark on a Body's skin, following it: outline [(z, across)] with across the way round from the top in units (scale: units a
    degree), cut to every plate of the skin [(z0, z1, lift)] and laid on that plate."""
    bm = bmesh.new()
    pts = [(z, 90 + s / scale) for z, s in outline]
    for z0, z1, base in plates:
        part = clip_convex(pts, [(z0, -400), (z1, -400), (z1, 400), (z0, 400)])
        if len(part) < 3:
            continue
        a, high = math.floor(min(p[1] for p in part) / step) * step, max(p[1] for p in part)
        while a < high:
            strip = clip_convex(part, [(z0 - 1, a), (z1 + 1, a), (z1 + 1, a + step), (z0 - 1, a + step)])
            strip = [p for i, p in enumerate(strip) if math.dist(p, strip[i - 1]) > 1e-3]
            if len(strip) >= 3 and abs(area(strip)) > 0.02:
                mid = [sum(p[k] for p in strip) / len(strip) for k in (0, 1)]
                at = [V(body.at(z, b, base + lift)) for z, b in strip]
                n = sum(((p - at[0]).cross(q - at[0]) for p, q in zip(at[1:], at[2:])), Vector())
                if n.dot(body.normal(*mid)) < 0:
                    at.reverse()
                bm.faces.new([bm.verts.new(B(p)) for p in at])
            a += step
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    return mesh_object(name, bm, mat)
