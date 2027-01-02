"""The hide over the Cod's hoops, and the places of who rides under it."""
import math
import random

import numpy as np
from mathutils import Vector, noise

from common import formkit as fk
from common.blendkit import box, hull
from common.boatkit import crate, ring, shaded
from vehicles.cod.plan import FLOOR, HOOP_BASE, HOOP_ROUND, HOOPS, HULL, LASHINGS, ROWS, SEAT_TOP, SEAT_X, THWART_Z, forged, grained, plank, rimmed, settled


def hoop_at(z):
    """The shelter's half width and top at z, between its hoops."""
    if z <= HOOPS[0][0]:
        return HOOPS[0][1:3]
    for a, b in zip(HOOPS, HOOPS[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return HOOPS[-1][1:3]


def arch(z, angle, lift=0.0):
    """The hoops' outside at z and angle (degrees, 0 the left gunwale's side, 90 the top), lifted off it."""
    w, top = hoop_at(z)
    def raw(a):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return Vector((w * math.copysign(abs(c) ** (2 / HOOP_ROUND), c), HOOP_BASE + (top - HOOP_BASE) * abs(s) ** (2 / HOOP_ROUND), z))
    p = raw(angle)
    if lift:
        d = raw(min(179.0, angle + 1)) - raw(max(1.0, angle - 1))
        p = p + Vector((d.y, -d.x, 0)).normalized() * lift
    return p


def between(z):
    """Where z lies between two hoops: 0 on one, 1 halfway."""
    return math.sin(math.pi * next(((z - a[0]) / (b[0] - a[0]) for a, b in zip(HOOPS, HOOPS[1:]) if a[0] <= z <= b[0]), 0.0))


def drape(z, angle, lift, off=0.0):
    """The outside of the hide lying over the hoops (lifted off them by lift) at z and angle, off further out: sunk a little between the hoops,
    most where it lies flat, folded where it hangs, and drooping past its last hoop."""
    mid, past, up = between(z), max(0.0, HOOPS[0][0] - z), math.sin(math.radians(angle))
    crease = noise.noise(Vector((z * 0.2, angle * 0.045, 4.0))) * 0.35 + noise.noise(Vector((z * 0.45, angle * 0.1, 9.0))) * 0.14
    fold = 0.5 * (1 - up) * noise.noise(Vector((z * 0.5, angle * 0.01, 2.0)))
    p = arch(z, angle, lift + max(0.0, fold) + off)
    ridge = math.exp(-((angle - 90.0) / 9.0) ** 2)
    p.y -= min(mid * (0.3 + 0.75 * up * up) + (crease + 0.1) * min(1.0, mid + 0.2) * 0.8, lift + 0.25 + (1 - ridge) * 1.6) + 0.12 * past * past
    p.z = z + lean(z) * max(0.0, (p.y - HOOP_BASE)) / 11
    return p


def lean(z):
    """How far the hoops lean along z at the top there."""
    zs = [h[0] for h in HOOPS]
    return float(np.interp(z, zs, [h[3] for h in HOOPS]))


# The hide's ends (z) and its edges (degrees round the hoops): rolled up under the left shoulder, down to the gunwale on the right.
HIDE, HIDE_LEFT, HIDE_RIGHT, HIDE_LIFT = (-22.5, 2.9), 40.0, 177.0, 0.34


def shelter(m, add, rng):
    """The shelter amidships: a wreck's hoops bolted inside the gunwales, poles lashed along under them, and one great hide over the four rear
    ones: down to the right gunwale, where a pole in its hem keeps it straight, and rolled up along the left shoulder, so that the whole left
    side is the way in. The front hoop is bare. The oar and a gaff lie lashed on its right shoulder."""
    for i, (z, w, top, tilt) in enumerate(HOOPS):
        def foot(side):
            out = []
            for y in (FLOOR + 0.7, 3.2):
                out.append((side * (HULL.half(z, y) - 0.42), y, z))
            return out + [(side * (HULL.beam(z) - 1.42), HULL.sheer(z) - 0.1, z)]
        up = [arch(z, a, -0.36) for a in (4, 14, 26, 38, 50, 62, 76, 90, 104, 118, 130, 142, 154, 166, 176)]
        up = [(p.x, p.y, z + tilt * (p.y - HOOP_BASE) / 11) for p in up]
        path = foot(1) + up + foot(-1)[::-1]
        heavy = 1.2 if i in (0, 4) else 0.95
        add(forged(f"hoop{i}", path, [(heavy, 0.75)] * len(path), m["hoop"], side=(0, 0, 1), chamfer=0.22))
        for side in (-1, 1):
            # Each held to the gunwale by a flat clamp, and bolted to the strakes below it.
            x, y = HULL.beam(z) - 1.42, HULL.sheer(z) + 0.05
            add(box(f"hoop_clamp{i}{side}", (min(side * (x - 0.62), side * (x + 0.6)), y - 0.42, z - 1.25),
                    (max(side * (x - 0.62), side * (x + 0.6)), y + 0.42, z + 1.25), m["iron"], 0.1))
            add(fk.bolts(f"hoop_bolts{i}{side}", [((side * (HULL.half(z, y) - 0.76), y, z), (-side, 0.25, 0)) for y in (1.7, 3.6)], m["bare"], 0.24, 0.2))
    za, zb = HOOPS[0][0] - 1.6, HOOPS[-1][0] + 1.5
    for i, angle in enumerate((HIDE_LEFT + 2.0, 90.0, 147.0)):
        pts = [arch(z, angle, -1.02) for z in (za, HOOPS[1][0], HOOPS[2][0], HOOPS[3][0], zb)]
        pts = [(p.x, p.y, p.z + lean(p.z) * (p.y - HOOP_BASE) / 11) for p in pts]
        add(grained(fk.pipe(f"pole{i}", pts, 0.34, m["beam"], bend=0.5, sides=7, steps=1), rng))
        for j in (0, 1, 2, 3, 4):
            z = HOOPS[j][0]
            p = arch(z, angle, -0.72)
            add(ring(f"pole_lash{i}{j}", (p.x, p.y, z + lean(z) * (p.y - HOOP_BASE) / 11), (0.0, 0.25, 1.0), 0.62, 0.19, m["cord"], 8, 4))
    # The hide: three skins sewn into one, the seams between hoops.
    (z0, z1), nz, na = HIDE, 27, 26

    def end(i, way):
        """Its ends are cut by hand: not quite straight across."""
        return way * (0.35 + 0.55 * noise.noise(Vector((i * 0.21, way * 3.0, 1.5))))
    rows = [[tuple(drape(z0 + end(i, 1) + (z1 - z0 + end(i, -1) - end(i, 1)) * j / nz, HIDE_LEFT + (HIDE_RIGHT - HIDE_LEFT) * i / na, HIDE_LIFT))
             for i in range(na + 1)]
            for j in range(nz + 1)]
    add(rimmed(fk.grid("hide", rows, m["hide"], 0.32, outward=(0, 5, -10)), m["hide"]))
    for q, z in enumerate((-15.6, -3.4)):
        seam = [tuple(drape(z + 0.5 * math.sin(a * 0.05 + q), a, HIDE_LIFT, 0.06)) for a in np.linspace(HIDE_LEFT + 2, HIDE_RIGHT - 3, 22)]
        add(fk.pipe(f"hide_seam{q}", seam, 0.14, m["pelt"], bend=0.2, sides=5, steps=1))
    # The part rolled up on the left, tied to its pole, and the hem on the right round its pole, tied down to the gunwale.
    roll = [drape(z, HIDE_LEFT - 1.0, 0.42) for z in np.linspace(z0 + 0.6, z1 - 0.5, 15)]
    rows = []
    for q, p in enumerate(roll):
        r = (0.62 if q in (0, len(roll) - 1) else 0.86) * (1 + 0.16 * noise.noise(Vector((q * 0.7, 2.0, 5.0))))
        rows.append([tuple(p + Vector((math.cos(math.tau * k / 10) * r, math.sin(math.tau * k / 10) * r - 0.35, 0))) for k in range(10)])
    add(shaded(fk.capped("hide_roll", rows, m["hide"]), 0.94))
    for q, z in enumerate((-20.4, -12.4, -5.0, 1.4)):
        p = drape(z, HIDE_LEFT - 1.0, 0.42)
        add(ring(f"roll_tie{q}", (p.x - 0.15, p.y - 0.2, p.z), (0, 0, 1), 1.02, 0.15, m["cord"], 10, 4))
    hem = [tuple(arch(z, HIDE_RIGHT, HIDE_LIFT + 0.1 + 0.12 * noise.noise(Vector((z * 0.4, 7.0, 1.0))))) for z in np.linspace(z0 + 0.4, z1 - 0.4, 15)]
    add(fk.pipe("hide_hem", hem, 0.52, m["hide"], bend=0.2, sides=8, steps=1))
    add(grained(fk.pipe("hem_pole", [tuple(Vector(hem[0]) + Vector((0, 0, -1.3))), tuple(Vector(hem[0]) + Vector((0, 0, 0.2)))], 0.3, m["beam"], sides=7), rng))
    add(grained(fk.pipe("hem_pole2", [tuple(Vector(hem[-1]) + Vector((0, 0, -0.2))), tuple(Vector(hem[-1]) + Vector((0, 0, 1.5)))], 0.3, m["beam"], sides=7), rng))
    for q, z in enumerate((HOOPS[0][0] + 1.4, HOOPS[1][0] + 1.2, HOOPS[2][0] - 1.2)):
        p = arch(z, HIDE_RIGHT, HIDE_LIFT + 0.1)
        add(ring(f"hem_tie{q}", tuple(p), (0, 0, 1), 0.66, 0.15, m["cord"], 10, 4))
        x, y = -HULL.beam(z), HULL.sheer(z)
        add(ring(f"hem_turn{q}", (x + 0.2, y - 0.1, z), (0, 0, 1), 1.02, 0.15, m["cord"], 12, 4))
        add(fk.pipe(f"hem_rope{q}", [(p.x - 0.5, p.y - 0.2, z), (x - 0.62, y + 0.5, z)], 0.14, m["cord"], sides=5))
    # A patch where the oar chafes it.
    patch = [[tuple(drape(z, a, HIDE_LIFT, 0.07)) for a in np.linspace(a0, a1, 7)]
             for z, a0, a1 in ((-11.8, 131, 158), (-10.4, 129, 159), (-9.0, 130, 160), (-7.6, 132, 158), (-6.4, 133, 156))]
    add(shaded(rimmed(fk.grid("hide_patch", patch, m["pelt"], 0.12, outward=(0, 5, -10)), m["pelt"]), 1.2))
    # The oar and a gaff on the right shoulder, their lashings through the hide round the hoops under it.
    for name, angle, lift, ends, r in (("oar", 121.0, 0.98, (-20.5, 12.6), 0.32), ("gaff", 126.5, 0.86, (-17.0, 14.4), 0.24)):
        a, b = arch(HOOPS[1][0], angle, lift), arch(HOOPS[4][0], angle, lift - 0.3)
        way = (b - a) / (b.z - a.z)
        p0, p1 = a + way * (ends[0] - a.z), a + way * (ends[1] - a.z)
        add(grained(fk.pipe(name, [tuple(p0), tuple(p1)], r, m["beam"], sides=7), rng))
        if name == "oar":
            n, u = Vector((-0.55, 0.83, 0)), Vector((0.83, 0.55, 0))
            pts = [tuple(p0 + way * dz + u * dx + n * dn) for dz, dx in ((-1.4, 0.95), (-1.4, -0.95), (5.2, 0.5), (5.2, -0.5)) for dn in (-0.02, 0.3)]
            add(hull("oar_blade", pts, m["beam"], 0.05))
        else:
            add(fk.pipe("gaff_hook", [tuple(p1 - way * 0.6), tuple(p1 + way * 1.3), tuple(p1 + way * 1.7 + Vector((-0.9, 0.5, 0))),
                                      tuple(p1 + way * 0.7 + Vector((-1.3, 0.8, 0)))], 0.16, m["iron"], bend=0.5, sides=5, steps=2))
    for q, z in enumerate((HOOPS[1][0], HOOPS[3][0], HOOPS[4][0])):
        for dz in (-0.17, 0.17):
            p = arch(z, 123.5, 0.42 if q < 2 else 0.2)
            add(ring(f"oar_lash{q}{dz}", (p.x, p.y, z + dz + lean(z)), (0, 0, 1), 1.22, 0.16, m["cord"], 12, 4))


def cask(add, name, at, r, h, m):
    """A small cask: staves swollen in the middle under two iron hoops."""
    x, y, z = at
    add(fk.revolve(name, at, (0, 1, 0), [(0.0, r * 0.82), (h * 0.25, r * 0.97), (h * 0.5, r), (h * 0.75, r * 0.97), (h, r * 0.82), (h, r * 0.7),
                                         (h - 0.25, r * 0.68)], m["beam"], 14))
    for k in (0.22, 0.78):
        add(fk.revolve(f"{name}_hoop{k}", (x, y + h * k - 0.2, z), (0, 1, 0), [(0.0, r * 0.9), (0.0, r * 0.96 + 0.09), (0.4, r * 0.96 + 0.09), (0.4, r * 0.9)],
                       m["iron"], 14))


def midships(m, add, rng):
    """Under the shelter: the thwart for two and the boat's own stores behind the way in, along the right side: a crate and two casks."""
    w = HULL.half(THWART_Z, SEAT_TOP) - 0.75
    add(grained(fk.bar("thwart", (-w, SEAT_TOP - 0.35, THWART_Z), (w, SEAT_TOP - 0.35, THWART_Z), 3.6, 0.7, m["beam"], edge=0.12), rng))
    for i, x in enumerate((-w + 1.2, 0.0, w - 1.2)):
        add(box(f"thwart_leg{i}", (x - 0.45, FLOOR - 0.1, THWART_Z - 1.2), (x + 0.45, SEAT_TOP - 0.6, THWART_Z + 1.2), m["beam"], 0.08))
    for i, x in enumerate((-SEAT_X, SEAT_X)):
        add(box(f"pad{i}", (x - 2.3, SEAT_TOP - 0.05, THWART_Z - 1.7), (x + 2.3, SEAT_TOP + 0.2, THWART_Z + 1.7), m["pelt"], 0.1))
    crate(add, "box", (-8.9, FLOOR, -4.6), (-4.9, 4.1, 0.6), m["strake"], m["iron"], slat=0.4)
    cask(add, "cask0", (-7.0, FLOOR, 2.9), 1.75, 3.5, m)
    cask(add, "cask1", (-7.5, FLOOR, 6.2), 1.35, 2.7, m)
    # The bay's lashing rings: what stands there is tied down to them.
    for i, (x, z) in enumerate(LASHINGS):
        add(fk.revolve(f"lashing_foot{i}", (x, FLOOR - 0.05, z), (0, 1, 0), [(0.0, 0.62), (0.16, 0.62), (0.2, 0.3)], m["iron"], 8))
        add(ring(f"lashing{i}", (x, FLOOR + 0.36, z), (1, 0.25, 0), 0.42, 0.12, m["bare"], 10, 4))


def bag(add, name, at, size, mat, cord, turn=0.0):
    """A full sack lying on its flat side, its neck tied with cord: its middle on the floor at at, size its (length, width, height), turned about
    the upright."""
    x, y, z = at
    long, wide, high = (v / 2 for v in size)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def on(t, u, v):
        return (x + t * long * c - u * s, y + v, z + t * long * s + u * c)
    rows = []
    for t, r in ((-1.0, 0.5), (-0.95, 0.8), (-0.78, 0.97), (-0.35, 1.0), (0.15, 1.0), (0.5, 0.88), (0.72, 0.56), (0.82, 0.24), (0.88, 0.22), (1.02, 0.44)):
        row = []
        for q in range(12):
            a = math.tau * q / 12
            # Squarer than round, and slumped: widest under the middle.
            u, v = (math.copysign(abs(k) ** 0.75, k) for k in (math.cos(a), math.sin(a)))
            k = 1 + 0.16 * noise.noise(Vector((t * 1.6 + x, a, z)))
            row.append(on(t, u * wide * r * k * (1.06 - 0.1 * v), high * 0.94 + v * high * (0.35 + 0.65 * r) * (k if v > 0 else 0.94)))
        rows.append(row)
    add(fk.capped(name, rows, mat))
    add(ring(f"{name}_tie", on(0.85, 0, high * 0.94), (c, 0, s), 0.3 * wide, 0.12, cord, 8, 4))


def bracket(add, name, x, z, top, m):
    """A thwart's trestle at x: two legs under a cross head at top, the after one upright (toes come there), an iron strap down over the planks."""
    for k, (way, foot) in enumerate(((-1, 0.72), (1, 1.35))):
        add(hull(f"{name}_leg{k}", [(x + dx, y, z + way * (w + dz)) for dx in (-0.42, 0.42) for y, w in ((FLOOR - 0.05, foot), (top - 1.0, 0.85))
                                    for dz in (-0.45, 0.45)], m["beam"], 0.07))
    add(box(f"{name}_head", (x - 0.5, top - 1.15, z - 1.75), (x + 0.5, top - 0.5, z + 1.75), m["beam"], 0.08))
    add(fk.sweep(f"{name}_strap", [(x, top - 1.0, z - 1.95), (x, top + 0.07, z - 1.95), (x, top + 0.07, z + 1.95), (x, top - 1.0, z + 1.95)],
                 [(-0.36, -0.08), (0.36, -0.08), (0.36, 0.08), (-0.36, 0.08)], m["iron"], up=(1, 0, 0)))


def build_seats(m):
    """The attachment's two thwarts across the bay, each two heavy planks on three trestles with a hide thrown over it at every place; a rolled net
    stowed under the after one."""
    rng, parts = random.Random(23), []
    add = parts.append
    for r, z in enumerate(ROWS):
        # The left end stops at the bare ribs, the right one at the planking.
        left, right = HULL.half(z, SEAT_TOP) - 1.1, HULL.half(z, SEAT_TOP) - 0.12
        for q, (za, zb) in enumerate(((-1.8, -0.08), (0.08, 1.8))):
            rows = [[(x, SEAT_TOP, z + za), (x, SEAT_TOP, z + zb), (x, SEAT_TOP - 0.55, z + zb), (x, SEAT_TOP - 0.55, z + za)] for x in (-right, 0.0, left)]
            add(plank(f"row{r}_{q}", rows, m["strake"], rng))
        for i, x in enumerate((-6.3, 0.0, 6.3)):
            bracket(add, f"row{r}_trestle{i}", x, z, SEAT_TOP, m)
        for i, x in enumerate((-4.0, 4.0)):
            wide, rows = 2.15 + rng.uniform(-0.1, 0.15), []
            for dz, y in ((-2.25, -1.25 - rng.uniform(0, 0.5)), (-2.0, 0.0), (-1.7, 0.12), (0.0, 0.12), (1.7, 0.12), (2.0, 0.0), (2.25, -1.0 - rng.uniform(0, 0.7))):
                rows.append([(x + wide * k * (1 + 0.05 * rng.uniform(-1, 1)), SEAT_TOP + y + 0.02 * k * k, z + dz + 0.12 * rng.uniform(-1, 1) * abs(k))
                             for k in (1, 0.5, 0, -0.5, -1)])
            add(fk.grid(f"row{r}_hide{i}", rows, m["pelt" if (r + i) % 2 else "hide"], 0.16, outward=(x, SEAT_TOP - 4, z)))
    roll = []
    for q in range(8):
        x, k = -5.6 + 4.9 * q / 7, 0.55 if q in (0, 7) else 0.88 if q % 2 else 0.98
        roll.append([(x, FLOOR + 0.95 + math.sin(math.tau * i / 9) * k * 0.95, ROWS[0] - 0.1 + math.cos(math.tau * i / 9) * k) for i in range(9)])
    add(fk.capped("stowed_net", roll, m["cord"], 4.0))
    for q, x in enumerate((-4.7, -1.8)):
        add(ring(f"stowed_tie{q}", (x, FLOOR + 0.95, ROWS[0] - 0.1), (1, 0, 0), 0.98, 0.14, m["pelt"], 10, 4))
    return settled(parts)
