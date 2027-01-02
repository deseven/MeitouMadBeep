"""The Crayfish's armour, drawn over its body: the great lames that hang over the rails (the hull has the first pairs), and the three tiers. Scrap plates are
odd boards with gaps between them; armor plates fill the rails, close the back from the wale to the helmet and lay a second row on the head and the tail; heavy
plating leaves nothing open: a belt along the wale, a gate where people board, rows from the rails down to the bays, one long slit in the helmet and boards
round the fighting top up to the lookouts' shoulders. Every function returns a list of Blender objects.
"""
import math

from mathutils import Vector

from kits.lacedkit import Frame, Shape, UP, V, node, plate, skirt
from vehicles.crayfish import shell as cs
from vehicles.crayfish.lines import (BACK, BOARDING, BOW, FORE_BAY, AFT_BAY, AFT, FORE, FRONT, HATCH, HATCH_R, HATCH_RIM, HAWSE_GAP, HEAD, LAMES, MARKED, RAIL, ROOF,
                                     SLOTS, STERN, TAIL, TEMPLE, TOP_R, TOP_Z, WALE, around, g, half, ship, skull_line, spread, wale, whole)
from vehicles.crayfish.shell import Shell, forged, leaf, painted


def great_lame(m, name, side, i, mat="great", short=0.0):
    """One of the great boards along the bays, in the rail's place i counted from the helmet: its foot in two shoes on the wale, opened a little to the side, an
    iron strap across it with its own two hooks over the rail; short: how much lower than the others it ends."""
    zs = SLOTS[name]
    a, b = zs[i], zs[i + 1]
    z, way = (a + b) / 2, 1 if b > a else -1
    p, q = V((side * half(a), 0, a)), V((side * half(b), 0, b))
    along, long = (q - p).normalized() * way, (q - p).length
    off = Vector((side * abs(along.z), 0, -along.x)).normalized()
    foot = (p + q) / 2 + off * (WALE + 1.1) + UP * (wale(z) + 1.6)
    r = RAIL[name] - foot.y
    tall = r + 3.6 - short
    board = leaf(f"lame{name}{side}{i}", m, foot, along, off, [(0.0, 0.0), (0.7, 0.22 * tall), (1.1, 0.45 * tall), (1.35, 0.72 * tall), (1.5, tall)], long * 1.08, cs.LAME, thick=1.0, crown=0.35, mat=mat,
                 ridge=0.55, roll=2.0 * way * side)
    on, high = cs.surface(board[0]), r - 1.6
    got = board + forged(f"strap{name}{side}{i}", m, [on(foot + along * (e * long) + UP * high, off, 0.1) for e in (-0.47, -0.25, 0.0, 0.25, 0.47)], 1.5, 0.4, UP)
    rivets = Shape(f"rivets{name}{side}{i}")
    for e in (-0.28, 0.28):
        c = foot + along * (e * long)
        got += forged(f"hook{name}{side}{i}{e}", m, [c + off * x + UP * y for x, y in ((1.2, high - 1.4), (1.3, r + 0.1), (0.6, r + 1.1), (-1.5, r + 1.3), (-2.7, r + 0.5), (-2.8, r - 1.4))], 1.2, 0.6, tuple(along))
        got += forged(f"shoe{name}{side}{i}{e}", m, [c + off * x + UP * y for x, y in ((-0.9, -0.5), (1.7, -0.6), (2.3, 0.0), (2.4, 1.5))], 1.6, 0.5, tuple(along))
        rivets.stud(on(c + UP * high, off, 0.25), off, m["iron"], 0.5)
    got.append(rivets.build())
    if (name, i) == MARKED:         # a claw on its arm: a ring open at its top, a stroke down from it
        c, size = foot + UP * (0.45 * tall), 3.1
        ring = lambda a: (size * math.sin(math.radians(a)), size * math.cos(math.radians(a)))  # noqa: E731
        got += painted(board[0], lambda u, v: (c + along * u + UP * v, off), f"mark{side}", m, [([ring(a) for a in range(22, 181, 15)], 1.35), ([ring(-a) for a in range(48, 181, 15)], 1.35), ([(0, -size - 0.5), (0, -size - 3.0)], 1.5)])
    return got


def row_of_lames(m):
    """The rails' other places; the anchor's stays open."""
    return [ob for side in (-1, 1) for name in RAIL for i in range(5) if (name, i) not in LAMES and (name, side, i) != ("fore", 1, 4) for ob in great_lame(m, name, side, i)]


# --- the back, the head and the tail --------------------------------------------------------------------------------------------------------

def back_line(z, side):
    """The closed back's outline at z on one side: from the wale over the gangway to the helmet's flank, aft of it to the casing's shoulder."""
    line = [(25.9, wale(z) + 1.6), (26.7, 14.4), (26.7, 17.6), (25.7, 20.6), (23.4, 22.8), (20.6, 24.0), (18.6, 24.4)]
    t = min(1.0, max(0.0, (1.0 - z) / 7.0))
    low = [(25.9, wale(z) + 1.6), (26.6, 14.4), (26.5, 17.4), (25.2, 20.4), (22.0, 22.7), (17.6, 23.9), (13.4, 24.3)]
    return [V((side * (a + (c - a) * t), b + (d - b) * t, z)) for (a, b), (c, d) in zip(line, low)]


def closed_back(m, ahead, behind):
    """Rows from the wale up to the helmet and the casing, lapping both ways from beside the hatch: two ahead of there, five aft; ahead, behind: their
    materials."""
    dark, pale, parts = m["hemp"], m["strap"], []
    tie = lambda mat: pale if mat in ("bone", "ash") else dark  # noqa: E731
    for side in (-1, 1):
        lines = [back_line(z, side) for z in spread(FRONT + 0.5, BACK - 1.0, 7)]
        fore, aft = Shell(lines[2::-1]), Shell(lines[2:])
        parts += fore.build(f"shoulder{side}a", m, mats=dict(enumerate(ahead))) + aft.build(f"shoulder{side}b", m, mats=dict(enumerate(behind)))
        parts += aft.ties(f"shoulderties{side}", m, [(i, t) for i in range(4) for t in (0.35, 0.68)], mats={i: tie(q) for i, q in enumerate(behind)})
        parts += fore.ties(f"shoulderties{side}a", m, [(0, t) for t in (0.35, 0.68)], mats={0: tie(ahead[0])})
    return parts


def second_rows(name, m, lines, rows, gaps=(), cuts=(0.33, 0.67), lift=0.05):
    """A second board on rows of the head or the tail: rows {row: material}; gaps: (row, board) left out."""
    shell, parts = Shell(lines), []
    for i, mat in rows.items():
        up = [[p + o * (shell.lift + shell.thick + lift if k else 0.45 + lift) for p, o in zip(shell.lines[i + k], shell.outs[i + k])] for k in (0, 1)]
        over = Shell(up, 1, 1.0, 0.3, 1.5, 0.35, [shell.outs[i], shell.outs[i + 1]])
        parts += over.build(f"{name}plate{i}", m, mat, {0: list(cuts)}, tuple((0, j) for r, j in gaps if r == i), lining=None, corner=2.2)
    return parts


def cage(name, m, lines, shares, lift=3.2):
    """Forged bars bent over the head or the tail from its rim to the water, a guard plate at each end."""
    shell, parts = Shell(lines), []
    for t in shares:
        pts = []
        for i in range(len(lines)):
            p, o = shell._on(i, t)
            pts.append(p + o * lift)
        parts += forged(f"{name}bar{t}", m, pts, 1.9, 1.1, (1, 0, 0)) + node(f"{name}foot{t}", m, pts[0] + shell._on(0, t)[1] * 0.28, 1.7, shell._on(0, t)[1], wedge=False)
    return parts


# --- the helmet and the top -----------------------------------------------------------------------------------------------------------------

def cheeks(m, size, mat):
    return [ob for side in (-1, 1) for ob in ship(node, f"cheekplate{side}", m, g(side * (TEMPLE[0] + 2.9), *TEMPLE[1:]), size, (side, 0, 0), mat=mat)]


def top_skirt(m, mat="paint"):
    """A second row round the fighting top, hanging down over its brackets."""
    return whole(lambda: ship(skirt, "topskirt", dict(m, tie=m["hemp"]), [p / 2 for p in around(TOP_R + 2.5, ROOF + 2.6, 20)], 3.9, rows=1, flare=0.5, belt=False, inside=g(0, 36, TOP_Z), ties=2, wide=2.6, mat=mat))


def crown(m, n=13, mat="bone"):
    """Boards standing round the fighting top to the lookouts' shoulders, lower under the searchlight, open where the ladder comes up."""
    parts, r, low = [], TOP_R + 2.3, ROOF + 2.6
    c = V((0, low, TOP_Z))
    for i in range(n):
        a = math.radians(19 + 322 * (i + 0.5) / n)
        d = V((math.sin(a), 0, -math.cos(a)))
        tall = 6.2 if abs(math.degrees(a) - 180) < 14 else 9.0 + cs.rand(-0.3, 0.3)
        parts += leaf(f"crown{i}", m, c + d * r, d.cross(UP), d, [(0.0, 0.0), (0.35, 0.4 * tall), (0.9, tall)], 7.6, cs.LAME, thick=0.9, crown=0.25, mat=mat, roll=3)
    for i, (y, x) in enumerate(((2.2, 1.45), (5.4, 1.75))):
        parts += forged(f"crownhoop{i}", m, around(r + x + 0.25, low + y, 19.5, 26), 1.5, 0.5, UP)
    return parts


# --- the tiers ------------------------------------------------------------------------------------------------------------------------------

def scrap(m):
    """Odd boards of every lacquer, a gap beside each: a few lames on the rails, single boards leant over the gangways, patches on the head and the tail."""
    parts = []
    for name, side, i, mat, short in (("aft", 1, 2, "lame", 1.6), ("aft", 1, 4, "ash", 0.6), ("fore", 1, 3, "ash", 1.2), ("aft", -1, 3, "bone", 0.8), ("fore", -1, 2, "lame", 0.0), ("fore", -1, 4, "ash", 1.8)):
        parts += great_lame(m, name, side, i, mat, short)
    for side, boards in ((1, ((-19.5, 9.0, 1.0, "ash"), (-6.5, 8.0, 0.8, "great"), (13.0, 9.6, 1.0, "lame"), (31.0, 9.0, 0.86, "bone"))), (-1, ((-20.5, 8.4, 0.84, "great"), (-3.5, 9.0, 1.0, "bone"), (17.5, 9.0, 0.9, "ash"), (35.0, 9.4, 1.0, "great")))):
        for z, wide, reach, mat in boards:
            profile = [(0, 0), (0.8, 3.4), (0.8, 6.6), (-0.2, 9.4), (-2.6, 11.6), (-5.2, 12.8)]
            n = 6 if reach > 0.95 else 5
            parts += leaf(f"board{side}{z}", m, V((side * 25.9, wale(z) + 1.5, z)), (0, 0, 1), (side, 0, 0), profile[:n], wide, cs.LAME, crown=0.35, ridge=0.4, mat=mat, roll=2.5)
            for e in (-0.27, 0.27):
                parts += forged(f"boardshoe{side}{z}{e}", m, [(side * (25.9 + x), wale(z) + 1.5 + y, z + e * wide) for x, y in ((-0.9, -0.5), (1.6, -0.6), (2.1, 0.0), (2.2, 1.4))], 1.5, 0.5, (0, 0, 1))
    for name, lines, spots in (("head", HEAD, ((2, 0.3, 6.6, 5.6, 8, "lame"), (1, 0.66, 7.6, 5.0, -6, "great"), (3, 0.56, 6.0, 5.0, 12, "ash"))), ("tail", TAIL, ((1, 0.36, 7.0, 5.2, -9, "lame"), (2, 0.68, 6.4, 5.4, 7, "great")))):
        shell = Shell(lines)
        for i, t, w, h, turn, mat in spots:
            p, o, d = shell.at(i, t, 0.55)
            parts += plate(f"patch{name}{i}", m, Frame(p + o * 0.35, o, -d).turn(turn), w, h, 0.9, mat)
    return parts


def plates(m):
    """A row of lames along both rails, the back closed from the wale to the helmet, the visor let down to one long slit, second rows on the head and the
    tail and round the fighting top; where people board a board lies folded down over the wale."""
    parts = row_of_lames(m) + closed_back(m, ("bone", "bone"), ("bone", "bone", "ash", "great", "great"))
    z = sum(BOARDING) / 2
    for side in (-1, 1):
        parts += leaf(f"landing{side}", m, V((side * (half(z) + WALE - 0.3), wale(z) + 2.2, z)), (0, 0, 1), (side, 0, 0), [(0, 0), (1.5, 0.5), (2.9, -0.6), (3.3, -3.6), (3.4, -9.4)], 9.0, mat="great", crown=0.3)
    parts += second_rows("head", m, HEAD, {1: "ash", 3: "ash"}, ((1, 1), (3, 1))) + second_rows("tail", m, TAIL, {1: "great", 3: "great"})
    lines = [skull_line(40.6, 32.9, TEMPLE[0] + 0.9), skull_line(43.4, 29.0, TEMPLE[0] + 1.2)]
    parts += Shell(lines, 1, 1.0, 0.1, 0.3, 0.15).build("visor", m, "bone", corner=0.8)
    return parts + cheeks(m, 3.3, "bone") + top_skirt(m)


def heavy(m):
    """Nothing left open: the plates' rows in bare steel, doubled on the head and the tail under forged bars, a belt along the wale, the gate shut, rows from the
    rails down to the bays, the helmet's brow and breast doubled round one slit, collars round the starboard post's hatch and the fighting top."""
    parts = row_of_lames(m) + closed_back(m, ("great", "ash"), ("great", "ash", "great", "ash", "great"))
    parts += second_rows("head", m, HEAD, {0: "great", 1: "ash", 2: "great", 3: "great", 4: "lame"}) + second_rows("tail", m, TAIL, {0: "great", 1: "ash", 2: "great", 3: "great"})
    parts += cage("head", m, HEAD, (0.25, 0.5, 0.75)) + cage("tail", m, TAIL, (0.25, 0.75))
    z = sum(BOARDING) / 2
    for side in (-1, 1):
        # The belt over the wale; to port it ends before the anchor.
        zs = [STERN - 1, -80, -70, -58, -45, -34, -10, 15, 48, 60, 72, 80 if side > 0 else 84, *(() if side > 0 else (BOW - 1,))]
        parts += whole(lambda: ship(skirt, f"belt{side}", m, [g(side * (half(q) + WALE + 1.0), wale(q) + 0.7, q, k=2.4) for q in zs], 4.2, k=2.4, rows=1, flare=0.25, belt=False, inside=g(0, 5, 0), ties=3, wide=2.6, mat="lame"))  # noqa: B023
        # The gate: two boards from the wale to the lames' height, a bar across them.
        for e in (-1, 1):
            parts += leaf(f"gate{side}{e}", m, V((side * (half(z) + WALE + 0.7), wale(z) + 1.5, z + e * 2.35)), (0, 0, 1), (side, 0, 0), [(0, 0), (0.6, 4.0), (0.9, 8.0), (1.0, 15.0)], 4.9, cs.LAME, crown=0.3, ridge=0.3, mat="great")
        parts += forged(f"gatebar{side}", m, [(side * (half(z) + WALE + 3.2), 21.4, z - 5.6), (side * (half(z) + WALE + 3.4), 21.4, z), (side * (half(z) + WALE + 3.2), 21.4, z + 5.6)], 1.8, 0.7, UP)
        # Rows from the rails down to the bays' coamings, lapping to the ends.
        for name, (x, z0, z1), y, stop in (("aft", AFT_BAY, AFT, -86.0), ("fore", FORE_BAY, FORE, HAWSE_GAP[0] - 1.5 if side > 0 else 90.0)):
            zs = spread(-36.6, stop, 5) if name == "aft" else spread(46.0, stop, 4)
            rail = RAIL[name]
            lines = [[V((side * (a * (x + 0.9) + (1 - a) * (half(q) + 1.0)), b * (y + 1.0) + (1 - b) * (rail - 0.6), q)) for a, b in ((0, 0), (0.2, 0.1), (0.52, 0.42), (0.82, 0.8), (1, 1.06))] for q in zs]
            shell = Shell(lines)
            parts += shell.build(f"glacis{name}{side}", m, "great", mats={1: "lame", 3: "lame"}, lining="board") + shell.ties(f"glacisties{name}{side}", m, [(i, t) for i in range(len(zs) - 2) for t in (0.3, 0.7)], size=0.85)
    # The brow and the breast of the helmet, what is left between them is one slit.
    skull = Shell([skull_line(*p) for p in ((34.8, 34.5), (39.4, 32.6))])
    up = [[p + o * h for p, o in zip(skull.lines[k], skull.outs[k])] for k, h in ((0, 1.5), (1, 1.95))]
    parts += Shell(up, 1, 1.1, 0.3, 1.6, 0.3, skull.outs).build("brow", m, "great", {0: [0.36, 0.64]}, lining=None, corner=2.0)
    parts += Shell([skull_line(41.2, 33.4, TEMPLE[0] + 1.1), skull_line(43.0, 30.5, TEMPLE[0] + 1.4)], 1, 1.0, 0.1, 0.3, 0.15).build("visor", m, "great", corner=0.8)
    x, c = 20.2, 8.4
    plan = [(-x, 21.0), (-x, 42.9 - c), (-x + 0.13 * c, 42.9 - 0.5 * c), (-x + 0.5 * c, 42.9 - 0.13 * c), (-x + c, 42.9)]
    plan += [(-a, b) for a, b in plan[::-1]]
    parts += whole(lambda: ship(skirt, "chin", m, [g(a, 28.3, b) for a, b in plan], 2.6, rows=1, flare=0.2, belt=False, inside=g(0, 20, 17), ties=False, wide=2.1, mat="paint"))
    parts += forged("chinbar", m, [(a * 1.045, 26.6, b * 1.012) for a, b in plan], 1.4, 0.6, UP)
    parts += cheeks(m, 3.6, "great") + top_skirt(m) + crown(m)
    # Boards before and behind the starboard post's head, between the hatch's open leaves.
    for a in (-34, 0, 34, 146, 180, 214):
        d = V((math.sin(math.radians(a)), 0, math.cos(math.radians(a))))
        tall = 3.6 if abs(a) < 90 else 5.0
        parts += leaf(f"collar{a}", m, V((HATCH[0], HATCH_RIM - 1.6, HATCH[1])) + d * (HATCH_R + 1.1), d.cross(UP), d, [(0, 0), (0.3, 0.5 * tall), (0.8, tall)], 4.4, cs.LAME, thick=0.7, crown=0.15, mat="great", roll=4)
    return parts
