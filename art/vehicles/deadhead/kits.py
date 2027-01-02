"""What is bought for the Deadhead: the kits for its bed and its armour, of boards and of pieces cut from another such shell. build.py
writes them, shell.py has the surfaces they follow and the numbers the code has too.

The bed: planks at y -0.4 between a curb (to x -6.05), a panel (from x 6.5), the neck's stubs (to z -2.6) and the tail board (from z -21.9).
Armour keeps clear of the largest tyres (balloon: up to y 1.55 at full bump) and of the guns, whose lowest parts swing at the pedestal's top.
"""
import math
import random

from mathutils import Vector

from common.blendkit import box, hull, vary
from common.formkit import Body, V, bar, bolts, capped, grid, pipe, revolve
from vehicles.deadhead.shell import (BED_BACK, BED_Y, BENCH, COLLAR_Z, DOOR_BACK, DOOR_OUT, FRONT_Z, GUN, GUNNER, HUB_Y, LOUVRES, POD, REAR_Z, SECOND, Placed, Pod,
                                     Raised, along, block, brim, cramp, door_at, fitted, flank, grained, lashing, lifted, lip, on_flank, on_top, over, patch, projected,
                                     rim, ripped, rounded, sawn, shard, skin, smooth, soft_roll, strap, two_faced)


def board(add, name, lo, hi, m, rng, along_=(1, 0, 0), edge=0.1, shade=(0.76, 1.0)):
    """A sawn board or baulk with its grain along a direction."""
    ob = box(name, lo, hi, m["timber"], edge)
    grained(ob, along_, 14)
    vary(ob, rng, shade)
    add(ob)


def post(add, name, a, b, m, rng, width=0.85, up=(1, 0, 0)):
    """A baulk standing from a to b."""
    ob = bar(name, a, b, width, width, m["timber"], up=up, edge=0.1)
    grained(ob, V(b) - V(a), 14)
    vary(ob, rng, (0.78, 0.98))
    add(ob)


# --- the bed's kits -------------------------------------------------------------------------------------------------------------------------

def benches(m):
    """Two benches back to back across the bed, their one back a piece of shell on three irons."""
    parts, rng = [], random.Random(11)
    add = parts.append
    bx, by, bz = BENCH
    top = by + 4.5
    for x in (-5.2, 0.0, 5.2):
        board(add, f"baulk{x}", (x - 0.55, BED_Y, bz - 4.9), (x + 0.55, top - 1.0, bz + 4.9), m, rng, (0, 0, 1), 0.12)
        for s in (-1, 1):
            add(box(f"baulk_foot{x}{s}", (x - 0.7, BED_Y - 0.05, bz + s * 5.0 - 0.45), (x + 0.7, BED_Y + 0.75, bz + s * 5.0 + 0.1 * s), m["frame"], 0.06))
    for s in (-1, 1):
        for i in range(3):
            a, b = bz + s * (0.5 + 1.55 * i), bz + s * (1.95 + 1.55 * i)
            board(add, f"seat{s}{i}", (-6.0 - rng.uniform(0, 0.12), top - 1.0, min(a, b)), (6.0 + rng.uniform(0, 0.3), top - 0.45, max(a, b)), m, rng)
        for k in (-1, 1):
            add(box(f"cushion{s}{k}", (k * bx - 2.45, top - 0.5, min(bz + s * 0.7, bz + s * 4.7)),
                    (k * bx + 2.45, top, max(bz + s * 0.7, bz + s * 4.7)), m["hide"], 0.24))
    # The back: upright, bulging a little behind, its upper edge as it was torn off.
    back = Placed(Body([(0.0, 9.0, -5.0, 0.95, 2.0), (4.6, 9.2, -5.0, 1.15, 2.0), (9.6, 8.9, -5.0, 0.8, 2.0)]), (0, 0.2, bz + 0.76), (1, 0, 0), (0, 0, -1))
    shard(add, "back", back, [(0.5, 47.5, 0), (6.9, 47, 0.1), (8.2, 58, 0.15), (8.7, 76, 0.1), (8.3, 90, 0.2), (8.8, 103, 0.1), (7.5, 117, 0.2),
                              (7.1, 132, 0.1), (0.5, 132.5, 0)], 3, m, 0.4, "grey")
    for x in (-5.6, 0.0, 5.6):
        a = over(back, 3.0, x)
        strap(add, f"back_iron{x}", Raised(back, 0.02), [(h, a, 0.0) for h in (0.3, 2.4, 4.4, 6.0)], m, 0.7, 0.26, "frame")
        strap(add, f"front_iron{x}", Raised(back, -0.40), [(h, a, -0.26) for h in (0.3, 2.4, 4.4, 6.0)], m, 0.7, 0.26, "frame")
    for k in (-1, 1):
        for face, h in ((1, 0.36), (-1, -0.72)):
            side = Raised(back, h)
            rows = [[side.at(up, over(back, up, k * (0.75 + 4.4 * i / 6))) for i in range(7)] for up in (1.2, 2.4, 3.7, 4.8, 5.4)]
            pad = grid(f"pad{k}{face}", rows, m["hide"], 0.4, outward=(0, 4, bz + 40 * face), edge=0.14)
            add(pad)
    return parts


def crate(add, name, lo, hi, m, rng, turn=0.0):
    """A plank crate with iron corner bands, turned about its middle (degrees)."""
    c = (V(lo) + V(hi)) / 2
    half = (V(hi) - V(lo)) / 2
    u, w = Vector((math.cos(math.radians(turn)), 0, -math.sin(math.radians(turn)))), Vector((math.sin(math.radians(turn)), 0, math.cos(math.radians(turn))))
    axes = (u, Vector((0, 1, 0)), w)
    n = 3
    for i in range(n):
        y0, y1 = -half.y + 2 * half.y * i / n + 0.03, -half.y + 2 * half.y * (i + 1) / n - 0.03
        course = block(f"{name}_course{i}", c, axes, (-half.x, y0, -half.z), (half.x, y1, half.z), m["timber"], 0.07)
        vary(course, rng, (0.7, 1.0))
        add(course)
    for x in (-1, 1):
        for z in (-1, 1):
            add(block(f"{name}_corner{x}{z}", c, axes,
                      (x * half.x - 0.3 * (x > 0) - 0.06 * (x < 0), -half.y - 0.02, z * half.z - 0.3 * (z > 0) - 0.06 * (z < 0)),
                      (x * half.x + 0.06 * (x > 0) + 0.3 * (x < 0), half.y + 0.06, z * half.z + 0.06 * (z > 0) + 0.3 * (z < 0)), m["frame"], 0.04))


def sack(add, name, a, b, r, m, rng):
    """A filled sack lying from a to its tied end b."""
    a, b = V(a), V(b)
    soft_roll(add, name, [tuple(a), tuple(a.lerp(b, 0.5) + Vector((0, 0.12, 0))), tuple(b)], r, ((b - a).length - 0.55,), m["hide"], m["rope"], 0.16)


def racks(m):
    """A rack of poles for crates and a barrel, and behind it the rest of the load under a half shell lashed to its rails."""
    parts, rng = [], random.Random(12)
    add = parts.append
    # The shell: closed behind like the head's nose, torn where it looks forward.
    lid = Placed(Pod([(0, 5.5, -3.0, 7.2, 2.3), (3.2, 5.9, -3.0, 7.9, 2.3), (6.6, 5.7, -3.0, 7.4, 2.3), (9.0, 4.9, -2.6, 6.2, 2.3),
                      (10.3, 3.4, -1.6, 4.5, 2.2), (10.9, 0.04, 1.0, 1.1, 2.0)],
                     [(4.6, 62, 3.0, 0.7), (8.2, 118, 2.6, 0.6)]), (0, 0, -10.3), (-1, 0, 0), (0, 1, 0))
    own = lid.body
    low = brim(own, lambda z: 2.5, 0.5)
    front = [(0.2, 24, 0.2), (1.5, 44, 0.3), (0.3, 66, 0.4), (1.7, 86, 0.2), (0.4, 112, 0.35), (1.1, 134, 0.3), (0.2, 156, 0.2)]
    add(skin("lid", lid, (ripped(own, front, 6, 0.45, left=False) + [(z, a, 0.0) for z, a in low[::-1]], True), (), 0.42, (m["bone"], m["iron"]), 0.9,
             0.5, tip=8.0))
    for z in (3.4, 7.4):
        path = [(z, a, 0.0) for a in range(18, 164, 9)]
        add(rim(f"lid_hoop{z}", [(lid.at(z, a), lid.normal(z, a)) for z, a, _ in path], lip(1.0, 0.45, 0.3), m["iron"], closed=False))
        add(bolts(f"lid_bolts{z}", [(lid.at(z, a, 0.44), lid.normal(z, a)) for z, a, _ in path[1::3]], m["frame"], 0.22, 0.17))
    # Its rails on short posts.
    for s in (-1, 1):
        x = s * 5.45
        board(add, f"rail{s}", (x - 0.42, 1.75, -20.4), (x + 0.42, 2.5, -10.4), m, rng, (0, 0, 1))
        for z in (-19.4, -15.2, -11.0):
            post(add, f"rail_post{s}{z}", (x, BED_Y, z), (x, 1.85, z), m, rng, 0.75)
        # The open rack ahead of it: two posts and two poles a side.
        for z, y in ((-3.3, 6.3), (-9.9, 6.6)):
            post(add, f"rack_post{s}{z}", (x, BED_Y, z), (x - s * 0.12, y, z), m, rng, 0.8)
        for y in (3.2, 5.7):
            pole = pipe(f"rack_pole{s}{y}", smooth([(x - s * 0.62, y, -2.7), (x - s * 0.55, y - 0.08, -6.5), (x - s * 0.62, y + 0.05, -10.7)], 1.6),
                        0.3, m["timber"], sides=7)
            for corner in pole.data.attributes["uv_own"].data:
                corner.vector = (corner.vector.y, corner.vector.x, corner.vector.z)
            vary(pole, rng, (0.8, 0.95))
            add(pole)
            for z in (-3.3, -9.9):
                lashing(add, f"rack_lash{s}{y}{z}", (x - s * 0.36, y, z), (0.72, 0.5), 0.1, m["rope"], ((-20, -0.12), (18, 0.1)))
    # The load.
    crate(add, "crate_a", (-4.5, BED_Y, -9.0), (-0.3, 3.5, -3.9), m, rng)
    crate(add, "crate_b", (-4.0, 3.5, -8.0), (-0.8, 5.9, -4.5), m, rng, 7)
    crate(add, "crate_c", (-4.6, BED_Y, -17.2), (-0.2, 3.7, -11.6), m, rng)
    crate(add, "crate_d", (0.2, BED_Y, -16.4), (4.6, 3.1, -12.0), m, rng, -3)
    add(revolve("barrel", (2.4, BED_Y, -5.5), (0, 1, 0), [(0, 1.7), (0.15, 1.85), (2.1, 2.1), (4.1, 1.85), (4.3, 1.7)], m["plate"], 18))
    for y in (0.75, 3.35):
        add(revolve(f"barrel_hoop{y}", (2.4, BED_Y, -5.5), (0, 1, 0), [(y - 0.2, 2.02), (y - 0.18, 2.1), (y + 0.18, 2.1), (y + 0.2, 2.02)], m["iron"],
                    18, 0.12))
    add(revolve("barrel_bung", (2.9, BED_Y + 4.25, -5.1), (0, 1, 0), [(0, 0.4), (0.28, 0.4), (0.32, 0.3)], m["frame"], 8))
    sack(add, "sack_a", (4.4, 0.75, -9.3), (0.9, 0.7, -9.0), 1.2, m, rng)
    sack(add, "sack_b", (3.9, 2.75, -9.6), (0.7, 2.6, -9.2), 1.05, m, rng)
    # Ropes over the crates and the shell.
    add(pipe("rope_crates", [(-5.1, 3.2, -6.2), (-4.35, 5.95, -6.2), (-0.5, 6.0, -6.4), (0.25, 3.4, -6.5), (0.35, BED_Y + 0.1, -6.6)], 0.11,
             m["rope"], 0.3, 5, 2))
    for z in (1.9, 5.4):
        points = [lid.at(z, a, 0.12) for a in range(17, 166, 12)]
        add(pipe(f"rope_lid{z}", [(points[0][0], 1.6, points[0][2])] + points + [(points[-1][0], 1.6, points[-1][2])], 0.11, m["rope"], 0.3, 5, 1))
    return parts


def pedestal(m):
    """The gun's stand over the rear axle, high enough for the gun to swing over the hoops; its gunner sits before it in a bowl of shell, the
    ammunition chest at the left hand."""
    parts, rng = [], random.Random(13)
    add = parts.append
    gx, gy, gz = GUN
    for z, x in ((gz + 0.8, 5.4), (gz - 4.0, 4.6)):
        board(add, f"sleeper{z}", (-x, BED_Y, z - 0.6), (x, BED_Y + 0.95, z + 0.6), m, rng, edge=0.12)
        for s in (-1, 1):
            add(box(f"sleeper_strap{z}{s}", (s * (x - 0.9) - 0.45, BED_Y - 0.06, z - 0.72), (s * (x - 0.9) + 0.45, BED_Y + 1.09, z + 0.72), m["frame"], 0.05))
    knees = []
    for s in (-1, 1):
        post(add, f"leg{s}", (s * 2.3, BED_Y + 0.9, gz + 0.8), (s * 0.85, gy - 1.2, gz + 0.62), m, rng, 1.05)
        post(add, f"strut{s}", (s * 3.3, BED_Y + 0.9, gz - 4.0), (s * 0.8, gy - 1.3, gz - 0.7), m, rng, 0.95)
        a, b = V((s * 1.68, 4.2, gz + 0.74)), V((s * 2.2, 4.2, gz - 2.47))
        add(bar(f"side_tie{s}", tuple(a), tuple(b), 0.3, 0.7, m["frame"], edge=0.05))
        knees += [((a.x + s * 0.55, 4.2, a.z), (s, 0, 0)), ((b.x + s * 0.5, 4.2, b.z), (s, 0, 0))]
    add(bar("front_tie", (-2.35, 3.1, gz + 1.45), (2.35, 3.1, gz + 1.45), 0.26, 0.8, m["frame"], edge=0.05))
    add(bolts("tie_bolts", knees + [((s * 1.85, 3.1, gz + 1.58), (0, 0, 1)) for s in (-1, 1)], m["iron"], 0.24, 0.2))
    # The head of the stand: the last of an old hinge, the gun's foot on its flange.
    add(revolve("stand_head", (gx, gy - 2.1, gz), (0, 1, 0),
                [(0, 1.35), (0.2, 1.62), (1.25, 1.62), (1.4, 1.75), (1.5, 2.45), (2.0, 2.45), (2.1, 2.35)], m["iron"], 18))
    add(revolve("stand_band", (gx, gy - 2.1, gz), (0, 1, 0), [(0.4, 1.6), (0.45, 1.78), (0.95, 1.78), (1.0, 1.6)], m["frame"], 18, 0.2))
    add(bolts("stand_bolts", [((2.42 * math.cos(a), gy - 0.35, gz + 2.42 * math.sin(a)), (math.cos(a), 0, math.sin(a)))
                              for a in (math.tau * (k + 0.5) / 6 for k in range(6))], m["frame"], 0.2, 0.14))
    # The gunner's bowl: its brim up to the elbows at the sides, low before the thighs and behind, where the harpoons' feet hang 3 under the mount.
    px, py, pz = GUNNER
    bowl = Placed(Body([(0, 3.5, -8, 1.2, 2.3), (2.2, 3.8, -8, 1.6, 2.3), (4.2, 3.6, -8, 1.4, 2.3), (5.3, 3.0, -7.5, 0.8, 2.3),
                        (5.9, 1.9, -5.5, -0.2, 2.2), (6.2, 0.04, -3.4, -3.3, 2.0)]),
                  (px, py + 4.8, pz + 3.5), (1, 0, 0), (0, -1, 0))

    def side(z):
        up, down = (min(1.0, max(0.0, t)) for t in (z / 2.8, (z - 3.5) / 1.9))
        return 0.65 - 2.5 * up * up * (3 - 2 * up) + 1.3 * down * down * (3 - 2 * down)
    line = brim(bowl.body, side, 0.3)
    add(skin("bowl", bowl, sawn(bowl, line, 0.6), (), 0.34, (m["bone"], m["iron"]), 0.9, 0.6, tip=4.6))
    add(rim("bowl_rim", along(bowl, line, 0.0), lip(0.62, 0.3, 0.42), m["iron"]))

    def inside(h, gap):
        """The outline of the bowl's inside at the height h over the floor, gap away from it."""
        y, right = 4.8 - h, []
        far = max(z for z in (6.2 * k / 200 for k in range(201)) if bowl.body.station(z)[2] > y)
        for k in range(9):
            z = 0.5 + (far - 0.34 - gap - 0.5) * math.sin(math.pi / 2 * k / 8)
            w, y0, y1, n, _ = bowl.body.station(z)
            wide = w * max(0.0, 1 - abs((2 * y - y0 - y1) / (y1 - y0)) ** n) ** (1 / n)
            right.append((max(0.1, wide - 0.34 - gap), z))
        return [(px + x, py + h, pz + 3.5 - z) for x, z in right + [(-x, z) for x, z in right[::-1]]]
    add(projected(capped("bowl_seat", [inside(h, gap) for h, gap in ((3.75, 0.1), (4.2, 0.1), (4.4, 0.25), (4.45, 0.6))], m["hide"])))
    foot = (px, BED_Y, pz - 0.3)
    add(revolve("bowl_post", foot, (0, 1, 0), [(0, 1.5), (0.25, 1.5), (0.4, 0.62), (2.9, 0.55), (3.05, 1.3), (3.45, 1.45)], m["iron"], 12))
    add(bolts("bowl_foot_bolts", [((foot[0] + 1.15 * math.cos(a), BED_Y + 0.24, foot[2] + 1.15 * math.sin(a)), (0, 1, 0))
                                  for a in (0.6, 2.2, 3.7, 5.3)], m["frame"], 0.2, 0.15))
    for s in (-1, 1):
        add(bar(f"bowl_arm{s}", (s * 1.5, py + 5.4, gz + 0.9), (s * 1.6, py + 5.4, pz - 2.0), 0.4, 0.7, m["frame"], edge=0.05))
    # The chest of ammunition.
    cx, cz, lid = 4.85, pz + 2.9, BED_Y + 2.2
    board(add, "chest", (cx - 1.25, BED_Y, cz - 2.2), (cx + 1.25, lid, cz + 2.2), m, rng, (0, 0, 1))
    for i in (-1, 0, 1):
        board(add, f"chest_lid{i}", (cx - 1.4, lid, cz + 1.55 * i - 0.75), (cx + 1.4, lid + 0.42, cz + 1.55 * i + 0.75), m, rng)
    for z in (cz - 1.55, cz + 1.55):
        add(box(f"chest_strap{z}", (cx - 1.5, BED_Y - 0.04, z - 0.32), (cx + 1.5, lid + 0.52, z + 0.32), m["frame"], 0.05))
    add(box("chest_hasp", (cx - 1.52, lid - 0.75, cz - 0.4), (cx - 1.2, lid + 0.3, cz + 0.4), m["iron"], 0.06))
    return parts


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

def wheel_shell(z, side, inner, radius):
    """A drum of shell round the axle at z, its axis across: own z runs outward from x inner, own angle 90 is up, 0 behind the wheel on the left."""
    st = [(0, radius - 0.25, -(radius - 0.25), radius - 0.25, 2.0), (2.2, radius, -radius, radius, 2.0),
          (4.2, radius - 0.15, -(radius - 0.15), radius - 0.15, 2.0), (5.6, radius - 0.35, -(radius - 0.35), radius - 0.35, 2.0)]
    return Placed(Body(st), (side * inner, HUB_Y, z), (0, 0, -side), (0, 1, 0))


def guard_irons(add, m, left, right):
    """What the front tyres' guards lie on: two irons a side from the shell, the outer ends of the rear ones at the heights left and right."""
    for s, low in ((1, left), (-1, right)):
        for z, y0, y1 in ((FRONT_Z + 0.25, 1.5, 1.75), (FRONT_Z - 3.4, 0.4, low)):
            x = abs(POD.at(z, flank(POD, z, y0, 1))[0])
            add(bar(f"guard_iron{s}{z}", (s * (x + 0.3), y0, z), (s * 10.4, y1, z), 0.7, 0.32, m["frame"], edge=0.05))


# The bed's walls: the flanks of another such shell, outside the stakes on the right and over the mudguard on the left.
WALLS = Body([(-22.0, 8.0, -5.0, 9.0, 2.6), (-17.0, 8.45, -5.0, 9.7, 2.6), (-9.0, 8.55, -5.0, 9.7, 2.6), (-2.4, 8.2, -5.0, 9.2, 2.6)])


def scrap(m):
    """Torn pieces of shell over what is hit first, laid on and cramped fast: the tear's right side, the front tyres, the driver's door and his end
    of the slit, the right stakes; an old plate on the left flank."""
    parts, rng = [], random.Random(14)
    add = parts.append
    over_hoop = Raised(POD, 1.25)
    shard(add, "tear", over_hoop, [(13.0, 106, 0.15), (18.5, 99, 0.3), (20.6, 121, 0.15), (18.7, 151, 0.25), (13.3, 157, 0.2)], 5, m)
    strap(add, "tear_strap", Raised(POD, 0.0),
          [(COLLAR_Z, 88, 0.72), (COLLAR_Z, 93, 0.8), (COLLAR_Z, 97, 1.28), (COLLAR_Z, 108, 1.3), (COLLAR_Z, 120, 1.3), (COLLAR_Z, 132, 1.3),
           (COLLAR_Z, 144, 1.3), (COLLAR_Z, 156, 1.3), (COLLAR_Z, 164, 1.25), (COLLAR_Z, 169, 0.8), (COLLAR_Z, 174, 0.72)], m, 0.95, 0.24, "frame")
    cramp(add, "tear_cramp", Raised(POD, lambda z, a: 1.2 if a < 158 else 0.0), (18.4, 146), (18.7, 170), m, 0.5)
    old, spots = patch("flank_plate", POD, (m["ochre"], m["iron"]), 9.0, 12.8, 3.7, 6.1, 1, 0.5, 0.42, 0.3)
    add(old)
    add(bolts("flank_bolts", lifted(spots, 0.02), m["frame"], 0.24, 0.18))
    # The front tyres: a shard on the left, a bent plate on the right, each on two irons from the collar's hoop and the sill.
    left = wheel_shell(FRONT_Z, 1, 7.1, 6.7)
    shard(add, "guard_left", left, [(0.2, 40, 0.1), (0.1, 126, 0.1), (2.6, 140, 0.3), (5.1, 114, 0.25), (5.3, 64, 0.2), (3.4, 35, 0.3)], 8, m)
    bent = [(-1.6, FRONT_Z + 5.7), (1.0, FRONT_Z + 4.1), (2.15, FRONT_Z + 1.2), (2.2, FRONT_Z - 2.2), (0.8, FRONT_Z - 4.6)]
    add(two_faced(grid("guard_right",
                       [[(-7.3, y, z) for y, z in bent], [(-10.6, y + 0.12, z) for y, z in bent], [(-11.9, y - 0.2, z) for y, z in bent]], m["plate"],
                       outward=(-9, -20, FRONT_Z)), m["iron"], 0.42, 0.1))
    guard_irons(add, m, 0.68, 1.05)
    # The driver's side: a sheet bolted to the door, a shard over the outer end of the slit.
    ends = ((0.35, 0.6), (0.2, 1.0), (0.2, 1.0), (0.2, 1.0), (0.45, 0.8))
    rows = [[door_at(0.35 + 4.75 * (a + (1 - a - b) * i / 6), 0.5 + 4.1 * j / 4 + 0.05 * i, 1.12 + 0.22 * math.sin(math.pi * i / 6) + rng.uniform(-0.05, 0.05)) for i in range(7)]
            for j, (a, b) in enumerate((q[0] * 0.3, (1 - q[1]) * 0.3) for q in ends)]
    add(two_faced(grid("door_sheet", rows, m["grey"], outward=door_at(2.7, 2.5, -20)), m["iron"], 0.34, 0.08))
    add(bolts("door_bolts", [(tuple(V(rows[j][i]) + DOOR_OUT * 0.02), tuple(DOOR_OUT)) for j, i in ((0, 1), (0, 5), (2, 0), (2, 6), (4, 1), (4, 5))], m["frame"], 0.26, 0.2))
    end = Raised(POD, 1.05)
    shard(add, "slit_end", end, [(8.3, 119, 0.0), (8.6, 137, 0.1), (10.4, 141, 0.2), (11.4, 132, 0.15), (11.2, 121, 0.2), (9.9, 116, 0.1)], 2, m)
    cramp(add, "slit_cramp", Raised(POD, lambda z, a: 1.0 if z > 8.4 else 0.92), (7.9, 128), (10.2, 128), m, 0.4)
    for x in (2.0, 3.7, 5.3):
        a, b = V(POD.at(8.2, over(POD, 8.2, x), 0.98)), V(POD.at(10.9 - 0.18 * x, over(POD, 10.9 - 0.18 * x, x), 0.35))
        add(bar(f"slit_bar{x}", tuple(a), tuple(b), 0.5, 0.26, m["frame"], up=(0, 1, 0.6), edge=0.05))
    # The bed's right side: a shard leant on the stakes.
    shard(add, "side", WALLS, [(-17.9, 180 - flank(WALLS, -17, 1.9, 1), 0.0), (-9.0, 180 - flank(WALLS, -9, 1.8, 1), 0.2),
                               (-8.0, 180 - flank(WALLS, -8, 4.4, 1), 0.4), (-10.2, 180 - flank(WALLS, -10, 6.0, 1), 0.5),
                               (-13.2, 180 - flank(WALLS, -13, 5.0, 1), 0.2), (-15.8, 180 - flank(WALLS, -15, 6.4, 1), 0.6),
                               (-18.3, 180 - flank(WALLS, -18, 4.6, 1), 0.3)], 9, m, step=1.1)
    for z, top in ((-9.4, 5.1), (-13.6, 4.7), (-17.0, 4.6)):
        strap(add, f"side_strap{z}", WALLS, [(z, 180 - flank(WALLS, z, y, 1), 0.02) for y in (1.5, 2.6, 3.7, top)], m, 0.8, 0.24, "frame")
    return parts


def plates(m):
    """Fitted plates of shell bound in iron: the flanks and the door clad, shutters on the slit and the window, a lid over the tear whose slots air the
    batteries, guards over the tyres and before the battery behind the cab, and the bed walled in between hoops."""
    parts, rng = [], random.Random(15)
    add = parts.append
    # The flanks between the hoops, over the mended place and through to the louvres; cut away where the turned tyres reach.
    side = Raised(POD, lambda z, a: 0.8 - 0.35 * min(1.0, max(0.0, (z - 10.6) / 1.4)))
    slots = [on_flank(POD, rounded([(z - 0.28, 0.6), (z + 0.28, 0.6), (z + 0.7, 3.2), (z + 0.14, 3.2)], 0.26, 3, 0.6), 1) for z in LOUVRES]
    fitted(add, "flank_left", side, on_flank(POD, [(8.95, -2.3), (11.7, -2.3), (13.5, -0.8), (15.1, -0.2), (15.15, 3.6), (13.2, 4.6), (9.2, 6.2)], 1), m, slots)
    fitted(add, "flank_right", Raised(POD, 0.5),
           on_flank(POD, [(8.95, -2.2), (11.2, -2.2), (12.6, -0.1), (13.1, 1.0), (12.5, 1.7), (11.9, 4.6), (9.2, 6.0)], -1), m)
    # The lid: down on the right, standing off on the left.
    def lift(z, a):
        t = min(1.0, max(0.0, (a - 108) / 56))
        return 2.05 - 1.25 * t * t * (3 - 2 * t)
    hood = Raised(POD, lift)
    bars = [[(17.9, a - 4.4), (21.1, a - 4.4), (21.1, a + 4.4), (17.9, a + 4.4)] for a in (70, 95, 122)]
    fitted(add, "hood", hood, [(17.05, 53), (22.2, 50), (22.4, 82), (21.6, 122), (20.2, 153), (17.05, 164)], m, [rounded(b, 0.4, 3, 0.8) for b in bars], 1.0)
    for z in (17.9, 19.5):
        strap(add, f"hood_hinge{z}", POD,
              [(z, 146, lift(z, 146) + 0.02), (z, 154, lift(z, 154) + 0.02), (z, 162, 0.85), (z, 170, 0.35), (z, 178, 0.12)], m, 0.8, 0.22, "frame")
    for z, a, foot in ((COLLAR_Z + 0.2, 57, 0.6), (COLLAR_Z + 0.2, 88, 0.6), (22.1, 57, -0.2), (22.0, 104, -0.2)):
        p, n = POD.at(z, a, foot), POD.normal(z, a)
        add(bar(f"hood_prop{z}{a}", p, tuple(V(p) + V(n) * (1.75 - foot)), 0.55, 0.55, m["frame"], up=(1, 0, 0.2), edge=0.06))
    # Shutters from the brow's hoop over the slit's ends: the driver looks out between them, the passenger through the slot.
    shut = Raised(POD, 1.1)
    slot = rounded(on_top(POD, [(9.55, 2.5), (9.35, 5.3), (9.95, 5.3), (10.15, 2.5)]), 0.2, 2, 2)
    fitted(add, "shutter_left", shut, on_top(POD, [(9.0, 1.4), (11.35, 1.3), (11.0, 4.6), (10.2, 6.7), (9.0, 7.2)]), m, [slot], 0.6)
    fitted(add, "shutter_right", shut, on_top(POD, [(9.0, -5.8), (11.5, -5.6), (11.4, -7.0), (10.2, -8.1), (9.0, -8.4)]), m, (), 0.6)
    for x, z1 in ((2.0, 11.0), (5.9, 10.3), (-6.5, 11.0)):
        a = over(POD, 9.0, x)
        strap(add, f"shutter_hinge{x}", POD, [(7.7, a, 1.0), (8.6, a, 1.12), (9.4, a, 1.14), (z1 - 0.3, a, 1.14)], m, 0.7, 0.2, "frame")
    window_ = Raised(POD, 0.95)
    slit = on_flank(POD, rounded([(2.3, 6.6), (5.0, 6.7), (5.0, 7.3), (2.3, 7.2)], 0.2, 2, 2), 1)
    fitted(add, "shutter_window", window_, on_flank(POD, [(1.2, 5.1), (6.1, 5.25), (6.3, 8.1), (1.5, 8.3)], 1), m, [slit], 0.6)
    # The door.
    clad = Placed(Body([(-3.0, 4.4, -6.0, 1.5, 2.4), (1.5, 4.5, -6.0, 1.75, 2.4), (6.2, 4.3, -6.0, 1.4, 2.4)]),
                  tuple(V(door_at(2.8, 0.0, 0.0)) + Vector((0.055, 0, 0))), tuple(DOOR_BACK), tuple(DOOR_OUT))
    peep = on_top(clad, rounded([(2.5, -1.3), (2.5, 1.3), (3.1, 1.3), (3.1, -1.3)], 0.2, 2, 2))
    fitted(add, "door", clad, on_top(clad, [(-2.2, -2.5), (-2.2, 2.4), (5.0, 2.5), (5.6, 0.0), (5.1, -2.6)]), m, [peep], 0.6)
    # Guards over the tyres.
    for name, z, s, inner, a0, a1 in (("front_left", FRONT_Z, 1, 7.1, 33, 146), ("front_right", FRONT_Z, -1, 7.3, 34, 147),
                                      ("rear_right", REAR_Z, -1, 8.3, 40, 140)):
        guard = wheel_shell(z, s, inner, 6.75)
        out = 5.3 if z > 0 else 4.2
        fitted(add, "guard_" + name, guard, [(0.1, a0), (out - 1.4, a0), (out, a0 + 10), (out, a1 - 10), (out - 1.4, a1), (0.1, a1)], m, (), 0.7, every=4)
    guard_irons(add, m, 0.68, 0.68)
    # The bed's walls, hooped as the head is.
    for s, name, z0, low in ((-1, "right", -7.3, 1.85), (1, "left", -3.2, 3.65)):
        corners = [(-21.3, low + 0.2), (z0, low), (z0, 6.6), (z0 - 1.2, 7.1), (-20.4, 7.0), (-21.3, 6.2)]
        plate = rounded([(z, a * 0.12) for z, a in on_flank(WALLS, corners, s)], 0.6, 3, 1.2)
        add(skin("wall_" + name, WALLS, sawn(WALLS, [(z, a / 0.12) for z, a in plate], 1.2), (), 0.42, (m["grey"], m["iron"]), 1.2, 0.6))
        for z in (-20.6, -14.0, z0 - 0.7):
            path = [(z, flank(WALLS, z, y, s)) for y in [low - 0.1 + (7.1 - low) * k / 6 for k in range(7)]]
            add(rim(f"wall_hoop{s}{z}", along(WALLS, path), lip(1.1, 0.42, 0.5), m["iron"], closed=False))
            add(bolts(f"wall_bolts{s}{z}", lifted(along(WALLS, path[1::2]), 0.41), m["frame"], 0.24, 0.18))
            post_x = 7.35 if s > 0 else 7.9
            add(bar(f"wall_iron{s}{z}", (s * post_x, 1.85 if s < 0 else 2.0, z), (s * (WALLS.station(z)[0] - 1.25), 6.4, z), 0.4, 0.8, m["frame"],
                    up=(1, 0, 0), edge=0.06))
    # The tail, hinged on its board.
    tail = Placed(Body([(0.8, 11.0, -8.0, 0.7, 2.2), (3.4, 11.2, -8.0, 0.95, 2.2), (6.4, 11.0, -8.0, 0.7, 2.2)]), (0, 0, BED_BACK - 0.35), (1, 0, 0),
                  (0, 0, -1))
    fitted(add, "tail", tail, on_top(tail, [(1.35, -6.9), (1.35, 6.9), (5.0, 6.9), (5.9, 5.4), (5.9, -5.4), (5.0, -6.9)]), m, (), 0.6, every=3)
    for x in (-4.9, 4.9):
        a = over(tail, 2.0, x)
        strap(add, f"tail_hinge{x}", tail, [(h, a, 0.05) for h in (0.95, 1.8, 3.0, 4.2)], m, 0.9, 0.24, "frame")
    # Before the battery behind the cab.
    add(hull("battery_plate", [(x, y, z) for x, y0, y1 in ((9.0, -5.3, -1.5), (9.45, -5.3, -1.5))
                               for z, cut in ((-8.4, 0.0), (-7.7, 0.7), (-3.7, 0.7), (-3.0, 0.0)) for y in (y0 + 0.7 - cut, y1 - 0.7 + cut)], m["plate"], 0.1))
    spots = [(y, SECOND[2] + dz) for y in (-4.7, -2.65) for dz in (-1.7, 1.7)]               # on the straps of its tray
    add(bolts("battery_plate_bolts", [((9.45, y, z), (1, 0, 0)) for y, z in spots], m["iron"], 0.24, 0.18))
    for y, z in spots:
        add(box(f"battery_plate_pad{y}{z}", (8.87, y - 0.25, z - 0.2), (9.05, y + 0.25, z + 0.2), m["frame"], 0))
    return parts
