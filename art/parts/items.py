"""What the scripts of the loose parts share: a part set down on the origin, and the pictures of a set of them beside a standing figure (--preview)."""
import math

import bpy
from mathutils import Matrix, Vector

from common.blendkit import B, box, join


def settle(ob, scale):
    """Scales ob about the origin and moves it so that the middle of its underside is the origin (Blender's z is the game's y)."""
    me = ob.data
    me.transform(Matrix.Scale(scale, 4))
    xs, ys, zs = ([v.co[k] for v in me.vertices] for k in range(3))
    me.transform(Matrix.Translation(-Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))))
    me.update()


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
