"""The three armour tiers as plain plates (scrap plates, armour plates, heavy plating), built on blendkit's primitives. build_armourkits.py draws
the kits themselves with them, vehicles/dromedary/build.py (scrap and plates) its own armour meshes in its own vehicle space; the other vehicles' scripts
make theirs in their own manner. Import it as a module (import armourkit as ak): its names are common ones (grille, panel).

    m.update(armourkit.materials())             the tiers' materials (keys below), added to the script's own before any of these is called
    panel(add, m, tier, name, outline, out, gap=GAP, slit=None, brackets=None, seams=None, scale=1)
                                                a plate of tier over a flat area: outline is its corners on the surface it covers (three or
                                                more coplanar game points, convex, in order round it), out the side it stands out to ("+x",
                                                "-z"... or a game vector); it stands gap off the surface, on stand-off brackets when gap is
                                                over BRACKET_GAP (at the given surface points, else near its corners); slit=(game point,
                                                length) adds a horizontal vision slit there; seams (units) splits a long plates or heavy
                                                panel into sections no longer than that (defaults SEAMS[tier]); scale draws the bolts and
                                                welds that much bigger and as much further apart (a vehicle many times a car's size).
                                                Returns its outer face's distance off the surface.
    grille(add, m, tier, name, outline, out, count, gap=GAP, scale=1)
                                                a guard of count horizontal slats over an area that must breathe (a radiator) on two
                                                uprights: odd scrap bars, bolted steel louvres, or heavy shutters leaning out at the top
                                                (they stand out about 0.7, 1.2 and 2.1 units with the default gap).
    rect(axis, at, lo, hi)                      the outline of an axis-aligned rectangle on the plane axis = at ("x", "y" or "z"), lo and hi
                                                its corners in the two other axes in xyz order: rect("x", 6.2, (y0, z0), (y1, z1)).

tier is "scrap", "plates" or "heavy"; add is the list's append the script collects a mesh's parts with; name prefixes the parts' names.
How each tier looks:
    scrap   two to four mismatched salvaged sheets (THICK 0.3), each a little turned and shifted, overlapping in layers, leaving bits of
            the area bare; weld beads along most of their edges, a few bolts or wire twists on the others. Its sheets' look is drawn
            from the name, so the same name gives the same plate.
    plates  one uniform dull grey steel slab (THICK 0.6) per section, a row of bolt heads round every section's edge.
    heavy   a thick slab (THICK 1.2) with a bevelled edge, big domed rivets round it; with slit, a dark slit under a brow.

Materials (m's keys; their names, under the script's prefix, in brackets): scrap_rust (ArmourRust), scrap_salvage (ArmourSalvage),
scrap_red (ArmourRed), scrap_grey (ArmourGrey), weld (ArmourWeld), plates (ArmourPlates), bolt (ArmourBolt), heavy (ArmourHeavy),
rivet (ArmourRivet), slit (ArmourSlit). All are tiled game textures, so every vehicle's armour looks the same.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward). A plate's back stands GAP (7 mm) off the surface, a
part laid on another stands 5 to 10 mm proud of it, so nothing shares a plane.
"""
import math
import random
import zlib

from mathutils import Vector

from common.blendkit import hull, tiled_material, tube

TIERS = ("scrap", "plates", "heavy")
THICK = {"scrap": 0.3, "plates": 0.6, "heavy": 1.2}
SEAMS = {"scrap": None, "plates": 7.0, "heavy": 9.0}
GAP = 0.07
BRACKET_GAP = 0.3


def materials():
    """The tiers' materials, shared by every vehicle's armour."""
    return {
        "scrap_rust": tiled_material("ArmourRust", "metal14.dds", 10, "metal14_NML.dds", rough=0.8, metal=0.3, tint=(0.9, 0.82, 0.76)),
        "scrap_salvage": tiled_material("ArmourSalvage", "MetalFloorsRusted0045_L.dds", 8, "MetalFloorsRusted0045_L_n.dds", rough=0.6, metal=0.5),
        "scrap_red": tiled_material("ArmourRed", "redpaintrust.dds", 10, "redpaintrust_n.dds", rough=0.7, tint=(0.7, 0.5, 0.4)),
        "scrap_grey": tiled_material("ArmourGrey", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.7, metal=0.4, tint=(0.66, 0.62, 0.56)),
        "weld": tiled_material("ArmourWeld", "basicGate.dds", 4, "basicGate_n.dds", rough=0.6, metal=0.5, tint=(0.34, 0.3, 0.27)),
        "plates": tiled_material("ArmourPlates", "Corrosion_C_12.dds", 14, "Corrosion_C_12_n.dds", rough=0.6, metal=0.55, tint=(0.4, 0.42, 0.43)),
        "bolt": tiled_material("ArmourBolt", "basicGate.dds", 6, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.42, 0.43, 0.43)),
        "heavy": tiled_material("ArmourHeavy", "Corrosion_C_12.dds", 18, "Corrosion_C_12_n.dds", rough=0.65, metal=0.6, tint=(0.31, 0.32, 0.32)),
        "rivet": tiled_material("ArmourRivet", "basicGate.dds", 6, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.3, 0.3, 0.3)),
        "slit": tiled_material("ArmourSlit", "basicGate.dds", 6, "basicGate_n.dds", rough=0.9, metal=0.2, tint=(0.1, 0.1, 0.1)),
    }


SCRAP_SHEETS = ("scrap_rust", "scrap_salvage", "scrap_red", "scrap_grey")
AXES = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}


def rect(axis, at, lo, hi):
    """The outline (four game points) of a rectangle on the plane axis = at, lo..hi in the other two axes in xyz order."""
    k = "xyz".index(axis)
    i, j = [n for n in range(3) if n != k]
    out = []
    for a, b in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])):
        p = [0.0, 0.0, 0.0]
        p[k], p[i], p[j] = at, a, b
        out.append(tuple(p))
    return out


# --- the plane of an area -----------------------------------------------------------------------------------------------------------------

class Frame:
    """A plate's plane: origin o on the surface, u across (level where it can be), v up the surface, n out; game points to (s, t) and back."""

    def __init__(self, outline, out):
        pts = [Vector(p) for p in outline]
        n = Vector((0, 0, 0))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
        if n.length < 1e-9:
            raise ValueError("armour outline has no area")
        n.normalize()
        want = AXES[out[1]] * (1 if out[0] == "+" else -1) if isinstance(out, str) else Vector(out)
        if n.dot(want) < 0:
            n = -n
        up = Vector((0, 1, 0))
        u = up.cross(n) if abs(n.y) < 0.95 else Vector((1, 0, 0)) - n * n.x
        self.u = u.normalized()
        self.n = n
        self.v = n.cross(self.u)
        self.o = sum(pts, Vector((0, 0, 0))) / len(pts)
        self.poly = ccw([self.flat(p) for p in pts])

    def flat(self, p):
        d = Vector(p) - self.o
        return (d.dot(self.u), d.dot(self.v))

    def at(self, s, t, h):
        return tuple(self.o + self.u * s + self.v * t + self.n * h)


def ccw(poly):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    return poly if area >= 0 else poly[::-1]


def clip(poly, clipper):
    """The convex 2D polygon poly inside the convex counter-clockwise clipper (Sutherland-Hodgman)."""
    out = list(poly)
    for a, b in zip(clipper, clipper[1:] + clipper[:1]):
        src, out = out, []
        if not src:
            break
        ex, ey = b[0] - a[0], b[1] - a[1]
        side = [ex * (p[1] - a[1]) - ey * (p[0] - a[0]) for p in src]
        for j, p in enumerate(src):
            q, sp, sq = src[(j + 1) % len(src)], side[j], side[(j + 1) % len(src)]
            if sp >= 0:
                out.append(p)
            if (sp > 0 > sq) or (sp < 0 < sq):
                k = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
    return out


def inset(poly, d):
    """The counter-clockwise convex poly with every edge moved d inward."""
    lines = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        ex, ey = b[0] - a[0], b[1] - a[1]
        length = math.hypot(ex, ey) or 1
        nx, ny = -ey / length, ex / length
        lines.append(((a[0] + nx * d, a[1] + ny * d), (ex, ey)))
    out = []
    for (p, e), (q, f) in zip(lines[-1:] + lines[:-1], lines):
        det = e[0] * f[1] - e[1] * f[0]
        if abs(det) < 1e-9:
            out.append(q)
            continue
        k = ((q[0] - p[0]) * f[1] - (q[1] - p[1]) * f[0]) / det
        out.append((p[0] + e[0] * k, p[1] + e[1] * k))
    return out


def bounds(poly):
    s, t = [p[0] for p in poly], [p[1] for p in poly]
    return min(s), max(s), min(t), max(t)


def band(poly, s0, s1):
    """The part of poly between s0 and s1."""
    lo, hi, t0, t1 = bounds(poly)
    return clip(poly, [(s0, t0 - 1), (s1, t0 - 1), (s1, t1 + 1), (s0, t1 + 1)])


# --- pieces -------------------------------------------------------------------------------------------------------------------------------

def slab(add, name, f, poly, h0, h1, mat, bevel=0.05, chamfer=0.0):
    """A slab over the 2D polygon from h0 to h1 off the surface, its outer edge cut back chamfer."""
    pts = [f.at(s, t, h0) for s, t in poly]
    if chamfer > 0:
        pts += [f.at(s, t, h1 - chamfer) for s, t in poly] + [f.at(s, t, h1) for s, t in inset(poly, chamfer)]
    else:
        pts += [f.at(s, t, h1) for s, t in poly]
    add(hull(name, pts, mat, bevel))


def stud(add, name, f, s, t, h, r, height, mat, sides=6, dome=False):
    """A bolt head (or with dome a rivet's head) standing height on the face h off the surface, sunk a little into it."""
    rings = [(r, h - 0.03), (r, h + height * (0.5 if dome else 1.0))]
    if dome:
        rings.append((r * 0.6, h + height))
    pts = []
    for rr, hh in rings:
        pts += [f.at(s + rr * math.cos(2 * math.pi * k / sides), t + rr * math.sin(2 * math.pi * k / sides), hh) for k in range(sides)]
    add(hull(name, pts, mat, 0.0))


def stud_points(poly, d, pitch):
    """Where the bolts or rivets go on a section: pitch apart round its edges d in, or along its middle when it is too narrow for two rows."""
    s0, s1, t0, t1 = bounds(poly)
    inner = inset(poly, d)
    i0, i1, j0, j1 = bounds(inner)
    if min(i1 - i0, j1 - j0) > 0.8 and sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(inner, inner[1:] + inner[:1])) > 0:
        return edge_points(inner, pitch)
    if s1 - s0 >= t1 - t0:
        a, b = (s0 + d, (t0 + t1) / 2), (s1 - d, (t0 + t1) / 2)
    else:
        a, b = ((s0 + s1) / 2, t0 + d), ((s0 + s1) / 2, t1 - d)
    n = max(1, round(math.hypot(b[0] - a[0], b[1] - a[1]) / pitch))
    return [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]


def edge_points(poly, pitch):
    """Points pitch apart round the polygon's edges, one at each corner."""
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        if length < 0.3:
            continue
        n = max(1, round(length / pitch))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n)]
    return out


def brackets_for(add, name, f, poly, gap, points, mat):
    """Stand-off brackets from the surface to a plate's back: at the given game points, else inside its corners."""
    spots = [f.flat(p) for p in points] if points else inset(poly, 0.7)
    for i, (s, t) in enumerate(spots):
        slab(add, f"{name}_bracket{i}", f, [(s - 0.25, t - 0.2), (s + 0.25, t - 0.2), (s + 0.25, t + 0.2), (s - 0.25, t + 0.2)],
             -0.1, gap + 0.05, mat, 0.03)


def slit_at(add, name, f, tier, m, centre, length, face):
    """A dark vision slit on the face face off the surface: a strip proud of the plate, a brow over it on the heavy plating, a bolt at each
    end on the plates."""
    s, t = f.flat(centre)
    hh = 0.35
    slab(add, f"{name}_slit", f, [(s - length / 2, t - hh), (s + length / 2, t - hh), (s + length / 2, t + hh), (s - length / 2, t + hh)],
         GAP if tier == "scrap" else face - 0.05, face + 0.06, m["slit"], 0.0)
    if tier == "heavy":
        add(hull(f"{name}_brow", [f.at(ss, tt, hz) for ss in (s - length / 2 - 0.5, s + length / 2 + 0.5)
                                   for (tt, hz) in ((t + hh + 0.05, face - 0.1), (t + hh + 0.05, face + 0.55), (t + hh + 0.6, face - 0.1),
                                                    (t + hh + 0.6, face + 0.2))], m["heavy"], 0.06))
    elif tier == "plates":
        for k, ss in enumerate((s - length / 2 - 0.4, s + length / 2 + 0.4)):
            stud(add, f"{name}_slitbolt{k}", f, ss, t, face, 0.14, 0.14, m["bolt"])


# --- the tiers ----------------------------------------------------------------------------------------------------------------------------

def scrap_sheets(add, name, f, poly, gap, m, scale=1.0):
    """Two to four overlapping odd sheets over the area, welded or bolted on; returns the outer face's height."""
    rng = random.Random(zlib.crc32(name.encode()))
    s0, s1, t0, t1 = bounds(poly)
    w, h = s1 - s0, t1 - t0
    count = 1 if w * h < 5 else min(4, 2 + int(w * h / 30))
    along = w >= h * 0.8
    span = w if along else h
    cuts = [0.0] + [span * (i + rng.uniform(-0.15, 0.15)) / count for i in range(1, count)] + [span]
    start = rng.randrange(len(SCRAP_SHEETS))
    order = list(range(count))
    rng.shuffle(order)
    top = gap
    for i in range(count):
        lap = rng.uniform(0.3, 0.8)
        a, b = cuts[i] - (lap if i else 0), cuts[i + 1] + (lap if i < count - 1 else 0)
        # Across the cut the sheet falls short of the area's edges now and then: bits of the body show.
        c0, c1 = rng.uniform(0, 0.12), 1 - rng.uniform(0, 0.12)
        if along:
            rx = (s0 + a, s0 + b, t0 + h * c0, t0 + h * c1)
        else:
            rx = (s0 + w * c0, s0 + w * c1, t0 + a, t0 + b)
        cs, ct = (rx[0] + rx[1]) / 2, (rx[2] + rx[3]) / 2
        turn = math.radians(rng.uniform(-4, 4))
        corners = []
        for ss, tt in ((rx[0], rx[2]), (rx[1], rx[2]), (rx[1], rx[3]), (rx[0], rx[3])):
            ds, dt = ss - cs, tt - ct
            corners.append((cs + ds * math.cos(turn) - dt * math.sin(turn), ct + ds * math.sin(turn) + dt * math.cos(turn)))
        if rng.random() < 0.4:
            # A corner cut off where the sheet was torn from whatever it was.
            k = rng.randrange(4)
            c, p, q = corners[k], corners[k - 1], corners[(k + 1) % 4]
            cut = []
            for e in (p, q):
                d = min(rng.uniform(0.4, 1.0), 0.4 * math.hypot(e[0] - c[0], e[1] - c[1]))
                length = math.hypot(e[0] - c[0], e[1] - c[1])
                cut.append((c[0] + (e[0] - c[0]) * d / length, c[1] + (e[1] - c[1]) * d / length))
            corners[k:k + 1] = cut
        sheet = clip(ccw(corners), poly)
        if len(sheet) < 3:
            continue
        layer = order[i]
        # One thickness, layers 7 mm apart and bolts 10.5 mm tall: no two faces of the pile end up in one plane (nor at a scale of 5/3, 7/3 or 3).
        h0 = gap + 0.07 * layer
        thick = THICK["scrap"]
        mat = m[SCRAP_SHEETS[(start + i) % len(SCRAP_SHEETS)]]
        slab(add, f"{name}_sheet{i}", f, sheet, h0, h0 + thick, mat, 0.04)
        top = max(top, h0 + thick)
        # Its edges: mostly a bead welded along the foot, else a few bolts or wire twists through it.
        for k, (p, q) in enumerate(zip(sheet, sheet[1:] + sheet[:1])):
            length = math.hypot(q[0] - p[0], q[1] - p[1])
            if length < 0.6:
                continue
            roll = rng.random()
            if roll < 0.7:
                n = max(2, int(length / (0.8 * scale)))
                pts = []
                for j in range(n + 1):
                    x = j / n
                    jit = rng.uniform(-0.02, 0.02)
                    pts.append(f.at(p[0] + (q[0] - p[0]) * x, p[1] + (q[1] - p[1]) * x, h0 + 0.02 + jit))
                add(tube(f"{name}_weld{i}_{k}", pts, 0.1 * scale, m["weld"], sides=6))
            else:
                ex, ey = (q[0] - p[0]) / length, (q[1] - p[1]) / length
                nx, ny = -ey, ex
                n = max(2, int(length / (1.6 * scale)))
                for j in range(n):
                    x = (j + 0.5) / n * length
                    ps, pt = p[0] + ex * x + nx * 0.3 * scale, p[1] + ey * x + ny * 0.3 * scale
                    if roll < 0.85:
                        stud(add, f"{name}_bolt{i}_{k}_{j}", f, ps, pt, h0 + thick, 0.12 * scale, 0.105 * scale, m["bolt"])
                    else:
                        # A twist of wire through a hole and round behind the sheet's edge.
                        add(tube(f"{name}_wire{i}_{k}_{j}", [f.at(ps, pt, h0 + thick + 0.05), f.at(ps - nx * 0.4, pt - ny * 0.4, h0 + thick + 0.05),
                                                             f.at(ps - nx * 0.45, pt - ny * 0.45, h0 - 0.05)], 0.04, m["weld"], sides=4))
    return top


def sectioned(add, name, tier, f, poly, gap, m, seams, keep_clear=None, scale=1.0):
    """The plates and the heavy plating: sections of one slab each, a row of bolts or rivets round each (none inside keep_clear, a
    (s0, s1, t0, t1) box); returns the outer face's height."""
    def clear(s, t):
        return not keep_clear or not (keep_clear[0] < s < keep_clear[1] and keep_clear[2] < t < keep_clear[3])

    thick = THICK[tier]
    s0, s1, _, _ = bounds(poly)
    n = max(1, math.ceil((s1 - s0) / seams)) if seams else 1
    face = gap + thick
    for i in range(n):
        a, b = s0 + (s1 - s0) * i / n, s0 + (s1 - s0) * (i + 1) / n
        part = band(poly, a + (0.06 if i else 0), b - (0.06 if i < n - 1 else 0))
        if len(part) < 3:
            continue
        if tier == "plates":
            slab(add, f"{name}_{i}", f, part, gap, face, m["plates"], 0.06)
            for k, (s, t) in enumerate(p for p in stud_points(part, 0.38 * scale, 1.25 * scale) if clear(*p)):
                stud(add, f"{name}_{i}_bolt{k}", f, s, t, face, 0.15 * scale, 0.15 * scale, m["bolt"])
        else:
            slab(add, f"{name}_{i}", f, part, gap, face, m["heavy"], 0.05, chamfer=0.4)
            for k, (s, t) in enumerate(p for p in stud_points(part, 0.75 * scale, 1.7 * scale) if clear(*p)):
                stud(add, f"{name}_{i}_rivet{k}", f, s, t, face, 0.26 * scale, 0.2 * scale, m["rivet"], sides=10, dome=True)
    return face


def panel(add, m, tier, name, outline, out, gap=GAP, slit=None, brackets=None, seams=None, scale=1.0):
    """A plate of tier over a flat area (see the module's docstring); returns its outer face's distance off the surface."""
    f = Frame(outline, out)
    if tier == "scrap":
        face = scrap_sheets(add, name, f, f.poly, gap, m, scale)
    else:
        keep = None
        if slit:
            s, t = f.flat(slit[0])
            keep = (s - slit[1] / 2 - 0.9, s + slit[1] / 2 + 0.9, t - 0.8, t + 1.2)
        face = sectioned(add, name, tier, f, f.poly, gap, m, seams if seams is not None else SEAMS[tier], keep, scale)
    if gap > BRACKET_GAP:
        brackets_for(add, name, f, f.poly, gap, brackets, m["weld"] if tier == "scrap" else m["bolt"])
    if slit:
        slit_at(add, name, f, tier, m, slit[0], slit[1], face)
    return face


def grille(add, m, tier, name, outline, out, count, gap=GAP, scale=1.0):
    """A guard of count horizontal slats over an area on two uprights (see the module's docstring)."""
    f = Frame(outline, out)
    poly = f.poly
    s0, s1, t0, t1 = bounds(poly)
    rng = random.Random(zlib.crc32(name.encode()))
    thick = {"scrap": 0.3, "plates": 0.4, "heavy": 0.8}[tier]
    upright = {"scrap": m["weld"], "plates": m["bolt"], "heavy": m["heavy"]}[tier]
    posts = (s0 + (s1 - s0) * 0.18, s1 - (s1 - s0) * 0.18)
    for k, s in enumerate(posts):
        pw = (0.3 if tier != "heavy" else 0.5) * scale
        slab(add, f"{name}_post{k}", f, band(poly, s - pw, s + pw), gap, gap + thick, upright, 0.04)
    pitch = (t1 - t0) / count
    for i in range(count):
        ta = t0 + pitch * i
        if tier == "scrap":
            tall = pitch * rng.uniform(0.4, 0.6)
            ta += rng.uniform(0, pitch - tall)
            ends = (s0 + rng.uniform(0, 0.4), s1 - rng.uniform(0, 0.4))
            mat = m[SCRAP_SHEETS[rng.randrange(len(SCRAP_SHEETS))]]
            bar = clip([(ends[0], ta), (ends[1], ta), (ends[1], ta + tall), (ends[0], ta + tall)], poly)
            h0 = gap + thick + 0.01
            slab(add, f"{name}_slat{i}", f, bar, h0, h0 + 0.3, mat, 0.03)
            for k, s in enumerate(posts):
                add(tube(f"{name}_weld{i}_{k}", [f.at(s + d * scale, ta - 0.02, h0 + 0.02) for d in (-0.4, 0.4)], 0.08 * scale, m["weld"], sides=6))
            continue
        # Louvres: each slat's top edge leans out, so that the air comes in and a shot from ahead meets steel.
        tall, lean = pitch * (0.62 if tier == "plates" else 0.85), (0.5 if tier == "plates" else 0.9)
        h0, depth = gap + thick + 0.01, (0.18 if tier == "plates" else 0.4)
        pts = []
        for s in (s0, s1):
            pts += [f.at(s, ta, h0), f.at(s, ta, h0 + depth), f.at(s, ta + tall, h0 + lean), f.at(s, ta + tall, h0 + lean + depth)]
        add(hull(f"{name}_slat{i}", pts, m["plates" if tier == "plates" else "heavy"], 0.04))
        at = 0.3 if tier == "plates" else 0.4
        face = h0 + depth + lean * at / tall
        for k, s in enumerate(posts):
            if tier == "plates":
                stud(add, f"{name}_bolt{i}_{k}", f, s, ta + at, face, 0.13 * scale, 0.13 * scale, m["bolt"])
            else:
                stud(add, f"{name}_rivet{i}_{k}", f, s, ta + at, face, 0.22 * scale, 0.16 * scale, m["rivet"], sides=10, dome=True)
