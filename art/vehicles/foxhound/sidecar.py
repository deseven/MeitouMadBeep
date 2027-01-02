"""The Foxhound's sidecars (build.py): one chassis with a wheel of its own, pinned to the three eyes at the right of the bike's frame, and
the three bodies that stand on it. The chassis is two runners, one bar bent into a bow ahead as a sledge's, on two forged beams that come from the
frame's low eyes; the wheel hangs on a leg that slides out of a spring's box between two stays. The bodies are thick planks in flat iron straps:
a trough with a hide laced over its front for a passenger, the same with folded plates and a gun's post for a gunner, a box under a lashed hide.

Units, axes and origin as in build.py; the sidecar is on the right (-x), MID its middle line. Foxhound.cs has the wheel at WHEEL, the
passenger's and the gunner's seats (their cushions PASSENGER and GUNNER) and the gun's foot at GUN.
"""
import math
import random

import bmesh
from mathutils import Vector

from common import formkit as fk
from common.blendkit import B, box, cylinder, hull, mesh_object, tiled_material, tube
from vehicles.foxhound.bike import AXLE_Y, EYES, GUARD_LIFT, beam, bent_plate, loft, on_arc, oval, ring

MID, WHEEL = -7.0, (-11.0, AXLE_Y, -4.5)
EYE_HIGH, EYE_FRONT, EYE_BACK = EYES
# The runners: off the middle line, their height, half their thickness, where they begin to rise to the bow and where that is.
RUNNER_X, RUNNER_Y, RUNNER_R, RUNNER_Z = 2.1, -3.95, 0.25, (4.9, 7.7)
# The wheel's leg between the bodies and the tyre, the height of its spring's box: mouth and top.
LEG_X, LEG_BOX = -9.95, (-2.62, -1.1)
# A trough's stations: z, half width at the floor and at the rim, the floor's underside and the rim's height.
LONG = ((-8.5, 2.42, 2.62, -3.55, 0.8), (-4.5, 2.46, 2.68, -3.55, 0.6), (1.6, 2.46, 2.68, -3.55, 0.6), (4.4, 2.24, 2.44, -3.32, 0.36), (6.3, 1.7, 1.92, -2.92, -0.08), (7.5, 1.12, 1.32, -2.6, -0.45))
BLUNT = ((-8.5, 2.42, 2.62, -3.55, 0.8), (-4.5, 2.46, 2.68, -3.55, 0.6), (2.8, 2.46, 2.68, -3.55, 0.6), (5.2, 2.36, 2.56, -3.3, 0.4), (6.7, 1.86, 2.06, -2.95, -0.1))
THICK = 0.17   # the planks
# The cushions' upper faces and where the backs lean, by the poses (Poses.SitLow 4.5 over the seat's point, its feet on boards 2.5 over it).
PASSENGER, PASSENGER_BACK, PASSENGER_FEET = -0.9, -6.6, -2.87
GUNNER, GUNNER_BACK = -1.4, -4.02
# The gun's foot: behind the gunner, whose head stays under the mod's own guns (3.5 over it) and between the legs of the game's crossbows.
GUN = (-7.0, 5.8, -6.9)


def materials():
    """What the sidecars add to the bike's own (bike.materials): weathered planks, large hides in two tones and the spare tyre's rubber."""
    hide = lambda name, tint: tiled_material(name, "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.9, tint=tint)
    return {
        "cover": hide("CoverHide", (0.37, 0.345, 0.37)),
        "cover_pale": hide("CoverHidePale", (0.50, 0.475, 0.51)),
        "plank": tiled_material("Plank", "OldTimber_DIF.dds", 12, "OldTimber_NML.dds", rough=0.85, tint=(0.62, 0.56, 0.50)),
        "rubber": tiled_material("SpareRubber", "Corrosion_C_12.dds", 6, "Corrosion_C_12_n.dds", rough=0.95, tint=(0.15, 0.143, 0.143)),
    }


# --- helpers ------------------------------------------------------------------------------------------------------------------------------

# The texture's own boards, by their edges along u: a modelled plank shows one of them, its grain along itself.
BOARDS = ((0.297, 0.405), (0.405, 0.517), (0.52, 0.65), (0.655, 0.765), (0.77, 0.90))


def board(name, rings, mat, u, v0=0.0):
    """A plank through stations of four game points (outer face from edge to edge, then the inner one back): its texture runs along it, u being
    the share of the picture across its faces."""
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    vs = [[bm.verts.new(B(p)) for p in ring] for ring in rings]
    along = [v0]
    for a, b in zip(rings, rings[1:]):
        along.append(along[-1] + (Vector(b[0]) - Vector(a[0])).length / mat["tile"])
    edge = 0.2 / mat["tile"]
    across = ((u[0], u[1]), (u[1] - edge, u[1]), (u[1], u[0]), (u[0], u[0] + edge))
    for i in range(len(rings) - 1):
        for k in range(4):
            j = (k + 1) % 4
            f = bm.faces.new((vs[i][k], vs[i][j], vs[i + 1][j], vs[i + 1][k]))
            for loop, uv in zip(f.loops, ((across[k][0], along[i]), (across[k][1], along[i]), (across[k][1], along[i + 1]), (across[k][0], along[i + 1]))):
                loop[layer] = Vector((*uv, 1.0))
    for i in (0, -1):
        f = bm.faces.new(vs[i])
        for loop, uv in zip(f.loops, ((u[0], along[i]), (u[1], along[i]), (u[1], along[i] + edge), (u[0], along[i] + edge))):
            loop[layer] = Vector((*uv, 1.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def flat(name, path, half, mat, up=(0, 0, 1), thick=0.05):
    """A flat iron (or a strap) along a path bent in one plane, up being square to it: half its width along up."""
    return fk.sweep(name, path, [(-thick, -half), (thick, -half), (thick, half), (-thick, half)], mat, up=up)


def station(stations, z):
    """The trough's half widths and heights at z."""
    for a, b in zip(stations, stations[1:]):
        if z <= b[0]:
            t = max(0.0, (z - a[0]) / (b[0] - a[0]))
            return [p + (q - p) * t for p, q in zip(a[1:], b[1:])]
    return list(stations[-1][1:])


def pinned(add, name, at, way, m):
    """The fork of two cheeks at a beam's end, over one of the frame's eyes, with its pin and nut: the beam goes on from 0.75 along way."""
    x, y, z = at
    d = Vector(way).normalized()
    far = Vector(at) + d * 0.95
    for side in (-1, 1):
        zs = (z + side * 0.21, z + side * 0.36)
        add(hull(f"{name}_cheek{side}", [(cx + r * math.cos(a), cy + r * math.sin(a), zz) for zz in zs for cx, cy, r in ((x, y, 0.33), (far.x, far.y, 0.25))
                                         for a in (math.tau * i / 8 for i in range(8))], m["forged"], 0.0))
    add(cylinder(f"{name}_pin", (x, y, z + 0.05), 0.14, 1.14, m["bare"], axis="z", segments=8, bevel=0.0))
    add(cylinder(f"{name}_nut", (x, y, z + 0.44), 0.24, 0.16, m["bare"], axis="z", segments=6, bevel=0.0))


# --- the chassis --------------------------------------------------------------------------------------------------------------------------

def build_sidecar(m):
    """The chassis every body stands on: the runners with their bow, the two beams under them, the strut from the frame's high eye, the box of the
    wheel's spring on its stays, the wheel's guard, and a folded step on the front beam's end."""
    parts = []
    add = parts.append
    left, right = MID + RUNNER_X, MID - RUNNER_X
    y, r = RUNNER_Y, RUNNER_R
    z0, z1 = RUNNER_Z
    add(fk.pipe("runners", [(right, y, -8.7), (right, y, z0), (right, y + 0.95, z1), (left, y + 0.95, z1), (left, y, z0), (left, y, -8.7)], r, m["iron"], bend=1.6, steps=3))
    add(fk.bar("runner_tie", (right, y, -8.3), (left, y, -8.3), 0.42, 0.3, m["iron"], edge=0.0))
    # The beams: pinned to the frame's low eyes; the back one runs a little aft and ends under the outer runner, the front one goes out under the step.
    low = y - r
    front = [((-2.6, EYE_FRONT[1], 2.2), 0.2, 0.22), ((-3.3, low - 0.24, 2.2), 0.24, 0.26), ((-6.0, low - 0.22, 2.2), 0.3, 0.27), ((-9.1, low - 0.22, 2.2), 0.3, 0.27), ((-10.8, low - 0.14, 2.2), 0.22, 0.19)]
    back = [((-2.6, EYE_BACK[1], -3.35), 0.2, 0.22), ((-3.3, low - 0.24, -3.46), 0.24, 0.26), ((-6.0, low - 0.22, -3.88), 0.3, 0.27), ((-9.0, low - 0.22, -4.34), 0.3, 0.27),
            ((-9.42, low - 0.2, -4.41), 0.22, 0.19)]
    for name, eye, path in (("beam_front", EYE_FRONT, front), ("beam_back", EYE_BACK, back)):
        pinned(add, name, eye, (-1, 0, 0), m)
        add(beam(name, path, m["forged"]))
    # A bolted clip over each runner where it lies on a beam.
    for i, (x, z) in enumerate(((left, 2.2), (right, 2.2), (left, -4.03), (right, -4.36))):
        add(ring(f"clip{i}", (x, y, z), (0, 0, 1), -0.22, 0.22, r - 0.04, r + 0.09, m["bare"], 8, 0.0))
    # The strut from the frame's high eye, bent to come in under the bodies to an eye round the inner runner.
    knee, foot = Vector((-3.86, -3.62, 4.42)), Vector((left, y, 4.4))
    d = (knee - Vector(EYE_HIGH)).normalized()
    pinned(add, "strut", EYE_HIGH, d, m)
    path = [(Vector(EYE_HIGH) + d * 0.62, 0.19), (Vector(EYE_HIGH) + d * 1.3, 0.22), (Vector(EYE_HIGH) + d * 2.6, 0.27), (knee - d * 0.35, 0.25), (knee + Vector((-0.24, -0.26, 0)), 0.25),
            (foot + Vector((0.2, 0.02, 0)), 0.24)]
    add(beam("strut", [(tuple(p), t, t) for p, t in path], m["forged"], up=(0, 0, 1)))
    add(ring("strut_eye", tuple(foot), (0, 0, 1), -0.24, 0.24, r - 0.04, r + 0.16, m["forged"], 8, 0.05))

    # The box of the wheel's spring between the body and the tyre, narrow across; two stays from the runner hold it, and from its top two irons
    # hold the guard.
    wx, wy, wz = WHEEL
    px, (mouth, head) = LEG_X, LEG_BOX
    add(oval("leg_box", (px, 0, wz), (0, 1, 0), [(mouth, 0.18, 0.26, 0), (mouth, 0.21, 0.36, 0), (-1.52, 0.21, 0.36, 0), (-1.46, 0.18, 0.28, 0)], m["iron"]))
    add(oval("leg_box_cap", (px, 0, wz), (0, 1, 0), [(-1.5, 0.2, 0.3, 0), (-1.42, 0.23, 0.4, 0), (head - 0.08, 0.23, 0.4, 0), (head, 0.18, 0.32, 0)], m["forged"]))
    for i, z in enumerate((-1.7, -7.3)):
        add(fk.bar(f"head_stay{i}", (right - r - 0.16, y - 0.16, z), (px + 0.01, head - 0.2, wz + (0.18 if i == 0 else -0.18)), 0.36, 0.13, m["iron"], up=(1, 0, 0), edge=0.0))
        add(cylinder(f"head_stay_bolt{i}", (right - r - 0.12, y, z - 0.03 * (1 - 2 * i)), 0.15, 0.36, m["bare"], axis="x", segments=6, bevel=0.0))
    # The guard: two pieces of old plate folded to the wheel's curve, one bolted over the other, as over the rear wheel.
    over = (wx, wy + GUARD_LIFT, wz)
    add(bent_plate("side_guard", over, [(20, 4.16, 0.88, 0.34), (44, 4.02, 0.98, 0.46), (70, 4.02, 0.98, 0.46), (96, 4.02, 0.98, 0.42)], m["sheet"], 0.26))
    add(bent_plate("side_guard_tail", over, [(88, 4.14, 1.05, 0.5), (112, 4.14, 1.05, 0.52), (136, 4.14, 1.05, 0.5), (158, 4.26, 0.95, 0.4)], m["iron"], 0.14))
    out = lambda a: (0, math.sin(math.radians(a)), math.cos(math.radians(a)))
    add(fk.bolts("side_guard_bolts", [(on_arc(over, wx + dx, 4.13, 92), out(92)) for dx in (-0.62, 0.0, 0.62)] + [(on_arc(over, wx + dx, 4.01, 52), out(52)) for dx in (-0.55, 0.5)],
                 m["bare"], 0.14, 0.1))
    for i, a in enumerate((52, 128)):
        end = on_arc(over, wx + 1.03, 3.86, a)
        add(fk.bar(f"guard_stay{i}", (px - 0.03 * i, head - 0.12, wz), end, 0.34, 0.11, m["bare"], up=(1, 0, 0), edge=0.0))
        add(cylinder(f"guard_stay_bolt{i}", on_arc(over, wx + 1.06, 3.8, a), 0.14, 0.3, m["iron"], axis="x", segments=6, bevel=0.0))
    # The step on the front beam's end.
    sy = low + 0.1
    rows = [[(right - 0.38, yy, zz), (wx - 0.05, yy, zz)] for yy, zz in ((sy + 0.24, 1.05), (sy, 1.32), (sy, 3.05), (sy + 0.24, 3.32))]
    add(fk.grid("side_step", rows, m["sheet"], 0.13, outward=(-10.2, sy - 9, 2.2)))
    add(fk.bolts("step_bolts", [((x, sy, 2.2), (0, 1, 0)) for x in (-9.75, -10.6)], m["bare"], 0.14, 0.09))
    return parts


def build_axle(m):
    """What holds the wheel, in place: a leg out of the spring's box, forged round the axle. A mesh of its own, which Foxhound.cs sets lower for the
    longer forks."""
    wx, wy, wz = WHEEL
    leg = [(-0.62, 0.17, 0.3, 0), (-0.5, 0.2, 0.44, 0), (0.46, 0.2, 0.46, 0), (0.7, 0.17, 0.22, 0), (1.72, 0.15, 0.17, 0)]
    return [oval("side_leg", (LEG_X, wy, wz), (0, 1, 0), leg[:4], m["forged"]), oval("side_rod", (LEG_X, wy, wz), (0, 1, 0), leg[3:], m["bare"]),
            tube("side_axle", [(LEG_X + 0.26, wy, wz), (wx - 0.82, wy, wz)], 0.16, m["bare"], sides=6),
            cylinder("side_nut", (wx - 0.86, wy, wz), 0.28, 0.3, m["bare"], axis="x", segments=6, bevel=0.0)]


# --- the plank bodies ---------------------------------------------------------------------------------------------------------------------

def trough(add, m, stations, straps, rng, covered=99.0):
    """The body the passenger and the gunner sit in: three planks a side and a floor, narrowing and rising ahead, boards across the back, held in
    flat iron straps (at straps' z) that go under it and are turned over its rim, or end below it where a cover hangs over them (from covered on)."""
    for side in (-1, 1):
        for k, (t0, t1) in enumerate(((0.0, 0.34), (0.352, 0.665), (0.677, 1.0))):
            out = (0.0, 0.05, 0.02)[k]
            jitter = [rng.uniform(-0.025, 0.025) for _ in stations]
            rings = []
            for (z, low, top, y0, y1), j in zip(stations, jitter):
                at = lambda t, d: (MID + side * (low + (top - low) * t + out - d), y0 + (y1 - y0) * t + (j if 0 < t < 1 else 0.0), z)
                rings.append([at(t0, 0.0), at(t1, 0.0), at(t1, THICK), at(t0, THICK)])
            add(board(f"side{side}{k}", rings, m["plank"], BOARDS[(k * 2 + (side > 0)) % 5], rng.random()))
    add(board("floor", [[(MID - low + 0.1, y0 + 0.04, z), (MID + low - 0.1, y0 + 0.04, z), (MID + low - 0.1, y0 + THICK, z), (MID - low + 0.1, y0 + THICK, z)] for z, low, _, y0, _ in stations],
              m["plank"], (0.52, 0.90), 0.3))
    z, low, top, y0, y1 = stations[0]
    for k in range(3):
        a, b = (y0 + 0.02 + (y1 - y0) * t for t in (k / 3, (k + 1) / 3 - 0.012))
        w = top + 0.06 - 0.03 * (k % 2)
        add(board(f"back{k}", [[(x, a, z - THICK), (x, b, z - THICK), (x, b, z), (x, a, z)] for x in (MID - w, MID + w)], m["plank"], BOARDS[(k + 1) % 5], rng.random()))
    for i, z in enumerate(straps):
        low, top, y0, y1 = station(stations, z)
        half = ([(top - 0.24, y1 + 0.05), (top + 0.09, y1 + 0.05)] if z < covered else [(top + 0.08, y1 - 0.25)]) + [(low + 0.09, y0 - 0.06)]
        add(flat(f"strap{i}", [(MID - x, y, z) for x, y in half] + [(MID + x, y, z) for x, y in half[::-1]], 0.23, m["iron"]))
        spots = []
        for side in (-1, 1):
            for t in (0.72, 0.4):
                x = low + (top - low) * t + 0.14
                spots.append(((MID + side * x, y0 + (y1 - y0) * t, z), (side, 0, 0)))
        add(fk.bolts(f"strap_bolts{i}", spots, m["bare"], 0.12, 0.09))


def nose(add, m, stations, mat, reach):
    """The folded plate round a trough's front end, from reach back on either side, with its bolts."""
    z1, low1, top1, y0, y1 = stations[-1]
    a_low, a_top, a0, a1 = station(stations, reach)
    rows = []
    for t in (0.0, 0.5, 0.96):
        x, xa = low1 + (top1 - low1) * t + 0.08, a_low + (a_top - a_low) * t + 0.1
        y, ya = y0 - 0.06 + (y1 - y0 + 0.06) * t, a0 - 0.04 + (a1 - a0) * t
        rows.append([(MID - xa, ya, reach), (MID - x, y, z1 + 0.02), (MID - x * 0.62, y + 0.02, z1 + 0.24), (MID + x * 0.62, y + 0.02, z1 + 0.24), (MID + x, y, z1 + 0.02), (MID + xa, ya, reach)])
    add(fk.grid("nose", rows, mat, 0.14, outward=(MID, (y0 + y1) / 2, reach)))
    spots = []
    for side in (-1, 1):
        for t in (0.2, 0.6):
            x = a_low + (a_top - a_low) * t + 0.08
            spots.append(((MID + side * (x - 0.1), a0 + (a1 - a0) * t, reach + 0.24), (side, 0, 0.3)))
    add(fk.bolts("nose_bolts", spots, m["bare"], 0.14, 0.12))


def lip(stations, half, crown, down):
    """The last two rows of what covers a trough's front (its points across as in the row before, half of them given off the middle line): over the
    nose plate's top edge and turned down before it."""
    z, _, top, _, y1 = stations[-1]
    # Along the plate's front: back beside its corners, straight across between them.
    ahead = lambda x: z + 0.42 - 0.24 * max(0.0, (x - 0.62 * top) / (0.38 * top + 0.2))
    over = [(MID - x, y1 + 0.16 + crown * (1 - (x / (top + 0.2)) ** 2), ahead(x) - 0.04) for x in half]
    hang = [(MID - x, y1 - down, ahead(x) + 0.03) for x in half]
    mirror = lambda row: [(2 * MID - x, y, zz) for x, y, zz in row]
    return [side + mirror(side)[::-1][0 if half[-1] else 1:] for side in (over, hang)]


def rim_roll(add, m, stations, ahead):
    """Hide rolled round the opening's rim, from ahead on one side round the back to the other."""
    path = []
    for z, _, top, _, y1 in [s for s in stations if s[0] < ahead - 0.1][::-1]:
        path.append((top - 0.07, y1 + 0.07, z + (0.1 if z == stations[0][0] else 0.0)))
    _, top, _, y1 = station(stations, ahead)
    path = [(top - 0.07, y1 + 0.07, ahead)] + path
    add(fk.pipe("rim_roll", [(MID - x, y, z) for x, y, z in path] + [(MID + x, y, z) for x, y, z in path[::-1]], 0.17, m["hide_dark"], bend=0.35, sides=6, steps=2))


def bench(add, m, top, back, rise, low):
    """A seat in a trough: a hide cushion on a board from top down, its front edge rolled, and a hide laced between two posts for a back, whose
    face leans from back at the cushion up to rise; low is the floor the board's block stands on."""
    ahead = back + 2.75
    add(box("seat_block", (MID - 1.95, low, back + 0.1), (MID + 1.95, top - 0.6, ahead - 0.35), m["plank"], 0.0))
    add(box("seat_board", (MID - 2.25, top - 0.6, back - 0.1), (MID + 2.25, top - 0.42, ahead - 0.1), m["post"], 0.0))
    add(fk.bevel(box("cushion", (MID - 2.1, top - 0.44, back), (MID + 2.1, top, ahead), m["cover_pale"], 0.0), 0.16, 2))
    for i, dx in enumerate((-1.15, 1.15)):
        add(box(f"cushion_strap{i}", (MID + dx - 0.17, top - 0.66, back + 0.05), (MID + dx + 0.17, top + 0.04, ahead + 0.05), m["strap"], 0.0))
    lean = 0.13
    at = lambda x, y, d=0.0: (MID + x, y, back - (y - top) * lean - d)
    for side in (-1, 1):
        add(fk.bar(f"back_post{side}", at(side * 1.95, top - 0.8, 0.22), at(side * 1.95, rise + 0.1, 0.22), 0.3, 0.3, m["post"], up=(0, 0, 1), edge=0.0))
    rows = [[at(x * (1 - 0.03 * k), y, 0.16 * (1 - (x / 1.8) ** 2)) for x in (-1.8, -0.9, 0.0, 0.9, 1.8)] for k, y in enumerate((top - 0.1, top + (rise - top) * 0.34, top + (rise - top) * 0.67, rise))]
    add(fk.grid("back_hide", rows, m["cover_pale"], 0.12, outward=(MID, (top + rise) / 2, back - 20)))
    add(fk.revolve("back_roll", at(0, rise + 0.04, 0.12), (1, 0, 0), [(-2.2, 0.05), (-2.2, 0.21), (-2.1, 0.27), (2.1, 0.27), (2.2, 0.21), (2.2, 0.05)], m["hide_dark"], 8))
    for side in (-1, 1):
        for k in range(3):
            y = top + 0.35 + (rise - top - 0.7) * k / 2
            add(fk.bar(f"back_lace{side}{k}", at(side * 1.62, y - 0.1, -0.04), at(side * 2.1, y + 0.12, 0.02), 0.1, 0.09, m["thong"], up=(0, 0, 1), edge=0.0))


def spare(add, m, centre, r=3.45, lugs=13):
    """A spare wheel standing against the back, its axle along z: a tyre with coarse lugs on a dished disc with a bolted hub and hand holes."""
    cx, cy, cz = centre
    around = [(i + f, high) for i in range(lugs) for f, high in ((0.0, 1), (0.52, 1), (0.6, 0), (0.92, 0))]
    side = ((0.42, 1.0, 0), (0.62, 0.7, 0), (0.67, 0.34, 0), (0.55, 0.06, 1))
    rows = []
    for at, high in around + around[:1]:
        row = []
        for sign in (1, -1):
            # The lugs of the two shoulders stand in each other's gaps.
            a = math.tau * (at + (0.5 if sign < 0 else 0.0)) / lugs
            half = [(cx + rr * math.cos(a), cy + rr * math.sin(a), cz + sign * dz) for dz, in_, lug in side for rr in (r - in_ - 0.2 * lug * (1 - high),)]
            row += half if sign > 0 else half[::-1]
        rows.append(row)
    add(fk.grid("spare_tyre", rows, m["rubber"], outward=(cx, cy, cz)))
    disc = fk.revolve("spare_disc", centre, (0, 0, -1), [(-0.42, r - 1.05), (0.44, r - 1.02), (0.5, r - 1.12), (0.44, r - 1.22), (0.12, r - 1.36), (0.05, 1.12), (0.26, 0.86), (0.26, 0.001)], m["iron"], 20)
    add(fk.cut(disc, *[fk.prism(f"hand_hole{i}", (cx + 1.62 * math.cos(a), cy + 1.62 * math.sin(a), cz), (0, 0, 1), fk.slit(0.5, 0.36, 0.9, 2), 1.2, turn=-math.degrees(a) + 90) for i, a in
                       enumerate(math.tau * i / 5 for i in range(5))], inside=m["black"]))
    add(fk.bolts("spare_bolts", [((cx + 0.62 * math.cos(a), cy + 0.62 * math.sin(a), cz - 0.26), (0, 0, -1)) for a in (math.tau * (i + 0.5) / 5 for i in range(5))], m["bare"], 0.12, 0.1))


def build_tub(m):
    """The passenger's sidecar: the long trough, a hide laced over its front half from a bent iron to the folded nose, a cushion and a laced back, a
    board over the stowage behind it, a spare wheel on the tail."""
    parts, rng = [], random.Random(7)
    add = parts.append
    trough(add, m, LONG, (-7.9, -0.9, 3.7), rng, 1.5)
    nose(add, m, LONG, m["sheet"], 6.35)
    rim_roll(add, m, LONG, 1.5)
    bench(add, m, PASSENGER, PASSENGER_BACK, 2.55, -3.4)
    for side in (-1, 1):
        add(box(f"chock{side}", (MID + side * RUNNER_X - 0.24, RUNNER_Y + RUNNER_R - 0.05, 3.35), (MID + side * RUNNER_X + 0.24, station(LONG, 3.7)[2] - 0.05, 4.05), m["post"], 0.0))
    add(board("foot_board", [[(MID - w, PASSENGER_FEET - 0.16, z), (MID + w, PASSENGER_FEET - 0.16, z), (MID + w, PASSENGER_FEET, z), (MID - w, PASSENGER_FEET, z)] for z, w in ((-0.6, 2.24), (3.4, 2.24), (4.9, 1.95))],
              m["plank"], (0.52, 0.88), 0.1))
    # The hide over the legs: z, how far it stands over the rim in the middle, how far its hem hangs down outside and stands off the planks (a
    # strap lies under it); ahead it is turned down over the nose plate.
    rows, uneven = [], random.Random(3)
    for z, crown, hem, off in ((1.5, 1.05, 0.62, 0.2), (2.5, 0.96, 0.5, 0.2), (3.7, 0.76, 0.66, 0.28), (4.4, 0.64, 0.5, 0.24), (5.3, 0.5, 0.46, 0.2), (6.3, 0.35, 0.56, 0.2), (7.2, 0.24, 0.4, 0.2)):
        _, top, _, y1 = station(LONG, z)
        half = [(top + off, y1 - hem + uneven.uniform(-0.08, 0.08)), (top + off, y1 - 0.05), (top - 0.08, y1 + 0.17), (top * 0.66, y1 + 0.1 + crown * 0.62), (top * 0.33, y1 + 0.1 + crown * 0.92)]
        rows.append([(MID - x, y, z) for x, y in half] + [(MID, y1 + 0.08 + crown, z)] + [(MID + x, y, z) for x, y in half[::-1]])
    top = LONG[-1][2]
    rows += lip(LONG, [top + 0.2, top + 0.14, top - 0.12, top * 0.62, top * 0.3, 0.0], 0.14, 0.34)
    add(fk.grid("apron", rows, m["cover"], 0.09, outward=(MID, -4, 3)))
    # The bent iron under its back edge, and the thongs that hold its hem to the planks.
    _, top, _, y1 = station(LONG, 1.5)
    bow = [(top - 0.24, y1 - 0.5), (top - 0.24, y1 + 0.02), (top * 0.6, y1 + 0.58), (0.0, y1 + 0.89)]
    add(fk.pipe("apron_bow", [(MID - x, y, 1.62) for x, y in bow] + [(MID + x, y, 1.62) for x, y in bow[-2::-1]], 0.12, m["iron"], bend=0.5, sides=6, steps=2))
    for side in (-1, 1):
        for k, z in enumerate((1.75, 2.65, 4.45, 5.35)):
            low, top, y0, y1 = station(LONG, z)
            x = lambda y: MID + side * (low + (top - low) * (y - y0) / (y1 - y0) + 0.2)
            add(fk.bar(f"apron_thong{side}{k}", (x(y1 - 0.38), y1 - 0.38, z - 0.14), (x(y1 - 0.95), y1 - 0.95, z + 0.12), 0.1, 0.09, m["thong"], up=(side, 0, 0), edge=0.0))
    # Behind the back: a lid over the stowage.
    add(box("stowage_lid", (MID - 2.3, 0.42, -8.4), (MID + 2.3, 0.58, -7.35), m["post"], 0.0))
    # The spare wheel on a forged arm through the back boards.
    at = (MID, -0.35, -9.42)
    spare(add, m, at)
    add(cylinder("spare_arm", (at[0], at[1], -9.3), 0.24, 1.8, m["forged"], axis="z", segments=8, bevel=0.0))
    add(cylinder("spare_nut", (at[0], at[1], -9.86), 0.36, 0.36, m["bare"], axis="z", segments=6, bevel=0.0))
    return parts


def build_gun(m):
    """The gunner's sidecar: the blunt trough under folded old plate, a shield bent round the gunner's knees, the low seat, and behind it the gun's
    post in its four braces, with the ammunition beside it."""
    parts, rng = [], random.Random(11)
    add = parts.append
    trough(add, m, BLUNT, (-7.9, 0.6), rng)
    rim_roll(add, m, BLUNT, 2.6)
    bench(add, m, GUNNER, GUNNER_BACK, 1.75, -3.4)
    # The plate over the front: one sheet folded down over both sides and the end, a second one round the end under it.
    rows = []
    for z, crown in ((2.7, 0.42), (4.1, 0.42), (5.2, 0.38), (6.5, 0.3)):
        _, top, _, y1 = station(BLUNT, z)
        half = [(top + 0.2, y1 - 0.75), (top + 0.2, y1 + 0.04), (top - 0.35, y1 + 0.24), (top * 0.4, y1 + 0.12 + crown)]
        rows.append([(MID - x, y, z) for x, y in half] + [(MID + x, y, z) for x, y in half[::-1]])
    top = BLUNT[-1][2]
    rows += lip(BLUNT, [top + 0.2, top + 0.12, top - 0.35, top * 0.4], 0.24, 0.42)
    add(fk.grid("deck_plate", rows, m["sheet"], 0.13, outward=(MID, -4, 4)))
    nose(add, m, BLUNT, m["iron"], 5.5)
    # The shield: thick plate bent round the front of the opening, highest ahead, beaten uneven.
    angles = (-96, -76, -55, -35, -14, 14, 35, 55, 76, 96)
    outline = lambda a: (MID + 2.86 * max(-1, min(1, 1.32 * math.sin(math.radians(a)))), 1.0 + 2.35 * max(0.0, math.cos(math.radians(a))) ** 0.6 - 0.9 * (abs(a) > 90))
    top = lambda a: 2.95 - 1.5 * max(0.0, (abs(a) - 30) / 66) ** 1.5
    rows = [[(outline(a)[0], 0.32 + (top(a) - 0.32) * t, outline(a)[1] - 0.28 * t) for a in angles] for t in (0.0, 0.36, 0.7, 1.0)]
    shield = fk.crumple(fk.grid("shield", rows, m["sheet"], 0.2, outward=(MID, 1.5, 0)), 0.05, 1.3, 2)
    add(shield)
    for side in (-1, 1):
        add(flat(f"shield_foot{side}", [(MID + side * 1.2, 0.5, 4.5), (MID + side * 1.2, 0.86, 3.6), (MID + side * 1.2, 1.9, 3.38)], 0.24, m["iron"], up=(1, 0, 0), thick=0.06))
    # The gun's post, from the floor up behind the seat, with a plate for the gun's foot; four braces hold its collar, from the rim's corners behind
    # and from its sides ahead.
    gx, gy, gz = GUN
    low = station(BLUNT, gz)[2] + THICK
    add(box("gun_post_foot", (gx - 0.6, low, gz - 0.95), (gx + 0.6, low + 0.16, gz + 0.95), m["iron"], 0.0))
    add(fk.revolve("gun_post", (gx, 0, gz), (0, 1, 0), [(low + 0.06, 0.4), (low + 0.4, 0.46), (low + 0.6, 0.38), (gy - 2.5, 0.34), (gy - 0.75, 0.34), (gy - 0.5, 0.5), (gy - 0.2, 0.62), (gy - 0.1, 0.5)], m["forged"], 12))
    add(box("gun_plate", (gx - 1.65, gy - 0.2, gz - 1.65), (gx + 1.65, gy, gz + 1.65), m["iron"], 0.05))
    for i in range(4):
        a = math.tau * (i + 0.5) / 4
        dx, dz = math.cos(a), math.sin(a)
        rib = [(gx + dx * r + dz * t, y, gz + dz * r - dx * t) for t in (-0.08, 0.08) for r, y in ((0.3, gy - 0.19), (1.95, gy - 0.19), (1.95, gy - 0.32), (0.3, gy - 1.3))]
        add(hull(f"gun_rib{i}", rib, m["forged"], 0.0))
    add(fk.bolts("gun_bolts", [((gx + x, gy, gz + z), (0, 1, 0)) for x in (-1.3, 1.3) for z in (-1.3, 1.3)], m["bare"], 0.15, 0.1))
    collar = Vector((gx, gy - 2.1, gz))
    add(ring("post_collar", (gx, 0, gz), (0, 1, 0), collar.y - 0.3, collar.y + 0.3, 0.2, 0.5, m["iron"], 8, 0.05))
    for side in (-1, 1):
        for i, z in enumerate((-8.25, -5.1)):
            _, top_x, _, rim = station(BLUNT, z)
            end = Vector((MID + side * (top_x - 0.05), rim + 0.1, z))
            add(beam(f"brace{side}{i}", [(tuple(collar.lerp(end, t)), w, w) for t, w in ((0.08, 0.14), (0.5, 0.18), (1.0, 0.14))], m["forged"], up=(1, 0, 0)))
            add(box(f"brace_foot{side}{i}", (end.x - 0.24, rim - 0.02, z - 0.36), (end.x + 0.24, rim + 0.2, z + 0.36), m["iron"], 0.0))
    # An ammunition case along the left of the tail and a can on the right.
    a, b = (MID + 0.62, -1.1, -8.1), (MID + 2.12, 0.75, -5.45)
    for k in range(2):
        y0 = a[1] + (b[1] - a[1]) * k / 2
        y1 = y0 + (b[1] - a[1]) / 2 - 0.03
        add(board(f"ammo{k}", [[(a[0], y0, z), (a[0], y1, z), (b[0], y1, z), (b[0], y0, z)] for z in (a[2], b[2])], m["post"], BOARDS[k + 1], 0.2 * k))
    add(board("ammo_lid", [[(a[0] - 0.06, b[1], z), (b[0] + 0.05, b[1], z), (b[0] + 0.05, b[1] + 0.16, z), (a[0] - 0.06, b[1] + 0.16, z)] for z in (a[2] - 0.05, b[2] + 0.07)], m["post"], (0.655, 0.80), 0.5))
    for i, z in enumerate((a[2] + 0.55, b[2] - 0.55)):
        add(box(f"ammo_strap{i}", (a[0] - 0.1, a[1] - 0.04, z - 0.14), (b[0] + 0.09, b[1] + 0.21, z + 0.14), m["iron"], 0.0))
    add(box("ammo_stand", (a[0] + 0.1, low, a[2] + 0.1), (b[0] - 0.1, a[1], b[2] - 0.1), m["plank"], 0.0))
    can = (MID - 1.75, -1.7, -7.0)
    add(box("can", (can[0] - 0.42, low, can[2] - 0.95), (can[0] + 0.42, can[1], can[2] + 0.95), m["sheet"], 0.06))
    add(box("can_lid", (can[0] - 0.48, can[1] - 0.3, can[2] - 1.02), (can[0] + 0.48, can[1] + 0.06, can[2] + 1.02), m["iron"], 0.04))
    add(fk.pipe("can_handle", [(can[0], can[1], can[2] - 0.5), (can[0], can[1] + 0.34, can[2] - 0.42), (can[0], can[1] + 0.34, can[2] + 0.42), (can[0], can[1], can[2] + 0.5)], 0.07, m["bare"], bend=0.12, sides=5, steps=1))
    return parts


# The cargo box: half its width, its ends, its floor's underside and its rim.
BOX_HALF, BOX_Z, BOX_Y = 2.45, (-8.5, 4.9), (-3.5, 0.75)


def load(z, x):
    """How high the hides lie over the cargo box at z, x off the middle line: over what is stowed under them (a case, a sack, a long bundle: the
    middle of each, its half length and width, its height), down to the rim at the sides and ends."""
    swell = lambda d, half: min(1.0, max(0.0, (half + 0.95 - abs(d)) / 1.5)) ** 0.8
    high = max(h * swell(z - cz, hl) * swell(x - cx, hw) for cz, cx, hl, hw, h in ((-5.7, 0.35, 1.5, 1.05, 1.62), (-1.6, -0.55, 1.2, 0.85, 1.0), (2.0, 0.2, 1.95, 0.95, 1.32), (-1.8, 1.0, 5.2, 0.4, 0.72)))
    edge = min(1.0, (z - BOX_Z[0]) / 0.9, (BOX_Z[1] - z) / 0.9)
    return BOX_Y[1] + 0.16 + high * max(0.0, edge) ** 0.6 * max(0.0, 1 - (abs(x) / (BOX_HALF + 0.05)) ** 6)


def build_cargo(m):
    """The cargo sidecar: a box of planks on three timbers across the runners, its corners and middle in iron, what is stowed in it under a cover
    of hides sewn together and lashed down with three straps."""
    parts, rng = [], random.Random(5)
    add = parts.append
    (z0, z1), (y0, y1), w = BOX_Z, BOX_Y, BOX_HALF
    n = 4
    h = (y1 - y0) / n
    for k in range(n):
        a, b, out = y0 + k * h, y0 + (k + 1) * h - 0.05, (0.0, 0.045, 0.01, 0.05)[k]
        for side in (-1, 1):
            x = MID + side * (w + out)
            add(board(f"box_side{side}{k}", [[(x, a, z), (x, b, z), (x - side * THICK, b, z), (x - side * THICK, a, z)] for z in (z0 - 0.05 * (k % 2), z1 + 0.04 * (k % 3))], m["plank"],
                      BOARDS[(2 * k + (side > 0)) % 5], rng.random()))
            z = (z1 if side > 0 else z0) + side * (0.02 + out)
            add(board(f"box_end{side}{k}", [[(xx, a, z), (xx, b, z), (xx, b, z - side * THICK), (xx, a, z - side * THICK)] for xx in (MID - w + 0.1, MID + w - 0.1)], m["plank"],
                      BOARDS[(2 * k + 3 * (side > 0)) % 5], rng.random()))
    add(board("box_floor", [[(MID - w + 0.1, y0 + 0.04, z), (MID + w - 0.1, y0 + 0.04, z), (MID + w - 0.1, y0 + THICK, z), (MID - w + 0.1, y0 + THICK, z)] for z in (z0 + 0.1, z1 - 0.1)], m["plank"], (0.52, 0.90), 0.3))
    for i, z in enumerate((-6.3, -0.9, 2.95)):
        add(box(f"bearer{i}", (MID - w + 0.12, RUNNER_Y + RUNNER_R - 0.04, z - 0.26), (MID + w - 0.12, y0 + 0.02, z + 0.26), m["post"], 0.0))
    # The corners' irons, bolted.
    for sx in (-1, 1):
        for sz, z in ((-1, z0), (1, z1)):
            x, zz = MID + sx * (w + 0.11), z + sz * 0.13
            profile = [(x - sx * 0.62, zz), (x, zz), (x, zz - sz * 0.62), (x - sx * 0.08, zz - sz * 0.62), (x - sx * 0.08, zz - sz * 0.08), (x - sx * 0.62, zz - sz * 0.08)]
            add(loft(f"corner{sx}{sz}", [[(px, yy, pz) for px, pz in profile] for yy in (y0 - 0.02, y1 + 0.02)], m["iron"]))
            add(fk.bolts(f"corner_bolts{sx}{sz}", [((x, yy, zz - sz * 0.36), (sx, 0, 0)) for yy in (y0 + 0.6, y1 - 0.9)] + [((x - sx * 0.36, yy, zz), (0, 0, sz)) for yy in (y0 + 0.6, y1 - 0.9)],
                         m["bare"], 0.12, 0.08))
    for i, z in enumerate((-3.4, 1.0)):
        half = [(w + 0.11, y1 - 0.25), (w + 0.11, y0 - 0.06)]
        add(flat(f"box_strap{i}", [(MID - x, y, z) for x, y in half] + [(MID + x, y, z) for x, y in half[::-1]], 0.24, m["iron"]))
        add(fk.bolts(f"box_strap_bolts{i}", [((MID + side * (w + 0.16), y, z), (side, 0, 0)) for side in (-1, 1) for y in (y0 + 0.5, y0 + 2.1)], m["bare"], 0.12, 0.09))
    # Three hides sewn into a cover over the load, their hems outside the planks.
    xs = [-w * f for f in (0.98, 0.78, 0.5, 0.18)] + [w * f for f in (0.18, 0.5, 0.78, 0.98)]
    seams, uneven = (-3.75, 1.0), random.Random(9)

    def row(z, lift, end=0.0):
        """The cover across at z, lift over the load; an end's hem hangs down before the planks instead."""
        hems, outer = [y1 - 0.62 + uneven.uniform(-0.17, 0.17) for _ in range(2)], w + 0.25 + 0.8 * lift
        if end:
            side, over = y1 - 0.2, [y1 - 0.55 + uneven.uniform(-0.12, 0.12) for _ in xs]
        else:
            side, over = y1 + 0.02, [load(min(max(z, z0), z1), x) + lift for x in xs]
        return [(MID - outer, hems[0], z), (MID - outer, side, z)] + [(MID + x, y, z) for x, y in zip(xs, over)] + [(MID + outer, side, z), (MID + outer, hems[1], z)]

    sheets = []

    def lies(x, z):
        """How high the cover's sheets lie at z, x off the middle line."""
        highest = -99.0
        for rows in sheets:
            for q, r in zip(rows, rows[1:]):
                if q[0][2] <= z <= r[0][2] and r[0][2] > q[0][2]:
                    line = [Vector(p).lerp(Vector(s), (z - q[0][2]) / (r[0][2] - q[0][2])) for p, s in zip(q, r)][1:-1]
                    for p, s in zip(line, line[1:]):
                        if p.x <= MID + x <= s.x:
                            highest = max(highest, p.y + (s.y - p.y) * (MID + x - p.x) / (s.x - p.x))
        return highest

    for i, (a, b, mat) in enumerate(((z0 - 0.17, seams[0] + 0.2, "cover"), (seams[0] - 0.2, seams[1] + 0.2, "cover_pale"), (seams[1] - 0.2, z1 + 0.17, "cover"))):
        # Where two lap, both have a row at either end of the lap: the upper one lies on the lower all along.
        lift, inner = 0.07 * (i == 1), [a + 0.4] * (i > 0) + [b - 0.4] * (i < 2)
        first, last, count = inner[0] if i > 0 else a, inner[-1] if i < 2 else b, 5 if i == 1 else 4
        rows = [row(z, lift) for z in [a] * (i > 0) + [first + (last - first) * k / (count - 1) for k in range(count)] + [b] * (i < 2)]
        sheets.append(rows)
        rows = [row(a - 0.06, 0.0, -1)] * (i == 0) + rows + [row(b + 0.06, 0.0, 1)] * (i == 2)
        add(fk.grid(f"cover{i}", rows, m[mat], 0.09, outward=(MID, -6, -1)))
    for i, z in enumerate(seams):
        for k, x in enumerate((-2.0, -1.4, -0.7, 0.0, 0.7, 1.4, 2.0)):
            p, q = ((MID + x + dx, lies(x + dx, z + dz) + 0.05, z + dz) for dx, dz in ((-0.06, -0.38), (0.06, 0.38)))
            add(fk.bar(f"stitch{i}{k}", p, q, 0.1, 0.1, m["thong"], edge=0.0))
    # Three straps over it, down to hooks on the planks.
    for i, z in enumerate((-6.2, -1.3, 2.9)):
        path = [(-w - 0.37, y1 - 1.15), (-w - 0.37, y1 + 0.02)] + [(x, lies(x, z) + 0.06) for x in xs] + [(w + 0.37, y1 + 0.02), (w + 0.37, y1 - 1.15)]
        add(flat(f"lash{i}", [(MID + x, y, z) for x, y in path], 0.2, m["strap"]))
        for side in (-1, 1):
            add(box(f"lash_hook{i}{side}", (MID + side * (w + 0.28) - 0.17, y1 - 1.42, z - 0.27), (MID + side * (w + 0.28) + 0.17, y1 - 1.08, z + 0.27), m["bare"], 0.0))
    return parts
