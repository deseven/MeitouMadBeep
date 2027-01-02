"""The skin over a field: laid in a grid, settled, thinned out, toned and textured; and the bodies poured that way (casting, cowl, hull)."""
import bpy
import numpy as np

from kits.castkit.base import FILLET, RNG, YEARS
from kits.castkit.solids import _join, _sections, _slope, _waves, field
from kits.mouldkit import V, _dir


def _grid(field, lo, hi, cell):
    """A field's values on a grid of cells from lo to hi."""
    lo = np.asarray(lo, float)
    n = np.ceil((np.asarray(hi, float) - lo) / cell).astype(int) + 1
    axes = [lo[i] + cell * np.arange(n[i]) for i in range(3)]
    F = np.empty(n)
    yz = np.stack(np.meshgrid(axes[1], axes[2], indexing="ij"), -1).reshape(-1, 2)
    step = max(1, 250000 // len(yz))
    for i in range(0, n[0], step):
        xs = axes[0][i:i + step]
        P = np.empty((len(xs) * len(yz), 3))
        P[:, 0], P[:, 1:] = np.repeat(xs, len(yz)), np.tile(yz, (len(xs), 1))
        F[i:i + step] = field(P).reshape(len(xs), n[1], n[2])
    return F


def _nets(F, lo, cell):
    """The skin where F is nought, as points and quads facing out (surface nets)."""
    inside, dims = F < 0, np.array(F.shape)
    corners = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    count = np.zeros(dims - 1, np.int8)
    for c in corners:
        count += inside[c[0]:dims[0] - 1 + c[0], c[1]:dims[1] - 1 + c[1], c[2]:dims[2] - 1 + c[2]]
    active = (count > 0) & (count < 8)
    cells, index = np.argwhere(active), np.full(active.shape, -1, np.int64)
    index[active] = np.arange(len(cells))
    pos, seen = np.zeros((len(cells), 3)), np.zeros(len(cells))
    get = lambda c: F[cells[:, 0] + c[0], cells[:, 1] + c[1], cells[:, 2] + c[2]]
    for a in corners:
        for ax in range(3):
            if a[ax]:
                continue
            b = a.copy()
            b[ax] = 1
            fa, fb = get(a), get(b)
            cross = (fa < 0) != (fb < 0)
            t = fa[cross] / (fa[cross] - fb[cross])
            pos[cross] += a + t[:, None] * (b - a)
            seen[cross] += 1
    points, quads = np.asarray(lo) + cell * (cells + pos / seen[:, None]), []
    for ax in range(3):
        u, v = np.eye(3, dtype=int)[(ax + 1) % 3], np.eye(3, dtype=int)[(ax + 2) % 3]
        a, b = np.take(inside, range(dims[ax] - 1), ax), np.take(inside, range(1, dims[ax]), ax)
        e = np.argwhere(a != b)
        e = e[(e[:, (ax + 1) % 3] > 0) & (e[:, (ax + 2) % 3] > 0) & (e[:, (ax + 1) % 3] < dims[(ax + 1) % 3] - 1) & (e[:, (ax + 2) % 3] < dims[(ax + 2) % 3] - 1)]
        q = np.stack([index[tuple((e - u - v).T)], index[tuple((e - v).T)], index[tuple(e.T)], index[tuple((e - u).T)]], 1)
        out = a[tuple(e.T)]
        quads.append(np.where(out[:, None], q, q[:, ::-1]))
    return points, np.concatenate(quads)


def _settle(field, P, reach, rounds=3):
    """The points moved onto the skin."""
    for _ in range(rounds):
        g = _slope(field, P)
        P = P - g * np.clip(field(P) / np.maximum((g ** 2).sum(1), 0.15), -reach, reach)[:, None]
    return P


def _marks(field, P, N, waves):
    """What the years did to a casting at its points, each from 0 to 1: groove, stain, run (below a lip), under (an underside), worn (a shoulder or a lip,
    by how the skin bends away around it); and slow, its light otherwise."""
    fold = sum(w * np.clip(1 - field(P + N * h) / h, 0, 1) for h, w in ((0.5, 0.22), (1.1, 0.32), (2.3, 0.28), (4.6, 0.18)))
    a = np.cross(N, np.where(np.abs(N[:, 1:2]) < 0.8, np.array(((0, 1.0, 0),)), np.array(((1.0, 0, 0),))))
    a = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6)
    b = np.cross(N, a)
    bend = sum(field(P + t * h) / h for h in (1.1, 2.8) for t in (a, -a, b, -b)) / 8
    up = np.array((0, 1.0, 0)) - N * N[:, 1:2]
    steep = np.sqrt((up ** 2).sum(1))
    up = up / np.maximum(steep, 1e-6)[:, None]
    run = np.zeros(len(P))
    for s in (1.0, 2.1, 3.4, 5.0, 7.0):
        Q = P + up * s
        Q = Q - N * field(Q)[:, None]
        run = np.maximum(run, np.clip(1 - field(Q + N * 0.9) / 0.9, 0, 1) * (1 - s / 9))
    drip = np.clip(0.55 + 0.75 * waves[1](P * (1, 0.09, 1)), 0, 1)
    return {"groove": np.clip(fold * 3.0 - 0.13, 0, 1), "stain": np.clip(0.9 * waves[3](P) - 0.15, 0, 1), "under": np.clip(-N[:, 1], 0, 1) * 0.75,
            "run": np.clip(run * 1.7 * drip * np.clip((steep - 0.25) / 0.4, 0, 1), 0, 0.9),
            "worn": np.clip((bend - 0.05) / 0.12, 0, 1) * np.clip(0.85 + 0.35 * waves[1](P), 0.35, 1) * np.clip((N[:, 1] + 0.6) / 0.6, 0, 1),
            "slow": 1 + 0.10 * np.clip(N[:, 1], 0, 1) + 0.09 * waves[2](P)}


def _tone(marks, finish, light=1.0):
    """The colours those marks make on a finish, as factors."""
    groove, stain, under, _, worn = YEARS[finish]
    spots = marks["stain"] * 0.55 if finish in ("ash", "paper", "clay") else np.clip((marks["stain"] - 0.35) * 1.7, 0, 0.9)
    c = np.ones((len(spots), 3)) * (light * marks["slow"] * (1 + (worn - 1) * marks["worn"]))[:, None]
    for amount, tone in ((spots, stain), (marks["under"], under), (marks["run"], stain), (marks["groove"], groove)):
        c = c * (1 + amount[:, None] * (np.array(tone) - 1))
    return c


def _thin(points, faces, count, name="thin"):
    """The mesh collapsed to about count triangles."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(points))
    me.vertices.foreach_set("co", np.asarray(points, np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set("vertex_index", faces.ravel().astype(np.int32))
    me.polygons.add(len(faces))
    me.polygons.foreach_set("loop_start", np.arange(0, faces.size, faces.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    mod = ob.modifiers.new("thin", "DECIMATE")
    mod.ratio, mod.use_collapse_triangulate = min(1.0, count / (len(faces) * (faces.shape[1] - 2))), True
    done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    done.calc_loop_triangles()
    P = np.empty(len(done.vertices) * 3, np.float32)
    done.vertices.foreach_get("co", P)
    tri = np.empty(len(done.loop_triangles) * 3, np.int32)
    done.loop_triangles.foreach_get("vertices", tri)
    bpy.data.objects.remove(ob)
    for x in (me, done):
        bpy.data.meshes.remove(x)
    return P.reshape(-1, 3).astype(float), tri.reshape(-1, 3)


def _turned(P, N, tri):
    """The triangles with an edge turned wherever two of them follow the skin better the other way: the thinning leaves a few folded over at the lips."""
    tri, at, up = [tuple(t) for t in tri.tolist()], [V(p) for p in P], [V(n) for n in N]

    def fit(a, b, c):
        n = (at[b] - at[a]).cross(at[c] - at[a])
        return n.normalized().dot((up[a] + up[b] + up[c]).normalized()) if n.length > 1e-7 else -1.0
    score, edge = [fit(*t) for t in tri], {(t[k], t[(k + 1) % 3]): i for i, t in enumerate(tri) for k in range(3)}
    for _ in range(5):
        done = True
        for i in [i for i, q in enumerate(score) if q < 0.86]:
            best = None
            for k in range(3):
                a, b, c = tri[i][k], tri[i][(k + 1) % 3], tri[i][(k + 2) % 3]
                j = edge.get((b, a))
                if j is None or j == i or edge.get((a, b)) != i:        # an open edge, or one that more than two triangles share
                    continue
                d = next((v for v in tri[j] if v not in (a, b)), c)
                if d == c or (c, d) in edge or (d, c) in edge:
                    continue
                q = min(fit(c, a, d), fit(d, b, c))
                if q > min(score[i], score[j]) + 0.04 and (best is None or q > best[0]):
                    best = q, j, a, b, c, d
            if best:
                _, j, a, b, c, d = best
                del edge[a, b], edge[b, a]
                tri[i], tri[j], done = (c, a, d), (d, b, c), False
                for h in (i, j):
                    score[h] = fit(*tri[h])
                    edge.update({(tri[h][k], tri[h][(k + 1) % 3]): h for k in range(3)})
        if done:
            break
    return np.array(tri)


def drape(P, n, tri, owner, tops, tiles):
    """Each corner's place in the texture: a lump's top laid flat and drawn down over its shoulders and sides like a cloth, so that it runs on without a
    seam; it breaks only in the groove to the next lump and underneath. n: the way each corner's lump faces
    there (the lips left out, they would crease it), owner: each triangle's lump, tops: how high each one's top is."""
    p = P[tri]
    drop, lean = np.maximum(tops[owner][:, None] - p[..., 1], 0), np.hypot(n[..., 0], n[..., 2])
    way = np.where(n[..., 1] > 0, lean, 1.0) * 0.9 * drop / np.maximum(lean, 1e-6)
    uv = np.stack([p[..., 0] + n[..., 0] * way, p[..., 2] + n[..., 2] * way], 2)
    under = n[..., 1].mean(1) < -0.75
    uv[under] = p[under][..., (0, 2)]
    return uv / tiles[:, None, None]


def _poured(name, field, lo, hi, tris, dress, cell=None, seed=None, light=1.0, fine=100, relief=0.8, owner=None, tops=None, shapes=None, lay=None):
    """A field skinned as one object of about tris triangles: dress(P of the corners, of the middles) gives each triangle's material;
    lay: how the texture is laid on (drape)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    cell = cell or float(np.clip(np.prod(hi - lo) ** (1 / 3) / fine, 0.16, 1.0))
    lo, hi = lo - cell * 2.5, hi + cell * 2.5
    seed = RNG.randrange(1 << 30) if seed is None else seed
    waves = [_waves(seed + i, s) for i, s in enumerate((13, 3.0, 21, 8.0))]
    P, Q = _nets(_grid(field, lo, hi, cell), lo, cell)
    if not len(P):
        raise ValueError(f"{name}: nothing to cast, its lumps are empty")
    P = _settle(field, P, cell, 1)
    unit = lambda g: g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    N = unit(_slope(field, P))
    # The dirt laid on as a relief: the thinning keeps corners where a shade ends, too.
    shade = np.clip(_tone(_marks(field, P, N, waves), "umber").mean(1) - 1, -0.7, 0.3)
    P, tri = _thin(P + N * (shade * relief)[:, None], Q, tris)
    P = _settle(field, P, 1.2, 4)
    N = unit(_slope(field, P))
    tri = _turned(P, N, tri)
    ends = np.concatenate([tri, tri[:, ::-1]], 0)

    def around(v):
        """The mean of each point's neighbours."""
        more, many = np.zeros_like(v), np.zeros(len(P))
        for k in range(3):
            np.add.at(more, ends[:, k], v[ends[:, (k + 1) % 3]])
            np.add.at(many, ends[:, k], 1)
        return more / np.maximum(many, 1)[:, None]
    for _ in range(12):                 # and what is folded still is drawn flat
        turn = unit(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]))
        bad = (turn * unit(N[tri].sum(1))).sum(1) < 0.35
        if not bad.any():
            break
        hit = np.unique(tri[bad])
        P[hit] = 0.45 * P[hit] + 0.55 * around(P)[hit]
        P = _settle(field, P, 0.5, 2)
        N = unit(_slope(field, P))
    tri = _turned(P, N, tri)
    marks = _marks(field, P, N, waves)
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1).tolist(), [], tri.tolist())
    mats = dress(P, tri)
    kinds, tone = np.array([x.get("years", "ash") for x in mats]), np.empty((len(tri), 3, 3))
    for kind in set(kinds.tolist()):
        c = _tone(marks, kind, light)
        tone[kinds == kind] = (0.68 * c + 0.32 * around(c))[tri[kinds == kind]]        # once smoothed over the neighbours
    slots = {}
    for x in mats:
        if x.name not in slots:
            slots[x.name] = len(slots)
            me.materials.append(x)
    me.polygons.foreach_set("material_index", np.array([slots[x.name] for x in mats], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(tri), bool))
    mid = P[tri].mean(1)
    own = owner(mid) if owner else np.zeros(len(tri), int)
    beside = {(t[k], t[(k + 1) % 3]): i for i, t in enumerate(tri.tolist()) for k in range(3)}
    beside = [[beside.get((t[(k + 1) % 3], t[k]), i) for k in range(3)] for i, t in enumerate(tri.tolist())]
    for _ in range(4):                  # a triangle goes with the lump of the ones beside it, so that the texture breaks along one line
        a, b, c = own[np.array(beside)].T
        own = np.where((a == b) | (a == c), a, np.where(b == c, b, own))
    shapes = shapes or [field]
    faces = np.stack([np.where((f(P) < -1.5)[:, None], N, unit(_slope(f, P))) for f in shapes])
    tiles = np.array([x["tile"] for x in mats], float)
    uv = lay(P, N, tri, beside, tiles) if lay else drape(P, faces[own[:, None], tri], tri, own, np.array(tops if tops is not None else [hi[1]], float), tiles)
    me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", np.concatenate([uv, np.ones(uv.shape[:2] + (1,))], 2).astype(np.float32).ravel())
    me.attributes.new("tone", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", tone.astype(np.float32).ravel())
    me.attributes.new("own_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", np.stack([-N[:, 0], N[:, 2], N[:, 1]], 1)[tri.ravel()].astype(np.float32).ravel())
    me.attributes.new("shade_delta", "FLOAT", "FACE")
    me.attributes.new("uv_shift", "FLOAT2", "FACE").data.foreach_set("vector", np.tile(np.array((RNG.random(), RNG.random()), np.float32), len(tri)))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def casting(name, m, lumps, openings=(), mat=None, fillet=FILLET, uneven=0.10, tris=None, detail=1.0, light=1.0, bare=0.0, lay=None):
    """One body cast in one piece: lumps (box, capsule, drum, ball, beads) run into one another, brown in the grooves where they meet, and openings
    cut into it with a double lip and a dark lining. It can't fail: lumps may overlap or touch as they like, an opening finds the skin by itself
    and gets a floor where the body is too shallow. fillet: how softly lumps meet; uneven: how far the skin wavers;
    tris: how many triangles (default by the lumps and openings, times detail); light: a factor on its colour; bare: the share of it where
    m["wattle"] shows; lay: how its texture is laid on (default drape)."""
    lumps, mat = list(lumps), mat or m["paint"]
    seed = RNG.randrange(1 << 30)
    waver, order = _waves(seed, 11), sorted(lumps, key=lambda l: -float(np.prod(l.hi - l.lo)))

    def body(P):
        d = order[0](P)
        for l in order[1:]:
            d = _join(d, l(P), 0.25 if getattr(l, "crisp", False) else fillet)
        return d + uneven * waver(P)
    cuts = [o.settle(body) for o in openings]

    def dist(P):
        skin = d = body(P)
        for o in cuts:
            e, w = o.flat(P)
            if isinstance(o, field):
                d = np.maximum(d, -np.maximum(np.maximum(e, -(skin + o.deep)), np.abs(w) - 9))
                d = _join(d, np.maximum(np.hypot(e - o.lip * 0.45, skin + o.lip * 0.12) - o.lip / 2, np.abs(w) - 9), 0.35)
                continue
            R, low = o.lip / 2, -(w + max(o.deep * 0.85, o.lip * 2.5))
            well = e if o.through else np.maximum(e, -(w + o.deep))
            if not o.through:
                d = np.minimum(d, np.maximum(well - 0.8, w + o.lip * 1.2))
            d = np.maximum(d, -np.maximum(well, w - o.reach))
            d = _join(d, np.maximum(np.hypot(e - R * 0.75, skin - R * 0.25) - R, low), 0.6)
            d = _join(d, np.maximum(np.hypot(e + R * 0.10, skin + R * 1.55) - R * 0.66, low), 0.2)
        return d
    lo, hi = np.min([l.lo for l in lumps], 0), np.max([l.hi for l in lumps], 0)
    for o in cuts:
        a, b = o.box()
        lo, hi = np.minimum(lo, a), np.maximum(hi, b)
    lo, hi = lo - uneven * 2 - 0.3, hi + uneven * 2 + 0.3

    def dress(P, tri):
        mid = P[tri].mean(1)
        out = [mat] * len(tri)
        if any(l.mat for l in lumps):
            near = np.argmin([l(mid) for l in lumps], 0)
            out = [m[lumps[i].mat] if lumps[i].mat else mat for i in near]
        skin = body(mid)
        if bare > 0:
            patch = _waves(seed + 9, 15)(mid * (1, 1.6, 1)) + 0.45 * _waves(seed + 10, 5)(mid)
            for i in np.nonzero(patch > np.quantile(patch, 1 - bare))[0]:
                out[i] = m["wattle"]
        for o in [o for o in cuts if not isinstance(o, field)]:
            e, w = o.flat(mid)
            for i in np.nonzero((e < 0.45) & (skin < -o.lip * 0.95) & (w > -o.deep - 0.6))[0]:
                out[i] = m[o.mat]
        return out
    count = tris or int(detail * (260 * len(lumps) + sum((250 * getattr(o, "n", 1) if isinstance(o, field) else 540) + 4 * (o.w + o.h) for o in cuts)))
    return [_poured(name, dist, lo, hi, count, dress, seed=seed, light=light, owner=lambda P: np.argmin([l(P) for l in lumps], 0), tops=[l.hi[1] for l in lumps],
                    shapes=lumps, lay=lay)]


def cowl(name, m, sections, open="-z", level=None, thick=1.4, lip=2.0, floor=None, mat=None, inside="iron", tris=None, light=1.0, uneven=0.10, extra=(), lay=None):
    """One smooth thick-walled shell like a drop, open on one side, its edge a roll as thick as an arm is wide. sections: [(z, half width, bottom, top,
    squareness)], as many as its shape needs (squareness 2 round, 3 a soft box; its ends round themselves off); open: the side it is open to
    ("+y" a tub, "-y" a hood, "-z", "+x"); level: the game coordinate on that axis where it is cut (default: the middle of its extent, for z its
    end); floor: the height of a floor in it; inside: its lining's key; extra: lumps poured onto its outside."""
    mat, axis, seed = mat or m["paint"], np.array(_dir(open)), RNG.randrange(1 << 30)
    fn, lo, hi, s = _sections(sections)
    i, waver = int(np.argmax(np.abs(axis))), _waves(seed, 14)
    if level is None:
        level = (lo[i] + hi[i]) / 2 if i != 2 else (hi[2] if axis[2] > 0 else lo[2]) - axis[2] * thick * 2.5
    return [_shell(name, m, fn, lo, hi, lambda P: (P[:, i] - level) * axis[i], thick, lip, floor, mat, inside, tris or int(700 + 13 * (hi[2] - lo[2])), light, uneven, waver, seed, extra, lay)]


def _shell(name, m, fn, lo, hi, cut, thick, lip, floor, mat, inside, tris, light, uneven, waver, seed, extra=(), lay=None):
    """What cowl and hull have in common: a thick wall along the shape fn, cut open by cut, a roll round its edge."""
    def outer(P):
        d = fn(P)
        for l in extra:
            d = _join(d, l(P), FILLET)
        return d + uneven * waver(P)

    def dist(P):
        s, c = outer(P), cut(P)
        inner = fn(P) + thick
        d = np.maximum(s, -inner)
        if floor is not None:
            d = np.minimum(d, np.maximum(inner - 0.3, np.abs(P[:, 1] - floor + 0.5) - 0.5))
        d = np.maximum(d, c)
        return _join(d, np.hypot(s + lip * 0.12, c + lip * 0.1) - lip / 2, 0.8)

    def dress(P, tri):
        mid = P[tri].mean(1)
        deep = (fn(mid) < -thick * 0.55) & (cut(mid) < -lip * 0.35)
        return [m[inside] if q else mat for q in deep]
    for l in extra:
        lo, hi = np.minimum(lo, l.lo), np.maximum(hi, l.hi)
    return _poured(name, dist, lo - lip * 0.6 - 0.4, hi + lip * 0.6 + 0.4, tris, dress, seed=seed, light=light, shapes=[fn], lay=lay)


def hull(name, m, sections, deck_y=None, thick=1.5, lip=2.4, mat=None, inside="iron", tris=None, light=1.0, uneven=0.12, extra=(), lay=None):
    """A boat's body in one pour, a deep thick trough: sections [(z, half width, keel y, gunwale y, squareness)] from stern to bow, both ends round
    themselves off (a small last section gives a snout, a full one a blunt end); its gunwale one fat roll; deck_y: a floor at that height;
    extra: lumps poured onto it (a brow at the bow, bosses, feet)."""
    mat, seed = mat or m["paint"], RNG.randrange(1 << 30)
    fn, lo, hi, s = _sections(sections, True)
    top = np.array(sorted([(tuple(q) + (2.6,))[:5] for q in sections]), float)
    hi[1] = top[:, 3].max()
    cut = lambda P: P[:, 1] - np.interp(P[:, 2], top[:, 0], top[:, 3])
    return [_shell(name, m, fn, lo, hi, cut, thick, lip, deck_y, mat, inside, tris or int(900 + 14 * (hi[2] - lo[2])), light, uneven, _waves(seed, 16), seed, extra, lay)]
