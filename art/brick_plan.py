"""The Brick's measures and the few helpers its scripts share (build_brick.py, brick_bodies.py, brick_armour.py), in the vehicle's space: units
of 10 cm, x across (+x the left, the driver at -x), y up, z forward, the physics box 24 by 10 by 78 round the origin. The ground is at y -8.5.
"""
from blendkit import vary
from brick_gatekit import Face
from formkit import Body

SIDES = (-1, 1)
# The axles' places along z, their height and the bare wheel's radius (Brick.cs has the wheels).
FRONT_Z, REAR_Z, HUB, WHEEL = 26.0, -18.0, -3.0, 5.5
# The girders' middles across, their foot and top; the tail timber's middle and the front beam's along z, the front beam's middle and half height.
RAIL_X, RAIL_LOW, RAIL_TOP, TAIL_Z, BEAM_Z, BEAM_Y, BEAM_H = 4.6, -0.7, 3.0, -38.3, 38.0, -0.4, 1.8
# The cab's posts: their middles across, back and front, their section, their tops (by side and end: one lost its cap); the floor; the head
# beams (low, top) and the roof boards' top.
POST_X, POST_BACK, POST_FRONT, POST = 10.1, 3.35, 17.2, 2.4
POST_TOPS = {(-1, 0): 22.2, (1, 0): 21.4, (-1, 1): 22.4, (1, 1): 22.2}
FLOOR, HEAD, ROOF_TOP = 4.0, (18.3, 19.5), 20.25
# The bench's three seats across, the cushions' middle along z and their top (Brick.cs has the seats' points).
SEATS, SEAT_Z, SEAT_TOP = (-6.0, 0.0, 6.0), 9.5, 8.5
# The slit in the front wall (low, high), where the yellow shutter begins; the doors' slots (low, high, back, front).
SLIT, SPLIT, SLOT = (16.1, 17.8), 2.35, (16.0, 17.35, 8.1, 13.3)
# The hatch in the roof: x and z from, to.
HATCH = (0.2, 5.7, 7.2, 13.0)
# The lid: a barge's round side of radius LID_R, its stations (z, half width, bottom, top, squareness), its eaves (degrees up from the left and
# from the right) and its two plates (z, z, lift).
LID_R = 9.9
LID = Body([(z, LID_R, top - 2 * LID_R, top, 2) for z, top in ((17.7, 13.95), (24.0, 14.05), (30.0, 13.95), (34.0, 13.5), (36.4, 13.1))])
EAVE = (43.4, 136.6)
LAPS = ((18.0, 27.9, 0.0), (27.1, 36.2, 0.3))
# The nose gate's posts and the plane its portcullis runs in; an engine's foot (Brick.cs has it).
NOSE_X, NOSE_Z, NOSE_TOP = 8.3, 37.4, 12.5
ENGINE = (0.0, 2.6, 26.4)
# The left lamp, the other its mirror image (Brick.cs' lights stand just ahead of their glasses), and the exhaust's end (Brick.cs' outlet).
LAMP, EXHAUST_END = (10.9, 6.5, 38.7), (12.0, -2.0, -10.0)
# The bodies: their sides' outer face, their floor's top, their front and back. Over the hind wheels nothing of them is lower than y 4.5: the
# off-road tyres' tops on the hardest bump.
BED_X, BED_TOP, BED_FRONT, BED_BACK = 12.1, 5.5, 0.6, -38.8
# The passenger box's rows (the cushions' middles along z), the gun platform's tiers (floor, from, to) and its gunners' stools along z; a gun's foot
# stands 3.5 behind its gunner's feet and 8.3 over them, the feet 1.5 behind the stool's middle (Brick.cs has them all).
ROWS = (-6.1, -14.1, -22.1, -30.1)
TIERS = ((5.5, BED_FRONT, -12.6), (8.0, -12.6, -25.6), (10.5, -25.6, BED_BACK))
STOOLS, GUN_BACK, GUN_UP = (-3.6, -16.6, -29.6), 5.0, 8.3


def side_face(s, x):
    """The upright face at x out on side s, looking out; its across runs forward on the right side and back on the left."""
    return Face((s * x, 0, 0), (0, 0, -s), (0, 1, 0))


def along(s, z0, z1):
    """z0..z1 as a side_face's across."""
    return (z0, z1) if s < 0 else (-z1, -z0)


def back_face(z):
    """The upright face at z looking back; its across runs to the right (-x)."""
    return Face((0, 0, z), (-1, 0, 0), (0, 1, 0))


def collector(parts, rng, shade=(0.86, 1.0)):
    """An `add` that gives every mesh its own place in its texture and a shade of its own, and a `more` for lists."""
    def add(ob):
        if ob.type == "MESH" and ob.data.attributes.get("uv_shift") is None:
            vary(ob, rng, shade)
        parts.append(ob)
        return ob

    def more(obs):
        for ob in obs:
            add(ob)
    return add, more
