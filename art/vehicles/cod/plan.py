"""The Cod's measures, its hull's shape and materials, and the small shapes all of it is made of."""
import math
import random

import bmesh
from mathutils import Vector

from common import formkit as fk
from common.blendkit import B, mesh_object, tiled_material
from common.boatkit import ease, fold, Hull, shaded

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
# The lantern's middle, under the stem's hook: Cod.cs's light.
LAMP = (0.0, 13.2, 43.0)
# The long-tail's bed on the stern deck, its top: what the engine stands on and, upright through it, what all of it swings about (Cod.cs's
# CodPivot), and the gearbox behind the engine: its front face from there (each engine is moved along the bed until its driving end meets it).
PIVOT, GEARBOX = (0.0, 8.95, -40.0), -3.55
# The long shaft from the gearbox down into the water, the screw's hub on its line just past its end and its blades' length (the stock
# small one's: Cod.cs's screw slot), and how far the shaft dips aft (radians).
SHAFT_START, SHAFT_END = (0.0, PIVOT[1] + 1.5, PIVOT[2] - 5.2), (0.0, -3.0, STERN - 19.0)
SHAFT_RAKE = math.atan2(SHAFT_START[1] - SHAFT_END[1], SHAFT_START[2] - SHAFT_END[2])
SCREW, SCREW_RADIUS = (0.0, SHAFT_END[1] - 0.2 * math.sin(SHAFT_RAKE), SHAFT_END[2] - 0.2 * math.cos(SHAFT_RAKE)), 1.5
# The share of the rudder's angle the long-tail swings by: with it the tiller passes the helmsman even hard over (Cod.cs's).
TAIL_SHARE = 0.35
# The tiller's cross bar, where the driving pose has its hands (riders.WHEEL at 10 and 2 o'clock over the helmsman's seat point).
GRIP = (0.6 + 9.0 + 0.77, HELM_Z - 1.5 + 4.76)
# The grapnel (anchorkit's, ANCHOR_SCALE) on the port side of the bow, clear of the stem: its rope from a geared winch on the bow deck
# (WINCH, the drum's middle) over a roller on a bracket on the bow's top (ROLLER, its radius), the grapnel stowed in the roller, its shank
# over it and its tines out past the bow (anchorkit.over_roller), held in by the rope.
ANCHOR_SCALE, ANCHOR_X = 1.4, 3.0
WINCH, DRUM_R, ROLLER, ROLLER_R = (ANCHOR_X, 9.5, 36.4), 1.15, (ANCHOR_X, 10.95, 45.3), 0.55
# The left flank's gap: the strakes from GAP_K up (shares of the side's height) are gone from GAP[0] to GAP[1].
GAP, GAP_K = (10.5, 27.5), 0.6
# The fuel tank slung from the left quarter: its axis' ends and its radius (Cod.cs's tank slot is at its middle).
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
