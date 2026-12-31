"""The Goby's lines and measures, and the parts of it that are not of its plate: boards, cushions and rope, the console's gear and the wheel, the outboard's
clamps, steering, bed, chain case and leg, the lantern, the grapnel's winch and roller. goby_plate.py has the plates, build_goby.py puts it all together.
Everything is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward, origin at the physics box's middle); each part
takes the materials it is made of.
"""
import math
import os
import sys

import bmesh
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anchorkit  # noqa: E402
import formkit as fk  # noqa: E402
import ogre_mesh  # noqa: E402
from blendkit import B, OUT_DIR, box, cylinder, hull, mesh_object, mod_file, tube  # noqa: E402
from boatkit import Hull, ease  # noqa: E402

STERN, BOW, HALF, BOTTOM, WATER = -27.5, 27.5, 9.0, -3.0, -1.0
FLOOR, FOREDECK, FOREDECK_Z = 0.0, 2.6, 14.0
SEAT_TOP, BENCH_Z, FRONT_BENCH_Z, SEAT_X = 4.5, -12.0, 7.6, 3.6
# The console's middle across (the driver's side) and its faces along z.
CONSOLE_X, CONSOLE_BACK, CONSOLE_FRONT, CONSOLE_TOP = -3.6, -5.2, -2.2, 6.6
# The lantern's middle, under its bent pipe on the foredeck: MadBeepMod's light.
LAMP = (0.0, 7.0, 25.6)
# The outboard's swivel (MadBeepMod's motor part swings about the upright through it), the top of the bed over it that the engine stands on,
# and the drive case behind the engine: its front face from the swivel (each engine is moved along the bed until its driving end meets it).
MOTOR, BED, CASE = (0.0, 4.0, -28.3), 5.1, -3.1
# The screw's hub on the gearcase's end and its blades' length (the stock small one's: MadBeepMod's screw slot).
SCREW, SCREW_RADIUS = (0.0, -4.4, -31.3), 1.3
# The grapnel (anchorkit's, at ANCHOR_SCALE) on the port side of the bow, clear of the lantern's pipe: its rope from a hand winch on the
# foredeck (WINCH, the drum's middle) over a roller on the bow's rim (ROLLER, its radius), the grapnel stowed in the roller, its shank over it
# and its tines out past the bow (anchorkit.over_roller), held in by the rope.
ANCHOR_SCALE, ANCHOR_X = 1.0, 2.4
WINCH, DRUM_R, ROLLER, ROLLER_R = (ANCHOR_X, 4.1, 22.0), 0.35, (ANCHOR_X, 5.2, 28.3), 0.4

HULL = Hull(
    STERN, BOW,
    beam=lambda z: HALF - 4.5 * ease((z - 4) / 23.5),
    bottom=lambda z: BOTTOM + 3.2 * ease((z - 6) / 21.5),
    sheer=lambda z: 4.0 + 0.8 * ease((z - 4) / 23.5),
    flat=0.82, vee=0.5, thick=0.5, stations=23)

# goby_wood.png's boards across the image (u from, u to): a board shows one of them.
GRAIN = tuple((k / 4 + 0.004, (k + 1) / 4 - 0.004) for k in range(4))
# The inner face of the pad inside the transom that the outboard is clamped to, and the transom's top edge that its bracket hooks over.
PAD, TOP = STERN + 1.55, 3.93


# --- helpers --------------------------------------------------------------------------------------------------------------------------------

def shaded(ob, k):
    """ob's faces k times as light (blendkit.export_tiled's shade), its texture left where it lies."""
    delta = ob.data.attributes.new("shade_delta", "FLOAT", "FACE")
    for i in range(len(ob.data.polygons)):
        delta.data[i].value = k - 1
    return ob


def fold(t, lo, hi):
    """t run to and fro between lo and hi."""
    t %= 2 * (hi - lo)
    return lo + min(t, 2 * (hi - lo) - t)


def settled(parts, names):
    """The own UVs of the parts in the materials names (tiling the game's gate) kept to the middle of its image: its foot is dark and mossy, with
    handles over it, its top edge black."""
    for ob in parts:
        if ob.type == "MESH" and "uv_own" in ob.data.attributes and ob.data.materials[0].name in names:
            for d in ob.data.attributes["uv_own"].data:
                u, v, own = d.vector
                d.vector = (u, -fold(-v, 0.25, 0.95), own)
    return parts


def grained(ob, rng):
    """A formkit bar or pipe of timber with the grain along it: each of its faces shows a strip of one board of the texture."""
    u0, u1 = rng.choice(GRAIN)
    v0, data, tile = rng.random(), ob.data.attributes["uv_own"].data, ob.data.materials[0]["tile"]
    for poly in ob.data.polygons:
        got = [data[i].vector.copy() for i in poly.loop_indices]
        if got[0].z < 0.5:      # an end: the same board, seen flat
            n = poly.normal
            across = Vector((-n.y, n.x, 0)) if abs(n.z) < 0.9 else Vector((1, 0, 0))
            got = [Vector((c.cross(n).dot(across) / tile, c.dot(across) / tile, 1.0)) for c in (ob.data.vertices[ob.data.loops[i].vertex_index].co for i in poly.loop_indices)]
        low, wide = min(g.y for g in got), max(g.y for g in got) - min(g.y for g in got)
        k = min(1.0, (u1 - u0) / max(1e-6, wide))
        start = u0 + (u1 - u0 - wide * k) * (0.5 + 0.5 * math.sin(wide * 37.0))
        for i, g in zip(poly.loop_indices, got):
            data[i].vector = (start + (g.y - low) * k, g.x + v0, g.z)
    return ob


def board(name, rows, mat, rng, edge=0.08, shade=(0.8, 1.0)):
    """A board through rows of four game points along it, each its section: its face's two edges, then its back's from the second to the first. Its face and its
    back each show one board of the texture, its edges a strip beside that."""
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    verts = [[bm.verts.new(B(p)) for p in row] for row in rows]
    u0, u1 = rng.choice(GRAIN)
    if rng.random() >= 0.5:
        u0, u1 = u1, u0
    across = ((u0, u1), (u1, u1 + (u0 - u1) * 0.2), (u1, u0), (u0 + (u1 - u0) * 0.2, u0))
    v = [rng.random()]
    for a, b in zip(rows, rows[1:]):
        v.append(v[-1] + (Vector(b[0]) - Vector(a[0])).length / mat["tile"])
    for j in range(len(rows) - 1):
        for k, (ua, ub) in enumerate(across):
            q = (k + 1) % 4
            f = bm.faces.new((verts[j][k], verts[j][q], verts[j + 1][q], verts[j + 1][k]))
            for loop, uv in zip(f.loops, ((ua, v[j]), (ub, v[j]), (ub, v[j + 1]), (ua, v[j + 1]))):
                loop[layer] = Vector((*uv, 1.0))
    for end in (verts[0][::-1], verts[-1]):
        bm.faces.new(end)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return fk.bevel(shaded(mesh_object(name, bm, mat), rng.uniform(*shade)), edge, 1, 35)


def shifted(ob, du, dv=0.0):
    """ob's textures moved by du and dv tiles, to lay a seam of the image beside it."""
    shift = ob.data.attributes.new("uv_shift", "FLOAT2", "FACE")
    for i in range(len(ob.data.polygons)):
        shift.data[i].vector = (du, dv)
    return ob


def smooth_path(points, steps=4):
    """Points between points (Catmull-Rom), for a bent bar."""
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(pts[-1])]


def ring(name, centre, axis, radius, bar_r, mat, segments=16, sides=6):
    """A plain ring of round bar about axis: a collar, a turn of rope."""
    profile = [(math.sin(math.tau * k / sides) * bar_r, radius + math.cos(math.tau * k / sides) * bar_r) for k in range(sides + 1)]
    return fk.revolve(name, centre, axis, profile, mat, segments, caps=False)


def share(z, y):
    """The share of the side's height that y is at z."""
    return (y - HULL.bottom(z)) / (HULL.sheer(z) - HULL.bottom(z))


# --- amidships ------------------------------------------------------------------------------------------------------------------------------

def quilt(name, place, size, cols, rows, mat, rng, seam=0.42):
    """A stuffed cushion sewn through into cols by rows: place(s, t, h) its points, s along it and t across it from 0 to 1, h from 0 (its flat back)
    to 1 (its face at its fullest). size: its length and width, for the roundness of its rim."""
    nx, nr = cols * 5, rows * 5
    seed = rng.random() * 50

    def full(s, t):
        """How far the cover stands off the middle there."""
        rim = 1.0
        for a, long in ((s, size[0]), (t, size[1])):
            rim *= min(1.0, min(a, 1 - a) * long / 0.42 + 0.02) ** 0.5
        sewn = min(1.0, abs(math.sin(math.pi * cols * s)) * size[0] / cols / 0.7) ** 0.6 * (min(1.0, abs(math.sin(math.pi * rows * t)) * size[1] / rows / 0.7) ** 0.6 if rows > 1 else 1.0)
        return (0.34 + 0.66 * rim) * (1 - seam * (1 - sewn) * rim) * (1 + 0.16 * noise.noise(Vector((s * size[0] * 0.6 + seed, t * size[1] * 0.6, seed))))
    us = sorted({*(i / nx for i in range(nx + 1)), 0.012, 0.988})
    vs = sorted({*(j / nr for j in range(nr + 1)), 0.03, 0.97})
    loops = []
    for t in vs:
        loops.append([place(s, t, full(s, t)) for s in us] + [place(s, t, 0.0) for s in reversed(us)])
    return fk.capped(name, loops, mat)


def console_top(z):
    """How high the console's top lies at z: level from the front, then sloping down to the helmsman."""
    return CONSOLE_TOP - 0.06 - max(0.0, (CONSOLE_BACK + 1.25 - z)) * 0.86


def console_gear(add, iron, bare, knob_mat, dial_mat):
    """The two dials on the console's slope, and the throttle's lever on its left side."""
    x1, zb = CONSOLE_X + 3.0, CONSOLE_BACK
    n = Vector((0, 1.32, -1.11)).normalized()
    for k, (x, rad) in enumerate(((CONSOLE_X - 1.7, 0.56), (CONSOLE_X + 1.75, 0.42))):
        c = Vector((x, 6.02, zb + 0.6))
        add(fk.revolve(f"dial{k}", tuple(c), tuple(n), [(-0.05, rad), (0.16, rad), (0.2, rad - 0.05), (0.2, rad - 0.13), (0.1, rad - 0.14)], bare, 14))
        add(fk.revolve(f"dial_face{k}", tuple(c), tuple(n), [(0.02, rad - 0.1), (0.15, rad - 0.1)], dial_mat, 14))
    add(fk.revolve("throttle_plate", (x1 + 0.02, 5.0, zb + 1.3), (1, 0, 0), [(0.0, 0.62), (0.14, 0.62), (0.18, 0.5)], iron, 14))
    add(fk.pipe("throttle", [(x1 + 0.27, 5.0, zb + 1.3), (x1 + 0.27, 7.2, zb + 0.75)], 0.1, bare, sides=6))
    add(fk.revolve("throttle_knob", (x1 + 0.27, 7.1, zb + 0.77), (0, 1, -0.25), [(0.0, 0.12), (0.12, 0.22), (0.34, 0.22), (0.46, 0.1)], knob_mat, 8))


def wheel(add, mat, hub_mat, grip_mat, from_z, bar_r=0.15):
    """The steering wheel: a ring on four spokes, its shaft into the console, the rim's upper half wound with grip_mat."""
    x, y, z = CONSOLE_X, 5.0, CONSOLE_BACK - 0.9
    add(ring("wheel", (x, y, z), (0, 0, 1), 1.5, bar_r, mat, 24, 7))
    for q in range(4):
        a = math.pi * (0.25 + 0.5 * q)
        add(fk.pipe(f"wheel_spoke{q}", [(x, y, z), (x + 1.45 * math.cos(a), y + 1.45 * math.sin(a), z)], 0.1, mat, sides=6))
    add(fk.revolve("wheel_boss", (x, y, z - 0.22), (0, 0, 1), [(0.0, 0.26), (0.06, 0.38), (0.4, 0.4), (0.46, 0.24)], hub_mat, 12))
    add(fk.pipe("wheel_shaft", [(x, y, z), (x, y, from_z)], 0.17, mat, sides=8))
    add(fk.revolve("wheel_bearing", (x, y, from_z - 0.12), (0, 0, 1), [(0.0, 0.34), (0.05, 0.42), (0.3, 0.42)], hub_mat, 12))
    angles = np.radians(np.linspace(20, 160, 13))
    add(fk.pipe("wheel_grip", [(x + 1.5 * math.cos(a), y + 1.5 * math.sin(a), z) for a in angles], bar_r + 0.055, grip_mat, bend=0.05, sides=8, steps=1))


# --- the stern: the outboard and its stores --------------------------------------------------------------------------------------------------

def hand_screw(add, s, x, iron, bare, y=2.2):
    """One of the two screws the bracket is clamped with, with its bar."""
    add(fk.pipe(f"bracket_screw{s}", [(x, y, PAD - 0.1), (x, y, PAD + 1.1)], 0.17, bare, sides=7))
    add(fk.revolve(f"bracket_nut{s}", (x, y, PAD + 0.2), (0, 0, 1), [(0.0, 0.3), (0.3, 0.27)], iron, 8))
    add(fk.pipe(f"bracket_bar{s}", [(x - 0.14, y - s * 0.45, PAD + 0.98), (x + 0.14, y + s * 0.45, PAD + 0.98)], 0.09, bare, sides=6))


def steering(add, iron, bare, cord):
    """The steering: a grooved wheel under the bed, the rope round it, and its two ends, each over a sheave down through the floor to the console."""
    _, _, pz = MOTOR
    for s in (-1, 1):
        x = s * 1.12
        zs = PAD + 0.5
        add(fk.revolve(f"rope_sheave{s}", (x - 0.13, TOP + 0.06, zs), (1, 0, 0), [(0.0, 0.36), (0.06, 0.36), (0.13, 0.27), (0.2, 0.36), (0.26, 0.36)], bare, 12))
        add(hull(f"rope_lug{s}", [(x + dx, yy, zz) for dx in (0.17 * s, 0.3 * s) for yy, zz in ((TOP - 0.5, PAD + 0.2), (TOP + 0.15, PAD + 0.2), (TOP + 0.22, zs + 0.14), (TOP - 0.1, zs + 0.18))],
                 iron, 0.03))
        add(fk.pipe(f"rope_steer{s}", [(x, TOP + 0.43, pz), (x, TOP + 0.43, zs), (x, TOP - 0.1, zs + 0.37), (x, FLOOR - 0.2, zs + 0.37)], 0.085, cord, bend=0.4, sides=6))
    y = TOP + 0.26
    add(fk.revolve("motor_pin", (0, 0.0, pz), (0, 1, 0), [(0.0, 0.26), (BED - 0.36, 0.26)], bare, 10))
    add(fk.revolve("motor_wheel", (0, y, pz), (0, 1, 0), [(0.0, 0.5), (0.0, 1.2), (0.09, 1.2), (0.17, 1.05), (0.25, 1.2), (0.34, 1.2), (0.34, 0.5)], iron, 20))
    add(ring("motor_wheel_rope", (0, y + 0.17, pz), (0, 1, 0), 1.12, 0.085, cord, 20, 5))


def bed(add, iron, bare):
    """The bed that takes any light engine as it is: two rails on a saddle over the swivel, a plate between them, and a bar through their fore ends to
    lift and tilt the motor by."""
    _, _, pz = MOTOR
    for k, x in enumerate((-1.42, 1.42)):
        add(fk.bar(f"motor_rail{k}", (x, BED - 0.27, pz + CASE - 0.1), (x, BED - 0.27, pz + 2.75), 0.8, 0.54, iron, edge=0.08))
    add(box("motor_bed", (-1.06, BED - 0.28, pz - 3.0), (1.06, BED - 0.05, pz + 2.0), bare, 0.04))
    add(box("motor_saddle", (-1.7, BED - 0.62, pz - 1.1), (1.7, BED - 0.3, pz + 1.1), iron, 0.06))
    add(fk.pipe("motor_handle", [(-2.35, BED - 0.27, pz + 2.35), (2.35, BED - 0.27, pz + 2.35)], 0.2, bare, sides=8))


# The two wheels in the chain case, the lower and the upper one: how high they lie, and the case's radius round each.
CHAIN = ((2.95, 0.98), (BED + 2.2, 1.85))


def chain_outline(grow=0.0):
    """The chain case's outline (x, y) round its two wheels: the upper round from +x over the top, then the lower one."""
    (y0, r0), (y1, r1) = CHAIN
    lean = math.asin((r1 - r0) / (y1 - y0))
    pts = [(math.cos(a) * (r1 + grow), y1 + math.sin(a) * (r1 + grow)) for a in np.linspace(-lean, math.pi + lean, 15)]
    return pts + [(math.cos(a) * (r0 + grow), y0 + math.sin(a) * (r0 + grow)) for a in np.linspace(math.pi + lean, math.tau - lean, 9)]


def chain_case(add, iron, bare):
    """The chain case behind the engine, from its driving end down to the leg's head: a cast tray, its cover bolted on all round."""
    gz = MOTOR[2] + CASE
    (y0, _), (y1, _) = CHAIN
    for name, grow, za, zb, edge in (("tray", 0.0, gz - 0.5, gz, 0.06), ("flange", 0.2, gz - 0.62, gz - 0.4, 0.04), ("cover", -0.06, gz - 1.0, gz - 0.55, 0.14)):
        add(fk.bevel(shifted(fk.capped(f"motor_{name}", [[(x, y_, z) for x, y_ in chain_outline(grow)] for z in (za, zb)], iron), 0.64, 0.55), edge, 2, 40))
    ring_ = chain_outline(0.08)
    add(fk.bolts("motor_case_bolts", [((*ring_[q], gz - 0.62), (0, 0, -1)) for q in (0, 3, 7, 11, 14, 17, 20)], bare, 0.13, 0.12))
    for name, y_, r in (("over", y1, 0.95), ("under", y0, 0.55)):
        add(shifted(fk.revolve(f"motor_boss_{name}", (0, y_, gz - 0.98), (0, 0, -1), [(0.0, r), (0.1, r * 0.92), (0.16, r * 0.6), (0.18, r * 0.2)], bare, 14), 0.64, 0.55))


def leg(add, iron, bare):
    """The leg: its head a housing for the bevel wheels, held to the swivel by two yokes, then flat, its edges drawn out, down to the gearcase with the
    screw (the fitted item, drawn turning by MadBeepMod on SCREW and swung with it), a fin over it and a skeg under it."""
    _, _, pz = MOTOR
    gz, y0 = pz + CASE, CHAIN[0][0]
    add(fk.revolve("motor_head", (0, y0, gz - 0.05), (0, 0, 1), [(0.0, 0.84), (1.5, 0.84), (2.1, 0.72), (2.45, 0.5), (2.5, 0.2)], iron, 14))

    def section(y_, zr, zf, w):
        return [(fk.superellipse(w, zr, zf, 2.0, a)[0], y_, fk.superellipse(w, zr, zf, 2.0, a)[1]) for a in range(0, 360, 30)]
    add(fk.capped("motor_leg", [section(*r) for r in ((y0 - 0.1, -30.85, -28.88, 0.66), (1.9, -30.7, -28.85, 0.56), (0.0, -30.45, -28.85, 0.47), (-3.0, -30.35, -28.85, 0.42),
                                                      (-4.4, -30.6, -28.7, 0.5))], iron))
    for q, y_ in enumerate((0.25, 3.69)):
        add(hull(f"motor_yoke{q}", [(x, yy, z) for yy in (y_ - 0.16, y_ + 0.16) for x, z in ((-0.46, pz + 0.36), (0.46, pz + 0.36), (-0.5, pz - 1.0), (0.5, pz - 1.0))], bare, 0.05))
    add(hull("motor_fin", [(s * x, y_, z) for s in (-1, 1) for y_ in (-3.3, -3.08) for x, z in ((0.5, -28.2), (1.15, -29.2), (1.3, -31.3))], iron, 0.05))
    add(fk.revolve("motor_gearcase", (0, SCREW[1], -31.05), (0, 0, 1), [(0.0, 0.42), (0.12, 0.58), (1.6, 0.62), (2.5, 0.46), (2.95, 0.12)], iron, 12))
    add(hull("motor_skeg", [(x, y_, z) for x in (-0.1, 0.1) for y_, z in ((-4.8, -30.6), (-4.8, -28.9), (-5.9, -30.7), (-5.9, -30.0))], iron, 0.03))


def lifted(parts):
    """The game's gate moved up on the parts that show it where they lie: on the bed that is its foot, dark and mossy."""
    for ob in parts:
        if "uv_own" not in ob.data.attributes:
            shifted(ob, 0.3, 0.5)
    return parts


def bearers(iron, bare):
    """What an engine without feet stands on (its origin on the bed, under the lugs on the sides of an aero engine's case): two uprights, a pad on
    each, on two flat bars that lie on the bed's rails and reach out ahead of them."""
    parts = []
    for s in (-1, 1):
        parts.append(hull(f"bearer{s}", [(s * x, y, z) for x0, x1, y, w in ((1.1, 1.62, 0.2, 0.52), (0.86, 1.34, 2.3, 0.4)) for x in (x0, x1) for z in (-w, w)], iron, 0.06))
        parts.append(box(f"bearer_foot{s}", (min(s * 1.0, s * 1.84), -0.02, -3.6), (max(s * 1.0, s * 1.84), 0.3, 0.7), iron, 0.05))
        parts.append(box(f"bearer_pad{s}", (min(s * 0.72, s * 1.46), 2.2, -0.55), (max(s * 0.72, s * 1.46), 2.42, 0.55), bare, 0.05))
        parts.append(fk.bolts(f"bearer_bolts{s}", [((s * 1.42, 0.3, z), (0, 1, 0)) for z in (-3.2, -2.2)], bare, 0.17, 0.16))
    parts.append(fk.bar("bearer_tie", (-1.2, 0.75, 0), (1.2, 0.75, 0), 0.4, 0.4, iron, up=(0, 0, 1), edge=0.05))
    return lifted(parts)


def cradle(iron, bare):
    """What the inline-four stands on (its origin the engine's own): a knee under each of the mounts on its block, bolted to the bed's rails, and a beam
    across them under its bell housing."""
    parts, z = [], 1.5
    for s in (-1, 1):
        parts.append(hull(f"cradle_knee{s}", [(s * x, y, z + w) for x0, x1, y, wide in ((1.14, 1.72, 0.18, 0.5), (1.26, 1.74, 1.42, 0.34)) for x in (x0, x1) for w in (-wide, wide)], iron, 0.05))
        parts.append(box(f"cradle_foot{s}", (min(s * 1.04, s * 1.82), -0.02, z - 0.95), (max(s * 1.04, s * 1.82), 0.24, z + 0.85), iron, 0.05))
        parts.append(box(f"cradle_pad{s}", (min(s * 1.16, s * 1.92), 1.36, z - 0.46), (max(s * 1.16, s * 1.92), 1.61, z + 0.46), bare, 0.04))
        parts.append(fk.bolts(f"cradle_bolts{s}", [((s * 1.42, 0.24, z + w), (0, 1, 0)) for w in (-0.73, 0.67)] + [((s * 1.76, 1.6, z), (0, 1, 0))], bare, 0.14, 0.13))
    parts.append(fk.bar("cradle_beam", (-1.8, 0.31, -2.75), (1.8, 0.31, -2.75), 0.5, 0.64, iron, up=(0, 0, 1), edge=0.05))
    return lifted(parts)


def coil(add, name, at, radius, bar_r, mat, rng, way=1):
    """A rope coiled down on the floor: turns inside turns, a second lay of them on the first; its end lies off to +x (way 1) or -x."""
    x, y, z = at
    for layer, turns in enumerate((3, 2)):
        for i in range(turns):
            r = radius - (i + 0.5 * layer) * 2.0 * bar_r
            add(ring(f"{name}{layer}{i}", (x + rng.uniform(-0.07, 0.07), y + bar_r + 1.6 * bar_r * layer, z + rng.uniform(-0.07, 0.07)),
                     (rng.uniform(-0.05, 0.05), 1, rng.uniform(-0.05, 0.05)), r, bar_r, mat, 16, 5))
    # Its end, off over the floor.
    add(fk.pipe(f"{name}_end", smooth_path([(x + way * radius * u, y + bar_r, z + v) for u, v in ((0.75, -radius * 0.7), (1.25, 0.1), (1.2, 1.0), (1.7, 1.5))], 4), bar_r, mat, bend=0.1, sides=5, steps=1))


# --- the bow --------------------------------------------------------------------------------------------------------------------------------

def lamp(add, iron, glass, k=0.82):
    """The lantern: an amber glass in an iron cage under a hat, its ring on the pipe's end."""
    x, y, z = LAMP
    add(fk.revolve("lamp_glass", (x, y - 0.95 * k, z), (0, 1, 0), [(0.0, 0.55 * k), (0.15 * k, 0.74 * k), (1.6 * k, 0.74 * k), (1.8 * k, 0.5 * k)], glass, 10))
    add(fk.revolve("lamp_foot", (x, y - 1.25 * k, z), (0, 1, 0), [(0.0, 0.7 * k), (0.05 * k, 1.0 * k), (0.35 * k, 1.0 * k), (0.4 * k, 0.6 * k)], iron, 10))
    add(fk.revolve("lamp_hat", (x, y + 0.8 * k, z), (0, 1, 0), [(0.0, 0.8 * k), (0.0, 1.18 * k), (0.18 * k, 1.15 * k), (0.62 * k, 0.45 * k), (0.95 * k, 0.4 * k), (1.0 * k, 0.2 * k)], iron, 10))
    for q in range(4):
        a = math.tau * (q + 0.5) / 4
        px, pz = x + math.cos(a) * 0.88 * k, z + math.sin(a) * 0.88 * k
        add(fk.bar(f"lamp_bar{q}", (px, y - 0.95 * k, pz), (px, y + 0.9 * k, pz), 0.17, 0.17, iron, up=(1, 0, 0.01), edge=0.0))
    add(ring("lamp_ring", (x, y + 1.95 * k + 0.12, z), (1, 0, 0), 0.26, 0.07, iron, 10, 5))


def anchor():
    """The grapnel stowed in its roller: its hawse, its turn and its ring's place (anchorkit.over_roller)."""
    return anchorkit.over_roller(ANCHOR_X, ROLLER, ROLLER_R, 1.5, math.radians(6), ANCHOR_SCALE)


ROPE_R = anchorkit.ROPE_RADIUS * ANCHOR_SCALE


def winding(add, iron, bare, drum_mat, grip_mat, cord):
    """The winch's drum with the rope wound on it, a ratchet and its pawl, and the crank."""
    x, y, z = WINCH
    add(fk.revolve("winch_drum", (x - 0.58, y, z), (1, 0, 0), [(0.0, DRUM_R), (1.16, DRUM_R)], drum_mat, 12))
    for layer, turns in enumerate((5, 4)):
        for i in range(turns):
            add(ring(f"winch_rope{layer}{i}", (x + (2 * i - turns + 1) * ROPE_R, y, z), (1, 0, 0), DRUM_R + ROPE_R + 1.7 * ROPE_R * layer, ROPE_R, cord, 14, 4))
    add(fk.revolve("winch_ratchet", (x - 0.98, y, z), (1, 0, 0), [(0.0, 0.42), (0.12, 0.42)], bare, 9))
    add(fk.pipe("winch_pawl", [(x - 0.92, y + 0.72, z - 0.42), (x - 0.92, y + 0.36, z - 0.08)], 0.07, iron, sides=5))
    crank(add, iron, grip_mat, x + 0.7)


def crank(add, iron, grip_mat, sx):
    """The winch's crank, from sx on its shaft."""
    _, y, z = WINCH
    add(fk.pipe("winch_crank", [(sx, y, z), (sx + 0.32, y, z), (sx + 0.34, y - 0.12, z - 1.0), (sx + 1.05, y - 0.12, z - 1.0)], 0.1, iron, bend=0.12, sides=6, steps=2))
    add(fk.revolve("winch_grip", (sx + 0.44, y - 0.12, z - 1.0), (1, 0, 0), [(0.0, 0.14), (0.3, 0.2), (0.62, 0.15)], grip_mat, 8))


def roller(add, iron, bare, drum_mat, cord, cap_top):
    """The roller between two cheek plates on a strap over the bow's top (cap_top), and the rope from the winch over it to the stowed grapnel's ring."""
    x, y, z = WINCH
    rx, ry, rz = ROLLER
    add(box("roller_strap", (rx - 0.7, cap_top - 0.03, BOW - 1.15), (rx + 0.7, cap_top + 0.12, BOW + 0.32), iron, 0.03))
    for k, side in enumerate((-1, 1)):
        add(hull(f"roller_cheek{k}", [(rx + side * 0.5 + dx, yy, zz) for dx in (-0.09, 0.09) for yy, zz in ((cap_top + 0.02, BOW - 0.95), (4.62, BOW + 0.2), (4.62, rz + 0.25), (5.0, rz + 0.55),
                 (ry + 0.55, rz + 0.45), (ry + 0.72, rz - 0.1), (ry + 0.6, BOW - 0.6))], iron, 0.03))
    add(cylinder("roller", ROLLER, ROLLER_R, 0.84, drum_mat, axis="x", segments=12, bevel=0.05))
    add(fk.pipe("roller_pin", [(rx - 0.75, ry, rz), (rx + 0.75, ry, rz)], 0.13, bare, sides=7))
    _, turn, ring_at = anchor()
    tied = Vector(ring_at) + turn @ Vector((0.0, -0.28 * ANCHOR_SCALE, 0.0))
    add(tube("anchor_rope", [(x, y + DRUM_R + 4 * ROPE_R, z + 0.1), tuple(tied)], ROPE_R, cord))


def roll(add, name, a, b, radius, mat, tie, rng):
    """A sail rolled up and tied, from a to b: the ties drawn into it, its turns showing at its ends, its loose edge along its top."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    u = d.cross(Vector((0, 1, 0))).normalized()
    v = u.cross(d)
    ties, end = (0.2, 0.78), ((0.016, 0.24), (0.0, 0.30), (0.0, 0.46), (0.014, 0.50), (0.014, 0.64), (-0.004, 0.68), (-0.004, 0.84), (0.004, 0.96))
    lines = [*end, *((t, 1.0 - 0.13 * max(0.0, 1 - min(abs(t - k) for k in ties) / 0.06) + 0.06 * noise.noise(Vector((t * 17, 3.0, 1.0)))) for t in (0.05, 0.12, 0.17, 0.2, 0.23, 0.3, 0.4, 0.5, 0.6, 0.68, 0.75, 0.78, 0.81, 0.88, 0.95)),
             *((1 - t, r) for t, r in end[::-1])]
    rows = []
    for t, r in lines:
        c = a.lerp(b, t)
        rows.append([tuple(c + (u * math.cos(w) + v * max(-0.86, math.sin(w) * 0.94)) * radius * r * (1 + 0.05 * noise.noise(Vector((t * 8, w, 7.0))))) for w in (math.tau * k / 14 for k in range(14))])
    add(fk.capped(name, rows, mat))
    # Its loose edge, a flap along the top.
    flap = [[tuple(a.lerp(b, 0.02 + 0.96 * q / 6) + (u * math.cos(w) + v * math.sin(w) * 0.92) * radius * r) for w, r in ((0.35, 1.0), (0.8, 1.06), (1.25, 1.08))] for q in range(7)]
    add(fk.grid(f"{name}_flap", flap, mat, 0.09, outward=tuple(a.lerp(b, 0.5) - v * 5)))
    for q, t in enumerate(ties):
        for e in (-0.012, 0.012):
            add(ring(f"{name}_tie{q}{e}", tuple(a.lerp(b, t + e) + v * 0.03), tuple(d), radius * 1.02, 0.08, tie, 14, 4))


def stock_engine(name, along, mat):
    """The stock engine's mesh (build_engines.py's, in the mod folder) on the bed where the game draws it, along units ahead of the swivel: for the
    window's picture."""
    bm = bmesh.new()
    at = Vector((MOTOR[0], BED, MOTOR[2] + along))
    for part in ogre_mesh.read(mod_file(os.path.join(OUT_DIR, f"madbeep_engine_{name}.mesh"))):
        verts = [bm.verts.new(B(Vector(p) + at)) for p in part.positions]
        for t in part.triangles:
            bm.faces.new([verts[i] for i in t])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    return mesh_object("stock_engine", bm, mat)
