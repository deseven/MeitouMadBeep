"""The icons of the game's own turrets that the mod offers as items (icons.GAME_TURRET_ICONS), which have no model of their own: each drawn
from the game's mesh of its gun with the game's texture, seen as the mod's guns are. Nothing of the game's goes into the mod but the pictures.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/guns/build_stock_turrets.py -- <textures dir> <out dir> --icons <dir>
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import blendkit as bk  # noqa: E402
from common import ogre_mesh  # noqa: E402
from common.icons import GAME_TURRET_ICONS, GUN_VIEW  # noqa: E402


def textured(name, texture):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(bk.game_texture(texture))
    image.image.alpha_mode = "CHANNEL_PACKED"
    bsdf = nodes.get("Principled BSDF")
    links.new(image.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Metallic"].default_value = 0.3
    return m


def game_mesh(name, texture):
    """The game's mesh in Blender space, every submesh in the one texture, with the mesh's own normals and texture coordinates."""
    verts, faces, normals, uvs = [], [], [], []
    for sub in ogre_mesh.read(bk.game_texture(name)):
        base = len(verts)
        verts += [bk.B(p) for p in sub.positions]
        normals += [bk.B(n) for n in sub.normals]
        uvs += [(u, 1 - v) for u, v in sub.uvs]
        faces += [tuple(base + i for i in t) for t in sub.triangles]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new()
    for loop in me.loops:
        layer.data[loop.index].uv = uvs[loop.vertex_index]
    me.normals_split_custom_set_from_vertices(normals)
    me.materials.append(textured(name, texture))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


bk.reset()
if not bk.ICON_DIR or not bk.KENSHI:
    raise SystemExit("needs KENSHI_PATH and --icons <dir>")
os.makedirs(bk.ICON_DIR, exist_ok=True)
for component, (width, height, mesh, texture) in GAME_TURRET_ICONS.items():
    bk.icon([game_mesh(mesh, texture)], os.path.join(bk.ICON_DIR, component + ".png"), width, height, GUN_VIEW)
