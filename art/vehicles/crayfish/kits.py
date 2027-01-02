"""What the Crayfish's bays carry, laced boards on timber: the crew cabin, the deck cargo and the triple gun deck on the after bay, the benches and the twin
gun deck on the fore bay. Every function returns a list of Blender objects. The seats and the guns stand where Crayfish.cs has them; a gunner walks round
the gun with it, so a tub is as wide inside as that takes, and its boards end under the gun's swing.
"""
import math

from mathutils import Vector

from kits import lacedkit as wk
from kits.lacedkit import Frame, Shape, UP, V, crate, drum, node, skirt
from vehicles.crayfish.lines import AFT, AFT_BAY, FORE, around, g, ship, spread, whole
from vehicles.crayfish.shell import Shell, _plank, bench, bolts, chest, forged, heap, ladder, planks, round_floor, staves, strakes, timber, tubed

CABIN_ROWS = (-36.6, -46.0, -55.6, -65.2, -74.8)       # the seats' points: five rows, one 7 out on each side of the aisle
BENCH_X, BENCH_Z = 9.4, (57.5, 67.0, 76.5)             # the fore deck's benches along both sides: the seats' points
TUB, GUN_FOOT = 8.4, 8.3                               # a gun tub's floor: its radius, and how far over it a gun's foot stands
SIDE_GUN, STERN_GUN, AFT_FLOOR = (11.0, -50.0), (0.0, -71.0), AFT + 6.0         # the guns' feet: x, z; the tubs' floors
BANDSTAND, BOW_GUN, STAND_FLOOR, BOW_FLOOR = (0.0, 57.5), (0.0, 79.5), FORE + 8.0, FORE + 4.0


def cabin(m):
    """The crew cabin: a house on the bay's coaming, timber to the breast with a row of laced boards on it, open above to the eaves, its roof five rows of
    boards bent from side to side, each over the next one aft; a bench a side in every row."""
    x, z0, z1 = AFT_BAY
    z0, sill, breast, eaves = z0 + 0.2, AFT + 1.2, 20.8, 26.4
    light, parts = dict(m, tie=m["hemp"]), []
    zs = spread(z1 - 0.8, z0 + 0.4, 5)
    for side in (-1, 1):
        for i, z in enumerate(zs):
            parts += timber(f"post{side}{i}", m, (side * x, sill, z), (side * x, eaves, z), 2.0, up=(1, 0, 0))
        parts += timber(f"sill{side}", m, (side * x, breast + 0.4, zs[0]), (side * x, breast + 0.4, zs[-1]), 1.9)
        parts += forged(f"eave{side}", m, [(side * x, eaves + 0.2, zs[0] + 1.4), (side * x, eaves + 0.2, zs[-1] - 1.4)], 2.0, 1.3, (1, 0, 0))
        for way in (1, -1):
            parts += strakes(f"wall{side}{way}", m, [(side * (x - 0.7 + 0.2 * way), z) for z in zs], lambda z: sill, lambda z: breast, 2, way=way)
        parts += whole(lambda: ship(skirt, f"boards{side}", light, [g(side * (x + 0.5), breast + 1.3, z) for z in (zs[0] + 0.8, zs[-1] - 0.8)], 3.9, rows=1, flare=0.25, inside=g(0, 20, -57), ties=2, wide=2.2))  # noqa: B023
    # Its after end: a wall as high as the sides'.
    for way in (1, -1):
        s = Shape(f"end{way}")
        for r in range(2):
            lo, hi = (sill + (breast - sill) * (r + e) / 2 for e in (0.02, 0.98))
            z = zs[-1] - way * 0.9
            _plank(s, m, [V((-x + 1.7, lo, z)), V((-x + 1.7, hi, z)), V((x - 1.7, hi, z)), V((x - 1.7, lo, z))], Vector((0, 0, way)), m["planks"], 0.7)
        parts.append(s.build())
    parts += timber("endsill", m, (0.9 - x, breast + 0.4, zs[-1]), (x - 0.9, breast + 0.4, zs[-1]), 2.2)

    def arch(z, out=0.0, n=14):
        return [V((-(x + 1.5 + out) * math.copysign(abs(math.cos(math.pi * k / n)) ** 0.7, math.cos(math.pi * k / n)), eaves - 0.2 + out + 5.9 * math.sin(math.pi * k / n) ** 0.85, z)) for k in range(n + 1)]
    roof = Shell([arch(z) for z in spread(z1 + 0.6, z0 - 1.0, 5)])
    parts += roof.build("roof", m, "great", {0: [0.34, 0.66], 1: [0.5], 2: [0.34, 0.66], 3: [0.5], 4: [0.34, 0.66]}, mats={0: "ash", 2: "ash", 4: "ash"})
    parts += roof.ties("roofties", m, [(i, t) for i in range(4) for t in (0.13, 0.28, 0.43, 0.57, 0.72, 0.87)], "hemp", {0: "strap", 2: "strap"}, 0.85)
    for i in (0, 2, 3, 5):
        parts += forged(f"hoop{i}", m, [p - UP * 0.9 for p in arch(zs[i])], 1.5, 1.2, (0, 0, 1))
    for i, z in enumerate(CABIN_ROWS):
        for side in (-1, 1):
            parts += bench(f"bench{i}{side}", m, (side * 2.9, AFT, z), (side * 12.6, AFT, z), (0, 0, 1), backed=i > 0)
    return parts


def cargo(m):
    """The deck cargo: a mast with its boom over the bay, chests of laced boards on dunnage, casks, boxes and a heap under a sheet, held by a row of boards on
    timber posts along both sides."""
    x, z0, z1 = AFT_BAY
    light, parts, y = dict(m, tie=m["hemp"]), [], AFT + 0.05
    for side in (-1, 1):
        for i, z in enumerate(spread(z1 - 2.5, z0 + 2.5, 4)):
            parts += timber(f"stake{side}{i}", m, (side * (x - 1.9), y, z), (side * (x - 1.9), y + 10.2, z), 1.9, up=(1, 0, 0))
        parts += timber(f"ledge{side}", m, (side * (x - 1.9), y + 8.6, z1 - 1.2), (side * (x - 1.9), y + 8.6, z0 + 1.2), 1.7)
        parts += whole(lambda: ship(skirt, f"pen{side}", light, [g(side * (x - 0.9), y + 9.2, z) for z in (z1 - 1.0, z0 + 1.0)], 3.9, rows=1, flare=0.0, inside=g(0, 20, -57), ties=2, wide=2.2))  # noqa: B023
    # The chests to port and the boxes to starboard, on dunnage.
    for i, z in enumerate((-41.5, -46.5, -52.5)):
        parts += timber(f"dunnage{i}", m, (-11.8, y + 0.6, z), (11.8, y + 0.6, z), 1.6)
    y += 1.2
    parts += crate("chest0", light, (8.0, y, -42.0), 7.4, 6.6, 10.4, yaw=90) + crate("chest1", light, (7.4, y, -50.6), 7.6, 6.4, 10.8, yaw=88) + crate("chest2", m, (7.6, y + 6.5, -45.8), 7.4, 6.0, 10.2, yaw=95, mat="ash")
    parts += chest("box0", m, (-8.4, y, -41.4), 6.6, 6.0, 8.6, yaw=90) + chest("box1", m, (-7.8, y, -49.4), 7.2, 6.4, 9.4, yaw=92) + chest("box2", m, (-8.8, y + 6.2, -44.8), 6.0, 5.4, 8.0, yaw=84)
    y -= 1.2
    for i, (cx, cz) in enumerate(((-9.4, -57.8), (-2.2, -57.4), (-9.2, -65.0))):
        parts += drum(f"cask{i}", m, (cx, y + 4.5, cz), UP, 3.3, 8.8, cradle=0)
    parts += drum("cask3", m, (-1.9, y + 4.2, -65.2), (1, 0, 0.12), 3.2, 8.6)
    parts += heap("heap0", m, (7.0, y, -65.4), 11.6, 9.6, 17.0) + heap("heap1", m, (-3.6, y, -74.0), 17.0, 6.6, 8.4, ropes=2)
    # The mast in its step before the bay, its boom topped up over the cargo, a hook on the fall.
    foot, head, heel, end = V((0, AFT, -36.4)), V((0, 47.0, -36.4)), V((0, 21.5, -37.8)), V((1.2, 40.0, -61.0))
    parts += timber("mast", m, foot, head, 2.9, up=(0, 0, 1)) + timber("boom", m, heel, end, 2.1)
    for i, h in enumerate((16.0, 21.5, 45.4)):
        parts += forged(f"masthoop{i}", m, [foot + UP * (h - AFT) + V((1.55 * math.cos(a), 0, 1.55 * math.sin(a))) for a in (math.tau * k / 8 for k in range(9))], 1.5, 0.5, UP)
    parts += node("boomend", m, end, 1.4, (end - heel), wedge=False)
    s = Shape("rigging")
    top = head - UP * 1.4
    for a, b, r, sag in ((top, end, 0.26, 0.5), (top, V((13.6, AFT + 1.6, -35.0)), 0.26, 0.4), (top, V((-13.6, AFT + 1.6, -35.0)), 0.26, 0.4), (end, V((2.4, 26.4, -60.8)), 0.24, 0.0), (end + V((0.7, 0, 0)), V((2.9, 26.4, -60.8)), 0.24, 0.0),
                         (end, heel + UP * 1.4, 0.2, 1.4)):
        tubed(s, [a.lerp(b, t) - UP * (sag * math.sin(math.pi * t)) for t in (0, 0.33, 0.67, 1)] if sag else [a, b], r, m["hemp"], 4)
    parts.append(s.build())
    parts += forged("hook", m, [(2.65, 26.8, -60.8), (2.65, 25.0, -60.8), (3.9, 23.9, -60.8), (4.3, 25.2, -60.8)], 0.9, 0.7, (0, 0, 1), "iron")
    return parts


def tub(name, m, at, floor, deck, back=0.0, steps=True, mat="paint"):
    """A gunner's tub, its middle over `at` (x, z): a round floor of planks on a drum of staves, brackets out to its rim, the post the gun stands on, a row of
    laced boards round it to the gunner's hips, a gap in them and a short ladder up to it; back: where that is, in degrees from astern towards +x."""
    (x, z), light = at, dict(m, tie=m["hemp"])
    ring = lambda r, y, gap, n=20: around(r, y, gap, n, x, z, back=back)  # noqa: E731
    parts = round_floor(f"{name}floor", m, (x, floor - 0.15, z), TUB - 0.3) + staves(f"{name}drum", m, (x, deck - 0.3, z), 5.7, floor - deck - 0.5)
    post = Shape(f"{name}post", Frame((x, floor - 0.2, z), UP, (0, 0, 1)))
    wk._turned(post, [(0.0, 2.3), (0.6, 2.3), (1.1, 1.3), (1.3, 1.15), (6.9, 1.05), (7.0, 1.3), (7.9, 1.3), (8.0, 1.75), (GUN_FOOT + 0.2, 1.75)], [m[q] for q in ("frame", "frame", "frame", "wood", "frame", "frame", "iron", "iron")], 10)
    parts.append(post.build())
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        d, c = V((math.sin(a), 0, -math.cos(a))), V((x, 0, z))
        low = max(deck + 0.6, floor - 4.6)
        parts += forged(f"{name}bracket{i}", m, [c + d * 6.1 + UP * low, c + d * 7.0 + UP * (floor - 2.4), c + d * (TUB + 0.1) + UP * (floor - 0.7)], 1.3, 0.9, tuple(d.cross(UP)))
    parts += whole(lambda: ship(skirt, f"{name}boards", light, [p / 2 for p in ring(TUB + 0.3, floor + 6.1, 25)], 3.9, rows=1, flare=-0.1, belt=False, inside=g(x, floor, z), ties=2, wide=2.1, mat=mat))
    parts += forged(f"{name}hoop", m, ring(TUB + 1.45, floor + 0.1, 22), 1.6, 1.0, UP)
    line, s = ring(TUB + 1.85, floor + 3.4, 24.5), Shape(f"{name}strap")
    wk._band(s, m, line, [Vector((p.x - x, 0, p.z - z)).normalized() for p in line], UP, 1.8, thick=0.3, deep=0.5)
    parts.append(s.build())
    if not steps:
        return parts
    a = math.radians(back)
    d = V((math.sin(a), 0, -math.cos(a)))
    foot, head = V((x, deck, z)) + d * (TUB + 3.0), V((x, floor + 0.3, z)) + d * (TUB + 0.9)
    return parts + ladder(f"{name}ladder", m, foot, head, d.cross(UP), 4.6, pitch=2.4, over=3.4, grips=False)


def triple(m):
    """The triple gun deck: a tub each side and one astern, all at one height over the rails and lames, a gangway of planks between them."""
    parts, (gx, gz), deck = [], SIDE_GUN, AFT + 0.1
    for side in (-1, 1):
        parts += tub(f"tub{side}", m, (side * gx, gz), AFT_FLOOR, deck, back=-90 * side, steps=False)
    parts += tub("tubstern", m, STERN_GUN, AFT_FLOOR, deck, back=180, steps=False)
    ends = (-39.6, -46.5, -53.5, -61.4)
    parts += planks("walk", m, ends, lambda z, k: [(-2.7, 2.7)], AFT_FLOOR, bar=1.4)
    for side in (-1, 1):
        parts += timber(f"walkside{side}", m, (side * 2.4, AFT_FLOOR - 1.2, ends[0]), (side * 2.4, AFT_FLOOR - 1.2, ends[-1]), 1.7)
        for i, z in enumerate((-41.0, -60.0)):
            parts += timber(f"walkpost{side}{i}", m, (side * 2.4, deck, z), (side * 2.4, AFT_FLOOR - 1.4, z), 1.5, up=(0, 0, 1))
    parts += ladder("walkladder", m, (0, deck, ends[0] + 2.6), (0, AFT_FLOOR + 0.2, ends[0] + 0.9), width=4.8, pitch=2.4, over=3.4, grips=False)
    # Harpoons in their racks and their chests, clear of the ways.
    for side in (-1, 1):
        parts += chest(f"locker{side}", m, (side * 9.6, deck, -38.0), 5.4, 4.8, 9.0, yaw=90) + bolts(f"rack{side}", m, (side * 11.0, deck, -72.0), (0, 0, side), 4)
    parts += chest("lockerstern", m, (-10.2, deck, -61.8), 5.0, 4.6, 7.6, yaw=80)
    return parts


def benches(m):
    """The benches: one along each side of the bay, their backs of laced boards to the rails, the middle left free for whoever works the windlass."""
    parts = []
    for side in (-1, 1):
        a, b = BENCH_Z[0] - 5.0, BENCH_Z[-1] + 5.0
        parts += bench(f"bench{side}", m, (side * BENCH_X, FORE, a), (side * BENCH_X, FORE, b), (-side, 0, 0))
        x = side * (BENCH_X + 1.2)
        parts += whole(lambda: ship(skirt, f"back{side}", m, [g(x, FORE + 11.2, z, k=1.7) for z in (a, b)], 4.0, k=1.7, rows=1, flare=-0.35, belt=False, inside=g(0, 25, 67, k=1.7), ties=2, wide=2.2, mat="ash"))  # noqa: B023
        parts += forged(f"backbar{side}", m, [(side * (BENCH_X + 1.8), FORE + 11.4, z) for z in (a - 0.6, b + 0.6)], 1.3, 1.3, (1, 0, 0))
    return parts


def twin(m):
    """The twin gun deck: the bow gun's tub on a low drum, over the head's top, and the bandstand behind it, 4 higher."""
    parts, deck = [], FORE + 0.1
    parts += tub("bow", m, BOW_GUN, BOW_FLOOR, deck, back=90) + tub("stand", m, BANDSTAND, STAND_FLOOR, deck, back=-90)
    parts += chest("locker0", m, (9.4, deck, 56.8), 5.0, 4.8, 9.0) + chest("locker1", m, (-9.4, deck, 67.0), 5.0, 4.8, 9.0)
    parts += bolts("rack0", m, (9.8, deck, 68.2), (0, 0, 1), 3) + bolts("rack1", m, (-10.0, deck, 81.0), (0, 0, 1), 3)
    return parts
