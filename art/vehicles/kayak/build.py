"""Builds the kayak in Blender (headless) and writes the game mesh: a 4 m skin-on-frame hunting kayak, hide stretched over a hard-chine
frame. Raked ends with wooden stem posts, a foredeck rising to the cockpit (room for the knees), a low aft deck, a tilted wooden coaming
with a dark spray cover, a stitched seam down each deck's ridge, deck lines with toggles, a rolled bundle lashed behind the cockpit and a
few sewn patches. No paddle (the game has no paddling animation).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/kayak/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn as the other boats are (the game's textures tiled, ambient occlusion and grime in the vertex colours). Writes madbeep_kayak.mesh and
madbeep_kayak.material.

Game vehicle space (units of 10 cm, x across, y up, z forward): the physics box is 7 by 4 by 40, its bottom 1.5 under the water at rest, so
the water line is at y -0.5. The rider sits on the floor at SEAT (Kayak.cs's seat point, the hips 0.74 behind it in the kayak pose: poses/riders.py), the legs under
the foredeck.
"""
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (OUT_DIR, PICTURE, PREVIEW, B, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, picture, reset,  # noqa: E402
                             tiled_material, tube, write_tiled_materials)
from common.boatkit import render, render_setup, show_tints  # noqa: E402

WATER = -0.5
SEAT = (0.0, -1.0, -2.3)
# The frame's stations run from Z0 to Z1; the rake carries the stems past them, to about -19 and 20.
Z0, Z1, STATIONS = -17.6, 17.0, 41
HALF_BEAM, KEEL, SHEER = 3.7, -1.7, 0.9
# The cockpit's coaming: an ellipse in plan, its lip higher at the front.
COCKPIT_Z, COCKPIT_X, COCKPIT_LEN = -2.6, 2.1, 4.0
LIP_BACK, LIP_FRONT = 1.95, 2.85


def lerp(a, b, k):
    return a + (b - a) * k


def smooth(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def station(z):
    """The frame at z: -1 at the stern's end to 1 at the bow's."""
    return (z - (Z0 + Z1) / 2) / ((Z1 - Z0) / 2)


def deck_rise(z):
    """The deck ridge's height over the sheer: low aft, rising through the cockpit to its front, falling to the bow."""
    front, back = COCKPIT_Z + COCKPIT_LEN, COCKPIT_Z - COCKPIT_LEN
    if z >= front:
        return 0.2 + 1.5 * (1 - (z - front) / (Z1 - front))
    if z <= back:
        return 0.25 + 0.5 * (1 - (back - z) / (back - Z0))
    return lerp(0.75, 1.7, smooth((z - back) / (front - back)))


def section(z):
    """The section at z, round from the right gunwale: gunwale, chine, keel, chine, gunwale, deck stringer, ridge, deck stringer (x, y)."""
    t = station(z)
    b = HALF_BEAM * max(0.0, 1 - abs(t) ** 2.3) ** 0.8
    keel = KEEL + (1.3 if t > 0 else 1.0) * abs(t) ** 3
    sheer = SHEER + (1.6 if t > 0 else 1.0) * abs(t) ** 3
    chine = lerp(keel, sheer, 0.24)
    rise = deck_rise(z)
    # Flat under the spray cover, so the ridge does not come through it.
    ridge = rise * (0.82 if abs(z - COCKPIT_Z) < COCKPIT_LEN - 0.9 else 1.0)
    return [(b, sheer), (0.78 * b, chine), (0.0, keel), (-0.78 * b, chine), (-b, sheer),
            (-0.6 * b, sheer + 0.82 * rise), (0.0, sheer + ridge), (0.6 * b, sheer + 0.82 * rise)]


def rake(z, y):
    """The z of a point of the frame at z and height y: the ends lean out over the water."""
    t = station(z)
    lean = 0.7 * smooth((t - 0.45) / 0.55) if t > 0 else -0.5 * smooth((-t - 0.45) / 0.55)
    return z + lean * (y - KEEL)


def point(z, k, lift=0.0, out=0.0):
    """Point k of the section at z, lifted and moved out from the centreline."""
    x, y = section(z)[k % 8]
    return (x + math.copysign(out, x) if x else 0.0, y + lift, rake(z, y))


def zs():
    return [Z0 + (Z1 - Z0) * i / (STATIONS - 1) for i in range(STATIONS)]


def skin(m):
    """The hide: one strip of faces per strake between two stringers, each with its own points, so the stringers show as edges."""
    bm = bmesh.new()
    for k in range(8):
        rows = [(bm.verts.new(B(point(z, k))), bm.verts.new(B(point(z, k + 1)))) for z in zs()]
        for (a, b), (c, d) in zip(rows, rows[1:]):
            face = bm.faces.new((a, b, d, c))
            face.smooth = True
            # The bottom is tarred darker than the sides and the decks.
            face.material_index = 1 if k in (1, 2) else 0
            # Outward by hand: recalc_face_normals turns a nearly flat strip either way (Blender z is up, x across).
            face.normal_update()
            n, c = face.normal, face.calc_center_median()
            if (n.z if k >= 4 else -n.z if k in (1, 2) else n.x * c.x) < 0:
                face.normal_flip()
    ob = mesh_object("skin", bm, m["hide"])
    ob.data.materials.append(m["tar"])
    return ob


def patch(name, side, za, zb, sa, sb, mat):
    """A sewn patch on the side strake (side 1 right, -1 left) from za to zb, between sa and sb of the way from the chine to the gunwale."""
    bm = bmesh.new()
    g, c = (0, 1) if side > 0 else (4, 3)
    rows = []
    for i in range(5):
        z = lerp(za, zb, i / 4)
        row = []
        for s in (sa, (sa + sb) / 2, sb):
            (gx, gy, gz), (cx, cy, cz) = point(z, g, out=0.07), point(z, c, out=0.07)
            row.append(bm.verts.new(B((lerp(cx, gx, s), lerp(cy, gy, s), lerp(cz, gz, s)))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for j in range(2):
            bm.faces.new((a[j], a[j + 1], b[j + 1], b[j])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    mod = ob.modifiers.new("thick", "SOLIDIFY")
    mod.thickness, mod.offset = 0.1, 0
    return ob


def deck_line(name, z, mat, radius=0.07):
    """A line across the deck at z, from gunwale to gunwale over the ridge."""
    return tube(name, [point(z, k, lift=0.06) for k in (4, 5, 6, 7, 8)], radius, mat, sides=6)


def stem(name, z_end, z_in, mat):
    """A stem post: a board on the centreline from the keel to the deck at an end, standing proud of the hide."""
    way = 1 if z_end > z_in else -1
    pts = []
    for z, proud in ((z_end, 0.3), (z_in, 0.0)):
        for k, lift in ((2, -0.12), (6, 0.15)):
            x, y, zz = point(z, k, lift=lift)
            pts += [(s * 0.14, y, zz + way * proud) for s in (-1, 1)]
    return hull(name, pts, mat, 0.05)


def coaming_point(a, inset=0.0, drop=0.0):
    """A point of the coaming's lip at angle a round the cockpit (0 at the front), inset toward its middle and dropped."""
    k = 1 - inset
    z = COCKPIT_Z + COCKPIT_LEN * math.cos(a) * k
    lip = lerp(LIP_BACK, LIP_FRONT, (math.cos(a) * k + 1) / 2)
    return (COCKPIT_X * math.sin(a) * k, lip - drop, z)


def cockpit(m, add):
    """The coaming (the hide lapped up a bent wooden hoop) and the spray cover laced inside it, sagging a little."""
    n = 28
    angles = [2 * math.pi * i / n for i in range(n)]
    bm = bmesh.new()
    top = [bm.verts.new(B(coaming_point(a))) for a in angles]
    foot = [bm.verts.new(B(coaming_point(a, inset=-0.06, drop=1.6))) for a in angles]
    for i in range(n):
        bm.faces.new((top[i], top[(i + 1) % n], foot[(i + 1) % n], foot[i])).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add(mesh_object("coaming_wall", bm, m["hide"]))

    for name, radius, inset, drop, mat in (("lip", 0.16, 0.0, 0.0, m["wood"]), ("lacing", 0.06, -0.04, 0.34, m["rope"])):
        hoop = tube(name, [coaming_point(a, inset, drop) for a in angles], radius, mat, sides=8)
        hoop.data.splines[0].use_cyclic_u = True
        add(hoop)

    bm = bmesh.new()
    rings = [[bm.verts.new(B(coaming_point(a, inset, drop))) for a in angles] for inset, drop in ((0.04, 0.1), (0.4, 0.28), (0.75, 0.2))]
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])).smooth = True
    middle = bm.verts.new(B(coaming_point(0, inset=1.0, drop=0.16)))
    for i in range(n):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % n], middle)).smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add(mesh_object("cover", bm, m["cover"]))


def build(m):
    parts = []
    add = parts.append
    add(skin(m))
    add(stem("stem_bow", Z1, Z1 - 2.6, m["wood"]))
    add(stem("stem_stern", Z0, Z0 + 2.0, m["wood"]))
    cockpit(m, add)

    # The frame's gunwales showing through the hide, and the stitched seam down each deck's ridge.
    for side, k in ((1, 0), (-1, 4)):
        add(tube(f"gunwale{side}", [point(z, k, out=0.02) for z in zs()[1:-1]], 0.11, m["hide"], sides=6))
    front, back = COCKPIT_Z + COCKPIT_LEN, COCKPIT_Z - COCKPIT_LEN
    add(tube("seam_fore", [point(z, 6, lift=0.02) for z in zs() if z > front + 0.2], 0.06, m["rope"], sides=6))
    add(tube("seam_aft", [point(z, 6, lift=0.02) for z in zs() if z < back - 0.2], 0.06, m["rope"], sides=6))

    # Deck lines: three ahead of the cockpit, the first two joined by sliding toggles, and two behind it holding the bundle.
    for i, z in enumerate((3.4, 5.4, 11.5)):
        add(deck_line(f"line_fore{i}", z, m["strap"]))
    for i, side in enumerate((-1, 1)):
        x, y, z = point(4.4, 5 if side < 0 else 7, lift=0.14)
        add(cylinder(f"toggle{i}", (x * 0.8, y + 0.08, z), 0.13, 2.6, m["bone"], axis="z", segments=8, bevel=0.04))
    for i, z in enumerate((-8.3, -10.9)):
        add(deck_line(f"line_aft{i}", z, m["strap"]))
    # The bundle: a rolled hide across the aft deck under its own lashings, a peg through each end.
    y = point(-9.6, 6)[1]
    add(cylinder("bundle", (0, y + 0.62, -9.6), 0.68, 4.4, m["roll"], axis="x", segments=12, bevel=0.22))
    for i, x in enumerate((-1.3, 1.3)):
        add(tube(f"lash{i}", [(x, y + 0.62 + 0.72 * math.sin(a), -9.6 + 0.72 * math.cos(a)) for a in
                              [2 * math.pi * j / 10 for j in range(10)]], 0.06, m["rope"], sides=6))
        parts[-1].data.splines[0].use_cyclic_u = True

    add(patch("patch_r", 1, 6.5, 10.0, 0.25, 0.9, m["patch"]))
    add(patch("patch_l", -1, -13.0, -9.5, 0.1, 0.8, m["patch"]))
    add(patch("patch_l2", -1, 1.0, 3.2, 0.35, 0.95, m["roll"]))
    return parts


def grime(p):
    """The dirt (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.72 + 0.28 * max(0.0, min(1.0, (p[1] - WATER + 0.3) / 1.6))


def dummy():
    """A figure of boxes sitting on the floor at SEAT, for the preview."""
    mat = bpy.data.materials.new("dummy")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
    mat["tint"] = (1.0, 1.0, 1.0)
    x, y, z = SEAT
    parts = [box("torso", (-1.9, y, z - 1.2), (1.9, y + 6.0, z + 1.2), mat, 0.4), box("head", (-1.0, y + 6.4, z - 1.0), (1.0, y + 9.0, z + 1.0), mat, 0.5)]
    for side in (-1, 1):
        parts.append(box(f"arm{side}", (side * 2.0 - 0.5, y + 2.2, z - 0.5), (side * 2.0 + 0.5, y + 5.6, z + 3.4), mat, 0.3))
    return join("dummy", parts)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepKayak"
    leather = ("Leatheresque_DIF.dds", "Leatheresque_NML.dds")
    m = {
        "hide": tiled_material("Hide", leather[0], 14, leather[1], rough=0.75, tint=(1.0, 0.86, 0.66)),
        "tar": tiled_material("Tar", leather[0], 14, leather[1], rough=0.6, tint=(0.55, 0.46, 0.36)),
        "patch": tiled_material("Patch", leather[0], 6, leather[1], rough=0.8, tint=(0.62, 0.42, 0.3)),
        "roll": tiled_material("Roll", "Tiling_Cloth_diffuse.dds", 8, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.78, 0.66, 0.5)),
        "cover": tiled_material("Cover", "Tiling_Cloth_diffuse.dds", 6, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.3, 0.26, 0.22)),
        "wood": tiled_material("Wood", "OldTimber_DIF.dds", 10, "OldTimber_NML.dds", rough=0.8, tint=(1.0, 0.88, 0.7)),
        "bone": tiled_material("Bone", "OldTimber_DIF.dds", 10, "OldTimber_NML.dds", rough=0.6, tint=(1.0, 1.0, 0.92)),
        "strap": tiled_material("Strap", "leather.png", 6, own=True, rough=0.8, tint=(0.6, 0.55, 0.5)),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.9),
    }
    kayak = join("kayak", build(m))
    # blendkit's join leaves its smoothing in a modifier the export does not see: applied here (as the Fly's).
    for mod in list(kayak.modifiers):
        kayak.modifiers.remove(mod)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(50))
    bpy.ops.object.modifier_apply(modifier=kayak.modifiers[-1].name)
    bake_vertex_ao(kayak)
    used = export_tiled(kayak, prefix, os.path.join(OUT_DIR, "madbeep_kayak.mesh"), grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_kayak.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([kayak], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        cam.data.lens = 55
        rider = dummy()
        rider.hide_render = True
        render(cam, PREVIEW, [("", (22, 12, 34)), ("-rear", (-24, 13, -32)), ("-side", (-52, 3, 0)), ("-top", (0.01, 62, 0))])
        render(cam, PREVIEW, [("-cockpit", (9, 9, 8)), ("-bow", (9, 4, 27))], target=(0, 1.5, 0))
        rider.hide_render = False
        render(cam, PREVIEW, [("-rider", (20, 12, 16))], target=(0, 2, -2))


main()
