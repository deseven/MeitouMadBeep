"""The round shells engines are housed in, and the windows cut into them."""
import math

import bpy
from mathutils import noise

from common import formkit as fk
from kits.dieselkit.base import LAP, PLATE, Mould
from kits.mouldkit import rrect
from kits.platekit import RIVET, RNG, V, _off


def _wear(p, n, k=1.0):
    """How bare a shell's plate is: bright on the shoulders, dark below, in patches."""
    patch = noise.noise(V((p[0] / 7 + 3, p[1] / 7, p[2] / 7)))
    top = max(0.0, 1 - abs(n.y - 0.62) / 0.45)
    return (1 + 0.26 * k * top + 0.24 * k * patch) * (1 - 0.2 * k * max(0.0, -n.y))


def shell(name, m, sections, courses=None, openings=(), front="dome", back="dome", mat=None, other=(), stripes=(), dent=0.16, rivets=True, belts=True, bulge=None, da=15.0, thick=PLATE, rim=0.62):
    """The riveted shell: a round-shouldered body along z through sections [(z, half width, bottom y, top y, squareness[, x offset])], squareness 2 an
    ellipse, 3 to 4 a boiler with shoulders (as formkit.Body, which can be given instead). It is built of lapped courses (a number, or the list of
    seams' z), each seam a rolled bead with a double line of rivets behind it. openings: [(z0, z1, angle0, angle1)] cut into it, angle 0 the +x side,
    90 the top, 270 the bottom, each with a thick rolled rim: a cockpit (z0, z1, 50, 130), a doorway (z0, z1, -40, 40). front and back: "dome" (a
    dished end), "flat" (a plate behind the rim, for a mouth or a star) or "open" (one sees in). other: the courses in m["other"];
    stripes: [(z0, z1)] painted round it in the accent; on(sections, z, angle) gives the Frame for what is bolted on it."""
    body = sections if isinstance(sections, fk.Body) else fk.Body(sections)
    mat = mat or m["paint"]
    z0, z1 = body.z0, body.z1
    if courses is None:
        courses = max(1, round((z1 - z0) / 9))
    zs = list(courses) if isinstance(courses, (list, tuple)) else [z0 + (z1 - z0) * i / courses for i in range(courses + 1)]
    hollow = bool(openings) or "open" in (front, back)
    count = round(360 / da)
    angles = [90 + da * k for k in range(count)]
    parts, openings = [], [tuple(o) for o in openings]

    proud = lambda i: LAP if i % 2 and len(zs) > 2 else 0.0

    def ring(z, lift):
        return [V(body.at(z, a, lift)) for a in angles]

    def inside(z, a, more=0.9):
        for o in openings:
            w = max(1.0, body.station(z)[0])
            if o[0] - more < z < o[1] + more:
                mid, half = (o[2] + o[3]) / 2, abs(o[3] - o[2]) / 2 + math.degrees(more / w)
                if abs((a - mid + 180) % 360 - 180) < half:
                    return True
        return False

    for i, (za, zb) in enumerate(zip(zs, zs[1:])):
        x, mt = Mould(f"{name}_course{i}"), m["other"] if i in other else mat
        rows = max(1, round((zb - za) / 4.6))
        cuts = _rows(za, zb, rows, [c for s in stripes for c in s], [st[0] for st in body.st])
        seed = RNG.uniform(0, 50)
        lay, normals = [], []
        for z in cuts:
            t = (z - za) / (zb - za)
            row, nn = [], []
            for a in angles:
                n = body.normal(z, a)
                p = V(body.at(z, a, proud(i)))
                k = noise.noise(V((p.x / 5 + seed, p.y / 5, p.z / 5))) * math.sin(math.pi * t) * 2 * dent
                row.append(p + n * k)
                nn.append(n)
            lay.append(row)
            normals.append(nn)
        arc = [0.0]
        for k in range(count):
            arc.append(arc[-1] + (lay[0][(k + 1) % count] - lay[0][k]).length)
        half, tone_c = arc[-1] / 2, _off(0.07)
        x.new()
        tone = lambda j, k: _wear(lay[j][k], normals[j][k]) * tone_c
        for j in range(len(cuts) - 1):
            mid = (cuts[j] + cuts[j + 1]) / 2
            paint = m["accent"] if any(s[0] < mid < s[1] for s in stripes) else mt
            q = 1 / paint["tile"]
            for k in range(count):
                e = (k + 1) % count
                va, vb = (arc[k], arc[k + 1]) if arc[k] < half - 1e-6 else (arc[-1] - arc[k], arc[-1] - arc[k + 1])
                x.face([lay[j][k], lay[j][e], lay[j + 1][e], lay[j + 1][k]], paint, [(cuts[j] * q, va * q), (cuts[j] * q, vb * q), (cuts[j + 1] * q, vb * q), (cuts[j + 1] * q, va * q)],
                       [tone(j, k), tone(j, e), tone(j + 1, e), tone(j + 1, k)], normals[j][k] + normals[j][e])
        ends_ = [(0, -1), (len(cuts) - 1, 1)]
        if hollow:
            inner = [[p - n * thick for p, n in zip(lay[j], normals[j])] for j in (0, -1)]
            q = 1 / m["iron"]["tile"]
            for k in range(count):
                e = (k + 1) % count
                x.face([inner[0][k], inner[0][e], inner[1][e], inner[1][k]], m["iron"], [(za * q, arc[k] * q), (za * q, arc[k + 1] * q), (zb * q, arc[k + 1] * q), (zb * q, arc[k] * q)], 0.8, -(normals[0][k] + normals[0][e]))
                for (j, way), low in zip(ends_, inner):
                    x.face([lay[j][k], lay[j][e], low[e], low[k]], m["raw"], None, 0.9, (0, 0, way))
        ob = x.done()
        here = [o for o in openings if o[1] > za - 0.6 and o[0] < zb + 0.6]
        if here:
            fk.cut(ob, *[_window(f"{name}_cut", body, o, thick) for o in here], inside=m["raw"])
        parts.append(ob)

    # The seams: the proud course's rolled edge, worn bright, and two lines of rivets along it.
    x = Mould(f"{name}_seams")

    def edge(z, way, mt):
        rows = [ring(z - way * 0.05, LAP + 0.015), ring(z + way * 0.17, LAP * 0.62), ring(z + way * 0.12, -0.2)]
        keep = [k for k in range(count) if not inside(z, angles[k] + da / 2, 0.0)]
        x.loft(rows, mt, (False, False), tones=[1.2, 1.4, 0.8], skip=[k for k in range(count) if k not in keep])

    def dots(z, lift, phase, mt, gap=2.25):
        fine = [90 + 5 * k for k in range(73)]
        pts = [V(body.at(z, a, 0)) for a in fine]
        run = [0.0]
        for a, b in zip(pts, pts[1:]):
            run.append(run[-1] + (b - a).length)
        num = max(8, round(run[-1] / max(gap, run[-1] / 28)))
        k = 0
        for i in range(num):
            s = (i + phase) / num * run[-1]
            while run[k + 1] < s:
                k += 1
            a = fine[k] + 5 * (s - run[k]) / max(1e-6, run[k + 1] - run[k])
            if 236 < a % 360 < 304 or inside(z, a) or RNG.random() < 0.02:
                continue
            n = body.normal(z, a)
            x.rivet(body.at(z, a, lift), n, mt, RIVET, _wear(V(body.at(z, a)), n) * 1.18)

    for i, z in enumerate(zs):
        for k, way in ((i - 1, 1), (i, -1)):       # the course behind the seam, and the one before it
            if not 0 <= k < len(zs) - 1:
                continue
            last = i in (0, len(zs) - 1)
            if not last and not proud(k):
                continue
            if belts and not last:
                edge(z, way, m["other"] if k in other else mat)
            if rivets and zs[k + 1] - zs[k] > 4.2:
                for q, phase in ((0.75, 0.0), (1.55, 0.5)) if not last else ((1.05, 0.0), (1.85, 0.5)):
                    dots(z - way * q, proud(k), phase, m["other"] if k in other else mat)
    if belts:       # a lap along each course, by turns to the left and the right of the crown
        for i, (za, zb) in enumerate(zip(zs, zs[1:])):
            a, mt = (47, 133)[i % 2], m["other"] if i in other else mat
            if zb - za < 5 or any(inside(z, a, 1.5) for z in (za + 1, (za + zb) / 2, zb - 1)):
                continue
            steps = [za + 0.3 + (zb - za - 0.6) * k / 2 for k in range(3)]
            hw = math.degrees(0.85 / max(2.0, body.station((za + zb) / 2)[0]))
            put = lambda z, da_, lift: V(body.at(z, a + da_, proud(i) + lift))
            x.loft([[put(z, -hw, -0.2), put(z, -hw, 0.2), put(z, 0, 0.24), put(z, hw, 0.2), put(z, hw, -0.2)] for z in steps], mt, side=[1.25, 1.08, 1.08, 1.25, 1.0], skip=(4,), shade=_wear(put(steps[1], 0, 0), body.normal(steps[1], a)))
            if rivets:
                num = max(2, round((steps[-1] - steps[0]) / 1.7))
                for k in range(num):
                    for s in (-1, 1):
                        z = steps[0] + (steps[-1] - steps[0]) * (k + (0.5 if s < 0 else 0.8)) / (num + 0.4)
                        x.rivet(put(z, s * hw * 0.55, 0.21), body.normal(z, a), mt, RIVET * 0.92, 1.35)

    for z, way, kind, i in ((z0, -1, back, 0), (z1, 1, front, len(zs) - 2)):
        if kind is None:
            continue
        lift = proud(i)
        mt = m["other"] if i in other else mat
        w, y0, y1, sq, dx = body.station(z)
        mid = V((dx, (y0 + y1) / 2, z))
        edge = ring(z, lift - rim * 0.45)
        rings = []
        for k, p in enumerate(edge):
            n = body.normal(z, angles[k])
            n = V((n.x, n.y, 0)).normalized()
            rings.append([p + n * math.cos(t) * rim + V((0, 0, way * 0.12 + math.sin(t) * rim)) for t in (math.tau * (j + 0.5) / 5 for j in range(5))])
        x.loft(rings + [rings[0]], mt, (False, False), tones=[1.12] * (count + 1), side=[1.1, 1.1, 1.0, 1.0, 1.05])
        if kind == "dome":
            deep = min(w, (y1 - y0) / 2) * 0.38 if bulge is None else bulge
            base = ring(z, lift - rim * 0.6)
            put = lambda s, e: [mid + (p - mid) * s + V((0, 0, way * e)) for p in base]
            x.loft([put(1, 0), put(0.86, deep * 0.52), put(0.6, deep * 0.86), put(0.28, deep)], mt, (False, True), tones=[0.9, 1.12, 1.0, 0.95], wrap=False)
            num = max(8, round(math.pi * (w + (y1 - y0) / 2) / 2.3))
            for k in range(num):
                a = 90 + 360 * (k + 0.5) / num
                if 236 < a % 360 < 304:
                    continue
                p = V(body.at(z, a, lift - rim * 0.6))
                n = (V((0, 0, way)) + (p - mid).normalized() * 0.5).normalized()
                x.rivet(mid + (p - mid) * 0.885 + V((0, 0, way * deep * 0.47)), n, mt, RIVET, 1.2)
        elif kind == "flat":
            x.new().face([p + V((0, 0, way * 0.05)) for p in ring(z, lift - 0.4)], mt, None, 0.85, (0, 0, way))
        if kind != "open" and hollow:
            x.new().face([p - V((0, 0, way * 0.5)) for p in ring(z, -thick * 0.9)], m["iron"], None, 0.7, (0, 0, -way))
    for o in openings:
        path = _around(body, o, LAP * 0.5)
        rings = []
        for p, n, side in path:
            rings.append([p + (n * math.cos(t) + side * math.sin(t)) * rim * 0.92 for t in (math.tau * (j + 0.5) / 6 for j in range(6))])
        x.loft(rings + [rings[0]], m["raw"] if mat is not m["raw"] else mat, (False, False), tones=[_off(0.12) for _ in rings] + [1.0], shade=0.95)
    parts.append(x.done())
    return parts


def _rows(za, zb, rows, must=(), stations=()):
    """The z of a course's rows: evenly between its ends, but through the given ones and through the body's own stations."""
    out = [za, zb] + [c for c in must if za + 0.3 < c < zb - 0.3]
    for c in list(stations) + [za + (zb - za) * k / rows for k in range(1, rows)]:
        if za < c < zb and all(abs(c - q) > 1.1 for q in out):
            out.append(c)
    return sorted(out)


def _around(body, o, lift, grow=0.0, scale=1.0, steps=3):
    """The rounded rectangle of an opening on a shell's skin: [(point, normal, the way out of the opening)]."""
    z0, z1, a0, a1 = o[:4]
    w = max(1.0, body.station((z0 + z1) / 2)[0])
    wide = math.radians(abs(a1 - a0)) * w
    r = min(z1 - z0, wide) * Mould.corner if len(o) < 5 else o[4]
    shape = []
    for zz, ss in rrect(z1 - z0 + 2 * grow, wide + 2 * grow, r + grow, steps):
        shape.append((zz, ss))
    fill = []       # the long straight sides follow the skin
    for (za, sa), (zb, sb) in zip(shape, shape[1:] + shape[:1]):
        n = max(1, math.ceil(math.hypot(zb - za, sb - sa) / 3.2))
        fill += [(za + (zb - za) * k / n, sa + (sb - sa) * k / n) for k in range(n)]
    zc, ac = (z0 + z1) / 2, (a0 + a1) / 2
    pos = [(zc + zz * scale, ac + math.degrees(ss * scale / w)) for zz, ss in fill]
    pts = [(V(body.at(z, a, lift)), body.normal(z, a)) for z, a in pos]
    out = []
    for i, (p, n) in enumerate(pts):
        d = (pts[(i + 1) % len(pts)][0] - pts[i - 1][0]).normalized()
        out.append((p, n, d.cross(n).normalized()))
    return out


def _window(name, body, o, thick):
    """The cutter of an opening: it follows the skin inside and outside."""
    x = Mould(name)
    lo, hi = -(thick + 1.2), 1.6
    rings = [[p for p, _, _ in _around(body, o, lift, 0, s)] for lift, s in ((lo, 0.3), (lo, 0.65), (lo, 1), (hi, 1), (hi, 0.65), (hi, 0.3))]
    x.loft(rings, _plain())
    return x.done()


def _plain():
    mat = bpy.data.materials.get("cutter") or bpy.data.materials.new("cutter")
    mat["tile"] = 10.0
    return mat
