"""What the Loris is made with (build_loris.py, loris_bow.py, loris_fittings.py): the Hog's thick bevelled plates and the Rat's bar irons and boards,
with what a truck of sheet and angle iron needs besides them (plates by their corners, sheet bent along a line, the shells of drums, rows of rivets, coal);
its materials; the years on it; and write, which makes a mesh of parts.

    parts = []
    y, m = Shop(parts.append, seed=4), materials()
    y.plate("visor", [(-12, 20, 28), (12, 20, 28), (12, 19, 30), (-12, 19, 30)], (0, 1, 1), 0.25, m["roof"])
    used = write("body", parts, "madbeep_loris_p_", "mod/meshes/madbeep_loris_body.mesh", soot=[((0, 25, 7), 6, 1)])
"""
import math

import bmesh
from mathutils import Vector, noise

import formkit as fk
import hog_plates
import rat_plates
from blendkit import B, bake_vertex_ao, export_tiled, join, mesh_object, tiled_material

V = Vector
SIDES = (1, -1)
GROUND = -8.0
# The frame's rails: their middles across and their top, on which the bodies lie.
RAIL_X, TOP = 4.7, 3.0
# The deck before the cab: its top, the face of the cab's wall, its front edge, the seams of the boards that lie across it, and those between which it
# is open over the bow gunner's well.
FORE, WALL, BOW = 6.0, 23.1, 40.4
SEAMS = [WALL + (BOW - 0.4 - WALL) / 8 * i for i in range(9)]
WELL = (SEAMS[2], SEAMS[5])
# The height of the hinges of the flaps in the cab's front wall.
HINGE = 10.75


def faces(s):
    """The side a wall on the left (1) or on the right (-1) faces."""
    return "+x" if s > 0 else "-x"


def flap(s):
    """Where a point of the flap on the side s of the cab's front wall is: at x, d below its hinges and out from their plane. The driver's stands open."""
    turn = math.radians(26) if s < 0 else 0.0
    return lambda x, d, out: (x, HINGE - d * math.cos(turn) + out * math.sin(turn), WALL + 0.12 + d * math.sin(turn) + out * math.cos(turn))


def row(a, b, n):
    """n game points from a to b."""
    a, b = V(a), V(b)
    return [tuple(a.lerp(b, i / max(1, n - 1))) for i in range(n)]


def inset(line, d):
    """The line [(p, q)] moved to its right by d, its corners mitred."""
    out = []
    for i, p in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        d0 = V((p[0] - a[0], p[1] - a[1], 0)).normalized() if i else None
        d1 = V((b[0] - p[0], b[1] - p[1], 0)).normalized() if i < len(line) - 1 else d0
        d0 = d0 or d1
        n0, n1 = V((d0.y, -d0.x, 0)), V((d1.y, -d1.x, 0))
        mid = (n0 + n1).normalized()
        k = d / max(0.3, mid.dot(n0))
        out.append((p[0] + mid.x * k, p[1] + mid.y * k))
    return out


class Shop(hog_plates.Yard):
    iron, flat, plank, turned, cord = (getattr(rat_plates.Yard, name) for name in ("iron", "flat", "plank", "turned", "cord"))

    @staticmethod
    def without(ob, hidden):
        """ob less the faces nobody can see: those for which hidden(middle, normal), both in game space, is true."""
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if hidden(hog_plates.game(f.calc_center_median()), hog_plates.game(f.normal))], context="FACES")
        bm.to_mesh(ob.data)
        bm.free()
        return ob

    def lump(self, name, at, turn, lo, hi, mat, bevel=0.08, **k):
        """A block from lo to hi, both from the game point at and turned with it by turn degrees about the upright."""
        c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        return self.wedge(name, [(at[0] + a * c + b * q, at[1] + h, at[2] - a * q + b * c) for a in (lo[0], hi[0]) for h in (lo[1], hi[1]) for b in (lo[2], hi[2])],
                          mat, bevel, **k)

    def plate(self, name, points, out, thick, mat, bevel=0.1, dents=(), holes=(), **k):
        """A plate by the corners of its outer face (game points in one plane, in order), thick away from out; dents [(point, radius, depth)] (out,
        or in below 0) and holes (outlines) lie on that face too."""
        pts = [V(p) for p in points]
        u, n = (pts[1] - pts[0]).normalized(), V()
        for p, q in zip(pts, pts[1:] + pts[:1]):
            n += (p - pts[0]).cross(q - pts[0])
        n = n.normalized() * (1 if n.dot(V(out)) > 0 else -1)
        v = n.cross(u)
        flat = lambda p: ((V(p) - pts[0]).dot(u), (V(p) - pts[0]).dot(v))
        return self.slab(name, tuple(pts[0] - n * thick), u, v, [flat(p) for p in pts], thick, mat, bevel, dents=[(*flat(p), r, d) for p, r, d in dents],
                         holes=[[flat(p) for p in h] for h in holes], **k)

    def bent(self, name, rows, mat, thick, outward, bevel=0.1, dents=(), **k):
        """A bent sheet through rows of game points, thick away from its outer side, which looks away from the game point outward; dents [(point,
        radius, depth, direction)] push it in."""
        ob = fk.grid(name, rows, mat, thick, outward=outward)
        for at, radius, depth, way in dents:
            fk.dent(ob, at, radius, depth, way)
        return self.rub(ob, bevel, **k)

    def shell(self, name, x, z, r, y0, y1, a0, a1, thick, mat, bevel=0.08, segments=28, rows=4, **k):
        """A plate of an upright drum's wall round (x, z), its outer radius r, from a0 to a1 degrees (0 the left, 90 ahead), in rows for the dirt to run;
        open to the drum, which hides its back."""
        ob = self.rub(fk.revolve(name, (x, 0, z), (0, 1, 0), [(y0 + (y1 - y0) * i / rows, r) for i in range(rows + 1)], mat, segments, thick, a0, a1), bevel, angle=40, **k)
        return self.without(ob, lambda p, n: n.x * (p.x - x) + n.z * (p.z - z) < -0.7 * math.hypot(p.x - x, p.z - z))

    def rivets(self, name, spots, mat, radius=0.24, height=0.15, sides=5):
        """Rivet heads at [(game point, the way it faces)]; with 4 sides the square heads of bolts."""
        crown = 0.62 if sides > 4 else 0.88
        bm = bmesh.new()
        for p, n in spots:
            u, v, w = fk._frame(n)
            low, high = ([bm.verts.new(B(V(p) + w * h + (u * math.cos(math.tau * k / sides) + v * math.sin(math.tau * k / sides)) * r)) for k in range(sides)]
                         for h, r in ((-0.04, radius), (height, radius * crown)))
            for k in range(sides):
                j = (k + 1) % sides
                bm.faces.new((low[k], high[k], high[j], low[j]))
            bm.faces.new(high[::-1])
        return self.tone(mesh_object(name, bm, mat), shade=(0.92, 1.06))

    def seam(self, name, a, b, n, normal, mat, radius=0.24, height=0.15):
        """n rivet heads in a row from a to b."""
        return self.rivets(name, [(p, normal) for p in row(a, b, n)], mat, radius, height)

    def coal(self, name, xs, zs, high, mat, lumps=40, cell=0.47):
        """Coal heaped over the rectangle xs by zs, high(x, z) its height: its surface in facets about a cell wide, each with an edge to what lies beside it, and
        on that lumps, their feet buried."""
        bm, tones, u = bmesh.new(), [], self.rng.uniform
        nx, nz = (round((s[1] - s[0]) / cell) for s in (xs, zs))

        def spot(p, q, aside=0.0):
            x, z = xs[0] + (xs[1] - xs[0]) * p + u(-aside, aside), zs[0] + (zs[1] - zs[0]) * q + u(-aside, aside)
            return V((x, high(x, z) + u(-0.6, 0.6) * aside, z))

        def face(corners, tone):
            bm.faces.new(corners)
            tones.append(tone)
        at = [[bm.verts.new(B(spot(i / nx, k / nz, 0.16 if 0 < i < nx and 0 < k < nz else 0.0))) for k in range(nz + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for k in range(nz):
                a, b, c, d = at[i][k], at[i][k + 1], at[i + 1][k + 1], at[i + 1][k]
                for three in ((a, b, c), (a, c, d)) if u(0, 1) < 0.5 else ((a, b, d), (b, c, d)):
                    face(three, (u(0, 1), u(0, 1), u(0.45, 1.15)))
        for e in bm.edges:
            e.smooth = False
        for i in range(lumps):
            c, r, w = spot(0.06 + 0.88 * (i + u(0.2, 0.8)) / lumps, 0.06 + 0.88 * ((i * 0.38 + u(0, 0.15)) % 1)), u(0.2, 0.44), V((u(-0.5, 0.5), 1, u(-0.5, 0.5))).normalized()
            ex, turn, own = w.orthogonal().normalized(), u(0, 6), (u(0, 1), u(0, 1), u(0.8, 1.75))
            ey = w.cross(ex)
            rings = [[bm.verts.new(B(c + (w * t + (ex * math.cos(turn + math.tau * k / 5) + ey * math.sin(turn + math.tau * k / 5)) * g * u(0.75, 1.2)) * r)) for k in range(5)]
                     for t, g in ((-0.35, 0.95), (0.28, 0.95), (0.62, 0.5))]
            for low, top in zip(rings, rings[1:]):
                for k in range(5):
                    face((low[k], low[(k + 1) % 5], top[(k + 1) % 5], top[k]), own)
            face(rings[2], (*own[:2], own[2] * 1.25))
        ob = mesh_object(name, bm, mat)
        s, d = ob.data.attributes.new("uv_shift", "FLOAT2", "FACE"), ob.data.attributes.new("shade_delta", "FLOAT", "FACE")
        for i, (p, q, tone) in enumerate(tones):
            s.data[i].vector, d.data[i].value = (p, q), tone - 1
        self.add(ob)
        return ob


# --- materials ------------------------------------------------------------------------------------------------------------------------------

def materials():
    """A worn brown-grey paint on cab and bodies, dull ochre doors and flaps, the boiler's pale cladding, near-black iron where the fire is, brown iron for
    the frame and every bar, bare grey steel for the armour's plates; dull tin, timber, canvas and hide."""
    pitted, plain, dusty = ("Corrosion_C_12.dds", "Corrosion_C_12_n.dds"), ("BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_13_n.dds"), ("Scratch_C_82.dds", "Scratch_C_45_n.dds")
    timber = ("OldTimber_DIF.dds", "OldTimber_NML.dds")
    mat = lambda name, pair, tile, tint, rough=0.85, metal=0.2: tiled_material(name, pair[0], tile, pair[1], rough=rough, metal=metal, tint=tint)
    return {
        "beam": mat("Beams", ("BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_45_n.dds"), 23, (0.365, 0.355, 0.35)),
        "iron": mat("Bars", ("BoneLoop_DIF_WHITE_HI.dds", "Scratch_C_45_n.dds"), 15, (0.33, 0.305, 0.29)),
        "bare": mat("Bare", plain, 9, (0.60, 0.575, 0.55), 0.7, 0.4),
        "dark": mat("Firebox", plain, 15, (0.235, 0.215, 0.205)),
        "soot": mat("Soot", ("wall02.dds", "wall02_n.dds"), 9, (0.70, 0.67, 0.65), 0.95, 0.1),
        "burnt": mat("Scale", pitted, 7, (0.30, 0.245, 0.215)),
        "sheet": mat("Paint", dusty, 25, (0.295, 0.246, 0.219)),
        "roof": mat("Roof", dusty, 27, (0.335, 0.300, 0.285)),
        "ochre": mat("Door", dusty, 20, (0.360, 0.268, 0.190)),
        "cream": mat("Cladding", dusty, 21, (0.590, 0.532, 0.488)),
        "tank": mat("Tin", plain, 19, (0.52, 0.49, 0.46)),
        "tread": mat("Tread", ("Diamondplate2.dds", None), 6, (0.62, 0.53, 0.45), 0.9, 0.2),
        "board": mat("Boards", timber, 14, (0.78, 0.69, 0.58), 0.95, 0.0),
        "billet": mat("Billets", timber, 11, (0.92, 0.79, 0.62), 0.95, 0.0),
        "hide": mat("Cushion", ("Leatheresque_DIF.dds", "Leatheresque_NML.dds"), 12, (0.56, 0.49, 0.50), 0.95, 0.0),
        "lagging": mat("Lagging", ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"), 5, (0.47, 0.455, 0.45), 0.95, 0.0),
        "canvas": mat("Canvas", ("Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"), 11, (0.47, 0.445, 0.40), 0.95, 0.0),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.95, tint=(0.47, 0.45, 0.43)),
        "steel": mat("Plate", ("Scratch_C_45.dds", None), 25, (0.315, 0.277, 0.255), 0.75, 0.35),
        "hose": mat("Hose", ("Leatheresque_DIF.dds", "Leatheresque_NML.dds"), 6, (0.36, 0.34, 0.37), 0.95, 0.0),
        "pit": tiled_material("Pit", "wall02.dds", 11, None, rough=1.0, tint=(0.30, 0.28, 0.27)),
        "glass": tiled_material("Lens", "Scratch_C_82.dds", 12, None, rough=0.3, tint=(0.66, 0.61, 0.52)),
        "gauge": tiled_material("Gauge", "Scratch_C_82.dds", 12, None, rough=0.3, tint=(0.43, 0.475, 0.485)),
        "coal": tiled_material("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197)),
        "tyre": tiled_material("Tyre", "rubber.png", 5, own=True, rough=0.95, tint=(0.60, 0.59, 0.58)),
    }


# --- the years on it ------------------------------------------------------------------------------------------------------------------------

def weather(soot=(), rust=(), high=4.0):
    """A dirt function for export_tiled: the road's dirt up to high, rust through the paint in patches and running down from the spots rust [(point,
    radius, run)], and soot round the spots [(point, radius, how much)]."""
    painted = ("Paint", "Door", "Cladding", "Tin", "Roof")
    base = fk.stain(fk.grime(GROUND, high, dark=0.68, patch=0.2, size=8.0, seed=2.0), rust, patches=0.09, size=9.0, colour=(0.80, 0.66, 0.54), only=painted, seed=5.0)

    def fn(p, name):
        c, k = base(p, name), 0.0
        for at, r, much in soot:
            q = 1 - math.dist(p, at) / r
            if q > 0:
                k = max(k, much * min(1.0, 1.7 * q))
        k *= 0.8 + 0.4 * noise.noise(V((p[0] / 2.6, p[1] / 4.2, p[2] / 2.6 + 9)))
        return tuple(v * (1 - w * min(1.0, k)) for v, w in zip(c, (0.66, 0.68, 0.70)))
    return fn


def write(name, parts, prefix, path, **years):
    """The parts joined, shaded, weathered and written as a mesh; returns the materials used."""
    ob = join(name, parts)
    bake_vertex_ao(ob)
    # A little lighter in the crevices than baked: the game's own shadows are dark enough. (zcheck.py leaves the bake out.)
    ao = ob.data.color_attributes.get("ao")
    for c in ao.data if ao else ():
        k = ((0.6 + 0.4 * c.color[0]) ** 0.65 - 0.6) / 0.4
        c.color = (k, k, k, 1.0)
    return export_tiled(ob, prefix, path, weather(**years))
