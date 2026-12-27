"""Builds the Knot in Blender (headless) and writes the game meshes: the drillers' small car. Its frame is one pipe as thick as a thigh that one can follow
with a finger from end to end: from the tap at the tail's right it runs forward over the rear wheel and under the pale vessel, comes down behind the
driver, goes along under the riders' floor, round the nose through a gate valve (that bend is the bumper) and back the same way on the left, where its
end turns up and is the flare. The vessel lying across on it behind the riders is the fuel tank, the engine stands below it as it is, the bay lies behind.

    KENSHI_PATH=<Kenshi> Blender -b --factory-startup --python build_knot.py -- <textures dir> <out dir> [--quick] [--picture <png>] [--icons <dir>]

Made of the drillers' kit (rigkit.py). Beside the body it makes what the bay takes and the two stages of armour. --quick bakes with few samples.

Geometry is in the game's vehicle space (units of 10 cm; x across, +x the left, y up, z forward, the origin in the middle of the physics box).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from blendkit import PICTURE, join, picture, reset, suspension_frame, write_tiled_materials  # noqa: E402
import enginekit as ek  # noqa: E402
import rigkit as wk  # noqa: E402
from rigkit import *  # noqa: E402,F403

ARGS = sys.argv[sys.argv.index("--") + 1:]
OUT, SAMPLES = ARGS[1], 12 if "--quick" in ARGS else 48

# The run: its radius, its height under the riders and over the rear wheels, how far from the middle it lies at the back and at the nose.
R, KEEL, HIGH, WIDE, NARROW = 1.9, -2.5, 4.8, 7.7, 4.6
# Along z: the nose, the foot and the head of its rise behind the seats, its end at the tail; the valves on it over the rear wheels.
NOSE, FOOT, HEAD, TAIL, VALVE_Z = 20.3, -0.6, -3.8, -22.3, -17.4
SLOPE = (WIDE - NARROW) / (NOSE - FOOT)
GATE = 2.1                          # half the length a gate valve takes of the run
# The floors' tops, before and behind the vessel; the riders' seats' points (Knot.cs), 2.5 under their feet; the girder their feet reach.
FLOOR, BAY = 0.0, -1.0
SEAT_X, SEAT_Y, SEAT_Z = 3.5, FLOOR - 2.5, 3.2
DASH = 12.9                         # it stands on the run's flanges there, as far ahead as the turned front tyres leave room for them
# The vessel: its middle, its radius, half its straight wall, its saddles' x.
VESSEL_Y, VESSEL_Z, VESSEL_R, VESSEL_HALF, SADDLE = 11.3, -7.6, 4.5, 8.4, 6.9
BEARER, ENGINE_Z = -1.2, -5.8       # the engine's bearers' top and its middle (Knot.cs, the engine's mount)
WALL, LEG, TAIL_Z = -11.6, -20.5, -23.4     # the girder before the bay, the legs behind the wheels, the girder behind the bay
STEP = 5.2, 9.0                     # the straps of the steps at the riders' sides
# The wheels at rest, and the height the drive shafts leave the axles at (Knot.cs).
FRONT, REAR, AXLE_Y = (10.97, -4.78, 16.4), (10.38, -3.88, -17.2), -4.5
FLARE = V((WIDE - 0.1, HIGH + 4.2, TAIL - 0.35))     # where the left run ends and its stack begins
LEAN = V((0.5, 8.3, -1.5))         # the stack, from its foot to its mouth: away from the bay, out of the guns' way
HOT = (0.66, 0.55, 0.47)            # burnt pipe, a share of its colour
# What the bay takes (Knot.cs): the gun's foot, its gunner's seat's point, the bench's (its riders' x to both sides).
GUN, GUNNER, BENCH = V((0, 16.5, -13.3)), V((0, BAY, -17.8)), V((2.8, BAY - 2.5, -13.5))
# The armour plates' cab: half its width and its outline from the side (y, z): the breastplate up to its slot, then on from the slot to the vessel.
SIDE, BREAST, ROOF = 7.15, ((-0.9, 15.1), (7.5, 14.6), (9.4, 13.5)), ((10.9, 12.5), (12.9, 8.4), (13.2, -4.6))
EAVE = 10.6                         # how long their plates over the rear wheels are


def gauge(z):
    """How far from the middle the run lies at z, ahead of its rise."""
    return WIDE - (z - FOOT) * SLOPE


def sill(s, z, out=0.0, up=0.0, turn=0.0):
    """A Frame on the skin of the run under the riders, on side s at z, looking outwards, turned up by turn (radians)."""
    d = V((-s * SLOPE, 0, 1)).normalized()
    o = V((0, 1, 0)).cross(d) * s
    o, u = o * math.cos(turn) + V((0, 1, 0)) * math.sin(turn), V((0, 1, 0)) * math.cos(turn) - o * math.sin(turn)
    return Frame(V((s * gauge(z), KEEL, z)) + o * (R + out) + u * up, o, u)


# --- the run ----------------------------------------------------------------------------------------------------------------------------------

def lay(x, m, corners, stops, heat=None, sides=16):
    """A run of pipe through its corners [(point, bend)] in spools from flange to flange, each a little another shade. stops: after which corner, how far
    along the straight that follows, and half the length something else takes there (0: a flange pair). Returns the middle line."""
    pts, bends, line = [V(p) for p, _ in corners], [], []
    for i, (p, b) in enumerate(corners):
        p = V(p)
        a, c = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        bends.append((p + (a - p).normalized() * b, p, p + (c - p).normalized() * b, b))
    spools, spool = [], []
    for i, (s, p, e, b) in enumerate(bends):
        spool += [(s.lerp(p, t).lerp(p.lerp(e, t), t), 0.92 if k in (0, 10) else 1.05) for k, t in enumerate(k / 10 for k in range(11))] if b else [(p, 0.9)]
        if i + 1 == len(bends):
            break
        to, at = bends[i + 1][0], e
        d = (to - e).normalized()
        for along, half in sorted(stops.get(i, ())):
            c = e + d * along
            end = c - d * half
            n = int((end - at).length / 4)
            spool += [(at.lerp(end, (k + 1) / (n + 1)), 1.0) for k in range(n)] + [(end, 0.8)]
            spools.append(spool)
            at = c + d * half
            spool = [(at, 0.8)]
            if not half:
                x.flange(c, d, R, m["flange"], sides, studs=8, tone=wk._off(0.08))
                x.oil.append((c, R * 2.2))
        n = int((to - at).length / 4)
        spool += [(at.lerp(to, (k + 1) / (n + 1)), 1.0) for k in range(n)]
    for path in spools + [spool]:
        path = [q for j, q in enumerate(path) if j == 0 or (q[0] - path[j - 1][0]).length > 1e-3]
        rings, _ = wk._sweep([q for q, _ in path], [R] * len(path), sides)
        k, tones = wk._off(0.1), []
        for q, t in path:
            hot = max(0.0, 1 - (q - V(heat)).length / 10) if heat else 0.0
            tones.append(wk._mul(wk._mix(1.0, HOT, hot), k * t * wk._off(0.05)))
        x.loft(rings, m["lead"], (True, True), tones=tones)
        line += [q for q, _ in path]
    return line


def gate(x, m, at, d, up="+y", wheel=2.35, big=3.0):
    """The drillers' gate valve in the run: a flat cast body between two flange pairs, a bonnet bolted on it, the wheel on its stem 5.9 over the run's middle. big: the
    flanges' radius."""
    at, d, u = V(at), wk._dir(d), wk._dir(up)
    t = GATE - 0.96
    for k in (-1, 1):
        x.turned(at, d * k, [(t, 1.0), (t, big), (t + 0.42, big), (t + 0.48, big * 0.9), (t + 0.54, big), (GATE, big), (GATE, R * 0.96)], m["flange"], 16, (False, False), tones=[0.6, 1.1, 1.05, 0.35, 1.05, 1.3, 0.9])
        ex, ey, w = wk._axes(d * k)
        for i in range(8):
            a = math.tau * (i + 0.5) / 8
            x.rivet(at + (ex * math.cos(a) + ey * math.sin(a)) * (R + big) * 0.5 + w * GATE, w, m["raw"], (big - R) * 0.29, 1.2)
    x.turned(at, d, [(-t, big * 0.84), (-t * 0.55, big * 0.9), (t * 0.55, big * 0.9), (t, big * 0.84)], m["lead"], 16, (False, False), tones=[0.65, 1.0, 1.0, 0.65])
    f = Frame(at + u * 1.6, u, d)
    x.rect(f, 3.6, 2.3, [(0, 0.15), (1.7, 0)], m["lead"], 0.7, 2, (False, False), tones=[0.8, 1.05])
    x.rect(f, 4.6, 3.3, [(1.6, -0.1), (1.62, 0), (1.95, 0), (2.02, -0.2), (2.09, 0), (2.42, 0), (2.52, -0.12)], m["flange"], 0.8, 2, tones=[0.6, 1.0, 1.0, 0.35, 1.05, 1.25, 1.3])
    for a in (-1.8, 0, 1.8):
        for b in (-1.2, 1.2):
            x.bolt(f.p(a, b, 2.45), u, m["raw"], 0.33, 0.32)
    x.rect(f, 2.9, 2.0, [(2.5, 0), (2.9, 0), (3.5, -0.42)], m["lead"], 0.6, 2, tones=[0.8, 1.1, 1.25])
    x.turned(f.p(0, 0, 3.4), u, [(0, 0.62), (0.3, 0.62), (0.36, 0.3), (1.1, 0.3)], m["raw"], 8, tones=[0.8, 1.15, 0.9, 1.0])
    wk._handwheel(x, m, f.p(0, 0, 4.0), u, wheel, 0.4)
    x.oil.append((f.p(0, 0, 1.6), 5.5))


def run(m):
    """The frame, both its sides; rope round it where the driver takes hold of it to climb in."""
    x, lines = Mould("run"), {}
    for s in (1, -1):
        corners = [((s * GATE, KEEL, NOSE), 0), ((s * NARROW, KEEL, NOSE), 2.5), ((s * WIDE, KEEL, FOOT), 2.9), ((s * WIDE, HIGH, HEAD), 2.9), ((s * WIDE, HIGH, TAIL), 2.9 if s > 0 else 0)]
        if s > 0:
            corners.append((tuple(FLARE), 0))
        ahead, rise = V((NARROW, 0, NOSE)) - V((WIDE, 0, FOOT)), math.hypot(HIGH - KEEL, HEAD - FOOT)
        stops = {1: [((NOSE - 12.9) / math.cos(math.atan(SLOPE)) - 2.5, 0)], 2: [(rise / 2 - 2.9, 0)], 3: [(HEAD - 2.9 - VALVE_Z, GATE)]}
        lines[s] = lay(x, m, corners, stops, (WIDE, HIGH + 4, TAIL) if s > 0 else None)
        gate(x, m, (s * WIDE, HIGH, VALVE_Z), "+z", big=2.5)                  # small flanges: the elbows of two in the bay are between them
        if s < 0:                                                             # the tap's lid
            x.flange((s * WIDE, HIGH, TAIL - 0.1), "-z", R, m["flange"], 16, studs=8, blind=True)
    gate(x, m, (0, KEEL, NOSE), "+x")
    x.turned((0, KEEL - 2.88, NOSE), "-y", [(0, 0.8), (0.5, 0.8), (0.5, 0.45), (0.9, 0.42)], m["raw"], 6, tones=[0.8, 1.0, 0.8, 1.1])     # its drain
    path = [q for q in lines[-1] if -7.0 < q.z < -1.0 and q.y > 2.6]
    radii = [R + 0.04] + [R + 0.2 + wk.RNG.uniform(-0.03, 0.04) for _ in path[2:]] + [R + 0.04]
    x.loft(wk._sweep(path, radii, 14)[0], m["rope"], (False, False), tones=[0.4] + [0.66 * wk._off(0.12) for _ in path[2:]] + [0.4])
    return [x.done()]


# --- what it carries --------------------------------------------------------------------------------------------------------------------------

def body(m):
    """The vessel in its two saddles on the run, strapped down to them; its lids, a patch, and the pipe the engine drinks from."""
    a, b, r = V((-VESSEL_HALF, VESSEL_Y, VESSEL_Z)), V((VESSEL_HALF, VESSEL_Y, VESSEL_Z)), VESSEL_R
    parts = vessel("vessel", m, a, b, r, hoops=0, saddles=0, hatch=None, runs=3, band=True, sides=20)
    x = Mould("saddles")
    wk._manhole(x, m, Frame((3.7, VESSEL_Y + r * 0.97, VESSEL_Z), "+y", "+x"), 1.35, 0.25)          # low: the guns pass over it
    for s in (-1, 1):
        c, low = V((s * SADDLE, VESSEL_Y, VESSEL_Z)), HIGH + 0.9
        arc = [c + V((0, -r * math.cos(q), r * math.sin(q))) for q in (1.1, 0.75, 0.4, 0.0, -0.4, -0.75, -1.1)]
        base = [V((c.x, low, VESSEL_Z + k * r * 0.72)) for k in (-1, 1)]
        x.loft([[p + V((w, 0, 0)) for p in arc + base] for w in (-0.7, 0.7)], m["frame"], side=[0.9] * 6 + [1.25, 0.8, 1.25])
        wk._hoop(x, m, a, V((1, 0, 0)), VESSEL_HALF + s * SADDLE, r, 20, m["iron"], 0.5, 0.26)
        for k in (-1, 1):                                                     # the strap's ends on the saddle
            q = c + V((0, -r * math.cos(1.25), k * r * math.sin(1.25)))
            o = (q - c).normalized()
            x.box(Frame(q + o * 0.1, o, "+x"), 1.7, 1.9, 0.62, m["iron"], 0.12, tone=1.05)
            x.bolt(q + o * 0.7, o, m["raw"], 0.42, 0.45)
        for z in (VESSEL_Z - 2.7, VESSEL_Z + 0.75):
            wk._band(x, m, (s * WIDE, HIGH, z), "+z", R, mat=m["iron"])
        # a hand hole's lid in the middle of its end
        end = V((s * (VESSEL_HALF + VESSEL_R * 0.6), VESSEL_Y, VESSEL_Z))
        x.turned(end, (s, 0, 0), [(-0.1, 1.75), (0.14, 1.75), (0.2, 1.4), (0.42, 1.35), (0.5, 1.1)], m["flange"], 12, (False, True), tones=[0.7, 1.0, 0.8, 1.2, 1.3])
        for i in range(5):
            q = math.tau * (i + 0.3) / 5
            x.rivet(end + V((s * 0.14, math.cos(q) * 1.57, math.sin(q) * 1.57)), (s, 0, 0), m["raw"], 0.2, 1.2)
        x.oil.append((tuple(end - V((0, 1.2, 0))), 3.6))
    # the patch: a bent plate bolted over a hole
    u0, u1, a0, a1 = -5.2, -1.4, 0.5, 1.3
    ring = lambda u, e: [V((u, VESSEL_Y + (r + e) * math.cos(q), VESSEL_Z + (r + e) * math.sin(q))) for q in (a0 + (a1 - a0) * i / 4 for i in range(5))]
    x.loft([ring(u0, 0.0) + ring(u0, 0.2)[::-1], ring(u1, 0.0) + ring(u1, 0.2)[::-1]], m["lead"], shade=0.95, points=[0.7] * 5 + [1.2] * 5)
    for u in (u0 + 0.5, u1 - 0.5):
        for q in (a0 + 0.12, a1 - 0.12):
            o = V((0, math.cos(q), math.sin(q)))
            x.rivet(V((u, VESSEL_Y, VESSEL_Z)) + o * (r + 0.19), o, m["raw"], 0.32, 1.1)
    # its cock, and the filter bowl on the girder behind the engine
    bowl = V((-4.5, 5.0, WALL + 1.3))
    x.turned((-3.4, VESSEL_Y - r + 0.3, VESSEL_Z - 1.6), "-y", [(0, 1.0), (0.7, 1.0), (0.75, 0.5), (1.3, 0.5)], m["flange"], 10, tones=[0.8, 1.1, 0.9, 0.9])
    x.turned(bowl, "-y", [(-0.4, 0.5), (-0.4, 0.95), (0.1, 0.95), (0.15, 0.75), (1.7, 0.75), (1.95, 0.45)], m["raw"], 10, tones=[1.2, 1.2, 1.0, 0.8, 0.9, 0.8])
    x.box(Frame(bowl + V((0, -0.1, -0.7)), "-z"), 1.2, 0.8, 0.8, m["iron"], 0.0)
    return parts + [x.done()] + hose("feed", m, [(-3.4, VESSEL_Y - r - 0.9, VESSEL_Z - 1.6), (-3.7, 5.2, VESSEL_Z - 2.2), bowl + V((0, 0.5, 0))], 0.42)


def lattice(m):
    """What holds the two sides apart is lattice: a girder before the riders' shins, one between the engine and the bay, one at the tail; under the run four
    legs that carry the bay's floor and the rear springs."""
    parts = truss("dash", m, (-6.1, 2.75, DASH), (6.1, 2.75, DASH), 5.0, bays=2, size=1.2)
    parts += truss("wall", m, (0.7 - WIDE, 1.5, WALL), (WIDE - 0.7, 1.5, WALL), 6.0, bays=2, size=1.15)
    parts += truss("tail", m, (0.5 - WIDE, 0.2, TAIL_Z), (WIDE - 0.5, 0.2, TAIL_Z), 4.2, bays=2, size=1.1)
    x = Mould("legs")
    for s in (-1, 1):
        for z in (WALL, LEG):
            x.bar((s * WIDE, HIGH - R + 0.3, z), (s * WIDE, -2.7, z), 1.4, 1.2, m["frame"], "+z", tones=[1.0, 1.1])
            wk._band(x, m, (s * WIDE, HIGH + (0.12 if z == LEG and s > 0 else 0), z), "+z", R, mat=m["iron"])
        for y in (-1.95, 1.75):                                               # from the legs to the girders
            x.bar((s * (WIDE - 0.5), y, WALL if y < 0 else LEG), (s * (WIDE - 0.5), y, TAIL_Z), 0.9, 1.0, m["frame"], tones=[1.1, 1.1])
        # the dash stands on the run
        g = Frame((s * gauge(DASH), KEEL + R - 0.7, DASH), "+y", "+z")
        x.rect(g, 2.6, 1.9, [(0, 0.2), (0.8, 0), (1.4, 0), (1.55, -0.1)], m["iron"], 0.4, 1, tones=[0.8, 1.0, 1.2, 1.3])
    return parts + [x.done()]


def floor(m):
    parts = deck("floor", m, -6.2, 6.2, 0.7, 12.4, FLOOR, beams=None)
    parts += deck("bay", m, -6.6, 6.6, TAIL_Z + 0.6, WALL - 0.6, BAY, mat=m["lead"], beams=None)
    for z in (1.2, 6.4, 11.6):                                               # from side to side, under the grating
        parts += strut(f"bearer{z}", m, (-gauge(z), -1.45, z), (gauge(z), -1.45, z), "M", ("+y", "+z"), ends=False, mat=m["iron"])
    for s in (-1, 1):
        parts += seat(f"seat{s}", dict(m, leather=m["hide"]), (s * SEAT_X, SEAT_Y, SEAT_Z), floor=FLOOR, mat=m["iron"])
    return parts + helm("helm", m, (-SEAT_X, SEAT_Y, SEAT_Z), DASH - 0.4)


def cradle(m):
    """What the engine stands on: two bearers from under the seats to the girder; below them the box of wheels and the shaft to the rear axle; beside it the
    pipe it blows into the run through."""
    x = Mould("cradle")
    for s in (-1, 1):
        x.bar((s * 1.9, BEARER - 0.5, 6.0), (s * 1.9, BEARER - 0.5, WALL + 0.4), 0.95, 1.0, m["iron"], tones=[1.0, 1.0])
    x.bar((-6.4, BEARER - 1.4, 0.6), (6.4, BEARER - 1.4, 0.6), 1.0, 0.9, m["frame"], tones=[1.1, 1.1])
    x.rect(Frame((0, -3.2, -7.4), "-z"), 3.0, 2.7, [(0, -0.25), (0.25, 0), (3.6, 0), (3.9, -0.3)], m["iron"], 0.7, 2, (True, True), tones=[0.8, 1.0, 1.05, 1.25])
    p, q = V((0, -3.4, -11.2)), V((0, AXLE_Y + 0.1, REAR[2] + 1.7))
    n = (q - p).length
    x.turned(p, q - p, [(-0.2, 1.0), (0.5, 1.0), (0.6, 0.5), (n - 0.8, 0.5), (n - 0.7, 0.95), (n + 0.1, 0.95)], m["iron"], 8, tones=[0.8, 1.2, 0.9, 0.9, 1.2, 1.1])
    x.pipe([(WIDE - 1.4, HIGH - 0.9, -10.1), (5.1, 2.4, -10.1), (5.1, 0.7, -10.1), (4.2, 0.7, -10.1)], 0.8, m["lead"], 10, 1.0, 3, tones=[HOT, 0.6])
    x.turned((4.2, 0.7, -10.1), "+x", [(-0.35, 0.7), (-0.35, 1.15), (0.1, 1.15), (0.1, 0.75)], m["flange"], 10, (False, False), tones=[0.5, 1.2, 1.1, 0.7])
    x.oil.append(((0, -3.2, -9), 4.5))
    return [x.done()]


# --- what carries it --------------------------------------------------------------------------------------------------------------------------

def leaves(x, m, line, w, side, n=4, t=0.3):
    """A pack of n leaf springs, the longest one along line, each other one shorter and below it; w wide along side."""
    pts, side = [V(p) for p in line], V(side)
    for k in range(n):
        long, path = 1 - 0.24 * k, []
        for i in range(9):
            q = (0.5 + (i / 8 - 0.5) * long) * (len(pts) - 1)
            j = min(int(q), len(pts) - 2)
            path.append(pts[j].lerp(pts[j + 1], q - j) - V((0, k * (t + 0.06), 0)))
        x.loft([[p + side * a * w / 2 + V((0, b * t / 2, 0)) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for p in path], m["iron"], shade=(1.35, 0.85, 1.2, 0.8, 1.1)[k], points=[0.55, 1.35, 1.35, 0.55])


def axles(m):
    """In front a forged beam under the run, sprung by one pack of leaves lying across it, with the wheels' upright pins at its ends; behind a cast casing on two
    packs hung between the legs."""
    x, (hx, hy, hz), pin = Mould("axles"), FRONT, 8.3
    x.bar((-pin, -4.95, hz), (0, -4.95, hz), 0.8, 0.85, m["iron"], tones=[1.0, 1.0])
    x.bar((0, -4.95, hz), (pin, -4.95, hz), 0.8, 0.85, m["iron"], tones=[1.0, 1.0])
    leaves(x, m, [(pin * k, 1.65 - 3.5 * k * k, hz) for k in (i / 6 - 1 for i in range(13))], 1.4, (0, 0, 1), 5)
    x.box(Frame((0, -1.5, hz), "+y", "+z"), 2 * (gauge(hz) - R * 0.7), 2.2, 1.5, m["frame"], 0.15)             # the cross member it is clamped on
    for u in (-0.9, 0.9):
        x.bar((u, 1.95, hz - 1.0), (u, 1.95, hz + 1.0), 0.45, 0.35, m["raw"])
        for k in (-1, 1):
            x.bar((u, -0.2, hz + 0.95 * k), (u, 2.1, hz + 0.95 * k), 0.36, 0.36, m["raw"], "+z")
    for s in (-1, 1):
        x.turned((s * pin, -4.8, hz), "+y", [(-1.35, 0.65), (-1.25, 0.95), (1.2, 0.95), (1.3, 0.65), (1.8, 0.5)], m["iron"], 10, tones=[0.8, 1.0, 1.25, 1.0, 1.2])
        x.turned((s * pin, hy, hz), (s, 0, 0), [(0.5, 0.8), (1.6, 0.65)], m["raw"], 8)
        for k in (-0.8, 0.8):                                                 # the shackles
            x.bar((s * pin, -3.2, hz + k), (s * (pin - 0.1), -1.5, hz + k), 0.5, 0.24, m["raw"], "+z")
        x.pipe([(s * (pin - 1.6), -5.3, hz - 0.4), (s * (gauge(8.0) + 0.2), KEEL - R + 0.1, 8.0)], 0.33, m["iron"], 6)     # the stays that keep the beam square
        wk._band(x, m, (s * gauge(8.0), KEEL, 8.0), (-s * SLOPE, 0, 1), R, mat=m["iron"])
        x.bar((s * pin, -4.85, hz - 0.5), (s * (pin - 1.2), -4.85, hz - 1.9), 0.6, 0.4, m["iron"])
    x.pipe([(1.2 - pin, -4.85, hz - 1.9), (pin - 1.2, -4.85, hz - 1.9)], 0.28, m["raw"], 6)
    hx, hy, hz = REAR
    x.turned((0, AXLE_Y + 0.1, hz), "+x", [(-7.9, 0.95), (-1.9, 1.05), (1.9, 1.05), (7.9, 0.95)], m["iron"], 12)
    x.turned((0, AXLE_Y + 0.1, hz), "+z", [(-1.8, 1.0), (-1.3, 1.85), (1.2, 1.85), (1.7, 1.0)], m["iron"], 12, tones=[0.8, 1.15, 1.15, 0.8])
    for s in (-1, 1):
        x.turned((s * 7.9, AXLE_Y + 0.25, hz), (s, 0, 0), [(-0.9, 1.0), (-0.8, 1.7), (0.2, 1.7), (0.3, 1.2)], m["flange"], 14, tones=[0.7, 1.1, 1.2, 0.9])
        span = [WALL - 0.4 + (TAIL_Z - WALL + 1.0) * i / 12 for i in range(13)]
        leaves(x, m, [(s * 6.7, -2.75 + 1.0 * ((z - hz) / 5.2) ** 2, z) for z in span], 1.3, (1, 0, 0), 4)
        for k in (-0.75, 0.75):
            x.bar((s * 6.7 - 0.9, -2.35, hz + k), (s * 6.7 + 0.9, -2.35, hz + k), 0.35, 0.3, m["raw"])
        x.box(Frame((s * 6.7, AXLE_Y + 0.8, hz), "+y", "+z"), 1.7, 2.3, 0.75, m["iron"], 0.1)
    return [x.done()]


def smoke(m):
    """The flare: the left run's own end, turned up and drawn in, a stay from it to the girder."""
    x, lean = Mould("stub"), LEAN
    d = lean.normalized()
    x.turned(FLARE, d, [(-0.1, R), (0.9, R * 0.92), (2.1, 1.2), (2.6, 1.12), (2.6, 2.0), (3.02, 2.0), (3.08, 1.8)], m["lead"], 16, (False, True), tones=[HOT, HOT, HOT, 0.5, 0.7, 1.0, 0.5])
    x.bar(FLARE + d * 0.4 + V((-0.6, 0, -1.6)), (WIDE - 1.6, 2.2, TAIL_Z), 0.9, 0.45, m["frame"], "+z")
    x.turned(FLARE + d * 0.4, d, [(-0.45, R), (-0.42, R + 0.24), (0.42, R + 0.24), (0.45, R)], m["iron"], 16, (False, False), tones=[0.7, 1.3, 1.3, 0.7])
    return [x.done()] + flare("flare", m, FLARE + d * 3.06, lean.y, 0.95, lean=(lean.x, 0, lean.z))


def details(m):
    foot = V((-NARROW + 0.12, KEEL, NOSE - 2.2))                              # the lamp's, where the bend begins
    parts = lamp("lamp", m, foot + V((0, 6.3, 1.0)), (0, -0.08, 1), size=1.12)
    parts += roll("roll", dict(m, leather=m["hide"]), (2.6, 6.45, DASH), "+x", 6.4, 1.15, m["canvas"])
    parts += lever("lever", m, (0, FLOOR - 0.1, 8.0), (0, 5.0, -0.9))
    x = Mould("bits")
    wk._band(x, m, foot, (SLOPE, 0, 1), R, mat=m["iron"])
    x.turned(foot + V((0, R - 0.3, 0)), "+y", [(0, 1.25), (0.75, 1.25), (0.8, 0.62), (1.9, 0.62), (1.95, 1.0), (2.3, 1.0)], m["iron"], 8, tones=[0.8, 1.2, 0.9, 1.0, 1.2, 1.2])
    for u in (-4.5, -2.6):                                                    # the pedals, on the girder's foot
        x.bar((u, 0.35, DASH - 0.6), (u, 1.7, DASH - 1.7), 0.35, 0.3, m["raw"])
        x.box(Frame((u, 1.9, DASH - 1.75), (0, 0.45, -1), "+y"), 1.15, 1.5, 0.22, m["iron"], 0.0, tone=1.15)
    for s in (-1, 1):                                                         # a step on two straps to climb in by
        for z in STEP:
            f = sill(s, z)
            wk._band(x, m, V((s * gauge(z), KEEL, z)), (-s * SLOPE, 0, 1), R, mat=m["iron"])
            x.bar(f.p(0, 0.2, 0.15), f.p(0, -1.9, 0.9), 0.8, 0.3, m["iron"], f.out)
        f = Frame(sill(s, 7.1).p(0, -1.9, 1.5), "+y", (-s * SLOPE, 0, 1))
        x.box(f, 2.0, 6.0, 0.4, m["iron"], 0.1, tone=1.2)
        for v in (-1.8, -0.6, 0.6, 1.8):
            x.box(f, 1.6, 0.35, 0.14, m["iron"], 0.0, (False, True), z=0.4, v=v, tone=1.7)
    for s in (-1, 1):                                                         # rings to lash a load to
        for z in (-14.2, -21.7):
            x.turned((s * 5.3, BAY + 0.5, z), (1, 0, 0.4 * s), [(-0.13, 0.4), (-0.13, 0.7), (0.13, 0.7), (0.13, 0.4), (-0.13, 0.4)], m["raw"], 8, (False, False), tones=[0.7, 1.2, 1.2, 0.9, 0.7])
    # The spanner that fits every flange of it lies under the straps of the passenger's step.
    f, k = sill(1, 7.1, -0.05, 0.0, 0.62), 0.66
    at = lambda v, w, z: f.p(-z * k, v * k, w * k)
    head = [(0.45, -2.3), (1.3, -3.2), (1.5, -4.3), (0.75, -5.2), (0.62, -4.0), (-0.62, -4.0), (-0.75, -5.2), (-1.5, -4.3), (-1.3, -3.2), (-0.45, -2.3)]
    x.loft([[at(v, w, z) for v, z in head] for w in (0.0, 0.6)], m["raw"], points=[1.0, 1.2, 1.3, 1.4, 0.9, 0.9, 1.4, 1.3, 1.2, 1.0])
    x.loft([[at(v * q, w, z) for v, w in ((-0.45, 0.02), (0.45, 0.02), (0.45, 0.5), (-0.45, 0.5))] for z, q in ((-2.4, 1.0), (4.4, 0.85))], m["raw"], points=[0.8, 0.8, 1.2, 1.2])
    x.turned(at(0, 0.0, 5.1), f.out, [(0.0, 0.36), (0.0, 0.73), (0.34, 0.73), (0.34, 0.36), (0.0, 0.36)], m["raw"], 10, (False, False), tones=[0.7, 1.0, 1.3, 1.1, 0.7])
    # Three turns of canvas hose for the tap, over a hook on the tail's girder.
    c, n = V((-3.6, -0.1, TAIL_Z - 1.0)), 14
    line = [c + V((math.cos(a) * (2.15 + 0.12 * math.sin(i * 1.7)), math.sin(a) * 2.35, -0.42 * (i / n) + 0.1 * math.sin(i * 2.3))) for i, a in ((i, math.tau * i / n + 1.2) for i in range(n * 3 + 1))]
    rings, _ = wk._sweep(line, [0.42] * len(line), 7)
    x.loft(rings, m["canvas"], tones=[wk._off(0.2) * 0.8 for _ in line])
    x.bar(c + V((0, 2.1, 0.8)), c + V((0, 1.9, -1.7)), 0.7, 0.4, m["iron"])
    x.bar(c + V((0, 1.9, -1.55)), c + V((0, 2.9, -1.7)), 0.7, 0.35, m["iron"], "+z")
    return parts + [x.done()]


# --- what the bay takes -----------------------------------------------------------------------------------------------------------------------

def turret(m):
    """The gun's mast, a small derrick: it stands on the bay's floor and leans on the vessel, so high that any gun turns over the vessel, the hand wheels and the
    gunner's head. The gunner sits behind it on a stool, the back at its foot, and turns the gun by a valve wheel; a shaft goes up the mast's middle."""
    foot, top = V((0, BAY, -14.2)), GUN - V((0, 1.0, 0))
    parts = mast("mast", m, foot, top, 3.2, 2.4, bays=5, size=0.8, patch=(1, "-x"), bent=(3, "-z"))
    g, x = Mast(foot, top, 3.2, 2.4, 5), Mould("turntable")
    x.turned(top, "+y", [(-0.35, 1.2), (0.0, 2.25), (0.42, 2.25), (0.47, 1.95), (0.53, 2.25), (1.0, 2.25), (1.0, 0.6)], m["flange"], 14, tones=[0.6, 0.9, 1.1, 0.4, 1.05, 1.3, 1.0])
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        x.rivet(GUN + V((math.cos(a), 0, math.sin(a))) * 1.85, "+y", m["raw"], 0.27, 1.2)
    x.pipe([foot + V((0, 0.2, 0)), top], 0.3, m["raw"], 6, tones=[0.8, 1.0])
    x.box(Frame(foot + V((0, 0.05, 0)), "+y"), 1.5, 1.5, 1.2, m["iron"], 0.2)
    # the pad it leans on the vessel with, the clamps on the girder, the pad for the gunner's back
    x.box(Frame((0, VESSEL_Y, VESSEL_Z - VESSEL_R - 0.06), "-z"), 3.0, 2.2, 0.55, m["iron"], 0.12, tone=1.1)
    for s in (-1, 1):
        x.bar((s * 1.35, 3.75, WALL - 0.4), (s * 1.35, 3.75, -12.9), 0.9, 0.5, m["iron"])
    f = g.on(0.56, "-z")
    x.box(f, 2.8, 3.5, 0.24, m["iron"], 0.0, z=0.28)
    x.rect(f, 2.6, 3.3, [(0.5, 0.0), (0.68, 0.08), (0.8, -0.25)], m["hide"], 0.6, 1, tones=[0.6, 1.05, 1.15])
    # the stool on its pipe
    q = GUNNER + V((0, 0, 0.1))
    x.turned(q, "+y", [(0, 1.45), (0.34, 1.45), (0.4, 0.55), (3.1, 0.55), (3.15, 1.5), (3.45, 1.5)], m["lead"], 10, tones=[0.8, 1.2, 0.8, 1.0, 1.1, 1.2])
    x.rect(Frame(q + V((0, 3.45, 0)), "+y", "-z"), 3.7, 3.3, [(0, 0), (0.95, 0.12), (1.25, -0.3)], m["hide"], 1.1, 2, tones=[0.6, 1.05, 1.2])
    # the wheel on its column, between the gunner's feet
    hub, n = GUNNER + V((0, 6.9, -4.05)), V((0, 0.3, 1)).normalized()
    x.pipe([(0, BAY, hub.z - 0.5), (0, hub.y - 0.8, hub.z - 0.5), hub - n * 0.2], 0.36, m["lead"], 8, 0.8, 2, tones=[0.8, 1.05])
    x.turned((0, BAY, hub.z - 0.5), "+y", [(0, 0.95), (0.4, 0.95), (0.46, 0.55), (1.2, 0.5)], m["iron"], 8, tones=[0.8, 1.2, 0.9, 1.0])
    wk._handwheel(x, m, hub, n, 1.7, 0.26, 0.12)
    # the rounds at hand
    f = Frame((-4.1, BAY, -18.2), "+y", "-z")
    x.box(f, 1.6, 3.6, 2.4, m["iron"], 0.1, tone=1.05)
    for i in range(4):
        x.pipe([f.p(wk.RNG.uniform(-0.35, 0.35), -1.2 + 0.8 * i, 2.2), f.p(wk.RNG.uniform(-0.45, 0.45), -1.3 + 0.85 * i, 3.4 + 0.3 * (i % 2))], 0.19, m["raw"], 5)
    return parts + [x.done()]


def bench(m):
    """The bench: two seats across the bay that look back, canvas laced over bent pipe with a hide pad for each rider, the feet before the girder at the tail."""
    x, w, z = Mould("bench"), 4.85, BENCH.z
    for low, high, up, r in ((z + 0.75, z + 1.25, 7.5, 0.36), (z - 4.95, z - 4.75, 0.85, 0.36)):
        x.pipe([(-w, BAY, low), (-w, up, high), (w, up, high), (w, BAY, low)], r, m["lead"], 8, 1.0, 3)
        for s in (-1, 1):
            x.box(Frame((s * w, BAY, low), "+y"), 1.4, 1.4, 0.3, m["frame"], 0.0, tone=1.1)
    x.pipe([(-w, 0.15, z + 0.7), (w, 0.15, z + 0.7)], 0.32, m["lead"], 8)
    for u in (-w, 0, w):
        x.bar((u, 0.1, z + 0.6), (u, 0.75, z - 4.7), 0.8, 0.34, m["frame"], tones=[1.0, 1.1])
    for q in (z - 4.8, z + 0.7):
        x.bar((0, BAY, q), (0, 0.1 if q > z else 0.7, q), 0.7, 0.5, m["frame"], "+z")
    parts = sheet("seat", m, [(0.4 - w, 0.32, z + 0.55), (w - 0.4, 0.32, z + 0.55), (w - 0.4, 0.95, z - 4.6), (0.4 - w, 0.95, z - 4.6)], sag=0.12, patch=False, seed=3)
    parts += sheet("back", m, [(0.4 - w, 1.7, z + 0.95), (w - 0.4, 1.7, z + 0.95), (w - 0.4, 7.1, z + 1.2), (0.4 - w, 7.1, z + 1.2)], sag=0.0, patch=False, seed=5)
    for s in (-1, 1):
        f = Frame((s * 2.5, 0.62, z - 1.95), (0, 1, 0.12), "-z")
        x.rect(f, 4.2, 4.5, [(0, 0), (0.3, 0.1), (0.5, -0.25)], m["hide"], 0.7, 1, tones=[0.6, 1.05, 1.2])
        for v in (-1.2, 1.2):
            x.box(f, 4.35, 0.5, 0.56, m["hide"], 0.0, (False, True), v=v, tone=0.75)
        x.rect(Frame((s * 2.5, 5.2, z + 0.92), (0, 0.05, -1)), 4.0, 2.6, [(0, 0), (0.24, 0.08), (0.4, -0.2)], m["hide"], 0.6, 1, tones=[0.6, 1.05, 1.15])
    return parts + [x.done()]


def chest(m):
    """The tool chest: corrugated iron in angle iron on two skids, its lid hinged on the vessel's side, the hasps towards the tail; a tarpaulin rolled up on it."""
    x, w, low, high, z0, z1 = Mould("chest"), 4.75, BAY + 0.55, 5.4, -21.5, -12.9
    mid, tall = (z0 + z1) / 2, high - low
    for s in (-1, 1):
        x.bar((s * 3.1, BAY + 0.28, z0 + 0.3), (s * 3.1, BAY + 0.28, z1 - 0.3), 1.1, 0.56, m["frame"])
    for at, out, wide in (((0, z0), "-z", 2 * w), ((0, z1), "+z", 2 * w), ((w, mid), "+x", z1 - z0), ((-w, mid), "-x", z1 - z0)):
        f = Frame((at[0], low + tall / 2, at[1]), out)
        wk._corrugated(x, f.moved(0, 0, -0.45), wide - 0.7, tall - 0.4, m["sheet"], pitch=1.35)
        for v in (-tall / 2 + 0.4, tall / 2 - 0.4):
            x.box(f, wide - 0.4, 0.8, 0.3, m["frame"], 0.08, z=-0.36, v=v, tone=1.1)
    for s in (-1, 1):
        for z, k in ((z0, -1), (z1, 1)):
            wk._angle(x, (s * w, low, z), (s * w, high, z), V((s, 0, 0)), V((0, 0, k)), 0.9, 0.26, m["frame"], tone=1.1)
    x.box(Frame((0, low - 0.02, mid), "-y", "+z"), 2 * w - 0.2, z1 - z0 - 0.2, 0.2, m["frame"], 0.0)
    lid = Frame((0, high + 0.03, mid), "+y", "-z")
    x.rect(lid, 2 * w + 0.5, z1 - z0 + 0.5, [(0, -0.05), (0.06, 0), (0.62, 0), (0.78, -0.2)], m["other"], 0.4, 1, (True, True), tones=[0.6, 0.9, 1.2, 1.1])
    for u in (-2.9, 2.9):                                                     # straps over it: hinges before, hasps behind
        x.box(lid, 1.0, z1 - z0 + 0.3, 0.2, m["iron"], 0.0, (False, True), z=0.78, u=u, tone=1.1)
        for v in (-3.4, -1.2, 1.2, 3.4):
            x.rivet(lid.p(u, v, 0.98), "+y", m["raw"], 0.28, 1.2)
        x.box(Frame((u, high - 0.55, z0 - 0.24), "-z"), 0.95, 1.9, 0.22, m["iron"], 0.0, tone=1.15)
        x.turned((u, high - 0.6, z0 - 0.4), "-z", [(0, 0.3), (0.45, 0.3), (0.5, 0.2)], m["raw"], 6)
        x.turned((u - 0.6, high + 0.35, z1 + 0.42), "+x", [(0, 0.34), (1.2, 0.34)], m["raw"], 7)
    for s in (-1, 1):                                                         # a rope handle at each end
        x.pipe([(s * (w + 0.05), 3.3, mid - 1.3), (s * (w + 0.4), 2.5, mid - 1.0), (s * (w + 0.4), 2.5, mid + 1.0), (s * (w + 0.05), 3.3, mid + 1.3)], 0.17, m["rope"], 5, 0.5, 2)
    return [x.done()] + roll("tarp", dict(m, leather=m["hide"]), (0.2, high + 1.85, z1 - 1.9), "+x", 7.6, 1.05, m["canvas"])


# --- armour -----------------------------------------------------------------------------------------------------------------------------------

def bent(x, line, side, wide, t, mat, tone=1.0):
    """A plate folded along line (game points in one plane, its outer face), wide along side and centred on it, t thick towards side x line. A large one has points
    inside its edges as well: these lie under straps, and the baked shade of the corners would run over all of it."""
    side, large = wk._dir(side), wide > 5
    across = [-wide / 2, 1.2 - wide / 2, -0.9, 0.9, wide / 2 - 1.2, wide / 2] if large else [-wide / 2, wide / 2]
    for a, b in zip(line, line[1:]):
        a, b = V(a), V(b)
        n, k, e = side.cross(b - a).normalized() * t, tone * wk._off(0.07), min(0.9, (b - a).length * 0.25) / (b - a).length
        ring = [a, a.lerp(b, e), a.lerp(b, 1 - e), b, b + n, a + n] if large else [a, b, b + n, a + n]
        # clear of the picture's foot: it would be a dark line over the plate
        place = (wk.RNG.random(), wk.RNG.uniform(0.03, max(0.03, 0.9 - wide / mat["tile"])))
        x.loft([[p + side * w for p in ring] for w in across], mat, shade=k, points=[1.08] + [1.0] * (len(ring) - 4) + [1.08, 0.8, 0.8], place=place)


def lifted(line, e):
    """The line of a fold (y, z in the vehicle's middle) moved e outwards."""
    way = [(b - a).normalized() for a, b in zip(line, line[1:])]
    way = [way[0]] + [(a + b).normalized() for a, b in zip(way, way[1:])] + [way[-1]]
    return [p + V((0, -d.z, d.y)) * e for p, d in zip(line, way)]


def grille(x, m, f, w, h, pitch=1.25):
    """A grating stood on edge as a shield, its back on the frame f: upright bars in angle iron."""
    n = round((w - 1.0) / pitch)
    for i in range(n):
        x.box(f, 0.38, h - 0.8, 0.62, m["deck"], 0.0, (False, False), z=0.08, u=(w - 1.0) * ((i + 0.5) / n - 0.5), tone=wk._off(0.15) * 1.15)
    for v in (-h * 0.18, h * 0.18):
        x.box(f, w - 0.8, 0.5, 0.2, m["deck"], 0.0, (True, True), v=v, tone=0.9)
    for v in (-1, 1):
        x.box(f, w, 0.6, 0.85, m["frame"], 0.1, v=v * (h / 2 - 0.3), tone=1.15)
        x.box(f, 0.6, h - 1.2, 0.85, m["frame"], 0.1, u=v * (w / 2 - 0.3), tone=1.1)


def post(x, m, s, z, top, out=0.6):
    """A flat bar upright on the run under the riders, on side s at z, strapped to it or, where the step's strap is, held by that: a shield at their side is
    bolted on it."""
    c = V((s * gauge(z), KEEL, z))
    if z not in STEP:
        wk._band(x, m, c, (-s * SLOPE, 0, 1), R, mat=m["iron"])
    x.bar(c + V((s * out, R - 0.4, 0)), (c.x + s * (out + 0.25), top, z), 1.0, 0.36, m["iron"], (s, 0, 0), tones=[1.0, 1.15])


def scrap(m):
    """Scrap plates: what lay about the well, strapped on the run: a grating before the front valve, corrugated sheet before the driver and at the driver's side,
    a second grating at the passenger's. The step stays free to climb in by."""
    x = Mould("scrap")
    f = Frame((0.75, -0.45, NOSE + 3.55), (0, 0.1, 1))
    grille(x, m, f, 7.6, 6.2)
    for u in (-3.3, 3.3):
        c = V((u, KEEL, NOSE - 0.12))
        wk._band(x, m, c, (1, 0, -0.18 * math.copysign(1, u)), R, mat=m["iron"])
        for v in (-1.0, 1.6):
            x.bar(c + V((0, v * 0.7, R * 0.8)), (u, KEEL + v * 1.5, NOSE + 3.7), 0.85, 0.36, m["iron"], "+y", tones=[0.9, 1.1])
    # at the riders' sides
    z = 2.5
    for q in (2.9, STEP[0]):
        post(x, m, -1, q, 6.6)
        post(x, m, 1, q, 4.9)
    f = Frame((-(gauge(z) + 1.05), 3.5, z), (-1, 0.03, SLOPE))
    wk._corrugated(x, f, 6.9, 7.6, m["sheet"], low=lambda u: -3.7 + max(0.0, -u - 0.6) * 1.05, ragged=0.35)
    for u in (0.4, 2.6):
        for v in (-1.6, 2.4):
            x.rivet(f.p(u, v, 0.42), f.out, m["raw"], 0.32, 1.2)
    f = Frame((gauge(z) + 1.0, 2.75, z + 0.4), (1, 0.03, SLOPE))
    grille(x, m, f, 5.6, 5.0)
    # before the driver, bolted to the girder
    f = Frame((-3.0, 4.75, DASH + 1.0), (0, 0.05, 1))
    wk._corrugated(x, f, 7.2, 7.8, m["sheet"], ragged=0.5)
    for v in (-2.6, 2.4):
        x.box(f, 6.6, 0.9, 0.3, m["iron"], 0.0, (True, False), z=-0.3, v=v)
        for u in (-2.7, 0, 2.7):
            x.rivet(f.p(u, v, 0.42), f.out, m["raw"], 0.32, 1.2)
    wk._corrugated(x, f.moved(1.5, -1.7, 0.42), 3.6, 3.7, m["other"], tone=0.95)       # a second one over a hole in it
    for u, v in ((0.0, -0.3), (3.0, -0.3), (3.0, -3.1), (0.0, -3.1)):
        x.rivet(f.p(u, v, 0.86), f.out, m["raw"], 0.32, 1.2)
    return [x.done()]


def plates(m):
    """Armor plates: a closed cab before the vessel, thick plates folded over the riders with a slot to look through, its sides of corrugated iron fitted round the
    run, a door on each; a plate before the front valve, louvres before the engine, leaves over the vessel's ends and plates over the rear wheels, all hung
    on the run."""
    x, skin, frame, iron, raw = Mould("plates"), m["other"], m["frame"], m["iron"], m["raw"]
    front, roof = ([V((0, *q)) for q in line] for line in (BREAST, ROOF))
    bent(x, front, "-x", 2 * SIDE, 0.38, skin)
    bent(x, roof, "-x", 2 * SIDE, 0.38, skin)
    edge = lifted(front + roof, 0.3)
    for u, wide, t in ((-SIDE, 1.2, 0.55), (0, 0.9, 0.34), (SIDE, 1.2, 0.55)):       # straps over the folds: they carry the upper plates across the slot
        bent(x, [p + V((u, 0, 0)) for p in edge], "-x", wide, t, iron)
        for a, b in zip(edge, edge[1:]):
            o, n = V((0, a.z - b.z, b.y - a.y)).normalized(), max(1, round((b - a).length / 2.4))
            for i in range(n):
                x.rivet(a.lerp(b, (i + 0.5) / n) + V((u, 0, 0)), o, raw, 0.3, 1.15)
    p, q = front[-1], roof[0]                                                 # the slot's lip and its eave
    x.bar(p + V((-SIDE, 0.05, 0.05)), p + V((SIDE, 0.05, 0.05)), 0.7, 0.5, frame, tones=[1.2, 1.2])
    x.loft([[q + V((u, *e)) for e in ((0.12, -0.3), (0.12, 1.5), (-0.12, 1.5), (-0.22, -0.3))] for u in (0.6 - SIDE, SIDE - 0.6)], frame, points=[1.0, 1.35, 1.2, 0.7])
    wk._manhole(x, m, Frame((SEAT_X, ROOF[-1][0] - 0.05, 2.2), "+y"), 2.5, 0.25, bolts=8)
    # what the sides end at, by z: the folds above, the run and the vessel below
    along = lambda pts, z: next(a + (b - a) * (z - p) / (q - p) for (p, a), (q, b) in zip(pts, pts[1:]) if z <= q or (q, b) == pts[-1])
    top, low = [(z, y - 0.2) for y, z in (ROOF + BREAST[::-1])[2::-1] + BREAST[:0:-1]], [(-3.8, 7.6), (HEAD + 0.6, HIGH + 0.4), (FOOT + 0.6, KEEL + 1.0), (15, KEEL + 1.2)]
    z0, z1, y0 = -3.6, 14.5, 5.5
    for s in (-1, 1):
        f = Frame((s * (SIDE - 0.3), y0, (z0 + z1) / 2), (s, 0, 0))
        at = lambda u: (z0 + z1) / 2 - s * u
        wk._corrugated(x, f, z1 - z0, 10, m["sheet"], top=lambda u: along(top, at(u)) - y0, low=lambda u: along(low, at(u)) - y0)
        f, ahead = Frame((s * (SIDE + 0.05), 5.4, 6.8), (s, 0, 0)), -s         # ahead: which way along f the nose lies
        x.rect(f, 8.8, 10.0, [(0, 0), (0.36, 0), (0.5, -0.14)], skin, 1.3, 1, tones=[0.55, 1.05, 1.25], caps_tone=(1, 1.0))
        for v in (-2.9, 2.6):                                                 # hinges ahead
            x.turned(f.p(ahead * 4.6, v - 0.9, 0.35), "+y", [(0, 0.42), (1.8, 0.42)], raw, 7)
            x.box(f, 3.6, 0.95, 0.24, iron, 0.0, (False, True), z=0.5, u=ahead * 2.7, v=v, tone=1.1)
            for u in (1.6, 3.2):
                x.rivet(f.p(ahead * u, v, 0.74), f.out, raw, 0.28, 1.2)
        hub = f.p(-ahead * 1.5, -0.6, 0.5)                                    # the wheel that draws its dogs
        x.turned(hub, f.out, [(0, 1.0), (0.3, 1.0), (0.36, 0.42), (0.9, 0.42)], iron, 8, tones=[0.8, 1.2, 0.9, 1.0])
        wk._handwheel(x, m, hub + f.out * 0.85, f.out, 1.35, 0.24, 0.1, raw)
        for u, v in ((0, 5.2), (0, -4.2), (-ahead * 2.7, 0)):
            x.bar(hub + f.out * 0.2, hub + f.across * u + f.up * v + f.out * 0.2, 0.55, 0.34, iron, f.out, tones=[1.0, 1.15])
        eye = f.moved(ahead * 0.6, 3.75)                                      # its own slot, under a flap
        x.rect(eye, 3.4, 1.0, [(0.5, 0.45), (0.74, 0.4), (0.74, 0.0), (0.52, 0.0)], frame, 0.3, 1, (False, False), tones=[1.0, 1.3, 1.1, 0.5])
        x.rect(eye, 3.4, 1.0, [(0.52, 0.0), (0.54, 0.0)], m["hole"], 0.3, 1, tones=[0.3, 0.3])
        x.bar(eye.p(-1.9, 0.75, 0.8), eye.p(1.9, 0.75, 0.8), 1.3, 0.2, iron, f.out * 0.5 + f.up, tones=[1.15, 1.15])
        # louvres before the engine, hung over the run
        a, b, below, above, at_x = WALL + 0.9, HEAD - 0.7, -2.7, 3.3, s * (WIDE + 0.35)
        for y in (below, above):
            x.bar((at_x, y, a), (at_x, y, b), 0.6, 0.8, frame, tones=[1.1, 1.1])
        for z in (a + 0.35, b - 0.35):
            x.bar((at_x, below, z), (at_x, above, z), 0.7, 0.6, frame, (s, 0, 0), tones=[1.0, 1.15])
        for i in range(5):
            y = below + 0.9 + (above - below - 1.5) * i / 4
            x.bar((at_x, y, a + 0.4), (at_x, y, b - 0.4), 1.5, 0.2, skin, (s * 0.6, 0.8, 0), tones=[1.1, 1.1])
        for z in (a + 1.0, b - 0.9):
            line = [V((s * (WIDE + (R + 0.34) * math.cos(q)), HIGH + (R + 0.34) * math.sin(q), z)) for q in (math.radians(k) for k in (-38, -5, 30, 65, 100, 135))]
            bent(x, line, (0, 0, -s), 1.0, 0.28, iron)
            x.bolt(line[1] + V((s * 0.02, 0, 0)), (s, 0, 0), raw, 0.36, 0.3)
        # leaves over the vessel's end
        c = V((s * VESSEL_HALF, VESSEL_Y, VESSEL_Z))
        for i in range(8):
            leaf, mid = [], math.tau * (i + 0.5) / 8
            for out, r, t in ((0.78, 4.72, 0.3), (1.72, 4.26, 0.34), (2.6, 3.06, 0.34), (2.92, 2.12, 0.3)):
                leaf.append([c + V((s * (out - e * 0.7), (r - e * 0.7) * math.cos(mid + k * 0.345), (r - e * 0.7) * math.sin(mid + k * 0.345))) for e, row in ((0.0, (-1, 0, 1)), (t, (1, 0, -1))) for k in row])
            x.loft(leaf, frame, tones=[1.2, 1.05, 1.1, 1.35], shade=wk._off(0.1))
            for out, r, lean in ((1.25, 4.5, 0.45), (2.2, 3.66, 0.8)):
                n = V((s * lean, 0.9 * math.cos(mid), 0.9 * math.sin(mid))).normalized()
                x.rivet(c + V((s * out, r * math.cos(mid), r * math.sin(mid))) + n * 0.02, n, raw, 0.3, 1.15)
        # over the rear wheel a plate that leans off the run
        z, line = REAR[2] + 0.1, eave(s)
        bent(x, line, (0, 0, -s), EAVE, 0.36, skin)
        for k in (-3.6, 0, 3.6):
            x.rivet(line[1].lerp(line[2], 0.5) + V((s * 0.02, 0, k)), (s, 0.15, 0), raw, 0.32, 1.2)
        wk._band(x, m, (s * WIDE, HIGH, z + 3.6), "+z", R, mat=iron)
        for k in (LEG - z, 3.6):                                              # the one behind on the leg's strap
            c = V((s * WIDE, HIGH, z + k))
            x.bar(c + V((s * R * 0.6, R * 0.6, 0)), line[0].lerp(line[1], 0.5) + V((0, -0.55, k)), 1.0, 0.45, iron, tones=[1.0, 1.0])
    # a folded plate before the front valve, hooked over the run
    line = [V((0, *q)) for q in ((-5.3, 21.9), (-4.1, 23.75), (-0.7, 23.9), (0.5, 22.8))]
    bent(x, line, "-x", 6.9, 0.38, skin)
    for u in (-2.9, 2.9):
        bent(x, [p + V((u, 0, 0)) for p in lifted(line, 0.28)], "-x", 0.95, 0.3, iron)
        for a, b in zip(line, line[1:]):
            x.rivet(a.lerp(b, 0.5) + V((u, 0, 0)) + V((0, a.z - b.z, b.y - a.y)).normalized() * 0.3, (0, a.z - b.z, b.y - a.y), raw, 0.3, 1.2)
        c = V((u, KEEL, NOSE - 0.05))
        wk._band(x, m, c, (1, 0, -0.18 * math.copysign(1, u)), R, mat=iron)
        x.bar(c + V((0, 0.9, R * 0.8)), (u, -0.9, 23.7), 0.85, 0.4, iron, "+y")
        x.bar(c + V((0, -0.9, R * 0.8)), (u, -4.0, 23.5), 0.85, 0.4, iron, "+y")
    return [x.done()]


def eave(s):
    """The fold of the plate over the rear wheel on side s."""
    return [V((s * u, y, REAR[2] + 0.1)) for u, y in ((WIDE + 2.5, 6.1), (WIDE + 5.5, 4.2), (WIDE + 5.7, 3.1))]


def skirts(m):
    """Corrugated iron before the rear wheels, hung from the armor plates' edges: a part of its own, as paddle and balloon tires leave no room for it."""
    x = Mould("skirts")
    for s in (-1, 1):
        line = eave(s)
        f = Frame((s * (WIDE + 5.15), 0.9, line[0].z), (s, 0.03, 0))
        wk._corrugated(x, f, EAVE - 0.3, 5.0, m["sheet"], low=lambda u: -2.5 + max(0.0, abs(u) - 3.0) * 0.75)
        x.box(f, EAVE - 0.4, 0.8, 0.28, m["iron"], 0.0, (True, True), z=-0.28, v=-0.6)
        for k in (-3.6, 3.6):
            x.bar(line[1] + V((-s * 0.5, -0.4, k)), (f.at.x - s * 0.5, f.at.y - 0.6, f.at.z + k), 0.8, 0.35, m["iron"], (s, 0, 0))
    return [x.done()]


def stock(m):
    """The stock engine and tyres, for the picture: the game draws them from their slots."""
    x, engine = Mould("wheels"), []
    ek.build(ek.Place(engine.append, ek.materials(), (0, BEARER, ENGINE_Z), tag="picture_engine"), "thumper")
    for (hx, hy, hz), r, w in ((FRONT, 3.7, 1.36), (REAR, 4.43, 1.78)):
        for s in (-1, 1):
            x.turned((s * hx, hy, hz), "+x", [(-w, r * 0.62), (-w, r * 0.9), (-w * 0.72, r), (w * 0.72, r), (w, r * 0.9), (w, r * 0.62)], m["rubber"], 24)
    return [x.done(), join("picture_engine", engine)]


def main():
    for folder in ("meshes", "materials"):
        os.makedirs(f"{OUT}/{folder}", exist_ok=True)
    reset()
    m = materials("cream", "lead")
    # The run paler and less blue than the kit's pipes, its flanges a little paler too, the lattice darker: its girders' tops lie in the sun. All iron a little
    # warmer: by day the shade is blue.
    m["lead"]["tint"], m["flange"]["tint"], m["frame"]["tint"] = (0.55, 0.565, 0.575), (0.315, 0.292, 0.272), (0.229, 0.208, 0.188)
    m["other"]["tint"], m["sheet"]["tint"] = (0.35, 0.315, 0.275), (0.42, 0.352, 0.338)
    parts = []
    for part, seed in ((run, 4), (body, 5), (lattice, 6), (floor, 7), (cradle, 11), (axles, 8), (smoke, 9), (details, 10)):
        reseed(seed)
        parts += part(m)
    used = finish("body", parts, f"{OUT}/meshes/madbeep_knot_body.mesh", "madbeep_knot_", low=-8, high=4, samples=SAMPLES)
    car = bpy.data.objects["body"]
    for name, part, seed in (("seats", bench, 21), ("cargo", chest, 22), ("gunmount", turret, 23), ("armour_scrap", scrap, 24), ("armour_plates", plates, 25),
                             ("armour_skirts", skirts, 26)):
        reseed(seed)
        used += finish(name, part(m), f"{OUT}/meshes/madbeep_knot_{name}.mesh", "madbeep_knot_", low=-8, high=4, samples=SAMPLES)
        bpy.data.objects[name].hide_render = True                             # the car shades each of them, they don't shade each other
    write_tiled_materials(f"{OUT}/materials/madbeep_knot_body.material", "madbeep_knot_", used, OUT)
    if PICTURE:
        picture([car], PICTURE, stock(m), beneath=[suspension_frame([(z, x - w, y) for (x, y, z), w in ((FRONT, 1.36), (REAR, 1.78))])])


main()
