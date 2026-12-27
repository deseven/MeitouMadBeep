"""Shared Blender helpers for the MadBeep art scripts (build_rat.py, build_kayak.py): primitives placed in the game's vehicle space, the
tiled materials, joining, UV unwrapping, the atlas bake (colour x ambient occlusion, shininess in alpha), the Ogre mesh export, the previews and the vehicles' pictures.

Game vehicle space: units of 10 cm, x across, y up, z forward; Blender gets (-x, z, y).
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from icons import COMPONENT_ICONS, COMPONENT_VIEWS  # noqa: E402
from make_assets import mesh_file, mesh_file_multi  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TEX_DIR, OUT_DIR = (ARGS + ["", ""])[:2]
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else None
PICTURE = ARGS[ARGS.index("--picture") + 1] if "--picture" in ARGS else None
ICON_DIR = ARGS[ARGS.index("--icons") + 1] if "--icons" in ARGS else None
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


def steering_wheel(add, seat, radius, minor, mat, column_mat, dash_z, column_radius=0.22, spokes=3, spoke_mat=None, spoke_angle=90,
                   boss_mat=None):
    """A steering wheel where the driving pose holds it for the driver on `seat` (the seat's point: build_poses.wheel), its top leaning
    toward the nose, on a column along its axis from the dash (at `dash_z`, ahead of it); `spokes` spokes from `spoke_angle` (degrees, 90 the
    top) round, a boss on the hub if `boss_mat`."""
    from build_poses import WHEEL_TILT, wheel
    hub, normal, up = wheel(seat, radius)
    reach = (dash_z - hub[2]) / -normal[2]
    add(tube("column", [tuple(h - reach * n for h, n in zip(hub, normal)), hub], column_radius, column_mat, sides=6))
    steer = torus("steer", hub, radius, minor, mat, axis="z", segments=20)
    steer.rotation_euler = (math.radians(90 - WHEEL_TILT), 0, 0)
    add(steer)
    for i in range(spokes):
        a = math.radians(spoke_angle + 360 / spokes * i)
        r = radius - minor
        end = (hub[0] + math.cos(a) * r, hub[1] + math.sin(a) * r * up[1], hub[2] + math.sin(a) * r * up[2])
        add(tube(f"spoke{i}", [hub, end], minor * 0.5, spoke_mat or mat, sides=4))
    if boss_mat is not None:
        boss = cylinder("steer_boss", hub, 0.4, 0.3, boss_mat, axis="z", segments=8, bevel=0.05)
        boss.rotation_euler = steer.rotation_euler
        add(boss)


def placed(ob, at, rotation=(0, 0, 0)):
    """A copy of ob (sharing its mesh) at a game point: a wheel or a rotor where the game puts it, for the previews and the picture."""
    copy = ob.copy()
    copy.location, copy.rotation_euler = B(at), rotation
    bpy.context.collection.objects.link(copy)
    return copy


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


# The subfolder of the mod folder (OUT_DIR) each kind of file the scripts write goes into: the game finds them by bare name in any of them.
MOD_SUBFOLDERS = {".mesh": "meshes", ".material": "materials", ".png": "textures"}


def mod_file(path):
    """path moved into its kind's subfolder (MOD_SUBFOLDERS) when it names a file directly in the mod folder, the folder made; else path."""
    folder, name = os.path.split(os.path.abspath(path))
    sub = MOD_SUBFOLDERS.get(os.path.splitext(name)[1].lower())
    if not OUT_DIR or sub is None or folder != os.path.abspath(OUT_DIR):
        return path
    os.makedirs(os.path.join(folder, sub), exist_ok=True)
    return os.path.join(folder, sub, name)


def write_png(path, rgba):
    path = mod_file(path)
    height, width = rgba.shape[:2]
    image = bpy.data.images.new(os.path.basename(path), width, height, alpha=True)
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
        for loop in tri.loops:   # (-x, z, y) is a turn, not a mirror: the winding stays, counter-clockwise seen from outside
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
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file(material_name, vertices, indices))
    print(f"wrote {path}: {len(vertices)} vertices, {len(indices) // 3} triangles")
    icons_due(ob, path)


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
    without one), times the material's tint, the face's shade (vary) and grime(p) (a game point's dirt factor, 1 clean; none without grime; or
    grime(p, the material's name) giving a factor each of red, green and blue: formkit.stain); returns the materials used."""
    me = ob.data
    me.calc_loop_triangles()
    normals = [c.vector for c in me.corner_normals]
    ao = me.color_attributes.get("ao")
    shifts, deltas = me.attributes.get("uv_shift"), me.attributes.get("shade_delta")
    # A part's own tiling UVs (boatkit.own_uvs: x, y the UV, z 1 where set) instead of the projection.
    own = me.attributes.get("uv_own")
    groups = {}
    for tri in me.loop_triangles:
        mat = ob.material_slots[tri.material_index].material
        verts, idx, index = groups.setdefault(mat.name, ([], [], {}))
        fn = tri.normal
        face = (-fn.x, fn.z, fn.y)
        # A sliver whose normals point away from its winding (a bevel or a torn edge turned over) gets its own flat normal.
        over = sum((normals[i] for i in tri.loops), Vector()).dot(fn) <= 0.02
        for loop in tri.loops:   # (-x, z, y) is a turn, not a mirror: the winding stays, counter-clockwise seen from outside
            co = me.vertices[me.loops[loop].vertex_index].co
            n = fn if over else normals[loop]
            p, nn = (-co.x, co.z, co.y), (-n.x, n.z, n.y)
            uv = project(p, face, mat["tile"])
            if own is not None and own.data[loop].vector[2] > 0.5:
                uv = tuple(own.data[loop].vector[:2])
            if shifts is not None:
                du, dv = shifts.data[tri.polygon_index].vector
                uv = (uv[0] + du, uv[1] + dv)
            shade = 1.0 if ao is None else 0.6 + 0.4 * ao.data[loop].color[0]
            shade *= 1 + (deltas.data[tri.polygon_index].value if deltas is not None else 0)
            dirt = 1 if not grime else grime(p, mat.name) if grime.__code__.co_argcount == 2 else grime(p)
            colour = tuple(int(round(255 * min(1.0, shade * t * d))) for t, d in zip(mat["tint"], dirt if isinstance(dirt, tuple) else (dirt,) * 3)) + (255,)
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
    path = mod_file(path)
    with open(path, "wb") as f:
        f.write(mesh_file_multi(submeshes))
    print(f"wrote {path}: {sum(len(v) for _, v, _ in submeshes)} vertices in {len(submeshes)} submeshes")
    icons_due(ob, path)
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
    path = mod_file(path)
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


# The picture's lines, and its fill: a middle tone, lighter than a dark panel and darker than a light one.
INK, FILL = np.array((0.89, 0.86, 0.81), dtype=np.float32), np.array((0.42, 0.38, 0.33), dtype=np.float32)


def suspension_frame(axles):
    """A plain suspension for the picture alone, which the game draws from its slot and no mesh shows from above: for each axle (z, half
    span, y: its wheels' inner faces and its height) a beam across and a coil spring standing on each end of it."""
    mat = bpy.data.materials.get("picture_frame") or bpy.data.materials.new("picture_frame")
    parts = []
    for i, (z, half, y) in enumerate(axles):
        parts.append(box(f"frame_beam{i}", (-half, y - 0.4, z - 0.4), (half, y + 0.4, z + 0.4), mat, bevel=0))
        # A coil as wide as a light car's, or a tenth of the span on a large vehicle, so it shows at the picture's scale.
        coil = max(1.4, half / 10)
        for side in (-1, 1):
            parts.append(cylinder(f"frame_coil{i}{side}", (side * (half - coil - 0.2), y + 1.4, z), coil, 2.8, mat, axis="y", segments=16, bevel=0))
    return join("suspension_frame", parts, weighted=False)


# Dashes of what the picture shows through the body (pixels at twice the picture's size).
DASH, GAP = 10, 7


def picture(objects, path, copies=(), margin=0.04, size=512, fill=0.45, crease=120, beneath=()):
    """The vehicle's picture for its window: a line drawing of objects and copies (the vehicle as it stands with its stock parts; copies are
    the placed ones made for it, removed afterwards) seen from straight above, the nose up and its right side (game -x) to the right, in light ink over a thin fill of the outline (fill its opacity) on a transparent ground. It covers a
    rectangle centred on the origin, the objects' reach across and along plus margin, rounded up to whole units and printed (the vehicle's
    definition has the same two numbers): a point (u, v) of the picture is x = (0.5 - u) * width, z = (0.5 - v) * length. Its long side is
    size pixels; edges bent more sharply than crease degrees (Freestyle's angle between the faces) are drawn. What beneath holds (a
    suspension_frame) is also drawn where the body hides it, in thinner dashed lines; it does not widen the picture."""
    scene = bpy.data.scenes.new("picture")
    reach = np.zeros(3)
    for ob in (*objects, *copies):
        scene.collection.objects.link(ob)
        co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
        ob.data.vertices.foreach_get("co", co)
        # A copy just placed has no world matrix yet: its own is used.
        reach = np.maximum(reach, np.abs(co.reshape(-1, 3) @ np.array(ob.matrix_basis.to_3x3()).T + np.array(ob.location)).max(axis=0))
    hidden = bpy.data.collections.new("picture_beneath")
    scene.collection.children.link(hidden)
    for ob in beneath:
        hidden.objects.link(ob)
    top = reach[2]
    width, length = (math.ceil(2 * side * (1 + margin)) for side in reach[:2])
    # Rendered at twice the size and averaged down: Freestyle's own lines are a little rough.
    px = 2 * size / max(width, length)
    scene.render.resolution_x, scene.render.resolution_y = (2 * round(side * px / 2) for side in (width, length))
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    cam = bpy.data.objects.new("picture_cam", bpy.data.cameras.new("picture_cam"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", max(width, length), 10000
    cam.location = (0, 0, top + 100)
    scene.camera = cam

    # Black bodies with white lines: the alpha is the outline's fill, the brightness the lines.
    black = bpy.data.materials.new("picture_fill")
    black.use_nodes = True
    black.node_tree.nodes.clear()
    out, emission = black.node_tree.nodes.new("ShaderNodeOutputMaterial"), black.node_tree.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (0, 0, 0, 1)
    black.node_tree.links.new(emission.outputs["Emission"], out.inputs["Surface"])
    layer = scene.view_layers[0]
    layer.material_override = black
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    for name, thickness, kinds in (("outline", 4.4, ("external_contour",)), ("inner", 2.6, ("silhouette", "border", "crease"))):
        lines = layer.freestyle_settings.linesets.new(name)
        for kind in ("silhouette", "border", "crease", "external_contour", "contour", "edge_mark", "material_boundary"):
            setattr(lines, "select_" + kind, kind in kinds)
        lines.linestyle.color, lines.linestyle.thickness = (1, 1, 1), thickness
    if beneath:
        lines = layer.freestyle_settings.linesets.new("beneath")
        for kind in ("silhouette", "border", "crease", "external_contour", "contour", "edge_mark", "material_boundary"):
            setattr(lines, "select_" + kind, kind in ("silhouette", "border", "crease", "external_contour"))
        lines.select_by_visibility, lines.visibility = True, "HIDDEN"
        lines.select_by_collection, lines.collection = True, hidden
        lines.linestyle.color, lines.linestyle.thickness = (1, 1, 1), 3.0
        lines.linestyle.use_dashed_line, lines.linestyle.dash1, lines.linestyle.gap1 = True, DASH, GAP
    layer.freestyle_settings.crease_angle = math.radians(crease)

    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)
    image = bpy.data.images.load(path)
    image.colorspace_settings.name = "Non-Color"
    w, h = image.size
    raw = np.array(image.pixels[:], dtype=np.float32).reshape(h // 2, 2, w // 2, 2, 4).mean(axis=(1, 3))
    line = (raw[..., 3] * raw[..., :3].max(axis=2))[..., None]
    body = fill * raw[..., 3:] * (1 - line)
    alpha = line + body
    write_png(path, np.concatenate([(line * INK + body * FILL) / np.maximum(alpha, 1e-6), alpha], axis=2))
    bpy.data.scenes.remove(scene)
    for ob in (*copies, *beneath):
        bpy.data.objects.remove(ob)
    bpy.data.collections.remove(hidden)
    print(f"picture {os.path.basename(path)}: {width} x {length} units")


# --- component icons -----------------------------------------------------------------------------------------------------------------------

# Pixels of an icon per inventory cell (what the game draws its own at) and how much of the picture the item fills.
ICON_CELL, ICON_FILL = 50, 0.92
# Where the camera may stand: degrees round the item (0 looks along its width from its left, 90 from ahead), degrees up from level, and
# how much worse than a three-quarter view from a little above it counts when its outline fits the footprint no better.
ICON_VIEWS = ((35, 28, 0), (125, 28, 0), (90, 28, 0.1), (0, 28, 0.1), (35, 55, 0.15), (125, 55, 0.15), (90, 55, 0.25), (0, 55, 0.25))

_EXPORTED, _DRAWN = {}, set()


def icons_due(ob, path):
    """With --icons: remembers the object exported as path and draws the icon of every component (icons.py) whose meshes are now all
    exported, into the icons folder as <component id>.png."""
    if not ICON_DIR:
        return
    _EXPORTED[os.path.basename(path)] = ob
    for component, (width, height, meshes) in COMPONENT_ICONS.items():
        if component not in _DRAWN and os.path.basename(path) in meshes and all(m in _EXPORTED for m in meshes):
            _DRAWN.add(component)
            os.makedirs(ICON_DIR, exist_ok=True)
            icon([_EXPORTED[m] for m in meshes], os.path.join(ICON_DIR, component + ".png"), width, height,
                 COMPONENT_VIEWS.get(component, ICON_VIEWS))


def tint_for_render(m):
    """Puts a tiled material's tint, which the game gets through the vertex colours, into its nodes, so a render shows it."""
    if m.get("tint") is None or m.get("tint_shown"):
        return
    m["tint_shown"] = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    base = nodes.get("Principled BSDF").inputs["Base Color"]
    if not base.is_linked:
        base.default_value = (*m["tint"], 1)
        return
    source = base.links[0].from_socket
    times = nodes.new("ShaderNodeVectorMath")
    times.operation = "MULTIPLY"
    times.inputs[1].default_value = tuple(m["tint"])
    links.new(source, times.inputs[0])
    links.new(times.outputs["Vector"], base)


def icon(objects, path, width, height, views=ICON_VIEWS):
    """A component's icon for the inventory: objects alone, wherever they stand in the vehicle's space, with their materials on a
    transparent ground, upright, lit from the camera as the game lights its own item icons. The picture is width by height cells and the
    item fills it: of the views given (ICON_VIEWS), the one whose outline is nearest the footprint's proportion is taken."""
    scene = bpy.data.scenes.new("icon")
    points = []
    for ob in objects:
        scene.collection.objects.link(ob)
        co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
        ob.data.vertices.foreach_get("co", co)
        points.append(co.reshape(-1, 3) @ np.array(ob.matrix_basis.to_3x3()).T + np.array(ob.location))
        for slot in ob.material_slots:
            tint_for_render(slot.material)
    points = np.concatenate(points)

    best = None
    for turn, up, worse in views:
        a, e = math.radians(turn), math.radians(up)
        toward = np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
        across = np.cross((0, 0, 1), toward)
        across /= np.linalg.norm(across)
        along = np.cross(toward, across)
        u, v = points @ across, points @ along
        reach = np.array((u.max() - u.min(), v.max() - v.min()))
        miss = abs(math.log((reach[0] / max(reach[1], 1e-6)) / (width / height))) + worse
        if best is None or miss < best[0] - 1e-6:
            best = (miss, across, along, toward, reach, np.array(((u.max() + u.min()) / 2, (v.max() + v.min()) / 2)), (points @ toward).max())
    _, across, along, toward, reach, middle, front = best

    scene.render.resolution_x, scene.render.resolution_y = width * ICON_CELL, height * ICON_CELL
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("icon_world")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

    turned = Matrix((across, along, toward)).transposed().to_euler()
    at = Vector(across * middle[0] + along * middle[1] + toward * (front + 100))
    cam = bpy.data.objects.new("icon_cam", bpy.data.cameras.new("icon_cam"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.clip_end = "ORTHO", 100000
    # The scale is the picture's longer side in units.
    cam.data.ortho_scale = max(reach[0] / width, reach[1] / height) / ICON_FILL * max(width, height)
    cam.location, cam.rotation_euler = at, turned
    scene.camera = cam
    lamp = bpy.data.objects.new("icon_lamp", bpy.data.lights.new("icon_lamp", "SUN"))
    lamp.data.energy, lamp.data.angle = 3.0, math.radians(20)
    scene.collection.objects.link(lamp)
    lamp.location, lamp.rotation_euler = at, turned

    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=scene.name)
    for ob in (cam, lamp):
        bpy.data.objects.remove(ob)
    bpy.data.worlds.remove(scene.world)
    bpy.data.scenes.remove(scene)
    print(f"icon {os.path.basename(path)}: {width} x {height} cells")


def write_material(path, entries):
    """The material script naming each material's atlas."""
    path = mod_file(path)
    with open(path, "w") as f:
        for name, texture in entries:
            f.write(f"material {name}\n{{\n    technique\n    {{\n        pass\n        {{\n            texture_unit diffuse\n            {{\n"
                    f"                texture {texture}\n            }}\n        }}\n    }}\n}}\n\n")


def show_baked(ob, texture):
    """Gives ob a plain material of its baked atlas, for the preview."""
    show = bpy.data.materials.new(ob.name + "_show")
    show.use_nodes = True
    node = show.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(mod_file(os.path.join(OUT_DIR, texture)))
    show.node_tree.links.new(node.outputs["Color"], show.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    ob.data.materials.clear()
    ob.data.materials.append(show)
