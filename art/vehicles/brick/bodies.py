"""What the Brick's frame carries behind the cab: the winch, the spare wheel and the ramps of the bare truck (build_deck), or a body that takes
their place: the covered bed (build_bed), the passenger box (build_box), the gun platform (build_guns). The bodies are of the town's gate too: a
floor on sleepers, walls of baulks between iron stakes, the gate's pale leaves over them, posts with caps at their corners. Built by
build.py; plan.py has the measures.
"""
import math
import random

from mathutils import Vector

from common.blendkit import box, hull
from common.formkit import Body, V, bolts, crumple, cut, grid, pipe, prism, revolve, sweep
from kits.gatekit import ball, beam, corner_bolts, cutter, Face, frame_rim, hbeam, panel, rect, worn
from vehicles.brick.ironwork import chain_along, hang, hatch, mark, post_cap, ring, spread, studs, timber
from vehicles.brick.plan import (BED_BACK, BED_FRONT, BED_TOP, BED_X, GUN_BACK, GUN_UP, RAIL_TOP, RAIL_X, ROWS, SIDES, STOOLS, TAIL_Z, TIERS, WHEEL, along, back_face,
                                 collector, side_face)

rng = random.Random(31)
# The walls' baulks: their middle across and thickness, their courses over the sill; the stakes outside them; the hind posts' middles.
LOG_X, LOG = 11.25, 1.6
COURSES = ((6.5, 8.3), (8.36, 10.16), (10.22, 12.0))
STAKE_X = BED_X + 0.18
END_X, END_Z, END = 11.2, -37.85, 1.9
WALL_END = END_Z + END / 2 - 0.1       # The sides' baulks end in those posts.


def uneven(k):
    return rng.uniform(-k, k)


# --- what the bare frame carries ------------------------------------------------------------------------------------------------------------

def tyre(name, c, axis, m, wide=1.95, blocks=22):
    """A stock wheel (build_tyres.py) with fewer faces: its middle, its axle's direction, half its width."""
    c, w, r = V(c), V(axis).normalized(), WHEEL * 1.03
    u = w.cross(Vector((0, 0, 1))).normalized()
    v = w.cross(u)
    base = r - 0.48
    parts = [revolve(name, tuple(c), tuple(w), [(-wide + 0.35, 3.0), (-wide, 3.35), (-wide, base - 0.7), (-wide + 0.55, base), (wide - 0.55, base), (wide, base - 0.7), (wide, 3.35),
                                                (wide - 0.35, 3.0), (-wide + 0.35, 3.0)], m["sidewall"], 24, caps=False)]
    for k in range(blocks):
        for row, turn in ((0, 0.5), (1, 0.0), (-1, 0.0)):
            a = math.tau * (k + turn) / blocks
            d, side = u * math.cos(a) + v * math.sin(a), v * math.cos(a) - u * math.sin(a)
            section = [(-0.55, r), (0.55, r)] if not row else [(row * 0.8, r), (row * (wide - 0.4), r), (row * (wide + 0.02), r - 0.5), (row * (wide + 0.02), r - 1.05)]
            pts = [c + d * q + side * (e * 0.46) + w * h for h, t in section for q in (t, min(t, base - 0.1)) for e in (-1, 1)]
            parts.append(hull(f"{name}_lug{k}_{row}", [tuple(p) for p in pts], m["rubber"], 0))
    parts.append(revolve(f"{name}_disc", tuple(c), tuple(w), [(-0.9, 0.05), (-0.9, 3.15), (1.5, 3.3), (1.5, 3.05), (0.7, 2.6), (0.35, 1.7), (0.35, 0.02)], m["rim"], 20))
    parts.append(bolts(f"{name}_nuts", [(tuple(c + (u * math.cos(math.tau * k / 6) + v * math.sin(math.tau * k / 6)) + w * 0.35), tuple(w)) for k in range(6)], m["steel"], 0.2, 0.25))
    return parts


def build_deck(m):
    """What the bare frame carries: a winch behind the cab, its rope holding down the spare wheel that lies across the girders, and the two
    ramps for loading, pushed in between the girders."""
    parts = []
    add, more = collector(parts, rng)
    z, y = -2.9, 6.1
    for s in SIDES:
        face = Face((s * 4.4, 0, z), (0, 0, -s), (0, 1, 0))
        outline = [(-3.3, RAIL_TOP), (3.3, RAIL_TOP), (3.3, 3.9), (1.5, 8.1), (-1.5, 8.1), (-3.3, 3.9)]
        add(panel(f"cheek{s}", face, outline, 0.8, m, "iron", border=0, edge=0.14))
        add(corner_bolts(f"cheek_bolts{s}", face, outline, 0.7, m, "steel", 0.26, 0.2))
    profile = []
    for k in range(8):
        t = -2.95 + 0.7375 * k
        profile += [(t, 1.55), (t + 0.37, 1.92)]
    add(revolve("coil", (0, y, z), (1, 0, 0), profile + [(2.95, 1.55)], m["rope"], 14))
    for s in SIDES:
        add(worn(revolve(f"flange{s}", (s * 3.3, y, z), (1, 0, 0), [(-0.22, 2.55), (0.22, 2.55)], m["steel"], 16), m, width=0.07))
    add(revolve("shaft", (0, y, z), (1, 0, 0), [(-6.2, 0.55), (5.6, 0.55)], m["dark"], 10))
    # The hand wheel on the right, the gear on the left.
    add(ring("crank", (-6.0, y, z), (1, 0, 0), 2.35, 0.25, m["steel"], 18, 6))
    for k in range(4):
        a = math.tau * (k + 0.35) / 4
        add(pipe(f"spoke{k}", [(-6.0, y, z), (-6.0, y + 2.3 * math.sin(a), z + 2.3 * math.cos(a))], 0.19, m["steel"], sides=6))
        add(pipe(f"grip{k}", [(-6.0, y + 2.35 * math.sin(a), z + 2.35 * math.cos(a)), (-7.2, y + 2.35 * math.sin(a), z + 2.35 * math.cos(a))], 0.24, m["dark"], sides=6))
    teeth = []
    for k in range(14):
        a = math.tau * k / 14
        teeth += [(2.2 * math.cos(a + d), 2.2 * math.sin(a + d)) if q else (1.8 * math.cos(a + d), 1.8 * math.sin(a + d)) for d, q in ((-0.14, 0), (-0.08, 1), (0.08, 1), (0.14, 0))]
    add(prism("gear_wheel", (5.35, y, z), (1, 0, 0), teeth, 0.35, m["burnt"]))
    more(tyre("spare", (0.0, RAIL_TOP + 1.95, -13.6), (0, 1, 0), m))
    # The winch's rope over it to the girders, inside of the twin wheels.
    top = RAIL_TOP + 1.95 + 2.1
    add(pipe("rope_a", [(1.0, y - 1.8, z - 0.6), (1.4, 5.6, -6.4), (1.0, top, -8.7), (0.4, top + 0.05, -13.0), (-0.6, top, -18.0), (-1.0, 4.6, -19.2), (-1.1, 2.4, -19.6)], 0.22, m["rope"], bend=0.7, sides=5))
    add(pipe("rope_b", [(-5.3, 3.0, -12.2), (-5.8, 4.3, -12.4), (-4.8, top, -12.5), (0.2, top + 0.15, -13.4), (4.8, top, -14.4), (5.8, 4.3, -14.6), (5.3, 3.0, -14.8)], 0.22, m["rope"], bend=0.7, sides=5))
    # The ramps: each three thick planks between iron cleats, shod with a toe; they lie on the tail and the last cross member, a chain over both.
    for i, (x, z0, z1) in enumerate(((-1.88, -41.2, -22.3), (1.84, -40.4, -21.0))):
        a, b = V((x, 3.42, z0)), V((x, 2.5, z1))
        for k in range(3):
            dx = (k - 1) * 1.16
            add(timber(f"ramp{i}{k}", tuple(a + V((dx, uneven(0.04), 0))), tuple(b + V((dx, uneven(0.04), uneven(0.5)))), 1.1, 0.86, m, edge=0.12))
        add(worn(box(f"ramp_toe{i}", (x - 1.78, a.y - 0.52, z0 - 0.15), (x + 1.78, a.y + 0.52, z0 + 1.2), m["steel"], 0.09), m))
        for k in range(5):
            c = a.lerp(b, (3.2 + 3.5 * k) / (z1 - z0))
            add(beam(f"cleat{i}{k}", (x - 1.72, c.y + 0.52, c.z), (x + 1.72, c.y + 0.52, c.z), 0.7, 0.36, m, "iron", edge=0.05))
            add(bolts(f"cleat_bolts{i}{k}", [((x + d, c.y + 0.7, c.z), (0, 1, 0)) for d in (-1.16, 1.16)], m["steel"], 0.2, 0.14))
    z = -34.6
    add(chain_along("ramp_chain", [(-3.8, 2.2, z), (-3.6, 3.75, z), (-1.8, 3.92, z), (1.8, 3.92, z), (3.55, 3.75, z), (3.75, 2.2, z)], m, pitch=1.2, wire=0.17, width=0.45))
    return parts


# --- what the bodies have in common ---------------------------------------------------------------------------------------------------------

def floor(m, add, back=END_Z + 0.7):
    """What every body stands on: a sleeper on each girder, bearers out from it on the frame's arms and on the tail, boards as far as `back`, a sill
    along either side. Over the hind wheels nothing of it is lower than y 4.5."""
    y = RAIL_TOP + 0.75
    for s in SIDES:
        add(timber(f"sleeper{s}", (s * RAIL_X, y, BED_FRONT - 0.2), (s * RAIL_X, y, -34.2), 1.9, 1.5, m, edge=0.12))
        for i, (z, out) in enumerate(((-1.2, 11.9), (-10.6, 11.9), (-27.5, 11.9), (-37.8, 10.1))):
            add(beam(f"bearer{s}{i}", (s * (RAIL_X + 0.9), y, z), (s * out, y, z), 1.5, 1.5, m, "iron"))
        add(timber(f"side_sill{s}", (s * LOG_X, 5.5, BED_FRONT), (s * LOG_X, 5.5, WALL_END), 1.7, 1.9, m, edge=0.17))
    wide = 20.8 / 5
    for i in range(5):
        x = -10.4 + wide * (i + 0.5)
        add(timber(f"floor{i}", (x, BED_TOP - 0.5, BED_FRONT - abs(uneven(0.2))), (x, BED_TOP - 0.5, back), wide - 0.06, 1.0, m, edge=0.08))


def logs(m, add, name, s, z0, z1, courses):
    """Baulks along side s, one on the other."""
    for i, (a, b) in enumerate(courses):
        x = s * (LOG_X + uneven(0.03))
        add(timber(f"{name}{s}{i}", (x, (a + b) / 2, z0), (x, (a + b) / 2, z1), LOG, b - a, m, edge=0.17))


def front(m, add, courses):
    """Baulks across the front, thin: the first riders' feet stand behind them."""
    for i, (a, b) in enumerate(courses):
        add(timber(f"front_log{i}", (-10.45, (a + b) / 2, BED_FRONT - 0.3), (10.45, (a + b) / 2, BED_FRONT - 0.3), 0.5, b - a, m, edge=0.1))


def stake(m, add, name, s, z, top, ys):
    """An iron up the outside of side s from its sill, bolted through the baulks at the heights ys."""
    add(beam(f"{name}{s}", (s * STAKE_X, 4.45, z), (s * STAKE_X, top, z), 1.25, 0.42, m, "iron", up=(s, 0, 0), edge=0.07))
    add(studs(f"{name}_bolts{s}", [((s * (STAKE_X + 0.21), y, z), (s, 0, 0)) for y in ys], m["steel"], 0.3, 0.22))


def end_posts(m, add, more, top):
    """The two posts at the hind corners, on the tail's shoes."""
    for s in SIDES:
        high = top - 0.3 * (s < 0)
        add(hbeam(f"end_post{s}", [(s * END_X, 3.1, END_Z), (s * END_X, high, END_Z)], END, END, m, "iron", up=(0, 0, 1), flange=0.46, web=0.6, edge=0.12))
        more(post_cap(f"end_cap{s}", s * END_X, END_Z, high, END, END, m, 0.85))


def cord(name, points, radius, m, up, sides=5):
    """A thin rope straight from point to point."""
    return sweep(name, [tuple(p) for p in points], [(radius * math.cos(math.tau * k / sides), radius * math.sin(math.tau * k / sides)) for k in range(sides)], m["rope"], up=up)


def crate(m, add, name, lo, hi):
    """A crate of boards between iron bands."""
    add(worn(box(name, lo, hi, m["timber"], 0.14), m, "timber_end"))
    for i, k in enumerate((0.22, 0.78)):
        x = lo[0] + (hi[0] - lo[0]) * k
        path = [(x, lo[1] + 0.2, lo[2] - 0.05), (x, hi[1] + 0.05, lo[2] - 0.05), (x, hi[1] + 0.05, hi[2] + 0.05), (x, lo[1] + 0.2, hi[2] + 0.05)]
        add(sweep(f"{name}_band{i}", path, [(-0.35, -0.1), (0.35, -0.1), (0.35, 0.06), (-0.35, 0.06)], m["dark"], up=(1, 0, 0)))


def strap_hinge(m, add, name, face, pin, end, y, wide=0.75):
    """A forged strap on a leaf, from its pin (across) to its end, tapering, a knuckle at the pin and three bolts."""
    way = 1 if end > pin else -1
    pts = [face.at(a, y + h * k, d) for a, k in ((pin, 1.0), (end, 0.62)) for h in (-wide, wide) for d in (-0.35, 0.34)]
    add(worn(hull(name, pts, m["iron"], 0.09), m))
    add(bolts(f"{name}_bolts", [(face.at(pin + (end - pin) * k, y, 0.34), face.w) for k in (0.22, 0.52, 0.82)], m["steel"], 0.27, 0.2))
    add(revolve(f"{name}_pin", face.at(pin - 0.25 * way, y, 0.1), tuple(face.v), [(-wide - 0.35, 0.42), (-wide - 0.25, 0.55), (wide + 0.25, 0.55), (wide + 0.35, 0.42)], m["steel"], 8))


# --- the covered bed ------------------------------------------------------------------------------------------------------------------------

# The bows' places along z and the cover over them: it springs from the walls' top, hangs a hand over their outside and sinks in between the bows.
BOWS = (0.3, -8.8, -17.9, -27.0, -36.1)
SPRING, HIGH = 12.0, 8.6


def _cover():
    st = []
    for i, z in enumerate(BOWS):
        st.append((z, 12.75, SPRING - HIGH, SPRING + HIGH, 2.6))
        if i:
            st.append(((z + BOWS[i - 1]) / 2, 12.6, SPRING - HIGH + 0.8, SPRING + HIGH - 0.8, 2.5))
    return Body(st)


COVER = _cover()


def build_bed(m):
    """The covered bed: walls of baulks, a gate's leaf where some were broken out, a hide cover laced down over five bows, a leaf for a tailboard."""
    parts = []
    add, more = collector(parts, rng)
    floor(m, add)
    mids = [sum(c) / 2 for c in COURSES]
    for s in SIDES:
        logs(m, add, "log", s, BED_FRONT, WALL_END, COURSES)
        for i, z in enumerate((-0.5, *BOWS[1:4])):
            stake(m, add, f"stake{i}", s, z, 11.0, (5.5, *mids[:2]))
        # The leaf let into the wall.
        z0, z1 = ((-17.1, -9.6), (-26.2, -18.7))[s < 0]
        face = side_face(s, BED_X + 0.25)
        outline = rect(*along(s, z0, z1), 4.7, 11.2, cuts=(0.9, 0, 0, 0))
        add(panel(f"leaf{s}", face, outline, 0.7, m, "taupe" if s > 0 else "hull2", "taupe2" if s > 0 else None, border=0.8 if s > 0 else 0, sink=0.2, slope=0.24, edge=0.15))
        add(corner_bolts(f"leaf_bolts{s}", face, outline, 0.45, m, "steel", 0.28, 0.2))
    front(m, add, ((BED_TOP, 7.62), (7.68, 9.8), (9.86, 11.9)))

    # The cover, its patches, the bow at its hind edge, what closes its front.
    a0, a1 = -6.0, 186.0
    for i, (z0, z1, lift) in enumerate(((BOWS[2] - 0.6, BOWS[0], 0.0), (BOWS[-1], BOWS[2] + 0.6, 0.1))):     # sewn of two, the hind one over the other
        add(COVER.skin(f"cover{i}", m["canvas"], z0, z1, a0, a1, 0.2, lift, dz=2.4, da=10.7))
    for i, (z0, z1, b0, b1) in enumerate(((-15.6, -11.2, 52, 78), (-32.5, -29.0, 118, 139))):
        add(COVER.skin(f"patch{i}", m["hide"], z0, z1, b0, b1, 0.12, 0.18, dz=2.2, da=10))
    add(worn(COVER.rib("end_bow", m["timber"], BOWS[-1] + 0.35, 0.8, 0.7, 0, 180, -0.95, 10, 0.08), m, "timber_end"))
    ring_ = [COVER.at(BOWS[0] - 0.4, a, -0.3)[:2] for a in range(0, 181, 15)]
    add(panel("cover_front", Face((0, 0, BOWS[0] - 0.2), (1, 0, 0), (0, 1, 0)), ring_, 0.15, m, "canvas", border=0, edge=0))
    # Laced to nails along the walls, a rope over it in every bay.
    for s in SIDES:
        path, nails = [], []
        n = 22
        for k in range(n + 1):
            z = -0.9 - 34.4 * k / n
            low = k % 2
            p = (s * (BED_X + 0.45), 9.0, z) if low else V(COVER.at(z, a0 + 1.5 if s > 0 else a1 - 1.5, 0.12))
            path.append(tuple(p))
            if low:
                nails.append(((s * (BED_X - 0.05), 9.0, z), (s, 0, 0)))
        add(cord(f"lace{s}", path, 0.15, m, (s, 0, 0), 4))
        add(bolts(f"nails{s}", nails, m["dark"], 0.22, 0.62, sides=4))
    for i, (z, dz) in enumerate(((-4.2, 0.5), (-13.4, -0.6), (-22.4, 0.7), (-31.5, -0.4))):
        path = [(BED_X + 0.45, 9.0, z - dz)] + [COVER.at(z + dz * (a - 90) / 90, a, 0.16) for a in range(-3, 185, 11)] + [(-BED_X - 0.45, 9.0, z + dz)]
        add(cord(f"rope{i}", path, 0.19, m, (0, 0, 1)))

    # Behind: the posts, the tailboard on its hinges, a chain to either post.
    end_posts(m, add, more, 13.6)
    add(beam("end_sill", (-10.1, BED_TOP - 0.55, END_Z - 0.1), (10.1, BED_TOP - 0.55, END_Z - 0.1), 1.5, 1.1, m, "iron"))
    face = back_face(END_Z - 0.75)
    outline = rect(-9.95, 9.95, 5.75, 12.3, cuts=(0, 0, 0.8, 1.7))
    add(panel("tailboard", face, outline, 0.85, m, "taupe", "taupe2", border=0.9, sink=0.26, slope=0.28, edge=0.16))
    back = Face(face.at(0, 0, -0.26), face.u, face.v)
    more(mark("tail_mark", back, [(-7.3, 6.9), (-4.9, 6.9), (-1.7, 9.6), (1.5, 6.9), (3.9, 6.9), (-0.4, 11.0), (-3.0, 11.0)], m, rng))
    for i, a in enumerate((-6.6, 6.6)):
        pts = [face.at(a + w * k, y, d) for y, k in ((5.5, 1.0), (11.0, 0.62)) for w in (-0.75, 0.75) for d in (-0.35, 0.34)]
        add(worn(hull(f"tail_strap{i}", pts, m["iron"], 0.09), m))
        add(bolts(f"tail_bolts{i}", [(face.at(a, y, 0.34), face.w) for y in (7.0, 8.7, 10.4)], m["steel"], 0.27, 0.2))
        add(revolve(f"tail_pin{i}", face.at(a, 5.45, 0.05), (1, 0, 0), [(-1.2, 0.42), (-1.1, 0.55), (1.1, 0.55), (1.2, 0.42)], m["steel"], 8))
    for s in SIDES:
        p, q = (s * 10.6, 12.2, END_Z - 1.15), face.at(-s * 8.9, 10.4, 0.25)
        add(chain_along(f"tail_chain{s}", hang(p, q, 0.55, 6), m, pitch=1.0, wire=0.15, width=0.4))
        add(ball(f"tail_ring{s}", q, 0.36, m["steel"], detail=1))

    # In its mouth: a hide tied back to the right bow, crates and sacks.
    cols, rows_, lines = 18, 8, []
    tie = V((-10.9, 13.2, END_Z + 1.9))
    for j in range(rows_ + 1):
        t, line = j / rows_, []
        for i in range(cols + 1):
            a = 176 - 84 * i / cols
            p, q = V(COVER.at(BOWS[-1] + 0.5, a, -1.0)), V((-10.7 + 3.4 * i / cols, 11.6, END_Z + 2.0))
            p = p.lerp(q, t)
            p = p.lerp(tie, 0.72 * math.exp(-((t - 0.72) / 0.22) ** 2) * (i / cols) ** 0.5)
            p.z += 0.42 * math.sin(math.tau * 4.5 * i / cols) * (0.3 + 0.7 * t)
            line.append(tuple(p))
        lines.append(line)
    add(grid("mouth_hide", lines, m["hide"], 0.13, outward=(-6, 14, 0), even=False))
    crate(m, add, "crate0", (-9.6, BED_TOP, -34.6), (-3.2, 12.2, -28.0))
    crate(m, add, "crate1", (0.6, BED_TOP, -35.0), (8.6, 11.0, -28.6))
    crate(m, add, "crate2", (2.6, 11.0, -34.0), (7.4, 15.4, -29.4))
    for i, (p, r) in enumerate((((-6.2, 13.4, -31.2), 2.3), ((-1.4, 12.2, -31.6), 2.1), ((-1.2, 8.0, -31.8), 2.5))):
        add(crumple(ball(f"sack{i}", p, r, m["hide"], 0.72), 0.22, 1.7, i * 2.3))
    return parts


# --- the passenger box ----------------------------------------------------------------------------------------------------------------------

# Its walls: the leaves' foot and head, their ends along z, a slit beside every row at its riders' eyes; the roof boards' foot and top.
LEAF = (12.36, 20.55)
BAYS = (-0.7, -8.6, -16.6, -24.6, -32.6)
EYES, ROOF = (17.5, 18.75), (20.7, 21.4)


def build_box(m):
    """The passenger box: baulks to the riders' shoulders, over them the gate's leaves with a slit beside every seat, a boarded roof with a hatch, a
    barred door behind and a step under it; two seats a row on either side of the aisle."""
    parts = []
    add, more = collector(parts, rng)
    floor(m, add)
    mids = [sum(c) / 2 for c in COURSES]
    for s in SIDES:
        logs(m, add, "log", s, BED_FRONT, WALL_END, COURSES)
        for i, (z1, z0) in enumerate(zip(BAYS, BAYS[1:])):
            # Of the leaves some are pressed plate, some a barge's; no two stand quite level.
            face = side_face(s, BED_X - 0.05 + 0.06 * ((i + (s > 0)) % 2))
            pale = (i + (s > 0)) % 3 != 1
            dy = uneven(0.12)
            leaf = panel(f"leaf{s}{i}", face, rect(*along(s, z0 + 0.1, z1 - 0.1), LEAF[0] + dy, LEAF[1] + dy, cuts=(0, 0, 0.7, 0.7)), 0.7, m, "taupe" if pale else "hull2",
                         "taupe2" if pale else None, border=0.8 if pale else 0, sink=0.24, slope=0.24, edge=0.14)
            mid = (z0 + z1) / 2
            spread(leaf, face, [-s * (mid + d) for d in (-2.4, 0.0, 2.4)], (14.2, 16.3))
            hole = rect(*along(s, mid - 2.2, mid + 2.2), *EYES, cut=0.25)
            add(cut(leaf, cutter(f"slit_cut{s}{i}", face, hole, m, 1.2)))
            add(frame_rim(f"slit_lip{s}{i}", face, rect(*along(s, mid - 2.35, mid + 2.35), EYES[0] - 0.15, EYES[1] + 0.15), 0.6, 0.42, m, "iron", 0.09, lift=-0.24 if pale else 0.0))
        # The last bay: baulks to the roof.
        rest = [LEAF[0] + (LEAF[1] - LEAF[0]) * k / 4 for k in range(5)]
        logs(m, add, "end_log", s, BAYS[-1] - 0.05, WALL_END, [(a + 0.03, b - 0.03) for a, b in zip(rest, rest[1:])])
        for i, z in enumerate((-0.7, *BAYS[1:])):
            stake(m, add, f"stake{i}", s, z, ROOF[0] - 0.3, (5.5, mids[1], 13.6, 19.6))
        add(beam(f"eave{s}", (s * 12.05, ROOF[0] - 0.02, BED_FRONT + 0.1), (s * 12.05, ROOF[0] - 0.02, -36.6), 0.9, 0.5, m, "iron", edge=0.08))
        add(beam(f"front_post{s}", (s * LOG_X, COURSES[-1][1], BED_FRONT - 0.6), (s * LOG_X, ROOF[0] - 0.25, BED_FRONT - 0.6), 1.6, 1.1, m, "iron", up=(s, 0, 0)))
    # The front: a leaf over baulks, a barred window in it where the cab has one.
    front(m, add, ((BED_TOP, 7.75), (7.8, 10.05), (10.1, LEAF[0])))
    face = Face((0, 0, BED_FRONT - 0.05), (1, 0, 0), (0, 1, 0))
    leaf = panel("front_leaf", face, rect(-10.4, 10.4, LEAF[0] + 0.05, ROOF[0] - 0.05), 0.5, m, "taupe", "taupe2", border=0.8, sink=0.18, slope=0.2, edge=0.14)
    add(cut(leaf, cutter("front_window", face, rect(-1.6, 5.6, 13.7, 16.1, cut=0.2), m, 1.2)))
    add(frame_rim("front_window_rim", face, rect(-1.75, 5.75, 13.55, 16.25), 0.55, 0.3, m, "iron", 0.08, lift=-0.18))
    for x in (0.2, 2.0, 3.8):
        add(pipe(f"front_bar{x}", [(x, 13.5, BED_FRONT - 0.3), (x, 16.3, BED_FRONT - 0.3)], 0.2, m["steel"], sides=6))

    # The roof: boards from the front to the hind posts under flat irons, a hatch in it.
    hx, hz0, hz1 = 2.7, -21.6, -15.6
    edges = (-12.35, -9.1, -5.9, -hx - 0.15, 0.0, hx + 0.15, 5.9, 9.1, 12.35)
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        y = sum(ROOF) / 2 + uneven(0.05)
        for k, (p, q) in enumerate(((BED_FRONT + 0.35 + uneven(0.2), BED_BACK - 0.5 + uneven(0.3)),) if i not in (3, 4) else ((BED_FRONT + 0.35, hz1), (hz0, BED_BACK - 0.5))):
            if i in (0, 7):
                q = -36.5      # The outer ones end at the posts.
            add(timber(f"roof{i}{k}", ((a + b) / 2, y, p), ((a + b) / 2, y, q), b - a - 0.07, ROOF[1] - ROOF[0], m))
    for i, z in enumerate((-0.7, *BAYS[1:])):
        add(beam(f"roof_iron{i}", (-12.3, ROOF[1] + 0.13, z), (12.3, ROOF[1] + 0.13, z), 1.05, 0.26, m, "iron", edge=0.06))
        add(studs(f"roof_bolts{i}", [((x, ROOF[1] + 0.26, z), (0, 1, 0)) for x in (-10.7, -7.5, -4.3, 4.3, 7.5, 10.7)], m["steel"], 0.28, 0.2))
    more(hatch("hatch", -hx, hx, hz0, hz1, ROOF[1], m, turned=True))

    # Behind: the capped posts, a wall of baulks and leaves on either side of the door.
    end_posts(m, add, more, 21.9)
    zb = END_Z - 0.25
    add(beam("end_sill", (-10.1, BED_TOP - 0.55, zb), (10.1, BED_TOP - 0.55, zb), 1.7, 1.1, m, "iron"))
    add(beam("lintel", (-10.1, ROOF[0] - 0.75, zb), (10.1, ROOF[0] - 0.75, zb), 1.5, 1.4, m, "iron"))
    for s in SIDES:
        add(beam(f"jamb{s}", (s * 3.75, BED_TOP, zb), (s * 3.75, ROOF[0] - 1.4, zb), 1.0, 1.5, m, "iron", up=(0, 0, 1)))
        for i in range(3):
            y0, y1 = BED_TOP + 0.05 + 2.3 * i, BED_TOP + 2.3 * (i + 1)
            add(timber(f"back_log{s}{i}", (s * 4.3, (y0 + y1) / 2, zb + uneven(0.05)), (s * 10.15, (y0 + y1) / 2, zb + uneven(0.05)), 1.2, y1 - y0 - 0.03, m, edge=0.16))
        a0, a1 = sorted((-s * 4.35, -s * 10.1))
        face = back_face(zb - 0.62)
        outline = rect(a0, a1, 12.5, ROOF[0] - 1.5)
        add(panel(f"back_leaf{s}", face, outline, 0.7, m, "hull2" if s < 0 else "taupe", None if s < 0 else "taupe2", border=0 if s < 0 else 0.75, sink=0.24, slope=0.24, edge=0.14))
        add(corner_bolts(f"back_bolts{s}", face, outline, 0.42, m, "steel", 0.27, 0.2))
    face = back_face(zb - 0.72)
    door = panel("door", face, rect(-3.15, 3.15, BED_TOP + 0.2, ROOF[0] - 1.6, cuts=(0, 0, 0.9, 0.9)), 0.8, m, "taupe", "taupe2", border=0.75, sink=0.26, slope=0.26, edge=0.15)
    window = rect(-1.75, 1.75, 14.6, 17.3, cut=0.2)
    add(cut(door, cutter("window_cut", face, window, m, 1.4)))
    add(frame_rim("window", face, rect(-1.9, 1.9, 14.45, 17.45), 0.6, 0.4, m, "iron", 0.09, lift=-0.26))
    for i, a in enumerate((-0.95, 0.0, 0.95)):
        add(pipe(f"window_bar{i}", [face.at(a, 14.4, -0.35), face.at(a, 17.5, -0.35)], 0.2, m["steel"], sides=6))
    for i, y in enumerate((8.0, 12.6)):
        strap_hinge(m, add, f"door_strap{i}", face, 3.3, -1.7, y)
    add(worn(box("door_latch", (1.5, 10.2, zb - 1.35), (4.4, 10.95, zb - 0.6), m["steel"], 0.1), m))
    add(pipe("door_grip", [face.at(-2.45, 9.0, -0.1), face.at(-2.45, 9.1, 0.75), face.at(-2.45, 11.9, 0.75), face.at(-2.45, 12.0, -0.1)], 0.2, m["steel"], bend=0.35, sides=6, steps=2))
    # The step, in an iron hung from the tail.
    z = TAIL_Z - 1.25 - 0.55
    for s in SIDES:
        add(worn(sweep(f"step_iron{s}", [(s * 2.75, 2.4, z + 0.35), (s * 2.75, -4.7, z - 0.4), (s * 2.75, -4.7, z - 2.3)], [(-0.45, -0.14), (0.45, -0.14), (0.45, 0.14), (-0.45, 0.14)], m["iron"],
                       up=(1, 0, 0), edge=0.05), m))
    add(timber("step", (-3.3, -4.2, z - 1.45), (3.3, -4.2, z - 1.45), 1.8, 0.7, m, edge=0.12))

    # Inside: a boarded box a seat, a hide on it, a plank for a back.
    for i, z in enumerate(ROWS):
        for s in SIDES:
            x = s * 7.4
            add(box(f"seat{i}{s}", (x - 2.5, BED_TOP, z - 1.6), (x + 2.5, 9.0, z + 1.5), m["timber"], 0))
            add(box(f"seat_hide{i}{s}", (x - 2.7, 9.0, z - 2.1), (x + 2.7, 10.0, z + 2.1), m["hide"], 0))
            add(hull(f"seat_back{i}{s}", [(xx, y, zz) for xx in (x - 2.6, x + 2.6) for y, zz in ((9.4, z - 2.75), (16.0, z - 3.3), (9.4, z - 2.1), (16.0, z - 2.75))], m["timber"], 0))
    return parts


# --- the gun platform -----------------------------------------------------------------------------------------------------------------------

# The walls stand this high over a tier's floor: the guns swing over them.
WALL = 8.0


def battlement(s, z0, z1, y0, y1, notch=1.7, deep=1.45):
    """The outline of a leaf on side s, its head cut into three merlons."""
    a0, a1 = along(s, z0, z1)
    w = (a1 - a0 - 2 * notch) / 3
    out = [(a0, y0), (a1, y0), (a1, y1)]
    for k in (2, 1):
        right = a0 + k * (w + notch)
        out += [(right, y1), (right, y1 - deep), (right - notch, y1 - deep), (right - notch, y1)]
    return out + [(a0, y1)]


def build_guns(m):
    """The gun platform: three tiers stepping up toward the back, each with a stool, a sawn-off gate post for its gun behind it and a chest of
    bolts; walls of baulks with the gate's leaves over them, cut into battlements, a capped post at every step, a ladder behind."""
    parts = []
    add, more = collector(parts, rng)
    floor(m, add, TIERS[0][2])
    end = WALL_END
    # The baulks fill each side up to under the leaves.
    rows = ((6.5, 8.3), (8.36, 10.8), (10.86, 13.3))
    for s in SIDES:
        for i, (row, (high, z1, z0)) in enumerate(zip(rows, TIERS)):
            logs(m, add, f"log{i}", s, z1 - 0.05 * i, end, (row,))
            back = max(z0, end)
            face = side_face(s, BED_X - 0.05)
            pale = (i + (s > 0)) % 2 == 0 or i == 2
            outline = battlement(s, back + (1.0 if i < 2 else 0.5), z1 - (1.3 if not i else 1.0), row[1] + 0.06, high + WALL)
            add(panel(f"leaf{s}{i}", face, outline, 0.75, m, "taupe" if pale else "hull2", "taupe2" if pale else None, border=0.62 if pale else 0, sink=0.22, slope=0.22, edge=0.15))
            z = (z1 + back) / 2
            stake(m, add, f"stake{i}", s, z, row[1] + 1.6, (5.5, sum(row) / 2, row[1] + 0.95))
        for i, (high, z1, _) in enumerate(TIERS):
            if i:     # A post at each step.
                top = high + WALL + 0.35
                add(hbeam(f"step_post{s}{i}", [(s * END_X, 4.5, z1), (s * END_X, top, z1)], END, END, m, "iron", up=(0, 0, 1), flange=0.46, web=0.6, edge=0.12))
                more(post_cap(f"step_cap{s}{i}", s * END_X, z1, top, END, END, m, 0.7))
        add(beam(f"front_post{s}", (s * LOG_X, 6.4, BED_FRONT - 0.65), (s * LOG_X, TIERS[0][0] + WALL + 0.2, BED_FRONT - 0.65), 1.7, 1.2, m, "iron", up=(s, 0, 0)))
    end_posts(m, add, more, TIERS[2][0] + WALL + 0.35)
    front(m, add, ((BED_TOP, 8.1), (8.16, 10.76), (10.82, TIERS[0][0] + WALL - 0.2)))

    # The upper tiers: a riser, a floor of boards.
    for i, (high, z1, z0) in enumerate(TIERS[1:], 1):
        low = TIERS[i - 1][0]
        add(timber(f"riser{i}", (-10.35, (low + high) / 2 - 0.5, z1 - 0.45), (10.35, (low + high) / 2 - 0.5, z1 - 0.45), 0.9, high - low - 1.0, m, edge=0.1))
        wide = 20.7 / 5
        for k in range(5):
            x = -10.35 + wide * (k + 0.5)
            add(timber(f"tier{i}{k}", (x, high - 0.5, z1 + 0.25 + uneven(0.12)), (x, high - 0.5, max(z0, END_Z - 0.6)), wide - 0.06, 1.0, m, edge=0.08))

    for i, (high, z) in enumerate(zip((t[0] for t in TIERS), STOOLS)):
        # The gun's foot: a post sawn off on a plate, two baulks' ends and a plate on it, deeper behind: a harpoon turret's two weights stand
        # there, 2.9 behind its foot, and are sunk 0.75 into it.
        g, top = z - GUN_BACK, high + GUN_UP
        add(hbeam(f"gun_post{i}", [(0, high + 0.1, g), (0, top - 1.3, g)], 2.1, 2.1, m, "iron", up=(0, 0, 1), flange=0.5, web=0.6, edge=0.12))
        add(worn(box(f"gun_sole{i}", (-2.2, high, g - 2.2), (2.2, high + 0.38, g + 2.2), m["steel"], 0.1), m))
        for s in SIDES:
            add(timber(f"gun_head{i}{s}", (s * 1.31, top - 0.85, g - 3.02), (s * 1.31, top - 0.85, g + 1.15), 2.58, 1.06, m, edge=0.1))
        add(worn(box(f"gun_plate{i}", (-2.78, top - 0.34, g - 3.2), (2.78, top, g + 1.7), m["steel"], 0.1), m))
        add(beam(f"gun_prop{i}", (0, top - 4.9, g - 0.95), (0, top - 1.3, g - 2.6), 0.9, 0.45, m, "iron", up=(1, 0, 0), edge=0.07))
        add(bolts(f"gun_bolts{i}", [((a * 1.65, high + 0.38, g + b * 1.65), (0, 1, 0)) for a in SIDES for b in SIDES], m["dark"], 0.32, 0.25))
        # The stool.
        add(revolve(f"stool{i}", (0, high, z), (0, 1, 0), [(0, 1.6), (0.3, 1.6), (0.35, 0.5), (3.4, 0.5), (3.5, 1.5), (3.7, 1.5)], m["steel"], 10))
        add(crumple(revolve(f"stool_hide{i}", (0, high + 3.7, z), (0, 1, 0), [(0, 1.7), (0.15, 1.95), (0.55, 1.95), (0.8, 1.6), (0.8, 0.05)], m["hide"], 12), 0.06, 1.2, i))
        # Bolts in a chest by the wall, the lid of one up.
        s = -1 if i != 1 else 1
        x0, x1 = sorted((s * 10.2, s * 7.0))
        crate(m, add, f"chest{i}", (x0, high, g - 1.6), (x1, high + 2.7, g + 3.0))

    # Behind: baulks under the last floor, a wall with a gap at the ladder's head.
    zb = END_Z - 0.2
    add(beam("end_sill", (-10.1, BED_TOP - 0.55, zb), (10.1, BED_TOP - 0.55, zb), 1.7, 1.1, m, "iron"))
    for i, (a, b) in enumerate(((5.55, 7.45), (7.5, 9.45))):
        add(timber(f"back_log{i}", (-10.15, (a + b) / 2, zb), (10.15, (a + b) / 2, zb), 1.3, b - a, m, edge=0.16))
    face = back_face(zb - 0.55)
    top = TIERS[2][0] + WALL
    x0, x1 = -10.1, 4.9        # Across, looking from behind: the gap is on the right side.
    w = (x1 - x0 - 2 * 1.7) / 3
    outline = [(x0, 10.55), (x1, 10.55), (x1, top)]
    for k in (2, 1):
        right = x0 + k * (w + 1.7)
        outline += [(right, top), (right, top - 1.45), (right - 1.7, top - 1.45), (right - 1.7, top)]
    add(panel("back_leaf", face, outline + [(x0, top)], 0.75, m, "taupe", "taupe2", border=0.62, sink=0.22, slope=0.22, edge=0.15))
    for a in (-6.0, 1.2):
        add(beam(f"back_iron{a}", face.at(a, 5.6, 0.12), face.at(a, 12.6, 0.12), 1.2, 0.4, m, "iron", up=(0, 0, 1), edge=0.07))
        add(bolts(f"back_bolts{a}", [(face.at(a, y, 0.32), face.w) for y in (6.5, 8.5, 11.9)], m["steel"], 0.29, 0.2))
    a0, a1 = 5.8, 9.3
    for a in (a0, a1):
        add(worn(sweep(f"ladder{a}", [face.at(a, top - 0.8, 0.45), face.at(a, 5.8, 0.45), face.at(a, 3.4, 1.35), face.at(a, -3.6, 1.35)], [(-0.3, -0.16), (0.3, -0.16), (0.3, 0.16), (-0.3, 0.16)], m["iron"],
                       up=(1, 0, 0), edge=0.05), m))
    for k in range(6):
        y = -2.9 + 2.55 * k
        out = 0.45 + 0.9 * min(1.0, max(0.0, (5.8 - y) / 2.4))
        add(pipe(f"ladder_rung{k}", [face.at(a0 - 0.4, y, out), face.at(a1 + 0.4, y, out)], 0.24, m["steel"], sides=6))
    add(chain_along("gap_chain", hang(face.at(4.7, 15.6, 0.0), face.at(10.2, 15.9, 0.0), 0.7, 6), m, pitch=1.05, wire=0.15, width=0.4))
    return parts
