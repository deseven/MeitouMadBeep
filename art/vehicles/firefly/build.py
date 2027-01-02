"""Builds the Firefly in Blender (headless) and writes the game meshes: a blunt riveted barrel and two deep rings hung on one beam that lies
across over it, as two buckets hang from a yoke. The barrel is a few large painted plates between equal hoops (look.py), its bow a dome
under an open gallery of ribs for the pilot, a motor in the hub of either ring, its batteries under a hooped hood on the beam's middle
and in a box along either sill; one climbs in through two doorways a side.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/firefly/build.py -- <textures dir> <out dir>

Drawn as the other vehicles are (the game's textures and their normal maps, tiled, ambient occlusion and the weather in the vertex colours).
Writes, all as madbeep_firefly_<name>.mesh: the body; rotor and rotor_long with their mirror images (..._right: the two turn against each
other); the gunners' places turret_left and turret_right; the cargo net's loads cargo (ahead of the hood) and cargo_aft (behind it, and the
crates in the hull); armour_scrap, armour_plates and armour_heavy, each with a piece of its own for the front doorways (..._left, ..._right),
and armour_guard_left and armour_guard_right, which take that piece's place where a gunner sits; and madbeep_firefly_rings.material.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, origin at the middle of the physics box,
24 by 18 by 60): the ground at rest at GROUND_Y. Everything goes by the hoops, PITCH apart: the beam lies midway between two of them, the
legs stand on two, a doorway takes the whole space between two. A ring's own angles run from 0 (outward) over 90 (forward) to 180 (the
barrel) on both sides, so left and right are mirror images; the barrel's run from 0 (+x) over 90 (its top) to 270 (the keel).
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, bake_vertex_ao, join, picture, placed, reset, tiled_material, write_tiled_materials  # noqa: E402
from vehicles.firefly import look  # noqa: E402
from vehicles.firefly.armour import armour_plates, door, guard, half_door, heavy, scrap  # noqa: E402
from vehicles.firefly.body import barrel, bow, boxes, charging, crew, feet, hood, tail  # noqa: E402
from vehicles.firefly.fits import LOADS, door_gun, hold, load  # noqa: E402
from vehicles.firefly.form import BLADES, GROUND_Y, LONG_BLADES, RING_X, RING_Z, ROTOR_Y  # noqa: E402
from vehicles.firefly.rings import beam, build_rotor, ring, standing  # noqa: E402


def build_body(m):
    parts = []
    add = parts.append
    barrel(m, add)
    bow(m, add)
    for side in (-1, 1):
        ring(m, add, side)
    beam(m, add)
    hood(m, add)
    crew(m, add)
    boxes(m, add)
    charging(m, add)
    feet(m, add)
    tail(m, add)
    return parts


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepFireflyRings"
    m = look.materials()
    m["rope"] = tiled_material("Rope", "Tiling_Cloth_diffuse.dds", 6, "Tiling_Cloth_normal.dds", tint=(0.40, 0.40, 0.41))
    m["cable"] = tiled_material("Cable", "rope.png", 0.9, own=True, rough=0.9, tint=(0.15, 0.143, 0.138))
    m["label"] = tiled_material("Label", "Scratch_C_82.dds", 5, tint=(0.475, 0.42, 0.315))
    used, made = [], []

    def write(name, parts, file, dirt=None, angle=50):
        ob = join(name, parts, angle=angle)
        # The body shades what is on it, the other parts don't: the stages of armour, the loads and the guns lie in one another's places.
        for other in made[1:]:
            other.hide_render = True
        bake_vertex_ao(ob, 32)
        for other in made[1:]:
            other.hide_render = False
        made.append(ob)
        used.extend(look.export(ob, prefix, os.path.join(OUT_DIR, file), dirt))
        print(f"{file}: {triangles(ob)} triangles")
        return ob

    parts = build_body(m)
    if "--count" in sys.argv:
        count(parts)
    body = write("body", parts, "madbeep_firefly_body.mesh", look.weather(GROUND_Y, standing))
    rotors = [write(name, build_rotor(m, turn, reach), f"madbeep_firefly_{name}.mesh") for name, turn, reach in (
        ("rotor", 1, BLADES), ("rotor_right", -1, BLADES), ("rotor_long", 1, LONG_BLADES), ("rotor_long_right", -1, LONG_BLADES))]
    if PICTURE:
        picture([body], PICTURE, [placed(rotor, (side * RING_X, ROTOR_Y, RING_Z)) for rotor, side in zip(rotors, (1, -1))])
    dirt = look.weather(GROUND_Y)
    for side, name in ((1, "left"), (-1, "right")):
        write("turret_" + name, door_gun(m, side), f"madbeep_firefly_turret_{name}.mesh", dirt)
    for name, (front, back, reach, things) in LOADS.items():
        write(name, load(m, name, front, back, reach, things) + (hold(m) if name == "cargo_aft" else []), f"madbeep_firefly_{name}.mesh", dirt, 65)
    # The front doorways' armour is apart: a gunner there has a guard in the place of the stage's own door.
    for stage, make in (("scrap", scrap), ("plates", armour_plates), ("heavy", heavy)):
        write("armour_" + stage, make(m), f"madbeep_firefly_armour_{stage}.mesh", dirt)
        for side, name in ((1, "left"), (-1, "right")):
            write(f"armour_{stage}_{name}", half_door(m, 1, side) if stage == "scrap" else door(m, 1, side, stage == "heavy"), f"madbeep_firefly_armour_{stage}_{name}.mesh", dirt)
    for side, name in ((1, "left"), (-1, "right")):
        write("armour_guard_" + name, guard(m, side), f"madbeep_firefly_armour_guard_{name}.mesh", dirt)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_firefly_rings.material"), prefix, used, OUT_DIR)


def count(parts):
    """Prints how many triangles each kind of part takes."""
    dg = bpy.context.evaluated_depsgraph_get()
    total = {}
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        key = ob.name.rstrip("0123456789.-_")
        total[key] = total.get(key, 0) + sum(len(p.vertices) - 2 for p in me.polygons)
    print("COUNT " + ", ".join(f"{k} {v}" for k, v in sorted(total.items(), key=lambda kv: -kv[1])))


main()
