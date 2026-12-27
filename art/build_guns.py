"""Builds the mod's own guns and their ammunition in Blender (headless) and writes their meshes: the heavy machine gun and the Gatling gun on
their pintle, and the MWP1's rocket launcher.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_guns.py -- <textures dir> <out dir> [--preview <png>] [--icons <dir>]

Drawn as the engines are (enginekit's materials, the game's textures tiled over the parts, ambient occlusion in the vertex colours).
Writes, in the framework's carriage parts (src/MadBeep/Components/Turrets.cs has these numbers):
    madbeep_mg.mesh           the gun alone, its origin at its trunnions, the barrel along +z, the muzzle MUZZLE ahead: drawn on its own
                              carriage on a mount and alone on the MWP1's weapon arm. A receiver with spade grips behind, a cooling
                              jacket, the barrel and a brake; symmetric, its belt feed in its top.
    madbeep_mg_pedestal.mesh  the pintle's socket bolted to the mount's floor (fixed), its origin at the mount's foot.
    madbeep_mg_cradle.mesh    the cradle turning in the socket, up to the trunnions ELBOW over the foot, its origin at the foot.
    madbeep_mg_shield.mesh    a gun shield tilting with the gun, its origin at the trunnions.
    madbeep_mg_post.mesh      the post that sets the pintle POST higher where the gunner sits close under it, its origin at the mount's foot.
    madbeep_harpoon_neck.mesh what carries the column of the game's harpoon guns, which ends NECK over the mount's foot, its origin.
    madbeep_turret_mg.mesh    all of them at rest, for the item on the ground and its icon (madbeep-turret-mg).
    madbeep_ammo_hmg_can.mesh   a can of 100 rounds (the item madbeep-ammo-hmg-can), its origin the middle of its underside.
    madbeep_ammo_hmg_crate.mesh a wooden crate of 1000 rounds (the item madbeep-ammo-hmg), its origin the middle of its underside.
    madbeep_mg_round.mesh     the shot in flight: a tracer round along +z, its origin its middle.
    madbeep_gatling.mesh      the Gatling gun's body (src/MadBeep/Components/Turrets.cs has these numbers), its origin at its trunnions,
                              +z along its barrels: the housing, its drive motor and feeder on top, spade grips behind; drawn on the
                              pintle (the machine gun's pedestal and cradle) on a mount and alone on the MWP1's weapon arm.
    madbeep_gatling_barrels.mesh the six barrels with their rotor and clamps, turning about the body's axis (z through the origin), the
                              muzzles GATLING_MUZZLE ahead.
    madbeep_gatling_feed.mesh a can of rounds on a bracket outside the left of the cradle and its chute over to the feeder, tilting with
                              the gun on the pintle, its origin at the trunnions.
    madbeep_turret_gatling.mesh all of them at rest, for the item and its icon (madbeep-turret-gatling).
    madbeep_gatling_round.mesh the Gatling gun's shot in flight, a smaller tracer.
    madbeep_ammo_762_can.mesh, madbeep_ammo_762_crate.mesh  a can of 500 and a crate of 3000 7.62 mm rounds (madbeep-ammo-762-can,
                              madbeep-ammo-762), their origins the middle of their undersides.
    madbeep_mwp1_launcher.mesh the rocket launcher's frame on the MWP1's back (src/MadBeep/Components/Launchers.cs has these numbers), its
                              origin at the back slot's mount, x across, y up, z ahead (it stands behind the torso, toward -z): the
                              coupling and a closed armoured box, the well the launcher sinks into under its deck's opening round
                              LAUNCHER_TURNTABLE, the hatch's hinges, racks of rockets in the corners the well leaves free.
    madbeep_launcher_turret.mesh the turntable on the lift's table, the yoke up to the trunnions LAUNCHER_ELBOW over it and the loader at
                              its back, turning, its origin at the turntable's middle.
    madbeep_launcher_hatch_left.mesh, madbeep_launcher_hatch_right.mesh the hatch's two leaves over the well (left over +x), as they lie
                              shut, each with its origin on its hinge (LAUNCHER_HINGE): opened they turn three quarters of a turn
                              about it to hang down beside the frame's sides. The launcher puts itself away by tilting straight up
                              ahead, sinking LAUNCHER_DEPTH into the well and shutting them over it.
    madbeep_launcher_tubes.mesh the box of twenty tubes (four rows of five, 80 mm rockets), tilting, its origin at its trunnions, the mouths
                              LAUNCHER_MOUTH ahead.
    madbeep_pod_launcher.mesh all of the launcher out (the hatch open), for the item and its icon (madbeep-pod-launcher).
    madbeep_rocket.mesh       a rocket in flight along +z, its origin its middle.
    madbeep_ammo_rockets.mesh a long crate of ten rockets (madbeep-ammo-rockets), its origin the middle of its underside.
and madbeep_guns.material (the materials MadBeepGuns<name>). --preview renders each beside a standing figure, as build_engines does.

Units of 10 cm (x across, y up, z forward). The gun is 1.8 m long overall, about a heavy machine gun's; its grips are 0.5 m behind the
trunnions and clear the floor at its highest tilt (46 degrees), ELBOW over the foot.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import enginekit as ek  # noqa: E402
from blendkit import OUT_DIR, PREVIEW, bake_vertex_ao, export_tiled, join, reset, tiled_material, tint_for_render, write_tiled_materials  # noqa: E402
from build_engines import render_preview  # noqa: E402
from build_upgrades import settle  # noqa: E402

ELBOW = 3.5
POST = 5.0
NECK = 1.77
MUZZLE = 12.9
GATLING_MUZZLE = 11.8
# The launcher: the turntable's middle in the back mount's space, the trunnions over it, the tubes' x and y in the box and their mouths.
LAUNCHER_TURNTABLE = (0.0, 8.6, -7.5)
LAUNCHER_ELBOW = 4.7
LAUNCHER_TUBES = [(x, y) for y in (1.65, 0.55, -0.55, -1.65) for x in (-2.4, -1.2, 0.0, 1.2, 2.4)]
# The tube box's half height (its bands) and the frame's floor plate (the well's floor on its top).
LAUNCHER_BOX_HALF = 2.3
LAUNCHER_FLOOR = (-6.7, -6.1)
LAUNCHER_MOUTH = 9.1
# The well the launcher sinks into when it puts itself away (src/MadBeep/Components/Launchers.cs's Stow): how far it sinks, the deck's
# eight-sided opening round the turntable (its sides LAUNCHER_WELL from the middle, its corners cut where |x| + |z| reaches
# LAUNCHER_WELL_CUT), and the hatch's two leaves over it: their hinges (across and up from the turntable's middle, along z) and their
# half length along z.
LAUNCHER_DEPTH = 14.1
LAUNCHER_WELL, LAUNCHER_WELL_CUT = 4.6, 6.5
LAUNCHER_HINGE = (6.0, 0.185)
LAUNCHER_HATCH = 4.8


def gun(P):
    """The gun: its trunnions on x at the origin, the barrel along +z."""
    P.box("receiver", (-0.65, -0.7, -3.6), (0.65, 0.7, 2.4), "ek_dark", 0.08)
    P.box("cover", (-0.55, 0.7, -2.6), (0.55, 0.95, 1.6), "ek_steel", 0.05)
    P.box("feed", (-0.7, 0.1, -0.6), (0.7, 0.6, 0.6), "ek_steel", 0.04)
    P.box("backplate", (-0.75, -0.6, -3.95), (0.75, 0.6, -3.6), "ek_steel", 0.04)
    for s in (-1, 1):
        P.tube(f"grip{s}", [(s * 0.45, 0.0, -3.9), (s * 0.45, -0.15, -4.5), (s * 0.45, -0.25, -5.0)], 0.16, "ek_hose", sides=8)
    P.box("trigger", (-0.12, -0.05, -4.25), (0.12, 0.3, -4.05), "ek_steel", 0.02)
    P.cyl("trunnion", (0, 0, 0), 0.3, 2.2, "ek_steel", axis="x", segments=10, bevel=0.04)
    P.cyl("jacket", (0, 0, 4.4), 0.5, 4.0, "ek_dark", axis="z", segments=14, bevel=0.06)
    for i, z in enumerate((3.0, 4.2, 5.4)):
        ek.ring(P, f"jacket_band{i}", (0, 0, z), 0.48, 0.56, 0.2, "z", "ek_steel", 14)
    P.cyl("barrel", (0, 0, 9.2), 0.28, 5.6, "ek_steel", axis="z", segments=12, bevel=0.03)
    P.cyl("brake", (0, 0, MUZZLE - 0.45), 0.42, 0.9, "ek_dark", axis="z", segments=12, bevel=0.05)
    for s in (-1, 1):
        P.box(f"port{s}", (s * 0.38 - 0.06, -0.2, MUZZLE - 0.7), (s * 0.38 + 0.06, 0.2, MUZZLE - 0.3), "ek_hose", 0.0)
    P.box("front_sight", (-0.06, 0.5, 6.1), (0.06, 0.95, 6.3), "ek_steel", 0.0)
    P.box("rear_sight", (-0.2, 0.95, -2.3), (0.2, 1.4, -2.1), "ek_steel", 0.02)
    P.box("handle", (-0.09, 0.95, 0.9), (0.09, 1.5, 1.1), "ek_steel", 0.02)
    P.box("handle_top", (-0.13, 1.45, 0.84), (0.13, 1.58, 2.3), "ek_steel", 0.02)


def pedestal(P):
    """The pintle's socket: a flange bolted to the floor and a short post."""
    P.cyl("flange", (0, 0.15, 0), 1.6, 0.3, "ek_dark", segments=16, bevel=0.05)
    ek.bolts(P, "flange_bolt", [(1.25 * math.cos(a), 0.34, 1.25 * math.sin(a)) for a in [math.pi * k / 3 for k in range(6)]], "y", 0.12, 0.1)
    P.cyl("socket", (0, 0.85, 0), 0.75, 1.1, "ek_dark", segments=14, bevel=0.06)
    P.cyl("socket_lip", (0, 1.45, 0), 0.9, 0.2, "ek_steel", segments=14, bevel=0.04)


def cradle(P):
    """The cradle turning in the socket: a post, a crosspiece and two arms up to the trunnions at ELBOW."""
    P.cyl("post", (0, 1.85, 0), 0.5, 0.7, "ek_steel", segments=12, bevel=0.04)
    P.box("cross", (-1.05, 2.15, -0.45), (1.05, 2.5, 0.45), "ek_dark", 0.05)
    for s in (-1, 1):
        P.box(f"arm{s}", (s * 0.75, 2.45, -0.45), (s * 1.05, ELBOW, 0.45), "ek_dark", 0.04)
        P.cyl(f"arm_top{s}", (s * 0.9, ELBOW, 0), 0.42, 0.2, "ek_dark", axis="x", segments=12, bevel=0.04)
        P.cyl(f"cap{s}", (s * 1.12, ELBOW, 0), 0.32, 0.14, "ek_steel", axis="x", segments=8, bevel=0.02)


def post(P):
    """The post under the pintle where its gun has to clear the gunner's head: a tube on a flange with four gussets, a thinner one drawn out
    of it and held by a clamp with its lever, and on top the plate the pintle's flange is bolted to, POST over the foot."""
    P.cyl("flange", (0, 0.15, 0), 1.6, 0.3, "ek_dark", segments=16, bevel=0.05)
    ek.bolts(P, "flange_bolt", [(1.28 * math.cos(a), 0.34, 1.28 * math.sin(a)) for a in [math.pi * k / 2 for k in range(4)]], "y", 0.12, 0.1)
    P.cyl("tube", (0, 1.6, 0), 0.82, 2.7, "ek_dark", segments=14, bevel=0.04)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        across, out = (-math.sin(a) * 0.09, math.cos(a) * 0.09), (math.cos(a), math.sin(a))
        P.hull(f"gusset{k}", [(out[0] * r + s * across[0], y, out[1] * r + s * across[1]) for r, y in ((0.7, 0.25), (1.45, 0.25), (1.45, 0.42), (0.7, 1.7))
                              for s in (-1, 1)], "ek_dark", 0.02)
    P.cyl("clamp", (0, 2.95, 0), 1.0, 0.6, "ek_steel", segments=14, bevel=0.05)
    for s in (-1, 1):
        P.box(f"clamp_ear{s}", (0.85, 2.7, min(s * 0.08, s * 0.3)), (1.5, 3.2, max(s * 0.08, s * 0.3)), "ek_steel", 0.03)
    P.cyl("clamp_screw", (1.24, 2.95, 0), 0.13, 1.1, "ek_dark", axis="z", segments=8, bevel=0.0)
    P.tube("clamp_lever", [(1.24, 2.95, 0.5), (1.24, 2.6, 0.62), (1.24, 1.85, 0.7)], 0.1, "ek_steel", sides=8)
    P.cyl("inner", (0, 3.9, 0), 0.6, 1.8, "ek_steel", segments=14, bevel=0.0)
    P.cone("neck", (0, POST - 0.4, 0), 0.6, 1.15, 0.36, "ek_dark", axis="y", segments=14)
    P.cyl("plate", (0, POST - 0.13, 0), 1.65, 0.26, "ek_dark", segments=16, bevel=0.05)


def neck(P):
    """What stands under the column of the game's harpoon guns (its turretbase.mesh: a plate of 3.8 by 1.6 at its foot, NECK over the mount): a short
    tube on a flange, a collar round it, and a plate on top bolted to the column's."""
    P.cyl("flange", (0, 0.14, 0), 1.4, 0.28, "ek_dark", segments=16, bevel=0.05)
    ek.bolts(P, "flange_bolt", [(1.12 * math.cos(a), 0.32, 1.12 * math.sin(a)) for a in [math.pi / 4 + math.pi * k / 2 for k in range(4)]], "y", 0.12, 0.1)
    P.cyl("tube", (0, 0.9, 0), 0.72, 1.5, "ek_steel", segments=14, bevel=0.0)
    P.cyl("collar", (0, 0.86, 0), 0.92, 0.36, "ek_dark", segments=14, bevel=0.05)
    P.box("plate", (-1.75, NECK - 0.24, -0.62), (1.75, NECK + 0.05, 0.74), "ek_dark", 0.04)
    ek.bolts(P, "plate_bolt", [(s * 1.35, NECK - 0.28, 0.06) for s in (-1, 1)], "y", 0.16, 0.12)


def shield(P):
    """A plate in front of the receiver round the barrel's jacket, its edges bent back."""
    for s in (-1, 1):
        P.box(f"side{s}", (s * 0.58, -1.3, 2.6), (s * 1.8, 1.9, 2.75), "ek_green", 0.03)
        P.box(f"wing{s}", (s * 1.65, -1.3, 2.0), (s * 1.8, 1.9, 2.6), "ek_green", 0.03)
    P.box("top", (-0.58, 0.62, 2.6), (0.58, 1.9, 2.75), "ek_green", 0.03)
    P.box("bottom", (-0.58, -1.3, 2.6), (0.58, -0.62, 2.75), "ek_green", 0.03)
    P.box("sight_notch", (-0.25, 1.9, 2.55), (0.25, 2.05, 2.8), "ek_dark", 0.02)


def ammo_can(P):
    """A steel can of rounds: a lid with a latch and a carrying handle, its belt's end showing."""
    P.box("can", (-1.5, 0.0, -0.5), (1.5, 1.75, 0.5), "ek_green", 0.06)
    P.box("lid", (-1.55, 1.7, -0.55), (1.55, 1.95, 0.55), "ek_green", 0.05)
    P.box("latch", (1.55, 1.2, -0.2), (1.68, 1.85, 0.2), "ek_steel", 0.02)
    P.tube("handle", [(-0.6, 1.95, 0.0), (-0.6, 2.25, 0.0), (0.6, 2.25, 0.0), (0.6, 1.95, 0.0)], 0.06, "ek_dark", sides=6)
    P.box("stencil", (-1.0, 0.6, 0.46), (1.0, 1.1, 0.56), "ek_chrome", 0.0)


def ammo_crate(P):
    """A wooden crate of rounds (crate): planked sides on corner battens, a lid nailed down with two battens across, rope handles at its
    ends, its bands dark steel."""
    crate(P, 3.8, 2.3, 4.3, "ek_dark")


def round_(P):
    """The round in flight, as a tracer: a copper bullet with a glowing tail."""
    P.cone("tip", (0, 0, 0.35), 0.1, 0.02, 0.3, "ek_copper", segments=8)
    P.cyl("body", (0, 0, -0.1), 0.1, 0.6, "ek_copper", axis="z", segments=8, bevel=0.0)
    P.cyl("tail", (0, 0, -0.45), 0.08, 0.1, "ek_plug", axis="z", segments=8, bevel=0.0)


def gatling(P):
    """The Gatling gun's body: its trunnions on x at the origin, a housing round the barrels' axis, its drive motor on top to the right and
    the feeder to the left, the grips behind; narrow enough (0.7 either side) to turn between the cradle's arms."""
    P.cyl("housing", (0, 0, -0.6), 0.62, 3.6, "ek_dark", axis="z", segments=16, bevel=0.06)
    P.cyl("rear_cap", (0, 0, -2.55), 0.66, 0.3, "ek_steel", axis="z", segments=16, bevel=0.05)
    P.cyl("front_ring", (0, 0, 1.1), 0.68, 0.4, "ek_steel", axis="z", segments=16, bevel=0.05)
    P.cyl("trunnion", (0, 0, 0), 0.3, 2.2, "ek_steel", axis="x", segments=10, bevel=0.04)
    P.cyl("motor", (0.32, 0.86, -1.1), 0.34, 1.8, "ek_green", axis="z", segments=12, bevel=0.05)
    P.cyl("motor_cap", (0.32, 0.86, -2.1), 0.3, 0.2, "ek_steel", axis="z", segments=12, bevel=0.03)
    P.box("gear", (0.05, 0.4, -0.3), (0.6, 0.9, 0.5), "ek_dark", 0.05)
    P.box("feeder", (-0.68, 0.35, -1.9), (-0.08, 1.0, -0.2), "ek_steel", 0.05)
    P.box("feeder_mouth", (-0.6, 0.95, -1.6), (-0.16, 1.15, -0.6), "ek_dark", 0.03)
    for s in (-1, 1):
        P.tube(f"grip{s}", [(s * 0.42, 0.0, -2.55), (s * 0.42, -0.15, -3.1), (s * 0.42, -0.25, -3.6)], 0.15, "ek_hose", sides=8)
    P.box("trigger", (-0.12, -0.05, -3.2), (0.12, 0.3, -3.0), "ek_steel", 0.02)
    P.box("sight", (-0.1, 0.62, 0.55), (0.1, 1.05, 0.75), "ek_steel", 0.02)


def gatling_barrels(P):
    """The six barrels round the axis with the rotor behind them and two clamps, turning together."""
    P.cyl("rotor", (0, 0, 1.75), 0.55, 1.0, "ek_steel", axis="z", segments=18, bevel=0.05)
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        P.cyl(f"barrel{k}", (0.36 * math.cos(a), 0.36 * math.sin(a), 6.9), 0.13, 9.4, "ek_dark", axis="z", segments=8, bevel=0.0)
    P.cyl("clamp", (0, 0, 6.5), 0.5, 0.3, "ek_steel", axis="z", segments=18, bevel=0.03)
    P.cyl("muzzle_clamp", (0, 0, 11.0), 0.5, 0.35, "ek_steel", axis="z", segments=18, bevel=0.03)


def gatling_feed(P):
    """A can of rounds on a bracket outside the cradle's left arm (it tilts with the gun) and its chute up over to the feeder."""
    P.box("bracket", (-1.32, -0.4, -0.4), (-1.22, 0.4, 0.4), "ek_steel", 0.02)
    P.box("can", (-2.45, -1.4, -1.1), (-1.32, 0.35, 1.0), "ek_green", 0.05)
    P.box("lid", (-2.5, 0.3, -1.15), (-1.27, 0.5, 1.05), "ek_green", 0.04)
    P.tube("chute", [(-1.7, 0.45, -0.3), (-1.7, 1.25, -0.7), (-1.0, 1.45, -1.0), (-0.45, 1.12, -1.1)], 0.17, "ek_hose", sides=8)


def gatling_round(P):
    """The Gatling gun's round in flight: a smaller tracer."""
    P.cone("tip", (0, 0, 0.22), 0.06, 0.012, 0.18, "ek_copper", segments=8)
    P.cyl("body", (0, 0, -0.06), 0.06, 0.38, "ek_copper", axis="z", segments=8, bevel=0.0)
    P.cyl("tail", (0, 0, -0.28), 0.05, 0.06, "ek_plug", axis="z", segments=8, bevel=0.0)


def ammo_can_762(P):
    """A long steel can of linked rifle rounds: a lid with a latch and a handle."""
    P.box("can", (-1.3, 0.0, -0.65), (1.3, 1.6, 0.65), "ek_green", 0.06)
    P.box("lid", (-1.35, 1.55, -0.7), (1.35, 1.8, 0.7), "ek_green", 0.05)
    P.box("latch", (1.35, 1.05, -0.2), (1.48, 1.7, 0.2), "ek_steel", 0.02)
    P.tube("handle", [(-0.5, 1.8, 0.0), (-0.5, 2.05, 0.0), (0.5, 2.05, 0.0), (0.5, 1.8, 0.0)], 0.05, "ek_dark", sides=6)
    P.box("stencil", (-0.9, 0.55, 0.61), (0.9, 1.0, 0.71), "ek_chrome", 0.0)


def crate(P, half_x, half_z, height, band):
    """A wooden crate on corner battens: planked sides, a lid with battens across, rope handles at its ends, a stencil and two bands."""
    rows = 3
    step = height / rows
    for i in range(rows):
        P.box(f"plank{i}", (-half_x, i * step, -half_z), (half_x, (i + 1) * step - 0.05, half_z), "ek_wood", 0.05)
    P.box("lid", (-half_x - 0.05, height, -half_z - 0.05), (half_x + 0.05, height + 0.3, half_z + 0.05), "ek_wood", 0.05)
    for sx in (-1, 1):
        for sz in (-1, 1):
            P.box(f"batten{sx}{sz}", (sx * half_x - 0.25, 0.0, sz * half_z - 0.25), (sx * half_x + 0.25, height + 0.15, sz * half_z + 0.25), "ek_wood", 0.04)
        P.box(f"lid_batten{sx}", (sx * half_x * 0.68 - 0.3, height + 0.3, -half_z - 0.05), (sx * half_x * 0.68 + 0.3, height + 0.5, half_z + 0.05), "ek_wood", 0.03)
        P.tube(f"rope{sx}", [(sx * (half_x + 0.05), height * 0.7, -0.9), (sx * (half_x + 0.5), height * 0.65, -0.6),
                             (sx * (half_x + 0.5), height * 0.65, 0.6), (sx * (half_x + 0.05), height * 0.7, 0.9)], 0.09, "ek_hose", sides=6)
        P.box(f"band{sx}", (sx * half_x * 0.37 - 0.12, 0.06, -half_z - 0.1), (sx * half_x * 0.37 + 0.12, height + 0.38, half_z + 0.1), band, 0.01)
    P.box("stencil", (-half_x * 0.55, height * 0.38, half_z), (half_x * 0.55, height * 0.6, half_z + 0.05), "ek_chrome", 0.0)


def ammo_crate_762(P):
    """A wooden crate of linked rifle rounds, a little smaller than the 12.7 mm crate, its bands painted."""
    crate(P, 3.3, 2.5, 3.6, "ek_red")


def rocket(P):
    """An 80 mm rocket in flight: a body 1 m long, its nose ahead, four fins and the nozzle at its tail."""
    P.cyl("body", (0, 0, -0.5), 0.4, 7.6, "ek_green", axis="z", segments=14, bevel=0.03)
    P.cone("nose", (0, 0, 4.15), 0.4, 0.06, 1.7, "ek_red", segments=14)
    P.cyl("band", (0, 0, 2.6), 0.46, 0.3, "ek_steel", axis="z", segments=14, bevel=0.0)
    P.cone("nozzle", (0, 0, -4.6), 0.22, 0.32, 0.6, "ek_dark", segments=12)
    for k, (dx, dy) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        lo = (min(dx * 0.35, dx * 1.0) if dx else -0.04, min(dy * 0.35, dy * 1.0) if dy else -0.04, -4.5)
        hi = (max(dx * 0.35, dx * 1.0) if dx else 0.04, max(dy * 0.35, dy * 1.0) if dy else 0.04, -3.0)
        P.box(f"fin{k}", lo, hi, "ek_dark", 0.0)


def ammo_rockets(P):
    """A long wooden crate of ten rockets, as long as one, its bands painted red."""
    crate(P, 5.8, 2.6, 2.8, "ek_red")


def launcher_frame(P):
    """The launcher's frame on the MWP1's back (the back mount at the origin, the frame behind it toward -z): the coupling let into the
    body's joint and a closed armoured box behind it (front, back and side plates, a floor), its deck with an eight-sided opening round
    LAUNCHER_TURNTABLE over the well the launcher sinks into, the hatch's hinge pins and brackets at the deck's edges, the lift's two lead
    screws either side of the well, and racks of rockets standing in the four corners the well leaves free."""
    tx, ty, tz = LAUNCHER_TURNTABLE
    r, cut = LAUNCHER_WELL, LAUNCHER_WELL_CUT
    P.cyl("coupling", (0, 0, -0.35), 3.0, 0.9, "ek_dark", axis="z", segments=18, bevel=0.15)
    P.cyl("coupling_hub", (0, 0, -1.0), 1.8, 0.8, "ek_steel", axis="z", segments=14, bevel=0.1)
    bottom, floor = LAUNCHER_FLOOR
    P.box("front", (-5.1, floor - 0.1, -1.7), (5.1, ty - 0.4, -1.2), "ek_green", 0.1)
    P.box("back", (-5.0, floor, -12.55), (5.0, ty - 0.6, tz - r - 0.05), "ek_green", 0.06)
    P.box("floor", (-5.4, bottom, -12.6), (5.4, floor, -1.2), "ek_dark", 0.1)
    for s in (-1, 1):
        P.hull(f"side{s}", [(s * x, y, z) for x in (5.0, 5.45) for y, z in ((floor - 0.1, -1.2), (ty - 0.1, -1.2), (ty - 0.1, -12.6), (floor - 0.1, -12.6))],
               "ek_green", 0.1)
        for i, y in enumerate((-2.6, 2.4)):
            P.box(f"brace{s}{i}", (s * 5.4, y - 0.3, -11.8), (s * 5.6, y + 0.3, -2.0), "ek_dark", 0.04)
    for i, y in enumerate((-2.6, 2.4)):
        P.box(f"back_brace{i}", (-4.8, y - 0.3, -12.75), (4.8, y + 0.3, -12.5), "ek_dark", 0.04)
    # The deck round the opening: slabs ahead, behind and either side, and a triangle in each corner (the opening's eight sides).
    lo, hi = ty - 0.6, ty
    P.box("deck_front", (-5.7, lo, tz + r), (5.7, hi, -0.9), "ek_dark", 0.1)
    P.box("deck_back", (-5.7, lo, -12.9), (5.7, hi, tz - r), "ek_dark", 0.1)
    for s in (-1, 1):
        P.box(f"deck_side{s}", (min(s * r, s * 5.7), lo, tz - r), (max(s * r, s * 5.7), hi, tz + r), "ek_dark", 0.02)
        for t in (-1, 1):
            corner = [(s * r, t * r), (s * (cut - r), t * r), (s * r, t * (cut - r))]
            P.hull(f"deck_corner{s}{t}", [(tx + x, y, tz + z) for x, z in corner for y in (lo, hi)], "ek_dark", 0.0)
    # The hatch's fixed half: a strip on each edge of the deck under its leaf's hinge, the pin through the leaf's knuckle and a bracket at
    # each of its ends.
    hx, hy = LAUNCHER_HINGE
    for s in (-1, 1):
        P.box(f"hinge_strip{s}", (min(s * 5.68, s * 5.78), lo + 0.05, tz - LAUNCHER_HATCH), (max(s * 5.68, s * 5.78), hi - 0.1, tz + LAUNCHER_HATCH),
              "ek_steel", 0.02)
        P.cyl(f"hinge_pin{s}", (s * hx, ty + hy, tz), 0.08, 2 * LAUNCHER_HATCH + 0.7, "ek_steel", axis="z", segments=8, bevel=0.0)
        for t in (-1, 1):
            z0, z1 = tz + t * (LAUNCHER_HATCH + 0.05), tz + t * (LAUNCHER_HATCH + 0.35)
            P.box(f"hinge_bracket{s}{t}", (min(s * 5.6, s * (hx + 0.25)), lo + 0.1, min(z0, z1)), (max(s * 5.6, s * (hx + 0.25)), ty + hy + 0.2, max(z0, z1)),
                  "ek_dark", 0.04)
        # The lift's lead screws, either side of the well under the deck.
        P.cyl(f"lead_screw{s}", (s * 4.8, (floor + lo) / 2, tz), 0.18, lo - floor, "ek_steel", segments=10, bevel=0.0)
    # The racks: rockets standing nose up in the corners outside the well, through two shelves cut along its sides.
    stood = {-1: [(4.5, 4.2), (3.65, 4.2), (4.5, 3.35)], 1: [(4.5, 4.5), (3.65, 4.5), (4.5, 3.65), (2.8, 4.5), (4.5, 2.8)]}
    for t, spots in stood.items():
        wall = 5.75 if t > 0 else tz - r - 0.05 - tz
        for s in (-1, 1):
            for i, (x, z) in enumerate(spots):
                at = (tx + s * x, tz + t * z)
                P.cone(f"stored_nozzle{s}{t}{i}", (at[0], floor + 0.3, at[1]), 0.3, 0.22, 0.6, "ek_dark", axis="y", segments=10)
                P.cyl(f"stored{s}{t}{i}", (at[0], floor + 4.4, at[1]), 0.4, 7.6, "ek_green", segments=10, bevel=0.02)
                P.cone(f"stored_nose{s}{t}{i}", (at[0], floor + 9.05, at[1]), 0.4, 0.06, 1.7, "ek_red", axis="y", segments=10)
            edge = cut + 0.3
            for j, y in enumerate((-3.6, 1.2)):
                shelf = [(s * 4.95, t * abs(wall)), (s * (edge - abs(wall)), t * abs(wall)), (s * 4.95, t * (edge - 4.95))]
                P.hull(f"shelf{s}{t}{j}", [(tx + x, yy, tz + z) for x, z in shelf for yy in (y - 0.15, y + 0.15)], "ek_dark", 0.02)


def launcher_turret(P):
    """The turntable (its origin its middle): the lift's table it stands on, filling the deck's opening, the disc over it, the yoke's
    cheeks up to the trunnions, and the loader at its back with its ram, under the tube box's back at level. Low enough for the tube box's
    back to clear it at every tilt up to straight up (the trunnions LAUNCHER_ELBOW over it)."""
    e = LAUNCHER_ELBOW
    P.cyl("table", (0, -0.15, 0), 4.45, 0.5, "ek_steel", segments=32, bevel=0.04)
    ek.bolts(P, "table_bolt", [(4.38 * math.cos(a), 0.12, 4.38 * math.sin(a)) for a in [math.pi * (k + 0.5) / 6 for k in range(12)]], "y", 0.06, 0.06)
    P.cyl("disc", (0, 0.325, 0), 4.3, 0.55, "ek_dark", segments=32, bevel=0.08)
    P.cyl("hub", (0, 0.625, 0), 1.2, 0.15, "ek_steel", segments=16, bevel=0.03)
    for s in (-1, 1):
        P.hull(f"cheek{s}", [(s * x, y, z) for x in (3.25, 3.7) for y, z in ((0.55, -1.8), (0.55, 1.8), (e + 0.5, 0.8), (e + 0.5, -0.8))],
               "ek_green", 0.08)
        P.cyl(f"boss{s}", (s * 3.6, e, 0), 0.7, 0.6, "ek_steel", axis="x", segments=14, bevel=0.05)
    P.box("loader", (-1.4, 0.55, -4.4), (1.4, 2.1, -3.3), "ek_steel", 0.08)
    P.box("loader_lid", (-1.2, 2.1, -4.3), (1.2, 2.3, -3.4), "ek_dark", 0.04)
    for s in (-1, 1):
        P.cyl(f"ram{s}", (s * 1.6, 1.8, -3.85), 0.25, 1.0, "ek_dark", axis="z", segments=8, bevel=0.02)


def launcher_hatch(P, side, hanging=False):
    """A leaf of the hatch over the well (side 1 the left one, over +x), its origin on its hinge's axis (LAUNCHER_HINGE from the
    turntable's middle, along z): an armour plate from the middle of the opening out to its knuckle, a rib along its inner edge and three across.
    Shut it lies on the deck; opened it turns up, over and down to hang beside the frame's side (hanging: drawn so, for the item)."""
    hx, _ = LAUNCHER_HINGE
    half = 0.175
    h = LAUNCHER_HATCH

    def turned(x, y):
        return (-side * y, side * x) if hanging else (x, y)

    def plate(name, x0, x1, y0, y1, z0, z1, mat, bevel):
        (ax, ay), (bx, by) = turned(side * x0, y0), turned(side * x1, y1)
        P.box(name, (min(ax, bx), min(ay, by), z0), (max(ax, bx), max(ay, by), z1), mat, bevel)

    plate("leaf", -(hx - 0.01), -0.15, -half, half, -h, h, "ek_green", 0.05)
    P.cyl("knuckle", (0, 0, 0), half, 2 * h, "ek_steel", axis="z", segments=10, bevel=0.03)
    plate("rib", -5.7, -5.4, half - 0.02, half + 0.1, -h + 0.2, h - 0.2, "ek_dark", 0.03)
    for i, z in enumerate((-h + 0.4, 0.0, h - 0.4)):
        plate(f"cross{i}", -5.4, -1.0, half - 0.03, half + 0.08, z - 0.15, z + 0.15, "ek_dark", 0.03)


def launcher_tubes(P):
    """The box of twenty tubes (its origin at its trunnions, 0.3 m from its back): the tubes in four rows of five with their bores dark,
    three bands round them, a back plate, side plates, the trunnions' stubs and a lifting eye on top."""
    h = LAUNCHER_BOX_HALF
    for i, (x, y) in enumerate(LAUNCHER_TUBES):
        P.cyl(f"tube{i}", (x, y, 3.0), 0.5, 12.0, "ek_green", axis="z", segments=12, bevel=0.03)
        P.cyl(f"bore{i}", (x, y, LAUNCHER_MOUTH - 0.08), 0.38, 0.06, "ek_hose", axis="z", segments=12, bevel=0.0)
    for i, z in enumerate((-2.3, 2.8, 8.1)):
        P.box(f"band{i}", (-3.1, -h, z - 0.3), (3.1, h, z + 0.3), "ek_dark", 0.05)
    P.box("back", (-3.0, -h + 0.1, -3.15), (3.0, h - 0.1, -2.9), "ek_dark", 0.04)
    for s in (-1, 1):
        P.box(f"side{s}", (s * 2.95, -h + 0.25, -2.5), (s * 3.05, h - 0.25, 7.7), "ek_green", 0.02)
        P.cyl(f"stub{s}", (s * 3.2, 0, 0), 0.45, 0.4, "ek_steel", axis="x", segments=12, bevel=0.03)
    P.box("eye", (-0.15, h - 0.05, 2.5), (0.15, h + 0.2, 3.1), "ek_steel", 0.03)


def part(name, build, m, at=(0.0, 0.0, 0.0)):
    parts = []
    build(ek.Place(parts.append, m, at=at, tag=name))
    return parts


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = ek.materials()
    m["ek_wood"] = tiled_material("Wood", "ConcretePlates0097_23_M.dds", 20, "ConcretePlates0097_23_M_n.dds", rough=0.8, tint=(0.8, 0.74, 0.6))
    # The MWP1's launcher and its rockets keep that walker's paints.
    walker = m | {
        "ek_green": tiled_material("LauncherGreen", "Severe_C_01.dds", 10, rough=0.7, tint=(0.46, 0.55, 0.42)),
        "ek_red": tiled_material("LauncherRed", "redpaintrust.dds", 8, "redpaintrust_n.dds", rough=0.7, tint=(0.7, 0.36, 0.28)),
        "ek_steel": tiled_material("LauncherSteel", ek.GATE[0], 8, ek.GATE[1], rough=0.5, metal=0.6, tint=(0.7, 0.71, 0.69)),
        "ek_dark": tiled_material("LauncherDark", ek.GATE[0], 6, ek.GATE[1], rough=0.55, metal=0.5, tint=(0.32, 0.32, 0.32)),
    }
    used, items = [], []

    def export(name, ob, ground=False):
        if ground:
            settle(ob, 1.0)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, "MadBeepGuns", os.path.join(OUT_DIR, f"madbeep_{name}.mesh")))
        ob.hide_render = True
        items.append((name, ob))

    for name, build in (("mg", gun), ("mg_pedestal", pedestal), ("mg_cradle", cradle), ("mg_shield", shield), ("mg_post", post), ("harpoon_neck", neck)):
        export(name, join(name, part(name, build, m)))
    elbow = (0.0, ELBOW, 0.0)
    export("turret_mg", join("turret_mg", part("item_pedestal", pedestal, m) + part("item_cradle", cradle, m)
                             + part("item_shield", shield, m, elbow) + part("item_gun", gun, m, elbow)), ground=True)
    export("ammo_hmg_can", join("ammo_hmg_can", part("can", ammo_can, m)), ground=True)
    export("ammo_hmg_crate", join("ammo_hmg_crate", part("crate", ammo_crate, m)), ground=True)
    export("mg_round", join("mg_round", part("round", round_, m)))

    for name, build in (("gatling", gatling), ("gatling_barrels", gatling_barrels), ("gatling_feed", gatling_feed)):
        export(name, join(name, part(name, build, m)))
    export("turret_gatling", join("turret_gatling", part("item_pedestal", pedestal, m) + part("item_cradle", cradle, m)
                                  + part("item_feed", gatling_feed, m, elbow) + part("item_gatling", gatling, m, elbow)
                                  + part("item_barrels", gatling_barrels, m, elbow)), ground=True)
    export("gatling_round", join("gatling_round", part("round", gatling_round, m)))
    export("ammo_762_can", join("ammo_762_can", part("can", ammo_can_762, m)), ground=True)
    export("ammo_762_crate", join("ammo_762_crate", part("crate", ammo_crate_762, m)), ground=True)

    for name, build in (("mwp1_launcher", launcher_frame), ("launcher_turret", launcher_turret), ("launcher_tubes", launcher_tubes),
                        ("launcher_hatch_left", lambda P: launcher_hatch(P, 1)), ("launcher_hatch_right", lambda P: launcher_hatch(P, -1))):
        export(name, join(name, part(name, build, walker)))
    turntable = LAUNCHER_TURNTABLE
    trunnions = (turntable[0], turntable[1] + LAUNCHER_ELBOW, turntable[2])
    hinges = {side: (turntable[0] + side * LAUNCHER_HINGE[0], turntable[1] + LAUNCHER_HINGE[1], turntable[2]) for side in (-1, 1)}
    export("pod_launcher", join("pod_launcher", part("item_frame", launcher_frame, walker) + part("item_turret", launcher_turret, walker, turntable)
                                + part("item_tubes", launcher_tubes, walker, trunnions)
                                + [p for side in (-1, 1) for p in part(f"item_hatch{side}", lambda P, s=side: launcher_hatch(P, s, True), walker, hinges[side])]),
           ground=True)
    export("rocket", join("rocket", part("rocket", rocket, walker)))
    export("ammo_rockets", join("ammo_rockets", part("crate", ammo_rockets, walker)), ground=True)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_guns.material"), "MadBeepGuns", used, OUT_DIR)

    if PREVIEW:
        for mat in m.values():
            tint_for_render(mat)
        render_preview(PREVIEW, [item for item in items if item[0] in ("turret_mg", "mg", "ammo_hmg_can", "ammo_hmg_crate", "turret_gatling",
                                                                         "ammo_762_can", "ammo_762_crate", "pod_launcher", "rocket", "ammo_rockets")])


if __name__ == "__main__":
    main()
