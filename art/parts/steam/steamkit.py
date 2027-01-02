"""The steam engine of the vehicles with a boiler: a small open twin of the drillers' making, the same on each of them.

Its origin and the crank's are the middle of the crankshaft, a rod's the middle of its big end, a crosshead's its pin; the cylinders lie ahead (+z).
build_steam.py writes the parts' meshes, Shared/SteamEngine.cs puts them together and moves them: the measures below are its measures too. A vehicle's script
leaves the room, two bearers under the rails and pipes to the two flanges (rigkit.case makes the drive's case), and takes engine for its picture.
"""
import math

from mathutils import Matrix

from common.blendkit import B, join, tiled_material as T
from kits.rigkit import *  # noqa: F403
from kits.rigkit import V, _dir

# --- as in SteamEngine.cs -------------------------------------------------------------------------------------------------------------------
SIDE, THROW, ROD = 1.6, 0.9, 4.0                                  # a cylinder's middle, its crank's throw, its connecting rod's length
VALVE_SIDE, VALVE_THROW, VALVE_UP, VALVE_ROD = 0.68, 0.32, 1.1, 4.7      # its eccentric, the valve spindle's height over the shaft, the eccentric's rod
PHASES, LEAD = {-1: 30.0, 1: 120.0}, 100.0                       # each crank as drawn (degrees from the top, forward); the eccentric ahead of it

BED, RAIL = -1.8, 2.7                                             # the bed's underside, its rails' middles
WHEEL, WHEEL_R = 4.2, 3.1                                         # the flywheel
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))


def turn(degrees, r=1.0):
    """The point r from the shaft, degrees from the top and forward."""
    return V((0, r * math.cos(math.radians(degrees)), r * math.sin(math.radians(degrees))))


def slab(x, at, axis, shape, wide, mat, bevel=0.06, tones=(0.85, 1.05, 1.05, 1.3), caps_tone=(1.0, 1.0)):
    """An outline [(z, y)] about at, wide along the axis (across the engine), its edges taken off."""
    ring = lambda w, k: [V(at) + _dir(axis) * w + V((0, v * k, u * k)) for u, v in shape]
    return x.loft([ring(-wide / 2, 1 - bevel), ring(-wide / 2 + bevel, 1), ring(wide / 2 - bevel, 1), ring(wide / 2, 1 - bevel)], mat, tones=[tones[3], tones[2], tones[2], tones[3]], caps_tone=caps_tone)


def arc(r, a0, a1, n, u=0.0, v=0.0):
    """Points (z, y) of an arc about (u, v), the angles from the front, upward."""
    return [(u + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), v + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# --- what stands still ----------------------------------------------------------------------------------------------------------------------

def bed(m):
    """Two rails on their edge, tied across before the cranks and under the cylinders; on them the shaft's two bearings."""
    x = Mould("bed")
    shape = [(-.4, -.4), (.4, -.4), (.4, -.22), (.1, -.22), (.1, .22), (.4, .22), (.4, .4), (-.4, .4), (-.4, .22), (-.1, .22), (-.1, -.22), (-.4, -.22)]
    for s in (-1, 1):
        x.loft([[V((s * RAIL + u, BED + 0.4 + v, z)) for u, v in shape] for z in (-2.0, 9.3)], m["frame"], tones=[1.05, 1.0])
        # a bearing: its foot, its lower half, the cap with an ear on each side, the oil cup
        x.box(Frame((s * RAIL, BED + 0.8, 0), "+y", "+z"), 0.92, 2.5, 0.22, m["iron"], 0.06)
        for z in (-1.02, 1.02):
            x.bolt((s * RAIL, BED + 1.02, z), "+y", m["raw"], 0.2, 0.16)
        slab(x, (s * RAIL, 0, 0), X, [(-0.72, -0.8), (0.72, -0.8), (0.8, -0.04), (-0.8, -0.04)], 0.66, m["iron"])
        slab(x, (s * RAIL, 0, 0), X, [(-0.86, 0.0), (0.86, 0.0), (0.86, 0.24)] + arc(0.6, 24, 156, 5) + [(-0.86, 0.24)], 0.6, m["iron"], tones=(0.9, 1.15, 1.15, 1.35))
        for z in (-0.7, 0.7):
            x.bolt((s * RAIL, 0.24, z), "+y", m["raw"], 0.17, 0.2, 1.25)
        x.turned((s * RAIL, 0.56, 0), Y, [(0, 0.1), (0.16, 0.1), (0.2, 0.2), (0.5, 0.22), (0.56, 0.14)], m["accent"], 7, (False, True), tones=[0.7, 0.9, 1.1, 1.2, 1.25])
    for z, w in ((2.32, 0.5), (6.45, 0.5), (8.5, 0.5)):
        x.box(Frame((0, BED + 0.12, z), "+y", "+z"), 2 * RAIL - 0.2, w, 0.62, m["frame"], 0.06)
    return x.done()


def guides(m):
    """The bars each crosshead slides between, held at the back by a yoke on the cross member; the connecting rod passes through it."""
    x = Mould("guides")
    for s in (-1, 1):
        for v in (-1, 1):
            f = Frame((s * SIDE, v * 0.66, 3.95), (0, v, 0), "+z")
            x.box(f, 0.74, 3.7, 0.28, m["raw"], 0.05, tone=0.95)
            x.bolt((s * SIDE, v * 0.94, 2.36), (0, v, 0), m["iron"], 0.17, 0.14)
        for u in (-1, 1):
            x.bar((s * SIDE + u * 0.53, BED + 0.74, 2.34), (s * SIDE + u * 0.53, 1.06, 2.34), 0.24, 0.42, m["iron"], (0, 0, 1), tones=[0.85, 1.15])
        x.bar((s * SIDE - 0.65, 1.12, 2.34), (s * SIDE + 0.65, 1.12, 2.34), 0.42, 0.28, m["iron"], tones=[1.2, 1.2])
    return x.done()


def staves(x, c, a, b, r, mat, n=14):
    """Boards round a cylinder from a to b ahead of c: each has its own strip of the texture's plain boards, a seam between two of them at its edge."""
    x.new()
    x.shift = (0.0, 0.0)
    for i in range(n):
        p, q = (V((r * math.cos(t), r * math.sin(t), 0)) for t in (math.tau * i / n, math.tau * (i + 1) / n))
        u, v = (0.514, 0.650, 0.761, 0.891)[i % 4], RNG.random()
        w = v + (b - a) * 0.12
        x.face([c + p + Z * a, c + q + Z * a, c + q + Z * b, c + p + Z * b], mat, [(u, v), (u + 0.06, v), (u + 0.06, w), (u, w)], RNG.uniform(0.82, 1.15), p + q)


def cylinder(m, s):
    """A cylinder: the gland, a bolted cover at each end, wooden staves under two bands between them, a foot on the rail."""
    x = Mould("cylinder")
    c = V((s * SIDE, 0, 0))
    x.turned(c, Z, [(5.38, 0.36), (5.5, 0.44), (5.74, 0.44), (5.76, 1.24), (5.8, 1.3), (6.02, 1.3), (6.06, 1.24), (6.08, 1.06)], m["iron"], 14, (True, False), tones=[1.2, 1.3, 0.9, 0.75, 1.25, 1.2, 1.0, 0.6], caps_tone=(1.0, 1.0))
    staves(x, c, 6.05, 8.55, 1.13, m["stave"])
    for z in (6.55, 8.0):
        x.turned(c, Z, [(z, 1.12), (z, 1.19), (z + 0.26, 1.19), (z + 0.26, 1.12)], m["accent"], 14, (False, False), tones=[0.8, 1.15, 1.15, 0.8])
    x.turned(c, Z, [(8.5, 1.06), (8.52, 1.24), (8.56, 1.3), (8.78, 1.3), (8.82, 1.24), (8.84, 0.92), (9.06, 0.78), (9.08, 0.4), (9.26, 0.36)], m["iron"], 14, (False, True), tones=[0.6, 1.0, 1.2, 1.25, 1.1, 0.9, 1.15, 0.9, 1.3], caps_tone=(1.0, 1.2))
    for i in range(7):
        a = math.tau * (i + 0.5) / 7
        p = V((math.cos(a), math.sin(a), 0)) * 1.08
        x.rivet(c + p + Z * 8.83, Z, m["raw"], 0.13, 1.4)
        x.rivet(c + p + Z * 5.75, -Z, m["raw"], 0.13, 1.4)
    for z in (6.45, 8.4):
        x.box(Frame((s * 2.15, BED + 0.78, z), "+y", "+z"), 1.6, 0.6, 0.62, m["iron"], 0.06)
    # the drain cock under the front end
    x.turned(c + V((0, -1.0, 8.3)), -Y, [(0, 0.12), (0.45, 0.12), (0.5, 0.06)], m["raw"], 6, (False, True))
    return x.done()


def chest(m):
    """The steam chest over and between the cylinders: the valves' glands at its back, the steam's flange on its lid, the used steam's before it."""
    x = Mould("chest")
    f = Frame((0, 0.3, 7.32), "+y", "+z")
    x.rect(f, 2.2, 2.5, [(0, 0), (1.3, 0)], m["iron"], r=0.2, corner=1, caps=(False, False), tones=[0.75, 1.0])
    x.rect(f, 2.2, 2.5, [(1.3, 0.1), (1.5, 0.12), (1.53, 0.12), (1.72, 0.12), (1.8, 0.04)], m["iron"], r=0.2, corner=1, tones=[1.0, 1.1, 0.7, 1.25, 1.35], caps_tone=(1.0, 1.1))
    for u, v in [(p * 0.98, q * 1.12) for p in (-1, 1) for q in (-1, -0.36, 0.36, 1)] + [(0, 1.12), (0, -1.12)]:
        x.bolt(f.p(u, v, 1.8), "+y", m["raw"], 0.13, 0.1, 1.3)
    x.turned((0, 2.05, 7.4), Y, [(0, 0.62), (0.08, 0.5), (0.16, 0.48), (0.17, 0.86), (0.2, 0.9), (0.32, 0.9), (0.35, 0.86)], m["flange"], 10, (False, True), tones=[0.8, 0.9, 0.9, 0.8, 1.2, 1.3, 1.2])
    x.turned((0, 0.6, 8.5), Z, [(0, 0.55), (0.6, 0.5), (0.61, 0.86), (0.64, 0.9), (0.77, 0.9), (0.8, 0.86)], m["flange"], 10, (False, True), tones=[0.8, 0.9, 0.8, 1.2, 1.3, 1.2])
    for s in (-1, 1):
        x.turned((s * VALVE_SIDE, VALVE_UP, 6.12), -Z, [(0, 0.34), (0.12, 0.34), (0.14, 0.24), (0.42, 0.24), (0.46, 0.18)], m["iron"], 8, (False, True), tones=[0.9, 1.25, 1.0, 1.25, 1.3])
    # the lubricator on the lid
    x.turned((-0.76, 2.08, 6.4), Y, [(0, 0.1), (0.2, 0.1), (0.24, 0.24), (0.62, 0.26), (0.72, 0.12), (0.8, 0.12)], m["accent"], 8, (False, True), tones=[0.7, 0.9, 1.0, 1.2, 1.3, 1.3])
    x.oil.append(((0, 0.4, 5.9), 1.6))
    return x.done()


# --- what moves -----------------------------------------------------------------------------------------------------------------------------

def crank(m):
    """The shaft with two cranks a quarter turn apart, a weight against each, the valves' two eccentrics and the flywheel on its left end."""
    x = Mould("crank")
    inner, outer = SIDE - 0.46, SIDE + 0.46
    shaft = lambda a, b, r=0.34: x.turned(X * a, X, [(0, r), (b - a, r)], m["raw"], 10, tones=[1.0, 1.0])
    shaft(-inner, inner)
    for s in (-1, 1):
        far = RAIL + 0.55 if s < 0 else WHEEL + 0.62
        shaft(min(s * outer, s * far), max(s * outer, s * far))
        x.turned(X * s * (RAIL + 0.34), X * s, [(0, 0.34), (0, 0.5), (0.18, 0.5), (0.2, 0.34)], m["raw"], 10, (False, False), tones=[0.8, 1.1, 1.3, 0.9])
        pin, back = PHASES[s], PHASES[s] + 180
        for e in (inner, outer):
            at = lambda a, r: (turn(a, r).z, turn(a, r).y)
            web = [at(pin - 48, 0.62), at(pin - 27, 1.12), at(pin, 1.3), at(pin + 27, 1.12), at(pin + 48, 0.62), at(back - 68, 0.62), at(back - 62, 1.22), at(back - 31, 1.3), at(back, 1.32), at(back + 31, 1.3), at(back + 62, 1.22), at(back + 68, 0.62)]
            slab(x, X * s * e, X, web, 0.26, m["iron"], 0.05, tones=(0.9, 1.1, 1.25, 1.35), caps_tone=(1.05, 1.05))
        x.turned(turn(pin, THROW) + X * s * (inner + 0.1), X * s, [(0, 0.27), (outer - inner - 0.2, 0.27)], m["raw"], 8, (False, False), tones=[1.2, 1.2])
        for e in (inner - 0.16, outer + 0.1):                                # the pin's riveted ends
            x.turned(turn(pin, THROW) + X * s * e, X * s, [(0, 0.17), (0.06, 0.2)] if e > outer else [(0, 0.2), (0.06, 0.17)], m["raw"], 7, tones=[1.3, 1.3])
        x.turned(turn(pin + LEAD, VALVE_THROW) + X * s * (VALVE_SIDE - 0.17), X * s, [(0, 0.5), (0, 0.72), (0.06, 0.72), (0.06, 0.62), (0.28, 0.62), (0.28, 0.72), (0.34, 0.72), (0.34, 0.5)], m["iron"], 12, tones=[1.0, 1.2, 1.2, 0.8, 0.8, 1.2, 1.2, 1.0])
    # the flywheel: a heavy rim with a worn face, six spokes, a hub keyed to the shaft
    c, r, w = X * WHEEL, WHEEL_R, 0.46
    x.turned(c, X, [(-w, r - 0.52), (-w, r - 0.08), (-w + 0.08, r), (w - 0.08, r), (w, r - 0.08), (w, r - 0.52), (w - 0.1, r - 0.6), (-w + 0.1, r - 0.6), (-w, r - 0.52)], m["iron"], 24, (False, False), tones=[1.0, 1.15, 1.45, 1.45, 1.15, 1.0, 0.8, 0.8, 1.0],
             mats=[None, None, m["raw"], None, None, None, None, None])
    x.turned(c, X, [(-0.6, 0.62), (-0.52, 0.7), (0.52, 0.7), (0.6, 0.62)], m["iron"], 12, tones=[1.2, 1.0, 1.0, 1.2])
    for i in range(6):
        d = turn(60 * i)
        x.bar(c + d * 0.6, c + d * (r - 0.54), 0.36, 0.62, m["iron"], X, (False, False), tones=[0.95, 1.05], w1=0.28, h1=0.46)
    x.box(Frame(c + X * 0.5 + turn(30, 0.46), X, turn(30)), 0.16, 0.3, 0.24, m["raw"], 0.03)
    return x.done()


def rod(m):
    """A connecting rod: the big end's two halves held by two bolts, a flat shank, the small end's eye."""
    x = Mould("rod")
    shape = [(-0.5, -0.4), (-0.42, -0.5), (0.5, -0.5), (0.62, -0.36), (0.62, 0.36), (0.5, 0.5), (-0.42, 0.5), (-0.5, 0.4)]
    slab(x, (0, 0, 0), X, shape, 0.52, m["raw"], 0.05, tones=(0.9, 1.0, 1.0, 1.2), caps_tone=(1.05, 1.05))
    for v in (-1, 1):
        x.turned((0, v * 0.39, -0.6), Z, [(0, 0.09), (0.02, 0.13), (0.14, 0.13)], m["iron"], 6, (True, False), tones=[1.2, 1.2, 1.0])
    x.bar((0, 0, 0.58), (0, 0, ROD - 0.26), 0.26, 0.5, m["raw"], tones=[1.1, 1.1], w1=0.22, h1=0.36)
    x.turned((-0.13, 0, ROD), X, [(0, 0.3), (0.04, 0.35), (0.22, 0.35), (0.26, 0.3)], m["raw"], 9, tones=[1.2, 1.1, 1.1, 1.2])
    return x.done()


def slide(m):
    """A crosshead between its bars, two cheeks about the rod's eye with a slipper above and below, and the piston's rod into the cylinder."""
    x = Mould("slide")
    for u in (-1, 1):
        slab(x, (u * 0.25, 0, 0), X, [(-0.3, -0.52), (0.36, -0.52), (0.52, -0.24), (0.52, 0.24), (0.36, 0.52), (-0.3, 0.52), (-0.42, 0.2), (-0.42, -0.2)], 0.2, m["iron"], 0.04, tones=(0.9, 1.1, 1.1, 1.3), caps_tone=(1.0, 1.0))
        x.turned((u * 0.34, 0, 0), X * u, [(0, 0.2), (0.07, 0.2), (0.1, 0.15)], m["raw"], 8, (False, True), tones=[1.1, 1.3, 1.3])
    for v in (-1, 1):
        x.box(Frame((0, v * 0.5, 0.02), (0, v, 0), "+z"), 0.7, 1.05, 0.15, m["accent"], 0.03, tone=0.95)
    x.turned((0, 0, 0.42), Z, [(0, 0.3), (0.28, 0.3), (0.32, 0.2)], m["iron"], 8, (True, False), tones=[1.0, 1.2, 1.2])
    x.turned((0, 0, 0.6), Z, [(0, 0.17), (2.45, 0.17)], m["raw"], 8, (False, True), tones=[1.35, 1.35])
    return x.done()


def valve(m):
    """An eccentric's strap with its rod up to the valve's spindle, which goes on level into the chest."""
    x = Mould("valve")
    end = V((0, VALVE_UP, math.sqrt(VALVE_ROD ** 2 - VALVE_UP ** 2)))
    d = end.normalized()
    x.turned((-0.1, 0, 0), X, [(0, 0.6), (0, 0.82), (0.2, 0.82), (0.2, 0.6)], m["raw"], 12, (False, False), tones=[0.8, 1.0, 1.15, 0.8])
    n = d.cross(X)
    for w in (-1, 1):                                                        # the strap's two lugs, where its halves are bolted
        x.box(Frame(n * w * 0.78, n * w, X), 0.42, 0.18, 0.2, m["raw"], 0.03)
    x.bar(d * 0.76, end - d * 0.2, 0.16, 0.34, m["raw"], tones=[1.05, 1.1], h1=0.22)
    x.turned(end - X * 0.16, X, [(0, 0.17), (0.32, 0.17)], m["raw"], 8, tones=[1.2, 1.2])
    x.turned(end, Z, [(0.08, 0.1), (2.0, 0.1)], m["raw"], 7, (False, True), tones=[1.3, 1.3])
    return x.done()


def parts(m):
    """What build_steam.py writes: each mesh's name and what makes it."""
    if "stave" not in m:
        m["stave"] = T("Stave", "OldTimber_DIF.dds", 8, "OldTimber_NML.dds", rough=0.9, tint=(0.47, 0.42, 0.37))
    return {"engine": lambda: [bed(m), guides(m), cylinder(m, -1), cylinder(m, 1), chest(m)], "crank": lambda: [crank(m)],
            "rod": lambda: [rod(m)], "slide": lambda: [slide(m)], "valve": lambda: [valve(m)]}


def engine(m, at, size=1.0, turned=0.0):
    """The engine as it stands, its crankshaft's middle at at, its cylinders turned so many degrees from ahead to the left: objects for a vehicle's picture."""
    made, out, way = parts(m), [], Matrix.Rotation(math.radians(turned), 3, "Z")

    def put(name, x=0.0, y=0.0, z=0.0, tilt=0.0):
        ob = join(f"steam_{name}", made[name]())
        ob.location, ob.scale, ob.rotation_euler = B(V(at)) + way @ B(V((x, y, z)) * size), (size,) * 3, (-tilt, 0, math.radians(turned))
        out.append(ob)
    put("engine")
    put("crank")
    for s in (-1, 1):
        for name, x, throw, length, high, phase in (("rod", SIDE, THROW, ROD, 0.0, PHASES[s]), ("valve", VALVE_SIDE, VALVE_THROW, VALVE_ROD, VALVE_UP, PHASES[s] + LEAD)):
            pin = turn(phase, throw)
            put(name, s * x, pin.y, pin.z, math.asin(high / length) - math.asin((high - pin.y) / length))
        put("slide", s * SIDE, 0, turn(PHASES[s], THROW).z + ROD - THROW ** 2 / (4 * ROD))
    return out
