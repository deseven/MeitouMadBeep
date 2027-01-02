"""What the Firefly takes along: the door guns and the load on its roof."""
import math

from common import formkit as fk
from common.blendkit import box, hull
from common.formkit import bar, clip, pipe, revolve
from vehicles.firefly.form import FLOOR, HOOPS, V, block, lerp, rng, roof, slab
from vehicles.firefly.look import girder, panel, rivets, shade

# Where a door gun's foot stands and its gunner sits, on the left (Firefly.cs): in the front doorway, as over the rear one's sill the ring hangs too low for
# a gun.
GUN, GUNNER = (21.0, -0.8, 20.0), (7.2, -7.4, 20.0)


def flat(name, m, across, up, x, side, thick, corner, tone=(0.90, 0.97)):
    """An upright plate of hull paint along the hull at x: across its z from and to, up its y from and to, its corners cut, its outer face at x."""
    (z0, z1), (y0, y1) = across, up
    e = corner / (y1 - y0)

    def at(u, v):
        c = corner * max(0.0, 1 - min(v, 1 - v) / e)
        return side * x, y1 - (y1 - y0) * v, z0 + c + (z1 - z0 - 2 * c) * u
    return panel(name, at, 2, (0, e, 1 - e, 1), m["paint"], rng, thick, (0, 0, (z0 + z1) / 2), m["steel"], tone=tone)


def door_gun(m, side):
    """A gunner's place in a front doorway: a seat over the ammunition's chest, a foot board on the step's irons, an apron before the legs, and one spar
    off the rail under the sill that carries the gun's post."""
    parts = []
    add = parts.append
    gz, floor = GUN[2], GUNNER[1]

    def p(x, y, z=gz):
        return side * x, y, z

    add(slab("gun_shoe", [p(x, y, gz + e) for e in (-3.0, 3.0) for x, y in ((8.3, -5.95), (10.6, -6.35), (10.9, -10.4), (6.6, -10.9))], m["iron"], 0.4))
    add(rivets("gun_shoe_bolts", [(p(10.8, y, gz + e), (side, 0, 0)) for y in (-7.6, -9.5) for e in (-2.2, 2.2)], m["steel"], 0.5, 0.45, 6))
    add(girder("spar", [(p(9.5, -9.45), 4.4, 2.1), (p(22.9, -9.35), 2.8, 1.9)], (0, 0, 1), (0, 1, 0), m["iron"], 0.4))
    add(revolve("post", p(GUN[0], -8.6), (0, 1, 0), [(0, 2.2), (0.7, 2.2), (0.9, 1.55), (5.6, 1.35), (6.6, 1.55), (7.0, 2.35), (7.8, 2.35)], m["iron"], 14))
    add(slab("gusset", [p(x, y, gz + e) for e in (-0.35, 0.35) for x, y in ((18.3, -8.5), (20.2, -8.5), (20.2, -3.6), (19.6, -3.6))], m["iron"], 0))
    # The foot board: two bearers on from the step's irons, two planks along the hull.
    for z in (17.6, 23.2):
        add(box(f"bearer{z}", p(11.0, -8.75, z - 0.6), p(17.0, -8.3, z + 0.6), m["iron"], 0))
    for k, x in enumerate((11.4, 14.1)):
        add(shade(block(f"foot_plank{k}", p(x, -8.3, gz - 3.6), p(x + 2.5, floor, gz + 3.6), m["timber"], 0.15), rng.uniform(0.85, 1.05)))
    for z in (17.6, 23.2):
        add(box(f"upright{z}", p(16.6, -8.5, z - 0.5), p(16.95, -4.0, z + 0.4), m["iron"], 0))
    add(flat("apron", m, (gz - 3.7, gz + 3.7), (-9.1, -3.6), 17.5, side, 0.6, 1.3))
    add(rivets("apron_rivets", [(p(17.5, y, z), (side, 0, 0)) for z in (17.6, 22.4) for y in (-4.8, -7.9)], m["iron"]))
    # The seat: a plank out over the sill on the ammunition's chest, hide on it and behind.
    x, y = GUNNER[0], floor + 4.5
    add(shade(block("gun_seat", p(4.4, y - 1.9, gz - 2.8), p(x + 4.0, y - 1.0, gz + 2.8), m["timber"], 0.15), 0.95))
    add(block("gun_pad", p(x - 0.9, y - 1.1, gz - 2.5), p(x + 4.0, y, gz + 2.5), m["hide"], 0.35))
    add(block("gun_chest", p(3.4, FLOOR - 0.1, gz - 2.7), p(x + 1.2, y - 1.9, gz + 2.7), m["steel"], 0.2))
    for z in (-1.7, 1.7):
        add(box(f"gun_chest_band{z}", p(3.25, FLOOR, gz + z - 0.4), p(x + 1.35, y - 1.75, gz + z + 0.4), m["iron"], 0))
    for z in (-2.2, 2.2):
        add(bar(f"gun_back_post{z}", p(x - 1.4, y - 1.5, gz + z), p(x - 1.8, y + 7.2, gz + z), 0.7, 0.5, m["iron"], up=(1, 0, 0), edge=0))
    add(slab("gun_back", [p(xx, yy, gz + e) for e in (-2.5, 2.5) for xx, yy in ((x - 0.55, y + 0.8), (x - 1.05, y + 0.8), (x - 0.85, y + 7.0), (x - 1.35, y + 7.0))], m["hide"], 0.2))
    return parts


# --- the load on the roof -----------------------------------------------------------------------------------------------------------------

def drape(height, xs, ss):
    """A net pulled taut over height(x, s): the lowest surface over it that is convex along x and along s, on the grid of xs and ss."""
    def pulled(ts, hs):
        top = []
        for t, h in zip(ts, hs):
            while len(top) > 1 and (top[-1][1] - top[-2][1]) * (t - top[-2][0]) <= (h - top[-2][1]) * (top[-1][0] - top[-2][0]):
                top.pop()
            top.append((t, h))
        out, i = [], 0
        for t in ts:
            while i < len(top) - 2 and t > top[i + 1][0]:
                i += 1
            (t0, h0), (t1, h1) = top[i], top[i + 1]
            out.append(h0 + (h1 - h0) * (t - t0) / (t1 - t0))
        return out
    net = [[height(x, s) for s in ss] for x in xs]
    for _ in range(10):
        net = [pulled(ss, row) for row in net]
        net = [list(row) for row in zip(*(pulled(xs, col) for col in zip(*net)))]
    return net


def load(m, name, front, back, reach, things):
    """A load on the barrel's roof between its hoops at front and back: two bearers over the hoops, crates and sacks on them under a sheet of canvas, and
    a rope net over that, down to a rail on either side, reach from the middle. things: ("crate", x0, x1, s0, s1, foot, height) and ("sack", x, s, half
    width, half length, foot, height), s ahead from the bay's middle."""
    parts = []
    add = parts.append
    a, b = V((0, roof(back, 0) + 1.3, back)), V((0, roof(front, 0) + 1.3, front))
    t, mid, half = (b - a).normalized(), (a + b) / 2, (front - back) / 2
    n = V((0, t.z, -t.y))

    def on(x, h, s):
        return tuple(mid + V((x, 0, 0)) + n * h + t * s)

    def lump(nm, x0, x1, h0, h1, s0, s1, mat, ch):
        return slab(nm, [on(x, h, s) for x in (x0, x1) for h in (h0, h1) for s in (s0, s1)], mat, ch)

    ends = {}
    for side in (-1, 1):
        add(shade(lump(f"{name}_bearer{side}", side * 2.8 - 0.8, side * 2.8 + 0.8, -0.2, 0.7, -half - 0.6, half + 0.6, m["timber"], 0.12), 0.8))
        ends[side] = [(side * reach, roof(z, reach) + 1.75, z) for z in (back, front)]
        add(pipe(f"{name}_rail{side}", [lerp(*ends[side], -0.1), lerp(*ends[side], 1.1)], 0.42, m["iron"], sides=6))
        for k, (x, y, z) in enumerate(ends[side]):
            add(block(f"{name}_saddle{side}{k}", (x - 0.8, y - 1.5, z - 0.9), (x + 0.8, y + 0.55, z + 0.9), m["iron"], 0.2))
    tops = []
    for k, (kind, *q) in enumerate(things):
        nm = f"{name}_{kind}{k}"
        if kind == "crate":
            x0, x1, s0, s1, h0, h1 = q
            add(shade(lump(nm, x0, x1, h0, h1, s0, s1, m["timber"], 0.12), rng.uniform(0.9, 1.1)))
            for e in (0.16, 0.84):
                x = x0 + (x1 - x0) * e
                add(hull(nm + f"band{e}", [on(x + d, h, s) for d in (-0.35, 0.35) for h in (h0 + 0.15, h1 + 0.1) for s in (s0 - 0.1, s1 + 0.1)], m["iron"], 0))
            tops.append(lambda x, s, q=q: q[5] + 0.1 if q[0] <= x <= q[1] and q[2] <= s <= q[3] else -9)
        else:
            cx, cs, wx, ws, h0, h1 = q

            def skin(i, j):
                lat, lon = math.pi * (j / 6 - 0.5), math.tau * i / 12
                c = math.cos(lat) ** 0.6 if j not in (0, 6) else 0.0
                x, s = (math.copysign(abs(f) ** 0.7, f) * c for f in (math.cos(lon), math.sin(lon)))
                return on(cx + wx * x, (h0 + h1) / 2 + (h1 - h0) / 2 * math.sin(lat), cs + ws * s)
            add(shade(fk.capped(nm, [[skin(i, j) for i in range(12)] for j in range(7)], m["canvas"]), rng.uniform(1.1, 1.3)))
            tops.append(lambda x, s, q=q: q[5] - (q[5] - q[4]) * 0.4 * r if (r := ((x - q[0]) / q[2]) ** 4 + ((s - q[1]) / q[3]) ** 4) < 1 else -9)

    # What the net hangs over, pulled taut; at its foot are the rails and the hoops ahead and behind.
    nx, ns = 36, 32
    xs, ss = [-reach + 2 * reach * i / nx for i in range(nx + 1)], [-half + 2 * half * j / ns for j in range(ns + 1)]

    def height(x, s):
        if abs(x) > reach - 0.01:
            return (V(lerp(*ends[1], (s + half) / (2 * half))) - mid).dot(n) + 0.3
        z = (mid + t * s).z
        skin = (V((x, roof(z, x), z)) - mid).dot(n)
        return max(skin + (1.5 if abs(s) > half - 0.01 else 0.3), *(top(x, s) + 0.2 for top in tops))
    net = drape(height, xs, ss)

    # The sheet under it ends in a hem over the crates' feet and leaves their ends open.
    s0, s1 = min(q[3] for q in things if q[0] == "crate") + 0.15, max(q[4] for q in things if q[0] == "crate") - 0.15
    rows = []
    for k in range(9):
        s = s0 + (s1 - s0) * k / 8
        j = min(range(ns + 1), key=lambda j: abs(ss[j] - s))
        way = clip([(x, net[i][j]) for i, x in enumerate(xs)], 1.9 + 0.2 * math.sin(1.7 * k), 99)
        far = [0.0]
        for (x0, h0), (x1, h1) in zip(way, way[1:]):
            far.append(far[-1] + math.hypot(x1 - x0, h1 - h0))
        row = []
        for e in range(15):
            i = next(i for i in range(1, len(far)) if far[-1] * e / 14 <= far[i] + 1e-6)
            row.append(on(*lerp((*way[i - 1], s), (*way[i], s), (far[-1] * e / 14 - far[i - 1]) / max(1e-6, far[i] - far[i - 1]))))
        rows.append(row)
    add(shade(fk.grid(f"{name}_sheet", rows, m["canvas"], 0.16, outward=on(0, 0, 0)), 1.15))

    def rope(nm, pts):
        keep = [pts[0]] + [q for o, q, r in zip(pts, pts[1:], pts[2:]) if (V(q) - V(o)).normalized().cross((V(r) - V(q)).normalized()).length > 0.03] + [pts[-1]]
        add(pipe(nm, keep, 0.19, m["rope"], bend=0.4, sides=6, steps=1))
    for j in (0, 5, 11, 16, 21, 27, 32):
        rope(f"{name}_rope_across{j}", [on(x, net[i][j] + 0.1, ss[j]) for i, x in enumerate(xs)])
    for i in range(3, nx, 6):
        rope(f"{name}_rope_along{i}", [on(xs[i], net[i][j] + 0.1, s) for j, s in enumerate(ss)])
    return parts


# The cargo net's loads on the roof, one ahead of the hood and one behind it, so that they balance about the rotors: their hoops, their rails' reach, and what lies
# there.
LOADS = {
    "cargo": (HOOPS[0], HOOPS[1], 6.6, (
        ("crate", -5.3, -0.1, -4.9, 0.4, 0.7, 4.1), ("crate", 0.2, 5.3, -4.9, -0.2, 0.7, 3.6), ("crate", -5.0, 0.9, 0.7, 4.9, 0.7, 3.1),
        ("sack", 3.2, 2.5, 2.2, 2.5, 0.7, 3.2))),
    "cargo_aft": (HOOPS[5], HOOPS[6], 5.4, (
        ("crate", -4.5, 1.2, -0.6, 4.6, 0.7, 4.3), ("crate", 1.5, 4.4, 0.2, 4.6, 0.7, 3.5), ("crate", -1.2, 4.2, -4.8, -0.9, 0.7, 3.2),
        ("sack", -2.9, -2.8, 1.7, 2.1, 0.7, 3.3))),
}


def hold(m):
    """The cargo net's crates in the closed bay under the batteries' hood, between the front pair's backs and the rear doorways."""
    parts = []
    for k, (x0, x1, y0, y1, z0, z1) in enumerate(((-6.5, -0.2, FLOOR, -2.4, -9.0, 0.6), (0.2, 6.5, FLOOR, -2.4, -9.0, 0.6), (-6.6, 2.0, -2.4, 1.6, -8.2, -1.4))):
        parts.append(shade(block(f"hold_crate{k}", (x0, y0, z0), (x1, y1, z1), m["timber"], 0.15), rng.uniform(0.85, 1.05)))
        for z in (z0 + 1.6, z1 - 1.6):
            parts.append(box(f"hold_band{k}{z}", (x0 - 0.1, y0 + 0.15, z - 0.35), (x1 + 0.1, y1 + 0.1, z + 0.35), m["iron"], 0))
    return parts
