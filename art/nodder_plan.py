"""The Nodder's measures and the few shapes the drillers' kit lacks (rolled beams, bolted plates on them): what build_nodder.py (its frame, places, tank and
bed) and nodder_pump.py (the pump over it) share. Import it with *.

The vehicle's space: units of 10 cm, x across (+x the left), y up, z forward, the origin in the physics box's middle; the ground is at y -6.7. Wheels, seats, the
engine, the lamp, the flare's mouth and the pump's motion stand in src/MadBeep/Vehicles/Nodder.cs as well.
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
# The riders: the seats' points (+-x, y, z), the driver at -x; the floor their feet are on, behind the front axle.
SEAT_X, SEAT_Y, SEAT_Z = 3.05, -5.9, 11.6
FLOOR = SEAT_Y + 2.5
# The pump stands left of the middle, so that the tank has its place on the right and one looks past both: its plane, the engine under it (the middle of its foot).
PUMP_X, ENGINE = 2.2, V((1.9, -0.9, 3.2))
# The post's feet (their distance from the pump's plane, their z ahead and behind) on the cross beams' tops, the legs' heads under the cap: wide enough at
# every height for the widest engine of the bay (the V10 diesel) to stand between them.
FOOT_X, FOOT_Y, FOOT_Z = 7.0, 1.2, (9.0, -2.6)
HEAD_X, HEAD_Y, HEAD_Z = 3.3, 8.8, (6.6, 5.0)
# The beam: its pin, how far its front end is up as it is drawn (degrees; it nods as much about that as the eccentrics move its tail), from the pin to the
# cables and to the tail's pin.
PIN, TILT, REACH, TAIL = V((PUMP_X, 11.4, 5.8)), 2.5, 18.0, 10.9
CABLE_Z = PIN.z + REACH
_a = math.radians(TILT)
ALONG, OVER = V((0, math.sin(_a), math.cos(_a))), V((0, math.cos(_a), -math.sin(_a)))
TAIL_PIN = PIN - ALONG * TAIL + OVER * 0.2
# The cranks' shaft; the eccentrics' throw: as drawn they stand ahead of it.
THROW = 0.65
SHAFT = V((PUMP_X, 3.7, TAIL_PIN.z - THROW))
# The bed's floor, its half width (between the twins) and its ends.
BED_Y, BED_X, BED_Z0, BED_Z1 = TOP + 1.0, 6.5, Z0 - 0.3, -8.9
# The tank's foot, its radius and its wall's height; its line's place over the right rear wheels.
TANK, TANK_R, TANK_H = V((-7.7, TOP + 0.05, 3.2)), 4.0, 9.0
LINE_X, LINE_Y = -9.2, 3.6
# What the bed takes: the benches' riders (their seats' points: +-x, y, the rows' z), the foot of a gun on the well's head and the point of its gunner's low seat.
BENCH_X, BENCH_Y, ROWS = 3.2, BED_Y, (-17.3, -24.7)
GUN, GUNNER = V((-2.0, 12.3, -16.0)), V((3.2, BED_Y - 2.5, -24.0))
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def finishes():
    """The kit's materials in this vehicle's colours: all its iron warm and brown (the game's noon is bright and its shade blue), the beam a little darker than
    what carries it, the tank and the horse head's field pale as bone, and rust-brown for the head's rim, the flanges and the drill pipe's joints."""
    m = wk.materials("sand", "lead")
    for key, tint in {"frame": (0.256, 0.218, 0.180), "iron": (0.262, 0.247, 0.232), "lead": (0.47, 0.47, 0.445), "raw": (0.415, 0.420, 0.405), "burnt": (0.52, 0.50, 0.47),
                      "flange": (0.335, 0.262, 0.208), "deck": (0.275, 0.255, 0.232), "rope": (0.43, 0.425, 0.43), "canvas": (0.43, 0.42, 0.395), "other": (0.375, 0.315, 0.245), "wood": (0.53, 0.468, 0.398), "sheet": (0.365, 0.268, 0.222), "paint": (0.50, 0.45, 0.375), "cable": (0.215, 0.205, 0.195)}.items():
        m[key]["tint"] = tint
    m["beam"] = tiled_material("Beam", "greywall02.dds", 13, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.204, 0.174, 0.142))
    m["bone"] = tiled_material("Bone", "greywall02.dds", 24, "Scratch_C_13_n.dds", rough=0.85, tint=(0.585, 0.505, 0.385))
    m["plate"] = tiled_material("Plate", "Scratch_C_82.dds", 15, None, rough=0.85, tint=(0.45, 0.402, 0.395))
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


def curve(points, n=4):
    """A smooth line through points (n steps between two)."""
    p = [V(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(n):
            t = k / n
            out.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * 0.5)
    return out + [p[-2]]


def bundle(name, m, at, length, radius, ties, mat, under=None):
    """A rolled cloth along z in its rope: it sags a little, bulges between the ties and shows the sheet's loose edge and the roll's end. under: a pipe
    (its middle, its radius) the ties run round as well."""
    x, at, n = Mould(name), V(at), 11
    cuts = sorted([-length / 2, length / 2] + [t + e for t in ties for e in (-0.62, 0.0, 0.62)] + [(a + b) / 2 for a, b in zip(ties, ties[1:])])
    size = lambda w: 0.84 if w in ties else 1.0 if abs(w) > length / 2 - 0.01 else 0.98 if any(abs(abs(w - t) - 0.62) < 0.01 for t in ties) else 1.05
    spot = lambda a, w, q: at + V((math.cos(a) * radius * q * 1.06, math.sin(a) * radius * q * (0.92 if math.sin(a) < 0 else 0.98), w))
    turns = [math.tau * i / n - 0.7 for i in range(n)]
    shape = lambda w, q: [spot(a, w, q * size(w) * wk._off(0.03)) for a in turns] + [spot(turns[0], w, q * size(w) * 1.13)]      # the last one is the loose edge, lying on the first turn
    rings = [shape(w, 1.0) for w in cuts]
    x.loft(rings, mat, (False, False), tones=[0.62 if w in ties else 1.0 for w in cuts], points=[0.75] + [1.0] * (n - 1) + [1.3])
    for w, ring, s in ((cuts[0], rings[0], -1), (cuts[-1], rings[-1], 1)):       # its ends: turns of the sheet, the inner ones deeper
        c = at + Z * w
        turn = [[c + (p - c) * q + Z * s * d for p in ring[:n]] for q, d in ((1.0, 0.0), (0.74, 0.04), (0.66, -0.3), (0.36, -0.14), (0.3, -0.5), (0.02, -0.5))]
        x.new()
        for (a, b), (t0, t1) in zip(zip(turn, turn[1:]), ((0.95, 1.2), (0.9, 0.5), (0.6, 1.0), (0.7, 0.4), (0.4, 0.35))):
            for i in range(n):
                four = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
                x.face(four, mat, None, [t0, t0, t1, t1], Z * s + (c - four[0]).normalized() * 0.5)
    for w in ties:
        c, ring = at + V((0, 0, w)), []
        for i in range(12):
            a = math.tau * (i + 0.5) / 12 - math.pi / 2                          # it closes underneath
            o = V((math.cos(a), math.sin(a), 0))
            p = V((under[0][0], under[0][1], c.z)) + o * (under[1] + 0.05) if under and o.y < 0 else c + o * (radius * 0.88 + 0.02)
            ring.append([p + o * u + Z * v for u, v in ((0, -0.2), (0.2, 0), (0, 0.2))])
        x.loft(ring + [ring[0]], m["rope"], (False, False), closed=False)
    return [x.done()]


__all__ = [n for n in dir() if not n.startswith("__") and n not in ("math", "wk")]
