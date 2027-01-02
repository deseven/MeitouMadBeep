"""What the Hog's bed takes: the cabin and the gun deck."""
import math

from common import formkit as fk
from common.blendkit import box
from kits.yardkit import cham, game
from vehicles.hog.form import BED_BACK, BED_FRONT, BED_TOP, CABIN_BOWS, CABIN_ROOF, CABIN_ROWS, DECK_SEAT_Z, GUNNER_X, SEAT_TOP, SEATS, STAKES, TUB_X, TURRET
from vehicles.hog.plates import Cloth, Yard


def boards(y, name, way, back, spans, h0, h1, thick, mat, worn=0.25):
    """Old boards lying one on the other up a wall that faces way ("+x", "-x", "-z") from its back coordinate: spans is (a0, a1) along it, they fill
    h0 to h1, their ends uneven, their grain along them (the projection has it standing on a wall)."""
    n = max(1, round((h1 - h0) / 1.75))
    h = (h1 - h0) / n
    axis = "x" if way.endswith("z") else "z"
    out = -1 if way[0] == "-" else 1

    def lay(ob):
        own, tile = ob.data.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER"), mat["tile"]
        for p in ob.data.polygons:
            if abs(game(p.normal).y) < 0.7:
                for i in p.loop_indices:
                    q = game(ob.data.vertices[ob.data.loops[i].vertex_index].co)
                    own.data[i].vector = (q.y / tile, getattr(q, axis) / tile, 1.0)

    for i in range(n):
        a, b = spans[0] + y.rng.uniform(0, 0.25), spans[1] - y.rng.uniform(0, 0.25)
        face = back + out * (thick - y.rng.choice((0.0, 0.05, 0.1)))
        lo, hi = (min(back, face), h0 + h * i + 0.05), (max(back, face), h0 + h * (i + 1) - 0.05)
        corners = ((lo[0], lo[1], a), (hi[0], hi[1], b)) if axis == "z" else ((a, lo[1], lo[0]), (b, hi[1], hi[0]))
        y.rub(box(f"{name}{i}", *corners, mat, 0), 0.1, worn, (0.62, 1.0), lay=lay)


def stake(y, m, side, z, top):
    """A stake in one of the pockets of the deck's edge."""
    y.beam(f"stake{side}{z}", [(side * 12.45, 1.9, z), (side * 12.45, top, z)], (0.68, 1.28, 0.2), m["iron"], 0.1, up=(0, 0, 1))


def strap(y, m, name, side, x, z, h0, h1, bolts):
    """An iron strap up a side wall at |x|, bolted through it at these heights."""
    y.block(name, (min(side * x, side * (x + 0.22)), h0, z - 0.42), (max(side * x, side * (x + 0.22)), h1, z + 0.42), m["black"], 0.08)
    y.bolts(f"{name}_bolts", [(side * (x + 0.22), h, z) for h in bolts], (side, 0, 0), m["steel"], 0.32)


def build_cabin(m):
    """The troop cabin on the bed, built as the cab is: stakes in the pockets of the deck's edge and two posts at its end carry rails, bows and a canvas
    lashed over them; between them walls to the riders' shoulders of what was at hand, an open strip over them, the canvas sides rolled up in it (the last
    one on the right let down); a low gate and a step at the back; a bench along each side for three facing inward. The cab's back closes its front."""
    parts = []
    y = Yard(parts.append, 51)
    front, end, rail, wall = BED_FRONT - 0.65, BED_BACK + 0.35, 17.2, 12.4
    foot = BED_TOP + 0.2
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        for z in STAKES[side]:
            stake(y, m, side, z, rail + 0.4)
        y.beam(f"rail{side}", [(side * 11.7, rail, front + 0.1), (side * 11.7, rail, end)], (0.95, 1.0, 0.3), m["iron"], 0.12)
        y.beam(f"end_post{side}", [(side * 11.45, foot - 0.1, end), (side * 11.45, rail + 0.1, end)], (1.0, 1.0, 0.25), m["iron"], 0.12, up=(0, 0, 1))
        y.beam(f"door_post{side}", [(side * 3.3, foot - 0.1, end), (side * 3.3, CABIN_ROOF - 1.1, end)], (0.8, 0.8, 0.25), m["iron"], 0.1, up=(0, 0, 1))
        y.wall(f"wall_cap{side}", "+y", wall, cham(min(side * 11.3, side * 12.12), end + 0.5, max(side * 11.3, side * 12.12), front, 0), 0.35, m["steel"], 0.1)
        # The bench: a board on irons with hides on it, a board behind the riders' backs.
        x0, x1 = sorted((side * 5.4, side * 11.2))
        y.block(f"bench{side}", (x0, SEAT_TOP - 1.5, -28.9), (x1, SEAT_TOP - 0.95, -3.9), m["timber"], 0.1)
        for z in (-5.4, -12.0, -20.0, -27.2):
            y.beam(f"bench_leg{side}{z}", [(side * 6.4, BED_TOP - 0.05, z), (side * 6.4, SEAT_TOP - 1.4, z)], (0.6, 0.8, 0.2), m["black"], 0.08, up=(0, 0, 1))
        for i, z in enumerate(CABIN_ROWS):
            c0, c1 = sorted((side * 5.5, side * 10.3))
            y.block(f"cushion{side}{i}", (c0, SEAT_TOP - 1.0, z - 3.3), (c1, SEAT_TOP, z + 3.3), m["hide"], 0.4, worn=0.0)
        boards(y, f"backrest{side}", "-x" if side > 0 else "+x", side * 10.85, (-28.4, -4.2), SEAT_TOP + 1.3, SEAT_TOP + 5.0, 0.55, m["timber"])
        # A guy at each end of the tilt.
        for z, dz in ((front - 0.2, -0.9), (end + 0.3, 0.8)):
            y.pipe(f"guy{side}{z}", [(side * 13.05, 16.0, z), (side * 12.5, 13.4, z + dz), (side * 12.2, 12.6, z + dz)], 0.14, m["rope"], sides=5, steps=1, bend=0.3)
    # The left wall: a dull plate, boards under a strip of iron with a slit, a piece of the bonnet's old paint.
    y.wall("left_a", "+x", 11.5, cham(-9.7, foot, front - 0.05, wall, (0, 0, 1.3, 0)), 0.55, m["steel"], warp=0.1, dents=[(-6.0, 8.0, 4.0, -0.35)])
    y.bolts("left_a_bolts", [(12.03, h, front - 1.0) for h in (3.2, 10.2)], (1, 0, 0), m["black"], 0.36)
    boards(y, "left_b", "+x", 11.4, (-19.4, -9.6), foot, 9.2, 0.5, m["timber"])
    y.wall("left_slit", "+x", 11.55, cham(-19.5, 8.7, -9.5, wall, 0.0), 0.5, m["iron"], warp=0.05, holes=[cham(-18.6, 10.3, -15.1, 11.2, 0.25)])
    y.wall("left_c", "+x", 11.5, cham(end + 0.5, foot, -19.3, wall, (1.0, 0, 0, 0)), 0.55, m["skin"], warp=0.12, dents=[(-24.0, 6.0, 4.6, 0.45)], edge=m["steel"])
    y.wall("left_c_patch", "+x", 12.05, cham(-26.2, 3.1, -22.8, 6.4, (0.9, 0.5, 0.9, 0.5)), 0.4, m["rust"], warp=0.06)
    strap(y, m, "left_strap_a", 1, 12.0, -9.6, foot + 0.1, wall - 0.1, (3.4, 6.2, 11.0))
    strap(y, m, "left_strap_b", 1, 12.0, -19.4, foot + 0.1, wall - 0.1, (3.4, 6.2, 11.0))
    # The right wall: boards, the ochre plate with a slot in it, iron.
    boards(y, "right_a", "-x", -11.4, (-13.1, front - 0.05), foot, wall - 0.05, 0.5, m["timber"])
    strap(y, m, "right_strap", -1, 11.9, -8.2, foot + 0.1, wall - 0.1, (3.2, 6.6, 10.0))
    slot = cham(-20.0, 8.5, -15.6, 9.8, 0.35)
    y.wall("right_b", "-x", -11.45, cham(-22.6, foot, -13.0, wall + 0.0, (0, 0, 0, 1.6)), 0.6, m["ochre"], bevel=0.2, warp=0.08, dents=[(-22.6, 12.0, 4.0, 0.5)], holes=[slot], edge=m["steel"],
           fit=(0.05, 0.11, 0.92, 0.9))
    y.wall("right_b_lip", "-x", -12.0, cham(-20.6, 7.9, -15.0, 10.4, 0.6), 0.35, m["iron"], holes=[cham(-19.9, 8.6, -15.7, 9.7, 0.3)])
    y.wall("right_c", "-x", -11.5, cham(end + 0.5, foot, -22.5, wall, (1.0, 0, 0, 0)), 0.5, m["iron"], warp=0.12, dents=[(-26.0, 9.0, 4.0, -0.4)])
    y.wall("right_c_patch", "-x", -11.95, cham(-25.4, 3.0, -21.6, 7.6, 0.5), 0.42, m["steel"], warp=0.06)
    y.bolts("right_c_bolts", [(-12.38, h, z) for h, z in ((3.7, -24.7), (6.9, -24.7), (6.9, -22.3))], (-1, 0, 0), m["black"], 0.34)
    # The back: a plate either side of the doorway, a low gate in it, the flap rolled up over it, a step beside the hitch.
    y.wall("back_left", "-z", end + 0.25, cham(3.6, foot, 11.0, 9.6, (0, 0, 0, 1.8)), 0.5, m["steel"], warp=0.08)
    y.wall("back_right", "-z", end + 0.25, cham(-11.0, foot, -3.6, 8.6, (0, 0, 1.2, 0)), 0.5, m["iron"], warp=0.08)
    y.bolts("back_bolts", [(x, h, end - 0.25) for x, h in ((10.0, 3.3), (4.7, 3.3), (10.0, 8.4), (-4.6, 3.3), (-10.0, 7.6))], (0, 0, -1), m["black"], 0.36)
    boards(y, "gate", "-z", end + 0.2, (-2.85, 2.85), foot + 0.1, foot + 3.7, 0.5, m["timber"])
    for x in (-2.0, 2.0):
        y.block(f"gate_strap{x}", (x - 0.4, foot, end - 0.5), (x + 0.4, foot + 3.9, end - 0.28), m["black"], 0.08)
    y.horn("flap", [(-6.8, rail - 0.1, end - 0.7), (-2.0, rail - 0.35, end - 0.75), (3.0, rail - 0.3, end - 0.75), (6.9, rail - 0.1, end - 0.7)], (0.6, 0.74, 0.7, 0.58), m["canvas"], sides=9, steps=3, hollow=True,
           shade=(0.78, 0.85))
    for x in (-4.6, 0.2, 4.8):
        y.turned(f"flap_strap{x}", (x - 0.25, rail - 0.28, end - 0.74), (1, 0, 0), [(0, 0.6), (0.02, 0.88), (0.48, 0.88), (0.5, 0.6)], m["leather"], 9)
        y.beam(f"flap_hang{x}", [(x, rail + 0.2, end - 0.7), (x, rail + 2.1, end - 0.1)], (0.5, 0.14), m["leather"], 0, up=(0, 1, 0))
    y.block("step", (1.9, -3.4, BED_BACK - 1.8), (4.9, -2.8, BED_BACK - 0.35), m["timber"], 0.12)
    for x in (2.3, 4.5):
        y.beam(f"step_iron{x}", [(x, 0.6, BED_BACK + 0.0), (x, -3.0, BED_BACK - 0.9)], (0.45, 0.5), m["black"], 0.08, up=(0, 0, 1))
    # The tilt: three widths of canvas over four bows, two ropes across it, a hide where it tore.
    for i, z in enumerate(CABIN_BOWS):
        y.pipe(f"bow{i}", [(-11.7, rail + 0.2, z), (-11.7, 17.9, z), (-9.3, 18.75, z), (-4.6, 19.3, z), (4.6, 19.3, z), (9.3, 18.75, z), (11.7, 17.9, z), (11.7, rail + 0.2, z)], 0.36, m["black"], bend=1.0,
               sides=7, steps=2)
    half = [(0.0, CABIN_ROOF), (5.2, 19.85), (10.3, 19.1), (12.2, 18.35), (13.0, 17.3), (13.05, 16.1)]
    line = [(-x, h) for x, h in half[:0:-1]] + half
    creases = ((11.6, -4.2, 4.6, -8.2, 0.8, 0.34), (11.6, -13.4, 4.4, -9.6, 0.8, 0.3), (11.6, -14.6, 4.6, -18.0, 0.8, 0.32), (11.8, -27.6, 5.0, -23.4, 0.85, 0.34), (11.4, -28.6, 5.6, -29.8, 0.6, 0.2),
               (-11.6, -4.2, -4.8, -7.8, 0.8, 0.3), (-11.6, -12.6, -4.6, -9.4, 0.8, 0.32), (-11.6, -13.6, -4.4, -17.4, 0.85, 0.34), (-11.8, -27.0, -4.8, -24.0, 0.8, 0.3))
    cloth = Cloth(line, CABIN_BOWS, 1.05, creases, gather=0.2, pitch=2.2, wrinkle=0.16, seed=7.0)
    head = CABIN_BOWS[0] + 0.55
    zs = [(head + 0.2, 1.7), (head + 0.17, 0.9), (head, 0.15)] + [CABIN_BOWS[0] + 0.3 + (CABIN_BOWS[-1] - CABIN_BOWS[0] - 0.6) * j / 32 for j in range(33)]
    zs += [(CABIN_BOWS[-1] - 0.75, 0.15), (CABIN_BOWS[-1] - 1.0, 0.8), (CABIN_BOWS[-1] - 1.05, 1.5)]
    seams = (-10.9, -19.8)
    cloth.sheet(y, "tilt", m["canvas"], zs[::-1], n=24, shade=lambda z: 0.98 if z > seams[0] else 0.84 if z > seams[1] else 0.93)
    for z in seams:
        cloth.seam(y, f"tilt_seam{z}", m["canvas"], z)
    s0, s1, zp = -9.6, -3.4, [-27.9 + 0.62 * j for j in range(9)]
    cloth.sheet(y, "tilt_patch", m["hide"], zp, s0, s1, 8, lift=0.2, thick=0.18, ragged=0.45)
    for i in range(16):   # its stitches
        t = i / 16 * 4
        k, side = t % 1, int(t)
        s, z, ds, dz = ((s0 + (s1 - s0) * k, zp[0], 0, 1), (s1, zp[0] + (zp[-1] - zp[0]) * k, 1, 0), (s1 + (s0 - s1) * k, zp[-1], 0, 1), (s0, zp[-1] + (zp[0] - zp[-1]) * k, 1, 0))[side]
        y.pipe(f"tilt_stitch{i}", [cloth.at(s - ds * 0.42, z - dz * 0.42, 0.26), cloth.at(s + ds * 0.42, z + dz * 0.42, 0.26)], 0.1, m["rope"], sides=4)
    for z in (-7.6, -16.6, -24.6):
        n = 14
        y.pipe(f"tilt_rope{z}", [(-12.25, 15.4, z)] + [cloth.at(-cloth.half + 2 * cloth.half * i / n, z, 0.14) for i in range(n + 1)] + [(12.25, 15.4, z)], 0.15, m["rope"], bend=0.3, sides=4, steps=1)
    # The sides of canvas, rolled up between the stakes; the last on the right hangs down.
    for side, za, zb in ((1, -6.1, -13.1), (1, -14.9, -26.5), (-1, -6.1, -12.1)):
        zm, x = (za + zb) / 2, side * 12.3
        y.horn(f"curtain{side}{za}", [(x, 15.75, za), (x, 15.6, (za + zm) / 2), (x + side * 0.05, 15.7, zm), (x, 15.55, (zb + zm) / 2), (x, 15.75, zb)], (0.6, 0.7, 0.66, 0.72, 0.6), m["canvas"], sides=9, steps=3, hollow=True,
               shade=(0.78, 0.85))
        for z in (za - 1.2, zb + 1.2) if za - zb < 9 else (za - 1.2, zm, zb + 1.2):
            y.turned(f"curtain_strap{side}{z}", (x, 15.68, z - 0.25), (0, 0, 1), [(0, 0.6), (0.02, 0.86), (0.48, 0.86), (0.5, 0.6)], m["leather"], 9)
            y.beam(f"curtain_hang{side}{z}", [(x - side * 0.1, 16.3, z), (side * 11.9, 17.2, z)], (0.5, 0.14), m["leather"], 0, up=(0, 1, 0))
    y.tone(fk.canvas("curtain_down", [(-12.3, 16.9, -26.7), (-12.3, 16.9, -13.7), (-12.65, 12.0, -13.8), (-12.6, 11.7, -26.6)], m["canvas"], 0.0, 0.14, 9, 0.35, 0.5, seed=3), shade=(0.84, 0.88))
    return parts


def build_guns(m):
    """The gun deck: low walls of plates and boards between short stakes along the bed, a bench across its front for three facing back, a chest of
    ammunition; at the back two turret pedestals tied to each other, each gunner on a stool outboard of theirs in a tub hung out past the bed's side, the
    left one's shield the other half of the cab's pale door, the right one's an ochre plate; a chain across the gap between them."""
    parts = []
    y = Yard(parts.append, 52)
    tx, ty, tz = TURRET
    front, foot, wall = BED_FRONT - 0.65, BED_TOP + 0.2, BED_TOP + 4.3
    fore, aft, turn = tz + 4.6, tz - 4.4, 1.5   # the tubs' ends and how far their corners are cut
    for side in (-1, 1):
        out = "+x" if side > 0 else "-x"
        for z in STAKES[side][:2]:
            stake(y, m, side, z, wall + 0.5)
        y.beam(f"wall_rail{side}", [(side * 11.7, wall + 0.1, front + 0.05), (side * 11.7, wall + 0.1, fore + 0.2)], (0.95, 0.7, 0.3), m["iron"], 0.12)
        # The tub: a floor on two irons off the deck's edge, three plates round it.
        x0, x1 = sorted((side * 11.9, side * (TUB_X + 0.3)))
        y.block(f"tub_floor{side}", (x0, BED_TOP - 0.55, aft + 0.5), (x1, BED_TOP, fore - 0.5), m["black"], 0.1)
        for z in (aft + 1.0, fore - 1.0):
            y.beam(f"tub_iron{side}{z}", [(side * 11.2, -0.1, z), (side * (TUB_X + 0.1), BED_TOP - 0.7, z)], (0.6, 0.7, 0.2), m["steel"], 0.1, up=(0, 0, 1))
        for tag, za, zb, h, mat in (("fore", fore, fore - turn, 7.8, "iron"), ("aft", aft, aft + turn, 6.9, "steel")):
            a, b = (side * 11.35, za), (side * (TUB_X + 0.15), zb)
            if (side > 0) != (tag == "fore"):   # a slab faces to the right of its u, seen from above
                a, b = b, a
            y.slab(f"tub_{tag}{side}", (a[0], BED_TOP - 0.7, a[1]), (b[0] - a[0], 0, b[1] - a[1]), (0, 1, 0), cham(0, 0, math.dist(a, b), h - BED_TOP + 0.7, 0), 0.5, m[mat], warp=0.05)
        # The stool.
        gx = side * GUNNER_X
        y.turned(f"stool{side}", (gx, SEAT_TOP - 0.8, tz), (0, 1, 0), [(0, 1.5), (0.1, 1.75), (0.6, 1.75), (0.8, 1.45)], m["hide"], 12)
        y.turned(f"stool_post{side}", (gx, BED_TOP, tz), (0, 1, 0), [(0, 1.3), (0.3, 1.2), (0.45, 0.45), (3.75, 0.45)], m["black"], 9)
        # The pedestal: a bolted plate, a column with four fins, the ring the gun stands on.
        px = side * tx
        y.wall(f"plinth{side}", "+y", BED_TOP - 0.05, cham(px - 2.5, tz - 2.5, px + 2.5, tz + 2.5, 0.8), 0.5, m["iron"], 0.14)
        y.bolts(f"plinth_bolts{side}", [(px + ax * 1.95, BED_TOP + 0.45, tz + az * 1.95) for ax in (-1, 1) for az in (-1, 1)], (0, 1, 0), m["steel"], 0.36)
        y.turned(f"column{side}", (px, BED_TOP + 0.3, tz), (0, 1, 0), [(0, 1.05), (6.4, 0.9), (6.9, 1.7), (7.3, 1.7)], m["steel"], 12)
        for i in range(4):
            a = math.radians(45 + 90 * i)
            c, s = math.cos(a), math.sin(a)
            y.wedge(f"fin{side}{i}", [(px + c * r - s * w, h, tz + s * r + c * w) for w in (-0.2, 0.2) for r, h in ((0.8, BED_TOP + 0.4), (2.3, BED_TOP + 0.4), (2.3, BED_TOP + 1.0), (0.8, BED_TOP + 4.8))], m["iron"], 0.08)
        y.turned(f"ring{side}", (px, ty - 0.7, tz), (0, 1, 0), [(0, 1.75), (0.1, 1.95), (0.6, 1.95), (0.7, 1.75)], m["iron"], 16)
        y.bolts(f"ring_bolts{side}", [(px + math.cos(math.tau * k / 6) * 1.5, ty, tz + math.sin(math.tau * k / 6) * 1.5) for k in range(6)], (0, 1, 0), m["steel"], 0.26, 0.1)
        y.turned(f"socket{side}", (px, ty, tz), (0, 1, 0), [(0, 0.85), (0.05, 0.85)], m["pit"], 10)
        # The tail plates, the hooks of the chain.
        a, b = sorted((side * 3.0, side * 11.6))
        y.wall(f"tail{side}", "-z", BED_BACK + 0.6, cham(a, foot, b, 6.6, (0, 0, 1.2 if side < 0 else 0, 1.2 if side > 0 else 0)), 0.5, m["steel"] if side < 0 else m["iron"], warp=0.06)
        y.bolts(f"tail_bolts{side}", [(side * x, h, BED_BACK + 0.1) for x, h in ((4.2, 3.2), (10.6, 3.2), (10.6, 5.7))], (0, 0, -1), m["black"], 0.36)
    y.beam("tie", [(-tx + 0.7, 5.6, tz), (tx - 0.7, 5.6, tz)], (0.9, 0.9, 0.3), m["iron"], 0.12)
    for i in range(11):
        t = i / 5 - 1
        y.ring(f"chain{i}", (3.35 * t, 4.5 + 1.2 * t * t, BED_BACK + 0.3), (0.25, 1, 0) if i % 2 else (0, 0.2, 1), 0.38, 0.12, m["steel"], points=8)
    # The tubs' shields.
    pod = fk.Body([(aft + 1.2, 4.0, 0.5, 9.6, 3.0, 9.8), (tz, 4.25, 0.2, 10.0, 3.0, 9.75), (fore - 1.2, 4.0, 0.4, 9.7, 3.0, 9.8)])
    za, zb = aft + 1.3, fore - 1.3
    y.rub(pod.skin("shield_pale", m["ash"], za, zb, -44, 44, 0.5, dz=1.6, da=11, torn=0.35, rng=y.rng), 0)
    for z in (za + 0.35, tz + 0.2, zb - 0.35):
        y.rub(pod.rib(f"shield_rib{z}", m["iron"], z, 0.95, 0.42, -47, 46, da=12, edge=0), 0.16)
    y.wall("shield_ochre", "-x", -TUB_X, cham(aft + turn - 0.2, 1.1, fore - turn + 0.2, 8.2, (0.6, 0.6, 1.2, 0.3)), 0.6, m["ochre"], bevel=0.2, warp=0.08, dents=[(tz + 2.0, 7.6, 3.4, 0.5)], edge=m["steel"],
           fit=(0.05, 0.11, 0.92, 0.9))
    y.wall("shield_bar", "-x", -TUB_X - 0.58, cham(aft + turn, 3.4, fore - turn, 4.4, 0.3), 0.35, m["black"], 0.1)
    y.bolts("shield_bolts", [(-TUB_X - 0.92, 3.9, z) for z in (aft + 2.2, tz, fore - 2.2)], (-1, 0, 0), m["steel"], 0.36)
    # The side walls: on the left boards and a plate, on the right a plate and boards.
    boards(y, "left_boards", "+x", 11.4, (-12.6, front - 0.05), foot, wall - 0.2, 0.5, m["timber"])
    y.wall("left_plate", "+x", 11.5, cham(fore + 0.1, foot, -12.5, wall - 0.05, 0.0), 0.55, m["skin"], warp=0.08, dents=[(-17.0, 5.0, 3.6, 0.35)], edge=m["steel"])
    strap(y, m, "left_strap", 1, 11.9, -9.0, foot + 0.1, wall - 0.3, (3.1, 5.2))
    y.wall("right_plate", "-x", -11.5, cham(-12.2, foot, front - 0.05, wall - 0.05, (0, 0, 0.9, 0)), 0.55, m["steel"], warp=0.08, dents=[(-7.0, 5.0, 3.6, -0.3)])
    boards(y, "right_boards", "-x", -11.4, (fore + 0.1, -12.1), foot, wall - 0.2, 0.5, m["timber"])
    strap(y, m, "right_strap", -1, 11.9, -17.2, foot + 0.1, wall - 0.3, (3.1, 5.2))
    # A canvas for the guns, rolled and tied along the left wall.
    y.horn("cover", [(12.75, wall - 0.1, -7.0), (12.8, wall - 0.3, -10.0), (12.75, wall - 0.15, -12.9)], (0.7, 0.85, 0.72), m["canvas"], sides=10, steps=3, hollow=True, shade=(0.9, 0.95))
    for z in (-8.2, -11.6):
        y.turned(f"cover_strap{z}", (12.76, wall - 0.22, z - 0.2), (0, 0, 1), [(0, 0.7), (0.02, 0.98), (0.38, 0.98), (0.4, 0.7)], m["leather"], 10)
    # The bench, its back to the cab.
    z = DECK_SEAT_Z
    boards(y, "bench_front", "-z", z - 1.7, (-10.2, 10.2), BED_TOP + 0.5, SEAT_TOP - 1.2, 0.5, m["timber"])
    y.block("bench_seat", (-10.4, SEAT_TOP - 1.4, z - 2.4), (10.4, SEAT_TOP - 0.9, z + 2.3), m["timber"], 0.1)
    for x in (-9.6, -3.5, 3.5, 9.6):
        y.block(f"bench_leg{x}", (x - 0.35, BED_TOP - 0.05, z - 1.7), (x + 0.35, SEAT_TOP - 1.3, z + 1.9), m["black"], 0.08)
        y.beam(f"back_post{x}", [(x, BED_TOP + 2.0, z + 2.55), (x, SEAT_TOP + 5.0, z + 2.85)], (0.7, 0.45, 0.2), m["iron"], 0.08, up=(0, 0, 1))
    for i, x in enumerate(SEATS):
        y.block(f"cushion{i}", (x - 3.3, SEAT_TOP - 1.0, z - 2.5), (x + 3.3, SEAT_TOP, z + 2.2), m["hide"], 0.4, worn=0.0)
    boards(y, "backrest", "-z", z + 2.75, (-10.3, 10.3), SEAT_TOP + 1.0, SEAT_TOP + 4.7, 0.5, m["timber"])
    y.tone(fk.canvas("throw", [(1.6, SEAT_TOP + 4.95, z + 2.9), (8.4, SEAT_TOP + 4.95, z + 2.9), (8.7, SEAT_TOP + 1.2, z + 1.9), (1.2, SEAT_TOP + 0.9, z + 1.9)], m["hide"], 0.0, 0.25, 6, 0.25, 0.3, seed=8))
    # The chest, roped down before the pedestals.
    y.block("chest", (-2.9, BED_TOP, -20.0), (2.4, BED_TOP + 2.5, -16.6), m["timber"], 0.14)
    y.block("chest_lid", (-3.05, BED_TOP + 2.45, -20.15), (2.55, BED_TOP + 2.95, -16.45), m["steel"], 0.12)
    for x in (-1.9, 1.4):
        y.block(f"chest_band{x}", (x - 0.35, BED_TOP + 0.05, -20.25), (x + 0.35, BED_TOP + 3.05, -16.35), m["black"], 0.08)
    y.pipe("chest_rope", [(-5.2, BED_TOP + 0.1, -18.3), (-3.15, BED_TOP + 2.95, -18.3), (2.65, BED_TOP + 2.95, -18.3), (4.8, BED_TOP + 0.1, -18.3)], 0.17, m["rope"], bend=0.4, sides=5, steps=1)
    return parts
