"""What the Hog runs on: the half track, the full track, its wheels and links."""
import math

from common import formkit as fk
from common.blendkit import box, cylinder, hull, tube
from kits.yardkit import cham
from vehicles.hog.form import (BOGIE_RADIUS, BOGIE_SPREAD, BOGIE_Y, COWL_Z, FRONT_Z, FULL_IDLER, FULL_ROADS, FULL_SPROCKET, HALF_BOGIES, HALF_IDLER, HALF_ROADS,
                               HALF_SPROCKET, HULL_TOP, IDLER_RADIUS, LINK_LENGTH, LINK_THICK, NOSE_X, RAIL_X, ROAD_RADIUS, ROAD_Y, SPROCKET_RADIUS, TRACK_WHEEL_WIDTH,
                               TRACK_WIDTH, WHEEL_RADIUS, WHEEL_WIDTH, WHEEL_Y)
from vehicles.hog.plates import Yard


def track_frame(m, add, side, sprocket, idler, roads, road_y, tag):
    """One track unit's frame inboard of its belt: a girder from the idler to the sprocket hung off the tub, an axle stub out to each wheel."""
    x0, x1 = sorted((side * 7.55, side * 8.3))
    back, front = min(idler[0], sprocket[0]), max(idler[0], sprocket[0])
    add(box(f"girder{tag}{side}", (x0, -5.7, back + 0.5), (x1, -4.5, front - 0.5), m["dark"], 0.08))
    for i, (z, y) in enumerate((sprocket, idler)):
        add(hull(f"horn{tag}{side}{i}", [(x, yy, zz) for x in (x0 - 0.07, x1 + 0.07) for (yy, zz) in ((-5.8, z - 1.6), (-5.8, z + 1.6), (y + 0.9, z - 0.9),
                                                                                         (y + 0.9, z + 0.9), (-2.4, z - 1.6), (-2.4, z + 1.6))],
                 m["steel"], 0.08))
        add(cylinder(f"stub{tag}{side}{i}", (side * 9.3, y, z), 0.55, 2.4, m["dark"], axis="x", segments=10, bevel=0.05))
    for i, z in enumerate(roads):
        add(cylinder(f"axle{tag}{side}{i}", (side * 9.3, road_y, z), 0.45, 2.4, m["dark"], axis="x", segments=10, bevel=0.05))
        add(box(f"drop{tag}{side}{i}", (x0 + 0.05, road_y - 0.6, z - 0.7), (x1 - 0.05, -5.6, z + 0.7), m["steel"], 0.06))
    n = max(2, int((front - back) / 9))
    for i in range(n + 1):
        z = back + 2.0 + i * (front - back - 4.0) / n
        add(tube(f"hang{tag}{side}{i}", [(side * 7.9, -4.6, z), (side * 7.9, HULL_TOP + 1.0, z)], 0.28, m["dark"]))


def build_halftrack(m):
    """The stock running gear's fixed parts: the forged front axle on two leaf springs with its tie rod and the mudguards over the front wheels (the
    left one bent, the right one a piece of a ribbed drum); each rear unit's frame, the cheek plates of its two bogies outside the road wheels and
    the yoke they hang from, and a guard of two lapped lengths over its track."""
    parts = []
    y = Yard(parts.append, 11)
    wy, z = WHEEL_Y, FRONT_Z
    y.beam("beam", [(-9.0, wy, z), (-5.0, wy - 0.25, z), (5.0, wy - 0.25, z), (9.0, wy, z)], (1.3, 1.4, 0.4), m["iron"], 0.18)
    y.pipe("tie_rod", [(-8.8, wy - 0.2, z - 1.9), (8.8, wy - 0.2, z - 1.9)], 0.26, m["steel"], sides=6)
    dark = {"dark": m["black"], "steel": m["iron"]}
    for side in (-1, 1):
        sx = side * 6.0
        for k, (half, dy) in enumerate(((4.8, 1.0), (3.6, 1.5), (2.3, 2.0))):
            y.block(f"leaf{side}{k}", (sx - 0.6, wy + dy - 0.46, z - half), (sx + 0.6, wy + dy, z + half), m["steel"], 0.08)
        y.block(f"clamp{side}", (sx - 0.8, wy + 0.3, z - 0.8), (sx + 0.8, wy + 2.4, z + 0.8), m["black"], 0.15)
        for end in (-1, 1):
            y.beam(f"hanger{side}{end}", [(sx, wy + 0.6, z + end * 4.6), (side * (NOSE_X - 0.1), -2.2, z + end * 4.6)], (0.7, 0.5), m["black"], 0.08)
        y.turned(f"knuckle{side}", (side * 8.9, wy - 0.95, z), (0, 1, 0), [(0, 0.5), (0.15, 0.8), (1.75, 0.8), (1.9, 0.5)], m["black"], 10)
        # The mudguard round the wheel, clear of it at the end of its spring (1.08 over its rest), a flat tail running back to the cab's step, two stays
        # to the chassis.
        r = WHEEL_RADIUS + 1.1
        x0, x1 = sorted((side * 8.2, side * 12.9))
        mat = m["steel"] if side > 0 else m["rust"]
        low = 34 if side > 0 else 22
        y.arch(f"fender{side}", x0, x1, z, wy, r, low, 152, 0.5, mat, dents=((low, 12.4, 3.4, 0.5),) if side > 0 else (), torn=0.0 if side > 0 else 0.9)
        rim = [math.radians(low + 4 + (150 - low - 4) * i / 8) for i in range(9)]
        y.beam(f"fender_lip{side}", [(side * 12.95, wy + (r + 0.12) * math.sin(a), z + (r + 0.12) * math.cos(a)) for a in rim[1 if side > 0 else 0:]], (0.5, 1.0, 0.3), m["iron"], 0.1,
               up=(side, 0, 0))
        if side < 0:
            for a in (40, 84, 128):
                t = math.radians(a)
                y.beam(f"fender_rib{a}", [(px, wy + (r + 0.62) * math.sin(t), z + (r + 0.62) * math.cos(t)) for px in (x0 + 0.3, x1 - 0.2)], (0.95, 0.5, 0.4), m["iron"], 0.1,
                       up=(0, math.sin(t), math.cos(t)))
        za, ya = z + r * math.cos(math.radians(150)), wy + r * math.sin(math.radians(150))
        y.wedge(f"fender_tail{side}", [(x, h, zz) for x in (x0 + 0.1, x1 - 0.1) for (h, zz) in ((ya - 0.1, za), (ya + 0.45, za - 0.1), (-2.0, COWL_Z + 0.6), (-1.45, COWL_Z + 0.5))], m["iron"], 0.12)
        for dz in (-2.5, 3.0):
            y.beam(f"fender_stay{side}{dz}", [(side * (RAIL_X + 0.4), -0.1, z + dz), (side * 8.6, wy + r * 0.92, z + dz * 0.6)], (0.55, 0.4), m["black"], 0.07, up=(0, 0, 1))
        track_frame(dark, parts.append, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, BOGIE_Y, "h")
        # Each bogie's cheek plate outside its two road wheels, forged with a boss at each hub and at its pivot.
        out, ox, by, w = "+x" if side > 0 else "-x", side * 12.62, BOGIE_Y, BOGIE_SPREAD
        for i, bz in enumerate(HALF_BOGIES):
            cheek = [(bz + dz, by + dy) for dz, dy in ((-3.5, -0.35), (-2.9, -1.0), (-1.5, -1.0), (-0.8, -0.35), (0.8, -0.35), (1.5, -1.0), (2.9, -1.0), (3.5, -0.35), (3.5, 0.3), (2.8, 0.95),
                                                       (1.3, 1.9), (-1.3, 1.9), (-2.8, 0.95), (-3.5, 0.3))]
            y.wall(f"bogie{side}{i}", out, ox, cheek, 0.62, m["iron"], bevel=0.2)
            for dz, dy, br in ((-w, 0, 0.72), (w, 0, 0.72), (0, 1.05, 0.62)):
                y.turned(f"boss{side}{i}{dz}", (ox + side * 0.55, by + dy, bz + dz), (side, 0, 0), [(0, br), (0.3, br), (0.45, br * 0.72)], m["steel"], 9)
        # The yoke the two bogies hang from, off the guard.
        mid = (HALF_BOGIES[0] + HALF_BOGIES[1]) / 2
        for i, bz in enumerate(HALF_BOGIES):
            y.beam(f"yoke{side}{i}", [(ox + side * 0.85, by + 1.0, bz), (ox + side * 0.75, -3.0, mid + (bz - mid) * 0.14)], (0.55, 0.95, 0.3), m["steel"], 0.12, up=(0, 1, 0.2))
        y.block(f"yoke_post{side}", (min(ox, ox + side * 1.2), -4.0, mid - 0.9), (max(ox, ox + side * 1.2), -0.9, mid + 0.9), m["black"], 0.2)
        # The guard: two lengths, one lapped over the other, each with its own turned down end; on the left the front one is torn short.
        x0, x1 = sorted((side * 8.3, side * 13.0))
        front, lap = (-1.0, -15.0) if side < 0 else (-5.6, -15.6)
        fore = cham(x0, lap - 0.8, x1, front, 0) if side < 0 else [(8.3, lap - 0.8), (13.0, lap - 0.8), (13.0, -7.0), (11.6, -6.1), (10.6, -7.4), (9.4, -5.4), (8.3, -6.4)]
        y.wall(f"guard_front{side}", "+y", -1.0, fore, 0.6, m["steel"] if side < 0 else m["skin"], warp=0.08, dents=[(x1 if side > 0 else x0, front - 5, 4.0, -0.45)])
        y.wall(f"guard_back{side}", "+y", -0.75, cham(x0 + 0.05, -30.1, x1 - 0.05, lap, 0), 0.6, m["iron"] if side < 0 else m["steel"], warp=0.08)
        y.bolts(f"guard_bolts{side}", [(side * 12.0, -0.15, lap - 0.55)], (0, 1, 0), m["black"], 0.38)
        y.wedge(f"guard_tail{side}", [(x, h, zz) for x in (x0 + 0.1, x1 - 0.1) for (h, zz) in ((-0.92, -29.9), (-0.32, -29.9), (-2.82, -31.6), (-2.32, -31.9))], m["iron"] if side < 0 else m["steel"], 0.12)
        if side < 0:
            y.wedge(f"guard_nose{side}", [(x, h, zz) for x in (x0, x1) for (h, zz) in ((-1.0, -1.1), (-0.4, -1.1), (-2.5, 0.7), (-2.05, 1.05))], m["steel"], 0.12)
        y.beam(f"guard_lip{side}", [(side * 13.0, -0.95, lap + 0.2 if side < 0 else -7.0), (side * 13.0, -0.95, -30.0)] if side > 0 else [(side * 13.0, -0.95, -1.2), (side * 13.0, -0.95, -30.0)],
               (0.55, 1.15, 0.2), m["iron"], 0.12)
    return parts


def build_fulltrack(m):
    """The full-track gear's fixed parts, in the half-track's manner: each long track's frame, a carrier along it outside its road wheels hung from
    the guard, a forged arm from it down to each hub; a guard of three lapped lengths that bends down over the sprocket, stayed to the chassis
    rail; a belly box and a sloped plate where the front axle was."""
    parts = []
    y = Yard(parts.append, 12)
    dark = {"dark": m["black"], "steel": m["iron"]}
    for side in (-1, 1):
        out, ox = "+x" if side > 0 else "-x", side * 12.62
        track_frame(dark, parts.append, side, FULL_SPROCKET, FULL_IDLER, FULL_ROADS, ROAD_Y, "f")
        carrier = -3.0
        for k, (za, zb, mat) in enumerate(((-25.4, -3.7, "iron"), (-3.5, 21.6, "iron"))):
            y.beam(f"carrier{side}{k}", [(side * 13.0, carrier, za), (side * 13.0, carrier, zb)], (0.6, 1.35, 0.25), m[mat], 0.14)
        y.wall(f"carrier_splice{side}", out, side * 13.3, cham(-5.6, carrier - 0.55, -1.6, carrier + 0.55, 0.2), 0.35, m["steel"], 0.1)
        y.bolts(f"carrier_bolts{side}", [(side * 13.65, carrier, z) for z in (-4.8, -2.4)], (side, 0, 0), m["black"], 0.36)
        for i, z in enumerate(FULL_ROADS):
            arm = [(z - 0.95, ROAD_Y - 0.1), (z - 0.6, ROAD_Y - 0.85), (z + 0.6, ROAD_Y - 0.85), (z + 1.0, ROAD_Y - 0.2), (z + 3.6, carrier - 0.75), (z + 3.75, carrier + 0.35), (z + 3.1, carrier + 0.75),
                   (z + 2.2, carrier + 0.45), (z - 0.4, ROAD_Y + 0.9)]
            y.wall(f"arm{side}{i}", out, ox, arm, 0.62, m["steel"] if i in (1, 4) else m["iron"], bevel=0.18)
            for h, dz, r in ((ROAD_Y, 0.0, 0.78), (carrier, 2.95, 0.66)):
                y.turned(f"arm_boss{side}{i}{dz}", (ox + side * (0.55 if dz == 0 else 0.95), h, z + dz), (side, 0, 0), [(0, r), (0.3, r), (0.45, r * 0.72)], m["steel"], 9)
        for i, z in enumerate((-24.4, -9.0, 5.6, 14.6, 20.8)):
            y.block(f"carrier_post{side}{i}", (min(ox + side * 0.05, ox + side * 0.75), carrier + 0.4, z - 0.55), (max(ox + side * 0.05, ox + side * 0.75), -0.5, z + 0.55), m["black"], 0.14)
        # The guard: three lengths, each lapped over the one ahead of it, the first bent down over the sprocket.
        x0, x1 = sorted((side * 8.3, side * 13.0))
        top = -0.85
        r = top - FULL_SPROCKET[1]
        y.arch(f"guard_nose{side}", x0, x1, FULL_SPROCKET[0], FULL_SPROCKET[1], r, 48, 90, 0.5, m["steel"] if side < 0 else m["iron"], steps=5)
        for k, (za, zb, mat, lap) in enumerate(((8.8, 26.6, "iron" if side > 0 else "steel", 0.0), (-10.4, 9.8, "steel" if side > 0 else "iron", 0.17), (-30.1, -9.4, "iron", 0.34))):
            y.wall(f"guard{side}{k}", "+y", top + lap - 0.02 * k, cham(x0 + 0.08 * k, za, x1 - 0.08 * k, zb, 0), 0.5, m[mat], warp=0.05, dents=[(x1 if side > 0 else x0, (za + zb) / 2, 4.0, -0.35)] if k == 0 else ())
            y.bolts(f"guard_bolts{side}{k}", [(side * 12.1, top + lap + 0.48, (za if k == 0 else zb) + (1.2 if k == 0 else -0.55))], (0, 1, 0), m["black"], 0.36)
        y.wedge(f"guard_tail{side}", [(x, h, z) for x in (x0 + 0.1, x1 - 0.1) for (h, z) in ((-0.92, -29.9), (-0.32, -29.9), (-2.82, -31.6), (-2.32, -31.9))], m["steel"], 0.12)
        y.beam(f"guard_lip{side}", [(side * 13.0, -0.85, 26.2), (side * 13.0, -0.85, -30.0)], (0.55, 1.15, 0.2), m["iron"], 0.12)
        for dz in (17.4, 25.6):
            y.beam(f"guard_stay{side}{dz}", [(side * (RAIL_X + 0.4), 0.0, dz), (side * 8.7, -0.5, dz)], (0.6, 0.45), m["black"], 0.08, up=(0, 0, 1))
    # Between them, under the engine: the belly box and the plate down its front, two lapped pieces with the big bolts that hold them.
    e = 7.3
    y.wedge("belly", [(x, h, z) for x in (-e, e) for (h, z) in ((-4.3, COWL_Z - 1.0), (-4.3, 26.4), (HULL_TOP - 0.3, COWL_Z - 1.0), (HULL_TOP - 0.3, 29.0))], m["iron"], 0.25)
    slope = (0, 3.3, 2.65)
    y.slab("glacis", (0, -4.35, 26.4), (1, 0, 0), slope, cham(-e, 0, 0.8, 4.2, (0.8, 0, 0, 0)), 0.5, m["steel"], 0.14, warp=0.06)
    y.slab("glacis_lap", (0, -4.35, 26.4), (1, 0, 0), slope, cham(0.2, 0.15, e, 4.35, (0, 0.8, 0, 0)), 0.72, m["iron"], 0.14, warp=0.06)
    return parts


def build_wheel(m):
    """The front wheel centred on the origin, its axle along x, the same on both faces: a heavy tyre with worn lugs on a dished rim, a forged six-cornered
    plate with its bolts over the hub."""
    parts = []
    y = Yard(parts.append, 21)
    half, r = WHEEL_WIDTH / 2, WHEEL_RADIUS
    y.turned("tyre", (0, 0, 0), (1, 0, 0), [(-half + 0.35, 2.85), (-half, 3.2), (-half, 3.75), (-half + 0.35, r - 0.32), (half - 0.35, r - 0.32), (half, 3.75), (half, 3.2), (half - 0.35, 2.85)],
             m["tyre"], 30)
    n = 15
    for i in range(n):
        for side in (-1, 1):
            a = math.tau * (i + (0.25 if side > 0 else -0.25)) / n
            pts = []
            for x, da in ((side * (half + 0.12), 0.0), (side * 0.12, 0.5 * side)):
                for t in (-0.3, 0.3):
                    for rr in (r - 0.42, r - 0.02 - (0.12 if abs(x) > 1 else 0)):
                        b = a + (da + t) / r
                        pts.append((x, math.cos(b) * rr, math.sin(b) * rr))
            y.wedge(f"lug{side}{i}", pts, m["tyre"], 0)
    for side in (-1, 1):
        y.turned(f"rim{side}", (0, 0, 0), (side, 0, 0), [(half - 0.75, 0.5), (half - 0.75, 1.9), (half - 0.45, 2.35), (half + 0.02, 2.5), (half + 0.12, 2.75), (half + 0.05, 3.0), (half - 0.4, 3.0)],
                 m["iron"], 24)
        hexagon = [(math.cos(math.tau * k / 6) * 1.95, math.sin(math.tau * k / 6) * 1.95) for k in range(6)]
        y.slab(f"plate{side}", (side * (half - 0.8), 0, 0), (0, 0, -side), (0, 1, 0), hexagon, 0.5, m["steel"], 0.14)
        y.bolts(f"nuts{side}", [(side * (half - 0.3), math.cos(math.tau * k / 3 + 0.52) * 1.38, math.sin(math.tau * k / 3 + 0.52) * 1.38) for k in range(3)], (side, 0, 0), m["black"], 0.4, 0.3)
        y.turned(f"hub{side}", (0, 0, 0), (side, 0, 0), [(half - 0.5, 0.85), (half + 0.15, 0.8), (half + 0.4, 0.5)], m["black"], 10)
    return parts


def rolled(m, name, radius, width, dish, mat, segments=20):
    """A track's wheel turned in one piece on the origin, its axle along x, the same from both sides: two broad rims with a gap for the belt's middle
    between them, dished in to a hub."""
    y = Yard([].append, 31)
    h = width / 2
    one = [(h + 0.05, 0.62), (h - 0.1, 0.9), (h - 0.3 - dish, 1.05), (h - 0.2 - dish, radius - 0.72), (h - 0.05, radius - 0.5), (h, radius - 0.16), (h - 0.16, radius), (0.62, radius), (0.42, radius - 0.2),
           (0.42, radius - 0.75)]
    profile = [(-t, r) for t, r in one] + [(t, r) for t, r in one[::-1]]
    return [y.turned(name, (0, 0, 0), (1, 0, 0), profile, mat, segments)]


def pits(m, name, radius, width, dish, holes, at, size):
    """The holes through a track wheel's dish, dark on both faces."""
    y = Yard([].append, 32)
    out = []
    for side in (-1, 1):
        for i in range(holes):
            a = math.tau * (i + 0.5) / holes
            out.append(y.turned(f"{name}_pit{side}{i}", (side * (width / 2 - 0.27 - dish), math.cos(a) * at, math.sin(a) * at), (side, 0, 0), [(0, size), (0.06, size * 0.96)], m["pit"], 7))
    return out


def build_bogiewheel(m):
    return rolled(m, "bogie", BOGIE_RADIUS, TRACK_WHEEL_WIDTH, 0.1, m["iron"], 18)


def build_roadwheel(m):
    return rolled(m, "road", ROAD_RADIUS, TRACK_WHEEL_WIDTH, 0.18, m["iron"], 20) + pits(m, "road", ROAD_RADIUS, TRACK_WHEEL_WIDTH, 0.18, 5, 1.32, 0.34)


def build_idler(m):
    return rolled(m, "idler", IDLER_RADIUS, TRACK_WHEEL_WIDTH, 0.25, m["iron"], 22) + pits(m, "idler", IDLER_RADIUS, TRACK_WHEEL_WIDTH, 0.25, 5, 1.55, 0.42)


def build_sprocket(m):
    """The sprocket: the idler's make with a ring of worn teeth between the belt's links on each rim."""
    parts = rolled(m, "sprocket", SPROCKET_RADIUS - 0.35, TRACK_WHEEL_WIDTH, 0.2, m["iron"], 22) + pits(m, "sprocket", SPROCKET_RADIUS, TRACK_WHEEL_WIDTH, 0.2, 6, 1.62, 0.4)
    y = Yard(parts.append, 33)
    n, r = 13, SPROCKET_RADIUS
    for i in range(n):
        a = math.tau * i / n
        for side in (-1, 1):
            pts = [(side * x, math.cos(a + t / rr) * rr, math.sin(a + t / rr) * rr) for x in (0.7, 1.3) for t, rr in ((-0.42, r - 0.55), (0.42, r - 0.55), (-0.2, r + 0.05), (0.2, r + 0.05))]
            y.wedge(f"tooth{side}{i}", pts, m["steel"], 0)
    return parts


def track_link(y, m, name, to):
    """A link of the belt, to(x, h, z) the game point of a point of it (across, outward from the belt's line, along it): a cast shoe, its ends cut away, a
    worn grouser standing on it, the hinge pin's ends at its sides."""
    half, k = TRACK_WIDTH / 2, LINK_LENGTH / 2
    y.wedge(f"{name}_shoe", [to(*p) for p in ((-half, 0.0, -k + 0.02), (half, 0.0, -k + 0.02), (-half, 0.0, k - 0.02), (half, 0.0, k - 0.02), (-half + 0.35, 0.4, -k + 0.1), (half - 0.35, 0.4, -k + 0.1),
                                               (-half + 0.35, 0.4, k - 0.1), (half - 0.35, 0.4, k - 0.1))], m["black"], 0.06, shade=(0.95, 1.0))
    y.wedge(f"{name}_grouser", [to(x * s, h, z) for s in (-1, 1) for x, h, z in ((half - 0.1, 0.25, -0.34), (half - 0.1, 0.25, 0.34), (half - 0.3, LINK_THICK, -0.2), (half - 0.3, LINK_THICK, 0.2))],
            m["steel"], 0.07, shade=(0.95, 1.0))
    y.tone(fk.pipe(f"{name}_pin", [to(-half - 0.1, 0.18, k - 0.1), to(half + 0.1, 0.18, k - 0.1)], 0.17, m["iron"], sides=5))


def build_link(m):
    """One link of the belt, its origin on the belt's line (its inner face), its outer face toward y."""
    parts = []
    track_link(Yard(parts.append, 41), m, "link", lambda x, h, z: (x, h, z))
    return parts
