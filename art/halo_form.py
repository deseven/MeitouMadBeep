"""The Halo's lines, and the ways of making its parts that its body (build_halo.py) and its attachments and armour (halo_parts.py) share."""
import math
import random

from mathutils import Vector, noise

from blendkit import box, hull, project, vary
import formkit as fk

# The wheels (MadBeepMod's HaloWheels) with the stock tyres: +-x and z of the hubs, their height at rest, radius and width.
FRONT, REAR = (8.66, 17.0, -4.28, 3.91, 2.52), (10.39, -17.0, -3.58, 4.64, 3.68)
# The riders' points (MadBeepMod's seats).
DRIVER, PASSENGER = (-3.4, -4.5, 2.4), (3.4, -4.5, 2.4)
# The floor's top, the bulkhead's middle, and the top and the middles of the engine's two bearers (halo_parts has the engines' places).
FLOOR_Y, BULKHEAD_Z, BED_Y, BEARER_X = -2.0, -14.65, -1.6, 1.35
# The hoop: its middle, the radius of its outer face, how far it leans back (its axis points ahead and up), and where its feet end round it.
HOOP, HOOP_R, HOOP_LEAN, HOOP_FOOT = (0.0, 3.5, -2.6), 8.95, math.radians(12), -38.0
# The nose: a round pod's end, its axis along z at this height, its back's z, its radius there and its length, and the level it was sawn off at.
NOSE_Y, NOSE_BACK, NOSE_R, NOSE_LONG, NOSE_CUT = -1.7, 11.7, 7.3, 10.2, 0.25
# The arm's joints: the shoulder ahead of the hoop's crown, the elbow, the wrist on the nose's collar.
SHOULDER, ELBOW, WRIST = (0.0, 11.9, -2.3), (0.0, 12.2, 6.0), (0.0, 7.0, 12.25)
# The lamp in the port at the pod's tip (MadBeepMod's light stands just ahead of its glass).
PORT = (0.0, 1.6, 21.6)

V = Vector


def octagon(w, h, c):
    """A chamfered section w across and h up, for sweep and loft."""
    a, b = w / 2, h / 2
    return [(-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c)]


def tee(width, flange, web, depth):
    """A T section, (along the flange, outward): the flange width wide with its outer face at 0, the web depth deep under it."""
    a, b, c = width / 2, web / 2, 0.12
    return [(-b, -flange - depth), (b, -flange - depth), (b, -flange), (a, -flange), (a, -c), (a - c, 0), (-a + c, 0), (-a, -c), (-a, -flange), (-b, -flange)]


def girder(w, h, t):
    """An I section w wide and h high, its flanges and web t thick."""
    a, b, s = w / 2, h / 2, t / 2
    return [(-a, -b), (a, -b), (a, -b + t), (s, -b + t), (s, b - t), (a, b - t), (a, b), (-a, b), (-a, b - t), (-s, b - t), (-s, -b + t), (-a, -b + t)]


def member(name, stations, mat, edge=0.0):
    """A forged member with a section of its own at every station (point, across, up, section [(across, up)], as many points in each)."""
    rows = [[] for _ in stations[0][3]]
    for p, u, v, section in stations:
        for row, (x, y) in zip(rows, section):
            row.append(tuple(V(p) + V(u) * x + V(v) * y))
    rows.append(rows[0])
    return fk._ring_solid(name, rows, mat, False, edge)


def loft(name, stations, mat, up=(0, 1, 0), edge=0.0):
    """A member through stations (point, width, height, chamfer): a chamfered section that swells and thins along its way."""
    pts, upv = [V(s[0]) for s in stations], V(up).normalized()
    out = []
    for i, (p, w, h, c) in enumerate(stations):
        d0 = (pts[i] - pts[i - 1]).normalized() if i else (pts[1] - pts[0]).normalized()
        d1 = (pts[i + 1] - pts[i]).normalized() if i < len(pts) - 1 else d0
        d = (d0 + d1).normalized()
        side = d.cross(upv).normalized()
        out.append((p, side, side.cross(d).normalized() / max(0.4, math.cos(0.5 * d0.angle(d1, 0.0))), octagon(w, h, c)))
    return member(name, out, mat, edge)


def block(name, centre, size, mat, axes=((1, 0, 0), (0, 1, 0), (0, 0, 1)), chamfer=0.15, taper=(1.0, 1.0)):
    """A forged block of size along its three axes, its edges chamfered; taper: its second axis' far end's share of the first and third size."""
    c = V(centre)
    u, v, w = (V(a).normalized() for a in axes)
    pts = []
    for sv in (-0.5, 0.5):
        tu, tw = taper if sv > 0 else (1.0, 1.0)
        for su in (-0.5, 0.5):
            for sw in (-0.5, 0.5):
                pts.append(tuple(c + u * (su * size[0] * tu) + v * (sv * size[1]) + w * (sw * size[2] * tw)))
    ob = hull(name, pts, mat, 0)
    return fk.bevel(ob, chamfer, 1) if chamfer else ob


def link(name, x0, x1, a, b, ra, rb, mat, edge=0.09, n=14):
    """A forged link from x0 to x1 across, round an eye at each of a and b ((y, z) points) of radius ra and rb."""
    return fk.bevel(hull(name, [(x, y + r * math.sin(t), z + r * math.cos(t)) for x in (x0, x1) for (y, z), r in ((a, ra), (b, rb))
                                for t in (math.tau * k / n for k in range(n))], mat, 0), edge, 1)


def sheet(name, at, us, span, rows, mat, thickness, outward, tile=None):
    """A plate over us (its columns) and from span(u)'s first to its second value (its rows), at(u, v) giving its points: with a span that jumps
    about its edge is torn."""
    lines = []
    for j in range(rows + 1):
        lines.append([tuple(at(u, span(u)[0] + (span(u)[1] - span(u)[0]) * j / rows)) for u in us])
    return fk.grid(name, lines, mat, thickness, outward=outward, tile=tile)


def along(*spots):
    """A line drawn by hand through spots (u, value): the columns it needs, and a function reading it."""
    us = [u for u, _ in spots]

    def at(u):
        if u <= us[0]:
            return spots[0][1]
        for (u0, v0), (u1, v1) in zip(spots, spots[1:]):
            if u <= u1:
                return v0 + (v1 - v0) * (u - u0) / (u1 - u0)
        return spots[-1][1]
    return us, at


def eased(points, steps=4):
    """A soft line through points (Catmull-Rom), for what hangs or lies."""
    pts = [V(p) for p in points]
    pts = [pts[0] * 2 - pts[1], *pts, pts[-1] * 2 - pts[-2]]
    out = []
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:]):
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(pts[-2])]


def settle(ob):
    """Applies ob's modifiers, and has its faces projected on export where its own UVs are squeezed or drawn out (the ends of turned parts)."""
    fk.apply(ob)
    me = ob.data
    own = me.attributes.get("uv_own")
    if own is None:
        return
    square = me.materials[0]["tile"] ** 2
    for f in me.polygons:
        uv = [own.data[i].vector for i in f.loop_indices]
        area = abs(sum(a.x * b.y - b.x * a.y for a, b in zip(uv, uv[1:] + uv[:1]))) / 2 * square
        if not 0.3 * f.area < area < 3.3 * f.area:
            for i in f.loop_indices:
                own.data[i].vector = (0, 0, 0)


def centred(ob):
    """Shifts ob's texture so that about the picture's middle lies on its own: the gate's picture has black edges, handles and weeds along its foot."""
    me, own = ob.data, ob.data.attributes.get("uv_own")
    tile, least = me.materials[0]["tile"], 0.3 * max(f.area for f in me.polygons)
    uvs = []
    for f in me.polygons:
        if f.area < least:
            continue
        for i in f.loop_indices:
            co = me.vertices[me.loops[i].vertex_index].co
            uvs.append(own.data[i].vector[:2] if own is not None and own.data[i].vector[2] > 0.5 else project((-co.x, co.z, co.y), (-f.normal.x, f.normal.z, f.normal.y), tile))
    shift = [middle - (min(uv[k] for uv in uvs) + max(uv[k] for uv in uvs)) / 2 for k, middle in enumerate((0.5, 0.43))]
    for d in me.attributes["uv_shift"].data:
        d.vector = shift


def ring(name, centre, axis, inner, outer, width, mat, segments=16, chamfer=0.08):
    """A turned ring, open in its middle, width to the way of axis from centre."""
    c = chamfer
    profile = [(0, inner), (0, outer - c), (c, outer), (width - c, outer), (width, outer - c), (width, inner), (0, inner)]
    return fk.revolve(name, centre, axis, profile, mat, segments, caps=False)


def painted(name, rings, bare, paint, rust):
    """A closed body through rings of game points, painted, but bare rust on the faces from ring i to the next at point k where bare(i, k)."""
    bm = fk.bmesh.new()
    verts = [[bm.verts.new(fk.B(p)) for p in ring] for ring in rings]
    n = len(rings[0])
    for i, (a, b) in enumerate(zip(verts, verts[1:])):
        for k in range(n):
            q = (k + 1) % n
            bm.faces.new((a[k], a[q], b[q], b[k])).material_index = 1 if bare(i, k) else 0
    for i, ring in ((0, verts[0]), (len(rings) - 2, verts[-1])):
        bm.faces.new(ring).material_index = 1 if bare(i, 0) else 0
    fk.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = fk.mesh_object(name, bm, paint)
    ob.data.materials.append(rust)
    return ob


def worn_girder(name, path, size, paint, rust, up, seed, step=0.75):
    """A painted I beam along path (size: girder's width, height and thickness), its paint chipped off to a ragged line along every edge and at its
    ends."""
    r = random.Random(seed)
    pts, upv = [V(p) for p in path], V(up).normalized()
    sections = []
    for i, p in enumerate(pts):
        d0 = (p - pts[i - 1]).normalized() if i else (pts[1] - pts[0]).normalized()
        d1 = (pts[i + 1] - p).normalized() if i < len(pts) - 1 else d0
        d = (d0 + d1).normalized()
        side = d.cross(upv).normalized()
        top, stretch = side.cross(d).normalized(), 1 / math.cos(0.5 * d0.angle(d1, 0.0))
        sections.append([p + side * (x * stretch) + top * y for x, y in girder(*size)])
    # The profile's outer corners: the flanges' edges (worn widest) and their inner lips; between them the web's roots.
    outer, lips = (0, 1, 6, 7), (2, 5, 8, 11)
    rings, strips = [], []

    def ring(a, b, share, loose=0.0):
        at = [p.lerp(q, share) for p, q in zip(a, b)]
        way = (b[0] - a[0]).normalized()
        out, kinds = [], []
        for k, p in enumerate(at):
            if k not in outer + lips:
                out.append(p)
                kinds.append(False)
                continue
            before, after = at[k - 1] - p, at[(k + 1) % 12] - p
            low, high = (0.07, 0.42) if k in outer else (0.06, 0.16)
            e, f = (min(low + (high - low) * r.random() ** 1.6, 0.42 * v.length) for v in (before, after))
            out += [p + before.normalized() * e, p + before.normalized() * 0.05, p + after.normalized() * 0.05, p + after.normalized() * f]
            kinds += [True, True, True, False]
        rings.append([tuple(p + way * r.uniform(-loose, loose)) for p in out])
        strips[:] = kinds

    last = len(sections) - 2
    for i, (a, b) in enumerate(zip(sections, sections[1:])):
        length = (b[0] - a[0]).length
        n = max(2, round(length / step))
        ring(a, b, 0.0)
        if i == 0:
            ring(a, b, 0.3 / length, 0.12)
        for k in range(1, n):
            ring(a, b, (k + r.uniform(-0.25, 0.25)) / n)
        if i == last:
            ring(a, b, 1 - 0.12 / length, 0.1)
            ring(a, b, 1.0)
    return painted(name, rings, lambda i, k: strips[k] or i in (0, len(rings) - 2), paint, rust)


def lens(name, centre, radius, bulge, mat, rings=4, segments=18):
    """A lamp's bulged glass facing ahead, with the picture of one in the game's harpoon lamp laid on it."""
    x, y, z = centre
    bm = fk.bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    mid = bm.verts.new(fk.B((x, y, z + bulge)))
    loops = [[bm.verts.new(fk.B((x + radius * k / rings * math.cos(math.tau * i / segments), y + radius * k / rings * math.sin(math.tau * i / segments),
                                 z + bulge * (1 - (k / rings) ** 2)))) for i in range(segments)] for k in range(1, rings + 1)]
    spot = lambda v: V((0.447 - (-v.co.x - x) / radius * 0.40, 0.56 - (v.co.z - y) / radius * 0.40, 1.0))
    for i in range(segments):
        j = (i + 1) % segments
        faces = [bm.faces.new((mid, loops[0][i], loops[0][j]))] + [bm.faces.new((a[i], b[i], b[j], a[j])) for a, b in zip(loops, loops[1:])]
        for f in faces:
            f.smooth = True
            for loop in f.loops:
                loop[layer] = spot(loop.vert)
    fk.bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if sum(f.normal.y for f in bm.faces) < 0:
        fk.bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ob = fk.mesh_object(name, bm, mat)
    vary(ob, random.Random(0), (1.0, 1.0))
    for d in ob.data.attributes["uv_shift"].data:
        d.vector = (0, 0)
    return ob


def hoop_axes(a):
    """The hoop's directions at angle a (0 the left side, 90 the crown): outward, along the ring, along its axis (ahead)."""
    c, s, ct, st = math.cos(math.radians(a)), math.sin(math.radians(a)), math.cos(HOOP_LEAN), math.sin(HOOP_LEAN)
    return V((c, s * ct, -s * st)), V((-s, c * ct, -c * st)), V((0, st, ct))


def hoop_at(a, r=HOOP_R, ahead=0.0):
    out, _, axis = hoop_axes(a)
    return tuple(V(HOOP) + out * r + axis * ahead)


def nose_r(z):
    """The nose's radius round its axis at z."""
    return NOSE_R * math.sqrt(max(0.0, 1 - max(0.0, (z - NOSE_BACK) / NOSE_LONG) ** 2.1))


def nose_at(z, a, lift=0.0):
    """A point on the nose at z and angle a (0 the left side, 90 the top), lifted off it, and the way out of it there."""
    e = 0.05
    slope = (nose_r(z + e) - nose_r(z - e)) / (2 * e)
    n = V((math.cos(math.radians(a)), math.sin(math.radians(a)), -slope)).normalized()
    r = nose_r(z)
    return tuple(V((r * math.cos(math.radians(a)), NOSE_Y + r * math.sin(math.radians(a)), z)) + n * lift), n


def nose_lip(z):
    """The angle at which the nose at z reaches the level it was sawn off at (on its left; 180 less that on its right)."""
    return math.degrees(math.asin(min(1.0, (NOSE_CUT - NOSE_Y) / max(0.1, nose_r(z)))))


def nose_side(z):
    """Half the nose's width at that level."""
    return math.sqrt(max(0.0, nose_r(z) ** 2 - (NOSE_CUT - NOSE_Y) ** 2))


def rusted(dirt, spots, patches, size, colour, only, seed):
    """formkit.stain for spots that lie high on a tall body: its streaks end where their run does, and nothing further away takes their rust."""
    def fn(p, name):
        base = dirt(p)
        if name not in only:
            return base, base, base
        n = 0.5 + 0.8 * noise.noise(V((p[0] / size + seed, p[1] / size + 7, p[2] / size)))
        k = min(1.0, max(0.0, (n - 1 + patches + 0.12) / 0.24)) * 0.75
        for c, r, run in spots:
            across, down = math.hypot(p[0] - c[0], p[2] - c[2]) / r, c[1] - p[1]
            t = max(0.0, 1 - across) * max(0.0, 1 - down / run) if down > 0 else 1 - math.hypot(across, down / r)
            k = max(k, min(1.0, 1.6 * t))
        return tuple(base * (1 + (c - 1) * k) for c in colour)
    return fn


# The boards in the game's picture of old timber: where each begins and ends across it.
BOARDS = ((0.01, 0.185), (0.527, 0.648), (0.662, 0.762), (0.777, 0.893))


def plank(name, lo, hi, mat, way, rng, edge=0.05):
    """A plank from game corners lo..hi, its grain along way (0 x, 1 y, 2 z): each of its long faces shows one board of the timber's picture."""
    ob = fk.apply(box(name, lo, hi, mat, edge))
    me, (u0, u1), start = ob.data, rng.choice(BOARDS), rng.random()
    scale = (u1 - u0) / max(hi[k] - lo[k] for k in range(3) if k != way)
    vary(ob, rng, (0.8, 1.0))
    own = me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    for f in me.polygons:
        n = max(range(3), key=lambda k: abs((f.normal.x, f.normal.z, f.normal.y)[k]))
        me.attributes["uv_shift"].data[f.index].vector = (0, 0)
        if n == way:
            continue    # the ends
        across = 3 - n - way
        for i in f.loop_indices:
            co = me.vertices[me.loops[i].vertex_index].co
            at = (-co.x, co.z, co.y)
            own.data[i].vector = (u0 + (at[across] - lo[across]) * scale, start + at[way] * scale, 1.0)
    return ob


def adder(parts, rng):
    """What finishes a part and puts it to parts: its texture laid where its own is squeezed, a shade and a place in its texture of its own."""
    def add(*obs):
        for ob in obs:
            if ob.data.attributes.get("shade_delta") is None:
                settle(ob)
                vary(ob, rng, (0.88, 1.0))
                if ob.data.materials[0].name in ("DeckPlate", "Drum"):
                    centred(ob)
            parts.append(ob)
    return add
