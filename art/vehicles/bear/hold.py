"""What the Bear's hold takes: cargo, the cabin, the gun deck."""
import math

from kits.bargekit import RNG, V, _mul, _off, crate, Frame, ladder, Mould
from vehicles.bear.form import BED, HEMP, LID_REAR, LID_TOP, RIM, STEP, STERN
from vehicles.bear.tub import dimmed, framed, Girth, pane, scuttle


def sack(x, at, long, wide, tall, turn, mat, tone):
    """A full sack on its side, tied at one end: at: the middle of its underside; turn: the way it lies (degrees, from across towards the bow)."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    along, over, rings = V((c, 0, s)), V((-s, 0, c)), []
    for t, k in ((-0.5, 0.35), (-0.46, 0.74), (-0.28, 0.98), (0.02, 1.0), (0.3, 0.94), (0.42, 0.66), (0.465, 0.24), (0.54, 0.42)):
        ring = [(math.cos(a), math.sin(a)) for a in (math.tau * (i + 0.5) / 8 for i in range(8))]
        rings.append([V(at) + along * t * long + over * u * wide / 2 * k + V((0, max(0.0, tall * (0.5 + 0.5 * v * (0.55 + 0.45 * k))), 0)) for u, v in ring])
    x.loft(rings, mat, tones=[0.7, 0.95, 1.0, 1.05, 1.0, 0.85, 0.6, 1.0], shade=tone)


def case(x, m, lo, hi, tone=1.0):
    """A packing case of boards in a frame of battens, iron at its corners."""
    lo, hi, wood, brown = V(lo), V(hi), m["plank"], _mul((0.80, 0.68, 0.56), tone)
    c, d = (lo + hi) / 2, hi - lo
    x.box(Frame((c.x, lo.y, c.z), "+y", "+z"), d.x - 0.5, d.z - 0.5, d.y - 0.25, wood, 0.0, (False, True), shade=brown)
    t, pale = 0.5, _mul(brown, 1.28)
    for sx in (-1, 1):
        for sz in (-1, 1):
            px, pz = c.x + sx * (d.x - 1.0) / 2, c.z + sz * (d.z - 1.0) / 2
            x.bar((px, lo.y, pz), (px, hi.y - 0.02, pz), 1.0, 1.0, wood, (0, 0, 1), tones=[_mul(pale, 0.8), pale])
            x.box(Frame((px, hi.y - 0.35, pz), "+y", "+z"), 1.3, 1.3, 0.45, m["trim"], 0.12, (False, True), tone=1.15)
    for sz in (-1, 1):
        for y in (lo.y + t, hi.y - t):
            x.bar((lo.x + 0.9, y, c.z + sz * (d.z - 0.7) / 2), (hi.x - 0.9, y, c.z + sz * (d.z - 0.7) / 2), 0.7, 0.95, wood, tones=[pale, pale])
    for sx in (-1, 1):
        for y in (lo.y + t, hi.y - t):
            x.bar((c.x + sx * (d.x - 0.7) / 2, y, lo.z + 0.9), (c.x + sx * (d.x - 0.7) / 2, y, hi.z - 0.9), 0.7, 0.95, wood, tones=[pale, pale])


def keg(x, m, at, r, tall, mat, tone=1.0):
    """An upright drum with two hoops, its bung in the sunk lid; at: the middle of its foot."""
    lines = [(0.0, r * 0.95), (0.18, r), (0.31, r), (0.32, r + 0.16), (0.36, r + 0.16), (0.37, r), (0.64, r), (0.65, r + 0.16), (0.69, r + 0.16), (0.70, r), (0.98, r), (1.0, r * 0.95), (1.0, r * 0.88), (0.965, r * 0.86)]
    x.turned(at, "+y", [(t * tall, q) for t, q in lines], mat, 16, (False, True), tones=[0.7, 0.85, 0.9, 1.15, 1.2, 0.9, 0.95, 1.2, 1.25, 1.0, 1.05, 1.35, 1.2, 0.8], shade=tone)
    x.turned(V(at) + V((r * 0.5, tall * 0.965, 0.3)), "+y", [(0, 0.42), (0.3, 0.42), (0.36, 0.3)], m["raw"], 7, (False, True))


def cargo(m, h):
    """The hold full, an aisle left before the strongbox's door and the ladder: cases, a row of drums, and sacks heaped in the stern under a net, all lashed down to the rings
    in its floor."""
    x, y0 = Mould("load"), BED + 0.02
    case(x, m, (-8.5, y0, -15.0), (-1.0, y0 + 7.4, -8.5))
    case(x, m, (-0.4, y0, -14.7), (4.7, y0 + 5.3, -9.1), 0.86)
    case(x, m, (0.0, y0 + 5.3, -13.8), (4.1, y0 + 8.0, -10.0), 1.1)
    parts = dimmed(crate("locker", m, (5.3, y0, -14.6), (8.6, y0 + 4.2, -8.9), m["house"]), 0.85)
    for px, mat, tone in ((-5.7, m["patch"], 1.0), (0.0, m["house"], 0.72), (5.7, m["patch"], 1.25)):
        keg(x, m, (px, y0, -18.4 + RNG.uniform(-0.2, 0.2)), 2.7, 8.0, mat, tone)
    # The sacks: a heap round the hold's stern, higher in the middle.
    tan = lambda: _mul((0.70, 0.62, 0.50), _off(0.12))
    heap = lambda px, pz: 8.6 - 0.032 * px * px - 0.055 * (pz + 26.0) ** 2
    low = [(px, pz) for pz in (-23.0, -26.2, -29.3) for px in (-6.9, -2.3, 2.3, 6.9)]
    for px, pz in low:
        px *= 0.86 if pz < -29 else 1.0
        sack(x, (px, heap(px, pz) - 4.3, pz), 4.9, 3.5, 2.5, RNG.uniform(-9, 9) + (180 if px > 0 else 0), m["canvas"], tan())
    for px, pz, turn in ((-4.8, -24.2, 8), (0.1, -23.8, 184), (4.9, -24.4, 170), (-4.4, -27.8, 96), (0.4, -27.4, 5), (4.6, -27.9, 262)):
        sack(x, (px, heap(px, pz) - 2.5, pz), 4.8, 3.6, 2.6, turn, m["canvas"], tan())
    parts.append(x.done())
    x = Mould("lashings")
    over = lambda px, pz: max(BED + 0.5, heap(px, pz) + 0.32) if abs(px) < 8.6 else BED + 0.3
    n = 11
    for i in range(9):                                    # the net's ropes along the hold and across it
        px = -8.4 + 16.8 * i / 8
        half = 0.0 if abs(px) < 7 else 1.6
        x.pipe([(px + 0.12 * math.sin(3 * j + i), over(px, pz) + 0.05 * math.sin(5 * j), pz) for j, pz in enumerate(-21.4 - (9.3 - half) * q / n for q in range(n + 1))], 0.13, m["rope"], 4, 0.0, tones=[_mul(HEMP, _off(0.1))] * 2)
    for i in range(6):
        pz = -21.6 - 8.9 * i / 5
        wide = 8.6 if pz > -29 else 7.6
        x.pipe([(-wide + 2 * wide * q / n, over(-wide + 2 * wide * q / n, pz) + 0.05 * math.sin(4 * q + i), pz + 0.12 * math.sin(3 * q + i)) for q in range(n + 1)], 0.13, m["rope"], 4, 0.0, tones=[_mul(HEMP, _off(0.1))] * 2)
    for z, line in ((-11.6, [(-8.75, y0 + 7.0), (-8.2, y0 + 7.55), (-1.2, y0 + 7.55), (0.1, y0 + 8.1), (4.0, y0 + 8.15), (8.45, y0 + 4.45), (8.8, y0 + 3.8)]), (-18.6, [(-8.5, y0 + 7.6), (-7.6, y0 + 8.15), (7.6, y0 + 8.15), (8.5, y0 + 7.6)]),
                    (-25.6, [(px, over(px, -25.6) + 0.1) for px in (-8.3, -6, -3, 0, 3, 6, 8.3)])):
        x.pipe([(-9.05, BED + 0.45, z), *((px, y, z) for px, y in line), (9.05, BED + 0.45, z)], 0.2, m["rope"], 5, 0.3, tones=[_mul(HEMP, 1.15)] * 2)
    return parts + [x.done()]


def upright(h, front):
    """The line on the hold's rail from the strongbox round the stern: 0 at the stern's middle, + to the left; front: where it ends."""
    ring = h.plan.points([front])
    half = len(ring) // 2
    return Girth([p for p in ring[half:] if p[1] <= front + 0.01] + [p for p in ring[:half + 1] if p[1] <= front + 0.01], lambda z: h.out(z, RIM))


JOINTS = (12.2, 20.4, 28.6)                                     # the places of the joints on that line, on both its sides


def walls(x, m, g, foot, head, gap=0.0):
    """Walls of the tub's plate on the hold's rail, up from the inner half of it: a strap on every joint, bolted; gap: half a doorway's width in the stern."""
    ends = (gap, *JOINTS, g.end) if gap else (-JOINTS[0], *JOINTS, g.end)
    for s in (-1, 1):
        for a, b in zip(ends, ends[1:]) if s > 0 or gap else zip(ends[1:], ends[2:]):
            g.plate(x, m, *sorted((s * a, s * b)), foot, head, -0.55, 0.1, tone=1.08 * _off(0.05))
        for d in JOINTS:
            g.strap(x, m, s * d, foot + 0.05, head, 0.1, (foot + 1.0, (foot + head) / 2, head - 1.0))
            g.seam(x, m, s * d, foot + 0.6, head - 0.6, 0.1)


def across(x, m, x0, x1, z, lo, hi):
    """A wall of the tub's plate straight across from x0 to x1 (to the left)."""
    w = (x1 - x0) / 2
    Girth([(x1, z, 0, 1), (x0, z, 0, 1)]).plate(x, m, -w, w, lo, hi, -0.25, 0.25, tone=1.05)


def cabin(m, h):
    """The troop cabin: the tub's walls carried up from the hold's rail, and over them the strongbox's lid once more, a head higher, for the riders sit on the hold's floor;
    loopholes under its edge, a door in the stern over the gate, a ladder up to it."""
    front, door, top = LID_REAR + 0.5, 2.8, 18.8
    x, g, foot, head, trim, paint = Mould("cabin"), upright(h, front), RIM - 0.05, 17.1, m["trim"], m["house"]
    walls(x, m, g, foot, head, door)
    w = h.plan.half(-10.0) + h.out(-10.0, RIM)
    across(x, m, 0.1 - w, w - 0.1, front - 0.18, LID_TOP - 0.1, head)         # its face a little ahead of the side walls' ends
    # The roof, made as the strongbox's lid: a deep edge round it, plates let in, straps across where the walls' joints are.
    line = [(-0.7, head), (0.6, head), (0.72, head + 0.14), (0.72, top - 0.38), (0.36, top), (-0.95, top), (-0.95, top - 0.35)]
    ds = [g.end + 1.0, *reversed(g.stops(1.7 - g.end, g.end - 1.7)), -g.end - 1.0]
    ends = lambda d, e, y: V((math.copysign(g.at(d)[0](0, e).x, d), y, front - (0.0 if e > 0.5 else 0.36 if e > -0.9 else 0.95))) if abs(d) > g.end else g.at(d)[0](y, e)
    x.loft([[ends(d, e, y) for d in ds] for e, y in line], paint, (True, True), tones=[0.5, 0.8, 0.72, 0.85, 0.8, 0.7, 0.5], caps_mat=(m["lining"], trim), caps_tone=(0.7, 0.55))
    zs = [-28.1 + d - 13.55 for d in JOINTS[1:]]
    for z in zs:
        x.box(Frame((0, top - 0.05, z), "+y"), 2 * (w + 1.2), 1.5, 0.45, trim, 0.13, (False, True), tone=1.12)
        for s in (-1, 1):
            f = Frame((s * (w + 0.85), head + 0.2, z), (s, 0, 0), (0, 1, 0))
            x.box(f, 1.5, top - head - 0.1, 0.42, trim, 0.13, (False, True), v=(top - head - 0.1) / 2, tone=1.12)
            x.bolt(f.p(0, 0.8, 0.42), (s, 0, 0), trim, 0.46, 0.36, 1.35)
    reach = lambda z: h.plan.half(z) + h.out(z, RIM) - 1.2
    for i, (za, zb) in enumerate(((STERN - 0.45 + 1.25, zs[0] - 0.95), (zs[0] + 0.95, zs[1] - 0.95), (zs[1] + 0.95, front - 1.1))):
        for o in (-1, 1):
            run = [za] if i else [za + 0.05, za + 0.4, za + 1.0, za + 1.9, za + 3.2]
            side = [(reach(max(STERN + 0.5, z - 0.35)) if i == 0 else reach(z), z) for z in run + [zb]]
            shape = [(0.14, za), *side, (0.14, zb)]
            bare = (i, o) == (1, 1)
            x.loft([[V((o * px, y, pz)) for px, pz in shape] for y in (top - 0.34, top + 0.04)], m["patch"] if bare else paint, (False, True), shade=(1.1 if bare else 0.72) * _off(0.09))
    # A loophole in every plate of its sides, behind a leaf with a slit.
    for s in (-1, 1):
        for d in (16.3, 24.5, 32.6):
            on, n = g.at(s * d)
            f = Frame(on(13.0, 0.1), n, (0, 1, 0))
            x.box(f, 3.0, 2.6, 0.12, m["hole"], 0.0, (False, True), v=1.3)
            framed(x, lambda u, v, t: f.p(u, v, t + 0.12), 1.75, 0.0, 2.6, 1.1, 1.15, 1.6, 0.4, paint, trim, 0.8)
            x.turned(f.p(-1.4, 2.75, 0.35), f.across, [(0, 0.36), (2.8, 0.36)], trim, 7, tones=[1.2, 1.2])
    parts = [x.done()]
    # The door, a frame round it, a drip board over it.
    x, z = Mould("door"), g.at(0)[0](0, 0).z
    for s in (-1, 1):
        x.bar((s * (door + 0.1), foot - 0.06, z - 0.05), (s * (door + 0.1), 15.6, z - 0.05), 1.0, 1.0, trim, (0, 0, 1), tones=[1.0, 1.2])
    x.bar((-door - 0.6, 15.5, z - 0.25), (door + 0.6, 15.5, z - 0.25), 1.5, 0.8, trim, tones=[1.25, 1.25])
    f = Frame((0, foot + 0.05, z + 0.25), "-z")
    x.box(f, 2 * door - 0.9, 8.6, 0.55, m["blue"], 0.15, (False, True), v=4.3, shade=1.05)
    for y in (1.6, 6.9):
        x.box(f.moved(-0.4, y, 0.5), 3.9, 0.9, 0.25, trim, 0.08, (False, True), tone=1.25)
        x.turned(f.p(-door + 0.35, y - 0.6, 0.45), "+y", [(0, 0.4), (1.2, 0.4)], trim, 7, tones=[1.2, 1.2])
    x.box(f.moved(0, 4.9, 0.55), 2.2, 0.55, 0.05, m["hole"], 0.0, (False, True), tone=0.4)
    x.pipe([f.p(1.5, 3.1, 0.5), f.p(1.5, 3.1, 1.1), f.p(1.5, 4.5, 1.1), f.p(1.5, 4.5, 0.5)], 0.2, m["raw"], 6, 0.3)
    parts.append(x.done())
    parts += ladder("steps", m, (0, -6.4, STERN - 1.75), (0, RIM + 0.9, STERN - 1.35), 4.0, "-z")
    x = Mould("benches")
    for s in (-1, 1):
        x.bar((s * 8.7, BED + 4.2, front - 0.8), (s * 8.7, BED + 4.2, STERN + 1.6), 3.8, 0.5, m["plank"], tones=[0.8, 0.8])
        for z in (-8.0, -15.0, -22.0, -28.5):
            x.bar((s * 9.3, BED, z), (s * 9.3, BED + 4.1, z), 0.6, 1.4, trim, (0, 0, 1))
    return parts + [x.done()] + scuttle("cabin_hatch", m, (4.4, top - 0.1, zs[0] - 3.9), 5.4)


# The gunners' feet; each gun's foot stands on its pedestal 3.5 behind them and 8.3 over the deck: the left one looks ahead, past the funnel, the right one back.
GUNDECK, GUNNERS = 6.5, ((5.0, -15.75, 1), (-5.0, -22.75, -1))


def gundeck(m, h):
    """The gun deck: a deck laid on the hold's rail, so high that the guns swing over the strongbox's lid; round it a parapet of the tub's plate as high as the lid; across its
    middle a bulkhead that carries the pedestals. One comes up out of the strongbox's door by the well left before the deck."""
    x, g, foot, head, trim, iron = Mould("gundeck"), upright(h, STEP - 1.4), RIM - 0.05, 13.7, m["trim"], m["iron"]
    y, front, mid = GUNDECK, -7.0, (GUNNERS[0][1] + GUNNERS[1][1]) / 2
    walls(x, m, g, foot, head)
    ds = g.stops(-g.end, g.end)
    rail_ = [(-0.75, head - 0.1), (-0.95, head + 0.3), (-0.6, head + 0.65), (0.15, head + 0.65), (0.5, head + 0.3), (0.3, head - 0.1)]
    x.loft([[g.at(d)[0](v, e) for e, v in rail_] for d in ds], trim, (True, True), side=[1.0, 1.45, 1.9, 1.5, 1.0, 0.7])
    h.deck(x, y, STERN, front, m["deck"], 0.95, -0.72)
    half = h.plan.half(front) - 0.6
    x.bar((-half, y - 0.55, front), (half, y - 0.55, front), 0.7, 1.15, trim, tones=[1.2, 1.2])
    pane(x, (-half, front), (half, front), BED, y - 1.0, (0, 1), m["lining"], (0.7, 0.9))
    for s in (-1, 1):                                     # the bulkhead, a passage in its middle
        across(x, m, *sorted((s * 1.7, s * half)), mid, y - 0.05, y + 4.55)
        x.bar((s * 1.7, y + 4.6, mid), (s * half, y + 4.6, mid), 1.0, 0.5, trim, tones=[1.25, 1.25])
        x.bar((s * 1.7, y, mid), (s * 1.7, y + 5.0, mid), 0.7, 1.1, trim, (0, 0, 1), tones=[1.0, 1.2])
    for px, pz, way in GUNNERS:
        gz = pz - 3.5 * way
        x.turned((px, y - 0.05, gz), "+y", [(0, 2.5), (0.45, 2.5), (0.6, 2.1), (4.2, 1.6), (6.9, 1.3), (7.3, 1.35), (7.7, 1.55), (8.35, 1.55)], iron, 12, (False, True), tones=[0.8, 1.15, 0.9, 1.0, 1.05, 1.1, 1.2, 1.35], start=math.pi / 12)
        for k in range(6):
            a = math.tau * (k + 0.5) / 6
            x.bolt((px + 2.3 * math.cos(a), y + 0.4, gz + 2.3 * math.sin(a)), "+y", m["raw"], 0.24, 0.22, 1.2)
        # The gunner's saddle, on an arm of the pedestal.
        x.bar((px, y + 3.7, gz + way), (px, y + 3.7, pz + way * 0.4), 1.0, 0.8, trim, tones=[1.0, 1.2])
        f = Frame((px, y + 4.1, pz - way * 0.4), "+y", (0, 0, way))
        x.rect(f, 4.6, 2.9, [(0, -0.4), (0.3, 0), (0.55, 0)], iron, 0.8, 2, tones=[0.8, 1.1, 1.2])
        x.rect(f, 4.3, 2.6, [(0.5, 0), (0.75, 0), (0.9, -0.35)], m["leather"], 0.8, 2, tones=[0.7, 1.05, 1.15], caps_tone=(1, 1.1))
    parts = [x.done()]
    for i, (lo, hi) in enumerate((((-10.3, y, -16.2), (-6.0, y + 4.4, -8.6)), ((6.0, y, -30.2), (10.3, y + 4.4, -22.4)))):
        parts += dimmed(crate(f"rounds{i}", m, lo, hi, m["house"]), 0.8)
    return parts
