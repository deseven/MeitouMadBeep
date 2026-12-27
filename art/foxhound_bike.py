"""The Foxhound itself, without what its slots bolt on (build_foxhound.py): a plain motorcycle out of few, heavy parts. One forged bar is its
backbone, from a knuckle round the steering head to the rack; on the bar lies its tank, a sawn-off bottle with the paint still on, in two iron
hoops; under it, on two bearers in an open cradle of tube, stands whatever engine it has, held to the bar by two pairs of links. Its saddle is
hides laced over a board on two packs of leaf springs, its mudguards thick old plate folded round the wheels, its headlamp sits deep in a
thick-walled cup between two forged links. The fork's legs are forged round the axle, the bars one bent rod, the exhaust one thick pipe on
the left: the right side is the shaft's and the sidecar's, whose eyes stand on the frame. Longer forks set the wheels lower, and with them what
holds them: the fork's legs (build_legs) and the swing arm (build_arm).

Units, axes and origin as in build_foxhound.py. The rider's hands and feet are where the pose has them (build_poses.py, FOXHOUND_SEAT): the
bars' grips lie under the palms (GRIP_IN to GRIP_OUT), the steps under the soles (STEP_TOP).
"""
import math
import random

import bmesh
from mathutils import Vector

import formkit as fk
from blendkit import B, box, cylinder, hull, mesh_object, tiled_material, tube

GROUND = -6.5
FRONT_AXLE, REAR_AXLE = (0.0, -3.1, 7.4), (0.0, -3.1, -7.0)
AXLE_Y = FRONT_AXLE[1]
# The saddle's top and middle.
SADDLE = (0.0, 1.7, -2.5)
# The bars' grips, from the inner end to the outer (+-x): the fingers' line runs back by 28 degrees.
GRIP_IN, GRIP_OUT = (1.25, 4.43, 4.05), (2.95, 4.43, 3.15)
# The steps' upper face, the middle of their length, and how far out their irons rise: between the widest engine and the pipes beside it.
STEP_TOP, STEP_Z, STEP_BEND = -3.6, -0.3, 2.04
# The headlamp's mouth, facing +z.
LAMP = (0.0, 3.4, 8.0)
# The mudguards stand clear of a tyre that has risen this much and a little more: the wheels move under them on every bump.
GUARD_LIFT = 0.45
# Where the engines' undersides stand: the bearers' top, and their two places along z.
BEARER_TOP, BEARERS = -4.4, (0.55, 2.35)
# The exhaust: the mouth that takes the engine's own pipe, and its open end.
PIPE_MOUTH, PIPE_END = (2.42, -4.02, -3.35), (2.42, -3.55, -9.75)
# The fork's legs (+-FORK_X) run from the front axle up and back to FORK_TOP (y, z); the steering head (in the body) stands HEAD_BACK
# behind their line. So far apart for the wheel, which turns upright between them while they turn with the raked head.
FORK_X, FORK_TOP, HEAD_BACK = 1.55, (4.0, 5.5), 0.5
FORK_LENGTH = math.hypot(FORK_TOP[0] - AXLE_Y, FRONT_AXLE[2] - FORK_TOP[1])
FORK_WAY = (0.0, (FORK_TOP[0] - AXLE_Y) / FORK_LENGTH, (FORK_TOP[1] - FRONT_AXLE[2]) / FORK_LENGTH)
# The swing arm's pins behind the seat tubes' feet (y, z): so far under the axle that the arm leans as much up on the stock forks as down on the
# longest, and the axle comes down straight between.
ARM_PIN = (-3.76, -3.55)
# The rear springs' boxes on the frame (|x|, z), their mouths' height, and how far the rods lean ahead in them on the stock forks (degrees): half of
# what the arm turns them back.
STRUT_X, STRUT_Z, STRUT_MOUTH, STRUT_LEAN = 1.5, -6.97, -2.75, 11.5


def materials():
    """Dark iron and dull steel, one worn white bottle with an ochre band, hide, timber and dusty cloth. The steels are the game's speckled
    grey paint darkened, with the taupe walls' brushed relief: that plate's own picture has no alpha and would shine like chrome."""
    grey = lambda name, tile, tint, rough=0.65, metal=0.4: tiled_material(name, "BoneLoop_DIF_WHITE_HI.dds", tile, "wallbasic01_n_HI.dds", rough=rough, metal=metal, tint=tint)
    rust = lambda name, tile, tint: tiled_material(name, "BoneLoop_DIF_WHITE_HI.dds", tile, "BoneLoop_NML.dds", rough=0.8, metal=0.3, tint=tint)
    hide = lambda name, tile, tint: tiled_material(name, "Leatheresque_DIF.dds", tile, "Leatheresque_NML.dds", rough=0.9, tint=tint)
    return {
        "iron": grey("Iron", 9, (0.30, 0.315, 0.325)),
        "bare": grey("Bare", 7, (0.60, 0.62, 0.63), 0.55, 0.5),
        "sheet": grey("OldPlate", 10, (0.56, 0.565, 0.55), 0.7, 0.3),
        # What is forged, and what gets hot: the same speckled grey browned, with the wrecks' scaled relief. Their own dark rust shows as orange cracks up close.
        "forged": rust("Forged", 8, (0.30, 0.29, 0.28)),
        "burnt": rust("Burnt", 7, (0.24, 0.235, 0.24)),
        "bottle": tiled_material("BottlePaint", "Scratch_C_13.dds", 8, "Scratch_C_13_n.dds", rough=0.75, tint=(0.57, 0.545, 0.485)),
        "band": tiled_material("BottleBand", "Severe_C_25.dds", 9, "Severe_C_25_n.dds", rough=0.75, tint=(0.60, 0.50, 0.52)),
        "hide_dark": hide("HideDark", 6, (0.46, 0.43, 0.47)),
        "hide_pale": hide("HidePale", 5, (0.66, 0.61, 0.64)),
        "strap": hide("StrapHide", 5, (0.36, 0.31, 0.33)),
        "thong": tiled_material("Thong", "Tiling_Cloth_diffuse.dds", 6, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.46, 0.46, 0.46)),
        "canvas": tiled_material("Bedroll", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.37, 0.375, 0.37)),
        "post": tiled_material("SawnTimber", "OldTimber_DIF.dds", 12, "OldTimber_NML.dds", rough=0.8, tint=(0.70, 0.67, 0.62)),
        "gaiter": hide("GaiterHide", 5, (0.27, 0.25, 0.27)),
        "black": tiled_material("Black", "basicGate.dds", 6, "basicGate_n.dds", rough=0.95, tint=(0.05, 0.05, 0.05)),
        "lens": tiled_material("Lens", "HarpoonLight_DIF.dds", 10, "HarpoonLight_NML.dds", rough=0.3, tint=(0.66, 0.63, 0.55)),
    }


# --- helpers ------------------------------------------------------------------------------------------------------------------------------

def on_arc(centre, x, r, a):
    """The game point at x across, r from a wheel's axle at centre, a degrees round it (0 ahead, 90 up)."""
    a = math.radians(a)
    return (x, centre[1] + r * math.sin(a), centre[2] + r * math.cos(a))


def loft(name, rings, mat):
    """A solid through rings of game points (each a closed loop of the same count)."""
    bm = bmesh.new()
    vs = [[bm.verts.new(B(p)) for p in ring] for ring in rings]
    n = len(rings[0])
    for a, b in zip(vs, vs[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(vs[0])
    bm.faces.new(vs[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def between(stations, steps):
    """The stations (tuples of numbers) with steps - 1 more put between each pair of them, on a smooth curve through all of them."""
    out = []
    for i in range(len(stations) - 1):
        p0, p1, p2, p3 = (stations[max(0, min(len(stations) - 1, k))] for k in (i - 1, i, i + 1, i + 2))
        for j in range(steps):
            t = j / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out + [tuple(stations[-1])]


def forging(name, stations, mat, steps=3, chamfer=0.38):
    """A forged bar in the bike's middle plane through stations (z, y, half width, half height): eight-sided, its corners cut by chamfer (a
    share of the smaller half), swelling and thinning as its stations say."""
    st = between(stations, steps)
    rings = []
    for i, (z, y, w, h) in enumerate(st):
        (z0, y0, *_), (z1, y1, *_) = st[max(0, i - 1)], st[min(len(st) - 1, i + 1)]
        n = math.hypot(z1 - z0, y1 - y0)
        up = (-(z1 - z0) / n, (y1 - y0) / n)   # (y, z) square to the way, upward for a bar running back
        c = chamfer * min(w, h)
        rings.append([(dx, y + up[0] * dh, z + up[1] * dh) for dx, dh in ((w - c, h), (c - w, h), (-w, h - c), (-w, c - h), (c - w, -h), (w - c, -h),
                                                                         (w, c - h), (w, h - c))])
    return loft(name, rings, mat)


def beam(name, stations, mat, up=(0, 1, 0), chamfer=0.36):
    """A forged beam through stations (game point, half width, half height), eight-sided, height along up."""
    pts, rings, upv = [Vector(p) for p, _, _ in stations], [], Vector(up)
    for i, (p, w, h) in enumerate(stations):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = d.cross(upv).normalized()
        top = side.cross(d)
        c = chamfer * min(w, h)
        rings.append([tuple(pts[i] + side * x + top * y) for x, y in ((w - c, h), (c - w, h), (-w, h - c), (-w, c - h), (c - w, -h), (w - c, -h), (w, c - h), (w, h - c))])
    return loft(name, rings, mat)


def oval(name, foot, way, stations, mat, sides=10):
    """A forged column from foot along way (square to x) through stations: how far along, half its width along x and square to it, how far ahead of
    the line it stands there."""
    p, w = Vector(foot), Vector(way).normalized()
    fore = Vector((1, 0, 0)).cross(w)
    turn = [math.tau * (i + 0.5) / sides for i in range(sides)]
    return loft(name, [[tuple(p + w * t + fore * (ahead + deep * math.sin(a)) + Vector((wide * math.cos(a), 0, 0))) for a in turn] for t, wide, deep, ahead in stations], mat)


def ring(name, centre, axis, t0, t1, r0, r1, mat, segments=16, edge=0.05):
    """A flat iron hoop round an axis through centre, from t0 to t1 along it, r0 its inner radius (inside what it holds) and r1 its outer one."""
    return fk.revolve(name, centre, axis, [(t0, r0), (t0, r1 - edge), (t0 + edge, r1), (t1 - edge, r1), (t1, r1 - edge), (t1, r0)], mat, segments, caps=False)


def bent_plate(name, centre, stations, mat, thick=0.28):
    """A piece of thick old plate folded over the wheel at centre: stations (degrees round it, 0 ahead and 90 up, the radius of its outer
    face, half width, how far its edges are beaten down, its thickness where it isn't thick), flat between them."""
    rings = []
    full = thick
    for a, r, w, drop, *own in stations:
        thick = own[0] if own else full
        k = 0.24 if drop > 0.15 else 0.05
        outer = [(-w, r - drop), (-w + k, r), (w - k, r), (w, r - drop)]
        inner = [(w - thick * 0.8, r - max(drop, thick)), (w - k - thick * 0.35, r - thick), (k + thick * 0.35 - w, r - thick), (thick * 0.8 - w, r - max(drop, thick))]
        rings.append([on_arc(centre, centre[0] + dx, rr, a) for dx, rr in outer + inner])
    return loft(name, rings, mat)


def link(name, x0, x1, a, ra, b, rb, mat, bevel=0.0, sides=8):
    """A forged link across x0..x1: an eye of radius ra at a (y, z) drawn over into one of rb at b."""
    return fk.bevel(hull(name, [(x, y + r * math.sin(t), z + r * math.cos(t)) for x in (x0, x1) for (y, z), r in ((a, ra), (b, rb)) for t in (math.tau * i / sides for i in range(sides))],
                         mat, 0.0), bevel, 1)


def eye(add, name, at, foot, m):
    """One of the sidecar's eyes on the frame: a short forged neck from foot on a tube, a thick ring round z at its end."""
    add(fk.revolve(f"{name}_ring", at, (0, 0, 1), [(-0.17, 0.15), (-0.17, 0.33), (-0.12, 0.38), (0.12, 0.38), (0.17, 0.33), (0.17, 0.15)], m["forged"], 10, caps=False))
    d = (Vector(at) - Vector(foot)).normalized()
    add(fk.bar(f"{name}_neck", foot, tuple(Vector(at) - d * 0.2), 0.3, 0.42, m["forged"], up=(0, 1, 0) if abs(d.y) < 0.8 else (0, 0, 1), edge=0.05))


def fork_z(y):
    """The fork legs' line: z at the height y."""
    return FRONT_AXLE[2] - (y - AXLE_Y) * (FRONT_AXLE[2] - FORK_TOP[1]) / (FORK_TOP[0] - AXLE_Y)


def head(y):
    """The steering head's line."""
    return (0.0, y, fork_z(y) - HEAD_BACK)


# --- the frame ----------------------------------------------------------------------------------------------------------------------------

# Where the frame's tubes meet (|x|, y, z): on the backbone's boss under the saddle's back, at the lower rails' back; how far out the rear axle's
# eyes are.
SEAT_NODE, LOW_NODE, EYE_X = (1.0, 0.4, -3.5), (1.2, -4.25, -3.3), 1.45
# The lower rails: wide enough apart for a car engine's sump and a fan between them.
RAIL_X, RAIL_Y = 1.27, -4.3
# The eyes on the right that a sidecar hangs on, their holes along z: under the tank's front, and two low enough to pass under the engines' pipes.
EYES = ((-1.5, 0.3, 4.45), (-1.98, -4.45, 2.2), (-1.98, -4.45, LOW_NODE[2]))
# The bolts through the backbone that hold the engine: their height, z and radius, and the z their links' feet reach.
HANGERS = ((0.6, 3.66, 0.36, 2.95), (0.42, -0.35, 0.33, -0.35))
# The backbone: z, y, half width, half height; from the steering head's knuckle under the tank and the saddle to the rack over the rear wheel.
BACKBONE = [(5.45, 1.85, 0.5, 0.66), (4.75, 1.22, 0.57, 0.6), (3.8, 0.68, 0.62, 0.5), (2.6, 0.47, 0.62, 0.46), (1.2, 0.47, 0.56, 0.43), (-0.6, 0.5, 0.55, 0.42),
            (-2.3, 0.47, 0.55, 0.41), (-3.5, 0.5, 0.66, 0.52), (-4.5, 0.84, 0.48, 0.4), (-5.5, 1.31, 0.38, 0.32), (-6.4, 1.52, 0.33, 0.28), (-7.05, 1.54, 0.24, 0.2)]


def frame(m, add):
    """The backbone and what hangs from it: two down tubes that open round the engine's front into the lower rails, the bearers and a folded
    skid plate under it, the seat tubes with the swing arm's lugs at their feet, and stays to the rear springs' boxes; on the right three eyes
    for the sidecar's struts."""
    t = m["iron"]
    low, top = head(0.85), head(3.75)
    way = tuple(b - a for a, b in zip(low, top))
    add(tube("head", [low, top], 0.42, m["bare"], sides=10))
    add(fk.revolve("head_knuckle", low, way, [(0.44, 0.52), (0.5, 0.74), (0.88, 0.76), (1.0, 0.62), (1.5, 0.66), (2.05, 0.6), (2.16, 0.74), (2.52, 0.74), (2.6, 0.5)],
                   m["forged"], 12))
    add(forging("backbone", BACKBONE, m["forged"], 2))
    # The rack's arm spliced to the bar with a plate on either side.
    for side in (-1, 1):
        add(hull(f"splice{side}", [(side * x, y + dy, z) for x in (0.3, 0.6) for y, z in ((0.78, -4.35), (1.33, -5.6)) for dy in (-0.27, 0.27)], t, 0.0))
        add(fk.bolts(f"splice_bolts{side}", [((side * 0.6, 0.89 + 0.44 * k, -4.6 - 1.0 * k * 0.75), (side, 0, 0)) for k in (0, 0.5, 1)], m["bare"], 0.13, 0.1))
    # The bolts through the backbone the engine's links hang on.
    for i, (y, z, r, _) in enumerate(HANGERS):
        add(cylinder(f"hanger{i}", (0, y, z), r, 1.9, m["forged"], axis="x", segments=12, bevel=0.0))
        for side in (-1, 1):
            add(cylinder(f"hanger_nut{i}{side}", (side * 1.02, y, z), r * 0.66, 0.26, m["bare"], axis="x", segments=6, bevel=0.0))
    for side in (-1, 1):
        s = lambda p: (side * p[0], p[1], p[2])
        add(fk.pipe(f"down{side}", [(side * 0.45, 1.42, 5.0), (side * 1.44, -1.0, 3.78), (side * 1.44, -3.4, 3.5), (side * RAIL_X, RAIL_Y, 2.8), (side * RAIL_X, RAIL_Y, -2.6),
                                    s(LOW_NODE)], 0.25, t, bend=0.7, steps=2))
        add(tube(f"seat_tube{side}", [s(SEAT_NODE), s(LOW_NODE)], 0.25, t))
        add(link(f"pin_lug{side}", side * 0.98, side * 1.42, ARM_PIN, 0.36, (-3.55, -3.2), 0.3, m["forged"], 0.05))
        # The box one of the rear springs is in, at the stay's end, a gaiter at its mouth for the swing arm's rod.
        foot = (side * STRUT_X, STRUT_MOUTH, STRUT_Z)
        add(tube(f"stay{side}", [s(SEAT_NODE), (side * STRUT_X, -1.45, STRUT_Z)], 0.23, t))
        add(fk.revolve(f"spring_box{side}", foot, (0, 1, 0), [(0.36, 0.38), (0.36, 0.46), (1.4, 0.46), (1.46, 0.36), (1.62, 0.36), (1.68, 0.28)], t, 12))
        add(fk.revolve(f"spring_gaiter{side}", foot, (0, 1, 0), [(0.0, 0.4), (0.06, 0.48), (0.18, 0.42), (0.3, 0.49), (0.4, 0.42)], m["gaiter"], 12))
    add(cylinder("seat_boss", (0, SEAT_NODE[1], SEAT_NODE[2]), 0.4, 2.5, m["forged"], axis="x", segments=12, bevel=0.08))
    # Far enough ahead for the rear wheel on the longest forks.
    add(tube("low_bar", [(-1.24, -4.28, -3.0), (1.24, -4.28, -3.0)], 0.2, t))
    # The bearers under the rails, a block on each, and the folded plate under all of it.
    for i, z in enumerate(BEARERS):
        add(box(f"bearer{i}", (-1.62, BEARER_TOP - 0.27, z - 0.2), (1.62, BEARER_TOP - 0.07, z + 0.2), t, 0.0))
        add(box(f"bearer_block{i}", (-0.86, BEARER_TOP - 0.09, z - 0.26), (0.86, BEARER_TOP, z + 0.26), m["post"], 0.0))
    fold = [(-3.35, 3.72, 0.85), (-4.15, 3.36, 1.02), (-4.86, 2.55, 1.1), (-4.86, -0.2, 1.1), (-4.72, -0.55, 1.0)]
    add(fk.grid("skid", [[(x, y, z) for x in (-w, -w * 0.4, w * 0.4, w)] for y, z, w in fold], m["sheet"], 0.17, outward=(0, 0, 0)))
    # The side stand folded up along the left rail.
    add(tube("stand", [(1.42, -4.36, 1.5), (1.62, -4.48, 1.1), (1.68, -4.5, -2.0)], 0.14, m["bare"], sides=6))
    add(box("stand_foot", (1.45, -4.62, -2.6), (2.05, -4.42, -1.95), t, 0.0))
    for i, (at, foot) in enumerate(zip(EYES, ((-1.0, 0.3, 4.45), (-1.38, RAIL_Y, 2.2), (-1.25, LOW_NODE[1], LOW_NODE[2])))):
        eye(add, f"eye{i}", at, foot, m)


# --- the tank -----------------------------------------------------------------------------------------------------------------------------

# The bottle's axis (its height) and its profile: along z from the sawn-off end by the rider to the neck, the radius.
BOTTLE_Y = 2.34
BOTTLE = [(0.05, 1.14), (0.55, 1.22), (1.4, 1.29), (2.4, 1.29), (3.1, 1.22), (3.6, 1.08), (4.0, 0.86), (4.3, 0.64), (4.55, 0.54), (4.95, 0.52)]


def bottle_r(z):
    for (z0, a), (z1, b) in zip(BOTTLE, BOTTLE[1:]):
        if z <= z1:
            return a + (b - a) * max(0.0, (z - z0) / (z1 - z0))
    return BOTTLE[-1][1]


def bottle_at(z, a, lift=0.0):
    """The game point on the bottle at z, a degrees round it (0 the +x side, 90 the top), and the way out of it there."""
    c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    r = bottle_r(z) + lift
    return (r * c, BOTTLE_Y + r * n, z), (c, n, 0.0)


def tank(m, add):
    """The fuel tank: a bottle sawn off an ancient machine, its paint still on, on two blocks on the backbone in two iron hoops over hide,
    strapped down to it. Its cut end by the rider is closed with a bolted plate, a sheet is riveted over a hole on its left; a filler with a
    T-handled cap, and the hand gear lever bolted to the front hoop on the right."""
    c, along = (0.0, BOTTLE_Y, 0.0), (0, 0, 1)
    hoops = ((0.6, 1.0), (2.7, 3.1))
    r = bottle_r
    cuts = (0.05, 0.8, 2.0, 2.3, 2.9, 4.95)   # where the colours of its paint meet, or a hoop hides the joint
    for i, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
        zs = [z0] + [z for z, _ in BOTTLE if z0 + 0.05 < z < z1 - 0.05] + [z1]
        add(fk.revolve(f"tank{i}", c, along, [(z, r(z)) for z in zs], m["band"] if i == 2 else m["bottle"], 20, caps=False))
    add(fk.revolve("tank_cut", c, along, [(0.16, r(0.1) + 0.01), (-0.04, 1.16), (-0.08, 1.12), (-0.08, 0.98), (-0.04, 0.95), (0.16, 0.95)],
                   m["iron"], 20, caps=False))
    add(cylinder("tank_end", (0, BOTTLE_Y, 0.2), 0.96, 0.16, m["bare"], axis="z", segments=20, bevel=0.0))
    add(cylinder("tank_end_boss", (0, BOTTLE_Y, 0.1), 0.4, 0.16, m["iron"], axis="z", segments=10, bevel=0.0))
    add(fk.bolts("tank_cut_bolts", [((0.76 * math.cos(a), BOTTLE_Y + 0.76 * math.sin(a), 0.12), (0, 0, -1)) for a in (math.radians(60 * i + 30) for i in range(6))], m["iron"], 0.1, 0.08))
    for i, (z0, z1) in enumerate(hoops):
        mid = (z0 + z1) / 2
        add(ring(f"hoop_hide{i}", c, along, z0 - 0.1, z1 + 0.1, r(mid) - 0.1, max(r(z0), r(z1)) + 0.05, m["hide_dark"], 20, 0))
        add(ring(f"hoop{i}", c, along, z0, z1, r(mid) - 0.08, max(r(z0), r(z1)) + 0.19, m["iron"], 20, 0.06))
        add(hull(f"tank_block{i}", [(x, y, mid + dz) for x, y in ((-0.5, 0.7), (0.5, 0.7), (-0.86, 1.5), (0.86, 1.5)) for dz in (-0.36, 0.36)], m["iron"], 0.0))
        for side in (-1, 1):
            (x, y, _), _n = bottle_at(mid, -42, 0.07)
            add(fk.bar(f"hoop_strap{i}{side}", (side * x, y + 0.16, mid), (side * 0.66, 0.42, mid), 0.17, z1 - z0 - 0.06, m["iron"], up=(0, 0, 1), edge=0.03))
            add(cylinder(f"hoop_nut{i}{side}", (side * 0.76, 0.55, mid), 0.15, 0.24, m["bare"], axis="x", segments=6, bevel=0.0))
    # The neck's collar, against the head's knuckle.
    add(fk.revolve("neck_collar", c, along, [(4.38, 0.5), (4.38, 0.7), (4.46, 0.77), (4.74, 0.77), (4.82, 0.68), (4.82, 0.4)], m["iron"], 8, caps=False))
    # The patch on the left.
    add(fk.revolve("tank_patch", c, along, [(1.14, r(1.14) + 0.1), (1.5, r(1.5) + 0.1), (1.88, r(1.88) + 0.1)], m["bare"], 28, 0.16, a0=98, a1=158))
    add(fk.bolts("tank_rivets", [bottle_at(z, a, 0.1) for z in (1.27, 1.75) for a in (28, 52, 76)], m["iron"], 0.08, 0.07))
    # The filler.
    add(fk.revolve("filler", (0.0, BOTTLE_Y, 3.55), (0, 1, 0), [(0.9, 0.44), (1.12, 0.42), (1.14, 0.3), (1.2, 0.3), (1.21, 0.46), (1.27, 0.5), (1.4, 0.5), (1.45, 0.43)], m["iron"], 12))
    add(fk.bar("filler_handle", (-0.5, BOTTLE_Y + 1.5, 3.42), (0.5, BOTTLE_Y + 1.5, 3.68), 0.16, 0.16, m["bare"], edge=0.0))
    # The gear lever.
    add(box("shift_gate", (-1.74, 1.55, 2.66), (-1.2, 2.42, 3.14), m["iron"], 0.0))
    add(fk.bar("shift", (-1.66, 1.75, 2.92), (-2.0, 3.0, 2.55), 0.13, 0.22, m["iron"], up=(0, 0, 1), edge=0.0))
    add(fk.revolve("shift_knob", (-2.0, 3.0, 2.55), (-0.1, 1, -0.14), [(-0.1, 0.12), (0.02, 0.23), (0.28, 0.25), (0.4, 0.14)], m["hide_dark"], 8))


# --- the saddle ---------------------------------------------------------------------------------------------------------------------------

# The saddle's leaf springs: their pins' z and height, the middle of their arch, half the space between them.
SPRING_PINS, SPRING_PIN_Y, SPRING_TOP, SPRING_X = (-0.95, -4.05), 0.36, 0.8, 1.32


def saddle(m, add):
    """The saddle: two hides folded over a board, a third one rolled behind them, lashed down to a flat iron across two packs of leaf springs
    whose ends swing on pins through the backbone."""
    x, y, z = SADDLE
    mid, half = sum(SPRING_PINS) / 2, (SPRING_PINS[0] - SPRING_PINS[1]) / 2
    for i, pz in enumerate(SPRING_PINS):
        add(cylinder(f"spring_pin{i}", (0, SPRING_PIN_Y, pz), 0.14, 2 * SPRING_X + 0.64, m["bare"], axis="x", segments=8, bevel=0.0))
    for side in (-1, 1):
        px = side * SPRING_X
        for k, (reach, sag) in enumerate(((1.0, 1.0), (0.74, 0.92), (0.48, 0.9))):
            path = []
            for j in range(-2, 3):
                u = reach * j / 2
                path.append((px, SPRING_TOP + 0.125 * k - (SPRING_TOP - SPRING_PIN_Y) * sag * u * u, mid + half * u))
            add(fk.sweep(f"leaf{side}{k}", path, [(-0.19, -0.055), (0.19, -0.055), (0.19, 0.055), (-0.19, 0.055)], m["bare"]))
        for i, pz in enumerate(SPRING_PINS):
            add(cylinder(f"spring_eye{side}{i}", (px, SPRING_PIN_Y, pz), 0.23, 0.48, m["iron"], axis="x", segments=10, bevel=0.0))
        add(box(f"spring_clamp{side}", (px - 0.27, SPRING_TOP - 0.14, mid - 0.27), (px + 0.27, SPRING_TOP + 0.34, mid + 0.27), m["iron"], 0.0))
    add(box("spring_cross", (-1.5, SPRING_TOP + 0.26, mid - 0.2), (1.5, SPRING_TOP + 0.4, mid + 0.2), m["iron"], 0.0))
    # The board, wide at the back.
    outline = [(-0.62, 0.42), (-1.3, 0.85), (-2.4, 1.28), (-3.4, 1.36), (-4.1, 1.05)]
    add(hull("saddle_board", [(s * w, y - d, zz) for zz, w in outline for s in (-1, 1) for d in (0.34, 0.5)], m["post"], 0.0))
    # The hides: z, half width, height in the middle and at the edge, hem on the right and on the left. The lower one hangs in two skirts
    # ahead of the springs.
    under = [(-0.42, 0.42, 1.58, 1.54, 1.2, 1.16), (-0.85, 0.66, 1.56, 1.54, 0.92, 0.86), (-1.35, 0.92, 1.54, 1.54, 0.74, 0.8), (-1.8, 1.14, 1.52, 1.54, 0.86, 0.94),
             (-2.25, 1.34, 1.52, 1.56, 1.16, 1.2), (-2.9, 1.5, 1.54, 1.6, 1.2, 1.14), (-3.6, 1.5, 1.58, 1.64, 1.02, 1.1), (-4.05, 1.36, 1.62, 1.66, 0.94, 0.9), (-4.4, 1.08, 1.6, 1.6, 1.08, 1.0)]
    over = [(-0.62, 0.42, 1.76, 1.68, 1.5, 1.46), (-1.0, 0.66, 1.72, 1.7, 1.36, 1.42), (-1.5, 0.94, 1.68, 1.71, 1.3, 1.24), (-2.1, 1.24, 1.66, 1.72, 1.38, 1.36),
            (-2.75, 1.44, 1.67, 1.76, 1.3, 1.4), (-3.35, 1.46, 1.72, 1.8, 1.42, 1.32), (-3.95, 1.3, 1.8, 1.84, 1.36, 1.44)]

    def across(zz, w, top, brim, hem):
        """Half of a hide's section at zz: from its hem up over the board's edge to the middle."""
        return [(w + 0.1, hem, zz), (w + 0.11, (hem + brim) / 2, zz), (w + 0.05, brim - 0.13, zz), (w - 0.1, brim, zz), (0.62 * w, (brim + top) / 2, zz), (0.3 * w, top + 0.01, zz)]

    for name, rows, mat, thick in (("hide_under", under, m["hide_dark"], 0.13), ("hide_over", over, m["hide_pale"], 0.14)):
        add(fk.grid(name, [[(-xx, yy, zz) for xx, yy, zz in across(zz, w, top, brim, hr)] + [(0.0, top, zz)] + across(zz, w, top, brim, hl)[::-1]
                           for zz, w, top, brim, hr, hl in rows], mat, thick, outward=(0, -4, mid)))

    def at(rows, zz):
        """A hide's row anywhere between its first and its last."""
        k = next(j for j in range(len(rows) - 1) if rows[j + 1][0] <= zz <= rows[j][0])
        f = (rows[k][0] - zz) / (rows[k][0] - rows[k + 1][0])
        return [a + f * (b - a) for a, b in zip(rows[k], rows[k + 1])]

    # The upper hide laced to the lower one, but for the hole under the girth.
    for side in (-1, 1):
        for i in (0, 2, 3, 4, 5, 6):
            zz = -0.95 - 0.46 * i
            row = at(over, zz)
            w, hem = row[1], row[4 if side < 0 else 5]
            add(fk.bar(f"lacing{side}{i}", (side * (w + 0.13), hem - 0.14, zz - 0.1), (side * (w + 0.14), hem + 0.17, zz + 0.1), 0.09, 0.08, m["thong"], up=(side, 0, 0), edge=0.0))
    # The rolled hide at the back with its cords, and a girth round the hides and the backbone.
    add(cylinder("hide_roll", (0, y + 0.1, -4.3), 0.34, 2.5, m["hide_dark"], axis="x", segments=12, bevel=0.1))
    for i, dx in enumerate((-0.78, 0.7)):
        add(ring(f"roll_cord{i}", (dx, y + 0.1, -4.3), (1, 0, 0), -0.08, 0.08, 0.28, 0.41, m["strap"], 10, 0))

    def half_girth(zz, side):
        """Half of the girth at zz: from the backbone's side out under the lower hide's hem, then over both hides."""
        n = 4 if side < 0 else 5
        low, up = at(under, zz), at(over, zz)
        out, hem, w, top, brim, rim = low[1], low[n], up[1], up[2], up[3], up[n]
        return [(side * xx, yy, zz) for xx, yy in (
            (0.585, 0.22), (0.6, 0.64), (out, hem - 0.1), (out + 0.15, hem - 0.03), (out + 0.165, hem + 0.1), (out + 0.165, rim),
            (max(w + 0.165, out + 0.14), (rim + brim) / 2), (w + 0.11, brim - 0.1), (w - 0.08, brim + 0.055), (0.62 * w, (brim + top) / 2 + 0.055), (0.3 * w, top + 0.065))]

    girth = (-1.12, -1.46)
    add(fk.grid("girth", [half_girth(zz, -1) + [(0.0, at(over, zz)[2] + 0.055, zz)] + half_girth(zz, 1)[::-1] for zz in girth], m["strap"], 0.06, outward=(0, 0.9, -1.28)))
    for side in (-1, 1):
        x = side * (sum(at(under, zz)[1] for zz in girth) / 2 + 0.19)
        add(fk.bar(f"girth_buckle{side}", (x, 0.96, -1.29), (x, 1.22, -1.29), 0.5, 0.09, m["bare"], up=(side * 0.89, 0, 0.455), edge=0.0))


# --- the rear -----------------------------------------------------------------------------------------------------------------------------

def rear(m, add):
    """Over the rear wheel two pieces of old plate, folded to its curve and bolted one over the other, a flap of hide on their end; the rack of
    flat iron on the backbone's tail with a bedroll, and the toolbox hung on the left stay."""
    over = (0.0, AXLE_Y + GUARD_LIFT, REAR_AXLE[2])
    add(bent_plate("rear_guard", over, [(37, 3.92, 0.92, 0.42), (62, 3.89, 1.0, 0.46), (88, 3.9, 1.0, 0.46), (114, 3.9, 1.0, 0.42)], m["sheet"], 0.17))
    add(bent_plate("rear_guard_tail", over, [(106, 4.13, 1.08, 0.5), (127, 4.13, 1.08, 0.52), (147, 4.16, 1.05, 0.5), (166, 4.28, 0.96, 0.4)], m["iron"], 0.22))
    add(fk.bolts("rear_guard_bolts", [(on_arc(over, dx, 4.12, 109.5), (0, math.sin(math.radians(109.5)), math.cos(math.radians(109.5)))) for dx in (-0.62, 0.0, 0.62)],
                 m["bare"], 0.15, 0.1))
    ends = [on_arc(over, dx, rr, a) for a, rr in ((159, 3.98), (176, 4.12), (190, 4.02)) for dx in (-0.8, -0.28, 0.3, 0.78)]
    ends[8:] = [(ends[8][0] + 0.12, ends[8][1] + 0.3, ends[8][2]), ends[9], (ends[10][0], ends[10][1] + 0.18, ends[10][2]), (ends[11][0] - 0.1, ends[11][1] - 0.12, ends[11][2])]
    add(fk.grid("mud_flap", [ends[0:4], ends[4:8], ends[8:12]], m["hide_dark"], 0.12, outward=REAR_AXLE))
    for side in (-1, 1):
        # The guard's stays, bolted to the springs' boxes, the left one under the exhaust's hanger.
        add(fk.bar(f"guard_stay{side}", (side * (STRUT_X + 0.46), -1.57, STRUT_Z + 0.22), on_arc(over, side * 1.12, 3.88, 146), 0.34, 0.12, m["bare"], up=(1, 0, 0), edge=0.0))
        add(cylinder(f"box_bolt{side}", (side * (STRUT_X + 0.58), -1.5, STRUT_Z), 0.17, 0.34, m["iron"], axis="x", segments=6, bevel=0.0))
        add(cylinder(f"guard_stay_bolt{side}", on_arc(over, side * 1.12, 3.8, 146), 0.14, 0.36, m["iron"], axis="x", segments=6, bevel=0.0))
    # The rack: two flat irons on edge, three across, slats of timber, legs to the springs' boxes and the stays.
    y = 1.47
    for side in (-1, 1):
        add(box(f"rack_side{side}", (side * 1.2 - 0.09, y - 0.18, -10.2), (side * 1.2 + 0.09, y + 0.16, -6.1), m["iron"], 0.0))
        add(fk.bar(f"rack_leg{side}", (side * 1.24, y - 0.1, -9.5), (side * STRUT_X, -1.25, STRUT_Z - 0.1), 0.32, 0.13, m["iron"], up=(1, 0, 0), edge=0.0))
        add(fk.bar(f"rack_leg_front{side}", (side * 1.24, y - 0.1, -6.35), (side * 1.25, -0.62, -5.35), 0.32, 0.13, m["iron"], up=(1, 0, 0), edge=0.0))
    for i, z in enumerate((-6.25, -8.1, -10.05)):
        add(box(f"rack_cross{i}", (-1.24, y - 0.16, z - 0.13), (1.24, y + 0.0, z + 0.13), m["iron"], 0.0))
    for i, x in enumerate((-0.74, 0.0, 0.74)):
        add(box(f"rack_slat{i}", (x - 0.28, y - 0.02, -10.25 + 0.12 * (i == 1)), (x + 0.28, y + 0.13, -6.05 - 0.1 * (i == 0)), m["post"], 0.0))
    # The bedroll on a folded blanket, two straps round both and the outer slats.
    add(fk.bevel(box("blanket", (-1.3, y + 0.12, -9.35), (1.3, y + 0.42, -7.45), m["hide_dark"], 0.0), 0.13, 1))
    half = [(0.0, 0.69), (0.6, 0.68), (0.82, 0.6), (1.04, 0.67), (1.38, 0.62), (1.47, 0.5), (1.4, 0.26)]
    add(fk.revolve("bedroll", (0.0, y + 1.0, -8.4), (1, 0, 0), [(-t, r) for t, r in half[:0:-1]] + half, m["canvas"], 12))
    for i, x in enumerate((-0.82, 0.82)):
        add(ring(f"bedroll_strap{i}", (x, y + 1.0, -8.4), (1, 0, 0), -0.13, 0.13, 0.5, 0.67, m["strap"], 12, 0))
        add(box(f"blanket_strap{i}", (x - 0.13, y - 0.06, -9.42), (x + 0.13, y + 0.47, -7.38), m["strap"], 0.0))
    # The toolbox.
    add(fk.bevel(box("toolbox", (1.22, -1.25, -6.35), (2.14, 0.05, -4.1), m["sheet"], 0.0), 0.09, 1))
    add(fk.bevel(box("toolbox_lid", (1.16, -0.02, -6.42), (2.21, 0.22, -4.03), m["iron"], 0.0), 0.07, 1))
    for i, z in enumerate((-5.75, -4.7)):
        add(box(f"toolbox_strap{i}", (1.12, -1.31, z - 0.17), (2.26, 0.28, z + 0.17), m["strap"], 0.0))
        add(box(f"toolbox_buckle{i}", (2.22, -0.42, z - 0.2), (2.32, -0.12, z + 0.2), m["iron"], 0.0))


def drive(m, add):
    """The shaft drive's fixed end on the right: what comes out of the engine's back turns a short shaft into a bolted housing on the seat tube;
    out of a gaiter behind it, narrow beside the tyre, comes the shaft to the wheel, which is the swing arm's (build_arm)."""
    add(tube("drive_stub", [(-0.92, -2.82, -1.9), (-0.92, -2.82, -2.9)], 0.2, m["bare"], sides=8))
    add(fk.revolve("drive_housing", (-1.04, -2.95, 0), (0, 0, -1), [(2.78, 0.3), (2.78, 0.46), (2.98, 0.48), (3.0, 0.64), (3.2, 0.66), (3.22, 0.58), (3.32, 0.52)], m["forged"], 12))
    add(fk.revolve("drive_gaiter", (-1.21, -2.93, -3.26), (0, -0.25, -1), [(0.0, 0.42), (0.11, 0.42), (0.21, 0.32), (0.31, 0.4), (0.41, 0.31), (0.51, 0.38), (0.6, 0.31), (0.68, 0.34), (0.72, 0.28)], m["gaiter"], 12))
    add(fk.bolts("drive_bolts", [((-1.04 + 0.56 * math.cos(a), -2.95 + 0.56 * math.sin(a), -3.0), (0, 0, 1)) for a in (math.tau * (i + 0.5) / 6 for i in range(6))], m["bare"], 0.08, 0.08))


def build_arm(m):
    """The swing arm with the rear axle, in place: two forged bars from the pins at the seat tubes' feet to the axle's eyes, from those the rods into the
    springs' boxes, and on the right the shaft in its tube, the bevel box and the round final drive at the hub. A mesh of its own, which
    Foxhound.cs turns down about the pins (ARM_PIN) for the longer forks."""
    parts = []
    add = parts.append
    py, pz = ARM_PIN
    ay, az = REAR_AXLE[1:]
    lean = math.radians(STRUT_LEAN)
    for side in (-1, 1):
        s = lambda x, y, z: (side * x, y, z)
        add(fk.revolve(f"pin_eye{side}", s(1.59, py, pz), (1, 0, 0), [(-0.15, 0.1), (-0.15, 0.3), (-0.1, 0.35), (0.1, 0.35), (0.15, 0.3), (0.15, 0.1)], m["forged"], 10, caps=False))
        add(cylinder(f"pin{side}", s(1.65, py, pz), 0.19, 0.4, m["bare"], axis="x", segments=6, bevel=0.0))
        add(beam(f"arm{side}", [(s(1.59, py, pz), 0.15, 0.26), (s(1.6, py + 0.3, pz - 1.0), 0.17, 0.33), (s(1.57, py + 0.56, pz - 2.1), 0.17, 0.32), (s(EYE_X + 0.03, ay, az), 0.17, 0.26)], m["forged"]))
        add(fk.revolve(f"axle_eye{side}", s(EYE_X, ay, az), (1, 0, 0), [(-0.2, 0.1), (-0.2, 0.44), (-0.14, 0.5), (0.14, 0.5), (0.2, 0.44), (0.2, 0.1)], m["forged"], 10, caps=False))
        # The left one passes close inside the exhaust.
        add(cylinder(f"rear_nut{side}", s(EYE_X + 0.28, ay, az), 0.27, 0.2, m["bare"], axis="x", segments=6, bevel=0.0))
        up = (0, math.cos(lean), math.sin(lean))
        add(fk.revolve(f"spring_rod{side}", s(STRUT_X, ay, az), up, [(0.3, 0.26), (0.62, 0.26), (0.68, 0.12), (1.73, 0.12)], m["bare"], 8))
    add(tube("rear_axle", [(-EYE_X - 0.35, ay, az), (EYE_X + 0.35, ay, az)], 0.16, m["bare"], sides=6))
    x, y, z = -1.15, ay, az
    add(tube("shaft", [(-1.21, -2.94, -3.35), (x, y, z + 1.3)], 0.27, m["iron"], sides=8))
    add(fk.revolve("bevel_box", (x, y, z), (0, 0, 1), [(0.2, 0.5), (1.05, 0.52), (1.1, 0.62), (1.28, 0.62), (1.33, 0.46), (1.6, 0.36)], m["forged"], 12))
    add(cylinder("final_drive", (-0.95, y, z), 1.05, 0.72, m["iron"], axis="x", segments=16, bevel=0.14))
    add(cylinder("final_cap", (-1.33, y, z), 0.62, 0.2, m["bare"], axis="x", segments=10, bevel=0.0))
    add(fk.bolts("final_bolts", [((-1.31, y + 0.83 * math.sin(a), z + 0.83 * math.cos(a)), (-1, 0, 0)) for a in (math.tau * (i + 0.5) / 6 for i in range(6))], m["bare"], 0.09, 0.07))
    return parts


def exhaust(m, add):
    """One thick pipe low on the left, from a collar that takes the engine's own pipe to its slanting cut end behind the axle, in a strap that
    hangs from the spring's box, behind the axle's way."""
    a, b = Vector(PIPE_MOUTH), Vector(PIPE_END)
    length = (b - a).length
    w = (b - a) / length
    u = Vector((1, 0, 0))
    v = w.cross(u) * -1 if w.cross(u).y < 0 else w.cross(u)

    def row(t, r, slant=0.0):
        return [tuple(a + w * (t + slant * math.sin(k)) + (u * math.cos(k) + v * math.sin(k)) * r) for k in (math.tau * i / 12 for i in range(12))]

    add(fk.grid("pipe", [row(0.5, 0.3), row(0.0, 0.34), row(0.0, 0.5), row(0.08, 0.56), row(0.34, 0.56), row(0.42, 0.47), row(3.2, 0.48), row(length - 0.75, 0.48, 0.3),
                         row(length - 0.5, 0.48, 0.42), row(length - 0.44, 0.55, 0.42), row(length - 0.28, 0.55, 0.42), row(length - 0.22, 0.48, 0.42), row(length - 0.24, 0.38, 0.42),
                         row(length - 1.4, 0.38)], m["burnt"], closed=True, outward=tuple((a + b) / 2)))
    add(fk.revolve("pipe_dark", tuple(a), tuple(w), [(length - 1.36, 0.4), (length - 1.32, 0.4)], m["black"], 12))
    add(fk.revolve("pipe_dark_mouth", tuple(a), tuple(w), [(0.4, 0.33), (0.44, 0.33)], m["black"], 12))
    p = a + w * ((a.z + 7.95) / (a.z - b.z) * length)
    add(ring("pipe_strap", tuple(p), tuple(w), -0.2, 0.2, 0.44, 0.58, m["iron"], 14, 0.03))
    add(fk.bar("pipe_hanger", (p.x - 0.1, p.y + 0.5, p.z), (STRUT_X + 0.58, -1.32, STRUT_Z + 0.09), 0.34, 0.12, m["iron"], up=(1, 0, 0), edge=0.0))


def controls(m, add):
    """The steps under the soles, plates turned up ahead on irons clamped under the rails (they go down and out round the flywheels of an engine
    that has them), and the brake pedal ahead of the right one."""
    y, z = STEP_TOP, STEP_Z
    for side in (-1, 1):
        add(ring(f"step_clamp{side}", (side * RAIL_X, RAIL_Y, z), (0, 0, 1), -0.3, 0.3, 0.2, 0.36, m["iron"], 8, 0.0))
        path = [(side * 1.0, -4.7, z), (side * STEP_BEND, -4.7, z), (side * STEP_BEND, y - 0.12, z), (side * 3.05, y - 0.12, z)]
        add(fk.sweep(f"step_iron{side}", path, [(-0.06, -0.26), (0.06, -0.26), (0.06, 0.26), (-0.06, 0.26)], m["iron"], up=(0, 0, 1)))
        rows = [[(side * 1.94, yy, zz), (side * 3.12, yy, zz)] for yy, zz in ((y, z - 0.62), (y, z + 0.55), (y + 0.2, z + 0.8))]
        add(fk.grid(f"step{side}", rows, m["bare"], 0.09, outward=(side * 2.3, y - 9, z)))
    x = -STEP_BEND - 0.18
    add(cylinder("brake_pin", (x + 0.06, -4.12, z), 0.17, 0.34, m["bare"], axis="x", segments=8, bevel=0.0))
    add(link("brake", x - 0.06, x + 0.06, (-4.12, z), 0.22, (-3.44, 1.28), 0.12, m["bare"], sides=6))
    add(box("brake_pad", (-2.72, -3.44, 1.1), (x + 0.12, -3.29, 1.55), m["iron"], 0.0))


def build_body(m):
    parts = []
    for part in (frame, tank, saddle, rear, drive, exhaust, controls):
        part(m, parts.append)
    return parts


# --- what an engine brings with it --------------------------------------------------------------------------------------------------------

# Each engine as MadBeepMod.FoxhoundEngines draws it (its size, how far up and ahead of the bearers' middle), and how far down its links reach
# from the backbone's two bolts (None where nothing of it is under that bolt).
ENGINES = {
    "flattwin": (1.0, 0.0, 0.0, (-0.75, -1.25)),
    "rattler": (0.66, 0.0, 0.1, (-0.75, None)),
    "twin2": (0.69, 0.0, 0.1, (-0.8, None)),
    "four": (0.74, 0.0, -0.5, (-0.75, -0.85)),
    "thumper": (0.66, 0.0, -1.2, (-0.95, None)),
    "flat4": (0.7, 1.1, 0.1, (-0.95, -1.1)),
    "six": (0.56, 1.05, -0.15, (-1.3, -1.3)),
}


def build_pipe(m, name):
    """What the engine called name brings with it: the links to the backbone's bolts, its pipes into the exhaust (PIPE_MOUTH), the shaft from
    its gearbox to the drive on the right, and a stand under it where it has to clear the rider's feet."""
    size, up, ahead, links = ENGINES[name]
    parts = []
    add = parts.append
    at = lambda x, y, z: (x * size, BEARER_TOP + up + y * size, 1.6 + ahead + z * size)
    x, y, z = PIPE_MOUTH
    into = (x, y - 0.02, z - 0.4)
    pipe = lambda n, points, r=0.27: add(fk.pipe(n, points, r, m["burnt"], bend=0.7, steps=3))
    for i, ((by, bz, r, fz), foot) in enumerate(zip(HANGERS, links)):
        for side in (-1, 1) if foot else ():
            add(link(f"hanger_link{i}{side}", side * 0.64, side * 0.88, (by, bz), r + 0.12, (foot, fz), 0.3, m["iron"]))
    # Behind the gearbox from the right side to the left.
    across = [(-2.1, -3.8, -2.82), (1.5, -3.8, -2.82), (x - 0.1, y + 0.03, z + 0.2)]
    if name == "flattwin":
        pipe("left", [(2.6, -3.95, -0.7), (2.6, -4.04, -1.3), (x, y, z + 0.45), into], 0.31)
        pipe("right", [(-2.6, -3.95, -0.7), (-2.6, -4.04, -1.5)] + across)
        for side in (-1, 1):
            add(ring(f"clamp{side}", (side * 2.6, -4.03, 0), (0, 0, 1), -1.36, -1.0, 0.2, 0.4, m["iron"], 10, 0.05))
    elif name == "rattler":
        a = at(0.7, 0.75, -2.45)
        pipe("back", [a, (a[0], -3.74, -1.2), (1.2, -3.72, -2.1), (x, y, -2.9), into], 0.3)
    elif name == "twin2":
        a, b = at(1.92, 0.75, -2.45), at(-1.92, 0.75, -2.45)
        pipe("left", [a, (1.05, -3.78, -0.75), (1.1, -3.76, -1.3), (x, y, -2.6), into])
        pipe("right", [b, (-1.05, -3.78, -0.75), (-1.0, -3.74, -1.5), (-0.4, -3.72, -2.5), (1.4, -3.72, -2.6), (x - 0.1, y + 0.03, z + 0.2)], 0.24)
    elif name == "four":
        a = at(-1.5, 0.5, -2.8)
        pipe("back", [a, (a[0], -3.8, -1.75), (-0.5, -3.72, -2.45), (1.4, -3.72, -2.5), (x, y, -3.1), into], 0.3)
    elif name == "thumper":
        # Down from its standing silencer, ahead of the rider's shin and back under the step.
        a = at(2.0, 6.3, 3.2)
        pipe("down", [a, (a[0], a[1] + 0.55, a[2]), (2.2, a[1] + 0.5, a[2] - 0.05), (2.45, -4.05, 2.3), (x, y - 0.03, 0.0), into], 0.26)
    else:
        # A log under either head's stubs, run ahead, down before the rider's toes and back under the step.
        n = {"flat4": 0.825, "six": 1.65}[name]
        for side in (-1, 1):
            xs, ys, z0 = at(side * 3.6, 1.05, -n + 0.38 * side - 0.8)
            _, _, z1 = at(0, 0, n + 0.38 * side - 0.8)
            fore = z1 + (0.6 if side > 0 else 0.15)
            # The right one a little further out: the brake pedal swings inside it.
            down = [(xs, ys, z0 + 0.05), (xs, ys, fore), (2.45 if side > 0 else -2.6, -4.05, fore - 0.2)]
            pipe(f"log{side}", down + ([(x, y - 0.03, -2.0), into] if side > 0 else [(-2.6, -4.03, -1.7)] + across), 0.25)
        # Its stand on the bearers and the gearbox behind it.
        top = BEARER_TOP + up
        for i, bz in enumerate(BEARERS):
            add(hull(f"stand{i}", [(sx * w, yy, bz + dz) for sx in (-1, 1) for w, yy in ((0.95, BEARER_TOP - 0.02), (0.6, top + 0.04)) for dz in (-0.16, 0.16)], m["iron"], 0.0))
        back = at(0, 0, -4.0 if name == "six" else -3.3)[2]
        add(fk.bevel(hull("gearbox", [(gx, gy, gz) for gx in (-1.3, 0.75) for gy, gz in ((top + 0.02, back + 0.3), (top + 1.25, back + 0.3), (-3.25, -1.9), (-2.4, -1.9))], m["iron"], 0.0), 0.08, 1))
    if name in ("rattler", "twin2", "four"):
        add(tube("gear_shaft", [(-0.92, -2.82, -2.0), (-0.92, -2.82, at(0, 0, -2.2)[2])], 0.24, m["iron"], sides=8))
    return parts


# --- the fork -----------------------------------------------------------------------------------------------------------------------------

def yoke(name, y, thick, mat):
    """A forged yoke across the legs and the steering head at the height y: a plate drawn round the three."""
    way = Vector(FORK_WAY)
    fore = Vector((0, -way.z, way.y))
    points = []
    for (x, yy, z), r in (((FORK_X, y, fork_z(y)), 0.54), ((-FORK_X, y, fork_z(y)), 0.54), (head(y), 0.6)):
        for t in (-thick / 2, thick / 2):
            for a in (math.tau * i / 8 for i in range(8)):
                points.append(tuple(Vector((x, yy, z)) + way * t + Vector((1, 0, 0)) * (r * math.cos(a)) + fore * (r * math.sin(a))))
    return fk.bevel(hull(name, points, mat, 0.0), 0.08, 1)


def build_fork(m):
    """What turns with the steering, in place: two bright tubes in two yokes, their lower ends deep in the legs (build_legs); the headlamp in its
    cup between two links; the bars, one bent rod in two clamps, a grip and a lever each side."""
    parts = []
    add = parts.append
    lx, ly, lz = LAMP
    for side in (-1, 1):
        # Thinner where it is always inside the leg or its gaiter: a leg goes straight down with the wheel, not quite along the tube.
        add(fk.revolve(f"tube{side}", (side * FORK_X, *FRONT_AXLE[1:]), FORK_WAY, [(1.95, 0.27), (2.85, 0.27), (2.9, 0.33), (FORK_LENGTH + 0.1, 0.33), (FORK_LENGTH + 0.16, 0.27)], m["bare"], 10))
    add(yoke("yoke_low", 1.08, 0.34, m["forged"]))
    add(yoke("yoke_top", 3.84, 0.32, m["forged"]))
    for y in (1.08, 3.84):
        add(fk.bolts(f"yoke_bolts{y}", [((side * FORK_X, y, fork_z(y) + 0.53), (0, 0.26, 0.97)) for side in (-1, 1)], m["bare"], 0.14, 0.12))
    add(cylinder("head_nut", (0, 4.1, fork_z(4.1) - HEAD_BACK), 0.34, 0.24, m["bare"], axis="y", segments=6, bevel=0.0))

    # The headlamp: a thick-walled cup with a hoop round its mouth, the lens deep in it.
    add(fk.revolve("lamp_cup", (lx, ly, lz), (0, 0, 1), [(-1.75, 0.001), (-1.75, 0.52), (-1.3, 0.86), (-0.75, 1.03), (0.02, 1.05), (0.08, 0.99), (0.08, 0.81), (-0.36, 0.79), (-0.36, 0.7)],
                   m["forged"], 20, caps=False))
    add(ring("lamp_hoop", (lx, ly, lz), (0, 0, 1), -0.5, -0.1, 0.98, 1.24, m["iron"], 20, 0.07))
    add(fk.bolts("lamp_bolts", [((lx + 1.12 * math.cos(a), ly + 1.12 * math.sin(a), lz - 0.1), (0, 0, 1)) for a in (math.tau * (i + 0.5) / 6 for i in range(6))], m["bare"], 0.1, 0.08))
    add(lens("lamp_lens", (lx, ly, lz - 0.36), 0.8, m["lens"]))
    for side in (-1, 1):
        zb = lz - 0.86
        add(link(f"link{side}", side * 1.08, side * 1.44, (ly, fork_z(ly)), 0.56, (ly, zb), 0.4, m["forged"], 0.07))
        add(cylinder(f"trunnion{side}", (side * 1.28, ly, zb), 0.24, 0.64, m["bare"], axis="x", segments=8, bevel=0.0))

    # The bars: a rod bent twice in two clamps that stand back from the top yoke.
    gi, go = GRIP_IN, GRIP_OUT
    z_mid = gi[2] + (gi[0] - 0.45) * (gi[2] - go[2]) / (go[0] - gi[0])
    path = [(-go[0], go[1], go[2]), (-0.45, gi[1], z_mid), (0.45, gi[1], z_mid), go]
    add(fk.pipe("bars", path, 0.185, m["bare"], bend=0.5, steps=2))
    way = tuple(b - a for a, b in zip(gi, go))
    length = math.dist(gi, go)
    for side in (-1, 1):
        cz = z_mid - 0.14
        add(fk.bar(f"riser{side}", (side * 0.72, 3.85, 5.35), (side * 0.72, gi[1] - 0.05, cz), 0.42, 0.36, m["forged"], edge=0.06))
        add(fk.revolve(f"clamp{side}", (side * 0.72, gi[1], cz), (1, 0, 0), [(-0.25, 0.15), (-0.25, 0.32), (-0.18, 0.38), (0.18, 0.38), (0.25, 0.32), (0.25, 0.15)], m["forged"], 10, caps=False))
        s = lambda p: (side * p[0], p[1], p[2])
        along = (side * way[0], way[1], way[2])
        add(fk.revolve(f"grip{side}", s(gi), along, [(0.12, 0.19), (0.14, 0.25), (length - 0.14, 0.235), (length - 0.12, 0.3), (length + 0.02, 0.3), (length + 0.06, 0.22)], m["hide_dark"], 10))
        # The lever: a flat iron on a clamp inside the grip, ahead of the fingers.
        k = (0.03, 0.0)
        pin = (gi[0] - 0.12, gi[1], gi[2] + 0.06)
        add(fk.revolve(f"perch{side}", s(pin), along, [(-0.14, 0.2), (-0.14, 0.3), (0.14, 0.3), (0.14, 0.2)], m["iron"], 8, caps=False))
        # x, z, half thickness, half height; it hangs a little lower outwards and ends in a knob.
        lever = [(pin[0] + 0.02, pin[2] + 0.16, 0.08, 0.18), (1.44, 4.6, 0.07, 0.16), (2.1, 4.27, 0.06, 0.12), (2.66, 3.93, 0.055, 0.085), (2.76, 3.87, 0.1, 0.13), (2.92, 3.78, 0.08, 0.1)]
        add(loft(f"lever{side}", [[s((x + dn * 0.52, gi[1] - 0.02 - 0.09 * (x - lever[0][0]) + dy, z + dn * 0.86)) for dn, dy in ((-t, -h), (t, -h), (t, h), (-t, h))]
                                  for x, z, t, h in lever], m["bare"]))
    return parts


def build_legs(m):
    """What the front wheel hangs in, in place: the fork's lower legs, forged round the axle and up to a gaiter the tubes slide through, and the
    mudguard they carry. A mesh of its own, which turns with the fork and which Foxhound.cs sets lower for the longer ones."""
    parts = []
    add = parts.append
    ay, az = FRONT_AXLE[1:]
    # Narrow across: the wheel's upright turn brings the tyre close to them.
    leg = [(-0.6, 0.25, 0.28, 0), (-0.52, 0.37, 0.42, 0), (0.42, 0.39, 0.44, 0), (0.62, 0.32, 0.36, 0), (2.75, 0.34, 0.4, 0), (2.9, 0.37, 0.5, 0), (3.3, 0.37, 0.5, 0), (3.36, 0.34, 0.42, 0)]
    gaiter = [(3.3, 0.35, 0.44, 0.05), (3.42, 0.41, 0.53, 0.05), (3.6, 0.365, 0.46, 0.05), (3.76, 0.41, 0.53, 0.05), (3.94, 0.365, 0.46, 0.05), (4.08, 0.41, 0.51, 0.05), (4.14, 0.34, 0.4, 0.05)]
    for side in (-1, 1):
        foot = (side * FORK_X, ay, az)
        add(oval(f"leg{side}", foot, FORK_WAY, leg, m["iron"]))
        add(oval(f"gaiter{side}", foot, FORK_WAY, gaiter, m["gaiter"]))
        add(cylinder(f"axle_nut{side}", (side * (FORK_X + 0.5), ay, az), 0.3, 0.36, m["bare"], axis="x", segments=6, bevel=0.0))
    add(tube("axle", [(-FORK_X - 0.45, ay, az), (FORK_X + 0.45, ay, az)], 0.17, m["bare"], sides=6))

    # The mudguard: folded round the tyre as it stands GUARD_LIFT higher on a bump, parted before and behind the lower yoke. Its front half, with
    # the plate's own slots, a corner torn off and two straps along it, hangs under an iron bent over it from leg to leg; its tail, on two lugs behind
    # the legs, is drawn in to pass the down tubes. Flat irons from the axle hold both ends.
    over = (0.0, ay + GUARD_LIFT, az)
    guard = bent_plate("guard", over, [(17, 4.24, 0.86, 0.34), (42, 4.05, 0.98, 0.46), (68, 4.05, 0.98, 0.46), (89, 4.05, 0.86, 0.3)], m["sheet"], 0.3)
    rng = random.Random(4)
    out = lambda a: (0, math.sin(math.radians(a)), math.cos(math.radians(a)))
    cutters = [fk.prism(f"slot{dx}{a}", on_arc(over, dx, 3.95, a), out(a), fk.slit(0.36, 0.6, 0.35, 2), 0.5) for a in (49.5, 61) for dx in (-0.36, 0.36)]
    cutters.append(fk.torn_hole("bite", on_arc(over, 0.86, 4.1, 17), out(17), 0.62, rng, 0.9, 11, 0.35))
    add(fk.cut(guard, *cutters))
    add(bent_plate("guard_tail", over, [(119, 3.82, 0.8, 0.12), (128, 3.88, 0.88, 0.36), (137, 3.88, 0.76, 0.36)], m["sheet"], 0.2))
    add(fk.bolts("guard_bolts", [(on_arc(over, dx, 4.05, 37), out(37)) for dx in (-0.5, 0.42)], m["bare"], 0.13, 0.1))
    # The iron over it: up from the legs' collars ahead of the yoke.
    y, z = ay + 3.1 * FORK_WAY[1], az + 3.1 * FORK_WAY[2]
    rise = lambda t: (y + 0.857 * t, z + 0.515 * t)
    half = [(FORK_X + 0.45, *rise(-0.2)), (FORK_X + 0.45, *rise(0.75)), (1.2, *rise(1.55)), (0.62, *rise(1.98))]
    add(fk.sweep("guard_iron", [(-x, yy, zz) for x, yy, zz in half] + half[::-1], [(-0.06, -0.21), (0.06, -0.21), (0.06, 0.21), (-0.06, 0.21)], m["iron"], up=(0, -0.515, 0.857)))
    for side in (-1, 1):
        add(fk.bolts(f"iron_bolts{side}", [((side * (FORK_X + 0.51), *rise(t)), (side, 0, 0)) for t in (-0.05, 0.3)] + [((side * 0.5, *rise(2.04)), (0, 0.857, 0.515))], m["bare"], 0.13, 0.1))
        add(fk.sweep(f"guard_strap{side}", [on_arc(over, side * 0.5, 4.12, a) for a in (88.5, 80, 70)], [(-0.19, -0.055), (0.19, -0.055), (0.19, 0.055), (-0.19, 0.055)], m["iron"]))
        add(fk.bolts(f"strap_bolts{side}", [(on_arc(over, side * 0.5, 4.17, a), out(a)) for a in (73.5, 80)], m["bare"], 0.12, 0.1))
        add(fk.bar(f"tail_lug{side}", (side * (FORK_X - 0.08), y - 0.1, z - 0.4), on_arc(over, side * 0.86, 3.7, 123), 0.34, 0.12, m["iron"], up=(1, 0, 0), edge=0.0))
        for name, a, r in (("stay_front", 40, 3.86), ("stay_back", 128, 3.76)):
            add(fk.bar(f"{name}{side}", (side * (FORK_X + 0.38), ay, az), on_arc(over, side * 1.13, r, a), 0.38, 0.13, m["bare"], up=(1, 0, 0), edge=0.0))
            add(cylinder(f"{name}_bolt{side}", on_arc(over, side * 1.04, r - 0.12, a), 0.14, 0.46, m["iron"], axis="x", segments=6, bevel=0.0))
    return parts


def lens(name, centre, r, mat, rings=3, segments=20):
    """A lamp's glass, its rim at centre facing +z, a little domed, with the picture of one (a part of its texture) laid over it."""
    u0, v0, k = 0.446, 0.575, 0.42
    x0, y0, z0 = centre
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    point = lambda i, j: (r * i / rings * math.cos(math.tau * j / segments), r * i / rings * math.sin(math.tau * j / segments))
    verts = {}
    for i in range(rings + 1):
        for j in range(segments if i else 1):
            dx, dy = point(i, j)
            verts[i, j] = (bm.verts.new(B((x0 + dx, y0 + dy, z0 + 0.16 * (1 - (i / rings) ** 2)))), Vector((u0 - k * dx / r, v0 - k * dy / r, 1.0)))
    for i in range(rings):
        for j in range(segments):
            n = (j + 1) % segments
            corners = [verts[i, j if i else 0], verts[i + 1, j], verts[i + 1, n]] + ([verts[i, n]] if i else [])
            f = bm.faces.new([v for v, _ in corners])
            for loop, (_, uv) in zip(f.loops, corners):
                loop[layer] = uv
    bm.normal_update()
    for f in bm.faces:
        if f.normal.y < 0:   # Blender's y is the game's z
            f.normal_flip()
    return mesh_object(name, bm, mat)
