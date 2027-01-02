"""Builds the Shrimp as the armourers' works make it (kits/lacedkit): one arched back of lapping belts from the visor before the pilots to a
tail that thins out, dips and turns up into a fan of boards, on four forged legs and two runners. The belts hang on iron ribs and are pinned to a rail
along either flank; the visor turns on two hinges, and behind it a gap lets one see the pilots and them the sky. Behind the gap the engine lies under a
hinged lid between the shoulders (it shows nothing of itself: a radiator behind slats in front, a grating either side, a pipe a bank), the mast stands
behind it, and a shaft runs down the spine to the tail rotor, with a skid under the tail that strikes the ground before the rotor does. The flanks are
open between the legs, with hooks along the sill for what closes them; before and behind the doorways hang panels of laced boards.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python art/vehicles/shrimp/build.py -- <textures dir> <out dir> [--picture <png>] [--icons <dir>]

Writes madbeep_shrimp_<part>.mesh for the body, the rotors (rotor, rotor_long, tailrotor) and everything fits.py has for it, and
madbeep_shrimp_shrimp.material; --picture draws the vehicle from above for its window, --icons the icons of its attachments (icons.py).

Units are the game's (10 to a metre, x across with +x the left, y up, z forward, the origin in the middle of the physics box, 24 by 18 by 60); the ground
is at GROUND. HUB, TAIL_HUB, the seats, the feet, the lamp and the exhausts are the ones of Vehicles/Shrimp.cs: change them together.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir)))
from common.blendkit import PICTURE, picture, placed, reset, write_tiled_materials  # noqa: E402
from kits import lacedkit as wk  # noqa: E402
from kits.lacedkit import UP, Frame, Shape, V, beam, deck, drum, grip, lamp, node, panel, seat, seed, wall, wheel  # noqa: E402
from vehicles.shrimp.fits import fits, lashing_rings  # noqa: E402
from vehicles.shrimp.forge import (BACK, BENCH, EXHAUST, FLOOR, HUB, LAMP, LAST, LEGS, LID, MID, PALE, LONG_RADIUS, PILOTS, RADIUS, RIM, RUNNER, TAIL_HUB,  # noqa: E402
                                   TAIL_RADIUS, VISOR, arch, bent, between, boards, cut, finish, lace, leg, outward, palette, rod, round_front, seams, set_off, shrink,
                                   slab, surface)

OUT = sys.argv[sys.argv.index("--") + 1:][1]

# --- the back -------------------------------------------------------------------------------------------------------------------------------

def back(m, bone):
    """The visor, the shoulders either side of the engine's gap, the crest under the mast and the tail."""
    parts, big = [], dict(lining="board", thick=0.8, lift=0.75, over=1.0)
    pick = lambda i: bone["paint"] if i in PALE else "lame"  # noqa: E731
    s = Shape("visor")
    wk._lames(s, m, [arch(q, n=14) for q in VISOR], "lame", -1, **{**big, "thick": 1.0, "lift": 0.4, "over": 1.2})
    parts.append(s.build())
    for e, way in ((0, 1), (1, -1)):
        s = Shape(f"shoulder{e}")
        for i in (0, 1):
            near = [arch(q, e, e + way * cut(q, RIM), 6) for q in BACK[:3]]
            wk._lames(s, m, near[i:i + 2], pick(i), -1, outs=wk._facing(near)[i:i + 2], **big)
        parts.append(s.build())
    s = Shape("crest")
    wk._lames(s, m, [arch(q) for q in BACK[2:4]], pick(2), -1, **big)
    parts.append(s.build())
    s = Shape("tail")
    for i in range(MID, LAST):          # each a little thinner than the one before
        k = shrink(i)
        near = [arch(q) for q in BACK[max(MID, i - 1):i + 3]]
        j = min(1, i - MID)
        wk._lames(s, m, near[j:j + 2], pick(i), 1, thick=0.8 * k, lift=0.75 * k, over=1.1 * k, outs=wk._facing(near)[j:j + 2], lining="board" if i < 8 else None)
    parts.append(s.build())
    return set_off(parts, m["board"])


def hinges(m):
    """Every belt is pinned to its rib and to the rail at its lower ends: a forged strap over the seam with two pins; and tied to the next with cord, but
    for the narrow ones at the tail's end."""
    s, t = Shape("hinges"), Shape("lacing")
    for i in range(LAST):
        if i == MID:
            continue
        k, (way, outs) = shrink(i), seams(i)
        plated = i in (1, 4)          # a leg's guard plate sits there
        line = arch(BACK[i])
        zf, yf, zc, yc, w = BACK[i]
        for e in () if plated else (1, -1):
            up = Vector((0, yc - yf, zc - zf)).normalized()
            out = Vector((e, 0, 0))
            right = up.cross(out)
            ahead = right if right.z > 0 else -right
            at = V((e * (w + 1.52 * k), yf, zf)) + up * (0.7 * k) + ahead * (way * 0.35 * k)
            slab(s, at, right, up, 2.1 * k, 4.6 * k, 0.55 * k, m["iron"], m["edge"])
            s.stud(at + up * (1.25 * k) + out * (0.55 * k), out, m["raw"], 0.42 * k, 0.36 * k)
            s.stud(at - up * (1.2 * k) + out * (0.55 * k), out, m["raw"], 0.62 * k, 0.6 * k, 8)
        if i == 0 or i > 10:
            continue
        for j, n in ((1, 2), (-2, -3)):
            p, o = line[j].lerp(line[n], 0.75), outs[j].lerp(outs[n], 0.75).normalized()
            other = BACK[i + 1] if way > 0 else BACK[i - 1]
            to = arch(other)[j].lerp(arch(other)[n], 0.75) - p
            back_ = (to - o * to.dot(o)).normalized()          # over the free edge, down onto the next belt
            lace(t, m, p + o * (1.62 * k) + back_ * (0.95 * k), o, 1.1 * k, 0.74 * (0.45 + 0.55 * k), -back_)
    return [s.build(), t.build()]


def ribs(m):
    """The iron under the belts: the rail along their feet, a rib at either side of the gap over the pilots and the two bars across it that carry the
    visor."""
    parts = []
    for e in (-1, 1):
        edge = [(e * (q[4] - 0.7), q[1] - 0.7, q[0]) for q in VISOR + BACK]
        parts += bent(f"edge{e}", m, edge[:10], "M", (1, 0, 0), flat=(True, False))
        parts += bent(f"edgeb{e}", m, edge[9:], "S", (1, 0, 0), flat=(False, True))
        bar = [surface(q, e * 5.2, -0.5) for q in (between(VISOR[0], VISOR[1], 0.35), VISOR[1], BACK[0])]
        parts += bent(f"visorbar{e}", m, bar, 1.7, (1, 0, 0), flat=(True, False))
    parts += bent("visorrib", m, arch(VISOR[1], n=16, grow=0.15), 1.6, (0, 0, 1), flat=(False, False))
    for e, way in ((0, 1), (1, -1)):
        parts += bent(f"frontrib{e}", m, arch(BACK[0], e, e + way * cut(BACK[0], RIM), 7, grow=-0.55), 1.7, (0, 0, 1), flat=(False, False))
    return parts


def visor_arms(m):
    """The visor hangs on two hinges like a helmet's: a forged plate with its pin at either end, a cheek along its edge."""
    parts = []
    for e in (-1, 1):
        s = Shape(f"visorcheek{e}")
        slab(s, V((e * 14.5, 8.5, 15.5)), V((0, 0, -e)), Vector((0, 1, 0.22)), 3.3, 4.6, 0.9, m["iron"], m["edge"], back=True)
        for v in (-1.6, 1.75):
            s.stud(V((e * 15.4, 8.5 + v, 15.5 + 0.22 * v)), Vector((e, 0, 0)), m["raw"], 0.32, 0.36)
        rod(s, (e * 14.6, 8.6, 15.5), (e * 16.2, 8.6, 15.5), 0.78, m["raw"], 8)
        parts.append(s.build())
        parts += bent(f"cheek{e}", m, [(e * 14.95, 8.9, 15.4), (e * 14.75, 8.75, 18.6), (e * 13.7, 8.9, 22.0)], 1.5, (0, 1, 0.1), "iron", (False, True), 0.6)
    return parts


def inside(m):
    """What carries the mast and the engine under the belts: a rib from leg to leg before and behind the mast, two bars between them, the pot of its gear,
    and the tray the engine lies in, the ceiling over the pilots' backs."""
    parts = []
    parts += bent("ribfront", m, [(-12.8, 6.6, 4.4), (-10.6, 8.0, 4.2), (-6.0, 8.3, 4.0), (6.0, 8.3, 4.0), (10.6, 8.0, 4.2), (12.8, 6.6, 4.4)], "M", (0, 0, 1), flat=(False, False))
    parts += bent("ribrear", m, [(-12.4, 5.6, -9.6), (-10.8, 10.4, -10.2), (-6.0, 13.8, -10.8), (0, 14.9, -11.2), (6.0, 13.8, -10.8), (10.8, 10.4, -10.2), (12.4, 5.6, -9.6)], "M", (0, 0, 1), flat=(False, False))
    for e in (-1, 1):
        parts += beam(f"keel{e}", m, (e * 5.6, 8.6, 15.6), (e * 5.6, 8.6, -8.8), "S") + beam(f"keelpost{e}", m, (e * 5.6, 8.4, -9.4), (e * 5.6, 13.6, -10.6), "S")
    s = Shape("tray")
    s.new(1.0)
    s.bar(V((0, 9.2, 1.0)), V((0, 9.2, 15.4)), Vector((RIM - 0.4, 0, 0)), Vector((0, 0.25, 0)), m["deck"])
    for e in (-1, 1):          # its walls, up to the gratings
        s.bar(V((e * (RIM - 0.5), 11.6, 1.0)), V((e * (RIM - 0.5), 11.6, 15.2)), Vector((0.2, 0, 0)), Vector((0, 2.4, 0)), m["deck"])
    parts.append(s.build())
    s = Shape("gear", Frame((HUB[0], 7.6, HUB[2]), (0, 1, 0), (0, 0, 1)))
    s.new(0.95)
    wk._turned(s, [(0.0, 1.6), (0.7, 2.7), (3.0, 3.0), (3.3, 3.5), (4.1, 3.5), (4.3, 2.9), (8.0, 2.6)], [m["iron"]] * 3 + [m["raw"]] + [m["iron"]] * 2, 12)
    parts.append(s.build())
    return parts


def belly(m):
    """The tail's underside: shallow lames from foot to foot."""
    lines = []
    for q in BACK[6:]:
        zf, yf, _, yc, w = q
        lines.append([V((x * (w - 0.3), yf + 1.0 - (0.7 + 0.16 * (yc - yf)) * (1 - x * x) ** 0.7, zf)) for x in (1, 0.6, 0.0, -0.6, -1)])
    s = Shape("belly")
    outs = [[V((0.4 * p.x / max(1.0, abs(line[0].x)), -1, 0)).normalized() for p in line] for line in lines]
    wk._lames(s, m, lines, "lame", 1, thick=0.4, lift=0.3, over=0.5, outs=outs, far=True)
    return [s.build()]


# --- the engine's lid -----------------------------------------------------------------------------------------------------------------------

LIDTOP = ((1.2, 17.2), (4.8, 17.3), (8.2, 17.0), (11.6, 16.4), (14.7, 15.4))          # its crown: z, y
RISE = 2.8


def lid(m):
    """The engine's lid between the shoulders: a low vault of lames that opens to the left on two hinges, two latches at its right, a radiator behind slats
    under its front edge, a grating along either side."""
    parts, s = [], Shape("lid")
    lines = [wk._arch(z, -LID, LID, top - RISE, RISE, 10, 0.6) for z, top in LIDTOP]
    outs = wk._facing(lines)
    wk._lames(s, m, lines, "paint", 1, outs=outs, lining="board", thick=0.6, lift=0.45, over=0.7)
    s.new()
    s.cap(s.add([p + V((0, 0, 0.1)) for p in lines[-1]], 0.8), m["board"], holes=[])
    parts.append(s.build())
    parts += set_off(panel("radiator", m, Frame((0, 11.4, 14.9), (0, 0.14, 1)), 14.4, 6.0, "vent", mat="other"), m["hole"])
    s = Shape("gratings")
    foot = lambda z: next(a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0]) for a, b in zip(LIDTOP, LIDTOP[1:]) if z <= b[0]) - RISE  # noqa: E731
    for e in (-1, 1):
        s.new(1.0)
        s.bar(V((e * 7.3, foot(2.0) - 1.4, 2.0)), V((e * 7.3, foot(14.6) - 1.4, 14.6)), Vector((1.6, 0, 0)), Vector((0, 0.15, 0)), m["hole"])
        for i in range(6):
            z = 6.4 + 1.5 * i
            s.new(wk._rng.uniform(0.85, 1.1))
            s.bar(V((e * 5.7, foot(z) + 0.35, z - 0.25)), V((e * 8.7, foot(z) + 1.35, z + 0.25)), Vector((0, 0.1, 0.42)), Vector((0, 0.30, 0)), m["raw"])
    parts.append(s.build())
    for e, way in ((0, 1), (1, -1)):          # the shoulders' ends at the gap
        rim = [surface(q, way * RIM) for q in BACK[:3]]
        rim = [rim[0] + (rim[0] - rim[1]).normalized() * 0.5, rim[1], rim[2]]
        parts += bent(f"rim{e}", m, [(p.x - way * 0.2, p.y - 0.1, p.z) for p in rim], "M", (1, 0, 0), flat=(False, False))
    s = Shape("lidirons")
    for z in (4.1, 11.0):
        i = next(k for k in range(4) if LIDTOP[k + 1][0] >= z)
        t = (z - LIDTOP[i][0]) / (LIDTOP[i + 1][0] - LIDTOP[i][0])
        line = [a.lerp(b, t) + o * (0.45 + 0.6 * t + 0.12) for a, b, o in zip(lines[i], lines[i + 1], outs[i])]
        for e, pts in ((1, line[:4]), (-1, line[::-1][:4])):
            pts = [V((e * (LID + 0.75), foot(z) + 0.95, z)), V((e * (LID + 0.35), foot(z) + 1.55, z))] + pts[1:]
            out = [Vector((e, 0.2, 0)).normalized(), Vector((e, 0.8, 0)).normalized()] + [o for o in (outs[i] if e > 0 else outs[i][::-1])[1:4]]
            wk._band(s, m, pts, out, V((0, 0, 1)), 1.7, 0.3, m["iron"], stitch=False)
            for j in (2, 3):
                s.stud(pts[j].lerp(pts[j + 1], 0.5) + out[j] * 0.3, out[j], m["raw"], 0.32)
            if e > 0:           # the hinge's knuckle and its pin
                rod(s, (LID + 0.95, foot(z) + 0.75, z - 1.5), (LID + 0.95, foot(z) + 0.75, z + 1.5), 0.62, m["iron"], 8)
                rod(s, (LID + 0.95, foot(z) + 0.75, z - 2.0), (LID + 0.95, foot(z) + 0.75, z + 2.0), 0.32, m["raw"], 6)
                slab(s, V((LID + 1.9, foot(z) + 0.85, z)), Vector((0, 0, 1)), Vector((-1, -0.35, 0)), 2.4, 1.9, 0.4, m["iron"], m["edge"])
            else:               # a latch: its lever lies along the lid
                rod(s, (-LID - 0.95, foot(z) + 0.75, z - 1.1), (-LID - 0.95, foot(z) + 0.75, z + 1.1), 0.5, m["raw"], 8)
                s.new(1.0)
                s.bar(V((-LID - 1.0, foot(z) + 0.9, z)), V((-LID - 0.7, foot(z) + 2.0, z + 2.6)), Vector((0.2, 0.1, 0)), Vector((0, 0.1, 0.35)), m["raw"], 1.0, 0.8)
    parts.append(s.build())
    return parts


def exhaust(name, m, way):
    """A bank's pipe: a thick elbow up out of the engine's gap and back over the crest, bound with cord, its mouth cut slanting."""
    pts = [V((way * x, y, z)) for x, y, z in EXHAUST]
    s, n, r = Shape(name), 8, 1.15
    s.new(0.95)
    rings, run = [], 0.0
    for i, p in enumerate(pts + pts[-1:]):
        t = ((pts[min(i + 1, 3)] - pts[min(i, 2)]).normalized() + (pts[min(i, 3)] - pts[max(min(i, 3) - 1, 0)]).normalized()).normalized() if i < 4 else (pts[3] - pts[2]).normalized()
        a = t.cross(UP).normalized()
        b = a.cross(t)
        run += (p - pts[i - 1]).length if 0 < i < 4 else 0
        k = r if i < 4 else 0.7 * r
        ring = s.add([p + a * (k * math.cos(q)) + b * (k * math.sin(q)) - t * (0.75 * k * math.sin(q) if i > 2 else 0) for q in (math.tau * j / n for j in range(n))], 1.0 if i < 3 else 0.8, 0.5 if i > 1 else 0.2)
        for j, q in enumerate(ring):
            s.uv[q] = (run, 0.8 * r * j)
        rings.append(ring)
    back_ = s.add([s.v[i] - (pts[3] - pts[2]).normalized() * 2.4 for i in rings[-1]], 0.35)
    for p, q, c in zip(rings, rings[1:] + [back_], (m["iron"], m["iron"], m["iron"], m["raw"], m["hole"])):
        s.loft(q, p, c)
    s.cap(back_, m["hole"], 0.5, back=True)
    d = pts[2] - pts[1]
    return [s.build()] + grip(f"{name}cord", m, pts[1] + d * 0.3, pts[1] + d * 0.95, 1.5, 2)


# --- the mast and the shaft to the tail -----------------------------------------------------------------------------------------------------

def tsuba(m, at, radius):
    """The mast's guard plate, as a sword has one: thick, a little lobed, two openings in it, bolted down."""
    s = Shape("tsuba", Frame(at, (0, 1, 0), (0, 0, 1)))
    s.new(1.0)
    n, t, mat = 16, 0.7, m["iron"]
    ring = lambda k, w, d=1.0: s.add([(radius * k * math.cos(a) * (1 + 0.03 * math.cos(4 * a)), radius * k * math.sin(a) * (1 + 0.03 * math.cos(4 * a)), w) for a in (math.tau * (i + 0.5) / n for i in range(n))], d)  # noqa: E731
    eye = lambda e, w: s.add([(e * 0.69 * radius + y, x, w) for x, y in ((2.1, -0.5), (2.1, 0.5), (1.2, 1.0), (-1.2, 1.0), (-2.1, 0.5), (-2.1, -0.5), (-1.2, -0.85), (1.2, -0.85))[::-1]], 0.8)  # noqa: E731
    a, b, c = ring(1.0, -t, 0.7), ring(1.0, 0.6 * t), ring(0.93, t)
    s.cap(a, mat, 0.85, back=True)
    s.loft(a, b, mat, 0.9)
    s.loft(b, c, m["edge"], [wk._rng.uniform(0.7, 1.0) for _ in range(n)])
    holes = [eye(e, t) for e in (-1, 1)]
    s.cap(c, mat, holes=holes)
    for e, h in zip((-1, 1), holes):
        low = eye(e, -0.3 * t)
        s.loft(h, low, m["frame"], 0.8)
        s.cap(low, m["hole"], 0.6)
    for q in range(8):
        a = math.tau * (q + 0.5) / 8
        s.stud(V((0.8 * radius * math.cos(a), 0.8 * radius * math.sin(a), t)), Vector((0, 0, 1)), m["raw"], 0.42, 0.4) if abs(math.cos(a)) < 0.7 else None
    wk._turned(s, [(t - 0.1, 3.6), (t + 0.45, 3.5), (t + 0.6, 2.7), (t + 1.1, 2.5)], [m["iron"], m["edge"], m["iron"]], 12)
    return [s.build()]


SHAFT = ((0, 18.6, -12.4), (0, 17.6, -21.4), (0, 13.0, -37.5), (0, 9.4, -51.5), (0, 8.3, -63.9), (0, 10.0, -74.7), (0, 13.8, -86.0))


def shaft(m):
    """The tail rotor's drive: out of a bevel gear behind the mast, down the back over five bearing blocks with a joint at each."""
    s, pts = Shape("shaft"), [V(p) for p in SHAFT]
    s.new(1.0)
    for a, b in zip(pts, pts[1:]):
        rod(s, a, b, 0.72, m["raw"], 8, shade=wk._rng.uniform(0.95, 1.1))
    d = (pts[1] - pts[0]).normalized()
    f = Shape("bevelgear", Frame(pts[0] - d * 2.6, d, (0, 1, 0)))
    f.new(1.0)
    wk._turned(f, [(0.0, 1.4), (0.5, 1.75), (2.6, 1.75), (2.8, 2.1), (3.3, 2.1), (3.5, 1.5), (4.8, 1.05)], [m["iron"]] * 3 + [m["edge"]] + [m["iron"]] * 2, 12)
    lines = [None, 5, 7, 9, 11, 13]
    for p, prev, nxt, i in zip(pts[1:], pts, pts[2:], lines[1:]):
        k, q = shrink(i), BACK[i]
        t = (nxt - prev).normalized()
        up = Vector((1, 0, 0)).cross(t).normalized()
        up = up if up.y > 0 else -up
        base = V((0, q[3] + 0.9 * k, p.z))          # on the belt under it
        s.new(wk._rng.uniform(0.9, 1.05))
        s.bar(base, p + up * 0.2, Vector((1.35, 0, 0)), t * 0.85, m["iron"], 1.0, 0.86)
        s.bar(p + up * 0.2, p + up * 0.95, Vector((1.15, 0, 0)), t * 0.8, m["iron"], 1.1, 0.8)
        for e in (-1, 1):
            s.stud(p + up * 0.55 + Vector((e * 1.45, 0, 0)) - up * 0.9, up, m["raw"], 0.34, 0.5)
        for a, w in ((prev, 1.75), (nxt, 1.75)):          # its joints
            o = (a - p).normalized()
            rod(s, p + o * (w - 0.5), p + o * (w + 0.55), 1.0, m["frame"], 8)
    return [s.build(), f.build()]


def crest(m):
    """The mast through its great guard plate, the strap over the back under it, and the exhausts."""
    parts = []
    lines = [arch(q) for q in BACK[MID - 1:MID + 2]]
    parts += wk._over("girth", m, lines[1], wk._facing(lines)[1], (0, 0, 1), 1.75, 3.0)
    s = Shape("collar", Frame((HUB[0], 15.4, HUB[2]), (0, 1, 0), (0, 0, 1)))
    wk._turned(s, [(0.0, 6.4), (2.3, 5.8)], m["frame"], 12)
    parts.append(s.build())
    parts += tsuba(m, (HUB[0], 18.2, HUB[2]), 7.0)
    for e, way in ((0, 1), (1, -1)):
        parts += exhaust(f"exhaust{e}", m, way)
    return parts


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

def frame(m):
    parts = []
    for e in (-1, 1):
        on = lambda p: (e * p[0], *p[1:])  # noqa: E731,B023
        parts += bent(f"runner{e}", m, [on(p) for p in ((RUNNER, -8.6, 27.6), (RUNNER, -11.7, 22.8), (RUNNER, -13.3, 17.6), (RUNNER, -13.55, 13.0), (RUNNER, -13.55, -27.0), (RUNNER, -12.4, -32.6))], "L")
        for key, (top, foot) in LEGS.items():
            a, b = V(on(top)), V(on(foot))
            d = (b - a).normalized()
            parts += beam(f"leg{key}{e}", m, a - d * 2.6, b, "L", up=(1, 0, 0))
            parts += node(f"legn{key}{e}", m, a + V((e * 1.75, 0, 0)), "L", (e, 0, 0), d, wedge=False)
            parts += node(f"legf{key}{e}", m, b - d * 1.9, 2.8, -d, (1, 0, 0), wedge=False)
            s = Shape(f"saddle{key}{e}")          # what holds the runner to the leg: a strap round it, a bolt either side
            for z in (-1, 1):
                at = V((e * RUNNER, -13.55, b.z + z * 2.6))
                ring = [(1.9, -1.0), (1.85, 0.6), (0.9, 1.62), (-0.9, 1.62), (-1.85, 0.6), (-1.9, -1.0)]
                wk._band(s, m, [at + V((x, y, 0)) for x, y in ring], [V((x, y * 0.8, 0)).normalized() for x, y in ring], V((0, 0, 1)), 1.3, 0.22, m["iron"], stitch=False)
                s.stud(at + V((e * 1.95, -0.2, 0)), Vector((e, 0, 0)), m["raw"], 0.45, 0.4)
            parts.append(s.build())
        a, b = leg("front", -9.1), leg("rear", -9.1)
        parts += beam(f"sill{e}", m, on((12.6, -9.1, a[2] + 2.0)), on((12.6, -9.1, b[2] - 2.0)), "M")
        # What the armour's plates hang on: hooks along the sill.
        s = Shape(f"hooks{e}")
        for z in (5.6, 0.6, -9.4, -13.4):
            s.new(1.0)
            s.bar(V(on((13.6, -9.3, z))), V(on((14.6, -9.3, z))), Vector((0, 0.25, 0)), Vector((0, 0, 0.5)), m["iron"])
            s.bar(V(on((14.5, -9.5, z))), V(on((14.5, -8.0, z))), Vector((0.22, 0, 0)), Vector((0, 0, 0.5)), m["iron"], 1.0, 0.8)
        parts.append(s.build())
        # The step between the runner and the floor.
        s = Shape(f"step{e}")
        for z in (-6.6, -1.4):
            wk._band(s, m, [on(p) for p in ((13.8, -8.6, z), (15.4, -10.6, z), (15.7, -11.4, z))], [Vector((e, 0.5, 0)).normalized()] * 3, V((0, 0, 1)), 1.0, 0.3, m["iron"], stitch=False)
        parts.append(s.build())
        parts += beam(f"tread{e}", m, on((15.2, -11.5, -7.8)), on((15.2, -11.5, -0.2)), 2.4) + grip(f"treadcord{e}", m, on((15.2, -11.5, -5.6)), on((15.2, -11.5, -2.4)), 1.38, 3)
    for key, y in (("front", -10.9), ("rear", -11.9)):
        p = leg(key, y)
        parts += beam(f"cross{key}", m, (-p[0] - 1.2, y, p[2]), (p[0] + 1.2, y, p[2]), "M")
    parts += deck("floor", m, -12, 12, -13, 11, FLOOR, frame="S", far=True)
    parts += deck("front", m, -9.6, 9.6, 11, 19, FLOOR, frame="S", far=True) + deck("toes", m, -7.8, 7.8, 19, 23, FLOOR, frame="S", far=True)
    return parts


def rails(m):
    """What hands take: a rail over either way in from one leg's guard plate to the other's, bound with cord."""
    parts = []
    for e in (-1, 1):
        a, b = V((e * 16.0, 6.5, 5.6)), V((e * 15.6, 5.3, -10.8))
        parts += beam(f"rail{e}", m, a, b, 1.3, up=(1, 0, 0), mat="raw")
        s = Shape(f"railpins{e}")
        for u in (0.055, 0.945):
            s.stud(a.lerp(b, u) + V((e * 0.3, 0, 0)), Vector((e, 0, 0)), m["raw"], 0.5, 0.65, 8)
        parts.append(s.build())
        for u in (0.36, 0.6):
            parts += grip(f"railcord{e}{u}", m, a.lerp(b, u), a.lerp(b, u + 0.16), 0.92, 3)
    return parts


def flanks(m, bone):
    """The laced panels of the cabin's sides: between the front plates and the front leg, and from the rear leg back over the fuel cask, each between two
    forged bars."""
    parts = []
    for e in (-1, 1):
        def field(p):
            """The four corners in the order boards wants them, for either side; given fore low, aft low, aft high, fore high."""
            q = [(e * x, y, z) for x, y, z in p]
            return (q[1], q[0], q[3], q[2]) if e < 0 else (q[0], q[1], q[2], q[3])
        front = ((12.0, -9.0, 15.4), (12.5, -9.0, 11.6), (13.3, 1.2, 7.8), (13.2, 1.2, 16.2))
        parts += boards(f"side{e}", m, *field(front), 3)
        parts += beam(f"siderail{e}", m, (e * 13.2, 1.6, 17.2), (e * 13.3, 1.6, 6.8), 2.0, up=(1, 0, 0))
        parts += beam(f"sidefoot{e}", m, (e * 12.0, -9.3, 16.2), (e * 12.6, -9.3, 10.8), "S", up=(1, 0, 0))
        rear = ((12.6, -4.6, -15.8), (11.4, -4.8, -28.0), (10.6, 0.6, -28.0), (12.6, 4.4, -11.4))
        parts += boards(f"apron{e}", m, *field(rear), 6, odd={1: bone["paint"]} if e > 0 else {})
        parts += beam(f"apronfoot{e}", m, (e * 12.7, -4.9, -14.8), (e * 11.4, -5.1, -28.8), "S", up=(1, 0, 0))
        parts += beam(f"apronhang{e}", m, (e * 10.4, 1.6, -27.6), (e * 11.2, -5.0, -27.8), "S", up=(1, 0, 0), ends="none")
    return parts


# --- the front ------------------------------------------------------------------------------------------------------------------------------

def gorget(m):
    """What closes the front under the gap: three broad lames lapping downwards, narrower towards the runners, laced at their ends only."""
    parts, s = [], Shape("gorget")
    lines = [round_front(w, z0, z1, y) for w, z0, z1, y in ((12.9, 16.6, 26.6, 1.7), (12.5, 16.3, 26.3, -2.5), (11.7, 15.9, 25.4, -6.6), (10.5, 15.4, 23.8, -10.4))]
    outs = [outward(line) for line in lines]
    wk._lames(s, m, lines, "lame", 1, thick=0.8, lift=0.6, over=0.9, outs=outs, lining="board")
    for line, ns in zip(lines[1:3], outs[1:3]):
        for k in (2, -3):
            lace(s, m, line[k].lerp(line[k - 1 if k > 0 else k + 1], 0.45) + ns[k] * 1.42, ns[k], 1.05, 0.74)
    parts.append(s.build())
    s = Shape("gorgetirons")
    for e, k, n in ((-1, 0, 1), (1, -1, -2)):          # a forged strap down either end, two pins through every belt
        pts, ns = [], []
        for line, o in zip(lines, outs):
            pts.append(line[k].lerp(line[n], 0.42) + o[k].lerp(o[n], 0.3) * 1.5)
            ns.append(o[k].lerp(o[n], 0.3).normalized())
        pts[0], pts[-1] = pts[0] + UP * 0.2, pts[-1] + UP * 0.6
        wk._band(s, m, pts, ns, V((0, 0, 1)), 1.9, 0.4, m["iron"], stitch=False, deep=0.2)
        for a, b, o in zip(pts, pts[1:], ns):
            for u, r in ((0.24, 0.36), (0.78, 0.5)):
                s.stud(a.lerp(b, u) + o * 0.4, o, m["raw"], r, 0.8 * r, 6 if u < 0.5 else 8)
    k = 8          # the works' number on the upper belt, left of the middle: strokes of a broad brush, lying on the belt's two faces
    lift = lambda v: 0.08 + (1.46 * v if v < 0.5 else 0.75 + 0.97 * (v - 0.5))  # noqa: E731
    at = lambda u, v: lines[0][k].lerp(lines[0][k + 1], u).lerp(lines[1][k].lerp(lines[1][k + 1], u), v) + outs[0][k].lerp(outs[0][k + 1], u) * lift(v)  # noqa: E731
    for u0, u1, v0, v1 in ((-0.35, -0.06, 0.16, 0.88), (0.22, 0.50, 0.12, 0.86), (0.80, 1.08, 0.18, 0.91), (-0.22, 1.02, 0.97, 1.09)):
        s.new(wk._rng.uniform(0.9, 1.0))
        rows = []
        for v in [v0] + [0.5] * (v0 < 0.5 < v1) + [v1]:
            j = wk._rng.uniform(-0.02, 0.02)
            rows.append(s.add([at(u + j, v) for u in (u0, u1)], 0.95, wk._rng.uniform(0, 0.3)))
        for a, b in zip(rows, rows[1:]):
            s.face((a[0], b[0], b[1], a[1]), m["mark"])
    parts.append(s.build())
    parts += bent("gorgettrim", m, [p + n * 0.25 for p, n in zip(round_front(12.9, 16.0, 26.6, 1.9), outs[0])], "S", (0, 1, 0))
    for e in (-1, 1):
        parts += beam(f"brow{e}", m, (e * 11.7, FLOOR - 0.8, 16.8), (e * 11.9, 8.8, 16.4), "S", up=(1, 0, 0), ends="none")
        parts += beam(f"slit{e}", m, (e * 8.9, -2.0, 23.4), (e * 9.1, 10.0, 23.6), "S", up=(1, 0, 0), ends="none")
    parts += beam("dash", m, (-11.6, -1.2, 21.4), (11.6, -1.2, 21.4), "M")
    return parts


def dial(s, m, u, v, r, turn):
    """An instrument: a rim, a pale face, its needle."""
    s.new(1.0)
    ring = lambda k, w, d=1.0: s.add([(u + r * k * math.cos(a), v + r * k * math.sin(a), w) for a in (math.tau * i / 10 for i in range(10))], d)  # noqa: E731
    a, b, c, d = ring(1.18, 0.5), ring(1.12, 1.0), ring(0.92, 1.0), ring(0.9, 0.8, 0.9)
    s.loft(a, b, m["iron"])
    s.loft(b, c, m["raw"], 1.1)
    s.loft(c, d, m["iron"], 0.8)
    s.cap(d, m["mark"], 1.3)
    x, y = math.cos(turn), math.sin(turn)
    s.face(s.add([(u - x * 0.3 * r - y * 0.1 * r, v - y * 0.3 * r + x * 0.1 * r, 0.84), (u - x * 0.3 * r + y * 0.1 * r, v - y * 0.3 * r - x * 0.1 * r, 0.84), (u + x * 0.78 * r, v + y * 0.78 * r, 0.84)]), m["hole"], 0.6)


def instruments(m):
    """The board before the pilots: a plank in an iron frame on the dash with two big dials, four small ones and a row of switches, a lever a pilot beside
    their seats, two pedals each."""
    f = Frame((0, 0.9, 20.9), (0, 0.42, -1.0))
    s = Shape("board", f)
    s.new(1.0)
    s.bar(V((-7.9, 0, 0.2)), V((7.9, 0, 0.2)), Vector((0, 1.95, 0)), Vector((0, 0, 0.3)), m["wood"])
    for v in (-1.95, 1.95):
        s.bar(V((-8.3, v, 0.3)), V((8.3, v, 0.3)), Vector((0, 0.3, 0)), Vector((0, 0, 0.5)), m["frame"])
    for u, v, r, turn in ((-1.7, 0.25, 1.2, 2.2), (1.7, 0.25, 1.2, 0.9), (-4.4, 0.55, 0.8, 2.7), (4.4, 0.55, 0.8, 1.7), (-6.5, 0.55, 0.8, 0.6), (6.5, 0.55, 0.8, 2.4)):
        dial(s, m, u, v, r, turn)
    for i in range(6):
        u = (-7.2 + i * 1.0) if i < 3 else (5.2 + (i - 3) * 1.0)
        s.stud(V((u, -1.05, 0.5)), Vector((0, 0, 1)), m["raw"], 0.22, 0.5)
    parts = [s.build()]
    for e in (-1, 1):
        parts += beam(f"boardleg{e}", m, (e * 7.2, -1.4, 21.6), (e * 7.2, 1.0, 21.3), 0.9, up=(1, 0, 0), ends="none")
    s = Shape("levers")
    for x, y, z in PILOTS:
        w = 1 if x < 0 else -1          # between the seats
        a, b = V((x + w * 3.5, y + 0.2, z - 1.0)), V((x + w * 3.7, y + 7.6, z + 4.0))
        rod(s, a, b, 0.32, m["raw"], 6)
        parts += grip(f"lever{w}", m, a.lerp(b, 0.72), a.lerp(b, 1.04), 0.55, 3)
        for u in (-1.35, 1.35):
            s.new(1.0)
            s.bar(V((x + u, y + 0.1, z + 9.0)), V((x + u, y + 2.3, z + 8.0)), Vector((0.75, 0, 0)), Vector((0, 0.12, 0.26)), m["iron"])
    parts.append(s.build())
    return parts


def cabin(m):
    parts = instruments(m)
    for i, at in enumerate(PILOTS):
        parts += seat(f"pilot{i}", m, at) + wheel(f"wheel{i}", m, at, 21.4)
    for i, at in enumerate(BENCH):
        parts += seat(f"bench{i}", m, at, width=5.8)
    parts += wall("backwall", m, (-11.4, FLOOR, -13.9), (11.4, FLOOR, -13.9), 13, "plain", out=(0, 0, 1), mat="other", ties=2)
    parts += drum("fuel", m, (0, -6.4, -20.4), (1, 0, 0), 3.7, 19)
    return parts


def curtains(m):
    """A hide curtain rolled up under the back's edge over either way in, tied to the rail: let down against the sand."""
    parts = []
    for e in (-1, 1):
        pts = [V((e * x, y, z)) for x, y, z in ((13.0, 5.5, 0.4), (12.9, 5.3, -1.8), (12.8, 5.2, -4.4), (12.6, 4.8, -6.6))]
        s, n = Shape(f"curtain{e}"), 8
        s.new(1.0)
        rings = []
        for u, k in ((0.0, 0.8), (0.06, 1.0), (0.22, 0.98), (0.36, 0.8), (0.5, 1.04), (0.64, 0.82), (0.8, 1.0), (0.94, 0.96), (1.0, 0.78)):
            p = wk._along(pts, u * wk._length(pts))
            r = 0.98 * k * wk._rng.uniform(0.96, 1.05)
            ring = s.add([p + V((r * math.cos(q), r * 1.05 * math.sin(q), 0)) for q in (math.tau * i / n for i in range(n))], 1.0 if k > 0.9 else 0.7)
            for i, q in enumerate(ring):
                s.uv[q] = (u * 10, 0.7 * i)
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            s.loft(b, a, m["hide"], [wk._rng.uniform(0.85, 1.1) for _ in range(n)])
        s.cap(rings[0], m["hide"], 0.6)
        s.cap(rings[-1], m["hide"], 0.6, back=True)
        for u in (0.36, 0.64):
            c = wk._along(pts, u * wk._length(pts))
            loop = [V((math.cos(q), 1.5 * math.sin(q) + 0.45, 0)) * 0.95 for q in (math.tau * i / 8 for i in range(8))]
            wk._band(s, m, [c + o for o in loop], [o.normalized() for o in loop], V((0, 0, 1)), 0.55, 0.14, m["cord"], stitch=False, closed=True)
        parts.append(s.build())
    return parts


# --- the tail's end -------------------------------------------------------------------------------------------------------------------------

def feather(s, m, root, along, out, length, w0, w1, mat, thick=0.7):
    """A board of the fan: narrow at its root, broad and blunt at its end, bevelled on both faces."""
    along, out = along.normalized(), out.normalized()
    right = along.cross(out).normalized()
    s.new(wk._rng.uniform(0.86, 1.06))
    j = lambda d: wk._rng.uniform(-d, d)  # noqa: E731
    h0, h1 = w0 / 2, w1 / 2
    pts = [(h0, 0.0), (0.96 * h1, length - 0.62 * w1), (h1, length - 0.32 * w1), (0.62 * h1, length - 0.04 * w1), (-0.62 * h1, length - 0.04 * w1), (-h1, length - 0.32 * w1), (-0.96 * h1, length - 0.62 * w1), (-h0, 0.0)]
    pts = [(u + j(0.05), v + (j(0.06) if v else 0)) for u, v in pts]
    n = len(pts)
    rim = s.add([root + right * u + along * v for u, v in pts], 0.9, 0.3)
    faces = []
    for e in (1, -1):
        faces.append(s.add([root + right * (u - math.copysign(min(0.25, abs(u)), u)) + along * (v - (0.25 if v else 0)) + out * (e * thick / 2) for u, v in pts], 0.97))
    for q, uv in ((rim, 0.3), (faces[0], 0.0), (faces[1], 0.0)):
        for i, (u, v) in zip(q, pts):
            s.uv[i] = (u + uv, v)
            s.rust[i] = wk._rng.uniform(0.2, 0.7) if v < 0.2 * length else wk._rng.uniform(0.0, 0.3)
    worn = wk._worn(n, 0.4)
    mat = wk._mat(m, mat)
    for k in range(n):
        q = (k + 1) % n
        c = m["edge"] if worn[k] else mat
        s.face((rim[k], rim[q], faces[0][q], faces[0][k]), c, 1.1)
        s.face((rim[q], rim[k], faces[1][k], faces[1][q]), c, 1.0)
    s.cap(faces[0], mat)
    s.cap(faces[1], mat, back=True)


FAN = [(3, 13.5), (19, 15.5), (35, 16.8), (51, 17.2), (67, 16.8), (83, 15.6), (98, 13.8)]        # its boards' angles over the way back, their lengths


def fan(m, bone):
    """The fan of boards round the tail rotor's shaft, its gear in the tail's last belt: they are bolted to an iron quadrant and laced to each other."""
    y, z = TAIL_HUB[1:]
    parts = bent("tailbar", m, [(0, 4.0, -66), (0, 6.2, -74), (0, 9.4, -81), (0, y, z), (0, y + 2.2, z - 2.2)], 2.6, (1, 0, 0))
    way = lambda a: Vector((0, math.sin(math.radians(a)), -math.cos(math.radians(a))))  # noqa: E731
    s, right = Shape("fan"), Vector((-1, 0, 0))
    for i, (a, length) in enumerate(FAN):
        feather(s, bone, V((-0.5 + 0.18 * (i % 2) + 0.07 * (i == 4), y, z)) + way(a) * 1.8, way(a), right, length - 1.8, 1.8, 4.5, "other" if i == 4 else "paint")
    for (a, l0), (b, l1) in zip(FAN, FAN[1:]):          # laced, on both faces
        d = way((a + b) / 2)
        r = 0.74 * min(l0, l1) + 0.4
        for e in (-1, 1):
            wk._cross(s, V((-0.42 + e * 0.46, y, z)) + d * r, d.cross(Vector((e, 0, 0))).normalized(), d, Vector((e, 0, 0)), m["cord"], 1.05)
    parts.append(s.build())
    for e in (-1, 1):
        x = -0.42 + e * 0.62
        parts += bent(f"quadrant{e}", m, [V((x, y, z)) + way(a) * 8.0 for a in range(-4, 109, 8)], 1.25, (1, 0, 0), "iron", (False, False), 0.7)
        t = Shape(f"quadpins{e}")
        for a, _ in FAN:
            t.stud(V((x + e * 0.62, y, z)) + way(a) * 8.0, Vector((e, 0, 0)), m["raw"], 0.42, 0.35)
        parts.append(t.build())
    parts += node("fanplate", m, (-1.6, y, z), 3.4, (-1, 0, 0), (0, 1, 0))
    parts += node("fanplate2", m, (1.0, y, z), 3.4, (1, 0, 0), (0, 1, 0), wedge=False)
    parts += beam("tailshaft", m, (-1.0, y, z), (TAIL_HUB[0] - 0.6, y, z), 1.7, up=(0, 1, 0), ends="none", mat="raw")
    return parts


SKID = ((0, 3.6, -66.4), (0, 1.7, -71.0), (0, 0.6, -76.4), (0, 0.5, -82.0), (0, 1.7, -86.0))


def tail_skid(m):
    """The skid under the tail: what touches first when the nose comes up too far, before the tail rotor does."""
    parts = bent("skid", m, SKID, 1.9, (1, 0, 0))
    parts += beam("skidstay", m, (0, 0.4, -80.4), (0, 8.0, -79.6), 1.4, up=(1, 0, 0)) + node("skidfoot", m, (0, 1.4, -80.3), 1.6, (0, 1, 0), (0, 0, 1), wedge=False)
    s = Shape("skidirons")
    for z, y in ((-67.0, 3.4), (-69.6, 2.4)):
        s.new(1.0)
        s.bar(V((0, y - 1.2, z)), V((0, y + 1.6, z)), Vector((1.35, 0, 0)), Vector((0, 0, 0.55)), m["iron"])
    parts.append(s.build())
    return parts


# --- the rotors -----------------------------------------------------------------------------------------------------------------------------

FOIL = ((-0.50, 0.46), (-0.485, 0.76), (-0.43, 0.94), (-0.27, 1.0), (0.08, 0.74), (0.46, 0.32), (0.50, 0.18), (0.45, 0.05), (-0.10, 0.0), (-0.42, 0.05), (-0.485, 0.20))


def blade(name, m, d, up, r0, r1, chord, thick, mat, tip="accent", band=None):
    """A rotor's blade along d from r0 to r1 about the origin: a forged one with a thick round edge ahead (it turns from +z towards +x about its axis up, so
    the side up x d leads) that thins out to a worn edge behind, a doubled root with four bolts and a slanting painted tip; band: from where to where along
    it a second stripe is painted."""
    d, up = d.normalized(), up.normalized()
    back_ = d.cross(up).normalized()
    s, colour = Shape(name), wk._mat(m, mat)
    s.new(1.0)
    n = max(4, round((r1 - r0) / 9))
    rows = [(r0 + (r1 - r0 - 0.62 * chord) * i / n, 0.86 + 0.14 * min(1.0, 5 * i / n)) for i in range(n + 1)]
    first = n - max(1, round(0.12 * n))
    if band:
        rows = sorted([r for r in rows if not band[0] - 2 < r[0] < band[1] + 2] + [(r, 1.0) for r in band])
        first = len(rows) - 2
    rings = []
    for r, k in rows:
        j = wk._rng.uniform(-0.05, 0.05)
        ring = s.add([d * r + back_ * (u * chord * k) + up * (w * thick + (j if 1 < i < 5 else 0)) for i, (u, w) in enumerate(FOIL)])
        for q, (u, w) in zip(ring, FOIL):
            s.uv[q] = (0.42 * r, 0.8 * u * chord)
        rings.append(ring)
    end = rows[-1][0]
    ring = s.add([d * (end + 0.62 * chord * (0.5 - u) + 0.1) + back_ * (u * chord) + up * (w * thick) for u, w in FOIL])
    for q, (u, w) in zip(ring, FOIL):
        s.uv[q] = (0.42 * (end + 0.5 * chord), 0.8 * u * chord)
    rings.append(ring)
    ahead = {0, 1, 9, 10}          # the round edge is worn to the steel, and so is the thin one
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        base = wk._mat(m, tip) if tip and (i >= first or band and i < len(rows) and rows[i][0] == band[0]) else colour
        s.loft(a, b, [m["edge"] if k in (5, 6) or (k in ahead and i < first) else base for k in range(len(FOIL))])
    s.cap(rings[0], colour, back=True)
    s.cap(s.add([s.v[i] for i in rings[-1]]), m["raw"])
    return s, back_


def main_blade(name, m, d, up, radius, chord, mat, band=None):
    """A main blade with its root: the pin it flaps on, a grip bound with cord, the guard plate, the doubled root."""
    s, back_ = blade(name, m, d, up, 10.2, radius, chord, 0.95, mat, band=band)
    d, up = d.normalized(), up.normalized()
    for lo, hi, w, o in ((10.0, 18.6, 0.62, 0.92), (10.0, 14.6, 0.44, 1.2)):
        slab(s, d * ((lo + hi) / 2) - back_ * (0.10 * chord) + up * o, d, back_ if d.cross(back_).dot(up) > 0 else -back_, hi - lo, w * chord, 0.3, m["iron"], m["edge"])
    for r in (12.0, 16.8):
        for u in (-0.26, 0.10):
            s.stud(d * r + back_ * (u * chord) + up * (1.5 if r < 14 else 1.22), up, m["raw"], 0.4, 0.4)
    parts = [s.build()]
    mid = up * 0.42
    parts += beam(f"{name}tang", m, d * 4.0 + mid, d * 11.0 + mid, 2.5, up=up, ends="none", mat="iron")
    parts += grip(f"{name}grip", m, d * 5.7 + mid, d * 9.5 + mid, 1.62, 4)
    parts += node(f"{name}guard", m, d * 9.9 + mid, 2.05, d, up, wedge=False)
    s = Shape(f"{name}pin")
    a = d * 4.1 + mid
    rod(s, a - back_ * 2.3, a + back_ * 2.3, 0.62, m["raw"], 8)
    for e in (-1, 1):          # the yoke's two cheeks
        s.new(1.0)
        s.bar(d * 1.6 + mid + back_ * (e * 1.5), d * 5.2 + mid + back_ * (e * 1.5), back_ * 0.42, up * 1.15, m["iron"], 1.0, 0.8)
    horn = d * 5.4 + mid - back_ * 3.0
    s.bar(d * 5.6 + mid - back_ * 1.0, horn - back_ * 0.2, d * 0.5, up * 0.4, m["iron"])          # the horn that turns the blade, and its rod from the ring below
    ring = d * 2.3 - back_ * 2.2 - UP * 2.4
    rod(s, ring, horn + up * 0.5, 0.33, m["raw"], 6)
    rod(s, ring - back_ * 0.7, ring + back_ * 0.4, 0.55, m["iron"], 6)
    parts.append(s.build())
    return parts


REST = 72.0          # where the blades stand at rest: degrees from ahead to the left


def rotor(m, radius, chord, band=None):
    """The main rotor about its hub: the mast's end, the ring that tilts for the pilot, the boss and two long forged blades (band: blade's)."""
    s = Shape("boss", Frame((0, -4.2, 0), (0, 1, 0), (0, 0, 1)))
    wk._turned(s, [(0.0, 1.7), (3.0, 1.7)], m["raw"], 10)
    wk._turned(s, [(1.35, 2.5), (1.5, 3.1), (2.2, 3.1), (2.35, 2.5)], [m["iron"], m["edge"], m["iron"]], 12)
    wk._turned(s, [(2.9, 2.2), (3.3, 2.7), (5.4, 2.7), (5.9, 2.1)], [m["iron"], m["iron"], m["edge"]], 12)
    wk._turned(s, [(5.8, 1.35), (6.9, 1.2)], m["raw"], 6)
    parts = [s.build()]
    for i in range(2):
        a, rise = math.radians(REST + 180 * i), math.tan(math.radians(2.2))
        d = Vector((math.sin(a), rise, math.cos(a)))
        up = (UP - d * d.dot(UP) / d.length_squared).normalized()
        parts += main_blade(f"blade{i}", m, d, up, radius, chord, "paint", band)
    return parts


def tail_rotor(m):
    parts = []
    s = Shape("tailboss", Frame((-0.6, 0, 0), (1, 0, 0), (0, 1, 0)))
    wk._turned(s, [(0.0, 1.3), (1.3, 1.3), (1.7, 0.8), (2.1, 0.7)], [m["iron"], m["edge"], m["raw"]], 10)
    parts.append(s.build())
    for i in range(2):
        a = math.radians(-38 + 180 * i)
        d, up = Vector((0, math.sin(a), -math.cos(a))), Vector((1, 0, 0))
        s, _ = blade(f"tb{i}", m, d, up, 2.4, TAIL_RADIUS, 2.8, 0.55, "paint")
        parts.append(s.build())
        parts += beam(f"tbroot{i}", m, d * 0.6 + up * 0.2, d * 3.4 + up * 0.2, 1.3, up=up, ends="none", mat="iron")
    return parts


def main():
    reset()
    seed(5)
    m, bone = palette()
    side = dict(m, paint=m["other"])
    body = back(m, bone) + hinges(m) + ribs(m) + visor_arms(m) + inside(m) + belly(m) + lid(m) + crest(m) + shaft(m)
    body += frame(m) + rails(m) + flanks(side, bone) + gorget(m) + cabin(m) + curtains(m) + fan(m, bone) + tail_skid(m)
    body += lamp("lamp", m, LAMP, (0, -0.35, 1), 3.0, 0.8, down=(1, -0.1, -0.5))
    rotors = {"rotor": rotor(m, RADIUS, 6.4), "tailrotor": tail_rotor(m)}
    seed(6)
    body += lashing_rings(m)
    prefix = "madbeep_shrimp_shrimp_"
    used = finish("body", body, f"{OUT}/meshes/madbeep_shrimp_body.mesh", prefix)
    for name, parts in rotors.items():
        used += finish(name, parts, f"{OUT}/meshes/madbeep_shrimp_{name}.mesh", prefix, low=-60, high=-50)
    seed(7)
    used += finish("rotor_long", rotor(m, LONG_RADIUS, 6.4, band=(51.5, 55.5)), f"{OUT}/meshes/madbeep_shrimp_rotor_long.mesh", prefix, low=-60, high=-50)
    for name, (dice, make) in fits(m, bone).items():
        seed(dice)
        used += finish(name, make(), f"{OUT}/meshes/madbeep_shrimp_{name}.mesh", prefix)
    write_tiled_materials(f"{OUT}/materials/madbeep_shrimp_shrimp.material", prefix, used, OUT)
    if PICTURE:          # its blades nearly along it, as far across as its runners
        made = bpy.data.objects
        picture([made["body"]], PICTURE, [placed(made["rotor"], HUB, (0, 0, math.radians(11 - REST))), placed(made["tailrotor"], TAIL_HUB)])


main()
