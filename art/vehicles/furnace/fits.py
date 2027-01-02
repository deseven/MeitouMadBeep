"""What the Furnace's bed takes: benches, racks, the gun deck."""
import math

from mathutils import noise
from mathutils.bvhtree import BVHTree

from kits import dieselkit as wk
from kits.dieselkit import RNG, _off, beam, drum, Frame, Mould
from vehicles.furnace.form import BED_BACK, BED_TOP, GUNS, PIVOT, ROWS, TUB_R, TUB_X, V, apart, lump


def benches(m, grey):
    """Benches for six, facing each other: a boiler shell sawn in half lengthways, a half a side behind the backs, its rim dipping between the rows, where
    one climbs in; along it a locker with a pad a rider."""
    x, black, z0, z1, n = Mould("shells"), m["paint"], -5.8, -29.2, 32
    out = lambda y: 11.45 * math.sqrt(1 - ((y - 11.5) / 14) ** 2)
    zs = [z0 + (z1 - z0) * i / n for i in range(n + 1)]
    rim = lambda z: 12.7 + 2.3 * math.sin(math.pi / 2 * max(-1.0, min(1.0, 1.35 * math.cos(math.tau * (z - ROWS[0]) / (ROWS[0] - ROWS[1])) + 0.25)))
    for s in (-1, 1):
        x.new()
        q, rows = 1 / black["tile"], []
        for z in zs:
            row = []
            for k in range(8):
                y = BED_TOP + 0.05 + (rim(z) - BED_TOP - 0.05) * k / 7
                dent = 0.12 * noise.noise(V((y / 5, z / 5, s * 4.0)))
                row.append((V((s * (out(y) + dent), y, z)), (z * q, y * q)))
            rows.append(row)
        for ra, rb in zip(rows, rows[1:]):
            for k in range(7):
                c = (ra[k], ra[k + 1], rb[k + 1], rb[k])
                x.face([a for a, _ in c], black, [uv for _, uv in c], [wk._wear(a, V((s, 0, 0))) for a, _ in c], (s, 0, 0))
                x.face([a - V((s * 0.45, 0, 0)) for a, _ in c], black, [uv for _, uv in c], 0.85, (-s, 0, 0))
        edge = [V((s * (out(rim(z)) - 0.2), rim(z), z)) for z in zs]
        low = [V((s * (out(BED_TOP + 0.3) - 0.2), BED_TOP + 0.3, z)) for z in (z0, z1)]
        x.pipe([low[0]] + edge + [low[1]], 0.42, m["frame"], 7, 0.5, 1, tones=[1.1, 1.1])
        for z in (-13.0, -21.0):                    # the straps over its seams
            strap = lambda y: [V((s * (out(y) + e), y, z + d)) for d, e in ((-0.9, 0.0), (-0.8, 0.22), (0.8, 0.22), (0.9, 0.0))]
            x.loft([strap(y) for y in (BED_TOP + 0.2, 7.0, 9.0, rim(z) - 0.2)], black, side=[1.2, 1.1, 1.2, 0.7])
            for y in (5.9, 7.1, 8.3, 9.5):
                for d in (-0.45, 0.45):
                    x.rivet((s * (out(y) + 0.22), y + d * 0.4, z + d), (s, 0, 0), black, tone=1.3)
        # The locker, its doors on the aisle.
        zc, long = (z0 + z1) / 2, z0 - z1 - 1.0
        x.rect(Frame((s * 7.4, BED_TOP + 0.02, zc), "+y", "+z"), 4.6, long, [(0, 0), (3.1, 0), (3.25, -0.12)], black, 0.3, 1, tones=[0.8, 1.05, 1.0])
        x.box(Frame((s * 7.3, BED_TOP + 3.25, zc), "+y", "+z"), 5.2, long + 0.3, 0.38, m["iron"], 0.1, tone=1.05)
        for i, z in enumerate(ROWS):
            d = Frame((s * 5.1, BED_TOP + 1.65, z), (-s, 0, 0))
            x.rect(d, 5.8, 2.3, [(0, 0), (0.22, 0), (0.32, -0.12)], grey, 0.5, 1, tones=[0.7, 1.1 * _off(0.08), 1.0])
            x.bar(d.p(-0.8, 0.45, 0.5), d.p(0.8, 0.45, 0.5), 0.28, 0.3, m["raw"], d.out)
            # The pads: seat and back, no two alike.
            tone = _off(0.12)
            x.rect(Frame((s * 7.25, BED_TOP + 3.6, z + RNG.uniform(-0.1, 0.1)), "+y", "+z"), 4.9, 5.2 * _off(0.03), [(0, -0.1), (0.35, 0), (0.72, -0.2), (0.9, -0.8)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.2, 1.25], shade=tone)
            lean = math.radians(5)
            b = Frame((s * 9.57, BED_TOP + 7.7, z), (-s * math.cos(lean), math.sin(lean), 0), (s * math.sin(lean), math.cos(lean), 0))
            x.rect(b, 5.3, 5.9, [(-1.3, 0), (-0.75, 0), (-0.7, -0.1)], m["iron"], 0.8, 1, (True, True), tones=[0.8, 1.15, 1.0])
            x.rect(b, 4.8, 5.4, [(-0.75, 0), (-0.3, 0), (0.0, -0.4)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.15], shade=tone * _off(0.06))
    return [x.done()]


def sack(x, mat, tone, at, size, turn=0.0, seed=0.0, tie=None):
    """A full sack lying at at (the middle of its underside), size (across, high, long), turned about the vertical, squeezed flat at its ends; tone: how
    sooty it is; tie: the material of the cord round its neck."""
    at, (w, h, l) = V(at), size
    c, s, rings, tones = math.cos(turn), math.sin(turn), [], []
    for t, kw, kh in ((-0.52, 0.5, 0.10), (-0.47, 0.86, 0.34), (-0.34, 0.99, 0.80), (-0.1, 1.0, 1.0), (0.14, 0.98, 0.97), (0.34, 0.90, 0.76), (0.44, 0.50, 0.42), (0.47, 0.34, 0.30), (0.54, 0.46, 0.34)):
        ring = []
        for i in range(12):
            a = math.tau * (i + 0.5) / 12
            u = math.copysign(abs(math.cos(a)) ** 0.72, math.cos(a)) * w / 2 * kw
            v = (math.copysign(abs(math.sin(a)) ** 0.8, math.sin(a)) * kh + 1 - (1 - kh) * 0.45) * h / 2
            p = V((u, max(0.0, v), t * l))
            k = 1 + 0.16 * noise.noise(V((p.x * 0.5 + seed, p.y * 0.8, p.z * 0.5 + seed * 1.7)))
            p = V((p.x * k, p.y * k, p.z))
            ring.append(at + V((p.x * c + p.z * s, p.y, -p.x * s + p.z * c)))
        rings.append(ring)
        tones.append(0.8 if kh < 0.5 else 1.0 * _off(0.06))
    x.loft(rings, mat, tones=tones, shade=tone, side=[1.0, 1.08, 1.15, 1.15, 1.08, 1.0, 0.85, 0.7, 0.65, 0.65, 0.7, 0.85])
    if tie:
        ring = lambda r, d: [q + (q - sum(rings[7], V((0, 0, 0))) / 12).normalized() * r + V((s, 0, c)) * d for q in rings[7]]
        x.loft([ring(-0.05, -0.2), ring(0.16, -0.16), ring(0.16, 0.16), ring(-0.05, 0.2)], tie, (False, False), tones=[0.8, 1.2, 1.2, 0.8])


def case(x, wood, lo, hi, iron, tone=1.0):
    """A wooden case: planks between battens, iron round two edges."""
    lo, hi = V(lo), V(hi)
    c, d = (lo + hi) / 2, hi - lo
    n = max(2, round(d.y / 2.4))
    for i in range(n):                              # planks round it, the lid's last
        y, h = lo.y + d.y * i / n, d.y / n - 0.08
        x.box(Frame((c.x, y, c.z), "+y", "+z"), d.x - 0.5, d.z - 0.5, h, wood, 0.08, tone=tone * _off(0.14))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x.box(Frame((c.x + sx * (d.x / 2 - 0.45), lo.y, c.z + sz * (d.z / 2 - 0.45)), "+y", "+z"), 0.9, 0.9, d.y + 0.02, wood, 0.08, tone=tone * _off(0.1) * 1.1)
    for sx in (-1, 1):
        x.box(Frame((c.x + sx * d.x * 0.27, hi.y - 0.02, c.z), "+y", "+z"), 1.3, d.z - 0.1, 0.35, wood, 0.08, tone=tone * _off(0.1) * 1.15)
    for sz in (-1, 1):
        x.box(Frame((c.x, lo.y + d.y * 0.8, c.z + sz * (d.z / 2 - 0.28)), (0, 0, sz)), d.x - 1.7, 0.7, 0.2, iron, 0.06)


def racks(m, grey, tank, coal):
    """Cargo between plate sides: stakes in the bed, a boiler plate or three bars between two of them, a tailboard; drums and cases in front, coal in sacks
    behind, lashed down."""
    x, black, side = Mould("sides"), m["paint"], 11.62
    parts, posts = [], (-5.9, -13.6, -21.4, -29.3)
    for s in (-1, 1):
        for z in posts:
            parts += beam(f"stake{s}{z}", m, (s * 10.72, BED_TOP, z), (s * 10.72, 13.4, z), 1.15, (0, 0, 1), (False, False))
            x.box(Frame((s * 10.72, 13.3, z), "+y", "+z"), 1.5, 1.5, 0.4, m["frame"], 0.12, tone=1.2)
        out = "+x" if s > 0 else "-x"
        for i, kind in enumerate(("grey", "black", "bars") if s > 0 else ("bars", "black", "grey")):
            za, zb = posts[i], posts[i + 1]
            zc, w = (za + zb) / 2, za - zb - 0.35
            if kind == "bars":
                for y in (6.6, 9.4, 12.2):
                    x.pipe([(s * 11.5, y, za + 0.7), (s * 11.5, y - 0.15, zc), (s * 11.5, y, zb - 0.7)], 0.36, m["raw"], 6, 1.0, 1)
                continue
            h, mat, turn = (8.6, black, 0.012) if kind == "black" else (7.3, grey, -0.02)
            f = Frame((s * (side - 0.35), 4.95 + h / 2, zc), out, (0, math.cos(turn), math.sin(turn)))
            x.rect(f, w, h, [(0, 0), (0.42, 0), (0.55, -0.14)], mat, 0.9, 2, (True, True), tones=[0.85, 1.1, 1.0])
            wk._lip(x, f, w, h, 0.45, mat, 0.6, 0.28, 1.25)
            for u in (-w / 2 + 1.0, w / 2 - 1.0):
                for k in range(5):
                    x.rivet(f.p(u, (k - 2) * h / 5.6, 0.55), f.out, mat, tone=1.3)
    # The tailboard, hinged at the bed.
    t = Frame((0, 7.1, BED_BACK - 0.1), "-z", (0, 1, -0.05))
    x.rect(t, 20.6, 5.0, [(-0.25, 0), (0.25, 0), (0.4, -0.15)], black, 0.9, 2, (True, True), tones=[0.85, 1.1, 1.0])
    wk._lip(x, t, 20.6, 5.0, 0.3, black, 0.6, 0.28, 1.25)
    for u in (-7.0, 7.0):
        x.bar(t.p(u, -2.4, 0.55), t.p(u, 1.6, 0.55), 1.1, 0.4, m["iron"], t.out)
        x.turned(t.p(u - 0.9, -2.45, 0.5), "+x", [(0, 0.45), (1.8, 0.45)], m["raw"], 7)
    parts.append(x.done())
    # The load.
    for i, (px, pz, mat) in enumerate(((7.3, -8.6, black), (1.1, -8.3, tank), (7.0, -15.0, tank))):
        parts += drum(f"drum{i}", m, (px, BED_TOP + 4.45, pz), "+y", 2.85, 8.7, False, mat)
    x, wood, y0 = Mould("load"), m["wood"], BED_TOP + 0.02
    case(x, wood, (-10.0, y0, -13.0), (-2.6, y0 + 6.6, -5.4), m["iron"], 0.95)
    case(x, wood, (-8.8, y0 + 6.95, -11.4), (-3.2, y0 + 10.6, -6.4), m["iron"], 1.1)
    case(x, wood, (-10.0, y0, -29.5), (-2.4, y0 + 4.4, -22.3), m["iron"], 0.88)
    lay = [(-7.5, 0.0, -17.6, 0.06), (-2.5, 0.0, -17.5, -0.05), (2.3, 0.0, -17.3, 0.04), (0.6, 0.0, -25.6, 0.05), (5.6, 0.0, -26.0, -0.06),
           (-5.6, 2.55, -17.4, -0.10), (-0.4, 2.55, -17.7, 0.12), (3.2, 2.55, -25.3, 1.50), (-6.0, 4.65, -25.8, 1.62), (-3.2, 5.0, -17.4, 1.45)]
    for i, (px, dy, pz, turn) in enumerate(lay):
        sack(x, m["canvas"], 0.6 * _off(0.08), (px, y0 + dy, pz), (5.0 * _off(0.05), 2.9 * _off(0.06), 8.2 * _off(0.03)), turn, i * 2.3, m["rope"])
    # One stands open, its coal showing.
    c = V((8.1, y0, -20.4))
    ring = lambda y, r: [c + V((math.cos(a) * r * (1 + 0.07 * math.sin(3 * a + y)), y, math.sin(a) * r * (1 - 0.06 * math.cos(2 * a + y)))) for a in (math.tau * i / 14 for i in range(14))]
    x.loft([ring(0.0, 1.5), ring(0.4, 1.85), ring(2.6, 1.98), ring(4.9, 1.75), ring(5.35, 1.95), ring(5.7, 2.0), ring(5.75, 1.8), ring(5.2, 1.55)], m["canvas"], shade=0.58, tones=[0.7, 0.9, 1.05, 1.0, 0.95, 1.2, 1.15, 0.6], caps_mat=(None, coal))
    with apart(23, 32):
        for i in range(20):
            a, r = math.tau * 0.382 * i, 1.15 * math.sqrt((i + 0.5) / 20)
            lump(x, coal, c + V((math.cos(a) * r, 5.3 + 0.4 * (1 - r / 1.15), math.sin(a) * r)), RNG.uniform(0.25, 0.44))
    parts.append(x.done())
    x, trees = Mould("ropes"), [under(ob) for ob in parts]
    for a, b in (((-12.45, 5.3, -8.2), (12.45, 5.3, -8.2)), ((-12.45, 5.3, -15.0), (12.45, 5.3, -18.0)), ((-12.45, 5.3, -21.8), (12.45, 5.3, -27.4))):
        lashing(x, trees, V(a), V(b), m["rope"])
    parts.append(x.done())
    return parts


def under(ob):
    """The surface of a part, for what is laid over it."""
    return BVHTree.FromPolygons([V((-v.co.x, v.co.z, v.co.y)) for v in ob.data.vertices], [tuple(p.vertices) for p in ob.data.polygons])


def lashing(x, trees, a, b, mat, r=0.2):
    """A rope from a to b, taut over whatever stands between them."""
    n, line = 60, [(0.0, a.y)]
    for i in range(1, n):
        p = a.lerp(b, i / n)
        tops = [hit[0].y for hit in (t.ray_cast(V((p.x, 60, p.z)), V((0, -1, 0))) for t in trees) if hit[0]]
        if tops:
            line.append((i / n, max(tops) + r * 0.7))
    hull = []
    for q in line + [(1.0, b.y)]:
        while len(hull) > 1 and (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0]) <= (q[1] - hull[-2][1]) * (hull[-1][0] - hull[-2][0]):
            hull.pop()
        hull.append(q)
    x.pipe([V((a.lerp(b, t).x, y, a.lerp(b, t).z)) for t, y in hull], r, mat, 6, 0.4, 1)


def gun_deck(m, grey):
    """Two gunners' tubs, each a ring cut from a boiler and stood on end, open towards the middle: in each a pedestal for the gun and the gunner's stool
    before it. The right one stands ahead of the left one, to keep the guns apart. Lockers in the corners between them."""
    x, black, iron = Mould("tubs"), m["paint"], m["iron"]
    for s, z in ((-1, GUNS[0]), (1, GUNS[1])):
        c, R, top = V((s * TUB_X, 0, z)), TUB_R, BED_TOP + 5.7
        at = lambda a, r, y: c + V((s * math.cos(a) * r, y, math.sin(a) * r))       # angle 0 outboard
        # The ring's plate: from one side of its door to the other, lower towards it.
        turns = [math.radians(-138 + 276 * i / 36) for i in range(37)]
        rim = lambda a: top - 1.5 * max(0.0, (abs(math.degrees(a)) - 95) / 43) ** 1.5
        rings = []
        for a in turns:
            y1 = rim(a)
            rings.append([at(a, r, y) for r, y in ((R, BED_TOP + 0.05), (R + 0.02, BED_TOP + 2.8), (R, y1), (R - 0.5, y1), (R - 0.5, BED_TOP + 0.05))])
        x.loft(rings, black, side=[1.0, 1.05, 1.2, 0.8, 0.7], caps_tone=(1.2, 1.2))
        x.pipe([at(turns[0], R - 0.25, BED_TOP + 0.2)] + [at(a, R - 0.25, rim(a)) for a in turns] + [at(turns[-1], R - 0.25, BED_TOP + 0.2)], 0.42, m["frame"], 7, 0.5, 1, tones=[1.1, 1.1])
        for y in (BED_TOP + 0.95, BED_TOP + 4.6):                                    # its rivets, two belts
            for i in range(24):
                a = math.radians(-126 + 252 * i / 23)
                if y < rim(a) - 0.7:
                    x.rivet(at(a, R, y), at(a, 1, 0) - c, black, tone=1.3)
        x.loft([[at(a, r, y) for r, y in ((R - 0.1, BED_TOP + 0.03), (R + 0.65, BED_TOP + 0.03), (R + 0.65, BED_TOP + 0.28), (R + 0.1, BED_TOP + 0.5))] for a in turns[1:-1]], m["frame"], side=[0.7, 1.0, 1.25, 1.1])
        # The pedestal, its top 8.3 over the floor.
        p = c + V((-s * PIVOT, 0, 0))
        x.turned(p + V((0, BED_TOP, 0)), "+y", [(0.0, 1.9), (0.35, 1.9), (0.6, 1.5), (1.5, 0.95), (6.9, 0.82), (7.4, 1.15), (7.8, 1.75), (8.2, 1.8), (8.3, 1.7)], iron, 14, tones=[0.8, 1.15, 1.1, 0.95, 1.05, 1.1, 1.2, 1.15, 1.0])
        for i in range(6):
            a = math.tau * (i + 0.5) / 6
            x.bolt(p + V((math.cos(a) * 1.55, BED_TOP + 0.4, math.sin(a) * 1.55)), "+y", m["raw"], 0.3, 0.3)
        x.turned(p + V((0, BED_TOP + 4.6, 0)), "+y", [(0, 0.9), (0.05, 1.12), (0.7, 1.12), (0.75, 0.9)], m["raw"], 12, (False, False), tones=[0.8, 1.2, 1.2, 0.8])
        # The stool on an arm of the pedestal: the gunner's hips 2.5 ahead of it.
        q = p + V((s * 2.65, 0, 0))
        x.bar(p + V((s * 0.6, BED_TOP + 3.5, 0)), q + V((s * 0.6, BED_TOP + 3.5, 0)), 0.9, 1.0, m["frame"])
        x.turned(q + V((0, BED_TOP + 3.0, 0)), "+y", [(0, 0.55), (0.9, 0.55), (0.95, 1.2), (1.15, 1.45)], m["frame"], 10, tones=[0.9, 1.0, 1.1, 1.1])
        x.turned(q + V((0, BED_TOP + 4.1, 0)), "+y", [(0, 1.45), (0.2, 1.62), (0.45, 1.62), (0.66, 1.4)], m["leather"], 14, tones=[0.8, 1.1, 1.2, 1.15])
        # A plate for the gunner's feet.
        x.rect(Frame(p + V((s * 6.6, BED_TOP - 0.02, 0)), "+y", "+z"), 4.4, 7.6, [(0, 0), (0.1, 0), (0.14, -0.06)], grey, 0.6, 1, tones=[0.8, 1.1, 1.0])
    # The lockers: a long one on the left before the tub, a low one on the right behind the other.
    for i, (lo, hi) in enumerate((((1.6, BED_TOP, -14.2), (10.6, BED_TOP + 5.2, -8.9)), ((-10.6, BED_TOP, -29.6), (-2.6, BED_TOP + 3.9, -25.0)))):
        lo, hi = V(lo), V(hi)
        mid, w, d, h = (lo + hi) / 2, hi.x - lo.x, hi.z - lo.z, hi.y - lo.y
        f = Frame((mid.x, lo.y, mid.z), "+y", "+z")
        mat = grey if i else black
        x.rect(f, w, d, [(0, 0), (h - 1.1, 0), (h - 1.05, 0.22), (h - 0.55, 0.22), (h - 0.1, -0.35), (h, -1.0)], mat, 0.8, 2, tones=[0.8, 1.0, 1.2, 1.25, 1.1, 1.0])
        way = -1 if i == 0 else 1
        g = Frame((mid.x, lo.y + h - 1.6, hi.z if way > 0 else lo.z), (0, 0, way))
        for u in (-w * 0.28, w * 0.28):
            x.box(g, 0.9, 1.7, 0.4, iron, 0.1, u=u, v=0.3)
        for u in (-w / 2 + 1.0, w / 2 - 1.0):
            for v in (0.0, -1.1, -2.2):
                if h - 1.6 + v > 0.4:
                    x.rivet(g.p(u, v, 0.0), g.out, mat, tone=1.3)
    return [x.done()]
