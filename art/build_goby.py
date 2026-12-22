"""Builds the Goby in Blender (headless) and writes the game meshes: a 5.5 m flat-bottomed plank skiff patched with steel, a fast scout. A
raised foredeck with a lantern on a post and a hand winch for the grapnel, a steel console with a bare windshield frame on the driver's side,
a bench for two behind it, a scrap engine clamped on the transom with its pipe turned up and back.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_goby.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes madbeep_goby_body.mesh,
the attachments' madbeep_goby_seats.mesh (a second bench ahead of the console) and madbeep_goby_cargo.mesh (crates on the floor and the
foredeck), the armour's madbeep_goby_armour_scrap.mesh (armourkit's scrap tier), the outboard motor's madbeep_goby_motor.mesh (its origin on
its swivel, MOTOR) and madbeep_goby.material. The grapnel is build_anchors.py's mesh, drawn by the game in its roller (anchor(): its hawse
and stowed pose, printed); --preview renders it there (-anchor). The screw is the fitted item's mesh (build_propellers.py), drawn turning on the gearcase (SCREW)
and swung with the motor; --preview also renders the motor hard over each way and the screw (-helm-*).

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward, origin at the physics box's middle):
the box is 18 by 6 by 55, floating 1.5 deep, so the water is at y -1.5 (the floor is over it with a full load too, or the water would show
inside). The floor's top is at FLOOR, the benches' cushions' tops at SEAT_TOP,
their middles at BENCH_Z (the stock one) and FRONT_BENCH_Z (the attachment's); MadBeepMod's seats are 4.5 under and 1.5 behind those.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anchorkit  # noqa: E402
import armourkit as ak  # noqa: E402
from blendkit import (OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, picture, reset, torus, tube,
                      write_tiled_materials)
from boatkit import Hull, bench, crate, ease, export_part, fitted_screw, lantern, materials, render, render_helm, render_setup, show_tints, taken, views

STERN, BOW, HALF, BOTTOM, WATER = -27.5, 27.5, 9.0, -3.0, -1.5
FLOOR, FOREDECK, FOREDECK_Z = 0.0, 2.6, 14.0
SEAT_TOP, BENCH_Z, FRONT_BENCH_Z, SEAT_X = 4.5, -12.0, 7.6, 3.6
# The console's middle across (the driver's side) and its faces along z.
CONSOLE_X, CONSOLE_BACK, CONSOLE_FRONT, CONSOLE_TOP = -3.6, -5.2, -2.2, 6.6
# The lantern's middle, on the bow post: MadBeepMod's light.
LAMP = (0.0, 7.0, 25.6)
# The exhaust's end over the engine, pointing up and back (0, 1, -1): MadBeepMod's outlet.
EXHAUST_END = (2.4, 11.6, -30.6)
# The screw's hub on the gearcase's end and its blades' length (the stock small one's: MadBeepMod's screw slot), and the motor's swivel on the
# clamp (MadBeepMod's motor part swings about the upright through it).
SCREW, SCREW_RADIUS, MOTOR = (0.0, -4.4, -31.3), 1.3, (0.0, 4.0, -28.3)
# The grapnel (anchorkit's, at ANCHOR_SCALE) on the port side of the bow, clear of the lantern's post: its rope from a hand winch on the
# foredeck (WINCH, the drum's middle) over a roller on a bracket on the bow's top (ROLLER, its radius), the grapnel stowed in the roller, its
# shank over it and its tines out past the bow (anchorkit.over_roller), held in by the rope.
ANCHOR_SCALE, ANCHOR_X = 1.0, 2.4
WINCH, DRUM_R, ROLLER, ROLLER_R = (ANCHOR_X, 4.1, 22.0), 0.35, (ANCHOR_X, 5.2, 28.3), 0.4

HULL = Hull(
    STERN, BOW,
    beam=lambda z: HALF - 4.5 * ease((z - 4) / 23.5),
    bottom=lambda z: BOTTOM + 3.2 * ease((z - 6) / 21.5),
    sheer=lambda z: 4.0 + 0.8 * ease((z - 4) / 23.5),
    flat=0.82, vee=0.5, thick=0.5, stations=23)


def build_body(m):
    parts = []
    add = parts.append
    add(HULL.shell("hull", m["hull"], m["wood"]))
    add(HULL.transom("transom", STERN, m["hull"], thick=0.8))
    add(HULL.transom("bow", BOW, m["rust"], thick=0.6))
    parts.extend(HULL.boards("floor", STERN + 0.8, FOREDECK_Z, FLOOR, m["deck"]))
    parts.extend(HULL.boards("foredeck", FOREDECK_Z, BOW - 0.6, FOREDECK, m["deck"]))
    w = HULL.half(FOREDECK_Z, FLOOR) - 0.3
    add(box("bulkhead", (-w, FLOOR - 0.3, FOREDECK_Z - 0.4), (w, FOREDECK - 0.3, FOREDECK_Z + 0.05), m["post"], 0.05))
    for side in (-1, 1):
        add(HULL.rail(f"strake{side}", m["steel"], 0.32, side=side, lift=-0.1, inset=-0.15))
    # Scrap plates over the planking's holes.
    add(HULL.plate("patch_r", 1, -20.0, -11.0, -1.6, 3.0, m["rust"]))
    add(HULL.plate("patch_r2", 1, 9.0, 15.0, -0.6, 3.4, m["red"]))
    add(HULL.plate("patch_l", -1, -4.0, 6.0, -2.0, 2.0, m["paint"]))
    add(HULL.plate("patch_l2", -1, -24.0, -19.0, 0.6, 3.6, m["rust"]))
    cockpit(m, add)
    engine(m, add)
    bow(m, add)
    return parts


def cockpit(m, add):
    """The bench for two across the boat, and ahead of the driver a steel console with its wheel and a bare windshield frame; a grab bar ahead
    of the passenger."""
    w = HULL.half(BENCH_Z, SEAT_TOP) - 0.4
    bench(add, "bench", -w, w, SEAT_TOP, BENCH_Z, FLOOR, m, cushion=m["leather"])
    add(tube("backrest", [(-w, SEAT_TOP, BENCH_Z - 2.2), (-w, SEAT_TOP + 3.2, BENCH_Z - 2.9), (w, SEAT_TOP + 3.2, BENCH_Z - 2.9),
                          (w, SEAT_TOP, BENCH_Z - 2.2)], 0.18, m["steel"]))
    add(box("backpad", (-w + 0.6, SEAT_TOP + 1.2, BENCH_Z - 3.0), (w - 0.6, SEAT_TOP + 3.0, BENCH_Z - 2.6), m["leather"], 0.15))

    x0, x1 = CONSOLE_X - 3.0, CONSOLE_X + 3.0
    add(hull("console", [(x, y, z) for x in (x0, x1) for (y, z) in ((FLOOR, CONSOLE_BACK), (CONSOLE_TOP - 1.0, CONSOLE_BACK),
                                                                   (CONSOLE_TOP, CONSOLE_BACK + 1.2), (CONSOLE_TOP, CONSOLE_FRONT),
                                                                   (FLOOR, CONSOLE_FRONT))], m["paint"], 0.15))
    add(box("console_patch", (x0 - 0.1, 1.4, CONSOLE_BACK + 0.5), (x0 + 0.05, 4.6, CONSOLE_FRONT - 0.4), m["rust"], 0.03))
    for i, x in enumerate((CONSOLE_X - 1.8, CONSOLE_X + 1.8)):
        add(cylinder(f"gauge{i}", (x, CONSOLE_TOP - 0.45, CONSOLE_BACK + 0.55), 0.45, 0.2, m["dark"], axis="z", segments=12, bevel=0.03))
    hub = (CONSOLE_X, 5.0, CONSOLE_BACK - 0.9)
    add(tube("column", [(CONSOLE_X, 4.6, CONSOLE_BACK + 0.2), hub], 0.18, m["dark"]))
    add(torus("wheel", hub, 1.5, 0.15, m["dark"], axis="z"))
    for i, (dx, dy) in enumerate(((0, 1.4), (1.2, -0.7), (-1.2, -0.7))):
        add(tube(f"spoke{i}", [hub, (hub[0] + dx, hub[1] + dy, hub[2])], 0.07, m["dark"]))
    # The windshield's frame, no glass in it: two posts, a top bar and a middle one.
    top = CONSOLE_TOP + 4.2
    add(tube("screen", [(x0 + 0.3, CONSOLE_TOP, CONSOLE_FRONT - 0.3), (x0 + 0.3, top, CONSOLE_FRONT - 1.4), (x1 - 0.3, top, CONSOLE_FRONT - 1.4),
                        (x1 - 0.3, CONSOLE_TOP, CONSOLE_FRONT - 0.3)], 0.16, m["steel"]))
    add(tube("screen_mid", [(CONSOLE_X, CONSOLE_TOP, CONSOLE_FRONT - 0.3), (CONSOLE_X, top, CONSOLE_FRONT - 1.4)], 0.12, m["steel"]))
    # The passenger's grab bar, on two stays from the floor.
    add(tube("grab", [(1.2, FLOOR, CONSOLE_FRONT - 0.6), (1.2, 5.6, CONSOLE_BACK + 0.6), (6.0, 5.6, CONSOLE_BACK + 0.6),
                      (6.0, FLOOR, CONSOLE_FRONT - 0.6)], 0.16, m["steel"]))
    # A fuel can and a coil of rope by the stern.
    add(box("can", (4.2, FLOOR, -24.5), (6.6, 3.6, -21.5), m["red"], 0.2))
    add(tube("can_handle", [(4.8, 3.6, -23.0), (4.8, 4.1, -23.0), (6.0, 4.1, -23.0), (6.0, 3.6, -23.0)], 0.08, m["dark"]))
    add(tube("fuel_line", [(5.4, 3.4, -24.4), (4.0, 2.0, -26.0), (1.2, 5.2, -27.2)], 0.08, m["dark"]))
    for i in range(3):
        add(torus(f"coil{i}", (-5.2, FLOOR + 0.2 + 0.3 * i, -22.5), 1.3 - 0.1 * i, 0.16, m["rope"], axis="y", segments=14))


def engine(m, add):
    """The scrap engine clamped on the transom: its block with a flywheel on top, its leg under the water, the exhaust turned up and back to
    EXHAUST_END. All but the clamp and the steering cables' arm is the motor (motor_*), a part of its own that swings on the clamp about
    MOTOR; the screw is the fitted item, drawn turning by MadBeepMod on the gearcase's end (SCREW) and swung with it."""
    add(box("clamp", (-1.6, 2.4, STERN - 0.5), (1.6, 4.8, STERN + 1.4), m["dark"], 0.1))
    add(box("motor_block", (-1.7, 4.6, STERN - 3.6), (1.7, 8.4, STERN + 0.9), m["rust"], 0.25))
    add(box("motor_head", (-1.3, 5.2, STERN - 4.4), (1.3, 7.8, STERN - 3.5), m["steel"], 0.15))
    add(cylinder("motor_flywheel", (0, 8.75, STERN - 1.4), 1.5, 0.6, m["steel"], axis="y", segments=16, bevel=0.1))
    add(cylinder("motor_starter", (0, 9.2, STERN - 1.4), 0.5, 0.5, m["dark"], axis="y", segments=10, bevel=0.05))
    add(box("motor_tank", (-1.5, 8.4, STERN - 0.2), (1.5, 9.6, STERN + 1.0), m["red"], 0.2))
    add(box("motor_leg", (-0.45, -4.6, STERN - 2.8), (0.45, 4.6, STERN - 1.2), m["dark"], 0.12))
    add(box("motor_fin", (-1.3, -3.3, STERN - 4.0), (1.3, -3.0, STERN - 0.9), m["dark"], 0.05))
    x, y, z = SCREW
    add(cylinder("motor_gearcase", (0, y, STERN - 2.2), 0.6, 2.6, m["dark"], axis="z", segments=10, bevel=0.15))
    ex, ey, ez = EXHAUST_END
    add(tube("motor_exhaust", [(1.6, 6.6, STERN - 1.6), (ex, 6.6, STERN - 1.6), (ex, ey - 1.0, ez + 1.0), EXHAUST_END], 0.3, m["dark"]))
    add(cylinder("motor_muffler", (ex, 8.6, STERN - 1.6), 0.55, 2.2, m["rust"], axis="y", segments=10, bevel=0.1))
    # The steering cables' arm, from the clamp's swivel.
    add(tube("steer_arm", [(0, 5.4, STERN + 0.9), (0, 5.0, STERN + 2.6), (-3.0, 2.0, STERN + 3.0)], 0.1, m["dark"]))


def anchor():
    """The grapnel stowed in its roller: its hawse, its turn and its ring's place (anchorkit.over_roller)."""
    return anchorkit.over_roller(ANCHOR_X, ROLLER, ROLLER_R, 1.5, math.radians(6), ANCHOR_SCALE)


def anchor_gear(m, add):
    """The grapnel's gear: a hand winch bolted to the foredeck (a bent steel stand, the drum with its rope wound on, a ratchet and its pawl,
    the crank), a roller between two cheek plates on a strap over the bow's top, and the rope from the drum to the stowed grapnel's ring."""
    x, y, z = WINCH
    add(box("winch_foot", (x - 0.8, FOREDECK - 0.1, z - 1.0), (x + 0.8, FOREDECK + 0.15, z + 1.0), m["dark"], 0.05))
    for k, side in enumerate((-1, 1)):
        sx = x + side * 0.62
        add(hull(f"winch_stand{k}", [(sx + dx, yy, zz) for dx in (-0.07, 0.07) for yy, zz in ((FOREDECK, z - 0.9), (FOREDECK, z + 0.9),
                                                                                       (y + 0.5, z - 0.35), (y + 0.5, z + 0.35))], m["steel"], 0.02))
    add(cylinder("winch_axle", WINCH, 0.1, 1.9, m["dark"], axis="x", segments=8, bevel=0.02))
    add(cylinder("winch_drum", WINCH, DRUM_R, 1.2, m["rust"], axis="x", segments=12, bevel=0.03))
    for k, side in enumerate((-1, 1)):
        add(cylinder(f"winch_flange{k}", (x + side * 0.5, y, z), DRUM_R + 0.45, 0.06, m["dark"], axis="x", segments=14, bevel=0.0))
    anchorkit.rope_drum(add, "winch_rope", WINCH, DRUM_R, 0.92, m["rope"], rope=anchorkit.ROPE_RADIUS * ANCHOR_SCALE)
    add(cylinder("winch_ratchet", (x - 0.78, y, z), 0.42, 0.12, m["steel"], axis="x", segments=10, bevel=0.0))
    add(tube("winch_pawl", [(x - 0.8, y + 0.75, z - 0.45), (x - 0.8, y + 0.4, z - 0.05)], 0.05, m["dark"], sides=6))
    add(tube("winch_crank", [(x + 0.95, y, z), (x + 0.95, y - 0.1, z - 1.0), (x + 1.4, y - 0.1, z - 1.0)], 0.07, m["dark"], sides=6))
    add(cylinder("winch_grip", (x + 1.45, y - 0.1, z - 1.0), 0.12, 0.6, m["red"], axis="x", segments=8, bevel=0.02))
    rx, ry, rz = ROLLER
    top = HULL.sheer(BOW - 0.6) - 0.08
    # The strap bent over the bow's top and down its face, bolted through.
    add(box("roller_strap", (rx - 0.55, top - 0.05, BOW - 0.9), (rx + 0.55, top + 0.12, BOW + 0.12), m["steel"], 0.03))
    add(box("roller_strap_face", (rx - 0.55, 3.2, BOW - 0.05), (rx + 0.55, top, BOW + 0.12), m["steel"], 0.03))
    for k, side in enumerate((-1, 1)):
        add(cylinder(f"roller_bolt{k}", (rx + side * 0.32, 3.6, BOW + 0.14), 0.09, 0.1, m["dark"], axis="z", segments=6, bevel=0.0))
    for k, side in enumerate((-1, 1)):
        add(hull(f"roller_cheek{k}", [(rx + side * 0.42 + dx, yy, zz) for dx in (-0.06, 0.06) for yy, zz in ((top + 0.02, BOW - 0.8),
                 (top + 0.02, rz + 0.3), (ry - 0.5, rz + 0.45), (ry + 0.7, rz + 0.25), (ry + 0.6, BOW - 0.5))], m["steel"], 0.02))
    add(cylinder("roller", ROLLER, ROLLER_R, 0.8, m["dark"], axis="x", segments=12, bevel=0.05))
    add(cylinder("roller_pin", ROLLER, 0.1, 1.2, m["steel"], axis="x", segments=8, bevel=0.02))
    _, turn, ring = anchor()
    tied = Vector(ring) + turn @ Vector((0.0, -0.28 * ANCHOR_SCALE, 0.0))
    add(tube("anchor_rope", [(x, y + DRUM_R + 4 * anchorkit.ROPE_RADIUS, z + 0.1), tuple(tied)], anchorkit.ROPE_RADIUS * ANCHOR_SCALE,
             m["rope"]))


def bow(m, add):
    """The foredeck's fittings: the lantern on its post, a cleat, a towing ring, a rolled tarp and the grapnel's gear."""
    lx, ly, lz = LAMP
    add(tube("lamp_post", [(0, FOREDECK, lz - 2.2), (0, ly + 2.6, lz - 2.2), (0, ly + 2.9, lz - 1.4), (0, ly + 2.4, lz)], 0.16, m["steel"]))
    add(tube("lamp_hang", [(0, ly + 2.4, lz), (0, ly + 1.6, lz)], 0.05, m["dark"]))
    lantern(add, "lamp", LAMP, m, radius=0.8, height=1.8)
    add(box("cleat", (-0.25, FOREDECK, 19.0), (0.25, FOREDECK + 0.5, 21.0), m["dark"], 0.08))
    add(tube("cleat_bar", [(0, FOREDECK + 0.55, 18.4), (0, FOREDECK + 0.55, 21.6)], 0.14, m["steel"]))
    add(torus("tow", (0, 2.4, BOW + 0.25), 0.5, 0.12, m["dark"], axis="x", segments=12))
    add(cylinder("tarp_roll", (0, FOREDECK + 0.6, 16.0), 0.6, 5.8, m["canvas"], axis="x", segments=12, bevel=0.2))
    anchor_gear(m, add)


def build_seats(m):
    """The attachment's bench ahead of the console."""
    parts = []
    w = HULL.half(FRONT_BENCH_Z, SEAT_TOP) - 0.4
    bench(parts.append, "bench2", -w, w, SEAT_TOP, FRONT_BENCH_Z, FLOOR, m, cushion=m["leather"])
    parts.append(tube("backrest2", [(-w, SEAT_TOP, FRONT_BENCH_Z - 2.2), (-w, SEAT_TOP + 2.6, FRONT_BENCH_Z - 2.7),
                                    (w, SEAT_TOP + 2.6, FRONT_BENCH_Z - 2.7), (w, SEAT_TOP, FRONT_BENCH_Z - 2.2)], 0.18, m["steel"]))
    return parts


def build_cargo(m):
    """The attachment's cargo: crates on the floor ahead of the console and one on the foredeck, lashed down, a sack beside them."""
    parts = []
    add = parts.append
    crate(add, "crate_a", (-7.0, FLOOR, 5.8), (-1.2, 4.0, 12.6), m["crate"], m["dark"])
    crate(add, "crate_b", (0.2, FLOOR, 4.6), (6.4, 3.4, 10.6), m["crate"], m["steel"])
    crate(add, "crate_c", (-3.0, FOREDECK, 15.2), (3.0, 5.6, 20.4), m["crate"], m["steel"])
    add(box("sack", (1.0, FLOOR, 11.0), (6.0, 2.2, 13.4), m["canvas"], 0.6))
    add(box("bundle", (-6.4, 4.0, 6.6), (-1.8, 5.6, 12.0), m["canvas"], 0.7))
    for i, z in enumerate((7.6, 11.0)):
        add(tube(f"lash{i}", [(-7.3, FLOOR, z), (-7.2, 5.4, z), (-6.0, 5.75, z), (-2.2, 5.75, z), (-1.0, 5.4, z), (-0.9, FLOOR, z)], 0.1, m["rope"]))
    add(tube("lash_c", [(-3.3, FOREDECK, 17.8), (-3.2, 5.75, 17.8), (3.2, 5.75, 17.8), (3.3, FOREDECK, 17.8)], 0.1, m["rope"]))
    return parts


def build_armour_scrap(m):
    """The scrap plates (armourkit's scrap tier): sheets over the planking's flat sides above the water line, the driver's beside the
    bench and the passenger's ahead of it, a small one on each stern quarter, and sheets over the console's front and its passenger's
    side."""
    parts = []
    add = parts.append

    def side(name, s, za, zb, ya, yb):
        # The hull's sides are one plane each from the stern to z 4.
        outline = [(s * HULL.side(z, y), y, z) for z, y in ((za, ya), (zb, ya), (zb, yb), (za, yb))]
        ak.panel(add, m, "scrap", name, outline, "+x" if s > 0 else "-x")

    side("side_l", -1, -19.0, -6.0, -0.4, 3.3)
    side("side_r", 1, -9.0, 3.6, -0.6, 3.2)
    side("quarter_l", -1, -26.6, -21.8, 0.4, 3.3)
    side("quarter_r", 1, -26.8, -20.6, -0.2, 2.8)
    ak.panel(add, m, "scrap", "console_front", ak.rect("z", CONSOLE_FRONT, (CONSOLE_X - 2.8, 0.3), (CONSOLE_X + 2.8, CONSOLE_TOP - 0.6)), "+z")
    ak.panel(add, m, "scrap", "console_side", ak.rect("x", CONSOLE_X + 3.0, (0.3, CONSOLE_BACK + 0.3), (CONSOLE_TOP - 1.4, CONSOLE_FRONT - 0.3)),
             "+x")
    return parts


def grime(p):
    """The dirt on the boat (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.7 + 0.3 * max(0.0, min(1.0, (p[1] - WATER + 0.5) / 3))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepGoby"
    m = materials()
    m.update(ak.materials())
    used, objects = [], {}
    extras = ("seats", "cargo", "armour_scrap")
    body = build_body(m)
    motor = join("motor", taken(body, "motor_"))
    bake_vertex_ao(motor)
    used += export_part(motor, prefix, os.path.join(OUT_DIR, "madbeep_goby_motor.mesh"), MOTOR, grime)
    for name, parts in (("body", body), ("seats", build_seats(m)), ("cargo", build_cargo(m)), ("armour_scrap", build_armour_scrap(m))):
        ob = objects[name] = join(name, parts)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_goby_{name}.mesh"), grime)
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_goby.material"), prefix, used, OUT_DIR)
    hawse, turn, ring = anchor()
    anchorkit.report("Goby", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)

    if PICTURE:
        picture([objects["body"], motor], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        for name in extras:
            objects[name].hide_render = True
        render(cam, PREVIEW, views(1.5))
        for name in ("seats", "cargo"):
            objects[name].hide_render = False
            render(cam, PREVIEW, [(f"-{name}", (22, 30, 30))])
            objects[name].hide_render = True
        objects["armour_scrap"].hide_render = False
        render(cam, PREVIEW.replace(".png", "-scrap.png"), views(1.5))
        objects["armour_scrap"].hide_render = True
        _, turn, ring = anchor()
        grapnel = anchorkit.show_stowed("grapnel", anchorkit.materials(), turn, ring, ANCHOR_SCALE)
        render(cam, PREVIEW, [("-anchor", (16, 12, 40)), ("-anchor-deck", (-6, 14, 14))], target=(2, 4, 25))
        grapnel.hide_render = True
        screw = fitted_screw("stock", SCREW, SCREW_RADIUS)
        render_helm(cam, PREVIEW, [(motor, motor.matrix_world.copy(), MOTOR, None), (screw, screw.matrix_world.copy(), MOTOR, SCREW)],
                    (14, -12, -52), (0, 0, -29))


main()
