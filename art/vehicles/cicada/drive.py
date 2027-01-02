"""The Cicada's drive: the engine's chains, the rings and their propellers."""
import math

from mathutils import Vector

from common import formkit as fk
from common.blendkit import cylinder
from vehicles.cicada.deck import build_pole, claw, knee_joint, leg_lines, pole
from vehicles.cicada.forms import V, collar, Kit, line, loft, pierced, smooth, turned
from vehicles.cicada.plan import CHAIN_Z, CRANK, ENGINE, TANK


def chain(g, name, a, ra, b, rb, z):
    """A chain round two wheels in the plane z: a thin band, the tangents outside."""
    m = g.m
    (xa, ya), (xb, yb) = a, b
    d = math.hypot(xb - xa, yb - ya)
    way, lean = math.atan2(yb - ya, xb - xa), math.acos((ra - rb) / d)
    pts = []
    for (cx, cy), r, w0, w1 in (((xa, ya), ra, way + lean, way + math.tau - lean), ((xb, yb), rb, way - lean, way + lean)):
        for k in range(9):
            w = w0 + (w1 - w0) * k / 8
            pts.append((cx + math.cos(w) * r, cy + math.sin(w) * r, z))
    g.add(fk.sweep(name, pts, [(-0.14, -0.45), (0.14, -0.45), (0.14, 0.45), (-0.14, 0.45)], m["g_dark"], closed=True, up=(0, 0, 1)))


def build_drive(g, propeller, exhaust):
    """The engines' place: two pierced beams hung from the pole by four thin legs, an engine bare on either end of them (the slots draw those), a chain
    from each to the propeller's shaft in the middle; two fuel drums slung from the pole ahead of them."""
    m, add = g.m, g.add
    px, py, pz = propeller
    ex, ey, ez = ENGINE
    reach, along = 15.2, (0, 0, 1)
    beams = (ez - 1.7, ez + 1.7)
    for i, z in enumerate(beams):
        xs = [-reach + 2 * reach * k / 8 for k in range(9)]
        bays = [(a, b, (ey - 2.25, ey - 0.2), (ey - 2.25, ey - 0.2), (1.2, 0.66)) for a, b in zip(xs, xs[1:])]
        add(pierced(f"beam{i}", (0, 0, z), (1, 0, 0), (0, 1, 0), bays, 0.4, m["g_spar"]), (0.9, 1.0))
        add(fk.bar(f"beam_head{i}", (-reach - 0.1, ey - 0.2, z), (reach + 0.1, ey - 0.2, z), 1.5, 0.4, m["g_spar"], edge=0.08))
        add(fk.bar(f"beam_foot{i}", (-reach - 0.1, ey - 2.25, z), (reach + 0.1, ey - 2.25, z), 1.2, 0.35, m["g_spar"], edge=0.08))
        for s in (-1, 1):
            way = 1 if i else -1
            zk, zc = z + way * 3.0, z + way * 13.0
            lower, upper = leg_lines(s, z, zk, zc + s * 1.4, (reach - 0.3, ey - 1.2), (18.4, ey + 10.0))
            add(loft(f"drive_leg{i}{s}", [(*p[:3], p[3] * 0.85, p[4] * 0.85, 3) for p in lower], m["g_iron"], along, 6), (0.85, 1.0))
            add(loft(f"drive_arm{i}{s}", [(*p[:3], p[3] * 0.85, p[4] * 0.85, 3) for p in upper], m["g_iron"], along, 6), (0.85, 1.0))
            knee_joint(g, f"drive_knee{i}{s}", (s * 18.4, ey + 10.0, zk), size=0.6)
            claw(g, f"drive_claw{i}{s}", s, zc + s * 1.4)
            add(collar(f"drive_pin{i}{s}", (s * (reach - 0.3), ey - 1.2, z), along, 0.6, 0.6, 2, 1.9, m["g_steel"], count=6))
    for s in (-1, 1):
        add(line(f"beam_tie{s}", [(s * 3.2, ey - 1.9, beams[0]), (s * 3.2, ey - 1.9, beams[1])], 0.3, m["g_iron"], 5))
        add(line(f"beam_tie_out{s}", [(s * (reach - 1.4), ey - 1.9, beams[0]), (s * (reach - 1.4), ey - 1.9, beams[1])], 0.3, m["g_iron"], 5))
    # The shaft in its two bearings, the wheel on it that both chains turn, and a small wheel behind each engine.
    add(line("shaft", [(px, py, pz + 0.8), (px, py, ez - 0.6)], 0.62, m["g_steel"], 8))
    for i, z in enumerate((CHAIN_Z + 3.4, CHAIN_Z - 3.4)):
        add(collar(f"bearing{i}", (px, py, z), along, 1.35, 1.35, 3, 1.4, m["g_iron"], count=10))
    zb = beams[0]
    for s in (-1, 1):
        add(line(f"shaft_post{s}", [(s * 3.0, ey - 0.6, zb), (px + s * 0.7, py - 0.8, CHAIN_Z + 3.4)], 0.42, m["g_iron"], 5))
        add(line(f"shaft_stay{s}", [(s * 7.0, ey - 1.6, zb), (px + s * 0.7, py - 1.0, CHAIN_Z - 3.4)], 0.36, m["g_iron"], 5))
    crank = ey + CRANK
    for i, (dz, s) in enumerate(((0.7, -1), (-0.7, 1))):
        z = CHAIN_Z + dz
        for name, at, r in (("wheel", (px, py), 3.5), ("pinion", (s * -ex, crank), 1.9)):
            add(turned(f"{name}{i}", (*at, z), along, [(-0.22, r * 0.72), (-0.22, r - 0.1), (0.22, r - 0.1), (0.22, r * 0.72)], m["g_steel"], 18))
            add(collar(f"{name}_hub{i}", (*at, z), along, r * 0.3, r * 0.3, 2, 1.1, m["g_iron"], count=8))
            for k in range(4):
                w = math.tau * (k + 0.5) / 4
                add(line(f"{name}_spoke{i}{k}", [(*at, z), (at[0] + math.cos(w) * r * 0.8, at[1] + math.sin(w) * r * 0.8, z)], 0.2, m["g_iron"], 4))
        chain(g, f"chain{i}", (px, py), 3.5, (s * -ex, crank), 1.9, z)
        # The pinion's own short shaft, a coupling's flange where an engine takes hold of it, and the strut that carries it.
        x = s * -ex
        add(line(f"pinion_shaft{i}", [(x, crank, z - 0.8), (x, crank, ez - 3.4)], 0.42, m["g_steel"], 8))
        add(collar(f"coupling{i}", (x, crank, ez - 5.6), along, 1.15, 1.15, 2, 0.5, m["g_iron"], count=10))
        add(collar(f"pinion_bearing{i}", (x, crank, ez - 7.4), along, 0.85, 0.85, 3, 0.9, m["g_iron"], count=8))
        for k in (-1, 1):
            add(line(f"pinion_strut{i}{k}", [(x + k * 2.2, ey - 1.6, zb), (x + k * 0.4, crank - 0.6, ez - 7.4)], 0.3, m["g_iron"], 5))
    # The right engine's exhaust: a pipe along each of its sides under the manifolds' ends, the inner one across to the outer, then out and back.
    x0, y0, z0 = ex - 3.85, ey + 1.95, ez - 2.1
    ox, oy, oz = exhaust
    add(fk.pipe("exhaust", [(x0, y0, z0), (x0, y0, ez - 6.2), (ox + 0.9, oy + 0.9, oz + 2.0), (ox, oy, oz)], 0.62, m["g_rust"], bend=1.6, sides=8,
            steps=3))
    add(fk.pipe("exhaust_cross", [(ex + 3.85, y0, z0), (ex + 3.85, y0, ez - 4.6), (ex + 2.4, ey - 1.0, ez - 5.4), (x0 + 0.4, ey - 1.0, ez - 5.8),
            (x0 - 0.1, y0 - 0.3, ez - 6.6)], 0.5, m["g_rust"],
                bend=1.4, sides=7, steps=3))
    # The fuel: a small drum either side of the pole in two straps, a hose down to the engines.
    tx, ty, tz = TANK
    for s in (-1, 1):
        add(cylinder(f"drum{s}", (s * tx, ty, tz), 2.1, 10.5, m["g_spar" if s < 0 else "g_iron"], axis="z", segments=14, bevel=0.45), (0.85, 1.0))
        for k, dz in enumerate((-3.4, 3.4)):
            yk, r = pole(tz + dz)
            add(line(f"drum_strap{s}{k}", [(s * tx + 2.2 * math.cos(math.radians(w)), ty + 2.2 * math.sin(math.radians(w)),
                    tz + dz) for w in range(0, 360, 30)], 0.17, m["g_iron"], 4, closed=True))
            add(line(f"drum_hanger{s}{k}", [(s * (tx - 0.8), ty + 2.0, tz + dz), (s * 0.7, yk - 0.8, tz + dz)], 0.2, m["g_iron"], 5))
        hose = smooth([(s * tx, ty - 1.4, tz - 5.0), (s * tx, ty - 3.0, tz - 7.4), (s * (tx + 1.4), ey + 9.0, ez + 12.0),
                (s * (tx + 2.2), ey - 1.0, ez + 5.0), (s * (tx + 2.2), ey - 1.3, ez + 1.9)], 4)
        add(line(f"hose{s}", [p[:3] for p in hose], 0.24, m["g_dark"], 5))
        add(cylinder(f"fuel_cock{s}", (s * (tx + 2.2), ey - 1.1, ez + 2.2), 0.55, 1.5, m["g_steel"], axis="y", segments=8, bevel=0.12))


def ring(g, name, hub, radius, axis, stays):
    """A propeller's guard: a thin hoop about hub across axis ("x" or "z"); its stays run from an angle on it (radians from the top) to the game points
    given."""
    m, add = g.m, g.add
    ax = (1, 0, 0) if axis == "x" else (0, 0, 1)
    d = 0.62 * (radius / 16.2) ** 0.5
    add(turned(f"{name}_ring", hub, ax, [(-d, radius - 0.2), (-d, radius + 0.2), (d, radius + 0.2), (d, radius - 0.2)], m["g_spar"], 36, edge=0))
    for i, (angle, to) in enumerate(stays):
        off = Vector((0.0, math.cos(angle), math.sin(angle))) if axis == "x" else Vector((math.sin(angle), math.cos(angle), 0.0))
        p = V(hub) + off * radius
        add(collar(f"{name}_strap{i}", tuple(p), V(ax).cross(off), 0.42, d + 0.16, 5, 1.3, m["g_iron"], ax, 0.1, 8))
        add(line(f"{name}_stay{i}", [tuple(p + off * 0.15), to], 0.3, m["g_iron"], 5))


def build_rings(m, propeller, propeller_ring, thruster, thruster_ring):
    """The pole, the stern propeller's hoop, and the bow propeller's with its small motor."""
    g = Kit(m, 31)
    m, add = g.m, g.add
    build_pole(g)
    px, py, pz = propeller
    ex, ey, ez = ENGINE
    yk = pole(pz)[0]
    ring(g, "propeller", propeller, propeller_ring, "z",
         [(0.0, (0, yk, pz)), (0.62, (0.4, pole(pz + 10)[0], pz + 10)), (-0.62, (-0.4, pole(pz + 10)[0], pz + 10)),
             (math.pi / 2 + 0.25, (15.0, ey - 1.2, ez - 1.8)),
          (-math.pi / 2 - 0.25, (-15.0, ey - 1.2, ez - 1.8)), (math.pi, (0, ey - 2.2, ez - 1.8))])
    # Three thin spokes ahead of the blades to the shaft's rear bearing.
    for i, angle in enumerate((math.pi / 2 + 0.25, -math.pi / 2 - 0.25, 0.0)):
        off = Vector((math.sin(angle), math.cos(angle), 0))
        add(line(f"propeller_spoke{i}", [tuple(V(propeller) + off * propeller_ring), (off.x * 0.9, py + off.y * 0.9, CHAIN_Z - 3.4)], 0.26,
                m["g_iron"], 5))
    tx, ty, tz = thruster
    yt = pole(tz)[0]
    add(cylinder("thruster_motor", (0, ty, tz), 1.7, 4.6, m["g_steel"], axis="x", segments=14, bevel=0.4))
    for s in (-1, 1):
        add(collar(f"thruster_band{s}", (s * 1.4, ty, tz), (1, 0, 0), 1.95, 1.95, 2, 0.6, m["g_iron"], count=14))
        add(line(f"thruster_mount{s}", [(0, ty + 0.8, tz + s * 1.2), (0, yt - 0.4, tz + s * 5.0)], 0.42, m["g_iron"], 6))
    ring(g, "thruster", thruster, thruster_ring, "x", [(0.0, (0, yt, tz)), (0.75, (0, pole(tz + 9)[0], tz + 9)),
            (-0.75, (0, pole(tz - 11)[0], tz - 11))])
    return g.parts


def build_propeller(m, radius, blades, name):
    """A propeller with its hub at the origin, its shaft along z: long slim blades, a painted band round each tip. Turning from +x toward +y it pushes
    toward +z: each blade's thick edge goes ahead and lies forward."""
    g = Kit(m, 37)
    m, add = g.m, g.add
    k = radius / 14.0

    def section(r, chord, thick, twist, a):
        out, ahead = Vector((math.sin(a), math.cos(a), 0)), Vector((-math.cos(a), math.sin(a), 0))
        t = math.radians(twist)
        c, n = ahead * math.cos(t) + Vector((0, 0, math.sin(t))), ahead * -math.sin(t) + Vector((0, 0, math.cos(t)))
        rows = []
        for i in range(10):
            w = math.tau * (i + 0.5) / 10
            x = math.cos(w)
            rows.append(tuple(out * r + c * (chord / 2 * x) + n * (thick / 2 * math.sin(w) * (0.72 + 0.4 * x))))
        return rows

    shape = [(1.3, 1.3, 1.1, 56), (3.2, 1.9, 0.85, 48), (6.0, 2.9, 0.66, 38), (9.0, 2.9, 0.52, 30), (11.8, 2.3, 0.42, 25), (12.7, 2.0, 0.38, 24)]
    tip = [(12.7, 2.06, 0.44, 24), (13.5, 1.6, 0.36, 23), (13.95, 0.9, 0.26, 22)]
    for i in range(blades):
        a = math.tau * i / blades
        for part, st, mat in (("blade", shape, "g_pole"), ("tip", tip, "g_yellow")):
            add(fk.capped(f"{name}_{part}{i}", [section(r * k, c * k, t * k ** 0.5, w, a) for r, c, t, w in st], m[mat]))
        out = Vector((math.sin(a), math.cos(a), 0))
        add(collar(f"{name}_root{i}", tuple(out * 2.2 * k), out, 0.95 * k, 0.95 * k, 2.4, 0.7 * k, m["g_iron"], (0, 0, 1), 0.12, 10))
    add(fk.revolve(f"{name}_hub", (0, 0, 0), (0, 0, 1), [(-2.6 * k, 0.4), (-2.3 * k, 1.0 * k), (-1.2 * k, 1.6 * k), (1.1 * k, 1.7 * k),
            (1.6 * k, 1.2 * k)], m["g_iron"], 14))
    return g.parts
