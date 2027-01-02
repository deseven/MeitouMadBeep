"""Builds the Halo in Blender (headless) and writes the game meshes: a buggy somebody in this world invented out of one ancient pod. The pod's
domed end, sawn off level, is the nose: it lies in a tray between two rails on the frame, and a dead machine's arm holds it down there, reaching
over the riders' heads from the crown of a great hoop, one of the pod's frames. The hoop stands on the ends of a beam across the backbone, two
stays behind it. A slice of the pod's skin is the passenger's sill, the driver's side is open. Behind the hoop lies the empty bay for an
attachment, then the bulkhead and the engine in the open on two bearers, half of another hoop lying round it as its guard.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/halo/build.py -- <textures dir> <out dir> [--body] [--quick] [--picture <png>]
        [--preview <png>] [--icons <dir>]

--body writes the body and the materials only, --quick leaves out the ambient occlusion. Everything is drawn with blendkit's tiled export: the
game's building textures and their normal maps tiled over the parts, ambient occlusion and grime in the vertex colours. Writes
madbeep_halo_body.mesh, with parts.py the pipes from each engine to the horn (madbeep_halo_exhaust_<id>.mesh; the engines themselves are
build_engines.py's), the attachments' madbeep_halo_seats.mesh, madbeep_halo_cargo.mesh and madbeep_halo_gunmount.mesh and
madbeep_halo_armour_scrap.mesh, and madbeep_halo.material. The lines they all keep to are in form.py.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x left, y up, z forward, origin at the physics box's middle): the box is 20
by 6 by 44. A wheel's mount is its hub pressed right up, at rest the hubs hang 1.1 lower and the ground is at y -8.2.
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import (ARGS, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, preview, reset,  # noqa: E402
                             suspension_frame, tiled_material, tint_for_render, write_tiled_materials)
from parts.engines import enginekit as ek  # noqa: E402
from poses import riders  # noqa: E402
from vehicles.halo import parts as halo_parts  # noqa: E402
from vehicles.halo.form import (FRONT, REAR, DRIVER, PASSENGER, FLOOR_Y, BULKHEAD_Z, BED_Y, BEARER_X, HOOP, HOOP_R, HOOP_FOOT, NOSE_Y, NOSE_R, NOSE_CUT,  # noqa: E402
                                SHOULDER, ELBOW, WRIST, PORT, V, octagon, tee, member, loft, block, link, sheet, along, eased, ring, painted, worn_girder, lens,
                                hoop_axes, hoop_at, nose_at, nose_lip, nose_side, rusted, adder)

rng = random.Random(11)


# --- the buggy ----------------------------------------------------------------------------------------------------------------------------

def build_body(m):
    parts = []
    add = adder(parts, rng)
    for part in (frame, hoop, visor, arm, nose, tray, lamp, front_axle, bumper, floor, flank, strap, seats, controls, bay, tank, engine_bed, rear_axle, guard):
        part(m, add)
    return parts


def frame(m, add):
    """The backbone, a forged beam from the nose to the bulkhead, and three beams across it: the nose's collar stands on the first, the hoop on the
    ends of the second, which stick out past the floor, the bulkhead and the engine's bearers on the third. A sill along each side."""
    add(loft("backbone", [((0, -2.35, 21.0), 1.5, 1.2, 0.3), ((0, -2.5, 15.4), 1.6, 1.3, 0.35), ((0, -3.3, 11.8), 1.7, 1.6, 0.4), ((0, -3.3, BULKHEAD_Z), 1.7, 1.5, 0.4)], m["iron"]))
    for name, y, z, reach, (w, h) in (("nose", -3.0, 12.1, 7.9, (1.2, 1.05)), ("hoop", -3.12, -1.5, 8.7, (2.0, 1.35)), ("bulkhead", -3.05, -14.4, 6.9, (1.2, 1.15))):
        add(loft(f"beam_{name}", [((s * reach, y, z), w * k, h * k, 0.25) for s, k in ((-1, 0.8), (-0.6, 1.0), (0.6, 1.0), (1, 0.8))], m["iron"]))
    for side in (-1, 1):
        add(loft(f"sill{side}", [((side * 7.4, -2.6, 11.9), 0.8, 0.85, 0.2), ((side * 7.7, -2.65, 5.0), 1.0, 1.05, 0.25), ((side * 7.6, -2.65, -2.4), 0.9, 0.95, 0.2)], m["iron"]))


def hoop(m, add):
    """The great hoop: a pod's frame, a T of forged iron, thick at its feet and slim over the riders. It was found broken: a splint over the break and
    one on each side of its web. Each foot sits in a shoe bolted through the floor to the end of the beam below, and a stay leads from each
    shoulder back to the bulkhead's foot."""
    def station(a):
        s = ((a - 90) / (90 - HOOP_FOOT)) ** 2
        out, _, axis = hoop_axes(a)
        return hoop_at(a), axis, out, tee(1.15 + 0.6 * s, 0.42 + 0.12 * s, 0.42 + 0.25 * s, 0.5 + 0.8 * s)

    gap = (47.5, 52.5)
    for i, (a0, a1) in enumerate(((HOOP_FOOT, gap[0]), (gap[1], 180 - HOOP_FOOT))):
        n = round((a1 - a0) / 7)
        add(member(f"hoop{i}", [station(a0 + (a1 - a0) * k / n) for k in range(n + 1)], m["forged"]))
    turn = [36 + 28 * k / 4 for k in range(5)]
    add(member("splint", [(hoop_at(a, HOOP_R + 0.12), hoop_axes(a)[2], hoop_axes(a)[0], octagon(0.92, 0.32, 0.06)) for a in turn], m["steel"]))
    add(fk.bolts("splint_bolts", [(hoop_at(a, HOOP_R + 0.26), tuple(hoop_axes(a)[0])) for a in (39, 44.5, 55.5, 61)], m["iron"], 0.24, 0.2))
    for side in (-1, 1):
        add(member(f"splint{side}", [(hoop_at(a, HOOP_R - 0.74, side * 0.4), hoop_axes(a)[2], hoop_axes(a)[0], octagon(0.3, 0.5, 0.05)) for a in turn], m["steel"]))
    for side in (-1, 1):
        foot = HOOP_FOOT if side > 0 else 180 - HOOP_FOOT
        out, _, axis = hoop_axes(foot + side * 13)
        c = V(hoop_at(foot + side * 13, HOOP_R - 0.72))
        add(fk.bevel(hull(f"shoe{side}", [(side * (6.3 + dx), FLOOR_Y + 0.25, -1.5 + dz) for dx in (-1.5, 1.45) for dz in (-1.15, 1.15)]
                          + [tuple(c + out * (o * 1.08) + axis * (x * 0.98)) for o in (-1, 1) for x in (-1, 1)], m["iron"], 0), 0.17, 1))
        add(block(f"sole{side}", (side * 6.4, FLOOR_Y + 0.12, -1.5), (4.2, 0.4, 3.2), m["iron"], chamfer=0.1))
        add(fk.bolts(f"sole_bolts{side}", [((side * (6.4 + dx), FLOOR_Y + 0.3, -1.5 + dz), (0, 1, 0)) for dx in (-1.75, 1.75) for dz in (-1.2, 1.2)], m["steel"], 0.3, 0.24))
        a = 90 - side * 62
        out, way, axis = hoop_axes(a)
        add(block(f"stay_lug{side}", hoop_at(a, HOOP_R - 0.6, -0.35), (1.45, 1.3, 1.5), m["iron"], (out, way, axis), 0.2))
        add(fk.pipe(f"stay{side}", [hoop_at(a, HOOP_R - 0.7, -0.7), (side * 6.5, -1.5, -14.1)], 0.34, m["steel"], sides=8))
        add(block(f"stay_foot{side}", (side * 6.5, -1.75, -14.1), (1.15, 1.5, 1.5), m["iron"], chamfer=0.2, taper=(0.75, 0.75)))


def visor(m, add):
    """A piece of the pod's skin still riveted to the hoop, over the driver: its front edge along a bent bar on two stringers, torn off at its lower end."""
    r = HOOP_R + 0.3
    us, ahead = along((111, 3.3), (116, 3.6), (122, 3.7), (129, 3.65), (134, 3.6), (136.5, 3.0), (139, 3.35), (141.5, 2.3), (144, 2.0), (147, 0.9))
    _, behind = along((111, -0.75), (118, -0.95), (126, -0.75), (133, -1.05), (139, -0.7), (147, -0.35))
    skin = sheet("visor", lambda a, x: hoop_at(a, r, x), us, lambda a: (behind(a), ahead(a)), 5, m["paint"], 0.0, HOOP)
    fk.crumple(skin, 0.22, 3.5, 2.0)
    fk._solid(skin, 0.36)
    add(fk.lined(skin, m["inner"], m["rust"]))
    add(member("visor_bar", [(hoop_at(a, r - 0.55, 3.05), hoop_axes(a)[2], hoop_axes(a)[0], octagon(0.5, 0.42, 0.08)) for a in (109, 114.5, 120, 125.5, 131, 136.5)], m["iron"]))
    for i, a in enumerate((113.5, 133)):
        add(fk.bar(f"visor_stringer{i}", hoop_at(a, r - 0.62, -0.3), hoop_at(a, r - 0.62, 3.2), 0.6, 0.4, m["iron"], up=tuple(hoop_axes(a)[0]), edge=0.06))
    add(fk.bolts("visor_rivets", [(hoop_at(a, r, x), tuple(hoop_axes(a)[0])) for a, x in ((114, 0), (121, 0), (128, 0), (135, 0), (142, 0), (114, 3.05), (123, 3.05), (132, 3.05))],
                 m["iron"], 0.19, 0.14))


def arm(m, add):
    """The arm over the riders' heads, off some dead machine: a yoke clamped round the hoop's crown, the upper arm between its cheeks, the elbow's
    fork and pin, the forearm, the wrist, and its hand: a palm on the nose's collar and three fingers that hold the dome down."""
    crown = V(hoop_at(90))
    out, _, axis = hoop_axes(90)
    s, e, w = V(SHOULDER), V(ELBOW), V(WRIST)
    clamp = crown - out * 0.45

    def pin(name, at, half, r):
        c = half - 0.3
        add(fk.revolve(name, (at.x - half, at.y, at.z), (1, 0, 0), [(0, r * 0.7), (0.1, r * 1.35), (0.3, r * 1.35), (0.3, r), (half + c, r), (half + c, r * 1.35), (2 * half - 0.1, r * 1.35), (2 * half, r * 0.7)],
                       m["steel"], 10))

    def eye(name, at, half, r, mat):
        add(fk.revolve(name, (at.x - half, at.y, at.z), (1, 0, 0), [(0, r - 0.12), (0.12, r), (2 * half - 0.12, r), (2 * half, r - 0.12)], m[mat], 16))

    def cheeks(name, a, b, ra, rb, inner, outer, mat):
        for side in (-1, 1):
            add(link(f"{name}{side}", *sorted((side * inner, side * outer)), (a.y, a.z), (b.y, b.z), ra, rb, m[mat]))

    add(block("yoke", clamp, (3.0, 1.8, 1.9), m["iron"], ((1, 0, 0), out, axis), 0.3))
    cheeks("yoke_cheek", s, clamp + axis * 0.3, 1.05, 0.85, 0.72, 1.2, "iron")
    pin("shoulder_pin", s, 1.5, 0.42)
    eye("shoulder", s, 0.64, 0.92, "steel")
    d = e - s
    add(loft("upper_arm", [(tuple(s + d * t), w_, h, c) for t, w_, h, c in ((0.05, 1.05, 1.55, 0.25), (0.26, 1.2, 1.5, 0.3), (0.56, 0.95, 1.15, 0.25), (0.74, 1.3, 1.3, 0.3), (0.83, 1.5, 1.25, 0.3))], m["steel"]))
    cheeks("fork", e, s + d * 0.73, 1.08, 0.6, 0.76, 1.2, "iron")
    pin("elbow_pin", e, 1.62, 0.46)
    eye("elbow", e, 0.68, 0.96, "steel")
    d = w - e
    add(loft("forearm", [(tuple(e + d * t), w_, h, c) for t, w_, h, c in ((0.05, 1.15, 1.5, 0.25), (0.3, 1.2, 1.45, 0.3), (0.62, 0.92, 1.1, 0.25), (0.93, 0.95, 1.1, 0.25))], m["steel"], up=(0, 0.77, 0.64)))
    eye("wrist", w, 0.5, 0.72, "steel")
    cheeks("wrist_lug", w, V((0, 6.25, 12.35)), 0.7, 0.75, 0.56, 0.95, "iron")
    pin("wrist_pin", w, 1.15, 0.3)
    # A dead hose from the yoke round the elbow, in two clips.
    add(fk.pipe("hose", [(-0.6, 12.7, -1.2), (-0.62, 12.95, 2.6), (-1.75, 13.3, 5.0), (-1.95, 12.6, 7.6), (-0.7, 10.6, 8.6), (-0.6, 9.4, 9.7)], 0.16, m["hose"], bend=1.4, sides=6))
    for name, t, a, b, size in (("clip0", 0.45, s, e, (1.35, 0.3, 1.7)), ("clip1", 0.45, e, w, (1.4, 0.3, 1.7))):
        way = (b - a).normalized()
        add(block(name, a.lerp(b, t), size, m["iron"], ((1, 0, 0), way, V((1, 0, 0)).cross(way)), 0.08))
    # The hand.
    add(block("palm", (0, 6.12, 12.55), (3.1, 0.8, 2.5), m["iron"], chamfer=0.22, taper=(0.8, 0.85)))
    for i, (a0, a1, z1, w0) in enumerate(((90, 90, 18.9, 1.15), (81, 61, 17.2, 1.0), (99, 119, 17.0, 1.0))):
        z0, n = 13.2, 8
        at = [(z0 + (z1 - z0) * k / n, a0 + (a1 - a0) * (k / n) ** 0.8) for k in range(n + 1)]
        stations = []
        for k, (z, a) in enumerate(at):
            p, up = nose_at(z, a, -0.06)
            before, after = V(nose_at(*at[max(0, k - 1)])[0]), V(nose_at(*at[min(n, k + 1)])[0])
            side = (after - before).cross(up).normalized()
            wide, thick = w0 * (1 - 0.3 * k / n), 0.62 * (1 - 0.4 * k / n)
            c = 0.14
            stations.append((p, side, up, [(-wide / 2, 0), (wide / 2, 0), (wide / 2, thick - c), (wide / 2 - c, thick), (-wide / 2 + c, thick), (-wide / 2, thick - c)]))
        add(member(f"finger{i}", stations, m["iron"]))
        p, side, up, _ = stations[3]
        add(fk.revolve(f"knuckle{i}", tuple(V(p) + up * 0.22 - side * (0.5 * w0 + 0.05)), tuple(side), [(0, 0.3), (0.08, 0.44), (w0 + 0.02, 0.44), (w0 + 0.1, 0.3)], m["iron"], 10))


def nose(m, add):
    """The nose: the pod's domed end sawn off level. The hole it was found with on the right, its edge beaten back, is the locker: a roll of hide lies
    in it under two straps, one of the pod's own hoops shows behind that. One of the pod's rings round it, the collar at its back, which stands on the
    frame's first beam, and the firewall inside that."""
    # The hole's edge (z, angle), and how far the metal is bent out along it.
    _, edge = along((13.1, 164), (13.3, 154), (13.55, 149.5), (13.8, 143), (14.15, 140.5), (14.5, 135.5), (14.9, 134), (15.3, 130), (15.8, 129.3), (16.3, 126.8), (16.8, 128.2),
                    (17.2, 127.5), (17.55, 131), (17.8, 132.5), (18.05, 138), (18.3, 141), (18.5, 148), (18.75, 152), (19.0, 159.5))
    _, curl = along((13.1, 0.0), (13.8, 0.18), (14.9, 0.32), (16.3, 0.42), (17.2, 0.3), (17.9, 0.6), (18.4, 0.35), (19.0, 0.0))
    half, rows = 14, []
    for z in (11.75, 12.5, 12.95, 13.1, 13.3, 13.55, 13.8, 14.15, 14.5, 14.9, 15.3, 15.8, 16.3, 16.8, 17.2, 17.55, 17.8, 18.05, 18.3, 18.5, 18.75, 19.0, 19.4, 19.8, 20.2, 20.6, 20.95, 21.2, 21.4):
        lip = nose_lip(z)
        torn = 13.1 <= z <= 19.0
        end = min(180 - lip, edge(z)) if torn else 180 - lip
        row = [nose_at(z, lip + (90 - lip) * k / half)[0] for k in range(half)]
        for k in range(half + 1):
            t = 1 - (1 - k / half) ** 1.5
            row.append(nose_at(z, 90 + (end - 90) * t, curl(z) * max(0.0, (t - 0.72) / 0.28) ** 2 if torn else 0.0)[0])
        rows.append(row)
    dome = fk.grid("dome", rows, m["paint"], outward=(0, NOSE_Y, 15.0))
    fk.crumple(dome, 0.14, 4.0, 3.0)
    p, n = nose_at(17.6, 38)
    fk.dent(dome, p, 2.4, 0.4, tuple(-n))
    fk._solid(dome, 0.32, even=False)
    fk.lined(dome, m["inner"], m["rust"])
    fk.cut(dome, cylinder("port_cutter", (PORT[0], PORT[1], PORT[2] - 1.5), 1.6, 7, m["paint"], axis="z", segments=20, bevel=0))
    add(dome)

    def rib(name, z, a0, a1, section, mat, lift=0.0):
        n = max(2, round(abs(a1 - a0) / 8))
        stations = []
        for k in range(n + 1):
            p, up = nose_at(z, a0 + (a1 - a0) * k / n, lift)
            stations.append((p, V((0, 0, 1)), up, section))
        return member(name, stations, m[mat])

    ridge = [(-0.35, -0.2), (0.35, -0.2), (0.35, 0.12), (0.22, 0.24), (-0.22, 0.24), (-0.35, 0.12)]
    add(rib("ring_left", 18.0, nose_lip(18.0) + 1, 84, ridge, "paint"), rib("ring_right", 18.0, 96, 131, ridge, "paint"))
    # In the locker.
    add(rib("nose_hoop", 14.0, 104, 178 - nose_lip(14.0), octagon(0.6, 0.6, 0.12), "iron", -0.8))
    at, way = V((-4.45, 1.15, 14.5)), V((0.26, 0.0, 1.0)).normalized()
    add(fk.revolve("bundle", tuple(at), tuple(way), [(0.15, 0.4), (0.0, 0.85), (0.15, 1.2), (0.9, 1.32), (1.7, 1.2), (2.6, 1.32), (3.5, 1.24), (3.8, 0.8), (3.7, 0.4)], m["hide"], 12))
    for i, (z, a) in enumerate(((15.1, 122), (17.1, 119))):
        x = -nose_side(z)
        c = at + way * ((z - at.z) / way.z)
        path = [nose_at(z, a, 0.05)[0], nose_at(z, edge(z) - 0.5, curl(z) + 0.1)[0], tuple(c + V((-0.98, 1.05, 0))), tuple(c + V((-1.42, 0.2, 0))), (x - 0.52, 0.6, z)]
        add(fk.sweep(f"locker_strap{i}", eased(path, 3) + [(x - 0.55, 0.38, z), (x - 0.52, 0.08, z)], [(-0.36, -0.06), (0.36, -0.06), (0.36, 0.06), (-0.36, 0.06)], m["hide_dark"], up=(-0.7, 0.7, 0)))
        p, n = nose_at(z, a, 0.06)
        add(block(f"locker_buckle{i}", p, (1.0, 0.24, 0.8), m["steel"], ((0, 0, 1), n, V((0, 0, 1)).cross(n)), 0.07))
    # The collar and its feet.
    path = [(NOSE_R * math.cos(a), NOSE_Y + NOSE_R * math.sin(a), 12.1) for a in (math.radians(-3 + 186 * k / 24) for k in range(25))]
    add(fk.sweep("collar", path, [(-0.45, -0.5), (0.38, -0.5), (0.52, -0.36), (0.52, 0.36), (0.38, 0.5), (-0.45, 0.5)], m["iron"], up=(0, 0, 1)))
    add(fk.bolts("collar_bolts", [((7.55 * math.cos(math.radians(a)), NOSE_Y + 7.55 * math.sin(math.radians(a)), 12.6), (0, 0, 1)) for a in (17, 37, 57, 123, 143, 163)], m["steel"], 0.25, 0.18))
    for side in (-1, 1):
        add(block(f"collar_foot{side}", (side * 7.1, -1.95, 11.95), (1.45, 1.35, 1.3), m["iron"], chamfer=0.2, taper=(0.85, 0.9)))
    wall = [(-6.7, FLOOR_Y - 0.1), (6.7, FLOOR_Y - 0.1)] + [(6.75 * math.cos(a), NOSE_Y + 6.75 * math.sin(a)) for a in (math.radians(180 * k / 14) for k in range(15))]
    add(fk.prism("firewall", (0, 0, 12.35), (0, 0, 1), wall, 0.18, m["deck"]))


def tray(m, add):
    """What the nose lies in: a rail along each side of its sawn edge, outside it and under it, from the collar to the port, a plate between them, and two
    saddles from there down to the backbone; three clips a side over the rail."""
    zs = [12.5, 13.5, 14.5, 15.5, 16.5, 17.5, 18.4, 19.2, 19.9, 20.4, 20.8, 21.05]
    # Its lower outer corner is cut back: the turned wheels come close there.
    section = [(-0.45, -0.15), (-0.05, -0.62), (0.5, -0.62), (0.5, -0.08), (-0.1, -0.08), (-0.1, 0.42), (-0.22, 0.54), (-0.45, 0.54)]
    for side in (-1, 1):
        profile = section if side > 0 else [(-x, y) for x, y in reversed(section)]
        add(fk.sweep(f"tray_rail{side}", [(side * nose_side(z), NOSE_CUT, z) for z in zs], profile, m["iron"]))
        for i, z in enumerate((14.0, 16.6, 19.0)):
            if side < 0 and i < 2:
                continue    # the locker
            a = [nose_lip(z) + d for d in (12, 8, 5.5)]
            x = nose_side(z)
            path = [nose_at(z, b if side > 0 else 180 - b, 0.07)[0] for b in a] + [(side * (x + dx), y, z) for dx, y in ((0.2, 0.87), (0.44, 0.87), (0.53, 0.76), (0.53, 0.2))]
            add(fk.sweep(f"clip{side}{i}", path, [(-0.07, -0.45), (0.07, -0.45), (0.07, 0.45), (-0.07, 0.45)], m["steel"], up=(0, 0, 1)))
            add(fk.bolts(f"clip_bolt{side}{i}", [((side * (x + 0.6), 0.42, z), (side, 0, 0))], m["iron"], 0.24, 0.16))
    edge = [(nose_side(z) - 0.1, z) for z in zs]
    add(fk.prism("tray", (0, NOSE_CUT - 0.42, 0), (0, 1, 0), [(-x, z) for x, z in edge] + [(x, z) for x, z in reversed(edge)], 0.14, m["deck"]))
    for i, (z, y, top) in enumerate(((14.3, -2.2, 3.6), (19.9, -1.9, 2.9))):
        add(fk.bevel(hull(f"saddle{i}", [(x, y, z + dz) for x in (-0.95, 0.95) for dz in (-0.6, 0.6)] + [(x * top, NOSE_CUT - 0.5, z + dz) for x in (-1, 1) for dz in (-0.5, 0.5)]
                          + [(x * top, NOSE_CUT - 0.85, z + dz) for x in (-1, 1) for dz in (-0.5, 0.5)], m["iron"], 0), 0.12, 1))


def lamp(m, add):
    """The one lamp, in the pod's own port at its tip: a thick lip with a hood over it, two flat bars across the glass, a foot down to the backbone."""
    x, y, z = PORT
    add(ring("port", (x, y, z - 4.2), (0, 0, 1), 1.4, 1.8, 3.4, m["paint"], 20))
    add(fk.revolve("port_lip", (x, y, z - 1.0), (0, 0, 1), [(0, 1.3), (0, 1.95), (0.15, 2.1), (0.75, 2.1), (0.9, 1.98), (0.9, 1.5), (0.45, 1.36), (0, 1.3)], m["iron"], 20, caps=False))
    add(fk.revolve("port_hood", (x, y, z - 0.35), (0, 0, 1), [(0, 2.1), (0.9, 2.2), (1.25, 2.24)], m["iron"], 30, 0.22, 18, 162))
    add(lens("lamp", (x, y, z - 0.65), 1.42, 0.4, m["lamp"]))
    for i, dy in enumerate((-0.52, 0.52)):
        add(fk.bar(f"lamp_bar{i}", (x - 1.75, y + dy, z - 0.05), (x + 1.75, y + dy, z - 0.05), 0.14, 0.26, m["iron"], up=(0, 1, 0), edge=0))
    add(block("port_foot", (x, -1.1, z - 0.55), (2.0, 1.7, 1.1), m["iron"], chamfer=0.2, taper=(0.75, 0.9)))


def front_axle(m, add):
    """The front axle: a forged beam between two kingpins under a pack of leaves across the backbone, two arms back to the backbone and the rod that
    turns both wheels together. Nothing of it is further out than the wheels need to turn."""
    x, z, hub = FRONT[0], FRONT[1], FRONT[2]
    add(loft("axle", [((-6.9, hub + 0.05, z), 0.8, 1.1, 0.2), ((-5.6, hub + 0.05, z), 1.0, 1.05, 0.25), ((-2.0, hub + 0.3, z), 1.15, 1.35, 0.3), ((2.0, hub + 0.3, z), 1.15, 1.35, 0.3),
                      ((5.6, hub + 0.05, z), 1.0, 1.05, 0.25), ((6.9, hub + 0.05, z), 0.8, 1.1, 0.2)], m["iron"]))
    for i in range(4):
        half = 5.3 - 1.15 * i
        path = [(half * t, -1.55 - 0.19 * i - 1.75 * (half * t / 5.3) ** 2, z) for t in (-1, -0.72, -0.45, -0.2, 0.2, 0.45, 0.72, 1)]
        add(fk.sweep(f"leaf{i}", path, [(-0.62, -0.08), (0.62, -0.08), (0.62, 0.08), (-0.62, 0.08)], m["steel"]))
    add(block("leaf_clamp", (0, -1.55, z), (1.9, 0.75, 1.7), m["iron"], chamfer=0.12))
    for side in (-1, 1):
        add(block(f"shackle{side}", (side * 5.2, -3.45, z), (0.5, 1.1, 1.5), m["steel"], chamfer=0.1))
        add(fk.revolve(f"kingpin{side}", (side * 6.85, hub - 1.0, z), (0, 1, 0), [(0, 0.4), (0.12, 0.55), (2.0, 0.55), (2.12, 0.4)], m["steel"], 10))
        add(fk.revolve(f"front_hub{side}", (side * 6.9, hub, z), (side, 0, 0), [(0, 0.5), (0.5, 0.62), (1.5, 0.62), (1.6, 0.4)], m["iron"], 10))
        add(fk.bar(f"radius_arm{side}", (side * 4.4, hub, z - 0.3), (side * 0.8, -3.9, 11.0), 0.55, 0.65, m["iron"], edge=0.1))
        add(block(f"steering_arm{side}", (side * 6.0, hub - 0.3, z - 0.95), (1.4, 0.4, 0.5), m["steel"], ((side * 0.62, 0, 0.78), (0, 1, 0), (-0.78, 0, side * 0.62)), 0.08))
    add(fk.pipe("tie_rod", [(-5.5, hub - 0.3, z - 1.55), (5.5, hub - 0.3, z - 1.55)], 0.2, m["steel"], sides=6))


def bumper(m, add):
    """A girder across the backbone's head below the lamp, short enough to clear the turned wheels, its right end bent up by whatever it met; the ochre it
    once had is worn off its edges."""
    add(worn_girder("bumper", [(-6.4, 1.0, 20.5), (-5.5, -0.75, 21.5), (-4.1, -1.65, 22.1), (0.5, -1.9, 22.3), (5.3, -1.85, 22.0)], (1.65, 1.1, 0.34), m["ochre"], m["rust"], (0.0, 0.12, 1.0), 4))
    add(loft("bumper_beam", [((-3.9, -2.15, 20.7), 0.8, 0.8, 0.2), ((0, -2.2, 20.7), 1.1, 1.1, 0.25), ((3.9, -2.15, 20.7), 0.8, 0.8, 0.2)], m["iron"]))
    for side in (-1, 1):
        add(block(f"bumper_link{side}", (side * 3.1, -2.05, 21.3), (0.9, 0.9, 1.6), m["iron"], chamfer=0.15))


def floor(m, add):
    """The floor, two plates off an ancient gate: the front one with cut corners and a slot over the backbone for the lever, the bay's with ribs across it
    that keep a load from sliding, a rail along each side and a ring in each corner to lash it to."""
    front = fk.prism("floor_front", (0, FLOOR_Y - 0.27, 0), (0, 1, 0), [(-x, z) for x, z in ((6.4, 11.6), (7.2, 10.4), (7.2, -0.1), (-7.2, -0.1), (-7.2, 10.4), (-6.4, 11.6))], 0.27, m["deck"])
    fk.cut(front, fk.prism("slot", (0, FLOOR_Y, 5.6), (0, 1, 0), fk.slit(1.5, 6.4, 0.9), 2))
    back = fk.prism("floor_back", (0, FLOOR_Y - 0.3, 0), (0, 1, 0), [(-x, z) for x, z in ((7.2, -0.3), (7.2, BULKHEAD_Z + 0.2), (-7.2, BULKHEAD_Z + 0.2), (-7.2, -0.3))], 0.27, m["deck"])
    add(front, back)
    for i, z in enumerate((-4.4, -7.0, -9.6, -12.2)):
        add(box(f"floor_rib{i}", (-6.5, FLOOR_Y - 0.2, z - 0.32), (6.5, FLOOR_Y + 0.12, z + 0.32), m["iron"], 0.07))
    for side in (-1, 1):
        add(loft(f"bay_rail{side}", [((side * 7.15, -1.95, -3.1), 0.6, 0.9, 0.12), ((side * 7.15, -1.95, BULKHEAD_Z + 0.4), 0.6, 0.9, 0.12)], m["iron"]))
        for i, z in enumerate((-3.6, -13.0)):
            at = V((side * 6.2, FLOOR_Y + 0.12, z))
            add(fk.sweep(f"lash_ring{side}{i}", [tuple(at + V((0.5 * math.cos(t), 0.16 + 0.12 * math.cos(t), 0.5 * math.sin(t)))) for t in (math.tau * k / 10 for k in range(10))],
                         octagon(0.2, 0.2, 0.06), m["steel"], closed=True))
            add(block(f"lash_eye{side}{i}", at + V((side * 0.55, 0.08, 0)), (0.5, 0.4, 0.55), m["iron"], chamfer=0.08))


def flank(m, add):
    """The passenger's side: a slice of the pod's skin standing on the sill, cut down to it where one climbs in, a roll of hide over that edge and a step
    below; behind the seat it rises to the hoop. Two of the pod's ribs on it, three of its slots."""
    r, y0 = 8.1, 0.3

    def at(z, a, lift=0.0):
        k = r + lift - 0.022 * max(0.0, z)
        return k * math.cos(math.radians(a)), y0 + k * math.sin(math.radians(a)), z

    us, top = along((0.4, 27.5), (0.8, 28.5), (1.6, 28.5), (2.4, 27.5), (3.1, 24), (3.8, 17.5), (4.5, 10), (5.1, 5), (5.7, 2), (6.4, 0.5), (7.6, 0), (8.8, 0), (10.0, 0.8), (10.8, 3), (11.4, 6))
    skin = sheet("flank", at, us, lambda z: (-18.5, top(z)), 7, m["paint"], 0.0, (0, y0, 5.0))
    fk.crumple(skin, 0.1, 3.5, 9.0)
    fk._solid(skin, 0.5)
    fk.lined(skin, m["inner"], m["rust"])
    n = V((math.cos(math.radians(-8)), math.sin(math.radians(-8)), 0))
    fk.cut(skin, *(fk.prism(f"slot{k}", at(z, -8.5), tuple(n), fk.slit(0.55, 1.35, 0.7, 2), 1.5) for k, z in enumerate((7.5, 8.6, 9.7))))
    add(skin)
    for i, (z, a1) in enumerate(((1.7, 27), (5.6, 1.5))):
        n = max(3, round((a1 + 19) / 8))
        path = [at(z, -19 + (a1 + 19) * k / n) for k in range(n + 1)]
        add(fk.sweep(f"flank_rib{i}", path, [(-0.4, -0.36), (0.3, -0.36), (0.42, -0.24), (0.42, 0.24), (0.3, 0.36), (-0.4, 0.36)], m["iron"], up=(0, 0, 1)))
        add(fk.bolts(f"flank_bolts{i}", [(at(z, a, 0.42), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0)) for a in ((-12, 2, 18) if i == 0 else (-12, -3))], m["steel"], 0.2, 0.14))
    roll = [at(z, top(z), -0.25) for z in (4.5, 5.2, 6.0, 7.0, 8.0, 9.0, 10.0, 10.8)]
    add(fk.pipe("sill_roll", roll, 0.46, m["hide"], bend=0.4, sides=8, steps=2))
    for i, z in enumerate((5.0, 7.05, 9.1, 10.5)):
        x, y, _ = at(z, top(z), -0.25)
        add(fk.revolve(f"sill_tie{i}", (x, y, z - 0.09), (0, 0, 1), [(0, 0.45), (0, 0.55), (0.18, 0.55), (0.18, 0.45)], m["cord"], 8, caps=False))
    # A step under each side, hung from the sill on two irons.
    for side, z in ((1, 8.1), (-1, 6.2)):
        for dz in (-1.1, 1.1):
            add(fk.sweep(f"step_iron{side}{dz}", [(side * 7.9, -2.7, z + dz), (side * 8.05, -4.2, z + dz), (side * 8.35, -4.75, z + dz), (side * 9.5, -4.8, z + dz)],
                         [(-0.24, -0.09), (0.24, -0.09), (0.24, 0.09), (-0.24, 0.09)], m["iron"], up=(side, 0.02, 0)))
        add(block(f"step{side}", (side * 8.95, -4.62, z), (1.35, 0.22, 3.0), m["steel"], chamfer=0.07))


def strap(m, add):
    """The driver's open side has a strap of hide hooked across it, from the hoop to the nose's collar."""
    a, b = V(hoop_at(184, HOOP_R - 0.75, 0.75)), V((-7.75, 0.9, 12.0))
    path = [a.lerp(b, t) - V((0, 1.9 * 4 * t * (1 - t), 0)) for t in (k / 9 for k in range(10))]
    add(fk.sweep("strap_hide", [tuple(p) for p in path], [(-0.09, -0.5), (0.09, -0.42), (0.09, 0.46), (-0.09, 0.5)], m["hide_dark"], up=(0, 1, 0)))
    for i, p in enumerate((a, b)):
        add(block(f"strap_hook{i}", p, (0.6, 1.3, 0.9), m["iron"], chamfer=0.12))


def hide_seat(m, add):
    """The driver's seat: hide laced over a bent pipe frame."""
    x, _, _ = DRIVER
    line = [(0.55, 6.9), (0.85, 6.55), (0.62, 5.7), (0.05, 4.3), (-0.08, 3.2), (0.35, 2.15), (1.3, 1.72), (2.8, 1.55), (4.6, 1.5), (6.4, 1.3), (7.5, 0.95), (7.7, 0.55)]
    rows = []
    for y, z in line:
        row = []
        for k in range(9):
            t = -1 + k / 4
            lift = 0.55 * abs(t) ** 2.4
            back = min(1.0, max(0.0, (y - 0.4) / 1.6))
            row.append((x + 2.45 * t, y + lift * (1 - back), z + lift * back))
        rows.append(row)
    add(fk.grid("driver_hide", rows, m["hide"], 0.28, outward=(x, 8.0, 12.0)))
    for side in (-1, 1):
        s = x + side * 2.6
        add(fk.pipe(f"driver_frame{side}", [(s, FLOOR_Y, 6.6), (s, 0.9, 6.7), (s, 0.45, 2.3), (s, 7.9, 0.9)], 0.24, m["steel"], bend=0.9, sides=6, steps=3))
        add(fk.pipe(f"driver_leg{side}", [(s, FLOOR_Y, 0.6), (s, 2.6, 1.75)], 0.22, m["steel"], sides=6))
    # Laced to the frame up its back and along the seat.
    r = random.Random(3)
    for side in (-1, 1):
        s = x + side * 2.6
        for k in range(6):
            y = 1.6 + 1.05 * k
            z = 2.3 - 1.4 * (y - 0.45) / 7.45
            tilt = r.uniform(-0.3, 0.3)
            add(block(f"lace{side}{k}", (s - side * 0.14, y, z), (0.84, 0.26, 0.6), m["cord"], ((1, tilt, 0), (-tilt, 1, 0), (0, 0, 1)), 0.05))
        for k in range(3):
            z = 3.2 + 1.1 * k
            add(block(f"lace_low{side}{k}", (s - side * 0.12, 0.42, z), (0.8, 0.6, 0.26), m["cord"], chamfer=0.05))
    add(fk.pipe("driver_top", [(x - 2.6, 7.75, 0.75), (x + 2.6, 7.75, 0.75)], 0.26, m["steel"], sides=6))


def tub_seat(m, add):
    """The passenger's seat: a drum cut down to an armchair, with a hide cushion and a pelt over its back."""
    x, _, _ = PASSENGER
    cz, r = 4.5, 2.95
    rows = []
    for j in range(5):
        row = []
        for k in range(17):
            a = math.radians(-32 + 244 * k / 16)
            # High at the back, low where the arms go.
            back = max(0.0, math.sin(a))
            top = 1.0 + 4.9 * back ** 1.6
            row.append((x + r * 0.96 * math.cos(a), FLOOR_Y + 0.05 + (top - FLOOR_Y) * j / 4, cz - (r + 0.12 * j / 4) * math.sin(a)))
        rows.append(row)
    add(fk.lined(fk.grid("tub", rows, m["tub"], 0.35, outward=(x, 1.0, cz)), m["tub"], m["steel"]))
    add(box("tub_cushion", (x - 2.2, -1.95, 2.0), (x + 2.2, -0.02, 6.4), m["hide_dark"], 0.35))
    pelt = []
    for _, y, z in eased([(0, 0.6, 2.05), (0, 2.6, 1.8), (0, 4.8, 1.7), (0, 6.1, 1.4), (0, 6.35, 1.0), (0, 6.0, 0.62), (0, 4.2, 0.62)], 2):
        pelt.append([(x - 1.75 + 3.5 * k / 6 + 0.12 * math.sin(3 * k + y), y + 0.18 * math.sin(2.2 * k), z + 0.05 * math.cos(2 * k)) for k in range(7)])
    add(fk.grid("tub_pelt", pelt, m["hide"], 0.22, outward=(x, 9.0, 8.0)))


def seats(m, add):
    hide_seat(m, add)
    tub_seat(m, add)


def controls(m, add):
    """The driver's valve wheel on its column into the nose, one lever through the floor's slot, two plate pedals, a gauge box on the firewall."""
    hub, normal, up = riders.wheel(DRIVER, 1.7)
    h, n, u = V(hub), V(normal), V(up)
    side = V((1, 0, 0))
    rim = []
    for k in range(20):
        a = math.tau * k / 20
        r = 1.7 + (0.1 if k % 4 == 0 else -0.03)
        rim.append(tuple(h + side * (r * math.cos(a)) + u * (r * math.sin(a))))
    add(fk.sweep("valve_wheel", rim, octagon(0.46, 0.46, 0.13), m["steel"], closed=True, up=tuple(n)))
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        add(fk.bar(f"valve_spoke{k}", tuple(h - n * 0.12), tuple(h + side * (1.6 * math.cos(a)) + u * (1.6 * math.sin(a))), 0.42, 0.2, m["steel"], up=tuple(n), edge=0))
    add(fk.revolve("valve_hub", tuple(h - n * 0.35), tuple(n), [(0, 0.45), (0.55, 0.45), (0.7, 0.3)], m["iron"], 8))
    reach = (12.4 - h.z) / -n.z
    add(fk.pipe("column", [tuple(h - n * 0.2), tuple(h - n * reach)], 0.3, m["iron"], sides=8))
    add(fk.pipe("lever", [(0, -2.6, 6.2), (0.05, -0.6, 6.6), (0.25, 1.9, 7.9)], 0.17, m["steel"], bend=1.0, sides=6))
    add(fk.revolve("lever_knob", (0.25, 1.75, 7.82), (0.08, 0.88, 0.46), [(0, 0.2), (0.2, 0.42), (0.6, 0.42), (0.8, 0.2)], m["timber"], 8))
    add(block("lever_boot", (0, -2.0, 6.2), (1.3, 0.7, 1.5), m["iron"], chamfer=0.2, taper=(0.6, 0.6)))
    for i, x in enumerate((-4.4, -2.3)):
        add(block(f"pedal{i}", (x, -1.05, 11.35), (1.3, 1.8, 0.28), m["steel"], ((1, 0, 0), (0, 0.8, 0.6), (0, -0.6, 0.8)), 0.08))
        add(fk.bar(f"pedal_arm{i}", (x, -1.1, 11.45), (x, -1.9, 12.3), 0.3, 0.3, m["iron"], edge=0))
    add(block("gauges", (-3.3, 3.0, 11.9), (4.0, 1.7, 0.9), m["iron"], chamfer=0.2))


def bay(m, add):
    """The bulkhead between the bay and the engine, a low arch of the same grey plate as the passenger's drum with a bent angle along its top and two
    stiffeners, and a bedroll tied to the bay's left rail."""
    half, low, top = 7.0, 0.55, 2.75
    r = (half * half + (top - low) ** 2) / (2 * (top - low))
    arch = [(x, top - r + math.sqrt(r * r - x * x)) for x in (half - 2 * half * k / 12 for k in range(13))]
    add(fk.prism("bulkhead", (0, 0, BULKHEAD_Z), (0, 0, 1), [(-half, -2.62), (half, -2.62)] + arch, 0.24, m["tub"]))
    add(fk.sweep("bulkhead_rim", [(x, y, BULKHEAD_Z) for x, y in arch], [(-0.42, -0.22), (0.42, -0.22), (0.42, 0.2), (-0.42, 0.2)], m["iron"], up=(0, 1, 0), edge=0.08))
    for x in (-3.9, 3.9):
        add(box(f"stiffener{x}", (x - 0.3, -2.4, BULKHEAD_Z - 0.6), (x + 0.3, 1.75, BULKHEAD_Z - 0.1), m["iron"], 0.08))
    x, y, z = 8.15, -1.15, -10.4
    add(fk.revolve("roll", (x, y, z), (0, 0, 1), [(0.25, 0.3), (0.0, 0.7), (0.1, 0.98), (0.8, 1.04), (2.2, 0.96), (3.6, 1.05), (5.0, 0.98), (5.7, 1.0), (5.9, 0.68), (5.6, 0.3)], m["tarp"], 12))
    for i, t in enumerate((1.3, 4.5)):
        add(ring(f"roll_rope{i}", (x, y, z + t), (0, 0, 1), 0.9, 1.13, 0.26, m["cord"], 12, 0.05))
        add(block(f"roll_hook{i}", (7.55, y + 0.15, z + t + 0.13), (0.9, 0.35, 0.42), m["iron"], chamfer=0.06))


def tank(m, add):
    """The fuel tank: a sealed drum on two brackets off the frame beside the bay, strapped down, a filler on top and a line round the bulkhead's end; its
    ochre gone at the ends' edges and where the straps chafe."""
    x, y, z0, r = -9.2, 0.1, -10.5, 1.8
    profile = [(0, 0.7), (0.1, 1.1), (0.55, 1.6), (1.15, r), (6.2, r), (6.8, 1.6), (7.25, 1.1), (7.35, 0.7)]

    def radius(t):
        return next(r0 + (r1 - r0) * (t - t0) / (t1 - t0) for (t0, r0), (t1, r1) in zip(profile, profile[1:]) if t <= t1)

    # Lines round it: (along it, how far the paint has chipped back from there, whether it is gone from here to the next line).
    chips, n = random.Random(8), 24
    lines = [(0, 0, 0), (0.1, 0, 1), (0.12, 0.3, 0), (0.55, 0, 0), (1.15, 0, 0), (1.88, -0.26, 1), (2.52, 0.3, 0), (5.38, -0.3, 1), (6.0, 0.18, 0), (6.2, 0, 0), (6.8, 0, 0), (7.23, -0.28, 1),
             (7.25, 0, 0), (7.35, 0, 0)]
    rings = []
    for t, chip, _ in lines:
        rough = [chips.uniform(-0.5, 1.0) for _ in range(n)]
        spots = [(t + chip * min(1.0, max(0.0, 0.5 * (rough[k - 1] + rough[k]) * 1.5)), math.tau * k / n) for k in range(n)]
        rings.append([(x + radius(t_) * math.cos(a), y + radius(t_) * math.sin(a), z0 + t_) for t_, a in spots])
    add(painted("tank", rings, lambda i, k: lines[i][2], m["ochre"], m["rust"]))
    for i, z in enumerate((z0 + 1.9, z0 + 5.4)):
        add(fk.revolve(f"tank_strap{i}", (x, y, z), (0, 0, 1), [(0, r - 0.1), (0, r + 0.13), (0.55, r + 0.13), (0.55, r - 0.1)], m["iron"], 18, caps=False))
        add(loft(f"tank_bracket{i}", [((-6.6, -2.35, z + 0.28), 0.9, 0.9, 0.15), ((x, -2.05, z + 0.28), 0.8, 0.7, 0.15), ((x - 1.5, -1.95, z + 0.28), 0.7, 0.5, 0.12)], m["iron"]))
        add(block(f"tank_stop{i}", (x - 1.35, -1.45, z + 0.28), (0.4, 1.0, 0.7), m["iron"], ((0.8, 0.6, 0), (-0.6, 0.8, 0), (0, 0, 1)), 0.08))
    add(fk.revolve("filler", (x + 0.35, y + 1.65, z0 + 4.1), (0.2, 1, 0), [(0, 0.5), (0.35, 0.5), (0.38, 0.68), (0.72, 0.68), (0.82, 0.5)], m["steel"], 10))
    add(fk.pipe("fuel_line", [(x + 0.2, y - 0.6, z0 + 0.1), (x + 0.4, y - 0.7, z0 - 0.7), (-7.4, 0.4, -13.2), (-7.35, 0.7, -15.1), (-4.6, 0.75, -15.15), (-2.4, 0.3, -15.2)], 0.11, m["hose"], bend=0.7, sides=6))
    add(fk.revolve("fuel_filter", (-2.3, -0.35, -15.2), (0, 1, 0), [(0, 0.2), (0.1, 0.32), (0.55, 0.32), (0.6, 0.24), (0.85, 0.24)], m["steel"], 8))


def engine_bed(m, add):
    """What any engine stands on: two bearers from the bulkhead's beam back to a half of another of the pod's hoops, which lies round the engine as its
    guard and carries the springs. Between the bearers the gearbox and, under it, the axle's casing."""
    y, z1, a, b = -2.2, -17.4, 6.3, 5.75
    path = [((a, y, -14.2), (1, 0, 0)), ((a, y, -15.8), (1, 0, 0))]
    for k in range(13):
        c, s = math.cos(math.pi * k / 12), math.sin(math.pi * k / 12)
        path.append(((a * c, y, z1 - b * s), tuple(V((c / a, 0, -s / b)).normalized())))
    path += [((-a, y, -15.8), (-1, 0, 0)), ((-a, y, -14.2), (-1, 0, 0))]
    add(member("guard_rail", [(p, (0, 1, 0), out, tee(1.15, 0.4, 0.42, 0.55)) for p, out in path], m["forged"]))
    for side in (-1, 1):
        add(loft(f"bearer{side}", [((side * BEARER_X, BED_Y - 0.55, -14.3), 0.95, 1.1, 0.14), ((side * BEARER_X, BED_Y - 0.55, z1 - b + 0.7), 0.95, 1.1, 0.14)], m["iron"]))
        add(block(f"bearer_end{side}", (side * BEARER_X, y - 0.05, z1 - b + 0.75), (1.5, 0.75, 1.0), m["steel"], chamfer=0.1))
        add(fk.bolts(f"bearer_bolts{side}", [((side * BEARER_X, BED_Y, z), (0, 1, 0)) for z in (-15.0, -21.7)], m["steel"], 0.26, 0.2))
    add(loft("bed_tie", [((-5.5, y, -20.2), 0.8, 0.7, 0.12), ((5.5, y, -20.2), 0.8, 0.7, 0.12)], m["iron"]))
    add(box("gearbox", (-0.95, -3.7, -19.3), (0.95, BED_Y - 0.12, -15.3), m["iron"], 0.25))
    add(fk.revolve("casing", (-2.0, -3.9, REAR[1]), (1, 0, 0), [(0, 0.5), (0.3, 0.75), (0.8, 0.9), (1.3, 1.3), (2.7, 1.3), (3.2, 0.9), (3.7, 0.75), (4.0, 0.5)], m["iron"], 14))


def rear_axle(m, add):
    """A forged arm from the hoop's beam back to each rear hub, its spring a stack of discs under a bracket on the engine's guard rail."""
    x, z, hub, _, width = REAR
    for side in (-1, 1):
        add(loft(f"trail{side}", [((side * 6.9, -3.35, -1.6), 0.9, 1.3, 0.25), ((side * 7.1, -3.45, -8.0), 0.85, 1.35, 0.25), ((side * 7.35, -3.55, -14.6), 1.2, 1.4, 0.3),
                                  ((side * 7.5, hub, z), 1.1, 1.9, 0.35)], m["iron"]))
        add(fk.revolve(f"rear_hub{side}", (side * 6.7, hub, z), (side, 0, 0), [(0, 0.8), (0.3, 1.05), (1.4, 1.05), (2.2, 0.75)], m["steel"], 12))
        profile = []
        for k in range(5):
            profile += [(0.6 * k, 0.5), (0.6 * k + 0.15, 0.82), (0.6 * k + 0.45, 0.82)]
        profile.append((3.0, 0.5))
        add(fk.revolve(f"spring{side}", (side * 7.35, -2.95, -15.0), (0, 1, 0), profile, m["steel"], 10))
        add(block(f"spring_cap{side}", (side * 7.25, 0.2, -15.0), (2.0, 0.45, 2.5), m["iron"], chamfer=0.12))
        for dz in (-1.0, 1.0):
            add(fk.bevel(fk.prism(f"spring_cheek{side}{dz}", (0, 0, -15.0 + dz), (0, 0, 1), [(side * px, py) for px, py in ((5.8, -2.68), (6.5, -2.68), (8.0, -0.3), (8.0, 0.28), (6.6, 0.28), (5.8, -1.4))],
                                  0.15, m["iron"]), 0.06, 1))


def guard(m, add):
    """The left rear wheel's guard: a slice of the pod's skin rolled over it, its outer edge beaten down, on two irons from the spring's bracket and the
    engine's guard rail. High enough for the wheel's travel and for bigger tyres."""
    x0, z0, y0, r = 10.4, REAR[1], -2.85, 6.05
    at = lambda a, x, d: (x, y0 + (r + d) * math.sin(math.radians(a)), z0 + (r + d) * math.cos(math.radians(a)))
    rows = [[at(a, x, d) for a in (42, 52, 62, 72, 82, 92, 102, 112, 122, 132, 142)] for x, d in ((8.75, -0.08), (9.4, 0), (10.4, 0.05), (11.4, 0.02), (12.1, -0.08), (12.5, -0.34), (12.65, -0.75))]
    skin = fk.grid("guard", rows, m["paint"], outward=(x0, y0, z0))
    fk.crumple(skin, 0.14, 3.0, 5.0)
    fk._solid(skin, 0.36)
    add(fk.lined(skin, m["inner"], m["rust"]))
    for name, a, foot, knee in (("front", 78, (7.4, 0.35, -15.2), (7.7, 1.9, -15.6)), ("back", 128, (5.3, -1.75, -20.4), (6.6, 0.3, -20.9))):
        p = V(at(a, 9.0, -0.55))
        add(fk.pipe(f"guard_iron_{name}", [foot, knee, tuple(p), at(a, 11.6, -0.5)], 0.22, m["iron"], bend=0.8, sides=6))
        add(fk.bolts(f"guard_bolts_{name}", [(at(a, x, 0.02), (0, math.sin(math.radians(a)), math.cos(math.radians(a)))) for x in (9.5, 11.0)], m["steel"], 0.22, 0.14))


# --- materials, writing -------------------------------------------------------------------------------------------------------------------

def materials():
    bump, bare = "BoneLoop_NML.dds", "wallbasic01_n_HI.dds"
    stone, gate = ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds"), ("basicGate.dds", "basicGate_n.dds")
    m = {
        "iron": tiled_material("Iron", "Scratch_C_82.dds", 15, bare, rough=0.8, metal=0.4, tint=(0.30, 0.275, 0.265)),
        # The hoop and its like: old forgings, a brown that stands out against the dusty floor.
        "forged": tiled_material("Forged", stone[0], 14, stone[1], rough=0.85, metal=0.3, tint=(0.325, 0.285, 0.25)),
        "steel": tiled_material("DullSteel", "Scratch_C_82.dds", 17, bare, rough=0.75, metal=0.4, tint=(0.36, 0.36, 0.38)),
        "rust": tiled_material("OldRust", stone[0], 10, stone[1], rough=0.9, metal=0.2, tint=(0.30, 0.245, 0.205)),
        "paint": tiled_material("PodPaint", "Scratch_C_82.dds", 19, bump, rough=0.85, tint=(0.485, 0.46, 0.45)),
        "inner": tiled_material("PodInside", "Scratch_C_82.dds", 17, bump, rough=0.9, tint=(0.35, 0.335, 0.335)),
        "ochre": tiled_material("Ochre", "Scratch_C_82.dds", 12, bare, rough=0.9, tint=(0.345, 0.315, 0.285)),
        "deck": tiled_material("DeckPlate", gate[0], 24, gate[1], rough=0.85, metal=0.3, tint=(0.75, 0.665, 0.655)),
        "tub": tiled_material("Drum", gate[0], 18, gate[1], rough=0.9, tint=(0.68, 0.63, 0.64)),
        "hide": tiled_material("Hide", "Leatheresque_DIF.dds", 9, "Leatheresque_NML.dds", rough=0.95, tint=(0.58, 0.585, 0.64)),
        "hide_dark": tiled_material("HideDark", "Leatheresque_DIF.dds", 9, "Leatheresque_NML.dds", rough=0.95, tint=(0.40, 0.405, 0.44)),
        "tarp": tiled_material("Tarp", "Tiling_Cloth_diffuse.dds", 9, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.50, 0.50, 0.47)),
        "cord": tiled_material("Cord", "Tiling_Cloth_diffuse.dds", 3, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.46, 0.48, 0.50)),
        "timber": tiled_material("Timber", "OldTimber_DIF.dds", 12, "OldTimber_NML.dds", rough=0.95, tint=(0.74, 0.68, 0.58)),
        "hose": tiled_material("Hose", stone[0], 8, stone[1], rough=0.95, tint=(0.17, 0.17, 0.18)),
        "pipe": tiled_material("Pipe", stone[0], 6, stone[1], rough=0.85, metal=0.3, tint=(0.25, 0.20, 0.17)),
        "lamp": tiled_material("Lamp", "HarpoonLight_DIF.dds", 10, rough=0.3, bump=False),
    }
    return m


def picture_parts(m):
    """What the vehicle's picture shows beside the body: the stock engine on its bearers and the wheels, which the game draws from their slots."""
    kit, parts = ek.materials(), []
    at, turn = halo_parts.ENGINES["rattler"]
    ek.build(ek.Place(parts.append, kit, at, turn, "picture_engine"), "rattler")
    engine = join("picture_engine", parts)
    wheels = []
    for name, (x, z, y, r, w) in (("front", FRONT), ("rear", REAR)):
        for side in (-1, 1):
            tyre = [cylinder(f"tyre_{name}", (side * x, y, z), r, w, m["hose"], axis="x", segments=28, bevel=0.4)]
            tyre += [box(f"tread_{name}{k}", (side * x - w / 2 - 0.05, y + r - 0.2, z + dz - 0.22), (side * x + w / 2 + 0.05, y + r + 0.12, z + dz + 0.22), m["hose"], 0)
                     for k, dz in enumerate((-0.55 * r, -0.2 * r, 0.2 * r, 0.55 * r))]
            wheels.append(join(f"wheel_{name}{side}", tyre, weighted=False))
    return engine, wheels


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepHalo"
    m = materials()
    dirt = fk.grime(-7, 3, 0.70, 0.16, 8.0, 3.0)
    # Rust through the pod's paint: where water stands behind the ring and the collar, and round the tear.
    spots = [(nose_at(z, a)[0], r, run) for z, a, r, run in ((12.9, 60, 1.3, 3.0), (13.0, 28, 1.2, 1.5), (17.6, 48, 0.8, 2.6), (17.6, 72, 0.7, 2.0), (18.9, 118, 1.2, 2.2), (15.8, 116, 1.4, 1.0),
                                                              (20.2, 60, 1.0, 1.6), (12.9, 122, 1.2, 2.0))]
    # And round the guard's bolts.
    spots += [((10.2, 3.1, -15.7), 1.5, 2.0), ((10.3, 1.9, -20.7), 1.7, 2.0), ((12.2, 2.6, -17.9), 1.3, 1.6)]
    worn = rusted(dirt, spots, 0.14, 9.0, (0.74, 0.62, 0.53), ("PodPaint",), 4.0)

    # What stands on the body is handled more: dirt higher up, more rust showing.
    used = rusted(fk.grime(-7, 11, 0.70, 0.22, 6.0, 5.0), [], 0.22, 5.0, (0.74, 0.62, 0.52), ("PodPaint", "PodInside"), 9.0)

    def write(name, parts, file, grime):
        ob = join(name, parts)
        if "--quick" not in ARGS:
            bake_vertex_ao(ob)
        export_tiled(ob, prefix, os.path.join(OUT_DIR, file), grime)
        ob.data.calc_loop_triangles()
        print(f"{file}: {len(ob.data.loop_triangles)} triangles")
        return ob

    body = write("body", build_body(m), "madbeep_halo_body.mesh", worn)
    exhausts = {name: write(f"exhaust_{name}", halo_parts.build_exhaust(m, name), f"madbeep_halo_exhaust_{name}.mesh", dirt) for name in halo_parts.PIPES}
    if "--body" not in ARGS:
        for name, build in (("seats", halo_parts.build_seats), ("cargo", halo_parts.build_cargo), ("gunmount", halo_parts.build_gunmount), ("armour_scrap", halo_parts.build_armour_scrap)):
            write(name, build(m), f"madbeep_halo_{name}.mesh", used)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_halo.material"), prefix, m.values(), OUT_DIR)

    if PICTURE or PREVIEW:
        engine, wheels = picture_parts(m)
        shown = [body, exhausts["rattler"], engine]
    if PICTURE:
        picture(shown, PICTURE, [w.copy() for w in wheels], beneath=[suspension_frame([(z, x - w / 2, y) for x, z, y, _, w in (FRONT, REAR)])])
    if PREVIEW:
        for ob in bpy.data.objects:
            ob.hide_render = ob not in (*shown, *wheels)
        for material in bpy.data.materials:
            tint_for_render(material)
        preview([*shown, *wheels], PREVIEW)


main()
