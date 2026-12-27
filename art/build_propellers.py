"""Builds the boats' screws as items in Blender (headless) and writes their meshes: each type in each size.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_propellers.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials and a bronze, the game's textures tiled over the parts, ambient occlusion in the vertex
colours). Writes madbeep_propeller_<id>.mesh for every screw of SCREWS (lying flat, its shaft upright, its origin on the shaft at
its underside: item gives its hub's height over that, which the boats draw it fitted by) and madbeep_propellers.material (the materials MadBeepPropeller<name>). --preview renders each beside a standing figure (path
with -<id>) and all of them in a row (path), as build_engines does; --icons draws their icons (icons.py: madbeep-propeller-<id>.png).

The types (a screw's local space: y along its shaft, units of 10 cm): stock, a plain bronze screw of moderate pitch; fast, narrow blades
of coarse pitch swept back, polished; tug, broad square-tipped blades of fine pitch in a painted nozzle ring held by struts. The large size
(a ship's) has a blade more of each type, a bolted flange and a nut on the hub.
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit as ek  # noqa: E402
from blendkit import B, OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, mesh_object, reset, tiled_material, tint_for_render, write_tiled_materials  # noqa: E402
from build_engines import render_preview  # noqa: E402

# Type: blades, pitch over diameter, widest chord over radius, skew at the tip (degrees), tip squareness, blade and hub materials.
TYPES = {
    "stock": dict(blades=3, pitch=1.0, chord=0.62, skew=18, square=4, blade="pb_bronze", hub="pb_bronze"),
    "fast": dict(blades=3, pitch=1.35, chord=0.46, skew=40, square=4, blade="pb_polished", hub="pb_polished"),
    "tug": dict(blades=4, pitch=0.7, chord=0.78, skew=6, square=12, blade="pb_bronze", hub="pb_bronze", nozzle="pb_nozzle"),
}
# Size: radius (units), blades added, scale of the hub's dressing.
SIZES = {"": (1.8, 0), "large-": (6.5, 1)}


def blade(name, R, rh, angle, t, mat, stations=12, chord_points=9):
    """One blade from inside the hub to its tip as a closed loft: helical sections of the type's pitch, chord and skew, lens-thick."""
    bm = bmesh.new()
    rings = []
    s_top = 0.985 if t["square"] < 8 else 1.0
    for i in range(stations + 1):
        s = s_top * i / stations
        r = rh * 0.8 + (R - rh * 0.8) * s
        c = R * t["chord"] * (0.45 + 0.55 * math.sin(math.pi * min(s / 0.7, 1.0) / 2)) * max(0.18, (1 - s ** t["square"])) ** 0.5
        phi = math.atan(t["pitch"] * 2 * R / (2 * math.pi * r))
        centre = angle + math.radians(t["skew"]) * s * s
        thick = R * (0.07 * (1 - s) + 0.014)
        ring = []
        for side in (1, -1):
            js = range(chord_points) if side == 1 else range(chord_points - 1, -1, -1)
            for j in js:
                u = c * (j / (chord_points - 1) - 0.5)
                lens = (1 - (2 * u / c) ** 2) ** 0.5
                d = side * (thick / 2 * max(lens, 0.12)) + 0.035 * c * (1 - (2 * u / c) ** 2)
                th = centre + (u * math.cos(phi) - d * math.sin(phi)) / r
                h = u * math.sin(phi) + d * math.cos(phi)
                ring.append(bm.verts.new(B((r * math.cos(th), h, r * math.sin(th)))))
        rings.append(ring)
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, mat)


def nozzle(P, R, height, mat, segments=40):
    """A tug's nozzle round the blades: its inside straight, its outside flaring to a thick leading lip below, then three struts in to a
    collar on the shaft above the hub."""
    r_in = R * 1.03
    for i in range(segments):
        a0, a1 = 2 * math.pi * i / segments, 2 * math.pi * (i + 1) / segments
        pts = []
        for a in (a0, a1):
            for y, r in ((-height / 2, r_in - R * 0.02), (height / 2, r_in), (-height / 2, r_in + R * 0.16), (height / 2, r_in + R * 0.05),
                         (-height * 0.1, r_in + R * 0.13)):
                pts.append((r * math.cos(a), y, r * math.sin(a)))
        P.hull(f"nozzle{i}", pts, mat, 0.0)


def screw(P, m, kind, R, extra):
    t = TYPES[kind]
    large = extra > 0
    rh = R * (0.2 if kind != "tug" else 0.25)
    hub_h = R * (0.3 if kind != "tug" else 0.36)
    P.cyl("hub", (0, 0, 0), rh, hub_h, t["hub"], axis="y", segments=20, bevel=rh * 0.15)
    P.cone("nose", (0, hub_h / 2 + rh * 0.35, 0), rh * 0.95, rh * 0.45, rh * 0.7, t["hub"], axis="y", segments=20, bevel=0.0)
    if large:
        P.cyl("nut", (0, hub_h / 2 + rh * 0.75, 0), rh * 0.42, rh * 0.3, "ek_dark", axis="y", segments=6, bevel=0.0)
        P.cyl("flange", (0, -hub_h / 2 - rh * 0.08, 0), rh * 1.3, rh * 0.25, t["hub"], axis="y", segments=24, bevel=rh * 0.04)
        ek.bolts(P, "flange_bolt", [(rh * 1.1 * math.cos(a), -hub_h / 2 + rh * 0.06, rh * 1.1 * math.sin(a))
                                    for a in (2 * math.pi * k / 8 + 0.2 for k in range(8))], "y", rh * 0.09, rh * 0.12)
    else:
        P.cyl("bore", (0, hub_h / 2 + rh * 0.7, 0), rh * 0.25, 0.14, "ek_dark", axis="y", segments=10, bevel=0.0)
    n = t["blades"] + extra
    for i in range(n):
        P.add(blade(P.name("blade"), R, rh, 2 * math.pi * i / n, t, P.mat(t["blade"])))
    if "nozzle" in t:
        height = R * 0.48
        nozzle(P, R, height, t["nozzle"])
        y = height / 2 - R * 0.06
        P.cyl("collar", (0, hub_h / 2 + rh * 0.05, 0), rh * 0.75, rh * 0.5, "ek_dark", axis="y", segments=14, bevel=0.0)
        for k in range(3):
            a = 2 * math.pi * k / 3 + math.pi / n
            P.tube(f"strut{k}", [(rh * 0.6 * math.cos(a), hub_h / 2 + rh * 0.05, rh * 0.6 * math.sin(a)),
                                 (R * 1.05 * math.cos(a), y, R * 1.05 * math.sin(a))], R * 0.035, "ek_dark", sides=6)


def materials():
    """enginekit's materials and the screws' own."""
    m = ek.materials()
    m["pb_bronze"] = tiled_material("PropBronze", "Scratch_C_13.dds", 8, "Scratch_C_13_n.dds", rough=0.4, metal=0.85, tint=(0.50, 0.41, 0.28))
    m["pb_polished"] = tiled_material("PropPolished", "Scratch_C_13.dds", 8, "Scratch_C_13_n.dds", rough=0.25, metal=0.9, tint=(0.56, 0.56, 0.55))
    m["pb_nozzle"] = tiled_material("PropNozzle", "Corrosion_C_12.dds", 6, "Corrosion_C_12_n.dds", rough=0.8, tint=(0.29, 0.265, 0.245))
    return m


def item(pid, m):
    """The screw pid ("stock", "large-tug", ...) as its item's mesh: its shaft upright (Blender z) on the origin, its underside at the origin,
    and its hub's middle's height over that (units). The boats draw this mesh fitted: turned so its nose points astern, its hub on the
    screw's place (MadBeepMod.ScrewHubs holds the heights this prints)."""
    size = "large-" if pid.startswith("large-") else ""
    R, extra = SIZES[size]
    parts = []
    screw(ek.Place(parts.append, m, tag=pid), m, pid[len(size):], R, extra)
    ob = join(pid, parts)
    # On the shaft across (so that it turns on its own axis where a boat draws it), its underside on the origin.
    me = ob.data
    low = min(v.co.z for v in me.vertices)
    me.transform(Matrix.Translation(Vector((0.0, 0.0, -low))))
    me.update()
    return ob, -low


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = materials()
    used, items = [], []
    for size, (R, extra) in SIZES.items():
        for kind in TYPES:
            pid = f"{size}{kind}"
            ob, hub = item(pid, m)
            print(f"screw {pid}: radius {R}, hub {hub:.3f} over its underside")
            bake_vertex_ao(ob)
            used.extend(export_tiled(ob, "MadBeepPropeller", os.path.join(OUT_DIR, f"madbeep_propeller_{pid.replace('-', '_')}.mesh")))
            items.append((pid, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_propellers.material"), "MadBeepPropeller", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
