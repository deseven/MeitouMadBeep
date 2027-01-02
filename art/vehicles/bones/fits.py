"""What is bolted to the Bones: an engine's exhaust and bearers, the scrap armour."""
import math

from mathutils import Vector, noise

from common.blendkit import box, hull, vary
from common.formkit import V, crumple, grid, lined, revolve
from vehicles.bones.form import BEARER_Y, BEARERS, ENGINES, EXHAUST_END, KNEE, RNG, crossing
from vehicles.bones.frame import shoulder_blade
from vehicles.bones.frames import hoop, limb, spline, wrap


def exhaust(m, add, side):
    """The one exhaust along a side (-1 the right): from the collector behind the rider's foot out round the shin and back to a flared mouth beyond
    the hub, hung by a strap from the knee's pin. Returns the collector's mouth."""
    ex, ey, ez = EXHAUST_END
    start = (side * 2.42, -4.42, -3.0)
    add(limb("tail", [(*start, 0.29), (side * 2.5, -4.44, -4.0, 0.29), (side * 2.68, -4.42, -5.0, 0.31)], m["pipe"], 9, 2, round_=0.0))
    a, b = V((side * 2.67, -4.42, -4.9)), V((-side * ex, ey, ez))
    n = (b - a).length
    ob = revolve("mouth", tuple(a), tuple(b - a), [(0.0, 0.34), (0.12, 0.36), (0.3 * n, 0.42), (0.62 * n, 0.5), (0.92 * n, 0.57), (n, 0.64)], m["pipe"], 12, thickness=0.09)
    add(lined(crumple(ob, 0.05, 0.6, side), m["hole"], m["pipe"]))
    add(hoop("mouth_band", tuple(a + (b - a) * 0.04), tuple(b - a), 0.38, 0.1, m["iron"], 11, 4))
    x, y, z = KNEE
    add(limb("hanger", [(side * (x + 0.58), y + 0.05, z, 0.2, 0.06), (side * 2.7, y - 0.4, z - 0.03, 0.17, 0.06), (side * 2.82, -4.4, z - 0.06, 0.17, 0.06), (side * 2.5, -4.77, z - 0.08, 0.17, 0.06), (side * 2.15, -4.68, z - 0.08, 0.17, 0.06)],
             m["iron"], 5, 2, up=(1, 0, 0), round_=0.0))
    return start


def build_fitting(m, key):
    parts = []
    add = parts.append
    e = ENGINES[key]
    side, size, turn = e["side"], e["size"], -1 if e.get("turn") else 1
    stubs = [(p[0] * size * turn, BEARER_Y + e["up"] + p[1] * size, e["ahead"] + p[2] * size * turn) for p in e["stubs"]]
    start = exhaust(m, add, side)
    # Under the boughs from the other side, behind the engine, into the collector.
    across = [(-side * 2.2, -4.62, -2.0), (-side * 1.1, -4.88, -2.45), (side * 0.8, -4.88, -2.6), (side * 1.9, -4.62, -2.85), (side * 2.36, -4.44, -3.3)]
    beside = [(side * 2.58, -4.05, -1.45), (side * 2.52, -4.36, -2.0), start]

    def header(i, run, r=0.25):
        add(limb(f"header{i}", [(*p, r) for p in run], m["pipe"], 8, 2, round_=0.0))

    def sleeve(i, at, way, r=0.31):
        way = V(way).normalized()
        add(limb(f"sleeve{i}", [(*(V(at) - way * 0.2), r), (*(V(at) + way * 0.22), r)], m["iron"], 8, 1, round_=0.0))
    if key == "flattwin":
        for i, p in enumerate(stubs):
            header(i, [p] + (beside if p[0] * side > 0 else [(-side * 2.58, -4.05, -1.45)] + across))
            sleeve(i, p, (0, 0, -1))
    elif turn < 0:
        for s in (-1, 1):
            bank = sorted((p for p in stubs if p[0] * s > 0), key=lambda p: p[2])
            header(s + 1, [(s * 2.62, -3.95, bank[-1][2] - 0.1), (s * 2.6, -3.95, -1.1)] + (beside if s == side else [(s * 2.58, -4.05, -1.45)] + across))
            for i, p in enumerate(bank):
                # The hindmost of the six goes over the rider's toes first.
                run = [p, (s * 2.5, p[1] - 0.06, 0.5), (s * 2.62, -3.42, 0.95), (s * 2.62, -3.92, 1.0)] if p[2] < 0.6 else [p, (s * 2.55, -3.32, p[2] + 0.05), (s * 2.62, -3.92, p[2])]
                header(f"{s}{i}", run, 0.17)
        # The blocks its sump lies on.
        top = BEARER_Y + e["up"] + 0.78 * size
        for i, z in enumerate((BEARERS[0] - 0.18, BEARERS[1])):
            add(hull(f"block{i}", [(x, y, z + dz) for y, w in ((BEARER_Y - 0.1, 1.0), (top, 0.62)) for x in (-w, w) for dz in (-0.24, 0.24)], m["pole"], 0.0))
    elif key == "thumper":
        # Its silencer stands under the tank: a bend leads out between the ribs and down before the foot.
        x, y, z = stubs[0]
        header(0, [(x, y - 0.12, z), (x + 0.05, y + 0.2, z - 0.1), (1.72, y + 0.3, 2.02), (2.3, y - 0.05, 1.95), (2.6, -1.6, 1.75), (2.62, -3.2, 1.45), (2.6, -3.93, 0.7), (2.6, -3.95, -1.1)] + beside, 0.23)
        add(box("gear_case", (-1.0, -3.75, -2.6), (0.0, -2.5, -1.95), m["worn"], 0.08))
    else:
        for i, p in enumerate(stubs):
            sleeve(i, p, (0, 0, -1), 0.27 if size < 0.75 else 0.32)
            if key == "four":
                header(i, [p, (-1.12, -4.12, -2.1), (-1.55, -4.62, -2.65), (-2.36, -4.44, -3.3)], 0.24)
            elif p[0] < 0:
                header(i, [p, (-1.22, -3.92, -1.2), (-1.15, -4.2, -1.95), (-1.2, -4.6, -2.5), (-1.75, -4.66, -2.85), (-2.36, -4.44, -3.35)], 0.2)
            else:
                header(i, [p, (p[0] * 0.95, -3.92, -1.2), (p[0] * 0.8, -4.2, -1.95), (0.1, -4.68, -2.45), (-0.95, -4.76, -2.6), (-1.75, -4.66, -2.85), (-2.36, -4.44, -3.35)], 0.2)
        if key == "four":
            # Its pan is shallow ahead: a block fills up to it.
            add(hull("block", [(x, y, BEARERS[0] - 0.1 + dz) for y, w in ((BEARER_Y - 0.1, 1.05), (-3.6, 0.8)) for x in (-w, w) for dz in (-0.24, 0.24)], m["pole"], 0.0))
    if e["back"]:
        # The drive from its gears to the shaft.
        x, y, z = e["back"]
        add(limb("drive", [(x, y, z, 0.42), (x, y, z - 0.35, 0.36), (-0.75, (y - 2.8) / 2, min(z - 0.7, -2.55), 0.24), (-0.92, -2.8, -3.05, 0.24)], m["iron"], 8, 2, round_=0.0))
    return parts


# --- the scrap armour ---------------------------------------------------------------------------------------------------------------------

# A leg guard's two ribs in its own plane: across (+ outward), up, half width, half thickness.
GUARD_IN = [(-1.02, 3.2, 0.17, 0.14), (-1.12, 2.5, 0.22, 0.17), (-1.2, 1.3, 0.26, 0.2), (-1.22, 0.0, 0.27, 0.2), (-1.16, -1.4, 0.26, 0.2), (-1.04, -2.5, 0.22, 0.17), (-0.92, -3.15, 0.17, 0.14)]
GUARD_OUT = [(1.2, 3.12, 0.17, 0.14), (1.32, 2.5, 0.22, 0.17), (1.42, 1.3, 0.26, 0.2), (1.44, 0.0, 0.27, 0.2), (1.34, -1.4, 0.26, 0.2), (1.14, -2.5, 0.22, 0.17), (1.0, -3.1, 0.17, 0.14)]


def leg_guard(m, add, s):
    """What keeps bolts off a leg: a hide laced between two ribs that two bars hold apart; it stands before the knee and the engine's head on a stay
    from the frame's first rib and one from the bough."""
    middle = Vector((s * 3.36, -0.42, 2.92))
    across = Vector((s * 0.87, 0, -0.49)).normalized()
    up = Vector((0, 0.98, -0.2))
    up = (up - across * up.dot(across)).normalized()
    out = across.cross(up)
    out *= math.copysign(1, out.z)

    def at(a, b, h=0.0):
        return middle + across * a + up * b + out * (h - 0.16 * a * a)
    ribs = []
    for name, way in (("in", GUARD_IN), ("out", GUARD_OUT)):
        pts = [(a, b + RNG.uniform(-0.08, 0.08), w, h) for a, b, w, h in way]
        ob = limb(f"guard_{name}{s}", [(*at(a, b), w, h) for a, b, w, h in pts], m["bone"], 7, 3, up=tuple(out), rough=0.05, size=0.7, seed=(7.6 if name == "in" else 10.4) + 3 * s, round_=0.5)
        vary(ob, RNG, (0.92, 1.0))
        add(ob)
        ribs.append(spline(pts, 8))

    def edge(k, b):
        """Where rib k (0 the inner) is across at the height b."""
        (a0, b0, *_), (a1, b1, *_) = next((p, q) for p, q in zip(ribs[k], ribs[k][1:]) if q[1] <= b <= p[1])
        return a0 + (a1 - a0) * (b0 - b) / max(1e-6, b0 - b1)
    # The hide: drawn to the ribs at its holes, slack between them.
    holes = [1.9, 1.15, 0.4, -0.35, -1.1, -1.85]
    rows, lines = [], [2.28] + [b for pair in zip(holes, [(p + q) / 2 for p, q in zip(holes, holes[1:])] + [-2.25]) for b in pair]
    for b in lines:
        gap = 0.24 if b in holes else 0.36
        a0, a1 = edge(0, b) + gap, edge(1, b) - gap
        rows.append([tuple(at(a0 + (a1 - a0) * f, b, 0.08 + 0.42 * (1 - (2 * f - 1) ** 2) * min(1.0, (a1 - a0) / 1.6) + 0.05 * noise.noise(Vector((f * 2.2, b * 0.9, s * 3))))) for f in (0, 0.12, 0.3, 0.5, 0.7, 0.88, 1)])
    add(lined(grid(f"guard_hide{s}", rows, m["pelt"], 0.09, outward=tuple(at(0, 0, -3))), m["raw"], m["raw"]))
    for b in holes:
        for k, side in ((0, -1), (1, 1)):
            a = edge(k, b)
            way = [(-0.52, 0.02), (-0.4, 0.21), (-0.06, 0.27), (0.2, 0.2), (0.32, 0.06), (0.3, -0.1), (0.1, -0.24), (-0.28, -0.2)]
            add(limb(f"lace{k}{s}", [(*at(a + side * x, b + 0.02 * i + RNG.uniform(-0.02, 0.02), h), 0.10, 0.04) for i, (x, h) in enumerate(way)], m["raw"], 4, 1, up=tuple(out), round_=0.0))
    # The bars that hold the ribs apart, the pole on its back and the two stays.
    for i, b in enumerate((2.66, -2.62)):
        tilt = RNG.uniform(-0.07, 0.07)
        add(limb(f"guard_bar{i}{s}", [(*at(-1.62, b - tilt, 0.36), 0.15), (*at(0.1, b + 0.03, 0.34), 0.17), (*at(1.86, b + tilt, 0.36), 0.14)], m["pole"], 6, 2, rough=0.05, size=0.6, seed=4 * s + i, round_=0.0))
        for k in (0, 1):
            slant = (up + across * (0.8 if i == k else -0.8)).normalized()
            add(wrap(f"guard_tie{i}{k}{s}", tuple(at(edge(k, b), b, 0.17)), tuple(slant), 0.36, m["raw"], 3, 0.17, 8, squash=1.12, rng=RNG, up=tuple(out)))
    add(limb(f"guard_pole{s}", [(*at(0.12, 3.1, -0.42), 0.14), (*at(0.05, 0.4, -0.3), 0.17), (*at(0.12, -3.05, -0.42), 0.15)], m["pole"], 6, 2, rough=0.05, size=0.6, seed=s, round_=0.0))
    for name, a, b, bow in (("stay_up", (s * 1.45, 1.12, 3.55), at(0.62, 1.35, -0.62), 0.0), ("stay_low", (s * 1.5, -3.98, 3.72), at(0.42, -3.08, -0.38), 0.14)):
        add(limb(f"{name}{s}", [(*a, 0.17), (*(V(a).lerp(V(b), 0.5) + Vector((0, 0.05, bow))), 0.18), (*b, 0.15)], m["pole"], 7, 2, rough=0.05, size=0.6, seed=2 * s, round_=0.0))
    for part in crossing(f"stay_tie_rib{s}", (s * 1.9, 1.12, 3.76), (-s * 0.1, 1, 0.1), 0.29, (s * 1.9, 1.12, 3.3), (s * 2.2, 0, -1.2), 0.17, m["raw"]) + crossing(
            f"stay_tie_pole{s}", tuple(at(0.08, 1.35, -0.33)), tuple(up), 0.16, tuple(at(0.08, 1.33, -0.6)), tuple(V(at(0.62, 1.35, -0.62)) - Vector((s * 1.45, 1.12, 3.55))), 0.17, m["raw"]):
        add(part)


def build_armour(m):
    parts = []
    for s in (-1, 1):
        leg_guard(m, parts.append, s)
    return parts


def build_armour_fork(m):
    """A flat shoulder blade each side of the front wheel, held off the fork's shank by a pole lashed to it and an iron from its shoe, its broad edge
    ahead: it goes down with the shank, past the sleeve."""
    parts = []
    for s in (-1, 1):
        root, edge = Vector((s * 2.26, 0.95, 7.72)), Vector((s * 2.26, -2.72, 10.15))
        along = edge - root
        out = (Vector((s, 0, 0)) - along * (s * along.x / along.length_squared)).normalized()
        across = out.cross(along.normalized())

        def place(x, t, lift):
            return tuple(root + along * t + across * x + out * (lift + 0.2 * math.sin(math.pi * min(1.0, max(0.0, t)))))
        parts.append(shoulder_blade(f"cheek{s}", m["bone"], place, 1.42, 420, 8.0 + s, left=s, ridge=0.75, hole=(0.4, 0.7, 0.24) if s > 0 else None))
        parts.append(limb(f"cheek_pole{s}", [(s * 2.34, -1.26, 6.36, 0.14), (s * 2.18, -1.06, 7.1, 0.15), (s * 1.92, -0.76, 8.5, 0.14)], m["pole"], 6, 2, rough=0.05, size=0.5, seed=s, round_=0.3))
        parts.append(wrap(f"cheek_tie{s}", (s * 2.03, -1.13, 6.87), (0, 1, -0.27), 0.42, m["raw"], 2, 0.24, 9, squash=0.98, rng=RNG, up=(0, 0.27, 1)))
        parts.append(limb(f"cheek_stay{s}", [(s * 1.8, -2.4, 7.4, 0.09, 0.2), (s * 2.12, -2.35, 8.0, 0.08, 0.18), (s * 2.2, -2.2, 9.0, 0.07, 0.17)], m["iron"], 5, 2, up=(0, 1, 0), round_=0.3))
    return parts
