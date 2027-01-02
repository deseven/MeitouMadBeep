"""What the Knot's bay takes: benches, the chest, the gun."""
from kits.rigkit import V, Frame, Mould
from vehicles.knot.body import grate
from vehicles.knot.form import BACK, BAY, BENCH_Z, CROWN, GUN, LOW, RAIL, REST, TAIL, clip, flat, tube, weld


def places(x, m, us, half):
    """Low seats across the bay that look back, their middles at us: a pan of folded sheet on feet of flat iron, a board on two uprights strapped to the tube
    between the stays, hide on both."""
    z, back, iron = BENCH_Z, BACK - 0.53, m["iron"]
    flat(x, [(0, -0.45, z - 4.95), (0, 0.2, z - 4.8), (0, 0.1, z + 0.4), (0, 0.6, z + 0.55)], 2 * half, 0.18, m["brown"])
    for u in (0.6 - half, -1.45, 1.45, half - 0.6) if len(us) > 1 else (0.6 - half, half - 0.6):      # the middle ones beside the lid over the chain
        for q in (z - 4.3, z + 0.1):
            x.bar((u, BAY, q), (u, 0.12, q), 0.8, 0.26, iron, "+z")
    y = REST
    for u in (0.7 - half, half - 0.7):
        x.bar((u, 0.15, back), (u, 6.5, back), 0.8, 0.26, iron, "+z", tones=[0.85, 1.15])
        flat(x, [(u, y - 0.85, back + 0.1), (u, y - 0.42, BACK + 0.32), (u, y, BACK + 0.5), (u, y + 0.42, BACK + 0.32), (u, y + 0.85, back + 0.1)], 0.7, 0.14, iron, tone=1.1)
    x.box(Frame((0, 4.85, back - 0.12), "-z"), 2 * half - 0.5, 3.1, 0.14, m["brown"], 0.0, tone=1.05)
    for u in us:
        x.rect(Frame((u, 0.26, z - 2.25), (0, 1, 0.05), "-z"), 4.5, 4.6, [(0, 0), (0.36, 0.12), (0.7, -0.25)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2])
        x.rect(Frame((u, 4.85, back - 0.26), (0, 0.04, -1)), 4.3, 2.9, [(0, 0), (0.26, 0.1), (0.44, -0.22)], m["hide"], 0.6, 1, tones=[0.6, 1.05, 1.15])


def bench(m):
    """The bench for two, their feet before the tube at the tail."""
    x = Mould("bench")
    places(x, m, (-2.8, 2.8), 5.4)
    return [x.done()]


def chest(m):
    """The tool chest: a box of folded sheet on two runners, a bead pressed round it to stiffen it, its lid of another sheet hinged before and latched behind, a
    bent rod at each end to lift it by, two straps of hide over it down to the grating."""
    x, w, low, high, z0, z1, iron = Mould("chest"), 5.0, BAY + 0.4, 4.6, -21.3, -12.9, m["iron"]
    f, t = Frame((0, low, (z0 + z1) / 2), "+y", "-z"), high - low
    for s in (-1, 1):
        x.bar((s * 3.4, BAY + 0.2, z0 + 0.3), (s * 3.4, BAY + 0.2, z1 - 0.3), 0.9, 0.42, iron)
    x.rect(f, 2 * w, z1 - z0, [(0, -0.12), (0.15, 0), (t * 0.40, 0), (t * 0.45, 0.17), (t * 0.58, 0.17), (t * 0.63, 0), (t, 0)], m["plain"], 0.5, 1, (True, True), tones=[0.75, 0.95, 0.95, 1.2, 1.1, 0.85, 1.0])
    lid = f.moved(0, 0, t)
    x.rect(lid, 2 * w, z1 - z0, [(-0.75, 0.08), (-0.75, 0.24), (0.08, 0.24), (0.3, 0.04), (0.42, -0.9)], m["brown"], 0.6, 1, tones=[0.5, 1.2, 1.25, 1.1, 1.0])
    for u in (-2.2, 2.2):
        x.box(Frame((u, high - 0.35, z0 - 0.24), "-z"), 0.9, 1.7, 0.16, iron, 0.0, v=-0.3, tone=1.1)       # the hasps
        x.turned((u, high - 0.9, z0 - 0.38), "-z", [(0, 0.26), (0.4, 0.26), (0.45, 0.16)], m["raw"], 6)
        x.turned((u - 0.8, high + 0.12, z1 + 0.34), "+x", [(0, 0.26), (1.6, 0.26)], m["raw"], 7)             # the hinges
    for s in (-1, 1):
        y, q = low + t * 0.76, (z0 + z1) / 2
        x.pipe([(s * (w - 0.1), y, q - 1.2), (s * (w + 0.55), y, q - 1.2), (s * (w + 0.55), y, q + 1.2), (s * (w - 0.1), y, q + 1.2)], 0.17, m["raw"], 6, 0.4, 2)
        flat(x, [(s * 3.7, BAY + 0.05, z1 + 0.1), (s * 3.7, high - 0.7, z1 + 0.34), (s * 3.7, high + 0.25, z1 + 0.32), (s * 3.7, high + 0.5, z1 - 0.7), (s * 3.7, high + 0.5, z0 + 0.7),
                 (s * 3.7, high + 0.25, z0 - 0.32), (s * 3.7, high - 0.7, z0 - 0.34), (s * 3.7, BAY + 0.05, z0 - 0.1)], 0.75, 0.13, m["hide"], tone=0.8)
    return [x.done()]


def turret(m):
    """The gun's stand: on either side a length of pipe from the second hoop's crown, where it is clamped on, back over the bay and down to the tube at the tail;
    three irons across them and a panel of grating on top, its front edge on the hoop, as wide and as long as the feet of the game's turrets stand; under the
    gun's foot a plate. The gunner sits below, looking back."""
    x, iron, y = Mould("stand"), m["iron"], GUN.y - 0.18
    wide, front, back, high = 4.2, BACK + RAIL, GUN.z - 3.95, 0.6            # the pipes' x, the panel's ends and how thick it is
    for s in (-1, 1):
        a, d = V((s * wide, CROWN, BACK)), V((s * 6.0, LOW, TAIL - 0.1))
        path = tube(x, m, [a, (s * wide, CROWN, -20.7), d], 0.46, 1.5)
        for p, q, r in ((a, path[1], RAIL), (d, path[-2], 0.5)):
            clip(x, m, p, "+x", r)
            weld(x, m, p, q - p, (1, 0, 0), 0.46, r + 0.17)
    low, over = CROWN + 0.46, y - high                                        # the irons lie on the pipes, the panel on them and on the clamps round the hoop
    for q in (-13.6, -16.6, -19.0):
        x.bar((-wide - 0.45, (low + over) / 2, q), (wide + 0.45, (low + over) / 2, q), 0.9, over - low, iron, tones=[1.0, 1.0])
    grate(x, m, Frame((0, y, (front + back) / 2), "+y"), 9.3, front - back, high, 1.0)
    for s in (-1, 1):
        for q in (BACK, -19.0):                                               # clamps that hold it down
            x.box(Frame((s * wide, y - 0.02, q), "+y"), 1.3, 0.8, 0.14, iron, 0.0, tone=1.15)
            x.bolt((s * wide, y + 0.12, q), "+y", m["raw"], 0.26, 0.2)
    x.rect(Frame((0, y - 0.02, GUN.z), "+y"), 4.1, 4.1, [(0, 0), (0.2, 0)], iron, 0.7, 1, (False, True), tones=[0.8, 1.15])
    for u in (-1.65, 1.65):
        for v in (-1.65, 1.65):
            x.bolt((u, GUN.y, GUN.z + v), "+y", m["raw"], 0.26, 0.2)
    places(x, m, (0,), 2.7)
    return [x.done()]
