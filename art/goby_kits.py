"""What goes into the Goby's bay ahead of its console, made by its builders out of the same plate, pipe and leather: the gun's mount and the cargo. (The second
bench is build_goby.py's settle, as the stock one.) Everything is in the game's vehicle space, as in goby_boat.py, and stands on its floor.
"""
import math
import os
import random
import sys

from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bargekit as bk  # noqa: E402
import formkit as fk  # noqa: E402
import goby_boat as gb  # noqa: E402
from bargekit import Frame, Mould, rrect  # noqa: E402
from goby_boat import FLOOR, SEAT_TOP  # noqa: E402
from goby_plate import STRIPS, Iron, foot, half, shell  # noqa: E402

# The gun's foot (MadBeepMod's mount), and the middle of the gunner's cushion along z, 1.5 ahead of the seat's point: the seat as far forward as their feet
# have room before the foredeck; the gun so far behind it that what the harpoon guns and the crossbows stand on stays off the gunner's back, and yet the
# longest barrel stops short of the helmsman's face, and so high that a barrel tilted right down passes over the gunner's head.
GUN, GUNNER_Z = (0.0, 9.2, 2.6), 7.9


def turret(m):
    """The gun's mount: a pyramid of plate in two courses, bolted through both of the floor's irons, a locker for the rounds in it; a column out of its cap, thin
    to its head for the legs that some guns bring; and the gunner's seat, bent from one plate, on two knees out of the pyramid's face."""
    rng, parts, x = random.Random(7), [], Iron("mount")
    bk.reseed(7)
    skin, iron, pipe = m["skin"], m["rim"], m["pipe"]
    gx, head, gz = GUN
    wide = lambda y: 1.8 - (y - 0.3) * 0.19  # noqa: E731
    at = lambda y, out=0.0: [Vector((gx + u, y, gz + v)) for u, v in rrect(2 * (wide(y) + out), 2 * (wide(y) + out), 0.45 + out, 3)]  # noqa: E731
    slope = lambda way: Vector((way[0], 0.19, way[1])).normalized()  # noqa: E731
    ways = ((1, 0), (0, 1), (-1, 0), (0, -1))
    # Its foot plate and what bolts it down.
    x.box(Frame((gx, FLOOR + 0.07, gz), "+y", "+z"), 5.7, 4.7, 0.23, iron, 0.05)
    for s in (-1, 1):
        for v in (-1.95, -0.65, 0.65, 1.95):
            x.bolt((gx + s * 2.5, FLOOR + 0.3, gz + v), (0, 1, 0), m["bare"], 0.17, 0.14)
    # The two courses, the upper one lapped over the lower.
    for y0, y1, out, strip, tones in ((0.32, 2.5, 0.0, STRIPS[2], [0.85, 1.0, 1.0]), (2.28, 4.5, 0.12, STRIPS[0], [0.95, 1.0, 1.0])):
        rows = [at(y, out) for y in (y0, (y0 + y1) / 2, y1)]
        inner = [at(y, out - 0.16) for y in (y0, (y0 + y1) / 2, y1)]
        n = len(rows[0])
        face, back = ([[r[i % n] for r in grid] for i in range(n + 1)] for grid in (rows, inner))
        shell(x, face, back, skin, strip, tones, ends=False)
    x.loft([at(0.28, 0.3), at(0.46, 0.3), at(0.5, 0.06), at(0.85, -0.03)], iron, (False, False), tones=[0.9, 1.15, 1.1, 0.9])
    for a, b in ways:
        n, side = Vector((a, 0, b)), Vector((b, 0, -a))
        for q in range(-1, 2):
            x.bolt(Vector((gx, 0.47, gz)) + n * (wide(0.46) + 0.18) + side * q * 1.15, (0, 1, 0), iron, 0.12, 0.1, 1.4)
        for y, k, reach in ((2.42, 4, 1.0), (4.18, 3, 0.62)):
            for q in range(k):
                x.rivet(Vector((gx, y, gz)) + n * (wide(y) + 0.12) + side * reach * (2 * q / (k - 1) - 1), slope((a, b)), skin, 0.13, 1.3)
    # The locker's door, to the crew's side.
    f = Frame((gx, 1.42, gz - wide(1.42)), slope((0, -1)))
    x.rect(f, 2.05, 1.36, [(-0.02, 0.0), (0.12, 0.0), (0.16, -0.05)], iron, 0.24, 2, tones=[0.8, 1.1, 1.2])
    for v in (-0.4, 0.4):
        x.turned(f.p(-1.08, v - 0.2, 0.09), f.up, [(0, 0.1), (0.4, 0.1)], iron, 7)
    x.pipe([f.p(0.72, -0.25, 0.12), f.p(0.72, -0.25, 0.36), f.p(0.72, 0.25, 0.36), f.p(0.72, 0.25, 0.12)], 0.065, m["bare"], 5, 0.1)
    # The cap, the column and its head.
    x.loft([at(4.36, 0.13), at(4.38, 0.24), at(4.58, 0.24), at(4.64, 0.16)], iron, (False, True), tones=[0.8, 1.05, 1.25, 1.2], caps_tone=(1.0, 1.1))
    foot(x, (gx, 4.64, gz), (0, 1, 0), 0.76, pipe, 0)
    x.turned((gx, 0, gz), "+y", [(4.7, 0.76), (6.4, 0.76), (head - 0.3, 0.76)], pipe, 14, (False, False), tones=[0.95, 1.0, 1.05])
    for a, b in ways:
        n, side = Vector((a, 0, b)), Vector((b, 0, -a)) * 0.08
        x.loft([[Vector((gx, 0, gz)) + n * r + Vector((0, y, 0)) + side * s for r, y in ((0.7, head - 1.25), (1.46, head - 0.46), (1.46, head - 0.28), (0.7, head - 0.28))] for s in (-1, 1)], pipe, tones=[1.1, 1.1])
    x.turned((gx, head, gz), "+y", [(-0.34, 0.7), (-0.34, 1.6), (-0.30, 1.66), (-0.08, 1.66), (-0.01, 1.58), (-0.01, 0.62), (-0.24, 0.56)], iron, 18, (False, True), tones=[0.8, 1.0, 1.1, 1.2, 1.3, 1.1, 0.6],
             caps_tone=(1.0, 0.45))
    for q in range(6):
        a = math.tau * (q + 0.5) / 6
        x.bolt((gx + 1.12 * math.cos(a), head - 0.01, gz + 1.12 * math.sin(a)), (0, 1, 0), m["bare"], 0.15, 0.1)
    # The seat: the pan with its front edge rolled down and its rear one turned up, and a low back riveted on behind that, rolled over at its top: it ends
    # under the plates that a harpoon's own foot spreads there.
    y, z = SEAT_TOP - 0.42, GUNNER_Z

    def bent(line, strip, tones):
        """A plate bent along line, (over the pan, ahead of its middle, half its width) from edge to edge."""
        pts = [(y + a, z + b, w) for a, b, w in line]
        under = []
        for i, (a, b, w) in enumerate(pts):
            (a0, b0, _), (a1, b1, _) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            k = 0.15 / math.hypot(a1 - a0, b1 - b0)
            under.append((a + (b1 - b0) * k, b - (a1 - a0) * k, w))
        face, back = ([[Vector((gx + u * w, a, b)) for a, b, w in grid] for u in (-1, -0.5, 0, 0.5, 1)] for grid in (pts, under))
        shell(x, face, back, skin, strip, tones, None, (STRIPS[2], skin, 0.95))
    bent([(-0.62, 1.72, 1.8), (-0.66, 1.96, 1.8), (-0.36, 2.14, 1.8), (-0.06, 2.02, 1.8), (0.0, 1.76, 1.8), (0.0, -0.1, 1.8), (0.0, -1.6, 1.8), (0.12, -1.9, 1.78), (0.72, -2.14, 1.72)],
         STRIPS[2], [0.8, 0.9, 1.15, 1.2, 1.1, 1.0, 1.0, 1.05, 1.1])
    bent([(0.24, -2.14, 1.76), (0.8, -2.33, 1.72), (1.24, -2.48, 1.68), (1.42, -2.6, 1.66), (1.47, -2.78, 1.66), (1.34, -2.9, 1.66)], STRIPS[1], [1.0, 1.0, 1.0, 1.2, 1.2, 1.0])
    for u in (-1.4, 0.0, 1.4):
        x.rivet((gx + u, y + 0.5, z - 2.05), (0, 0.33, 1), skin, 0.13, 1.3)
        x.rivet((gx + u, y + 0.5, z - 2.39), (0, -0.33, -1), skin, 0.13, 1.3)
    # The knees it stands on, each with a flat iron along its lower edge and a cleat on the pyramid.
    fore = lambda y_: gz + wide(y_) + (0.12 if y_ > 2.28 else 0.0)  # noqa: E731
    low = [(0.95, fore(0.95)), (1.3, fore(0.95) + 0.42), (2.3, fore(0.95) + 1.15), (3.05, z - 0.4), (3.48, z + 1.45)]
    for s in (-1, 1):
        u = gx + s * 1.0
        shape = [*low, (y - 0.14, z + 1.45), (y - 0.14, fore(y - 0.14) - 0.05), (2.28, fore(2.28) - 0.02)]
        x.loft([[(u + d, a, b) for a, b in shape] for d in (-0.1, 0.1)], iron, tones=[1.0, 1.0])
        for (a, b), (c, d) in zip(low, low[1:]):
            x.bar((u, a - 0.05, b), (u, c - 0.05, d), 0.62, 0.13, iron, tones=[1.1, 1.1])
        for ya, yb, b in ((0.95, 2.2, 0), (2.42, y - 0.3, 1)):
            x.bar((u + s * 0.24, ya, fore(ya) + 0.06), (u + s * 0.24, yb, fore(yb) + 0.06), 0.36, 0.13, iron, (0, 0, 1), tones=[1.0, 1.1])
            for k in (0.2, 0.5, 0.8):
                yy = ya + (yb - ya) * k
                x.rivet((u + s * 0.26, yy, fore(yy) + 0.13), slope((0, 1)), iron, 0.12, 1.3)
        for v in (-1.2, 0.0, 1.2):
            x.rivet((u, y, z + v), (0, 1, 0), skin, 0.13, 1.2)
    parts.append(x.done())
    parts.append(gb.quilt("gunner_pad", lambda s, t, h: (gx - 1.68 + 3.36 * s, y + 0.02 + (SEAT_TOP + 0.08 - y) * h, z - 1.5 + 3.25 * t), (3.36, 3.25), 1, 1, m["pad"], rng, seam=0.2))

    def lean(s, t, h):
        a = 0.78 + 0.6 * t
        return (gx + 1.52 * (2 * s - 1), y + a + 0.12 * h, z - 2.12 - (a - 0.24) * 0.336 + 0.42 * h)
    parts.append(gb.quilt("gunner_back", lean, (3.04, 0.64), 1, 1, m["pad"], rng, seam=0.2))
    return parts


# --- the cargo ------------------------------------------------------------------------------------------------------------------------------

def plank(name, a, b, out, wide, thick, mat, rng, shade=(0.85, 1.05)):
    """A board from a to b, the ends of its face's middle line, facing out."""
    a, b, out = Vector(a), Vector(b), Vector(out).normalized()
    side = (b - a).cross(out).normalized() * wide / 2
    return gb.board(name, [[p - side, p + side, p + side - out * thick, p - side - out * thick] for p in (a, b)], mat, rng, 0.06, shade)


def packing_case(name, lo, hi, m, rng):
    """A case of boards, its lid lying over its sides, two battens round it, its upright edges in riveted angle iron, an iron handle on either end."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    parts, x, iron = [], Iron(name), m["rim"]
    rows, t = round((y1 - y0) / 1.2), 0.3
    high = (y1 - y0) / rows
    for i in range(rows):
        y = y0 + high * (i + 0.5)
        for q, (a, b, out) in enumerate((((x0 + t, y, z1), (x1 - t, y, z1), (0, 0, 1)), ((x0 + t, y, z0), (x1 - t, y, z0), (0, 0, -1)), ((x0, y, z0), (x0, y, z1), (-1, 0, 0)), ((x1, y, z0), (x1, y, z1), (1, 0, 0)))):
            parts.append(plank(f"{name}_side{i}{q}", a, b, out, high - 0.05, t, m["floor"], rng, (0.56, 0.72)))
    n, over = round((z1 - z0) / 1.25), 0.08           # the lid, over the sides and the irons
    for i in range(n):
        wide = (z1 - z0 + 2 * over) / n
        z = z0 - over + wide * (i + 0.5)
        parts.append(plank(f"{name}_lid{i}", (x0 - over, y1 + 0.02, z), (x1 + over, y1 + 0.02, z), (0, 1, 0), wide - (0.05 if 0 < i < n - 1 else 0.025), t, m["floor"], rng, (0.5, 0.64)))
    for k, u in enumerate((x0 + (x1 - x0) * 0.24, x0 + (x1 - x0) * 0.76)):      # the battens, over the lid and down the sides
        parts.append(plank(f"{name}_batten{k}", (u, y1 + 0.27, z0 - 0.2), (u, y1 + 0.27, z1 + 0.2), (0, 1, 0), 0.95, 0.27, m["timber"], rng, (0.72, 0.9)))
        for s, z in ((1, z1), (-1, z0)):
            parts.append(plank(f"{name}_upright{k}{s}", (u, y0, z + s * 0.23), (u, y1 + 0.02, z + s * 0.23), (0, 0, s), 0.95, 0.25, m["timber"], rng, (0.72, 0.9)))
    for sx, u in ((-1, x0), (1, x1)):               # the irons
        for sz, v in ((-1, z0), (1, z1)):
            shape = [(0.05, 0.05), (0.05, -0.62), (-0.04, -0.62), (-0.04, -0.04), (-0.62, -0.04), (-0.62, 0.05)]
            x.loft([[(u + sx * a, y, v + sz * b) for a, b in shape] for y in (y0, y1 - 0.3)], iron, tones=[1.0, 1.1])
            for y in (y0 + 0.4, (y0 + y1) / 2, y1 - 0.65):
                x.rivet((u + sx * 0.05, y, v - sz * 0.33), (sx, 0, 0), iron, 0.11, 1.3)
                x.rivet((u - sx * 0.33, y, v + sz * 0.05), (0, 0, sz), iron, 0.11, 1.3)
        c, z = u + sx * 0.02, (z0 + z1) / 2
        y = y0 + (y1 - y0) * 0.62
        x.pipe([(c, y, z - 0.75), (c + sx * 0.34, y, z - 0.75), (c + sx * 0.34, y, z + 0.75), (c, y, z + 0.75)], 0.09, m["bare"], 6, 0.18)
        for s in (-1, 1):
            x.box(Frame((c - sx * 0.02, y, z + s * 0.75), (sx, 0, 0)), 0.5, 0.42, 0.09, iron, 0.02)
    return [*parts, x.done()]


def chest(name, lo, hi, m):
    """The yard's own chest: plate bent round its corners and riveted, its lid lipped over it, two hinges behind and a hasp before."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    x, skin, iron = Iron(name), m["skin"], m["rim"]
    cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    at = lambda y, grow: [Vector((cx + u, y, cz + v)) for u, v in rrect(w + 2 * grow, d + 2 * grow, 0.45 + grow, 3)]  # noqa: E731
    top = y1 - 0.75
    ys = (y0, (y0 + top) / 2, top)
    for y_, strip, inner in ((ys, STRIPS[1], 0.16),):
        rows, behind = [at(y, 0.0) for y in y_], [at(y, -inner) for y in y_]
        n = len(rows[0])
        face, back = ([[r[i % n] for r in grid] for i in range(n + 1)] for grid in (rows, behind))
        shell(x, face, back, skin, strip, [0.85, 1.0, 1.0], ends=False)
    x.loft([at(y0 - 0.02, 0.12), at(y0 + 0.42, 0.12), at(y0 + 0.47, 0.02)], iron, (True, False), tones=[0.9, 1.05, 1.2])
    x.loft([at(top - 0.12, 0.05), at(top - 0.12, 0.17), at(y1 - 0.3, 0.17), at(y1 - 0.08, 0.05), at(y1, -0.3)], skin, (False, True), tones=[0.8, 1.05, 1.1, 1.25, 1.15], caps_tone=(1.0, 1.12))
    grid = [[Vector((cx + u * (w / 2 - 0.28), y1 + 0.07, cz + v * (d / 2 - 0.28))) for v in (-1, 0, 1)] for u in (-1, 0, 1)]
    shell(x, grid, [[q - Vector((0, 0.1, 0)) for q in row] for row in grid], skin, STRIPS[2], [1.0, 1.0, 1.0])
    for s in (-1, 1):
        for q in range(4):
            v = cz + (q - 1.5) * d * 0.23
            for y in (y0 + 0.25, (y0 + top) / 2 + 0.55):
                x.rivet((cx + s * (w / 2 + (0.12 if y < y0 + 0.4 else 0.0)), y, v), (s, 0, 0), iron if y < y0 + 0.4 else skin, 0.12, 1.3)
            u = cx + (q - 1.5) * w * 0.23
            x.rivet((u, y0 + 0.25, cz + s * (d / 2 + 0.12)), (0, 0, s), iron, 0.12, 1.3)
    for u in (-w * 0.28, w * 0.28):
        x.turned((cx + u - 0.45, top + 0.02, z0 - 0.24), (1, 0, 0), [(0, 0.13), (0.9, 0.13)], iron, 7)
        x.box(Frame((cx + u, top + 0.3, z0 - 0.16), "-z"), 0.8, 0.5, 0.08, iron, 0.02)
        x.box(Frame((cx + u, top - 0.42, z0 - 0.01), "-z"), 0.8, 0.6, 0.08, iron, 0.02)
        x.bar((cx + u, y1 + 0.08, cz - d / 2 + 0.2), (cx + u, y1 + 0.08, cz + d / 2 - 0.2), 0.6, 0.12, iron, tones=[1.1, 1.1])
        for v in (-0.36, 0.0, 0.36):
            x.rivet((cx + u, y1 + 0.14, cz + v * d), (0, 1, 0), iron, 0.12, 1.3)
    x.box(Frame((cx, top - 0.2, z1 + 0.15), "+z"), 0.7, 1.3, 0.1, iron, 0.03)
    x.pipe([(cx - 0.17, top - 0.45, z1 + 0.22), (cx - 0.17, top - 0.45, z1 + 0.42), (cx + 0.17, top - 0.45, z1 + 0.42), (cx + 0.17, top - 0.45, z1 + 0.22)], 0.06, m["bare"], 5, 0.1)
    x.pipe([(cx + w / 2, y1 - 1.35, cz - 0.7), (cx + w / 2 + 0.36, y1 - 1.35, cz - 0.7), (cx + w / 2 + 0.36, y1 - 1.35, cz + 0.7), (cx + w / 2, y1 - 1.35, cz + 0.7)], 0.09, m["bare"], 6, 0.18)
    return [x.done()]


def drum(name, at, r, high, m, strip):
    """A drum of plate, two hoops rolled into it, standing on two flats."""
    x, skin, iron, n = Iron(name), m["skin"], m["rim"], 16
    px, floor, pz = at
    y = floor + 0.14
    ring = lambda h, q: [Vector((px + q * math.sin(math.tau * i / n), y + h, pz + q * math.cos(math.tau * i / n))) for i in range(n)]  # noqa: E731
    prof = [(0.0, r), *((high * k + a, r + b) for k in (0.33, 0.67) for a, b in ((-0.22, 0.0), (-0.1, 0.13), (0.1, 0.13), (0.22, 0.0))), (high, r)]
    face = [[ring(h, q)[i % n] for h, q in prof] for i in range(n + 1)]
    back = [[Vector((px, p.y, pz)).lerp(p, 0.92) for p in row] for row in face]
    shell(x, face, back, skin, strip, [0.85, 1.0, 1.2, 1.2, 1.0, 1.0, 1.2, 1.2, 1.0, 1.05], ends=False)
    for h, a in ((0.0, 1), (high, -1)):
        x.turned((px, y, pz), "+y", [(h + a * 0.2, r), (h + a * 0.12, r + 0.09), (h, r + 0.09), (h - a * 0.04, r), (h + a * 0.06, r - 0.12), (h + a * 0.2, r - 0.12)], iron, n, (False, False), tones=[0.8, 1.1, 1.3, 1.3, 1.1, 0.8])
    x.new().face([p + Vector((0, -0.2, 0)) for p in ring(high, r - 0.1)], skin, None, 0.95, (0, 1, 0))
    x.turned((px + r * 0.5, y + high - 0.2, pz + r * 0.3), "+y", [(0, 0.36), (0.16, 0.36), (0.2, 0.28)], m["bare"], 6, (False, True), tones=[0.9, 1.1, 1.1])
    x.turned((px - r * 0.55, y + high - 0.2, pz - r * 0.2), "+y", [(0, 0.22), (0.13, 0.22), (0.16, 0.16)], m["bare"], 6, (False, True), tones=[0.9, 1.1, 1.1])
    for u in (-r * 0.6, r * 0.6):
        x.bar((px + u, floor + 0.07, pz - r - 0.2), (px + u, floor + 0.07, pz + r + 0.2), 0.5, 0.16, iron, tones=[1.0, 1.0])
    return [x.done()]


def keg(name, at, r, high, m, rng):
    """A keg of staves, each showing its own bit of a board, in four hoops."""
    x, wood, n = Mould(name), m["floor"], 12
    px, y, pz = at
    prof = [(0.22, r * 0.72), (0.22, r * 0.8), (0.0, r * 0.85), (0.2, r * 0.93), (0.36, r * 0.985), (0.5, r), (0.64, r * 0.985), (0.8, r * 0.93), (1.0, r * 0.85), (-0.22, r * 0.8), (-0.22, r * 0.72)]
    hs = [q if i in (0, 1) else high + q if q < 0 else high * q for i, (q, _) in enumerate(prof)]
    tones = [0.5, 0.55, 0.95, 0.9, 0.95, 1.0, 0.95, 0.95, 1.1, 0.65, 0.6]
    p = lambda i, j: Vector((px + prof[j][1] * math.cos(math.tau * i / n), y + hs[j], pz + prof[j][1] * math.sin(math.tau * i / n)))  # noqa: E731
    wide = math.tau * r / n / wood["tile"]
    for i in range(n):
        x.new()
        x.shift = (0.0, rng.random())
        a, b = rng.choice(gb.GRAIN)
        u, shade = rng.uniform(a, b - wide), rng.uniform(0.58, 0.78)
        for j in range(len(prof) - 1):
            v = [hs[k] / wood["tile"] for k in (j, j + 1)]
            a = math.tau * (i + 0.5) / n
            out = (0, -1, 0) if j == 0 else (0, 1, 0) if j == 9 else Vector((math.cos(a), 0, math.sin(a))) * (-1 if j in (1, 8) else 1)
            x.face([p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], wood, [(u, v[0]), (u + wide, v[0]), (u + wide, v[1]), (u, v[1])], [shade * tones[j]] * 2 + [shade * tones[j + 1]] * 2, out)
    for j, way in ((0, -1), (len(prof) - 1, 1)):
        x.new()
        x.shift = (0.0, rng.random())
        x.face([p(i, j) for i in range(n)], wood, [(0.13 + 0.115 * math.cos(math.tau * i / n), 0.115 * math.sin(math.tau * i / n)) for i in range(n)], 0.56, (0, way, 0))
    hoops = Iron(name + "_hoops")
    for t, q in ((0.07, 0.895), (0.27, 0.965), (0.73, 0.965), (0.93, 0.895)):
        c, q = high * t, r * q
        hoops.turned((px, y, pz), "+y", [(c - 0.15, q), (c - 0.14, q + 0.08), (c + 0.14, q + 0.08), (c + 0.15, q)], m["rim"], 16, (False, False), tones=[0.9, 1.15, 1.15, 0.9])
    return [x.done(), hoops.done()]


def sack(name, at, w, d, h, turn, m, rng):
    """A full sack lying down: sewn straight across its foot, sagging flat below, gathered and tied at its neck."""
    x, at = Mould(name), Vector(at)
    a, seed = math.radians(turn), rng.random() * 40
    u, v = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
    line = [(-0.5, 0.84, 0.05), (-0.475, 0.92, 0.3), (-0.41, 0.98, 0.66), (-0.3, 1.0, 0.92), (-0.12, 0.98, 1.0), (0.06, 1.0, 1.0), (0.2, 0.98, 0.92), (0.3, 0.84, 0.8), (0.375, 0.6, 0.62), (0.43, 0.32, 0.4), (0.46, 0.2, 0.24),
            (0.5, 0.29, 0.29), (0.55, 0.4, 0.27)]
    rings, n = [], 16
    for t, wide, high in line:
        neck, ring = max(0.0, t - 0.22) / 0.24, []
        for i in range(n):
            b = math.tau * i / n
            c, e = (math.copysign(abs(q) ** 0.72, q) for q in (math.cos(b), math.sin(b)))
            lump = 1 + 0.17 * noise.noise(Vector((t * 4.5, math.cos(b) * 1.1, seed + math.sin(b)))) + 0.1 * min(1.0, neck) * math.cos(b * 5 + seed)
            ring.append(at + u * t * w + v * c * d / 2 * wide * lump + Vector((0, max(-0.4, e * 0.5 * high * lump) * h - min(1.0, neck) * h * 0.13, 0)))
        rings.append(ring)
    x.loft(rings, m["sail"], tones=[0.75, 0.85, 0.92, 0.98, 1.0, 1.0, 0.98, 0.92, 0.8, 0.62, 0.55, 0.85, 0.95], caps_tone=(1.0, 0.42))
    return [x.done(), gb.ring(name + "_tie", at + u * 0.46 * w - Vector((0, h * 0.13, 0)), u, 0.115 * d, 0.08, m["cord"], 10, 4)]


def eye(name, at, m, out=(0, 1, 0)):
    """A ring bolt in the floor or on a frame, for a rope's hitch."""
    at, out = Vector(at), Vector(out)
    return [fk.revolve(name, at - out * 0.03, out, [(0.0, 0.26), (0.08, 0.26), (0.12, 0.18)], m["rim"], 8), gb.ring(name + "_ring", at + out * 0.3, (0, 0, 1) if out.y > 0.5 else (0, 1, 0), 0.22, 0.07, m["bare"], 10, 5)]


def lashing(name, points, m, bend=0.16):
    """A rope pulled over what it holds, from one ring bolt to the other."""
    a, b = Vector(points[0]), Vector(points[-1])
    parts = [fk.pipe(name, points, 0.12, m["cord"], bend=bend, sides=6, steps=2)]
    for k, (p, q) in enumerate(((a, Vector(points[1])), (b, Vector(points[-2])))):
        way = (q - p).normalized()
        for i in range(3):
            parts.append(gb.ring(f"{name}_turn{k}{i}", p + way * (0.5 + 0.19 * i), way, 0.17, 0.085, m["cord"], 8, 4))
    return parts


def cargo(m):
    """The cargo: a packing case on two bearers and a chest behind each other to starboard, a drum, a keg and three sacks to port, a way to the bow between them, all of
    it lashed down."""
    rng, y = random.Random(12), FLOOR
    bk.reseed(12)
    parts, top = [], y + 0.5
    for i, (z, w) in enumerate(((0.7, 0.9), (4.1, 0.9), (7.5, 0.7), (10.1, 0.7))):
        parts.append(plank(f"bearer{i}", (-6.9 if i < 2 else -6.2, top, z), (-0.5 if i < 2 else -1.3, top, z), (0, 1, 0), w, 0.42, m["timber"], rng, (0.9, 1.1)))
    parts += packing_case("case", (-6.75, top, -0.5), (-0.7, top + 4.7, 5.3), m, rng)
    parts += chest("chest", (-5.95, top + 0.02, 6.6), (-1.65, top + 2.95, 11.0), m)
    parts += drum("drum", (4.75, y, 1.0), 2.0, 5.9, m, STRIPS[2])
    parts += keg("keg", (4.6, y, 4.75), 1.3, 3.5, m, rng)
    parts += sack("sack0", (4.5, y + 0.86, 7.75), 4.7, 2.7, 2.1, 4, m, rng) + sack("sack1", (3.9, y + 0.86, 10.7), 4.6, 2.7, 2.1, 172, m, rng)
    parts += sack("sack2", (4.1, y + 2.5, 9.2), 4.4, 2.6, 1.9, -14, m, rng)
    # The lashings: two over the case, one over the chest, one round the drum to the frames beside it, two over the sacks.
    lid = top + 4.7
    for i, z in enumerate((1.1, 3.75)):
        a, b = (-7.25, y + 0.35, z), (-0.2, y + 0.35, z)
        parts += lashing(f"over{i}", [a, (-7.04, lid - 0.1, z), (-6.78, lid + 0.17, z), (-5.75, lid + 0.41, z), (-1.7, lid + 0.41, z), (-0.67, lid + 0.17, z), (-0.41, lid - 0.1, z), b], m)
        parts += eye(f"eye{i}", (-0.2, y + 0.05, z), m)
    a, b, z, lid = (-6.45, y + 0.35, 8.8), (-1.0, y + 0.35, 8.8), 8.8, top + 2.95
    parts += lashing("over2", [a, (-6.24, lid - 0.35, z), (-5.8, lid + 0.24, z), (-1.8, lid + 0.24, z), (-1.36, lid - 0.35, z), b], m) + eye("eye2", (-1.0, y + 0.05, z), m)
    def side_eye(name, z, high):
        """An eye on the frame of the port side that stands just behind z; the place of the hitch in it."""
        p = Vector((half(z + 0.2, high, -0.81), high, z + 0.2))
        parts.extend(eye(name, p, m, (-1, 0, 0)))
        return tuple(p - Vector((0.45, 0, 0)))
    belt = [(4.75 + 2.25 * math.sin(math.radians(a)), y + 3.3, 1.0 - 2.25 * math.cos(math.radians(a))) for a in range(20, -201, -22)]
    parts += lashing("drum_rope", [side_eye("drum_eye0", -1.2, y + 3.3), *belt, side_eye("drum_eye1", 4.6, y + 3.3)], m, 0.05)
    parts += eye("sack_eye", (1.6, y + 0.05, 9.8), m)
    parts += lashing("sack_rope", [(1.6, y + 0.35, 9.8), (1.93, y + 2.35, 9.75), (2.2, y + 3.02, 9.68), (2.82, y + 3.5, 9.52), (3.67, y + 3.6, 9.3), (4.53, y + 3.58, 9.1), (5.17, y + 3.44, 8.95), (5.62, y + 3.2, 8.95),
                                   side_eye("sack_eye1", 10.4, y + 2.7)], m, 0.3)
    return gb.settled(parts, ("Bare",))
