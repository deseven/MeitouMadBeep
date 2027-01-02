"""The Hog's preview: lights, views, the running gears set under it with their belts."""
import math

import bpy

from common.blendkit import B
from vehicles.hog.form import (BOGIE_RADIUS, BOGIE_Y, FRONT_Z, FULL_IDLER, FULL_LINKS, FULL_ROADS, FULL_SPROCKET, GROUND, HALF_IDLER, HALF_LINKS, HALF_ROADS,
                               HALF_SPROCKET, IDLER_RADIUS, ROAD_RADIUS, ROAD_Y, SPROCKET_RADIUS, TRACK_X, WHEEL_X, WHEEL_Y)

VIEWS = (((64, 26, 78), ""), ((-68, 30, -74), "-rear"), ((-95, 4, 0), "-side"))


def render_setup():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 900
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=900, location=B((0, GROUND, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    scene.camera = cam


def render(path, views):
    scene = bpy.context.scene
    cam = scene.camera
    for eye, suffix in views:
        cam.location = B(eye)
        cam.rotation_euler = (B((0, 3, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def place(ob, at, turn=0.0):
    """A linked copy of ob at game point at, turned about the game's x (for the preview's belt)."""
    copy = ob.copy()
    copy.data = ob.data
    copy.location = B(at)
    copy.rotation_euler = (turn, 0, 0)
    bpy.context.collection.objects.link(copy)
    return copy


def belt_line(wheels, count):
    """count points evenly along the belt round wheels ((z, y, radius), any order round the loop), as the game runs it (the outer tangents
    and the arcs between them): each (z, y, outward (z, y))."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(wheels, wheels[1:] + wheels[:1]))
    if area < 0:
        wheels = wheels[::-1]

    def outside(a, b):
        wz, wy = b[0] - a[0], b[1] - a[1]
        apart = math.hypot(wz, wy)
        wz, wy = wz / apart, wy / apart
        lean = max(-1.0, min(1.0, (a[2] - b[2]) / apart))
        s = math.sqrt(1 - lean * lean)
        return (wz * lean + wy * s, wy * lean - wz * s)

    n = len(wheels)
    outs = [outside(wheels[i], wheels[(i + 1) % n]) for i in range(n)]
    pieces = []
    for i in range(n):
        a, b, o = wheels[i], wheels[(i + 1) % n], outs[i]
        p, q = (a[0] + o[0] * a[2], a[1] + o[1] * a[2]), (b[0] + o[0] * b[2], b[1] + o[1] * b[2])
        pieces.append(("line", math.dist(p, q), p, q, o))
        nxt = outs[(i + 1) % n]
        sweep = math.atan2(nxt[1], nxt[0]) - math.atan2(o[1], o[0])
        if sweep < 0:
            sweep += 2 * math.pi
        if sweep > 1.5 * math.pi:
            sweep = 0.0
        pieces.append(("arc", sweep * b[2], b, math.atan2(o[1], o[0]), None))
    total = sum(p[1] for p in pieces)
    points = []
    for k in range(count):
        s = total * k / count
        for kind, length, a, b, o in pieces:
            if s > length:
                s -= length
                continue
            if kind == "line":
                t = s / length if length else 0
                points.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, o))
            else:
                ang = b + s / a[2]
                points.append((a[0] + math.cos(ang) * a[2], a[1] + math.sin(ang) * a[2], (math.cos(ang), math.sin(ang))))
            break
    return points


def show_track(shown, gear, side, sprocket, idler, roads, road, links):
    """One side's track in a preview: its wheels where they stand at rest and the belt's links along its line."""
    x = side * TRACK_X
    shown.append(place(gear["madbeep_hog_sprocket"], (x, sprocket[1], sprocket[0])))
    shown.append(place(gear["madbeep_hog_idler"], (x, idler[1], idler[0])))
    mesh, road_y, radius = road
    wheels = [(sprocket[0], sprocket[1], SPROCKET_RADIUS)] + [(z, road_y, radius) for z in sorted(roads, reverse=sprocket[0] > idler[0])]
    wheels.append((idler[0], idler[1], IDLER_RADIUS))
    for z in roads:
        shown.append(place(gear[mesh], (x, road_y, z)))
    for z, y, (oz, oy) in belt_line(wheels, links):
        shown.append(place(gear["madbeep_hog_link"], (x, y, z), math.atan2(-oz, oy)))


def rolling(gear, full):
    """What a running gear rolls on, as the game places it: copies of its wheels and its belts' links at rest."""
    copies = []
    for side in (-1, 1):
        if full:
            show_track(copies, gear, side, FULL_SPROCKET, FULL_IDLER, FULL_ROADS, ("madbeep_hog_roadwheel", ROAD_Y, ROAD_RADIUS), FULL_LINKS)
        else:
            show_track(copies, gear, side, HALF_SPROCKET, HALF_IDLER, HALF_ROADS, ("madbeep_hog_bogiewheel", BOGIE_Y, BOGIE_RADIUS), HALF_LINKS)
            copies.append(place(gear["madbeep_hog_wheel"], (side * WHEEL_X, WHEEL_Y, FRONT_Z)))
    return copies
