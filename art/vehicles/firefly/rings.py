"""The Firefly's rings, the beam that carries them, and the rotors in them."""
import math

from mathutils import Vector

from common import formkit as fk
from common.blendkit import hull
from common.formkit import prism, revolve
from vehicles.firefly.form import (BEAM_Y, HOOPS, HULL, LINER_R, LIP, LIP_R, LIP_Y, RING_FOOT, RING_X, RING_Z, V, WALL_R, block, cable, gland, half_width, painted, rng,
                                   sign, sill, slab)
from vehicles.firefly.look import along, girder, hoop, hoop_rivets, panel, rivets, shade


def rp(side, r, y, a):
    """The point at radius r, height y and angle a of a side's ring."""
    t = math.radians(a)
    return (side * (RING_X + r * math.cos(t)), y, RING_Z + r * math.sin(t))


def rn(side, a, up=0.0):
    """The direction outward from a ring's axis at angle a, tilted up."""
    t = math.radians(a)
    return tuple(V((side * math.cos(t), up, math.sin(t))).normalized())


STRAPS = tuple(range(0, 360, 45))


def ring(m, add, side):
    """One ring: a fat rolled lip on eight plates of wall between eight straps that end under it, a hoop round its foot, a smooth wall inside."""
    n = f"r{side}"
    n_seg = 48
    lip = [(LIP_R + LIP * math.cos(math.radians(a)), LIP_Y + LIP * math.sin(math.radians(a))) for a in range(-70, 206, 25)]
    # Rolled in quarters, their joints under the struts' shoes.
    for q in range(4):
        rows = [[rp(side, r, y, 90 * q + 90 * i / 12) for i in range(13)] for r, y in lip]
        add(painted(fk.grid(f"{n}lip{q}", rows, m["paint"], 0, outward=(side * RING_X, 2, RING_Z)), (0.88, 0.94)))
    for k, a0 in enumerate(STRAPS):
        def wall(u, v, a0=a0):
            return rp(side, WALL_R + 0.25 - 0.4 * v, 12.4 - 6.4 * v, a0 + 45 * u)
        add(panel(f"{n}wall{k}", wall, (0, 0.17, 0.5, 0.83, 1), 3, m["paint"], rng, 0, (side * RING_X, 9, RING_Z)))
    way = [(lambda u, v, a=360 * i / n_seg: rp(side, WALL_R - 0.2 + v, RING_FOOT + 1.4 + u, a)) for i in range(n_seg)]
    add(hoop(n + "foot", way, m["iron"]))
    add(rivets(n + "foot_rivets", hoop_rivets(way, pitch=5.0), m["iron"]))
    # The wall inside and the ring's underside.
    ways = [i / n_seg for i in range(n_seg + 1)]
    inner = ((WALL_R, RING_FOOT), (LINER_R + 0.5, RING_FOOT), (LINER_R, RING_FOOT + 0.6), (LINER_R, 9.4), (LINER_R, LIP_Y + 0.4))
    rows = [[rp(side, r, y, 360 * i / n_seg) for i in range(n_seg)] for r, y in inner]
    ob = fk.grid(n + "liner", rows, m["steel"], 0, closed=True, outward=(side * RING_X, 60, RING_Z))
    turn_in(ob, side)
    add(ob)
    for a in STRAPS:
        path = [(WALL_R - 0.1, 6.2, 0.0), (WALL_R + 0.1, 9.0, 0.0), (WALL_R + 0.15, 10.9, 0.0), (LIP_R + LIP * 0.62, LIP_Y - LIP * 0.76, -30.0)]
        pts = [rp(side, r, y, a) for r, y, _ in path]
        ns = [V(rn(side, a)) * math.cos(math.radians(t)) + V((0, math.sin(math.radians(t)), 0)) for _, _, t in path]
        t = math.radians(a)
        way = along(pts, ns, (-side * math.sin(t), 0, math.cos(t)))
        add(hoop(f"{n}strap{a}", way, m["iron"], closed=False, scale=0.8))
        add(rivets(f"{n}strap_rivets{a}", hoop_rivets(way, closed=False, scale=0.8, pitch=2.6, keep=lambda p: p.y > 7.2), m["iron"]))


def turn_in(ob, side):
    """Turns a ring's inner surface so that it faces its axis and its underside down."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        x, y, z = -c.x, c.z, c.y
        want = Vector((side * RING_X - x, 0, RING_Z - z)).normalized() if y > RING_FOOT + 0.1 else Vector((0, -1, 0))
        n = Vector((-f.normal.x, f.normal.z, f.normal.y))
        if n.dot(want) < 0:
            f.normal_flip()
    bm.to_mesh(ob.data)
    bm.free()


# --- the beam -----------------------------------------------------------------------------------------------------------------------------

def beam(m, add):
    """The beam across from hub to hub, deepest at its root in the batteries' hood, a flange on the hood either side; in each ring three equal
    struts go on from the hub to the lip, and a motor stands in their middle with the rotor under it."""
    for side in (-1, 1):
        n = f"b{side}"
        stops = [((side * x, y, RING_Z), w, h) for x, y, w, h in ((4.0, 15.4, 8.4, 6.6), (10.0, 15.5, 7.6, 5.8), (RING_X, BEAM_Y, 4.6, 4.0))]
        add(girder(n, stops, (0, 0, 1), (0, 1, 0), m["iron"], 0.55))
        # Its cover plate, riveted on.
        pts = [(side * 6.4, 18.55, RING_Z), (side * 10.0, 18.4, RING_Z), (side * (RING_X - 3.6), 17.75, RING_Z)]
        way = along(pts, [(0, 1, 0)] * 3, (0, 0, 1))
        add(hoop(f"{n}cover", way, m["iron"], closed=False))
        add(rivets(f"{n}cover_rivets", hoop_rivets(way, closed=False), m["iron"]))
        # The flange where it leaves the hood.
        flange = [(z, y) for z, y in ((-5.6, -3.1), (-4.6, -4.1), (4.6, -4.1), (5.6, -3.1), (5.6, 3.1), (4.6, 4.1), (-4.6, 4.1), (-5.6, 3.1))]
        add(prism(f"{n}flange", (side * 7.7, 15.4, RING_Z), (side, 0, 0), flange, 0.7, m["iron"]))
        add(rivets(f"{n}flange_bolts", [((side * 8.4, 15.4 + y, RING_Z + z), (side, 0, 0)) for z in (-4.7, 4.7) for y in (-2.4, 0, 2.4)], m["steel"], 0.5, 0.45, 6))
        for a in (0, 90, 270):
            t = math.radians(a)
            across = (-side * math.sin(t), 0, math.cos(t))
            add(girder(f"{n}strut{a}", [(rp(side, 2.0, BEAM_Y - 0.1, a), 3.4, 3.2), (rp(side, LIP_R - 0.4, BEAM_Y + 0.2, a), 2.6, 2.4)], across, (0, 1, 0), m["iron"], 0.4))
            foot = V(rp(side, LIP_R, LIP_Y + LIP + 0.5, a))
            out = V(rn(side, a))
            add(slab(f"{n}shoe{a}", [tuple(foot + V(across) * (e * w) + out * r + V((0, y, 0))) for e in (-1, 1) for w, r, y in ((2.1, -1.9, 0), (2.1, 1.9, -0.4), (1.7, -1.6, 1.2), (1.7, 1.4, 1.0))]
                     + [tuple(foot + V(across) * (e * 2.1) + out * r + V((0, -1.4, 0))) for e in (-1, 1) for r in (-1.9, 1.9)], m["iron"], 0.25))
            add(rivets(f"{n}shoe_bolts{a}", [(tuple(foot + V(across) * (e * 1.15) + out * 0.2 + V((0, 1.05, 0))), (0, 1, 0)) for e in (-1, 1)], m["steel"], 0.45, 0.45, 6))
        motor_case(m, add, side)
        # The lugs that hold the ring's foot to the barrel's two middle hoops, so that it can't swing.
        for z in (HOOPS[3], HOOPS[4]):
            x0 = half_width(HULL, z, 5.6) - 0.3
            x1 = RING_X - math.sqrt(WALL_R ** 2 - (z - RING_Z) ** 2) + 0.4
            add(block(f"{n}lug{z}", (min(side * x0, side * x1), 4.7, z - 1.3), (max(side * x0, side * x1), 7.3, z + 1.3), m["iron"], 0.35))


def motor_case(m, add, side):
    """What a rotor's motor is in, upright: a cast case, its flange on the beam's and the struts' backs, ribs on it for cooling and on its end bell, a cap
    on the bearing. Its terminals are in a box between the beam and the strut ahead, its cable lies along the beam's front to the hood."""
    n, (x, y, z) = f"b{side}", (side * RING_X, 12.3, RING_Z)
    bell = [(5.8, 3.7), (7.0, 3.2), (7.7, 2.0), (7.9, 0.6)]
    add(revolve(f"{n}case", (x, y, z), (0, 1, 0), [(0, 1.6), (0.1, 2.6), (1.0, 3.6), (4.6, 3.8), (4.7, 4.5), (5.7, 4.5), *bell], m["iron"], 18))
    add(rivets(f"{n}case_bolts", [((x + 4.15 * math.cos(b), 18.0, z + 4.15 * math.sin(b)), (0, 1, 0)) for b in (math.tau * (k + 0.5) / 8 for k in range(8))], m["steel"], 0.42, 0.4, 6))

    def rib(name, a, half, points):
        """A rib square to the case: points [(radius, height)], half its thickness."""
        t = V(rn(side, a)).cross(V((0, 1, 0))) * half
        add(hull(name, [tuple(V(rp(side, r, h, a)) + t * e) for r, h in points for e in (-1, 1)], m["iron"], 0))
    # None at 180, where the beam's cover plate ends at the bell.
    for a in (0, 45, 90, 135, 225, 270, 315):
        rib(f"{n}bell_rib{a}", a, 0.24, [(1.2, y + 7.6), (1.2, y + 8.1), *((r + 0.26, y + h + 0.22) for h, r in bell[2::-1]), (3.9, y + 5.6)])
    for a in (32, 45, 58, 228, 241, 302, 315, 328):
        rib(f"{n}case_rib{a}", a, 0.18, [(3.5, y + 1.3), (3.5, y + 4.72), (4.3, y + 4.72), (4.3, y + 1.9)])
    add(revolve(f"{n}case_cap", (x, y, z), (0, 1, 0), [(7.6, 1.5), (8.3, 1.45), (8.5, 1.2), (8.55, 0.3)], m["steel"], 12))
    # Its place in the corner: the beam's front face is 2.65 from its middle there, the case's side 3.8 from its axis.
    inner, outer, low, high = RING_X - 1.9, RING_X - 4.6, 14.0, 16.5
    add(block(f"{n}terminals", (min(side * inner, side * outer), low, z + 2.75), (max(side * inner, side * outer), high, z + 5.2), m["iron"], 0.18))
    lid = [(side * (RING_X - 3.35) + e * 1.1, h, z + 4.1 + q * 0.95) for e in (-1, 1) for q in (-1, 1) for h in (high - 0.05, high + 0.25)]
    add(slab(f"{n}terminal_lid", lid, m["steel"], 0.08))
    sign(f"{n}sign", m, add, lambda a, b, v: (side * (RING_X - 3.35) - a, high + 0.25 + v, z + 4.1 + b), 0.7)

    def front(d, h, out=0.35):
        """A point before the beam's front face, d from the vehicle's middle and h up."""
        return side * d, h, z + 3.8 - 1.5 * (d - 10.0) / (RING_X - 10.0) + out
    # Over the ring's lip, which comes up to 16.6 through the beam.
    way = [front(8.5, 16.6, 0.62), front(10.3, 17.05), front(16.8, 17.0), front(22.4, 16.4)]
    add(gland(f"{n}gland", m, way[0], (side, 0, 0), 0.45))
    add(cable(f"{n}cable", m, [*way, front(RING_X - 6.2, 16.0), (side * (RING_X - 5.3), 15.4, z + 3.6), (side * (RING_X - 4.5), 15.35, z + 3.9)]))
    add(gland(f"{n}terminal_gland", m, (side * (RING_X - 4.6), 15.35, z + 3.9), (-side, 0, 0), 0.45))
    cleat = ((-0.95, -0.4), (0.5, -0.4), (0.5, 0.2), (0.25, 0.42), (-0.25, 0.42), (-0.5, 0.2), (-0.95, -0.2))
    for d, c in enumerate(V(p) for p in way[1:]):
        add(slab(f"{n}cleat{d}", [tuple(c + V((e * 0.35, h, q))) for e in (-1, 1) for h, q in cleat], m["iron"], 0))


# --- the rotors ---------------------------------------------------------------------------------------------------------------------------

def build_rotor(m, turn, reach):
    """A rotor about its hub: five broad blades on a boss. turn 1 is the left one, which goes from ahead (+z) towards the left (+x); -1 its mirror
    image. A blade's thick rounded edge goes ahead and stands higher, the thin one trails."""
    parts = [revolve("boss", (0, -1.7, 0), (0, 1, 0), [(0, 1.4), (0.3, 2.6), (2.4, 2.9), (3.1, 2.3), (3.6, 1.6)], m["iron"], 14)]
    section = ((0.40, -0.30), (0.46, 0.02), (0.38, 0.34), (0.08, 0.40), (-0.54, 0.08), (-0.54, -0.06), (0.10, -0.26))
    for i in range(5):
        a = math.tau * i / 5
        rows = [[] for _ in section]
        for r, chord, pitch in ((2.2, 3.0, 36), (4.6, 5.2, 30), (reach * 0.72, 6.4, 22), (reach, 5.6, 17)):
            p = math.radians(pitch)
            for row, (c, t) in zip(rows, section):
                c, t = c * chord, t * (1.35 - 0.5 * r / reach)
                ahead, y = c * math.cos(p) - t * math.sin(p), c * math.sin(p) + t * math.cos(p)
                row.append((r * math.cos(a) + turn * ahead * math.sin(a), y, r * math.sin(a) - turn * ahead * math.cos(a)))
        rows.append(rows[0])
        parts.append(shade(fk._ring_solid(f"blade{i}", rows, m["steel"], False, 0), rng.uniform(0.92, 1.05)))
    return parts


def standing(p):
    """Where water stands on the paint (0 to 1): over the rails under the plates, on the roof along the hood's foot, on the rings' lower hoops."""
    x, y, z = abs(p[0]), p[1], p[2]
    if x > 11.5 and z > -36:
        return max(0.0, 1 - (y - RING_FOOT - 2.6) / 1.6)
    foot = max(0.0, 1 - abs(x - 7.6) / 2.2) if y > 7 and -20 < z < 11 and x > 5 else 0.0
    rail = max(0.0, 1 - abs(y - sill(z) - 0.6) / 2.4) if -44 < z < 45 else 0.0
    return max(foot, rail)
