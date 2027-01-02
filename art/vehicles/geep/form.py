"""What the Geep's files share (build.py): its measures, the smith's hand (Smith, over the Puma's Yard), and what lies under its plates: two channel rails
with the springs under them, the exhaust, the floor of boards between irons with the footwell before it, the engine's house.
"""
import math

import bpy

from common import formkit as fk
from kits.yardkit import cham, Yard
from vehicles.mule import parts as mp
from mathutils import Vector as V

WHEEL_RADIUS, WHEEL_WIDTH = 3.0, 2.0
WHEEL_X, WHEEL_Z = 6.3, 7.6
# The tub: its plates' outer face, the floor's top, the rim's height, its back and the bulkhead's front; the back of the face (the bonnet's front).
SIDE_X, FLOOR_Y, RIM_Y, BACK_Z, COWL_Z, NOSE_Z = 6.2, -2.0, 2.9, -10.4, 4.4, 9.9
# The exhaust's tip under the back, pointing back, out and up a little (0.3, 0.4, -1.7); a headlamp's glass: both the code's.
EXHAUST_END = (4.8, -3.0, BACK_Z - 0.8)
LAMP = (3.65, 2.5, 10.5)
# A rear wheel's arch round its hub at full bump, a frame rail's middle, the box for the driver's toes before the bulkhead (half its width, its top, its front).
ARCH, RAIL_X = 3.8, 3.0
TOE_X, TOE_Y, TOE_Z = 2.75, 0.3, 5.25
# The top of the boxes over the rear wheels.
WELL_TOP = 1.4


def out(side):
    """What a plate on that side of the car faces."""
    return "+x" if side > 0 else "-x"


def span(side, a, b):
    """The two x of a part that reaches from a to b outward on that side, the smaller first."""
    return tuple(sorted((side * a, side * b)))


def lit(mat, light):
    """mat in so much light (1: its own), for a part that differs from it in nothing else: it goes into mat's own piece of the mesh (each piece is drawn by
    itself)."""
    made = mat.copy()
    made["of"], made["light"] = mat.name, light
    return made


def settled(ob):
    """ob with each material that is another one in more or less light turned into that one, the light in its faces' shade."""
    me = ob.data
    light = {i: mat["light"] for i, mat in enumerate(me.materials) if "of" in mat}
    if light:
        shade = me.attributes.get("shade_delta") or me.attributes.new("shade_delta", "FLOAT", "FACE")
        for p in me.polygons:
            shade.data[p.index].value = (1 + shade.data[p.index].value) * light.get(p.material_index, 1.0) - 1
        for i in light:
            me.materials[i] = bpy.data.materials[me.materials[i]["of"]]
    return ob


class Smith(Yard):
    """The Puma's Yard, with a say in where in its texture a plate lies (shift=(u, v)), edges that shine less where paint is rubbed off them, and ropes."""

    def __init__(self, add, seed=1, start=0):
        super().__init__(lambda ob: add(settled(ob)), seed, start)

    def tone(self, ob, facets=None, worn=0.0, shade=(0.82, 1.0), shift=True):
        super().tone(ob, facets, worn, shade, bool(shift))
        if isinstance(shift, tuple):
            for face in ob.data.attributes["uv_shift"].data:
                face.vector = shift
        return ob

    def rub(self, ob, bevel=0.15, worn=None, edge=None, **k):
        return super().rub(ob, bevel, worn=(0.12 if edge else 0.5) if worn is None else worn, edge=edge, **k)

    def scraped(self, mat, low, v=0.94):
        """The shift that lays a scraped paint's texture (whole above its middle, worn off below) so that an upright plate is worn toward its foot, which is at
        the height low."""
        return self.rng.random(), v + low / mat["tile"]

    def rope(self, name, points, r, mat, bend=None, sides=5, steps=2):
        self.add(mp.shaded(mp.rope(name, points, r, mat, bend, sides, steps), 0.8, 1.0))

    def wound(self, name, centre, axis, across, half, turns, r, mat, corners=6, sides=4, pitch=None):
        """Turns of cord drawn tight round a pipe (half its thickness along across and square to it), both ends out of sight in it."""
        centre, axis, across = V(centre), V(axis).normalized(), V(across).normalized()
        third, pitch, out = axis.cross(across), pitch or 1.9 * r, 1 / math.cos(math.pi / corners)

        def at(i, k=1.0):
            a = math.tau * (i + 0.5) / corners
            return tuple(centre + axis * (i / corners - turns / 2) * pitch + (across * math.cos(a) * (half[0] + r) + third * math.sin(a) * (half[1] + r)) * out * k)

        last = turns * corners
        self.rope(name, [at(-0.6, 0.55)] + [at(i) for i in range(last + 1)] + [at(last + 0.6, 0.55)], r, mat, bend=0, sides=sides, steps=1)


# --- under the floor ------------------------------------------------------------------------------------------------------------------------

def under(y, m):
    """The frame: two rails of channel iron and what ties them, under each rail a bundle of leaves at either axle, the axles' gear cases with the shaft
    between them (the game draws the half shafts from their middles to the hubs), and the exhaust on the left: out of the engine's side over the rail,
    through a can with a guard on the side where one climbs in, out under the back."""
    dark, iron, steel, burnt = m["dark"], m["iron"], m["steel"], m["burnt"]
    for s in (-1, 1):
        x = s * RAIL_X
        channel = [(-s * o, h) for o, h in ((-0.4, -0.5), (0.4, -0.5), (0.4, -0.3), (-0.2, -0.3), (-0.2, 0.3), (0.4, 0.3), (0.4, 0.5), (-0.4, 0.5))]
        y.beam(f"rail{s}", [(x, -3.1, BACK_Z - 0.35), (x, -3.1, NOSE_Z + 0.5)], channel, dark, 0.05)
        for z in (WHEEL_Z, -WHEEL_Z):
            for i, half in enumerate((2.4, 1.75, 1.05)):
                h, ends = -3.67 - 0.145 * i, [(half, 0.14 * (half - 1.05) / 1.35)] if half > 1.05 else []
                line = ends + [(1.05, 0.0), (-1.05, 0.0)] + [(-d, up) for d, up in ends]
                y.flat(f"leaf{s}{z}{i}", [(x, h + up, z + d) for d, up in line], (1, 0, 0), iron, w=0.62 - 0.04 * i, t=0.14, bevel=0)
            for d in (-2.3, 2.3):
                y.block(f"spring_eye{s}{z}{d}", (x - 0.38, -3.78, z + d - 0.2), (x + 0.38, -3.53, z + d + 0.2), dark, 0)
            y.flat(f"spring_clamp{s}{z}", [(x - 0.4, -4.04, z), (x - 0.4, -3.3, z), (x + 0.4, -3.3, z), (x + 0.4, -4.04, z)], (0, 0, 1), steel, w=0.7, t=0.12,
                   bevel=0)
    for z in (WHEEL_Z, -WHEEL_Z):
        y.turned(f"diff{z}", (0, -3.0, z - 1.15), (0, 0, 1), [(0, 0.4), (0.2, 0.7), (0.65, 1.0), (1.55, 1.0), (2.05, 0.75), (2.3, 0.4)], dark, 10)
    for i, (z, top) in enumerate(((10.0, -2.62), (WHEEL_Z, -1.95), (-1.6, -2.62), (BACK_Z + 0.2, -2.62))):
        y.block(f"tie{i}", (-RAIL_X + 0.35, top - 0.36, z - 0.35), (RAIL_X - 0.35, top, z + 0.35), dark, 0.07)
    y.wedge("gear_case", [(sx * x, h, z) for sx in (-1, 1) for x, h, z in ((0.7, -3.6, 0.2), (0.7, -2.7, 0.2), (1.0, -3.75, 2.2), (1.0, -2.7, 2.2), (1.0, -3.6, 4.9),
            (1.0, -2.1, 4.9))], dark, 0.15)
    for name, za, zb in (("front", 4.8, WHEEL_Z - 1.0), ("rear", 0.3, -WHEEL_Z + 1.0)):
        y.pipe(f"shaft_{name}", [(0, -3.2, za), (0, -3.0, zb)], 0.24, iron, sides=7)
    y.pipe("exhaust", [(2.9, -1.75, 6.1), (3.72, -1.9, 5.1), (4.25, -3.2, 4.5), (4.45, -3.5, 3.2), (4.45, -3.5, -3.6), (4.5, -3.4, BACK_Z + 0.9), EXHAUST_END], 0.3,
           burnt, bend=0.7, sides=8, steps=2)
    along = [b - a for a, b in zip((4.5, -3.4, BACK_Z + 0.9), EXHAUST_END)]
    y.turned("exhaust_mouth", tuple(c - 0.02 * d for c, d in zip(EXHAUST_END, along)), tuple(along), [(0, 0.22), (0.1, 0.22)], m["pit"], 8)
    y.turned("muffler", (4.42, -3.5, -3.1), (0, 0, 1), [(0, 0.34), (0.08, 0.74), (0.2, 0.8), (3.6, 0.8), (3.72, 0.74), (3.8, 0.34)], burnt, 12)
    for z in (-4.5, BACK_Z + 1.2):
        y.flat(f"pipe_hanger{z}", [(4.0, -2.55, z), (4.0, -3.55, z), (4.47, -3.84, z), (4.94, -3.55, z), (4.94, -2.55, z)], (0, 0, 1), dark, w=0.35, t=0.12, bevel=0)
    y.wall("guard", "+x", 5.42, cham(-3.3, -4.2, 0.9, -3.0, (0.35, 0.35, 0.1, 0.1)), 0.18, m["plate"], 0.05, warp=0.03, cuts=1.4)
    for z in (-2.7, 0.3):
        y.flat(f"guard_iron{z}", [(5.36, -3.7, z), (5.36, -2.5, z)], (0, 0, 1), dark, w=0.5, t=0.14, bevel=0)


def floor(y, m):
    """The floor: a board and a half either side of the seat on irons from side to side, before them a plate with ribs for the heels that runs on into the box
    for the toes, plain iron under the seat and the load."""
    dark, half = m["dark"], SIDE_X - 0.38
    for i, z in enumerate((-3.2, -0.4, 2.6)):
        y.block(f"bearer{i}", (0.06 - half, -2.68, z - 0.28), (half - 0.06, -2.36, z + 0.28), dark, 0)
    for s in (-1, 1):
        for i, (x, w, end) in enumerate(((3.12, 1.58, -6.55), (4.84, 1.7, -3.55))):
            y.plank(f"board{s}{i}", (s * x, FLOOR_Y - 0.19 - 0.02 * i, end), (s * x, FLOOR_Y - 0.19 - 0.02 * i, 1.45 + 0.05 * i), (1, 0, 0), w, 0.36, m["timber"],
                    0.07, shade=(0.72, 1.0))
    # Under the boards, but not in the wheels' boxes.
    y.wall("floor_under", "+y", -2.46, [(-4.02, BACK_Z + 0.1), (4.02, BACK_Z + 0.1), (4.02, -3.6), (half, -3.6), (half, COWL_Z - 0.3), (-half, COWL_Z - 0.3),
           (-half, -3.6), (-4.02, -3.6)], 0.14, dark, 0)
    y.block("floor_seat", (-2.28, -2.34, -6.6), (2.28, FLOOR_Y - 0.06, 1.5), dark, 0)
    y.wall("heel_plate", "+y", FLOOR_Y - 0.26, [(-half, 1.56), (half, 1.56), (half, 3.3), (half - 0.75, COWL_Z - 0.3), (TOE_X, COWL_Z - 0.3), (TOE_X, TOE_Z),
           (-TOE_X, TOE_Z), (-TOE_X, COWL_Z - 0.3), (-half + 0.75, COWL_Z - 0.3), (-half, 3.3)],
           0.2, m["plate"], 0.04, shade=(1.35, 1.35))
    for i, z in enumerate((1.95, 2.55, 3.15, 3.75)):
        y.beam(f"heel_rib{i}", [(-2.6 + 0.1 * (i % 2), FLOOR_Y - 0.02, z), (2.6, FLOOR_Y - 0.02, z)], (0.24, 0.16), m["steel"], 0.04, worn=0.6)
    y.bolts("heel_bolts", [(s * x, FLOOR_Y - 0.06, 1.85) for s in (-1, 1) for x in (3.4, 5.3)], (0, 1, 0), dark, 0.17, 0.09)
    # The box for the toes.
    y.wall("toe_top", "+y", TOE_Y - 0.14, cham(-TOE_X - 0.14, COWL_Z - 0.25, TOE_X + 0.14, TOE_Z + 0.14, 0), 0.14, dark, 0)
    y.wall("toe_front", "+z", TOE_Z, cham(-TOE_X - 0.14, FLOOR_Y - 0.5, TOE_X + 0.14, TOE_Y - 0.14, 0), 0.14, dark, 0)
    for s in (-1, 1):
        y.wall(f"toe_side{s}", out(s), s * (TOE_X + 0.04), cham(COWL_Z - 0.1, FLOOR_Y - 0.45, TOE_Z, TOE_Y - 0.14, 0), 0.14, dark, 0)


def bay(y, m):
    """The engine's house: a dark mass between the rails, and over it either side a plate the fender is bolted to. Below and behind the plates there is room for
    the widest tyre at full lock."""
    y.block("engine", (-3.15, -2.5, TOE_Z + 0.2), (3.15, 2.4, NOSE_Z - 0.5), m["pit"], 0)
    for s in (-1, 1):
        y.wall(f"house{s}", out(s), s * 3.86, cham(COWL_Z + 0.02, -0.15, NOSE_Z - 0.1, 2.9, (0, 0.4, 0, 0)), 0.24, m["plate"], 0.07, warp=0.04, cuts=1.8)
        y.iron(f"house_foot{s}", [(s * 4.16, -0.3, COWL_Z + 0.05), (s * 4.16, -0.3, NOSE_Z - 0.3)], (-s, 0, 0), (0, 1, 0), m["iron"], w=0.5, t=0.14)
        y.bolts(f"house_bolts{s}", [(s * 4.16, 0.0, z) for z in (5.1, 7.0, 9.0)], (s, 0, 0), m["steel"], 0.16, 0.11)
        # Irons down to the rail carry it.
        for z in (5.6, 8.9):
            y.flat(f"house_leg{s}{z}", [(s * 3.72, 0.1, z), (s * 3.5, -0.9, z), (s * 3.28, -2.7, z)], (0, 0, 1), m["iron"], w=0.6, t=0.16, bevel=0)


def arched(r, a0, a1, steps):
    """Points (z, y) round a rear wheel's hub at full bump from a0 to a1 degrees (0 ahead, 90 up)."""
    return [(-WHEEL_Z + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)), -3.0 + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def wells(y, mat):
    """The boxes over the rear wheels inside the tub, open below: a plate bent up before each wheel and back over it, another on its inner side; the hoop and
    the load's chests stand on them."""
    line = [(-3.55, FLOOR_Y - 0.45), *arched(ARCH + 0.3, 12, 54, 3), (-6.4, 1.0), (-6.85, WELL_TOP), (BACK_Z + 0.1, WELL_TOP)]
    for s in (-1, 1):
        y.rub(fk.grid(f"well{s}", [[(x, h, z) for x in span(s, 3.86, SIDE_X - 0.38)] for z, h in line], mat, 0.2, outward=(s * 4.9, -3, -8.5)), 0.06, angle=50)
        y.wall(f"well_side{s}", out(-s), s * 4.16, [(-3.61, FLOOR_Y - 0.55)] + [(z - 0.06, h - 0.06) for z, h in line[1:-1]] + [(BACK_Z + 0.1, WELL_TOP - 0.06),
               (BACK_Z + 0.1, FLOOR_Y - 0.55)], 0.2, mat, 0.04)
