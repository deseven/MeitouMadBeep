"""Builds the Cicada in Blender (headless) and writes the game meshes: an airship, a 50 m bag of sailcloth held down by a net of straps, a long pole
hung in those, and clinging to that its gondola (gondola.py): a light deck on thin legs, a capsule's shell for a cabin, a ramp at the
stern (its own mesh), a fenced pocket for a turret at each corner, the engines' beams under the bag's stern. A propeller in a hoop behind the
engines pushes it; a smaller one across under the bow turns it (each its own mesh, drawn turning).

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/cicada/build.py -- <textures dir> <out dir> [--stock] [--preview <png>]
        [--picture <png>] [--check]

Drawn with the game's building textures tiled, ambient occlusion and grime in the vertex colours. Writes madbeep_cicada_body.mesh, _ramp,
_propeller, _thruster, _thruster_big, _cells, _armour_scrap and _armour_plates (armour.py), _fins and madbeep_cicada.material; with --stock
only what the stock ship draws, quickly; with --check it also counts triangles and names what stands in the deck's room or under the ground.

Geometry is in the game's vehicle space (units of 10 cm; x across, y up, z forward, origin at the physics box's middle): the deck's box is
50 by 6 by 160, its deck at y 3 inside x +-23, its runners' undersides at y -4.5; the ramp is hinged at (0, 3, -80), 30 wide and 22 long, lying
along -z from its hinge in its own mesh; the bag's middle is at (0, 88, 0), 45 in radius and 250 to each end.
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from mathutils import Vector, noise

from common import formkit as fk, ogre_mesh  # noqa: E402
from common.blendkit import (OUT_DIR, PICTURE, PREVIEW, TEX_DIR, B, bake_vertex_ao, box, export_tiled, join, mesh_object, picture, reset, tiled_material,  # noqa: E402
                             torus, write_png, write_tiled_materials)
from common.boatkit import show_tints  # noqa: E402
from common.ogre_mesh import check_winding  # noqa: E402
from vehicles.cicada import armour  # noqa: E402
from vehicles.cicada import deck, drive, forms, gondola, plan  # noqa: E402

# Half the deck's length, its height, and the ground under a ship that stands (Cicada.cs's box, deck and runners).
HALF_Z, DECK, GROUND = 80.0, 3.0, -4.5
# The bag: its middle, its radius, half its length, how many gores it is sewn of, and the z of the girths that hold it down.
BAG, BAG_R, BAG_L, GORES = (0.0, 88.0, 0.0), 45.0, 250.0, 12
GIRTHS = [42.0 * i for i in range(-5, 6)]
# The propellers' hubs (Cicada.cs's rotors), their blades' radii and their rings'.
PROPELLER, PROPELLER_R, PROPELLER_RING = (0.0, 21.0, -190.0), 14.0, 16.2
THRUSTER, THRUSTER_R, THRUSTER_RING = (0.0, 27.0, 195.0), 9.0, 10.4
# The engine's pipe's end, pointing out, down and back (-0.6, -0.5, -0.7): Cicada.cs's outlet.
EXHAUST_END = (-15.6, 17.4, -175.4)


def bag_radius(z, radius=BAG_R, half=BAG_L):
    """The bag's radius at z: full along its middle, drawn in to a point at each end."""
    t = min(1.0, abs(z) / half)
    return radius * (1 - t ** 2.4) ** (1 / 2.4)


class Gasbag:
    """A gas bag along z, drawn in to a point at each end, sewn of gores, standing out a little between the straps that hold it at slings: the big
    one, and the cells beside it. ends are its rings' z beyond the last strap, middle its middle's (x, y) at a z."""

    def __init__(self, middle, radius, half, gores, slings, swell, ends, bulge, tape=0.6):
        self.middle, self.radius, self.half, self.gores, self.slings, self.swell, self.bulge = middle, radius, half, gores, slings, swell, bulge
        # The rings' z, none of them under a strap (the baked shade of one there would run right round as a dark band), and the angles round it
        # (radians from its top toward +x): the two edges of each seam's tape and two more on every gore.
        self.pitch = slings[1] - slings[0]
        self.rings = [-z for z in ends[::-1]] + [z + self.pitch * t for z in slings[:-1] for t in (0.065, 0.24, 0.5, 0.76, 0.935)] + list(ends)
        tape, gore = tape / radius, math.tau / gores
        self.angles = [gore * k + a for k in range(gores) for a in (-tape, tape, gore * 0.34, gore * 0.66)]

    def r(self, angle, z):
        """The drawn radius at angle on the ring at z: each length between two straps and each gore a little rounded."""
        full = bag_radius(z, self.radius, self.half)
        t, u = (z - self.slings[0]) / self.pitch % 1.0, (angle / math.tau * self.gores) % 1.0
        out = self.swell * (4 * t * (1 - t)) ** 0.75 if abs(z) < self.slings[-1] else 0.0
        return full + (out + self.bulge * (4 * u * (1 - u)) ** 0.6) * full / self.radius

    def on(self, angle, z, out=0.0):
        """The game point out units off the drawn bag at angle and z: on its flat faces, between its points as well."""
        z = max(self.rings[0], min(self.rings[-1], z))
        j = max(1, next(i for i, r in enumerate(self.rings) if r >= z))
        za, zb = self.rings[j - 1], self.rings[j]
        w = (z - za) / (zb - za)
        a = (angle - self.angles[0]) % math.tau + self.angles[0]
        k = max(i for i, x in enumerate(self.angles) if x <= a + 1e-9)
        a0, a1 = self.angles[k], self.angles[k + 1] if k + 1 < len(self.angles) else self.angles[0] + math.tau
        r0, r1 = (self.r(x, za) * (1 - w) + self.r(x, zb) * w for x in (a0, a1))
        r = r0 * r1 * math.sin(a1 - a0) / (r0 * math.sin(a - a0) + r1 * math.sin(a1 - a)) + out
        x, y = (p * (1 - w) + q * w for p, q in zip(self.middle(za), self.middle(zb)))
        return (x + math.sin(angle) * r, y + math.cos(angle) * r, z)

    def skin(self, name, m, odd=(), seed=12):
        """Its cloth: gores with a taped seam between each two, the texture running along it, the lengths between the straps of odd shades (odd:
        the few that are a good deal darker)."""
        angles, rings, n, bm, rng = self.angles, self.rings, len(self.angles), bmesh.new(), random.Random(seed)
        layer, shade = bm.loops.layers.float_vector.new("uv_own"), bm.faces.layers.float.new("shade_delta")
        rows = []
        for z in rings:
            x, y = self.middle(z)
            rows.append([bm.verts.new(B((x + math.sin(a) * self.r(a, z), y + math.cos(a) * self.r(a, z), z))) for a in angles])
        tile, last = m["bag"]["tile"], len(self.slings) - 1
        tones = {(i, k): rng.uniform(-0.055, 0.0) for i in range(-1, last + 1) for k in range(self.gores)}
        tones.update((k, -0.1) for k in odd)

        def uv(k, z):
            return Vector((angles[k % n] * self.radius / tile + (math.tau * self.radius / tile if k >= n else 0), z / tile, 1.0))

        for za, zb, a, b in zip(rings, rings[1:], rows, rows[1:]):
            middle = (za + zb) / 2
            for k in range(n):
                f = bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
                f.material_index = 1 if k % 4 == 0 else 0
                f[shade] = tones[max(-1, min(last, int((middle - self.slings[0]) // self.pitch))), k // 4]
                for loop, w in zip(f.loops, (uv(k, za), uv(k + 1, za), uv(k + 1, zb), uv(k, zb))):
                    loop[layer] = w
        for ring, z in ((rows[0], -self.half), (rows[-1], self.half)):
            x, y = self.middle(z)
            tip = bm.verts.new(B((x, y, z)))
            for k in range(n):
                f = bm.faces.new((ring[k], ring[(k + 1) % n], tip))
                f.material_index = 1
                for loop in f.loops:
                    loop[layer] = Vector((loop.vert.co.x / tile, loop.vert.co.z / tile, 1.0))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = mesh_object(name, bm, m["bag"])
        ob.data.materials.append(m["bag_seam"])
        return ob

    def girth(self, name, z, a0, a1, mat, wide=2.2, out=0.1, thick=0.24):
        """A flat strap across it at z from the angle a0 to a1, bent where the cloth is."""
        lo, hi = sorted((a0, a1))
        bends = [a + math.tau * k for a in self.angles for k in (-1, 0, 1)]
        way = [lo] + sorted(a for a in bends if lo + 0.01 < a < hi - 0.01) + [hi]
        return flat(name, [[self.on(a, z + dz * wide / 2, out + up * thick) for a in way] for dz, up in ((-1, 0), (1, 0), (1, 1), (-1, 1))], mat)

    def lengthwise(self, name, angle, zs, mat, wide=1.8, out=0.1, thick=0.2):
        """A flat strap along it: at angle(z) for each of zs."""
        return flat(name, [[self.on(angle(z) + side * wide / 2 / self.r(angle(z), z), z, out + up * thick) for z in zs]
                           for side, up in ((-1, 0), (1, 0), (1, 1), (-1, 1))], mat)


def V(p):
    return Vector(p)


def flat(name, edges, mat):
    """A strap from its four edges, each a list of game points."""
    return fk._ring_solid(name, edges + edges[:1], mat, False, 0)


HULL = Gasbag(lambda z: BAG[:2], BAG_R, BAG_L, GORES, GIRTHS, 1.9, (212.8, 220.0, 227.0, 233.5, 239.0, 243.5, 247.0, 249.2), 0.5)


def sailcloth(n=512, pitch=4):
    """The bag's cloth in art/textures, made when it isn't there: a plain weave, its threads of slightly odd shades and without a stain, which would
    repeat all over so big a thing (its stains are vertex colours: grime)."""
    path = os.path.join(TEX_DIR, "sailcloth.png")
    if os.path.exists(path):
        return
    rng = np.random.default_rng(8)
    across, along = np.arange(n) // pitch, np.arange(n) * math.tau / n
    threads = []
    for _ in range(2):      # each thread's own tone, thicker and thinner along it
        tone = 1 + 0.035 * rng.standard_normal((n // pitch, 1))
        for k in (1, 2, 3, 5, 8, 13):
            tone = tone + 0.016 * rng.standard_normal((n // pitch, 1)) * np.sin(k * along[None, :] + rng.uniform(0, math.tau, (n // pitch, 1)))
        threads.append(tone)
    round_ = 0.88 + 0.12 * np.sin(math.pi * (np.arange(n) % pitch + 0.5) / pitch)
    warp, weft = threads[0][across, :].T * round_[None, :], threads[1][across, :] * round_[:, None]
    value = np.where((across[None, :] + across[:, None]) % 2 == 0, warp, weft)
    rgba = np.ones((n, n, 4), dtype=np.float32)
    rgba[..., :3] = np.clip(value[..., None] * np.array((0.76, 0.735, 0.695)), 0, 1)
    write_png(path, rgba)


def leaves(z):
    """The angle from the bag's bottom at which a girth at z leaves it for the pole."""
    return math.acos(min(1.0, (bag_radius(z) + 0.7) / (BAG[1] - deck.pole(z)[0])))


def build_bag(m):
    """The bag in its net: flat girths over it, whose ends come down to the pole as tapes; a strap along each flank where they leave it; one patch; a
    cap at each end; a small fixed fin under its tail."""
    g = forms.Kit(m, 5)
    parts, on, strap = g.parts, HULL.on, m["bag_strap"]
    parts.append(HULL.skin("bag", m, ((2, 1), (7, 10), (5, 3), (8, 7), (1, 9))))
    for s in (-1, 1):
        parts.append(HULL.lengthwise(f"flank{s}", lambda z, s=s: math.pi - s * leaves(z), [z for z in HULL.rings if abs(z) <= 212.8], strap))
    for i, z in enumerate(GIRTHS):
        end = math.pi - leaves(z)
        feet = (z - 7.5, z + 7.5) if abs(z) < 200 else (math.copysign(194.0, z), math.copysign(202.9, z))        # the pole ends there
        parts.append(HULL.girth(f"girth{i}", z, -end, end, strap, out=0.32))
        for s in (-1, 1):
            at = V(on(s * end, z, 0.45))
            away = (at - V((*BAG[:2], z))).normalized()
            for k, zp in enumerate(feet):
                y, rp = deck.pole(zp)
                parts.append(fk.bar(f"girth_end{i}{s}{k}", at, (s * rp * 0.95, y + rp * 0.3, zp), 1.3, 0.16, strap, up=away, edge=0))
            parts.append(forms.turned(f"girth_ring{i}{s}", at + away * 0.15, away, [(-0.22, 1.0), (-0.22, 1.5), (0.22, 1.5), (0.22, 1.0)],
                    m["g_iron"], 10))
        for k, zp in enumerate(feet):
            y, rp = deck.pole(zp)
            g.add(forms.collar(f"girth_foot{i}{k}", (0, y, zp), (0, 0, 1), rp + 0.24, rp + 0.24, 2, 1.7, strap, count=10), (0.85, 1.0))
    # The patch, high on its right: a piece sewn on over a tear.
    a0, a1, z0, z1 = -0.98, -0.52, 91.0, 119.0
    rows = [[on(a0 + (a1 - a0) * u / 6 + 0.012 * noise.noise(Vector((u, v, 3.3))),
            z0 + (z1 - z0) * v / 6 + 0.9 * noise.noise(Vector((u, v, 7.7))), 0.3) for u in range(7)] for v in range(7)]
    parts.append(fk.grid("patch", rows, m["bag_patch"], 0.24, outward=(0, 60, 105)))
    for i, ((ua, va), (ub, vb)) in enumerate((((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0)))):
        for k in range(9):
            t = (k + 0.5) / 9
            u, v = ua + (ub - ua) * t, va + (vb - va) * t
            du, dv = (0.045, 0.0) if ua == ub else (0.0, 0.045)
            stitch = [on(a0 + (a1 - a0) * (u + q * du), z0 + (z1 - z0) * (v + q * dv), 0.42) for q in (-1, 1)]
            parts.append(forms.line(f"stitch{i}{k}", stitch, 0.16, strap, 4))
    # The neck it is filled by, tied off, beside the pole.
    x, z = 7.5, 21.0
    y = BAG[1] - math.sqrt(bag_radius(z) ** 2 - x * x)
    neck = [(x, y + 1.2, z, 2.3), (x + 0.1, y - 1.2, z, 1.7), (x + 0.3, y - 3.6, z + 0.2, 1.25), (x + 0.4, y - 4.6, z + 0.2, 0.55),
            (x + 0.5, y - 5.6, z + 0.3, 1.0), (x + 0.6, y - 7.0, z + 0.4, 1.35)]
    parts.append(forms.loft("neck", [(a, b, c, r, r * 0.8, 2.2) for a, b, c, r in neck], m["bag_seam"], (0, 0, 1), 10, 0.1))
    g.lash("neck_tie", neck[3][:3], (0.1, -1, 0), 0.8, 0.9)
    # The ends: the gores gathered under a boss, a strap round them, a ring to moor by at the nose.
    for s in (-1, 1):
        parts.append(forms.line(f"cap_strap{s}", [on(a, s * 243.5, 0.1) for a in HULL.angles], 0.3, strap, 5, closed=True))
        parts.append(fk.revolve(f"cap_boss{s}", (0, BAG[1], s * 249.0), (0, 0, s),
                [(0, 6.2), (0.6, 6.0), (1.2, 4.2), (1.6, 1.8), (1.7, 0.4)], m["g_iron"], 18))
    parts.append(torus("mooring_ring", (0, BAG[1] - 1.7, 251.4), 1.7, 0.3, m["g_steel"], axis="z", segments=14))
    # The fin: sailcloth between three bent ribs.
    root = [(0.0, BAG[1] - bag_radius(z) + 0.4, z) for z in (-176.0, -190.0, -205.0, -219.0, -232.0)]
    foot = [(0.0, y, z) for y, z in ((54.5, -186.0), (49.6, -200.0), (47.4, -216.0), (47.6, -231.0), (50.5, -243.0))]
    parts.append(forms.sheet("fin", root, foot, m["g_canvas"], 0.0, (1, 0, 0), 4, 0.2, 0.2, 9, 4, 1.4, 0.0, (-50, 55, -215)))
    for k, (a, b) in enumerate(zip(root, foot)):
        if k in (0, 2, 4):
            mid = (0.15, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + 1.6)
            parts.append(forms.line(f"fin_rib{k}", [p[:3] for p in forms.smooth([a, mid, b], 4)], 0.5, m["g_iron"], 6))
    parts.append(forms.line("fin_hem", [(x, y - 0.3, z) for x, y, z in foot], 0.26, strap, 5))
    return parts


CELL_L = 150.0


def cell_at(side):
    """The middle (x, y) at z of the cell on that side: it lies along the big bag's flank, a little below its middle and pressed into it."""
    a = math.radians(104.5)

    def middle(z):
        d = bag_radius(z) + 0.86 * bag_radius(z, 12.0, CELL_L)
        return BAG[0] + side * math.sin(a) * d, BAG[1] + math.cos(a) * d
    return middle


def across(ob):
    """Turns a joined mesh built along z so that it lies along x."""
    ob.rotation_euler = (0, 0, math.pi / 2)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(rotation=True)
    return ob


def build_cells(m):
    """The side cells: a slim bag of the same cloth along each flank, held to the big one by a strap round both at every girth it passes."""
    parts, strap = [], m["bag_strap"]
    for s in (-1, 1):
        cell = Gasbag(cell_at(s), 12.0, CELL_L, 6, [42.0 * i for i in range(-3, 4)], 0.9, (128.8, 135.0, 140.5, 145.0, 148.0, 149.6), 0.4, 0.45)
        parts.append(cell.skin(f"cell{s}", m, ((1, 4), (4, 1)) if s > 0 else ((3, 5), (0, 2)), 30 + s))
        for i, z in enumerate(cell.slings):
            # From the big bag, where a line touches both, round the cell's outside and back.
            big, small = bag_radius(z) + 0.4, bag_radius(z, 12.0, CELL_L)
            x, y = cell.middle(z)
            at, open_ = math.atan2(x - BAG[0], y - BAG[1]), math.acos((big - small) / math.hypot(x - BAG[0], y - BAG[1]))
            turns = [at + open_ * (1 - 2 * k / 10) for k in range(11)]
            path = [(HULL.on, turns[0])] + [(cell.on, a) for a in turns] + [(HULL.on, turns[-1])]
            wide, edges = 2.2, []
            for dz, up in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
                edges.append([on(a, z + dz * wide / 2, (0.62 if on == HULL.on else 0.15) + 0.24 * up) for on, a in path])
            parts.append(flat(f"cell_strap{s}{i}", edges, strap))
            for k, a in enumerate((turns[0], turns[-1])):
                p, away = V(HULL.on(a, z, 0.9)), Vector((math.sin(a), math.cos(a), 0.0))
                parts.append(forms.turned(f"cell_ring{s}{i}{k}", p, away, [(-0.22, 1.0), (-0.22, 1.5), (0.22, 1.5), (0.22, 1.0)], m["g_iron"], 10))
        for e in (-1, 1):
            parts.append(forms.line(f"cell_cap_strap{s}{e}", [cell.on(a, e * 145.0, 0.1) for a in cell.angles], 0.25, strap, 5, closed=True))
            x, y = cell.middle(e * CELL_L)
            parts.append(fk.revolve(f"cell_cap{s}{e}", (x, y, e * 149.4), (0, 0, e), [(0, 2.2), (0.4, 2.1), (0.8, 1.2), (0.9, 0.3)],
                    m["g_iron"], 12))
    return parts


# A tail fin's bent ribs: each from (z, off the bag) at its foot to (z, from the bag's axis) at its tip.
FIN = (((-142.0, 0.3), (-146.0, 40.6)), ((-152.0, 0.3), (-172.0, 50.0)), ((-165.0, 0.3), (-197.0, 57.5)), ((-181.0, 0.3), (-220.0, 61.0)),
       ((-203.0, 0.3), (-239.0, 58.0)), ((-232.0, 0.3), (-249.5, 47.0)))


def build_fins(m):
    """The tail fins: three of them beside the small one under the tail, each like an insect's wing: cloth between bent ribs that spread from the bag,
    and a line to the bag from either face."""
    g = forms.Kit(m, 13)
    parts, add, line = g.parts, g.add, forms.line
    for i, (turn, size) in enumerate(((0.0, 0.88), (math.radians(82), 1.0), (math.radians(-82), 1.0))):
        out, face = Vector((math.sin(turn), math.cos(turn), 0.0)), Vector((math.cos(turn), -math.sin(turn), 0.0))
        middle = V(BAG)

        def rib(u, v):
            """The game point at u along the ribs (0 the first, 5 the last) and v from its foot to its tip."""
            k = min(4, int(u))
            t = u - k
            ends = []
            for j in (k, k + 1):
                (zf, off), (zt, r) = FIN[j]
                base = HULL.r(turn, zf) + off
                ends.append((V((0, 0, zf)) + out * base, V((0, 0, zt)) + out * (base + (r - base) * size)))
            (a0, b0), (a1, b1) = ends
            a, b = a0.lerp(a1, t), b0.lerp(b1, t)
            p = a.lerp(b, v)
            p.z += 5.0 * v * (1 - v)                                # they bend back
            return middle + p + face * (2.6 * v * v * (1 if i != 2 else -1))      # and up, or aside

        rows = []
        for j in range(8):
            v, row = j / 7, []
            for k in range(21):
                u = k / 4
                f = u % 1.0
                p = rib(u, v * (1 - 0.042 * (4 * f * (1 - f)) ** 0.8 * (v > 0.99)))
                belly = 0.9 * 4 * f * (1 - f) * math.sin(math.pi * min(1.0, v * 0.9 + 0.1))
                row.append(tuple(p + face * (belly + 0.35 * noise.noise(Vector((u * 1.3 + i * 5, v * 2.2, 4))))))
            rows.append(row)
        ob = fk.grid(f"fin{i}", rows, m["g_canvas"], 0.2, outward=tuple(rib(2.5, 0.5) - face * 40))
        add(ob, (0.92, 1.0))
        for k in range(6):
            pts = [tuple(rib(k, j / 6)) for j in range(7)]
            add(line(f"fin_rib{i}{k}", pts, [0.62 - 0.36 * j / 6 for j in range(7)], m["g_iron"], 6), (0.88, 1.0))
        # Two finer veins across them.
        for k, (v, u0) in enumerate(((0.38, 1.0), (0.7, 0.6))):
            add(line(f"fin_vein{i}{k}", [tuple(rib(u0 + (5 - u0) * j / 14, v + 0.05 * math.sin(j * 0.9 + k))) for j in range(15)], 0.24,
                    m["g_iron"], 5), (0.88, 1.0))
        # The front edge, from tip to tip. A pole along the foot, lashed to the girths it crosses.
        add(line(f"fin_edge{i}", [tuple(rib(u / 4, 1.0)) for u in range(0, 13)], [0.5 - 0.02 * u for u in range(13)], m["g_iron"], 6), (0.88, 1.0))
        zs = [z for z in HULL.rings if -240 < z < -138]
        add(line(f"fin_foot{i}", [HULL.on(turn, z, 0.75) for z in zs], 0.62, m["g_pole"], 6), (0.85, 1.0))
        for z in (-210.0, -168.0, -146.0, -232.0):
            p = V(HULL.on(turn, z, 0.75))
            add(forms.collar(f"fin_lash{i}{int(z)}", tuple(p), (0, 0, 1), 0.95, 0.95, 2.4, 2.0, m["bag_strap"], tuple(out), count=8), (0.85, 1.0))
        for k, side in enumerate((-1, 1)):
            for u, v, z in ((2, 0.72, -168.0), (4, 0.72, -210.0)):
                p, q = rib(u, v), HULL.on(turn + side * 0.62, z, 0.3)
                add(line(f"fin_line{i}{k}{u}", [tuple(p), q], 0.2, m["bag_strap"], 4))
    return parts


def grime(p, material):
    """The dirt on the airship (a vertex colour factor, 1 clean): darker toward the ground, soot on the bag's underside over the engines, wide soft
    stains on the bag, and on the capsule what splashes up from the deck and runs off its strap."""
    low = 0.78 + 0.22 * max(0.0, min(1.0, (p[1] - GROUND) / 8))
    d = math.sqrt(p[0] ** 2 + (p[1] - 40) ** 2 * 0.5 + (min(max(p[2], -205.0), -165.0) - p[2]) ** 2)
    f = low * (0.86 + 0.14 * max(0.0, min(1.0, (d - 6) / 30)))
    if material == "GShell":
        splash = max(0.0, min(1.0, (10.5 + 3 * noise.noise(Vector(p) / 6) - p[1]) / 8))
        run = max(0.0, 1 - abs(p[2] - 65.6) / 2.6) * (0.5 + 0.5 * noise.noise(Vector(p) / 3))
        d = 0.42 * splash + 0.4 * max(0.0, noise.noise(Vector(p) / 7.5 + Vector((3, 1, 8))) - 0.02) + 0.3 * run
        d *= 1 if p[2] > 49 else 0.5        # the armour's plates along the deck
        return f * (1 - 0.8 * d), f * (1 - d), f * (1 - 1.2 * d)
    if material not in ("Bag", "BagSeam"):
        return f, f, f
    x, y, z = p[0] / 34, p[1] / 34, p[2] / 52
    stain = 0.13 * max(0.0, noise.noise(Vector((x, y, z))) + 0.1) + 0.1 * max(0.0, noise.noise(Vector((x * 2.3 + 9, y * 2.3, z * 2.3))) - 0.05)
    return f * (1 - 0.8 * stain), f * (1 - stain), f * (1 - 1.25 * stain)


def figure(n, at, mat):
    """A standing figure of boxes for the preview, its feet at the game point at: 17 tall."""
    x, y, z = at
    return join(f"figure{n}", [box(f"legs{n}", (x - 1.6, y, z - 1.0), (x + 1.6, y + 8.5, z + 1.0), mat, 0.3),
                               box(f"torso{n}", (x - 2.0, y + 8.5, z - 1.2), (x + 2.0, y + 14.5, z + 1.2), mat, 0.4),
                               box(f"head{n}", (x - 1.0, y + 14.8, z - 1.0), (x + 1.0, y + 17.2, z + 1.0), mat, 0.4)])


def placed(ob, at, turn=None):
    c = ob.copy()
    c.data = ob.data
    c.location = B(at)
    if turn:
        c.rotation_euler = turn
    bpy.context.collection.objects.link(c)
    return c


def render_preview(path, groups):
    """EEVEE renders, the tints shown: the stock ship from the front and rear three-quarters, the side, under the bow and the stern, the
    deck with figures on it, the platform with each tier of armour, and the ship with every upgrade (the armour plates)."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1400, 950
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=6000, location=B((0, GROUND, 0)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.clip_end = 8000
    scene.camera = cam
    stock, full, people, scrap, plates = groups["stock"], groups["full"], groups["people"], groups["scrap"], groups["plates"]
    views = (
        ("", (330, 110, 430), (0, 55, 0), 34, stock + people),
        ("-rear", (-330, 120, -440), (0, 55, 0), 34, stock + people),
        ("-side", (-640, 40, 0), (0, 60, 0), 36, stock + people),
        ("-deck", (70, 42, -120), (0, 8, 10), 30, stock + people),
        ("-deck-top", (0, 40.9, -30), (0, 3, -29.9), 14, stock + people),
        ("-cabin", (-40, 22, 20), (0, 10, 66), 30, stock + people),
        ("-prow", (70, 30, 150), (0, 8, 60), 30, stock + people),
        ("-under", (90, -3, 40), (0, 0, 20), 30, stock),
        ("-stern", (-110, 20, -270), (0, 26, -170), 34, stock + people),
        ("-bow", (90, 12, 280), (0, 30, 180), 34, stock + people),
        ("-scrap", (100, 34, 125), (0, 4, 5), 28, scrap + people),
        ("-scrap-rear", (-100, 38, -130), (0, 4, -10), 28, scrap + people),
        ("-plates", (100, 34, 125), (0, 4, 5), 28, plates + people),
        ("-plates-rear", (-100, 38, -130), (0, 4, -10), 28, plates + people),
        ("-full", (330, 110, 430), (0, 55, 0), 34, full + people),
        ("-full-rear", (-300, 150, -460), (0, 60, -60), 34, full + people),
        ("-full-deck", (-95, 30, -40), (0, 8, 10), 30, full + people),
    )
    everything = set(stock + full + people + scrap + plates)
    for suffix, eye, target, lens, shown in views:
        for ob in everything:
            ob.hide_render = ob not in shown
        cam.data.lens = lens
        cam.location = B(eye)
        cam.rotation_euler = (B(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def in_the_way(p):
    """Whether the game point p is in the room the deck and its pockets keep free: over their planks, up to well over a standing head."""
    x, y, z = abs(p[0]), p[1], p[2]
    return DECK + 0.4 < y < 26 and (x < 23 and -HALF_Z + 4 < z < 47.4 or x < 37 and any(abs(z - m) < 8 for m in plan.POCKETS))


def count_triangles(name, parts):
    """Where the triangles go, the parts of one name together; and what reaches below the ground or into the deck's room."""
    dg, sums = bpy.context.evaluated_depsgraph_get(), {}
    for ob in parts:
        me = ob.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        key = ob.name.rstrip("0123456789.-_")
        sums[key] = sums.get(key, 0) + len(me.loop_triangles)
        if me.vertices and (low := min((ob.matrix_world @ v.co).z for v in me.vertices)) < GROUND - 0.02:
            print("TOO LOW", ob.name, round(low, 2))
        if (name == "body" or name.startswith("armour")) and any(in_the_way((-q.x, q.z, q.y)) for q in (ob.matrix_world @ v.co for v in me.vertices)):
            print("IN THE WAY", ob.name)
        ob.evaluated_get(dg).to_mesh_clear()
    top = sorted(sums.items(), key=lambda kv: -kv[1])
    print("TRIANGLES", name, sum(sums.values()), " ".join(f"{k}:{n}" for k, n in top[:45]))


def warn_winding(name, vertices, indices):
    """For a quick build: what the mesh writer would stop at, only told."""
    try:
        check_winding(name, vertices, indices)
    except SystemExit as e:
        print("WINDING", e)


def main():
    if "--stock" in sys.argv:
        ogre_mesh.check_winding = warn_winding
    reset()
    os.makedirs(OUT_DIR, exist_ok=True)
    prefix = "MadBeepCicada"
    sailcloth()
    m = plan.materials()
    cloth = "Tiling_Cloth_diffuse.dds", "Tiling_Cloth_normal.dds"
    m["bag"] = tiled_material("Bag", "sailcloth.png", 22, own=True, rough=0.95, bump=False, tint=(0.62, 0.53, 0.41))
    m["bag_seam"] = tiled_material("BagSeam", "sailcloth.png", 22, own=True, rough=0.95, bump=False, tint=(0.48, 0.395, 0.295))
    m["bag_patch"] = tiled_material("BagPatch", cloth[0], 24, cloth[1], rough=0.95, tint=(0.54, 0.51, 0.43))
    m["bag_strap"] = tiled_material("BagStrap", cloth[0], 12, cloth[1], rough=0.95, tint=(0.42, 0.40, 0.38))
    used = []

    def write(name, parts, dirt=grime):
        if "--stock" in sys.argv or "--check" in sys.argv:
            count_triangles(name, parts)
        ob = join(name, parts, angle=50)
        bake_vertex_ao(ob, 12 if "--stock" in sys.argv else 48)
        used.extend(export_tiled(ob, prefix, os.path.join(OUT_DIR, f"madbeep_cicada_{name}.mesh"), dirt))
        return ob

    body = write("body", build_bag(m) + drive.build_rings(m, PROPELLER, PROPELLER_RING, THRUSTER, THRUSTER_RING) + gondola.build(m, PROPELLER,
            EXHAUST_END))
    ramp = write("ramp", gondola.build_ramp(m), None)
    prop = write("propeller", drive.build_propeller(m, PROPELLER_R, 3, "propeller"), None)
    thruster = write("thruster", [across(join("thruster_z", drive.build_propeller(m, THRUSTER_R, 3, "thruster")))], None)
    if "--stock" in sys.argv:   # only what the stock ship draws, to look at a change quickly
        write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cicada.material"), prefix, list(m.values()), OUT_DIR)
        return
    thruster_big = write("thruster_big", [across(join("thruster_big_z", drive.build_propeller(m, THRUSTER_R + 0.6, 5, "thruster_big")))], None)
    cells = write("cells", build_cells(m))
    scrap = write("armour_scrap", armour.build(m, "scrap"))
    plates = write("armour_plates", armour.build(m, "plates"))
    fins = write("fins", build_fins(m))
    write_tiled_materials(os.path.join(OUT_DIR, "madbeep_cicada.material"), prefix, list(dict.fromkeys(used)), OUT_DIR)

    if PICTURE:
        picture([body], PICTURE, [placed(ramp, (0, DECK, -HALF_Z), (math.pi / 2, 0, 0)), placed(prop, PROPELLER), placed(thruster, THRUSTER)])

    if PREVIEW:
        show_tints(m)
        skin = bpy.data.materials.new("figure")
        skin.use_nodes = True
        skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.55, 0.15, 1)
        skin["tint"] = (1.0, 1.0, 1.0)
        people = [figure(i, at, skin) for i, at in enumerate(((8, DECK, -20), (-10, DECK, 10), (31, DECK, plan.POCKETS[0] - 4),
                                                              (-31, DECK, plan.POCKETS[1] + 4), (60, GROUND, -40)))]
        people += [figure(10 + i, (x, y, z + 1.5), skin) for i, (x, y, z) in enumerate(plan.SEATS)]
        # The ramp raised at the stern, as it flies: up about its hinge.
        up = placed(ramp, (0, DECK, -HALF_Z), (math.pi / 2, 0, 0))
        shown = [body, up, placed(prop, PROPELLER)]
        groups = {"stock": shown + [placed(thruster, THRUSTER)],
                  "full": shown + [placed(thruster_big, THRUSTER), cells, plates, fins],
                  "scrap": shown + [placed(thruster, THRUSTER), scrap], "plates": shown + [placed(thruster, THRUSTER), plates],
                  "people": people}
        for ob in (ramp, prop, thruster, thruster_big):
            bpy.data.objects.remove(ob)
        render_preview(PREVIEW, groups)


main()
