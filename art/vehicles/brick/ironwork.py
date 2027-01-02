"""What only the Brick is built of, on top of gatekit: squared timbers, capped posts, hatches, wedges, chains, chipped painted marks, hides."""
import math
import random

import bmesh
from mathutils import Vector

from kits.gatekit import area, beam, clip_convex, Face, panel, rect, worn
from common.blendkit import B, box, hull, mesh_object
from common.formkit import V, bolts, grid, pipe, revolve, sweep


def wedge(name, at, out, length, width, height, m, mat="iron", up=(0, 1, 0), drop=0.35, blunt=0.12):
    """A gate's spike: a four-sided wedge of a wide foot, its point drop of the height below the middle."""
    w = V(out).normalized()
    side = w.cross(V(up)).normalized()
    top = side.cross(w).normalized()
    at = V(at) - w * 0.15
    foot = [at + side * (a * width / 2) + top * (b * height / 2) for a in (-1, 1) for b in (-1, 1)]
    tip = at + w * length - top * (height * drop)
    return worn(hull(name, [tuple(p) for p in foot] + [tuple(tip + side * (a * blunt) + top * (b * blunt)) for a in (-1, 1) for b in (-1, 1)], m[mat], 0.07), m)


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
