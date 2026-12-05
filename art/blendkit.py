"""Shared Blender helpers for the MadBeep art scripts (build_rat.py, build_kayak.py): primitives placed in the game's vehicle space, the
tiled materials, joining, UV unwrapping, the atlas bake (colour x ambient occlusion, shininess in alpha), the Ogre mesh export and the previews.

Game vehicle space: units of 10 cm, x across, y up, z forward; Blender gets (-x, z, y).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_assets import mesh_file, mesh_file_multi  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TEX_DIR, OUT_DIR = (ARGS + ["", ""])[:2]
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else None
BAKE = "--no-bake" not in ARGS
KENSHI = os.environ.get("KENSHI_PATH", "")


def B(p):
    """Game space to Blender space."""
    x, y, z = p
    return Vector((-x, z, y))


# --- scene --------------------------------------------------------------------------------------------------------------------------------

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name, texture, scale, rough=0.8, metal=0.0):
    """A material tiling texture over object coordinates by box projection (scale: units one tile covers)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    coords = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(os.path.join(TEX_DIR, texture))
    image.projection = "BOX"
    image.projection_blend = 0.25
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], image.inputs["Vector"])
    links.new(image.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


_GAME_FILES = {}


def game_texture(name):
    """The install's file of a game texture by its bare name (anywhere under data/), or None without KENSHI_PATH or the file."""
    if not _GAME_FILES and KENSHI:
        for root, _, files in os.walk(os.path.join(KENSHI, "data")):
            for f in files:
                _GAME_FILES.setdefault(f.lower(), os.path.join(root, f))
    return _GAME_FILES.get(name.lower())


def tiled_material(name, diffuse, tile, normal=None, own=False, rough=0.8, metal=0.0, bump=True, tint=(1.0, 1.0, 1.0)):
    """A material the game draws from tiling textures (no bake): diffuse (and normal) are the game's textures by bare name, or with own the
    mod's (art/textures, copied with a shininess alpha and, with bump, a normal map made from them on export); one tile covers tile units; tint
    multiplies its colour through the vertex colours (a shared texture darkened or coloured for this use, as the game's buildings do). The preview
    shows the texture box-projected when it can be read."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m["ogre_diffuse"], m["ogre_normal"], m["tile"], m["own"], m["gloss"] = diffuse, normal or "", tile, own, (1 - rough) * 0.8
    m["bump"] = bump
    m["tint"] = tint
    nodes, links = m.node_tree.nodes, m.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    path = os.path.join(TEX_DIR, diffuse) if own else game_texture(diffuse)
    if path and os.path.exists(path):
        coords, mapping, image = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping"), nodes.new("ShaderNodeTexImage")
        mapping.inputs["Scale"].default_value = (1 / tile, 1 / tile, 1 / tile)
        image.image = bpy.data.images.load(path)
        # The alpha is the shininess, not a coverage: the colour is shown as it is.
        image.image.alpha_mode = "CHANNEL_PACKED"
        image.projection, image.projection_blend = "BOX", 0.25
        links.new(coords.outputs["Object"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], image.inputs["Vector"])
        links.new(image.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def mesh_object(name, bm, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def box(name, lo, hi, mat, bevel=0.3):
    """An axis-aligned box from game corners lo..hi, its edges bevelled."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    a, b = B(lo), B(hi)
    centre, size = (a + b) / 2, Vector((abs(a.x - b.x), abs(a.y - b.y), abs(a.z - b.z)))
    for v in bm.verts:
        v.co = centre + Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z))
    ob = mesh_object(name, bm, mat)
    if bevel > 0:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return ob


def hull(name, points, mat, bevel=0.25):
    """The convex hull of game points (a wedge, a slanted panel), its edges bevelled."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(B(p))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    ob = mesh_object(name, bm, mat)
    if bevel > 0:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return ob


def strip(name, profile, x0, x1, thickness, mat):
    """A bent plate: the (y, z) profile swept across game x from x0 to x1, thickness downward, one bevelled hull per segment."""
    parts = []
    for i in range(len(profile) - 1):
        (y0, z0), (y1, z1) = profile[i], profile[i + 1]
        pts = [(x, y, z) for x in (x0, x1) for (y, z) in ((y0, z0), (y1, z1), (y0 - thickness, z0), (y1 - thickness, z1))]
        parts.append(hull(f"{name}{i}", pts, mat, 0.08))
    return parts


def tube(name, points, radius, mat, sides=8):
    """A pipe through game points (a cage bar, the exhaust), mitred at its corners."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = max(1, sides // 4 - 1)
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, p in enumerate(points):
        spline.points[i].co = (*B(p), 1)
    ob = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def cylinder(name, centre, radius, depth, mat, axis="x", segments=24, bevel=0.2):
    """A cylinder in game space along a game axis."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=radius, radius2=radius, depth=depth)
    ob = mesh_object(name, bm, mat)
    ob.location = B(centre)
    # Blender's cone runs along its z (game y); game x is Blender -x, game z is Blender y.
    ob.rotation_euler = {"x": (0, math.pi / 2, 0), "y": (0, 0, 0), "z": (math.pi / 2, 0, 0)}[axis]
    if bevel > 0:
        mod = ob.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
    return ob


def torus(name, centre, major, minor, mat, axis="x", segments=24):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=segments, minor_segments=10)
    ob = bpy.context.active_object
    ob.name = name
    ob.location = B(centre)
    ob.rotation_euler = {"x": (0, math.pi / 2, 0), "y": (0, 0, 0), "z": (math.pi / 2, 0, 0)}[axis]
    ob.data.materials.append(mat)
    return ob


# --- joining, UVs, baking -----------------------------------------------------------------------------------------------------------------

def stretch(parts, front_cut, front, rear_cut, rear, rigid_front=(), rigid_rear=()):
    """Lengthens a model of parts along game z: what lies ahead of front_cut moves front units forward, what lies behind rear_cut rear units
    back, a part spanning a cut is stretched across it (its modifiers applied first), and parts named with a prefix of rigid_front or rigid_rear
    move whole (a fender with its wheel); then all of it moves (rear - front) / 2 forward, so the length stays centred on the origin."""
    centre = (rear - front) / 2
    for ob in parts:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.convert(target="MESH")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        whole = front if ob.name.startswith(tuple(rigid_front)) else -rear if ob.name.startswith(tuple(rigid_rear)) else None
        for v in ob.data.vertices:
            z = v.co.y   # game z is Blender y
            move = whole if whole is not None else front if z > front_cut else -rear if z < rear_cut else 0.0
            v.co.y = z + move + centre

def join(name, parts, angle=35, weighted=True):
    """Joins parts into one mesh, smooth across edges flatter than angle degrees; with weighted its normals are weighted by face area, so a
    flat face stays flat up to its bevel instead of bending toward it (not for a model of thin tubes and plates without bevels)."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    ob = bpy.context.active_object
    ob.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    # The smoothing is a modifier the export does not read: applied here.
    bpy.ops.object.shade_auto_smooth(angle=math.radians(angle))
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[-1].name)
    if weighted:
        mod = ob.modifiers.new("weighted", "WEIGHTED_NORMAL")
        mod.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    return ob


def unwrap(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    ob.data.uv_layers.new(name="bake")
    ob.data.uv_layers.active = ob.data.uv_layers["bake"]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.006, scale_to_bounds=True)
    bpy.ops.uv.pack_islands(margin=0.004, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(ob, size, kind, samples):
    """Bakes kind ('DIFFUSE' colour or 'AO') of ob into a new image of size, returned as a float array (h, w, 4)."""
    image = bpy.data.images.new(f"{ob.name}_{kind}", size, size, float_buffer=True)
    for slot in ob.material_slots:
        nodes = slot.material.node_tree.nodes
        target = nodes.get("bake_target") or nodes.new("ShaderNodeTexImage")
        target.name = "bake_target"
        target.image = image
        nodes.active = target
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.render.bake.margin = 8
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type=kind)
    return np.array(image.pixels[:], dtype=np.float32).reshape(size, size, 4)


def write_png(path, rgba):
    size = rgba.shape[0]
    image = bpy.data.images.new(os.path.basename(path), size, size, alpha=True)
    image.pixels[:] = np.clip(rgba, 0, 1).ravel()
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()


def atlas(ob, size, path):
    """The baked atlas: the tiled materials' colour, darkened by ambient occlusion (a third of the light stays in the deepest crevice); its alpha
    is the shininess the game's object shader reads from a diffuse map's alpha (fcs.def), (1 - roughness) x 0.8: an opaque map shines like
    chrome."""
    colour = bake(ob, size, "DIFFUSE", 1)[..., :3]
    ao = bake(ob, size, "AO", 48)[..., :1]
    rough = bake(ob, size, "ROUGHNESS", 1)[..., :1]
    srgb = np.power(np.clip(colour, 0, 1), 1 / 2.2)
    write_png(path, np.concatenate([srgb * (0.35 + 0.65 * ao), (1 - rough) * 0.8], axis=2))


# --- export -------------------------------------------------------------------------------------------------------------------------------

def export(ob, material_name, path):
    """The object's triangles in game space, one vertex per distinct position, corner normal and bake UV (v flipped for Ogre)."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector for c in me.corner_normals]
    uv = me.uv_layers["bake"].data
    index, vertices, indices = {}, [], []
    for tri in me.loop_triangles:
        for loop in reversed(tri.loops):   # (-x, z, y) flips the handedness: reverse the winding
            p = me.vertices[me.loops[loop].vertex_index].co
            n = normals[loop]
            u = uv[loop].uv
            key = (round(p.x, 4), round(p.y, 4), round(p.z, 4), round(n.x, 3), round(n.y, 3), round(n.z, 3), round(u.x, 5), round(u.y, 5))
            if key not in index:
                index[key] = len(vertices)
                vertices.append(((-p.x, p.z, p.y), (-n.x, n.z, n.y), (u.x, 1 - u.y)))
            indices.append(index[key])
    if len(vertices) > 65535:
        raise SystemExit(f"{path}: {len(vertices)} vertices, more than 16-bit indices hold")
    with open(path, "wb") as f:
        f.write(mesh_file(material_name, vertices, indices))
    print(f"wrote {path}: {len(vertices)} vertices, {len(indices) // 3} triangles")


# --- tiled export (game textures, no bake) ------------------------------------------------------------------------------------------------

def project(p, n, tile):
    """The tiling UV of game point p on a face of game normal n: projected along the normal's largest axis, one tile per tile units, upright on
    walls (v down the wall, as an image runs)."""
    ax = max(range(3), key=lambda k: abs(n[k]))
    if ax == 0:
        u, v = p[2] * (1 if n[0] > 0 else -1), -p[1]
    elif ax == 2:
        u, v = p[0] * (-1 if n[2] > 0 else 1), -p[1]
    else:
        u, v = p[0], p[2]
    return u / tile, v / tile


def vary(ob, rng, shade=(0.85, 1.0)):
    """Marks every face of ob (before it is joined) with its own offset into its textures and a shade factor (face attributes uv_shift and
    shade_delta, read by export_tiled), so copies of one material do not look stamped from one mould."""
    me = ob.data
    shift = me.attributes.new("uv_shift", "FLOAT2", "FACE")
    delta = me.attributes.new("shade_delta", "FLOAT", "FACE")
    du, dv, k = rng.random(), rng.random(), rng.uniform(*shade) - 1
    for i in range(len(me.polygons)):
        shift.data[i].vector = (du, dv)
        delta.data[i].value = k


def bake_vertex_ao(ob, samples=48):
    """Ambient occlusion baked into the object's corner colours ("ao"), for the game to multiply the textures by (diffuse vertexcolour)."""
    me = ob.data
    attr = me.color_attributes.new("ao", "BYTE_COLOR", "CORNER")
    me.color_attributes.active_color = attr
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.render.bake.target = "VERTEX_COLORS"
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO")


def tangents(vertices, indices):
    """Per-vertex tangents (x, y, z, w) from the triangles' UVs: the u direction, made perpendicular to the normal; w the sign that makes
    w x normal cross tangent the v direction; each vertex's colour (its fourth field) kept."""
    tan = [[0.0] * 3 for _ in vertices]
    bit = [[0.0] * 3 for _ in vertices]
    for i in range(0, len(indices), 3):
        a, b, c = indices[i:i + 3]
        (p0, _, t0, _), (p1, _, t1, _), (p2, _, t2, _) = vertices[a], vertices[b], vertices[c]
        e1, e2 = [p1[k] - p0[k] for k in range(3)], [p2[k] - p0[k] for k in range(3)]
        du1, dv1, du2, dv2 = t1[0] - t0[0], t1[1] - t0[1], t2[0] - t0[0], t2[1] - t0[1]
        det = du1 * dv2 - du2 * dv1
        if abs(det) < 1e-12:
            continue
        r = 1 / det
        T = [(e1[k] * dv2 - e2[k] * dv1) * r for k in range(3)]
        Bv = [(e2[k] * du1 - e1[k] * du2) * r for k in range(3)]
        for j in (a, b, c):
            for k in range(3):
                tan[j][k] += T[k]
                bit[j][k] += Bv[k]
    out = []
    for (p, n, uv, c), t, bv in zip(vertices, tan, bit):
        d = sum(n[k] * t[k] for k in range(3))
        t = [t[k] - n[k] * d for k in range(3)]
        length = math.sqrt(sum(c * c for c in t)) or 1
        t = [c / length for c in t]
        cross = (n[1] * t[2] - n[2] * t[1], n[2] * t[0] - n[0] * t[2], n[0] * t[1] - n[1] * t[0])
        w = 1.0 if sum(cross[k] * bv[k] for k in range(3)) >= 0 else -1.0
        out.append((p, n, uv, (*t, w), c))
    return out


def export_tiled(ob, prefix, path, grime=None):
    """The object's triangles in game space, one submesh per material (named prefix + its name), each vertex with the tiling UV of its face
    (project), a tangent and its colour: the baked ambient occlusion (bake_vertex_ao) as 60 % light in the deepest crevice to full (full
    without one), times the material's tint, the face's shade (vary) and grime(p) (a game point's dirt factor, 1 clean; none without grime);
    returns the materials used."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector for c in me.corner_normals]
    ao = me.color_attributes.get("ao")
    shifts, deltas = me.attributes.get("uv_shift"), me.attributes.get("shade_delta")
    groups = {}
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat.name, ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        for loop in reversed(tri.loops):   # (-x, z, y) flips the handedness: reverse the winding
            co = me.vertices[me.loops[loop].vertex_index].co
            n = normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = project(p, face, mat["tile"])
            if shifts is not None:
                du, dv = shifts.data[tri.polygon_index].vector
                uv = (uv[0] + du, uv[1] + dv)
            shade = 1.0 if ao is None else 0.6 + 0.4 * ao.data[loop].color[0]
            shade *= 1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0)
            shade *= grime(p) if grime else 1
            colour = tuple(int(round(255 * min(1.0, shade * t))) for t in mat["tint"]) + (255,)
            key = (round(p[0], 4), round(p[1], 4), round(p[2], 4), round(nn[0], 3), round(nn[1], 3), round(nn[2], 3),
                   round(uv[0], 5), round(uv[1], 5), colour)
            if key not in index:
                index[key] = len(verts)
                verts.append((p, nn, uv, colour))
            idx.append(index[key])
    submeshes, used = [], []
    for name, (verts, idx, _) in groups.items():
        if len(verts) > 65535:
            raise SystemExit(f"{path}: {name} has {len(verts)} vertices, more than 16-bit indices hold")
        submeshes.append((prefix + name, tangents(verts, idx), idx))
        used.append(bpy.data.materials[name])
    with open(path, "wb") as f:
        f.write(mesh_file_multi(submeshes))
    print(f"wrote {path}: {sum(len(v) for _, v, _ in submeshes)} vertices in {len(submeshes)} submeshes")
    return used


OWN_PREFIX = "madbeep_"


def own_texture_name(source, gloss):
    """The file name (without extension) of a mod texture as the game gets it: shared by every vehicle and material that uses the same
    source with the same shininess, since only those two make the file (a tint goes through the vertex colours)."""
    return f"{OWN_PREFIX}{os.path.splitext(source)[0]}_g{round(gloss * 100):02d}"


def own_texture_files(mat, out_dir):
    """A mod texture of mat copied into out_dir with mat's shininess as its alpha, and a tangent-space normal map made from its brightness
    (a bump: brighter is higher) when mat has bump; returns the two file names (the second None without a bump)."""
    src = bpy.data.images.load(os.path.join(TEX_DIR, mat["ogre_diffuse"]))
    w, h = src.size
    rgba = np.array(src.pixels[:], dtype=np.float32).reshape(h, w, 4)
    rgba[..., 3] = mat["gloss"]
    base = own_texture_name(mat["ogre_diffuse"], mat["gloss"])
    write_png(os.path.join(out_dir, base + ".png"), rgba)
    if not mat["bump"]:
        return base + ".png", None
    height = rgba[..., :3].mean(axis=2) * 4.0
    dx = np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)
    dy = np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)
    n = np.stack([-dx, -dy, np.ones_like(height)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    normal = np.concatenate([n * 0.5 + 0.5, np.ones((h, w, 1), dtype=np.float32)], axis=2)
    write_png(os.path.join(out_dir, base + "_n.png"), normal)
    return base + ".png", base + "_n.png"


def write_tiled_materials(path, prefix, materials, out_dir):
    """The material script of the tiled materials: the vertex colours (the baked shading) multiplying the diffuse, a diffuse and, when it has
    one, a normal texture unit (the game's by bare name, or the mod's own written by own_texture_files)."""
    blocks, seen = [], set()
    for m in materials:
        if m.name in seen:
            continue
        seen.add(m.name)
        diffuse, normal = own_texture_files(m, out_dir) if m["own"] else (m["ogre_diffuse"], m["ogre_normal"])
        units = f"            texture_unit diffuse\n            {{\n                texture {diffuse}\n            }}\n"
        if normal:
            units += f"            texture_unit normal\n            {{\n                texture {normal}\n            }}\n"
        pass_body = "            diffuse vertexcolour\n" + units
        blocks.append(f"material {prefix}{m.name}\n{{\n    technique\n    {{\n        pass\n        {{\n{pass_body}        }}\n    }}\n}}\n")
    with open(path, "w") as f:
        f.write("\n".join(blocks))
    print(f"wrote {path}: {len(blocks)} materials")


def preview(objects, path, scale=1.0):
    """Quick Workbench renders from the front and the rear three-quarter (path and path with -rear), textured by the bake when there is one;
    the camera stands scale times as far for a bigger vehicle."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE" if BAKE else "RANDOM"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 900
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    cam.data.clip_end = 1000 * scale
    scene.camera = cam
    for eye, out in (((30, 22, 42), path), ((-32, 20, -38), path.replace(".png", "-rear.png"))):
        cam.location = B(tuple(c * scale for c in eye))
        cam.rotation_euler = (Vector((0, 0, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)



def write_material(path, entries):
    """The material script naming each material's atlas."""
    with open(path, "w") as f:
        for name, texture in entries:
            f.write(f"material {name}\n{{\n    technique\n    {{\n        pass\n        {{\n            texture_unit diffuse\n            {{\n"
                    f"                texture {texture}\n            }}\n        }}\n    }}\n}}\n\n")


def show_baked(ob, texture):
    """Gives ob a plain material of its baked atlas, for the preview."""
    show = bpy.data.materials.new(ob.name + "_show")
    show.use_nodes = True
    node = show.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(os.path.join(OUT_DIR, texture))
    show.node_tree.links.new(node.outputs["Color"], show.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    ob.data.materials.clear()
    ob.data.materials.append(show)
