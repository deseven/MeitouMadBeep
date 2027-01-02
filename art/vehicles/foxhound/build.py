"""Builds the Foxhound in Blender (headless) and writes the game meshes: the motorcycle (bike.py) and what its slots bolt on: the three
sidecars on their common chassis (sidecar.py) and the scrap armour (armour.py).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/foxhound/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_foxhound_body.mesh, madbeep_foxhound_fork.mesh (what turns with the steering, modelled in place), what each engine brings with it
into the frame, madbeep_foxhound_pipe_<engine>.mesh (the engines themselves are build_engines.py's), madbeep_foxhound_sidecar.mesh (the chassis)
and what rides on it, madbeep_foxhound_tub.mesh, madbeep_foxhound_gun.mesh and madbeep_foxhound_cargo.mesh, the armour's
madbeep_foxhound_armour_scrap.mesh and madbeep_foxhound_armour_scrap_fork.mesh (on the front mudguard), and madbeep_foxhound.material. What
holds the wheels goes down with them on the longer forks and is modelled in place for the stock ones: madbeep_foxhound_legs.mesh (the fork's
lower legs with the mudguard), madbeep_foxhound_arm.mesh (the swing arm) and madbeep_foxhound_axle.mesh (the sidecar's). The tyres are
build_tyres.py's: they stand here as plain wheels, for the picture only.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle; -x is the vehicle's
right): the box is 6 by 7 by 20, the ground at GROUND. Foxhound.cs has the wheels, the seats, the lamp, the engines' and the gun's places and the
smoke where these files have them.
"""
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import ICON_DIR, OUT_DIR, PICTURE, bake_vertex_ao, export_tiled, join, picture, reset, write_tiled_materials  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from vehicles.foxhound import armour  # noqa: E402
from vehicles.foxhound import bike  # noqa: E402
from vehicles.foxhound import sidecar  # noqa: E402
from vehicles.foxhound.bike import FRONT_AXLE, GROUND, REAR_AXLE  # noqa: E402

# Where the stock flat twin stands (the middle of its underside).
ENGINE = (0.0, bike.BEARER_TOP, 1.6)


def grime(p):
    """The dirt (a vertex colour factor, 1 clean): darker toward the ground."""
    return 0.74 + 0.26 * max(0.0, min(1.0, (p[1] - GROUND - 1.0) / 5))


def along_planks(mat):
    """For the icons: a material's picture by the planks' own coordinates (sidecar.board), as the game draws it."""
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    base = nodes.get("Principled BSDF").inputs["Base Color"]
    own, image = nodes.new("ShaderNodeAttribute"), nodes.new("ShaderNodeTexImage")
    own.attribute_name, image.image = "uv_own", base.links[0].from_node.image
    links.new(own.outputs["Vector"], image.inputs["Vector"])
    links.new(image.outputs["Color"], base)


def wheel(m, centre):
    """A plain wheel for the picture."""
    half = [(0.62, 2.5), (0.68, 3.2), (0.4, 3.48)]
    return fk.revolve("wheel", centre, (1, 0, 0), [(-x, r) for x, r in half] + [(x, r) for x, r in half[::-1]], m["black"], 24)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepFoxhound"
    m = {**bike.materials(), **sidecar.materials(), **armour.materials()}
    used, obs = [], {}
    if ICON_DIR:
        along_planks(m["plank"])

    # The stock engine in its place: it shades what stands round it and is drawn on the picture, its mesh is build_engines.py's.
    parts = []
    ek.build(ek.Place(parts.append, ek.materials(), ENGINE), "flattwin")
    engine = join("engine", parts)

    def write(name, parts, beside=()):
        """Joins, shades (by itself and what stands beside it) and exports a mesh."""
        ob = join(name, parts)
        for other in bpy.context.scene.objects:
            other.hide_render = other is not ob and other not in beside
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_foxhound_{name}.mesh"), grime))
        obs[name] = ob

    write("body", bike.build_body(m), [engine])
    write("fork", bike.build_fork(m), [obs["body"]])
    write("legs", bike.build_legs(m), [obs["fork"]])
    # By itself, as the sidecar's axle: on the longer forks its rods are out of the springs' boxes.
    write("arm", bike.build_arm(m))
    for name in bike.ENGINES:
        write(f"pipe_{name}", bike.build_pipe(m, name), [obs["body"]] + [engine] * (name == "flattwin"))
    write("sidecar", sidecar.build_sidecar(m), [obs["body"]])
    write("axle", sidecar.build_axle(m))
    for name, build in (("tub", sidecar.build_tub), ("gun", sidecar.build_gun), ("cargo", sidecar.build_cargo)):
        write(name, build(m), [obs["sidecar"]])
    write("armour_scrap", armour.build_armour_scrap(m), [obs["body"]])
    write("armour_scrap_fork", armour.build_armour_scrap_fork(m), [obs["legs"]])
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_foxhound.material"), prefix, used, OUT_DIR)
    for name, ob in obs.items():
        print(f"wrote {name}: {sum(len(p.vertices) - 2 for p in ob.data.polygons)} triangles")

    if PICTURE:
        drawn = [obs[name] for name in ("body", "fork", "legs", "arm", "pipe_flattwin")] + [engine]
        for ob in drawn:
            ob.hide_render = False
        picture(drawn, PICTURE, [wheel(m, FRONT_AXLE), wheel(m, REAR_AXLE)])


main()
