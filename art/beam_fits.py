"""What is fitted to the Beam, all of it in the vehicle's space (build_beam.py exports it): the gun places under the arms with the guards the armour puts
round their gunners, the cargo in its nets, and the three stages of armour.

A gun place hangs by two forged brackets on the pins of a pair of lugs and is tied to the leg beside it. The one modelled is the front left; its mirror
image is the front right, and half a turn about the frames' middle makes the rear ones of the two (Beam.cs).
"""
import math

from mathutils import Vector

from dieselkit import *  # noqa: F403
from dieselkit import _off
from beam_frame import *  # noqa: F403

V = Vector

# --- the gun places -----------------------------------------------------------------------------------------------------------------------------

GUN = V((40.0, -0.7, 20.8))             # the gun's foot (Beam.cs's BeamGun)
GUNNER = V((28.0, -8.3, 20.8))          # the gunner's feet, far enough behind the gun that the longest one's grips pass before the chest
STAND = (24.4, 43.0, 15.4, 26.2)        # its floor: x and z


def forged(x, at, path, wide, mat, web=0.32, thick=0.5, tones=None):
    """An I-section swept through path [(z, y, depth)] in the plane x = at."""
    rings = []
    for i, (z, y, deep) in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        d = V((0, b[1] - a[1], b[0] - a[0])).normalized()
        n, h, w = V((0, d.z, -d.y)), deep / 2, wide / 2
        shape = [(-w, -h), (w, -h), (w, thick - h), (web, thick - h + 0.15), (web, h - thick - 0.15), (w, h - thick), (w, h), (-w, h), (-w, h - thick),
                 (-web, h - thick - 0.15), (-web, thick - h + 0.15), (-w, thick - h)]
        rings.append([V((at, y, z)) + V((u, 0, 0)) + n * v for u, v in shape])
    x.loft(rings, mat, side=[1.25, 1.35, 0.9, 0.8, 0.9, 1.35, 1.25, 1.35, 0.9, 0.8, 0.9, 1.35], tones=tones or [_off(0.08) for _ in rings])


def gun_place(m):
    """The front left gun place."""
    x = Mould("stand")
    x0, x1, z0, z1 = STAND
    floor, mz = GUNNER.y, (z0 + z1) / 2
    for lx in LUGS:
        foot, along, up = lug(lx, FRAMES[0] + 0.5)
        p = foot - up * PIN
        x.turned(p - along * 0.6, along, [(0, 1.15), (0.12, 1.4), (1.08, 1.4), (1.2, 1.15)], m["frame"], 10, tones=[1.1, 1.3, 1.3, 1.1])
        z = p.z
        forged(x, p.x, [(z, p.y - 0.7, 1.7), (z, -0.6, 2.2), (z + 0.1, -4.6, 2.7), (z + 1.0, -8.0, 3.2), (z + 3.4, -10.2, 3.3), (z + 7.2, -10.5, 3.0), (20.0, -10.1, 2.3), (z1 - 0.4, -9.75, 1.6)], 2.0, m["frame"])
    # The tie to the leg, clamped on its outer flange.
    leg = Frame((24.05, -9.6, FRAMES[0]), "+x")
    x.rect(leg, 4.4, 4.8, [(0, 0), (0.6, 0), (0.75, -0.15)], m["raw"], 0.5, 1, tones=[0.8, 1.1, 1.05])
    for u in (-1, 1):
        for v in (-1, 1):
            x.bolt(leg.p(u * 1.5, v * 1.7, 0.75), "+x", m["iron"], 0.5, tone=1.3)
    x.bar((24.6, -9.6, FRAMES[0] + 0.5), (lug(LUGS[1], 0)[0].x, -9.6, FRAMES[0] + 0.5), 1.5, 2.0, m["frame"], tones=[1.1, 1.1])
    # The floor in its kerb.
    f = Frame(((x0 + x1) / 2, floor - 0.6, mz), "+y", "+z")
    x.rect(f, x1 - x0, z1 - z0, [(0, -0.25), (0, 0), (1.05, 0), (1.05, -0.35), (0.6, -0.35)], m["raw"], 1.7, 2, tones=[0.7, 0.95, 1.1, 1.05, 0.7], caps_mat=(None, m["mesh"]))
    # The gunner's seat: a pan on a post, its back a plate bent round the gunner.
    g = GUNNER
    x.turned(g + V((-0.4, -0.05, 0)), "+y", [(0, 1.7), (0.4, 1.6), (0.7, 0.75), (3.3, 0.75), (3.5, 1.9)], m["raw"], 8, (False, False), tones=[0.8, 1.0, 0.85, 0.95, 1.1])
    pan = Frame(g + V((-0.35, 3.4, 0)), "+y", "+x")
    x.rect(pan, 6.0, 4.9, [(0, -0.4), (0.2, 0), (0.55, 0)], m["iron"], 1.3, 1, (True, False), tones=[0.8, 1.05, 1.2])
    x.rect(pan, 5.3, 4.3, [(0.5, 0), (0.95, 0), (1.15, -0.4)], m["leather"], 1.2, 1, tones=[0.8, 1.1, 1.2], caps_tone=(1, 1.15))
    bend = [(-1.0, 1.7), (-0.8, 0.55), (-0.3, 0.05), (0.3, 0.05), (0.8, 0.55), (1.0, 1.7)]
    back = lambda y, k, t: [V((g.x - 3.0 + d * k - t, g.y + y, g.z + u * 3.4 * k)) for u, d in bend]
    x.loft([back(y, k, 0.0) + back(y, k, 0.5)[::-1] for y, k in ((3.6, 0.9), (4.2, 1.0), (10.4, 1.0), (11.5, 0.9))], m["other"], tones=[0.85, 1.0, 1.1, 1.15], shade=0.85)
    x.rect(Frame(g + V((-2.95, 7.6, 0)), "+x"), 4.0, 4.6, [(0, 0), (0.35, 0), (0.55, -0.35)], m["leather"], 1.0, 1, tones=[0.8, 1.1, 1.2])
    # A rail to either side of the gunner, under the swing of the gun.
    for z in (z0 + 0.65, z1 - 0.65):
        x.pipe([(x0 + 1.0, floor, z), (x0 + 1.0, floor + 5.6, z), (x0 + 10.6, floor + 5.6, z), (x0 + 10.6, floor, z)], 0.38, m["raw"], 6, 1.5, 2, tones=[0.9, 1.1])
        x.pipe([(x0 + 5.8, floor, z), (x0 + 5.8, floor + 5.5, z)], 0.3, m["raw"], 5, caps=(False, False))
    # The gun's pedestal with the pin the gun turns on.
    x.turned((GUN.x, floor - 0.05, GUN.z), "+y", [(0, 2.7), (0.6, 2.7), (0.9, 1.6), (6.0, 1.15), (6.4, 2.0), (GUN.y - floor + 0.05, 2.0), (GUN.y - floor + 0.05, 0.72), (GUN.y - floor + 2.1, 0.68)], m["iron"], 10, (False, True),
             tones=[0.8, 1.15, 1.0, 1.1, 1.2, 1.35, 0.9, 1.3])
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        x.bolt((GUN.x + 2.1 * math.cos(a), floor + 0.5, GUN.z + 2.1 * math.sin(a)), "+y", m["raw"], 0.42)
    parts = [x.done()]
    parts += crate("rounds", m, (33.2, floor, z1 - 4.6), (36.8, floor + 3.2, z1 - 1.4), m["wood"])
    x = Mould("stirrup")
    x.pipe([(x0 + 0.5, floor - 0.5, mz - 2.6), (x0 - 0.2, floor - 4.6, mz - 2.6), (x0 - 0.2, floor - 4.6, mz + 2.6), (x0 + 0.5, floor - 0.5, mz + 2.6)], 0.42, m["raw"], 6, 1.0, 1, tones=[1.0, 1.0])
    parts.append(x.done())
    return parts


def bent_wall(x, m, path, foot, top, mat, thick=0.5, rim=0.35, closed=False, rows=(), step=2.6, tone=1.3):
    """A wall of plate standing along path [(x, z)], its outer side to the right of someone walking along it seen from below, from the height foot to
    top(x) with a rolled rim on its edge. rows: where rows of rivets run along it, over its foot (under its edge when negative)."""
    n = len(path)
    rings, line = [], []
    for i, p in enumerate(path):
        a, b = (path[i - 1], path[(i + 1) % n]) if closed else (path[max(0, i - 1)], path[min(n - 1, i + 1)])
        d0, d1 = (V(p) - V(a)), (V(b) - V(p))
        d = ((d0.normalized() if d0.length > 1e-6 else V((0, 0))) + (d1.normalized() if d1.length > 1e-6 else V((0, 0)))).normalized()
        out, y = V((d.y, 0, -d.x)), top(p[0])
        q = lambda o, h: V((p[0], h, p[1])) + out * o
        rings.append([q(0, foot), q(thick, foot), q(thick, y - 0.5), q(thick + rim, y - 0.35), q(thick + rim, y + 0.1), q(0, y + 0.1)])
        line.append((q(thick, 0), out, y))
    x.loft(rings + [rings[0]] if closed else rings, mat, (not closed, not closed), side=[0.9, 1.05, 1.3, 1.35, 1.3, 0.75], tones=[_off(0.06) for _ in rings] + ([1.0] if closed else []))
    for row in rows:
        rest = step / 2
        for (p, o, y), (q, o1, y1) in zip(line, line[1:] + line[:1] if closed else line[1:]):
            long = (q - p).length
            while rest < long:
                t = rest / long
                c = p.lerp(q, t)
                x.rivet((c.x, foot + row if row > 0 else y + (y1 - y) * t + row, c.z), o.lerp(o1, t), mat, 0.3, tone)
                rest += step
            rest -= long


def seam(x, m, at, out, height, mat, gap=2.3):
    """A strap up a seam from the point at, height long, riveted down both its edges."""
    f = Frame(V(at) + V((0, height / 2, 0)), out)
    x.box(f, 1.9, height, 0.32, mat, 0.1, (False, True), tone=1.1)
    n = max(2, round(height / gap))
    for k in range(n):
        for u in (-0.55, 0.55):
            x.rivet(f.p(u, height * ((k + 0.5) / n - 0.5), 0.32), out, mat, 0.26, 1.3)


def ear(high, low, a, b):
    """The height of a guard's edge along x: high up to a, low from b on, an S between."""
    def top(x):
        t = min(1.0, max(0.0, (x - a) / (b - a)))
        return high + (low - high) * t * t * (3 - 2 * t)
    return top


LOW = -1.7                               # as high as a guard may stand where the guns swing over it


def split(path, at):
    """The path with more points on its long straight stretches, where x is one of at."""
    out = [path[0]]
    for a, b in zip(path, path[1:]):
        cuts = sorted((c for c in at if min(a[0], b[0]) + 0.3 < c < max(a[0], b[0]) - 0.3), reverse=a[0] > b[0])
        out += [(c, a[1] + (b[1] - a[1]) * (c - a[0]) / (b[0] - a[0])) for c in cuts] + [b]
    return out


def gun_guard(m):
    """What armor plates put round a front left gunner: a piece of boiler shell cut slanting, up to the shoulders at the sides, shin-high before the gun."""
    x = Mould("guard")
    x0, x1, z0, z1 = STAND
    path = [(p.x, p.z) for p in smooth([(x0 + 0.4, 0, z0 - 0.7), (x1 + 0.9, 0, z0 - 0.7), (x1 + 0.9, 0, z1 + 0.7), (x0 + 0.4, 0, z1 + 0.7)], 6.4, 5)]
    path = split(path, (27.4, 28.6, 29.8, 31.0, 34.0))
    foot = GUNNER.y - 1.5
    top = ear(4.0, LOW, 27.4, 31.2)
    bent_wall(x, m, path, foot, top, m["paint"], rows=(0.9, -1.2))
    for z, s in ((z0 - 1.2, -1), (z1 + 1.2, 1)):
        seam(x, m, (34.0, foot + 0.2, z), (0, 0, s), LOW - foot - 0.8, m["raw"])
        for k in range(4):
            x.rivet((26.2, foot + 2.0 + 3.2 * k, z), (0, 0, s), m["paint"], 0.3, 1.3)
        x.bar((x0 + 1.4, GUNNER.y - 0.3, z - s * 0.8), (x0 + 1.4, GUNNER.y - 0.3, z - s * 0.2), 2.2, 1.0, m["iron"])
    return [x.done()]


def gun_box(m):
    """What heavy plating puts there: a box of thick plate with a roof, open only to the gun, slits in its sides and its hatch in the back."""
    x = Mould("box")
    x0, x1, z0, z1 = STAND
    a, b, foot, high = x0 - 0.6, x1 + 1.1, GUNNER.y - 1.7, 8.6
    path = [(p.x, p.z) for p in smooth([(28.0, 0, z0 - 1.0), (b, 0, z0 - 1.0), (b, 0, z1 + 1.0), (a, 0, z1 + 1.0), (a, 0, z0 - 1.0), (28.0, 0, z0 - 1.0)], [4.4, 4.4, 2.4, 2.4], 3)][:-1]
    path = split(path + [path[0]], (28.0, 28.9, 29.9, 30.9))[:-1]
    top = ear(high, LOW, 28.4, 31.0)
    bent_wall(x, m, path, foot, top, m["soot"], 0.8, 0.25, True, rows=(1.0, -1.3), tone=1.7)
    # The roof, its eaves over the walls.
    roof = lambda y, g: [V((u, y + (0.5 if abs(w) < 1 else 0.0) * 1.2, (z0 + z1) / 2 + w)) for u, w in ((a - 0.9 - g, -7.6 - g), (31.4 + g, -7.6 - g), (31.9 + g, 0), (31.4 + g, 7.6 + g), (a - 0.9 - g, 7.6 + g), (a - 0.9 - g, 0))]
    x.loft([roof(high - 0.1, 0), roof(high + 0.6, 0), roof(high + 0.8, -0.3)], m["raw"], tones=[0.7, 1.0, 1.1], caps_tone=(0.6, 1.05))
    for z, s in ((z0 - 1.8, -1), (z1 + 1.8, 1)):
        f = Frame((26.7, 4.9, z), (0, 0, s))
        x.rect(f, 3.4, 2.2, [(0, 0), (0.3, 0), (0.45, -0.15)], m["raw"], 0.6, 1, tones=[0.9, 1.2, 1.2])
        x.rect(f, 2.2, 0.8, [(0.4, 0), (0.5, 0)], m["hole"], 0.3, 1)
        seam(x, m, (34.0, foot + 0.2, z), (0, 0, s), LOW - foot - 0.8, m["raw"])
        for k in range(5):
            x.rivet((28.2, foot + 1.6 + 2.8 * k, z), (0, 0, s), m["soot"], 0.34, 1.7)
            x.rivet((24.7, foot + 1.6 + 2.8 * k, z), (0, 0, s), m["soot"], 0.34, 1.7)
    h = Frame((a - 0.8, -1.0, (z0 + z1) / 2), "-x")
    x.rect(h, 7.0, 13.0, [(0, 0), (0.4, 0), (0.6, -0.25)], m["paint"], 1.4, 2, tones=[0.8, 1.1, 1.0])
    for v in (-3.6, 3.6):
        x.bar(h.p(-4.0, v, 0.7), h.p(2.0, v, 0.7), 1.2, 0.5, m["iron"], (0, 1, 0), tones=[1.2, 1.1])
    x.bar(h.p(2.4, 1.2, 1.1), h.p(2.4, -1.8, 1.1), 0.5, 0.6, m["raw"], (1, 0, 0), tones=[1.2, 1.2])
    return [x.done()]


# --- the cargo ----------------------------------------------------------------------------------------------------------------------------------

LOAD = (29.2, 42.0, -11.0, 3.0)          # the pallet under the left arm: x and z


def rope(x, points, r, mat, sides=3, tone=1.0):
    """A straight-ended rope through points, not bent at its corners."""
    x.pipe(points, r, mat, sides, 0.0, 1, (False, False), tones=[tone, tone])


def cargo(m):
    """What hangs under the left arm, between the frames: a pallet on four slings hooked over the frames' lower flanges, crates, drums and sacks on it,
    and a net drawn tight over them."""
    x0, x1, z0, z1 = LOAD
    base = -10.9
    x = Mould("pallet")
    for z in (z0 + 1.4, (z0 + z1) / 2, z1 - 1.4):
        x.box(Frame(((x0 + x1) / 2, base - 1.2, z), "+y", "+z"), x1 - x0 - 0.6, 1.8, 1.3, m["wood"], 0.0, tone=0.8)
    for k in range(4):
        w = (x1 - x0) / 4
        x.box(Frame((x0 + w * (k + 0.5), base, (z0 + z1) / 2), "+y", "+z"), w - 0.25, z1 - z0 + _off(0.2) - 1.0, 0.7, m["wood"], 0.1, tone=_off(0.12))
    top = base + 0.7
    for (u, v, r, h, mat) in ((39.2, -7.9, 2.5, 7.2, m["raw"]), (39.4, -2.6, 2.4, 6.6, m["soot"])):
        x.turned((u, top, v), "+y", [(0, r - 0.2), (0.2, r), (h * 0.33, r), (h * 0.36, r + 0.22), (h * 0.39, r), (h * 0.66, r), (h * 0.69, r + 0.22), (h * 0.72, r), (h - 0.2, r), (h, r - 0.25)], mat, 10, (False, True),
                 tones=[0.7, 0.9, 1.0, 1.25, 1.0, 1.0, 1.25, 1.0, 1.15, 1.1], caps_tone=(1, 0.9))
    parts = crate("crate_big", m, (29.9, top, -10.4), (36.4, top + 7.4, -3.6), m["wood"]) + crate("crate_low", m, (30.2, top, -3.0), (36.2, top + 4.6, 2.4), m["paint"])
    for (cx, cy, cz, a, b, h, t) in ((33.1, top + 4.5, -0.4, 3.0, 2.3, 2.4, 0.95), (39.3, top + 6.4, -2.4, 2.2, 2.7, 2.0, 1.05), (37.9, top + 0.0, 1.3, 1.7, 1.5, 3.2, 0.9)):       # sacks
        x.loft([[V((cx + a * k * math.cos(q), cy + y, cz + b * k * math.sin(q))) for q in (math.tau * i / 8 for i in range(8))] for y, k in ((0, 0.72), (h * 0.3, 1.0), (h * 0.7, 0.95), (h, 0.55))], m["canvas"],
               tones=[0.7, 0.95, 1.05, 1.1], shade=t)
    # The net: round the load, drawn in over its top.
    cx, cz, w, l = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0 + 0.7, z1 - z0 + 0.7
    levels = [(base - 0.3, 0.0, 3.0), (-6.6, 0.1, 3.2), (-3.4, -0.5, 3.4), (-1.6, -2.4, 3.6), (-0.7, -4.6, 1.6)]
    count = 16
    around = []
    for y, g, r in levels:
        shape = [V((u, y, v)) for u, v in rrect(w + 2 * g, l + 2 * g, r, 3)]
        length = [0.0]
        for a, b in zip(shape, shape[1:] + shape[:1]):
            length.append(length[-1] + (b - a).length)
        ring = []
        for k in range(count):
            t = length[-1] * k / count
            i = next(j for j in range(len(shape)) if t <= length[j + 1] + 1e-9)
            ring.append(shape[i].lerp(shape[(i + 1) % len(shape)], (t - length[i]) / max(1e-9, length[i + 1] - length[i])) + V((cx, 0, cz)))
        around.append(ring)
    for j, ring in enumerate(around[1:], 1):
        rope(x, ring + [ring[0]], 0.2 if j < 4 else 0.3, m["rope"], 3, 1.1)
    for k in range(count):
        rope(x, [ring[k] for ring in around], 0.2, m["rope"], 3, 1.0)
    # The slings, each from a corner of the pallet to a jaw bolted over the edge of a frame's flange.
    for u, v, face in ((x0 + 0.9, z1 - 0.6, 1), (x1 - 0.9, z1 - 0.6, 1), (x0 + 0.9, z0 + 0.6, -1), (x1 - 0.9, z0 + 0.6, -1)):
        edge, y = FRAMES[0 if face > 0 else 1] - face * 2.3, under(u) - 0.9
        at = V((u, y, edge))
        x.box(Frame(at + V((0, -1.9, -face * 0.1)), "+y", "+z"), 1.9, 2.6, 1.9, m["iron"], 0.2, tone=1.1)
        x.box(Frame(at + V((0, -0.2, -face * 0.75)), "+y", "+z"), 1.9, 1.3, 1.8, m["iron"], 0.2, tone=1.1)       # down to the lower one's bevel: their sides are flush
        x.bolt(at + V((0, 1.6, -face * 0.75)), "+y", m["raw"], 0.5)
        ring = [at + V((0, -2.7 + 1.0 * math.sin(q), -face * 0.1 + 1.0 * math.cos(q))) for q in (math.tau * i / 8 for i in range(8))]
        rope(x, ring + [ring[0]], 0.26, m["raw"], 4, 1.2)
        rope(x, [at + V((0, -3.6, -face * 0.1)), V((u, base + 0.6, v)), V((u, base - 1.5, v))], 0.42, m["rope"], 5, 0.95)
    parts.append(x.done())
    return parts


# --- the armour ---------------------------------------------------------------------------------------------------------------------------------

HULL, COURSE = fk.Body(BODY), fk.Body(FORE)


def skin_ring(body, z0, z1, a0, a1, lift, inset=0.0, scale=1.0, r=1.6):
    """The outline of a plate bent with the boiler's skin between z0 and z1, a0 and a1 degrees: [(point, normal)], inset all round or shrunk to a share."""
    w = max(1.0, body.station((z0 + z1) / 2)[0])
    long, wide = z1 - z0, math.radians(a1 - a0) * w
    shape = []
    base = rrect(long, wide, r, 2)
    for (za, sa), (zb, sb) in zip(base, base[1:] + base[:1]):
        n = max(1, math.ceil(math.hypot(zb - za, sb - sa) / 4.2))
        shape += [(za + (zb - za) * k / n, sa + (sb - sa) * k / n) for k in range(n)]
    out = []
    for zz, ss in shape:
        z, a = (z0 + z1) / 2 + zz * scale * (1 - 2 * inset / long), (a0 + a1) / 2 + math.degrees(ss * scale * (1 - 2 * inset / wide) / w)
        out.append((V(body.at(z, a, lift)), V(body.normal(z, a))))
    return out


def skin_plate(x, body, z0, z1, a0, a1, lift, thick, mat, step=2.4, tone=1.0, r=1.6, rivet=1.3, size=0.3):
    """A plate bent with the boiler's skin, lift over it, riveted round its edge."""
    ring = lambda l, i, k=1.0: [p for p, _ in skin_ring(body, z0, z1, a0, a1, l, i, k, r)]
    x.loft([ring(lift, 0), ring(lift + thick - 0.15, 0), ring(lift + thick, 0.2), ring(lift + thick, 0.2, 0.62), ring(lift + thick, 0.2, 0.3)], mat, tones=[0.7, 1.15, 1.2, 1.0, 1.0], shade=tone, wrap=False, caps=(False, True), caps_tone=(0.7, 1.0))
    edge = skin_ring(body, z0, z1, a0, a1, lift + thick, 0.95, 1.0, r)
    rest = step / 2
    for (p, n), (q, n1) in zip(edge, edge[1:] + edge[:1]):
        long = (q - p).length
        while rest < long:
            x.rivet(p.lerp(q, rest / long), n.lerp(n1, rest / long), mat, size, rivet * tone)
            rest += step
        rest -= long


def flat_plate(x, m, f, w, h, thick, mat, r=1.6, step=2.6, tone=1.0, slots=(), rim=True, rivet=1.3, size=0.3, back=True):
    """A flat plate on a frame, its edge rolled up into a rim, riveted inside it. slots: [(across, up, width, height)], each a dark mouth in a cast frame."""
    x.rect(f, w, h, [(0, 0), (thick, 0), (thick + 0.25, -0.1), (thick + 0.25, -0.5), (thick, -0.6)] if rim else [(0, 0), (thick - 0.12, 0), (thick, -0.12)], mat, r, 2, (back, True),
           tones=[0.8, 1.1, 1.25, 1.2, 0.95] if rim else [0.8, 1.15, 1.2], shade=tone, caps_tone=(0.7, 1.0))
    edge = [f.p(u, v, thick) for u, v in rrect(w - 2.4, h - 2.4, max(0.3, r - 1.2), 2)]
    rest = step / 2
    for p, q in zip(edge, edge[1:] + edge[:1]):
        long = (q - p).length
        while rest < long:
            x.rivet(p.lerp(q, rest / long), f.out, mat, size, rivet * tone)
            rest += step
        rest -= long
    for u, v, a, b in slots:
        x.rect(f, a + 1.1, b + 1.1, [(thick - 0.05, 0), (thick + 0.35, -0.1), (thick + 0.05, -0.55)], m["raw"], min(a, b) * 0.5 + 0.4, 2, (False, True), tones=[0.9, 1.25, 0.9], u=u, v=v, caps_mat=(None, m["hole"]), caps_tone=(1, 0.7))


def offcut(x, f, shape, mat, thick=0.6, bolts=(), bolt=None, tone=1.0):
    """A piece as it came from the heap: a cut outline [(across, up)] on a frame, bolted on."""
    x.outline(f, shape, [(0, 0), (thick - 0.12, 0), (thick, -0.14)], mat, (True, True), tones=[0.75, 1.1, 1.2], shade=tone, caps_tone=(0.7, 1.0))
    for u, v in bolts:
        x.bolt(f.p(u, v, thick), f.out, bolt or mat, 0.5, tone=1.3)


def scrap(m):
    """Pieces of other machines over what is hit first: the visor's outer windows, the engines' flanks, a door, the fuel."""
    parts = []
    x = Mould("scrap_visor")
    # Before the outer windows, the sight left free under the brow; each on two bent straps.
    for s, mat, top, low, wide in ((1, m["other"], 5.3, -3.4, 10.2), (-1, m["raw"], 4.7, -1.4, 9.0)):
        rings = []
        for u, z, d in ((3.3, 38.6, 0.0), (3.3 + wide * 0.68, 38.4, 0.2), (3.3 + wide, 35.9, 1.2)):
            rings.append([V((s * u, low + d, z)), V((s * u, low + d, z + 0.6)), V((s * u, top - d * 0.6, z + 0.6)), V((s * u, top - d * 0.6, z))])
        x.loft(rings, mat, tones=[1.0, 1.1, 0.95], side=[0.8, 1.0, 1.25, 0.8], shade=0.85 if s > 0 else 1.0)
        for u in (4.6, 9.0):
            y = low + 1.0
            x.bar((s * u, y - 2.8, 35.4), (s * u, y - 0.6, 38.5), 1.2, 0.4, m["iron"], (0, 1, 0.4), tones=[1.0, 1.1])
            x.bolt((s * u, y + 0.4, 39.1), "+z", m["iron"], 0.5, tone=1.3)
    parts.append(x.done())
    x = Mould("scrap_cradles")
    front, rear = FRAMES[0] + 2.6, FRAMES[1] - 2.6
    def stand(cx, y, face, shape, mat, tone, bolts):
        f = Frame((cx, y, front if face > 0 else rear), (0, 0.06, face))
        offcut(x, f, shape, mat, 0.6, bolts, m["raw"], tone)
        for u in (shape[0][0] * 0.55, shape[1][0] * 0.55):       # hooked over the frame's edge
            x.bar(f.p(u, 17.0 - y, -0.2), (f.p(u, 0, 0).x, 17.0, f.at.z - face * 5.2), 1.1, 0.4, m["iron"], tones=[1.0, 1.1])
    stand(9.4, 18.6, 1, [(-5.4, -4.4), (5.2, -4.0), (5.6, 3.6), (3.4, 5.0), (-5.0, 4.4)], m["soot"], 1.5, ((-4.0, -2.8), (3.8, -2.6), (4.0, 2.6)))
    stand(19.8, 18.2, 1, [(-5.0, -3.4), (4.6, -3.0), (4.9, 4.6), (-3.2, 5.4), (-5.4, 3.0)], m["paint"], 1.1, ((-3.4, -1.8), (3.2, -1.8), (3.4, 3.2), (-3.2, 3.6)))
    stand(-14.2, 18.8, 1, [(-9.4, -4.0), (9.2, -4.4), (9.6, 2.0), (6.4, 4.9), (-9.0, 5.2)], m["accent"], 0.85, ((-7.6, -2.6), (7.6, -2.8), (5.8, 3.2), (-7.4, 3.8)))
    stand(16.4, 18.4, -1, [(-7.6, -4.0), (7.0, -3.6), (7.2, 4.4), (-5.6, 5.0), (-7.8, 2.6)], m["other"], 0.78, ((-5.8, -2.4), (5.4, -2.2), (5.6, 3.0), (-5.0, 3.4)))
    stand(-14.4, 18.7, -1, [(-6.4, -3.8), (6.2, -4.4), (6.6, 4.2), (-6.0, 4.8)], m["soot"], 1.5, ((-4.8, -2.6), (4.6, -2.8), (4.8, 2.8), (-4.6, 3.2)))
    parts.append(x.done())
    x = Mould("scrap_hull")
    skin_plate(x, HULL, 9.4, 17.2, 152, 214, 1.4, 0.6, m["raw"], 3.4, 0.95, 0.5, 1.2, 0.42)       # over the lower half of the pilot's door
    skin_plate(x, HULL, -30.2, -19.0, -26, 34, 1.1, 0.6, m["other"], 4.0, 0.78, 0.5, 1.2, 0.42)
    skin_plate(x, HULL, -29.0, -20.6, 142, 186, 1.1, 0.6, m["soot"], 3.6, 1.5, 0.5, 1.2, 0.42)
    parts.append(x.done())
    return parts


def hood(x, m, mat, thick=0.6, reach=7.4):
    """The hood over the visor: a piece of boiler shell cut slanting, bolted round the upper half of the end plate's flange."""
    sections = []
    for k in range(14):
        a = 2 + 176 * k / 13
        up = max(0.0, math.sin(math.radians(a)))
        far = END + 4.2 + reach * up ** 1.3
        at = lambda lift, z, a=a: V(COURSE.at(END, a, lift)) + V((0, 0, z - END))
        sections.append([at(2.0, END - 1.6), at(2.0 + thick, END - 1.6), at(2.0 + thick, far - 0.4), at(2.4 + thick, far - 0.3), at(2.4 + thick, far), at(2.0, far)])
        if k % 2 and 0 < k < 13:
            n = V(COURSE.normal(END, a))
            for z in (END - 0.5, END + 2.2):
                x.rivet(at(2.0 + thick, z), n, mat, 0.34, 1.35)
    x.loft(sections, mat, side=[0.8, 1.1, 1.3, 1.35, 1.3, 0.6], tones=[_off(0.06) for _ in sections])


def cone_hood(x, m, s, mat, grow=0.0, thick=0.5, straps=4):
    """A hood of plate over the cone on side s, open inboard where the shaft goes in."""
    c = V((s * HUB[0], 0, HUB[2]))
    prof = [(10.4, 20.9), (10.4, 22.3), (9.7, 23.4), (6.2, 28.4)]
    sections = []
    way = lambda a: V((-s * math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
    n = 15
    for k in range(n):
        d = way(36 + 288 * k / (n - 1))
        sections.append([c + d * (r + grow + thick) + V((0, y, 0)) for r, y in prof] + [c + d * (r + grow) + V((0, y, 0)) for r, y in prof[::-1]])
    x.loft(sections, mat, side=[1.1, 1.15, 1.0, 1.35, 0.6, 0.6, 0.6, 0.8], tones=[_off(0.06) for _ in sections])
    for k in range(straps):
        a = 36 + 288 * (k + 0.5) / straps
        d = way(a)
        p, q = c + d * (9.7 + grow + thick) + V((0, 23.4, 0)), c + d * (6.2 + grow + thick) + V((0, 28.4, 0))
        out = (d * 5.0 + V((0, 3.5, 0))).normalized()
        x.bar(p.lerp(q, 0.04) + out * 0.1, p.lerp(q, 0.97) + out * 0.1, 1.7, 0.5, m["raw"], out, tones=[1.0, 1.15], w1=1.2)
        for t in (0.18, 0.5, 0.82):
            x.rivet(p.lerp(q, t) + out * 0.35, out, m["raw"], 0.3, 1.3)


def plates(m):
    """Fitted boiler plate: the doors doubled, a hood over the visor, walls before the engines, hoods over the cones, louvres before the radiators."""
    parts = []
    x = Mould("plates_hull")
    hood(x, m, m["paint"])
    for z0, z1 in DOORS:
        for a0, a1 in ((-32, 34), (146, 212)):
            skin_plate(x, HULL, z0 + 0.4, z1 - 3.5, a0, a1, 1.45, 0.6, m["soot"], 2.4, 1.2)       # over the leaf's straps, clear of its lever
    for a0, a1 in ((-40, 44), (136, 220)):
        skin_plate(x, HULL, -30.4, -16.4, a0, a1, 1.1, 0.6, m["soot"], 2.6, 1.2, 2.4)
    parts.append(x.done())
    x = Mould("plates_engines")
    for s in (-1, 1):
        for face in (1, -1):
            a, b = (3.2, 25.0) if face > 0 else (7.9, 25.0)
            z = FRAMES[0] + 2.6 if face > 0 else FRAMES[1] - 2.6
            f = Frame((s * (a + b) / 2, 18.7, z), (0, 0, face))
            wide = b - a
            flat_plate(x, m, f, wide, 10.4, 0.6, m["soot"], 2.2, 2.6, 1.2, [(q * wide * 0.27, 1.5, wide * 0.15, 1.7) for q in (-1, 0, 1)])
            for q in (a + wide * 0.12, b - wide * 0.12):
                x.bar((s * q, 21.4, z - face * 0.1), (s * q, 16.9, z - face * 5.6), 0.9, 1.1, m["raw"], tones=[1.0, 1.1])
        cone_hood(x, m, s, m["paint"])
    parts.append(x.done())
    for s in (-1, 1):
        parts += panel(f"louvre{s}", m, Frame((s * 30.0, 11.1, FRAMES[0] + 4.0), "+z"), 12.4, 9.8, "vent", m["soot"])
    return parts


def heavy(m):
    """Closed: a shutter with two slits over the visor and a second end plate under it, jackets of thick plate round the boiler, high walls folded in over
    the engines (open above them), the frames' holes and the legs plated, a cap on the stern."""
    parts = []
    x = Mould("heavy_nose")
    hood(x, m, m["soot"], 1.0, 9.0)
    my = (SLIT[0] + SLIT[1]) / 2
    f = Frame((0, my - 0.4, 40.1), "+z")
    x.rect(f, 24.6, 7.6, [(0, 0), (1.1, 0), (1.4, -0.35)], m["raw"], 2.2, 2, (True, True), tones=[0.6, 0.95, 1.05])
    for s in (-1, 1):
        g = f.moved(s * 6.0, 0.5)
        x.rect(g, 7.2, 2.7, [(1.35, 0), (1.9, 0), (1.9, -0.75), (1.46, -0.8)], m["iron"], 0.9, 2, (False, True), tones=[0.9, 1.25, 1.2, 0.5], caps_mat=(None, m["hole"]), caps_tone=(1, 0.7))
        x.bar((s * 11.6, my - 0.4, 40.4), (s * 13.6, my - 0.4, 34.4), 1.3, 3.0, m["iron"], tones=[1.2, 1.0])
        for u, v in ((1.6, -2.7), (10.6, -2.7), (10.6, 2.4), (1.6, 2.4)):
            x.bolt(f.p(s * u, v, 1.38), "+z", m["raw"], 0.55, tone=1.25)
    mid = (Y0 + Y1) / 2
    def low(k, z, cut=0.0):      # what lies under the shutter of the end plate's outline, shrunk to its share k
        edge = [fk.superellipse(W * k, mid + (Y0 - mid) * k, mid + (Y1 - mid) * k, SQ, 176 + 188 * i / 16) for i in range(17)]
        return [V((u, min(v, 1.0 - cut), z)) for u, v in edge]
    x.loft([low(0.94, 35.4), low(0.94, 37.3), low(0.91, 37.9, 0.4)], m["soot"], tones=[0.7, 1.15, 1.3], shade=1.2, wrap=False, caps_tone=(0.7, 1.05))
    for i in range(9):
        u, v = fk.superellipse(W * 0.82, mid + (Y0 - mid) * 0.82, mid + (Y1 - mid) * 0.82, SQ, 200 + 140 * i / 8)
        x.bolt((u, v, 37.9), "+z", m["raw"], 0.62)
    parts.append(x.done())
    x = Mould("heavy_hull")
    for side in (0, 1):
        put = lambda z0, z1, a0, a1, lift, thick, mat, tone, r=2.0: skin_plate(x, HULL, z0, z1, *((a0, a1) if side == 0 else (180 - a1, 180 - a0)), lift, thick, mat, 2.8, tone, r, 1.3, 0.36)
        for z0, z1 in DOORS:
            put(z0 - 0.1, z1 + 0.1, -36, 40, 1.9, 1.0, m["paint"], 1.05)
            s, zc = 1 if side == 0 else -1, (z0 + z1) / 2       # its wheel
            a = angle_of(HULL, zc, 0.6, s)
            c, n = V(HULL.at(zc, a, 2.85)), V(HULL.normal(zc, a))
            x.turned(c, n, [(0, 1.1), (0.5, 0.9), (1.2, 0.5)], m["iron"], 8, tones=[0.9, 1.1, 1.2])
            x.turned(c + n * 1.0, n, [(0, 1.7), (0.35, 1.9), (0.7, 1.7), (0.35, 1.4), (0, 1.7)], m["raw"], 12, (False, False), tones=[1.0, 1.2, 1.3, 1.0, 1.0])
        put(22.4, 30.6, -44, 58, 1.3, 1.0, m["soot"], 1.2)
        put(-22.2, -14.2, -52, 62, 1.3, 1.0, m["soot"], 1.2)
        put(-30.8, -22.8, -50, 60, 1.3, 1.0, m["soot"], 1.2)
    # The cap on the stern.
    c = lambda k, z: [V((HULL.at(STERN, a, 0)[0] * k, -0.6 + (HULL.at(STERN, a, 0)[1] + 0.6) * k, z)) for a in range(0, 360, 20)]
    x.loft([c(0.93, -33.6), c(0.93, -35.4), c(0.86, -37.0), c(0.62, -38.4), c(0.3, -38.9)], m["soot"], tones=[0.7, 1.1, 1.25, 1.1, 1.05], shade=1.2, wrap=False, caps_tone=(1, 1.0))
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        x.bolt((12.6 * 0.82 * math.cos(a), -0.6 + 10.4 * 0.82 * math.sin(a), -37.25), "-z", m["raw"], 0.62)
    parts.append(x.done())
    x = Mould("heavy_engines")
    for s in (-1, 1):
        for face in (1, -1):
            z = FRAMES[0] + 4.3 if face > 0 else FRAMES[1] - 2.7
            for a, b in ((3.0, 19.4), (20.0, 36.4)):
                f = Frame((s * (a + b) / 2, 21.4, z), (0, 0, face))
                wide = b - a
                flat_plate(x, m, f, wide, 10.4, 0.9, m["soot"], 1.6, 2.7, 1.2, [(q * 3.6, 0.6, 1.5, 4.0) for q in (-1, 0, 1)], rivet=1.35, size=0.36)
                x.loft([[V((s * q, y, z + face * w)) for y, w in ((26.2, 0.9), (28.0, -2.2), (27.4, -2.5), (25.6, 0.0))] for q in (a + 0.8, b - 0.8)],
                       m["raw"], side=[1.2, 1.1, 0.6, 0.8])       # its top folded in over the engine
                for q in (a + 2.4, b - 2.4):
                    x.bar((s * q, 22.6, z - face * 0.1), (s * q, 17.0, FRAMES[0 if face > 0 else 1] + face * 0.4), 1.0, 1.3, m["raw"], tones=[1.0, 1.1])
        cone_hood(x, m, s, m["soot"], 0.3, 1.0, 6)
        # The frames' holes and the legs.
        for face, w, u, v, h in ((1, 8.2, 41.4, 12.9, 9.2), (-1, 8.2, 41.4, 12.9, 9.2), (-1, 11.0, 30.0, 11.0, 8.2), (1, 7.4, 19.0, 9.6, 9.6), (-1, 7.4, 19.0, 9.6, 9.6)):
            z = (FRAMES[0] + 1.3) if face > 0 else (FRAMES[1] - 1.3)
            flat_plate(x, m, Frame((s * u, v, z), (0, 0, face)), w, h, 0.9, m["paint"], 1.8, 3.4, 1.0, rim=False, rivet=1.3, size=0.42, back=False)
        for face in (1, -1):
            z = (FRAMES[0] + 0.9) if face > 0 else (FRAMES[1] - 0.9)
            flat_plate(x, m, Frame((s * 20.1, -4.2, z), (0, 0, face)), 5.0, 14.2, 1.1, m["paint"], 1.2, 3.4, 1.0, rim=False, rivet=1.3, size=0.42, back=False)
    parts.append(x.done())
    x = Mould("heavy_rudder")
    for s in (-1, 1):
        flat_plate(x, m, Frame((s * 0.6, 28.1, POST - 8.6), (s, 0, 0)), 11.6, 6.8, 0.7, m["soot"], 1.4, 2.6, 1.2, rim=False)
    parts.append(x.done())
    return parts
