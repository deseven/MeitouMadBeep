"""What the Pangolin's bed takes (build.py). A troop cabin: the back goes on over the bed, a hull of boards under iron bows standing on the rims,
hides nailed over its crown, a plank door behind. An assault deck: a stand on hewn beams right behind the hump, high enough for its two guns side by side to
fire over it, and a third gun behind on the bed itself, all three behind lapped plates. Each knee of the body stays where it is: the cabin takes it in, the
stand's floor lies between the two, level with the rims."""
import math

from common import formkit as fk
from mathutils import Vector

from vehicles.pangolin.scales import Shell, Wall, curve_at
from vehicles.pangolin.shape import BED_TOP, FEET, knee_at, lay, rim_at, yard

V = Vector
METALS = ("iron", "iron", "steel", "dusk")

# --- the troop cabin --------------------------------------------------------------------------------------------------------------------------

# Its hull from the hump's hind bow to the tail (along z, the ridge's height, half its width, its eaves on the rims, squareness); the riders' rows
# (their seats' points along z, across), as Vehicles/Pangolin.cs has them.
CABIN = [(-1.2, 16.9, 11.9, 8.7, 2.5), (-6.0, 16.7, 12.0, 8.55, 2.6), (-14.0, 16.35, 12.1, 7.75, 2.6), (-22.0, 15.95, 12.1, 7.05, 2.6), (-28.0, 15.65, 12.0, 6.65, 2.6), (-32.6, 14.95, 11.8, 6.25, 2.6)]
ROWS, ROW_X = (-14.4, -22.1, -29.8), 5.0
DOOR_Z = -31.2


def under(x, z, gap=0.0):
    """The cabin's inner height at x across and z along it."""
    ridge, wide, eave, k = curve_at(sorted(CABIN), z)
    a = min(1.0, abs(x) / wide) ** (k / 2)
    return eave + (ridge - eave) * math.sqrt(1 - a * a) - gap


def build_cabin(m):
    y, parts = yard(m, 41)
    shell = Shell(CABIN)
    end = shell.long
    y.boards("roof_mid", shell, 0.0, end, (-0.42, -0.21, 0.0, 0.21, 0.42), m["timber"], thick=0.7, ragged=0.25, shade=(0.8, 1.0))
    for side in (-1, 1):
        cuts = [side * c for c in (0.42, 0.56, 0.69)]
        y.boards(f"roof{side}", shell, 0.0, end, sorted(cuts), m["timber"], thick=0.7, ragged=0.25)
        y.boards(f"wall{side}", shell, 0.0, end, sorted(side * c for c in (0.79, 0.895, 1.0)), m["timber"], thick=0.7, ragged=0.25)
        # The board at the height of their eyes, with a slit beside each row.
        at = [-1.2 - z for z in (ROWS[0] + 4.7, ROWS[0] + 1.3, ROWS[1] + 4.7, ROWS[1] + 1.3, ROWS[2] + 4.7, ROWS[2] + 1.3)]
        for k, (a, b) in enumerate(((0.0, at[0]), (at[1], at[2]), (at[3], at[4]), (at[5], end))):
            y.boards(f"slit{side}{k}", shell, a, b, sorted((side * 0.69, side * 0.79)), m["timber"], thick=0.7, ragged=0.05)
        for k in range(3):
            a, b = at[2 * k] - 0.6, at[2 * k + 1] + 0.6
            s = side * 0.685 * shell.reach((a + b) / 2)
            pts = [shell.at(a + (b - a) * i / 3, s, 0.05) for i in range(4)]
            y.band(f"hood{side}{k}", pts, [shell.normal(a + (b - a) * i / 3, s) for i in range(4)], 1.0, 0.36, m["black"], 0.08)
            y.spots += [(tuple(shell.at(q, s, 0.41)), tuple(shell.normal(q, s)), 0.32) for q in (a + 0.9, b - 0.45)]
        y.log(f"eave{side}", [tuple(shell.at(q, side * shell.reach(q), -0.1)) for q in (6.0, 12.0, 18.0, 24.0, end + 0.15)], 1.35, 1.3, m["timber"], step=8)
        # The irons run from the hides' edges down.
        for q in (7.6, 15.4, 23.2, end - 0.8):
            y.bow(f"bow{side}{q}", shell, q, side * 8.0, side * (shell.reach(q) + 0.2), 1.25, 0.62, m["black"], rivets=2.8)
    # Hides over the crown, each lying on the one behind it.
    for i, (q, w, mat) in enumerate(((23.0, 14.8, "pelt"), (15.4, 15.6, "hide"), (7.8, 15.0, "pelt"), (-0.1, 15.4, "hide"))):
        edge = [(-0.93, 0.30), (-0.94, 0.62), (-0.86, 0.90), (-0.45, 0.94), (0.02, 0.95), (0.44, 0.94), (0.86, 0.90), (0.94, 0.6), (0.93, 0.28)]
        y.scale(f"hide{i}", shell, q, 0.0, w, 9.2 if i else 9.0, m[mat], 1.2, lift=0.08 + 0.05 * (i % 2), rise=0.035 if i else 0.0, thick=0.26, dome=0.12, tip=0.08 if i else 0.0, blunt=5.0, beat=0.10, ragged=0.42,
                edge=0.10, hem=0.12, rivets=[(u, v, 0.33) for u, v in edge], bare=m[mat], fine=1.0)
    gable(y, m)
    benches(y, m)
    y.drive("rivets", m["iron"])
    return parts


def gable(y, m):
    """The back wall of upright boards between the rims, a door of three planks in its middle."""
    def upright(name, a, b, foot):
        """A board from foot up to the roof, its end cut to the roof's curve."""
        tops = [(x, under(x, DOOR_Z, 0.62)) for x in (b, (a + b) / 2, a)]
        y.slab(name, (0, 0, DOOR_Z + 0.6), (-1, 0, 0), (0, 1, 0), [(-x, h) for x, h in ((a, foot), (b, foot), *tops)], 0.6, m["timber"], 0.12, worn=0.1)

    for side in (-1, 1):
        for k, (a, b) in enumerate(((2.75, 4.7), (4.7, 6.9), (6.9, 8.7), (8.7, 10.3), (10.3, 11.75))):
            upright(f"gable{side}{k}", *sorted((side * (a + 0.07), side * (b - 0.07))), BED_TOP - 0.1 if b < 11 else rim_at(DOOR_Z) + 0.6)
        y.log(f"door_post{side}", [(side * 2.75, BED_TOP, DOOR_Z - 0.15), (side * 2.75, 11.6, DOOR_Z - 0.15)], 1.0, 1.2, m["timber"], up=(0, 0, 1), step=12)
    y.log("lintel", [(-4.4, 12.0, DOOR_Z - 0.2), (4.4, 12.1, DOOR_Z - 0.2)], 1.3, 1.1, m["timber"], step=9)
    upright("gable_top0", -2.7, 0.05, 11.4)
    upright("gable_top1", 0.15, 2.7, 11.4)
    leaf = Wall(lambda q, s: (s, 11.3 - q, DOOR_Z - 0.35), (0, 0, -1))
    y.boards("leaf", leaf, 0.0, 9.1, (-2.2, -0.75, 0.7, 2.2), m["deck"], thick=0.55, fan=False, ragged=0.06, dq=5, shade=(0.62, 0.76))
    for q in (1.5, 7.2):
        y.bow(f"leaf_iron{q}", leaf, q, -2.4, 1.7, 0.95, 0.36, m["black"], step=4, rivets=1.5, size=0.3)
        y.turned(f"leaf_hinge{q}", (-2.45, 11.3 - q - 0.6, DOOR_Z - 0.75), (0, 1, 0), [(0, 0.3), (0.1, 0.4), (1.1, 0.4), (1.2, 0.3)], m["black"], 8)
    y.pipe("leaf_ring", [tuple(leaf.at(q, s, h)) for q, s, h in ((4.3, 1.6, 0.0), (4.3, 1.6, 0.6), (4.8, 2.0, 0.6), (5.3, 1.6, 0.6), (4.8, 1.2, 0.6), (4.35, 1.55, 0.6))], 0.14, m["steel"], bend=0.3, sides=5)
    # A shuttered hole to look back through.
    y.block("peep", (-0.95, 8.35, DOOR_Z - 0.72), (0.85, 9.25, DOOR_Z - 0.4), m["pit"], 0)
    y.block("peep_lid", (-1.15, 8.95, DOOR_Z - 0.95), (1.05, 9.95, DOOR_Z - 0.62), m["iron"], 0.1)


def benches(y, m):
    """Three rows of two facing ahead, an aisle between them: a low log bench under a hide, a bar for the back."""
    top = BED_TOP + 2.0
    for side in (-1, 1):
        a, b = side * 2.0, side * 8.2
        for i, z in enumerate(ROWS):
            y.log(f"bench{side}{i}", [(a, top - 0.55, z + 1.5), (b, top - 0.55, z + 1.5)], 3.1, 0.8, m["timber"], step=9)
            for x in (side * 2.15, side * 7.7):
                y.log(f"leg{side}{i}{x}", [(x, BED_TOP - 0.1, z + 1.5), (x, top - 0.9, z + 1.5)], 0.8, 2.4, m["timber"], up=(0, 0, 1), step=9)
            rows = [[(side * ROW_X + 2.5 * (j / 2), top + h, z + dz) for j in range(-2, 3)] for dz, h in ((3.25, -0.5), (3.05, -0.05), (1.5, 0.02), (-0.1, -0.03), (-0.25, -0.5))]
            y.put(fk.grid(f"bench_hide{side}{i}", rows, m["hide"], 0.25, outward=(side * ROW_X, top - 3, z + 1.5)), shade=(0.75, 0.9))
            y.log(f"back{side}{i}", [(a, top + 4.6, z - 0.85), (b, top + 4.6, z - 0.85)], 0.55, 2.2, m["timber"], step=9)
            for x in (side * 2.5, side * 7.7):
                y.log(f"back_post{side}{i}{x}", [(x, BED_TOP, z - 0.9), (x, top + 5.4, z - 1.0)], 0.7, 0.6, m["timber"], up=(0, 0, 1), step=9)


# --- the assault deck -------------------------------------------------------------------------------------------------------------------------

# The stand's floor (a machine gun on it, the lowest there is, fires at y 19.5: the hump's scales stand up to 18.5 there, those of the heavy armour to 19.7)
# and its ends along z; where the feet of its two guns are over it and the hind gun's over the bed (x, z), as Vehicles/Pangolin.cs has them, a gun's foot
# 8.3 over its gunner's floor.
STAND, STAND_Z = 7.7, (-5.7, -18.2)
PAIR, HIND, FOOT = ((-7.6, -14.0), (7.6, -14.0)), (0.0, -22.6), 8.3


def guard_at(z):
    """The upper edge of the scales along the stand: from the hump on it falls to the plates round the tail, as the back would."""
    t = min(1.0, max(0.0, (-3.0 - z) / 15.8))
    return 17.3 - 0.9 * t - 4.4 * t ** 3


def over_knee(z):
    """Their lower edge: over the knee and what the heavy armour puts on it, then over the rim."""
    p, thick, _ = knee_at(max(z, -14.4))
    return max(rim_at(z) + 1.75, p.y + thick / 2 + (1.25 if z > -14.4 else 0.0))


def build_guns(m):
    y, parts = yard(m, 43)
    stand(y, m)
    for x, z in PAIR:
        gun_post(y, m, f"post{x}", x, z, STAND, 1)
    gun_post(y, m, "post_hind", *HIND, BED_TOP, -1)
    tail_guard(y, m)
    ladder(y, m)
    chest(y, m, "chest_stand", (0.0, STAND, -9.6), (4.8, 2.5, 2.7))
    chest(y, m, "chest_bed", (-5.7, BED_TOP, -20.2), (2.7, 2.6, 4.6))
    chest(y, m, "chest_bed2", (5.8, BED_TOP, -27.6), (2.6, 2.3, 4.2))
    y.drive("rivets", m["iron"])
    return parts


def stand(y, m):
    """A floor between the rims, on a trestle in the bed's forged feet and a beam across the haunches; plates along both sides from a rail, a low row behind."""
    front, back = STAND_Z
    cuts = (-10.35, -7.7, -5.1, -2.5, 0.0, 2.5, 5.1, 7.7, 10.35)
    for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
        y.log(f"floor{k}", [((a + b) / 2, STAND - 0.4, front - y.rng.uniform(0, 0.25)), ((a + b) / 2, STAND - 0.4, back - y.rng.uniform(-0.2, 0.3))], b - a - 0.16, 0.8, m["deck"], rough=0.03, cut=0.12, step=13, shade=(0.72, 0.92))
    y.log("trestle", [(-10.5, STAND - 1.55, FEET[0][1]), (10.5, STAND - 1.55, FEET[0][1])], 1.7, 1.5, m["timber"], step=7)
    for x, z in FEET[:2]:
        y.log(f"trestle_leg{x}", [(x, BED_TOP + 0.3, z), (x, STAND - 2.2, z)], 1.5, 1.5, m["timber"], up=(0, 0, 1), step=9)
        y.log(f"trestle_brace{x}", [(x * 1.12, BED_TOP + 2.0, z), (x * 1.85, STAND - 2.1, z)], 0.9, 1.0, m["timber"], up=(0, 0, 1), step=9)
    z, low = -16.3, 5.25
    y.log("stand_beam", [(-10.7, (low + STAND - 0.8) / 2, z), (10.65, (low + STAND - 0.8) / 2, z)], 1.6, STAND - 0.8 - low, m["timber"], rough=0.04, step=7)
    for side in (-1, 1):
        for x in (8.9, 10.2):
            y.beam(f"stand_iron{side}{x}", [(side * x, STAND - 0.9, z + 0.98), (side * x, low - 0.1, z + 0.98), (side * x, low - 0.85, z + 2.4)], (0.7, 0.32), m["black"], 0.06, up=(0, 0.3, 1))
        rail = [(side * 12.35, guard_at(z) - 0.75, z) for z in (-3.5, -6.5, -9.5, -12.5, -15.5, back - 0.4)]
        y.log(f"rail{side}", rail, 1.0, 1.1, m["timber"], step=7)
        p, thick, _ = knee_at(-6.2, side)
        for z, foot in ((-6.2, p.y + thick / 2), (-12.4, rim_at(-12.4) + 1.1), (back + 0.35, rim_at(back) + 1.1)):
            y.log(f"stanchion{side}{z}", [(side * 12.3, foot, z), (side * 12.35, guard_at(z) - 1.2, z)], 1.0, 1.1, m["timber"], up=(0, 0, 1), step=9)
            y.beam(f"stanchion_iron{side}{z}", [(side * 11.75, guard_at(z) - 2.2, z), (side * 11.75, guard_at(z) - 0.05, z), (side * 12.9, guard_at(z) - 0.05, z)], (0.3, 0.9), m["black"], 0.07, up=(0, 0, 1))
        # The rail's fore end is strapped to the hump's hind bow.
        y.beam(f"rail_strap{side}", [(side * 12.35, guard_at(-3.5) - 0.2, -4.3), (side * 12.3, guard_at(-3.5) - 0.2, -2.9), (side * 11.6, 13.8, -0.75)], (1.0, 0.34), m["black"], 0.07)
        wall = Wall(lambda q, s, side=side: (side * (12.95 + 0.05 * q), guard_at(s) - q, s), (side, 0, 0))
        for i, (a, b) in enumerate(((-9.8, -6.6), (-13.4, -9.4), (-17.0, -13.0), (-18.9, -16.4))):
            z = (a + b) / 2
            lay(y, m, f"guard_low{side}{i}", wall, [(a, b)], 2.4, guard_at(z) - over_knee(z) - 2.4, 2.0, METALS, lift=0.1 + 0.2 * (i % 2), rise=0.02, fine=1.0)
        for i, (a, b, *mat) in enumerate(((-7.2, -2.9), (-11.3, -6.9, "steel" if side < 0 else "rust"), (-15.2, -10.9), (-18.9, -14.8, "dusk"))):
            z = (a + b) / 2
            lay(y, m, f"guard{side}{i}", wall, [(a, b, *mat)], 0.0, min(4.9, guard_at(z) - over_knee(z)), 0.0, METALS, lift=0.45 + 0.3 * (i % 2), rise=0.07, dome=0.45, shut=True, fine=1.1)
        toe = Wall(lambda q, s: (s, STAND + 1.8 - q, back - 0.3), (0, 0, -1))
        y.log(f"toe{side}", [(side * 3.0, STAND + 1.15, back - 0.15), (side * 11.6, STAND + 1.15, back - 0.15)], 0.9, 0.8, m["timber"], step=9)
        for i, (a, b, long) in enumerate(((2.9, 7.6, 4.6), (7.2, 11.9, 3.5))):
            lay(y, m, f"toe{side}{i}", toe, [(a, b) if side > 0 else (-b, -a)], 0.0, long, 0.0, METALS, lift=0.3 + 0.45 * (i % 2), rise=0.02, dome=0.4, shut=True)


def gun_post(y, m, name, x, z, floor, way):
    """A gun's post on floor: a hewn trunk in an iron shoe under a forged head for the gun's foot, three low braces, and on an arm on the side it faces (way
    along z) the gunner's stool."""
    head = floor + FOOT
    y.turned(f"{name}_shoe", (x, floor + 0.04, z), (0, 1, 0), [(0, 2.05), (0.3, 2.05), (0.45, 1.5), (0.95, 1.4), (1.0, 1.1)], m["dusk"], 14)
    y.log(f"{name}_trunk", [(x, floor, z), (x, head - 0.7, z)], 1.6, 1.6, m["timber"], up=(0, 0, 1), cut=0.24, step=12)
    for h in (3.9, 6.2):
        y.turned(f"{name}_hoop{h}", (x, floor + h, z), (0, 1, 0), [(0, 0.95), (0.05, 1.12), (0.6, 1.12), (0.65, 0.95)], m["black"], 12)
    y.turned(f"{name}_head", (x, head - 1.25, z), (0, 1, 0), [(0, 0.95), (0.25, 1.15), (0.65, 1.2), (0.9, 1.85), (1.25, 1.85), (1.25, 1.0), (1.2, 0.02)], m["iron"], 16)
    for a in (90, 210, 330):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)) * -way
        y.beam(f"{name}_brace{a}", [(x + 2.3 * c, floor + 0.05, z + 2.3 * s), (x + 0.75 * c, floor + 2.3, z + 0.75 * s)], (0.42, 0.6), m["black"], 0.07, up=(-s, 0, c))
    # The gunner's hips are 2.9 from the post, 4 over the floor.
    seat, mid = floor + 3.95, z + way * 3.0
    y.beam(f"{name}_arm", [(x, seat - 0.75, z + way * 0.7), (x, seat - 0.75, z + way * 4.2)], (0.9, 0.42), m["black"], 0.08)
    y.beam(f"{name}_strut", [(x, floor + 1.3, z + way * 0.8), (x, seat - 0.95, z + way * 3.3)], (0.7, 0.4), m["black"], 0.08)
    y.turned(f"{name}_stool", (x, seat - 0.55, mid), (0, 1, 0), [(0, 1.45), (0.05, 1.6), (0.35, 1.6), (0.4, 1.5)], m["timber"], 14)
    y.turned(f"{name}_pad", (x, seat - 0.18, mid), (0, 1, 0), [(0, 1.55), (0.12, 1.7), (0.3, 1.5), (0.4, 0.02)], m["pelt"], 14)


def tail_guard(y, m):
    """Plates round the hind gun: on the rims and across the tail from a rail, open at the right hind corner over the step."""
    top = lambda z: rim_at(z) + 5.05 - 0.02 * (z + 19)      # noqa: E731
    for side in (-1, 1):
        zs = (-19.4, -23.6, -27.8, -32.0)
        y.log(f"tail_rail{side}", [(side * 12.1, top(z) - 0.6, z) for z in zs], 0.85, 0.9, m["timber"], step=6)
        for z in (-20.4, -26.9, -31.5):
            y.beam(f"tail_post{side}{z}", [(side * 12.0, rim_at(z) + 1.0, z), (side * 12.0, top(z) - 1.0, z)], (0.55, 0.9), m["black"], 0.08, up=(0, 0, 1))
        wall = Wall(lambda q, s, side=side: (side * (12.6 + 0.03 * q), top(s) - q, s), (side, 0, 0))
        for i, (a, b, mat) in enumerate(((-23.9, -19.0, "dusk"), (-28.3, -23.5, "iron"), (-32.7, -27.9, "steel" if side > 0 else "rust"))):
            lay(y, m, f"tail_side{side}{i}", wall, [(a, b, mat)], 0.0, 3.45, 0.0, METALS, lift=0.06 + 0.45 * (i % 2), rise=0.02, dome=0.35, shut=True, tip=0.1)
    h = top(-32.0)
    y.log("tail_rail", [(-6.0, h - 0.65, -32.3), (12.5, h - 0.6, -32.3)], 0.95, 0.9, m["timber"], step=7)
    for x in (-5.7, 3.3, 11.6):
        y.log(f"tail_post{x}", [(x, BED_TOP, -32.2), (x, h - 1.0, -32.3)], 1.0, 1.0, m["timber"], up=(0, 0, 1), step=12)
    wall = Wall(lambda q, s: (s, h - q, -32.85 - 0.04 * q), (0, 0, -1))
    lay(y, m, "tail_low", wall, [(-6.2, -1.2), (-1.4, 3.6), (3.4, 8.4), (8.2, 13.0)], 3.3, h - 3.3 - 2.7, 1.4, METALS, lift=0.1, rise=0.02)
    for i, (a, b, *mat) in enumerate(((-6.5, -1.5, "dusk"), (-1.9, 3.4), (3.0, 8.3), (7.9, 13.1, "steel"))):
        lay(y, m, f"tail_plate{i}", wall, [(a, b, *mat)], 0.0, 4.9, 0.0, METALS, lift=0.5 + 0.35 * (i % 2), rise=0.07, dome=0.45, shut=True)
    y.pipe("tail_rope", [(-5.9, h - 1.2, -32.4), (-7.6, h - 1.75, -32.5), (-9.4, h - 1.8, -32.5), (-11.9, h - 1.2, -32.3)], 0.22, m["rope"], bend=1.0, sides=6)


def ladder(y, m):
    """From the bed up the back of the stand."""
    a, b = V((0, BED_TOP, -20.6)), V((0, STAND + 1.7, STAND_Z[1] - 0.45))
    for side in (-1, 1):
        y.log(f"ladder{side}", [(side * 1.65, a.y, a.z), (side * 1.55, b.y, b.z)], 0.62, 0.62, m["timber"], step=5)
    for i in range(4):
        p = a.lerp(b, (i + 0.75) / 4.4)
        y.log(f"rung{i}", [(-1.95, p.y, p.z + 0.1), (1.95, p.y, p.z + 0.1)], 0.45, 0.45, m["timber"], step=9)


def chest(y, m, name, at, size):
    """A box of hewn boards under two irons for the guns' rounds, the middle of its underside at the point at."""
    x, h, z = at
    w, tall, deep = size
    long = w >= deep
    n = 2
    for k in range(n):
        mid = h + 0.1 + (tall - 0.55) * (k + 0.5) / n
        a, b = ((x - w / 2, mid, z), (x + w / 2, mid, z)) if long else ((x, mid, z - deep / 2), (x, mid, z + deep / 2))
        y.log(f"{name}{k}", [a, b], deep if long else w, (tall - 0.55) / n - 0.04, m["deck"], rough=0.0, cut=0.08, step=12, shade=(0.6, 0.72))
    lid = h + tall - 0.22
    a, b = ((x - w / 2 - 0.15, lid, z), (x + w / 2 + 0.15, lid, z)) if long else ((x, lid, z - deep / 2 - 0.15), (x, lid, z + deep / 2 + 0.15))
    y.log(f"{name}_lid", [a, b], (deep if long else w) + 0.25, 0.42, m["timber"], rough=0.0, cut=0.2, step=12)
    half = (deep if long else w) / 2 + 0.16
    for s in (-0.3, 0.3):
        around = [(-half, 0.05), (-half, tall + 0.04), (half, tall + 0.04), (half, 0.05)]
        pts = [(x + s * w, h + v, z + u) for u, v in around] if long else [(x + u, h + v, z + s * deep) for u, v in around]
        y.beam(f"{name}_iron{s}", pts, (0.2, 0.7), m["black"], 0.05, up=(1, 0, 0) if long else (0, 0, 1))
