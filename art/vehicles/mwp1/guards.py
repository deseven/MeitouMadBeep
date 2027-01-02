"""The MWP1's armour on its legs (build.py): what covers the rams (drive.py) in its thighs, down its shins and along the many-legged sets' frames,
in the stages of the torso's armour (armour.py) and made like it.

scrap     an odd plate or two bolted crooked over the rams in the girders: some of them still shows.
plates    fitted plates that close every channel, and one bent over each ram that lies behind a bone: its rod is still bare.
heavy     a second plate on those, the ram behind a thigh in a closed guard down to a drum round the knee, a shin's whole open back closed, the lower ends of
          its plates, the frames' corners and the gap between the quadruped's and the torso too: nowhere a hole left to shoot into.

What lies under a closed channel or guard is not built (shut).
"""
from mathutils import Vector

from kits.yardkit import cham
from vehicles.mwp1.form import HIP_Z, SIDES, span

V = Vector
# The stages that cover something of a thigh, a shin and a frame.
STAGES = {"thigh": ("scrap", "plates", "heavy"), "shin": ("plates", "heavy"), "frame": ("scrap", "plates", "heavy")}


def shut(stage):
    """Whether the channels are closed in that stage of the armour (None: none fitted)."""
    return stage in ("plates", "heavy")


def side(y, m, name, s, x, outline, thick, mat, bolts=(), **k):
    """A plate facing out to the side s with the outline [(along, height)], its outer face x out, and its bolts."""
    y.plate(name, [(s * x, h, z) for z, h in outline], (s, 0, 0), thick, mat, **{"bevel": 0.15, "cuts": 3.3, "warp": 0.04, **k})
    if bolts:
        y.bolts(f"{name}_bolts", [(s * x, h, z) for z, h in bolts], (s, 0, 0), m["iron"], 0.36, 0.24)


# --- the thighs --------------------------------------------------------------------------------------------------------------------------------

def thigh(y, m, k, head, plates, top, root, stage):
    """Over the channels of a thigh's girder (legs.girder has k, head, plates, top and root), and over the ram behind it."""
    from vehicles.mwp1.armour import tilted
    from vehicles.mwp1.legs import apron, arc, on
    iron, steel, skin = m["iron"], m["steel"], m["skin"]
    edge = lambda rows, h: on(rows, h) - on(rows, h, 3) - 0.1         # where a front plate's folded side ends
    if stage == "scrap":
        mid = (head + k) / 2 + 1.3
        for s, mat, turn, shade in ((1, m["burnt"], 5, (1.5, 1.65)), (-1, steel, -4, (0.95, 1.05))):
            outline, corners = tilted(-0.35, mid, 4.7, min(6.6, (head - k) * 0.5), turn * s, (0.3, 1.0, 0.3, 0.3))
            side(y, m, f"scrap{s}", s, 3.34, outline, 0.42, mat, corners, shade=shade, dents=[((s * 3.34, mid - 0.8, -0.6), 2.2, -0.25)])
            if head - k > 15:
                outline, corners = tilted(-0.75, k + 6.4, 3.9, 3.5, -7 * s, 0.3)
                side(y, m, f"patch{s}", s, 3.05, outline, 0.35, steel, corners[1:], shade=(0.8, 0.9))
        return
    lap, low, high = plates[0][-1][0], k + 3.5, min(head + 1.2, plates[0][0][0] - 0.1)
    parts = [(high, lap, plates[0]), (lap - 0.3, low, plates[1])] if lap - low > 5 else [(high, low, None)]
    at = lambda rows, h: edge(rows or (plates[0] if h > lap else plates[1]), h)
    for s in SIDES:
        for i, (a, b, rows) in enumerate(parts):
            last = i == len(parts) - 1
            outline = [(-2.85, a), (at(rows, a), a), (at(rows, b), b), (-1.7, b), (-2.85, b + 1.3)] if last else [(-2.85, a), (at(rows, a), a), (at(rows, b), b), (-2.85, b)]
            bolts = [(-2.15, a - 0.7), (at(rows, a) - 0.65, a - 0.7), (at(rows, b) - 0.65, b + 0.7), (-1.4 if last else -2.15, b + 0.7)]
            side(y, m, f"cover{s}{i}", s, 3.12, outline, 0.55, steel, bolts if stage == "plates" else (), shade=(0.72, 0.84))
        if stage == "heavy":
            a, b = high - 0.6, low + 0.95
            outline = [(-2.2, a), (at(None, a) - 0.55, a), (at(None, lap - 0.1) - 0.6, lap), (at(None, b) - 0.5, b), (-1.5, b), (-2.2, b + 0.8)]
            middle = (a + b) / 2
            bolts = [(-1.5, a - 0.75), (0.85, a - 0.75), (-0.9, b + 0.75), (0.8, b + 0.75)] + ([(-1.5, middle), (0.95, middle)] if a - b > 8 else [])
            side(y, m, f"second{s}", s, 3.62, outline, 0.54, skin, bolts, shade=(0.68, 0.8), dents=[((s * 3.62, middle + 2, -0.4), 2.2, -0.25)])
    # The ram behind: a plate over its barrel; or a guard all the way down, drawn in where the shin comes up when the knee folds.
    if stage == "plates":
        rows = [(top + 1.0, 1.75, 4.95, 1.75), (top - 4.0, 1.75, 5.0, 1.8), (top - 9.3, 1.75, 5.0, 1.8)] if k < -22 else [(top + 1.0, 1.75, 4.95, 1.75), (top - 6.2, 1.75, 5.0, 1.8)]
        spots = (rows[0][0] - 1.0, rows[-1][0] + 1.2)
    else:
        rows = [(top + 2.9, 1.9, root, 0.9), (top + 1.7, 2.15, root + 1.05, 1.55), (top + 0.3, 2.3, 4.85, 1.95), (k + 9.2, 2.3, 4.8, 1.9), (k + 5.2, 2.1, 4.15, 1.35), (k + 1.2, 1.9, 3.95, 1.2)]
        spots = (rows[2][0] - 0.6, (rows[2][0] + rows[3][0]) / 2, rows[3][0] + 0.5)
        # As far out as the shin's knee plate lets it turn past.
        y.wall("knee_drum", "+x", -2.6, [(z, k + h) for z, h in arc(0, 0, 3.8, 100, 290, 9)], 5.2, iron, 0.12)
    apron(y, "ram_guard", rows, steel, 0.5, -1, shade=(0.7, 0.82))
    y.bolts("ram_guard_bolts", [(s * (on(rows, h, 1) - 1.35), h, -on(rows, h)) for s in SIDES for h in spots], (0, 0, -1), iron, 0.36, 0.24)


# --- the shins --------------------------------------------------------------------------------------------------------------------------------

def shin(y, m, top, bottom, web, stage, calves=()):
    """Over the ram down the open back of a shin from top to bottom (height, along: legs.held) between its two webs of that outline; and in the heaviest
    stage, where that closes the whole back, a second plate on each of its calves: [(name, rows, bolts)] as legs.bark has them."""
    from vehicles.mwp1.legs import apron, bark, on
    (h0, z0), (h1, z1) = top, bottom
    out = lambda h: 1.45 - (z0 + (z1 - z0) * (h - h0) / (h1 - h0))
    half = (h0 + h1) / 2
    if stage == "plates":
        rows = [(h0 - 1.5, 1.7, out(h0 - 1.5), 1.9), (half - 0.9, 1.7, out(half - 0.9), 1.9)]
        spots = (rows[0][0] - 0.9, rows[1][0] + 0.9)
    else:
        behind = sorted(((h, -z) for z, h in web if z < 0), reverse=True)
        down = lambda h, w, z: (h, w, z, max(0.9, z - on(behind, max(h, behind[-1][0] + 0.01), 1) + 0.35))          # its sides reach in between the webs
        rows = [(h0 + 2.2, 2.9, -z0 - 1.6, 1.0), down(h0 + 0.5, 2.9, out(h0) - 0.35), down(h0 - 1.2, 2.9, out(h0 - 1.2)),
                down(half - 1.0, 2.9, out(half - 1.0)), down(h1 + 0.6, 2.72, out(h1 + 0.6)), (h1 - 1.5, 1.9, out(h1) - 1.0, 1.9)]
        spots = (rows[2][0] - 0.3, rows[3][0], rows[4][0] + 0.7)
        for name, lines, at in calves:
            for s in SIDES:
                bark(y, m, f"{name}{s}", s, lines, at, 0.5)
        end(y, m, "ankle_guard_end", rows[-1], 1.9, -1, 0.45)
    apron(y, "ankle_guard", rows, m["steel"], 0.45, -1, shade=(0.75, 0.88))
    y.bolts("ankle_guard_bolts", [(s * (on(rows, h, 1) - 1.3), h, -on(rows, h)) for s in SIDES for h in spots], (0, 0, -1), m["iron"], 0.34, 0.22)


def end(y, m, name, row, to, way=1, thick=0.65):
    """Closes the lower end of a folded plate (the last row of legs.apron's, so thick, before or with way -1 behind its bone) as far in as to."""
    h, w, z, _ = row
    a, b = sorted((way * to, way * (z - thick * 0.6)))
    y.block(name, (thick * 0.8 - w, h + 0.06, a), (w - thick * 0.8, h + 0.5, b), m["iron"], 0)


def doubled(rows, inset, out=0.42):
    """A calf's plate (legs.bark) once more: so far out from it and so much smaller all round."""
    from vehicles.mwp1.legs import on
    a, b = rows[0][0] - inset, rows[-1][0] + inset
    line = lambda h: (h, on(rows, h, 1) + out, on(rows, h, 2) + inset * 0.8, on(rows, h, 3) - inset * 0.8)
    return [line(a)] + [line(h) for h, *_ in rows if b + 0.6 < h < a - 0.6] + [line(b)]


# --- the frames -------------------------------------------------------------------------------------------------------------------------------

def spine(y, m, name, s, z0, z1, stage):
    """Over a channel of the quadruped's spine, from its foot at z0 to the hip's housing at z1: no further out than the thigh leaves it room that swings
    back past it."""
    from vehicles.mwp1.armour import tilted
    iron, lo, hi = m["iron"], min(z0, z1), max(z0, z1)
    if stage == "scrap":
        for i, q in enumerate((0.2, 0.78)):
            z = z0 + (z1 - z0) * q
            y.flat(f"{name}_iron{s}{i}", [(s * 5.28, -19.75, z), (s * 5.28, -11.65, z)], (0, 0, 1), iron, w=0.95, t=0.2, bevel=0.05)
            y.bolts(f"{name}_iron_bolts{s}{i}", [(s * 5.38, h, z) for h in (-19.5, -11.95)], (s, 0, 0), m["bare"], 0.28, 0.16)
        outline, corners = tilted((lo + hi) / 2, -16.1, (hi - lo) * 0.86, 4.7, 5 * s, (0.3, 0.3, 1.0, 0.3))
        mat, shade = (m["ochre"], (0.85, 0.95)) if (s > 0) == (z0 > 0) else (m["burnt"], (1.5, 1.65))
        side(y, m, f"{name}_scrap{s}", s, 5.7, outline, 0.36, mat, corners, shade=shade, dents=[((s * 5.7, -16.5, (lo + hi) / 2), 2.0, -0.2)])
        return
    a, b, low, high = lo + 0.05, hi, -19.25, -12.15        # let in between the flanges
    bolts = [(z, h) for z in (a + 0.75, b - 0.75) for h in (low + 0.75, (low + high) / 2, high - 0.75)] if stage == "plates" else ()
    side(y, m, f"{name}_cover{s}", s, 4.85, cham(a, low, b, high, 0.0), 0.5, m["steel"], bolts, shade=(0.95, 1.05), lying=True)
    if stage == "heavy":
        side(y, m, f"{name}_second{s}", s, 5.25, cham(a + 0.65, low + 0.65, b - 0.55, high - 0.65, 0.4), 0.48, m["skin"], [(z, h) for z in (a + 1.4, b - 1.3) for h in (low + 1.4, high - 1.4)], shade=(0.95, 1.05))


def corner(y, m, name, s, z0, z1):
    """The plate across the corner between a hanger's edge at z0 and the spine's foot at z1."""
    a, b = (10.25, z0), (6.75, z1)
    way = 1 if z1 > z0 else -1
    points = [(s * x, h, z) for (x, z), h in ((a, -19.3), (b, -19.3), (b, -12.1), (a, -12.1))]
    n = V((s * abs(z1 - z0), 0, way * (a[0] - b[0]))).normalized()
    y.plate(name, points, tuple(n), 0.5, m["steel"], 0.14, shade=(0.95, 1.05))
    y.bolts(f"{name}_bolts", [tuple(V(points[0]).lerp(V(points[1]), q) + V((0, h, 0))) for q in (0.2, 0.8) for h in (0.9, 6.3)], tuple(n), m["iron"], 0.38, 0.26)


def under_sill(y, m, top):
    """Closes the gap under the torso over the quadruped's frame, whose top is given: a plate beside each stay up to the nose and one before each stop, notched
    for the floor's beams, with a tongue in between the sill's flanges; behind the sill a skirt from hip to hip against the stops."""
    iron, low = m["iron"], top - 0.13
    fore = [(7.95, low), (16.5, low), (16.1, -10.6), (15.0, -8.7), (14.4, -8.0), (13.9, -7.9), (13.9, -9.5), (12.9, -9.5), (12.9, -10.7), (13.9, -10.7),
            (13.9, -11.28), (10.97, -11.28), (10.97, -11.56), (9.63, -11.56), (9.63, -11.05), (7.95, -11.05)]
    hind = [(-9.2, low - 0.07), (-9.2, -11.05), (-11.23, -11.05), (-11.23, -11.56), (-12.57, -11.56), (-12.57, -11.28), (-14.9, -11.28), (-14.9, -10.7), (-13.9, -10.7),
            (-13.9, -9.55), (-15.3, -9.55), (-15.3, low - 0.07)]
    for s in SIDES:
        y.wall(f"prop{s}", "+x", s * 3.8 - 0.35, fore, 0.7, iron, 0.06)
        y.wall(f"stop_toe{s}", "+x", s * 3.6 - 0.3, hind, 0.6, iron, 0)
    half = [(5.35, low - 0.04), (5.35, -12.4), (8.6, -12.4), (8.6, -11.55), (9.4, -11.55), (9.4, -10.5), (8.5, -9.6)]
    y.wall("skirt", "-z", -15.2, half + [(-x, h) for x, h in half[::-1]], 0.5, m["steel"], 0.14, shade=(0.95, 1.05))
    y.bolts("skirt_bolts", [(s * x, h, -15.7) for s in SIDES for x, h in ((7.9, -11.6), (8.2, -10.35), (4.7, -10.35), (1.3, -10.35))], (0, 0, -1), iron, 0.36, 0.24)


def rail(y, m, name, s, way, stage):
    """Over the rams before a rail of the spider's cradle, between the hanger and the end's housing (way +1 ahead, -1 behind)."""
    from vehicles.mwp1.armour import tilted
    iron, at = m["iron"], lambda u: HIP_Z + way * u
    if stage == "scrap":
        for i, u in enumerate((6.6, 9.4)):
            y.flat(f"rail_iron{name}{i}", [(s * 10.9, -11.55, at(u)), (s * 12.05, -11.55, at(u)), (s * 12.05, -16.0, at(u)), (s * 10.9, -16.0, at(u))], (0, 0, 1), iron, w=0.85, t=0.24, bevel=0.05)
        z = at(8.0)
        outline, corners = tilted(z, -13.9, 4.6, 3.5, -5 * s * way, (0.3, 0.9, 0.3, 0.3))
        mat, shade = (m["burnt"], (1.5, 1.65)) if s * way > 0 else (m["steel"], (1.0, 1.1))
        side(y, m, f"rail_scrap{name}", s, 12.58, outline, 0.4, mat, corners, shade=shade)
        return
    # Along the two housings its ends give way to them.
    inner, outer = (5.75, 10.95), (5.75, 10.0)
    if stage == "heavy": inner, outer = (3.0, 10.95), (4.1, 10.0)
    low, high = -15.9, -11.75
    y.wedge(f"rail_cover{name}", [(s * x, h, at(u)) for x, ends, c in ((11.0, inner, 0.0), (12.0, outer, 0.0), (12.5, outer, 0.5)) for u in ends for h in (low + c, high - c)], m["steel"], 0.15, shade=(0.95, 1.05))
    spots = [(at(u), h) for u in (outer[0] + 0.7, outer[1] - 0.7) for h in (low + 1.15, high - 1.15)]
    if stage == "plates":
        y.bolts(f"rail_bolts{name}", [(s * 12.5, h, z) for z, h in spots], (s, 0, 0), iron, 0.36, 0.24)
    else:
        a, b = sorted((at(outer[0] + 0.55), at(outer[1] - 0.55)))
        side(y, m, f"rail_second{name}", s, 12.95, cham(a, low + 0.95, b, high - 0.95, 0.35), 0.5, m["skin"], [(a + 0.7, low + 1.65), (b - 0.7, low + 1.65), (a + 0.7, high - 1.65), (b - 0.7, high - 1.65)], shade=(0.95, 1.05))


def gusset(y, m, end, s, z, foot):
    """The plate that closes the corner over a strut of the spider's cradle, from the beam at z to the pelvis (end and s: which of the four), foot the rail's
    underside."""
    at = HIP_Z + end * 5.6
    points = [(s * 9.35, foot - 0.25, z - end * 2.4), (s * 6.6, -19.35, at), (s * 9.35, foot - 0.25, at)]
    n = (s * 0.8, -0.6, 0)
    y.plate(f"gusset{end}{s}", points, n, 0.45, m["steel"], 0.12, shade=(1.1, 1.25))
    a, b, c = (V(p) for p in points)
    y.bolts(f"gusset_bolts{end}{s}", [tuple(p) for p in (a + (b + c - a * 2) * 0.13, c + (a + b - c * 2) * 0.13, b + (a + c - b * 2) * 0.13)], n, m["iron"], 0.34, 0.24)


def beam(y, m, end, z, stage):
    """Over the valves and pipes on a beam of the spider's cradle, whose outer face is at z (end +1 ahead, -1 behind)."""
    from vehicles.mwp1.armour import tilted
    iron, n = m["iron"], (0, 0, end)
    if stage == "scrap":
        for x in (-3.4, 3.4):
            y.flat(f"beam_iron{end}{x}", [(x, -11.55, z + end * 0.3), (x, -11.55, z + end * 1.95), (x, -16.0, z + end * 1.95), (x, -16.0, z + end * 0.3)], (1, 0, 0), iron, w=0.85, t=0.24, bevel=0.05)
        outline, corners = tilted(0.5 * end, -13.7, 9.2, 3.3, 3 * end, (0.3, 0.3, 1.0, 0.3))
        f = z + end * 2.48
        y.plate(f"beam_scrap{end}", [(x, h, f) for x, h in outline], n, 0.4, m["ochre"] if end > 0 else m["steel"], 0.15, cuts=3.3, warp=0.05, dents=[((1.5, -13.9, f), 2.0, -0.25)])
        y.bolts(f"beam_scrap_bolts{end}", [(x, h, f) for x, h in corners], n, iron, 0.36, 0.24)
        return
    low, high, f = -15.9, -11.75, z + end * 1.0
    y.wedge(f"beam_cover{end}", [(k * x, h, c) for k in SIDES for x, c, e in ((7.75, z - end * 0.1, 0.0), (7.75, z + end * 0.55, 0.0), (7.3, f, 0.5)) for h in (low + e, high - e)], m["steel"], 0.15, shade=(0.95, 1.05))
    if stage == "plates":
        y.bolts(f"beam_bolts_cover{end}", [(x, h, f) for x in (-6.3, -2.1, 2.1, 6.3) for h in (low + 1.15, high - 1.15)], n, iron, 0.36, 0.24)
    else:
        f += end * 0.46
        for k in SIDES:
            a, b = span(k, 0.15, 6.8)
            y.plate(f"beam_second{end}{k}", [(x, h, f) for x, h in cham(a, low + 0.95, b, high - 0.95, 0.35)], n, 0.5, m["skin"], 0.15, cuts=3.3, warp=0.04, shade=(0.95, 1.05))
            y.bolts(f"beam_second_bolts{end}{k}", [(k * x, h, f) for x in (1.0, 5.9) for h in (low + 1.65, high - 1.65)], n, iron, 0.36, 0.24)
