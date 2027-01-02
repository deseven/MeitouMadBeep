"""The Bones' fork: the skull with its lamp and horns, the forelegs, the bars."""
import math
import random

import bpy
from mathutils import Vector

from common.blendkit import cylinder, hull, vary
from common.formkit import V, apply, bar, bolts, cut, prism, revolve
from vehicles.bones.form import AXLE_Y, DOWN, FRONT_AXLE, FRONT_BUMP, GRIP, GUARD_R, OUT, POLL, RNG, face, fork_z, leg_x
from vehicles.bones.frame import band, on_arc, over_wheel, shoulder_blade, vertebra
from vehicles.bones.frames import blob, drop, fuse, hoop, limb, put, wrap


def skull(m, add):
    """The beast's skull over the fork, its face down as it charged: a broad brow, sockets with thick rims, cheekbones, a long nose, its upper
    teeth; the lamp set in a hole sawn into its forehead. The bone split from the hole down the nose and is laced shut with raw hide."""
    b = m["bone"]
    stations = [(-0.25, 0.85, -1.25, -0.35), (0.15, 1.32, -1.8, -0.03), (0.75, 1.42, -2.05, 0.05), (1.5, 1.3, -2.05, 0.05), (2.2, 1.06, -1.9, 0.0),
                (3.0, 0.84, -1.65, -0.06), (3.8, 0.7, -1.35, -0.1), (4.4, 0.7, -1.05, -0.12), (4.85, 0.6, -0.85, -0.2), (5.1, 0.34, -0.7, -0.34)]
    main = limb("main", [(*face(0, s, (h0 + h1) / 2), w, (h1 - h0) / 2) for s, w, h0, h1 in stations], b, 16, 3, up=tuple(OUT), round_=0.15)
    parts = [main, limb("brow", [(*face(x, 0.12 + 0.1 * abs(x), -0.32), r) for x, r in ((-1.55, 0.42), (-0.8, 0.42), (0, 0.5), (0.8, 0.42), (1.55, 0.42))], b, 8, 3)]
    for s in (-1, 1):
        out = Vector((s * 0.9, 0, 0)) + OUT * 0.42 + DOWN * 0.12
        parts += [hoop("socket", face(s * 1.36, 1.85, -0.62), out, 0.62, 0.21, b, 16, 6, 0.92),
                  limb("cheek", [(*face(s * 1.42, 2.45, -1.1), 0.24), (*face(s * 1.66, 1.6, -1.5), 0.2), (*face(s * 1.56, 0.7, -1.55), 0.24), (*face(s * 1.2, 0.1, -1.2), 0.3)], b, 8, 3),
                  limb("crest", [(*face(s * 1.2, 2.5, -0.95), 0.26), (*face(s * 0.95, 3.2, -0.95), 0.2), (*face(s * 0.72, 4.0, -0.75), 0.16)], b, 8, 3),
                  limb("nose", [(*face(s * 0.26, 2.5, -0.02), 0.26, 0.16), (*face(s * 0.24, 3.4, -0.04), 0.24, 0.16), (*face(s * 0.16, 4.15, 0.0), 0.12, 0.1)], b, 8, 3, up=tuple(OUT)),
                  limb("core", [(*face(s * 1.2, 0.3, -0.4), 0.55), (*face(s * 1.95, 0.25, -0.52), 0.4)], b, 10, 2)]
        for i in range(4):
            parts.append(blob("tooth", face(s * (0.86 - 0.07 * i), 2.35 + 0.42 * i, -1.78 + 0.13 * i), (0.2, 0.2, 0.42), b, ((1, 0, 0), DOWN, OUT), 1))
    ob = fuse("skull", parts, b, 0.1, 1050, 2, 0.08, 0.6, 3.0)
    # The sockets, the nose, the lamp's hole and the split.
    cutters = []
    for s in (-1, 1):
        out = (Vector((s * 0.9, 0, 0)) + OUT * 0.42 + DOWN * 0.12).normalized()
        cutters.append(limb("eye", [(*(V(face(s * 1.36, 1.85, -0.62)) + out * d), r) for d, r in ((-0.85, 0.3), (-0.55, 0.52), (0.0, 0.5), (0.6, 0.62))], b, 14, 2, round_=0.0))
    cutters.append(limb("nostril", [(*face(0, 3.95, 0.0), 0.16, 0.5), (*face(0, 4.4, -0.05), 0.42, 0.5), (*face(0, 4.8, -0.15), 0.3, 0.45)], b, 10, 3, up=tuple(OUT)))
    axis = lamp_axis()
    cutters.append(prism("lamp_hole", V(LAMP) + axis * 0.55, axis, [(0.95 * math.cos(a), 0.95 * math.sin(a)) for a in (math.tau * k / 16 for k in range(16))], 1.25))
    split = [(0.34, 2.0), (0.5, 2.35), (0.36, 2.62), (0.52, 2.95), (0.42, 3.25), (0.5, 3.5)]
    cutters.append(limb("split", [(*face(x, s, 0.0), 0.075 - 0.01 * i, 0.55) for i, (x, s) in enumerate(split)], b, 4, 1, up=tuple(OUT), round_=0.0))
    cut(ob, *cutters, inside=m["hole"], solver="MANIFOLD")
    add(ob)
    bpy.context.view_layer.update()
    for i, (x, s, w, turn) in enumerate(((0.42, 2.46, 0.27, 0.06), (0.44, 2.78, 0.25, -0.05), (0.47, 3.12, 0.22, 0.1))):
        a, c = (V(drop(ob, face(x + e * w, s + e * turn, 1.5), -OUT)) for e in (-1, 1))
        way = [(a, -0.14), (a, 0.02), (a.lerp(c, 0.25), 0.1), (a.lerp(c, 0.75), 0.1), (c, 0.02), (c, -0.14)]
        add(limb(f"lacing{i}", [(*(p + OUT * h), 0.045, 0.085) for p, h in way], m["raw"], 5, 1, up=tuple(DOWN), round_=0.0))


def lamp_axis():
    """The way the lamp's glass faces: out of the forehead, a little up."""
    return Vector((0, 0.34, 0.94)).normalized()


# The middle of the lamp's glass.
LAMP = tuple(POLL + DOWN * 1.28 + OUT * -0.28)


def lamp(m, add):
    axis = lamp_axis()
    c = V(LAMP)
    add(revolve("lamp_can", tuple(c - axis * 0.5), tuple(axis), [(-0.55, 0.45), (0.0, 0.7), (0.62, 0.72), (0.66, 0.9), (0.84, 0.9), (0.86, 0.68), (0.5, 0.66)], m["iron"], 18, caps=False))
    add(revolve("lamp_glass", tuple(c - axis * 0.08), tuple(axis), [(0.0, 0.69), (0.1, 0.5), (0.14, 0.02)], m["glass"], 18, caps=False))
    u = Vector((1, 0, 0))
    v = axis.cross(u)
    for i, (x, h) in enumerate(((-0.27, 0.78), (0.24, 0.8))):       # two bars before the glass, not quite straight
        add(bar(f"lamp_guard{i}", tuple(c + axis * 0.33 + u * x - v * h), tuple(c + axis * 0.33 + u * (x * 0.8 + 0.05) + v * h), 0.13, 0.12, m["iron"], up=tuple(axis), edge=0.0))


# The left horn: out of the brow, back over the bars and up, its tip turning ahead again.
HORN = [(1.5, 5.72, 6.62, 0.60), (2.35, 5.72, 6.35, 0.58), (3.1, 5.92, 5.75, 0.52), (3.6, 6.5, 5.25, 0.44), (3.72, 7.25, 5.12, 0.33), (3.6, 7.95, 5.4, 0.21), (3.45, 8.32, 5.72, 0.13), (3.42, 8.4, 5.8, 0.05)]


def horns(m, add):
    """A whole horn on the left, its tip worn blunt; the right one is broken off half way, an iron band keeps it from splitting on."""
    add(limb("horn_l", HORN, m["horn"], 10, 3, rough=0.06, size=0.5, round_=0.0))
    right = [(-x, y, z, r) for x, y, z, r in HORN[:4]] + [(-3.74, 7.3, 5.12, 0.37)]
    ob = limb("horn_r", right, m["horn"], 10, 3, rough=0.06, size=0.5, seed=4.0, round_=0.0)
    end, way = V(right[-1][:3]), (V(right[-1][:3]) - V(right[-2][:3])).normalized()
    up = (Vector((0, 0, -1)) + way * way.z).normalized()
    side = way.cross(up)
    # It broke in three faces: a slanting one, a bite out of it, a splinter left standing on the outside.
    square = [(-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8)]
    cuts = []
    for back, u, w in ((0.42, 0.55, 0.35), (0.3, -0.75, 0.2), (0.12, 0.1, -1.1)):
        normal = (way + up * u + side * w).normalized()
        cuts.append(prism("break", end - way * back + normal * 0.9, normal, square, 0.9, m["bone"]))
    add(cut(ob, *cuts, inside=m["bone"], solver="MANIFOLD"))
    add(hoop("horn_band", tuple(V(right[3][:3]) - way * 0.05), tuple(way), 0.46, 0.12, m["iron"], 11, 4))


def on_leg(s, y, dx=0.0, dz=0.0):
    """The middle of a foreleg at a height."""
    return (s * (leg_x(y) + dx), y, fork_z(y) + dz)


def forelegs(m, add):
    """The fork's two forelegs to below their middle joints: the upper bones in iron at the yokes, and round each joint a sleeve of raw hide, shrunk on
    hard, an iron band in its mouth."""
    b = m["old"]
    down = V(on_leg(0, -1)) - V(on_leg(0, 0))
    for s in (-1, 1):
        ob = limb(f"fore{s}", [(*on_leg(s, y), r) for y, r in ((4.42, 0.42), (3.7, 0.38), (2.8, 0.32), (1.9, 0.35), (1.2, 0.42))], b, 7, 2, rough=0.07, size=0.7, seed=s)
        vary(ob, RNG, (0.9, 1.0))
        add(ob)
        sleeve = ((1.42, 0.42, 0.43), (1.05, 0.46, 0.52), (0.3, 0.43, 0.52), (-0.6, 0.45, 0.55))
        add(limb(f"sleeve{s}", [(*on_leg(s, y), rx, rz) for y, rx, rz in sleeve], m["raw"], 10, 2, up=(0, 0, 1), rough=0.07, size=0.4, seed=3.0 + s, round_=0.0))
        add(band(f"sleeve_mouth{s}", m, on_leg(s, -0.6), down, 0.45, 0.55))
        add(wrap(f"sleeve_tie{s}", on_leg(s, 1.26), (0, 1, -0.27), 0.43, m["raw"], 2, 0.22, 8, squash=1.12, rng=RNG, up=(0, 0.27, 1)))
    for name, y, h in (("yoke_low", 1.5, 0.42), ("yoke_top", 3.86, 0.36)):
        zc, wide = fork_z(y + h / 2), leg_x(y + h / 2)
        pts = [(sx * x, yy, zc + dz) for sx in (-1, 1) for yy in (y, y + h) for x, dz in ((wide + 0.48, 0.3), (wide + 0.48, -0.35), (wide + 0.12, 0.58), (wide, -0.62), (0.6, -0.86), (0.3, 0.6))]
        add(hull(name, pts, m["iron"], 0.0))
    # The brackets the skull sits on.
    for s in (-1, 1):
        add(limb(f"bracket_top{s}", [(s * 0.75, 4.05, 5.8, 0.2, 0.12), (s * 0.8, 4.35, 6.4, 0.2, 0.12), (*face(s * 0.75, 1.2, -1.75), 0.2, 0.12)], m["iron"], 6, 2, round_=0.0))
        add(limb(f"bracket_low{s}", [(s * 0.7, 1.75, 6.5, 0.2, 0.13), (s * 0.68, 2.25, 7.0, 0.18, 0.13), (*face(s * 0.6, 2.5, -1.6), 0.2, 0.13)], m["iron"], 6, 2, round_=0.0))


def build_legs(m):
    """What goes down with the front wheel, turning with the fork: the forelegs' shanks, long enough to stay in their sleeves on the longest forks, the
    iron shoes on them and the axle."""
    parts, rng = [], random.Random(5)
    add = parts.append
    b = m["old"]
    for s in (-1, 1):
        # Straight as far as it slides.
        shank = [limb("shaft", [(s * min(1.93, leg_x(y)), y, fork_z(y), rx, rz) for y, rx, rz in ((1.05, 0.27, 0.3), (0.4, 0.3, 0.34), (-0.6, 0.31, 0.34), (-1.5, 0.33, 0.36), (-2.3, 0.46, 0.46))], b, 10, 4, up=(0, 0, 1)),
                 blob("knuckle_a", on_leg(s, -2.4, -0.2), (0.27, 0.46, 0.46), b), blob("knuckle_b", on_leg(s, -2.4, 0.24), (0.27, 0.46, 0.46), b)]
        ob = fuse(f"shank{s}", shank, b, 0.1, 205, 3, 0.06, 0.7, 1.0 + s)
        vary(ob, rng, (0.9, 1.0))
        add(ob)
        add(limb(f"shoe{s}", [(*on_leg(s, -2.42), 0.58, 0.57), (*on_leg(s, -2.7), 0.56, 0.56), (*on_leg(s, -3.1), 0.44, 0.51), (*on_leg(s, -3.42), 0.36, 0.42), (*on_leg(s, -3.52), 0.23, 0.28)], m["iron"], 8, 1, up=(0, 0, 1), round_=0.0))
        add(cylinder(f"nut{s}", (s * 1.95, AXLE_Y, FRONT_AXLE[2]), 0.32, 0.3, m["worn"], axis="x", segments=6, bevel=0.0))
    add(cylinder("axle", FRONT_AXLE, 0.2, 4.1, m["iron"], axis="x", segments=8, bevel=0.0))
    return parts


def bars(m, add):
    """The first vertebra after the skull stands on the steering's stem, its broad wings hold the bars: two thigh bones lashed to them, wound
    in hide from there to the knuckles, an iron lever before each grip."""
    b = m["bone"]
    x, y, z = GRIP
    atlas = vertebra("atlas", b, 0.55, 0.95, 280, 12)
    along = Vector((0, 0.72, 0.69)).normalized()
    ob = put(atlas, (0, 4.72, 4.92), (1, 0, 0), Vector((1, 0, 0)).cross(along) * -1, along, 1.22)
    apply(ob)
    bpy.data.objects.remove(atlas)
    add(ob)
    add(limb("stem", [(0, 3.9, 5.05, 0.36), (0, 4.5, 4.98, 0.3), (0, 5.3, 5.45, 0.26), (*face(0, 0.4, -1.1), 0.26)], m["iron"], 8, 2, round_=0.0))
    for s in (-1, 1):
        add(limb(f"bar{s}", [(s * 0.55, y + 0.62, 4.86, 0.36), (s * 1.1, y + 0.45, 4.4, 0.31), (s * 1.75, y + 0.12, 3.5, 0.27), (s * x, y, z, 0.27), (s * 3.15, y + 0.02, z - 0.75, 0.3)], m["tar"], 7, 2, round_=0.2))
        parts = [limb("shaft", [(s * 3.0, y + 0.02, z - 0.6, 0.27), (s * 3.42, y + 0.03, z - 1.02, 0.36)], b, 9, 2),
                 blob("knuckle_a", (s * 3.68, y + 0.06, z - 1.0), (0.3, 0.34, 0.32), b), blob("knuckle_b", (s * 3.36, y + 0.06, z - 1.32), (0.3, 0.34, 0.32), b)]
        add(fuse(f"bar_end{s}", parts, b, 0.08, 110, 2, 0.05, 0.6, s))
        way = (s * 0.7, 0, -0.71)
        add(wrap(f"grip{s}", (s * (x + 0.06), y, z - 0.06), way, 0.27, m["raw"], 2, 0.3, 7, rng=RNG))
        add(wrap(f"bar_tie{s}", (s * 0.98, y + 0.52, 4.5), (s * 0.55, -0.15, -0.8), 0.38, m["raw"], 2, 0.3, 8, squash=1.2, rng=RNG))
        add(limb(f"lever{s}", [(s * 3.4, y - 0.3, z - 0.85, 0.1, 0.07), (s * 3.12, y - 0.42, z - 0.25, 0.1, 0.07), (s * 2.3, y - 0.38, z + 0.65, 0.1, 0.07), (s * 1.7, y - 0.12, z + 1.2, 0.1, 0.08)], m["iron"], 5, 2, round_=0.0))


def front_guard(m, add):
    """A shoulder blade over the front wheel, its neck ahead, its broad edge under the skull, on an iron tongue from the lower yoke."""
    add(shoulder_blade("front_blade", m["old"], over_wheel(FRONT_BUMP, GUARD_R, 38, 94), 1.28, 340, 2.0, ridge=0.45))
    add(limb("guard_tongue", [(0, 1.6, 6.2, 0.42, 0.12), (0, 1.88, 7.0, 0.42, 0.12), (*on_arc(FRONT_BUMP, 0, 4.38, 80), 0.42, 0.11), (*on_arc(FRONT_BUMP, 0, 4.32, 72), 0.34, 0.09)], m["iron"], 6, 2, round_=0.0))
    add(bolts("guard_bolts", [(on_arc(FRONT_BUMP, x, 4.45, a), on_arc((0, 0, 0), 0, 1, a)) for x, a in ((-0.2, 80), (0.2, 77))], m["worn"], 0.14, 0.1))


def build_fork(m):
    parts = []
    add = parts.append
    skull(m, add)
    lamp(m, add)
    horns(m, add)
    forelegs(m, add)
    bars(m, add)
    front_guard(m, add)
    return parts
