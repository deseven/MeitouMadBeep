"""The Cicada's capsule: its hoops, hide and glass, the seats and the lamp."""
import math

from mathutils import Vector, noise

from common import formkit as fk
from common.blendkit import cylinder, hull, steering_wheel
from vehicles.cicada.deck import rim_line, rim_y
from vehicles.cicada.forms import V, board, line, loft, panel, sheet, smooth, turned, whole, wrapped
from vehicles.cicada.plan import DECK, LAMP, POD, PORT, SEATS, WINDOW, low_corner


def nose(x, y):
    """The z of the capsule's front at x and y."""
    lo, hi = 60.0, POD.z1
    for _ in range(40):
        z = (lo + hi) / 2
        w, y0, y1, n, _dx = POD.station(z)
        if (abs(x) / w) ** n + (abs(y - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** n < 1:
            lo = z
        else:
            hi = z
    return (lo + hi) / 2


# The capsule's frames behind its seam, and its open end's outline (POD's at z 49.6).
FRAMES, SEAM, DOME = (50.9, 55.8, 60.8), 65.6, 71.0


def end_x(y):
    """The half width of the capsule's open end at y."""
    w, y0, y1, n, _dx = POD.station(49.6)
    n += low_corner(49.6) * (2 * y < y0 + y1)
    return w * max(0.0, 1 - abs((2 * y - y0 - y1) / (y1 - y0)) ** n) ** (1 / n)


def end_y(x, up=1):
    """The top (or the bottom) of the capsule's open end at x."""
    w, y0, y1, n, _dx = POD.station(49.6)
    n += low_corner(49.6) * (up < 0)
    return (y0 + y1) / 2 + up * (y1 - y0) / 2 * max(0.0, 1 - abs(x / w) ** n) ** (1 / n)


def build_pod(g):
    import bpy
    m, add, rng = g.m, g.add, g.rng
    # One thin shell: two courses of plates, the rear one's right quarter gone, and a pressed nose.
    arcs = (-46, 57), (57, 123), (123, 226)
    front = [fk.prism("window", (0, WINDOW[1], 82), (0, 0, 1), fk.slit(2 * WINDOW[0], WINDOW[2], 0.3), 14)]
    left = [fk.prism("port", PORT, (1, 0, 0), [(4.7 * math.cos(math.tau * k / 20), 4.7 * math.sin(math.tau * k / 20)) for k in range(20)], 6)]
    lined = dict(inside=m["g_inside"], rim=m["g_rust"])
    for i, (z0, z1) in enumerate(((50.0, SEAM), (SEAM, DOME))):
        for k, (a0, a1) in enumerate(arcs):
            if (i, k) == (0, 2):
                continue
            p = POD.skin(f"shell{i}{k}", m["g_shell"], z0 + 0.12, z1 - 0.12, a0 + 0.35, a1 - 0.35, 0.5, rng.uniform(-0.05, 0.1), dz=2.4, da=7.4,
                    **lined)
            add(whole(fk.cut(p, *left, keep=True)) if (i, k) == (0, 0) else p, (0.9, 1.0))
    # The nose's rings lie closer together toward its end.
    rings = (DOME + 0.12, 73.0, 74.8, 76.4, 77.8, 79.1, 80.2, 81.2, 82.0, 82.55, 82.87, 83.0, 83.04)
    rows = [[POD.at(z, 360 * k / 32, 0.04) for k in range(32)] for z in rings] + [[(0.0, 8.25, POD.z1 + 0.04)] * 32]
    nose_shell = fk.lined(fk.grid("nose", rows, m["g_shell"], 0.45, closed=True, outward=(0, 9, 76)), **lined)
    whole(fk.cut(nose_shell, *front, keep=True))
    add(wrapped(nose_shell), (0.9, 1.0))
    for tool in front + left:
        bpy.data.objects.remove(tool)
    # Its ribs and stringers, thin.
    for i, z in enumerate(FRAMES + (SEAM, DOME)):
        add(POD.rib(f"pod_rib{i}", m["g_iron"], z, 0.75, 0.7, -46 if i < 4 else 8, 226 if i < 4 else 172, -1.25, 9, 0.08), (0.85, 1.0))
    # Straps over the seams, and a rolled lip at its open end.
    add(POD.rib("pod_strap", m["g_iron"], SEAM, 1.1, 0.32, -44, 224, 0.05, 7, 0.08), (0.85, 1.0))
    add(POD.rib("pod_lip", m["g_iron"], 50.3, 1.0, 1.1, -46, 226, -0.75, 7, 0.15), (0.9, 1.0))
    g.bolts("pod_bolts", [(POD.at(SEAM, a, 0.36), POD.normal(SEAM, a)) for a in (-20, 12, 40, 72, 108, 150, 180, 206)], radius=0.26, height=0.18)
    pod_hide(g)
    pod_end(g)
    # The window ahead of the pilot: a lip over it, a sill, two bars, all lying on the shell.
    half, mid, high = WINDOW
    for name, y, a, b, reach in (("lip", mid + high / 2 + 0.15, 0.7, 0.26, half + 0.4), ("sill", mid - high / 2 - 0.1, 0.5, 0.26, half + 0.1)):
        st = [(x, y, nose(x, y) + 0.1, a, b, 4) for x in (reach * math.sin(math.pi / 2 * (k - 6) / 6) for k in range(13))]
        add(loft(name, st, m["g_iron"], flat=True), (0.9, 1.0))
    for k, x in enumerate((-4.3, 3.9)):
        ys = [mid + (high + 0.4) * (i / 5 - 0.5) for i in range(6)]
        add(line(f"window_bar{k}", [(x, y, nose(x, y) - 0.35) for y in ys], 0.33, m["g_iron"], 6), (0.9, 1.0))
    # One sheet of other iron, bolted on low on its right.
    add(POD.skin("nose_patch", m["g_steel"], 70.4, 77.8, 181, 216, 0.22, 0.32, dz=1.9, da=7), (0.9, 1.0))
    spots = ((71.0, 183.5), (71.0, 198), (71.0, 213), (74.2, 183.5), (74.2, 213.5), (77.2, 184), (77.2, 198), (77.2, 213))
    g.bolts("nose_patch_bolts", [(POD.at(z, a, 0.36), POD.normal(z, a)) for z, a in spots], "g_iron", 0.27, 0.18)
    # The left look-out: a ring let into the shell, flaked paint over rust, a cross of iron in it.
    ax = (1, 0.0, 0.03)
    add(turned("port_ring", PORT, ax, [(-0.9, 4.5), (-0.9, 5.7), (0.5, 5.9), (1.1, 5.5), (1.1, 4.8), (0.4, 4.4)], m["g_flake"], 24, edge=0.08))
    g.bolts("port_bolts", [((PORT[0] + 0.95, PORT[1] + 5.15 * math.sin(math.tau * k / 8), PORT[2] + 5.15 * math.cos(math.tau * k / 8)),
            ax) for k in range(8)], radius=0.26)
    for k, (dy, dz) in enumerate(((4.6, 0.0), (0.0, 4.6))):
        add(line(f"port_bar{k}", [(PORT[0] + 0.1 + 0.3 * k, PORT[1] + w * dy, PORT[2] + w * dz) for w in (-1, 1)], 0.3, m["g_iron"], 6))
    # On its roof a roll of sailcloth under two lashings.
    rolled(g, "roof_roll", (-7.6, 23.6, 56.2), (6.8, 23.9, 55.0), 1.35, "g_canvas", 2)


def pod_hide(g):
    """What stands in for the capsule's missing quarter: a hide drawn taut over its ribs, laced to the roof's plate, held under an iron strip at either
    end."""
    m, add = g.m, g.add
    z0, z1, laces, ribs = 49.9, 64.95, 6, (49.9,) + FRAMES[1:] + (64.95,)

    def lift(z, a):
        i = max(k for k in range(len(ribs) - 1) if ribs[k] <= z + 1e-6)
        t = (z - ribs[i]) / (ribs[i + 1] - ribs[i])
        held = min(1.0, abs(a - 122.0) / 9)
        skirt = min(1.0, max(0.0, (a - 196.0) / 16))        # it stands off a little at the deck
        return 0.42 + 0.3 * skirt - 1.15 * (4 * t * (1 - t)) ** 0.65 * held * (1 - skirt) + 0.1 * noise.noise(Vector((z * 0.5, a * 0.09, 3)))

    rows = []
    for i in range(16):
        row = []
        for j in range(25):
            t = j / 24
            hem = 121.0 + 2.0 * (4 * (t * laces % 1.0) * (1 - t * laces % 1.0)) ** 0.7
            a = hem + (226.5 - hem) * i / 15
            z = z0 + (z1 - z0) * t
            row.append(POD.at(z, a, lift(z, a)))
        rows.append(row)
    add(fk.grid("pod_hide", rows, m["g_hide"], 0.2, outward=(0, 11, 58)), (0.92, 1.0))
    for k, (z, w) in enumerate(((50.4, 0.9), (64.4, 0.9))):
        add(POD.rib(f"pod_strip{k}", m["g_iron"], z, w, 0.22, 122.5, 225, 0.42, 7, 0.06), (0.85, 1.0))
    g.bolts("pod_strip_bolts", [(POD.at(z, a, 0.62), POD.normal(z, a)) for z in (50.4, 64.4) for a in (127, 146, 165, 184, 203, 220)], radius=0.24,
            height=0.16)
    pitch = (z1 - z0) / laces
    cord, eyes = [], []
    for k in range(laces + 1):
        cord.append(POD.at(z0 + pitch * k, 122.6, 0.55))
        if k < laces:
            cord.append(POD.at(z0 + pitch * (k + 0.5), 116.6, 0.32))
            eyes.append((POD.at(z0 + pitch * (k + 0.5), 116.6, 0.08), POD.normal(60, 116.6)))
    g.rope("pod_lace", cord, 0.17, 4)
    g.bolts("pod_eyes", eyes, "g_iron", 0.34, 0.16)


def pod_end(g):
    """The capsule's open end, closed: boards to a sitting head's height either side of a doorway, a hide laced into the lip over them, a curtain in the
    doorway."""
    m, add, rng = g.m, g.add, g.rng
    door, sill, lintel = 5.3, 13.2, 17.4
    for s in (-1, 1):
        # The doorway's posts, from the deck to the lip, and the rail the boards are nailed to.
        add(loft(f"door_post{s}", [(s * door, DECK - 0.1, 49.0, 0.55, 0.55, 2), (s * door, 12.0, 49.05, 0.5, 0.5, 2),
                (s * (door + 0.1), end_y(door) - 0.2, 49.2, 0.42, 0.42, 2)], m["g_pole"], (0, 0, 1), 7, 0.1), (0.85, 1.0))
        add(board(f"door_rail{s}", (s * (door - 0.5), 11.4, 48.95), (s * (end_x(11.4) - 0.2), 11.4, 48.95), 1.4, 0.45, m["g_plank"], (0, 0, -1)),
                (0.8, 1.0))
        x = door + 0.2
        for k, w in enumerate((2.5, 2.1, 2.7, 2.3, 1.9)):
            x1 = min(x + w, 16.75)
            top = sill + rng.uniform(-0.5, 0.4)
            lo = [max(DECK + 0.05, end_y(q, -1) + 0.1) for q in (x, x1)]
            hi = [min(top + rng.uniform(-0.15, 0.15), end_y(q) - 0.1) for q in (x, x1)]
            add(panel(f"end_board{s}{k}", [(s * x, lo[0], 49.45), (s * x1, lo[1], 49.45), (s * x1, hi[1], 49.45), (s * x, hi[0], 49.45)], 0.42,
                    m["g_plank"], 0.07), (0.72, 1.0))
            x = x1 + 0.12
        g.bolts(f"end_nails{s}", [((s * q, 11.4 + dy, 48.75), (0, 0, -1)) for q, dy in ((7.0, 0.3), (9.2, -0.3), (11.5, 0.3), (14.0, -0.2))],
                "g_dark", 0.2, 0.12)
    # The hide: three pieces of one sheet, over the boards' tops and over the doorway.
    for k, (xa, xb, low) in enumerate(((-16.4, -door, sill - 1.6), (-door, door, lintel - 0.9), (door, 16.4, sill - 1.6))):
        rows = []
        for j in range(5):
            row = []
            for i in range(9):
                x = xa + (xb - xa) * i / 8
                hi = end_y(x) - 0.35
                y = low + (max(hi, low + 0.3) - low) * j / 4
                t = 4 * (i / 8) * (1 - i / 8)
                row.append((x, y, 49.02 - 0.3 * t * (4 * j / 4 * (1 - j / 4) + 0.5) - 0.14 * noise.noise(Vector((x * 0.4, y * 0.4, 5)))))
            rows.append(row)
        add(fk.grid(f"end_hide{k}", rows, m["g_hide"], 0.18, outward=(0, 12, 60)), (0.92, 1.0))
    # Its lacing round the lip.
    for k, a in enumerate(range(22, 160, 11)):
        p, q = V(POD.at(49.7, a, -1.5)), V(POD.at(50.1, a + 3.0, 0.45))
        g.rope(f"end_lace{k}", [(p.x, p.y, 48.8), (*(q * 0.75 + p * 0.25).to_tuple()[:2], 49.3), tuple(q)], 0.16, 4)
    # The curtain on its pole, not quite drawn.
    add(loft("curtain_pole", [(x, lintel + 0.02 * x, 48.6, 0.34, 0.34, 2) for x in (-door - 0.9, 0.0, door + 0.9)], m["g_pole"], (0, 0, 1), 6, 0.08),
            (0.85, 1.0))
    hem = [(door - 0.2 - (2 * door - 0.9) * i / 14, lintel - 0.25, 48.55 - 0.35 * math.sin(i * 1.9)) for i in range(15)]
    foot = [(x + 0.35 * math.sin(i * 0.9), DECK + 0.5 + 0.3 * math.sin(i * 0.7), z - 0.3 * math.sin(i * 1.9 + 0.6)) for i,
            (x, _, z) in enumerate(hem)]
    add(sheet("curtain", hem, foot, m["g_canvas"], 0.0, (0, 0, -1), 5, 0.25, 0.18, 4, 7, 0.25, 0.3, (0, 12, 60)), (0.9, 1.0))
    for i in range(0, 15, 2):
        x, _, _ = hem[i]
        add(line(f"curtain_ring{i}", [(x, lintel - 0.5, 48.6), (x, lintel - 0.35, 48.15), (x, lintel + 0.5, 48.6), (x, lintel - 0.35, 49.0)], 0.11,
                m["g_iron"], 4, closed=True))


def rolled(g, name, a, b, radius, mat, straps=3):
    """A rolled cloth or hide between two game points, lashed: its body a little uneven, its ends drawn in."""
    m, a, b = g.m, V(a), V(b)
    st = []
    for i in range(9):
        k = i / 8
        r = radius * (1 + 0.09 * noise.noise(Vector((i * 0.9, radius * 40, 6)))) * (0.84 if i in (0, 8) else 1)
        st.append((*a.lerp(b, k), r, r * 0.92, 2.2))
    g.add(loft(name, st, m[mat], (0, 1, 0) if abs((b - a).normalized().y) < 0.8 else (1, 0, 0), 10, 0.25), (0.85, 1.0))
    for i in range(straps):
        g.lash(f"{name}_strap{i}", tuple(a.lerp(b, (i + 0.6) / (straps + 0.2))), b - a, radius * 1.05, 0.5)


def build_seats(g):
    """Three chairs of hide slung in a pipe frame, the pilot's behind a wheel at a small panel."""
    m, add = g.m, g.add
    for i, (sx, sy, sz) in enumerate(SEATS):
        n = f"seat{i}"
        # The sling: the cushion's line, then up the back.
        prof = [(4.35, 3.8), (4.5, 3.2), (4.42, 1.4), (4.45, 0.0), (5.0, -0.72), (7.4, -1.05), (10.6, -1.5)]
        rows = [[(sx - 2.5 + 5.0 * k / 4, sy + y - 0.12 * (1 - (k / 2 - 1) ** 2), sz + z) for k in range(5)] for y, z in prof]
        add(fk.grid(n, rows, m["g_hide"], 0.3, outward=(sx, sy + 9, sz + 5)), (0.85, 1.0))
        for s in (-1, 1):
            x = sx + s * 2.75
            foot = sx + s * (1.9 if s * sx > 0 else 2.75)       # clear of the shell, which draws in there
            add(line(f"{n}_side{s}", [(x, sy + 4.2, sz + 4.0), (x, sy + 4.15, sz - 0.2), (x, sy + 5.0, sz - 1.0), (x, sy + 11.0, sz - 1.8)], 0.26,
                    m["g_iron"], 6))
            add(line(f"{n}_leg{s}", [(foot, sy - 0.1, sz + 3.2), (x, sy + 4.2, sz - 0.4)], 0.24, m["g_iron"], 5))
            add(line(f"{n}_legb{s}", [(foot, sy - 0.1, sz - 0.9), (x, sy + 4.2, sz + 3.4)], 0.24, m["g_iron"], 5))
        for k, (y, z) in enumerate(((4.15, 3.95), (10.9, -1.8))):
            add(line(f"{n}_cross{k}", [(sx - 2.75, sy + y, sz + z), (sx + 2.75, sy + y, sz + z)], 0.24, m["g_iron"], 5))
    # The panel under the slit, on two legs; the wheel's column, levers.
    add(hull("panel", [(x, y, z) for y, z in ((7.4, 75.4), (10.3, 74.8), (10.7, 77.0), (7.8, 77.4)) for x in (-7.4, 7.4)], m["g_spar"], 0.25))
    for s in (-1, 1):
        add(line(f"panel_leg{s}", [(s * 5.6, 2.8, 74.6), (s * 5.8, 8.2, 76.2)], 0.3, m["g_iron"], 5))
    steering_wheel(add, SEATS[0], 2.3, 0.28, m["g_iron"], m["g_steel"], 75.4, 0.3, 4)
    for i, (x, tip) in enumerate(((-5.4, 1.5), (-6.4, -0.8), (5.6, 0.6))):
        add(line(f"lever{i}", [(x, 9.5, 75.0), (x, 13.2, 74.0 - tip)], 0.2, m["g_steel"], 5))
        add(cylinder(f"lever_knob{i}", (x, 13.4, 73.9 - tip), 0.42, 0.9, m["g_hide"], axis="y", segments=8, bevel=0.15))


def lamp(g):
    """The lamp on a stalk off the bow's rim, a bucket under a hood."""
    m, add = g.m, g.add
    x, y, z = LAMP
    add(fk.revolve("lamp_bucket", (x, y, z - 3.0), (0, 0, 1), [(0, 0.7), (0.4, 1.3), (2.0, 1.65), (3.0, 1.75)], m["g_iron"], 14))
    add(turned("lamp_ring", (x, y, z), (0, 0, 1), [(-0.7, 1.6), (-0.7, 2.0), (0.3, 2.0), (0.3, 1.5)], m["g_steel"], 14))
    add(cylinder("lamp_glass", (x, y, z - 0.05), 1.55, 0.25, m["g_glass"], axis="z", segments=14, bevel=0.04))
    foot = min(rim_line(), key=lambda p: abs(p[0] - x + 0.4))
    add(line("lamp_stalk", [p[:3] for p in smooth([(foot[0], rim_y(foot[1]), foot[1]), (x + 0.5, 2.6, z - 1.4), (x, y - 1.2, z - 2.0)], 3)], 0.32,
            m["g_iron"], 6))
