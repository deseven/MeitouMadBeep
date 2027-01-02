"""The Pelican's stern: bulkhead, house, mast."""
import math

from mathutils import Vector as V

from kits import bargekit as wk
from kits.bargekit import PLATES, RNG, cowl, crate, Frame, helm, lamp, leaf, lever, Mould, Plan, rail, roll, seat, stack, twins
from parts.boats import anchorkit
from vehicles.pelican.form import (AFT, AFT_Z, BACK, BARE, DOOR, DRUM, FLOOR, HOUSE, MAST_TOP, MAST_Z, POLE_X, ROLLER, ROLLER_R, SCREW, SEAT, STACK, YARD_LAMP, Z0, lit,
                                   painted, ramp, sheet, spots, steps)


def build_bulkhead(m, t):
    """The stern deck's front, set back under the deck's edge so that nothing stands into the hold: the two doors to the engines, the ladder."""
    parts = wk.deck("aft", m, t, AFT, Z0, AFT_Z, bulkheads=(False, False))
    lit(parts, (0.98, 1.06, 1.08))
    x, h, back = Mould("bulkhead"), t.plan.half(AFT_Z, t.thick - 0.1), AFT_Z - 1.15
    for xa, xb in ((-h, -h / 3), (-h / 3, h / 3), (h / 3, h)):
        wk._facet(x, (xa, FLOOR - 0.1, back), (xb, FLOOR - 0.1, back), (xb, AFT, back), (xa, AFT, back), m["hull"], 40.0, PLATES, (1.45, 1.25), u=xa / 40.0)
    x.box(Frame((0, AFT - 0.5, AFT_Z - 0.75), "+z"), 2 * h + 0.5, 1.1, 0.75, m["trim"], 0.18, tone=1.2)
    for u in (-17.0, -3.2, 9.0, 16.2):
        x.box(Frame((u, (FLOOR + AFT) / 2 - 0.6, back - 0.05), "+z"), 0.9, AFT - FLOOR - 1.0, 1.05, m["trim"], 0.12, tone=1.0)
    parts.append(x.done())
    for i, u in enumerate((-10.1, 2.9)):
        parts += lit(leaf(f"engine_door{i}", m, Frame((u, FLOOR + 0.5, back + 0.1), "+z"), 9.8, 8.3, 0.7, ribs=1, mat=m["hull"]), 1.55, m["hull"])
        x = Mould(f"dogs{i}")
        x.bar((u - 2.4, FLOOR + 4.7, AFT_Z - 0.37), (u + 2.4, FLOOR + 4.7, AFT_Z - 0.37), 0.5, 0.8, m["raw"], tones=[1.0, 1.0])
        x.turned((u, FLOOR + 4.7, AFT_Z - 0.6), "+z", [(0, 0.7), (0.4, 0.7), (0.55, 0.4)], m["raw"], 8)
        for e in (-4.9, 4.9):
            for y in (2.0, 6.6):
                x.turned((u + e, FLOOR + y, AFT_Z - 0.45), "+y", [(0, 0.4), (1.5, 0.4)], m["iron"], 7, tones=[1.2, 1.2])
        parts.append(x.done())
    x = Mould("ladder_aft")
    for e in (-1, 1):
        u = 12.6 + e * 2.2
        x.pipe([(u, FLOOR, AFT_Z - 0.4), (u, AFT + 6.6, AFT_Z - 0.4), (u, AFT + 6.6, AFT_Z - 2.6), (u, AFT, AFT_Z - 2.6)], 0.36, m["trim"], 7, 1.5, 3, tones=[0.95, 1.25])
    for i in range(4):
        x.turned((12.6 - 2.2, FLOOR + 1.6 + 2.05 * i, AFT_Z - 0.4), "+x", [(0, 0.27), (4.4, 0.27)], m["raw"], 6, (False, False), tones=[1.0, 1.0])
    parts.append(x.done())
    return parts


def build_house(m, t):
    """The wheelhouse in its one old paint, with its helm and its funnels: its floor is high enough for the coxswain to look over the closed ramp."""
    x0, x1, z0, z1 = HOUSE
    floor, sill, head, r, thick = SEAT[1], SEAT[1] + 6.8, SEAT[1] + 14.6, 4.0, 0.8
    plan = Plan(x1, z0, z1, r, r, step=3.2)
    doors = [("front", *DOOR), ("back", *BACK)]
    pts = plan.points([("front", 2.9), ("front", 4.4), ("front", DOOR[0]), ("front", DOOR[1]), ("back", BACK[0]), ("back", BACK[1])])
    room = lambda o, y, px, nz: o * (0.35 if 0 < o < 1 and y <= sill and nz > 0.9 and abs(px) < 3.0 else 1.0)      # the sill's rail makes room for the winch
    n, x, paint = len(pts), Mould("house"), m["house"]
    gap = lambda i: any(wk._in(d, pts[i], pts[(i + 1) % n]) for d in doors)

    def skin(rows, skip=None, round_=pts):
        """rows: [(out, y, material of the span that follows, tone)]; tone: a number or a function of the point."""
        rings = [[V((px + nx * room(o, y, px, nz), y, pz + nz * room(o, y, px, nz))) for px, pz, nx, nz in round_] for o, y, *_ in rows]
        x.new()
        for j in range(len(rows) - 1):
            mat, tone = rows[j][2], rows[j][3]
            for i in range(len(round_)):
                if skip and skip(i):
                    continue
                e = (i + 1) % len(round_)
                q = [rings[j][i], rings[j + 1][i], rings[j + 1][e], rings[j][e]]
                x.face(q, mat, None, [tone(p) for p in q] if callable(tone) else tone)

    old = lambda p: painted(p, AFT, k=1.04)
    shade = lambda p: painted(p, floor, 4.0, 0.66, 1.2)
    skin([(0.0, y, paint, old) for y in (AFT - 0.1, AFT + 1.0, AFT + 2.4, AFT + 4.6, AFT + 6.8, sill - 1.5)] + [(0.0, sill - 1.3, m["trim"], 0.8)], gap)
    skin([(0.0, sill - 1.35, m["trim"], 0.85), (0.75, sill - 1.2, m["trim"], 1.05), (0.95, sill - 0.55, m["trim"], 1.25), (0.6, sill, m["trim"], 1.32), (-thick, sill, m["trim"], 0.9),
          (-thick, sill - 0.6, paint, shade), (-thick, floor, paint, shade)], gap)
    x.new().face([V((px - nx * (thick - 0.05), floor + 0.01, pz - nz * (thick - 0.05))) for px, pz, nx, nz in pts], m["deck"], None, 0.8, (0, 1, 0))
    for (side, a, b), z, s in zip(doors, (z1, z0), (1, -1)):                                     # each door's frame, step and sill
        for u in (a, b):
            e = 0.45 if u == a else -0.45
            x.box(Frame((u - e, floor - 3.4, z - s * 0.36), "+y", (0, 0, s)), 1.1, 1.5, head - floor + 3.5, m["trim"], 0.0, (False, False), tone=1.1)
        for y, za, zb, w in ((AFT + 1.7, -0.8, 1.9, b - a - 0.7), (floor - 0.06, -0.9, -0.05, b - a - 0.84)):
            x.box(Frame(((a + b) / 2, AFT - 0.1, z + s * (za + zb) / 2), "+y", "+z"), w, zb - za, y - AFT + 0.1, m["trim"], 0.12, tone=1.15)
    leaf_ = Frame((DOOR[0] - 0.35 - 2.55, floor + 0.2, z1 + 0.2), "+z")                          # the front door's leaf, hooked back against the wall
    x.box(leaf_, 4.9, 7.4, 0.4, paint, 0.0, (False, False), v=3.7, tone=0.7)
    vs, own = (0.0, 0.8, 2.6, 5.0, 6.8, 7.4), lambda p: wk._mix(painted(p, floor + 0.2, 9.0, 0.98, 1.6), BARE, 0.8 * ramp(floor + 6.6, floor + 7.6, p.y))
    x.new()
    for va, vb in zip(vs, vs[1:]):
        for ua, ub in ((-2.45, 0.0), (0.0, 2.45)):
            q = [leaf_.p(ua, va, 0.4), leaf_.p(ub, va, 0.4), leaf_.p(ub, vb, 0.4), leaf_.p(ua, vb, 0.4)]
            x.face(q, paint, None, [own(p) for p in q], leaf_.out)
    for v in (1.7, 5.7):                                    # its two hinges
        x.bar(leaf_.p(2.5, v, 0.5), leaf_.p(-1.2, v, 0.5), 0.7, 0.26, m["trim"], leaf_.out, tones=[1.2, 1.0])

    def post(px, pz, nx, nz, w):                            # its paint gone at its foot and its head
        f = Frame((px - nx * 0.42, sill - 0.1, pz - nz * 0.42), "+y", (nx, 0, nz))
        ys = (0.0, 0.7 + 0.8 * RNG.random(), 5.2 + 1.2 * RNG.random(), head - sill + 0.2)
        x.loft([[f.p(u * w / 2, v * 0.625, y) for u, v in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for y in ys], paint, (False, False),
               tones=[wk._mul(BARE, 0.95), 0.95 * wk._off(0.05), 0.92, wk._mul(BARE, 1.2)])
    for want in ((-11.4, z1), (-4.9, z1), (4.4, z1), (-9.6, z0), (-1.8, z0), (15.0, z0)):        # the roof's posts, and one in every round corner
        i = min(range(n), key=lambda q: math.dist(pts[q][:2], want))
        px, pz, nx, nz = pts[i]
        post(px, pz, nx, nz, 1.25)
    for sx in (-1, 1):
        for sz in (-1, 1):
            i = min(range(n), key=lambda q: abs(pts[q][2] - sx * 0.707) + abs(pts[q][3] - sz * 0.707))
            px, pz, nx, nz = pts[i]
            post(px, pz, nx, nz, 1.7)
    skin([(-thick, head + 0.9, paint, 0.5), (-thick, head, m["trim"], 0.8), (0.14, head, paint, 0.8), (0.14, head + 0.9, None, 1.0)])
    over, roof = 2.2, head + 2.0                                                                  # the roof: a deep edge in the house's paint, a rolled lip, plates trodden bare
    lid = Plan(x1 + over, z0 - over, z1 + over, r + over, r + over, step=3.2)
    edge = lid.points()
    drips = lambda p: ramp(0.52, 0.74, spots(p, 2.8, 31.0, 6.0))
    fascia = lambda p: wk._mix(painted(p, head - 5.0, 7.0), BARE, min(1.0, 0.75 * ramp(roof - 1.2, roof - 0.3, p.y) + 0.8 * drips(p)))
    skin([(-over - thick, head + 0.55, paint, 0.42), (0.0, head + 0.45, paint, fascia), (0.0, head + 1.0, paint, fascia), (0.0, roof - 0.42, m["trim"], 1.0), (0.34, roof - 0.32, m["trim"], 1.25),
          (0.2, roof + 0.1, m["trim"], 1.32), (-0.75, roof + 0.1, m["trim"], 0.9), (-0.8, roof - 0.5, None, 1.0)], None, edge)
    zs = [lid.z0 + 0.62, lid.z0 + 1.6, lid.z0 + 3.0, lid.z0 + 5.0] + steps(lid.z0 + 7.4, lid.z1 - 7.4, 2) + [lid.z1 - 5.0, lid.z1 - 3.0, lid.z1 - 1.6, lid.z1 - 0.62]

    def tread(p):
        gone = 0.8 * ramp(0.58, 0.76, spots(p, 6.0, 21.0)) + 0.35 * ramp(9.5, 5.0, abs(p.x) + 0.8 * abs(p.z - (z0 + z1) / 2))
        k = 0.96 * (1.0 + 0.3 * (spots(p, 3.0, 23.0) - 0.5))
        return wk._mix((k, k, k), wk._mul(BARE, 1.1), min(0.92, gone))
    crown = lambda q: roof - 0.12 + 0.3 * (1 - (q.x / 22.0) ** 2) * (1 - ((q.z - (z0 + z1) / 2) / ((z1 - z0) / 2 + over - 0.62)) ** 4)          # level with the lip all round
    sheet(x, lid, 0.6, zs, steps(-1.0, 1.0, 14), crown, paint, tread)
    parts = [x.done()]
    parts += seat("cox", m, SEAT) + helm("helm", m, SEAT, z1 - 1.2)
    x = Mould("inside")
    x.box(Frame((-1.0, floor, z1 - 1.3), "+y", "+z"), 9.0, 0.9, 6.4, paint, 0.15, tone=0.62)                  # the dash
    x.box(Frame((-4.6, floor, SEAT[2] + 3.6), "+y", "+z"), 1.8, 4.0, 5.4, m["iron"], 0.15)
    for u, k in ((1.9, 0.62), (-2.2, 0.8)):
        x.turned((u, floor + 6.4, z1 - 1.3), "+y", [(0, k), (0.5, k), (0.62, k * 0.8)], m["raw"], 10, caps_mat=(None, m["accent"]), caps_tone=(1, 0.7))
    parts.append(x.done())
    for i, z in enumerate((2.2, 5.0)):
        parts += lever(f"lever{i}", m, (-4.6, floor + 5.4, SEAT[2] + z), (0.1, 3.6, 0.9 - i * 1.6))
    sx, sz, top = STACK
    for s in (-1, 1):
        parts += lit(stack(f"stack{s}", m, (s * sx, AFT, sz), top - AFT, 2.1, "-z", band=False), 1.2)
        x = Mould(f"collar{s}")
        x.turned((s * sx, roof - 1.7, sz), "+y", [(0, 2.1), (0.05, 3.0), (2.4, 3.0), (2.5, 2.1)], m["trim"], 12, (False, False), tones=[0.8, 1.05, 1.25, 1.1])
        x.turned((s * sx, 41.2, sz), "+y", [(0, 2.05), (0.05, 2.3), (1.5, 2.3), (1.55, 2.05)], m["accent"], 12, (False, False), tones=[0.5, 0.66, 0.66, 0.6])
        parts.append(x.done())
    e, y = 0.6, roof - 0.05
    parts += rail("roof_rail", m, [(x0 + e, y, z0 + e), (x0 + e, y, z1 - e), (x1 - e, y, z1 - e), (x1 - e, y, z0 + e)], 4.0, 10.0, size=0.36)
    parts += lit(roll("awning", m, (-0.6, y + 1.7, z0 + 3.2), "+x", 21.0, 1.7, m["canvas"]), 1.0, m["canvas"])
    parts += lit(crate("chest", m, (-15.4, y - 0.1, z1 - 8.0), (-10.0, y + 3.2, z1 - 2.2), m["wood"]), 0.8)
    return parts


def build_mast(m, t):
    """The twin poles out of their plated foot with the ramp's winch on it, a yard across them, a shroud to either rim, the lamp under the yard."""
    parts = twins("mast", m, (0, AFT, MAST_Z), MAST_TOP - AFT, foot=(16.0, 2.9, 7.4), apart=POLE_X * 2, r=1.0, yard=26.0)
    lit(parts, 1.6, m["hull"])
    x, y = Mould("hoist"), AFT + 7.4 + 0.6
    axle = V(DRUM)
    for s in (-1, 1):
        x.loft([[V((s * u, y - 0.1 + a, MAST_Z + b)) for a, b in ((0, -1.7), (0, 1.7), (2.4, 1.1), (3.1, 0.5), (3.1, -0.5), (2.4, -1.1))] for u in (2.55, 3.2)], m["trim"])
        x.turned((s * POLE_X, SEAT[1] + 14.6 + 0.5, MAST_Z), "+y", [(0, 1.0), (0.05, 1.75), (1.8, 1.75), (1.85, 1.0)], m["trim"], 10, (False, False),
                 tones=[0.8, 1.15, 1.25, 0.9])              # the roof holds the poles
        x.turned((s * POLE_X, MAST_TOP - 0.1, MAST_Z), "+y", [(0, 1.15), (0.5, 1.15), (0.9, 0.7)], m["trim"], 10, tones=[1.0, 1.2, 1.3])
        x.turned((s * POLE_X, MAST_TOP - 4.6, MAST_Z), "+y", [(0, 0.8), (0.05, 1.12), (1.3, 1.12), (1.35, 0.8)], m["accent"], 10, (False, False), tones=[0.5, 0.66, 0.66, 0.6])
        foot, high = t.rail(MAST_Z - 0.6, s), V((s * 12.2, MAST_TOP - 2.2, MAST_Z + 0.9))
        x.pipe([high, foot], 0.22, m["iron"], 5)
        x.turned(foot - V((0, 0.1, 0)), "+y", [(0, 0.75), (0.5, 0.75), (0.8, 0.4)], m["trim"], 8)
        low = foot.lerp(high, 0.12)
        x.turned(low, high - foot, [(0, 0.24), (0.1, 0.44), (2.0, 0.44), (2.1, 0.24)], m["raw"], 7)                # a rigging screw
    x.turned(axle - V((4.0, 0, 0)), "+x", [(0, 0.42), (8.0, 0.42)], m["raw"], 8)
    x.pipe([axle + V((-3.7, 0, 0)), axle + V((-3.7, 2.0, 1.4)), axle + V((-5.6, 2.0, 1.4))], 0.3, m["raw"], 6, 0.3)       # the crank
    for s in (-1, 1):                                       # the ropes go down into the foot
        x.pipe([axle + V((s * 1.1, -1.2, -0.9)), V((s * 1.1, y - 0.4, MAST_Z - 0.9))], 0.32, m["rope"], 6, tones=[0.7, 0.7])
    parts.append(x.done())
    return parts + lamp("yard_lamp", m, YARD_LAMP, (0, -0.35, 1), (0, MAST_TOP - 2.6, MAST_Z + 0.9), 1.7)


def build_aft(m, t):
    """On the stern deck and the stern: the engine room's ventilator, an oil drum, the kedge anchor's gear, the skeg and the shaft."""
    parts = cowl("cowl", m, (-12.4, AFT, -50.0), 6.2, 1.05, (0.8, 0, 0.6), m["trim"])
    x = Mould("oil")                                        # a drum of oil
    x.turned((-16.7, AFT, -49.4), "+y", [(0, 1.9), (0.15, 2.05), (1.9, 2.0), (2.0, 2.2), (2.3, 2.2), (2.4, 2.0), (3.9, 2.0), (4.0, 2.2), (4.3, 2.2), (4.4, 2.0), (6.0, 2.05), (6.15, 1.9),
             (6.0, 1.8)], m["patch"], 12, (False, True),
             tones=[0.7, 0.9, 1.0, 1.2, 1.25, 1.0, 1.0, 1.2, 1.25, 1.0, 1.1, 1.4, 0.9], caps_tone=(1, 1.0))
    parts.append(x.done())
    x, (rx, ry, rz) = Mould("kedge"), ROLLER
    y = t.top(Z0) - 0.1
    for s in (-1, 1):
        x.bar((rx + s * 1.5, y + 0.6, Z0 + 1.0), (rx + s * 1.5, ry + 0.2, rz - 0.6), 0.55, 1.7, m["trim"], tones=[1.1, 1.2])
        x.box(Frame((rx + s * 2.1, y, Z0 - 0.6), "+y", "+z"), 0.55, 2.6, 3.3, m["trim"], 0.12)
    x.turned((rx - 1.3, ry, rz), "+x", [(0, ROLLER_R), (0.4, ROLLER_R * 0.8), (2.2, ROLLER_R * 0.8), (2.6, ROLLER_R)], m["raw"], 10)
    x.turned((rx - 1.8, y + 1.9, Z0 - 0.6), "+x", [(0, 1.5), (0.3, 1.5), (0.3, 0.9), (3.3, 0.9), (3.3, 1.5), (3.6, 1.5)], m["iron"], 12)
    x.pipe([(rx + 2.4, y + 1.9, Z0 - 0.6), (rx + 3.2, y + 1.9, Z0 - 0.6), (rx + 3.2, y + 3.6, Z0 - 0.2), (rx + 4.4, y + 3.6, Z0 - 0.2)], 0.24, m["raw"], 6)
    sx, sy, sz = SCREW
    x.turned((sx, sy, sz + 0.4), "+z", [(0, 0.6), (0.8, 0.95), (3.0, 0.95), (3.1, 0.6), (18, 0.6)], m["iron"], 8, tones=[1.2] * 5)
    zs = (-57.6, -52.0, -44.0, -36.0)
    x.loft([[V((w, t.low(z) + 0.5, z)), V((-w, t.low(z) + 0.5, z)), V((-w * 0.8, min(t.low(z), lo), z)), V((w * 0.8, min(t.low(z), lo), z))]
            for z, w, lo in zip(zs, (0.7, 0.9, 0.9, 0.4), (-6.6, -7.2, -7.3, -7.1))], m["trim"], tones=[0.7] * 4)
    parts.append(x.done())
    x = Mould("runners")                                    # what it takes the beach on
    for u in (-12.0, 0.0, 12.0):
        zs = steps(-30.0, 60.0, 15)
        for a, b in zip(zs, zs[1:]):
            x.bar((u, t.low(a) - 0.1, a), (u, t.low(b) - 0.1, b), 1.5, 0.9, m["trim"], caps=(a == zs[0], b == zs[-1]), tones=[0.6 + 0.6 * ramp(0, 45, a), 0.6 + 0.6 * ramp(0, 45, b)])
    parts.append(x.done())
    links = []
    anchorkit.chain(links.append, "kedge_chain", (rx, y + 3.0, Z0 - 0.7), (rx, ry + ROLLER_R + 0.3, rz), "basic", m["iron"], 0.75)
    return parts + links
