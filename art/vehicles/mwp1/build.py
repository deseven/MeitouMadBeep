"""Builds the MWP1 in Blender (headless) and writes its game meshes: a two-legged walker of about 20 t that a yard with a crane made of ship and mill
plate, thick plates lapped, riveted and bolted on a frame of girders: a broad torso with the pilot in a nose before it and the engine low in its back,
a joint on each shoulder and on its back for a pod, a pelvis, and legs that bend forward at the knee. With it the other sets of legs (bent backward as
a bird's; six and four with a frame that carries their hips), the pods and the armour; its rocket launcher build_guns.py writes.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/mwp1/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

What a part is and why stands in the file that makes it: form.py (the measures, the yard's ways with plates, the paints, the dirt), torso.py,
fittings.py and ends.py (the body), legs.py, spider.py and frames.py (the legs) with drive.py (the rams that move them),
pods.py, arm.py, launcher.py, armour.py and guards.py (the armour on the legs). Written, each as madbeep_mwp1_<name>.mesh, with one
madbeep_mwp1.material:
- body; armour_scrap, armour_plates and armour_heavy over it; joint_cover on a joint with no pod (the origin at the slot's mount, out along +x).
- thigh (the origin at the hip, THIGH down -y to the knee), shin (at the knee, SHIN down to the ankle) and foot (at the ankle, its sole ANKLE under it,
  the sole's middle SOLE_AHEAD ahead), and with _reverse, _quad, _quad_hind (the hind legs) and _spider the other sets' own: the fronts are +z, on the
  spider's, whose knee bends outward, the thigh's top and the shin's outside. The framework bends them between hips and feet; one mesh serves both sides.
- frame_spider and frame_quad (the origin at the legs' slot's mount); legs, legs_reverse, legs_spider and legs_quad: each set as it stands, for its item
  and icon (the same origin).
- every thigh, every shin and both frames under armour, drawn in the place of the bare ones: with _scrap (no shin), _plates and _heavy after their names.
- cargo_left, cargo_right and cargo_back (the origin at the slot's mount), cargo for the item and icon (on the ground under its middle).
- the weapon arm: arm_left and arm_right (its shoulder, the origin at the slot's mount), upperarm_<length> (down -y from the shoulder's hinge), elbow,
  yoke_left and yoke_right (at the elbow, turning about y), forearm_left and forearm_right (on the trunnions, +z along it, tilting about x), port_cover
  (at the place of a gun that is not there); arm, the left one whole as the stock legs hold it at rest, for the item and icon.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the middle of the physics box, 36 by 24 by 30). The mod's
code (Vehicles/Mwp1.cs, Components.Mwp1Arm) has the same figures: the hips (+-HIP_X, HIP_Y, HIP_Z), THIGH, SHIN, ANKLE, SOLE_W, SOLE_L and SOLE_AHEAD;
STAND (how far stretched the legs stand, the ground GROUND under the origin; STAND_REVERSE, lower); the other sets' hips, lengths, soles, splay and
stands (SPIDER_*, QUAD_*); the pods' mounts (POD_MOUNTS); the weapon arm's joints, boxes and guns and how each set of legs holds it (ARM_*); the
headlights (LAMP); the stacks' tips (STACK_X, STACK_TIP); and the engine's mount (ENGINE_MOUNT: the middle of its underside, turned across with its
front toward +x, so that the longest of its tier, the V20 diesel, 27 long, 13 wide and 13.5 tall, stays inside the body behind the pilot).
"""
import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import OUT_DIR, PICTURE, picture, placed, reset, write_tiled_materials  # noqa: E402
from vehicles.mwp1 import arm  # noqa: E402
from vehicles.mwp1 import armour  # noqa: E402
from vehicles.mwp1 import form  # noqa: E402
from vehicles.mwp1 import frames  # noqa: E402
from vehicles.mwp1 import guards  # noqa: E402
from vehicles.mwp1 import legs  # noqa: E402
from vehicles.mwp1 import pods  # noqa: E402
from vehicles.mwp1 import spider  # noqa: E402
from vehicles.mwp1 import torso  # noqa: E402
from vehicles.mwp1.form import (ARM_HOLDS, ARM_LENGTHS, ARM_SHOULDER, ARM_TRUNNION, HIP_X, HIP_Y, HIP_Z, MOUNT, POD_MOUNTS, PREFIX, QUAD_FORE, QUAD_HIND,  # noqa: E402
                                QUAD_SHIN, QUAD_STAND, QUAD_THIGH, SHIN, SPIDER_ENDS, SPIDER_HIP, SPIDER_SHIN, SPIDER_STAND, SPIDER_THIGH, STAND, STAND_REVERSE, THIGH,
                                spider_splay, weather)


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


def leg_pose(reverse):
    """Where the legs' pieces stand when it stands: the hip over the ankle, the knee bent forward between them, or backward on the
    reverse-joint legs (Blender's rotations about its x, the game's -x)."""
    reach = (STAND_REVERSE if reverse else STAND) * (THIGH + SHIN)
    hip = math.acos((THIGH ** 2 + reach ** 2 - SHIN ** 2) / (2 * THIGH * reach)) * (-1 if reverse else 1)
    knee_y, knee_z = HIP_Y - THIGH * math.cos(hip), HIP_Z + THIGH * math.sin(hip)
    ankle_y = HIP_Y - reach
    shin = math.atan2(knee_z - HIP_Z, knee_y - ankle_y)
    return hip, (knee_y, knee_z), -shin, ankle_y


def pair(made, reverse, at=(0, 0, 0)):
    """Both legs of a two-legged set standing, the middle between the hips at the game point at."""
    hip, (knee_y, knee_z), shin, ankle_y = leg_pose(reverse)
    suffix, (x, y, z) = "_reverse" if reverse else "", at
    return [copy for side in (-1, 1) for copy in (
        placed(made["thigh" + suffix], (x + side * HIP_X, y, z), (hip, 0, 0)),
        placed(made["shin" + suffix], (x + side * HIP_X, y + knee_y - HIP_Y, z + knee_z - HIP_Z), (shin, 0, 0)),
        placed(made["foot"], (x + side * HIP_X, y + ankle_y - HIP_Y, z)))]


def standing(made, name):
    """A many-legged set's pieces standing under their hips with its frame, the legs' mount at the origin."""
    to_blender = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    copies = [placed(made["frame_" + name], (0, 0, 0))]
    for hip, pieces, how in set_legs(name):
        for piece, (place, turn) in zip(pieces, stood(hip, *how)):
            copy = placed(made[piece], tuple(place - Vector(MOUNT)))
            copy.rotation_euler = (to_blender @ turn @ to_blender.transposed()).to_euler()
            copies.append(copy)
    return copies


FLIP = Matrix(((-1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def arm_frames(side, mount, pose, raise_, length):
    """The arm's parts on a shoulder at pose (the turn out to its side and the tilt up, in degrees), held raised and long so (as
    Mwp1Pods.HeldArm has it): each as the game space's matrix (column vectors) that takes its origin, in order upper arm, elbow,
    yoke, forearm."""
    turn, tilt, r = (math.radians(a) for a in (*pose, raise_))
    shoulder = Vector((mount[0] + side * ARM_SHOULDER[0], mount[1] + ARM_SHOULDER[1], mount[2] + ARM_SHOULDER[2]))
    elbow = Matrix.Translation(shoulder + Vector((side * math.sin(r), -math.cos(r), 0)) * length)
    turned = elbow @ Matrix.Rotation(side * turn, 4, "Y")
    return [Matrix.Translation(shoulder) @ Matrix.Rotation(side * r, 4, "Z"), elbow, turned,
            turned @ Matrix.Translation((0, -ARM_TRUNNION, 0)) @ Matrix.Rotation(-tilt, 4, "X")]


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = form.materials()
    used, made = [], {}

    def write(name, parts, dirt=None, turn=None):
        made[name], materials = form.write(name, parts, dirt, turn)
        used.extend(materials)
        return made[name]

    def piece(name, build, seed, kind, turn=None):
        """A leg's piece or a frame: bare, and in each stage of the armour that covers something of it."""
        for stage in (None, *guards.STAGES.get(kind, ())):
            write(f"{name}_{stage}" if stage else name, legs.made(build, seed, m, *([stage] if stage else [])), legs.leg_dirt(kind), turn)

    body = write("body", torso.build_body(m), torso.body_dirt())
    round_, thigh, shin = Matrix.Rotation(math.pi, 4, "Z"), Matrix.Scale(QUAD_THIGH / THIGH, 4), Matrix.Scale(QUAD_SHIN / SHIN, 4)
    for name, build, seed, turn in (("thigh", legs.thigh, 31, None), ("shin", legs.shin, 32, None), ("foot", legs.foot, 33, None),
                                    ("thigh_reverse", legs.thigh_reverse, 34, round_), ("shin_reverse", legs.shin_reverse, 35, None),
                                    ("thigh_quad", legs.thigh, 31, thigh), ("shin_quad", legs.shin, 32, shin), ("foot_quad", legs.hoof, 36, None),
                                    ("thigh_quad_hind", legs.thigh_reverse, 34, round_ @ thigh), ("shin_quad_hind", legs.shin_reverse, 35, shin)):
        piece(name, build, seed, name.split("_")[0], turn)
    for name, build, seed, kind, turn in (("thigh_spider", spider.thigh, 51, "thigh", None), ("shin_spider", spider.shin, 52, "shin", None), ("foot_spider", spider.foot, 53, "foot", None),
                                          ("frame_spider", frames.frame_spider, 54, "frame", frames.MOVE), ("frame_quad", frames.frame_quad, 55, "frame", frames.MOVE)):
        piece(name, build, seed, kind, turn)

    # Each set standing under the hips, its pieces' meshes copied, as the item on the ground and for its icon.
    for name, copies in (("legs", pair(made, False)), ("legs_reverse", pair(made, True)), ("legs_spider", standing(made, "spider")), ("legs_quad", standing(made, "quad"))):
        for copy in copies:
            copy.data = copy.data.copy()
        write(name, copies, weather(-46.0, -14.0, 0.8, mud=(-41.0, -27.0, 0.9)) if name == "legs" else None)

    for place, turn in pods.PLACES.items():
        write("cargo" if place == "item" else f"cargo_{place}", pods.cargo(m), pods.cargo_dirt(place), turn)
    write("joint_cover", legs.made(pods.bridge, 66, m))
    write("port_cover", legs.made(arm.plug, 67, m))
    # The arm: its shoulder, yoke and forearm on each side, its elbow, a beam for each length; and the left arm whole as the stock legs hold it at rest.
    for place, side, turn in (("left", 1, None), ("right", -1, arm.MIRROR)):
        write(f"arm_{place}", legs.made(arm.shoulder, 61, m), arm.dirt("shoulder"), turn)
        write(f"yoke_{place}", legs.made(arm.fork, 62, m), arm.dirt("fork"), turn)
        write(f"forearm_{place}", legs.made(arm.box, 63, m), arm.dirt("box", side), turn)
    write("elbow", legs.made(arm.elbow, 64, m), arm.dirt("elbow"))
    for length in ARM_LENGTHS:
        write(f"upperarm_{length:.0f}", legs.made(lambda y, paints: arm.upper_arm(y, paints, length), 65, m), arm.dirt("upper"))
    raised, length = ARM_HOLDS["forward"]
    pieces = [placed(made[name], (0, 0, 0)) for name in ("arm_left", f"upperarm_{length:.0f}", "elbow", "yoke_left", "forearm_left")]
    for piece, game in zip(pieces, [Matrix.Identity(4)] + arm_frames(1, (0.0, 0.0, 0.0), (0.0, 0.0), raised, length)):
        piece.data = piece.data.copy()
        piece.data.transform(FLIP @ game @ FLIP)
        for i, mat in enumerate(piece.data.materials):
            piece.data.materials[i] = m["edge"] if mat is m["bare"] else mat
    low, high = ([op(v.co[k] for piece in pieces for v in piece.data.vertices) for k in range(3)] for op in (min, max))
    write("arm", pieces, arm.dirt("upper"), Matrix.Translation((-(low[0] + high[0]) / 2, -(low[1] + high[1]) / 2, -low[2])))
    for tier in armour.TIERS:
        write(f"armour_{tier}", *armour.build(m, tier))

    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_mwp1.material"), PREFIX, used, OUT_DIR)
    if PICTURE:
        for ob in made.values():
            ob.hide_render = False
        picture([body], PICTURE, pair(made, False, (0, HIP_Y, HIP_Z)) + [placed(made["cargo_back"], POD_MOUNTS["back"])])


main()
