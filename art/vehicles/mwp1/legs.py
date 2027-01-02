"""The MWP1's legs (build.py): iron girders with plates bolted on. One mesh serves the left and the right leg, so each piece is the same on both
sides of its middle; each is stiff from joint to joint, its front +z, its upper joint at the origin and the lower one down its -y. The knee and the ankle
are forks: the shin's cheeks stand outside the thigh's eye, the foot's outside the shin's. Here are the stock legs, the reverse-joint ones with their
haunch and hock, and the quadruped ones' hoof, from the same parts; the quadruped thighs and shins are these, a little smaller; the spider's are
spider.py's.
"""
import math

from mathutils import Vector

from kits.yardkit import cham
from vehicles.mwp1 import guards
from vehicles.mwp1.drive import pushed
from vehicles.mwp1.form import ANKLE, QUAD_ANKLE, QUAD_SOLE_AHEAD, QUAD_SOLE_L, QUAD_SOLE_W, SHIN, SIDES, SOLE_AHEAD, SOLE_L, SOLE_W, THIGH, Yard, circle, weather

V = Vector


def arc(z, y, r, a0, a1, n):
    """n + 1 points (z, y) round (z, y) at r, from a0 to a1 degrees (0 ahead, 90 up)."""
    return [(z + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def made(build, seed, m, *stage):
    """The parts of what build makes, a leg's piece or a frame with that stage of the armour over it."""
    parts = []
    build(Yard(parts.append, seed), m, *stage)
    return parts


# --- the parts they share ---------------------------------------------------------------------------------------------------------------------

def apron(y, name, rows, mat, thick, way=1, **k):
    """A plate folded back along both its sides, over the front of a girder, or with way -1 over its back: rows [(height, half its width, how far out its
    face, how far its sides reach back from that: more than the fold's 0.75)]."""
    lines = [[(x, h, way * c) for x, c in ((-w, z - back), (-w, z - 0.75), (0.9 - w, z), (w - 0.9, z), (w, z - 0.75), (w, z - back))] for h, w, z, back in rows]
    mid = rows[len(rows) // 2]
    return y.bent(name, lines, mat, thick, (0, mid[0], way * (mid[2] - 30)), **{"bevel": 0.17, **k})


def on(rows, h, i=2):
    """What the rows [(height, ...)] of a bent plate have at their place i at the height h."""
    return next(a[i] + (b[i] - a[i]) * (h - a[0]) / (b[0] - a[0]) for a, b in zip(rows, rows[1:]) if min(a[0], b[0]) <= h <= max(a[0], b[0]))


def bearing(y, m, name, x, h, r, n, deep=0.75):
    """A bearing's cap with its bolts on both outer sides of a joint, x out from the middle at the height h."""
    for s in SIDES:
        y.turned(f"{name}{s}", (s * x, h, 0), (s, 0, 0), [(0, r), (deep * 0.55, r), (deep * 0.8, r - 0.25), (deep, r * 0.45)], m["steel"], 16)
        y.heads(f"{name}_bolts{s}", (s * (x + deep * 0.72), h, 0), (s, 0, 0), r - 0.62, n, m["iron"], 0.29, 0.22)


def ram(y, m, name, top, bottom, r, share, pin=1.55):
    """A ram between two eyes: its barrel from the upper one over that share of the way, then the bright rod; its pins reach so far either side."""
    a, b = V(top), V(bottom)
    d, w = (b - a).length, tuple((b - a).normalized())
    y.turned(f"{name}_barrel", top, w, [(0.3, r * 0.6), (0.7, r), (d * share - 1.0, r), (d * share - 0.9, r + 0.16), (d * share, r + 0.16), (d * share + 0.15, r * 0.6)], m["steel"], 12)
    y.turned(f"{name}_rod", top, w, [(d * share, r * 0.52), (d - 0.2, r * 0.52)], m["bare"], 10)
    for e, (at, size) in enumerate(((a, r * 0.85), (b, r * 0.78))):
        y.turned(f"{name}_eye{e}", tuple(at - V((0.72, 0, 0))), (1, 0, 0), [(0, size), (1.44, size)], m["iron"], 10)
        y.turned(f"{name}_pin{e}", tuple(at - V((pin, 0, 0))), (1, 0, 0), [(0, 0.36), (2 * pin, 0.36)], m["bare"], 8)


def girder(y, m, k, cheek, head, flanges, plates, bolts, straps, top, stage, root=3.4, **push):
    """A thigh's girder down to the knee's eye at the height k: an I-beam, over either side of its head a cheek of one outline [(z, y)], a flange before and
    one behind from their heights down, over its front two folded plates (aprons, the upper lapped over the lower; darker than the knees' of the same
    steel, since they lie in the full sun) with bolts at those heights. In its channels lie the rams that unbend the knee (drive.pushed: head, straps
    and push are its), behind it the one that bends it, from its bracket at the height top to two ears on the knee's drum. stage: the armour over all that
    (guards.py), whose guard over that ram begins root behind the middle, on the head."""
    iron = m["iron"]
    for s in SIDES:
        y.wall(f"cheek{s}", "+x" if s > 0 else "-x", s * 1.85, cheek, 0.55, iron, 0.12)
        y.wall(f"knee_eye{s}", "+x" if s > 0 else "-x", s * 1.85, circle(3.0, 16, 0.5, (0, k)), 0.55, iron, 0.1)
        z, h = s * 2.95, flanges[s < 0]
        y.plate(f"flange{s}", [(-2.55, h, z), (2.55, h, z), (2.55, k + 2.3, z * 0.93), (-2.55, k + 2.3, z * 0.93)], (0, 0, s), 0.5, iron, 0.1)
    y.turned("knee_hub", (-2.92, k, 0), (1, 0, 0), [(0, 2.65), (5.84, 2.65)], m["bare"], 14)
    for name, rows, thick in (("plate_low", plates[1], 0.6), ("plate_high", plates[0], 0.65)):
        apron(y, name, rows, m["steel"], thick, shade=(0.6, 0.73))
    y.bolts("plate_bolts", [(x, h, on(rows, h)) for rows, hs in zip(plates, bolts) for h in hs for x in (-1.75, 1.75)], (0, 0, 1), iron, 0.4, 0.28)
    y.wall("core", "+x", -0.3, [(-2.6, max(flanges) + 1.0), (2.6, max(flanges) + 1.0), (2.45, k + 1.5), (-2.45, k + 1.5)], 0.6, iron, 0)
    pushed(y, m, k, head, straps, guards.shut(stage), **push)
    if stage != "heavy":
        ram(y, m, "ram", (0, top, -3.6), (0, k + 0.5, -3.4), 1.05, 0.5)
    for s in SIDES if stage != "heavy" else ():
        y.wall(f"ram_bracket{s}", "+x", s * 1.05 - 0.22, [(-2.3, top - 1.9), (-2.3, top + 1.9), (-3.9, top + 0.75), (-4.4, top), (-3.9, top - 0.75)], 0.44, iron, 0)
        y.wall(f"ear{s}", "+x", s * 1.0 - 0.22, [(-1.8, k + 2.0), (-3.5, k + 1.3), (-4.05, k + 0.5), (-3.5, k - 0.3), (-1.8, k - 1.2)], 0.44, iron, 0)
    if stage:
        guards.thigh(y, m, k, head, plates, top, root, stage)


def bark(y, m, name, s, rows, spots, thick=0.62):
    """One of the pale plates over a shin's side s, bent after its girder: rows [(height, how far out, its back and front edge)], bolts at spots [(height,
    along)]."""
    y.bent(name, [[(s * x, h, z0 + (z1 - z0) * i / 3) for i in range(4)] for h, x, z0, z1 in rows], m["bone"], thick, (0, rows[len(rows) // 2][0], 0), bevel=0.2)
    if spots:
        y.bolts(f"{name}_bolts", [(s * on(rows, h, 1), h, z) for h, z in spots], (s, 0, 0), m["iron"], 0.4, 0.2)


def fork(y, m, web, rows, spots, stage=None):
    """A shin's two webs of one outline [(z, y)], the knee's fork at their top with its bearings, and a heavy plate bent over each (bark), whose bolts are
    the second plate's in the heaviest stage of the armour."""
    for s in SIDES:
        y.wall(f"web{s}", "+x" if s > 0 else "-x", s * 2.95, web, 0.55, m["iron"], 0.05)
        bark(y, m, f"calf{s}", s, rows, spots if stage != "heavy" else ())
    bearing(y, m, "knee_cap", 3.48, 0, 2.55, 6)


def knee_plate(y, m, way):
    """The thick plate folded over the knee, before it or (way -1) behind, and its four bolts."""
    rows = [(3.3, 3.3, 3.2, 1.5), (1.0, 3.6, 4.5, 1.9), (-1.6, 3.6, 4.75, 2.45), (-4.7, 3.4, 4.45, 1.7)]
    apron(y, "knee_plate", rows, m["steel"], 0.7, way)
    y.bolts("knee_bolts", [(s * 2.0, h, way * on(rows, h)) for s in SIDES for h in (0.9, -2.9)], (0, 0, way), m["iron"], 0.42, 0.3)


def held(y, m, top, bottom, web, calf, stage=None):
    """The ram down a shin's open back that holds the ankle: from a bar across the webs (of that outline, as fork has it) at top (y, z) to two brackets on
    the strut at bottom; with the armour's stage over it, and over the plates on its sides (calf, bark's rows) in the heaviest."""
    (h0, z0), (h1, z1) = top, bottom
    if stage != "heavy":
        ram(y, m, "ram", (0, h0, z0), (0, h1, z1), 1.0, 0.55)
        y.turned("ram_beam", (-3.05, h0, z0), (1, 0, 0), [(0, 0.42), (6.1, 0.42)], m["iron"], 10)
    for s in SIDES:
        y.wall(f"ram_bracket{s}", "+x", s * 1.1 - 0.25, [(-1.2, h1 + 2.5), (z1 + 0.3, h1 + 1.5), (z1 - 0.65, h1 + 0.7), (z1 - 0.65, h1), (z1 + 0.5, h1 - 0.6), (-1.2, h1 - 3.3)], 0.5, m["iron"], 0)
    if guards.shut(stage):
        second = guards.doubled(calf, 1.7)
        h = second[0][0] - 1.0, second[-1][0] + 1.0
        guards.shin(y, m, top, bottom, web, stage, [("calf_second", second, [(c, on(second, c, i) + d) for c in h for i, d in ((2, 0.9), (3, -0.9))])])


def strut(y, m, top=-3.8):
    """The closed back of a shin from the height top down, and the strut out of its foot with the ankle's eye; a block beside it fills the fork down to
    the foot's cheeks, which turn under it."""
    iron, a = m["iron"], -SHIN
    y.plate("back", [(-3.0, top, -2.3), (3.0, top, -2.3), (3.0, -21.6, -2.0), (-3.0, -21.6, -2.0)], (0, 0, -1), 0.3, iron, 0)
    y.wedge("strut", [(s * 2.08, h, z) for s in SIDES for h, z in ((-19.0, -2.0), (-19.0, 2.1), (a + 1.2, -1.75), (a + 1.2, 1.75))], iron, 0.16)
    below = [(0.7, a + 2.16), (1.35, a + 2.7), (1.75, a + 3.3), (1.75, -20.4)]       # round over the cheeks, that no corner meets them when the foot hangs
    y.wall("strut_block", "+x", -3.05, [(-z, h) for z, h in below[::-1]] + below, 6.1, iron, 0.1)
    y.turned("ankle_eye", (-2.13, a, 0), (1, 0, 0), [(0, 2.05), (0.2, 2.25), (4.06, 2.25), (4.26, 2.05)], m["steel"], 18)


# --- the thighs and the shins ------------------------------------------------------------------------------------------------------------------

FRONT = [(-1.7, 3.2, 3.5, 2.0), (-6.6, 3.45, 4.05, 2.4), (-12.5, 3.65, 4.55, 2.5)], [(-11.5, 3.3, 3.9, 1.7), (-16.0, 3.3, 3.75, 1.7), (3.5 - THIGH, 3.0, 3.3, 1.5)]
HAUNCH = [(-1.6, 3.2, 3.0, 1.6), (-5.2, 3.5, 4.2, 2.1), (-9.2, 3.75, 5.45, 3.0), (-13.2, 3.6, 4.85, 2.6)], [(-12.1, 3.35, 4.4, 2.1), (-16.5, 3.3, 4.0, 1.9), (3.5 - THIGH, 3.05, 3.4, 1.6)]


def thigh(y, m, stage=None, plates=FRONT, bolts=((-3.1, -11.2), (-14.0, -19.2))):
    """The thigh, from its hip to its knee THIGH under it, with the hip's hub and its bearings."""
    cheek = arc(0, 0, 3.35, -25, 205, 9) + [(-2.85, -4.6), (-2.85, -6.9), (-2.25, -6.9), (-1.6, -5.35), (1.9, -5.35), (2.4, -6.9), (2.85, -6.9), (2.85, -4.6)]
    girder(y, m, -THIGH, cheek, -6.3, (-3.6, -3.6), plates, bolts, (-8.9, -13.1), -4.3, stage)
    y.turned("hip_hub", (-1.95, 0, 0), (1, 0, 0), [(0, 2.9), (3.9, 2.9)], m["steel"], 18)
    bearing(y, m, "hip_cap", 2.38, 0, 2.75, 6)


def thigh_reverse(y, m, stage=None):
    """The reverse-joint thigh, made with its back where the stock one's front is and turned round after (build.py): the same girder, its ram so
    ahead of it, inside the knee's bend, and the plates a deep haunch."""
    thigh(y, m, stage, HAUNCH, ((-3.0, -11.9), (-14.6, -19.3)))


def shin(y, m, stage=None):
    """The shin, from its knee to its ankle SHIN under it: the fork with its plates, a folded one down the front and a cap before the joint; its back is
    open on the ram that holds the ankle, until the armour covers that."""
    web = arc(0, 0, 3.05, -25, 205, 8) + [(-3.5, -4.5), (-4.55, -5.6), (-5.0, -6.6), (-5.4, -8.2), (-5.5, -11.5), (-4.4, -18.8), (-2.3, -22.6), (2.1, -22.6), (2.8, -18.0), (3.2, -10.0), (3.1, -4.6)]
    calf = [(-4.3, 3.8, -3.3, 2.9), (-7.4, 3.95, -4.85, 3.5), (-11.0, 4.2, -6.3, 3.6), (-14.6, 4.0, -5.8, 3.35), (-18.4, 3.75, -4.8, 2.9), (-21.4, 3.65, -2.6, 1.9)]
    fork(y, m, web, calf, [(-5.6, -2.9), (-5.6, 2.3), (-11.0, -5.1), (-11.0, 2.7), (-18.0, -3.8), (-18.0, 2.2)], stage)
    plate = [(-3.6, 3.3, 3.75, 1.2), (-7.5, 3.35, 4.3, 1.3), (-11.5, 3.35, 4.45, 1.3), (-16.0, 3.1, 4.0, 1.3), (-21.0, 2.7, 3.2, 1.2)]
    apron(y, "shin_plate", plate, m["bone"], 0.65)
    if stage == "heavy":
        guards.end(y, m, "shin_plate_end", plate[-1], 1.6)
    y.bolts("shin_bolts", [(x, h, on(plate, h)) for h in (-6.0, -13.0, -19.2) for x in (-1.7, 1.7)], (0, 0, 1), m["iron"], 0.4, 0.28)
    knee_plate(y, m, 1)
    held(y, m, (-8.1, -4.7), (-20.3, -6.2), web, calf, stage)
    strut(y, m, -5.8)       # over that the thigh's ram comes in when the knee folds


def shin_reverse(y, m, stage=None):
    """The reverse-joint shin: the fork's plates bulge ahead, a darker one down the front begins where the thigh's ram no longer reaches when the knee
    folds; behind the knee the cap with the spur of the hock, which the walker rests on when it sits down, and under it the ram that holds the ankle."""
    iron = m["iron"]
    web = arc(0, 0, 3.05, -25, 205, 8) + [(-3.35, -4.6), (-4.7, -5.75), (-4.82, -6.85), (-3.65, -8.8), (-3.1, -17.5), (-2.0, -22.6), (2.1, -22.6), (3.1, -17.0), (3.8, -9.8), (3.1, -5.0)]
    calf = [(-4.5, 3.75, -3.5, 3.0), (-7.4, 3.95, -3.9, 4.0), (-10.4, 4.05, -4.0, 4.25), (-14.4, 3.9, -3.5, 3.95), (-18.4, 3.72, -2.85, 3.4), (-21.5, 3.63, -2.1, 2.3)]
    fork(y, m, web, calf, [(-5.9, -3.0), (-5.9, 2.6), (-11.4, -3.2), (-11.4, 3.3), (-18.2, -2.1), (-18.2, 2.6)], stage)
    plate = [(-7.1, 3.0, 4.35, 1.2), (-10.4, 3.35, 5.2, 1.6), (-14.6, 3.2, 4.85, 1.5), (-19.4, 2.75, 4.05, 1.3)]
    apron(y, "shin_plate", plate, m["steel"], 0.65)
    if stage == "heavy":
        guards.end(y, m, "shin_plate_end", plate[-1], 1.6)
    y.bolts("shin_bolts", [(x, h, on(plate, h)) for h in (-8.5, -17.9) for x in (-1.6, 1.6)], (0, 0, 1), iron, 0.4, 0.28)
    knee_plate(y, m, -1)
    y.wedge("spur", [(s * x, h, z) for s in SIDES for x, h, z in ((1.25, 2.2, -3.7), (1.25, -2.5, -4.6), (1.05, -2.3, -5.1), (0.75, 4.0, -6.2), (0.75, 3.0, -6.25), (0.9, 3.7, -5.1))], iron, 0.16)
    y.wedge("spur_shoe", [(s * x, h, z) for s in SIDES for x, h, z in ((0.95, 4.1, -5.65), (0.95, 2.1, -5.9), (0.85, 4.2, -6.4), (0.85, 2.85, -6.5))], m["bare"], 0.12)
    held(y, m, (-6.3, -4.2), (-18.3, -3.9), web, calf, stage)
    strut(y, m)


# --- the feet ----------------------------------------------------------------------------------------------------------------------------------

def sole(y, m, top, x, cheek, plate, ribs, bars):
    """What a foot with toes stands on: the ankle's fork (its cheeks x out, of one outline) with its bearings and a rib before and behind it, on a thick
    plate [(x, z)], bars under that for a hold on sand and rock."""
    iron, half = m["iron"], max(a for a, _ in plate) - 0.1
    for s in SIDES:
        y.wall(f"fork{s}", "+x" if s > 0 else "-x", s * x, cheek, 0.75, m["steel"], 0.12)
    bearing(y, m, "ankle_cap", x + 0.73, 0, max(b for _, b in cheek) - 0.35, 4, 0.55)
    y.plate("sole", [(a, top, b) for a, b in plate], (0, 1, 0), 1.0, iron, 0.18)
    for z, way in ((ribs, 1), (-ribs, -1)):
        y.wedge(f"rib{way}", [(a, h, c) for a in (-0.45, 0.45) for h, c in ((-0.9, z), (top - 0.1, z), (top - 0.1, z + way * 2.6))], iron, 0.08)
    y.block("fork_block", (-x - 0.05, top - 0.1, 0.15 - ribs), (x + 0.05, -1.5, ribs - 0.15), iron, 0)
    for z in bars:
        y.block(f"sole_bar{z}", (-half, top - 1.7, z - 0.35), (half, top - 0.9, z + 0.35), iron, 0)


def both(s, *corners):
    """The points of a toe on the side s: (from, to across, height, along) each."""
    return [(s * x, h, z) for x0, x1, h, z in corners for x in (x0, x1)]


def foot(y, m):
    """The foot under its ankle: before its sole two long toes on a pin each, shod and tipped with iron, behind it a spur. All within the sole (SOLE_W by
    SOLE_L, its middle SOLE_AHEAD ahead, ANKLE under the ankle)."""
    iron, bone, b = m["iron"], m["bone"], -ANKLE
    ahead, behind, half = SOLE_AHEAD + SOLE_L / 2, SOLE_AHEAD - SOLE_L / 2, SOLE_W / 2
    top = b + 1.7
    sole(y, m, top, 2.15, [(4.3, top - 0.2), (3.1, -0.9)] + arc(0, 0, 2.1, 0, 180, 7) + [(-2.9, -0.9), (-3.7, top - 0.2)], cham(-4.0, -4.6, 4.0, 5.6, (1.2, 1.2, 0.5, 0.5)), 2.0, (-3.4, -0.6, 2.2, 4.8))
    y.bolts("sole_bolts", [(s * 3.5, top, z) for s in SIDES for z in (4.9, -2.9)], (0, 1, 0), m["steel"], 0.38, 0.28)
    for s in SIDES:
        y.turned(f"toe_pin{s}", (s * 0.35, top - 0.55, 6.1), (s, 0, 0), [(0, 0.7), (3.9, 0.7)], m["steel"], 10)
        y.wedge(f"toe_shoe{s}", both(s, (0.7, 3.95, b + 0.3, 6.5), (0.7, 3.95, b + 0.7, 6.5), (2.1, 5.4, b + 0.3, ahead - 0.6), (2.1, 5.4, b + 0.6, ahead - 0.6)), iron, 0.08)
        y.wedge(f"toe{s}", both(s, (0.72, 3.9, b + 0.62, 6.7), (0.95, 3.7, b + 2.1, 6.9), (1.95, 5.2, b + 0.6, ahead - 1.5), (2.1, 5.0, b + 1.55, ahead - 1.7)), bone, 0.2)
        y.wedge(f"toe_tip{s}", both(s, (1.95, 5.3, b + 0.22, ahead - 1.6), (2.05, 5.1, b + 1.35, ahead - 1.6), (2.25, half, b + 0.22, ahead - 0.1), (2.45, half - 0.3, b + 0.9, ahead)), iron, 0.14)
        y.rivets(f"toe_bolts{s}", [((s * x, b + 2.1 - 0.13 * (z - 6.9), z), (0, 1, 0.13)) for x, z in ((1.75, 7.9), (3.15, 7.9), (2.75, 10.0), (4.1, 10.0))], iron, 0.33, 0.1, sides=6)
        for i, z in enumerate((7.6, 9.5, 11.4)):
            c = 2.3 + 1.5 * (z - 6.0) / 7.0
            y.block(f"toe_bar{s}{i}", (min(s * (c - 1.8), s * (c + 1.75)), b, z - 0.4), (max(s * (c - 1.8), s * (c + 1.75)), b + 0.45, z + 0.4), iron, 0)
    y.wedge("spur", [(s * x, h, z) for s in SIDES for x, h, z in ((2.3, b + 0.3, -4.2), (2.1, b + 1.95, -4.2), (1.5, b + 0.3, behind + 1.0), (1.2, b + 1.3, behind + 1.0))], bone, 0.16)
    y.wedge("spur_tip", [(s * x, h, z) for s in SIDES for x, h, z in ((1.7, b, behind + 1.5), (1.45, b + 1.4, behind + 1.5), (1.3, b, behind), (1.0, b + 0.8, behind))], iron, 0.12)


def hoof(y, m):
    """A quadruped leg's foot under its ankle: a short sole, before it two blunt toes close together as a hoof's, each on an iron, behind it a heel. All
    within the sole (QUAD_SOLE_W by QUAD_SOLE_L, its middle QUAD_SOLE_AHEAD ahead, QUAD_ANKLE under the ankle)."""
    iron, bone, b = m["iron"], m["bone"], -QUAD_ANKLE
    ahead, behind, half = QUAD_SOLE_AHEAD + QUAD_SOLE_L / 2, QUAD_SOLE_AHEAD - QUAD_SOLE_L / 2, QUAD_SOLE_W / 2
    top = b + 1.7
    sole(y, m, top, 1.98, [(3.5, top - 0.2), (2.8, -0.9)] + arc(0, 0, 2.0, 0, 180, 7) + [(-2.5, -0.9), (-3.0, top - 0.2)], cham(-3.7, -3.3, 3.7, 4.0, (0.9, 0.9, 0.4, 0.4)), 1.7, (-2.2, 0.4, 2.9))
    for s in SIDES:
        y.turned(f"toe_pin{s}", (s * 0.3, top - 0.45, 4.15), (s, 0, 0), [(0, 0.75), (3.3, 0.75)], m["steel"], 10)
        y.wedge(f"toe{s}", both(s, (0.4, 3.6, b + 0.5, 4.3), (0.55, 3.45, b + 2.05, 4.4), (0.55, 3.35, b + 1.7, 5.7), (0.5, 4.1, b + 0.5, 6.4), (0.9, 3.7, b + 0.5, ahead - 0.3), (1.1, 3.4, b + 1.3, ahead - 0.65)), bone, 0.22)
        y.wedge(f"toe_iron{s}", both(s, (0.3, 3.7, b, 4.4), (0.3, 3.7, b + 0.62, 4.4), (0.35, half - 0.2, b, 6.5), (0.35, half - 0.25, b + 0.62, 6.5), (0.8, 3.9, b, ahead), (0.85, 3.85, b + 0.62, ahead - 0.05)), iron, 0.1)
        y.rivets(f"toe_bolts{s}", [((s * x, b + 1.8, 5.3), (0, 1, 0.25)) for x in (1.3, 2.9)], iron, 0.33, 0.12, sides=6)
    y.wedge("heel", [(s * x, h, z) for s in SIDES for x, h, z in ((2.2, b + 0.5, -2.9), (2.0, b + 2.0, -2.9), (1.7, b + 0.5, behind + 0.1), (1.35, b + 1.35, behind + 0.25))], bone, 0.18)
    y.wedge("heel_iron", [(s * x, h, z) for s in SIDES for x, h, z in ((2.3, b, -2.8), (2.3, b + 0.6, -2.8), (1.8, b, behind), (1.75, b + 0.6, behind + 0.03))], iron, 0.1)


def leg_dirt(name):
    """The dirt on a leg's piece: dust on the thigh and on the frame it hangs on, mud up to the shin's middle and all over the foot."""
    return {"thigh": weather(-30.0, -6.0, 0.8, seed=3.0), "shin": weather(-30.0, -8.0, 0.82, mud=(-25.0, -12.0, 0.75), seed=4.0),
            "foot": weather(-5.0, 2.0, 0.84, mud=(-3.9, -1.0, 0.6), seed=5.0), "frame": weather(-9.0, 5.0, 0.8, seed=6.0)}[name]
