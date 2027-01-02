"""Girders and flat work: panels, walls, decks, rails, the wheels' guards, painted marks."""
import math

from mathutils import noise

from kits.dieselkit.base import PITCH, PLATE, Mould
from kits.dieselkit.fittings import _visor
from kits.mouldkit import _axes, _dir, rrect
from kits.platekit import RIVET, RNG, V, _lip, _off, _size, beam, Frame

GIRDERS = {"S": 2.6, "M": 3.8, "L": 5.2}


def girder(name, m, a, b, size="M", up=(0, 1, 0), holes=True, rivets=True, mat=None):
    """A riveted plate girder from a to b (its middle line), size "S", "M", "L" (2.6, 3.8, 5.2 high) or its height: two flanges, a web with round
    lightening holes one sees through, stiffeners between them, the double line of rivets on the top flange."""
    h, a, b, mat = GIRDERS[size] if isinstance(size, str) else float(size), V(a), V(b), mat or m["frame"]
    side, top, d = _axes(b - a, up)
    x, n = Mould(name), (b - a).length
    w, t, web = h * 0.52, h * 0.115 + 0.1, 0.16 + h * 0.02
    for s in (-1, 1):
        c = top * s * (h - t) / 2
        shape = [(-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2)]
        x.loft([[p + c + side * u + top * v for u, v in shape] for p in (a, a.lerp(b, 0.5), b)], mat, side=[0.9, 1.2, 1.0, 1.2], tones=[1.0, _off(0.1), 1.0])
    bays = max(1, round(n / (h * 1.45)))
    pitch, hh, r = n / bays, h / 2 - t * 0.8, h * 0.27
    for i in range(bays):
        c = a + d * pitch * (i + 0.5)
        hw = pitch / 2
        tone = _off(0.08)
        if holes:
            x.new()
            outer = [(hw, 0), (hw, hh), (0, hh), (-hw, hh), (-hw, 0), (-hw, -hh), (0, -hh), (hw, -hh)]
            ring = [(r * math.cos(math.pi * k / 4), r * math.sin(math.pi * k / 4)) for k in range(8)]
            put = lambda q, s: c + d * q[0] + top * q[1] + side * s
            for k in range(8):
                e = (k + 1) % 8
                for s in (-1, 1):
                    x.face([put(outer[k], s * web), put(outer[e], s * web), put(ring[e], s * web), put(ring[k], s * web)], mat, None, [0.92 * tone, 0.92 * tone, 1.08 * tone, 1.08 * tone], side * s)
                x.face([put(ring[k], -web), put(ring[e], -web), put(ring[e], web), put(ring[k], web)], m["raw"], None, 0.95, (d * -(ring[k][0] + ring[e][0]) - top * (ring[k][1] + ring[e][1])))
        else:
            x.bar(c - d * hw, c + d * hw, web * 2, hh * 2, mat, up, (i == 0, i == bays - 1))
        if i:
            p = a + d * pitch * i
            x.loft([[p + top * v + side * u + d * e for u, e in ((-w * 0.42, -0.16), (w * 0.42, -0.16), (w * 0.42, 0.16), (-w * 0.42, 0.16))] for v in (-hh, hh)], mat, (False, False), side=[1.0, 1.2, 1.0, 1.2])
    for p, s in ((a, -1), (b, 1)):
        x.box(Frame(p - d * s * 0.25, d * s, top), w * 1.06, h * 1.04, 0.5, mat, 0.12, (True, True))
    if rivets:
        num = max(2, round(n / 2.6))
        for i in range(num):
            for s in (-1, 1):
                x.rivet(a + d * n * (i + 0.5 + s * 0.12) / num + top * h / 2 + side * s * w * 0.29, top, mat)
    return [x.done()]


def block(name, m, x0, x1, y0, y1, z0, z1, buttress=4.5, mat=None, lip=0.55, plinth=0.6, corner=None, bolts=True):
    """The cast housing that fills an engine's place: upright walls with round corners, a plinth, a thick rolled lip round its top with sunk bolts,
    buttresses down its long sides every so many units (0: none)."""
    x, mat = Mould(name), mat or m["iron"]
    f, w, d, h = Frame(((x0 + x1) / 2, y0, (z0 + z1) / 2), "+y", "+z"), x1 - x0, z1 - z0, y1 - y0
    r = min(w, d) * 0.22 if corner is None else corner
    x.rect(f, w, d, [(0, plinth), (min(1.2, h * 0.2), plinth), (min(1.6, h * 0.26), 0), (h - 1.25, 0), (h - 1.15, lip), (h - 0.3, lip), (h, lip - 0.35)], mat, r, 2, tones=[0.7, 1.05, 0.85, 1.0, 1.1, 1.2, 1.1], caps_tone=(1, 0.95))
    if buttress:
        long_z = d >= w
        n = max(1, round((d if long_z else w) / buttress))
        for i in range(n):
            q = -(d if long_z else w) / 2 + (d if long_z else w) * (i + 0.5) / n
            if abs(q) > (d if long_z else w) / 2 - r * 0.8:
                continue
            for s in (-1, 1):
                face = (w if long_z else d) / 2
                pt = lambda o, v, e: (f.p(s * (face + o), q + e, v) if long_z else f.p(q + e, s * (face + o), v))
                side = [(-0.2, 0.0), (plinth + 0.55, 0.0), (plinth + 0.45, h * 0.3), (lip + 0.1, h - 1.2), (-0.2, h - 1.2)]
                x.loft([[pt(o, v, e) for o, v in side] for e in (-0.42, 0.42)], mat, shade=_off(0.08), side=[0.8, 1.15, 1.15, 1.0, 1.0])
    if bolts:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x.turned(f.p(sx * (w / 2 - r * 0.42), sy * (d / 2 - r * 0.42), h - 0.02), f.out, [(0, 0.46), (0.06, 0.42)], m["hole"], 7, (False, True))
    x.oil.append((V(((x0 + x1) / 2, y0, (z0 + z1) / 2)), max(w, d) * 0.55))
    return [x.done()]


# --- wheels' guards -------------------------------------------------------------------------------------------------------------------------

def spat(name, m, at, radius, width, a0=8.0, a1=172.0, tail=0.0, skirt=None, cheek=None, mat=None, stay=None, bead=True):
    """The mudguard: two pressed halves riveted on a rolled seam over the crown of the wheel whose middle is at (its axle across). radius: its inner
    side over the tread; a0..a1: from where to where, degrees from ahead over the top; tail > 0 draws it out behind into a drop (0.35 a
    good one); skirt: how far its sides come down; cheek "+x" or "-x" closes that side down to the axle, a full spat. stay: the x of the body's
    side, to which two arms run."""
    x, at, mat = Mould(name), V(at), mat or m["paint"]
    skirt, hw, t = radius * 0.16 if skirt is None else skirt, width / 2, 0.46
    n = max(5, round((a1 - a0) / 15))
    cross = [(-1.0, -skirt), (-1.0, 0.0), (-0.74, hw * 0.34), (0.0, hw * 0.46), (0.74, hw * 0.34), (1.0, 0.0), (1.0, -skirt)]
    grow = lambda a: radius * (1 + tail * max(0.0, (a - 80) / 90) ** 1.6)
    spot = lambda a, q, u: at + V((u, math.sin(math.radians(a)) * q, math.cos(math.radians(a)) * q))
    rings, tones = [], []
    seed = RNG.uniform(0, 40)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        q = grow(a) + 0.06 * noise.noise(V((i * 0.9, seed, 0)))
        rings.append([spot(a, q + d + t, u * hw) for u, d in cross] + [spot(a, q + d * 0.96, u * (hw - t)) for u, d in cross[::-1]])
        tones.append(_off(0.1))
    side = [1.05, 1.18, 1.12, 1.12, 1.18, 1.05, 1.3, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 1.3]
    x.loft(rings, mat, tones=tones, side=side, caps_tone=(1.2, 1.2))
    crown = hw * 0.46 + t
    if bead:
        path = [a0 + (a1 - a0) * i / n for i in range(n + 1)]
        x.loft([[spot(a, grow(a) + crown + g, u) for u, g in ((-0.42, -0.1), (-0.22, 0.26), (0.22, 0.26), (0.42, -0.1))] for a in path], mat, side=[1.2, 1.3, 1.2, 1.0], skip=(3,))
        for i in range(n * 2):
            a = a0 + (a1 - a0) * (i + 0.5) / (n * 2)
            u = hw * 0.36
            for s in (-1, 1):
                x.rivet(spot(a, grow(a) + crown - hw * 0.06, s * u), spot(a, 1, 0) - at + V((s * 0.16, 0, 0)), mat, RIVET, 1.3)
    if cheek:
        s = 1 if cheek == "+x" else -1
        arc = [spot(a0 + (a1 - a0) * i / n, grow(a0 + (a1 - a0) * i / n) + 0.1, 0) for i in range(n + 1)]
        mid = at + V((0, radius * 0.24, -radius * tail * 0.4))
        put = lambda e, k: [mid + (p - mid) * k + V((s * e, 0, 0)) for p in arc]
        x.loft([put(hw - 0.5, 1.0), put(hw, 1.0), put(hw + 0.5, 0.9), put(hw + 0.72, 0.55)], mat, tones=[0.9, 1.1, 1.15, 1.0])
        x.turned(mid + V((s * (hw + 0.6), radius * 0.12, 0)), (s, 0, 0), [(0, radius * 0.24), (0.35, radius * 0.22), (0.5, radius * 0.12)], m["iron"], 9, (False, True), tones=[0.8, 1.2, 1.1])
    if stay is not None:
        way = math.copysign(1, stay - at.x)
        for f in (0.28, 0.72):
            a = a0 + (a1 - a0) * f
            p = spot(a, grow(a) - 0.1, way * hw * 0.6)
            x.pipe([p, V((stay + way * 0.3, p.y - 0.4, p.z))], 0.36, m["frame"], 6, tones=[0.95, 0.95])
    return [x.done()]


def guard(name, m, at, radius, width, a0=12.0, a1=168.0, mat=None, stay=None, **k):
    """The open mudguard: a spat without cheeks."""
    return spat(name, m, at, radius, width, a0, a1, mat=mat, stay=stay, **k)


# --- flat work ------------------------------------------------------------------------------------------------------------------------------

def panel(name, m, frame, w=PITCH, h=8.0, kind="plain", mat=None, back=True, rivets=True, slit=1.1):
    """The standard panel: a heavy rounded rectangle with a rolled rim and the double line of rivets down its two sides. kind: "plain"; "vent" (thick
    slanted louvres); "slit" (a viewing slit under a cast brow); "hatch" (a door leaf with hinges and a hand wheel); "grating" (a plate full of
    holes behind bars); "open" (nothing)."""
    f, x, mat, t = frame, Mould(name), mat or m["paint"], PLATE
    if kind == "open":
        return []
    w, h, dirt = w - 0.12, h - 0.12, _off(0.08)
    if kind in ("plain", "slit", "hatch"):
        x.rect(f, w, h, [(0, 0), (t, 0)], mat, None, None, (back, True), tones=[0.9, 1.0], shade=dirt)
        _lip(x, f, w, h, t, mat, tone=1.22 * dirt)
        if rivets:
            n = max(2, round((h - 2 * min(w, h) * Mould.corner) / 1.7) + 1)
            run = h - 2 * min(w, h) * Mould.corner
            for i in range(n):
                v = -run / 2 + run * i / (n - 1)
                for s in (-1, 1):
                    x.rivet(f.p(s * (w / 2 - 1.0), v, t), f.out, mat)
                    if w > 5 and i < n - 1:
                        x.rivet(f.p(s * (w / 2 - 1.65), v + run / (n - 1) / 2, t), f.out, mat)
    if kind == "slit":
        _visor(x, m, f.moved(v=h * 0.12, w=t - 0.3), w * 0.56, slit, 1.9, m["iron"], False)
    elif kind == "hatch":
        lw, lh = w - 3.4, h - 2.2
        x.rect(f.moved(w=t), lw, lh, [(0, 0), (0.42, 0), (0.6, -0.22)], mat, None, None, tones=[0.7, 1.2, 1.0], shade=dirt * 0.97)
        for v in (-lh * 0.27, lh * 0.27):
            x.box(f, 2.0, 0.8, 0.34, m["iron"], 0.1, (False, True), z=t + 0.5, u=-lw / 2 + 0.2, v=v, tone=1.05)
            x.turned(f.p(-lw / 2 - 0.55, v - 0.7, t + 0.45), f.up, [(0, 0.42), (1.4, 0.42)], m["raw"], 6)
        c = f.p(lw * 0.16, 0, t + 0.6)
        x.turned(c, f.out, [(0, 0.5), (0.75, 0.3)], m["iron"], 7)
        path = [c + f.out * 0.8 + (f.across * math.cos(math.tau * i / 10) + f.up * math.sin(math.tau * i / 10)) * 1.25 for i in range(10)]
        rings = [[p + ((p - c - f.out * 0.8).normalized() * math.cos(a) + f.out * math.sin(a)) * 0.2 for a in (math.tau * j / 4 for j in range(4))] for p in path]
        x.loft(rings + [rings[0]], m["raw"], (False, False))
        for a in (0.4, 0.4 + math.pi / 2):
            d = (f.across * math.cos(a) + f.up * math.sin(a)) * 1.25
            x.bar(c + f.out * 0.8 - d, c + f.out * 0.8 + d, 0.26, 0.22, m["raw"], f.out, (False, False))
    elif kind in ("vent", "grating"):
        g = 0.95
        x.rect(f, w, h, [(0, 0), (t - 0.05, 0), (t + 0.22, -0.16), (t + 0.22, -g + 0.2), (t - 0.05, -g), (0.05, -g)], mat, None, None, (False, False), tones=[0.85, 1.1, 1.25, 1.2, 0.9, 0.6], shade=dirt)
        back_mat = m["hole"] if kind == "vent" else m["mesh"]
        x.new().face([f.p(u, v, 0.08 if kind == "vent" else 0.22) for u, v in rrect(w - 2 * g + 0.1, h - 2 * g + 0.1, min(w, h) * Mould.corner - g, 2)], back_mat, None, 0.8, f.out)
        if back:
            x.new().face([f.p(u, v, 0.0) for u, v in rrect(w - 0.4, h - 0.4)], m["iron"], None, 0.7, -f.out)
        if kind == "vent":
            n = max(3, round((h - 2 * g) / 1.45))
            for i in range(n):
                v = -h / 2 + g + (h - 2 * g) * (i + 0.5) / n
                hw = w / 2 - g + 0.15 - (0.5 if i in (0, n - 1) else 0)
                k = (h - 2 * g) / n * 0.62
                side = [(k * 0.8, 0.12), (-k * 0.7, t + 0.42), (-k * 0.7 - 0.1, t + 0.12), (k * 0.5, 0.0)]
                x.loft([[f.p(u, v + a, b) for a, b in side] for u in (-hw, hw)], mat, (True, True), side=[1.05, 1.35, 0.7, 0.6], shade=dirt * _off(0.08))
        else:
            for i in range(3):
                u = (w - 2 * g) * (-0.27 + 0.27 * i)
                x.bar(f.p(u, -h / 2 + g * 0.7, t * 0.8), f.p(u, h / 2 - g * 0.7, t * 0.8), 0.46, 0.4, mat, f.out, (False, False), tones=[1.1, 1.1])
    return [x.done()]


def wall(name, m, a, b, height, kinds="plain", out=None, size="S", mats=None):
    """A run of panels from a to b (its foot) at the standard pitch between rolled posts under a pipe rail; it faces out (default: to the right hand of
    someone walking from a to b). kinds: one kind, or a list taken in turn, None for an open bay."""
    a, b, s = V(a), V(b), _size(size)
    d, up = (b - a).normalized(), V((0, 1, 0))
    o = _dir(out) if out is not None else d.cross(up)
    n = max(1, round((b - a).length / PITCH))
    bay, kinds, mats, parts = (b - a).length / n, kinds if isinstance(kinds, (list, tuple)) else [kinds], mats or [None], []
    for i in range(n + 1):
        parts += beam(f"{name}_post{i}", m, a + d * bay * i, a + d * bay * i + up * (height - 0.4), s, o, (False, False))
    x = Mould(f"{name}_rail")
    x.pipe([a - d * 0.8 + up * height, b + d * 0.8 + up * height], 0.52, m["frame"], 8)
    parts.append(x.done())
    for i in range(n):
        if kinds[i % len(kinds)]:
            parts += panel(f"{name}{i}", m, Frame(a + d * bay * (i + 0.5) + up * (height - 0.7) / 2 - o * PLATE / 2, o), bay - s * 0.7, height - 0.8, kinds[i % len(kinds)], mats[i % len(mats)])
    return parts


def deck(name, m, x0, x1, z0, z1, y, mat=None, beams="S", skip=(), other=()):
    """A floor whose top is at y: heavy plates at the pitch, riveted down on beams of that size (None: no beams). skip, other: (column, row)."""
    mat, parts = mat or m["deck"], []
    nx, nz = max(1, round((x1 - x0) / PITCH)), max(1, round((z1 - z0) / PITCH))
    wx, wz, x = (x1 - x0) / nx, (z1 - z0) / nz, Mould(name)
    for i in range(nx):
        for k in range(nz):
            if (i, k) in skip:
                continue
            f = Frame((x0 + wx * (i + 0.5), y - PLATE + RNG.uniform(-0.03, 0.0), z0 + wz * (k + 0.5)), "+y")
            x.box(f, wx - 0.12, wz - 0.12, PLATE, m["other"] if (i, k) in other else mat, 0.1, (True, True), tone=_off(0.12))
            x.new().face([f.p(u * wx / 2, v * wz / 2, PLATE * 0.4) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], m["hole"], None, 0.7, (0, 1, 0))
            for sx in (-1, 1):
                for sz in (-1, 0, 1):
                    x.rivet(f.p(sx * (wx / 2 - 0.7), sz * (wz / 2 - 0.7), PLATE), (0, 1, 0), mat, RIVET * 0.9, 1.2)
    parts.append(x.done())
    if beams:
        s = _size(beams)
        for k in range(nz + 1):
            z = min(max(z0 + wz * k, z0 + s * 0.5), z1 - s * 0.5)
            parts += beam(f"{name}_beam{k}", m, (x0, y - PLATE - s / 2, z), (x1, y - PLATE - s / 2, z), s, ends=(False, False))
    return parts


def mark(name, m, frame, kind="bars", w=PITCH, h=8.0, mat=None, lift=PLATE + 0.07):
    """A worn painted mark on a panel of w by h at frame: "bars" (two across it), "bar" (one), "stripe" (one down it)."""
    x, f, mat = Mould(name), frame, mat or m["accent"]
    spans = {"bars": [(-0.42, 0.42, -0.13, -0.04), (-0.42, 0.42, 0.04, 0.13)], "bar": [(-0.42, 0.42, -0.07, 0.07)], "stripe": [(-0.09, 0.09, -0.44, 0.44)]}[kind]
    for u0, u1, v0, v1 in spans:
        n = 5
        for i in range(n):
            if RNG.random() < 0.12:
                continue
            a, b = ((u0 + (u1 - u0) * i / n) * w, (u0 + (u1 - u0) * (i + 1) / n) * w) if kind != "stripe" else (u0 * w, u1 * w)
            c, d = (v0 * h, v1 * h) if kind != "stripe" else ((v0 + (v1 - v0) * i / n) * h, (v0 + (v1 - v0) * (i + 1) / n) * h)
            j = lambda: RNG.uniform(-0.1, 0.1)
            x.new().face([f.p(a, c + j(), lift), f.p(b, c + j(), lift), f.p(b, d + j(), lift), f.p(a, d + j(), lift)], mat, None, _off(0.12), f.out)
    return [x.done()]


# --- people's places ------------------------------------------------------------------------------------------------------------------------

def rail(name, m, points, height=6.0, spacing=8.0, size=0.36):
    """Pipe stanchions with ball joints and two pipes through them along game points (their feet)."""
    x, pts, up = Mould(name), [V(p) for p in points], V((0, 1, 0))
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a).length / spacing))
        for i in range(n + (b == pts[-1])):
            p = a.lerp(b, i / n)
            x.turned(p, up, [(0, size * 2.4), (0.28, size * 2.4), (0.34, size * 1.1), (height, size)], m["frame"], 6, tones=[0.8, 1.1, 0.9, 1.0])
            for t in (0.52, 1.0):
                x.turned(p + up * (height * t - size * 1.5), up, [(0, size), (size * 0.8, size * 1.9), (size * 2.2, size * 1.9), (size * 3.0, size)], m["frame"], 6, tones=[0.9, 1.15, 1.15, 1.0])
        for t in (0.52, 1.0):
            x.pipe([a + up * height * t, a.lerp(b, 0.5) + up * (height * t - RNG.uniform(0, 0.25)), b + up * height * t], size * 0.9, m["frame"], 6, 1.0, 1, (False, False), tones=[1.05, 1.05])
    return [x.done()]
