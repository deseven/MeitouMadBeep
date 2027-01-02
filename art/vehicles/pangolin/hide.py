"""The Pangolin's armour (build.py): its hide of lapped plates in three stages, each over the stock body. Scrap: what there was, hung where it is
hit first: odd plates on the doors, before the cooler, on the front wheels' shoulders and beside the riders' heads, over the tanks and the hind wheels. Plates: the
bonnet and the hump scaled to their eaves, the doors, the front wheels. Heavy: the whole hide, a third layer over the riders with blades on its ridge, the
knees, skirts from the rims to the hubs."""
import math

from mathutils import Vector

from vehicles.pangolin.scales import Wall, curve_at, ease
from vehicles.pangolin.shape import KNEE, SNOUT, SNOUT_ROWS, knee_at, lay, rear_wall, rim_at, sided, yard

V = Vector
METALS = ("iron", "iron", "steel", "dusk")


# --- the surfaces they hang on ----------------------------------------------------------------------------------------------------------------

def cheek(side):
    """Down from the bonnet's eaves over a front wheel, clear of it at full lock; s along z."""
    eaves = sorted(SNOUT)

    def at(q, s):
        _, wide, eave, _ = curve_at(eaves, s)
        return side * (wide + 0.30 + 0.33 * q), eave + 1.2 - 0.95 * q, s
    return Wall(at, (side, 0.3, 0))


def door(side, x=13.2, top=4.5):
    """The side beside the riders; s along z."""
    return Wall(lambda q, s: (side * x, top - q, s), (side, 0, 0))


def skirt(side):
    """Down from the rim, spread out over the hind wheel; s along z."""
    def at(q, s):
        flare = ease(-s, 9.5, 12.5) * (1 - 0.7 * ease(-s, 25.0, 29.0))
        return side * (13.0 + 0.3 * min(1.0, q) + 1.15 * flare * ease(q, 0.0, 2.6) + 0.035 * q), rim_at(s) + 1.0 - q, s
    return Wall(at, (side, 0.2, 0))


def saddle(side):
    """Over the knee's timber, bent down at its edges: q along it from its head, s across."""
    zs = [KNEE[-1][0] + (KNEE[0][0] - KNEE[-1][0]) * i / 40 for i in range(41)]
    mids = [knee_at(z, side)[0] for z in zs]
    way = [0.0]
    for a, b in zip(mids, mids[1:]):
        way.append(way[-1] + (b - a).length)

    def at(q, s):
        i = next((i for i in range(39) if q <= way[i + 1]), 39)
        z = zs[i] + (zs[i + 1] - zs[i]) * (q - way[i]) / (way[i + 1] - way[i])
        p, thick, up = knee_at(z, side)
        u, bend = abs(s), 0.4
        a = min(math.pi / 2, max(0.0, u - 0.55) / bend)
        x = min(u, 0.55) + bend * math.sin(a)
        down = bend * (1 - math.cos(a)) + max(0.0, u - 0.55 - bend * math.pi / 2)
        return p + up * (thick / 2 - down) + V((math.copysign(x, s), 0, 0))
    return Wall(at, (0, 1, -0.3)), way[-1]


# --- scrap ------------------------------------------------------------------------------------------------------------------------------------

def build_scrap(m):
    y, parts = yard(m, 31)
    strap = lambda name, pts, ups, w=0.95: y.band(name, pts, ups, w, 0.24, m["strap"], 0.07)       # noqa: E731
    # Over the driver's door, on two straps across its sill; a smaller one beside the passenger.
    y.scale("door_right", door(-1), -0.1, 8.7, 9.6, 6.9, m["rust"], lift=0.2, rise=0.05, turn=2.5, tip=0.12, blunt=3.6, dome=0.45, beat=0.2, ragged=0.32, shut=True,
            rivets=((-0.72, 0.12, 0.5), (0.72, 0.13, 0.5), (0.1, 0.78, 0.44)))
    y.scale("door_left", door(1), 0.2, 10.0, 7.2, 6.0, m["iron"], lift=0.2, rise=0.05, turn=-3, tip=0.16, blunt=2.8, dome=0.45, beat=0.2, ragged=0.3, shut=True,
            rivets=((-0.6, 0.13, 0.5), (0.6, 0.12, 0.5), (-0.1, 0.72, 0.44)))
    for side, zs in ((-1, (6.2, 11.3)), (1, (8.0, 12.0))):
        for z in zs:
            pts = [(side * 11.55, 3.8, z), (side * 11.7, 5.9, z), (side * 12.6, 6.22, z), (side * 13.55, 5.7, z), (side * 14.15, 4.3, z), (side * 14.25, 3.3, z)]
            strap(f"door_strap{side}{z}", pts, [(-side, 0.1, 0), (-side * 0.6, 1, 0), (0, 1, 0), (side * 0.8, 0.8, 0), (side, 0.25, 0), (side, 0, 0)])
            y.spots.append(((side * 14.48, 3.75, z), (side, 0, 0), 0.4))
    # On the shoulders over the front wheels, and beside the riders' heads.
    for name, row, s0, s1, mat, turn, more in (("wheel_right", 1, -13.7, -8.1, "steel", 3, 0.5), ("wheel_right2", 3, -15.0, -10.5, "dusk", -4, 0.0), ("wheel_left", 2, 9.4, 14.9, "steel", -5, 0.2)):
        q, long, cover, rise, _, _ = SNOUT_ROWS[row]
        lay(y, m, name, y.snout, [(s0, s1, mat)], q, long + more, 0.0, METALS, rise=rise, turn=turn, ragged=0.3, beat=0.18)
    lay(y, m, "head_right", y.hump, [(-16.0, -8.0, "rust")], 3.7, 8.4, 0.0, METALS, rise=0.04, turn=-6, ragged=0.32, beat=0.2, hem=0.3)
    lay(y, m, "head_left", y.hump, [(8.3, 14.9, "dusk")], 2.6, 7.8, 0.0, METALS, rise=0.05, turn=5, ragged=0.3, beat=0.2)
    # A plate that leans on the ram before the cooler, hung from the bonnet by two links.
    front = Wall(lambda q, s: (s, 2.75 - q, 30.95 + 0.10 * q), (0, 0, 1))
    y.scale("cooler_plate", front, 0.0, -0.5, 9.0, 3.5, m["dusk"], lift=0.1, rise=0.05, turn=1.5, tip=0.06, blunt=4, dome=0.3, beat=0.2, ragged=0.25, shut=True,
            rivets=((-0.75, 0.2, 0.42), (0.75, 0.2, 0.42)))
    # Over the tanks and the hind wheels, each on two straps nailed to the rim.
    for name, side, z, w, long, mat, turn in (("tank_right", -1, -7.9, 7.6, 6.6, "rust", -2.5), ("tank_left", 1, -7.4, 6.6, 7.2, "steel", 3), ("hind_right", -1, -18.6, 9.0, 4.6, "iron", 3.5),
                                              ("hind_left", 1, -17.3, 8.2, 4.9, "dusk", -4)):
        over, q, lift = skirt(side), 1.5, 0.2
        y.scale(name, over, q, z, w, long, m[mat], lift=lift, rise=0.03, turn=turn, tip=0.14, blunt=3.2, dome=0.4, beat=0.2, ragged=0.3, shut=True, rivets=((-0.05, 0.8, 0.42),))
        for s in (z - 0.27 * w, z + 0.27 * w):
            up = rim_at(s)
            pts = [(side * 13.15, up + 0.8, s), (side * 13.2, up + 0.1, s), over.at(q + 0.1, s, lift + 0.85), over.at(q + 1.7, s, lift + 0.95)]
            strap(f"{name}_strap{s}", pts, [(side, 0.1, 0), (side, 0.4, 0), (side, 0.5, 0), (side, 0.1, 0)])
            y.spots += [((side * 13.4, up + 0.5, s), (side, 0, 0), 0.36), (tuple(over.at(q + 1.3, s, lift + 1.15)), (side, 0.1, 0), 0.4)]
    y.drive("rivets", m["iron"])
    return parts


# --- plates -----------------------------------------------------------------------------------------------------------------------------------

def shoulders(y, m):
    """The outer plates of the bonnet's rows, which roof the front wheels."""
    for i, (q, long, cover, rise, spans, own) in enumerate(SNOUT_ROWS):
        lay(y, m, f"shoulder{i}_", y.snout, sided(spans[own:]), q, long, cover, METALS, rise=rise)


def cheeks(y, m, side):
    """Small scales over a front wheel."""
    for i, (a, b, long) in enumerate(((26.7, 30.6, 3.6), (22.9, 27.1, 4.2), (18.8, 23.3, 4.8), (14.4, 19.2, 5.3))):
        lay(y, m, f"cheek{side}{i}", cheek(side), [(a, b)], 0.0, long, 0.0, METALS, lift=1.0 - 0.3 * i, rise=0.05, shut=True)


def doors(y, m, side):
    """Two rows on a door and one great plate behind the riders."""
    lay(y, m, f"door_low{side}", door(side), [(3.0, 7.0), (7.0, 11.2), (11.2, 14.4)], 3.6, 4.8, 1.4, METALS, lift=0.05, rise=0.02)
    lay(y, m, f"door{side}", door(side), [(8.4, 14.4, "iron")], 0.0, 5.3, 0.0, METALS, lift=0.15, rise=0.13, shut=True)
    lay(y, m, f"door_aft{side}", door(side), [(3.0, 9.0, "steel" if side > 0 else "dusk")], 0.0, 5.5, 0.0, METALS, lift=0.6, rise=0.12, shut=True)
    lay(y, m, f"shoulder{side}", door(side, top=9.7), [(-2.7, 4.2, "iron" if side > 0 else "rust")], 0.0, 10.9, 0.0, METALS, lift=0.55, rise=0.02, dome=0.5, shut=True, fine=1.0)


def build_plates(m):
    y, parts = yard(m, 23)
    shoulders(y, m)
    shell = y.hump
    lay(y, m, "brow", shell, [(7.3, 11.6), (11.6, 15.8, "rust"), (-11.6, -7.3), (-15.8, -11.6)], 11.0, 7.6, 2.7, METALS, rise=0.02)
    # Either side of the slab over its crown, from the brow to the hind bow.
    lay(y, m, "side1_", shell, [(7.7, 12.1), (12.1, 16.3), (-12.1, -7.7, "bronze"), (-16.3, -12.1)], 5.7, 8.2, 2.6, METALS, lift=1.1, rise=0.05)
    lay(y, m, "side2_", shell, [(7.5, 12.4), (12.4, 16.4), (-12.4, -7.5), (-16.4, -12.4)], 0.9, 7.6, 0.6, METALS, lift=1.45, rise=0.11)
    for side in (-1, 1):
        cheeks(y, m, side)
        doors(y, m, side)
    y.drive("rivets", m["iron"])
    return parts


# --- heavy ------------------------------------------------------------------------------------------------------------------------------------

def build_heavy(m):
    y, parts = yard(m, 23)
    shoulders(y, m)
    shell = y.hump
    lay(y, m, "brow", shell, [(7.3, 11.6), (11.6, 15.8, "rust"), (-11.6, -7.3), (-15.8, -11.6)], 11.0, 7.6, 2.7, METALS, rise=0.02)
    lay(y, m, "crest1_", shell, [(1.5, 7.4), (-7.4, -1.5)], 6.0, 8.4, 2.8, METALS, lift=2.15, rise=0.03)
    lay(y, m, "crest1b_", shell, [(7.4, 12.0), (12.0, 16.2), (-12.0, -7.4, "bronze"), (-16.2, -12.0)], 6.0, 8.4, 2.8, METALS, lift=1.3, rise=0.09)
    lay(y, m, "crest2_", shell, [(1.5, 8.9), (8.9, 16.0), (-8.9, -1.5), (-16.0, -8.9)], 0.5, 8.9, 1.4, METALS, lift=1.7, rise=0.15)
    for i, (q, lift, mat) in enumerate(((11.2, 1.55, "iron"), (6.0, 2.9, "steel"), (0.4, 2.6, "iron"))):
        y.scale(f"crest_ridge{i}", shell, q, 0.0, 5.2, 7.6, m[mat], 2.0, lift=lift, rise=0.12, keel=0.7, dome=0.2, tip=0.34, blunt=1.7, rivets=((-0.6, 0.55, 0.42), (0.6, 0.55, 0.42)))
    y.bow("crown_band", shell, 0.6, -shell.reach(0) - 0.6, shell.reach(0) + 0.6, 2.7, 0.8, m["black"], lift=2.2, rivets=3.4, size=0.48)
    for i, (q, tall, lift) in enumerate(((14.6, 2.0, 3.2), (9.6, 2.7, 4.3), (4.0, 3.1, 4.3))):
        fin(y, f"fin{i}", shell, q, tall, 1.1 + 0.4 * tall, m["iron"], lift)
    back_scales(y, m)
    for side in (-1, 1):
        cheeks(y, m, side)
        doors(y, m, side)
        skirts(y, m, side)
    for side in (-1, 1):
        belt(y, m, f"snout_belt{side}", y.snout, [(9.2, 1.6, 2.8), (9.2, 4.0, 2.4), (9.3, 8.0, 2.35), (9.4, 13.5, 2.3), (9.4, 14.35, 2.05), (9.4, 14.5, 1.3), (9.4, 14.0, 0.7), (9.4, 13.4, 0.5)], side, 10.6)
        belt(y, m, f"hump_belt{side}", y.hump, [(11.4, 1.7, 3.4), (11.4, 4.5, 3.15), (11.5, 7.2, 3.1), (11.6, 8.8, 2.75), (11.8, 15.9, 2.65), (11.8, 16.45, 2.2), (11.8, 16.5, 1.4), (11.8, 16.0, 0.9), (11.8, 15.3, 0.7)], side, 13.2)
        # Down the knee, each lying on the next.
        over, long = saddle(side)
        for i in range(4):
            q = 0.1 + i * long / 4.1
            lay(y, m, f"knee{side}{i}", over, [(-2.35, 2.35)], q, long / 4 + (1.4 if i < 3 else 0.2), 0.0 if i == 0 else 1.0, METALS, lift=0.4, rise=0.14, dome=0.1, tip=0.3, blunt=1.9)
    y.drive("rivets", m["iron"])
    return parts


def fin(y, name, shell, q, tall, deep, mat, lift):
    """A forged blade standing on the ridge at q, swept back."""
    p, a, b = shell.at(q, 0.0, lift), shell.at(q - 0.6, 0.0), shell.at(q + 0.6, 0.0)
    slope = math.atan2(b.y - a.y, b.z - a.z)
    k = y.rng.uniform(0.92, 1.08)
    outline = [(deep, -1.0), (deep, 0.0), (deep * 0.3, tall * 0.7), (-deep * 1.05, tall * k), (-deep * 0.7, tall * 0.5), (-deep * 0.85, -0.1), (-deep * 0.8, -1.0)]
    turned = [(p.z + z * math.cos(slope) - h * math.sin(slope), p.y + z * math.sin(slope) + h * math.cos(slope)) for z, h in outline]
    y.wall(name, "+x", -0.45, turned, 0.9, mat, 0.2, worn=0.4)


def belt(y, m, name, shell, path, side, buckle):
    """A belt over the hide, through points (q, s, lift) of a shell on that side, with its buckle at s."""
    fine = []
    for (q0, s0, h0), (q1, s1, h1) in zip(path, path[1:]):
        n = max(1, round(abs(s1 - s0) / 1.3))
        fine += [(q0 + (q1 - q0) * i / n, s0 + (s1 - s0) * i / n, h0 + (h1 - h0) * i / n) for i in range(n)]
    fine.append(path[-1])
    pts = [shell.at(q, side * s, h) for q, s, h in fine]
    q, s, h = fine[0]
    down = (shell.at(q + 0.5, side * s) - shell.at(q - 0.5, side * s)).normalized()
    ups = [down.cross(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(len(pts))]
    y.band(name, pts, [u if ups[0].dot(shell.normal(q, side * s)) > 0 else -u for u in ups], 1.45, 0.26, m["strap"], 0.07)
    q, s, h = min(fine, key=lambda f: abs(f[1] - buckle))
    at, up = shell.at(q, side * s, h + 0.32), shell.normal(q, side * s)
    along = (shell.at(q, side * (s + 0.6)) - shell.at(q, side * (s - 0.6))).normalized()
    over = up.cross(along)
    corners = [at + along * a + over * b for a, b in ((-0.85, -1.05), (0.85, -1.05), (0.85, 1.05), (-0.85, 1.05), (-0.85, -1.05))]
    y.beam(f"{name}_buckle", [tuple(c) for c in corners], (0.36, 0.36), m["iron"], 0.06, up=tuple(up))
    y.beam(f"{name}_tongue", [tuple(at - along * 0.85 + up * 0.1), tuple(at + along * 1.05 + up * 0.22)], (0.24, 0.26), m["black"], 0.05, up=tuple(up))


def back_scales(y, m):
    """One row down the rump, between the chimney and the knees and outside them, and one under it on the wall over the bed, below what stands on the bed."""
    end = y.rump.long
    lay(y, m, "rump_out", y.rump, sided([(11.3, 15.0)]), 0.3, end + 0.2, 0.6, METALS, lift=0.75, rise=0.0, dome=0.45, hem=0.3)
    lay(y, m, "rump_in", y.rump, sided([(1.7, 8.2)]), 0.3, end - 0.1, 0.6, METALS, lift=1.15, rise=0.0, dome=0.45)
    lay(y, m, "back", rear_wall(y), sided([(0.3, 6.6), (6.3, 12.4)]), 2.3, 5.8, 1.8, METALS, lift=0.6, rise=0.03)


def skirts(y, m, side):
    """Two rows from the rim down over the hind wheel to its hub, spread out like a skirt, lapped toward the tail, and the bar that holds them."""
    dull = ("iron", "dusk")
    # Each scale of a row from its upper edge to the row's own line below.
    for i, (a, b, low) in enumerate(((-13.6, -6.4, -2.8), (-21.1, -13.2, -3.0), (-28.4, -20.7, -3.0), (-32.0, -28.0, -2.4))):
        q = rim_at((a + b) / 2) + 1.0 - (3.1 - 0.4 * (i == 3))
        lay(y, m, f"skirt_low{side}{i}", skirt(side), [(b, a)], q, 3.1 - low, 1.7, dull, lift=0.1 + 0.3 * (i % 2), rise=0.02)
    for i, (a, b, low, mat) in enumerate(((-10.1, -2.4, 0.9, "iron"), (-17.5, -9.7, 1.3, "steel"), (-24.8, -17.0, 1.2, "iron"), (-32.3, -24.3, 1.2, "dusk"))):
        lay(y, m, f"skirt{side}{i}", skirt(side), [(b, a, mat)], 0.0, rim_at((a + b) / 2) + 1.0 - low, 0.0, dull, lift=0.15 + 0.45 * (i % 2), rise=0.12 if i else 0.07, dome=0.5, shut=True)
    zs = [-1.6 - 30.8 * k / 9 for k in range(10)]
    y.band(f"skirt_bar{side}", [(side * 13.25, rim_at(z) + 1.12, z) for z in zs], [(side * 0.25, 1, 0)] * 10, 1.15, 0.42, m["black"], 0.1)
    y.spots += [((side * 13.3, rim_at(z) + 1.52, z), (side * 0.25, 1, 0), 0.42) for z in (-4.4, -8.2, -13.4, -18.6, -23.0, -28.2)]
