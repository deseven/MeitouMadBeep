"""Shared helpers of the boats' art scripts (build_goby.py, build_cod.py, ...), on blendkit: a hull lofted from cross-sections as a thick
shell, the boards fitted inside it, the materials the boats share, a lantern, and the previews (the hull sitting in a water plane).

Game vehicle space as blendkit's: units of 10 cm, x across, y up, z forward.
"""
import math

import bmesh
import bpy

from blendkit import B, box, cylinder, hull, mesh_object, tiled_material, torus, tube


class Hull:
    """A hard-chine hull: at each z a half beam, the bottom's and the sheer's heights; the bottom is `flat` of the beam wide with a keel
    `vee` under its middle; `thick` planking. Its ends are cut square (close them with transom)."""

    def __init__(self, z0, z1, beam, bottom, sheer, flat=0.75, vee=0.0, thick=0.5, stations=25):
        self.z0, self.z1, self.beam, self.bottom, self.sheer = z0, z1, beam, bottom, sheer
        self.flat, self.vee, self.thick, self.stations = flat, vee, thick, stations

    def zs(self):
        return [self.z0 + (self.z1 - self.z0) * i / (self.stations - 1) for i in range(self.stations)]

    def outer(self, z):
        """The outer section at z from the right gunwale round the keel to the left one (x, y)."""
        b, lo, hi = self.beam(z), self.bottom(z), self.sheer(z)
        f = b * self.flat
        return [(b, hi), (f, lo), (0.0, lo - self.vee), (-f, lo), (-b, hi)]

    def inner(self, z):
        """The inner section at z, from the left gunwale to the right one."""
        b, lo, hi, t = self.beam(z), self.bottom(z), self.sheer(z), self.thick
        f, w = max(0.05, b * self.flat - t), max(0.1, b - t)
        return [(-w, hi), (-f, lo + t), (0.0, lo + t - self.vee), (f, lo + t), (w, hi)]

    def half(self, z, y):
        """The inside's half width at z and height y."""
        b, lo, hi, t = self.beam(z), self.bottom(z) + self.thick, self.sheer(z), self.thick
        f, w = max(0.05, b * self.flat - t), max(0.1, b - t)
        k = max(0.0, min(1.0, (y - lo) / max(1e-6, hi - lo)))
        return f + (w - f) * k

    def side(self, z, y):
        """The outside's half width at z and height y."""
        b, lo, hi = self.beam(z), self.bottom(z), self.sheer(z)
        k = max(0.0, min(1.0, (y - lo) / max(1e-6, hi - lo)))
        return b * self.flat + (b - b * self.flat) * k

    def plate(self, name, side, za, zb, ya, yb, mat, proud=0.12):
        """A plate lying on the outside of the planking on side (1 or -1), from za to zb and ya to yb."""
        pts = [(side * (self.side(z, y) + d), y, z) for z in (za, (za + zb) / 2, zb) for y in (ya, yb) for d in (-0.1, proud)]
        return hull(name, pts, mat, 0.03)

    def shell(self, name, outside, inside, rail=None):
        """The planking: the outside, the inside and the gunwales' tops (rail, the inside's material by default)."""
        bm = bmesh.new()
        rings = [[bm.verts.new(B((x, y, z))) for x, y in self.outer(z) + self.inner(z)] for z in self.zs()]
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for k in range(n):
                face = bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
                face.material_index = 0 if k < 4 else 2 if k in (4, 9) else 1
        for ring, flip in ((rings[0], False), (rings[-1], True)):
            for k in (0, 1, 2, 3):   # the planking's cut edge, a quad from each outer segment to the inner one facing it
                quad = (ring[k], ring[k + 1], ring[8 - k], ring[9 - k])
                bm.faces.new(quad[::-1] if flip else quad).material_index = 2
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        ob = mesh_object(name, bm, outside)
        ob.data.materials.append(inside)
        ob.data.materials.append(rail or inside)
        return ob

    def transom(self, name, z, mat, thick=None, top=None):
        """A board closing the hull at z (an end), its top just under the sheer or at top. It is let into the planking (its edge in the
        middle of the planks' thickness) and set back from their ends: no face of it lies in one of the shell's."""
        t = thick or self.thick
        way = 1 if z <= (self.z0 + self.z1) / 2 else -1
        pts = []
        for zz in (z + way * 0.08, z + way * t):
            lid = self.sheer(zz) - 0.08 if top is None else top
            pts += [((xo + xi) / 2, min((yo + yi) / 2, lid), zz) for (xo, yo), (xi, yi) in zip(self.outer(zz), self.inner(zz)[::-1])]
        return hull(name, pts, mat, 0.08)

    def boards(self, name, za, zb, y, mat, thick=0.4, step=None, gap=0.3):
        """Boards across the inside from za to zb, their tops at y, fitted to the planking (gap short of it)."""
        step = step or (self.z1 - self.z0) / (self.stations - 1)
        count = max(1, round(abs(zb - za) / step))
        parts = []
        for i in range(count):
            a, b = za + (zb - za) * i / count, za + (zb - za) * (i + 1) / count
            pts = [(s * max(0.1, self.half(z, yy) - gap), yy, z) for z in (a, b) for yy in (y, y - thick) for s in (-1, 1)]
            parts.append(hull(f"{name}{i}", pts, mat, 0.04))
        return parts

    def rail(self, name, mat, radius=0.3, za=None, zb=None, side=1, lift=0.0, inset=0.0):
        """A rubbing strake or a rail along a gunwale from za to zb."""
        za, zb = self.z0 if za is None else za, self.z1 if zb is None else zb
        pts = [(side * (self.beam(z) - inset), self.sheer(z) + lift, z) for z in self.zs() if za - 1e-6 <= z <= zb + 1e-6]
        return tube(name, pts, radius, mat, sides=8)


def ease(t, power=2.0):
    """0 below 0, rising as t to the power above."""
    return max(0.0, t) ** power


def materials():
    """The boats' materials: the game's building textures tiled (its boards for the planking, lying along a hull's sides and across its
    decks; dark old timber for posts; cloth for a straw mat; riveted plating, grey paint and galvanised sheet for the steel hulls; painted and
    bare steel), the mod's own rope, leather and lamp glass."""
    return {
        "hull": tiled_material("Hull", "ConcretePlates0097_23_M.dds", 20, "ConcretePlates0097_23_M_n.dds", rough=0.8, tint=(0.56, 0.6, 0.5)),
        "wood": tiled_material("Wood", "ConcretePlates0097_23_M.dds", 20, "ConcretePlates0097_23_M_n.dds", rough=0.8, tint=(0.8, 0.74, 0.6)),
        "crate": tiled_material("Crate", "ConcretePlates0097_23_M.dds", 12, "ConcretePlates0097_23_M_n.dds", rough=0.8, tint=(0.85, 0.7, 0.5)),
        "post": tiled_material("Post", "OldTimber_DIF.dds", 12, "OldTimber_NML.dds", rough=0.8, tint=(1.0, 0.88, 0.7)),
        "deck": tiled_material("Deck", "ConcretePlates0097_23_M.dds", 24, "ConcretePlates0097_23_M_n.dds", rough=0.75, tint=(0.95, 0.86, 0.7)),
        "bamboo": tiled_material("Bamboo", "ConcretePlates0097_23_M.dds", 10, "ConcretePlates0097_23_M_n.dds", rough=0.6, tint=(1.0, 0.86, 0.52)),
        "mat": tiled_material("Mat", "Tiling_Cloth_diffuse.dds", 12, "Tiling_Cloth_normal.dds", rough=0.9, tint=(1.0, 0.94, 0.7)),
        "canvas": tiled_material("Canvas", "Tiling_Cloth_diffuse.dds", 10, "Tiling_Cloth_normal.dds", rough=0.9, tint=(0.62, 0.58, 0.48)),
        "paint": tiled_material("Paint", "Severe_C_01.dds", 14, rough=0.7, tint=(0.8, 0.8, 0.75)),
        "plating": tiled_material("Plating", "metalplates01.dds", 40, "metalplates01_n.dds", rough=0.7, metal=0.3, tint=(0.72, 0.78, 0.8)),
        "grey": tiled_material("Grey", "Scratch_C_13.dds", 40, "Scratch_C_13_n.dds", rough=0.7, metal=0.3, tint=(0.72, 0.76, 0.8)),
        "galv": tiled_material("Galv", "GalvRoof.dds", 30, rough=0.6, metal=0.4, tint=(0.8, 0.82, 0.8)),
        "red": tiled_material("Red", "redpaintrust.dds", 12, "redpaintrust_n.dds", rough=0.7, tint=(0.75, 0.45, 0.38)),
        "rust": tiled_material("Rust", "Corrosion_C_12.dds", 10, "Corrosion_C_12_n.dds", rough=0.8, metal=0.4, tint=(0.75, 0.72, 0.7)),
        "steel": tiled_material("Steel", "basicGate.dds", 8, "basicGate_n.dds", rough=0.5, metal=0.6, tint=(0.75, 0.77, 0.75)),
        "dark": tiled_material("Dark", "basicGate.dds", 6, "basicGate_n.dds", rough=0.55, metal=0.5, tint=(0.4, 0.4, 0.4)),
        "plate": tiled_material("Plate", "Diamondplate2.dds", 6, rough=0.5, metal=0.6, tint=(0.6, 0.6, 0.55)),
        "hole": tiled_material("Hole", "basicGate.dds", 6, "basicGate_n.dds", rough=0.9, metal=0.2, tint=(0.1, 0.1, 0.1)),
        "rope": tiled_material("Rope", "rope.png", 3, own=True, rough=0.9),
        "leather": tiled_material("Leather", "leather.png", 6, own=True, rough=0.8),
        "amber": tiled_material("Amber", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.7, 0.3)),
        "glass": tiled_material("Glass", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.55, 0.62, 0.7)),
        "port": tiled_material("Port", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.9, 0.12, 0.08)),
        "starboard": tiled_material("Starboard", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(0.1, 0.75, 0.3)),
        "white": tiled_material("White", "engine.png", 30, own=True, rough=0.2, bump=False, tint=(1.0, 0.97, 0.88)),
    }


def lantern(add, name, at, m, radius=1.0, height=2.2):
    """A paper lantern, its middle at the game point at: a glowing drum between two dark caps, a ring to hang it by."""
    x, y, z = at
    add(cylinder(f"{name}_paper", at, radius, height, m["amber"], axis="y", segments=12, bevel=0.25))
    for k, s in ((0, -1), (1, 1)):
        add(cylinder(f"{name}_cap{k}", (x, y + s * (height / 2 + 0.1), z), radius * 0.75, 0.3, m["dark"], axis="y", segments=12, bevel=0.05))
    add(torus(f"{name}_ring", (x, y + height / 2 + 0.55, z), 0.3, 0.07, m["dark"], axis="x", segments=10))


def sidelight(add, name, at, side, m, stand):
    """A ship's sidelight, its lens' middle at the game point at, on side (1 port, +x: red; -1 starboard: green): a coloured drum between two
    dark caps on a stalk down to stand (a rail post's top), a screen board inboard of it so it is not seen across the bow."""
    x, y, z = at
    add(cylinder(f"{name}_lens", at, 0.8, 1.6, m["port" if side > 0 else "starboard"], axis="y", segments=12, bevel=0.15))
    for k, s in ((0, -1), (1, 1)):
        add(cylinder(f"{name}_cap{k}", (x, y + s * 0.9, z), 1.0, 0.3, m["dark"], axis="y", segments=12, bevel=0.05))
    xi = x - side * 1.15
    add(box(f"{name}_screen", (xi - 0.12, y - 1.1, z - 1.0), (xi + 0.12, y + 1.1, z + 1.8), m["dark"], 0.04))
    add(tube(f"{name}_stalk", [(x, stand, z), (x, y - 0.95, z)], 0.3, m["dark"], sides=8))


def white_light(add, name, at, way, m, stand=None):
    """A ship's white masthead or stern light, its lens' middle at the game point at, shining way along z (1 ahead, -1 astern): a white drum
    between two dark caps, a screen board behind it (fixed to a mast or a wall there), on a stalk down to stand if one is given."""
    x, y, z = at
    add(cylinder(f"{name}_lens", at, 0.8, 1.6, m["white"], axis="y", segments=12, bevel=0.15))
    for k, s in ((0, -1), (1, 1)):
        add(cylinder(f"{name}_cap{k}", (x, y + s * 0.9, z), 1.0, 0.3, m["dark"], axis="y", segments=12, bevel=0.05))
    zb = z - way * 1.15
    add(box(f"{name}_screen", (x - 1.1, y - 1.1, zb - 0.12), (x + 1.1, y + 1.1, zb + 0.12), m["dark"], 0.04))
    if stand is not None:
        add(tube(f"{name}_stalk", [(x, stand, z), (x, y - 0.95, z)], 0.3, m["dark"], sides=8))


def crate(add, name, lo, hi, mat, edge, slat=0.25):
    """A crate from game corners lo..hi: a box with a frame of edge round its long faces."""
    add(box(name, lo, hi, mat, 0.08))
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    for i, (x, z) in enumerate(((x0, z0), (x0, z1), (x1, z0), (x1, z1))):
        add(box(f"{name}_post{i}", (x - slat / 2, y0, z - slat / 2), (x + slat / 2, y1 + 0.05, z + slat / 2), edge, 0.04))
    for i, y in enumerate((y0 + slat, y1 - slat)):
        add(box(f"{name}_band{i}", (x0 - 0.08, y - slat / 2, z0 - 0.08), (x1 + 0.08, y + slat / 2, z1 + 0.08), edge, 0.04))


def bench(add, name, x0, x1, top, z, floor, m, depth=3.6, cushion=None):
    """A thwart bench across x0..x1, its cushion's top at top and middle at z, on board legs down to floor."""
    add(box(f"{name}_seat", (x0, top - 0.5, z - depth / 2), (x1, top, z + depth / 2), cushion or m["post"], 0.12))
    for i, x in enumerate((x0 + 0.6, x1 - 0.6)):
        add(box(f"{name}_leg{i}", (x - 0.3, floor, z - depth / 2 + 0.4), (x + 0.3, top - 0.5, z + depth / 2 - 0.4), m["post"], 0.06))


def propeller(add, name, at, radius, m, blades=3):
    """A screw at the game point at, its shaft along z, its blades pitched (flat ones would lie in one plane at the boss)."""
    x, y, z = at
    add(cylinder(f"{name}_boss", at, radius * 0.28, radius * 0.6, m["dark"], axis="z", segments=10, bevel=0.05))
    for i in range(blades):
        a = 2 * math.pi * i / blades
        blade = box(f"{name}_blade{i}", (-radius * 0.3, 0.0, -0.08), (radius * 0.3, radius, 0.08), m["steel"], 0.04)
        blade.location = B(at)
        # Pitched about its own length (Blender z), then turned about the shaft (game z is Blender y).
        blade.rotation_mode = "ZYX"
        blade.rotation_euler = (0, a, 0.35)
        add(blade)


def show_tints(materials):
    """For the preview only: each material's colour times its tint (the game multiplies it in through the vertex colours)."""
    for mat in materials.values():
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = nodes.get("Principled BSDF")
        image = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
        mix = nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*mat["tint"], 1.0)
        if image:
            links.new(image.outputs["Color"], mix.inputs["A"])
        else:
            mix.inputs["A"].default_value = (0.6, 0.6, 0.6, 1.0)
        links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])


def render_setup(waterline, size=4000):
    """EEVEE, a sky, a sun and the water's plane at the game height waterline (None: no water)."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 900
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.65, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.2
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(40), math.radians(15), math.radians(30))
    bpy.context.collection.objects.link(sun)
    if waterline is not None:
        bpy.ops.mesh.primitive_plane_add(size=size, location=B((0, waterline, 0)))
        water = bpy.data.materials.new("water")
        water.use_nodes = True
        bsdf = water.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (0.1, 0.2, 0.24, 1)
        bsdf.inputs["Roughness"].default_value = 0.35
        bpy.context.active_object.data.materials.append(water)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.data.lens = 40
    cam.data.clip_end = 5000
    scene.camera = cam
    return cam


def render(cam, path, views, target=(0, 0, 0)):
    """Renders each (suffix, eye) view looking at target; the first suffix is usually ""."""
    for suffix, eye in views:
        cam.location = B(eye)
        cam.rotation_euler = (B(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.render.filepath = path.replace(".png", suffix + ".png")
        bpy.ops.render.render(write_still=True)


def views(scale):
    """The usual three: front and rear three-quarters and the left side, scale times the Geep's distances."""
    return [("", (26 * scale, 16 * scale, 34 * scale)), ("-rear", (-28 * scale, 18 * scale, -32 * scale)), ("-side", (-40 * scale, 6 * scale, 2 * scale))]


def headlamp(add, name, at, m, radius=1.2, way=1):
    """A bucket lamp at the game point at (its glass's middle), facing along z (way 1 ahead, -1 astern)."""
    x, y, z = at
    add(cylinder(f"{name}_bucket", (x, y, z - way * 0.9), radius, 1.8, m["dark"], axis="z", segments=14, bevel=0.2))
    add(torus(f"{name}_ring", (x, y, z - way * 0.05), radius, 0.14, m["steel"], axis="z", segments=16))
    add(cylinder(f"{name}_glass", (x, y, z - way * 0.045), radius * 0.9, 0.25, m["glass"], axis="z", segments=14, bevel=0.05))


def fender(add, name, at, m, radius=2.2):
    """An old tyre hung on a hull's side as a fender, at the game point at, flat against a side across x, on a rope up to the rail."""
    x, y, z = at
    add(torus(f"{name}_tyre", at, radius, radius * 0.38, m["dark"], axis="x", segments=16))
    add(tube(f"{name}_rope", [(x, y + radius, z), (x, y + radius * 2.6, z)], 0.12, m["rope"]))


def window_wall(add, name, along, at, lo, hi, y0, sill, head, y1, panes, mat, thick=0.8, post=1.0, door=None, trim=0.0):
    """A wall with a row of bare window frames (no glass): along game axis along ("x" or "z") from lo to hi at the other axis' at, solid from
    y0 to sill and from head to y1, panes openings between posts; door (a, b): a doorway from a to b down to y0 instead of the sill there; trim: how much is cut off both ends (a wall standing between two others)."""
    def piece(n, a, b, ya, yb):
        a, b = max(a, lo + trim), min(b, hi - trim)
        if b - a < 1e-3 or yb - ya < 1e-3:
            return
        if along == "x":
            add(box(f"{name}_{n}", (a, ya, at - thick / 2), (b, yb, at + thick / 2), mat, 0.08))
        else:
            add(box(f"{name}_{n}", (at - thick / 2, ya, a), (at + thick / 2, yb, b), mat, 0.08))

    if door:
        piece("sill_a", lo, door[0] - post / 2, y0, sill)
        piece("sill_b", door[1] + post / 2, hi, y0, sill)
    else:
        piece("sill", lo, hi, y0, sill)
    piece("head", lo, hi, head, y1)
    for i in range(panes + 1):
        c = lo + post / 2 + (hi - lo - post) * i / panes
        if door and door[0] < c < door[1]:
            continue
        piece(f"post{i}", c - post / 2, c + post / 2, sill, head)
    if door:
        for i, c in enumerate(door):
            piece(f"jamb{i}", c - post / 2, c + post / 2, y0, head)


def house(add, name, x0, x1, z0, z1, y0, sill, head, y1, panes_x, panes_z, mat, roof, thick=0.8, door=None, overhang=1.2):
    """A deckhouse of four window walls (panes_x across its front and back, panes_z along its sides) under a roof slab; door (a, b): a
    doorway across x in its back wall."""
    window_wall(add, f"{name}_front", "x", z1 - thick / 2, x0, x1, y0, sill, head, y1, panes_x, mat, thick)
    window_wall(add, f"{name}_back", "x", z0 + thick / 2, x0, x1, y0, sill, head, y1, panes_x, mat, thick, door=door)
    for side, x in ((0, x0 + thick / 2), (1, x1 - thick / 2)):
        window_wall(add, f"{name}_side{side}", "z", x, z0, z1, y0, sill, head, y1, panes_z, mat, thick, trim=thick)
    add(box(f"{name}_roof", (x0 - overhang, y1, z0 - overhang), (x1 + overhang, y1 + 0.7, z1 + overhang), roof, 0.15))


def rails(add, name, points, m, height=9.0, every=12.0, first=True, last=True):
    """A guard rail through game points (a deck's edge): stanchions about every units apart and two wires; without first or last, no
    stanchion at that end (another run's stands there)."""
    posts = []
    for (a, b) in zip(points, points[1:]):
        length = math.dist(a, b)
        n = max(1, round(length / every))
        posts += [tuple(a[k] + (b[k] - a[k]) * i / n for k in range(3)) for i in range(n)]
    posts.append(points[-1])
    for i, (x, y, z) in enumerate(posts):
        if (i == 0 and not first) or (i == len(posts) - 1 and not last):
            continue
        add(tube(f"{name}_post{i}", [(x, y, z), (x, y + height, z)], 0.22, m["steel"], sides=6))
    for k, h in enumerate((height, height * 0.5)):
        add(tube(f"{name}_wire{k}", [(x, y + h, z) for x, y, z in posts], 0.12, m["dark"], sides=6))


def turret_tub(add, name, at, floor, m, radius=7.0, wall=4.5, gap=None):
    """A gun tub: a pedestal up to the turret's foot at the game point at from a floor at floor, inside a ring of armour plates wall high
    (gap: the yaw, radians from +z toward +x, of a plate left out for the gunner's way in)."""
    x, y, z = at
    add(cylinder(f"{name}_column", (x, (floor + y) / 2, z), 1.5, y - floor - 0.3, m["rust"], axis="y", segments=12, bevel=0.1))
    add(cylinder(f"{name}_ring", (x, y - 0.3, z), 2.4, 0.6, m["steel"], axis="y", segments=16, bevel=0.1))
    add(cylinder(f"{name}_foot", (x, floor + 0.3, z), 3.0, 0.6, m["plate"], axis="y", segments=16, bevel=0.1))
    plates = 10
    for i in range(plates):
        a0, a1 = 2 * math.pi * i / plates, 2 * math.pi * (i + 1) / plates
        mid = (a0 + a1) / 2
        if gap is not None and abs(math.remainder(mid - gap, 2 * math.pi)) < math.pi / plates + 1e-3:
            continue
        pts = [(x + math.sin(a) * r, yy, z + math.cos(a) * r) for a in (a0, a1) for r in (radius, radius + 0.35) for yy in (floor, floor + wall)]
        add(hull(f"{name}_plate{i}", pts, m["grey"] if i % 3 else m["rust"], 0.05))
    add(torus(f"{name}_rim", (x, floor + wall, z), radius + 0.18, 0.3, m["steel"], axis="y", segments=20))


def stool(add, name, at, top, m, radius=1.8):
    """A gunner's stool: its cushion's middle at the game point at (x, floor, z), its top at top."""
    x, floor, z = at
    add(cylinder(f"{name}_leg", (x, (floor + top) / 2, z), 0.4, top - floor - 0.4, m["dark"], axis="y", segments=10, bevel=0.05))
    add(cylinder(f"{name}_seat", (x, top - 0.3, z), radius, 0.6, m["leather"], axis="y", segments=14, bevel=0.2))


class Lofted:
    """A hull lofted from round-bilged sections (a barge's, a ship's): section(z) gives its outside's right half at each station z as game
    (x, y) points from the keel's middle (x 0) round the bilge to the top of the side; the left half is its mirror. An outside surface only,
    open at the top (a deck covers it) and closed at both ends by a flat plate (a barge's square or raked ends)."""

    def __init__(self, zs, section):
        self.zs, self.section = sorted(zs), section

    def ring(self, z):
        """The section at z from the left top round the keel to the right top."""
        half = self.section(z)
        return [(-x, y) for x, y in reversed(half[1:])] + list(half)

    def side(self, z, y):
        """The outside's half width at z and height y (the bottom's outer edge under the keel's height, the top's over the side's)."""
        half = self.section(z)
        if y <= half[0][1]:
            return max(x for x, yy in half if yy <= half[0][1] + 1e-6)
        for (x0, y0), (x1, y1) in zip(half, half[1:]):
            if y0 < y1 and y0 <= y <= y1:
                return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
        return half[-1][0]

    def shell(self, name, mat):
        bm = bmesh.new()
        rings = [[bm.verts.new(B((x, y, z))) for x, y in self.ring(z)] for z in self.zs]
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for k in range(n - 1):
                bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            bm.faces.new(ring[::-1] if flip else ring)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        return mesh_object(name, bm, mat)

    def area(self, z, water):
        """The section's area under the water's height (game units squared)."""
        ring = self.ring(z)
        poly = ring + [ring[0]]
        clipped = []
        for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
            if y0 <= water:
                clipped.append((x0, y0))
            if (y0 - water) * (y1 - water) < 0:
                t = (water - y0) / (y1 - y0)
                clipped.append((x0 + (x1 - x0) * t, water))
        return abs(sum(xa * yb - xb * ya for (xa, ya), (xb, yb) in zip(clipped, clipped[1:] + clipped[:1]))) / 2

    def displacement(self, water, step=1.0):
        """The volume under the water's height (cubic metres), the sections' areas summed along the hull every step units."""
        z0, z1 = self.zs[0], self.zs[-1]
        count = max(2, math.ceil((z1 - z0) / step))
        areas = [self.area(z0 + (z1 - z0) * i / count, water) for i in range(count + 1)]
        units = sum((a + b) / 2 for a, b in zip(areas, areas[1:])) * (z1 - z0) / count
        return units / 1000.0


def tunnel_port(add, name, surface, side, y, z, radius, m, bars=3):
    """A side thruster's tunnel mouth in the plating on side (1 port +x, -1 starboard), its tunnel across the hull round (y, z) and of
    radius: a dark hole with a steel lip round it and a grille of bars across it, each laid on the plating as the tunnel meets it (a circle
    across the hull projected onto a curved or sloping side is the stretched opening a real tunnel makes there). surface(z, y) is the
    outside's half width; the hole lies just proud of it, the lip's foot let into it."""
    from mathutils import Vector
    e = max(0.5, 0.15 * radius)

    def at(r, a, off):
        yy, zz = y + r * math.sin(a), z + r * math.cos(a)
        x = surface(zz, yy)
        n = Vector((1.0, -(surface(zz, yy + e) - surface(zz, yy - e)) / (2 * e), -(surface(zz + e, yy) - surface(zz - e, yy)) / (2 * e)))
        p = Vector((x, yy, zz)) + n.normalized() * off
        return (side * p.x, p.y, p.z)

    # Fine enough, and proud enough, that no face between the points sags into the plating where it turns (a bilge, a chine).
    segments, rings, sunk, proud = 32, max(3, math.ceil(radius)), -0.6, 0.3
    lip_w, lip_h = max(0.8, 0.12 * radius), 0.35 + 0.04 * radius
    angles = [2 * math.pi * i / segments for i in range(segments)]

    # The hole: its face rings from its middle out just proud of the plating, closed by a flat back inside it.
    bm = bmesh.new()
    middle = bm.verts.new(B(at(0.0, 0.0, proud)))
    ring_verts = [[bm.verts.new(B(at(radius * k / rings, a, proud))) for a in angles] for k in range(1, rings + 1)]
    back = [bm.verts.new(B(at(radius, a, sunk))) for a in angles]
    front = ring_verts[-1]
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new((middle, ring_verts[0][i], ring_verts[0][j]))
        for a, b in zip(ring_verts, ring_verts[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bm.faces.new(back)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    add(mesh_object(name, bm, m["hole"]))

    # The lip: a ring round the hole, its inside the tunnel's dark bore, its top flat, its outside sloping down into the plating.
    bm = bmesh.new()
    profile = ((radius, sunk), (radius, lip_h), (radius + lip_w, lip_h), (radius + lip_w + 0.6, sunk))
    loops = [[bm.verts.new(B(at(r, a, off))) for r, off in profile] for a in angles]
    for i in range(segments):
        a, b = loops[i], loops[(i + 1) % segments]
        for k in range(len(profile)):
            q = (k + 1) % len(profile)
            bm.faces.new((a[k], a[q], b[q], b[k])).material_index = 1 if k == 0 else 0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lip = mesh_object(f"{name}_lip", bm, m["steel"])
    lip.data.materials.append(m["hole"])
    add(lip)

    # The grille: bars across the hole, upright, their ends in the lip.
    reach = radius + 0.3
    for i in range(bars):
        dz = radius * (2 * (i + 1) / (bars + 1) - 1)
        h = math.sqrt(max(0.0, reach * reach - dz * dz))
        pts = []
        steps = max(6, math.ceil(2 * h / 0.75))
        for k in range(steps + 1):
            yy = -h + 2 * h * k / steps
            r, a = math.hypot(dz, yy), math.atan2(yy, dz)
            pts.append(at(r, a, (proud + lip_h) / 2))
        add(tube(f"{name}_bar{i}", pts, max(0.2, 0.035 * radius), m["dark"], sides=6))


def sweep(name, path, profile, mat, uv=None):
    """A profile swept along a path: path is a list of (x, y, z, nx, nz), a point on the run and the outward way across it in plan; profile
    a closed list of (d, h), d inward from the point and h up from it, wound counter-clockwise seen along the run. The ends are capped. uv(s,
    d, h) gives the tiling UVs of a profile point s units along the run (own_uvs' rule; None: the game's projection)."""
    bm = bmesh.new()
    rings, along, s = [], [], 0.0
    for i, (x, y, z, nx, nz) in enumerate(path):
        if i:
            px, py, pz = path[i - 1][:3]
            s += math.dist((x, y, z), (px, py, pz))
        rings.append([bm.verts.new(B((x - nx * d, y + h, z - nz * d))) for d, h in profile])
        along.append(s)
    n = len(profile)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_object(name, bm, mat)
    if uv is not None:
        corners = [uv(s, d, h) for s in along for d, h in profile]
        attr = ob.data.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
        caps = {len(ob.data.polygons) - 2, len(ob.data.polygons) - 1}
        for poly in ob.data.polygons:
            for loop in poly.loop_indices:
                u, v = corners[ob.data.loops[loop].vertex_index]
                attr.data[loop].vector = (0.0, 0.0, 0.0) if poly.index in caps else (u, v, 1.0)
    return ob


def own_uvs(ob, rule):
    """Gives ob (its modifiers applied first) tiling UVs of its own: rule(p, n) with a corner's game point and its face's game normal
    returns its (u, v), or None for the game's projection (blendkit.project). The tiled export reads them (blendkit.export_tiled)."""
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    me = ob.data
    attr = me.attributes.get("uv_own") or me.attributes.new("uv_own", "FLOAT_VECTOR", "CORNER")
    for poly in me.polygons:
        n = poly.normal
        normal = (-n.x, n.z, n.y)
        for loop in poly.loop_indices:
            co = me.vertices[me.loops[loop].vertex_index].co
            got = rule((-co.x, co.z, co.y), normal)
            attr.data[loop].vector = (0.0, 0.0, 0.0) if got is None else (got[0], got[1], 1.0)
    return ob


def show_tiling(objects):
    """For the preview only: the objects' materials drawn with the UVs the game gets (blendkit.export_tiled's: the projection or a part's own,
    with its face's shift), not Blender's box projection."""
    from blendkit import project
    for ob in objects:
        me = ob.data
        layer = me.uv_layers.new(name="tiled")
        own, shifts = me.attributes.get("uv_own"), me.attributes.get("uv_shift")
        for poly in me.polygons:
            mat = ob.material_slots[poly.material_index].material
            n = poly.normal
            face = (-n.x, n.z, n.y)
            for loop in poly.loop_indices:
                co = me.vertices[me.loops[loop].vertex_index].co
                u, v = project((-co.x, co.z, co.y), face, mat["tile"])
                if own is not None and own.data[loop].vector[2] > 0.5:
                    u, v = own.data[loop].vector[:2]
                if shifts is not None:
                    u, v = u + shifts.data[poly.index].vector[0], v + shifts.data[poly.index].vector[1]
                # The game's v runs down the image, Blender's up it.
                layer.data[loop].uv = (u, -v)
        me.uv_layers.active = layer
    seen = set()
    for ob in objects:
        for slot in ob.material_slots:
            mat = slot.material
            if mat is None or mat.name in seen or not mat.use_nodes:
                continue
            seen.add(mat.name)
            nodes, links = mat.node_tree.nodes, mat.node_tree.links
            image = next((n for n in nodes if n.type == "TEX_IMAGE" and n.name != "bake_target"), None)
            if image is None:
                continue
            uvmap = nodes.new("ShaderNodeUVMap")
            uvmap.uv_map = "tiled"
            links.new(uvmap.outputs["UV"], image.inputs["Vector"])
            image.projection = "FLAT"


# --- moving parts: a rudder, an outboard motor and the fitted screws, which MadBeepMod draws turning ------------------------------------------

def taken(parts, *names):
    """Takes the parts whose names start with one of names out of the list parts (in place) and returns them: what a script models with
    its body but writes as a moving part of its own."""
    out = [p for p in parts if p.name.startswith(names)]
    parts[:] = [p for p in parts if p not in out]
    return out


def export_part(ob, prefix, path, pivot, grime=None):
    """Writes ob (joined, in the vehicle's space) as a moving part's mesh with its origin on the game point pivot, where MadBeepMod puts it
    and turns it about; grime(p) is read at the vehicle's points, as the body's is. Returns the materials used."""
    from mathutils import Matrix

    from blendkit import export_tiled
    shift = B(pivot)
    ob.data.transform(Matrix.Translation(-shift))
    try:
        dirt = None if grime is None else (lambda p: grime((p[0] + pivot[0], p[1] + pivot[1], p[2] + pivot[2])))
        return export_tiled(ob, prefix, path, dirt)
    finally:
        ob.data.transform(Matrix.Translation(shift))


def fitted_screw(pid, hub, radius, rake=0.0):
    """For the previews and the picture: the screw item pid (build_propellers.item: "stock", "large-tug", ...) as MadBeepMod draws it
    fitted (MadBeepMod.Screwed): turned nose astern (dipping rake radians), its hub's middle on the game point hub, its blades radius long
    (the boat's screw times the item's own size)."""
    from mathutils import Matrix

    import build_propellers as bp
    from blendkit import tint_for_render
    m = bp.materials()
    for mat in m.values():
        tint_for_render(mat)
    ob, height = bp.item(pid, m)
    scale = radius / bp.SIZES["large-" if pid.startswith("large-") else ""][0]
    # The item's shaft is Blender's z, its nose up: turned about x it points astern (the game's -z is Blender's -y).
    # The game's turn about x is Blender's about -x: a nose dipped by rake is a turn of rake about Blender's x.
    ob.matrix_world = (Matrix.Translation(B(hub)) @ Matrix.Rotation(rake, 4, "X") @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(scale, 4)
                       @ Matrix.Translation((0, 0, -height)))
    return ob


def posed(moving, angle=0.0, spin=0.0):
    """For the previews: each of moving (ob, its rest matrix, the rudder's pivot or None, the screw's hub or None) put as MadBeepMod draws it
    at a rudder angle (radians about the game's up through the pivot: positive takes a trailing edge toward -x) with its screw turned by spin
    (radians about its shaft)."""
    from mathutils import Matrix
    for ob, rest, pivot, hub in moving:
        world = rest
        if hub is not None:
            world = Matrix.Translation(B(hub)) @ Matrix.Rotation(spin, 4, "Y") @ Matrix.Translation(-B(hub)) @ world
        if pivot is not None:
            world = Matrix.Translation(B(pivot)) @ Matrix.Rotation(angle, 4, "Z") @ Matrix.Translation(-B(pivot)) @ world
        ob.matrix_world = world


def render_helm(cam, path, moving, eye, target, hard=35.0):
    """For the previews: path with -helm-port, -helm-ahead and -helm-starboard, the rudder hard over each way (its trailing edge toward +x
    and -x) and amidships with the screws turned a little, seen from eye toward target with the water hidden (it hides what turns)."""
    water = bpy.data.objects.get("Plane")
    if water is not None:
        water.hide_render = True
    for suffix, angle, spin in (("-helm-port", -hard, 0.0), ("-helm-ahead", 0.0, 25.0), ("-helm-starboard", hard, 0.0)):
        posed(moving, math.radians(angle), math.radians(spin))
        render(cam, path, [(suffix, eye)], target=target)
    posed(moving)
    if water is not None:
        water.hide_render = False
