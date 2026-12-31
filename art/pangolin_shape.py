"""Where the Pangolin's parts lie (build_pangolin.py, pangolin_hide.py, pangolin_beds.py): the shells of its back, its bed and rims, the knees that join
them; how a row of scales is laid on any of them. The game vehicle's space (build_pangolin.py)."""
import math

import formkit as fk
from mathutils import Vector

from pangolin_scales import Shell, Smith, Wall, curve_at

V = Vector
GROUND = -9.4
# The riders: across (the driver at -x), the floor under their feet, their feet's point along z; the bench's top.
SEATS, FLOOR, SEAT_Z = (-6.3, 0.0, 6.3), -2.0, 5.1
BENCH = FLOOR + 4.5
# The bed: its top, its front and back; how far out it reaches; the haunches over the hind wheels: their middle, their inner radius and side.
BED_TOP, BED_FRONT, BED_BACK, BED_SIDE = 2.0, -4.9, -30.6, 12.4
HAUNCH_Y, HAUNCH_R, HAUNCH_X = -2.2, 6.6, (8.2, 13.8)
# The forged feet in it: for the posts of the stand over its front, and for the gun behind.
FEET = ((-4.6, -9.6), (4.6, -9.6), (0.0, -22.6))
# The rim along each side of it, a bent log that falls from the hump's eaves to the tail: across, its ends along z, its height over the tail, its fall.
RIM_X, RIM_Z, RIM_LOW, RIM_FALL = 12.0, (-4.8, -32.2), 5.4, 2.4
# The grown knee on each side that brings the hump's back down into the rim: its middle by z (across, height) and how thick it is there.
KNEE = [(-14.4, 12.0, 7.55, 0.8), (-11.5, 12.0, 7.7, 1.6), (-9.2, 11.9, 8.4, 2.05), (-7.0, 11.65, 9.75, 2.3), (-5.0, 11.15, 11.55, 2.4), (-3.2, 10.4, 13.2, 2.4), (-1.6, 9.45, 14.6, 2.4), (-0.7, 8.9, 15.1, 2.4)]
# The chimney's mouth behind the hump; the left lamp's glass, the other is its mirror image.
CHIMNEY = (0.0, 20.4, -4.3)
EYE = (9.9, 10.9, 17.8)

# The shells of the back: over the engine from the look-out to the snout, over the riders from the crown to the brow and from the crown down to the bed.
SNOUT = [(14.2, 9.0, 12.6, 5.0, 2.6), (18.0, 8.9, 13.5, 4.8, 2.6), (22.0, 8.2, 13.9, 4.6, 2.6), (26.0, 6.6, 13.3, 3.8, 2.6), (29.0, 4.5, 11.8, 2.0, 2.7), (31.0, 2.4, 10.4, 0.2, 2.9)]
HUMP = [(-0.3, 15.2, 12.7, 9.6, 2.5), (4.5, 16.6, 13.2, 10.5, 2.6), (9.0, 16.3, 13.3, 11.0, 2.7), (13.0, 15.3, 13.2, 11.3, 2.8), (16.8, 14.2, 12.9, 11.3, 3.0)]
RUMP = [(-0.1, 15.3, 12.75, 9.7, 2.5), (-2.6, 13.6, 12.7, 8.9, 2.5), (-5.2, 10.6, 12.4, 7.6, 2.5)]
# The snout's rows of scales: the upper edge, the length, how much the next row laps over, how steeply they stand off (each row lies on the one under
# it), where the plates of a side lie across it and how many of them the bonnet has without armour.
SNOUT_ROWS = [
    (13.9, 5.7, 1.9, 0.04, ((1.7, 4.8), (4.8, 8.0), (8.0, 11.2)), 2),
    (9.2, 6.7, 2.4, 0.12, ((1.5, 4.7), (4.7, 8.2), (8.2, 12.3)), 2),
    (4.3, 7.4, 2.7, 0.14, ((1.5, 5.2), (5.2, 9.6), (9.6, 14.1)), 2),
    (-0.7, 7.8, 0.9, 0.16, ((1.5, 6.2), (6.2, 10.9), (10.9, 14.9)), 2),
]


def yard(m, seed):
    """A smith with the shells of the back at hand, and the list its parts go to."""
    parts = []
    y = Smith(parts.append, seed, m["edge"], m["worn"])
    y.snout, y.hump, y.rump = Shell(SNOUT), Shell(HUMP), Shell(RUMP)
    return y, parts


def nails(rng, w, v, r=0.42):
    """Where a scale w wide is nailed, v of the way down it: one or two, never quite in line."""
    across = (rng.uniform(-0.15, 0.15),) if w < 4.4 else (-0.52 + rng.uniform(-0.08, 0.08), 0.5 + rng.uniform(-0.08, 0.08))
    return [(u, v + rng.uniform(-0.04, 0.04), r * rng.uniform(0.9, 1.1)) for u in across]


def lay(y, m, tag, shell, spans, q, long, cover, mats, **k):
    """A row of scales, one to each stretch (s0, s1); a stretch with a third place names its metal."""
    for i, span in enumerate(spans):
        w = abs(span[1] - span[0]) - 0.22
        mat = m[span[2]] if len(span) > 2 else m[y.rng.choice(mats)]
        kw = {"turn": y.rng.uniform(-2.2, 2.2), "rivets": nails(y.rng, w, min(0.72, (cover + 1.3) / long)), **k}
        y.scale(f"{tag}{i}", shell, q + y.rng.uniform(-0.2, 0.2), (span[0] + span[1]) / 2, w, long * y.rng.uniform(0.97, 1.05), mat, cover, **kw)


def sided(spans):
    """Stretches of the left side (+) and mirrored on the right."""
    return [*spans, *[(-s[1], -s[0], *s[2:]) for s in spans]]


def rear_wall(y):
    """The wall that closes the back over the bed: q down it from the rump's end, s across."""
    return Wall(lambda q, s: (s, 10.4 - q, -4.85 - 0.04 * q), (0, 0, -1))


def rim_at(z):
    """The height of the rim's middle at z."""
    t = min(1.0, max(0.0, (RIM_Z[0] - z) / (RIM_Z[0] - RIM_Z[1])))
    return RIM_LOW + RIM_FALL * (1 - t) ** 2 - 0.6 * t ** 6


def flank_at(z):
    """How high the boards of the sides stand at z: to the rump's eaves, then to the rim."""
    return curve_at(sorted(RUMP), z)[2] - 0.3 if z > RIM_Z[0] else rim_at(z) + 0.2


def knee_at(z, side=1):
    """The knee's middle at z, how thick it is there and its upward normal."""
    x, h, thick = curve_at(KNEE, z)
    a, b = curve_at(KNEE, z - 0.3), curve_at(KNEE, z + 0.3)
    up = V((0, 0.6, a[1] - b[1])).normalized()
    return V((side * x, h, z)), thick, up
