"""What is built of plate: covers, cabs and hulls."""
import math

from mathutils import noise

from common import formkit as fk
from kits.dieselkit.base import LAP, PLATE, Mould
from kits.dieselkit.plates import deck
from kits.dieselkit.shells import _plain, _rows, _wear
from kits.mouldkit import rrect
from kits.platekit import RIVET, RNG, V, _off, _size, Frame, port


def _hole(name, f, w, h, deep=3.0, r=None):
    x = Mould(name)
    x.rect(f, w, h, [(-deep, 0), (deep, 0)], _plain(), r, 3, (True, True))
    return x.done()


def cover(name, m, x0, x1, y, z0, z1, foot=None, mat=None, cant=None, louvres=3, size="S"):
    """The engine's lid: a round-shouldered sheet over it, open below and at its ends, its top at y, slanted louvres on its shoulders; four posts down
    to foot (None: no posts)."""
    x, mat = Mould(name), mat or m["paint"]
    c, hw = (x0 + x1) / 2, (x1 - x0) / 2
    cant = hw * 0.8 if cant is None else cant
    arc = [fk.superellipse(hw, y - 2 * cant, y, 2.7, a) for a in (180, 165, 150, 135, 118, 90, 62, 45, 30, 15, 0)]
    low = y - cant
    n = max(1, round((z1 - z0) / 6))
    rings = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n
        outer = [V((c + u, v + 0.08 * noise.noise(V((u / 3, i * 1.3, 7))), z)) for u, v in arc]
        inner = [V((c + u * (1 - PLATE / hw), low + (v - low) * (1 - PLATE / cant), z)) for u, v in arc[::-1]]
        rings.append(outer + inner)
    k = len(arc)
    x.loft(rings, mat, side=[1.0, 1.08, 1.18, 1.18, 1.05, 1.05, 1.18, 1.18, 1.08, 1.0, 1.2] + [0.6] * (k - 1) + [1.2], caps_tone=(1.25, 1.25))
    for z, way in ((z0, 1), (z1, -1)):
        band = lambda e, g: [V((c + u * (1 + g / hw), low + (v - low) * (1 + g / cant), z + way * e)) for u, v in arc]
        rows = [band(0.05, -0.1), band(0.05, 0.24), band(1.9, 0.24), band(1.95, -0.1)]
        x.loft(rows, mat, (False, False), tones=[0.9, 1.25, 1.2, 0.85], closed=False)
        for a in range(12, 171, 13):
            u, v = fk.superellipse(hw + 0.24, y - 2 * cant - 0.2, y + 0.24, 2.7, a)
            nn = V((math.copysign(abs(u / hw) ** 1.7, u), abs((v - low) / cant) ** 1.7, 0))
            for q, s in ((0.55, 0), (1.35, 6)):
                u2, v2 = fk.superellipse(hw + 0.24, y - 2 * cant - 0.2, y + 0.24, 2.7, a + s)
                x.rivet((c + u2, v2, z + way * q), nn, mat, RIVET, 1.25)
    for s in (-1, 1):
        for i in range(louvres):
            z = z0 + 2.4 + (z1 - z0 - 4.8) * (i + 0.5) / louvres
            dz = (z1 - z0 - 4.8) / louvres * 0.36
            p = lambda a, g: V((c + s * fk.superellipse(hw + g, 0, 1, 2.7, a)[0], fk.superellipse(hw, y - 2 * cant - g, y + g, 2.7, a)[1], 0))
            ring = lambda e, g: [p(a, g) + V((0, 0, z + e)) for a in (22, 36, 52, 66)]
            x.loft([ring(dz, 0.0), ring(dz * 0.9, 0.62), ring(-dz, 0.05)], mat, (False, False), tones=[0.5, 1.3, 1.0], closed=False)
    if foot is not None:
        s = _size(size)
        for px in (x0 + s * 0.5, x1 - s * 0.5):
            for pz in (z0 + 1.0, z1 - 1.0):
                x.bar((px, foot, pz), (px, low + 0.4, pz), s * 0.7, s, m["frame"], (0, 0, 1), tones=[0.9, 1.0])
    return [x.done()]


def cab(name, m, x0, x1, y0, y1, z0, z1, eye=None, back="open", doors="both", hatch=True, slit=1.5, mat=None, shoulder=None, floor=True, corner=None, slits=None):
    """The blunt cab, a cistern stood on end: walls with generous corners rolling over into the roof, a viewing slit under a cast brow, doorways with thick
    rolled rims. x0..x1, z0..z1 its outside, y0 its foot, y1 the roof's top. A seated rider's eyes are 13.4 and the crown 14.7 over the
    seat's point, the knees 8.5 before it: with y1 17 over the seats' points the slit is at the eyes (eye: its middle). doors: "both", "left"
    (+x), "right" (-x), "none"; back: "open", "half", "closed"; slits: [(x, width)] instead of one across."""
    mat, parts, w, d = mat or m["paint"], [], x1 - x0, z1 - z0
    r = min(w, d) * 0.27 if corner is None else corner
    sh = min(4.0, (y1 - y0) * 0.24, min(w, d) * 0.3) if shoulder is None else shoulder
    eye = y1 - 3.6 if eye is None else eye
    f = Frame(((x0 + x1) / 2, y0, (z0 + z1) / 2), "+y", "+z")
    t, h = PLATE, y1 - y0
    x = Mould(f"{name}_wall")
    seed = RNG.uniform(0, 40)

    def ring(y, g, wob=0.0):
        pts = [f.p(u, v, y) for u, v in rrect(w + 2 * g, d + 2 * g, max(0.4, r + g), 3)]
        full = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            n = max(1, round((q - p).length / 3.4))
            full += [p.lerp(q, k / n) for k in range(n)]
        c = f.p(0, 0, y)
        return [p + (p - c).normalized() * wob * noise.noise(V((p.x / 4 + seed, p.y / 4, p.z / 4))) for p in full]
    count = len(ring(0, 0))
    roll_ = [(h - sh * (1 - math.sin(a)), -sh * (1 - math.cos(a))) for a in (0, math.radians(28), math.radians(56), math.radians(80))] + [(h, -sh * 1.5)]
    rows = [(0, 0), (h * 0.22, 0), (h * 0.45, 0), ((h - sh) * 0.86, 0)] + roll_

    def fit(y, g):      # the same count of points at every height
        base, c = ring(y, 0, 0.2 if 0 < y < h - sh * 0.9 else 0.0), f.p(0, 0, y)
        kx, kz = (w + 2 * g) / w, (d + 2 * g) / d
        return [V((c.x + (p.x - c.x) * kx, p.y, c.z + (p.z - c.z) * kz)) for p in base]
    outer = [fit(y, g) for y, g in rows]
    inner = [fit(min(y, h - t), g - t) for y, g in rows]
    tones = [0.85, 0.95, 1.0, 1.05, 1.1, 1.2, 1.15, 1.0, 0.95]
    x.loft(inner[::-1] + outer, mat, (True, True), tones=[0.6] * len(inner) + tones, mats=[m["iron"]] * (len(inner) - 1) + [m["raw"]] + [None] * (len(outer) - 1), caps_mat=(m["iron"], None), caps_tone=(0.6, 0.95))
    body = x.done()
    cuts, x = [], Mould(f"{name}_fittings")
    zf, zb, cx = z1, z0, (x0 + x1) / 2
    slits = [(cx, w - 2 * r - 0.6)] if slits is None else slits
    for sx, sw in slits:
        ff = Frame((sx, eye, zf), "+z")
        cuts.append(_hole(f"{name}_c0", ff, sw, slit, 1.6, slit * 0.45))
        side = [(slit / 2 + 0.02, 0.0), (slit / 2 - 0.1, 1.5), (slit / 2 + 0.15, 1.75), (slit / 2 + 0.75, 1.45), (slit / 2 + 1.35, 0.0)]
        rings = [[ff.p(u, v - (1 - k) * 0.7, e * k) for v, e in side] for u, k in ((-sw / 2 - 1.0, 0.35), (-sw / 2 - 0.4, 0.85), (-sw * 0.2, 1.0), (sw * 0.2, 1.0), (sw / 2 + 0.4, 0.85), (sw / 2 + 1.0, 0.35))]
        x.loft(rings, m["iron"], side=[0.6, 1.2, 1.3, 1.1, 1.0])
        x.rect(ff, sw + 0.7, slit + 0.7, [(-0.1, 0), (0.3, -0.05), (0.3, -0.32), (-0.1, -0.38)], m["iron"], slit * 0.5, 2, (False, False), tones=[0.8, 1.15, 1.1, 0.7])

    ways = []

    def way_in(nm, ff, ww, hh):
        cuts.append(_hole(nm, ff, ww, hh, 1.6))
        ways.append((ff, ww / 2 + 1.0, hh / 2 + 1.0))
        x.rect(ff, ww, hh, [(-PLATE - 0.1, 0.05), (-PLATE - 0.1, 0.55), (0.0, 0.8), (0.42, 0.55), (0.42, 0.1), (0.0, -0.12), (-PLATE - 0.1, 0.05)], m["raw"], None, 3, (False, False), tones=[0.7, 0.9, 1.05, 1.2, 1.2, 0.9, 0.7], shade=0.92)
    dw, dh = min(d - 2 * r * 0.55 - 1.0, 9.0), h - sh * 0.75 - 2.6
    for s, x_ in ((1, x1), (-1, x0)):
        ff = Frame((x_, y0 + 1.7 + dh / 2, (z0 + z1) / 2 - d * 0.04), (s, 0, 0))
        if doors == "both" or doors == ("left" if s > 0 else "right"):
            way_in(f"{name}_c{s}", ff, dw, dh)
        else:
            parts += port(f"{name}_port{s}", m, Frame((x_, eye - 0.4, (z0 + z1) / 2), (s, 0, 0)), min(1.7, d * 0.13))
    if back in ("open", "half"):
        lo = 1.7 if back == "open" else h * 0.42
        hh = h - sh * 0.75 - 0.9 - lo
        way_in(f"{name}_cb", Frame((cx, y0 + lo + hh / 2, zb), "-z"), w - 2 * r * 0.55 - 1.0, hh)
    fk.cut(body, *cuts, inside=m["raw"])
    parts.append(body)
    # The foot's flange and the seam under the shoulder, each with its double line of rivets.
    top = h - sh
    x.loft([fit(0.01, -0.1), fit(0.05, 0.32), fit(1.5, 0.32), fit(1.56, -0.1)], mat, (False, False), tones=[0.8, 1.1, 1.25, 0.9])
    pts = fit(top - 0.3, 0)
    run = [0.0]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        run.append(run[-1] + (b - a).length)
    n = max(12, round(run[-1] / 1.8))
    c = f.p(0, 0, 0)
    for i in range(n):
        for q, ph in ((0.0, 0.0), (0.8, 0.5)):
            s = run[-1] * (i + ph) / n
            k = next(j for j in range(count) if s <= run[j + 1] + 1e-6)
            p = pts[k].lerp(pts[(k + 1) % count], (s - run[k]) / max(1e-6, run[k + 1] - run[k])) + V((0, q - 0.4, 0))
            e = (pts[(k + 1) % count] - pts[k]).normalized()
            nn = V((e.z, 0, -e.x))
            nn = nn if nn.dot(V((p.x - c.x, 0, p.z - c.z))) > 0 else -nn
            hidden = any(nn.z > 0.8 and abs(p.x - sx) < sw / 2 + 1.2 and eye - slit < p.y < eye + slit + 1.2 for sx, sw in slits)
            hidden = hidden or any(abs((p - ff.at).dot(ff.out)) < 2 and abs((p - ff.at).dot(ff.across)) < u and abs((p - ff.at).dot(ff.up)) < v for ff, u, v in ways)
            if not hidden:
                x.rivet(p + nn * 0.04, nn, mat, RIVET, 1.25)
    if hatch:
        q = min(3.0, min(w, d) * 0.24)
        x.turned((cx + w * 0.06, y1 - 0.2, (z0 + z1) / 2 - 0.3), "+y", [(0, q * 1.12), (0.5, q * 1.12), (0.6, q), (1.0, q), (1.35, q * 0.72), (1.5, q * 0.3)], m["iron"], 12, (False, True), tones=[0.8, 1.15, 0.8, 1.2, 1.05, 1.0])
        x.pipe([(cx + w * 0.06 - 0.8, y1 + 1.0, (z0 + z1) / 2 - 0.3), (cx + w * 0.06 - 0.8, y1 + 1.9, (z0 + z1) / 2 - 0.3), (cx + w * 0.06 + 0.8, y1 + 1.9, (z0 + z1) / 2 - 0.3), (cx + w * 0.06 + 0.8, y1 + 1.0, (z0 + z1) / 2 - 0.3)], 0.2, m["raw"], 5, 0.5)
    parts.append(x.done())
    if floor:
        parts += deck(f"{name}_floor", m, x0 + r * 0.45, x1 - r * 0.45, z0 + r * 0.45, z1 - r * 0.45, y0 + PLATE + 0.25, beams=None)
    return parts


def hull(name, m, sections, bow="blunt", stern="blunt", courses=None, deck_y=None, mat=None, other=(), rail_=0.85, rivets=True, strakes=(0.36,), keel=True, dent=0.14, stripes=()):
    """A boat's body, half a cistern: sections [(z, half width, keel y, gunwale y, squareness[, x offset])] from the stern forward; courses of plate as in
    shell, a rolled gunwale as thick as an arm, riveted strakes along it (strakes: how far down, as a share of its depth). bow and stern: "blunt" adds a
    full round end to the last section (it reaches about the section's half width further), "flat" a plate, None nothing. deck_y: a floor at that
    height. other, stripes: as in shell."""
    st = sorted([tuple(s) + (0.0,) * (6 - len(s)) for s in sections])
    for kind, s, way in ((bow, st[-1], 1), (stern, st[0], -1)):
        if kind == "blunt":
            z, w, y0, y1, n, dx = s
            deep = y1 - y0
            for e, k, u in ((0.42, 0.90, 0.08), (0.74, 0.66, 0.24), (0.92, 0.38, 0.44), (0.99, 0.14, 0.62)):
                st.append((z + way * w * e, w * k, y0 + deep * u, y1 + deep * 0.05 * e, max(2.0, n - 0.6 * e), dx))
    st = sorted(st)
    line = fk.Body([(z, w, y0, y1, n, dx) for z, w, y0, y1, n, dx in st])
    body = fk.Body([(z, w, y0, 2 * y1 - y0, n, dx) for z, w, y0, y1, n, dx in st])     # its lower half is the hull
    mat, z0, z1 = mat or m["paint"], body.z0, body.z1
    courses = max(2, round((z1 - z0) / 10)) if courses is None else courses
    zs = list(courses) if isinstance(courses, (list, tuple)) else [z0 + (z1 - z0) * i / courses for i in range(courses + 1)]
    angles = [180 + 180 * k / 14 for k in range(15)]
    parts, every = [], set()
    x = Mould(f"{name}_plates")
    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        proud = LAP if i % 2 else 0.0
        rows = max(1, round((zb - za) / 4.0))
        cuts = _rows(za, zb, rows, [c for s in stripes for c in s], [q[0] for q in st])
        every.update(cuts)
        mt, tone_c, seed = m["other"] if i in other else mat, _off(0.07), RNG.uniform(0, 50)
        lay, nor = [], []
        for z in cuts:
            t = (z - za) / (zb - za)
            nn = [body.normal(z, a) for a in angles]
            pp = [V(body.at(z, a, proud)) for a in angles]
            lay.append([p + n * noise.noise(V((p.x / 5 + seed, p.y / 5, p.z / 5))) * math.sin(math.pi * t) * 2 * dent for p, n in zip(pp, nn)])
            nor.append(nn)
        arc = [0.0]
        for k in range(14):
            arc.append(arc[-1] + (lay[0][k + 1] - lay[0][k]).length)
        x.new()
        for j in range(len(cuts) - 1):
            paint = m["accent"] if any(s[0] < (cuts[j] + cuts[j + 1]) / 2 < s[1] for s in stripes) else mt
            q = 1 / paint["tile"]
            for k in range(14):
                va, vb = (arc[k], arc[k + 1]) if k < 7 else (arc[-1] - arc[k], arc[-1] - arc[k + 1])
                ts = [_wear(lay[a][b], V((nor[a][b].x, nor[a][b].y + 0.45, nor[a][b].z))) * tone_c for a, b in ((j, k), (j, k + 1), (j + 1, k + 1), (j + 1, k))]
                x.face([lay[j][k], lay[j][k + 1], lay[j + 1][k + 1], lay[j + 1][k]], paint, [(cuts[j] * q, va * q), (cuts[j] * q, vb * q), (cuts[j + 1] * q, vb * q), (cuts[j + 1] * q, va * q)], ts, nor[j][k] + nor[j][k + 1])
        inner = [[p - n * PLATE for p, n in zip(lay[j], nor[j])] for j in (0, -1)]
        for k in range(14):
            x.face([inner[0][k], inner[0][k + 1], inner[1][k + 1], inner[1][k]], m["iron"], None, 0.75, -(nor[0][k] + nor[0][k + 1]))
            for j, way in ((0, -1), (-1, 1)):
                x.face([lay[j][k], lay[j][k + 1], inner[j][k + 1], inner[j][k]], m["raw"], None, 0.9, (0, 0, way))
        if rivets:
            for j, way in ((0, 1), (-1, -1)):
                if not proud:
                    continue
                z = (za, zb)[j]
                for e, ph in ((0.7, 0.0), (1.5, 0.5)):
                    num = max(6, round(arc[-1] / 2.1))
                    for b in range(num):
                        a = 180 + 180 * (b + 0.5 + ph * 0.6) / num
                        n = body.normal(z + way * e, a)
                        if n.y > -0.72:
                            x.rivet(body.at(z + way * e, a, proud), n, mt, RIVET, 1.25)
    parts.append(x.done())
    x = Mould(f"{name}_rims")
    zz = sorted(every)
    for share in strakes:       # a riveted rubbing strake
        for left in (0, 1):
            put = lambda z, dv, g: V(body.at(z, (180 + 57.3 * share + dv) if left else (360 - 57.3 * share - dv), LAP + g))
            hw = lambda z: 57.3 * 0.8 / max(3.0, line.station(z)[2] - line.station(z)[1])
            x.loft([[put(z, -hw(z), -0.5), put(z, -hw(z) * 0.8, 0.42), put(z, hw(z) * 0.8, 0.42), put(z, hw(z), -0.5)] for z in zz], mat, side=[1.2, 1.25, 1.1, 1.0], skip=(3,))
            if rivets:
                num = round((z1 - z0) / 2.6)
                for k in range(num):
                    z = z0 + (z1 - z0) * (k + 0.5) / num
                    x.rivet(put(z, 0, 0.42), body.normal(z, (180 + 57.3 * share) if left else (360 - 57.3 * share)), mat, RIVET, 1.35)
    path = [V(body.at(z, 0, 0)) for z in zz] + [V(body.at(z, 180, 0)) for z in reversed(zz)]     # the gunwale, all the way round
    r, up = rail_, V((0, 1, 0))
    rings = []
    for i, p in enumerate(path):
        d = path[(i + 1) % len(path)] - path[i - 1]
        s = V((d.z, 0, -d.x)).normalized()
        rings.append([p + (s * math.cos(a) * 1.15 + up * math.sin(a)) * r + up * 0.15 for a in (math.tau * (j + 0.5) / 7 for j in range(7))])
    x.loft(rings + [rings[0]], m["raw"] if mat is m["paint"] else mat, (False, False), tones=[_off(0.1) for _ in rings] + [1.0], shade=0.92)
    for z, way, kind in ((z0, -1, stern), (z1, 1, bow)):
        pts = [V(body.at(z, a, 0.05)) for a in angles]
        mid = sum(pts, V((0, 0, 0))) / len(pts)
        if kind == "blunt":
            x.loft([pts, [mid + (p - mid) * 0.6 + V((0, 0, way * body.station(z)[0] * 0.35)) for p in pts]], mat, (False, True), tones=[1.05, 1.0])
        elif kind:
            x.new().face([p + V((0, 0, way * 0.05)) for p in pts], mat, None, 1.0, (0, 0, way))
        if kind:
            x.new().face([p - V((0, 0, way * 0.4)) for p in pts], m["iron"], None, 0.7, (0, 0, -way))
    if keel:
        keel_ = [V((line.station(z)[4], body.at(z, 270)[1], z)) for z in zz[1:-1]]
        x.loft([[p + V((u, v, 0)) for u, v in ((-0.7, 0.3), (0.7, 0.3), (0.5, -1.1), (-0.5, -1.1))] for p in keel_], m["frame"], side=[1, 1.1, 0.9, 1.1])
    parts.append(x.done())
    if deck_y is not None:
        half = lambda z: max((abs(body.at(z, 180 + a)[0] - body.station(z)[4]) for a in range(0, 90, 3) if body.at(z, 180 + a)[1] >= deck_y - 0.6), default=0.0) if body.station(z)[1] < deck_y - 0.8 else 0.0
        x, n = Mould(f"{name}_deck"), max(2, round((z1 - z0) / 6))
        zs_ = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
        for za, zb in zip(zs_, zs_[1:]):
            wa, wb = half(za + 0.1) - PLATE * 0.8, half(zb - 0.1) - PLATE * 0.8
            if min(wa, wb) < 0.6 and max(wa, wb) < 1.2:
                continue
            cols = max(1, round(max(wa, wb) * 2 / 7))
            for c in range(cols):
                u0, u1 = -1 + 2 * c / cols, -1 + 2 * (c + 1) / cols
                y, g = deck_y + RNG.uniform(-0.04, 0), 0.06
                x.new().face([(max(0.05, wa) * u0 + g, y, za + g), (max(0.05, wa) * u1 - g, y, za + g), (max(0.05, wb) * u1 - g, y, zb - g), (max(0.05, wb) * u0 + g, y, zb - g)], m["deck"], None, _off(0.12), (0, 1, 0))
                for z, w_ in ((za + 0.8, wa), (zb - 0.8, wb)):
                    for u in (u0 + 0.08, u1 - 0.08):
                        x.rivet((w_ * u, y, z), (0, 1, 0), m["deck"], RIVET * 0.9)
            x.new().face([(max(0.1, wa), deck_y - 0.35, za), (-max(0.1, wa), deck_y - 0.35, za), (-max(0.1, wb), deck_y - 0.35, zb), (max(0.1, wb), deck_y - 0.35, zb)], m["hole"], None, 0.8, (0, 1, 0))
        parts.append(x.done())
    return parts
