"""The Dogfish's armour, drawn over the stock vessel. Scrap: plates from wherever, hung over the rails round the lookouts, before the helmsman's slit and on the
gate, stood along the decks, gaps between them. Plates: made for her: a second bulwark with ports round both decks, the lookouts' tubs closed up to a lid with a
slit, the gate's slits and doors shut, a breastwork round its roof. Both keep clear of what the decks carry and of the guns' swing.
"""
import math

from kits.bargekit import *  # noqa: F403
from vehicles.dogfish.yard import *  # noqa: F403

UP = V((0, 1, 0))


def riveted(x, f, w, h, thick, mat, inset=0.6, pitch=2.6, r=0.3):
    """Rivets round a loose plate's edge."""
    nu, nv = max(1, round((w - 2 * inset) / pitch)), max(1, round((h - 2 * inset) / pitch))
    at = {(round(-w / 2 + inset + (w - 2 * inset) * i / nu, 3), v) for i in range(nu + 1) for v in (inset, h - inset)}
    at |= {(u, round(inset + (h - 2 * inset) * i / nv, 3)) for i in range(1, nv) for u in (-w / 2 + inset, w / 2 - inset)}
    for u, v in sorted(at):
        x.rivet(f.p(u, v, thick), f.out, mat, r, 1.35)


def hooks(x, m, f, us, h, back, drop=1.6):
    """Flat hooks over a rail back units behind a plate that hangs from it, its rail's top at the plate's height h."""
    for u in us:
        for a, b in (((h - 2.4, 0.75), (h + 0.2, 0.75)), ((h + 0.35, 0.95), (h + 0.35, -back - 0.55)), ((h + 0.2, -back - 0.4), (h - drop, -back - 0.4))):
            x.bar(f.p(u, *a), f.p(u, *b), 0.85, 0.3, m["iron"], f.out if a[1] == b[1] else f.up, tones=[1.1, 1.25])


# --- scrap ------------------------------------------------------------------------------------------------------------------------------------

def odd(name, m, f, w, h, kind, tone=1.0):
    """One of the plates the yard had lying about: "hull" (a barge's), "door" (a painted leaf with its ribs), "rust" (a bare sheet), "ribbed" (a corrugated one)."""
    x, trim, t = Mould(name), m["trim"], 0.42
    if kind == "ribbed":
        n = max(4, round(w / 1.15))
        line = [(-w / 2 + w * i / n, 0.5 if i % 2 else 0.05) for i in range(n + 1)]
        for lift, way, k in ((0.0, 1, 1.0), (-0.12, -1, 0.7)):
            x.new()
            for (a, p), (b, q) in zip(line, line[1:]):
                for v0, v1 in ((0, h / 2), (h / 2, h)):
                    x.face([f.p(a, v0, p + lift), f.p(b, v0, q + lift), f.p(b, v1, q + lift), f.p(a, v1, p + lift)], m["patch"], None, tone * k * (1.12 if q > p else 0.92), f.out * way)
        for v in (h * 0.18, h * 0.82):
            x.bar(f.p(-w / 2, v, 0.62), f.p(w / 2, v, 0.62), 0.8, 0.25, m["iron"], f.out, tones=[1.1, 1.1])
        return [x.done()]
    mat = {"hull": m["hull"], "door": m["house"], "rust": m["patch"]}[kind]
    k = {"hull": (1.5, 1.72, 1.8), "door": 0.86, "rust": 1.0}[kind]
    k = tuple(q * tone for q in k) if isinstance(k, tuple) else k * tone
    slabbed(x, f, w, h, t, mat, trim, k, step=2.0 if kind == "door" else 4.0, inner=m["patch"])
    if kind == "door":
        for v in (h * 0.2, h * 0.8):
            x.bar(f.p(-w / 2 + 0.2, v, t + 0.1), f.p(w / 2 - 0.2, v, t + 0.1), 1.0, 0.4, trim, f.out, tones=[1.2, 1.2])
        x.pipe([f.p(w * 0.3, h * 0.45, t), f.p(w * 0.3, h * 0.45, t + 0.9), f.p(w * 0.3, h * 0.6, t + 0.9), f.p(w * 0.3, h * 0.6, t)], 0.2, m["iron"], 5, 0.4, 1)
    else:
        riveted(x, f, w, h, t, trim)
    return [rusted(x.done(), ("House",), 0.5, 4.0)]


def scrap(m, tub):
    parts = []
    x = Mould("scrap_hooks")
    # Round the lookouts, hung on their tubs' rails: three pieces each before the way they look.
    kinds = {(44.0, 1): ("hull", "door", "rust"), (44.0, -1): ("ribbed", "hull", "door"), (-26.0, 1): ("rust", "ribbed", "hull"), (-26.0, -1): ("door", "rust", "ribbed")}
    for z, yaw in TUBS:
        for s in (1, -1):
            c = V((s * (tub.plan.half(z) - 0.2), 0, z))
            for i, kind in enumerate(kinds[z, s]):
                a = math.radians(yaw + (-52, 0, 50)[i] + RNG.uniform(-3, 3)) * s
                d = V((math.sin(a), 0, math.cos(a)))
                w, low, top = RNG.uniform(5.6, 6.8), RNG.uniform(8.8, 10.4), 18.75 + RNG.uniform(0.0, 0.9)
                f = Frame(c + d * 7.45 + UP * low, d, UP + V((d.z, 0, -d.x)) * RNG.uniform(-0.06, 0.06))
                parts += odd(f"tub_{z:.0f}{s}{i}", m, f, w, top - low, kind, RNG.uniform(0.92, 1.1))
                hooks(x, m, f, (-w * 0.28, w * 0.28), 18.75 - low, 1.0)
    # Along the raised decks: stood in straps against the bulwark's outside, over its rim.
    for z0, z1, s, up, kind in ((61.5, 71.0, 1, 3.8, "rust"), (78.0, 86.5, 1, 4.4, "door"), (59.5, 67.5, -1, 4.2, "hull"), (74.0, 85.0, -1, 3.6, "ribbed"),
                                (-52.0, -42.5, 1, 4.1, "ribbed"), (-71.5, -61.0, 1, 3.7, "hull"), (-90.0, -81.0, 1, 4.3, "rust"), (-53.5, -44.5, -1, 3.8, "door"),
                                (-69.5, -61.5, -1, 4.4, "rust"), (-91.0, -80.0, -1, 3.9, "hull")):
        z = (z0 + z1) / 2
        p, n = tub.rail(z, s), wall(tub, z, 0.8, s)[1]
        n = V((n.x, 0, n.z)).normalized()
        f = Frame(p + n * 1.62 - UP * 3.1, n, UP + V((0, 0, RNG.uniform(-0.05, 0.05))))
        w, h = z1 - z0, up + 3.1
        parts += odd(f"side_{z:.0f}{s}", m, f, w, h, kind, RNG.uniform(0.92, 1.1))
        for u in (-w * 0.32, w * 0.32):                          # a strap down its back to the rim, a stay to the deck side
            x.bar(f.p(u, h - 0.8, -0.2), f.p(u, 2.6, -0.2), 1.0, 0.35, m["iron"], f.out, tones=[1.2, 1.0])
            x.bar(f.p(u, h - 1.2, -0.3), f.p(u, 2.95, -3.0), 0.6, 0.6, m["iron"], tones=[1.1, 1.0])
            x.bar(f.p(u, 3.2, 0.61), f.p(u, 0.3, 0.61), 1.0, 0.48, m["iron"], f.out, tones=[1.2, 1.0])
    # The gate: two plates off the roof's rim either side of what the helmsman looks out by, sheets on its walls and towers.
    zf = HOUSE_Z[1]
    for u, w, low, top, kind in ((-9.4, 5.6, 20.4, 28.3, "rust"), (1.7, 4.6, 21.0, 28.3, "door")):
        f = Frame((u, low, zf + 2.95), "+z", (0.02 if u < 0 else -0.03, 1, 0))
        parts += odd(f"slit{u:.0f}", m, f, w, top - low, kind)
        hooks(x, m, f, (-w * 0.3, w * 0.3), 28.3 - low, 1.5, 0.9)
    parts += odd("front", m, Frame((-5.6, 8.2, zf + 0.7), "+z", (0.03, 1, 0)), 11.0, 10.6, "ribbed", 1.0)
    parts += odd("front_low", m, Frame((-10.0, 7.6, zf + 1.35), "+z", (-0.05, 1, 0)), 4.6, 7.6, "hull", 1.05)
    parts += odd("stbd_wall", m, Frame((-HOUSE_X - 0.95, 19.6, 2.2), "-x", (0, 1, 0.05)), 7.4, 6.6, "rust", 0.95)
    parts += odd("back", m, Frame((1.1, 9.0, HOUSE_Z[0] - 0.55), "-z", (0.04, 1, 0)), 4.8, 9.6, "hull", 1.0)
    for s, kinds_ in ((1, ("door", "rust")), (-1, ("hull", "ribbed"))):
        for (y, h, w), kind in zip(((9.4, 8.4, 6.6), (20.8, 6.6, 5.0)), kinds_):
            k = V((0, 1, -(FOOT[1] - HEAD[1]) / (STEP - DECK)))
            q = lambda y: TOWER[1] + FOOT[1] + (HEAD[1] - FOOT[1]) * (y - DECK) / (STEP - DECK)
            parts += odd(f"tower{s}{y:.0f}", m, Frame((s * TOWER[0], y, q(y) + 0.75), V((0, -k.z, 1)), k + V((s * 0.04, 0, 0))), w, h, kind, 0.95)
    # On the roof: a leaf and a sheet tied to the rail where the canvas ends.
    for s, kind in ((1, "rust"), (-1, "door")):
        parts += odd(f"roof{s}", m, Frame((s * (HOUSE_X + 0.95), ROOF + 0.3, 2.2), (s, 0, 0), (0, 1, 0.04 * s)), 7.6, 6.0, kind)
    parts.append(x.done())
    return parts


# --- plates -----------------------------------------------------------------------------------------------------------------------------------

# The second bulwark's height over the rim, the length of its plates, their ports (width, from and to over the rim).
SECOND, SHEET, PORT = 4.7, 9.4, (3.7, 1.35, 3.25)


def edge(tub, side, end):
    """The rim's middle along one side of a raised deck, from its step at the waist round the corner to the gap at the bow (end 1) or the stern (-1):
    [(length from the start, point, the way out)]."""
    start, stop = (57.0 if end > 0 else -38.5), 6.4
    pts = [p for p in tub.plan.points([("left", start), ("front", stop), ("back", stop)]) if p[0] > stop - 0.05 and (p[1] - start) * end > -0.05]
    pts = pts if end > 0 else pts[::-1]
    out_, run = [], 0.0
    for i, (px, pz, nx, nz) in enumerate(pts):
        n = V((nx * side, 0, nz))
        p = V((px * side, tub.top(pz), pz)) + n * tub.lean
        run += (p - out_[-1][1]).length if out_ else 0.0
        out_.append((run, p, n))
    return out_


def along(line, l):
    """The point and the way out at a length along an edge."""
    for (a, p, n), (b, q, k) in zip(line, line[1:]):
        if l <= b + 1e-6:
            t = (l - a) / max(1e-6, b - a)
            return p.lerp(q, t), n.lerp(k, t).normalized()
    return line[-1][1], line[-1][2]


def bulwark(m, tub, side, end):
    """The second bulwark on the rim round one side of a raised deck: plates between knees, a port in each with its flap propped up, sloping down to the waist."""
    x, trim, iron = Mould("second"), m["trim"], m["iron"]
    line = edge(tub, side, end)
    long = line[-1][0]
    n = round(long / SHEET)
    step, thick = long / n, 0.42
    tall = lambda l: SECOND * (0.32 + 0.68 * smooth((l + 0.3) / 6.5)) * (0.45 + 0.55 * smooth((long - l + 0.6) / 6.0))
    at = lambda l, v, o: (lambda p, w: p + w * o + UP * v)(*along(line, l))
    for i in range(n):
        a, b = step * i + 0.12, step * (i + 1) - 0.12
        ported = 0 < i < n - 1
        mid = (a + b) / 2
        marks = [a, mid - PORT[0] / 2, mid + PORT[0] / 2, b] if ported else [a, a + (b - a) / 3, a + 2 * (b - a) / 3, b]
        t = RNG.uniform(0.92, 1.08)
        own = (DUSTED[0] * t * 0.95, DUSTED[1] * t * 0.95, DUSTED[2] * t * 0.95)
        for o, w, mt, tone in ((thick / 2, 1, m["hull"], own), (-thick / 2, -1, m["lining"], 0.95)):
            x.new()
            for l0, l1 in zip(marks, marks[1:]):
                rows = [[-0.15, -0.15], [PORT[1]] * 2, [PORT[2]] * 2, [tall(l0), tall(l1)]] if ported and l0 > a and l1 < b else [[-0.15, -0.15], [tall(l0), tall(l1)]]
                out_ = along(line, (l0 + l1) / 2)[1] * w
                for j, (r, q) in enumerate(zip(rows, rows[1:])):
                    if len(rows) == 4 and j == 1:
                        continue
                    x.face([at(l0, r[0], o), at(l1, r[1], o), at(l1, q[1], o), at(l0, q[0], o)], mt, None, tone, out_)
        x.new()
        for l0, l1 in zip(marks, marks[1:]):                     # its edge along the top, its ends, the port's
            x.face([at(l0, tall(l0), -thick), at(l1, tall(l1), -thick), at(l1, tall(l1), thick), at(l0, tall(l0), thick)], trim, None, 1.45, UP)
            for o, w in ((thick, 1), (-thick, -1)):
                x.face([at(l0, tall(l0) - 0.7, o), at(l1, tall(l1) - 0.7, o), at(l1, tall(l1), o), at(l0, tall(l0), o)], trim, None, 1.2, along(line, l0)[1] * w)
                x.face([at(l0, tall(l0) - 0.7, o), at(l1, tall(l1) - 0.7, o), at(l1, tall(l1) - 0.7, 0), at(l0, tall(l0) - 0.7, 0)], trim, None, 0.7, -UP)
        for l, w in ((a, -1), (b, 1)):
            x.face([at(l, -0.15, -thick / 2), at(l, -0.15, thick / 2), at(l, tall(l), thick / 2), at(l, tall(l), -thick / 2)], trim, None, 1.1, (at(l + w * 0.1, 0, 0) - at(l, 0, 0)))
        p, w = along(line, mid)
        s = UP.cross(w)
        if ported:
            for l, k in ((marks[1], 1), (marks[2], -1)):
                x.face([at(l, PORT[1], -thick / 2), at(l, PORT[1], thick / 2), at(l, PORT[2], thick / 2), at(l, PORT[2], -thick / 2)], trim, None, 0.9,
                       (at(mid, 0, 0) - at(l, 0, 0)))
            for v, k in ((PORT[1], 1), (PORT[2], -1)):
                x.face([at(marks[1], v, -thick / 2), at(marks[2], v, -thick / 2), at(marks[2], v, thick / 2), at(marks[1], v, thick / 2)], trim, None, 1.2 if k > 0 else 0.8, UP * k)
            # The flap, hinged over the port and propped up.
            h = p + w * (thick / 2 + 0.3) + UP * (PORT[2] + 0.2)
            down = (w * 0.86 - UP * 0.52).normalized()
            out_ = (w * 0.52 + UP * 0.86).normalized()
            x.box(Frame(h + down * 1.2, out_, -down), PORT[0] + 0.5, 2.4, 0.36, m["house"], 0.08, tone=0.95)
            x.bar(h - s * 1.7, h + s * 1.7, 0.5, 0.5, iron, tones=[1.2, 1.2])
            x.bar(h + down * 2.0 + s * 1.5, p + w * thick / 2 + s * 1.5 + UP * (PORT[1] + 0.1), 0.22, 0.22, iron)
        for l in (a + 0.7, b - 0.7):
            q, o = along(line, l)
            for v in (0.9, (tall(l) + 0.2) / 2, tall(l) - 1.3) if tall(l) > 3.5 else (0.9,):
                x.rivet(q + o * (thick / 2) + UP * v, o, trim, 0.3, 1.4)
        # The angle it stands on, on the rim's top.
        k = 3
        for j in range(k):
            l0, l1 = a + (b - a) * j / k, a + (b - a) * (j + 1) / k
            for o in (0.62, -0.62):
                x.bar(at(l0, 0.12, o), at(l1, 0.12, o), 0.85, 0.5, trim, UP, (j == 0, j == k - 1), tones=[1.15, 1.15])
    for i in range(1, n):                                       # knees behind its seams, a strap before them
        q, o = along(line, step * i)
        s, h = UP.cross(o) * 0.24, tall(step * i)
        x.loft([[q - o * u + UP * v + s * w for u, v in ((0.1, 0.0), (2.6, -0.9), (2.6, -0.2), (0.3, h - 0.9), (0.1, h - 0.9))] for w in (-1, 1)], trim, side=[0.9, 1.1, 1.2, 1.1, 1.0])
        x.bar(q + o * (thick / 2 + 0.12) + UP * 0.1, q + o * (thick / 2 + 0.12) + UP * (h - 0.6), 1.3, 0.34, trim, o, tones=[1.0, 1.2])
    return [rusted(x.done(), ("House",), 0.42, 4.0)]


def helmet(m, tub, z, s, yaw):
    """A lookout's tub closed up: a ring of plate on its rim, a slit round the side one looks out by, a low lid with its hatch, a door to the deck."""
    x, paint, trim = Mould("helmet"), m["house"], m["trim"]
    n, c, r = 20, V((s * (tub.plan.half(z) - 0.2), 0, z)), 7.35
    p = lambda i, q, y: c + V((s * math.cos(math.tau * i / n) * q, y, math.sin(math.tau * i / n) * q))
    look = math.degrees(math.atan2(math.cos(math.radians(yaw)), math.sin(math.radians(yaw))))      # the ring's angle one looks along, from outboard to ahead
    lo, hi, top, t = 19.9, 21.9, 23.5, 0.42
    way_in = lambda i: i in (9, 10)                              # two of its sides, towards the deck
    off = lambda i: abs((360 * (i + 0.5) / n - look + 180) % 360 - 180)
    x.new()
    for i in range(n):
        if way_in(i):
            continue
        a = math.tau * (i + 0.5) / n
        o = V((s * math.cos(a), 0, math.sin(a)))
        low = 13.7 if i not in (8, 11) else TUB_FLOOR + 1.2
        slit = off(i) < 100
        tones = {low: 0.88, 17.0: 1.0, lo: 1.06, hi: 1.06, top: 1.1}
        rows = [low, 17.0, lo, hi, top]
        shade = 1.0 + 0.05 * math.sin(i * 2.4 + z)
        for a_, b_ in zip(rows, rows[1:]):
            if slit and a_ == lo:
                continue
            x.face([p(i, r + t, a_), p(i + 1, r + t, a_), p(i + 1, r + t, b_), p(i, r + t, b_)], paint, None, [shade * tones[a_]] * 2 + [shade * tones[b_]] * 2, o)
            x.face([p(i, r, a_), p(i + 1, r, a_), p(i + 1, r, b_), p(i, r, b_)], m["lining"], None, 0.8, -o)
        x.face([p(i, r, low), p(i + 1, r, low), p(i + 1, r + t, low), p(i, r + t, low)], trim, None, 0.8, -UP)
        if slit:
            for y, k in ((lo, 1), (hi, -1)):
                x.face([p(i, r, y), p(i + 1, r, y), p(i + 1, r + t, y), p(i, r + t, y)], trim, None, 1.3 if k > 0 else 0.7, UP * k)
        for j, side in ((i, -1), (i + 1, 1)):
            if slit != (off((j if side > 0 else j - 1) % n) < 100) and slit:
                x.face([p(j, r, lo), p(j, r + t, lo), p(j, r + t, hi), p(j, r, hi)], trim, None, 1.0, (p(i, r, 0) + p(i + 1, r, 0)) / 2 - p(j, r, 0))
        x.rivet(p(i + 0.5, (r + t) * math.cos(math.pi / n) - 0.02, 14.6), o, trim, 0.32, 1.4)
        x.rivet(p(i + 0.5, (r + t) * math.cos(math.pi / n) - 0.02, 22.7), o, trim, 0.32, 1.4)
    for i in range(1, n, 3):                                    # posts across the slit
        if off(i) < 100 and off(i - 1) < 100:
            x.bar(p(i, r + t + 0.05, lo - 1.0), p(i, r + t + 0.05, hi + 0.9), 1.0, 0.5, trim, p(i, 1, 0) - c, tones=[1.1, 1.2])
    # The lid: a rolled edge, a low cone, a hatch in its middle.
    x.turned(c + UP * (top - 0.5), "+y", [(-0.1, r - 0.1), (0.0, r + 0.75), (0.55, r + 0.8), (0.75, r + 0.4), (2.1, 2.6), (2.15, 2.6)], paint, n, (True, True), mats=[trim, trim, trim, None, None],
             tones=[0.7, 1.0, 1.3, 1.1, 1.0, 1.0], caps_mat=(m["lining"], trim))
    x.turned(c + UP * (top + 1.6), "+y", [(0, 2.3), (0.5, 2.3), (0.7, 1.8)], trim, 12, (False, True), tones=[0.9, 1.25, 1.2])
    x.pipe([c + V((-0.9, top + 2.2, 0)), c + V((-0.9, top + 2.9, 0)), c + V((0.9, top + 2.9, 0)), c + V((0.9, top + 2.2, 0))], 0.18, m["iron"], 5, 0.3, 1, tones=[1.2, 1.2])
    parts = [rusted(x.done(), ("House",), 0.3, 6.0, 13.0, 18.0)]
    # The door, on the chord the ring leaves open.
    a = math.tau * 10 / n
    d = V((s * math.cos(a), 0, math.sin(a)))
    w = 2 * r * math.sin(math.tau / n)
    return parts + door(f"helmet_door{z:.0f}{s}", m, Frame(c + d * (r * math.cos(math.tau / n) - 0.1) + UP * (TUB_FLOOR + 1.0), d), w + 0.5, top - TUB_FLOOR - 1.3)


def gate(m):
    """The gate shut: plates bolted over its front and its towers, shutters with a slot in them over the slits, its two doors closed, a beam across the way's, a
    breastwork with ports round the roof."""
    x, paint, trim = Mould("gate_plates"), m["house"], m["trim"]
    zf, zb = HOUSE_Z[1], HOUSE_Z[0]
    for u, w in ((-8.3, 7.4), (-0.6, 7.6)):                     # over its front
        f = Frame((u, 8.4, zf + 0.12), "+z")
        slabbed(x, f, w, 12.4, 0.6, paint, trim, 0.7, step=2.4)
        riveted(x, f, w, 12.4, 0.6, trim, 0.8, 3.0, 0.36)
    f = Frame(((SLIT[0] + SLIT[1]) / 2, SLIT[2] - 0.2, zf + 0.35), "+z")
    w = SLIT[1] - SLIT[0] + 1.0
    slabbed(x, f, w, 2.45, 0.55, paint, trim, 0.95, [(-w / 2 + 0.9, -0.5, 1.1, 1.75), (0.5, w / 2 - 0.9, 1.1, 1.75)], step=3.0)
    f = Frame((-HOUSE_X - 0.95, SLIT[2] - 0.2, (SIDE_SLIT[0] + SIDE_SLIT[1]) / 2), "-x")
    w = SIDE_SLIT[1] - SIDE_SLIT[0] + 0.9
    slabbed(x, f, w, 2.45, 0.55, paint, trim, 0.95, [(-w / 2 + 0.9, w / 2 - 0.9, 1.1, 1.75)], step=3.0)
    for s in (-1, 1):                                           # on the towers' faces ahead and outboard
        for y, h in ((8.2, 10.0), (20.3, 8.6)):
            for k, out_ in ((0, V((0, 0, 1))), (1, V((s, 0, 0)))):
                j = 1 - k
                e = out_.cross(UP)
                c = V((s * TOWER[0], 0, TOWER[1]))
                q = lambda v, u, o: c + UP * v + out_ * (tower(v, j) + o) + e * (u * tower(v, k) * 0.74)
                x.loft([[q(y, -1, o), q(y, 1, o), q(y + h, 1, o), q(y + h, -1, o)] for o in (0.05, 0.6)], paint, (False, True), side=[0.8, 1.1, 1.3, 1.1], tones=[0.9, 0.95], mats=[trim],
                       caps_tone=(1, 0.95 + 0.05 * s))
                for u in (-0.8, 0.8):
                    for v in (0.8, h / 2, h - 0.8):
                        x.rivet(q(y + v, u, 0.58), out_, trim, 0.34, 1.35)
    # A beam across the way's door, in two hooks.
    f = Frame(((WAY[0] + WAY[1]) / 2, DECK + 8.6, zf + 2.75), "+z")
    x.bar(f.p(-4.6, 0, 0), f.p(4.6, 0, 0), 1.5, 1.0, m["wood"], f.out, tones=[0.9, 0.9])
    for u in (-3.5, 3.5):
        x.loft([[f.p(u + k, v, o) for o, v in ((-1.6, -1.3), (0.85, -1.3), (0.85, 0.5), (0.55, 0.5), (0.55, -0.85), (-1.6, -0.85))] for k in (-0.45, 0.45)], m["iron"], shade=1.15)
    # The breastwork: on brackets off the roof's rim, before the canvas, back to the towers; two plates more behind them.
    y, high, z, ex = ROOF - 0.4, 6.7, zf + 2.6, HOUSE_X + 0.35
    for i, u in enumerate((-9.2, 0.0, 9.2)):
        f = Frame((u, y, z), "+z")
        slabbed(x, f, 9.0, high, 0.5, paint, trim, (0.9, 0.98, 0.93)[i], [(-1.9, 1.9, 3.4, 5.2)], step=2.4)
        riveted(x, f, 9.0, high, 0.5, trim, 0.7, 3.8, 0.34)
    for u in (-13.2, -4.6, 4.6, 13.2):
        x.bar((u, y - 0.2, z + 0.62), (u, y + high + 0.1, z + 0.62), 1.3, 0.4, trim, (0, 0, 1), tones=[1.0, 1.2])
        x.bar((u, y + 0.6, z + 0.1), (u, y - 0.4, z - 1.6), 1.2, 0.9, trim, tones=[1.0, 1.1])
    for s in (-1, 1):
        f = Frame((s * 13.55, y, (z + 14.9) / 2 + 0.1), (s, 0, 0))
        slabbed(x, f, z - 14.9, high, 0.5, paint, trim, 0.95, step=2.4)
        f = Frame((s * (ex + 0.65), y + 0.7, 2.1), (s, 0, 0))
        slabbed(x, f, 9.2, high - 0.9, 0.5, paint, trim, 0.95, [(-1.9, 1.9, 2.6, 4.4)], step=2.4)
        riveted(x, f, 9.2, high - 0.9, 0.5, trim, 0.7, 3.8, 0.34)
    parts = [rusted(x.done(), ("House",), 0.27, 6.0, strength=0.8)]
    parts += door("room_shut", m, Frame(((DOOR[0] + DOOR[1]) / 2, FLOOR + 0.1, zb - 0.75), "-z"), DOOR[1] - DOOR[0] + 0.6, 14.2, 0.9, slot=(10.4, 11.6))
    return parts + door("way_shut", m, Frame(((WAY[0] + WAY[1]) / 2, DECK + 0.6, zf + 1.05), "+z"), WAY[1] - WAY[0] + 0.2, 17.6, 1.0, slot=(13.4, 14.8))


def plates(m, tub):
    parts = gate(m)
    for side in (1, -1):
        parts += bulwark(m, tub, side, 1) + bulwark(m, tub, side, -1)
    for z, yaw in TUBS:
        for s in (1, -1):
            parts += helmet(m, tub, z, s, yaw)
    return parts
