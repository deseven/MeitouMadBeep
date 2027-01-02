"""What the Scabbard takes beside its stock look, made and written by build.py (make): the armour, whose pieces over the front wheel are a mesh of their
own, and the sidecars. A sidecar is modelled on the right side (-x), its chassis, its axle and what stands on it apart; the left one's meshes are the same
mirrored (_left).

What stands on the chassis is all one maker's: walls of dark laced boards and a front of bone lames, low and round before the passenger, a tall shield
before the gunner, the lid's first boards on the chest. Scabbard.cs has the wheel at SIDE_X, SIDE_Z, the passenger at TUB_SEAT, the gunner at GUN_SEAT and the
gun's foot at GUN_FOOT.
"""
import math

from kits import lacedkit as wk
from kits.lacedkit import Frame, Shape, V, beam, grip, node, seat, seed
from vehicles.scabbard.kit import *  # noqa: F403

IN, OUTER = -4.45, -9.35                       # the tub's walls across: clear of the widest engine and the rider's foot, and of the third wheel
MID = (IN + OUTER) / 2
BACK, FLOOR, RIM = -7.35, -4.4, -0.45          # its rear wall, its floor, the top of its walls
NOSE = [(u, -1.3 * u ** 4, 1.15 * math.copysign(abs(u) ** 1.6, u)) for u in (-1.0, -0.9, -0.72, -0.4, 0.0, 0.4, 0.72, 0.9, 1.0)]        # high to the sides, over spread knees
TUB_SEAT = (MID, -7.0, -6.0)                   # the passenger's seat point: the low pose's soles 2.6 over it
NOSE_AT, NOSE_R = (MID, -4.4, 0.85), 3.85     # its nose is a quarter of a wheel's guard about this point
GUN_SEAT = (MID, -7.0, -4.8)                   # the gunner's: the low pose with the legs drawn in, so deep that a machine gun's barrel passes over the head
GUN_FOOT = (-8.6, 5.8, -7.3)                   # the top of the gun's post in the tub's outer corner, for that barrel to pass the rider's shoulder too
SHIELD = [(u, -1.0 * abs(u) ** 2.8, 0.85 * math.copysign(abs(u) ** 1.7, u)) for u in (-1.0, -0.9, -0.7, -0.38, 0.0, 0.38, 0.7, 0.9, 1.0)]        # round the gunner's knees


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

def plates_fork(m):
    """Four broad bone lames laced over the front wheel and its guard, each wider than the last, turning with them."""
    a = (88, 75, 60, 44, 28)
    return shoulder("skirt", m, (0, AXLE, FRONT), a, (1.95, 2.45, 2.85, 3.15, 3.35), [clear(q) + d for q, d in zip(a, (0.42, 0.74, 0.88, 0.72, 0.5))], 5.0, BROAD, mat=m["bone"], columns=(0.5,), wide=0.34)


def plates(m):
    """Laced boards on the loops before the rider's legs, dark lames over the rear wheel to either side of the bar."""
    parts = []
    for e in (-1, 1):
        s = Shape(f"slats{e}")
        line = [(-4.15, 4.1), (-3.7, 4.55), (-1.12, 4.72)]
        line = [(e * -x, z) for x, z in line]
        line = line if e < 0 else line[::-1]
        wk._rows(s, dict(m, tie=m["light"]), [(x, -4.75, z) for x, z in line], 5.15, "paint", 1, wide=1.12, base=0.08, missing=0.0, swap=0.3, lift=0.0, dent=0.6, roll=4.0, lines=(0.3, 0.72))
        parts.append(s.build())
    a = (72, 90, 110, 130, 150)
    parts += shoulder("rearskirt", m, (0, AXLE, REAR), a, (1.75, 2.1, 2.45, 2.7, 2.9), [clear(q) + d for q, d in zip(a, (0.62, 0.62, 0.72, 0.92, 0.78))], 5.0, BROAD, columns=(0.55,), cord=m["light"], skins={3: "bone"}, wide=0.3)
    return parts


def drape(name, m, centre, line, turns):
    """A hide thrown over a wheel's guard, its sides hanging down past it, its edge as it was cut; line: the hide along the wheel's round [(angle, half
    its width there, how far it lies over the clear line, how far its sides hang)]; turns: the angles of the ropes that hold it."""
    s, n, c = Shape(name), 13, V(centre)
    us = (-1.0, -0.94, -0.84, -0.7, -0.38, 0.0, 0.38, 0.7, 0.84, 0.94, 1.0)
    ragged = [[wk._rng.uniform(-0.32, 0.32) for _ in range(n)] for _ in (0, 1)]
    ends = [[wk._rng.uniform(-2.6, 2.6) for _ in us] for _ in (0, 1)]
    way = 1 if line[-1][0] > line[0][0] else -1

    def at(t, u, more=0.0, end=0.0):
        """A point of it: t from its first edge to its last."""
        a = line[0][0] + (line[-1][0] - line[0][0]) * t
        k = next(k for k in range(len(line) - 1) if (a - line[k + 1][0]) * way <= 1e-6)
        f = (a - line[k][0]) / (line[k + 1][0] - line[k][0])
        half, over, fall = (p + (q - p) * f for p, q in zip(line[k][1:], line[k + 1][1:]))
        q = min(n - 1.001, t * (n - 1))
        jag = ragged[u > 0][int(q)] * (1 - q % 1) + ragged[u > 0][int(q) + 1] * (q % 1)
        fold = math.sin(9.5 * t + (2.0 if u > 0 else 0.4))
        a, side = a + end, abs(u) ** 5
        return c + X * (u * half * (1 + 0.06 * fold * u * u) + more * math.copysign(side, u)) + ray(a) * (clear(a) + over + more * (1 - side)) - (ray(a) * 0.4 + Y * 0.6) * ((fall + jag) * side)
    rows = []
    for i in range(n):
        t = i / (n - 1)
        e = [(ends[0][k] if i == 0 else ends[1][k] if i == n - 1 else 0.0) for k in range(len(us))]
        rows.append([[at(t, u, w, q) for u, q in zip(us, e)] for w in (0.14, 0.0)])
    top, low = ([s.add(r[k], d) for r in rows] for k, d in ((0, 1.0), (1, 0.65)))
    for a, b in zip(top, top[1:]):
        s.loft(b, a, m["pelt"], closed=False)
    for a, b in zip(low, low[1:]):
        s.loft(a, b, m["pelt"], closed=False)
    rim = [[q[0] for q in r] + r[-1][1:] + [q[-1] for q in r[-2::-1]] + r[0][-2:0:-1] for r in (top, low)]
    s.loft(*rim, m["strap"], 1.1)
    parts, ropes = [solid(s.build())], Shape(f"{name}rope")
    fine = [k / 6 - 1 for k in range(13)]
    for q in turns:
        t = (q - line[0][0]) / (line[-1][0] - line[0][0])
        for lean in (-1, 1):
            pts = [at(t + 0.028 * lean * u, u, 0.14 + 0.07 * (lean > 0) * max(0.0, 1 - 4 * abs(u))) for u in fine]
            mid = c + ray(q) * 1.5
            lace(ropes, m, [(p, (p - mid).normalized()) for p in pts], 0.24, 0.13, mat=m["light"])
    return parts + [ropes.build()]


def scrap_fork(m):
    """A hide roped over the front guard."""
    return drape("fronthide", m, (0, AXLE, FRONT), [(84, 1.95, 0.6, 1.0), (74, 2.2, 0.98, 1.6), (62, 2.5, 1.14, 2.3), (44, 2.7, 1.12, 2.8), (27, 2.5, 0.95, 2.2)], (72, 49))


def scrap(m):
    """Two odd boards roped to either loop before the rider's legs, no two alike, a hide over the rear guard."""
    parts = []
    s = Shape("oddboards")
    for x, w, low, high, lean, mat in ((-2.0, 1.25, -5.0, -0.25, 2.5, "plank"), (-3.35, 1.1, -4.4, 0.25, -3.5, "other"), (2.15, 1.15, -4.6, -0.1, -3.0, "paint"), (3.4, 1.3, -5.05, -0.35, 4.0, "plank")):
        up = V((math.sin(math.radians(lean)), 1, 0)).normalized()
        at = V((x, (low + high) / 2, GATE + (0.6 if abs(x) < 3 else 0.72)))          # the inner ones low, for the fork's leg comes by there at full lock
        wk._slat(s, m, at, up.cross(Z), up, w, high - low, m[mat], thick=0.28, whole=True, dent=0.6)
        for y in (high - 0.95, low + 1.0):
            wk._cross(s, at + up * (y - at.y) + Z * 0.36, X, Y, Z, m["light"], 1.15 * w)
    parts.append(s.build())
    return parts + drape("rearhide", m, (0, AXLE, REAR), [(111, 2.35, 0.85, 1.3), (124, 2.5, 1.12, 1.8), (140, 2.6, 1.1, 2.3), (157, 2.4, 0.95, 2.0)], (119, 141))


# --- the sidecars ---------------------------------------------------------------------------------------------------------------------------

def chassis(m):
    """A frame under what stands on it: a bearer from the motorcycle's cradle, a flat bar back from it along either side to the axle; two struts from the
    backbone down to the frame's inner side; a guard over the wheel like the motorcycle's own."""
    parts = beam("sidefront", m, (-0.9, -5.62, 3.55), (OUTER, -5.25, 3.55), 0.85, ends="none") + node("sidecorner", m, (OUTER - 0.1, -5.22, 3.55), 0.85, X, Y, wedge=False)
    parts += flat("sidebar", m, curve([(OUTER, -5.18, 3.2), (OUTER, -5.12, 0.0), (OUTER, -5.05, -5.0), (OUTER, -4.4, -7.4), (OUTER, AXLE, SIDE_Z - 0.05)], 3), [0.8] * 9 + [0.9, 1.05, 1.2, 1.3], 0.42)
    parts += node("sidejoint", m, (OUTER - 0.25, AXLE, SIDE_Z - 0.05), 1.0, X, Y, wedge=False)
    parts += flat("sideinner", m, curve([(IN, -5.18, 3.2), (IN, -5.12, 0.0), (IN, -5.05, -5.0), (IN, -4.4, -7.5), (IN, AXLE, -8.5)], 3), [0.7] * 9 + [0.8, 0.9, 1.0, 1.1], 0.36)
    parts += flat("sidestrut", m, curve([(-0.8, spine(2.95)[0].y, 2.95), (-2.3, 1.55, 2.3), (-3.5, 0.35, 1.45), (-4.3, -0.25, 0.6)], 3), 0.8, 0.4, across=(0.6, 0.8, 0))
    parts += node("sidestruthead", m, (-0.86, spine(2.95)[0].y - 0.1, 2.95), 0.8, X, Y, wedge=False)
    parts += flat("sidestay", m, curve([(-2.3, spine(-6.2)[0].y, -6.2), (-3.3, 0.9, -6.3), (-4.85, -0.3, -6.1)], 3), 0.75, 0.38, across=(0.5, 0.85, 0))
    a = (38, 73, 108, 143)
    parts += shoulder("sideguard", m, (-SIDE_X, AXLE, SIDE_Z), a, [1.46] * 4, [clear(q) + 0.32 for q in a], 4.0, NARROW, columns=(0.23, 0.69), skins={0: "bone", 2: "bone"}, wide=0.2, thick_=0.26, lift=0.18, knots=True)
    for q in (58, 122):
        x = -SIDE_X + (1.55 if q < 90 else 1.6)
        parts += flat(f"sidestay{q}", m, [(x, AXLE + 0.3, SIDE_Z), V((x, AXLE, SIDE_Z)) + ray(q) * (clear(q) - 0.5)], 0.5, 0.2)
    return parts


def axle(m):
    """One long axle from the swing arm's hub out to the third wheel, the ends of the frame's bars in two stirrups on it. A mesh of its own, which Scabbard.cs
    sets lower for the longer forks: the stirrups are high enough for all of them."""
    parts = beam("sideaxle", m, (-2.2, AXLE, -8.62), (-SIDE_X - 0.95, AXLE, SIDE_Z), 0.95, ends="none")
    parts += node("sideroot", m, (-2.42, AXLE, -8.62), 0.8, X, Y, wedge=False) + node("sidecap", m, (-SIDE_X - 0.98, AXLE, SIDE_Z), 0.8, -X, Y, wedge=False)
    for i, (x, z, half) in enumerate(((OUTER, SIDE_Z - 0.05, 0.98), (IN, -8.5, 0.82))):
        line = [(x, AXLE - 0.6, z + half - 0.25), (x, AXLE, z + half), (x, AXLE + 1.35, z + half), (x, AXLE + 1.95, z + half - 0.35), (x, AXLE + 2.1, z), (x, AXLE + 1.95, z - half + 0.35), (x, AXLE + 1.35, z - half), (x, AXLE, z - half), (x, AXLE - 0.6, z - half + 0.25)]
        parts += flat(f"stirrup{i}", m, line, 0.34, 0.8, mat="iron")
    return parts


#       a tub's walls from its front round its back to its front again, closing in a little ahead
WALL = [(IN - 0.3, 3.7), (IN - 0.06, 2.6), (IN, 0.2), (IN, -4.1), (IN - 0.5, -5.2), (IN - 0.65, -6.4), (IN - 1.3, BACK), (OUTER + 1.3, BACK), (OUTER + 0.65, -6.4), (OUTER + 0.5, -5.2), (OUTER, -4.1), (OUTER, 0.2), (OUTER + 0.06, 2.6), (OUTER + 0.3, 3.7)]


def walls(m, name, tops, mats=None, path=WALL, ahead=NOSE_AT[2] + 0.2):
    """Walls of boards along a path, a leather roll on their heads as far as ahead. Returns the line of their heads too."""
    parts, heads = boards(name, m, path, FLOOR - 0.35, tops, 1.62, 0.34, mats, "light", (0.3, 0.74), tied=lambda p: p.x > MID or p.z > -3.8 or p.z < BACK + 0.4)
    ring = [p + o * 0.2 for p, o in heads if p.z < ahead]
    for k, end in ((0, path[0]), (-1, path[-1])):          # on to the front, but not past an end behind
        ring.insert(0 if k == 0 else len(ring), ring[k] + Z * 0.9 if end[1] > 0 else V((end[0], ring[k].y, end[1])))
    parts += rod(f"{name}roll", m, ring, 0.33, "hide", 8, 2)
    return parts, heads


def tub(m):
    """The passenger's: a floor, laced walls, a nose of bone lames over the feet, a cushion, a low back like the rider's."""
    def tops(p):
        d = p.z - NOSE_AT[2]
        return RIM if d <= 0 else NOSE_AT[1] + math.sqrt(max(0.8, (NOSE_R - 0.75) ** 2 - d * d))        # under the nose's edge
    parts, _ = walls(m, "wall", tops, {1: "other", 4: "other", 8: "other", 11: "other", 14: "other", 17: "other"})
    parts += floor(m, "floor", 5.4)
    a = (92, 74, 55, 35, 14)
    parts += shoulder("nose", m, NOSE_AT, a, (2.62, 2.66, 2.66, 2.6, 2.45), [NOSE_R] * 5, 4.0, NOSE, mat=m["bone"], columns=(0.5,), wide=0.32, thick_=0.28, lift=0.22)
    parts += seat("cushion", m, TUB_SEAT, floor=2.5, width=4.0, back=False)
    return parts + rest("tubback", m, (MID, -0.75, TUB_SEAT[2] - 0.64), 1.95, 4.0, 0.0875, "bone", lines=(0.4, 0.78), pad=0.5)


def floor(m, name, front):
    f = Shape(name, Frame((MID, FLOOR - 0.35, -1.6), Y, Z))
    slab(f, [(-1.2, -5.6), (1.2, -5.6), (2.35, -2.6), (2.4, 2.0), (1.8, front), (-1.8, front), (-2.4, 2.0), (-2.35, -2.6)], 0.0, 0.35, m["plank"])
    return [f.build()]


def gun(m):
    """The gunner's: a tub like the passenger's, a tall laced shield before the knees instead of the nose. The outer corner behind is a post like a piece of the
    motorcycle's bar, corded and stayed to the walls, that carries the gun; an ammunition chest hangs on the rear wall beside it."""
    x, top, z = GUN_FOOT
    tops = lambda p: RIM + 1.75 * min(1.0, max(0.0, (p.z + 0.6) / 4.2)) ** 1.4  # noqa: E731
    parts, inner = walls(m, "gunwall", tops, {2: "other", 6: "other", 9: "other"}, WALL[:7] + [(-7.7, BACK)], ahead=3.0)
    q, _ = walls(m, "gunside", tops, {1: "other", 4: "other"}, [(OUTER + 0.6, -6.35)] + WALL[9:-1] + [(OUTER + 0.12, 3.6)], ahead=3.0)
    parts += q + floor(m, "gunfloor", 5.2)
    a = (21, 13, 5, -3.5, -11.5)
    c, r = V((MID, -2.0, -8.0)), 12.65
    parts += shoulder("shield", m, c, a, (2.25, 2.42, 2.46, 2.46, 2.32), [r] * 5, 1.8, SHIELD, mat=m["bone"], columns=(0.5,), wide=0.34, thick_=0.28, lift=0.24)
    parts += rod("shieldroll", m, [c + X * (u * 2.25) + ray(a[0]) * (r + v + 0.14) for u, v, _ in SHIELD], 0.3, "hide", 8, 1)
    parts += seat("gunseat", m, GUN_SEAT, floor=2.5, width=4.0, back=False) + rest("gunback", m, (MID, -0.75, GUN_SEAT[2] - 0.64), 1.95, 4.0, 0.0875, "bone", lines=(0.4, 0.78), pad=0.5)
    # The post.
    foot, d = V((x + 0.42, -4.7, z + 0.2)), V((-0.42, top + 4.7, -0.2))
    p = Shape("gunpost", Frame(foot, d, Z))
    p.new(1.0)
    rings = [p.add([(u * 0.64 * k, v * 0.7 * k, w) for u, v in OVAL[::-1]]) for w, k in ((0.0, 1.0), (5.0, 1.0), (d.length - 0.7, 0.97))]
    for k in range(8):
        for q, w in zip(rings, (0.0, 5.0, d.length - 0.7)):
            p.uv[q[k]] = (w, 0.75 * k)
    for i, j in zip(rings, rings[1:]):
        p.loft(i, j, m["bar"])
    parts.append(solid(p.build()))
    on = lambda y: foot + d * ((y - foot.y) / d.y)  # noqa: E731
    for i, (y0, y1, n) in enumerate(((-0.75, 0.6, 4), (4.0, 4.7, 2))):
        parts += [grip(f"postcord{i}", dict(m, cord=m["light"]), tuple(on(y0)), tuple(on(y1)), 0.86, n)[0]]
    s = Shape("gunring", Frame((x, top, z), Y, Z))
    wk._turned(s, [(-1.0, 0.85), (-0.85, 1.0), (-0.42, 1.05), (-0.36, 1.62), (-0.08, 1.62), (0.0, 1.5)], m["iron"], 14)
    for k in range(6):
        q = math.tau * (k + 0.5) / 6
        s.stud(V((1.25 * math.cos(q), 1.25 * math.sin(q), 0.0)), V((0, 0, 1)), m["raw"], 0.17, n=6)
    parts.append(s.build())
    for i, (y, foot_) in enumerate(((3.7, (-8.62, -0.35, -5.75)), (3.7, (-5.7, -0.35, BACK + 0.1)))):
        a, b = on(y), V(foot_)
        a = a + (b - a).normalized() * 0.5
        parts += flat(f"poststay{i}", m, curve([a, (a + b) / 2 + (X * (b.x - a.x) + Z * (b.z - a.z)).normalized() * 0.25, b], 3), 0.72, 0.34, across=(0, 0.4, 1) if i else (1, 0.4, 0))
    return parts + chest(m, "gunchest", (-6.25, -0.75, BACK - 1.25), 2.7, 2.1, 1.6)


def chest(m, name, at, w, h, l):
    """An ammunition chest of planks on the rear wall, iron at its edges, a lid under two straps that go over the wall."""
    x, y, z = at
    s = Shape(name, Frame((x, y - h / 2, z), Y, Z))
    box = lambda a, b: [(-a, -b), (a, -b), (a, b), (-a, b)]  # noqa: E731
    slab(s, box(w / 2, l / 2), 0.0, 0.74 * h, m["plank"], rim=m["iron"], cut=0.12)
    s.new(1.05)
    slab(s, box(w / 2 + 0.1, l / 2 + 0.1), 0.76 * h, h + 0.1, m["plank"], rim=m["iron"], cut=0.14)
    parts = [s.build()]
    for i, e in enumerate((-0.29, 0.29)):
        k, b, t = x + e * w, z - l / 2 - 0.12, y + h / 2 + 0.12
        pts = [(k, y - h / 2 + 0.1, b), (k, y + 0.3 * h, b - 0.03), (k, t, b + 0.12), (k, t, z + l / 2 - 0.1), (k, t + 0.6, z + l / 2 + 0.28), (k, t + 1.0, z + l / 2 + 0.4)]
        outs = [-Z, -Z, (Y - Z).normalized(), Y, (Y - Z).normalized(), -Z]
        parts += band(f"{name}strap{i}", m, [V(p) for p in pts], outs, 0.55, X, closed=False, rivet=1)
    return parts


def cargo(m):
    """The chest: the tub's walls closed in front, a lid of lames that lap toward the back, the first two in bone, laced to each other and strapped down; on it a
    pack and a roll under ropes."""
    y = 0.05
    path = [(IN - 1.55, 4.95), (IN - 0.3, 4.1), (IN - 0.06, 2.6), (IN, 0.2), (IN, -5.3), (IN - 0.45, -6.6), (IN - 1.3, BACK), (OUTER + 1.3, BACK), (OUTER + 0.45, -6.6), (OUTER, -5.3), (OUTER, 0.2), (OUTER + 0.06, 2.6), (OUTER + 0.3, 4.1), (OUTER + 1.55, 4.95), (IN - 1.55, 4.95)]
    parts, _ = boards("chestwall", m, path, FLOOR - 0.35, y, 1.62, 0.34, {2: "other", 5: "other", 9: "other", 12: "other", 15: "other"}, "light", (0.3, 0.74),
                      tied=lambda p: p.x > -9.2 or p.z > -5)            # not where the wheel stands
    parts += floor(m, "chestfloor", 6.4)
    zs = (5.75, 3.55, 1.35, -0.85, -3.05, -5.25, -7.75)
    halves, rise = (1.9, 2.5, 2.62, 2.62, 2.56, 2.34, 1.75), (0.75, 1.0, 1.1, 1.1, 1.1, 1.05, 0.8)
    us = (-1.0, -0.94, -0.72, -0.38, 0.0, 0.38, 0.72, 0.94, 1.0)
    at = lambda u, h, k, z: V((MID + u * h, y - 0.12 + k * (1 - abs(u) ** 2.6), z))  # noqa: E731
    lines = [[at(u, h, k, z) for u in us] for z, h, k in zip(zs, halves, rise)]
    outs = [[(Y + X * (1.3 * math.copysign(abs(u) ** 2.2, u))).normalized() for u in us] for _ in zs]
    s = Shape("lid")
    wk._lames(s, m, lines, "lame", 1, outs=outs, thick=0.28, lift=0.22, over=0.45, crown=0.05, lining="board", mats={0: "bone", 1: "bone"})
    for line, back in ((lines[0], False), (lines[-1], True)):
        s.cap(s.add(line, 0.75), m["board"], back=back, holes=[])
    for z, h, k in [q for q in zip(zs, halves, rise) if q[0] in (3.55, -0.85, -3.05, -5.25)]:        # the strap holds the joint between
        for e in (-0.42, 0.42):
            p = at(e, h, k, z - 0.12)
            wk._cross(s, p + Y * 0.6, Z, X, (Y + X * (0.25 * e)).normalized(), m["light"], 0.75)
    parts.append(s.build())
    lid, wall = surface(parts[-1]), surface(parts[0])

    def over(z, shares):
        """Points on the lid at z, at these shares of its half width [(point, the way it faces)]."""
        ways = [(at(0.985 * u, 2.62, 1.1, z), (Y + X * (1.3 * math.copysign(abs(u) ** 2.2, u))).normalized()) for u in shares]
        return [(lid(p + o * 2, -o) or p + o * 0.5, o) for p, o in ways]

    def down(e, z, heights):
        """Points on the wall of the side e."""
        return [(wall(V((MID + e * 6, v, z)), X * -e) or V((MID + e * 2.8, v, z)), X * e) for v in heights]
    z = 1.75                                           # a strap over the lid and down the walls between two joints of the boards, a buckle on it
    line = down(-1, z, (-1.9, -0.5)) + over(z, us) + down(1, z, (-0.5, -1.9))
    parts += band("lidstrap", m, [p for p, _ in line], [o for _, o in line], 0.85, Z, closed=False)
    parts += node("buckle", m, line[0][0] + Y * 0.45 - X * 0.2, 0.5, -X, Y, wedge=False, mat="raw")
    # The load: a pack of canvas, a hide roll across behind it, both under ropes, the pack's down to a ring on either wall.
    ropes = Shape("loadrope")
    r, c = 0.88, V((MID, y + 1.62 + 0.55, -5.45))
    s = Shape("roll", Frame(c, X, Y))
    wk._turned(s, [(-2.35, 0.3), (-2.42, 0.42), (-2.3, 0.62), (-2.42, r - 0.06), (-2.2, r), (-1.35, r), (-1.2, r - 0.12), (-1.05, r), (1.05, r), (1.2, r - 0.12), (1.35, r), (2.2, r), (2.42, r - 0.06), (2.3, 0.62), (2.42, 0.42), (2.35, 0.3)], m["hide"], 12)
    parts.append(s.build())
    for e in (-1.2, 1.2):
        ring = [(c + X * e + (Y * math.sin(a) + Z * math.cos(a)) * (r - 0.05), Y * math.sin(a) + Z * math.cos(a)) for a in (math.tau * k / 10 for k in range(10))]
        lace(ropes, m, ring + ring[:1], 0.24, 0.14, closed=True, mat=m["light"])
    s, low, mid, tied = Shape("pack"), y + 0.62, -1.5, (-2.5, -0.35)       # the ropes clear of the steps between the lid's lames
    s.new(1.0)

    def pack(q, z, more=0.0):
        """A point of the pack at z, q round it (0: its right foot, 1: its left one): soft, drawn in by its ropes."""
        t = (z - mid) / 2.45
        k = max(0.05, 1 - abs(t) ** 5) ** 0.4 * (1 - 0.11 * max(math.exp(-((z - w) / 0.33) ** 2) for w in tied))
        a = math.pi * (1.13 - 1.26 * q)
        ex = lambda v: math.copysign(abs(v) ** 0.62, v)  # noqa: E731
        o = V((math.cos(a), 0.8 * math.sin(a), 0))
        return V((MID, low, z)) + V((ex(math.cos(a)) * 1.95 * k, 0.55 + ex(math.sin(a)) * (1.28 if q % 1 else 0.6) * k * (1 + 0.05 * math.sin(3 * z + 4 * q)), 0)) + o * more, o
    rows = [s.add([pack(k / 10, mid + 2.42 * t)[0] for k in range(11)]) for t in (-1.0, -0.96, -0.84, -0.56, -0.41, -0.26, 0.0, 0.32, 0.475, 0.63, 0.84, 0.96, 1.0)]
    for a, b in zip(rows, rows[1:]):
        s.loft(b, a, m["tarp"])
    s.cap(rows[0], m["tarp"], back=True)
    s.cap(rows[-1], m["tarp"])
    parts.append(solid(s.build()))
    for w in tied:
        lines = [over(w, (e * 0.82, e * 0.95, e)) + down(e, w, (-0.4, -1.0)) for e in (-1, 1)]
        lace(ropes, m, lines[0][::-1] + [pack(k / 12, w, 0.02) for k in range(1, 12)] + lines[1], 0.26, 0.14, mat=m["light"])
        for e, line in zip((-1, 1), lines):
            parts += node(f"ring{e}", m, line[-1][0] - Y * 0.12, 0.36, X * e, Y, wedge=False, mat="iron")
    lace(ropes, m, [pack(0.5, w, 0.09 if 0 < k < 6 else 0.02) for k, w in enumerate((mid - 2.35, mid - 2.05, tied[0], mid, tied[1], mid + 2.05, mid + 2.35))], 0.26, 0.14, mat=m["light"])
    return parts + [ropes.build()]


def make(m, write, hide):
    seed(7)
    write("armour_plates_fork", plates_fork(m))
    seed(8)
    write("armour_plates", plates(m))
    hide("armour_plates_fork", "armour_plates")
    seed(12)
    write("armour_scrap_fork", scrap_fork(m))
    write("armour_scrap", scrap(m))
    hide("armour_scrap_fork", "armour_scrap")
    seed(9)
    made = {"sidecar": chassis(m), "tub": tub(m), "axle": axle(m)}
    made["tub"] = made.pop("tub")        # after the axle, with which the icons show it
    seed(10)
    made["gun"] = gun(m)
    seed(11)
    made["cargo"] = cargo(m)
    for name, parts in {**made, **{f"{name}_left": mirrored(parts) for name, parts in made.items()}}.items():
        write(name, parts)
        if name.split("_")[0] in ("tub", "gun", "cargo"):
            hide(name)                   # one of the three at a time
