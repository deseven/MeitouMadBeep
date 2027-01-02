"""The Cicada's armour (build.py writes it), drawn over its stock body: as scrap, planks and hides lashed where a rail is most in need of
them; as plates, scales cut from the same old hull as the capsule, right round the deck, and the capsule's openings shut. It stands inside the rails'
posts, so that the legs and the ropes to the rim stay outside it, and below a gun's barrel in the pockets."""
import math

from mathutils import Vector, noise

from common import formkit as fk
from vehicles.cicada import forms, plan
from vehicles.cicada.capsule import end_y, nose
from vehicles.cicada.deck import post_x
from vehicles.cicada.forms import V, board, line, loft, panel
from vehicles.cicada.plan import POCKETS, POD, PORT, POSTS, WINDOW


def build(m, tier):
    g = forms.Kit(m, 41 if tier == "scrap" else 43)
    (scrap if tier == "scrap" else plates)(g)
    return g.parts


# --- scrap ----------------------------------------------------------------------------------------------------------------------------------

def tied(g, name, at, half, ref):
    """Turns of rope through a plank and round the post behind it; half: its half size along ref, the way from the one to the other."""
    x, y, z = at
    g.add(loft(name, [(x, y + k, z, 0.55, half, 3) for k in (-0.5, 0.5)], g.m["g_rope"], ref, 8, 0.12, tile=6), (0.82, 1.0))


def rail_planks(g, name, s, ends, ys, wide=2.6):
    """Boards along a side at the heights ys, each from (z, z) of ends, lashed inside the posts it passes."""
    for i, (y, (z0, z1)) in enumerate(zip(ys, ends)):
        x, tilt = post_x(y) - 0.78, g.rng.uniform(-0.25, 0.25)
        g.add(board(f"{name}{i}", (s * x, y + tilt, z0), (s * x, y - tilt, z1), wide * g.rng.uniform(0.86, 1.06), 0.62, g.m["g_plank"], (s, 0, 0)),
                (0.68, 1.0))
        for k, z in enumerate(POSTS):
            if z1 + 0.3 < z < z0 - 0.3:
                tied(g, f"{name}_tie{i}{k}", (s * (post_x(y) - 0.36), y, z), 0.9, (1, 0, 0))


def thrown(g, name, s, z0, z1, low, mat, seed):
    """A hide thrown over the upper rope of a rail between two posts, hanging down outside to low and a hand's breadth inside."""
    n, top = 14, 12.25
    rows = []
    for j, (out, y) in enumerate(((-0.62, top - 3.4), (-0.6, top - 1.6), (-0.3, top + 0.05), (0.02, top + 0.3), (0.42, top - 0.1), (0.62, top - 1.8),
                                  (0.55, top - 4.0), (0.35, (top + low) / 2 - 1.2), (0.25, low))):
        row = []
        for i in range(n + 1):
            t = i / n
            sag = 3.6 * t * (1 - t) * (0.95 if j in (2, 3, 4) else 0.7)
            w = noise.noise(Vector((t * 5 + seed, j * 0.35, seed * 1.7)))
            hem = 0.8 * noise.noise(Vector((t * 6, seed, j))) if j in (0, 8) else 0.0
            yy = y - sag * (0.4 if j == 8 else 1) + hem
            row.append((s * (post_x(yy) + out + 0.4 * w * (abs(j - 3) / 3) ** 0.5), yy, z0 + (z1 - z0) * (t + 0.02 * w)))
        rows.append(row)
    g.add(fk.grid(name, rows, g.m[mat], 0.2, outward=(s * (post_x(6.0) - 0.05), 6.0, (z0 + z1) / 2)), (0.88, 1.0))
    for k, t in enumerate((0.03, 0.97)):        # its lower corners tied to the rim
        p = V(rows[8][round(t * n)])
        g.rope(f"{name}_tie{k}", [tuple(p + Vector((0, 0.5, 0))), (s * plan.RIM_X, 1.6, p.z + (1.4 if k else -1.4) * -1)], 0.17, 4)


def wrapped_board(g, name, at, thick=0.55):
    """A board bent along its rows of (low, high) game points."""
    centre = (0, 10, sum(r[0][2] for r in at) / len(at) if len({round(r[0][0]) for r in at}) < 4 else 60)
    g.add(fk.grid(name, at, g.m["g_plank"], thick, outward=centre, edge=0.08), (0.68, 1.0))


def scrap(g):
    m, add = g.m, g.add
    a, b, c, d, e, f = POSTS
    # Along the rails: boards on two stretches of each side, hides on two others, gaps between them.
    rail_planks(g, "left_fore", 1, ((28.4, 11.6), (28.9, 12.0), (28.2, 17.5)), (4.7, 7.6, 10.4))
    thrown(g, "left_hide", 1, 10.4, -0.4, 4.6, "g_hide", 3)
    rail_planks(g, "left_mid", 1, ((-12.0, -28.8), (-12.6, -28.4)), (5.0, 8.6), 2.9)
    thrown(g, "right_hide", -1, 25.8, 14.4, 4.4, "g_hide", 8)
    rail_planks(g, "right_mid", -1, ((14.2, -5.0), (13.9, -2.6), (14.4, -4.4)), (4.8, 7.7, 10.5))
    add(board("right_batten", (-(post_x(4.0) - 1.35), 3.4, -1.6), (-(post_x(11.5) - 1.35), 11.8, -1.6), 1.9, 0.5, m["g_plank"], (-1, 0, 0)),
            (0.75, 1.0))
    rail_planks(g, "right_rear", -1, ((-26.4, -42.9), (-26.0, -42.6), (-31.0, -43.2)), (4.9, 7.9, 10.6))
    # A piece of the old hull leans on the left rail's last stretch.
    rows = []
    for j in range(6):
        row = []
        for i in range(8):
            t, u = i / 7, j / 5
            y = 3.3 + u * (9.6 + 1.1 * noise.noise(Vector((t * 4, 2, 1))) - 1.6 * (2 * t - 1) ** 4)
            row.append((post_x(y) - 1.35 + 0.8 * math.sin(math.pi * u) * math.sin(math.pi * (0.1 + 0.8 * t)), y,
                        e + 1.7 - (e - f + 3.0) * t + 0.4 * noise.noise(Vector((u * 5, t, 3)))))
        rows.append(row)
    add(fk.lined(fk.grid("hull_piece", rows, m["g_shell"], 0.42, outward=(0, 8, -48)), m["g_inside"], m["g_rust"]), (0.85, 1.0))
    for k, z in enumerate((e, f)):
        for j, y in enumerate((6.0, 10.2)):
            tied(g, f"hull_tie{k}{j}", (post_x(y) - 0.45, y, z), 1.05, (1, 0, 0))
    # The pockets: boards over the outer side that has no cloth, and across the ends an attacker sees first.
    z = POCKETS[1]
    for i, (y, l0, l1) in enumerate(((4.7, 10.2, 9.8), (7.6, 9.4, 10.4), (10.4, 10.0, 6.0))):
        x = 37.7 + 0.7 * (y - 1.6) / 10.2
        add(board(f"pocket_board{i}", (x + 0.75, y, z + l0), (x + 0.75, y + 0.15, z - l1), 2.6, 0.6, m["g_plank"], (1, 0, 0)), (0.68, 1.0))
        for k in (-1, 1):
            if k > 0 or l1 > 8:
                tied(g, f"pocket_tie{i}{k}", (x + 0.34, y, z + k * 9.0), 0.88, (1, 0, 0))
    for n, s, zm, way, ys in (("a", 1, POCKETS[0], 1, (4.9, 8.4)), ("b", -1, POCKETS[0], 1, (4.7, 7.6, 10.3)), ("c", -1, POCKETS[1], -1, (5.0, 8.3))):
        for i, y in enumerate(ys):
            k = (y - 1.6) / 10.2
            p = V((s * (27.2 + 0.7 * k), y, zm + way * (10.2 + 0.51 * k - 0.75)))
            q = V((s * (37.7 + 0.7 * k), y, zm + way * (8.9 + 0.45 * k - 0.75)))
            over = (q - p).normalized() * 0.9
            face = Vector((0, 0, way)) - (q - p).normalized() * (q - p).normalized().z * way
            add(board(f"pocket_end{n}{i}", tuple(p - over), tuple(q + over * 0.6), 2.6, 0.6, m["g_plank"], tuple(face)), (0.68, 1.0))
            for j, e_ in enumerate((p, q)):
                tied(g, f"pocket_end_tie{n}{i}{j}", (e_.x, y, e_.z + way * 0.4), 0.88, (0, 0, 1))
    # The stern, on the right of the ramp's way.
    for i, y in enumerate((5.4, 8.6)):
        add(board(f"stern_board{i}", (-27.2, y, -75.8), (-16.6, y + 0.2, -78.4), 2.7, 0.6, m["g_plank"], (-0.2, 0, -1)), (0.68, 1.0))
        for j, (x, z) in enumerate(((-26.8, -76.35), (-17.7, -78.6))):
            tied(g, f"stern_tie{i}{j}", (x, y, z), 0.85, (0, 0, 1))
    # The capsule: lapped boards along its foot, three on the hide's side, two under the look-out, and a bent one under the pilot's window, held by
    # two ropes right round it.
    courses = ((-1, ((222, 209, 1.75, 1.3), (210, 196, 1.65, 1.1), (197, 182, 1.45, 0.75))), (1, ((-41, -28, 1.35, 0.8), (-29, -16, 1.0, 0.45))))
    for s, boards in courses:
        for k, (low, high, l0, l1) in enumerate(boards):
            z0, z1 = 49.4 - g.rng.uniform(0, 0.5), 68.6 + g.rng.uniform(-1.6, 0.6)
            wrapped_board(g, f"pod_board{s}{k}", [(POD.at(z0 + (z1 - z0) * i / 6, low, l0),
                    POD.at(z0 + (z1 - z0) * i / 6, high, l1)) for i in range(7)])
    for k, z in enumerate((50.5, 67.4)):
        pts = []
        for w in range(-43, 225, 6):
            lift = 0.9 if k == 0 and w > 118 else 0.55
            for s, boards in courses:
                for low, high, l0, l1 in boards:
                    if min(low, high) - 1 <= w <= max(low, high) + 1:
                        t = (w - low) / (high - low)
                        lift = max(lift, l0 + (l1 - l0) * t + 0.22)
            pts.append(POD.at(z, w, lift))
        g.rope(f"pod_band{k}", pts, 0.24, 5)
    rows = []
    for i in range(13):
        x = 12.6 * math.sin(math.pi / 2 * (i - 6) / 6)
        rows.append([(x, y, nose(x, y) + 0.7) for y in (7.6, 10.4)])
    add(fk.grid("nose_board", rows, m["g_plank"], 0.5, outward=(0, 9, 60), edge=0.08), (0.75, 0.95))
    g.bolts("nose_board_nails", [((x, y, nose(x, y) + 0.72), (x * 0.05, 0, 1)) for x in (-9.5, -3.2, 3.4, 9.3) for y in (8.3, 9.7)], "g_dark", 0.26,
            0.14)


# --- plates ---------------------------------------------------------------------------------------------------------------------------------

def strake(g, name, p0, p1, out, y0, y1, lean, lap=0.0, bulge=0.6, iron=False, columns=9):
    """A plate of old hull standing on its foot from p0 to p1 (game x, z): it bellies outward, its upper corners are round, a rolled edge along its top;
    its far end stands out by lap, over the next one's near end."""
    m = g.m
    a, b, o = Vector((p0[0], 0, p0[1])), Vector((p1[0], 0, p1[1])), Vector((out[0], 0, out[1]))
    long = (b - a).length
    at = [0.0, 0.4 / long, 1.3 / long]
    at += [at[-1] + (1 - 2 * at[-1]) * i / (columns - 5) for i in range(1, columns - 5)] + [1 - q for q in reversed(at)]
    rows = []
    for j in range(7):
        u, row = j / 6, []
        for t in at:
            corner = min(1.0, min(t, 1 - t) * long / 1.8)
            top = y1 - 1.7 * (1 - math.sqrt(max(0.0, 1 - (1 - corner) ** 2)))
            y = y0 + (top - y0) * u
            q = a.lerp(b, t) + o * (lean * (y - y0) + bulge * math.sin(math.pi * (0.12 + 0.76 * u)) + lap * t)
            row.append((q.x, y, q.z))
        rows.append(row)
    centre = (a + b) / 2 - o * 8
    ob = fk.grid(name, rows, m["g_steel" if iron else "g_shell"], 0.4, outward=(centre.x, (y0 + y1) / 2, centre.z))
    g.add(ob if iron else fk.lined(ob, m["g_steel"], m["g_rust"]), (0.8, 1.0) if iron else (0.70, 0.86))
    g.add(line(f"{name}_edge", [tuple(V(p) - o * 0.2) for p in rows[-1]], 0.36, m["g_iron"], 6), (0.85, 1.0))
    return rows


def riveted(g, name, rows, out, ys):
    """Bolts through a strake at the heights ys, a pair near either end and one between."""
    spots = []
    for y in ys:
        for i in (2, len(rows[0]) // 2, len(rows[0]) - 3):
            for low, high in zip(rows, rows[1:]):
                if low[i][1] <= y < high[i][1]:
                    spots.append((tuple(V(low[i]).lerp(V(high[i]), (y - low[i][1]) / (high[i][1] - low[i][1]))), (out[0], 0, out[1])))
    g.bolts(f"{name}_bolts", spots, "g_iron", 0.34, 0.2)


def plates(g):
    m, add = g.m, g.add
    lean = 0.9 / 11.45

    def strip(name, a, b):
        add(fk.bar(name, a, b, 0.35, 1.1, m["g_iron"], edge=0), (0.85, 1.0))

    # The sides, strake over strake from the capsule aft, on two iron strips along the inside of the posts.
    z0, z1, n, y0 = 28.2, -56.2, 6, 3.15
    step = (z0 - z1) / n
    for s in (-1, 1):
        for k in range(n):
            za = z0 - step * k
            rows = strake(g, f"side{s}{k}", (s * (post_x(y0) - 1.75), za), (s * (post_x(y0) - 1.75), za - step - 0.8), (s, 0), y0, 14.4, lean, 0.42,
                          iron=k == (3 if s > 0 else 1))
            riveted(g, f"side{s}{k}", rows, (s, 0), (6.1, 10.9))
        for k, y in enumerate((6.1, 10.9)):
            x = s * (post_x(y) - 1.95)
            strip(f"side_strip{s}{k}", (x, y, POSTS[0] + 0.4), (x, y, POSTS[-1] - 0.4))
        # The pockets: a strake outside and one across either end, on arms from the posts; the corners stay open for the ropes there.
        for i, zm in enumerate(POCKETS):
            for k, dz in enumerate((-8.9, 8.9)):
                for j, y in enumerate((5.4, 9.6)):
                    x = 37.7 + 0.7 * (y - 1.6) / 10.2
                    add(fk.bar(f"pocket_arm{s}{i}{k}{j}", (s * x, y, zm + dz), (s * 40.4, y, zm + dz * 0.86), 0.5, 0.8, m["g_iron"], edge=0),
                            (0.85, 1.0))
            rows = strake(g, f"pocket{s}{i}", (s * 40.1, zm + 8.2), (s * 40.1, zm - 8.2), (s, 0), 1.6, 12.0, 0.03, 0, 0.5)
            riveted(g, f"pocket{s}{i}", rows, (s, 0), (5.4, 9.6))
            for j, y in enumerate((5.4, 9.6)):
                strip(f"pocket_strip{s}{i}{j}", (s * 40.2, y, zm - 8.0), (s * 40.2, y, zm + 8.0))
            for k, way in enumerate((-1, 1)):
                z = zm + way * 11.05
                rows = strake(g, f"pocket_end{s}{i}{k}", (s * 27.6, z), (s * 36.4, z), (0, way), 1.6, 12.0, 0.03, 0, 0.35,
                        iron=(i, k, s) in ((0, 1, 1), (1, 0, -1)))
                riveted(g, f"pocket_end{s}{i}{k}", rows, (0, way), (5.4, 9.6))
                for j, y in enumerate((5.4, 9.6)):
                    strip(f"pocket_end_strip{s}{i}{k}{j}", (s * 27.0, y, z + way * 0.12), (s * 36.2, y, z + way * 0.12))
        # The stern, from the ramp's way to the corner.
        rows = strake(g, f"stern{s}", (s * 16.6, -77.9), (s * 25.6, -75.7), (s * 0.24, -0.97), 3.15, 13.2, 0.02, 0, 0.3)
        riveted(g, f"stern{s}", rows, (s * 0.24, -0.97), (5.9, 10.2))
        for j, y in enumerate((5.9, 10.2)):
            strip(f"stern_strip{s}{j}", (s * 17.0, y, -77.55), (s * 26.0, y, -75.4))
    shut_pod(g)


def shut_pod(g):
    """The capsule made whole again: plates over its hide, shutters with a slit over the pilot's window, a lid on the look-out, iron on its rear end and
    a door in it."""
    m, add = g.m, g.add
    lined = dict(inside=m["g_inside"], rim=m["g_rust"])
    for k, (a0, a1) in enumerate(((121.5, 172.0), (172.8, 225.5))):
        rows = []
        for i in range(9):
            a = a0 + (a1 - a0) * i / 8
            lift = 1.05 + 0.3 * min(1.0, max(0.0, (a - 190.0) / 18))
            rows.append([POD.at(z, a, lift) for z in (49.9, 53.0, 56.5, 60.0, 62.8, 65.0)])
        add(fk.lined(fk.grid(f"pod_plate{k}", rows, m["g_shell"], 0.45, outward=(0, 11, 58)), **lined), (0.86, 1.0))
        g.bolts(f"pod_plate_bolts{k}", [(POD.at(z, a, 1.04 + 0.3 * min(1.0, max(0.0, (a - 190.0) / 18))), POD.normal(z, a)) for z in (51.0, 57.4,
                64.0)
                                       for a in (a0 + 4, (a0 + a1) / 2, a1 - 4)], "g_iron", 0.32, 0.2)
    # A skirt under the look-out, to the nose.
    rows = [[POD.at(z, a, 0.55) for z in (50.6, 54, 58, 62, 66, 69.4)] for a in (-44, -37, -30, -23, -17)]
    add(fk.grid("pod_skirt", rows, m["g_steel"], 0.4, outward=(0, 11, 58)), (0.85, 1.0))
    g.bolts("pod_skirt_bolts", [(POD.at(z, a, 0.54), POD.normal(z, a)) for z in (51.8, 57, 63, 68.4) for a in (-41, -20)], "g_iron", 0.32, 0.2)
    # The shutters, between the window's lip and its sill.
    half, mid, high = WINDOW
    for s in (-1, 1):
        xs = [0.25 + (half - 0.35) * math.sin(math.pi / 2 * i / 7) for i in range(8)]
        rows = [[(s * x, y, nose(x, y) + 0.5) for x in xs] for y in [mid - high / 2 + 0.35 + (high - 0.75) * j / 5 for j in range(6)]]
        leaf = fk.grid(f"shutter{s}", rows, m["g_steel"], 0.4, outward=(0, mid, 60))
        tool = fk.prism(f"shutter_slit{s}", (s * 5.3, 15.6, 82), (0, 0, 1), fk.slit(7.6, 1.15, 0.5), 16)
        fk.cut(leaf, tool)
        add(leaf, (0.85, 1.0))
        g.bolts(f"shutter_bolts{s}", [((s * x, y, nose(x, y) + 0.5), (s * x * 0.05, 0, 1)) for x in (1.2, 9.4) for y in (12.6, 17.0)], "g_iron",
                0.28, 0.18)
    # The look-out's lid, a slit in it, on a hinge ahead.
    ax = (1, 0.0, 0.03)
    lid = fk.revolve("port_lid", PORT, ax, [(1.12, 5.5), (1.5, 5.35), (1.95, 3.8), (2.2, 1.8), (2.25, 0.05)], m["g_steel"], 20, thickness=0.35)
    tool = fk.prism("port_slit", (PORT[0] + 2, PORT[1] + 1.2, PORT[2]), (1, 0, 0), fk.slit(6.4, 1.1, 0.5), 6)
    fk.cut(lid, tool)
    add(lid, (0.85, 1.0))
    for k, dy in enumerate((-2.0, 2.0)):
        add(fk.bar(f"port_hinge{k}", (PORT[0] + 1.75, PORT[1] + dy, PORT[2] + 6.9), (PORT[0] + 2.1, PORT[1] + dy, PORT[2] + 2.6), 0.9, 0.3,
                m["g_iron"], up=(1, 0, 0),
                   edge=0.05))
    # Behind: iron on the boards and the hide either side of the doorway, and a door as high as a sitting head.
    for s in (-1, 1):
        shape = [(6.1, 3.15), (12.2, 3.15), (15.4, 6.2), (16.4, 10.5), (15.6, 14.6), (12.6, 18.2), (8.6, end_y(8.6) - 0.5), (6.1, end_y(6.1) - 0.5)]
        add(panel(f"end_plate{s}", [(s * x, y, 48.42) for x, y in shape], 0.32, m["g_steel"], 0.06), (0.85, 1.0))
        g.bolts(f"end_plate_bolts{s}", [((s * x, y, 48.26), (0, 0, -1)) for x,
                y in ((7.0, 4.4), (11.6, 4.2), (15.2, 8.0), (15.4, 12.6), (12.0, 17.4), (7.0, 19.4),
                                        (7.0, 11.6))], "g_iron", 0.3, 0.18)
    add(panel("end_door", [(-5.5, 3.5, 47.7), (5.5, 3.5, 47.7), (5.5, 14.2, 47.7), (4.6, 15.0, 47.7), (-4.6, 15.0, 47.7), (-5.5, 14.2, 47.7)], 0.32,
            m["g_spar"], 0.06),
        (0.85, 1.0))
    for k, y in enumerate((5.6, 12.4)):
        add(fk.bar(f"end_door_strap{k}", (-6.9, y, 47.45), (4.4, y, 47.45), 1.2, 0.22, m["g_iron"], up=(0, 0, 1), edge=0.05))
        add(line(f"end_door_pin{k}", [(-6.6, y - 1.0, 47.55), (-6.6, y + 1.0, 47.55)], 0.42, m["g_iron"], 6))
    add(line("end_door_grip", [(3.6, 9.6, 47.5), (3.6, 9.4, 47.0), (3.6, 7.8, 47.0), (3.6, 7.6, 47.5)], 0.2, m["g_iron"], 5))
