"""The Skull's rotors, each about its own hub (build.py makes the rest). The lifting one: a forged ring with three eyes round a boss, an
arm through each eye to a hinge just outside it, and on the hinge a blade of one beam with hides stretched from it to a rod behind,
over wooden ribs. It turns from +z toward +x, so the beam, the thick rounded edge, lies on the blade's +c side (at) and goes ahead.
"""
import math
import random

from common.blendkit import hull, vary
from common.formkit import _ring_solid, bolts, grid, pipe, revolve
from vehicles.skull.form import turn
from vehicles.skull.sheet import grain, lean, rod

RING_R = 7.2                                    # the ring's middle
RISE, PITCH = math.tan(math.radians(1.2)), math.tan(math.radians(4.5))     # the blades' cone, and their beam's side held higher
LEAD, TRAIL = 4.3, -5.2                         # the beam's front face near the tip, the rod the hides are tied to
# The turning half of the plate that tilts the blades, under the hub: its radius and height (build.py's mast has the still half).
SWASH_R, SWASH_Y = 3.7, -2.75


def lifting(m, radius):
    """The lifting rotor of that radius, about its hub, turning about +y."""
    parts = []
    head(m, parts.append)
    ribs = [15.0 + (radius - 4.2 - 15.0) * k / 5 for k in range(6)] if radius < 70 else [15.0 + (radius - 4.2 - 15.0) * k / 6 for k in range(7)]
    rng, shades = random.Random(5), random.Random(6)
    for i in range(3):
        blade(m, parts.append, i, radius, ribs, rng, shades)
    for ob in parts:
        lean(ob)
    return parts


def blade_at(i):
    a = math.radians(10 + 120 * i)

    def at(r, c, dy=0.0):
        """The point r out along blade i, c ahead of its middle, dy over it."""
        return turn((c, r * RISE + (c * PITCH if r > 12 else 0) + dy, r), a)

    return at, a


def head(m, add):
    """The ring, the boss with its cap, the arms, the plate below and its three links."""
    n = 24
    way = [math.tau * k / n for k in range(n)]
    ring = [[((RING_R + x) * math.sin(a), 0.1 + y, (RING_R + x) * math.cos(a)) for a in way] for x, y in
            ((-0.85, -0.85), (-1.1, -0.5), (-1.1, 0.5), (-0.85, 0.85), (0.85, 0.85), (1.1, 0.5), (1.1, -0.5), (0.85, -0.85))]
    add(_ring_solid("ring", ring + ring[:1], m["iron"], True, 0))
    for i in range(3):      # the eyes the arms go through
        a = math.radians(10 + 120 * i)
        out, across = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        for s in (-1, 1):
            add(hull(f"eye{i}{s}", [((RING_R + r) * out[0] + s * c * across[0], y, (RING_R + r) * out[1] + s * c * across[1]) for r in (-1.6, 1.6) for c in (1.3, 2.3) for y in (-1.35, 1.55)], m["iron"], 0.0))
        for y0, y1 in ((-1.75, -0.95), (1.05, 1.9)):
            add(hull(f"eye_cap{i}{y0}", [((RING_R + r) * out[0] + c * across[0], y, (RING_R + r) * out[1] + c * across[1]) for r in (-1.75, 1.75) for c in (-2.1, 2.1) for y in (y0, y1)], m["iron"], 0.0))
    add(revolve("boss", (0, 0, 0), (0, 1, 0), [(-2.2, 1.5), (-2.15, 2.5), (-1.5, 2.5), (-1.4, 3.1), (1.25, 3.1), (1.4, 2.7), (1.45, 2.3), (2.2, 2.2), (2.9, 1.5), (3.15, 0.3)], m["iron"], 14))
    add(bolts("boss_bolts", [((2.68 * math.sin(k * math.tau / 9 + 0.3), 1.2, 2.68 * math.cos(k * math.tau / 9 + 0.3)), (0, 1, 0)) for k in range(9)], m["rivet"], 0.3, 0.45))
    add(revolve("swash", (0, SWASH_Y, 0), (0, 1, 0), [(-0.3, 2.9), (-0.25, SWASH_R + 0.35), (0.3, SWASH_R + 0.35), (0.4, 3.1), (0.75, 1.75)], m["iron"], 16))
    for i in range(3):
        at, a = blade_at(i)
        # The arm: from the boss through the lug to the hinge's fork, a horn on it that the link tilts.
        add(hull(f"arm{i}", [at(r, s * w, e * h) for r, w, h in ((2.0, 1.25, 0.9), (9.0, 1.15, 0.8)) for s in (-1, 1) for e in (-1, 1)], m["steel"], 0.22))
        add(hull(f"horn{i}", [at(4.35 + o, c, y) for o in (-0.5, 0.5) for c, y in ((0.6, 0.55), (0.6, -0.55), (3.2, 0.3), (3.2, -0.35))], m["iron"], 0.1))
        add(rod(f"link{i}", at(4.35, 2.75, -0.3 - 0.09), at(3.5, 1.5, SWASH_Y + 0.25), 0.3, m["steel"], 6))
        for s in (-1, 1):
            add(hull(f"fork{i}{s}", [at(r, c, s * 0.75 + e * 0.32) for e in (-1, 1) for r, c in ((8.3, 1.45), (8.3, -1.45), (10.7, 1.1), (10.7, -1.1), (11.3, 0.4), (11.3, -0.4))], m["iron"], 0.08))
        add(rod(f"pin{i}", at(10.2, 0, -1.65), at(10.2, 0, 1.65), 0.52, m["steel"], 8))


def beam(name, at, stations, mat, shade, rng):
    """The blade's beam through stations (r, its middle c, width, height): blunt behind, rounded ahead."""
    pts = []
    for r, c, w, h in stations:
        pts.append([at(r, c + u * w, v * h) for u, v in ((0.5, -0.2), (0.5, 0.2), (0.28, 0.5), (-0.5, 0.42), (-0.5, -0.42), (0.28, -0.5))])
    out = []
    for k in range(len(pts) - 1):
        ob = hull(f"{name}{k}", pts[k] + pts[k + 1], mat, 0)
        vary(ob, rng, shade)
        out.append(ob)
    return out


def blade(m, add, i, radius, ribs, rng, shades):
    at, a = blade_at(i)
    out = turn((0, 0, 1), a)

    def chunk(name, r0, r1, c0, c1, w0, w1, h0, h1, mat, dy=0.0, edge=0.0):
        add(hull(name, [at(r, c + s * w / 2, dy + e * h / 2) for r, c, w, h in ((r0, c0, w0, h0), (r1, c1, w1, h1)) for s in (-1, 1) for e in (-1, 1)], m[mat], edge))

    def middle(r):
        """The beam's middle at r."""
        return 0.9 + (LEAD - 1.0 - 0.9) * min(1.0, (r - 9.4) / 26.0)

    def deep(r):
        return 2.2 - 1.1 * (r - 9.4) / (radius - 9.4)

    # The iron the beam is held in, on the hinge's pin.
    chunk(f"shoe{i}", 9.5, 13.4, 0.15, middle(13.4), 2.3, 3.2, 0.95, 2.5, "iron", edge=0.15)
    for k, r in enumerate((11.9, 13.0)):
        add(bolts(f"shoe_bolts{i}{k}", [(at(r, middle(r) + s * 0.75 - 0.1, 0.9 + 0.32 * (r - 11.9)), (0, 1, 0)) for s in (-1, 1)], m["rivet"], 0.26, 0.4))
    for ob in beam(f"beam{i}", at, [(r, middle(r), 2.7 - 0.9 * (r - 11) / (radius - 11), deep(r)) for r in (11.0, 36.0, radius - 0.7)], m["timber"], (0.52, 0.6), shades):
        add(grain(ob, out))
    add(pipe(f"rod{i}", [at(13.0, -0.6), at(ribs[0], TRAIL), at(ribs[-1], TRAIL + 0.3)], 0.36, m["iron"], sides=5, steps=2))
    ends = []
    for k, r in enumerate(ribs):
        ends.append(-7.6 + rng.uniform(-0.45, 0.45))
        front = middle(r) + 0.7
        wood = hull(f"rib{i}{k}", [at(r + s * w, c, 0.2 + e * h) for c, h, w in ((front, 0.5, 0.6), (ends[-1], 0.3, 0.42)) for s in (-1, 1) for e in (-1, 1)], m["timber"], 0.0)
        vary(wood, shades, (0.82, 1.0))
        add(grain(wood, turn((1, 0, 0), a)))
        w, h = 1.52 - 0.45 * (r - 11) / (radius - 11), deep(r) / 2 + 0.15
        add(hull(f"lash{i}{k}", [at(r + e, middle(r) + s * c, y) for e in (-0.75, 0.75) for s in (-1, 1) for c, y in ((w, -h), (w, h - 0.3), (w - 0.3, h))], m["rope"], 0.0))
    for k in range(len(ribs) - 1):
        r0, r1 = ribs[k], ribs[k + 1]
        if (i, k) == (1, 2):    # a sheet riveted on where the hide went
            chunk(f"sheet{i}{k}", r0 + 0.65, r1 - 0.65, -1.4, -1.4, 10.4, 10.4, 0.4, 0.4, "blade", 0.62)
            add(bolts(f"sheet_bolts{i}{k}", [(at(r0 + (r1 - r0) * t, c, 0.82), (0, 1, 0)) for t in (0.12, 0.5, 0.88) for c in (3.0, -5.6)], m["rivet"], 0.3, 0.25))
            continue
        sheet = hide(f"hide{i}{k}", at, r0, r1, middle(r0) + 0.75, middle(r1) + 0.75, ends[k] + 0.5, ends[k + 1] + 0.5, m["hide"], rng)
        vary(sheet, rng, (0.80, 1.0))
        add(sheet)
    # The tip: iron bent round the beam's end, the last rib let into it.
    chunk(f"tip{i}", radius - 3.6, radius - 0.1, 0.15, 0.9, 9.6, 7.4, 0.95, 0.6, "iron", 0.12, 0.12)


def hide(name, at, r0, r1, c0, c1, back0, back1, mat, rng):
    """A hide between two ribs: over the beam ahead, sagging between the ribs, its back edge drawn in between them and laced to the rod."""
    rows, n, k = [], 5, 4
    for j in range(n + 1):
        t = j / n
        r, arch = r0 + (r1 - r0) * t, 4 * t * (1 - t)
        front = c0 + (c1 - c0) * t
        back = back0 + (back1 - back0) * t + 2.0 * arch + rng.uniform(-0.2, 0.2) * (0 < j < n)
        over = 0.55 + 0.5 * (2.2 - 1.1 * (r - 9.4) / 57.0) * 0.55
        rows.append([at(r, front + (back - front) * s, (over if s < 0.12 else 0.62 - 0.25 * s) - 0.5 * arch * math.sin(math.pi * min(1.0, 0.1 + s))) for s in (i / k for i in range(k + 1))])
    return grid(name, rows, mat, 0.22, outward=at((r0 + r1) / 2, 0, -40))


def tail(m, radius):
    """The tail rotor about its hub, turning about +x (its top goes ahead): four iron paddles on a forged cross."""
    parts = [revolve("fan_boss", (0, 0, 0), (1, 0, 0), [(-1.1, 1.1), (-1.05, 1.55), (0.5, 1.55), (0.95, 1.1), (1.0, 0.8), (1.45, 0.75), (1.5, 0.2)], m["steel"], 10)]
    for i in range(4):
        a = math.tau * i / 4 + 0.35
        u, v = (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))    # out along the paddle, the way it goes
        parts.append(hull(f"fan_arm{i}", [tuple(u[k] * r + v[k] * s * w + (e * w if k == 0 else 0) for k in range(3)) for r, w in ((0.6, 0.62), (3.2, 0.42)) for s in (-1, 1) for e in (-1, 1)], m["steel"], 0.0))
        pts = []
        for r, w0, w1, tw in ((1.9, -0.55, 0.6, 0.5), (3.1, -1.25, 0.95, 0.42), (radius - 0.5, -1.35, 0.95, 0.2), (radius, -0.9, 0.55, 0.2)):
            for w in (w0, w1):
                for e in ((-0.09, 0.09) if w < 0 else (-0.2, 0.2)):
                    pts.append(tuple(u[k] * r + v[k] * w + (-w * tw + e if k == 0 else 0) for k in range(3)))
        parts.append(hull(f"paddle{i}", pts, m["blade"], 0.0))
    return parts
