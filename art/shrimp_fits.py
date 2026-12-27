"""What is fitted to the Shrimp (build_shrimp.py makes its body), in the workshop's manner: the door guns' outriggers, the cargo net, and three stages of
armour. A stage is one mesh for the body and one a side (_left, _right) for what hangs in and over the doorway, which a gunner there takes off
(Vehicles/Shrimp.cs).

Everything hangs on what the stock body has for it: the hooks along the sill, the rail over either doorway, the rail along the belts' feet.
"""
import math

import lacedkit as wk
from lacedkit import UP, Frame, Shape, V, beam, crate, drum, grip, node, seat
from shrimp_forge import BACK, FLOOR, MID, PALE, VISOR, arch, bent, between, boards, cut, lace, leg, outward, rod, round_front, shrink, slab, surface

GUNNER, GUN = (14.9, FLOOR - 2.5, 1.4), (26.0, -1.0, 1.4)          # on the left: a gunner's low seat, and where the gun's foot stands
RAIL = ((16.0, 6.5, 5.6), (15.6, 5.3, -10.8))               # the rail over the left doorway


def sided(e, *corners):
    """The corners of a field on a flank (fore low, aft low, aft high, fore high, given for the left) as boards takes them, on the side e."""
    q = [(e * x, y, z) for x, y, z in corners]
    return (q[1], q[0], q[3], q[2]) if e < 0 else tuple(q)


def rail(z):
    """The middle of the left doorway's rail at z."""
    return V(between(RAIL[0], RAIL[1], (RAIL[0][2] - z) / (RAIL[0][2] - RAIL[1][2])))


def hook(s, m, e, z, face, foot, head, width=1.25):
    """An iron strap up the outside of what hangs in a doorway (its face at x face, from the height foot to head) and over the rail."""
    r = rail(z)
    pts = [V((face, foot, z)), V((face, head, z))] + [r + V((1.02 * math.cos(a), 1.02 * math.sin(a), 0)) for a in (0.0, 0.8, 1.6, 2.5, 3.4)]
    outs = [V((1, 0, 0)), V((1, 0.1, 0)).normalized()] + [V((math.cos(a), math.sin(a), 0)) for a in (0.0, 0.8, 1.6, 2.5, 3.4)]
    turn = lambda p: V((e * p.x, p.y, p.z))  # noqa: E731
    wk._band(s, m, [turn(p) for p in pts], [turn(o) for o in outs], V((0, 0, 1)), width, 0.28, m["iron"], stitch=False, deep=0.12)
    for u in (0.16, 0.72):
        s.stud(turn(pts[0].lerp(pts[1], u)) + V((e * 0.26, 0, 0)), V((e, 0, 0)), m["raw"], 0.34, 0.34)


# --- the door guns --------------------------------------------------------------------------------------------------------------------------

def door_gun(m, bone, e):
    """An outrigger on the side e, so long that a harpoon gun's or a crossbow's tail clears the belts however it turns: two arms from the sill, held by a
    strut from the runner; on them the gunner's low seat, right outside the doorway, a footboard behind a shield of laced boards for the shins, and a raked
    post. The gun stands on the post's plate, whose three toes are for the crossbows' tripod. The chest of rounds stands behind the seat."""
    on = lambda x, y, z: V((e * x, y, z))  # noqa: E731
    gx, gy, gz = GUN
    arms, foot = (-0.3, 4.3), gx - 0.7          # between the sill's hooks; the post's foot
    parts = seat("gunner", m, on(*GUNNER), floor=2.5, yaw=90 * e)
    for i, z in enumerate(arms):
        parts += beam(f"arm{i}", m, on(12.4, -9.4, z), on(foot + 0.9, -9.4, z), 1.5)
        parts += node(f"armfoot{i}", m, on(14.0, -9.4, z), 1.35, (e, 0, 0), UP, wedge=False)
        parts += beam(f"strut{i}", m, on(14.5, -12.6, gz + (z - gz) * 0.2), on(22.2, -9.9, z), 1.25, up=(0, 0, 1))
        parts += beam(f"upright{i}", m, on(24.75, -8.9, z), on(25.4, -3.4, z), 1.0, up=(1, 0, 0), ends="none")
    for i, x in enumerate((14.9, 18.1)):
        parts += beam(f"bearer{i}", m, on(x, -8.12, arms[0] - 1.0), on(x, -8.12, arms[1] + 1.0), 1.05)
    parts += beam("armcross", m, on(foot, -9.4, arms[0] - 1.3), on(foot, -9.4, arms[1] + 1.3), 1.9)
    a, b = on(foot, -9.6, gz), on(gx, gy - 1.5, gz)
    parts += beam("post", m, a, b, 2.3, up=(0, 0, 1), ends="none")
    parts += grip("postcord", m, a.lerp(b, 0.36), a.lerp(b, 0.72), 1.42, 3)
    s = Shape("clamp")          # round the runner, for the struts' feet
    ring = [(1.95, -1.0), (1.9, 0.6), (0.9, 1.7), (-0.9, 1.7), (-1.9, 0.6), (-1.95, -1.0)]
    wk._band(s, m, [on(13.9 + x, -13.55 + y, gz) for x, y in ring], [V((e * x, y * 0.8, 0)).normalized() for x, y in ring], V((0, 0, 1)), 2.6, 0.24, m["iron"], stitch=False)
    for z in (-0.7, 0.7):
        s.stud(on(13.9 + 2.05, -13.75, gz + z), V((e, 0, 0)), m["raw"], 0.4, 0.4)
    parts.append(s.build())
    s = Shape("footboard")
    for i in range(4):
        x = 20.0 + 1.12 * i
        s.new(wk._rng.uniform(0.84, 1.08))
        j = wk._rng.uniform(-0.25, 0.25)
        s.bar(on(x, -8.38, -1.9 + j), on(x, -8.38, 6.0 + j), V((0.52, 0, 0)), V((0, 0.28, 0)), m["wood"])
    for z in arms:
        for x in (20.0, 22.25):
            s.stud(on(x, -8.12, z), UP, m["raw"], 0.26, 0.14)
    parts.append(s.build())
    parts += boards("legshield", m, *sided(e, (23.95, -9.2, 6.6), (23.95, -9.2, -2.9), (24.65, -3.3, -2.2), (24.65, -3.3, 5.9)), 5, "lame", odd={1 if e > 0 else 3: bone["paint"]})
    parts += bent("shieldtop", m, [on(24.6, -3.15, 6.6), on(24.75, -3.0, 4.3), on(24.75, -3.0, -0.6), on(24.6, -3.15, -2.9)], 1.3, (1, 0, 0))
    s = Shape("head", Frame(on(gx, gy - 1.75, gz), UP, (0, 0, 1)))
    wk._turned(s, [(0.0, 1.25), (0.55, 1.6), (0.85, 2.9), (1.35, 3.2), (1.6, 3.05), (1.75, 2.8)], [m["frame"]] * 3 + [m["edge"], m["frame"]], 12)
    for k in range(6):
        t = math.tau * (k + 0.5) / 6
        s.stud(V((2.45 * math.cos(t), 2.45 * math.sin(t), 1.75)), V((0, 0, 1)), m["raw"], 0.3, 0.2)
    parts.append(s.build())
    for i, (x, z) in enumerate(((3.1, 3.7), (3.1, -3.7), (-5.7, 0.0))):
        parts += beam(f"toe{i}", m, on(gx, gy - 0.75, gz), on(gx + x, gy - 0.75, gz + z), 1.1, up=UP, ends="none")
        s = Shape(f"pad{i}", Frame(on(gx + x, gy - 1.3, gz + z), UP, (0, 0, 1)))
        wk._turned(s, [(0.0, 0.8), (0.2, 1.05), (1.1, 1.05), (1.3, 0.85)], m["frame"], 8)
        parts.append(s.build())
    parts += chest("rounds", m, on(9.9, FLOOR, 1.6), 3.2, 3.3, 4.0, yaw=6 * e)
    return parts


# --- the cargo net --------------------------------------------------------------------------------------------------------------------------

def sack(name, m, at, half, turn=0.0, mat="canvas"):
    """A full sack lying at `at` (its underside): a flattened, uneven body, its neck tied off with cord. half: half its width, height and length."""
    s, n = Shape(name, Frame(at, UP, (math.sin(turn), 0, math.cos(turn)))), 8
    s.new(1.0)
    rings = []
    for v, k, h in ((-1.0, 0.45, 0.55), (-0.72, 0.88, 0.9), (-0.1, 1.0, 1.0), (0.45, 0.92, 0.92), (0.8, 0.5, 0.62), (0.94, 0.17, 0.3), (1.12, 0.3, 0.42)):
        ring = []
        for i in range(n):
            a = math.tau * i / n
            r = k * wk._rng.uniform(0.93, 1.06)
            ring.append(V((half[0] * r * math.cos(a), half[2] * v, half[1] * (max(0.0, h + r * 0.92 * math.sin(a))))))
        rings.append(s.add(ring, 0.9 if abs(v) < 0.9 else 0.7))
        for i, q in enumerate(rings[-1]):
            s.uv[q] = (v * half[2], 0.8 * half[0] * i)
    for a, b in zip(rings, rings[1:]):
        s.loft(b, a, m[mat], [wk._rng.uniform(0.88, 1.08) for _ in range(n)])
    s.cap(rings[0], m[mat], 0.8)
    s.cap(rings[-1], m[mat], 0.8, back=True)
    return [s.build()]


def bale(name, m, a, b, r, mat="hide"):
    """A rolled bale from a to b (its middle line) with two cords round it."""
    a, b = V(a), V(b)
    s, n, d = Shape(name, Frame(a, b - a)), 9, (b - a).length
    s.new(1.0)
    rings = []
    for u, k in ((0.0, 0.86), (0.05, 1.0), (0.22, 1.0), (0.28, 0.86), (0.34, 1.0), (0.66, 1.0), (0.72, 0.86), (0.78, 1.0), (0.95, 1.0), (1.0, 0.86)):
        q = r * k * wk._rng.uniform(0.98, 1.03)
        rings.append(s.add([(q * math.cos(t), q * math.sin(t), u * d) for t in (math.tau * i / n for i in range(n))], 1.0 if k > 0.9 else 0.7))
        for i, c in enumerate(rings[-1]):
            s.uv[c] = (u * d, 0.7 * r * i)
    for p, q in zip(rings, rings[1:]):
        s.loft(p, q, m[mat], [wk._rng.uniform(0.86, 1.08) for _ in range(n)])
    for ring, back, w in ((rings[0], True, 0.0), (rings[-1], False, d)):
        s.cap(ring, m[mat], 0.75, back=back)
    for u in (0.28, 0.72):
        ring = [V((0.95 * r * x, 0.95 * r * y, u * d)) for x, y in wk._round(n)]
        wk._band(s, m, ring, [V((p.x, p.y, 0)).normalized() for p in ring], V((0, 0, 1)), 0.5, 0.18, m["cord"], stitch=False, closed=True)
    return [s.build()]


def cordline(s, m, pts, r, mat):
    """A cord along a line of points, mitred where it bends."""
    pts = [p for i, p in enumerate(pts) if i in (0, len(pts) - 1) or (pts[i + 1] - p).normalized().dot((p - pts[i - 1]).normalized()) < 0.998]
    s.new(wk._rng.uniform(0.86, 1.08))
    rings, run, a = [], 0.0, (pts[1] - pts[0]).cross(V((0.3, 0.9, 0.3)))
    for i, p in enumerate(pts):
        t = ((pts[min(i + 1, len(pts) - 1)] - p).normalized() + (p - pts[max(i - 1, 0)]).normalized()).normalized()
        a = (a - t * a.dot(t)).normalized()          # carried along, so that it doesn't twist
        b = a.cross(t)
        run += (p - pts[i - 1]).length if i else 0
        ring = s.add([p + (a * math.cos(q) + b * math.sin(q)) * r for q in (math.tau * k / 5 for k in range(5))])
        for k, q in enumerate(ring):
            s.uv[q] = (run, 1.1 * r * k)
        rings.append(ring)
    for p, q in zip(rings, rings[1:]):
        s.loft(q, p, m[mat])


def net(m, heights, xs, zs, low, mat="rope"):
    """A cord net drawn tight over the loads to the deck, a cord at each of xs and zs, a knot where they cross. heights: how high each load is at x, z (or
    under the deck beside it)."""
    fine = lambda v: [a + (b - a) * k / 3 for a, b in zip(v, v[1:]) for k in range(3)] + [v[-1]]  # noqa: E731
    fx, fz = fine(xs), fine(zs)
    nx, nz = len(fx), len(fz)
    edge = lambda i, j: i in (0, nx - 1) or j in (0, nz - 1)  # noqa: E731
    lie = [[low if edge(i, j) else max([low] + [h(x, z) for h in heights]) for j, z in enumerate(fz)] for i, x in enumerate(fx)]
    y = [row[:] for row in lie]
    for _ in range(250):          # what lies on nothing hangs level between its neighbours
        for i in range(1, nx - 1):
            for j in range(1, nz - 1):
                y[i][j] = max(lie[i][j], (y[i - 1][j] + y[i + 1][j] + y[i][j - 1] + y[i][j + 1]) / 4)
    s, at = Shape("net"), lambda i, j: V((fx[i], y[i][j], fz[j]))
    for i in range(0, nx, 3):
        cordline(s, m, [at(i, j) for j in range(nz)], 0.27 if i in (0, nx - 1) else 0.19, mat)
    for j in range(0, nz, 3):
        cordline(s, m, [at(i, j) + UP * 0.12 for i in range(nx)], 0.27 if j in (0, nz - 1) else 0.19, mat)
    for i in range(3, nx - 1, 3):
        for j in range(3, nz - 1, 3):
            s.stud(at(i, j) - UP * 0.12, UP, m[mat], 0.4, 0.44)
    return [s.build()]


def chest(name, m, at, w, h, l, yaw=0.0):
    """The kit's chest with its two straps standing a little further off: on one as small as these the boards' feet come through them."""
    parts, a = crate(name, m, at, w, h, l, yaw=yaw), math.radians(yaw)
    for ob in parts[1:]:
        for v in ob.data.vertices:          # Blender's axes: -x, z, y
            x, z = -v.co.x - at[0], v.co.y - at[2]
            u = x * math.cos(a) - z * math.sin(a)
            if abs(u) > w / 2 - 0.4:
                k = math.copysign(0.2, u)
                v.co.x -= k * math.cos(a)
                v.co.y -= k * math.sin(a)
    return parts


RINGS = ((-6.7, -0.6), (6.4, -0.6), (-6.7, 9.6), (6.4, 9.6))          # the lashing rings in the cabin's floor: x, z


def lashing_rings(m):
    """The four rings in the floor of the hold: a plate, a loop lying in it."""
    s = Shape("lashingrings")
    for x, z in RINGS:
        slab(s, V((x, FLOOR, z)), V((1, 0, 0)), V((0, 0, -1)), 1.9, 1.9, 0.22, m["iron"], m["edge"])
        ring = [V((x + 0.62 * a, FLOOR + 0.42 + 0.2 * b, z + 0.62 * b)) for a, b in wk._round(8)]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            rod(s, p, q, 0.15, m["raw"], 5, ends=False)
    return [s.build()]


def cargo(m):
    """The hold's load: two chests, a cask, a bale and a sack under a net that is tied down to the floor's four rings."""
    parts = chest("chest0", m, (-3.0, FLOOR, 6.4), 4.8, 4.6, 5.2, yaw=3)
    parts += chest("chest1", m, (2.9, FLOOR, 6.7), 4.6, 6.2, 4.4, yaw=-4)
    parts += drum("cask", m, (2.9, FLOOR + 2.7, 2.2), (0, 1, 0), 1.95, 5.4, (0, 0, 1), cradle=0)
    parts += bale("bale", m, (-5.4, FLOOR + 1.6, 1.7), (0.1, FLOOR + 1.6, 1.4), 1.6)
    parts += sack("sack", m, (-3.0, FLOOR + 4.55, 6.3), (1.8, 1.0, 2.4), 0.35)

    def box(cx, cz, hx, hz, top):
        return lambda x, z: top + 0.4 if abs(x - cx) < hx + 0.6 and abs(z - cz) < hz + 0.6 else -99

    def roll(cx, cz, hx, r, y):
        return lambda x, z: y + math.sqrt((r + 0.45) ** 2 - (z - cz) ** 2) if abs(x - cx) < hx + 0.6 and abs(z - cz) < r + 0.45 else -99
    heights = [box(-3.0, 6.4, 2.4, 2.6, FLOOR + 4.6), box(2.9, 6.7, 2.3, 2.2, FLOOR + 6.2), box(2.9, 2.2, 1.9, 1.9, FLOOR + 5.5), roll(-2.65, 1.55, 2.75, 1.6, FLOOR + 1.6),
               box(-3.0, 6.3, 0.9, 1.4, FLOOR + 6.3)]
    x0, x1, z0, z1 = RINGS[0][0] + 0.3, RINGS[1][0] - 0.3, RINGS[0][1] + 0.3, RINGS[2][1] - 0.3
    parts += net(m, heights, [x0 + (x1 - x0) * i / 6 for i in range(7)], [z0 + (z1 - z0) * j / 5 for j in range(6)], FLOOR + 0.35)
    s = Shape("lashings")
    for x, z in RINGS:
        rod(s, (x - math.copysign(0.3, x), FLOOR + 0.35, z + (0.3 if z < 4 else -0.3)), (x, FLOOR + 0.5, z), 0.3, m["rope"], 5)
    parts.append(s.build())
    return parts


# --- the armour: what hangs in the doorways -------------------------------------------------------------------------------------------------

def plank(s, m, a, b, out, width, mat):
    """One of the workshop's boards along the line a to b, its face to out."""
    a, b, out = V(a), V(b), V(out).normalized()
    up = (b - a).normalized()
    out = (out - up * out.dot(up)).normalized()
    wk._slat(s, m, (a + b) / 2, up.cross(out), up, width, (b - a).length, wk._mat(m, mat), whole=True, bend=0.05)


def leaf(name, m, e, corners, n, hooks, odd):
    """A leaf of a doorway for the side e: n laced boards on two forged bars, hung over the rail on iron hooks at the places z hooks, its foot in the
    sill's. odd {index: material}."""
    parts = boards(name, m, *sided(e, *corners), n, "other", odd=odd)
    fl, al, ah, fh = (V(c) for c in corners)
    s = Shape(f"{name}irons")
    for v in (0.12, 0.88):
        a, b = fl.lerp(fh, v), al.lerp(ah, v)
        d = (b - a).normalized() * 0.5
        line = [V((e * (p.x + 1.0), p.y, p.z)) for p in (a - d, a.lerp(b, 0.5), b + d)]
        parts += bent(f"{name}bar{v}", m, line, 1.45, (0, 1, 0), high=0.55)
        for i in range(n):
            s.stud(line[0].lerp(line[2], (i + 0.5) / n) + V((e * 0.3, 0, 0)), V((e, 0, 0)), m["raw"], 0.32, 0.29)
    for z in hooks:
        u = (z - fh.z) / (ah.z - fh.z)
        head, foot = fh.lerp(ah, u), fl.lerp(al, u)
        p = foot.lerp(head, 0.8)
        hook(s, m, e, z, p.x + 1.36, p.y, head.y + 0.5)
    parts.append(s.build())
    return parts


def plates_doorway(m, bone, e):
    """The doorway shut to the shoulders: a leaf before and one behind, their boards standing on the sill, from one leg to the other."""
    k = 1 if e > 0 else 2
    parts = leaf("fore", m, e, ((15.9, -9.1, 8.8), (15.9, -9.1, -2.2), (16.1, 2.4, -2.2), (16.1, 2.9, 5.6)), 5, (4.0, -0.7), {k: "lame"})
    parts += leaf("aft", m, e, ((15.9, -9.1, -2.8), (15.9, -9.1, -15.9), (15.8, 1.5, -11.4), (16.1, 2.3, -2.8)), 6, (-4.4, -8.8), {5 - k: bone["paint"], k - 1: "lame"})
    a, b = V((e * 17.35, -3.4, -1.3)), V((e * 17.35, 0.2, -1.3))          # what one lifts it by
    parts += bent("handle", m, [a - V((e * 0.8, 0.1, 0)), a, b, b - V((e * 0.8, -0.1, 0))], 0.7, (0, 0, 1), "raw")
    return parts + grip("handlecord", m, a.lerp(b, 0.15), a.lerp(b, 0.85), 0.5, 3)


def legs_at(y):
    """Where the legs stand at a height: the z of the front one's middle and of the rear one's."""
    return leg("front", y)[2], leg("rear", y)[2]


def heavy_doorway(m, bone, e):
    """The doorway shut by one curtain of broad lames from leg to leg, lapping downwards, on three iron straps hooked over the rail; under the rail a slit is
    left to look out through."""
    n, lines, outs, down = 8, [], [], (0.0, 0.27, 0.52, 0.77, 1.0)
    for v in down:
        fore, aft = legs_at(3.6 - 12.8 * v)
        line, row = [], []
        for k in range(n + 1):
            u = k / n
            z = fore + 0.5 + (aft - fore - 1.1) * u
            top = rail(min(5.6, max(-10.8, z))).y - 2.5
            line.append(V((e * (15.9 + 0.75 * math.sin(math.pi * u) ** 0.7 + 0.35 * math.sin(math.pi * v)), top + (-9.4 - top) * v, z)))
            row.append(V((e, 0.12 - 0.2 * v, 0.35 * (1 - 2 * u) ** 3)).normalized())
        lines.append(line)
        outs.append(row)
    s = Shape("curtain")
    wk._lames(s, m, lines, "lame", 1, outs=outs, lining="board", thick=0.8, lift=0.6, over=1.0)
    parts = [s.build()]
    parts += bent("curtaintop", m, [p + V((e * 0.35, 0.1, 0)) for p in lines[0]], 1.7, (0, 1, 0))
    s = Shape("curtainirons")
    for u in (0.17, 0.5, 0.83):
        k = int(u * n)
        on = [line[k].lerp(line[k + 1], u * n - k) for line in lines]
        pts = [on[0] + V((e * 1.05, 0, 0))] + [p + V((e * 1.62, -0.8, 0)) for p in on[1:4]] + [on[4] + V((e * 1.62, 0, 0))]
        wk._band(s, m, pts, [V((e, 0, 0))] * 5, V((0, 0, 1)), 1.7, 0.34, m["iron"], stitch=False, deep=0.2)
        for a, b in zip(pts, pts[1:]):
            s.stud(a.lerp(b, 0.42) + V((e * 0.34, 0, 0)), V((e, 0, 0)), m["raw"], 0.46, 0.4, 8)
        hook(s, m, e, pts[0].z, abs(pts[0].x) + 0.3, pts[0].y - 0.9, pts[0].y + 0.6, 1.45)
    parts.append(s.build())
    return parts


def shield(name, m, at, out, r, mats, turn=0.0):
    """A round shield of five boards in an iron rim, a boss in its middle."""
    s = Shape(name, Frame(at, out, (0, 1, 0)))
    ct, st = math.cos(turn), math.sin(turn)
    spin = lambda x, y, w: V((x * ct - y * st, x * st + y * ct, w))  # noqa: E731
    dome = lambda x, y: 0.16 * r * (1 - x * x - y * y)  # noqa: E731
    edge = (-0.97, -0.6, -0.2, 0.2, 0.6, 0.97)
    for i, (a, b) in enumerate(zip(edge, edge[1:])):
        s.new(wk._rng.uniform(0.8, 1.1))
        h = [(x, 0.96 * math.sqrt(max(0.05, 1 - x * x))) for x in (a + 0.02, (a + b) / 2, b - 0.02)]
        pts, lift = [(x, -y) for x, y in h] + [(x, y) for x, y in h[::-1]], 0.08 * (i % 2)
        lo = s.add([spin(x * r, y * r, dome(x, y) - 0.25 + lift) for x, y in pts], 0.8)
        hi = s.add([spin(x * r, y * r, dome(x, y) + 0.22 + lift) for x, y in pts])
        mid = s.add([spin(h[1][0] * r, 0, dome(h[1][0], 0) + 0.3 + lift)])[0]
        c = wk._mat(m, mats[i % len(mats)])
        s.loft(lo, hi, c, 1.05)
        s.cap(lo, c, 0.7, back=True)
        for p, q in zip(hi, hi[1:] + hi[:1]):
            s.face((p, q, mid), c)
    ring = [spin(r * math.cos(a), r * math.sin(a), 0) for a in (math.tau * i / 16 for i in range(16))]
    wk._band(s, m, ring, [p.normalized() for p in ring], V((0, 0, 1)), 0.95, 0.24, m["iron"], stitch=False, closed=True, deep=0.25)
    wk._turned(s, [(0.2, 1.45), (0.75, 1.4), (1.25, 0.95), (1.5, 0.35)], [m["iron"], m["edge"], m["iron"]], 10)
    for i in range(6):
        a = math.tau * (i + 0.5) / 6
        s.stud(spin(0.8 * r * math.cos(a), 0.8 * r * math.sin(a), 0.4), V((0, 0, 1)), m["raw"], 0.26, 0.3)
    return [s.build()]


def tied(name, m, p, along, r=1.05, length=1.6):
    """A few turns of cord round a bar at p, where a board is lashed to it."""
    d = V(along).normalized() * (length / 2)
    return grip(name, m, V(p) - d, V(p) + d, r, 2)


def scrap_left(m, bone):
    """What a crew hangs up for itself, on the left: two boards leaning in the sill's hook, one further back, a round shield on the rail."""
    way, s = rail(0) - rail(-1), Shape("props")
    plank(s, m, (15.5, -9.3, 6.4), (17.3, 6.6, 4.3), (1, 0.1, 0), 2.1, "lame")
    plank(s, m, (15.6, -9.3, 4.0), (17.4, 4.7, 2.3), (1, 0.1, 0), 2.0, "other")
    plank(s, m, (15.5, -9.3, -9.0), (17.2, 6.3, -7.4), (1, 0.1, 0), 2.1, bone["paint"])
    for i in s.f[-2][0]:          # the second of its three chips lies half over the first: a little off it
        s.v[i].x += 0.06
    parts = [s.build()]
    for i, z in enumerate((4.4, -7.6)):
        parts += tied(f"lash{i}", m, rail(z) + V((0.55, 0, 0)), way, 1.35, 1.5)
    parts += shield("shield", m, (17.5, 0.9, -2.6), (1, 0.08, 0.05), 3.7, ("lame", "other"), 0.3)
    s = Shape("cords")
    for z in (-0.9, -4.1):
        rod(s, rail(z) + V((0.6, 0.3, 0)), (17.7, 3.9, z * 0.9 - 0.2), 0.24, m["rope"], 5)
    parts.append(s.build())
    for i, z in enumerate((-0.9, -4.1)):
        parts += tied(f"cord{i}", m, rail(z), way, 0.95, 0.9)
    return parts


def scrap_right(m, bone):
    """And on the right: a tall shield of three boards beside the pilot, two long boards lashed across the rear half."""
    field = ((16.7, -7.4, 5.2), (16.7, -7.8, -1.0), (17.1, 4.0, -0.8), (17.1, 4.5, 4.4))
    turn = lambda x, y, z: V((-x, y, z))  # noqa: E731
    parts = boards("tower", m, *sided(-1, *field), 3, "lame", odd={1: m["other"]})
    for v in (0.2, 0.82):
        a, b = V(field[0]).lerp(V(field[3]), v), V(field[1]).lerp(V(field[2]), v)
        parts += bent(f"towerbar{v}", m, [turn(p.x + 0.95, p.y, p.z) for p in (a, b)], 1.3, (0, 1, 0), high=0.55)
    s = Shape("towerirons")
    for z in (3.3, 0.4):
        hook(s, m, -1, z, 18.4, 1.6, 4.4, 1.1)
    parts.append(s.build())
    s = Shape("rearboards")
    plank(s, m, turn(16.9, 1.6, -11.9), turn(16.8, -2.6, -2.9), (-1, 0.05, 0), 2.2, bone["paint"])
    plank(s, m, turn(16.1, -6.4, -15.8), turn(16.2, -5.4, -3.6), (-1, 0, 0), 2.1, "lame")
    parts.append(s.build())
    a, b = V(leg("rear", 0.0)), V(leg("rear", -8.0))
    for i, y in enumerate((1.1, -6.2)):
        parts += tied(f"lash{i}", m, turn(15.0, y, legs_at(y)[1]), turn(*a) - turn(*b), 2.45, 1.5)
    return parts


# --- the armour on the body -----------------------------------------------------------------------------------------------------------------

def collar(m, low, high, trim=1.5):
    """A lame that stands on the plates before the pilots, from one front leg round the front to the other, as high as their shoulders or their chins."""
    def line(y, grow):
        side = [(14.9 + grow, y, 8.4), (14.8 + grow, y, 12.2)]
        return [V((-x, h, z)) for x, h, z in side] + round_front(14.4 + grow, 16.4, 28.0 + grow, y, 14) + [V(p) for p in side[::-1]]
    lines = [line(high, 0.0), line(low, 0.25)]
    outs = [outward(q) for q in lines]
    s = Shape("collar")
    wk._lames(s, m, lines, "lame", 1, outs=outs, lining="board", thick=0.7, lift=0.25, over=0.3)
    for k in (4, 8, -9, -5):          # its feet: forged lugs over the trim below
        p, o = lines[1][k], outs[1][k]
        slab(s, p + o * 0.95 - UP * 0.35, UP.cross(o), UP, 1.5, 3.0, 0.4, m["iron"], m["edge"])
        for v in (0.55, -1.3):
            s.stud(p + o * 1.35 + UP * v, o, m["raw"], 0.36, 0.36)
    edge = [p + o * 0.3 + UP * 0.1 for p, o in zip(lines[0], outs[0])]
    edge[0], edge[-1] = edge[0] - V((0, 0, 0.3)), edge[-1] - V((0, 0, 0.3))
    return [s.build()] + bent("collartrim", m, edge, trim, (0, 1, 0))


def cask_boards(m, bone, e):
    """Boards low on the flank behind the rear leg, hung on the bar under the laced panel: they cover the fuel cask."""
    parts = boards("low", m, *sided(e, (13.1, -11.3, -20.6), (12.0, -10.9, -28.0), (11.7, -5.5, -28.4), (12.8, -5.5, -18.0)), 4, "lame", odd={2 if e > 0 else 0: bone["paint"]})
    parts += bent("lowbar", m, [(e * 13.9, -9.9, -18.9), (e * 13.4, -9.95, -23.4), (e * 12.9, -9.8, -28.6)], 1.45, (0, 1, 0), high=0.6)
    s = Shape("lowhooks")
    for z in (-19.4, -23.2, -27.0):
        t = (-14.8 - z) / 14.0
        at, turns = V((12.7 - 1.3 * t, -4.9 - 0.2 * t, z)), (0.0, 0.9, 1.8, 2.7)
        pts = [at + V((0.85, -2.1, 0))] + [at + V((0.95 * math.cos(a), 0.95 * math.sin(a), 0)) for a in turns]
        outs = [V((1, 0, 0))] + [V((math.cos(a), math.sin(a), 0)) for a in turns]
        wk._band(s, m, [V((e * p.x, p.y, p.z)) for p in pts], [V((e * o.x, o.y, o.z)) for o in outs], V((0, 0, 1)), 1.0, 0.24, m["iron"], stitch=False, deep=0.1)
    parts.append(s.build())
    return parts


TOP = (10.7, 11.4, 12.0, 11.8, 10.3, 8.3, 6.7, 5.5, 4.6)          # how near to the back's middle the second row of belts reaches at each station (x)
FOOT = (0.0, 0.0, 0.0, 0.3, 1.3, 0.4, 0.0, 0.0, 0.0)             # and how much higher than the first row's its foot is there: clear of the doorway's rail


def shell(i, e, n=7):
    """The line of the second row of belts at a station of the back, on the side e from its foot to its upper edge: it lies on the first row there and stands
    clear of its hinges at the foot."""
    zf, yf, zc, yc, w = BACK[i]
    a1, k, out = cut(BACK[i], TOP[i]) * math.pi, shrink(i), []
    for j in range(n + 1):
        u = j / n
        grow, a = (1.75 + 1.35 * (1 - u) ** 1.2) * (0.35 + 0.65 * k), a1 * u
        t = math.sin(a) ** 0.72
        out.append(V((e * (w + grow) * math.cos(a) ** 0.72, yf + (yc + grow - yf) * t + (FOOT[i] - 0.7) * (1 - u) ** 2, zf + (zc - zf) * t)))
    return out


def second_row(m, bone, e, fore):
    """The second row of belts over the flank: broader and thicker than the first, pale where those are, laced to each other, their upper edges under a
    forged bar with a bolt a belt. fore: the half over the doorway, else the one behind it, with the iron strap where the two meet."""
    last = len(TOP) - 1
    lines = [shell(i, e) for i in range(last + 1)]
    s, t = Shape("secondrow"), Shape("secondlaces")
    for i in range(MID) if fore else range(MID, last):
        way, k = (-1 if i < MID else 1), shrink(i)
        lo, hi = (0, MID) if i < MID else (MID, last)
        a = max(lo, i - 1)
        near, j = lines[a:min(hi, i + 2) + 1], i - a
        outs, v, f, c = wk._facing(near), len(s.v), len(s.f), len(near[0])
        wk._lames(s, m, near[j:j + 2], bone["paint"] if i in PALE else "lame", way, thick=1.0 * k, lift=0.9 * k, over=1.5 * k, outs=outs[j:j + 2], lining="board")
        free, held = (j, j + 1) if way < 0 else (j + 1, j)
        if fore and i in PALE:          # its foot a little higher than its neighbours', or their ends would lie in one plane where they lap
            for p in range(v, len(s.v), c):
                s.v[p] += (near[j][1] - near[j][0]).normalized() * 0.07
        if i not in (0, last - 1):          # cords over the free edge, down onto the next belt
            p, q = near[free][3].lerp(near[free][4], 0.4), near[held][3].lerp(near[held][4], 0.4)
            n, d = outs[free][3].lerp(outs[free][4], 0.4).normalized(), (p - q).normalized()
            lace(t, m, p + n * (1.95 * k) + d * (1.45 * k), n, 1.2 * k, 0.95 * k, -d)
            for q in range(f + 4 * (c - 1), f + 5 * (c - 1)):          # that edge's underside slants up into it: level, it would lie in one plane with the next belt's leather
                s.f[q] = (tuple(p - c if p < v + 5 * c else p for p in s.f[q][0]), *s.f[q][1:])
        n = (outs[j][1] + outs[j + 1][1]).normalized()
        s.stud(near[j][1].lerp(near[j + 1][1], 0.5) + n * (1.0 * k), n, m["raw"], 0.62 * k, 0.55 * k, 8)
    parts = [s.build(), t.build()]
    outs = wk._facing(lines)
    if not fore:
        s = Shape("yoke")
        pts = [p + o * 0.55 for p, o in zip(lines[MID], outs[MID])]
        wk._band(s, m, pts, outs[MID], V((0, 0, 1)), 3.4, 0.45, m["iron"], stitch=False, deep=0.6)
        for j in (0, 2, 4, 6):
            s.stud(pts[j].lerp(pts[j + 1], 0.5) + outs[MID][j] * 0.4, outs[MID][j], m["raw"], 0.55, 0.5, 8)
        parts.append(s.build())
    span = range(MID + 1) if fore else range(MID, last + 1)
    top = [lines[i][-1] + outs[i][-1] * (0.75 * shrink(i)) for i in span]
    s = Shape("topbolts")
    for i, p in zip(span, top):
        if fore or i > MID:
            s.stud(p + outs[i][-1] * (0.75 * shrink(i)), outs[i][-1], m["raw"], 0.62 * shrink(i), 0.55, 8)
    parts.append(s.build())
    ends = (1.6, 0.0) if fore else (0.0, 1.2)
    return parts + bent("topbar", m, [top[0] + (top[0] - top[1]).normalized() * ends[0]] * (ends[0] > 0) + top + [top[-1] + (top[-1] - top[-2]).normalized() * ends[1]] * (ends[1] > 0), 2.2, (1, 0, 0), high=0.8)


def cask_lames(m, e):
    """Two broad lames over the fuel cask, behind the rear leg."""
    lines = []
    for x, y, z0 in ((13.2, -5.2, -17.6), (13.9, -8.3, -19.4), (13.5, -11.8, -21.2)):
        lines.append([V((e * (x - 1.2 * u * u), y + 0.3 * u, z0 + (-28.8 - z0) * u)) for u in (0.0, 0.25, 0.5, 0.75, 1.0)])
    s = Shape("casklames")
    wk._lames(s, m, lines, "lame", 1, outs=[[V((e, 0.1 - 0.25 * i, -0.12)).normalized()] * 5 for i in range(3)], lining="board", thick=0.7, lift=0.5, over=0.8)
    for line in lines[:2]:
        for k in (0, 3):
            s.stud(line[k].lerp(line[k + 1], 0.5) + V((e * 0.55, -1.2, 0)), V((e, 0, 0)), m["raw"], 0.45, 0.4, 8)
    return [s.build()]


def brow(m):
    """The visor's two gaps narrowed: a lame hung under its front edge leaves a slit over the collar, and one behind it covers the pilots' heads."""
    s, edge = Shape("brow"), arch(VISOR[0], n=14, grow=-0.35)
    out = [-o for o in outward([V((p.x, 0, p.z)) for p in edge])]
    lines = [[p - UP * 0.15 for p in edge], [V((p.x, min(6.5, p.y - 1.6), p.z)) + o * 0.15 for p, o in zip(edge, out)]]
    wk._lames(s, m, lines, "lame", 1, outs=[out, out], lining="board", thick=0.6, lift=0.2, over=0.2)
    rear = [arch(q, n=14, grow=g) for q, g in ((between(VISOR[1], VISOR[0], 0.16), 1.15), ((12.8, 7.8, 19.9, 14.3, 13.9), 0.7))]
    outs = wk._facing(rear)
    wk._lames(s, m, rear, "lame", 1, outs=outs, lining="board", thick=0.8, lift=0.5, over=1.0)
    for k in (3, 5, 9, 11):
        s.stud(rear[0][k].lerp(rear[1][k], 0.2) + outs[0][k] * 0.7, outs[0][k], m["raw"], 0.5, 0.5, 8)
    return [s.build()]


def perch(stations, x, h):
    """A point h over the first of some stations of the back, x across, and the way the back faces there."""
    p, along, across = surface(stations[0], x), surface(stations[1], x) - surface(stations[0], x), surface(stations[0], x + 0.3) - surface(stations[0], x)
    n = along.cross(across).normalized()
    n = n if n.y > 0 else -n
    return p + n * h, n


def roof(m, e):
    """The gap over a pilot's head shut like the doorways: four laced boards from the visor to the shoulder under two forged straps. Its middle stays open."""
    s, bars, put = Shape("roof"), [], []
    for i, x in enumerate((7.05, 9.23, 11.17, 12.67)):          # a board's width apart along the visor's edge
        (a, over), (b, _) = perch(VISOR[::-1], e * x, 0.45), perch(BACK, e * x, 1.7)
        d = (a - b).normalized()
        a, b = a + d * wk._rng.uniform(1.4, 1.6), b - d * wk._rng.uniform(1.9, 2.1)
        plank(s, m, a, b, over, 2.24, "lame" if i == (1 if e > 0 else 2) else "other")
        put.append((a, b, over))
    for (a, b, o), (c, d, q) in zip(put, put[1:]):
        up, out = (a - b + c - d).normalized(), (o + q).normalized()
        for v in (0.32, 0.68):
            wk._cross(s, (a.lerp(b, v) + c.lerp(d, v)) / 2 + out * (wk.THICK + 0.08), up.cross(out).normalized(), up, out, m["tie"], 1.0)
    for v in (0.13, 0.87):
        line = [a.lerp(b, v) + o * 0.7 for a, b, o in put]
        for p, (_, _, o) in zip(line, put):
            s.stud(p + o * 0.3, o, m["raw"], 0.32, 0.34)
        ends = line[0].lerp(line[1], -0.4), line[-1].lerp(line[-2], -0.4)
        bars += bent(f"roofbar{v}", m, [ends[0]] + line + [ends[1]], 1.35, put[1][0] - put[1][1], high=0.55)
    return [s.build()] + bars


def scrap_body(m, bone):
    """Scrap over what is hit first: boards across the pilot's window and over their head, a sheet over the other shoulder, splints lashed along the shaft where
    the tail begins."""
    s = Shape("windowboards")
    plank(s, m, (-15.0, 3.0, 7.2), (-14.9, 2.7, 17.0), (-1, 0, 0), 2.1, "lame")
    plank(s, m, (-15.4, 5.2, 6.8), (-15.0, 5.0, 14.4), (-1, 0.05, 0), 1.9, bone["paint"])
    t = Shape("windowlashes")
    for x, w, mat in ((-12.0, 2.3, "lame"), (-9.6, 2.1, "other")):          # from the visor to the shoulder
        (a, over), (b, _) = perch(VISOR[::-1], x, 0.35), perch(BACK, x, 1.75)
        d = (a - b).normalized()
        plank(s, m, a + d * 1.8, b - d * 2.4, over, w, mat)
        for p, k in ((a, 0.7), (b, -0.8)):
            lace(t, m, p + d * k + over * 0.55, over, 0.5, 0.95, d)
    parts = [s.build(), t.build()]
    s = Shape("splints")
    a, b = V((0, 13.9, -34.6)), V((0, 9.6, -51.0))
    for e in (-1, 1):
        plank(s, m, a + V((e * 1.75, 0.1, 0)), b + V((e * 1.65, 0.1, 0.8 * e)), (e * 0.75, 0.66, 0), 2.0, "lame" if e > 0 else "other")
    d = (a - b).normalized()
    parts.append(s.build())
    for i, u in enumerate((0.16, 0.5, 0.86)):
        p = a.lerp(b, u) - UP * 0.35
        parts += grip(f"splintcord{i}", m, p + d * 0.8, p - d * 0.8, 2.75, 2)
    (p, out), (q, _) = perch(BACK[1:], 11.0, 1.15), perch(BACK, 11.0, 1.75)          # the sheet, off another machine
    s, up = Shape("sheet"), (q - p).normalized()
    out = (out - up * out.dot(up)).normalized()
    at, right = p.lerp(q, 0.42), up.cross(out)
    slab(s, at, right, up, 5.4, 6.6, 0.4, m["other"], m["edge"], back=True)
    for u, v in ((-2.0, 2.6), (2.0, 2.5), (-2.1, -2.5), (1.9, -2.6)):
        s.stud(at + out * 0.4 + right * u + up * v, out, m["raw"], 0.42, 0.4)
    return parts + [s.build()]


def fits(m, bone):
    """Every mesh of what is fitted, by the end of its name: the function that makes it and its own dice."""
    both = lambda f, *a: f(*a, 1) + f(*a, -1)  # noqa: E731
    return {
        "turret_left": (21, lambda: door_gun(m, bone, 1)), "turret_right": (22, lambda: door_gun(m, bone, -1)), "cargo": (23, lambda: cargo(m)),
        "armour_scrap": (31, lambda: scrap_body(m, bone)), "armour_scrap_left": (32, lambda: scrap_left(m, bone)), "armour_scrap_right": (33, lambda: scrap_right(m, bone)),
        "armour_plates": (41, lambda: collar(m, 1.5, 4.0) + both(cask_boards, m, bone) + both(roof, m)),
        "armour_plates_left": (42, lambda: plates_doorway(m, bone, 1)), "armour_plates_right": (43, lambda: plates_doorway(m, bone, -1)),
        "armour_heavy": (51, lambda: second_row(m, bone, 1, False) + second_row(m, bone, -1, False) + collar(m, 1.5, 4.2, 1.9) + brow(m) + both(cask_lames, m)),
        "armour_heavy_left": (52, lambda: heavy_doorway(m, bone, 1) + second_row(m, bone, 1, True)),
        "armour_heavy_right": (53, lambda: heavy_doorway(m, bone, -1) + second_row(m, bone, -1, True)),
    }
