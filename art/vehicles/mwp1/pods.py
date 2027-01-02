"""What hangs on the MWP1's joints (build.py): the cargo box, and the bar that holds an empty joint's cap shut. Each is made as it hangs on the left
shoulder, in the pod's own frame (x out from the body, y up, z along it; the origin on the joint's face), and turned from there to its other places
(PLACES, form.write).
"""
import math

from mathutils import Matrix, Vector

from kits.yardkit import cham
from vehicles.mwp1.form import SIDES, Yard, circle, weather

# How a pod made for the left shoulder comes to each of its places (Blender's axes: the game's -x, z, y): the right shoulder is it turned round, the back
# a quarter turned; "item" stands it on the ground, its middle over the origin.
PLACES = {
    "left": Matrix.Identity(4),
    "right": Matrix.Rotation(math.pi, 4, "Z"),
    "back": Matrix.Rotation(math.pi / 2, 4, "Z"),
    "item": Matrix.Translation((5.4, 0, 9.2)),
}


def coupling(y, m, out=(1, 0, 0)):
    """A pod's half of the joint, out from its face: a boss that goes into the joint's ring and a plate that is bolted to it."""
    w, up = Vector(out), Vector((0, 1, 0))
    y.turned("coupling", tuple(w * -0.08), out, [(0, 2.5), (0.12, 2.64), (0.7, 2.64)], m["steel"], 18)
    y.slab("coupling_plate", tuple(w * 0.34), up.cross(w), up, circle(4.3, 8, 0.5), 0.5, m["iron"], 0.1)


def bridge(y, m):
    """Over an empty joint: a forged bar across the cap, its feet on the joint's ring between two bolts, and the nut on the cap's stud that draws both
    together, as a boiler's manhole is shut."""
    iron, worn = m["iron"], m["edge"]
    d = Vector((0, math.cos(math.radians(18)), math.sin(math.radians(18))))
    y.beam("bar", [tuple(d * r + Vector((x, 0, 0))) for r, x in ((-3.42, 0.2), (-2.85, 0.24), (-2.0, 0.82), (2.0, 0.82), (2.85, 0.24), (3.42, 0.2))], (1.05, 0.44, 0.3), iron, 0.08, up=(1, 0, 0))
    y.turned("washer", (1.0, 0, 0), (1, 0, 0), [(0, 0.82), (0.16, 0.82)], worn, 12)
    y.turned("nut", (1.14, 0, 0), (1, 0, 0), [(0, 0.66), (0.42, 0.66), (0.5, 0.54)], iron, 6)
    y.turned("stud", (0.3, 0, 0), (1, 0, 0), [(0, 0.3), (1.6, 0.3), (1.7, 0.22)], worn, 8)


def cargo(m):
    """The cargo box: a chest of plates in a frame of angle iron, ribs up its outer side, hung from two bars on the joint's plate; its lid turns on hinges
    along the body's side and is locked outside; two straps with buckles hold it shut on the march."""
    parts = []
    y, iron, ochre, bare = Yard(parts.append, 41), m["iron"], m["ochre"], m["bare"]
    coupling(y, m)
    for s in SIDES:
        y.block(f"hanger{s}", (0.3, -6.9, s * 3.6 - 0.55), (1.15, 5.2, s * 3.6 + 0.55), iron, 0.12)
    y.block("chest_core", (1.05, -6.75, -8.35), (9.3, 5.6, 8.35), iron, 0)
    y.wall("chest_front", "+x", 9.3, cham(-8.5, -6.8, 8.5, 5.4), 0.5, ochre, 0.12, warp=0.05, cuts=3.3, dents=[(3.6, -3.4, 2.8, -0.28), (-7.0, 3.2, 2.4, -0.2)], lying=True)
    for s, way in ((1, "+z"), (-1, "-z")):
        y.wall(f"chest_end{s}", way, s * 8.35, cham(1.3, -6.8, 9.5, 5.4), 0.45, ochre, 0.12, warp=0.04, cuts=3.3, lying=True)
        for x, p in ((9.98, -1), (1.0, 1)):
            y.iron(f"corner{s}{x}", [(x, -7.05, s * 8.95), (x, 5.35, s * 8.95)], (p, 0, 0), (0, 0, -s), iron, w=1.1, t=0.2)
        y.iron(f"foot_end{s}", [(1.06, -7.1, s * 9.07), (9.94, -7.1, s * 9.07)], (0, 1, 0), (0, 0, -s), iron, w=1.0, t=0.2)
        y.rivets(f"corner_rivets{s}", [((9.98, h, s * 8.4), (1, 0, 0)) for h in (-5.4, -2.7, 0, 2.7, 4.7)] + [((x, h, s * 8.95), (0, 0, s)) for x in (9.45, 1.6) for h in (-5.4, -2.7, 0, 2.7, 4.7)], iron, 0.2, 0.12)
        y.grip(f"handle{s}", (3.9, -0.8, s * 8.8), (7.1, -0.8, s * 8.8), (0, 0, s * 0.78), bare, 0.2)
    y.iron("foot_front", [(10.1, -7.17, -9.0), (10.1, -7.17, 9.0)], (0, 1, 0), (-1, 0, 0), iron, w=1.0, t=0.2)
    for z in (-5.6, -1.9, 1.9, 5.6):
        y.block(f"rib{z}", (9.7, -6.3, z - 0.42), (10.2, 5.2, z + 0.42), iron, 0.12)
    # The lid: a plate with an iron skirt round it that laps over the chest.
    y.wall("lid", "+y", 6.05, cham(0.85, -8.9, 10.1, 8.9, 0.4), 0.5, ochre, 0.14, warp=0.05, cuts=3.3, dents=[(6.0, -5.5, 2.8, -0.2)])
    for s in SIDES:
        y.block(f"skirt{s}", (0.8, 5.35, min(s * 8.75, s * 9.1)), (10.1, 6.3, max(s * 8.75, s * 9.1)), iron, 0.07)
    y.block("skirt_front", (9.95, 5.28, -9.02), (10.28, 6.24, 9.02), iron, 0.07)
    for i, z in enumerate((-6.6, 6.6)):
        y.turned(f"lid_hinge{i}", (0.95, 6.15, z - 1.2), (0, 0, 1), [(0, 0.36), (2.4, 0.36)], bare, 8)
        y.flat(f"hinge_strap{i}", [(1.0, 6.5, z), (1.4, 6.66, z), (4.2, 6.66, z)], (0, 0, 1), iron, w=1.0, t=0.18)
    y.flat("hasp", [(9.4, 6.62, 0), (10.38, 6.62, 0), (10.42, 3.7, 0)], (0, 0, 1), iron, w=1.1, t=0.16)
    y.block("lock", (10.3, 2.2, -0.62), (10.82, 3.75, 0.62), bare, 0.12)
    for s in SIDES:
        z = s * 3.75
        y.flat(f"strap{s}", [(0.72, 5.6, z), (0.78, 6.72, z), (10.3, 6.72, z), (10.42, 5.3, z), (10.0, 4.4, z), (10.0, -5.4, z), (10.2, -6.0, z), (10.2, -7.0, z), (9.8, -7.32, z), (1.1, -7.32, z)], (0, 0, 1), m["strap"], w=1.05, t=0.14, bevel=0)
        for k in (0, 1):
            y.block(f"buckle{s}{k}", (10.0, 0.5 + 1.1 * k, z - 0.8), (10.24, 0.8 + 1.1 * k, z + 0.8), bare, 0.05)
            y.block(f"buckle_side{s}{k}", (9.96, 0.56, z + (2 * k - 1) * 0.72 - 0.13), (10.19, 1.84, z + (2 * k - 1) * 0.72 + 0.13), bare, 0.04)
        y.flat(f"strap_end{s}", [(10.1, 1.3, z), (10.2, 0.3, z), (10.13, -1.7, z)], (0, 0, 1), m["strap"], w=0.95, t=0.1, bevel=0)
    return parts


def cargo_dirt(place):
    low = 9.2 if place == "item" else 0.0
    return weather(low - 9.0, low + 1.0, 0.78, rust=[], seed=7.0)
