"""Builds the MWP1 in Blender (headless) and writes the game meshes: a two-legged walker of about 20 t welded from scrap. A wide
armoured torso with a nose cockpit (a slit to look out of), its engine laid across low in the back of it under two stacks, a joint on
each shoulder and one on its back where a pod is hung, a pelvis under it with the hip housings, and two legs that bend
forward at the knee: a plated thigh, a heavy shin with a ram behind it, and a splayed foot of two toes and a heel spur. Its other legs
(the reverse-joint ones) have the same lengths and feet and bend backward at the knee as a bird's: a haunch plate behind the thigh with
its ram ahead, a spurred hock, a lighter shin plated in front with a tendon ram down its back. Two more sets have four legs and bring a
frame that carries their hips, bolted under the torso over the two-legged ones' hip housings: the spider legs stand splayed round the
body from turrets at the corners of a cradle (a short arm out to a knee as high as the hip, a long shin down to a round clawed foot),
the quadruped legs stand under a spine that reaches out fore and aft of the torso, the fore pair's knees bending forward and the hind
pair's backward (the stock and the reverse-joint legs made smaller, on hooves). The pods: a turret pod (closed, its three gunners
inside, a turret on a cupola by the body and one at each outer corner) and a cargo box; and the armour's three tiers.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_mwp1.py -- <textures dir> <out dir> [--preview <png>] [--reverse|--spider|--quad]
        [--pods <left>,<right>,<back>] [--armour scrap|plates|heavy] [--engine <engine id>] [--picture <png>] [--icons <dir>]

Writes madbeep_mwp1_body.mesh, madbeep_mwp1_thigh.mesh (its origin at the hip, hanging down its -y to the knee, THIGH long),
madbeep_mwp1_shin.mesh (its origin at the knee, down to the ankle, SHIN long), madbeep_mwp1_foot.mesh (its origin at the ankle,
its sole ANKLE under it, the sole's middle SOLE_AHEAD ahead), the reverse-joint legs' madbeep_mwp1_thigh_reverse.mesh and
madbeep_mwp1_shin_reverse.mesh (as the stock ones: their fronts +z, the knee behind), each pair of legs as it stands under the hips
for its item and its icon (madbeep_mwp1_legs.mesh, madbeep_mwp1_legs_reverse.mesh: the origin between the hips, where the legs'
slot has its mount) and madbeep_mwp1.material. The framework bends the legs between the hips and the feet; one set of leg meshes
serves both sides. The many-legged sets: madbeep_mwp1_thigh_spider.mesh, _shin_spider and _foot_spider (a knee that bends
outward: the bones' fronts, +z, are the thigh's top and the shin's outside), madbeep_mwp1_thigh_quad.mesh and _shin_quad (the fore
legs), _thigh_quad_hind and _shin_quad_hind, _foot_quad, each set's frame (madbeep_mwp1_frame_spider.mesh, _frame_quad: the origin
at the legs' slot's mount) and the set standing with its frame for its item and icon (madbeep_mwp1_legs_spider.mesh, _legs_quad).
Each pod at each of its slots (madbeep_mwp1_turrets_<left|right|back>.mesh, madbeep_mwp1_cargo_<...>: the origin at the slot's mount,
POD_MOUNTS), each standing alone for its item and icon (madbeep_mwp1_turrets.mesh, madbeep_mwp1_cargo.mesh: the origin under its
middle), and madbeep_mwp1_armour_<scrap|plates|heavy>.mesh.
--preview shows the stock legs, with --reverse the reverse-joint ones, with --spider or --quad those; the stock pods (a cargo box on the
back), or with --pods those named for the three slots (turrets, cargo or none: --pods turrets,turrets,cargo); with --armour that tier;
with --engine that engine of enginekit's as its slot has it in the body (ENGINE_MOUNT, turned across: its front toward +x).

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 36 by 24
by 30. MadBeepMod has the hips at (+-HIP_X, HIP_Y, HIP_Z), the legs' THIGH, SHIN, ANKLE, SOLE and SOLE_AHEAD and its stand (STAND: the
ground GROUND under the origin when it stands; on the reverse-joint legs STAND_REVERSE, lower), and the many-legged sets' hips, lengths,
soles, splay and stands (SPIDER_*, QUAD_*), the pods' mounts (POD_MOUNTS), their gunners' and turrets' places (POD_GUNNERS, POD_TURRETS),
the engine's mount (ENGINE_MOUNT) and the stacks' tips (STACK_X, STACK_TIP).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import (ARGS, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, placed, reset, tiled_material,
                      tube, write_tiled_materials)
from boatkit import headlamp, materials, render, render_setup, show_tints
import armourkit as ak  # noqa: E402
import enginekit as ek  # noqa: E402

HIP_X, HIP_Y, HIP_Z = 11.0, -16.0, -1.0
THIGH, SHIN, ANKLE = 24.0, 26.0, 4.0
SOLE_W, SOLE_L, SOLE_AHEAD = 11.0, 20.0, 3.0
STAND, STAND_REVERSE = 0.8, 0.736
GROUND = HIP_Y - (STAND * (THIGH + SHIN) + ANKLE)
REVERSE = "--reverse" in ARGS
MOUNT = (0.0, HIP_Y, HIP_Z)

# The spider legs: hips at (+-x, y, the mount's z +- z), each foot out from its hip by the splay (across, along).
SPIDER_HIP = (14.0, -15.0, 14.0)
SPIDER_THIGH, SPIDER_SHIN, SPIDER_ANKLE, SPIDER_SOLE = 20.0, 34.0, 3.0, 9.0
SPIDER_SPLAY, SPIDER_STAND = (20.0, 16.0), 0.75
# Its three pairs' places along (of the hips' z and the splay's): the middle pair stands straight out, as far as the others.
SPIDER_ENDS = (-1, 0, 1)


def spider_splay(side, end):
    return (side * SPIDER_SPLAY[0], end * SPIDER_SPLAY[1]) if end else (side * math.hypot(*SPIDER_SPLAY), 0.0)
# The quadruped legs: the fore and the hind hips (+-x, y, z from the mount's).
QUAD_FORE, QUAD_HIND = (9.0, -15.0, 18.0), (12.0, -15.0, -18.0)
QUAD_THIGH, QUAD_SHIN, QUAD_ANKLE = 22.0, 24.0, 4.0
QUAD_SOLE_W, QUAD_SOLE_L, QUAD_SOLE_AHEAD, QUAD_STAND = 9.0, 12.0, 2.0, 0.85
SET = next((name for name in ("spider", "quad") if "--" + name in ARGS), None)

# The engine: the middle of its underside low in the back of the torso, turned across (its front toward +x), so that the longest of the
# heavy tier (the V20 diesel, 27 long, 13 wide, 13.5 tall) stays inside the body, behind the pilot.
ENGINE_MOUNT = (0.0, -9.5, -7.0)
# The stacks' tips over the back of the roof (+-STACK_X).
STACK_X, STACK_TIP = 7.0, (20.0, -12.7)
# Where a pod is hung (the outer face of its joint) and how its own frame lies there: u out from the body, v up, w along the body (ahead on
# the shoulders, toward +x on the back); "item" stands it alone on the ground.
POD_MOUNTS = {"left": (19.0, 4.0, -1.0), "right": (-19.0, 4.0, -1.0), "back": (0.0, 4.0, -15.5)}
# The turret pod: its gunners' feet (u, v, w; each facing out) and its turrets' feet (u, v, w, the way each faces at rest: radians from out
# toward +w).
POD_GUNNERS = ((5.5, -8.0, -6.0), (5.5, -8.0, 0.0), (5.5, -8.0, 6.0))
POD_TURRETS = ((3.9, 12.0, 0.0, 0.0), (8.3, 7.2, 6.6, math.pi / 4), (8.3, 7.2, -6.6, -math.pi / 4))
PODS = (ARGS[ARGS.index("--pods") + 1].split(",") if "--pods" in ARGS else ["none", "none", "cargo"])
ARMOUR = ARGS[ARGS.index("--armour") + 1] if "--armour" in ARGS else None
ENGINE = ARGS[ARGS.index("--engine") + 1] if "--engine" in ARGS else None


def mats():
    m = materials()
    # Faded olive paint over the plates, the walker's own colour; and a dull khaki for the shins and the pods' covers.
    m["olive"] = tiled_material("Olive", "Severe_C_01.dds", 14, rough=0.75, tint=(0.42, 0.47, 0.3))
    m["khaki"] = tiled_material("Khaki", "Scratch_C_13.dds", 30, "Scratch_C_13_n.dds", rough=0.7, metal=0.2, tint=(0.55, 0.53, 0.38))
    return m


def build_body(m):
    parts = []
    add = parts.append

    # The torso: wide at the shoulders, narrowing and sloping to the nose.
    add(hull("torso", [(x * s, y, z) for s in (-1, 1) for x, y, z in
                       ((16, 10, -14), (16, -10, -14), (15, 11, 8), (16, -11, 10), (10, 9, 14), (12, -10, 13))], m["olive"], 0.4))
    # The nose cockpit standing out of its middle, its front sloped back; a slit across it to look out of, a lip of plate over it.
    add(hull("nose", [(x * s, y, z) for s in (-1, 1) for x, y, z in
                      ((7, 8, 10), (7, -7, 11), (6, 7, 16), (6.5, -6, 18.5), (5, -8, 16))], m["khaki"], 0.3))
    add(box("slit", (-5.2, 3.2, 16.4), (5.2, 4.6, 17.6), m["dark"], 0.1))
    add(hull("visor", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((5.8, 5.0, 16.6), (5.8, 5.6, 18.4), (5.8, 6.4, 16.2))], m["rust"], 0.08))
    # A hatch on top and a ladder of rungs up the back to it.
    add(cylinder("hatch", (0, 10.9, -2), 4.0, 1.2, m["grey"], axis="y", segments=16, bevel=0.2))
    add(box("hatch_handle", (-1.5, 11.6, -2.4), (1.5, 12.2, -1.6), m["steel"], 0.05))
    # Scrap patches welded over the plates, and a red one.
    add(box("patch_l", (15.9, -6, -10), (16.4, 2, -2), m["rust"], 0.06))
    add(box("patch_r", (-16.4, 0, -6), (-15.9, 7, 3), m["red"], 0.06))
    add(hull("patch_front", [(x, y, z) for x, y, z in ((-9, -2, 13.2), (-9, -8, 12.6), (-4, -2, 14.6), (-4, -9, 14.4),
                                                       (-9, -2, 12.4), (-4, -2, 13.8), (-9, -8, 11.8), (-4, -9, 13.6))], m["plate"], 0.05))
    # The headlamps either side of the nose.
    for side in (-1, 1):
        headlamp(add, f"lamp{side}", (side * 9.2, 3.0, 14.6), m, radius=1.3)

    # The pelvis under the torso and the hip housings, the hips' axle through them.
    add(box("pelvis", (-8.5, -20.5, -7), (8.5, -10, 6), m["dark"], 0.4))
    add(box("pelvis_plate", (-9.2, -18, 5.4), (9.2, -11, 7.2), m["olive"], 0.3))
    add(cylinder("hip_axle", (0, HIP_Y, HIP_Z), 2.4, 2 * HIP_X - 2, m["steel"], axis="x", segments=16, bevel=0.1))
    for side in (-1, 1):
        add(cylinder(f"hip_housing{side}", (side * (HIP_X - 3.8), HIP_Y, HIP_Z), 4.6, 3.0, m["olive"], axis="x", segments=18, bevel=0.3))

    # The joints the pods hang on (their outer faces are the slots' mounts, POD_MOUNTS): one on each shoulder, one on the back.
    for side in (-1, 1):
        x, y, z = POD_MOUNTS["left" if side > 0 else "right"]
        add(cylinder(f"shoulder{side}", (x - side * 1.5, y, z), 3.4, 3.0, m["dark"], axis="x", segments=16, bevel=0.2))
        add(cylinder(f"shoulder_bolt{side}", (x, y, z), 1.2, 0.5, m["steel"], axis="x", segments=10, bevel=0.1))
    x, y, z = POD_MOUNTS["back"]
    add(cylinder("back_joint", (x, y, z + 0.85), 3.4, 1.7, m["dark"], axis="z", segments=16, bevel=0.2))
    add(cylinder("back_bolt", (x, y, z), 1.2, 0.5, m["steel"], axis="z", segments=10, bevel=0.1))

    # The engine's louvres low on the back, under the back pod, and two stacks rising from the back of the roof.
    for i in range(3):
        y = -9.2 + 1.5 * i
        add(box(f"louvre{i}", (-9, y, -14.45), (9, y + 0.9, -13.7), m["dark"], 0.05))
    tip_y, tip_z = STACK_TIP
    for side in (-1, 1):
        x = side * STACK_X
        add(tube(f"stack{side}", [(x, 9.5, tip_z + 1.2), (x, 15, tip_z + 1.2), (x, tip_y - 1, tip_z + 0.1)], 1.1, m["dark"], sides=10))
        add(cylinder(f"stack_cap{side}", (x, tip_y - 0.4, tip_z), 1.4, 1.0, m["dark"], axis="y", segments=12, bevel=0.1))
    # A whip antenna off the left shoulder.
    add(tube("antenna", [(13, 10.5, -10), (13, 34, -11.5)], 0.2, m["steel"], sides=6))
    add(cylinder("antenna_base", (13, 10.8, -10), 1.0, 1.2, m["dark"], axis="y", segments=10, bevel=0.1))
    return parts


class PodFrame:
    """A pod's own frame (u out from the body, v up, w along it) at one of its places, into the mount's space (the vehicle's axes, the
    origin at the mount): built once in its frame, a pod comes out mirrored on the right and turned on the back."""

    def __init__(self, place):
        self.place = place

    def p(self, u, v, w):
        return {"left": (u, v, w), "right": (-u, v, w), "back": (w, v, -u), "item": (u - 5.4, v + 9.2, w)}[self.place]

    def axis(self, a):
        return {"u": "z", "v": "y", "w": "x"}[a] if self.place == "back" else {"u": "x", "v": "y", "w": "z"}[a]

    def box(self, name, lo, hi, mat, bevel=0.1):
        a, b = self.p(*lo), self.p(*hi)
        return box(name, tuple(map(min, a, b)), tuple(map(max, a, b)), mat, bevel)

    def hull(self, name, points, mat, bevel=0.1):
        return hull(name, [self.p(*q) for q in points], mat, bevel)

    def cylinder(self, name, centre, radius, depth, mat, axis="v", segments=16, bevel=0.1):
        return cylinder(name, self.p(*centre), radius, depth, mat, axis=self.axis(axis), segments=segments, bevel=bevel)

    def tube(self, name, points, radius, mat, sides=8):
        return tube(name, [self.p(*q) for q in points], radius, mat, sides=sides)


def pod_coupling(f, m, add):
    """The pod's half of the joint: a flange let into the body's joint, and a frame of two bars from it round the pod's inner face."""
    add(f.cylinder("coupling", (0.35, 0, 0), 3.0, 0.9, m["dark"], axis="u", bevel=0.15))
    add(f.cylinder("coupling_hub", (1.0, 0, 0), 1.8, 0.8, m["steel"], axis="u", bevel=0.1))


def build_turret_pod(m, place):
    """The turret pod: a closed box of plates hung on its joint, a cupola on its inner half with a turret on its top, a lower deck outside
    it with a turret at each outer corner; vision slits round it, a door at its +w end; its three gunners sit inside facing out."""
    f = PodFrame(place)
    parts = []
    add = parts.append
    pod_coupling(f, m, add)
    add(f.hull("shell", [(u, v, w * s) for s in (-1, 1) for u, v, w in
                         ((0.8, -8.5, 9.5), (0.8, 5.5, 9.5), (10.5, 5.5, 9.0), (10.5, -7.0, 9.0), (9.4, -8.5, 9.0))], m["olive"], 0.3))
    add(f.box("cupola", (1.3, 5.3, -5.5), (6.5, 10.5, 5.5), m["khaki"], 0.3))
    add(f.box("band", (0.7, -1.5, -9.7), (10.7, -0.7, 9.7), m["dark"], 0.05))
    add(f.box("deck_edge", (6.6, 5.4, -9.2), (10.7, 5.8, 9.2), m["plate"], 0.05))
    # Vision slits: three in the outer face, one in the cupola's.
    for i, w in enumerate((-6.0, 0.0, 6.0)):
        add(f.box(f"slit{i}", (10.4, 1.0, w - 1.8), (10.65, 2.2, w + 1.8), m["dark"], 0.05))
    add(f.box("cupola_slit", (6.4, 7.8, -2.5), (6.65, 8.6, 2.5), m["dark"], 0.05))
    # The door at the +w end, its hinges and handle.
    add(f.box("door", (3.0, -7.6, 9.45), (8.6, 3.6, 9.75), m["rust"], 0.06))
    add(f.box("door_handle", (7.4, -2.6, 9.7), (7.8, -1.0, 10.1), m["steel"], 0.04))
    for i, v in enumerate((-5.8, 1.8)):
        add(f.cylinder(f"hinge{i}", (2.8, v, 9.75), 0.35, 1.6, m["steel"], axis="v", segments=8, bevel=0.05))
    # A pedestal and ring under each turret (its foot at the ring's top).
    for i, (u, v, w, _) in enumerate(POD_TURRETS):
        floor = 10.5 if i == 0 else 5.8
        add(f.cylinder(f"column{i}", (u, (floor + v - 0.6) / 2, w), 1.3, v - 0.6 - floor + 0.2, m["dark"], bevel=0.05))
        add(f.cylinder(f"ring{i}", (u, v - 0.3, w), 2.0, 0.6, m["steel"], bevel=0.12))
    # Grab handles up the cupola for the gunners' way up to the turrets.
    for i, v in enumerate((6.4, 8.4)):
        add(f.tube(f"grab{i}", [(6.5, v, -4.4), (7.1, v, -4.4), (7.1, v, -3.0), (6.5, v, -3.0)], 0.15, m["steel"], sides=6))
    return parts


def build_cargo_pod(m, place):
    """The cargo box: a steel chest hung on its joint, ribbed, its lid hinged along the body's side and padlocked outside, strapped down."""
    f = PodFrame(place)
    parts = []
    add = parts.append
    pod_coupling(f, m, add)
    add(f.box("chest", (0.8, -7.0, -8.7), (9.8, 5.6, 8.7), m["khaki"], 0.3))
    add(f.box("lid", (0.6, 5.5, -8.9), (10.0, 6.6, 8.9), m["olive"], 0.2))
    for i, w in enumerate((-5.6, -1.9, 1.9, 5.6)):
        add(f.box(f"rib{i}", (9.7, -6.6, w - 0.35), (10.15, 5.2, w + 0.35), m["dark"], 0.05))
    for i, w in enumerate((-4.6, 4.6)):
        add(f.tube(f"strap{i}", [(0.5, 6.0, w), (0.5, 6.85, w), (10.25, 6.85, w), (10.45, -6.8, w), (9.0, -7.25, w), (0.9, -7.25, w)],
                   0.18, m["dark"], sides=6))
    for i, w in enumerate((-6.5, 6.5)):
        add(f.cylinder(f"lid_hinge{i}", (1.0, 6.4, w), 0.35, 2.0, m["steel"], axis="w", segments=8, bevel=0.05))
    add(f.box("hasp", (10.0, 3.6, -0.6), (10.35, 6.2, 0.6), m["steel"], 0.04))
    add(f.box("padlock", (10.2, 2.4, -0.5), (10.8, 3.6, 0.5), m["rust"], 0.08))
    for i, s in enumerate((-1, 1)):
        add(f.tube(f"handle{i}", [(3.5, -1.0, s * 8.7), (3.5, -1.0, s * 9.5), (7.0, -1.0, s * 9.5), (7.0, -1.0, s * 8.7)], 0.2, m["steel"], sides=6))
    return parts


def build_armour(m, tier):
    """The armour of tier (armourkit): the scrap plates are sheets over the torso's sides behind the shoulder joints and either side of the
    nose below the lamps; the armour plates cover those and the sides ahead of the joints, the back over the engine and the nose's front
    under the slit; the heavy plating all of that thicker, and the roof either side of the hatch."""
    parts = []
    add = parts.append

    def front_z(y):
        """The torso's front face, sloping back from its foot to its top."""
        return 13.0 + (y + 10.0) / 19.0

    for side in (-1, 1):
        x, out = side * 16.0, "+x" if side > 0 else "-x"
        # The sides behind the shoulder joints, on stand-offs over the patches.
        ak.panel(add, m, tier, f"side_back{side}", ak.rect("x", x, (-8.5, -13.4), (8.5, -5.2)), out, gap=0.6,
                 brackets=[(x, y, z) for y in (-7.0, 7.0) for z in (-12.4, -6.2)])
        # Either side of the nose under the lamps.
        x0, x1 = sorted((side * 7.6, side * 10.6))
        ak.panel(add, m, tier, f"cheek{side}", [(x0, -9.0, front_z(-9.0)), (x1, -9.0, front_z(-9.0)), (x1, 1.0, front_z(1.0)), (x0, 1.0, front_z(1.0))],
                 (0, -0.05, 1), gap=0.4)
        if tier == "scrap":
            continue
        # The sides ahead of the joints, out over the slope of the upper side.
        ak.panel(add, m, tier, f"side_front{side}", ak.rect("x", x, (-9.5, 3.0), (7.5, 9.6)), out, gap=1.0,
                 brackets=[(x, y, z) for y in (-8.5, 0.0) for z in (4.0, 8.6)])
        # The back either side of the back joint, over the engine's louvres.
        x0, x1 = sorted((side * 4.2, side * 14.5))
        ak.panel(add, m, tier, f"back{side}", ak.rect("z", -14.0, (x0, -4.4), (x1, 8.5)), "-z", gap=0.55,
                 brackets=[(x, y, -14.0) for x in (x0 + 0.8, x1 - 0.8) for y in (-3.6, 7.6)])
        if tier == "heavy":
            # The roof between the hatch and the side, ahead of the stacks and the antenna (the roof rises toward the front).
            x0, x1 = sorted((side * 4.6, side * 14.5))
            ak.panel(add, m, tier, f"roof{side}", [(x, 10.0 + (z + 14.0) / 22.0, z) for x, z in ((x0, -8.6), (x1, -8.6), (x1, 6.0), (x0, 6.0))], "+y")
    if tier == "scrap":
        return parts
    # A guard over the engine's louvres.
    ak.grille(add, m, tier, "louvres", ak.rect("z", -14.45, (-9.6, -9.6), (9.6, -5.0)), "-z", 3, gap=0.1)
    # The nose's front under the slit, sloping back to its top.
    ak.panel(add, m, tier, "nose", [(x, y, 16.0 + (7.0 - y) * 2.5 / 13.0) for x, y in ((-5.4, -5.4), (5.4, -5.4), (5.4, 2.4), (-5.4, 2.4))],
             (0, -0.2, 1))
    return parts


def build_thigh(m):
    """The thigh hanging from its hip (the origin) to its knee THIGH under it, its front +z."""
    k = -THIGH
    return [
        cylinder("hip_hub", (0, 0, 0), 3.4, 3.6, m["steel"], axis="x", segments=16, bevel=0.2),
        hull("beam", [(x, y, z) for x in (-2.4, 2.4) for y, z in ((0, -2.8), (0, 2.8), (k, -2.4), (k, 2.4))], m["dark"], 0.3),
        hull("plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.3, -2, 2.4), (3.6, -12, 4.8), (3.0, -20, 3.4), (3.3, -2, 1.0),
                                                                     (3.6, -12, 2.6), (3.0, -20, 1.8))], m["olive"], 0.25),
        cylinder("ram_body", (0, -8, -3.6), 1.2, 9.0, m["grey"], axis="y", segments=12, bevel=0.1),
        cylinder("ram_rod", (0, -17.5, -3.2), 0.6, 9.0, m["steel"], axis="y", segments=10, bevel=0.05),
        cylinder("knee_hub", (0, k, 0), 3.0, 5.0, m["steel"], axis="x", segments=16, bevel=0.2),
    ]


def build_shin(m):
    """The shin from its knee (the origin) to its ankle SHIN under it: a cap over the knee, a heavy calf behind, a ram down its back."""
    a = -SHIN
    return [
        hull("cap", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.2, 3.0, 2.0), (3.6, 0, 4.6), (3.2, -4.0, 3.6), (3.0, -1, 1.0))],
             m["olive"], 0.25),
        hull("calf", [(x * s, y, z) for s in (-1, 1) for x, y, z in
                      ((3.2, -2, -3), (3.2, -2, 3), (4.2, -11, -6.4), (4.2, -11, 3.4), (3.6, -19, -5), (3.6, -19, 2.8), (2.6, -22, -2.6),
                       (2.6, -22, 2.2))], m["khaki"], 0.4),
        hull("shin_plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.0, -4, 3.2), (3.4, -12, 4.0), (2.8, -19, 3.4), (3.0, -4, 1.6),
                                                                          (3.4, -12, 2.2), (2.8, -19, 1.4))], m["olive"], 0.15),
        hull("strut", [(x, y, z) for x in (-1.8, 1.8) for y, z in ((-19, -1.6), (-19, 1.6), (a, -1.2), (a, 1.2))], m["dark"], 0.15),
        cylinder("ram", (0, -15, -6.4), 0.9, 12.0, m["steel"], axis="y", segments=10, bevel=0.08),
        cylinder("ankle_hub", (0, a, 0), 2.3, 5.4, m["steel"], axis="x", segments=14, bevel=0.15),
    ]


def build_thigh_reverse(m):
    """The reverse-joint thigh, as build_thigh's: its knee swings back, so the ram is ahead of it, inside the knee's bend, and a haunch
    plate covers its back."""
    k = -THIGH
    return [
        cylinder("hip_hub", (0, 0, 0), 3.4, 3.6, m["steel"], axis="x", segments=16, bevel=0.2),
        hull("beam", [(x, y, z) for x in (-2.4, 2.4) for y, z in ((0, -2.8), (0, 2.8), (k, -2.4), (k, 2.4))], m["dark"], 0.3),
        hull("haunch", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.3, -1.5, -2.6), (3.8, -9, -5.6), (3.2, -21, -3.6), (3.3, -1.5, -1.0),
                                                                      (3.8, -9, -2.6), (3.2, -21, -1.8))], m["olive"], 0.25),
        cylinder("ram_body", (0, -8, 3.6), 1.2, 9.0, m["grey"], axis="y", segments=12, bevel=0.1),
        cylinder("ram_rod", (0, -17.5, 3.2), 0.6, 9.0, m["steel"], axis="y", segments=10, bevel=0.05),
        cylinder("knee_hub", (0, k, 0), 3.0, 5.0, m["steel"], axis="x", segments=16, bevel=0.2),
    ]


def build_shin_reverse(m):
    """The reverse-joint shin, as build_shin's: a spurred cap over the hock behind the knee, a lighter drum plated in front, and a tendon
    ram down its back, outside the knee's bend."""
    a = -SHIN
    return [
        hull("hock", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.2, 3.0, -2.0), (3.6, 0, -4.6), (3.2, -4.0, -3.6), (3.0, -1, -1.0),
                                                                    (1.4, 4.2, -6.6))], m["olive"], 0.25),
        hull("drum", [(x * s, y, z) for s in (-1, 1) for x, y, z in
                      ((3.2, -2, -3), (3.2, -2, 3), (4.0, -9, -4.2), (4.0, -9, 4.4), (3.4, -17, -3.2), (3.4, -17, 3.6), (2.6, -22, -2.2),
                       (2.6, -22, 2.4))], m["khaki"], 0.4),
        hull("shin_plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.0, -4, 4.0), (3.4, -10, 5.2), (2.8, -19, 4.2), (3.0, -4, 2.0),
                                                                          (3.4, -10, 3.0), (2.8, -19, 2.2))], m["olive"], 0.15),
        hull("strut", [(x, y, z) for x in (-1.8, 1.8) for y, z in ((-19, -1.6), (-19, 1.6), (a, -1.2), (a, 1.2))], m["dark"], 0.15),
        cylinder("ram", (0, -13, -4.4), 0.9, 15.0, m["steel"], axis="y", segments=10, bevel=0.08),
        cylinder("ankle_hub", (0, a, 0), 2.3, 5.4, m["steel"], axis="x", segments=14, bevel=0.15),
    ]


def build_foot(m):
    """The foot under its ankle (the origin): a block over the sole, two toes splayed ahead and a heel spur, all within the sole
    (SOLE_W across, SOLE_L along, its middle SOLE_AHEAD ahead of the ankle, ANKLE under it)."""
    b = -ANKLE
    front, back = SOLE_AHEAD + SOLE_L / 2, SOLE_AHEAD - SOLE_L / 2
    half = SOLE_W / 2
    return [
        cylinder("ankle_hub", (0, 0, 0), 2.0, 6.2, m["dark"], axis="x", segments=14, bevel=0.15),
        hull("block", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((2.6, -0.5, -2.5), (2.6, -0.5, 2.5), (3.6, b + 1.2, -4), (3.6, b + 1.2, 6))],
             m["dark"], 0.3),
        hull("plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.8, b + 0.06, -4.5), (3.8, b + 0.06, 7), (3.8, b + 1.6, -4.5), (3.8, b + 1.6, 7))],
             m["olive"], 0.2),
        hull("toe_l", [(x, y, z) for x, y, z in ((0.6, b, 5), (3.8, b, 5), (half, b, front), (2.2, b, front), (0.6, b + 2, 5), (3.8, b + 2, 5),
                                                (half - 0.4, b + 1.2, front), (2.4, b + 1.2, front))], m["khaki"], 0.2),
        hull("toe_r", [(-x, y, z) for x, y, z in ((0.6, b, 5), (3.8, b, 5), (half, b, front), (2.2, b, front), (0.6, b + 2, 5), (3.8, b + 2, 5),
                                                 (half - 0.4, b + 1.2, front), (2.4, b + 1.2, front))], m["khaki"], 0.2),
        hull("heel", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((2.2, b, -4), (1.4, b, back), (2.2, b + 1.8, -4), (1.0, b + 1.0, back))],
             m["khaki"], 0.2),
    ]


def build_thigh_spider(m):
    """A spider leg's thigh, a short arm from its hip (the origin) out to its knee SPIDER_THIGH along its -y: its front (+z) is its
    top, plated, the ram under it inside the knee's bend."""
    k = -SPIDER_THIGH
    return [
        cylinder("hip_hub", (0, 0, 0), 3.2, 4.4, m["steel"], axis="x", segments=16, bevel=0.2),
        hull("beam", [(x, y, z) for x in (-2.0, 2.0) for y, z in ((0, -2.6), (0, 2.6), (k, -2.2), (k, 2.2))], m["dark"], 0.3),
        hull("plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.0, -2.5, 2.2), (3.4, -10, 4.4), (2.8, -17, 3.2), (3.0, -2.5, 1.0),
                                                                     (3.4, -10, 2.4), (2.8, -17, 1.6))], m["olive"], 0.25),
        cylinder("ram_body", (0, -7, -3.4), 1.1, 8.0, m["grey"], axis="y", segments=12, bevel=0.1),
        cylinder("ram_rod", (0, -14.5, -3.0), 0.55, 7.0, m["steel"], axis="y", segments=10, bevel=0.05),
        cylinder("knee_hub", (0, k, 0), 2.9, 5.0, m["steel"], axis="x", segments=16, bevel=0.2),
    ]


def build_shin_spider(m):
    """A spider leg's shin from its knee (the origin) steeply down to its ankle SPIDER_SHIN under it, its front (+z) the leg's
    outside: a horned cap over the knee, a drum tapering to the ankle plated outside, a ram down its inside."""
    a = -SPIDER_SHIN
    return [
        hull("cap", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.2, 4.0, -1.5), (3.4, 3.0, 3.6), (3.6, 0, 5.0), (3.2, -4.0, 4.2),
                                                                   (3.0, -1, 1.0), (1.2, 6.5, 1.5))], m["olive"], 0.25),
        hull("drum", [(x * s, y, z) for s in (-1, 1) for x, y, z in
                      ((3.0, -2, -3), (3.0, -2, 3), (3.8, -10, -3.6), (3.8, -10, 4.2), (2.6, -24, -2.2), (2.6, -24, 3.0), (1.6, -31, -1.4),
                       (1.6, -31, 1.6))], m["khaki"], 0.4),
        hull("shin_plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((2.8, -6, 4.0), (3.2, -11, 5.2), (2.2, -25, 3.8), (2.8, -6, 2.0),
                                                                          (3.2, -11, 3.0), (2.2, -25, 2.0))], m["olive"], 0.15),
        hull("strut", [(x, y, z) for x in (-1.3, 1.3) for y, z in ((-30, -1.2), (-30, 1.2), (a, -1.0), (a, 1.0))], m["dark"], 0.15),
        cylinder("ram", (0, -12, -4.4), 0.9, 14.0, m["steel"], axis="y", segments=10, bevel=0.08),
        cylinder("ankle_hub", (0, a, 0), 2.0, 4.6, m["steel"], axis="x", segments=14, bevel=0.15),
    ]


def build_foot_spider(m):
    """A spider leg's foot under its ankle (the origin): a round pad with three claws, within its sole (SPIDER_SOLE across, its middle
    under the ankle, SPIDER_ANKLE under it)."""
    b, r = -SPIDER_ANKLE, SPIDER_SOLE / 2
    parts = [
        cylinder("ankle_hub", (0, 0, 0), 1.8, 5.0, m["dark"], axis="x", segments=14, bevel=0.15),
        hull("block", [(x * s, y, z * t) for s in (-1, 1) for t in (-1, 1) for x, y, z in ((1.8, -0.3, 1.8), (2.8, b + 1.0, 2.8))], m["dark"], 0.25),
        cylinder("pad", (0, b + 0.75, 0), r - 0.9, 1.4, m["khaki"], axis="y", segments=16, bevel=0.2),
    ]
    for i in range(3):
        c, s = math.cos(math.radians(120 * i)), math.sin(math.radians(120 * i))
        parts.append(hull(f"claw{i}", [(x * c + z * s, y, z * c - x * s) for x, y, z in
                                       ((-1.1, b, 2.4), (1.1, b, 2.4), (-0.5, b, r), (0.5, b, r), (-1.1, b + 1.9, 2.4), (1.1, b + 1.9, 2.4),
                                        (-0.4, b + 0.7, r), (0.4, b + 0.7, r))], m["olive"], 0.15))
    return parts


def build_foot_quad(m):
    """A quadruped leg's foot under its ankle (the origin): a hoof of two short toes and a heel, within its sole (QUAD_SOLE_W across,
    QUAD_SOLE_L along, its middle QUAD_SOLE_AHEAD ahead of the ankle, QUAD_ANKLE under it)."""
    b = -QUAD_ANKLE
    front, back, half = QUAD_SOLE_AHEAD + QUAD_SOLE_L / 2, QUAD_SOLE_AHEAD - QUAD_SOLE_L / 2, QUAD_SOLE_W / 2
    toe = ((0.5, b, 3.6), (3.4, b, 3.6), (half, b, front), (1.8, b, front), (0.5, b + 1.9, 3.6), (3.4, b + 1.9, 3.6), (half - 0.4, b + 1.1, front),
           (2.0, b + 1.1, front))
    return [
        cylinder("ankle_hub", (0, 0, 0), 1.9, 5.6, m["dark"], axis="x", segments=14, bevel=0.15),
        hull("block", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((2.4, -0.5, -2.2), (2.4, -0.5, 2.2), (3.2, b + 1.2, -3.2), (3.2, b + 1.2, 4.5))],
             m["dark"], 0.3),
        hull("plate", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((3.4, b + 0.06, -3.6), (3.4, b + 0.06, 5), (3.4, b + 1.6, -3.6), (3.4, b + 1.6, 5))],
             m["olive"], 0.2),
        hull("toe_l", list(toe), m["khaki"], 0.2),
        hull("toe_r", [(-x, y, z) for x, y, z in toe], m["khaki"], 0.2),
        hull("heel", [(x * s, y, z) for s in (-1, 1) for x, y, z in ((2.0, b, -3.2), (1.2, b, back), (2.0, b + 1.6, -3.2), (0.9, b + 0.9, back))],
             m["khaki"], 0.2),
    ]


def v(x, y, z):
    """A point of the vehicle as it lies from the legs' slot's mount, a frame's origin."""
    return (x - MOUNT[0], y - MOUNT[1], z - MOUNT[2])


def hip_covers(m):
    """Blanking boxes over the two-legged sets' hip housings and the axle's ends, which the body keeps."""
    return [box(f"hip_cover{side}", v(min(side * 5.2, side * 10.6), -21.2, -6.4), v(max(side * 5.2, side * 10.6), -10.9, 4.4), m["olive"], 0.3)
            for side in (-1, 1)]


def build_frame_spider(m):
    """The spider legs' cradle under the torso: a beam across it fore and aft with a turret at each end, the legs' hips under them,
    rails along the pelvis and braces down to it."""
    hx, hy, hz = SPIDER_HIP
    parts = hip_covers(m)
    add = parts.append
    for end in SPIDER_ENDS:
        z = HIP_Z + end * hz
        add(box(f"beam{end}", v(-(hx - 3.5), hy - 0.4, z - 2), v(hx - 3.5, -9.5, z + 2), m["dark"], 0.3))
        for side in (-1, 1):
            add(cylinder(f"turret{end}{side}", v(side * hx, hy + 3.8, z), 4.2, 3.2, m["olive"], axis="y", segments=18, bevel=0.3))
            add(tube(f"brace{end}{side}", [v(side * (hx - 3), hy + 0.5, z), v(side * 7.5, -19.8, HIP_Z + end * hz * 0.4 + (0 if end else 2.5))], 0.7, m["steel"]))
    for side in (-1, 1):
        add(box(f"rail{side}", v(min(side * 8.9, side * 11.3), hy + 0.4, HIP_Z - hz), v(max(side * 8.9, side * 11.3), -9.7, HIP_Z + hz), m["dark"], 0.3))
    return parts


def build_frame_quad(m):
    """The quadruped legs' frame: a spine under the torso reaching out ahead of it and behind, an axle across each end with the hips'
    housings, struts up to the torso's front and a saddle under the engine pack."""
    fz, hz = HIP_Z + QUAD_FORE[2], HIP_Z + QUAD_HIND[2]
    parts = hip_covers(m)
    add = parts.append
    add(box("spine", v(-4.6, -19.5, hz - 3), v(4.6, -9.8, fz + 3), m["dark"], 0.4))
    for name, (hx, hy, _), z in (("fore", QUAD_FORE, fz), ("hind", QUAD_HIND, hz)):
        add(cylinder(f"axle_{name}", v(0, hy, z), 2.4, 2 * hx - 2, m["steel"], axis="x", segments=16, bevel=0.1))
        for side in (-1, 1):
            add(cylinder(f"housing_{name}{side}", v(side * (hx - 3.8), hy, z), 4.6, 3.0, m["olive"], axis="x", segments=18, bevel=0.3))
    add(box("bumper", v(-5.4, -19, fz + 2.6), v(5.4, -11.6, fz + 4.2), m["olive"], 0.3))
    add(box("tail_plate", v(-5.4, -19, hz - 4.2), v(5.4, -11.6, hz - 2.6), m["rust"], 0.3))
    add(box("saddle", v(-7, -10.5, -21.5), v(7, -7.6, -15.5), m["dark"], 0.3))
    for side in (-1, 1):
        add(tube(f"strut{side}", [v(side * 5.2, -11.5, fz - 1), v(side * 9, -6, 12.4)], 0.7, m["steel"]))
    return parts


def stood(hip, thigh, shin, stand, knee, splay=(0, 0)):
    """Where a leg's thigh, shin and foot stand (game space, each its place and turn) as the framework draws them: the ankle under the
    hip, out by the splay, the leg stretched to stand of its length, the knee bent "forward", "backward" or "outward" (up and out),
    the bones' fronts toward the body's front, an outward knee's toward the knee's side, the toes the way of the splay."""
    hip = Vector(hip)
    reach = stand * (thigh + shin)
    ankle = hip + Vector((splay[0], -math.sqrt(reach ** 2 - splay[0] ** 2 - splay[1] ** 2), splay[1]))
    down = (ankle - hip).normalized()
    front = Vector((0, 1, 0)) if knee == "outward" else Vector((0, 0, 1))
    bend = (front - down * front.dot(down)).normalized()
    cos = (thigh ** 2 + reach ** 2 - shin ** 2) / (2 * thigh * reach)
    knee_at = hip + down * (thigh * cos) + bend * (thigh * math.sqrt(1 - cos * cos) * (-1 if knee == "backward" else 1))

    def bone(top, bottom):
        y = (top - bottom).normalized()
        z = (bend - y * bend.dot(y)).normalized()
        return top, Matrix((y.cross(z), y, z)).transposed()

    toes = math.atan2(splay[0], splay[1]) if splay != (0, 0) else 0.0
    turn = Matrix(((math.cos(toes), 0, math.sin(toes)), (0, 1, 0), (-math.sin(toes), 0, math.cos(toes))))
    return bone(hip, knee_at), bone(knee_at, ankle), (ankle, turn)


def set_legs(name):
    """A many-legged set's legs: each its hip (the vehicle's space), its pieces' names and how it stands (stood's arguments)."""
    if name == "spider":
        hx, hy, hz = SPIDER_HIP
        return [((side * hx, hy, HIP_Z + end * hz), ("thigh_spider", "shin_spider", "foot_spider"),
                 (SPIDER_THIGH, SPIDER_SHIN, SPIDER_STAND, "outward", spider_splay(side, end)))
                for side in (1, -1) for end in SPIDER_ENDS]
    return [((side * hx, hy, HIP_Z + hz), ("thigh_quad" + suffix, "shin_quad" + suffix, "foot_quad"), (QUAD_THIGH, QUAD_SHIN, QUAD_STAND, knee))
            for (hx, hy, hz), suffix, knee in ((QUAD_FORE, "", "forward"), (QUAD_HIND, "_hind", "backward")) for side in (1, -1)]


def set_ground(name):
    """The ground under the origin when it stands on a many-legged set."""
    if name == "spider":
        reach = SPIDER_STAND * (SPIDER_THIGH + SPIDER_SHIN)
        return SPIDER_HIP[1] - math.sqrt(reach ** 2 - SPIDER_SPLAY[0] ** 2 - SPIDER_SPLAY[1] ** 2) - SPIDER_ANKLE
    return QUAD_FORE[1] - QUAD_STAND * (QUAD_THIGH + QUAD_SHIN) - QUAD_ANKLE


def grime(p):
    """The dirt (a vertex colour factor, 1 clean): darker toward the ground, the feet the dirtiest."""
    return 0.65 + 0.35 * max(0.0, min(1.0, (p[1] - GROUND) / 40))


def leg_pose(reverse):
    """Where the legs' pieces stand when it stands: the hip over the ankle, the knee bent forward between them, or backward on the
    reverse-joint legs (Blender's rotations about its x, the game's -x)."""
    reach = (STAND_REVERSE if reverse else STAND) * (THIGH + SHIN)
    hip = math.acos((THIGH ** 2 + reach ** 2 - SHIN ** 2) / (2 * THIGH * reach)) * (-1 if reverse else 1)
    knee_y, knee_z = HIP_Y - THIGH * math.cos(hip), HIP_Z + THIGH * math.sin(hip)
    ankle_y = HIP_Y - reach
    shin = math.atan2(knee_z - HIP_Z, knee_y - ankle_y)
    return hip, (knee_y, knee_z), -shin, ankle_y


def finish(ob, alone=False):
    """The mesh as it is exported: smooth across its flatter edges, its ambient occlusion baked (alone: with nothing else in the scene
    shading it)."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    for mod in list(ob.modifiers):
        ob.modifiers.remove(mod)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(50))
    bpy.ops.object.modifier_apply(modifier=ob.modifiers[-1].name)
    others = [o for o in bpy.context.scene.objects if alone and o is not ob and not o.hide_render]
    for other in others:
        other.hide_render = True
    bake_vertex_ao(ob)
    for other in others:
        other.hide_render = False


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepMwp1"
    m = mats()
    m.update(ak.materials())
    used, objects = [], {}
    for name, parts in (("body", build_body(m)), ("thigh", build_thigh(m)), ("shin", build_shin(m)), ("foot", build_foot(m))):
        ob = objects[name] = join(name, parts)
        finish(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_{name}.mesh"), grime if name == "body" else None)
    for name, build in (("thigh_reverse", build_thigh_reverse), ("shin_reverse", build_shin_reverse)):
        ob = objects[name] = join(name, build(m))
        finish(ob, alone=True)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_{name}.mesh"))

    # The many-legged sets' pieces: the quadruped's bones are the stock and the reverse-joint ones at its legs' lengths.
    for name, build, size in (("thigh_spider", build_thigh_spider, 1), ("shin_spider", build_shin_spider, 1), ("foot_spider", build_foot_spider, 1),
                              ("thigh_quad", build_thigh, QUAD_THIGH / THIGH), ("shin_quad", build_shin, QUAD_SHIN / SHIN),
                              ("thigh_quad_hind", build_thigh_reverse, QUAD_THIGH / THIGH), ("shin_quad_hind", build_shin_reverse, QUAD_SHIN / SHIN),
                              ("foot_quad", build_foot_quad, 1), ("frame_spider", build_frame_spider, 1), ("frame_quad", build_frame_quad, 1)):
        ob = objects[name] = join(name, build(m))
        for vertex in ob.data.vertices:
            vertex.co *= size
        finish(ob, alone=True)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_{name}.mesh"))

    def standing(name, at=(0, 0, 0)):
        """A many-legged set's pieces standing under their hips with its frame, the vehicle's origin at the game point at."""
        to_blender = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
        copies = [placed(objects["frame_" + name], tuple(Vector(MOUNT) + Vector(at)))]
        for hip, pieces, how in set_legs(name):
            for piece, (place, turn) in zip(pieces, stood(hip, *how)):
                copy = placed(objects[piece], tuple(place + Vector(at)))
                copy.rotation_euler = (to_blender @ turn @ to_blender.transposed()).to_euler()
                copies.append(copy)
        return copies

    def legs(reverse, at=(0, 0, 0)):
        """Both legs' pieces standing under the hips, the vehicle's origin at the game point at."""
        hip, (knee_y, knee_z), shin, ankle_y = leg_pose(reverse)
        suffix = "_reverse" if reverse else ""
        return [copy for side in (-1, 1) for copy in (
            placed(objects["thigh" + suffix], (at[0] + side * HIP_X, at[1] + HIP_Y, at[2] + HIP_Z), (hip, 0, 0)),
            placed(objects["shin" + suffix], (at[0] + side * HIP_X, at[1] + knee_y, at[2] + knee_z), (shin, 0, 0)),
            placed(objects["foot"], (at[0] + side * HIP_X, at[1] + ankle_y, at[2] + HIP_Z)))]

    # Each pair of legs as one mesh hanging from the middle between the hips: the item on the ground and its icon.
    for reverse in (False, True):
        name = "legs_reverse" if reverse else "legs"
        copies = legs(reverse, (0, -HIP_Y, -HIP_Z))
        for copy in copies:
            copy.data = copy.data.copy()
        ob = join(name, copies)
        finish(ob, alone=True)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_{name}.mesh"))
        ob.hide_render = True
    for name in ("spider", "quad"):
        copies = standing(name, (-MOUNT[0], -MOUNT[1], -MOUNT[2]))
        for copy in copies:
            copy.data = copy.data.copy()
        ob = join("legs_" + name, copies)
        finish(ob, alone=True)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_legs_{name}.mesh"))
        ob.hide_render = True

    # Each pod at each of its places (the origin at that place's mount) and standing alone (its item and icon); the armour's tiers.
    extras = {}
    for kind, build in (("turrets", build_turret_pod), ("cargo", build_cargo_pod)):
        for place in ("left", "right", "back", "item"):
            name = kind if place == "item" else f"{kind}_{place}"
            ob = extras[name] = join(name, build(m, place))
            finish(ob, alone=True)
            used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_{name}.mesh"))
            ob.hide_render = True
    for tier in ak.TIERS:
        ob = extras["armour_" + tier] = join("armour_" + tier, build_armour(m, tier))
        finish(ob, alone=True)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_mwp1_armour_{tier}.mesh"), grime)
        ob.hide_render = True

    def pods(kinds):
        """The pods named for the left, right and back slots (turrets, cargo or none) at their mounts."""
        copies = [placed(extras[f"{kind}_{place}"], POD_MOUNTS[place]) for kind, place in zip(kinds, ("left", "right", "back")) if kind != "none"]
        for copy in copies:
            copy.hide_render = False
        return copies

    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_mwp1.material"), prefix, used, OUT_DIR)

    if PICTURE:
        picture([objects["body"]], PICTURE, legs(False) + pods(["none", "none", "cargo"]))

    if PREVIEW:
        show_tints(m)
        stand = STAND_REVERSE if REVERSE else STAND
        cam = render_setup(set_ground(SET) if SET else HIP_Y - (stand * (THIGH + SHIN) + ANKLE))
        if SET:
            standing(SET)
        else:
            legs(REVERSE)
        for name, ob in objects.items():
            ob.hide_render = name != "body"
        pods(PODS)
        if ARMOUR:
            extras["armour_" + ARMOUR].hide_render = False
        if ENGINE:
            engine = []
            ek.build(ek.Place(engine.append, ek.materials(), at=ENGINE_MOUNT, turn=90, tag=ENGINE), ENGINE)
            join("engine", engine)
        cam.data.lens = 40
        render(cam, PREVIEW, [("", (120, 20, 150)), ("-rear", (-110, 40, -140)), ("-side", (-190, -20, 0)), ("-front", (0, -10, 190))],
               target=(0, -24, 0))


main()
