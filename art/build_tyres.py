"""Builds the shared tyre catalogue's wheels in Blender (headless): one complete wheel (tyre, rim and hub) of each type, modelled at a unit size
the framework scales per axis to each vehicle's wheel, the sets' loose items and their icons.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_tyres.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

The unit: every mesh is centred on the origin (the hub), its axle along game x, its outer face toward +x (a left wheel is the same mesh turned
by pi about y). A wheel's tyre reaches exactly 1 from the axle and its whole width along the axle (tyre, rim, hub and nuts) is exactly 1, from
x -0.5 to 0.5: scaled by its Radius across y and z and by its Width along x it fits that wheel. Details on the faces (nuts, holes) lie in the
y-z plane, so they stay round under any width; the tread is made to read under a width of about 0.3 (a motorcycle's) to 2 (a balloon tyre).
Writes madbeep_tyre_road.mesh (smooth ribs, slotted shoulders, a plain steel wheel), madbeep_tyre_allterrain.mesh (staggered blocks),
madbeep_tyre_offroad.mesh (deep mud lugs wrapping down the sidewalls, a beadlock rim), madbeep_tyre_paddle.mesh (a smooth sand carcass
with tall paddles across it), madbeep_tyre_balloon.mesh (a fat low-pressure tyre with bulging sidewalls, shallow bars, a small rim deep
inside), each one's twin for a truck's dual wheels (madbeep_tyre_<type>_twin.mesh: two of it in the same unit); the loose items' madbeep_tyre_<type>_item.mesh (road, allterrain, offroad, paddle, balloon, track), each a single wheel at a real
size (ITEMS), since an item's mesh lies on the ground unscaled; and madbeep_tyres.material.

The track unit has no unit mesh: it comes in the light cars' size only (for the Geep and the Puma), so its meshes stay
build_geep.py's madbeep_track_*.mesh. Its model here (the same wheels and belt; TRACK_WHEELS in a unit of the hub's height over the sole
and of the belt's width) is only drawn at that size, for the tracks' loose item (madbeep_tyre_track_item.mesh: frame, wheels and belt in
one) and icons.

--icons draws the catalogue's icons (each set as one of its wheels at its usual proportion, or one track unit, in three sizes; the Foxhound's
pairs as one narrow wheel lying down) into <dir>/<component id>.png; they are drawn here, not through icons.py, since an icon shows a wheel
scaled and placed as the framework does.

Modelled at five times the unit (MODEL; numbers below are in that scale, game units for a wheel of radius 5) so the bevels, the ambient
occlusion and art/zcheck.py's tolerances work as for the vehicles' wheels, then scaled down before export. The textures tile in the unit
(a wheel of about 0.4 m radius shows them at the vehicles' scale).
"""
import math
import os
import random
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (ICON_DIR, OUT_DIR, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, icon, join, mesh_object, reset,
                      tiled_material, tint_for_render, torus, vary, write_tiled_materials)

# The modelling scale: a wheel of radius R and width 2 H here is the unit wheel.
MODEL = 5.0
R, H = MODEL, MODEL / 2
# The track unit in the unit: its wheels (z, y, radius; the sprocket on the hub, an idler low at each end), how far outside their rims the
# links' middles run, how many links. The sole is TRACK_WHEELS' lowest point, TRACK_LIFT and the grouser's height under the hub: 1.
TRACK_WHEELS = ((0.0, 0.0, 0.3846), (0.8846, -0.6731, 0.2115), (-0.8846, -0.6731, 0.2115))
TRACK_LIFT, TRACK_LINKS = 0.0385, 22
# The link's pad (half its thickness about the belt's line) and its grouser's top over that line, in the unit.
PAD, GROUSER = 0.0288, 0.0769


# --- helpers ------------------------------------------------------------------------------------------------------------------------------

def at(x, r, a):
    """The game point at x along the axle, r from it, a round it (0 up, toward +z)."""
    return (x, r * math.cos(a), r * math.sin(a))


def lathe(name, profile, mat, segments=32):
    """A closed profile of (radius, x) points turned round the game x axis."""
    bm = bmesh.new()
    rings = [[bm.verts.new(B(at(x, r, 2 * math.pi * i / segments))) for (r, x) in profile] for i in range(segments)]
    n = len(profile)
    for i in range(segments):
        a, b = rings[i], rings[(i + 1) % segments]
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def mirrored(half):
    """A closed profile symmetric about x 0 from its half on the -x side (listed from the inside out to the middle)."""
    return half + [(r, -x) for r, x in reversed(half)]


def lug(name, mat, a, section, half, skew=0.0, base=None, bevel=0.0):
    """A tread block round angle a: section is (x, top radius) points across it, half its half length round the tyre (units at the top), skew
    how far round it leans per unit of x; its foot sinks to base (its lowest top less 0.4 when not given)."""
    base = base if base is not None else min(t for _, t in section) - 0.4
    pts = []
    for x, top in section:
        c = a + skew * x / R
        for r in (top, base):
            for d in (-half, half):
                pts.append(at(x, r, c + d / top))
    return hull(name, pts, mat, bevel)


def steel_wheel(add, m, rim, lip, face, mat, nuts=5, cap="dark"):
    """A pressed steel wheel of radius rim: its lips at +-lip, dished in to a centre disc whose outer face is at x face (0.5 thick), a ring of
    holes through it; on the outer face the nuts and the hub's cap, on the inner face a plain cap."""
    k = rim / 2.5
    back = face - 0.5
    add(lathe("rim", [(0.05, back), (1.15 * k, back), (1.9 * k, back - 0.3), (rim - 0.25, -lip + 0.08), (rim, -lip), (rim + 0.12, -lip + 0.05),
                      (rim + 0.12, lip - 0.05), (rim, lip), (rim - 0.25, lip - 0.08), (1.9 * k, face + 0.25), (1.15 * k, face), (0.05, face)],
              mat, 28))
    for i in range(nuts):
        a = 2 * math.pi * (i + 0.5) / nuts
        add(cylinder(f"hole{i}", (face - 0.25, *at(0, 1.6 * k, a)[1:]), 0.42 * k, 0.62, m["dark"], axis="x", segments=8, bevel=0.0))
        b = 2 * math.pi * i / nuts
        add(cylinder(f"nut{i}", (face + 0.1, *at(0, 0.8 * k, b)[1:]), 0.17, 0.3, m["steel"], axis="x", segments=6, bevel=0.0))
    add(cylinder("cap", (face + 0.15, 0, 0), 0.45 * k, 0.5, m[cap], axis="x", segments=10, bevel=0.08))
    add(cylinder("cap_back", (back - 0.15, 0, 0), 0.6 * k, 0.4, m["dark"], axis="x", segments=10, bevel=0.08))


def carcass(rim, top, shoulder=0.6, bead=0.35, h=H):
    """A tyre's section from bead to bead: flat sidewalls at +-h from the rim up, a rounded shoulder of shoulder into a flat crown at top."""
    s = shoulder
    return mirrored([(rim - 0.2, -h + bead), (rim + 0.1, -h), (top - s, -h), (top - 0.3 * s, -h + 0.12 * s), (top - 0.07 * s, -h + 0.45 * s),
                     (top, -h + s)])


# --- the wheels ---------------------------------------------------------------------------------------------------------------------------

def build_road(m):
    """Road tyre: two smooth ribs round the crown either side of a groove, the shoulders cut into short blocks by slots; a plain steel
    wheel."""
    parts = []
    add = parts.append
    rim = 3.1
    # The crown's ribs at R between the slotted shoulders, sunk 0.25 under them.
    half = [(rim - 0.2, -H + 0.35), (rim + 0.1, -H), (R - 0.85, -H), (R - 0.45, -H + 0.12), (R - 0.27, -H + 0.5), (R - 0.25, -1.3),
            (R, -1.25), (R, -0.22), (R - 0.22, -0.15)]
    add(lathe("tyre", mirrored(half), m["smooth"], 36))
    count = 30
    for i in range(count):
        for side in (-1, 1):
            a = 2 * math.pi * (i + (0.5 if side > 0 else 0)) / count
            section = [(side * 1.4, R), (side * (H - 0.55), R), (side * (H - 0.1), R - 0.5), (side * (H - 0.1), R - 0.9)]
            add(lug(f"shoulder{i}_{side}", m["smooth"], a, section, 0.36, base=R - 0.6))
    steel_wheel(add, m, rim, H - 0.3, 0.5, m["rim"])
    return parts


def build_allterrain(m):
    """All-terrain tyre: three rows of square blocks staggered round the crown, the outer ones running over the shoulders, moderate gaps; a
    steel wheel painted red long ago."""
    parts = []
    add = parts.append
    rim = 2.9
    base = R - 0.42
    add(lathe("tyre", carcass(rim, base, 0.7), m["smooth"], 36))
    count = 22
    pitch = 2 * math.pi * R / count
    for i in range(count):
        a = 2 * math.pi * i / count
        add(lug(f"centre{i}", m["rubber"], a + math.pi / count, [(-0.75, R), (0.75, R)], 0.3 * pitch, base=base - 0.1))
        for side in (-1, 1):
            # Each side's row half a pitch round from the middle one, the two sides the same way round (unchanged when the wheel is turned).
            section = [(side * 1.0, R), (side * (H - 0.55), R), (side * (H - 0.12), R - 0.45), (side * (H - 0.1), R - 0.95)]
            add(lug(f"block{i}_{side}", m["rubber"], a, section, 0.3 * pitch, base=base - 0.1))
    steel_wheel(add, m, rim, H - 0.3, 0.35, m["patch"], nuts=6)
    return parts


def build_offroad(m):
    """Off-road (mud-terrain) tyre: a low carcass under big lugs with wide gaps, two staggered rows leaning the same way, each from the crown's
    middle over the shoulder and down the sidewall, where a block stands proud of the narrower carcass; a dark beadlock wheel, the clamping ring bolted round its lip."""
    parts = []
    add = parts.append
    rim = 2.75
    base = R - 0.85
    add(lathe("tyre", carcass(rim, base, 0.8, h=H - 0.25), m["smooth"], 36))
    count = 12
    pitch = 2 * math.pi * R / count
    for i in range(count):
        for row, side in enumerate((-1, 1)):
            a = 2 * math.pi * (i + 0.5 * row) / count
            section = [(side * -0.35, R), (side * (H - 0.6), R), (side * (H - 0.1), R - 0.55), (side * (H - 0.1), R - 1.25)]
            add(lug(f"lug{i}_{row}", m["rubber"], a, section, 0.24 * pitch, skew=0.45, base=base - 0.2, bevel=0.1))
            # The lug's tail down the sidewall, offset round from it.
            c = a + 0.45 * side * (H - 0.3) / R + 0.12 * side
            pts = [at(side * x, r, c + d / r) for x in (H - 0.55, H) for r in (R - 1.85, R - 1.0) for d in (-0.45, 0.45)]
            add(hull(f"tail{i}_{row}", pts, m["rubber"], 0.06))
    steel_wheel(add, m, rim, H - 0.3, 0.6, m["dark"], nuts=6, cap="steel")
    # The beadlock: a ring over the outer lip, bolted.
    add(lathe("beadlock", [(rim - 0.45, H - 0.28), (rim + 0.32, H - 0.28), (rim + 0.32, H - 0.05), (rim - 0.45, H - 0.05)], m["steel"], 28))
    for i in range(16):
        a = 2 * math.pi * i / 16
        add(cylinder(f"lock_bolt{i}", (H - 0.06, *at(0, rim - 0.05, a)[1:]), 0.11, 0.12, m["dark"], axis="x", segments=6, bevel=0.0))
    return parts


def build_paddle(m):
    """Sand paddle tyre: a smooth carcass well under ten tall straight paddles across its whole width, thick at the foot, each with a lip
    along its top; a plain steel wheel."""
    parts = []
    add = parts.append
    rim = 2.8
    base = R - 1.25
    add(lathe("tyre", carcass(rim, base, 0.55), m["smooth"], 36))
    for i, x in enumerate((-1.2, 1.2)):
        add(lathe(f"rib{i}", [(base - 0.2, x - 0.3), (base + 0.18, x - 0.12), (base + 0.18, x + 0.12), (base - 0.2, x + 0.3)], m["smooth"], 36))
    for i in range(10):
        a = 2 * math.pi * i / 10
        pts = []
        for x in (-H + 0.05, H - 0.05):
            pts += [at(x, base - 0.15, a + d / base) for d in (-0.45, 0.45)]
            pts += [at(x, R - 0.06, a + d / R) for d in (-0.16, 0.16)]
        add(hull(f"paddle{i}", pts, m["smooth"], 0.04))
        # A lip along the paddle's top, a little proud of it both ways.
        pts = [at(x, r, a + d / R) for x in (-H + 0.12, H - 0.12) for r in (R - 0.32, R) for d in (-0.26, 0.26)]
        add(hull(f"lip{i}", pts, m["smooth"], 0.04))
    steel_wheel(add, m, rim, H - 0.3, 0.5, m["rim"])
    return parts


def build_balloon(m):
    """Balloon tyre: fat and soft, round from bead to bead, its sidewalls bulging out past the beads to the full width, shallow straight
    bars across its crown; a small steel wheel deep inside, a red disc with five nuts and a valve."""
    parts = []
    add = parts.append
    half = [(2.2, -1.55), (2.6, -2.15), (3.2, -2.45), (3.65, -2.5), (4.15, -2.38), (4.55, -2.05), (4.8, -1.4), (4.86, -0.5)]
    add(lathe("tyre", mirrored(half), m["smooth"], 40))
    bars = 16
    for i in range(bars):
        a = 2 * math.pi * i / bars
        section = [(-2.15, R - 0.6), (-1.5, R - 0.06), (-0.6, R), (0.6, R), (1.5, R - 0.06), (2.15, R - 0.6)]
        add(lug(f"bar{i}", m["smooth"], a, section, 0.38, base=None, bevel=0.0))
    rim = [(0.3, -1.4), (0.5, -1.4), (0.6, -1.05), (1.5, -0.95), (1.8, -1.45), (2.15, -1.62), (2.25, -1.4), (2.0, -1.15)]
    add(lathe("rim", mirrored(rim), m["steel"], 28))
    for side in (-1, 1):
        add(cylinder(f"disc{side}", (side * 1.1, 0, 0), 1.45, 0.2, m["patch"], axis="x", segments=20, bevel=0.05))
        add(cylinder(f"hub{side}", (side * 1.35, 0, 0), 0.5, 0.45, m["dark"], axis="x", segments=10, bevel=0.08))
        for i in range(5):
            a = 2 * math.pi * i / 5
            add(cylinder(f"nut{side}{i}", (side * 1.25, *at(0, 0.9, a)[1:]), 0.13, 0.22, m["dark"], axis="x", segments=6, bevel=0.0))
    add(cylinder("valve", (1.55, 1.75, 0), 0.08, 0.55, m["dark"], axis="x", segments=6, bevel=0.0))
    return parts


# --- the track unit -----------------------------------------------------------------------------------------------------------------------

def track_disc(m, name, radius, holes, hole_at, hole_size):
    """A track's wheel (the unit's radius in the model's scale): two discs with the belt's guide teeth running between them, a drum on the
    axle, holes round each disc's outer face."""
    parts = [cylinder(f"{name}_drum", (0, 0, 0), radius * 0.45, 2.6, m["dark"], axis="x", segments=12, bevel=0.05)]
    for side in (-1, 1):
        parts.append(cylinder(f"{name}_disc{side}", (side * 1.5, 0, 0), radius, 0.65, m["steel"], axis="x", segments=24, bevel=0.08))
        for i in range(holes):
            a = 2 * math.pi * i / holes
            parts.append(cylinder(f"{name}_hole{side}{i}", (side * 1.85, *at(0, hole_at, a)[1:]), hole_size, 0.12, m["dark"], axis="x",
                                  segments=8, bevel=0.0))
    return parts


def build_track_link(m):
    """One link of the belt, its origin on the belt's line: a rubber pad across the belt's width (its outer face toward y), a steel grouser
    bar on it and a guide tooth under its middle, between the wheels' discs."""
    pad, grouser = PAD * MODEL, GROUSER * MODEL
    return [
        box("pad", (-H, -pad, -0.6), (H, pad, 0.6), m["rubber"], 0.06),
        box("grouser", (-H + 0.15, pad - 0.05, -0.22), (H - 0.15, grouser, 0.22), m["dark"], 0.05),
        hull("tooth", [(x, y, z) for x in (-0.3, 0.3) for (y, z) in ((-pad + 0.04, -0.35), (-pad + 0.04, 0.35), (-0.5, -0.12), (-0.5, 0.12))],
             m["dark"], 0.02),
    ]


def build_track_frame(m):
    """The track unit's frame, what does not turn: a triangular plate each side of the wheels from the hub down to the two idlers (the outer
    one painted, with lightening holes), the idlers' axles, three bogie rollers on a beam along the sole, the hub's cap with its nuts."""
    parts = []
    add = parts.append
    (_, _, _), (fz, fy, fr), (rz, ry, _) = ((z * MODEL, y * MODEL, r * MODEL) for z, y, r in TRACK_WHEELS)
    outline = [(0.0, 1.0), (0.85, 0.55), (-0.85, 0.55), (fz + 0.45, fy + 0.3), (fz + 0.6, fy - 0.3), (fz, fy - 0.6),
               (rz - 0.45, ry + 0.3), (rz - 0.6, ry - 0.3), (rz, ry - 0.6)]
    for side, mat in ((1, m["paint"]), (-1, m["dark"])):
        x0, x1 = sorted((side * 2.0, side * 2.25))
        add(hull(f"plate{side}", [(x, y, z) for x in (x0, x1) for (z, y) in outline], mat, 0.05))
    for i, (z, y) in enumerate(((1.8, -1.5), (-1.8, -1.5), (0.0, -2.75))):
        add(cylinder(f"lightening{i}", (2.27, y, z), 0.52, 0.06, m["dark"], axis="x", segments=12, bevel=0.0))
    for z, y in ((fz, fy), (rz, ry)):
        add(cylinder(f"axle{z}", (0, y, z), 0.3, 4.4, m["dark"], axis="x", segments=10, bevel=0.04))
        for side in (-1, 1):
            add(cylinder(f"axle_cap{z}{side}", (side * 2.3, y, z), 0.48, 0.2, m["steel"], axis="x", segments=10, bevel=0.04))
    # The bogie rollers ride on the bottom run's inner face (the belt's line under the idlers, less the pad), their beam between the plates.
    roll = 0.58
    roll_y = (ry / MODEL - TRACK_WHEELS[1][2] - TRACK_LIFT + PAD) * MODEL + roll + 0.03
    add(box("beam", (-0.25, roll_y - 0.2, -3.1), (0.25, roll_y + 0.45, 3.1), m["dark"], 0.05))
    for z in (-2.2, 0.0, 2.2):
        add(cylinder(f"bogie_axle{z}", (0, roll_y, z), 0.2, 3.9, m["dark"], axis="x", segments=8, bevel=0.0))
        for side in (-1, 1):
            add(cylinder(f"bogie{side}{z}", (side * 1.5, roll_y, z), roll, 0.6, m["steel"], axis="x", segments=14, bevel=0.05))
    add(cylinder("hub", (2.3, 0, 0), 0.75, 0.3, m["steel"], axis="x", segments=12, bevel=0.06))
    for i in range(5):
        a = 2 * math.pi * i / 5
        add(cylinder(f"hub_nut{i}", (2.42, *at(0, 0.48, a)[1:]), 0.1, 0.16, m["dark"], axis="x", segments=6, bevel=0.0))
    return parts


def belt_points(count):
    """The middles of count links spread along the belt's line round TRACK_WHEELS (the unit) and the angle each is turned about x from lying
    on top (the game's TrackBelt): straight along the wheels' outer tangents, round each wheel between them."""
    wheels = list(TRACK_WHEELS)
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(wheels, wheels[1:] + wheels[:1]))
    if area < 0:
        wheels.reverse()

    def outside(a, b):
        dz, dy = b[0] - a[0], b[1] - a[1]
        apart = math.hypot(dz, dy)
        dz, dy = dz / apart, dy / apart
        lean = (a[2] - b[2]) / apart
        across = math.sqrt(1 - lean * lean)
        return (dz * lean + dy * across, dy * lean - dz * across)

    outs = [outside(wheels[i], wheels[(i + 1) % len(wheels)]) for i in range(len(wheels))]
    stretches, length = [], 0.0
    for i in range(len(wheels)):
        a, b = wheels[i], wheels[(i + 1) % len(wheels)]
        ra, rb = a[2] + TRACK_LIFT, b[2] + TRACK_LIFT
        start = (a[0] + outs[i][0] * ra, a[1] + outs[i][1] * ra)
        end = (b[0] + outs[i][0] * rb, b[1] + outs[i][1] * rb)
        run = math.hypot(end[0] - start[0], end[1] - start[1])
        stretches.append((length, run, "line", start, end, outs[i]))
        length += run
        nxt = outs[(i + 1) % len(wheels)]
        a0 = math.atan2(outs[i][1], outs[i][0])
        sweep = (math.atan2(nxt[1], nxt[0]) - a0) % (2 * math.pi)
        stretches.append((length, sweep * rb, "arc", (b[0], b[1]), rb, a0))
        length += sweep * rb
    points = []
    for k in range(count):
        s = length * k / count
        st = next(x for x in stretches if s < x[0] + x[1] + 1e-9)
        into = s - st[0]
        if st[2] == "line":
            t = into / st[1]
            p, out = (st[3][0] + (st[4][0] - st[3][0]) * t, st[3][1] + (st[4][1] - st[3][1]) * t), st[5]
        else:
            angle = st[5] + into / st[4]
            out = (math.cos(angle), math.sin(angle))
            p = (st[3][0] + out[0] * st[4], st[3][1] + out[1] * st[4])
        points.append((p, math.atan2(out[0], out[1])))
    return points


# --- output -------------------------------------------------------------------------------------------------------------------------------

WHEELS = ("road", "allterrain", "offroad", "paddle", "balloon")
# The icons' and the preview's proportions (width over radius) of each type as the vehicles mostly fit it.
SHAPE = {"road": 0.6, "allterrain": 0.65, "offroad": 0.75, "paddle": 0.75, "balloon": 1.15, "track": 0.6}
# The loose items' sizes (radius, width; game units): a light car's wheel, a balloon tyre, the light cars' track unit.
ITEMS = {"road": (4, 3), "allterrain": (4, 3), "offroad": (4, 3), "paddle": (4, 3), "balloon": (5, 5), "track": (5.2, 3)}
# The sets' icons: the catalogue's sizes and their footprints (cells); the Foxhound's pairs, narrow.
SIZES = (("small", 6), ("medium", 8), ("large", 12))
ICON_TYPES = {"road": "road", "allterrain": "allterrain", "offroad": "offroad", "paddle": "paddle", "balloon": "balloon", "tracks": "track"}
BIKE = {"road": "road", "offroad": "offroad", "paddle": "paddle"}
# The icons' views (as blendkit.ICON_VIEWS: degrees round from the axle, degrees up, no penalty).
ICON_VIEW = ((50, 25, 0),)
BIKE_VIEW = ((50, 24, 0),)


def unit(ob):
    """Scales a joined model (its ambient occlusion baked at the model's scale) down to the unit, and checks its reach."""
    ob.scale = (1 / MODEL,) * 3
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    xs = [v.co.x for v in ob.data.vertices]
    rs = [math.hypot(v.co.y, v.co.z) for v in ob.data.vertices]
    print(f"{ob.name}: x {-max(xs):.4f}..{-min(xs):.4f}, radius {max(rs):.4f}")
    return ob


def copy(ob, where, width=1.0, radius=1.0, turn=0.0):
    """A placed copy of ob for a preview or an icon at a game point, scaled as the framework scales it (width along x, radius across)."""
    c = bpy.data.objects.new(ob.name + "_shown", ob.data)
    c.location, c.rotation_euler, c.scale = B(where), (0, 0, turn), (width, radius, radius)
    bpy.context.collection.objects.link(c)
    return c


def baked_copy(name, copies):
    """One mesh of placed copies (copy, track_set) with their scales applied: their ambient occlusion and textures' shifts kept, their
    smoothing carried through the scale."""
    bpy.ops.object.select_all(action="DESELECT")
    for c in copies:
        c.data = c.data.copy()
        c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    return ob


def track_set(parts, where, width=1.0, radius=1.0, turn=0.0):
    """The copies of a whole track unit (frame, wheels, belt) at a game point, scaled, its frame and wheels turned (the belt is the same
    both ways)."""
    frame, sprocket, idler, link = parts
    x, y, z = where
    out = [copy(frame, where, width, radius, turn)]
    for i, (wz, wy, _) in enumerate(TRACK_WHEELS):
        out.append(copy(sprocket if i == 0 else idler, (x, y + wy * radius, z + wz * radius), width, radius, turn))
    for (lz, ly), angle in belt_points(TRACK_LINKS):
        c = copy(link, (x, y + ly * radius, z + lz * radius), width, radius)
        c.rotation_euler = (-angle, 0, 0)
        out.append(c)
    return out


def render_preview(path, shown_sets):
    """EEVEE renders of each named set of copies, the tints shown, from a front three-quarter a little above and from the side."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 800
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=400, location=B((0, -4.02, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 50
    scene.camera = cam
    every = {ob for obs in shown_sets.values() for ob in obs}
    for name, obs in shown_sets.items():
        for ob in every:
            ob.hide_render = ob not in obs
        for suffix, eye, target in (("", (52, 24, 40), (0, -1, 0)), ("-side", (80, 2, 0.01), (0, -1, 0)), ("-top", (20, 85, 0.01), (0, 0, 0))):
            cam.location = B(eye)
            cam.rotation_euler = (B(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = path.replace(".png", f"{name}{suffix}.png")
            bpy.ops.render.render(write_still=True)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepTyres"
    gate = ("basicGate.dds", "basicGate_n.dds")
    # Tiles in the unit: a quarter of the vehicles' wheels' tiles in game units (their wheels are about 4 in radius).
    m = {
        "rubber": tiled_material("Rubber", "rubber.png", 1.25, own=True, rough=0.95, tint=(0.7, 0.7, 0.7)),
        "smooth": tiled_material("Smooth", gate[0], 1.5, gate[1], rough=0.95, tint=(0.16, 0.16, 0.155)),
        "rim": tiled_material("Rim", gate[0], 1.25, gate[1], rough=0.5, metal=0.6, tint=(0.8, 0.8, 0.76)),
        "steel": tiled_material("Steel", gate[0], 2.0, gate[1], rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "dark": tiled_material("Dark", gate[0], 1.5, gate[1], rough=0.55, metal=0.5, tint=(0.4, 0.4, 0.4)),
        "patch": tiled_material("Patch", "redpaintrust.dds", 2.5, "redpaintrust_n.dds", rough=0.7, tint=(0.78, 0.5, 0.42)),
        "paint": tiled_material("Paint", "horange1-cropped.dds", 3.0, "horange1-cropped_n.dds", rough=0.7, tint=(0.85, 0.75, 0.7)),
    }
    builds = {"road": build_road, "allterrain": build_allterrain, "offroad": build_offroad, "paddle": build_paddle, "balloon": build_balloon,
              "track": build_track_frame, "track_sprocket": lambda m: track_disc(m, "sprocket", TRACK_WHEELS[0][2] * MODEL, 6, 1.3, 0.3),
              "track_idler": lambda m: track_disc(m, "idler", TRACK_WHEELS[1][2] * MODEL, 4, 0.62, 0.2), "track_link": build_track_link}
    used, models = [], {}
    rng = random.Random(7)
    for name, build in builds.items():
        parts = build(m)
        # Each part's texture shifted and shaded its own way: the tiles' edges would otherwise all meet at the hub.
        for part in parts:
            if part.type == "MESH":
                vary(part, rng, (0.88, 1.0))
        ob = join(f"tyre_{name}", parts)
        bake_vertex_ao(ob)
        unit(ob)
        if name in WHEELS:
            used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_tyre_{name}.mesh"))
        models[name] = ob
    track_parts = [models[k] for k in ("track", "track_sprocket", "track_idler", "track_link")]

    def shown(kind, where, width, radius=1.0, turn=0.0):
        return track_set(track_parts, where, width, radius, turn) if kind == "track" else [copy(models[kind], where, width, radius, turn)]

    # Each tyre's twin for a truck's dual rear wheels: two of it side by side in the same unit (the pair 1 wide, each 0.48 with a gap).
    for name in WHEELS:
        twin = baked_copy(f"tyre_{name}_twin", [copy(models[name], (x, 0, 0), 0.48) for x in (-0.26, 0.26)])
        used += export_tiled(twin, prefix, os.path.join(OUT_DIR, f"madbeep_tyre_{name}_twin.mesh"))

    # The loose items: the set's mesh as it lies on the ground, unscaled, so at a real size (ITEMS); the track unit whole, with its
    # wheels and belt.
    items = []
    for kind, (radius, width) in ITEMS.items():
        item = baked_copy(f"tyre_{kind}_item", shown(kind, (0, 0, 0), width, radius))
        # The textures tile as on a vehicle's wheel of this radius.
        for mat in m.values():
            mat["tile"] *= radius
        used += export_tiled(item, prefix, os.path.join(OUT_DIR, f"madbeep_tyre_{kind}_item.mesh"))
        for mat in m.values():
            mat["tile"] /= radius
        items.append(item)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_tyres.material"), prefix, used, OUT_DIR)
    for mat in m.values():
        tint_for_render(mat)
    for ob in models.values():
        ob.hide_render = True

    if ICON_DIR:
        os.makedirs(ICON_DIR, exist_ok=True)

        def draw(obs, component, w, h, views):
            icon(obs, os.path.join(ICON_DIR, component + ".png"), w, h, views)
            for ob in obs:
                bpy.data.objects.remove(ob)

        # One wheel of the set, turned as a left one is so that the icon's camera (on the -x side) sees its outer face, from a three
        # quarter view a little above that shows the rim and the tread; the sizes are told apart by their footprints.
        for type_id, kind in ICON_TYPES.items():
            for size, cells in SIZES:
                if type_id == "tracks" and size != "small":
                    continue
                draw(shown(kind, (0, 0, 0), SHAPE[kind], turn=math.pi), f"madbeep-tyres-{type_id}-{size}", cells, cells, ICON_VIEW)
        # The Foxhound's pairs: one narrow wheel lying on its inner face, the outer one up, seen from low enough to fill the wide footprint.
        for type_id, kind in BIKE.items():
            obs = shown(kind, (0, 0, 0), 0.35, turn=math.pi)
            obs[0].rotation_euler = (0, math.pi / 2, 0)
            draw(obs, f"madbeep-tyres-bike-{type_id}", 4, 2, BIKE_VIEW)

    def placed_item(ob, where):
        ob.location = B(where)
        return ob

    if PREVIEW:
        kinds = WHEELS + ("track",)
        # Each type at its usual proportion, radius 4, side by side along z; the same at the unit's 1:1; the balloon stretched to 1.8.
        line = lambda k, i, w: shown(k, (0, 0, 22.5 - 9 * i), w * 4, 4)
        render_preview(PREVIEW, {
            "": [ob for i, k in enumerate(kinds) for ob in line(k, i, SHAPE[k])],
            "-unit": [ob for i, k in enumerate(kinds) for ob in line(k, i, 1.0)],
            "-balloon": shown("balloon", (0, 0, 5), 1.8 * 4, 4) + shown("balloon", (0, 0, -6), 1.15 * 4, 4),
            "-bike": [ob for i, k in enumerate(BIKE.values()) for ob in line(k, i + 1, 0.35)],
            "-items": [placed_item(ob, (0, 0, 22.5 - 9 * i)) for i, ob in enumerate(items)],
        })


main()
