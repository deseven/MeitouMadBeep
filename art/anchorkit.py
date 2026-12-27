"""The anchors and their lines (build_anchors.py writes the meshes; the boats' scripts draw them stowed in their previews and lay chain or
rope on their decks): a light fluke anchor (Danforth's: a shank, two flat flukes and a stock across the crown) for the smaller ships, a heavy
stockless one (Hall's: a shank, a crown with two flukes tilted on it) for the barges, and a link of each one's chain; and for the small boats
a makeshift grapnel welded from rebar on a rope, whose piece of rope stands in for a chain's link (the framework lays a line of links).

Each part's own space is the game's (units of 10 cm), its origin where the chain pulls: an anchor's on the inside of its shackle's bow, its
shank straight down from there along -y (the crown at y -BASIC_L or -HEAVY_L), its flukes spread across x and pointing back up toward the
shackle (the grapnel's on the inside top of its ring, its four tines spread on the diagonals of x and z); a link's in its middle, its run
along z (the next link PITCH further along +z), its loop in the x-z plane and its bar's thickness along y (every other link along a chain is
turned 90 degrees about z; the rope's piece is round, so that turn does not show). The stowed poses are each boat's (its script prints
them).
"""
import math

import bmesh
from mathutils import Matrix, Vector

from blendkit import B, box, cylinder, hull, join, mesh_object, tiled_material, torus, tube

# The anchors at scale 1: shank lengths from the shackle's bow to the crown's bottom. The light one fits the Dogfish (66 t: a 1.3 m fluke
# anchor) and is drawn 0.75 times on the Pelican; the heavy one fits the Dugong (650 t: a 1.8 m stockless) and is drawn 1.4 times on the
# Cetus (6,000 t: 2.5 m).
BASIC_L, HEAVY_L = 13.0, 18.0
# The heavy anchor's flukes are tilted on their pin (across x at HEAVY_PIN on the shank) by FLUKE_TILT, their tips toward +z: as a stockless
# anchor's flukes swing, so that they lie against the hull when it is hauled into its hawse pipe and bite when it lies on the bed.
FLUKE_TILT, HEAVY_PIN = math.radians(35.0), -15.8
# The links: their bar's diameter, and the pitch (a link's inner length, from one link's middle to the next's): 4 bar diameters, outside
# 6 by 3.6 (the open link of the light anchor's chain, the stud link of the heavy's).
LINKS = {"basic": (0.25, 1.0), "heavy": (0.4, 1.6)}
# The small boats' grapnel at scale 1 (the Goby's, a skiff's 40 cm grapnel of a few kilos; drawn 1.4 times on the Cod): from its ring's inside
# top to the crown under the tines' bends, and how far its tines reach out from the shank.
GRAPNEL_L, GRAPNEL_SPREAD = 4.2, 1.65
# Its rope at scale 1: the radius (a 2 cm line, as the boats' coils), the pitch the framework lays the pieces at (MadBeepMod's LinkPitch) and
# a piece's length, longer than the pitch so that the pieces overlap and a bend opens no gap. The framework takes a link's bar as a fifth of
# its pitch for how much it thickens a far one: this rope is a third, so it stays as visible as it assumes.
ROPE_RADIUS, ROPE_PITCH, ROPE_PIECE = 0.1, 0.6, 0.7


def materials():
    """Old brown iron (the tints take the orange out of the rust texture): a darker one for the anchors' castings and the chain, a lighter for shackles and pins."""
    return {
        "anchor_rope": tiled_material("AnchorRope", "rope.png", 3, own=True, rough=0.9),
        "iron": tiled_material("AnchorIron", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.29, 0.265, 0.245)),
        "ironwork": tiled_material("AnchorIronwork", "Corrosion_C_12.dds", 8, "Corrosion_C_12_n.dds", rough=0.7, metal=0.5,
                                   tint=(0.39, 0.36, 0.335)),
    }


def shackle(add, name, radius, bar, pin_y, pin, mat):
    """A bow shackle in the y-z plane: its bow's inside top at the origin, legs radius either side of it down to a pin across z at pin_y."""
    c = bar - radius
    arc = [(0.0, c + radius * math.sin(a), radius * math.cos(a)) for a in (math.pi * i / 8 for i in range(9))]
    add(tube(f"{name}_bow", [(0.0, pin_y, radius)] + arc + [(0.0, pin_y, -radius)], bar, mat, sides=8))
    add(cylinder(f"{name}_pin", (0.0, pin_y, 0.0), pin, 2 * (radius + bar) + 0.3, mat, axis="z", segments=10, bevel=0.05))
    add(cylinder(f"{name}_head", (0.0, pin_y, radius + bar + 0.15), pin * 1.5, 0.3, mat, axis="z", segments=10, bevel=0.05))


def basic(m):
    """The light anchor's parts: a fluke anchor, a flat shank from its shackle to the crown, the stock through the crown across x, two
    flat triangular flukes either side of the shank pointing up toward the shackle."""
    parts = []
    add = parts.append
    shackle(add, "shackle", 0.5, 0.15, -1.9, 0.2, m["ironwork"])
    add(box("head", (-0.55, -2.6, -0.3), (0.55, -1.3, 0.3), m["iron"], 0.12))
    add(hull("shank", [(sx * w, y, sz * t) for (w, y, t) in ((0.42, -2.4, 0.26), (0.6, -11.8, 0.32)) for sx in (-1, 1) for sz in (-1, 1)],
             m["iron"], 0.1))
    add(box("crown", (-1.3, -BASIC_L, -0.5), (1.3, -11.3, 0.5), m["iron"], 0.15))
    add(cylinder("stock", (0.0, -12.15, 0.0), 0.32, 12.9, m["iron"], axis="x", segments=10, bevel=0.05))
    for s in (-1, 1):
        add(cylinder(f"stock_end{s}", (s * 6.35, -12.15, 0.0), 0.55, 0.3, m["ironwork"], axis="x", segments=10, bevel=0.05))
        outline = ((0.9, -11.9), (4.9, -11.9), (4.6, -10.6), (2.2, -5.0), (1.1, -5.6))
        add(hull(f"fluke{s}", [(s * x, y, z) for x, y in outline for z in (-0.13, 0.13)], m["iron"], 0.05))
        # A rib down the fluke's middle, both faces.
        add(hull(f"fluke_rib{s}", [(s * x, y, z) for x, y in ((1.4, -11.6), (2.0, -6.0)) for z in (-0.3, 0.3)] +
                 [(s * x, y, 0.0) for x, y in ((1.0, -11.6), (1.8, -11.6))], m["iron"], 0.04))
    return parts


def tilted(p):
    """A point of the heavy anchor's flukes as drawn untilted, turned FLUKE_TILT about the pin (+y toward +z)."""
    x, y, z = p
    dy, c, s = y - HEAVY_PIN, math.cos(FLUKE_TILT), math.sin(FLUKE_TILT)
    return (x, HEAVY_PIN + dy * c - z * s, dy * s + z * c)


def heavy(m):
    """The heavy anchor's parts: a stockless anchor, a thick shank from its shackle down into the crown, the crown's block with its
    tripping palms under it, the pin across it and two broad flukes tilted on it."""
    parts = []
    add = parts.append
    shackle(add, "shackle", 1.2, 0.4, -3.2, 0.45, m["ironwork"])
    add(box("head", (-0.95, -4.3, -0.75), (0.95, -2.2, 0.75), m["iron"], 0.2))
    add(hull("shank", [(sx * w, y, sz * t) for (w, y, t) in ((0.8, -4.1, 0.6), (1.1, -15.0, 0.85)) for sx in (-1, 1) for sz in (-1, 1)],
             m["iron"], 0.15))
    add(hull("crown", [(sx * w, y, sz * t) for (w, y, t) in ((3.6, -14.4, 1.6), (2.6, -17.4, 1.6), (1.0, -HEAVY_L, 1.2))
                       for sx in (-1, 1) for sz in (-1, 1)], m["iron"], 0.3))
    add(cylinder("pin", (0.0, HEAVY_PIN, 0.0), 0.9, 8.0, m["ironwork"], axis="x", segments=12, bevel=0.1))
    for s in (-1, 1):
        fluke = [((1.3, -14.6), 1.0), ((3.5, -14.6), 1.0), ((1.8, -9.6), 0.55), ((4.7, -9.2), 0.55), ((2.6, -7.0), 0.3), ((3.8, -6.6), 0.3)]
        add(hull(f"fluke{s}", [tilted((s * x, y, sz * t)) for (x, y), t in fluke for sz in (-1, 1)], m["iron"], 0.2))
    return parts


# The grapnel's tines: (out from the shank, up from the crown) along each, from inside the collar round the bend to the point's root.
TINE = ((0.12, 0.85), (0.3, 0.2), (0.72, 0.0), (1.18, 0.18), (1.5, 0.65), (1.65, 1.3), (1.6, 1.85))


def grapnel(m):
    """The small boats' grapnel, welded from scrap: a rebar shank from a forged ring down into a pipe collar at its foot, four rebar tines
    bent out and up from inside the collar on the diagonals, each ground to a point, weld beads round the collar's ends."""
    parts = []
    add = parts.append
    major, minor = 0.38, 0.1
    add(torus("ring", (0.0, -(major - minor), 0.0), major, minor, m["ironwork"], axis="x", segments=14))
    add(tube("shank", [(0.0, -2 * major + 0.12, 0.0), (0.0, -GRAPNEL_L + 0.5, 0.0)], 0.13, m["iron"], sides=8))
    foot = -GRAPNEL_L
    add(cylinder("collar", (0.0, foot + 0.75, 0.0), 0.3, 0.9, m["ironwork"], axis="y", segments=10, bevel=0.04))
    for k, y in enumerate((foot + 0.3, foot + 1.2)):
        add(torus(f"weld{k}", (0.0, y, 0.0), 0.3, 0.07, m["iron"], axis="y", segments=10))
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        cx, cz = math.cos(a), math.sin(a)
        pts = [(r * cx, foot + h, r * cz) for r, h in TINE]
        add(tube(f"tine{k}", pts, 0.11, m["iron"], sides=8))
        # The point: a cone from round the tine's end up to its tip.
        r1, h1 = TINE[-1]
        rim = [((r1 + 0.11 * math.cos(b)) * cx - 0.11 * math.sin(b) * cz, foot + h1, (r1 + 0.11 * math.cos(b)) * cz + 0.11 * math.sin(b) * cx)
               for b in (math.pi * i / 4 for i in range(8))]
        add(hull(f"tine{k}_point", rim + [((r1 - 0.06) * cx, foot + h1 + 0.5, (r1 - 0.06) * cz)], m["iron"], 0.0))
    return parts


def rope_piece(mat, name="rope_link"):
    """A piece of the grapnel's rope as the framework lays it for a chain's link: round (8 sides), ROPE_PIECE long along z with its middle
    at the origin, its ends capped, its texture's strands along it."""
    from boatkit import sweep
    tile = mat["tile"]
    sides = 8
    profile = [(ROPE_RADIUS * math.cos(2 * math.pi * k / sides), ROPE_RADIUS * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    circumference = 2 * math.pi * ROPE_RADIUS

    def uv(s, d, h):
        return s / tile, (math.atan2(h, d) / (2 * math.pi) % 1.0) * circumference / tile
    return sweep(name, [(0.0, 0.0, -ROPE_PIECE / 2, 1.0, 0.0), (0.0, 0.0, ROPE_PIECE / 2, 1.0, 0.0)], profile, mat, uv)


def rope_drum(add, name, centre, radius, width, mat, layers=2, rope=ROPE_RADIUS):
    """Rope wound on a drum across x at centre (a game point): turns of rope side by side over width, in layers from radius out."""
    x, y, z = centre
    turns = max(1, int(width / (2 * rope)))
    for layer in range(layers):
        for i in range(turns - layer):
            dx = (2 * i - (turns - layer - 1)) * rope
            add(torus(f"{name}{layer}_{i}", (x + dx, y, z), radius + rope + 1.7 * rope * layer, rope, mat, axis="x", segments=16))


def link_parts(kind, mat, place=lambda p: p, name="link"):
    """A link of kind's chain (LINKS): its bar swept round the loop (10 stations, 6 sides), a stud across its middle for the heavy one;
    place(p) takes a point of the link's own space to where it is drawn (a link laid in a chain on a deck)."""
    d, pitch = LINKS[kind]
    r = d / 2
    radius = 1.8 * d - r
    half = pitch / 2 + r - radius
    loop = []
    for end in (1, -1):
        for i in range(5):
            a = math.pi * i / 4
            out = (end * math.cos(a), 0.0, end * math.sin(a))
            loop.append(((radius * out[0], 0.0, end * half + radius * out[2]), out))
    bm = bmesh.new()
    rings = []
    for (cx, cy, cz), (ox, _, oz) in loop:
        ring = []
        for k in range(6):
            f = 2 * math.pi * k / 6
            p = (cx + r * math.cos(f) * ox, cy + r * math.sin(f), cz + r * math.cos(f) * oz)
            ring.append(bm.verts.new(B(place(p))))
        rings.append(ring)
    for i in range(len(rings)):
        a, b = rings[i], rings[(i + 1) % len(rings)]
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    parts = [mesh_object(name, bm, mat)]
    if kind == "heavy":
        w, t = radius, r * 0.55
        parts.append(hull(f"{name}_stud", [place((x, y, z)) for x in (-w, w) for y in (-t, t) for z in (-t, t)], mat, 0.0))
    return parts


def chain(add, name, a, b, kind, mat, scale=1.0):
    """Links of kind's chain (scaled, in mat) lying from game point a to b, the line through their middles, every other one standing."""
    d, pitch = LINKS[kind]
    a, b = Vector(a), Vector(b)
    run = b - a
    count = max(1, int(run.length // (pitch * scale)))
    z = run.normalized()
    x = z.cross(Vector((0.0, 1.0, 0.0)))
    x = x.normalized() if x.length > 1e-6 else Vector((1.0, 0.0, 0.0))
    y = z.cross(x)
    for i in range(count):
        mid = a + z * (pitch * scale * (i + 0.5))
        ax, ay = (x, y) if i % 2 else (y, -x)

        def place(p, mid=mid, ax=ax, ay=ay):
            return tuple(mid + (ax * p[0] + ay * p[1] + z * p[2]) * scale)
        for part in link_parts(kind, mat, place, f"{name}{i}"):
            add(part)


# --- stowed on a ship --------------------------------------------------------------------------------------------------------------------

def frame(x_axis, y_axis):
    """The turn (a 3x3 of columns) taking an anchor's own axes to a ship's: its x and y given (y made perpendicular to x), z their cross."""
    y = Vector(y_axis).normalized()
    x = Vector(x_axis)
    x = (x - y * x.dot(y)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def quaternion(turn):
    """The turn as System.Numerics' Quaternion (x, y, z, w), in the ship's space."""
    q = turn.to_quaternion()
    return (round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4))


def placed(points, turn, origin, scale):
    return [Vector(origin) + turn @ (Vector(p) * scale) for p in points]


def outer_points(kind):
    """The points of an anchor that lie against a hull when it is stowed (its flukes, crown and stock, not the shank or the shackle),
    in its own space at scale 1."""
    if kind == "heavy":
        fluke = [((1.3, -14.6), 1.0), ((3.5, -14.6), 1.0), ((1.8, -9.6), 0.55), ((4.7, -9.2), 0.55), ((2.6, -7.0), 0.3), ((3.8, -6.6), 0.3)]
        pts = [tilted((s * x, y, sz * t)) for s in (-1, 1) for (x, y), t in fluke for sz in (-1, 1)]
        pts += [(sx * w, y, sz * t) for (w, y, t) in ((3.6, -14.4, 1.6), (2.6, -17.4, 1.6), (1.0, -HEAVY_L, 1.2)) for sx in (-1, 1) for sz in (-1, 1)]
        pts += [(sx * 4.0, HEAVY_PIN + 0.9 * math.cos(a), 0.9 * math.sin(a)) for sx in (-1, 1) for a in (math.pi * i / 6 for i in range(12))]
        return pts
    pts = [(s * x, y, z) for s in (-1, 1) for x, y in ((0.9, -11.9), (4.9, -11.9), (4.6, -10.6), (2.2, -5.0), (1.1, -5.6)) for z in (-0.3, 0.3)]
    pts += [(sx * 1.3, y, sz * 0.5) for sx in (-1, 1) for y in (-BASIC_L, -11.3) for sz in (-1, 1)]
    pts += [(sx * 6.5, -12.15 + 0.55 * math.cos(a), 0.55 * math.sin(a)) for sx in (-1, 1) for a in (math.pi * i / 6 for i in range(12))]
    return pts


def clear(kind, turn, origin, scale, outside, out, gap=0.3):
    """The origin moved along out (a unit vector) until every outer point of the anchor is gap or more outside the hull (outside(p): how far
    the game point p lies outside it)."""
    least = min(outside(p) for p in placed(outer_points(kind), turn, origin, scale))
    return Vector(origin) + Vector(out) * max(0.0, gap - least)


def build(kind, m):
    """The anchor of kind ("basic", "heavy" or "grapnel") joined into one object, in its own space."""
    return join(f"anchor_{kind}", {"basic": basic, "heavy": heavy, "grapnel": grapnel}[kind](m))


def over_roller(x, roller, radius, back, slope, scale):
    """A grapnel stowed in a bow roller (across x at the game point roller, of radius): its shank lying over the roller's top, sloping down
    toward the bow by slope (radians), its ring back (units) behind the roller's middle and its crown and tines out past the bow, held there
    by its rope from the winch behind. Returns the hawse (where the shank's line passes over the roller's front: let go, the grapnel runs out
    along its shank until its ring is there, as the framework runs an anchor out of a hawse pipe, and falls from there), the turn (its x the
    boat's, its y up the shank toward the ring) and the stowed ring's place."""
    _, ry, rz = roller
    way = Vector((0.0, -math.sin(slope), math.cos(slope)))
    over = Vector((x, ry + radius + 0.13 * scale, rz))
    origin = over - way * (back / math.cos(slope))
    hawse = over + way * (radius / math.cos(slope))
    return tuple(hawse), frame((1.0, 0.0, 0.0), -way), tuple(origin)


def show_stowed(kind, m, turn, origin, scale):
    """For the previews: the anchor of kind as the game draws it stowed (turned, at origin, scaled)."""
    from boatkit import show_tints
    show_tints(m)
    ob = build(kind, m)
    c = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))
    world = (c @ turn @ c.inverted() @ Matrix.Diagonal((scale, scale, scale))).to_4x4()
    world.translation = B(tuple(origin))
    ob.matrix_world = world
    return ob


def report(ship, i, kind, scale, hawse, turn, origin):
    print(f"{ship} anchor {i} ({kind}, scale {scale}): hawse ({hawse[0]:.2f}, {hawse[1]:.2f}, {hawse[2]:.2f}), stowed origin "
          f"({origin[0]:.2f}, {origin[1]:.2f}, {origin[2]:.2f}), turn {quaternion(turn)}, its x {tuple(round(v, 3) for v in turn.col[0])}, "
          f"y {tuple(round(v, 3) for v in turn.col[1])}")
