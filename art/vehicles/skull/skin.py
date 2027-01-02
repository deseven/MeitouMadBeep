"""The Skull's body as its smith put it together: hoops and stringers, the sheets on them, the irons round its openings and what is riveted on top
(build.py makes the rest; the measures are in form.py, how sheets and irons are laid in sheet.py)."""
import math

import numpy as np
from mathutils import Vector

from common.blendkit import box, hull
from common.formkit import bar, pipe, revolve
from vehicles.skull.form import (COLLAR, CORE, DOOR, DRUM_A, DRUM_B, EYES, FILLER, FLOOR, FRONT, HATCH, MOUTH_Y, NOSE, NOSTRIL, REAR, ROTOR_HUB, SOCKET, TEMPLE, WALL,
                                 along, angle_for, doorway, hatchway, loop, mirrored, on)
from vehicles.skull.sheet import Sheets, Turned, band, rivets, rod, smooth

ENDS = -28.8, 31.3                              # where the skin ends, behind and ahead
# The brow, from its left end to its right one: its edge over the openings, the one it is bolted along.
BROW = [(4, 26.6), (9, 27.1), (15, 26.3), (25, 25.7), (39, 25.4), (52, 25.7), (60, 26.3), (66, 26.7), (71, 26.0), (78, 25.0), (90, 24.6), (102, 25.0), (109, 26.0), (114, 26.7), (120, 26.3),
        (128, 25.7), (142, 25.4), (156, 25.8), (166, 26.5), (171, 27.0), (176, 26.5)]
BACK = [(3, 23.0), (30, 22.6), (50, 22.5), (60, 21.6), (92, 21.3), (120, 21.5), (131, 22.5), (150, 22.6), (177, 22.9)]
SKIN = Sheets(CORE)                             # for places on it only
LEFT, RIGHT = loop(SOCKET), mirrored(loop(SOCKET))
MIDDLE = loop(NOSTRIL)
SIDES = loop(TEMPLE), mirrored(loop(TEMPLE))


def skin(m):
    """The sheets, each on top of those before it: the rear ones first, the lower ones first."""
    k = Sheets(CORE, [LEFT, RIGHT, MIDDLE, *SIDES, hatchway()] + [doorway(s, FLOOR - 0.3) for s in (1, -1)])
    r, f = ENDS
    lay = k.lay
    back = dict(inside=m["inner"])      # of those whose backs one sees from the cabin
    rear = dict(back, within=WALL)
    below = dict(step=3.4)
    # The neck.
    lay("neck_belly", [(-150, r), (-32, r), (-29, -20.0), (-153, -19.0)], m["taupe"], seed=1, shade=0.92, **below)
    lay("neck_left", [(-46, r), (97, r), (91, -19.8), (-43, -19.0)], m["skin"], seed=2, shade=0.95, turn=90)
    lay("neck_right", [(84, r), (224, r), (220, -19.2), (88, -20.4)], m["blue"], seed=3, shade=0.95)
    # Behind the cabin.
    lay("belly_rear", [(-142, -21.6), (-40, -20.6), (-42, -6.2), (-138, -5.6)], m["skin"], seed=4, shade=0.9, **below)
    lay("flank_left", [(-48, -22.2), (24, -21.4), (22, -4.4), (-50, -4.0)], m["skin"], seed=5, shade=1.0, **rear)
    lay("flank_right_low", [(183, -22.3), (230, -22.9), (231, -4.2), (185, -4.4)], m["taupe"], seed=6, shade=0.92, **rear)
    lay("flank_right_high", [(158, -22.4), (192, -22.6), (193, -4.4), (159, -4.2)], m["skin"], seed=7, shade=1.04, turn=90, **rear)
    lay("shoulder_left", [(16, -22.0), (68, -22.6), (66, -6.4), (17, -3.4)], m["blue"], seed=8, shade=1.05, **rear)
    lay("shoulder_right", [(113, -22.2), (165, -22.6), (163, -3.2), (112, -6.0)], m["skin"], seed=9, shade=0.95, **rear)
    lay("saddle", [(57, -16.4), (122, -16.0), (120, -6.0), (60, -6.6)], m["skin"], seed=10, shade=0.95, turn=90, **rear)
    # The cabin.
    lay("belly", [(-136, -7.4), (-42, -7.2), (-41, 13.9), (-138, 13.9)], m["skin"], seed=11, shade=0.88, **below)
    lay("jamb_left", [(-50, 7.6), (36, 7.4), (37, 13.9), (-49, 13.9)], m["skin"], seed=12, shade=0.96, **back)
    lay("jamb_right", [(143, 7.2), (230, 7.7), (229, 13.9), (144, 13.9)], m["taupe"], seed=13, shade=0.95, **back)
    lay("roof_left", [(24, -7.4), (93, -7.6), (94, 13.9), (25, 13.9)], m["skin"], seed=14, shade=1.06, **back)
    lay("roof_right_rear", [(87, -7.2), (157, -7.5), (158, 3.4), (88, 2.6)], m["blue"], seed=15, shade=1.0, **back)
    lay("roof_right", [(86, 1.2), (157, 2.0), (156, 13.9), (87, 13.9)], m["skin"], seed=16, shade=1.04, turn=90, **back)
    # The head.
    lay("chin", [(-132, 12.4), (-48, 12.4), (-46, f), (-134, f)], m["taupe"], seed=17, shade=0.95, **below)
    lay("jaw_left", [(-59, 12.4), (-8, 12.4), (-8, f), (-61, f)], m["skin"], seed=18, shade=0.94, **back)
    lay("jaw_right_rear", [(188, 12.4), (239, 12.4), (240, 22.6), (188, 21.6)], m["skin"], seed=19, shade=0.96, **back)
    lay("jaw_right", [(190, 20.3), (240, 21.3), (243, f), (188, f)], m["blue"], seed=20, shade=0.95, **back)
    lay("temple_left", [(-17, 12.4), (62, 12.4), (60, 24.4), (-18, 23.4)], m["skin"], seed=21, shade=1.0, turn=90, **back)
    lay("cheek_left", [(-19, 22.0), (15, 22.4), (17, f), (-21, f)], m["ochre"], seed=22, shade=1.0, **back)
    lay("cheek_right", [(163, 12.4), (198, 12.4), (201, f), (162, f)], m["skin"], seed=23, shade=1.08, **back)
    lay("temple_right", [(119, 12.4), (170, 12.4), (171, 24.2), (120, 24.6)], m["blue"], seed=24, shade=1.0, **back)
    lay("forehead", [(54, 12.4), (105, 12.4), (103, 24.2), (56, 24.4)], m["skin"], seed=25, shade=0.96, **back)
    lay("forehead_right", [(100, 12.4), (127, 12.4), (126, 24.4), (99, 24.3)], m["skin"], seed=26, shade=1.08, turn=90, **back)
    lay("mask_left", [(4, 22.9), (94, 23.0), (92, f), (3, f)], m["skin"], seed=27, shade=1.3, **back)
    lay("mask_right", [(88, 22.8), (177, 23.1), (176, f), (86, f)], m["skin"], seed=28, shade=1.25, turn=90, **back)
    return k


def brow(k, m):
    """One plate thicker than the rest over the openings' irons, standing off at its edge: sun, rain and what falls from the rotor stay out of the
    crew's eyes."""
    k.lay("brow", BROW + BACK[::-1], m["brow"], thick=0.85, seed=29, shade=1.12, inside=m["brow"], round_=0.3, held=False, cut=False, waver=0.03, dent=0.05,
          stand=lambda a, z: 1.3 * smooth((z - 22.0) / 2.6))


# The irons round the openings: name, way, width, how deep they reach into the opening, over how many steps they are stiff.
IRONS = [("eye_left", LEFT, 0.8, 1.9, 2), ("eye_right", RIGHT, 0.8, 1.9, 2), ("nose", MIDDLE, 0.7, 1.7, 2), ("temple0", SIDES[0], 0.75, 1.5, 2), ("temple1", SIDES[1], 0.75, 1.5, 2),
         ("door-1", doorway(-1), 0.95, 1.5, 2), ("door1", doorway(1), 0.95, 1.5, 2), ("hatch", hatchway(), 0.8, 0.6, 1)]


def ground(m):
    """The body as what is bolted on it later lies on it: the sheets, the brow, the irons and hoops. Returns that and how many they are."""
    k = skin(m)
    sheets = range(len(k.sheets))
    brow(k, m)
    for _, way, width, _, _ in IRONS:
        k.pad(way, width, 0.43, sheets)
    for z, width, thick in (FRONT, REAR):
        for a in (-90, 90):
            k.pad([(a + e, z + f * width / 2) for e, f in ((0, -1), (182, -1), (182, 1), (0, 1))], 0.0, thick + 0.05, sheets)
    return k, len(k.sheets)


def frame(m, add):
    """What the sheets are riveted to where one sees it: hoops and stringers in the cabin and the head, the wall before the engine, the plate the
    mouth is bolted to."""
    for z, a0, a1 in ((-7.4, -44, 224), (10.7, -44, 224), (15.4, -44, 224), (23.4, -40, 220)):
        way = [(z, a0 + (a1 - a0) * k / 18) for k in range(19)]
        add(band(f"inner_hoop{z}", [[on(z + u, a, h) for z, a in way] for u, h in ((-0.48, 0.17), (-0.48, -0.78), (0.48, -0.78), (0.48, 0.17))], [-CORE.normal(z, a) for z, a in way], m["iron"]))
    for a, z0, z1 in ((61, -12, 24.2), (119, -12, 24.2), (3, 10.8, 30.8), (177, 10.8, 30.8), (3, -12, -5.7), (177, -12, -5.7)):
        add(CORE.stringer(f"stringer{a}{z0}", m["iron"], a, z0, z1, 0.8, 0.8, -0.65, 3.0, 0))
    # The walls' foot down to the floor, and ahead of the boards all that is below: the sheets there have no backs.
    for s in (-1, 1):
        for z0, z1, n in ((WALL, DOOR[0][0], 4), (DOOR[1][0], ENDS[1] - 0.3, 9)):
            zs = np.linspace(z0, z1, n)
            low = [angle_for(z, FLOOR - 0.7) if z < 26 else -90 for z in zs]
            rows = [[on(z, a + (-42 - a) * t if s > 0 else 180 - a - (-42 - a) * t, 0.12) for z, a in zip(zs, low)] for t in (0, 0.5, 1)]
            add(band(f"wall_foot{s}{z0}", rows, [-CORE.normal(z, -42 if s > 0 else 222) for z in zs], m["inner"]))
    add(hull("wall", [on(z, a, 0.5) for z in (WALL - 0.35, WALL) for a in range(0, 360, 12)], m["inner"], 0))
    add(hull("face_plate", [on(z, a, 0.2) for z in (30.75, 31.15) for a in range(0, 360, 12)], m["skin"], 0))
    add(hull("neck_plate", [on(z, a, 0.2) for z in (-28.6, -28.2) for a in range(0, 360, 12)], m["iron"], 0))


def body(m, add):
    """The frame, the skin and its irons. Returns the skin, for what is laid on it."""
    k = skin(m)
    for a, z in k.bare(ENDS[0] + 0.6, ENDS[1] - 0.6):
        print(f"  CHECK no sheet at angle {a:.0f}, z {z:.1f}")
    frame(m, add)
    nails = m["rivet"]

    def iron(*args, **kw):
        for ob in k.flat(*args, nails=nails, **kw):
            add(ob)
    for name, way, width, jamb, stiff in IRONS:
        iron(name, way, m["iron"], width, 0.4, jamb=jamb, closed="door" not in name, stiff=stiff, step=1.9 if "door" in name else 1.3)
    # Round the body. At both ends an angle iron over the sheets' edges.
    hoop = dict(hoop=True, stiff=4, head=0.32, spacing=3.4, step=2.0)
    iron("hoop_front", [(a, FRONT[0] - FRONT[1] / 2) for a in range(0, 360, 8)], m["iron"], *FRONT[1:], sink=0.9, **hoop)
    iron("hoop_rear", [(a, REAR[0] - REAR[1] / 2) for a in np.linspace(-228, 48, 36)], m["iron"], *REAR[1:], closed=False, sink=0.9, **hoop)
    iron("collar", [(a, ENDS[0] - 0.1) for a in range(0, 360, 9)], m["iron"], *COLLAR[1:], jamb=1.8, **hoop)
    iron("face", [(a, ENDS[1] + 0.1) for a in range(360, 0, -9)], m["iron"], 0.95, 0.4, jamb=0.9, **{**hoop, "head": 0.24})
    brow(k, m)
    spots = [(a, float(np.interp(a, *zip(*BACK))) + 0.8) for a in range(8, 175, 12)]
    add(rivets("brow_bolts", [(on(z, a, float(h)), CORE.normal(z, a)) for (a, z), h in zip(spots, k.top(spots))], m["rivet"], 0.4, 0.3, 6, 0.6))
    for ob in k.made(m["rivet"]):
        add(ob)
    sills(m, add)
    mouth(m, add)
    temples(m, add)
    hatch(m, add)
    drums(m, add, k)
    cone(m, add, k)
    return k


def sills(m, add):
    """An angle iron along the floor's edge in each way in."""
    for s in (-1, 1):
        for y0, y1, x0, x1 in ((FLOOR - 0.2, FLOOR + 0.02, 10.6, 12.35), (FLOOR - 1.3, FLOOR - 0.2, 12.0, 12.35)):
            add(box(f"sill{s}{y0}", (min(s * x0, s * x1), y0, DOOR[0][0]), (max(s * x0, s * x1), y1, DOOR[1][0]), m["iron"], 0.0))


def mouth(m, add):
    """The lamp's drum in the head's front, a turned ring bolted before it, the lamp behind four bars."""
    x, y = 0.0, MOUTH_Y
    add(revolve("mouth_drum", (x, y, 28.8), (0, 0, 1), [(0, 5.1), (2.6, 5.1)], m["iron"], 26))
    add(revolve("mouth_ring", (x, y, 0), (0, 0, 1), [(31.1, 4.35), (31.1, 6.75), (31.6, 6.75), (31.65, 5.75), (33.7, 5.75), (34.1, 5.55), (34.1, 4.65), (33.7, 4.35), (31.1, 4.35)], m["iron"], 26, caps=False))
    add(rivets("mouth_bolts", [((x + 6.25 * math.cos(a), y + 6.25 * math.sin(a), 31.6), (0, 0, 1)) for a in (math.tau * (k + 0.5) / 8 for k in range(8))], m["rivet"], 0.36, 0.3, 6, 0.6))
    add(revolve("lamp_dish", (x, y, 30.6), (0, 0, 1), [(0.4, 1.0), (0.8, 2.3), (1.6, 3.05), (2.1, 3.05)], m["steel"], 18, caps=False))
    add(revolve("lamp_ring", (x, y, 32.3), (0, 0, 1), [(0, 3.05), (0, 3.3), (0.55, 3.3), (0.55, 2.62), (0.2, 2.55)], m["steel"], 18, caps=False))
    add(revolve("lamp_glass", (x, y, 32.5), (0, 0, 1), [(0, 2.6), (0.14, 2.25)], m["glass"], 18))
    for k in (-2.7, -0.9, 0.9, 2.7):
        h = math.sqrt(4.75 ** 2 - k * k)
        add(box(f"mouth_bar{k}", (x + k - 0.4, y - h, 33.0), (x + k + 0.4, y + h, 33.7), m["iron"], 0.0))
    # The sockets' bars.
    for i, (a, half, z0, z1) in enumerate(EYES):
        s = 1 if a < 90 else -1
        for k, t in enumerate((0.33, 0.70)):
            z = z0 + (z1 - z0) * t
            add(pipe(f"eye_bar{i}{k}", [on(z, a + s * half * e, h) for e, h in ((-1.05, -0.6), (-0.55, 0.35), (0, 0.6), (0.55, 0.35), (1.05, -0.6))], 0.42, m["iron"], bend=1.5, sides=7, steps=1))
    a, half, z0, z1 = NOSE
    for k, e in enumerate((-0.33, 0.33)):
        add(pipe(f"nose_bar{k}", [on(z0 - 0.4, a + half * e, -0.6), on((z0 + z1) / 2, a + half * e * 1.3, 0.3), on(z1 + 0.5, a + half * e * 1.6, -0.6)], 0.38, m["iron"], bend=1.5, sides=7, steps=1))
    # The tanks' filler on the left cheek.
    q, w = on(*FILLER, 0.9), tuple(CORE.normal(*FILLER))
    add(revolve("filler", q, w, [(0, 1.6), (0.35, 1.6), (0.4, 1.05), (0.75, 1.05), (0.8, 1.3), (1.25, 1.3), (1.35, 1.1)], m["iron"], 12))
    add(bar("filler_grip", tuple(q[k] + w[k] * 1.5 - (0.95 if k == 2 else 0) for k in range(3)), tuple(q[k] + w[k] * 1.5 + (0.95 if k == 2 else 0) for k in range(3)), 0.45, 0.5, m["steel"]))


def temples(m, add):
    """The shutters in the temples, set back in their irons, each with a slit the pilot looks out to the side through."""
    for i in range(2):
        def side(a):
            return a if i == 0 else 180 - a
        slit = [(side(a), z) for a, z in ((29.5, 17.9), (29.5, 20.6), (31, 20.9), (34, 20.9), (35.5, 20.6), (35.5, 17.9), (34, 17.6), (31, 17.6))]
        k = Sheets(CORE, [slit], low=-1.35, thick=0.35, step=2.8)
        k.lay(f"shutter{i}", [(side(a), z) for a, z in ((7, 16.2), (58, 16.2), (58, 22.1), (7, 22.1))], m["taupe" if i else "blue"], inside=m["inner"], seed=40 + i, held=False, round_=1.2, shade=0.8)
        for ob in k.made():
            add(ob)


def hatch(m, add):
    """The lid over the engine between the drums: two leaves on hinges with louvres in them, a bar across."""
    a, half, z0, z1 = HATCH
    for s in (-1, 1):
        a0, a1 = sorted((a + s * 0.8, a + s * (half - 1.2)))
        add(CORE.skin(f"leaf{s}", m["skin"], z0 + 0.3, z1 - 0.3, a0, a1, 0.4, 0.35, 2.5, 7.0))
        for k in range(6):
            z = z0 + 1.5 + k * 1.32
            pts = [on(zz, a + s * e, h) for e in (5.0, 12.0, half - 6.0) for zz, h in ((z + 0.95, 0.3), (z + 0.2, 1.0), (z - 0.05, 0.9), (z - 0.05, 0.3))]
            add(hull(f"louvre{s}{k}", pts, m["iron"], 0.0))
        for z in (z0 + 1.6, z1 - 1.6):
            p, q = on(z - 0.8, a + s * (half - 0.2), 1.35), on(z + 0.8, a + s * (half - 0.2), 1.35)
            add(rod(f"hinge{s}{z}", p, q, 0.4, m["steel"], 7))
    add(CORE.rib("latch", m["steel"], z1 - 1.05, 0.8, 0.45, 90 - half + 5, 90 + half - 5, 0.42, 8.0, 0))


def meets(surface, a, t0, t1):
    """How far along a turned surface at the angle a the skin is met (between t0, inside it, and t1)."""
    def out(t):
        """How far off the skin the surface is there."""
        p = Vector(surface.at(t, a))
        angle, z = SKIN.nearest([p], [(math.degrees(math.atan2(p.y - 1, p.x)) % 360, p.z)])[0]
        return (p - Vector(on(z, angle))).dot(CORE.normal(z, angle)) - 0.95
    ts = [t0 + (t1 - t0) * i / 20 for i in range(21)]
    lo = next((i for i in range(19, -1, -1) if out(ts[i]) < 0), None)
    if lo is None:
        return t0
    lo, hi = ts[lo], ts[lo + 1]
    for _ in range(7):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if out(mid) < 0 else (lo, mid)
    return lo


def drums(m, add, k):
    """The drums the exhausts leave through, two half shells each, a hoop at the mouth and an iron round the foot: what is hot stays away from
    sheets, hides and hands."""
    for s in (-1, 1):
        a_, b_ = (s * DRUM_A[0], *DRUM_A[1:]), (s * DRUM_B[0], *DRUM_B[1:])
        length = math.dist(a_, b_)
        w = tuple((q - p) / length for p, q in zip(a_, b_))
        surface = Turned(a_, w, [(-3.0, 4.75), (3.0, 4.7), (length, 4.25)])
        shells = Sheets(surface, low=0.0, thick=0.4, step=2.8)
        foot = {a: meets(surface, a, -3.0, 9.0) for a in range(-180, 541, 12)}
        end = 0.95 * length
        up = 90 if surface.at(5, 90)[1] > surface.at(5, 270)[1] else 270
        for i, mid in enumerate((up + 180, up)):
            mid -= 360 * (mid > 300)
            q = [a for a in range(mid - 96, mid + 97, 12)]
            shells.lay(f"drum{s}{i}", [(a, foot[12 * round(a / 12)] - 1.0 - 0.2 * i) for a in q] + [(a, end) for a in q[::-1]], m["skin" if i else "taupe"], seed=50 + i + s, turn=90 * i, inside=m["soot"], within=0.8 * length, low=0.07 * i)
        for ob in shells.made(m["rivet"]):
            add(ob)
        for ob in shells.flat(f"drum_mouth{s}", [(a, end - 1.05) for a in range(0, 360, 12)], m["iron"], 1.2, 0.45, nails=m["rivet"], stiff=8, step=3.0, hoop=True):
            add(ob)
        for ob in shells.flat(f"drum_foot{s}", [(a, foot[a] - 0.4) for a in range(0, 360, 12)], m["iron"], 0.9, 0.35, nails=None, stiff=4, step=3.0, hoop=True):
            add(ob)
        add(revolve(f"drum_plate{s}", along(a_, b_, 0.86), w, [(0, 4.3), (0.25, 4.3), (0.26, 0.1)], m["inner"], 18))
        add(revolve(f"pipe_end{s}", along(a_, b_, 0.80), w, [(0, 1.95), (3.4, 1.95), (3.45, 2.25), (4.1, 2.25)], m["iron"], 12, 0.4))
        add(revolve(f"pipe_soot{s}", along(a_, b_, 1.0), w, [(0, 1.7), (0.1, 0.1)], m["soot"], 10))


def cone(m, add, k):
    """What the mast stands in: gores riveted to a cone, an iron round its foot on the roof."""
    hx, _, hz = ROTOR_HUB
    surface = Turned((hx, 0, hz), (0, 1, 0), [(8.0, 9.7), (10.0, 8.9), (11.4, 7.5), (12.8, 6.1), (14.2, 5.0), (15.9, 4.2)])
    gores = Sheets(surface, low=0.0, thick=0.4, step=2.8)
    foot = {a: meets(surface, a, 8.2, 14.0) for a in range(-180, 541, 12)}
    for i, (a0, a1) in enumerate(((0, 84), (72, 156), (144, 228), (216, 300), (288, 372))):
        q = range(a0, a1 + 1, 12)
        gores.lay(f"gore{i}", [(a, foot[a] - 0.8) for a in q] + [(a, 15.8) for a in q[::-1]], m[("skin", "skin", "blue", "skin", "taupe")[i]], seed=60 + i)
    for ob in gores.made(m["rivet"]):
        add(ob)
    way = k.nearest([surface.at(foot[a], a) for a in range(0, 360, 12)], [(90 - 4 * surface.at(foot[a], a)[0], surface.at(foot[a], a)[2]) for a in range(0, 360, 12)])
    for ob in k.flat("cone_foot", way, m["iron"], 2.1, 0.4, nails=m["rivet"], stiff=4, shift=-1.0, jamb=-0.95):
        add(ob)
