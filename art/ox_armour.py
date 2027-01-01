"""The Ox's armour, made of what its cab and its batteries' shell are made of. Scrap: broken pieces of both, hung over what is hit first (the front
battery's flanks, the front tyres, the driver's door, the right battery), gaps between them. Plates: ribs fitted across the pod's openings inside their
pale rims with slits to see through, round the front battery's flanks and over the front wheels, and cast skirts along the bed, a rimmed opening round
each rear wheel.

build_ox.py exports build_scrap and build_plates; both lie clear of every battery, body, gun and turned wheel (on the bump stop a balloon tyre alone
cuts into them, by less than a unit). Units and places as in ox_salvage.py.
"""
import math
import os
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import formkit as fk  # noqa: E402
from blendkit import cylinder  # noqa: E402
from formkit import bar, bolts, grid, pipe, revolve, sweep  # noqa: E402
from ox_bodies import cast  # noqa: E402
from ox_salvage import (FRONT_Z, HUB_Y, MID, PH, PZ, RACK_Y, RACK_Z, RAIL_X, REAR_Z, STAKES, WINDOW, at, block, collector, half_depth, laid, lathe, lump, shell_at,  # noqa: E402
                        way)


def slat(name, rows, mat, crest, m):
    """A rib across an opening: its section's points swept between the opening's sides, the bands `crest` (from, to) worn bare."""
    ob = fk._ring_solid(name, [*rows, rows[0]], mat, False, 0)
    ob.data.materials.append(m["worn"])
    along = len(rows[0]) - 1
    for f in ob.data.polygons:
        f.material_index = 1 if crest[0] <= f.index // along < crest[1] else 0
    return ob


# --- plates -----------------------------------------------------------------------------------------------------------------------------------

def rimmed(ob, k):
    """A cast rim, its texture off the moss; k tells the rims apart."""
    return laid(ob, 0.31 * k, 0.70)


def louvres(name, side, x, lean, k, heights, m, add):
    """Ribs across a side mouth, from height to height, cut to the curve inside its rim, on two straps; x: their inside at the pod's middle height."""
    for i, (y0, y1) in enumerate(heights):
        section = ((0, y0), (0.35, y0 + 0.12), (0.62, y0 + 0.5), (0.62, y1 - 0.5), (0.35, y1 - 0.12), (0, y1))
        rows = [[(x + side * out + lean * (y - MID) / PH, y, PZ + e * (half_depth(y, k) - 0.04)) for e in (-1, 0, 1)] for out, y in section]
        add(slat(f"{name}{i}", rows, m["iron"], (2, 3), m))
    low, top = heights[0][0] + 0.8, heights[-1][1] - 0.8
    for z in (PZ - 4.0, PZ + 4.0):
        a, b = ((x - side * 0.2 + lean * (y - MID) / PH, y, z) for y in (low, top))
        add(bar(f"{name}_strap{z}", a, b, 0.9, 0.4, m["dark"], up=(side, 0, 0), edge=0))


def across(place, a):
    """Half the width of an opening in the pod's skin (ox_salvage.WINDOW) at angle a."""
    _, a0, a1, w, n = place
    s, h = (way(a0) + way(a1)) / 2, (way(a1) - way(a0)) / 2
    return w * max(0.0, 1 - abs((way(a) - s) / h) ** n) ** (1 / n)


def ribbed(name, curve, xs, m, add, half=0.55, depth=1.1):
    """A shell of ribs over a skin, as the batteries': curve(x, t, lift) its crest's points, a rib at each of xs."""
    n = 11
    lo, hi = min(xs), max(xs)
    for i, x in enumerate(xs):
        rows = [[curve(x + dx, j / (n - 1), lift) for j in range(n)]
                for dx, lift in ((-half, -depth), (half, -depth), (half, -0.3), (half * 0.55, 0), (-half * 0.55, 0), (-half, -0.3))]
        add(slat(f"{name}_rib{i}", rows, m["iron"], (3, 4), m))
    add(grid(f"{name}_skin", [[curve(lo + (hi - lo) * i / 6, 0.03 + 0.94 * j / 9, -0.55) for i in range(7)] for j in range(10)], m["iron"], 0.4, outward=curve((lo + hi) / 2, 0.5, -9)))


def round_wheel(side, z, r, a0, a1):
    """A curve for `ribbed` round a wheel's hub: from angle a0 to a1 (0 ahead, 90 up) at radius r."""
    def curve(x, t, lift):
        a = math.radians(a0 + (a1 - a0) * t)
        return side * x, HUB_Y + (r + lift) * math.sin(a), z + (r + lift) * math.cos(a)
    return curve


# The skirts' section (x, y) on the left: down the outside, the sawn lower edge, up the inside.
SKIRT = ((12.85, 4.6), (13.3, 3.2), (13.55, 0.6), (13.5, -1.8), (13.3, -3.4), (13.1, -3.65), (12.55, -3.65), (12.4, -3.4), (12.6, -1.8), (12.65, 0.6), (12.45, 3.2), (12.2, 4.6))
SKIRT_ENDS, OPENING = (1.9, -35.7), 7.3


def skirt(side, m, add):
    """A slab of cast skin along the bed's side over the batteries, sawn through one of the pod's round openings: the rear wheel stands in it (any tyre passes
    out through it). Claws off the bed's edge grasp its sawn lower edge."""
    z0, z1 = SKIRT_ENDS
    zs = [z0, -3, -7, -9.5, -12.5, -16, -19.5, -22.5, -26, -31, z1]

    def deep(z):
        """How far down it hangs at z as a share: less and less behind the wheel."""
        return 1 - 0.36 * min(1.0, max(0.0, (-20 - z) / 15.7))

    def low(y, z):
        return 4.6 + (y - 4.6) * deep(z)
    rows = []
    for x, y in SKIRT:
        # Its ends are sawn aslant.
        ends = (0.16 * (y - 4.6), 0.30 * (4.6 - y) * deep(z1))
        rows.append([(side * x, low(y, z), z + ends[0] * max(0.0, 1 - (z0 - z) / 8) + ends[1] * max(0.0, 1 - (z - z1) / 8)) for z in zs])
    ob = cast(f"skirt{side}", rows, (0, 0), m, False,
              [(Vector((side * 13.35, low(-3.5, z), z)), (0, 0, 1), (side * 0.8, -0.8, 0), length, dip)
               for z, length, dip in (((-1.7, 2.4, 0.45), (-5.6, 1.5, 0.55), (-27.4, 2.8, 0.45), (-32.2, 1.6, 0.5)) if side < 0 else ((-5.2, 2.8, 0.45), (-26.8, 1.6, 0.55), (-31.6, 2.4, 0.45)))],
              [cylinder(f"wheel_cut{side}", (side * 13.0, HUB_Y, REAR_Z), OPENING, 5.0, m["inner"], axis="x", segments=48, bevel=0)])
    add(ob)
    # The opening's rolled rim, sawn off with the slab.
    r = OPENING
    section = ((-0.25, 12.35), (-0.3, 13.6), (0.0, 14.2), (0.6, 14.45), (1.25, 14.25), (1.6, 13.7), (1.55, 13.1), (1.3, 12.35))
    n = 28
    rows = [[(side * x, HUB_Y + (r + out) * math.sin(a), REAR_Z + (r + out) * math.cos(a)) for i in range(n + 1) for a in (math.radians(-4 + 187 * i / n),)] for out, x in section]
    add(rimmed(fk._ring_solid(f"skirt_rim{side}", [*rows, rows[0]], m["rim"], False, 0), side))
    for i, z in enumerate((0.1, STAKES[0] - 0.2, -7.0, STAKES[2] - 0.6, -29.4, STAKES[3] + 0.4)):
        line = [(side * x, y if y > 4.6 else low(y, z), z) for x, y in ((12.0, 4.9), (12.9, 4.9), (13.6, 3.3), (13.85, 0.6), (13.8, -1.9), (13.55, -3.9), (12.5, -4.0))]
        add(sweep(f"claw{side}{i}", line, [(-0.55, -0.35), (0.55, -0.35), (0.55, 0.1), (0.3, 0.36), (-0.3, 0.36), (-0.55, 0.1)], m["iron"], up=(side, 0.02, 0)))
        add(bolts(f"claw_bolts{side}{i}", [((side * 14.15, low(y, z), z), (side, 0, 0)) for y in (1.9,)], m["worn"], 0.3, 0.25))


def flank(side, m, add):
    """The front battery's flank closed by ribs that follow the shell's own crest inward, a plate with a round port in their middle."""
    for j, (hi, lo) in enumerate(((-2.1, -4.3), (-4.5, -6.6))):
        # From the sill to the leg behind.
        ts = [t / 60 for t in range(61) if shell_at(7.3, t / 60, lo)[1] > 1.9 and shell_at(7.3, t / 60, lo)[2] > 21.0]
        ts = ts[::3] + ([ts[-1]] if (len(ts) - 1) % 3 else [])
        rows = []
        for lift, out in ((hi, 7.55), (hi - 0.12, 7.95), (hi - 0.5, 8.25), (lo + 0.5, 8.25), (lo + 0.12, 7.95), (lo, 7.55)):
            rows.append([(side * out, *shell_at(7.3, t, lift)[1:]) for t in ts])
        add(slat(f"flank{side}{j}", rows, m["iron"], (2, 3), m))
    inner = [shell_at(7.3, t / 20, -6.8)[1:] for t in range(21)]
    pts = [(y, z) for y, z in inner if y > 2.2 and z > 21.0]
    zs = [z for _, z in pts]
    pts += [(2.0, max(zs)), (2.0, min(zs))]
    add(laid(lump(f"flank_plate{side}", [(side * x, y, z) for x in (7.5, 8.0) for y, z in pts], m["pod"], 0.12), 0.0, 0.05))
    cy, cz = 4.9, (max(zs) + min(zs)) / 2 - 0.2
    add(rimmed(lathe(f"flank_port{side}", (side * 7.95, cy, cz), (side, 0, 0), [(-0.1, 1.05), (0.35, 1.05), (0.6, 1.3), (0.6, 1.65), (0.35, 1.9), (-0.1, 1.95)], m["rim"], 18), side + 0.5))
    add(cylinder(f"flank_grille{side}", (side * 7.98, cy, cz), 1.1, 0.12, m["grating"], axis="x", segments=18, bevel=0))


def build_plates(m):
    parts = []
    add = collector(parts)
    # The mouths: shut below, slits above; a slit at the riders' eyes.
    louvres("louvre_r", -1, -12.5, 1.5, 0.95, ((5.3, 7.1), (7.25, 9.1), (9.25, 11.1), (11.25, 13.1), (13.7, 15.7), (16.4, 18.4), (19.4, 22.2)), m, add)
    louvres("louvre_l", 1, 11.2, -1.15, 0.87, ((6.0, 7.75), (7.9, 9.7), (9.85, 11.65), (11.8, 13.6), (14.2, 16.0), (16.7, 18.5), (19.4, 21.5)), m, add)
    for y in (9.6, 17.6):
        x = -13.3 + 1.6 * (y - MID) / PH
        z = PZ - half_depth(y, 1.0)
        add(block(f"hinge{y}", (x - 0.7, y - 1.0, z - 0.7), (x + 0.6, y + 1.0, z + 1.3), m["iron"], 0.15))
        add(cylinder(f"hinge_pin{y}", (x - 0.4, y, z + 0.3), 0.45, 2.6, m["worn"], axis="y", segments=10, bevel=0.1))
    add(lathe("louvre_ring", (-13.4, 12.2, PZ + 5.2), (1, 0, 0), [(-0.14, 0.55), (-0.14, 0.85), (0.14, 0.85), (0.14, 0.55)], m["worn"], 10))
    # The window: ribs over the pod's own, a slit where the driver looks out.
    for i, (a0, a1) in enumerate(((80, 99), (101, 120), (122, 142), (156, 169.5))):
        section = [(a0, -0.2), (a0 + 0.7, 0.3), (a0 + 2.6, 0.62)]
        n = max(2, round((a1 - a0 - 5) / 5))
        section += [(a0 + 2.6 + (a1 - a0 - 5.2) * k / n, 0.62) for k in range(1, n)]
        section += [(a1 - 2.6, 0.62), (a1 - 0.7, 0.3), (a1, -0.2)]
        rows = []
        for a, lift in section:
            w = max(0.5, across(WINDOW, a) - 0.12)
            rows.append([at(WINDOW[0] + w * t, a, lift) for t in (-1, -0.5, 0, 0.5, 1)])
        add(slat(f"visor{i}", rows, m["iron"], (2, len(section) - 3), m))
    for side in (-1, 1):
        flank(side, m, add)
        # Over each front wheel's fore half, on a strap off the frame.
        ribbed(f"fender{side}", round_wheel(side, FRONT_Z, 8.45, -14, 66), (8.7, 10.5, 12.3, 14.1), m, add)
        y, z = HUB_Y + 8.5 * math.sin(math.radians(20)), FRONT_Z + 8.5 * math.cos(math.radians(20))
        add(sweep(f"fender_arm{side}", [(side * (RAIL_X + 0.6), 1.5, z + 3.6), (side * 6.6, 1.0, z + 2.4), (side * 8.2, y + 0.15, z + 0.35), (side * 14.4, y + 0.15, z + 0.35)], [(-0.6, -0.25), (0.6, -0.25), (0.6, 0.25), (-0.6, 0.25)],
                  m["iron"], up=(0, 0.35, 1), edge=0.06))
        add(bolts(f"fender_bolts{side}", [((side * x, y + 0.25, z + 0.6), (0, 0.35, 1)) for x in (8.7, 10.5, 12.3, 14.1)], m["worn"], 0.32, 0.25))
        skirt(side, m, add)
    return parts


# --- scrap ------------------------------------------------------------------------------------------------------------------------------------

def shard(name, surface, m, seed, mat="pod", thick=0.5, ragged=0.07, nu=14, nv=12, cutters=()):
    """A piece broken off a shell: surface(u, v, lift) gives the points of its outside (u, v 0..1), its edges run ragged."""
    def stray(t, k):
        return ragged * (1.7 * noise.noise(Vector((seed, k, t * 3.1))) + 0.6 * noise.noise(Vector((seed + 7, k, t * 7.3))))
    rows = []
    for j in range(nv + 1):
        v = j / nv
        u0, u1 = stray(v, 1), 1 + stray(v, 2)
        row = []
        for i in range(nu + 1):
            u = i / nu
            v0, v1 = stray(u, 3), 1 + stray(u, 4)
            row.append(surface(u0 + (u1 - u0) * u, v0 + (v1 - v0) * v, 0.0))
        rows.append(row)
    ob = grid(name, rows, m[mat], thick, outward=surface(0.5, 0.5, -20))
    fk.lined(ob, m["inner" if mat == "pod" else mat], m["raw" if mat == "pod" else "worn"])
    return laid(fk.cut(ob, *cutters, inside=m["raw"]) if cutters else ob, 0.17 * seed, 1.0)


def ribs_on(name, surface, wide, places, m, add, half=0.5, high=0.7, n=8):
    """Ribs down a shard at places [(u, from v, to v)]; wide: the shard's width, for the ribs' own."""
    for i, (u, v0, v1) in enumerate(places):
        rows = [[surface(u + du / wide, v0 + (v1 - v0) * j / (n - 1), lift) for j in range(n)]
                for du, lift in ((-half, -0.2), (half, -0.2), (half, high * 0.6), (half * 0.55, high), (-half * 0.55, high), (-half, high * 0.6))]
        add(slat(f"{name}{i}", rows, m["iron"], (3, 4), m))


def hook(name, points, m, add, r=0.2):
    add(pipe(name, points, r, m["worn"], bend=0.4, sides=6, steps=2))


def build_scrap(m):
    parts = []
    add = collector(parts)

    def side_piece(side, z0, z1, top, low, x, belly, fall=0.0, turn=0.0):
        """A surface hung along a side: from z0 to z1, from height top to low, standing out by belly; its top falls ahead, turn: hung askew."""
        def surface(u, v, lift):
            y = top - fall * u * u - (top - fall * u * u - low) * v + turn * (u - 0.5)
            return side * (x + belly * math.sin(math.pi * min(1.0, 0.08 + 0.84 * v)) + lift), y, z0 + (z1 - z0) * u - turn * (v - 0.5)
        return surface
    # The front battery's right flank: a piece of pod broken through a port; its left one: ribs and skin off the same shell.
    s = side_piece(-1, 21.4, 29.4, 11.4, 3.3, 8.45, 1.0, 2.2, 0.8)
    piece = shard("flank_r", s, m, 3.0, cutters=[cylinder("port_cut", (-9.4, 6.4, 29.0), 2.0, 5.0, m["inner"], axis="x", segments=28, bevel=0)])
    add(piece)
    add(rimmed(revolve("flank_port", (-9.05, 6.4, 29.0), (-1, 0, 0), [(-0.7, 1.85), (0.4, 1.85), (0.75, 2.1), (0.85, 2.5), (0.65, 2.85), (0.1, 3.0), (-0.7, 2.95), (-0.7, 1.85)], m["rim"], 16, a0=78, a1=268), 0.9))
    s = side_piece(1, 21.6, 29.2, 11.1, 3.9, 8.45, 1.0, 2.3, -0.7)
    add(shard("flank_l", s, m, 9.0, "iron", 0.35))
    ribs_on("flank_rib", s, 7.6, ((0.1, 0.0, 0.92), (0.36, 0.05, 1.05), (0.62, -0.02, 0.9), (0.88, 0.04, 0.72)), m, add)
    for side in (-1, 1):
        for i, z in enumerate((22.8, 26.6)):
            x, y, zz = shell_at(7.6, 0.985 - 0.012 * (z - 22.8) * 3.2 - 0.04, 0.05)
            hook(f"flank_hook{side}{i}", [(side * 6.4, y + 0.55, zz), (side * 8.6, y + 0.35, zz), (side * 9.35, y - 1.6, zz), (side * 9.6, y - 2.6, zz), (side * 9.1, y - 2.9, zz)], m, add)
    # Ahead of the front tyres: a curved piece of pod on the right, ribs on the left, each bolted to a bar off the frame.
    def tyre_piece(side, r, x0, x1, a0, a1):
        def surface(u, v, lift):
            a = math.radians(a0 + (a1 - a0) * v)
            return side * (x0 + (x1 - x0) * u), HUB_Y + (r + lift) * math.sin(a), FRONT_Z + (r + lift) * math.cos(a)
        return surface
    s = tyre_piece(-1, 7.7, 8.6, 14.0, 60, -10)
    add(shard("tyre_r", s, m, 21.0, ragged=0.08))
    t = tyre_piece(1, 7.6, 8.8, 13.6, 52, -6)
    add(shard("tyre_l", t, m, 33.0, "iron", 0.35, 0.08))
    ribs_on("tyre_rib", t, 4.8, ((0.12, -0.05, 1.0), (0.5, 0.05, 1.08), (0.87, -0.02, 0.6)), m, add)
    for side in (-1, 1):
        r = 7.7 + (0.35 if side < 0 else 0.95)
        y, z = HUB_Y + r * math.sin(math.radians(24)), FRONT_Z + r * math.cos(math.radians(24))
        add(sweep(f"tyre_arm{side}", [(side * (RAIL_X + 0.6), 1.5, z + 3.0), (side * 7.0, 1.0, z + 1.6), (side * 8.4, y, z), (side * 12.6, y, z)], [(-0.5, -0.22), (0.5, -0.22), (0.5, 0.22), (-0.5, 0.22)], m["iron"],
                  up=(0, 0.4, 1), edge=0.05))
        add(bolts(f"tyre_bolts{side}", [((side * x, y + 0.1, z + 0.22), (0, 0.4, 1)) for x in (9.4, 11.8)], m["worn"], 0.34, 0.25))
    # The rack: a length of ribs bent over its right end.
    def sleeve(u, v, lift):
        a = math.radians(158 - 172 * v)
        return -14.0 + 5.6 * u, RACK_Y + (3.1 + lift) * math.sin(a), RACK_Z + 0.5 + (3.1 + lift) * math.cos(a)
    add(shard("rack_piece", sleeve, m, 41.0, "iron", 0.35, 0.06, nu=6, nv=14))
    ribs_on("rack_rib", sleeve, 5.6, ((0.1, -0.02, 1.0), (0.42, 0.03, 0.93), (0.74, -0.02, 1.02)), m, add, 0.5, 0.7, 13)
    add(bolts("rack_bolts", [(sleeve(u, 0.42, 0.1), (0, 1, 0.1)) for u in (0.26, 0.58)], m["worn"], 0.42, 0.3))
    # The driver's door: a plate hung over its boards.
    def door_piece(u, v, lift):
        y = 12.9 - 6.2 * v + 0.6 * (u - 0.5)
        return -12.45 + 1.2 * (y - MID) / PH - lift, y, PZ - 5.6 + 10.0 * u
    add(shard("door_piece", door_piece, m, 52.0, "iron", 0.3, 0.05))
    ribs_on("door_rib", door_piece, 10.0, ((0.14, 0.02, 0.96), (0.82, 0.0, 0.9)), m, add, 0.45, 0.45)
    for i, z in enumerate((PZ - 3.6, PZ + 2.6)):
        hook(f"door_hook{i}", [(-11.2, 13.75, z), (-12.0, 13.95, z), (-12.95, 13.6, z), (-13.0, 12.2, z), (-12.6, 11.9, z)], m, add)
    # The right battery: a piece of pod on two ropes from the bed's edge.
    s = side_piece(-1, 1.2, -8.0, 3.6, -3.2, 12.55, 0.7, 0.0, 0.5)
    add(shard("battery_piece", s, m, 64.0))
    for i, z in enumerate((-1.2, -6.2)):
        add(pipe(f"battery_rope{i}", [(-11.9, 5.95, z), (-12.55, 5.9, z), (-13.1, 4.4, z), (-13.35, 2.9, z), (-13.0, 2.3, z), (-12.2, 2.9, z), (-12.0, 4.2, z)], 0.2, m["rope"], bend=0.6, sides=6, steps=2))
    return parts
