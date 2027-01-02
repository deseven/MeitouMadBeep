"""Builds the Loris in Blender (headless): a long plain truck built for steam. A low deck of boards over the front axle, a lamp in each of its front
corners and mudguards bent from sheet under it; a cab of sheet and angle iron for three with a flat front, two doors and a flat roof; right behind it,
on a platform across the frame, the upright boiler on its firebox: the feed water in a tank on its right, on its left the coal in a bunker of boards and
the stoker's place before the fire door. Behind the platform the bare frame, on which the bodies lie, with the bearers and the pipes of the steam engine between its
rails (the engine's own meshes are build_steam.py's).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/loris/build.py -- <textures dir> <out dir> [--stock] [--count] [--picture <png>] [--icons <dir>]

Writes madbeep_loris_body.mesh, the two suspensions (_axles, _axles_lifted), what stands on the deck (_foredeck, or the gun's place, _frontgun), the four
bodies (_cargo, _seats, _turrets, _tanker and that one as an item), the two stages of armour (_armour_scrap, _armour_plates) and
madbeep_loris_rig.material; --stock leaves out the bodies and the armour. What stands on the deck is in bow.py, what else goes onto the vehicle in
fittings.py, what all of it is made with in yard.py.

Drawn in the vehicle's space (units of 10 cm; x across, +x the left, the driver at -x, y up, z forward, the origin in the middle of the physics
box of 24 by 10 by 78): the wheels rest at (+-10.2, -3, 26.5) and, twins, (+-9, -3, -24.5), radius 5, the ground is at y -8.
"""
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, export_tiled, picture, reset, steering_wheel, suspension_frame, write_tiled_materials  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402
from common import formkit as fk  # noqa: E402
from kits.yardkit import cham  # noqa: E402
from parts.steam import steamkit  # noqa: E402
from vehicles.loris.bow import FOREDECK, SPARE  # noqa: E402
from vehicles.loris.fittings import ARMOUR, BODIES  # noqa: E402
from vehicles.loris.yard import BOW, FORE, HINGE, RAIL_X, SEAMS, SIDES, TOP, WALL, Shop, V, faces, flap, inset, materials, row, weather, write  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = ARGS[1]
PREFIX = "madbeep_loris_p_"
FRONT_Z, REAR_Z, HUB, FRONT_X, REAR_X = 26.5, -24.5, -3.0, 10.2, 9.0

RAIL_H, RAIL_W, TAIL = 2.6, 1.9, -39.6
# Where the springs' ends hang under the rails, before and behind each axle.
EYE, SPAN = -0.35, 5.4
# The bumper's middle and its face.
BUMPER, BUMPER_Z = -0.2, 41.0
# A front mudguard from its lip ahead to the running board (z, y): over the widest tyres, sprung up and turned.
GUARD, GUARD_X = [(34.4, 0.2), (33.9, 2.3), (30.9, 5.45), (22.1, 5.45), (19.1, 2.5), (17.7, -0.6)], (8.2, 12.9)
# The rails' front end; the headlamps' glass (Loris.cs has the same).
HEAD = 38.5
LAMP = V((10.75, 4.6, 40.0))
# The cab: its floor, its walls' top, the lower edge of its roof, half its width, its back, its doors, how far the crew's feet reach under the deck.
FLOOR, BELT, EAVES, CAB_X, CAB_BACK, DOOR, TOES = 4.0, 12.7, 19.2, 11.3, 13.4, (14.65, 21.2), 25.6
# The crew's seats' points (Loris.cs has the same).
SEATS = [(x, FLOOR, 16.0) for x in (-5.8, 0.0, 5.8)]
# The platform's floor and ends; the boiler's middle, its firebox's top, its drum's radius and top, its chimney's mouth (Loris.cs has the smoke there).
DECK, PLATFORM = 3.4, (1.0, 13.2)
FIRE, FIRE_TOP, DRUM_R, DRUM_TOP, CHIMNEY = V((0.0, 0.0, 7.2)), 9.4, 5.15, 21.9, 24.45
# The coal's bunker: the middles of its stakes' places across and along, where the tops of its boards are before and outside, where one shovels, and behind and
# beside the boiler, and how far across its front is as high as those.
STAKES, LOW, HIGH, CHEEK = ((6.1, 11.7), (1.35, 6.1)), 9.25, 11.2, 8.5
# The steam engine between the rails: the middle of its shaft and its size (Loris.cs draws it there; its measures are build_steam.py's); where its chain
# drives the propeller shaft.
ENGINE, SIZE, DRIVEN = V((-0.75, 0.2, -9.7)), 0.88, -10.9


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

def frame(y, m):
    """Two rails of I-beam from the bumper to the tail with cross beams between them; three bolsters for the bodies, a lashing ring at each end; a
    chord that trusses the long bare stretch; the springs' hangers."""
    iron, small, mid, web = m["beam"], m["iron"], TOP - RAIL_H / 2, RAIL_X + 0.23
    for s in SIDES:
        y.girder(f"rail{s}", (s * RAIL_X, mid, TAIL), (s * RAIL_X, mid, HEAD), RAIL_W, RAIL_H, iron, 0.46, 0.42, 0.07)
        for z in (-36.4, -31.0, -14.4, -6.2):
            y.wall(f"gusset{s}{z}", faces(s), s * web, cham(z - 1.4, 0.92, z + 1.4, 2.46, 0.3), 0.2, iron, 0)
            y.rivets(f"gusset_bolts{s}{z}", [((s * (web + 0.2), h, z + d), (s, 0, 0)) for h in (1.25, 2.15) for d in (-0.85, 0.85)], small, 0.24, 0.15, 4)
        for z in (-36.4, -14.4, -6.2):
            y.girder(f"arm{s}{z}", (s * 5.03, TOP - 1.05, z), (s * 8.4, TOP - 1.05, z), 1.6, 1.9, iron, 0.4, 0.36, 0.06)
            y.block(f"shoe{s}{z}", (min(s * 8.2, s * 8.8), TOP - 2.15, z - 1.05), (max(s * 8.2, s * 8.8), TOP - 0.02, z + 1.05), small, 0.12)
            y.ring(f"lashing{s}{z}", (s * 9.0, TOP - 1.25, z), (s, 0, 0), 0.75, 0.17, small, 8)
        for z0 in (FRONT_Z, REAR_Z):
            for e in (-SPAN, SPAN):
                z = z0 + e
                y.wedge(f"hanger{s}{z}", [(s * RAIL_X + a * 0.8, h, z + b * w) for a in SIDES for b in SIDES for h, w in ((TOP - RAIL_H + 0.05, 1.5), (EYE - 0.55, 0.55))], small, 0.1)
                y.turned(f"pin{s}{z}", (s * RAIL_X - 1.05, EYE, z), (1, 0, 0), [(0, 0.34), (2.1, 0.34)], m["bare"], 6)
        y.flat(f"chord{s}", [(s * RAIL_X, 0.32, 0.2), (s * RAIL_X, -2.5, -5.0), (s * RAIL_X, -2.5, -12.6), (s * RAIL_X, 0.32, -17.6)], (1, 0, 0), iron, w=1.1, t=0.32)
        for z in (-5.2, -12.4):
            y.block(f"strut{s}{z}", (s * RAIL_X - 0.45, -2.4, z - 0.45), (s * RAIL_X + 0.45, TOP - RAIL_H + 0.05, z + 0.45), iron, 0.08)
    for z in (25.2, 18.0, -6.2, -14.4, -24.5, -31.0, -36.4):                   # the fourth lies high, over the steam engine's rods
        h, top = (1.36, TOP - 0.1) if z == -6.2 else (1.7, TOP - 0.45)
        y.girder(f"cross{z}", (-4.5, top - h / 2, z), (4.5, top - h / 2, z), 1.6, h, iron, 0.4, 0.36, 0.06 if z < 0 else 0)
    for z in (-5.2, -12.4):
        y.pipe(f"tie{z}", [(-RAIL_X, -2.0, z), (RAIL_X, -2.0, z)], 0.3, iron, sides=6)
    for k in SIDES:                                                          # flat irons cross between the rails and keep the long frame square
        y.flat(f"brace{k}", [(-3.9 * k, mid + 0.18 * k, -23.5), (3.9 * k, mid + 0.18 * k, -15.4)], (8.1, 0, -7.8 * k), iron, w=1.1, t=0.28)
    # The tail: a beam across the rails' ends with an eye to tow by.
    y.block("tail_beam", (-6.4, TOP - RAIL_H - 0.1, TAIL - 0.9), (6.4, TOP - 0.25, TAIL), iron, 0.12)
    y.bolts("tail_bolts", [(s * x, h, TAIL - 0.9) for s in SIDES for x in (4.1, 5.3) for h in (1.0, 2.2)], (0, 0, -1), small, 0.3, 0.2)
    y.block("tail_plate", (-1.6, 0.7, TAIL - 1.25), (1.6, 2.5, TAIL - 0.9), small, 0.1)
    y.ring("tail_eye", (0, 1.35, TAIL - 1.9), (1, 0, 0), 0.8, 0.26, m["bare"], 12)


def bumper(y, m):
    """A beam across the rails' ends and before it a heavy channel, wider than the wheels, with a hook in its middle."""
    small, h, z = m["iron"], BUMPER, BUMPER_Z
    y.beam("bumper", [(-12.1, h, z - 1.7), (-10.5, h, z), (10.5, h, z), (12.1, h, z - 1.7)],
           [(-1.7, -1.75), (0, -1.75), (0, 1.75), (-1.7, 1.75), (-1.7, 1.3), (-0.45, 1.3), (-0.45, -1.3), (-1.7, -1.3)], m["beam"], 0.12)
    for s in SIDES:
        y.wedge(f"bracket{s}", [(s * RAIL_X + a, b, z + c) for a in (-0.9, 0.9) for b, c in ((1.4, -6.3), (1.4, -0.6), (-1.75, -0.6), (-1.75, -1.9), (0.3, -6.3))], m["beam"], 0.1)
        y.bolts(f"bumper_bolts{s}", [(s * x, h + d, z) for x in (4.0, 5.4) for d in (-0.85, 0.85)], (0, 0, 1), small, 0.36, 0.24)
    y.block("hook_plate", (-1.9, h - 1.3, z), (1.9, h + 1.3, z + 0.4), small, 0.12)
    y.bolts("hook_bolts", [(a * 1.35, h + b * 0.8, z + 0.4) for a in SIDES for b in SIDES], (0, 0, 1), m["bare"], 0.28, 0.2)
    y.horn("hook", [(0, h, z + 0.3), (0, h - 0.1, z + 1.3), (0, h + 0.25, z + 2.2), (0, h + 1.05, z + 2.35), (0, h + 1.5, z + 1.7)], [0.62, 0.55, 0.5, 0.4, 0.22], m["bare"], sides=8, steps=3)
    y.block("head_beam", (-6.4, 0.45, HEAD), (6.4, TOP, z - 1.75), m["beam"], 0.12)


# --- the deck before the cab and the mudguards ------------------------------------------------------------------------------------------------

def deck(y, m):
    """The deck before the cab, over the front axle: boards across on a runner along either rail and on the mudguards, in an edge of iron that is deep where
    no mudguard is under it. The three boards over the bow gunner's well end on the runners: what lies between them is bow.py's. The
    headlamps stand in its front corners, each before a plate of its own."""
    iron, small, bare = m["beam"], m["iron"], m["bare"]
    half, wide, notch = 12.0, 8.8, SEAMS[-2]
    for s in SIDES:
        y.block(f"runner{s}", (s * RAIL_X - 0.9, TOP - 0.02, 25.9), (s * RAIL_X + 0.9, FORE - 0.5, BOW - 0.5), iron, 0)
    y.block("bearer", (-half, 4.3, 35.2), (half, FORE - 0.54, 36.2), iron, 0)
    for i, (a, b) in enumerate(zip(SEAMS, SEAMS[1:])):
        end, c = (wide if i == 7 else half) - 0.02, (a + b) / 2
        cuts = [-end, -RAIL_X, RAIL_X, end] if 2 <= i < 5 else [-end, end] if i in (0, 6) else [-end, RAIL_X, end] if i % 2 else [-end, -RAIL_X, end]
        for k, (p, q) in enumerate(zip(cuts, cuts[1:])):
            if (p, q) != (-RAIL_X, RAIL_X):
                y.plank(f"fore{i}{k}", (p + 0.03, FORE - 0.22, c), (q - 0.03, FORE - 0.22, c), (0, 0, 1), b - a - 0.07, 0.44, m["board"], 0.07)
        y.rivets(f"fore_bolts{i}", [((s * x, FORE, c), (0, 1, 0)) for s in SIDES for x in (RAIL_X + 0.45, end - 0.5)], small, 0.24, 0.12)
    # Its edge.
    for s in SIDES:
        y.wall(f"edge{s}", faces(s), s * half, [(WALL - 0.3, FORE - 0.5), (31.2, FORE - 0.5), (33.4, 3.9), (notch, 3.05), (notch, FORE + 0.1), (WALL - 0.3, FORE + 0.1)], 0.35, iron, 0.09)
        y.rivets(f"edge_bolts{s}", [((s * (half + 0.35), FORE - 0.2, (a + b) / 2), (s, 0, 0)) for a, b in zip(SEAMS, SEAMS[1:-1])] + [((s * (half + 0.35), 4.1, z), (s, 0, 0)) for z in (35.2, 36.8)], small, 0.24, 0.15, 4)
        y.wall(f"lamp_plate{s}", "+z", notch - 0.35, [(s * wide, 3.05), (s * (half + 0.02), 3.05), (s * (half + 0.02), FORE + 0.1), (s * wide, FORE + 0.1)], 0.35, iron, 0.08)
        y.wall(f"cheek{s}", faces(s), s * wide, [(notch - 0.02, 3.05), (BOW - 0.38, 3.05), (BOW - 0.38, FORE + 0.1), (notch - 0.02, FORE + 0.1)], 0.35, iron, 0.08)
    y.wall("apron", "+z", BOW - 0.4, cham(-wide - 0.35, 3.05, wide + 0.35, FORE + 0.1, (0.6, 0.6, 0, 0)), 0.4, iron, 0.1, holes=[cham(s * 7.0 - 1.2, 3.95, s * 7.0 + 1.2, 4.95, 0.3) for s in SIDES])
    y.bolts("apron_bolts", [(s * RAIL_X + d, h, BOW) for s in SIDES for d in (-0.6, 0.6) for h in (3.65, 5.0)], (0, 0, 1), small, 0.3, 0.2)
    y.seam("apron_rivets", (-8.3, FORE - 0.35, BOW), (8.3, FORE - 0.35, BOW), 9, (0, 0, 1), small)
    # The lamps.
    for s in SIDES:
        at = (s * LAMP.x, LAMP.y, LAMP.z)
        y.turned(f"lamp{s}", (at[0], at[1], at[2] - 2.15), (0, 0, 1), [(0, 0.95), (0.3, 0.95), (0.35, 1.2), (1.0, 1.6), (1.8, 1.72), (1.8, 1.95), (2.3, 1.95), (2.3, 1.6), (2.05, 1.55)], small, 16)
        y.turned(f"glass{s}", (at[0], at[1], at[2] - 0.12), (0, 0, 1), [(0, 1.58), (0.12, 1.5), (0.26, 0.9), (0.3, 0)], m["glass"], 16, shade=(1, 1))
        for x in (-0.6, 0.6):
            y.block(f"lamp_bar{s}{x}", (at[0] + x - 0.09, at[1] - 1.7, at[2] + 0.1), (at[0] + x + 0.09, at[1] + 1.7, at[2] + 0.3), small, 0.03)


def guards(y, m):
    """The front mudguards, bent from one sheet each, an edge turned down round the outside; they carry the cab's front corners and the deck's sides and run
    into the running boards; on each a step to the deck."""
    for s in SIDES:
        rows = [[(s * x, h, z) for z, h in GUARD] for x in (GUARD_X[0], 9.7, 11.3, GUARD_X[1])]
        dents = [((s * 12.4, 4.6, 31.7), 2.2, 0.55, (0, -1, -0.6))] if s > 0 else [((s * 11.4, 1.6, 34.2), 2.0, 0.5, (0, 0, -1))]
        y.bent(f"guard{s}", rows, m["sheet"], 0.28, (s * 10, -1.5, FRONT_Z), 0.09, dents, worn=0.4)
        rim, low = GUARD, inset(GUARD, -0.5)
        y.bent(f"guard_edge{s}", [[(s * (GUARD_X[1] + 0.07), h, z) for z, h in line] for line in (rim, low)], m["sheet"], 0.24, (0, 1, FRONT_Z), 0.08, worn=0.4)
        y.flat(f"guard_iron{s}", [(s * 5.4, 1.3, 34.75), (s * 7.6, 1.3, 34.3), (s * 12.7, 1.3, 34.3)], (0, 1, 0), m["iron"], w=0.9, t=0.3)
        y.rivets(f"guard_bolts{s}", [((s * x, 1.3, 34.45), (0, 0, 1)) for x in (9.0, 12.2)], m["bare"], 0.24, 0.15)
        y.plank(f"guard_step{s}", (s * 11.2, 2.45, 17.75), (s * 11.2, 2.45, 19.35), (1, 0, 0), 2.9, 0.4, m["board"], 0.08)
        for x in (10.1, 12.3):
            y.wedge(f"guard_step_iron{s}{x}", [(s * (x + a), h, z) for a in (-0.16, 0.16) for h, z in ((2.24, 17.9), (2.24, 19.1), (1.0, 18.6), (0.9, 18.35))], m["iron"], 0)
        y.wall(f"wheel_house{s}", faces(s), s * 5.95, [(19.6, 0.5), (34.2, 0.5), (34.2, 1.9), (31.0, 5.2), (TOES + 0.1, 5.2), (TOES + 0.1, 3.4), (19.6, 3.4)], 0.25, m["pit"], 0)


# --- the cab --------------------------------------------------------------------------------------------------------------------------------

def cab(y, m):
    """The cab: a frame of angle iron, sheet up to the elbows at its sides and boards behind, open above; a door with strap hinges on each side over a running
    board and a step; behind the crew an iron that keeps the boiler's heat off."""
    sheet, iron, bare, small = m["sheet"], m["beam"], m["bare"], m["iron"]
    z0, z1 = DOOR
    out = CAB_X + 0.05
    for s in SIDES:
        f = faces(s)
        # Its frame.
        y.block(f"sill{s}", (min(s * 9.9, s * 11.35), 2.1, CAB_BACK), (max(s * 9.9, s * 11.35), 3.45, 20.0), iron, 0.12)
        y.iron(f"post_back{s}", [(s * (CAB_X + 0.1), 2.2, CAB_BACK - 0.05), (s * (CAB_X + 0.1), EAVES + 0.9, CAB_BACK - 0.05)], (-s, 0, 0), (0, 0, 1), iron, w=1.25, t=0.28)
        y.iron(f"post_front{s}", [(s * (CAB_X + 0.15), FORE - 0.02, WALL + 0.28), (s * (CAB_X + 0.15), BELT + 0.2, WALL + 0.28), (s * (CAB_X - 0.05), EAVES + 0.9, WALL - 0.75)], (-s, 0, 0), (0, 0, -1), iron, w=1.2, t=0.28)
        for z in (14.6, 19.2):
            y.block(f"outrigger{s}{z}", (min(s * 4.9, s * 10.2), 1.55, z - 0.6), (max(s * 4.9, s * 10.2), 3.05, z + 0.6), iron, 0)
        # The door.
        dent = [(16.6, 6.6, 2.4, -0.4)] if s > 0 else [(18.6, 8.0, 2.6, -0.45)]
        y.wall(f"door{s}", f, s * 10.9, [(z0, 3.55), (z1 - 1.85, 3.55), (z1, 5.4), (z1, BELT), (z0, BELT)], 0.45, m["ochre"], 0.1, dents=dent, worn=0.35)
        y.block(f"door_rail{s}", (min(s * 10.75, s * 11.6), BELT - 0.1, z0), (max(s * 10.75, s * 11.6), BELT + 0.4, z1), bare, 0.12)
        for h in (6.5, 11.1):
            y.flat(f"strap{s}{h}", [(s * (out + 0.1), h, 22.25), (s * (out + 0.1), h, 16.9)], (0, 1, 0), small, w=0.95, t=0.2)
            y.bolts(f"strap_bolts{s}{h}", [(s * (out + 0.2), h, z) for z in (17.5, 19.0, 20.4, 21.85)], (s, 0, 0), bare, 0.2, 0.14)
            y.turned(f"knuckle{s}{h}", (s * (out + 0.2), h - 0.65, z1 + 0.15), (0, 1, 0), [(0, 0.36), (1.3, 0.36)], small, 8)
        y.block(f"lock{s}", (min(s * out, s * (out + 0.3)), 9.2, z0 + 0.15), (max(s * out, s * (out + 0.3)), 10.7, z0 + 1.6), small, 0.08)
        y.pipe(f"handle{s}", [(s * (out + 0.2), 10.0, z0 + 0.9), (s * (out + 0.75), 10.0, z0 + 0.9), (s * (out + 0.75), 9.9, z0 + 2.9)], 0.16, bare, bend=0.3, sides=6)
        y.seam(f"door_rivets{s}", (s * out, 4.15, z0 + 0.6), (s * out, 4.15, z1 - 2.4), 5, (s, 0, 0), small)
        # Before it.
        y.wall(f"side{s}", f, s * 10.9, [(z1 + 0.3, 5.5), (WALL - 0.32, 5.5), (WALL - 0.32, BELT - 0.1), (z1 + 0.3, BELT - 0.1)], 0.42, sheet, 0.1, worn=0.4)
        y.iron(f"side_rail{s}", [(s * (CAB_X + 0.15), BELT + 0.3, z1 + 0.25), (s * (CAB_X + 0.15), BELT + 0.3, WALL - 0.93)], (-s, 0, 0), (0, -1, 0), iron, w=1.0, t=0.25)
        # The way up, for the platform as well: a running board from the mudguard back, a step under the door, a grip.
        for i, x in enumerate((9.75, 11.75)):
            y.plank(f"board{s}{i}", (s * x, -0.5, 8.6 + 0.2 * i), (s * x, -0.5, 18.1), (1, 0, 0), 1.9, 0.55, m["board"], 0.09)
        for z in (9.6, 13.4, 17.2):
            y.flat(f"board_iron{s}{z}", [(s * 8.7, 2.2, z), (s * 8.7, -0.95, z), (s * 12.75, -0.95, z), (s * 12.75, -0.3, z)], (0, 0, 1), small, w=0.9, t=0.28)
        for z in (14.2, 17.4):
            y.flat(f"step_iron{s}{z}", [(s * 9.7, -0.9, z), (s * 9.7, -4.4, z), (s * 12.3, -4.4, z)], (0, 0, 1), small, w=0.9, t=0.28)
        y.plank(f"step{s}", (s * 11.1, -4.0, 13.5), (s * 11.1, -4.0, 18.1), (1, 0, 0), 2.2, 0.5, m["board"], 0.09)
        y.pipe(f"grip{s}", [(s * 11.3, 7.0, 14.0), (s * 12.3, 7.0, 14.0), (s * 12.3, 12.4, 14.0), (s * 11.3, 12.4, 14.0)], 0.2, bare, bend=0.6, sides=7)
        # The floor stops at the mudguard's hump, thin there and over the tyre at its highest.
        y.wall(f"hump{s}", faces(-s), s * 8.5, [(21.5, 3.95), (TOES, 3.95), (TOES, 5.4), (22.3, 5.4)], 0.25, sheet, 0.05)
    front(y, m)
    y.block("floor", (-10.7, 3.4, CAB_BACK + 0.4), (10.7, FLOOR, 21.0), m["board"], 0.06)
    y.block("floor_front", (-8.3, 3.68, 21.0), (8.3, FLOOR, TOES), m["board"], 0.06)
    y.block("toe_board", (-8.3, 3.7, TOES), (8.3, FORE - 0.46, TOES + 0.2), sheet, 0)
    # The back wall.
    for i in range(5):
        y.plank(f"back_board{i}", (-11.0, 4.45 + 1.86 * i, 13.75), (11.0, 4.45 + 1.86 * i, 13.75), (0, 1, 0), 1.8, 0.4, m["board"], 0.08)
    y.plate("heat_shield", [(-5.3, 4.2, 13.2), (5.3, 4.2, 13.2), (5.3, EAVES + 0.6, 13.2), (-5.3, EAVES + 0.6, 13.2)], (0, 0, -1), 0.25, m["burnt"], 0.08)
    for s in SIDES:
        y.iron(f"back_post{s}", [(s * 5.45, FLOOR, 14.1), (s * 5.45, EAVES + 0.8, 14.1)], (-s, 0, 0), (0, 0, -1), iron, w=1.0, t=0.24)
    y.iron("back_rail", [(-10.1, BELT + 0.95, CAB_BACK), (10.1, BELT + 0.95, CAB_BACK)], (0, 0, 1), (0, -1, 0), iron, w=1.0, t=0.24)
    # The bench, its back against the wall.
    y.block("bench", (-10.2, FLOOR, 14.5), (10.2, 6.9, 19.6), m["board"], 0.12)
    for i, (a, b) in enumerate(((-9.6, -2.95), (-2.75, 2.75), (2.95, 9.6))):
        y.block(f"cushion{i}", (a, 6.8, 15.2), (b, 8.45, 20.2), m["hide"], 0.45, worn=0.2)
        y.wedge(f"cushion_back{i}", [(x, h, z + d) for x in (a + 0.1, b - 0.1) for h, z in ((8.5, 14.7), (14.9, 14.15)) for d in (0.0, 0.95)], m["hide"], 0.35, worn=0.2)
    # What the driver has in hand.
    steering_wheel(lambda ob: y.tone(prepared(ob)), SEATS[0], 1.95, 0.2, m["hide"], small, WALL - 0.3, spokes=4, spoke_mat=small)
    y.turned("column_foot", (SEATS[0][0], 11.93, WALL - 0.32), (0, 0, -1), [(0, 0.6), (0.22, 0.6), (0.3, 0.4)], small, 10)
    y.pipe("brake", [(-2.75, FLOOR, 21.6), (-2.75, 9.6, 20.6)], 0.2, bare, sides=6)
    y.turned("brake_knob", (-2.75, 9.4, 20.62), (0, 1, -0.17), [(0, 0.28), (0.2, 0.4), (0.8, 0.4), (1.0, 0.24)], small, 8)
    for x in (-6.9, -5.6, -4.4):
        y.plate(f"pedal{x}", [(x - 0.45, 4.25, 24.6), (x + 0.45, 4.25, 24.6), (x + 0.45, 5.3, 25.15), (x - 0.45, 5.3, 25.15)], (0, 1, -1), 0.2, small, 0)


def front(y, m):
    """The cab's front: a wall of two sheets between corner irons and a middle one that run from the deck to the roof; in each half a flap that lets air to
    the crew's legs, the driver's propped open; a grip at either end for whoever steps up from the running board; a narrow shelf behind it."""
    sheet, iron, small, bare = m["sheet"], m["beam"], m["iron"], m["bare"]
    low, high, x0, x1 = 7.6, 10.5, 3.7, 8.7
    for s in SIDES:
        y.wall(f"front{s}", "+z", WALL - 0.3, [(s * 0.02, FORE - 0.47), (s * 11.2, FORE - 0.47), (s * 11.2, BELT + 0.15), (s * 0.02, BELT + 0.15)], 0.3, sheet, 0.09, worn=0.4,
               dents=[(9.8, 7.4, 2.2, -0.35)] if s > 0 else [(-2.6, 11.4, 1.9, -0.3)], holes=[cham(-x1 + 0.35, low + 0.35, -x0 - 0.35, high - 0.1)] if s < 0 else ())
        y.seam(f"front_rivets_low{s}", (s * 1.6, FORE + 0.5, WALL + 0.24), (s * 9.9, FORE + 0.5, WALL + 0.24), 6, (0, 0, 1), small)
        y.seam(f"front_rivets_mid{s}", (s * 1.05, FORE + 1.7, WALL), (s * 1.05, BELT - 1.5, WALL), 4, (0, 0, 1), small)
        y.seam(f"front_rivets_end{s}", (s * 10.85, FORE + 1.7, WALL + 0.28), (s * 10.85, BELT - 1.5, WALL + 0.28), 4, (0, 0, 1), small)
        # The flap, hung from two hinges at its top.
        at = flap(s)
        y.plate(f"flap{s}", [at(s * x, d, 0.22) for x, d in ((x0, 0.2), (x1, 0.2), (x1, HINGE - low), (x0, HINGE - low))], (0, 0, 1), 0.22, m["ochre"], 0.08, worn=0.35)
        for x in (x0 + 1.0, x1 - 1.0):
            y.flat(f"flap_strap{s}{x}", [at(s * x, 0.1, 0.32), at(s * x, 2.2, 0.32)], (1, 0, 0), small, w=0.62, t=0.16, bevel=0)
            y.rivets(f"flap_rivets{s}{x}", [(at(s * x, d, 0.41), V(at(0, 0, 1)) - V(at(0, 0, 0))) for d in (0.9, 1.8)], bare, 0.17, 0.1)
            y.turned(f"flap_knuckle{s}{x}", (s * x - 0.5, HINGE + 0.05, WALL + 0.23), (1, 0, 0), [(0, 0.25), (1.0, 0.25)], small, 7)
        y.pipe(f"flap_grip{s}", [at(s * 6.2 - 0.6, HINGE - low - 0.55, 0.2), at(s * 6.2 - 0.6, HINGE - low - 0.55, 0.65), at(s * 6.2 + 0.6, HINGE - low - 0.55, 0.65), at(s * 6.2 + 0.6, HINGE - low - 0.55, 0.2)], 0.13, bare,
               bend=0.2, sides=5, steps=2)
        y.pipe(f"front_grip{s}", [(s * 10.05, FORE + 1.6, WALL), (s * 10.05, FORE + 1.6, WALL + 1.0), (s * 10.05, BELT - 1.2, WALL + 1.0), (s * 10.05, BELT - 1.2, WALL)], 0.2, bare, bend=0.45, sides=6, steps=2)
    y.pipe("flap_stay", [(-x0 - 0.35, low + 0.5, WALL - 0.05), flap(-1)(-x0 - 0.35, HINGE - low - 0.35, 0.0)], 0.1, bare, sides=5)
    y.iron("front_foot", [(-CAB_X + 1.1, FORE, WALL), (CAB_X - 1.1, FORE, WALL)], (0, 1, 0), (0, 0, 1), iron, w=0.95, t=0.24)
    y.iron("front_rail", [(-CAB_X - 0.1, BELT + 0.42, WALL + 0.37), (CAB_X + 0.1, BELT + 0.42, WALL + 0.37)], (0, 0, -1), (0, -1, 0), iron, w=1.0, t=0.26)
    y.seam("front_rivets_top", (-9.9, BELT - 0.1, WALL + 0.37), (9.9, BELT - 0.1, WALL + 0.37), 11, (0, 0, 1), small)
    y.block("middle_iron", (-0.55, FORE + 0.9, WALL - 0.04), (0.55, BELT - 0.5, WALL + 0.26), iron, 0.08)
    y.flat("mullion", [(0, BELT + 0.1, WALL + 0.02), (0, EAVES + 0.9, WALL - 0.9)], (1, 0, 0), iron, w=0.95, t=0.4)
    y.block("shelf", (-11.0, BELT - 0.15, WALL - 1.1), (11.0, BELT + 0.16, WALL - 0.32), small, 0.07)


def prepared(ob):
    """ob as the yard's own parts are: its modifiers applied."""
    return fk.apply(ob)


def roof(y, m):
    """The cab's roof: three sheets of iron lapped and riveted over a rim of angle iron, one of them mended with a newer piece, and a peak over the
    windscreen, so short that the bow gun's barrel swings past it."""
    x, z0, z1, h = 12.3, 12.7, 23.45, EAVES + 1.0
    tin, iron, small = m["roof"], m["beam"], m["iron"]
    for s in SIDES:
        y.iron(f"rim_side{s}", [(s * x, h, z0 + 0.06), (s * x, h, z1 - 0.06)], (-s, 0, 0), (0, -1, 0), iron, w=1.05, t=0.24)
    y.iron("rim_back", [(-x + 0.5, h - 0.06, z0), (x - 0.5, h - 0.06, z0)], (0, 0, 1), (0, -1, 0), iron, w=1.05, t=0.24)
    y.iron("rim_front", [(-x + 0.5, h - 0.06, z1), (x - 0.5, h - 0.06, z1)], (0, 0, -1), (0, -1, 0), iron, w=1.05, t=0.24)
    for z in (16.6, 20.4):
        y.block(f"rib{z}", (-x + 1.0, h - 0.75, z - 0.35), (x - 1.0, h - 0.05, z + 0.35), iron, 0.06)
    y.wall("sheet_left", "+y", h, cham(4.0, z0 - 0.3, x + 0.25, z1 + 0.3, (0, 0.7, 0.7, 0)), 0.3, tin, 0.08, dents=[(8.4, 17.0, 3.4, -0.35)], worn=0.4)
    y.wall("sheet_right_a", "+y", h, cham(-x - 0.25, z0 - 0.3, -4.0, 19.0, (0.7, 0, 0, 0)), 0.3, tin, 0.08, dents=[(-8.0, 15.6, 2.6, -0.3)], worn=0.4)
    y.wall("sheet_right_b", "+y", h + 0.05, cham(-x - 0.2, 18.2, -4.05, z1 + 0.35, (0, 0, 0, 0.7)), 0.46, m["sheet"], 0.1, dents=[(-9.0, 21.6, 2.4, -0.3)], worn=0.4)
    y.wall("sheet_middle", "+y", h + 0.28, cham(-4.6, z0 - 0.25, 4.6, z1 + 0.4), 0.3, tin, 0.08, warp=0.05, dents=[(1.0, 19.4, 3.0, -0.3)], worn=0.4)
    for s in SIDES:
        y.seam(f"lap{s}", (s * 4.15, h + 0.57, z0 + 0.4), (s * 4.15, h + 0.57, z1 - 0.1), 10, (0, 1, 0), tin)
        y.seam(f"rim_rivets{s}", (s * 11.8, h + 0.3, z0 + 0.9), (s * 11.8, h + 0.3, 17.4), 4, (0, 1, 0), tin)
    y.seam("lap_mend", (-11.6, h + 0.51, 18.7), (-5.0, h + 0.51, 18.7), 7, (0, 1, 0), m["sheet"])
    y.plate("peak", [(-11.9, h + 0.03, z1 + 0.1), (11.9, h + 0.03, z1 + 0.1), (11.6, h - 1.25, z1 + 0.65), (-11.6, h - 1.25, z1 + 0.65)], (0, 0.7, 1), 0.24, tin, 0.08, worn=0.4)


# --- the boiler's platform --------------------------------------------------------------------------------------------------------------------

def platform(y, m):
    """The floor of tread plate behind the cab, on two beams across the rails and an edge of channel; under it, behind the running boards, the hot well on the left,
    which takes what turns to water of the used steam, and a tool chest on the right."""
    iron, small, (z0, z1) = m["beam"], m["iron"], PLATFORM
    for z in (z0 + 1.0, z1 - 1.0):
        y.girder(f"bearer{z}", (-11.34, 1.95, z), (11.34, 1.95, z), 1.4, 1.8, iron, 0.4, 0.36, 0)
    for s in SIDES:
        y.block(f"edge{s}", (min(s * 11.3, s * 12.0), 1.55, z0), (max(s * 11.3, s * 12.0), 3.05, z1), iron, 0.1)
        y.seam(f"edge_rivets{s}", (s * 12.0, 2.3, z0 + 0.8), (s * 12.0, 2.3, z1 - 0.8), 8, (s, 0, 0), small)
    for z, d in ((z0, -1), (z1, 1)):
        y.block(f"end{z}", (-11.4, 1.55, min(z, z - 0.5 * d)), (11.4, 3.05, max(z, z - 0.5 * d)), iron, 0.08)
    y.block("tread", (-12.1, 3.0, z0 - 0.05), (12.1, DECK, z1 + 0.05), m["tread"], 0.07)
    # The hot well, slung in two straps, a bent pipe to let its air out.
    y.wall("low_tank", "+z", 1.6, cham(6.3, -3.7, 11.4, 1.1, 1.25), 6.9, m["tank"], 0.14)
    for z in (2.9, 7.0):
        q = [(x, h, z) for x, h in cham(6.2, -3.8, 11.5, 1.6, 1.3)]
        y.flat(f"sling{z}", [(11.5, 1.6, z), q[3], q[2], q[1], (6.2, 1.6, z)], (0, 0, 1), small, w=0.8, t=0.18)
    y.pipe("low_vent", [(10.5, 0.2, 5.0), (11.2, 0.9, 5.0), (12.0, 0.9, 5.0), (12.0, -0.5, 5.0)], 0.3, small, bend=0.5, sides=8)
    # The tool chest.
    y.block("chest", (-11.4, -2.9, 2.0), (-6.6, 1.2, 9.4), m["board"], 0.1)
    for z in (3.1, 8.3):
        y.flat(f"chest_iron{z}", [(-6.5, -2.98, z), (-11.5, -2.98, z), (-11.5, 1.5, z)], (0, 0, 1), small, w=0.8, t=0.18)
    y.block("chest_lid", (-11.55, 0.0, 1.9), (-11.35, 0.35, 9.5), small, 0.04)
    y.block("chest_hasp", (-11.8, -0.8, 5.2), (-11.4, 0.7, 6.2), small, 0.06)


def around(angle, r, h):
    """The point at that angle (0 the left, 90 ahead) and distance round the boiler's middle, at the height h."""
    a = math.radians(angle)
    return FIRE.x + math.cos(a) * r, h, FIRE.z + math.sin(a) * r


def away(angle):
    a = math.radians(angle)
    return math.cos(a), 0, math.sin(a)


def boiler(y, m):
    """The upright boiler: an iron firebox with its ash pan between the rails and its door to the left; on it the drum in two courses of pale plates under
    three bands; its crown, the chimney with a cap, a safety valve; the pressure gauge over the fire door; the lagged pipe that leads the steam down behind it
    into the frame, with its stop valve."""
    dark, small, bare, c = m["dark"], m["iron"], m["bare"], FIRE
    foot = lambda g: cham(c.x - 5.3 - g, c.z - 5.3 - g, c.x + 5.3 + g, c.z + 5.3 + g, 1.7)
    y.wall("firebox_foot", "+y", DECK - 0.02, foot(0.45), 0.6, dark, 0.12)
    y.wall("firebox", "+y", DECK + 0.5, foot(0), FIRE_TOP - DECK - 0.5, dark, 0.14)
    for h in (DECK + 1.35, FIRE_TOP - 0.55):
        y.rivets(f"firebox_rivets{h}", [(p, n) for n, a, b in (((1, 0, 0), (5.3, 3.2), (5.3, -3.2)), ((0, 0, -1), (3.2, -5.3), (-3.2, -5.3)))
                                        for p in row((c.x + a[0], h, c.z + a[1]), (c.x + b[0], h, c.z + b[1]), 6)], small, 0.24, 0.16)
    y.wedge("ash_pan", [(x, h, c.z + z) for h, w, d in ((0.6, 3.6, 3.9), (-1.75, 2.9, 3.2)) for x in (-w, w) for z in (-d, d)], dark, 0.12)
    y.turned("firebox_top", (c.x, FIRE_TOP, c.z), (0, 1, 0), [(0, 5.0), (0, 5.75), (0.6, 5.75), (0.6, 5.0)], dark, 28)
    # The fire door.
    d = c.z + 1.6
    y.wall("door_frame", "+x", c.x + 5.3, cham(d - 2.3, 4.6, d + 2.3, 8.9, 0.6), 0.35, small, 0.1)
    y.wall("fire_door", "+x", c.x + 5.65, cham(d - 1.8, 5.05, d + 1.8, 8.45, 0.7), 0.42, m["burnt"], 0.12, worn=0.8)
    for h in (5.9, 7.6):
        y.flat(f"fire_hinge{h}", [(c.x + 6.17, h, d - 2.7), (c.x + 6.17, h, d + 0.9)], (0, 1, 0), bare, w=0.6, t=0.2)
        y.turned(f"fire_knuckle{h}", (c.x + 6.0, h - 0.45, d - 2.3), (0, 1, 0), [(0, 0.3), (0.9, 0.3)], bare, 7)
    y.pipe("fire_latch", [(c.x + 5.9, 6.75, d + 1.25), (c.x + 6.75, 6.75, d + 1.25), (c.x + 6.85, 6.75, d + 2.7)], 0.2, bare, bend=0.4, sides=6)
    # The drum.
    y.turned("drum", (c.x, FIRE_TOP + 0.4, c.z), (0, 1, 0), [(0, DRUM_R - 0.3), (DRUM_TOP - FIRE_TOP - 0.4, DRUM_R - 0.3)], m["pit"], 28)
    mid = 15.6
    for k, (h0, h1, start, n) in enumerate(((FIRE_TOP + 0.65, mid - 0.08, 22, 4), (mid + 0.08, DRUM_TOP - 0.05, 58, 3))):
        for i in range(n):
            a = start + 360 / n * i
            y.shell(f"clad{k}{i}", c.x, c.z, DRUM_R, h0, h1, a + 0.8, a + 360 / n - 0.8, 0.28, m["cream"], 0.07, 28, shade=(0.84, 1.0), worn=0.25)
            y.rivets(f"clad_rivets{k}{i}", [(around(a + d, DRUM_R, h), away(a + d)) for d in (-5.5, 5.5) if not 60 < (a + d) % 360 < 120 for h in (h0 + 0.95 + j * (h1 - h0 - 1.9) / 3 for j in range(4))],
                     small, 0.21, 0.14)
    for i, h in enumerate((FIRE_TOP + 0.5, mid - 0.45, DRUM_TOP - 0.85)):
        y.turned(f"band{i}", (c.x, h, c.z), (0, 1, 0), [(0, DRUM_R - 0.1), (0, DRUM_R + 0.22), (0.9, DRUM_R + 0.22), (0.9, DRUM_R - 0.1)], dark, 28, caps=False)
        a = (150, 205, 170)[i]                                                # where it is drawn tight
        for d in (-4.5, 4.5):
            y.block(f"band_lug{i}{d}", tuple(p - 0.28 for p in around(a + d, DRUM_R + 0.55, h + 0.45)), tuple(p + 0.28 for p in around(a + d, DRUM_R + 0.55, h + 0.45)), small, 0.07)
        y.pipe(f"band_bolt{i}", [around(a - 8, DRUM_R + 0.6, h + 0.45), around(a + 8, DRUM_R + 0.6, h + 0.45)], 0.13, bare, sides=6)
    y.turned("crown", (c.x, DRUM_TOP, c.z), (0, 1, 0), [(-0.12, DRUM_R + 0.02), (0.12, DRUM_R + 0.02), (0.6, DRUM_R - 0.45), (1.05, 3.4), (1.25, 2.2)], m["cream"], 28)
    # The chimney.
    top = DRUM_TOP + 1.1
    y.turned("chimney_foot", (c.x, top, c.z), (0, 1, 0), [(0, 2.35), (0.45, 2.35), (0.45, 1.5)], m["soot"], 16)
    y.turned("chimney", (c.x, top + 0.3, c.z), (0, 1, 0), [(0, 1.5), (CHIMNEY - top - 0.75, 1.42), (CHIMNEY - top - 0.75, 1.66), (CHIMNEY - top - 0.3, 1.66), (CHIMNEY - top - 0.3, 1.2)], m["soot"], 16)
    for a in (30, 150, 270):
        p, n = around(a, 1.62, 0), away(a)
        y.flat(f"cap_iron{a}", [(p[0], CHIMNEY - 0.5, p[2]), (p[0] + n[0] * 0.15, CHIMNEY + 0.75, p[2] + n[2] * 0.15)], (-n[2], 0, n[0]), small, w=0.45, t=0.14)
    y.turned("cap", (c.x, CHIMNEY + 0.55, c.z), (0, 1, 0), [(0, 2.35), (0.16, 2.4), (0.95, 0.35), (1.0, 0)], m["soot"], 16)
    # The gauge over the fire door, where the stoker reads it.
    g = around(16, DRUM_R - 0.1, 13.0)
    y.turned("gauge", g, away(16), [(0, 0.28), (0.75, 0.28), (0.75, 1.15), (1.3, 1.15), (1.3, 0.98), (1.2, 0.95)], small, 14)
    y.turned("dial", tuple(a + b * 1.12 for a, b in zip(g, away(16))), away(16), [(0, 0.94), (0.15, 0.94)], m["glass"], 14, shade=(1, 1))
    # The safety valve.
    v = (c.x + 2.6, DRUM_TOP + 0.7, c.z - 2.2)
    y.turned("safety", v, (0, 1, 0), [(0, 0.75), (0.35, 0.75), (0.35, 0.42), (1.1, 0.42), (1.1, 0.62), (1.3, 0.62), (1.3, 0.3), (2.2, 0.3), (2.2, 0.55), (2.45, 0.5)], m["bare"], 10)
    # The steam's way down.
    p = (c.x - 1.9, 0, c.z - 5.95)
    y.pipe("steam", [(p[0], DRUM_TOP + 0.5, c.z - 2.6), (p[0], DRUM_TOP + 1.75, c.z - 2.7), (p[0], DRUM_TOP + 1.75, p[2]), (p[0], 14.6, p[2])], 0.72, m["lagging"], bend=1.3, sides=10, steps=4)
    y.pipe("steam_low", [(p[0], 12.4, p[2]), (p[0], DECK - 0.05, p[2])], 0.72, m["lagging"], sides=10)
    for h in (17.4, 9.6, 6.2):
        y.turned(f"steam_band{h}", (p[0], h, p[2]), (0, 1, 0), [(0, 0.7), (0, 0.82), (0.45, 0.82), (0.45, 0.7)], small, 10)
    y.turned("stop_valve", (p[0], 12.3, p[2]), (0, 1, 0), [(0, 1.0), (0.4, 1.0), (0.4, 0.6), (0.8, 0.85), (1.6, 0.85), (2.0, 0.6), (2.0, 1.0), (2.4, 1.0)], small, 12)
    y.pipe("stop_stem", [(p[0], 13.5, p[2]), (p[0] - 2.25, 13.5, p[2])], 0.24, bare, sides=6)
    y.ring("stop_wheel", (p[0] - 2.0, 13.5, p[2]), (1, 0, 0), 0.95, 0.15, small, 12)
    for a in (0, 90):
        d = (math.cos(math.radians(a)) * 0.9, math.sin(math.radians(a)) * 0.9)
        y.pipe(f"stop_spoke{a}", [(p[0] - 2.03, 13.5 - d[0], p[2] - d[1]), (p[0] - 2.03, 13.5 + d[0], p[2] + d[1])], 0.1, small, sides=5)


def propeller(z, lift=0.0):
    """How high the shaft from the gear case to the rear axle runs at z."""
    return -2.3 + (HUB - lift + 2.3) * (14.7 - z) / (14.7 - REAR_Z - 1.6)


def engine_room(y, m):
    """What holds and feeds the steam engine: two slings under its bed and half a one at its cranks, bolted under the rails; a bearing on the left rail for the
    shaft's end outside the flywheel; the steam pipe from the boiler to its chest; the used steam's into a pot under the platform's edge, where it leaves its water,
    which runs on to the hot well, and up behind the boiler into the chimney, where it draws the fire; the case of the chain from its shaft down to the
    propeller shaft."""
    small, lagging, c, k = m["iron"], m["lagging"], ENGINE, SIZE
    low = c.y - 1.8 * k - 0.16
    for z, x in ((-3.4, 1), (-6.7, 1), (-11.0, 0)):
        path = [(-5.4, 0.23), (-3.95, 0.23), (-3.72, low)] + ([(3.72, low), (3.95, 0.23), (5.4, 0.23)] if x else [(-2.5, low)])
        y.flat(f"bearer{z}", [(a, b, z) for a, b in path], (0, 0, 1), small, w=1.2, t=0.3, bevel=0)
    y.wall("end_plate", "-x", 3.74, [(c.z - 1.4, 0.8), (c.z - 0.9, -0.5), (c.z + 0.9, -0.5), (c.z + 1.4, 0.8)], 0.2, small, 0.05)
    y.turned("end_bearing", (3.95, c.y, c.z), (-1, 0, 0), [(0, 0.45), (0.1, 0.7), (0.45, 0.7)], small, 10)
    # The steam's way in and out.
    y.pipe("steam_in", [(-1.9, DECK + 0.1, 1.25), (-1.9, 2.45, 1.25), (c.x, 3.1, c.z + 7.4 * k), (c.x, c.y + 2.4 * k + 0.1, c.z + 7.4 * k)], 0.55, lagging, bend=0.75, sides=9, steps=2)
    y.turned("steam_in_foot", (c.x, c.y + 2.4 * k, c.z + 7.4 * k), (0, 1, 0), [(0, 0.79), (0.26, 0.79), (0.3, 0.55)], small, 10)
    y.turned("steam_in_collar", (-1.84, 2.52, 1.02), (0, 0, -1), [(0, 0.85), (0.2, 0.85), (0.26, 0.55)], small, 10)
    way, at, pot = (c.x, c.y + 0.6 * k, c.z + 9.3 * k), (8.2, -0.35, 1.62), (-0.45, -0.95, 0.5)
    y.pipe("steam_out", [(way[0], way[1], way[2] + 0.05), (way[0], way[1], pot[2])], 0.42, small, sides=8)
    y.turned("steam_out_head", way, (0, 0, 1), [(-0.02, 0.79), (0.26, 0.79), (0.3, 0.42)], small, 10)
    y.turned("steam_out_foot", at, (0, 0, -1), [(-0.02, 0.8), (0.24, 0.8), (0.28, 0.42)], small, 10)
    # The chain's case, between the two eccentrics: round about either wheel, straight between them.
    a, b, r = V((c.z, c.y, 0)), V((DRIVEN, propeller(DRIVEN), 0)), 1.1
    d = (b - a).normalized()
    turn = math.atan2(d.y, d.x)
    line = [tuple((q + V((math.cos(turn + w + t), math.sin(turn + w + t), 0)) * r).xy) for q, w in ((b, 0.0), (a, math.pi)) for t in (math.pi / 5 * i - math.pi / 2 for i in range(6))]
    y.wall("chain_case", "+x", c.x - 0.31, line, 0.62, m["sheet"], 0.1, worn=0.4)
    y.rivets("chain_rivets", [((c.x + 0.31, q.y + 0.85 * math.sin(t), q.x + 0.85 * math.cos(t)), (1, 0, 0)) for q, w in ((b, 0.0), (a, math.pi)) for t in (turn + w - 1.2, turn + w, turn + w + 1.2)], small, 0.17, 0.09)
    # The used steam's pot, its water's pipe and its own, tied to the boiler's pipe beside it.
    y.turned("pot", pot, (0, 1, 0), [(0, 0.4), (0.15, 0.72), (2.0, 0.72), (2.2, 0.45)], small, 12)
    y.pipe("water_out", [(pot[0] + 0.5, at[1], 0.78), (at[0], at[1], 0.78), (at[0], at[1], at[2] - 0.05)], 0.42, small, bend=0.7, sides=8)
    y.pipe("steam_up", [(pot[0], 1.2, pot[2]), (pot[0], 23.5, pot[2]), (pot[0], 23.5, FIRE.z - 1.3)], 0.42, small, bend=1.3, sides=8, steps=4)
    y.turned("steam_up_band", (pot[0], 17.4, pot[2]), (0, 1, 0), [(0, 0.4), (0, 0.6), (0.45, 0.6), (0.45, 0.4)], small, 10)
    y.flat("steam_up_tie", [(-1.3, 17.62, 0.94), (-0.9, 17.62, 0.73)], (0, 1, 0), small, w=0.34, t=0.3)


def feed_tank(y, m):
    """The feed water beside the boiler on the right: a riveted box with angle iron round its edges, a lid to fill it by, the hose it drinks through and, on its
    outside, a glass between two cocks that shows how much is in it."""
    x0, x1, z0, z1, h0, h1 = -11.8, -6.0, 2.4, 12.6, DECK, 11.2
    tin, iron, small = m["tank"], m["iron"], m["iron"]
    y.block("feed", (x0 + 0.15, h0 + 0.06, z0 + 0.15), (x1 - 0.1, h1 - 0.12, z1 - 0.15), m["pit"], 0)
    y.wall("feed_side", "-x", x0 + 0.3, cham(z0 + 0.1, h0, z1 - 0.1, h1), 0.3, tin, 0.08, dents=[(5.0, 7.0, 3.4, 0.3), (10.0, 6.4, 3.2, 0.26)])
    y.wall("feed_back", "-z", z0 + 0.3, cham(x0 + 0.1, h0, x1, h1), 0.3, tin, 0.08, dents=[(-8.9, 7.2, 3.2, 0.25)])
    y.wall("feed_front", "+z", z1 - 0.3, cham(x0 + 0.1, h0, x1, h1), 0.3, tin, 0.08)
    y.wall("feed_top", "+y", h1 - 0.25, cham(x0 + 0.1, z0 + 0.1, x1, z1 - 0.1), 0.3, tin, 0.08, dents=[(-8.8, 7.0, 3.0, -0.2)])
    for z, way in ((z0, 1), (z1, -1)):
        y.iron(f"feed_edge{z}", [(x0 - 0.08, h0, z - 0.08 * way), (x0 - 0.08, h1 - 0.1, z - 0.08 * way)], (1, 0, 0), (0, 0, way), iron, w=0.95, t=0.2)
        y.seam(f"feed_rivets{z}", (x0 - 0.08, h0 + 0.8, z + 0.42 * way), (x0 - 0.08, h1 - 0.7, z + 0.42 * way), 7, (-1, 0, 0), small, 0.19, 0.13)
        y.iron(f"feed_top_edge{z}", [(x0 - 0.02, h1 + 0.18, z - 0.14 * way), (x1, h1 + 0.18, z - 0.14 * way)], (0, 0, way), (0, -1, 0), iron, w=0.95, t=0.2)
    y.seam("feed_rivets_back", (x0 + 0.6, h1 - 0.4, z0 - 0.14), (x1 - 0.3, h1 - 0.4, z0 - 0.14), 6, (0, 0, -1), small, 0.19, 0.13)
    y.iron("feed_top_side", [(x0 - 0.14, h1 + 0.12, z0), (x0 - 0.14, h1 + 0.12, z1)], (1, 0, 0), (0, -1, 0), iron, w=0.95, t=0.2)
    y.seam("feed_rivets_top", (x0 - 0.14, h1 - 0.4, z0 + 1.6), (x0 - 0.14, h1 - 0.4, z1 - 1.6), 8, (-1, 0, 0), small, 0.19, 0.13)
    y.turned("feed_filler", (-9.6, h1, 10.4), (0, 1, 0), [(0, 1.35), (0.5, 1.35), (0.5, 1.6), (0.85, 1.6), (0.95, 1.3), (1.0, 0)], iron, 14)
    y.pipe("feed_grip", [(-10.3, h1 + 0.9, 10.4), (-10.3, h1 + 1.45, 10.4), (-8.9, h1 + 1.45, 10.4), (-8.9, h1 + 0.9, 10.4)], 0.14, m["bare"], bend=0.3, sides=6)
    # The hose, coiled on the tank between three clips, a strainer on its end.
    turns = [(i * math.tau / 15, 2.15 - 0.008 * i, 0.024 * i) for i in range(39)]
    y.cord("hose", [(-8.8 + math.cos(a) * r, h1 + 0.5 + lift, 5.8 + math.sin(a) * r) for a, r, lift in turns], m["hose"], 0.4, 6)
    a, r, lift = turns[-1]
    end, way = (-8.8 + math.cos(a) * r, h1 + 0.5 + lift, 5.8 + math.sin(a) * r), (-math.sin(a), 0, math.cos(a))
    y.turned("strainer", end, way, [(-0.3, 0.52), (0.2, 0.52), (0.2, 0.62), (1.3, 0.62), (1.4, 0.4)], small, 8)
    for a in (40, 160, 280):
        c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
        y.flat(f"hose_clip{a}", [(-8.8 + c * 2.0, h1 + 0.27, 5.8 + n * 2.0), (-8.8 + c * 2.66, h1 + 0.27, 5.8 + n * 2.66), (-8.8 + c * 2.66, h1 + 1.5, 5.8 + n * 2.66)], (-n, 0, c), small, w=0.6, t=0.14)
    # To the boiler.
    y.pipe("feed_pipe", [(-6.6, h1 - 0.1, 10.9), (-6.6, 12.8, 10.9), (-3.6, 12.8, 10.6)], 0.34, small, bend=0.8, sides=7)
    # The glass, its cocks between the edge's rivets.
    x, z, low, high, full = x0 - 0.55, 11.78, 4.72, 9.97, 8.3
    for h in (low, high):
        y.turned(f"glass_cock{h}", (x0 + 0.05, h, z), (-1, 0, 0), [(0, 0.3), (0.25, 0.3), (0.25, 0.15), (0.35, 0.26), (0.85, 0.26), (0.95, 0.16)], m["bare"], 8)
    for name, a, b, tone in (("water", low, full, 0.65), ("air", full, high, 1.2)):
        y.turned(f"glass_{name}", (x, a, z), (0, 1, 0), [(0, 0.17), (b - a, 0.17)], m["gauge"], 8, caps=False, shade=(tone, tone))
    for d in (-0.3, 0.3):
        y.pipe(f"glass_guard{d}", [(x, low, z + d * 0.5), (x - 0.15, low + 0.1, z + d), (x - 0.15, high - 0.1, z + d), (x, high, z + d * 0.5)], 0.06, m["bare"], bend=0.15, sides=5, steps=1)


def bunker(y, m):
    """The coal behind the stoker's place, in a bunker of boards between four stakes of angle iron. Behind and beside the boiler it is higher, so that the coal
    lies against that and slides to whoever shovels it, from the platform or from the ground; the shovel stands in it, what the fire is raked with hangs before it."""
    (x0, x1), (z0, z1), small, timber, top, wide = *STAKES, m["iron"], m["board"], 12.6, 1.9
    for z in (z0, z1):
        for x, way in ((x0, 1), (x1, -1)):
            y.iron(f"stake{x}{z}", [(x - 0.1 * way, DECK, z), (x - 0.1 * way, top - (0.7 if x == x1 else 0), z)], (way, 0, 0), (0, 0, 1 if z == z0 else -1), small, w=0.95, t=0.22)
    for i in range(4):
        h, low = HIGH - wide * (3.5 - i) - 0.05 * (3 - i), i < 3
        y.plank(f"bin_back{i}", (x0 - 0.1, h, z0 - 0.25), (x1 + 0.2, h, z0 - 0.25), (0, 1, 0), wide, 0.36, timber, 0.07)
        y.plank(f"bin_front{i}", (x0 + 0.35, h, z1 + 0.25), (x1 + 0.2 if low else CHEEK, h, z1 + 0.25), (0, 1, 0), wide, 0.36, timber, 0.07)      # clear of the fire door's hinges
        for x in (x0 + 0.32, x1 - 0.32)[:2 if low else 1]:
            y.plank(f"bin_side{x}{i}", (x, h, z0 + 0.25), (x, h, z1 - 0.25), (0, 1, 0), wide, 0.36, timber, 0.07)
        y.rivets(f"bunker_bolts{i}", [((x, h + 0.3, z + d * 0.43), (0, 0, d)) for z, d in ((z0, -1), (z1, 1)) for x in (x0 + 0.68, x1 - 0.4) if low or d < 0 or x < CHEEK]
                 + [((x1 + 0.1, h - 0.3, z), (1, 0, 0)) for z in (z0 + 0.5, z1 - 0.5) if low], small, 0.24, 0.15, 4)
    y.flat("cheek_iron", [(CHEEK - 0.29, DECK + 0.05, z1 + 0.5), (CHEEK - 0.29, HIGH - 0.1, z1 + 0.5)], (1, 0, 0), small, w=0.58, t=0.18)
    y.flat("rack_bar", [(x1 + 0.35, 8.9, z0 - 0.5), (x1 + 0.35, 8.9, z1 + 0.5)], (0, 1, 0), small, w=0.8, t=0.2)
    # The coal: at rest against the high boards, sloping to where it is taken from.
    (a, b), (c, d) = (x0 + 0.45, x1 - 0.45), (z0 - 0.12, z1 + 0.12)

    def high(x, z):
        ahead = d - z
        return min(LOW - 0.25 + 0.95 * min(math.hypot(ahead, max(0.0, CHEEK - x)), b - x), HIGH - 0.3 + 0.7 * min(z - c, x - a), 12.0)
    y.coal("coal", (a, b), (c, d), high, m["coal"])
    # The shovel.
    foot, grip = V((9.5, 0, 5.1)), V((9.85, 15.6, 6.5))
    foot.y = high(foot.x, foot.z)
    way = (grip - foot).normalized()
    across = way.cross(V((0, 0, 1))).normalized()
    face = across.cross(way)
    for ob in (y.pipe("shovel_shaft", [foot + way * 1.5, grip], 0.15, timber, sides=7), y.pipe("shovel_grip", [grip - across * 0.6, grip + across * 0.6], 0.18, timber, sides=6)):
        for q in ob.data.attributes["uv_own"].data:                          # the grain runs along them
            q.vector = (q.vector[1], q.vector[0], q.vector[2])
    blade = [[foot + way * t + across * u * half + face * bow * u * u for u in (-1, -0.5, 0, 0.5, 1)] for t, half, bow in ((-1.1, 0.6, 0.15), (-0.8, 0.9, 0.25), (0.9, 1.0, 0.35), (1.25, 0.7, 0.2))]
    y.rub(fk.grid("shovel_blade", blade, m["roof"], 0.1, outward=tuple(foot - face * 9)), 0, shade=(1.15, 1.2))
    y.turned("shovel_socket", tuple(foot + way * 0.9), tuple(way), [(0, 0.1), (0.15, 0.24), (1.2, 0.21), (1.25, 0.15)], m["bare"], 7)
    # What the fire is raked with, in two hooks on the boards.
    y.pipe("poker", [(8.4, DECK + 0.3, z1 + 1.0), (7.6, DECK + 0.3, z1 + 0.85), (7.5, 11.4, z1 + 0.7)], 0.15, m["bare"], bend=0.4, sides=6)
    y.ring("poker_grip", (7.5, 11.9, z1 + 0.7), (0, 0, 1), 0.5, 0.13, m["bare"], 10)
    for h in (5.4, 9.8):
        y.block(f"poker_hook{h}", (7.2, h - 0.2, z1 + 0.4), (7.85, h + 0.2, z1 + 1.0), small, 0.05)


# --- the axles ------------------------------------------------------------------------------------------------------------------------------

def axles(y, m, lift=0.0):
    """The suspension: at each axle a cast differential and a pack of leaves under each rail, from hanger to hanger (the game draws the half axles); the
    gear case under the cab with a shaft to either. The one for rough ground holds its hubs lower by lift, its springs, with a leaf more, on shackles."""
    dark, steel, hub = m["dark"], m["iron"], HUB - lift
    eye, seat = EYE - lift, hub + 1.45
    for z0 in (FRONT_Z, REAR_Z):
        y.turned(f"differential{z0}", (0, hub, z0 - 1.7), (0, 0, 1), [(0, 0.7), (0.3, 1.3), (1.0, 1.75), (2.4, 1.75), (3.1, 1.3), (3.4, 0.7)], dark, 14)
        y.turned(f"axle{z0}", (-6.0, hub, z0), (1, 0, 0), [(0, 0.8), (3.7, 0.95), (4.4, 1.5), (7.6, 1.5), (8.3, 0.95), (12.0, 0.8)], dark, 12)
        for s in SIDES:
            for i, half in enumerate((SPAN, 4.2, 3.0, 1.9)[:4 if lift else 3]):
                leaf = [(s * RAIL_X, seat - 0.4 * i + (eye - seat) * (t * half / SPAN) ** 2, z0 + half * t) for t in (-1, -0.6, -0.25, 0.25, 0.6, 1)]
                y.flat(f"leaf{s}{z0}{i}", leaf, (1, 0, 0), steel, w=1.5, t=0.36, bevel=0)
            y.block(f"saddle{s}{z0}", (s * RAIL_X - 0.95, hub - 0.95, z0 - 0.8), (s * RAIL_X + 0.95, seat - 0.7, z0 + 0.8), dark, 0.12)
            for e in (-0.62, 0.62):
                y.flat(f"clamp{s}{z0}{e}", [(s * RAIL_X + k * 1.05, h, z0 + e) for k, h in ((-1, hub - 1.1), (-1, seat + 0.35), (1, seat + 0.35), (1, hub - 1.1))], (0, 0, 1), steel, w=0.3, t=0.3)
            if lift:
                for e in (-SPAN, SPAN):
                    y.block(f"shackle{s}{z0}{e}", (s * RAIL_X - 1.0, eye - 0.4, z0 + e - 0.42), (s * RAIL_X + 1.0, EYE + 0.4, z0 + e + 0.42), steel, 0.1)
    y.block("gear_case", (-1.9, -3.2, 14.6), (1.9, 0.2, 19.4), dark, 0.5)
    y.pipe("shaft_front", [(0, -2.2, 19.3), (0, hub, FRONT_Z - 1.5)], 0.5, steel, sides=8)
    y.pipe("shaft_rear", [(0, -2.3, 14.7), (0, hub, REAR_Z + 1.6)], 0.5, steel, sides=8)
    h = propeller(DRIVEN, lift)                                              # the bevel wheels the steam engine's chain drives it by
    y.block("bevel_case", (-0.42, h - 1.05, DRIVEN - 1.05), (1.35, h + 1.05, DRIVEN + 1.05), dark, 0.3)
    for z, way in ((DRIVEN - 1.0, -1), (DRIVEN + 1.0, 1)):
        y.turned(f"bevel_neck{way}", (0, h, z), (0, 0, way), [(0, 0.85), (0.45, 0.75), (0.5, 0.5)], dark, 10)


def tyre(y, m, x0, x1, z):
    """A tyre from x0 to x1, for the window's picture alone: the game draws build_tyres.py's."""
    w, r = abs(x1 - x0), 5.15
    y.turned("tyre", (min(x0, x1), HUB, z), (1, 0, 0), [(0, 3.0), (0, r - 0.5), (0.4, r - 0.15), (w - 0.4, r - 0.15), (w, r - 0.5), (w, 3.0)], m["tyre"], 32)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        for k in SIDES:
            c = V(((x0 + x1) / 2 + k * w * 0.27, HUB + math.sin(a + k * 0.08) * (r - 0.05), z + math.cos(a + k * 0.08) * (r - 0.05)))
            u, v = V((0, math.cos(a), -math.sin(a))) * 0.5, V((w * 0.2, 0, 0))
            y.plate("lug", [tuple(c + u * p + v * q) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], (0, math.sin(a), math.cos(a)), 0.4, m["tyre"], 0)


def spare(y, m):
    """The spare wheel on the deck, for that picture too."""
    x, h, z = SPARE
    y.turned("spare", (x, h - 1.7, z), (0, 1, 0), [(0, 4.6), (0.4, 5.0), (3.0, 5.0), (3.4, 4.6), (3.4, 3.2), (3.0, 2.9), (2.4, 2.9), (2.2, 0)], m["tyre"], 32)
    for i in range(22):
        a = math.tau * i / 22
        n, u = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))) * 0.42
        y.wedge(f"spare_lug{i}", [tuple(V((x, h + 1.5, z)) + n * r + u * k + V((0, b, 0))) for r in (4.5, 5.25) for k in (-1, 1) for b in (-1.2, 0.3)], m["tyre"], 0)


def count(name, parts):
    """With --count: the triangles of a mesh by its kinds of parts."""
    if "--count" not in ARGS:
        return
    sums = {}
    for ob in parts:
        kind = ob.name.rstrip("0123456789.-")
        sums[kind] = sums.get(kind, 0) + sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print(f"wrote {name}, {sum(sums.values())} triangles:", ", ".join(f"{kind} {n}" for kind, n in sorted(sums.items(), key=lambda q: -q[1])[:40]))


def main():
    reset()
    os.makedirs(OUT, exist_ok=True)
    m = materials()

    def made(*builds):
        parts = []
        for i, build in enumerate(builds):
            build(Shop(parts.append, 5 + i), m)
        return parts
    body = made(frame, bumper, deck, guards, cab, roof, platform, boiler, feed_tank, bunker, engine_room)
    count("body", body)
    # Soot runs from the chimney down the boiler and lies on the roof before it and round the fire door.
    soot = [((FIRE.x, CHIMNEY - 0.6, FIRE.z), 10.5, 1.0), ((FIRE.x + 5.6, 8.8, FIRE.z + 1.6), 4.2, 0.7), ((FIRE.x, 20.6, 12.0), 6.0, 0.6)]
    rust = [((s * 11.4, 6.4, 20.6), 0.9, 2.6) for s in SIDES] + [((s * 11.4, 11.0, 20.6), 0.8, 3.0) for s in SIDES]
    used = write("body", body, PREFIX, f"{OUT}/meshes/madbeep_loris_body.mesh", soot=soot, rust=rust)
    for name, lift in (("axles", 0.0), ("axles_lifted", 1.5)):
        used += write(name, made(lambda y, m: axles(y, m, lift)), PREFIX, f"{OUT}/meshes/madbeep_loris_{name}.mesh")
    for name, build in FOREDECK.items():
        parts = made(build)
        count(name, parts)
        used += write(name, parts, PREFIX, f"{OUT}/meshes/madbeep_loris_{name}.mesh")
    if "--stock" not in ARGS:
        for name, build in {**BODIES, **{f"armour_{name}": build for name, build in ARMOUR.items()}}.items():
            parts = made(build)
            count(name, parts)
            used += write(name, parts, PREFIX, f"{OUT}/meshes/madbeep_loris_{name}.mesh", high=9.0)
        # The tank lying loose: the same mesh, the middle of its underside at the origin.
        item = bpy.data.objects["tanker"].copy()
        item.data = item.data.copy()
        bpy.context.collection.objects.link(item)
        lo, hi = (V([f(v.co[k] for v in item.data.vertices) for k in range(3)]) for f in (min, max))
        item.data.transform(Matrix.Translation(-V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
        used += export_tiled(item, PREFIX, f"{OUT}/meshes/madbeep_loris_tanker_item.mesh", weather(high=5.0))
    write_tiled_materials(f"{OUT}/materials/madbeep_loris_rig.material", PREFIX, used, OUT)
    if PICTURE:
        wheels = made(*(lambda y, m, a=a, b=b, z=z: tyre(y, m, a, b, z) for s in SIDES for a, b, z in ((s * 8.6, s * 11.95, FRONT_Z), (s * 5.95, s * 8.9, REAR_Z), (s * 9.4, s * 12.35, REAR_Z))))
        engine = steamkit.engine({**m, **dict.fromkeys(("accent", "flange", "frame", "raw", "stave"), m["iron"])}, tuple(ENGINE), SIZE)
        picture([bpy.data.objects[name] for name in ("body", "axles", "foredeck")], PICTURE, wheels + made(spare) + engine, beneath=[suspension_frame([(FRONT_Z, 8.6, HUB), (REAR_Z, 5.95, HUB)])])


main()
