"""Builds the ships' side thrusters as items in Blender (headless) and writes their meshes: one tunnel thruster unit, standing for a set.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/boats/build_thrusters.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the screws are (enginekit's materials and build_propellers' bronze, the game's textures tiled over the parts, ambient occlusion in the
vertex colours). A short steel tunnel lying on its side in two chocks, flanged at both ends, with a four-bladed screw inside on the
nose of a gear pod held up by a strut from the tunnel's top, where the hydraulic motor that drives it stands on its seat with its two hoses.
The high-performance set's motor is bigger, painted yellow, with a second pair of hoses. Two sizes, the same unit drawn at each one's scale
(SIZES): the large one (the ids the one catalogue had) and the medium one, a fast ship's. Writes madbeep_thruster.mesh, madbeep_thruster_hp.mesh,
madbeep_thruster_medium.mesh and madbeep_thruster_medium_hp.mesh (lying on the ground, each origin the middle of its underside) and
madbeep_thrusters.material (the materials MadBeepThruster<name>). Not drawn on a vehicle: the hulls show no thrusters. --preview renders each
beside a standing figure, --icons draws their icons (icons.py: madbeep-thrusters.png, madbeep-thrusters-hp.png, madbeep-thrusters-medium.png,
madbeep-thrusters-medium-hp.png).
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (B, OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, mesh_object, reset, tiled_material, tint_for_render,  # noqa: E402
                             write_tiled_materials)
from parts.boats.propellerkit import blade  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from parts.items import render_preview, settle  # noqa: E402

# The tunnel (units, 10 cm): inner and outer radius, length along x; its axis this high over the ground.
R_IN, R_OUT, LENGTH = 6.0, 6.5, 14.0
AXIS = 7.6
# The screw: four broad blades of moderate pitch with square tips (it pushes either way), its hub on the pod's nose.
SCREW = dict(blades=4, pitch=0.9, chord=0.72, skew=4, square=12)
# Each size's name suffix and scale: the large unit's tunnel is 1.3 m across (a big ship's are 1.2 to 2.2), the medium one's 0.9 (a fast
# ship's 0.7 to 1).
SIZES = {"": 1.0, "_medium": 0.7}


def ring(name, x0, x1, r_in, r_out, mat, segments=48):
    """A thick ring round the x axis at the tunnel's height from x0 to x1: its inside, outside and two end faces."""
    bm = bmesh.new()
    loops = []
    for x, r in ((x0, r_in), (x1, r_in), (x1, r_out), (x0, r_out)):
        loops.append([bm.verts.new(B((x, AXIS + r * math.cos(a), r * math.sin(a))))
                      for a in (2 * math.pi * i / segments for i in range(segments))])
    for a, b in zip(loops, loops[1:] + loops[:1]):
        for k in range(segments):
            bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def thruster(P, m, hp=False):
    # The tunnel and its flanges standing a little past its ends, each flange's bolts on its outer face.
    P.add(ring(P.name("tunnel"), -LENGTH / 2, LENGTH / 2, R_IN, R_OUT, P.mat("th_paint")))
    for side in (-1, 1):
        x = side * (LENGTH / 2 - 0.27)
        P.add(ring(P.name("flange"), x - 0.35, x + 0.35, R_IN + 0.08, R_OUT + 0.9, P.mat("ek_steel")))
        ek.bolts(P, "flange_bolt", [(side * (LENGTH / 2 + 0.08), AXIS + (R_OUT + 0.5) * math.cos(a), (R_OUT + 0.5) * math.sin(a))
                                     for a in (2 * math.pi * k / 16 + 0.1 for k in range(16))], "x", 0.16, 0.2)
    # Two welded chocks it lies in, each a saddle shaped to the tunnel's underside: a block under each 10 degrees of the arc, its top
    # let 0.1 into the tunnel.
    r = R_OUT - 0.1
    for x in (-4.0, 4.0):
        for d in range(-50, 50, 10):
            a0, a1 = math.radians(d), math.radians(d + 10)
            pts = [(x + dx, y, r * math.sin(a)) for dx in (-0.6, 0.6) for a in (a0, a1) for y in (0.0, AXIS - r * math.cos(a))]
            P.hull("chock", pts, "ek_rust", 0.0)
    # The gear pod along the axis, the screw on its nose, the strut up from it to the tunnel's top.
    pod_r, pod_x0, pod_x1 = 1.5, -3.2, 1.6
    P.cyl("pod", ((pod_x0 + pod_x1) / 2, AXIS, 0), pod_r, pod_x1 - pod_x0, "ek_alloy", axis="x", segments=20, bevel=0.2)
    P.cone("pod_tail", (pod_x0 - 0.9, AXIS, 0), pod_r * 0.35, pod_r * 0.98, 1.8, "ek_alloy", axis="x", segments=20)
    hub_r, hub_x = 1.3, pod_x1 + 1.1
    P.cyl("hub", (hub_x, AXIS, 0), hub_r, 2.2, "pb_bronze", axis="x", segments=20, bevel=0.15)
    P.cone("hub_cap", (hub_x + 1.5, AXIS, 0), hub_r * 0.95, hub_r * 0.35, 0.9, "pb_bronze", axis="x", segments=20, bevel=0.0)
    # The blades are drawn about the game's y as a screw's are, then turned onto the tunnel's axis and moved to the hub.
    turn = Matrix.Translation(B((hub_x, AXIS, 0))) @ Matrix.Rotation(math.radians(90), 4, "Y")
    for i in range(SCREW["blades"]):
        ob = blade(P.name("blade"), R_IN - 0.25, hub_r, 2 * math.pi * i / SCREW["blades"], SCREW, P.mat("pb_bronze"))
        ob.data.transform(turn)
        P.add(ob)
    P.hull("strut", [(x, y, z) for x in (-2.4, 1.0) for y in (AXIS + pod_r * 0.6, AXIS + R_IN + 0.2) for z in (-0.45, 0.45)]
           + [(-2.9, AXIS + pod_r * 0.6, 0), (-2.9, AXIS + R_IN + 0.2, 0), (1.5, AXIS + pod_r * 0.6, 0), (1.5, AXIS + R_IN + 0.2, 0)],
           "ek_alloy", 0.05)
    # The motor's seat on the tunnel's top: a thick plate on a saddle let into the tunnel, its bolts round the motor's foot.
    top = AXIS + R_OUT
    P.box("seat_saddle", (-3.2, top - 0.6, -2.6), (3.2, top + 0.6, 2.6), "th_paint", 0.15)
    P.box("seat", (-3.8, top + 0.6, -3.2), (3.8, top + 1.2, 3.2), "ek_steel", 0.12)
    ek.bolts(P, "seat_bolt", [(sx * 3.2, top + 1.2, sz * 2.6) for sx in (-1, 1) for sz in (-1, 1)], "y", 0.22, 0.3)
    # The hydraulic motor: a bell housing, the motor's body with its ribs, its end cap and the two hoses' elbows and hoses. The
    # high-performance set's is longer and wider, painted yellow, with a second pair of hoses higher up.
    paint, r, h = ("th_yellow", 2.5, 4.8) if hp else ("th_green", 1.9, 3.6)
    P.cone("bell", (0, top + 2.2, 0), 2.6, r, 2.0, paint, axis="y", segments=20, bevel=0.05)
    P.cyl("motor", (0, top + 3.2 + h / 2, 0), r, h, paint, axis="y", segments=20, bevel=0.15)
    ribs = 4 if hp else 3
    for k in range(ribs):
        P.cyl("motor_rib", (0, top + 3.9 + 1.1 * k, 0), r + 0.15, 0.3, paint, axis="y", segments=20, bevel=0.05)
    P.cyl("motor_cap", (0, top + 3.2 + h + 0.2, 0), r - 0.3, 0.6, "ek_dark", axis="y", segments=20, bevel=0.1)
    for lift in ((0.0, 1.6) if hp else (0.0,)):
        y = top + 5.4 + lift
        for side in (-1, 1):
            P.cyl("port", (0.0, y, side * (r + 0.05)), 0.45, 0.6, "ek_steel", axis="z", segments=8, bevel=0.0)
            P.tube("hose", [(0.0, y, side * (r + 0.3)), (0.0, y, side * (r + 1.3)), (-1.0 - lift, y - 1.0, side * (r + 2.1)),
                            (-3.4 - lift, top + 1.6 + lift * 0.3, side * (r + 2.3)), (-5.4 - lift * 0.6, top + 1.2, side * (r + 1.5 - lift * 0.5))],
                   0.32, "ek_hose", sides=8)
            P.cyl("hose_end", (-5.6 - lift * 0.6, top + 1.2, side * (r + 1.5 - lift * 0.5)), 0.42, 0.7, "ek_copper", axis="x", segments=8, bevel=0.0)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    m["pb_bronze"] = tiled_material("PropBronze", "Scratch_C_13.dds", 8, "Scratch_C_13_n.dds", rough=0.4, metal=0.85, tint=(0.86, 0.6, 0.3))
    m["th_paint"] = tiled_material("ThrusterPaint", "redpaintrust.dds", 6, "redpaintrust_n.dds", rough=0.7, metal=0.3, tint=(0.5, 0.24, 0.18))
    m["th_green"] = tiled_material("ThrusterGreen", "Severe_C_01.dds", 8, rough=0.65, metal=0.3, tint=(0.42, 0.5, 0.4))
    g, gn = ek.GATE
    m["th_yellow"] = tiled_material("ThrusterYellow", g, 6, gn, rough=0.6, metal=0.3, tint=(0.9, 0.66, 0.12))
    used, items = [], []
    for (size, scale), hp in ((s, hp) for s in SIZES.items() for hp in (False, True)):
        name = "thruster" + size + ("_hp" if hp else "")
        parts = []
        thruster(ek.Place(parts.append, m, tag=name), m, hp)
        ob = join(name, parts)
        settle(ob, scale)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, "MadBeepThruster", os.path.join(OUT_DIR, f"madbeep_{name}.mesh")))
        items.append((name, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_thrusters.material"), "MadBeepThruster", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
