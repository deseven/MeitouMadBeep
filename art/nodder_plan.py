"""The Keg's measures and the few shapes the drillers' kit lacks (rolled beams, worn plates, bolted plates on them): what build_nodder.py (its frame, bumper, bed and
axles), nodder_body.py (what stands on the frame), nodder_steam.py (what drives it) and nodder_kits.py (what it is fitted with) share. Import it with *.

The vehicle's space: units of 10 cm, x across (+x the left), y up, z forward, the origin in the physics box's middle; the ground is at y -6.7. Wheels, seats, the
engine, the boiler, the water's tank, the bunker, the lamps and the chimney's mouth stand in src/MadBeep/Vehicles/Nodder.cs as well.
"""
import math

import rigkit as wk
from blendkit import tiled_material
from rigkit import Frame, Mould, V

# The wheels (+-x, z), the hubs' height and the front ones' radius on the stock tyres; the rear ones are twins.
FRONT, REAR, HUB_Y, WHEEL_R = (10.0, 21.6), (9.4, -15.1), -3.0, 3.71
# The two lattice girders: +-x, foot and top, how far the foot rises to the tail's end; five bays between the axles, each axle in the middle of an open one.
GIRDER_X, LOW, TOP = 5.95, -4.7, -0.1
RISE = 1.9
# Their chords, tee irons: how wide, how thick, the stem's half thickness and its depth; how far the lower ones reach past a post into the bay of an axle.
CHORD, STUB = (1.6, 0.42, 0.24, 1.15), 0.8
BAY = (FRONT[1] - REAR[1]) / 5
NODES = [REAR[1] + BAY * (i - 1.5) for i in range(8)]
Z0, Z1 = NODES[0], NODES[-1]
# The riders: the seats' points (+-x, y, z), the driver at -x; the floor their feet are on, behind the front axle; the dash before them and the rail to hold on
# to: +-x of its feet, its height, its z.
SEAT_X, SEAT_Y, SEAT_Z = 3.05, -5.9, 11.6
FLOOR = SEAT_Y + 2.5
DASH_Z = 21.1
RAIL = V((6.3, 5.05, 20.35))
# The breast on the front sill: the back of its foot (y, z), its top, how much it leans back, half its width; the lamps let into it.
BREAST, BREAST_TOP, LEAN, BREAST_X = (-0.55, Z1 + 0.08), 3.9, 0.18, 6.7
LAMP = V((5.05, 1.75, 26.2))
# The boiler, on the right behind the driver: the middle of its foot, its radius, its wall's height. It stands on the right girder and on a bearer outside it (its x),
# which two brackets on the girder (their z) hold.
BOILER, BOILER_R, BOILER_H = V((-7.7, TOP + 0.05, 3.2)), 4.0, 9.0
BEARER_X, BRACKETS = -11.8, (9.0, -2.6)
# The engine beside it between the girders (SteamEngine.cs draws it): the middle of its crankshaft, its cylinders ahead, its flywheel on the left; the two bearers (z)
# its rails stand on, their undersides RAILS below the shaft.
SHAFT, RAILS, BEARERS = V((0.2, 0.35, -2.1)), 1.8, (5.4, -3.3)
# The chimney behind the boiler: its axis (x, z), its radius, its mouth's height: over the heads on the bed's benches, well to the side of a gun that shoots ahead.
STACK, STACK_R, MOUTH = (-9.4, -4.9), 0.95, 15.3
# The two tanks low between the girders behind the engine, one on either side of the chain's case (+-x from, to; y; z): the left one is the water's, the right one the
# foot of the coal's bunker. The bin over that one, before the headboard, by its outer faces: from the chain's case to the girder's outer edge; z; its front's height
# and its back's.
TANK_X, TANK_Y, TANK_Z = (0.9, 5.0), (-3.7, -0.5), (-11.0, -5.7)
BIN_X, BIN_Z, BIN_Y = (-0.78, -6.72), (-8.24, -5.56), (2.9, 4.2)
# The bed's floor, its half width (between the twins) and its ends; the headboard at its front: how high it is.
BED_Y, BED_X, BED_Z0, BED_Z1 = TOP + 1.0, 6.5, Z0 - 0.3, -9.4
HEAD_Y = 8.2
# The mudguards over the twins: inner and outer edge, the underside of their flat part: clear of the off-road tyres when the springs are down.
GUARD_X, GUARD_Y = (7.05, 12.0), 2.15
# What the bed takes: the benches' riders (their seats' points: +-x, y, the rows' z), the foot of a gun and the point of its gunner's low seat.
BENCH_X, BENCH_Y, ROWS = 3.2, BED_Y, (-17.3, -24.7)
GUN, GUNNER = V((-2.4, 10.0, -22.0)), V((3.2, BED_Y - 2.5, -24.0))
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def finishes():
    """The kit's materials in this vehicle's colours: all its iron warm and brown (the game's noon is bright and its shade blue), a greyer plate before the riders,
    the tank pale as bone, and rust-brown for straps and rings."""
    m = wk.materials("sand", "lead")
    for key, tint in {"frame": (0.256, 0.218, 0.180), "iron": (0.262, 0.247, 0.232), "lead": (0.47, 0.47, 0.445), "raw": (0.415, 0.420, 0.405), "burnt": (0.52, 0.50, 0.47),
                      "flange": (0.335, 0.262, 0.208), "deck": (0.275, 0.255, 0.232), "rope": (0.43, 0.425, 0.43), "canvas": (0.43, 0.42, 0.395), "other": (0.375, 0.315, 0.245), "wood": (0.53, 0.468, 0.398), "sheet": (0.365, 0.268, 0.222), "paint": (0.50, 0.45, 0.375)}.items():
        m[key]["tint"] = tint
    m["plate"] = tiled_material("Plate", "Scratch_C_82.dds", 15, None, rough=0.85, tint=(0.405, 0.352, 0.318))
    m["coal"] = tiled_material("Coal", "steel.png", 5, own=True, rough=0.9, tint=(0.185, 0.185, 0.197))
    return m


def ibeam(x, mat, a, b, up, w, h, f=0.32, e=0.22, w1=None, h1=None, tone=1.0, caps=(True, True)):
    """A heavy rolled I-beam from a to b: w its flanges' width, h its depth (towards up), f the flanges' thickness, e the web's half one."""
    a, b = V(a), V(b)
    ex, ey, _ = wk._axes(b - a, up)

    def ring(p, w, h):
        return [p + ex * u + ey * v for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + f), (e, -h / 2 + f), (e, h / 2 - f), (w / 2, h / 2 - f), (w / 2, h / 2), (-w / 2, h / 2),
                                                 (-w / 2, h / 2 - f), (-e, h / 2 - f), (-e, -h / 2 + f), (-w / 2, -h / 2 + f))]
    w1, h1 = w1 or w, h1 or h
    x.loft([ring(a, w, h), ring(a.lerp(b, 0.5), (w + w1) / 2, (h + h1) / 2), ring(b, w1, h1)], mat, caps, points=[0.95, 0.95, 1.15, 0.8, 0.8, 1.05, 1.02, 1.02, 1.05, 0.8, 0.8, 1.15],
           tones=[tone * wk._off(0.07) for _ in range(3)])


def nut(x, at, out, mat, r=0.34, h=None, tone=1.2):
    """A nut, plainer than the kit's: for the many small ones."""
    out = wk._dir(out)
    x.turned(V(at) - out * 0.05, out, [(0, r), (r * 0.66 if h is None else h, r * 0.84)], mat, 6, (False, True), tones=[0.82, tone], caps_tone=(1.0, 1.15), start=wk.RNG.uniform(0, 1))


def plate(x, mat, corners, out, thick, bolts=(), lift=0.0, tone=1.05, stud=None, r=0.34):
    """A flat plate over game corners (in order round), thick towards out from lift over them; bolts: game points on it that get a bolt."""
    out = V(out).normalized()
    x.loft([[V(c) + out * w for c in corners] for w in (lift, lift + thick)], mat, points=[1.0] * len(corners), tones=[0.9 * tone, 1.15 * tone], caps_tone=(0.8, tone))
    for p in bolts:
        nut(x, V(p) + out * (lift + thick), out, stud or mat, r, r * 0.62, 1.3)


def skin(x, mat, grid, thick=0.32, out=Z, tone=1.0, rim=0.72, edge=None, back=0.62):
    """A worn plate over a grid of points [row][column], which are its back: thick towards out, also where it is bent; dark at its rim, uneven over its middle.
    edge: its edges' material."""
    p = [[V(q) for q in row] for row in grid]
    nv, nu = len(p) - 1, len(p[0]) - 1
    way = [[(p[j][i + 1] - p[j][i]).cross(p[j + 1][i + 1] - p[j][i + 1]).normalized() for i in range(nu)] for j in range(nv)]
    turn = 1 if sum((w for row in way for w in row), V((0, 0, 0))).dot(V(out)) > 0 else -1

    def over(j, i):
        near = [way[a][b] for a in (j - 1, j) for b in (i - 1, i) if 0 <= a < nv and 0 <= b < nu]
        n = sum(near, V((0, 0, 0))).normalized()
        return p[j][i] + n * turn * thick / max(0.55, min(n.dot(w) for w in near))
    q = [[over(j, i) for i in range(nu + 1)] for j in range(nv + 1)]
    us, vs = [[0.0] for _ in p], [[0.0] for _ in p[0]]
    for j in range(nv + 1):
        for i in range(nu):
            us[j].append(us[j][-1] + (p[j][i + 1] - p[j][i]).length)
    for i in range(nu + 1):
        for j in range(nv):
            vs[i].append(vs[i][-1] + (p[j + 1][i] - p[j][i]).length)
    k = 1 / mat["tile"]
    tones = [[tone * wk._off(0.08) * (rim if i in (0, nu) or j in (0, nv) else 1.0) for i in range(nu + 1)] for j in range(nv + 1)]
    x.new()
    for j in range(nv):
        for i in range(nu):
            ids = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
            uv = [((us[a][b] - us[a][-1] / 2) * k, -vs[b][a] * k) for a, b in ids]
            x.face([q[a][b] for a, b in ids], mat, uv, [tones[a][b] for a, b in ids], way[j][i] * turn)
            x.face([p[a][b] for a, b in ids], mat, uv, back * tone, way[j][i] * -turn)
    round_ = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)] + [(j, 0) for j in range(nv, 0, -1)]
    mid = sum((c for row in p for c in row), V((0, 0, 0))) / ((nu + 1) * (nv + 1))
    for (a, b), (c, d) in zip(round_, round_[1:] + round_[:1]):
        e = (p[c][d] - p[a][b]).cross(q[a][b] - p[a][b])
        x.face([p[a][b], p[c][d], q[c][d], q[a][b]], edge or mat, None, 1.2, e if e.dot(p[a][b] - mid) > 0 else -e)


def strap(x, mat, path, side, w, t, tone=1.1):
    """A flat iron bent along path, w wide along side, t thick over the path (to the left of its way seen against side)."""
    p, side = [V(c) for c in path], V(side).normalized()
    rings = []
    for i, c in enumerate(p):
        a, b = (c - p[i - 1]).normalized() if i else None, (p[i + 1] - c).normalized() if i < len(p) - 1 else None
        d = ((a or b) + (b or a)).normalized()
        n = side.cross(d).normalized() * (t / max(0.5, d.dot(b or a)))
        rings.append([c + side * u * w / 2 + n * v for u, v in ((-1, 0), (1, 0), (1, 1), (-1, 1))])
    x.loft(rings, mat, points=[0.85, 0.85, 1.25, 1.25], tones=[tone * wk._off(0.06) for _ in rings])


def coil(x, mat, at, axis, big, r, turns, seed=0):
    """A coil of rope or wire, its middle at at: turns laid on each other along axis, none quite like the last."""
    ex, ey, w = wk._axes(axis)
    n = 14
    for i in range(turns):
        k, c = big * (1 + 0.05 * math.sin(i * 2.3 + seed)), V(at) + w * r * 1.7 * (i - (turns - 1) / 2) + ex * 0.12 * math.sin(i * 1.7 + seed)
        rings = []
        for j in range(n + 1):
            a = math.tau * j / n
            o = ex * math.cos(a) + ey * math.sin(a)
            rings.append([c + o * (k + r * math.cos(b)) + w * r * math.sin(b) for b in (math.tau * q / 5 for q in range(5))])
        x.loft(rings, mat, (False, False), tones=[wk._off(0.1) for _ in range(n)] + [1.0])


def plank(x, m, a, b, up, w, t, tone=1.0):
    """A thick plank from a to b, w wide and t thick towards up, its long edges worn."""
    a, b = V(a), V(b)
    ex, ey, _ = wk._axes(b - a, up)
    ring = lambda p: [p + ex * u + ey * v for u, v in ((-w / 2, 0), (w / 2, 0), (w / 2, t - 0.1), (w / 2 - 0.12, t), (-w / 2 + 0.12, t), (-w / 2, t - 0.1))]
    x.loft([ring(p) for p in (a, a.lerp(b, 0.5), b)], m["wood"], points=[0.8, 0.8, 1.0, 1.2, 1.2, 1.0], tones=[tone * wk._off(0.08) for _ in range(3)], caps_tone=(0.8, 0.8))


def upright_grating(name, m, f, w, h, pitch=1.3):
    """A piece of floor grating on edge: a frame of flat iron, its bars upright, a tie across."""
    x = Mould(name)
    for v in (-h / 2 + 0.25, h / 2 - 0.25):
        x.box(f, w, 0.5, 0.62, m["frame"], 0.06, v=v, tone=1.2)
    for u in (-w / 2 + 0.25, w / 2 - 0.25):
        x.box(f, 0.5, h - 1.0, 0.62, m["frame"], 0.06, u=u, tone=1.2)
    n = round((w - 1.0) / pitch)
    for i in range(n):
        x.box(f, 0.4, h - 0.9, 0.42, m["deck"], 0.0, (False, False), z=0.1, u=-w / 2 + 0.5 + (w - 1.0) * (i + 0.5) / n, tone=wk._off(0.12) * 1.1)
    x.box(f, w - 0.9, 0.4, 0.2, m["deck"], 0.0, (True, False), z=0.0, tone=0.95)
    return [x.done()]


__all__ = [n for n in dir() if not n.startswith("__") and n not in ("math", "wk")]
