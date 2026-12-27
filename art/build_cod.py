"""Builds the Cod in Blender (headless) and writes the game meshes: a 9 m plank sampan, a common workhorse, patched with what wrecks gave.
Upswept square ends; round the bow a forged plate with a hawse slot in its right side, an ancient crane's hook for a stem (the lantern hangs
from it) and the grapnel's heavy geared winch behind it; amidships one great hide over a wreck's hoops above a thwart for two, down to the
gunwale on the right and rolled up on the left, the front hoop bare; one curved piece of an ancient skin hung over the right flank by iron
dogs, higher than the gunwale; on the left flank the top strakes gone between bare ribs, where the nets come in, and a wreck's tank slung
from the quarter for fuel; at the stern the helmsman's deck with a long-tail on a post: a bed for any light engine, the long shaft over the
transom and the tiller round the helmsman to their hands.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_cod.py -- <textures dir> <out dir> [--preview <png>] [--picture <png>]

Drawn with boatkit and formkit (the game's building textures tiled, ambient occlusion and grime in the vertex colours). Writes
madbeep_cod_body.mesh; the attachments, standing in the bay ahead of the bare hoop: madbeep_cod_seats.mesh (two thwarts for four),
madbeep_cod_cargo.mesh (crates, casks and sacks under a net) and madbeep_cod_turret.mesh (a timber pedestal for any gun and its gunner's
stool); the armour: madbeep_cod_armour_scrap.mesh (a few boards and two sheets on what is there) and madbeep_cod_armour_plates.mesh (a
fitted row along both sides, the shelter closed); the long-tail's madbeep_cod_tail.mesh (its bed, gearbox, shaft and tiller, its origin on
the post, PIVOT: the fitted engine's own mesh stands there) and madbeep_cod_bearers.mesh (what an engine without feet stands on there, its
origin on the bed); and madbeep_cod.material. The screw is the fitted item's mesh (build_propellers.py), drawn turning on the shaft's end
(SCREW) and swung with the long-tail; --preview also renders it swung hard over each way (-helm-*). The grapnel is build_anchors.py's mesh
drawn at ANCHOR_SCALE, drawn by the game in its roller (anchor(): its hawse and stowed pose, printed); --preview renders it there (-anchor).
--picture draws the stock engine from its mesh in the mod folder: build_engines.py's come first.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the box is 24 by 8
by 90, floating 3.5 deep, so the water is at y -0.5 (the floor is over it with a full load too, or the water would show inside). The floor's
top is at FLOOR; whoever sits has their feet on it and their seat's top at SEAT_TOP: the helmsman on the stern deck's edge (HELM_Z), two on
the thwart under the hide (THWART_Z), the attachment's on its thwarts (ROWS) or its stool (GUNNER_Z, the turret's foot at TURRET).
MadBeepMod's seats are 4.5 under and 1.5 behind those.
"""
import math
import os
import random
import sys

import bmesh
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anchorkit  # noqa: E402
import formkit as fk  # noqa: E402
import ogre_mesh  # noqa: E402
from blendkit import (B, OUT_DIR, PICTURE, PREVIEW, bake_vertex_ao, box, cylinder, export_tiled, hull, join, mesh_object, mod_file, picture,
                      reset, tiled_material, tube, write_tiled_materials)
from boatkit import Hull, crate, ease, export_part, fitted_screw, materials, render, render_helm, render_setup, show_tints, taken, views

STERN, BOW, BOTTOM, WATER = -45.0, 45.0, -4.0, -0.5
FLOOR, SEAT_TOP = 0.6, 5.1
# The stern deck (the helmsman sits on its front edge) and the bow deck.
STERN_DECK_Z, BOW_DECK, BOW_DECK_Z = -28.0, 6.5, 30.0
HELM_Z, THWART_Z, ROWS, SEAT_X = -29.5, -12.0, (15.0, 23.0), 4.5
# The shelter's hoops (z, half width over the gunwales, top, lean along z at the top); the last one is bare.
HOOPS = ((-20.6, 9.9, 18.7, -0.5), (-13.2, 10.4, 19.3, 0.2), (-5.6, 10.6, 18.9, -0.2), (1.8, 10.4, 19.4, 0.3), (9.4, 10.1, 19.8, 0.9))
HOOP_BASE, HOOP_ROUND = 8.0, 2.6
# The pedestal attachment: the stool's middle, and the gun's foot on the pedestal's head.
GUNNER_Z, TURRET = 24.9, (0.0, 8.9, 19.9)
# The lashing rings in the bay's floor.
LASHINGS = tuple((x, z) for z in (11.6, 27.4) for x in (-6.4, 6.4))
# The lantern's middle, under the stem's hook: MadBeepMod's light.
LAMP = (0.0, 13.2, 43.0)
# The long-tail's bed on the stern deck, its top: what the engine stands on and, upright through it, what all of it swings about (MadBeepMod's
# CodPivot), and the gearbox behind the engine: its front face from there (each engine is moved along the bed until its driving end meets it).
PIVOT, GEARBOX = (0.0, 8.95, -40.0), -3.55
# The long shaft from the gearbox down into the water, the screw's hub on its line just past its end and its blades' length (the stock
# small one's: MadBeepMod's screw slot), and how far the shaft dips aft (radians).
SHAFT_START, SHAFT_END = (0.0, PIVOT[1] + 1.5, PIVOT[2] - 5.2), (0.0, -3.0, STERN - 19.0)
SHAFT_RAKE = math.atan2(SHAFT_START[1] - SHAFT_END[1], SHAFT_START[2] - SHAFT_END[2])
SCREW, SCREW_RADIUS = (0.0, SHAFT_END[1] - 0.2 * math.sin(SHAFT_RAKE), SHAFT_END[2] - 0.2 * math.cos(SHAFT_RAKE)), 1.5
# The share of the rudder's angle the long-tail swings by: with it the tiller passes the helmsman even hard over (MadBeepMod's).
TAIL_SHARE = 0.35
# The tiller's cross bar, where the driving pose has its hands (build_poses.WHEEL at 10 and 2 o'clock over the helmsman's seat point).
GRIP = (0.6 + 9.0 + 0.77, HELM_Z - 1.5 + 4.76)
# The grapnel (anchorkit's, ANCHOR_SCALE) on the port side of the bow, clear of the stem: its rope from a geared winch on the bow deck
# (WINCH, the drum's middle) over a roller on a bracket on the bow's top (ROLLER, its radius), the grapnel stowed in the roller, its shank
# over it and its tines out past the bow (anchorkit.over_roller), held in by the rope.
ANCHOR_SCALE, ANCHOR_X = 1.4, 3.0
WINCH, DRUM_R, ROLLER, ROLLER_R = (ANCHOR_X, 9.5, 36.4), 1.15, (ANCHOR_X, 10.95, 45.3), 0.55
# The left flank's gap: the strakes from GAP_K up (shares of the side's height) are gone from GAP[0] to GAP[1].
GAP, GAP_K = (10.5, 27.5), 0.6
# The fuel tank slung from the left quarter: its axis' ends and its radius (MadBeepMod's tank slot is at its middle).
TANK, TANK_R = ((8.75, 3.6, -42.8), (11.35, 3.4, -28.0)), 1.85

HULL = Hull(
    STERN, BOW,
    beam=lambda z: 12.0 - 5.0 * ease((-z - 5) / 40) - 7.0 * ease((z + 5) / 50),
    bottom=lambda z: BOTTOM + 4.5 * ease((-z - 14) / 31) + 6.5 * ease((z - 12) / 33),
    sheer=lambda z: 5.5 + 4.0 * ease(-z / 45) + 5.0 * ease(z / 45),
    flat=0.7, thick=0.6, stations=31)

# OldTimber's boards across the image (u from, u to): a plank shows one of them. The one at 0.30 to 0.40 is left out: it comes out pink in the sun.
GRAIN = ((0.005, 0.185), (0.41, 0.513), (0.522, 0.648), (0.656, 0.762), (0.77, 0.893))


def looks():
    """The materials of the boat, its attachments and its armour: timber, dark iron, hide, sacking, the faded paint of the pieces off wrecks.
    Tinted for the game's noon, which bleaches wood and turns it grey: in a studio's softer light they look too brown."""
    return {
        "strake": tiled_material("Strake", "OldTimber_DIF.dds", 18, "OldTimber_NML.dds", rough=0.85, tint=(0.6, 0.512, 0.4)),
        "beam": tiled_material("Beam", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.85, tint=(0.42, 0.352, 0.272)),
        "deck": tiled_material("Deck", "OldTimber_DIF.dds", 18, "OldTimber_NML.dds", rough=0.85, tint=(0.69, 0.6, 0.475)),
        "hoop": tiled_material("Hoop", "basicGate.dds", 13, "basicGate_n.dds", rough=0.65, metal=0.4, tint=(0.18, 0.15, 0.14)),
        "iron": tiled_material("Iron", "basicGate.dds", 15, "basicGate_n.dds", rough=0.6, metal=0.5, tint=(0.25, 0.203, 0.19)),
        "bare": tiled_material("Bare", "basicGate.dds", 9, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.34, 0.285, 0.265)),
        "skin": tiled_material("Skin", "Scratch_C_13.dds", 20, "Scratch_C_13_n.dds", rough=0.8, metal=0.2, tint=(0.385, 0.345, 0.3)),
        "rusty": tiled_material("Rusty", "Corrosion_C_12.dds", 13, "Corrosion_C_12_n.dds", rough=0.85, tint=(0.155, 0.128, 0.12)),
        "hide": tiled_material("Hide", "Leatheresque_DIF.dds", 17, "Leatheresque_NML.dds", rough=0.9, tint=(0.5, 0.45, 0.415)),
        "pelt": tiled_material("Pelt", "Leatheresque_DIF.dds", 12, "Leatheresque_NML.dds", rough=0.9, tint=(0.33, 0.29, 0.262)),
        "cord": tiled_material("Cord", "rope.png", 3, own=True, rough=0.9, tint=(0.30, 0.267, 0.228)),
        "sack": tiled_material("Sack", "Tiling_Cloth_diffuse.dds", 5, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.36, 0.325, 0.275)),
        "yellow": tiled_material("Yellow", "Severe_C_25.dds", 9, "Severe_C_25_n.dds", rough=0.8, tint=(0.31, 0.305, 0.50)),
        "hole": tiled_material("Hole", "basicGate.dds", 6, "basicGate_n.dds", rough=0.9, metal=0.2, tint=(0.09, 0.085, 0.08)),
    }


# --- helpers --------------------------------------------------------------------------------------------------------------------------------

def shaded(ob, k):
    """ob's faces k times as light (blendkit.export_tiled's shade), its texture left where it lies."""
    delta = ob.data.attributes.new("shade_delta", "FLOAT", "FACE")
    for i in range(len(ob.data.polygons)):
        delta.data[i].value = k - 1
    return ob


def fold(t, lo, hi):
    """t run to and fro between lo and hi."""
    t %= 2 * (hi - lo)
    return lo + min(t, 2 * (hi - lo) - t)


def settled(parts):
    """The iron parts' own UVs kept to the middle of the gate's image: its foot is dark and mossy, its top edge black."""
    for ob in parts:
        if ob.type == "MESH" and ob.data.materials[0].name in ("Iron", "Bare", "Hoop") and "uv_own" in ob.data.attributes:
            for d in ob.data.attributes["uv_own"].data:
                u, v, own = d.vector
                d.vector = (u, -fold(-v, 0.2, 0.95), own)
    return parts


def plain(ob):
    """A plate's own UVs kept to one plain panel of the gate's image, clear of its seams and handles."""
    for d in ob.data.attributes["uv_own"].data:
        u, v, own = d.vector
        d.vector = (fold(u, 0.54, 0.97), v, own)
    return ob


def grained(ob, rng=None):
    """A formkit bar or sweep of timber with the grain along it: its own UVs turned, one board of the texture across it."""
    rng = rng or random.Random(ob.name)
    attr = ob.data.attributes["uv_own"]
    u0, _ = rng.choice((GRAIN[0], *GRAIN[2:]))
    v0 = rng.random()
    for d in attr.data:
        u, v, w = d.vector
        d.vector = (u0 + v * 0.45, u + v0, w)
    return ob


def plank(name, rows, mat, rng, edge=0.08, shade=(0.78, 1.0)):
    """A board through rows of four game points along it (outer low, outer high, inner high, inner low), one board of the timber texture
    laid along it."""
    bm = bmesh.new()
    layer = bm.loops.layers.float_vector.new("uv_own")
    verts = [[bm.verts.new(B(p)) for p in row] for row in rows]
    u0, u1 = rng.choice(GRAIN)
    if rng.random() < 0.5:
        u0, u1 = u1, u0
    across = (u0, u1, u1 + (u0 - u1) * 0.3, u0 + (u1 - u0) * 0.3)
    v, tile = [rng.random()], mat["tile"]
    for a, b in zip(rows, rows[1:]):
        v.append(v[-1] + (Vector(b[0]) - Vector(a[0])).length / tile)
    for j in range(len(rows) - 1):
        for k in range(4):
            q = (k + 1) % 4
            f = bm.faces.new((verts[j][k], verts[j][q], verts[j + 1][q], verts[j + 1][k]))
            for loop, uv in zip(f.loops, ((across[k], v[j]), (across[q], v[j]), (across[q], v[j + 1]), (across[k], v[j + 1]))):
                loop[layer] = Vector((*uv, 1.0))
    bm.faces.new(verts[0][::-1])
    bm.faces.new(verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = shaded(mesh_object(name, bm, mat), rng.uniform(*shade))
    return fk.bevel(ob, edge, 1, 35)


def forged(name, path, sizes, mat, side=(1, 0, 0), chamfer=0.32, tile=None):
    """A forging: a chamfered square bar swept through game points, sizes its (width along side, depth) at each: a hook, a rib."""
    pts = [Vector(p) for p in path]
    s = Vector(side).normalized()
    rows = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        n = d.cross(s).normalized()
        w, h = sizes[i][0] / 2, sizes[i][1] / 2
        c = chamfer * min(w, h) * 2
        ring = ((w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c), (-w + c, -h), (w - c, -h), (w, -h + c))
        rows.append([tuple(p + s * x + n * y) for x, y in ring])
    return fk.capped(name, rows, mat, tile)


def rimmed(ob, mat):
    """The cut edges of a formkit plate (its thickness) in mat, with the game's projection for their texture."""
    ob.data.materials.append(mat)
    for mod in ob.modifiers:
        if mod.type == "SOLIDIFY":
            mod.material_offset_rim = 1
    fk.apply(ob)
    attr = ob.data.attributes["uv_own"]
    for poly in ob.data.polygons:
        if poly.material_index == 1:
            for loop in poly.loop_indices:
                attr.data[loop].vector = (0.0, 0.0, 0.0)
    return ob


def smooth_path(points, steps=4):
    """Points between points (Catmull-Rom), for a bent forging."""
    pts = [Vector(p) for p in points]
    out = []
    for i in range(len(pts) - 1):
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(steps):
            t = k / steps
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out + [tuple(pts[-1])]


def ring(name, centre, axis, radius, bar_r, mat, segments=16, sides=6):
    """A plain ring of round bar about axis: a collar, a turn of rope."""
    profile = [(math.sin(math.tau * k / sides) * bar_r, radius + math.cos(math.tau * k / sides) * bar_r) for k in range(sides + 1)]
    return fk.revolve(name, centre, axis, profile, mat, segments, caps=False)


def side_at(side, z, k, out=0.0):
    """The point of the hull's side at z, its height a share k from the chine to the sheer, out off the planking's outside."""
    b, lo, hi = HULL.beam(z), HULL.bottom(z), HULL.sheer(z)
    f = b * HULL.flat
    n = Vector((hi - lo, f - b)).normalized()
    return (side * (f + (b - f) * k + n.x * out), lo + (hi - lo) * k + n.y * out, z)


def share(z, y):
    """The share of the side's height at y (side_at's k)."""
    return (y - HULL.bottom(z)) / (HULL.sheer(z) - HULL.bottom(z))


def deck(add, name, za, zb, y, mat, rng, step=3.0, thick=0.45):
    """Boards across the inside from za to zb, the grain along them, their tops at y or a little under it, each let into the planking: a gap
    there would show the water."""
    n = max(1, round((zb - za) / step))
    for i in range(n):
        a, b = za + (zb - za) * i / n + 0.03, za + (zb - za) * (i + 1) / n - 0.03
        wa, wb = HULL.half(a, y) + 0.06, HULL.half(b, y) + 0.06
        top = y - rng.uniform(0.0, 0.07)
        # The board's face first: it takes a whole board of the texture (plank).
        rows = [[(k * wa, top, a), (k * wb, top, b), (k * wb, top - thick, b), (k * wa, top - thick, a)] for k in (-1, -1 / 3, 1 / 3, 1)]
        add(plank(f"{name}{i}", rows, mat, rng, edge=0.09, shade=(0.8, 1.0)))


def side_frame(side, z, k, out=0.0):
    """A frame on the hull's side at z and a share k of its height: the point (out off the planking), its outward normal, the way forward along
    the planking and the way up it."""
    p = Vector(side_at(side, z, k, out))
    way = (Vector(side_at(side, z + 1, k, out)) - Vector(side_at(side, z - 1, k, out))).normalized()
    rise = Vector(side_at(side, z, k + 0.05, out)) - Vector(side_at(side, z, k - 0.05, out))
    rise = (rise - way * rise.dot(way)).normalized()
    n = way.cross(rise) * (1 if way.cross(rise).x * side > 0 else -1)
    return p, n.normalized(), way, rise


# --- the hull -------------------------------------------------------------------------------------------------------------------------------

def planking(m, add, rng):
    """The sides in five heavy strakes a side, each lapped over the one below and in two or three lengths, over a flat bottom; on the left
    the upper two stop short of the gap."""
    n = 5
    for side in (-1, 1):
        for i in range(n):
            joints = [STERN, *sorted(z + rng.uniform(-3, 3) for z in ((-14.0, 21.0), (-25.0, 6.0), (-6.0, 30.0), (-19.0, 13.0), (-2.0,))[(i + (side > 0)) % n]), BOW]
            spans = list(zip(joints, joints[1:]))
            broken = side > 0 and i / n >= GAP_K - 1e-6
            if broken:
                a, b = GAP[0] + (1.4 if i == n - 1 else 0.0), GAP[1] - (0.6 if i == n - 1 else 0.0)
                spans = [(za, min(zb, a)) for za, zb in spans if za < a - 2] + [(max(za, b), zb) for za, zb in spans if zb > b + 2]
            for j, (za, zb) in enumerate(spans):
                low, high, off = 0.46 + rng.uniform(-0.07, 0.07), 0.05 + rng.uniform(-0.05, 0.05), rng.uniform(-0.008, 0.008)
                count = max(2, math.ceil((zb - za) / 4.0))
                rows = []
                for q in range(count + 1):
                    z = za + 0.05 + (zb - za - 0.1) * q / count
                    # A break is splintered: the board's upper edge goes on past its lower one or falls short of it.
                    z_low = z_high = z
                    if broken and (q == count and abs(zb - a) < 0.2 or q == 0 and abs(za - b) < 0.2):
                        z_low, z_high = z + rng.uniform(-1.1, 0.4), z + rng.uniform(-0.3, 1.2)
                    k0, k1 = i / n - 0.012 + off, (i + 1) / n + off
                    # The laps' insides lie at two depths, or they would fight.
                    inside = -0.6 if i % 2 else -0.55
                    rows.append((side_at(side, z_low, k0, low), side_at(side, z_high, k1, high), side_at(side, z_high, k1, inside),
                                 side_at(side, z_low, k0, inside)))
                add(plank(f"strake{side}_{i}_{j}", rows, m["strake"], rng))
    rows = [[(x * HULL.beam(z) * HULL.flat, HULL.bottom(z), z) for x in (1.0, 0.0, -1.0)] for z in HULL.zs()]
    add(fk.grid("bottom", rows, m["strake"], 0.6, outward=(0, 40, 0)))


def build_body(m):
    rng = random.Random(11)
    parts = []
    add = parts.append
    planking(m, add, rng)
    # The transom is cut down under the shaft, clear of it and its stay however the engine swings, a sill along its top.
    top, pts = HULL.sheer(STERN) - 2.3, []
    for z in (STERN + 0.08, STERN + 0.9):
        pts += [(s * (HULL.side(z, top) - 0.3), top, z) for s in (-1, 1)]
        pts += [((xo + xi) / 2, (yo + yi) / 2, z) for (xo, yo), (xi, yi) in list(zip(HULL.outer(z), HULL.inner(z)[::-1]))[1:4]]
    add(hull("transom", pts, m["strake"], 0.08))
    w, y = HULL.side(STERN + 0.5, top) - 0.3, top - 0.28
    add(grained(fk.bar("stern_sill", (-w, y, STERN + 0.5), (w, y, STERN + 0.5), 1.7, 1.15, m["beam"], edge=0.12), rng))
    add(HULL.transom("bow", BOW, m["strake"], thick=0.9))
    deck(add, "floor", STERN_DECK_Z, BOW_DECK_Z, FLOOR, m["deck"], rng)
    deck(add, "stern_deck", STERN + 0.8, STERN_DECK_Z, SEAT_TOP, m["deck"], rng)
    deck(add, "bow_deck", BOW_DECK_Z, BOW - 0.8, BOW_DECK, m["deck"], rng)
    # Each a little under its deck, past the floor boards' end.
    for name, za, zb, top in (("stern_bulkhead", STERN_DECK_Z - 0.05, STERN_DECK_Z + 0.4, SEAT_TOP),
                              ("bow_bulkhead", BOW_DECK_Z - 0.4, BOW_DECK_Z + 0.05, BOW_DECK)):
        w = HULL.half(za, FLOOR) - 0.3
        add(box(name, (-w, FLOOR - 0.3, za), (w, top - 0.3, zb), m["beam"], 0.05))
    for side in (-1, 1):
        # The gunwale: a squared timber on the top strakes, broken off at the gap; inside the bow's plate only its inner half.
        wide = [(-1.0, -0.45), (0.6, -0.55), (0.6, 0.2), (0.35, 0.4), (-1.0, 0.36)]
        runs = [(STERN + 0.1, 36.4, wide), (36.4, BOW - 0.4, [(-1.0, -0.45), (0.0, -0.5), (0.0, 0.36), (-1.0, 0.36)])]
        if side > 0:
            runs = [(STERN + 0.1, GAP[0] + 0.9, wide), (GAP[1] - 0.2, 36.4, wide), runs[1]]
        for q, (za, zb, profile) in enumerate(runs):
            zs = np.linspace(za, zb, max(2, round((zb - za) / 3.4)))
            path = [(side * HULL.beam(z), HULL.sheer(z), z) for z in (zs if side < 0 else zs[::-1])]
            add(grained(fk.sweep(f"gunwale{side}{q}", path, profile, m["beam"], edge=0.0), rng))
    ribs(m, add, rng)
    ancient_plate(m, add, rng)
    fuel_tank(m, add, rng)
    shelter(m, add, rng)
    midships(m, add, rng)
    stern(m, add, rng)
    bow(m, add, rng)
    return settled(parts)


def ribs(m, add, rng):
    """The left flank's gap: the wreck's ribs the boat is built round, bare between the broken strakes, some standing over the gunwale,
    with ropes strung along them."""
    zs = [GAP[0] + 1.7 + i * (GAP[1] - GAP[0] - 3.4) / 4 for i in range(5)]
    heads = []
    for i, z in enumerate(zs):
        over = (1.1, 2.3, 0.5, 1.8, 2.6)[i]
        ks = [0.2, 0.4, 0.6, 0.8, 1.0]
        path = [side_at(1, z, k, -0.65 - 0.25 * math.sin(math.pi * k)) for k in ks]
        x, y, _ = path[-1]
        path += [(x + 0.12, y + over * 0.6, z + 0.1), (x - 0.1, y + over, z + 0.25)]
        add(forged(f"rib{i}", path, [(1.2, 1.05)] * (len(path) - 2) + [(1.1, 0.95), (0.95, 0.75)], m["hoop"], side=(0, 0, 1), chamfer=0.2))
        heads.append((x + 0.1, y + min(over, 1.0) * 0.45, z))
    def run(points, sag):
        out = []
        for a, b in zip(points, points[1:]):
            out += [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - 4 * sag * t * (1 - t), a[2] + (b[2] - a[2]) * t) for t in (0.0, 0.33, 0.67)]
        return out + [points[-1]]
    ends = [side_at(1, z, 1.0, 0.3) for z in (GAP[0] - 1.2, GAP[1] + 1.4)]
    line = [(ends[0][0], ends[0][1] + 0.3, ends[0][2]), *((x + 0.5, y, z) for x, y, z in heads), (ends[1][0], ends[1][1] + 0.3, ends[1][2])]
    add(fk.pipe("gap_rope0", run(line, 0.35), 0.2, m["cord"], bend=0.3, sides=5, steps=1))
    for i, (x, y, z) in enumerate(heads):
        add(ring(f"gap_turn{i}", (x - 0.02, y, z + 0.05), (-0.05, 1, 0), 0.86, 0.19, m["cord"], 8, 4))
    add(fk.pipe("gap_rope1", run([side_at(1, z, 0.8, -0.1) for z in zs], 0.3), 0.17, m["cord"], bend=0.3, sides=5, steps=1))
    for i, z in enumerate((zs[0], zs[-1])):
        x, y, _ = side_at(1, z, 0.8, -0.85)
        add(ring(f"gap_end{i}", (x, y, z), (-0.05, 1, 0), 0.88, 0.19, m["cord"], 8, 4))


def plate_at(z, t, out=0.0):
    """The outside of the ancient plate on the right flank at z, t 0 at its foot, 1 at the gunwale, over 1 above it (out off it): an arc from
    the planking under the water over the gunwale, curling in above it."""
    low, top = Vector(side_at(1, z, share(z, -2.4), 0.5)), Vector((HULL.beam(z) + 0.75, HULL.sheer(z) + 0.1, z))
    chord = top - low
    n = Vector((chord.y, -chord.x, 0)).normalized()
    p = low + chord * t + n * (4 * 1.0 * t * (1 - t) * (1.0 if t < 1 else 0.85) + out)
    return (-p.x, p.y, p.z)


# The plate's ends, its rim's height over the gunwale from the aft end to the fore one (its own rolled rim, then where it was torn off), how many
# of these the rim covers, and its three slots (z, t).
PLATE = (-3.0, 29.0)
PLATE_TOPS = [0.7, 2.0, 2.5, *[2.6] * 14, 2.5, 2.35, 1.75, 1.6, 1.05, 1.0, 0.6, 0.45, 0.2]
PLATE_RIM, PLATE_SLOTS, PLATE_HEIGHT = 18, [(z, 0.7) for z in (0.8, 8.2, 15.6)], HULL.sheer(10) + 2.5


def ancient_plate(m, add, rng):
    """One curved piece of a wreck's skin over the right flank, from under the water to well over the gunwale, its paint still on: thick, with its
    own rolled rim along the top until where it was torn off. It hangs by its own slots: three iron dogs, bolted on the gunwale, go over the
    rim and down into them; its foot and its ends are nailed to the strakes."""
    za, zb = PLATE
    at, columns, tops = plate_at, len(PLATE_TOPS), PLATE_TOPS

    def over(z):
        return float(np.interp(z, np.linspace(za, zb, columns), tops))
    rows = []
    for t in (0.0, 0.14, 0.28, 0.42, 0.56, 0.7, 0.84, 1.0):
        a, b = za + 1.4 * (1 - t), zb - 2.6 * (1 - t)
        rows.append([at(a + (b - a) * i / (columns - 1), t) for i in range(columns)])
    for f in (0.4, 0.75, 1.0):
        rows.append([at(za + (zb - za) * i / (columns - 1), 1 + f * tops[i] / PLATE_HEIGHT) for i in range(columns)])
    skin = rimmed(fk.grid("skin", rows, m["skin"], 0.95, outward=(0, 2, 13)), m["rusty"])

    def out(z, t, lift=0.0):
        a, b = Vector(at(z, t, lift)), Vector(at(z, t, lift + 1.0))
        return tuple(a), tuple((b - a).normalized())
    fk.cut(skin, *(fk.prism(f"skin_slit{q}", *out(z, t, -0.4), fk.slit(3.2, 1.15), 1.3) for q, (z, t) in enumerate(PLATE_SLOTS)), inside=m["rusty"])
    add(skin)
    add(fk.bolts("skin_nails", [out(zz, t) for zz in (za + 1.0, zb - 1.5) for t in (0.34, 0.56, 0.78)], m["iron"], 0.34, 0.26))
    rim = [at(za + (zb - za) * i / (columns - 1), 1 + tops[i] / PLATE_HEIGHT, -0.45) for i in range(PLATE_RIM)]
    add(fk.pipe("skin_rim", [tuple(Vector(rim[0]) - Vector((0, 0.5, 0.1))), *rim, tuple(Vector(rim[-1]) + Vector((0, -0.2, 0.7)))], 0.68, m["skin"], bend=0.3,
                sides=9, steps=1))
    for q, (z, t) in enumerate(PLATE_SLOTS):
        # Behind the slot the dark between the plate and the strakes.
        add(fk.prism(f"skin_dark{q}", *out(z, t, -0.95), fk.slit(3.4, 1.35), 0.06, m["hole"]))
        # The dog: a foot on the gunwale, over the rim and down the outside, its end turned into the slot.
        x, y = HULL.beam(z), HULL.sheer(z) + 0.55
        c = Vector(at(z, 1 + over(z) / PLATE_HEIGHT, -0.45))
        path = [(1.5 - x, y, z), (0.25 - x, y, z), (min(0.25 - x, c.x + 1.0), y + 0.9, z)]
        path += [tuple(c + Vector((-math.cos(a) * 0.95, math.sin(a) * 0.95, 0))) for a in np.radians((165, 125, 90, 55, 20))]
        path += [at(z, u, 0.24) for u in (0.97, 0.86, t + 0.045)] + [at(z, t + 0.015, -0.1), at(z, t + 0.005, -0.9)]
        add(forged(f"skin_dog{q}", path, [(1.35, 0.46)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.22))
        add(fk.bolts(f"skin_dog_bolt{q}", [((0.95 - x, y + 0.2, z + dz), (0, 1, 0)) for dz in (-0.32, 0.32)], m["bare"], 0.22, 0.22))
    for q, z in enumerate((-1.2, 4.5, 11.9, 19.4)):
        x, y = HULL.beam(z), HULL.sheer(z) + 0.36
        px, py, _ = at(z, 1 + 0.72 * over(z) / PLATE_HEIGHT, -0.9)
        add(hull(f"skin_knee{q}", [(xx, yy, z + dz) for dz in (-0.3, 0.3) for xx, yy in ((0.95 - x, y - 0.1), (-x - 0.2, y - 0.1), (px, py), (px + 0.5, py))],
                 m["iron"], 0.06))


def fuel_tank(m, add, rng):
    """A drum with round ends slung from the left quarter in two iron bands hooked over the gunwale, chocks between it and the strakes, a hose
    from its cap over to the engine's post: the fuel, and a weight against the plate on the other side."""
    a, b = Vector(TANK[0]), Vector(TANK[1])
    way, length, r = (b - a).normalized(), (b - a).length, TANK_R
    dome = [(0.0, 0.35), (0.1, 0.95), (0.4, 1.4), (0.85, 1.7), (1.4, r)]
    profile = [*dome]
    for t in (length * 0.36, length * 0.64):    # its two welded seams
        profile += [(t - 0.2, r), (t - 0.1, r + 0.1), (t + 0.1, r + 0.1), (t + 0.2, r)]
    profile += [(length - t, q) for t, q in dome[::-1]]
    add(shaded(fk.crumple(fk.revolve("tank", TANK[0], way, profile, m["skin"], 20), 0.07, 3.0, 4.0), 0.88))
    for q, t in enumerate((3.4, length - 3.4)):
        c = a + way * t
        add(fk.revolve(f"tank_band{q}", tuple(c - way * 0.6), way, [(0.0, r - 0.2), (0.0, r + 0.24), (1.2, r + 0.24), (1.2, r - 0.2)], m["iron"], 20))
        x, y, z = HULL.beam(c.z), HULL.sheer(c.z), c.z
        add(forged(f"tank_hook{q}", [(c.x - 0.75, c.y + r - 0.05, z), (x + 0.74, y - 0.9, z), (x + 0.72, y + 0.2, z), (x + 0.45, y + 0.66, z),
                                     (x - 1.0, y + 0.62, z), (x - 1.42, y + 0.1, z), (x - 1.4, y - 1.4, z)],
                   [(1.2, 0.42)] * 7, m["iron"], side=(0, 0, 1), chamfer=0.2))
        side = HULL.side(z, c.y)
        chock = ((side - 0.2, c.y - 1.7), (side + 0.1, c.y + 0.9), (c.x - r * 0.62, c.y - 1.55), (c.x - r + 0.25, c.y + 0.5))
        add(hull(f"tank_chock{q}", [(xx, yy, z + dz) for dz in (-0.75, 0.75) for xx, yy in chock], m["beam"], 0.08))
    cap = a + way * (length * 0.5) + Vector((0, r - 0.12, 0))
    add(fk.revolve("tank_cap", tuple(cap), (0, 1, 0), [(0.0, 0.75), (0.5, 0.75), (0.55, 0.95), (0.95, 0.95), (1.05, 0.4)], m["iron"], 10))
    gx, gy = HULL.beam(cap.z), HULL.sheer(cap.z)
    # Its hose to the post, on the axis the long-tail swings about, so that it stays where it is.
    add(fk.pipe("fuel_hose", [tuple(cap + Vector((-0.6, 0.5, 0))), (gx + 0.86, gy + 1.05, cap.z - 0.2), (gx - 1.4, gy + 1.0, cap.z - 0.8),
                              (gx - 2.4, SEAT_TOP + 0.3, cap.z - 1.4),
                              (2.6, SEAT_TOP + 0.3, PIVOT[2] + 2.2), (1.0, SEAT_TOP + 1.7, PIVOT[2] + 0.9)], 0.24, m["iron"], bend=1.2, sides=6, steps=3))


# --- the shelter ----------------------------------------------------------------------------------------------------------------------------

def hoop_at(z):
    """The shelter's half width and top at z, between its hoops."""
    if z <= HOOPS[0][0]:
        return HOOPS[0][1:3]
    for a, b in zip(HOOPS, HOOPS[1:]):
        if z <= b[0]:
            t = (z - a[0]) / (b[0] - a[0])
            return a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t
    return HOOPS[-1][1:3]


def arch(z, angle, lift=0.0):
    """The hoops' outside at z and angle (degrees, 0 the left gunwale's side, 90 the top), lifted off it."""
    w, top = hoop_at(z)
    def raw(a):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return Vector((w * math.copysign(abs(c) ** (2 / HOOP_ROUND), c), HOOP_BASE + (top - HOOP_BASE) * abs(s) ** (2 / HOOP_ROUND), z))
    p = raw(angle)
    if lift:
        d = raw(min(179.0, angle + 1)) - raw(max(1.0, angle - 1))
        p = p + Vector((d.y, -d.x, 0)).normalized() * lift
    return p


def between(z):
    """Where z lies between two hoops: 0 on one, 1 halfway."""
    return math.sin(math.pi * next(((z - a[0]) / (b[0] - a[0]) for a, b in zip(HOOPS, HOOPS[1:]) if a[0] <= z <= b[0]), 0.0))


def drape(z, angle, lift, off=0.0):
    """The outside of the hide lying over the hoops (lifted off them by lift) at z and angle, off further out: sunk a little between the hoops,
    most where it lies flat, folded where it hangs, and drooping past its last hoop."""
    mid, past, up = between(z), max(0.0, HOOPS[0][0] - z), math.sin(math.radians(angle))
    crease = noise.noise(Vector((z * 0.2, angle * 0.045, 4.0))) * 0.35 + noise.noise(Vector((z * 0.45, angle * 0.1, 9.0))) * 0.14
    fold = 0.5 * (1 - up) * noise.noise(Vector((z * 0.5, angle * 0.01, 2.0)))
    p = arch(z, angle, lift + max(0.0, fold) + off)
    ridge = math.exp(-((angle - 90.0) / 9.0) ** 2)
    p.y -= min(mid * (0.3 + 0.75 * up * up) + (crease + 0.1) * min(1.0, mid + 0.2) * 0.8, lift + 0.25 + (1 - ridge) * 1.6) + 0.12 * past * past
    p.z = z + lean(z) * max(0.0, (p.y - HOOP_BASE)) / 11
    return p


def lean(z):
    """How far the hoops lean along z at the top there."""
    zs = [h[0] for h in HOOPS]
    return float(np.interp(z, zs, [h[3] for h in HOOPS]))


# The hide's ends (z) and its edges (degrees round the hoops): rolled up under the left shoulder, down to the gunwale on the right.
HIDE, HIDE_LEFT, HIDE_RIGHT, HIDE_LIFT = (-22.5, 2.9), 40.0, 177.0, 0.34


def shelter(m, add, rng):
    """The shelter amidships: a wreck's hoops bolted inside the gunwales, poles lashed along under them, and one great hide over the four rear
    ones: down to the right gunwale, where a pole in its hem keeps it straight, and rolled up along the left shoulder, so that the whole left
    side is the way in. The front hoop is bare. The oar and a gaff lie lashed on its right shoulder."""
    for i, (z, w, top, tilt) in enumerate(HOOPS):
        def foot(side):
            out = []
            for y in (FLOOR + 0.7, 3.2):
                out.append((side * (HULL.half(z, y) - 0.42), y, z))
            return out + [(side * (HULL.beam(z) - 1.42), HULL.sheer(z) - 0.1, z)]
        up = [arch(z, a, -0.36) for a in (4, 14, 26, 38, 50, 62, 76, 90, 104, 118, 130, 142, 154, 166, 176)]
        up = [(p.x, p.y, z + tilt * (p.y - HOOP_BASE) / 11) for p in up]
        path = foot(1) + up + foot(-1)[::-1]
        heavy = 1.2 if i in (0, 4) else 0.95
        add(forged(f"hoop{i}", path, [(heavy, 0.75)] * len(path), m["hoop"], side=(0, 0, 1), chamfer=0.22))
        for side in (-1, 1):
            # Each held to the gunwale by a flat clamp, and bolted to the strakes below it.
            x, y = HULL.beam(z) - 1.42, HULL.sheer(z) + 0.05
            add(box(f"hoop_clamp{i}{side}", (min(side * (x - 0.62), side * (x + 0.6)), y - 0.42, z - 1.25),
                    (max(side * (x - 0.62), side * (x + 0.6)), y + 0.42, z + 1.25), m["iron"], 0.1))
            add(fk.bolts(f"hoop_bolts{i}{side}", [((side * (HULL.half(z, y) - 0.76), y, z), (-side, 0.25, 0)) for y in (1.7, 3.6)], m["bare"], 0.24, 0.2))
    za, zb = HOOPS[0][0] - 1.6, HOOPS[-1][0] + 1.5
    for i, angle in enumerate((HIDE_LEFT + 2.0, 90.0, 147.0)):
        pts = [arch(z, angle, -1.02) for z in (za, HOOPS[1][0], HOOPS[2][0], HOOPS[3][0], zb)]
        pts = [(p.x, p.y, p.z + lean(p.z) * (p.y - HOOP_BASE) / 11) for p in pts]
        add(grained(fk.pipe(f"pole{i}", pts, 0.34, m["beam"], bend=0.5, sides=7, steps=1), rng))
        for j in (0, 1, 2, 3, 4):
            z = HOOPS[j][0]
            p = arch(z, angle, -0.72)
            add(ring(f"pole_lash{i}{j}", (p.x, p.y, z + lean(z) * (p.y - HOOP_BASE) / 11), (0.0, 0.25, 1.0), 0.62, 0.19, m["cord"], 8, 4))
    # The hide: three skins sewn into one, the seams between hoops.
    (z0, z1), nz, na = HIDE, 27, 26

    def end(i, way):
        """Its ends are cut by hand: not quite straight across."""
        return way * (0.35 + 0.55 * noise.noise(Vector((i * 0.21, way * 3.0, 1.5))))
    rows = [[tuple(drape(z0 + end(i, 1) + (z1 - z0 + end(i, -1) - end(i, 1)) * j / nz, HIDE_LEFT + (HIDE_RIGHT - HIDE_LEFT) * i / na, HIDE_LIFT))
             for i in range(na + 1)]
            for j in range(nz + 1)]
    add(rimmed(fk.grid("hide", rows, m["hide"], 0.32, outward=(0, 5, -10)), m["hide"]))
    for q, z in enumerate((-15.6, -3.4)):
        seam = [tuple(drape(z + 0.5 * math.sin(a * 0.05 + q), a, HIDE_LIFT, 0.06)) for a in np.linspace(HIDE_LEFT + 2, HIDE_RIGHT - 3, 22)]
        add(fk.pipe(f"hide_seam{q}", seam, 0.14, m["pelt"], bend=0.2, sides=5, steps=1))
    # The part rolled up on the left, tied to its pole, and the hem on the right round its pole, tied down to the gunwale.
    roll = [drape(z, HIDE_LEFT - 1.0, 0.42) for z in np.linspace(z0 + 0.6, z1 - 0.5, 15)]
    rows = []
    for q, p in enumerate(roll):
        r = (0.62 if q in (0, len(roll) - 1) else 0.86) * (1 + 0.16 * noise.noise(Vector((q * 0.7, 2.0, 5.0))))
        rows.append([tuple(p + Vector((math.cos(math.tau * k / 10) * r, math.sin(math.tau * k / 10) * r - 0.35, 0))) for k in range(10)])
    add(shaded(fk.capped("hide_roll", rows, m["hide"]), 0.94))
    for q, z in enumerate((-20.4, -12.4, -5.0, 1.4)):
        p = drape(z, HIDE_LEFT - 1.0, 0.42)
        add(ring(f"roll_tie{q}", (p.x - 0.15, p.y - 0.2, p.z), (0, 0, 1), 1.02, 0.15, m["cord"], 10, 4))
    hem = [tuple(arch(z, HIDE_RIGHT, HIDE_LIFT + 0.1 + 0.12 * noise.noise(Vector((z * 0.4, 7.0, 1.0))))) for z in np.linspace(z0 + 0.4, z1 - 0.4, 15)]
    add(fk.pipe("hide_hem", hem, 0.52, m["hide"], bend=0.2, sides=8, steps=1))
    add(grained(fk.pipe("hem_pole", [tuple(Vector(hem[0]) + Vector((0, 0, -1.3))), tuple(Vector(hem[0]) + Vector((0, 0, 0.2)))], 0.3, m["beam"], sides=7), rng))
    add(grained(fk.pipe("hem_pole2", [tuple(Vector(hem[-1]) + Vector((0, 0, -0.2))), tuple(Vector(hem[-1]) + Vector((0, 0, 1.5)))], 0.3, m["beam"], sides=7), rng))
    for q, z in enumerate((HOOPS[0][0] + 1.4, HOOPS[1][0] + 1.2, HOOPS[2][0] - 1.2)):
        p = arch(z, HIDE_RIGHT, HIDE_LIFT + 0.1)
        add(ring(f"hem_tie{q}", tuple(p), (0, 0, 1), 0.66, 0.15, m["cord"], 10, 4))
        x, y = -HULL.beam(z), HULL.sheer(z)
        add(ring(f"hem_turn{q}", (x + 0.2, y - 0.1, z), (0, 0, 1), 1.02, 0.15, m["cord"], 12, 4))
        add(fk.pipe(f"hem_rope{q}", [(p.x - 0.5, p.y - 0.2, z), (x - 0.62, y + 0.5, z)], 0.14, m["cord"], sides=5))
    # A patch where the oar chafes it.
    patch = [[tuple(drape(z, a, HIDE_LIFT, 0.07)) for a in np.linspace(a0, a1, 7)]
             for z, a0, a1 in ((-11.8, 131, 158), (-10.4, 129, 159), (-9.0, 130, 160), (-7.6, 132, 158), (-6.4, 133, 156))]
    add(shaded(rimmed(fk.grid("hide_patch", patch, m["pelt"], 0.12, outward=(0, 5, -10)), m["pelt"]), 1.2))
    # The oar and a gaff on the right shoulder, their lashings through the hide round the hoops under it.
    for name, angle, lift, ends, r in (("oar", 121.0, 0.98, (-20.5, 12.6), 0.32), ("gaff", 126.5, 0.86, (-17.0, 14.4), 0.24)):
        a, b = arch(HOOPS[1][0], angle, lift), arch(HOOPS[4][0], angle, lift - 0.3)
        way = (b - a) / (b.z - a.z)
        p0, p1 = a + way * (ends[0] - a.z), a + way * (ends[1] - a.z)
        add(grained(fk.pipe(name, [tuple(p0), tuple(p1)], r, m["beam"], sides=7), rng))
        if name == "oar":
            n, u = Vector((-0.55, 0.83, 0)), Vector((0.83, 0.55, 0))
            pts = [tuple(p0 + way * dz + u * dx + n * dn) for dz, dx in ((-1.4, 0.95), (-1.4, -0.95), (5.2, 0.5), (5.2, -0.5)) for dn in (-0.02, 0.3)]
            add(hull("oar_blade", pts, m["beam"], 0.05))
        else:
            add(fk.pipe("gaff_hook", [tuple(p1 - way * 0.6), tuple(p1 + way * 1.3), tuple(p1 + way * 1.7 + Vector((-0.9, 0.5, 0))),
                                      tuple(p1 + way * 0.7 + Vector((-1.3, 0.8, 0)))], 0.16, m["iron"], bend=0.5, sides=5, steps=2))
    for q, z in enumerate((HOOPS[1][0], HOOPS[3][0], HOOPS[4][0])):
        for dz in (-0.17, 0.17):
            p = arch(z, 123.5, 0.42 if q < 2 else 0.2)
            add(ring(f"oar_lash{q}{dz}", (p.x, p.y, z + dz + lean(z)), (0, 0, 1), 1.22, 0.16, m["cord"], 12, 4))


def cask(add, name, at, r, h, m):
    """A small cask: staves swollen in the middle under two iron hoops."""
    x, y, z = at
    add(fk.revolve(name, at, (0, 1, 0), [(0.0, r * 0.82), (h * 0.25, r * 0.97), (h * 0.5, r), (h * 0.75, r * 0.97), (h, r * 0.82), (h, r * 0.7),
                                         (h - 0.25, r * 0.68)], m["beam"], 14))
    for k in (0.22, 0.78):
        add(fk.revolve(f"{name}_hoop{k}", (x, y + h * k - 0.2, z), (0, 1, 0), [(0.0, r * 0.9), (0.0, r * 0.96 + 0.09), (0.4, r * 0.96 + 0.09), (0.4, r * 0.9)],
                       m["iron"], 14))


def midships(m, add, rng):
    """Under the shelter: the thwart for two and the boat's own stores behind the way in, along the right side: a crate and two casks."""
    w = HULL.half(THWART_Z, SEAT_TOP) - 0.75
    add(grained(fk.bar("thwart", (-w, SEAT_TOP - 0.35, THWART_Z), (w, SEAT_TOP - 0.35, THWART_Z), 3.6, 0.7, m["beam"], edge=0.12), rng))
    for i, x in enumerate((-w + 1.2, 0.0, w - 1.2)):
        add(box(f"thwart_leg{i}", (x - 0.45, FLOOR - 0.1, THWART_Z - 1.2), (x + 0.45, SEAT_TOP - 0.6, THWART_Z + 1.2), m["beam"], 0.08))
    for i, x in enumerate((-SEAT_X, SEAT_X)):
        add(box(f"pad{i}", (x - 2.3, SEAT_TOP - 0.05, THWART_Z - 1.7), (x + 2.3, SEAT_TOP + 0.2, THWART_Z + 1.7), m["pelt"], 0.1))
    crate(add, "box", (-8.9, FLOOR, -4.6), (-4.9, 4.1, 0.6), m["strake"], m["iron"], slat=0.4)
    cask(add, "cask0", (-7.0, FLOOR, 2.9), 1.75, 3.5, m)
    cask(add, "cask1", (-7.5, FLOOR, 6.2), 1.35, 2.7, m)
    # The bay's lashing rings: what stands there is tied down to them.
    for i, (x, z) in enumerate(LASHINGS):
        add(fk.revolve(f"lashing_foot{i}", (x, FLOOR - 0.05, z), (0, 1, 0), [(0.0, 0.62), (0.16, 0.62), (0.2, 0.3)], m["iron"], 8))
        add(ring(f"lashing{i}", (x, FLOOR + 0.36, z), (1, 0.25, 0), 0.42, 0.12, m["bare"], 10, 4))


# --- the stern: the long-tail ---------------------------------------------------------------------------------------------------------------

def stern(m, add, rng):
    """The helmsman's deck: a seat on its edge with a board at the back, and behind it the long-tail on its post, which stands on a beam from
    side to side. The long-tail (tail_*) is a part of its own that swings about the post's upright through PIVOT: a bed that takes any light
    engine as it is, the gearbox at its back end, the long shaft over the transom down to the screw (the fitted item, drawn turning by
    MadBeepMod on the shaft's end, SCREW, its shaft dipping SHAFT_RAKE aft, and swung with it), and the tiller, forward past the helmsman's right
    side to a cross bar at their hands."""
    add(box("helm_mat", (-2.8, SEAT_TOP - 0.05, HELM_Z - 1.7), (2.8, SEAT_TOP + 0.2, HELM_Z + 1.5), m["pelt"], 0.1))
    # The seat's back, just behind the pose's (build_poses.BACK 1.5 over the cushion, leaning back 5 degrees).
    def back(x, y, d):
        return (x, y, HELM_Z - 1.5 - 0.47 - (y - 6.6) * math.tan(math.radians(5)) - d)
    add(plank("helm_back0", [[back(x, 6.3, 0.0), back(x, 8.35, 0.0), back(x, 8.35, 0.5), back(x, 6.3, 0.5)] for x in (-2.5, 0.0, 2.6)], m["strake"], rng))
    add(plank("helm_back1", [[back(x, 8.5, 0.0), back(x, 10.5 + dy, 0.0), back(x, 10.5 + dy, 0.5), back(x, 8.5, 0.5)]
                             for x, dy in ((-2.65, -0.15), (0.0, 0.0), (2.6, 0.1))], m["strake"], rng))
    # The right one further in: the tiller passes it hard over.
    for k, x in enumerate((-1.45, 1.8)):
        add(hull(f"helm_post{k}", [(x + dx, *back(x, y, d)[1:]) for dx in (-0.42, 0.42)
                                   for y, d in ((SEAT_TOP - 0.2, 0.45), (SEAT_TOP - 0.2, 1.45), (10.2, 0.45), (10.2, 1.05))], m["beam"], 0.08))
    px, py, pz = PIVOT
    # The post: a beam let into the sides, a cast foot on it, and the lower of the two plates it turns on.
    w = HULL.half(pz, SEAT_TOP + 0.6) - 0.1
    add(grained(fk.bar("post_beam", (-w, SEAT_TOP + 0.6, pz), (w, SEAT_TOP + 0.6, pz), 2.9, 1.4, m["beam"], edge=0.14), rng))
    add(fk.revolve("post", (0, SEAT_TOP + 1.2, pz), (0, 1, 0), [(0.0, 1.95), (0.42, 1.95), (0.5, 1.4), (0.8, 1.2), (1.05, 1.2), (1.1, 1.85), (1.45, 1.85),
                                                                (1.5, 1.2)], m["iron"], 16))
    add(fk.bolts("post_bolts", [((math.cos(a) * 1.62, SEAT_TOP + 1.6, pz + math.sin(a) * 1.62), (0, 1, 0)) for a in np.arange(0.4, 6.6, math.tau / 6)][:6],
                 m["bare"], 0.22, 0.24))
    add(fk.revolve("tail_plate", (0, SEAT_TOP + 2.71, pz), (0, 1, 0), [(0.0, 1.2), (0.0, 1.85), (0.36, 1.85), (0.36, 1.2)], m["bare"], 16))
    # The bed: two bearers and the plate on them.
    for k, x in enumerate((-1.4, 1.4)):
        add(fk.bar(f"tail_rail{k}", (x, py - 0.62, pz - 5.5), (x, py - 0.62, pz + 4.7), 0.75, 0.8, m["iron"], edge=0.1))
    add(box("tail_saddle", (-1.45, py - 0.88, pz - 1.7), (1.45, py - 0.4, pz + 1.7), m["iron"], 0.08))
    add(box("tail_bed", (-1.9, py - 0.25, pz - 3.6), (1.9, py, pz + 4.6), m["bare"], 0.06))
    add(box("tail_tie", (-1.9, py - 0.95, pz + 3.75), (1.9, py - 0.3, pz + 4.45), m["iron"], 0.08))
    # The gearbox: a cast housing the engine's driving end stands against, the shaft's boss low on its back.
    gz = pz + GEARBOX
    case = fk.Body([(gz - 2.0, 1.05, py + 0.45, py + 2.75, 2.4), (gz - 1.55, 1.42, py + 0.1, py + 3.9, 3.2), (gz - 0.42, 1.5, py - 0.05, py + 4.25, 3.4),
                    (gz, 1.5, py - 0.05, py + 4.25, 3.4)])
    add(case.solid("tail_gearbox", m["iron"], dz=0.7, da=15))
    add(case.rib("tail_gearbox_flange", m["bare"], gz - 0.35, 0.42, 0.2, da=15, edge=0))
    add(fk.bolts("tail_gearbox_bolts", [(case.at(gz - 0.35, a, 0.2), case.normal(gz - 0.35, a)) for a in (22, 58, 122, 158)], m["bare"], 0.2, 0.18))
    # The shaft in its tube, from the gearbox over the transom down into the water, its bearings on it.
    s0, s1 = Vector(SHAFT_START), Vector(SHAFT_END)
    add(fk.pipe("tail_shaft", [tuple(s0.lerp(s1, 0.42)), SHAFT_END], 0.34, m["bare"], sides=8))
    add(fk.pipe("tail_tube", [tuple(s0.lerp(s1, -0.04)), tuple(s0.lerp(s1, 0.55))], 0.58, m["iron"], sides=9))
    add(fk.revolve("tail_boss", tuple(s0.lerp(s1, -0.03)), s1 - s0, [(-0.6, 0.6), (-0.5, 1.15), (0.5, 1.05), (1.1, 0.8), (1.15, 0.5)], m["iron"], 12))
    for k, t in enumerate((0.3, 0.55, 0.93)):
        add(fk.revolve(f"tail_bearing{k}", tuple(s0.lerp(s1, t)), s1 - s0, [(-0.4, 0.3), (-0.4, 0.84), (0.4, 0.84), (0.4, 0.3)], m["bare"], 10))
    add(fk.pipe("tail_stay", [tuple(s0.lerp(s1, 0.3)), tuple(s0.lerp(s1, 0.6) - Vector((0, 1.6, 0))), tuple(s0.lerp(s1, 0.93))], 0.24, m["iron"], bend=0.8, sides=6))
    add(hull("tail_skeg", [(x, y, z) for x in (-0.16, 0.16) for (y, z) in ((-3.0, STERN - 15.6), (-5.2, STERN - 18.6), (-5.0, STERN - 20.0),
                                                                         (-3.3, STERN - 18.8))], m["iron"], 0.04))
    # The tiller: bolted along the right bearer, out round the helmsman and in to the bar at their hands, long enough to keep hold of hard over.
    gy, gz = GRIP
    add(fk.pipe("tail_tiller", [(-1.98, py - 0.6, pz + 1.0), (-1.98, py - 0.6, pz + 4.9), (-6.35, py + 0.8, pz + 8.3), (-6.35, gy, gz), (2.9, gy, gz)], 0.32,
                m["iron"], bend=1.5, sides=8, steps=3))
    add(fk.bolts("tail_tiller_bolts", [((-2.28, py - 0.6, pz + dz), (-1, 0, 0)) for dz in (1.5, 3.6)], m["iron"], 0.2, 0.2))
    add(fk.pipe("tail_grip", [(-2.9, gy, gz), (3.0, gy, gz)], 0.42, m["pelt"], sides=8))
    for i in range(3):
        add(ring(f"coil{i}", (-5.2, SEAT_TOP + 0.24 + 0.4 * i, -36.2), (0, 1, 0), 1.6 - 0.12 * i, 0.24, m["cord"], 12, 4))


def build_bearers(m):
    """Two uprights with a foot on the long-tail's bed and a pad on top, under the lugs on the sides of an aero engine's case."""
    parts = []
    for s in (-1, 1):
        parts.append(hull(f"bearer{s}", [(s * x, y, z) for x0, x1, y, w in ((1.1, 1.62, 0.1, 0.8), (0.86, 1.34, 2.3, 0.42)) for x in (x0, x1) for z in (-w, w)],
                          m["iron"], 0.06))
        parts.append(box(f"bearer_foot{s}", (min(s * 0.8, s * 1.88), -0.02, -1.15), (max(s * 0.8, s * 1.88), 0.24, 1.15), m["iron"], 0.05))
        parts.append(box(f"bearer_pad{s}", (min(s * 0.72, s * 1.46), 2.2, -0.55), (max(s * 0.72, s * 1.46), 2.42, 0.55), m["bare"], 0.05))
        parts.append(fk.bolts(f"bearer_bolts{s}", [((s * 1.36, 0.24, z), (0, 1, 0)) for z in (-0.95, 0.95)], m["bare"], 0.17, 0.16))
    parts.append(fk.bar("bearer_tie", (-1.2, 0.75, 0), (1.2, 0.75, 0), 0.4, 0.4, m["iron"], up=(0, 0, 1), edge=0.05))
    return settled(parts)


# --- the bow --------------------------------------------------------------------------------------------------------------------------------

# The bow's forged plate: where it ends on the sides (at its foot and at the gunwale), how far off the planking its outside lies, and its hawse
# slot on the right side (z, a share of the side's height, its length and height).
NOSE_FROM, NOSE_OUT, HAWSE = (38.2, 35.9), 0.66, (39.6, 0.8, 2.7, 1.15)


def nose(z_from, k, d, r=1.5):
    """The bow plate's plan at a share k of the bow's height, d off the planking: along the left side from z_from, round the corner (radius r) and
    over to the right one."""
    pts = []
    for q in range(6):
        z = z_from + (43.6 - z_from) * q / 5
        x, y, _ = side_at(1, z, k, d)
        pts.append((x, y, z))
    x, y, _ = side_at(1, BOW, k, d)
    front = BOW + 0.25 + d
    for q in range(1, 5):
        a = math.radians(90 * q / 4)
        pts.append((x - r + r * math.cos(a), y, front - r + r * math.sin(a)))
    pts += [((x - r) * 0.5, y, front), (0.0, y, front)]
    return pts + [(-px, py, pz) for px, py, pz in pts[-2::-1]]


def bow(m, add, rng):
    """The bow: one forged plate bent round the square end and nailed to the strakes, a flat iron capping it and the bulwark; a hawse slot in it
    on the right, where the mooring line goes out from its post; the hook of some ancient crane for a stem, its point over the deck with the
    lantern under it; the grapnel's winch and its roller; a net rolled up on the deck."""
    ks = [0.05, 0.24, 0.43, 0.62, 0.81, 1.0]
    rows = [nose(NOSE_FROM[0] + (NOSE_FROM[1] - NOSE_FROM[0]) * k, k, NOSE_OUT) for k in ks]
    cast = fk.crumple(fk.grid("nose", rows, m["iron"], 0.6, outward=(0, 6, 38)), 0.09, 2.2, 3.0)
    z, k, wide, high = HAWSE
    p, n, way, rise = side_frame(-1, z, k, NOSE_OUT)
    plain(cast)
    fk.cut(cast, hull("hawse_cut", [tuple(p + way * u * (wide / 2 - 0.1) + rise * v * (high / 2 - 0.05) + n * d)
                                    for u, v in ((-1, -0.5), (-0.75, -1), (0.75, -1), (1, -0.5), (1, 0.5), (0.75, 1), (-0.75, 1),
                                                 (-1, 0.5)) for d in (-1.2, 1.0)], m["iron"], 0))
    add(cast)
    # Its lip, a bar forged round the slot; the dark behind it; and the slot's inner mouth in the bulwark over the deck.
    oval = [p + way * u + rise * v for u, v in fk.slit(wide + 0.25, high + 0.2, 1.0, 3)]
    round_ = [(math.cos(math.tau * q / 6) * 0.3, math.sin(math.tau * q / 6) * 0.3) for q in range(6)]
    add(fk.sweep("hawse_lip", [tuple(q + n * 0.02) for q in oval], round_, m["bare"], closed=True, up=tuple(n)))
    add(hull("hawse_dark", [tuple(q + n * d) for q in oval for d in (-0.5, -0.42)], m["hole"], 0))
    add(fk.sweep("hawse_lip_in", [tuple(q - n * 1.32) for q in oval], round_, m["iron"], closed=True, up=tuple(n)))
    add(hull("hawse_dark_in", [tuple(q - n * d) for q in oval for d in (1.3, 1.36)], m["hole"], 0))
    # The flat iron along its top, over the bulwark's edge.
    lip = [(x, HULL.sheer(min(z, BOW)) + 0.5, z) for x, _, z in rows[-1]]
    add(fk.sweep("nose_cap", lip, [(-0.28, -0.2), (1.35, -0.2), (1.35, 0.14), (1.2, 0.2), (-0.16, 0.2), (-0.28, 0.08)], m["iron"], edge=0.0))
    for side in (-1, 1):
        spots = []
        for k in (0.14, 0.34, 0.54, 0.74, 0.92):
            q, nn, _, _ = side_frame(side, NOSE_FROM[0] + (NOSE_FROM[1] - NOSE_FROM[0]) * k + 0.75, k, NOSE_OUT)
            spots.append((tuple(q), tuple(nn)))
        add(fk.bolts(f"nose_nails{side}", spots, m["bare"], 0.34, 0.24))
    # The stem: a crane's hook, thickest where the load hung, drawn out to its point.
    path = smooth_path([(0, 1.0, 41.8), (0, 1.7, 44.6), (0, 3.6, 46.5), (0, 7.0, 47.0), (0, 10.6, 47.2), (0, 13.4, 47.1), (0, 15.7, 46.0), (0, 16.8, 44.3),
                        (0, 16.3, 42.6), (0, 14.9, 41.7), (0, 13.6, 41.9)], 3)
    n_, sizes = len(path) - 1, []
    for i in range(n_ + 1):
        t = i / n_
        sizes.append((float(np.interp(t, (0, 0.45, 0.66, 0.85, 1), (2.1, 2.1, 2.3, 1.7, 0.7))),
                      float(np.interp(t, (0, 0.45, 0.66, 0.85, 1), (2.0, 2.2, 2.9, 1.9, 0.7)))))
    add(forged("stem", path, sizes, m["rusty"], chamfer=0.28))
    for q, (y, z) in enumerate(((4.7, 46.75), (8.6, 47.05))):
        # Two iron straps round it, their ears bolted through the plate.
        add(hull(f"stem_strap{q}", [(x, yy, zz) for yy in (y - 0.55, y + 0.55) for x, zz in ((-1.35, z + 1.3), (1.35, z + 1.3), (-1.6, z + 0.9), (1.6, z + 0.9),
                                                                                             (-1.6, z - 1.2), (1.6, z - 1.2))], m["iron"], 0.12))
        add(box(f"stem_ear{q}", (-3.1, y - 0.5, BOW + 0.7), (3.1, y + 0.5, BOW + 1.3), m["iron"], 0.12))
        add(fk.bolts(f"stem_bolts{q}", [((x, y, BOW + 1.3), (0, 0, 1)) for x in (-2.45, 2.45)], m["bare"], 0.28, 0.24))
    lamp(m, add)
    # The mooring post, its line out through the hawse slot, an eye in its end.
    px, pz = -3.5, HAWSE[0]
    add(grained(fk.bar("bitt", (px, BOW_DECK - 0.2, pz), (px, BOW_DECK + 2.9, pz), 1.15, 1.15, m["beam"], up=(0, 0, 1), edge=0.14), rng))
    add(fk.pipe("bitt_bar", [(px, BOW_DECK + 2.05, pz - 1.4), (px, BOW_DECK + 2.05, pz + 1.4)], 0.3, m["iron"], sides=7))
    for i in range(3):
        add(ring(f"mooring{i}", (px, BOW_DECK + 0.5 + 0.42 * i, pz), (0.1, 1, 0.06 * (i - 1)), 0.98, 0.22, m["cord"], 12, 4))
    inside, outside = p - n * 1.4, p + n * 0.35
    hang = [tuple(p + n * (0.5 + d) - rise * h + way * -w_) for d, h, w_ in ((0.12, 1.5, 0.1), (0.1, 3.4, 0.35))]
    add(fk.pipe("mooring_line", [(px - 0.9, BOW_DECK + 1.3, pz + 0.3), tuple(inside), tuple(outside), *hang], 0.24, m["cord"], bend=0.6, sides=6, steps=2))
    eye = Vector(hang[-1]) - rise * 0.85
    add(ring("mooring_eye", tuple(eye), tuple(n), 0.75, 0.24, m["cord"], 12, 5))
    # A net rolled up along the bulwark.
    a, b = Vector((-5.6, BOW_DECK + 0.95, 31.2)), Vector((-4.9, BOW_DECK + 0.9, 37.0))
    roll = []
    for q in range(9):
        c, r = a.lerp(b, q / 8), (0.5 if q in (0, 8) else 0.92 if q % 2 else 1.02)
        roll.append([tuple(c + Vector((math.cos(math.tau * k / 10) * r, math.sin(math.tau * k / 10) * r * 0.88, 0))) for k in range(10)])
    add(fk.capped("net_roll", roll, m["cord"], 4.0))
    for q, t in enumerate((0.2, 0.75)):
        add(ring(f"net_tie{q}", tuple(a.lerp(b, t)), (0.12, 0, 1), 1.04, 0.15, m["pelt"], 10, 4))
    anchor_gear(m, add, rng)


def lamp(m, add):
    """The lantern on a chain link under the stem's hook: an amber glass in an iron cage under a hat."""
    x, y, z = LAMP
    add(fk.revolve("lamp_glass", (x, y - 0.95, z), (0, 1, 0), [(0.0, 0.55), (0.15, 0.72), (1.6, 0.72), (1.8, 0.5)], m["amber"], 10))
    add(fk.revolve("lamp_foot", (x, y - 1.25, z), (0, 1, 0), [(0.0, 0.7), (0.05, 0.98), (0.35, 0.98), (0.4, 0.6)], m["iron"], 10))
    add(fk.revolve("lamp_hat", (x, y + 0.8, z), (0, 1, 0), [(0.0, 0.8), (0.0, 1.15), (0.18, 1.12), (0.62, 0.45), (0.95, 0.4), (1.0, 0.2)], m["iron"], 10))
    for q in range(4):
        a = math.tau * (q + 0.5) / 4
        add(fk.bar(f"lamp_bar{q}", (x + math.cos(a) * 0.86, y - 0.95, z + math.sin(a) * 0.86), (x + math.cos(a) * 0.86, y + 0.9, z + math.sin(a) * 0.86), 0.2, 0.2,
                   m["iron"], up=(1, 0, 0.01), edge=0.0))
    add(fk.pipe("lamp_hang", [(x, y + 1.7, z), (x, 16.0, z + 0.05)], 0.12, m["iron"], sides=5))


def anchor():
    """The grapnel stowed in its roller: its hawse, its turn and its ring's place (anchorkit.over_roller)."""
    return anchorkit.over_roller(ANCHOR_X, ROLLER, ROLLER_R, 2.4, math.radians(6), ANCHOR_SCALE)


def gear(name, centre, radius, width, teeth, mat):
    """A cog about an axis across x."""
    out = []
    for i in range(teeth):
        a = math.tau * i / teeth
        for da, r in ((-0.36, 0.0), (-0.2, 1.0), (0.2, 1.0), (0.36, 0.0)):
            rr = radius - 0.42 + 0.42 * r
            b = a + da * math.tau / teeth
            out.append((rr * math.cos(b), rr * math.sin(b)))
    return fk.prism(name, centre, (1, 0, 0), out, width / 2, mat)


def anchor_gear(m, add, rng):
    """The grapnel's gear: a winch off some wreck, two thick iron cheeks with a drum between them, its rope wound on, a big cog on it and a
    pinion with its crank; a roller between two iron cheeks on the bow plate's cap; and the rope from the drum to the stowed grapnel's ring."""
    x, y, z = WINCH
    rope = anchorkit.ROPE_RADIUS * ANCHOR_SCALE
    half = 1.75
    for k, side in enumerate((-1, 1)):
        px = x + side * half
        add(hull(f"winch_cheek{k}", [(px + dx, yy, zz) for dx in (-0.28, 0.28) for yy, zz in ((BOW_DECK - 0.1, z - 2.3), (BOW_DECK - 0.1, z + 2.3),
                                                                                              (y - 0.4, z + 1.5),
                 (y + 1.1, z + 0.75), (y + 1.1, z - 0.75), (y - 0.4, z - 1.5))], m["iron"], 0.12))
        add(fk.revolve(f"winch_boss{k}", (px + side * 0.2, y, z), (side, 0, 0), [(0.0, 0.85), (0.35, 0.8), (0.42, 0.3)], m["bare"], 12))
    add(box("winch_sill", (x - half - 0.7, BOW_DECK - 0.2, z - 2.6), (x + half + 0.7, BOW_DECK + 0.35, z + 2.6), m["beam"], 0.08))
    add(fk.revolve("winch_drum", (x - half + 0.2, y, z), (1, 0, 0), [(0.0, DRUM_R), (2 * half - 0.4, DRUM_R)], m["rusty"], 14))
    turns = 7
    for i in range(turns):
        add(ring(f"winch_rope{i}", (x + (i - (turns - 1) / 2) * 0.4, y, z), (1, 0, 0), DRUM_R + 0.14 + (0.1 if 1 < i < 5 else 0), 0.22, m["cord"], 12, 4))
    gx = x - half - 0.75
    add(gear("winch_cog", (gx, y, z), 2.35, 0.55, 18, m["bare"]))
    add(fk.revolve("winch_cog_hub", (gx - 0.45, y, z), (1, 0, 0), [(0.0, 0.5), (0.05, 0.9), (0.9, 0.9)], m["iron"], 12))
    add(fk.revolve("winch_guard", (gx - 0.55, y, z), (1, 0, 0), [(0.0, 2.75), (1.1, 2.75)], m["yellow"], 26, thickness=0.22, a0=40, a1=150))
    add(gear("winch_pinion", (gx, y + 1.35, z - 2.35), 0.85, 0.7, 8, m["iron"]))
    add(fk.pipe("winch_crank", [(x + half, y + 1.35, z - 2.35), (gx - 0.9, y + 1.35, z - 2.35), (gx - 0.95, y + 0.2, z - 4.1), (gx - 2.2, y + 0.2, z - 4.1)], 0.2,
                m["iron"], bend=0.3, sides=6, steps=2))
    for k, side in enumerate((-1, 1)):
        px = x + side * half
        add(hull(f"winch_arm{k}", [(px + dx, yy, zz) for dx in (-0.2, 0.2) for yy, zz in ((y - 0.6, z - 1.2), (y + 0.6, z - 0.9), (y + 1.85, z - 2.5),
                                                                                          (y + 0.9, z - 2.8))], m["iron"], 0.08))
    rx, ry, rz = ROLLER
    top = HULL.sheer(BOW) + 0.3
    for k, side in enumerate((-1, 1)):
        add(hull(f"roller_cheek{k}", [(rx + side * 0.82 + dx, yy, zz) for dx in (-0.2, 0.2) for yy, zz in ((top - 1.2, BOW - 1.6), (top - 1.2, rz + 1.2),
                 (ry - 0.2, rz + 1.15), (ry + 1.0, rz + 0.5), (ry + 0.95, rz - 0.6), (ry - 0.1, rz - 1.9))], m["iron"], 0.07))
    add(cylinder("roller", ROLLER, ROLLER_R, 1.2, m["beam"], axis="x", segments=12, bevel=0.06))
    add(fk.pipe("roller_pin", [(rx - 1.2, ry, rz), (rx + 1.2, ry, rz)], 0.2, m["bare"], sides=7))
    _, turn, ring_at = anchor()
    tied = Vector(ring_at) + turn @ Vector((0.0, -0.28 * ANCHOR_SCALE, 0.0))
    add(tube("anchor_rope", [(x, y + DRUM_R + 0.2, z + 0.1), tuple(tied)], rope, m["cord"]))


def bag(add, name, at, size, mat, cord, turn=0.0):
    """A full sack lying on its flat side, its neck tied with cord: its middle on the floor at at, size its (length, width, height), turned about
    the upright."""
    x, y, z = at
    long, wide, high = (v / 2 for v in size)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def on(t, u, v):
        return (x + t * long * c - u * s, y + v, z + t * long * s + u * c)
    rows = []
    for t, r in ((-1.0, 0.5), (-0.95, 0.8), (-0.78, 0.97), (-0.35, 1.0), (0.15, 1.0), (0.5, 0.88), (0.72, 0.56), (0.82, 0.24), (0.88, 0.22), (1.02, 0.44)):
        row = []
        for q in range(12):
            a = math.tau * q / 12
            # Squarer than round, and slumped: widest under the middle.
            u, v = (math.copysign(abs(k) ** 0.75, k) for k in (math.cos(a), math.sin(a)))
            k = 1 + 0.16 * noise.noise(Vector((t * 1.6 + x, a, z)))
            row.append(on(t, u * wide * r * k * (1.06 - 0.1 * v), high * 0.94 + v * high * (0.35 + 0.65 * r) * (k if v > 0 else 0.94)))
        rows.append(row)
    add(fk.capped(name, rows, mat))
    add(ring(f"{name}_tie", on(0.85, 0, high * 0.94), (c, 0, s), 0.3 * wide, 0.12, cord, 8, 4))


def bracket(add, name, x, z, top, m):
    """A thwart's trestle at x: two legs under a cross head at top, the after one upright (toes come there), an iron strap down over the planks."""
    for k, (way, foot) in enumerate(((-1, 0.72), (1, 1.35))):
        add(hull(f"{name}_leg{k}", [(x + dx, y, z + way * (w + dz)) for dx in (-0.42, 0.42) for y, w in ((FLOOR - 0.05, foot), (top - 1.0, 0.85))
                                    for dz in (-0.45, 0.45)], m["beam"], 0.07))
    add(box(f"{name}_head", (x - 0.5, top - 1.15, z - 1.75), (x + 0.5, top - 0.5, z + 1.75), m["beam"], 0.08))
    add(fk.sweep(f"{name}_strap", [(x, top - 1.0, z - 1.95), (x, top + 0.07, z - 1.95), (x, top + 0.07, z + 1.95), (x, top - 1.0, z + 1.95)],
                 [(-0.36, -0.08), (0.36, -0.08), (0.36, 0.08), (-0.36, 0.08)], m["iron"], up=(1, 0, 0)))


def build_seats(m):
    """The attachment's two thwarts across the bay, each two heavy planks on three trestles with a hide thrown over it at every place; a rolled net
    stowed under the after one."""
    rng, parts = random.Random(23), []
    add = parts.append
    for r, z in enumerate(ROWS):
        # The left end stops at the bare ribs, the right one at the planking.
        left, right = HULL.half(z, SEAT_TOP) - 1.1, HULL.half(z, SEAT_TOP) - 0.12
        for q, (za, zb) in enumerate(((-1.8, -0.08), (0.08, 1.8))):
            rows = [[(x, SEAT_TOP, z + za), (x, SEAT_TOP, z + zb), (x, SEAT_TOP - 0.55, z + zb), (x, SEAT_TOP - 0.55, z + za)] for x in (-right, 0.0, left)]
            add(plank(f"row{r}_{q}", rows, m["strake"], rng))
        for i, x in enumerate((-6.3, 0.0, 6.3)):
            bracket(add, f"row{r}_trestle{i}", x, z, SEAT_TOP, m)
        for i, x in enumerate((-4.0, 4.0)):
            wide, rows = 2.15 + rng.uniform(-0.1, 0.15), []
            for dz, y in ((-2.25, -1.25 - rng.uniform(0, 0.5)), (-2.0, 0.0), (-1.7, 0.12), (0.0, 0.12), (1.7, 0.12), (2.0, 0.0), (2.25, -1.0 - rng.uniform(0, 0.7))):
                rows.append([(x + wide * k * (1 + 0.05 * rng.uniform(-1, 1)), SEAT_TOP + y + 0.02 * k * k, z + dz + 0.12 * rng.uniform(-1, 1) * abs(k))
                             for k in (1, 0.5, 0, -0.5, -1)])
            add(fk.grid(f"row{r}_hide{i}", rows, m["pelt" if (r + i) % 2 else "hide"], 0.16, outward=(x, SEAT_TOP - 4, z)))
    roll = []
    for q in range(8):
        x, k = -5.6 + 4.9 * q / 7, 0.55 if q in (0, 7) else 0.88 if q % 2 else 0.98
        roll.append([(x, FLOOR + 0.95 + math.sin(math.tau * i / 9) * k * 0.95, ROWS[0] - 0.1 + math.cos(math.tau * i / 9) * k) for i in range(9)])
    add(fk.capped("stowed_net", roll, m["cord"], 4.0))
    for q, x in enumerate((-4.7, -1.8)):
        add(ring(f"stowed_tie{q}", (x, FLOOR + 0.95, ROWS[0] - 0.1), (1, 0, 0), 0.98, 0.14, m["pelt"], 10, 4))
    return settled(parts)


# The cargo's pole across the bare hoop, its height, and how many of the net's meshes go across and along.
NET_POLE, NET = 12.4, (8, 9)


def build_cargo(m):
    """The attachment's cargo: crates, casks and sacks on the bay's floor under one net, which hangs from a pole lashed across the bare hoop, lies
    over the load and is made fast along the right gunwale, to the ribs on the left and to the bow deck's edge."""
    rng, parts = random.Random(7), []
    add = parts.append
    # The load, and what of it the net lies on: (x0, x1, z0, z1, top).
    load = []

    def chest(name, x0, x1, z0, z1, y, top, mat):
        crate(add, name, (x0, y, z0), (x1, top, z1), m[mat], m["iron"], slat=0.42)
        load.append((x0, x1, z0, z1, top + 0.15))

    def barrel(name, x, z, r, h, y=FLOOR):
        cask(add, name, (x, y, z), r, h, m)
        load.append((x - r * 0.85, x + r * 0.85, z - r * 0.85, z + r * 0.85, y + h))

    def sack(name, x, y, z, size, mat, turn):
        bag(add, name, (x, y, z), size, m[mat], m["cord"], turn)
        load.append((x - 1.6, x + 1.6, z - 1.5, z + 1.5, y + size[2]))
    # Highest on the left, where the gap in the side shows it, and lower towards the bow.
    chest("chest0", 1.2, 7.0, 12.4, 17.6, FLOOR, 4.7, "strake")
    chest("chest1", -4.3, 0.7, 12.7, 17.2, FLOOR, 4.3, "beam")
    chest("chest2", 1.9, 6.3, 12.9, 17.1, 4.7, 8.1, "deck")
    chest("chest3", -2.9, 2.5, 18.7, 22.4, FLOOR, 3.4, "deck")
    barrel("barrel0", -6.4, 14.4, 1.75, 3.9)
    barrel("barrel1", 5.0, 20.0, 1.8, 4.1)
    barrel("barrel2", -5.1, 19.6, 1.55, 3.4)
    sacks = ((-1.75, 3.4, 20.5, (5.3, 3.0, 2.1), "sack", 84), (1.35, 3.4, 20.7, (5.2, 3.0, 1.9), "sack", -97),
             (-1.9, 4.3, 14.9, (5.4, 3.4, 2.0), "sack", 8), (-1.3, FLOOR, 24.9, (5.4, 3.4, 2.1), "pelt", 6),
             (3.9, FLOOR, 24.6, (4.6, 3.2, 2.0), "sack", 102), (-5.2, FLOOR, 23.7, (4.6, 3.0, 1.9), "sack", 76))
    for i, (x, y, z, size, mat, turn) in enumerate(sacks):
        sack(f"bag{i}", x, y, z, size, mat, turn)
    # The net's edges, then the net let down on the load between them.
    nu, nv, fine = *NET, 4
    us, vs = nu * fine + 1, nv * fine + 1
    zs = np.linspace(10.15, BOW_DECK_Z - 0.35, vs)
    right, left = np.array([HULL.beam(z) - 1.25 for z in zs]), np.array([HULL.beam(z) - 1.55 for z in zs])
    pole = arch(HOOPS[-1][0], 14.0).x - 0.9
    right[0] = left[0] = pole
    X = np.array([[-right[j] + (right[j] + left[j]) * i / (us - 1) for i in range(us)] for j in range(vs)])
    Z = np.repeat(zs[:, None], us, 1)
    over = np.full((vs, us), FLOOR + 0.2)
    for x0, x1, z0, z1, top in load:
        on = (X > x0 - 0.35) & (X < x1 + 0.35) & (Z > z0 - 0.35) & (Z < z1 + 0.35)
        over[on] = np.maximum(over[on], top + 0.16)
    Y = np.maximum(over, 7.0)
    edge = np.zeros_like(over, bool)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    Y[-1, :] = BOW_DECK + 0.2
    Y[:, 0] = Y[:, -1] = [HULL.sheer(z) + 0.55 for z in zs]
    Y[0, :] = NET_POLE - 0.35 - 0.25 * np.abs(np.sin(np.linspace(0, math.pi * nu, us)))
    # The way down from the pole to the gunwales at its ends.
    for j in range(1, fine + 1):
        k = 1 - j / (fine + 1)
        Y[j, 0] += (Y[0, 0] - Y[j, 0]) * k * k
        Y[j, -1] += (Y[0, -1] - Y[j, -1]) * k * k
    for _ in range(700):
        mean = Y.copy()
        mean[1:-1, 1:-1] = (Y[:-2, 1:-1] + Y[2:, 1:-1] + Y[1:-1, :-2] + Y[1:-1, 2:]) / 4 - 0.02
        Y = np.where(edge, Y, np.maximum(mean, over))

    def at(i, j):
        return (float(X[j, i]), float(Y[j, i]), float(Z[j, i]))
    strands = 0
    for way in (1, -1):
        for start in range(-nv, nu + 1) if way > 0 else range(0, nu + nv + 1):
            line = [(i, j) for j in range(vs) if 0 <= (i := start * fine + way * j) < us]
            if len(line) > fine:
                add(fk.pipe(f"net{strands}", [at(i, j) for i, j in line[::2] + ([line[-1]] if len(line) % 2 == 0 else [])], 0.13, m["cord"], bend=0.05, sides=4,
                            steps=1))
                strands += 1
    rim = [at(i, 0) for i in range(0, us, 2)] + [at(us - 1, j) for j in range(2, vs, 2)]
    rim += [at(i, vs - 1) for i in range(us - 3, -1, -2)] + [at(0, j) for j in range(vs - 3, 0, -2)]
    add(fk.sweep("net_rim", rim, [(math.cos(math.tau * q / 5) * 0.2, math.sin(math.tau * q / 5) * 0.2) for q in range(5)], m["cord"], closed=True,
                 up=(0.05, 1, 0.1)))
    z = HOOPS[-1][0] + 0.75
    add(grained(fk.pipe("net_pole", [(-pole - 1.2, NET_POLE, z), (pole + 1.2, NET_POLE + 0.1, z)], 0.36, m["beam"], sides=8), rng))
    for q, x in enumerate((-arch(HOOPS[-1][0], 14.0).x + 0.45, arch(HOOPS[-1][0], 14.0).x - 0.45)):
        for dy in (-0.2, 0.2):
            add(ring(f"net_lash{q}{dy}", (x, NET_POLE + dy, z - 0.35), (0.15 * dy, 1, 0.1), 0.95, 0.16, m["cord"], 10, 4))
    for i in range(0, us, fine):
        x, y, z_ = at(i, 0)
        add(ring(f"net_hang{i}", (x, NET_POLE + 0.02, z), (1, 0, 0), 0.48, 0.12, m["cord"], 8, 4))
    for q, j in enumerate(range(fine * 2, vs - 1, fine * 2)):
        # Hooks on the right gunwale, turns round the ribs' rope on the left.
        x, y, z_ = at(0, j)
        add(fk.pipe(f"net_hook{q}", [(x - 0.55, y - 0.25, z_), (x - 0.1, y - 0.25, z_), (x + 0.2, y + 0.1, z_), (x + 0.05, y + 0.4, z_), (x - 0.3, y + 0.35, z_)],
                    0.13, m["iron"], bend=0.25, sides=5, steps=1))
    return settled(parts)


def build_turret(m):
    """The attachment's gun pedestal in the middle of the bay: a squared post on crossed sills, braced and strapped with iron, the gun's foot on the
    plate on its head (TURRET); its gunner's stool ahead of it, a sawn cask under a hide; its chest on the right, long bolts in their rests on the
    left."""
    rng, parts = random.Random(31), []
    add = parts.append
    tx, ty, tz = TURRET
    add(grained(fk.bar("sill_along", (0, FLOOR + 0.48, tz - 4.6), (0, FLOOR + 0.48, tz + 2.5), 1.7, 1.24, m["beam"], edge=0.1), rng))
    add(grained(fk.bar("sill_across", (-4.6, FLOOR + 0.47, tz), (4.6, FLOOR + 0.47, tz), 1.7, 1.06, m["beam"], edge=0.1), rng))
    add(grained(fk.bar("post", (0, FLOOR + 0.3, tz), (0, ty - 0.45, tz), 2.5, 2.5, m["strake"], up=(0, 0, 1), edge=0.28), rng))
    for i, (dx, dz) in enumerate(((-4.0, 0), (4.0, 0), (0, -4.0), (0, 2.1))):
        way = Vector((dx, 0, dz)).normalized()
        foot, head = Vector((dx, FLOOR + 1.05, tz + dz)) - way * 0.3, Vector((0, ty - 2.5 if dz < 2 else 3.6, tz)) + way * 1.15
        add(grained(fk.bar(f"brace{i}", tuple(foot), tuple(head), 1.0, 0.95, m["beam"], up=(-way.z, 0, way.x), edge=0.1), rng))
    for i, y in enumerate((3.9, ty - 1.35)):
        add(box(f"band{i}", (-1.37, y - 0.38, tz - 1.37), (1.37, y + 0.38, tz + 1.37), m["iron"], 0.12))
        add(fk.bolts(f"band_bolts{i}", [((sx * 1.37, y, tz + dz), (sx, 0, 0)) for sx in (-1, 1) for dz in (-0.6, 0.6)], m["bare"], 0.2, 0.18))
    add(fk.revolve("head", (0, ty - 0.55, tz), (0, 1, 0), [(0.0, 1.6), (0.06, 2.15), (0.5, 2.15), (0.55, 1.9)], m["iron"], 18))
    add(fk.bolts("head_bolts", [((math.cos(a) * 1.78, ty - 0.02, tz + math.sin(a) * 1.78), (0, 1, 0)) for a in np.arange(0, 6.2, math.tau / 6)], m["bare"], 0.2,
                 0.16))
    for k, (x, z) in enumerate(((-4.1, tz), (4.1, tz), (0, tz - 4.1))):
        # Each sill's end strapped down to the floor.
        across = (0.45, 1.0) if x else (1.0, 0.45)
        add(box(f"sill_strap{k}", (x - across[0], FLOOR - 0.2, z - across[1]), (x + across[0], FLOOR + 1.14, z + across[1]), m["iron"], 0.08))
    cask(add, "stool", (0, FLOOR, GUNNER_Z), 1.85, SEAT_TOP - FLOOR - 0.3, m)
    add(fk.revolve("stool_hide", (0, SEAT_TOP - 0.62, GUNNER_Z), (0, 1, 0), [(0.0, 1.86), (0.36, 1.9), (0.62, 1.5), (0.66, 0.2)], m["pelt"], 12))
    crate(add, "bolt_chest", (-7.3, FLOOR, 16.6), (-4.9, 3.2, 23.8), m["strake"], m["iron"], slat=0.4)
    for i, (y, x) in enumerate(((1.62, 5.6), (1.62, 6.5), (2.35, 6.05))):
        a, b = (x, y, 13.4 + 0.3 * i), (x, y, 24.4 + 0.25 * i)
        add(grained(fk.pipe(f"bolt{i}", [a, b], 0.24, m["strake"], sides=6), rng))
        add(fk.revolve(f"bolt_head{i}", b, (0, 0, 1), [(-0.4, 0.3), (0.0, 0.42), (1.5, 0.05)], m["bare"], 6))
        add(hull(f"bolt_vanes{i}", [(x + dx, y + dy, a[2] + dz) for dx, dy in ((-0.6, 0), (0.6, 0), (0, 0.04), (0, -0.04)) for dz in (0.2, 1.9)], m["pelt"], 0))
    for i, z in enumerate((15.6, 22.2)):
        add(box(f"bolt_rest{i}", (4.9, FLOOR - 0.05, z - 0.45), (7.2, FLOOR + 0.8, z + 0.45), m["beam"], 0.08))
        for x in (5.0, 7.1):
            add(box(f"bolt_peg{i}{x}", (x - 0.2, FLOOR + 0.6, z - 0.3), (x + 0.2, FLOOR + 2.0, z + 0.3), m["beam"], 0.05))
    return settled(parts)


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

def hung_at(side, z, y, foot, out):
    """The outside of a sheet hung over the gunwale on side, out off its edge: upright from there up, below it leaning in towards the planking at
    its foot (a game y), a short one only a little: folded sharper than it is thick it couldn't be cut."""
    g, x = HULL.sheer(z), HULL.beam(z) + out
    if y < g:
        x += max((HULL.side(z, foot) + 0.95 - x) / (g - foot), -0.45) * (g - y)
    return Vector((side * x, y, z))


def sheet(add, name, m, mat, side, za, zb, foot, tops, dogs, out=1.0, thick=0.42, slot=0.45, rim="rusty"):
    """A sheet hung over the gunwale on side as the right flank's plate is, by iron dogs at the z of dogs: from foot (a game y) up to tops (its
    height over the gunwale from za to zb). slot: how far up from its foot to the gunwale the dogs' ends go in. Returns the slots' ends."""
    zs = np.linspace(za, zb, max(5, round((zb - za) / 1.7)))
    over = np.interp(zs, np.linspace(za, zb, len(tops)), tops)
    rows = [[tuple(hung_at(side, z, foot + (HULL.sheer(z) - foot) * t, foot, out)) for z in zs] for t in (0.0, 0.35, 0.7, 1.0)]
    rows += [[tuple(hung_at(side, z, HULL.sheer(z) + h * t, foot, out)) for z, h in zip(zs, over)] for t in (0.5, 1.0)]
    plate = fk.grid(name, rows, m[mat], thick, outward=(0, 3, (za + zb) / 2))
    if mat == "iron":
        plain(plate)
    plate = fk.crumple(rimmed(plate, m[rim]), 0.07, 2.4, za)
    places = [(z, foot + (HULL.sheer(z) - foot) * slot) for z in dogs]
    fk.cut(plate, *(fk.prism(f"{name}_slit{q}", tuple(hung_at(side, z, y, foot, out)), (side, 0.12, 0), fk.slit(2.3, 0.95, steps=2), 1.0)
                    for q, (z, y) in enumerate(places)), inside=m[rim])
    add(plate)
    for q, (z, y) in enumerate(places):
        dog(add, f"{name}_dog{q}", m, side, z, HULL.sheer(z) + float(np.interp(z, zs, over)), y, foot, out, thick)
    return [(tuple(hung_at(side, z + d, y - 0.4, foot, out)), 0.8, 2.4) for z, y in places for d in (-1.0, 1.0)]


def dog(add, name, m, side, z, top, slot, foot, out, thick):
    """An iron dog: its foot bolted on the gunwale, up inside a hung sheet, over its top and down the outside, its end turned into the slot."""
    g = HULL.sheer(z) + 0.6
    middle = abs(hung_at(side, z, top, foot, out).x) - thick / 2
    path = [(middle - 2.2, g), (middle - 0.62, g), (middle - 0.62, top - 0.1)] if top > g + 0.5 else [(middle - 2.2, g), (middle - 0.8, max(g, top + 0.2))]
    path += [(middle + math.cos(a) * 0.6, top - 0.05 + math.sin(a) * 0.62) for a in np.radians((150, 110, 70, 30))]
    for y in np.linspace(top - 0.5, slot + 0.55, 4):
        path.append((abs(hung_at(side, z, y, foot, out).x) + 0.25, y))
    x = abs(hung_at(side, z, slot, foot, out).x)
    path += [(x + 0.1, slot + 0.12), (x - thick - 0.35, slot)]
    add(forged(name, [(side * px, py, z) for px, py in path], [(1.15, 0.42)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.22))
    add(fk.bolts(f"{name}_bolts", [((side * (middle - 1.65), g + 0.2, z + dz), (0, 1, 0)) for dz in (-0.28, 0.28)], m["bare"], 0.2, 0.18))


def lashed(add, name, m, z, low, high, side=1, turns=2, width=0.34):
    """Turns of rope at z round two points of a frame's section: from (x, y) low to (x, y) high, its corners."""
    (x0, y0), (x1, y1) = low, high
    for t in range(turns):
        zz = z + (t - (turns - 1) / 2) * width
        path = [(side * x0, y0, zz), (side * x0, y1, zz + 0.1), (side * x1, y1, zz + 0.1), (side * x1, y0, zz)]
        add(fk.sweep(f"{name}{t}", path, [(math.cos(math.tau * q / 5) * 0.16, math.sin(math.tau * q / 5) * 0.16) for q in range(5)], m["cord"], closed=True,
                     up=(0, 0, 1)))


def screen_at(side, z, a, lift):
    """A point lift off the outside of the hoops at z, a degrees up round them from the gunwale on side."""
    p = arch(z, a if side > 0 else 180 - a, lift)
    p.z = z + lean(z) * max(0.0, p.y - HOOP_BASE) / 11
    return p


def build_scrap(m):
    """The scrap plates: a wreck's painted sheet hung over the right gunwale beside the helmsman and an iron one over the left beside the passengers,
    both by dogs; boards that don't match, lashed over the bare ribs, to the hoops on the right, over the hide, and to two stakes over the tank."""
    rng, parts = random.Random(41), []
    add = parts.append
    spots = sheet(add, "scrap_right", m, "skin", -1, -37.4, -27.6, 3.2, (2.1, 2.7, 2.7, 2.6, 1.7), (-35.2, -30.0))
    sheet(add, "scrap_left", m, "iron", 1, -17.0, -9.4, 1.4, (2.9, 3.1, 3.1, 2.2), (-15.3, -11.2))
    # Over the ribs, each a little askew; the ropes hold them to the ribs.
    for i, (za, zb, k0, k1, skew, mat) in enumerate(((9.6, 23.4, 0.665, 0.8, 0.03, "strake"), (15.8, 28.6, 0.85, 0.985, -0.03, "beam"))):
        rows = []
        for q in range(6):
            t = q / 5
            z, dk = za + (zb - za) * t, skew * (t - 0.5)
            rows.append([side_at(1, z, k0 + dk, 0.62), side_at(1, z, k1 + dk, 0.62), side_at(1, z, k1 + dk, 0.16), side_at(1, z, k0 + dk, 0.16)])
        add(plank(f"scrap_gap{i}", rows, m[mat], rng))
        for j in range(5):
            z = GAP[0] + 1.7 + j * (GAP[1] - GAP[0] - 3.4) / 4
            if za + 0.8 < z < zb - 0.8 and (i + j) % 2 == 0:
                dk = skew * ((z - za) / (zb - za) - 0.5)
                a, b = side_at(1, z, k0 + dk - 0.015, 0.82), side_at(1, z, k1 + dk + 0.015, -1.65)
                lashed(add, f"scrap_gap_rope{i}{j}", m, z, a[:2], (b[0], side_at(1, z, k1 + dk + 0.015, 0.82)[1]))
    # Along the hoops over the hide.
    for i, (za, zb, a0, a1, mat) in enumerate(((-22.0, -3.6, 5.2, 12.0, "deck"), (-15.0, 4.0, 13.8, 21.0, "beam"))):
        rows = []
        for z in np.linspace(za, zb, 6):
            rows.append([tuple(screen_at(-1, z, a, lift)) for a, lift in ((a0, 1.65), (a1, 1.55), (a1, 1.1), (a0, 1.2))])
        add(plank(f"scrap_board{i}", rows, m[mat], rng))
        for j, h in enumerate(HOOPS[:4]):
            if za + 0.5 < h[0] < zb - 0.5:
                p, q = screen_at(-1, h[0], a0 - 0.6, 1.85), screen_at(-1, h[0], a1 + 0.6, 0.75)
                lashed(add, f"scrap_board_rope{i}{j}", m, h[0] + 0.1, (-p.x, p.y), (-q.x, q.y), side=-1)
    # Over the tank.
    for i, z in enumerate((-41.8, -29.2)):
        x, y = HULL.beam(z), HULL.sheer(z) + 0.62
        add(forged(f"scrap_stake{i}", [(x - 1.3, y, z), (x + 0.4, y, z), (x + 0.85, y + 0.4, z), (x + 0.9, y + 3.1, z)], [(1.0, 0.44)] * 4, m["iron"],
                   side=(0, 0, 1), chamfer=0.22))
        add(fk.bolts(f"scrap_stake_bolts{i}", [((x - 0.8, y + 0.2, z + dz), (0, 1, 0)) for dz in (-0.25, 0.25)], m["bare"], 0.2, 0.18))
        lashed(add, f"scrap_stake_rope{i}", m, z, (x + 1.8, y + 0.55), (x + 0.55, y + 2.95), width=0.4)
    rows = []
    for z in np.linspace(-43.4, -27.4, 5):
        x, y = HULL.beam(z) + 1.2, HULL.sheer(z) + 0.62
        rows.append([(x + 0.45, y + 0.65, z), (x + 0.45, y + 2.85, z), (x, y + 2.85, z), (x, y + 0.65, z)])
    add(plank("scrap_tank_board", rows, m["beam"], rng))
    return settled(parts), spots


# The plates' screens along the shelter: the angles round the hoops (screen_at) of their boards' edges over the skirt that hangs outside the gunwale, the
# last pair above the slit on the left; how far off the hoops they lie: clear of the hide and its ties on the right.
SCREEN, SCREEN_LIFT = (3.5, 10.5, 17.8, 20.2, 28.6), {1: (0.55, 0.45, 0.4, 0.4, 0.4), -1: (1.5, 1.25, 1.15, 1.15, 1.0)}


def screen_edges(side, z):
    """The boards' edges at z from the skirt's foot outside the gunwale up, points on their inside."""
    foot = Vector((side * (HULL.beam(z) + 1.2), HULL.sheer(z) - 0.95, z))
    edges = [screen_at(side, z, a, lift) for a, lift in zip(SCREEN, SCREEN_LIFT[side])]
    return [foot, foot.lerp(edges[0], 0.5), *edges]


def screen_board(side, zs, low, high, out=0.0):
    """The rows (plank) of a lapped board of the screens over zs, between two of their edges: its foot standing out over the board below."""
    rows = []
    for z in zs:
        a, b = (screen_edges(side, z)[k] for k in (low, high))
        up = Vector((b.x - a.x, b.y - a.y, 0)).normalized()
        n = Vector((up.y, -up.x, 0)) * (1 if up.y * side > 0 else -1)
        a = a - up * 0.22
        rows.append([tuple(a + n * (0.72 + out)), tuple(b + n * (0.46 + out)), tuple(b + n * (0.02 + out)), tuple(a + n * (0.28 + out))])
    return rows


def build_plates(m):
    """The armour plates: a fitted row along both sides. By the stern deck tall iron sheets over the gunwales, on dogs, the tank under them in a shell;
    along the shelter screens of lapped boards on iron stays from outside the gunwale up to the hide, a door in the left one and an iron plate in
    the right, and a breastwork across its front with the way through on the left; iron on the strakes under them; a hatch of boards over the bare
    ribs; a sheet on either side of the bow deck's edge."""
    rng, parts = random.Random(57), []
    add = parts.append
    # The stern.
    for i, (za, zb, dogs) in enumerate(((-43.7, -35.3, (-41.6, -37.2)), (-35.1, -26.2, (-32.8, -28.4)))):
        tops = [12.6 - HULL.sheer(z) for z in np.linspace(za, zb, 5)]
        sheet(add, f"plate_right{i}", m, "iron", -1, za, zb, 2.4, tops, dogs, slot=0.55)
    for i, (za, zb, dogs) in enumerate(((-43.7, -35.9, (-42.0, -37.6)), (-35.7, -26.2, (-33.6, -27.9)))):
        tops = [12.6 - HULL.sheer(z) for z in np.linspace(za, zb, 5)]
        sheet(add, f"plate_left{i}", m, "iron", 1, za, zb, 6.4, tops, dogs, out=1.7, slot=0.45)
    a, b = Vector(TANK[0]), Vector(TANK[1])
    way = (b - a).normalized()
    across = Vector((0, 1, 0)).cross(way).normalized()
    across = across if across.x > 0 else -across
    def round_tank(t, ang, out):
        """A point out off the tank's side, a share t along it and ang degrees up round it."""
        return a.lerp(b, t) + (across * math.cos(math.radians(ang)) + Vector((0, 1, 0)) * math.sin(math.radians(ang))) * (TANK_R + out)

    rows = [[tuple(round_tank(t, ang, 0.75)) for t in np.linspace(0.03, 0.99, 8)] for ang in range(-62, 63, 14)]
    add(fk.crumple(rimmed(plain(fk.grid("tank_shell", rows, m["iron"], 0.38, outward=tuple(a.lerp(b, 0.5)))), m["rusty"]), 0.06, 2.4, 1.0))
    # It hangs from the sheets over it by two straps, their ends turned in under its foot.
    for i, t in enumerate((0.13, 0.86)):
        z = a.lerp(b, t).z
        path = [hung_at(1, z, y, 6.4, 1.7) + Vector((0.22, 0, 0)) for y in (9.0, 7.6, 6.7)]
        path += [round_tank(t, ang, 1.0) for ang in (48, 28, 6, -16, -38, -58)] + [round_tank(t, -72, 0.55)]
        add(forged(f"tank_strap{i}", [(q.x, q.y, z) for q in path], [(1.05, 0.34)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.22))
        add(fk.bolts(f"tank_strap_bolts{i}", [((q.x + 0.15, q.y, z), (1, 0, 0)) for q in (path[0] - Vector((0, 0.45, 0)), path[1] - Vector((0, 0.2, 0)))], m["bare"],
                     0.26, 0.2))
    # The screens.
    ends = (HOOPS[0][0] - 1.6, HOOPS[3][0] + 1.2)
    joints = [h[0] for h in HOOPS[:4]]
    for side in (-1, 1):
        # On the left a slit under the top board.
        for k, (low, high) in enumerate(((0, 1), (1, 2), (2, 3), (3, 4), (5 if side > 0 else 4, 6))):
            first, last = (z + rng.uniform(-0.3, 0.3) for z in ends)
            between = joints[1:3] if side > 0 or k in (2, 3) else joints[1:2]
            if side < 0 and k < 2:
                last = PLATE[0] - 0.3       # from there on the ancient plate hangs
            cuts = [first, *between, last]
            for q, (za, zb) in enumerate(zip(cuts, cuts[1:])):
                door = side > 0 and q == 1 and k < 4
                if side < 0 and k in (2, 3) and q == 1:
                    continue        # the iron plate
                gap = 0.28 if door else 0.05
                zs = np.linspace(za + gap, zb - gap, max(2, round((zb - za) / 3.7) + 1))
                add(plank(f"screen{side}_{k}_{q}", screen_board(side, zs, low, high, 0.2 if door else 0.0), m["strake" if (k + q) % 3 else "beam"], rng, edge=0.07,
                          shade=(0.62, 0.84)))
        for i, h in enumerate(HOOPS[:4]):
            # The stays, from a foot under the skirt up over the boards; the right front one from over the ancient plate's rim.
            edges, path = screen_edges(side, h[0]), []
            for k, p in enumerate(edges):
                q = edges[min(k + 1, len(edges) - 1)] - edges[max(k - 1, 0)]
                up = Vector((q.x, q.y, 0)).normalized()
                n = Vector((up.y, -up.x, 0)) * (1 if up.y * side > 0 else -1)
                path.append(p + n * 0.88 - Vector((0, 0.35 if k == 0 else 0, 0)))
            low = 2 if side < 0 and i == 3 else 0
            add(forged(f"stay{side}_{i}", [tuple(p) for p in path[low:]], [(0.95, 0.36)] * (len(path) - low), m["iron"], side=(0, 0, 1), chamfer=0.2))
            add(fk.bolts(f"stay_bolts{side}_{i}", [(tuple(path[k] + Vector((side * 0.16, 0.05, 0))), (side, 0.25, 0)) for k in (1, 3, 6) if k >= low],
                         m["bare"], 0.24, 0.2))
    z0, z1 = joints[1] + 0.55, joints[2] - 0.55
    rows = [[tuple(Vector(r[c])) for r in screen_board(-1, np.linspace(z0, z1, 6), low, high)] for low, high, c in ((2, 3, 0), (2, 3, 1), (3, 4, 1))]
    plate = fk.crumple(rimmed(plain(fk.grid("screen_plate", rows, m["iron"], 0.4, outward=(0, 9, -9))), m["rusty"]), 0.06, 2.4, 3.0)
    add(plate)
    zs = (z0 + 0.6, (z0 + z1) / 2, z1 - 0.6)
    nails = [r[0] for r in screen_board(-1, zs, 2, 3)] + [r[1] for r in screen_board(-1, zs, 3, 4)]
    add(fk.bolts("screen_nails", [(tuple(Vector(p) + Vector((0, 0.45 if i < 3 else -0.45, 0))), (-1, 0.1, 0)) for i, p in enumerate(nails)], m["bare"], 0.28, 0.24))
    # The door's straps and its ring.
    for i, z in enumerate((joints[1] + 1.7, joints[2] - 1.7)):
        path = [r[c] for (low, high) in ((0, 1), (1, 2), (2, 3), (3, 4)) for r in screen_board(1, (z,), low, high, 0.36) for c in (0, 1)]
        add(forged(f"door_strap{i}", [path[0], path[2], path[4], path[6], path[7]], [(0.8, 0.26)] * 5, m["iron"], side=(0, 0, 1), chamfer=0.2))
    p = Vector(screen_board(1, ((joints[1] + joints[2]) / 2 - 1.2,), 2, 3, 0.3)[0][0]) + Vector((0.1, 0.5, 0))
    add(ring("door_ring", tuple(p), (1, 0.1, 0), 0.5, 0.12, m["bare"], 12, 5))
    # The breastwork, against the back of the shelter's front hoop.
    z = HOOPS[3][0] - 0.95
    for i, (y0, y1) in enumerate(((FLOOR + 0.05, 3.25), (3.35, 5.85), (5.95, 8.75), (8.85, 11.6))):
        xs = [-(HULL.half(z, (y0 + y1) / 2) - 0.25) if y1 < 6.5 else -9.5, -3.2, 3.6 + rng.uniform(-0.3, 0.25)]
        mat = "strake" if i % 2 else "beam"
        add(plank(f"breast{i}", [[(x, y0, z + 0.22), (x, y1, z + 0.22), (x, y1, z - 0.22), (x, y0, z - 0.22)] for x in xs], m[mat], rng, shade=(0.62, 0.84)))
    for i, x in enumerate((-3.4, 2.7)):
        add(box(f"breast_post{i}", (x - 0.45, FLOOR - 0.05, z - 1.05), (x + 0.45, 11.9, z - 0.2), m["beam"], 0.08))
        add(fk.bolts(f"breast_bolts{i}", [((x, y, z + 0.22), (0, 0, 1)) for y in (2.0, 4.7, 7.4, 10.2)], m["bare"], 0.26, 0.2))
    # On the strakes.
    for side, runs in ((-1, ((-25.9, -14.4), (-14.2, -4.2))), (1, ((-25.9, -14.4), (-14.2, -2.6), (-2.4, 9.4)))):
        for i, (za, zb) in enumerate(runs):
            zs = np.linspace(za, zb, 6)
            rows = [[tuple(side_at(side, z, share(z, 0.7) + (share(z, HULL.sheer(z) - 1.25) - share(z, 0.7)) * t, 0.98)) for z in zs] for t in (0.0, 0.5, 1.0)]
            add(fk.crumple(rimmed(plain(fk.grid(f"flank{side}_{i}", rows, m["iron"], 0.42, outward=(0, 2, (za + zb) / 2))), m["rusty"]), 0.06, 2.4, za))
            spots = []
            for zz in (za + 0.8, (za + zb) / 2, zb - 0.8):
                for t in (0.14, 0.86):
                    q, n, _, _ = side_frame(side, zz, share(zz, 0.7) + (share(zz, HULL.sheer(zz) - 1.25) - share(zz, 0.7)) * t, 0.98)
                    spots.append((tuple(q), tuple(n)))
            add(fk.bolts(f"flank_nails{side}_{i}", spots, m["bare"], 0.3, 0.22))
    # The hatch over the ribs: three lapped boards on straps that turn on pins in the strake under them, hooked over the ribs' rope.
    za, zb = GAP[0] + 0.35, GAP[1] - 0.35
    for i, (k0, k1) in enumerate(((0.585, 0.725), (0.71, 0.855), (0.84, 0.99))):
        zs = np.linspace(za, zb, 5)
        add(plank(f"hatch{i}", [[side_at(1, z, k0, 0.92), side_at(1, z, k1, 0.72), side_at(1, z, k1, 0.3), side_at(1, z, k0, 0.42)] for z in zs],
                  m["beam" if i == 1 else "strake"], rng, shade=(0.62, 0.84)))
    for i, z in enumerate((za + 2.6, (za + zb) / 2, zb - 2.6)):
        path = [side_at(1, z, k, o) for k, o in ((0.43, 0.6), (0.5, 0.85), (0.585, 1.05), (0.72, 1.02), (0.86, 1.0), (1.0, 0.92))]
        x, y, _ = path[-1]
        path += [(x - 0.25, y + 0.42, z), (x - 1.0, y + 0.5, z), (x - 1.35, y + 0.1, z)]
        add(forged(f"hatch_strap{i}", path, [(0.95, 0.3)] * len(path), m["iron"], side=(0, 0, 1), chamfer=0.2))
        x, y, _ = side_at(1, z, 0.43, 0.62)
        add(fk.pipe(f"hatch_pin{i}", [(x, y, z - 0.95), (x, y, z + 0.95)], 0.3, m["bare"], sides=7))
    # By the bow deck.
    sheet(add, "plate_fore_left", m, "iron", 1, 28.3, 35.6, 2.6, (1.9, 1.9, 1.6, 1.0), (30.8, 33.9))
    sheet(add, "plate_fore_right", m, "iron", -1, 29.9, 35.6, 2.6, (1.9, 1.7, 1.0), (32.6,))
    return settled(parts), []


def grime(p):
    """The dirt at a game point by its height (a vertex colour factor, 1 clean): darker at and under the water line."""
    return 0.7 + 0.3 * max(0.0, min(1.0, (p[1] - WATER + 0.5) / 3))


def dirt(p):
    """The dirt on the boat: as grime, and uneven all over."""
    k = noise.noise(Vector((p[0] / 7, p[1] / 5, p[2] / 9)))
    return grime(p) * (0.93 + 0.14 * k)


def rust_spots():
    """Where the boat's wrecks' paint rusts (rusted): in runs down from the plate's slots and nails, from where it was torn off, and under the tank's
    bands."""
    za, zb = PLATE
    spots = [(plate_at(z + d, t - 0.06), 0.85, 2.6) for z, t in PLATE_SLOTS for d in (-1.35, 1.35)]
    spots += [(plate_at(z, t), 0.7, 1.6) for z in (za + 1.0, zb - 1.5) for t in (0.34, 0.56, 0.78)]
    spots += [(plate_at(z, 1.0 + h), 1.3, 1.5) for z, h in ((20.4, 0.24), (23.4, 0.12), (26.6, 0.04))]
    a, b = Vector(TANK[0]), Vector(TANK[1])
    for t in (0.24, 0.76):
        c = a.lerp(b, t)
        spots += [((c.x + 1.5, c.y + 0.9, c.z + d), 0.7, 1.8) for d in (-0.8, 0.8)]
    return spots


def rusted(spots):
    """The dirt with rust on the wrecks' paint at spots: (a game point, its radius, how far down it runs)."""
    def fn(p, name):
        base = dirt(p)
        k = 0.0
        if name == "Skin":
            for c, r, run in spots:
                across, down = math.hypot(p[0] - c[0], p[2] - c[2]) / r, c[1] - p[1]
                if across < 1 and -r < down < run:
                    k = max(k, (1 - across) * (1 - down / run if down > 0 else 1 + down / r))
        k = min(1.0, 1.5 * k)
        return tuple(base * (1 + (c - 1) * k) for c in (0.74, 0.56, 0.45))
    return fn


def stock_engine(mat):
    """The stock engine's mesh (build_engines.py's, in the mod folder) on the long-tail where the game draws it: for the window's picture."""
    bm = bmesh.new()
    for part in ogre_mesh.read(mod_file(os.path.join(OUT_DIR, "madbeep_engine_thumper.mesh"))):
        verts = [bm.verts.new(B(Vector(p) + Vector(PIVOT))) for p in part.positions]
        for t in part.triangles:
            bm.faces.new([verts[i] for i in t])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    return mesh_object("stock_engine", bm, mat)


def main():
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepCod"
    m = dict(looks(), amber=materials()["amber"])
    used, objects = [], {}
    extras, tiers = ("seats", "cargo", "turret"), ("scrap", "plates")
    body = build_body(m)
    # The parts that swing or stand on the long-tail, each with its own origin.
    tail, bearers = join("tail", taken(body, "tail_")), join("bearers", build_bearers(m))
    for name, ob, origin in (("tail", tail, PIVOT), ("bearers", bearers, (0, 0, 0))):
        bake_vertex_ao(ob)
        used += export_part(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cod_{name}.mesh"), origin, dirt)
    bearers.hide_render = True
    for name, (parts, spots) in (("body", (body, rust_spots())), ("seats", (build_seats(m), ())), ("cargo", (build_cargo(m), ())), ("turret", (build_turret(m), ())),
                                 ("armour_scrap", build_scrap(m)), ("armour_plates", build_plates(m))):
        ob = objects[name] = join(name, parts)
        bake_vertex_ao(ob)
        used += export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cod_{name}.mesh"), rusted(spots))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cod.material"), prefix, used, OUT_DIR)
    hawse, turn, ring = anchor()
    anchorkit.report("Cod", 0, "grapnel", ANCHOR_SCALE, hawse, turn, ring)

    if PICTURE:
        picture([objects["body"], tail, stock_engine(m["iron"]), fitted_screw("stock", SCREW, SCREW_RADIUS, SHAFT_RAKE)], PICTURE)

    if PREVIEW:
        show_tints(m)
        cam = render_setup(WATER)
        for name in (*extras, *(f"armour_{tier}" for tier in tiers)):
            objects[name].hide_render = True
        render(cam, PREVIEW, views(2.4), target=(0, 4, 0))
        for name in extras:
            objects[name].hide_render = False
            render(cam, PREVIEW, [(f"-{name}", (30, 40, 62))], target=(0, 4, 16))
            objects[name].hide_render = True
        # Each armour tier alone.
        for tier in tiers:
            objects[f"armour_{tier}"].hide_render = False
            render(cam, PREVIEW.replace(".png", f"-{tier}.png"), views(2.4), target=(0, 4, 0))
            objects[f"armour_{tier}"].hide_render = True
        _, turn, ring = anchor()
        grapnel = anchorkit.show_stowed("grapnel", anchorkit.materials(), turn, ring, ANCHOR_SCALE)
        render(cam, PREVIEW, [("-anchor", (22, 20, 62)), ("-anchor-deck", (-8, 22, 26))], target=(3, 9, 41))
        grapnel.hide_render = True
        # The long-tail swung by the helm as MadBeepMod swings it (MadBeepMod.CodSwing of the rudder's angle).
        screw = fitted_screw("stock", SCREW, SCREW_RADIUS, SHAFT_RAKE)
        render_helm(cam, PREVIEW, [(tail, tail.matrix_world.copy(), PIVOT, None), (screw, screw.matrix_world.copy(), PIVOT, None)],
                    (40, 30, -95), (0, 2, -50), hard=35.0 * TAIL_SHARE)


main()
