"""Builds the engines as items in Blender (headless) and writes their meshes: each engine standing alone (enginekit's look of it).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_engines.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]
        [--only <id>,<id>...]

Drawn as the vehicles are (blendkit's tiled export: the game's textures tiled over the parts, ambient occlusion in the vertex colours).
Writes madbeep_engine_<id>.mesh for every engine of enginekit.ENGINES (its origin the middle of its underside, its front, where it has
one, toward +z) and madbeep_engines.material. --preview renders every engine beside a standing figure (17 units tall) (path with -<id>),
and all of them in a row (path); --icons draws the engines' icons (icons.py); --only builds just the engines named (for looking at them:
the material script then lacks the others'). build_upgrades.py renders its previews with render_preview.
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit as ek  # noqa: E402
from blendkit import ARGS, OUT_DIR, PREVIEW, B, bake_vertex_ao, box, export_tiled, join, reset, tint_for_render, write_tiled_materials  # noqa: E402

ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else None


def figure(at, mat):
    """A standing figure of boxes for the preview, its feet at at: 17 tall."""
    x, y, z = at
    return join("figure", [box("legs", (x - 1.6, y, z - 1.0), (x + 1.6, y + 8.5, z + 1.0), mat, 0.3),
                           box("torso", (x - 2.0, y + 8.5, z - 1.2), (x + 2.0, y + 14.5, z + 1.2), mat, 0.4),
                           box("head", (x - 1.0, y + 14.8, z - 1.0), (x + 1.0, y + 17.2, z + 1.0), mat, 0.4)])


def reach(ob):
    xs = [v.co for v in ob.data.vertices]
    lo = [min(-c.x for c in xs), min(c.z for c in xs), min(c.y for c in xs)]
    hi = [max(-c.x for c in xs), max(c.z for c in xs), max(c.y for c in xs)]
    return lo, hi


def render_preview(path, items):
    """Each (name, object) of items beside the figure from two sides (path with -<name>, -<name>-back), then all of them in a row (path)."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1200, 900
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=2000, location=(0, 0, -0.01))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.clip_end = 3000
    scene.camera = cam
    grey = bpy.data.materials.new("dummy")
    grey.diffuse_color = (0.5, 0.55, 0.6, 1)
    shown = items
    for name, ob in shown:
        lo, hi = reach(ob)
        size = max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], 6.0)
        print(f"ITEM {name}: x {lo[0]:.1f}..{hi[0]:.1f}, y {lo[1]:.1f}..{hi[1]:.1f}, z {lo[2]:.1f}..{hi[2]:.1f}")
        man = figure((hi[0] + 3.0, 0, 0), grey)
        for other in bpy.data.objects:
            if other.type == "MESH" and other.name not in ("Plane",):
                other.hide_render = other not in (ob, man)
        for suffix, eye in (("", (1.1, 0.8, 1.3)), ("-back", (-1.2, 0.9, -1.2))):
            cam.data.lens = 40
            target = B((0, (hi[1] + lo[1]) / 2, 0))
            cam.location = B(tuple(c * size * 1.3 for c in eye)) + target * 0.5
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = path.replace(".png", f"-{name}{suffix}.png")
            bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(man)
    # All of them in a row, each moved along x.
    x = 0.0
    for name, ob in shown:
        lo, hi = reach(ob)
        ob.location = B((x - lo[0], 0, 0))
        ob.hide_render = False
        x += hi[0] - lo[0] + 2.0
    man = figure((x + 2.0, 0, 0), grey)
    man.hide_render = False
    mid = B(((x + 4) / 2, 4, 0))
    cam.data.lens = 35
    cam.location = mid + B((0, 0.45 * x, 0.9 * x))
    cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = 2400, 900
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    used, items = [], []
    for name in ek.ENGINES:
        if ONLY and name not in ONLY:
            continue
        parts = []
        ek.build(ek.Place(parts.append, m, tag=name), name)
        ob = join(name, parts)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, "MadBeepEngine", os.path.join(OUT_DIR, f"madbeep_engine_{name}.mesh")))
        items.append((name, ob))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_engines.material"), "MadBeepEngine", used, OUT_DIR)
    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, items)


if __name__ == "__main__":
    main()
