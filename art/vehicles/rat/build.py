"""Builds the Rat in Blender (headless) and writes the game meshes: a small open buggy knocked together from angle iron, thick sheet and plank.
A plank tray on two long rails; ahead of it a short open nose (two rails and two falling chords carrying a slab of hammered plate over the drum
that is its tank, a hewn beam across their ends, a headlamp on each, a beam axle under a cross spring and the steering in plain view); over the two seats
a slanting frame with a hide laced into it; behind them the bay; and at the tail, in the open behind a guard rail, the fitted engine across two
hewn bearers, its one pipe going up the right corner. The steering wheel and the seats are placed for the riders' poses.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/rat/build.py -- <textures dir> <out dir> [--picture <png>]

Writes madbeep_rat_body.mesh, the bay's kits madbeep_rat_seats.mesh (the second row), madbeep_rat_cargo.mesh (the trunk) and
madbeep_rat_gunmount.mesh (the gunner's seat and the gun's platform over the engine), the scrap plates' madbeep_rat_armour_scrap.mesh and
madbeep_rat.material. The engines are the mod's own light ones (enginekit), turned across the tail by the vehicle's engine slot, the tyres
build_tyres.py's: the engine and the wheels here are for the picture only.

Geometry is in the game's vehicle space (units of 10 cm; x across, + the left side; y up, z forward; the origin in the middle of the physics box
of 18 by 6 by 44). At rest the ground is at y -8.2 and the hubs at FRONT_HUB and REAR_HUB; a wheel rises to FRONT_Y or REAR_Y.
"""
import math
import os
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import (OUT_DIR, PICTURE, bake_vertex_ao, export_tiled, join, picture, placed, reset, steering_wheel, suspension_frame, tiled_material,  # noqa: E402
                             write_tiled_materials)
from kits.yardkit import cham  # noqa: E402
from parts.engines import enginekit as ek  # noqa: E402
from vehicles.rat.plates import Yard  # noqa: E402

V = Vector

# The wheels as Rat.cs has them: x, the hub's highest place, radius, width; and the hubs at rest.
WHEEL_Z = 16.0
FRONT_X, FRONT_Y, FRONT_RADIUS, FRONT_WIDTH = 7.6, -3.7, 3.3, 2.4
REAR_X, REAR_Y, REAR_RADIUS, REAR_WIDTH = 9.4, -2.8, 4.2, 3.4
FRONT_HUB, REAR_HUB = (7.66, -4.78), (9.49, -3.88)
# The axles' middles, where the game's drive rods start (Rat.cs, Drivetrain).
DRIVE_Y = -3.9
# The seats' middles across, their cushions' middles along (tops at y 0) and the bay's (Rat.cs: the points 4.5 under and 1.5 behind them).
SEATS, DRIVER_X = (-3.4, 3.4), -3.4
SEAT_Z, BAY_SEAT_Z = 3.9, -8.0
# The tub: its frame's outer face, the hoop, the bay's end, the belt the bay's sides and the guard rail share.
SIDE, HOOP_Z, BAY_BACK, BELT = 7.08, -1.1, -14.4, 2.88
# The roof frame: half its width, its height at the hoop and at the front bar, the front bar.
ROOF_X, ROOF_BACK, ROOF_FRONT, ROOF_Z = 6.2, 11.1, 10.9, 6.1
# Where the engine stands (Rat.cs, the engine slot's mount), on the two bearers.
ENGINE_AT, BEARERS = (0.4, -1.0, -18.6), (-17.5, -19.7)
# The headlamps' middles, on both sides, and the pipe's end (Rat.cs, Lights and Exhausts).
LAMPS, PIPE_END = (3.7, 1.6, 20.2), (-5.2, 6.3, -23.3)
# The gun's foot (Rat.cs, the turret's kit).
GUN_FOOT = (0.0, 8.2, -17.2)
# The shade of boards that lie open to the sky, which the noon light bleaches.
WEATHERED = (0.7, 0.88)


# --- the nose -----------------------------------------------------------------------------------------------------------------------------

CHORD = ((4.7, 3.0, 11.9), (4.1, -0.85, 21.2))
DOWN = (V((0, CHORD[1][1], CHORD[1][2])) - V((0, CHORD[0][1], CHORD[0][2]))).normalized()
LIFT = V((0, DOWN.z, -DOWN.y))


def on_nose(x, along, lift=0.0):
    """A game point over the nose's chords: along them from their upper end, lift off their top."""
    return tuple(V((x, CHORD[0][1], CHORD[0][2])) + DOWN * along + LIFT * lift)


def nose(y, m):
    """The tub's front plate and what is bolted to it: the two rails and two chords, the hammered slab on them, the drum under it, the beam."""
    iron = m["iron"]
    y.wall("front", "+z", 11.78, [(-7.1, -2.9), (7.1, -2.9), (7.1, 1.7), (5.7, 3.1), (-5.7, 3.1), (-7.1, 1.7)], 0.34, m["sheet"], warp=0.05,
           dents=[(6.0, -0.8, 1.5, -0.2)])
    y.wall("front_lap", "+z", 12.14, cham(-7.3, -2.1, -4.9, 0.9, (0, 0, 0.5, 0)), 0.26, m["rust"], warp=0.04)
    y.bolts("front_bolt", [(x, h, 12.4) for x in (-6.9, -5.3) for h in (-1.7, 0.4)] + [(6.7, h, 12.12) for h in (-2.4, 1.2)], (0, 0, 1), m["steel"])
    for s in (-1, 1):
        y.iron(f"nose_rail{s}", [(s * 4.1, -2.45, 12.15), (s * 4.1, -2.45, 21.05)], (-s, 0, 0), (0, 1, 0), iron, w=1.0, t=0.24)
        y.iron(f"chord{s}", [(s * CHORD[0][0], *CHORD[0][1:]), (s * CHORD[1][0], *CHORD[1][1:])], (-s, 0, 0), (0, -1, 0), iron, w=0.95)
        # The feet they are bolted to the front plate with.
        for k, (x, h) in enumerate(((4.1, -2.0), (4.6, 2.35))):
            y.block(f"nose_foot{s}{k}", (s * x - 0.85, h - 0.65, 12.12), (s * x + 0.85, h + 0.6, 12.34), m["steel"], 0.06)
            y.bolts(f"nose_foot_bolt{s}{k}", [(s * x + a * 0.55, h + b * 0.32, 12.34) for a in (-1, 1) for b in (-1, 1)], (0, 0, 1), m["steel"], 0.16)
        y.iron(f"strut{s}", [(s * 4.08, -2.2, 16.9), (s * 4.36, 0.8, 16.9)], (-s, 0, 0), (0, 0, -1), iron, w=0.75)

    # The slab: two hammered plates, the upper lapped over the lower, their edges cut by hand; the lower one is cut back over the steering.
    lower = [(-4.95, 1.6), (4.95, 1.6), (4.8, 3.0), (2.0, 3.1), (1.35, 3.6), (0.95, 4.9), (-0.8, 4.8), (-4.0, 4.95), (-4.6, 4.4)]
    upper = [(-5.5, -1.1), (5.5, -1.1), (5.3, 1.9), (4.7, 2.5), (-1.0, 2.4), (-5.25, 2.55)]
    y.slab("slab_low", on_nose(0, 0, 0.02), (-1, 0, 0), DOWN, lower, 0.3, m["plate"], warp=0.05, dents=[(-1.8, 3.4, 1.5, -0.2)])
    y.slab("slab_high", on_nose(0, 0, 0.34), (-1, 0, 0), DOWN, upper, 0.32, m["plate"], warp=0.05, dents=[(-1.6, 0.8, 2.0, -0.22)])
    y.bolts("slab_bolt", [on_nose(s * (4.2 - 0.05 * b), b, 0.33) for s, b in ((1, 3.0), (1, 4.3), (-1, 2.75))]
            + [on_nose(s * (4.35 - 0.05 * b), b, 0.67) for s in (-1, 1) for b in (-0.5, 0.9, 2.1)], LIFT, m["steel"], 0.24, 0.17)
    # The lip that turns the wind over the dash.
    y.iron("lip", [(-5.5, 3.72, 10.95), (5.5, 3.72, 10.95)], (0, 1, 0), (0, 0, 1), iron, w=0.8)

    # The drum that is the tank, on two blocks, strapped down; its filler comes up through the slab.
    c = (0.0, 0.05, 14.05)
    hoop = [(-1.28, 1.36), (-1.2, 1.46), (-1.12, 1.36)]
    end = [(3.4, 1.36), (3.5, 1.46), (3.68, 1.4), (3.68, 1.2), (3.5, 1.15), (3.5, 0.0)]
    y.turned("tank", c, (1, 0, 0), [(-a, r) for a, r in end[::-1]] + hoop + [(-t, r) for t, r in hoop[::-1]] + end, m["rust"], 18)
    for s in (-1, 1):
        y.wedge(f"cradle{s}", [(s * 3.1 + a, h, z) for a in (-0.36, 0.33) for h, z in ((-2.2, 12.8), (-2.2, 15.3), (-0.7, 12.85), (-0.7, 15.25))], m["beam"], 0.1)
        ring = [(s * 3.1, c[1] + 1.5 * math.sin(math.radians(a)), c[2] + 1.5 * math.cos(math.radians(a))) for a in range(-20, 201, 20)]
        y.flat(f"tank_strap{s}", [(s * 3.1, -1.6, ring[0][2] + 0.02)] + ring + [(s * 3.1, -1.6, ring[-1][2] - 0.02)], (1, 0, 0), m["steel"], w=0.6, t=0.12)
    y.turned("filler", (2.4, 1.2, 14.3), (0, 1, 0), [(0, 0.5), (1.55, 0.5), (1.55, 0.72), (1.85, 0.72), (1.95, 0.55), (1.95, 0.0)], m["steel"], 12)
    y.flat("filler_bar", [(1.75, 3.24, 14.3), (3.05, 3.24, 14.3)], (0, 0, 1), m["iron"], w=0.24, t=0.16)

    # The hewn beam across the front, held to the rails by two iron saddles, a band at each end against splitting.
    y.baulk("beam", [(-7.8, -1.78, 21.68), (-2.5, -1.62, 21.92), (3.0, -1.6, 21.94), (7.6, -1.74, 21.74)], 1.5, 1.56, m["beam"], cut=0.2, rough=0.07, steps=10)
    for x in (-7.0, 6.9):
        y.block(f"beam_band{x}", (x - 0.36, -2.62, 20.92), (x + 0.36, -0.88, 22.6), m["steel"], 0.09)
    for s in (-1, 1):
        y.flat(f"saddle{s}", [(s * 4.1, -2.54, 19.6), (s * 4.1, -2.54, 22.82), (s * 4.1, -0.68, 22.82), (s * 4.1, -0.62, 20.5)], (1, 0, 0), m["steel"], w=0.95, t=0.17)
        y.bolts(f"saddle_bolt{s}", [(s * 4.1, h, 22.9) for h in (-2.1, -1.1)], (0, 0, 1), m["steel"], 0.22, 0.18)
        y.bolts(f"saddle_nut{s}", [(s * 4.1, -0.55, 21.3)], (0, 1, 0), m["steel"], 0.2)
    y.turned("tow_eye", (-1.3, -1.7, 22.66), (0, 0, 1), [(0, 0.5), (0.16, 0.45), (0.2, 0.2), (0.5, 0.2)], m["steel"], 8)
    y.pipe("tow_ring", [(-1.3, -1.45, 23.05), (-0.85, -1.7, 23.12), (-0.8, -2.35, 23.18), (-1.3, -2.7, 23.2), (-1.8, -2.35, 23.18), (-1.75, -1.7, 23.12), (-1.3, -1.45, 23.05)],
           0.13, m["steel"], bend=0.25, sides=6)


def lamps(y, m):
    """The two headlamps, one bolted to the end of each chord, where the beam takes the knocks for them: a deep bucket in a yoke of flat iron,
    three bars before its glass, its wire down the chord. And the iron between the chords' ends."""
    out, h, z = LAMPS
    steel = m["steel"]
    top = lambda zz: CHORD[0][1] + (CHORD[1][1] - CHORD[0][1]) * (zz - CHORD[0][2]) / (CHORD[1][2] - CHORD[0][2])
    y.iron("nose_cross", [(-4.0, -0.7, 20.45), (4.0, -0.7, 20.45)], (0, 0, -1), (0, -1, 0), m["iron"], w=0.85)
    for s in (-1, 1):
        x = s * out
        y.flat(f"lamp_post{s}", [(x, h - 1.35, z), (x, top(z) + 0.1, z), (x, top(z - 0.95) + 0.1, z - 0.95)], (1, 0, 0), steel, w=0.95, t=0.18)
        y.bolts(f"lamp_foot{s}", [(x + d, top(z - 0.6) + 0.19, z - 0.6) for d in (-0.24, 0.24)], LIFT, steel, 0.16)
        y.flat(f"lamp_yoke{s}", [(x - 1.45, h + 0.25, z), (x - 1.45, h - 1.35, z), (x + 1.45, h - 1.35, z), (x + 1.45, h + 0.25, z)], (0, 0, 1), steel, w=0.6, t=0.16)
        for d in (-1, 1):
            y.bolts(f"lamp_pin{s}{d}", [(x + d * 1.53, h, z)], (d, 0, 0), steel, 0.24, 0.2)
        y.turned(f"lamp{s}", (x, h, z), (0, 0, 1), [(-1.35, 0.0), (-1.3, 0.35), (-1.0, 0.75), (-0.35, 1.12), (0.55, 1.22), (0.6, 1.38), (0.95, 1.38), (1.0, 1.24), (0.82, 1.16)],
                 m["plate"], 18)
        y.turned(f"lamp_glass{s}", (x, h, z), (0, 0, 1), [(0.6, 1.17), (0.82, 1.12), (0.92, 0.7), (0.96, 0.0)], m["glass"], 18, shade=(1.0, 1.0))
        for i, d in enumerate((-0.5, 0.0, 0.5)):
            r = math.sqrt(1.3 ** 2 - d ** 2)
            y.cord(f"lamp_guard{s}{i}", [(x - r, h + d, z + 0.95), (x - r * 0.75, h + d, z + 1.2), (x + r * 0.75, h + d, z + 1.2), (x + r, h + d, z + 0.95)], steel, 0.055)
        y.cord(f"lamp_wire{s}", [(s * (out - 0.5), h - 0.8, z - 0.62), (s * 3.13, -0.05, z - 0.6), (s * 3.1, top(z - 0.8) - 0.32, z - 0.8), (s * 3.1, top(17.5) - 0.3, 17.5), (s * 3.1, 1.72, 14.3)],
               m["dark"], 0.07)


def front_axle(y, m):
    """A beam axle along the line of the game's drive rods, a cross spring clamped under the nose, and the steering: the shaft from the dash to
    its box on the right rail, the drop arm, the drag link, and the track rod ahead of the axle."""
    z, steel, dark = WHEEL_Z, m["steel"], m["dark"]
    rod = lambda x: DRIVE_Y + (FRONT_HUB[1] - DRIVE_Y) * abs(x) / FRONT_HUB[0]
    y.flat("axle", [(-6.1, rod(6.1), z), (-1.2, rod(1.2), z), (1.2, rod(1.2), z), (6.1, rod(6.1), z)], (0, 0, 1), m["iron"], w=0.8, t=0.9, bevel=0.14)
    for s in (-1, 1):
        y.block(f"knuckle{s}", (s * 6.0 - 0.32, rod(6) - 0.75, z - 0.36), (s * 6.0 + 0.32, rod(6) + 0.75, z + 0.36), dark, 0.12)
        y.turned(f"stub{s}", (s * 6.2, FRONT_HUB[1], z), (s, 0, 0), [(0, 0.45), (0.35, 0.45), (0.4, 0.95), (0.75, 0.95), (0.8, 0.4), (1.3, 0.4)], dark, 12)
        # Bent in, out of the way of the tyre at full lock.
        y.flat(f"track_arm{s}", [(s * 5.95, rod(6) - 0.2, z + 0.15), (s * 5.3, rod(6) - 0.2, z + 0.6), (s * 4.78, rod(6) - 0.2, z + 1.55)], (0, 1, 0), dark, w=0.5, t=0.24)
        y.turned(f"track_end{s}", (s * 4.8, rod(6) - 0.2, z + 1.45), (0, 1, 0), [(-0.32, 0.0), (-0.32, 0.27), (0.34, 0.27), (0.44, 0.15), (0.44, 0.0)], steel, 8)
    y.pipe("track_rod", [(-4.75, rod(6) - 0.2, z + 1.45), (4.75, rod(6) - 0.2, z + 1.45)], 0.16, steel, sides=8)

    # The spring: its main leaf the lowest, its ends hung on the axle by shackles.
    for i, half in enumerate((4.9, 3.8, 2.8, 1.8)):
        xs = [half * (k / 4 - 1) for k in range(9)]
        y.flat(f"leaf{i}", [(x, -3.05 + 0.17 * i - 0.021 * x * x, z) for x in xs], (0, 0, 1), m["iron"] if i % 2 else m["plate"], w=0.85, t=0.15, bevel=0.03)
    y.block("spring_seat", (-3.85, -2.2, z - 0.45), (3.85, -1.45, z + 0.45), m["iron"], 0.08)
    y.block("spring_pad", (-0.95, -2.5, z - 0.5), (0.95, -2.18, z + 0.5), steel, 0.05)
    y.block("spring_plate", (-0.95, -3.32, z - 0.55), (0.95, -3.14, z + 0.55), steel, 0.05)
    for s in (-1, 1):
        y.pipe(f"spring_u{s}", [(s * 0.65, -1.2, z - 0.55), (s * 0.65, -3.42, z - 0.55), (s * 0.65, -3.42, z + 0.55), (s * 0.65, -1.2, z + 0.55)], 0.1, steel, bend=0.15, sides=6)
        y.bolts(f"spring_nut{s}", [(s * 0.65, -1.45, z + d) for d in (-0.55, 0.55)], (0, 1, 0), steel, 0.2, 0.2)
        eye = (s * 4.95, -3.52)
        y.turned(f"spring_eye{s}", (*eye, z), (0, 0, 1), [(-0.4, 0.0), (-0.4, 0.22), (0.4, 0.22), (0.4, 0.0)], steel, 8)
        for k, d in enumerate((-0.5, 0.5)):
            y.flat(f"shackle{s}{k}", [(eye[0] - s * 0.05, eye[1] + 0.25, z + d), (s * 5.2, rod(5.2) + 0.1, z + d)], (1, 0, 0), steel, w=0.45, t=0.14, bevel=0.03)

    # The steering.
    y.pipe("shaft", [(DRIVER_X, 2.55, 11.0), (-4.5, -1.4, 13.9)], 0.17, steel, sides=7)
    y.block("steer_box", (-4.86, -2.6, 13.3), (-4.12, -1.15, 14.7), dark, 0.16)
    y.bolts("steer_bolt", [(-4.86, h, zz) for h in (-2.3, -1.45) for zz in (13.6, 14.4)], (-1, 0, 0), steel, 0.13)
    y.flat("drop_arm", [(-4.95, -1.8, 13.85), (-4.95, -3.25, 14.08)], (0, 0.16, 0.99), steel, w=0.5, t=0.17)
    y.pipe("drag_link", [(-4.74, -3.08, 14.05), (-4.95, -3.14, 17.1)], 0.13, steel, sides=7)
    y.pipe("steer_arm", [(-6.0, rod(6) + 0.6, z), (-5.6, -3.2, z + 0.3), (-4.85, -3.14, z + 1.05)], 0.17, dark, bend=0.25, sides=7)


# --- the tub ------------------------------------------------------------------------------------------------------------------------------

def tub(y, m):
    """The long rails with the irons across them, the plank floor, and the sides: on the left a cut-down plate, one lapped over it and three
    boards; on the right two boards and one long plate, patched."""
    iron, plate, rust, timber, steel = m["iron"], m["sheet"], m["rust"], m["timber"], m["steel"]
    for s in (-1, 1):
        y.iron(f"rail{s}", [(s * 6.2, -2.4, 11.7), (s * 6.2, -2.4, -22.9)], (s, 0, 0), (0, -1, 0), iron, w=1.05, t=0.24)
        y.iron(f"belt{s}", [(s * SIDE, BELT, HOOP_Z - 0.2), (s * SIDE, BELT, -14.2)], (-s, 0, 0), (0, -1, 0), iron, w=0.95)
    for i, z in enumerate((11.4, 4.2, -1.0, -8.0, -13.9)):
        y.iron(f"cross{i}", [(-6.2, -2.41, z), (6.2, -2.41, z)], (0, 0, -1), (0, -1, 0), iron, w=0.9)
    for name, z0, z1, n in (("seat", -1.2, 11.74, 8), ("bay", -14.38, -1.26, 7)):
        cuts = [-7.05 + 14.1 * i / n + (y.rng.uniform(-0.2, 0.2) if 0 < i < n else 0.0) for i in range(n + 1)]
        for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
            x, h = (a + b) / 2, -2.2 - y.rng.uniform(0.0, 0.05)
            y.plank(f"floor_{name}{i}", (x, h, z0), (x, h, z1), (1, 0, 0), b - a - 0.07, 0.38, timber, 0.05)

    # Left.
    y.wall("side_low", "+x", 7.1, [(11.72, -2.95), (11.72, 2.45), (10.5, 2.45), (9.0, 0.55), (2.2, 0.4), (2.2, -2.95)], 0.3, plate, warp=0.05, dents=[(6.0, -1.3, 2.0, -0.22)])
    y.wall("side_lap", "+x", 7.43, [(3.1, -3.05), (3.1, 0.6), (1.2, 2.65), (-7.1, 2.5), (-7.6, 2.0), (-7.6, -2.85)], 0.3, rust, warp=0.07, dents=[(-3.6, 0.2, 2.4, 0.3)])
    y.bolts("side_bolt", [(7.73, h, z) for z, h in ((2.7, -2.6), (2.7, 0.2), (0.9, 2.2), (-1.6, 2.15), (-1.6, -2.6), (-7.15, 1.7), (-7.15, -2.4))]
            + [(7.4, h, 11.2) for h in (-2.5, 0.0, 2.1)], (1, 0, 0), steel)
    for i, h in enumerate((-2.05, -0.36, 1.33)):
        y.plank(f"side_board{i}", (7.28, h, -7.2), (7.28, h + 0.02, -14.55 + 0.18 * i), (0, 1, 0), 1.64, 0.36, timber)
    # Thin: the tyre's side is at x 7.7.
    y.flat("board_iron", [(7.5, -2.85, -13.2), (7.5, 2.2, -13.2)], (0, 0, 1), steel, w=0.7, t=0.12)
    y.bolts("board_bolt", [(7.56, h, -13.2) for h in (-2.0, -0.35, 1.35)], (1, 0, 0), steel, height=0.07)

    # Right.
    for i, (h, w) in enumerate(((-2.12, 1.7), (-0.4, 1.66))):
        y.plank(f"sill_board{i}", (-7.28, h, 11.7), (-7.28, h, -0.3), (0, 1, 0), w, 0.36, timber)
    y.wall("corner", "-x", -7.47, [(11.74, -2.5), (11.74, 2.45), (10.7, 2.45), (9.2, 0.7), (9.2, -2.5)], 0.2, plate)
    y.bolts("corner_bolt", [(-7.67, h, z) for z, h in ((11.3, -2.1), (11.3, 0.3), (11.3, 2.0), (9.6, -2.1), (9.6, 0.2))], (-1, 0, 0), steel)
    y.wall("side_long", "-x", -7.1, [(-0.35, -2.95), (-0.35, 1.0), (-1.8, 2.6), (-14.5, 2.6), (-14.5, -2.85)], 0.3, plate, warp=0.08,
           dents=[(-8.6, -1.0, 2.6, 0.3)])
    y.flat("butt", [(-7.52, -2.9, -0.35), (-7.52, 0.9, -0.35)], (0, 0, 1), steel, w=0.9)
    y.bolts("butt_bolt", [(-7.6, h, -0.35) for h in (-2.4, -0.9, 0.5)], (-1, 0, 0), steel)
    y.wall("patch", "-x", -7.46, [(-4.7, -2.0), (-4.6, 0.75), (-4.0, 1.25), (-1.75, 1.05), (-1.45, -1.7), (-2.1, -2.2)], 0.2, m["ochre"], warp=0.04)
    y.bolts("patch_bolt", [(-7.66, h, z) for z, h in ((-4.35, -1.6), (-4.2, 0.6), (-2.15, 0.6), (-1.9, -1.55))], (-1, 0, 0), steel, 0.16)
    y.bolts("long_bolt", [(-7.4, 2.25, z) for z in (-3.0, -6.0, -9.2, -13.9)], (-1, 0, 0), steel)

    # The bay's end, low enough to show the engine, and the iron across its top.
    for i, h in enumerate((-1.1, 0.72)):
        y.plank(f"bulkhead{i}", (-6.9, h, BAY_BACK - 0.2), (6.9, h + 0.04, BAY_BACK - 0.2), (0, 1, 0), 1.76, 0.32, timber)
    y.iron("belt_back", [(-SIDE, BELT, -14.25), (SIDE, BELT, -14.25)], (0, 0, -1), (0, -1, 0), iron, w=0.9)
    for s in (-1, 1):
        y.flat(f"bulkhead_iron{s}", [(s * 3.6, -2.0, BAY_BACK + 0.06), (s * 3.6, 1.9, BAY_BACK + 0.06)], (1, 0, 0), steel, w=0.7, t=0.16)
        for z in (-4.6, -11.0):
            y.pipe(f"ring{s}{z}", [(s * 6.98, 1.9, z - 0.35), (s * 6.7, 1.3, z - 0.35), (s * 6.7, 1.3, z + 0.35), (s * 6.98, 1.9, z + 0.35)], 0.1, steel, bend=0.2, sides=4, steps=1)


def steps(y, m):
    """A plank to climb in by on the left, an iron tread on one arm on the right."""
    for z in (2.6, 8.2):
        y.flat(f"step_iron{z}", [(6.9, -2.75, z), (7.4, -4.15, z), (9.2, -4.15, z)], (0, 0, 1), m["steel"], w=0.7, t=0.2)
    y.plank("step", (8.4, -3.87, 1.4), (8.4, -3.87, 9.4), (1, 0, 0), 1.7, 0.36, m["beam"], 0.09, skew=(0.15, -0.1))
    y.bolts("step_bolt", [(8.4, -3.69, z) for z in (2.6, 8.2)], (0, 1, 0), m["steel"])
    y.flat("tread_arm", [(-6.9, -2.75, 4.8), (-7.5, -4.05, 4.8), (-9.0, -4.05, 4.8)], (0, 0, 1), m["steel"], w=0.8, t=0.2)
    y.wall("tread", "+y", -3.94, cham(-9.15, 3.3, -7.55, 6.3, 0.25), 0.2, m["sheet"], 0.05, warp=0.04)


# --- the frame over the seats and its hide ------------------------------------------------------------------------------------------------

def frame(y, m):
    """The frame of angle iron: the front posts, upright to the dash and then slanting back, the hoop behind the seats, the irons round the roof
    and the two long stays down to the tail, with a gusset wherever three of them meet."""
    iron, steel = m["iron"], m["steel"]
    x, back, front, zf = ROOF_X, ROOF_BACK, ROOF_FRONT, ROOF_Z
    for s in (-1, 1):
        y.iron(f"post{s}", [(s * SIDE, -2.7, 11.72), (s * SIDE, 3.0, 11.6), (s * x, front, zf)], (-s, 0, 0), (0, 0, -1), iron, w=1.0, t=0.22)
        y.iron(f"hoop{s}", [(s * SIDE, -2.7, HOOP_Z), (s * (SIDE - 0.05), 2.9, HOOP_Z), (s * x, back, HOOP_Z)], (-s, 0, 0), (0, 0, -1), iron, w=1.0, t=0.22)
        y.iron(f"roof{s}", [(s * x, back, HOOP_Z), (s * x, front, zf)], (-s, 0, 0), (0, -1, 0), iron, w=0.95)
        y.iron(f"stay{s}", [(s * (x - 0.02), back - 0.05, HOOP_Z - 0.4), (s * 6.3, -2.2, -22.0)], (-s, 0, 0), (0, -1, 0), iron, w=0.95)
        # The knee where the front post leans back, the hoop's corners, the stays' feet.
        y.wall(f"knee{s}", "+x" if s > 0 else "-x", s * (SIDE + 0.02), [(11.55, 1.9), (11.62, 3.1), (9.95, 5.55), (9.2, 5.0), (10.6, 2.9), (10.6, 1.9)], 0.18, steel, 0.05)
        y.bolts(f"knee_bolt{s}", [(s * (SIDE + 0.2), h, z) for z, h in ((11.1, 2.25), (10.95, 3.1), (10.35, 4.0), (9.75, 4.95))], (s, 0, 0), steel, 0.17)
        gusset = [(s * a, b) for a, b in ((6.1, 11.0), (3.7, 11.0), (3.7, 10.6), (5.7, 8.5), (6.35, 8.5))]
        y.wall(f"gusset{s}", "+z", HOOP_Z + 0.22, gusset, 0.17, steel, 0.05)
        y.bolts(f"gusset_bolt{s}", [(s * a, b, HOOP_Z + 0.39) for a, b in ((4.2, 10.75), (5.2, 10.7), (6.0, 9.6), (6.1, 8.9))], (0, 0, 1), steel, 0.17)
        y.wall(f"stay_foot{s}", "+x" if s > 0 else "-x", s * 6.32, [(-19.9, -2.3), (-19.9, -1.0), (-20.6, -0.4), (-22.3, -1.6), (-22.6, -2.3)], 0.18, steel, 0.05)
        y.bolts(f"stay_foot_bolt{s}", [(s * 6.5, h, z) for z, h in ((-20.3, -1.9), (-20.6, -0.95), (-22.0, -2.0))], (s, 0, 0), steel, 0.17)
    end = x - 0.05  # inside the side irons' flanges, not level with them
    y.iron("roof_front", [(-end, front - 0.03, zf - 0.02), (end, front - 0.03, zf - 0.02)], (0, 0, -1), (0, -1, 0), iron, w=0.95)
    y.iron("hoop_top", [(-end, back - 0.03, HOOP_Z + 0.21), (end, back - 0.03, HOOP_Z + 0.21)], (0, 0, -1), (0, -1, 0), iron, w=0.95)
    y.iron("hoop_bar", [(-6.7, 6.6, HOOP_Z - 0.1), (6.7, 6.6, HOOP_Z - 0.1)], (0, -1, 0), (0, 0, -1), iron, w=0.8)


def hide(y, m):
    """One hide stretched in the roof frame as if to dry: its edge drawn out in points where the cord takes it round the irons, its legs tied
    over the corners, its neck thrown over the front bar and hanging; a hole in it patched."""
    skin, cord = m["hide"], m["cord"]
    top = lambda z: ROOF_BACK + (ROOF_FRONT - ROOF_BACK) * (z - HOOP_Z) / (ROOF_Z - HOOP_Z)
    # The cord's holes along each side, and the front bar's back edge, where the hide goes up over it.
    first, pitch, holes, bar = 0.45, 1.2, 4, ROOF_Z - 1.0
    cols = [-1 + 2 * i / 16 for i in range(17)]

    def edge(z):
        """Half the hide's width at z: out to 4.95 at the holes, back between them, out at the legs."""
        pull = abs(math.cos(math.pi * (z - first) / pitch))
        return 4.55 + 0.4 * pull ** 2 + 0.7 * max(0.0, 1 - (z + 0.45) / 0.9) ** 2

    def height(c, z):
        t = min(1.0, max(0.0, (z + 0.45) / (bar + 0.45)))
        sag = 0.95 * (1 - c * c) * math.sin(math.pi * t) ** 0.7
        fold = 0.05 * math.cos(math.tau * (z - first) / pitch) * abs(c) ** 5
        return top(z) - 0.16 * (1 - t ** 6) - sag + fold + 0.1 * noise.noise(V((c * 2.3, z * 0.5, 4.0)))

    rows = []
    for j, z in enumerate((-0.45, 0.15, 0.75, 1.35, 2.0, 2.65, 3.3, 3.9, 4.5)):
        row = []
        for c in cols:
            x = c * edge(z)
            draw = (0.32 * (1 - abs(math.cos(math.pi * x / 1.45)) ** 2) * (1 - abs(c) ** 6) if j == 0 else 0.0)
            row.append((x, height(c, z), z + draw))
        rows.append(row)
    rows.append([(c * 4.9, top(bar) + 0.17, bar - 0.05) for c in cols])
    rows.append([(c * 4.9, ROOF_FRONT + 0.17, ROOF_Z - 0.05) for c in cols])
    hang = lambda c: 1.05 + 0.5 * noise.noise(V((c * 2.6, 7.0, 1.0))) + 0.3 * c
    for k in (0.12, 0.4, 0.7, 1.0):
        rows.append([(c * (4.9 - 0.35 * k), ROOF_FRONT + 0.1 - k * hang(c), ROOF_Z + 0.18 + 0.1 * noise.noise(V((c * 4, k, 2.0)))) for c in cols])
    y.skin("hide", rows, skin, 0.2)

    # The legs, over the frame's corners and down its posts, each lashed there.
    down = (V((SIDE, 3.0, 11.6)) - V((ROOF_X, ROOF_FRONT, ROOF_Z))).normalized()
    along = V((0, -down.z, down.y)).normalized() * -1
    knee = V((ROOF_X + 0.16, ROOF_FRONT + 0.12, ROOF_Z + 0.1))
    for s in (-1, 1):
        for name, way in (("fore", [((4.4, 11.12, 5.35), 1.5), ((5.4, 11.12, 5.7), 1.25), (knee + V((0, 0.08, 0)), 1.05), (knee + down * 0.9 - along * 0.4, 0.95), (knee + down * 1.9 - along * 0.45, 0.8), (knee + down * 2.7 - along * 0.4, 0.4)]),
                          ("hind", [((4.4, 10.75, 0.3), 1.8), ((5.3, 11.05, -0.5), 1.4), ((6.32, 11.24, -1.5), 1.1), ((6.42, 10.3, -1.6), 1.0), ((6.55, 9.2, -1.6), 0.8), ((6.6, 8.4, -1.55), 0.4)])):
            rows = []
            for i, (p, wide) in enumerate(way):
                p = V(p)
                across = V((0.55, 0, 0.83 if name == "hind" else -0.83)).normalized() if i < 2 else V((0, 0.1, 1)).normalized() if name == "hind" else along
                rows.append([(s * q.x, q.y, q.z) for q in (p + across * (wide * k / 2) for k in (-1, -0.3, 0.3, 1))])
            y.skin(f"leg_{name}{s}", rows, skin, 0.13, up=(s, 1, 0))
        at = knee + down * 1.35
        y.lashing(f"leg_tie_fore{s}", (s * (at.x - 0.45), at.y, at.z - 0.35), "y", (0.62, 0.62), 3, cord)
        y.lashing(f"leg_tie_hind{s}", (s * 6.0, 9.6, -1.6), "y", (0.62, 0.62), 3, cord)

        # The lacing down the sides: from each hole over the iron, down outside it, under and on to the next.
        way = []
        for i in range(holes):
            z = first + pitch * i
            h = top(z)
            way += [(s * 4.85, h - 0.22, z), (s * 5.3, h + 0.07, z + 0.12), (s * (ROOF_X + 0.08), h + 0.08, z + 0.35), (s * (ROOF_X + 0.08), h - 1.0, z + 0.5),
                    (s * (ROOF_X - 0.24), h - 1.04, z + 0.6)]
        way.append((s * 4.9, top(bar) - 0.1, bar - 0.2))
        y.cord(f"lace{s}", way, cord)
    way = []
    for i in range(7):
        x = -4.35 + 1.45 * i
        way += [(x, ROOF_BACK - 0.24, HOOP_Z + 0.72), (x + 0.1, ROOF_BACK + 0.06, HOOP_Z + 0.27), (x + 0.4, ROOF_BACK + 0.06, HOOP_Z - 0.82), (x + 0.55, ROOF_BACK - 1.0, HOOP_Z - 0.1),
                (x + 0.65, ROOF_BACK - 1.05, HOOP_Z + 0.28)]
    y.cord("lace_back", way[:-3], cord)

    # The patch, sewn round.
    px, pz, half = 2.0, 1.9, (1.35, 1.1)
    on = lambda a, b: (px + a, height((px + a) / 4.75, pz + b), pz + b)
    y.skin("hide_patch", [[(lambda q: (q[0], q[1] + 0.1, q[2]))(on(a * half[0], b * half[1] + 0.12 * a)) for a in (-1, -0.4, 0.3, 1)] for b in (-1, -0.3, 0.4, 1)], m["leather"], 0.09)
    stitches = [(a, b) for a in (-0.75, -0.25, 0.25, 0.75) for b in (-1, 1)] + [(a, b) for b in (-0.6, 0.0, 0.6) for a in (-1, 1)]
    for i, (a, b) in enumerate(stitches):
        end = abs(b) == 1
        q = on(a * half[0], b * half[1] + 0.12 * a)
        o = (0.0, 0.2) if end else (0.2, 0.0)
        y.cord(f"stitch{i}", [(q[0] - o[0], q[1] + 0.08, q[2] - o[1]), (q[0], q[1] + 0.17, q[2]), (q[0] + o[0], q[1] + 0.08, q[2] + o[1])], cord, 0.055, 3)


# --- the riders' place --------------------------------------------------------------------------------------------------------------------

def back(z, h):
    """Where the pose's back leans at the height h, for a seat whose middle is at z."""
    return z - 1.97 - 0.0875 * (h - 1.5)


def seat_iron(y, m, name, x, z, out=0.12):
    """A flat iron bent for a seat's slats and its back, on two legs."""
    y.flat(f"{name}_iron", [(x, -0.42, z + 2.95), (x, -0.42, back(z, -0.4) - 0.34), (x, 6.2, back(z, 6.2) - 0.34)], (1, 0, 0), m["steel"], w=0.6)
    for k, d in enumerate((2.5, -1.6)):
        y.flat(f"{name}_leg{k}", [(x, -0.5, z + d), (x + out, -2.0, z + d)], (1, 0, 0), m["steel"], w=0.55)


def slats(y, m, name, x, z, half):
    """The seat's five slats, their top at y 0, and the back's four."""
    for i, d in enumerate((-1.3, -0.3, 0.7, 1.7, 2.7)):
        y.plank(f"{name}_slat{i}", (x - half, -0.27, z + d), (x + half - 0.1 * (i % 2), -0.27, z + d), (0, 0, 1), 0.9, 0.22, m["timber"], 0.05)
    for i, h in enumerate((1.35, 2.75, 4.15, 5.55)):
        y.plank(f"{name}_back{i}", (x - half + 0.05, h, back(z, h) - 0.15), (x + half - 0.05 - 0.12 * (i % 2), h, back(z, h) - 0.15), (0, 1, -0.0875), 1.05, 0.22, m["timber"], 0.05)


def cover(y, m, name, x, z, what):
    """What makes a place on the slats softer: a hide thrown over the back, or a folded blanket."""
    face = lambda h: back(z, h)
    if what == "hide":
        line = [(face(4) - 0.62, 3.7), (face(5.5) - 0.6, 5.6), (face(6.4) - 0.3, 6.42), (face(6.2) + 0.02, 6.15), (face(4.4) + 0.05, 4.4), (face(2.6) + 0.05, 2.6), (face(1.0) + 0.1, 0.9),
                (face(0) + 0.5, 0.05), (z, -0.02), (z + 1.9, -0.04), (z + 3.0, -0.25), (z + 3.32, -0.95), (z + 3.3, -1.55)]
        rows = []
        for j, (zz, h) in enumerate(line):
            wide = 2.15 + 0.5 * noise.noise(V((x, j * 0.8, 3.0)))
            hem = 0.5 if j in (0, len(line) - 1) else 0.0
            rows.append([(x + 0.1 + wide * c, h + hem * noise.noise(V((c * 3 + x, j, 9.0))) - (0.12 * abs(c) ** 4), zz) for c in (-1, -0.6, -0.2, 0.2, 0.6, 1)])
        y.skin(f"{name}_hide", rows, m["leather"], 0.12, up=(0, 1, 1))
    else:
        y.block(f"{name}_blanket", (x - 2.2, -0.2, z - 1.5), (x + 2.1, -0.09, z + 2.5), m["canvas"], 0.04)
        y.block(f"{name}_fold", (x - 2.1, -0.09, z - 1.45), (x + 2.15, 0.0, z + 2.3), m["canvas"], 0.04)


def seat(y, m, name, x, z, what):
    """One rider's seat: slats on two bent irons, the seat's top at y 0 and its middle at (x, z)."""
    for s in (-1, 1):
        seat_iron(y, m, f"{name}{s}", x + s * 2.2, z, s * 0.12)
    slats(y, m, name, x, z, 2.65)
    cover(y, m, name, x, z, what)


def cockpit(y, m):
    """The dash: a board on an iron before the driver, a grab bar before the passenger; the wheel, the pedals, the levers between the seats."""
    steel, dark = m["steel"], m["dark"]
    y.iron("dash_iron", [(-6.9, 3.2, 11.3), (6.9, 3.2, 11.3)], (0, 0, -1), (0, -1, 0), m["iron"], w=0.9)
    y.plank("dash", (-6.5, 2.05, 11.0), (-0.3, 2.05, 11.0), (0, 1, 0), 1.7, 0.32, m["beam"], 0.08)
    y.turned("gauge", (-1.3, 2.1, 10.85), (0, 0, -1), [(0, 0.62), (0.28, 0.62), (0.36, 0.5), (0.24, 0.46), (0.24, 0.0)], steel, 14)
    y.turned("gauge_face", (-1.3, 2.1, 10.85), (0, 0, -1), [(0.2, 0.46), (0.27, 0.44), (0.27, 0.0)], m["glass"], 14, shade=(0.7, 0.7))
    y.flat("switch", [(-5.6, 2.1, 10.85), (-5.6, 2.35, 10.4), (-5.6, 2.9, 10.3)], (1, 0, 0), steel, w=0.24, t=0.1)
    y.pipe("grab", [(1.6, 2.7, 11.1), (1.6, 2.2, 10.3), (5.4, 2.2, 10.3), (5.4, 2.7, 11.1)], 0.17, steel, bend=0.35, sides=7)
    steering_wheel(lambda ob: y.tone(fk.apply(ob), shade=(0.95, 1.0)), (DRIVER_X, -4.5, SEAT_Z - 1.5), 1.7, 0.2, m["leather"], steel, 11.0, column_radius=0.24, spoke_mat=steel, boss_mat=dark)
    for i, x in enumerate((-5.15, -3.4, -1.75)):
        y.flat(f"pedal_arm{i}", [(x, 0.4, 11.75), (x, -0.9, 11.35)], (1, 0, 0), dark, w=0.28, t=0.14)
        y.block(f"pedal{i}", (x - 0.45, -1.35, 11.1), (x + 0.45, -0.5, 11.28), steel, 0.05)
    for i, (x, z, top, lean) in enumerate(((0.35, 6.4, 1.2, -0.7), (-0.4, 5.4, 0.5, -0.4))):
        y.pipe(f"lever{i}", [(x, -1.9, z), (x, -0.4, z), (x, top, z + lean)], 0.13, steel, bend=0.5, sides=6)
        y.turned(f"knob{i}", (x, top, z + lean), (0, 1, -0.3), [(-0.05, 0.0), (0.0, 0.2), (0.2, 0.28), (0.42, 0.2), (0.48, 0.0)], m["dark"], 8)
    y.block("lever_gate", (-0.75, -2.0, 4.9), (0.75, -1.82, 7.0), steel, 0.05)
    for i, (x, cover) in enumerate(zip(SEATS, ("hide", "blanket"))):
        seat(y, m, f"seat{i}", x, SEAT_Z, cover)


# --- the tail -----------------------------------------------------------------------------------------------------------------------------

def tail(y, m):
    """The two bearers across the rails with the engine's place on them, the guard rail round it, the gearbox under it with its chain, the pipe."""
    steel, dark, iron = m["steel"], m["dark"], m["iron"]
    for i, z in enumerate(BEARERS):
        y.baulk(f"bearer{i}", [(-7.0, -1.71, z), (7.0, -1.71, z)], 1.2, 1.38, m["beam"], cut=0.14, rough=0.05, steps=6)
        y.block(f"shoe{i}", (-2.9, -1.12, z - 0.46), (3.0, -0.985, z + 0.46), steel, 0.04)
        for s in (-1, 1):
            y.block(f"bearer_plate{i}{s}", (s * 6.55 - 0.42, -1.05, z - 0.42), (s * 6.55 + 0.42, -0.9, z + 0.42), steel, 0.04)
            y.bolts(f"bearer_bolt{i}{s}", [(s * 6.55, -0.9, z)], (0, 1, 0), steel, 0.27, 0.22)
    y.pipe("guard", [(6.72, 2.45, -14.1), (6.72, 2.5, -21.4), (5.3, 2.6, -23.15), (-5.3, 2.6, -23.15), (-6.72, 2.5, -21.4), (-6.72, 2.45, -14.1)], 0.4, iron, bend=1.0, sides=10)
    for s in (-1, 1):
        y.iron(f"guard_post{s}", [(s * 5.7, -2.45, -22.85), (s * 5.5, 2.35, -22.95)], (-s, 0, 0), (0, 0, 1), iron, w=0.85)
        y.lashing(f"guard_tie{s}", (s * 6.55, 2.55, -14.6), "z", (0.42, 0.5), 3, m["cord"], 0.11)
    y.iron("tail_cross", [(-6.2, -2.4, -22.9), (6.2, -2.4, -22.9)], (0, 0, 1), (0, -1, 0), iron, w=1.0, t=0.24)
    y.block("hitch", (-0.8, -3.2, -23.3), (0.8, -2.5, -22.85), steel, 0.08)
    y.pipe("hitch_hook", [(0, -2.8, -23.1), (0, -2.85, -23.7), (0, -3.5, -23.8), (0, -3.6, -23.25)], 0.17, steel, bend=0.3, sides=7)

    y.block("gearbox", (-1.9, -3.55, -19.8), (1.5, -2.42, -17.2), dark, 0.22)
    y.block("gearbox_lid", (-1.5, -3.7, -19.4), (1.1, -3.5, -17.6), steel, 0.06)
    a, b, ra, rb = (-3.0, -18.6), (DRIVE_Y, -WHEEL_Z), 0.55, 1.15
    y.turned("sprocket_small", (1.45, *a), (1, 0, 0), [(0, 0.0), (0, 0.3), (0.5, 0.3), (0.5, ra), (0.7, ra), (0.7, 0.0)], steel, 10)
    loop = [(2.05, a[0] + ra * math.sin(t), a[1] - ra * math.cos(t)) for t in (math.radians(d) for d in range(-90, 91, 45))]
    loop += [(2.05, b[0] + rb * math.sin(t), b[1] + rb * math.cos(t)) for t in (math.radians(d) for d in range(90, -91, -36))]
    y.rub(fk.sweep("chain", loop, [(-0.09, -0.17), (0.09, -0.17), (0.09, 0.17), (-0.09, 0.17)], dark, closed=True, up=(1, 0, 0)), 0)
    y.pipe("rear_axle", [(-7.9, DRIVE_Y, -WHEEL_Z), (7.9, DRIVE_Y, -WHEEL_Z)], 0.5, iron, sides=10)
    y.turned("diff", (0, DRIVE_Y, -WHEEL_Z), (1, 0, 0), [(-1.7, 0.55), (-1.0, 0.95), (-0.4, 1.25), (0.4, 1.25), (1.0, 0.95), (1.8, 0.95), (1.85, 1.1), (2.25, 1.1), (2.3, 0.6)], dark, 14)
    for s in (-1, 1):
        y.turned(f"drum{s}", (s * 6.95, DRIVE_Y, -WHEEL_Z), (s, 0, 0), [(0, 0.6), (0.05, 1.3), (0.6, 1.35), (0.65, 0.8), (1.2, 0.8)], dark, 14)
        x = s * 6.72
        for i, half in enumerate((4.9, 3.4, 1.9)):
            y.flat(f"rear_leaf{s}{i}", [(x, -2.92 - 0.18 * i + 0.006 * z * z, -WHEEL_Z + z) for z in (half * (k / 2 - 1) for k in range(5))], (1, 0, 0), steel if i % 2 else dark, w=0.7, t=0.14, bevel=0.03)
        y.block(f"rear_hanger{s}", (x - 0.42, -3.1, -WHEEL_Z + 4.6), (x + 0.42, -2.5, -WHEEL_Z + 5.2), steel, 0.06)
        y.block(f"rear_shackle{s}", (x - 0.42, -3.1, -WHEEL_Z - 5.2), (x + 0.42, -2.5, -WHEEL_Z - 4.7), steel, 0.06)
        y.block(f"rear_clamp{s}", (x - 0.45, -4.5, -WHEEL_Z - 0.6), (x + 0.45, -2.72, -WHEEL_Z + 0.6), steel, 0.1)

    # The pipe: plain, up the right corner, clipped to the guard rail.
    x, h, z = ENGINE_AT
    y.pipe("exhaust", [(x - 2.3, h + 0.75, z - 0.7), (-4.65, h + 0.75, z - 0.7), (-4.8, h + 0.7, -22.15), (-5.1, 5.2, -22.5), PIPE_END], 0.36, m["pipe"], bend=0.8, sides=10, steps=4)
    y.turned("exhaust_mouth", tuple(V(PIPE_END) - V((-0.05, 0.5, -0.36)) * 0.4), (-0.08, 0.81, -0.58), [(0, 0.44), (0.32, 0.44), (0.32, 0.3), (0.0, 0.26)], m["pipe"], 10, caps=False)
    y.flat("exhaust_clip", [(-4.55, 3.0, -23.1), (-4.5, 3.0, -22.1), (-5.45, 3.0, -22.05), (-5.5, 3.0, -23.1)], (0, 1, 0), steel, w=0.5, t=0.12)


# --- the mudguards, no two alike ----------------------------------------------------------------------------------------------------------

def mudguards(y, m):
    """Front left a sheet of painted plate bent over two edges, front right two boards with a hide behind them, rear left the half of a drum, rear
    right thick plate bent in four; each on its own flat irons."""
    steel, z = m["steel"], WHEEL_Z
    # Front left.
    line = [(20.5, -1.15), (19.6, 0.0), (18.75, 0.95), (17.2, 1.0), (15.4, 1.03), (13.6, 1.05), (12.35, -0.2)]
    dent = lambda x, zz: -0.16 * max(0.0, 1 - math.hypot(x - 8.6, zz - 17.4) / 1.8) ** 2
    y.rub(fk.grid("guard_fl", [[(x, h + dent(x, zz), zz) for x in (5.95, 7.0, 8.0, 9.0, 9.7)] for zz, h in line], m["ochre"], 0.2, outward=(7.8, -4, z)), 0.05)
    y.pipe("guard_fl_edge", [(9.75, h - 0.1, zz) for zz, h in line], 0.13, m["ochre"], bend=0.2, sides=6)
    y.flat("guard_fl_iron0", [(4.32, 0.2, 18.1), (5.3, 0.72, 18.1), (9.3, 0.7, 18.1)], (0, 0, 1), steel, w=0.7)
    y.flat("guard_fl_iron1", [(4.62, 1.85, 13.95), (5.4, 0.78, 13.95), (9.3, 0.74, 13.95)], (0, 0, 1), steel, w=0.7)
    y.bolts("guard_fl_bolt", [(x, h, zz) for zz, h in ((18.1, 0.98), (13.95, 1.04)) for x in (6.5, 9.0)], (0, 1, 0), steel, 0.18)

    # Front right.
    for i, x in enumerate((-6.75, -8.42)):
        y.plank(f"guard_fr{i}", (x, 0.32 - 0.08 * i, 19.5 - 0.3 * i), (x, 1.02 - 0.05 * i, 12.7 + 0.2 * i), (1, 0.03 * i, 0), 1.6, 0.34, m["timber"], 0.08, skew=(0.12, -0.08))
    y.flat("guard_fr_iron0", [(-4.3, 0.1, 18.3), (-5.5, 0.18, 18.3), (-9.2, 0.14, 18.3), (-9.42, 0.6, 18.3)], (0, 0, 1), steel, w=0.75)
    y.flat("guard_fr_iron1", [(-4.62, 1.85, 13.9), (-5.35, 0.66, 13.9), (-9.2, 0.62, 13.9), (-9.42, 1.05, 13.9)], (0, 0, 1), steel, w=0.75)
    y.bolts("guard_fr_bolt", [(x, h, zz) for zz, h in ((18.3, 0.6), (13.9, 1.05)) for x in (-6.75, -8.42)], (0, 1, 0), steel, 0.19)
    flap = [[(-6.1 - 3.0 * c, 0.92 - 2.6 * t + (0.35 * noise.noise(V((c * 5, 3.0, t))) if t == 1 else 0.0), 12.72 - 0.12 * math.sin(3 * t) + 0.12 * noise.noise(V((c * 4, t * 3, 5.0)))) for c in
             (0, 0.25, 0.5, 0.75, 1)] for t in (0, 0.3, 0.65, 1)]
    y.skin("guard_fr_flap", flap, m["leather"], 0.13, up=(0, 0, 1))

    # Rear left.
    y.arch("guard_rl", 7.4, 11.2, -z, REAR_Y, 5.35, 22, 152, 0.18, m["rust"], steps=9, across=2, ribs=(8.35, 10.25), dents=[(60, 9.6, 2.2, 0.35)])
    # Rear right.
    y.arch("guard_rr", -11.15, -7.4, -z, REAR_Y, 5.35, 34, 150, 0.27, m["sheet"], steps=4, across=2)
    a = math.radians(77.5)
    n = V((0, math.sin(a), math.cos(a)))
    y.slab("guard_rr_patch", tuple(V((-9.2, REAR_Y, -z)) + n * 5.5), (1, 0, 0), V((1, 0, 0)).cross(-n), cham(-1.2, -0.95, 1.25, 1.0, 0.3), 0.16, m["rust"])
    back = [[(-7.6 - 3.3 * c, -0.25 - 2.6 * t + (0.4 * noise.noise(V((c * 5, 8.0, t))) if t == 1 else 0.0), -z - 4.8 - 0.75 * t + 0.12 * noise.noise(V((c * 4, t * 3, 2.0)))) for c in
             (0, 0.25, 0.5, 0.75, 1)] for t in (0, 0.35, 0.7, 1)]
    y.skin("guard_rr_flap", back, m["leather"], 0.13, up=(0, 0, -1))
    for s in (-1, 1):
        y.flat(f"guard_r_iron{s}0", [(s * 6.3, 1.5, -z), (s * 7.2, 2.42, -z), (s * 10.9, 2.42, -z)], (0, 0, 1), steel, w=0.8)
        y.flat(f"guard_r_iron{s}1", [(s * 6.7, -1.2, -20.4), (s * 7.4, 0.1, -20.4), (s * 10.8, 0.16, -20.4)], (0, 0, 1), steel, w=0.7)
        y.bolts(f"guard_r_bolt{s}", [(s * x, 2.74 if s > 0 else 2.7, -z) for x in (7.8, 10.7)], (0, 1, 0), steel, 0.2)


# --- what it carries ----------------------------------------------------------------------------------------------------------------------

def load(y, m):
    """A bedroll strapped outside the right of the bay, a can on the left, the tow rope coiled on the nose behind its ring."""
    c, r, z0, z1 = (-8.4, 1.15), 0.9, -11.0, -5.2
    y.turned("bedroll", (*c, z0), (0, 0, 1), [(0.15, 0.0), (0.0, 0.3), (0.12, 0.45), (0.0, 0.62), (0.1, 0.86), (0.5, r), (2.8, r * 1.03), (5.3, r), (5.7, 0.84), (5.6, 0.6), (5.75, 0.4), (5.65, 0.0)],
             m["canvas"], 14)
    for z in (z0 + 1.2, z1 - 1.2):
        ring = [(c[0] + (r + 0.09) * math.cos(t), c[1] + (r + 0.09) * math.sin(t), z) for t in (math.radians(d) for d in range(-40, 221, 29))]
        y.flat(f"roll_strap{z}", [(-7.42, 2.3, z)] + ring[2:] + [(-7.42, -0.1, z)], (0, 0, 1), m["strap"], w=0.5, t=0.1, bevel=0)
    # The can, in a frame of flat iron.
    y.block("can", (7.8, -2.0, -11.0), (8.95, 1.0, -8.7), m["sheet"], 0.2)
    y.block("can_seam", (8.3, -2.06, -11.06), (8.44, 1.06, -8.64), m["steel"], 0.05)
    y.turned("can_cap", (8.4, 1.0, -9.2), (0, 1, 0), [(0, 0.3), (0.3, 0.3), (0.3, 0.38), (0.5, 0.38), (0.5, 0.0)], m["steel"], 8)
    y.flat("can_iron", [(7.6, -0.6, -11.16), (9.05, -0.6, -11.16), (9.05, -0.6, -8.54), (7.6, -0.6, -8.54)], (0, 1, 0), m["steel"], w=0.5, t=0.14)
    y.flat("can_shelf", [(7.5, -2.5, -9.85), (7.7, -2.12, -9.85), (9.1, -2.12, -9.85), (9.1, -1.6, -9.85)], (0, 0, 1), m["steel"], w=1.6, t=0.14)
    way = []
    for i in range(33):
        t = math.tau * i / 10
        way.append((-0.35 + (1.0 + 0.09 * math.sin(i * 1.7)) * math.cos(t), -0.5 + 0.09 * i / 5, 20.9 + (0.95 + 0.07 * math.cos(i * 2.3)) * math.sin(t)))
    y.cord("coil", way, m["cord"], 0.17, 5)


def build_body(m):
    parts = []
    y = Yard(parts.append, seed=11)
    for part in (nose, lamps, front_axle, tub, steps, frame, hide, cockpit, tail, mudguards, load):
        part(y, m)
    return parts


# --- the bay's kits and the armour --------------------------------------------------------------------------------------------------------

def build_seats(m):
    """The second row: one bench across the bay on three bent irons, a hide over one end of it, a blanket on the other."""
    parts = []
    y = Yard(parts.append, seed=23)
    for i, x in enumerate((-5.4, 0.0, 5.4)):
        seat_iron(y, m, f"bench{i}", x, BAY_SEAT_Z, 0.0)
    slats(y, m, "bench", 0.0, BAY_SEAT_Z, 6.2)
    for x, what in zip(SEATS, ("blanket", "hide")):
        cover(y, m, f"bench{x}", x, BAY_SEAT_Z, what)
    return parts


def build_cargo(m):
    """The trunk: a plank chest across the bay on two skids, irons round its corners and over its lid, a rolled canvas and a sack on top, two
    ropes over it all to the bay's rings."""
    parts = []
    y = Yard(parts.append, seed=37)
    timber, steel, cord = m["timber"], m["steel"], m["cord"]
    x, z0, z1, low, top = 5.6, -13.2, -4.2, -1.55, 4.2
    for i, z in enumerate((-12.0, -5.4)):
        y.block(f"skid{i}", (-5.2, -2.0, z - 0.45), (5.2, -1.58, z + 0.45), m["beam"], 0.08)
    wide = (top - low) / 3
    for i in range(3):
        h = low + wide * (i + 0.5)
        for k, z in enumerate((z0, z1)):
            y.plank(f"long{k}{i}", (-x + 0.04 * i, h, z), (x - 0.05 * (i % 2), h, z), (0, 1, 0), wide - 0.06, 0.3, timber)
        for s in (-1, 1):
            y.plank(f"end{s}{i}", (s * (x - 0.2), h, z0 + 0.16), (s * (x - 0.2), h, z1 - 0.16), (0, 1, 0), wide - 0.06, 0.3, timber)
    for s in (-1, 1):
        for k, (z, way) in enumerate(((z0 - 0.19, 1), (z1 + 0.19, -1))):
            y.iron(f"corner_iron{s}{k}", [(s * (x + 0.04), low, z), (s * (x + 0.04), top - 0.05, z)], (-s, 0, 0), (0, 0, way), steel, w=0.95, t=0.13)
            y.bolts(f"corner_nail{s}{k}", [(s * (x + 0.04), h, z + way * 0.5) for h in (0.4, 2.0, 3.6)], (s, 0, 0), steel, 0.13, 0.1)
    # The lid, its boards along the car, two irons over them that are its hinges on the right and its hasps on the left.
    count = 6
    for i in range(count):
        a = -x - 0.15 + (2 * x + 0.3) * (i + 0.5) / count
        y.plank(f"lid{i}", (a, top + 0.16, z0 - 0.35 - 0.1 * (i % 2)), (a, top + 0.16, z1 + 0.35 + 0.08 * (i % 3)), (1, 0, 0), (2 * x + 0.3) / count - 0.07, 0.32, timber, shade=WEATHERED)
    for k, z in enumerate((-12.1, -7.7)):
        y.flat(f"lid_iron{k}", [(-x - 0.14, 2.3, z), (-x - 0.28, top + 0.42, z), (x + 0.28, top + 0.42, z), (x + 0.14, 2.6, z)], (0, 0, 1), steel, w=0.8, t=0.15)
        y.bolts(f"lid_bolt{k}", [(a, top + 0.49, z) for a in (-4.7, -1.6, 1.6, 4.7)], (0, 1, 0), steel, 0.17)
        y.block(f"lock{k}", (x + 0.16, 2.0, z - 0.42), (x + 0.5, 2.9, z + 0.42), m["dark"], 0.1)
    # On the lid the canvas along the car, the sack beside it with its neck tied.
    rx, ry, r, z = 2.9, top + 1.44, 1.05, -12.9
    y.turned("roll", (rx, ry, z), (0, 0, 1), [(0.15, 0.0), (0.0, 0.3), (0.14, 0.5), (0.0, 0.72), (0.1, 0.95), (0.5, r), (2.6, r * 1.04), (4.4, r * 0.97), (7.8, r), (8.2, 0.9), (8.1, 0.55), (8.3, 0.35), (8.18, 0.0)],
             m["canvas"], 14, shade=(0.78, 0.86))
    sx, sy = -4.7, top + 1.3
    ob = fk.revolve("sack", (sx, sy, -5.95), (1, 0, 0.12), [(0.0, 0.0), (0.05, 0.7), (0.5, 1.2), (1.4, 1.4), (2.6, 1.32), (3.4, 0.95), (3.75, 0.42), (3.95, 0.3), (4.3, 0.62), (4.35, 0.0)], m["leather"], 12)
    for v in ob.data.vertices:
        # Its own weight flattens it on the lid.
        v.co.z += 0.35 * max(0.0, (sy - 0.1) - v.co.z) + 0.16 * noise.noise(V((v.co.x * 0.7, v.co.y * 0.7, 3.0)))
    y.tone(ob, shade=(0.95, 1.0))
    y.lashing("sack_tie", (sx + 3.85, sy, -5.49), "x", (0.3, 0.3), 2, cord, 0.08)
    # Two ropes across, drawn tight over the canvas, the front one over the sack too, down to the bay's rings (tub).
    bend = [(rx + (r + 0.09) * math.cos(t), ry + (r + 0.09) * math.sin(t)) for t in (math.radians(d) for d in (48, 66, 85, 104))]
    for k, (ring, z, rest) in enumerate(((-4.6, -5.75, [(sx + 2.2, sy + 1.5), (sx + 1.3, sy + 1.5), (sx + 0.55, sy + 1.27), (sx + 0.05, sy + 0.78)]), (-11.0, -10.3, []))):
        y.cord(f"rope{k}", [(6.7, 1.5, ring), (x + 0.3, top + 0.2, z), (x + 0.08, top + 0.44, z)] + [(a, h, z) for a, h in bend + rest]
               + [(-x - 0.08, top + 0.44, z), (-x - 0.3, top + 0.2, z), (-6.7, 1.5, ring)], cord, 0.12, 5)
    return parts


def build_gunmount(m):
    """The turret's kit: the gunner's seat and the box of rounds in the bay, and over the engine a platform of planks on angle iron, its front
    legs on the bay's floor, its rear ones on the guard rail. A game turret brings a base of its own whose feet stand as wide as the platform
    is; the harpoon guns' shield hangs down before it through the gap in the planks."""
    parts = []
    y = Yard(parts.append, seed=29)
    iron, steel, timber = m["iron"], m["steel"], m["timber"]
    seat(y, m, "gunner", 0.0, BAY_SEAT_Z, "hide")
    x, h, z = GUN_FOOT
    front, rear, gap = -13.45, -23.4, -15.75
    # The deck: a pair of planks down each side, the feet's place; three shorter ones in the middle, a band over their ends.
    for s in (-1, 1):
        for i, (a, wide) in enumerate(((4.18, 1.12), (3.0, 1.12))):
            y.plank(f"side{s}{i}", (s * a, h - 0.26, front + 0.15 * i), (s * a, h - 0.26, rear - 0.12 * i), (1, 0, 0), wide, 0.36, timber, shade=WEATHERED)
    for i, a in enumerate((-1.62, 0.0, 1.62)):
        y.plank(f"middle{i}", (a, h - 0.36, gap - 0.1 * (i % 2)), (a, h - 0.36, rear + 0.14 * (i % 2)), (1, 0, 0), 1.55, 0.36, timber, shade=WEATHERED)
    y.flat("deck_band", [(-2.35, h - 0.13, rear + 0.55), (2.35, h - 0.13, rear + 0.55)], (0, 0, 1), steel, w=0.85, t=0.12)
    y.slab("ring_plate", (x, h - 0.19, z), (0, 0, 1), (1, 0, 0), cham(-2.0, -2.2, 2.05, 2.2, 0.55), 0.15, steel, 0.05)
    y.turned("ring", (x, h - 0.05, z), (0, 1, 0), [(0, 0.0), (0, 1.95), (0.03, 1.95), (0.05, 1.85), (0.05, 0.0)], m["dark"], 18)
    y.bolts("ring_bolt", [(x + a, h - 0.04, z + b) for a in (-1.8, 1.8) for b in (-1.5, 1.55)], (0, 1, 0), steel, 0.2)
    y.turned("bearing", (x, h - 1.9, z), (0, 1, 0), [(0, 0.0), (0, 1.1), (0.2, 1.3), (1.35, 1.3), (1.36, 0.0)], m["rust"], 14)
    # What carries it: two irons along, three across, four legs, and flat straps bolted across the corners.
    def brace(name, a, b, out):
        way = (V(b) - V(a)).normalized()
        y.flat(name, [a, b], tuple(way.cross(V(out))), steel, w=0.75, t=0.16)
        y.bolts(f"{name}_bolt", [tuple(p + V(out) * 0.08) for p in (V(a) + way * 0.38, V(b) - way * 0.38)], out, steel, 0.17)

    for s in (-1, 1):
        y.iron(f"deck_long{s}", [(s * 4.62, h - 0.46, front + 0.05), (s * 4.62, h - 0.46, rear + 0.3)], (-s, 0, 0), (0, -1, 0), iron, w=0.95)
    for i, zz in enumerate((front + 0.03, gap - 0.35, rear + 0.9)):
        y.iron(f"deck_cross{i}", [(-4.35, h - 0.66, zz), (4.35, h - 0.66, zz)], (0, 0, -1), (0, -1, 0), iron, w=0.85)
    for s in (-1, 1):
        y.iron(f"leg_front{s}", [(s * 5.0, -2.0, -13.35), (s * 4.55, h - 0.7, -13.35)], (-s, 0, 0), (0, 0, -1), iron, w=0.85, t=0.22)
        y.block(f"leg_foot{s}", (s * 4.6 - 0.75, -2.0, -14.25), (s * 4.6 + 0.75, -1.86, -12.4), steel, 0.04)
        y.bolts(f"leg_foot_bolt{s}", [(s * 4.6 + d, -1.86, -12.85) for d in (-0.4, 0.4)], (0, 1, 0), steel, 0.18)
        y.block(f"leg_clip{s}", (s * 4.4 - 0.45, 2.05, -14.3), (s * 4.4 + 0.45, 2.75, -13.6), steel, 0.05)
        y.bolts(f"leg_bolt{s}", [(s * 4.62, h - 0.92, zz) for zz in (-13.62, -14.02)], (s, 0, 0), steel, 0.17)
        y.iron(f"leg_rear{s}", [(s * 3.95, 2.95, -23.1), (s * 3.95, h - 0.7, -22.75)], (-s, 0, 0), (0, 0, 1), iron, w=0.95)
        y.flat(f"leg_clamp{s}", [(s * 3.5, 3.6, -22.62), (s * 3.5, 2.1, -22.6), (s * 3.5, 2.05, -23.7), (s * 3.5, 3.1, -23.72), (s * 3.5, 3.4, -23.15)], (1, 0, 0), steel, w=0.75, t=0.14)
        brace(f"knee_front{s}", (s * 4.45, 4.8, -13.27), (s * 2.2, h - 0.95, -13.31), (0, 0, 1))
        brace(f"knee_side{s}", (s * 4.77, 4.7, -13.75), (s * 4.7, h - 0.9, -16.6), (s, 0, 0))
        brace(f"knee_rear{s}", (s * 3.7, 5.0, -22.98), (s * 1.6, h - 1.0, -22.8), (0, 0, -1))
        y.flat(f"knee_tail{s}", [(s * 4.05, 4.7, -22.6), (s * 4.45, h - 0.8, -20.1)], (1, 0, 0), steel, w=0.6, t=0.18)
    # The rounds: a plank box with a rope to lift it by, irons round it.
    x0, x1, z0, z1, top = 3.55, 6.3, -11.6, -7.3, 0.55
    for i in range(2):
        b = -1.36 + 1.24 * i
        for k, xx in enumerate((x0 + 0.13, x1 - 0.13)):
            y.plank(f"box_long{k}{i}", (xx, b, z0), (xx, b, z1), (0, 1, 0), 1.2, 0.26, m["beam"], 0.05)
        for k, zz in enumerate((z0 + 0.15, z1 - 0.15)):
            y.plank(f"box_end{k}{i}", (x0 + 0.27, b, zz), (x1 - 0.27, b, zz), (0, 1, 0), 1.2, 0.26, m["beam"], 0.05)
        y.plank(f"box_lid{i}", ((x0 + x1) / 2 - 0.68 + 1.36 * i, top + 0.02, z0 - 0.1), ((x0 + x1) / 2 - 0.68 + 1.36 * i, top + 0.02, z1 + 0.1), (1, 0, 0), 1.33, 0.24, m["beam"], 0.05)
    for k, zz in enumerate((z0 + 0.9, z1 - 0.9)):
        y.flat(f"box_iron{k}", [(x0 - 0.05, -1.95, zz), (x0 - 0.05, top + 0.2, zz), (x1 + 0.05, top + 0.2, zz), (x1 + 0.05, -1.95, zz)], (0, 0, 1), steel, w=0.55, t=0.12)
    y.cord("box_rope", [((x0 + x1) / 2 - 0.7, -0.1, z1 + 0.02), ((x0 + x1) / 2 - 0.55, -0.5, z1 + 0.4), ((x0 + x1) / 2 + 0.55, -0.5, z1 + 0.4), ((x0 + x1) / 2 + 0.7, -0.1, z1 + 0.02)], m["cord"], 0.12, 5)
    return parts


# The plane of the front posts' slanting part: up it, and out of it.
POST_UP = (V((0, ROOF_FRONT, ROOF_Z)) - V((0, 3.0, 11.6))).normalized()
POST_OUT = V((0, -POST_UP.z, POST_UP.y))


def on_posts(x, up, lift=0.0):
    """A game point on the front posts' plane: up them from where they lean back, lift out of it."""
    return tuple(V((x, 3.0, 11.6)) + POST_UP * up + POST_OUT * lift)


def build_armour_scrap(m):
    """The scrap plates: what lay about, hung where a bolt hits first, with gaps between: a plate before the nose and one over it, a low screen
    on the front posts (iron before the driver, two planks beside), an iron door on the driver's side, two boards lashed to the other, a
    plate hooked on the guard rail behind the engine."""
    parts = []
    y = Yard(parts.append, seed=41)
    iron, steel, plate, rust, sheet, timber, cord = m["iron"], m["steel"], m["plate"], m["rust"], m["sheet"], m["timber"], m["cord"]
    # Before the nose between the lamps, on two irons on the beam; and over the open nose beside the slab.
    lean = V((0, 0.985, -0.173))
    y.slab("breast", (0, -0.78, 23.0), (1, 0, 0), lean, [(-2.1, 0.1), (1.6, 0.0), (2.05, 0.5), (1.95, 2.75), (1.35, 3.25), (-1.65, 3.35), (-2.05, 2.85)], 0.32, rust, warp=0.06, dents=[(-0.4, 1.8, 1.4, -0.25)])
    for i, x in enumerate((-1.25, 1.1)):
        y.flat(f"breast_iron{i}", [(x, -0.72, 20.6), (x, -0.72, 22.72), (x, 2.0, 22.36)], (1, 0, 0), steel, w=0.85, t=0.18)
        y.bolts(f"breast_bolt{i}", [tuple(V((x, -0.78, 23.0)) + lean * b + V((0, 0.173, 0.985)) * 0.32) for b in (0.8, 2.4)], (0, 0.173, 0.985), steel, 0.2)
    y.slab("nose_plate", on_nose(0, 0, 0.35), (-1, 0, 0), DOWN, [(-0.55, 4.35), (0.75, 4.2), (1.15, 2.75), (4.95, 2.72), (4.75, 7.1), (4.0, 7.85), (-0.3, 7.6)], 0.28, rust, warp=0.05,
           dents=[(2.4, 5.4, 1.7, -0.25)])
    y.bolts("nose_plate_bolt", [on_nose(-a, b, 0.64) for a, b in ((4.35, 3.3), (4.2, 5.2), (4.05, 7.0), (0.1, 4.75))], LIFT, steel, 0.22)
    # The screen.
    y.iron("screen_post", [on_posts(-0.1, 1.25, -0.03), on_posts(-0.1, 6.1, -0.03)], (1, 0, 0), -POST_OUT, iron, w=0.9)
    y.slab("screen", on_posts(0, 0, 0.0), (1, 0, 0), POST_UP, [(-6.9, 1.75), (0.7, 1.75), (0.7, 5.0), (-0.1, 5.7), (-5.5, 5.95), (-6.6, 5.2)], 0.3, plate, warp=0.05, dents=[(-3.0, 3.6, 2.0, -0.2)], shade=(0.66, 0.74))
    for i, (up, wide, lift) in enumerate(((2.72, 1.8, 0.47), (4.35, 1.75, 0.78))):
        y.plank(f"screen_board{i}", on_posts(0.25, up, lift), on_posts(6.95 - 0.35 * i, up + 0.05 - 0.2 * i, lift), POST_UP, wide, 0.32, timber, skew=(0.0, 0.12), shade=WEATHERED)
    for s, ups in ((-1, (2.3, 4.6)), (1, (2.6, 4.3))):
        for k, up in enumerate(ups):
            edge = SIDE - 0.0914 * up
            out = 0.36 if s < 0 else (0.7, 1.02)[k]
            y.flat(f"screen_hook{s}{k}", [on_posts(s * (edge - 1.5), up, out), on_posts(s * (edge + 0.14), up, out), on_posts(s * (edge + 0.14), up, -1.05), on_posts(s * (edge - 0.5), up, -1.1)], tuple(POST_UP), steel, w=0.6, t=0.14)
            y.bolts(f"screen_bolt{s}{k}", [on_posts(s * (edge - 1.1), up, out + 0.07)], tuple(POST_OUT), steel, 0.19)
    y.bolts("screen_mid_bolt", [on_posts(0.42, up, lift) for up, lift in ((2.7, 0.64), (4.35, 0.95))], tuple(POST_OUT), steel, 0.19)
    # The driver's door.
    y.wall("door", "-x", -7.75, [(-0.55, -0.85), (9.0, -1.0), (9.35, 2.6), (8.2, 4.5), (0.2, 4.9), (-0.55, 4.2)], 0.28, sheet, warp=0.06, dents=[(4.6, 1.4, 2.4, 0.32)])
    for i, h in enumerate((1.5, 3.7)):
        y.flat(f"door_hinge{i}", [(-7.52, h, -2.1), (-7.52, h, -1.0), (-8.1, h, -0.3), (-8.1, h, 3.3 - 0.5 * i)], (0, 1, 0), steel, w=0.75, t=0.15)
        y.bolts(f"door_bolt{i}", [(-8.17, h, z) for z in (0.5, 2.3)] + [(-7.6, h, -1.7)], (-1, 0, 0), steel, 0.19)
    y.pipe("door_pin", [(-7.86, 0.9, -0.62), (-7.86, 4.35, -0.62)], 0.17, steel, sides=7)
    y.flat("door_latch", [(-8.1, 2.9, 7.6), (-8.1, 2.9, 9.7), (-7.42, 2.9, 10.3), (-7.42, 2.9, 10.9)], (0, 1, 0), steel, w=0.6, t=0.15)
    # The boards on the other side.
    for i, (h, z0, z1) in enumerate(((2.05, -2.3, 10.9), (3.86, -2.0, 10.2))):
        y.plank(f"side_guard{i}", (8.15, h, z0), (8.15, h + 0.06 - 0.1 * i, z1), (0, 1, 0), 1.72, 0.36, timber, 0.08, skew=(0.1, -0.12))
    for z, name in ((-1.55, "back"), (10.55, "fore")):
        y.block(f"side_pack_{name}", (7.1 if name == "back" else 7.32, 1.5, z - 0.4), (7.96, 4.4, z + 0.4), m["beam"], 0.08)
        y.lashing(f"side_tie_{name}", (7.72, 3.0, z), "y", (0.72, 0.62), 4, cord, 0.11)
    # Behind the engine.
    y.slab("tail_plate", (0, -0.9, -23.68), (-1, 0, 0), (0, 1, 0), [(-4.6, 0.3), (3.1, 0.0), (3.7, 0.7), (3.6, 4.2), (2.9, 5.0), (-4.2, 5.2), (-4.7, 4.5)], 0.3, rust, warp=0.07, dents=[(-0.6, 2.4, 2.2, -0.3)])
    for i, x in enumerate((2.45, -2.05)):
        y.flat(f"tail_hook{i}", [(x, 0.7, -24.06), (x, 3.2, -24.06), (x, 3.2, -22.62), (x, 2.2, -22.56)], (1, 0, 0), steel, w=0.75, t=0.15)
        y.bolts(f"tail_bolt{i}", [(x, h, -24.13) for h in (1.0, 2.3)], (0, 0, -1), steel, 0.19)
    return parts


# --- the picture's wheels -----------------------------------------------------------------------------------------------------------------

def build_wheel(m, radius, width):
    """A plain tyre on its disc, centred on the origin with its axle along x, for the picture."""
    h, rim = width / 2, radius * 0.62
    parts = [fk.revolve("tyre", (0, 0, 0), (1, 0, 0), [(-h * 0.7, rim), (-h, radius - 0.5), (-h * 0.8, radius), (h * 0.8, radius), (h, radius - 0.5), (h * 0.7, rim)], m["dark"], 24),
             fk.revolve("disc", (0, 0, 0), (1, 0, 0), [(-0.3, 0), (-0.3, rim), (0.3, rim), (0.3, 0)], m["steel"], 18)]
    return parts


# --- all of it ----------------------------------------------------------------------------------------------------------------------------

def materials():
    """Old iron in three depths, one dull ochre, timber, hide and canvas: the frame and the small irons pitted, the plates smoother."""
    pitted = ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds")
    timber, cloth = ("OldTimber_DIF.dds", "OldTimber_NML.dds"), ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds")
    pelt = ("Leatheresque_DIF.dds", "Leatheresque_NML.dds")
    mat = lambda name, pair, tile, tint, rough=0.85, metal=0.2: tiled_material(name, pair[0], tile, pair[1], rough=rough, metal=metal, tint=tint)
    m = {
        "iron": mat("Iron", pitted, 17, (0.355, 0.33, 0.335)),
        "steel": mat("Dull", pitted, 9, (0.285, 0.262, 0.265)),
        "dark": mat("Dark", ("wall02.dds", "wall02_n.dds"), 12, (0.95, 0.9, 0.86)),
        "sheet": mat("Sheet", ("Scratch_C_13.dds", "Scratch_C_13_n.dds"), 22, (0.43, 0.40, 0.37)),
        "plate": mat("Plate", ("BoneLoop_DIF_WHITE_HI.dds", "Corrosion_C_12_n.dds"), 23, (0.68, 0.67, 0.67)),
        "rust": mat("OldIron", ("BoneLoop_DIF.dds", "Corrosion_C_12_n.dds"), 21, (0.98, 0.99, 0.96)),
        "pipe": mat("Burnt", pitted, 6, (0.30, 0.225, 0.19)),
        # The one sheet of paint it had: a dull ochre, flaking.
        "ochre": mat("Ochre", ("BoneLoop_DIF_WHITE_HI.dds", "BoneLoop_NML.dds"), 24, (0.74, 0.62, 0.44)),
        "timber": mat("Timber", timber, 14, (0.80, 0.77, 0.71), 0.95, 0.0),
        "beam": mat("Baulk", timber, 14, (0.90, 0.78, 0.65), 0.95, 0.0),
        "canvas": mat("Canvas", cloth, 14, (0.56, 0.56, 0.53), 0.95, 0.0),
        "strap": mat("Strap", cloth, 5, (0.30, 0.27, 0.25), 0.9, 0.0),
        "hide": mat("Hide", pelt, 19, (0.60, 0.545, 0.58), 0.95, 0.0),
        "leather": mat("Pelt", pelt, 13, (0.42, 0.38, 0.41), 0.95, 0.0),
        "cord": tiled_material("Cord", "rope.png", 3, own=True, rough=0.95, tint=(0.47, 0.475, 0.50)),
        "glass": tiled_material("Lamp", "Scratch_C_82.dds", 14, None, rough=0.3, tint=(0.64, 0.585, 0.57)),
    }
    return m


def road(dirt, high, low, colour, only):
    """dirt with what the road leaves on bare metal: colour from the height low down, uneven at its edge, nothing above high."""
    def fn(p, name):
        got = dirt(p, name)
        if name not in only:
            return got
        edge = 1.2 * noise.noise(Vector((p[0] / 5 + 3, p[1] / 5, p[2] / 5)))
        k = min(1.0, max(0.0, (high + edge - p[1]) / (high - low)))
        return tuple(g * (1 + (c - 1) * k) for g, c in zip(got, colour))
    return fn


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    m = materials()
    prefix, used = "MadBeepRat", []
    grime = fk.grime(-6.0, 3.0, dark=0.74, patch=0.2, size=8.0)
    spots = [((7.7, 2.2, -1.6), 1.0, 3.0), ((-7.4, 2.4, -6.0), 1.2, 3.5), ((-7.4, 2.4, -9.2), 0.9, 2.6), ((3.0, 2.0, 15.0), 1.4, 2.0)]
    bare, brown = ("Iron", "Sheet", "Plate"), (0.84, 0.72, 0.63)
    dirt = road(fk.stain(grime, spots, patches=0.07, size=11.0, colour=brown, only=bare), 0.6, -1.6, brown, bare)

    def write(name, parts, file):
        ob = join(name, parts)
        bake_vertex_ao(ob)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, file), dirt))
        return ob

    body = write("body", build_body(m), "madbeep_rat_body.mesh")
    write("seats", build_seats(m), "madbeep_rat_seats.mesh")
    write("cargo", build_cargo(m), "madbeep_rat_cargo.mesh")
    write("gunmount", build_gunmount(m), "madbeep_rat_gunmount.mesh")
    write("armour_scrap", build_armour_scrap(m), "madbeep_rat_armour_scrap.mesh")
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_rat.material"), prefix, used, OUT_DIR)

    if PICTURE:
        wheels = []
        for name, radius, width, at in (("front", FRONT_RADIUS, FRONT_WIDTH, (FRONT_X, FRONT_Y, WHEEL_Z)), ("rear", REAR_RADIUS, REAR_WIDTH, (REAR_X, REAR_Y, -WHEEL_Z))):
            wheel = join(f"wheel_{name}", build_wheel(m, radius, width))
            wheels += [placed(wheel, (s * at[0], *at[1:])) for s in (-1, 1)]
        engine = []
        ek.build(ek.Place(engine.append, m | ek.materials(), ENGINE_AT, 90), "rattler")
        picture([body, join("engine", engine)], PICTURE, wheels,
                beneath=[suspension_frame([(WHEEL_Z, FRONT_X - FRONT_WIDTH / 2, FRONT_Y), (-WHEEL_Z, REAR_X - REAR_WIDTH / 2, REAR_Y)])])


main()
