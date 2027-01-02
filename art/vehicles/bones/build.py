"""Builds the Bones in Blender (headless): a hunter's mount from the bone fields, a beast's skeleton with a bought engine in its
ribs. One backbone, vertebra by vertebra on an iron bar, runs from the horned skull over the neck, under the rider and up into a raised tail.
Two pairs of open ribs and the tarred hide of the tank hang from the neck; the first, strongest pair goes down to two long boughs. These carry
the engine on two cross poles slung under them and end lashed to the knees of the beast's own hind legs, whose shins are the rear wheel's swing
arms. The fork is two forelegs whose shanks slide in sleeves of hide, the mudguards are shoulder blades, the saddle is a pelt over a wooden tree,
a bedroll is strapped on behind it. Its scrap armour is a hide laced between two ribs before each leg and a shoulder blade on each side of the
front wheel.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/bones/build.py -- <textures dir> <out dir> [--picture <png>]

Writes madbeep_bones_body.mesh, madbeep_bones_fork.mesh (what turns with the steering), what goes down with the wheels on longer forks:
madbeep_bones_legs.mesh (the shanks with the front axle) and madbeep_bones_arm.mesh (the shins with the rear one, turned about KNEE),
madbeep_bones_fitting_<engine>.mesh (what joins each engine to the frame: its exhaust, its drive, the blocks under it), the scrap armour's
madbeep_bones_armour_scrap.mesh (the leg guards) and _armour_scrap_fork.mesh (the shoulder blades beside the front wheel, on the shanks) and
madbeep_bones_bone.material. All are modelled in place, for the stock forks. --picture draws the vehicle's window's picture, as it stands with
its stock parts.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle; -x is the vehicle's
right). Bones.cs has the wheels at FRONT_AXLE and REAR_AXLE, the fork turning about the steering head's line (fork_z less HEAD_BACK), the rider
with the hands on GRIP and the feet on PEG, the engines on BEARER_Y by ENGINES, the lamp at LAMP, the exhaust's end at EXHAUST_END, the shins'
pivot at KNEE.
"""
import math
import os
import sys

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, bake_vertex_ao, export_tiled, join, picture, placed, reset, write_tiled_materials  # noqa: E402
from common.formkit import bar, revolve  # noqa: E402
from parts.engines import enginekit  # noqa: E402
from vehicles.bones.fits import build_armour, build_armour_fork, build_fitting  # noqa: E402
from vehicles.bones.fork import HORN, build_fork, build_legs  # noqa: E402
from vehicles.bones.form import BEARER_Y, ENGINES, FRONT_AXLE, FRONT_BUMP, GROUND, REAR_AXLE, REAR_BUMP, face, materials  # noqa: E402
from vehicles.bones.frame import build_arm, build_body  # noqa: E402

# The skull's sooty places: middle, reach, how much of the light is left there.
SOOT = [(face(s * 1.36, 1.85, -0.5), 0.95, 0.42) for s in (-1, 1)] + [(face(0, 4.4, 0.0), 0.75, 0.5), (face(0, 0.75, 0.05), 1.15, 0.62)]


def dirt(p, name):
    """The dirt (a vertex colour factor for red, green and blue, 1 clean): darker toward the ground. Bone is stained brown, muddy round the
    wheels and sooty in the skull's holes; the horns are dark to their tips."""
    q = Vector(p)
    t = min(1.0, max(0.0, (q.y - GROUND - 0.6) / 6.0))
    k = noise.noise(q / 1.7 + Vector((0, 5, 0)))
    if name in ("Bone", "OldBone"):
        base = 0.66 + 0.34 * t ** 0.8
        s = min(1.0, max(0.0, (k + 0.2) / 0.6))
        base *= 1 - 0.24 * (0.5 + 0.5 * noise.noise(q / 0.6))
        for c, reach, deep in SOOT:
            d = (q - Vector(c)).length / reach
            if d < 1:
                base *= deep + (1 - deep) * d * d * (3 - 2 * d)
        mud = 0.0
        for c in (FRONT_BUMP, REAR_BUMP):
            r = math.hypot(q.y - c[1], q.z - c[2])
            mud = max(mud, min(1.0, max(0.0, (4.3 - r) / 0.7)) * max(0.0, 1 - abs(q.x) / 2.6) * (0.8 + 0.4 * k))
        return tuple(base * (1 + (c - 1) * s) * (1 + (e - 1) * min(1.0, mud)) for c, e in ((0.82, 0.64), (0.75, 0.59), (0.67, 0.53)))
    base = 0.72 + 0.28 * t ** 0.7
    if name == "Horn":
        d = math.dist((abs(q.x), q.y, q.z), HORN[0][:3]) / 4.6
        s = min(1.0, max(0.0, (d - 0.12) / 0.62)) ** 0.8
        return tuple(base * (1 + (c - 1) * s) for c in (0.42, 0.39, 0.39))
    return tuple(base * (1 - 0.16 * (0.5 + 0.5 * k)) for _ in range(3))


def deepen(ob):
    """Dirt gathers in the hollows: the baked light falls off faster there."""
    light = ob.data.color_attributes.get("ao")
    for c in light.data if light else ():       # zcheck.py skips the bake
        k = max(0.0, (c.color[0] - 0.2) / 0.8) ** 1.5
        c.color = (k, k, k, 1)


def count(parts):
    """The triangles of each kind of part, the most first (BONES_COUNT=1)."""
    found, dg = {}, bpy.context.evaluated_depsgraph_get()
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        key = ob.name.split(".")[0].rstrip("0123456789-")
        found[key] = found.get(key, 0) + sum(len(f.vertices) - 2 for f in me.polygons)
    print(", ".join(f"{k} {n}" for k, n in sorted(found.items(), key=lambda e: -e[1])[:45]))


def wheel(m):
    """A tyre for the picture alone: the game draws build_tyres.py's."""
    parts = [revolve("tyre", (-0.65, 0, 0), (1, 0, 0), [(0.0, 2.4), (0.05, 3.1), (0.3, 3.4), (1.0, 3.4), (1.25, 3.1), (1.3, 2.4)], m["hole"], 32)]
    for i in range(18):
        a = math.tau * i / 18
        way = Vector((0, math.sin(a), math.cos(a)))
        parts.append(bar(f"lug{i}", tuple(way * 3.45 + Vector((-0.68, 0, 0))), tuple(way * 3.45 + Vector((0.68, 0, 0))), 0.5, 0.2, m["hole"], up=tuple(way), edge=0.0))
    return join("wheel", parts, weighted=False)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepBonesOf"
    m = materials()
    used, made = [], {}
    # What slides comes first, for the bake to see nothing over the ends that are hidden on the stock forks.
    built = [("legs", build_legs), ("arm", build_arm), ("body", build_body), ("fork", build_fork), ("armour_scrap", build_armour), ("armour_scrap_fork", build_armour_fork)] + [(f"fitting_{key}", lambda mats, k=key: build_fitting(mats, k)) for key in ENGINES]
    only = os.environ.get("BONES_ONLY", "").split()       # a few of the meshes, for a quick look (the material file stays as it is)
    for name, build in built:
        if only and name not in only:
            continue
        parts = build(m)
        if "BONES_COUNT" in os.environ:
            count(parts)
        ob = join(name, parts, angle=64, weighted=False)
        bake_vertex_ao(ob)
        deepen(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_bones_{name}.mesh"), dirt))
        made[name] = ob
        print(f"{name}: {len(ob.data.loop_triangles)} triangles")
    if not only:
        write_tiled_materials(os.path.join(OUT_DIR, "madbeep_bones_bone.material"), prefix, used, OUT_DIR)
    if PICTURE:
        engine, tyre = [], wheel(m)
        enginekit.build(enginekit.Place(engine.append, enginekit.materials(), (0, BEARER_Y, ENGINES["flattwin"]["ahead"])), "flattwin")
        picture([made[name] for name in ("body", "fork", "legs", "arm", "fitting_flattwin")] + [join("engine", engine)], PICTURE, [placed(tyre, FRONT_AXLE), placed(tyre, REAR_AXLE)])


main()
