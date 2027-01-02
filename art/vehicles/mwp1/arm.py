"""The MWP1's weapon arm (build.py), a small crane for two guns, of the same irons and plates as the walker's legs: a shoulder bolted up the
torso's flank with a barrel turning in it, the upper arm out of that, a round elbow, a fork turning under it and in the fork's trunnion the long box with
the guns, a plug in the port of one that is not there. All of it as it is on the left (out +x, y up, z ahead, each piece's origin where form.py
says); the right one is its mirror image.
"""
import math

from mathutils import Matrix, Vector

from kits.yardkit import cham
from vehicles.mwp1.form import ARM_ELBOW_HOUSING, ARM_GUNS, ARM_POD, ARM_SHOULDER, ARM_TRUNNION, SIDES, circle, weather
from vehicles.mwp1.legs import arc, ram

V = Vector
MIRROR = Matrix.Scale(-1, 4, (1, 0, 0))


def shoulder(y, m):
    """The shoulder: a thick plate bolted over the upper half of the joint's ring, two cheeks on it, between them the barrel the arm grows out of with a
    lever and the ram that sets the arm's angle; over it two heavy plates lapped and folded down outside and at their ends, an iron along their edge."""
    iron, steel, (hx, hy, hz) = m["iron"], m["steel"], ARM_SHOULDER
    y.wall("foot", "+x", 0.05, cham(-4.3, -0.15, 9.3, 11.0, (1.7, 2.2, 0.4, 0.4)), 0.9, steel, 0.17, warp=0.03, cuts=3.3)
    y.bolts("foot_bolts", [(0.95, 3.95, -1.3), (0.95, 3.95, 1.3), (0.95, 2.55, 3.3), (0.95, 1.6, 6.9)] + [(1.28, h, z) for h, z in ((2.3, -3.25), (4.9, -3.25), (2.9, 8.25), (5.5, 8.25))], (1, 0, 0), iron, 0.5, 0.34)
    for way, z in ((1, 8.85), (-1, -3.85)):
        side = [(0.9, 0.5), (6.3, 1.7), (8.7, 5.0), (8.6, 7.7), (7.0, 9.9), (0.9, 9.9)]
        y.wall(f"cheek{way}", "+z" if way > 0 else "-z", z, side, 1.0, iron, 0.2, cuts=4.4)
        y.iron(f"cheek_foot{way}", [(0.93, 0.9, z), (0.93, 9.8, z)], (1, 0, 0), (0, 0, -way), iron, w=1.2, t=0.35, bevel=0.06)
        y.turned(f"hub{way}", (hx, hy, z + way * 0.9), (0, 0, way), [(0, 2.15), (0.35, 2.15), (0.55, 1.92), (0.6, 1.1)], steel, 16)
        y.heads(f"hub_bolts{way}", (hx, hy, z + way * 1.42), (0, 0, way), 1.55, 6, iron, 0.27, 0.12)
    y.turned("barrel", (hx, hy, -3.9), (0, 0, 1), [(0, 3.35), (0.9, 3.35), (0.9, 2.85), (3.2, 2.85), (3.2, 3.35), (10.6, 3.35), (10.6, 2.85), (11.9, 2.85), (11.9, 3.35), (12.8, 3.35)], steel, 20)
    # What turns it: two lugs under the barrel and the ram down to the plate's foot.
    end, foot = V((5.9, 4.0, -2.0)), V((2.0, 1.5, -2.0))
    for k in (-1, 1):
        y.wall(f"lever{k}", "+z", end.z + k * 0.95 - 0.2, [(3.0, 5.6), (5.1, 3.6), (5.9, 3.2), (6.7, 3.6), (7.2, 6.4)], 0.4, iron, 0)
        y.wall(f"ram_lug{k}", "+z", end.z + k * 0.95 - 0.2, [(0.8, 0.4), (2.2, 0.75), (2.75, 1.5), (2.2, 2.3), (0.8, 3.0)], 0.4, iron, 0)
    w, d = (end - foot).normalized(), (end - foot).length
    y.turned("ram_barrel", tuple(foot), tuple(w), [(0.4, 0.5), (0.6, 0.85), (2.5, 0.85), (2.6, 0.95), (2.9, 0.95), (3.0, 0.5)], steel, 10)
    y.turned("ram_rod", tuple(foot), tuple(w), [(3.0, 0.45), (d, 0.45)], m["bare"], 8)
    for i, p in enumerate((foot, end)):
        y.turned(f"ram_pin{i}", tuple(p - V((0, 0, 1.3))), (0, 0, 1), [(0, 0.42), (2.6, 0.42)], m["bare"], 8)
    # The cover: each line out from the torso over the barrel and down outside it, lower at the ends.
    line = lambda z, up, out=0.0: [(-0.45 - out, up, z), (7.5 + out, up, z), (9.3 + out, up - 2.2, z)]
    y.bent("cover_fore", [line(1.9, 11.72, -0.3), line(8.3, 11.72, -0.3), line(10.2, 10.55, -0.3)], m["skin"], 0.7, (3, 0, 3), bevel=0.18)
    y.bent("cover_aft", [line(-5.2, 10.8), line(-3.3, 12.0), line(3.1, 12.0)], m["skin"], 0.75, (3, 0, 3), bevel=0.18)
    y.bolts("cover_bolts", [(x, 12.0, z) for x in (0.6, 3.6, 6.7) for z in (-2.5, 2.3)], (0, 1, 0), iron, 0.38, 0.22)
    y.beam("cover_edge", [(9.15, 9.85, -5.05), (9.15, 9.85, 10.05)], (0.5, 0.8), iron, 0.1)
    y.bolts("edge_bolts", [(9.4, 9.85, z) for z in (-3.8, 0.9, 5.6, 9.0)], (1, 0, 0), steel, 0.27, 0.12)


def upper_arm(y, m, length):
    """The upper arm from the shoulder's barrel (the origin, on its axis) down to the elbow, length under it: a girder of two webs and two flanges, a thick
    plate folded over either side of it, and before it the ram that holds the elbow upright. The same on both sides: the arms share it."""
    iron, top, foot = m["iron"], -2.4, 2.7 - length
    y.wedge("root", [(s * 2.4, h, k * 2.5) for s in SIDES for k in SIDES for h in (1.0, -3.9)], iron, 0.2)
    for s in SIDES:
        y.plate(f"flange{s}", [(-2.3, top, s * 2.75), (2.3, top, s * 2.75), (1.9, foot, s * 2.2), (-1.9, foot, s * 2.2)], (0, 0, s), 0.5, iron, 0.1)
        rows = [(top, 2.3, 3.0, 1.4), ((top + foot) / 2 - 0.4, 2.35, 3.0, 1.4), (foot + 0.5, 2.05, 2.5, 1.2)]
        lines = [[(s * x, h, z) for x, z in ((c - back, -w), (c - 0.6, -w), (c, 0.8 - w), (c, w - 0.8), (c - 0.6, w), (c - back, w))] for h, w, c, back in rows]
        y.bent(f"plate{s}", lines, m["skin"], 0.65, (0, (top + foot) / 2, 0), bevel=0.16)
        y.bolts(f"plate_bolts{s}", [(s * c, h, z) for h, c in ((-4.3, 2.98), (foot + 1.5, 2.6)) for z in (-1.1, 1.1)], (s, 0, 0), iron, 0.38, 0.26)
    y.wedge("heel", [(s * 1.7, h, k * 1.8) for s in SIDES for k in SIDES for h in (foot + 1.5, foot - 0.2)], iron, 0.3)
    a, b = (0, -4.6, 3.2), (0, foot + 1.1, 2.9)
    ram(y, m, "ram", a, b, 0.7, 0.56, 1.2)
    for s in SIDES:
        for _, h, z in (a, b):
            y.wall(f"ram_lug{s}{h}", "+x", s * 0.95 - 0.18, [(2.3, h - 1.1), (z + 0.1, h - 0.6), (z + 0.4, h), (z + 0.1, h + 0.6), (2.3, h + 1.1)], 0.36, iron, 0)


def elbow(y, m):
    """The elbow's round housing (the origin in it, its axis upright): a drum under a bolted lid, a band round it, and the bright race the fork turns on."""
    r, low, high = ARM_ELBOW_HOUSING
    y.turned("housing", (0, low + 0.9, 0), (0, 1, 0), [(0, r - 0.25), (1.3, r - 0.25), (1.3, r), (2.5, r), (2.5, r - 0.25), (4.4, r - 0.25), (5.2, r - 0.8), (5.2, 2.5), (high - low - 0.9, 2.3)], m["steel"], 20)
    y.turned("race", (0, low, 0), (0, 1, 0), [(0, r - 0.5), (0.1, r - 0.15), (0.8, r - 0.15), (0.95, r - 0.4)], m["bare"], 20)
    y.rivets("band_bolts", [((r * math.sin(a), low + 2.8, r * math.cos(a)), (math.sin(a), 0, math.cos(a))) for a in (math.tau * (i + 0.5) / 10 for i in range(10))], m["iron"], 0.3, 0.14, sides=6)
    y.heads("lid_bolts", (0, low + 6.1, 0), (0, 1, 0), 2.68, 8, m["iron"], 0.27, 0.16)


def fork(y, m):
    """The fork under the elbow (the origin), turning with the box: a round plate under the race, two cheeks down from it to the trunnion ARM_TRUNNION
    under the elbow, and the trunnion's barrel out to the box, capped on the other side."""
    iron, steel, t = m["iron"], m["steel"], -ARM_TRUNNION
    y.turned("plate", (0, -4.05, 0), (0, -1, 0), [(0, 3.3), (0.75, 3.3), (0.9, 3.15)], steel, 20)
    y.heads("plate_bolts", (0, -4.95, 0), (0, -1, 0), 2.75, 8, iron, 0.28, 0.2)
    cheek = [(-2.9, -4.85), (-3.0, -7.4)] + arc(0, t, 2.95, 190, 350, 7) + [(3.0, -7.4), (2.9, -4.85)]
    for s, x in ((1, 1.75), (-1, -2.35)):
        y.wall(f"cheek{s}", "+x" if s > 0 else "-x", x, cheek, 0.8, iron, 0.14)
    y.wedge("web", [(x, h, z) for x in (-2.4, 1.8) for h, z in ((-4.83, -2.3), (-4.83, 2.3), (-7.0, -2.5), (-7.0, 2.5), (t - 1.9, -1.6), (t - 1.9, 1.6))], iron, 0)
    for s in SIDES:
        y.plate(f"front{s}", [(-2.3, -5.3, s * 2.95), (1.7, -5.3, s * 2.95), (1.7, -8.3, s * 2.95), (-2.3, -8.3, s * 2.95)], (0, 0, s), 0.6, m["skin"], 0.14)
        y.bolts(f"front_bolts{s}", [(x, h, s * 2.95) for x in (-1.6, 1.0) for h in (-6.0, -7.6)], (0, 0, s), iron, 0.3, 0.2)
    y.turned("trunnion", (-2.5, t, 0), (1, 0, 0), [(0, 2.3), (5.1, 2.3), (5.1, 2.8), (5.8, 2.8), (5.8, 2.45), (7.04, 2.45)], m["bare"], 18)
    y.turned("trunnion_cap", (-3.1, t, 0), (-1, 0, 0), [(0, 2.1), (0.12, 2.1), (0.25, 1.9), (0.28, 0.8)], steel, 14)
    y.heads("trunnion_bolts", (-3.34, t, 0), (-1, 0, 0), 1.5, 5, iron, 0.25, 0.1)


def box(y, m):
    """The box with the guns, tilting on the trunnion (the origin on its axis, near the box's back): plates in a frame of angle irons, its front edges
    drawn in to a thick plate with the two ports and a sight over them; the magazine along its outer side; on its roof a hatch to the guns and slots
    for their heat, a door at its back, two runners under it to set it down on."""
    iron, steel, skin, pit = m["iron"], m["steel"], m["skin"], m["pit"]
    xi, xo, top, low, back, front = ARM_POD
    a, b = xi + 0.55, xo - 1.35             # the box's own sides
    roof, belly, nose = 4.5, -4.75, 16.4    # its roof and floor, and where its front begins to close in
    y.wedge("core", [(x, h, z) for x in (a + 0.1, b - 0.1) for h, z in ((roof - 0.1, back + 0.5), (belly + 0.1, back + 0.5), (roof - 0.1, nose), (belly + 0.1, nose), (2.6, front - 1.2), (-3.5, front - 1.2))], pit, 0)
    # Its inner side: the hub that the fork's trunnion ends in, and a plate before and behind it.
    y.turned("hub", (a + 0.1, 0, 0), (-1, 0, 0), [(0, 3.3), (0.35, 3.3), (0.5, 3.15), (0.5, 2.7), (0.8, 2.7), (0.91, 2.6)], steel, 20)
    y.heads("hub_bolts", (a - 0.38, 0, 0), (-1, 0, 0), 2.84, 8, iron, 0.27, 0.16)
    y.wall("inner_fore", "-x", a, cham(2.4, belly + 0.5, nose - 0.2, roof - 0.5, (0.8, 0.5, 0.5, 0.8)), 0.45, skin, 0.14, warp=0.03, cuts=3.3, lying=True)
    y.wall("inner_aft", "-x", a, cham(back + 0.9, belly + 0.5, -2.4, roof - 0.5, (0.5, 0.8, 0.8, 0.5)), 0.45, skin, 0.14)
    y.rivets("inner_rivets", [((a - 0.45, h, z), (-1, 0, 0)) for h in (belly + 1.1, roof - 1.1) for z in (-4.5, -3.0, 4.0, 7.0, 10.0, 13.0, 15.4)], iron, 0.24, 0.14)
    # Its roof and floor.
    flat = lambda name, x, z, mat, thick=0.45, **k: y.wall(name, "+y", roof, cham(x[0], z[0], x[1], z[1], 0.35), thick, mat, 0.13, lying=True, **k)
    flat("roof", (a + 0.5, b - 0.4), (back + 0.8, 11.0), skin, warp=0.03, cuts=3.3)
    y.plate("floor", [(x, belly - 0.35, z) for x, z in cham(a + 0.3, back + 0.8, b - 0.3, nose - 0.3, 0.3)], (0, -1, 0), 0.35, steel, 0.1)
    y.wall("slots_pit", "+y", roof, [(a + 0.9, 11.3), (b - 0.8, 11.3), (b - 0.8, 15.9), (a + 0.9, 15.9)], 0.05, pit, 0, lying=True)
    for i in range(5):
        z = 11.5 + 0.95 * i
        y.plate(f"slat{i}", [(x, h, c) for x, h, c in ((a + 0.6, roof + 0.5, z + 0.35), (b - 0.5, roof + 0.5, z + 0.35), (b - 0.5, roof + 0.05, z + 0.95), (a + 0.6, roof + 0.05, z + 0.95))], (0, 1, 1), 0.16, iron, 0)
    y.wall("hatch", "+y", roof + 0.4, cham(a + 2.0, 2.0, a + 6.4, 8.9, 0.6), 0.4, steel, 0.12, lying=True)
    for x in (a + 2.9, a + 5.5):
        y.turned(f"hatch_hinge{x}", (x - 0.6, roof + 0.62, 1.9), (1, 0, 0), [(0, 0.28), (1.2, 0.28)], iron, 8)
        y.flat(f"hatch_strap{x}", [(x, roof + 0.84, 1.9), (x, roof + 0.88, 6.4)], (1, 0, 0), iron, w=0.7, t=0.14, bevel=0.04)
    y.grip("hatch_grip", (a + 3.3, roof + 0.8, 8.2), (a + 5.1, roof + 0.8, 8.2), (0, 0.25, 0), steel, 0.14)
    # The irons along its edges, and where its front closes in the plates over that.
    for x, h, p, q in ((a - 0.47, roof + 0.56, 1, -1), (b + 0.3, roof + 0.56, -1, -1), (a - 0.47, belly - 0.4, 1, 1), (b + 0.3, belly - 0.4, -1, 1)):
        y.iron(f"edge{x:.0f}{h:.0f}", [(x, h, back + 0.28), (x, h, nose + 0.2)], (p, 0, 0), (0, q, 0), iron, w=1.0, t=0.28, bevel=0.07)
    lip = front - 1.1
    over = lambda name, pts, out, mat: y.plate(name, pts, out, 0.4, mat, 0.12, lying=True)
    over("brow", [(a, roof + 0.4, nose), (b, roof + 0.4, nose), (b - 0.3, 2.9, lip), (a + 0.3, 2.9, lip)], (0, 1, 1), skin)
    over("chin", [(a, belly - 0.3, nose), (b, belly - 0.3, nose), (b - 0.3, -3.8, lip), (a + 0.3, -3.8, lip)], (0, -1, 1), steel)
    for s, x, e in ((-1, a - 0.4, a + 0.05), (1, b + 0.25, b - 0.1)):
        over(f"temple{s}", [(x, roof, nose + 0.1), (x, belly, nose + 0.1), (e, -3.5, lip), (e, 2.6, lip)], (s, 0, 0.2), skin)
    ports = [(g[0], g[1]) for g in ARM_GUNS]
    y.wall("mantlet", "+z", lip - 0.15, cham(a - 0.25, -4.1, b + 0.5, 3.2, 0.95), 1.0, steel, 0.2, holes=[circle(1.0, 10, 0.5, p) for p in ports])
    for i, (x, h) in enumerate(ports):
        y.turned(f"port_ring{i}", (x, h, lip + 0.8), (0, 0, 1), [(0, 1.5), (0.22, 1.45), (0.3, 1.1), (0, 0.98)], iron, 14, caps=False)
        y.turned(f"port_pit{i}", (x, h, lip + 0.1), (0, 0, 1), [(0, 1.02), (0.02, 0.1)], pit, 10)
    y.bolts("mantlet_bolts", [(x, h, lip + 0.85) for x in (a + 0.8, b - 0.55) for h in (2.3, -3.2)], (0, 0, 1), iron, 0.34, 0.2)
    x = (ports[0][0] + ports[1][0]) / 2
    y.wedge("sight", [(x + k * 0.95, h, z) for k in SIDES for h, z in ((2.8, 19.3), (2.9, 16.9), (4.35, 19.35), (4.55, 17.2))], iron, 0.12)
    y.plate("sight_glass", [(x + k * 0.55, h, 19.38) for k, h in ((-1, 3.4), (1, 3.4), (1, 3.98), (-1, 3.98))], (0, 0, 1), 0.06, pit, 0, lying=True)
    magazine(y, m, b, nose)
    # The door at its back, on two hinges, a bar across it.
    y.wall("back", "-z", back + 0.5, cham(a + 0.1, belly - 0.3, b - 0.2, roof - 0.1, 0.2), 0.15, iron, 0)
    y.wall("door", "-z", back + 0.3, cham(a + 1.3, belly + 1.1, b - 1.0, roof - 1.0, 0.6), 0.25, steel, 0.1, lying=True)
    for h in (-2.4, 2.2):
        y.turned(f"door_hinge{h}", (a + 1.05, h - 0.7, back + 0.12), (0, 1, 0), [(0, 0.3), (1.4, 0.3)], iron, 8)
    y.beam("door_bar", [(a + 1.8, -0.1, back + 0.02), (b - 0.5, -0.1, back + 0.02)], (0.5, 0.3, 0.3), iron, 0.05)
    for x in (a + 1.7, b - 1.9):
        y.beam(f"runner{x}", [(x, belly - 0.55, 3.5), (x, belly - 0.55, 15.5)], (0.9, 0.4), iron, 0.08)


def plug(y, m):
    """What closes a port with no gun in it (the origin the gun's place, its trunnions): a turned plug with a bar to pull it by."""
    z = ARM_POD[5] - ARM_GUNS[0][2]
    y.turned("plug", (0, 0, z - 0.5), (0, 0, 1), [(0, 0.9), (0.52, 0.94), (0.52, 1.3), (0.78, 1.3), (0.92, 1.12)], m["steel"], 14)
    y.grip("plug_bar", (-0.62, 0, z + 0.4), (0.62, 0, z + 0.4), (0, 0, 0.42), m["edge"], 0.15)


def magazine(y, m, x, nose):
    """The box's outer side and the magazine along it: a long chest in the dull ochre of the cargo boxes, ribs over it, its lid on top, and the covered
    feed forward to the guns."""
    iron, ochre = m["iron"], m["ochre"]
    y.wall("outer", "+x", x - 0.15, cham(ARM_POD[4] + 0.7, -4.5, nose - 0.1, 4.3, 0.3), 0.4, m["steel"], 0.1, lying=True)
    y.wall("magazine", "+x", x, cham(-4.6, -3.7, 13.4, 3.1, 0.35), 1.05, ochre, 0.16, warp=0.03, cuts=3.3, lying=True)
    for z in (-2.9, 1.5, 5.9, 10.3):
        y.block(f"magazine_rib{z}", (x + 0.3, -3.9, z - 0.4), (x + 1.3, 3.2, z + 0.4), iron, 0.1)
    y.block("magazine_lid", (x - 0.05, 3.0, -4.8), (x + 1.25, 3.55, 13.6), iron, 0.1)
    for z in (-0.7, 8.1):
        y.block(f"latch{z}", (x + 1.0, 2.1, z - 0.35), (x + 1.28, 3.2, z + 0.35), m["steel"], 0.05)
    y.wedge("feed", [(p, h, z) for p in (x - 0.1, x + 0.95) for h, z in ((1.5, 13.0), (-1.9, 13.0), (1.1, nose + 0.5), (-1.3, nose + 0.5))], iron, 0.14)
    y.bolts("feed_bolts", [(x + 0.95, h, z) for h in (0.7, -1.0) for z in (14.1, 15.9)], (1, 0, 0), m["steel"], 0.24, 0.12)


def dirt(piece, side=1):
    """The dirt on a piece of the arm: dust from below, the box's front black round its ports."""
    soot = [((side * x, h, ARM_POD[5] - 0.2), 2.6, 0.9) for x, h, _ in ARM_GUNS] if piece == "box" else ()
    return weather(-16.0, 8.0, 0.84, soot=soot, seed={"shoulder": 21.0, "upper": 27.0, "elbow": 23.0, "fork": 24.0, "box": 25.0}[piece])
