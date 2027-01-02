"""Builds the Crayfish: the armourers' works' ship (lacedkit's laced parts), a crayfish. A broad low hull under one long line of laced boards: a head and a tail
of rows lapping down to the water, the tail's fan over the screw, between them the helmet the crew steers from and the round fighting top on it. The stock ship
is bare: a timber bulwark from the wale up, decks between iron, coamings round the two bays, a pair of great lames hooked over the rail each side of the helmet,
ribs over the engine's casing. What the bays carry is kits.py's, the armour armour.py's, the lines they all share lines.py's.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/crayfish/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_crayfish_body.mesh, madbeep_crayfish_rudder.mesh (its origin on its stock, RUDDER), a mesh for each of the bays' attachments and each tier of
armour (all drawn over the body, in its space) and madbeep_crayfish_laced.material; --picture also draws the ship from above for its window.

The aft deck's top is at AFT, the fore deck's at FORE, the bridge's floor at FLOOR, the fighting top's at ROOF: the seats and lights of Crayfish.cs stand on them.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from common.blendkit import PICTURE, picture, reset, write_tiled_materials  # noqa: E402
from kits import lacedkit as wk  # noqa: E402
from kits.lacedkit import Frame, Shape, UP, V, beam, crate, drum, finish, lamp, lid, moved, node, panel, plate, seat, seed, skirt, wall, wheel  # noqa: E402
from vehicles.crayfish import armour  # noqa: E402
from vehicles.crayfish import kits  # noqa: E402
from vehicles.crayfish import lines as cl  # noqa: E402
from vehicles.crayfish import shell as cs  # noqa: E402
from vehicles.crayfish.lines import (AFT, AFT_BAY, BACK, BOARDING, BOW, FLOOR, FORE, FORE_BAY, FRONT, HATCH, HATCH_R, HATCH_RIM, HAWSE_GAP, HEAD, LAMES,  # noqa: E402
                                     RAIL, ROOF, SKULL, SLOTS, STERN, TAIL, TEMPLE, TOP_R, TOP_Z, WALE, WAY, around, at_rail, cap, deck_at, edge, g, half, lifted,
                                     skull_line, spread, wale, whole)
from vehicles.crayfish.shell import Shell, chain, coaming, coil, colours, forged, funnel, ladder, leaf, planks, rand, round_floor, strakes, toward  # noqa: E402

out = sys.argv[sys.argv.index("--") + 1:][1]
reset()
seed(5)
m = colours()
light = dict(m, tie=m["hemp"])          # laced with light cord: on bare steel; on pale lacquer the ties are dark
parts = []
SCREW, RUDDER = (0.0, -6.9, -97.5), (0.0, -4.0, -103.6)
# The side thrusters' mouths in the hull (z, y, radius), there whether a set is fitted or not: at the bow where the framework has the thruster (0.4 of the
# length), at the stern before that place, where the hull still has a side under the water.
TUNNELS = ((89.6, -2.2, 2.4), (-74.0, -3.6, 2.9))


def add(*got):
    for ob in got:
        parts.extend(ob)


def ship(make, name, *args, mats=None, **kw):
    return cl.ship(make, name, mats or m, *args, **kw)


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

def build_hull():
    zs = [-95, -90, *spread(-80, 48, 12), 58, 68, 78, 88, 96, 102, 106]
    lines = []
    for z in zs:
        w = half(min(z, 95)) * (1 - 0.55 * max(0, (z - 92) / 14) ** 1.5) * (1 - 0.25 * max(0, (-88 - z) / 7))
        rise = 0.5 * max(0, (z - 48) / 58) ** 2.2 + 0.62 * max(0, (-62 - z) / 33) ** 1.7
        top = wale(z) - 0.6
        side = [(1, top), (1, -4.0), (0.975, -7.4), (0.88, -10.2), (0.62, -11.6), (0, -11.9)]
        side = [(u * w, y + (top - y) * rise) for u, y in side]
        lines.append([V((x, y, z)) for x, y in side] + [V((-x, y, z)) for x, y in side[-2::-1]])
    hull = Shell(lines, -1, 0.9, 0.7, 1.2).build("hull", m, "lame", lining=None, corner=0.5)
    add(hull)
    lay = cs.surface(hull[0])
    for z, y, r in TUNNELS:
        for side in (-1, 1):
            add(cs.tunnel(f"tunnel{side}{z}", m, lay, (side * half(z), y, z), (side, 0, 0), r))
    s = Shape("ends")
    for line, way in ((lines[0], -1), (lines[-1], 1)):
        toward(s, s.add(line, 0.7), Vector((0, 0, way)), m["lame"])
    parts.append(s.build())
    # The bare sides: boards hung from the wale into the water, laced with light cord.
    for side in (-1, 1):
        zs = [STERN - 3, -80, -70, -60, -48, -34, 0, 48, 60, 70, 80, 88, BOW + 1]
        boards = lambda: ship(skirt, f"side{side}", [g(side * (half(z) + 0.5), wale(z) - 0.4, z) for z in zs], 4.7, rows=1, flare=-0.2, belt=False, inside=g(0, 5, 0), ties=2, wide=2.3, mats=light)  # noqa: B023, E731
        add(lifted(lambda: whole(boards), (-18.5, 2.9, -86.7)))
        zs = [STERN - 1.5, -80, -70, -58, -45, -34, -10, 15, 48, 60, 72, 84, BOW + 1.5]
        for i, (a, b) in enumerate(zip(zs, zs[1:])):
            add(ship(beam, f"wale{side}{i}", g(side * (half(a) + WALE), wale(a), a), g(side * (half(b) + WALE), wale(b), b), "M", up=(0, 1, 0), ends="none"))


def build_decks():
    # The after deck, the fore deck and the gangways beside the helmet: planks lying along the ship under iron bars, an iron edge round them.
    def bay(x, z0, z1):
        def sides(zs):
            def at(z, k):
                inside = z0 - 0.1 < zs[k] and zs[k + 1] < z1 + 0.1
                e = edge(z) - 0.6
                return [(-e, -x - 0.8), (x + 0.8, e)] if inside else [(-e, e)]
            return at
        return sides
    aft = [-90.0, *spread(AFT_BAY[1], AFT_BAY[2], 5), BACK]
    fore = [FRONT - 1, *spread(FORE_BAY[1], FORE_BAY[2], 4), BOW + 1]
    add(planks("aftdeck", m, aft, bay(*AFT_BAY)(aft), AFT), planks("foredeck", m, fore, bay(*FORE_BAY)(fore), FORE))
    way = [BACK, -14.0, -2.0, 10.0, 22.0, 34.0, FRONT]
    add(planks("gangways", m, way, lambda z, k: [(-edge(z) + 0.4, -15.6), (15.6, edge(z) - 0.4)], WAY, wide=2.5, bar=1.4))
    for (x, z0, z1), y, n, name in ((AFT_BAY, AFT, 6, "aft"), (FORE_BAY, FORE, 5, "fore")):
        add(cs.hatch_boards(f"{name}bay", m, x, z0, z1, y, n), coaming(f"{name}coaming", m, x, z0, z1, y))
    for side in (-1, 1):
        # Two steps from the gangway up to the fore deck.
        for i in range(2):
            y = WAY + (FORE - WAY) * (i + 1) / 3
            add(cs.timber(f"step{side}{i}", m, (side * 16.0, y - 0.6, 41.4 + 1.9 * i), (side * 22.8, y - 0.6, 41.4 + 1.9 * i), 2.6, 1.6))
    # What closes the fore deck's after end beside the helmet, and the after deck's step down to the gangways.
    s = Shape("breaks")
    for z, y0, y1, way_ in ((FRONT - 1, WAY - 1, FORE, -1), (BACK - 0.3, WAY - 2, AFT - 0.1, 1)):
        toward(s, s.add([(-edge(z), y0, z), (edge(z), y0, z), (edge(z), y1, z), (-edge(z), y1, z)], 0.7), Vector((0, 0, way_)), m["frame"])
    parts.append(s.build())


# --- the bulwark, the rails over it and what hangs on them ----------------------------------------------------------------------------------

def build_bulwark():
    """Timber from the wale to the bulwark's cap, inside and out, iron straps over the joints; open where people board and where the anchor's chain goes out."""
    for side in (-1, 1):
        runs = [[STERN + 0.6, -78.5, -69.5, -61.0, -53.0, -44.5, BOARDING[0]], [BOARDING[1], -15.5, -4.0, 8.0, 20.0, 32.0, FRONT - 1, 52.0, 60.5, 69.0, 77.0]]
        runs += [[HAWSE_GAP[1], BOW - 0.6]] if side > 0 else []
        runs[1] += [HAWSE_GAP[0]] if side > 0 else [85.5, BOW - 0.6]
        for k, zs in enumerate(runs):
            line = [(side * edge(z), z) for z in zs]
            add(strakes(f"bulwark{side}{k}", m, line, lambda z: wale(z) + 1.1, lambda z: cap(z) - 0.5, 3))
            for (a, b), pair in zip(zip(zs, zs[1:]), zip(line, line[1:])):
                y = deck_at((a + b) / 2)
                add(strakes(f"inside{side}{a}", m, [(x - side * 0.2, z) for x, z in pair], lambda z: y - 0.2, lambda z: cap(z) - 0.65, 2, way=-1))  # noqa: B023
            add(forged(f"cap{side}{k}", m, [(side * edge(z), cap(z), z) for z in zs], 2.7, 1.5, (1, 0, 0)))
            for z in zs[1:-1]:
                s = Shape(f"strap{side}{z}")
                cs.flat(s, m, V((side * (edge(z) + 0.86), wale(z) + 1.2, z)), V((side * (edge(z) + 0.86), cap(z) - 0.6, z)), Vector((side, 0, 0)), 1.5, 0.35)
                parts.append(s.build())
            for z in (zs[0], zs[-1]):
                add(beam(f"bulwarkend{side}{z}", m, (side * edge(z), wale(z) + 0.8, z), (side * edge(z), cap(z) + 0.9, z), 2.2, up=(1, 0, 0), ends="none"))
        # In the gaps the side goes up to the deck only.
        for a, b in (BOARDING, HAWSE_GAP) if side > 0 else (BOARDING,):
            y = deck_at(a)
            add(strakes(f"sill{side}{a}", m, [(side * edge(a), a), (side * edge(b), b)], lambda z: wale(z) + 1.1, lambda z: y - 0.1, 1 if y == AFT else 2))  # noqa: B023
            add(beam(f"sillbar{side}{a}", m, (side * (edge(a) + 0.1), y, a), (side * (edge(b) + 0.1), y, b), 1.6, ends="none"))
        # A cord across the way aboard, and rungs down the side under it.
        a, b = (V((side * edge(z), cap(z) - 0.4, z)) for z in BOARDING)
        s = Shape(f"gapcord{side}")
        cs.tubed(s, [a.lerp(b, t) - UP * (1.1 * math.sin(math.pi * t)) for t in (0.06, 0.25, 0.5, 0.75, 0.94)], 0.3, m["hemp"])
        parts.append(s.build())
        for i, y in enumerate((8.6, 5.6, 2.6)):
            z = sum(BOARDING) / 2
            c = V((side * (half(z) + (WALE + 2.6 if i == 0 else 2.6)), y, z))
            add(forged(f"rung{side}{i}", m, [c + Vector((-side * 2.4, 0.1, -2.9)), c + Vector((side * 0.4, 0, -2.6)), c + Vector((side * 0.4, 0, 2.6)), c + Vector((-side * 2.4, 0.1, 2.9))], 0.9, 0.7, (0, 1, 0), "raw"))


def build_rails():
    for name, high in RAIL.items():
        zs = SLOTS[name]
        for side in (-1, 1):
            for i, z in enumerate(spread(zs[0], zs[-1], 3)):
                add(beam(f"rail{name}{side}p{i}", m, at_rail(side, z, cap(z)), at_rail(side, z, high + 0.4), 1.5, up=(1, 0, 0), ends="none"), node(f"rail{name}{side}n{i}", m, at_rail(side, z, high), 1.15, (0, 0, 1), wedge=False))
            add(forged(f"rail{name}{side}", m, [at_rail(side, z, high) for z in zs], 1.5, 1.5, (1, 0, 0)))
            for i in range(5):
                if (name, i) in LAMES:
                    add(armour.great_lame(m, name, side, i))
    p, q = (at_rail(1, z, RAIL["aft"] + 1.7) for z in (SLOTS["aft"][3] - 1.4, SLOTS["aft"][4] + 0.2))
    roll("tarp", p, q, 1.7)


def roll(name, a, b, r, mat="canvas"):
    """A rolled tarpaulin from a to b, tied with two cords."""
    a, b = V(a), V(b)
    s = Shape(name, Frame(a, b - a))
    n, length = 10, (b - a).length
    rows = [(0, 0.55), (0.02, 0.9), (0.2, 1.02), (0.3, 0.86), (0.4, 1.03), (0.62, 1.0), (0.7, 0.86), (0.8, 1.02), (0.98, 0.92), (1, 0.55)]
    rings = [s.add([(r * k * math.cos(math.tau * i / n) * rand(0.94, 1.05), r * k * 0.92 * math.sin(math.tau * i / n), t * length) for i in range(n)], 0.95) for t, k in rows]
    for p, q in zip(rings, rings[1:]):
        s.loft(p, q, m[mat])
    s.cap(rings[0], m[mat], 0.8, back=True)
    s.cap(rings[-1], m[mat], 0.8)
    add([s.build()])
    for t in (0.3, 0.7):
        add(wk.grip(f"{name}{t}", m, a.lerp(b, t - 0.025), a.lerp(b, t + 0.025), r * 0.95, 1))


# --- the head and the tail ------------------------------------------------------------------------------------------------------------------

HEAD_CUTS = {0: [0.36, 0.64], 1: [0.27, 0.5, 0.73], 2: [0.36, 0.64], 3: [0.27, 0.5, 0.73], 4: [0.36, 0.64], 5: [0.5]}
TAIL_CUTS = {0: [0.36, 0.64], 1: [0.28, 0.5, 0.72], 2: [0.36, 0.64], 3: [0.5], 4: [0.5]}


def build_ends():
    head = Shell(HEAD)
    add(head.build("head", m, "great", HEAD_CUTS, mats={0: "ash"}))
    add(head.ties("headties", m, [(i, t) for i in range(4) for t in ((0.17, 0.31, 0.69, 0.83) if i % 2 else (0.24, 0.76))], "strap", size=0.8))
    tail = Shell(TAIL)
    add(tail.build("tail", m, "great", TAIL_CUTS, mats={0: "ash", 2: "ash"}))
    add(tail.ties("tailties", m, [(i, t) for i in range(3) for t in TAIL_CUTS[i]], mats={0: "strap", 2: "strap"}, size=0.75))
    for name, line in (("headrim", HEAD[0]), ("tailrim", TAIL[0])):      # a forged hoop round each mouth
        add(forged(name, m, [p + Vector((0, -0.5, -0.5 if name == "headrim" else 0.5)) for p in line], 1.7, 1.5, (0, 0, 1)))
    for z, side in ((BOW, 1), (BOW, -1), (STERN, 1), (STERN, -1)):
        add(ship(node, f"pivot{side}{z}", g(side * (half(z) + WALE + 1.6), wale(z) + 0.2, z), 3.0, (side, 0, 0)))
    # The tail fan: five broad boards spread over the screw round one guard plate, the middle one uppermost.
    for i, (turn, long, mat) in enumerate(((-62, 11.2, "great"), (62, 11.2, "great"), (-32, 12.0, "great"), (32, 12.0, "great"), (0, 12.5, "ash"))):
        add(fan_board(f"fan{i}", turn, long, 0.75 * (i // 2), mat))
    add(ship(node, "fanhub", g(*(V(FAN) + FAN_UP * 2.9 + FAN_BACK * 0.9)), 1.9, tuple(FAN_UP), tuple(FAN_BACK)))


FAN, FAN_SLOPE = (0.0, 17.6, -99.2), math.radians(36)
FAN_BACK, FAN_UP = Vector((0, -math.sin(FAN_SLOPE), -math.cos(FAN_SLOPE))), Vector((0, math.cos(FAN_SLOPE), -math.sin(FAN_SLOPE)))


def fan_board(name, turn, long, lift, mat, wide=10.0, thick=0.9):
    a = math.radians(turn)
    out_ = FAN_BACK * math.cos(a) + Vector((1, 0, 0)) * math.sin(a)
    return leaf(name, m, V(FAN) + FAN_UP * lift + out_ * 1.0, FAN_UP.cross(out_), FAN_UP, [(0.2, 0.0), (0.75, 0.35 * long), (0.7, 0.7 * long), (-0.2, long)], wide,
                [(0.0, 0.34), (0.2, 0.52), (0.45, 0.76), (0.7, 0.95), (0.84, 1.0), (0.93, 0.86), (0.98, 0.62), (1.0, 0.4)], thick, 0.5, mat, "board", up=out_)


# --- the engine's casing --------------------------------------------------------------------------------------------------------------------

CASE_X, CASE_TOP, CASE_BACK, CASE_FRONT = 15.4, 21.8, BACK, -4.5
FUNNEL, FUNNEL_TO, FUNNEL_L = (9.8, CASE_TOP, -15.0), Vector((0, 1, -0.12)).normalized(), 17.0


def build_casing():
    """Over the engine: a low house of boards with vents, its top a deck with a grating; ribs from the wale over the gangways to its shoulders."""
    k = 1.5
    for side in (-1, 1):
        case = whole(lambda: ship(wall, f"case{side}", g(side * CASE_X, WAY, CASE_BACK, k=k), g(side * CASE_X, WAY, CASE_FRONT, k=k), (CASE_TOP - WAY - 0.8) / k,
                                  ["vent", "plain"] if side < 0 else ["plain", "vent"], out=(side, 0, 0), pitch=7.4, lean=-0.8 / k, k=k, mats=light))
        add(cs.apart(case, m, (side, 0, 0)))
        for i, z in enumerate((-25.0, -15.5, -6.0)):
            line = [(24.2, wale(z) + 0.5), (25.6, 13.6), (25.6, 16.6), (24.0, 19.6), (20.6, 21.6), (14.6, 22.3)]
            add(forged(f"rib{side}{i}", m, [(side * x, y, z) for x, y in line], 1.7, 1.3))
            add(node(f"ribfoot{side}{i}", m, (side * 14.9, 22.6, z), 1.5, (0, 1, 0), wedge=False))
    bulkhead = whole(lambda: ship(wall, "bulkhead", g(-CASE_X, AFT, CASE_BACK, k=k), g(CASE_X, AFT, CASE_BACK, k=k), (CASE_TOP - AFT - 0.8) / k, ["vent", "hatch", "vent"], out=(0, 0, -1), pitch=7.0, k=k, mats=dict(light, paint=m["ash"])))
    add(cs.apart(bulkhead, m, (0, 0, -1)))
    zs = [CASE_BACK - 0.6, -10.0, CASE_FRONT + 1]
    add(planks("casetop", m, zs, lambda z, i: [(-14.9, -6.2), (6.2, 14.9)] if i == 0 else [(-14.9, 14.9)], CASE_TOP, bar=1.5))
    add(panel("grating", m, Frame((0, CASE_TOP - 0.85, (zs[0] + zs[1]) / 2), (0, 1, 0), (0, 0, 1)), 12.4, zs[1] - zs[0] - 0.4, "grating"))
    s, x = Shape("shaft"), 6.6
    toward(s, s.add([(-x, CASE_TOP - 3, zs[0]), (x, CASE_TOP - 3, zs[0]), (x, CASE_TOP - 3, zs[1]), (-x, CASE_TOP - 3, zs[1])], 0.6), UP, m["hole"])
    for a, b, w in (((-x, zs[0]), (x, zs[0]), (0, 0, 1)), ((-x, zs[1]), (x, zs[1]), (0, 0, -1)), ((-x, zs[0]), (-x, zs[1]), (1, 0, 0)), ((x, zs[0]), (x, zs[1]), (-1, 0, 0))):
        toward(s, s.add([(a[0], CASE_TOP - 3, a[1]), (b[0], CASE_TOP - 3, b[1]), (b[0], CASE_TOP - 0.2, b[1]), (a[0], CASE_TOP - 0.2, a[1])], 0.7), V(w), m["hole"])
    parts.append(s.build())
    for x in (-CASE_X + 0.6, CASE_X - 0.6):
        add(beam(f"caseedge{x}", m, (x, CASE_TOP, CASE_BACK - 0.8), (x, CASE_TOP, CASE_FRONT + 0.5), 1.7, ends="none"))
    add(beam("caseedge", m, (-CASE_X, CASE_TOP, CASE_BACK - 0.6), (CASE_X, CASE_TOP, CASE_BACK - 0.6), 1.9))
    for side in (-1, 1):
        x, y, z = FUNNEL
        add(funnel(f"funnel{side}", m, (side * x, y, z), FUNNEL_TO, FUNNEL_L, mat="bone", pipe=side if side > 0 else 0))
    # Up from the after deck to the casing, and on to the fighting top.
    add(ladder("ladder0", m, (10.4, AFT, CASE_BACK - 1.9), (10.4, CASE_TOP + 0.4, CASE_BACK - 1.5), over=5.0))
    add(ladder("ladder1", m, (0, CASE_TOP, -9.4), (0, ROOF + 0.6, TOP_Z - TOP_R - 0.4), over=5.5))


# --- the helmet -----------------------------------------------------------------------------------------------------------------------------

def build_helmet():
    lines = [skull_line(*p) for p in SKULL]
    front, back = Shell(lines[3::-1]), Shell(lines[3:])
    boards = front.build("skullfront", m, "bone")
    cs.pierce(boards, (HATCH[0], HATCH_RIM, HATCH[1]), HATCH_R + 0.2)
    add(boards, back.build("skullback", m, "bone", {2: [0.36, 0.64]}))
    add(front.ties("frontties", m, [(0, t) for t in (0.24, 0.41, 0.59, 0.76)] + [(1, t) for t in (0.24, 0.41, 0.59, 0.76)], "strap"))
    add(back.ties("backties", m, [(i, t) for i in (0, 1) for t in (0.25, 0.75)], "strap"))
    # The roof's edge over the slit: a thick lip.
    add(forged("lip", m, [p + Vector((0, 0.5, 0.35)) for p in lines[0]], 1.7, 1.9, (0, 0, 1), "bone"))
    # The breast under the slit: one row of boards round it, a strap on them, a bar on their heads; timber below it along the gangways.
    x, c = 19.0, 8.0
    plan = [(-x, -3.6), (-x, 41.6 - c), (-x + 0.13 * c, 41.6 - 0.5 * c), (-x + 0.5 * c, 41.6 - 0.13 * c), (-x + c, 41.6)]
    plan = plan + [(-a, b) for a, b in plan[::-1]]
    add(lifted(lambda: whole(lambda: ship(skirt, "breast", [g(a, 24.4, b) for a, b in plan], 4.4, rows=1, flare=0.3, inside=g(0, 20, 17), ties=2, wide=2.1, mat="bone")), (-21.5, 17.9, 9.4)))
    add(forged("sill", m, [(a * 1.01, 24.6, b) for a, b in plan], 1.9, 1.3, (0, 1, 0)))
    for side in (-1, 1):
        add(strakes(f"flank{side}", m, [(side * 15.2, z) for z in (-4.0, 8.0, 20.0, 32.0, 44.0)], lambda z: WAY, lambda z: FLOOR - 0.7, 2))
        for i, z in enumerate((-3.0, 8.0, 20.0, 32.0)):
            add(forged(f"flankpost{side}{i}", m, [(side * 16.2, WAY + 0.2, z), (side * 16.6, WAY + 2.6, z), (side * 19.4, 16.6, z)], 1.5, 1.1))
        add(ship(node, f"temple{side}", g(side * (TEMPLE[0] + 1.5), *TEMPLE[1:]), 2.6, (side, 0, 0)))
    for i, (a, b, top) in enumerate(((-9.8, 40.4, 33.0), (9.8, 40.4, 33.0), (-18.0, 31.4, 32.4), (18.0, 31.4, 32.4))):
        add(beam(f"post{i}", m, (a, FLOOR - 0.6, b), (a * (0.97 if i < 2 else 1), top, b - (1.6 if i < 2 else 0.5)), "S", up=(0, 0, 1), ends="none"))
    # Inside: planks, the helm, a seat for the port post behind the slit and a high one for the starboard post under its hatch.
    add(planks("bridge", m, [-3.6, 11.0, 26.0, 40.8], lambda z, k: [(-18.0, 18.0)], FLOOR, bars=False))
    s = Shape("aftwall")
    toward(s, s.add([(-18, FLOOR, -3.4), (18, FLOOR, -3.4), (18, 31, -1.5), (-18, 31, -1.5)], 0.8), Vector((0, 0, 1)), m["board"])
    parts.append(s.build())
    add(seat("helm", m, HELM), wheel("wheel", m, HELM, HELM[2] + 8.6), seat("postport", m, POST_PORT[0], yaw=POST_PORT[1]))
    add(beam("dash", m, (-8.0, FLOOR + 7.0, HELM[2] + 8.6), (8.0, FLOOR + 7.0, HELM[2] + 8.6), "L", ends="none"))
    for x in (-7.0, 7.0):
        add(beam(f"dashleg{x}", m, (x, FLOOR - 0.5, HELM[2] + 8.6), (x, FLOOR + 6.4, HELM[2] + 8.6), "M", up=(0, 0, 1), ends="none"))
    at, yaw = POST_STBD
    add(seat("poststbd", m, at, yaw=yaw))
    x, y, z = at
    add(beam("stand", m, (x, FLOOR, z + 0.6), (x, y - 0.4, z + 0.6), "L", up=(0, 0, 1), ends="none"), node("standfoot", m, (x, FLOOR + 0.4, z + 0.6), 3.0, UP, wedge=False), node("standtop", m, (x, y - 0.85, z + 1.4), 4.6, UP, wedge=False))
    add(hatchway())


def hatchway(r=HATCH_R):
    """The starboard post's hatch: a rim standing on the skull."""
    x, z = HATCH
    s = Shape("hatch", Frame((x, HATCH_RIM, z), (0, 1, 0), (0, 0, 1)))
    n = 14
    ring_ = lambda q, w, d=1.0: s.add([(q * math.cos(a), q * math.sin(a), w) for a in (math.tau * (i + 0.5) / n for i in range(n))], d)  # noqa: E731
    rows = [ring_(r + 1.0, -4.2, 0.7), ring_(r + 0.7, -0.4), ring_(r + 0.45, 0.0), ring_(r - 0.2, 0.0), ring_(r - 0.45, -0.4), ring_(r - 0.45, -3.6, 0.6)]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        s.loft(a, b, m["iron" if i < 4 else "frame"], [rand(0.9, 1.15) for _ in range(n)])
    got = [s.build()]
    # Its lid is two leaves, laid open to both sides on the skull.
    for e, drop in ((-1, 0.85), (1, 0.10)):
        out_ = Vector((e * math.cos(drop), -math.sin(drop), 0))
        up = Vector((e * math.sin(drop), math.cos(drop), 0))
        hinge, q, arc = V((x + e * (r + 1.0), HATCH_RIM - (0.6 if e < 0 else 0.1), z)), Shape(f"hatchleaf{e}"), [math.pi * (k / 8 - 0.5) for k in range(9)]
        q.new(rand(0.95, 1.05))
        low, high = (q.add([hinge + out_ * (0.3 + 0.9 * r * math.cos(a)) + Vector((0, 0, r * math.sin(a))) + up * h for a in arc], d) for h, d in ((0.0, 0.7), (0.75, 1.0)))
        toward(q, high, up, m["great"])
        toward(q, low, -up, m["bone"])
        for k in range(9):
            f = (low[k], low[(k + 1) % 9], high[(k + 1) % 9], high[k])
            toward(q, f, sum((q.v[i] for i in f), Vector()) / 4 - hinge - out_ * 0.4 * r, m["edge"] if k % 3 == 1 else m["great"])
        got.append(q.build())
        for w in (-0.45, 0.45):
            c = hinge + Vector((0, 0, w * r))
            got += forged(f"hatchhinge{e}{w}", m, [c - out_ * 1.0 + up * 0.5, c + up * 1.0, c + out_ * (0.72 * r) + up * 0.95], 1.0, 0.45, (0, 0, 1))
    return got


# --- the fighting top -----------------------------------------------------------------------------------------------------------------------

def build_top():
    s = Shape("pedestal", Frame((0, 32.0, TOP_Z), (0, 1, 0), (0, 0, 1)))
    wk._turned(s, [(0.0, 9.6), (3.4, 9.6), (4.6, 11.8), (5.0, 12.3)], m["frame"], 20)
    parts.append(s.build())
    for i in range(8):          # brackets from the skull to the floor's rim
        a = math.radians(22.5 + 45 * i)
        d = Vector((math.sin(a), 0, -math.cos(a)))
        c = Vector((0, 0, TOP_Z))
        add(forged(f"bracket{i}", m, [c + d * 12.8 + UP * 32.6, c + d * 12.6 + UP * 34.6, c + d * 13.2 + UP * 37.0], 1.5, 1.1, tuple(d.cross(UP))))
    add(round_floor("topfloor", m, (0, ROOF, TOP_Z), TOP_R - 0.4))
    add(whole(lambda: ship(skirt, "topboards", [p / 2 for p in around(TOP_R + 0.2, ROOF + 7.6)], 4.4, rows=1, flare=-0.75, belt=False, inside=g(0, 40, TOP_Z), ties=2, wide=2.1, mat="bone")))
    add(forged("tophoop", m, around(TOP_R + 1.15, ROOF + 0.2, 14), 1.7, 1.1, (0, 1, 0)))
    line = around(TOP_R + 2.0, ROOF + 3.4, 16)
    s = Shape("topstrap")
    wk._band(s, m, line, [Vector((p.x, 0, p.z - TOP_Z)).normalized() for p in line], UP, 1.9, thick=0.35, deep=0.5)
    parts.append(s.build())
    for side, nm in ((1, "port"), (-1, "stbd")):
        x, y, z = WATCH
        add(seat(f"watch_{nm}", m, (side * x, y, z), yaw=side * WATCH_YAW))


# --- what works on the decks ----------------------------------------------------------------------------------------------------------------

WINCH, HAWSE = (0.0, FORE, 92.4), (24.0, 18.6, 86.0)       # the windlass; the roller over the side the anchor's chain runs over


def build_gear():
    add(cs.windlass("winch", m, WINCH, half=6.4, links=(1.6, 5.2)))
    x, y, z = HAWSE
    # The cathead: a beam over the port side with a roller at its end; the chain comes to it from the windlass.
    add(beam("cathead", m, (13.6, FORE + 1.0, z), (x + 1.0, FORE + 1.0, z), "M"), node("catheadfoot", m, (14.4, FORE + 0.4, z), 1.8, UP, wedge=False))
    for e in (-1, 1):
        add(forged(f"cheek{e}", m, [(x - 1.6, FORE + 1.0, z + e * 0.95), (x + 0.4, FORE + 2.0, z + e * 0.95), (x + 1.3, FORE + 1.2, z + e * 0.95)], 0.4, 1.5, (0, 0, 1)))
    s = Shape("roller", Frame((x, FORE + 1.5, z - 0.9), (0, 0, 1)))
    wk._turned(s, [(0, 1.1), (0.4, 0.75), (1.4, 0.75), (1.8, 1.1)], m["raw"], 10)
    parts.append(s.build())
    add(chain("cable", m, [(3.6, FORE + 5.5, WINCH[2] - 0.3), (13.0, FORE + 3.0, 88.0), (x - 0.8, FORE + 2.7, z), (x + 0.3, FORE + 2.6, z), (x + 1.0, FORE + 1.4, z)], 1.5, 1.0))
    for i, (x, y, z, rope) in enumerate(((20.4, AFT, -84.0, False), (-19.8, AFT, -84.0, True), (21.0, FORE, 48.4, True), (-21.0, FORE, 48.4, False), (-17.2, FORE, 91.4, True))):
        add(cs.bitts(f"bitts{i}", m, (x, y + 0.1, z), rope=rope))
    # Ways below: a round lid before the helmet, one behind the after bay; stores, and a plank to go ashore on.
    add(lid("lidfore", m, (-9.5, FORE + 0.5, 47.0), 2.7), lid("lidaft", m, (8.6, AFT + 0.5, -84.4), 2.9))
    add(coil("coil0", m, (14.6, AFT, -85.0), 2.2), coil("coil1", m, (12.6, FORE, 92.4), 2.2))
    add(crate("chest", m, (9.6, FORE, 47.2), 5.4, 4.2, 8.0, yaw=90), drum("cask", m, (-12.4, AFT + 3.9, -29.2), UP, 2.3, 7.6, cradle=0))
    a, b = SLOTS["aft"][1] - 1, SLOTS["aft"][4]
    add(cs.gangplank("gangplank", m, (-edge(a) + 1.8, AFT + 0.1, a), (-edge(b) + 1.8, AFT + 0.1, b), (-0.1, 1, 0), (1, 0, 0)))
    # The bent ends' mouths: boards across them, the crew's bunks and stores behind; sailcloth over the way in.
    mouth("forepeak", BOW + 1.6, FORE, HEAD[0], -1, (-6.0, 5.0))
    mouth("aftpeak", STERN - 1.9, AFT, TAIL[0], 1, (-10.0, 1.0))


def mouth(name, z, floor, rim, way, door):
    """A wall under a bent end: upright boards from the deck to the rim, a cloth hung over the opening from door[0] to door[1]; way: the side people see."""
    s = Shape(name)
    top = lambda x: next((a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x) for a, b in zip(rim, rim[1:]) if min(a.x, b.x) <= x <= max(a.x, b.x) and a.x != b.x), floor + 1)  # noqa: E731
    wide = max(p.x for p in rim) - 0.5
    n = round(2 * wide / 3.0)
    for i in range(n):
        x0, x1 = -wide + 2 * wide * i / n + 0.1, -wide + 2 * wide * (i + 1) / n - 0.1
        if door[0] <= (x0 + x1) / 2 <= door[1] or min(top(x0), top(x1)) < floor + 1:
            continue
        p = V((0, 0, z + rand(-0.1, 0.1)))
        cs._plank(s, m, [p + V((x0, floor - 0.4, 0)), p + V((x1, floor - 0.4, 0)), p + V((x1, max(floor, top(x1) - 0.3), 0)), p + V((x0, max(floor, top(x0) - 0.3), 0))], Vector((0, 0, -way)), m["planks"], 0.6)
    s.new(0.6)
    toward(s, s.add([(-wide, floor - 0.4, z - way * 0.8), *[(p.x, max(floor, p.y), z - way * 0.8) for p in rim], (wide, floor - 0.4, z - way * 0.8)], 0.5), Vector((0, 0, way)), m["hole"])
    parts.append(s.build())
    c, folds = Shape(f"{name}cloth"), 11
    rows = []
    for v, swing in ((1.0, 0.3), (0.5, 0.65), (0.06, 1.0)):
        row = []
        for i in range(folds + 1):
            x = door[0] + 0.2 + (door[1] - door[0] - 0.4) * i / folds
            row.append((x, floor + (top(x) - 0.7 - floor) * v + (0.4 * abs(math.sin(i * 1.7)) if v < 0.4 else 0), z + way * (0.55 + 0.5 * swing * math.sin(i * math.pi / 2 + 0.6))))
        rows.append(c.add(row, 0.75 + 0.25 * v))
    for a, b in zip(rows, rows[1:]):
        for i in range(folds):
            toward(c, (a[i], a[i + 1], b[i + 1], b[i]), Vector((0, 0, way)), m["canvas"])
    parts.append(c.build())


def build_lights():
    add(lamp("search", m, SEARCHLIGHT, (0, -0.2, 1), size=6.0, foot=1.4))
    x, y, z = MASTHEAD
    add(forged("mast", m, [(x, 32.5, z - 1.4), (x, y + 2.6, z - 1.4)], 1.5, 1.5), node("mastfoot", m, (x, 33.6, z - 1.4), "M", UP, wedge=False))
    add(lamp("masthead", m, MASTHEAD, size=2.8, foot=0))
    for side in (-1, 1):
        x, y, z = SIDELIGHT
        add(lamp(f"sidelight{side}", m, (side * x, y, z), (side * 0.6, 0, 0.8), size=2.8, foot=1.0))
    add(lamp("headlamp", m, HEAD_LAMP, (0, -0.1, 1), size=4.4, foot=0.9))
    add(lamp("decklamp", m, DECK_LAMP, (0, -0.5, -1), size=3.8, foot=1.3))
    add(lamp("sternlight", m, STERN_LIGHT, (0, 0, -1), size=2.8, foot=0.8))


def build_rudder():
    """The rudder: one big plate on its stock, a strap of iron on each side."""
    x, y, z = RUDDER
    got = plate("rudder", m, Frame((-0.6, -7.2, z - 1.8), (1, 0, 0)), 8.0, 10.4, thick=1.2, mat="great", rivets=False)
    got += beam("stock", m, (0, -12.8, z), (0, 9.0, z), 1.8, up=(0, 0, 1), ends="none")
    return got


def build_shaft():
    x, y, z = SCREW
    add(forged("shaft", m, [(0, y + 0.8, z + 22.0), (0, y, z + 0.8)], 1.5, 1.5, (1, 0, 0)))
    s = Shape("skeg")
    s.bar(V((0, -11.4, -64.0)), V((0, -12.4, -99.0)), Vector((0.8, 0, 0)), Vector((0, 1.0, 0)), m["frame"])
    parts.append(s.build())


HELM, POST_PORT, POST_STBD = (0.0, FLOOR, 30.4), ((10.8, FLOOR, 27.0), 38), ((HATCH[0], 25.0, 29.2), -32)      # the seats' points, the posts' yaws
WATCH, WATCH_YAW = (5.6, ROOF, TOP_Z + 0.6), 38
SEARCHLIGHT, MASTHEAD, SIDELIGHT = (0.0, ROOF + 11.2, TOP_Z + 14.4), (-9.6, 54.0, -1.0), (24.0, 29.0, 46.0)
HEAD_LAMP, DECK_LAMP, STERN_LIGHT = (-8.0, 28.4, 97.0), (-10.4, 25.0, -27.2), (0.0, 21.8, -101.0)

build_hull()
build_decks()
build_bulwark()
build_rails()
build_ends()
build_casing()
build_helmet()
build_top()
build_gear()
build_shaft()
build_lights()
PREFIX = "madbeep_crayfish_laced_"
used = finish("body", parts, f"{out}/meshes/madbeep_crayfish_body.mesh", PREFIX, low=-4, high=11)
rudder = moved(build_rudder(), -RUDDER[0], -RUDDER[1], -RUDDER[2])
used += finish("rudder", rudder, f"{out}/meshes/madbeep_crayfish_rudder.mesh", PREFIX, low=-4 - RUDDER[1], high=11 - RUDDER[1])
write = lambda name, got: finish(name, got, f"{out}/meshes/madbeep_crayfish_{name}.mesh", PREFIX, low=-4, high=11)  # noqa: E731
for dice, name, make in ((7, "aft_cabin", kits.cabin), (8, "aft_cargo", kits.cargo), (9, "aft_turrets", kits.triple), (10, "fore_seats", kits.benches), (11, "fore_turrets", kits.twin),
                         (12, "armour_scrap", armour.scrap), (13, "armour_plates", armour.plates), (14, "armour_heavy", armour.heavy)):
    seed(dice)
    used += write(name, make(m))
    bpy.data.objects[name].hide_render = True
write_tiled_materials(f"{out}/materials/madbeep_crayfish_laced.material", PREFIX, used, out)
if PICTURE:
    picture([bpy.data.objects["body"]], PICTURE)
