"""What drives the Blade: the tray its batteries stand on and what holds them down, the socket they are charged through and the lead for it, what hangs a motor
on its axle, and what closes an axle without one. The game's space, as in build.py; what the code shares with it is in the constants marked "Blade.cs".
"""
import math

from kits import relickit as wk
from kits.relickit import Frame
from vehicles.blade.cast import V
from vehicles.blade.fit import SIDES, UP, belt, bolt

BATTERY, SECOND = V((-1.7, -2.0, -3.4)), V((2.6, -2.0, -1.2))                     # Blade.cs: the undersides of the bay's two batteries; the second is turned, its +x to the rear
HUB, FRONT, REAR, MOTOR = -3.0, 16.9, -13.8, -10.85                              # Blade.cs: the hubs at rest, the axles along z and the rear motor; the front one is in its axle
DOWN = 1.5                                                                    # Blade.cs: how far a motor's underside is under its shaft, which is as high as the hubs
LIES = {"light": 2.46, "medium": 2.79}                                         # how high over its underside a board across a battery lies
BOX = (2.6, -5.1)                                                               # where the cables meet: the box's middle, x and z
BOARDS = -2.03                                                                 # the top of the tray's boards
WALL = -8.5                                                                     # the bay's rear wall
CABLE = -9.05                                                                  # where the rear motor's cable goes up into that, z
LEAD = (2.62, 2.35)                                                             # the coil on it: x, y
EARTH = ((-5.035, -1.75, -5.0), (2.46, -1.75, 1.455))                             # where each battery's lead to the iron ends, on the tray's rims
GEAR = (-1.86, -12.25)                                                          # the rear axle's gear case: its middle, x, and how far ahead it reaches


def cable(x, m, points, r=0.15, bend=0.6, sides=5):
    x.soft = True
    x.pipe(points, r, m["cable"], sides, bend=bend, steps=1, caps=(False, False))


def gland(x, m, at, out, r=0.27):
    """Where a cable goes through iron."""
    x.soft = True
    x.turned(at, out, [(-0.05, r), (0.14, r), (0.24, r * 0.72)], m["raw"], 6, (False, True), tones=[0.7, 1.05, 1.2])


# --- the batteries' bay ------------------------------------------------------------------------------------------------------------------------

def tray(m, d):
    """Boards in a frame of iron, on two bars slung from the shell's edge: room for the big battery on the right and a small one on the left."""
    x = wk.Mould("tray")
    x.soft = False
    half, z0, z1 = 5.1, -8.35, 1.52
    for w in (-2.35, 2.35):
        z, low = BATTERY.z + w, BOARDS - 0.30
        x.bar((-7.0, low - 0.42, z), (7.0, low - 0.42, z), 0.95, 0.84, m["raw"], tones=[0.8, 0.8])
        for s in SIDES:
            top = float(d.of(z)[1]) + 0.2
            belt(x, [(s * 6.72, top, z - 0.50), (s * 6.72, low - 0.86, z - 0.50), (s * 6.72, low - 0.86, z + 0.50), (s * 6.72, top, z + 0.50)], (1, 0, 0), 0.5, 0.13, m["raw"], closed=False)
    wide = (2 * half - 0.2) / 6
    for i in range(6):
        u = -half + 0.1 + wide * (i + 0.5)
        x.box(Frame((u, BOARDS - 0.3, (z0 + z1) / 2), "+y", (0, 0, 1)), wide - 0.07, z1 - z0 - 0.1, 0.3, m["wood"], 0.05, tone=wk._off(0.16))
    for s in SIDES:
        x.bar((s * half, BOARDS + 0.02, z0 - 0.06), (s * half, BOARDS + 0.02, z1 + 0.06), 0.13, 0.78, m["raw"], tones=[0.95, 1.05])
    for z in (z0, z1):
        x.bar((-half - 0.03, BOARDS + 0.04, z), (half + 0.03, BOARDS + 0.04, z), 0.13, 0.76, m["raw"], tones=[1.0, 0.95])
    for at, along in zip(EARTH, ((0, 0, 1), (1, 0, 0))):                                         # the lugs for the batteries' leads to the iron
        lug = Frame(V(at), UP.cross(V(along)), UP)
        x.box(lug.moved(0, 0, -0.03), 0.62, 0.46, 0.10, m["copper"], 0.03, tone=1.4)
        bolt(x, m, lug.p(0.16, -0.05, 0.06), lug.out, 0.12)
    return [x.done()]


def loom(m):
    """The box the cables meet in, with those that are always there: from the motors, through the walls, and from the socket."""
    x, (u, z) = wk.Mould("loom"), BOX
    x.soft = False
    x.box(Frame((u, BOARDS, z), UP, (0, 0, 1)), 2.3, 1.5, 1.08, m["iron"], 0.05, tone=1.1)
    x.box(Frame((u, BOARDS + 1.1, z), UP, (0, 0, 1)), 2.5, 1.7, 0.16, m["raw"], 0.05, tone=0.95)
    for s in SIDES:
        bolt(x, m, (u + s * 0.95, BOARDS + 1.24, z), UP, 0.17)
    low = BOARDS + 0.62
    for at, out, way in (((4.45, -1.32, 1.7), (0, 0, -1), [(4.45, -1.32, 1.2), (4.5, -1.70, 0.3), (4.5, -1.74, -3.4), (4.45, low, z + 0.25), (u + 1.3, low, z + 0.25)]),
                         ((0.75, 0.55, WALL), (0, 0, 1), [(0.75, 0.55, WALL + 0.3), (0.8, 0.45, WALL + 0.75), (1.55, -1.2, WALL + 1.3), (u - 0.5, low, z - 1.6), (u - 0.5, low, z - 0.9)]),
                         ((4.35, 3.35, WALL), (0, 0, 1), [(4.35, 3.35, WALL + 0.2), (4.35, 3.0, WALL + 0.28), (4.3, -0.6, WALL + 0.35), (3.7, low, z - 1.9), (u + 0.5, low, z - 0.9)])):
        gland(x, m, at, out)
        cable(x, m, [at, *way])
    return [x.done()]


def charging(m):
    """The socket on the left shoulder over the bay, under a flap that keeps the sand out, and the lead for it, coiled on a peg in the bay's wall."""
    x, n = wk.Mould("charging"), V((0.35, 1, 0)).normalized()
    f = Frame(V((6.95, 5.15, -3.4)) + n * 0.1, n, (-1, 0.35, 0))                              # its up is where the flap's hinge is
    x.turned(f.p(0, 0, -0.8), n, [(0, 0.95), (0.78, 0.93), (0.86, 0.84), (0.86, 0.66), (1.22, 0.66)], m["raw"], 10, (False, True), tones=[0.6, 1.0, 1.15, 0.8, 0.9])
    lid = Frame(f.p(0, -0.03, 0.46), f.out - f.up * 0.06, f.up)
    x.turned(lid.at, lid.out, [(0, 0.80), (0.12, 0.80), (0.17, 0.72)], m["raw"], 10, tones=[0.8, 1.15, 1.25])
    x.soft = False
    x.box(lid.moved(0, 0.84, -0.10), 0.62, 0.30, 0.30, m["iron"], 0.05, tone=1.15)             # the hinge, a tab to lift it by
    x.box(lid.moved(0, -0.86, 0.01), 0.42, 0.34, 0.10, m["raw"], 0.03, tone=1.2)
    x.new()
    x.shift = (0.1, 0.62)                                                                  # where that texture is calm
    plate = lid.moved(0, 0, 0.19)
    x.face([plate.p(a * 0.40, b * 0.40) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], m["sign"], tones=1.0, out=n)
    for shape in ((0.16, 1.0), (-0.52, -0.08), (0.10, 0.10)), ((-0.16, -1.0), (0.52, 0.08), (-0.10, -0.10)):       # the lightning of the batteries' plates
        x.face([plate.p(a * 0.34, b * 0.34, 0.02) for a, b in shape], m["hole"], tones=0.5, out=n)
    x.soft = True
    (u, v), r, n_ = LEAD, 1.12, 16
    rings, tones = [], []
    for i in range(n_):                                                                     # five turns of it
        a = math.tau * i / n_
        o = V((math.sin(a), math.cos(a) * 1.06, 0))
        rings.append([V((u, v, WALL + 0.36)) + o * (r + q * math.cos(t)) + V((0, 0, q * math.sin(t))) for t, q in ((math.tau * j / 10, 0.30 if j % 2 else 0.20) for j in range(10))])
        tones.append(wk._off(0.06))
    x.loft(rings + rings[:1], m["cable"], caps=(False, False), tones=tones + tones[:1], side=[0.9, 1.1] * 5)
    x.soft = False
    top = v + 1.06 * r - 0.30
    x.bar((u, top - 0.16, WALL - 0.2), (u, top - 0.16, WALL + 0.80), 0.30, 0.22, m["raw"], tones=[0.8, 1.05])
    x.bar((u, top - 0.20, WALL + 0.74), (u, top + 0.22, WALL + 0.83), 0.30, 0.14, m["raw"], up=(0, 0, 1), tones=[1.0, 1.15])
    a = V((u - r - 0.02, v - 1.38, WALL + 0.40))                                             # its end hangs from the last turn, with the plug
    cable(x, m, [a + V((0.03, 1.45, 0)), a + V((0, 0.8, 0)), a - UP * 0.1], 0.14, 0.3)
    x.soft = True
    x.turned(a, (0, -1, 0), [(0, 0.17), (0.1, 0.24), (0.55, 0.26), (0.58, 0.36), (0.9, 0.36)], m["hole"], 8, tones=[1.0, 1.2, 1.2, 1.4, 1.2])
    x.turned(a - UP * 0.88, (0, -1, 0), [(0, 0.22), (0.28, 0.21)], m["copper"], 6, (False, True), tones=[1.3, 1.5])
    return [x.done()]


def held(m, size, second=False):
    """What holds a battery of a size down, round the middle of its underside: a board across it near either end, each drawn down by two rods through the tray; and its
    leads, one to the box, one to the iron. Their lower ends have room for a battery that is a little lower."""
    x, half, y = wk.Mould("held"), 2.25 if size == "light" else 2.35, LIES[size]
    far = 0 if size == "light" else 3.05
    for z in (-far - 0.66, far + 0.66):
        x.soft = False
        x.box(Frame((0, y, z), UP, (0, 0, 1)), 2 * half + 0.72, 0.50, 0.34, m["wood"], 0.06, tone=0.9 * wk._off(0.1))
        for s in SIDES:
            u = s * (half + 0.17)
            x.bar((u, -0.55, z), (u, y + 0.56, z), 0.15, 0.15, m["iron"], up=(0, 0, 1), tones=[0.7, 1.2])
            x.turned((u, y + 0.33, z), UP, [(0, 0.2), (0.15, 0.2), (0.19, 0.13)], m["raw"], 6, (False, True), tones=[0.9, 1.15, 1.2])
    at = lambda p, z: [V((p * 1.35, y - 0.02, z)), V((p * 1.35, y + 0.5, z))]
    box = V((BOX[0], BOARDS + 0.62, BOX[1])) - (SECOND if second else BATTERY)
    if second:                                                                              # its x runs to the rear, its z to the left
        ways = [at(1, 0) + [(2.1, y + 0.42, 0.1), (2.72, y - 0.5, 0.25), (2.85, 1.0, 0.45), (-box.z - 1.0, box.y + 0.1, box.x + 0.5), (-box.z - 0.7, box.y + 0.1, box.x + 0.5)],
                at(-1, 0) + [(-2.05, y + 0.42, 0), (-2.49, y - 0.3, 0), (-2.49, 0.32, 0)]]
    else:
        z = far
        ways = [at(1, z) + [(2.05, y + 0.45, z - 0.35 if z else 0), (2.55, y - 0.5, z - 0.7) if z else (2.66, y - 0.4, -0.1), (2.56, 1.1, z - 1.3) if z else (2.72, 1.0, -0.8), (2.56, box.y + 0.1, 0.1) if z else (2.8, box.y + 0.1, -1.6),
                            (box.x - 1.45, box.y + 0.1, box.z + 0.35), (box.x - 1.05, box.y + 0.1, box.z + 0.35)],
                at(-1, -z) + [(-2.05, y + 0.42, -z + 0.05), (-2.66, y - 0.6, -z + (0.3 if z else -0.1)), (-3.17, 0.95, -1.46), (-3.17, 0.32, -1.46)]]
    for way in ways:
        x.soft = True
        x.turned(V(way[0]) - UP * 0.10, UP, [(0, 0.30), (0.32, 0.29), (0.52, 0.17)], m["hole"], 7, (False, True), tones=[0.9, 1.25, 1.3])
        cable(x, m, way, 0.13)
    return [x.done()]


def wedges(m):
    """The boards that keep a light battery in the middle of the big one's place."""
    x = wk.Mould("wedges")
    x.soft = False
    for s, end in ((-1, -4.84), (1, 4.82)):
        x.bar((-2.0, 0.28, s * 1.78), (2.0, 0.28, s * 1.78), 0.5, 0.56, m["wood"], tones=[0.85, 0.95])
        for u in (-1.35, 1.35):
            x.bar((u, 0.24, s * 2.04), (u, 0.24, end), 0.46, 0.48, m["wood"], tones=[0.8, 0.8])
    return [x.done()]


# --- the motors, and the axles without one -------------------------------------------------------------------------------------------------------

def capped(x, m):
    """The cap over a motor's terminals, the cable's end in it."""
    x.soft = False
    x.box(Frame((0, DOWN + 1.31, 0), UP, (0, 0, 1)), 1.26, 0.76, 0.36, m["leather"], 0.09, tone=0.55)


def front_motor(m):
    """What holds the front motor in its axle, round its mount: two plates between the ends of the axle's tubes, two irons under its feet from one to the other; its
    cable, straight up into the hull (long enough for the lowest axle)."""
    x = wk.Mould("front")
    x.soft = False
    for s in SIDES:
        x.rect(Frame((s * 2.06, DOWN - 0.34, 0), (s, 0, 0), UP), 3.1, 2.8, [(0, 0), (0.2, 0)], m["raw"], 0.75, 1, (True, True), tones=[0.9, 1.0])
    for w in (-1.25, 1.25):
        x.bar((-2.16, -0.07, w), (2.16, -0.07, w), 0.58, 0.24, m["raw"], tones=[0.85, 0.85])
    capped(x, m)
    cable(x, m, [(0, DOWN + 1.6, 0), (0, DOWN + 4.1, 0)], 0.17)
    return [x.done()]


def front_cover(m):
    """What closes the front axle where its motor would be: a drum bolted between the ends of the tubes."""
    x = wk.Mould("cover")
    x.turned((-2.27, HUB, FRONT), "+x", [(0, 1.05), (0.2, 1.05), (0.26, 0.86), (4.28, 0.86), (4.34, 1.05), (4.54, 1.05)], m["raw"], 10, (False, False), tones=[1.0, 1.1, 0.85, 0.85, 1.1, 1.0])
    for s in SIDES:
        for a in (math.radians(v) for v in (45, 135, 225, 315)):
            bolt(x, m, (s * 2.06, HUB + 0.95 * math.cos(a), FRONT + 0.95 * math.sin(a)), (-s, 0, 0), 0.13)
    return [x.done()]


def rear_motor(m):
    """What hangs the rear motor on its axle, round its mount: two irons bolted to the back of the axle's middle, under that and under the motor's feet, and the
    case of its gear between the two shafts; its cable, up into the wall before it (long enough for the lowest axle)."""
    x, axle, up = wk.Mould("rear"), REAR - MOTOR, CABLE - MOTOR
    x.soft = False
    for u in (-1.02, 1.02):
        path = [(u, DOWN + 1.2 * math.cos(a), axle - 1.2 * math.sin(a)) for a in (math.radians(v) for v in (66, 96, 126, 156, 180))]
        belt(x, [*path, (u, 0.01, axle + 1.15), (u, -0.02, axle + 1.5), (u, -0.02, 1.62), (u, 0.32, 1.68)], (1, 0, 0), 0.5, 0.17, m["raw"], closed=False)
        bolt(x, m, (u, DOWN + 0.16, axle - 1.27), (0, 0.13, -1), 0.15)
    (g, z0), t, r = (GEAR[0], GEAR[1] - MOTOR), 0.31, 0.82
    shape = [(z0 + 0.1, r), (0, r)] + [(r * math.sin(a), r * math.cos(a)) for a in (math.radians(v) for v in range(30, 180, 30))] + [(0, -r), (z0 + 0.1, -r)]
    k = lambda p, e: (p[0] * (1 - (e / r if p[0] > z0 + 0.2 else 0)), p[1] * (1 - e / r))
    x.loft([[V((g + u, DOWN + b, a)) for a, b in (k(p, e) for p in shape)] for u, e in ((t, 0), (-t + 0.1, 0), (-t, 0.1))], m["raw"], tones=[0.8, 1.0, 1.1], side=[1.1] + [1.0] * 6 + [0.7, 1.0])
    x.bar((g, DOWN, z0 + 0.03), (g, DOWN, z0 + 0.22), 0.94, 2.14, m["raw"], tones=[1.0, 1.0])
    for b in (-0.93, 0.93):
        bolt(x, m, (g, DOWN + b, z0 + 0.22), (0, 0, 1), 0.14)
    x.soft = True
    x.turned((g - t + 0.03, DOWN, 0), "-x", [(0, 0.5), (0.13, 0.48), (0.19, 0.3)], m["raw"], 9, (False, True), tones=[0.8, 1.15, 1.2])
    capped(x, m)
    cable(x, m, [(0, DOWN + 1.52, 0.1), (0, DOWN + 1.56, 0.9), (0, DOWN + 1.75, up), (0, DOWN + 2.6, up), (0, DOWN + 5.0, up)], 0.17, 0.45)
    return [x.done()]


def rear_cover(m):
    """What closes the gear case of the rear axle without its motor: a plate on its flange."""
    x, (g, z0), y = wk.Mould("cover"), GEAR, HUB
    x.soft = False
    x.bar((g, y, z0 + 0.03), (g, y, z0 + 0.2), 0.94, 2.14, m["raw"], tones=[1.1, 1.1])
    for b in (-0.93, 0.93):
        bolt(x, m, (g, y + b, z0 + 0.2), (0, 0, 1), 0.14)
    x.soft = True
    x.turned((g, y, z0 + 0.15), "+z", [(0, 0.44), (0.16, 0.42), (0.22, 0.3)], m["raw"], 8, (False, True), tones=[0.8, 1.15, 1.25])
    return [x.done()]


def gear(x, m, hub):
    """The rear axle's gear case beside its differential, under the springs' leaves, to its flange."""
    (g, z0), soft = GEAR, x.soft
    shape = [(-0.60, -0.72), (-0.2, -0.92), (0.95, -0.80), (1.4, -0.80), (1.4, 0.80), (1.05, 0.80), (0.72, 0.43), (-0.5, 0.43), (-0.82, 0.05)]
    x.soft = False
    x.loft([[V((g + u, hub + b * e, REAR + 0.1 + (a - 0.1) * e)) for a, b in shape] for u, e in ((0.50, 1), (-0.26, 1), (-0.36, 0.88))], m["raw"], tones=[0.9, 1.0, 1.1], side=[0.8, 0.8, 1.0, 1.0, 1.1, 1.1, 1.1, 1.0, 0.9])
    x.bar((g, hub, z0 - 0.2), (g, hub, z0), 1.06, 2.2, m["raw"], tones=[1.05, 1.05])
    x.soft = soft
