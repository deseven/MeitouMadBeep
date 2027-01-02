"""The Firefly's armour: scrap, plates, heavy plates."""
import math

from common import formkit as fk
from common.formkit import bar, cut, pipe, prism, revolve, sweep
from vehicles.firefly.body import BOW_HOOP, BUCKLE, HATCH, SNOUT, SNOUT_WAY, STRAP_Z, rim, round_box
from vehicles.firefly.fits import GUN
from vehicles.firefly.form import BOX, BOX_HALF, HOOD, HOOPS, HULL, RING_X, RING_Z, V, angle, lerp, painted, rng, shoulder, slab
from vehicles.firefly.look import along, girder, hoop, hoop_rivets, panel, rivets
from vehicles.firefly.rings import rn, rp

# How high the armour lies over the skin: on the doorways' frames, on the gallery's ribs.
ON_FRAME, ON_RIBS = 0.8, 1.0
# The shutters over the gallery: between which angles.
SHUTTERS = ((19.5, 64.5), (67.5, 112.5), (115.5, 160.5))


def band(name, m, spots, scale=0.62, pitch=2.8):
    """A strap over the barrel through spots [(z, angle, lift over the skin)], and its rivets."""
    pts, ns = [V(HULL.at(*spot)) for spot in spots], [HULL.normal(z, a) for z, a, _ in spots]
    d = (pts[-1] - pts[0]).normalized()
    way = [(lambda u, v, p=p, n=n, t=n.cross(d).normalized(): tuple(p + t * u + n * v)) for p, n in zip(pts, ns)]
    return [hoop(name, way, m["iron"], closed=False, scale=scale, under=True),
            rivets(name + "_rivets", hoop_rivets(way, closed=False, scale=scale, pitch=pitch), m["iron"])]


def over(z0, z1, lift, back=1.25):
    """The z and lift of a strap from the hoop at z1 to the one at z0 that lies lift over the skin between them and ends on their backs."""
    e = 1 if z1 > z0 else -1
    return [(z1 + 0.5 * e, back), (z1 - 0.5 * e, back), (z1 - 1.5 * e, lift), ((z0 + z1) / 2, lift), (z0 + 1.5 * e, lift), (z0 + 0.5 * e, back), (z0 - 0.5 * e, back)]


def leaf(name, m, zs, ys, side, lift, thick, corner=1.6, mat="paint", tone=(0.86, 0.93)):
    """An armour plate over the barrel's side, zs and ys its ends, its corners cut, its inner face lift over the skin."""
    (z0, z1), (y0, y1) = zs, ys
    e = corner / (y1 - y0)

    def at(u, v):
        c = corner * max(0.0, 1 - min(v, 1 - v) / e)
        z = z0 + c + (z1 - z0 - 2 * c) * u
        return HULL.at(z, angle(HULL, z, y1 - (y1 - y0) * v, side), lift + thick)
    return panel(name, at, 3, (0, e, 0.34, 0.5, 0.66, 1 - e, 1), m[mat], rng, thick, (0, 0, (z0 + z1) / 2), m["steel"], tone=tone)


def leaf_bolts(name, m, zs, ys, side, lift, inset=1.1):
    spots = [(z, y) for z in (zs[0] + inset, zs[1] - inset) for y in (ys[0] + 2.3, sum(ys) / 2, ys[1] - 2.3)]
    spots = [(z, angle(HULL, z, y, side)) for z, y in spots]
    return rivets(name, [(HULL.at(z, a, lift), HULL.normal(z, a)) for z, a in spots], m["steel"], 0.5, 0.42, 6)


def half_door(m, i, side):
    """Scrap: one plate over a doorway's lower half, strapped to the hoops on either side."""
    z0, z1 = HOOPS[i + 1], HOOPS[i]
    parts = [leaf(f"half{i}{side}", m, (z0 + 1.4, z1 - 1.4), (-6.9, 0.8), side, ON_FRAME, 0.7, 1.1)]
    for k, y in enumerate((-1.7, -5.3)):
        parts += band(f"half_strap{i}{side}{k}", m, [(z, angle(HULL, z, y, side), h) for z, h in over(z0, z1, ON_FRAME + 0.7)])
    return parts


def door(m, i, side, heavy=False):
    """A whole door in a doorway, on two long hinges off the hoop before it, with a port to shoot from (the heavy one: a slit) and a handle."""
    n = f"door{i}{side}"
    zs, ys, zm = (HOOPS[i + 1] + 1.4, HOOPS[i] - 1.4), (-7.0, 8.3), (HOOPS[i] + HOOPS[i + 1]) / 2
    thick = 1.2 if heavy else 0.75
    top = ON_FRAME + thick
    w, y0, y1 = (2.3, 3.0, 3.8) if heavy else (1.9, 2.3, 3.8)
    plate = leaf(n, m, zs, ys, side, ON_FRAME, thick, 2.4)
    slot = [(zm + z, y) for z, y in ((w, y0), (w, y1), (-w, y1), (-w, y0))]
    # The cut's ends lie a little behind the port's frame, not flush with it.
    cutter = prism(n + "cut", (side * 10, (y0 + y1) / 2, zm), (1, 0, 0), [((z - zm) * 1.04, y - (y0 + y1) / 2) for z, y in slot], 6)
    parts = [cut(plate, cutter, inside=m["steel"]), rim(n + "port", slot, side, m["iron"], ((-0.05, -0.5), (-0.05, 0.5), (0.7, 0.5), (0.85, -0.2)), top)]
    for k, y in enumerate((5.6, -4.4)):
        far = zs[0] + (1.4 if heavy else 2.8)
        parts += band(f"{n}hinge{k}", m, [(z, angle(HULL, z, y, side), h) for z, h in ((HOOPS[i] + 0.5, 1.25), (HOOPS[i] - 0.5, 1.25), (zs[1] - 0.2, top), (zm, top), (far, top))], 0.72 if heavy else 0.62)
        a = angle(HULL, zs[1] - 0.1, y, side)
        c, t = V(HULL.at(zs[1] + 0.1, a, top + 0.35)), HULL.normal(zm, a).cross(V((0, 0, 1))).normalized()
        parts.append(revolve(f"{n}knuckle{k}", tuple(c), tuple(t), [(-1.3, 0.55), (-1.3, 0.72), (1.3, 0.72), (1.3, 0.55)], m["iron"], 8))
    z = zs[0] + 1.5
    grip = [V(HULL.at(z, angle(HULL, z, y, side), top + e)) for y, e in ((-1.9, 0.0), (-1.7, 0.95), (0.6, 0.95), (0.8, 0.0))]
    parts.append(pipe(n + "handle", [tuple(p) for p in grip], 0.27, m["steel"], bend=0.4, sides=6, steps=1))
    return parts


def shutter(m, k, heavy=False):
    """A shutter over one of the gallery's three openings: propped open on a stay over the pilot's view; the heavy one lies closed and leaves a slit along the
    bow's hoop."""
    a0, a1 = SHUTTERS[k]
    n, am = f"shutter{k}", (a0 + a1) / 2
    z0, z1, up, thick = (39.0, 42.9, 0.0, 1.0) if heavy else (39.0, 44.3, 2.4, 0.7)
    lift = ON_RIBS + thick

    def at(u, v):
        c = 0.0 if heavy else 5.0 * max(0.0, (v - 0.75) * 4)
        return HULL.at(z0 + (z1 - z0) * v, a0 + c + (a1 - a0 - 2 * c) * u, lift + up * v)
    parts = [panel(n, at, 5, 3 if heavy else (0, 0.4, 0.75, 1), m["paint"], rng, thick, (0, -2, 38), m["steel"], tone=(0.88, 0.94))]
    if not heavy:
        parts.append(bar(n + "stay", HULL.at(BOW_HOOP - 0.2, am, 1.0), tuple(V(at(0.5, 0.86)) - HULL.normal(43, am) * thick), 0.7, 0.45, m["iron"], up=(0, 0, 1), edge=0))
    return parts


def shutters(m, heavy=False):
    """The gallery's shutters under one long hinge; the heavy ones have a brow along their lower edge as well."""
    parts = [part for k in range(3) for part in shutter(m, k, heavy)]
    for name, z, lift in (("hinge", 39.35, ON_RIBS + (1.1 if heavy else 0.8)), *((("brow", 42.6, ON_RIBS + 1.0),) if heavy else ())):
        parts += band("shutter_" + name, m, [(z, SHUTTERS[0][0] + (SHUTTERS[-1][1] - SHUTTERS[0][0]) * i / 16, lift) for i in range(17)], 0.62, 3.0)
    return parts


def guard(m, side):
    """What armour gives a gunner in the place of a door: a tub round the legs up to the gun's swing, on the apron, and a hood off the doorway's head."""
    parts = []
    gz = GUN[2]
    x0, x1, z0, z1, y0, y1 = 11.0, 18.6, gz - 4.6, gz + 4.6, -9.4, 0.7

    def p(x, y, z):
        return side * x, y, z

    c = 2.0
    way = [(x0, z0), (x1 - c, z0), (x1, z0 + c), (x1, z1 - c), (x1 - c, z1), (x0, z1)]
    long = [0.0]
    for (xa, za), (xb, zb) in zip(way, way[1:]):
        long.append(long[-1] + math.hypot(xb - xa, zb - za))
    us = [q / long[-1] for q in long]
    parts.append(panel("tub", lambda u, v: p(way[us.index(u)][0], y1 - (y1 - y0) * v, way[us.index(u)][1]), us, 4, m["paint"], rng, 0.7, p(13, -4, gz), m["steel"], tone=(0.88, 0.94)))
    parts.append(sweep("tub_rim", [p(max(x, x0 + 0.2), y1, z) for x, z in way], [(-0.65, -0.5), (0.65, -0.5), (0.65, 0.35), (-0.65, 0.35)], m["iron"], edge=0))
    parts.append(rivets("tub_bolts", [(p(x1, y, z), (side, 0, 0)) for y in (-1.2, -4.3, -7.6) for z in (z0 + c + 0.8, z1 - c - 0.8)], m["steel"], 0.5, 0.42, 6))
    # The hood: a roof plate sloping out from under the rolled curtain, two cheeks down to where the gun swings.
    h0, h1, zz = (8.3, 9.6), (15.4, 7.2), (gz - 4.4, gz + 4.4)

    def brow(u, v):
        x, y = lerp((*h0, 0), (*h1, 0), min(1.0, v / 0.8))[:2]
        if v > 0.8:
            x, y = x + 0.5, y - 1.5
        return p(x, y, zz[0] + (zz[1] - zz[0]) * u)
    parts.append(panel("brow", brow, 3, (0, 0.4, 0.8, 1), m["paint"], rng, 0.7, p(9, 0, gz), m["steel"], tone=(0.90, 0.96)))
    for e, z in ((-1, zz[0] + 0.05), (1, zz[1] - 0.05)):
        parts.append(slab(f"brow_cheek{e}", [p(x, y, z + d) for d in (0.0, -e * 0.6) for x, y in ((8.6, 9.0), (15.2, 6.7), (15.7, 5.5), (11.0, 4.6), (9.6, 5.2))], m["steel"], 0))
        parts += [rivets(f"brow_bolts{e}", [(p(x, y, z), (0, 0, e)) for x, y in ((10.3, 6.2), (13.2, 6.3))], m["steel"], 0.5, 0.42, 6)]
        way = along([p(8.6, 9.75, z - e * 1.2), p(15.3, 7.45, z - e * 1.2)], [(side * 0.33, 0.94, 0)] * 2, (0, 0, 1))
        parts += [hoop(f"brow_strap{e}", way, m["iron"], closed=False, scale=0.62), rivets(f"brow_rivets{e}", hoop_rivets(way, closed=False, scale=0.62, pitch=2.4), m["iron"])]
    return parts


def box_shell(m, side, r, thick, zs, ends, tone):
    """A plate bent round the outside of a battery's box, its inner face r over it, from x = ends[0] over the lid to ends[1] under the floor."""
    way = round_box(side, r + thick, *ends)
    far = [0.0]
    for (xa, ya, _), (xb, yb, _) in zip(way, way[1:]):
        far.append(far[-1] + math.hypot(xb - xa, yb - ya))
    down = [f / far[-1] for f in far]

    def at(u, v):
        px, py, _ = way[down.index(v)]
        return px, py, zs[0] + (zs[1] - zs[0]) * u
    return panel(f"box_shell{side}", at, 2, down, m["paint"], rng, thick, (side * BOX[0], BOX[1], sum(zs) / 2), m["steel"], tone=tone)


def scrap(m):
    """Scrap plates: a few whole sheets under straps where it is hit first: the gallery's sides, the doorways' lower halves (the front
    ones apart, as a gun may stand there), the batteries on the sills."""
    parts = []
    for side in (-1, 1):
        parts += half_door(m, 4, side)
        a0, a1 = (19.5, 48.0) if side > 0 else (160.5, 132.0)
        parts.append(panel(f"bow_sheet{side}", lambda u, v, a0=a0, a1=a1: HULL.at(39.0 + 5.1 * v, a0 + (a1 - a0) * u, ON_RIBS + 0.7), 4, 3, m["paint"], rng, 0.7, (0, -2, 38), m["steel"],
                           tone=(0.86, 0.93)))
        parts += band(f"bow_strap{side}", m, [(z, (a0 + a1) / 2, h) for z, h in over(HOOPS[0], BOW_HOOP, ON_RIBS + 0.7)], pitch=2.2)
        parts.append(box_shell(m, side, BUCKLE, 0.7, (BOX[2] - 4.6, BOX[2] + 4.6), (11.9, 11.9), (0.84, 0.90)))
        for k, z in enumerate(STRAP_Z):
            # Its ends come down on the box's own straps.
            near = round_box(side, 0.75, 10.7, 10.7)
            way = [near[0], *round_box(side, BUCKLE + 0.7, 11.7, 11.7), near[-1]]
            way = along([(px, py, z) for px, py, _ in way], [n for _, _, n in way], (0, 0, 1))
            parts += [hoop(f"shell_strap{side}{k}", way, m["iron"], closed=False, scale=0.62, under=True),
                      rivets(f"shell_rivets{side}{k}", hoop_rivets(way, closed=False, scale=0.62), m["iron"])]
    return parts


# The barrel's closed bays that get a second skin on their sides, and how far down and up it goes.
BAYS, BAY_YS = (0, 2, 5), (-3.4, 6.5)


def armour_plates(m):
    """Armor plates: doors in the doorways, shutters propped over the gallery, a second skin bolted on between the hoops."""
    parts = []
    for side in (-1, 1):
        parts += door(m, 4, side)
        for i in BAYS:
            zs = (HOOPS[i + 1] + 1.9, HOOPS[i] - 1.9)
            parts += [leaf(f"skin{i}{side}", m, zs, BAY_YS, side, 0.15, 0.85), leaf_bolts(f"skin_bolts{i}{side}", m, zs, BAY_YS, side, 1.0)]
    return parts + shutters(m)


def heavy(m):
    """Heavy plating: everything closed. Slabs that stand over the hoops' backs, slits for windows, a shell on the bow, belts round the rings, caps on
    the hood and plates round the batteries' boxes."""
    parts = []
    add = parts.append
    for side in (-1, 1):
        parts += door(m, 4, side, True)
        for i in (*BAYS, 3):
            zs, ys = (HOOPS[i + 1] + 0.95, HOOPS[i] - 0.95), (BAY_YS[0], 4.0 if i == 3 else BAY_YS[1])
            parts += [leaf(f"slab{i}{side}", m, zs, ys, side, 0.65, 1.3), leaf_bolts(f"slab_bolts{i}{side}", m, zs, ys, side, 1.95, 1.3)]
        # The belts, all round but where the barrel is.
        for k in range(6):
            a0 = -135 + 45 * k

            def belt(u, v, a0=a0):
                c = 1.4 * max(0.0, 1 - min(v, 1 - v) * 5)
                return rp(side, 20.3 - 0.25 * max(0.0, 1 - min(v, 1 - v) * 5), 12.2 - 6.6 * v, a0 + 0.8 + c * 3 + (43.4 - c * 6) * u)
            add(panel(f"belt{side}{k}", belt, 4, (0, 0.2, 0.8, 1), m["paint"], rng, 0.95, (side * RING_X, 9, RING_Z), m["steel"], tone=(0.86, 0.93)))
            spots = [(a0 + 45 * t, y) for t in (0.13, 0.5, 0.87) for y in (10.5, 7.3)]
            add(rivets(f"belt_bolts{side}{k}", [(rp(side, 20.3, y, a), rn(side, a)) for a, y in spots], m["steel"], 0.5, 0.42, 6))
        # Between the barrel's hoops, and clear of the hinge on the one behind.
        add(box_shell(m, side, BUCKLE, 1.1, (BOX[2] - 5.45, BOX[2] + 5.45), (11.4, 10.9), (0.84, 0.90)))
        add(rivets(f"box_shell_bolts{side}", [((side * (BOX[0] + BOX_HALF[0] + BUCKLE + 1.1), BOX[1] + dy, BOX[2] + dz), (side, 0, 0)) for dz in (-4.4, 4.4) for dy in (-1.1, 1.1)],
                   m["steel"], 0.5, 0.42, 6))
        for e in (-1, 1):
            way = [(px, py) for px, py, _ in round_box(side, BUCKLE + 0.5, 11.4, 10.3)]
            add(slab(f"box_cheek{side}{e}", [(px, py, BOX[2] + e * d) for px, py in way for d in (5.1, 5.35)], m["steel"], 0))
    parts += shutters(m, True)
    # The bow: slabs under the gallery, a shell over the dome round the lamp's collar, two bars before the lamp.
    for k, (a0, a1) in enumerate(((166, 230), (238, 302), (310, 374))):
        add(panel(f"chin{k}", lambda u, v, a0=a0, a1=a1: HULL.at(39.9 + 3.3 * v, a0 + (a1 - a0) * u, 1.6), 6, 2, m["paint"], rng, 1.0, (0, -2, 38), m["steel"], tone=(0.84, 0.90)))
    rows = [[HULL.at(z, 360 * i / 32, 1.2) for i in range(32)] for z in (46.7, 47.6, 48.5, 49.3)]
    add(painted(fk.lined(fk.grid("bow_shell", rows, m["paint"], 0.9, closed=True, outward=(0, -3.5, 40)), m["steel"], m["steel"]), (0.88, 0.92)))
    add(rivets("bow_shell_bolts", [(HULL.at(47.7, a, 1.2), HULL.normal(47.7, a)) for a in range(15, 375, 30)], m["steel"], 0.5, 0.42, 6))
    c, way = V(SNOUT), V(SNOUT_WAY).normalized()
    for y in (-1.5, 1.5):
        add(bar(f"lamp_bar{y}", tuple(c + way * 1.95 + V((-4.4, y, 0))), tuple(c + way * 1.95 + V((4.4, y, 0))), 0.55, 0.6, m["iron"], edge=0))
    # The roof: between the shoulders ahead and behind, between the rolled curtains over the front doorways.
    for i in (0, 1, 5):
        z0, z1 = HOOPS[i + 1] + 1.8, HOOPS[i] - 1.8

        def top(u, v, i=i, z0=z0, z1=z1):
            z = z0 + (z1 - z0) * u
            a = 72 if i == 1 else angle(HULL, z, shoulder(z) + 0.9, 1)
            return HULL.at(z, a + (180 - 2 * a) * v, 1.15)
        add(panel(f"roof_slab{i}", top, 2, 6, m["paint"], rng, 0.8, (0, 0, (z0 + z1) / 2), m["steel"], tone=(0.90, 0.96)))
        add(rivets(f"roof_bolts{i}", [(top(u, v), HULL.normal(z0 + (z1 - z0) * u, 90)) for u in (0.14, 0.86) for v in (0.1, 0.5, 0.9)], m["steel"], 0.5, 0.42, 6))
    # The hood: a cap over each of its plates, the middle one on the hatch between its hinges and its clasps; three bars before either of its ends.
    for i, (z0, z1, a, lift) in enumerate(((3.8, 8.7, 14, 1.05), (HATCH[0] + 1.6, HATCH[1] - 2.1, 60, 1.6), (-16.8, -11.8, 14, 1.05))):
        add(panel(f"cap{i}", lambda u, v, z0=z0, z1=z1, a=a, lift=lift: HOOD.at(z0 + (z1 - z0) * u, a + (180 - 2 * a) * v, lift), 2, 10 if a < 60 else 5, m["paint"], rng, 0.8,
                  (0, 12, (z0 + z1) / 2), m["steel"], tone=(0.90, 0.96)))
        add(rivets(f"cap_bolts{i}", [(HOOD.at(z0 + (z1 - z0) * u, b, lift), HOOD.normal(z0 + (z1 - z0) * u, b)) for u in (0.18, 0.82) for b in ((30, 62, 118, 150) if a < 60 else (75, 105))],
                   m["steel"], 0.5, 0.42, 6))
    for name, z, way in (("mouth", 11.2, -1), ("tail", -19.2, 1)):
        for x, y in ((-3.1, 18.0), (0.0, 18.7), (3.1, 18.0)):
            add(girder(f"{name}_bar{x}", [((x, 9.8, z), 1.3, 1.0), ((x, y, z + 0.2 * way), 1.3, 1.0)], (1, 0, 0), (0, 0, 1), m["iron"], 0.25))
    return parts
