"""Builds the shared tyre catalogue's wheels in Blender (headless): one complete wheel (tyre, rim and hub) of each type, modelled at a unit size
the framework scales per axis to each vehicle's wheel, the sets' loose items and their icons.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/parts/running/build_tyres.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

The unit: every mesh is centred on the origin (the hub), its axle along game x, its outer face toward +x (a left wheel is the same mesh turned
by pi about y). A wheel's tyre reaches exactly 1 from the axle and its whole width along the axle (tyre, rim, hub and nuts) is exactly 1, from
x -0.5 to 0.5: scaled by its Radius across y and z and by its Width along x it fits that wheel. Details on the faces (nuts, holes) lie in the
y-z plane, so they stay round under any width; the tread is made to read under a width of about 0.3 (a motorcycle's) to 2 (a balloon tyre).
Writes madbeep_tyre_allterrain.mesh (staggered blocks; the stock tyre),
madbeep_tyre_offroad.mesh (deep mud lugs wrapping down the sidewalls, a beadlock rim), madbeep_tyre_paddle.mesh (a smooth sand carcass
with tall paddles across it), madbeep_tyre_balloon.mesh (a fat low-pressure tyre with bulging sidewalls, shallow bars, a small rim deep
inside), each one's twin for a truck's dual wheels (madbeep_tyre_<type>_twin.mesh: two of it in the same unit); the loose items' madbeep_tyre_<type>_item.mesh (allterrain, offroad, paddle, balloon, track), each a single wheel at a real
size (ITEMS), since an item's mesh lies on the ground unscaled; and madbeep_tyres.material.

The track unit has no unit mesh: it comes in the light cars' size only (for the Geep and the Puma), so its meshes stay
vehicles/geep/build.py's madbeep_track_*.mesh. Its model here (the same wheels and belt; TRACK_WHEELS in a unit of the hub's height over the sole
and of the belt's width) is only drawn at that size, for the tracks' loose item (madbeep_tyre_track_item.mesh: frame, wheels and belt in
one) and icons.

--icons draws the catalogue's icons (each set as one of its wheels at its usual proportion, or one track unit, in three sizes; the Foxhound's
pairs as one narrow wheel lying down) into <dir>/<component id>.png; they are drawn here, not through icons.py, since an icon shows a wheel
scaled and placed as the framework does.

The wheels are made in tyrekit.py at MODEL times the unit, then scaled down before export. The textures tile in the unit (a wheel of about 0.4 m
radius shows them at the vehicles' scale).
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import (B, ICON_DIR, OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, icon, join, reset, tiled_material, tint_for_render, vary,  # noqa: E402
                             write_tiled_materials)
from parts.running.tyrekit import (MODEL, TRACK_LINKS, TRACK_WHEELS, belt_points, build_allterrain, build_balloon, build_offroad, build_paddle,  # noqa: E402
                                   build_track_frame, build_track_link, track_disc)

# --- output -------------------------------------------------------------------------------------------------------------------------------

WHEELS = ("allterrain", "offroad", "paddle", "balloon")
# The icons' and the preview's proportions (width over radius) of each type as the vehicles mostly fit it.
SHAPE = {"allterrain": 0.65, "offroad": 0.75, "paddle": 0.75, "balloon": 1.15, "track": 0.6}
# The loose items' sizes (radius, width; game units): a light car's wheel, a balloon tyre, the light cars' track unit.
ITEMS = {"allterrain": (4, 3), "offroad": (4, 3), "paddle": (4, 3), "balloon": (5, 5), "track": (5.2, 3)}
# The sets' icons: the catalogue's sizes and their footprints (cells); the Foxhound's pairs, narrow.
SIZES = (("small", 6), ("medium", 8), ("large", 12))
ICON_TYPES = {"allterrain": "allterrain", "offroad": "offroad", "paddle": "paddle", "balloon": "balloon", "tracks": "track"}
BIKE = {"allterrain": "allterrain", "offroad": "offroad", "paddle": "paddle"}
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
    # The game's gate texture is a little green: the tints take that out.
    # Tiles in the unit: a quarter of the vehicles' wheels' tiles in game units (their wheels are about 4 in radius).
    m = {
        "rubber": tiled_material("Rubber", "rubber.png", 1.25, own=True, rough=0.95, tint=(0.72, 0.68, 0.63)),
        "smooth": tiled_material("Smooth", gate[0], 1.5, gate[1], rough=0.95, tint=(0.185, 0.153, 0.142)),
        "rim": tiled_material("Rim", gate[0], 1.25, gate[1], rough=0.5, metal=0.6, tint=(0.57, 0.465, 0.41)),
        "steel": tiled_material("Steel", gate[0], 2.0, gate[1], rough=0.5, metal=0.6, tint=(0.61, 0.50, 0.44)),
        "dark": tiled_material("Dark", gate[0], 1.5, gate[1], rough=0.55, metal=0.5, tint=(0.44, 0.37, 0.34)),
        "patch": tiled_material("Patch", "armour.png", 1.3, own=True, rough=0.95, tint=(0.56, 0.48, 0.41)),
        "paint": tiled_material("Paint", "armour.png", 2.2, own=True, rough=0.95, tint=(0.68, 0.56, 0.44)),
    }
    builds = {"allterrain": build_allterrain, "offroad": build_offroad, "paddle": build_paddle, "balloon": build_balloon,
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


if __name__ == "__main__":
    main()
