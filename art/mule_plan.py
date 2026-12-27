"""The Mule's measures, which its body, its attachments and its armour share (game space, units of 10 cm: x across, -x the driver's side, y up, z
forward, the origin in the middle of the physics box). The positions in src/MadBeep/Vehicles/Mule.cs are these."""

WHEEL_RADIUS, WHEEL_WIDTH = 5.0, 3.2
WHEEL_X, FRONT_Z, REAR_Z = 10.0, 25.0, -18.0
# The rear wheels are twins: each pair's middle across, one tyre's width and the gap between the two.
REAR_X, TWIN_WIDTH, TWIN_GAP = 8.9, 2.9, 0.3
TWIN_HALF = TWIN_WIDTH + TWIN_GAP / 2
# The frame rails' middles across and their top; the bumper's face and the frame's back end.
RAIL_X, RAIL_TOP, NOSE_Z, TAIL_Z = 4.6, 3.0, 39.0, -38.8
# The engine's mount (the middle of its underside): low between the rails, its manifolds clear over them.
ENGINE = (0.0, 2.4, 26.5)
# The stall over it: its posts across and the ends of its roof along z, the roof's top over the posts at the driver's low side and at the high one.
STALL_X, STALL_Z0, STALL_Z1, STALL_LOW, STALL_HIGH = 7.0, 18.7, 34.3, 11.7, 15.0
# The cab: its half width, its back, its front, its floor's top, the doors' tops, the roof.
CAB_X, CAB_BACK, CAB_FRONT, CAB_FLOOR, BELT_Y, ROOF_Y = 10.4, 2.0, 18.3, 4.0, 11.5, 19.5
# Its corner posts' middles across and along; its walls' outer face.
POST_X, POST_BACK, POST_FRONT = 9.6, 2.9, 17.2
WALL_X = POST_X + 1.05
# The bench: the three riders across (the driver at -x), the cushions' middle along z, their top.
SEATS, SEAT_Z, SEAT_TOP = (-6.0, 0.0, 6.0), 9.5, 8.5
# The attachments' floor: its top, front and back; their sides' half width.
BED_TOP, BED_FRONT, BED_BACK, BED_X = 5.5, 0.6, TAIL_Z, 11.6
# How much lower the lifted suspension holds the wheels at rest.
LIFT = 1.5
# The lamp's glass over the stall's left front corner, the lantern's light on its pole.
LAMP, LANTERN = (7.0, 16.0, 36.4), (-9.4, 11.0, 41.0)
# The stovepipe up the cab's back left corner: its middle (x, z) and its mouth's height under its hat.
STACK_X, STACK_Z, STACK_TOP = 9.4, 1.3, 24.0
# The mudguards: the undersides of the front ones' and the rear ones' tops (a balloon tyre at rest reaches y 3.25), and how far out they reach.
GUARD_TOP, REAR_GUARD_TOP = 3.9, 3.15
GUARD_X, REAR_GUARD_X = 12.5, REAR_X + TWIN_HALF + 0.4
# The passenger box's rows (the cushions' middles along z; the first one's toes just clear the box's front) and its seats across.
BUS_ROWS, BUS_X = (-6.0, -13.0, -20.0, -27.0, -34.0), 7.4
# The gun platform's tiers (their floors' tops and z ranges, front to back) and the gunners' cushions' middles along z; each gun's foot stands
# TURRET_BEHIND behind its gunner's feet and TURRET_UP over them.
TIERS = ((BED_TOP, BED_FRONT, -12.6), (BED_TOP + 2.5, -12.6, -25.6), (BED_TOP + 5.0, -25.6, BED_BACK))
GUNNER_ZS = (-3.6, -16.6, -29.6)
TURRET_BEHIND, TURRET_UP = 3.5, 8.3
# The fuel tank's vessel: its half width and half height, its middle's height, its ends.
VESSEL_X, VESSEL_Y, VESSEL_AT, VESSEL_Z = 8.8, 5.8, BED_TOP + 0.9 + 5.8, (-37.6, -0.8)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
DOWN = (0, -1, 0)
