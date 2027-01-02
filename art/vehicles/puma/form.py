"""The Puma's measures, shared by its body (skin.py), its bed's kits (kits.py) and its armour (armour.py), and what lies under its
plates: the frame with the tank and the exhausts, the houses of the wheels, the engine's bay, the cab's floor and inside, the suspensions. Geometry as
drawn, before it is moved SHIFT forward (build.py).
"""
import math

from kits.yardkit import cham
from common import formkit as fk
from common.blendkit import steering_wheel

WHEEL_RADIUS, WHEEL_WIDTH = 3.6, 2.6
# The front wheels stand inside the wings, the rear ones wider, out past the bed's sides under their guards.
FRONT_X, REAR_X, FRONT_Z, REAR_Z = 7.8, 8.7, 12.0, -16.0
HUB_Y, ARCH = -3.0, WHEEL_RADIUS + 0.9
# The body's side, the sill's bottom, the beltline (the bonnet's and the bed rails' height), the cowl (the windshield's foot) and the nose.
SIDE_X, SILL_Y, BELT_Y, COWL_Z, NOSE_Z = 9.2, -3.2, 3.6, 7.0, 19.0
# How far the drawn model moves forward to centre its length (the ram beam at NOSE_Z + 1.3, the hitch at BED_BACK - 2.2) on the origin.
SHIFT = 3.25
# The cab: its back wall, the roof's height and its front edge, the floor's top.
CAB_BACK, ROOF_Y, ROOF_FRONT, FLOOR_Y = -4.2, 9.2, 0.6, -2.4
# The bed: its floor's top, its front (behind the cab) and back (the tailgate's inside), its sides' top, the inner side and the top of the boxes
# over its wheels.
BED_FLOOR, BED_FRONT, BED_BACK, BED_TOP, WELL_X, WELL_TOP = -0.4, -4.8, -24.6, 4.0, 5.6, 1.85
# The front seats: their middles across (the driver at -x), the cushions' middle along z, half their width and their tops.
SEATS, SEAT_Z, SEAT_HALF, SEAT_TOP = (-3.8, 3.8), -0.4, 2.5, -1.7
# The footwells before them, for the poses' feet are lower than the floor: from which x to which out on either side, along z, and their bottom.
FEET_X, FEET_Z, FEET_Y = (1.42, 6.2), (3.3, 7.5), -3.63
# The headlamps' glass (+-x, y, z): the code's lights stand just ahead of it.
LAMP = (6.9, 0.9, NOSE_Z + 0.55)
# The exhaust tips under the back (+-x, y, z), pointing back: the code's exhaust outlets.
EXHAUST_END = (5.4, -3.6, BED_BACK - 1.6)
# The frame's rails, and the inner side of the front wheels' houses: a wheel at full lock comes in as far as the rail.
RAIL_X, HOUSE_X = 4.2, 4.65
# Where the axles' springs hang on the frame: along the car (over the front axle, behind the rear one) and the underside of the beam that holds them.
SPRINGS = {"front": (FRONT_Z, -0.95), "rear": (REAR_Z - 1.9, -1.55)}
# Where the axles' stays are bolted to a cross member of the frame (+-x, y, z).
TIES = {"front": (1.8, -3.35, 8.1), "rear": (2.1, -3.3, -11.0)}


def drop(z):
    """How much lower than the belt line the bonnet and the wings are at z: a hair toward the nose."""
    return 0.4 * max(0.0, min(1.0, (z - COWL_Z) / (NOSE_Z - COWL_Z)))


def out(side):
    """The way a plate on that side faces, for Yard.wall."""
    return "+x" if side > 0 else "-x"


def span(side, a, b):
    """The two x of what reaches from a to b out on that side, the lower one first."""
    return min(side * a, side * b), max(side * a, side * b)


def arched(z0, z1, top, arch_z, r=ARCH, steps=12, cut=0.0):
    """A side plate's outline [(z, y)] from z0 at its back to z1 at its front, top(z) high, its lower edge cut by an arch of r round the wheel at
    arch_z in that many straight cuts; cut takes its lower front corner off."""
    ring = [(arch_z - r * math.cos(math.pi * i / steps), max(SILL_Y, HUB_Y + r * math.sin(math.pi * i / steps)) if 0 < i < steps else SILL_Y) for i in range(steps + 1)]
    return [(z0, SILL_Y), *ring, *([(z1 - cut, SILL_Y), (z1, SILL_Y + cut)] if cut else [(z1, SILL_Y)]), (z1, top(z1)), (z0, top(z0))]


def under(y, m):
    """The frame: two rails in three lengths, lifted over the axles by a hoop lapped onto them, the cross members (one arched over the shaft), a beam
    between the hoops for each axle's spring; the gear case, the tank between the rails, and the exhausts, one pipe a bank, each under the footwells,
    through a can under the cab, over the axle and out under the back."""
    low, dark = -3.25, m["dark"]
    for side in (-1, 1):
        x = side * RAIL_X
        for i, (za, zb) in enumerate(((BED_BACK - 0.6, -20.6), (-11.6, 8.4), (15.7, NOSE_Z - 0.4))):
            y.beam(f"frame{side}{i}", [(x, low, za), (x, low, zb)], (1.0, 1.3, 0.15), dark, 0.1)
        for name, h, zs in (("front", -0.85, (7.0, 8.2, 9.4, 14.6, 15.6, 16.9)), ("rear", -1.5, (-22.0, -20.7, -19.6, -13.2, -11.6, -10.2))):
            y.beam(f"hoop_{name}{side}", [(x, h if i in (2, 3) else low + 0.93, z) for i, z in enumerate(zs)], (1.1, 0.6, 0.2), dark, 0.07)
            y.bolts(f"hoop_{name}_bolts{side}", [(x, low + 1.23, z) for z in (zs[0] + 0.6, zs[-1] - 0.65)], (0, 1, 0), dark, 0.3, 0.2)
    for i, z in enumerate((17.4, TIES["front"][2], 2.2, -22.4)):
        y.block(f"cross{i}", (-RAIL_X, -3.7, z - 0.38), (RAIL_X, -2.9, z + 0.38), dark, 0.08)
    z = TIES["rear"][2]
    y.beam("cross_shaft", [(x, h, z) for x, h in ((-3.8, -3.3), (-1.6, -3.3), (-0.95, -2.4), (0.95, -2.4), (1.6, -3.3), (3.8, -3.3))], (0.8, 0.5, 0.2), dark, 0.07)
    for name, (z, clamp) in SPRINGS.items():
        y.block(f"spring_beam_{name}", (-RAIL_X, clamp, z - 0.6), (RAIL_X, clamp + 0.25, z + 0.6), dark, 0.07)
    y.wedge("gear_case", [(sx * x, h, z) for sx in (-1, 1) for x, h, z in ((1.0, -4.2, 1.6), (1.0, -3.0, 1.6), (1.2, -4.3, 5.2), (1.2, -3.0, 5.2), (1.25, -4.0, 8.6), (1.25, -1.0, 8.6))], dark, 0.2)
    y.block("tank", (-3.4, -2.75, -10.2), (3.4, -1.2, -4.9), m["burnt"], 0.25)
    for z in (-8.9, -6.2):
        y.flat(f"tank_strap{z}", [(-3.48, -1.2, z), (-3.48, -2.83, z), (3.48, -2.83, z), (3.48, -1.2, z)], (0, 0, 1), dark, w=0.6, t=0.14)
    ex, ey, ez = EXHAUST_END
    for side in (-1, 1):
        x = side * ex
        y.pipe(f"pipe{side}", [(side * 3.0, -0.5, 9.1), (side * 3.0, -4.2, 8.9), (x, -4.2, 7.9), (x, -4.2, 2.8), (x, -3.7, 1.2), (x, -3.7, -10.2), (side * 5.2, -1.65, -12.6), (side * 5.2, -1.65, -19.4), (x, ey, -22.2), (x, ey, ez)],
               0.36, m["burnt"], bend=0.8, sides=8, steps=2)
        y.turned(f"pipe_mouth{side}", (x, ey, ez + 0.12), (0, 0, -1), [(0, 0.27), (0.17, 0.27)], m["pit"], 8)
        y.turned(f"can{side}", (x, -3.7, -9.4), (0, 0, 1), [(0, 0.36), (0.1, 0.85), (4.6, 0.85), (4.7, 0.36)], m["burnt"], 10)
        y.block(f"pipe_hook{side}", (x - 0.2, -3.4, -23.4), (x + 0.2, -1.1, -22.9), dark, 0.05)


def bay(y, m):
    """Under the bonnet: a dark box round the engine between the houses of the front wheels, which are deep enough for the widest tyre at full lock, up to
    a plate under the bonnet."""
    y.block("bay", (-4.4, -0.55, COWL_Z), (4.4, BELT_Y - 0.75, NOSE_Z - 0.9), m["pit"], 0)
    for side in (-1, 1):
        x0, x1 = span(side, HOUSE_X, SIDE_X - 0.5)
        y.wall(f"liner{side}", out(side), side * (HOUSE_X - 0.25), cham(COWL_Z, -1.9, FRONT_Z + 5.4, 2.6, 0), 0.25, m["dark"], 0.06)
        y.block(f"liner_top{side}", (x0, 2.35, COWL_Z), (x1, 2.6, FRONT_Z + 5.4), m["dark"], 0.05)
        y.block(f"liner_front{side}", (x0, -2.7, FRONT_Z + 5.15), (x1, 2.35, FRONT_Z + 5.4), m["dark"], 0.05)


def wells(y, mat):
    """The boxes over the rear wheels inside the bed, open below: a plate bent up over each wheel and down again, another on its inner side."""
    line = [(BED_FLOOR - 0.2, REAR_Z - 4.7), (0.7, REAR_Z - 4.7), (WELL_TOP, REAR_Z - 3.4), (WELL_TOP, REAR_Z + 3.4), (0.7, REAR_Z + 4.7), (BED_FLOOR - 0.2, REAR_Z + 4.7)]
    for side in (-1, 1):
        ends = (side * WELL_X, side * (SIDE_X - 0.35))
        y.rub(fk.grid(f"well{side}", [[(x, h, z) for x in ends] for h, z in line], mat, 0.3, outward=(side * 7.2, HUB_Y, REAR_Z)), 0.1)
        y.wall(f"well_side{side}", out(-side), side * (WELL_X + 0.34), [(REAR_Z + z, h) for z, h in ((-4.55, -1.0), (4.55, -1.0), (4.55, 0.64), (3.33, 1.7), (-3.33, 1.7), (-4.55, 0.64))], 0.3, mat, 0.08)


def seat(y, m, name, x, z, floor, top):
    """A seat whose cushion's middle is at (x, z), its top at y top: a hide over a board on two bearers, a leaning back between two irons under a hide."""
    if top - 1.0 > floor + 0.3:
        for side in (-1, 1):
            y.block(f"{name}_bearer{side}", (x + side * 1.7 - 0.3, floor, z - 2.0), (x + side * 1.7 + 0.3, top - 1.0, z + 1.9), m["dark"], 0.08)
    y.block(f"{name}_board", (x - SEAT_HALF, max(floor, top - 1.05), z - 2.3), (x + SEAT_HALF, top - 0.65, z + 2.35), m["timber"], 0.08)
    y.block(f"{name}_cushion", (x - SEAT_HALF + 0.12, top - 0.75, z - 2.25), (x + SEAT_HALF - 0.12, top, z + 2.25), m["hide"], 0.3, worn=0.0)
    lean = (0, 6.2, -1.0)
    for side in (-1, 1):
        y.beam(f"{name}_iron{side}", [(x + side * (SEAT_HALF - 0.35), top - 0.8, z - 2.45), (x + side * (SEAT_HALF - 0.35), top + 5.9, z - 3.55)], (0.5, 0.35), m["dark"], 0.06, up=(0, 0, 1))
    y.slab(f"{name}_back", (x, top + 0.3, z - 2.5), (1, 0, 0), lean, cham(-SEAT_HALF, 0, SEAT_HALF, 5.7, (0.2, 0.2, 0.6, 0.6)), 0.55, m["hide"], 0.22, warp=0.05, worn=0.0)


def floor(y, m):
    """The cab's floor, and in it a footwell before either seat: a plate bent down to where the feet are and up again before the toes, a plate at either
    side of it; the frame's rail runs through between the feet."""
    dark, (a, b), (z0, z1), low = m["dark"], FEET_X, FEET_Z, FEET_Y - 0.14
    y.block("floor", (-SIDE_X + 0.5, -2.95, CAB_BACK), (SIDE_X - 0.5, FLOOR_Y, z0), dark, 0.06)
    y.block("floor_middle", (0.05 - a, -2.95, z0), (a - 0.05, FLOOR_Y, COWL_Z), dark, 0.06)
    line = [(z0 - 0.06, -2.5), (z0 + 0.6, low), (z1 + 0.14, low), (z1 + 0.14, -2.8), (COWL_Z - 0.1, -2.3)]
    for side in (-1, 1):
        x0, x1 = span(side, b + 0.05, SIDE_X - 0.5)
        y.block(f"floor_side{side}", (x0, -2.95, z0), (x1, FLOOR_Y, COWL_Z), dark, 0.06)
        y.rub(fk.grid(f"footwell{side}", [[(x, h, z) for x in span(side, a, b)] for z, h in line], dark, 0.14, outward=(side * 3.8, -2.7, 5.4)), 0.04)
        for x, way in ((a - 0.1, 1), (b + 0.1, -1)):
            y.wall(f"footwell_side{side}{x}", out(side * way), side * x, line, 0.1, dark, 0)


def inside(y, m):
    """The cab's inside over its floor: the firewall, a dash of one bent plate with two gauges and the wheel before the driver, the gear lever, the two
    seats, and three pedals over the driver's toes on arms from under the dash."""
    y.block("firewall", (-SIDE_X + 0.5, FLOOR_Y, COWL_Z - 0.4), (SIDE_X - 0.5, BELT_Y - 0.5, COWL_Z), m["dark"], 0.05)
    z = COWL_Z - 2.2
    y.wedge("dash", [(x, h, zz) for x in (-SIDE_X + 0.5, SIDE_X - 0.5) for h, zz in ((1.5, z + 0.35), (3.1, z), (3.5, z + 0.5), (3.5, COWL_Z - 0.4), (1.5, COWL_Z - 0.4))], m["dash"], 0.14)
    dx = SEATS[0]
    for i, x in enumerate((dx - 0.8, dx + 0.8)):
        y.turned(f"gauge{i}", (x, 2.45, z + 0.25), (0, -0.2, -1), [(0, 0.62), (0.28, 0.58), (0.3, 0.46)], m["steel"], 12)
        y.turned(f"gauge_face{i}", (x, 2.4, z - 0.05), (0, -0.2, -1), [(0, 0.46), (0.03, 0.46)], m["glass"], 12)
    # The wheel where the driving pose holds it, by the driver's seat point in the code.
    steering_wheel(y.add, (dx, -6.2, 1.35 - SHIFT), 1.7, 0.18, m["dark"], m["dark"], COWL_Z - 2.0)
    y.pipe("gear_lever", [(0, FLOOR_Y, 1.4), (0, 0.6, 1.1), (0, 1.5, 0.7)], 0.15, m["steel"], sides=6)
    y.block("gear_knob", (-0.32, 1.35, 0.4), (0.32, 2.0, 1.0), m["hide"], 0.14, worn=0.0)
    pedals = (dx - 1.95, dx - 1.05, dx + 1.6)
    for i, x in enumerate(pedals):
        y.slab(f"pedal{i}", (x, FLOOR_Y - 0.15, 5.95), (1, 0, 0), (0, 0.8, 0.5), cham(-0.4, 0, 0.4, 1.0, 0.1), 0.18, m["steel"], 0.05)
    for i, x in enumerate(SEATS):
        seat(y, m, f"front{i}", x, SEAT_Z, FLOOR_Y, SEAT_TOP)
    for i, x in enumerate(pedals):
        y.pipe(f"pedal_arm{i}", [(x, FLOOR_Y + 0.35, 6.42), (x, 0.4, 6.35), (x, 1.7, 5.9)], 0.13, m["dark"], bend=0.4, sides=5, steps=1)


def axles(y, m, lift=0.0):
    """The suspension where its wheels rest, lift lower than on the stock one: at each axle a differential in a tube and a bundle of leaves across the
    car, its middle clamped under the frame, its ends on the tube (the game draws the rods to the wheels), a shaft to each from the gear case, a stay
    from either end to the frame's next cross member, a damper by each wheel. A lifted one has a leaf more and a coil round each damper."""
    dark, steel, hub = m["dark"], m["iron"], HUB_Y - lift
    count, thick = 5 if lift else 4, 0.17
    for name, z, reach, way in (("front", FRONT_Z, 5.7, 1), ("rear", REAR_Z, 6.7, -1)):
        y.turned(f"{name}_diff", (0, hub, z - 1.2), (0, 0, 1), [(0, 0.45), (0.2, 0.75), (0.7, 1.1), (1.6, 1.1), (2.1, 0.8), (2.4, 0.45)], dark, 12)
        tube = [(0, 0.8), (0.55, 0.8), (0.65, 0.42), (reach - 1.2, 0.5), (reach - 0.8, 0.95)]
        y.turned(f"{name}_tube", (-reach, hub, z), (1, 0, 0), tube + [(2 * reach - t, r) for t, r in tube[::-1]], dark, 10)
        # The leaves, the longest under the others, all bent alike.
        zs, clamp = SPRINGS[name]
        half, foot, crown = reach - 0.85, hub + (0.62 if zs == z else 0.2), clamp - thick * count
        for i in range(count):
            h = half * (1 - 0.8 * i / count)
            y.flat(f"{name}_leaf{i}", [(h * t, crown - (crown - foot) * t * t * (h / half) ** 2 + thick * (i + 0.5), zs) for t in (-1, -0.72, -0.4, 0, 0.4, 0.72, 1)], (0, 0, 1), steel, w=0.95 - 0.04 * i, t=thick, bevel=0)
        y.block(f"{name}_clamp", (-0.8, crown - 0.16, zs - 0.6), (0.8, crown, zs + 0.6), dark, 0.05)
        for x in (-0.58, 0.58):
            y.flat(f"{name}_clamp_iron{x}", [(x, clamp + 0.3, zs - 0.7), (x, crown - 0.24, zs - 0.7), (x, crown - 0.24, zs + 0.7), (x, clamp + 0.3, zs + 0.7)], (1, 0, 0), steel, w=0.26, t=0.18)
        for side in (-1, 1):
            z0, z1 = min(zs - 0.5, z), max(zs + 0.5, z)
            y.block(f"{name}_foot{side}", (side * half - 0.38, foot - 0.45, z0), (side * half + 0.38, foot + 0.02, z1), dark, 0.07)
            tx, ty, tz = TIES[name]
            y.pipe(f"{name}_stay{side}", [(side * (reach - 1.5), hub - 0.2, z - way * 0.2), (side * tx, ty, tz + way * 0.5)], 0.24, steel, sides=6)
            y.block(f"{name}_tie{side}", (side * tx - 0.36, ty - 0.33, tz + way * 0.6 - 0.3), (side * tx + 0.36, ty + 0.3, tz + way * 0.6 + 0.3), dark, 0.06)
            # The damper stands ahead of the axle, close to the house's inner side.
            x, top, dz = side * (4.98 if way > 0 else 6.42), 2.0 if way > 0 else 1.2, z + 1.0
            y.pipe(f"{name}_damper{side}", [(x, hub + 0.1, dz), (x, top - 0.2, dz)], 0.16, m["steel"], sides=6)
            y.pipe(f"{name}_damper_can{side}", [(x, (hub + top) / 2 - 0.2, dz), (x, top, dz)], 0.3, dark, sides=8)
            y.block(f"{name}_damper_lug{side}", (x - 0.22, hub - 0.3, z + 0.3), (x + 0.22, hub + 0.32, dz + 0.24), dark, 0.05)
            if lift:
                turns, n = 5.5, 44
                a0, a1 = hub + 0.52, top - 0.3
                ring = [(math.cos(math.tau * turns * i / n), i / n, math.sin(math.tau * turns * i / n)) for i in range(n + 1)]
                y.cord(f"{name}_coil{side}", [(x + 0.38 * c, a0 + (a1 - a0) * t, dz + 0.38 * s) for c, t, s in ring], steel, 0.11, 5)
                y.turned(f"{name}_coil_seat{side}", (x, hub + 0.32, dz), (0, 1, 0), [(0, 0.1), (0, 0.56), (0.12, 0.56), (0.12, 0.1)], dark, 10)
    y.pipe("shaft_front", [(0, -3.4, 5.0), (0, hub, FRONT_Z - 1.1)], 0.3, steel, sides=8)
    y.pipe("shaft_rear", [(0, -3.6, 2.0), (0, hub, REAR_Z + 1.1)], 0.3, steel, sides=8)
