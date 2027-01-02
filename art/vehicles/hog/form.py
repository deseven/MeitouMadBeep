"""The Hog's measures."""

GROUND = -9.0
# The front wheels: their radius and width, their hubs at rest (+-x, y, z).
WHEEL_RADIUS, WHEEL_WIDTH = 4.5, 3.0
WHEEL_X, WHEEL_Y, FRONT_Z = 10.5, -4.5, 23.0
# The tracks: their middle across, the belt's width, a link's thickness (the belt's line is its inner face) and length.
TRACK_X, TRACK_WIDTH, LINK_THICK, LINK_LENGTH = 10.5, 4.0, 0.6, 1.35
ROAD_RADIUS, BOGIE_RADIUS, SPROCKET_RADIUS, IDLER_RADIUS, TRACK_WHEEL_WIDTH = 2.4, 2.0, 3.0, 2.8, 3.0
# The hubs' height at rest of the full track's road wheels and of the half-track's smaller bogie wheels (their soles level).
ROAD_Y, BOGIE_Y = -6.0, -6.4
# The half-track's rear units: the sprocket and the idler (z, y), the two bogies' middles and their wheels (z, BOGIE_SPREAD ahead of and
# behind each middle), the belt's links.
HALF_SPROCKET, HALF_IDLER = (-3.5, -5.2), (-28.0, -5.2)
HALF_BOGIES, BOGIE_SPREAD, HALF_LINKS = (-11.0, -20.0), 2.2, 46
HALF_ROADS = tuple(z + d for z in HALF_BOGIES for d in (BOGIE_SPREAD, -BOGIE_SPREAD))
# The full track: the sprocket and the idler (z, y), the road wheels (z), the belt's links.
FULL_SPROCKET, FULL_IDLER = (26.5, -4.6), (-28.6, -5.2)
FULL_ROADS, FULL_LINKS = (17.0, 7.0, -3.0, -13.0, -23.0), 90
# The hull tub between the tracks: its half width, its bottom, the top of what must stay that narrow; narrower still under the bonnet (the
# half-track's springs stand beside it there).
HULL_X, HULL_BOTTOM, HULL_TOP, NOSE_X = 7.5, -4.6, -0.8, 4.5
# The bonnet: its top at the cowl, the slats' face, the cowl (the cab's front).
BONNET_Y, GRILLE_Z, COWL_Z = 11.0, 31.0, 14.0
# The cab: its back, its floor's top, the beltline (the windows' sills).
CAB_BACK, CAB_FLOOR, BELT_Y = -2.0, 2.0, 9.5
# The bench: the three riders across (the driver at -x), their hips along z, the cushions' top.
SEATS, SEAT_Z, SEAT_TOP = (-7.0, 0.0, 7.0), 6.6, 6.5
# The bed: its top, front and back, its half width.
BED_TOP, BED_FRONT, BED_BACK, BED_X = 2.0, -2.5, -30.5, 11.6
# The engine's place (Hog.cs's mount): the middle of its underside, on its bearers across the chassis rails; the rails' middles across.
ENGINE, RAIL_X = (0.0, 0.0, 21.4), 5.4
# The cab's posts: their middles across, the front ones and the rear ones along.
POST_X, POST_Z, REAR_Z = 10.75, COWL_Z - 0.45, CAB_BACK + 0.75
# The headlamp's glass: Hog.cs's light stands just ahead of it.
LAMP = (4.7, 14.7, 32.2)
# The exhaust stack before the cab's right post (-x, z), its tip's height over the cab's roof; the tip is cut back, its mouth STACK_BACK behind the
# stack.
STACK_X, STACK_Z, STACK_TOP = 9.5, 16.4, 22.5
STACK_BACK = 0.4
# The pockets for stakes along the deck's edge (z), by side.
STAKES = {1: (-5.2, -14.0, -27.4), -1: (-5.2, -13.0, -27.4)}
# The troop cabin: the riders' hips along (7.5 across), the top of its canvas and the bows under it.
CABIN_ROWS, CABIN_ROOF, CABIN_BOWS = (-8.0, -16.0, -24.0), 20.05, (-3.7, -12.4, -21.0, -29.4)
# The gun deck: its bench's riders' hips (the cab's seats across, facing back), the turrets' feet (+-x, y, z), the gunners' hips across and how far
# out their tubs reach.
DECK_SEAT_Z, TURRET, GUNNER_X, TUB_X = -6.0, (4.5, 10.3, -25.5), 9.5, 13.5
