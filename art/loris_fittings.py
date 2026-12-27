"""What goes onto the Loris (build_loris.py): its four bodies and its two stages of armour, and the irons it and they are all made of.

Each body is a skid, as drillers haul their gear: two runners that lie on the frame's rails, cross beams with lashing rings, a floor of gratings, a pipe
across its tail to drag it by. Parts come from rigkit.py.

Drawn in the vehicle's space (units of 10 cm; x across, +x the left, y up, z forward): the rails' tops are at TOP, a body's floor at DECK, from FORE to AFT.
Seats, gunners and their guns' feet stand in src/MadBeep/Vehicles/Loris.cs as well.
"""
import math

from mathutils import noise

from rigkit import *  # noqa: F401,F403
from rigkit import RNG, _angle, _corrugated, _flat, _handwheel, _off  # noqa: F401

SIDES = (1, -1)
UP, LEFT, AHEAD = V((0, 1, 0)), V((1, 0, 0)), V((0, 0, 1))
# The frame's rails: their middles across and their top; how low they lie ahead of the crew.
RAIL_X, TOP, LOW = 4.7, 3.0, 0.38
# The tall tank: its foot, its radius, its wall's height; the winch house's sides, its legs' height.
TANK, TANK_R, TANK_H = V((6.35, TOP - 0.04, 7.0)), 5.8, 17.4
HX0, HX1, HZ0, HZ1, HOUSE = -12.2, -5.7, 3.1, 11.2, 13.4
# The crew's floor; the awning's hinge (its sheets' underside there), the way along it and out of it: it rises by 8 degrees.
FLOOR, HINGE = 4.0, V((0, 17.4, 13.6))
AWNING, AWNING_OUT = V((0, math.sin(math.radians(8)), math.cos(math.radians(8)))), V((0, math.cos(math.radians(8)), -math.sin(math.radians(8))))
# The armoured front before the crew: its foot over the dash, the way up it to the awning's edge and out of it.
FRONT, FRONT_UP, FRONT_OUT = V((0, 8.9, 26.75)), V((0, 0.929, -0.3705)), V((0, 0.3705, 0.929))
# A body: its floor, its ends (ahead it keeps clear of the flare's foot and the tank's sight glass), half its width, its cross beams (clear of the rear
# tyres, which spring up between two of them).
DECK, FORE, AFT, HALF = 5.5, -0.7, -38.8, 11.6
BEAMS = (-2.4, -10.2, -18.6, -30.4, -37.2)
# The benches: the riders' points across and along, facing out (Loris.cs has the same).
BENCH_X, BENCH_Z = 3.9, (-5.9, -12.2, -19.0, -25.3)
# The guns: where each one's foot stands along the bed and the floor of its gunner (Loris.cs has the same: the foot GUN_UP over the floor, the gunner's
# point 3.5 out of it the way it faces). The front one faces ahead, high enough to shoot over the vehicle and to swing over the other, which faces back.
GUNS, GUN_UP = ((-12.0, 11.0), (-29.2, DECK)), 8.3


# --- irons ----------------------------------------------------------------------------------------------------------------------------------

def ibeam(x, points, h, w, mat, across=LEFT, tf=0.42, tw=0.36, caps=(True, True), tone=1.0):
    """An I-beam through points (the middle of its top), h high, w its flanges' width along across; its sections stay upright."""
    across, line = V(across), [V(points[0])]
    for a, b in zip(points, points[1:]):
        a, b = V(a), V(b)
        n = max(1, round((b - a).length / 11))
        line += [a.lerp(b, (i + 1) / n) for i in range(n)]
    shape = [(-w / 2, 0), (w / 2, 0), (w / 2, -tf), (tw / 2, -tf), (tw / 2, tf - h), (w / 2, tf - h), (w / 2, -h), (-w / 2, -h), (-w / 2, tf - h), (-tw / 2, tf - h), (-tw / 2, -tf), (-w / 2, -tf)]
    x.loft([[p + across * u + UP * v for u, v in shape] for p in line], mat, caps, tones=[_off(0.1) * tone for _ in line], points=[1.3, 1.3, 1.1, 0.72, 0.72, 1.15, 1.2, 1.2, 1.15, 0.72, 0.72, 1.1])


def plate(x, shape, n, thick, mat, bolts=(), nut=None, tone=1.0, r=0.34):
    """A flat plate from its corners (game points in a plane), thick towards n on both sides, a bolt at each of bolts on the face towards n."""
    n, shape = V(n).normalized(), [V(p) for p in shape]
    x.loft([[p + n * w for p in shape] for w in (-thick / 2, thick / 2)], mat, points=[1.2] * len(shape), shade=tone)
    for p in bolts:
        x.rivet(V(p) + n * thick / 2, n, nut or mat, r, 1.6)


def saltire(x, a, b, c, d, n, w, t, mat, lift=0.0):
    """The big X of two flat bars from a to b and from c to d on a face of normal n, crossing with a gap."""
    n = V(n)
    _flat(x, a, b, n, w, t, lift, mat)
    _flat(x, c, d, n, w, t, lift - t - 0.12, mat)


def trodden(parts, k):
    """The parts with their iron darker by k where it looks up: greasy from the boots and the bodies dragged over it, and not the lightest thing under
    the sun."""
    for ob in parts:
        tone = ob.data.attributes["tone"].data
        for face in ob.data.polygons:
            if face.normal.z > 0.8 and ob.data.materials[face.material_index].name.startswith("Frame"):
                for i in face.loop_indices:
                    tone[i].vector = tone[i].vector * k
    return parts


def worn(parts, k):
    """The parts lighter by k all over (drums stand close together, and their hollows came out black)."""
    for ob in parts:
        for c in ob.data.attributes["tone"].data:
            c.vector = c.vector * k
    return parts


def ring(x, m, at, out, r=0.7):
    """A lashing ring hanging at at from a face that looks to out."""
    at, out = V(at), V(out)
    along = out.cross(UP)
    line = [at + out * 0.2 - UP * (0.55 + math.sin(t) * r) + along * math.cos(t) * r for t in (math.tau * i / 8 for i in range(8))]
    x.pipe(line + line[:1], 0.16, m["raw"], 5, 0.2, 1, (False, False))


def grid(x, f, w, h, m, pitch=1.35, tone=1.0):
    """A grating standing on a frame (the middle of its back): bars upright in a frame of flat iron, one bar across them."""
    n = max(2, round((w - 1.0) / pitch))
    for i in range(n):
        x.box(f, 0.44, h - 0.8, 0.5, m["deck"], 0.0, (False, True), u=-w / 2 + 0.5 + (w - 1.0) * (i + 0.5) / n, z=0.12, tone=tone * _off(0.12))
    x.box(f, w - 0.8, 0.5, 0.2, m["deck"], 0.0, (True, True), tone=tone * 0.85)
    for v in (-1, 1):
        x.box(f, w, 0.65, 0.75, m["frame"], 0.0, v=v * (h / 2 - 0.32), tone=tone * 1.15)
        x.box(f, 0.65, h - 1.3, 0.75, m["frame"], 0.0, u=v * (w / 2 - 0.32), tone=tone * 1.1)


def crate(x, m, at, w, h, d, turn=0.0, tone=1.0):
    """A wooden crate on the middle of its foot, w wide, h high, d along, turned by degrees: boards, corner battens, a lid, two straps of flat iron."""
    a = math.radians(turn)
    f = Frame(at, UP, (math.sin(a), 0, math.cos(a)))
    x.box(f, w - 0.3, d - 0.3, h, m["wood"], 0.0, tone=0.8 * tone)
    for u in SIDES:
        for v in SIDES:
            x.box(f, 1.0, 1.0, h, m["wood"], 0.0, u=u * (w / 2 - 0.45), v=v * (d / 2 - 0.45), tone=1.05 * tone)
    x.box(f, w + 0.2, d + 0.2, 0.5, m["wood"], 0.12, z=h, tone=1.1 * tone)
    for v in SIDES:
        x.box(f, w + 0.35, 0.6, h + 0.62, m["frame"], 0.0, v=v * d * 0.26, tone=1.0)


# --- the bodies -----------------------------------------------------------------------------------------------------------------------------

def skid(m, floor=True, other=()):
    """What every body stands on; other: its floor's (column, row) closed with a plate instead of a grating."""
    x, iron = Mould("skid"), m["beam"]
    for s in SIDES:
        ibeam(x, [(s * RAIL_X, 4.44, AFT + 0.3), (s * RAIL_X, 4.44, FORE - 0.3)], 1.4, 1.8, iron)
    for z in BEAMS:
        ibeam(x, [(-HALF + 0.1, 4.47, z), (HALF - 0.1, 4.47, z)], 1.32, 1.5, iron, AHEAD)
        for s in SIDES:
            x.box(Frame((s * (HALF - 0.12), 3.8, z), (s, 0, 0)), 1.9, 1.45, 0.45, m["iron"], 0.12)
            ring(x, m, (s * (HALF + 0.35), 3.95, z), (s, 0, 0))
    y, z = 3.8, AFT - 0.35
    x.turned((-HALF, y, z), "+x", [(0, 0.55), (0, 1.0), (1.7, 1.0), (1.9, 0.78), (2 * HALF - 1.9, 0.78), (2 * HALF - 1.7, 1.0), (2 * HALF, 1.0), (2 * HALF, 0.55)], m["lead"], 10, tones=[0.4, 1.1, 1.1, 0.95, 0.95, 1.1, 1.1, 0.4])
    for s in SIDES:                                                          # the runners' ends take it between two cheeks
        for w in (-0.75, 0.75):
            x.box(Frame((s * RAIL_X + w, y + 0.22, z + 0.2), (1, 0, 0)), 2.4, 1.86, 0.36, iron, 0.0, z=-0.18, tone=1.1)
    parts = [x.done()]
    if floor:
        parts += deck("floor", m, -HALF, HALF, AFT, FORE, DECK, beams=None, other=other)
    return trodden(parts, 0.75)


def tanker(m):
    """The fuel tank: a fat pale vessel on three saddles between two gangways, a ladder to its manhole and its filler, two taps at its tail, the hose of one
    coiled on the right gangway. Its shell takes up 4,770 l (14.4 units through, 24 long and its two ends): what it holds is LorisTankerLitres in
    src/MadBeep/Components/Attachments.cs."""
    r, y, z0, z1 = 7.2, 12.55, -30.4, -6.6
    parts = skid(m, False)
    for s in SIDES:
        parts += deck(f"walk{s}", m, *sorted((s * 8.2, s * HALF)), AFT, FORE, DECK, beams=None)
    parts += grating("landing", m, -8.1, 8.1, AFT, -35.3, DECK, along="x")
    parts += vessel("vessel", m, (0, y, z0), (0, y, z1), r, hoops=2, saddles=3, hatch=0.66, runs=6, foot=0.46)
    hatch = z0 + (z1 - z0) * 0.66
    # The ladder on its left side, its hand rails bent over onto the vessel's back.
    parts += ladder("climb", m, (8.7, DECK - 0.1, hatch), (7.9, 17.4, hatch), 3.8, out="+x")
    x = Mould("hands")
    for w in (-2.1, 2.1):
        x.pipe([(7.95, 16.6, hatch + w), (7.75, 19.2, hatch + w), (4.6, 21.4, hatch + w), (2.7, 21.6, hatch + w), (2.7, 18.8, hatch + w)], 0.27, m["frame"], 6, 1.6, 2, tones=[1.1, 1.3])
        x.bar((7.95, 16.9, hatch + w), (5.3, 16.9, hatch + w), 0.5, 0.35, m["frame"])
    # The filler behind the manhole: a neck with a lid screwed down by a wheel.
    at = V((0, y + r - 0.4, hatch - 6.2))
    x.turned(at, UP, [(0, 1.25), (0.7, 1.1), (1.7, 1.1)], m["lead"], 10, tones=[0.7, 1.0, 1.1])
    x.flange(at + UP * 2.0, UP, 1.1, m["flange"], 10, blind=True)
    x.turned(at + UP * 2.2, UP, [(0, 0.32), (1.0, 0.32)], m["raw"], 6)
    _handwheel(x, m, at + UP * 3.1, UP, 1.45, 0.26, 0.15)
    parts.append(x.done())
    # The taps, low in the tail's end; the left one closed by a lid, the hose on the right one.
    for s in SIDES:
        parts += pipe(f"outlet{s}", m, [(s * 3.3, 8.6, -32.4), (s * 3.3, 8.6, -34.2)], 0.8, ())
        parts += valve(f"tap{s}", m, (s * 3.3, 8.6, -35.9), "+z", 0.8, stem=0.5)
    x = Mould("lid")
    x.turned((3.3, 8.6, -37.7), "-z", [(0, 1.5), (0.7, 1.5), (0.8, 1.3)], m["iron"], 8, tones=[0.8, 1.1, 1.2])
    parts.append(x.done())
    line = [(-3.3, 8.6, -38.3), (-3.6, 8.2, -40.0), (-6.6, 6.6, -40.0), (-9.4, 6.4, -37.4)]
    for i in range(18):                                                      # two and a half turns, each on the one before
        a = math.tau * (i / 7 - 0.25)
        line.append((-9.7 + 1.15 * math.cos(a), 6.35 + 0.08 * i, -22.5 + 8.5 * math.sin(a)))
    parts += hose("hose", m, line, 0.62)
    return parts


def heap(m, z0, z1, line, seed):
    """Goods under a tarpaulin from z0 to z1: line is its outline across at its fullest, from the left foot over the top to the right one; its ends slope
    in, the cloth sinks between what stands under it. Three ropes over it, down to rings on the floor's edge."""
    x, n = Mould("heap"), 9

    def at(i, k, out=0.0):
        t = i / (n - 1)
        end = min(1.0, min(t, 1 - t) * 6 + 0.55) if 0 < i < n - 1 else 0.55
        px, py = line[k]
        sag = 0.45 * math.sin(math.pi * 3 * t) ** 2
        p = V((px * (0.93 + 0.07 * end), DECK + (py - DECK) * end - (sag if py > DECK + 3 else 0), z0 + (z1 - z0) * (0.02 + 0.96 * t)))
        if 0 < k < len(line) - 1:
            p += V((0.3 * noise.noise(p * 0.31 + V((seed, 0, 0))), 0.55 * noise.noise(p * 0.27 + V((0, seed, 0))), 0.35 * noise.noise(p * 0.3)))
        c = V((0, DECK + 3, p.z))
        return p + (p - c).normalized() * out
    rings = [[at(i, k) for k in range(len(line))] for i in range(n)]
    high = max(p[1] for p in line)
    x.loft(rings, m["canvas"], tones=[_off(0.1) for _ in rings], points=[0.62 + 0.5 * (py - DECK) / (high - DECK) for _, py in line], skip=(len(line) - 1,), caps_tone=(0.8, 0.95))
    for i in (2, 4, 6):
        rope = [at(i, k, 0.14) for k in range(len(line))]
        for s, p in ((1, rope[0]), (-1, rope[-1])):
            foot = V((s * (HALF - 0.2), DECK + 0.1, p.z + 0.4))
            rope = [foot] + rope if s > 0 else rope + [foot]
        x.pipe(rope, 0.2, m["rope"], 5, 0.5, 1, tones=[0.8, 0.8])
    return [x.done()]


def cargo(m):
    """The cargo deck: gratings within a pipe rail; a heap under a tarpaulin, roped drums, drill pipes in their rack out over the tail, crates."""
    parts = skid(m, other=((1, 1), (0, 3)))
    x = Mould("rails")
    feet = (-1.5, -8.7, -15.9, -23.1, -30.3, -37.9)
    for s in SIDES:
        px = s * (HALF - 0.55)
        for z in feet:
            x.turned((px, DECK, z), UP, [(0, 0.62), (0.9, 0.62), (0.95, 0.38), (5.6, 0.38)], m["frame"], 6, tones=[0.8, 1.3, 0.95, 1.2])
        x.pipe([(px, DECK + 5.6, feet[0]), (px, DECK + 5.6, feet[-1])], 0.46, m["lead"], 7, tones=[1.0, 1.0])
        x.pipe([(px, DECK + 2.9, feet[0]), (px, DECK + 2.9, feet[-1])], 0.32, m["frame"], 6, tones=[1.2, 1.2])
    x.pipe([(HALF - 0.55, DECK + 5.6, FORE - 0.8), (-HALF + 0.55, DECK + 5.6, FORE - 0.8)], 0.46, m["lead"], 7, tones=[1.0, 1.0])
    parts.append(x.done())
    # Crates of two heights under the cloth: high on the right, low on the left.
    parts += heap(m, -14.6, -2.2, [(9.9, DECK + 0.1), (9.8, 9.6), (8.9, 10.5), (3.3, 10.9), (2.5, 11.4), (1.8, 14.3), (0.8, 15.0), (-7.6, 14.7), (-9.3, 13.9), (-9.9, DECK + 0.1)], 3.0)
    # Six drums, a rope twice round them.
    x0, x1, z0, z1 = 3.2, 8.1, -28.15, -18.25
    spots = [(px, pz) for pz in (z1, (z0 + z1) / 2, z0) for px in (x0, x1)]
    for i, (px, pz) in enumerate(spots):
        parts += barrel(f"drum{i}", m, (px, DECK, pz), 2.3, 6.6, mat=m[("lead", "paint", "ochre", "sheet", "sheet", "lead")[i]])
    worn(parts[-6:], 1.3)
    x, e = Mould("lashing"), 2.3 * 1.05 + 0.2
    for y in (2.9, 3.35):
        line = [V((c + math.cos(a) * e, DECK + y, d + math.sin(a) * e)) for c, d, q in ((x1, z1, 0), (x0, z1, 1), (x0, z0, 2), (x1, z0, 3)) for a in (math.pi / 2 * (q + i / 3) for i in range(4))]
        x.pipe(line + line[:1], 0.2, m["rope"], 5, 0.05, 1, (False, False))
    # Crates at the tail.
    crate(x, m, (7.4, DECK, -34.6), 6.4, 5.0, 6.0, 4)
    crate(x, m, (1.6, DECK, -34.9), 4.4, 3.6, 5.6, -5, 0.9)
    crate(x, m, (6.9, DECK + 5.5, -34.4), 4.6, 2.7, 4.2, 14, 1.05)
    parts.append(x.done())
    parts += rods("pipes", m, (-7.3, DECK, -16.2), (-7.3, DECK, -40.4), n=11, r=0.66)
    return parts


def benches(m):
    """The benches: two of them back to back down the middle, their riders looking out over the sides, their feet on the floor's edge behind a kick pipe;
    under the seats lockers, between the backs a rack of drill pipes; steps up to them behind the rear wheels."""
    parts = skid(m, other=((1, 4), (2, 0)))
    x, iron = Mould("benches"), m["beam"]
    z0, z1, seat_y = BENCH_Z[-1] - 3.3, BENCH_Z[0] + 3.3, DECK + 4.45
    mid, long = (z0 + z1) / 2, z1 - z0
    for s in SIDES:
        out = V((s, 0, 0))
        _corrugated(x, Frame((s * 6.9, DECK + 1.95, mid), out), long - 0.8, 3.3, m["sheet"], tone=0.95)
        for z in (z0 + 0.3, z1 - 0.3):                                       # the lockers' ends
            plate(x, [(s * 3.0, DECK, z), (s * 7.2, DECK, z), (s * 7.6, seat_y - 0.9, z), (s * 3.0, seat_y - 0.9, z)], AHEAD * (1 if z > mid else -1), 0.4, iron, [(s * 6.6, DECK + 0.7, z), (s * 6.8, seat_y - 1.6, z)], m["flange"])
        x.box(Frame((s * 5.5, seat_y - 0.9, mid), UP), 5.0, long, 0.42, m["wood"], 0.1, tone=0.95)
        x.box(Frame((s * 7.75, seat_y - 0.95, mid), out), long + 0.1, 0.8, 0.35, m["frame"], 0.0, tone=1.15)
        for z in BENCH_Z:                                                    # a cushion each, strapped down
            f = Frame((s * 5.55, seat_y - 0.5, z + 0.1), UP, out)
            x.rect(f, 5.3, 4.1, [(0, 0), (0.35, 0.1), (0.62, -0.35)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2], caps_tone=(1, 1.1))
            for u in (-1.5, 1.5):
                x.box(f, 0.5, 4.4, 0.7, m["leather"], 0.0, (False, True), u=u, tone=0.9)
        # The back: two boards on the posts, leaning a little.
        for y, k in ((seat_y + 1.8, 0.0), (seat_y + 4.7, 0.16)):
            f = Frame((s * (BENCH_X - 0.95 - k), y, mid), out + UP * 0.06)
            x.box(f, long, 2.3, 0.42, m["wood"], 0.1, tone=_off(0.12))
        x.pipe([(s * (HALF + 0.15), DECK + 1.1, z0 - 0.4), (s * (HALF + 0.15), DECK + 1.1, z1 + 0.4)], 0.34, m["lead"], 7, tones=[1.0, 1.0])
        for i in range(5):
            z = z0 + 0.4 + (long - 0.8) * i / 4
            x.bar((s * (HALF - 0.4), DECK - 0.4, z), (s * (HALF + 0.15), DECK + 1.1, z), 0.55, 0.4, m["frame"], AHEAD)
        # Something to hold at the ends and between the pairs.
        for z in (z0 - 0.1, mid, z1 + 0.1):
            x.pipe([(s * 2.7, seat_y + 3.6, z), (s * 6.9, seat_y + 3.6, z), (s * 7.75, seat_y + 2.4, z), (s * 7.75, seat_y - 0.7, z)], 0.3, m["lead"], 7, 1.4, 2, tones=[1.05, 1.1])
        parts += ladder(f"steps{s}", m, (s * 12.2, -3.4, -33.8), (s * 11.95, DECK + 0.1, -33.8), 3.6, out=out)
    # The posts between the backs, their forks for the pipes.
    for z in (z0 + 0.5, mid - 6.4, mid + 6.4, z1 - 0.5):
        for s in SIDES:
            x.bar((s * 2.35, DECK, z), (s * 2.35, seat_y + 6.4, z), 0.7, 0.9, iron, AHEAD, tones=[0.9, 1.25])
        x.bar((-2.7, seat_y - 0.2, z), (2.7, seat_y - 0.2, z), 0.8, 0.8, iron, AHEAD)
    parts.append(x.done())
    parts += rods("pipes", m, (0, seat_y - 0.2, -2.6), (0, seat_y - 0.2, -39.6), n=5, r=0.68, rack=False)
    # At the tail what a crew takes along: a chest, a drum of water, bedrolls.
    x = Mould("gear")
    crate(x, m, (-7.0, DECK, -34.0), 5.6, 3.6, 5.2, -6)
    parts.append(x.done())
    parts += worn(barrel("water", m, (6.6, DECK, -34.6), 2.3, 6.6, mat=m["paint"]), 1.4)
    parts += roll("bedrolls", m, (-7.1, DECK + 5.2, -34.0), "+x", 5.4, 1.05) + roll("bedroll", m, (0.2, seat_y + 6.0, -9.0), "+x", 4.6, 1.0, m["canvas"])
    return parts


def stand(x, m, y0, y1, z):
    """A gun's stand from the floor at y0: a length of drill pipe in four gussets, the gun bolted onto the blind flange on its head at y1."""
    x.box(Frame((0, y0 - 0.05, z), UP), 4.6, 4.6, 0.45, m["beam"], 0.1, tone=0.9)
    x.turned((0, y0 + 0.3, z), UP, [(0, 1.0), (y1 - y0 - 0.9, 1.0)], m["lead"], 10, tones=[0.8, 1.05])
    x.flange((0, y1 - 0.34, z), UP, 1.05, m["flange"], 12, blind=True)
    for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        o = V((a, 0, b))
        q = V((0, y0 + 0.35, z))
        plate(x, [q + o * 0.9, q + o * 2.2, q + o * 2.2 + UP * 0.5, q + o * 1.2 + UP * 3.4, q + o * 0.9 + UP * 3.4], o.cross(UP), 0.4, m["beam"], tone=1.1)


def stool(x, m, floor, z):
    """The gunner's stool, its cushion's top 4.6 over the floor."""
    x.turned((0, floor, z), UP, [(0, 1.5), (0.35, 1.5), (0.4, 0.45), (3.9, 0.45)], m["frame"], 8, tones=[0.8, 1.2, 0.9, 1.0])
    f = Frame((0, floor + 3.7, z), UP)
    x.box(f, 4.3, 3.7, 0.35, m["frame"], 0.0, tone=1.1)
    x.rect(f, 4.0, 3.4, [(0.3, 0), (0.7, 0.12), (0.95, -0.35)], m["hide"], 0.8, 1, tones=[0.6, 1.05, 1.2], caps_tone=(1, 1.1))


def guns(m):
    """The gun platform: one gun high on a lattice stand behind the vehicle's pair, over which it shoots, in a rail with sheets hung in it; the other low at
    the tail, its gunner looking back over a breastwork of sheets and gratings. Boxes of rounds under the stand, drums of harpoons between the two."""
    parts = skid(m, other=((0, 3), (2, 3), (1, 1)))
    (gz0, floor0), (gz1, floor1) = GUNS
    x = Mould("guns")
    # The stand: four legs, a big X on each side, a floor of gratings, the rail round its front and half its sides.
    a, b, w = gz0 - 4.2, -2.2, 6.9
    for s in SIDES:
        out = V((s, 0, 0))
        for z, k in ((a + 0.7, -1), (b - 0.7, 1)):
            _angle(x, (s * w, DECK - 0.1, z), (s * w, floor0 - 0.9, z), out, AHEAD * k, 1.5, 0.42, m["beam"], (0.5,))
        lo, hi = DECK + 0.6, floor0 - 1.5
        saltire(x, (s * w, lo + 0.5, a + 1.7), (s * w, hi, b - 1.7), (s * w, lo + 0.5, b - 1.7), (s * w, hi, a + 1.7), out, 1.05, 0.32, m["beam"])
        for z in (a + 1.9, b - 1.9):
            for y in (lo + 0.6, hi - 0.1):
                x.rivet((s * (w + 0.33), y, z), out, m["flange"], 0.34, 1.6)
        ibeam(x, [(s * (w - 0.5), floor0 - 1.0, a), (s * (w - 0.5), floor0 - 1.0, b)], 1.1, 1.3, m["beam"])
    parts += deck("board", m, -w - 0.3, w + 0.3, a, b, floor0, beams=None, other=((1, 0),))
    high = 4.4                                                               # no more, or the gun's tail strikes it when it aims high
    line = [V((w, floor0, a + 5.2)), V((w, floor0, b - 0.3)), V((-w, floor0, b - 0.3)), V((-w, floor0, a + 5.2))]
    x.pipe([line[0], *(p + UP * high for p in line), line[3]], 0.44, m["lead"], 7, 1.8, 2, tones=[1.0, 1.0])
    for p in (line[1], line[2], line[1].lerp(line[2], 0.5)):
        x.turned(p, UP, [(0, 0.6), (0.8, 0.6), (0.85, 0.36), (high - 0.2, 0.36)], m["frame"], 6, tones=[0.8, 1.3, 0.95, 1.2])
    _corrugated(x, Frame((0, floor0 + 2.3, b - 0.05), "+z"), 2 * w - 1.6, 3.2, m["sheet"], ragged=0.35)
    for s in SIDES:
        _corrugated(x, Frame((s * (w + 0.25), floor0 + 2.3, (a + 5.2 + b) / 2 - 0.2), (s, 0, 0)), 7.2, 3.2, m["other" if s > 0 else "sheet"], ragged=0.35, tone=0.95)
    stand(x, m, floor0, floor0 + GUN_UP, gz0)
    stool(x, m, floor0, gz0 + 3.7)
    parts += ladder("up", m, (3.4, DECK - 0.1, a - 1.6), (3.4, floor0 + 0.2, a - 0.35), 3.8, out="-z")
    # The gun at the tail; the breastwork on both sides of it, a lower sheet across the tail, all below its sweep.
    stand(x, m, floor1, floor1 + GUN_UP, gz1)
    stool(x, m, floor1, gz1 - 3.7)
    for s in SIDES:
        px, out = s * (HALF - 0.5), V((s, 0, 0))
        for z in (-22.95, -30.4, -38.0):
            _angle(x, (px, DECK - 0.4, z), (px, DECK + 6.3, z), out, AHEAD * (-1 if z < -31 else 1), 1.1, 0.3, m["frame"], (0.5,))
        x.pipe([(px, DECK + 6.4, -22.8), (px, DECK + 6.4, -38.15)], 0.42, m["lead"], 7, tones=[1.0, 1.0])
        grid(x, Frame((px + s * 0.1, DECK + 3.2, -34.25), out), 6.6, 5.2, m, tone=1.0 if s > 0 else 0.95)
        _corrugated(x, Frame((px + s * 0.1, DECK + 3.1, -26.75), out), 6.9, 5.8, m["sheet" if s > 0 else "other"], ragged=0.4)
    x.pipe([(-HALF + 1.0, DECK + 4.2, -38.3), (HALF - 1.0, DECK + 4.2, -38.3)], 0.36, m["frame"], 7, tones=[1.1, 1.1])
    _corrugated(x, Frame((0, DECK + 2.1, -38.4), "-z"), 2 * HALF - 2.6, 3.9, m["sheet"], ragged=0.35)
    # The rounds: a crate and a box under the stand, a box at the rear gun, harpoons standing in a drum on either side.
    crate(x, m, (-2.6, DECK, -7.4), 5.0, 2.6, 3.6, 6)
    crate(x, m, (3.1, DECK, -9.0), 3.8, 2.0, 3.0, -9, 1.05)
    crate(x, m, (-3.4, DECK, -20.2), 3.6, 2.0, 2.8, 8, 1.05)
    for s in SIDES:
        at = V((s * 9.2, DECK, -18.9))
        for i in range(5):
            t = math.tau * i / 5 + s
            foot, head = at + V((math.cos(t) * 0.7, 0.6, math.sin(t) * 0.7)), at + V((math.cos(t) * 1.5, 6.6 + 0.25 * (i % 2), math.sin(t) * 1.5))
            x.turned(foot, head - foot, [(0, 0.2), ((head - foot).length - 1.1, 0.2), ((head - foot).length - 1.0, 0.36), ((head - foot).length, 0.04)], m["raw"], 5, tones=[0.8, 1.0, 1.2, 1.3])
        parts += worn(barrel(f"drum{s}", m, at, 2.1, 5.2, mat=m["lead" if s < 0 else "sheet"]), 1.2)
        parts += ladder(f"steps{s}", m, (s * 12.2, -3.4, -13.0), (s * 11.95, DECK + 0.1, -13.0), 3.2, out=(s, 0, 0))
    parts.append(x.done())
    return parts


BODIES = {"cargo": cargo, "seats": benches, "turrets": guns, "tanker": tanker}


# --- the armour -----------------------------------------------------------------------------------------------------------------------------

def bolted(x, m, shape, n, thick=0.36, mat=None, step=2.5, inset=0.55, tone=1.0):
    """A plate from its corners (game points in a plane, convex) with a bolt every step along its edges, on the face towards n."""
    n, shape = V(n).normalized(), [V(p) for p in shape]
    mid, spots = sum(shape, V((0, 0, 0))) / len(shape), []
    for a, b in zip(shape, shape[1:] + shape[:1]):
        k, inward = max(1, round((b - a).length / step)), n.cross(b - a).normalized()
        inward = inward if inward.dot(mid - a) > 0 else -inward
        spots += [a.lerp(b, (i + 0.5) / k) + inward * inset for i in range(k)]
    plate(x, shape, n, thick, mat or m["plate"], spots, m["flange"], tone, 0.3)


def slope(t, x=0.0, out=0.0):
    """A point of the armoured front, t up it from its foot."""
    return FRONT + LEFT * x + FRONT_UP * t + FRONT_OUT * out


def over(x, v, out=0.0):
    """A point over the awning, v along it from its hinge."""
    return HINGE + LEFT * x + AWNING * v + AWNING_OUT * out


def bent_plate(x, m, a0, a1, y0, y1, r, mat, tone=1.0):
    """A plate round the tall tank from a0 to a1 degrees (0 its left, 90 ahead), a row of bolts along its upper and lower edge."""
    n = max(2, round((a1 - a0) / 18))
    line = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    at = lambda a, y, q: V((TANK.x + math.cos(a) * q, y, TANK.z + math.sin(a) * q))
    x.loft([[at(a, y0, r), at(a, y0, r + 0.32), at(a, y1, r + 0.32), at(a, y1, r)] for a in line], mat, tones=[_off(0.05) * tone for _ in line], points=[0.9, 1.1, 1.2, 1.2])
    for a in (line[i] + (line[i + 1] - line[i]) / 2 for i in range(n)):
        for y in (y0 + 0.6, y1 - 0.6):
            x.rivet(at(a, y, (r + 0.32) * math.cos((line[1] - line[0]) / 2)), (math.cos(a), 0, math.sin(a)), m["flange"], 0.32, 1.5)


def plates(m):
    """The second stage: bolted plates that close the crew in between the dash and the awning, with slits to see through and a door on either side; plates
    on the awning, beside the engine, before the cooler, round the tall tank up to its belt, over the lying one, ahead of the rear wheels. Between the
    A-frame's legs one still looks through."""
    x, iron, slit = Mould("front"), m["frame"], (4.75, 6.4)
    for x0, x1 in ((-9.6, -3.1), (-2.95, 2.95), (3.1, 9.2)):
        for t0, t1 in ((-0.1, slit[0]), (slit[1], 10.0)):
            bolted(x, m, [slope(t0, x0), slope(t0, x1), slope(t1, x1), slope(t1, x0)], FRONT_OUT)
        for t in (slit[0] - 0.1, slit[1] + 0.1):                             # the slit's lips
            x.box(Frame(slope(t, (x0 + x1) / 2, 0.18), FRONT_OUT, FRONT_UP), x1 - x0 - 0.2, 0.5, 0.4, iron, 0.0, tone=1.25)
        # Over it a flap on two hinges, the driver's propped wide open.
        lift = math.radians(62 if x0 < -3.2 else 34)
        a, out = slope(slit[1] + 0.35, 0, 0.62), FRONT_OUT * math.sin(lift) - FRONT_UP * math.cos(lift)
        f = [a + LEFT * (x0 + 0.7), a + LEFT * (x1 - 0.7), a + LEFT * (x1 - 0.7) + out * 2.0, a + LEFT * (x0 + 0.7) + out * 2.0]
        plate(x, f, LEFT.cross(out), 0.26, m["plate"], tone=1.12)
        for q in (x0 + 1.7, x1 - 1.7):
            x.turned(a + LEFT * (q - 0.5), "+x", [(0, 0.34), (1.0, 0.34)], iron, 6, tones=[1.2, 1.2])
        q = x1 - 1.1
        x.bar(slope(slit[0] + 0.1, q, 0.5), a + LEFT * q + out * 1.7, 0.22, 0.22, m["raw"])
    for px in (-9.4, -3.02, 3.02, 9.05):                                     # the irons behind the joints, over the middle ones a strip
        x.bar(slope(-0.4, px, -0.5), slope(10.0, px, -0.5), 0.8, 0.7, iron, FRONT_OUT, tones=[1.0, 1.1])
        if abs(px) < 5:
            x.bar(slope(0.0, px, 0.34), slope(slit[0] - 0.4, px, 0.34), 0.8, 0.3, iron, FRONT_OUT, tones=[1.1, 1.2])
            x.bar(slope(slit[1] + 0.9, px, 0.34), slope(9.9, px, 0.34), 0.8, 0.3, iron, FRONT_OUT, tones=[1.1, 1.2])
    parts = [x.done()]
    x = Mould("sides")
    for s, side in ((1, 9.22), (-1, 9.68)):                                  # on the right it keeps clear of the driver's elbow
        out, at = V((s, 0, 0)), lambda z, y, w=0.0: V((s * (side + w), y, z))
        edge = lambda y: 26.75 - (y - 8.9) * 0.3988
        # The door, its slit, one big X on it, two strap hinges, a handle.
        bolted(x, m, [at(13.9, 4.0), at(19.7, 4.0), at(19.7, 13.3), at(13.9, 13.3)], out, tone=1.03)
        bolted(x, m, [at(13.9, 15.0), at(19.7, 15.0), at(19.7, 17.3), at(13.9, 16.5)], out, tone=1.03)
        for y in (13.2, 15.1):
            x.box(Frame(at(16.8, y, 0.18), out), 5.7, 0.5, 0.35, iron, 0.0, tone=1.25)
        for z in (14.25, 19.35):
            x.box(Frame(at(z, 14.15, -0.18), out), 0.7, 2.2, 0.36, iron, 0.0, tone=1.1)
        saltire(x, at(14.8, 4.6), at(18.8, 11.4), at(18.8, 4.6), at(14.8, 11.4), out, 0.9, 0.28, iron, 0.46)
        x.pipe([at(14.7, 12.3, 0.1), at(14.7, 12.3, 0.75), at(16.5, 12.3, 0.75), at(16.5, 12.3, 0.1)], 0.18, m["raw"], 5, 0.3, 1)
        # Its post stands on the crew's pipe, which carries the lower hinge.
        x.bar(at(20.3, 9.6, -0.1), at(20.3, 17.3, -0.1), 0.9, 0.6, iron, AHEAD, tones=[1.05, 1.15])
        for y in (5.6, 12.2):
            x.bar(at(20.3, y, 0.42), at(17.4, y, 0.42), 0.75, 0.34, iron, out, tones=[1.25, 1.1])
            x.turned(at(20.3, y - 0.6, -0.32), UP, [(0, 0.55), (0, 0.8), (1.2, 0.8), (1.2, 0.55)], m["raw"], 8)
        # Ahead of it a fixed plate over the front wheel, a slit in it too.
        bolted(x, m, [at(20.9, 4.9), at(21.7, 6.0), at(26.7, 6.0), at(26.7, 8.9), at(edge(13.3), 13.3), at(20.9, 13.3)], out, tone=0.97)
        bolted(x, m, [at(20.9, 15.0), at(edge(15.0), 15.0), at(edge(18.0), 18.0), at(20.9, 17.45)], out, tone=0.97)
        x.bar(at(13.65, 3.4, -0.3), at(13.65, 16.4, -0.3), 0.5, 0.7, iron, AHEAD, tones=[1.0, 1.1])
    # Behind their backs.
    for x0, x1, y1 in ((-9.0, -3.3, 16.5), (-3.2, 2.6, 16.5)):
        bolted(x, m, [(x0, 4.2, 13.4), (x1, 4.2, 13.4), (x1, y1, 13.4), (x0, y1, 13.4)], -AHEAD)
    parts.append(x.done())
    # On the awning, on two battens.
    x = Mould("roof")
    for x0, x1, v0, v1 in ((-9.4, -3.1, 2.2, 9.75), (-2.95, 2.95, 0.7, 9.9), (3.1, 9.9, 0.7, 9.75)):
        bolted(x, m, [over(x0, v0, 1.12), over(x1, v0, 1.12), over(x1, v1, 1.12), over(x0, v1, 1.12)], AWNING_OUT, 0.34, tone=0.95)
    for v in (2.8, 8.6):
        x.bar(over(-9.3, v, 0.72), over(9.8, v, 0.72), 0.9, 0.55, iron, AWNING_OUT)
    parts.append(x.done())
    # The engine: a plate with louvres on either side between the screen and the A's foot, a low one before the cooler.
    x = Mould("engine")
    for s in SIDES:
        out, at = V((s, 0, 0)), lambda z, y, w=0.0: V((s * (6.0 + w), y, z))
        bolted(x, m, [at(27.1, 0.5), at(33.2, 0.5), at(33.2, 6.4), at(31.6, 8.4), at(27.1, 8.4)], out)
        for i in range(3):
            x.bar(at(28.4, 2.6 + 1.5 * i, 0.3), at(31.9, 2.6 + 1.5 * i, 0.3), 0.75, 0.28, iron, (s, 0.7, 0), tones=[1.2, 1.2])
        for z in (28.0, 32.4):
            x.box(Frame((s * 5.6, LOW - 0.6, z), out), 1.0, 2.6, 0.4, iron, 0.0, tone=1.05)
    f = lambda px, y, w=0.0: V((px, y, 42.0 - (y - 0.4) * 0.16 + w))
    for x0, x1 in ((-6.2, -0.1), (0.1, 6.2)):
        bolted(x, m, [f(x0, 0.4), f(x1, 0.4), f(x1, 5.2), f(x0, 5.2)], (0, 0.16, 1))
        for y in (2.2, 3.5):
            x.bar(f(x0 + 1.2, y, 0.3), f(x1 - 1.2, y, 0.3), 0.75, 0.28, iron, (0, 0.8, 1), tones=[1.2, 1.2])
    for px in (-RAIL_X, RAIL_X):
        x.bar((px, LOW - 0.1, 40.9), f(px, 4.8, -0.4), 0.9, 0.5, iron, AHEAD)
    parts.append(x.done())
    # The tanks: the tall one's outer side round its manhole; the lying one behind the winch house's legs; and the rear wheels.
    x = Mould("tanks")
    bent_plate(x, m, -40, 80, 9.0, 12.7, TANK_R + 0.6, m["plate"])
    bent_plate(x, m, -40, -5, 3.9, 8.9, TANK_R + 0.6, m["plate"], 0.95)
    bent_plate(x, m, 43, 80, 3.9, 8.9, TANK_R + 0.6, m["plate"], 0.95)
    px = HX0 - 0.72
    bolted(x, m, [(px, 3.5, HZ0 + 0.1), (px, 3.5, HZ1 - 0.1), (px, 9.6, HZ1 - 0.1), (px, 9.6, HZ0 + 0.1)], -LEFT)
    for s in SIDES:
        bolted(x, m, [(s * 6.0, 2.6, -15.8), (s * 12.0, 2.6, -15.8), (s * 12.0, -3.2, -15.2), (s * 11.0, -4.2, -15.1), (s * 6.0, -4.2, -15.1)], (0, 0.1, 1))
        for q in (6.8, 8.0):
            x.bar((s * q, 2.0, -15.0), (s * q, -2.6, -15.0), 0.7, 0.6, iron, AHEAD)
    parts.append(x.done())
    return parts


def hooked(x, m, a, b):
    """A bent rod from a over to b, by which a sheet hangs."""
    a, b = V(a), V(b)
    x.pipe([a, a + UP * 0.55, b + UP * 0.55, b], 0.15, m["raw"], 5, 0.25, 1)


def scrap(m):
    """The first stage: what lay about, hung and tied round the crew, the engine and the tanks, gaps everywhere."""
    x, iron = Mould("scrap"), m["frame"]
    # The driver's half door, of a sheet with a second one over its corner, hooked over a rod bent round the driver's elbow; on the other side a grating,
    # over a bar. Both rods run from a post to the pipe round the crew.
    f = Frame((-10.15, 7.3, 17.4), "-x")
    _corrugated(x, f, 6.3, 6.6, m["sheet"], ragged=0.5, tone=1.05)
    _corrugated(x, f.moved(-1.3, 1.9, 0.4), 3.6, 3.6, m["other"], ragged=0.4, tone=0.95)
    g = Frame((9.6, 7.0, 17.4), "+x", (0, 1, 0.05))
    grid(x, g, 6.4, 6.0, m)
    for s in SIDES:
        x.bar((s * 9.3, 3.6, 14.4), (s * 9.3, 11.2, 14.4), 0.7, 0.6, iron, (s, 0, 0))
    x.pipe([(-9.2, 9.3, 14.4), (-9.85, 9.3, 15.5), (-9.85, 9.3, 19.2), (-9.0, 9.1, 20.6)], 0.22, m["raw"], 6, 0.6, 2)
    x.bar((9.28, 9.4, 14.4), (9.28, 9.0, 20.5), 0.5, 0.4, iron, LEFT)
    for z0, z1, p0, p1 in ((15.9, 18.9, -10.45, -9.55), (15.1, 19.9, 9.95, 8.9)):
        for z in (z0, z1):
            hooked(x, m, (p0, 8.8, z), (p1, 8.8, z))
    # Before the driver's knees and hands a plate off a tank, leaning on the pipe; the passengers have a sheet half as high.
    f = Frame((-4.9, 9.3, 27.05), (0, 0.2, 1))
    x.box(f, 7.2, 4.6, 0.32, m["paint"], 0.0, tone=0.95)
    for u in (-3.0, 0.4, 3.0):
        x.rivet(f.p(u, -1.7, 0.32), f.out, m["raw"], 0.36, 1.2)
    x.box(f.moved(1.5, 1.2, 0.34), 3.6, 2.6, 0.22, m["sheet"], 0.0, tone=1.0)
    _corrugated(x, Frame((3.6, 8.6, 26.95), (0, 0.12, 1)), 8.6, 3.2, m["other"], ragged=0.5)
    # Over their heads a grating on the awning, tied to its edge, and a strip of sheet hung before it, under which they look out.
    grid(x, Frame(over(-8.7, 5.3, 0.55), AWNING_OUT, AWNING + LEFT * 0.03), 5.8, 5.8, m)
    for px in (-10.6, -6.9):
        x.pipe([over(px, 7.6, 1.5), over(px, 9.0, 1.1), over(px, 9.0, -0.5), over(px, 7.4, -0.5)], 0.17, m["rope"], 5, 0.4, 1)
    _corrugated(x, Frame((-0.6, 17.6, 22.7), (0, 0.12, 1), (0.03, 1, 0)), 7.4, 2.6, m["other"], ragged=0.5, tone=1.1)
    for px in (-3.4, 2.2):
        hooked(x, m, (px, 18.4, 23.2), (px, 18.7, 21.9))
    # Round the engine: a sheet and a grating beside it, a grating leaning before the cooler.
    _corrugated(x, Frame((5.6, 4.3, 30.2), (1, 0.05, 0)), 6.0, 7.2, m["sheet"], ragged=0.5)
    grid(x, Frame((-5.55, 3.9, 30.2), (-1, 0.05, 0)), 5.8, 6.4, m)
    for s in SIDES:                                                          # nothing here reaches further out than 6.4: the front tyres turn beside it
        for z in (28.2, 32.2):
            x.bar((s * 5.2, LOW - 0.1, z), (s * 5.2, 6.6, z), 0.6, 0.45, iron, (s, 0, 0))
    grid(x, Frame((-0.4, 2.6, 41.75), (0, 0.22, 1), (0.05, 1, 0)), 9.2, 5.2, m, 1.5)
    for px in (-RAIL_X, RAIL_X - 0.6):
        x.bar((px, LOW - 0.1, 40.9), (px, 3.4, 41.2), 0.6, 0.6, iron, AHEAD)
    # A half pipe tied to the tall tank, a grating over the lying one, two ropes each.
    bent_plate(x, m, -36, 2, 4.6, 12.2, TANK_R + 0.42, m["other"], 0.9)
    for y in (5.9, 10.9):
        line = [(TANK.x + math.cos(t) * q, y + 0.12 * math.sin(3 * t), TANK.z + math.sin(t) * q) for t, q in ((math.radians(-44 + 9 * i), TANK_R + (0.95 if 0 < i < 6 else 0.25)) for i in range(7))]
        x.pipe(line, 0.2, m["rope"], 5, 0.1, 1)
    grid(x, Frame((HX0 - 0.55, 7.1, 7.0), "-x", (0, 1, -0.06)), 6.8, 6.2, m, 1.6)
    for z in (4.6, 9.6):
        x.pipe([(HX0 - 1.5, 9.6, z), (HX0 - 1.5, 10.4, z), (HX0 + 0.3, 10.4, z), (HX0 + 0.3, 9.6, z)], 0.18, m["rope"], 5, 0.2, 1)
    return [x.done()]


ARMOUR = {"scrap": scrap, "plates": plates}
