"""Builds the Goby in Blender (headless) and writes the game meshes: a 5.5 m flat-bottomed skiff of iron from the barge yard, a fast scout. Riveted
plates in three strakes with round corners at the stern, a rubbing strake along their upper lap and a fat rolled rim; what is left of a pale paint
on the upper strake, tar on the lowest, a line of it over the water; boards for a floor, held down by iron straps, and a plated foredeck with a lantern
on a bent pipe and a winch for the grapnel; a console of the same plate on the driver's side, a bench for two behind it, frames of thick pipe to hold
on to, and an outboard in a cast bracket on the transom: a bed for any light engine over a leg with the screw.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/goby/build.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]
        [--icons <dir>]

The lines and most measures are boat.py's, the plates and the ways they are joined plate.py's, what goes into the bay kits.py's, the armour
armour.py's; the tools (Mould: rivets, turned parts, pipes) and the way the dust and the wet lie on it (weather) bargekit.py's. Drawn with tiled
textures (the game's own, the plate and the wood of textures.py; ambient occlusion and dirt in the vertex colours). Writes madbeep_goby_body.mesh, the
attachments' madbeep_goby_seats.mesh (a second bench ahead of the console), madbeep_goby_cargo.mesh and madbeep_goby_turret.mesh (the gun's mount with its
gunner's seat), the armour's madbeep_goby_armour_scrap.mesh, the outboard's madbeep_goby_motor.mesh (its bed, drive case and leg, its origin on its swivel,
MOTOR: the fitted engine's own mesh stands on the bed), what an engine without feet stands on there (madbeep_goby_bearers.mesh under an aero engine,
madbeep_goby_cradle.mesh under the inline-four, their origin on the bed), and madbeep_goby.material. The grapnel is build_anchors.py's mesh, drawn by the game
in its roller (anchor(): its hawse and stowed pose, printed); --preview renders it there (-anchor). The screw is the fitted item's mesh
(build_propellers.py), drawn turning on the gearcase (SCREW) and swung with the motor; --preview also renders the motor hard over each way and the screw
(-helm-*). --picture draws the stock engine from its mesh in the mod folder: build_engines.py's come first.

Geometry is in the game's vehicle space (units of 10 cm; x across, -x the driver's side, y up, z forward, origin at the physics box's middle): the box is
18 by 6 by 55, floating 2 deep with two aboard and their gear, so the water is at WATER, y -1, a hand under the floor (FLOOR, y 0): it stays under that
with four aboard or a full bay too, or it would show inside. The benches' cushions' tops are at SEAT_TOP, their middles at BENCH_Z (the stock one) and
FRONT_BENCH_Z (the attachment's); Goby.cs's seats are 4.5 under and 1.5 behind those.
"""
import math
import os
import random
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common import formkit as fk  # noqa: E402
from common.blendkit import B, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, hull, join, picture, reset, write_tiled_materials  # noqa: E402
from common.boatkit import fitted_screw, materials, render, render_helm, render_setup, show_tints, taken, views  # noqa: E402
from kits import bargekit as bk  # noqa: E402
from kits.bargekit import Frame, rrect  # noqa: E402
from parts.boats import anchorkit  # noqa: E402
from vehicles.goby import armour  # noqa: E402
from vehicles.goby import boat as gb  # noqa: E402
from vehicles.goby import kits  # noqa: E402
from vehicles.goby.boat import (ANCHOR_SCALE, BED, BENCH_Z, BOW, CONSOLE_BACK, CONSOLE_FRONT, CONSOLE_TOP, CONSOLE_X, FLOOR, FOREDECK, FOREDECK_Z,  # noqa: E402
                                FRONT_BENCH_Z, HULL, LAMP, MOTOR, PAD, SCREW, SCREW_RADIUS, SEAT_TOP, SEAT_X, STERN, TOP, WATER, WINCH, anchor, share)
from vehicles.goby.plate import (CHEEK, FRAMES, LAP, LOW, MIDDLE, PLATE, STRIPS, UPPER, Iron, along, foot, half, lap, length, looks, row_of, shell, shown,  # noqa: E402
                                 spot, stops, strap)


def build_hull(m, add):
    """The hull: three strakes a side of riveted lengths that turn the stern's corners, the transom between them, the bottom; the rubbing strake and the
    rolled rim round it all, both let into the outboard's bracket; the frames inside."""
    x = Iron("hull")
    skin, tarred, iron = m["skin"], m["tarred"], m["rim"]
    at = lambda *zs: [along(z) for z in zs]  # noqa: E731
    seams = {(1, "low"): at(-15.4, -4.2, 7.0, 17.4), (-1, "low"): at(-14.0, -2.6, 8.4, 18.2), (1, "mid"): at(-19.6, -9.0, 2.2, 13.2), (-1, "mid"): at(-18.0, -7.4, 3.6, 14.2),
             (1, "up"): at(-14.4, -3.4, 7.8, 18.4), (-1, "up"): at(-12.6, -1.6, 9.2, 19.4)}
    paint = {1: (0, 1, 0, 0, 1), -1: (1, 0, 0, 1, 0)}
    levels = lambda ks, n: [ks[0] + (ks[1] - ks[0]) * i / n for i in range(n + 1)]  # noqa: E731
    for side in (1, -1):
        for course, ks, out, first in (("low", LOW, 0.0, 0.77), ("mid", MIDDLE, LAP, 0.72), ("up", UPPER, 0.0, 0.77)):
            cuts = [first, *seams[side, course], 5.0]
            for j, (a, b) in enumerate(zip(cuts, cuts[1:])):
                gap = 0.0012
                mat = tarred if course == "low" else skin
                strip = STRIPS[paint[side][j]] if course == "up" else STRIPS[3]
                tones = {"low": [0.8, 0.95, 1.0], "mid": [0.98, 1.0, 0.94], "up": [0.95, 1.02, 0.92]}[course]
                length(x, side, a + (gap if j else 0.0), b - (gap if b < 5 else 0.0), levels(ks, 2), out, mat, strip, tones, (STRIPS[1 + j % 2 if course == "up" else 3], skin, 1.0),
                       lapped={"low": (0, 0.5, 1), "mid": (1, 0.5, 0), "up": (0, 0, 0)}[course])
            for p in cuts[1:-1]:
                k0, k1 = {"low": (0.02, 0.263 + lap(p)), "mid": (0.285 + lap(p), 0.565), "up": (0.65, 0.935)}[course]
                strap(x, side, p, k0, k1, out, tarred if course == "low" else iron, rivets=3 if course == "low" else 4)
        row_of(x, side, 0.80, 5.0, 0.292, LAP, skin, lapped=1)
        row_of(x, side, 0.80, 5.0, 0.692, 0.0, skin, 1.35, skip=seams[side, "up"])
    # The transom, in the plane of the lowest and the upper strake.
    for ks, mat, strip, inner in (((LOW[0], LOW[1] + lap(0)), tarred, STRIPS[3], 2), ((0.312 + lap(0), 0.60), skin, STRIPS[2], 2), ((0.603, 0.985), skin, STRIPS[1], 2)):
        pts = [[(-1, 0.77), (-1, 0.38), (1, 0.0), (1, 0.38), (1, 0.77)], levels(ks, 2)]
        face, back = ([[spot(p, k, o, s)[0] for k in pts[1]] for s, p in pts[0]] for o in (0.0, -PLATE))
        shell(x, face, back, mat, strip, None, None, (STRIPS[inner], skin, 0.9))
    for side in (1, -1):
        strap(x, side, 0.77, 0.675, 0.935, 0.0, iron)
    # The bottom, a little deeper along its middle, its edge out past the sides'.
    x.new()
    rows = []
    for p in (1.0, *stops(1.0, 4.0)[1:-1], 4.0):
        e = spot(p, 0.0, 0.12)[0]
        rows.append([Vector((e.x * u, e.y - HULL.vee * (1 - abs(u)) - 0.02, e.z)) for u in (1, 0.5, 0, -0.5, -1)])
    up = Vector((0, 0.2, 0))
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            x.face([a[i], a[i + 1], b[i + 1], b[i]], tarred, None, 0.85, (0, -1, 0))
            x.face([p + up for p in (a[i], a[i + 1], b[i + 1], b[i])], tarred, None, 0.85, (0, 1, 0))
        for i, s in ((0, 1), (4, -1)):
            x.face([a[i], b[i], b[i] + up, a[i] + up], tarred, None, 1.1, (s, 0, 0))
    for r, way in ((rows[0], -1), (rows[-1], 1)):       # turned up over the transom's and the bow's foot, level across
        lip = [Vector((p.x, r[0].y + up.y, p.z)) for p in r]
        for i in range(4):
            x.face([r[i], r[i + 1], lip[i + 1], lip[i]], tarred, None, 1.1, (0, 0, way))
            x.face([lip[i], lip[i + 1], lip[i + 1] - Vector((0, 0, 0.2 * way)), lip[i] - Vector((0, 0, 0.2 * way))], tarred, None, 1.1, (0, 1, 0))
    keel = [Vector((0, HULL.bottom(z) - HULL.vee - 0.12, z)) for z in (STERN + 0.4, -12.0, 4.0, 10.0, 15.0, 20.0, BOW - 1.2)]
    x.loft([[c + Vector((u, v, 0)) for u, v in ((0.3, -0.16), (0.3, 0.16), (-0.3, 0.16), (-0.3, -0.16))] for c in keel], tarred, tones=[1.2] * len(keel))
    # The rubbing strake, half round, its middle worn bright; the rim.
    round_ = [(1, p) for p in stops(0.36, 5.0)] + [(-1, p) for p in stops(5.0, 0.36)[1:]]
    middle = (UPPER[0] + MIDDLE[1]) / 2
    ring = []
    for s, p in round_:
        c, _ = spot(p, middle, 0.0, s)
        n = spot(p, middle, 1.0, s)[0] - c
        ring.append([c + n * o + Vector((0, y, 0)) for o, y in ((-0.05, -0.36), (0.3, -0.32), (0.5, -0.13), (0.5, 0.11), (0.3, 0.29), (-0.05, 0.33))])
    for i, (mat, tone) in enumerate(((iron, 0.8), (iron, 1.0), (m["worn"], 1.0), (iron, 1.1), (iron, 1.0))):
        x.new()
        run = 0.0
        for a, b in zip(ring, ring[1:]):
            d = (b[2] - a[2]).length
            uv = [(0.04 * i + 0.02, run / 14), (0.04 * i + 0.06, run / 14), (0.04 * i + 0.06, (run + d) / 14), (0.04 * i + 0.02, (run + d) / 14)]
            x.face([a[i], a[i + 1], b[i + 1], b[i]], mat, uv, tone, (a[i] + a[i + 1]) / 2 - (a[0] + a[5]) / 2)
            run += d
    x.piece += 1
    for a, b in zip(ring, ring[1:]):            # its back, or one would see out through the seams
        x.face([a[0], a[5], b[5], b[0]], iron, None, 0.5, (a[0] + a[5]) / 2 - (a[2] + a[3]) / 2)
    ring = []
    for s, p in round_:
        c, _ = spot(p, 1.0, 0.05, s)
        n = spot(p, 1.0, 1.05, s)[0] - c
        ring.append([c + n * (0.44 * math.cos(a)) + Vector((0, 0.44 * math.sin(a) - 0.03, 0)) for a in (math.tau * i / 10 for i in range(10))])
    x.loft(ring, iron, side=[1.05, 1.2, 1.35, 1.35, 1.15, 0.95, 0.85, 0.8, 0.8, 0.95])
    # The frames: angle irons from under the floor to the rim.
    for z, foot in (*((z, FLOOR - 0.1) for z in FRAMES), (19.4, FOREDECK - 0.1)):
        for side in (1, -1):
            (a, n), (b, _) = (spot(along(z), k, -0.4, side) for k in (share(z, foot), 0.95))
            x.bar(a, b, 0.14, 0.62, iron, n, tones=[0.9, 1.1])
            a, b = (spot(along(z), k, -0.74, side)[0] + Vector((0, 0, 0.2)) for k in (share(z, foot), 0.95))
            x.bar(a, b, 0.54, 0.14, iron, n, tones=[0.95, 1.2])
    add(x.done())


def decks(m, add, rng):
    """The floor of boards across, held down by two iron straps along it and by an iron edge along the sides; the foredeck of three plates lapped over
    each other, its after edge rolled down over the bulkhead."""
    n = 17
    za, zb = STERN + 0.24, FOREDECK_Z + 0.1
    cuts = [za + (zb - za) * i / n + (rng.uniform(-0.2, 0.2) if 0 < i < n else 0.0) for i in range(n + 1)]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        a, b, top = a + 0.03, b - 0.03, FLOOR - rng.uniform(0.0, 0.06)
        wa, wb = half(a, FLOOR, -0.08), half(b, FLOOR, -0.08)
        rows = [[(k * wa, top, a), (k * wb, top, b), (k * wb, top - 0.45, b), (k * wa, top - 0.45, a)] for k in (-1, -1 / 3, 1 / 3, 1)]
        add(gb.board(f"floor{i}", rows, m["floor"], rng, 0.07, (0.80, 1.0)))
    x, iron = Iron("deck_irons"), m["rim"]
    # What the boards lie on, or the water would show between them.
    under = [(z, half(z, FLOOR - 0.5, -0.1)) for z in (za - 0.1, za + 0.3, za + 0.9, za + 1.7, -14.0, 0.0, 5.0, 10.0, zb)]
    for (a, wa), (b, wb) in zip(under, under[1:]):
        x.face([(-wa, FLOOR - 0.5, a), (wa, FLOOR - 0.5, a), (wb, FLOOR - 0.5, b), (-wb, FLOOR - 0.5, b)], m["tarred"], None, 0.6, (0, 1, 0))
    for u in (-2.3, 2.3):
        x.bar((u, FLOOR + 0.02, za + 0.7), (u, FLOOR + 0.02, zb - 0.3), 0.8, 0.14, iron, tones=[1.05, 1.05])
        for i in range(17):
            x.rivet((u, FLOOR + 0.09, (cuts[i] + cuts[i + 1]) / 2), (0, 1, 0), iron, 0.17, 1.2)
    # The edge along the sides and the transom.
    places = [(s, p) for s, p in [(-1, p) for p in stops(along(zb), 0.0)] + [(1, p) for p in stops(0.0, along(zb))[1:]]]
    k = lambda p: share(spot(p, 0.5)[0].z, FLOOR + 0.05)  # noqa: E731
    top = [[spot(p, k(p), o, s)[0] for o in (-0.16, -0.72)] for s, p in places]
    x.new()
    for a, b in zip(top, top[1:]):
        d = Vector((0, 0.1, 0))
        x.face([a[0] + d, a[1] + d, b[1] + d, b[0] + d], iron, None, 1.0, (0, 1, 0))
        x.face([a[1] + d, a[1] - d, b[1] - d, b[1] + d], iron, None, 1.2, a[1] - a[0])
    # The foredeck.
    lines = (FOREDECK_Z - 0.35, FOREDECK_Z + 4.1, FOREDECK_Z + 8.7, BOW - 0.35)
    for i, (a, b) in enumerate(zip(lines, lines[1:])):
        lift = 0.0 if i % 2 else 0.12
        a, b = a - (0.0 if i % 2 or not i else 0.3), b + (0.0 if i % 2 else 0.3 if i < 2 else 0.0)
        ends = [(-half(z, FOREDECK, -0.1), half(z, FOREDECK, -0.1)) for z in (a, b)]
        face, back = ([[Vector((l + (r - l) * u, FOREDECK - 0.12 + lift - o, z)) for z, (l, r) in zip((a, b), ends)] for u in (0, 0.25, 0.5, 0.75, 1)] for o in (0.0, 0.2))
        shell(x, face, back, m["skin"], STRIPS[(3, 2, 3)[i]], [1.04, 1.04])
        for z in ((a + 0.3, b - 0.3) if not i % 2 else ()):
            if FOREDECK_Z < z < BOW - 1.5:
                w = half(z, FOREDECK, -0.75)
                for q in range(11):
                    x.rivet((w * (q / 5 - 1), FOREDECK, z), (0, 1, 0), m["skin"], 0.14, 1.2)
        if i < 2:           # along the sides
            for q in range(3):
                for s in (-1, 1):
                    z = lines[i] + (lines[i + 1] - lines[i]) * (q + 0.5) / 3
                    x.rivet((s * half(z, FOREDECK, -0.5), FOREDECK - 0.12 + lift, z), (0, 1, 0), m["skin"], 0.14, 1.2)
    z, w = FOREDECK_Z - 0.35, half(FOREDECK_Z, FOREDECK, -0.1)
    x.loft([[(u, FOREDECK - 0.26 + 0.27 * math.sin(a), z + 0.27 * math.cos(a)) for a in (math.tau * i / 8 for i in range(8))] for u in (-w, w)], iron, tones=[1.1, 1.1])
    # The bulkhead under it, two angle irons down it.
    w = half(FOREDECK_Z, 1.0, -0.1)
    face, back = ([[Vector((u * w, y, FOREDECK_Z + o)) for y in (FLOOR - 0.1, 1.2, FOREDECK - 0.2)] for u in (-1, -0.5, 0, 0.5, 1)] for o in (0.0, 0.2))
    shell(x, face, back, m["skin"], STRIPS[2], [0.85, 0.95, 0.9])
    for u in (-3.2, 3.2):
        x.bar((u, FLOOR + 0.1, FOREDECK_Z - 0.2), (u, FOREDECK - 0.4, FOREDECK_Z - 0.2), 0.16, 0.5, iron, (0, 0, 1), tones=[0.9, 1.0])
    add(x.done())


# --- amidships ------------------------------------------------------------------------------------------------------------------------------

def frames(m, add):
    """What one holds on to: the frame over the console and the passenger's, of thick pipe on bolted flanges."""
    x, r, mat = Iron("holds"), 0.26, m["pipe"]
    x0, x1 = CONSOLE_X - 2.5, CONSOLE_X + 2.5
    a, b = (CONSOLE_TOP + 0.12, CONSOLE_FRONT - 0.75), (CONSOLE_TOP + 4.16, CONSOLE_FRONT - 1.45)
    x.pipe([(x0, *a), (x0, *b), (x1, *b), (x1, *a)], r, mat, 9, 1.0, 5, tones=[1.0, 1.0])
    x.pipe([(CONSOLE_X, *a), (CONSOLE_X, *b)], r * 0.85, mat, 8)
    for u in (x0, CONSOLE_X, x1):
        foot(x, (u, a[0] - 0.02, a[1]), (0, 1, 0), r, mat)
    a, b, c = (FLOOR + 0.05, CONSOLE_FRONT - 0.6), (5.6, CONSOLE_BACK + 0.6), (1.2, 6.0)
    x.pipe([(c[0], *a), (c[0], *b), (c[1], *b), (c[1], *a)], r, mat, 9, 1.0, 5, tones=[1.0, 1.0])
    for u in c:
        foot(x, (u, FLOOR, a[1]), (0, 1, 0), r, mat)
    add(x.done())


def console(m, add, rng):
    """The console: a box of two courses of the hull's plate bent round its corners, on a skirt bolted to the floor, a door in its back; over it a thick
    lid with a rolled lip, sloping down to the helmsman."""
    x, skin, iron = Iron("console"), m["skin"], m["rim"]
    zm, w, d = (CONSOLE_BACK + CONSOLE_FRONT) / 2, 6.0, CONSOLE_FRONT - CONSOLE_BACK
    kink = round(CONSOLE_BACK + 1.25, 4)        # where the top begins to slope

    def at(grow, y, r=0.7):
        """The console's outline that much larger, y high (or as high as y says for each z), with a point at the kink on either side."""
        line, out = [(CONSOLE_X + u, zm - v) for u, v in rrect(w + 2 * grow, d + 2 * grow, r + grow, 3)], []
        for (px, pz), (qx, qz) in zip(line, line[1:] + line[:1]):
            out.append((px, pz))
            if (pz - kink) * (qz - kink) < 0:
                out.append((px, kink))
        return [Vector((px, y(pz) if callable(y) else y, pz)) for px, pz in out]

    def course(y0, y1, grow, strip, tones):
        rows = [at(grow, y) for y in (y0, y1)]
        n = len(rows[0])
        face = [[rows[0][i % n], rows[0][i % n].lerp(rows[1][i % n], 0.5), rows[1][i % n]] for i in range(n + 1)]
        inner = [at(grow - 0.16, y) for y in (y0, y1)]
        back = [[inner[0][i % n], inner[0][i % n].lerp(inner[1][i % n], 0.5), inner[1][i % n]] for i in range(n + 1)]
        shell(x, face, back, skin, strip, tones, ends=False)
    course(FLOOR + 0.1, 3.3, 0.0, STRIPS[3], [0.85, 1.0, 1.0])
    course(3.0, lambda z: gb.console_top(z) - 0.02, 0.13, STRIPS[0], [0.95, 1.0, 0.98])
    x.loft([at(0.34, FLOOR - 0.02), at(0.34, FLOOR + 0.16), at(0.06, FLOOR + 0.2), at(-0.04, FLOOR + 0.55)], iron, (False, False), tones=[0.9, 1.15, 1.1, 0.9])
    outline = [Vector((CONSOLE_X + u, 0, zm - v)) for u, v in rrect(w, d, 0.7, 3)]
    for i, p in enumerate(outline):             # along the straight parts between the corners
        q = outline[(i + 1) % len(outline)]
        long = (q - p).length
        if long > 1.0:
            n = (q - p).normalized().cross(Vector((0, 1, 0)))
            n = n if n.dot(p - Vector((CONSOLE_X, 0, zm))) > 0 else -n
            for k in range(round(long / 1.1)):
                c = p.lerp(q, (k + 0.5) / round(long / 1.1))
                x.rivet(c + n * 0.13 + Vector((0, 3.18, 0)), n, skin, 0.13, 1.3)
                if k % 2 == 0:
                    x.bolt(c + n * 0.21 + Vector((0, 0.18, 0)), (0, 1, 0), iron, 0.13, 0.1, 1.4)
    # The lid: its top follows the slope, its lip rolled down all round.
    slope = lambda up: lambda z: gb.console_top(max(z, CONSOLE_BACK - 0.05)) + up  # noqa: E731
    rings = [at(0.17, slope(-0.34)), at(0.30, slope(-0.24)), at(0.30, slope(0.02)), at(0.2, slope(0.12)), at(0.02, slope(0.14))]
    x.loft(rings, iron, (False, False), tones=[0.8, 1.0, 1.2, 1.35, 1.2])
    top = sorted(rings[-1], key=lambda p: p.z)
    zs = sorted({round(p.z, 4) for p in top})
    wide = {z: max(p.x - CONSOLE_X for p in top if abs(p.z - z) < 1e-3) for z in zs}
    x.new()
    for a, b in zip(zs, zs[1:]):
        ya, yb = slope(0.14)(a), slope(0.14)(b)
        x.face([(CONSOLE_X - wide[a], ya, a), (CONSOLE_X + wide[a], ya, a), (CONSOLE_X + wide[b], yb, b), (CONSOLE_X - wide[b], yb, b)], iron, None, 1.1, (0, 1, 0))
    # The door behind, on two hinges, a bow to pull it by.
    f = Frame((CONSOLE_X + 0.2, 1.75, CONSOLE_BACK - 0.0), "-z")
    x.rect(f, 3.7, 2.1, [(-0.02, 0.0), (0.12, 0.0), (0.16, -0.05)], iron, 0.3, 2, tones=[0.8, 1.1, 1.2])
    for v in (-0.6, 0.6):
        x.turned(f.p(-1.95, v - 0.25, 0.1), (0, 1, 0), [(0, 0.11), (0.5, 0.11)], iron, 7)
    x.pipe([f.p(1.35, -0.3, 0.12), f.p(1.35, -0.3, 0.4), f.p(1.35, 0.35, 0.4), f.p(1.35, 0.35, 0.12)], 0.07, m["bare"], 5, 0.12)
    add(x.done())
    gb.console_gear(add, m["cast"], m["bare"], m["timber"], m["dial"])
    gb.wheel(add, m["cast"], m["bare"], m["pad"], CONSOLE_BACK - 0.1, 0.16)


def settle(m, add, rng, z=BENCH_Z):
    """The bench for two, its cushion's middle at z: a plate from side to side, its front edge rolled, on brackets on the sides and a plated foot in the
    middle; its back a long plate hung from a frame of thick pipe; black leather pads."""
    x, skin, iron, pipe_ = Iron("bench"), m["skin"], m["rim"], m["pipe"]
    y = SEAT_TOP - 0.42
    wide = lambda at: half(at, y, -PLATE - 0.02)  # noqa: E731
    # The seat, bent from one plate.
    path = [(y - 0.62, z + 1.72), (y - 0.66, z + 1.96), (y - 0.36, z + 2.14), (y - 0.06, z + 2.02), (y, z + 1.76), (y, z - 0.1), (y, z - 1.9), (y + 0.10, z - 2.08), (y + 0.42, z - 2.16)]
    under = []
    for i, (a, b) in enumerate(path):
        (a0, b0), (a1, b1) = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        k = 0.15 / math.hypot(a1 - a0, b1 - b0)
        under.append((a + (b1 - b0) * k, b - (a1 - a0) * k))
    face, back = ([[Vector((u * wide(p[1]), *p)) for p in line] for u in (-1, -0.5, 0, 0.5, 1)] for line in (path, under))
    shell(x, face, back, skin, STRIPS[2], [0.8, 0.9, 1.15, 1.2, 1.1, 1.0, 1.0, 1.1, 1.2])
    # What it stands on.
    for s in (-1, 1):
        x.loft([[(s * wide(z + k * 1.7), y - 0.16, z + k * 1.7), (s * wide(z + k * 1.7) - s * 1.3, y - 0.16, z + k * 1.7), (s * wide(z + k * 1.7) - s * 1.3, y - 0.3, z + k * 1.7),
                 (s * wide(z + k * 1.7) - s * 0.7, y - 1.86, z + k * 1.5), (s * wide(z + k * 1.7) - s * 0.42, y - 1.86, z + k * 1.5)] for k in (-1, 1)], iron, tones=[1.0, 1.0])
    f = Frame((0, FLOOR, z), "+y", (0, 0, 1))
    x.rect(f, 1.1, 2.7, [(-0.02, 0.32), (0.14, 0.32), (0.2, 0.02), (y - 0.15, 0.0)], iron, 0.3, 2, (False, False), tones=[0.9, 1.15, 0.95, 0.95])
    for u in (-0.72, 0.72):
        for v in (-0.9, 0.9):
            x.bolt(f.p(u, v, 0.14), (0, 1, 0), iron, 0.12, 0.1, 1.4)
    # The back's frame and its plate, rolled over the frame's top.
    x0, base, head, r = wide(z) - 0.52, (y + 0.02, z - 1.62), (SEAT_TOP + 3.12, z - 2.86), 0.27
    lean = (head[1] - base[1]) / (head[0] - base[0])
    on = lambda yy, o=0.0: (yy, base[1] + (yy - base[0]) * lean + o)  # noqa: E731
    x.pipe([(-x0, *base), (-x0, *head), (x0, *head), (x0, *base)], r, pipe_, 9, 1.0, 5, tones=[1.0, 1.0])
    x.pipe([(0, *base), (0, *head)], r * 0.85, pipe_, 8)
    for u in (-x0, 0, x0):
        foot(x, (u, y, base[1]), (0, 1, 0), r, pipe_)
    ya, yb = SEAT_TOP + 0.95, SEAT_TOP + 2.92
    rows = [on(ya, r + 0.02), on((ya + yb) / 2, r + 0.02), on(yb, r + 0.02)]
    face = [[Vector((u * (x0 + 0.32), p[0], p[1] + 0.14)) for p in rows] for u in (-1, -0.5, 0, 0.5, 1)]
    back = [[p - Vector((0, 0, 0.14)) for p in row] for row in face]
    shell(x, face, back, skin, STRIPS[1], [1.0, 1.0, 1.0], None, (STRIPS[1], skin, 1.0))
    for u in (-x0, -x0 / 2, 0, x0 / 2, x0):
        for yy in (ya + 0.2, yb - 0.2):
            x.rivet((u, *on(yy, r + 0.16)), (0, 0.1, 1), skin, 0.13, 1.3)
            x.rivet((u, *on(yy, r - 0.0)), (0, -0.1, -1), skin, 0.13, 1.3)
    add(x.done())
    for k, u in enumerate((-SEAT_X, SEAT_X)):
        add(gb.quilt(f"cushion{k}", lambda s, t_, h, u=u: (u - 3.1 + 6.2 * s, y + 0.02 + (SEAT_TOP + 0.08 - y) * h, z - 1.42 + 3.2 * t_), (6.2, 3.2), 2, 1, m["pad"], rng, seam=0.22))

        def lean_on(s, t_, h, u=u):
            yy = SEAT_TOP + 1.12 + 1.62 * t_
            return (u - 2.95 + 5.9 * s, *on(yy, r + 0.18 + 0.34 * h))
        add(gb.quilt(f"backpad{k}", lean_on, (5.9, 1.62), 2, 1, m["pad"], rng, seam=0.22))


# --- the stern ------------------------------------------------------------------------------------------------------------------------------

def outboard(m, add, rng):
    """The outboard: a bracket cast in one, two cheeks over the transom's top with a plate between them outside and a timber pad inside, a hand screw
    through each; the swivel in its two lugs; the steering, the bed, the chain case and the leg are boat.py's."""
    _, _, pz = MOTOR
    x, iron, bare = Iron("bracket"), m["cast"], m["bare"]
    add(gb.grained(fk.bar("motorpad", (0, FLOOR - 0.2, PAD - 0.5), (0, TOP - 0.2, PAD - 0.5), 4.6, 0.6, m["timber"], up=(0, 0, 1), edge=0.1), rng))
    for s in (-1, 1):
        a, b = s * CHEEK[0], s * CHEEK[1]
        outer = [(0.35, STERN + 0.1), (0.35, STERN - 0.2), (2.0, STERN - 0.42), (3.4, STERN - 0.62), (3.4, STERN + 0.1)]
        over = [(3.38, STERN - 0.62), (4.12, STERN - 0.62), (4.42, STERN - 0.34), (4.44, PAD - 0.2), (4.2, PAD + 0.16), (3.38, PAD + 0.26)]
        inner = [(3.4, PAD - 0.22), (3.4, PAD + 0.26), (1.7, PAD + 0.26), (1.4, PAD + 0.12), (1.4, PAD - 0.22)]
        for part in (outer, over, inner):
            x.loft([[(u, y, z) for y, z in part] for u in (a, b)], iron, tones=[1.0, 1.0])
        for y in (0.8, 2.2):
            x.bolt((s * 2.0, y, STERN - 0.24 - 0.1 * y), (0, 0, -1), bare, 0.2, 0.14)
        gb.hand_screw(add, s, s * 2.0, iron, bare)
    x.box(Frame((0, 2.02, STERN + 0.05), "-z"), 3.2, 3.6, 0.24, iron, 0.06)
    for q, (ya, yb) in enumerate(((0.75, 1.1), (3.1, 3.45))):
        add(hull(f"swivel_lug{q}", [(u, y, z) for y in (ya, yb) for u, z in ((-1.1, STERN - 0.1), (1.1, STERN - 0.1), (-0.5, pz), (0.5, pz))], iron, 0.05))
    add(fk.revolve("swivel", (0, 0.45, pz), (0, 1, 0), [(0.0, 0.3), (0.0, 0.44), (3.05, 0.44), (3.05, 0.3)], iron, 12))
    add(x.done())
    gb.steering(add, iron, bare, m["cord"])
    gb.bed(add, iron, bare)
    gb.chain_case(add, iron, bare)
    gb.leg(add, iron, bare)


# The fuel's drum: over the place of the tank that comes fitted (Goby.cs's right one), beside a frame that it is strapped to; how high and how wide it is.
DRUM, DRUM_HIGH, DRUM_R = (-5.35, FRAMES[1] - 0.5), 3.15, 1.26


def fuel_drum(m, add):
    """The fuel's drum: riveted up its side, two hoops rolled into it, on two flats, strapped to the frame beside it."""
    x, mat, iron = Iron("drum"), m["skin"], m["rim"]
    (px, pz), h, r = DRUM, DRUM_HIGH, DRUM_R
    n = 14
    ring = lambda y, q: [Vector((px + q * math.sin(math.tau * i / n), y, pz + q * math.cos(math.tau * i / n))) for i in range(n)]  # noqa: E731
    foot_ = FLOOR + 0.12
    prof = [(0.0, r), (0.62, r), (0.72, r + 0.1), (0.86, r + 0.1), (0.96, r), (2.0, r), (2.1, r + 0.1), (2.24, r + 0.1), (2.34, r), (h, r)]
    face = [[ring(foot_ + y, q)[i % n] for y, q in prof] for i in range(n + 1)]
    back = [[Vector((px, p.y, pz)).lerp(p, 0.9) for p in row] for row in face]
    shell(x, face, back, mat, STRIPS[1], [0.9, 1.0, 1.0, 1.2, 1.0, 1.0, 1.0, 1.2, 1.0, 1.05], ends=False)
    x.turned((px, foot_, pz), "+y", [(h - 0.18, r - 0.1), (h + 0.02, r - 0.08), (h + 0.06, r + 0.02), (h - 0.05, r + 0.05), (h - 0.16, r)], iron, n, (False, False), tones=[0.85, 1.2, 1.35, 1.1, 0.8])
    x.new().face([p + Vector((0, h - 0.18, 0)) for p in ring(foot_, r - 0.1)], mat, None, 0.95, (0, 1, 0))
    for u in (-0.75, 0.75):
        x.bar((px + u, FLOOR + 0.06, pz - 1.45), (px + u, FLOOR + 0.06, pz + 1.45), 0.4, 0.14, iron, tones=[1.0, 1.0])
    x.turned((px - 0.3, foot_ + h - 0.2, pz - 0.65), "+y", [(0, 0.36), (0.3, 0.36), (0.32, 0.26), (0.5, 0.26), (0.55, 0.16)], m["bare"], 8, (False, True), tones=[0.8, 1.1, 0.9, 1.1, 1.1])
    # Its strap.
    y = foot_ + 1.45
    a, b = ring(y - 0.16, r + 0.05), ring(y + 0.16, r + 0.05)
    x.new()
    for i in range(n):
        k = (i + 1) % n
        x.face([a[i], a[k], b[k], b[i]], iron, None, 1.15, a[i] - Vector((px, y, pz)))
        for e, s in ((a, -1), (b, 1)):
            c = Vector((px, e[i].y, pz))
            x.face([e[i], e[k], c.lerp(e[k], 0.95), c.lerp(e[i], 0.95)], iron, None, 1.1, (0, s, 0))
    x.bar((px - r, y, pz + 0.45), (-half(pz + 0.5, y, -0.6), y, pz + 0.5), 0.3, 0.12, iron, tones=[1.0, 1.0])
    add(x.done())


def fuel_line(m, add):
    """The hose from the drum's cap to the engine: to the side and along it under the rim, held by clips, over the frame there, round the stern's corner and
    over the bracket into the bed, so near the swivel that it stays in it with the helm hard over."""
    x, (px, pz), y = Iron("clips"), DRUM, 3.22
    at = lambda p, out: spot(p, share(spot(p, 0.9)[0].z, y), out, -1)  # noqa: E731
    beside, over, z = -PLATE - 0.13, -0.94, FRAMES[0] + 0.2
    way = [(along(z + 1.6), beside), (along(z + 0.7), beside), (along(z), over), (along(z - 0.7), beside), (2.0, beside), (1.75, beside), (1.5, beside), (1.25, beside), (1.0, beside), (0.72, beside)]
    path = [(px - 0.3, DRUM_HIGH + 0.35, pz - 0.65), (px - 0.32, DRUM_HIGH + 0.95, pz - 0.72), (px - 0.75, DRUM_HIGH + 1.2, pz - 1.15), (px - 1.65, DRUM_HIGH + 0.7, pz - 1.9)]
    path += [tuple(at(*w)[0]) for w in way] + [(-3.4, 3.75, -26.7), (-2.4, 4.4, -26.5), (-1.3, 4.8, -27.0), (-0.75, 5.4, -27.3)]
    add(fk.pipe("fuel_line", gb.smooth_path(path, 2), 0.11, m["pad"], bend=0.05, sides=6, steps=1))
    for p, out in (way[0], way[2], way[4], way[6], way[8]):
        c, n = at(p, out - 0.02)
        x.bar(c + Vector((0, 0.27, 0)), c - Vector((0, 0.27, 0)), 0.3, 0.3, m["rim"], n, tones=[1.15, 1.15])
    add(x.done())


# --- the bow --------------------------------------------------------------------------------------------------------------------------------

def gooseneck(m, add):
    """The lantern's pipe, bent over like a ventilator's, on a flange with two webs."""
    x, (_, ly, lz), mat = Iron("gooseneck"), LAMP, m["pipe"]
    z, r = lz - 2.2, 0.27
    path = [Vector(p) for p in gb.smooth_path([(0, FOREDECK, z), (0, FOREDECK + 2.6, z), (0, ly + 1.35, z), (0, ly + 2.2, z + 0.16), (0, ly + 2.82, z + 0.72), (0, ly + 2.92, z + 1.45), (0, ly + 2.55, z + 2.03), (0, ly + 2.05, z + 2.2)], 3)]
    x.loft(bk._sweep(path, [r * min(1.0, 0.75 + 0.05 * (len(path) - 1 - i)) for i in range(len(path))], 9)[0], mat)
    foot(x, (0, FOREDECK, z), (0, 1, 0), r + 0.12, mat, 4, 0.8)
    for s in (-1, 1):
        x.loft([[(u, FOREDECK + 0.1, z + s * 0.62), (u, FOREDECK + 0.1, z + s * 0.2), (u, FOREDECK + 1.15, z + s * 0.2)] for u in (-0.07, 0.07)], mat, tones=[1.1, 1.1])
    add(x.done())


def bitts(m, add, rng):
    """The two bitts a line is made fast on, on one plate riveted to the deck, a line belayed round them."""
    x, iron, y = Iron("bitts"), m["rim"], FOREDECK
    zs = (19.1, 20.9)
    x.box(Frame((0, y - 0.07, sum(zs) / 2), "+y", "+z"), 1.25, 3.3, 0.21, iron, 0.04)
    for z in zs:
        x.turned((0, y + 0.12, z), "+y", [(0, 0.52), (0.08, 0.5), (0.14, 0.4), (0.86, 0.4), (0.92, 0.54), (1.06, 0.56), (1.14, 0.44)], iron, 12, (False, True), tones=[0.9, 1.1, 0.9, 1.0, 1.2, 1.35, 1.3])
    for u in (-0.46, 0.46):
        for v in (-1.4, 0.0, 1.4):
            x.rivet((u, y + 0.14, sum(zs) / 2 + v), (0, 1, 0), iron, 0.14, 1.3)
    add(x.done())
    for z in zs:
        for q in range(3):
            add(gb.ring(f"bitt_turn{z}{q}", (0, y + 0.4 + 0.19 * q, z), (rng.uniform(-0.06, 0.06), 1, rng.uniform(-0.06, 0.06)), 0.5, 0.1, m["cord"], 12, 5))
    for q, s in enumerate((-1, 1)):
        add(fk.pipe(f"bitt_cross{q}", [(s * 0.5, y + 0.44 + 0.2 * q, zs[0] + 0.15), (-s * 0.5, y + 0.5 + 0.2 * q, zs[1] - 0.15)], 0.1, m["cord"], sides=5))


def winch(m, add):
    """The grapnel's winch: two plate cheeks with round heads on a bed plate, the drum between them (boat.py's); and the roller on the bow, on a block
    cast to the rim."""
    x, iron = Iron("winch"), m["cast"]
    px, y, z = WINCH
    x.box(Frame((px, FOREDECK - 0.02, z), "+y", "+z"), 2.3, 2.3, 0.18, iron, 0.05)
    for s in (-1, 1):
        shape = [(FOREDECK + 0.1, 0.95), (FOREDECK + 0.5, 0.9), (y, 0.56)] + [(y + 0.56 * math.sin(a), 0.56 * math.cos(a)) for a in (math.pi * q / 6 for q in range(1, 6))] + [(y, -0.56), (FOREDECK + 0.5, -0.9), (FOREDECK + 0.1, -0.95)]
        x.loft([[(px + s * 0.66 + d, a, z + b) for a, b in shape] for d in (-0.1, 0.1)], iron, tones=[1.05, 1.05])
        x.box(Frame((px + s * 0.88, FOREDECK + 0.14, z), "+y", "+z"), 0.44, 1.8, 0.14, iron, 0.03)
        for v in (-0.65, 0.65):
            x.bolt((px + s * 0.93, FOREDECK + 0.28, z + v), (0, 1, 0), m["bare"], 0.13, 0.1)
        x.turned((px + s * 0.72, y, z), (s, 0, 0), [(0, 0.32), (0.16, 0.3), (0.2, 0.12)], m["bare"], 10, (False, True), tones=[0.9, 1.1, 1.1])
    # The plate across the bow under the rim, and the roller's block.
    top, w = HULL.sheer(BOW) - 0.3, lambda z: half(z, HULL.sheer(BOW) - 0.3, -0.12)  # noqa: E731
    pts = [(-w(25.2), 25.2), (-w(26.6), 26.6), (-w(27.3), 27.3), (w(27.3), 27.3), (w(26.6), 26.6), (w(25.2), 25.2), (w(25.2) - 0.7, 25.2), (1.3, 26.1), (-1.3, 26.1), (-w(25.2) + 0.7, 25.2)]
    x.new()
    for a, b, c, d in ((0, 1, 8, 9), (1, 2, 7, 8), (2, 3, 7, 7), (3, 4, 7, 7), (4, 5, 6, 7), (1, 2, 8, 8)):
        q = [pts[i] for i in dict.fromkeys((a, b, c, d))]
        if (a, b) == (1, 2) and c == 7:
            q = [pts[2], pts[3], pts[7], pts[8]]
        elif (a, b) == (2, 3):
            continue
        for up, yy in ((1, top), (-1, top - 0.16)):
            x.face([(u, yy, v) for u, v in q], m["rim"], None, 1.1, (0, up, 0))
    for a, b in zip(pts[5:], pts[6:] + pts[:1]):
        x.face([(a[0], top, a[1]), (b[0], top, b[1]), (b[0], top - 0.16, b[1]), (a[0], top - 0.16, a[1])], m["rim"], None, 1.25, (0, 0, -1))
    cap = HULL.sheer(BOW) + 0.40
    x.box(Frame((gb.ROLLER[0], top - 0.02, BOW - 0.75), "+y", "+z"), 1.3, 0.9, cap - top, iron, 0.05)
    add(x.done())
    gb.winding(add, iron, m["bare"], m["timber"], m["timber"], m["cord"])
    gb.roller(add, iron, m["bare"], m["timber"], m["cord"], cap)


def tow_ring(m, add):
    """The towing ring on the bow, under the rubbing strake, its eye through a plate riveted on the middle strake."""
    x, z = Iron("tow"), BOW + LAP
    x.rect(Frame((0, 1.93, z - 0.06), "+z"), 1.5, 1.1, [(0, 0), (0.19, 0), (0.23, -0.04)], m["rim"], 0.3, 2, tones=[0.8, 1.05, 1.15])
    for u in (-0.55, 0.55):
        for v in (-0.35, 0.35):
            x.rivet((u, 1.95 + v, z + 0.15), (0, 0, 1), m["rim"], 0.13, 1.3)
    add(x.done())
    add(gb.ring("tow_eye", (0, 2.05, z + 0.2), (0, 1, 0), 0.24, 0.11, m["cast"], 10, 6))
    add(gb.ring("tow", (0, 1.53, z + 0.4), (1, 0, 0), 0.52, 0.13, m["bare"], 14, 6))


def build_body(m):
    rng = random.Random(4)
    bk.reseed(4)
    parts = []
    add = parts.append
    build_hull(m, add)
    decks(m, add, rng)
    console(m, add, rng)
    settle(m, add, rng)
    frames(m, add)
    outboard(m, add, rng)
    fuel_drum(m, add)
    gb.coil(add, "coil", (5.2, FLOOR, -22.6), 1.5, 0.19, m["cord"], rng, -1)
    gooseneck(m, add)
    gb.lamp(add, m["cast"], m["amber"])
    bitts(m, add, rng)
    winch(m, add)
    tow_ring(m, add)
    gb.roll(add, "sail", (-2.9, FOREDECK + 0.62, 16.0), (2.9, FOREDECK + 0.62, 16.1), 0.62, m["sail"], m["cord"], rng)
    fuel_line(m, add)
    return gb.settled(parts, ("Cast", "Bare"))


# --- the attachments, the armour ------------------------------------------------------------------------------------------------------------

def seats(m):
    """The attachment's bench ahead of the console: the stock one's like."""
    parts = []
    bk.reseed(9)
    settle(m, parts.append, random.Random(9), FRONT_BENCH_Z)
    return parts


# The meshes of what is fitted, and what makes them.
FITS = {"seats": seats, "cargo": kits.cargo, "turret": kits.turret, "armour_scrap": armour.scrap}


def written(ob, prefix, name, weather, origin=(0, 0, 0)):
    """Bakes and writes ob as madbeep_goby_<name>.mesh with bargekit's tones and weather, its origin on a game point. Returns the materials used."""
    bake_vertex_ao(ob)
    shift = B(origin)
    ob.data.transform(Matrix.Translation(-shift))
    try:
        return bk.export(ob, prefix, os.path.join(OUT_DIR, f"madbeep_goby_{name}.mesh"), lambda p, n, mat: weather(tuple(a + b for a, b in zip(p, origin)), n, mat))
    finally:
        ob.data.transform(Matrix.Translation(shift))


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepGoby"
    m = dict(looks(), amber=materials()["amber"])
    shown(m.values())
    # The dust, and the oil at the drum's cap and under the engine.
    weather = bk._weather(WATER - 1.0, 2.0, 3.0, (), ((DRUM[0] - 0.25, 3.2, DRUM[1] - 0.7, 1.5), (0.0, BED - 0.6, -28.6, 2.4)))
    parts = build_body(m)
    # The parts that swing or stand on the outboard, each with its own origin.
    motor, body = join("motor", taken(parts, "motor_"), 50), join("body", parts, 50)
    used = written(motor, prefix, "motor", weather, MOTOR) + written(body, prefix, "body", weather)
    for name, build in (("bearers", gb.bearers), ("cradle", gb.cradle)):
        ob = join(name, gb.settled(build(m["cast"], m["bare"]), ("Cast", "Bare")), 50)
        used += written(ob, prefix, name, lambda p, n, mat: (0.95, 0.95, 0.95))
        ob.hide_render = True
    dust, fits = bk._weather(WATER - 1.0, 2.0, 3.0, (), ()), {}
    for name, build in FITS.items():
        ob = fits[name] = join(name, gb.settled(build(m), ("Cast", "Bare")), 50)
        used += written(ob, prefix, name, dust)
        ob.hide_render = True
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_goby.material"), prefix, used, OUT_DIR)
    hawse, turn, ring = anchor()
    anchorkit.report("Goby", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)

    if PICTURE:
        picture([body, motor, gb.stock_engine("twin2", -0.15, m["cast"])], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        render(cam, PREVIEW, views(1.5))
        for name, ob in fits.items():
            ob.hide_render = False
            render(cam, PREVIEW, [(f"-{name}", (22, 30, 30))])
            ob.hide_render = True
        grapnel = anchorkit.show_stowed("grapnel", anchorkit.materials(), turn, ring, ANCHOR_SCALE)
        render(cam, PREVIEW, [("-anchor", (16, 12, 40)), ("-anchor-deck", (-6, 14, 14))], target=(2, 4, 25))
        grapnel.hide_render = True
        screw = fitted_screw("stock", SCREW, SCREW_RADIUS)
        render_helm(cam, PREVIEW, [(motor, motor.matrix_world.copy(), MOTOR, None), (screw, screw.matrix_world.copy(), MOTOR, SCREW)],
                    (14, -12, -52), (0, 0, -29))


main()
