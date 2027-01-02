"""Builds the Heron in Blender (headless) and writes the game meshes: the swamp fishers' own boat, long and low, made with axe, auger and rope.
Broad hewn strakes lapped and pegged to crooked ribs, tarred in their seams, dark at the water and bleached above; the sheer sweeps up into a
crooked trunk with a wading bird's skull tied on it, blue rags for its plumes and the lantern hung from its beak; one roof of hides over bent
poles, rolled up on the left; the net and the catch drying on a pole in two forks along the right side; a natural fork for a stern, the
long-tail swinging between its arms.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/heron/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]
        [--icons <dir>] [--fast] [--only seats,cargo,turret,armour_scrap,armour_plates]

hull.py has the hull's and the roof's shape, timber.py the timber, ropes and nets, skull.py the skull, fits.py the
attachments and the armour. Writes madbeep_heron_body.mesh, madbeep_heron_seats.mesh, madbeep_heron_cargo.mesh, madbeep_heron_turret.mesh,
madbeep_heron_armour_scrap.mesh, madbeep_heron_armour_plates.mesh, the long-tail's madbeep_heron_tail.mesh (its origin on its post, PIVOT),
madbeep_heron_bearers.mesh (what an engine without feet hangs between on it, its origin on the cradle under the engine's lugs, LUGS) and
madbeep_heron.material. The engine is the fitted item's own mesh, drawn on the long-tail's cradle at ENGINE; the screw the fitted item's too,
turning on the shaft's end (SCREW); all of them swing with the long-tail. The grapnel is build_anchors.py's mesh drawn at ANCHOR_SCALE, hooked
over the left rail (anchor(): its hawse and stowed pose, printed). --fast leaves the fitted parts' meshes as they are, --only builds nothing but
those named.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 22 by 8
by 96, floating 3.5 deep, so the water is at y -0.5 (the floor is over it with a full load too, and a sole under its boards hides it). The
floor's top is at FLOOR; whoever sits has their feet on it and their seat's top at SEAT_TOP: the helmsman on the stern deck's edge (HELM), two on
the thwart (THWART_Z), all under the roof. Heron.cs's seats are 4.5 under and 1.5 behind those.
"""
import math
import os
import random
import sys

from mathutils import noise

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import (ARGS, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, export_tiled, hull, join, picture, reset, tiled_material,  # noqa: E402
                             write_tiled_materials)
from common.boatkit import export_part, materials, render, render_setup, show_tints, taken, views  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from vehicles.heron import fits as heron_fits  # noqa: E402
from vehicles.heron import timber as ht  # noqa: E402
from vehicles.heron.hull import (BEAMS, BOW_DECK, BOW_DECK_Z, COVER, FLAT, FLOOR, HEADS, HOOPS, LAP, RIBS, ROLL, SEAT_TOP, STERN_DECK_Z, STOPS, THICK,  # noqa: E402
                                 WATER, beam, beam_end, bottom, edge, ends, hoop_at, inner, over, rail, ring_at, share, sheer, skin, spread)
from vehicles.heron.skull import Skull  # noqa: E402
from vehicles.heron.timber import V, cord, hewn, lash, lerp, log, loft, noisy, shaded  # noqa: E402

HELM, THWART_Z, SEAT_X = (4.2, -30.0), -12.0, 4.5
# The skull: the back of its head and how far it dips (degrees); the lantern's middle under its beak: Heron.cs's light.
SKULL = Skull((0, 17.7, 46.3), 8)
LAMP = (0.0, 11.3, 58.5)
# The post's upright, about which the long-tail swings (Heron.cs's), and where the engine stands on its cradle: the engine slot's mount.
PIVOT, ENGINE = (0.0, 7.2, -41.0), (0.0, 8.3, -41.0)
# Where the bigger aero engine's lugs are on the cradle; the smaller one's are closer (Heron.cs's Engines).
LUGS = (0.0, 8.3, -37.67)
# The long shaft from the drive's box down into the water, the screw's hub on its line just past its end, and how far it dips aft (radians).
SHAFT_START, SHAFT_END = (0.0, 9.5, -49.2), (0.0, -3.0, -66.6)
SHAFT_RAKE = math.atan2(SHAFT_START[1] - SHAFT_END[1], SHAFT_START[2] - SHAFT_END[2])
SCREW = (0.0, SHAFT_END[1] - 0.2 * math.sin(SHAFT_RAKE), SHAFT_END[2] - 0.2 * math.cos(SHAFT_RAKE))
# The grapnel: its size, its ring's place on the bow deck and how far its shank dips over the left rail (degrees); the windlass' drum.
ANCHOR_SCALE, RING, ANCHOR_DIP, WINCH, DRUM_R = 1.4, (3.1, 11.1, 36.6), 9, (0.0, 9.0, 35.6), 0.9


# --- materials ------------------------------------------------------------------------------------------------------------------------------

def looks():
    def timber(name, tile, tint):
        mat = tiled_material(name, "OldTimber_DIF.dds", tile, "OldTimber_NML.dds", rough=0.88, tint=tint)
        mat["boards"] = True
        return mat

    def hide(name, tile, tint):
        return tiled_material(name, "Leatheresque_DIF.dds", tile, "Leatheresque_NML.dds", rough=0.9, tint=tint)

    def cloth(name, tile, tint):
        return tiled_material(name, "Tiling_Cloth_diffuse.dds", tile, "Tiling_Cloth_normal.dds", rough=0.95, tint=tint)

    def rope(name, tint):
        return tiled_material(name, "rope.png", 3, own=True, rough=0.9, tint=tint)
    return {
        "plank": timber("Plank", 20, (0.66, 0.60, 0.515)),
        "rail": timber("Rail", 20, (0.50, 0.46, 0.395)),
        "beam": timber("Beam", 16, (0.47, 0.425, 0.365)),
        "grey": timber("Grey", 17, (0.55, 0.52, 0.47)),
        "sole": timber("Sole", 20, (0.50, 0.455, 0.39)),
        "pole": timber("Pole", 13, (0.51, 0.47, 0.41)),
        "tar": tiled_material("Pitch", "wall02.dds", 9, "wall02_n.dds", rough=0.6, tint=(0.50, 0.42, 0.36)),
        "hide": hide("Hide", 17, (0.51, 0.475, 0.485)),
        "pelt": hide("Pelt", 12, (0.35, 0.31, 0.315)),
        "pale": hide("PaleHide", 15, (0.57, 0.535, 0.545)),
        "dried": tiled_material("Dried", "Concrete_Damaged_DIF.dds", 6, "Concrete_Damaged_NML.dds", rough=0.8, tint=(0.40, 0.37, 0.36)),
        "cloth": cloth("Cloth", 15, (0.36, 0.34, 0.32)),
        "blue": cloth("Blue", 11, (0.17, 0.225, 0.31)),
        "wicker": cloth("Wicker", 7, (0.24, 0.21, 0.19)),
        "cord": rope("Cord", (0.42, 0.42, 0.435)),
        "twine": rope("Twine", (0.50, 0.51, 0.53)),
        "withy": timber("Withy", 12, (0.52, 0.465, 0.385)),
        "bone": tiled_material("Bone", "Concrete_Damaged_DIF.dds", 9, "Concrete_Damaged_NML.dds", rough=0.85, tint=(0.80, 0.76, 0.72)),
        "iron": tiled_material("Iron", "wall02.dds", 14, "wall02_n.dds", rough=0.65, metal=0.4, tint=(0.58, 0.51, 0.45)),
        "steel": tiled_material("Steel", "wall02.dds", 9, "wall02_n.dds", rough=0.55, metal=0.4, tint=(0.95, 0.88, 0.82)),
        "stone": tiled_material("Stone", "Plaster-Concrete_DIF.dds", 10, "Plaster-Concrete_NML.dds", rough=0.9, tint=(0.50, 0.46, 0.42)),
    }


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

def strake(name, side, c, ta, tb, m, rng, shade):
    """A broad hewn plank of course c along the side from ta to tb of its length, its lower edge standing proud of the one it covers; its edges
    wander as the tree grew."""
    seed, rings = rng.random() * 50, []
    ka, kb = STOPS[c] - (COVER if c else 0.0), STOPS[c + 1]
    n = max(4, round((tb - ta) * 92 / 4.0))
    for i in range(n + 1):
        t = lerp(ta, tb, i / n)
        zm = lerp(*ends((ka + kb) / 2), t)
        a = ka + (0.016 * noisy(zm / 9, seed) if c else 0.0)
        thick, ring = THICK * (1 + 0.15 * noisy(zm / 6, seed + 3)), []
        for s, deep in ((0, 1), (0, 0.24), (0.08, 0), (0.5, 0), (0.94, 0), (1, 0.24), (1, 1)):
            k = lerp(a, kb, s)
            z = lerp(*ends(k), t)
            (xa, ya), (xb, yb) = edge(z, a), edge(z, kb)
            nrm = V((yb - ya, xa - xb, 0)).normalized()
            low = lerp(0.52, LAP, max(0.0, min(1.0, (41 - z) / 7, (z + 47) / 6)))
            o = lerp(low, 0.16, s) - thick * deep + 0.16 * noisy(z / 4.5, s * 2, seed) * (deep < 1)
            ring.append((side * (lerp(xa, xb, s) + nrm.x * o), lerp(ya, yb, s) + nrm.y * o, z))
        rings.append(ring)
    return loft(name, rings, m["plank"], rng, shade)


def planking(m, add, rng):
    """Four broad strakes a side, each of two or three planks lapped over the ones below, darker toward the water; tar in the seams, pegs, two
    repairs; the bottom's planks."""
    shades = ((0.5, 0.56), (0.55, 0.66), (0.72, 0.84), (0.86, 0.94))
    breaks = {1: ((0.0, 0.5, 1.0), (0.0, 0.36, 0.71, 1.0), (0.0, 0.55, 1.0), (0.0, 0.31, 0.68, 1.0)),
              -1: ((0.0, 0.45, 1.0), (0.0, 0.3, 0.64, 1.0), (0.0, 0.42, 0.79, 1.0), (0.0, 0.6, 1.0))}
    pegs = []

    def peg(side, z, k, on=0.0):
        p, q = skin(side, z, k, on - 0.05), skin(side, z, k, on + 1)
        pegs.append((tuple(p), tuple((q - p).normalized())))

    for side in (-1, 1):
        for c, stops in enumerate(breaks[side]):
            for i, (ta, tb) in enumerate(zip(stops, stops[1:])):
                add(strake(f"strake{side}{c}{i}", side, c, ta + (0.001 if i else 0), tb - (0.001 if tb < 1 else 0), m, rng, shades[c]))
            for t in stops[1:-1] if c else ():      # sewn where two planks meet end to end
                for s in (0.24, 0.52, 0.8):
                    k = lerp(STOPS[c] - COVER, STOPS[c + 1], s)
                    z = lerp(*ends(k), t)
                    add(cord(f"stitch{side}{c}{t}{s}", [tuple(skin(side, z + dz, k + rng.uniform(-0.008, 0.008), o)) for dz, o in ((-1.05, -0.2), (-0.75, 0.2), (0.75, 0.2), (1.05, -0.2))], m["cord"], 0.24, 4))
        for c in (1, 2, 3):     # tar, smeared into the seam under a strake's lower edge, and run out of it here and there
            k0, seed, rings = STOPS[c] - COVER, rng.random() * 90, []
            for i in range(31):
                z = lerp(ends(k0)[0] + 0.6, ends(k0)[1] - 0.8, i / 30)
                w = (0.34 + 0.2 * noisy(z / 2.6, seed)) / (sheer(z) - bottom(z))
                rings.append([tuple(skin(side, z, k0 - 0.001, -0.4)), tuple(skin(side, z, k0 - 0.001, w * 8 + 0.1)), tuple(skin(side, z, k0 - w, 0.12)), tuple(skin(side, z, k0 - w * 1.8, -0.08))])
            add(loft(f"seam{side}{c}", rings, m["tar"], rng, (0.9, 1.0)))
            for i in range(7):
                z, w, long = lerp(ends(k0)[0] + 3, ends(k0)[1] - 4, (i + rng.uniform(0.1, 0.9)) / 7), rng.uniform(0.16, 0.34), rng.uniform(0.6, 1.5)
                h = sheer(z) - bottom(z)
                rows = [[tuple(skin(side, z + e * w * q, k0 - 0.02 - d * long / h, o)) for e, o in ((-1, -0.03), (0, 0.13), (1, -0.03))] for d, q in ((0.0, 1.5), (0.35, 0.8), (0.8, 0.75), (1.0, 0.3))]
                add(fk.grid(f"drip{side}{c}{i}", rows, m["tar"], outward=(side * 60, 0, z)))
        for z in RIBS:
            for k in (0.42, 0.66, 0.88):
                peg(side, z + rng.uniform(-0.4, 0.4), k + rng.uniform(-0.01, 0.01))
        for k in (0.2, 0.42, 0.63, 0.86):    # the big nails into the stem
            peg(side, ends(k)[1] - 0.9, k)
    for side, c, za, zb in ((1, 2, -20.5, -12.5), (-1, 1, 15.5, 22.0)):     # repairs: a tarred board pegged over a split
        rings = [[tuple(skin(side, z, k, o)) for k, o in ((ka, 0.0), (ka, 0.6), (kb, 0.62), (kb, 0.0))] for z in (za, (za + zb) / 2, zb) for ka, kb in ((STOPS[c] - 0.02 + 0.012 * noisy(z, side), STOPS[c + 1] - 0.045 + 0.012 * noisy(z, 4)),)]
        add(loft(f"tingle{side}", rings, m["beam"], rng, (0.75, 0.8), bevel=0.1))
        for z in (za + 0.8, zb - 0.8):
            for s in (0.18, 0.78):
                peg(side, z, lerp(STOPS[c], STOPS[c + 1] - 0.05, s), 0.6)
    add(fk.bolts("pegs", pegs, m["beam"], 0.3, 0.2, 5))
    cuts = (-1.0, -0.6, -0.18, 0.24, 0.66, 1.0)
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        rings = []
        for j in range(9):
            z = lerp(-44.6, 41.8, j / 8)
            f, y = beam(z) * FLAT + 0.2, bottom(z)
            rings.append([(a * f + 0.05, y, z), (b * f - 0.05, y, z), (b * f - 0.05, y + THICK, z), (a * f + 0.05, y + THICK, z)])
        add(loft(f"bottom{i}", rings, m["plank"], rng, (0.42, 0.5)))


def frames(m, add, rng):
    """The ribs, grown crooked, a few heads standing past the rail; the rail of two split poles a side; the beams through the strakes."""
    for side in (-1, 1):
        for i, z0 in enumerate(RIBS):
            z, low = z0 + rng.uniform(-0.4, 0.4), share(z0, 0.2)
            pts = []
            for k in (low, 0.6, 0.8, 0.97):
                p = skin(side, z + rng.uniform(-0.3, 0.3), k, -THICK - 0.7)
                pts.append(V((side * min(abs(p.x), edge(z, k)[0] - 1.1), p.y, p.z)))
            pts[0] += V((-side * 0.1, 0, 0))
            w = rng.uniform(1.4, 1.75)
            sizes = [(w * 1.15, 1.6), (w, 1.4), (w, 1.35), (w * 0.95, 1.3)]
            if z0 in HEADS:
                pts.append(pts[-1] + V((side * rng.uniform(-0.2, 0.3), rng.uniform(2.4, 3.0), rng.uniform(-0.4, 0.4))))
                sizes.append((w * 0.8, 1.0))
            add(hewn(f"rib{side}{i}", pts, sizes, m["beam"], rng, side=(0, 0, 1), rough=0.08, step=3.4))
        for z in (12.6, 18.8, 25.0):        # the bay's lashing rings
            x, y, z = ring_at(side, z)
            add(fk.bolts(f"ring_staple{side}{z}", [((x + side * 0.2, y + 0.45, z), (-side, 0, 0))], m["iron"], 0.34, 0.45, 6))
            add(ht.ring(f"ring{side}{z}", (x, y, z), (1, 0.0, 0.12), 0.58, 0.15, m["iron"], 10))
    for side in (-1, 1):
        a = [rail(side, z) for z in (-48.4, -42, -35, -27, -18, -9, -1.0, 6.0)]
        b = [rail(side, z, 1.25 * k, 0.3 * k) for z, k in ((-4.5, 1), (0.5, 1), (5.5, 0.55), (11, 0), (18, 0), (25, 0), (31.5, 0), (37.5, 0), (42.5, 0), (46.4, 0))]
        add(hewn(f"rail_a{side}", a, [(1.4, 0.9)] + [(1.9, 1.3)] * 6 + [(1.4, 0.9)], m["rail"], rng, chamfer=0.3, rough=0.07, step=4.4, shade=(0.92, 1.0)))
        add(hewn(f"rail_b{side}", b, [(1.4, 0.9)] + [(1.85, 1.25)] * 8 + [(1.4, 1.1)], m["rail"], rng, chamfer=0.3, rough=0.07, step=4.4, shade=(0.92, 1.0)))
        for z in (-3.2, 3.6):
            add(lash(f"rail_lash{side}{z}", tuple(rail(side, z, 0.62, 0.1)), (0, 0, 1), 1.55, m["cord"], 3, 0.24, 8, ((0, 1, 0), 0.68)))
    for i, (z, y, past, size) in enumerate(BEAMS):
        w = beam_end(i) + past
        pts = [(-w - 0.3, y - 0.1, z + 0.3), (-w * 0.5, y + 0.12, z), (0, y + 0.2, z - 0.15), (w * 0.5, y + 0.1, z), (w - 0.2, y - 0.05, z + 0.2)]
        add(hewn(f"beam{i}", pts, size, m["beam"], rng, side=(0, 0, 1), chamfer=0.28, rough=0.05, step=4.5, shade=(0.88, 1.0)))
        for s in (-1, 1):       # a wedge through each end, against the strakes
            x = s * (w - past + 0.45)
            add(log(f"beam{i}_peg{s}", [(x, y - 1.6, z + 0.1), (x + 0.05, y + 1.9, z - 0.1)], [0.3, 0.42], m["pole"], rng, 6))


def coil(m, add, i):
    """A line's coil hung over the beam's end, on the left."""
    z, y, past, _ = BEAMS[i]
    x = beam_end(i) + past * 0.6
    for j in range(2):
        ring = []
        for k in range(12):
            c = math.tau * k / 12
            ring.append((x + 0.46 * (j - 0.5) + 0.25 * math.sin(2 * c + j), y + 1.0 - (2.2 + 0.25 * j) * (0.5 - 0.5 * math.cos(c)) * 1.35, z + (1.4 + 0.14 * j) * math.sin(c) * (1.25 - 0.35 * math.cos(c)) + 0.2 * j))
        add(fk.sweep(f"coil{j}", ring, [(0.28 * math.cos(math.tau * k / 5), 0.28 * math.sin(math.tau * k / 5)) for k in range(5)], m["cord"], closed=True, up=(1, 0, 0)))


def boards(name, za, zb, top, mat, add, rng, thick=0.7, widths=(2.8, 4.8), short=0.15):
    """Split boards across the inside from za to zb, no two of a width, a little up and down."""
    z, i = za, 0
    while z < zb - 0.6:
        w = min(rng.uniform(*widths), zb - z)
        if zb - z - w < 1.6:
            w = zb - z
        y, warp, sl, sr = top - rng.uniform(0, 0.13), rng.uniform(-0.12, 0.12), rng.uniform(0, short), rng.uniform(0, short)
        rings = []
        for t in (-1.0, -0.35, 0.35, 1.0):
            ring = []
            for zz, yy in ((z + 0.12, y), (z + w - 0.12, y), (z + w - 0.12, y - thick), (z + 0.12, y - thick)):
                x = t * (inner(zz, top) - 0.05) + (sl if t < 0 else -sr) * (abs(t) > 0.9)
                ring.append((x, yy + warp * t * t * (1 if yy == y else 0), zz + 0.12 * noisy(t * 3, i, 7)))
            rings.append(ring)
        add(loft(f"{name}{i}", rings, mat, rng, (0.74, 1.0), bevel=0.0 if name == "floor" else 0.1))
        z, i = z + w, i + 1


def build_body(m):
    parts, rng = [], random.Random(41)
    add = parts.append
    planking(m, add, rng)
    frames(m, add, rng)
    # The sole under the boards: dark, and over the water.
    rows = [[(-inner(z, 0.05) - 0.4, 0.05, z), (0, 0.05, z), (inner(z, 0.05) + 0.4, 0.05, z)] for z in [lerp(-42, 35, i / 15) for i in range(16)]]
    add(fk.grid("bilge", rows, m["tar"], outward=(0, -80, 0)))
    boards("floor", STERN_DECK_Z, BOW_DECK_Z, FLOOR, m["sole"], add, rng, thick=0.5)
    boards("stern_deck", -45.4, STERN_DECK_Z, SEAT_TOP, m["sole"], add, rng)
    boards("bow_deck", BOW_DECK_Z, 43.0, BOW_DECK, m["sole"], add, rng)
    for name, z, top, n in (("stern_pale", STERN_DECK_Z - 2.0, 4.3, 5), ("bow_pale", BOW_DECK_Z + 1.0, 4.4, 5)):     # palings close what is stowed under the decks
        w = inner(z, 1.5)
        for i in range(n):
            if (name, i) == ("bow_pale", 2):
                continue
            x0, x1 = lerp(-w, w, i / n) + 0.1, lerp(-w, w, (i + 1) / n) - rng.uniform(0.1, 0.35)
            add(loft(f"{name}{i}", [[(x0, y, z - 0.35), (x1, y, z - 0.35 + rng.uniform(-0.1, 0.1)), (x1, y, z + 0.3), (x0, y, z + 0.3)] for y in (0.3, top + rng.uniform(-0.2, 0.3))], m["beam"], rng, (0.7, 0.9)))
    stem(m, add, rng)
    fork(m, add, rng)
    roof(m, add, rng)
    coil(m, add, 1)
    midships(m, add, rng)
    rack(m, add, rng)
    foredeck(m, add, rng)
    stern(m, add, rng)
    return parts


# --- the ends -------------------------------------------------------------------------------------------------------------------------------

def stem(m, add, rng):
    """The stem, one crooked trunk from under the bottom up past the rails, a wading bird's neck; the skull on its head, roped down over its
    dome, blue rags for its plumes; the lantern hung from the beak, over the water where it draws the fish."""
    path = [(0, -3.6, 25.0), (0, -3.1, 31.5), (0, -2.0, 37.0), (0, 0.4, 41.6), (0, 3.8, 44.4), (0, 7.6, 45.9), (0, 11.4, 46.7), (0.05, 14.2, 47.3), (0.05, 16.7, 48.5)]
    sizes = [(2.2, 1.2), (2.8, 1.9), (3.7, 3.0), (4.7, 3.9), (5.1, 4.3), (4.9, 4.1), (4.2, 3.7), (3.3, 3.2), (2.4, 2.4)]
    ob = hewn("stem", path, sizes, m["grey"], rng, chamfer=0.3, rough=0.06, step=1.8, shade=(0.88, 0.94), grain=0)
    cuts = []
    for side, y, z, long, wide, turn in ((1, 6.4, 45.6, 6.4, 0.3, 74), (1, 11.6, 46.4, 3.6, 0.2, 80), (-1, 4.6, 44.4, 5.4, 0.28, 66), (-1, 9.8, 46.6, 5.0, 0.22, 78)):      # splits along the grain
        cuts.append(fk.prism("split", (side * 2.3, y, z), (side, 0, 0), [(-long / 2, 0.04), (-long * 0.1, wide), (long / 2, 0.0), (long * 0.12, -wide * 0.7)], 0.9, m["tar"], turn=-side * turn))
    add(fk.cut(ob, *cuts, inside=m["tar"]))
    for part in SKULL.build(m["bone"], m["tar"]):
        add(part)
    # The ropes: turns round the neck, two over the dome and down to them.
    for i in range(3):
        y, w, d = 12.2 + 0.56 * i, 2.15 - 0.13 * i, 1.98 - 0.1 * i
        ring = [(w * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)), y + 0.12 * math.sin(a * 2 + i), 46.75 + 0.13 * i + d * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a))) for a in [math.tau * k / 12 for k in range(12)]]
        add(fk.sweep(f"neck_rope{i}", ring, [(0.3 * math.cos(math.tau * k / 5), 0.3 * math.sin(math.tau * k / 5)) for k in range(5)], m["cord"], closed=True))
    ht.LASHED.append(((0, 12.8, 46.9), 2.7))
    p = SKULL.point
    for i, s in enumerate((1.9, 2.55)):
        band = [(1.9, 13.3, 46.9 + i * 0.5), p(s, 2.35, -2.3), p(s, 2.92, -0.4), p(s, 2.5, 1.7), p(s, 1.2, 2.75), p(s, 0, 3.0), p(s, -1.2, 2.75), p(s, -2.5, 1.7), p(s, -2.92, -0.4), p(s, -2.35, -2.3), (-1.9, 13.3, 46.9 + i * 0.5)]
        add(cord(f"skull_rope{i}", band, m["cord"], 0.25, 5))
    for i, (x, out, long, up, wide) in enumerate(((0.35, 0.7, 11.2, 0.6, 0.85), (-0.75, -1.2, 9.4, -0.3, 0.78), (1.1, 1.9, 8.0, -1.2, 0.7))):     # its plumes, blue rags on withies tucked under the ropes
        a, c, b = SKULL.point(2.7, x * 0.7, 2.75), V(SKULL.point(0.3, x, 2.75)), V((x + out, 15.4 + up, 45.9 - long))
        spine = [a, tuple(c), tuple(c.lerp(b, 0.38) + V((0, 1.0 + up * 0.2, 0))), tuple(c.lerp(b, 0.72) + V((0, 1.0 + up * 0.2, 0))), tuple(b)]
        line, rows = [p for p, _ in ht.way(spine, 1.3)], []
        for j, p in enumerate(line):
            t = j / (len(line) - 1)
            w = wide * (0.42 + 0.58 * math.sin(math.pi * min(1.0, t * 1.12) ** 1.3) if t < 0.75 else max(0.06, (1 - t) * 3.2))
            torn = [1 + 0.45 * noisy(t * 17, i * 7, e) * (0.15 < t < 0.95) for e in (-1, 0, 1)]
            rows.append([tuple(p + V((e * w * q, -0.4 * abs(e) * w + 0.12 * noisy(t * 6, i, e), 0.5 * abs(e) * w * (t > 0.2)))) for e, q in zip((-1, 0, 1), torn)])
        add(shaded(fk.grid(f"plume{i}", rows, m["blue"], 0.12), 1.0 - 0.1 * i))
        add(cord(f"plume_withy{i}", [tuple(p + V((0, 0.06, 0))) for p in line[:-1:2]] + [tuple(line[-1])], m["pole"], 0.1, 4))
    lantern(m, add)


def lantern(m, add):
    x, y, z = LAMP
    s = 12.4
    loop = [SKULL.point(s, w, h) for h, w in ((-1.6, 0.0), (-1.3, 0.75), (0.3, 0.9), (0.85, 0.0))] + [SKULL.point(s, -0.9, 0.3), SKULL.point(s, -0.75, -1.3), SKULL.point(s, 0.0, -1.62)]
    for i, ds in enumerate((-0.25, 0.25)):
        add(cord(f"beak_rope{i}", [tuple(V(p) + V((0, 0, ds))) for p in loop], m["cord"], 0.2, 5))
    add(cord("lamp_cord", [SKULL.point(s, 0, -1.5), (x, y + 2.2, z)], m["cord"], 0.17, 5))
    add(fk.revolve("lamp_glow", (x, y - 1.3, z), (0, 1, 0), [(0.0, 0.7), (0.2, 1.05), (1.25, 1.25), (2.3, 1.0), (2.5, 0.7)], m["amber"], 10))
    add(fk.revolve("lamp_foot", (x, y - 1.75, z), (0, 1, 0), [(0.0, 0.8), (0.12, 1.25), (0.5, 1.25), (0.55, 0.9)], m["iron"], 10))
    add(fk.revolve("lamp_hood", (x, y + 1.15, z), (0, 1, 0), [(0.0, 1.05), (0.02, 1.4), (0.22, 1.42), (0.85, 0.5), (1.1, 0.42), (1.2, 0.1)], m["iron"], 10))
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        add(cord(f"lamp_rib{k}", [(x + math.cos(a) * r, y + h, z + math.sin(a) * r) for h, r in ((-1.45, 1.15), (0.0, 1.5), (1.3, 1.25))], m["iron"], 0.13, 4))


def fork(m, add, rng):
    """The stern: a natural fork of a tree laid across, let over the strakes' ends, its two arms standing past the rails, the long shaft
    swinging clear over its crotch; the boards that close the hull under it."""
    path = [(9.9, 13.7, -51.2), (9.1, 11.7, -50.3), (8.1, 9.3, -49.5), (6.8, 6.8, -48.9), (4.2, 4.7, -48.5), (0, 4.0, -48.3), (-4.1, 4.9, -48.5), (-6.7, 7.0, -48.9), (-7.7, 9.0, -49.4), (-8.0, 10.7, -49.9), (-8.6, 12.1, -50.6)]
    sizes = [(1.0, 1.0), (1.3, 1.45), (1.6, 1.8), (1.9, 2.15), (2.2, 2.4), (2.4, 2.6), (2.2, 2.4), (1.9, 2.1), (1.6, 1.75), (1.35, 1.45), (0.9, 0.95)]
    add(hewn("fork", path, sizes, m["grey"], rng, side=(0, 0, 1), chamfer=0.28, rough=0.09, step=2.1, shade=(0.82, 0.88), grain=0))
    add(log("fork_stub", [(8.4, 10.0, -49.8), (9.6, 10.9, -50.1), (10.9, 11.3, -50.0)], [0.75, 0.6, 0.45], m["grey"], rng, 7))
    for i, (ya, yb) in enumerate(((0.1, 2.3), (2.2, 4.3), (4.2, 5.8))):
        rings = []
        for t in (-1.0, -0.3, 0.4, 1.0):
            ring = []
            for y, dz in ((ya, 0.0), (yb, 0.0), (yb, 1.0), (ya, 1.0)):
                z = ends(max(0.0, share(-46, y)))[0] + 0.3 + dz
                ring.append((t * (inner(z, y) + 0.35), y + 0.08 * noisy(t * 2, i), z + 0.06 * i))
            rings.append(ring)
        add(loft(f"transom{i}", rings, m["plank"], rng, ((0.55, 0.6), (0.6, 0.68), (0.8, 0.86))[i], bevel=0.1))
    for q in (2.35, 7.3):       # each arm roped to its rail
        for ob in ht.wound(f"fork_rope{q}", path, sizes, q, 4, m["cord"], (0, 0, 1), 0.27):
            add(ob)


# --- the roof -------------------------------------------------------------------------------------------------------------------------------

def cover(name, mat, za, zb, lift, seed, shade, frayed=(0.8, 0.8), a0=ROLL, a1=None):
    """A hide from za to zb, from the roll on the left over the top and down to the right rail (or from angle a0 to a1), pulled down at the poles
    and slack between them; its ends uneven, their edges lifting."""
    at_poles = [h for h, _ in HOOPS if za + 0.4 < h < zb - 0.4]
    zs = sorted({round(z, 3) for z in [za, zb] + at_poles})
    zs = [lerp(p, q, k / n) for p, q in zip(zs, zs[1:]) for n in (max(2, round((q - p) / 2.3)),) for k in range(n)] + [zb]
    rows, cols = [], round(((a1 or 180) - a0) / 9.5)
    for j, z in enumerate(zs):
        near = min(abs(z - h) for h, _ in HOOPS)
        low = a1 or 181.5 - 13.0 * min(1.0, near / 4.2) ** 1.5
        row = []
        for i in range(cols + 1):
            a, zz, up = lerp(a0, low, i / cols), z, lift
            if j in (0, len(zs) - 1):
                cut = (1.1 * noisy(a / 18, seed * 3.1) + 0.35 * noisy(a / 6, seed) + 0.2) * (frayed[0] if j == 0 else frayed[1]) * max(0.1, min(1.0, (172 - a) / 30))
                zz += max(-1.6, min(1.1, cut)) * (1 if j == 0 else -1)
                up += 0.16
            row.append(tuple(over(zz, a, up + 0.2 * noisy(z / 3.2 + seed, a / 17, seed) + (0.3 if a > 165 else 0.0))))
        rows.append(row)
    return shaded(fk.grid(name, rows, mat, 0.36, outward=(0, 6, (za + zb) / 2)), shade)


def roof(m, add, rng):
    for i, (z, _) in enumerate(HOOPS):
        r = 0.66 if i in (0, 4) else 0.55
        add(log(f"hoop{i}", [hoop_at(z + 0.4 * noisy(a / 40, i * 5), a) for a in (-9, 0, 16, 36, 58, 90, 122, 144, 164, 180, 189)], r, m["pole"], rng, 6, step=5))
        for side, a in ((1, 0), (-1, 180)):
            p = V(hoop_at(z, a))
            add(lash(f"hoop{i}_foot{side}", (p.x + side * 0.1, sheer(z) + 1.4, z), (0, 1, 0), r + 0.2, m["cord"], 2, 0.24, 7))
    for name, a, r, ext in (("ridge", 91, 0.6, 1.2), ("purlin_l", 47, 0.5, 1.5), ("purlin_r", 134, 0.5, 0.8)):
        zs = [-35.6 - ext, -26, -15, -4, 5, 11.4 + ext]
        add(log(name, [tuple(over(z, a + 1.5 * noisy(z / 5, a), -1.3)) for z in zs], [r, r, r, r, r * 0.85, r * 0.65], m["pole"], rng, 6, step=5.5))
    add(cover("cover_aft", m["pelt"], -35.6, -21.4, 0.0, 1.3, 1.0, (1.5, 0.5)))
    add(cover("cover_mid", m["hide"], -23.6, -4.6, 0.34, 4.7, 0.98))
    add(cover("cover_fore", m["hide"], -6.4, 11.6, 0.05, 8.2, 0.9, (0.6, 1.9)))
    # A beast's whole skin thrown over the second seam, its legs down both sides; a piece of the fishers' blue sewn on where the roof wore through;
    # the lacing along the first seam.
    rows = []
    for t, w, back in ((0.0, 0.9, 0), (0.07, 1.7, 0), (0.13, 2.3, 0), (0.17, 5.6, 1.5), (0.25, 6.3, 1.7), (0.31, 5.0, 0.9), (0.37, 3.7, 0), (0.5, 3.4, 0), (0.62, 3.8, 0), (0.69, 5.6, -0.9), (0.76, 6.9, -1.8), (0.84, 6.4, -1.9), (0.89, 3.9, -0.5), (0.94, 1.9, 0), (1.0, 0.7, 0)):
        rows.append([])
        for q in (-1.0, -0.72, -0.36, 0.0, 0.36, 0.72, 1.0):
            z = lerp(5.4, -9.6, t) + back * abs(q) ** 2 + 0.3 * noisy(t * 9, q * 3, 6)
            on = lerp(0.42, 0.8, max(0.0, min(1.0, (-3.0 - z) / 1.6)))
            rows[-1].append(tuple(spread(z, q * w * (1 + 0.1 * noisy(t * 11, q, 3)) + 0.4, on + 0.07 * noisy(t * 7, q * 2, 9))))
    add(shaded(fk.grid("skin", rows, m["pale"], 0.16, outward=(0, 6, -2)), 0.95))
    add(cover("patch", m["blue"], -19.6, -15.6, 0.56, 5.5, 0.9, (0.5, 0.6), 66, 95))
    for i, (z, a) in enumerate(((-19.5, 70), (-19.7, 80), (-19.4, 90), (-15.6, 72), (-15.5, 82), (-15.7, 91), (-18.3, 65.5), (-16.8, 65.5), (-18.4, 95.5), (-16.9, 95.5))):
        d = V(over(z, a + (4 if i > 5 else 0), 0.0)) - V(over(z + (0 if i > 5 else 0.9), a - (4 if i > 5 else 0), 0.0))
        c = over(z, a, 0.95)
        add(cord(f"patch_stitch{i}", [tuple(c - d.normalized() * 0.65), tuple(c + d.normalized() * 0.65)], m["cord"], 0.16, 4))
    pts = [tuple(over(-22.4 + (0.95 if k % 2 else -0.95), 40 + 10.4 * k, 0.7)) for k in range(14)]
    add(cord("lacing", pts, m["cord"], 0.2, 4, 0.1))
    # The rolled-up side, tied under its pole.
    for name, mat, za, zb, seed in (("roll_a", m["pelt"], -35.0, -21.8, 1), ("roll_b", m["hide"], -22.8, 11.2, 2)):
        n = max(3, round((zb - za) / 3))
        pts = [tuple(over(lerp(za, zb, i / n), ROLL - 2.5 + 1.2 * noisy(i, seed), -0.1)) for i in range(n + 1)]
        add(log(name, pts, [0.85] + [1.05 * (1 + 0.14 * noisy(i * 0.9, seed)) for i in range(1, n)] + [0.85], mat, rng, 9, 0.06, step=3, shade=(0.86, 0.94)))
    for i, z in enumerate((-31.0, -20.0, -9.0, 3.4)):
        p = tuple(over(z, ROLL - 2.5, -0.1))
        add(lash(f"roll_tie{i}", p, (0, 0.02, 1), 1.22, m["cord"], 2, 0.24, 9))
        add(cord(f"roll_tail{i}", [tuple(V(p) + V((0.7, -1.1, 0))), tuple(V(p) + V((0.8, -2.0, 0.15))), tuple(V(p) + V((0.6, -3.2 - rng.random(), -0.1)))], m["cord"], 0.17, 4))
    for i, (z, _) in enumerate(HOOPS):      # the right side's ropes down to the ribs
        q = over(z, 179, 0.6)
        add(cord(f"guy{i}", [tuple(q + V((0.4, 1.0, 0))), tuple(q + V((-0.15, -0.2, 0.05))), tuple(skin(-1, z + 0.4, 0.86, 0.35)), tuple(skin(-1, z + 0.5, 0.74, 0.1))], m["cord"], 0.22, 5))


# --- what is on board -----------------------------------------------------------------------------------------------------------------------

def chest(m, add, at, w, h, long, rng):
    x, y, z = at
    out = [(-w, 0), (w, 0), (w * 1.02, h * 0.68), (w * 0.86, h * 0.88), (w * 0.45, h), (-w * 0.45, h), (-w * 0.86, h * 0.88), (-w * 1.02, h * 0.68)]
    add(loft("chest", [[(x + a, y + b, zz) for a, b in out] for zz in (z - long / 2, z, z + long / 2)], m["beam"], rng, (0.9, 1.0), bevel=0.08))
    for i, zz in enumerate((z - long * 0.36, z + long * 0.36)):
        add(loft(f"chest_band{i}", [[(x + a * 1.06, y - 0.12 + b * 1.08, q) for a, b in out] for q in (zz - 0.35, zz + 0.35)], m["iron"], rng))
    add(box("chest_lip", (x - w * 1.08, y + h * 0.62, z - long / 2 - 0.08), (x + w * 1.08, y + h * 0.7, z + long / 2 + 0.08), m["iron"], 0.04))


def midships(m, add, rng):
    """Under the roof: the thwart for two, half a log, flat side up; what a family has: a chest, a cask, a bed on the floor. An eel trap roped
    along the left quarter."""
    w = inner(THWART_Z, 4.4) + 0.1
    add(hewn("thwart", [(-w, SEAT_TOP - 0.85, THWART_Z), (0, SEAT_TOP - 0.85, THWART_Z), (w, SEAT_TOP - 0.85, THWART_Z)], (3.9, 1.6), m["sole"], rng, side=(0, 0, 1), chamfer=0.12, rough=0.025, step=5))
    for i, x in enumerate((-6.6, 6.4)):
        add(log(f"thwart_leg{i}", [(x, FLOOR - 0.1, THWART_Z), (x + 0.2, SEAT_TOP - 1.4, THWART_Z)], 1.15, m["pole"], rng, 8))
    for i, x in enumerate((-SEAT_X, SEAT_X)):
        add(shaded(box(f"pad{i}", (x - 2.2, SEAT_TOP - 0.2, THWART_Z - 1.75), (x + 2.2, SEAT_TOP + 0.18, THWART_Z + 1.8), m["pelt"], 0.14), 0.95))
    chest(m, add, (6.2, FLOOR, 1.8), 1.9, 3.6, 6.0, rng)
    for ob in ht.cask("cask", (-6.3, FLOOR, 4.6), 2.4, 5.2, (m["beam"], m["iron"]), rng):
        add(ob)
    add(log("bedroll", [(-7.2, FLOOR + 1.2, -1.2), (-6.9, FLOOR + 1.25, 1.9)], 1.25, m["cloth"], rng, 9, 0.05, shade=(0.75, 0.8)))
    a, b = (11.7, 5.3, -35.0), (12.4, 5.5, -23.4)
    for ob in ht.trap("trap", a, b, 1.55, (m["wicker"], m["withy"]), rng):
        add(ob)
    for i, z in enumerate((-32.0, -26.4)):
        t = (z - a[2]) / (b[2] - a[2])
        p, c, r = rail(1, z), V(a).lerp(V(b), t), 1.95 if i else 1.8
        ring = [(c.x + r * math.cos(w), c.y + r * math.sin(w), z + 0.15 * math.sin(2 * w)) for w in [math.tau * k / 9 for k in range(9)]]
        add(fk.sweep(f"trap_rope{i}", ring, [(0.22 * math.cos(math.tau * k / 5), 0.22 * math.sin(math.tau * k / 5)) for k in range(5)], m["cord"], closed=True))
        add(cord(f"trap_tie{i}", [(c.x - 0.4, c.y + r, z), (p.x + 0.3, p.y + 0.85, z + 0.2), (p.x - 1.0, p.y + 0.55, z + 0.3), (p.x - 1.3, p.y - 0.8, z + 0.3)], m["cord"], 0.22, 5))


def rack(m, add, rng):
    """The drying rack along the roof's right side, clear of a gun ahead of it: two crooked poles with a natural fork each on the beams' ends, a
    long pole in the forks, the net hung on it to dry and the split fish."""
    def stand(name, i, crotch, lean):
        z = BEAMS[i][0] + 0.2
        x = -(beam_end(i) + 1.2)
        y0, (cx, cy) = BEAMS[i][1] + 0.6, crotch
        add(log(name, [(x, y0, z), (x - 0.7, lerp(y0, cy, 0.35), z - 0.5 * lean), (cx + 0.3, lerp(y0, cy, 0.7), z + 0.4 * lean), (cx, cy - 0.9, z), (cx - 0.95, cy + 1.0, z - 0.5 * lean), (cx - 1.2, cy + 2.9, z - 1.5 * lean)], [0.95, 0.88, 0.8, 0.8, 0.5, 0.26], m["pole"], rng, 7, step=3))
        add(log(name + "_fork", [(cx, cy - 1.7, z), (cx + 1.0, cy + 0.3, z + 0.2 * lean), (cx + 1.3, cy + 2.2, z + 0.7 * lean)], [0.66, 0.5, 0.26], m["pole"], rng, 6))
        foot = (x - 0.15, y0 + 1.7, z - 0.1)
        add(lash(name + "_foot", foot, (0, 1, 0), 0.98, m["cord"], 3, 0.27, 9))
        s = rail(-1, z)
        add(cord(name + "_hold", [tuple(V(foot) + V((-0.8, 0.2, 0.4))), (s.x - 0.3, s.y + 1.0, z + 0.9), (s.x + 1.0, s.y + 0.2, z + 0.1), (s.x - 0.3, s.y + 0.9, z - 0.9), tuple(V(foot) + V((-0.8, -0.3, -0.4)))], m["cord"], 0.24, 5))
        return V((cx, cy, z))
    aft, fore = stand("rack_aft", 0, (-12.7, 14.9), 1), stand("rack_fore", 1, (-13.2, 16.2), -1)
    top = [(aft.x + 0.5, aft.y - 0.2, -34.5), (aft.x, aft.y + 0.35, aft.z), (-13.0, 15.5, -10.0), (fore.x, fore.y + 0.35, fore.z), (fore.x + 0.4, fore.y + 0.9, 12.6)]
    add(log("rack_top", top, [0.45, 0.6, 0.62, 0.56, 0.36], m["pole"], rng, 7))
    for i, (p, q) in enumerate(((V(top[1]), V(top[2])), (V(top[3]), V(top[4])))):
        add(lash(f"rack_tie{i}", tuple(p), tuple(q - p), 0.68, m["cord"], 4, 0.25, 8))

    line = [p for p, _ in ht.way(top, 1.5)]

    def along(z):
        return next((a.lerp(b, (z - a.z) / (b.z - a.z)) for a, b in zip(line, line[1:]) if a.z <= z <= b.z), line[-1])

    def drape(s, t):
        """The net: gathered on the pole, wider below, hanging in folds clear of the roof."""
        z = lerp(6.6, -11.4, s)
        p, fold = along(z), math.sin(math.pi * 7 * s + 0.6)
        low = 6.5 + 0.8 * (1 - math.cos(math.tau * 2 * s + 0.5)) + 2.2 * (1 - s) ** 3
        return p.x - 0.5 - 0.5 * t * (1 - t) * 4 * 0.6 + 0.55 * fold * (0.25 + 0.75 * t), lerp(p.y - 0.2, low, t), z + 0.5 * math.cos(math.pi * 7 * s) * t
    for ob in ht.net("net", drape, 13, 7, m["twine"], 0.125, up=(1, 0, 0)):
        add(ob)
    for i, s in enumerate((0.0, 0.34, 0.68, 1.0)):    # tied to the pole, a float of bark at each tie
        p = V(drape(s, 0.0))
        c = along(p.z)
        add(lash(f"net_tie{i}", tuple(c), (0, 0.02, 1), 0.66, m["cord"], 2, 0.22, 7))
        add(log(f"net_float{i}", [tuple(p + V((-0.5, -0.7, -0.9))), tuple(p + V((-0.55, -0.75, 0.9)))], 0.52, m["plank"], rng, 6))
    for i, s in enumerate((0.12, 0.38, 0.62, 0.86)):      # stones in the lower edge
        add(fk.crumple(fk.revolve(f"net_stone{i}", tuple(V(drape(s, 1.0)) + V((0, -0.75, 0))), (0, 1, 0), [(0.0, 0.25), (0.25, 0.6), (0.8, 0.62), (1.15, 0.25)], m["stone"], 7), 0.12, 0.9, i))
    for i, z in enumerate((-14.4, -17.0, -20.6, -22.8, 10.0, 11.6)):      # tied by their tails in pairs and slung over the pole
        p, r = along(z), 0.62
        add(cord(f"fish_tie{i}", [tuple(p + V((r, -0.9, 0.1))), tuple(p + V((r * 0.8, r, 0))), tuple(p + V((-r * 0.8, r, -0.1))), tuple(p + V((-r, -0.9, -0.2)))], m["cord"], 0.16, 4))
        for side in (-1, 1) if i in (0, 2, 3) else (-1,):
            add(dried_fish(f"fish{i}{side}", p + V((side * r, -0.6, 0.15 * side)), rng.uniform(-24, 24), rng.uniform(5.6, 6.9), m["dried"], rng))


def dried_fish(name, top, turn, long, mat, rng):
    """A swamp fish hung by its tail at top, its side turned that far from the boat's, split and dried: a ridge of a back, a hollow belly."""
    rings, c, s = [], math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for t, back, belly, thick in ((0.0, 0.95, 0.85, 0.1), (0.05, 0.75, 0.62, 0.12), (0.15, 0.2, 0.22, 0.2), (0.3, 0.55, 0.5, 0.3), (0.46, 1.15, 0.75, 0.38), (0.64, 0.95, 1.05, 0.42), (0.8, 0.8, 0.85, 0.45), (0.92, 0.55, 0.45, 0.36), (1.0, 0.15, 0.1, 0.12)):
        bend = 0.35 * math.sin(3 * t + turn)
        rings.append([tuple(top + V((-s * w + c * (d + bend * 0.3), -t * long, c * w + s * d + bend * 0.5))) for w, d in ((-back, 0.0), (-back * 0.45, thick), (belly * 0.55, thick * 0.7), (belly, 0.0), (belly * 0.55, -thick * 0.7), (-back * 0.45, -thick))])
    return loft(name, rings, mat, rng, (0.75, 1.0))


def foredeck(m, add, rng):
    """The bow deck: the log windlass for the grapnel in two posts, the grapnel's shank across the left rail behind it."""
    x, y, z = WINCH
    for k, side in enumerate((-1, 1)):
        px = side * 3.1
        add(hewn(f"windlass_post{k}", [(px, BOW_DECK - 0.4, z), (px * 1.02, y + 0.2, z), (px * 1.05, y + 1.9, z + 0.25 * side)], [(1.6, 1.3), (1.8, 1.3), (1.2, 0.9)], m["beam"], rng, side=(0, 0, 1), step=1.8))
        add(hewn(f"windlass_knee{k}", [(px, BOW_DECK + 0.2, z - 2.8), (px, y - 0.4, z - 0.5)], (1.0, 1.0), m["beam"], rng, side=(1, 0, 0), step=2))
    add(log("windlass_drum", [(-4.2, y, z), (0, y + 0.05, z), (4.2, y, z)], [0.75, DRUM_R, 0.75], m["pole"], rng, 9, 0.04, 3))
    add(lash("windlass_rope", (0.1, y, z), (1, 0, 0), DRUM_R + 0.05, m["cord"], 6, 0.27, 8))
    for k, a in enumerate((58, 238)):
        d = V((0, math.sin(math.radians(a)), math.cos(math.radians(a))))
        add(log(f"handspike{k}", [tuple(V((-3.9, y, z)) - d * 0.6), tuple(V((-3.9, y, z)) + d * 3.0)], [0.36, 0.27], m["pole"], rng, 6))
    # Its rope goes on through the ring to the rail, inside the shank: it shows when the grapnel is out.
    ring, hawse = V(RING), V(anchor()[0])
    add(cord("anchor_rope", [(0.8, y + DRUM_R + 0.4, z), (1.9, y + 1.45, z + 0.8), tuple(ring)], m["cord"], anchorkit.ROPE_RADIUS * ANCHOR_SCALE + 0.03, 6))
    add(cord("anchor_rope_on", [tuple(ring), tuple(ring.lerp(hawse, 0.5)), tuple(hawse)], m["cord"], 0.11, 5))
    # The notch it lies in, two stubs on the rail.
    for dz in (-0.75, 0.75):
        p = rail(1, RING[2] + dz)
        add(log(f"notch{dz}", [(p.x, p.y, p.z), (p.x + 0.1, p.y + 1.7, p.z + dz * 0.2)], [0.42, 0.34], m["pole"], rng, 6))


def anchor():
    """The grapnel lying across the left rail, its tines hooked over it: its hawse on the rail's outer edge, its turn and its ring's place."""
    a = math.radians(ANCHOR_DIP)
    way = V((math.cos(a), -math.sin(a), 0))
    return tuple(V(RING) + way * 3.6), anchorkit.frame((math.sin(a), math.cos(a), 0.0), -way), RING


def stern(m, add, rng):
    """The helmsman's deck: a stump for a post, on it the cradle the engine stands on, behind that the drive's box, the long shaft out of it bound
    to a sapling, the tiller a crooked branch round the helmsman's right side to their hand. All on the post is the long-tail (tail_*), a part
    of its own that swings about the upright through PIVOT, the engine and the screw with it."""
    hx, hz = HELM
    add(shaded(box("helm_mat", (hx - 2.5, SEAT_TOP - 0.2, hz - 1.9), (hx + 2.5, SEAT_TOP + 0.06, hz + 1.5), m["pelt"], 0.08), 1.0))
    for i, x in enumerate((hx - 1.9, hx + 1.9)):        # its back, a board on two stakes
        add(hewn(f"back_stake{i}", [(x, SEAT_TOP - 0.3, hz - 2.95), (x + 0.1 * (i - 0.5), 10.2, hz - 3.3)], (0.9, 0.7), m["beam"], rng, step=3))
    add(hewn("back_board", [(hx - 2.7, 8.7, hz - 2.55), (hx, 8.85, hz - 2.6), (hx + 2.7, 8.75, hz - 2.5)], (0.55, 2.3), m["sole"], rng, side=(0, 0, 1), chamfer=0.2, rough=0.05, step=2.7))
    px, py, pz = PIVOT
    add(log("post", [(0.2, 0.4, pz), (-0.1, 4.0, pz), (0, py - 0.35, pz)], [2.0, 1.9, 1.75], m["beam"], rng, 9, 0.05, 2))
    add(fk.revolve("post_band", (0, py - 1.5, pz), (0, 1, 0), [(0.0, 1.5), (0.0, 2.05), (0.9, 2.03), (0.9, 1.5)], m["iron"], 12, caps=False))
    for k, (dx, dz) in enumerate(((2.9, 1.8), (-3.0, 1.4), (0.3, -3.2))):
        add(hewn(f"post_knee{k}", [(dx, SEAT_TOP - 0.1, pz + dz), (dx * 0.42, SEAT_TOP + 0.95, pz + dz * 0.42)], (1.1, 1.1), m["beam"], rng, side=(1, 0, 0.3), step=2))
    # The cradle: two bearers on an iron plate, two boards across them for the engine's feet, roped down.
    ex, ey, ez = ENGINE
    add(fk.revolve("tail_plate", (0, py - 0.4, pz), (0, 1, 0), [(0.0, 1.9), (0.0, 2.3), (0.36, 2.3), (0.4, 1.9)], m["iron"], 12))
    for side in (-1, 1):
        add(hewn(f"tail_bearer{side}", [(side * 1.5, ey - 0.75, ez - 8.8), (side * 1.55, ey - 0.75, ez - 2), (side * 1.5, ey - 0.7, ez + 5.4)], [(1.1, 0.9), (1.25, 0.95), (1.05, 0.8)], m["beam"], rng, chamfer=0.25, step=3.5, shade=(0.9, 1.0)))
    for i, (z, w) in enumerate(((ez - 2.0, 2.7), (ez + 1.5, 2.6))):
        add(hewn(f"tail_board{i}", [(-w, ey - 0.27, z), (0, ey - 0.27, z + 0.1), (w, ey - 0.27, z)], (1.75, 0.54), m["sole"], rng, side=(0, 0, 1), chamfer=0.15, rough=0.02, step=3))
        for side in (-1, 1):
            add(cord(f"tail_tie{i}{side}", [(side * 1.5 + dx, y, z + dz) for dx, y, dz in ((-0.75, ey - 1.1, -0.95), (-0.55, ey + 0.1, -0.4), (0.55, ey + 0.1, 0.4), (0.75, ey - 1.1, 0.95), (0.7, ey - 1.1, -0.95), (0.5, ey + 0.13, -0.4), (-0.5, ey + 0.13, 0.4), (-0.7, ey - 1.1, 0.95))], m["cord"], 0.17, 4))
    # The drive: an iron-bound block whose shaft takes any engine's end, the long shaft out behind.
    add(hewn("tail_box", [(0, ey + 1.35, ez - 8.5), (0, ey + 1.4, ez - 7.2), (0, ey + 1.35, ez - 5.9)], [(2.4, 3.1), (2.7, 3.6), (2.6, 3.4)], m["beam"], rng, chamfer=0.2, rough=0.03, step=1.3))
    for i, z in enumerate((ez - 8.0, ez - 6.5)):
        add(box(f"tail_band{i}", (-1.45, ey - 0.42, z - 0.32), (1.45, ey + 3.28, z + 0.32), m["iron"], 0.12))
    add(fk.revolve("tail_coupling", (0, ey + 2.3, ez - 6.0), (0, 0, 1), [(0.0, 1.0), (0.3, 0.98), (0.35, 0.55), (1.2, 0.5), (1.25, 0.72), (1.7, 0.72), (1.75, 0.36), (3.1, 0.36)], m["steel"], 10))
    s0, s1 = V(SHAFT_START), V(SHAFT_END)
    down = (s1 - s0).normalized()
    add(fk.revolve("tail_gland", tuple(s0 - down * 1.0), tuple(down), [(0.0, 1.15), (1.0, 1.1), (1.7, 0.75), (2.2, 0.55)], m["iron"], 10))
    add(fk.pipe("tail_shaft", [SHAFT_START, SHAFT_END], 0.36, m["steel"], sides=8))
    below = V((0, -math.cos(SHAFT_RAKE), math.sin(SHAFT_RAKE)))
    add(log("tail_spar", [tuple(s0 + below * 1.15 - down * 0.4), tuple(s0.lerp(s1, 0.3) + below * 1.05), tuple(s0.lerp(s1, 0.6) + below * 0.95), tuple(s0.lerp(s1, 0.9) + below * 0.75)], [0.85, 0.78, 0.64, 0.42], m["pole"], rng, 7))
    for k, (t, r) in enumerate(((0.16, 1.18), (0.5, 1.05), (0.84, 0.82))):
        add(lash(f"tail_bind{k}", tuple(s0.lerp(s1, t) + below * 0.45), tuple(down), r, m["cord"], 3, 0.27, 9))
    # A strap from the shaft down before the screw and under it, clear of its blades.
    ox = SHAFT_END[2] + 64.0
    for name, w, corners in (("tail_skeg", 0.16, ((-0.1, -60.1), (-1.3, -61.6), (-5.1, -63.1), (-5.28, -62.3))), ("tail_skeg_foot", 0.22, ((-4.95, -62.5), (-4.98, -64.9), (-5.28, -65.0), (-5.34, -62.4)))):
        add(hull(name, [(x, y, z + ox) for x in (-w, w) for y, z in corners], m["iron"], 0.05))
    add(log("tail_tiller", [(-2.25, ey - 0.95, ez - 0.6), (-2.3, ey - 0.8, ez + 3.6), (-2.45, ey + 0.1, ez + 6.6), (-2.65, 9.7, ez + 10.0), (-2.2, 10.1, ez + 12.4), (-0.4, 9.7, ez + 14.3), (2.1, 8.9, ez + 15.0), (3.4, 8.45, ez + 15.1)], [0.62, 0.64, 0.56, 0.48, 0.45, 0.41, 0.36, 0.32], m["pole"], rng, 7, step=2.2))
    add(lash("tail_tiller_lash", (-1.95, ey - 0.8, ez + 3.6), (0, 0.05, 1), 1.05, m["cord"], 3, 0.24, 9, ((0, 1, 0), 0.72)))
    add(lash("tail_grip", (2.3, 8.84, ez + 15.0), (1, -0.32, 0.06), 0.36, m["cord"], 5, 0.2, 7))
    # Out of the long-tail's way: the fuel can beaten out of plate, the tank's filler with its hose up to the post.
    can = fk.revolve("can", (-4.75, SEAT_TOP, -43.1), (0, 1, 0), [(h * 0.85, r * 0.78) for h, r in ((0.0, 1.5), (0.1, 1.6), (1.3, 1.55), (1.4, 1.68), (1.6, 1.68), (1.7, 1.55), (3.2, 1.6), (3.5, 1.35), (3.9, 0.45), (4.4, 0.45))], m["iron"], 11)
    add(fk.crumple(can, 0.16, 1.6, 3))
    add(fk.revolve("filler", (-5.6, SEAT_TOP - 0.1, -33.4), (0, 1, 0), [(0.0, 1.0), (0.25, 1.0), (0.3, 0.62), (0.9, 0.62), (0.95, 0.85), (1.35, 0.85), (1.45, 0.5)], m["steel"], 10))
    add(cord("hose", [(-5.0, SEAT_TOP + 0.35, -33.6), (-3.6, SEAT_TOP + 0.3, -35.6), (-2.4, SEAT_TOP + 0.4, -38.4), (-1.75, 6.2, -40.2)], m["tar"], 0.24, 6, 1.0))


def build_bearers(m):
    """What an aero engine hangs between on the cradle, having no feet: two posts, the lugs on its case's sides pinned to them, on a sill roped down."""
    parts, rng, (x, y, z) = [], random.Random(3), LUGS
    parts.append(hewn("lug_sill", [(-2.3, y + 0.05, z), (0, y + 0.05, z), (2.3, y + 0.05, z)], (0.95, 0.65), m["beam"], rng, side=(0, 0, 1), step=2.3))
    for s in (-1, 1):
        parts.append(hewn(f"lug_post{s}", [(s * 1.66, y - 0.3, z), (s * 1.7, y + 1.4, z + 0.04), (s * 1.6, y + 3.35, z)], [(0.9, 0.95), (0.8, 0.85), (0.72, 0.7)], m["sole"], rng, step=1.8, rough=0.03))
        parts.append(fk.bolts(f"lug_pin{s}", [((s * 1.98, y + 2.7, z), (s, 0, 0))], m["iron"], 0.27, 0.24, 6))
        parts.append(lash(f"lug_lash{s}", (s * 1.62, y + 0.15, z), (0, 1, 0), 0.62, m["cord"], 3, 0.18, 8))
    return parts


# --- the files ------------------------------------------------------------------------------------------------------------------------------

BLEACHED = {"Plank": 1.0, "Rail": 0.6, "Beam": 0.7, "Grey": 0.9, "Cord": 0.6, "Pole": 0.4}


def dirt(p, name="MadBeep"):
    """The dirt on the boat (a vertex colour factor, 1 clean): uneven all over; timber wet and dark outside toward the water; darker round the
    lashings; the hides bleached on top and greasy down their sides; the bone browned on its underside."""
    x, y, z = p
    k = 0.92 + 0.17 * noise.noise(V((x / 7, y / 5, z / 9)))
    if name not in ("Cord", "Twine", "Iron", "Steel", "Amber", "Bone"):
        for c, r in ht.LASHED:
            d = math.dist(p, c) / r
            if d < 1.5:
                k *= 0.58 + 0.42 * max(0.0, min(1.0, (d - 0.7) / 0.8))
    if name in BLEACHED and abs(z) < 50 and abs(x) > inner(max(-46, min(45, z)), y) - 0.2:
        wet = 1 - max(0.0, min(1.0, (y - WATER - 0.3 + 0.8 * noise.noise(V((z / 4, side_of(x), 2)))) / 2.6))
        k *= 1 - 0.36 * wet * BLEACHED[name]
    if name in ("Hide", "Pelt", "PaleHide"):
        k *= 0.74 + 0.3 * max(0.0, min(1.0, (y - 8) / 8)) + 0.12 * noise.noise(V((x / 3.5, 5, z / 5)))
    if name == "Bone":
        k *= 0.8 + 0.24 * max(0.0, min(1.0, (y - 13.6) / 4.0)) + 0.1 * noise.noise(V((x / 1.5, y / 1.5, z / 2.5)))
    return k


def side_of(x):
    return 1.0 if x > 0 else -1.0


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepHeron"
    own = dict(looks(), amber=materials()["amber"])
    used, objects, fast = [], {}, "--fast" in ARGS
    only = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else ()
    if not only:
        parts = build_body(own)
        if "--stats" in ARGS:
            import collections
            import re
            import bpy
            graph, count = bpy.context.evaluated_depsgraph_get(), collections.Counter()
            for ob in parts:
                me = ob.evaluated_get(graph).to_mesh()
                count[re.sub(r"[-\d].*$", "", ob.name)] += sum(len(f.vertices) - 2 for f in me.polygons)
            print("STATS", count.most_common(60))
        tail = join("tail", taken(parts, "tail_"))
        bearers = objects["bearers"] = join("bearers", build_bearers(own))
        for name, ob, origin in (("tail", tail, PIVOT), ("bearers", bearers, LUGS)):
            bake_vertex_ao(ob)
            used += export_part(ob, prefix, os.path.join(OUT_DIR, f"madbeep_heron_{name}.mesh"), origin, dirt)
        body = objects["body"] = join("body", parts)
        bake_vertex_ao(body)
        used += export_tiled(body, prefix, os.path.join(OUT_DIR, "madbeep_heron_body.mesh"), dirt)
        print("TRIANGLES", len(body.data.loop_triangles), len(tail.data.loop_triangles))
    lashed = len(ht.LASHED)
    fits = {"seats": heron_fits.build_seats, "cargo": heron_fits.build_cargo, "turret": heron_fits.build_turret,
            "armour_scrap": heron_fits.build_scrap, "armour_plates": heron_fits.build_plates}
    for name, build in fits.items():
        if fast or only and name not in only:
            continue
        del ht.LASHED[lashed:]
        ob = objects[name] = join(name, build(own))
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_heron_{name}.mesh"), dirt)
        print("TRIANGLES", name, len(ob.data.loop_triangles))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_heron.material"), prefix, used + (list(own.values()) if fast or only else []), OUT_DIR)
    print(f"Heron: engine {ENGINE}, pivot {PIVOT}, screw {tuple(round(c, 2) for c in SCREW)}, rake {math.degrees(SHAFT_RAKE):.2f}")
    hawse, turn, ring = anchor()
    anchorkit.report("Heron", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)
    if PICTURE:
        picture([body, tail], PICTURE)
    if PREVIEW:
        show_tints({k: v for k, v in own.items() if k != "amber"})
        cam = render_setup(WATER)
        for name, ob in objects.items():
            ob.hide_render = name != "body"
        render(cam, PREVIEW, views(2.4), target=(0, 4, 0))


main()
