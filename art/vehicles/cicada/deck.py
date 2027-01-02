"""The Cicada's gondola: the pole it hangs from, its legs, the deck with its rails, pockets and rigging."""
import math

from mathutils import Vector, noise

from common import formkit as fk
from common.blendkit import hull
from vehicles.cicada.forms import V, board, collar, hang, line, loft, pierced, sheet, smooth, turned
from vehicles.cicada.plan import BOW, DECK, FOOT, KNEE, LEGS, NODE_X, POCKET_H, POCKETS, POSTS, RIBS, RIM_R, RIM_X, RIM_Y, SPAR_X


def pole(z):
    """The pole's height and its radius at z: it bends up a little and thins toward its ends."""
    k = abs(z) / 206.0
    return 40.0 + 2.8 * k ** 3, 1.3 - 0.45 * k * k


def build_pole(g):
    """The pole the gondola clings to: lengths of old mast scarfed one into the next, an iron sleeve or a lashing over each joint."""
    zs = [-206 + 412 * i / 32 for i in range(33)]
    st = [(0.12 * math.sin(z * 0.05), pole(z)[0], z, pole(z)[1], pole(z)[1], 2.0) for z in zs]
    g.add(loft("pole", st, g.m["g_pole"], count=10, chamfer=0.4))
    for i, z in enumerate((-126.0, -42.0, 38.0, 105.0)):
        y, r = pole(z)
        g.add(collar(f"pole_sleeve{i}", (0, y, z), (0, 0, 1), r + 0.28, r + 0.28, 2, 5.0, g.m["g_iron"], count=10), (0.85, 1.0))
    for z in (-205.0, 205.0):
        y, r = pole(z)
        g.add(collar(f"pole_end{int(z)}", (0, y, z), (0, 0, 1), r + 0.25, r + 0.25, 2, 1.6, g.m["g_iron"], count=10))


def leg_lines(s, z0, zk, zc, foot=FOOT, knee=KNEE):
    """A leg on side s from its foot at z0 over its knee at zk to its claws at zc: the lower part's stations, and the upper one's."""
    (xf, yf), (xk, yk) = foot, knee
    yc, rc = pole(zc)

    def low(k, out, up):
        return s * (xf + (xk - xf) * out), yf + (yk - yf) * up, z0 + (zk - z0) * k

    def high(k, over, up):
        return s * (xk + (rc + 1.3 - xk) * over), yk + (yc - 0.1 - yk) * up, zk + (zc - zk) * k

    lower = smooth([(*low(0.0, 0.0, 0.0), 0.4, 0.48, 3), (*low(0.3, 0.42, 0.3), 0.62, 0.84, 3), (*low(0.72, 0.86, 0.72), 0.56, 0.72, 3),
            (*low(1.0, 1.0, 1.0), 0.5, 0.62, 3)], 3)
    upper = smooth([(*high(0.0, 0.0, 0.0), 0.52, 0.64, 3), (*high(0.13, 0.11, 0.38), 0.74, 1.1, 3), (*high(0.4, 0.38, 0.72), 0.62, 0.86, 3),
                    (*high(0.72, 0.70, 0.94), 0.48, 0.58, 3), (*high(1.0, 1.0, 1.0), 0.34, 0.4, 3)], 3)
    return lower, upper


def claw(g, name, s, zc):
    """Two hooked toes over the pole and a thumb under it."""
    y, r = pole(zc)
    for k, (dz, a0, a1, way) in enumerate(((-0.95, -14, 205, 1), (0.95, -14, 205, 1), (0.0, 14, 150, -1))):
        pts, radii = [], []
        for i in range(8):
            a = math.radians(a0 + (a1 - a0) * i / 7)
            big = r + 0.32 + (0.8 * (1 - i / 7) ** 3 if i < 4 else 0)
            pts.append((s * math.cos(a) * big, y + way * math.sin(a) * big, zc + dz * (0.55 + 0.45 * min(1, i / 2))))
            radii.append(0.36 * (1 - i / 7) ** 0.5 + 0.1)
        g.add(line(f"{name}_toe{k}", pts, radii, g.m["g_iron"], 6), (0.85, 1.0))


def knee_joint(g, name, at, along=(0, 0, 1), size=1.0):
    """A small joint: two round cheeks and the pin through them, the leg's two parts between."""
    c, w = V(at), V(along).normalized()
    for k, side in enumerate((-1, 1)):
        g.add(fk.revolve(f"{name}_cheek{k}", tuple(c + w * side * 0.95 * size), tuple(w * side),
                [(0, 1.75 * size), (0.42 * size, 1.75 * size), (0.6 * size, 1.45 * size)], g.m["g_steel"], 12), (0.85, 1.0))
        g.add(collar(f"{name}_pin{k}", tuple(c + w * side * 1.8 * size), tuple(w), 0.75 * size, 0.75 * size, 2, 0.7 * size, g.m["g_iron"], count=6))
    g.add(collar(f"{name}_eye", tuple(c), tuple(w), 1.45 * size, 1.45 * size, 2, 1.9 * size, g.m["g_iron"], count=12))


def build_legs(g):
    m, add = g.m, g.add
    along = (0, 0, 1)
    for i, (z0, zk, zc) in enumerate(LEGS):
        for s in (-1, 1):
            n = f"{i}{s}"
            z1 = zc + s * 2.2         # the two of a pair hold on side by side
            lower, upper = leg_lines(s, z0, zk, z1)
            add(loft(f"leg{n}", lower, m["g_iron"], along), (0.85, 1.0))
            # The foot: pinned between two lugs on the rib's end.
            for k, side in enumerate((-1, 1)):
                add(hull(f"foot_lug{n}{k}", [(s * x, y, z0 + side * z) for x,
                        y in ((24.6, 0.4), (27.9, 0.6), (28.0, 2.4), (26.9, 3.1), (25.4, 2.6)) for z in (0.85, 1.35)], m["g_steel"], 0.1),
                                (0.85, 1.0))
            add(collar(f"foot_pin{n}", (s * FOOT[0], FOOT[1], z0), along, 0.55, 0.55, 2, 3.4, m["g_iron"], count=6))
            add(collar(f"leg_band{n}", lower[6][:3], V(lower[7][:3]) - V(lower[6][:3]), lower[6][3] + 0.13, lower[6][4] + 0.13, 3, 0.8,
                    m["g_steel"], along, count=8))
            knee = (s * KNEE[0], KNEE[1], zk)
            knee_joint(g, f"knee{n}", knee, size=0.76)
            if i == 1 and s < 0:
                # Its upper part broke off by the knee: a length of crane jib does its work.
                stump = loft(f"stump{n}", upper[:4], m["g_iron"], along, 8, 0.1)
                add(stump, (0.85, 1.0))
                a, b = V(upper[2][:3]), V((s * 3.2, pole(z1)[0] - 0.4, z1))
                for p in fk.truss("jib", a, b, 1.9, 2.1, 8, 0.25, 0.14, m["g_yellow"], brace_mat=m["g_steel"], taper=0.62, sides=5):
                    add(p)
                for k, t in enumerate((0.03, 0.1)):
                    c = a.lerp(b, t)
                    g.lash(f"jib_lash{k}", tuple(c), b - a, 1.6, 0.9)
            else:
                add(loft(f"arm{n}", upper, m["g_iron"], along), (0.85, 1.0))
                for k, j in enumerate((4, 9)):
                    a, b = V(upper[j][:3]), V(upper[j + 1][:3])
                    add(collar(f"arm_band{n}{k}", tuple(a), b - a, upper[j][3] + 0.13, upper[j][4] + 0.13, 3, 0.7, m["g_steel"], along, count=8))
            claw(g, f"claw{n}", s, z1)
    # Pegs up one leg, for whoever has to get to the pole and the net.
    lower, upper = leg_lines(1, *LEGS[1][:2], LEGS[1][2] + 2.2)
    for i, j in enumerate((2, 3, 5, 6, 8)):
        p, side = V(lower[j][:3]), -1 if i % 2 else 1
        add(line(f"peg{i}", [tuple(p), tuple(p + Vector((0, 0.1, side * 2.9)))], 0.24, m["g_steel"], 5))
    for i, j in enumerate((2, 3, 4, 5, 6, 7)):
        p, side = V(upper[j][:3]), -1 if i % 2 else 1
        add(line(f"peg_up{i}", [tuple(p), tuple(p + Vector((0, 0.1, side * 2.7)))], 0.24, m["g_steel"], 5))


# --- the deck -------------------------------------------------------------------------------------------------------------------------------

def rim_line(per=4):
    """The rim's way round the bow, from the left side to the right one: (x, z)."""
    half = [(p[0], p[1]) for p in smooth([(x, z, 0.0) for x, z in BOW], per)]
    return half + [(-x, z) for x, z in half[-2::-1]]


def rim_at(z):
    """The rim's half width at z."""
    if z <= BOW[0][1]:
        return RIM_X
    pts = rim_line()
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        if za <= z <= zb and zb > za:
            return xa + (xb - xa) * (z - za) / (zb - za)
    return 0.0


def rim_y(z):
    return RIM_Y + 1.3 * max(0.0, (z - 56.0) / 28.0) ** 2


def rib_low(x):
    """A cross rib's underside at x: deep in the middle, thin at its ends."""
    return 0.75 - 2.3 * (1 - (x / 27.0) ** 2)


def build_frame(g):
    """What the deck lies on: two pierced spars, six pierced ribs across them, a thin rim round their ends, two runners on struts below."""
    m, add = g.m, g.add
    top = 2.02
    for s in (-1, 1):
        z0, z1, step = -78.4, 65.6, 4.8
        bays = [(z0 + step * i, z0 + step * (i + 1), (-0.95, 1.9), (-0.95, 1.9), (1.25, 0.95)) for i in range(round((z1 - z0) / step))]
        add(pierced(f"spar{s}", (s * SPAR_X, 0, 0), (0, 0, 1), (0, 1, 0), bays, 0.42, m["g_spar"]), (0.9, 1.0))
        add(fk.bar(f"spar_foot{s}", (s * SPAR_X, -1.0, z0 - 0.1), (s * SPAR_X, -1.0, z1 + 0.1), 1.7, 0.4, m["g_spar"], edge=0.08))
        add(fk.bar(f"spar_head{s}", (s * SPAR_X, 1.85, z0 - 0.1), (s * SPAR_X, 1.85, z1 + 0.1), 1.7, 0.36, m["g_spar"], edge=0.08))
    for i, z in enumerate(RIBS):
        xs = [-26.6 + 53.2 * k / 12 for k in range(13)]
        bays = [(a, b, (rib_low(a), top - 0.06), (rib_low(b), top - 0.06), (1.3, 0.31 * (top - (rib_low(a) + rib_low(b)) / 2))) for a,
                b in zip(xs, xs[1:])]
        add(pierced(f"rib{i}", (0, 0, z), (1, 0, 0), (0, 1, 0), bays, 0.42, m["g_spar"]), (0.88, 1.0))
        add(line(f"rib_foot{i}", [(x, rib_low(x), z) for x in xs[::2]], 0.42, m["g_spar"], 6), (0.9, 1.0))
    # Two light stringers between them, under the middle of the planks.
    for i, x in enumerate((-7.6, 7.6)):
        add(fk.bar(f"stringer{i}", (x, 1.45, -78.4), (x, 1.45, 76.0), 0.9, 1.1, m["g_plank"], edge=0.1), (0.75, 0.9))
    # The rim: a thin pipe right round, clear of the planks' ends.
    side = [(RIM_X, z) for z in (30.0, 0.0, -30.0, -60.0, -75.0)] + [(25.6, -78.0), (23.4, -79.0)]
    bow = rim_line()
    path = bow + [(-x, z) for x, z in side] + [(x, z) for x, z in side[::-1]]
    add(line("rim", [(x, rim_y(z), z) for x, z in path], RIM_R, m["g_iron"], 6, closed=True))
    # Runners like a sledge's on pairs of struts.
    for s in (-1, 1):
        add(loft(f"runner{s}", [(s * 20.0, y, z, 0.8, 0.5, 4) for y, z in ((-2.3, -77), (-3.3, -74), (-3.95, -70), (-3.95, 54), (-3.6, 58.5),
                (-2.4, 63), (-0.9, 66))],
                 m["g_iron"], flat=True))
        for i, z in enumerate((-64.5, -39.5, -14.5, 12.5, 40.0)):
            for k in (-1, 1):
                add(line(f"strut{s}{i}{k}", [(s * 20.0, -3.6, z + k * 0.7), (s * SPAR_X, -0.9, z + k * 5.2)], 0.34, m["g_iron"], 5))
            add(collar(f"strut_shoe{s}{i}", (s * 20.0, -3.7, z), (0, 0, 1), 1.0, 0.66, 4, 2.6, m["g_steel"], count=8))


def build_planks(g):
    """The deck: planks across it, no two alike, their ends short of the rim."""
    m, add, rng = g.m, g.add, g.rng
    z, i = -79.5, 0
    while z < 80.5:
        w = rng.uniform(2.7, 3.9)
        zm = z + w / 2
        most = 23.2 if any(abs(zm - p) < POCKET_H + 2 for p in POCKETS) else rim_at(zm + 1.5) - 1.9
        a, b = (min(23.1 + rng.uniform(0, 1.5), most) for _ in range(2))
        if a > 3:
            drop = rng.uniform(0, 0.08)
            add(board(f"plank{i}", (-a, 2.55 - drop, zm), (b, 2.55 - drop, zm), w, 0.9, m["g_plank"]), (0.72, 1.0))
        z += w + rng.uniform(0.28, 0.5)
        i += 1
    # The hinge's lugs, and the beam they are on.
    add(fk.bar("stern_beam", (-19.0, 0.9, -78.6), (19.0, 0.9, -78.6), 1.3, 1.5, m["g_iron"], edge=0.15))
    for k, x in enumerate((-14.4, -7.6, 7.6, 14.4)):
        add(hull(f"hinge_lug{k}", [(x + dx, y, z) for dx in (-0.6, 0.6) for y,
                z in ((2.7, -78.6), (2.7, -80.1), (1.4, -80.8), (0.3, -79.2), (0.3, -78.2))], m["g_iron"], 0.12))


def post_x(y):
    """How far out a rail's post is at y: they lean."""
    return RIM_X + 0.9 * (y - RIM_Y + 0.3) / (DECK + 9.6 - RIM_Y + 0.3)


def build_rails(g):
    """Posts on the rim with two ropes between them, a cloth laced on here and there."""
    m, add = g.m, g.add

    def post(name, x, z, high=9.6, lean=0.9):
        s = 1 if x > 0 else -1
        a, b = V((x, RIM_Y - 0.3, z)), V((x + s * lean, DECK + high, z))
        add(line(name, [tuple(a), tuple(b)], [0.42, 0.3], m["g_iron"], 6), (0.85, 1.0))
        add(collar(name + "_foot", (x, RIM_Y + 0.25, z), (0, 1, 0), 0.72, 0.72, 2, 1.7, m["g_steel"], (0, 0, 1), count=6))
        return [tuple(a.lerp(b, t)) for t in (0.52, 0.97)]

    def ropes(name, posts, sags=(0.7, 0.9)):
        for k in range(2):
            pts = []
            for p, q in zip(posts, posts[1:]):
                d = (V(q[k]) - V(p[k])).length
                pts += hang(p[k], q[k], sags[k] * d / 16, 5)[:-1]
            g.rope(f"{name}{k}", pts + [posts[-1][k]], 0.21)
            for j, p in enumerate(posts):
                g.lash(f"{name}_tie{k}{j}", p[k], (0, 1, 0), 0.52, 0.55)

    runs = {}
    for s in (-1, 1):
        runs[s] = [post(f"post{s}{i}", s * RIM_X, z, 9.6 + 0.5 * noise.noise(Vector((i * 1.7, s, 0)))) for i,
                z in enumerate(POSTS)]
        ropes(f"rail{s}", runs[s])
        # The stern: from the pocket's end round to the ramp.
        stern = [post(f"post_stern{s}{i}", s * x, z, 9.4, lean) for i, (x, z, lean) in enumerate(((RIM_X, -76.6, 0.6), (17.6, -78.9, 0.1)))]
        ropes(f"rail_stern{s}", stern)
    # What is laced on: between the ropes of two posts, down to the planks.
    for name, s, i, mat, low in (("a", 1, 3, "g_hide", 1.4), ("b", -1, 2, "g_canvas", 0.8)):
        p, q = runs[s][i], runs[s][i + 1]
        n = 12
        upper = [V(x) + Vector((s * 0.25, -0.1, 0)) for x in hang(V(p[1]).lerp(V(q[1]), 0.05), V(p[1]).lerp(V(q[1]), 0.95), 0.75, n)]
        lower = [V((s * (RIM_X + 0.7), DECK + low, u.z)) for u in upper]
        add(sheet(f"rail_cloth_{name}", upper, lower, m[mat], 0.7, (s, 0, 0), 5, 0.35, 0.16, 3 + i, 5, 0.35, 0.8, (0, 7, upper[n // 2].z)),
                (0.9, 1.0))


def build_pockets(g):
    """A slatted floor out over the rim at each corner on two pierced brackets, posts and ropes round it."""
    m, add = g.m, g.add
    for i, z in enumerate(POCKETS):
        for s in (-1, 1):
            n = f"{i}{s}"
            for k, (x, w, half) in enumerate(((24.9, 3.0, 9.8), (28.3, 3.1, 9.8), (31.7, 3.0, 9.8), (35.0, 2.9, 9.5), (37.9, 2.4, 7.2))):
                add(board(f"slat{n}{k}", (s * x, 2.56, z - half), (s * x, 2.56, z + half), w, 0.86, m["g_plank"]), (0.74, 1.0))
            for k, dz in enumerate((-6.6, 6.6)):
                xs, lo = (21.6, 26.0, 30.4, 34.6, 38.9), (-1.0, -0.9, -0.2, 0.6, 1.2)
                bays = [(xs[j], xs[j + 1], (lo[j], 2.08), (lo[j + 1], 2.08),
                        (1.35, 0.3 * (2.08 - (lo[j] + lo[j + 1]) / 2)) if j < 3 else None) for j in range(4)]
                add(pierced(f"bracket{n}{k}", (0, 0, z + dz), (s, 0, 0), (0, 1, 0), bays, 0.42, m["g_spar"]), (0.88, 1.0))
                add(line(f"bracket_foot{n}{k}", [(s * x, y, z + dz) for x, y in zip(xs, lo)], 0.36, m["g_spar"], 5))
            # The edge: a thin pipe round the three sides, its outer corners cut off.
            edge = [(26.0, -10.3), (36.0, -10.3), (39.3, -7.2), (39.3, 7.2), (36.0, 10.3), (26.0, 10.3)]
            add(line(f"pocket_edge{n}", [(s * x, 1.9, z + dz) for x, dz in edge], 0.4, m["g_iron"], 6))
            add(turned(f"pocket_node{n}", (s * NODE_X, DECK, z), (0, 1, 0), [(-0.1, 2.2), (-0.1, 2.9), (0.2, 2.8), (0.2, 2.3)], m["g_iron"], 14))
            tops = []
            for k, (x, dz) in enumerate(((27.2, -10.2), (37.7, -8.9), (37.7, 8.9), (27.2, 10.2))):
                p, q = V((s * x, 1.6, z + dz)), V((s * (x + 0.7), DECK + 8.8, z + dz * 1.05))
                add(line(f"pocket_post{n}{k}", [tuple(p), tuple(q)], [0.42, 0.3], m["g_iron"], 6), (0.85, 1.0))
                tops.append([tuple(p.lerp(q, t)) for t in (0.52, 0.97)])
            for k in range(2):
                pts = []
                for p, q in zip(tops, tops[1:]):
                    pts += hang(p[k], q[k], 0.05 * (V(q[k]) - V(p[k])).length, 4)[:-1]
                g.rope(f"pocket_rope{n}{k}", pts + [tops[-1][k]], 0.21)
                for j, p in enumerate(tops):
                    g.lash(f"pocket_tie{n}{k}{j}", p[k], (0, 1, 0), 0.52, 0.55)
            # Something to stand behind: oiled cloth on two, sailcloth on another, one with nothing.
            mat = {(0, 1): "g_canvas", (0, -1): "g_hide", (1, -1): "g_hide"}.get((i, s))
            if mat:
                a, b = V(tops[1][1]), V(tops[2][1])
                upper = [V(x) + Vector((s * 0.25, -0.1, 0)) for x in hang(a.lerp(b, 0.04), a.lerp(b, 0.96), 0.7, 12)]
                lower = [V((s * 38.9, DECK + 0.2, u.z * 0.96 + z * 0.04)) for u in upper]
                add(sheet(f"pocket_cloth{n}", upper, lower, m[mat], 0.8, (s, 0, 0), 5, 0.4, 0.16, 11 + i + s, 5, 0.35, 0.9, (s * 30, 7, z)),
                        (0.9, 1.0))


def build_rigging(g):
    """The ropes that take the deck's weight beside the legs: from each knee to the rim, from the legs' upper parts to the stern's corners, from the
    pole's fore end to the bow. All of them stay out of the deck's room."""
    for s in (-1, 1):
        for i, (_, zk, _) in enumerate(LEGS):
            top = (s * (KNEE[0] - 0.3), KNEE[1] - 1.6, zk)
            for k, z in enumerate(((66.0, 73.0), (-23.0, -12.0, 8.5, 20.0), (-44.0, -34.0))[i]):
                x = rim_at(z)
                g.rope(f"stay{i}{s}{k}", [top, (s * x, rim_y(z), z)], 0.19)
                g.lash(f"stay_tie{i}{s}{k}", (s * x, rim_y(z), z), (0, 0, 1), 0.78, 0.8)
            g.lash(f"stay_head{i}{s}", (s * KNEE[0], KNEE[1] - 1.7, zk - 0.02), (0, 1, 0), 0.95, 0.8)
        # The front pocket's outer corner. The rear one has none: a gun there swings as far as the leg.
        g.rope(f"stay_pocket{s}", [(s * (KNEE[0] - 0.2), KNEE[1] - 1.8, LEGS[0][1]), (s * 37.6, 2.2, 47.4)], 0.19)
        # The stern's corners hang from the rear legs, beside the ramp's way.
        _, upper = leg_lines(s, *LEGS[2][:2], LEGS[2][2] + s * 2.2)
        p = min(upper, key=lambda u: abs(u[2] + 79.0))
        g.rope(f"stay_stern{s}", [p[:3], (s * 25.4, 1.6, -78.0)], 0.21)
        g.lash(f"stay_stern_head{s}", p[:3], (s * -20, 8, -24), 1.0, 0.9)
        # The bow.
        g.rope(f"stay_bow{s}", [(s * 0.6, pole(116)[0] - 0.6, 116.0), (s * 10.4, rim_y(81.6), 81.6)], 0.21)
        g.lash(f"stay_bow_tie{s}", (s * 10.4, rim_y(81.6), 81.6), (s * -8, 0, 5), 0.8, 0.9)
    g.lash("stay_bow_head", (0, pole(116)[0], 116.0), (0, 0, 1), pole(116)[1] + 0.3, 1.8)
