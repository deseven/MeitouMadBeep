"""Builds the Dugong in Blender (headless) and writes the game meshes: a 14 by 40 m riveted steel barge, the Cetus' smaller sister after the
game's barge wrecks (BargeBoat01): a box hull with a flat bottom, round bilges and rounded ends, a raised rim all round, a flat well deck of
steel panels with its hatches' frames, a raised aft deck reached by two slopes along the sides carrying a plain two-storey wheelhouse, a
short mast amidships on a wedge-shaped foot, and at the square bow a ramp stowed under the deck behind a gate (their own meshes).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/dugong/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with the game's barge textures tiled (Barge01's bands and riveted plating over the hull and the rim, CraftPanel over the decks), ambient
occlusion and grime in the vertex colours. Writes madbeep_dugong_body.mesh, madbeep_dugong_ramp.mesh, madbeep_dugong_gate.mesh, the rudder's
madbeep_dugong_rudder.mesh (its origin on its stock, RUDDER) and madbeep_dugong.material, and prints the hull's displacement at its draft
(the chassis' mass comes from it). The screw is the fitted item's mesh (build_propellers.py), drawn turning on the shaft's end (SCREW);
--preview also renders the rudder hard over each way and the screw (-helm-*).

Its measures and its parts are in barge.py, which the Dromedary is made of too.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import B, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, export_tiled, join, picture, placed, reset, write_tiled_materials  # noqa: E402
from common.boatkit import export_part, fitted_screw, materials, render, render_helm, render_setup, show_tiling, show_tints, taken, views  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from vehicles.dugong.barge import (ANCHOR_SCALE, GATE_T, HALF_Z, HULL, RAMP_L, RAMP_Y, RUDDER, SCREW, SCREW_RADIUS, WATER, anchor, barge_materials,  # noqa: E402
                                   build_body, build_gate, build_ramp, grime)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"displacement at the draft: {HULL.displacement(WATER):.1f} t")
    prefix = "MadBeepDugong"
    m = materials()
    m["rubber"] = m["dark"]
    m.update(barge_materials())
    parts = build_body(m)
    rudder = join("rudder", taken(parts, "rudder"))
    body = join("body", parts)
    ramp = join("ramp", build_ramp(m))
    gate = join("gate", build_gate(m))
    used = []
    for ob, name, dirt in ((body, "body", grime), (ramp, "ramp", None), (gate, "gate", None)):
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_dugong_{name}.mesh"), dirt)
    bake_vertex_ao(rudder)
    used += export_part(rudder, prefix, os.path.join(OUT_DIR, "madbeep_dugong_rudder.mesh"), RUDDER, grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_dugong.material"), prefix, used, OUT_DIR)
    for i, side in enumerate((1, -1)):
        hawse, turn, origin, _ = anchor(side)
        anchorkit.report("Dugong", i, "heavy", ANCHOR_SCALE, hawse, turn, origin)

    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, RAMP_Y, HALF_Z - RAMP_L), (0, 0, math.pi)), placed(gate, (0, RAMP_Y, HALF_Z + GATE_T / 2))])

    if PREVIEW:
        show_tints(m)
        show_tiling([body, ramp, gate, rudder])
        screw = fitted_screw("large-stock", SCREW, SCREW_RADIUS)
        # The ramp stowed under the deck (turned round to the bow), the gate up across the bow.
        ramp.location = B((0, RAMP_Y, HALF_Z - RAMP_L))
        ramp.rotation_euler = (0, 0, math.pi)
        gate.location = B((0, RAMP_Y, HALF_Z + GATE_T / 2))
        cam = render_setup(WATER, size=12000)
        for side in (1, -1):
            _, turn, origin, _ = anchor(side)
            anchorkit.show_stowed("heavy", anchorkit.materials(), turn, origin, ANCHOR_SCALE)
        render(cam, PREVIEW, [(s, eye) for s, eye in views(10.0)], target=(0, 20, 0))
        render(cam, PREVIEW, [("-anchor", (150, 30, 250)), ("-anchor-deck", (30, 60, 150))], target=(62, 10, 184))
        render(cam, PREVIEW, [("-house", (-110, 120, -60)), ("-top", (0, 900, 1))], target=(0, 40, -150))
        render(cam, PREVIEW, [("-deck", (-50, 70, 230))], target=(0, 20, 0))
        # Lowered: slid out and tilted down 13 degrees, the gate sunk.
        ramp.location = B((0, RAMP_Y, HALF_Z))
        ramp.rotation_euler = (math.radians(13), 0, math.pi)
        gate.location = B((0, RAMP_Y - 16.0, HALF_Z + GATE_T / 2))
        render(cam, PREVIEW, [("-ramp", (260, 160, 420))], target=(0, 10, 150))
        render_helm(cam, PREVIEW, [(rudder, rudder.matrix_world.copy(), RUDDER, None), (screw, screw.matrix_world.copy(), None, SCREW)],
                    (60, -45, -250), (0, -9, -193))


if __name__ == "__main__":
    main()
