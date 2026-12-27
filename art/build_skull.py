"""Builds the Skull in Blender (headless): the head of an ancient satellite hung under a rotor. One bulb of a dark cast core under a
bone-coloured crust, a brow over its barred sockets, a lamp behind the bars of its mouth, its engine shut into the neck between two lobes the
exhausts leave through, and the thing's own spine as a tail: six cast vertebrae, smaller and further apart toward its end, strung on three
rods, and what is left of a thin ring round the tail rotor. It stands on four stumps; the stubs of its wings are the steps under its open sides.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_skull.py -- <textures dir> <out dir>
        [--picture <png>] [--icons <dir>] [--only <name>,...]

Writes madbeep_skull_<name>.mesh: the body, the tail rotor, the rotor in both its lengths, and what is fitted (skull_fits): the door guns'
stands, the cargo net and the armour, each stage with what closes the openings beside it, left and right; and madbeep_skull_skull.material
(materials MadBeepSkullSkull...). The ancient parts are cast from distance fields (skull_cast) over the measures in skull_form, the rotors
are skull_rotor's. --only builds just the meshes named and leaves the materials alone.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, the origin at the middle of the physics
box, 24 by 18 by 60). Blender gets (-x, z, y).
"""
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (ARGS, OUT_DIR, PICTURE, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset,  # noqa: E402
                      steering_wheel, tiled_material, vary, write_tiled_materials)
from formkit import bar, bolts, crumple, pipe, revolve, sweep  # noqa: E402
import skull_cast as fc  # noqa: E402
import skull_fits  # noqa: E402
import skull_rotor  # noqa: E402
from skull_cast import along, grain, lean  # noqa: E402
from skull_form import (BENCH, COPILOT, CORE, CRACK, CRUST, DOOR, EYES, FEET, FLOOR, GROUND_Y, HATCH, HOOPS, LOBE_A, LOBE_B, LOBE_R, LONGEST,  # noqa: E402
                        MOUTH_Y, NOSE, PILOT, RING, RING_R, ROTOR_HUB, ROTOR_RADIUS, TAIL_HUB, TAIL_RADIUS, TEMPLES, WALL, WING_TOP, angle_at,
                        densely, half_inside, on, outside, ring_of, wing_half)

# --- the head ---------------------------------------------------------------------------------------------------------------------------------

def bulb(m, add):
    """The core and the crust on it."""
    g = fc.Grid((-17.0, -12.8, -33), (17.0, 18.8, 35.8), 0.28)
    p = g.p
    x, y, z = p
    f = fc.BodyField(CORE, p, grid=g)
    rng = random.Random(4)
    door = np.maximum(fc.outline(z, y + 0.1, DOOR), 5.0 - np.abs(x))

    def patch(s, round_=1.7):
        return f.patch(s[0] - s[1], s[0] + s[1], s[2], s[3], round_)

    sockets = None
    for s, r in [(e, 2.3) for e in EYES] + [(NOSE, 1.6)] + [(t, 1.7) for t in TEMPLES]:
        w = patch(s, r)
        sockets = w if sockets is None else np.minimum(sockets, w)
    through = np.maximum(sockets, -f.d - 5)
    hatch = patch(HATCH, 1.2)

    # --- core
    ahead = np.clip((z - 15.0) / 1.2, 0, 1)
    d = f.d - 0.3 * ahead
    d = fc.both_(d, np.maximum(z - 32.2, -28.6 - z), 0.6)
    for zh, w, off in HOOPS:
        d = fc.join_(d, f.hoop(zh, w, -1.7, off, 0.35), 0.4)
    # The belt under the belly that the hind stumps hang on.
    d = fc.join_(d, np.maximum(f.hoop(-20.6, 2.2, -1.7, 1.5, 0.35), f.within(-158, -22)), 0.4)
    d = fc.join_(d, fc.drum(p, (0, MOUTH_Y, 28.6), (0, MOUTH_Y, 32.4), 5.3, 5.2, 0.6), 1.4)
    inner = np.maximum(np.maximum(f.d + 1.25, WALL - z), np.maximum(FLOOR - y, z - 30.2))
    hoops_in = None
    for zh, w, _ in HOOPS[1:]:
        h = f.hoop(zh, w, -1.75, 0, 0.3)
        hoops_in = h if hoops_in is None else np.minimum(hoops_in, h)
    hoops_in = np.maximum(hoops_in, -4.6 - y)   # not where the feet are
    d = fc.cut_(d, fc.cut_(inner, hoops_in, 0.4), 0.3)
    d = fc.cut_(d, fc.block(p, (6.9, -6.7, 18.2), (1.1, 1.3, 2.6), 0.4), 0.3)     # the co-pilot's left foot
    # Its jambs a hand behind the crust's.
    d = fc.cut_(d, np.maximum(sockets - 0.9, -f.d - 5), 0.4)
    d = fc.cut_(d, np.maximum(fc.outline(z, y, DOOR) - 0.9, np.maximum(5.0 - np.abs(x), FLOOR - 0.5 - y)), 0.4)
    d = fc.cut_(d, np.maximum(hatch, -0.35 - f.d), 0.2)
    d = fc.cut_(d, fc.drum(p, (0, MOUTH_Y, 30.9), (0, MOUTH_Y, 36), 4.4, None, 0.2), 0.2)
    # Between the sockets the crust stands alone.
    d = fc.cut_(d, np.maximum(np.maximum(24.0 - z, 1.2 - y), 7.2 - np.hypot(x, y - MOUTH_Y)), 0.3)
    d = d + 0.08 * fc.bumps(p, 5.0, 3)

    # --- crust: a layer over the core between the hoops, thick-lipped round every opening, a brow over the sockets.
    # Round an opening it goes through the wall: its jambs are of one piece.
    opening = np.minimum(np.minimum(through, door), 9.0)
    deep = 0.45 + 1.1 * np.clip((1.9 - opening) / 0.5, 0, 1)
    c = np.maximum(f.d - CRUST, -deep - f.d)
    c = np.maximum(c, np.maximum(z - 31.3, -30.4 - z))
    lips = [(ring_of(e, 2.3, 0.45, 0.6), 0.95, True) for e in EYES] + [(ring_of(NOSE, 1.6, 0.4, 0.55), 0.85, True)]
    lips += [(ring_of(t, 1.7, 0.45, 0.6), 0.9, True) for t in TEMPLES] + [(ring_of(HATCH, 1.2, 0.35, 0.55), 0.75, True)]
    frame = [(k, v) for k, v in densely(DOOR[1:] + DOOR[:1], 1.4)]
    lips += [([(s * (outside(k, v) + 0.35), v, k) for k, v in frame], 0.95, False) for s in (-1, 1)]
    c = fc.join_(c, g.beads(lips), 0.7)
    c = fc.join_(c, fc.hoop(p, (0, 2.1, -29.8), (0, 0, 1), 4.9, 0.95, 1.05, 0.6), 0.7)
    brow = [on(23.0 + 0.5 * math.cos(math.radians(4 * (a - 36))), a, 0.75) for a in range(6, 175, 6)]
    c = fc.join_(c, g.beads([(brow, [0.9 + 0.75 * math.sin(math.pi * k / (len(brow) - 1)) ** 0.7 for k in range(len(brow))], False)]), 1.8)
    # What grows out of it: the lobes, the bell the mast stands in.
    lobes = None
    for s in (-1, 1):
        q = (x * s, y, z)
        lobe = fc.join_(fc.bar(q, LOBE_A, along(LOBE_A, LOBE_B, 0.62), LOBE_R + 0.6, LOBE_R + 0.2), fc.drum(q, along(LOBE_A, LOBE_B, 0.80), along(LOBE_A, LOBE_B, 0.95), LOBE_R + 0.2, None, 0.5), 0.6)
        lobe = fc.cut_(lobe, fc.drum(q, along(LOBE_A, LOBE_B, 0.84), along(LOBE_A, LOBE_B, 1.9), 3.15, None, 0.3), 0.3)
        lobes = lobe if lobes is None else np.minimum(lobes, lobe)
    c = fc.join_(c, lobes, 1.5)
    hx, _, hz = ROTOR_HUB
    bell = fc.join_(fc.drum(p, (hx, 9.0, hz), (hx, 13.1, hz), 8.0, 7.4, 0.5), fc.drum(p, (hx, 12.4, hz), (hx, 15.9, hz), 6.0, 4.3, 0.5), 0.9)
    for k in range(3):   # what the struts of the mast's plate stand on
        a = math.radians(75 + 120 * k)
        bell = fc.join_(bell, fc.drum(p, (hx + 6.4 * math.sin(a), 12.4, hz + 6.4 * math.cos(a)), (hx + 6.4 * math.sin(a), 14.0, hz + 6.4 * math.cos(a)), 1.15, 0.95, 0.3), 0.4)
    c = fc.join_(c, bell, 1.2)
    # Taken away: the openings, the hoops with a gap beside them, a few seams.
    c = fc.cut_(c, through, 0.35)
    c = fc.cut_(c, door, 0.35)
    for s in (-1, 1):   # where the bench's outer riders have their feet
        c = fc.cut_(c, fc.block(p, (s * 7.2, -5.6, -4.0), (1.75, 2.45, 2.6), 0.4), 0.3)
    c = fc.cut_(c, np.maximum(hatch, -3 - f.d), 0.3)
    under_bell = 9.0 - np.hypot(x - hx, z - hz) - 50.0 * (y < 8)      # the bell stands over the hoop that passes under it
    for zh, w, _ in HOOPS:
        c = fc.cut_(c, np.maximum(np.abs(z - zh) - w / 2 - 0.2, under_bell), 0.35)
    c = fc.cut_(c, np.abs(z - (HOOPS[2][0] + HOOPS[3][0]) / 2) - 2.05, 0.35)
    c = fc.cut_(c, np.maximum(np.abs(z + 20.6) - 1.3, f.within(-160, -20)), 0.3)
    c = fc.cut_(c, fc.drum(p, (0, MOUTH_Y, 27), (0, MOUTH_Y, 38), 6.0, None, 0.3), 0.3)
    r = 11.0
    for a, z0, z1 in ((-14, 15, 33), (194, 15, 33), (-90, 15, 33), (6, -26, -8.4), (174, -26, -8.4), (-90, -26, 13)):
        off = np.abs((f.a - a + 180) % 360 - 180) * math.pi / 180 * r
        c = fc.cut_(c, np.maximum(off - 0.2, np.maximum(z0 - z, z - z1)), 0.3)
    # Lost: a shard of the forehead where the crack starts, one of a cheek, a corner of the neck.
    lost = [[(-5.8, 15.0), (-2.0, 15.0), (-2.6, 16.6), (-4.2, 17.6), (-5.6, 16.8)],
            [(16.8, 15.0), (22.4, 15.0), (23.6, 17.8), (20.0, 19.4), (18.0, 17.6)],
            [(9.0, -26.2), (14.5, -26.2), (13.6, -22.4), (10.6, -21.6), (8.6, -23.6)]]
    for shape in lost:
        c = fc.cut_(c, fc.outline(f.u, z, fc.ragged(shape, rng, 0.3, 2.0)), 0.25)
    for w, wide in ((fc.zigzag(CRACK[0], CRACK[1], 8, 0.9, rng), 0.55), (fc.zigzag((15.4, -8.8), (18.0, -14.6), 5, 0.7, rng), 0.4)):
        c = fc.cut_(c, fc.crack(f.u, z, w, wide), 0.2)
    c = c + 0.05 * fc.bumps(p, 5.0, 8)

    def at(field, q):
        i = [np.clip(np.round((q[k] - g.lo[k]) / g.step).astype(int), 0, g.shape[k] - 1) for k in range(3)]
        return field[i[0], i[1], i[2]]

    def core_seen(q, n):
        # Bare within a hand of the crust's edges too: the cut's own steps stay hidden under them.
        s = np.stack([n[2], 0 * n[0], -n[0]]) / np.maximum(np.hypot(n[0], n[2]), 0.05)
        t = np.cross(np.stack(n), s, axis=0)
        bare = fc.BodyField(CORE, q).d < -0.5
        for u, v in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            bare |= at(c, tuple(q[k] + n[k] * 0.45 + 1.1 * (u * s[k] + v * t[k]) for k in range(3))) > -0.15
        inside_floor = (q[1] < FLOOR + 0.35) & (q[2] < 26) & (q[2] > WALL) & (n[1] > 0.7)
        return bare & ~inside_floor

    def crust_seen(q, n):
        return (at(f.d, q) > -0.35) | (at(opening, q) < 1.7) | (q[2] < -28)

    def core_mat(q, n):
        return np.where((fc.BodyField(CORE, q).d > -0.6) | (q[2] < -27), 0, 1)

    # In two halves, the cage with more of the triangles, one a little into the other.
    for name, tris, side in (("core", 2200, 1), ("cage", 2200, -1)):
        add(g.mesh(name, d, [m["dark"], m["inner"]], tris, lambda q, n, side=side: core_seen(q, n) & (q[2] * side < 15.6 * side + 0.4), core_mat))
    add(g.mesh("crust", c, m["bone"], 10300, crust_seen))


def fittings(m, add):
    """What people put on the head: bolts through the cage's flange, bars before the sockets, hides laced into the temples, staples over the
    crack, the lamp, the filler."""
    add(CORE.bolts("flange_bolts", m["steel"], [(z, a) for z in (11.9, 14.2) for a in range(-162, 198, 24) if not -30 < a < -10 and not 190 < a % 360 < 212], 0.42, 2.5))
    for k in range(-162, 198, 24):
        if not -30 < k < -10 and not 190 < k % 360 < 212:
            add(CORE.stringer(f"flange_lug{k}", m["iron"], k, 11.0, 15.1, 1.5, 0.45, 1.85, 4.0, 0.12))
    # Bars.
    for i, (a, half, z0, z1) in enumerate(EYES):
        s = 1 if a < 90 else -1
        for k, t in enumerate((0.33, 0.70)):
            z = z0 + (z1 - z0) * t
            add(pipe(f"eye_bar{i}{k}", [on(z, a + s * half * e, h) for e, h in ((-1.12, 0.6), (-0.55, 1.15), (0, 1.3), (0.55, 1.15), (1.12, 0.6))], 0.46, m["iron"], bend=1.5, sides=7, steps=1))
    a, half, z0, z1 = NOSE
    for k, e in enumerate((-0.36, 0.36)):
        add(pipe(f"nose_bar{k}", [on(z0 - 0.8, a + half * e, 0.7), on((z0 + z1) / 2, a + half * e, 1.25), on(z1 + 0.9, a + half * e, 0.7)], 0.42, m["iron"], bend=1.5, sides=7, steps=1))
    # Hides laced into the temples' sockets.
    rng = random.Random(12)
    for i, (a, half, z0, z1) in enumerate(TEMPLES):
        r = math.radians(1) * 10.8
        edge = 0.75
        ob = CORE.skin(f"temple{i}", m["hide"], z0 + edge, z1 - edge, a - half + edge / r, a + half - edge / r, 0.22, -0.25, 1.0, 6.0)
        add(crumple(ob, 0.22, 2.4, 3.0 + i))
        spots = [(z, a + e * half, z, a + e * (half - 1.15 * edge / r)) for z in (z0 + 1.2, (z0 + z1) / 2, z1 - 1.2) for e in (-1, 1)]
        spots += [(zz, aa, zz + e * 1.0, aa) for aa in (a - 0.6 * half, a - 0.2 * half, a + 0.2 * half, a + 0.6 * half) for zz, e in ((z0, 1), (z1, -1))]
        for k, (za, aa, zb, ab) in enumerate(spots):
            add(pipe(f"lace{i}{k}", [on(za, aa, 0.55), on(zb, ab, -0.12)], 0.15, m["rope"], sides=4))
    # Staples across the crack, square to it.
    (u0, za), (u1, zb) = CRACK
    n = math.hypot(u1 - u0, zb - za)
    su, sz = -(zb - za) / n, (u1 - u0) / n
    for k, t in enumerate((0.30, 0.55, 0.80)):
        u, z, reach = u0 + (u1 - u0) * t, za + (zb - za) * t, 1.75 + 0.3 * (k % 2)
        ends = [(u + su * reach * e, z + sz * reach * e) for e in (-1, 1)]
        add(pipe(f"staple{k}", [on(zz, angle_at(uu, zz), h) for (uu, zz), h in ((ends[0], 0.5), (ends[0], 1.75), (ends[1], 1.75), (ends[1], 0.5))], 0.36, m["iron"], bend=0.6, sides=6, steps=2))
    # The mouth: a turned ring with a thick lip, bolted on by four lugs; the lamp in it behind four bars.
    x, y = 0.0, MOUTH_Y
    add(revolve("mouth_ring", (x, y, 0), (0, 0, 1), [(31.0, 4.3), (31.0, 5.55), (31.9, 5.75), (33.6, 5.75), (34.3, 5.35), (34.4, 4.75), (33.9, 4.35), (31.0, 4.3)], m["dark"], 26, caps=False))
    for a in (45, 135, 225, 315):
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a))
        add(fc.rod(f"mouth_lug{a}", (x + 5.9 * c, y + 5.9 * s_, 30.6), (x + 5.9 * c, y + 5.9 * s_, 33.0), 1.0, m["dark"], 8))
        add(fc.nut(f"mouth_nut{a}", (x + 6.0 * c, y + 6.0 * s_, 32.95), (0, 0, 1), 0.58, 0.5, m["steel"]))
    add(revolve("mouth_wall", (x, y, 30.45), (0, 0, 1), [(0, 5.0), (0.45, 5.0), (0.46, 0.1)], m["dark"], 14))
    add(revolve("lamp_bowl", (x, y, 31.0), (0, 0, 1), [(0, 0.8), (0.3, 2.7), (1.4, 3.4), (1.8, 3.4), (1.8, 3.0), (1.1, 2.6)], m["steel"], 18))
    add(revolve("lamp_glass", (x, y, 32.0), (0, 0, 1), [(0, 2.85), (0.35, 2.5), (0.65, 1.35), (0.72, 0.1)], m["glass"], 16))
    for k in (-2.7, -0.9, 0.9, 2.7):
        h = math.sqrt(4.75 ** 2 - k * k)
        add(box(f"mouth_bar{k}", (x + k - 0.42, y - h, 33.15), (x + k + 0.42, y + h, 33.85), m["iron"], 0.12))
    # The tanks' filler on the left cheek.
    q, w = on(18.4, -3, 0.9), tuple(CORE.normal(18.4, -3))
    add(revolve("filler", q, w, [(0, 1.6), (0.35, 1.6), (0.4, 1.05), (0.75, 1.05), (0.8, 1.3), (1.25, 1.3), (1.35, 1.1)], m["dark"], 12))
    add(bar("filler_grip", tuple(q[k] + w[k] * 1.5 - (0.95 if k == 2 else 0) for k in range(3)), tuple(q[k] + w[k] * 1.5 + (0.95 if k == 2 else 0) for k in range(3)), 0.45, 0.5, m["iron"]))


# --- the neck ---------------------------------------------------------------------------------------------------------------------------------

def neck(m, add):
    """The lid over the engine between the lobes: two leaves on hinges with louvres in them, a bar across; the exhausts' ends in the lobes."""
    a, half, z0, z1 = HATCH
    for s in (-1, 1):
        a0, a1 = sorted((a + s * 0.8, a + s * (half - 1.2)))
        add(CORE.skin(f"leaf{s}", m["plate"], z0 + 0.3, z1 - 0.3, a0, a1, 0.5, 0.55, 2.5, 7.0, edge=0.1))
        for k in range(6):
            z = z0 + 1.5 + k * 1.32
            pts = [on(zz, a + s * e, h) for e in (5.0, 12.0, half - 6.0) for zz, h in ((z + 0.95, 0.4), (z + 0.2, 1.15), (z - 0.05, 1.05), (z - 0.05, 0.4))]
            add(hull(f"louvre{s}{k}", pts, m["dark"], 0.0))
        for z in (z0 + 1.4, z1 - 1.4):
            p, q = on(z - 0.8, a + s * (half - 0.6), 1.0), on(z + 0.8, a + s * (half - 0.6), 1.0)
            add(fc.rod(f"hinge{s}{z}", p, q, 0.42, m["steel"], 7))
    z = z1 - 1.05
    add(CORE.rib("latch", m["steel"], z, 0.8, 0.5, 90 - half + 7, 90 + half - 7, 0.6, 8.0, 0.08))
    for s in (-1, 1):
        A, B_ = (s * LOBE_A[0], *LOBE_A[1:]), (s * LOBE_B[0], *LOBE_B[1:])
        w = tuple(v / math.dist(A, B_) for v in (B_[0] - A[0], B_[1] - A[1], B_[2] - A[2]))
        add(revolve(f"lobe_lip{s}", along(A, B_, 0.87), w, [(0, 4.5), (0.25, 4.75), (1.2, 4.75), (1.7, 4.4), (1.85, 3.8), (1.55, 3.15), (0.1, 2.75)], m["bone"], 18, caps=False))
        add(revolve(f"pipe_end{s}", along(A, B_, 0.95), w, [(0, 1.95), (1.9, 1.95), (1.95, 2.25), (2.6, 2.25)], m["iron"], 12, 0.4))
        add(revolve(f"pipe_soot{s}", along(A, B_, 1.0), w, [(0, 1.7), (0.1, 0.1)], m["soot"], 10))


def mast(m, add):
    """On the bell: a bolted ring, the mast, the still half of the plate that tilts the blades on three struts."""
    hx, hy, hz = ROTOR_HUB
    add(revolve("mast_ring", (hx, 15.6, hz), (0, 1, 0), [(0, 3.9), (0.1, 4.35), (0.75, 4.35), (0.85, 3.2), (1.0, 2.5), (1.7, 2.1), (1.75, 1.35), (2.8, 1.35)], m["dark"], 16))
    add(bolts("mast_bolts", [((hx + 3.8 * math.sin(math.tau * k / 9), 16.3, hz + 3.8 * math.cos(math.tau * k / 9)), (0, 1, 0)) for k in range(9)], m["steel"], 0.34, 0.45))
    y = hy + skull_rotor.SWASH_Y - 0.42
    add(revolve("swash_still", (hx, y, hz), (0, 1, 0), [(-0.45, 2.7), (-0.4, 3.75), (0.05, 3.75), (0.1, 2.9)], m["dark"], 16))
    for k in range(3):
        a = math.radians(75 + 120 * k)
        add(fc.rod(f"tilt{k}", (hx + 6.4 * math.sin(a), 13.6, hz + 6.4 * math.cos(a)), (hx + 3.35 * math.sin(a), y - 0.2, hz + 3.35 * math.cos(a)), 0.4, m["steel"], 7))


# --- the tail ---------------------------------------------------------------------------------------------------------------------------------

SPINE = [(2.0, -20.0), (2.2, -28.0), (3.3, -37.5), (5.2, -47.0), (7.7, -56.5), (10.2, -65.5), (12.2, -74.0), (13.4, -82.0), (14.2, -90.0)]


def spine(z):
    """The spine's middle at z and the way it runs there, toward the tail."""
    i = next(k for k in range(1, len(SPINE) - 2) if SPINE[k + 1][1] <= z)
    lo, hi = 0.0, 1.0
    p = SPINE[i - 1:i + 3]

    def pos(u):
        return tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * u + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * u * u
                            + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * u ** 3) for c in (0, 1))

    for _ in range(24):
        u = (lo + hi) / 2
        lo, hi = (u, hi) if pos(u)[1] > z else (lo, u)
    a, b = pos(u - 0.02), pos(u + 0.02)
    n = math.hypot(b[0] - a[0], b[1] - a[1])
    return (0.0, pos(u)[0], z), (0.0, (b[0] - a[0]) / n, (b[1] - a[1]) / n)


# The vertebrae: z, how far they reach.
BONES = ((-32.6, 4.7), (-38.4, 4.2), (-44.8, 3.7), (-51.8, 3.25), (-59.4, 2.85), (-67.4, 2.5))
# Where the three rods run through them, in shares of their reach: across, up.
EYELETS = ((0.0, 1.22), (1.12, -0.42), (-1.12, -0.42))
KNUCKLE = -74.4


def off(z, a=0.0, b=0.0, x=0.0):
    """The point a along the spine from z, b over it, x across."""
    c, w = spine(z)
    return (x, c[1] + w[1] * a - w[2] * b, c[2] + w[2] * a + w[1] * b)


def tail(m, add):
    g = fc.Grid((-7.0, -5.5, -78), (7.0, 18, -29), 0.24)
    p = g.p
    d = None
    for i, (z, r) in enumerate(BONES):
        c, w = spine(z)
        up = (0.0, -w[2], w[1])
        half = 0.30 * r + 0.25
        v = fc.drum(p, off(z, -half), off(z, half), 0.44 * r, None, 0.3)
        for s in (-1, 1):
            v = fc.join_(v, fc.drum(p, off(z, s * half - 0.14 * r), off(z, s * half + 0.14 * r), 0.60 * r, None, 0.28), 0.5)
        # The spine on top, leaning back; the arms, drooping; the keel.
        v = fc.join_(v, fc.bar(p, off(z, 0, 0.35 * r), off(z, 0.42 * r, 1.22 * r), 0.30 * r, 0.23 * r), 0.7)
        v = fc.join_(v, fc.bar(p, off(z, 0, -0.3 * r), off(z, 0.12 * r, -0.72 * r), 0.32 * r, 0.24 * r), 0.6)
        for s in (-1, 1):
            v = fc.join_(v, fc.bar(p, off(z, 0, 0, s * 0.3 * r), off(z, 0.15 * r, -0.42 * r, s * 1.12 * r), 0.30 * r, 0.22 * r), 0.6)
        for x, y in EYELETS:
            a = 0.42 * r if x == 0 else 0.15 * r
            v = fc.join_(v, fc.drum(p, off(z, a - 0.27 * r, y * r, x * r), off(z, a + 0.27 * r, y * r, x * r), 0.31 * r, None, 0.2), 0.3)
        d = v if d is None else np.minimum(d, v)
    # The knuckle the ring hangs on, a vertebra grown into it.
    k = KNUCKLE
    v = fc.join_(fc.drum(p, off(k, -1.5), off(k, 1.4), 2.0, 1.8, 0.5), fc.bar(p, off(k, 0), off(k, 0.6, 2.9), 0.85, 0.6), 0.7)
    for s in (-1, 1):
        v = fc.join_(v, fc.bar(p, off(k, 0), off(k, 0.3, -1.0, s * 2.7), 0.85, 0.65), 0.7)
    d = np.minimum(d, v)
    add(g.mesh("bones", d + 0.05 * fc.bumps(p, 3.0, 5), m["bone"], 2900, least=2.0))
    # The three rods they are strung on, from the neck's collar to the knuckle, a nut behind each vertebra; the tail rotor's shaft between them.
    for j, (x, y) in enumerate(EYELETS):
        path = [off(-25.9, 0, 6.3 if x == 0 else -2.2, 6.5 * x / 1.12)]
        for z, r in BONES:
            a = 0.42 * r if x == 0 else 0.15 * r
            path.append(off(z, a, y * r, x * r))
        path.append(off(KNUCKLE, 0.5, 2.7 if x == 0 else -1.0, 2.5 * x / 1.12))
        path.append(off(KNUCKLE, 2.1, 2.7 if x == 0 else -1.0, 2.5 * x / 1.12))
        add(pipe(f"string{j}", path, 0.36, m["iron"], bend=0.8, sides=6, steps=1))
        for (z, r), q in zip(BONES, path[1:]):
            _, w = spine(z)
            add(fc.nut(f"nut{j}{z}", tuple(q[n] + w[n] * (0.27 * r - 0.05) for n in range(3)), w, 0.72, 0.6, m["iron"]))
        # A turnbuckle where it leaves the neck.
        q, e = path[0], path[1]
        add(revolve(f"turnbuckle{j}", along(q, e, 0.30), tuple(Vector(e) - Vector(q)), [(0, 0.5), (0.1, 0.78), (1.7, 0.78), (1.8, 0.5)], m["dark"], 6))
    add(pipe("shaft", [off(z) for z in (-28.4, -36, -44, -52, -60, -68, KNUCKLE)], 0.6, m["dark"], bend=2, sides=8, steps=1))
    ring(m, add)


def ring(m, add):
    """What is left of the ring at the spine's end: from a stub over the knuckle down round the rotor and up behind it, thinner all the way."""
    g = fc.Grid((-4.2, 0.8, -95.6), (4.2, 24.4, -71.5), 0.2)
    p = g.p
    x, y, z = p
    cx, cy, cz = RING
    turned = np.degrees(np.arctan2(-(y - cy), z - cz))               # 0 ahead, 90 below, 180 behind
    q = np.where(turned < -125, turned + 360, turned)
    t = np.clip(q / 212, 0, 1)
    half, deep = 1.45 - 0.75 * t, 1.25 - 0.62 * t
    rad = np.sqrt((y - cy) ** 2 + (z - cz) ** 2)
    d = fc._box2(x, rad - RING_R, half, deep, 0.45)
    for a, big in ((38, 1.0), (76, 0.85), (113, 0.8), (150, 0.66), (185, 0.55)):
        a = math.radians(a)
        out, way = (0.0, -math.sin(a), math.cos(a)), (0.0, -math.cos(a), -math.sin(a))
        c = tuple(RING[k] + out[k] * (RING_R + 0.15) for k in range(3))
        d = fc.join_(d, fc.block(p, c, (1.75 * big, 1.6 * big, 1.05 * big), 0.4, ((1, 0, 0), out, way)), 0.4)
    ends = np.maximum((q - 212) * math.radians(1) * RING_R + 0.5 * x, (-20 - q) * math.radians(1) * RING_R - 0.6 * x)
    d = fc.both_(d, ends + 0.35 * fc.bumps(p, 1.8, 4), 0.15)
    d = fc.join_(d, fc.block(p, (0, cy - 0.35, cz + RING_R + 0.2), (1.9, 2.2, 1.5), 0.6), 0.8)
    add(g.mesh("ring", d + 0.04 * fc.bumps(p, 3.0, 7), m["bone"], 1200, least=2.0))
    # The arm to the hub, the gears in it, a spoke broken off behind.
    hub = (-1.5, cy, cz)
    add(fc.taper("ring_arm", (-0.9, cy - 0.2, cz + RING_R - 0.4), (-1.5, cy, cz + 0.8), 1.15, 0.95, m["dark"], 7))
    add(revolve("gears", (hub[0] - 1.6, hub[1], hub[2]), (1, 0, 0), [(0, 1.1), (0.2, 1.7), (1.2, 2.0), (2.0, 2.0), (2.2, 1.4), (2.6, 1.1), (2.65, 0.7), (4.4, 0.7)], m["dark"], 12))
    a = math.radians(168)
    out = (0.0, -math.sin(a), math.cos(a))
    add(fc.taper("spoke", tuple(RING[k] + out[k] * RING_R for k in range(3)), tuple(RING[k] + out[k] * (RING_R + 4.6) for k in range(3)), 0.55, 0.26, m["dark"]))


# --- legs and wings ----------------------------------------------------------------------------------------------------------------------------

def legs(m, add):
    """Four stumps: a hip half sunk in the flank, a short shin with a collar, a round pad under it, a ram beside it."""
    for i, (fx, fz) in enumerate(FEET):
        hip = ((9.0, -5.0, fz + 0.2), (14.6, -5.0, fz + 0.2)) if i == 0 else ((5.5, -3.8, fz + 1.4), (12.8, -4.4, fz + 1.0))
        for s in (-1, 1):
            lo, hi = sorted((s * 4.5, s * 19.0))
            g = fc.Grid((lo, GROUND_Y - 0.6, fz - 6), (hi, 1, fz + 6.5), 0.25)
            q = (g.p[0] * s, g.p[1], g.p[2])
            d = fc.drum(q, *hip, 3.4, 3.2, 0.7)
            d = fc.cut_(d, fc.hoop(q, hip[1], (1, 0, 0), 2.1, 0.45, 0.3, 0.1), 0.25)
            knee, ankle = (hip[1][0] - 1.5, hip[1][1], hip[1][2]), (fx, -12.4, fz)
            d = fc.join_(d, fc.bar(q, knee, ankle, 2.3, 1.55), 0.7)
            d = fc.join_(d, fc.drum(q, along(knee, ankle, 0.50), along(knee, ankle, 0.72), 2.7, 2.55, 0.3), 0.25)
            foot = fc.join_(fc.drum(q, (fx, GROUND_Y, fz), (fx, GROUND_Y + 1.45, fz), 4.2, 3.8, 0.3), fc.drum(q, (fx, GROUND_Y + 1, fz), (fx, GROUND_Y + 2.7, fz), 2.9, 2.4, 0.35), 0.25)
            for a in (45, 165, 285):
                a = math.radians(a)
                foot = fc.cut_(foot, fc.block(q, (fx + 4.2 * math.cos(a), GROUND_Y + 0.6, fz + 4.2 * math.sin(a)), (0.9, 1.6, 0.6), 0.2,
                                              ((math.cos(a), 0, math.sin(a)), (0, 1, 0), (-math.sin(a), 0, math.cos(a)))), 0.2)
            d = np.maximum(fc.join_(d, foot, 0.4) + 0.04 * fc.bumps(g.p, 3.5, 20 + i + s), GROUND_Y - g.p[1])

            def seen(p, n):
                return fc.BodyField(CORE, p).d > -0.2

            add(g.mesh(f"leg{i}{s}", d, m["dark"], 560, seen))
            back = -1 if i else 1
            a, b = (s * (hip[1][0] - 0.6), hip[1][1] - 0.6, fz + 3.6 * back), (s * (fx - 0.2), GROUND_Y + 1.2, fz + 2.9 * back)
            add(fc.rod(f"ram{i}{s}", a, along(a, b, 0.62), 0.85, m["iron"]))
            add(fc.rod(f"ram_rod{i}{s}", along(a, b, 0.55), b, 0.45, m["steel"]))


def wings(m, add):
    """The stubs of its wings under the open sides, broken off short: the step one climbs in over, and what a door gun stands on."""
    for s in (-1, 1):
        lo, hi = sorted((s * 7.0, s * 25.5))
        g = fc.Grid((lo, -13, -8), (hi, -6.5, 12), 0.24)
        x, y, z = g.p[0] * s, g.p[1], g.p[2]
        end = [(23.0, 9.6), (23.9, 5.2), (22.7, 2.2), (23.6, -1.6), (22.6, -5.2)] if s > 0 else [(23.6, 9.4), (22.5, 5.6), (23.4, 1.4), (22.6, -2.0), (23.2, -5.0)]
        plan = fc.outline(x, z, [(5.0, -6.6), (5.0, 10.3), (14, 10.2)] + end + [(14, -5.9)])
        half = wing_half(z)
        sec = np.maximum(y - WING_TOP, WING_TOP - 2 * half - y)
        d = fc.both_(plan, sec, 0.6)
        # Hollow at its broken end, a wall standing in it.
        inside = np.maximum(np.maximum(sec + 0.62, 20.0 - x), np.abs(z - 2.5) - 5.6)
        walls = np.abs(z - 4.6) - 0.42
        d = fc.cut_(d, fc.cut_(inside, walls), 0.15)
        # The root, grown into the bulb.
        d = fc.join_(d, fc.bar((x, y, z), (9.2, -10.6, -6.0), (9.2, -10.6, 9.2), 2.3), 2.2)
        d = np.maximum(d, y - WING_TOP)
        d = d + 0.04 * fc.bumps(g.p, 3.0, 40 + s)

        def seen(p, n):
            return fc.BodyField(CORE, p).d > -0.1

        def mat(p, n, s=s):
            half = wing_half(p[2])
            return np.where((p[1] < WING_TOP - 0.45) & (p[1] > WING_TOP - 2 * half + 0.45) & (p[0] * s > 20.2) & (np.abs(n[1]) < 0.95) & (p[0] * s < 22.2) & (p[2] < 8.4), 1, 0)

        add(g.mesh(f"wing{s}", d, [m["dark"], m["inner"]], 760, seen, mat))


# --- what people added -------------------------------------------------------------------------------------------------------------------------

def seat(m, add, name, at, tall):
    """A bucket of thick plate on a block, hide on it: its top 4.5 over the feet, its middle 1.5 ahead of them."""
    x, y, z = at
    top, mid = y + 4.5, z + 1.5
    add(box(f"cushion_{name}", (x - 2.2, top - 0.9, mid - 2.4), (x + 2.2, top, mid + 2.3), m["hide"], 0.35))
    add(box(f"seat_pan_{name}", (x - 2.7, top - 1.6, mid - 3.0), (x + 2.7, top - 0.8, mid + 2.5), m["steel"], 0.15))
    add(box(f"seat_block_{name}", (x - 1.6, y - 0.1, mid - 2.2), (x + 1.6, top - 1.5, mid + 1.4), m["dark"], 0.15))
    add(hull(f"seat_back_{name}", [(xx, yy, zz) for xx in (x - 2.1, x + 2.1) for yy, zz in ((top - 0.2, mid - 2.75), (top + tall - 0.6, mid - 3.85), (top - 0.2, mid - 1.75), (top + tall - 0.6, mid - 2.9))],
             m["hide"], 0.2))
    add(hull(f"seat_shell_{name}", [(x + s * w, yy, zz) for s in (-1, 1) for w, yy, zz in ((2.9, top - 1.4, mid - 3.4), (2.6, top + 0.62 * tall, mid - 4.3), (1.5, top + tall, mid - 4.75), (2.9, top - 1.4, mid - 2.8),
                                                                                             (2.6, top + 0.62 * tall, mid - 3.65), (1.5, top + tall, mid - 4.1))], m["dark"], 0.15))
    for t in (0.22, 0.58):
        z = mid - 3.4 - 1.45 * t
        add(box(f"seat_strap_{name}{t}", (x - 2.85, top - 0.3 + tall * t, z - 0.22), (x + 2.85, top + 0.6 + tall * t, z + 0.9), m["hide"], 0.1))


def inside(m, add):
    """Boards for a floor, the pilot's bucket, wheel and pedals in the cage's middle, the thing's own works beside it, the co-pilot's
    bucket on the other side, a plank to sit on across the back wall."""
    rng = random.Random(8)
    z = WALL + 0.1
    while z < 26.6:
        w = rng.uniform(2.1, 2.7)
        half = min(half_inside(z, FLOOR), half_inside(z + w, FLOOR)) + (0.2 if -5.6 < z + w and z < 11 else 0.35)
        ob = box(f"plank{z:.1f}", (-half, FLOOR - 0.55, z), (half, FLOOR - rng.uniform(0, 0.05), z + w - 0.14), m["timber"], 0.0)
        vary(grain(ob, (1, 0, 0)), rng, (0.72, 1.0))
        add(ob)
        z += w
    for z0, z1 in ((WALL, -5.6), (-5.6, 9.9), (9.9, 20.0), (20.0, 25.4)):    # what shows between the boards
        half = min(half_inside(z0, FLOOR - 0.6), half_inside(z1, FLOOR - 0.6)) - 0.1
        add(box(f"under{z0}", (-half, FLOOR - 0.75, z0), (half, FLOOR - 0.5, z1), m["soot"], 0.0))
    px, py, pz = PILOT
    seat(m, add, "pilot", PILOT, 9.0)
    steering_wheel(add, PILOT, 1.95, 0.3, m["steel"], m["dark"], 26.0, 0.42, 4, m["steel"], 45, m["dark"])
    add(box("dash", (-3.4, -7.4, 25.6), (3.4, -0.9, 28.6), m["relief"], 0.3))
    add(box("dash_brow", (-3.8, -1.2, 25.2), (3.8, -0.3, 28.4), m["dark"], 0.2))
    for i, (gx, gy) in enumerate(((-2.2, -2.3), (2.2, -2.3), (-2.3, -4.4), (2.3, -4.4))):
        add(cylinder(f"dial{i}", (gx, gy, 25.5), 0.8, 0.5, m["bone"], axis="z", segments=8, bevel=0.0))
    for s in (-1, 1):
        add(hull(f"pedal{s}", [(px + s * 1.35 + e * 0.8, y, zz + o) for e in (-1, 1) for y, zz in ((FLOOR + 0.3, pz + 8.5), (FLOOR + 2.3, pz + 9.0)) for o in (0, 0.35)], m["steel"], 0.0))
    # The levers at the pilot's left hand, and the thing's own works on the right with more of them.
    add(pipe("lever", [(2.75, FLOOR, 19.4), (2.75, -1.8, 22.0)], 0.26, m["steel"], sides=6))
    add(cylinder("lever_knob", (2.75, -1.6, 22.1), 0.55, 1.2, m["dark"], axis="y", segments=8, bevel=0.0))
    add(box("works", (-9.2, FLOOR - 0.1, 11.2), (-5.4, -3.6, 20.2), m["relief"], 0.35))
    add(box("works_top", (-8.4, -3.8, 12.0), (-5.0, -2.6, 18.4), m["dark"], 0.25))
    for i, zz in enumerate((13.2, 14.9, 16.6)):
        add(pipe(f"switch{i}", [(-6.4, -2.7, zz), (-5.9 - 0.4 * i, 0.2, zz + 0.8 - 0.5 * i)], 0.2, m["steel"], sides=5))
    add(pipe("conduit", [(-7.4, -4.8, 19.6), (-7.2, -4.4, 23.2), (-2.9, -4.8, 26.8)], 0.5, m["dark"], sides=6, steps=2))
    seat(m, add, "copilot", COPILOT, 8.0)
    # The bench.
    top = FLOOR + 4.5
    add(grain(box("bench", (-9.8, top - 1.7, -11.6), (9.8, top - 0.75, -5.7), m["timber"], 0.12), (1, 0, 0)))
    for x in (-8.0, 0.0, 8.0):
        add(box(f"bench_leg{x}", (x - 0.7, FLOOR - 0.1, -10.8), (x + 0.7, top - 1.6, -7.0), m["dark"], 0.1))
    for k, (x, _, _) in enumerate(BENCH):
        pad = box(f"cushion_bench{k}", (x - 2.9, top - 0.85, -11.4), (x + 2.9, top, -6.0), m["hide"], 0.35)
        vary(pad, rng, (0.75, 1.0))
        add(pad)
    add(box("seat_bench_back", (-10.2, top + 0.8, -12.4), (10.2, top + 8.2, -10.3), m["hide"], 0.35))
    for x in (-5.2, 5.2):
        add(box(f"seat_bench_strap{x}", (x - 0.4, top - 0.2, -11.75), (x + 0.4, top + 8.45, -10.12), m["dark"], 0.0))
    # A hide rolled up under each door's lintel, let down against sand and rain.
    for s in (-1, 1):
        way = [(-4.1, 5.7), (-2.4, 6.75), (0.4, 7.0), (3.0, 7.1), (5.8, 7.05), (8.0, 6.1)]      # over a door gunner's head
        add(pipe(f"roll{s}", [(s * (11.35 + 0.1 * (k % 2)), y, z) for k, (z, y) in enumerate(way)], 0.72, m["hide"], bend=1.2, sides=7, steps=1))
        for z, y in ((-1.9, 6.85), (2.2, 7.08), (6.4, 6.9)):
            add(sweep(f"roll_tie{s}{z}", [(s * 11.4 + 0.86 * math.cos(math.tau * k / 8), y + 0.86 * math.sin(math.tau * k / 8), z) for k in range(8)], [(-0.12, -0.28), (0.12, -0.28), (0.12, 0.28), (-0.12, 0.28)],
                      m["rope"], closed=True, up=(0, 0, 1)))


# --- all of it ----------------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = parts.append
    for make in (bulb, fittings, neck, mast, tail, legs, wings, inside):
        n = len(parts)
        make(m, add)
        for ob in parts[n:]:
            lean(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        print(f"  {make.__name__}: {sum(len(p.vertices) - 2 for ob in parts[n:] for p in ob.evaluated_get(dg).to_mesh().polygons)} triangles")
    check(parts)
    return parts


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def samples(ob):
    """Game points over ob's surface (before it is joined): its vertices and points along its edges."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.array([ob.matrix_world @ k.co for k in me.vertices], np.float32).reshape(-1, 3)
    e = np.array([k.vertices[:] for k in me.edges], int).reshape(-1, 2)
    ev.to_mesh_clear()
    n = min(24, int(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).max(initial=0) / 0.4) + 1)
    v = np.concatenate([v] + [v[e[:, 0]] + (v[e[:, 1]] - v[e[:, 0]]) * (k / n) for k in range(1, n)])
    return np.stack([-v[:, 0], v[:, 2], v[:, 1]], 1)


# What a rider touches: the rest stays out of their space.
SEAT_PARTS = ("cushion", "seat", "steer", "column", "spoke", "pedal")


def check(parts):
    """Names what stands where it must not: in a seated rider's space (its trunk and head over the cushion, its legs ahead), in the rotors'
    way (the long blades' too), under the ground."""
    bad = {}
    for ob in parts:
        q = samples(ob)
        x, y, z = q.T
        if not ob.name.startswith(SEAT_PARTS):
            for i, (sx, sy, sz) in enumerate((PILOT, COPILOT, *BENCH)):
                body = (np.abs(x - sx) < 1.95) & (y > sy + 4.65) & (y < sy + 14.4) & (z > sz - 0.35) & (z < sz + 4.0)
                legs_ = (np.abs(x - sx) < 1.95) & (y > sy + 0.6) & (y < sy + 6.6) & (z > sz + 4.0) & (z < sz + 8.4)
                bad[ob.name, f"seat {i}"] = body | legs_
        r = np.hypot(x - ROTOR_HUB[0], z - ROTOR_HUB[2])
        bad[ob.name, "the rotor's way"] = (r < LONGEST + 1) & (y > ROTOR_HUB[1] - (1.5 if r.min() < 6 else 2.0))
        r = np.hypot(y - TAIL_HUB[1], z - TAIL_HUB[2])
        bad[ob.name, "the tail rotor's way"] = (np.abs(x - TAIL_HUB[0]) < 1.25) & (r > 2.6) & (r < TAIL_RADIUS + 0.25)
        bad[ob.name, "the ground"] = y < GROUND_Y - 0.05
        for key in [k for k in bad if k[0] == ob.name and isinstance(bad[k], np.ndarray)]:
            hit = q[bad.pop(key)]
            if len(hit):
                c = hit.mean(0)
                print(f"  CHECK {key[0]} in {key[1]}: {len(hit)} points about ({c[0]:.1f}, {c[1]:.1f}, {c[2]:.1f})")


def settle(ob):
    """Faces the smoothing turned against their own normals (folds a thinned out mesh keeps) shaded flat: the exporter refuses them."""
    me = ob.data
    for _ in range(4):
        normals = me.corner_normals
        bad = [f for f in me.polygons if f.use_smooth and min(f.normal.dot(normals[i].vector) for i in f.loop_indices) < 0.15]
        if not bad:
            return
        for f in bad:
            f.use_smooth = False
        me.update()


def shade_of(ob):
    """{a game point (spot): how much of the sky it sees, 0 to 1} of a mesh whose occlusion is baked (none in zcheck.py: nothing)."""
    me, light = ob.data, {}
    if "ao" not in me.color_attributes:
        return light
    ao = me.color_attributes["ao"].data
    for loop in me.loops:
        light.setdefault(loop.vertex_index, []).append(ao[loop.index].color[0])
    return {fc.spot((-v.co.x, v.co.z, v.co.y)): sum(light[v.index]) / len(light[v.index]) for v in me.vertices if v.index in light}


def dirt(bend, light, deep=0.38):
    """The dust from the ground up over all of it, and what lies deep darker than the bake alone has it, down to deep (the game's shade is
    bright: the sockets have to stay holes); on the cast parts the edges worn pale and earth in the hollows, large uneven patches."""
    def fn(p, name):
        spot = fc.spot(p)
        base = 0.72 + 0.28 * max(0.0, min(1.0, (p[1] + 15) / 9))
        base *= deep + (1 - deep) * min(1.0, 1.3 * light.get(spot, 1.0))
        if name not in CAST:
            return base, base, base
        k = bend.get(spot, 0.0)
        base *= 1 + 0.13 * noise.noise(Vector((p[0] / 9 + 3, p[1] / 7, p[2] / 9)))
        worn = (0.13, 0.15, 0.17) if k > 0 else (0.36, 0.44, 0.54)
        return tuple(base * (1 + w * k) for w in worn)
    return fn


# The materials of the cast parts.
CAST = ("Bone", "Dark", "Shell")


def materials():
    t = tiled_material
    return {
        "bone": t("Bone", "relic.png", 30, own=True, rough=0.95, tint=(0.370, 0.327, 0.260)),
        "shell": t("Shell", "relic.png", 22, own=True, rough=0.95, tint=(0.330, 0.284, 0.216)),
        "dark": t("Dark", "relic_dark.png", 26, own=True, rough=0.9, tint=(0.50, 0.435, 0.365)),
        "steel": t("Steel", "Scratch_C_13.dds", 9, "Scratch_C_13_n.dds", tint=(0.22, 0.21, 0.20)),
        "inner": t("Inner", "relic_dark.png", 18, own=True, rough=0.9, tint=(0.40, 0.34, 0.28)),
        "iron": t("Iron", "BoneLoop_DIF.dds", 11, "BoneLoop_NML.dds", tint=(0.60, 0.64, 0.70)),
        "soot": t("Soot", "relic_dark.png", 26, own=True, rough=0.9, tint=(0.2, 0.19, 0.18)),
        "plate": t("Plate", "basicGate.dds", 16, "basicGate_n.dds", tint=(0.36, 0.292, 0.257)),
        "sheet": t("Sheet", "armour.png", 15, own=True, rough=0.95, tint=(0.43, 0.375, 0.32)),
        "hide": t("Hide", "Leatheresque_DIF.dds", 16, "Leatheresque_NML.dds", tint=(0.39, 0.345, 0.345)),
        "timber": t("Timber", "OldTimber_DIF.dds", 14, "OldTimber_NML.dds", tint=(0.41, 0.36, 0.31)),
        "relief": t("Relief", "GreeblePanel01_DIF_HI.dds", 12, "GreeblePanel01_NML_HI.dds", tint=(1.0, 0.95, 0.9)),
        "rope": t("Rope", "Tiling_Cloth_diffuse.dds", 4, "Tiling_Cloth_normal.dds", tint=(0.20, 0.19, 0.175)),
        "sack": t("Sack", "Tiling_Cloth_diffuse.dds", 11, "Tiling_Cloth_normal.dds", tint=(0.40, 0.37, 0.33)),
        "glass": t("Glass", "Scratch_C_82.dds", 9, tint=(1.0, 0.86, 0.60)),
    }


ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else []


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepSkullSkull"
    m = materials()
    used, made = [], {}

    def write(name, parts):
        file = f"madbeep_skull_{name}.mesh"
        ob = made[name] = join(name, parts, angle=58, weighted=False)
        settle(ob)
        fc.shade_cast(ob)
        # What stands on the body lies in its shade too; everything else is baked alone.
        for other in made.values():
            other.hide_render = other is not ob and not (other.name == "body" and name.startswith(("turret", "cargo", "armour")))
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, file), dirt(fc.bends(ob), shade_of(ob), 0.8 if name == "cargo" else 0.38)))
        print(f"{file}: {triangles(ob)} triangles")

    fits = {
        "body": lambda: build_body(m), "rotor": lambda: skull_rotor.lifting(m, ROTOR_RADIUS), "tailrotor": lambda: skull_rotor.tail(m, TAIL_RADIUS),
        "rotor_long": lambda: skull_rotor.lifting(m, LONGEST),
        "turret_left": lambda: skull_fits.gun(m, 1), "turret_right": lambda: skull_fits.gun(m, -1), "cargo": lambda: skull_fits.cargo(m),
        "armour_scrap": lambda: skull_fits.scrap(m), "armour_plates": lambda: skull_fits.plates(m), "armour_heavy": lambda: skull_fits.heavy(m),
    }
    for stage in ("scrap", "plates", "heavy"):
        for s, name in ((1, "left"), (-1, "right")):
            fits[f"armour_{stage}_{name}"] = lambda stage=stage, s=s: skull_fits.door(m, stage, s)
    for name, make in fits.items():
        if not ONLY or name in ONLY:
            write(name, make())
    if not ONLY:
        write_tiled_materials(os.path.join(OUT_DIR, "madbeep_skull_skull.material"), prefix, used, OUT_DIR)
    if PICTURE:
        for ob in made.values():
            ob.hide_render = False
        picture([made["body"]], PICTURE, [placed(made["rotor"], ROTOR_HUB), placed(made["tailrotor"], TAIL_HUB)])


main()
