"""Builds the Hog in Blender (headless) and writes the game meshes: a heavy half-track on the lines of the 1930s Kegresse cars, kept going with
whatever plate was at hand. A tall narrow engine house, open on its left, behind three slats under a length of girder that carries the one lamp;
a three-seat cab on four posts, a gate's plate and a piece of an ancient pod for its doors, a canvas stretched over bows for its roof (no
glass); a flat bed behind it that takes one of the attachments; a hull tub between the running gear. Its plates are made with plates.py.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/hog/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>] [--stock]

--stock leaves out the meshes of the armour and the attachments.

Drawn as the Mule is (blendkit's tiled export). Writes madbeep_hog_body.mesh (the engine in its house is the installed one's own model), the
front wheel madbeep_hog_wheel.mesh, the running gears' body-fixed parts madbeep_hog_halftrack.mesh (front axle and mudguards, the rear track
units' frames, bogies and guards) and madbeep_hog_fulltrack.mesh (the long tracks' frames, arms and guards, a belly box), the tracks'
madbeep_hog_link.mesh, madbeep_hog_roadwheel.mesh, madbeep_hog_bogiewheel.mesh, madbeep_hog_sprocket.mesh and madbeep_hog_idler.mesh (the game
runs the belt round them), the armour's madbeep_hog_armour_scrap.mesh, madbeep_hog_armour_plates.mesh and madbeep_hog_armour_heavy.mesh, drawn
over the body with either gear, the attachments' madbeep_hog_cabin.mesh (a covered troop cabin) and madbeep_hog_guns.mesh (an open gun deck), and
madbeep_hog.material.

Geometry is drawn in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward), its length centred on the
origin (the physics box's middle): the box is 24 by 10 by 62, the ground at rest at GROUND. The tracks run at +-TRACK_X, 4 wide, so the hull
below HULL_TOP stays within +-HULL_X. The mod's positions (Vehicles/Hog.cs) are form.py's constants. Blender gets (-x, z, y).
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import (ARGS, ICON_DIR, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, export_tiled, icons_due, join, picture, reset, suspension_frame,  # noqa: E402
                             tiled_material, write_tiled_materials)
from common.boatkit import show_tints  # noqa: E402
from vehicles.hog.armour import build_armour  # noqa: E402
from vehicles.hog.body import build_body  # noqa: E402
from vehicles.hog.form import BED_FRONT, CABIN_BOWS, FRONT_Z, GROUND, POST_Z, REAR_Z, WHEEL_WIDTH, WHEEL_X, WHEEL_Y  # noqa: E402
from vehicles.hog.gears import build_bogiewheel, build_fulltrack, build_halftrack, build_idler, build_link, build_roadwheel, build_sprocket, build_wheel  # noqa: E402
from vehicles.hog.kits import build_cabin, build_guns  # noqa: E402
from vehicles.hog.show import VIEWS, place, render, render_setup, rolling  # noqa: E402


def stock_materials():
    """What it is made of: near-black iron and dull steel; one old paint, a faded taupe, on the plates over the engine and the cab, and two odd pieces
    in what they came in (the ochre door, the pale one); timber, hide and canvas where people sit and load; plain dark slabs for the heavy plating."""
    look = {
        "iron": tiled_material("Iron", "wall02.dds", 17, "wall02_n.dds", rough=0.75, metal=0.4, tint=(1.0, 0.98, 0.97)),
        "black": tiled_material("Black", "wall02.dds", 13, "wall02_n.dds", rough=0.8, metal=0.3, tint=(0.67, 0.66, 0.66)),
        "steel": tiled_material("Dull", "basicGate.dds", 20, "basicGate_n.dds", rough=0.6, metal=0.5, tint=(0.44, 0.39, 0.375)),
        "slab": tiled_material("Slab", "Scratch_C_45.dds", 20, "Scratch_C_45_n.dds", rough=0.75, metal=0.4, tint=(0.262, 0.2395, 0.2195)),
        "skin": tiled_material("Skin", "BoneLoop_DIF_WHITE_HI.dds", 18, "Scratch_C_45_n.dds", rough=0.75, metal=0.2, tint=(0.50, 0.515, 0.53)),
        "rust": tiled_material("OldRust", "Corrosion_C_12.dds", 9, "Corrosion_C_12_n.dds", rough=0.85, metal=0.2, tint=(0.19, 0.15, 0.127)),
        "burnt": tiled_material("Burnt", "Corrosion_C_12.dds", 7, "Corrosion_C_12_n.dds", rough=0.85, metal=0.2, tint=(0.20, 0.17, 0.152)),
        "ochre": tiled_material("Ochre", "Scratch_C_13.dds", 14, "Scratch_C_13_n.dds", rough=0.85, metal=0.1, tint=(0.385, 0.30, 0.215)),
        "white": tiled_material("White", "Scratch_C_13.dds", 12, "Scratch_C_13_n.dds", rough=0.8, metal=0.1, tint=(0.49, 0.455, 0.40)),
        "ash": tiled_material("Ash", "Scratch_C_13.dds", 14, "Scratch_C_13_n.dds", rough=0.85, metal=0.1, tint=(0.50, 0.455, 0.395)),
        "works": tiled_material("Works", "RefineryStem_Panel_DIF_HI.dds", 11, "RefineryStem_Panel_NML_HI.dds", rough=0.8, metal=0.3, tint=(0.74, 0.70, 0.66)),
        "timber": tiled_material("Timber", "OldTimber_DIF.dds", 15, "OldTimber_NML.dds", rough=0.9, tint=(0.70, 0.67, 0.60)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 17, "Tiling_Cloth_normal.dds", rough=0.95, tint=(0.275, 0.27, 0.255)),
        "hide": tiled_material("Hide", "Leatheresque_DIF.dds", 11, "Leatheresque_NML.dds", rough=0.9, tint=(0.53, 0.485, 0.52)),
        "leather": tiled_material("Strap", "leather.png", 5, own=True, rough=0.9, tint=(0.34, 0.36, 0.38)),
        "rope": tiled_material("Cord", "rope.png", 3, own=True, rough=0.9, tint=(0.40, 0.42, 0.46)),
        "lagging": tiled_material("Lagging", "rope.png", 3.6, own=True, rough=0.9, tint=(0.27, 0.27, 0.29)),
        "tyre": tiled_material("Tyre", "wall02.dds", 9, "wall02_n.dds", rough=0.95, tint=(0.59, 0.59, 0.61)),
        "pit": tiled_material("Pit", "wall02.dds", 9, None, rough=1.0, tint=(0.19, 0.175, 0.16)),
        "glass": tiled_material("Lamp", "Scratch_C_82.dds", 7, None, rough=0.3, tint=(0.56, 0.51, 0.40)),
        "tail": tiled_material("TailLamp", "engine.png", 30, own=True, rough=0.6, bump=False, tint=(0.46, 0.20, 0.15)),
    }
    look["steel"]["band"] = (0.05, 0.93)   # a yellow edge under it
    return look


def soften(ob):
    """The baked shading and the parts' shades, a little lighter in the crevices than blendkit leaves them: the game's shadows are dark enough."""
    me = ob.data
    ao = me.color_attributes.get("ao")
    if ao:
        for c in ao.data:
            k = ((0.6 + 0.4 * c.color[0]) ** 0.6 - 0.6) / 0.4
            c.color = (k, k, k, 1.0)
    d = me.attributes.get("shade_delta")
    if d:
        for v in d.data:
            v.value = max(0.0, 1 + v.value) ** 0.6 - 1
    return ob


def dirt():
    """The dirt: darker toward the ground and in patches, rust come through the bonnet's paint and the heavy slabs, the canvas of the cab and the troop
    cabin rubbed pale over its bows and dark where water stands between them."""
    raw = fk.grime(GROUND, 9.0, dark=0.6, patch=0.22, size=8.0, seed=3.0)
    base = lambda p: raw(p) ** 0.6
    stained = fk.stain(base, spots=[((3.8, 11.0, 17.0), 1.6, 3.0), ((-3.9, 11.0, 17.0), 1.6, 3.0)], patches=0.16, size=6.5, colour=(0.80, 0.68, 0.58),
                       only=("Skin", "Slab"), seed=4.0)

    def fn(p, name):
        if name != "Canvas":
            return stained(p, name)
        k = base(p)
        cabin = p[2] < BED_FRONT
        if p[1] > (18.4 if cabin else 19.6):
            near = min(abs(p[2] - z) for z in (CABIN_BOWS if cabin else (REAR_Z, 6.2, POST_Z)))
            k *= 0.88 + 0.3 * math.exp(-(near / 1.1) ** 2)
        return k * 1.0, k * 0.985, k * 0.96
    return fn


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepHog"
    look = stock_materials()
    body = join("body", build_body(look))
    bake_vertex_ao(body)
    soften(body)
    soil = dirt()
    used = export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_hog_body.mesh"), soil)
    gear = {}
    for name, build in (("madbeep_hog_wheel", build_wheel), ("madbeep_hog_link", build_link), ("madbeep_hog_bogiewheel", build_bogiewheel),
                        ("madbeep_hog_sprocket", build_sprocket), ("madbeep_hog_idler", build_idler),
                        ("madbeep_hog_roadwheel", build_roadwheel)):
        ob = join(name, build(look))
        bake_vertex_ao(ob)
        soften(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"))
        gear[name] = ob
    extras = {}
    for name, build in (("madbeep_hog_halftrack", build_halftrack), ("madbeep_hog_fulltrack", build_fulltrack)):
        ob = join(name, build(look))
        bake_vertex_ao(ob)
        soften(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"), soil)
        extras[name] = ob
    for name, build in () if "--stock" in ARGS else (
            *((f"madbeep_hog_armour_{tier}", lambda m, tier=tier: build_armour(m, tier)) for tier in ("scrap", "plates", "heavy")), ("madbeep_hog_cabin", build_cabin), ("madbeep_hog_guns", build_guns)):
        ob = join(name, build(look))
        bake_vertex_ao(ob)
        soften(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, name + ".mesh"), soil)
        extras[name] = ob
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_hog.material"), prefix, used, OUT_DIR)

    if ICON_DIR:
        # The running gears' icons show them with their wheels and belts, which the game places itself.
        for name, full in (("halftrack", False), ("fulltrack", True)):
            whole = [place(extras["madbeep_hog_" + name], (0, 0, 0)), *rolling(gear, full)]
            for ob in whole:
                ob.data = ob.data.copy()
            icons_due(join(name, whole), f"madbeep_hog_{name}_rolling")

    if PICTURE:
        picture([body, extras["madbeep_hog_halftrack"]], PICTURE, rolling(gear, False), beneath=[suspension_frame([(FRONT_Z, WHEEL_X - WHEEL_WIDTH / 2, WHEEL_Y)])])

    if PREVIEW:
        # The stock half-track bare; with the scrap plates; with the armour plates and the gun deck; the full track with the heavy plating
        # and the troop cabin; the full track bare.
        show_tints(look)
        render_setup()
        for label, full, shown, views in (("", False, (), VIEWS), ("-scrap", False, ("armour_scrap",), VIEWS),
                                          ("-guns", False, ("armour_plates", "guns"), VIEWS),
                                          ("-full", True, ("armour_heavy", "cabin"), VIEWS), ("-full-bare", True, (), VIEWS[:1])):
            for ob in [*gear.values(), *extras.values()]:
                ob.hide_render = True
            for name in (("fulltrack" if full else "halftrack"), *shown):
                extras["madbeep_hog_" + name].hide_render = False
            copies = rolling(gear, full)
            for c in copies:
                c.hide_render = False
            render(PREVIEW.replace(".png", label + ".png"), views)
            for c in copies:
                bpy.data.objects.remove(c)


main()
