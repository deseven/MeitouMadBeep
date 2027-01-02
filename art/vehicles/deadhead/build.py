"""Builds the Deadhead: the head of an ancient machine, whole but for one long tear, carried on two girders; and what is bought for it
(kits.py). shell.py has the shell's surface and the ways its parts are made.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/deadhead/build.py -- <textures dir> <out dir> [--picture <file>]
        [--icons <dir>] [--draft] [--only body,seats,...]

The head (POD) is one heavy shell from the neck's hoop to a closed, dented nose; everything laid on it follows its surface (skin() makes it with
its openings, torn or sawn). The crew sits closed in: a slit under the brow's hoop to look out by, a door of planks in a sawn doorway on the
driver's side (-x), a lid in the socket of a lost arm on the passenger's, two bars across the torn window over it, boards in the neck. The nose
and the waist are ripped open aslant (GASH), from the left cheek over the crown to the right flank: the battery bay, its floor raised over the front
axle for the motor there. On the stump of the machine's other arm is the socket it is charged through, in the pot over that the lead. Behind the neck
lies today's work: a plank bed with unequal sides on the two girders, their ends bare, and under it a tray for a second battery.

Writes madbeep_deadhead_body.mesh, _axles.mesh, _axles_lifted.mesh, what drives it (drive.py; what comes with a motor or a battery is round
its mount) _motor_front.mesh, _motor_rear.mesh, _cover_front.mesh, _cover_rear.mesh, _held_medium.mesh, _held_light.mesh, _held_second.mesh,
_wedges.mesh, the bed's kits _seats.mesh, _cargo.mesh, _turret.mesh, the armour _armour_scrap.mesh, _armour_plates.mesh, and
madbeep_deadhead_head.material.
"""
import math
import os
import random
import sys

from mathutils import Matrix, Vector, kdtree, noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import (B, OUT_DIR, PICTURE, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, steering_wheel, suspension_frame,  # noqa: E402
                             tiled_material, vary, write_tiled_materials)
from common.formkit import V, bar, bolts, capped, grid, pipe, revolve, sweep  # noqa: E402
from vehicles.deadhead import drive  # noqa: E402
from vehicles.deadhead import kits  # noqa: E402
from vehicles.deadhead.shell import (BATTERY, BED_BACK, BED_FRONT, BED_X, BED_Y, COLLAR_Z, DOORWAY, FLOOR_Y, FRONT_Z, GASH, GIRDER_X, HATCH, HUB_Y, LAMP,  # noqa: E402
                                     LOUVRES, LOW, MOTOR_Z, POD, POT, REAR_Z, SEAT, SECOND, SILL, SLIT, TORN, WHEEL_X, WINDOW, DOOR_BACK, DOOR_OUT, DOOR_PIN, along, brow,
                                     collar, crown, cut_path, door_at, flank, grained, joint, lashing, lifted, lip, mend_uvs, neck, over, patch, peg, projected, ray, rim,
                                     ring, ripped, rounded, sawn, skin, smooth, socket, soft_roll, solve, straighten, two_faced)


# --- the head -------------------------------------------------------------------------------------------------------------------------------

def head(m, parts, rng):
    add = parts.append
    iron = m["iron"]
    # The shell's outer edge: the neck, down to the sills beside the riders, to the girders along the waist, closed below the nose.
    necks = [(solve(POD, neck, a), a) for a in [LOW + (180 - 2 * LOW) * i / 60 for i in range(61)]]
    seam = [20.0 + (POD.z1 - 20.0) * i / 10 for i in range(11)]
    outer = necks + [(10.4, 180 - LOW), (12.2, 247), (19.4, 247)] + [(z, 270) for z in seam] + [(POD.z1, 270 - 360 * i / 24) for i in range(1, 24)] + \
        [(z, -90) for z in seam[::-1]] + [(19.4, -67), (12.2, -67), (10.4, LOW)]
    slit = [(z, over(POD, z, x)) for x, z in SLIT]
    doorway = [(z, flank(POD, z, y, -1)) for z, y in DOORWAY]
    slots = [[(z, flank(POD, z, y, 1)) for z, y in rounded([(z - 0.28, 0.6), (z + 0.28, 0.6), (z + 0.7, 3.2), (z + 0.14, 3.2)], 0.26, 3, 0.6)] for z in LOUVRES]
    gash = [(z, a, h * min(1.0, max(0.15, abs(z - COLLAR_Z) - 0.9))) for z, a, h in GASH]
    add(skin("pod", POD, [(z, a, 0.0) for z, a, _ in sawn(POD, outer, 0.8)],
             [(ripped(POD, gash, 5), True), (ripped(POD, WINDOW, 2, bite=(0.10, 0.2)), True), sawn(POD, slit, 0.5), sawn(POD, doorway),
              sawn(POD, socket()), *[sawn(POD, s, 0.5) for s in slots]],
             0.9, (m["bone"], iron), tip=COLLAR_Z))
    # Three hoops hold it: at the neck, over the brow and round the collar, where one spans the tear. Each is two halves, bolted.
    add(rim("neck_ring", cut_path(POD, neck, LOW, 180 - LOW), lip(2.1, 1.35, 0.95), iron, closed=False))
    add(bolts("neck_bolts", lifted(cut_path(POD, neck, LOW + 8, 172 - LOW, da=13), 1.33), m["frame"], 0.3, 0.2))
    add(rim("brow_ring", cut_path(POD, brow, LOW, 180 - LOW), lip(1.6, 0.95, 1.0), iron, closed=False))
    add(bolts("brow_bolts", lifted(cut_path(POD, brow, LOW + 10, 170 - LOW, da=15), 0.93), m["frame"], 0.26, 0.2))
    add(rim("collar", cut_path(POD, collar, -62, 242, da=7), lip(1.3, 0.7, 0.5), iron, closed=False))
    add(bolts("collar_bolts", lifted(cut_path(POD, collar, -20, 200, da=24), 0.68), m["frame"], 0.24, 0.18))
    joint("neck_joint", m, add, POD, neck, 47, 1.0, 1.5)
    joint("brow_joint", m, add, POD, brow, 118, 0.7, 1.3)
    joint("collar_joint", m, add, POD, collar, 28, 0.55, 1.2)
    for s in (-1, 1):
        add(bar(f"sill{s}", (s * 8.3, SILL - 0.25, -2.6), (s * 8.3, SILL - 0.25, 9.8), 1.4, 1.2, m["frame"], edge=0.12))
        for name, cut_, w in (("neck", neck, 2.3), ("brow", brow, 2.0)):
            z = cut_(0, SILL)
            add(box(f"{name}_foot{s}", (s * 8.35 - 0.85, SILL - 0.95, z - w / 2), (s * 8.35 + 0.85, SILL + 0.95, z + w / 2), iron, 0.14))
            add(bolts(f"{name}_foot_bolts{s}",
                      [((s * 9.2, y, z + dz), (s, 0, 0)) for y, dz in ((SILL + 0.5, 0.55), (SILL + 0.5, -0.55), (SILL - 0.5, 0))], m["frame"], 0.24, 0.18))
        # Saddles from the sill to the girder.
        for z in (0.2, 8.4):
            add(bar(f"saddle{s}{z}", (s * 8.6, SILL - 0.75, z), (s * GIRDER_X, SILL - 0.75, z), 1.0, 0.7, m["frame"]))
    # The slit's upper edge lies under the brow's hoop; a forged lip along the lower one, its ends tucked under the hoop.
    ends = smooth([(-7.4, 8.3), (-7.4, 9.4), (-6.95, 10.5), (-5.0, 10.8), (0, 10.65), (4.6, 10.05), (6.2, 9.45), (6.55, 8.3)], 0.6)
    add(rim("slit_lip", along(POD, [(z, over(POD, z, x)) for x, z in ends]), lip(0.8, 0.5, 0.8), iron, closed=False))
    # The eye it was lifted by, and a sun hide rolled up behind the brow.
    soft_roll(add, "sunroll", [(x, crown(POD, 2.9, x) + 0.6, 2.9) for x in (-3.0, -1.0, 1.0, 2.6)], 0.92, (1.1, 4.4), m["hide"], m["rope"], 0.16)
    a = 88
    z = solve(POD, brow, a)
    p, n = V(POD.at(z, a)), V(POD.normal(z, a))
    add(hull("lug", [tuple(p + n * h + Vector((dx, 0, dz))) for h, w in ((0.7, 0.75), (1.45, 0.45)) for dx in (-w, w) for dz in (-0.5, 0.5)], iron, 0.08))
    add(ring("lug_eye", tuple(p + n * 1.85), 0.72, 0.22, m["frame"], axis="z", segments=14))
    add(rim("doorway", along(POD, [(z, flank(POD, z, y, -1)) for z, y in DOORWAY]), lip(0.95, 0.5, 0.95), iron))
    door(m, add, rng)
    hatch(m, add)
    # Two bars across the torn window, and a hide rolled up over it to let down.
    for z0, z1 in ((2.1, 2.3), (3.9, 4.2)):
        a, b = POD.at(z0, flank(POD, z0, 5.1, 1), 0.2), POD.at(z1, flank(POD, z1, 8.9, 1), 0.2)
        add(bar(f"window_bar{z0}", a, b, 0.62, 0.4, m["frame"], up=(1, 0.4, 0), edge=0.06))
        add(bolts(f"window_bolts{z0}", [(tuple(V(a).lerp(V(b), t) + V((0.17, 0.08, 0))), (0.92, 0.4, 0)) for t in (0.07,)], iron, 0.2, 0.16))
    soft_roll(add, "window_hide", [POD.at(z, flank(POD, z, y, 1), 0.5) for z, y in ((1.35, 8.85), (3.7, 9.0), (6.3, 8.8))], 0.62, (0.9, 3.9),
              m["hide"], m["rope"], 0.14)
    nose(m, add)
    plate_, spots = patch("mend", POD, (m["plate"], iron), 8.65, 10.85, -2.3, 2.0, 1, lean=0.0)
    add(plate_)
    add(bolts("mend_bolts", lifted(spots, 0.02), m["frame"], 0.22, 0.18))
    stump(m, add)
    parts += drive.charging(m, random.Random(20))
    step(m, add)


def nose(m, add):
    """What is on the closed nose: a band aslant under the chin, the lamps' barrels."""
    iron, frame_ = m["iron"], m["frame"]
    # A band from the tear's front lip aslant over the nose and under the chin.
    tilt = math.radians(-24)
    path = []
    for a in range(76, -118, -9):
        r = math.radians(a)
        path.append(ray(POD, (0.4, -0.6, 19.6), (math.sin(r) * math.sin(tilt), math.sin(r) * math.cos(tilt), math.cos(r))))
    add(rim("band", path, lip(1.5, 0.55, 0.5), iron, closed=False))
    add(bolts("band_bolts", [(tuple(p + n * 0.54), tuple(n)) for p, n in path[1::3]], frame_, 0.24, 0.18))
    # The lamps: two barrels of the old machine with mouths as thick as a fist, strapped to the cheeks; the left one closes the tear's lower end.
    for s in (-1, 1):
        lamp = Vector((s * LAMP[0], LAMP[1], LAMP[2]))
        axis = Vector((s * 0.07, -0.05, 1)).normalized()
        foot = tuple(lamp - axis * 5.0)
        add(revolve(f"lobe{s}", foot, tuple(axis), [(0, 0.3), (0.25, 1.05), (0.8, 1.6), (1.6, 1.85), (4.6, 1.9)], m["bone"], 22))
        add(revolve(f"lobe_band{s}", foot, tuple(axis), [(1.9, 2.0), (2.0, 2.1), (2.6, 2.1), (2.7, 2.0)], frame_, 22, 0.3))
        add(revolve(f"lamp_ring{s}", foot, tuple(axis), [(3.8, 1.95), (4.05, 2.4), (5.25, 2.4), (5.6, 2.2)], iron, 22, 0.6))
        add(revolve(f"lamp{s}", foot, tuple(axis), [(4.6, 1.65), (4.9, 1.6), (5.02, 1.25), (5.08, 0.1)], m["glass"], 22))
        u, v, w = fk._frame(tuple(axis))
        for k in (-1, 1):
            add(bar(f"lamp_guard{s}{k}", tuple(lamp + u * (0.6 * k) - v * 1.85 + w * 0.45), tuple(lamp + u * (0.6 * k) + v * 1.85 + w * 0.45), 0.24, 0.24,
                    frame_, up=tuple(w), edge=0.03))


def door(m, add, rng):
    """The driver's door: planks on two straps, hung on the brow's hoop and standing ajar."""
    pin, back, out, at = DOOR_PIN, DOOR_BACK, DOOR_OUT, door_at

    def plank(name, u0, u1, v0, v1, w0, w1, mat, edge, slant=0.0):
        return hull(name, [at(u, v, w) for u in (u0, u1) for v in (v0, v1 + slant * (u - u0)) for w in (w0, w1)], mat, edge)

    u = 0.1
    for i, (wide, low, top, slant) in enumerate(((1.45, -2.9, 5.5, 0.10), (1.3, -3.0, 5.95, -0.08), (1.6, -2.8, 5.7, 0.12), (1.35, -2.95, 6.1, -0.2))):
        board = plank(f"door{i}", u + 0.04, u + wide - 0.04, low, top, 0.0, 0.6, m["timber"], 0.1, slant)
        vary(board, rng, (0.78, 1.0))
        add(board)
        u += wide
    for v in (-1.35, 3.85):
        strap = [at(a, b, w) for a, h in ((-0.1, 0.5), (4.6, 0.36)) for b in (v - h, v + h) for w in (0.52, 0.84)]
        add(hull(f"door_strap{v}", strap + [at(5.3, v, w) for w in (0.52, 0.8)], m["iron"], 0.05))
        add(bolts(f"door_bolts{v}", [(at(a, v, 0.83), tuple(out)) for a in (0.8, 2.2, 3.6, 4.7)], m["frame"], 0.2, 0.15))
        add(peg(f"door_knuckle{v}", at(0, v, 0.45), 0.42, 1.5, m["frame"]))
        add(box(f"door_hanger{v}", (pin.x - 0.35, v - 0.45, 6.75), (pin.x + 0.75, v + 0.45, 7.9), m["frame"], 0.1))
    add(grained(plank("door_batten", 0.5, 5.4, 0.6, 1.3, -0.35, 0.02, m["timber"], 0.08), tuple(back), 14))
    add(ring("door_ring", at(5.0, 1.3, 0.75), 0.55, 0.14, m["iron"], axis=tuple(out)))
    add(plank("door_staple", 4.85, 5.15, 1.72, 1.98, 0.5, 1.0, m["frame"], 0.05))


def hatch(m, add):
    """The passenger's way in: the socket of the machine's lost arm, an oval lid hung in it, a stirrup below."""
    cz, cy, hw, _ = HATCH
    add(rim("socket", along(POD, socket(1.17)), lip(1.25, 0.95, 0.7), m["iron"]))
    add(bolts("socket_bolts", along(POD, socket(1.17, 12), 0.93), m["frame"], 0.24, 0.18))
    # The lid, a little domed, swung out about its front edge.
    pin, swing = Vector((10.2, 0, cz + hw + 0.25)), math.radians(9)

    def turned(p):
        d = V(p) - Vector((pin.x, 0, pin.z))
        return tuple(Vector((pin.x + d.x * math.cos(swing) - d.z * math.sin(swing), d.y, pin.z + d.x * math.sin(swing) + d.z * math.cos(swing))))

    rows = [[turned(p) for p, _ in along(POD, socket(k), h)] for k, h in ((0.90, -0.15), (0.93, 0.3), (0.87, 0.52), (0.5, 0.6), (0.06, 0.62))]
    add(projected(capped("lid", rows, m["plate"])))
    for y in (cy - 1.5, cy + 1.5):
        path = []
        for z in (cz + 2.35 - 0.6 * k for k in range(8)):
            a = flank(POD, z, y, 1)
            path.append((turned(POD.at(z, a, 0.72)), V(turned(POD.at(z, a, 1.0))) - V(turned(POD.at(z, a)))))
        add(rim(f"lid_strap{y}", path, lip(0.7, 0.32, 0.2), m["iron"], closed=False))
        add(peg(f"lid_knuckle{y}", (pin.x, y, pin.z), 0.36, 1.2, m["frame"]))
        add(box(f"lid_hanger{y}", (pin.x - 1.0, y - 0.35, pin.z - 0.2), (pin.x + 0.12, y + 0.35, pin.z + 0.7), m["frame"], 0.08))
    p = V(turned(POD.at(cz - 1.5, flank(POD, cz - 1.5, cy, 1), 1.05)))
    add(ring("lid_ring", tuple(p), 0.5, 0.13, m["iron"], axis="x", segments=12))
    add(pipe("stirrup", [(8.9, -3.9, 1.7), (10.1, -5.1, 1.7), (10.1, -5.1, 4.7), (8.9, -3.9, 4.7)], 0.24, m["iron"], bend=0.5, sides=8))


def stump(m, add):
    """The stump of the machine's other arm behind the neck: a drum between two forged plates, a pot on a crank."""
    y, z = 2.5, -4.1
    iron, frame_ = m["iron"], m["frame"]
    for x0, x1, r in ((-8.5, -7.45, 2.65), (-10.95, -10.05, 2.25)):
        outline = [(r * math.cos(math.radians(a)), r * 1.12 * math.sin(math.radians(a))) for a in (18, 52, 90, 128, 162, 200, 240, 300, 340)]
        add(fk.bevel(capped(f"cheek{x0}", [[(x, y + v, z + u) for u, v in outline] for x in (x0, x1)], iron), 0.26))
    add(revolve("drum", (-10.15, y, z), (1, 0, 0), [(0, 1.7), (0.35, 1.95), (1.4, 1.95), (1.75, 1.7)], frame_, 16))
    add(bar("arm_root", (-7.9, 1.8, -2.2), (-7.9, y, z), 1.0, 2.6, iron, edge=0.2))
    top = V(POT)
    axis = Vector((0.0, 0.84, -0.54)).normalized()
    foot = top - axis * 5.4
    add(bar("crank", (-9.25, y + 0.3, z), tuple(foot + axis * 0.4), 1.7, 1.5, iron, up=(1, 0, 0), edge=0.25))
    add(revolve("pot", tuple(foot), tuple(axis), [(0.3, 1.25), (0.7, 1.55), (2.7, 1.9), (4.8, 2.1)], iron, 20, 0.5))
    add(revolve("pot_foot", tuple(foot), tuple(axis), [(-0.1, 0.9), (0.1, 1.35), (0.75, 1.5), (0.95, 1.3)], frame_, 16))
    add(revolve("pot_lip", tuple(foot), tuple(axis), [(4.15, 2.12), (4.35, 2.42), (5.2, 2.42), (5.45, 2.25)], iron, 20, 0.75))
    u, v, _ = fk._frame(tuple(axis))
    for k in range(4):
        a = math.tau * (k + 0.35) / 4
        out = u * math.cos(a) + v * math.sin(a)
        add(sweep(f"pot_stave{k}", [tuple(foot + axis * t + out * r) for t, r in ((0.9, 1.62), (2.7, 1.9), (4.3, 2.06))],
                  [(-0.35, -0.2), (0.35, -0.2), (0.35, 0.2), (-0.35, 0.2)],
                  frame_, up=tuple(out), edge=0.05))


def step(m, add):
    """A plank on two irons from the sill, to climb in by."""
    add(grained(box("tread", (-11.3, -3.55, 1.0), (-9.0, -3.12, 6.4), m["timber"], 0.08), (0, 0, 1), 14))
    for z in (1.7, 5.7):
        add(bar(f"tread_strap{z}", (-11.0, -3.07, z), (-8.4, -3.0, z), 0.6, 0.18, m["frame"], edge=0.04))
        add(hull(f"tread_iron{z}", [(x, y, z + dz) for dz in (-0.16, 0.16) for x, y in ((-8.8, -3.52), (-11.0, -3.52), (-11.0, -3.72), (-8.8, -4.2))], m["frame"], 0))


# --- the frame and the bed ------------------------------------------------------------------------------------------------------------------

GIRDER = [(-0.75, -0.75), (0.75, -0.75), (0.75, -0.44), (0.26, -0.32), (0.26, 0.32), (0.75, 0.44), (0.75, 0.75), (-0.75, 0.75), (-0.75, 0.44),
          (-0.26, 0.32), (-0.26, -0.32), (-0.75, -0.44)]


def half_width(y):
    """The shell's half width at height y in the neck."""
    w, y0, y1, n, _ = POD.station(neck(0, y))
    return w * max(0.0, 1 - min(1.0, abs((y - (y1 + y0) / 2) / ((y1 - y0) / 2))) ** n) ** (1 / n)


def frame(m, parts, rng):
    add = parts.append
    for s in (-1, 1):
        x = s * GIRDER_X
        add(sweep(f"girder{s}", [(x, -4.3, 21.4), (x, -4.3, -2.6), (x, -2.2, -5.6), (x, -2.2, -25.0)], GIRDER, m["frame"]))
        # Tow eyes in both ends.
        for z, y in ((21.9, -4.3), (-25.0, -2.2)):
            add(ring(f"eye{s}{z}", (x, y, z), 0.75, 0.2, m["iron"], axis="x", segments=14))
        # Forged cradles the shell lies in.
        for z in (12.9, 20.2):
            add(hull(f"cradle{s}{z}", [(s * a, y, z + dz) for a, y in ((3.3, -3.62), (5.0, -3.62), (5.6, -2.2), (5.0, -2.4)) for dz in (-0.55, 0.55)],
                     m["frame"], 0.1))
    parts += drive.bay(m) + drive.rack(m) + drive.conduit(m)
    # The first one ends short of the second battery.
    for z, x in ((-6.8, 5.0), (-9.6, 7.0), (-15.9, 7.0), (-19.4, 7.0)):
        add(bar(f"bearer{z}", (-7.0, -1.72, z), (x, -1.72, z), 0.9, 0.6, m["frame"]))
    add(hull("floor", [(s * x, y, z) for s in (-1, 1) for x, z in ((6.9, -1.9), (7.3, 3.5), (6.6, 8.0), (5.4, 11.2))
                       for y in (FLOOR_Y - 0.4, FLOOR_Y)], m["dark"], 0.08))
    loop = [p for p, _ in cut_path(POD, lambda x, y: 11.4, LOW, 180 - LOW, lift=-0.85)]
    add(capped("firewall", [[(x, min(y, 5.6), 11.4 + dz) for x, y, _ in loop] for dz in (-0.2, 0.2)], m["dark"]))
    # The neck: a plate with the stubs of what the head was cut off from, boards above it, a slit left between them.
    for i, (y0, y1, mat, t) in enumerate(((SILL, 2.5, "dark", 0.22), (2.62, 4.35, "timber", 0.34), (4.45, 6.3, "timber", 0.34), (7.9, 9.0, "timber", 0.34))):
        board = hull(f"neck{i}", [(s * (half_width(y) - 0.75), y, neck(0, y) + dz) for s in (-1, 1)
                                  for y in ((y0, (y0 + y1) / 2, y1) if i == 0 else (y0, y1)) for dz in (-t, t)], m[mat], 0.08)
        if i:
            grained(board, (1, 0, 0), 14)
            vary(board, rng, (0.75, 0.95))
        add(board)
    for x in (-4.6, 4.2):
        add(bar(f"neck_post{x}", (x, 0.6, neck(0, 0.6) - 0.5), (x, 8.7, neck(0, 8.7) - 0.5), 0.9, 0.4, m["frame"], up=(0, 0, 1), edge=0.06))
        add(bolts(f"neck_post_bolts{x}", [((x, y, neck(0, y) - 0.7), (0, 0, -1)) for y in (1.4, 3.5, 5.4, 8.4)], m["iron"], 0.2, 0.16))
    for i, (x, y, r, long, dx, dy, mat) in enumerate(((0.3, 1.0, 1.35, 1.1, 0.0, 0.04, "iron"), (-2.6, 1.2, 0.62, 1.3, -0.12, 0.0, "frame"),
                                                      (2.7, 0.7, 0.75, 0.9, 0.1, -0.05, "iron"), (5.6, 1.0, 0.5, 1.1, 0.1, 0.1, "frame"))):
        c, axis = (x, y, neck(x, y) - 0.1), (dx, dy, -1)
        add(revolve(f"stub{i}", c, axis, [(0, r), (long, r)], m[mat], 14, r * 0.28))
        add(revolve(f"stub_collar{i}", c, axis, [(-0.06, r + 0.32), (0.4, r + 0.32), (0.55, r + 0.15)], m["frame"], 14))


def bed(m, parts, rng):
    add = parts.append
    n = 7
    w = 2 * BED_X / n
    for i in range(n):
        x = -BED_X + w * i
        plank = box(f"plank{i}", (x + 0.07, BED_Y - 1.0, BED_BACK - rng.uniform(0, 0.5)), (x + w - 0.07, BED_Y, BED_FRONT), m["timber"], 0.12)
        vary(plank, rng, (0.72, 1.0))
        add(plank)
    for z in (-3.4, -20.2):
        add(box(f"strap{z}", (-BED_X + 0.6, BED_Y - 0.14, z - 0.45), (BED_X - 0.2, BED_Y + 0.13, z + 0.45), m["frame"], 0.05))
        add(bolts(f"strap_bolts{z}", [((-BED_X + w * (i + 0.5), BED_Y + 0.12, z), (0, 1, 0)) for i in range(n)], m["iron"], 0.2, 0.14))
    # A gate's panel on the +x side with its frame outside; both sides stand on the planks, inside the tyres (x 8.1).
    panel = [(BED_FRONT - 0.5, -0.6), (BED_FRONT - 0.5, 2.9), (BED_FRONT - 1.5, 3.9), (-8.9, 3.9), (-10.1, 2.7), (-15.4, 2.7), (-16.4, 3.6),
             (BED_BACK + 0.9, 3.6), (BED_BACK, 2.8), (BED_BACK, -0.6)]
    add(fk.bevel(capped("panel", [[(x, y, z) for z, y in panel] for x in (6.5, 7.3)], m["plate"]), 0.18))
    for z, y in ((-3.6, 3.2), (-8.0, 3.5), (-17.6, 3.2), (-20.7, 2.9)):
        add(bar(f"stay{z}", (7.5, -1.3, z), (7.5, y, z), 0.9, 0.5, m["frame"], up=(1, 0, 0), edge=0.12))
        add(bolts(f"stay_bolts{z}", [((7.74, y - 0.4, z), (1, 0, 0)), ((7.74, 0.3, z), (1, 0, 0))], m["iron"], 0.2, 0.14))
    add(bar("rail", (7.4, -1.15, BED_FRONT - 0.9), (7.4, -1.15, BED_BACK + 0.35), 0.6, 0.9, m["frame"], edge=0.1))
    # The right side: a beam, stakes in iron pockets on it, a pole lashed along them.
    x = -6.65
    add(grained(bar("curb", (x, 0.3, BED_FRONT - 0.7), (x, 0.3, BED_BACK + 0.3), 1.2, 1.5, m["timber"], edge=0.15), (0, 0, 1), 14))
    stakes = ((-8.2, 3.9, 0.10), (-13.4, 3.5, -0.06), (-19.6, 4.1, 0.05))
    for z, y, lean in stakes:
        post = bar(f"stake{z}", (x - 0.84, -1.5, z), (x - 0.84 - lean * 2, y, z + lean * 3), 0.85, 0.7, m["timber"], up=(1, 0, 0), edge=0.1)
        grained(post, (-lean * 2, y + 1.5, lean * 3), 14)
        vary(post, rng, (0.8, 1.0))
        add(post)
        add(box(f"pocket{z}", (x - 1.3, -0.75, z - 0.62), (x - 0.4, 0.75, z + 0.62), m["frame"], 0.08))
        add(bolts(f"pocket_bolts{z}", [((x - 1.29, y_, z + dz), (-1, 0, 0)) for y_ in (-0.35, 0.35) for dz in (-0.42, 0.42)], m["iron"], 0.17, 0.12))
    pole = pipe("pole", smooth([(x - 0.35, 2.95, -7.0), (x - 0.45, 2.85, -11.0), (x - 0.3, 3.0, -16.0), (x - 0.4, 2.9, -21.4)], 1.6), 0.36,
                m["timber"], sides=8)
    for corner in pole.data.attributes["uv_own"].data:
        corner.vector = (corner.vector.y, corner.vector.x, corner.vector.z)
    vary(pole, rng, (0.85, 0.95))
    add(pole)
    for z, y, lean in stakes:
        lashing(add, f"lashing{z}", (x - 0.62 - lean, 2.92, z + lean * 2.3), (0.64, 0.46), 0.11, m["rope"])
    for z in (-6.3, -10.8, -16.4):
        add(ring(f"lash{z}", (x, 1.42, z), 0.46, 0.14, m["iron"], axis="x"))
        add(box(f"lash_eye{z}", (x - 0.35, 0.95, z - 0.25), (x + 0.35, 1.18, z + 0.25), m["frame"], 0.05))
    # The tail: a low board across, held by two straps, with a hook ring each.
    tail = box("tail", (-7.2, BED_Y - 0.9, BED_BACK - 1.15), (7.3, 1.0, BED_BACK - 0.55), m["timber"], 0.12)
    grained(tail, (1, 0, 0), 14)
    vary(tail, rng, (0.8, 0.85))
    add(tail)
    for x_ in (-4.9, 4.9):
        add(box(f"tail_strap{x_}", (x_ - 0.5, BED_Y - 1.1, BED_BACK - 1.32), (x_ + 0.5, 1.12, BED_BACK - 1.02), m["frame"], 0.05))
        add(box(f"tail_lap{x_}", (x_ - 0.5, 1.02, BED_BACK - 1.3), (x_ + 0.5, 1.2, BED_BACK - 0.4), m["frame"], 0.04))
        add(ring(f"tail_ring{x_}", (x_, 0.0, BED_BACK - 1.5), 0.5, 0.14, m["iron"], axis="z", segments=12))
        add(bolts(f"tail_bolts{x_}", [((x_, y, BED_BACK - 1.31), (0, 0, -1)) for y in (0.75, -0.9)], m["iron"], 0.2, 0.15))
    # A coil of rope hung on the rear stake.
    for k in range(5):
        add(ring(f"rope{k}", (x - 1.55 - 0.08 * k, 1.35 + rng.uniform(-0.16, 0.16), -19.6 + rng.uniform(-0.14, 0.14)), 0.84 + 0.13 * (k % 3), 0.13, m["rope"],
                 axis=(1, rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)), segments=16, sides=4))
    # One bent plate over the +x rear wheel, on two brackets from the panel.
    z = REAR_Z
    bent = [(0.5, z + 5.2), (3.0, z + 3.0), (3.2, z - 2.6), (0.9, z - 4.9)]
    add(two_faced(grid("guard", [[(7.35, y, k) for y, k in bent], [(BED_X + 2.9, y + 0.15, k) for y, k in bent], [(BED_X + 4.1, y - 0.8, k) for y, k in bent]],
                       m["ochre"], outward=(8, -20, z)), m["iron"], 0.5, 0.1))
    for k in (z + 2.4, z - 2.2):
        add(bar(f"guard_stay{k}", (7.3, 1.6, k), (10.0, 2.65, k), 0.5, 0.35, m["frame"], edge=0.05))
    # A bedroll lashed to the panel's outside.
    soft_roll(add, "roll", [(8.4, 2.3, -7.4), (8.4, 2.3, -5.6), (8.4, 2.3, -3.8)], 1.05, (0.9, 2.8), m["hide"], m["rope"], 0.18)


# --- the cab --------------------------------------------------------------------------------------------------------------------------------

def cab(m, parts):
    add = parts.append
    sx, sy, sz = SEAT
    top = sy + 4.5
    for s in (-1, 1):
        x = s * sx
        add(box(f"seat_base{s}", (x - 2.0, FLOOR_Y, sz - 0.4), (x + 2.0, top - 0.9, sz + 3.2), m["frame"], 0.1))
        add(box(f"seat{s}", (x - 2.6, top - 0.9, sz - 0.7), (x + 2.6, top, sz + 3.7), m["hide"], 0.35))
        back = [(x + dx, y, z) for dx in (-2.5, 2.5)
                for y, z in ((top - 0.2, sz - 1.25), (top - 0.2, sz - 0.42), (top + 6.4, sz - 1.75), (top + 6.4, sz - 0.95))]
        add(hull(f"seat_back{s}", back, m["hide"], 0.3))
    add(bar("dash", (-7.2, 3.3, 9.2), (7.2, 3.3, 9.2), 1.2, 1.6, m["frame"], edge=0.2))
    add(box("gauges", (-6.0, 3.0, 8.35), (-1.6, 4.5, 8.8), m["relief"], 0.12))
    steering_wheel(add, (-sx, sy, sz), 1.7, 0.18, m["frame"], m["frame"], 8.8)
    add(box("column_bearing", (-sx - 0.45, 1.3, 8.55), (-sx + 0.45, 2.8, 9.35), m["frame"], 0.08))
    # The brake's lever between the seats, pedals under the wheel.
    add(pipe("lever", [(-0.5, FLOOR_Y, 5.0), (-0.7, 0.6, 5.7)], 0.17, m["frame"], sides=7))
    add(peg("knob", (-0.7, 0.8, 5.7), 0.34, 0.6, m["hide"]))
    for x in (-4.9, -2.7):
        add(box(f"pedal{x}", (x - 0.55, FLOOR_Y + 0.5, 10.86), (x + 0.55, FLOOR_Y + 2.1, 11.24), m["frame"], 0.05))


# --- the running gear -----------------------------------------------------------------------------------------------------------------------

def leaves(add, name, x, z, seat, eyes, reach, m, count=5):
    """A pack of leaf springs along z at x: lying on seat (a height) in its middle, the longest leaf's ends reaching up to eyes, reach away."""
    t = 0.21
    for i in range(count):
        half = reach * (1 - 0.17 * i)
        base = seat + t * (count - i - 0.5)
        rise = eyes - (seat + t * (count - 0.5))
        path = [(x, base + rise * (k / 6) ** 2 * (half / reach) ** 2, z + half * k / 6) for k in range(-6, 7)]
        add(sweep(f"{name}{i}", path, [(-0.5, -t * 0.46), (0.5, -t * 0.46), (0.5, t * 0.46), (-0.5, t * 0.46)], m["iron"]))
    for dz in (-0.62, 0.62):
        add(box(f"{name}_clamp{dz}", (x - 0.66, seat - 0.95, z + dz - 0.14), (x + 0.66, seat + t * count + 0.18, z + dz + 0.14), m["frame"], 0.05))


def axles(m, drop=0.0):
    """The axles as they stand at rest, the hubs drop lower for the raised suspensions: ahead a beam that dips under its shafts, in its middle the motor's
    cradle, behind a live axle with its gear case, leaf springs between them and the girders."""
    y = HUB_Y - drop
    parts = drive.cradle(m, y) + drive.gear(m, y)
    add = parts.append
    for s in (-1, 1):
        add(sweep(f"beam{s}", [(s * x, h, FRONT_Z) for x, h in ((7.6, y), (6.7, y), (5.95, y - 1.63), (2.3, y - 1.63))],
                  [(-0.5, -0.5), (0.5, -0.5), (0.5, -0.28), (0.26, -0.18), (0.26, 0.18), (0.5, 0.28), (0.5, 0.5), (-0.5, 0.5), (-0.5, 0.28), (-0.26, 0.18),
                                                                 (-0.26, -0.18), (-0.5, -0.28)], m["frame"]))
        if not drop:        # the shafts pass through the girders
            add(revolve(f"girder_bush{s}", (s * GIRDER_X, y, FRONT_Z), (1, 0, 0), [(-0.54, 0.31), (0.54, 0.31)], m["iron"], 10))
        add(peg(f"kingpin{s}", (s * (WHEEL_X - 2.25), y, FRONT_Z), 0.52, 2.3, m["iron"]))
        add(revolve(f"front_drum{s}", (s * (WHEEL_X - 2.1), y, FRONT_Z), (s, 0, 0), [(0, 0.9), (0.2, 1.25), (0.75, 1.25)], m["frame"], 16))
        # Under the shafts.
        leaves(add, f"front_leaf{s}", s * 5.3, FRONT_Z, y - 1.12, -3.75, 5.0, m, 4)
        for z in (FRONT_Z - 5.0, FRONT_Z + 5.0):
            add(box(f"front_hanger{s}{z}", (min(s * 4.3, s * 5.9), -4.3, z - 0.45), (max(s * 4.3, s * 5.9), -3.45, z + 0.45), m["frame"], 0.08))
        # The steering's arm to the track rod, which passes under the girders and the springs; both inside the turned tyre's reach.
        add(bar(f"steer_arm{s}", (s * 7.2, y - 0.5, FRONT_Z), (s * 5.8, y - 1.2, FRONT_Z + 2.1), 0.5, 0.45, m["iron"], edge=0.06))
        add(revolve(f"rear_drum{s}", (s * (WHEEL_X - 2.15), y, REAR_Z), (s, 0, 0), [(0, 1.0), (0.2, 1.4), (0.75, 1.4)], m["frame"], 16))
        leaves(add, f"rear_leaf{s}", s * 5.4, REAR_Z, y + 0.58, -2.0, 4.8, m)
        for z in (REAR_Z - 4.8, REAR_Z + 4.8):
            add(box(f"rear_hanger{s}{z}", (min(s * 4.3, s * 6.0), -2.6, z - 0.45), (max(s * 4.3, s * 6.0), -1.7, z + 0.45), m["frame"], 0.08))
    add(pipe("track_rod", [(-5.9, y - 1.2, FRONT_Z + 2.1), (5.9, y - 1.2, FRONT_Z + 2.1)], 0.22, m["frame"], sides=8))
    add(revolve("axle", (0, y, REAR_Z), (1, 0, 0), [(-7.4, 0.55), (-2.4, 0.62), (-1.2, 0.95), (1.2, 0.95), (2.4, 0.62), (7.4, 0.55)], m["frame"], 14))
    add(revolve("diff", (0, y, REAR_Z), (0, 0, 1), [(-1.55, 0.35), (-1.35, 1.0), (-0.7, 1.5), (0.4, 1.5), (1.0, 1.05), (1.25, 0.4)], m["iron"], 16))
    add(bolts("diff_bolts", [((1.1 * math.cos(a), y + 1.1 * math.sin(a), REAR_Z - 1.25), (0.4 * math.cos(a), 0.4 * math.sin(a), -1))
                             for a in (math.tau * k / 8 for k in range(8))], m["frame"], 0.17, 0.14))
    return parts


# --- output ---------------------------------------------------------------------------------------------------------------------------------

# The HI file: the plain one's name is taken twice in the game's folders, and the copy the game draws is orange all over.
PALE = "BoneLoop_DIF_WHITE_HI.dds"


def materials():
    t = tiled_material
    return {
        "bone": t("Bone", PALE, 24, "BoneLoop_NML.dds", rough=0.9, tint=(0.67, 0.685, 0.69)),
        "grey": t("Grey", PALE, 19, "BoneLoop_NML.dds", rough=0.95, tint=(0.58, 0.59, 0.59)),
        "iron": t("Iron", "BoneLoop_DIF.dds", 14, "BoneLoop_NML.dds", rough=0.95, tint=(0.61, 0.655, 0.685)),
        "frame": t("Frame", "wall02.dds", 14, "wall02_n.dds", rough=1.0, tint=(0.88, 0.79, 0.70)),
        "dark": t("Dark", "MetalHouse_DIF.dds", 16, "MetalHouse_NML.dds", rough=1.0, tint=(0.85, 0.78, 0.70)),
        "plate": t("Plate", "DirtPLates-RUSTY_DIF.dds", 18, "DirtPLates-RUSTY_NML.dds", rough=0.95, tint=(1.0, 0.97, 0.93)),
        "timber": t("Timber", "OldTimber_DIF.dds", 14, "OldTimber_NML.dds", rough=0.95, tint=(0.74, 0.68, 0.61)),
        "hide": t("Hide", "Leatheresque_DIF.dds", 9, "Leatheresque_NML.dds", rough=0.95, tint=(0.40, 0.36, 0.34)),
        "rope": t("Rope", "Tiling_Cloth_diffuse.dds", 3, "Tiling_Cloth_normal.dds", rough=1.0, tint=(0.29, 0.262, 0.245)),
        "relief": t("Relief", "GreeblePanel01_DIF_HI.dds", 9, "GreeblePanel01_NML_HI.dds", rough=0.85),
        "glass": t("Glass", "HarpoonLight_DIF.dds", 3.2, None, rough=0.4, tint=(0.92, 0.82, 0.62)),
        "cable": t("Cable", "rope.png", 0.9, own=True, rough=0.9, tint=(0.13, 0.133, 0.145)),
        "sign": t("Sign", "Scratch_C_82.dds", 5, rough=0.95, tint=(0.475, 0.42, 0.315)),
        "ochre": t("Ochre", PALE, 13, "BoneLoop_NML.dds", rough=1.0, tint=(0.46, 0.42, 0.36)),
    }


def rust(hoops=(), louvres=False):
    """The dirt over everything, darker below, and on the pale shell the rust: round every tear with runs down from it, below the louvres, and
    along the edges of hoops ((where they lie, their half width))."""
    dirt = fk.grime(-7.5, 5.0, dark=0.62, patch=0.2, size=8.0, seed=3.0)
    tree = kdtree.KDTree(max(1, len(TORN)))
    for i, p in enumerate(TORN):
        tree.insert(p, i)
    tree.balance()
    rng = random.Random(4)
    runs = [(TORN[rng.randrange(len(TORN))], rng.uniform(0.25, 0.6), rng.uniform(1.5, 4.5)) for _ in range(44)] if TORN else []
    if louvres:
        runs += [(V(POD.at(z + 0.25, flank(POD, z, 0.7, 1))), 0.3, 1.6) for z in LOUVRES]
    colour, torn = (0.60, 0.42, 0.32), bool(TORN)

    def fn(p, name):
        base = dirt(p)
        if name not in ("Bone", "Grey"):
            return base, base, base
        q = Vector(p)
        k = max(0.0, 1 - tree.find(q)[2] / (0.75 + 0.5 * noise.noise(q * 0.8))) ** 0.7 if torn else 0.0
        for c, r, run in runs:
            down = c.y - q.y
            if 0 < down < run and abs(q.x - c.x) < 2.6:
                k = max(k, 0.85 * (1 - down / run) * max(0.0, 1 - abs(q.z - c.z) / r))
        for cut, half in hoops:
            d = abs(q.z - cut(q.x, q.y)) - half
            if d < 1.0:
                k = max(k, (1 - max(0.0, d)) * min(1.0, max(0.0, 0.35 + 1.5 * noise.noise(Vector((q.x * 0.5, q.y * 0.5, q.z * 0.2 + 5))))))
        return tuple(base * (1 + (c - 1) * min(1.0, k)) for c in colour)
    return fn


def body(m):
    parts, rng = [], random.Random(7)
    head(m, parts, rng)
    frame(m, parts, rng)
    bed(m, parts, rng)
    cab(m, parts)
    return parts


# What it writes: madbeep_deadhead_<name>.mesh.
MESHES = {"body": body, "axles": axles, "axles_lifted": lambda m: axles(m, 1.0),
          "motor_front": drive.front_motor, "motor_rear": drive.rear_motor, "cover_front": drive.front_cover, "cover_rear": drive.rear_cover,
          "held_medium": lambda m: drive.held(m, "medium"), "held_light": lambda m: drive.held(m, "light"),
          "held_second": lambda m: drive.held(m, "light", True), "wedges": drive.wedges,
          "seats": kits.benches, "cargo": kits.racks, "turret": kits.pedestal, "armour_scrap": kits.scrap, "armour_plates": kits.plates}
# Those that are made round the mount their slot draws them from: where it is, and how it is turned.
MOUNTS = {"motor_front": ((0, HUB_Y - drive.DOWN, FRONT_Z), 0), "motor_rear": ((0, HUB_Y - drive.DOWN, MOTOR_Z), 0), "held_medium": (BATTERY, 0),
          "held_light": (BATTERY, 0), "wedges": (BATTERY, 0), "held_second": (SECOND, 90)}


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix, m, made = "MadBeepDeadheadHead", materials(), {}
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else MESHES
    for name in only:
        TORN.clear()
        ob = made[name] = join(name, MESHES[name](m))
        mend_uvs(ob)
        straighten(ob)
        at, turn = MOUNTS.get(name, ((0, 0, 0), 0))
        ob.matrix_world = Matrix.Translation(B(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        bake_vertex_ao(ob, 24 if "--draft" in sys.argv else 48)
        dirt = rust(((neck, 1.05), (brow, 0.8), (collar, 0.65)), True) if name == "body" else rust()
        export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_deadhead_{name}.mesh"), lambda p, mat: dirt(tuple(V(p) + V(at)), mat))
        ob.data.calc_loop_triangles()
        print(f"{name}: {len(ob.data.loop_triangles)} triangles")
        # The body stays, to shade what stands on it.
        ob.hide_render = name != "body"
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_deadhead_head.material"), prefix, [*m.values()], OUT_DIR)
    if PICTURE:
        window(m, made["body"])


def window(m, body_):
    """The picture for the vehicle's window: the body with the stock battery and the wheels, which the game draws from their slots."""
    wheels, r, w, (x, y, z) = [], 4.07, 2.84, BATTERY
    battery = [box("battery", (x - 2.35, y, z - 4.7), (x + 2.35, y + 2.0, z + 4.7), m["dark"], 0.1), box("battery_lid", (x - 2.0, y + 1.9, z - 4.3), (x + 2.0, y + 2.2, z + 4.3), m["dark"], 0.1)]
    battery += [cylinder(f"terminal{s}", (x + s * 1.35, y + 2.5, z + s * 3.05), 0.25, 0.6, m["dark"], axis="y", segments=10, bevel=0) for s in (-1, 1)]
    for z in (FRONT_Z, REAR_Z):
        for s in (-1, 1):
            tyre = [cylinder("tyre", (s * WHEEL_X, HUB_Y, z), r, w, m["dark"], axis="x", segments=28, bevel=0.4)]
            tyre += [box(f"tread{k}", (s * WHEEL_X - w / 2 - 0.05, HUB_Y + r - 0.2, z + k * r - 0.22),
                         (s * WHEEL_X + w / 2 + 0.05, HUB_Y + r + 0.12, z + k * r + 0.22), m["dark"], 0)
                     for k in (-0.55, -0.2, 0.2, 0.55)]
            wheels.append(join(f"wheel{z}{s}", tyre, weighted=False))
    picture([body_, join("picture_battery", battery)], PICTURE, wheels, beneath=[suspension_frame([(z, WHEEL_X - w / 2, HUB_Y) for z in (FRONT_Z, REAR_Z)])])


main()
