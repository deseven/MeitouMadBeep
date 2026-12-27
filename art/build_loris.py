"""Builds the Loris in Blender (headless): the drillers' hauler. On a long stepped frame of bolted I-beams stand side by side a tall pale tank
(left) and a tin winch house on lattice legs with the flare up its back (right), one iron belt round both. At their feet, low in the open under a
tin awning, sits the crew of three. Ahead of them an A-frame stands astride the engine, its feet on pins at the frame's sides, its head with the crown
block leaning over the frame's: from there the hook's cable runs back over the awning to the drum in the winch house. Between the A's legs one looks
through. Behind the pair the bare frame, on which the bodies lie, at its tail a roller over which they are winched on.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_loris.py -- <textures dir> <out dir> [--paint sand] [--count] [--picture <png>] [--icons <dir>]

Writes madbeep_loris_body.mesh, the two suspensions (_axles, _axles_lifted), the four bodies (_cargo, _seats, _turrets, _tanker and that one as an item), the
two stages of armour (_armour_scrap, _armour_plates) and madbeep_loris_rig.material. What goes onto the vehicle is in loris_fittings.py, parts of both in
rigkit.py.

Drawn in the vehicle's space (units of 10 cm; x across, +x the left, the driver at -x, y up, z forward, the origin in the middle of the physics
box of 24 by 10 by 78): the wheels rest at (+-10.2, -3, 26.5) and, twins, (+-9, -3, -24.5), radius 5, the ground is at y -8. The bodies lie on the rails
at TOP, behind the pair.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blendkit import PICTURE, picture, reset, suspension_frame, tiled_material, write_tiled_materials  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix  # noqa: E402
from rigkit import *  # noqa: E402,F403
from rigkit import _ANGLE, _angle, _band, _corrugated, _flat, _gusset, _off, _weather  # noqa: E402
from loris_fittings import AHEAD, ARMOUR, AWNING, AWNING_OUT, BODIES, FLOOR, HINGE, HOUSE, HX0, HX1, HZ0, HZ1, LEFT, LOW, RAIL_X, SIDES, TANK, TANK_H, TANK_R, TOP, UP  # noqa: E402
from loris_fittings import ibeam, over, plate, ring, saltire, trodden  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT = ARGS[1]
option = lambda key, default: ARGS[ARGS.index(f"--{key}") + 1] if f"--{key}" in ARGS else default
FRONT_Z, REAR_Z, HUB, FRONT_X, REAR_X = 26.5, -24.5, -3.0, 10.2, 9.0

# What the fittings meet as well (the rails' places, the tall tank's and the winch house's, the crew's floor, the awning's slope) is in
# loris_fittings.py. The rails' height and width; ahead of the crew they step down by their own height (to LOW), so that the engine lies low between
# them. Below, a belly of two trusses between the axles: its joints along the frame, how low its chord's top is there.
RAIL_H, RAIL_W = 2.6, 1.9
TAIL, HEAD, STEP = -39.6, 41.0, (17.0, 23.4)
BELLY = [(20.4, -2.2), (11.4, -3.5), (2.6, -3.5), (-6.2, -3.5), (-15.4, -1.9)]
# The winch house's roof (its underside in front and behind) and its drum.
ROOF, ROOF_BACK = 24.2, 22.5
DRUM, DRUM_R = V((-8.95, 20.75, 8.2)), 2.5
# The crew's seats' points (Loris.cs has the same; low ones, 2.5 under the floor).
SEATS = [(x, FLOOR - 2.5, 15.5) for x in (-6.1, 0.0, 6.1)]
# The A-frame: its left leg's pin and head, how deep the leg is along it (share of its length, depth).
PIN, APEX = V((10.1, 2.2, 34.9)), V((1.95, 20.0, 37.7))
DEPTHS = [(0.17, 4.8), (0.44, 5.2), (0.72, 4.3), (1.0, 2.9)]
CROWN_R = 2.0
LEAN = (V((0, APEX.y, APEX.z)) - V((0, PIN.y, PIN.z))).normalized()
CROWN = V((0, APEX.y + 0.3, APEX.z))
PULLEYS = CROWN + LEAN * (CROWN_R * 1.25 + 1)
# The engine's bay: where the engine stands (Loris.cs has its slot's mount there), on two bearers.
ENGINE = V((0, -1.2, 33.5))
# The flare up the winch house's back (Loris.cs has the exhaust at its mouth).
FLARE, FLARE_H = V((-11.0, TOP, 1.7)), 21.4


# --- the frame ------------------------------------------------------------------------------------------------------------------------------

def frame(m):
    """Two rails of I-beam with a step down before the crew, a truss under each between the axles, cross beams with the bodies' bolsters."""
    parts, iron = [], m["beam"]
    for s in SIDES:
        x, at, out = Mould(f"rail{s}"), s * RAIL_X, V((s, 0, 0))
        ibeam(x, [(at, TOP, TAIL), (at, TOP, STEP[1])], RAIL_H, RAIL_W, iron)
        ibeam(x, [(at, LOW, STEP[0]), (at, LOW, HEAD)], RAIL_H, RAIL_W, iron)
        ibeam(x, [(at, LOW, REAR_Z - 7.4), (at, LOW, REAR_Z + 9.4)], 2.3, RAIL_W, iron)                       # the rear springs' beam
        for z0, z1, low in ((STEP[0] + 0.4, STEP[1] - 0.5, LOW - RAIL_H + 0.25), (REAR_Z + 5.9, REAR_Z + 9.0, LOW - 2.1), (REAR_Z - 7.0, REAR_Z - 5.6, LOW - 2.1)):      # the plates that bolt them together
            c, e = s * (RAIL_X + RAIL_W / 2 + 0.16), 0.75
            spots = [(c, y, z) for z in ((z0 + e, z1 - e) if z1 - z0 > 2 else ((z0 + z1) / 2,)) for y in (low + e, LOW - 0.75, LOW + 0.95, TOP - 0.75)]
            plate(x, [(c, low, z0), (c, low, z1), (c, TOP - 0.18, z1), (c, TOP - 0.18, z0)], out, 0.36, iron, spots, m["flange"], 1.05)
        ibeam(x, [(at, y, z) for z, y in BELLY], 1.3, 1.6, iron, tf=0.34, tw=0.3)
        low = [V((at, y, z)) for z, y in BELLY]
        top = [V((at, TOP - RAIL_H if z < STEP[0] else LOW - RAIL_H, z)) for z, _ in BELLY]
        for i in range(len(low) - 1):                                        # one big X to a bay, a post between two
            a, b, c, d = low[i], top[i + 1], top[i], low[i + 1]
            if i == 0:                                                       # under the crew's floor only the one bar: the tank's pipe goes through beside it
                _flat(x, V((at, TOP - RAIL_H, STEP[0] - 0.9)), d + AHEAD * 0.7, out, 0.95, 0.32, 0.2, iron)
                continue
            e = AHEAD * 0.75
            saltire(x, a - e, b + e, c - e, d + e, out, 0.95, 0.32, iron, 0.2)
        for i in range(1, len(low) - 1):
            x.box(Frame(low[i] - UP * 0.1, "+y", AHEAD), 1.1, 1.3, top[i].y - low[i].y + 0.2, iron, 0.0, tone=1.1)
            for y, k in ((low[i].y + 0.1, 1), (top[i].y - 0.1, -1)):
                c = V((s * (RAIL_X + 0.62), y, low[i].z))
                plate(x, [c + AHEAD * u + UP * v * k for u, v in ((-1.9, -0.3), (1.9, -0.3), (0.9, 1.25), (-0.9, 1.25))], out, 0.34, iron, [c + AHEAD * u + UP * 0.35 * k for u in (-1.1, 1.1)], m["flange"], 1.1, 0.3)
        parts.append(x.done())
    x = Mould("cross")
    for z, half in ((11.4, 12.0), (2.6, 12.0), (18.3, 8.9), (-6.2, 8.4), (-14.4, 8.4), (-36.4, 8.4), (-31.0, 4.4)):
        ibeam(x, [(-half, TOP - 0.05, z), (half, TOP - 0.05, z)], 2.3, 1.7, iron, AHEAD)
    for z, half in ((-36.4, 8.4), (-14.4, 8.4), (-6.2, 8.4)):               # the bolsters' ends: a cast shoe with a lashing ring
        for s in SIDES:
            x.box(Frame((s * (half - 0.1), TOP - 1.2, z), (s, 0, 0)), 2.1, 2.5, 0.6, m["iron"], 0.14)
            ring(x, m, (s * (half + 0.55), TOP - 0.85, z), (s, 0, 0), 0.75)
    for s in SIDES:                                                          # the edges the pair stands on
        ibeam(x, [(s * 11.75, TOP - 0.09, 1.7), (s * 11.75, TOP - 0.09, 12.3)], 1.9, 1.3, iron)
        x.bar((s * (RAIL_X + 0.6), LOW - 1.6, 18.4), (s * 8.4, TOP - 2.0, 18.3), 0.9, 0.9, iron, AHEAD)
    for z, y in BELLY[1:4]:
        x.pipe([(-RAIL_X, y - 0.65, z), (RAIL_X, y - 0.65, z)], 0.5, m["lead"], 7)
    y = TOP - 0.9
    for a, b in ((-14.4, -6.2), (-31.0, -14.4)):               # and the big X's lying between the rails
        saltire(x, (-3.9, y, a + 0.9), (3.9, y, b - 0.9), (3.9, y, a + 0.9), (-3.9, y, b - 0.9), UP, 1.1, 0.34, iron)
    parts.append(x.done())
    parts += grating("gangway", m, -3.7, 3.7, -5.3, 1.7, TOP - 0.45)          # to the pair's back, between the rails
    # The roller at the tail, a length of drill pipe between the rails' ends: the bodies are winched on over it.
    x, y, z = Mould("roller"), TOP - 1.25, TAIL - 0.9
    x.turned((-3.75, y, z), "+x", [(0, 0.6), (0.02, 1.0), (0.2, 1.12), (1.4, 1.12), (1.55, 0.98), (5.95, 0.98), (6.1, 1.12), (7.3, 1.12), (7.48, 1.0), (7.5, 0.6)], m["lead"], 12, tones=[0.7, 1.0, 1.1, 0.95, 1.1, 1.1, 0.95, 1.1, 1.0, 0.7])
    x.turned((-5.9, y, z), "+x", [(0, 0.42), (11.8, 0.42)], m["raw"], 7)
    for s in SIDES:
        x.bolt((s * 5.15, y, z), (s, 0, 0), m["raw"], 0.8, 0.5)
        x.box(Frame((s * (RAIL_X - 0.15), y, z + 0.8), (s, 0, 0)), 3.6, 2.35, 0.5, iron, 0.2, tone=1.05)
    parts.append(x.done())
    # The bumper: a joint of drill pipe across the frame's head in two saddles.
    x, y, z = Mould("bumper"), LOW - 1.3, HEAD + 1.2
    x.turned((-9.2, y, z), "+x", [(0, 0.7), (0, 1.25), (2.4, 1.25), (3.0, 1.0), (15.4, 1.0), (16.0, 1.25), (18.4, 1.25), (18.4, 0.7)], m["lead"], 12, tones=[0.4, 1.1, 1.1, 0.9, 0.9, 1.1, 1.1, 0.4])
    for s in SIDES:
        x.turned((s * RAIL_X - 1.0, y, z), "+x", [(0, 1.02), (0, 1.36), (2.0, 1.36), (2.0, 1.02)], iron, 10, (False, False), tones=[0.8, 1.2, 1.2, 0.8])
        x.box(Frame((s * RAIL_X, y, HEAD - 0.1), "+z"), 2.5, 2.9, 0.5, iron, 0.12, tone=1.05)
    parts.append(x.done())
    return trodden(parts, 0.62)


# --- the A-frame, its tackle ----------------------------------------------------------------------------------------------------------------

class Leg:
    """One leg of the A: a flat truss, deep along the frame and thin across it, on side s."""

    def __init__(self, s):
        self.s, self.a, self.b = s, V((s * PIN.x, PIN.y, PIN.z)), V((s * APEX.x, APEX.y, APEX.z))
        self.d, self.length = (self.b - self.a).normalized(), (self.b - self.a).length
        self.e = (AHEAD - self.d * self.d.z).normalized()                    # its depth's way, ahead
        self.n = self.e.cross(self.d) * s                                    # out to its side
        self.n = self.n if self.n.x * s > 0 else -self.n

    def at(self, t, k=0.0, out=0.0):
        """A point at a share t of the leg's length, k times half its depth ahead of its middle."""
        for (t0, d0), (t1, d1) in zip(DEPTHS, DEPTHS[1:]):
            if t <= t1 or t1 == 1.0:
                deep = d0 + (d1 - d0) * max(0.0, (t - t0) / (t1 - t0))
                break
        return self.a + self.d * self.length * t + self.e * deep / 2 * k + self.n * out


def a_frame(m):
    parts, iron = [], m["beam"]
    thick = lambda t: 1.55 - 0.3 * t
    for s in SIDES:
        g, x = Leg(s), Mould(f"leg{s}")
        for k in (-1, 1):                                                    # two angle irons, their corners out and fore or aft
            ox = g.e * k
            rings = []
            for t, _ in DEPTHS:
                c, q, th = g.at(t, k), thick(t), 0.42
                rings.append([c + p for p in (V((0, 0, 0)), -ox * q, -ox * q - g.n * th, -ox * th - g.n * th, -ox * th - g.n * q, -g.n * q)])
            x.loft(rings, iron, tones=[_off(0.1) for _ in rings], points=_ANGLE)
        for (t0, _), (t1, _) in zip(DEPTHS[:-2], DEPTHS[1:-1]):              # two big X's, over them the head's plates
            inner = lambda t, k, w: g.at(t, k) - g.e * k * 0.75 * thick(t) + g.d * w
            saltire(x, inner(t0, -1, 0.8), inner(t1, 1, -0.6), inner(t0, 1, 0.8), inner(t1, -1, -0.6), g.n, 1.0, 0.32, iron, 0.0)
        for t, lo, hi in ((DEPTHS[1][0], 1.3, 1.3), (DEPTHS[2][0], 1.2, 0.9)):
            for k in (-1, 1):
                _gusset(x, g.at(t, k), -g.e * k, g.d, g.n, thick(t) * 0.9, lo, hi, 0.5, iron, 2, m["flange"])
        # Its foot: a cast shoe between the two irons, drawn together to an eye on the pin.
        ring = lambda t, deep, w: [g.a + g.d * g.length * t + g.e * u * deep / 2 + g.n * (v * w / 2 - 0.55) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        x.loft([ring(0.0, 2.0, 1.5), ring(0.05, 2.4, 1.5), ring(0.15, 4.2, 1.3), ring(0.215, 4.45, 1.2)], m["iron"], points=[1.1, 1.1, 1.3, 1.3], tones=[0.8, 0.9, 1.05, 1.2])
        for t, u in ((0.135, -1.2), (0.135, 1.2), (0.19, -1.6), (0.19, 1.6)):
            x.rivet(g.a + g.d * g.length * t + g.e * u + g.n * 0.1, g.n, m["raw"], 0.4, 1.2)
        c = g.a - g.n * 0.55
        x.turned(c - LEFT * 0.85, "+x", [(0, 0.7), (0, 1.4), (1.7, 1.4), (1.7, 0.7)], m["iron"], 12, tones=[0.7, 1.25, 1.25, 0.7])
        # The fork it turns in, on an arm out of the rail, tied back to the frame's head.
        ibeam(x, [(s * 3.9, LOW - 0.07, PIN.z), (s * 11.7, LOW - 0.07, PIN.z)], 2.3, 2.3, m["beam"], AHEAD)
        _flat(x, (s * 10.6, LOW - 1.0, PIN.z + 0.9), (s * 5.4, LOW - 1.0, HEAD - 1.2), UP, 1.2, 0.4, 0.0, m["frame"], 0.9, None, (True, True))
        for w in (-1.25, 1.25):
            q = V((c.x + w, 0, PIN.z))
            plate(x, [q + UP * v + AHEAD * u for u, v in ((-1.6, LOW - 0.12), (2.0, LOW - 0.12), (1.45, PIN.y + 0.35), (0.7, PIN.y + 1.35), (-0.7, PIN.y + 1.35), (-1.45, PIN.y + 0.35))], LEFT, 0.55, m["iron"], tone=1.1)
        x.box(Frame((c.x, LOW - 0.09, PIN.z + 0.35), "+y", AHEAD), 3.9, 4.0, 0.3, m["iron"], 0.1, tone=1.05)
        x.turned(c - LEFT * 2.0, "+x", [(0, 0.45), (0, 0.95), (0.45, 0.95), (0.45, 0.6), (3.6, 0.6), (3.6, 0.85), (4.0, 0.85), (4.0, 0.45)], m["raw"], 8, tones=[0.8, 1.2, 1.2, 1, 1, 1.2, 1.2, 0.8])
        parts.append(x.done())
    # The head: both legs' irons between two plates, on them the crown block's bed.
    x, l, r, lo = Mould("head"), Leg(1), Leg(-1), DEPTHS[2][0]
    for k in (-1, 1):
        a, b, c, d = (g.at(t, k) for g, t in ((l, lo + 0.01), (l, 1.0), (r, 1.0), (r, lo + 0.01)))
        o = (b - a).cross(d - a).normalized()
        o = o * (k if o.z > 0 else -k)
        w = o * 0.24
        arch = a.lerp(d, 0.5) + (b - a) * 0.34
        spots = [g.at(t, k, -0.75) + w for g in (l, r) for t in (0.79, 0.87, 0.95)]
        plate(x, [a + w, b + w, c + w, d + w, d.lerp(a, 0.24) + w, arch + w, a.lerp(d, 0.24) + w], o, 0.42, iron, spots, m["flange"], 1.1, 0.4)
    x.box(Frame(CROWN - LEAN * 0.42, LEAN, AHEAD), 5.7, 4.3, 0.75, iron, 0.14, tone=1.05)
    parts.append(x.done())
    # The tie between the legs, just over the engine: a flanged length of pipe.
    t = DEPTHS[1][0]
    a, b = l.at(t, 0, -0.9), r.at(t, 0, -0.9)
    parts += pipe("tie", m, [a, b], 0.62, (0.06, 0.94))
    x = Mould("ties")
    for g in (l, r):
        x.box(Frame(g.at(t, 0, -0.55), -g.n, g.d), 3.6, 2.4, 0.4, iron, 0.1, tone=1.05)
    parts.append(x.done())
    parts += crown("crown", m, CROWN, CROWN_R, 2, up=LEAN, base=False)
    return parts


def tackle(m):
    """The hook, hauled up under the crown block; its cable back over the awning to the drum in the winch house; the stay to the tank."""
    z, k = PULLEYS.z + CROWN_R * 1.08, 0.82
    parts = hook("hook", {**m, "iron": m["ochre"]}, V((0, PULLEYS.y, z)), V((0, 12.2, z)), k, spread=0.1, band=False)
    x = Mould("cable")
    lane = -(CROWN_R * 0.5 + 0.25 + 0.55) / 2
    a, b = PULLEYS + V((lane, CROWN_R * 0.96, -0.3)), V((DRUM.x + 0.9, DRUM.y + 1.62, DRUM.z + 0.3))
    x.turned(a, b - a, [(0, 0.2), ((b - a).length, 0.2)], m["cable"], 6, (False, False), tones=[1.25, 1.25])
    a, to = CROWN + V((1.9, 0.2, -1.9)), V((5.3, TANK.y + TANK_H - 0.1, TANK.z + TANK_R + 0.8))
    d = (to - a).normalized()
    for p, w in ((a, -1), (to, 1)):
        x.box(Frame(p + d * w * 0.45, LEFT, d), 1.4, 2.0, 0.55, m["frame"], 0.12, z=-0.27, tone=0.95)
    n = (to - a).length - 6.2
    x.turned(a, d, [(0, 0.2), (n, 0.2)], m["cable"], 6, (False, False), tones=[1.25, 1.25])
    x.turned(a + d * (n - 0.2), d, [(0, 0.3), (0.5, 0.62), (1.0, 0.62), (1.3, 0.42), (2.9, 0.42), (3.2, 0.62), (3.7, 0.62), (4.2, 0.3)], m["raw"], 7, tones=[0.8, 1.1, 1.2, 0.8, 0.8, 1.1, 1.2, 0.9])
    x.turned(a + d * (n + 3.8), d, [(0, 0.26), (2.4, 0.26)], m["raw"], 6, (False, False))
    parts.append(x.done())
    # The one lamp, on an arm out of the left leg (Loris.cs has the light just ahead of it).
    g = Leg(1)
    leg = g.at(0.31, 1)
    at = leg + V((1.3, 0.3, 1.9))
    parts += lamp("lamp", m, at, (0, -0.15, 1), leg + V((-0.5, 0, -0.5)), 1.2)
    print("LORIS: lamp", tuple(round(v, 1) for v in at), "crown", tuple(round(v, 1) for v in PULLEYS), "hook z", round(z, 1))
    return parts


# --- the engine's bay -----------------------------------------------------------------------------------------------------------------------

def bay(m):
    """What the engine lies in: two bearers between the rails, the gear case behind it, the cooler (a coil of pipe) before it, a tin screen between it
    and the crew's feet; and the two runs of pipe: the fuel from the tank's belly by a valve, the smoke back inside the frame to the flare."""
    x, iron = Mould("bay"), m["beam"]
    for z in (ENGINE.z - 2.2, ENGINE.z + 2.2):
        ibeam(x, [(-RAIL_X, ENGINE.y, z), (RAIL_X, ENGINE.y, z)], 1.3, 1.5, iron, AHEAD, 0.32, 0.3)
        for s in SIDES:
            x.box(Frame((s * 1.9, ENGINE.y - 0.02, z), "+y"), 1.5, 1.3, 0.3, m["rubber"], 0.0)
    # The gear case under the crew's floor, its shaft ahead into the engine's bell.
    x.rect(Frame((0, -1.9, 23.4), "+y"), 3.8, 5.6, [(0, 0), (3.0, 0), (3.6, -0.6)], m["iron"], 0.7, 1, (True, True), tones=[0.7, 1.1, 1.3])
    x.turned((0, ENGINE.y + 2.0, 26.0), "+z", [(0, 1.5), (0.5, 1.5), (0.55, 0.75), (5.2, 0.75)], m["iron"], 10, tones=[0.9, 1.1, 0.8, 0.9])
    x.pipe([(0, -0.4, 21.0), (0, -0.6, 7.4)], 0.5, m["raw"], 8)
    # The cooler: three runs of pipe to and fro, leaning low in the frame's head, so that the engine shows over it.
    r, half, runs = 0.52, 3.3, [V((0, 0.0, 40.3)), V((0, 1.3, 39.85)), V((0, 2.6, 39.4))]
    line = []
    for i, p in enumerate(runs):
        way = 1 if i % 2 == 0 else -1
        line += [p - LEFT * way * half, p + LEFT * way * half]
    line = [line[0] + V((0, -0.6, -2.4))] + line + [line[-1] + V((0, -1.0, -1.9))]
    x.pipe(line, r, m["lead"], 7, 0.62, 2, tones=[0.9, 1.1])
    for s in SIDES:
        d = (runs[2] - runs[0]).normalized()
        for e in (-0.62, 0.62):
            q = LEFT * s * 1.9 + V((0, -d.z, d.y)).normalized() * e
            x.bar(runs[0] - d * 1.2 + q, runs[2] + d * 0.8 + q, 0.9, 0.22, m["frame"], (0, -d.z, d.y), tones=[1.0, 1.2])
    ibeam(x, [(-RAIL_X, LOW - 0.9, 40.1), (RAIL_X, LOW - 0.9, 40.1)], 1.5, 1.4, iron, AHEAD, 0.3, 0.3)
    parts = [x.done()]
    # The screen on its two uprights.
    x, z = Mould("screen"), 26.5
    _corrugated(x, Frame((0, 6.3, z), "+z"), 15.6, 3.7, m["sheet"], ragged=0.12, tone=1.0)
    _corrugated(x, Frame((0, 2.5, z - 0.05), "+z"), 10.6, 4.2, m["sheet"], ragged=0.0, tone=0.85)
    for s in SIDES:
        _angle(x, (s * 4.9, LOW, z - 0.1), (s * 4.9, 8.1, z - 0.1), V((s, 0, 0)), V((0, 0, 1)), 1.0, 0.3, m["frame"], (0.5,))
    x.oil.append(((ENGINE.x, ENGINE.y + 1, ENGINE.z), 8.0))
    parts.append(x.done())
    parts += pipe("smoke", m, [(-4.1, ENGINE.y + 1.7, 29.4), (-3.1, ENGINE.y + 1.2, 27.4), (-3.1, -0.9, 26.0), (-3.1, -2.0, 1.1), (FLARE.x, -2.0, 1.1), (FLARE.x, FLARE.y, FLARE.z)], 0.62, (0.03,), mat=m["burnt"])
    parts += pipe("oil", m, [(8.9, TOP + 0.2, 4.2), (8.9, -1.8, 4.2), (8.9, -1.8, 13.1), (2.7, -1.8, 13.1), (2.7, -0.6, 27.6), (2.7, -0.2, 29.6)], 0.92, (0.02, 0.36), bend=2.0)
    parts += valve("tap", m, (8.9, -1.8, 8.7), "+z", 0.92, "+x", stem=0.5)
    return parts


# --- the pair -------------------------------------------------------------------------------------------------------------------------------

def roof_at(z):
    return ROOF_BACK + (ROOF - ROOF_BACK) * (z - HZ0) / (HZ1 - HZ0)


def pair(m):
    parts = tank("tank", m, TANK, TANK_R, TANK_H, hoops=2, ribs=2, hatch=(1, 0, 0.35), glass=(0.6, 0, -0.8), runs=5, vent=False)
    x, iron = Mould("house_frame"), m["frame"]
    cx, cz = (HX0 + HX1) / 2, (HZ0 + HZ1) / 2
    for px, ox in ((HX0, -LEFT), (HX1, LEFT)):
        for pz, oz in ((HZ0, -AHEAD), (HZ1, AHEAD)):
            _angle(x, (px, TOP - 0.1, pz), (px, roof_at(pz), pz), ox, oz, 1.35, 0.4, iron, (0.33, 0.66))
            x.box(Frame((px - ox.x * 0.5, TOP - 0.05, pz - oz.z * 0.5), "+y"), 2.6, 2.6, 0.4, iron, 0.1)
    for pz, k in ((HZ0, -1), (HZ1, 1)):                                      # the ring its house stands on, one big X under it on the outer sides
        x.box(Frame((cx, HOUSE, pz + k * 0.02), (0, 0, k)), HX1 - HX0 + 0.5, 1.0, 0.34, iron, 0.0, tone=1.15)
    for px, k in ((HX0, -1), (HX1, 1)):
        x.box(Frame((px + k * 0.02, HOUSE, cz), (k, 0, 0)), HZ1 - HZ0 + 0.5, 1.0, 0.34, iron, 0.0, tone=1.15)
    lo, hi = TOP + 0.9, HOUSE - 0.8
    for a, b, n in ((V((HX0, 0, HZ0 + 0.7)), V((HX0, 0, HZ1 - 0.7)), -LEFT), (V((HX0 + 0.7, 0, HZ0)), V((HX1 - 0.7, 0, HZ0)), -AHEAD)):
        saltire(x, a + UP * lo, b + UP * hi, b + UP * lo, a + UP * hi, n, 1.05, 0.32, iron)
    parts.append(x.done())
    # Its tin: the outer side, the back, the side to the tank; in front only a sill, over it the drum's window.
    x = Mould("house_walls")
    low = HOUSE + 0.5
    for f, w in ((Frame((HX0 + 0.12, 0, cz), "-x"), HZ1 - HZ0 - 0.7), (Frame((HX1 - 0.12, 0, cz), "+x"), HZ1 - HZ0 - 0.7), (Frame((cx, 0, HZ0 + 0.12), "-z"), HX1 - HX0 - 0.7)):
        _corrugated(x, f, w, 0, m["sheet"], lambda u, f=f: roof_at(f.p(u, 0).z) - 0.1, lambda u: low)
    sill = 18.4
    _corrugated(x, Frame((cx, 0, HZ1 - 0.12), "+z"), HX1 - HX0 - 0.7, 0, m["sheet"], lambda u: sill, lambda u: low)
    x.bar((HX0 + 0.4, sill, HZ1 + 0.16), (HX1 - 0.4, sill, HZ1 + 0.16), 0.7, 0.7, iron, tones=[1.3, 1.3])
    x.bar((HX0 + 0.4, ROOF - 0.5, HZ1 + 0.16), (HX1 - 0.4, ROOF - 0.5, HZ1 + 0.16), 0.9, 0.7, iron, tones=[1.2, 1.2])
    x.new().face([(HX0 + 0.3, sill - 0.6, HZ0 + 0.3), (HX1 - 0.3, sill - 0.6, HZ0 + 0.3), (HX1 - 0.3, sill - 0.6, HZ1 - 0.3), (HX0 + 0.3, sill - 0.6, HZ1 - 0.3)], m["deck"], None, 0.7, UP)
    x.new().face([(HX0 + 0.3, sill - 0.7, HZ0 + 0.3), (HX1 - 0.3, sill - 0.7, HZ0 + 0.3), (HX1 - 0.3, sill - 0.7, HZ1 - 0.3), (HX0 + 0.3, sill - 0.7, HZ1 - 0.3)], m["deck"], None, 0.7, -UP)
    parts.append(x.done())
    x, rise = Mould("house_roof"), (ROOF - ROOF_BACK) / (HZ1 - HZ0)
    n, along = V((0, 1, -rise)).normalized(), V((0, rise, 1)).normalized()
    f, long, wide = Frame(V((cx, roof_at(cz + 0.4) + 0.12, cz + 0.4)), n, along), HZ1 - HZ0 + 3.0, HX1 - HX0 + 2.0
    _corrugated(x, f, wide, long, m["sheet"], ragged=0.35)
    for v in (-0.3, 0.32):
        x.box(f, wide - 0.6, 0.8, 0.3, iron, 0.0, (False, True), z=0.46, v=v * long, tone=1.1)
        for u in (-0.4, -0.05, 0.36):
            x.rivet(f.p(u * wide, v * long, 0.76), n, m["raw"], 0.32, 1.2)
    g = Frame(f.p(-wide * 0.17, long * 0.02, 0.5), n, along + V((0.12, 0, 0)))   # a plate over a leak
    x.box(g, wide * 0.32, long * 0.4, 0.16, m["other"], 0.0, (False, True), tone=0.8)
    parts.append(x.done())
    parts += drum(m)
    parts += mark("wells", m, Frame((HX0 + 0.12, 16.6, cz - 0.4), "-x"), "tally", 5.0, 4.4, m["paint"], 0.55)
    # The engine's other fuel tank, lying at the house's feet.
    parts += vessel("fuel", m, (cx, TOP + 4.02, cz - 2.1), (cx, TOP + 4.02, cz + 2.1), 2.3, 1, 2, runs=3, foot=1.2, hatch=None)
    for z in (-1.43, 1.43):                                                  # what its saddles stand on
        parts += strut(f"cradle{z}", m, (HX0 + 0.2, TOP - 0.06, cz + z), (HX1 - 0.1, TOP - 0.06, cz + z), "M", ("+y", "+z" if z > 0 else "-z"), ends=False)
    parts += flare("flare", m, FLARE, FLARE_H, 0.78, lean=(0, 0, -0.3))
    x = Mould("brackets")
    for y in (HOUSE - TOP + 4.6, 5.5):
        z = FLARE.z - 0.3 * y / FLARE_H
        _band(x, m, (FLARE.x, FLARE.y + y, z), "+y", 0.78, "+z", HZ0 - z - 0.8)
    parts.append(x.done())
    print("LORIS: flare's mouth", tuple(round(v, 1) for v in FLARE + V((0, FLARE_H, -0.3))))
    return parts


def drum(m):
    """The hook's drum in the winch house, its shaft through both walls, a brake disc with its lever on the outer end."""
    x, c = Mould("drum"), DRUM
    wide, r, R, n = 3.9, 1.5, DRUM_R, 5
    prof = [(-wide / 2, r * 0.94)]
    for i in range(n):
        t = -wide / 2 + wide * (i + 0.5) / n
        prof += [(t - wide / n * 0.32, r * 1.06), (t + wide / n * 0.32, r * 1.06), (t + wide / n * 0.5, r * 0.93)]
    x.turned(c, "+x", prof, m["cable"], 12, (False, False), tones=[0.9] + [2.1, 2.1, 0.9] * n)
    for k in (-1, 1):
        x.turned(c + LEFT * k * (wide / 2 + 0.25), LEFT * k, [(-0.25, R * 0.9), (-0.25, R), (0.25, R), (0.3, R * 0.8), (0.15, R * 0.75), (0.15, r * 0.6), (0.5, r * 0.5)], m["iron"], 16, tones=[0.9, 1.4, 1.4, 1.1, 0.8, 0.9, 1.1])
    x.turned(V((HX0 - 1.5, c.y, c.z)), "+x", [(0, 0.45), (HX1 - HX0 + 2.4, 0.45)], m["raw"], 7)
    x.box(Frame((HX0 - 0.12, c.y, c.z), "-x"), 2.6, 2.0, 0.5, m["iron"], 0.14, z=0.3)
    x.turned((HX0 - 1.0, c.y, c.z), "-x", [(-0.3, 1.9), (-0.3, 2.1), (0.3, 2.1), (0.36, 1.8), (0.2, 1.7), (0.2, 0.7), (0.5, 0.6)], m["iron"], 16, tones=[0.8, 1.3, 1.35, 1.1, 0.75, 0.9, 1.2])
    foot = V((HX0 - 1.0, c.y - 1.6, c.z + 1.6))
    x.bar(foot, foot + V((0, 0.6, 3.6)), 0.4, 0.65, m["frame"], tones=[1.1, 1.3])
    x.bar(foot + V((0, 0.42, 2.6)), foot + V((0, 0.66, 4.0)), 0.55, 0.8, m["accent"], tones=[1.0, 1.1])
    return [x.done()]


def belt(m, y, tall=1.5):
    """The flat iron belt round the pair, in the one ochre: round the tank's far half, straight across the gap, round the house's legs."""
    e, r = 0.42, TANK_R * 1.012 + 0.10
    x0, x1, z0, z1 = HX0 - 0.1, HX1 + 0.1, HZ0 - 0.1, HZ1 + 0.1
    c, line = V((TANK.x, 0, TANK.z)), []

    def touch(p, way):
        """Where the straight run from p meets the tank's round, on the side way (1 ahead, -1 behind)."""
        to = p - c
        return math.atan2(to.z, to.x) - way * math.acos(r / to.length)
    f, b = touch(V((x1, 0, z1 + e)), 1), touch(V((x1, 0, z0 - e)), -1)
    line += [V((x1 - 0.3, 0, z1 + e)), V((x0 + 0.2, 0, z1 + e)), V((x0 - e, 0, z1 - 0.2)), V((x0 - e, 0, z0 + 0.2)), V((x0 + 0.2, 0, z0 - e)), V((x1 - 0.3, 0, z0 - e))]
    n = 14
    b = b - math.tau if b > f else b
    turn = [b + ((f + math.tau if f < b else f) - b) * i / n for i in range(n + 1)]
    line += [c + V((math.cos(a), 0, math.sin(a))) * r for a in turn]
    mid = sum(line, V((0, 0, 0))) / len(line)
    rings = []
    for i, p in enumerate(line):
        t = (line[(i + 1) % len(line)] - line[i - 1]).normalized()
        o = V((t.z, 0, -t.x))
        o = o if o.dot(p - mid) > 0 else -o
        rings.append([V((q.x, y + v, q.z)) for q, v in ((p, -tall / 2), (p + o * 0.36, -tall / 2), (p + o * 0.36, tall / 2), (p, tall / 2))])
    x = Mould("belt")
    x.loft(rings + [rings[0]], m["ochre"], (False, False), tones=[_off(0.12) for _ in rings] + [1.0], points=[0.8, 0.95, 1.2, 1.3])
    return [x.done()]


# --- the crew's place -----------------------------------------------------------------------------------------------------------------------

def awning(m):
    """The tin awning over the crew: three sheets, one of them painted like the tank, on an iron across the pair's front, propped up by two pipes."""
    x = Mould("awning")
    for x0, x1, back, long, lift, mat, tone in ((-12.9, -5.0, 1.9, 8.6, 0.0, "sheet", 1.0), (-5.6, 3.1, 1.6, 8.9, 0.42, "paint", 1.2), (2.6, 10.2, 0.0, 7.6, 0.0, "sheet", 1.05)):
        f = Frame(over((x0 + x1) / 2, (long - back) / 2, lift), AWNING_OUT, AWNING)
        _corrugated(x, f, x1 - x0, long + back, m[mat], ragged=0.3, tone=tone)
    for v, p0, p1 in ((0.2, -12.4, 10.1), (6.9, -12.4, 10.1)):
        f = Frame(over((p0 + p1) / 2, v, -0.62), AWNING_OUT, AWNING)
        x.box(f, p1 - p0, 0.95, 0.6, m["frame"], 0.0, (True, True), tone=1.0)
    for px in (HX0 + 0.5, HX1 - 0.5):                                        # to the winch house, and a saddle on the tank
        x.bar((px, 17.0, HZ1), (px, 17.0, HINGE.z + 0.4), 0.8, 0.9, m["frame"])
    x.box(Frame((TANK.x, 17.0, TANK.z + TANK_R - 0.2), "+z"), 3.4, 1.7, 1.2, m["frame"], 0.12)
    for px, foot in ((HX0 + 0.3, V((HX0 + 0.3, HOUSE - 0.1, HZ1 + 0.45))), (9.95, V((9.95, HOUSE + 0.2, TANK.z + math.sqrt(TANK_R ** 2 - (9.95 - TANK.x) ** 2) + 0.6)))):
        x.pipe([over(px, 6.8, -0.7), foot], 0.42, m["frame"], 6, tones=[1.05, 0.9])
        x.box(Frame(foot - AHEAD * 0.35, "+z"), 1.4, 2.2, 0.55, m["frame"], 0.1, tone=0.95)
    # The windbreak lies rolled up on it, at the house's foot.
    return [x.done()] + roll("windbreak", {**m, "leather": m["frame"]}, over(-9.2, 0.6, 1.35), "+x", 6.6, 1.05, m["canvas"])


def crew(m):
    """The floor, three seats, the driver's valve wheel, a rail for the feet, and one bent pipe round it all over the screen, by which one climbs up. The
    front wheels spring up to y 3.7 under its corners: from z 21.4 on it is only a plate there."""
    from build_poses import wheel
    parts = deck("floor", m, -9.0, 9.0, 13.3, 21.35, FLOOR, beams=None) + deck("toes", m, -5.8, 5.8, 21.4, 26.2, FLOOR, beams=None)
    for i, p in enumerate(SEATS):
        parts += seat(f"seat{i}", m, V(p) + V((0, 0, 0.3)), FLOOR + 0.06 * (1 + i % 2))
    hub, normal, _ = wheel(SEATS[0], 2.0)
    z = 26.0
    y = hub[1] + (z - hub[2]) * normal[1] / normal[2]
    parts += helm("helm", m, SEATS[0], z)
    side = [V((8.9, FLOOR - 1.2, 20.3)), V((8.9, 8.9, 20.3)), V((8.2, 8.5, z + 0.2))]
    parts += pipe("dash", m, side + [V((-p.x, p.y, p.z)) for p in side[::-1]], 0.5, (), bend=1.5)
    parts += pipe("footrail", m, [(-7.3, FLOOR + 0.95, 24.9), (7.3, FLOOR + 0.95, 24.9)], 0.36, ())
    x = Mould("plates")
    for s in SIDES:
        x.box(Frame((s * 6.6, FLOOR - 0.14, 23.8), "+y"), 1.9, 4.8, 0.25, m["frame"], 0.0, tone=0.85)     # the toe plate
        x.box(Frame((s * 8.7, FLOOR - 0.55, 20.3), (s, 0, 0)), 1.7, 1.5, 0.3, m["frame"], 0.1, tone=0.95)      # the dash's foot
    for px in (-6.9, -2.6, 2.6, 6.9):
        x.bar((px, FLOOR, 24.9), (px, FLOOR + 0.95, 24.9), 0.5, 0.5, m["frame"], AHEAD)
    parts.append(x.done())
    parts += lever("brake", m, (-2.9, FLOOR, 21.6), (0.2, 4.6, -0.8))
    for s in SIDES:
        parts += ladder(f"steps{s}", m, (s * 10.3, -4.4, 18.0), (s * 9.25, FLOOR - 0.1, 18.0), 3.2, 0, "+x" if s > 0 else "-x", 2.2)
    print("LORIS: dash at y", round(y, 2))
    return parts


def guards(m):
    """Two guards over the front wheels, the right one shorter and from another rig; so high that balloon tyres spring up under them."""
    parts = guard("guard1", m, (FRONT_X + 0.8, HUB + 1.5, FRONT_Z), 6.6, 4.4, 44, 164, stay=5.6)
    parts += guard("guard-1", m, (-FRONT_X - 0.8, HUB + 1.5, FRONT_Z), 6.6, 4.4, 62, 152, m["other"], stay=-5.6)
    return parts


# --- the axles ------------------------------------------------------------------------------------------------------------------------------

def axles(m, lift=0.0):
    """The suspension: a cast differential at each axle, a pack of leaves under each rail with its hangers, the shafts out of the gear case (the game draws
    the half axles). The one for rough ground holds its hubs lower by lift, on longer hangers, and has a damper beside each pack."""
    x, y = Mould("axles"), HUB - lift
    for z, top in ((FRONT_Z, LOW - RAIL_H + 0.3), (REAR_Z, LOW - 2.0)):
        x.turned((0, y, z - 1.7), "+z", [(0, 0.7), (0.3, 1.3), (1.0, 1.75), (2.4, 1.75), (3.1, 1.3), (3.4, 0.7)], m["iron"], 12, tones=[0.8, 1.0, 1.1, 1.1, 1.0, 0.8])
        x.turned((-6.0, y, z), "+x", [(0, 0.8), (3.7, 1.0), (4.4, 1.5), (7.6, 1.5), (8.3, 1.0), (12.0, 0.8)], m["iron"], 10, tones=[1.0] * 6)
        for s in SIDES:
            packs = ((5.2, -0.95), (3.9, -1.4), (2.6, -1.85)) + (((1.6, -2.3),) if lift else ())
            for half, dy in packs:
                q = [(-half, 0.5), (-half * 0.5, 0.12), (0, 0), (half * 0.5, 0.12), (half, 0.5)]
                x.loft([[V((s * RAIL_X + u, y + dy + rise - v, z + e)) for u, v in ((-0.6, 0), (0.6, 0), (0.6, 0.4), (-0.6, 0.4))] for e, rise in q], m["raw"], shade=0.8, side=[1.1, 0.9, 0.7, 0.9])
            for e in (-1, 1):
                x.bar((s * RAIL_X, y - 0.6, z + e * 4.9), (s * RAIL_X, top, z + e * 5.2), 1.0, 0.8, m["frame"], (1, 0, 0))
                if lift:
                    a, b = V((s * (RAIL_X - 1.35), y - 0.2, z + e * 1.1)), V((s * (RAIL_X - 1.35), top + 0.2, z + e * 3.6))
                    d = (b - a).normalized()
                    n = (b - a).length
                    x.turned(a, d, [(0, 0.3), (n * 0.45, 0.3)], m["raw"], 7)
                    x.turned(a + d * n * 0.4, d, [(0, 0.4), (0, 0.62), (n * 0.6, 0.62), (n * 0.6, 0.3)], m["paint"], 9, tones=[0.7, 1.0, 1.1, 0.8])
            x.bar((s * RAIL_X, y + packs[-1][1] - 0.55, z), (s * RAIL_X, y + 0.6, z), 1.5, 1.7, m["iron"], (1, 0, 0))
            if lift:
                x.box(Frame((s * (RAIL_X - 1.15), top + 0.25, z), "+y", AHEAD), 1.7, 8.2, 0.4, m["frame"], 0.1)
    x.rect(Frame((0, -2.9, 5.0), "+y"), 3.4, 5.0, [(0, 0), (2.6, 0), (3.2, -0.6)], m["iron"], 0.7, 1, (True, True), tones=[0.7, 1.1, 1.3])
    x.pipe([(0, -1.4, 7.4), (0, y, FRONT_Z - 1.6)], 0.5, m["raw"], 8)
    x.pipe([(0, -1.4, 2.6), (0, y, REAR_Z + 1.6)], 0.5, m["raw"], 8)
    return [x.done()]


def tyre(m, x0, x1, z):
    """A tyre from x0 to x1, for the window's picture alone: the game draws build_tyres.py's."""
    x, w, r = Mould("tyre"), abs(x1 - x0), 5.15
    x.turned((min(x0, x1), HUB, z), "+x", [(0, 3.0), (0, r - 0.5), (0.4, r - 0.15), (w - 0.4, r - 0.15), (w, r - 0.5), (w, 3.0)], m["rubber"], 32)
    for i in range(9):
        a = math.pi * (i + 0.5) / 9
        for k in (-1, 1):
            x.box(Frame(((x0 + x1) / 2 + k * w * 0.27, HUB + math.sin(a + k * 0.08) * (r - 0.2), z + math.cos(a + k * 0.08) * (r - 0.2)), (0, math.sin(a), math.cos(a)), LEFT), 1.1, w * 0.4, 0.4, m["rubber"], 0.0)
    return x.done()


def main():
    reset()
    reseed(5)
    os.makedirs(OUT, exist_ok=True)
    prefix = "madbeep_loris_p_"
    m = materials(option("paint", "sand"))
    # In the icons the paint lies half a tile aside: its picture's dark foot would run along the lying tank's top.
    m["paint"].node_tree.nodes["Mapping"].inputs["Location"].default_value = (0.5, 0, 0)
    # The frame's beams: the lattice's iron, a shade lighter, for they lie in the shade of what they carry.
    m["beam"] = tiled_material("FrameLight", "greywall02.dds", 13, "wallbasic01_n_HI.dds", rough=0.9, tint=(0.33, 0.307, 0.268))
    # The armour's plates: lighter than the lattice, darker than the tanks.
    m["plate"] = tiled_material("Plate", "greywall02.dds", 21, "Scratch_C_13_n.dds", rough=0.9, tint=(0.33, 0.305, 0.27))
    # The kit's timber, browner: in the game's noon it turned pale grey.
    m["wood"] = tiled_material("Wood", "OldTimber_DIF.dds", 13, "OldTimber_NML.dds", rough=0.95, tint=(0.55, 0.515, 0.47))
    # The accent's ochre for bigger faces than a valve wheel's: without its black spots.
    m["ochre"] = tiled_material("Ochre", "greywall02.dds", 11, "Scratch_C_13_n.dds", rough=0.9, tint=(0.355, 0.31, 0.232))
    body = frame(m) + a_frame(m) + tackle(m) + bay(m) + pair(m) + belt(m, 13.6) + awning(m) + crew(m) + guards(m)
    if "--count" in ARGS:
        for ob in sorted(flat(body), key=lambda o: -sum(len(p.vertices) - 2 for p in o.data.polygons)):
            print("COUNT wrote", ob.name, sum(len(p.vertices) - 2 for p in ob.data.polygons))
    used = finish("body", body, f"{OUT}/meshes/madbeep_loris_body.mesh", prefix)
    for name, lift in (("axles", 0.0), ("axles_lifted", 1.5)):
        used += finish(name, axles(m, lift), f"{OUT}/meshes/madbeep_loris_{name}.mesh", prefix, -8, 6)
    for name, build in BODIES.items():
        reseed(5)
        used += finish(name, build(m), f"{OUT}/meshes/madbeep_loris_{name}.mesh", prefix, TOP, TOP + 12)
    for name, build in ARMOUR.items():
        reseed(5)
        used += finish(f"armour_{name}", build(m), f"{OUT}/meshes/madbeep_loris_armour_{name}.mesh", prefix, -4, 8)
    # The tank lying loose: the same mesh, the middle of its underside at the origin.
    item = bpy.data.objects["tanker"].copy()
    item.data = item.data.copy()
    bpy.context.collection.objects.link(item)
    lo, hi = (V([f(v.co[k] for v in item.data.vertices) for k in range(3)]) for f in (min, max))
    item.data.transform(Matrix.Translation(-V(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    used += export(item, prefix, f"{OUT}/meshes/madbeep_loris_tanker_item.mesh", _weather(0, 12, 0.0, [], []))
    write_tiled_materials(f"{OUT}/materials/madbeep_loris_rig.material", prefix, used, OUT)
    if PICTURE:
        picture([bpy.data.objects["body"], bpy.data.objects["axles"]], PICTURE,
                [tyre(m, s * a, s * b, z) for s in SIDES for a, b, z in ((8.6, 11.95, FRONT_Z), (5.95, 8.9, REAR_Z), (9.4, 12.35, REAR_Z))],
                beneath=[suspension_frame([(FRONT_Z, 8.6, HUB), (REAR_Z, 5.95, HUB)])])


main()
