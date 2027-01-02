"""Builds the Shell in Blender (headless) and writes the game meshes: half a great turtle's shell turned on its back, long and narrow, a fast scout for
two. Poles are thrust through its sides and lashed across its lip; a hide slung between them is the bench. Two more run out over the open
stern with a round of wood on them, on which the engine turns with its leg and screw.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/shell/build.py -- <textures dir> <out dir> [--picture <png>]

Writes madbeep_shell_body.mesh, the motor's madbeep_shell_motor.mesh (its origin on its swivel, MOTOR: the engine is the fitted item's own mesh, on
the bearers at MOUNT), the tanks' madbeep_shell_tank.mesh (its origin on its slot's mount) with the left one's hose, the front bay's _seats, _cargo and
_turret, the armour's _armour_scrap (kits.py) and madbeep_shell_shell.material; shell_horn.png is made when it is missing (hull.texture). The
grapnel is build_anchors.py's mesh, hung over the bow's lip (its hawse and stowed pose are printed for Shell.cs); the screw is the fitted item's
mesh, turning on the gearcase (SCREW).

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward, origin at the physics box's middle):
the box is 16 by 6 by 58, floating 1.25 deep, so the water is at y -1.75; the shell's inside stays over it.
"""
import math
import os
import random
import sys

import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (B, OUT_DIR, PICTURE, bake_vertex_ao, icons_due, join, mesh_object, mod_file, picture, project, reset, tangents, tiled_material,  # noqa: E402
                             write_tiled_materials)
from common.formkit import capped, grid, pipe, prism, revolve, sweep  # noqa: E402
from common.ogre_mesh import mesh_file_multi  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from vehicles.shell import kits  # noqa: E402
from vehicles.shell.hull import HORN, Shell, n3, texture  # noqa: E402
from vehicles.shell.poles import carve, cords, cross_lashing, hewn, lashing, pole, rope, through  # noqa: E402

# The riders' seat points (Shell.cs's), in the low pose: the floor is 2.5 over them, the hide 4.5.
SEAT_X, SEAT_Y, SEAT_Z = 3.3, -2.5, -13.0
# The poles through the sides that carry the bench (y, z, radius), the beam behind it and the pole ahead of the knees, both on the lip (z, thickness).
FRONT, REAR = (1.95, -9.7, 0.72), (1.05, -14.0, 0.66)
BEAM_Z, BEAM_W, BEAM_H = -15.1, 1.7, 1.6
DASH_Z, DASH_R = -3.9, 0.56
# The motor's two poles from under the beam to their ends astern, its swivel, its screw's hub (Shell.cs's Motor and Screw) and the top of
# the bearers the engine stands on (its slot's Mount).
RUN = ((1.95, 3.91, -14.4), (2.25, 2.0, -31.6), 0.68)
MOTOR, SCREW, MOUNT = (0.0, 3.2, -28.4), (0.0, -4.4, -31.0), (0.0, 4.42, -28.1)
# How high in the round of wood under the engine the helm ropes' groove lies.
GROOVE = 0.21
# The steering yoke's hub, where the driving pose holds it (riders.WHEEL over the seat's point), and its lean.
HUB, HUB_LEAN = (-SEAT_X, SEAT_Y + 9.0, SEAT_Z + 4.4), math.radians(25)
# Where on the lip (z) the lantern's rib is lashed, starboard, and the grapnel hung, port; the sewn crack, port; the basket with its rope (x, z).
RIB_Z, GRAPNEL_Z, CRACK_Z, BASKET = 25.4, 25.6, 20.4, (1.35, 19.6)
# The right tank's keg (its slot's Mount); the left one has the same place on its side.
KEG = Vector((-4.75, 1.35, -18.7))

SH = Shell()


def materials():
    """What it is made of. Those with the same "as" are one material in the game: they differ in tint and tile only, and those lie in the mesh."""
    def T(name, into, texture, tile, normal=None, **more):
        m = tiled_material(name, texture, tile, normal, **more)
        m["as"] = into
        return m
    bone = ("Bone", "Scratch_C_45.dds")
    return {
        "horn": T("Horn", "Horn", HORN, 20, own=True, rough=0.78, tint=(0.66, 0.66, 0.66)),
        "pearl": T("Pearl", "Horn", HORN, 20, own=True, rough=0.78, tint=(0.325, 0.285, 0.24)),
        "raw": T("Raw", *bone, 9, "Scratch_C_45_n.dds", rough=0.8, tint=(0.39, 0.33, 0.265)),
        "bone": T("OldBone", *bone, 8, "Scratch_C_45_n.dds", rough=0.8, tint=(0.47, 0.395, 0.315)),
        "timber": T("Timber", "Timber", "bough.png", 11, own=True, rough=0.88, tint=(0.37, 0.30, 0.235)),
        "wet": T("Wet", "Timber", "bough.png", 10, own=True, rough=0.88, tint=(0.26, 0.205, 0.16)),
        "scale0": T("Scale0", "Horn", HORN, 20, own=True, rough=0.78, tint=(0.66, 0.655, 0.65)),
        "scale1": T("Scale1", "Horn", HORN, 20, own=True, rough=0.78, tint=(0.78, 0.76, 0.735)),
        "scale2": T("Scale2", "Horn", HORN, 20, own=True, rough=0.78, tint=(0.57, 0.545, 0.525)),
        "hollow": T("Hollow", "Horn", HORN, 20, own=True, rough=0.78, tint=(0.325, 0.285, 0.24)),
        "hide": T("Hide", "Hide", "Leatheresque_DIF.dds", 10, "Leatheresque_NML.dds", rough=0.88, tint=(0.36, 0.31, 0.295)),
        "rawhide": T("Rawhide", "Hide", "Leatheresque_DIF.dds", 12, "Leatheresque_NML.dds", rough=0.88, tint=(0.45, 0.415, 0.40)),
        "rope": T("Rope", "Rope", "rope.png", 3, own=True, rough=0.9, tint=(0.36, 0.365, 0.375)),
        "cord": T("Cord", "Rope", "rope.png", 1.7, own=True, rough=0.9, tint=(0.37, 0.38, 0.39)),
        "cane": T("Cane", "Rope", "rope.png", 2.2, own=True, rough=0.9, tint=(0.42, 0.41, 0.39)),
        "iron": T("Iron", "Iron", "BoneLoop_DIF_WHITE_HI.dds", 9, "BoneLoop_NML.dds", rough=0.7, metal=0.3, tint=(0.40, 0.375, 0.36)),
        "rust": T("Rust", "Iron", "BoneLoop_DIF_WHITE_HI.dds", 9, "BoneLoop_NML.dds", rough=0.7, metal=0.3, tint=(0.36, 0.295, 0.25)),
        "pitch": T("Pitch", "Timber", "bough.png", 9, own=True, rough=0.88, tint=(0.15, 0.125, 0.11)),
        "amber": T("Amber", "Amber", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.68, 0.32)),
    }


# --- cutting and binding ---------------------------------------------------------------------------------------------------------------------

def bind(name, m, s, out, low, top, half, square, turns=4, r=0.16, deep=1.15):
    """A thing lying across the lip at s, along out (the way outboard), between the heights low and top and half wide (the smaller square, the squarer), tied down to
    it: turns of rope over it, those outside the shell and those inside it going into the same two holes under its edges. Returns the rope and the holes."""
    at, out = SH.lip(s), Vector(out)
    along = Vector((out.z, 0, -out.x))
    ends = sorted((s + d * (half + 0.2) for d in (-1, 1)), key=lambda q: -SH.rim(q).dot(along))
    lines = []
    for i in range(turns):
        off = (i - (turns - 1) / 2) * 1.85 * r
        feet = []
        for e in ends:
            p, n = SH.wall(e + 0.09 * (i % 2 - 0.5), deep, off > 0)
            feet.append([p - n * 0.35, p + n * 0.12])
        over = []
        for k in range(7):
            c, y = math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)
            at.y = low + (top + 0.8 * r - low) * y ** square
            over.append(at + out * off + along * ((half + 0.85 * r) * math.copysign(abs(c) ** square, c)))
        lines.append(feet[0] + over + feet[1][::-1])
    return cords(name, lines, r, m["rope"], sides=6), [hole(e, deep) for e in ends]


def hole(s, l):
    p, n = SH.wall(s, l, True)
    return p, n


# --- the boat --------------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts, holes = [], []
    add = parts.append
    shell = SH.build("shell", m["horn"], m["pearl"])
    floor(m, add)
    backbone(m, add)
    through_wall = bench(m, add, holes)
    dash(m, add, holes)
    steering(m, add, holes)
    motor_poles(m, add, holes)
    add(tank_hose(m, KEG))
    lantern_rib(m, add, holes)
    grapnel_rope(m, add, holes)
    laced(m, add, holes)
    for i, (p, seed) in enumerate(through_wall):
        rng = random.Random(seed)
        ring = [(q * math.cos(math.tau * k / 11), q * math.sin(math.tau * k / 11)) for k, q in enumerate(rng.uniform(0.86, 1.04) for _ in range(11))]
        carve(shell, [prism(f"hole{i}", p, (1, 0, 0), ring, 3.0)], m["raw"])
    chips(shell, m)
    crack(shell, m, add, holes)
    bores = []
    for i, (p, n, *r) in enumerate(holes):
        r = r[0] if r else 0.27
        bores.append(prism(f"bore{i}", p, n, [(r * math.cos(math.tau * k / 8), r * math.sin(math.tau * k / 8)) for k in range(8)], 1.1))
    carve(shell, bores, m["pitch"])
    return [shell] + parts


def chips(shell, m):
    """What the lip has lost: bites where the horn split off slantwise, wide at the edge and shallow below, the raw bone in them."""
    rng = random.Random(5)
    half = SH.half
    for i, z, side, wide, deep in ((1, 18.2, -1, 1.5, 0.95), (2, 12.6, 1, 0.9, 0.5), (3, 8.4, 1, 0.55, 0.35), (4, 4.2, -1, 0.7, 0.42), (5, -1.2, -1, 1.2, 0.6),
                                   (6, 0.6, 1, 1.7, 0.85), (10, 21.8, -1, 0.5, 0.35)):
        s = SH.s_at(z, side)
        p = SH.lip(s)
        _, n, up = SH.inner(s, 0.0)
        t = (SH.lip(s + 0.4) - SH.lip(s - 0.4)).normalized()
        # A lump of a stone's shape, set outside the lip and tilted, so that it takes more off the outside than off the inside.
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)
        at = p + up * (0.95 - deep) + n * 0.32
        for v in bm.verts:
            a, b, c = v.co
            k = 1 + 0.16 * n3(a * 3 + i, b * 3, c * 3, 1.0)
            v.co = B(at + t * (a * wide * k) + up * (b * 0.95 * k) + n * (c * 1.0 * k) - n * (b * 0.35))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        carve(shell, [mesh_object(f"chip{i}", bm, m["raw"])], m["raw"])


def crack(shell, m, add, holes):
    """The crack that let the bow's side gape, from the lip down into the big plate, sewn shut with wire."""
    s0 = SH.s_at(CRACK_Z, 1)
    line = ((-0.05, -0.6), (0.0, 0.1), (0.42, 1.0), (-0.10, 1.9), (0.34, 2.9), (0.02, 3.8), (0.25, 4.9))
    rows = []
    for k, (d, l) in enumerate(line):
        p, n = SH.wall(s0 + d, max(l, 0.0), True)
        up = SH.inner(s0 + d, max(l, 0.0))[2]
        side, wide = up.cross(n).normalized(), 0.13 - 0.018 * k
        p = p + up * max(0.0, -l)
        rows.append([tuple(p + side * a + n * b) for a, b in ((wide, 0.9), (wide, -1.5), (-wide, -1.5), (-wide, 0.9))])
    carve(shell, [capped("crack", rows, m["pitch"])], m["pitch"])
    lines = []
    for l, slant in ((0.55, 0.12), (1.40, -0.10), (2.35, 0.16), (3.30, -0.05), (4.20, 0.10)):
        d = next(a + (b - a) * (l - la) / (lb - la) for (a, la), (b, lb) in zip(line, line[1:]) if l <= lb)
        ends = [(s0 + d + side * 0.62, l + side * slant) for side in (-1, 1)]
        holes += [(*SH.wall(s, q, True), 0.13) for s, q in ends]
        for outside in (True, False):
            (a, na), (b, nb) = (SH.wall(s, q, outside) for s, q in ends)
            lines.append([a - na * 0.18, a + na * 0.07, (a + b) / 2 + (na + nb) * 0.06, b + nb * 0.07, b - nb * 0.18])
    add(cords("stitches", lines, 0.075, m["iron"], sides=5))


def floor(m, add):
    """Split poles laid along the bottom, flat side up: the riders' feet and the bay's load lie on them out of the wet."""
    rng = random.Random(3)
    for k, (x, z0, z1) in enumerate(((-4.45, -20.2, 4.6), (-2.68, -21.0, 13.6), (-0.90, -20.6, 15.4), (0.92, -21.2, 14.4), (2.70, -20.4, 15.0), (4.48, -20.0, 5.8))):
        a, b = Vector((x, 0, z0)), Vector((x * (0.90 if abs(x) < 4 else 0.97), 0, z1))
        for p in (a, b):
            p.y = -0.27 + (0.10 if abs(x) > 4 else 0) + rng.uniform(-0.03, 0.02)
        add(hewn(f"floor{k}", a, b, 1.55 + rng.uniform(-0.1, 0.08), 0.52, m["timber"], segments=8, rough=0.09, seed=30 + k, chamfer=0.30))
    # Two sticks across hold them down; they mark the bay's place.
    for k, (z, half) in enumerate(((-1.7, 5.5), (13.2, 3.4))):
        add(pole(f"batten{k}", [(-half, 0.20, z + 0.2), (0, 0.14, z), (half, 0.20, z - 0.15)], 0.30, m["timber"], 0.26, sides=7, crook=0.06, seed=40 + k))
        for side in (-1, 1):
            add(lashing(f"batten_tie{k}{side}", (side * (half - 0.8), 0.06, z + side * -0.1), (1, 0, 0), 0.36, 0.42, 3, 0.10, m["cord"], segments=8, seed=43 + k + side))


def backbone(m, add):
    """The beast's backbone, left in the shell where it runs up into the bow: knuckle after knuckle, smaller toward the tail."""
    rng = random.Random(6)
    z, ends = 12.9, [12.9]
    while z < 27.2:
        z += (1.55 - 0.045 * len(ends)) * rng.uniform(0.93, 1.07)
        ends.append(z)
    rows = []
    for k, (a, b) in enumerate(zip(ends, ends[1:])):
        size = (1.0 - 0.055 * k) * rng.uniform(0.94, 1.06)
        for t, w, h in ((0.04, 0.50, 0.34), (0.24, 0.86, 0.60), (0.52, 0.66, 0.80), (0.80, 0.88, 0.62)):
            zz = a + (b - a) * t
            y = (SH.inner_y(0.8, zz) + SH.inner_y(-0.8, zz)) / 2 - 0.10
            rows.append([(math.cos(q) * w * size * (0.8 if h > 0.75 and i in (2, 4) else 1.0), y + (0.05 + math.sin(q) * h) * size, zz) for i, q in
                         enumerate(math.radians(-12 + 204 * i / 6) for i in range(7))])
    add(grid("backbone", rows, m["bone"], outward=(0, -20, 0)))


def bench(m, add, holes):
    """Two poles thrust through the shell's sides, a beam lashed across the lip behind them, and a great hide slung from the beam over both: the
    bench and its back in one."""
    walls = []
    for k, (y, z, r) in enumerate((FRONT, REAR)):
        x0, x1 = (-9.9, 9.3) if k == 0 else (-9.2, 9.8)
        way = [(x0, y + 0.05, z + 0.2), (-3.5, y - 0.03, z - 0.08), (3.5, y, z + 0.08), (x1, y + 0.05, z - 0.15)]
        add(pole(f"pole{k}", way, r * 1.03, m["timber"], r * 0.97, sides=9, crook=0.07, seed=3 + k))
        for side in (-1, 1):
            zz = z - side * 0.15
            wall = SH.outer_x(y, zz, side)
            walls.append((Vector((wall - side * 1.0, y, zz)), 13 * k + side))
            add(lashing(f"collar{k}{side}", (wall + side * 0.42, y + 0.03, zz), (1, 0, 0), r - 0.03, r - 0.03, 3 if side > 0 else 4, 0.16, m["rope"], segments=12, seed=5 + k + side))
            end = x1 if side > 0 else x0
            add(pole(f"peg{k}{side}", [(end - side * 0.45, y - 1.15, zz + 0.1), (end - side * 0.5, y + 1.25, zz - 0.1)], 0.17, m["wet"], 0.13, sides=6, crook=0.02, seed=k + 2))
    top = beam_y() + BEAM_H / 2
    add(hewn("beam", (-9.6, beam_y() - 0.06, BEAM_Z + 0.12), (9.9, beam_y() + 0.08, BEAM_Z - 0.1), BEAM_H, BEAM_W, m["timber"], up=(0, 0, 1), segments=7, seed=11))
    for side in (-1, 1):
        sleeve, bored = bind(f"beam_lash{side}", m, SH.s_at(BEAM_Z, side), (side, 0, 0), top - BEAM_H + 0.25, top, BEAM_W / 2, 0.3, turns=6, r=0.17, deep=1.3)
        add(sleeve)
        holes += bored
    add(sling(m, top))
    # Its upper edge is laced to the beam.
    lines = []
    for k in range(9):
        x = -5.7 + 11.4 * k / 8
        lines.append([(x, top - 0.55, BEAM_Z + BEAM_W / 2 + 0.32), (x + 0.10, top + 0.16, BEAM_Z + 0.75), (x + 0.28, top + 0.12, BEAM_Z - 0.55),
                      (x + 0.34, top - 0.55, BEAM_Z - BEAM_W / 2 - 0.12)])
    add(cords("lacing", lines, 0.11, m["cord"], sides=5))
    return walls


def beam_y():
    return min(SH.lip(SH.s_at(BEAM_Z, side)).y for side in (-1, 1)) - 0.12 + BEAM_H / 2


def sling(m, top):
    """The hide: from the beam's top down behind the riders' backs, forward under them and up over the front pole, its flayed edge hanging before it."""
    fy, fz, fr = FRONT
    y0, z0 = SEAT_Y + 4.5, SEAT_Z
    prof = [(top - 0.95, BEAM_Z + BEAM_W / 2 + 0.16), (4.2, z0 - 0.80), (3.2, z0 - 0.62), (y0 + 0.35, z0 - 0.42), (y0 + 0.02, z0 + 0.12),
            (y0 - 0.06, z0 + 0.95), (y0 + 0.16, z0 + 1.9), (fy + fr * 0.95, fz - fr * 0.80), (fy + fr + 0.24, fz - 0.1),
            (fy + fr * 0.85, fz + fr * 0.95), (fy + 0.1, fz + fr + 0.24), (fy - 0.8, fz + fr + 0.2), (fy - 1.45, fz + fr + 0.12)]
    rows, n = [], 18
    for j, (y, z) in enumerate(prof):
        v = j / (len(prof) - 1)
        reach = 6.25 + 0.35 * math.sin(3.1 * v + 0.4) - (0.5 if j > 10 else 0)
        row = []
        for i in range(n + 1):
            c = 2 * i / n - 1
            x = c * (reach + 0.30 * n3(v * 9, math.copysign(3, c), 0, 1.6))
            # It gives a little under each of them.
            dip = -0.05 * math.cos(math.pi * x / SEAT_X) if 3 < j < 8 else 0
            drop = (j - 10) * (0.42 * n3(x, 1, 0, 1.5) - 0.12 + 0.25 * math.exp(-(x / 1.0) ** 2)) if j > 10 else 0
            row.append((x, y + dip + drop + 0.05 * n3(x, 5, z, 1.7), z + 0.06 * n3(x, 2, y, 1.3)))
        rows.append(row)
    return grid("sling", rows, m["hide"], 0.16, outward=(0, -20, z0 + 3))


def dash(m, add, holes):
    """The pole across the lip ahead of the knees: it holds the sides together, the steering stands against it, and one climbs in by it. Low before it
    the foot rail."""
    y = dash_y()
    way = [(-9.7, y + 0.05, DASH_Z + 0.2), (-3, y - 0.05, DASH_Z - 0.05), (3, y, DASH_Z + 0.08), (9.8, y + 0.08, DASH_Z - 0.1)]
    add(pole("dash", way, DASH_R * 1.04, m["timber"], DASH_R * 0.95, sides=9, crook=0.07, seed=17))
    for side in (-1, 1):
        sleeve, bored = bind(f"dash_lash{side}", m, SH.s_at(DASH_Z, side), (side, 0, 0), y, y + DASH_R + 0.04, DASH_R + 0.03, 1.0, turns=4, r=0.15, deep=0.95)
        add(sleeve)
        holes += bored
    z = SEAT_Z + 9.75
    ends = [SH.inner_x(0.85, z, side) - side * 0.1 for side in (-1, 1)]
    add(pole("foot_rail", [(ends[0], 0.88, z + 0.1), (0, 0.80, z), (ends[1], 0.88, z - 0.1)], 0.40, m["wet"], 0.36, sides=8, crook=0.05, seed=61))
    for x in (-5.0, 0.1, 5.1):
        add(lashing(f"rail_tie{x}", (x, 0.42, z), (1, 0, 0), 0.40, 0.80, 3, 0.10, m["cord"], segments=8, square=3, seed=63))


def dash_y():
    return max(SH.lip(SH.s_at(DASH_Z, side)).y for side in (-1, 1)) - 0.10 + DASH_R


def steering(m, add, holes):
    """The helm: a small beast's jaw as the yoke on a stick that runs down under the pole ahead, to which it is lashed; the spool on its end winds two
    ropes, which run along the lip's inside either side and through the stern to the motor's round of wood. There they lie in its groove, so that they
    stand still however it turns."""
    up, face = Vector((0, math.cos(HUB_LEAN), math.sin(HUB_LEAN))), Vector((0, math.sin(HUB_LEAN), -math.cos(HUB_LEAN)))
    hub = Vector(HUB)
    way = (Vector((HUB[0], dash_y() - DASH_R - 0.30, DASH_Z)) - hub).normalized()
    head, end = hub + up * -0.62 + way * 0.25, Vector((HUB[0], dash_y() - DASH_R - 0.30, DASH_Z)) + way * 1.9
    add(pole("column", [head - way * 0.5, head.lerp(end, 0.5), end], 0.33, m["timber"], 0.31, sides=8, crook=0.03, seed=21))
    add(lashing("column_lash", Vector((HUB[0], dash_y() - 0.22, DASH_Z + 0.05)), way, 0.42, DASH_R + 0.42, 4, 0.11, m["cord"], segments=12, seed=22))
    add(revolve("spool", end - way * 0.95, way, [(0, 0.75), (0.16, 0.80), (0.2, 0.46), (0.8, 0.46), (0.84, 0.80), (1.0, 0.75)], m["wet"], segments=12))
    # The jaw: two branches from the chin up through the hands.
    half = [(0.0, -0.78), (0.5, -0.66), (0.98, -0.28), (1.30, 0.3), (1.47, 0.9), (1.66, 1.5), (1.90, 2.1), (1.96, 2.55)]
    path = through([hub + Vector((-x, 0, 0)) + up * v for x, v in half[::-1]] + [hub + Vector((x, 0, 0)) + up * v for x, v in half[1:]], 0.55)
    rows, n = [], len(path)
    for i, p in enumerate(path):
        t = (path[min(i + 1, n - 1)] - path[max(i - 1, 0)]).normalized()
        side = t.cross(face).normalized()
        k = abs(2 * i / (n - 1) - 1)
        deep = 0.40 - 0.15 * k + 0.15 * max(0.0, (k - 0.88) / 0.12)
        rows.append([tuple(p + side * (deep * math.cos(w)) + face * (0.21 * math.sin(w))) for w in (math.tau * q / 8 for q in range(8))])
    add(capped("jaw", rows, m["bone"]))
    add(lashing("jaw_lash", head - way * 0.05, way, 0.40, 0.46, 4, 0.10, m["cord"], segments=10, seed=31))
    # The ropes: from the spool out to either side, aft under the lip, through the stern's lobes.
    spool = end - way * 0.45
    for side in (-1, 1):
        far = side * 6.9
        line = [spool + Vector((side * 0.40, 0.25 if side > 0 else -0.25, 0))]
        if side > 0:
            line.append(Vector((1.5, dash_y() - DASH_R - 0.22, DASH_Z + 0.65)))
        bends = []
        for z, l in ((DASH_Z + 0.8, 1.35), (-9.5, 1.55), (-14.5, 1.75), (-19.5, 1.2)):
            p, nn = SH.wall(SH.s_at(z, side), l, False, 0.26)
            bends.append(p)
        s_hole = SH.s_at(-22.9, side)
        q, nn = SH.wall(s_hole, 0.95, True)
        holes.append((q, nn))
        line += bends + [q - nn * 0.35, q + nn * 0.25, Vector((side * 2.42, MOTOR[1] + GROOVE, MOTOR[2] + 0.35)), Vector((side * 2.42, MOTOR[1] + GROOVE, MOTOR[2] - 0.2))]
        add(rope(f"helm{side}", line, 0.13, m["cord"], step=2.4, sides=6))
        # Rings of cord at the bends hold it to the lip.
        for i, p in enumerate((bends[0], bends[2])):
            add(lashing(f"eye{side}{i}", p, (0, 0.1, 1), 0.17, 0.17, 2, 0.09, m["cord"], segments=8, seed=35 + i))


def motor_poles(m, add, holes):
    """The two poles that carry the motor: their fore ends held down by the beam, the stern's edge under them, a hewn block across their far ends."""
    (x0, y0, z0), (x1, y1, z1), r = RUN
    for side in (-1, 1):
        a, b = Vector((side * x0, y0, z0)), Vector((side * x1, y1 + 0.03 * side, z1 - 0.35 * side))
        add(pole(f"run{side}", [a, a.lerp(b, 0.35), a.lerp(b, 0.7), b], r * 1.06, m["timber"], r * 0.94, sides=9, crook=0.08, seed=77 + side))
        t = (b - a).normalized()
        k = (BEAM_Z - a.z) / t.z
        for part in cross_lashing(f"run_lash{side}", a + t * k + Vector((0, 0.62, 0)), t, (1, 0, 0), r * 0.98, BEAM_H / 2 - 0.05, 4, 0.14, m["rope"], seed=81 + side):
            add(part)
        # Over the stern's edge, bound down through two holes in it.
        z = -22.75
        on = a + t * ((z - a.z) / t.z)
        s = min((SH.half - side * SH.half * i / 400 for i in range(0, 60)), key=lambda q: abs(SH.rim(q).x - on.x))
        sleeve, bored = bind(f"stern_lash{side}", m, s % (2 * SH.half), (0, 0, -1), on.y, on.y + r, r, 1.0, turns=5, deep=0.65)
        add(sleeve)
        holes += bored
    mx, my, mz = MOTOR
    add(hewn("block", (-3.05, my - 0.62, mz + 0.25), (3.05, my - 0.62, mz + 0.15), 2.6, 0.86, m["wet"], segments=3, rough=0.05, seed=91, chamfer=0.16))
    for side in (-1, 1):
        for d in (-0.70, 1.10):
            y, over = y0 + (y1 - y0) * ((mz + d - z0) / (z1 - z0)), my - 0.34
            add(lashing(f"block_lash{side}{d}", (side * 2.2, (over + y - r) / 2, mz + d), (0, 0, 1), r + 0.16, (over - y + r) / 2, 2, 0.15, m["rope"], segments=12, square=3.0, seed=93 + side))


def tank_hose(m, at):
    return kits.hose(m, at, Vector((math.copysign(0.45, at.x), MOTOR[1] - 0.45, MOTOR[2] + 1.3)))


LAMP = Vector((0, 0, 0))


def lantern_rib(m, add, holes):
    """One of the beast's ribs lashed to the bow's lip, bent forward over it like a crook, the lantern on its end."""
    s = SH.s_at(RIB_Z, -1)
    lip = SH.lip(s)
    _, _, up = SH.inner(s, 0.0)
    out = Vector((-0.42, 0, 0.90)).normalized()
    inside = [SH.wall(s + 0.5, l, False, 0.42)[0] for l in (4.6, 3.2, 1.6)]
    line = [(0.15, 0.95), (0.75, 2.05), (1.75, 2.95), (3.0, 3.25), (4.1, 2.75)]
    pts = through(inside + [lip + out * o + Vector((0, y, 0)) for o, y in line], 0.95)
    n, across, rows = len(pts), out.cross(Vector((0, 1, 0))).normalized(), []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        b = across.cross(t).normalized()
        k = i / (n - 1)
        r = 0.60 - 0.34 * k + 0.10 * math.exp(-(k / 0.08) ** 2)
        a2 = t.cross(b)
        rows.append([tuple(p + a2 * (r * 1.05 * math.cos(w)) + b * (r * 0.72 * math.sin(w))) for w in (math.tau * q / 8 for q in range(8))])
    add(capped("rib", rows, m["bone"]))
    for k, l in enumerate((0.35, 1.5)):
        at = SH.wall(s + 0.35, l, False, 0.30)[0]
        way = (SH.wall(s + 0.3, 0.2, False)[0] - SH.wall(s + 0.4, 2.4, False)[0]).normalized()
        add(lashing(f"rib_lash{k}", at, way, 0.66, 0.70, 3, 0.13, m["rope"], up=SH.wall(s, l)[1], segments=12, seed=41 + k))
        holes += [hole(s + 0.35 + d * 0.72, l) for d in (-1, 1)]
    tip = pts[-1]
    global LAMP
    LAMP = tip + Vector((0, -2.25, 0)) + out * -0.1
    lantern(m, add, LAMP, tip)


def lantern(m, add, at, tip):
    """A forged cage lantern: a glowing drum between two iron plates, four bars, a hook of wire to the rib."""
    x, y, z = at
    add(revolve("lamp_glow", (x, y - 0.75, z), (0, 1, 0), [(0, 0.55), (0.2, 0.68), (1.25, 0.62), (1.4, 0.45)], m["amber"], segments=10))
    add(revolve("lamp_foot", (x, y - 1.0, z), (0, 1, 0), [(0, 0.78), (0.14, 0.86), (0.28, 0.72)], m["rust"], segments=10))
    add(revolve("lamp_head", (x, y + 0.6, z), (0, 1, 0), [(0, 0.9), (0.16, 0.86), (0.5, 0.42), (0.72, 0.3)], m["rust"], segments=10))
    for k in range(4):
        w = math.tau * (k + 0.5) / 4
        dx, dz = 0.76 * math.cos(w), 0.76 * math.sin(w)
        add(pipe(f"lamp_bar{k}", [(x + dx, y - 0.85, z + dz), (x + dx * 0.98, y + 0.7, z + dz * 0.98)], 0.07, m["iron"], sides=5))
    add(pipe("lamp_wire", [(x, y + 1.2, z), (tip.x, tip.y - 0.5, tip.z), (tip.x, tip.y + 0.2, tip.z)], 0.07, m["iron"], sides=5, bend=0.1))
    add(lashing("lamp_tie", tip + Vector((0, 0.0, -0.1)), (0.1, -0.35, 0.9), 0.34, 0.28, 2, 0.08, m["cord"], segments=8, seed=43))


def grapnel_pose():
    """The grapnel over the bow's lip: its shank on the edge, sloping down and out."""
    lip = SH.lip(SH.s_at(GRAPNEL_Z, 1))
    r = 0.45
    return anchorkit.over_roller(lip.x, (lip.x, lip.y + 0.16 - r, lip.z), r, 1.35, math.radians(20), 1.0)


def grapnel_rope(m, add, holes):
    """A cane basket in the bow, the grapnel's rope coiled in it and led up to the ring."""
    hawse, turn, ring = grapnel_pose()
    ring = Vector(ring)
    tied = ring + turn @ Vector((0.0, -0.28, 0.0))
    cx, cz = BASKET
    cy = min(SH.inner_y(cx + dx, cz + dz) for dx in (-0.9, 0, 0.9) for dz in (-0.9, 0, 0.9)) + 0.10
    axis = Vector((0.05, 1, -0.14)).normalized()
    prof = []
    for k in range(4):
        r = 1.12 + 0.42 * math.sin(math.pi * (0.10 + 0.15 * k))
        prof += [(0.45 * k + 0.02, r - 0.08), (0.45 * k + 0.23, r + 0.08)]
    add(revolve("basket", (cx, cy, cz), axis, prof, m["cane"], segments=13, thickness=0.18))
    loops = []
    for k in range(30):
        w = math.tau * k / 11
        rr = 1.02 - 0.12 * (k // 11) + 0.08 * n3(k, 0, 0, 3.0)
        loops.append(Vector((cx, cy, cz)) + axis * (1.35 + 0.18 * (k / 11)) + Vector((rr * math.cos(w), 0.05 * math.sin(2.3 * k), rr * math.sin(w))))
    add(rope("grapnel_rope", loops, 0.17, m["cord"], sides=6, exact=True))
    way = [loops[-1], loops[-1].lerp(tied, 0.25) + Vector((0, 0.9, 0)), loops[-1].lerp(tied, 0.72) + Vector((0, 0.35, 0.1)), tied]
    add(rope("grapnel_lead", way, 0.15, m["cord"], step=1.4, sides=6))


def laced(m, add, holes):
    """A line rove through the lip beside the bay, in at one hole and out at the next: what lies in the bay is lashed to it."""
    for side in (-1, 1):
        spots = [SH.s_at(z, side) for z in ((-0.6, 2.6, 6.0, 9.4, 13.0, 16.4) if side > 0 else (0.2, 3.4, 6.6, 10.2, 13.4, 16.8))]
        line = []
        for k, s in enumerate(spots):
            l = 0.85 + 0.08 * math.sin(5 * k)
            p, n = SH.wall(s, l, True)
            holes.append((p, n))
            q = SH.wall(s, l, False)[0]
            a, b = (q - n * 0.22, p + n * 0.12) if k % 2 == 0 else (p + n * 0.12, q - n * 0.22)
            line += [a, b]
            if k + 1 < len(spots):
                out = k % 2 == 0
                mid = SH.wall((s + spots[k + 1]) / 2, l + 0.42, out, 0.16)[0]
                line.append(mid)
        add(rope(f"laced{side}", line, 0.13, m["cord"], step=1.3, sides=6))
        for i in (0, -1):
            p = line[i]
            add(lashing(f"knot{side}{i}", p, (0.2, 0, 1), 0.16, 0.16, 2, 0.12, m["cord"], segments=8, seed=71 + i))


# --- the motor (swings with the helm) ----------------------------------------------------------------------------------------------------------

def build_motor(m):
    """What turns: a round of wood on the block with the helm's ropes in its groove, two bearers on it for whatever engine is fitted, the box of gears
    between them, the post down through the block and the shaft's pipe behind it to the gearcase."""
    parts = []
    add = parts.append
    mx, my, mz = MOTOR
    top = MOUNT[1]
    add(revolve("m_round", (mx, my, mz), (0, 1, 0), [(0, 2.40), (0.05, 2.42), (0.11, 2.18), (0.31, 2.18), (0.37, 2.42), (0.58, 2.37)], m["wet"], segments=24))
    ring = [(2.30 * math.cos(a), my + GROOVE + 0.02 * math.sin(3 * a), mz + 2.30 * math.sin(a)) for a in (math.tau * k / 24 for k in range(25))]
    add(rope("m_wound", ring, 0.13, m["cord"], sides=6, exact=True))
    y0 = my + 0.58
    for side in (-1, 1):
        x, mid = side * 1.38, (y0 + top) / 2
        add(hewn(f"m_bearer{side}", (x, mid, mz - 4.5), (x, mid, mz + 4.2), 0.92, top - y0, m["timber"], segments=5, rough=0.05, seed=53 + side, chamfer=0.16))
        for z in (-1.7, 1.7):
            add(lashing(f"m_bind{side}{z}", (x, mid + 0.045, mz + z), (0, 0, 1), 0.44, top - mid - 0.045, 3, 0.13, m["rope"], segments=12, square=4, seed=55 + side))
    add(sweep("m_gears", [(0, mid - 0.02, mz - 2.1), (0, mid - 0.02, mz + 1.5)], [(-0.86, -0.36), (0.86, -0.36), (0.86, 0.32), (-0.86, 0.32)], m["iron"], edge=0.08))
    for z in (-3.4, 3.1):
        add(sweep(f"m_tie{z}", [(-1.9, top - 0.14, mz + z), (1.9, top - 0.14, mz + z)], [(-0.22, -0.10), (0.22, -0.10), (0.22, 0.10), (-0.22, 0.10)], m["rust"], edge=0.03))
    add(pole("m_post", [(mx, my + 0.3, mz), (mx + 0.05, 0.0, mz), (mx, -4.9, mz)], 0.70, m["wet"], 0.58, sides=10, crook=0.03, seed=51))
    add(revolve("m_collar", (mx, my - 1.42, mz), (0, 1, 0), [(0, 0.86), (0.30, 1.02), (0.36, 1.02)], m["iron"], segments=16, thickness=0.2))
    # The shaft's pipe stands so far behind the post that it swings clear of the block.
    sz = mz - 1.7
    add(pipe("m_shaft", [(0, my + 0.9, sz), (0, -4.0, sz)], 0.27, m["iron"], sides=8))
    for k, y in enumerate((0.9, -1.2)):
        add(lashing(f"m_bound{k}", (0, y, mz - 0.62), (0, 1, 0), 0.66, 1.32, 3, 0.13, m["rope"], up=(0, 0, 1), segments=12, square=2.6, seed=57 + k))
    x, y, z = SCREW
    add(revolve("m_gear", (0, y, z + 0.25), (0, 0, 1), [(0, 0.42), (0.4, 0.6), (1.6, 0.80), (2.6, 0.82), (3.4, 0.55), (3.9, 0.15)], m["iron"], segments=14))
    # A plate over the screw keeps the air out of it.
    add(sweep("m_plate", [(0, y + 1.72, mz + 1.0), (0, y + 1.72, z - 0.9)], [(-1.1, -0.06), (1.1, -0.06), (1.1, 0.06), (-1.1, 0.06)], m["rust"], edge=0.03))
    return parts


# --- shade and export ----------------------------------------------------------------------------------------------------------------------

def dirt(p, name):
    """The shading at a game point: the shell's own colours, and for all else dirt from the water line up and uneven patches."""
    if name in ("Horn", "Pearl"):
        return SH.colour(p)
    if name == "Hide":
        # A dark band down the beast's back, paler toward the belly's edges; the middle of each seat worn.
        far = abs(p[0] + 0.6 * n3(p[1], p[2], 0, 2.0))
        k = 0.98 - 0.34 * math.exp(-(far / 1.1) ** 2) + 0.16 * n3(p[0], p[1] + 9, p[2], 1.8) + 0.12 * math.exp(-((far - SEAT_X) / 1.6) ** 2) * (p[1] < 3)
        return k, k * 0.98, k * 0.95
    low = max(0.0, min(1.0, (p[1] + 1.2) / (3.0 if p[2] < -21 else 1.4)))
    k = 0.92 + 0.20 * n3(p[0], p[1], p[2], 2.6) + 0.10 * n3(p[2], p[0], p[1], 0.9)
    f = min(1.08, k) * (0.62 + 0.38 * low)
    return f, f, f


def export(ob, prefix, path, pivot=(0, 0, 0)):
    """blendkit.export_tiled, but the materials with the same "as" go into one submesh, their tints in its vertex colours, and dirt gets the material's own
    name; the mesh's origin on pivot. Returns one material for each submesh."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector for c in me.corner_normals]
    ao, own = me.color_attributes.get("ao"), me.attributes.get("uv_own")
    groups = {}
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat["as"], ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        over = sum((normals[i] for i in tri.loops), Vector()).dot(fn) <= 0.02
        for loop in tri.loops:
            co = me.vertices[me.loops[loop].vertex_index].co
            n = fn if over else normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = tuple(own.data[loop].vector[:2]) if own is not None and own.data[loop].vector[2] > 0.5 else project(p, face, mat["tile"])
            shade = 1.0 if ao is None else 0.6 + 0.4 * ao.data[loop].color[0]
            colour = tuple(int(round(255 * max(0.0, min(1.0, shade * t * d)))) for t, d in zip(mat["tint"], dirt(p, mat.name))) + (255,)
            p = tuple(a - b for a, b in zip(p, pivot))
            key = (*(round(v, 4) for v in p), *(round(v, 3) for v in nn), round(uv[0], 5), round(uv[1], 5), colour)
            if key not in index:
                index[key] = len(verts)
                verts.append((p, nn, uv, colour))
            idx.append(index[key])
    submeshes, used = [], []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        submeshes.append((prefix + name, tangents(verts, idx), idx))
        used.append(name)
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(submeshes))
    print(f"wrote {path}: {sum(len(v) for _, v, _ in submeshes)} vertices, {sum(len(i) for *_, i in submeshes) // 3} triangles in {len(submeshes)} submeshes")
    icons_due(ob, path)
    return used


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    texture()
    prefix = "MadBeepShellShell"
    m = materials()
    motor = join("motor", build_motor(m))
    bake_vertex_ao(motor)
    used = export(motor, prefix, os.path.join(OUT_DIR, "madbeep_shell_motor.mesh"), MOTOR)
    parts = build_body(m)
    if os.environ.get("SHELL_COUNT"):
        for ob in sorted(parts, key=lambda o: -len(o.data.polygons)):
            ob.data.calc_loop_triangles()
            print("  part", ob.name, len(ob.data.loop_triangles))
    body = join("body", parts)
    bake_vertex_ao(body)
    used += export(body, prefix, os.path.join(OUT_DIR, "madbeep_shell_body.mesh"))
    dash_end, beam_end = (DASH_Z, dash_y() + 0.06, DASH_R, DASH_R), (BEAM_Z, beam_y(), BEAM_W / 2, BEAM_H / 2 + 0.12)
    made = {}
    for name, make in (("tank", lambda: kits.keg(m, KEG)), ("hose", lambda: [tank_hose(m, Vector((-KEG.x, KEG.y, KEG.z)))]), ("seats", lambda: kits.seats(m, SH)),
                       ("cargo", lambda: kits.cargo(m, SH)), ("turret", lambda: kits.turret(m, SH)), ("armour_scrap", lambda: kits.scrap(m, SH, dash_end, beam_end))):
        kit = made[name] = join(name, make())
        bake_vertex_ao(kit)
        used += export(kit, prefix, os.path.join(OUT_DIR, f"madbeep_shell_{name}.mesh"), KEG if name == "tank" else (0, 0, 0))
        # The next one, in the same place, isn't shaded by it.
        kit.hide_render = True
    # One material a kind, named after it.
    first = {}
    for mat in m.values():
        if mat["as"] in used:
            first.setdefault(mat["as"], mat)
    for mat in m.values():
        mat.name = "_" + mat.name
    for name, mat in first.items():
        mat.name = name
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_shell_shell.material"), prefix, list(first.values()), OUT_DIR)
    hawse, turn, ring = grapnel_pose()
    anchorkit.report("Shell", 0, "grapnel", 1.0, hawse, turn, ring)
    print("lamp (%.2f, %.2f, %.2f)" % tuple(LAMP), "sheer", [(z, round(SH.lip(SH.s_at(z)).y, 1)) for z in (-24, -12, 0, 14, 23, 29)])
    if PICTURE:
        made["tank"].hide_render = False
        picture([body, motor, made["tank"]], PICTURE)


main()
